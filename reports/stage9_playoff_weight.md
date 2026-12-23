# Stage 9: the playoff weight, `PLAYOFF_WEIGHT` 1.5

22 Dec 2026. Stage 9 of `reports/constants_inventory.md` (owner, 22 Dec: every number must show how it was
derived; on this one: "Derive it"). Code: `scripts/dev/stage9/weight.py`, `decisions.py`; registry:
`reports/registry/stage9_playoff_weight.jsonl` (registered in commit `90ff919`, before any score). No live number
changes: the measured values are wired **off** (`scripts/playoff_weight.py`, `TUNED = False`).

## Verdict
- **1.5 is not what the odds say.** A point in a playoff week is worth **0.97** of a regular-week point to the
  owner's goals (68% 0.92–1.03, 95% 0.88–1.10; decision weeks 6–13, this league 2023–26, all 12 teams). The
  registered rule: 1.5 stands if inside the 95% interval. It is outside, so the measured value is wired off and
  the choice goes to the owner.
- **The three copies are two different rules.** `model.ros` and `trades.week_weight` count every playoff week
  1.5× (flat). `bid_value.week_weights` (waivers, drops, bids) counts it 1.5 × my playoff chance, about 0.75× for
  a typical team. Measured in each form: flat **0.97**; by chance **1.90** (95% 1.71–2.17). So the flat copies
  read playoff weeks too high and the by-chance copy reads them too low. They now have one home,
  `scripts/playoff_weight.py`, which names both forms.
- **One constant is a rough summary.** The weight falls through the season (1.9 in Week 1, 0.6 in Week 14) and
  depends on the team: contenders 2.1, the bubble 0.84, teams already out 1.6 (they play for last place). Half of
  all team-weeks sit between 0.78 and 1.35; a tenth are over 3.2.
- **A per-team weight would fit better, and the board already holds it** (described below, not built).
  Multiplying by the playoff chance is the worst form tested: it gives a team that is out almost no playoff
  weight, though the toilet bowl decides last place.
- **Decisions barely move.** On 75 saved boards (2026 Weeks 12–14), the measured flat weight changes the top add
  on 2 of 54 and the cheapest drop on 1 of 66; the measured by-chance weight changes the top add on 3 of 54.
- **Owner decision:** keep 1.5 (his rule's text), switch the measured values on (`playoff_weight.TUNED`), or
  have the per-team weight built. Switching on changes regular-season advice only in waivers, drops and bids
  (nothing there moves before September 2027); the flat form also sets how a this-season point compares with a
  keeper point in Trades, which could move now. That last effect was not replayed.

## Registration (before any score)
- **Primary, `flat_ratio`:** U′(team, week) = the owner's goals (`config.json`: playoffs 1.0 × Δ playoff odds +
  title 1.0 × Δ title odds + avoid last 0.5 × Δ not-last odds) per expected point added to that team in that one
  week. Weight R = Σ over team-cases of the mean U′ over Weeks 15–17 ÷ Σ of the mean U′ over the regular weeks
  still to play (the decision week included). Decision weeks 6–13, all 12 teams equally. Interval: bootstrap over
  the 48 team-seasons. Verdict fixed beforehand: inside the 95% interval, 1.5 stands as measured; outside, the
  derived value is wired off and goes to the owner.
- **Diagnostics (never adoptable from this run):** `bid_form` (c in c × playoff chance), `by_standing`,
  `per_team`, `delta6`, `decisions`. A sensitivity to `TAU` (24, 72) was added after the scores and is marked so.
- No walk-forward pick: nothing is fitted on outcomes. The weight is a property of the league's rules and of
  `league_sim`, whose odds Stage 4 measured.

## Method
- **Cases:** Stage 4's point-in-time replay: this league 2023–26, as-of Weeks 1–14 (56 cases, 672 team-cases):
  rosters as they stood, results from earlier weeks, walk-forward projections, distributions fitted on earlier
  weeks.
- **Simulator:** Stage 4's numpy copy of `league_sim.simulate` at today's `TAU` 48 and `BLEND` 0.5: head to head
  plus the median game in regular weeks, seeding, the reseeded six-team bracket with byes for seeds 1 and 2, the
  toilet bowl (the loser advances; seeds 11 and 12 have the Week 15 bye). No median game in playoff weeks.
- **The bump:** +3 expected points to one team in one week, 20,000 draws, the same draws with and without, so the
  difference carries no simulation noise between runs. A playoff-week point counts only in draws where that team
  plays a title-path or last-place-path game that week: a bye, a place game or an eliminated week adds nothing.
- **What the interval is:** the spread over which team-seasons we happened to have. It does not cover the
  simulator being wrong. Four seasons of one league; 384 team-cases in the primary are 48 team-seasons.

## The weight
| View | Weight | 68% | 95% | Team-cases |
|---|---|---|---|---|
| **Flat, decision weeks 6–13 (primary)** | **0.97** | 0.92–1.03 | 0.88–1.10 | 384 |
| Flat, decision weeks 1–14 | 1.09 | 1.04–1.15 | 0.99–1.22 | 672 |
| By chance: c in c × playoff chance, weeks 6–13 | 1.90 | 1.80–2.03 | 1.71–2.17 | 384 |
| Today | 1.5 | | | |

A regular-week point moves the goals by 0.11 points of odds at Weeks 6–13; so does a playoff-week point. Of the
0.97, 0.64 is the title and 0.33 is avoiding last place.

### By standing at the decision week (weeks 6–13)
| Standing (playoff odds) | Share of team-cases | Weight | 95% | Goal change per point: regular week | playoff week |
|---|---|---|---|---|---|
| Contender (80%+) | 13% | 2.10 | 1.46–3.07 | 0.06 | 0.12 |
| Bubble (20–80%) | 72% | 0.84 | 0.80–0.89 | 0.14 | 0.12 |
| Out (under 20%) | 14% | 1.61 | 1.06–2.39 | 0.05 | 0.08 |

Goal change is in points of odds per projected point. A contender's or an eliminated team's regular weeks decide
little, so their playoff weeks weigh more; a bubble team's regular weeks decide the most.

### By decision week (all teams)
| Week | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Weight | 1.89 | 1.83 | 1.70 | 1.59 | 1.48 | 1.35 | 1.24 | 1.14 | 1.10 | 0.98 | 0.88 | 0.75 | 0.69 | 0.60 |
| 95% low | 1.83 | 1.74 | 1.63 | 1.53 | 1.42 | 1.30 | 1.18 | 1.08 | 1.02 | 0.89 | 0.77 | 0.65 | 0.55 | 0.43 |
| 95% high | 1.96 | 1.92 | 1.77 | 1.65 | 1.55 | 1.42 | 1.30 | 1.20 | 1.20 | 1.09 | 1.03 | 0.91 | 0.90 | 0.92 |

The playoff-week value hardly moves (0.10 to 0.115 points of odds per point); the regular weeks left grow from
0.06 to 0.17 each as fewer remain. 1.5 is right at Week 5. Bubble teams go from 1.9 (Week 1) to 0.23 (Week 14);
contenders stay between 1.8 and 2.9 from Week 6 on, and teams out between 1.2 and 2.5 in Weeks 6–13 (4.9 in
Week 14, on few teams).

### By playoff week and by season (weeks 6–13)
| Week 15 | Week 16 | Week 17 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| 0.28 | 1.09 | 1.55 | 1.03 | 0.91 | 0.99 | 0.98 |

Week 15 counts least: four teams have a bye and its winners still need two more wins. Week 17 counts most for
the few who reach it. The flat weight treats the three alike.

### Is one constant a fair summary?
Each team-case's own playoff share (playoff ÷ (playoff + regular), per week; 1.5 is a share of 0.60), 371
team-cases: 10th to 90th percentile 0.35 to 0.76, median 0.52 (a weight of 1.10; middle half 0.78 to 1.35).
Mean absolute error of each form against the team's own share:

| Form | Error in the share |
|---|---|
| Flat 0.97 (measured) | 0.116 |
| Title × chance of a title game + avoid last × chance of a last-place game, one scale | 0.122 |
| Flat 1.5 (today: `model.ros`, trades) | 0.139 |
| 1.90 × playoff chance (measured c) | 0.154 |
| 1.5 × playoff chance (today: waivers, drops, bids) | 0.170 |

The by-chance form is the worst because it ignores the toilet bowl: a team at 5% to make the playoffs gets a
weight of 0.08, where the odds say 1.6. No simple form gets inside 0.11; the weight depends on how much each
regular week still decides for that team, which only its own odds know.

### Sensitivity
- **+6 points instead of +3:** 0.97 (95% 0.87–1.09), c 1.88; by standing 2.03, 0.84, 1.67.
- **`TAU` 24 and 72 (added after the scores, not registered):** 0.87 (0.75–1.03) and 1.01 (0.92–1.12); c 1.68 and
  1.96. 1.5 is outside every interval.

## Do decisions change?
75 distinct saved boards from 2026 Weeks 12, 13 and 14 (11, 43, 21; development builds, several a week, so not
independent), 54 with two or more waiver rows carrying weekly numbers. An approximation, not the planner: rows
re-ranked from the saved weekly projections and weekly lineup gains.

| Change | Top add differs | Top three differ | Cheapest drop differs |
|---|---|---|---|
| Flat 1.5 → 0.97 (rest of season over the drop) | 2 of 54 | 6 of 54 | 1 of 66 |
| Flat 1.5 → 2.0 (the other side, for scale) | 1 of 54 | 0 of 54 | 0 of 66 |
| By chance 1.5 → 1.90 (weighted lineup gain) | 3 of 54 | 4 of 54 | not saved |
| By chance 1.5 → flat 0.97 (no playoff chance) | 7 of 54 | 14 of 54 | not saved |
| By chance 1.5 → the team's own standing and week | 8 of 54 | 14 of 54 | not saved |

Late weeks are where the weight matters most to the order (playoff weeks are most of what is left), and at the
measured values the top add still holds on 51 or 52 boards of 54. Bids were not replayed: the weight also sets dollars a lineup point.

## A per-team weight (described, not built)
`stakes.week_values(board)` already returns, for the board's team, the goal change per projected point in every
week left: regular weeks through the head-to-head and median win slopes and `league_sim`'s counterfactuals,
playoff weeks through `playoff_swing` (chance of playing × the title or last-place swing). The per-team weight is
that table divided by its mean over the regular weeks left, read by `bid_value.week_weights` in regular-season
weeks as it already reads the bracket shares in playoff weeks. It would carry the week (1.9 early, 0.6 late), the
standing, the toilet bowl and Week 15's lower value without a constant. Size M: one function, the rows, drop
costs and bids already read `week_weights`; `model.ros` and Trades would need the same table per team. It needs
its own stage: a replay of the planner, not the re-rank above.

## What was wired
- `scripts/playoff_weight.py` (standard library): `TODAY` 1.5, `FLAT_DERIVED` 1.0, `BY_CHANCE_DERIVED` 1.9,
  `TUNED = False`; `flat()` serves `model.PLAYOFF_WEIGHT` and `trades.PLAYOFF_WEIGHT`, `by_chance()` serves
  `bid_value.PLAYOFF_WEIGHT`. Off, every number is as before.
- Playoff weeks are untouched by the switch: `bid_value.week_weights` on bracket shares keeps 1.5 × share.
- `tests/test_playoff_weight.py` (numpy hidden, in `OFFLINE_TESTS`): off is 1.5 in all three readers; on reads
  1.0 and 1.9; a regular week is always 1; playoff weeks keep the bracket shares. Changing `TODAY` or flipping
  `TUNED` fails it.

## Limits
- One league, four seasons, one simulator. The intervals are over team-seasons only.
- The decisions replay is Weeks 12–14 of 2026 and re-ranks saved numbers; it is not the planner and not bids.
- A waiver add is not one point in one week: a player who helps in playoff weeks usually helps before them too.
  The weight only matters for players whose playoff weeks differ from their regular weeks (schedule, a return
  from injury, a bye).
