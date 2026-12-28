"""QB stat-line constants: the per-constant grids on the served QB number (task 1: qb_proj's nine).

    python scripts/dev/qbstat/grid.py register                 # every idea + its diagnostics, BEFORE any score
    python scripts/dev/qbstat/grid.py remake six|wide [CONST ...]   # qb_own re-made for every grid value not on disk
    python scripts/dev/qbstat/grid.py score [CONST ...]         # serve, nest, score, verdict, Registry.record
    python scripts/dev/qbstat/grid.py round2 CONST v1 v2 ...    # register added grid points (edge / half step)

Results: QBSTAT_OUT/res_<CONST>.json (report.py merges them into reports/research_qb_statline.json)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import walk as W  # noqa: E402

REFINE_FILE = HERE.parent / "refine.json"
GRIDS = {
    "qb_proj.DEF_EXP": [0.0, 0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 1.0, 1.25, 1.5],
    "qb_proj.TD_IMPLIED_EXP": [0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5],
    "qb_proj.K_ATT": [50, 100, 150, 200, 300, 450, 600, 900, 1500],
    "qb_proj.K_DEF": [50, 100, 200, 300, 400, 600, 800, 1600, 3200],
    "qb_proj.QB_GAMES": [4, 6, 8, 12, 16, 20, 24, 32, 48],
    "qb_proj.SEASON_WEIGHT": [0.0, 0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1.0, 1.25],
    "qb_proj.CAL_SEASONS": [1, 2, 3, 4, 5, 6, 8],
    "qb_proj.K_GAMES": [1, 2, 3, 4, 6, 8, 12, 18, 30],
    "qb_proj.PRIOR_DB": [1, 15, 30, 45, 60, 90, 120, 200, 400],
}
ORIGIN = {
    "qb_proj.DEF_EXP": "tuned on 2025 only (qb_proj_eval.GRID: 0, 0.5, 1 on raw MAE, three points)",
    "qb_proj.TD_IMPLIED_EXP": "tuned on 2025 only (qb_proj_eval.GRID: 0, 0.5, 1 on raw MAE, three points; the top of its grid)",
    "qb_proj.K_ATT": "tuned on 2025 only (qb_proj_eval.GRID: 150, 300, 600 on raw MAE, three points)",
    "qb_proj.QB_GAMES": "tuned on 2025 only (qb_proj_eval.GRID: 8, 16; the top of its grid)",
    "qb_proj.K_DEF": "chosen (no grid in qb_proj_eval or the reports)",
    "qb_proj.K_GAMES": "chosen (no grid in qb_proj_eval or the reports)",
    "qb_proj.PRIOR_DB": "chosen (no grid in qb_proj_eval or the reports)",
    "qb_proj.SEASON_WEIGHT": "chosen (no grid in qb_proj_eval or the reports)",
    "qb_proj.CAL_SEASONS": "chosen (no grid in qb_proj_eval or the reports)",
}
DIAG = ("pooled_opt", "cells", "six_season_only", "pick_right_close1", "raw_qb_own", "predict_only")
SOUND = "a prior, window or shrinkage read from the data it governs, chosen only on earlier seasons"
NOTE = {
    "qb_proj.SEASON_WEIGHT": " Searched as (1, d, d*d); the grid value is d (today 0.5). d = 1: an older season counts "
                             "as this one; 1.25 is past that bound, to let the curve fall.",
    "qb_proj.CAL_SEASONS": " Whole seasons only (no half step). The 2020-26 Universe starts in 2020, so 2021's "
                           "calibration has one season whatever the value.",
    "qb_proj.PRIOR_DB": " 1 = no QB counts as little-history (qb_proj then reads the league average: its own fallback).",
    "qb_proj.K_GAMES": " Live: qb_proj's designed runs, rushing TDs, 40+ runs, fumbles lost and 2-point plays a game "
                       "(qb_rush is read by nothing served, so qb_proj still owns rushing).",
}


def refine() -> dict:
    return json.loads(REFINE_FILE.read_text()) if REFINE_FILE.exists() else {}


def grid(c):
    return sorted(set(GRIDS[c]) | set(refine().get(c, [])))


def idea(c):
    return f"qb_statline.{c}"


def register():
    import protocol as P
    reg = P.Registry(W.REG)
    for c in GRIDS:
        if reg.primary(idea(c)) is None:
            reg.register(idea(c), "nested_wf", (
                f"{c}: today {W.TODAY[c]}, grid {GRIDS[c]} (today's on it: the control, exactly 0; extended past an "
                "edge and refined at half step after the first read, each added point registered as grid_round2 "
                "before it is scored)." + NOTE.get(c, "") + " Objective (a): served QB MAE. Harness "
                "scripts/dev/qbstat/walk.py: qb_own re-made point-in-time for every QB row under the value "
                "(qb_proj only; qb_rush's copy untouched), own_model Base QB refitted rolling origin on those rows "
                "(own_model_eval.walk_window, wide; FIT_MODE mean_shift, the derived_calib QB ridge 1000 as on this "
                "branch), scored on graded QB rows 2013-26 (2021-26 each a season in the check; 2013-20 pooled "
                "only). PRIMARY nested_wf: season Y scored at the grid value with the lowest mean of per-season "
                "served MAEs over the scored seasons before Y (2013 reads today's; ties nearest today's, then the "
                "lower), against today's on identical rows; MAE paired, SE clustered by team-game, seasons at equal "
                "weight; pick-right on close pairs (pairwise.CLOSE 3.0, group season-week-QB) with a bootstrap SE "
                "over season-weeks (1,000, seed 20261228). Verdict: protocol.verdict, sound path (pooled z >= -1, "
                "targeted rows = served number moves 0.05+ z >= -1), protocol.season_check, close-pair pick-right "
                "z >= -1. Readings: nested pick for 2027, pooled optimum with a team-game bootstrap interval, "
                "plateau centre. Outcome DERIVED-OFF only when the 2027 pick differs from today's and the verdict "
                "passes. No seeded fit (ridge and mean shift are deterministic): one run, no three-seed rule."),
                primary=True)
        for d in DIAG:
            if reg.entry(idea(c), d) is None:
                reg.register(idea(c), d, "Diagnostic, never adoptable; as defined in the qb_statline primary's spec "
                             "(pooled_opt and predict_only at the pooled optimum's value; raw_qb_own the raw MAE "
                             "curve; six_season_only the primary's 2021-26 rows).", primary=False)


def round2(c, vals):
    import protocol as P
    reg = P.Registry(W.REG)
    r = refine()
    new = [v for v in vals if v not in grid(c)]
    n = 2
    while reg.entry(idea(c), f"grid_round{n}") is not None:
        n += 1
    reg.register(idea(c), f"grid_round{n}", f"{c}: grid points added before scoring them (edge extended / half step "
                 f"around the optimum): {new}. Same primary, same rule; the nested pick reads the whole grid.",
                 primary=False)
    r[c] = sorted(set(r.get(c, [])) | set(new))
    REFINE_FILE.write_text(json.dumps(r, indent=1, sort_keys=True) + "\n")


def overs(consts):
    return [{c: v} for c in consts for v in grid(c) if v != W.TODAY[c]]


def clean(o):
    import numpy as np
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, np.ndarray):
        return None
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def brief(sc):
    p, pr = sc["pooled"], sc["pick_right"]
    return {"gain": p.get("gain"), "se": p.get("se"), "z": p.get("z"), "pct": p.get("pct"), "n": sc["n"],
            "pick_diff": pr["diff"], "pick_se": pr["se"], "pick_z": pr["z"],
            "seasons_z": {s: (None if d.get("z") is None else round(d["z"], 2)) for s, d in sc["seasons"].items()}}


def score_one(F, base, c, reg, serve=None, component=None):
    """serve(c, v) -> predictions (default: the served QB number on rows re-made under v). component: a note for a
    constant no served number reads (scored on its module's own error; raw_qb_own and predict_only do not apply)."""
    import numpy as np
    import protocol as P
    today = W.TODAY[c]
    g = grid(c)
    preds, curve = {today: base}, {}
    for v in g:
        if v != today:
            preds[v] = serve(c, v) if serve else F.served(F.arm_rows(W.load_own({c: v})))
        s = W.score(F, base, preds[v], cells=False)
        curve[v] = brief(s)
    N = W.nested(F, g, preds, today)
    arm = N.pop("pred")
    sc = W.score(F, base, arm, cells=True, close1=True)
    ent = reg.entry(idea(c), "nested_wf")
    try:
        vd = W.verdict(sc, SOUND, ent)
    except Exception as e:  # noqa: BLE001
        vd = W.verdict(sc, SOUND)
        vd["registry_note"] = repr(e)
    opt = N["pooled_opt"]
    moved = bool(np.nanmax(np.abs(arm - base)) > 0)
    pick = N["pick_2027"]
    if pick == today or not moved:
        outcome = "MEASURED-STANDS"
        why = "the nested pick for 2027 is today's value" if pick == today else "the nested arm never leaves today's"
    elif N["edge"]:
        outcome, why = "NOT-DONE", "the pick sits on a grid edge: extend"
    elif vd["adopt"]:
        outcome, why = "DERIVED-OFF", f"passes the sound path ({vd['verdict']}); differs from today's"
    else:
        outcome, why = "MEASURED-STANDS", "the derived value fails the bars: " + "; ".join(
            (vd.get("reasons") or []) + ([] if vd["pick_right_ok"] else ["close-pair pick-right z below -1"]))
    own_opt = W.load_own({c: opt}) if opt != today and not component else None
    diag = {
        "pooled_opt": {"value": opt, **(brief(W.score(F, base, preds[opt], cells=False)) if opt != today else {"gain": 0.0})},
        "cells": sc.pop("cells"),
        "six_season_only": sc.pop("six_season_only"),
        "pick_right_close1": sc.pop("pick_right_close1"),
        "raw_qb_own": ({"value": opt, **{k: W.raw_own(F, own_opt)["pooled"].get(k) for k in ("gain", "se", "z", "pct")}}
                       if own_opt else {"value": opt, "gain": 0.0}),
        "predict_only": ({"value": opt, **brief(W.score(F, base, F.predict_only(F.arm_rows(own_opt)), cells=False))}
                         if own_opt else {"value": opt, "gain": 0.0}),
    }
    res = {"constant": c, "today": today, "origin": ORIGIN.get(c), "grid": g, "picks": N["picks"], "pick_2027": pick,
           "pooled_opt": opt, "opt_interval": N["opt_interval"], "opt_boot_share_today": N["opt_boot_share_today"],
           "plateau": N["plateau"], "plateau_centre": N["plateau_centre"], "edge": N["edge"],
           "pooled_mae": N["pooled_mae"], "curve_vs_today": curve,
           "primary": {"seasons": sc["seasons"], "pooled": sc["pooled"], "targeted": sc["targeted"],
                       "pick_right": sc["pick_right"], "pick_right_seasons": sc["pick_right_seasons"]},
           "verdict": vd, "outcome": outcome, "why": why, "derived": pick if outcome == "DERIVED-OFF" else today,
           "diagnostics": diag}
    if component:
        res["served"] = False
        res["objective"] = component
        for d in ("raw_qb_own", "predict_only"):
            diag[d] = {"not_applicable": "nothing served reads this constant: no qb_own, no fit"}
    res = clean(res)
    reg.record(idea(c), "nested_wf", {k: res[k] for k in ("today", "grid", "picks", "pick_2027", "pooled_opt",
                                                         "opt_interval", "plateau_centre", "outcome", "why")}
               | {"pooled": res["primary"]["pooled"], "pick_right": res["primary"]["pick_right"],
                  "seasons_z": brief(sc)["seasons_z"], "verdict": res["verdict"]["verdict"],
                  "adopt": res["verdict"]["adopt"], "curve_vs_today": res["curve_vs_today"]})
    for d in DIAG:
        reg.record(idea(c), d, res["diagnostics"][d])
    (W.OUT / f"res_{c}.json").write_text(json.dumps(res, indent=1))
    p = res["primary"]["pooled"]
    W.log(c, "pick27", pick, "opt", opt, N["opt_interval"], "plateau", N["plateau_centre"], "nested gain",
          p.get("gain"), "z", p.get("z"), "pick z", res["primary"]["pick_right"]["z"], outcome)
    W.log("  curve", {v: (round(curve[v]["gain"], 4), None if curve[v]["z"] is None else round(curve[v]["z"], 2)) for v in g})
    W.log("  picks", N["picks"])


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "register":
        return register()
    if cmd == "round2":
        if args[0].startswith("qb_rush."):
            import rush
            GRIDS.update(rush.GRIDS)
        return round2(args[0], [json.loads(x) for x in args[1:]])
    if cmd == "remake":
        return W.remake(overs(args[1:] or list(GRIDS)), args[0])
    if cmd == "score":
        import numpy as np
        import protocol as P
        F = W.Frame()
        base = F.served()
        reg = P.Registry(W.REG)
        for c in args or list(GRIDS):
            score_one(F, base, c, reg)


if __name__ == "__main__":
    main()
