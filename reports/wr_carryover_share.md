# WR carry-over share: does last season's share, kept longer, predict a WR's targets better?

Owner, 25 Dec 2026: "I believe recent targets matter." The previous test (`reports/wr_recent_weight.md`) left one lead:
at a WR's games 3 to 5 the 6-game window, which still holds last season's games, beat today's share. This job tests
that lead under its own registration. Registry: `reports/registry/wr_carryover_share.jsonl` (one primary and 16
diagnostics, committed in d1e529a0 before any score; two grid extensions, each committed before it was scored).
Method: `reports/derivation_protocol.md`. Drivers: `scripts/dev/wrcarry/search.py` (stage 1), `score.py` (stage 2).
Nothing live changed: the switch is wired OFF.

## In short (stage 2, 26 Dec 2026): passes the adopt rule on the sound path; level on points; switch wired OFF

**Call: adopt behind the OFF switch (`model.WR_CARRY_ON = False`).** The registered primary
(`served_seedmean_nested_fstar`) returns the **sound path** and meets every line of the adopt rule fixed before any
score. No season guard is needed (no season below z -2 on the seed mean or on either seed). On points the served WR
number is **level**: the change is inside what a reseed alone moves. What it buys is a better target share
(stage 1: +1.40% of the share error, z +4.0), not a better WR number. Switching on is the owner's word.

**Served WR number, arm ON (F\* in every season, FIELDS_VERSION 21) against arm OFF (today's), 13,479 graded WR rows,
2021 to 2026 Week 15, six seasons equal:**

| | Miss size (MAE) | z | Won/tied | Close-pair pick-right (control's top 36, within 3 pts) | All pairs |
|---|---|---|---|---|---|
| **Seed mean (primary)** | 4.4590 -> 4.4588, **+0.004%** | **+0.37** | 3 of 6 | 54.91% -> 54.90%, **-0.02 points** (SE 0.06; 39,241 pairs) | 59.04% -> 59.05% (SE 0.04) |
| Seed 1 | 4.4595 -> 4.4587, +0.019% | +1.31 | 4 of 6 | 54.97% -> 54.87%, -0.10 (SE 0.09) | 59.07% -> 59.03% |
| Seed 2 | 4.4584 -> 4.4589, -0.011% | -0.74 | 2 of 6 | 54.86% -> 54.93%, +0.07 (SE 0.08) | 59.01% -> 59.07% |
| Seed noise: OFF seed 1 -> OFF seed 2 (no change at all) | 4.4595 -> 4.4584, +0.025% | +1.42 | 3 of 6 | 54.97% -> 54.86%, -0.11 (SE 0.10) | 59.07% -> 59.01% |

**Season by season, z (2026 one season among six; a season blocks only below z -2):**

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 (to Week 15) |
|---|---|---|---|---|---|---|
| Seed mean (primary), MAE % | -0.012% (z -0.61) | +0.030% (+1.20) | +0.021% (+0.74) | -0.012% (-0.50) | -0.018% (-0.67) | +0.016% (+0.47) |
| Seed 1 | +0.49 | +1.77 | +0.68 | -0.10 | -0.27 | +0.61 |
| Seed 2 | -1.37 | -0.07 | +0.43 | -0.64 | -0.75 | +0.08 |
| Seed noise (OFF s1 -> s2) | +2.58 | +1.18 | +0.05 | -0.26 | -0.16 | -0.18 |
| Close-pair pick-right, seed mean: today's rate, change in points (SE) | 56.04%, -0.04 (0.09) | 55.33%, +0.06 (0.19) | 52.97%, +0.10 (0.15) | 54.38%, -0.09 (0.13) | 54.25%, -0.12 (0.17) | 57.14%, -0.02 (0.15) |

The pick-right row is the reviewer's own count (26 Dec; ties left out, so 39,068 pairs against the driver's 39,241;
pooled -0.02 points, SE 0.06, the same as the driver's). No season moves by as much as 1 SE.

- **The verdict:** `protocol.verdict` with `protocol.season_check`, registered primary: **sound** (pooled z +0.37,
  rows whose vol moved 0.05+ z -0.60, no season below -2). The 2-SE and small-win paths fail (pooled z under 2).
  Expected realised gain: 0 (the sound path claims none).
- **The adopt rule, line by line:** a path (sound) yes; seed 1 alone z +1.31 and seed 2 alone z -0.74, both >= -1;
  a week's top 36 WR (seed mean) +0.026% (z +1.44); the rows F\* changes (7,667) -0.005% (z -0.33); close-pair
  pick-right -0.02 points against an SE of 0.06; seasons below z -2: none on the seed mean, none on either seed.
- **Closest to a line:** seed 2's rows whose vol moved 0.05+ (z -1.16; not a line of the rule, which reads that
  subset on the seed mean, z -0.60) and seed 2's 2021 (z -1.37).
- **Named WRs, 2026 Week 15** (the last week both arms hold), the control's top 36: the served number moves 0.07
  points on average, none 0.3+; 4 of 36 ranks swap neighbours, nobody leaves the top 36. Expected targets move more
  (0.19 on average, 8 move 0.3+, 4 move 0.5+): DJ Moore 9.08 -> 8.14, DeVonta Smith 9.74 -> 8.98, Deebo Samuel 5.63 -> 6.22,
  McConkey 8.93 -> 8.38. The Blend absorbs most of the share move in the number.
- **Share error (stage 1, next game's actual target share, nested picks):** +1.40% on 2022-26 (z +4.0); by season
  2022 +0.92% (z +1.3), 2023 +0.54% (+0.9), 2024 +0.85% (+1.2), 2025 +2.15% (+4.0), 2026 +2.47% (+2.2). Most of it
  sits at games 3 and 4 (+3.3%, +3.2%); from game 9 it is +0.6% on 2021-25 (z +2.3; 2026 has 41 rows there).
- **The derived form, in words:** from a WR's 3rd healthy game, each of last season's games (his last team's, up to
  17) stays in his season share at 0.4 of a game, and that weight fades in a straight line to nothing at game 25, so
  it never reaches zero inside a season (0.15 of a game at game 17). k = 24 is the nested pick; the curve is flat
  from k 14 to 34, so "how long" is not pinned down beyond "all season". On the 99 cells registered first, the pick
  was the pseudo-games form (kappa 3) in all five seasons, level with F\* on share and on Base.
- **The lead's own fate:** the 6-game window alone at games 3 to 5 is real but small: +0.35% on all rows (z +3.5),
  about a quarter of F\*'s gain, and its Base refit is level (z -0.5). It was not chosen.
- **What switching on needs:** the owner's word; `model.WR_CARRY_ON = True`; FIELDS_VERSION 20 -> 21; the WR packs,
  export and walk-forward from arm WRC, saved to blend-train on the owner's OK; no season guard. Steps in "What
  switching on needs" at the end of Stage 2.
- **Not run:** a third extension of k (flat from 14 up), TE wiring (its own idea), the version-21 packs in the tree,
  Stage 1's Base pick-right season by season (pooled only). The test for the healthy-share path's played-hurt filter
  was added in the PM review below.

## PM review (26 Dec 2026)

- **Stage-2 score re-run from the four stored arms** (`score.py run OFF OFFs2 ON ONs2`, nothing recorded): every
  number in "In short" reproduces (13,479 rows; seed mean +0.004%, z +0.37; seed 1 +1.31, seed 2 -0.74; noise +1.42;
  moved rows z -0.60, changed rows z -0.33, top 36 z +1.44; close pairs 54.91% -> 54.90%, SE 0.06);
  `protocol.verdict` returns **sound**, `protocol.season_check` returns nothing, all seven adopt-rule lines hold.
- **Registry:** the 19 register lines come first for their cells; the 17 lines of d1e529a0 are unchanged (no line
  removed since that commit); the primary and all 16 diagnostics hold results, as do both extensions.
- **Switch:** `model.WR_CARRY_ON = False`, `own_model.FIELDS_VERSION = 20`; no `data/*.json` switch was touched.
- **Review finding 3 closed:** `test_healthy_share_path_drops_last_seasons_played_hurt_games` added (13 tests).
  Removing `carry_share`'s played-hurt filter now fails it (share 0.2265 against 0.2304); model.py restored.
- **Tests:** `tests.test_wr_carry` 13 pass with numpy hidden; the offline gate (169 modules, network blocked, numpy
  hidden) ran 4,211 tests OK, 89 skipped.
- **Read with care:** the pass is on the sound path only. It claims no points gain (expected realised gain 0) and the
  served number sits inside seed noise; the measured gain is in the target share. F\* is an extension cell, level
  with the first grid's kappa 3, and "how long" is not identified beyond "all season".

## Review note (26 Dec 2026, independent reviewer)

Verdict **confirmed**: the primary returns the sound path and meets every line of the registered adopt rule; no
season guard. No blocking finding. Re-run or re-derived by the reviewer:

- **Registration order.** The registry's first 17 lines are byte for byte those of d1e529a0; the primary's text is
  unchanged. Scratch file times agree with the commits: first 99 cells scored 01:09:39 SAST (26 Dec), extension_1
  registered 01:09:50 and scored 01:10:22, extension_2 registered 01:10:37 and scored 01:10:53. All 17 variants and
  both extensions (60 + 20 cells) hold a result; this review is recorded on the primary (`review`). No unregistered cell was scored.
- **Share search, rebuilt apart from the driver** (the three formulas written again from the registered text, on
  the dump's raw games): equal to the driver on all 179 cells and 7,129 rows to 1e-16; rows under 3 games identical
  (6,791 WR rows, difference 0.0); control against itself 0; control against the served share 4.6e-06. Nested picks,
  F\*, +1.40% (z +4.05) and the five season z's reproduce; so does the 99-cell pick (kappa 3, +1.46%, z +4.9).
  Each season's pick reads earlier seasons only. Last season's games come from the prior season's data; the next
  game's share is read from a later row and is in no input. The dump uses rule 3's served `out_now`
  (`wrrecent.served_ctx`). Hand rows printed at n 3, 4, 6 and 9 behave as registered (outside 3..k = today's).
- **Gate arithmetic** from `stage1.json`: (1) F\* is not the control; (2) +1.40%, z 4.05 >= 2; (3) no season below
  -2 (lowest 2023, +0.9); (4) Base z +0.39, moved rows -0.47, top 36 +1.20, lowest season 2025 -1.22; (5) close
  pairs +0.07 points against an SE of 0.07. PASS stands. Thin cells: games 9+ holds 41 rows of 2026, so read it on
  2021-25 (+0.61%, z +2.3); games 3 to 8 hold 102 to 220 rows of 2026 each and read the same with or without 2026
  (game 3 +2.9% on 2021-25, game 4 +3.5%, game 5 +0.7%, games 6-8 +1.2%).
- **Stage 2, recomputed from the four arms' row-level numbers with the reviewer's own SE code:** seed mean +0.0041%
  (z +0.37), seasons -0.61, +1.20, +0.74, -0.50, -0.67, +0.47; seed 1 z +1.31; seed 2 z -0.74; noise +0.025%
  (z +1.42); vol-moved rows z -0.60; changed rows z -0.33; top 36 z +1.44; close pairs -0.02 points (SE 0.06);
  `protocol.verdict` returns sound. OFF's WR walk-forward equals blend-train 119ce02f on all 79,107 entries
  (difference 0.0). TE and RB matrices: every Blend input identical in both arms.
- **Code and tests:** switch off, FIELDS_VERSION 20, the off path untouched, no player-specific code, no page text.
  12 tests pass with numpy hidden. Mutations: from game 2 fails 1 test, TE added fails 1, fade dropped fails 3, k
  bound dropped fails 2, switch on fails 2.

Findings, none blocking:

1. **OFF is blend-train 119ce02f, not its head.** The head differs on 2026 Week 15 only (146 WR rows, refitted by
   the 25 Dec weekly run with one more label week). Both arms here use the same pre-refit state, so the comparison is
   like for like; the switch-on rebuild must start from the head.
2. **F\* is an extension cell and "how long" is not identified.** k is flat from 14 to 34 and the pooled best still
   sits at the largest k scored. F\* and the registered grid's kappa 3 are level everywhere measured. The week-15
   target moves (DJ Moore -0.94, D. Smith -0.76) fall in games 9+, where the share gain is smallest (+0.6%).
3. **A test gap.** Dropping `carry_share`'s played-hurt filter (the healthy-share path) fails no test. The main
   share path is covered by the store parity (19,591 rows). Add one test before switching on. (Closed in the PM
   review: the test is in.)
4. **The benchmark column moves at TE and RB** (`matrix`, up to 1.1 and 1.3 points on a row), because matrix.py fits
   on every position. Nothing served reads it; the accuracy benchmark in How this works will shift slightly.
5. The sound path's registered wording says "after 3 to 5 games"; F\* acts to game 24. The measured gain at games
   6+ is positive (z +2.5 and +2.3 on 2021-25), so the wording is narrow, not wrong.

For the chief of staff (not edited here): BACKLOG.md §3, "WR carry-over share: built, OFF, owner's call (level on
points, share +1.40%)"; "TE carry-over share: stage-1 diagnostic +1.37% (z +4.3), needs its own registration"; and
the CLAUDE.md line in "What switching on needs", item 6, only if the owner switches it on.

## Stage 2 (the served WR number): result

The headline is in "In short" above. This section holds the method, the checks and the rest of the readings. Every
number is in the registry (`served_seedmean_nested_fstar`, `served_seed1`, `served_seed2`, `served_noise_s1_s2`,
`served_changed_rows`, `served_te_rb_untouched`, `named_latest_week`).

### The switch (wired OFF)

- `scripts/model.py`: `WR_CARRY_ON = False`, `WR_CARRY_POS = ("WR",)`, `WR_CARRY_FORM = {"from_game": 3, "c": 0.4,
  "k": 24, "last": 17}` beside the share split, with the owner's words and the measured numbers. `role()` applies F\*
  inside the season share of the target share only (`carry_share`), for a position in `WR_CARRY_POS`, from the 3rd
  healthy game to game k, when he has a healthy game last season (his last team's, the games and noise weights the
  window's fill takes; the healthy-share path drops last season's played-hurt weeks, as its fill does). The window,
  the carry share, every other output key and every other position are unchanged. No page text, no new output field.
- **Off is today's code exactly** (`tests/test_wr_carry.py`, `Off`): the off path runs the same lines as before.
- **Store against live:** with the switch patched on, `model.role`'s share equals the stage-1 driver's F\* share
  (`search.cand`) on all 19,591 stored WR rows, max difference 5.0e-06 (the dump's rounding); 9,083 rows change, all
  at games 3 to 24; TE (10,917 rows) and RB (11,624) unchanged, difference 0.0 (`scripts/dev/wrcarry/parity.py`,
  `parity.json`).
- **Tests** (`tests/test_wr_carry.py`, 12 tests at the build, 13 after the PM review, standard library, numpy hidden): off = today's share by a hand
  formula (n 1 to 25, with and without last season, noisy games); on = F\*'s formula by hand at n 1, 2, 3, 4, 5, 8,
  24, 25, 29 (outside 3..24 identical to off); last L games only; no last season unchanged; window and other outputs
  unchanged; TE and RB unchanged when on; a 20-row synthetic fixture against the driver's formula; the committed
  switch is off; on is refused at FIELDS_VERSION 20. In `OFFLINE_TESTS` beside `test_share_split`.
- **Deliberate breaks fail:** the rule applied to TE fails `test_te_and_rb_unchanged`; applied from game 2 fails
  `test_formula_at_each_game_count` (and `test_off_is_today_s_share`); a wrong fade (k - n) fails three tests.
  Restored, all pass.
- **Offline gate** (`scripts/dev/gate.py --no-numpy`, 169 modules from board.yml, network blocked): **4,210 tests
  OK, 89 skipped**.

### The arms

- **OFF = today's code.** Arm HRB of the RB split (`/tmp/claude-0/s/411218860976/scratchpad/splitrebuild/arms/HRB`, code 438a9a21 at FIELDS_VERSION
  20) reused for seed 1, after three checks: (1) WR matrix rows regenerated from today's HEAD (switch off) equal the
  rows HRB was composed from on every non-champion field of every WR row 2020-26 (20,201 rows; the champion's `om_*`
  fields are rebuilt by its store in any case); (2) no code since 438a9a21 touches `own_model.py`, `matrix.py` or
  `features.py`, and `model.py`'s changes are the game clock's `confirmed` fields only; (3) HRB's WR walk-forward
  equals the one pushed to blend-train in 119ce02f (today's, FIELDS_VERSION 20) on all 79,107 entries, max
  difference 0.0. Blend-train's head e75f8b06 (the 25 Dec weekly run) differs from it only on 2026 Week 15's 146 rows,
  refitted by that run with one more label week. OFF seed 2 was rebuilt here (`splitr4/rebuild.py`, seed 2, from
  HRB's matrix; output in the scratch folder, HRB left as it was).
- **ON:** a copy of HEAD with `WR_CARRY_ON = True` and `FIELDS_VERSION = 21` (`scripts/dev/wrcarry/arm.sh make`).
  Rows: matrix rows 2020-26 regenerated from the same raw files with the switch on; 2026 week files take the on row at
  WR; the finished seasons' packs move by (on - off) on WR rows only (1,587 to 1,700 rows a season; 2020 none: no
  2019 season to carry); every non-WR row unchanged (`rows_changed_outside_pack_pos` 0). Fields that move on WR rows:
  `share`, `exp_targets`, `vol`, `cov_edge`, `qb_good_pts`, `qb_vol_pts`, `qb_up_pts`, `vacated` (9,446 rows).
  Then splitr4's `store` (feature store, labels, the champion walk, matrices) and WR walk-forwards, seeds 1 and 2.
- **`served_te_rb_untouched`: PASS.** TE and RB Blend inputs (X, L, legacy, the Base model's numbers, labels) are
  identical in ON and OFF; only `matrix` (matrix.py's decision-matrix number, a benchmark the Blend does not read)
  moves, because matrix.py fits its weights on every position's rows. TE and RB walk-forwards were therefore not
  rerun in ON (identical inputs, the same refits).
- Paths: OFF `/tmp/claude-0/s/411218860976/scratchpad/wrcarry/stage2/res/OFF` (-> HRB), `res/OFFs2`; ON
  `res/ON`, `res/ONs2` (-> `/tmp/claude-0/s/411218860976/scratchpad/wrcarry/stage2/arms/WRC/.cache/blend`). Logs in `/tmp/claude-0/s/411218860976/scratchpad/wrcarry/stage2/logs/`.

### Every reading (seed mean unless named; z; + = ON better)

| Rows | Seed mean | Seed 1 | Seed 2 | Noise (OFF s1 -> s2) |
|---|---|---|---|---|
| All 13,479 | +0.004% (+0.37) | +0.019% (+1.31) | -0.011% (-0.74) | +0.025% (+1.42) |
| Vol moved 0.05+ (7,120; the verdict's subset) | -0.009% (-0.60) | +0.005% (+0.27) | -0.023% (-1.16) | |
| Rows F\* changes (7,667) | -0.005% (-0.33) | +0.009% (+0.45) | -0.018% (-0.94) | |
| A week's top 36 WR (3,564) | +0.026% (+1.44) | +0.028% (+1.22) | +0.023% (+0.93) | +0.013% (+0.46) |
| The rule alone on that seed | sound | sound | none (vol-moved z -1.16) | |

- Seasons, seed mean: vol-moved rows 2021 -1.02, 2022 +0.54, 2023 +0.69, 2024 -1.09, 2025 -0.73, 2026 -0.13; top 36
  2021 -0.37, 2022 +1.69, 2023 +1.06, 2024 +0.24, 2025 -0.40, 2026 +0.89.
- **The Base member alone** (the Base model's number in the two matrices): +0.012% (z +1.1) on every row, +0.013%
  (z +0.8) on the rows F\* changes, matching stage 1's Base refit (+0.004%, z +0.4).
- **Moves:** the seed-mean served number moves 0.039 points a row on average (0.044 on changed rows), largest 0.41,
  none 0.5+. Seed noise moves rows more than F\* does.
- **Pick-right on the seed-mean number** (a second reading, not the registered one): close 54.88% -> 54.91% (SE 0.06),
  all 59.04% -> 59.07%.

### Named WRs: 2026 Week 15, the control's top 36 (seed-mean served number; expected targets from the rows)

Mean move 0.07 points, none 0.3+; expected targets 0.19 on average, 8 move 0.3+, 4 move 0.5+ (after the four
named below: Golden 7.83 -> 7.40, Rice 5.58 -> 5.94, Jefferson 13.09 -> 12.75, Burden 7.49 -> 7.17). Four rank swaps between neighbours
(8/9 McMillan and London, 13/14 Higgins and Deebo Samuel); nobody leaves the top 36. The week's top-36 MAE 7.234 ->
7.266 (one week, 36 rows: no reading). Largest number moves: DeVonta Smith 11.85 -> 11.65 (targets 9.74 -> 8.98),
Odunze 11.96 -> 12.12, Olave 14.57 -> 14.42, P. Washington 11.09 -> 11.24, Nabers 13.13 -> 13.00, Chase 21.08 ->
20.95. Largest target moves: DJ Moore 9.08 -> 8.14 (number -0.01), Deebo Samuel 5.63 -> 6.22 (+0.01), D. Smith,
McConkey 8.93 -> 8.38 (+0.06). The full list is in the registry (`named_latest_week`).

### What switching on needs

The owner's word, then, in one PR:
1. `scripts/model.py`: `WR_CARRY_ON = True`; `scripts/own_model.py`: `FIELDS_VERSION = 21` with its comment.
2. `tests/test_wr_carry.py`: `test_committed_switch_is_off` becomes the shipped state (on, `("WR",)`), and
   `test_on_is_refused_at_the_measured_version` keeps refusing at 20 only (`MEASURED_AT = 20`, on needs 21+); the
   version pins other tests hold (`test_fs_champ`, `test_own_model`, `test_rain_switch`, the player-effect pack's tag
   and the shadow challengers' prior, as in `reports/rb_split_on.md`) move 20 -> 21.
3. Packs `data/training/rows_2020..2025.json.gz` from arm WRC (WR rows moved once; every other row byte for byte),
   the WR export `data/models/blend_WR` fitted inside the arm (`train_weekly.py _step current 2026 15`, then
   `_step verify`), the player-effect pack re-run at version 21.
4. After the merge, on the owner's OK (never by an agent): from a checkout with arm WRC's stores,
   `python3 scripts/dev/train_weekly.py save-store <a checkout of origin/blend-train>`, commit, push, as in
   `reports/rb_split_on.md` "After the merge". The arm's TE and RB walk-forwards would be copied from HRB (identical
   inputs) before `save-store`, so blend-train holds all three at version 21.
5. No season guard (none named).
6. A CLAUDE.md line for the chief of staff, under rule 1: "**Last season carries into a WR's target share** (owner,
   25 Dec 2026: "I believe recent targets matter"; `model.WR_CARRY_ON`, `reports/wr_carryover_share.md`): from his
   3rd healthy game each of last season's games (up to 17) counts 0.4 of a game in his season share, fading to game
   24; share +1.40% (z +4.0), served number level (sound path); FIELDS_VERSION 21."

### Not done

- Close-pair pick-right season by season was not read by the build; the reviewer read it (the table in "In short").
  Stage 1's Base pick-right is still pooled only.
- (Closed in the PM review: the healthy-share path's played-hurt filter now has its test.)
- The packs, the WR export and the player-effect pack at version 21 were not written into the tree: they belong to
  the switch-on PR (the arm holds what they need).
- TE (stage 1's diagnostic gain +1.37%, z +4.3) is not wired; it would be its own registered idea.

## Stage 1 (share level and the Base model): result

**Gate: PASS on all five registered tests; stage 2 ran (above).** Stage 1 adopts nothing on its own.

**The honest size of it: the target share gets clearly better, the Base WR number does not move.** The gate asked
the Base number only not to get worse, and it did not. Whether the served number improves is stage 2's question, and
on this evidence the likeliest stage-2 outcome is "level".

1. **Miss size (MAE) of the Base WR number: level.** F* against today's: +0.004% (z +0.4), which is 0.0002 points on
   a MAE of 4.7149 over 11,227 graded WR rows (2021 to 2026 Week 12, six seasons weighted equally).
2. **Close-pair pick-right of the Base number: level, leaning up.** +0.07 points of a per cent (SE 0.07; today 54.18%
   on 33,069 pairs within 3 points in the control's weekly top 36). All pairs: +0.03 (SE 0.04; today 59.02% on 57,330).
   Pick-right was not split by season (the bootstrap is over weeks, pooled).
3. **Share error: clearly better.** The forms picked season by season on earlier seasons only beat today's target
   share by +1.40% of the share error on 2022-26 (z +4.0; 5,850 rows). Every season is positive; none is below z -2.
4. **The answer to the question asked is "not games 3 to k: all season".** The data does not want last season's games
   dropped after game 5. The best forms keep them in the season share at a small weight for the whole season.

**Season by season, 2026 as one season of six** (z; + = better than today):

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 (to Week 12) |
|---|---|---|---|---|---|---|
| F* in the Base model, miss size | +0.3 | +0.1 | +0.4 | +1.0 | -1.2 | +0.3 |
| F* in the Base model, a week's top 36 WR | +0.1 | +1.1 | +1.8 | +1.2 | -0.7 | +0.3 |
| F* in the Base model, the rows it changes | -0.8 | -0.3 | +0.8 | +1.5 | -0.9 | +0.2 |
| Season-by-season picks, share error | (no earlier season) | +1.3 (+0.92%) | +0.9 (+0.54%) | +1.2 (+0.85%) | +4.0 (+2.15%) | +2.2 (+2.47%) |
| F* fixed, share error | +3.2 (+1.97%) | +1.3 (+0.81%) | +1.4 (+0.77%) | +1.3 (+0.95%) | +3.6 (+2.40%) | +2.2 (+2.47%) |
| The lead (6-game window alone, games 3-5), share error | +0.9 | +0.5 | +1.2 | +2.0 | +2.9 | +1.4 |

### The gate, as registered

| Test | Needed | Got | Call |
|---|---|---|---|
| 1. F* is not the control | a candidate | (p) c 0.4, fade to game 24, last 17 games | PASS |
| 2. Nested picks, share error, 2022-26 | gain > 0, z 2 or more (z 1 to 2: watch) | +1.40%, z +4.0 | PASS |
| 3. Seasons of 2022-26 below z -2 (nested share error) | at most one | none (lowest 2023, z +0.9) | PASS |
| 4. Base refit, F* fixed: pooled z | -1 or more | +0.4 (+0.004%) | PASS |
| 4. Base refit: rows whose vol moved 0.05+ points (6,151 rows) | z -1 or more | -0.5 (-0.007%) | PASS |
| 4. Base refit: a week's top 36 WR | z -1 or more | +1.2 (+0.022%) | PASS |
| 4. Base refit: seasons below z -2 | at most one | none (lowest 2025, z -1.2) | PASS |
| 5. Close-pair pick-right, Base number | not lower by more than 1 SE | +0.07 points (SE 0.07) | PASS |

No season guard is named (no season below z -2 anywhere in stage 1).

### The derived form

**F\* = family (p): last season's games sit inside this season's share and fade.** From his 3rd healthy game:

    S' = (sum q_g s_g + f x 0.4 x sum_{j<=17} q_j P_j) / (sum q_g + f x 0.4 x sum_{j<=17} q_j),  f = (25 - n) / 22
    share = 0.25 x 4-game window + 0.75 x S'

In words: each of last season's healthy games (up to 17) counts 0.4 of a game at game 3, fading in a straight line to
0.33 by game 7 and 0.16 by game 16. It never reaches zero inside a season. A WR with no game last season is unchanged.

- **k, three ways:** the nested pick (2021-25) is 24; the pooled optimum is 34 (bootstrap 5-95%: 17 to 34); the
  plateau (cells within 1 SE of the best) runs 14 to 34, centre 24. So k is not an early-season cut-off: any fade that
  outlasts the season is as good as any other. From k 14 up the curve is flat (c 0.4, last 17: k 14 +1.56%, 17
  +1.57%, 24 +1.57%, 34 +1.56%).
- **k is not pinned down, and that is a finding.** The pooled best still sits at the largest k scored (34). I stopped
  at two extensions because k 17 to 34 differ by 0.00 to 0.05% (well inside 1 SE) and the limit of a larger k is "no
  fade at all", which family (q) already covers. A third extension (k without limit) is a decision for the PM.
- **c:** nested pick 0.4; pooled optimum 0.25 (bootstrap 0.25 to 0.5); plateau 0.25 to 0.5, centre 0.4. The curve
  falls on both sides (0.15 and 0.75 are worse).
- **L:** nested pick 17; pooled optimum 17 (bootstrap 12 to 17); plateau 12 to 17. 17 is the form's bound (a season).
- **The pick is not stable across seasons, though every pick is on the same plateau:** 2022 and 2023 took (p) 0.5 /
  34 / 12, 2024 (p) 0.4 / 34 / 17, 2025 (p) 0.25 / 34 / 17, 2026 (p) 0.4 / 24 / 17.
- **On the 99 registered cells alone (before the extensions) F\* was (q) kappa 3**, picked in all five seasons:
  last season's mean share counted as 3 pseudo-games, +1.46% (z +4.9) nested. It is the simpler form (one constant,
  kappa bootstrap 2 to 4, plateau 2 to 3) and is level with F* on everything: share +1.52% (z +5.8) against +1.57%
  (z +5.1); Base MAE +0.005% (z +0.5) against +0.004% (z +0.4). The registered rule lets extensions join the pick, so
  F* is the (p) cell. The PM may want to say so to the owner: the two are not distinguishable.
- **The lead itself** (6-game window alone at games 3 to 5): real but small. All rows +0.35% (z +3.5); its own rows
  +0.87% (z +3.6), positive in all six seasons. It is a quarter of what F* gains, and it is worse for a WR with no
  game last season (-0.28%, z -2.0), because it also drops the 75% season weight for him.

### Where the gain is (share error; diagnostics, they choose nothing)

- **By game:** game 3 +3.3% (z +2.9), game 4 +3.2% (z +3.0), game 5 +0.5% (z +0.6), games 6-8 +1.4% (z +3.1), games
  9+ +0.3% (z +0.7). 2026 holds only 41 rows at games 9+ (the rows end at Week 12); on 2021-25 alone games 9+ is +0.6%
  (z +2.3) and games 6-8 +1.2% (z +2.5).
- **Same team against changed team:** same team +2.3% (z +5.9, 4,458 rows); changed team +0.7% (z +0.8, 1,441 rows).
  At games 3 to 5 a WR who changed team gains nothing (+0.08%, z 0.0; 576 rows). No interaction test was
  registered, so one value is kept; a same-team-only form would be a new registered idea.
- **A week's top 36 WR:** +2.5% (z +5.7; 2,608 rows).
- **No cell is under 300 rows** except 2026's own late bands (named above).
- **TE (report only):** the same shape. Nested picks +1.37% (z +4.3) on 2022-26; TE's own F* is (p) c 0.25, fade to
  game 34, last 12.

### Named WRs (illustration only; expected targets = share x projected team targets, Base rows)

- **2026 Week 12** (the latest week the stored rows hold), the top 36 WR by the Base number, under F*: mean move 0.29
  targets; 10 move 0.3+ and 7 move 0.5+. Largest: DeVonta Smith -1.67, DJ Moore -1.21, Deebo Samuel +1.06, Golden
  -0.79, Dike +0.74. Under the lead: mean 0.03; 2 move 0.3+, none 0.5+ (Dike +0.38, D. Smith +0.35).
- **2026 Week 5**, where an early-season form would act: F* mean move 0.47 targets; 17 move 0.3+, 13 move 0.5+.
  Largest: M. Washington -1.90, M. Wilson -1.90, Golden -1.42, Deebo Samuel +1.33, Burden -1.24.
- **A caution for stage 2 and the owner:** these are large moves late in the season (1.7 targets in Week 12) for a
  share gain that late in the season is the smallest of any band (+0.3%, z +0.7 with 2026; +0.6% on 2021-25). A
  form this strong in Week 12 will be visible on the page.

### Parity

- **Last season's games in the dump against model.role's own fill:** on every row with 3 to 5 season games, the first
  (6 - n) entries of `prev` equal the 6-game window's last-season entries exactly (share and weight = position weight
  x 0.5 x q): WR 5,214 rows, 7,471 entries, max difference 0.0; TE 2,983 rows, 4,197 entries, 0.0; no length mismatch.
- **Control against the served share:** max difference 5.0e-06 on all 19,627 WR rows (TE 5.3e-06 on 10,917).
- **Row set:** 7,129 WR rows with 3+ healthy season games and a healthy next game, the previous job's rows (2,297
  more under 3 games, identical under every form). The new dump has the same 42,132 row keys as wrrecent's and no
  shared field differs on any row. The control's error equals wrrecent's cell "a 0.25" exactly (0.0).
- **Base refit:** the control refit equals Base as served to 9.5e-07.
- **Control scores exactly 0** in every table below.

### What was run, and what was not

- Run: all 99 registered cells; extension_1 (60 cells: (p) k 10 to 17, L 8 to 17) and extension_2 (20 cells: (p) k 24
  and 34, c 0.15 at k 14 and 17), each registered and committed before its score; the nested pick over all 179 cells
  with the control among the options; per-family readings; bands; TE; Base refits of the control, F*, each family's
  pooled best and the lead (6 cells); the gate; named WRs.
- The control was offered to the nested pick alongside the candidates, so that gate test 1 could fail. It was never
  picked.
- Not run: stage 2 (the Blend arms, seeds, the served verdict) is task 2. Close-pair pick-right by season. A third
  extension of k. The Week 16 replay (no Blend arm exists yet).
- The registry holds one result line per extension cell (80 lines) rather than one per extension.
- Saved: roles `/tmp/claude-0/s/411218860976/scratchpad/wrcarry/stage1/roles.json.gz` (scratch: re-run
  `search.py dump` if it is gone, about 2 minutes); gate and numbers `scripts/dev/wrcarry/stage1.json`.

## Stage 1 tables

Cells read "gain as % of today's error (z)"; + = better than today. Seasons weighted equally; paired SEs clustered by
team-game. "(ext)" marks an extension cell.

### Base points: every refitted cell

#### Base points (own_model refitted every week, WR): 11227 graded rows; MAE today 4.7149
control refit vs Base as served: max diff 9.52e-07
| Cell | close pairs, pick-right | all pairs | Base MAE 2021-26 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | top 36 | moved 0.05+ (rows) | rows it changes (rows) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| today | +0.00 pts (SE 0.00) | +0.00 (SE 0.00) | +0.000% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.000% (+0.0) | n/a (0) | n/a (0) |
| (p) c 0.4, to game 24, last 17 = F* | +0.07 pts (SE 0.07) | +0.03 (SE 0.04) | +0.004% (+0.4) | +0.01% (+0.3) | +0.00% (+0.1) | +0.00% (+0.4) | +0.02% (+1.0) | -0.02% (-1.2) | +0.01% (+0.3) | +0.022% (+1.2) | -0.007% (-0.5) (6151) | -0.004% (-0.2) (6576) |
| (w) 1 R6 to game 4 | +0.06 pts (SE 0.04) | +0.03 (SE 0.02) | -0.001% (-0.3) | +0.01% (+1.3) | -0.01% (-0.7) | +0.00% (+0.2) | +0.00% (+0.2) | -0.00% (-0.4) | -0.01% (-1.1) | -0.004% (-0.7) | +0.023% (+1.4) (1935) | +0.017% (+1.1) (2174) |
| (p) c 0.25, to game 34, last 17 | +0.01 pts (SE 0.06) | +0.01 (SE 0.03) | +0.003% (+0.3) | +0.01% (+0.2) | +0.00% (+0.1) | +0.00% (+0.5) | +0.01% (+1.0) | -0.02% (-1.3) | +0.00% (+0.3) | +0.016% (+1.1) | -0.009% (-0.7) (6007) | -0.004% (-0.4) (6576) |
| (q) kappa 3 | +0.06 pts (SE 0.07) | +0.03 (SE 0.03) | +0.005% (+0.5) | +0.01% (+0.4) | +0.00% (+0.1) | +0.00% (+0.7) | +0.01% (+0.9) | -0.01% (-0.7) | +0.01% (+0.3) | +0.021% (+1.4) | -0.007% (-0.5) (5771) | -0.003% (-0.3) (6150) |
| (w) 1 R6 to game 5 = lead | +0.06 pts (SE 0.05) | +0.02 (SE 0.02) | -0.002% (-0.5) | +0.02% (+1.5) | -0.01% (-0.7) | -0.00% (-0.1) | +0.00% (+0.3) | -0.01% (-0.8) | -0.01% (-1.1) | -0.002% (-0.2) | +0.015% (+1.1) (2767) | +0.010% (+0.8) (3117) |
pick-right today: close 54.18% of 33069 pairs; all 59.02% of 57330

### WR target share: every cell

#### WR target share, next game: 7129 rows with 3+ healthy season games (2297 more under 3: identical under every form); share MAE today 0.06235; control vs wrrecent's cell a 0.25: 0.0e+00
| Cell | rows changed | 2021-26 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|
| today (control) | 0 | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) |
| (w) 0.25 R6 to game 3 | 969 | +0.10% (+5.7) | +0.04% (+1.1) | +0.09% (+2.8) | +0.10% (+3.1) | +0.06% (+1.4) | +0.11% (+3.3) | +0.18% (+2.8) |
| (w) 0.4 R6 to game 3 | 969 | +0.14% (+5.3) | +0.06% (+1.1) | +0.09% (+1.7) | +0.12% (+2.4) | +0.12% (+1.9) | +0.19% (+3.5) | +0.25% (+2.5) |
| (w) 0.5 R6 to game 3 | 969 | +0.16% (+4.7) | +0.06% (+0.9) | +0.08% (+1.2) | +0.13% (+2.0) | +0.16% (+1.9) | +0.23% (+3.4) | +0.30% (+2.3) |
| (w) 0.6 R6 to game 3 | 969 | +0.18% (+4.3) | +0.06% (+0.8) | +0.06% (+0.7) | +0.14% (+1.7) | +0.20% (+1.9) | +0.28% (+3.3) | +0.34% (+2.1) |
| (w) 0.75 R6 to game 3 | 969 | +0.21% (+3.7) | +0.05% (+0.5) | +0.03% (+0.3) | +0.16% (+1.4) | +0.25% (+1.8) | +0.36% (+3.2) | +0.41% (+1.9) |
| (w) 0.85 R6 to game 3 | 969 | +0.23% (+3.5) | +0.04% (+0.4) | +0.01% (+0.1) | +0.17% (+1.3) | +0.28% (+1.8) | +0.40% (+3.1) | +0.45% (+1.8) |
| (w) 1 R6 to game 3 | 969 | +0.25% (+3.1) | +0.02% (+0.2) | -0.02% (-0.1) | +0.19% (+1.2) | +0.32% (+1.7) | +0.46% (+3.0) | +0.50% (+1.7) |
| (w) 0.25 R6 to game 4 | 1887 | +0.14% (+6.0) | +0.08% (+1.6) | +0.16% (+3.2) | +0.08% (+1.7) | +0.08% (+1.7) | +0.15% (+3.0) | +0.30% (+3.4) |
| (w) 0.4 R6 to game 4 | 1887 | +0.22% (+7.0) | +0.13% (+2.3) | +0.17% (+2.8) | +0.11% (+1.8) | +0.23% (+3.2) | +0.26% (+4.0) | +0.39% (+3.4) |
| (w) 0.5 R6 to game 4 | 1887 | +0.25% (+6.5) | +0.16% (+2.3) | +0.16% (+2.1) | +0.12% (+1.5) | +0.31% (+3.2) | +0.33% (+4.0) | +0.45% (+3.0) |
| (w) 0.6 R6 to game 4 | 1887 | +0.29% (+5.9) | +0.19% (+2.1) | +0.15% (+1.6) | +0.12% (+1.3) | +0.38% (+3.2) | +0.39% (+3.8) | +0.49% (+2.6) |
| (w) 0.75 R6 to game 4 | 1887 | +0.33% (+5.1) | +0.20% (+1.8) | +0.13% (+1.0) | +0.14% (+1.1) | +0.48% (+3.1) | +0.49% (+3.6) | +0.54% (+2.1) |
| (w) 0.85 R6 to game 4 | 1887 | +0.35% (+4.6) | +0.21% (+1.5) | +0.11% (+0.7) | +0.14% (+0.9) | +0.54% (+3.0) | +0.54% (+3.5) | +0.57% (+1.9) |
| (w) 1 R6 to game 4 | 1887 | +0.38% (+4.1) | +0.21% (+1.2) | +0.07% (+0.4) | +0.15% (+0.8) | +0.62% (+2.8) | +0.62% (+3.3) | +0.61% (+1.7) |
| (w) 0.25 R6 to game 5 | 2721 | +0.16% (+5.0) | +0.08% (+1.3) | +0.17% (+2.5) | +0.04% (+0.7) | +0.15% (+2.3) | +0.16% (+2.4) | +0.32% (+2.8) |
| (w) 0.4 R6 to game 5 | 2721 | +0.23% (+7.1) | +0.14% (+2.3) | +0.19% (+3.0) | +0.10% (+1.6) | +0.26% (+3.4) | +0.27% (+3.9) | +0.42% (+3.3) |
| (w) 0.5 R6 to game 5 | 2646 | +0.27% (+6.6) | +0.16% (+2.2) | +0.19% (+2.4) | +0.13% (+1.7) | +0.31% (+3.2) | +0.33% (+4.0) | +0.47% (+3.0) |
| (w) 0.6 R6 to game 5 | 2721 | +0.30% (+5.9) | +0.18% (+2.0) | +0.18% (+1.8) | +0.16% (+1.6) | +0.35% (+2.9) | +0.39% (+3.8) | +0.51% (+2.6) |
| (w) 0.75 R6 to game 5 | 2721 | +0.33% (+4.8) | +0.19% (+1.5) | +0.16% (+1.1) | +0.19% (+1.4) | +0.41% (+2.5) | +0.48% (+3.4) | +0.52% (+2.0) |
| (w) 0.85 R6 to game 5 | 2721 | +0.34% (+4.2) | +0.19% (+1.2) | +0.14% (+0.8) | +0.22% (+1.3) | +0.44% (+2.3) | +0.52% (+3.2) | +0.53% (+1.7) |
| (w) 1 R6 to game 5 = lead | 2721 | +0.35% (+3.5) | +0.17% (+0.9) | +0.09% (+0.5) | +0.24% (+1.2) | +0.47% (+2.0) | +0.58% (+2.9) | +0.52% (+1.4) |
| (w) 0.25 R6 to game 6 | 3497 | +0.12% (+3.1) | +0.05% (+0.6) | +0.14% (+1.5) | +0.03% (+0.4) | +0.12% (+1.5) | +0.19% (+2.3) | +0.20% (+1.4) |
| (w) 0.4 R6 to game 6 | 3497 | +0.22% (+6.3) | +0.12% (+1.8) | +0.18% (+2.6) | +0.11% (+1.7) | +0.24% (+3.1) | +0.28% (+3.8) | +0.37% (+2.8) |
| (w) 0.5 R6 to game 6 | 3422 | +0.27% (+6.5) | +0.15% (+2.1) | +0.20% (+2.4) | +0.15% (+1.9) | +0.30% (+3.1) | +0.32% (+3.8) | +0.48% (+3.0) |
| (w) 0.6 R6 to game 6 | 3497 | +0.31% (+5.9) | +0.19% (+2.0) | +0.19% (+1.8) | +0.20% (+1.9) | +0.36% (+2.8) | +0.36% (+3.3) | +0.57% (+2.8) |
| (w) 0.75 R6 to game 6 | 3497 | +0.35% (+4.8) | +0.21% (+1.6) | +0.18% (+1.1) | +0.25% (+1.7) | +0.42% (+2.4) | +0.41% (+2.7) | +0.64% (+2.3) |
| (w) 0.85 R6 to game 6 | 3497 | +0.37% (+4.2) | +0.21% (+1.3) | +0.16% (+0.8) | +0.28% (+1.5) | +0.45% (+2.1) | +0.44% (+2.4) | +0.69% (+2.1) |
| (w) 1 R6 to game 6 | 3497 | +0.37% (+3.3) | +0.19% (+0.9) | +0.10% (+0.4) | +0.27% (+1.1) | +0.47% (+1.8) | +0.46% (+2.0) | +0.73% (+1.8) |
| (w) 0.25 R6 to game 8 | 4803 | +0.12% (+2.4) | +0.02% (+0.2) | +0.10% (+0.9) | +0.09% (+1.0) | -0.06% (-0.6) | +0.33% (+3.1) | +0.22% (+1.3) |
| (w) 0.4 R6 to game 8 | 4803 | +0.22% (+5.3) | +0.14% (+1.8) | +0.12% (+1.4) | +0.11% (+1.3) | +0.19% (+2.1) | +0.37% (+4.4) | +0.36% (+2.4) |
| (w) 0.5 R6 to game 8 | 4728 | +0.26% (+5.1) | +0.21% (+2.2) | +0.11% (+1.1) | +0.08% (+0.8) | +0.32% (+2.8) | +0.38% (+3.6) | +0.43% (+2.2) |
| (w) 0.6 R6 to game 8 | 4803 | +0.29% (+4.2) | +0.27% (+2.1) | +0.09% (+0.6) | +0.04% (+0.3) | +0.45% (+2.8) | +0.39% (+2.7) | +0.49% (+1.9) |
| (w) 0.75 R6 to game 8 | 4803 | +0.29% (+2.9) | +0.32% (+1.7) | +0.02% (+0.1) | -0.04% (-0.2) | +0.60% (+2.6) | +0.37% (+1.7) | +0.50% (+1.3) |
| (w) 0.85 R6 to game 8 | 4803 | +0.27% (+2.2) | +0.33% (+1.4) | -0.04% (-0.1) | -0.14% (-0.6) | +0.67% (+2.4) | +0.34% (+1.3) | +0.47% (+1.0) |
| (w) 1 R6 to game 8 | 4803 | +0.19% (+1.2) | +0.32% (+1.0) | -0.16% (-0.5) | -0.37% (-1.1) | +0.73% (+2.1) | +0.24% (+0.7) | +0.38% (+0.7) |
| (p) c 0.15, to game 4, last 4 | 1532 | +0.40% (+6.5) | +0.20% (+1.6) | +0.26% (+2.3) | +0.27% (+2.4) | +0.43% (+3.0) | +0.44% (+3.7) | +0.81% (+3.3) |
| (p) c 0.25, to game 4, last 4 | 1533 | +0.56% (+6.0) | +0.23% (+1.2) | +0.33% (+1.9) | +0.38% (+2.2) | +0.61% (+2.9) | +0.64% (+3.6) | +1.14% (+3.1) |
| (p) c 0.4, to game 4, last 4 | 1532 | +0.68% (+5.3) | +0.19% (+0.7) | +0.37% (+1.5) | +0.51% (+2.1) | +0.74% (+2.6) | +0.85% (+3.3) | +1.44% (+2.9) |
| (p) c 0.5, to game 4, last 4 | 1532 | +0.73% (+5.0) | +0.15% (+0.5) | +0.38% (+1.3) | +0.55% (+2.0) | +0.77% (+2.4) | +0.93% (+3.2) | +1.57% (+2.7) |
| (p) c 0.75, to game 4, last 4 | 1532 | +0.76% (+4.2) | +0.05% (+0.1) | +0.36% (+1.0) | +0.58% (+1.7) | +0.82% (+2.0) | +1.08% (+2.9) | +1.68% (+2.4) |
| (p) c 1, to game 4, last 4 | 1532 | +0.75% (+3.6) | -0.04% (-0.1) | +0.30% (+0.7) | +0.56% (+1.4) | +0.79% (+1.7) | +1.17% (+2.7) | +1.71% (+2.1) |
| (p) c 1.5, to game 4, last 4 | 1532 | +0.66% (+2.7) | -0.23% (-0.5) | +0.16% (+0.3) | +0.48% (+1.1) | +0.72% (+1.3) | +1.20% (+2.4) | +1.64% (+1.7) |
| (p) c 0.15, to game 5, last 4 | 2210 | +0.46% (+7.1) | +0.26% (+1.9) | +0.32% (+2.6) | +0.28% (+2.4) | +0.50% (+3.3) | +0.53% (+4.1) | +0.89% (+3.4) |
| (p) c 0.25, to game 5, last 4 | 2211 | +0.64% (+6.5) | +0.30% (+1.5) | +0.41% (+2.2) | +0.40% (+2.2) | +0.69% (+3.1) | +0.76% (+3.9) | +1.25% (+3.2) |
| (p) c 0.4, to game 5, last 4 | 2210 | +0.78% (+5.7) | +0.28% (+1.0) | +0.46% (+1.7) | +0.52% (+2.1) | +0.84% (+2.7) | +1.00% (+3.7) | +1.59% (+3.0) |
| (p) c 0.5, to game 5, last 4 | 2210 | +0.83% (+5.3) | +0.25% (+0.8) | +0.47% (+1.5) | +0.56% (+1.9) | +0.88% (+2.5) | +1.10% (+3.5) | +1.69% (+2.8) |
| (p) c 0.75, to game 5, last 4 | 2210 | +0.86% (+4.4) | +0.17% (+0.4) | +0.47% (+1.1) | +0.56% (+1.5) | +0.91% (+2.1) | +1.30% (+3.2) | +1.77% (+2.4) |
| (p) c 1, to game 5, last 4 | 2210 | +0.84% (+3.7) | +0.05% (+0.1) | +0.42% (+0.9) | +0.49% (+1.2) | +0.87% (+1.7) | +1.42% (+3.0) | +1.80% (+2.1) |
| (p) c 1.5, to game 5, last 4 | 2210 | +0.74% (+2.7) | -0.17% (-0.3) | +0.28% (+0.5) | +0.34% (+0.7) | +0.76% (+1.2) | +1.48% (+2.7) | +1.74% (+1.7) |
| (p) c 0.15, to game 6, last 4 | 2836 | +0.51% (+7.5) | +0.31% (+2.2) | +0.36% (+2.8) | +0.32% (+2.6) | +0.51% (+3.3) | +0.58% (+4.3) | +0.97% (+3.6) |
| (p) c 0.25, to game 6, last 4 | 2837 | +0.70% (+6.9) | +0.38% (+1.8) | +0.46% (+2.3) | +0.46% (+2.4) | +0.71% (+3.0) | +0.83% (+4.1) | +1.38% (+3.4) |
| (p) c 0.4, to game 6, last 4 | 2836 | +0.87% (+6.1) | +0.40% (+1.3) | +0.52% (+1.8) | +0.60% (+2.3) | +0.85% (+2.6) | +1.09% (+3.8) | +1.74% (+3.1) |
| (p) c 0.5, to game 6, last 4 | 2836 | +0.92% (+5.6) | +0.39% (+1.1) | +0.54% (+1.6) | +0.64% (+2.1) | +0.88% (+2.4) | +1.21% (+3.6) | +1.86% (+3.0) |
| (p) c 0.75, to game 6, last 4 | 2836 | +0.97% (+4.7) | +0.34% (+0.8) | +0.56% (+1.3) | +0.63% (+1.6) | +0.87% (+1.9) | +1.44% (+3.4) | +1.97% (+2.5) |
| (p) c 1, to game 6, last 4 | 2836 | +0.96% (+4.0) | +0.24% (+0.5) | +0.51% (+1.0) | +0.59% (+1.3) | +0.78% (+1.4) | +1.58% (+3.2) | +2.03% (+2.2) |
| (p) c 1.5, to game 6, last 4 | 2836 | +0.86% (+3.0) | +0.06% (+0.1) | +0.34% (+0.5) | +0.47% (+0.9) | +0.62% (+0.9) | +1.65% (+2.8) | +2.02% (+1.8) |
| (p) c 0.15, to game 8, last 4 | 3907 | +0.58% (+8.1) | +0.38% (+2.5) | +0.41% (+2.9) | +0.39% (+3.0) | +0.56% (+3.4) | +0.66% (+4.6) | +1.09% (+3.9) |
| (p) c 0.25, to game 8, last 4 | 3908 | +0.81% (+7.4) | +0.49% (+2.1) | +0.53% (+2.5) | +0.56% (+2.8) | +0.75% (+3.0) | +0.95% (+4.4) | +1.55% (+3.7) |
| (p) c 0.4, to game 8, last 4 | 3907 | +1.00% (+6.5) | +0.56% (+1.7) | +0.60% (+1.9) | +0.73% (+2.6) | +0.89% (+2.5) | +1.26% (+4.1) | +1.95% (+3.4) |
| (p) c 0.5, to game 8, last 4 | 3907 | +1.07% (+6.1) | +0.58% (+1.5) | +0.63% (+1.7) | +0.77% (+2.4) | +0.91% (+2.2) | +1.41% (+3.9) | +2.10% (+3.2) |
| (p) c 0.75, to game 8, last 4 | 3907 | +1.14% (+5.1) | +0.55% (+1.1) | +0.66% (+1.4) | +0.81% (+2.0) | +0.85% (+1.7) | +1.70% (+3.7) | +2.25% (+2.7) |
| (p) c 1, to game 8, last 4 | 3907 | +1.15% (+4.4) | +0.48% (+0.9) | +0.59% (+1.0) | +0.80% (+1.7) | +0.74% (+1.2) | +1.87% (+3.5) | +2.37% (+2.4) |
| (p) c 1.5, to game 8, last 4 | 3907 | +1.03% (+3.3) | +0.28% (+0.4) | +0.33% (+0.5) | +0.74% (+1.3) | +0.48% (+0.7) | +1.97% (+3.0) | +2.37% (+2.0) |
| (p) c 0.15, to game 4, last 8 | 1532 | +0.63% (+6.4) | +0.31% (+1.6) | +0.23% (+1.3) | +0.33% (+2.0) | +0.63% (+3.0) | +0.73% (+3.6) | +1.50% (+3.7) |
| (p) c 0.25, to game 4, last 8 | 1533 | +0.78% (+5.7) | +0.33% (+1.2) | +0.26% (+1.0) | +0.41% (+1.8) | +0.81% (+2.7) | +0.96% (+3.4) | +1.90% (+3.4) |
| (p) c 0.4, to game 4, last 8 | 1532 | +0.86% (+4.9) | +0.25% (+0.7) | +0.24% (+0.7) | +0.48% (+1.6) | +0.89% (+2.3) | +1.14% (+3.1) | +2.16% (+3.1) |
| (p) c 0.5, to game 4, last 8 | 1532 | +0.88% (+4.5) | +0.19% (+0.5) | +0.22% (+0.6) | +0.51% (+1.5) | +0.90% (+2.1) | +1.22% (+3.0) | +2.23% (+2.9) |
| (p) c 0.75, to game 4, last 8 | 1532 | +0.86% (+3.7) | +0.07% (+0.1) | +0.14% (+0.3) | +0.54% (+1.3) | +0.86% (+1.7) | +1.35% (+2.8) | +2.19% (+2.4) |
| (p) c 1, to game 4, last 8 | 1532 | +0.80% (+3.1) | -0.05% (-0.1) | +0.07% (+0.1) | +0.51% (+1.1) | +0.79% (+1.4) | +1.43% (+2.6) | +2.07% (+2.1) |
| (p) c 1.5, to game 4, last 8 | 1532 | +0.67% (+2.3) | -0.24% (-0.4) | -0.10% (-0.2) | +0.43% (+0.9) | +0.63% (+1.0) | +1.45% (+2.4) | +1.84% (+1.6) |
| (p) c 0.15, to game 5, last 8 | 2210 | +0.73% (+6.9) | +0.40% (+1.9) | +0.32% (+1.7) | +0.36% (+2.0) | +0.72% (+3.2) | +0.88% (+4.1) | +1.66% (+3.9) |
| (p) c 0.25, to game 5, last 8 | 2211 | +0.91% (+6.2) | +0.44% (+1.5) | +0.35% (+1.3) | +0.44% (+1.8) | +0.90% (+2.8) | +1.17% (+3.8) | +2.11% (+3.6) |
| (p) c 0.4, to game 5, last 8 | 2210 | +1.00% (+5.2) | +0.38% (+1.0) | +0.34% (+0.9) | +0.51% (+1.6) | +0.98% (+2.3) | +1.42% (+3.5) | +2.33% (+3.1) |
| (p) c 0.5, to game 5, last 8 | 2210 | +1.01% (+4.7) | +0.32% (+0.7) | +0.33% (+0.8) | +0.52% (+1.4) | +0.97% (+2.1) | +1.54% (+3.4) | +2.35% (+2.8) |
| (p) c 0.75, to game 5, last 8 | 2210 | +0.97% (+3.8) | +0.17% (+0.3) | +0.29% (+0.5) | +0.47% (+1.1) | +0.88% (+1.6) | +1.76% (+3.2) | +2.24% (+2.3) |
| (p) c 1, to game 5, last 8 | 2210 | +0.89% (+3.1) | +0.01% (+0.0) | +0.21% (+0.4) | +0.39% (+0.8) | +0.76% (+1.2) | +1.88% (+3.1) | +2.05% (+1.9) |
| (p) c 1.5, to game 5, last 8 | 2210 | +0.70% (+2.2) | -0.29% (-0.4) | +0.05% (+0.1) | +0.21% (+0.4) | +0.54% (+0.8) | +1.95% (+2.8) | +1.72% (+1.4) |
| (p) c 0.15, to game 6, last 8 | 2836 | +0.80% (+7.3) | +0.50% (+2.3) | +0.38% (+1.9) | +0.40% (+2.1) | +0.74% (+3.1) | +0.96% (+4.3) | +1.81% (+4.1) |
| (p) c 0.25, to game 6, last 8 | 2837 | +1.00% (+6.5) | +0.59% (+1.9) | +0.43% (+1.4) | +0.49% (+1.9) | +0.91% (+2.7) | +1.28% (+4.0) | +2.30% (+3.8) |
| (p) c 0.4, to game 6, last 8 | 2836 | +1.10% (+5.5) | +0.57% (+1.4) | +0.45% (+1.1) | +0.53% (+1.5) | +0.96% (+2.1) | +1.55% (+3.6) | +2.54% (+3.2) |
| (p) c 0.5, to game 6, last 8 | 2836 | +1.12% (+5.0) | +0.53% (+1.1) | +0.46% (+1.0) | +0.53% (+1.4) | +0.92% (+1.8) | +1.69% (+3.5) | +2.56% (+2.9) |
| (p) c 0.75, to game 6, last 8 | 2836 | +1.09% (+4.0) | +0.42% (+0.7) | +0.42% (+0.7) | +0.49% (+1.0) | +0.77% (+1.3) | +1.93% (+3.3) | +2.49% (+2.4) |
| (p) c 1, to game 6, last 8 | 2836 | +1.00% (+3.3) | +0.29% (+0.5) | +0.33% (+0.5) | +0.39% (+0.7) | +0.61% (+0.9) | +2.05% (+3.1) | +2.32% (+2.0) |
| (p) c 1.5, to game 6, last 8 | 2836 | +0.81% (+2.4) | +0.05% (+0.1) | +0.15% (+0.2) | +0.19% (+0.3) | +0.28% (+0.4) | +2.11% (+2.8) | +2.05% (+1.6) |
| (p) c 0.15, to game 8, last 8 | 3907 | +0.92% (+7.9) | +0.63% (+2.7) | +0.47% (+2.1) | +0.47% (+2.4) | +0.80% (+3.1) | +1.10% (+4.5) | +2.00% (+4.3) |
| (p) c 0.25, to game 8, last 8 | 3908 | +1.15% (+7.0) | +0.79% (+2.3) | +0.55% (+1.7) | +0.56% (+2.0) | +0.96% (+2.6) | +1.47% (+4.2) | +2.53% (+3.9) |
| (p) c 0.4, to game 8, last 8 | 3907 | +1.28% (+5.9) | +0.83% (+1.8) | +0.61% (+1.4) | +0.62% (+1.7) | +0.97% (+2.0) | +1.81% (+3.9) | +2.78% (+3.3) |
| (p) c 0.5, to game 8, last 8 | 3907 | +1.31% (+5.4) | +0.81% (+1.6) | +0.62% (+1.2) | +0.63% (+1.5) | +0.91% (+1.7) | +1.98% (+3.8) | +2.82% (+3.0) |
| (p) c 0.75, to game 8, last 8 | 3907 | +1.27% (+4.3) | +0.70% (+1.1) | +0.55% (+0.9) | +0.59% (+1.2) | +0.70% (+1.1) | +2.25% (+3.5) | +2.78% (+2.5) |
| (p) c 1, to game 8, last 8 | 3907 | +1.16% (+3.5) | +0.55% (+0.8) | +0.42% (+0.6) | +0.49% (+0.9) | +0.45% (+0.6) | +2.37% (+3.3) | +2.61% (+2.1) |
| (p) c 1.5, to game 8, last 8 | 3907 | +0.92% (+2.4) | +0.28% (+0.4) | +0.18% (+0.2) | +0.30% (+0.5) | -0.02% (-0.0) | +2.36% (+2.9) | +2.33% (+1.6) |
| (q) kappa 0.25 | 5555 | +0.41% (+10.4) | +0.41% (+4.9) | +0.29% (+3.7) | +0.22% (+3.4) | +0.38% (+4.6) | +0.44% (+5.4) | +0.67% (+4.5) |
| (q) kappa 0.5 | 5555 | +0.71% (+9.8) | +0.72% (+4.6) | +0.50% (+3.3) | +0.37% (+3.0) | +0.66% (+4.2) | +0.80% (+5.2) | +1.20% (+4.3) |
| (q) kappa 1 | 5555 | +1.12% (+8.8) | +1.21% (+4.4) | +0.71% (+2.7) | +0.56% (+2.5) | +0.94% (+3.4) | +1.31% (+4.8) | +1.94% (+4.0) |
| (q) kappa 1.5 | 5555 | +1.35% (+7.9) | +1.53% (+4.1) | +0.84% (+2.3) | +0.64% (+2.2) | +1.08% (+2.8) | +1.65% (+4.4) | +2.31% (+3.6) |
| (q) kappa 2 | 5555 | +1.47% (+7.1) | +1.70% (+3.8) | +0.92% (+2.1) | +0.68% (+1.9) | +1.14% (+2.5) | +1.87% (+4.2) | +2.43% (+3.2) |
| (q) kappa 3 | 5555 | +1.52% (+5.8) | +1.83% (+3.2) | +0.96% (+1.7) | +0.69% (+1.5) | +1.06% (+1.8) | +2.13% (+3.7) | +2.41% (+2.5) |
| (q) kappa 4 | 5555 | +1.46% (+4.8) | +1.83% (+2.8) | +0.90% (+1.3) | +0.62% (+1.1) | +0.85% (+1.2) | +2.27% (+3.4) | +2.25% (+2.0) |
| (q) kappa 6 | 5555 | +1.22% (+3.3) | +1.74% (+2.2) | +0.64% (+0.8) | +0.41% (+0.6) | +0.26% (+0.3) | +2.30% (+2.9) | +1.86% (+1.4) |
| (p) c 0.25, to game 10, last 8 (ext) | 4761 | +1.22% (+7.1) | +0.98% (+2.7) | +0.63% (+1.8) | +0.55% (+1.9) | +0.92% (+2.4) | +1.58% (+4.3) | +2.62% (+3.9) |
| (p) c 0.4, to game 10, last 8 (ext) | 4760 | +1.35% (+6.0) | +1.08% (+2.3) | +0.70% (+1.5) | +0.59% (+1.5) | +0.88% (+1.7) | +1.95% (+4.0) | +2.86% (+3.3) |
| (p) c 0.5, to game 10, last 8 (ext) | 4760 | +1.38% (+5.4) | +1.09% (+2.0) | +0.71% (+1.3) | +0.58% (+1.3) | +0.80% (+1.4) | +2.12% (+3.8) | +2.90% (+3.0) |
| (p) c 0.75, to game 10, last 8 (ext) | 4760 | +1.31% (+4.2) | +1.02% (+1.6) | +0.61% (+0.9) | +0.48% (+0.9) | +0.49% (+0.7) | +2.36% (+3.5) | +2.80% (+2.4) |
| (p) c 1, to game 10, last 8 (ext) | 4760 | +1.17% (+3.4) | +0.92% (+1.3) | +0.47% (+0.6) | +0.33% (+0.6) | +0.17% (+0.2) | +2.44% (+3.2) | +2.61% (+2.0) |
| (p) c 0.25, to game 12, last 8 (ext) | 5382 | +1.28% (+7.2) | +1.14% (+3.1) | +0.68% (+1.9) | +0.56% (+1.9) | +0.91% (+2.3) | +1.65% (+4.4) | +2.67% (+3.9) |
| (p) c 0.4, to game 12, last 8 (ext) | 5381 | +1.41% (+6.0) | +1.29% (+2.6) | +0.76% (+1.5) | +0.60% (+1.5) | +0.85% (+1.6) | +2.02% (+4.0) | +2.89% (+3.3) |
| (p) c 0.5, to game 12, last 8 (ext) | 5381 | +1.43% (+5.4) | +1.32% (+2.4) | +0.75% (+1.3) | +0.58% (+1.3) | +0.75% (+1.3) | +2.17% (+3.8) | +2.93% (+3.0) |
| (p) c 0.75, to game 12, last 8 (ext) | 5381 | +1.35% (+4.2) | +1.30% (+1.9) | +0.64% (+0.9) | +0.48% (+0.9) | +0.41% (+0.6) | +2.38% (+3.4) | +2.80% (+2.4) |
| (p) c 1, to game 12, last 8 (ext) | 5381 | +1.19% (+3.3) | +1.22% (+1.6) | +0.48% (+0.6) | +0.33% (+0.5) | +0.04% (+0.0) | +2.41% (+3.1) | +2.59% (+2.0) |
| (p) c 0.25, to game 14, last 8 (ext) | 5794 | +1.31% (+7.3) | +1.24% (+3.3) | +0.74% (+2.0) | +0.57% (+1.9) | +0.89% (+2.2) | +1.68% (+4.3) | +2.70% (+3.9) |
| (p) c 0.4, to game 14, last 8 (ext) | 5793 | +1.45% (+6.1) | +1.42% (+2.8) | +0.82% (+1.6) | +0.61% (+1.5) | +0.81% (+1.5) | +2.04% (+3.9) | +2.91% (+3.2) |
| (p) c 0.5, to game 14, last 8 (ext) | 5793 | +1.46% (+5.4) | +1.45% (+2.6) | +0.82% (+1.4) | +0.59% (+1.3) | +0.69% (+1.1) | +2.18% (+3.7) | +2.94% (+2.9) |
| (p) c 0.75, to game 14, last 8 (ext) | 5793 | +1.36% (+4.2) | +1.45% (+2.1) | +0.71% (+1.0) | +0.48% (+0.9) | +0.30% (+0.4) | +2.36% (+3.3) | +2.80% (+2.3) |
| (p) c 1, to game 14, last 8 (ext) | 5793 | +1.18% (+3.2) | +1.37% (+1.8) | +0.56% (+0.7) | +0.32% (+0.5) | -0.14% (-0.2) | +2.35% (+2.9) | +2.56% (+1.9) |
| (p) c 0.25, to game 17, last 8 (ext) | 5899 | +1.34% (+7.3) | +1.34% (+3.5) | +0.79% (+2.1) | +0.58% (+1.9) | +0.87% (+2.1) | +1.70% (+4.3) | +2.73% (+3.9) |
| (p) c 0.4, to game 17, last 8 (ext) | 5898 | +1.47% (+6.0) | +1.54% (+3.0) | +0.89% (+1.7) | +0.62% (+1.5) | +0.77% (+1.4) | +2.04% (+3.8) | +2.92% (+3.2) |
| (p) c 0.5, to game 17, last 8 (ext) | 5898 | +1.48% (+5.4) | +1.57% (+2.7) | +0.89% (+1.5) | +0.60% (+1.2) | +0.62% (+1.0) | +2.16% (+3.6) | +2.96% (+2.9) |
| (p) c 0.75, to game 17, last 8 (ext) | 5898 | +1.35% (+4.0) | +1.57% (+2.2) | +0.78% (+1.1) | +0.47% (+0.8) | +0.14% (+0.2) | +2.29% (+3.1) | +2.78% (+2.3) |
| (p) c 1, to game 17, last 8 (ext) | 5898 | +1.15% (+3.1) | +1.49% (+1.9) | +0.64% (+0.8) | +0.28% (+0.4) | -0.35% (-0.4) | +2.24% (+2.7) | +2.52% (+1.8) |
| (p) c 0.25, to game 10, last 12 (ext) | 4761 | +1.34% (+6.7) | +1.23% (+3.1) | +0.56% (+1.4) | +0.56% (+1.6) | +1.17% (+2.6) | +1.83% (+4.3) | +2.65% (+3.4) |
| (p) c 0.4, to game 10, last 12 (ext) | 4760 | +1.43% (+5.5) | +1.34% (+2.6) | +0.58% (+1.1) | +0.56% (+1.2) | +1.12% (+1.9) | +2.21% (+4.0) | +2.70% (+2.7) |
| (p) c 0.5, to game 10, last 12 (ext) | 4760 | +1.42% (+4.9) | +1.34% (+2.3) | +0.57% (+1.0) | +0.53% (+1.1) | +1.03% (+1.6) | +2.36% (+3.8) | +2.63% (+2.4) |
| (p) c 0.75, to game 10, last 12 (ext) | 4760 | +1.32% (+3.9) | +1.30% (+1.9) | +0.48% (+0.7) | +0.41% (+0.7) | +0.73% (+0.9) | +2.57% (+3.5) | +2.35% (+1.8) |
| (p) c 1, to game 10, last 12 (ext) | 4760 | +1.17% (+3.1) | +1.20% (+1.6) | +0.33% (+0.4) | +0.27% (+0.4) | +0.39% (+0.5) | +2.64% (+3.3) | +2.09% (+1.5) |
| (p) c 0.25, to game 12, last 12 (ext) | 5382 | +1.41% (+6.8) | +1.43% (+3.5) | +0.62% (+1.5) | +0.57% (+1.6) | +1.17% (+2.5) | +1.92% (+4.3) | +2.69% (+3.3) |
| (p) c 0.4, to game 12, last 12 (ext) | 5381 | +1.49% (+5.6) | +1.58% (+3.0) | +0.64% (+1.2) | +0.57% (+1.2) | +1.08% (+1.8) | +2.29% (+4.0) | +2.71% (+2.6) |
| (p) c 0.5, to game 12, last 12 (ext) | 5381 | +1.48% (+5.0) | +1.60% (+2.7) | +0.63% (+1.0) | +0.54% (+1.0) | +0.98% (+1.4) | +2.43% (+3.8) | +2.62% (+2.3) |
| (p) c 0.75, to game 12, last 12 (ext) | 5381 | +1.35% (+3.8) | +1.59% (+2.2) | +0.51% (+0.7) | +0.42% (+0.7) | +0.60% (+0.8) | +2.61% (+3.4) | +2.30% (+1.7) |
| (p) c 1, to game 12, last 12 (ext) | 5381 | +1.18% (+3.0) | +1.53% (+1.9) | +0.35% (+0.4) | +0.27% (+0.4) | +0.19% (+0.2) | +2.64% (+3.1) | +1.99% (+1.4) |
| (p) c 0.25, to game 14, last 12 (ext) | 5794 | +1.45% (+6.8) | +1.56% (+3.7) | +0.69% (+1.6) | +0.59% (+1.6) | +1.14% (+2.4) | +1.95% (+4.3) | +2.71% (+3.3) |
| (p) c 0.4, to game 14, last 12 (ext) | 5793 | +1.53% (+5.6) | +1.73% (+3.2) | +0.72% (+1.3) | +0.59% (+1.2) | +1.04% (+1.7) | +2.32% (+3.9) | +2.71% (+2.6) |
| (p) c 0.5, to game 14, last 12 (ext) | 5793 | +1.51% (+5.0) | +1.75% (+2.9) | +0.72% (+1.1) | +0.56% (+1.0) | +0.92% (+1.3) | +2.44% (+3.7) | +2.60% (+2.3) |
| (p) c 0.75, to game 14, last 12 (ext) | 5793 | +1.36% (+3.8) | +1.76% (+2.4) | +0.61% (+0.8) | +0.43% (+0.7) | +0.46% (+0.6) | +2.59% (+3.3) | +2.25% (+1.7) |
| (p) c 1, to game 14, last 12 (ext) | 5793 | +1.17% (+2.9) | +1.70% (+2.1) | +0.46% (+0.5) | +0.27% (+0.4) | -0.02% (-0.0) | +2.59% (+3.0) | +1.92% (+1.3) |
| (p) c 0.25, to game 17, last 12 (ext) | 5899 | +1.49% (+6.9) | +1.68% (+3.9) | +0.75% (+1.7) | +0.60% (+1.6) | +1.12% (+2.2) | +1.98% (+4.2) | +2.72% (+3.3) |
| (p) c 0.4, to game 17, last 12 (ext) | 5898 | +1.55% (+5.6) | +1.85% (+3.3) | +0.80% (+1.4) | +0.60% (+1.2) | +0.98% (+1.5) | +2.31% (+3.8) | +2.70% (+2.6) |
| (p) c 0.5, to game 17, last 12 (ext) | 5898 | +1.53% (+4.9) | +1.88% (+3.0) | +0.80% (+1.2) | +0.58% (+1.0) | +0.82% (+1.1) | +2.42% (+3.6) | +2.58% (+2.2) |
| (p) c 0.75, to game 17, last 12 (ext) | 5898 | +1.34% (+3.6) | +1.88% (+2.5) | +0.70% (+0.9) | +0.42% (+0.6) | +0.27% (+0.3) | +2.52% (+3.1) | +2.20% (+1.6) |
| (p) c 1, to game 17, last 12 (ext) | 5898 | +1.13% (+2.8) | +1.81% (+2.1) | +0.57% (+0.6) | +0.24% (+0.3) | -0.28% (-0.3) | +2.49% (+2.8) | +1.85% (+1.2) |
| (p) c 0.25, to game 10, last 17 (ext) | 4761 | +1.40% (+6.5) | +1.25% (+2.9) | +0.57% (+1.3) | +0.69% (+1.9) | +1.29% (+2.7) | +1.98% (+4.4) | +2.59% (+3.1) |
| (p) c 0.4, to game 10, last 17 (ext) | 4760 | +1.46% (+5.3) | +1.32% (+2.4) | +0.54% (+1.0) | +0.72% (+1.5) | +1.23% (+2.0) | +2.33% (+4.0) | +2.55% (+2.4) |
| (p) c 0.5, to game 10, last 17 (ext) | 4760 | +1.43% (+4.7) | +1.32% (+2.2) | +0.49% (+0.8) | +0.69% (+1.3) | +1.13% (+1.7) | +2.46% (+3.8) | +2.43% (+2.1) |
| (p) c 0.75, to game 10, last 17 (ext) | 4760 | +1.30% (+3.7) | +1.25% (+1.8) | +0.34% (+0.5) | +0.56% (+0.9) | +0.77% (+1.0) | +2.67% (+3.6) | +2.12% (+1.6) |
| (p) c 1, to game 10, last 17 (ext) | 4760 | +1.12% (+2.9) | +1.16% (+1.5) | +0.15% (+0.2) | +0.41% (+0.6) | +0.37% (+0.4) | +2.75% (+3.3) | +1.81% (+1.2) |
| (p) c 0.25, to game 12, last 17 (ext) | 5382 | +1.47% (+6.6) | +1.45% (+3.3) | +0.63% (+1.4) | +0.71% (+1.8) | +1.29% (+2.6) | +2.08% (+4.4) | +2.63% (+3.1) |
| (p) c 0.4, to game 12, last 17 (ext) | 5381 | +1.52% (+5.4) | +1.57% (+2.8) | +0.59% (+1.0) | +0.73% (+1.5) | +1.21% (+1.9) | +2.42% (+4.0) | +2.55% (+2.3) |
| (p) c 0.5, to game 12, last 17 (ext) | 5381 | +1.49% (+4.8) | +1.59% (+2.5) | +0.54% (+0.8) | +0.70% (+1.3) | +1.09% (+1.5) | +2.54% (+3.8) | +2.41% (+2.0) |
| (p) c 0.75, to game 12, last 17 (ext) | 5381 | +1.32% (+3.6) | +1.55% (+2.1) | +0.35% (+0.5) | +0.57% (+0.9) | +0.64% (+0.8) | +2.72% (+3.5) | +2.03% (+1.5) |
| (p) c 1, to game 12, last 17 (ext) | 5381 | +1.12% (+2.8) | +1.50% (+1.8) | +0.15% (+0.2) | +0.40% (+0.6) | +0.19% (+0.2) | +2.76% (+3.2) | +1.65% (+1.1) |
| (p) c 0.25, to game 14, last 17 (ext) | 5794 | +1.52% (+6.7) | +1.59% (+3.5) | +0.70% (+1.5) | +0.73% (+1.8) | +1.27% (+2.4) | +2.12% (+4.4) | +2.65% (+3.0) |
| (p) c 0.4, to game 14, last 17 (ext) | 5793 | +1.56% (+5.4) | +1.72% (+3.0) | +0.67% (+1.1) | +0.75% (+1.5) | +1.15% (+1.7) | +2.44% (+3.9) | +2.54% (+2.3) |
| (p) c 0.5, to game 14, last 17 (ext) | 5793 | +1.51% (+4.7) | +1.74% (+2.7) | +0.62% (+0.9) | +0.73% (+1.3) | +0.99% (+1.4) | +2.55% (+3.7) | +2.37% (+1.9) |
| (p) c 0.75, to game 14, last 17 (ext) | 5793 | +1.33% (+3.5) | +1.73% (+2.2) | +0.45% (+0.6) | +0.56% (+0.9) | +0.47% (+0.6) | +2.70% (+3.3) | +1.95% (+1.4) |
| (p) c 1, to game 14, last 17 (ext) | 5793 | +1.11% (+2.7) | +1.68% (+2.0) | +0.27% (+0.3) | +0.38% (+0.5) | -0.04% (-0.0) | +2.71% (+3.0) | +1.55% (+1.0) |
| (p) c 0.25, to game 17, last 17 (ext) | 5899 | +1.55% (+6.7) | +1.71% (+3.7) | +0.77% (+1.6) | +0.75% (+1.8) | +1.25% (+2.3) | +2.13% (+4.3) | +2.66% (+3.0) |
| (p) c 0.4, to game 17, last 17 (ext) | 5898 | +1.57% (+5.3) | +1.85% (+3.1) | +0.75% (+1.2) | +0.77% (+1.5) | +1.08% (+1.6) | +2.42% (+3.8) | +2.51% (+2.2) |
| (p) c 0.5, to game 17, last 17 (ext) | 5898 | +1.52% (+4.6) | +1.86% (+2.8) | +0.70% (+1.0) | +0.73% (+1.3) | +0.87% (+1.2) | +2.53% (+3.6) | +2.32% (+1.9) |
| (p) c 0.75, to game 17, last 17 (ext) | 5898 | +1.30% (+3.4) | +1.84% (+2.3) | +0.54% (+0.7) | +0.55% (+0.8) | +0.27% (+0.3) | +2.63% (+3.1) | +1.87% (+1.3) |
| (p) c 1, to game 17, last 17 (ext) | 5898 | +1.04% (+2.5) | +1.75% (+2.0) | +0.35% (+0.4) | +0.34% (+0.5) | -0.32% (-0.3) | +2.60% (+2.8) | +1.45% (+0.9) |
| (p) c 0.15, to game 24, last 12 (ext) | 5898 | +1.30% (+8.1) | +1.44% (+4.4) | +0.71% (+2.2) | +0.58% (+2.0) | +1.02% (+2.8) | +1.59% (+4.6) | +2.39% (+3.9) |
| (p) c 0.25, to game 24, last 12 (ext) | 5899 | +1.52% (+6.8) | +1.81% (+4.0) | +0.83% (+1.8) | +0.62% (+1.6) | +1.08% (+2.1) | +2.00% (+4.1) | +2.74% (+3.3) |
| (p) c 0.4, to game 24, last 12 (ext) | 5898 | +1.57% (+5.4) | +1.98% (+3.4) | +0.88% (+1.5) | +0.61% (+1.2) | +0.89% (+1.3) | +2.29% (+3.6) | +2.68% (+2.5) |
| (p) c 0.5, to game 24, last 12 (ext) | 5898 | +1.52% (+4.7) | +2.00% (+3.0) | +0.88% (+1.3) | +0.56% (+1.0) | +0.65% (+0.9) | +2.38% (+3.4) | +2.55% (+2.1) |
| (p) c 0.15, to game 34, last 12 (ext) | 5898 | +1.32% (+8.1) | +1.52% (+4.6) | +0.75% (+2.3) | +0.59% (+2.0) | +1.01% (+2.7) | +1.61% (+4.5) | +2.41% (+3.8) |
| (p) c 0.25, to game 34, last 12 (ext) | 5899 | +1.54% (+6.8) | +1.88% (+4.1) | +0.88% (+1.9) | +0.62% (+1.6) | +1.05% (+2.0) | +2.00% (+4.0) | +2.76% (+3.2) |
| (p) c 0.4, to game 34, last 12 (ext) | 5898 | +1.56% (+5.3) | +2.04% (+3.4) | +0.93% (+1.5) | +0.60% (+1.2) | +0.79% (+1.2) | +2.27% (+3.5) | +2.67% (+2.4) |
| (p) c 0.5, to game 34, last 12 (ext) | 5898 | +1.50% (+4.6) | +2.06% (+3.0) | +0.92% (+1.3) | +0.54% (+0.9) | +0.52% (+0.7) | +2.35% (+3.3) | +2.52% (+2.1) |
| (p) c 0.15, to game 24, last 17 (ext) | 5898 | +1.40% (+7.9) | +1.53% (+4.3) | +0.75% (+2.1) | +0.70% (+2.3) | +1.15% (+2.8) | +1.77% (+4.7) | +2.46% (+3.6) |
| (p) c 0.25, to game 24, last 17 (ext) | 5899 | +1.59% (+6.6) | +1.83% (+3.8) | +0.85% (+1.7) | +0.77% (+1.8) | +1.20% (+2.2) | +2.14% (+4.1) | +2.67% (+2.9) |
| (p) c 0.4, to game 24, last 17 (ext) | 5898 | +1.57% (+5.1) | +1.97% (+3.2) | +0.81% (+1.3) | +0.77% (+1.4) | +0.95% (+1.3) | +2.40% (+3.6) | +2.47% (+2.2) |
| (p) c 0.5, to game 24, last 17 (ext) | 5898 | +1.49% (+4.4) | +1.97% (+2.8) | +0.76% (+1.1) | +0.71% (+1.2) | +0.68% (+0.9) | +2.48% (+3.4) | +2.26% (+1.8) |
| (p) c 0.15, to game 34, last 17 (ext) | 5898 | +1.43% (+7.9) | +1.60% (+4.4) | +0.79% (+2.2) | +0.71% (+2.2) | +1.14% (+2.8) | +1.78% (+4.6) | +2.48% (+3.6) |
| (p) c 0.25, to game 34, last 17 (ext) | 5899 | +1.60% (+6.6) | +1.90% (+3.9) | +0.89% (+1.8) | +0.78% (+1.8) | +1.17% (+2.0) | +2.15% (+4.0) | +2.67% (+2.9) |
| (p) c 0.4, to game 34, last 17 (ext) | 5898 | +1.56% (+5.0) | +2.03% (+3.2) | +0.84% (+1.3) | +0.76% (+1.4) | +0.85% (+1.2) | +2.38% (+3.5) | +2.44% (+2.1) |
| (p) c 0.5, to game 34, last 17 (ext) | 5898 | +1.46% (+4.2) | +2.02% (+2.8) | +0.77% (+1.1) | +0.68% (+1.1) | +0.55% (+0.7) | +2.45% (+3.2) | +2.22% (+1.7) |
| (p) c 0.15, to game 14, last 12 (ext) | 5793 | +1.22% (+8.0) | +1.24% (+4.0) | +0.60% (+2.0) | +0.55% (+2.1) | +1.04% (+3.0) | +1.54% (+4.7) | +2.33% (+3.9) |
| (p) c 0.15, to game 17, last 12 (ext) | 5898 | +1.26% (+8.0) | +1.33% (+4.2) | +0.65% (+2.1) | +0.56% (+2.1) | +1.03% (+2.9) | +1.57% (+4.7) | +2.36% (+3.9) |
| (p) c 0.15, to game 14, last 17 (ext) | 5793 | +1.32% (+7.9) | +1.31% (+3.9) | +0.63% (+1.9) | +0.66% (+2.3) | +1.17% (+3.1) | +1.71% (+4.8) | +2.38% (+3.6) |
| (p) c 0.15, to game 17, last 17 (ext) | 5898 | +1.36% (+7.9) | +1.41% (+4.1) | +0.68% (+2.0) | +0.68% (+2.3) | +1.16% (+3.0) | +1.74% (+4.8) | +2.42% (+3.6) |
- (w) 6-game window to game k: nested picks 2022 w|0.85|8, 2023 w|0.75|6, 2024 w|0.85|6, 2025 w|0.85|6, 2026 w|1|4 -> 2022-26 +0.342% (+3.1); pooled optimum w|1|4 +0.38% (+4.1); x boot 5-95% 0.75 to 1, plateau 0.75 to 1 (centre 1); k boot 5-95% 4 to 8, plateau 4 to 6 (centre 6); plateau 5 of 35 cells; bootstrap argmins {'w|1|4': 0.43, 'w|1|6': 0.3, 'w|0.85|6': 0.08666666666666667, 'w|1|5': 0.06, 'w|0.75|8': 0.05, 'w|0.85|8': 0.02}
- (p) last season fading: nested picks 2022 p|0.5|34|12, 2023 p|0.5|34|12, 2024 p|0.4|34|17, 2025 p|0.25|34|17, 2026 p|0.4|24|17 -> 2022-26 +1.397% (+4.0); pooled optimum p|0.25|34|17 +1.60% (+6.6); k boot 5-95% 17 to 34, plateau 14 to 34 (centre 24); c boot 5-95% 0.25 to 0.5, plateau 0.25 to 0.5 (centre 0.4); L boot 5-95% 12 to 17, plateau 12 to 17 (centre 17); plateau 13 of 136 cells; bootstrap argmins {'p|0.25|34|17': 0.46, 'p|0.4|34|12': 0.10333333333333333, 'p|0.4|34|17': 0.07666666666666666, 'p|0.4|24|17': 0.06666666666666667, 'p|0.4|17|17': 0.056666666666666664, 'p|0.25|34|12': 0.04666666666666667}
- (q) last season pseudo-games: nested picks 2022 q|3, 2023 q|3, 2024 q|3, 2025 q|3, 2026 q|3 -> 2022-26 +1.460% (+4.9); pooled optimum q|3 +1.52% (+5.8); kappa boot 5-95% 2 to 4, plateau 2 to 3 (centre 2.5); plateau 2 of 8 cells; bootstrap argmins {'q|3': 0.67, 'q|2': 0.22666666666666666, 'q|4': 0.09, 'q|1.5': 0.01, 'q|6': 0.0033333333333333335}
- nested over all 179 (+ control): picks 2022 p|0.5|34|12, 2023 p|0.5|34|12, 2024 p|0.4|34|17, 2025 p|0.25|34|17, 2026 p|0.4|24|17; 2022-26 +1.397% (+4.0); by season +0.92% (+1.3) | +0.54% (+0.9) | +0.85% (+1.2) | +2.15% (+4.0) | +2.47% (+2.2); F* = (p) c 0.4, to game 24, last 17
- all cells: pooled optimum p|0.25|34|17 +1.60% (+6.6); bootstrap family share {'p': 0.94, 'q': 0.06, 'w': 0.0}, argmins {'p|0.25|34|17': 0.4033333333333333, 'p|0.4|24|17': 0.11, 'p|0.4|34|12': 0.07666666666666666, 'p|0.4|34|17': 0.056666666666666664, 'p|0.4|17|17': 0.04666666666666667, 'q|3': 0.04}; plateau 13 cells {'p': 13, 'q': 0, 'w': 0}; k: {'boot_5_95': [17.0, 34.0], 'boot_median': 34.0, 'plateau': [14, 34], 'plateau_centre': 24.0}
- the lead (w) 1 R6 to game 5: all rows +0.348% (+3.5); by season +0.17% (+0.9) | +0.09% (+0.5) | +0.24% (+1.2) | +0.47% (+2.0) | +0.58% (+2.9) | +0.52% (+1.4); its rows (games 3-5) +0.87% (+3.6); by season +0.49% (+0.9) | +0.25% (+0.5) | +0.68% (+1.2) | +1.34% (+2.0) | +1.59% (+2.9) | +0.89% (+1.4)
| Segment | rows (2026) | F* p|0.4|24|17 | best w w|1|4 | best p p|0.25|34|17 | best q q|3 | lead w|1|5 |
|---|---|---|---|---|---|---|
| game 3 | 973 (142) | +3.34% (+2.9) | +1.62% (+3.2) | +3.45% (+3.7) | +2.91% (+3.0) | +1.62% (+3.2) |
| game 4 | 918 (131) | +3.15% (+3.0) | +1.10% (+3.0) | +3.14% (+3.8) | +2.96% (+3.4) | +1.10% (+3.0) |
| game 5 | 835 (102) | +0.52% (+0.6) | +0.00% (+0.0) | +0.78% (+1.1) | +0.61% (+0.8) | -0.25% (-0.8) |
| games 6-8 | 2082 (220) | +1.44% (+3.1) | +0.00% (+0.0) | +1.36% (+3.8) | +1.50% (+3.8) | +0.00% (+0.0) |
| games 6-8, 2021-25 only | 1862 | +1.17% (+2.5) | +0.00% (+0.0) | +1.12% (+3.1) | +1.29% (+3.2) | +0.00% (+0.0) |
| games 9+ | 2321 (41) | +0.28% (+0.7) | +0.00% (+0.0) | +0.34% (+1.0) | +0.21% (+0.5) | +0.00% (+0.0) |
| games 9+, 2021-25 only | 2280 | +0.61% (+2.3) | +0.00% (+0.0) | +0.56% (+2.7) | +0.60% (+2.3) | +0.00% (+0.0) |
| has last season | 5899 (527) | +1.88% (+5.2) | +0.51% (+4.7) | +1.92% (+6.6) | +1.82% (+5.8) | +0.47% (+4.0) |
| no last season | 1230 (109) | +0.00% (+0.0) | -0.29% (-2.6) | +0.00% (+0.0) | +0.00% (+0.0) | -0.28% (-2.0) |
| same team | 4458 (433) | +2.27% (+5.9) | +0.64% (+5.9) | +2.19% (+7.2) | +2.01% (+6.1) | +0.57% (+4.9) |
| changed team | 1441 (94) | +0.74% (+0.8) | +0.14% (+0.4) | +1.16% (+1.5) | +1.42% (+1.7) | +0.21% (+0.6) |
| top 36 | 2608 (247) | +2.52% (+5.7) | +0.40% (+3.2) | +2.30% (+6.4) | +2.22% (+6.0) | +0.25% (+1.8) |
| changed team, games 3-5 | 576 (57) | +0.08% (+0.0) | +0.12% (+0.2) | +0.89% (+0.6) | +1.24% (+0.8) | +0.29% (+0.4) |
| same team, games 3-5 | 1635 (246) | +3.85% (+4.9) | +1.67% (+6.1) | +3.78% (+6.0) | +3.22% (+4.8) | +1.51% (+5.1) |

### TE target share (report only; every TE cell is in the registry, `share_te_diag`)

#### TE target share, next game: 4676 rows with 3+ healthy season games (1220 more under 3: identical under every form); share MAE today 0.04622; control vs wrrecent's cell a 0.25: 0.0e+00
- (w) 6-game window to game k: nested picks 2022 w|1|4, 2023 w|1|4, 2024 w|0.85|6, 2025 w|1|4, 2026 w|1|4 -> 2022-26 +0.402% (+3.1); pooled optimum w|1|6 +0.45% (+3.1); x boot 5-95% 1 to 1, plateau 0.85 to 1 (centre 1); k boot 5-95% 4 to 6, plateau 4 to 6 (centre 5); plateau 5 of 35 cells; bootstrap argmins {'w|1|6': 0.44333333333333336, 'w|1|4': 0.30333333333333334, 'w|1|5': 0.19666666666666666, 'w|1|8': 0.03, 'w|0.85|8': 0.01, 'w|0.85|6': 0.006666666666666667}
- (p) last season fading: nested picks 2022 p|0.4|17|8, 2023 p|0.5|14|8, 2024 p|0.4|17|8, 2025 p|0.25|34|12, 2026 p|0.25|34|12 -> 2022-26 +1.372% (+4.3); pooled optimum p|0.25|24|17 +1.43% (+4.8); k boot 5-95% 10 to 34, plateau 12 to 34 (centre 17); c boot 5-95% 0.25 to 0.5, plateau 0.25 to 0.4 (centre 0.25); L boot 5-95% 8 to 17, plateau 8 to 17 (centre 12); plateau 14 of 136 cells; bootstrap argmins {'p|0.25|34|12': 0.21666666666666667, 'p|0.25|34|17': 0.17, 'p|0.25|24|17': 0.12, 'p|0.25|17|17': 0.08333333333333333, 'p|0.5|17|8': 0.043333333333333335, 'p|0.4|17|12': 0.043333333333333335}
- (q) last season pseudo-games: nested picks 2022 q|2, 2023 q|3, 2024 q|2, 2025 q|3, 2026 q|3 -> 2022-26 +1.459% (+4.4); pooled optimum q|3 +1.42% (+4.5); kappa boot 5-95% 2 to 3, plateau 2 to 3 (centre 2.5); plateau 2 of 8 cells; bootstrap argmins {'q|3': 0.6866666666666666, 'q|2': 0.27666666666666667, 'q|4': 0.03666666666666667}
- nested over all 179 (+ control): picks 2022 p|0.4|17|8, 2023 p|0.5|14|8, 2024 p|0.4|17|8, 2025 p|0.25|34|12, 2026 p|0.25|34|12; 2022-26 +1.372% (+4.3); by season +1.57% (+2.5) | +0.19% (+0.3) | +1.68% (+2.8) | +0.53% (+0.9) | +2.89% (+2.9); F* = (p) c 0.25, to game 34, last 12
- all cells: pooled optimum p|0.25|24|17 +1.43% (+4.8); bootstrap family share {'p': 0.6766666666666666, 'q': 0.3233333333333333, 'w': 0.0}, argmins {'q|3': 0.24666666666666667, 'p|0.25|34|12': 0.18333333333333332, 'p|0.25|34|17': 0.09666666666666666, 'p|0.25|24|17': 0.06333333333333334, 'q|2': 0.06, 'p|0.25|17|17': 0.043333333333333335}; plateau 16 cells {'p': 14, 'q': 2, 'w': 0}; k: {'boot_5_95': [10.0, 34.0], 'boot_median': 24.0, 'plateau': [12, 34], 'plateau_centre': 17.0}
- the lead (w) 1 R6 to game 5: all rows +0.430% (+3.4); by season +0.36% (+1.5) | +0.35% (+1.4) | -0.16% (-0.5) | +0.48% (+2.0) | +0.13% (+0.4) | +1.43% (+2.9); its rows (games 3-5) +1.04% (+3.1); by season +1.00% (+1.5) | +1.04% (+1.4) | -0.49% (-0.5) | +1.51% (+2.0) | +0.37% (+0.4) | +2.86% (+3.0)

| Segment | rows (2026) | F* p|0.25|34|12 | best w w|1|6 | best p p|0.25|24|17 | best q q|3 | lead w|1|5 |
|---|---|---|---|---|---|---|
| game 3 | 595 (93) | +2.81% (+2.3) | +1.28% (+1.8) | +2.89% (+2.2) | +3.21% (+2.4) | +1.28% (+1.8) |
| game 4 | 555 (86) | +4.16% (+3.7) | +1.79% (+3.4) | +4.20% (+3.6) | +4.16% (+3.4) | +1.79% (+3.4) |
| game 5 | 536 (79) | +1.05% (+1.1) | -0.05% (-0.1) | +0.99% (+1.0) | +0.66% (+0.6) | -0.05% (-0.1) |
| games 6-8 | 1388 (194) | +0.73% (+1.7) | +0.04% (+0.2) | +0.73% (+1.6) | +0.73% (+1.5) | +0.00% (+0.0) |
| games 6-8, 2021-25 only | 1194 | +0.50% (+1.1) | -0.03% (-0.1) | +0.50% (+1.0) | +0.49% (+0.9) | +0.00% (+0.0) |
| games 9+ | 1602 (44) | +0.48% (+1.3) | +0.00% (+0.0) | +0.49% (+1.2) | +0.44% (+0.9) | +0.00% (+0.0) |
| games 9+, 2021-25 only | 1558 | +0.48% (+2.0) | +0.00% (+0.0) | +0.44% (+1.8) | +0.40% (+1.2) | +0.00% (+0.0) |
| has last season | 4026 (440) | +1.64% (+5.1) | +0.45% (+2.8) | +1.65% (+4.8) | +1.64% (+4.4) | +0.47% (+3.3) |
| no last season | 650 (56) | +0.00% (+0.0) | +0.38% (+1.3) | +0.00% (+0.0) | +0.00% (+0.0) | +0.14% (+0.7) |
| same team | 3229 (379) | +1.98% (+5.8) | +0.42% (+2.4) | +2.01% (+5.6) | +2.03% (+5.3) | +0.46% (+3.0) |
| changed team | 797 (61) | -0.01% (-0.0) | +0.46% (+1.1) | -0.23% (-0.2) | -0.33% (-0.2) | +0.34% (+0.9) |
| top 36 | 885 (89) | +2.91% (+4.9) | +0.18% (+0.6) | +2.94% (+4.7) | +3.04% (+4.6) | +0.32% (+1.2) |
| changed team, games 3-5 | 302 (35) | +0.16% (+0.1) | +0.97% (+1.1) | -0.06% (-0.0) | -0.20% (-0.1) | +0.97% (+1.1) |
| same team, games 3-5 | 1112 (190) | +3.90% (+4.7) | +1.15% (+2.7) | +3.93% (+4.4) | +4.00% (+4.3) | +1.15% (+2.7) |

### Named WRs: the full lists

#### 2026 Week 12: top 36 WR by Base, expected targets (share x projected team targets)
| WR | team | season games | today | F* p|0.4|24|17 | lead w|1|5 | best w w|1|4 | best p p|0.25|34|17 | best q q|3 |
|---|---|---|---|---|---|---|---|---|
| Jaxon Smith-Njigba | SEA | 10 | 11.9 | -0.19 | +0.00 | +0.00 | -0.15 | -0.15 |
| Ja'Marr Chase | CIN | 9 | 9.8 | +0.22 | +0.00 | +0.00 | +0.17 | +0.18 |
| CeeDee Lamb | DAL | 11 | 11.4 | -0.26 | +0.00 | +0.00 | -0.20 | -0.28 |
| Amon-Ra St. Brown | DET | 10 | 10.0 | +0.28 | +0.00 | +0.00 | +0.22 | +0.22 |
| Justin Jefferson | MIN | 8 | 10.0 | -0.12 | +0.00 | +0.00 | -0.09 | -0.09 |
| Malik Nabers | NYG | 10 | 8.5 | +0.07 | +0.00 | +0.00 | +0.05 | +0.00 |
| Nico Collins | HOU | 8 | 7.8 | +0.06 | +0.00 | +0.00 | +0.04 | +0.05 |
| George Pickens | DAL | 8 | 9.0 | -0.24 | +0.00 | +0.00 | -0.19 | -0.19 |
| Drake London | ATL | 10 | 8.5 | +0.14 | +0.00 | +0.00 | +0.10 | +0.14 |
| Zay Flowers | BAL | 8 | 9.5 | -0.03 | +0.00 | +0.00 | -0.02 | -0.02 |
| Chris Olave | NO | 10 | 9.6 | +0.08 | +0.00 | +0.00 | +0.06 | +0.07 |
| Luther Burden III | CHI | 10 | 7.3 | -0.48 | +0.00 | +0.00 | -0.37 | -0.50 |
| Garrett Wilson | NYJ | 10 | 8.5 | +0.29 | +0.00 | +0.00 | +0.22 | +0.52 |
| Chimere Dike | TEN | 4 | 3.4 | +0.74 | +0.38 | +0.38 | +0.61 | +0.58 |
| Jakobi Meyers | JAX | 10 | 5.8 | +0.48 | +0.00 | +0.00 | +0.38 | +0.38 |
| DeVonta Smith | PHI | 5 | 13.3 | -1.67 | +0.35 | +0.00 | -1.33 | -1.24 |
| Christian Watson | GB | 10 | 7.4 | -0.16 | +0.00 | +0.00 | -0.12 | -0.21 |
| Tetairoa McMillan | CAR | 10 | 8.3 | -0.03 | +0.00 | +0.00 | -0.02 | -0.02 |
| Rashee Rice | KC | 7 | 6.6 | +0.53 | +0.00 | +0.00 | +0.38 | +0.72 |
| KC Concepcion | CLE | 9 | 6.7 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| DJ Moore | BUF | 6 | 7.8 | -1.21 | +0.00 | +0.00 | -0.97 | -0.83 |
| Carnell Tate | TEN | 8 | 8.3 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| Matthew Golden | GB | 10 | 9.6 | -0.79 | +0.00 | +0.00 | -0.60 | -0.92 |
| Jameson Williams | DET | 10 | 5.9 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| Deebo Samuel Sr. | SF | 6 | 4.3 | +1.06 | +0.00 | +0.00 | +0.82 | +0.83 |
| Stefon Diggs | WAS | 9 | 6.9 | -0.04 | +0.00 | +0.00 | -0.03 | -0.03 |
| Dohnte Meyers | CIN | 8 | 2.6 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| Myles Price | MIN | 4 | 3.7 | +0.00 | +0.11 | +0.11 | +0.00 | +0.00 |
| Ladd McConkey | LAC | 5 | 6.6 | -0.12 | +0.11 | +0.00 | -0.10 | -0.09 |
| Malik Washington | MIA | 10 | 5.8 | -0.52 | +0.00 | +0.00 | -0.41 | -0.39 |
| KaVontae Turpin | DAL | 1 | 3.2 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| Rome Odunze | CHI | 9 | 6.2 | +0.40 | +0.00 | +0.00 | +0.31 | +0.36 |
| Mike Evans | SF | 5 | 8.0 | +0.11 | +0.14 | +0.00 | +0.08 | +0.12 |
| Emeka Egbuka | TB | 8 | 6.6 | +0.02 | +0.00 | +0.00 | +0.01 | +0.01 |
| Zavion Thomas | CHI | 2 | 3.1 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| Jaylen Waddle | DEN | 9 | 6.3 | +0.13 | +0.00 | +0.00 | +0.10 | +0.10 |
- F* p|0.4|24|17: mean move 0.29 targets; 10 of 36 move 0.3+, 7 move 0.5+; largest DeVonta Smith -1.67, DJ Moore -1.21, Deebo Samuel Sr. +1.06, Matthew Golden -0.79, Chimere Dike +0.74
- lead w|1|5: mean move 0.03 targets; 2 of 36 move 0.3+, 0 move 0.5+; largest Chimere Dike +0.38, DeVonta Smith +0.35, Mike Evans +0.14, Ladd McConkey +0.11, Myles Price +0.11
- best w w|1|4: mean move 0.01 targets; 1 of 36 move 0.3+, 0 move 0.5+; largest Chimere Dike +0.38, Myles Price +0.11, Jaxon Smith-Njigba +0.00, Ja'Marr Chase +0.00, CeeDee Lamb +0.00
- best p p|0.25|34|17: mean move 0.23 targets; 10 of 36 move 0.3+, 5 move 0.5+; largest DeVonta Smith -1.33, DJ Moore -0.97, Deebo Samuel Sr. +0.82, Chimere Dike +0.61, Matthew Golden -0.60
- best q q|3: mean move 0.26 targets; 11 of 36 move 0.3+, 7 move 0.5+; largest DeVonta Smith -1.24, Matthew Golden -0.92, DJ Moore -0.83, Deebo Samuel Sr. +0.83, Rashee Rice +0.72

#### 2026 Week 5: top 36 WR by Base, expected targets (share x projected team targets)
| WR | team | season games | today | F* p|0.4|24|17 | lead w|1|5 | best w w|1|4 | best p p|0.25|34|17 | best q q|3 |
|---|---|---|---|---|---|---|---|---|
| Jaxon Smith-Njigba | SEA | 4 | 11.1 | -0.26 | -0.30 | -0.30 | -0.21 | -0.19 |
| Puka Nacua | LA | 2 | 11.4 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| CeeDee Lamb | DAL | 4 | 10.1 | -0.08 | +0.05 | +0.05 | -0.06 | -0.07 |
| Amon-Ra St. Brown | DET | 4 | 11.4 | +0.62 | +0.21 | +0.21 | +0.51 | +0.45 |
| Chris Olave | NO | 4 | 10.9 | -0.11 | +0.31 | +0.31 | -0.09 | -0.08 |
| Drake London | ATL | 4 | 8.1 | +0.29 | +0.06 | +0.06 | +0.22 | +0.24 |
| Nico Collins | HOU | 2 | 7.8 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| Michael Wilson | ARI | 4 | 10.8 | -1.90 | +0.34 | +0.34 | -1.55 | -1.45 |
| Garrett Wilson | NYJ | 4 | 8.1 | +0.73 | +0.33 | +0.33 | +0.53 | +0.91 |
| Malik Washington | MIA | 4 | 8.4 | -1.90 | -0.25 | -0.25 | -1.55 | -1.35 |
| Jaylen Waddle | DEN | 4 | 6.0 | +0.80 | +0.23 | +0.23 | +0.65 | +0.59 |
| Parker Washington | JAX | 4 | 7.1 | -0.39 | -0.21 | -0.21 | -0.30 | -0.34 |
| Ja'Marr Chase | CIN | 3 | 8.5 | +1.21 | +0.41 | +0.41 | +0.99 | +0.94 |
| Christian Watson | GB | 4 | 7.3 | -0.33 | -0.17 | -0.17 | -0.25 | -0.33 |
| Davante Adams | LA | 4 | 9.9 | +0.02 | -0.29 | -0.29 | +0.01 | +0.02 |
| Dohnte Meyers | CIN | 2 | 5.1 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| Malik Nabers | NYG | 4 | 7.4 | +0.36 | +0.04 | +0.04 | +0.25 | +0.00 |
| Isaiah Williams | NYJ | 4 | 3.5 | +0.13 | +0.33 | +0.33 | +0.10 | +0.13 |
| Deebo Samuel Sr. | SF | 4 | 4.7 | +1.33 | +0.14 | +0.14 | +1.06 | +1.03 |
| Justin Jefferson | MIN | 2 | 9.8 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| Zay Flowers | BAL | 3 | 9.1 | +0.01 | +0.16 | +0.16 | +0.01 | +0.01 |
| DK Metcalf | PIT | 4 | 7.4 | -0.03 | -0.17 | -0.17 | -0.03 | -0.02 |
| Luther Burden III | CHI | 4 | 7.5 | -1.24 | -0.12 | -0.12 | -0.96 | -1.06 |
| Jameson Williams | DET | 4 | 5.8 | +0.34 | -0.02 | -0.02 | +0.28 | +0.25 |
| George Pickens | DAL | 4 | 7.5 | +0.20 | -0.18 | -0.18 | +0.16 | +0.15 |
| Josh Downs | IND | 4 | 6.9 | -0.67 | -0.20 | -0.20 | -0.54 | -0.48 |
| Matthew Golden | GB | 4 | 8.3 | -1.42 | -0.16 | -0.16 | -1.10 | -1.32 |
| KaVontae Turpin | DAL | 0 | 3.0 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| Romeo Doubs | NE | 4 | 5.5 | +0.10 | +0.23 | +0.23 | +0.08 | +0.08 |
| Mike Evans | SF | 3 | 6.6 | +0.67 | -0.15 | -0.15 | +0.51 | +0.70 |
| Rashid Shaheed | SEA | 4 | 4.6 | +0.23 | -0.33 | -0.33 | +0.19 | +0.17 |
| Carnell Tate | TEN | 4 | 8.6 | +0.00 | +0.26 | +0.26 | +0.00 | +0.00 |
| Myles Price | MIN | 1 | 1.5 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| Emeka Egbuka | TB | 4 | 6.6 | +0.58 | -0.22 | -0.22 | +0.47 | +0.42 |
| Jaylin Noel | HOU | 3 | 2.6 | -0.20 | +0.13 | +0.13 | -0.17 | -0.18 |
| Tee Higgins | CIN | 4 | 8.2 | -0.90 | -0.02 | -0.02 | -0.73 | -0.71 |
- F* p|0.4|24|17: mean move 0.47 targets; 17 of 36 move 0.3+, 13 move 0.5+; largest Malik Washington -1.90, Michael Wilson -1.90, Matthew Golden -1.42, Deebo Samuel Sr. +1.33, Luther Burden III -1.24
- lead w|1|5: mean move 0.17 targets; 7 of 36 move 0.3+, 0 move 0.5+; largest Ja'Marr Chase +0.41, Michael Wilson +0.34, Rashid Shaheed -0.33, Garrett Wilson +0.33, Isaiah Williams +0.33
- best w w|1|4: mean move 0.17 targets; 7 of 36 move 0.3+, 0 move 0.5+; largest Ja'Marr Chase +0.41, Michael Wilson +0.34, Rashid Shaheed -0.33, Garrett Wilson +0.33, Isaiah Williams +0.33
- best p p|0.25|34|17: mean move 0.38 targets; 14 of 36 move 0.3+, 12 move 0.5+; largest Malik Washington -1.55, Michael Wilson -1.55, Matthew Golden -1.10, Deebo Samuel Sr. +1.06, Ja'Marr Chase +0.99
- best q q|3: mean move 0.38 targets; 15 of 36 move 0.3+, 10 move 0.5+; largest Michael Wilson -1.45, Malik Washington -1.35, Matthew Golden -1.32, Luther Burden III -1.06, Deebo Samuel Sr. +1.03
