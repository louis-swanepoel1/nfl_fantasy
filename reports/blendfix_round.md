# Blend fix round: the line lean and the expected starter's quality (Dec 2026)

## Decision

| Part | RB | WR | TE |
|---|---|---|---|
| **A: the line lean** (served = (1−w)·blend + w·champion, w = 0.5 × clip((\|implied − 22\| − 3)/9, 0, 1), this week and next week) | **adopted** (sound path) | **adopted** (sound path) | **adopted** (sound path) |
| **B: the expected starter's quality inputs** (`qb_good`, `om_qvol`, `om_newqb`, `qb_good × om_tsh_c`, `qb_good × om_xtgt_cq`), **L2 member only** | not applicable (RB rows already carry them as champion inputs) | **adopted** (sound path; +0.02%, z 2.5, 6/6) | **adopted** (sound path; level, z −0.6) |

Neither part passes the 2-SE path anywhere: the gains are real but small (≤ 0.06% pooled). They pass the
sound-and-not-harmful path (pooled, 2026 and targeted-rows z all ≥ −1) at every position adopted.

- **WR, A+B against the shipped blend:** +0.06% (z 1.8), every season won, 2026 +0.05%, extreme-line rows +0.12%,
  low-QB-tercile starters +0.17% (z 1.8), top 12 +0.18%, top 24 +0.10%.
- **RB, A:** +0.05% (z 1.2), 6/6, top 12 +0.15%. **TE, A+B:** −0.02% (z −0.7), 5/6, 2026 −0.01%, top 12 +0.15%.
- **What it doesn't fix:** WR low-QB-tercile starters still trail the champion by 2.24% with A+B (−2.42% before).
  The lean recovers about a tenth of that gap; B adds nothing there in L2.
- **Live Week 13:** Douglas 9.06 → 7.62 (w 0.5, implied 10.0), McConkey 7.55 → 7.67 (w 0.07). The pair goes from
  Douglas +1.5 to McConkey +0.06. Etienne and Chase Brown don't move (w 0). Eight of 391 this-week rows move more
  than 1 point.

## What changed

- **`scripts/blend_model.py`:**
  - The lean's constants sit in one place (`LEAN_POS`, `LEAN_COL`, `LEAN_CENTRE` 22, `LEAN_DEAD` 3, `LEAN_SPAN` 9,
    `LEAN_MAX` 0.5), with `lean_weight` and `lean`.
  - `Blend.from_members(..., implied=)` leans the median and the mean alike, toward the champion's median and mean.
    Each is floored at 0 and the range is rebuilt from the leaned pair, so it stays coherent. Each recipe also
    returns `median_raw`/`mean_raw`.
  - `score`/`score_row` stay unleaned by default (`lean=False`), so the parity runs and the walk-forward series
    are unchanged.
  - `INPUT_EXTRA` registers the extra inputs at WR and TE.
- **`scripts/blend_live.py`:** the kept row (`ROW_KEEP`) carries `implied`, so fast builds re-lean from the private
  copy. `finish()` leans only `this` and `next` (`LEAN_KINDS`); neutral later-week rows and a missing implied total
  get w = 0. The output guard checks `median_raw`, because its band was fitted on unleaned numbers. A fallback
  position never reaches `finish`, so it is unaffected.
- **`scripts/fsg/champ.py`:** the legacy group stores each position's champion inputs plus `INPUT_EXTRA`. The two
  products (`DERIVED`) are computed when both factors are known and are otherwise null. NEEDS and
  `own_model.FEATURES` are unchanged, so the champion's numbers don't move.
- **`scripts/train_blend.py`:**
  - `check_inputs` refuses a matrix without the extra columns, or a walk-forward file not tagged
    `"inputs": {"extra": [...]}` with the same list.
  - M1 trains on `m1_columns` (the old set); only `EXTRA_MEMBERS = ("L2",)` read the extras.
  - `influential` keeps any extra column whose influence is over the floor, even beyond the top 15.
- **`scripts/dev/train_weekly.py`:**
  - The preflight (`ready`) checks each wf file's inputs tag.
  - The matrices step checks that the extra columns exist and are under 50% null.
  - Verify checks that the export reads them.
- **Exports:** `data/models/blend_WR/` and `blend_TE/` were refitted as of 2026 W13 through `train_blend.fit`, with
  full guards. Only L2.json and export.json change; M1.json and champ.json are byte-identical.
  - WR column guard: `om_qvol`, `qbq_x_tsh` and `qbq_x_xtgt` are influential.
  - TE later-weeks column guard: `qbq_x_tsh`, `qbq_x_xtgt` and `qb_good`.
- **Walk-forward history:** rebuilt from scratch for WR and TE (`scripts/dev/blendfix/rebuild_wf.py`; every graded
  week 2021 → 2026 W12 in order, each export reading only the weeks before it). WR took about 16 minutes and TE
  about 9.
- **Dev tools:** `scripts/dev/blendfix/evaltab.py` (the tables), `parity_new.py` and `live_pair.py`.

## Why L2 only (part B)

The first design gave the extra columns to both members. At WR that failed: −0.05% (z −1.1), 2026 −0.17%, and
low-QB starters −0.66% (z −3.1). The decomposition explains why:

| WR | Pooled | Low-QB-tercile starters |
|---|---|---|
| L2 with the inputs vs old L2 | +0.02% (z 2.5) | level |
| M1 with the inputs vs old M1 | −0.10% | −1.36% |
| Old M1, seed 2 vs seed 1 (no input change) | — | −0.78% (z −2.2) |
| M1 with the inputs vs old, both at seed 2 | — | +0.38% |

M1 subsamples half its columns per tree (`feature_fraction` 0.5), so inserting columns re-draws every tree, much
like a reseed. Its "loss" on low-QB rows is the size of the seed noise and flips sign with the seed. L2 reads the
columns deterministically and gains. So only L2 reads them, and M1 reproduces the old member exactly (max
difference 0.0).

## Tables (rolling origin 2021–26, identical rows, paired SEs clustered by team-game, control exactly 0)

How to read the subsets:
- **Extreme-line rows** are rows with w > 0.
- **Low-QB-tercile starters** are the expected starter's `qb_good` in the bottom tercile, among top-24 WR (top-12
  RB/TE) by the champion's projection.
- **Top 12 and top 24** are by the champion's projection each week.
- **Sound (target)** names the targeted subset that was checked.


### WR: part A (line lean) against the shipped number, rows 13068

Rows with w > 0: 5703 (43.6%), w = 0.5: 4; low-QB tercile cut qb_good < -0.022

| Candidate (vs base) | Pooled | Seasons won/tied | 2021 .. 2026 % | 2026 | Extreme-line rows | Low-QB-tercile starters | Top 12 | Top 24 | 2-SE | Sound (target) |
|---|---|---|---|---|---|---|---|---|---|---|
| control (ship vs ship) | +0.00% (z +0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (z +0.0) | +0.00% (z +0.0) (n 4364) | +0.00% (z +0.0) (n 481) | +0.00% (z +0.0) | +0.00% (z +0.0) | fail | pass (extreme) |
| A: ship + lean | +0.04% (z +1.2) | 6/6 | +0.08 +0.03 +0.03 +0.04 -0.02 +0.06 | +0.06% (z +0.7) | +0.10% (z +1.2) (n 4364) | +0.17% (z +2.2) (n 481) | +0.14% (z +1.4) | +0.07% (z +1.1) | fail | pass (extreme) |
| A against the champion | +2.36% (z +10.0) | 6/6 | +2.95 +1.85 +1.67 +1.69 +3.70 +2.31 | +2.31% (z +3.7) | +2.09% (z +5.7) (n 4364) | -2.24% (z -2.3) (n 481) | +0.64% (z +1.1) | +0.74% (z +1.8) | pass | pass (extreme) |
| ship against the champion | +2.33% (z +9.3) | 6/6 | +2.88 +1.82 +1.64 +1.65 +3.72 +2.26 | +2.26% (z +3.4) | +1.99% (z +4.7) (n 4364) | -2.42% (z -2.4) (n 481) | +0.50% (z +0.8) | +0.71% (z +1.6) | pass | pass (extreme) |

### RB: part A (line lean) against the shipped number, rows 7717

Rows with w > 0: 3398 (44.0%), w = 0.5: 3; low-QB tercile cut qb_good < -0.021

| Candidate (vs base) | Pooled | Seasons won/tied | 2021 .. 2026 % | 2026 | Extreme-line rows | Low-QB-tercile starters | Top 12 | Top 24 | 2-SE | Sound (target) |
|---|---|---|---|---|---|---|---|---|---|---|
| control (ship vs ship) | +0.00% (z +0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (z +0.0) | +0.00% (z +0.0) (n 2610) | +0.00% (z +0.0) (n 255) | +0.00% (z +0.0) | +0.00% (z +0.0) | fail | pass (extreme) |
| A: ship + lean | +0.05% (z +1.2) | 6/6 | +0.07 -0.04 +0.03 +0.13 +0.02 +0.07 | +0.07% (z +0.7) | +0.11% (z +1.0) (n 2610) | +0.18% (z +1.7) (n 255) | +0.15% (z +1.8) | +0.10% (z +1.7) | fail | pass (extreme) |
| A against the champion | +2.14% (z +7.3) | 6/6 | +2.55 +2.51 +2.07 +1.31 +2.47 +1.89 | +1.89% (z +2.6) | +2.21% (z +4.9) (n 2610) | +0.38% (z +0.3) (n 255) | +0.41% (z +0.7) | +0.55% (z +1.3) | pass | pass (extreme) |
| ship against the champion | +2.10% (z +6.8) | 6/6 | +2.47 +2.55 +2.05 +1.18 +2.45 +1.83 | +1.83% (z +2.4) | +2.10% (z +4.1) (n 2610) | +0.20% (z +0.2) (n 255) | +0.35% (z +0.6) | +0.51% (z +1.2) | pass | pass (extreme) |

### TE: part A (line lean) against the shipped number, rows 7801

Rows with w > 0: 3377 (43.3%), w = 0.5: 1; low-QB tercile cut qb_good < -0.023

| Candidate (vs base) | Pooled | Seasons won/tied | 2021 .. 2026 % | 2026 | Extreme-line rows | Low-QB-tercile starters | Top 12 | Top 24 | 2-SE | Sound (target) |
|---|---|---|---|---|---|---|---|---|---|---|
| control (ship vs ship) | +0.00% (z +0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (z +0.0) | +0.00% (z +0.0) (n 2583) | +0.00% (z +0.0) (n 237) | +0.00% (z +0.0) | +0.00% (z +0.0) | fail | pass (extreme) |
| A: ship + lean | -0.02% (z -0.6) | 5/6 | -0.14 +0.01 -0.03 -0.05 +0.10 +0.00 | +0.00% (z +0.0) | -0.02% (z -0.2) (n 2583) | -0.06% (z -0.4) (n 237) | +0.15% (z +1.7) | +0.07% (z +1.4) | fail | pass (extreme) |
| A against the champion | +1.84% (z +7.3) | 6/6 | +2.78 +1.21 +1.59 +1.61 +1.23 +2.50 | +2.50% (z +4.0) | +1.63% (z +3.9) (n 2583) | +0.42% (z +0.3) (n 237) | +0.11% (z +0.2) | +1.06% (z +3.0) | pass | pass (extreme) |
| ship against the champion | +1.85% (z +7.0) | 6/6 | +2.92 +1.20 +1.62 +1.67 +1.13 +2.50 | +2.50% (z +3.7) | +1.66% (z +3.4) (n 2583) | +0.48% (z +0.4) (n 237) | -0.06% (z -0.1) | +1.00% (z +2.6) | pass | pass (extreme) |


### WR: part B (expected-starter quality inputs) and A+B, rows 13068

| Candidate (vs base) | Pooled | Seasons won/tied | 2021 .. 2026 % | 2026 | Extreme-line rows | Low-QB-tercile starters | Top 12 | Top 24 | 2-SE | Sound (target) |
|---|---|---|---|---|---|---|---|---|---|---|
| control (ship vs ship) | +0.00% (z +0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (z +0.0) | +0.00% (z +0.0) (n 4364) | +0.00% (z +0.0) (n 481) | +0.00% (z +0.0) | +0.00% (z +0.0) | fail | pass (qb_low) |
| B: refit with the QB inputs | +0.02% (z +2.5) | 6/6 | +0.06 -0.00 +0.01 +0.04 +0.03 -0.00 | -0.00% (z -0.0) | +0.03% (z +1.8) (n 4364) | -0.00% (z -0.0) (n 481) | +0.06% (z +2.4) | +0.04% (z +2.3) | fail | pass (qb_low) |
| A+B against the ship | +0.06% (z +1.8) | 6/6 | +0.13 +0.03 +0.03 +0.07 +0.01 +0.05 | +0.05% (z +0.6) | +0.12% (z +1.5) (n 4364) | +0.17% (z +1.8) (n 481) | +0.18% (z +1.7) | +0.10% (z +1.5) | fail | pass (extreme) |
| A+B against A (B's increment) | +0.02% (z +2.3) | 6/6 | +0.05 +0.00 +0.01 +0.04 +0.03 -0.00 | -0.00% (z -0.1) | +0.02% (z +1.5) (n 4364) | +0.01% (z +0.1) (n 481) | +0.05% (z +2.3) | +0.04% (z +2.1) | fail | pass (qb_low) |
| B against the champion | +2.35% (z +9.4) | 6/6 | +2.94 +1.82 +1.65 +1.69 +3.75 +2.26 | +2.26% (z +3.4) | +2.03% (z +4.8) (n 4364) | -2.42% (z -2.4) (n 481) | +0.54% (z +0.9) | +0.71% (z +1.6) | pass | fail (qb_low) |
| A+B against the champion | +2.38% (z +10.1) | 6/6 | +3.00 +1.85 +1.67 +1.72 +3.73 +2.31 | +2.31% (z +3.7) | +2.12% (z +5.7) (n 4364) | -2.24% (z -2.3) (n 481) | +0.65% (z +1.1) | +0.78% (z +1.9) | pass | fail (qb_low) |


### TE: part B (expected-starter quality inputs) and A+B, rows 7801

| Candidate (vs base) | Pooled | Seasons won/tied | 2021 .. 2026 % | 2026 | Extreme-line rows | Low-QB-tercile starters | Top 12 | Top 24 | 2-SE | Sound (target) |
|---|---|---|---|---|---|---|---|---|---|---|
| control (ship vs ship) | +0.00% (z +0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (z +0.0) | +0.00% (z +0.0) (n 2583) | +0.00% (z +0.0) (n 237) | +0.00% (z +0.0) | +0.00% (z +0.0) | fail | pass (qb_low) |
| B: refit with the QB inputs | -0.00% (z -0.6) | 4/6 | -0.00 +0.00 -0.01 +0.02 -0.01 -0.01 | -0.01% (z -0.4) | +0.00% (z +0.7) (n 2583) | -0.01% (z -0.4) (n 237) | +0.00% (z +0.4) | -0.00% (z -0.1) | fail | pass (qb_low) |
| A+B against the ship | -0.02% (z -0.7) | 5/6 | -0.15 +0.01 -0.04 -0.04 +0.08 -0.01 | -0.01% (z -0.1) | -0.02% (z -0.2) (n 2583) | -0.07% (z -0.4) (n 237) | +0.15% (z +1.7) | +0.07% (z +1.3) | fail | pass (extreme) |
| A+B against A (B's increment) | -0.00% (z -0.8) | 4/6 | -0.00 +0.00 -0.00 +0.01 -0.01 -0.01 | -0.01% (z -0.6) | +0.00% (z +0.4) (n 2583) | -0.01% (z -0.5) (n 237) | +0.00% (z +0.2) | -0.00% (z -0.3) | fail | pass (qb_low) |
| B against the champion | +1.85% (z +7.0) | 6/6 | +2.91 +1.20 +1.62 +1.68 +1.11 +2.50 | +2.50% (z +3.7) | +1.66% (z +3.4) (n 2583) | +0.47% (z +0.4) (n 237) | -0.09% (z -0.2) | +1.00% (z +2.6) | pass | pass (qb_low) |
| A+B against the champion | +1.83% (z +7.3) | 6/6 | +2.77 +1.21 +1.59 +1.63 +1.21 +2.49 | +2.49% (z +4.0) | +1.64% (z +3.9) (n 2583) | +0.41% (z +0.3) (n 237) | +0.13% (z +0.3) | +1.07% (z +3.0) | pass | pass (qb_low) |

**Through the real code path (part A).** `Blend.score(lean=True)` on the 2025–26 exports reproduces the research's
leaned numbers to within 5.1e-13 (WR, 3,610 rows), 5.4e-14 (RB) and 2.5e-13 (TE). There are no differences from
the research's pooled numbers.

## Parity of the new exports (`parity_new.py`)

| Pos | Week | Rows | L2 vs numpy | M1 vs LightGBM | Recipe vs walk-forward file |
|---|---|---|---|---|---|
| WR | 2024 W6 | 125 | 3.7e-14 | 0.0 | L2 1.9e-13, E4 9.6e-14 |
| WR | 2025 W14 | 131 | 4.3e-14 | 0.0 | L2 2.5e-13, E4 1.3e-13 |
| WR | 2026 W12 | 150 | 1.0e-13 | 0.0 | L2 5.2e-13, E4 2.6e-13 |
| TE | 2024 W6 | 77 | 2.8e-14 | 0.0 | L2 1.3e-13, E6 9.9e-14, R3 7.3e-14 |
| TE | 2026 W12 | 100 | 4.1e-14 | 0.0 | L2 5.3e-13, E6 2.1e-13, R3 1.6e-13 |

## Live Week 13 (one build, scored four ways from the same rows: `live_pair.py --alt-models`)

| Player | Own model | Before | A | B | A+B (served) | w (implied) |
|---|---|---|---|---|---|---|
| Ladd McConkey | 9.44 | 7.55 | 7.68 | 7.54 | **7.67** | 0.07 (17.75) |
| Caleb Douglas | 6.26 | 9.06 | 7.66 | 8.97 | **7.62** | 0.50 (10.0) |
| Travis Etienne Jr. | 8.86 | 9.21 | 9.21 | — | **9.21** | 0 |
| Chase Brown | 12.27 | 12.19 | 12.19 | — | **12.19** | 0 |

- **Next week (Week 14):** McConkey 7.45 → 7.43 and Douglas 8.34 → 8.27, both at w = 0 (B only).
- **Rows moving more than 1 point with A+B:**
  - this week: RB 4 of 105, WR 4 of 182, TE 0 of 104;
  - next week: RB 1 of 98, WR 0, TE 0.
- **B alone** moves no row by more than 1 point (WR max 0.19).
- **Guards:** none tripped, the next-week column guards included. No warnings.
- **Fast build** (`FAST_BUILD=1`, from the private copy): every RB/WR/TE row was re-served. The largest difference
  from the full build is 0.03 (rounding), and the fast blend step took 10.1 s.

## Time and memory of the blend step

| Build | Seconds | Peak memory |
|---|---|---|
| Before | 85.5 | 4.45 GB |
| A | 83.8 | 4.45 GB |
| A+B (scoring doubled for the four-way check) | 85.1 | 4.45 GB |

Both are unchanged within noise. The refit itself takes 94.6 s at WR (61.7 s of it guards) and 32.4 s at TE.

## Tests

- New tests, all fast and in `OFFLINE_TESTS`:
  - `tests/test_blend_lean.py`: the weight, the recipe, `finish`, the output guard reading raw values, and a fast
    refinish keeping the lean.
  - `tests/test_blend_extra_train.py`: `m1_columns`, `check_inputs`, and extras in the column guard. It skips
    without numpy.
- New test classes in existing modules:
  - `tests/test_fs_champ.py` `TestBlendExtra`;
  - `tests/test_train_workflow.py`: the preflight refuses an untagged wf file, and verify needs the extra columns.
- Breaking any rule (the centre, the dead zone, leaning neutral rows, guarding on leaned numbers, M1 reading the
  extras, an untagged file passing) fails at least one of these.
- `scripts/dev/gate.py --no-numpy`: 2,306 tests OK (51 skipped).
- `OFFLINE_TESTS` + `TRAIN_TESTS` with numpy: 2,306 tests OK (4 skipped).

## Not done

- No midweek replay of earlier 2026 weeks with the new exports.
- The two parts were not tested with other lean shapes. The shape is the research's, as briefed.
- The WR low-QB-starter gap to the champion (−2.24%) is still open.

## Review fixes (6 Dec 2026, `reports/blendfix_review.md`)

### B1 (permanent part): every walk-forward week carries its own inputs tag
- `train_blend.extend` now writes `"inputs": {"extra": [...]}` into each week entry it adds (WR and TE; RB reads no
  extra inputs, so its entries are unchanged). Older code doesn't write that field.
- One check, `blend_model.wf_input_problem(st, pos)`, reads the file's tag and every week's. A week added by older code
  is named ("N week(s) were added without WR's extra inputs ... (older code extended it): 2026|13") and the file is
  refused. It is called by `train_blend.check_inputs` (every fit and `extend`), `train_weekly.check_wf_inputs`
  (the preflight) and now the verify step too (the store the run just extended).
- `blend-train`: the local commit was rebuilt as **77de5da** (replacing 94aaeb5, same parent 40c7f7d, still a
  fast-forward of `origin/blend-train`, not pushed). Only `wf/WR.json.gz` and `wf/TE.json.gz` change: every week
  entry (all 96 at each position came from `extend` with the extras) gained its tag; the series are byte-for-byte
  the same numbers. Exports don't depend on the files' bytes. The new code's preflight on it gives
  `{'RB': [13], 'WR': [13], 'TE': [13]}`, todo=true; parity through `fit` on it is unchanged (WR 2026 W12: L2 vs file
  5.2e-13, E4 2.6e-13; TE: L2 5.3e-13, E6 2.1e-13, R3 1.6e-13; M1 0.0).
- With this, the "push first, merge later" order of B1 now fails loudly after the merge instead of mixing designs:
  the week old code added has no tag. The merge-then-push order is still the one to follow.

### S1: the lean on next week's rows (and its half share in later weeks), scored
`scripts/dev/blendfix/next_lean.py`. Rows: the rolling-origin later-weeks history (`review.py later`,
`reports/foundation_champion_check.md` 8d): at every build week w = 2..16 of 2021–26, next week's rows built
point-in-time and scored by members fitted before w; graded where he played week w + h for the same team.
Base = the shipped next-week number (the later recipe: RB E6, WR E4, TE E6, + the median shift as of w, the week's
real constant: the stored recs had the first row's, wrong in 27 WR and 9 TE weeks, which this corrects); later weeks
= (next + neutral) / 2. Lean = next week leaned through `blend_model.lean_weight`/`lean` on week w + 1's implied
total; later weeks = (leaned next + neutral) / 2; neutral never leans. Identical rows, paired, SE clustered by target
team-game, seasons at equal weight; the control (base vs base) is exactly 0.

**Lines:** the history has only nflverse's closing line for week w + 1. The store keeps no line as it stood a week
ahead, so the live build's look-ahead line was not what was scored. Lines move toward the extremes by kickoff, so the
live w is a little smaller than the scored one. **Members:** the Phase 4 members (WR and TE L2 without part B's
inputs, worth +0.02% at WR on this week's rows); the lean is a pull toward the champion, so this is a fair proxy.

| Position, view | Rows (leaned) | Control | Lean vs unleaned | Seasons + | 2021 .. 2026 % | 2026 | Extreme-line rows | Top 12 RB/TE, 24 WR | Sound |
|---|---|---|---|---|---|---|---|---|---|
| RB next week | 6010 (2676) | +0.0000 | +0.07% (z +1.8) | 6/6 | +0.08 +0.03 +0.04 +0.06 +0.17 +0.02 | +0.02% (z +0.1) | +0.15% (z +1.8) | +0.24% (z +2.4) | pass |
| RB later weeks (w+2..w+5) | 16654 (7290) | +0.0000 | −0.00% (z −0.3) | 2/6 | −0.02 +0.06 +0.02 −0.01 −0.05 −0.02 | −0.02% (z −0.5) | −0.01% (z −0.4) | −0.02% (z −0.7) | pass |
| WR next week | 10201 (4480) | +0.0000 | +0.07% (z +2.1) | 5/6 | +0.32 −0.01 +0.05 +0.04 +0.01 +0.02 | +0.02% (z +0.2) | +0.16% (z +2.1) | +0.18% (z +2.5) | pass |
| WR later weeks (w+2..w+5) | 28390 (12178) | +0.0000 | +0.03% (z +2.0) | 4/6 | +0.14 +0.00 +0.02 −0.00 +0.02 −0.02 | −0.02% (z −0.6) | +0.06% (z +1.9) | +0.04% (z +1.9) | pass |
| TE next week | 6091 (2659) | +0.0000 | +0.04% (z +1.1) | 4/6 | +0.11 +0.01 −0.00 −0.03 +0.08 +0.04 | +0.04% (z +0.4) | +0.08% (z +1.1) | +0.10% (z +1.3) | pass |
| TE later weeks (w+2..w+5) | 17047 (7221) | +0.0000 | +0.01% (z +0.7) | 3/6 | +0.06 −0.02 +0.03 −0.01 −0.01 +0.00 | +0.00% (z +0.2) | +0.02% (z +0.7) | +0.06% (z +2.1) | pass |

**Decision: next week keeps the lean** (`LEAN_KINDS` stays `("this", "next")`). It passes the sound-and-not-harmful
path at every position (pooled, 2026 and extreme-line-row z all ≥ −1), next week and later weeks alike; it passes
the 2-SE path nowhere (≤ 0.07%, under the 0.5% floor). Later weeks are consistent as they are: `later_weeks` averages
next week's (leaned) number with the neutral one, which is what was scored. RB later weeks are level (−0.00%, z −0.3,
2026 z −0.5): on watch with the four-graded-week full check.

### S2: the ledger tells a leaned number from an unleaned one
- `blend_live.KEEP` adds `median_raw` and `lean`; `merged` writes them into the values entry, `model.build_board`
  into `p["matrix"]` (never published: `public_board` strips it), and `ledger.update` records `lean` and
  `median_raw` on blend entries.
- `grade_ledger.lean_vs_raw` grades the published number against `median_raw` on blend rows that played with
  w > 0 (paired, clustered by team-game), and the scorecard gets a "line lean on its own" table. Entries from before
  this change have neither field: they are left out of that table and grade as before.

### S3: the overlay refuses a newer export without the extra inputs
`train_weekly.check_export` (the overlay's check) now runs `check_export_inputs` after the loader's checks, and
`overlay` catches its `SystemExit`, so data/models' export is kept with a plain reason ("kept (2026, 13) (branch
(2026, 14) refused: SystemExit: WR: the new export lacks the input columns [...] (fitted without the extra inputs:
refit it with the current code))").

### S4: the matrices step's null-share check has its test
`test_matrices_step_refuses_mostly_empty_extra_columns`: a stub matrix whose first extra column is 50% empty passes,
60% is refused ("mostly empty"), a missing column is refused. Replacing the check with `if False:` fails it.

### Tests and checks
- New: `test_a_week_extended_without_the_inputs_is_refused`, `test_extend_tags_each_week_with_its_inputs`
  (`tests/test_blend_extra_train.py`); `test_preflight_refuses_a_week_extended_by_older_code`, verify refusing an
  untagged week, `test_overlay_refuses_a_newer_export_fitted_without_the_extra_inputs`,
  `test_matrices_step_refuses_mostly_empty_extra_columns` (`tests/test_train_workflow.py`); the ledger recording
  `lean`/`median_raw` and `test_lean_graded_apart_and_old_entries_still_grade` (`tests/test_blend_live.py`).
- `scripts/dev/gate.py --no-numpy`: 2,312 tests OK (54 skipped). Numpy suites (`test_blend_lean`,
  `test_blend_extra_train`, `test_fs_champ`, `test_train_workflow`, `test_blend_live`, `test_blend_model`,
  `test_ledger`): 260 OK (1 skipped).
- Parity (`parity_new.py` on `bt`'s retagged files, 2026 W12): identical to the table above.
- Live Week 13, a fast build from the saved state (the round's A+B copy): wherever own_model's number and the line
  were unchanged, every served number equals the reviewed fast build's (this week 356 of 356, next week 201 of 201;
  the other rows moved with team news since). S1 changes no number. `data/trade_values_history.json` reverted.
