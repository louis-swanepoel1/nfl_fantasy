"""Shared by the WR fit tests (reports/research_wr_fit_tests.md): the registry and its entries. Offline research."""
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2]
ROOT = SCRIPTS.parent
sys.path[:0] = [str(SCRIPTS), str(SCRIPTS / "dev" / "bakeoff"), str(SCRIPTS / "dev" / "mccgap"), str(SCRIPTS / "dev" / "wrfix")]
REG = ROOT / "reports" / "registry" / "research_wr_fit_tests.jsonl"
TOP = 24
WEIGHTS = {"w1.5": 1.5, "w2": 2.0, "w3": 3.0}

W_IDEA, RZ_IDEA = "wr_starter_weight", "wr_base_no_rz"
FULL_IDEA = "wr_starter_weight_full"      # the full check (owner, 22 Dec 2026): fullcheck.py
_TOP = ("a row is a starter when the Base model's walk-forward number (point-in-time: the champion series) ranks him "
        "in the top 24 WRs of his week; a row without that number weighs 1")
_SERVED = ("Scored on the served WR number (scripts/dev/mccgap/gap.py frame on the current walk-forward file), rolling "
           "origin 2021-26, identical rows, SEs clustered by team-game; targeted rows = the served number's top 24 of "
           "the week. Also reported: pick-right (scripts/pairwise.py) on every pair of the week's top 24, top 36 and "
           "the close calls (numbers within 3 points)")
ENTRIES = [
    # (idea, variant, primary, spec)
    (W_IDEA, "l2_w2", True,
     "WR's median-regression member (L2) fitted with starters' rows weighted 2x on top of the ramp weights; " + _TOP +
     ". Walked with 4-weekly refits (scripts/dev/wrfix/l2walk.py: Weeks 2, 6, 10, 14; the control the same way, so it "
     "scores 0), put on the served number at the member's weight. " + _SERVED +
     ". Sound reason: the fit minimises error over every WR row, four in five of them bench or free-agent rows; "
     "lineup decisions are made on starters, whose rows score above our number (top 24: 51.9%, 2026 55.4%)."),
    (W_IDEA, "l2_w1.5", False, "As l2_w2 at 1.5x."),
    (W_IDEA, "l2_w3", False, "As l2_w2 at 3x."),
    (W_IDEA, "base_w2", False,
     "Secondary: the Base WR fit (own_model_eval.walk, weekly refits, both gated models) with starters' rows weighted "
     "2x, the top 24 by the unweighted Base walk's number (rows it has no number for weigh 1). Reported on the Base "
     "number and on the served number (served + lean weight x the Base number's change)."),
    (W_IDEA, "base_w1.5", False, "As base_w2 at 1.5x."),
    (W_IDEA, "base_w3", False, "As base_w2 at 3x."),
    (W_IDEA, "both_w2", False, "l2_w2 and base_w2 together on the served number."),
    (RZ_IDEA, "drop_rz_gl", True,
     "own_model.FEATURES['WR'] without rz and gl (touches inside the 20 and the 5 a game); every other input, the "
     "ridge and the gated rank model unchanged; the Blend's members keep their own store columns. Verdict on the Base "
     "WR number (own_model_eval.walk, weekly refits, rolling origin 2021-26, identical rows, SEs clustered by "
     "team-game); targeted rows = heavy red-zone users (20%+ of the team's inside-10 targets over his last 8 games, "
     "research_rz_weight's rzw_sh10). Also reported: the served number (served + lean weight x the Base number's "
     "change: the Base model reaches a served WR row only through the line, QB-change and return leans), top 24 and "
     "pick-right. Sound reason: rz takes the wrong sign at WR (-0.06 a touch) and the red-zone role is already read "
     "through expected points and touchdown history (research_rz_weight.md). A switch-on also needs the served "
     "number not worse (z >= -1)."),
    (RZ_IDEA, "drop_rz", False, "As drop_rz_gl, dropping rz only."),
    (RZ_IDEA, "drop_gl", False, "As drop_rz_gl, dropping gl only."),
    (FULL_IDEA, "full_w2", True,
     "Full check of l2_w2 (owner, 22 Dec 2026: 'should the starter weighting (2x and 1.5x) get a full check? Yes'). "
     "WR's keyed walk-forward file rebuilt week by week, in order, 2021-26, by the training job's own functions on "
     "the version 18 matrix (scripts/dev/wrtests/fullcheck.py rebuild): L2 refitted every week (train_blend.fit_l2, "
     "blend_model.STARTER_W_POS = ('WR',), STARTER_TOP 24, STARTER_W 2.0) and scored by blend_model.score_linear, "
     "E4 from it, the rank member and its learned weight refitted on the new numbers (wrrank/backfill.week_series), "
     "M1 and the champion unchanged. The control is the same rebuild with the switch off and must reproduce the "
     "file's numbers (it scores exactly 0 against itself). Served number, both sides the same way: the recipe's "
     "walk-forward shift (train_blend.shift_const, and this week's level table, shift_table / blend_model.spec_shift), "
     "the rank recipe where the rank is fresh, the line and QB-change leans (lean_weight_for, no return lean: the "
     "rank member reads om_ret), then triggered recency (trigger_recent); the high-line lift is RB/TE only. Rolling "
     "origin 2021-26, identical graded rows, SEs clustered by team-game, protocol.verdict; targeted rows = the "
     "control's served top 24 of the week. Also reported: 2026, top 24 and top 24 in 2026, own_views' events (QB "
     "change, teammate out, returners, new team), pick-right (pairwise.hit: top-24 pairs, top-36 pairs, top-36 and "
     "all-WR close calls within 3 points, 2026) and a live replay of the latest built week. Pass for a switch-on "
     "recommendation: pooled, 2026 and top-24 z all >= -1 and pick-right not worse. Sound reason as l2_w2."),
    (FULL_IDEA, "full_w1.5", False, "Secondary: as full_w2 at STARTER_W 1.5."),
]


def register():
    import protocol as P
    reg = P.Registry(REG)
    for idea, var, primary, spec in ENTRIES:
        if reg.entry(idea, var) is None:
            reg.register(idea, var, spec, primary=primary)
    print(P.registry_table(REG))


if __name__ == "__main__":
    register()
