"""Median fit, round 2 (3 Dec 2026; offline, numpy): the model as wired against the mean fit + shift at
every position, the sound-path conditions per position, the family test, the matrix benchmark, and the
no-ranks model's median fit on all rows. Adds "round2" to reports/research_median_fit.json.

    python scripts/research_median_round2.py

No new variant: "as wired" is own_model.FIT_MODE (the median fit where the model has its NEEDS inputs),
"before" is the same walk with fit_mode mean_shift everywhere. Sound path (protocol.SOUND_Z): pooled z,
2026 z and every event subset's z all >= -1.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import calibrate as C  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import protocol as P  # noqa: E402
import research_full_checks as FC  # noqa: E402
import research_median_fit as MF  # noqa: E402
from sources import ROOT  # noqa: E402

OUT = ROOT / "reports" / "research_median_fit.json"
SKILL = ("RB", "WR", "TE")
REASON = "we are graded on absolute error, so fit absolute error (owner, 3 Dec 2026)"


def sound(s):
    """The sound path's conditions for one position's score (FC.score)."""
    z = {"pooled": s["pooled"]["z"], "2026": s["seasons"][P.CURRENT]["z"],
         **{f"event:{k}": d.get("z") for k, d in s["events"].items() if d.get("n")}}
    return {"z": z, "meets": all(v is not None and v >= P.SOUND_Z for v in z.values()),
            "worst": min(z.items(), key=lambda kv: kv[1] if kv[1] is not None else -99)}


def brief(s):
    return {"pct": s["pooled"]["pct"], "z": s["pooled"]["z"], "mae_before": s["pooled"].get("mae_a"),
            "mae_after": s["pooled"].get("mae_b"), "seasons": {Y: (d["pct"], d["z"]) for Y, d in s["seasons"].items()},
            "events": s["events"], "player_season": s["player_season"], "wins_or_ties": s["verdict"]["wins_or_ties"],
            "path_without_reason": s["verdict"]["path"], "sound": sound(s)}


def main():
    rows = FC.rebuilt_rows(True)
    E.augmented_rows = lambda log=print: rows
    import own_model_exp2 as X2
    lab = X2.Lab(lambda *x: None)
    D, cols, base = lab.D, lab.cols, lab.R.base
    old = E.walk(D, cols, lambda p: OM.FEATURES[p], opts={"fit_mode": "mean_shift"})
    mean = E.walk(D, cols, lambda p: OM.FEATURES[p], calib=False)
    res = {"fit_mode": dict(OM.FIT_MODE), "reason": REASON, "positions": {}}
    for pos in OM.POSITIONS:
        s = FC.score(lab, old, base, pos)
        res["positions"][pos] = brief(s)
        need = [n for n in OM.FEATURES[pos] if n in OM.NEEDS]
        m = D.graded & np.isin(D.season, E.TARGETS) & (D.pos == pos) & ~np.isnan(base)
        res["positions"][pos]["rows"] = int(m.sum())
        res["positions"][pos]["rows_on_the_no_ranks_model"] = int((m & ~cols.present(need)).sum()) if need else 0
        far = m & (mean - base >= 3.0)
        res["positions"][pos]["median_3_below_mean"] = {
            "rows": int(far.sum()), "before_rows": int((m & (mean - old >= 3.0)).sum()),
            "in_2026": int((far & (D.season == P.CURRENT)).sum()),
            "mae_before": round(float(np.abs(D.actual[far] - old[far]).mean()), 3) if far.any() else None,
            "mae_after": round(float(np.abs(D.actual[far] - base[far]).mean()), 3) if far.any() else None}
        print(pos, json.dumps({k: res["positions"][pos][k] for k in ("pct", "z", "sound", "rows_on_the_no_ranks_model",
                                                                     "median_3_below_mean")}, default=str), flush=True)
    fam = E.by_pos_season(D, old, base, positions=SKILL)["ALL"]
    res["family"] = {"pooled": fam["pooled"], "seasons": {Y: (d["pct"], d["z"]) for Y, d in fam["seasons"].items()}}
    print("family", fam["pooled"], flush=True)
    # the no-ranks model on ALL rows: its median fit against its mean fit + shift (not wired)
    saved = dict(OM.FEATURES)
    try:
        for pos in SKILL:
            OM.FEATURES[pos] = [n for n in saved[pos] if n not in OM.NEEDS]
        pr = MF.Walker(lab).walk(SKILL)
    finally:
        OM.FEATURES.update(saved)
    res["no_ranks_model_all_rows"] = {}
    for pos in SKILL:
        s = FC.score(lab, pr["ridge"], pr["lad"], pos)
        res["no_ranks_model_all_rows"][pos] = brief(s)
        print("no-ranks", pos, s["pooled"]["pct"], s["pooled"]["z"], json.dumps(sound(s), default=str), flush=True)
    live = E.baselines(D, lambda *a: None)["preds"]["live"]
    res["vs_matrix"] = {}
    for name, p in (("before", old), ("as_wired", base)):
        tab = E.by_pos_season(D, live, p, positions=OM.POSITIONS)
        res["vs_matrix"][name] = {}
        for pos in OM.POSITIONS:
            v = OM.switch_verdict(tab[pos]["seasons"])
            res["vs_matrix"][name][pos] = {"pct": tab[pos]["pooled"]["pct"], "z": tab[pos]["pooled"]["z"],
                                           "switch": v["switch"], "reasons": v["reasons"]}
            print("vs matrix", name, pos, res["vs_matrix"][name][pos], flush=True)
    out = json.loads(OUT.read_text())
    out["round2"] = E._clean(res)
    OUT.write_text(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
