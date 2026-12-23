# Redo R6: the sweep of constants no redo job re-derived (23 Dec 2026)

Owner, 23 Dec 2026: "Our thumb sucking value can't be what we use. It must be derived from data. I think the test
groups are too massive." Protocol: `reports/derivation_protocol.md`. Registered before any score:
`reports/registry/redo_r6.jsonl` (`scripts/dev/r6/reg_r6.py`). Scripts: `scripts/dev/r6/world.py` (league replays,
numpy) and `facts.py` (standard library).

## Result

Six constants derived. Four move, two come out at today's value. Every derived value is wired **off** behind one
switch, `scripts/derived_r6.py` (`ON`, an empty set), with `tests/test_derived_r6.py` in `OFFLINE_TESTS`.

| Constant | Today | Derived | 95% interval | Walk-forward picks | Cells | Sound path (pooled / 2026 / targeted z) | Verdict |
|---|---|---|---|---|---|---|---|
| `waivers.REPL_RANK`, RB, WR, TE | 4 | **1** | 1 to 1 | 1, 1, 1 | TE 2 (1 to 5), Weeks 13–17 2 (1 to 2): neither over 2 SE (z 0.7, 1.8). One value | +5.9 / +5.0 / +5.8 | Passes. Wired off (`REPL_RANK`) |
| `waivers.REPL_RANK`, K and DEF | 4 | **1** | 1 to 1 | 1, 1, 1 | DEF 1 (1 to 1); K 1 (1 to 8), flat. Both cells thin (145, 153) | +1.9 / −0.2 / +3.3 | Passes, but registered after the first scores. Wired off under its own name (`REPL_RANK_KDEF`) |
| `block_value.FULL_GAIN` | 2.0 | **112** | 80 to 160 | 80, 112, 112 | This week's opponent 64 (24 to never), z −0.9: one value | +14.2 / +8.1 / +41.8 | Passes. Wired off (`FULL_GAIN`). It all but ends block rows: owner's call |
| `model.SLOT_SWITCH_MIN` | 0.5 | **0** | 0 to 0.25 | 0, 0, 0, 0, 0 | RB, WR, TE 0. Weeks 7–12 0.25 (z 2.1): see §3 | +2.2 / +1.4 / +3.4 | Passes on a stand-in. Wired off (`SLOT_SWITCH_MIN`) |
| `good_stash.INHERIT` | 0.7 | **RB 0.99, WR 0.64, TE 0.33** | picks by season: RB 0.90–0.99, WR 0.64–0.74, TE 0.31–0.53 | 2026: 0.99, 0.64, 0.33 | Every cell thin (82, 99, 19 events) | −0.1 / +1.0 / −0.3 | Passes, level. Wired off (`INHERIT`). Display only |
| `gameclock.GAME_LENGTH` | 4 h | **4 h** | 3.75 to 4.75 | 2024 picks 4.0 | Overtime games all over by 3.82 h | – | Derived value is today's |
| `stakes` no-history claim risk | 0.25 | **0.26** | 0.24 to 0.28 | – | By teams he helps 14% to 36%; by rank flat | – | Same as today's at the rule's precision |

Not derived here, with the reason and the next step, in §8 (ranked) and §9 (logging).

## 1. `REPL_RANK`: the best free agent, not the fourth

**What it decides.** Every drop cost is floored at "the free agent still there": the 4th-best free agent's number
at the position (`waivers.weekly_floors`, `repl_levels`, the K/DEF `repl_pos`). A low floor overstates what a drop
costs.

**Replay.** This league 2023–26 (2026 to Week 15), Stage 6's frames (served number and points scored, rolling
origin). For each week w, position and horizon h of 1 to 3 weeks: floor_k is the k-th best number among week w's
free agents whose team plays in week w + h. Target: the points scored in week w + h by the free agent with the best
number that week among players on no roster in that week's matchups (free through every run of the week, so
obtainable without a contest). 477 cells from 57 season-weeks.

| | Rank 1 | 2 | 3 | 4 (today) | 5 | 6 | 8 | 12 |
|---|---|---|---|---|---|---|---|---|
| Mean floor | 9.09 | 8.32 | 7.79 | 7.41 | 7.03 | 6.71 | 6.19 | 5.24 |
| Bias against points scored (10.42) | −1.33 | −2.11 | −2.63 | −3.02 | −3.39 | −3.71 | −4.24 | −5.18 |
| Bias against his own number (9.16) | −0.07 | −0.85 | −1.37 | −1.76 | −2.13 | −2.45 | −2.98 | −3.92 |
| Squared error against rank 4, z | +5.8 | +6.8 | +5.1 | 0 | −6.4 | −7.7 | −9.7 | −11.3 |

- **Three readings agree: 1.** Pooled optimum 1 (1,000 bootstrap draws over season-weeks: 1 in every draw). The
  walk-forward pick is 1 for 2024, 2025 and 2026 (z +5.9 against rank 4). The curve is not flat: the plateau is
  rank 1 alone.
- **Why.** The pool refills. The best free agent a week later projects 9.16, the same as this week's best (9.09);
  the 4th-best this week is 1.76 points under him. The claimed ones are replaced by new roles.
- **Rank 1 is the edge of the grid, and a real bound:** on the like-for-like basis its bias is −0.07, so no
  "better than the best" form is needed.
- **Other readings.** Before the week's runs (contested, an upper bound): 1 (z +6.8). On absolute error: 1 pooled
  (z +3.3), but TE reads 9 (4 to 10, z 4.0 against the rest), because the median TE free agent scores well under
  his number. The floor feeds sums of means (`ros.weekly`), so squared error is the basis used.
- **Cells (squared error, still free).** RB 1 (1 to 1), WR 1 (1 to 1), TE 2 (1 to 5; z 0.7 against the rest).
  Horizon 1, 2, 3 weeks: 1 each. Weeks 1–6: 1; 7–12: 1; 13–17: 2 (1 to 2; z 1.8). None is over 2 SE from the
  pooled value: one value. Cell sizes are 84 to 213 position-weeks from 4 league seasons (48 team-seasons).
- **Sound path:** pooled z +5.9, 2026 z +5.0 (99 cells), targeted (floor moves 0.5+, 459 cells) z +5.8.

**K and DEF** (Stage 5's model rows; registered after the first RB/WR/TE scores, so reported and wired under its
own name): 298 cells. Optimum 1, every bootstrap draw; picks 1, 1, 1; z +1.9, 2026 z −0.2, targeted z +3.3;
like for like z +4.0 (2026 +1.5). DEF is clear (today's bias −3.2 points). K is flat (today's bias −0.5; interval
1 to 8) and reads 7 on the before-runs target: K is not resolved and borrows the pooled 1, where it moves little.

**What switching on would do.** The floor rises about 1.7 points a week at RB/WR/TE, so drop costs fall and more
adds clear their drop. **Not replayed:** the season of drops and adds with the new floor (the add-bar replay left
the floor out). That is the check to run before the switch-on, with `scripts/dev/addbar/score.py` as the base.
**QB** has no walk-forward frame: it keeps rank 4 either way.

## 2. `FULL_GAIN`: a dropped player is rarely added by a given team

**What it decides.** A drop's block cost: P(this week's opponent adds him) = min(1, gain / 2), so a player who'd
start for them by 2 points is "added for sure" (a judgment).

**Replay.** Every skill player on a roster in week w − 1's matchups and not on it in week w's (not traded): 389
dropped player-weeks, one row per other team, 4,279 rows. Gain = that team's best lineup with him less without
(week w − 1's roster, week-w numbers). Added = he is on that team in week w's matchups.

| His gain to the team | Rows | Added | Opponent rows | Added |
|---|---|---|---|---|
| none | 3,377 | 1.0% | 314 | 2.2% |
| 0 to 0.5 | 149 | 4.0% | 13 | 0 |
| 0.5 to 1 | 148 | 3.4% | 14 | 0 |
| 1 to 2 | 201 | 3.0% | 21 | 9.5% |
| 2 to 3 | 84 | 6.0% | 4 | 0 |
| 3 to 5 | 88 | 8.0% | 5 | 0 |
| 5 to 8 | 125 | 3.2% | 10 | 0 |
| 8+ | 107 | 8.4% | 7 | 29% |

- A team that would gain 2+ points added him 3% to 8% of the time, not 100%. Eleven teams can add him and one does.
- **Readings.** Brier optimum 112 (interval 80 to 160; plateau 80 to 128, centre 104); walk-forward picks 80, 112,
  112. Brier 0.1287 at today's 2.0, 0.0169 at 112. Log loss agrees (64 to 96).
- **The quantity the rule prices** (expected handed points, sum of P × gain, over the points really handed):
  16.3 at today's value, 0.96 at 112. In the opponent cell, 9.6 against 1.01.
- **Cells.** This week's opponent (388 rows, 11 added): 64, interval 24 to never, z −0.9 against pooled: one value.
  Opponent with gain 0.5+: 61 rows, 4 added: thin. RB 96, WR 128, TE 96; week bands 96, 96, 128: none apart.
- **Sound path:** pooled z +14.2, 2026 z +8.1, gain 0.5+ rows z +41.8.
- **The form is weak either way:** "never" (P = 0) scores 0.0173 against 0.0169. Gain carries little information.

**What switching on would do.** A pure block row needs 0.5 points after the drop's cost. At 112 that takes a gain
of about 7.5 points to the opponent in a playoff week and 10.6 in a regular week, so block rows nearly end. That
reverses the owner's rule of 17 Dec ("if he picks him up on waivers today, I gave him that player"), so it is the
owner's call. **Not covered:** QBs (no walk-forward QB frame; the owner's case was a QB) and whether the opponent
*started* him (12 of 1,198 drops, the build report's count).

## 3. `SLOT_SWITCH_MIN`: no bar on points

**What it decides.** A lineup reshaped around a possible auto-sub is kept only at 0.5+ gain in slot worth.
Stage 7 measured 0.24 points lost per skipped reshape and left it as a tidiness choice.

**Replay, a stand-in:** the projected gap between two players, not slot worth with a sub. Value of a bar = the
realised edge of every pair at or over it.

- **League bench calls** (each bench player against the weakest starter he could replace; 1,064 pairs, 48
  team-seasons): optimum 0.75, interval 0 to 0.875, plateau 0 to 0.75; picks 0.875, 0.75, 0.75 (z +0.7; 2026
  z −0.2). 340 pairs sit under 0.75: too few to separate any bar there. Bar 0 against 0.5: +2.5 ± 3.8 points a
  team-season.
- **Every same-position pair of neighbours, 2021–26** (73,458 pairs, both projected 5+, within 6 ranks):

| Projected gap | Pairs | Realised edge | Higher number right |
|---|---|---|---|
| 0 to 0.125 | 7,729 | +0.14 ± 0.12 | 50.2% |
| 0.125 to 0.25 | 7,544 | +0.02 ± 0.12 | 49.9% |
| 0.25 to 0.375 | 7,500 | +0.28 ± 0.12 | 51.0% |
| 0.375 to 0.5 | 7,045 | +0.38 ± 0.12 | 51.1% |
| 0.5 to 0.75 | 12,490 | +0.75 ± 0.09 | 52.4% |
| 0.75 to 1 | 9,660 | +0.85 ± 0.11 | 52.9% |
| 1 to 1.5 | 11,491 | +1.33 ± 0.10 | 54.6% |
| 2 to 3 | 4,495 | +2.42 ± 0.18 | 59.1% |

- **Readings:** optimum 0 (interval 0 to 0.25), walk-forward pick 0 in all five seasons, plateau 0 to 0.25
  (centre 0.125). The curve is not flat at today's value: 0.5 loses z 3.5 to 0. The derived value is the nested
  pick, 0. It is the grid's edge and a real bound (a negative bar would start the lower number).
- **Cells:** RB, WR, TE 0; starter projected 10+ 0 (0 to 0.5); Weeks 1–6 and 13–17 0. **Weeks 7–12 read 0.25, z 2.1
  against pooled**, just over the 2 SE bar. Eight cells were tested and one at 2.1 is what chance gives, and a
  lineup bar that changes in mid-season has no mechanism, so one value is wired; the protocol's letter would give
  that band its own 0.25. Flagged for the chief of staff.
- **Sound path:** pooled z +2.2, 2026 z +1.4, changed pairs (gap under 0.5) z +3.4.

Wired as "any real gain" (1e-6), so a level reshape never churns the lineup. The tidiness side (fewer lineup
changes for under half a point) is still the owner's choice; the points say take the edge.

## 4. `INHERIT`: by position

`reports/research_stash_if_sits.json` already held the fit (the "ratio" variant: the ratio that minimises absolute
error of ratio × the lead's healthy number, fitted on earlier seasons, 321 events 2021–26).

| | Picks 2022 to 2026 | Fit through 2026 | Against 0.7: pooled z / 2026 z / targeted z | Events |
|---|---|---|---|---|
| RB | 0.94, 0.94, 0.90, 0.94, 0.99 | 1.09 | +0.4 / +0.5 / 0.0 | 82 |
| WR | 0.64, 0.74, 0.74, 0.68, 0.64 | 0.63 | −0.3 / +1.4 / −0.5 | 99 |
| TE | –, 0.31, 0.36, 0.53, 0.33 | 0.36 | −0.9 / 0.0 / −0.5 | 19 |
| All | | | −0.1 / +1.0 / −0.3 | 200 |

The three positions' picks never overlap, so each keeps its own value: RB 0.99, WR 0.64, TE 0.33 (the picks made
for 2026). Every cell is under the 300-row minimum and TE has 19 events: thin, stated. Level on error, sound path.
It is the fallback only (the forced-Out run serves most leads) and display only.

## 5. `GAME_LENGTH`: 4 hours is the derived value

570 games, 2024–25 play-by-play (last play's time less kickoff). Median 3.08 h.

| Over by | 3.25 h | 3.5 h | 3.75 h | 4 h | 4.25 h | 4.75 h |
|---|---|---|---|---|---|---|
| Share of games | 78.6% | 95.4% | 98.9% | 99.65% | 99.8% | 100% |

The smallest quarter hour by which 99.5% have ended is 4.0 (interval 3.75 to 4.75); 2024 alone picks 4.0 and
99.65% of 2025's games were over by it. All 32 overtime games ended by 3.82 h. Two games ran past 4 h (the longest
4.64 h, both regulation). No change.

## 6. Claim risk with no league history: 0.26

`stakes.decide` uses 0.25 when the league has no history (0.6 when trending adds pass `HOT_ADDS`). The league's
record (`research_rival_demand.md`, candidates at each week's biggest run): 605 of 2,341 claimed, **25.8%**
(0.24 to 0.28). By teams he helps: 36%, 24%, 17%, 14%, 23%; by rank among free agents: flat. The list adds every
claimed player outside the top 5, so this is an upper bound. Today's 0.25 is the derived value at the rule's
precision. The 0.6 branch can't be replayed: trending adds are logged only since the ledger (§9).

## 7. Inventory additions

Named in the brief and already in the inventory: `FULL_GAIN` (row 32), `KEY_SHARE` (25), `INHERIT`,
`USAGE_RATIO`, `USAGE_MARGIN` (19), `FA_COVER_SHARE` and `RANK_FRESH_DAYS` (MEASURED), `VAC_MIN_SHARE`, the
return-yards 20% and `TONE_PCT` (31), the heir 40% (29), `HI_LINE_MIN_ROWS` (6), the delivery settings (20).

A scan of every module-level number in the live-path scripts found 296 names the inventory does not hold. Most are
seasons, cache ages, build caps and list lengths. The ones that drive a number or a decision are added to
`reports/constants_inventory.md` ("Stage 1b additions"):

| Constants | Where | Controls | Class |
|---|---|---|---|
| `K_ATT` 300, `K_GAMES` 6, `K_DEF` 400, `DEF_EXP` 0.5, `TD_IMPLIED_EXP` 1.0, `PRIOR_DB` 60, `SEASON_WEIGHT` (1, 0.5, 0.25), `CAL_SEASONS` 3, `QB_GAMES` 16 | `qb_proj.py` | A QB's projected stat line (pass yards, TDs), shown on defence rows | CHOSEN |
| `K_RUN_GAMES` 4, `K_SCR_DB` 150, `K_YPC` 20, `K_GL_SHARE` 6, `K_TEAM_GL` 6, `K_40` 60 | `qb_rush.py` | A QB's projected rushing | CHOSEN |
| `SEASON_DECAY` 0.3, `OPP_SHRINK` 400, `PPT_EFFECT` 0.63, `TEAM_TGT_SLOPE` 14, `MIN_DB` 5 | `qb_quality.py` | The expected starter's quality (`qb_good`, a Blend input) | CHOSEN (`COMBO` tables are fitted) |
| `K_CELL` 10, `K_STATUS` 20, `BLOWOUT` 10 | `qb_avail.py` | Who starts at QB and his chance | CHOSEN |
| `MIN_DROPBACKS` 10, `PREV_SEASON_WEIGHT` 0.5, `RECENT_TEAM_GAMES` 4, `FORM_GAMES` 3, `FORM_BASE` 10, `FORM_SHRINK_DB` 100, `FORM_SHRINK_GAMES` 3 | `qb_context.py` | QB volume and catch rate behind every receiver (Stage 12 names `FORM_*` only as a group) | CHOSEN |
| `HFA` 2.0, `SIGMA` 13, `LAMBDA` 1.5, `PRIOR_KEEP` 0.7, `MARGIN_CAP` 21, `TAU_EARLY` 4 | `team_state.py` | Eliminated-team state (the DEF input from Week 13) | CHOSEN |
| `TEAM_SEASON_W` (1, 0.5), `QB_SEASON_W` (1, 0.5, 0.25), `OL_WINDOW` 4, `OL_MIN_PCT` 0.5, `OL_MIN_GAMES` 2, `PA_BANDWIDTH` 2.5; `def_absences.SEASON_WEIGHT`, `MIN_BACK_GAMES` 2 | `def_components.py`, `def_absences.py`, `def_rates.py` | DEF numbers | CHOSEN |
| `USAGE_HL` RB 6 / TE 6, `LEVEL_PPO_PRIOR`, `LEVEL_TOP`, `BRK_K` 60, `PE_PAST_W` 0.7 (off) | `own_model.py` | Base inputs | CHOSEN (R4 covered the priors in Stage 11's row, not these) |
| `STARTER_TOP` 24, `MATE_OUT_MIN_ROWS` 100, `MATE_OUT_CLIP` 0.3, `LEVEL_SHIFT_MIN_SLOPE` −0.5, `RAIN_MM` 0.1, `RAIN_CLIP` 0.30, `RAIN_X_PENALTY` 0.01 | `blend_model.py` | Blend serve-time guards and the rain flag | CHOSEN (guards) |
| `STASH_GAIN_1` 3.0, `STASH_GAIN_2` 6.0 | `waivers.py` | Which next-week and two-week stashes show | CHOSEN |
| `LIST_BAR` 1.0 | `waivers.py` | The listing bar | OWNER (23 Dec 2026, "List 1.0+, claim from 0.5") |
| `FAAB_POINT` 0.39 | `waivers.py` | Points a FAAB dollar | MEASURED (Stage 10) |
| `CONTENDER_P` 0.25, `RELEVANT_PPG`, `DYN_CAP`, `DYN_MAX_AGE` 45 | `keepers.py` | Stash "contender"; the prospect model's rank cap and staleness | CHOSEN (`CONTENDER_P` is Stage 8's "contender 25%") |
| `SELL_ODDS` 0.10, `SELL_KEEP_MAX` 0.5, `MIN_CAL_TRADES` 10; `PLAYOFF_NOTE` 3.0, `KEEPER_NOTE` 3.0 | `trades.py`, `trade_tools.py` | When a team is a seller; trade notes | CHOSEN |
| `HURT_SHARE` 0.5, `HURT_MIN_EXP` 0.3, `NEAR_MISS` 3.0, `DRIVE_IMPACT` 6.0; `wrap.SE_GATE` 2.0, `MIN_GAIN_PCT` 0.5 | `wrap_live.py`, `wrap.py` | What the Wrap calls a miss and why | CHOSEN (display); the wrap gates mirror the adoption bars |
| `LOWER_BY` 1.0 | `fa_check.py` | "We have him lower" in the free-agent check | CHOSEN (display) |
| `PRACTICE_LINE_LAG` 16 h, `REPORT_WINDOW_ET` (15, 21), `returns.FINAL_REPORT_LEAD` 24 h, `returns.HORIZON` 8 | `model.py`, `returns.py` | When a practice line counts; how far a return curve runs | CHOSEN (clock facts, checkable) |
| `REGULAR_LAST4` 2 | `caller_changes.py` | Who is named in a play-caller line | CHOSEN (display) |

## 8. What is still not re-derived, ranked

Rank = how much it moves page advice, bids, lineups or odds × how replayable it is. "Frame" means a walk-forward
row set has to be built first.

| Rank | Constants | Moves | Replayable | Next step |
|---|---|---|---|---|
| 1 | `REPL_RANK` (done here) | Every drop cost | Yes | Season replay of drops with the floor, then the owner |
| 2 | `IN_DOUBT_P` 0.95, `SUB_SOUND_P` 0.5, `SLIGHT_MISS` 0.10, `P_BACK_AVAILABLE` 0.5 (row 24) | Asterisk, auto-sub cards, who is a sound sub, every week | Yes, needs a frame (walk-forward chance of playing against played, with league lineups) | One job, M |
| 3 | `NEXT_WEIGHT` 0.5 (a 3-point grid) | Every later-week number | Yes, needs next-week and neutral-game rows on disk (R1 found none) | One job, M |
| 4 | `KEY_SHARE` 20% / 40%, `MATE_SHARE`, `SHARE_STEP`, `SNAP_STEP` (row 25) | Teammate-doubt mix, triggers, gambles, stashes | Yes, needs raw shares in the frame; changes Blend trigger rows | One job, M |
| 5 | `SLOT_SWITCH_MIN` (done here, stand-in) | Lineup reshapes | Partly | Log real reshapes (§9) |
| 6 | Stash bars `STASH_MIN_ADD` 0.5, `STASH_SUGGEST_ADD` 3.0, `CONTENDER_P` 0.25, `STASH_GAIN_1/2`, `STASH_MIN_PLAYOFF` 0.3 | Which stashes show and the one stash suggestion | Partly: 3 keeper seasons | One job, S |
| 7 | QB priors (row 12) and the `qb_proj`, `qb_rush`, `qb_quality`, `qb_avail`, `qb_context` shrink values (§7) | QB numbers and every receiver's volume | Yes; Base fit code, an R4-style job | L |
| 8 | K and DEF priors (row 15), `def_components`, `team_state` (§7) | K/DEF numbers, streams | Yes; R4-style | M |
| 9 | `CALIB_EDGES`, `CALIB_MIN`, `LAD_EPS`, `RIDGE` (row 14); `SEASON_SHARE` (row 16) | QB/K/DEF median shift; side fits | Yes; R4-style | M |
| 10 | `FULL_GAIN` (done here) | Block rows | Yes for skill players | QB frame or logging (§9) |
| 11 | `delivery.PRIOR` 3000, `STARTER_SNAP`, `RETURN_GAMES` 3 (row 20) | Later-week discount by state | Yes: rerun `research_delivery.py` on a prior grid | S |
| 12 | `FA_COVER_SHARE` 0.32 | Win odds when a starter sits with no bench cover | Thin: 16 of 50 (0.21 to 0.46) | Logging (§9) |
| 13 | `go_for_it.MIN_LEFT` 3, `HEIR_SHARE` 0.40, `WORKLOAD_SNAP` (row 29) | Who is flagged Go for it | Yes: the breakout rows | S |
| 14 | `good_stash.USAGE_RATIO` 2, `USAGE_MARGIN` 6 | Who the backup is | Thin: needs dated depth charts when a lead sat | Logging (§9) |
| 15 | Triggered-recency gates `TRIG_JUMP`, `TRIG_RATIO`, `TRIG_MIN_*` (row 17) | Who is triggered | Moot: R1 derived the weight at about 0 pooled | Revisit only if the weight is kept |
| 16 | Blend in-fit choices (row 26), `HI_LINE_MIN_ROWS`, `LEVEL_SHIFT_BAND_MIN` | Blend inputs | Each needs a refit and a `blend-train` rebuild (owner approves) | Batch with a rebuild |
| 17 | Blend guards (row 27, and §7's) | When a position falls back | Partly: replays of builds | Log trips (§9) |
| 18 | Rule 3 noise (row 28), QB later weeks and the neutral game (row 22), range and sim settings (row 21) | Small | Yes | S each |
| 19 | `PIVOT_SHARE_CAP` 0.4, `CONTEST_FALLBACK` 0.25, `RISING` 1.15, `STREAM_CHAIN`, `NEIGHBOURS` | Bid cap, second choice, "future" sign | Bars with no measurable cost side | Owner's call |
| 20 | `stakes` `HOT_ADDS`, 0.6, `MIN_HELP` 0.005, the 3-point swing (row 18) | Claim now or wait | Partly | Logging (§9) |
| 21 | Trade fairness (row 30), seller bars (§7) | Which offers show | Hardly: a few dozen trades | Logging (§9) |
| 22 | Display gates (row 31, `wrap_live`, `fa_check`) | What is shown, never a number | Taste | Owner's call |

## 9. Logging that would make the rest derivable

| For | Log (wide ledger unless said) | Makes derivable |
|---|---|---|
| Block moves | Each board's drops: player (QBs too), each other team's gain on our numbers, this week's opponent, and after the week who added him and whether he started | `FULL_GAIN` at QB and in the opponent cell (61 rows today); `H2H_SHARE_MEDIAN` |
| Lineup reshapes | Each `_plan_week` switch considered: gain in slot worth, kept or skipped; realised points both ways | `SLOT_SWITCH_MIN` on the real quantity |
| Free-agent cover | Each starter who sits with no bench cover: was a free agent added before his game and started | `FA_COVER_SHARE` beyond 50 cases |
| Claim risk | For each free agent a board shows: trending adds at each build and whether a rival claimed him at the next run | `HOT_ADDS`, the 0.6 branch |
| The floor | Each build's floor by position and the best free agent still free a week on | `REPL_RANK` at QB, and a live check of the derived rank |
| Good stashes | The backup named for each lead and, when the lead sits, who led the usage | `USAGE_RATIO`, `USAGE_MARGIN`; more `INHERIT` events at TE |
| Guards | Each guard's value every build, tripped or not | The guard bars (false trips, missed drifts) |
| Trades | Every offer shown as fair and every league trade with our value on both sides | Trade fairness bars |

Storage (review fix, 23 Dec 2026): block gains (1 decimal) and trending adds (1 significant figure) are kept per
player, a copy only when his value changes (`ledger.DERIVE_KEYED`); a week of 40 builds with values moving every
build stays under one build's derive tables (`tests/test_ledger_wide.py`). Whole copies of 2-decimal gains and raw
counts came to about 80 kB a week.

## 10. What was not done
- No season replay of drops under the new floor (the decision-level check for `REPL_RANK`).
- No QB cell anywhere: there is no walk-forward QB frame.
- `SLOT_SWITCH_MIN` is on projected gaps, not slot worth with a sub.
- The K/DEF floor, the like-for-like and absolute-error floor readings, the refined `FULL_GAIN` grid and the
  73,458-pair slot table were added after the first scores (registered as such).
- No live build was run; no board was compared with the switch on.
