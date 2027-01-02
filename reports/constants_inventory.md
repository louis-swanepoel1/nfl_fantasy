# Constants inventory: how every number was derived (Stage 1)

22 Dec 2026. Owner's rule (22 Dec): "Every metric and dimension we use needs to show how it was derived. If any was
just chosen from the start and continued with, a fable job should be executed to determine the most optimal values.
Do that now. Do it in stages so it's not everything in one go and a lot for me to give feedback on. One at a time."

This stage is the inventory only. **No value was tuned or changed.** Line numbers are `main` at 5b628b0.

## How it was made, and what it can't claim
- Scanned every module-level number in the live-path files (model layers, odds and ranges, waivers and bids,
  keepers and trades, status and returns, display gates), plus the numbers written inside `bid_value.suggest_bid`
  and `stakes.decide`. Formatting, cache ages, network limits, search caps on build time and test fixtures are left out.
- A derivation is what the code comment, `CLAUDE.md` or a report in `reports/` records. Classes:
  - **FITTED**: learned from data by code on each build, training run or params refresh.
  - **MEASURED**: set from a dated result (a grid, a count, a tested alternative); the report is cited.
  - **OWNER**: the owner's stated rule or a league rule.
  - **CHOSEN**: no measurement found. "judgment" marks the ones the code or docs already call a judgment.
- **Limits.** A row is one constant or one tightly linked group, so the counts are rows, not single numbers (about
  330 numbers in all). CHOSEN means "no derivation found by reading the comments and searching `reports/` for the
  name and value"; I did not read every report in full, so each stage's first step is to confirm no earlier test
  exists. Numbers written inline inside functions other than the two named above were not swept (a Stage 1b, S,
  if wanted). `STARTER_W` is not in the code on `main` (the 2× and 1.5× runs were research variants); it is listed
  as a candidate at its implicit value 1.0.

## Summary

| Class | Rows | What it means for the owner's rule |
|---|---|---|
| FITTED | 20 | Derived already; nothing to do. |
| MEASURED | 24 | Derived; 5 rest on a thin test (one season or a 3-point grid) and are marked "thin". |
| OWNER | 12 | The owner's or the league's; never tuned without the owner. |
| CHOSEN | 32 | The queue: one stage each, in the order below. |

Score = impact (high 3, medium 2, low 1) × tunability (data and a clean objective exist 3, partly 2, hardly 1) ÷
size (S 1, M 2, L 3). Ties are ordered by how many page numbers the constant touches.

## CHOSEN, ranked (the proposed stage order)

`STARTER_W` is placed at Stage 2 out of score order because the owner asked for it by name on 22 Dec; by score
alone the line lean (Stage 3) leads.

| Stage | Constant(s) and value | Where | Controls | Impact | Objective | Data to tune it | Size | Score |
|---|---|---|---|---|---|---|---|---|
| 2 | **WR starter weight** `STARTER_W` = 1.0 (off). **Derived, 22 Dec: 1 (no weighting).** Grid 1× to 4×, nested walk-forward: a* = 0 for 2024, 2025 and 2026; top-36 error level between 1× and 3×, 4× costs all WRs (`reports/stage2_wr_starter_weight.md`). Re-read after 2027 | not on `main`; the fit is `train_blend.fit_l2` | How much a starter's row counts in WR's median-regression fit | Medium: moves every WR number a little, starters most; both tried values were level | Points error (MAE), pooled and top 24 | Yes: walk-forward matrices `.cache/blend/mat`, `blend-train` | M (a refit per weight) | 3.0 |
| 3 (done 22 Dec: measured, today's values stand; `reports/stage3_line_lean.md`) | **Line lean** `LEAN_CENTRE` 22, `LEAN_DEAD` 3, `LEAN_SPAN` 9, `LEAN_MAX` 0.5 (and `QB_LEAN_W`, `RET_LEAN_W` = `LEAN_MAX`) | `blend_model.py:792-795, 817, 841` | How far an RB/WR/TE number leans to the Base model as the implied total leaves 22 | High: up to half the number, every row on an extreme line, this week and next. The form passed the sound path; the four values were never searched | MAE | Yes, no refit: both models' walk-forward numbers per row | S | 9.0 |
| 4 | **Season-strength spread** `TAU` 48, `BLEND` 0.5. **Stage 4 done (22 Dec 2026): MEASURED, values stand** (`reports/stage4_league_odds.md`: level for `TAU` 24–60 and `BLEND` 0–0.75; the nested pick loses to today's, z −0.5; 48 is no longer a grid edge) | `league_sim.py:38-39` | Playoff, title and last-place odds, so every stake and bid weight | High. `code_review_2026_11_30.md` SWL-3: 48 sat at its grid's edge and did not hold on 2025 | Calibration (Brier, log loss) of weekly and season odds | Partly: this league 2023–26 (`league_backtest.py`), 4 seasons; the wide ledger since 13 Dec | S | 6.0 |
| 5 (done 22 Dec: `reports/stage5_kdef_bars.md`) | **K/DEF bars** `STREAM_GAIN` 1.5 (**MEASURED, stands**: level for a bar from 1.0 to 2.0), `PIVOT_GAIN` 0.75 (**not derivable yet**: the live rest-of-season number can't be replayed; stays CHOSEN), `PIVOT_SHARE_CAP` 0.4 (**judgment**: 30 of 611 K/DEF claims bid 40%+, 24 from $36 or less) | `waivers.py:30-31, 1859` | When a kicker or defence stream or switch is suggested, and its bid cap | Medium to high: a weekly move on two lineup spots | Realised points gained per move; pick-right | Yes: K/DEF model rows 2021–26, rolling origin | S | 6.0 |
| 6 (done 22 Dec: `reports/stage6_blend_cuts.md`) | **Blend cut points** `HI_LINE_IMPLIED` 25 (**MEASURED, stands**: level 22–28), `LEVEL_SHIFT_EDGES` (0, 4, 7, 10, 13) (**MEASURED, stand**: 3 to 8 equal-count bands within 1 SE), `QB_LEAN_DELTA` 0.08 (**MEASURED, stands**: 0.10+ worse, z −2.5), `RET_LEAN_FULL` 40 yards (**retired, not tuned**: no export serves the return lean), `HI_LINE_CLIP` 0.3 (never bound: largest |g| 0.25), `LEVEL_SHIFT_BAND_MIN` 200 and `HI_LINE_MIN_ROWS` 100 (guards, not searched: stay CHOSEN). `QB_LEAN_W` is now its own 0.5 | `blend_model.py:739-741, 818, 840, 1037-1039` | Where the high-line lift, the level shift and the QB lean start | Medium: 5–8% on RB/TE at 25+, the shift on every WR | MAE on the rows each touches | Yes, no refit (post-hoc on walk-forward numbers) | S | 6.0 |
| 7 (done 22 Dec: `reports/stage7_decision_bars.md`) | **Projected-gap bars** `MIN_GAIN` 0.5 (**MEASURED, stands**: level 0 to 1.0; re-read over whole seasons 23 Dec, `reports/research_add_bar.md`: level 0.25 to 1.0, 1.0 is −3.2 ± 3.3 points a team-season and halves the rows shown, 1.5 loses z −2.2; the owner's 1.0 wired off: `waivers.MIN_GAIN_TUNED`), `FA_EDGE` 0.5 (**not derivable**: stays CHOSEN), `SLOT_SWITCH_MIN` 0.5 (**measured: costs about 0.24 points per skipped reshape**; a tidiness choice, owner's call), `KDEF_KEEP` 0.5 (**measured on a stand-in, stands**: level 0 to 0.5, 0.75+ loses), `SWAP_MAX_COST` 1.0 (**not replayable; from measured parts about 2.0**, wired off: `model.SWAP_COST_TUNED`), close call `CLOSE` 0.9 (**MEASURED, stands**: 54.9% pick-right at 0.9+), `with_without.MIN_GAP` 0.5, `stakes.LATER_MIN` 0.5 (not in Stage 7's brief: still CHOSEN) | `waivers.py:29, 1858`; `model.py:2412, 2461, 3162`; `suggestions.py:58`; `future.py:42`; `with_without.py:29`; `stakes.py:380` | The smallest projected edge that counts as a real add, switch or close call | High: decides which adds and lineup calls the page shows | Pick-right and realised gain by projected gap ("a 0.5 edge wins N%") | Yes: every player's walk-forward number 2021–26; wide ledger | M | 4.5 |
| 8 (done 22 Dec: `reports/stage8_possible_keeper.md`) | **Possible-keeper cut and stash bars** `POSSIBLE_P` 0.25 (**MEASURED, stands**: cost-ratio cut 0.23, 68% 0.13–0.35; level 0.10 to 0.50; the stash bars below were not in Stage 8's brief: still CHOSEN), `STASH_MIN_ADD` 0.5, `STASH_SUGGEST_ADD` 3.0, contender 25%, `ROOKIE_COMP_PICK` 100, `UNDRAFTED_PICK` 260, `MARKET_BOUNDS` (0.75, 1.5), `MARKET_MIN_TRADES` 2 | `keepers.py:322-323, 516-520, 741, 1267-1268` | Who is never a drop; which stashes show | Medium: protects or frees a bench spot. Held out, the 50% crossing is 0.20–0.35 by season | Calibration: share at the cut that was worth keeping | Yes: keeper holdout 2022–26 | S | 4.0 |
| 9 (done 22 Dec: `reports/stage9_playoff_weight.md`) | **Playoff weight** `PLAYOFF_WEIGHT` 1.5 (**measured: 0.97 flat, 95% 0.88–1.10; 1.90 in the × playoff chance form, 95% 1.71–2.17; 1.5 is outside both**. Wired off: `playoff_weight.TUNED`; rule 8's number, so the owner decides. Not one number: 1.9 in Week 1 to 0.6 in Week 14; contenders 2.1, bubble 0.84, out 1.6) | `playoff_weight.py` (one home; read by `bid_value.py:42`, `trades.py:63`, `model.py:38`) | How much a Week 15–17 point counts in every rest-of-season rank, drop cost, bid and trade | High. It is rule 8's text; no owner quote and no measurement found, so the owner decides whether it is his | Win odds: title odds gained per point in a playoff week against a regular week | Derived from `league_sim`, not history | M | 3.0 |
| 10 (done 22 Dec: `reports/stage10_bid_ladder.md`) | **Bid ladder** `suggest_bid`: starts now, 75th percentile + 1 (`LADDER_Q` 0.75: **MEASURED, stands**: level 50th to 75th, the 90th loses z −3.7); fills an empty spot, 90th + 1 (`NEED_Q` 0.90: **measured 0.75 does better**, z 5.3, 4 of 4 seasons; wired off: `bid_value.LADDER_TUNED`, the owner decides); no rush, likely × 1.1 + 0.5 (`NO_RUSH`: **MEASURED, stands**: level 1.0 to 1.25); `go_for_it.BID_Q` 0.75 / `CHASE_Q` 0.90 (**not derivable as an optimum**: they win 70% / 85%; how often to win is the owner's rule of 13 Dec); `FUTURE_DISCOUNT` 0.5, `FUTURE_CAP` 0.25 (**not derivable**: 15 kept claims; the cap binds nowhere today); `MIN_START_GAIN` 0.3 (stands on Stage 7's curve); `SOON_P` 0.5 (**MEASURED, stands**); `SOON_GAIN` 1.0, `MIN_CLAIMS` 8 (still CHOSEN; the second is moot at 69 class claims) | `bid_value.py` (`LADDER_Q`, `NEED_Q`, `NO_RUSH`, `ladder()`, `suggest_bid`); `go_for_it.py:58-59` | What a bid is | High: FAAB spent | Bid outcomes: claims won, dollars over the second bid | Partly: this league's claims 2023–26 (1,351 bidder seats, real losing bids); one league, flat Sleeper projections | M | 3.0 |
| 11 (done 22 Dec: `reports/stage11_base_priors.md`) | **Base model priors** `SHRINK_K` 3, `PREV_W` 0.5, `PRIOR_PPG`, `PPC_PRIOR`/`PPT_PRIOR`, `COND_K` 3, `PART_N` 4 (**MEASURED, stand**: every curve level, the largest move 0.07% of the error across grids of 0.5–9, 0.25–1, ×0.5–1.5, 0.75–9 and 2–8; no nested pick passes any path), `COND_CORE_TGT` 0.10 / `COND_CORE_CAR` 0.30 (**MEASURED at ±50%**: ±0.01%), `LEVEL_K` 1 (not a model input: stays CHOSEN, moot), `FORM_HL` (1–4) (not a Base input; the Blend's `p_form_*` half-lives: untested here) | `own_model.py:325-329, 885, 1127-1131` | The shape of the Base model's inputs (the fit sets their weights, not their shape) | Low, measured: none is a QB or DEF input, K reads `PREV_W` only; a new value would be a `FIELDS_VERSION` bump and a Blend rebuild | MAE | Yes: `scripts/dev/stage11/run.py` | M | 3.0 |
| 12 | **QB priors** `QB_K` 8, `QB_K_CR` 120, `QB_DECAY` 0.75, `QB_MAX_STARTS` 50, `QB_PRIOR_STARTS` 8, `QB_MIN_ATT` 10, `QB_START_SHARE` 0.8; `qb_context` `SHRINK_DB` 150, `PRIOR` 0.85, `EPA_PRIOR` −0.08, `FORM_*`, `WINDOW` 6 | `own_model.py:293-302`; `qb_context.py:48-60` | How fast a QB's record moves his team's volume and his receivers | Medium | MAE, QB-change rows | Yes | M | 3.0 |
| 13 (split done 23 Dec: `reports/research_share_split.md`) | **Rule 1 share recipe** `SEASON_SHARE_BLEND` 0.75 with `SHARE_WINDOW` 4 (**MEASURED, stands on points**: recent weight 0–1 × window 3/4/6 all within 0.04% of the Base error at RB, WR, TE, no nested pick passes; **on the next game's share 60/40 does better at WR/TE**, +0.21% / +0.26%, z 2.3 / 2.6, all in games 1–3; wired off: `model.SHARE_SPLIT_TUNED`, a `FIELDS_VERSION` bump and Blend rebuild, the owner decides); still CHOSEN: `SHARE_WEIGHTS` 4-3-2-1, `HEALTHY_FLOOR` 0.20, `HEALTHY_REL` 0.60, `PREV_SEASON_FACTOR` 0.5, `TEAM_WINDOW` 5, `ALLOWED_WINDOW` 5, `ALLOWED_K` 3, ±10% cap | `model.py:26-31, 281`; `matrix.py:278-279` | Expected targets (a Base input) and the matchup nudge | Low, measured (23 Dec). The 75/25 was first picked from six forms in `reports/qb_change.md` | MAE | Yes | M | 3.0 |
| 14 | **Median calibration bins** `CALIB_EDGES` (3, 5, 7, 9, 12, 15, 20), `CALIB_MIN` 30, `LAD_EPS` 0.25, `matrix.RIDGE` 1.0, `SNAP_DEFAULT` 0.6 | `own_model.py:245, 265-267`; `matrix.py:111-113` | Where the median shift changes; QB and DEF numbers most | Medium | MAE | Yes | M | 3.0 |
| 15 | **K and DEF model priors** `K_SEASONS` 3, `K_DECAY` 0.7, `K_SKILL_K` 20, `K_LONG_PRIOR`, `K_TEAM_GAMES` 16, `K_TEAM_PRIOR` 8, `K_BUCKET_D`, `NQ_VET_STARTS` 16; `def_absences` `K_SHRINK`, `CLIP` (0.75, 1.25), `P_OFF_DEFAULT` 0.85, `DEF_GAMES` 8; `kdef.RECENT_WEEKS` 3 | `own_model.py:1360, 1454-1460`; `def_absences.py:53-63, 396, 591`; `kdef.py:65` | K and DEF numbers, so streams | Medium | MAE | Yes | M | 3.0 |
| 16 | **Season weights in the side fits** `SEASON_SHARE` [0.50, 0.20, 0.12, 0.08, 0.05, 0.03, 0.02] | `model.py:42`, `sim.py:62`, `keepers.py:48`, `def_absences.py:55` | How much each past season counts where the ramp isn't used | Medium | MAE or calibration of each fit | Yes | M | 3.0 |
| 17 | **Triggered-recency gates** `TRIG_JUMP` 1.25, `TRIG_RATIO` (0.5, 2.0), `TRIG_MIN_SEASON` 4, `TRIG_MIN_WINDOW` 3, `TRIG_MIN_XFP` 1.0 (the weight itself is measured) | `blend_model.py:943-947` | Who counts as triggered and how far the ratio can go | Low: the layer is level at 0.10 | MAE on triggered rows | Yes, no refit | S | 3.0 |
| 18 | **Claim-risk guess and stakes floors** 0.25 / 0.6 ("a cautious guess") (**0.25 derived 23 Dec, R6: 0.26**, 605 of 2,341 candidates claimed, 0.24 to 0.28: the same; the 0.6 branch needs trending adds logged), `HOT_ADDS` 100,000, `MIN_HELP` 0.005, `LATER_ROS_MIN` 0.05, the 3-point swing | `stakes.py:43, 287, 338, 381`; `bid_value.py:74` | Claim now or wait; "No moves needed this week" | Medium | Calibration of "taken before the run"; pick-right | Partly: league transactions; trending adds only since the ledger | S | 3.0 |
| 19 | **Good-stash cuts** `INHERIT` 0.7 (judgment, fallback) (**derived 23 Dec, R6: RB 0.99, WR 0.64, TE 0.33**, level on error, every cell thin; wired off: `derived_r6` `INHERIT`), `USAGE_RATIO` 2.0, `USAGE_MARGIN` 6 | `good_stash.py:39-41` | A backup's number if the lead sits; who the backup is | Low: display only | MAE of the if-sits number; backup named right | Yes: `research_stash_if_sits.py` | S | 3.0 |
| 20 | **Delivery prior and states** `PRIOR` 3000, `STARTER_SNAP`, `RETURN_GAMES` 3, `MIN_LEVEL` 3.0, `MIN_P_PLAY` 0.5 (the table is fitted) | `delivery.py:35-39` | How later weeks are discounted by state | Low to medium | Points delivered ÷ published | Yes: `research_delivery.py` | S | 3.0 |
| 21 | **Range and sim settings** `MIN_BUCKET` 60, `CORR_SHRINK_N` 100, `PROJ_FLOOR` 1.0, `EXPECTED_P` 0.9, `FA_POOL_PER_POS` 4, `MAX_UNPROJECTED` 2, `SETTLED` 0.995, `N_SIMS` 300 | `sim.py:59-63, 82, 378`; `league_sim.py:667`; `bid_value.py:64` | Card ranges and win odds | Low to medium | Calibration (coverage of p10–p90, Brier) | Yes: `sim_fit.py`, `research_ranges.py` | S | 3.0 |
| 22 | **QB later weeks and the neutral game** `QB_WEEK_CLIP` (0.75, 1.30), `NEUTRAL_IMPLIED` 22, `NEUTRAL_TOTAL` 44, weather default 8 mph / 55°F | `model.py:920`; `later_weeks.py:35-36`; `game_wx.py:46` | A QB's later weeks; what "an average game" is | Low | MAE; the league's mean total is a fact check | Yes | S | 3.0 |
| 23 | **Replacement level and waiver shape** `REPL_RANK` 4 (**derived 23 Dec, R6: 1** at RB/WR/TE, z +5.9, 2026 +5.0; K/DEF 1 on a later-registered run; QB not replayed; wired off: `derived_r6` `REPL_RANK`, `REPL_RANK_KDEF`; `reports/redo_r6_sweep.md`), `RISING` 1.15, `STASH_MIN_PLAYOFF` 0.3, `STREAM_CHAIN` 3, `NEIGHBOURS` 12 | `waivers.py:32-33, 999, 1006, 1857` | The floor under every drop cost; "future" sign; injured stashes | Medium to high for `REPL_RANK` | What the k-th best free agent scored and whether he was still free a week on | Partly: league rosters 2023–26 with our numbers | M | 2.5 |
| 24 | **Availability cuts** `IN_DOUBT_P` 0.95, `SLIGHT_MISS` 0.10, `SUB_SOUND_P` 0.5, `OUT_NOW_P` 0.5, `coming.P_BACK_AVAILABLE` 0.5, `SURE_OUT` 0.005 | `status.py:115-122`; `coming.py:51-52` | Asterisk, auto-sub cards, who counts as out for a teammate's role | Medium (`OUT_NOW_P` reaches model inputs) | Expected lineup points; calibration; MAE for `OUT_NOW_P` | Yes: reports 2020+, walk-forward chances | M | 2.0 |
| 25 | **Key-role cuts** `KEY_SHARE` 20% / 40%, `MATE_SHARE` 15% / 30%, `SHARE_STEP`, `SNAP_STEP` 0.15, `TREND_MIN` 1000, `own_model.TREND`, `returns.LEAD`/`INFLATED`/`WINDOW` 4, `KAL_RATIOS`, `KAL_SEASON`, `OBS_VAR` | `spikes.py:46-49, 75`; `go_for_it.py:70, 80`; `blend_model.py:948`; `own_model.py:889-892`; `returns.py:60-63` | Who is a key teammate: the in-doubt mix, triggers, gambles, stashes | Medium: one cut, many readers | MAE on targeted rows; hit rate of the gambles | Yes | M | 2.0 |
| 26 (2 Jan 2027: `VET_YEARS`, `RAIN_X_MM`, `W15_MPH` NOT RUN, `reports/derive_input_shapes.md`) | **Blend in-fit choices** `VET_YEARS` 6, `RAIN_X_MM` 1.0, light penalty 0.01 (λ/100), tree `learning_rate` 0.03, `STACK_ROWS` 6000, `STACK_MIN` 300, `SHIFT_MIN` 300, `W15_MPH` 15 | `blend_model.py:70, 114-117, 191`; `train_blend.py:76-78, 459`; `own_model.py:132` | Event and long-view inputs of the median-regression member | Low to medium (each adopted at a level effect) | MAE | Yes, each needs a refit | M | 2.0 |
| 27 | **Blend guards** `MIN_SHARE` 0.80, `GUARD_*`, `COL_*`, `DERIVED_*`, `EVENT_SHARE_MIN` 0.02, `EVENT_MIN_EXPECTED` 8, `COVERAGE_MIN` 0.30, `STATE_MIN` 0.30, `MAX_MISSED_FITS` 2, `GUARD_SD` 4, `GUARD_WEEKS` 8, `INFLUENCE_*` | `blend_live.py:82-138, 673-674`; `blend_model.py:485, 1056-1058, 1270-1272`; `train_blend.py:934-935, 1007-1009` | When a position falls back to the Base model | Medium when one trips, rare | False trips and missed drifts on replayed weeks | Partly: replays | M | 2.0 |
| 28 | **Rule 3 noise** `NOISE_WEIGHT` 0.5, `BIG_PASS_GAME` 45, `RB_CORE_SHARE` 0.30, `RANK_RATIO` 0.9, `RB_INFLATED_JUMP` 0.10, `CORE_MIN_GAMES` 3, `BIG_FAVOURITE` 7 | `model.py:32-33, 276-283` | Which games count half in a role | Low (a case study read the same share at 0, 0.5 and 1) | MAE | Yes | M | 1.5 |
| 29 | **Go for it shape** `MIN_LEFT` 3, `WORKLOAD_SNAP`, `HEIR_SHARE` 0.40, flex split | `go_for_it.py:57, 70-79` | Who is flagged and how an outcome is graded | Low to medium | Hit rate (held the job, season-long starter) | Yes: `research_faab_breakouts.md` rows | M | 1.5 |
| 30 | **Trade fairness** `TOL_MIN` 3, `TOL_PCT` 0.05, `CHART_MIN` 5, `CHART_PCT` 0.25, `EVEN_MIN` 3, `EVEN_PCT` 0.15, `SIZE_PENALTY` 0.5, `DEFAULT_DELTA` 0.25, `PICK_FAIR` 0.95, `BOOST` 10, `ACCEPT_MIN` 1, `COUNTER_MIN` 8, `COUNTER_PCT` 0.25, `FAAB_MAX_ASK` 100, tags 3.0 | `trades.py:65-76, 903, 1387`; `trade_tools.py:39-50` | Which offers are "fair" and shown | Medium | Whether real trades were accepted; value kept after | Hardly: a few dozen league trades | M | 1.0 |
| 31 | **Display gates** `TONE_PCT` 3, `VAC_MIN_SHARE` 0.10, `RET_SHARE_MIN` 0.20, `RET_GAMES_MIN` 2, caller `MAX_GAMES` 5, `REGULAR_SHARE` 0.10, `SLOT_SAID_MIN` 0.05, biggest miss 3+ points, list lengths (`spikes.MAX_ROWS` 6, `KEY_PER_MATE` 3, `GAMBLE_MAX` 8, `STASH_MAX` 5, `TARGET_ROWS` 10) | `display.py:65`; `matrix.py:388`; `ret_note.py:20-21`; `caller_changes.py:44-46`; `model.py:3218` | What is shown, never a number | Low | None measurable: taste, so the owner's call | n/a | S | 1.0 |
| 32 | **Block moves** `FULL_GAIN` 2.0 (judgment) (**derived 23 Dec, R6: 112**, interval 80 to 160: a dropped player is added by a given team 3–8% of the time at any gain; replayable after all on 389 drops, skill players only; wired off: `derived_r6` `FULL_GAIN`; it nearly ends block rows, so the owner decides), `H2H_SHARE_MEDIAN` 0.5 (judgment), `MIN_NET` 0.5 | `block_value.py:34-37` | The cost of handing a drop to this week's opponent | Low | Bid outcomes | No: 12 events in 1,198 drops | S | 1.0 |
| 33 | **Game clock** `GAME_LENGTH` 4 h (**derived 23 Dec, R6: 4 h**: 99.65% of 570 games over by then, interval 3.75 to 4.75; MEASURED, stands as the derived value) | `gameclock.py:22` | When a game is final | Low | Share of games over by then (a fact check) | Yes: play-by-play | S | 1.0 |

### Stage 2 in detail: a fitted WR starter weight
**Done, 22 Dec 2026 (`reports/stage2_wr_starter_weight.md`): the derived value is 1.** Objective by the owner's card: top 36 with all WRs as the guard. Nested result top 36 −0.02% (z −0.9), all WRs −0.02% (z −1.3): no path; the choice on 2021–25 is a = 0. Switch off, nothing pushed. The continuous form was not run.

The owner asked: "Why only compare 1.5 and 2? Should we not discover our own integer for this?" Proposal:
- **Form (registered before any score):** each WR row's weight in the median-regression fit is 1 + a for a starter
  (top 24 of his week by our own walk-forward number, known before the game), 1 otherwise. A second, continuous
  form is reported but can't adopt: weight = 1 + a × clip(number / 12, 0, 1).
- **Grid:** a in {0, 0.25, 0.5, 0.75, 1, 1.5, 2, 3}; the curve (a against MAE, pooled and top 24) is the report's
  first table. Not only integers: the data picks the point.
- **Nested walk-forward:** for each test season S in 2022–26, pick the a that scores best on the walk-forward rows
  of the seasons before S, then score S with it. The weight is never scored on the seasons that picked it. The
  value chosen on 2021–25 is confirmed on 2026 alone.
- **One question for the owner first:** pooled MAE counts every WR the same, so a weight that helps starters and
  costs the bench reads level (as 2× did: pooled +0.02%, 2026 top 24 +0.21%). If starters are the rows that decide
  lineups, the primary could be top-36 error with pooled as the not-worse guard. That is a change to the objective,
  so it is his to make.
- **Adoption:** `CLAUDE.md` "How a change is adopted"; a best a of 0 closes the line with the curve on record.

### Stage 3 in detail: the line lean
**Done, 22 Dec 2026 (`reports/stage3_line_lean.md`): 22 / 3 / 9 / 0.5 stand, now MEASURED.** A 501-set grid,
chosen walk-forward, one set for RB, WR and TE: the search picks 23 / 0 / 4 / 0.5, nested +0.022% (z +0.9) on this
week's number, inside the noise (WR +0.09%, z 2.2; RB and TE each z −1.1; TE 2026 z −1.7). A flat weight whatever
the line does as well, so the gain is the Base model's share, not the lean. No lean is worse (−0.029%, z −2.0).
Wired off: `blend_model.LEAN_PARAMS_TUNED`. `QB_LEAN_W` 0.5 is confirmed on its own curve (best at WR, level at
TE) and should be written as its own number in Stage 6. Open: next week on real point-in-time rows (a proxy only);
the Base model's share in WR's this-week recipe as its own idea.

### Stage 4 in detail: league odds' `TAU` and `BLEND`
**Done, 22 Dec 2026 (`reports/stage4_league_odds.md`): 48 and 0.5 stand, now MEASURED.** 50 values (`TAU` 0 to
160, `BLEND` 0 to 1) on this league's 2023–26, as-of weeks 1–14, scored on playoff, title and last-place odds
(Brier skill, log loss beside it). The curve is a plateau: `TAU` 24 to 60 and `BLEND` 0 to 0.75 are within 0.6
points of today's 11.5% skill; above 60 and below 24 it falls. Picked on the other seasons, the search's value
beat today's in 1 of 4 seasons (pooled −2.1 ± 4.0, z −0.5). Small data: 3 champions and 3 last places decided.
SWL-3: the coming week drawn as the matchup card does (no offset, no form) scores better on that week's games
(median game Brier −0.0055 ± 0.0028, head to head −0.0047 ± 0.0047; season odds level); removing only the offset
is worse. Wired off: `league_sim.NOW_AS_CARD` (a diagnostic, so the owner's word turns it on). Open: re-run after
Week 17 settles 2026's title and last place; the playoff-week path (`bracket_odds`) was not replayed.

### Stage 5 in detail: the K/DEF bars
**Done, 22 Dec 2026 (`reports/stage5_kdef_bars.md`).** Our K and DEF numbers walk-forward 2021–26 against points
scored; for every team-week of this league 2023–26 (652 K, 689 DEF) the best projected free K/DEF against the
rostered one, by projected edge; a top-12 stand-in sample 2021–26 beside it.
- **`STREAM_GAIN` 1.5: MEASURED, stands.** Net points are level for a bar from 1.0 to 2.0 at both positions; a DEF
  bar of 2.5+ gives points away (3.0: −0.40 ± 0.26 a team-week), a K bar under 0.75 loses a little (0.5: −0.34 ±
  0.29). The bar the other seasons chose never beat 1.5 (K z −2.0, DEF z −1.4). A DEF stream at 1.5+ scored
  +3.15 ± 0.92 over the incumbent (64% won, every season); a K stream at 1.5+ was level (+0.07 ± 1.05, 46 moves).
- **`PIVOT_GAIN` 0.75: not derivable yet, stays CHOSEN.** The served rest-of-season K/DEF number can't be replayed
  from the cache. Two stand-ins: as good as our week-of number, DEF is best at 0.25 and 1.0 already loses (z −2.2);
  with no schedule knowledge nothing from 0 to 2 differs from 0.75. K turns on whether the free kicker keeps the job.
  Re-read on the wide ledger's served edges after 2027 Week 8.
- **`PIVOT_SHARE_CAP` 0.4: a judgment.** 30 of 611 K/DEF claims bid 40%+ of FAAB left, 24 from a budget of $36 or
  less; 16 of 341 winning claims were above the cap. No outcome in the data places it.
- No switch wired (no new value). Rule 8's "must clear 1.5 points" has no owner quote; it is now measured.

### Stage 6 in detail: the Blend's cut points
**Done, 22 Dec 2026 (`reports/stage6_blend_cuts.md`): every searched cut stands, now MEASURED; nothing live changes.**
Rolling origin 2021–26 on this week's served number, no member refitted, one nested primary per constant.
- **`HI_LINE_IMPLIED` 25:** thresholds 22 to 28 with g re-learned walk-forward at each: all within 1.3 SE of 25; the
  nested choice loses (RB + TE −0.04%, z −1.1). Starters at 25+ above the number: RB 53.9% → 50.2%, TE 55.2% → 48.6%.
- **`LEVEL_SHIFT_EDGES`:** 3, 4, 6 and 8 equal-count bands all within 1 SE of today's five; nested −0.01% (z −0.7).
- **`QB_LEAN_DELTA` 0.08:** 0.04–0.08 level; 0.10 and above worse (−0.03%, z −2.5; QB-change rows −0.16%, z −2.4);
  nested −0.02% (z −1.4).
- **`RET_LEAN_FULL`:** retired, not tuned. WR's rank member reads the return history on `main` and `blend-train`,
  so no export serves the return lean.
- **`QB_LEAN_W`:** its own number, 0.5 (Stage 3's curve), no longer `LEAN_MAX`; output identical
  (`tests.test_blend_cuts`).
- No switch wired (no new value); no `blend-train` push. Not searched: `LEVEL_SHIFT_BAND_MIN`, `HI_LINE_MIN_ROWS`.
- **For the owner:** the diagnostic row "no table" says WR's level shift itself is worse than the constant it
  replaced on today's files: pooled −0.065% (z −2.5), 2026 level, 2026 top 24 +0.13% (z 1.4) for the table.

### Stage 7 in detail: the decision bars
**Done, 22 Dec 2026 (`reports/stage7_decision_bars.md`). Owner: "Derive them". Nothing live changes.** This league's
2023–26 team-weeks (647 with six skill spots filled) on the served Blend numbers (RB, WR, TE) and the Base
model's K/DEF numbers, all walk-forward; 177,723 same-position pairs 2021–26 beside them.
- **`MIN_GAIN` 0.5: MEASURED, stands.** A free agent's lineup gain under 0.25 is a coin (−0.35 ± 0.55); from 0.25 it
  clears a $1 claim (+1.25 ± 0.69). Net points are level for a bar from 0 to 1.0 (0.25: +0.06 ± 0.11); the bar the
  other seasons chose lost to 0.5 (z −1.4, 1 of 4 seasons). With four weeks' gain against the drop, lower reads
  a little better (0.25: z 1.6), inside the noise. Diagnostic: small RB edges paid, small WR and TE edges did not.
  - **Re-read over whole seasons (23 Dec 2026, `reports/research_add_bar.md`; owner: "I believe it should be 1 point
    or more").** 48 team-seasons replayed per bar with the ladder's bids, a $250 budget, the drop's later points and
    one plan step a week: against 0.5, 0.25 +2.4 ± 2.9 lineup points a season, 0.75 −1.6 ± 3.2, 1.0 −3.2 ± 3.3
    (z −1.0, lower in 4 of 4 seasons, $9 less FAAB), 1.5 −11.7 ± 5.3 (z −2.2), 2.0 −17.5 ± 5.2. No new value. Rows
    shown 8.8 → 4.7 a team-week at 1.0, hit rate 58% → 62%: a reader's choice, the owner's. A listed row between
    0.5 and 1.0 that is not the best row does not pay after its bid (−0.86 ± 0.84 over four weeks); the best row in
    that band does (+2.4 ± 2.7). Wired off: `waivers.MIN_GAIN_TUNED` (`MIN_GAIN_ALT` 1.0, `add_bar()`),
    `tests/test_add_bar.py`.
- **`FA_EDGE` 0.5: not derivable, stays CHOSEN.** 343 DEF team-weeks (K 30): the projected gap between two free
  defences shows no slope, and the best edge depends on the claim's chance to land (0.56 or 1), in opposite directions.
- **`KDEF_KEEP` 0.5: stands on a stand-in.** 56 league team-weeks held two K or DEF (too few). Top-12 pairs: level
  from 0 to 0.5; 0.75 loses (K −0.17 ± 0.05, DEF −0.06 ± 0.03).
- **`SLOT_SWITCH_MIN` 0.5: a tidiness choice that costs a little.** A projected point of gap is a realised point from
  zero (slope 0.99 ± 0.06), so each reshape it skips gives up about 0.24 points. Not wired; the owner's call.
- **`SWAP_MAX_COST` 1.0: cautious, not replayable.** From parts (a Questionable starter sits 20%, the best fitting
  bench player scores 10.4, slope 0.99) the break-even is 2.1; 1.0 fits a starter 90% to play. `SWAP_COST_DERIVED`
  2.0 wired off (`model.SWAP_COST_TUNED`, `tests.test_decision_bars`); rule 5's text, so the owner's word.
- **`CLOSE` 0.9: MEASURED, stands.** League bench calls at 0.9+: the starter outscored the bench player 54.9% ± 3.0.
  All pairs put the same line at 0.8 (54.6%); 0.9 is the tighter one.
- Stage 5's lower DEF stream bar is not supported in the league sample (1.5 against 0.5: +0.08 ± 0.23).
- Found beside it: `model._swap_plan`'s own close-call ratio 0.85 (not in this inventory; CHOSEN).

### Stage 8 in detail: the possible-keeper cut
**Done, 22 Dec 2026 (`reports/stage8_possible_keeper.md`). Owner: "Derive it". Nothing live changes; no switch.**
`p_worth` replayed point in time before Weeks 5, 8, 11 and 14 of 2022–25 (strict refits), outcomes 2023–26; this
league's bench rows 2023–25 (523 rows, 36 team-seasons) beside 38,916 general rows.
- **`POSSIBLE_P` 0.25: MEASURED, stands.** Hold when chance × keeper value > the spot's worth. Keeper value when
  worth keeping 44.5 ± 2.8 points, 0.54 of it marginal to a team's best two (24.1); the freed spot earns 5.6 ± 2.6
  streamed. Cut 0.23 (68% 0.13–0.35, 95% 0.02–0.50); on the league's own keeper choices 0.52 (0.07–1.0). Grid 0.10
  to 0.50: all inside 1 SE of 0.25; each season picks a different cut; the nested pick loses (−4.2 ± 1.9).
- **The cut rarely binds:** a drop already costs his option. It changed the drop in 2 of 173 rows; no cut at all
  reads −0.4 ± 0.4 points a team-season.
- **Calibration:** sound from 20% up; under 20% `p_worth` reads low in season (10–15% said, 25% happened; slope
  0.68 at Week 5, 0.98 at the season's end). A keeper-model follow-up (an in-season spread), not done here.
- Not in the brief, still CHOSEN: `STASH_MIN_ADD`, `STASH_SUGGEST_ADD`, the contender 25%, `ROOKIE_COMP_PICK`,
  `UNDRAFTED_PICK`, `MARKET_BOUNDS`, `MARKET_MIN_TRADES`.

### Stage 9 in detail: the playoff weight
**Done, 22 Dec 2026 (`reports/stage9_playoff_weight.md`). Owner: "Derive it". Nothing live changes; the measured
values are wired off (`scripts/playoff_weight.py`, `TUNED = False`).**
The goal change (playoffs + title + 0.5 × avoid last) per projected point added to one team in one week, from
Stage 4's replay of this league 2023–26 and its copy of `league_sim` (+3 points, 20,000 draws, common draws).
- **Flat form (`model.ros`, trades): 0.97** (68% 0.92–1.03, 95% 0.88–1.10; decision weeks 6–13, 384 team-cases,
  48 team-seasons). All weeks 1–14: 1.09. The registered rule put 1.5 outside the 95% interval: wired off, to
  the owner.
- **By-chance form (`bid_value.week_weights`, 1.5 × playoff chance): 1.90** (95% 1.71–2.17). The three copies
  were two rules; both forms now sit in `playoff_weight.py`.
- **By standing:** contender 2.10 (1.46–3.07), bubble 0.84 (0.80–0.89), out 1.61 (1.06–2.39). **By decision
  week:** 1.89 in Week 1 to 0.60 in Week 14 (1.5 at Week 5). **By playoff week:** 0.28, 1.09, 1.55.
- **One constant is a rough summary** (error in a team's playoff share: flat 0.97 0.116, flat 1.5 0.139, 1.5 ×
  chance 0.170). Better: a per-team weight from `stakes.week_values`, described in the report, not built.
- **Decisions:** 75 saved boards, 2026 Weeks 12–14: top add changes on 2 of 54 (flat) and 3 of 54 (by chance),
  cheapest drop on 1 of 66. Bids not replayed.
- Level under +6 points (0.97) and `TAU` 24 and 72 (0.87, 1.01; added after the scores).

### Stage 10 in detail: the bid ladder
**Done, 22 Dec 2026 (`reports/stage10_bid_ladder.md`). Nothing live changes; one derived value wired off
(`bid_value.LADDER_TUNED`, `tests.test_bid_ladder`).** This league's 1,351 bidder seats 2023–26 (873 at
QB/RB/WR/TE; K/DEF left to the owner's rule of 17 Dec), real rival bids, worth from `bid_value.importance` on
flat Sleeper projections. Objective: won × (worth − bid) in the bidder's own dollars; nested by season.
- **Starts now, 75th + 1: MEASURED, stands.** 50th +$177 ± 255 (z 0.7); nested +$176 ± 230, 2026 −$61; the 90th
  −$680 ± 186 (z −3.7). Each claim the 75th wins over the 50th cost $71.
- **Empty spot, 90th + 1: the 75th does better.** 95 claims won against 99 of 112 for $834 less; +$628 ± 117
  (z 5.3), every season, nested z 4.4. `NEED_Q_DERIVED` 0.75 wired off; a diagnostic, so the owner's call.
  On today's boards it would lower 10 rows on two boards, none the owner's.
- **No rush, × 1.1: MEASURED, stands.** 1.0, 1.1 and 1.25 win the same claims; 1.5 loses (z −2.8).
- **Why:** two seats in three face no rival; the first dollar wins 75% and the next $11 buys 9 to 13 points of
  chance. The surplus-best bid is $1 up to a worth of $20–40 (exploratory rule: 49 fewer claims for $3,613
  less, z 1.7; not proposed). Contests are rising (no rival 88% in 2023, 52% in 2026), which favours today's rung.
- **A dollar's price holds:** the rule's 0.38 lineup points a dollar against 0.42 bought on skill claims; bids
  of $16+ took 65% of the FAAB for 8% of the points; 13–23% of the budget is never spent.
- **Go for it's 75th / 90th: CHOSEN under the owner's rule.** Walk-forward they won 70% / 85% (53 stand-in class
  claims); each extra win from the 75th to the 90th cost $78; a class claim returned $15 on average, median $0.
  No optimum: lower always reads better on surplus, and a median bid is no "price to win".
- **`FUTURE_DISCOUNT`, `FUTURE_CAP`: not derivable.** 15 of 503 claims were kept the next season, at no
  measurable premium (−0.3 ± 4.0 points of FAAB share); 0 of 112 rows on today's boards carry keeper dollars.
- **`MIN_START_GAIN`** stands on Stage 7 (9 rows here between 0 and 0.3). **`SOON_P`** measured: the start rate
  passes one half at 0.5 (46% below, 65% above). **`SOON_GAIN`** chosen (20 rows, no slope). **`MIN_CLAIMS`**
  chosen, not binding since 2024.
- Found beside it: the Go for it price trails a rising market (season weights would fix it); "starts soon"
  worth read three times what the winner got on the replay; the market's 75th + 1 wins 88% of seats, not 75%.

### Stage 11 in detail: the Base model's priors
**Done, 22 Dec 2026 (`reports/stage11_base_priors.md`). Nothing live changes, no switch; the values are pinned to
`FIELDS_VERSION` 18 by `tests.test_base_priors`.** 36 variants, each one constant changed, every `om_*` field
re-made, the Base model refitted rolling origin 2021–26 and compared with today's value on identical rows; the
control scored exactly 0. Primary per family and position: the nested pick (each season 2022–26 at the value
its earlier seasons chose).
- **Influence:** `SHRINK_K` 0.07%, `PREV_W` 0.06%, `PRIOR_PPG` 0.05%, `PPC`/`PPT` 0.05%, `COND_K` 0.03%,
  `COND_CORE` 0.01%, `PART_N` 0.01%, `LEVEL_K` and `FORM_HL` 0 (no Base input). An adopted input is worth 0.3–1.7%.
- **Nested picks, all path none:** `SHRINK_K` RB −0.02% (z −0.8), WR −0.05% (z −1.0), TE −0.00%; `PREV_W` RB
  −0.02%, WR +0.04% (z 1.0; 2026 −0.04%), TE +0.02% (z 1.0), K +0.01% (z 1.6); `COND_K` RB and WR −0.01%;
  `PART_N` WR +0.01% (z 1.6), TE −0.00%; `PRIOR_PPG` −0.00%, −0.02%, −0.05% (TE z −1.8); `PPC`/`PPT` +0.02%,
  +0.02%, −0.00%. Picks wander or sit at a grid edge; positions pull opposite ways (`PREV_W`: WR lower, TE higher).
- **Served positions:** no constant is a QB or DEF input (QB pick-right 66.97%, close pairs 54.66%, cannot
  move); K reads `PREV_W` only. RB, WR and TE numbers here are Base MAE; a served verdict needs a Blend rebuild.
- **Watch:** K at `PREV_W` 0.25 (pooled z 2.0, nested z 1.6, 0.0005 points); WR at `PART_N` 6 (pooled z 2.6,
  nested z 1.6, 0.0006 points). Re-read at season end.
- Found beside it, still CHOSEN: the efficiency priors' weights (20 carries, 15 targets), `om_ret`'s one game of
  prior, `level_fields`' literals, the Kalman opportunity prior; `FORM_HL` is a Blend question.
- The 75/25 target-share split was not touched (its own stage, owner: "Re-derive it").

## Redo R6 sweep (23 Dec 2026): what no redo job re-derived, and Stage 1b additions

`reports/redo_r6_sweep.md`. The redo jobs R1–R5 and the add-bar, share-split, ladder-react, keeper-bias,
carryover-games and keeper-cut-recheck reports re-derived Stages 2–11 and 13 (in part). R6 took the rest.

**Derived in R6** (switch `scripts/derived_r6.py`, `ON` empty): `REPL_RANK` 4 → 1 (RB/WR/TE; K/DEF under
`REPL_RANK_KDEF`), `block_value.FULL_GAIN` 2.0 → 112, `model.SLOT_SWITCH_MIN` 0.5 → 0 (stand-in on projected gaps),
`good_stash.INHERIT` 0.7 → RB 0.99 / WR 0.64 / TE 0.33, `gameclock.GAME_LENGTH` 4 h → 4 h, the no-history claim
risk 0.25 → 0.26 (the same).

**Still CHOSEN or judgment, not re-derived by any job** (ranked in the report's §8):

| Rows | Constants | Why not yet | Next |
|---|---|---|---|
| 24 | `IN_DOUBT_P`, `SUB_SOUND_P`, `SLIGHT_MISS`, `OUT_NOW_P`, `P_BACK_AVAILABLE`, `SURE_OUT` | Needs a chance-of-playing frame with league lineups | One job, M |
| MEASURED (thin) | `NEXT_WEIGHT` 0.5 | Next-week and neutral rows are not on disk | One job, M |
| 25 | `KEY_SHARE`, `MATE_SHARE`, `SHARE_STEP`, `SNAP_STEP`, `TREND_MIN`, `returns.LEAD`/`INFLATED`, `KAL_*` | Needs raw shares in the frame; changes Blend trigger rows | One job, M |
| 8 (part), 23 (part) | `STASH_MIN_ADD`, `STASH_SUGGEST_ADD`, contender 25%, `ROOKIE_COMP_PICK`, `UNDRAFTED_PICK`, `MARKET_BOUNDS`, `MARKET_MIN_TRADES`, `STASH_MIN_PLAYOFF`, `RISING`, `STREAM_CHAIN`, `NEIGHBOURS` | 3 keeper seasons; bars with no cost side | S; owner's call for the last three |
| 12, 14, 15, 16 | QB priors, calibration bins, K and DEF priors, `SEASON_SHARE` | Base fit code: an R4-style job each | L, M, M, M |
| 17 | Triggered-recency gates | Moot: R1 derived the weight at about 0 pooled | Only if the weight is kept |
| 19 (part) | `USAGE_RATIO`, `USAGE_MARGIN` | Needs dated depth charts when a lead sat | Logging |
| 20, 21, 22, 28 | Delivery prior and states, range and sim settings, QB later weeks and the neutral game, rule 3 noise | Replayable, low impact | S each |
| 26, 6 (part) | Blend in-fit choices, `HI_LINE_MIN_ROWS`, `LEVEL_SHIFT_BAND_MIN` | Each needs a refit and a `blend-train` rebuild | Batch with a rebuild |
| 27 | Blend guards | Partly replayable | Log every guard value each build |
| 29 | `MIN_LEFT`, `WORKLOAD_SNAP`, `HEIR_SHARE` | Replayable on the breakout rows | S |
| 5 (part), MEASURED (thin) | `PIVOT_SHARE_CAP` 0.4, `CONTEST_FALLBACK` 0.25 | Judgment bars with no measurable cost side | Owner's call |
| 18 (part) | `HOT_ADDS`, the 0.6 branch, `MIN_HELP`, `LATER_ROS_MIN`, the 3-point swing | Trending adds logged only since the ledger | Logging |
| MEASURED (thin) | `FA_COVER_SHARE` 0.32 | 16 of 50 (0.21 to 0.46) | Logging |
| 30, 31, 32 (part) | Trade fairness, display gates, `H2H_SHARE_MEDIAN`, `MIN_NET` | A few dozen trades; taste | Logging; owner's call |

**Stage 1b additions** (module-level numbers the Stage 1 scan left out; 296 names scanned, these drive a number or
a decision; the rest are seasons, cache ages, build caps and list lengths):

| Constant(s) and value | Where | Controls | Class |
|---|---|---|---|
| `K_ATT` 300, `K_GAMES` 6, `K_DEF` 400, `DEF_EXP` 0.5, `TD_IMPLIED_EXP` 1.0, `PRIOR_DB` 60, `SEASON_WEIGHT` (1, 0.5, 0.25), `CAL_SEASONS` 3, `QB_GAMES` 16 | `qb_proj.py` | A QB's projected stat line | CHOSEN |
| `K_RUN_GAMES` 4, `K_SCR_DB` 150, `K_YPC` 20, `K_GL_SHARE` 6, `K_TEAM_GL` 6, `K_40` 60 | `qb_rush.py` | A QB's projected rushing | CHOSEN |
| `SEASON_DECAY` 0.3, `OPP_SHRINK` 400, `PPT_EFFECT` 0.63, `TEAM_TGT_SLOPE` 14, `MIN_DB` 5 | `qb_quality.py` | The expected starter's quality (a Blend input) | CHOSEN (`COMBO` tables fitted) |
| `K_CELL` 10, `K_STATUS` 20, `BLOWOUT` 10 | `qb_avail.py` | Who starts at QB and his chance | CHOSEN |
| `MIN_DROPBACKS` 10, `PREV_SEASON_WEIGHT` 0.5, `RECENT_TEAM_GAMES` 4, `FORM_GAMES` 3, `FORM_BASE` 10, `FORM_SHRINK_DB` 100, `FORM_SHRINK_GAMES` 3 | `qb_context.py` | QB volume and catch rate behind every receiver | CHOSEN (joins Stage 12) |
| `HFA` 2.0, `SIGMA` 13, `LAMBDA` 1.5, `PRIOR_KEEP` 0.7, `MARGIN_CAP` 21, `TAU_EARLY` 4 | `team_state.py` | Eliminated-team state (DEF input from Week 13) | CHOSEN |
| `TEAM_SEASON_W`, `QB_SEASON_W`, `OL_WINDOW` 4, `OL_MIN_PCT` 0.5, `OL_MIN_GAMES` 2, `PA_BANDWIDTH` 2.5; `SEASON_WEIGHT` (1, 0.5), `MIN_BACK_GAMES` 2 | `def_components.py`, `def_absences.py`, `def_rates.py` | DEF numbers | CHOSEN (joins Stage 15) |
| `USAGE_HL` RB 6 / TE 6, `LEVEL_PPO_PRIOR`, `LEVEL_TOP`, `BRK_K` 60, `PE_PAST_W` 0.7 (off) | `own_model.py` | Base inputs | CHOSEN |
| Input windows and caps `NTD_WINDOW` 6, `TD_WINDOW` 8, `TREND_L3_WINDOW` 3, `MISS_CAP` 8, `YRS_CAP` 12; inline `USAGE_WINDOW` 6, `L2_WINDOW` 2, `LONG_WINDOW` 16, `HOT_WINDOW` 3 | `own_model.py` | Base and Blend inputs | DERIVED-OFF (`own_model.DERIVED_SHAPES`, 8 values), `USAGE_WINDOW` passes but not wired, `L2_WINDOW`/`LONG_WINDOW` MEASURED, `HOT_WINDOW` MOOT: `reports/derive_input_shapes.md` |
| `STARTER_TOP` 24, `MATE_OUT_MIN_ROWS` 100, `MATE_OUT_CLIP` 0.3, `LEVEL_SHIFT_MIN_SLOPE` −0.5, `RAIN_MM` 0.1, `RAIN_CLIP` 0.30, `RAIN_X_PENALTY` 0.01 | `blend_model.py` | Blend serve-time guards, the rain flag | CHOSEN (joins rows 26, 27) |
| `STASH_GAIN_1` 3.0, `STASH_GAIN_2` 6.0 | `waivers.py` | Which next-week and two-week stashes show | CHOSEN |
| `LIST_BAR` 1.0 | `waivers.py` | The listing bar | OWNER (23 Dec 2026) |
| `FAAB_POINT` 0.39 | `waivers.py` | Points a FAAB dollar | MEASURED (Stage 10) |
| `CONTENDER_P` 0.25, `RELEVANT_PPG`, `DYN_CAP`, `DYN_MAX_AGE` 45 | `keepers.py` | Stash "contender"; the prospect model's rank cap and staleness | CHOSEN |
| `SELL_ODDS` 0.10, `SELL_KEEP_MAX` 0.5, `MIN_CAL_TRADES` 10; `PLAYOFF_NOTE` 3.0, `KEEPER_NOTE` 3.0 | `trades.py`, `trade_tools.py` | When a team is a seller; trade notes | CHOSEN (joins row 30) |
| `HURT_SHARE` 0.5, `HURT_MIN_EXP` 0.3, `NEAR_MISS` 3.0, `DRIVE_IMPACT` 6.0; `SE_GATE` 2.0, `MIN_GAIN_PCT` 0.5 | `wrap_live.py`, `wrap.py` | What the Wrap calls a miss | CHOSEN (display); the wrap gates mirror the adoption bars |
| `LOWER_BY` 1.0; `REGULAR_LAST4` 2 | `fa_check.py`; `caller_changes.py` | Display lines | CHOSEN (display; joins row 31) |
| `PRACTICE_LINE_LAG` 16 h, `REPORT_WINDOW_ET` (15, 21), `FINAL_REPORT_LEAD` 24 h, `HORIZON` 8 | `model.py`, `returns.py` | When a practice line counts; how far a return curve runs | CHOSEN (clock facts, checkable) |
### Stage 13 in detail: rule 1's share split
`reports/research_share_split.md` (owner, 22 Dec 2026: "Re-derive it"). Registered grid: recent weight 0, 0.1, 0.25, 0.4,
0.5, 0.6, 0.75, 1 × window 3, 4, 6; primary the walk-forward pick of the weight at the 4-game window.
- **Points (Base, rolling origin 2021–26): level, 75/25 stands.** Largest move in 66 cells 0.04%; nested pick WR +0.02%
  (z 1.6), TE −0.04% (z −1.5), RB the served value. Pick-right in the top 24/36/12 moves 0.3 points at most.
- **Next game's share: 60/40 at WR and TE** (+0.21%, z 2.3; +0.26%, z 2.6; 2026 +0.43% / +0.66%), all in a player's
  first three games; from game 4 75/25 is as good or better. A 6-game window gains the same way and loses from game 8.
- **RB** (window alone): targets want the season in (+1.4%, games 1–3 −3.1%), carries a little; not in the switch.
- **Wired off:** `model.SHARE_SPLIT_TUNED`, `SEASON_SHARE_DERIVED`; `tests/test_share_split.py` refuses on at
  `FIELDS_VERSION` 18. Served (Blend) not refitted: estimate −0.05% to +0.02% from the 14 Dec refit.
- Held: `SHARE_WEIGHTS`, `PREV_SEASON_FACTOR`, the healthy cuts, `TEAM_WINDOW`, the matchup nudge.

## Tuning protocol (every stage)
1. **One constant or one linked group per stage**, registered before any score (`protocol.Registry`): the form,
   the grid or range, the objective and the primary. Every value run is reported.
2. **Picked walk-forward, nested:** the value is chosen on 2021–25 with each test season scored at the value its
   earlier seasons chose; **confirmed on 2026** (or on held-out seasons where 2026 is too thin, said in the report).
3. **The curve is the deliverable:** value against objective with paired SEs clustered by team-game, today's value
   marked. A flat curve means the number stays and is recorded as "measured: level between x and y".
4. **Adopted only under `CLAUDE.md` "How a change is adopted"** (2-SE, sound-and-not-harmful or small-win path;
   full check where inputs or rows change). The no-change control must score exactly 0.
5. **An owner's rule is never tuned away without the owner.** OWNER rows are measured only when he asks; a CHOSEN
   row written into a rule's text (the 1.5× playoff weight, the 0.5-point bars, 75/25 shares) goes to him with its
   curve before any change.
6. **Objectives by family:** model numbers on points error (MAE); chances on Brier; odds on Brier and log loss;
   lineup and waiver bars on pick-right and realised points; bids on claims won and dollars over the second bid.
7. **Each stage comes back to the owner before the next starts.** Training files go to `blend-train` only after
   the code is on `main`, and only on his word.

## FITTED (20 rows)

| What | Where | How it is learned |
|---|---|---|
| Base model weights, one fit per position | `own_model.py` | Each build, all seasons from 2020 |
| Base median fit (RB, WR, TE) and the mean + shift (QB, K, DEF) | `own_model.fit_median`, `FIT_MODE` | Each build |
| Median offsets by level (`CALIB_MODE` interp) | `own_model.py:265-280` | Each build (the bin edges are CHOSEN, stage 14) |
| Blend members (median regression, trees, stack) | `train_blend.py` | Weekly training job |
| Blend hyperparameters (`CHOSEN` grid keys) | `train_blend.py:374-400` | Each season picks on its tuning seasons |
| Blend median shift, and WR's shift by level table | `train_blend.shift_table` | Walk-forward, weekly |
| WR rank member weight w = clip(a + b·[2025+], 0, 0.5) | `blend_model.py` | Refit weekly |
| High-line lift g (RB 0.054, TE 0.080) | `train_blend.hi_line_g` | Walk-forward on each export |
| RB stack weights | `train_blend.py` | Weekly |
| Chance of playing by report cell and reason | `matrix.py`, `returns_params.json` | `returns_fit.py` |
| Return curves and the hurt-family chance | `data/returns_params.json` | `returns_fit.py zero`, `hurt-served` |
| Ranges (p10–p90) | `data/range_params.json` | `research_ranges.py params` |
| Odds parameters, `lineup_dnp_factor`, correlations | `data/sim_params.json` | `sim_fit.py params` |
| Delivery table (0.919, 0.896, 0.875, 0.854, 0.847) | `delivery.py TABLE` | `research_delivery.py params` |
| Kicker and defence models | `kdef.py`, `own_model.add_k` | Each build |
| Defender-absence rates and the off-report chance | `def_absences.py` | Each build |
| Keeper carryover and prospect model | `keepers_fit.py` | Offline fit, rolling origin |
| Go for it price to win (75th, 90th percentile of class claims) | `go_for_it.price` | Each build, this league's claims (the percentiles are CHOSEN, stage 10) |
| Bid market (likely, p75, p90) | `waivers.py`, `bid_value.py` | Each build, this league's claims |
| Trade calibration c per team, pick market price | `trades.py:797-900`, `keepers.py:322` | Each build, the league's trades |

## MEASURED (24 rows; "thin" = one season or a 3-point grid)

| Constant and value | Where | Result it rests on |
|---|---|---|
| `TRIGGER_RECENT_W` 0.10 | `blend_model.py:939` | Grid 0.10/0.25/0.50/0.75 picked on 2021–25; `research_triggered_recency.md` |
| `NEXT_WEIGHT` 0.5 (thin) | `later_weeks.py:34` | 0.25 −0.02%, 0.75 −0.09%; 3 points |
| Season ramp 0.6·n/(n+10), past seasons 0.7 | `model.ramp_share`, `protocol.POLICY_DECAY` | z 5.3–6.1, 6 of 6 seasons, against alternatives |
| `RANK_FRESH_DAYS` 3 | `own_model.py:99` | 2-day gate not better; `ranks_back_build.md`, `wr_rank_member_build.md` |
| `PROGRESS_HOURS` 3 h 05 | `sim.py:73` | 757 games; `week_timing_audit.md` J2 |
| `FA_COVER_SHARE` 0.32 | `sim.py:81` | 16 of 50; `odds_doubtful_cover.md` |
| `CONTEST_RATE`, `CONTEST_WIN`, `CONTEST_PAID`, `PLAYOFF_CONTEST_RATE` | `waivers.py:1863-1867` | 1,035 won claims; `research_rival_demand.md` |
| `CONTEST_FALLBACK` 0.25 (thin) | `waivers.py:1868` | Set beside those rates; the bar itself is a choice |
| `go_for_it.RATE`, rookie 1 in 3, heir 1 in 25 | `go_for_it.py:63-69` | `research_faab_breakouts.md` §4, `research_go_big_tier.md` |
| `ALL_IN_SHARE` 0.25 ($63) | `go_for_it.py:72` | The research's line, `research_go_big_tier.md` §4.5 |
| `spikes.RATE` hit rates | `spikes.py:51-56` | `own_model.md` |
| `DOUBT_RATE`, `DOUBT_BASE` 0.18 | `spikes.py:60-64` | `q_backup.md` (381 and 110 events) |
| `CARRY_MIN_GAMES` 4 | `keepers.py:475` | `research_keeper_fewgames.md` (z 5.5) |
| `PTS_PER_START` 6.0 | `bid_value.py:68` | 5.3–7.2 a season; `bid_value.md` |
| `DRIFT` table | `bid_value.py:48-53` | Sleeper projections 2023–25; `bid_value.json` |
| `QUALITY_GAMES` 10 (thin) | `qb_context.py:49` | "10 beat 6 on 2021–25" |
| `QB_K_POS` (RB 40; WR, TE overall) | `own_model.py:299` | Sound path, 27 Nov; `own_model_exp2.json` |
| `returns.SHRINK` 80, `FORM` ratio (thin) | `returns.py:55, 64` | "chosen on 2025": one season |
| `LAD_ITERS` 30 | `own_model.py:246` | Last-pass moves under 0.01 |
| `SWITCH_MAX_LOSS` 0.005, `SWITCH_Z` −2 | `own_model.py:2314-2315` | Mirror of the adoption bars |
| `protocol.REALISED` 0.69 / 0.15 | `protocol.py:61` | Realised share of past adoptions |
| `RAIN_G` RB −0.11 (off) | `blend_model.py:865` | 865 rain rows to 2026 W14; `research_rain_blend.md` |
| `PE_K` 30 (off) | `own_model.py:260` | `research_player_effect.md` (15 and 60 diagnostics) |
| Go for it starter cuts (RB 24, WR 36, TE 12) | `go_for_it.py` | Computed from live `roster_positions` and team count |

## OWNER (12 rows; not tuned without the owner)

| Rule | Where | Source |
|---|---|---|
| `QB_BEAT_MARGIN` 2.0 | `waivers.py:2249` | Owner, 12 Dec 2026, "Bigger bar for QB" |
| Adoption bars: 2 SE, 0.5%, 4 of 6 seasons, sound z ≥ −1, watch 1.5, hold 1 | `protocol.py:53-69` | Owner, 27 Nov and 2–3 Dec 2026 |
| On unless pooled or targeted z < −2 (facts and owner-ordered layers) | per layer | Owner, 16 Dec 2026 |
| Median fit at RB, WR, TE; interpolated shift | `own_model.FIT_MODE`, `CALIB_MODE` | Owner, 2–3 Dec 2026 |
| Every on/off switch (`blend_switch.json`, `*_POS` tuples) | `blend_model.py`, `own_model.py` | "A switch changes only on the owner's word" |
| League rules: 2 keepers, 2 seasons in a row, round − 1, undrafted round 7 | `keepers.py:44-46`, `waivers.py:1005` | League, owner 13 Dec 2026 |
| Playoff weeks 15–17, last week 17 | `bid_value.py:40-42` and copies | League settings (should be read live) |
| Words: 2 sentences, 140 characters (`SAY_MAX`) | `model.py:2693` | Owner, 1 Dec 2026 |
| At most 3 suggestions, 3 suggested trades | `suggestions.py:56`, `trade_tools.py:47` | Owner, Nov 2026 |
| At most 5 good stashes | `good_stash.py:38` | Owner, 16 Dec 2026 |
| Teammates out shown: 3 | `model.py:2305` | Owner, 16 Dec 2026 |
| Rookie bids the 90th percentile; All in never names an amount | `go_for_it.py:66` | Owner, 14 Dec 2026 |
