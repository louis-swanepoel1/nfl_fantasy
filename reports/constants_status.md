# Constants status: how each number was derived (27 Dec 2026)

Audit only: no code, switch or number changed. Replaces the status columns of `reports/constants_inventory.md` (stage
table rows 2-33, "Still CHOSEN or judgment", "Stage 1b additions") and `reports/redo_r6_sweep.md` §8, which are stale.
Owner, 22 Dec 2026: "Every metric and dimension we use needs to show how it was derived. If any was just chosen from
the start and continued with, a fable job should be executed to determine the most optimal values."

Sources read: every derivation report on `main` since 22 Dec, `reports/registry/*.jsonl`, `reports/owner_decisions.jsonl`
(cited as "OD n", its line number), `BACKLOG.md`, commit subjects, and the switches on `main` (`scripts/derived_r6.py`,
`derived_keyshare.py`, `derived_mategap.py`, every `DERIVED_*` / `*_TUNED` name, `data/*_switch.json`).

## 1. Summary

90 rows (a constant or one linked group, split where parts ended differently). **DERIVED-ON 21** (derived and live),
**DERIVED-OFF 7** (derived, held off by the owner or awaiting a rebuild), **MEASURED-STANDS 20** (measured, today's
value is the data's), **OWNER 6** (the owner's recorded call), **NEEDS-LOGGING 7** (5 of them now have their logging,
so they can be derived once rows accrue in 2027), **MOOT 4**, **NOT-DONE 25** rows (about 140 numbers) with no
derivation found. 25 of the NOT-DONE rows fold into 9 jobs (§3); the display gates need only an owner card. The
largest gaps: `OUT_NOW_P` (reaches model inputs), the Base model's calibration bins and side-fit season weights, the
K and DEF priors, and the QB stat-line modules. Stale lines in the inventory: `KEY_SHARE` / `MATE_SHARE` are measured
(`reports/research_key_share.md`); `REPL_RANK` stays 4 after its replay (rank 1 failed); the sim's derived settings
are `spread`, `lineup_dnp_factor` and `corr_scale`, not row 21's names; `own_model.DERIVED_QB` missed two
`FIELDS_VERSION` bumps it was meant to ride.

Note (27 Dec 2026, calib-season review): the counts above predate the calib-season job. Rows 14 and 16 left NOT-DONE (now DERIVED-OFF or MEASURED-STANDS per constant) and row 16b (the other season-share readers) was added as NOT-DONE; recount at the next status pass.
28 Dec 2026: Job 3 (K and DEF priors, `team_state`) ran. Its two NOT-DONE rows are split into eight (four DERIVED-OFF,
three MEASURED-STANDS, one NOT-DONE) and the counts above are updated; the sentence on jobs still counts Job 3.

## 2. Full table

Row = the inventory's stage row (1b = Stage 1b additions; R6 = the "Still CHOSEN" table or §8 only).

| Row | Constant(s) | Where | Class | Evidence | Note |
|---|---|---|---|---|---|
| 2 | `STARTER_W` (WR starter weight) | `blend_model.STARTER_W_POS` = () | DERIVED-OFF | `reports/redo_r4_base_priors.md` (5x, level); OD 33 "Fold into current rebuild" ("WR starter weight 5x stays off") | Costs WRs ranked 37+ |
| 3 | Line lean at RB/WR (`LEAN_*` form) | `blend_model.DERIVED_R1 = True` | DERIVED-ON | `reports/redo_r1_blend_leans.md`: flat Base share 0.30 + 0.10 × line; OD 24 "All four on" | Replaces the four `LEAN_*` values at RB/WR |
| 3 | `LEAN_CENTRE` 22, `LEAN_DEAD` 3, `LEAN_SPAN` 9, `LEAN_MAX` 0.5 at TE | `blend_model.py` (`LEAN_PARAMS_TUNED = False`) | MEASURED-STANDS | `reports/stage3_line_lean.md`; R1: TE picks no Base share | |
| 4 | `TAU` 48 → 30, `BLEND` 0.5 → 0.125, card draw through Week 12 | `league_sim.DERIVED_R3 = True` | DERIVED-ON | `reports/redo_r3_odds_keepers.md`; OD 28 "Switch on" | |
| 5 | `STREAM_GAIN` 1.5 → 1.875 | `waivers.DERIVED_R2` | DERIVED-ON | `reports/redo_r2_bars_rungs.md`; OD 25 "Switch all six on" | |
| 5 | `PIVOT_GAIN` 0.75 | `waivers.py` | MEASURED-STANDS | `reports/redo_r2_bars_rungs.md`: K 0.75 (same), DEF 0.375 fails | |
| 5 | `PIVOT_SHARE_CAP` 0.4 | `waivers.py` | OWNER | OD 10 "Own rule, may lose" (a K/DEF switch "capped at 40% of FAAB") | |
| 6 | `HI_LINE_IMPLIED` 25 | `blend_model.py` | MEASURED-STANDS | `reports/stage6_blend_cuts.md`; R1: derived 25 | |
| 6 | `HI_LINE_CLIP` 0.3 → 0.05 | `blend_model.DERIVED_R1` | DERIVED-ON | `reports/redo_r1_blend_leans.md`; OD 24 | |
| 6 | `QB_LEAN_DELTA` 0.08, `QB_LEAN_W` 0.5 | `blend_model.py` | MEASURED-STANDS | R1: derived 0.06 / 0.4 fail the sound path | |
| 6 | `LEVEL_SHIFT_EDGES`, `LEVEL_SHIFT_BAND_MIN`; 1b `LEVEL_SHIFT_MIN_SLOPE` | `blend_model.py` | MOOT | OD 17 "Switch off" (WR level shift off after its full check) | Re-open only if the shift returns |
| 6 | `RET_LEAN_FULL` 40 yd | `blend_model.py` | MOOT | `reports/stage6_blend_cuts.md`: no export serves the return lean | |
| 6 | `HI_LINE_MIN_ROWS` 100 | `blend_model.py` | NOT-DONE | Stage 6: guard, not searched | Job 7 |
| 7 | `MIN_GAIN` 0.5 (claim) with list bar 1.0 | `waivers.py` (`MIN_GAIN_TUNED = False`, `LIST_BAR`) | OWNER | OD 23 "List 1.0+, claim from 0.5"; measured in `reports/research_add_bar.md` | |
| 7 | `FA_EDGE` 0.5 → landing-chance rule | `waivers.DERIVED_R2` | DERIVED-ON | R2; OD 25 | |
| 7 | `SLOT_SWITCH_MIN` 0.5 | `model.py` | OWNER | OD 19 "Keep 0.5"; R6 derived 0 on a stand-in | Reshapes now logged (§4) |
| 7 | `KDEF_KEEP` 0.5 → 0 | `waivers.DERIVED_R2` | DERIVED-ON | R2; OD 25 | |
| 7 | `SWAP_MAX_COST` 1.0 | `model.SWAP_COST_TUNED = False` (2.0) | OWNER | OD 18 "Keep 1 point" | |
| 7 | `CLOSE` 0.9 (future, suggestions) | `future.py`, `suggestions.py` | MEASURED-STANDS | R2: 0.905 | |
| 7 | `SWAP_CLOSE` 0.85 → 0.9 | `waivers.DERIVED_R2` | DERIVED-ON | R2; OD 25 | |
| 7 | `with_without.MIN_GAP` 0.5, `stakes.LATER_MIN` 0.5 | `with_without.py`, `stakes.py` | NOT-DONE | Not in Stage 7's or R2's brief | Job 8 |
| 8 | `POSSIBLE_P` 0.25 → 0.35, keeper in-season spread c = 2 | `keepers.DERIVED_KPROJ`, `DERIVED_CARRY`, `DERIVED_R3` all True | DERIVED-ON | `reports/research_keeper_proj_bias.md`, `research_keeper_cut_recheck.md`, R3; OD 29, 30, 31 | `DERIVED_R3_CUT` (0.23) off: failed one leg |
| 8, 1b | Keeper stash bars `STASH_MIN_ADD` 0.5, `STASH_SUGGEST_ADD` 3.0, `CONTENDER_P` 0.25, `RELEVANT_PPG`, `ROOKIE_COMP_PICK` 100, `UNDRAFTED_PICK` 260, `MARKET_BOUNDS`, `MARKET_MIN_TRADES` | `keepers.py` | NOT-DONE | Stage 8 left them out; keeper cut recheck: `CONTENDER_P` "unchanged in meaning" | Job 6 |
| 1b | `DYN_CAP`, `DYN_MAX_AGE` | `keepers.py` | NOT-DONE | None | **Check:** CLAUDE.md says no dynasty rank (owner, 5 Dec 2026), yet `keepers.PROSPECT_EXTRA["WR"]` still lists `dyn_l`, `dyn_na`. If unfed it is MOOT; if fed, a rule conflict |
| 9 | `PLAYOFF_WEIGHT` 1.5 (rest of season, drop cost, trades) | `playoff_weight.TUNED = False` | DERIVED-OFF | `reports/stage9_playoff_weight.md` (0.97 flat, 1.9 × chance); OD 21 "Per-team weight" (off-season build), OD 22 "Flat now, log per-team" (`team_weight.MODE = "flat"` for bid weeks) | Per-team picks logged |
| 10 | `LADDER_Q` 0.75 (starts now) with hedge 0.35 | `bid_value.DERIVED_R2` (`LADDER_Q_HEDGE`) | DERIVED-ON | R2 (0.10); `reports/ladder_react.md`; OD 26, OD 27 "35th now, log, revisit" | Re-read after 4 graded weeks of 2027 |
| 10 | `NEED_Q` 0.90 → 0.75 | `bid_value.LADDER_TUNED = True` | DERIVED-ON | `reports/stage10_bid_ladder.md`; OD 20 "Switch to 75th" | |
| 10 | `NO_RUSH` 1.1 → 1.0; `go_for_it.BID_Q` 0.75 → 0.80 | `bid_value.DERIVED_R2` | DERIVED-ON | R2; OD 25 | |
| 10 | `go_for_it.CHASE_Q` 0.90 | `go_for_it.py` | MEASURED-STANDS | R2: 0.95 fails (z −4.9) | |
| 10 | `MIN_START_GAIN` 0.3, `SOON_P` 0.5, `SOON_GAIN` 1.0 | `bid_value.py` | MEASURED-STANDS | R2 (`SOON_*` thin: 2-6 bids change) | |
| 10 | `FUTURE_DISCOUNT` 0.5, `FUTURE_CAP` 0.25 | `bid_value.py` | NEEDS-LOGGING | Stage 10: 15 kept claims; the cap binds nowhere | Bids are logged; keeper claims start in 2027 |
| 10 | `MIN_CLAIMS` 8 | `bid_value.py` | MOOT | Stage 10: 69 class claims, never binds | |
| 1b | `FAAB_POINT` 0.39 | `waivers.py` | MEASURED-STANDS | `reports/stage10_bid_ladder.md` | |
| 11 | `SHRINK_K`, `PREV_W`, `PRIOR_PPG`, `PPC_PRIOR`/`PPT_PRIOR`, `COND_K`, `PART_N`, `COND_CORE_*` | `own_model.DERIVED_R4 = True` (`FIELDS_VERSION` 19+) | DERIVED-ON | `reports/redo_r4_base_priors.md`, `share_split_r4_rebuild.md`; OD 33, OD 34 (TE leaves out two) | Seven values moved, the rest stand |
| 11 | `LEVEL_K` 1, `FORM_HL` (1-4) | `own_model.py`, Blend stores | MEASURED-STANDS | R4 proxy: inert; `FORM_HL` derived 3 at a grid edge, not adopted | Real answer needs a store rebuild |
| 12, 1b | `qb_context` `SHRINK_DB`, `PRIOR`, `EPA_PRIOR`, `FORM_*`, `WINDOW`, `MIN_DROPBACKS`, `PREV_SEASON_WEIGHT`, `RECENT_TEAM_GAMES` | `qb_context.DERIVED = True` | DERIVED-ON | `reports/derive_qb_priors.md`; OD 43 "Test the rating as an input" | Moves the QB quality index only; as a model input it failed |
| 12 | `own_model` `QB_K` 8 → 6 (`QB_K_CR`, `QB_DECAY`, `QB_MAX_STARTS`, `QB_PRIOR_STARTS`, `QB_START_SHARE` stand; `QB_MIN_ATT` 15 held) | `own_model.DERIVED_QB = False` | DERIVED-OFF | `reports/derive_qb_priors.md`: "fold in at the next `FIELDS_VERSION` bump" | **Missed:** bumps to 20 and 21 shipped without it. Scored at 22 on three tree seeds (28 Dec 2026, `reports/calib_season_on.md` Step 3, `qbk6_alone`): served RB +0.000% (z +0.06; rows whose Base member moved z -1.01), TE -0.013% (z -1.21, 2024 z -4.35 on the seed mean, close-pair pick-right -0.25 points), WR -0.000% (z -0.01). The step 3 guard failed on it: stays OFF, to the owner |
| 13 | `SEASON_SHARE_BLEND` 0.75, `SHARE_WINDOW` 4 | `model.SHARE_SPLIT_TUNED = True`, `WR_CARRY_ON = True` | DERIVED-ON | `reports/research_share_split.md`, `research_share_games.md`, `wr_carryover_share.md`; OD 32, OD 74, OD 80 | |
| 13 | `SHARE_WEIGHTS` 4-3-2-1, `HEALTHY_FLOOR` 0.20, `HEALTHY_REL` 0.60, `PREV_SEASON_FACTOR` 0.5, `TEAM_WINDOW` 5, `ALLOWED_WINDOW` 5, `ALLOWED_K` 3, ±10% cap | `model.py`, `matrix.py` | NOT-DONE | Held in both share jobs (`research_share_games.md` line 408) | Job 5 |
| 14 | `CALIB_EDGES`, `CALIB_MIN` 30, `LAD_EPS` 0.25, `matrix.RIDGE` 1.0, `SNAP_DEFAULT` 0.6; `own_model.RIDGE` 1.0 | `own_model.py`, `matrix.py` | DERIVED-ON (`own_model.RIDGE` QB 1000, DEF 100; `matrix.RIDGE` QB 1000, K 10, DEF 3; 27 Dec 2026, `reports/calib_season_on.md` Step 1; `own_model.RIDGE` WR 3 on 28 Dec 2026 at FIELDS_VERSION 22, round 4 task 2: served WR level, seed mean of 3 a side -0.001% (z -0.15), pick-right +0.00 points, RB/TE exactly 0; Blend exports rebuilt); MEASURED-STANDS (`CALIB_EDGES`, `CALIB_MIN`, `LAD_EPS`, `SNAP_DEFAULT`, `own_model.RIDGE` RB/TE/K, `matrix.RIDGE` RB/WR/TE) | `reports/research_calib_season.md` (Part A, verdict table): QB ridge +0.24% (z 1.58, nested z 0.03), DEF +0.09% (z 1.46), WR +0.01% (z 0.22, pick-right z 2.58); one equal-count bin and CALIB_MIN 320 at QB lower the miss but sit at a grid edge with pick-right worse (z -2.1, -2.2); SNAP_DEFAULT per position thin | `scripts/derived_calib.py` `ON` per part: QB/DEF ridge and matrix.RIDGE on (owner, 27 Dec 2026; served QB +0.24% z 1.58, DEF +0.09% z 1.46, sound path, no season below z -2); WR 3 on (owner, 27 Dec 2026; FIELDS_VERSION 22, version-22 Blend exports in data/models, blend-train push needs the owner's OK); matrix.RIDGE is benchmark only |
| 15, 1b | `own_model` `K_DECAY` 0.7 → 0.45, `K_TEAM_GAMES` 16 → 6, `NQ_VET_STARTS` 16 → 1 | `scripts/derived_kdef.py` `ON = True` | DERIVED-ON (owner, 28 Dec 2026: "On, minus the two shaky ones (Recommended)") | `reports/research_kdef_priors.md` "Switch-on, minus two (28 Dec 2026)" (re-scored without SIGMA, DEF ridge 100: K -0.003%, z -0.07; DEF +0.075%, z +1.85; pick-right level; no season below z -2) | On at `FIELDS_VERSION` 22 (om_k_ppa, def_nq_late, def_nq_r1; no `data/training` pack stores them). At 22 the Blend exports on main (fitted at 21) are refused: RB/WR/TE serve own_model until version-22 exports land (step 3 did not ship; the rebuild at today's values and its push list: `reports/calib_season_blend_train_push.txt`, owner's OK). Expected realised gain: K 0, DEF +0.011% |
| 15 | `own_model` `K_SEASONS` 3, `K_SKILL_K` 20, `K_LONG_PRIOR` (2, 0.15), `K_TEAM_PRIOR` 8, `K_BUCKET_D` | `own_model.py` | MEASURED-STANDS | `reports/research_kdef_priors.md`, "K priors" | Flat curves: no value moves the served K number by more than about 0.03%. `K_PTS` is the league's setting, not a prior |
| 1b | `kdef.RECENT_WEEKS` 3 (derived 0) | `kdef.py` (out of `derived_kdef.DERIVED`) | OWNER-STANDS (28 Dec 2026: "On, minus the two shaky ones") | `reports/research_kdef_priors.md`, "kdef.RECENT_WEEKS" | Thin: 10 team-weeks, all 2017-18. Recommended out of `DERIVED` before any switch-on; log Sleeper's kicker rows in the ledger |
| 1b | `def_absences` `CLIP` → (0.925, 1.075), `K_SHRINK` att 340 → 680; `def_components` `TEAM_GAMES` 8 → 20, `OL_WINDOW` 4 → 10, `OL_MIN_PCT` 0.5 → 0.9, `RIDGE` 2 → 22.63, `K` × 5.657 | `scripts/derived_kdef.py` `ON = True` | DERIVED-ON (owner, 28 Dec 2026) | `reports/research_kdef_priors.md`, "DEF priors and absences" | Cards only (or no build at all); none moves its module's miss by more than about 0.05% |
| 1b | `def_absences` `DEF_GAMES` 8, `K_SHRINK` db 400; `def_components` `TEAM_SEASON_W`, `QB_SEASON_W`, `OL_MIN_GAMES`, `P_OFF_DEFAULT`, `PA_BANDWIDTH`; `def_rates` season weight 0.5, shrink 3 | `def_*.py` | MEASURED-STANDS | `reports/research_kdef_priors.md`, "DEF priors and absences" | `def_rates` shrink: the data reads 32 (z +12) but no build reads it and 2026 is not cached |
| 1b | `def_absences` `P_OFF_DEFAULT` 0.85, `SEASON_WEIGHT`, `MIN_BACK_GAMES`, `KEY_RUSH` / `KEY_COV`; `def_components` `K` entry by entry | `def_absences.py`, `def_components.py` | NOT-DONE | `reports/research_kdef_priors.md`, "Not done, limits" (`P_OFF_DEFAULT`: the walk lands on the grid's edge twice) | Cards only; a small follow-up |
| 1b | `team_state` `SIGMA` 13 (derived 10) | `team_state.py` (out of `derived_kdef.DERIVED`) | OWNER-STANDS (28 Dec 2026: "On, minus the two shaky ones") | `reports/research_kdef_priors.md`, "Team state" (win-probability log loss +0.37%, z +1.72) | Recommended out of `DERIVED` before any switch-on: the playoff odds it feeds are worse at 10 (z -1.28; Week 13 on z -2.04) and its DEF gain is 9 rows. Derive with `TAU` on the playoff odds |
| 1b | `team_state` `HFA` 2.0, `LAMBDA` 1.5, `PRIOR_KEEP` 0.7, `MARGIN_CAP` 21, `TAU_EARLY` 4 | `team_state.py` | MEASURED-STANDS | `reports/research_kdef_priors.md`, "Team state" | Each nested pick fails the bar; they move no served number. Not in this row and never nested: `BLEND` 0.7 (fitted once on 2021-23, in sample), `TAU` 3.5 (no surviving fit) |
| 16 | `SEASON_SHARE` [0.50, 0.20, ...] in side fits | `sim.py`, `keepers.py`, `def_absences.py` | DERIVED-ON for the card range only (`sim.fit(ranges=True)`: d 0.9, w = 0.9^b; owner, 28 Dec 2026: "Ranges only (Recommended)"); the odds fit (`data/sim_params.json`) and `corr_fit` keep today's table; MEASURED-STANDS (keepers: thin, registered rows not scoreable offline; def_absences: not read by the registered loss) | `reports/research_calib_season.md` (Part B): sim mean pinball +0.19% (z 4.72). `reports/calib_season_on.md` Step 2: on for both, win-odds Brier z -2.06 (stop). Round 3 step 2b (registry `calib_season_r3_20261228.jsonl`): card range walk-forward 2022-26, p10/p90 pinball +0.21% (z +1.81), top-projected rows +0.61% (z +3.74), no season below -2 (worst 2023 z -0.95), sound path; `data/sim_params.json` refit once at today's QB/DEF shrink with today's shares: win-odds Brier z +2.04 against the committed file (no season below -2) | `scripts/derived_calib.py` `sim.RANGE_SEASON_SHARE` ON; `data/range_params.json` refit (arm C) and `data/sim_params.json` refit committed; `data/range_spread.json` and `data/sim_params_tuned.json` as on main (the re-derived WR 0.95 / TE 0.975 scored worse on the card walk-forward, z -3.61: the owner decides; the odds spread not re-tuned on the refitted table) |
| 16b | `model.season_share` / own `SEASON_SHARE` copies in other readers: `kdef`, `features`, `model` (wls, points per touch), `bid_value`, `fit_script_adj`, `def_components.DATA_POLICY`, `returns`/`returns_fit`, `waivers`, `sim_fit.corr_fit` | those modules | NOT-DONE | `reports/research_calib_season.md` Part B lists each with the loss it would need (K/DEF MAE, Base MAE on rebuilt rows, winning-bid error, Brier, win-odds Brier for corr_fit) | Not scored in job 2 |
| — | Past-season weight 0.7 (data policy) | `model` ramp | MEASURED-STANDS | `reports/season_weighting.md`: about 0.75 at RB/WR, 0.7 inside | Not an inventory row; listed for completeness |
| 17 | `TRIG_JUMP` 1.25, `TRIG_RATIO`, `TRIG_MIN_*` | `blend_model.py` | NOT-DONE | R6 called it moot (pooled weight about 0), but R1 switched the WR QB-change trigger weight to 0.5 (on), so the gates are read there | Job 8 |
| 18 | Claim risk with no history 0.25 | `stakes.py` | MEASURED-STANDS | `reports/redo_r6_sweep.md` §6: 0.26 | |
| 18 | `HOT_ADDS`, the 0.6 branch, `MIN_HELP` 0.005, `LATER_ROS_MIN` 0.05, the 3-point swing | `stakes.py` | NEEDS-LOGGING | R6 §9 (claim risk row) | Logging exists (§4) |
| 19 | `good_stash.INHERIT` 0.7 → RB 0.99 / WR 0.64 / TE 0.33 | `derived_r6.ON` | DERIVED-ON | `reports/redo_r6_sweep.md` §4; OD 37 | Display only |
| 19 | `USAGE_RATIO` 2.0, `USAGE_MARGIN` 6 | `good_stash.py` | NEEDS-LOGGING | R6 §9 (good stashes) | Logging exists (§4) |
| 20 | `delivery` `PRIOR` 3000, `STARTER_SNAP`, `RETURN_GAMES` 3, `MIN_LEVEL` 3.0, `MIN_P_PLAY` 0.5 | `delivery.py` | NOT-DONE | None | Job 7 |
| 21 | Sim `spread` per position, `lineup_dnp_factor` 0.23, `corr_scale` 1.0; card range spread | `data/sim_tune_switch.json`, `data/range_spread_switch.json` (both on) | DERIVED-ON | `reports/sim_tune_clean.md`, `card_range_spread.md`, `sim_params_refit.md`; OD 42, OD 52 | Not the row-21 names below |
| 21 | `MIN_BUCKET` 60, `CORR_SHRINK_N` 100, `PROJ_FLOOR` 1.0, `EXPECTED_P` 0.9, `FA_POOL_PER_POS` 4, `MAX_UNPROJECTED` 2, `SETTLED` 0.995, `N_SIMS` 300 | `sim.py`, `league_sim.py`, `bid_value.py` | NOT-DONE | No report names them | Job 7 |
| 22 | `QB_WEEK_CLIP` (0.75, 1.30), `NEUTRAL_IMPLIED` 22, `NEUTRAL_TOTAL` 44, weather default 8 mph / 55°F | `model.py`, `later_weeks.py`, `game_wx.py` | NOT-DONE | None (the line estimate, `reports/line_estimate_live.md`, replaced the unposted-week line for K, DEF and volume, not the neutral game) | Job 7 |
| R6 | `NEXT_WEIGHT` 0.5 | `later_weeks.py` (`DERIVED_NEXT = False`) | MEASURED-STANDS | `reports/derive_next_weight.md` (pooled optimum 0.50); `later_weeks_blend_recheck.md`: 0.5 is the Blend's answer | Later weeks' flat Base share (RB/WR) is on: OD 56 |
| 23 | `REPL_RANK` 4 (RB/WR/TE, K/DEF) | `derived_r6` (not in `ON`) | MEASURED-STANDS | R6 derived 1; OD 35 "Replay first, then on"; the replay failed (BACKLOG "Drop-floor replay", 23 Dec; `reports/repl_rank_replay.md` is on `claude/repl-rank-replay`, not on `main`) | Open: K at rank 3 (+0.7 a season), low value; QB needs logging (§4) |
| 23 | `RISING` 1.15, `STASH_MIN_PLAYOFF` 0.3, `STREAM_CHAIN` 3, `NEIGHBOURS` 12 | `waivers.py` | NOT-DONE | R6: "owner's call" for the last three; no answer recorded | Job 8 |
| 1b | `STASH_GAIN_1` 3.0, `STASH_GAIN_2` 6.0 | `waivers.py` | DERIVED-ON | `reports/research_stash_next_week.md`; OD 46 "Build with 3.0 / 6.0" | |
| 1b | `LIST_BAR` 1.0 | `waivers.py` | OWNER | OD 23 | |
| 24 | `IN_DOUBT_P` 0.95 (RB/WR/TE/K) | `status.py`; `derived_r6` `PLAY_CALIB_CUTS` | MEASURED-STANDS | `reports/availability_cuts.md`, re-derived on the recalibrated chance (stays 0.95); OD 38-40 | |
| 24 | QB in-doubt cut 0.95 → 0.83 | `derived_r6` `QB_IN_DOUBT_P` (on) | DERIVED-ON | `reports/qb_in_doubt_cut.md`; OD 54 | |
| 24 | `SLIGHT_MISS` 0.10 → 0.70 (RB/WR/TE) | `derived_r6` `PLAY_CALIB_CUTS` (on) | DERIVED-ON | `reports/availability_cuts.md`, `play_chance_calib.md`; OD 40 | QB and K keep 0.10 |
| 24 | `SUB_SOUND_P` 0.5, `coming.P_BACK_AVAILABLE` 0.5 | `status.py`, `coming.py` | MEASURED-STANDS | `reports/availability_cuts.md` (0.60 same rule on all but 1 row; 0.50) | |
| 24 | `OUT_NOW_P` 0.5, `SURE_OUT` 0.005 | `status.py`, `coming.py` | MEASURED-STANDS (OUT_NOW_P); MOOT (SURE_OUT) | `reports/research_out_now.md` (27 Dec): registered walk z -0.88, 0.5 stands; no chance between 0 and 0.109 is ever served | Job 1 done |
| 25 | `KEY_SHARE` 20% / 40%, `MATE_SHARE` 15% / 30% (also `go_for_it.KEY_SHARE`, `HEIR_SHARE` 0.40) | `spikes.py`, `go_for_it.py` | MEASURED-STANDS | `reports/research_key_share.md` round 2: WR/TE refuse change; RB 0.5 passes on noise (z 0.05, 0.49), in `derived_keyshare.py` with `ON` empty, nothing reads it | Inventory line is stale |
| 25 | `SHARE_STEP`, `SNAP_STEP` 0.15, `TREND_MIN` 1000, `own_model.TREND`, `returns.LEAD`/`INFLATED`/`WINDOW` 4, `KAL_RATIOS`, `KAL_SEASON`, `OBS_VAR` | `spikes.py`, `go_for_it.py`, `blend_model.py`, `own_model.py`, `returns.py` | NOT-DONE | No report names them | Job 4 |
| 26, 1b | Blend in-fit: `VET_YEARS` 6, `RAIN_X_MM`, light penalty, tree `learning_rate`, `STACK_ROWS`, `STACK_MIN`, `SHIFT_MIN`, `W15_MPH`, `STARTER_TOP` 24, `RAIN_X_PENALTY` | `blend_model.py`, `train_blend.py`, `own_model.py` | NOT-DONE | None | Job 9 |
| 1b | `MATE_OUT_MIN_ROWS`, `MATE_OUT_CLIP`, `RAIN_MM`, `RAIN_CLIP` | `blend_model.py` | MOOT | Layers off: OD 12 (mate-out lift off), OD 8 (rain layer off) | |
| 27 | Blend guards (`MIN_SHARE`, `GUARD_*`, `COL_*`, `COVERAGE_MIN`, `MAX_MISSED_FITS`, `GUARD_SD`, ...) | `blend_live.py`, `blend_model.py`, `train_blend.py` | NEEDS-LOGGING | R6 §9: "each guard's value every build" | **Not logged yet.** Next week's output band is derived (`data/next_week_band.json`, `reports/next_week_wr_on.md`) |
| 28 | Rule 3 noise: `NOISE_WEIGHT` 0.5, `BIG_PASS_GAME` 45, `RB_CORE_SHARE`, `RANK_RATIO`, `RB_INFLATED_JUMP`, `CORE_MIN_GAMES`, `BIG_FAVOURITE` 7 | `model.py` | NOT-DONE | Case study only (`reports/research_noise_by_usage.md`, before Stage 1) | Job 5 |
| 29 | `go_for_it.MIN_LEFT` 3, `WORKLOAD_SNAP` | `go_for_it.py` | NOT-DONE | None | Job 8 |
| 30, 1b | Trade fairness (`TOL_*`, `CHART_*`, `EVEN_*`, `SIZE_PENALTY`, `PICK_FAIR`, `COUNTER_*`, `FAAB_MAX_ASK`, ...), `SELL_KEEP_MAX`, `MIN_CAL_TRADES`, `PLAYOFF_NOTE`, `KEEPER_NOTE` | `trades.py`, `trade_tools.py` | NEEDS-LOGGING | R6 §9 (trades) | **Not logged yet**: no offer or league-trade valuation in the ledger |
| 1b | `SELL_ODDS` 0.10 | `trades.py` | DERIVED-ON | `reports/research_sell_when_out.md` (under 10% clear); OD 47 "Yes, under 10%" | |
| 31, 1b | Display gates (`TONE_PCT`, `VAC_MIN_SHARE`, `RET_*`, `MAX_GAMES`, list lengths, `wrap_live` `HURT_SHARE`/`NEAR_MISS`/..., `fa_check.LOWER_BY`, `REGULAR_LAST4`) | `display.py`, `matrix.py`, `ret_note.py`, `caller_changes.py`, `wrap_live.py`, `fa_check.py` | NOT-DONE | Inventory and R6: taste, the owner's call; no answer recorded | No job: one owner card |
| 1b | `wrap.SE_GATE` 2.0, `MIN_GAIN_PCT` 0.5 | `wrap.py` | OWNER | Mirror the adoption bars (CLAUDE.md "How a change is adopted", the owner's paths) | Not in `owner_decisions.jsonl` (it starts 5 Dec) |
| 32 | `FULL_GAIN` 2.0 → 112 at RB/WR/TE | `derived_r6.ON` | DERIVED-ON | R6 §2; OD 36 | |
| 32 | `FULL_GAIN` at QB 2.0, `H2H_SHARE_MEDIAN` 0.5 | `block_value.py` | NEEDS-LOGGING | R6 §9 (block moves) | Logging exists (§4) |
| 32 | `MIN_NET` 0.5 | `block_value.py` | NOT-DONE | R6: judgment | Job 8 |
| 33 | `GAME_LENGTH` 4 h | `gameclock.py` | MEASURED-STANDS | R6 §5 | |
| R6 | `CONTEST_FALLBACK` 0.25 | `waivers.py` | NOT-DONE | R6: "owner's call"; no answer recorded | Job 8 |
| R6 | `FA_COVER_SHARE` 0.32 | `sim.py` | NEEDS-LOGGING | R6 §9 (free-agent cover), 16 of 50 | Logging exists (§4) |
| 1b | `qb_proj` (`K_ATT`, `K_GAMES`, `K_DEF`, `DEF_EXP`, `TD_IMPLIED_EXP`, `PRIOR_DB`, `SEASON_WEIGHT`, `CAL_SEASONS`, `QB_GAMES`), `qb_rush` (`K_RUN_GAMES`, `K_SCR_DB`, `K_YPC`, `K_GL_SHARE`, `K_TEAM_GL`, `K_40`) | `qb_proj.py`, `qb_rush.py` | DERIVED-ON (owner, 28 Dec 2026: "Switch on all six"): `K_GAMES` 3, `K_DEF` 12800, `CAL_SEASONS` 8, `SEASON_WEIGHT` d 3, `K_SCR_DB` 12 (`derived_qbstat.ON`; `K_SCR_DB` with a 2026 season-guard entry); MEASURED-STANDS: `K_ATT`, `DEF_EXP`, `TD_IMPLIED_EXP`, `PRIOR_DB`, `QB_GAMES`, `K_RUN_GAMES`, `K_YPC`, `K_GL_SHARE`, `K_TEAM_GL`, `K_40` | `reports/research_qb_statline.md`; registry `reports/registry/qb_statline_20261228.jsonl` (joint primary passes the sound path, no measured gain, z -0.44); re-scored on the calib branch's Base QB (`reports/registry/calib_season_r4_20261228.jsonl`, `served_qb_joint_nested_on_branch`: sound path, z -0.44) | Job 4b (QB) done 28 Dec 2026; on in calib-season round 4, task 1 (FIELDS_VERSION 22, 2020-25 packs repacked, `data/season_guard.json` `qb_rush_k_scr_db`) |
| 1b | `qb_quality` (`SEASON_DECAY`, `OPP_SHRINK`, `PPT_EFFECT`, `TEAM_TGT_SLOPE`, `MIN_DB`), `qb_avail` (`K_CELL`, `K_STATUS`, `BLOWOUT`) | `qb_quality.py`, `qb_avail.py` | DERIVED-ON (owner, 28 Dec 2026: "Switch on all six"): `PPT_EFFECT` 1.0 (display only, `derived_qbstat.ON`); MEASURED-STANDS: `SEASON_DECAY`, `OPP_SHRINK`, `MIN_DB`, `TEAM_TGT_SLOPE`, `K_CELL`, `K_STATUS`, `BLOWOUT` | `reports/research_qb_statline.md`; registry as above | Job 4b done 28 Dec 2026; the Blend-input constants all stand: no blend-train rebuild |
| 1b | `own_model` `USAGE_HL` RB/TE 6, `LEVEL_PPO_PRIOR`, `LEVEL_TOP`, `BRK_K` 60 (`PE_PAST_W` off) | `own_model.py` | NOT-DONE | Not in R4's grids | Job 5 |
| 1b | `PRACTICE_LINE_LAG` 16 h, `REPORT_WINDOW_ET`, `FINAL_REPORT_LEAD` 24 h, `HORIZON` 8 | `model.py`, `returns.py` | NOT-DONE | None (clock facts, checkable) | Job 7 |

Counts by class (84 rows): DERIVED-ON 23, DERIVED-OFF 3, MEASURED-STANDS 17, OWNER 6, NEEDS-LOGGING 7, MOOT 4,
NOT-DONE 24 (the display-gates row has no job; the rest fold into the 9 jobs below). Row 14 counts as DERIVED-ON (its WR part moved from DERIVED-OFF to DERIVED-ON on 28 Dec 2026, round 4 task 2; no count changes).

## 3. NOT-DONE, ranked (impact × how replayable), grouped into jobs

| Rank | Job | Constants | Moves | Replayable | Proposed derivation | Size |
|---|---|---|---|---|---|---|
| 1 | Teammate-out cut | `OUT_NOW_P`, `SURE_OUT` | Who counts as out for a teammate's role (rule 3, vacated usage: Base inputs), coming-weeks needs | Yes: reports 2020+, walk-forward chances | MAE on teammates' rows by cut, Base refit; calibration of "out" for `SURE_OUT` | M |
| 2 | Base calibration and side-fit seasons | `CALIB_EDGES`, `CALIB_MIN`, `LAD_EPS`, `RIDGE`, `SNAP_DEFAULT`; `SEASON_SHARE` | done (27 Dec 2026): `reports/research_calib_season.md`; own_model.RIDGE QB/WR/DEF, matrix.RIDGE QB/K/DEF and sim.fit's season weights derived and wired OFF (`scripts/derived_calib.py`); the rest stand | - | - | - |
| 3 | K and DEF priors | **Done 28 Dec 2026** (`reports/research_kdef_priors.md`): 36 constants measured, 12 wired off behind `scripts/derived_kdef.py`, the rest stand | K and DEF numbers, so streams and their bids | Done | Left: the owner's word on the switch (two entries recommended out first); `SIGMA` with `TAU` and `BLEND` on the playoff odds; the `def_absences` leftovers | S |
| 4 | QB stat-line modules | `qb_proj`, `qb_rush`, `qb_quality`, `qb_avail`; fold `DERIVED_QB` (QB_K 6) into the next bump | done (28 Dec 2026): `reports/research_qb_statline.md`; 6 of 23 derived and wired (`scripts/derived_qbstat.py`), ON since calib-season round 4, task 1 (owner, 28 Dec 2026: "Switch on all six"), 17 stand | - | - | - |
| 5 | Key-role remainder | `SHARE_STEP`, `SNAP_STEP`, `TREND_MIN`, `TREND`, `returns.LEAD`/`INFLATED`/`WINDOW`, `KAL_*` | Triggers, gambles, return curves | Yes (key-share frame exists) | Lift and MAE on the targeted rows, nested walk-forward | M |
| 6 | Keeper stash bars | Row 8 rest, `CONTENDER_P`, `RELEVANT_PPG`, rookie and market values | Which stashes show; keeper verdicts in August 2027 (dated) | Partly: 3 keeper seasons | Realised keeper value against the bar on the keeper replay (`kprep`) | S |
| 7 | Later weeks, ranges and clocks | Rows 20, 21 (names), 22; clock facts; `HI_LINE_MIN_ROWS` | Later-week discounts, card ranges, odds, a QB's later weeks | Yes: `research_delivery.py`, `sim_fit.py`, `research_ranges.py` | Delivered ÷ published by state; p10-p90 coverage and Brier; later-week MAE; clock facts as a share check | S each, M together |
| 8 | Small decision bars | `with_without.MIN_GAP`, `stakes.LATER_MIN`, `RISING`, `STASH_MIN_PLAYOFF`, `STREAM_CHAIN`, `NEIGHBOURS`, `CONTEST_FALLBACK`, `MIN_NET`, `MIN_LEFT`, `WORKLOAD_SNAP`, `TRIG_*` | A few rows and labels | Partly | Pick-right and realised gain by bar (Stage 7 frames); the rest an owner card | S |
| 9 | Base and Blend input shapes | Rule 1 share recipe rest, rule 3 noise, `USAGE_HL`, `LEVEL_PPO_PRIOR`, `LEVEL_TOP`, `BRK_K`; Blend in-fit (row 26) | Every RB/WR/TE number a little (measured low so far) | Yes, but each needs a `FIELDS_VERSION` bump and a `blend-train` rebuild | Batch with the next rebuild, R4-style cells | M-L |

Display gates (row 31): no measurable objective; one owner card ("keep as shown") would close them.

## 4. NEEDS-LOGGING rows whose logging now exists

Derivation logging round 2 (PR 126, commit 3344b524, 23 Dec 2026; `scripts/ledger_wide.py` "derive",
`ledger.DERIVE_CHANGES` = opp, starters, adds, floor, stash; `DERIVE_KEYED` = gains, trend; plus reshapes,
no-cover starters, realised points, bids per run, per-team weights) now records:

| Row | Constants | Logged since 23 Dec | Derivable when |
|---|---|---|---|
| 18 | `HOT_ADDS`, the 0.6 branch, `MIN_HELP`, `LATER_ROS_MIN`, 3-point swing | Trending adds of shown free agents, league adds per run | A season of runs (2027); 2026 adds about 2 weeks |
| 19 | `USAGE_RATIO`, `USAGE_MARGIN` | Good stashes' usage check | When enough leads sit (2027) |
| 32 | `FULL_GAIN` at QB, `H2H_SHARE_MEDIAN` | Every board's drops, each team's gain, this week's opponent | 2027 |
| R6 | `FA_COVER_SHARE` | No-cover starters, league adds and starters | Beyond 50 cases (2027) |
| 7 (OWNER) | `SLOT_SWITCH_MIN` | Each reshape weighed, kept or skipped | Re-derive on the real quantity, then an owner card |
| 23 (QB) | `REPL_RANK` at QB | Each build's floor by position | 2027 |
| 10 | `FUTURE_DISCOUNT`, `FUTURE_CAP` | Every bid per waiver run (bidder, bid, winning and losing bids) | Keeper-driven claims start with keepers in 2027 |

Still not logged: Blend guard values every build (row 27) and trade offers and league trades with our values (row
30). An Opus logging job (S) would add both.
