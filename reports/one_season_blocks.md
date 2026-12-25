# One-season blocks: what one season kept out (25 Dec 2026)

> Owner, 25 Dec 2026: "Like we found the running back rule that was kept out because only a singular season didn't match it. I want to know what other rules were also negated because of a similar effect. It should actually just be a trigger in future seasons if it could be the same, rather than throwing that specific set of data away and not incorporating it because of one season that did not align with what we projected or built in. Please do an investigation on that, on what we missed."

Research only: nothing live changed, no switch moved, nothing scored or fitted in this part. Registered before any score in `reports/registry/one_season_blocks.jsonl` (primary `adopt_and_guard_single_season`; this part is the diagnostic `inventory_one_season_only`). Items and every number: `reports/one_season_blocks_inventory.json`, written by `scripts/dev/oneseason/inventory.py`.

## 1. The inventory: lead table

**20 items** where one season decided: 7 blocked by one season below z -2 (class a), 11 stopped by the old latest-season veto (class b), 0 that missed the season count by exactly one with all else met (class c), 8 owner calls that followed a one-season block (class d; an item can sit in two classes). Read from 267 re-scored registry rows, the own-model switch and hurt-family verdicts, the 25 Dec gap re-score and the older reports.

Gain is % of the error, + = misses by less (the sign was checked in each source). Seasons are z for 2021 / 2022 / 2023 / 2024 / 2025 / 2026, each one season among six; n/s = not saved. "z now" and "recommendation" are filled by the later parts.

| What | Class | Pooled gain (z) | Seasons z, 2021 to 2026 | Pick-right, close pairs | Blocking season, z then | z now | Live? | Recommendation |
|---|---|---|---|---|---|---|---|---|
| Teammate-in-doubt mix, RB, WR and TE together (RB+WR+TE) | a | -0.010% (z -0.36) | -1.22 / -2.32 / +0.01 / +1.68 / -0.28 / +1.23 | not saved by the run | 2022, -2.32 | pending re-read | ON: with_without.MIX = True | pending |
| Teammate-in-doubt mix at RB (the row's number is the mix of teammate plays / sits) (RB) | a | -0.00% (z -0.07) | -1.16 / -2.08 / +0.50 / +0.62 / +0.13 / +2.05 | not saved by the run | 2022, -2.08 | pending re-read | ON: with_without.MIX = True, MIX_POS = ('RB', 'WR', 'TE') | pending |
| A QB hurt in the game just played reads the hurt family's chance this week (QB) | a+d | Brier 0.2667 -> 0.2158, gain 0.0508, n 90 (z +1.37) | +0.82 / +0.50 / +1.26 / +1.88 / -2.57 / -0.24 | not saved (0 QB points rows) | 2025, -2.57 | pending re-read | OFF | pending |
| QB on our own model against the live (matrix) design (QB) | a+d | +0.10% (z +0.17) | +1.10 / +2.43 / -2.04 / -1.09 / +1.02 / -0.79 | not saved | 2023, -2.04 | pending re-read | ON | pending |
| RB share split by games played (targets 0.75 season from the 4th healthy game, carries 0.35 from the 6th) (RB) | a+d | -0.014% (z -1.12) | -0.16 / -0.64 / -0.93 / +0.37 / -2.10 / +0.90 | all pairs 59.22% -> 59.21%; close pairs 54.31% -> 54.28% | 2025, -2.098 | pending re-read | ON | pending |
| WR input: last-4 target share x the team's expected targets (the McConkey case) (all) | a | -0.00% (z -1.00) | +0.11 / -2.43 / -0.03 / -0.08 / +0.75 / +0.01 | not saved | 2022, -2.433 | pending re-read | OFF | pending |
| WR triggered recency in its 16 Dec form (flat 0.10 on every moved row); a diagnostic, not the served form (WR) | a | -0.009% (z -0.49) | -0.22 / -1.22 / -2.46 / +1.59 / -1.08 / +1.90 | close pairs 53.24% -> 53.20% | 2023, -2.46 | pending re-read | not served in this form since 23 Dec; the served form (0.5 on a QB change) is ON and passes | pending |
| Weeks after next: RB and WR lean 30% toward the Base model (failed on RB's 2026 cell of the median leg) (RB+WR) | b+d | +0.88% (z +6.98) | +0.14 / +4.34 / +1.99 / +3.54 / +0.30 / -1.64 | close pairs: mean leg +2.50 points (z 6.3), median leg +2.29 points (z 5.6) | 2026, -1.64 | pending re-read | PARTLY ON | pending |
| RB later weeks from our own model (1 Dec test), read by position (RB) | b | +1.47% (z +5.10) | only 2026 saved: -0.85% (z -1.03) | not saved | 2026, -1.03 | pending re-read | ON | pending |
| The forward replay's nine adoptions the old veto stopped: RB expert-rank inputs (4 variants), RB usage spikes (3), RB spikes last snaps, TE median shift interpolated (RB, TE) | b | +0.63% (pooled z 2.0 to 2.9 each) | latest seen season z -0.03 to -1.16 | not in the pool | latest seen (2023 or 2025), -1.16 | pending re-read | the ideas are in | pending |
| Share denominator counts the games he took part in (WR, TE) (all) | b | -0.00% (z -0.21) | -0.81 / +0.21 / +1.00 / +0.49 / +0.47 / -1.34 | not saved | 2026, -1.34 | pending re-read | ON | pending |
| Conditional shares (teammate out again) at TE (TE) | b | -0.070% (z -0.90) | only 2026 saved: z -1.8 | not saved | 2026, -1.80 | pending re-read | not settled here | pending |
| TE share-denominator window 2 games against 4 (by_position.TE) | b+d | +0.010% (z +0.40) | n/s | re-walk: close pairs 53.75% -> 53.81% | 2026, -1.10 | pending re-read | OFF: own_model.R4_VALUES['PART_N'] has no TE (TE reads 4) | pending |
| Pooled trigger weight derived as -0.025 against today's 0.10 (RB+WR+TE) | b | -0.001% (z +0.00) | only 2026 saved: -0.058% (z -1.5) | not saved | 2026, -1.50 | pending re-read | OFF: today's 0.10 stays (blend_model) | pending |
| Triggered recency at TE (weight 0.10 on moved rows) (TE) | b | -0.010% (z -0.28) | n/s | not saved on the 16 Dec line; re-walk 56.16% -> 56.10% close pairs | 2026, -1.10 | pending re-read | ON: blend_model.TRIGGER_RECENT_POS = ('RB', 'WR', 'TE') | pending |
| Switching WR's level-shift table off (back to the constant shift), as the change (WR) | b | +0.065% (z +2.50) | +1.90 / +1.40 / +0.70 / +1.20 / +0.50 / -0.40 | not saved | 2026, gain -0.0008 points (z -0.4) | pending re-read | the blocked change is in effect | pending |
| WR player effect on rows under 8 points (shadow challenger pe30_lt8), on the league-scored champion (WR) | b | +0.13% (z +2.10) | not saved in the line read; 'worse on 2026' | not saved | 2026, n/s | pending re-read | OFF: shadow challenger, never promoted | pending |
| Weekly expert rank as a quarter-weight WR member of the blend (scrape at most 3 days old) (WR) | b+d | +0.31% (z +3.80) | only 2026's z was saved (-1.1); wins or ties 5 is read from the gains (2025 -0.02% counted a tie), not saved | not saved | 2026, -1.10 | pending re-read | OFF: no rank at WR (CLAUDE.md 'Expert ranks: one use only') | pending |
| Traded or released opposing linemen counted as gone (ol_out part of 'gone, not out') (DEF) | d | -0.001% (z -0.77) | only 2026 saved: -0.003% (z -1.54) | not saved | 2026, -1.54 | pending re-read | ON: def_absences.GONE_IN_MODEL | pending |
| TE on our own model (26 Nov): failed the switch rule only on 2026 (TE) | d | +0.350% (z +0.80) | only 2026 saved: -2.0% (z -1.8), later -1.3% (z -1.04) | not saved | 2026, -1.80 | pending re-read | ON | pending |

**Where each stands today** (switch or constant read on this branch):

- **Teammate-in-doubt mix, RB, WR and TE together** (`mate_in_doubt_mix_all`): ON: with_without.MIX = True. Owner: none yet. Source: `origin/claude/season-rescore-gaps:reports/season_rescore_gaps.md`.
- **Teammate-in-doubt mix at RB** (`mate_in_doubt_mix_rb`): ON: with_without.MIX = True, MIX_POS = ('RB', 'WR', 'TE'). Owner: none yet (asked in origin/claude/season-rescore-gaps:reports/season_rescore_gaps.md, question 1). Source: `origin/claude/season-rescore-gaps:reports/season_rescore_gaps.md`.
- **A QB hurt in the game just played reads the hurt family's chance this week** (`qb_hurt_family_this_week`): OFF: hurt_served.week.pos.QB.served = false; later weeks read the Out curve too (round 4). Owner: 24 Dec 2026: 'Follow the rule'; then 'Out curve both weeks'. Source: `reports/season_rule_rescore.json`.
- **QB on our own model against the live** (`qb_own_model_switch`): ON: data/own_switch.json positions.QB = true, by owner_overrides.QB. Owner: 24 Dec 2026: stays on (standing rule, 30 Nov: 'Everything should use our own model. Always.'). Note: a fresh run on today's code (round 3, not committed) fails for two reasons: 3 of 6 won or tied and 2023 z -2.04 (pooled +0.05%, z 0.08, 2026 z -1.13). Source: `reports/season_rule_rescore.json`.
- **RB share split by games played** (`rb_share_split`): ON: model.SHARE_SPLIT_POS = ('WR', 'TE', 'RB') (PR 138, FIELDS_VERSION 20); season guard still open (PR 140, no data/season_guard.json on this branch). Owner: 25 Dec 2026: on, with a season guard watching. Note: on the recorded line the pooled z is -1.12, 0.12 under the sound path's -1; the line was a recorded pass under its own rule ('sound (a z under -1)'), so the season is the only failure the re-score names. Source: `reports/registry/share_split_r4_rebuild_20261223.jsonl` on `claude/derive-constants`.
- **WR input: last-4 target share x the team's expected targets** (`wr_recent_targets_xtgt_l4`): OFF: no xtgt_l4 field in scripts/ outside scripts/dev/wrfix (research). Owner: none on this input; reports/wr_fix.md left it out as 'level: off (the member already reads the last-4 share)'. Note: pooled z is -1.0002, a hair under the sound path's -1, and the 16 Dec decision was 'level', not the season: 2022 became a block only when the 24 Dec rule was read back over it. Source: `reports/registry/wr_fix_20261216.json` on `claude/derive-constants`.
- **WR triggered recency in its 16 Dec form** (`wr_triggered_recency_flat010`): not served in this form since 23 Dec; the served form (0.5 on a QB change) is ON and passes: +0.008% z +0.26, worst season 2023 z -1.72. Owner: 25 Dec 2026: asked for the re-score. Source: `origin/claude/season-rescore-gaps:reports/season_rescore_gaps.md`.
- **Weeks after next: RB and WR lean 30% toward the Base model** (`later_r1_flat_rbwr`): PARTLY ON: later_weeks.DERIVED_R1_FLAT = True, R1_FLAT_POS = ('RB', 'WR'), R1_FLAT_BASES = ('mean',); the median basis (the leg that failed on RB 2026) is not wired. Owner: 24 Dec 2026: RB joins WR (round 2 of the switch-on). Source: `reports/registry/later_weeks_r1_flat.jsonl` on `claude/later-r1-flat`.
- **RB later weeks from our own model** (`later_weeks_rb_1dec`): ON: shipped with WR and TE on the all-positions verdict (scripts/later_weeks.py). Owner: none needed. Source: `reports/research_later_weeks.md`.
- **The forward replay's nine adoptions the old veto stopped: RB expert-rank inputs** (`replay_nine_latest_season`): the ideas are in: a sibling variant of each idea passed anyway (replay: old and new adopt the same 18 ideas). TE interpolated shift: own_model.CALIB_MODE = 'interp' ON; RB rank: the blend's fresh-only rank member ON; the RB usage-spike variants themselves were not traced. Owner: 24 Dec 2026: 'Equal season, veto only if clearly worse'. Source: `reports/season_rule_replay.md`.
- **Share denominator counts the games he took part in** (`share_denominator_part_n4`): ON: own_model.PART_POS covers WR and TE since 16 Dec (a fact fix). Owner: on as a fact fix, check after 4 graded weeks. Source: `reports/registry/wr_fix_20261216.json` on `claude/derive-constants`.
- **Conditional shares** (`te_conditional_shares`): not settled here: CLAUDE.md rule 3 names RB and WR; the code path was not traced in this task. Owner: none found. Source: `reports/own_model.md`.
- **TE share-denominator window 2 games against 4** (`te_share_window_part_n2`): OFF: own_model.R4_VALUES['PART_N'] has no TE (TE reads 4). Owner: 23 Dec 2026: TE's R4 values dropped. Source: `reports/registry/redo_r4_base_priors.jsonl` on `claude/derive-constants`.
- **Pooled trigger weight derived as -0.025 against today's 0.10** (`trigger_recent_w_derived`): OFF: today's 0.10 stays (blend_model). Owner: none. Source: `reports/redo_r1_blend_leans.md`.
- **Triggered recency at TE** (`triggered_recency_te`): ON: blend_model.TRIGGER_RECENT_POS = ('RB', 'WR', 'TE'). Owner: on under the owner's rule (on unless clearly harmful). Source: `reports/registry/triggered_recency_20261216.jsonl` on `claude/derive-constants`.
- **Switching WR's level-shift table off** (`wr_level_shift_table_off`): the blocked change is in effect: blend_model.LEVEL_SHIFT_POS = () (table off). Owner: 22 Dec 2026: off under the owner's rule (pooled z -2.52 for the table). Source: `reports/level_shift_full_check.md`.
- **WR player effect on rows under 8 points** (`wr_player_effect_pe30_lt8`): OFF: shadow challenger, never promoted. Owner: 4 Dec 2026: 'Test first'. Source: `reports/league_points_build.md`.
- **Weekly expert rank as a quarter-weight WR member of the blend** (`wr_weekly_rank_member`): OFF: no rank at WR (CLAUDE.md 'Expert ranks: one use only'). Owner: 5 Dec 2026: 'Ranks at TE and RB' (no rank at WR). Note: the report itself notes the gain fades (loses 2025 and 2026 after +0.3 to +0.6% in 2021-24) and that a stale midweek rank costs far more than the gain; the owner's standing rule keeps ranks out of WR whatever the score. Source: `reports/blendfix2_round.md`.
- **Traded or released opposing linemen counted as gone** (`def_gone_linemen`): ON: def_absences.GONE_IN_MODEL. Owner: 5 Dec 2026: 'It's a fact/truth' (facts are modelled even when level or worse). Source: `reports/research_def_gone.md`.
- **TE on our own model** (`te_own_model_switch_nov`): ON: data/own_switch.json positions.TE = true (override; TE passes the rule today, +2.73% z 5.59). Owner: 26 Nov 2026: owner's call, on. Source: `reports/own_model.md`.

**What stands out before any re-read:**

- **Off today because of one season:** the QB hurt-family chance this week (2025, z -2.57, 90 rows) and the WR recent-targets input (2022, z -2.433). The WR weekly rank member (2026, z -1.1) is off on the owner's standing rule about ranks, not on the score.
- **On today, but today's rule would block it:** the teammate-in-doubt mix at RB (2022, z -2.08) and for RB, WR and TE together (2022, z -2.32). Nobody switched it off; it needs a guard entry or a re-walk, the same question as RB's split.
- **Already recovered:** RB's share split (on, PR 138), RB joining later weeks (on, mean basis), QB and TE on our own model (owner overrides), triggered recency at TE, the share denominator, the level-shift table (off, as the blocked change wanted), the replay's nine (a sibling of each idea passed anyway).
- **Class c is empty:** no registered verdict met a pooled bar and missed the season count by exactly one season with nothing below -2. The rows at 3 of 6 all fail a pooled or targeted condition too (list below).
- **Two caveats on the known pair:** RB's split and the WR recent-targets input were recorded passes whose pooled z sat just under the sound path's -1 (-1.12 and -1.0002). The season is the only failure the re-score names, but neither was a clean pass on every other bar.

## 2. Looked at, not only the season

These also fail a pooled or targeted condition, or were never a rejection. One line each.

- level_shift_full_check / table_vs_constant (all): pooled z -2.52 under -1; the count applies only to the 2-SE and small-win paths, and the pooled gain is not over 2 SE; 3 of 6 won or tied, none below -2. (`reports/registry/level_shift_full_check.jsonl`)
- WR and TE rain input (median-regression member) / rain1_xtgt_lvl (TE): not a rejection: a recorded pass on the sound path, which has no season count (recorded k 3; won or tied by z 6 of 6). (`reports/registry/research_rain_blend.jsonl`)
- Rule 1 share split by games played, served number / split (WR): pooled z -1.37 under -1; 2024 z -3.288. (`reports/registry/share_split_r4_rebuild_20261223.jsonl`)
- Derived Base priors (R4), served number / r4 (TE): pooled z -2.36 under -1; targeted rows z -1.68 under -1; the count applies only to the 2-SE and small-win paths, and the pooled gain is not over 2 SE; 3 of 6 won or tied, none below -2. (`reports/registry/share_split_r4_rebuild_20261223.jsonl`)
- Share split by games at RB on top of WR/TE split and R4, served number / rbsplit (RB): not a rejection: a recorded pass on the sound path, which has no season count (recorded k 3; won or tied by z 4 of 6). (`reports/registry/share_split_r4_rebuild_20261223.jsonl`)
- hi_line_implied / nested_pooled (all): pooled z -1.09 under -1; targeted rows z -1.04 under -1; the count applies only to the 2-SE and small-win paths, and the pooled gain is not over 2 SE; 3 of 6 won or tied, none below -2. (`reports/registry/stage6_blend_cuts.jsonl`)
- triggered_recency / grid pick 2021-25 per position (WR): not a rejection: a recorded pass on the sound path, which has no season count (recorded k 3; per-season z not saved). (`reports/registry/triggered_recency_20261216.jsonl`)
- wr_input_end_zone / ez_x_imp (all): pooled z -2.02 under -1; 2024 z -2.487. (`reports/registry/wr_fix_20261216.json`)
- Red-zone zero-fill at WR (rz_window zero_fill WR): 2025 z -2.2 is the one season below -2, but the changed rows are also worse (z -1.3); pooled -0.03% z -0.94. (`reports/research_rz_window.md`)
- Healthy-share k2 at RB: targeted rows z -1.4 and 2 of 6; 2026 level. (`reports/research_healthy_share.md`)
- Hurt family, later weeks: soft tissue: 2021 z -3.63 is the one season below -2, but pooled z -1.65 fails too (-9.9%). (`data/returns_params.json`)
- Hurt family, later weeks: ankle, hamstring, knee: two or three seasons below -2 and pooled z -2.93 / -1.96 / -4.18. (`data/returns_params.json`)
- Blitz share at RB: 2026 z -2.39, with pooled z -1.44 and targeted z -1.74. (`reports/research_blitz_share.md`)
- RB median fit (3 Dec research table): worse on 2026 and under 2 SE (z 1.81); adopted later on the owner's word. (`reports/research_median_fit.md`)
- QB own-model switch on today's code (round 3 regen, not committed): 3 of 6 won or tied as well as 2023 z -2.04. (`reports/season_rule_round3.md`)
- Diagnostics that fail only on the latest season (never adoptable): qc_dvol WR cell, qc_d, qc_qvol, l5_for_l4, served_045, window_only TE, rb_split10, te_x10, rb_keyf, nonstarters_only_mean, rb_rec_out, rb_level_shift: not a registered primary; several also miss the count. (`reports/season_rule_rescore.md`)
- stage11 Base priors, 15 nested picks: each fails first on the pooled bar (z -1.8 to +1.6), sound path closed. (`reports/registry/stage11_base_priors.json`)
- MIN_START_GAIN at the derived q: the derived value is today's 0.3: nothing to decide. (`reports/redo_r2_bars_rungs.md`)

## 3. Not settled in this part

- rz_vacated_RB rb_v10f (pooled z -0.15) and rz_window ALL (z 0.03): the registry line kept a pooled z only; per-season rows need the rz walk re-run (.cache/rz_window_side.json is gone).
- Five older own-model switch tables (K, QB, K, RB, K in research_k_2026_12.json and research_median_fit.json): only the verdict was saved; the table the switch is judged on (reports/own_model.json) has every season and only QB 2023 below -2.
- wr_player_effect_pe30_lt8: season count and 2026 z not read; a shadow challenger, never promoted.
- te_conditional_shares live state: code path not traced in this task.
- Reports before the registry: searched by words (latest-season, 2026, 3 of 6 with pooled z over 2), not table by table; 110 reports mention a season condition.

