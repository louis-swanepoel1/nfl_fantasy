"""Later weeks, R1's flat 0.30 Base share at WR only, mean basis: an EXPLORATORY variant chosen after seeing round 1
(reports/later_weeks_r1_flat.md: the registered primary flat_030_rbwr failed, and that verdict stands).

Registry: reports/registry/later_weeks_r1_flat_wr.jsonl (its own file, registered before any WR-only score).
    python scripts/dev/r1flat/r1_flat_wr.py register     # done by the project manager, before scoring
    python scripts/dev/r1flat/r1_flat_wr.py run          # the scoring run (worker)
Reuses r1_flat.py's frame, legs and scorers unchanged. Research only: no live code is read or written here.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import protocol as P          # noqa: E402
import r1_flat as R1          # noqa: E402

REG = P.REGISTRY_DIR / "later_weeks_r1_flat_wr.jsonl"
OUT = R1.ROOT / "reports" / "later_weeks_r1_flat_wr.json"
IDEA = "later_r1_flat_wr"
SHARE_WR = {"RB": 0.0, "WR": 0.30, "TE": 0.0}
SHARE_RBWR = dict(R1.SHARE)

POSTHOC = (
    "EXPLORATORY, CHOSEN AFTER SEEING ROUND 1, said before the run: this variant exists because the registered "
    "primary later_r1_flat / flat_030_rbwr FAILED on 24 Dec 2026 (median leg, check 3 at RB, 2026 z -1.6; its mean "
    "leg passed with RB 2026 at z -0.997). That verdict stands and this run does not re-open it. Dropping RB and "
    "keeping the mean basis was picked from round 1's own table, on these exact rows, so this is a post-hoc subset "
    "and NOT a fresh sample; its z values overstate the evidence and a pass here is not an adoption by the "
    "pre-registered route. Already seen at registration (round 1's WR cells, mean basis, ROS-sum MAE on WR rows): "
    "pooled +1.21% (z 5.3), 2026 +0.54% (z 0.9), WR starters +0.93% (z 2.3), six seasons positive, WR pick-right "
    "+3.02 points (z 6.1); median basis weekly on WR rows +0.43% (z 4.7), 2026 +0.34% (z 1.4), starters +0.27% "
    "(z 1.6), WR pick-right +2.93 (z 5.7). The WR cells of this run must reproduce those to rounding (a mismatch is "
    "a bug: stop and report). New at this run: only the all-rows pooled figures and protocol.verdict path with RB "
    "unmoved, and the paired comparison against RB+WR. What keeps it defensible: b = 0.30 is R1's this-week share, "
    "not tuned here; WR passed every registered check on both legs in round 1; RB's mean-leg pass rested on the SE "
    "convention (review note). The only fresh evidence is weeks graded after a switch-on. ")
RULE = (
    "PRIMARY: b = 0.30 at WR only, 0 at RB and TE, on the MEAN basis (the sums: ROS value, drop cost, waivers, "
    "bids, trades); the median basis (the shown weeks) keeps today's value. Scored on BOTH legs all the same: the "
    "mean leg decides, the median leg (the same WR-only share applied to the median values) is reported in full "
    "beside it and decides nothing. DECISION RULE, fixed now, on the mean leg: protocol.verdict on ROS-sum MAE over "
    "ALL frame rows (RB and TE rows equal the control and contribute exactly 0, so the pooled % is diluted against "
    "round 1's WR cell; any adopting path counts and the path is named), by season, sound path open, targeted rows "
    "= WR starters (top 24 by the Blend's level at the origin). It passes when the verdict adopts AND (1) pick-right "
    "on close pairs z >= -1; (2) the other loss (weekly MAE, mean basis) pooled z >= -1; (3) on WR rows alone: "
    "pooled, 2026 and starters z >= -1; (4) RB rows and TE rows are identical to the control (exactly 0). Reported "
    "besides, never deciding: the median leg with the same checks, by season, by horizon, non-starters, WR-rows-only "
    "% and MAE, size of the move for WR starters, the bye-fallback rows. Wiring whatever the result, because the "
    "chief of staff asked for the option: a WR-only setting behind the same OFF switch family "
    "(later_weeks.DERIVED_R1_FLAT stays False); if this primary fails its rule the report says the option is wired "
    "but not supported. No switch is turned on by this job. ")
SPECS = [
    (IDEA, "flat_030_wr_mean", True, R1.FRAME + POSTHOC + R1.LEGS + RULE),
    (IDEA, "flat_030_wr_median", False,
     R1.FRAME + R1.LEGS + "Post-hoc diagnostic (same caveat as the primary): b = 0.30 at WR only on the MEDIAN "
     "basis, judged as a leg in its own right (protocol.verdict on weekly MAE, targeted = WR starters; WR 2026 and "
     "starters cells). Not wired by this job; a median-basis WR share would be its own idea."),
    (IDEA, "wr_vs_rbwr", False,
     R1.FRAME + R1.LEGS + "Post-hoc diagnostic: WR-only against round 1's RB+WR (flat_030_rbwr), paired, on both "
     "bases and both losses, + = WR-only is better; pooled, 2026, and RB rows (where the two differ: this equals "
     "minus round 1's RB cell and must match it: mean ROS sum RB pooled +1.02% z 5.0 for RB+WR, 2026 -0.27% z -1.0). "
     "Says what leaving RB out gives up historically (known to be positive pooled) against what it avoids in 2026."),
]


def register():
    r = P.Registry(REG)
    for idea, var, prim, spec in SPECS:
        if r.entry(idea, var) is None:
            r.register(idea, var, spec, primary=prim)
    print(len(SPECS), "registered ->", REG, "| primary:", r.primary(IDEA))


def run():
    raise NotImplementedError("the scoring run is the worker's task; SPECS above are frozen (registered first)")


if __name__ == "__main__":
    {"register": register, "run": run}[sys.argv[1]]()
