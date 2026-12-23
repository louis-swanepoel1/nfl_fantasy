# Redo R5: the per-team, per-week weight

23 Dec 2026. Follows `reports/derivation_protocol.md` and Stage 9 (`reports/stage9_playoff_weight.md`).
Owner, 23 Dec: playoff weight → "Per-team weight"; and "The points counting the same amount is fine. But stakes
matter. Not coming in last place is a priority in a toilet bowl i.e. win a matchup as soon as possible. In the
championship, the first win is the priority, and then the next one. Waivers should replicate it so."
Code: `scripts/dev/r5/replay.py`, `tables.py`, `cheap.py`, `k2.py`; every table: `scripts/dev/r5/tables_output.txt`;
registry: `reports/registry/redo_r5_team_weight.jsonl` (registered in `804f9ac`, before any score). No live code
changed.

## Verdict
- **The per-team weight is defined and it reproduces both of the owner's sentences**, on one condition: the
  decision week must be drawn as the matchup card draws it. Then this week is 1.00 and a later round 0.4 to 0.6.
  Drawn as league odds draw it today, later rounds weigh more than this week (1.00, 1.15, 1.94).
- **It does not pass the replay.** On realised points the per-team weight is no better than today's waiver form:
  −0.04 ± 0.05 goal points a decision (z −0.8), 2026 z −0.2, targeted rows z −1.2 (contenders z −1.7). The sound
  path needs all three at −1 or better, so it fails on the targeted rows. The card-week form (z −1.7) and the
  cheap form the board could compute today (z −1.6) are worse.
- **Flat passes.** Every week counting the same (Stage 9's derived 0.97) scores +0.00 ± 0.03 (z 0.0), 2026
  z +1.7, targeted z +0.8, and only the flat forms lean the right way on the realised season (+0.28 ± 0.38).
  That is the owner's first sentence ("the points counting the same amount is fine"), measured.
- **Why the per-team weight loses:** it is right in the simulator's world (its picks are worth +0.02 more as
  projected, z 2.3), but a top add delivers about an eighth of its projected goal value in this replay (+0.24
  realised against +1.82 projected). A weight that leans 2 to 4 times on Weeks 16–17 for a contender leans on
  the least reliable numbers.
- **Playoff weeks already do what the owner asked.** Today's bracket shares (1.00 this week, 0.50 next, 0.30
  the week after; 0 on a bye, a place game or once out) sit within 0.1 of the measured weight for this week and
  next. The per-team weight changes 4 of 108 playoff-week picks and no score.
- **Recommendation for the chief of staff:** build the weight table behind a three-way switch, default today's.
  Propose "flat" to the owner (it passes). It is not Stage 9's `playoff_weight.TUNED`, which would give waivers
  1.9 × playoff chance, a form this replay did not run and whose shape is the one that fails out teams. Keep
  "team" off, and
  log each board's table and its pick under each mode in the wide ledger so 2027 grades it on the real planner.
  The owner chose the per-team weight before this replay existed; this result goes back to him.
- **Found on the way:** `stakes.week_values` prices every later week on this week's matchup-card spread, so
  its later weeks read about 2.6 times the simulator's (median). The claim, wait or skip lines read it today.

## 1. Definition
**U′(team, week | d)** = the change in the owner's goals (`config.json`: playoffs 1.0, title 1.0, avoid last
0.5) per expected point added to that team's score in that one week, seen from decision week d.
**w(team, week) = U′(team, week) ÷ U′(team, d)**, so this week is 1. When this week decides nothing (a bye, a
place game, a decided week) the first week that counts is 1. Every reader takes a weighted mean (`goal_avg`,
`dollars_per_week`), so the scale never reaches a decision.

| Week | U′ |
|---|---|
| Regular week | head-to-head win slope × goal change if that one result flips + median win slope × the same for the median game (`league_sim` `gap_h`, `gap_m`) |
| Playoff week | win slope × chance of a title or last-place game that week × (title × title swing + avoid last × last-place swing) (`playoff_swing`) |
| Bye, place game, season over, decided game | 0 |

The decision week's slope comes from the matchup card (no strength offset: this week's lineups are known).
Later weeks carry the simulator's offset (`league_sim.TAU` 48), so their games are less predictable and a point
buys less win chance. Stage 4 measured both: the offset calibrates season odds; the card calibrates this week.

### The weight in regular-season weeks (this week = 1; ratio of sums; `n` = decision week as the card)
| Decision weeks | Standing | Team-decisions | Next regular weeks | Week 15 | Week 16 | Week 17 |
|---|---|---|---|---|---|---|
| 6–9 | all | 192 | 0.72 | 0.19 | 0.90 | 1.25 |
| 10–12 | contender (80%+) | 30 | 0.35 | 0.10 | 1.02 | 1.55 |
| 10–12 | bubble | 87 | 0.63 | 0.17 | 0.34 | 0.51 |
| 10–12 | out (under 20%) | 27 | 0.26 | 0.09 | 1.01 | 1.39 |
| 13–14 | contender | 32 | 0.56 | 0.38 | 1.49 | 2.12 |
| 13–14 | bubble | 30 | 0.56 | 0.08 | 0.10 | 0.17 |
| 13–14 | out | 34 | 0.45 | 0.35 | 1.20 | 1.79 |

Per team the playoff weight (mean of Weeks 15–17 over this week) runs 0.22 to 4.3 (10th to 90th percentile,
median 0.67). Today's waiver form (1.5 × playoff chance) runs 0.03 to 1.34: it gives a team that is out almost
nothing for the toilet bowl. Cells under 30 team-seasons (contender, out) are thin and named so.

### The owner's two sentences (playoff-week decisions, 2023–25; goal change ×100 per point)
| Decision | Bracket state | Teams | This week | Next | Week after | Normalised | Today's shares |
|---|---|---|---|---|---|---|---|
| Week 15 | title, plays | 12 | 0.251 | 0.097 | 0.136 | 1.00, 0.39, 0.54 | 1.00, 0.50, 0.30 |
| Week 15 | toilet bowl, plays | 12 | 0.110 | 0.046 | 0.065 | 1.00, 0.42, 0.59 | 0.50, 0.25, 0.15 |
| Week 15 | title, bye | 6 | 0 | 0.189 | 0.297 | 0, 0.63, 1.00 | 0, 1.00, 0.40 |
| Week 15 | toilet bowl, bye | 6 | 0 | 0.093 | 0.156 | 0, 0.60, 1.00 | 0, 0.50, 0.21 |
| Week 16 | title game | 12 | 0.512 | 0.253 | | 1.00, 0.49 | 1.00, 0.50 |
| Week 16 | last-place path | 12 | 0.279 | 0.135 | | 1.00, 0.48 | 0.50, 0.25 |
| Week 16 or 17 | no goal game | 36 | 0 | 0 | | 0 | 0 |

- **Toilet bowl: win a matchup as soon as possible.** A team that plays this week has this week at 1.00 and the
  later rounds at 0.42 and 0.59: they only happen if it loses, and a win ends its risk, after which every later
  week is 0. All of the weight is the last-place goal (the title and playoff parts are 0).
- **Championship: the first win, then the next.** This week 1.00, the semi-final 0.39, the final 0.54 from
  Week 15; from Week 16, 1.00 and 0.49. Each week the game in front of the team is the largest.
- A last-place game weighs 0.44 of a title game (0.110 against 0.251): the goals' 0.5, measured.
- **With the offset in every week (league odds' default draw) the order reverses:** 1.00, 1.15, 1.94 for a
  title team that plays in Week 15. Persistent strength makes the simulator's later rounds closer games. The
  build must take the decision week from the card.
- Between two future rounds the later one weighs a little more (0.39 against 0.54): the final decides the title
  outright. Today's shares halve each round (0.50, 0.30) and so read the week after next about 0.25 low.

## 2. Replay
**Cases:** this league, 2023–26, decision Weeks 6–17 (2026: 6–14; its playoff matchups are not cached), all 12
teams: 540 team-decisions in 48 team-seasons, 499 with a move worth making. Stage 4's point-in-time cases and
its numpy copy of `league_sim.simulate` (20,000 draws, common random numbers), extended to Weeks 15–17 with
played rounds fixed at their scores.
**Decision:** the best add and drop pair by Σ weight × lineup gain, weeks d to 17. Values are point-in-time
(the week's walk-forward projection × chance to play, held flat, 0 on a bye); free agents are unrostered
players with a row, top 5 a position by projection and by this week's value.
**Forms:** a = today's waiver form (regular weeks 1, Weeks 15–17 at 1.5 × playoff chance; in playoff weeks 1.5 ×
bracket share); a′ = flat 1.5 (`model.ros`, trades); b = flat 0.97; c = per-team (offset every week, the
registered primary); n = per-team with the decision week as the card (registered after a 3-case smoke run of c,
before any pooled score); k = `stakes.week_values` on `league_sim.simulate`'s own swing blocks (Weeks 6–14);
k2 = k with later weeks on the simulator's spread (post-hoc, not registered).
**Judges** (goal points: 1 = one point of playoff or title odds, or two of last-place odds; per team-decision,
no move = 0, against a; SE by bootstrap over team-seasons):
- **J2 (primary):** simulated goals with the pick's realised weekly points (lineups set each week on that
  week's numbers, scored on actual points). It shares its simulator with c, so it tests the weight and the
  projections, not the simulator.
- **J1:** the season replayed on actual scores (2026: playoffs made only). Unbiased, very noisy.
- **J3:** simulated goals with the pick's projected points: what each form's pick is worth if projections hold.

### Results against today's waiver form (a)
| Form | Top pick changed (of 540) | Top drop changed | J2 pooled | J2 2026 | J2 targeted | J1 | J3 |
|---|---|---|---|---|---|---|---|
| a′ flat 1.5 | 52 | 13 | −0.015 ± 0.047 (z −0.3) | z −0.4 | z +0.9 | +0.28 ± 0.38 | +0.004 (z 0.4) |
| **b flat 0.97** | 32 | 8 | **+0.000 ± 0.030 (z 0.0)** | **z +1.7** | **z +0.8** | +0.28 ± 0.38 | +0.015 (z 1.6) |
| **c per-team (primary)** | 70 | 19 | **−0.037 ± 0.048 (z −0.8)** | **z −0.2** | **z −1.2** | −0.09 ± 0.52 | +0.022 (z 2.3) |
| n per-team, card week | 65 | 20 | −0.063 ± 0.037 (z −1.7) | z −0.6 | z −0.5 | −0.93 ± 0.46 (z −2.0) | +0.012 (z 1.2) |
| k cheap (432 rows) | 65 | | −0.076 ± 0.048 (z −1.6) | | | −0.58 ± 0.46 | +0.017 (z 1.4) |
| k2 cheap, later spread (432) | 71 | | −0.113 ± 0.055 (z −2.1) | | | −0.81 ± 0.62 | +0.014 (z 1.1) |

Targeted rows: teams under 20% or over 80% playoff odds, and playoff-week decisions (249 team-decisions). On the
card-week simulator (J2n) the order is the same: b +0.030 (z 0.7), c −0.033 (z −0.6), n −0.040 (z −0.8).

### c against a by cell (J2; cells under 30 team-seasons are thin)
| Cell | Team-decisions / team-seasons | Picks changed | J2 |
|---|---|---|---|
| Contender (80%+) | 68 / 20, thin | 8 | −0.272 ± 0.163 (z −1.7) |
| Bubble | 291 / 46 | 31 | −0.014 ± 0.054 (z −0.3) |
| Out (under 20%) | 73 / 19, thin | 27 | +0.033 ± 0.078 (z +0.4) |
| Weeks 6–9 | 192 / 48 | 24 | −0.005 ± 0.079 (z −0.1) |
| Weeks 10–12 | 144 / 48 | 22 | −0.169 ± 0.103 (z −1.6) |
| Weeks 13–14 | 96 / 48 | 20 | +0.055 ± 0.064 (z +0.9) |
| Weeks 15–17 | 108 / 36 | 4 | −0.002 ± 0.033 (z 0.0) |
| 2023, 2024, 2025, 2026 | 144, 144, 144, 108 | | z −0.2, +0.3, −2.1, −0.2 |

- No cell's optimum differs from the pooled one by 2 SE, so nothing earns its own value.
- **Out teams are where today's form is weakest:** every other form beats it there as projected (J3 z +2.2 to
  +2.4) and none loses on realised points (b +0.07, c +0.03, n +0.05). Today a team at 5% gives Weeks 15–17 a
  weight of 0.08, and the toilet bowl decides last place. Flat fixes that without the per-team table.
- **Level:** a's own pick is worth +1.82 goal points as projected and +0.24 ± 0.17 realised. The replay's
  projections are crude (flat, no delivery rates, no drop floors), so the ratio is not a claim about the board.

### Bids (weighted points a week of a's pick, each form ÷ today's; bids scale with it)
| Form | Median | 10th–90th | Moved 25%+ (of 499) | Where |
|---|---|---|---|---|
| b flat 0.97 | 1.00 | 0.87–1.03 | 31 | out teams 27 of 73 (down to 0.46) |
| c per-team | 1.00 | 0.78–1.07 | 55 | out 24 of 73 (down to 0.06), contenders 8 of 68, bubble 18 of 289 |
| n per-team, card week | 0.99 | 0.70–1.05 | 72 | out 31, contenders 17, bubble 24 |

An out team's bid on a regular-week add falls under every form: those weeks decide little for it.

## 3. Cost
- **Exact (numpy, 20,000 draws):** about 2.4 s a decision week for all 12 teams (Stage 9: 136 s for 56 cases).
  Not allowed at runtime (standard library only); in pure Python it is one simulation per team and week.
- **Cheap (what a build already holds):** `league_sim.simulate(views = every team)` runs once when every team's
  board is built (`model.py`, `all_views`): median 28 s here at 10,000 draws on a loaded 4-core machine (10–49 s by
  weeks left). `stakes.week_values(board)` then takes 0.15 ms a board. Added simulation: none.
- **How close is cheap to exact:** rank order of the weeks 0.54 (median, against n); its playoff weight reads 2.56
  times the exact one (25th–75th 2.15–3.11) because every week's slope uses this week's card spread. With later
  weeks on √(card spread² + 2 × `TAU`²) (k2) it reads 1.18 times (0.99–1.43), rank 0.70; same pick as n on 374 of
  432 team-decisions. No new constant: `TAU` is league odds' own.
- **One trap:** `waivers.my_playoff_prob` runs its own `league_block` at 2,000 draws with no views. The table
  must read the shared all-views block.
- The replay itself: 5 min 54 s for 45 cases on 4 processes; the cheap check 4 min 40 s.

## 4. Build spec (for the Opus build; everything OFF by default)
**New module `scripts/team_weight.py`** (standard library):
- `MODE = "today"`; also `"flat"` and `"team"`. Only the owner's word changes it. `"today"` returns exactly
  today's numbers.
- `table(board, mode=None) -> {week: weight}` for weeks d to the last week (from settings):
  - `"today"`: `bid_value.week_weights` as now.
  - `"flat"`: regular-season decision: every week 1.0 (`playoff_weight.FLAT_DERIVED`); playoff weeks: the bracket
    shares as now.
  - `"team"`: `stakes.week_values(board)[w]["utility"]`, floored at 0, ÷ this week's; this week 0 → ÷ the first
    week above 0; nothing above 0 → all 0 (keeper value only, as an eliminated team today). Dead weeks
    (`stakes.dead_weeks`) are 0 by construction; assert it.
- `stakes.week_values` gains `later_sd`: weeks after `board["week"]` use `sqrt(sd² + 2 × league_sim.TAU²)` for the
  head-to-head slope and `sqrt(sd_me² + TAU²) × MEDIAN_SD_FACTOR` for the median slope, read only in `"team"` mode
  (the stakes lines keep today's numbers until the owner rules on the 2.6× finding above).
- `league_sim._extras`: no change. `waivers.my_playoff_prob` returns the table's source (the shared block's view
  for this roster) so every board reads one simulation.

**Readers (each takes the table instead of its constant; `"today"` must be byte-identical on a recorded replay):**
| Reader | Today | With the table |
|---|---|---|
| `bid_value.week_weights(current, playoff_prob)` | 1 or 1.5 × chance; bracket shares in playoff weeks | returns `team_weight.table(...)` when given one (new `table=` argument); rows, `value_block`, `dollars_per_week` follow |
| `waivers.DropCost(weights=...)` | `week_weights(wk, p_po)` | the same table (already passed in; the library default stays) |
| `waivers.playoff_goal_weeks`, `goal_avg` | on when `p_po` is a dict | on whenever a table is in force (`"team"`), so K/DEF switches, rests of season and every row read `goal_avg` all season; `"flat"` keeps today's regular-week path |
| `model.Ctx.ros` | flat `PLAYOFF_WEIGHT` | `ros(weekly, weights=None)`: the board team's table when given; `players[].ros.value` for my roster and free agents |
| `trades.week_weight(w)` | flat 1.5 | `week_weight(w, roster_id=None)`: each side of a trade weighs its own weeks with its own team's table (`data/boards` are built on the shared Ctx, so all 12 tables exist); `trades.py` line 188, 825, 869 |
| `block_value` | this week's weight | unchanged (this week is 1) |

**Tests (offline, numpy hidden, in `OFFLINE_TESTS`):**
- `"today"`: all readers equal today's on a fixture board; flipping `MODE` fails the test.
- `"flat"`: Weeks 15–17 are 1.0 for a team at 5% and at 95%; playoff weeks keep the bracket shares.
- `"team"` on synthetic boards: a team on a Week 15 bye has Week 15 at 0 and Week 16 at 1; a toilet-bowl team
  that plays has this week 1 and later weeks below 1; a team out of both paths is all 0; a decided week is 0;
  this week is always 1 when it counts; weights never negative; the order holds for title and toilet teams.
- `later_sd`: a later week's slope is below this week's at the same win chance.
- One simulation: `my_playoff_prob` and the board's `league_odds` come from the same block.
- Mutation: removing the floor at 0, or normalising by the mean, fails a test.

**Ledger (the logging that makes the per-team weight gradable, protocol §6):** the wide ledger's `league` rows
record `week_table` (the "team" table) and `plan_alt` (the top add and drop under "today", "flat" and "team"),
never published. `grade_ledger.py` then scores each mode's pick on realised lineup points and goals after 4
graded weeks.

**Page words:** none in `"today"` or `"flat"`. In `"team"`, one line on the opened Best adds row, only when the
playoff weight is 1.5+ or under 0.5:
- "You're 94% in: Weeks 16–17 count most."
- "Out of the race: Weeks 15–17 decide last place."
- "Week 14 decides your season: later weeks count little."
Each is under 140 characters, one sentence, no model number shown.

**Don't touch:** keeper value, the bid rules, `stakes.weigh`'s options, the blend.

## Limits
- One league, four seasons, one simulator. J2 and J3 use the simulator the weight comes from; J1 does not and
  cannot tell any two forms apart (SE 0.4 to 0.5).
- The replay's planner is a stand-in: flat projections, no delivery rates, no drop floors, no keeper value, no
  FAAB cost, one move a decision. The real planner may rank differently; hence the ledger logging.
- Seeding by wins then points for, as `league_sim` does; 2025's commissioner edit is not replayed. 2026 has no
  playoff-week decisions and its J1 is playoffs only.
- n, k2 and the bid table are diagnostics; k2 was added after the scores and 8 of its picks were not scored
  (counted as no change).
