"""Stage 10 (bid ladder): the registration, written before any score.

    python3 scripts/dev/stage10/register.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol  # noqa: E402

REG = ROOT / "reports" / "registry" / "stage10_bid_ladder.jsonl"
IDEA = "bid_ladder"


def register():
    r = protocol.Registry(REG)
    r.register(IDEA, "ladder_q", primary=True, spec=(
        "bid_value.suggest_bid's 'starter now' quantile (today the 75th percentile of comparable wins + 1). Data: "
        "research_rival_demand's bidder seats, this league 2023-26 (every team that bid on a won claim; roster, FAAB "
        "and market strictly before the run; flat Sleeper projections), QB/RB/WR/TE only (K/DEF are the owner's "
        "rule of 17 Dec). Value V = bid_value.importance's value_dollars (my FAAB's own shadow price). A bid wins "
        "when it is above every rival's actual bid (tie loses; nobody else: any bid of $1+). Objective: surplus = "
        "sum over seats of won x (V - bid) in dollars; reported beside it seats won, FAAB spent and dollars over "
        "the runner-up + 1. Grid q in {0.50, 0.60, 0.75, 0.90} with the ladder otherwise unchanged. Nested: each "
        "test season (2024, 2025, 2026) scored at the q its earlier seasons chose; paired difference to 0.75, SE "
        "clustered by season-week; 2026 confirms. Rule: a new value only if the nested pick beats 0.75 by 2 SE and "
        "is not worse on 2026; otherwise 0.75 is recorded as measured (level between the q's within 1 SE) or "
        "chosen. The no-change control (0.75 against itself) must score 0."))
    r.register(IDEA, "chase_q", primary=False, spec=(
        "The 'fills an empty spot' quantile (90th + 1): grid {0.75, 0.90, 0.95} on need seats only, same objective."))
    r.register(IDEA, "no_rush", primary=False, spec=(
        "The later-starter rung ceil(likely x m + 0.5): m in {1.0, 1.1, 1.25, 1.5} on seats not 'starter now' and "
        "not need, same objective."))
    r.register(IDEA, "optimal_bid", primary=False, spec=(
        "Exploratory curve: P(win | bid as a share of average FAAB left) by seat class (starts now or not) and run "
        "(the week's biggest or another), empirical from the other seasons; b*(V) = argmax P(win|b)(V - b); which "
        "quantile of the comparable-wins market b* sits at for typical V. Also with V scaled by the realised "
        "slope (the winner's realised lineup points over his bench x his dollars a point, regressed on V)."))
    r.register(IDEA, "value_per_dollar", primary=False, spec=(
        "What a FAAB dollar bought in this league: realised lineup points over the bench per dollar on won claims, "
        "by season and bid size (the marginal dollar), and the share of the budget never spent; against the "
        "rule's own 1 / dollars_per_point."))
    r.register(IDEA, "go_for_it_q", primary=False, spec=(
        "go_for_it.BID_Q 0.75 / CHASE_Q 0.90. Stand-in class (said in the report): the winning claim on a free "
        "agent the first week of a season Sleeper's projection ranks him a starter at his position (RB 24, WR 36, "
        "TE 12), groups RB and WR/TE, raw dollars as live. Walk-forward: the price at quantile q of strictly "
        "earlier class claims (8+ needed) wins when above the actual winning bid. Objective: surplus = won x "
        "(realised value - price), realised value = the winner's lineup points over his bench, rest of season, x "
        "the league's average dollars a point then. Grid q in {0.50, 0.60, 0.75, 0.90, 0.95}; reported: win rate, "
        "$ a win, surplus, by season. Same adoption rule as the primary."))
    r.register(IDEA, "future", primary=False, spec=(
        "FUTURE_DISCOUNT 0.5 / FUTURE_CAP 0.25: OLS of the winning bid (share of average FAAB left) on V's "
        "rest-of-season part and on a keeper marker (kept by any team the next season, from the league's draft "
        "picks; 2023-25 claims), clustered by season-week. The ratio of the two slopes in dollars is the league's "
        "revealed discount. Expected not derivable (few kept waiver claims): say so with the count."))
    r.register(IDEA, "small_bars", primary=False, spec=(
        "MIN_START_GAIN 0.3: realised start rate and points over the bench that week by projected gain bin (under "
        "0.3, 0.3-1, 1+), with Stage 7's gain curve. SOON_P 0.5 / SOON_GAIN 1.0: calibration of p_start for later "
        "weeks (does the realised start rate cross one half at 0.5) and realised later starts of 'starter soon' "
        "against bench rows. MIN_CLAIMS 8: walk-forward win rate of the 75th-percentile price quoted from the "
        "last n earlier class claims only, n in {4, 8, 12, 16, all}, and how often 8 binds."))
    print(protocol.registry_table(REG))


if __name__ == "__main__":
    register()
