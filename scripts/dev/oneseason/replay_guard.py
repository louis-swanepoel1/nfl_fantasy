"""One-season blocks: forward replay of the proposed adopt-and-guard wording (research only).

Scores the pre-registered PRIMARY `adopt_and_guard_single_season` and the diagnostics
`variant_two_seasons_only`, `variant_latest_complete_always_blocks`, `variant_floor_z3`,
`count_missed_by_one` (reports/registry/one_season_blocks.jsonl). Offline; numpy; fits nothing;
changes no rule, switch or data file. Imports the loaders of scripts/dev/seasonrule/replay.py.

    python3 scripts/dev/oneseason/replay_guard.py            # reports/one_season_blocks_replay.json
    python3 scripts/dev/oneseason/replay_guard.py --record   # also appends the registry results

At the end of season s a bar sees 2021..s; what it adopts is scored on season s+1.
TODAY (protocol.RULE): no seen season at z < protocol.SEASON_BLOCK_Z (every bar), and on the 2-SE
and small-win bars two thirds of the seen seasons won or tied.
PROPOSED: the same, but EXACTLY ONE seen season below the cut does not block (two or more do).
Clause (ii) (latest complete season with a measured cause) cannot be replayed: the primary reads it
as never blocking. Bars: 2-SE (pooled z > 2, >= 0.5%), small win (pooled z > 2), and a MECHANICAL
sound bar (pooled z >= -1 on the seen seasons, no count; the pool has no targeted rows and no
stated reason, a limit). Gains are % of the position's error (MAE); no pick-right in the pool.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "seasonrule"))
import protocol as P  # noqa: E402
import research_small_wins as R  # noqa: E402
import replay as RP  # noqa: E402  (loaders and the old/new season conditions; not edited)

OUT = ROOT / "reports" / "one_season_blocks_replay.json"
REG = ROOT / "reports" / "registry" / "one_season_blocks.jsonl"
IDEA = "one_season_blocks"
KS = RP.KS
CUT = P.SEASON_BLOCK_Z
BARS = {  # name: (pooled test, needs the season count)
    "2-SE": (lambda gg, z: z > 2 and gg >= 0.5, True),
    "small win": (lambda gg, z: z > 2, True),
    "sound (mechanical)": (lambda gg, z: z >= P.SOUND_Z, False),
}
MIN_IDEAS, MIN_ADOPT = 5, 10          # registered: below either the replay is NOT TESTABLE
PASS_Z, PASS_WORSE = -1.0, 1.0 / 3.0  # registered PASS bars


def zs(p, k):
    return [x / s if s > 0 else (-99.0 if x < 0 else 0.0) for x, s in zip(p["g"][:k], p["se"][:k])]


# ---- season rules: each returns True when the seasons do not block (the count is separate) ----
def today(z):
    return not any(v < CUT for v in z)


def proposed(z):                       # the primary; clause (ii) never blocks
    return sum(v < CUT for v in z) <= 1


def latest_blocks(z):                  # variant: the latest seen (latest complete) season below the cut always blocks
    return sum(v < CUT for v in z) <= 1 and not z[-1] < CUT


def floor3(z):                         # variant: the primary plus a floor at z -3
    return sum(v < CUT for v in z) <= 1 and not any(v < -3.0 for v in z)


RULES = {"adopt_and_guard_single_season": proposed, "variant_two_seasons_only": proposed,
         "variant_latest_complete_always_blocks": latest_blocks, "variant_floor_z3": floor3, "control_no_change": today}


def events(pool):
    ev = []
    for k in KS:
        for i, p in enumerate(pool):
            gg, ss, z = R.pooled(p["g"], p["se"], k)
            sz = zs(p, k)
            ev.append({"i": i, "id": p["id"], "k": k, "target": R.YEARS[k], "gg": gg, "z": z, "fam": p["fam2"], "sz": sz,
                       "ties": sum(v >= -P.TIE_SE for v in sz), "need": P.seasons_needed(k),
                       "below": [(R.YEARS[j], round(v, 2)) for j, v in enumerate(sz) if v < CUT],
                       "next": float(p["g"][k]), "next_z": float(p["g"][k] / p["se"][k]) if p["se"][k] > 0 else 0.0})
    return ev


def admits(e, bar, rule):
    test, count = BARS[bar]
    return bool(test(e["gg"], e["z"]) and (not count or e["ties"] >= e["need"]) and rule(e["sz"]))


def one_per_idea(ev):
    """One adoption per idea and decision season: the idea's best pooled z that season."""
    best = {}
    for e in sorted(ev, key=lambda e: (e["k"], e["fam"], -e["z"], e["id"])):
        best.setdefault((e["fam"], e["k"]), e)
    return list(best.values())


def cell(ev):
    m, se = R.boot([e["next"] for e in ev], [e["fam"] for e in ev])
    r = lambda x: None if x is None else round(float(x), 4)
    out = {"n": len(ev), "ideas": len({e["fam"] for e in ev}),
           "measured": r(np.mean([e["gg"] for e in ev])) if ev else None, "next": r(m), "next_se": r(se),
           "next_z": r(m / se) if ev and se else None,
           "share_pos": r(np.mean([e["next"] > 0 for e in ev])) if ev else None,
           "worse_again": sum(e["next_z"] < CUT for e in ev),
           "share_worse_again": r(np.mean([e["next_z"] < CUT for e in ev])) if ev else None, "by_target": {}}
    for y in (R.YEARS[k] for k in KS):
        sub = [e for e in ev if e["target"] == y]
        out["by_target"][str(y)] = {"n": len(sub), "ideas": len({e["fam"] for e in sub}),
                                    "next": r(np.mean([e["next"] for e in sub])) if sub else None,
                                    "worse_again": sum(e["next_z"] < CUT for e in sub)}
    return out


def verdict(c):
    """The registered verdict on the pooled new-only set (one adoption per idea and decision season)."""
    if c["ideas"] < MIN_IDEAS or c["n"] < MIN_ADOPT:
        return "NOT TESTABLE"
    if c["next_z"] is None:
        return "NOT TESTABLE"
    return "PASS" if c["next_z"] >= PASS_Z and c["share_worse_again"] < PASS_WORSE else "FAIL"


def score(ev, rule):
    out = {"bars": {}}
    union = {}
    for bar in BARS:
        now = [e for e in ev if admits(e, bar, today)]
        prop = [e for e in ev if admits(e, bar, rule)]
        new = [e for e in prop if not admits(e, bar, today)]
        lost = [e for e in now if not admits(e, bar, rule)]
        still = [e for e in ev if admits(e, bar, lambda z: True) and not admits(e, bar, rule)
                 and (not BARS[bar][1] or e["ties"] >= e["need"])]
        out["bars"][bar] = {"today": cell(now), "proposed": cell(prop), "new_only": cell(new),
                            "new_only_per_idea": cell(one_per_idea(new)), "other_way": cell(lost),
                            "still_blocked_by_season": cell(still)}
        for e in new:
            union[(e["i"], e["k"])] = e
    allnew = list(union.values())
    per = one_per_idea(allnew)
    out["pooled_new_only_all"] = cell(allnew)
    out["pooled_new_only"] = cell(per)
    out["verdict"] = verdict(out["pooled_new_only"])
    out["verdict_on_all_adoptions"] = verdict(out["pooled_new_only_all"])
    # the other honest reading of "one per idea and decision season": the idea's mean next-season gain
    fam_mean = {}
    for e in allnew:
        fam_mean.setdefault((e["fam"], e["k"]), []).append(e)
    means = [{"fam": f, "next": float(np.mean([x["next"] for x in v])), "gg": float(np.mean([x["gg"] for x in v])),
              "next_z": float(np.mean([x["next_z"] for x in v])), "target": v[0]["target"], "k": k}
             for (f, k), v in fam_mean.items()]
    out["pooled_new_only_idea_means"] = cell(means)
    out["adoptions"] = [{"id": e["id"], "idea": e["fam"], "decided_after": R.YEARS[e["k"] - 1], "pooled_gain": round(e["gg"], 4),
                         "pooled_z": round(e["z"], 2), "seen_z": [round(v, 2) for v in e["sz"]], "below": e["below"],
                         "next": round(e["next"], 4), "next_z": round(e["next_z"], 2),
                         "bars": [b for b in BARS if admits(e, b, rule) and not admits(e, b, today)]}
                        for e in sorted(per, key=lambda e: (e["k"], e["fam"]))]
    return out


def missed_by_one(ev):
    """Class (c): the pooled bar met, the season count missed by exactly one, no seen season below the cut."""
    out = {}
    for bar in ("2-SE", "small win"):
        hit = [e for e in ev if BARS[bar][0](e["gg"], e["z"]) and e["ties"] == e["need"] - 1 and today(e["sz"])]
        out[bar] = {"all": cell(hit), "per_idea": cell(one_per_idea(hit)),
                    "ids": sorted({e["id"] for e in hit})[:40]}
    return out


def sanity(pool, ev):
    """Today's rule must reproduce replay.md's table; the no-change control must give an empty new-only set."""
    saved = RP.run(pool)
    bad = []
    for bar, name in (("2-SE", "2-SE (z>2, >=0.5%)"), ("small win", "small win (z>2)")):
        mine, ref = cell([e for e in ev if admits(e, bar, today)]), saved[name]["new"]
        for a, b, what in ((mine["n"], ref["n"], "n"), (mine["ideas"], ref["fams"], "ideas"), (mine["next"], ref["next"], "next"),
                           (mine["next_se"], ref["next_se"], "next_se"), (mine["measured"], ref["measured"], "measured")):
            if a is None or b is None or abs(a - b) > 6e-5:
                bad.append(f"{bar} {what}: mine {a} replay.py {b}")
    want = {"2-SE": (118, 0.718), "small win": (165, 0.540)}
    for bar, (n, nx) in want.items():
        mine = cell([e for e in ev if admits(e, bar, today)])
        if mine["n"] != n or abs(mine["next"] - nx) > 6e-4:
            bad.append(f"{bar}: {mine['n']} {mine['next']} against replay.md {n} {nx}")
    ctl = score(ev, today)
    if ctl["pooled_new_only_all"]["n"] or any(v["new_only"]["n"] or v["other_way"]["n"] for v in ctl["bars"].values()):
        bad.append("no-change control has a non-empty new-only set")
    return bad


def main(argv):
    pool = R.harvest()
    ev = events(pool)
    bad = sanity(pool, ev)
    if bad or len(pool) != 873:
        print("SANITY FAILED", len(pool), bad)
        return 1
    res = {name: score(ev, rule) for name, rule in RULES.items()}
    res["variant_two_seasons_only"]["note"] = ("identical to the primary in the replay: the primary reads clause (ii) "
                                               "as never blocking, which is this variant's wording")
    miss = missed_by_one(ev)
    seen = {}
    for e in ev:
        n = len(e["below"])
        seen[n] = seen.get(n, 0) + 1
    out = {"idea": IDEA, "rule_today": P.RULE, "block_z": CUT, "pool": len(pool), "variant_seasons": len(ev),
           "sanity": "today's rule reproduces replay.py (2-SE 118, +0.718; small win 165, +0.540); the no-change control's new-only set is empty",
           "seen_seasons_below_cut": {str(k): v for k, v in sorted(seen.items())},
           "unit": "% of the position's error (MAE), next season, equal season weights; family bootstrap by idea; no pick-right in the pool",
           "registered_bars": {"pass_next_z": PASS_Z, "pass_share_worse_again_below": round(PASS_WORSE, 4),
                               "not_testable_below": {"ideas": MIN_IDEAS, "adoptions": MIN_ADOPT}},
           "results": res, "count_missed_by_one": miss}
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    f = lambda x: "n/a" if x is None else f"{x:+.3f}"
    for name, r in res.items():
        print("==", name, "->", r["verdict"], "(all adoptions:", r["verdict_on_all_adoptions"] + ")")
        rows = [(b + " " + k, v[k]) for b, v in r["bars"].items() for k in ("today", "proposed", "new_only", "new_only_per_idea", "other_way", "still_blocked_by_season")]
        rows += [("POOLED new only, all", r["pooled_new_only_all"]), ("POOLED new only, one per idea-season", r["pooled_new_only"]),
                 ("POOLED new only, idea means", r["pooled_new_only_idea_means"])]
        for lab, c in rows:
            print(f"  {lab:44s} n {c['n']:4d} ideas {c['ideas']:3d} meas {f(c['measured'])} next {f(c['next'])} se {f(c['next_se'])} z {f(c['next_z'])} "
                  f"worse again {c['worse_again']} | " + " ".join(f"{y}: {d['n']} {f(d['next'])}" for y, d in c["by_target"].items()))
    for bar, v in miss.items():
        c = v["all"]
        print("missed by one", bar, c["n"], c["ideas"], f(c["measured"]), f(c["next"]), f(c["next_se"]), c["worse_again"], c["by_target"])
    print("seen seasons below the cut per variant-season:", out["seen_seasons_below_cut"])
    if "--record" in argv:
        reg = P.Registry(str(REG))
        slim = lambda c: {k: c[k] for k in ("n", "ideas", "measured", "next", "next_se", "next_z", "worse_again", "share_worse_again")} | {
            "by_scored_season": {y: [d["n"], d["next"]] for y, d in c["by_target"].items()}}
        for name in RULES:
            if name == "control_no_change":
                continue
            r = res[name]
            reg.record(IDEA, name, {
                "verdict": r["verdict"], "pooled_new_only_one_per_idea_season": slim(r["pooled_new_only"]),
                "pooled_new_only_all_adoptions": slim(r["pooled_new_only_all"]),
                "pooled_new_only_idea_means": slim(r["pooled_new_only_idea_means"]),
                "per_bar_new_only": {b: slim(v["new_only"]) for b, v in r["bars"].items()},
                "other_way": {b: v["other_way"]["n"] for b, v in r["bars"].items()},
                "still_blocked_by_season": {b: slim(v["still_blocked_by_season"]) for b, v in r["bars"].items()},
                "control": "today's rule reproduces replay.py; the no-change control's new-only set is empty",
                "limits": "clause (ii) not replayable (read as never blocking); sound bar is mechanical (no targeted rows, no stated reason); no pick-right in the pool; the guard's firing is not replayable (no weekly rows)",
                "note": r.get("note"), "file": "reports/one_season_blocks_replay.json"})
        reg.record(IDEA, "count_missed_by_one", {b: {"all": slim(v["all"]), "per_idea": slim(v["per_idea"])} for b, v in miss.items()}
                   | {"note": "reported only; the primary does not loosen the count", "file": "reports/one_season_blocks_replay.json"})
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
