"""LADDER_Q with rivals reacting (owner, 23 Dec 2026: "Re-test with rivals reacting"; reports/derivation_protocol.md).

    python3 scripts/dev/ladderreact/register.py        # before any score

Research only (numpy; never imported at runtime).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol  # noqa: E402

REG = ROOT / "reports" / "registry" / "ladder_react.jsonl"

COMMON = (
    "Seats: round 2's (scripts/dev/r2/seats_wide.py; this league's claims 2023-26, every bidder a seat), the "
    "winners' seats that start now or fill an empty spot (R2's 280), bid = R2's ladder(seat, q) on the grid 0.05 to "
    "0.99. A seat wins when its bid is >= $1 and over the best rival bid THE MODEL gives. Objective (primary): "
    "surplus in lineup points = [wins] x (what he then gave the winner, R2's real_dollars / the seat's dollars a "
    "point) - 0.39 x the bid when it wins (0.39 points a FAAB dollar, waivers.FAAB_POINT); beside it claims won and "
    "FAAB spent, and R2's dollar surplus as the control (model a must reproduce R2: 217 claims / $2,670 at 0.75, "
    "198 / $277 at 0.10). Readings per model: plateau centre, pooled optimum with bootstrap interval over "
    "season-weeks, nested walk-forward pick (the pick of 2023-25 is the PROPOSED value; 2026 confirms). Sound path "
    "of the proposed value against 0.75 under the same model: pooled, 2026 and changed-bid z all >= -1. Cells: "
    "RB / WR-TE / QB and contested (a rival bid on the claim) v not; a cell keeps its own value only over 2 SE from "
    "the pooled one (joint bootstrap) and is named thin under 300 seats. Across models: regret of each grid value = "
    "the model's best surplus - its surplus there; the minimax-regret value over the primary models a-d is "
    "reported beside each model's own pick. The value wired is the proposed one under the model the data best "
    "supports (b's fitted coefficients say whether rivals react at all), checked for regret under the others. ")


def register():
    r = protocol.Registry(REG)
    if ("ladder_react", "a_fixed") in r._reg:
        return late(r)
    r.register("ladder_react", "a_fixed", primary=True, spec=(
        "Rivals bid what they bid (R2's replay). The control of the round: it must reproduce R2. " + COMMON))
    r.register("ladder_react", "b_drift", primary=False, spec=(
        "Rivals drift. Fit on every skill seat (winners and losers), consecutive bids of one team-season in one "
        "position class: level = log((bid+1)/(market median+1)); d level = a + b_loss x lost_prev + lam x lost_prev "
        "x log((winning price+1)/(own bid+1)) + lam_w x won_contested_prev x log((second bid+1)/(own bid+1)) + "
        "kappa x (M_prev - level_prev) + e, M_prev = the mean level of the league's winning skill bids in the 14 "
        "days before the bid; OLS, SEs clustered by team-season; coefficients for a scored season are fitted on the "
        "other seasons. Per team-season: its own after-loss rise (mean d level after a loss - after a win), shrunk "
        "to the pooled one (empirical Bayes), reported as a distribution. Replay, sequential per team-season in "
        "the winner's seat: each rival carries a deviation of its log level from what it really bid; after each "
        "replayed claim the rivals on it update by the fitted terms on the counterfactual outcome less the real "
        "one (a rival we no longer beat does not take the after-loss rise; one we beat at a lower price drifts "
        "toward that lower price), every team's deviation moves by kappa x the claim's share of the 14-day "
        "winning level, and decays by (1 - kappa) per later meeting. Diagnostic b_x3: the same with every fitted "
        "reaction coefficient at its estimate + 2 SE in the direction that raises rivals' bids. " + COMMON))
    r.register("ladder_react", "b_drift_x", primary=False, spec="b_drift with coefficients at +2 SE toward higher rival bids (diagnostic). " + COMMON)
    r.register("ladder_react", "c_adversarial", primary=False, spec=(
        "Every rival on a contested claim bids max(its real bid, its own 90th percentile for the position class), "
        "from its skill bids strictly before that run (all seasons, same roster id; under 4 bids: the league's "
        "90th for the class before that run; none: the pooled one), capped at the FAAB it had left. " + COMMON))
    r.register("ladder_react", "d_runner_up", primary=False, spec=(
        "The best rival bids its real bid + X, X = the median gap between the winning and the second bid on "
        "contested skill claims of the class in the seasons before (2023: the pooled gap), capped at its FAAB "
        "left. Diagnostic d_p75: X at the 75th percentile of the gaps. " + COMMON))
    r.register("ladder_react", "d_p75", primary=False, spec="d_runner_up with X = the 75th percentile gap (diagnostic). " + COMMON)
    r.register("ladder_react", "e_phantom", primary=False, spec=(
        "Diagnostic, the participation worst case: besides c's rivals, every UNCONTESTED seat meets a rival who "
        "bids the median losing top bid of contested claims in its class before that run (pooled if none). Not a "
        "model of this league (nothing measures entry); it bounds what entry could cost. " + COMMON))
    late(r)


def late(r):
    if ("ladder_react", "f_entry") not in r._reg:        # added after the first scores showed a-d only move 43 seats
        r.register("ladder_react", "f_entry", primary=False, spec=(
            "Registered AFTER a-e were first scored (their result: reaction on the 43 contested seats cannot move "
            "the pick; only entry on the 237 uncontested ones can). Entry, measured: linear probability of a skill "
            "claim being contested (2+ bidders) on M_prev (the league's mean winning level over the 14 days before), "
            "log(1 + the winner's market median), main run and class; clustered by season-week. A negative M_prev "
            "coefficient = cheap recent wins draw rivals in. Implied entry on our uncontested seats = -coef x our "
            "share of the window's winning bids x the fall in our winning level (0.75 -> q); also at coef - 2 SE. "
            "Break-even: expected surplus per uncontested seat = (1 - pi) x fixed + pi x e's phantom rival (the "
            "median losing top bid of the class), contested seats fixed; reported: the best q by pi on 0 to 1, the pi "
            "at which 0.10 stops beating 0.75 and at which the best q leaves 0.05-0.15, and the regret of 0.10 / "
            "0.25 / 0.40 / 0.50 / 0.75 at each pi. Diagnostic; never adoptable. " + COMMON))
    print("registered", REG)


if __name__ == "__main__":
    register()
