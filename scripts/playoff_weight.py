"""The playoff weight: what a Week 15-17 point counts against a regular-week point, in a regular-season week.

One home for the three copies (model.PLAYOFF_WEIGHT, trades.PLAYOFF_WEIGHT, bid_value.PLAYOFF_WEIGHT), which
are two different forms:
  flat       rest-of-season value (model.ros) and trades (trades.week_weight): every playoff week x weight;
  by chance  waivers, drops and bids (bid_value.week_weights): every playoff week x weight x my playoff chance.
In playoff weeks neither applies: the brackets set the weights (stakes.bracket_week_shares).

TODAY 1.5 is rule 8's text. Measured in Stage 9 (22 Dec 2026, reports/stage9_playoff_weight.md): what a point
is worth to the owner's goals in each week, from league_sim on this league's 2023-26, decision weeks 6-13:
flat 0.97 (95% 0.88-1.10), by chance 1.90 (95% 1.71-2.17). Neither interval holds 1.5, so the measured values
sit here, OFF: TUNED changes only on the owner's word (it is his rule's number). The weight is not one number:
1.9 in Week 1 to 0.6 in Week 14; contenders 2.1, the bubble 0.84, teams out 1.6. Standard library only.
"""
TODAY = 1.5
FLAT_DERIVED = 1.0          # 0.97 measured, 95% 0.88-1.10
BY_CHANCE_DERIVED = 1.9     # 1.90 measured, 95% 1.71-2.17
TUNED = False               # the owner's switch: False serves rule 8's 1.5 everywhere


def flat() -> float:
    return FLAT_DERIVED if TUNED else TODAY


def by_chance() -> float:
    return BY_CHANCE_DERIVED if TUNED else TODAY
