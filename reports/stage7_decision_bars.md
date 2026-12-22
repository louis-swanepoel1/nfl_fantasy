# Stage 7: the decision bars (`MIN_GAIN`, `FA_EDGE`, `SLOT_SWITCH_MIN`, `KDEF_KEEP`, `SWAP_MAX_COST`, `CLOSE`)

22 Dec 2026. Stage 7 of `reports/constants_inventory.md`. Owner, 22 Dec (option card, on whether the 0.5-point bars
are his): "Derive them". They are treated as chosen; any change comes back to him. Research only: no live number
or advice changes. Code: `scripts/dev/stage7/bars.py`, `bars_score.py`; registry:
`reports/registry/stage7_decision_bars.jsonl` (registered in commit `2aeab78`, before any score).

## Verdict

| Constant | Today | Verdict | Derived |
|---|---|---|---|
| `waivers.MIN_GAIN` | 0.5 | **Confirmed, now measured** | Level from 0 to 1.0; the crossing sits between 0.25 and 0.5 |
| `waivers.FA_EDGE` | 0.5 | **Not derivable, stays chosen** | Nothing from 0 to 3 differs; the two readings of the claim's chance disagree |
| `model.KDEF_KEEP` | 0.5 | **Not derivable in this league (56 pairs); measured on a stand-in, stands** | Level from 0 to 0.5; 0.75 and above loses |
| `model.SLOT_SWITCH_MIN` | 0.5 | **Costs a little; a tidiness choice, stays** | On points alone the bar is 0: about 0.24 points given up per reshape it skips |
| `model.SWAP_MAX_COST` | 1.0 | **Not replayable; from measured parts it is cautious** | About 2.0 for a Questionable starter; 1.0 fits a starter 90% to play. Wired off |
| `future.CLOSE`, `suggestions.CLOSE` | 0.9 | **Confirmed** | 0.9 on this league's bench calls; 0.8 on all same-position pairs |

- **One switch wired, off:** `model.SWAP_COST_TUNED` (`SWAP_COST_DERIVED` 2.0, read through `model.swap_max_cost()`),
  with `tests.test_decision_bars` in the deploy gate. Off, every plan is the same as before.
- **Owner decisions.** (1) Rule 5's "a swap costs ≤ 1 projected point": keep 1.0 or take 2.0 (below). (2)
  `SLOT_SWITCH_MIN`: keep 0.5 for a steadier lineup, or lower it; not wired, the gain is small. Nothing else needs him.
- **Stage 5's DEF note** (a lower stream bar, 0.5: +0.22 ± 0.14 on the top-12 sample): not supported in the league
  sample at the claim's cost (1.5 against 0.5: +0.08 ± 0.23; 1.0: −0.01 ± 0.14). `STREAM_GAIN` 1.5 stays.

## Data and method
- **Numbers.** RB, WR, TE: this week's served Blend number, rolling origin 2021–26 (Stage 6's frames, no member
  refitted). K, DEF: the Base model's walk-forward numbers (Stage 5's rows). Realised = points scored.
- **League sample, 2023–26.** Each team's roster from the week before's matchup; a free agent is on no roster then.
  The lineup is the six skill spots (RB, WR, WR, TE, FLEX, FLEX) picked on our numbers; 647 team-weeks had all six.
- **General sample, 2021–26.** Same-position pairs among each week's top 36 RB, 48 WR and 18 TE by our number
  (177,723 pairs), and pairs among the 12 K (DEF) with the most points a game to date (4,114 and 5,014).
- **Bar search.** Policy "move when the projected gain is at least the bar", net points a team-week against today's
  bar, grid 0 to 3 by 0.25; nested by leave-one-season-out with walk-forward picks beside it; 2026 confirms. SEs by
  bootstrap over season-weeks. A new value needed the nested choice to beat today's by over 2 SE, in 3 of 4 seasons,
  not worse on 2026. No bar met that.
- **What this can't see.** A player with no graded row that week (bye, inactive) is left out, so a pickup who sat is
  not counted against the bar. Rosters are a week old. QB is left out (no walk-forward QB frame; QB adds have the
  owner's 2-point bar). Our RB/WR/TE numbers are medians, so a gap in them understates the gap in points a little.
  The served rest-of-season number can't be replayed: every curve is on this week's number. One league, four seasons.

## `MIN_GAIN` 0.5: confirmed
A free RB, WR or TE's projected gain is my best lineup with him less without; realised is the same two lineups on
points scored. 509 of 647 team-weeks had a free agent who raised the lineup.

| Projected gain | Best free candidate, this week | Same, a week over 4 weeks held | Every candidate (3,385) |
|---|---|---|---|
| 0 to 0.25 | −0.79 ± 2.36 (n 13) | +0.94 ± 1.06 | −0.35 ± 0.55 (n 440, won 50%) |
| 0.25 to 0.5 | +1.43 ± 2.00 (n 35) | +2.42 ± 1.03 | +1.25 ± 0.69 (n 442, won 56%) |
| 0.5 to 0.75 | +1.01 ± 2.79 (n 24) | +1.49 ± 0.89 | +2.23 ± 0.59 (n 365, won 61%) |
| 0.75 to 1.0 | +1.94 ± 2.04 (n 29) | +0.69 ± 0.62 | +1.65 ± 0.55 (n 331, won 58%) |
| 1.0 to 1.5 | +0.05 ± 1.42 (n 85) | +1.66 ± 0.59 | +1.92 ± 0.61 (n 554, won 59%) |
| 1.5 to 2.0 | +1.32 ± 1.69 (n 58) | +0.76 ± 0.70 | +2.57 ± 0.64 (n 370, won 61%) |
| 2.0 to 3.0 | +2.52 ± 1.19 (n 90) | +1.99 ± 0.66 | +3.13 ± 0.56 (n 462, won 62%) |
| 3.0+ | +6.41 ± 2.10 (n 175) | +3.62 ± 0.99 | +5.74 ± 0.97 (n 421, won 72%) |
| Line, gains 0 to 3 | a +0.06 ± 1.37, b 0.85 ± 0.67 | a +1.36 ± 0.67, b 0.13 ± 0.39 | a +0.43 ± 0.44, b 1.23 ± 0.21 |

- **Where a pickup stops paying.** On every candidate, a gain under 0.25 is a coin (−0.35 ± 0.55, won 50%); from
  0.25 it clears a $1 claim's 0.39 points (+1.25 ± 0.69). The crossing is between 0.25 and 0.5.
- "Held 4 weeks": the roster frozen, the lineup re-picked on each week's own numbers. A small gain today kept its
  worth (under 0.5 today: +2.0 ± 0.9 a week), so a low bar is not hiding one-week wonders.

### Net points a team-week against today's 0.5 (share of team-weeks that move)

| Bar | No cost | $1 claim (primary) | Claim + the drop's next 3 weeks, this week's gain only | 4 weeks' gain − claim − drop (points over 4 weeks) |
|---|---|---|---|---|
| 0 | +0.06 ± 0.12 (100%) | +0.03 ± 0.12 | −0.13 ± 0.15 | +0.40 ± 0.28 |
| 0.25 | +0.08 ± 0.11 (77%) | +0.06 ± 0.11 | −0.05 ± 0.13 | +0.40 ± 0.25 |
| 0.5 | 0 (71%) | 0 | 0 | 0 |
| 0.75 | −0.04 ± 0.10 (68%) | −0.02 ± 0.10 | +0.01 ± 0.12 | −0.18 ± 0.15 |
| 1.0 | −0.13 ± 0.16 (63%) | −0.09 ± 0.16 | +0.11 ± 0.18 | −0.11 ± 0.22 |
| 1.5 | −0.13 ± 0.25 (50%) | −0.05 ± 0.25 | +0.65 ± 0.27 | −0.44 ± 0.38 |
| 2.0 | −0.25 ± 0.33 (41%) | −0.13 ± 0.33 | +0.68 ± 0.33 | −0.56 ± 0.53 |
| 3.0 | −0.60 ± 0.42 (27%) | −0.43 ± 0.42 | +0.90 ± 0.45 | −1.10 ± 0.84 |
| Best bar, all seasons | 0.25 | 0.25 | 3.0 | 0 |
| Bar the other seasons chose (2023–26) | 1.5, 0.25, 0, 0.25 | 1.5, 0.25, 0, 0.25 | 2.75, 3.0, 3.0, 2.25 | 0, 0.25, 0, 0.25 |
| Nested v today | −0.20 ± 0.15 (z −1.4), 1 of 4 | −0.20 ± 0.14 (z −1.4), 1 of 4 | +0.78 ± 0.43 (z 1.8), 4 of 4 | +0.35 ± 0.26 (z 1.4), 2 of 4 |

- **Reading.** At the registered cost, 0.5 is inside 1 SE of the best bar (0.25: +0.06 ± 0.11) and the nested
  choice loses to it; 2026 at the others' pick (0.25): −0.18 (z −1.0). Confirmed, level from 0 to 1.0.
- The third column sets one week of gain against three weeks of the dropped bench player (3.1 ± 0.4 lineup points
  over three weeks), so it asks for a high bar; it is a mismatch, kept because it was registered. With the horizons
  matched (last column) a lower bar reads better, not a higher one (0.25: +0.40 ± 0.25 over four weeks, z 1.6):
  inside the noise, the direction noted.
- **By position (diagnostic, best candidate at each).** A gain under 1 point: RB +3.36 ± 1.65 (n 90), WR −0.70 ±
  1.18 (n 98), TE −0.44 ± 1.25 (n 106); WR and TE together −0.57 ± 0.71. Lines: RB a +2.50 ± 1.97, WR a −1.71 ±
  1.37 (b 1.73 ± 0.62), TE a −1.41 ± 1.36, K a −0.99 ± 0.72, DEF a −1.00 ± 1.24. A small RB edge paid and a small
  WR or TE edge did not, but no position's line differs from another's by 2 SE. Follow-up, not a finding.

## `FA_EDGE` 0.5: not derivable
The best projected free K/DEF stands for the claim, the second best for the free add; d is their projected gap.
Who is free on game day can't be replayed.
- K: 46 stream team-weeks (edge 1.5+), 30 where the second also clears 1.5. Too few to read.
- DEF: 416 and 343. The best outscored the second by a + b × d with a +3.34 ± 1.64 and b −2.29 ± 1.85: no slope
  the right way, so the projected gap between two free defences carries no information we can measure.
- Net points a stream team-week against 0.5, DEF. Claim lands 56% of the time: edge 0 +0.31 ± 0.50, 0.75 +0.43 ±
  0.26, 1.0 +0.24 ± 0.35, 2.0 +0.51 ± 0.59; nested −0.04 ± 0.24. Claim always lands: edge 0 +0.89 ± 0.69, 0.75
  +0.28 ± 0.29, 1.5 −0.14 ± 0.47; nested +0.17 ± 0.33. One reading wants a wider edge, the other none. Stays chosen.

## `KDEF_KEEP` 0.5: stands, on a stand-in
- **League:** only 5 team-weeks held two graded kickers and 51 two defences (registered floor: 150). Sleeper's
  starter was the one we project higher in 42 of the 51. Not derivable here.
- **Stand-in, pairs among the top 12, 2021–26.** A projected point is a realised point (K b 1.11 ± 0.29, DEF b
  0.90 ± 0.18; a +0.15 ± 0.21 and +0.27 ± 0.29).

| Bar (points a pair against 0.5) | K (4,114 pairs) | DEF (5,014 pairs) |
|---|---|---|
| 0 | +0.10 ± 0.06 | −0.01 ± 0.05 |
| 0.25 | +0.01 ± 0.05 | +0.04 ± 0.04 |
| 0.75 | −0.17 ± 0.05 | −0.06 ± 0.03 |
| 1.0 | −0.31 ± 0.08 | −0.17 ± 0.04 |
| 1.5 | −0.57 ± 0.13 | −0.31 ± 0.07 |
| Nested v today | +0.10 ± 0.06 (z 1.5), 4 of 6 | +0.04 ± 0.04 (z 1.1), 5 of 6 |

- Level from 0 to 0.5; a bar of 0.75 or more gives points away (K z −3.4, DEF z −1.9). 0.5 is the top of the level
  range: it keeps Sleeper's starter on a near tie at no measured cost.

## `SLOT_SWITCH_MIN` 0.5: costs a little
The in-doubt starters and auto-sub pairs that make a reshape are not in the replay. Stand-in: the gap between a
bench player and the starter he would push out (1,310 league pairs), and all same-position pairs.

| Projected gap | League pairs: realised gap | All same-position pairs |
|---|---|---|
| 0 to 0.25 | +1.26 ± 1.14 (n 91) | +0.20 ± 0.12 |
| 0.25 to 0.5 | +2.04 ± 1.00 (n 111) | +0.29 ± 0.12 |
| 0.5 to 0.75 | −1.80 ± 1.01 (n 86) | +0.82 ± 0.14 |
| 0.75 to 1.0 | +2.24 ± 0.93 (n 95) | +0.75 ± 0.12 |
| 1.0 to 1.5 | +2.38 ± 0.75 (n 161) | +1.41 ± 0.09 |
| 1.5 to 2.0 | +2.62 ± 0.81 (n 163) | +1.64 ± 0.11 |
| 2.0 to 3.0 | +2.84 ± 0.87 (n 216) | +2.57 ± 0.11 |
| Line, 0 to 3 | a +0.84 ± 0.72, b 0.87 ± 0.57 | a +0.05 ± 0.07, b 0.99 ± 0.06 |

- A projected point of gap is a realised point from zero up: no dead zone that a bar protects against. Under 0.5 the
  higher number scored +0.24 ± 0.08 more (all pairs; league pairs +1.69 ± 0.79, noisy).
- A switch is free, so on points the bar is 0 and 0.5 gives up about 0.24 points each time it skips a reshape. How
  often that is live can't be counted (a reshape needs a starter in doubt and a spare sub). The bar buys a lineup
  that doesn't reshuffle for a quarter point. Not wired: the reshape search stops on "no switch gains the bar", so a
  bar of 0 needs its tie rule checked first.

## `SWAP_MAX_COST` 1.0: cautious
Not replayable (kickoff order, the day's listings, lineups before kickoff). Registered formula: holding a later
spot pays while cost × slope ≤ (chance he sits) × (the backup's points).
- Chance he sits: 20% ± 2 (Questionable starters, 381 events, `reports/q_backup.md`).
- The backup: the best bench player who fits a skill spot scored 10.4 ± 0.3 (590 team-weeks; projected 9.0).
- Slope: 0.99 ± 0.06 realised points a projected point (all pairs; league pairs 0.87 ± 0.57).
- **Break-even: 2.1 points** (2.4 at the league slope, 16th–84th percentile 1.4 to 6.9). By his chance to sit: 10%
  → 1.05, 20% → 2.1, 30% → 3.1.
- So 1.0 is the break-even for a starter about 90% to play and turns down swaps that pay for the usual Questionable
  one. The better form scales with his chance: cost ≤ (1 − chance) × the backup's number. `SWAP_COST_DERIVED` 2.0 is
  wired off; by the registration this run can't adopt it (parts, not a replay).
- Live reach is small: with Sleeper's two auto-subs a week this manual path runs only beyond the allowance.

## `CLOSE` 0.9: confirmed
Pick-right = the starter outscored the bench player (ties half), by ratio of bench number to starter number.

| Ratio | League bench calls: in the bin | League: at or above | All pairs: in the bin | All pairs: at or above |
|---|---|---|---|---|
| 0.70 | 56.0% ± 5.3 (n 125) | 57.6% ± 2.0 | 63.4% ± 0.6 | 57.0% ± 0.3 |
| 0.75 | 63.8% ± 4.7 (n 138) | 57.9% ± 1.9 | 60.8% ± 0.5 | 55.8% ± 0.3 |
| 0.80 | 58.6% ± 4.1 (n 140) | 56.7% ± 2.2 | 58.4% ± 0.4 | 54.6% ± 0.2 |
| 0.85 | 59.1% ± 3.2 (n 193) | 56.3% ± 2.3 | 55.6% ± 0.4 | 53.3% ± 0.2 |
| 0.90 | 49.7% ± 4.3 (n 183) | 54.9% ± 3.0 | 53.2% ± 0.4 | 52.1% ± 0.3 |
| 0.95 | 59.7% ± 4.2 (n 196) | 59.7% ± 4.1 | 51.1% ± 0.4 | 51.1% ± 0.4 |

- **Registered reading (league):** the lowest edge from which our call is right 55% or less is 0.9 (54.9% ± 3.0).
  By season it is noisy (0.75, none, none, 0.9; the other seasons' picks none, 0.8, 0.9, 0.9), so no new value.
- **All pairs:** the same rule gives 0.8 (every season 0.75 to 0.85); a single bin reaches 55% at about 0.87. A flag
  at 0.8 would mark about twice as many calls (29% of bench calls are at 0.9+ today). 0.9 is the tighter, honest
  "this one is a coin" line; 0.8 to 0.9 are calls we get right 56 to 58% of the time.
- Beside it: `model._swap_plan` has its own close-call ratio, 0.85, not in the inventory. Listed for Stage 1's table.

## Not covered
`with_without.MIN_GAP` 0.5 and `stakes.LATER_MIN` 0.5 (the inventory's Stage 7 row) were not in this brief.

## Reproduce
`python scripts/dev/stage7/bars.py score <scratch>` (needs Stage 5's `kdef_rows.json` and Stage 6's
`cuts_*.npz` in the sibling scratch folders), then `record`. Under 2 seconds.
