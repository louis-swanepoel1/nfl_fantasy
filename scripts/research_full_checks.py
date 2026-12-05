"""Retired 5 Dec 2026: expert ranks removed (owner; reports/remove_expert_ranks.md). The rank inputs this script
measured are no longer in own_model or keepers; kept as the record, it may measure nothing now.

Full checks, 3 Dec 2026 (offline; numpy). Writes reports/research_full_checks_2026_12_03.json.

    python scripts/research_full_checks.py [--reuse] [--only a b] [--stack NAME ...]

Rows are rebuilt from raw data (own_model.add_fields on every week, into a private file), the
champion (own_model.FEATURES, CALIB_MODE as live) is walked rolling origin 2021-26, and every
comparison is on identical graded rows, paired, SEs clustered by team-game, seasons pooled with equal
weights. The no-change control must be exactly 0, and a second walk of the champion must equal the first.

Part A: four pre-named small-win candidates (reports/research_small_wins.md), one variant each, judged
        by protocol.verdict with no sound-path reason (so only the 2-SE and small-win paths can adopt):
          te_yacoe    TE + ngs_yacoe (scripts/ngs.py: YAC over expected a catch, volume-weighted, shrunk)
          te_return   TE + rr_on, rr_since (research_return_ramp.columns: return games 2-5, games since)
          rb_3d       RB + rb_3d (research_rb: third/fourth-down share of his touches, last 6 games)
          te_interp   TE median shift "interp" (the champion) against the "step" offsets (re-confirmation)
        Candidates that pass are stacked in order of z: each next one is tested on top of those before.
Part B: the adopted groups whose keep-z was under 1 (reports/challenger_evidence.json): the champion
        against the champion without the group ("keep" gain: + = the group helps). Report only.
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import sys
import time
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import calibrate as C  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import own_views as V  # noqa: E402
import protocol as P  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

OUT = ROOT / "reports" / "research_full_checks_2026_12_03.json"
ROWS = CACHE / "full_checks_rows.json.gz"
ALL = OM.POSITIONS

A_CANDIDATES = {   # name: (position, added inputs)
    "te_yacoe": ("TE", ["ngs_yacoe"]),
    "te_return": ("TE", ["rr_on", "rr_since"]),
    "rb_3d": ("RB", ["rb_3d"]),
}
B_GROUPS = [   # (position, group, inputs removed, path it was adopted on, source)
    ("QB", "matchup", ["opp_allowed"], "original design (matrix QB inputs; never tested alone)", "reports/own_model.md"),
    ("WR", "matchup", ["opp_allowed"], "original design (_SKILL_BASE)", "reports/own_model.md"),
    ("DEF", "new_qb_opponent", ["def_nq_late"], "sound", "reports/def_newqb.json"),
    ("WR", "expert_ros", list(OM._ECR_ROS), "2-SE (the set of three, chosen rolling origin)", "reports/research_2026_11_29.md"),
    ("TE", "breakouts", list(OM._TR_TE), "sound", "reports/own_model_breakout.json"),
    ("RB", "expert_preseason", list(OM._ECR_PRE), "2-SE (the set of three, chosen rolling origin)", "reports/research_2026_11_29.md"),
    ("RB", "qb_volume", ["om_qvol", "om_qcr"], "sound", "reports/own_model_exp2.json"),
    ("RB", "breakouts", list(OM._TR_RB), "sound", "reports/own_model_breakout.json"),
    ("TE", "matchup", ["opp_allowed"], "original design (_SKILL_BASE)", "reports/own_model.md"),
    ("WR", "breakouts", list(OM._TR_WR), "sound", "reports/own_model_breakout.json"),
    ("RB", "matchup", ["opp_allowed"], "original design (_SKILL_BASE)", "reports/own_model.md"),
]


def log(*a):
    print(*a, flush=True)


def rebuilt_rows(reuse: bool) -> list[dict]:
    if reuse and ROWS.exists():
        return json.loads(gzip.decompress(ROWS.read_bytes()))["rows"]
    rows = C.load_rows()
    hist = E.history_from_cache()
    ids = E.sleeper_to_gsis()
    by_sw = defaultdict(list)
    for r in rows:
        by_sw[(r["season"], r["week"])].append(r)
    t = time.time()
    for _, rs in sorted(by_sw.items()):
        OM.add_fields(rs, hist, lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or ""))
    log(f"rows rebuilt from raw data ({time.time() - t:.0f}s), {len(rows)} rows")
    if ROWS.exists():
        ROWS.unlink()        # never write through a hard link
    ROWS.write_bytes(gzip.compress(json.dumps({"rows": rows}).encode(), 5))
    return rows


def rows_vs_cache(rows) -> dict:
    """How the rebuilt rows differ from the cached quick-check rows (own_model_rows.json.gz)."""
    p = CACHE / "own_model_rows.json.gz"
    if not p.exists():
        return {"cached": False}
    old = json.loads(gzip.decompress(p.read_bytes()))["rows"]
    if len(old) != len(rows):
        return {"cached": True, "n_cached": len(old), "n_rebuilt": len(rows)}
    diff = defaultdict(int)
    for a, b in zip(old, rows):
        for k in OM.NEW_FIELDS:
            x, y = a.get(k), b.get(k)
            if x == y:
                continue
            try:
                if x is not None and y is not None and abs(float(x) - float(y)) <= 1e-9:
                    continue
            except (TypeError, ValueError):
                pass
            diff[k] += 1
    return {"cached": True, "rows": len(rows), "fields_differing": dict(sorted(diff.items(), key=lambda kv: -kv[1]))}


# ---------------------------------------------------------------------------
# Candidate columns (all point-in-time: only games before the row's week)
# ---------------------------------------------------------------------------
def col_yacoe(lab) -> dict:
    import ngs as NG
    ng = NG.NGS(NG.load())
    D = lab.D
    x = np.zeros(D.n)
    for i, r in enumerate(D.rows):
        if r["pos"] in OM.SKILL:
            x[i] = ng.features(lab.key[i], r["season"], r["week"])["ngs_yacoe"]
    return {"ngs_yacoe": x}


def col_return(lab, hist) -> dict:
    import research_return_ramp as RR
    cols, _ = RR.columns(SimpleNamespace(D=lab.D, hist=hist, lab=lab))
    return {"rr_on": cols["rr_on"], "rr_since": cols["rr_since"]}


def col_3d(lab, hist) -> dict:
    """research_rb.rb_columns' rb_3d: third/fourth-down touches over all touches (rushes + targets, play
    by play) in his last 6 games this season (4+), else his last 6 since last season."""
    import research_rb as RB
    for s in range(2020, P.CURRENT + 1):     # rebuild the per-season aggregates from the raw play by play
        f = CACHE / f"rb_down_{s}.json"
        if f.exists() and (CACHE / "pbp_raw" / f"play_by_play_{s}.csv.gz").exists():
            f.unlink()
    td = RB.third_down_touches()
    D = lab.D
    x = np.zeros(D.n)
    for i in np.where(D.pos == "RB")[0]:
        g, s, w = lab.key[i], int(D.season[i]), int(D.week[i])
        past = [(k, v) for k, v in hist.before(g, s, w) if k[0] >= s - 1] if g else []
        if not past:
            continue
        cur = [(k, v) for k, v in past if k[0] == s][-6:]
        win = cur if len(cur) >= 4 else past[-6:]
        t3 = [td.get((g, k[0], k[1])) for k, _ in win]
        t3 = [v for v in t3 if v]
        tot = sum(v[2] for v in t3)
        x[i] = sum(v[0] for v in t3) / tot if tot else 0.0
    return {"rb_3d": x}


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------
def walk(lab, pos, names=None, override=None, opts=None):
    """The champion with one position re-walked (names: its inputs; override: extra columns)."""
    return lab.walk(names_fn=lambda p: names if names is not None else OM.FEATURES[p], override=override,
                    positions=(pos,), opts=opts)


def score(lab, a, b, pos) -> dict:
    """b against a at one position (+ = b better): per season, pooled, protocol.verdict, the event subsets
    and the player-season view."""
    D = lab.D
    tab = E.by_pos_season(D, a, b, positions=(pos,))[pos]
    v = P.verdict(tab["seasons"], None, None)
    scored = D.graded & np.isin(D.season, E.TARGETS) & (D.pos == pos)
    ev = {k: C.compare(D, a, b, scored & m) for k, m in lab.ev.items()}
    ps = V.player_season_view(lab.items({"a": a, "b": b}, pos=(pos,)), "a", "b")
    changed = scored & ~np.isnan(a) & ~np.isnan(b) & (np.abs(np.nan_to_num(a) - np.nan_to_num(b)) > 1e-9)
    return {"pos": pos, "pooled": tab["pooled"],
            "seasons": {int(Y): {k: d.get(k) for k in ("n", "gain", "se", "z", "pct", "mae_a", "mae_b")}
                        for Y, d in tab["seasons"].items()},
            "verdict": {k: v[k] for k in ("adopt", "path", "two_se", "small_win", "watch", "wins_or_ties",
                                          "expected_realised", "realised_factor")},
            "still_holds": P.still_holds(tab["seasons"]),
            "events": {k: {kk: d.get(kk) for kk in ("n", "pct", "z")} for k, d in ev.items()},
            "player_season": {side: {k: ps[side].get(k) for k in ("late_gain", "late_se", "late_z")}
                              for side in ("over", "under")},
            "rows_changed": int(changed.sum()), "rows": int(scored.sum())}


def line(name, s):
    p = s["pooled"]
    ss = " ".join(f"{Y % 100}:{100 * (d['pct'] or 0):+.2f}({d['z']})" for Y, d in s["seasons"].items())
    ev = " ".join(f"{k}:{100 * (d.get('pct') or 0):+.2f}({d.get('z')},n{d.get('n')})" for k, d in s["events"].items())
    return (f"{name:28s} {s['pos']} {100 * (p['pct'] or 0):+.3f}% z {p['z']} W/T {s['verdict']['wins_or_ties']} "
            f"path {s['verdict']['path']} | {ss} | {ev}")


def save(res):
    OUT.write_text(json.dumps(E._clean(res), indent=1, default=str))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reuse", action="store_true", help="reuse the rebuilt rows of an earlier run")
    ap.add_argument("--only", nargs="*", default=None, help="a, b")
    ap.add_argument("--tag", default=None, help="store this run's parts under <part>_<tag> (a re-run after wiring)")
    a = ap.parse_args()
    t0 = time.time()
    rows = rebuilt_rows(a.reuse)
    res = json.loads(OUT.read_text()) if OUT.exists() else {}
    res["protocol"] = ("rows rebuilt from raw data (own_model.add_fields on every week); rolling origin 2021-26, each "
                       "week from a model fitted on earlier weeks only; identical graded rows; paired SEs clustered by "
                       "team-game; seasons pooled with equal weights")
    if not a.reuse:
        res["rows_vs_cache"] = rows_vs_cache(rows)
        log("rows vs cached:", json.dumps(res["rows_vs_cache"])[:600])
    E.augmented_rows = lambda log=print: rows     # the Lab reads the rebuilt rows, never the shared cache
    import own_model_exp2 as X2
    lab = X2.Lab(lambda *x: None)
    D, base = lab.D, lab.R.base
    hist = E.history_from_cache()
    log(f"champion walked ({time.time() - t0:.0f}s), {D.n} rows; CALIB_MODE {OM.CALIB_MODE}; FIELDS_VERSION {OM.FIELDS_VERSION}")
    suffix = f"_{a.tag}" if a.tag else ""
    tab = E.by_pos_season(D, base, base.copy(), positions=ALL)
    again = E.walk(D, lab.cols, lambda p: OM.FEATURES[p])
    res["control" + suffix] = {
        "zero": all(not (tab[p]["pooled"].get("gain") or 0) and not (tab[p]["pooled"].get("z") or 0) for p in ALL + ("ALL",)),
        "second_walk_identical": bool(np.array_equal(np.nan_to_num(again, nan=-9e9), np.nan_to_num(base, nan=-9e9))),
        "champion_mae": {p: tab[p]["pooled"]["mae_a"] for p in ALL}, "rows": {p: tab[p]["pooled"]["n"] for p in ALL},
        "features": {p: list(OM.FEATURES[p]) for p in ALL}, "calib_mode": OM.CALIB_MODE}
    log("control:", res["control" + suffix]["zero"], res["control" + suffix]["second_walk_identical"],
        res["control" + suffix]["champion_mae"])
    save(res)

    if not a.only or "a" in a.only:
        out = {}
        cols = {}
        cand = {k: v for k, v in A_CANDIDATES.items() if not all(n in OM.FEATURES[v[0]] for n in v[1])}
        if "te_yacoe" in cand:
            cols.update(col_yacoe(lab))
        if "te_return" in cand:
            cols.update(col_return(lab, hist))
        if "rb_3d" in cand:
            cols.update(col_3d(lab, hist))
        log(f"candidate columns ({time.time() - t0:.0f}s)")
        preds = {}
        for name, (pos, names) in cand.items():
            preds[name] = walk(lab, pos, OM.FEATURES[pos] + names, cols)
            out[name] = score(lab, base, preds[name], pos)
            out[name]["inputs"] = names
            log(line(name, out[name]))
        step = walk(lab, "TE", opts={"calib_mode": "step"})
        out["te_interp"] = score(lab, step, base, "TE")       # the adopted shift against the step offsets
        out["te_interp"]["inputs"] = ["CALIB_MODE interp (champion) vs step"]
        log(line("te_interp", out["te_interp"]))
        # stacking: the passers in order of z, each on top of those before it (per position)
        passed = sorted([n for n in cand if out[n]["verdict"]["adopt"]], key=lambda n: -out[n]["pooled"]["z"])
        stack, cur, held = {}, {}, {}
        for n in passed:
            pos, names = cand[n]
            if pos not in held:
                held[pos], cur[pos] = [], base
                stack[n] = {"on_top_of": [], "same_as_single": True, "adopt": True}
                held[pos] += names
                cur[pos] = preds[n]
                continue
            b = walk(lab, pos, OM.FEATURES[pos] + held[pos] + names, cols)
            s = score(lab, cur[pos], b, pos)
            s["on_top_of"] = list(held[pos])
            log(line(f"{n} on top", s))
            stack[n] = s
            if s["verdict"]["adopt"]:
                held[pos] += names
                cur[pos] = b
        res["A" + suffix] = {"candidates": out, "order": passed, "stack": stack, "held": held}
        save(res)

    if not a.only or "b" in a.only:
        out = {}
        for pos, grp, inputs, path, src in B_GROUPS:
            if not all(n in OM.FEATURES[pos] for n in inputs):
                out[f"{pos}|{grp}"] = {"skipped": "not all inputs are in the champion"}
                continue
            without = walk(lab, pos, [n for n in OM.FEATURES[pos] if n not in inputs])
            s = score(lab, without, base, pos)       # + = keeping the group helps
            s.update(inputs=inputs, adopted_on=path, source=src)
            out[f"{pos}|{grp}"] = s
            log(line(f"keep {pos} {grp}", s))
            res["B" + suffix] = out
            save(res)
    log(f"wrote {OUT} ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
