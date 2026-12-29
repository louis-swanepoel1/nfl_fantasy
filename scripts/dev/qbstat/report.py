"""Merge QBSTAT_OUT/res_*.json into reports/research_qb_statline.json (key t1) and print the table.

    python scripts/dev/qbstat/report.py"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import walk as W  # noqa: E402

REPORT = W.ROOT / "reports" / "research_qb_statline.json"


def main():
    doc = json.loads(REPORT.read_text()) if REPORT.exists() else {}
    ctl = json.loads((W.OUT / "control.json").read_text()) if (W.OUT / "control.json").exists() else None
    t1 = {"control": ctl, "constants": {}, "not_done": [],
          "method": "registry reports/registry/qb_statline_20261228.jsonl; harness scripts/dev/qbstat/",
          "switches_on": "own_model as on this branch: FIT_MODE QB mean_shift, CALIB_MODE interp, derived_calib QB "
                         "ridge 1000 (DERIVED_R4 True), DERIVED_QB False; no seeded fit, so one run (no three-seed rule)",
          "seasons": {"each_in_check": list(range(2021, 2027)), "pooled_only": list(range(2013, 2021)),
                      "left_out": [], "note": "2013-20 inputs exist (.cache/seasonwt/work_F2012, .cache/longhist rows)"}}
    print("constant | today | derived | miss size change (pooled, + better) | pick-right change | verdict | outcome")
    for c in W.TODAY:
        f = W.OUT / f"res_{c}.json"
        if not f.exists():
            t1["not_done"].append(c)
            print(f"{c} | {W.TODAY[c]} | - | - | - | - | NOT-DONE")
            continue
        r = json.loads(f.read_text())
        g, lo, hi = r["grid"], *r["opt_interval"]
        notes = []
        if r["outcome"] == "DERIVED-OFF":
            if (r["primary"]["pooled"].get("gain") or 0) <= 0:
                notes.append("passes the sound bar (z >= -1) with a nested gain at or below 0: no measured improvement")
            elif (r["primary"]["pooled"].get("z") or 0) < 1:
                notes.append("the nested gain is inside the noise (z under 1)")
            if c.endswith("SEASON_WEIGHT") and r["pick_2027"] > 1:
                notes.append("the pick is past the bound d = 1 (an older season would count MORE than this one): "
                             "read the plateau centre (1.0: seasons at equal weight) before wiring")
            if lo <= g[1] and hi >= g[-2]:
                notes.append("the pooled optimum's bootstrap interval spans nearly the whole grid: not identified")
            if not r.get("served", True):
                notes.append("component result only: nothing served reads qb_rush, so no served number would change")
        r["caution"] = notes
        t1["constants"][c] = r
        p, pr = r["primary"]["pooled"], r["primary"]["pick_right"]
        z = lambda x: "n/a" if x is None else f"{x:+.2f}"      # noqa: E731
        print(f"{c} | {r['today']} | pick27 {r['pick_2027']} opt {r['pooled_opt']} {r['opt_interval']} plateau "
              f"{r['plateau_centre']} | {p.get('gain', 0):+.4f} ({100 * (p.get('pct') or 0):+.2f}%, z {z(p.get('z'))}) | "
              f"{100 * pr['diff']:+.2f}pp (z {z(pr['z'])}) | {r['verdict']['verdict']} | {r['outcome']}"
              + ("" if r.get("served", True) else " [component only]") + (" CAUTION: " + "; ".join(notes) if notes else ""))
    t1["rush_copy_follows"] = ("not run as a separate arm: qb_rush is read by nothing served, so moving its copies of "
                               "QB_GAMES, SEASON_WEIGHT, CAL_SEASONS and PRIOR_DB with qb_proj's changes no served "
                               "number; the diagnostic equals the primary exactly")
    doc["t1"] = t1
    REPORT.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
