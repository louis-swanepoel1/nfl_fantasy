"""QB stat-line constants, task 2: the grids, specs and registry lines of qb_avail's three and qb_quality's five.

    python scripts/dev/qbstat/t2.py register                # every idea + its diagnostics, BEFORE any score
    python scripts/dev/qbstat/t2.py round2 CONST v1 v2 ...  # register added grid points before scoring them
    python scripts/dev/qbstat/t2.py report                  # res_t2_*.json -> reports/research_qb_statline.json key t2

Scoring: avail.py (part A, Brier), quality.py / quality2.py (part B, Base RB/WR/TE and the constants' own outcomes)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import walk as W  # noqa: E402

REFINE_FILE = HERE.parent / "refine_t2.json"
TODAY = {"qb_avail.K_CELL": 10.0, "qb_avail.K_STATUS": 20.0, "qb_avail.BLOWOUT": 10.0,
         "qb_quality.SEASON_DECAY": 0.3, "qb_quality.OPP_SHRINK": 400, "qb_quality.MIN_DB": 5,
         "qb_quality.PPT_EFFECT": 0.63, "qb_quality.TEAM_TGT_SLOPE": 14.0}
GRIDS = {
    "qb_avail.K_CELL": [0.0, 1.0, 2.5, 5.0, 10.0, 20.0, 40.0, 80.0, 160.0],
    "qb_avail.K_STATUS": [0.0, 2.5, 5.0, 10.0, 20.0, 40.0, 80.0, 160.0, 640.0],
    "qb_avail.BLOWOUT": [3.0, 5.0, 6.5, 7.5, 8.5, 10.0, 11.5, 13.0, 14.5, 17.0],
    "qb_quality.SEASON_DECAY": [0.0, 0.1, 0.2, 0.3, 0.45, 0.6, 0.75, 0.9, 1.0],
    "qb_quality.OPP_SHRINK": [25, 50, 100, 200, 400, 800, 1600, 3200, 12800],
    "qb_quality.MIN_DB": [1, 3, 5, 8, 10, 15, 20, 25],
    "qb_quality.PPT_EFFECT": [0.0, 0.2, 0.4, 0.63, 0.8, 1.0, 1.25, 1.5],
    "qb_quality.TEAM_TGT_SLOPE": [0.0, 4.0, 8.0, 11.0, 14.0, 17.0, 20.0, 26.0, 32.0],
}
ORIGIN = {
    "qb_avail.K_CELL": "chosen (no grid in reports/qb_rushing.md or qb_rush_eval.py: 'settings fixed in advance')",
    "qb_avail.K_STATUS": "chosen (no grid in reports/qb_rushing.md or qb_rush_eval.py)",
    "qb_avail.BLOWOUT": "chosen (a round 10-point spread; no grid in the reports)",
    "qb_quality.SEASON_DECAY": "three points, 2021-25 ('0.3 beat 0.6 and 0.9 on 2021-2025', the module's comment): the "
                               "bottom of its grid, nothing below 0.3 tried",
    "qb_quality.OPP_SHRINK": "chosen (reports/qb_quality.md compares opponent adjustment on/off, not its strength)",
    "qb_quality.MIN_DB": "chosen (no grid in the reports)",
    "qb_quality.PPT_EFFECT": "estimated once, in sample, 2020-26: the WR+TE points-per-target slope in QB-change "
                             "receiver-seasons over the mean (1.10 +/- 0.37 over 1.75 = 0.63); the lower of two estimates "
                             "(0.89 over all receiver-seasons) was taken by choice",
    "qb_quality.TEAM_TGT_SLOPE": "estimated once, in sample, 2020-26: team targets a game per unit of index within "
                                 "team-season, 14.3 +/- 5.9, rounded to 14",
}
DIAG = ("pooled_opt", "cells", "six_season_only", "pick_right_close1", "raw_qb_own", "predict_only")
EXTRA = {"qb_avail": ("log_loss", "p_field_brier", "served_check"), "qb_quality": ("own_outcome", "reader_map")}
SOUND = "a prior, window or shrinkage read from the data it governs, chosen only on earlier seasons"
COMMON = (" PRIMARY nested_wf: season Y is scored at the grid value with the best objective, seasons at equal weight, "
          "over the scored seasons before Y (the first scored season reads today's; ties nearest today's, then the "
          "lower), against today's on identical rows; paired, SE clustered by team-game, per season and pooled at "
          "equal season weight. Readings: the nested pick for 2027, the pooled optimum with a team-game bootstrap "
          "interval (1,000, seed 20261228), the plateau centre. Verdict: protocol.verdict on the sound path (pooled "
          "z >= -1, targeted z >= -1) with protocol.season_check (2021-26 each a season; earlier seasons pooled "
          "only). Today's value is on the grid and scores exactly 0; added points are registered as grid_roundN "
          "before they are scored. No seeded fit: one run, no three-seed rule.")
OBJ = {
    "qb_avail.K_CELL": "Objective (b): Brier score of p_start of the expected starter (qb_avail.start_prob, tables "
                       "learned on earlier team-weeks only) against whether he took the most dropbacks "
                       "(Avail.game_starter), one row per played team-week with an expected starter, weeks 1-18. "
                       "Targeted rows: p_start moves 0.01+. Cells: new starters, QB-change weeks, status listed "
                       "against not listed, week bands. 2021-26 on the 2020-26 Universe (qb_avail.FIRST 2020, as "
                       "live); 2013-20 on the 2012-20 Universe with FIRST 2012, as the stored wide rows were built, "
                       "pooled only. Diagnostics: log_loss; p_field_brier (the chance he takes a snap against did "
                       "he: the QB's chance of playing on the page); served_check (which Base QB feature reads "
                       "qb_avail: if none the served QB number is unchanged, stated, not scored). Pick-right on "
                       "close pairs applies to the served number only.",
    "qb_avail.BLOWOUT": "Objective (b): BLOWOUT governs the backup's chance of taking a snap: p_field of the "
                        "expected backup (Avail.roles' second man; start_prob role 'backup'), whose off-the-bench "
                        "term is relief[|spread| >= BLOWOUT] learned on earlier team-weeks. Outcome: the backup took "
                        "a QB snap (a dropback or a run, kneel-downs included: he is in Avail.games for that "
                        "team-week). One row per played team-week with a named backup, weeks 1-18; Brier, paired "
                        "against today's. Targeted rows: p_field moves 0.01+. Cells: |spread| bands (under 7, 7 to "
                        "under 10, 10+), status listed, QB-change weeks, new starters, week bands. Windows as "
                        "K_CELL. Diagnostics: log_loss; p_field_brier here = the starter's p_full (plays 90%+ of "
                        "the dropbacks, given he started) against did he, the other number BLOWOUT shapes; "
                        "served_check.",
    "qb_quality.index": "Objective (c). The constant shapes QBQuality.index, which reaches the stored fields qb_good, "
                        "qb_good_delta, qb_up (and qb_good_pts, qb_vol_pts, qb_up_pts), own_model's om_qbdown and "
                        "the QB-downgrade layer (qb_quality.qb_upgrade_adj). Scored on own_model Base MAE and "
                        "close-pair pick-right of RB, WR and TE rows, 2021-26 only: the fields of every skill row "
                        "re-made under the value (the inputs matrix.week_rows hands qb_quality.factors, captured "
                        "once; the row keeps its stored value where today's constants do not reproduce it, counted), "
                        "om_qbdown = max(-qb_good_delta, 0) re-made, Base refitted rolling origin where a Base "
                        "feature moves (RB; WR and TE have no such feature, so their fit is today's to the bit and "
                        "only the layer moves), the layer applied with data/qb_upgrade_params.json as it stands "
                        "(not refitted). One value for the three positions; cells: position, QB-change weeks, new "
                        "starters (the team's expected starter under 8 career starts), week bands, layer rows "
                        "(|qb_good_delta| 0.08+ today). Targeted rows: Base number moves 0.05+. Pick-right: "
                        "pairwise.hit_rate, group (season, week, position), close 3.0, bootstrap over season-weeks; "
                        "must not be clearly worse (z >= -1). Blend numbers are NOT rebuilt: a passing value moves "
                        "Blend fields and its served verdict stays open. Diagnostic own_outcome: target-weighted "
                        "absolute error of the starter's index against his receivers' PPR points per target over "
                        "league in the game (qb_quality_eval's QB-game rows, 15+ dropbacks), curve only. FIT_MODE "
                        "median, ridge 1.0 (RB, WR, TE), every switch as on this branch.",
    "qb_quality.PPT_EFFECT": "Objective (c), own outcome: no stored field, Base feature, layer or Blend field reads "
                             "PPT_EFFECT (only qb_quality.pts_effect, the board's players[].qb.pts_effect, which "
                             "display.STRIP_QB removes from every published board). Scored on the slope it stands "
                             "for: WR and TE receiver-games with a clean starter (qb_quality_eval.receiver_games, "
                             "targets 1+), 2021-26, each QB's index as he entered the season (week 1, today's index "
                             "constants). Prediction of the game's receiving points: targets x the receiver-season's "
                             "target-weighted points per target x (1 + E x (index / the receiver-season's "
                             "target-weighted mean index - 1)); error = absolute points, paired against E = 0.63. "
                             "Targeted rows: the prediction moves 0.05+ points. Cells: WR, TE, QB-change "
                             "receiver-seasons. Also reported: the slope re-estimated on the seasons before each "
                             "season (qb_quality_eval.effects' estimator). It moves no projection.",
    "qb_quality.TEAM_TGT_SLOPE": "Objective (c). TEAM_TGT_SLOPE reaches the stored fields qb_vol_pts and qb_up_pts, "
                                 "which no Base feature, layer or Blend field reads (checked and reported as the "
                                 "reader map: the Base number is then identical under every value, exactly 0), and "
                                 "qb_quality.pts_effect (stripped from the page). So it is scored on its own outcome: "
                                 "team-games with a clean starter, 2021-26, his index as he entered the season; "
                                 "prediction of the team's targets in the game = the team-season's mean + K x (index "
                                 "- the team-season's mean index); error = absolute targets, paired against K = 14. "
                                 "Targeted rows: the prediction moves 0.05+ targets. Cells: week bands, team-seasons "
                                 "with two starters. Also reported: the slope re-estimated on earlier seasons. It "
                                 "moves no projection.",
}
NOTE = {
    "qb_quality.SEASON_DECAY": " Read as QBQuality's constructor default (bound at import): the harness passes decay=. "
                               "0 = this season only; 1 = every season equal.",
    "qb_quality.MIN_DB": " Whole dropbacks.",
    "qb_avail.K_CELL": " 0 = the raw cell rate.",
    "qb_avail.K_STATUS": " 0 = the raw status rate.",
}


def idea(c):
    return "qb_statline." + c


def refine() -> dict:
    return json.loads(REFINE_FILE.read_text()) if REFINE_FILE.exists() else {}


def grid(c):
    return sorted(set(GRIDS[c]) | set(refine().get(c, [])))


def spec(c):
    o = OBJ.get(c) or OBJ["qb_avail.K_CELL" if c.startswith("qb_avail") else "qb_quality.index"]
    return f"{c}: today {TODAY[c]}, grid {GRIDS[c]}. Origin: {ORIGIN[c]}." + NOTE.get(c, "") + " " + o + COMMON


def diags(c):
    return DIAG + EXTRA[c.split(".")[0]]


def register():
    import protocol as P
    reg = P.Registry(W.REG)
    for c in GRIDS:
        if reg.primary(idea(c)) is None:
            reg.register(idea(c), "nested_wf", spec(c), primary=True)
        for d in diags(c):
            if reg.entry(idea(c), d) is None:
                reg.register(idea(c), d, "Diagnostic, never adoptable; as defined in the qb_statline primary's spec "
                             "and this idea's nested_wf spec (recorded as not applicable where the constant reaches "
                             "no qb_own or no fit).", primary=False)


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


def outcome(pick, today, edge, moved, vd, pick_ok=True):
    if pick == today or not moved:
        return "MEASURED-STANDS", ("the nested pick for 2027 is today's value" if pick == today
                                   else "the nested arm never leaves today's")
    if edge:
        return "NOT-DONE", "the pick sits on a grid edge: extend"
    if vd["adopt"] and pick_ok:
        return "DERIVED-OFF", f"passes the sound path ({vd['verdict']}); differs from today's"
    return "MEASURED-STANDS", "the derived value fails the bars: " + "; ".join(
        (vd.get("reasons") or []) + ([] if pick_ok else ["close-pair pick-right z below -1"]))


def record(reg, c, res):
    """The primary's result and every registered diagnostic, then QBSTAT_OUT/res_t2_<c>.json."""
    res = clean(res)
    keep = ("today", "grid", "picks", "pick_2027", "pooled_opt", "opt_interval", "plateau_centre", "outcome", "why",
            "objective", "curve_vs_today")
    reg.record(idea(c), "nested_wf", {k: res.get(k) for k in keep} | {
        "pooled": res["primary"]["pooled"], "pick_right": res["primary"].get("pick_right"),
        "seasons_z": {s: (None if d.get("z") is None else round(d["z"], 2)) for s, d in res["primary"]["seasons"].items()},
        "verdict": res["verdict"].get("verdict"), "adopt": res["verdict"].get("adopt")})
    for d in diags(c):
        reg.record(idea(c), d, res["diagnostics"].get(d, {"not_applicable": "see the idea's spec"}))
    (W.OUT / f"res_t2_{c}.json").write_text(json.dumps(res, indent=1))


def report():
    out_p = W.ROOT / "reports" / "research_qb_statline.json"
    d = json.loads(out_p.read_text())
    cs = {}
    for c in GRIDS:
        p = W.OUT / f"res_t2_{c}.json"
        cs[c] = json.loads(p.read_text()) if p.exists() else {"constant": c, "today": TODAY[c], "outcome": "NOT-DONE"}
    extra = json.loads((W.OUT / "t2_extra.json").read_text()) if (W.OUT / "t2_extra.json").exists() else {}
    d["t2"] = {"constants": cs, **extra}
    out_p.write_text(json.dumps(d, indent=1, sort_keys=True) + "\n")
    print("constant | today | pick27 | opt [interval] | plateau | gain | pct | z | pick-right diff (z) | outcome")
    for c, r in cs.items():
        if "primary" not in r:
            print(c, "NOT-DONE")
            continue
        p, pr = r["primary"]["pooled"], r["primary"].get("pick_right") or {}
        print(c, "|", r["today"], "|", r["pick_2027"], "|", r["pooled_opt"], r["opt_interval"], "|", r["plateau_centre"],
              "|", f"{p['gain']:+.6f}", "|", f"{100 * (p.get('pct') or 0):+.3f}%", "|", None if p.get("z") is None else round(p["z"], 2),
              "|", None if pr.get("diff") is None else f"{100 * pr['diff']:+.2f}pp ({None if pr.get('z') is None else round(pr['z'], 2)})",
              "|", r["outcome"], "|", {s: (None if x.get("z") is None else round(x["z"], 1)) for s, x in r["primary"]["seasons"].items() if int(s) >= 2021})


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "register":
        register()
    elif cmd == "round2":
        round2(args[0], [float(a) if "." in a else int(a) for a in args[1:]])
    elif cmd == "report":
        report()
