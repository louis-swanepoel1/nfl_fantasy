"""Forward replay of the season rule (registered diagnostic `forward_replay`; never deciding).
Offline; numpy. Reads only saved reports/*.json through scripts/research_small_wins.py; fits nothing.

    python3 scripts/dev/seasonrule/replay.py     # reports/season_rule_replay.json and .md

At the end of season s a bar sees 2021..s only; what it adopts is scored on season s+1.
OLD season conditions: research_small_wins.season_ok (two thirds of the seen seasons won or
tied, and the latest seen season's gain not negative). NEW (protocol.RULE): the same two thirds,
and no seen season at z < protocol.SEASON_BLOCK_Z; the latest season is one season.
Gains are % of the position's error (MAE). The harvest holds no pick-right on close pairs.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol as P  # noqa: E402
import research_small_wins as R  # noqa: E402

OUT = ROOT / "reports" / "season_rule_replay.json"
MD = ROOT / "reports" / "season_rule_replay.md"
KS = (2, 3, 4, 5)                      # seasons seen; target season = R.YEARS[k]
BARS = {"2-SE (z>2, >=0.5%)": lambda gg, z: z > 2 and gg >= 0.5, "small win (z>2)": lambda gg, z: z > 2}
SAVED = {"2-SE (z>2, >=0.5%)": "A strict: z>2, >=0.5%, seasons", "small win (z>2)": "B small wins: z>2, seasons"}


def new_ok(g, se, k, block=None):
    block = P.SEASON_BLOCK_Z if block is None else block
    z = [x / s if s > 0 else (-99.0 if x < 0 else 0.0) for x, s in zip(g[:k], se[:k])]
    return sum(v >= -P.TIE_SE for v in z) >= P.seasons_needed(k) and not any(v < block for v in z)


def events(pool, block=None):
    ev = []
    for k in KS:
        for i, p in enumerate(pool):
            gg, ss, z = R.pooled(p["g"], p["se"], k)
            ev.append({"i": i, "id": p["id"], "k": k, "target": R.YEARS[k], "gg": gg, "z": z, "fam": p["fam2"],
                       "old": R.season_ok(p["g"], p["se"], k), "new": new_ok(p["g"], p["se"], k, block),
                       "next": float(p["g"][k]), "next_z": float(p["g"][k] / p["se"][k])})
    return ev


def cell(ev):
    m, se = R.boot([e["next"] for e in ev], [e["fam"] for e in ev])
    r = lambda x: None if x is None else round(x, 4)
    out = {"n": len(ev), "fams": len({e["fam"] for e in ev}),
           "measured": r(float(np.mean([e["gg"] for e in ev]))) if ev else None, "next": r(m), "next_se": r(se),
           "share_pos": r(float(np.mean([e["next"] > 0 for e in ev]))) if ev else None,
           "next_clearly_worse": sum(e["next_z"] < P.SEASON_BLOCK_Z for e in ev), "by_target": {}}
    for y in (R.YEARS[k] for k in KS):
        sub = [e for e in ev if e["target"] == y]
        out["by_target"][str(y)] = {"n": len(sub), "next": r(float(np.mean([e["next"] for e in sub]))) if sub else None}
    return out


def stack(ev):
    """A family's first pass (its best z that season), as research_small_wins does."""
    first = {}
    for e in sorted(ev, key=lambda e: (e["k"], -e["z"])):
        first.setdefault(e["fam"], e)
    return list(first.values())


def run(pool, block=None):
    ev = events(pool, block)
    res = {}
    for name, bar in BARS.items():
        hit = [e for e in ev if bar(e["gg"], e["z"])]
        old, new = [e for e in hit if e["old"]], [e for e in hit if e["new"]]
        res[name] = {"old": cell(old), "new": cell(new),
                     "old_stack": cell(stack(old)), "new_stack": cell(stack(new)),
                     "new_only": cell([e for e in hit if e["new"] and not e["old"]]),
                     "old_only": cell([e for e in hit if e["old"] and not e["new"]]),
                     "new_only_ids": sorted({e["id"] for e in hit if e["new"] and not e["old"]})[:40]}
    return res


def reproduce(res, saved):
    """The OLD figures must equal research_small_wins.json's, to rounding."""
    bad = []
    for name, key in SAVED.items():
        s, o, st = saved[key], res[name]["old"], res[name]["old_stack"]
        for a, b, what in ((o["n"], s["passes"], "passes"), (o["fams"], s["fams"], "fams"), (o["next"], s["next_mean"], "next"),
                           (o["measured"], s["observed"], "measured"), (o["next_se"], s["next_se"], "next_se"),
                           (st["n"], s["stack_n"], "stack_n"), (st["next"], s["stack_next_mean"], "stack_next")):
            if a is None or b is None or abs(a - b) > 6e-5:
                bad.append(f"{name} {what}: replay {a} saved {b}")
    return bad


def main():
    pool = R.harvest()
    saved = json.loads(R.OUT.read_text())["replay"]["all"]
    res = run(pool)
    bad = reproduce(res, saved["bars"])
    if bad or len(pool) != saved["n"]:
        print("NOT REPRODUCED", len(pool), saved["n"], bad)
        sys.exit(1)
    sens = {str(b): {n: {k: {"n": v[k]["n"], "next": v[k]["next"], "next_se": v[k]["next_se"]} for k in ("new", "new_only", "old_only")}
                     for n, v in run(pool, b).items()} for b in (-1.5, -2.5)}
    sw = res["small win (z>2)"]
    summary = {"decision": "diagnostic, never deciding", "rule": P.RULE, "pool": len(pool), "old_reproduced": True,
               "unit": "% of MAE, next season; no pick-right in the harvest"}
    for name, tag in (("2-SE (z>2, >=0.5%)", "2se"), ("small win (z>2)", "small")):
        v = res[name]
        for k in ("old", "new", "new_only", "old_only"):
            summary[f"{tag}_{k}"] = {x: v[k][x] for x in ("n", "fams", "measured", "next", "next_se")}
    summary["small_new_only_by_target"] = {y: d["next"] for y, d in sw["new_only"]["by_target"].items()}
    out = {"summary": summary, "bars": res, "block_sensitivity": sens, "years": R.YEARS, "block_z": P.SEASON_BLOCK_Z,
           "old": "research_small_wins.season_ok", "source": "reports/research_small_wins.json (pool, saved OLD figures)"}
    OUT.write_text(json.dumps(out, indent=1))
    f = lambda x: "n/a" if x is None else f"{x:+.3f}"
    for name, v in res.items():
        print("==", name)
        for k in ("old", "new", "old_stack", "new_stack", "new_only", "old_only"):
            c = v[k]
            print(f"  {k:10s} n {c['n']:4d} fams {c['fams']:3d} measured {f(c['measured'])} next {f(c['next'])} (se {f(c['next_se'])}) "
                  f"share+ {c['share_pos']} next z<-2: {c['next_clearly_worse']} | " +
                  " ".join(f"{y}: {d['n']} {f(d['next'])}" for y, d in c["by_target"].items()))
    print("sensitivity", json.dumps(sens))
    return out


if __name__ == "__main__":
    main()
