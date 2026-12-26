#!/usr/bin/env python3
"""register.py: the pre-registration of the RB return-points project (BACKLOG row 5; reports/rb_return_points.md).
Run once, before any score: python3 scripts/dev/rbret/register.py. Standard library. Re-running prints the table."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol as P  # noqa: E402

REG = ROOT / "reports" / "registry" / "rb_return_points_20261226.jsonl"
IDEA = "rb_return_points"

FRAME = (
    "FRAME (every variant, identical rows): graded RB rows 2021-26 of the RB Blend matrix at own_model FIELDS_VERSION 21 "
    "(after the RB share split), through the latest graded 2026 week on origin/blend-train's head; the worker states n and "
    "the head. CONTROL = the RB number served today, rebuilt as blend_model serves it on main (the ranked recipe R3 where "
    "the weekly rank is fresh, else the rank-free E3, each with its walk-forward median shift, then every lean "
    "blend_model.lean_weight_for applies on main), from blend-train's published wf/RB.json.gz; it must reproduce the "
    "published series (largest difference reported) and scores exactly 0 against itself (asserted). "
    "om_ret = own_model's row field at RB (kick and punt return points a game on the league's scoring, earlier games "
    "only, point-in-time), joined by season|week|player; it is not an RB matrix or legacy column today. "
    "LOSSES, both led with: (1) miss size: served MAE against the fantasy points actually scored, paired row by row, SE "
    "clustered by team-game, each season 2021-26 and pooled with the six seasons equal (2026 one season among them); "
    "(2) pick-right on close RB pairs: two RBs of the same season-week whose CONTROL numbers are within 2.0 points; right "
    "= the one the variant ranks higher scored more (a tie in either counts half); two views: all graded RB rows, and "
    "both among the week's top 24 by the control number; paired difference against the control, SE clustered by "
    "season-week, each season and pooled. TARGETED ROWS (named before scoring): returners = om_ret >= 0.5 (the 1,883-row "
    "cell of reports/research_gap_hunt.md). Also reported, never a bar: bands of om_ret (0; 0-0.5; 0.5-1.33; 1.33-2.67; "
    "2.67+ = 40+ return yards a game), role (lead = the highest control number among his team's RBs that week; backup = "
    "the rest), top 24, fresh rank against no fresh rank, own_views event subsets, the share of rows scoring above the "
    "number per band, rows moved by 0.5+ and the largest move. "
    "RULE: scripts/protocol.py on main, RULE season-guard-r3-2026-12-25 (owner 24-25 Dec 2026: 2026 is one season, a "
    "single season clearly worse, z < -2, adopts with a guard; two block). Nothing is tuned: no grid, so no nested "
    "selection; every constant below is fixed here.")

SOUND = ("Kick and punt return yards score in this league (1 point per 15 yards) and no input of RB's Blend sees them: "
         "the weekly expert rank ignores returns and RB's Base model has no return input, so backs who return kicks score "
         "above our number 54.6% of the time (z 4.1, 1,883 rows).")

SPECS = [
    ("r3m_ret_rb", True,
     "PRIMARY. The route WR took (reports/research_return_blend.md; blend_model.RANK_RET_POS, on at WR since 16 Dec): "
     "RB's rank member R3m gains ONE input, om_ret, fitted exactly as train_blend.fit_r3m fits it today (same LAD-ridge, "
     "lambda 3, same rows and ramp weights, RB's om_rb_esh term kept), refitted every week walk-forward; a row with no "
     "om_ret reads the training fill as fit_r3m's Prep does. Then RB's recipes are refitted every week on the rebuilt "
     "R3m history with train_blend.recipes (stack weights, both shifts), and the number is served as today (same leans). "
     "No other member is refitted (L2, L3, H1/H5, A4, M1 and the champion keep their published walk-forward numbers). "
     "Against the CONTROL. Chosen over the served add because the add was registered twice and is a level shift (+0.09% "
     "z 1.8 with returners +0.02%, reports/research_return_blend.md; +0.10% z 1.0, reports/research_gap_hunt.md) while "
     "the same input in WR's rank member gained +0.30% (z 5.0, 6 of 6, returners +1.11%); cost: an RB-only training "
     "rebuild (R3m and recipes) and om_ret added to the RB matrix. "
     "PASS needs all of: (a) protocol.verdict on loss 1 (per-season paired MAE, subset = the targeted returners, sound = "
     "the statement below) says adopt or adopt with guard; (b) pick-right on close pairs is not harmed: pooled z >= -1 in "
     "both views; (c) top-24 MAE pooled z >= -1; (d) if only the sound path passes, the gain on the targeted returners "
     "is above the placebo's (r3m_shuf_rb) and their share above the number moves toward 50%. Anything else: NOT "
     "ADOPTED, nothing wired. A pass comes back wired OFF; the switch is the owner's. SOUND: " + SOUND + " " + FRAME),
    ("r3m_ret_w0_rb", False,
     "Diagnostic. The primary's rebuilt R3m at TODAY's published stack weights and shifts (no recipe refit): the member "
     "change without the re-weighting."),
    ("r3m_shuf_rb", False,
     "Diagnostic, placebo. The primary with om_ret shuffled across the RB rows of each season-week (numpy seed 0) before "
     "the fit and the scoring; recipes refitted the same way. A real return effect must beat it on the returners."),
    ("served_add_rb", False,
     "Secondary (the cheap route, no training rebuild). Today's unleaned served number + b x om_ret, b = the walk-forward "
     "LAD slope of the number's miss on om_ret over earlier rows with a return history (0 until 400 such rows), then the "
     "leans as today: rb_ret_add of reports/registry/return_blend.jsonl re-scored at FIELDS_VERSION 21."),
    ("served_add_ls_rb", False,
     "Secondary. research_gap_hunt.py's rb_return_add as registered there: served + g x om_ret, g = the least-squares "
     "slope of the miss on om_ret over earlier rows (200+), clipped to [0, 1]; re-scored on this frame."),
    ("l2_ret_rb", False,
     "Secondary (the median-regression route; run only if the call budget allows, else recorded as not run). om_ret as "
     "one more column of RB's L2 member at the light penalty 0.01 (scripts/dev/rainx/rainx.py walk), L2 refitted at Weeks "
     "2, 6, 10, 14 of each season with its frozen penalties, A4 and the recipes refitted on it as "
     "scripts/dev/blendrb/rebuild_rb.py does; R3m unchanged."),
    ("r3m_ret_plus_add_rb", False,
     "Diagnostic. The primary plus served_add_rb's fitted add on the primary's own unleaned number: is anything left "
     "after the member sees the returns?"),
]


def main():
    reg = P.Registry(REG)
    for name, primary, spec in SPECS:
        if (IDEA, name) not in reg._reg:
            reg.register(IDEA, name, spec, primary=primary)
    print(P.registry_table(REG))


if __name__ == "__main__":
    main()
