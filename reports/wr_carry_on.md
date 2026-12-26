# WR carry-over share on (owner, 26 Dec 2026): scored, shipped

**Decision: ships.** The pre-registered primary (`served_seedmean_on_vs_today_bthead`, the served WR number averaged
over tree seeds 1 and 2) passes the ship rule fixed before any score: `protocol.verdict` (with
`protocol.season_check`) returns the **sound path**, and no season 2021-26 is below z -2 (lowest 2025, z -0.67). No
season guard is needed; `data/season_guard.json` is untouched. On points the change is **level**: it moves WR's served
number less than a reseed alone does. It ships for the better target share (+1.40% of the share error, z +4.0,
`reports/wr_carryover_share.md`), not for points.

What it does: last season's games still count in a WR's target share from his 3rd healthy game this season, with
their weight fading to nothing by his 24th (`model.WR_CARRY_ON` True, `WR_CARRY_FORM` from game 3, c 0.4, fade to
game 24, last 17 games; WR only; `own_model.FIELDS_VERSION` 21). Owner's word, option card of 26 Dec 2026: "Switch on,
push when ready (Recommended)".

## Results first

- **Miss size (WR served MAE, the same 13,479 graded WR rows 2021 to 2026 Week 15, seed mean):** 4.4590 -> 4.4588,
  **+0.005%** (z +0.44). Won or tied in 3 of 6 seasons. Scored once, 13:10 SAST, recorded in the registry.
- **Close-pair pick-right** (pairs within 3 points among the control's top 36 WR a week): 54.91% -> 54.90%,
  **-0.02 points** (SE 0.06; 39,237 pairs). All pairs: 59.04% -> 59.05% (SE 0.04; 62,370 pairs).
- **2026 as one season among six:** +0.020% (z +0.59). No season is near the -2 block.
- **Seed noise for scale:** OFF refitted on seed 2 with no change at all moves MAE +0.027% (z +1.50), five times the
  carry-over's pooled move.

**By season** (2026 one season among six; a season blocks only below z -2):

| Season | MAE change | z | Close pairs, today -> on (points, SE) | All pairs (points, SE) |
|---|---|---|---|---|
| 2021 | -0.012% | -0.61 | 56.02% -> 55.98% (-0.04, 0.09) | -0.05 (0.07) |
| 2022 | +0.030% | +1.20 | 55.31% -> 55.37% (+0.06, 0.18) | +0.04 (0.10) |
| 2023 | +0.021% | +0.74 | 52.95% -> 53.05% (+0.10, 0.15) | +0.10 (0.07) |
| 2024 | -0.012% | -0.50 | 54.36% -> 54.27% (-0.09, 0.13) | +0.02 (0.09) |
| 2025 | -0.018% | -0.67 | 54.23% -> 54.11% (-0.12, 0.17) | -0.08 (0.11) |
| 2026 (to Week 15) | +0.020% | +0.59 | 57.10% -> 57.10% (+0.00, 0.14) | +0.03 (0.07) |
| **Pooled** | **+0.005%** | **+0.44** | **54.91% -> 54.90% (-0.02, 0.06)** | **+0.01 (0.04)** |

No season's pick-right moves by as much as 1 SE.

## Every registered variant and check (`reports/registry/wr_carry_on_20261226.jsonl`)

| Variant | Kind | Result |
|---|---|---|
| `served_seedmean_on_vs_today_bthead` | **primary** | 4.4590 -> 4.4588, +0.005% (z +0.44); 3 of 6; seasons above; `protocol.verdict`: **sound**; season_check: none |
| `seed1_shipped_files` | diagnostic | 4.4596 -> 4.4587, +0.021% (z +1.42); 4 of 6; seasons z +0.49 +1.77 +0.68 -0.10 -0.27 +0.80; close pairs 54.97% -> 54.87% (-0.10, SE 0.09) |
| `seed2` | diagnostic | 4.4584 -> 4.4589, -0.011% (z -0.74); 2 of 6; seasons z -1.37 -0.07 +0.43 -0.64 -0.75 +0.08; close pairs 54.86% -> 54.93% (+0.07, SE 0.08) |
| `seed_noise_off_s1_s2` | diagnostic | no change at all: +0.027% (z +1.50); seasons z +2.58 +1.18 +0.05 -0.26 -0.16 -0.01 |
| `top36_rows` | diagnostic | +0.030% (z +1.66, 3,564 rows) |
| `changed_rows` | diagnostic | rows the carry-over changes: -0.003% (z -0.18, 7,667 rows); Base member alone +0.012% (z +1.11) |
| subset in the verdict | (primary's) | rows whose volume moved 0.05+: -0.007% (z -0.45, 7,120 rows) |
| `close_pairs_by_season` | diagnostic | table above |
| `control_no_change` | check | OFF against itself scores exactly 0 (13,479 rows, largest number difference 0.0): PASS |
| `merge_parity_ac3e7a1a` | check | the arms were built before main was merged at ac3e7a1a; own_model, matrix, blend and training code equal HEAD's apart from the two switch lines; `model.ramp_share` equal on all 513 season/week cells (largest difference 0.0); the other merged lines (wide window, protocol's pooled-only seasons, later_weeks' median basis, team_usage, build_board page code) feed no row, label, matrix or walk-forward. No rebuild needed: PASS |
| `on_close_to_stage2_arm` | check | no row apart from stage 2's arm, Week 15 included (expected about 146 rows apart on Week 15; see Limits): PASS |
| `te_rb_untouched` | check | TE and RB Blend inputs (X, L, legacy, champ, champ_4w, bm_champ, y) identical with the switch on; only the decision-matrix benchmark column moves (TE up to 1.11, RB up to 1.33), which the Blend does not read; the shipped RB and TE walk-forward files are blend-train 7ae4847d's numbers with the tag moved 20 -> 21: PASS |
| `live_loader` | check | numpy hidden: RB, WR and TE load for 2026 Week 16 and Week 17 builds, fitted through Week 15, no refusal; `registry_changed` on all three (a build-log note, not a refusal; the next weekly fit clears it): PASS |
| `replay_week16_top36` | diagnostic | below |

**The ship rule**, fixed before any score: ship if a path is returned and no season is below z -2 (met: sound path,
no season below -2); ship with a guard if exactly one season is below -2 (not the case); otherwise stop. The 2-SE and
small-win paths fail (pooled z +0.44); the sound path claims no realised gain. Watch list: no.

## Replay: 2026 Week 16 (registered diagnostic `replay_week16_top36`)

Before = commit ac3e7a1a (switch off, version 20, main's exports); after = this branch (switch on, version 21, the
version-21 exports). Each arm ran `build_board.gather(replay=16)` and `model.build_board` on a shared `Ctx` in its own
copy of the same cache. The network was blocked; the 38 network responses the build needs (Sleeper league and
rosters, nflverse files) were recorded once and served identically to both arms. Numbers are each player's number if
he plays. No accuracy claim: Week 16 is not graded in the stores.

- **The WR guard trips in both arms.** In this replay the WR column guard falls back to own_model before and after,
  on the same column (`rn1_x` null share 0.75 against the profile's 0.238). It is identical in both arms, so it is a
  replay artefact of that column, not the carry-over. The WR number **served** in the replay is therefore own_model's.
  The Blend's WR number was read in a second run of each arm with the guards recorded but not applied.
- **Blend WR (guards not applied), top 36 by the before number:** mean move **0.13 points** (expected about 0.07 from
  stage 2's Week 15), largest 0.37 (Meyers 11.13 -> 10.76), 4 rows moved 0.3+ (Meyers -0.37, G. Wilson +0.36,
  Smith-Njigba -0.35, Turpin -0.32), 10 of 36 ranks change. Diggs enters the top 36 (9.86 -> 10.21) and Rice leaves
  (10.26 -> 10.14). Over all 216 WR: mean 0.11, largest 0.37. The move is larger than stage 2's because it adds the
  refitted export's own refit noise to the carry-over.
- **Served WR (own_model, the fallback in both arms):** mean move 0.06, largest 0.26 (Dike 14.73 -> 14.99), none
  0.3+, 7 of 36 ranks change, the same 36 players.
- **TE: unchanged** (largest 0.01, rounding; no rank change in the top 12).
- **RB: small moves, not from the carry-over.** Mean 0.009 (top 24: 0.018), largest 0.05 (Hubbard 18.43 -> 18.48),
  no rank change in the top 24. The cause is the refitted H5 member in the RB export (below, "What changed").

## What changed (branch claude/wr-carryover-share)

- **Code** (c83f541a): `scripts/model.py` `WR_CARRY_ON = True` with the owner's words; `scripts/own_model.py`
  `FIELDS_VERSION = 21` with its comment. The form was already in `model.py` (`WR_CARRY_FORM`, `WR_CARRY_POS`); nothing
  tuned here.
- **Tests**: version pins 20 -> 21 in `tests/test_fs_champ.py`, `tests/test_own_model.py`, `tests/test_rain_switch.py`;
  `tests/test_wr_carry.py` pins the shipped state (on, WR only, version 21; setting the switch back to False fails
  `Shipped.test_committed_switch_is_on_at_wr_only`). `tests/test_share_split.py` and `tests/test_offline.py` (rule 1's
  season-blend formula test) now hold the carry-over off inside the test and check the season-blend formula alone;
  `test_wr_carry` tests the carry. No decision logic changed.
- **Tools**: `scripts/dev/wrcarry/score.py` (switch-on mode: registry, idea and primary from the environment),
  `scripts/dev/wrcarry/on_checks.py`.
- **Packs** `data/training/rows_2021..2025.json.gz` (fb368acc): 1,587 to 1,700 WR rows a season moved once, identical
  to stage 2's arm; every non-WR row unchanged. The 2020 pack is unchanged (no 2019 games to carry).
- **Player-effect pack** (4f42eab8) `data/training/player_effect.json.gz`, `reports/research_player_effect.json`,
  `reports/research_player_effect_banded.json`: re-run at version 21, as after every version bump. Only WR residuals
  move (mean 0.009, largest 0.40 points); RB, TE and QB identical. The player effect stays off at every position.
- **Exports** `data/models/blend_RB|WR|TE` "fitted on graded rows before 2026 week 16" (0284073f), fitted in arm WRC21
  (`train_weekly.py _step current 2026 15`, then `_step verify`: all three loaded, champion = today's own_model at 21).
  WR's member files change (L2, M1, champ, export.json). TE's member files are byte-identical to main's; only
  `export.json` moves. RB: L2, L3, M1 and champ equal main's; A4 equals blend-train 7ae4847d's (it is trained on
  blend-train's walk-forward); **H5 was refitted** and differs from main's (calibration knots up to 0.11 apart). A
  scratch rebuild of the RB walk-forward does not reproduce the H5 member even on identical inputs (7,319 entries
  apart, largest 0.39), and it also differs from arm HRB's own 25 Dec rebuild, so the cause is the rebuild tool, not
  the switch. That rebuild was not shipped. The Week 16 replay shows what it costs: RB moves 0.009 on average, 0.05
  at most.
- **Docs**: `CLAUDE.md` rule 1 gets one clause (WR only, the carry-over share, version 21, owner 26 Dec 2026); the
  replaced line is archived verbatim at the end of `reports/rules_detail.md`, with a dated note under Rules > Volume
  before matchup there.

## Gate, tests, docs (numpy hidden, network blocked)

- **Touched suites** (T1): 13 suites, 465 tests, OK with numpy hidden and with numpy.
- **Offline gate** (`scripts/dev/gate.py --no-numpy`, 174 modules from board.yml's lists, run 14:27 to 14:34 SAST after
  the docs change): **4,317 tests OK, 103 skipped** (415 s). T1's earlier run had one failure (test_offline's rule-1
  formula test), fixed in b0450c34 as described above; this run includes the fix.
- **Numpy suites this change touches** (venv python, as CI's numpy job; 14:34 to 14:36 SAST): test_wr_carry,
  test_share_split, test_offline, test_own_model, test_fs_champ, test_rain_switch, test_blend_live, test_blend_model,
  test_features_store, test_fs_live, test_train_workflow, test_challengers: **657 tests OK, 1 skipped**.
- **The rule breaks a test:** setting `WR_CARRY_ON` back to False fails
  `test_wr_carry.Shipped.test_committed_switch_is_on_at_wr_only` (T1).
- **Browser suite:** not run (no page change).
- **docs_check** (`scripts/dev/docs_check.py`): missing lines and tokens 0.

## After the merge: what goes to blend-train (the owner approves the push; never done by an agent)

1. **Merge first.** main's code must read version 21 before the stores arrive.
2. From a checkout of this branch with arm WRC21's stores (the scratch arm
   `/tmp/claude-0/s/411218860976/scratchpad/wrcarry_on/arms/WRC21`, where it was dry-run):
   `python3 scripts/dev/train_weekly.py save-store <a checkout of origin/blend-train>`, commit, push. Against
   blend-train's head 7ae4847d (checked 26 Dec 2026, 14:20 SAST: still the head) it changes exactly these 24 files:

```
bakeoff/champ.json.gz
fstore/bm_2021.jsonl.gz
fstore/bm_2022.jsonl.gz
fstore/bm_2023.jsonl.gz
fstore/bm_2024.jsonl.gz
fstore/bm_2025.jsonl.gz
fstore/bm_2026.jsonl.gz
models/blend_RB/H5.json
models/blend_RB/L2.json
models/blend_RB/L3.json
models/blend_RB/M1.json
models/blend_RB/champ.json
models/blend_RB/export.json
models/blend_TE/L2.json
models/blend_TE/M1.json
models/blend_TE/champ.json
models/blend_TE/export.json
models/blend_WR/L2.json
models/blend_WR/M1.json
models/blend_WR/champ.json
models/blend_WR/export.json
wf/RB.json.gz
wf/TE.json.gz
wf/WR.json.gz
```

   The other files save-store writes are already equal on the head and drop out: `fstore/bm_2020.jsonl.gz` (no 2019
   games to carry), `fstore/lb_2026.jsonl.gz`, `bakeoff/E3/RB_2026_final.npz`, `models/blend_RB/A4.json` (blend-train's
   own) and the other member files. RB's L2, L3, M1 and champ move because blend-train's 24-25 Dec fit differs from
   main's, which this branch keeps. `wf/RB.json.gz` and `wf/TE.json.gz` carry blend-train's own numbers, retagged
   20 -> 21. Pushing replaces the training job's latest fit.
3. **Then one dispatch of `train_blend.yml` with `force: true`** before the next Tuesday run (Tuesday 15:17 SAST): it
   brings the stores to the latest graded week (the arm ends at 2026 Week 15).
4. **Until the push** the board serves main's `data/models`, i.e. this branch's version-21 exports once merged; a
   build takes a blend-train export only when it is newer and passes the live loader. blend-train's version-20 exports
   do not pass the version-21 live loader (another champion version), so builds keep main's exports until the push.
5. **Before the push, check RB's Week 16 numbers** (the H5 refit above): the replay shows moves of 0.05 at most.

## Not done here

- No board built in the worktree; no switch file changed (`data/blend_switch.json` and the rest untouched);
  `data/season_guard.json` untouched (no guard needed).
- Nothing pushed or merged; blend-train untouched (the list above is a dry run on a copy of its files).
- The replay's WR guard trip (`rn1_x` null share in a replay) is not chased here: it is the same before and after.
  A live build reads the ranks file as of its build and may not trip; worth one look on the first live build after
  the merge.

## Limits

- Scored through 2026 Week 15 (the raw cache's last week); stores and walk-forward files end there.
- **Week 15 rows in the primary:** blend-train's published WR, TE and RB files differ from any scratch rebuild on 2026
  Week 15 only (145 WR rows, mean 0.06, largest 0.42 points), because that week was fitted by the training job itself.
  So the primary's seed-1 Week 15 rows compare ON's scratch rebuild with OFF's published fit, on 148 of the 13,479
  rows. That is also why stage 2's arm and this ON arm agree on every row, Week 15 included.
- Level on points, inside a reseed's noise; it ships on the sound path for the share it predicts better. Re-check after
  4 graded weeks, as for every adopted change.
- The `te_rb_untouched` record's `matrix_note` lost the word `matrix` to a shell quoting slip; its numbers are right,
  and the registry only appends.

## Raw output (`scripts/dev/wrcarry/score.py`, T1, 26 Dec 2026)

```
WR served, rows 13479 to 2026 W15; vol moved 0.05+ 7120; changed 7667; top-36 rows 3564
  PRIMARY seed mean: MAE 4.4590 -> 4.4588, +0.005% (z +0.44); won/tied 3/6; 2021 -0.012% (z -0.61) 2022 +0.030% (z +1.20) 2023 +0.021% (z +0.74) 2024 -0.012% (z -0.50) 2025 -0.018% (z -0.67) 2026 +0.020% (z +0.59)
  seed 1: MAE 4.4596 -> 4.4587, +0.021% (z +1.42); won/tied 4/6; 2021 +0.012% (z +0.49) 2022 +0.063% (z +1.77) 2023 +0.025% (z +0.68) 2024 -0.003% (z -0.10) 2025 -0.010% (z -0.27) 2026 +0.037% (z +0.80)
  seed 2: MAE 4.4584 -> 4.4589, -0.011% (z -0.74); won/tied 2/6; 2021 -0.037% (z -1.37) 2022 -0.002% (z -0.07) 2023 +0.017% (z +0.43) 2024 -0.021% (z -0.64) 2025 -0.026% (z -0.75) 2026 +0.004% (z +0.08)
  noise OFF s1 -> s2: MAE 4.4596 -> 4.4584, +0.027% (z +1.50); won/tied 3/6; 2021 +0.114% (z +2.58) 2022 +0.056% (z +1.18) 2023 +0.002% (z +0.05) 2024 -0.008% (z -0.26) 2025 -0.007% (z -0.16) 2026 -0.001% (z -0.01)
  moved: -0.007% (z -0.45, n 7120)
  top36: +0.030% (z +1.66, n 3564)
  changed: -0.003% (z -0.18, n 7667)
  pick-right seed mean of the seeds' readings (registered) (control's top 36): all 59.04% -> 59.05% (62370 pairs, SE 0.04); close 54.91% -> 54.90% (39237 pairs, SE 0.06)
  pick-right seed-mean number (control's top 36): all 59.04% -> 59.07% (62370 pairs, SE 0.04); close 54.88% -> 54.91% (39251 pairs, SE 0.06)
  pick-right seed 1 (control's top 36): all 59.07% -> 59.03% (62370 pairs, SE 0.05); close 54.97% -> 54.87% (39213 pairs, SE 0.09)
  pick-right seed 2 (control's top 36): all 59.01% -> 59.07% (62370 pairs, SE 0.05); close 54.86% -> 54.93% (39261 pairs, SE 0.08)
  pick-right noise (control's top 36): all 59.07% -> 59.01% (62370 pairs, SE 0.06); close 54.97% -> 54.86% (39213 pairs, SE 0.10)
  verdict: sound (rule alone sound); season_check none
    [x] protocol.verdict returns a path: sound
    [x] seed 1 alone pooled z >= -1: +1.42
    [x] seed 2 alone pooled z >= -1: -0.74
    [x] top 36 (seed mean) z >= -1: +1.66
    [x] rows F* changes z >= -1: -0.18
    [x] close-pair pick-right not lower by more than 1 SE: -0.02 points (SE 0.06)
    [x] fewer than two seasons below z -2 (seed mean): none
  CALL: adopt (behind the OFF switch); one-seed seasons below -2: none
{"base_member": {"all": [0.00011956728732773649, 1.108186394791535, 13068], "changed": [0.00012753174699614504, 0.8272299898453441, 7397]}, "moves": {"mean_abs": 0.038895455093564575, "largest": 0.4122492550541317, "rows_0.5": 0, "mean_abs_changed": 0.04361212306480967}}
  control (OFF v OFF): {"gain": 0.0, "se": 0.0, "rows": 13479, "largest_number_difference": 0.0, "exactly_zero": true}
  close pairs 2021: 56.02% -> 55.98%, -0.04 points (SE 0.09; 6834 pairs); all -0.05 (SE 0.07)
  close pairs 2022: 55.31% -> 55.37%, +0.06 points (SE 0.18; 6817 pairs); all +0.04 (SE 0.10)
  close pairs 2023: 52.95% -> 53.05%, +0.10 points (SE 0.15; 6575 pairs); all +0.10 (SE 0.07)
  close pairs 2024: 54.36% -> 54.27%, -0.09 points (SE 0.13; 7000 pairs); all +0.02 (SE 0.09)
  close pairs 2025: 54.23% -> 54.11%, -0.12 points (SE 0.17; 6908 pairs); all -0.08 (SE 0.11)
  close pairs 2026: 57.10% -> 57.10%, +0.00 points (SE 0.14; 5101 pairs); all +0.03 (SE 0.07)
  SHIP RULE (season-guard-r3-2026-12-25): SHIP; path sound; season guard state none; guard None
```

## Project manager's review (26 Dec 2026, about 15:30 SAST)

Checked against the files, not the workers' words:

- **Registry order:** 12 registrations (the primary at 08:20 SAST, merge parity at 13:04 SAST) precede the primary's
  one result (13:10 SAST). `control_no_change` was registered at 13:09 SAST, after the merge-parity result and before
  the primary's score; it is a check, not a score.
- **State:** `model.WR_CARRY_ON` True, `own_model.FIELDS_VERSION` 21; the don't-touch files, `data/blend_switch.json`,
  `data/trade_values_history.json` and `reports/challenger_log.json` are unchanged against ac3e7a1a; origin/blend-train
  is still 7ae4847d.
- **Re-run, numpy hidden:** test_wr_carry, test_share_split, test_own_model, test_fs_champ, test_rain_switch,
  test_blend_live, test_blend_model: 351 tests OK (22 skipped); test_offline.Rules 16 OK; docs_check 0.
- **Live loader, numpy hidden, re-run:** RB, WR and TE load for 2026 Week 16 and Week 17 with no refusal and no
  warning.
- **Step 4's claim, which the reviewer could not check, holds:** blend-train's version-20 WR export is refused by this
  branch's loader (`ExportMismatch champion_version`), so builds keep main's exports until the push.
- **The replay's WR guard trip, likely cause (read, not run):** `rn1_x` is the rain input (`rain_mm`), which a live
  build takes from the Open-Meteo forecast (`features.py`). The replay ran with the network blocked and no weather
  response among the recorded ones, so rain was null on most rows in both arms. A live build with a forecast should
  not trip on it; the first live build after the merge still confirms this.
- **Open, for the owner:** the RB export's H5 member was refitted (RB moves 0.05 at most in the replay, unrelated to
  the carry-over). The alternative is main's H5 with a re-stamped export, which keeps the PR WR only.
