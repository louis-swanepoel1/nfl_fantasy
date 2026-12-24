# Season rule: past verdicts re-scored (24 Dec 2026)

Owner, 24 Dec 2026: "2026 should not be the final call every time"; "Equal season, veto only if clearly worse"; past verdicts: "Re-score, then ask me". This is the re-score. **Nothing is switched on or off and no saved registry line is changed.** Rule `season-equal-2026-12-24`, registered before this ran in `reports/registry/season_rule_20261224.jsonl` (primary `season_equal_block_z2`); script `scripts/dev/seasonrule/rescore.py`; rows `reports/season_rule_rescore.json`; new verdicts `reports/registry/season_rule_rescore.jsonl`.

**Read:** 70 registry files written by `protocol.Registry` (plus 30 files in other formats, listed at the end) on origin/main and the pushed claude branches (183 refs, each file once), holding 206 primary variants and 141 recorded pass/fail decisions (68 fails, 73 passes; the other primaries derived a constant and recorded no verdict). **Candidates** (failed only on a latest-season condition): 4. **Flips: 3**, of which one would change a number (later-week RB); the other two are already live under the owner's own switch rule. **Undetermined** (per-season numbers not saved): 1; a further 20 fails did not save why they failed in the registry line (15 of them settled by hand as not candidates, below). **Reverse flips** (recorded passes the new rule would fail): 3; 40 more passes kept no per-season numbers and cannot be re-checked from the line.

The clause every season now meets: a win or tie (z at least -1) in 4 of 6 seasons, and no season, 2026 included, clearly worse (z below -2). Season columns below are z by season, 2021 / 2022 / 2023 / 2024 / 2025 / 2026.

## Flips and candidates

### later_r1_flat / flat_030_rbwr (both legs): FLIPS to pass

- **Miss size (MAE):** mean leg, rest-of-season sums 9.424 to 9.336, +0.88% (z 7.0); median leg, weekly 4.7799 to 4.7633, +0.32% (z 6.0).
- **Pick-right, close pairs:** mean leg +2.50 points (z 6.3); median leg +2.29 points (z 5.6).
- **Old verdict:** failed. The condition that failed: registered rule: median: check 3 RB 2026 z >= -1.
- **New verdict:** passes (registered rule). Each latest-season condition read as the season clause:

| Rows | z by season, 2021 to 2026 | Won or tied | Below -2 | Clause |
|---|---|---|---|---|
| mean: protocol's own season condition (all ros_sum rows) | +2.61 / +4.16 / +5.48 / +2.83 / +2.27 / +0.56 | 6 of 6 | none | pass |
| mean: check 3 RB 2026 z >= -1 | +2.03 / +3.53 / +1.63 / +2.69 / +1.32 / -1.00 | 6 of 6 | none | pass |
| mean: check 3 WR 2026 z >= -1 | +1.94 / +1.57 / +4.83 / +2.07 / +2.05 / +0.87 | 6 of 6 | none | pass |
| median: protocol's own season condition (all weekly rows) | +1.78 / +4.21 / +3.47 / +3.52 / +1.33 / +0.40 | 6 of 6 | none | pass |
| median: check 3 RB 2026 z >= -1 | +0.14 / +4.34 / +1.99 / +3.54 / +0.30 / -1.64 | 5 of 6 | none | pass |
| median: check 3 WR 2026 z >= -1 | +2.10 / +1.74 / +2.89 / +2.06 / +1.28 / +1.41 | 6 of 6 | none | pass |

- **Expected realised gain:** mean leg +0.61% (2-SE, x0.69); median leg +0.05% (small win, x0.15).
- **Where it lives:** `later_weeks.DERIVED_R1_FLAT` (branch claude/later-r1-flat): OFF.
- **What switching it on would change:** Weeks after next: an RB's and a WR's number leans 30% toward the Base model (RB starters move 0.40 points a week on average, 1.1 at the 95th percentile; a rest-of-season sum about 1.2). Future lineups, rest-of-season values, waiver and trade ranks read it. Nothing moves this season: no week after next is left.
- Source: `reports/registry/later_weeks_r1_flat.jsonl` on `claude/later-r1-flat` (not on main).

### PART_N / PART_N: derived per position, by cell (by_position.TE): undetermined

- **Miss size (MAE):** TE, proposed 2 against today's 4: pooled +0.01% (z +0.4); 2026 -0.03% (z -1.1); targeted rows (teammate out) z +1.0.
- **Pick-right, close pairs:** not saved.
- **Old verdict:** failed. The condition that failed: sound: 2026 z >= -1.
- **New verdict:** not decided. Each latest-season condition read as the season clause:

| Rows | z by season, 2021 to 2026 | Won or tied | Below -2 | Clause |
|---|---|---|---|---|
| 2026 z >= -1 | per-season z not saved | ? of ? | none | unknown |

- **Expected realised gain:** about 0.
- **Where it lives:** `own_model.DERIVED_R4` / `R4_VALUES`: TE's values were dropped on the owner's word (23 Dec); RB and WR are on.
- **What switching it on would change:** Nothing unless TE's Base priors are reopened: it would set the share-denominator window to 2 games at TE.
- Source: `reports/registry/redo_r4_base_priors.jsonl` on `claude/derive-constants` (also on main).

### triggered_recency / grid pick 2021-25 per position (TE): FLIPS to pass

- **Miss size (MAE):** TE -0.01% (z -0.3); moved rows z -0.3.
- **Pick-right, close pairs:** not saved.
- **Old verdict:** failed. The condition that failed: sound: sound: latest season (2026).
- **New verdict:** passes (sound). Each latest-season condition read as the season clause:

| Rows | z by season, 2021 to 2026 | Won or tied | Below -2 | Clause |
|---|---|---|---|---|
| sound: latest season (2026) | only the count and 2026 were saved (2026 z -1.10; the others at -1 or better) | 5 of 6 | none | pass |

- **Expected realised gain:** about 0 (sound path, x0.16).
- **Where it lives:** `blend_model.TRIGGER_RECENT_POS = ("RB", "WR", "TE")`: already ON at all three under the owner's rule (on unless clearly harmful).
- **What switching it on would change:** Nothing: it is already live. The protocol verdict beside the owner's rule now reads 'sound' at TE.
- Source: `reports/registry/triggered_recency_20261216.jsonl` on `claude/derive-constants` (also on main).

### share_denominator / part_n4: FLIPS to pass

- **Miss size (MAE):** served WR number -0.00% (z -0.2); targeted rows z +0.3.
- **Pick-right, close pairs:** not saved.
- **Old verdict:** failed. The condition that failed: sound: 2026 z >= -1.
- **New verdict:** passes (sound). Each latest-season condition read as the season clause:

| Rows | z by season, 2021 to 2026 | Won or tied | Below -2 | Clause |
|---|---|---|---|---|
| 2026 z >= -1 | -0.81 / +0.21 / +1.00 / +0.49 / +0.47 / -1.34 | 5 of 6 | none | pass |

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
leg +2.29 points (z 5.6).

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
| play_calib_qb_k / platt_level (QB) | claude/qb-in-doubt | registered checks: points_pooled_z_ge_-1; registered checks: points_targeted_z_ge_-1 | no numbers in the line |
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
| later_r1_flat_wr / flat_030_wr_mean (both legs) | claude/later-r1-flat | its registration calls it exploratory / chosen after an earlier round | not decided from saved numbers; never adoptable |
| 730 other non-primary result lines in the same files | | registered as diagnostics | not re-scored |

## Reverse flips: recorded passes the new rule would fail (diagnostic `reverse_flips`)

The new rule is stricter in two places: any past season below z -2 blocks, and the sound path now needs 4 of 6 seasons won or tied. **Nothing is switched off.**

| Name | Branch | Recorded path | What blocks now | z by season, 2021 to 2026 | On today? |
|---|---|---|---|---|---|
| Rule 1 share split by games played, served number / split (RB) | claude/derive-constants | 'sound' by its own read (the line's sound_z_ok flag is False) | clearly worse in 2025 (z -2.098) | -0.16 / -0.64 / -0.93 / +0.37 / -2.10 / +0.90 | `model.SHARE_SPLIT_POS` is WR and TE: OFF at RB (the cell that fails), on at WR/TE by the owner's word |
| triggered_recency / grid pick 2021-25 per position (WR) | claude/derive-constants | sound | wins or ties in 3 of 6 (needs 4) | only the count saved: 3 of 6 won or tied, 2026 z +2.05 | `blend_model.TRIGGER_RECENT_POS = ("RB", "WR", "TE")`: already ON at all three under the owner's rule (on unless clearly harmful) |
| wr_input_recent_targets / xtgt_l4 | claude/derive-constants | 'sound' by its own read (the line's sound_z_ok flag is False) | clearly worse in 2022 (z -2.433) | +0.11 / -2.43 / -0.03 / -0.08 / +0.75 / +0.01 | OFF: `reports/wr_fix.md` left it out as level ('the member already reads the last-4 share') |

40 more recorded passes saved no per-season z (or only a count with a past season below -1 whose z was not kept), so a past-season block cannot be ruled in or out from the line:

| Registry file | Branch | Passes not re-checkable |
|---|---|---|
| blitz_share_20261204_results.jsonl | claude/derive-constants | 1 |
| card_range_spread.jsonl | main | 6 |
| derive_next_weight.jsonl | claude/later-r1-flat | 1 |
| derive_qb_priors.jsonl | claude/derive-constants | 2 |
| hurt_this_week.jsonl | claude/derive-constants | 2 |
| keeper_last6.jsonl | claude/keeper-last6 | 1 |
| later_weeks_base_avg.jsonl | claude/later-r1-flat | 1 |
| qb_in_doubt_cut.jsonl | claude/qb-in-doubt | 1 |
| redo_r2_bars_rungs.jsonl | claude/derive-constants | 6 |
| redo_r4_base_priors.jsonl | claude/derive-constants | 11 |
| research_rz_weight.jsonl | claude/derive-constants | 2 |
| rz_window_20261215.json | claude/derive-constants | 2 |
| teammate_doubt.jsonl | claude/derive-constants | 3 |
| triggered_recency_20261216.jsonl | claude/derive-constants | 1 |

## How much rests on the cut (diagnostic `block_z_sensitivity`)

| Block cut | Flips | Reverse flips |
|---|---|---|
| -1.5 | 2: triggered_recency / grid pick 2021-25 per position (TE); share_denominator / part_n4 | 5: Rule 1 share split by games played, served number / split (RB); Derived Base priors (R4), served number / r4 (WR); Share split by games and derived Base priors together, served number / both (RB); triggered_recency / grid pick 2021-25 per position (WR); wr_input_recent_targets / xtgt_l4 |
| -2.0 (the rule) | 3: later_r1_flat / flat_030_rbwr (both legs); triggered_recency / grid pick 2021-25 per position (TE); share_denominator / part_n4 | 3: Rule 1 share split by games played, served number / split (RB); triggered_recency / grid pick 2021-25 per position (WR); wr_input_recent_targets / xtgt_l4 |
| -2.5 | 3: later_r1_flat / flat_030_rbwr (both legs); triggered_recency / grid pick 2021-25 per position (TE); share_denominator / part_n4 | 1: triggered_recency / grid pick 2021-25 per position (WR) |

Under the old rule (the latest season a veto, no block on past seasons) every row above reads as recorded: 0 flips, 0 reverse flips.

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
| play_calib_qb_k_diagnose.json | claude/qb-in-doubt | yes | no | numbers file beside a registry of the same name, or a note; no verdict of its own |
| player_effect_banded.json | claude/derive-constants | yes | yes | read by hand: a shadow challenger's registration (never promoted); no verdict to re-score |
| prospect_profile_20261204.json | claude/derive-constants | yes | yes | numbers file beside a registry of the same name, or a note; no verdict of its own |
| prospect_profile_20261204_results.json | claude/derive-constants | yes | no | numbers file beside a registry of the same name, or a note; no verdict of its own |
| qb_in_doubt_cut.json | claude/qb-in-doubt | no | yes | read by hand: diagnostic served_045 fails the small-win path only on 2026; the primary passed |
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
- Rules outside `protocol.verdict` that still read the latest season on their own (`own_model.switch_verdict`, `returns_fit.week_verdict` / `later_verdict`) were not re-scored here: their saved verdicts are not in `reports/registry/`.

## Questions for the owner

1. **RB joins WR in later weeks for 2027?** Registered primary `flat_030_rbwr` now passes: RB+WR together, rest-of-season sums +0.88% (z 7.0), weekly +0.32% (z 6.0), pick-right +2.5 points; RB alone +1.02% on sums (z 5.0), seasons 2021-25 all up, 2026 z -1.0 (sums) and -1.6 (weekly). Off until you say.
2. **If RB joins: mean basis only (as wired) or both bases (what the registered rule says when both legs pass)?** Median leg: weekly +0.32%, expected realised +0.05%; mean leg: sums +0.88%, expected realised +0.61%.
3. **Triggered recency at WR stays on?** It is on under your rule (on unless clearly harmful: pooled z -0.35, moved rows z +0.09). Under the new season count the protocol's sound path fails it: 3 of 6 seasons won or tied (needs 4); 2026 z +2.05.
4. **Nothing to decide, for the record:** the WR recent-targets input (`xtgt_l4`, recorded 'sound', pooled -0.00%, z -1.0) and the RB share split by games (recorded 'sound', pooled z -1.12) would both now fail on a past season (2022 z -2.43; 2025 z -2.10). Both are already off.
5. **Re-check the 40 recorded passes that kept no per-season numbers?** A past season below z -2 cannot be ruled out from their registry lines (list in "Reverse flips"); a re-run that saves `protocol.verdict`'s seasons would settle each.
6. **Re-run the one undetermined cell (TE's PART_N, share-denominator window 2 against 4) to save per-season numbers?** It failed only on 2026 (z -1.1; pooled +0.01%, z +0.4; teammate-out rows z +1.0). You dropped TE's R4 values on 23 Dec, so this matters only if TE's priors are reopened.
7. **Should the rules outside `protocol.verdict` follow?** `own_model.switch_verdict` (own model vs Sleeper) and `returns_fit`'s hurt-family verdicts still treat the latest season as a veto.
8. **Keep 'no 2026 rows' as a failure?** Kept as registered; no re-scored verdict turned on it.

