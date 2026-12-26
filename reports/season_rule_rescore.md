# Season rule: past verdicts re-scored (24 Dec 2026, round 2; 25 Dec 2026, round 3)

## Round 3: adopt with guard (25 Dec 2026): every verdict that changed

Rule `season-guard-r3-2026-12-25` (`protocol.season_guard`; `reports/one_season_blocks.md` section 2): one season clearly worse (z < -2) is remembered by a season guard, not a veto; two or more block, and so does the latest complete season with a measured cause (no recorded verdict named a cause subset before scoring, so that clause blocks none here). Pre-registered in `reports/registry/adopt_and_guard_20261225.jsonl` (primary `rule_as_written_flips_four`). Compared with round 2's saved file (commit 11de1c79) on the same set: 141 registry decisions, 19 own-model switch tables, 25 hurt-family rows.

**Acceptance: PASS.** Flips to adopt-with-guard: 4 (registered: 4); the other way: 0; newly blocked: 0.

| Verdict | Kind | Before | After | Season remembered (z) | Miss size pooled z | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Rule 1 share split by games played, served number / split (RB) | registry | reverse_flip | holds | 2025 (-2.10) | -1.12 | -0.16 | -0.64 | -0.93 | +0.37 | -2.10 | +0.90 |
| wr_input_recent_targets / xtgt_l4 (all) | registry | reverse_flip | holds | 2022 (-2.43) | -1.00 | +0.11 | -2.43 | -0.03 | -0.08 | +0.75 | +0.01 |
| reports/own_model.json tables.own_model_vs_live QB | switch | False | True | 2023 (-2.04) | +0.17 | +1.10 | +2.43 | -2.04 | -1.09 | +1.02 | -0.79 |
| week pos QB | returns | False | True | 2025 (-2.57) | +1.37 (Brier) | +0.82 | +0.50 | +1.26 | +1.88 | -2.57 | -0.24 |

Registry rows added since round 2 (not in the registered set, reported only): 43; with a guard: 0.


Owner, 24 Dec 2026: "2026 should not be the final call every time"; "Equal season, veto only if clearly worse"; past verdicts: "Re-score, then ask me". This is the re-score. **Nothing is switched on or off, no data file is rewritten and no saved registry line is changed.** Rule `season-guard-r3-2026-12-25`. Round 1 was registered in `reports/registry/season_rule_20261224.jsonl` (primary `season_equal_block_z2`; its verdicts are in `reports/registry/season_rule_rescore.jsonl`, kept as written). Round 2 was registered before this re-score in `reports/registry/season_rule_r2_20261224.jsonl` (primary `sound_block_only_one_season_check`; its results are appended there). Scripts `scripts/dev/seasonrule/rescore.py` and `others.py`; rows `reports/season_rule_rescore.json`.

## Round 2: what changed and why

The chief of staff's review of round 1 found the brief wrong on one point: the owner's sound-and-not-harmful path (27 Nov: "If our data makes sense but doesn't approve our rating, it should still be included") is meant to be the looser path, and round 1 had given it the 4-of-6 season count. Round 2 takes the count off the sound path (pooled z at least -1, targeted rows z at least -1, no season below -2), keeps it on the 2-SE and small-win paths, and puts the own-model switch and the hurt-family verdicts on the same season check.

- **Past verdicts, flips: 3, the same 3 as round 1.** Miss size (MAE vs actual points) and pick-right for each:
  - later_r1_flat / flat_030_rbwr (both legs): mean leg, rest-of-season sums 9.424 to 9.336, +0.88% (z 7.0); median leg, weekly 4.7799 to 4.7633, +0.32% (z 6.0); pick-right on close pairs: mean leg +2.50 points (z 6.3); median leg +2.29 points (z 5.6).
  - triggered_recency / grid pick 2021-25 per position (TE): TE -0.01% (z -0.3); moved rows z -0.3; pick-right on close pairs: not saved.
  - share_denominator / part_n4: served WR number -0.00% (z -0.2); targeted rows z +0.3; pick-right on close pairs: not saved.
- **Undetermined: 1**, the same as round 1 (PART_N / PART_N: derived per position, by cell (by_position.TE)).
- **Reverse flips: 0** (round 1: 3): .
- **Expectation registered in advance:** triggered recency at WR is no longer a reverse flip: **confirmed**. It is now 'not re-checkable': its registry line kept only the count (3 of 6 won or tied) and 2026 (z +2.05), so whether one of the three past seasons under z -1 is also under -2 cannot be read from it. By season the report kept the gain only (-0.00% / -0.06% / -0.10% / +0.09% / -0.05% / +0.08% of the error), not the z. Miss size pooled -0.01% (z -0.4); pick-right not saved. Every remaining reverse flip is a season below z -2: **confirmed**.
- **Row by row against round 1** (267 rows then, 326 now): est_routes.jsonl | route_share_jump | om_b_rte_jump_add | TE.verdict: None -> reverse_undetermined; est_routes.jsonl | route_share_jump | om_b_rte_jump_add | WR.verdict: None -> reverse_undetermined; final_confirmed.jsonl | Confirmed final: a game is 'final' only when a feed confirms it is over, and the gate's final-whistle window stays open for an unconfirmed final | confirmed_after_clock | : None -> no_decision; final_followup.jsonl | Final follow-up: a post-game build when the feed never says complete, per-game final status on a shared kickoff, and one page rule for an unconfirmed game | waitout_pergame_pageclock | all: None -> reverse_undetermined; key_share.jsonl | key_share_cut | nested_net_lift | RB.verdict: None -> reverse_undetermined; key_share.jsonl | key_share_cut | nested_net_lift | REC.verdict: None -> reverse_undetermined; key_share.jsonl | key_share_cut_r2 | nested_mean_net_lift | RB: None -> holds; key_share.jsonl | key_share_cut_r2 | nested_mean_net_lift | REC: None -> not_candidate; key_share.jsonl | mate_share_cut | nested_net_lift | RB.verdict: None -> reverse_undetermined; key_share.jsonl | mate_share_cut | nested_net_lift | REC.verdict: None -> reverse_undetermined; key_share.jsonl | mate_share_cut_r2 | nested_mean_net_lift | RB: None -> holds; key_share.jsonl | mate_share_cut_r2 | nested_mean_net_lift | REC: None -> not_candidate; mate_gap.jsonl | mate_gap_lean | nested_w | : None -> no_decision; mate_out_list.jsonl | mate_out_beat_rate | served_top3 | : None -> no_decision; mix_rewalk.jsonl | mix_rewalk_ALL | served_mix_p_play | ALL: None -> holds; mix_rewalk.jsonl | mix_rewalk_RB | served_mix_p_play | RB: None -> holds; mix_rewalk.jsonl | mix_rewalk_TE | served_mix_p_play | TE: None -> holds; mix_rewalk.jsonl | mix_rewalk_WR | served_mix_p_play | WR: None -> holds; mix_rewalk.jsonl | wr_share_window_12_base | base_12_vs_4 | WR: None -> not_candidate; mix_rewalk.jsonl | wr_share_window_12_served | served_12_vs_4 | : None -> no_decision; one_season_blocks.jsonl | one_season_blocks | adopt_and_guard_single_season | : None -> no_decision; page_trim_20261224.jsonl | page_kiss_1224 | kiss_round2 | : None -> no_decision; page_trim_20261224.jsonl | page_kiss_r3_1224 | kiss_round3 | : None -> no_decision; page_trim_20261224.jsonl | page_trim_1224 | once_and_no_future_block | : None -> no_decision; qb_checkdowns.jsonl | qb_checkdowns | shift_all | all: None -> reverse_undetermined; qb_checkdowns_floor.jsonl | qb_checkdowns_floor | floor_shift | all: None -> reverse_undetermined; qb_later_on_20261224.jsonl | qb_later_on | switch_on_as_approved | : None -> no_decision; qb_later_on_r2_20261224.jsonl | qb_later_on_r2 | switch_on_rbwr_as_approved | c1_frame.verdict: None -> reverse_undetermined; rb_checkdowns.jsonl | rb_checkdowns | newqb4_xtgt_served | all: None -> no_decision; rb_first_game.jsonl | rb_first_game_live | live_net_median_k20 | : None -> no_decision; rb_first_game.jsonl | rb_first_game_shift | net_median_k20 | : None -> no_decision; rb_split_on_20261225.jsonl | rb_split_on | H_to_HRB_seed1 | RB: None -> holds; season_guard_20261225.jsonl | season_guard | monitor_z-2_N6_FG_seed1 | all: None -> not_candidate; season_guard_arm_20261225.jsonl | season_guard_arm | eval_parity_FG | : None -> no_decision; season_guard_build_20261225.jsonl | season_guard_build | parity_FG_seed1 | : None -> no_decision; season_guard_integrate_20261225.jsonl | season_guard_integrate | integrated_parity_Hoff20_HRB | : None -> no_decision; season_rescore_gaps.jsonl | card_range_spread/card_range_spread_DEF/all | derived_vs_1.0 | DEF: None -> holds; season_rescore_gaps.jsonl | card_range_spread/card_range_spread_K/all | derived_vs_1.0 | K: None -> holds; season_rescore_gaps.jsonl | card_range_spread/card_range_spread_QB/all | derived_vs_1.0 | QB: None -> holds; season_rescore_gaps.jsonl | card_range_spread/card_range_spread_RB/all | derived_vs_1.0 | RB: None -> holds; season_rescore_gaps.jsonl | card_range_spread/card_range_spread_WR/all | derived_vs_1.0 | WR: None -> holds; season_rescore_gaps.jsonl | hurt_this_week/hurt_this_week_concussion/all | family_game0_served_concussion | all: None -> holds; season_rescore_gaps.jsonl | hurt_this_week/hurt_this_week_table/all | family_game0_as_served_table | all: None -> holds; season_rescore_gaps.jsonl | qb_in_doubt_cut/qb_in_doubt_cut/adoption | qb_nested | all: None -> holds; season_rescore_gaps.jsonl | rb_triggered_recency_rescore | rb_w010_on_vs_off | RB: None -> holds; season_rescore_gaps.jsonl | redo_r4_base_priors/COND_CORE/by_position.WR | COND_CORE: derived per position, by cell | WR: None -> holds; season_rescore_gaps.jsonl | redo_r4_base_priors/COND_K/by_position.WR | COND_K: derived per position, by cell | WR: None -> holds; season_rescore_gaps.jsonl | redo_r4_base_priors/PART_N/by_position.WR | PART_N: derived per position, by cell | WR: None -> not_candidate; season_rescore_gaps.jsonl | redo_r4_base_priors/PPC_PPT/by_position.RB | PPC_PPT: derived per position, by cell | RB: None -> holds; season_rescore_gaps.jsonl | redo_r4_base_priors/PREV_W/by_position.RB | PREV_W: derived per position, by cell | RB: None -> holds; season_rescore_gaps.jsonl | rz_window_20261215/rz_window/RB | zero_fill | all: None -> holds; season_rescore_gaps.jsonl | rz_window_20261215/rz_window/TE | zero_fill | all: None -> holds; season_rescore_gaps.jsonl | te_part_n_rescore | te_part_n_2_vs_4 | TE: None -> holds; season_rescore_gaps.jsonl | te_triggered_recency_rescore | te_w010_on_vs_off | TE: None -> holds; season_rescore_gaps.jsonl | teammate_doubt/mix/ALL | mix_p_play | all: None -> not_candidate; season_rescore_gaps.jsonl | teammate_doubt/mix/RB | mix_p_play | all: None -> not_candidate; season_rescore_gaps.jsonl | teammate_doubt/mix/WR | mix_p_play | all: None -> holds; season_rescore_gaps.jsonl | wr_triggered_recency_rescore | wr_w010_on_vs_off | WR: None -> holds; share_split_r4_rebuild_20261223.jsonl | Rule 1 share split by games played, served number | split | RB: reverse_flip -> holds; stale_final.jsonl | Stale final scores: a score is Final only when the build saw the game final, and every game slot gets a post-game build | build_final_only | : None -> no_decision; triggered_recency_20261216.jsonl | triggered_recency | grid pick 2021-25 per position | WR: reverse_flip -> reverse_undetermined; wr_fix_20261216.json | wr_input_recent_targets | xtgt_l4 | all: reverse_flip -> holds. No other row moved: no other recorded pass or candidate sat on the sound path with fewer than 4 of 6 seasons.
- **Own-model switch (diagnostic `switch_verdict_flips`): 0 saved verdict(s) differ**: none. 5 older saved verdicts kept no per-season z. `data/own_switch.json` is untouched.
- **Hurt-family verdicts (diagnostic `returns_verdict_flips`): 0 group(s) differ**: none. `data/returns_params.json` is untouched.
- **Sensitivity (diagnostic `block_z_sensitivity_r2`):** at -1.5, 3 flips and 0 reverse flips; at -2.5, 3 and 0. Table below.

**Read:** 92 registry files written by `protocol.Registry` (plus 31 files in other formats, listed at the end) on origin/main and the pushed claude branches (204 refs, each file once), holding 260 primary variants and 184 recorded pass/fail decisions (75 fails, 109 passes; the other primaries derived a constant and recorded no verdict). **Candidates** (failed only on a latest-season condition): 4. **Flips: 3**, of which one would change a number (later-week RB); the other two are already live under the owner's own switch rule. **Undetermined** (per-season numbers not saved): 1; a further 20 fails did not save why they failed in the registry line (15 of them settled by hand as not candidates, below). **Reverse flips** (recorded passes the new rule would fail): 0; 51 more passes kept no per-season numbers and cannot be re-checked from the line.

The clause by path: on the 2-SE and small-win paths, a win or tie (z at least -1) in 4 of 6 seasons and no season, 2026 included, clearly worse (z below -2); on the sound path, no season below -2 and no count. Season columns below are z by season, 2021 / 2022 / 2023 / 2024 / 2025 / 2026. "Read as" says which clause a condition got and why.

## Flips and candidates

### later_r1_flat / flat_030_rbwr (both legs): FLIPS to pass

- **Miss size (MAE vs actual points), pooled:** mean leg, rest-of-season sums 9.424 to 9.336, +0.88% (z 7.0); median leg, weekly 4.7799 to 4.7633, +0.32% (z 6.0).
- **Miss size by season, 2021 to 2026:** see the table under 'The first case by hand' (RB median leg +0.03% / +1.14% / +0.57% / +0.77% / +0.05% / -0.34%).
- **Pick-right, close pairs:** mean leg +2.50 points (z 6.3); median leg +2.29 points (z 5.6).
- **Old verdict:** failed. The condition that failed: registered rule: median: check 3 RB 2026 z >= -1.
- **New verdict:** passes (registered rule). Each latest-season condition read as the season clause:

| Rows | z by season, 2021 to 2026 | Won or tied | Below -2 | Read as | Clause |
|---|---|---|---|---|---|
| mean: protocol's own season condition (all ros_sum rows) | +2.61 / +4.16 / +5.48 / +2.83 / +2.27 / +0.56 | 6 of 6 | none | count and block (the leg's recorded path (2-SE)) | pass |
| mean: check 3 RB 2026 z >= -1 | +2.03 / +3.53 / +1.63 / +2.69 / +1.32 / -1.00 | 6 of 6 | none | block only (inferred: a 'z >= -1' not-harmful check is the sound path's form) | pass |
| mean: check 3 WR 2026 z >= -1 | +1.94 / +1.57 / +4.83 / +2.07 / +2.05 / +0.87 | 6 of 6 | none | block only (inferred: a 'z >= -1' not-harmful check is the sound path's form) | pass |
| median: protocol's own season condition (all weekly rows) | +1.78 / +4.21 / +3.47 / +3.52 / +1.33 / +0.40 | 6 of 6 | none | count and block (the leg's recorded path (small win)) | pass |
| median: check 3 RB 2026 z >= -1 | +0.14 / +4.34 / +1.99 / +3.54 / +0.30 / -1.64 | 5 of 6 | none | block only (inferred: a 'z >= -1' not-harmful check is the sound path's form) | pass |
| median: check 3 WR 2026 z >= -1 | +2.10 / +1.74 / +2.89 / +2.06 / +1.28 / +1.41 | 6 of 6 | none | block only (inferred: a 'z >= -1' not-harmful check is the sound path's form) | pass |

- **Expected realised gain:** mean leg +0.61% (2-SE, x0.69); median leg +0.05% (small win, x0.15).
- **Where it lives:** `later_weeks.DERIVED_R1_FLAT` (branch claude/later-r1-flat): OFF.
- **What switching it on would change:** Weeks after next: an RB's and a WR's number leans 30% toward the Base model (RB starters move 0.40 points a week on average, 1.1 at the 95th percentile; a rest-of-season sum about 1.2). Future lineups, rest-of-season values, waiver and trade ranks read it. Nothing moves this season: no week after next is left.
- Source: `reports/registry/later_weeks_r1_flat.jsonl` on `claude/one-season-blocks` (also on main).

### PART_N / PART_N: derived per position, by cell (by_position.TE): undetermined

- **Miss size (MAE vs actual points), pooled:** TE, proposed 2 against today's 4: pooled +0.01% (z +0.4); 2026 -0.03% (z -1.1); targeted rows (teammate out) z +1.0.
- **Miss size by season, 2021 to 2026:** not saved.
- **Pick-right, close pairs:** not saved.
- **Old verdict:** failed. The condition that failed: sound: 2026 z >= -1.
- **New verdict:** not decided. Each latest-season condition read as the season clause:

| Rows | z by season, 2021 to 2026 | Won or tied | Below -2 | Read as | Clause |
|---|---|---|---|---|---|
| 2026 z >= -1 | per-season z not saved | ? of ? | none | block only (the recorded path's name) | unknown |

- **Expected realised gain:** about 0.
- **Where it lives:** `own_model.DERIVED_R4` / `R4_VALUES`: TE's values were dropped on the owner's word (23 Dec); RB and WR are on.
- **What switching it on would change:** Nothing unless TE's Base priors are reopened: it would set the share-denominator window to 2 games at TE.
- Source: `reports/registry/redo_r4_base_priors.jsonl` on `claude/derive-constants` (also on main).

### triggered_recency / grid pick 2021-25 per position (TE): FLIPS to pass

- **Miss size (MAE vs actual points), pooled:** TE -0.01% (z -0.3); moved rows z -0.3.
- **Miss size by season, 2021 to 2026:** -0.03% / -0.03% / +0.08% / -0.02% / -0.00% / -0.05% of the error (`reports/research_triggered_recency.md`; the z by season was not saved, only the count 5 of 6 and 2026 z -1.10).
- **Pick-right, close pairs:** not saved.
- **Old verdict:** failed. The condition that failed: sound: sound: latest season (2026).
- **New verdict:** passes (sound). Each latest-season condition read as the season clause:

| Rows | z by season, 2021 to 2026 | Won or tied | Below -2 | Read as | Clause |
|---|---|---|---|---|---|
| sound: latest season (2026) | only the count and 2026 were saved (2026 z -1.10; the others at -1 or better) | 5 of 6 | none | block only (the recorded path's name) | pass |

- **Expected realised gain:** about 0 (sound path, x0.16).
- **Where it lives:** `blend_model.TRIGGER_RECENT_POS = ("RB", "WR", "TE")`: already ON at all three under the owner's rule (on unless clearly harmful).
- **What switching it on would change:** Nothing: it is already live. The protocol verdict beside the owner's rule now reads 'sound' at TE.
- Source: `reports/registry/triggered_recency_20261216.jsonl` on `claude/derive-constants` (also on main).

### share_denominator / part_n4: FLIPS to pass

- **Miss size (MAE vs actual points), pooled:** served WR number -0.00% (z -0.2); targeted rows z +0.3.
- **Miss size by season, 2021 to 2026:** -0.05% / +0.01% / +0.06% / +0.02% / +0.02% / -0.09% of the error (the registry line).
- **Pick-right, close pairs:** not saved.
- **Old verdict:** failed. The condition that failed: sound: 2026 z >= -1.
- **New verdict:** passes (sound). Each latest-season condition read as the season clause:

| Rows | z by season, 2021 to 2026 | Won or tied | Below -2 | Read as | Clause |
|---|---|---|---|---|---|
| 2026 z >= -1 | -0.81 / +0.21 / +1.00 / +0.49 / +0.47 / -1.34 | 5 of 6 | none | block only (the recorded path's name) | pass |

- **Expected realised gain:** about 0 (sound path, x0.16).
- **Where it lives:** `own_model.PART_POS = ("WR", "TE")`: already ON since 16 Dec as a fact fix under the owner's rule.
- **What switching it on would change:** Nothing: it is already live at WR and TE. The flip only removes the note 'short of the sound path'.
- Source: `reports/registry/wr_fix_20261216.json` on `claude/derive-constants` (also on main).

### The first case by hand: later_r1_flat / flat_030_rbwr

Registered rule (branch claude/later-r1-flat, `reports/registry/later_weeks_r1_flat.jsonl`): both legs must pass; a leg
passes when `protocol.verdict` adopts and (1) pick-right z is -1 or better, (2) its other loss pooled z is -1 or better,
(3) at RB and at WR separately pooled, 2026 and starters z are each -1 or better, (4) TE scores exactly 0.

| Leg, rows | Miss size, pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Won or tied | Old check 3 | Clause |
|---|---|---|---|---|---|---|---|---|---|---|
| Median leg (weekly MAE), RB | +0.42% (z 4.3) | +0.14 | +4.34 | +1.99 | +3.54 | +0.30 | -1.64 | 5 of 6 | **failed** (2026 z -1.638) | passes |
| Median leg, WR | +0.43% (z 4.7) | +2.10 | +1.74 | +2.89 | +2.06 | +1.29 | +1.41 | 6 of 6 | held | passes |
| Mean leg (rest-of-season sums), RB | +1.02% (z 5.0) | +2.03 | +3.53 | +1.63 | +2.69 | +1.32 | -1.00 | 6 of 6 | held (2026 z -0.997) | passes |
| Mean leg, WR | +1.21% (z 5.3) | +1.94 | +1.57 | +4.83 | +2.07 | +2.06 | +0.87 | 6 of 6 | held | passes |
| Median leg, all rows | +0.32% (z 6.0) | +1.78 | +4.21 | +3.47 | +3.53 | +1.33 | +0.40 | 6 of 6 | protocol: small win | passes |
| Mean leg, all rows | +0.88% (z 7.0) | +2.61 | +4.17 | +5.48 | +2.83 | +2.27 | +0.56 | 6 of 6 | protocol: 2-SE | passes |

Miss size by season, side by side (gain as % of the error on that cell's rows; + is better; from
`position_cells_leg_loss` in `reports/later_weeks_r1_flat.json`; project-manager review, 24 Dec, also re-run through
`protocol.verdict`: RB median cell adopts on small win, 5 of 6, no season blocked, 2026 z -1.638):

| Leg, rows | Pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| Median leg, RB | +0.42% | +0.03% | +1.14% | +0.57% | +0.77% | +0.05% | -0.34% |
| Median leg, WR | +0.43% | +0.55% | +0.38% | +0.57% | +0.42% | +0.28% | +0.34% |
| Mean leg, RB | +1.02% | +1.01% | +2.02% | +0.76% | +1.41% | +0.55% | -0.27% |
| Mean leg, WR | +1.21% | +1.22% | +0.92% | +2.09% | +0.98% | +1.19% | +0.54% |

RB gained in each of 2021-25 on both legs and lost in 2026 (gain -0.34% on the median leg, -0.27% on the mean leg). Its
worst season z is -1.64, above the -2 block. By hand and by the script the result is the same: check 3 at RB now holds on
the median leg, both legs pass, **the primary passes**. Pick-right on close pairs: mean leg +2.50 points (z 6.3), median
leg +2.29 points (z 5.6). Round 2 reads check 3 (a "z >= -1" check) as the sound form, the season check alone; RB's median
cell has 5 of 6 seasons won or tied, so it passes under either reading.

Wiring the registered rule implies, now that both legs pass: one switch, OFF, 0.30 at RB and WR on both bases. The report
recorded two readings while the median leg failed: by leg (mean basis RB and WR, median basis nothing) and by position
(mean basis RB and WR, median basis WR only). What is wired on the branch is the part both agreed on: the mean basis
(`R1_FLAT_BASES = ("mean",)`), behind `later_weeks.DERIVED_R1_FLAT`, OFF. The owner has already said "WR-only on for
2027" for the post-hoc WR-only version (`later_r1_flat_wr`, never adoptable by itself). The open question is whether RB
joins, and whether the median basis is wired too.

## Undetermined: failed on a latest-season condition, per-season numbers not saved

Never a flip. Each needs its per-season z before the clause can be read.

| Name | Branch | What the line saved | Re-run needed |
|---|---|---|---|
| PART_N / PART_N: derived per position, by cell (by_position.TE) | claude/derive-constants | pooled z +0.40, 2026 z -1.10, targeted z +1.00 | per-season gain and SE for this cell, and its targeted rows (`scripts/dev/r4/r4run.py` wrote this line; see `reports/redo_r4_base_priors.md`) |

## Fails that did not save why they failed

20 recorded fails kept a pooled number but neither the failing condition nor a 2026 number, so the registry line cannot say whether the latest season was the reason. They are not candidates and not flips; a hand read of each report (or a re-run that saves `protocol.verdict`'s output) would settle them.

| Registry file | Branch | Fails | Names |
|---|---|---|---|
| healthy_share_20261216.json | claude/derive-constants | 1 | healthy_share RB |
| redo_r2_bars_rungs.jsonl | claude/derive-constants | 1 | r2_rungs MIN_START_GAIN_at_derived_q |
| research_rz_weight.jsonl | claude/derive-constants | 1 | rz_vacated_RB all |
| rz_window_20261215.json | claude/derive-constants | 2 | rz_window ALL, rz_window WR |
| stage11_base_priors.jsonl | claude/derive-constants | 15 | SHRINK_K RB, SHRINK_K TE, PREV_W RB, PREV_W WR, PREV_W TE, PREV_W K, COND_K RB, COND_K WR, PART_N WR, PART_N TE, PRIOR_PPG RB, PRIOR_PPG WR, PPC_PPT RB, PPC_PPT WR, PPC_PPT TE |

Read by hand, 24 Dec (the numbers files that sit in `reports/registry/` beside these lines):

- **stage11_base_priors (15 of the 20):** `reports/registry/stage11_base_priors.json` keeps the 17 nested-pick verdicts.
  Each was judged with the sound path closed and each fails first on "pooled gain not above 2 SE" (z -1.8 to +1.6).
  None fails only on the latest season: not candidates.
- **The other 5** (healthy_share RB, rz_window WR and ALL, rz_vacated_RB, MIN_START_GAIN at the derived q) kept a pooled
  z between -0.9 and -0.2 and nothing else. Their reports' numbers files hold no saved verdict that fails only on the
  latest season for the primary variant. They stay failed until a re-run saves the per-season rows.
- **Cells and variants that fail only on the latest season but are not a registered primary decision** (listed, never
  adoptable from here): in `derive_qb_priors_input.json` the WR cell of `qc_dvol` (2026 z -1.60, 4 of 6 won or tied; the
  primary is judged on RB+WR+TE together, which fails pooled, z -1.33) and the diagnostics `qc_d` (WR), `qc_d + qc_dvol`
  (WR), `qc_dvol, old priors`, `qc_qvol` (all, WR, TE); `l5_for_l4` in `keeper_last6.json` (2026 z -1.3, 3 of 6: the
  count fails anyway); `served_045` in `qb_in_doubt_cut.json`; `window_only` (TE) in `research_healthy_share.json`
  (2026 z -1.33, 5 of 6); `rb_split10`, `te_x10`, `rb_keyf` in `research_rz_weight.json` (3, 4 and 3 of 6).


## Failed for other reasons too (a latest-season condition was among the failures)

These stay failed: replacing the latest-season condition leaves another registered condition failing.

| Name | Branch | Other failing condition | Saved numbers |
|---|---|---|---|
| blitz_share / V1_position_blitz (RB) | claude/derive-constants | small win or better: pooled z > 2; small win or better: wins or ties in 4 of 6 | pooled z -1.44, 2026 z -2.39, targeted z -1.74 |
| blitz_share / V1_position_blitz (TE) | claude/derive-constants | sound: targeted rows z >= -1 | pooled z -0.22, 2026 z -0.42, targeted z -1.03 |
| QB_START_SHARE / QB_START_SHARE: derived, by cell | claude/derive-constants | small win: pooled gain not above 2 SE (z 1.53) | pooled z +1.53, 2026 z -0.49, targeted z -1.13, 6 of 6 won or tied |
| qc_input / qc_dvol | claude/derive-constants | sound: pooled worse beyond noise (z -1.33) | pooled z -1.33, 2026 z -1.10, targeted z -0.80, 2 of 6 won or tied |
| qc_input_QB / qc_qrec | claude/derive-constants | small win: pooled gain not above 2 SE (z -1.01) | pooled z -1.01, 2026 z -0.04, targeted z +0.16, 6 of 6 won or tied |
| mate_share_cut_r2 / nested_mean_net_lift (REC) | claude/one-season-blocks | small win or better: pooled z > 2; small win or better: wins or ties in 4 of 6 | pooled z -1.99, 2026 z -1.21, targeted z -4.81 |
| play_calib_qb_k / platt_level (QB) | claude/one-season-blocks | registered checks: points_pooled_z_ge_-1; registered checks: points_targeted_z_ge_-1 | no numbers in the line |
| PRIOR_PPG / PRIOR_PPG: derived per position, by cell (by_position.WR) | claude/derive-constants | sound: a condition not saved in the registry line | pooled z +1.60, 2026 z -0.90, targeted z +1.10 |
| PPC_PPT / PPC_PPT: derived per position, by cell (by_position.WR) | claude/derive-constants | sound: a condition not saved in the registry line | pooled z +1.90, 2026 z -0.40, targeted z -0.50 |
| LEVEL_K / LEVEL_K: proxy, derived per position (by_position.TE) | claude/derive-constants | sound: targeted rows z >= -1 | pooled z -0.60, 2026 z -1.90, targeted z -1.80 |
| LEVEL_K / LEVEL_K: proxy, derived per position (by_position.WR) | claude/derive-constants | sound: a condition not saved in the registry line | pooled z -0.60, 2026 z -0.30, targeted z +0.60 |
| FORM_HL / FORM_HL: proxy, derived per position (by_position.RB) | claude/derive-constants | sound: a condition not saved in the registry line | pooled z +1.00, 2026 z -0.50, targeted z +1.30 |
| Rule 1 share split by games played, served number / split (WR) | claude/derive-constants | sound: pooled z >= -1 | pooled z -1.37, 2026 z -0.52, targeted z -0.05, 2 of 6 won or tied |
| qb_lean_delta / nested_wr_te | claude/derive-constants | small win or better: pooled z > 2 | pooled z -1.43, 2026 z -1.02, targeted z -0.85, 4 of 6 won or tied |
| wr_weights / season_top_shift | claude/derive-constants | small win or better: pooled z > 2 | pooled z -0.68, 2026 z -0.38, targeted z -1.27, 5 of 6 won or tied |
| wr_input_end_zone / ez_x_imp | claude/derive-constants | sound: pooled z >= -1 | pooled z -2.02, 2026 z -0.00, targeted z -0.79, 3 of 6 won or tied |

## Diagnostics and post-hoc variants: never adoptable

A variant that was not its idea's registered primary, or whose own registration says it was exploratory or chosen after seeing a result, cannot flip to an adoption whatever the clause says.

| Name | Branch | Why | Under the clause |
|---|---|---|---|
| later_r1_flat_wr / flat_030_wr_mean (both legs) | claude/one-season-blocks | its registration calls it exploratory / chosen after an earlier round | not decided from saved numbers; never adoptable |
| 910 other non-primary result lines in the same files | | registered as diagnostics | not re-scored |

## Reverse flips: recorded passes the new rule would fail (diagnostic `reverse_flips`)

The amended rule is stricter than the old one in one place only: any past season below z -2 blocks, on every path. The sound path has no season count (round 1 gave it one; that is withdrawn). Every reverse flip below is a season below the cut: **yes**. **Nothing is switched off.**

| Name | Branch | Recorded path | What blocks now | z by season, 2021 to 2026 | On today? |
|---|---|---|---|---|---|

51 more recorded passes saved no per-season z (or only a count with a past season below -1 whose z was not kept), so a past-season block cannot be ruled in or out from the line:

| Registry file | Branch | Passes not re-checkable |
|---|---|---|
| blitz_share_20261204_results.jsonl | claude/derive-constants | 1 |
| card_range_spread.jsonl | claude/one-season-blocks | 6 |
| derive_next_weight.jsonl | claude/one-season-blocks | 1 |
| derive_qb_priors.jsonl | claude/derive-constants | 2 |
| est_routes.jsonl | claude/est-routes | 2 |
| final_followup.jsonl | claude/final-followup | 1 |
| hurt_this_week.jsonl | claude/derive-constants | 2 |
| keeper_last6.jsonl | claude/keeper-last6 | 1 |
| key_share.jsonl | claude/one-season-blocks | 4 |
| later_weeks_base_avg.jsonl | claude/one-season-blocks | 1 |
| qb_checkdowns.jsonl | claude/qb-checkdowns | 1 |
| qb_checkdowns_floor.jsonl | claude/qb-checkdowns | 1 |
| qb_in_doubt_cut.jsonl | claude/one-season-blocks | 1 |
| qb_later_on_r2_20261224.jsonl | claude/one-season-blocks | 1 |
| redo_r2_bars_rungs.jsonl | claude/derive-constants | 6 |
| redo_r4_base_priors.jsonl | claude/derive-constants | 11 |
| research_rz_weight.jsonl | claude/derive-constants | 2 |
| rz_window_20261215.json | claude/derive-constants | 2 |
| teammate_doubt.jsonl | claude/derive-constants | 3 |
| triggered_recency_20261216.jsonl | claude/derive-constants | 2 |

## How much rests on the cut (diagnostic `block_z_sensitivity_r2`)

The amended re-score at two other cuts. The rule's cut is -2.0, fixed in round 1 and not re-tuned.

| Block cut | Flips | Reverse flips |
|---|---|---|
| -1.5 | 3: later_r1_flat / flat_030_rbwr (both legs); triggered_recency / grid pick 2021-25 per position (TE); share_denominator / part_n4 | 0: none |
| -2.0 (the rule) | 3: later_r1_flat / flat_030_rbwr (both legs); triggered_recency / grid pick 2021-25 per position (TE); share_denominator / part_n4 | 0: none |
| -2.5 | 3: later_r1_flat / flat_030_rbwr (both legs); triggered_recency / grid pick 2021-25 per position (TE); share_denominator / part_n4 | 0: none |

Under the old rule (the latest season a veto, no block on past seasons) every row above reads as recorded: 0 flips, 0 reverse flips.

## Other verdicts that read the latest season

`own_model.switch_verdict` and `returns_fit.week_verdict` / `later_verdict` now read `protocol.season_check` (no season below z -2) where they read "the current season's z at least -1". Old against amended, on what was saved. **Nothing is switched and no data file is rewritten.**

### The own-model switch (diagnostic `switch_verdict_flips`)

Our own model against the live (matrix) design, per position; gain + = ours better. Old rule: pooled loss under 0.5% and pooled z >= -2, wins or ties in 4 of 6, current season z >= -1. Amended: the same, with the season check (protocol.season_guard: at most one season at z < -2, remembered as a guard) in place of the current-season condition. Pick-right on close pairs: not saved in any of these tables.

| Table | Pos | Miss size, pooled (MAE) | Pooled z | Won or tied | z by season, 2021 to 2026 | Old | Amended | Why |
|---|---|---|---|---|---|---|---|---|
| `own_model.json` tables.own_model_vs_live | QB | +0.10% (7.9053 -> 7.8971) | 0.17 | 4 of 6 | +1.10 / +2.43 / -2.04 / -1.09 / +1.02 / -0.79 | on | on |  |
| `own_model.json` tables.own_model_vs_live | RB | +0.59% (4.7281 -> 4.7001) | 1.26 | 6 of 6 | -0.12 / +0.28 / -0.74 / -0.04 / +1.03 / +2.26 | on | on |  |
| `own_model.json` tables.own_model_vs_live | WR | +2.85% (4.85 -> 4.7116) | 8.46 | 6 of 6 | +3.29 / +6.33 / +2.07 / +1.66 / +3.92 / +2.88 | on | on |  |
| `own_model.json` tables.own_model_vs_live | TE | +2.73% (3.8119 -> 3.7077) | 5.59 | 6 of 6 | +1.07 / +3.44 / +5.08 / +1.56 / +0.88 / +1.79 | on | on |  |
| `own_model.json` tables.own_model_vs_live | K | +0.06% (3.7019 -> 3.6999) | 0.2 | 5 of 6 | +0.71 / -1.51 / -0.11 / +0.96 / +0.64 / -0.03 | on | on |  |
| `own_model.json` tables.own_model_vs_live | DEF | +0.21% (4.9233 -> 4.9131) | 1.11 | 6 of 6 | +0.73 / -0.35 / +0.63 / +1.29 / -0.95 / +2.82 | on | on |  |
| `research_k_2026_12.json` full.switch_verdict | K | not saved | None | 5 of 6 | not saved | on | not re-checkable | 1 past season(s) under z -1 whose z was not saved |
| `research_median_fit.json` vs_matrix.champion | QB | +0.11% | 0.19 | 4 of 6 | not saved | on | not re-checkable | 2 past season(s) under z -1 whose z was not saved |
| `research_median_fit.json` vs_matrix.champion | RB | -0.57% | -1.19 | 4 of 6 | not saved | off | off | pooled loss over 0.5% of the error (-0.57%) |
| `research_median_fit.json` vs_matrix.champion | WR | +1.25% | 4.08 | 6 of 6 | not saved | on | on |  |
| `research_median_fit.json` vs_matrix.champion | TE | +1.87% | 4.12 | 6 of 6 | not saved | on | on |  |
| `research_median_fit.json` vs_matrix.champion | K | +0.10% | 0.35 | 5 of 6 | not saved | on | not re-checkable | 1 past season(s) under z -1 whose z was not saved |
| `research_median_fit.json` vs_matrix.champion | DEF | +0.21% | 1.11 | 6 of 6 | not saved | on | on |  |
| `research_median_fit.json` vs_matrix.lad | QB | -0.12% | -0.2 | 3 of 6 | not saved | off | off | wins or ties in 3 of 6 seasons (needs 4); worse on 2026 by more than 1 SE (z -1.09) |
| `research_median_fit.json` vs_matrix.lad | RB | -0.19% | -0.4 | 5 of 6 | not saved | on | not re-checkable | 1 past season(s) under z -1 whose z was not saved |
| `research_median_fit.json` vs_matrix.lad | WR | +1.49% | 4.82 | 6 of 6 | not saved | on | on |  |
| `research_median_fit.json` vs_matrix.lad | TE | +2.52% | 5.2 | 6 of 6 | not saved | on | on |  |
| `research_median_fit.json` vs_matrix.lad | K | +0.09% | 0.26 | 5 of 6 | not saved | on | not re-checkable | 1 past season(s) under z -1 whose z was not saved |
| `research_median_fit.json` vs_matrix.lad | DEF | +0.37% | 1.6 | 6 of 6 | not saved | on | on |  |

- Saved verdicts that were off only because of the current season: none in the tables read.
- Not re-checkable (5): K in `research_k_2026_12.json` full.switch_verdict (1 past season(s) under z -1 whose z was not saved); QB in `research_median_fit.json` vs_matrix.champion (2 past season(s) under z -1 whose z was not saved); K in `research_median_fit.json` vs_matrix.champion (1 past season(s) under z -1 whose z was not saved); RB in `research_median_fit.json` vs_matrix.lad (1 past season(s) under z -1 whose z was not saved); K in `research_median_fit.json` vs_matrix.lad (1 past season(s) under z -1 whose z was not saved). These are older research tables; `reports/own_model.json` is the table the switch is judged on.
- **`data/own_switch.json` (read only):** every position is on. Owner overrides are recorded for K, QB, RB, TE, WR. On the saved table those positions pass the old rule (K, QB, RB, TE, WR) and the amended rule (K, QB, RB, TE, WR) alike, so no override stops being needed because of the amendment; they were already not needed on this table (the file's own WR note says as much). On with neither a passing amended verdict nor an override: none.

### The hurt-family verdicts (diagnostic `returns_verdict_flips`)

A player hurt in the game just played. Old rule: week: Brier gain > 0 and 2026 z >= -1; later: pooled z >= -1 and 2026 z >= -1; 30+ rows. Amended: week: Brier gain > 0 and the season check (protocol.season_guard: at most one season at z < -2, remembered as a guard); later: pooled z >= -1 and the season check; a season without the group's own rows gives no verdict.

**This week's chance** (adopted on calibration, the stated exception; from reports/returns.json hurt_this_week (every season saved); the in-memory rebuild gives the same verdict for every group: yes). Brier gain + = the family's chance is closer than today's reading.

| Group | n | Brier gain | z | z by season, 2021 to 2026 | Judged on | Old | Amended |
|---|---|---|---|---|---|---|---|
| every injury | 1068 | 0.2167 | 15.41 | +5.45 / +5.71 / +6.98 / +8.31 / +6.67 / +4.77 | own rows | served | served |
| ankle | 166 | 0.2073 | 5.85 | +2.02 / +2.98 / +2.42 / +1.94 / +3.04 / +1.65 | own rows | served | served |
| concussion | 125 | 0.0969 | 2.72 | +0.73 / -0.67 / +1.92 / +0.52 / +1.70 / +4.47 | own rows | served | served |
| foot | 59 | 0.2844 | 4.53 | none / +1.08 / +5.54 / +2.15 / +0.71 / +0.75 | own rows | served | served |
| hamstring | 101 | 0.0924 | 2.26 | +0.34 / +2.17 / +0.88 / +0.83 / +1.04 / +0.18 | own rows | served | served |
| illness | 40 | 0.464 | 6.75 | +1.65 / +4.39 / +2.99 / none / +6.44 / none | own rows | served | served |
| knee | 159 | 0.1856 | 5.1 | +3.40 / +1.84 / +3.45 / +2.30 / +0.33 / +1.36 | own rows | served | served |
| other | 15 | 0.465 | 4.24 | +86.03 / none / none / none / none / none | every injury | served | served |
| soft | 138 | 0.2025 | 5.07 | +1.45 / +1.53 / +2.02 / +2.88 / +2.79 / +1.51 | own rows | served | served |
| trunk | 108 | 0.2369 | 5.3 | +1.70 / +1.39 / +2.23 / +0.86 / +2.95 / +4.55 | own rows | served | served |
| upper | 157 | 0.3196 | 8.28 | +1.61 / +4.24 / +1.63 / +8.21 / +3.52 / +2.02 | own rows | served | served |
| QB | 90 | 0.0508 | 1.37 | +0.82 / +0.50 / +1.26 / +1.88 / -2.57 / -0.24 | own rows | served | served |
| RB | 293 | 0.2507 | 9.17 | +3.15 / +2.61 / +3.43 / +5.20 / +5.10 / +2.94 | own rows | served | served |
| WR | 472 | 0.2275 | 10.46 | +2.23 / +5.48 / +5.19 / +4.92 / +5.04 / +2.67 | own rows | served | served |
| TE | 213 | 0.216 | 6.81 | +4.72 / +1.20 / +3.39 / +2.48 / +2.40 / +2.98 | own rows | served | served |

**Later weeks** (rest-of-season points, absolute error; rebuilt in memory with returns_fit.hurt_now (rows, hurt rows and points records refitted from the raw cache; nothing written)). The saved table kept only the pooled z and 2026's.

| Group | n | Miss size (MAE today -> family) | Pooled | z | z by season, 2021 to 2026 | Old | Amended |
|---|---|---|---|---|---|---|---|
| ankle | 131 | 3.243 -> 3.807 | -17.4% | -2.93 | -3.06 / -0.14 / -1.88 / -2.02 / +0.82 / -2.05 | fails | fails |
| concussion | 87 | 3.491 -> 3.517 | -0.8% | -0.15 | -0.15 / -0.88 / -0.78 / +0.62 / +1.90 / -0.21 | passes | passes |
| foot | 44 | 3.643 -> 4.303 | -18.1% | -2.12 | none / -1.19 / -0.42 / -0.32 / -1.01 / -1.08 | fails | fails |
| hamstring | 86 | 4.349 -> 4.809 | -10.6% | -1.96 | -2.73 / -0.09 / -1.19 / -0.31 / -2.73 / +0.48 | fails | fails |
| illness | 24 | 2.064 -> 2.348 | -13.7% | -0.82 | none / +1.61 / -1.90 / none / -1.23 | fails | fails (under 30 rows) |
| knee | 115 | 3.365 -> 4.162 | -23.7% | -4.18 | -1.13 / -0.66 / -0.65 / -4.21 / -2.83 / -1.21 | fails | fails |
| other | 11 | 4.212 -> 4.17 | 1.0% | 0.07 | none / none / none / none / none | fails | fails (under 30 rows) |
| soft | 108 | 3.133 -> 3.443 | -9.9% | -1.65 | -3.63 / -0.28 / +1.38 / -0.89 / -1.32 / -0.65 | fails | fails |
| trunk | 81 | 3.657 -> 3.331 | 8.9% | 1.23 | -1.50 / -1.16 / +1.07 / -0.22 / +2.22 / -0.04 | passes | passes |
| upper | 96 | 3.226 -> 3.532 | -9.5% | -1.55 | -1.79 / +2.07 / -0.50 / -1.27 / -1.60 / -0.07 | fails | fails |

The rebuild reads today's raw cache, so it is not the saved table to the digit: 4 group numbers moved (ankle n 167 -> 166, z 5.8 -> 5.85; illness n 40 -> 40, z 6.76 -> 6.75; other n 15 -> 15, z 4.23 -> 4.24; trunk n 108 -> 108, z 5.28 -> 5.3); no verdict moved with them: the rebuilt week verdicts equal the saved blocks' and the groups passing the later-weeks rule are the saved ones.

- No group's verdict differs.
- **Would the served set change if refitted?** This week: yes (injury groups served 10 -> 10; positions RB, TE, WR -> QB, RB, TE, WR). Later weeks: the groups that pass the points rule are concussion, trunk (saved: concussion, trunk); the served set stays `returns.HURT_SERVED` = ['concussion'] unless `hurt-served --later-by-rule` is run. **Nothing was refitted or written.**

## Other-format registries (not written by `protocol.Registry`)

Listed, not re-scored by the script. "Mentions" = the text has 2026 or 'latest' near a z or 'worse'.

| File | Branch | On main | Mentions a latest-season number | Read |
|---|---|---|---|---|
| add_bar.json | claude/derive-constants | yes | no | numbers file beside a registry of the same name, or a note; no verdict of its own |
| blitz_share_20261204.json | claude/derive-constants | yes | yes | numbers file beside a registry of the same name, or a note; no verdict of its own |
| derive_qb_priors.json | claude/derive-constants | yes | yes | read by hand: 13 saved verdicts, none fails only on the latest season |
| derive_qb_priors_cells.md | claude/derive-constants | yes | no | numbers file beside a registry of the same name, or a note; no verdict of its own |
| derive_qb_priors_input.json | claude/derive-constants | yes | yes | read by hand: 7 cells or diagnostics fail only on the latest season; none is a registered primary decision (see above) |
| derive_qb_priors_input.md | claude/derive-constants | yes | yes | numbers file beside a registry of the same name, or a note; no verdict of its own |
| derive_qb_priors_qctx.json | claude/derive-constants | yes | no | numbers file beside a registry of the same name, or a note; no verdict of its own |
| derive_qb_priors_qctx.md | claude/derive-constants | yes | yes | numbers file beside a registry of the same name, or a note; no verdict of its own |
| est_routes_pick.json | claude/est-routes | no | no | numbers file beside a registry of the same name, or a note; no verdict of its own |
| foundation_bakeoff_20261205.json | claude/derive-constants | yes | no | numbers file beside a registry of the same name, or a note; no verdict of its own |
| foundation_bakeoff_results.json | claude/derive-constants | yes | yes | numbers file beside a registry of the same name, or a note; no verdict of its own |
| hi_line_check_20261216.json | claude/derive-constants | yes | yes | read by hand: 2 saved verdicts, none fails only on the latest season |
| kdef_no_floor.json | claude/kdef-floor | no | no | numbers file beside a registry of the same name, or a note; no verdict of its own |
| keeper_last6.json | claude/keeper-last6 | no | yes | read by hand: diagnostic l5_for_l4 fails only on 2026 and on the count (3 of 6); the primary l6_for_l4 passed |
| keeper_recent_role.json | claude/keeper-last6 | no | yes | read by hand: 10 saved verdicts, none fails only on the latest season |
| ladder_react.json | claude/derive-constants | yes | no | numbers file beside a registry of the same name, or a note; no verdict of its own |
| mcconkey_gap_20261216.json | claude/derive-constants | yes | yes | numbers file beside a registry of the same name, or a note; no verdict of its own |
| outbid_20261223.json | claude/who-can-outbid | no | no | numbers file beside a registry of the same name, or a note; no verdict of its own |
| outbid_20261223_ledgerB.json | claude/who-can-outbid | no | no | numbers file beside a registry of the same name, or a note; no verdict of its own |
| play_calib_qb_k_diagnose.json | claude/one-season-blocks | yes | no | numbers file beside a registry of the same name, or a note; no verdict of its own |
| player_effect_banded.json | claude/derive-constants | yes | yes | read by hand: a shadow challenger's registration (never promoted); no verdict to re-score |
| prospect_profile_20261204.json | claude/derive-constants | yes | yes | numbers file beside a registry of the same name, or a note; no verdict of its own |
| prospect_profile_20261204_results.json | claude/derive-constants | yes | no | numbers file beside a registry of the same name, or a note; no verdict of its own |
| qb_in_doubt_cut.json | claude/one-season-blocks | yes | yes | read by hand: diagnostic served_045 fails the small-win path only on 2026; the primary passed |
| redo_r2_bars_rungs.json | claude/derive-constants | yes | no | numbers file beside a registry of the same name, or a note; no verdict of its own |
| redo_r4_base_priors.json | claude/derive-constants | yes | yes | read by hand: per cell pooled, 2026 and the targeted ('bound') cell; no per-season rows (PART_N TE stays undetermined; LEVEL_K TE also fails its targeted cell, z -1.8) |
| repl_rank_replay.json | claude/kdef-floor | no | no | numbers file beside a registry of the same name, or a note; no verdict of its own |
| rival_demand_20261217.json | claude/derive-constants | yes | no | numbers file beside a registry of the same name, or a note; no verdict of its own |
| rival_demand_20261217.jsonl | claude/derive-constants | yes | no | read by hand: lines keyed 'registered'; a claims-demand derivation, no adoption verdict, no latest-season condition |
| stage10_bid_ladder.json | claude/derive-constants | yes | no | numbers file beside a registry of the same name, or a note; no verdict of its own |
| stage11_base_priors.json | claude/derive-constants | yes | yes | read by hand: 17 saved verdicts, each fails on pooled z with the sound path closed; none fails only on the latest season |

## What this did not do

- No scoring was re-run and nothing was fitted: every number is one a past run saved.
- Where a registry line kept only a summary, the failing condition is rebuilt from the saved z values with the sound path taken as open; rows where that rebuild disagrees with the recorded verdict are in the tables above as 'did not save why', not guessed.
- `protocol.verdict` (the new rule) was called on every saved verdict that kept its per-season rows; it disagrees with this script on 1 row(s) (qb_in_doubt_cut / qb_nested (at_proposed_all_seasons): a result the registry refused as not the primary, so not a season matter).
- The own-model switch was re-read from saved tables only; nothing was re-scored against the live design. The hurt-family blocks were rebuilt in memory from the raw cache for the per-season numbers the saved table lacks; `data/returns_params.json` and `data/own_switch.json` were not written.
- 'No 2026 rows' stays a failure only when the current season is entirely absent from the scored frame (a broken frame). No re-scored verdict turned on it.

## Questions for the owner

1. **RB joins WR in later weeks for 2027? (yes / no)** Registered primary `flat_030_rbwr` now passes: RB+WR together, miss size on rest-of-season sums +0.88% (z 7.0), weekly +0.32% (z 6.0), pick-right +2.5 points (z 6.3); RB alone +1.02% on sums (z 5.0), seasons 2021-25 all up, 2026 z -1.0 (sums) and -1.6 (weekly). Off until you say.
2. **If RB joins: both bases, as the registered rule says when both legs pass? (yes / no; no = mean basis only, as wired)** Median leg: weekly +0.32%, expected realised +0.05%; mean leg: sums +0.88%, expected realised +0.61%.
3. **Re-run triggered recency at WR to save its z by season? (yes / no)** It stays on under your rule (on unless clearly harmful: pooled z -0.35, moved rows z +0.09) either way. The sound path no longer fails it on the count; whether a past season is below z -2 cannot be read from what was saved (3 of 6 won or tied, 2026 z +2.05).
4. **Re-check the 51 recorded passes that kept no per-season numbers? (yes / no)** A past season below z -2 cannot be ruled out from their registry lines (list in "Reverse flips"); a re-run that saves `protocol.verdict`'s seasons would settle each.
5. **Re-run the one undetermined cell (TE's PART_N, share-denominator window 2 against 4)? (yes / no)** It failed only on 2026 (z -1.1; pooled +0.01%, z +0.4; teammate-out rows z +1.0). You dropped TE's R4 values on 23 Dec, so this matters only if TE's priors are reopened.
6. **Nothing to decide, for the record:** no reverse flips. Both were recorded 'sound', both are already off, and both now fail on a past season. Share denominator (`part_n4`) and triggered recency at TE flip to 'sound' and are already on. 'No 2026 rows' fails only when the current season is entirely absent from the scored frame.

