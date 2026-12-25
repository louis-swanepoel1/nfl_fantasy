# One-season blocks: what one season kept out (25 Dec 2026)

> Owner, 25 Dec 2026: "Like we found the running back rule that was kept out because only a singular season didn't match it. I want to know what other rules were also negated because of a similar effect. It should actually just be a trigger in future seasons if it could be the same, rather than throwing that specific set of data away and not incorporating it because of one season that did not align with what we projected or built in. Please do an investigation on that, on what we missed."

Research only: nothing live changed, no switch moved, nothing scored or fitted in this part. Registered before any score in `reports/registry/one_season_blocks.jsonl` (primary `adopt_and_guard_single_season`; this part is the diagnostic `inventory_one_season_only`). Items and every number: `reports/one_season_blocks_inventory.json`, written by `scripts/dev/oneseason/inventory.py`.

## 1. The inventory: lead table

**20 items** where one season decided: 7 blocked by one season below z -2 (class a), 11 stopped by the old latest-season veto (class b), 0 that missed the season count by exactly one with all else met (class c), 8 owner calls that followed a one-season block (class d; an item can sit in two classes). Read from 267 re-scored registry rows, the own-model switch and hurt-family verdicts, the 25 Dec gap re-score and the older reports.

Gain is % of the error, + = misses by less (the sign was checked in each source). Seasons are z for 2021 / 2022 / 2023 / 2024 / 2025 / 2026, each one season among six; n/s = not saved. "z now" and "recommendation" are filled by the later parts.

| What | Class | Pooled gain (z) | Seasons z, 2021 to 2026 | Pick-right, close pairs | Blocking season, z then | z now | Live? | Recommendation |
|---|---|---|---|---|---|---|---|---|
| Teammate-in-doubt mix, RB, WR and TE together (RB+WR+TE) | a | -0.010% (z -0.36) | -1.22 / -2.32 / +0.01 / +1.68 / -0.28 / +1.23 | not saved by the run | 2022, -2.32 | -1.97 (re-read): **noise** | ON: with_without.MIX = True | pending |
| Teammate-in-doubt mix at RB (the row's number is the mix of teammate plays / sits) (RB) | a | -0.00% (z -0.07) | -1.16 / -2.08 / +0.50 / +0.62 / +0.13 / +2.05 | not saved by the run | 2022, -2.08 | -1.47 (re-read): **noise** | ON: with_without.MIX = True, MIX_POS = ('RB', 'WR', 'TE') | pending |
| A QB hurt in the game just played reads the hurt family's chance this week (QB) | a+d | Brier 0.2667 -> 0.2158, gain 0.0508, n 90 (z +1.37) | +0.82 / +0.50 / +1.26 / +1.88 / -2.57 / -0.24 | not saved (0 QB points rows) | 2025, -2.57 | -2.57 (re-read): **still blocked** | OFF | pending |
| QB on our own model against the live (matrix) design (QB) | a+d | +0.10% (z +0.17) | +1.10 / +2.43 / -2.04 / -1.09 / +1.02 / -0.79 | not saved | 2023, -2.04 | -2.04 (re-read): **real** | ON | pending |
| RB share split by games played (targets 0.75 season from the 4th healthy game, carries 0.35 from the 6th) (RB) | a+d | -0.014% (z -1.12) | -0.16 / -0.64 / -0.93 / +0.37 / -2.10 / +0.90 | all pairs 59.22% -> 59.21%; close pairs 54.31% -> 54.28% | 2025, -2.098 | -0.63 (3 seeds): **noise** | ON | pending |
| WR input: last-4 target share x the team's expected targets (the McConkey case) (all) | a | -0.00% (z -1.00) | +0.11 / -2.43 / -0.03 / -0.08 / +0.75 / +0.01 | not saved | 2022, -2.433 | -3.04 (3 seeds): **real** | OFF | pending |
| WR triggered recency in its 16 Dec form (flat 0.10 on every moved row); a diagnostic, not the served form (WR) | a | -0.009% (z -0.49) | -0.22 / -1.22 / -2.46 / +1.59 / -1.08 / +1.90 | close pairs 53.24% -> 53.20% | 2023, -2.46 | -2.46 (recorded, not walked again): **still blocked** | not served in this form since 23 Dec; the served form (0.5 on a QB change) is ON and passes | pending |
| Weeks after next: RB and WR lean 30% toward the Base model (failed on RB's 2026 cell of the median leg) (RB+WR) | b+d | +0.88% (z +6.98) | +0.14 / +4.34 / +1.99 / +3.54 / +0.30 / -1.64 | close pairs: mean leg +2.50 points (z 6.3), median leg +2.29 points (z 5.6) | 2026, -1.64 | -1.64 (recorded, not walked again): **noise** | PARTLY ON | pending |
| RB later weeks from our own model (1 Dec test), read by position (RB) | b | +1.47% (z +5.10) | only 2026 saved: -0.85% (z -1.03) | not saved | 2026, -1.03 | -1.03 (recorded, not walked again): **noise** | ON | pending |
| The forward replay's nine adoptions the old veto stopped: RB expert-rank inputs (4 variants), RB usage spikes (3), RB spikes last snaps, TE median shift interpolated (RB, TE) | b | +0.63% (pooled z 2.0 to 2.9 each) | latest seen season z -0.03 to -1.16 | not in the pool | latest seen (2023 or 2025), -1.16 | -1.16 (recorded, not walked again): **noise** | the ideas are in | pending |
| Share denominator counts the games he took part in (WR, TE) (all) | b | -0.00% (z -0.21) | -0.81 / +0.21 / +1.00 / +0.49 / +0.47 / -1.34 | not saved | 2026, -1.34 | -1.33 (recorded, not walked again): **noise** | ON | pending |
| Conditional shares (teammate out again) at TE (TE) | b | -0.070% (z -0.90) | only 2026 saved: z -1.8 | not saved | 2026, -1.80 | -1.80 (recorded, not walked again): **noise** | not settled here | pending |
| TE share-denominator window 2 games against 4 (by_position.TE) | b+d | +0.010% (z +0.40) | n/s | re-walk: close pairs 53.75% -> 53.81% | 2026, -1.10 | -0.88 (re-read): **noise** | OFF: own_model.R4_VALUES['PART_N'] has no TE (TE reads 4) | pending |
| Pooled trigger weight derived as -0.025 against today's 0.10 (RB+WR+TE) | b | -0.001% (z +0.00) | only 2026 saved: -0.058% (z -1.5) | not saved | 2026, -1.50 | -1.50 (recorded, not walked again): **noise** | OFF: today's 0.10 stays (blend_model) | pending |
| Triggered recency at TE (weight 0.10 on moved rows) (TE) | b | -0.010% (z -0.28) | n/s | not saved on the 16 Dec line; re-walk 56.16% -> 56.10% close pairs | 2026, -1.10 | -1.10 (recorded, not walked again): **noise** | ON: blend_model.TRIGGER_RECENT_POS = ('RB', 'WR', 'TE') | pending |
| Switching WR's level-shift table off (back to the constant shift), as the change (WR) | b | +0.065% (z +2.50) | +1.90 / +1.40 / +0.70 / +1.20 / +0.50 / -0.40 | not saved | 2026, gain -0.0008 points (z -0.4) | -0.40 (recorded, not walked again): **noise** | the blocked change is in effect | pending |
| WR player effect on rows under 8 points (shadow challenger pe30_lt8), on the league-scored champion (WR) | b | +0.13% (z +2.10) | not saved in the line read; 'worse on 2026' | not saved | 2026, n/s | not re-read (not settled: 2026's z was never saved) | OFF: shadow challenger, never promoted | pending |
| Weekly expert rank as a quarter-weight WR member of the blend (scrape at most 3 days old) (WR) | b+d | +0.31% (z +3.80) | only 2026's z was saved (-1.1); wins or ties 5 is read from the gains (2025 -0.02% counted a tie), not saved | not saved | 2026, -1.10 | -1.10 (recorded, not walked again): **noise** | OFF: no rank at WR (CLAUDE.md 'Expert ranks: one use only') | pending |
| Traded or released opposing linemen counted as gone (ol_out part of 'gone, not out') (DEF) | d | -0.001% (z -0.77) | only 2026 saved: -0.003% (z -1.54) | not saved | 2026, -1.54 | -1.54 (recorded, not walked again): **noise** | ON: def_absences.GONE_IN_MODEL | pending |
| TE on our own model (26 Nov): failed the switch rule only on 2026 (TE) | d | +0.350% (z +0.80) | only 2026 saved: -2.0% (z -1.8), later -1.3% (z -1.04) | not saved | 2026, -1.80 | +1.79 (recorded, not walked again): **noise** | ON | pending |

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

<!-- reread:start -->

## 4. Re-read of each blocking season (25 Dec 2026)

Diagnostic `blocking_season_reread`. Each blocking season read again on today's model and data; labels were fixed before any number. Gain + = misses by less (miss size, MAE vs actual fantasy points; the QB hurt chance is a Brier gain). Every scorer's control scored exactly 0. Numbers: `reports/one_season_blocks_reread.json`; driver and commands: `scripts/dev/oneseason/reread.py`.

**Result: 15 noise, 2 real, 2 still blocked, 0 not cheap** (19 one-season-only items; 7 were walked or read on today's store, 12 are labelled from the recorded number: 11 because that number is already above -2, so today's rule no longer blocks on it, and one form that is no longer served).

| What | Pooled now (miss size) | Seasons z now, 2021 to 2026 | Blocking season: z then -> now | Rows in it | Pick-right, close pairs | Label |
|---|---|---|---|---|---|---|
| RB share split by games (3 tree seeds, read from the 25 Dec run) | -0.008% / -0.007% / -0.002% (z -0.60 / -0.55 / -0.14) | -0.09 / -1.16 / -0.36 / +0.12 / -0.63 / +2.08 (seed median) | 2025: -2.10 -> -0.14 / -0.63 / -1.15, median -0.63 | 1380 | 54.37% -> 54.49% ; 54.52% -> 54.50% ; 54.35% -> 54.41% | **noise** |
| WR input `xtgt_l4` (3 tree seeds of today's WR store) | -0.006% / -0.005% / -0.005% (z -1.44 / -1.30 / -1.35) | +0.82 / -3.04 / -0.47 / +0.57 / +0.48 / -0.71 (seed median) | 2022: -2.43 -> -3.02 / -3.04 / -3.11 | 2240 | 55.51% -> 55.52% ; 55.21% -> 55.13% ; 55.33% -> 55.29% | **real** |
| QB hurt-family chance this week (Brier) | Brier 0.2667 -> 0.2158, gain 0.0508 (z +1.37, 90 cases) | +0.82 / +0.50 / +1.26 / +1.88 / -2.57 / -0.24 | 2025: -2.57 -> -2.57 | **17** (thin) | no points rows | **still blocked** |
| QB on our own model against the live design | +0.050% (z +0.08), MAE 7.8972 -> 7.8932 | +1.10 / +2.43 / -2.04 / -1.09 / +1.02 / -1.13 | 2023: -2.04 -> -2.04 | 533 | 53.97% -> 53.49% | **real** |
| Teammate-in-doubt mix, RB, WR and TE together (served number, the 25 Dec re-walk) | -0.001% (z -0.05) | -0.16 / -1.97 / -0.05 / +1.16 / -0.23 / +1.29 | 2022: -2.32 -> -1.97 | 4183 | 53.25% -> 53.30% | **noise** |
| Teammate-in-doubt mix, RB (served number, the 25 Dec re-walk) | +0.016% (z +0.30) | -0.15 / -1.47 / +0.11 / +0.49 / +0.31 / +1.57 | 2022: -2.08 -> -1.47 | 1297 | 53.68% -> 53.79% | **noise** |
| TE share window 2 games against 4 (Base model re-walked) | +0.008% (z +0.71) | -0.33 / +1.55 / +2.90 / -1.62 / +0.08 / -0.88 | 2026: -1.10 -> -0.88 | 612 | 55.92% -> 55.80% | **noise** |
| WR triggered recency in its 16 Dec form (flat 0.10 on every moved row) (recorded) | -0.009% (z -0.49) | -0.22 / -1.22 / -2.46 / +1.59 / -1.08 / +1.90 | 2023: -2.46 -> -2.46 | n/s | n/s | **still blocked** |
| Weeks after next: RB and WR lean 30% toward the Base model (recorded) | +0.880% (z +6.98) | +0.14 / +4.34 / +1.99 / +3.54 / +0.30 / -1.64 | 2026: -1.64 -> -1.64 | n/s | n/s | **noise** |
| Triggered recency at TE (weight 0.10 on moved rows) (recorded) | -0.010% (z -0.28) | only the blocking season saved | 2026: -1.10 -> -1.10 | n/s | n/s | **noise** |
| Share denominator counts the games he took part in (WR, TE) (recorded) | -0.000% (z -0.21) | -0.81 / +0.21 / +1.00 / +0.49 / +0.47 / -1.34 | 2026: -1.33 -> -1.33 | n/s | n/s | **noise** |
| Weekly expert rank as a quarter-weight WR member of the blend (recorded) | +0.310% (z +3.80) | only the blocking season saved | 2026: -1.10 -> -1.10 | n/s | n/s | **noise** |
| Switching WR's level-shift table off (recorded) | +0.065% (z +2.50) | +1.90 / +1.40 / +0.70 / +1.20 / +0.50 / -0.40 | 2026: -0.40 -> -0.40 | n/s | n/s | **noise** |
| RB later weeks from our own model (1 Dec test) (recorded) | +1.470% (z +5.10) | only the blocking season saved | 2026: -1.03 -> -1.03 | n/s | n/s | **noise** |
| Conditional shares (teammate out again) at TE (recorded) | -0.070% (z -0.90) | only the blocking season saved | 2026: -1.80 -> -1.80 | n/s | n/s | **noise** |
| Pooled trigger weight derived as -0.025 against today's 0.10 (recorded) | -0.001% (z +0.00) | only the blocking season saved | 2026: -1.50 -> -1.50 | n/s | n/s | **noise** |
| The forward replay's nine adoptions the old veto stopped (recorded) | +0.630% (z 2.0 to 2.9) | only the blocking season saved | latest seen: -1.16 -> -1.16 | n/s | n/s | **noise** |
| TE on our own model (failed the switch rule on 2026 alone in November) (recorded) | +2.730% (z +5.59) | +1.07 / +3.44 / +5.08 / +1.56 / +0.88 / +1.79 | 2026: -1.80 -> +1.79 | n/s | n/s | **noise** |
| Traded or released opposing linemen counted as gone (recorded) | -0.001% (z -0.77) | only the blocking season saved | 2026: -1.54 -> -1.54 | n/s | n/s | **noise** |

**What the re-read says, item by item:**

- **RB share split: noise.** 2025 read -2.10 once (split alone, one seed, the 23 Dec build). On the build it shipped on, three tree seeds read -0.14 / -0.63 / -1.15. The same arm refitted on another seed moves 2025 by z +2.35 with no change at all, so one seed cannot carry a -2. It is on, with the season guard remembering 2025.
- **WR recent-targets input `xtgt_l4`: real, and no longer only the season.** 2022 reads -3.02 / -3.04 / -3.11 on three seeds of today's WR store (2240 rows; bootstrap 90% interval of the 2022 gain -0.0029 to -0.0009 points, wholly below 0). Pooled it now reads z -1.44 / -1.30 / -1.35, under the sound path's -1 on every seed, and it wins or ties 3 of 6. The input has no trees, so the seeds barely move it. The move is tiny: a top-36 WR's number moves 0.012 points on average, 0.045 at the 95th percentile. **Leave it off**: this is the one case where the season was not a fluke.
- **QB hurt-family chance this week: still blocked, and thin.** Nothing moved (deterministic): 2025 z -2.57 on **17 cases** (one of the 17 played, 6%, where the family said 42%; interval -0.175 to -0.028). The other five seasons hold 20, 11, 22, 13, 7 cases and all but 2026 read above 0; pooled the Brier gain is 0.0508 (z +1.37, 90 cases, interval -0.011 to +0.115). Under 300 rows a season it can never be called real or noise by a season's z: this is the clearest candidate for the owner's 'adopt and remember the season' wording, and the hardest to watch (section 5).
- **QB on our own model: real, and today it also misses the season count.** 2023 reads -2.04 again (533 rows, interval -0.316 to -0.038 points, below 0). On today's rows the pooled gain is +0.05% (z +0.08), 2026 now reads -1.13 (was -0.79), and it wins or ties 3 of 6 (needs 4). Close pairs go 53.97% -> 53.49%. It is on by the owner's standing rule (30 Nov, repeated 24 Dec), not by the score.
- **Teammate-in-doubt mix: noise on the served number, by a hair for the three positions together.** 2022 reads -1.97 together and -1.47 at RB (then -2.32 and -2.08 on the 7 Dec Base number). On the Base number alone 2022 still reads -2.21 together. Pooled it is level, and close pairs tick up. It stays on; a guard entry is optional (section 5).
- **TE share window 2 against 4: noise.** All six seasons now saved: -0.33 / +1.55 / +2.90 / -1.62 / +0.08 / -0.88; pooled +0.008% (z +0.71), 3 of 6 won or tied, no season below -2. It passes today's sound path on the season check (its teammate-out rows read z +1.0 on 23 Dec). A level result: a TE's number moves 0.019 points on average. Off because the owner dropped TE's R4 values on 23 Dec.
- **WR triggered recency, flat 0.10 form: still blocked, and moot.** Not walked again: that form is not served. The served form's worst season is -1.72.
- **The eleven labelled noise from the recorded number:** each blocking season already reads above -2, so today's rule does not block on it. Eight are on or in effect, TE's conditional shares were not traced in the code, and two are off for another reason: the WR rank member (the owner's ranks rule) and the derived trigger weight (level, nothing to gain). These are recorded reads, not new walks.
- **Not labelled:** the WR player effect `pe30_lt8` (2026's z was never saved; a shadow challenger; not a one-season-only item).

**Limits.** WR seeds 2 and 3 were refitted for this read (about 24 CPU-minutes each, scratch only). The mix and RB split numbers are read from the 25 Dec runs, not walked a second time. `te_conditional_shares`, `later_weeks_rb_1dec`, `def_gone_linemen` and `triggered_recency_te` have only their blocking season saved. Nothing here needed a rebuild over 2 CPU-hours.

## 5. What adopting with a guard needs, item by item

Diagnostic `guard_entry_and_switch_needs`. Nothing below is built; `data/season_guard.json` is not created or edited here. The guard
(`scripts/season_guard.py` on `claude/season-guard-integrate`) compares |off - actual| with |on - actual| each graded week and tells
the owner when a season is below z -2 from the 6th graded week. Today it can read one switch kind, `share_split_pos`. Minutes and
file counts below are estimates, except RB's.

| Item | Needs a guard entry? | New switch kind | Where the 'off' number comes from | Extra Actions minutes a month | Can the guard watch it? |
|---|---|---|---|---|---|
| RB share split | has one (PR 140) | none (`share_split_pos`) | a second RB model, 23 files, 4.1 MB on blend-train | 77 to 102 (measured) | yes, about 1,100 to 1,400 RB rows a season |
| WR input `xtgt_l4` | no: it is real and fails pooled; stays off | `blend_input` | WR's median-regression member fitted without the column, 1 file about 1 MB | about 2 to 5 | yes, if ever adopted (about 2,300 rows a season) |
| QB hurt chance this week | yes, if the owner adopts it | `hurt_served_week_pos` | nothing to train: off is chance 0, on is the published chance in the ledger | 0 | **not as built**: about 15 cases a season, about 5 by the 6th graded week |
| QB on our own model | yes (on by override, 2023 is real) | `own_switch_pos` | the matrix design's QB number, a benchmark each build computes; the ledger row must keep it | 0 | yes, about 31 QB rows a week, 190 by week 6 |
| Teammate-in-doubt mix | optional (2022 reads -1.97, above -2) | `mate_mix_pos` | the row's number less the ledger's `mate_doubt` line | 0 | yes, but only about 500 rows a season move (145 at RB) |
| TE share window 2 | no: no season below -2 | `r4_value` | a second TE model (TE's matrix is 44% of RB's size), about 10 files | about 35 to 45 | yes |
| Later weeks, median basis | no: 2026 reads -1.64 | `later_weeks_flat` | the later-week number without the lean, kept in the ledger | 0 | only if the ledger freezes later-week numbers |

**Entries as they would read** (text only; `rule.z` is `protocol.SEASON_BLOCK_Z`):

```json
{"id": "qb_hurt_this_week", "label": "QB hurt-game chance", "pos": "QB", "adopted": "<date>", "owner": ["<his words>"],
 "remembers": {"season": 2025, "pair": "0->family", "z": -2.57},
 "rule": {"kind": "monitor", "min_weeks": 6, "z": "protocol.SEASON_BLOCK_Z", "rows": "all"},
 "switch": {"kind": "hurt_served_week_pos", "remove": ["QB"]}, "seasons": {}}
{"id": "qb_own_model", "label": "QB own model", "pos": "QB", "adopted": "2026-11-30", "owner": ["Everything should use our own model. Always."],
 "remembers": {"season": 2023, "pair": "live->own", "z": -2.04},
 "rule": {"kind": "monitor", "min_weeks": 6, "z": "protocol.SEASON_BLOCK_Z", "rows": "all"},
 "switch": {"kind": "own_switch_pos", "remove": ["QB"]}, "seasons": {}}
{"id": "mate_in_doubt_mix", "label": "Teammate-in-doubt mix", "pos": "RB,WR,TE", "adopted": "2026-12-07", "owner": ["<his words>"],
 "remembers": {"season": 2022, "pair": "off->mix", "z": -1.97},
 "rule": {"kind": "monitor", "min_weeks": 6, "z": "protocol.SEASON_BLOCK_Z", "rows": "all"},
 "switch": {"kind": "mate_mix_pos", "remove": ["RB", "WR", "TE"]}, "seasons": {}}
```

**What each needs to switch on or be watched:**

- **QB hurt chance this week (off today).**
  - *Switch:* `data/returns_params.json` `hurt_served.week.pos.QB.served`, written only by `returns_fit.py hurt-served`. `returns_fit.week_verdict` blocks QB on 2025, so the rule needs the guard exception (a season remembered instead of blocking) or an owner override beside the table. No Blend input changes, no `FIELDS_VERSION` bump, no blend-train rebuild.
  - *Guard:* needs a Brier form of the rule (d = (0 - played)² - (chance - played)², clustered by team-game) and `APPLIED["hurt_served_week_pos"]` reading the served table. With 7 to 22 cases a season the 6-week rule will hold about 5 cases and cannot fire with any meaning. Honest options: count cases across seasons (fire once 30 new cases read below -2), or tell the owner the running tally ("1 of 17 played, said 42%") without a z.
  - *Tests:* the served table with QB on; a hurt-pending QB priced at the family's chance and his receivers on the fill-in mix; the Brier guard on synthetic cases; breaking the exception must fail.
  - *This week's boards:* not measured (no board built with it). It moves a card only when a QB who played his last game is listed Out or Doubtful before the report rules: about 15 cases a season.
- **QB on our own model (on).**
  - *Switch:* `data/own_switch.json` `positions.QB`, already true by `owner_overrides.QB`. Nothing to switch on.
  - *Guard:* `APPLIED["own_switch_pos"]`; the weekly job needs the matrix design's QB number for each graded row. The build computes it as a benchmark; the ledger row must keep it (one field), so no training minutes.
  - *Tests:* the switch kind's applied check; a guard path from ledger rows; an entry naming a position that is already off reads "switched off".
  - *Size:* a QB's number differs from the live design's by 1.46 points on average, 4.95 at the 95th percentile, so an 'off' word would move every QB card.
- **Teammate-in-doubt mix (on).**
  - *Switch:* `with_without.MIX` and `MIX_POS`. Nothing to switch on; no Blend input changes.
  - *Guard:* `APPLIED["mate_mix_pos"]`; 'off' is the row's number less the `mate_doubt` factor line the ledger already keeps (`with_without.MIX_FACTOR`), so no second model. Only rows with a key teammate in doubt move: about 500 a season, so a season's z is slow to form.
  - *This week's boards:* measured on 25 Dec by the mix re-walk: no start or sit changes on the 12 boards.
- **WR input `xtgt_l4` (off; recommendation: leave off).** If it were ever adopted: a new Blend input for WR's median-regression member at the light penalty (0.01), computed by `blend_live` from fields the row already has (`p_target_share_l4`, `om_xtgt_cq`, `om_tsh_c`); `FIELDS_VERSION` 20 -> 21 and a WR rebuild on blend-train, both on the owner's OK only; tests for store-against-live parity of the field, the numpy-hidden run and the drift guard's column list. Board effect not measured; from the scoring rows a starter's number moves 0.012 points on average, 0.045 at the 95th percentile.
- **TE share window 2 (off; passes today's season check).** `own_model.R4_VALUES["PART_N"]["TE"] = 2`; it moves four Base inputs (`om_tsh`, `om_xtgt_q`, `om_xpts_q`, `om_xpts_imp_q`), so `FIELDS_VERSION` moves and TE's store and walk-forward file are rebuilt on blend-train, on the owner's OK only. Scored on the Base number only here; the served TE number was not scored. It is level (a TE moves 0.019 points on average, 0.061 at the 95th percentile), so there is little to gain.
- **RB share split (on).** Nothing more: the guard PR carries its entry; the 23 starting files go to blend-train after that PR merges (owner, 25 Dec).
- **Later weeks, RB and WR, median basis (not wired).** Passes today's rule (2026 z -1.64 and -1.00); `later_weeks.R1_FLAT_BASES` would gain `"median"`. It waits only for the owner's word; no Blend input changes.

**What the guard itself would need for more than one kind:** an `APPLIED` entry per kind above, a Brier form of `evaluate` for chances, and a rows floor beside `min_weeks` (the RB rule assumes about 75 rows a week; QB hurt has under one). The weekly job writes one pair file per entry; only the two model changes (RB split, and TE window if adopted) cost training minutes.

<!-- reread:end -->
