"""Calib-season round 5, task 1: is the move the derived_qbstat switch makes in the QB bucket centres of
data/range_params.json and data/sim_params.json inside those tables' own fit noise?
(reports/registry/calib_season_r5_20261229.jsonl, idea calib_r5_tables, primary qb_switch_shift_inside_fit_noise.)

  python scripts/dev/calibseason/r5_noise.py --work W [--r4 R4] [--out noise.json] [--n 200]

W is a round-3 work folder that reproduces the committed files (rowsB/ownrows.json.gz, pgB/). R4 is round 4's pair
folder (step6_cmp.json, w_off/files/range_params_C.json, w_on/files/range_params_C.json).
Noise: 200 cluster-bootstrap refits a file (clusters = season-week, drawn with replacement over all seasons,
random.Random(20261229), the same seed for each file). Each refit is sim.fit on the resampled QB rows: the call
research_ranges.write_params (ranges=True, range weights on) and sim_fit.write_params (today's shares) make, without
the file writer; a position's marginal reads only its own rows, and the unresampled fit is checked against the
committed centres before anything is drawn. Deterministic; no tree or boosted model is refitted (0 seed arms, 1 run).
Also: leave-one-season-out spread of the same centres, and the card's p10/p50/p90 for a QB projected 5..25 from
round 4's switch-off and switch-on range tables. Not read by any build."""
from __future__ import annotations

import argparse
import gzip
import json
import random
import statistics
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (str(ROOT / "scripts"), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)

import derived_calib as DC  # noqa: E402
import sim  # noqa: E402

SEED, NB = 20261229, 200
R4 = "/tmp/claude-0/s/411218860976/scratchpad/r4t1"


def centres(rows, season, week, ranges):
    b = sim.fit(rows, season, week, ranges=ranges)["marginals"]["QB"]["buckets"]
    return [x["center"] for x in b]


def sim_rows(work: Path):
    """The rows sim_fit.py params fits on (its own loader), captured instead of written."""
    import sim_fit as SF
    got = {}
    orig, argv = SF.write_params, sys.argv
    SF.write_params = lambda rows, pr, t: got.update(rows=rows) or {}
    sys.argv = ["sim_fit.py", "params", "--work", str(work / "pgB")]
    try:
        SF.main()
    finally:
        SF.write_params, sys.argv = orig, argv
    rows = got["rows"]
    s = SF.CONFIRM_SEASON
    return rows, s, max(r["week"] for r in rows if r["season"] == s) + 1


def study(rows, season, week, ranges, committed, n):
    full = centres(rows, season, week, ranges)
    com = [b["center"] for b in committed["marginals"]["QB"]["buckets"]]
    assert [round(x, 3) for x in full] == [round(x, 3) for x in com], (full, com)   # the committed table's own fit
    qb = [r for r in rows if r["pos"] == "QB"]
    assert centres(qb, season, week, ranges) == full          # QB's marginal reads QB rows only
    by = defaultdict(list)
    for r in qb:
        by[(r["season"], r["week"])].append(r)
    keys = sorted(by)
    rng = random.Random(SEED)
    boots, odd = [], 0
    for _ in range(n):
        draw = [r for k in rng.choices(keys, k=len(keys)) for r in by[k]]
        c = centres(draw, season, week, ranges)
        if len(c) != len(full):
            odd += 1            # a thin level merged: a different bucket count, not comparable
            continue
        boots.append(c)
    loso = {}
    for s in sorted({r["season"] for r in qb}):
        c = centres([r for r in qb if r["season"] != s], season, week, ranges)
        loso[str(s)] = c if len(c) == len(full) else None
    return {"committed": com, "clusters": len(keys), "qb_rows": len(qb), "refits": len(boots), "refits_other_bucket_count": odd,
            "boot_sd": [statistics.stdev(b[i] for b in boots) for i in range(len(full))],
            "boot_mean": [statistics.fmean(b[i] for b in boots) for i in range(len(full))],
            "loso": loso}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--r4", default=R4)
    ap.add_argument("--out")
    ap.add_argument("--n", type=int, default=NB)
    a = ap.parse_args()
    work, r4 = Path(a.work), Path(a.r4)
    cmp = json.loads((r4 / "step6_cmp.json").read_text())
    out = {"seed": SEED, "n": a.n, "runs": 1, "seed_arms": 0, "work": str(work), "files": {}}
    own = json.loads(gzip.decompress((work / "rowsB" / "ownrows.json.gz").read_bytes()))
    season = max(r["season"] for r in own)
    week = max(r["week"] for r in own if r["season"] == season) + 1
    prs, ps, pw = sim_rows(work)
    on0 = DC.ON
    res = {}
    try:
        DC.ON = {**on0, "sim.RANGE_SEASON_SHARE": True}       # the card range's weights, as the committed file was made
        res["range_params"] = study(own, season, week, True, json.loads((ROOT / "data" / "range_params.json").read_text()), a.n)
    finally:
        DC.ON = on0
    res["sim_params"] = study(prs, ps, pw, False, json.loads((ROOT / "data" / "sim_params.json").read_text()), a.n)
    worst = 0.0
    for name, key in (("range_params", "range_offon"), ("sim_params", "sim_offon")):
        st, rowsout = res[name], []
        for i, c in enumerate(st["committed"]):
            off, on = cmp[key]["qb_centers"].get(f"marginals.QB.buckets[{i}].center", [None, None])
            shift = 0.0 if off is None else round(on - off, 6)   # a centre step6 does not list did not move
            sd = st["boot_sd"][i]
            lo = [v[i] for v in st["loso"].values() if v]
            ratio = abs(shift) / sd
            worst = max(worst, ratio)
            rowsout.append({"bucket": i, "committed": c, "r4_off": off, "r4_on": on, "shift": shift, "boot_sd": round(sd, 4),
                            "ratio": round(ratio, 3), "boot_mean": round(st["boot_mean"][i], 4),
                            "loso_min": round(min(lo), 3), "loso_max": round(max(lo), 3),
                            "loso_sd": round(statistics.stdev(lo), 4), "loso_seasons": len(lo)})
        out["files"][name] = {"buckets": rowsout, **{k: st[k] for k in ("clusters", "qb_rows", "refits", "refits_other_bucket_count")},
                              "loso": st["loso"]}
    out["worst_ratio"] = round(worst, 3)
    out["verdict"] = "PASS" if worst <= 2 else "FAIL"
    # the card: p10/p50/p90 for a QB at 5..25, round 4's switch-off against switch-on range table
    tabs = {k: sim.load_range_params(path=r4 / f"w_{k}" / "files" / "range_params_C.json") for k in ("off", "on")}
    pts, big = [], 0.0
    for proj in (5, 10, 15, 20, 25):
        q = {k: sim.published_range("QB", float(proj), 1.0, range_params=tabs[k]) for k in tabs}
        d = {x: round(q["on"][x] - q["off"][x], 3) for x in ("p10", "p50", "p90")}
        big = max(big, max(abs(v) for v in d.values()))
        pts.append({"proj": proj, "off": {x: q["off"][x] for x in d}, "on": {x: q["on"][x] for x in d}, "move": d})
    out["qb_range_points"] = {"rows": pts, "largest_move": round(big, 3)}
    # NOT registered (added after the drift finding, reports/calib_season_on.md "Round 5, task 1"): round 4's "off"
    # rows carried the switched-on 2021-25 QB rows, so its on-minus-off shift holds only 2026's part of the switch.
    # The whole move = round 4's on table against the committed table (made on switch-off rows, round 3).
    whole, wworst = {}, 0.0
    for name, key in (("range_params", "range"), ("sim_params", "sim")):
        rowsout = []
        for b in out["files"][name]["buckets"]:
            k = f"marginals.QB.buckets[{b['bucket']}].center"
            on = cmp[f"{key}_offon"]["qb_centers"].get(k, [None, None])[1]
            if on is None:
                on = cmp[f"{key}_committed_off"]["qb_centers"].get(k, [None, b["committed"]])[1]
            sh = round(on - b["committed"], 6)
            ratio = abs(sh) / b["boot_sd"]
            wworst = max(wworst, ratio)
            rowsout.append({"bucket": b["bucket"], "committed": b["committed"], "r4_on": on, "shift": sh,
                            "boot_sd": b["boot_sd"], "ratio": round(ratio, 2)})
        whole[name] = rowsout
    com_tab = sim.load_range_params(path=ROOT / "data" / "range_params.json")
    cpts, cbig = [], 0.0
    for proj in (5, 10, 15, 20, 25):
        q = {"committed": sim.published_range("QB", float(proj), 1.0, range_params=com_tab),
             "on": sim.published_range("QB", float(proj), 1.0, range_params=tabs["on"])}
        d = {x: round(q["on"][x] - q["committed"][x], 3) for x in ("p10", "p50", "p90")}
        cbig = max(cbig, max(abs(v) for v in d.values()))
        cpts.append({"proj": proj, "committed": {x: q["committed"][x] for x in d}, "on": {x: q["on"][x] for x in d}, "move": d})
    out["not_registered_committed_vs_r4_on"] = {"files": whole, "worst_ratio": round(wworst, 2),
                                                "over_2sd": sum(r["ratio"] > 2 for f in whole.values() for r in f),
                                                "qb_range_points": {"rows": cpts, "largest_move": round(cbig, 3)}}
    txt = json.dumps(out, indent=1)
    if a.out:
        Path(a.out).write_text(txt)
    print(json.dumps({"verdict": out["verdict"], "worst_ratio": out["worst_ratio"], "largest_range_move": big}))
    for name, f in out["files"].items():
        for b in f["buckets"]:
            print(name, b)
    print("not registered, committed -> r4 on:", json.dumps(out["not_registered_committed_vs_r4_on"]))


if __name__ == "__main__":
    main()
