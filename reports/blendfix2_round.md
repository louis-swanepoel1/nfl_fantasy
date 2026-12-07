# Blend fix round 2: listings, QB changes, expert rank at WR, wind (Dec 2026)

Base: PR 64's blend (`claude/blend-lines`): the line lean, plus the expected starter's quality inputs in WR/TE L2.
Branch `claude/blend-fix2`. Owner's rule for the round: stay with the new model unless the evidence for a pivot is
substantial, and work the gaps into it; adopt a gap per position when a form passes the sound path (pooled, 2026
and targeted z all ≥ −1); an in-model form first (scaled columns such as flag × level), a lean toward own_model
only where no in-model form passes.

## Decision

| Gap | RB | WR | TE |
|---|---|---|---|
| 1. Listed Questionable/Doubtful | nothing adopted (forms level, z within ±0.5; see "RB") | **adopted**: `qd_x` = listed × `om_xpts_cq` in L2, light penalty (λ/100) | **adopted**: `qd_x` = listed × `om_xpts_q` in L2, light penalty |
| 2. QB change | nothing adopted (served already beats the champion here: +4.4% on the rows) | **adopted**: `qbd_x` = `qb_good_delta` × level and `qsw_x` = `q_swap` × level in L2 (the one penalty) | **adopted as a lean**: the in-model forms fail with the others (QB-change starters z −1.2), so a QB-change row this week takes the line lean's full weight, 0.5, toward the champion |
| 3. Weekly expert rank (WR) | — | **not adopted**: the registered primary (scrape ≤ 3 days old) fails 2026 (z −1.1), and the effect is negative in both 2025 and 2026 | — |
| 4. Wind 15+ mph | nothing adopted (in-model forms fail 2026, z −2.7; the lean fails) | **adopted**: `w15_x` = (wind ≥ 15) × level in L2 | **adopted**: `w15_x` in L2, light penalty |
| 5a. Home (re-check) | gap not significant on starters | gap gone on starters (+0.14, z 0.4); nothing to do | gap not significant (+0.37, z 0.9) |
| 5b. Starter quality in M1 (WR low-QB tercile) | — | **not adopted**: 3-seed mean −0.02% (z −0.8), 2026 −0.14% (z −1.8), the low-QB starters −0.20% (z −1.8) | — |

None passes the 2-SE path. Every adopted form passes the sound path on its gap's rows and starters.

**Combined, rebuilt from scratch and served as the live build serves it, against PR 64's served number:**

| | Pooled | Seasons won/tied | 2026 | Any-gap rows | Any-gap starters | Top 12 | Top 24 | Sound |
|---|---|---|---|---|---|---|---|---|
| **WR** | **+0.04% (z 1.8)** | 6/6 | +0.02% (z 0.7) | +0.14% (z 1.2) | +0.69% (z 1.9) | +0.15% (z 2.1) | +0.13% (z 2.5) | pass |
| **TE** | **+0.05% (z 1.1)** | 6/6 | +0.11% (z 0.9) | +0.25% (z 0.8) | +0.62% (z 1.0) | +0.11% (z 1.3) | +0.09% (z 1.5) | pass |
| RB | unchanged | | | | | | | |

- On the gaps' own starters: WR listed +1.48% (z 1.7), QB change +0.35%, wind +0.39%; TE listed +1.13% (z 2.0),
  QB change +0.54%, wind −0.33% (z −0.3).
- The leftover on WR listed starters falls from −2.72 to −2.05 points (z −4.1 → −3.1). The WR QB-change leftover
  barely moves (−2.86 → −2.81): **the WR QB-change gap is not closed** (see "Leans").
- Against the champion, WR goes from +2.38% to +2.42% and TE from +1.83% to +1.88%.
- **Live Week 13:** no row moves by more than 1 point, at any position, this week or next. The largest moves are
  TE QB-change rows (Juwan Johnson +0.71) and WR listed rows (Carnell Tate −0.48). Full and fast builds are
  identical.

## What changed

- **`scripts/blend_model.py`:**
  - `DERIVED_X` registers the derived inputs per position: name → (event field, level field, threshold or None).
    The value is the event (or `event ≥ threshold` as 0/1) times the level, rounded through float32 as the matrix
    stores it; a missing or non-finite field gives a missing value. `derived_value`, `derived_fields`, `derive`.
  - `INPUT_EXTRA` adds the derived names at WR and TE, so the walk-forward tags, the matrices step, preflight,
    verify and the overlay all require them.
  - `member_numbers` always computes a derived input from the row's two fields (never a stored value).
  - The QB-change lean: `QB_LEAN_POS = ("TE",)`, `QB_LEAN_W` = `LEAN_MAX` (0.5), `QB_LEAN_DELTA` 0.08,
    `QB_LEAN_COLS`, `qb_change(row)` and `lean_weight_for(implied, pos, row)`. `from_members(..., qb_row=)`;
    `score_row(lean=True)` passes the row.
- **`scripts/blend_live.py`:** `_score` derives every kind's rows before the guards; `missing_cols` asks for a
  derived input's two fields; `ROW_KEEP` keeps `qb_good_delta`, `q_swap` and `om_newqb`, so a fast build re-leans
  from the private copy; `finish` passes the row for this week only (`QB_LEAN_KINDS = ("this",)`).
- **`scripts/dev/bakeoff/data.py`:** `add_derived` appends the derived columns when the matrices are built (same
  float32 product, threshold and missing rule); they form their own penalty group.
- **`scripts/train_blend.py`:** `L2_PENALTY` (per-column multipliers of L2's penalty: WR `qd_x` 0.01, TE `qd_x`
  and `w15_x` 0.01) and `l2_penalty`; `fit_l2` records them in the export's params. M1 is unchanged (its columns
  are `m1_columns`, without the derived inputs).
- **`scripts/fsg/champ.py`:** derived names are not stored in the feature store (they are computed).
- **Tests:** `tests/test_blend_derived.py` (registry, forms, penalties, no RB input, threshold, product, float32
  parity, matrix append, scorer, `derive`, `missing_cols`, the QB-change lean); `tests/test_fs_champ.py` skips the
  derived names. `board.yml` OFFLINE_- `tests/test_blend_derived.py` (16 tests, in OFFLINE_TESTS): the registry and its forms, the penalties, no
  derived input at RB, not stored in the champion group, the threshold, the product and missing rule, float32
  parity with the matrix, the matrix append, the scorer computing from the fields (never a stale stored value),
  `derive`, `missing_cols`, and the QB-change lean (registration, the rule, the weight, the recipe and `finish`
  this week only). Breaking a form, a penalty, the threshold, the rounding, the stored-value rule or the lean's
  scope fails one of them.
- `tests/test_fs_champ.py`: the stored-extras test skips the derived names and asserts they are not stored.
- The existing walk-forward and export input checks (`test_train_workflow`, `test_blend_extra_train`) now cover the
  derived names through `INPUT_EXTRA`.
- `python3 scripts/dev/gate.py --no-numpy`: 2,339 tests OK (57 skipped).
- OFFLINE_TESTS + TRAIN_TESTS with numpy: 2,339 tests OK (4 skipped). gains `tests.test_blend_derived`.
- **Exports, walk-forward files:** `data/models/blend_WR/` and `blend_TE/` refitted as of 2026 W13 through
  `train_blend.fit` with full guards (`scripts/dev/blendfix2/export2.py`): only L2.json and export.json change;
  M1.json and champ.json are byte-identical. The walk-forward files were rebuilt from scratch on matrices with the
  derived columns (`rebuild_wf.py`; WR 2021 → 2026 W12 in 19.5 minutes, TE in 10.4, on a shared machine), every week
  tagged with the new input list. The store is a new local commit on `blend-train` (bt worktree), not pushed. The
  old store is refused by the preflight (its input tag lacks the derived names), as is an export without them.
- **Guards:** the derived inputs are in each export's input profile (the input guard). The per-column guard adds an
  extra input only when its influence is over the floor; the derived inputs are rare events, so their mean
  influence is under it, and they are not in that list (the five PR 64 inputs that qualify still are).

## Method

- Rolling origin 2021–26. Each candidate's change to the members comes from block refits (fit at weeks 2, 6, 10
  and 14 on graded rows before the block, the season's frozen grid point), paired with a base refit on the same
  schedule (`scripts/dev/blendfix2/refit2.py`). The change is carried onto PR 64's shipped number through the
  recipe's own member weights (WR (L2+M1)/2; TE ¼ or ⅓ by rank coverage; RB the context stack's weights of the
  week, A4 moving with L2), and both sides are leaned as served (`eval2.py`).
- Identical rows, paired, SE clustered by team-game (`score.compare`); the control scores exactly 0 in every table.
- Every form was registered in `refit2.VARIANTS` / `rank_wr.py` before it was scored; the combined forms after the
  per-gap choices, and `combo_TE2` after `combo_TE` failed (recorded in the registry).
- Sound requires pooled, 2026, the gap's rows AND the gap's starters (each week's top 24 WR / 12 RB and TE, by base
  or candidate) all at z ≥ −1. Selection rule: per gap and position, the sound-passing form with the largest
  pooled gain; an M1 form only if its 3-seed mean passes and beats the L2-only form.
- The adopted forms were then rebuilt from scratch (the matrix with the derived columns, every week's export fitted
  as the weekly job does, M1 at seed 1 on its schedule) and served through the live functions: the WR and TE tables below ("The rebuilt history") reproduce
  the block-refit research (WR +0.04% vs +0.03% from the blocks; TE +0.05% vs +0.05%).

## Remeasure: the gaps on PR 64's served number

Served (leaned) vs the champion on the gap's rows and starters, and the leftover: the coefficient of the gap's flag
when actual points are regressed on the served number and the flag (points; z clustered).

| WR | Rows (starters) | Served vs champion, rows | starters | Leftover, rows | starters |
|---|---|---|---|---|---|
| listed Q/D | 684 (159) | +0.32% | −3.85% (z −1.7) | −0.89 (z −3.6) | −2.55 (z −4.2) |
| QB change | 1286 (108) | +2.00% | −2.40% (z −0.9) | −0.29 (z −1.7) | −2.80 (z −3.9) |
| wind 15+ | 748 (120) | +1.41% | −2.65% (z −1.3) | −0.72 (z −2.9) | −0.97 (z −1.0) |
| home | 6530 (1169) | +1.93% | +0.10% | +0.20 (z 2.0) | +0.14 (z 0.4) |
| away | 6538 (1135) | +2.84% | +1.88% (z 3.2) | −0.20 (z −2.0) | −0.14 (z −0.4) |

WR low-QB-tercile starters (top 24 by the champion, `qb_good` < −0.022, n 481): served vs champion −2.24% (z −2.3).

| TE | Rows (starters) | Served vs champion, rows | starters | Leftover, rows | starters |
|---|---|---|---|---|---|
| listed Q/D | 267 (56) | +2.41% | +0.69% | −0.75 (z −2.3) | −1.94 (z −1.7) |
| QB change | 680 (49) | +0.93% | −0.53% | −0.23 (z −1.5) | −0.74 (z −0.8) |
| wind 15+ | 433 (63) | +1.87% | +2.65% | −0.63 (z −2.9) | −0.35 (z −0.4) |
| home | 3888 (578) | +1.56% | −0.15% | +0.10 (z 1.0) | +0.37 (z 0.9) |

| RB | Rows (starters) | Served vs champion, rows | starters | Leftover, rows | starters |
|---|---|---|---|---|---|
| listed Q/D | 363 (59) | +2.15% | +5.35% | −0.22 (z −0.6) | −1.30 (z −1.0) |
| QB change | 820 (57) | +4.44% (z 4.0) | +3.37% | +0.28 (z 1.3) | +1.04 (z 0.9) |
| wind 15+ | 453 (65) | +3.27% (z 2.9) | −2.19% | −0.42 (z −1.4) | −3.14 (z −3.4) |
| home | 3847 (608) | +2.18% | +1.14% | +0.09 (z 0.6) | +0.58 (z 1.0) |

The listed and QB-change gaps at WR are the big ones: the served number is too high on those starters by 2.5–2.8
points given itself. At RB the served number already beats the champion on listed and QB-change rows.

## Every candidate (against PR 64's served number)

Columns: pooled; seasons won or tied; 2026; the gap's rows; the gap's starters; top 24; sound.

### WR

| Candidate | Pooled | W/T | 2026 | Gap rows | Gap starters | Top 24 | Sound |
|---|---|---|---|---|---|---|---|
| q_l2: `qd_x` in L2 | +0.00% (z 1.2) | 6/6 | +0.01% | +0.04% | +0.17% (z 1.7) | +0.01% | pass |
| **q_l2f: `qd_x` in L2, penalty λ/100** | +0.03% (z 1.3) | 5/6 | +0.03% | +0.29% | +1.09% (z 1.3) | +0.10% | pass, chosen |
| q_l2x: `qd_x` and listed × limited × level | +0.01% (z 1.6) | 6/6 | +0.01% | +0.13% | +0.43% (z 2.1) | +0.03% | pass |
| q_both: `qd_x` in L2 and M1 | not run (killed for time) | | | | | | |
| **c_l2: `qbd_x`, `qsw_x` in L2** | +0.00% (z 0.2) | 5/6 | +0.00% | −0.02% (z −0.8) | +0.03% | +0.00% | pass, chosen |
| c_l2f: the same, penalty λ/100 | −0.02% (z −1.2) | 5/6 | +0.00% | −0.19% (z −1.7) | −0.19% | −0.02% | fail |
| c_both: in L2 and M1 | not run (killed for time) | | | | | | |
| **w_l2: `w15_x` in L2** | +0.00% (z 1.0) | 6/6 | +0.01% | +0.07% | +0.19% | +0.01% | pass, chosen |
| w_l2f: penalty λ/100 | −0.00% (z −0.1) | 6/6 | +0.03% | +0.21% | +0.61% | +0.02% | pass (smaller pooled) |
| w_both: in L2 and M1, 3-seed mean | +0.01% (z 0.6) | 6/6 | −0.05% | +0.17% | +0.35% | +0.03% | mean passes; seeds 1, 2, 3 each pooled-negative and each fail: not adopted |
| qbm1: M1 reads every column (5b), 3-seed mean | −0.02% (z −0.8) | 5/6 | −0.14% (z −1.8) | — | low-QB starters −0.20% (z −1.8) | +0.01% | fail |
| **combo_WR: q_l2f + c_l2 + w_l2 at once** | **+0.03% (z 1.3)** | **6/6** | +0.03% | any gap +0.08%; listed +0.29%; QB −0.08% (z −1.0); wind +0.22% (z 2.1) | any gap +0.54%; listed +1.10%; QB +0.13%; wind +0.37% | +0.11% (z 2.0) | **pass, adopted** |

qbm1 per seed: pooled −0.09% (z −2.1), −0.06%, −0.05%; low-QB starters −0.63%, +0.07%, −0.11%.

### TE

| Candidate | Pooled | W/T | 2026 | Gap rows | Gap starters | Top 24 | Sound |
|---|---|---|---|---|---|---|---|
| q_l2 | −0.00% | 5/6 | −0.00% | +0.03% | +0.08% | +0.00% | pass |
| **q_l2f** | +0.01% (z 0.6) | 5/6 | +0.00% | +0.32% | +0.80% (z 1.7) | +0.03% | pass, chosen |
| q_l2x | −0.00% | 5/6 | −0.00% | +0.03% | +0.10% | +0.00% | pass |
| q_both, 3-seed mean | −0.02% (z −2.0) | 5/6 | +0.01% | +0.03% | +0.06% | −0.01% | fail |
| **c_l2** | +0.00% (z 0.2) | 6/6 | +0.01% | −0.01% | −0.02% | +0.00% | pass, chosen alone |
| c_l2f | −0.00% | 5/6 | +0.03% | −0.07% | −0.21% | +0.00% | pass |
| w_l2 | +0.01% (z 2.1) | 6/6 | −0.01% | +0.09% | +0.09% | +0.01% | pass |
| **w_l2f** | +0.03% (z 2.1) | 6/6 | +0.01% | +0.53% | +0.34% | +0.04% | pass, chosen |
| combo_TE: q_l2f + c_l2 + w_l2f | +0.04% (z 2.3) | 6/6 | +0.02% | QB rows +0.02% | QB starters −0.23% (z −1.2) | +0.06% | **fail** (QB-change starters) |
| combo_TE2: q_l2f + w_l2f (registered after combo_TE failed) | +0.04% (z 2.2) | 6/6 | +0.02% | QB rows +0.02% | QB starters −0.24% (z −1.2) | +0.06% | fail (QB-change starters) |
| **combo_TE2 + QB-change lean (0.5)** | **+0.05% (z 1.0)** | **6/6** | **+0.09%** | QB rows +0.07%; any gap +0.26% | QB starters +0.50%; any gap +0.65% | +0.09% | **pass, adopted** |

TE c_both and w_both: both fail as 3-seed means: c_both −0.03% (z −2.0); w_both −0.02% (z −1.3). Seed by seed, each
has one passing seed and two failing (c_both seed 2 −0.07%, z −2.8; w_both seed 2 −0.06%, z −2.6).

### RB

| Candidate | Pooled | W/T | 2026 | Gap rows | Gap starters | Sound |
|---|---|---|---|---|---|---|
| q_l2 | −0.00% | 6/6 | −0.00% (z −0.6) | +0.00% | −0.00% | pass (level) |
| q_l2f | −0.00% | 5/6 | −0.00% (z −1.1) | +0.01% | −0.01% | fail |
| q_l2x | +0.00% | 6/6 | −0.00% | +0.00% | −0.00% | pass (level) |
| c_l2 | −0.00% | 5/6 | −0.00% (z −1.2) | −0.00% (z −1.3) | −0.01% | fail |
| c_l2f | −0.00% | 5/6 | −0.02% (z −1.3) | −0.03% | −0.08% | fail |
| w_l2 | +0.00% | 5/6 | −0.00% (z −2.7) | −0.00% | +0.00% | fail |
| w_l2f | +0.00% | 5/6 | −0.00% (z −2.5) | −0.01% | +0.01% | fail |
| wind lean 0.5 (fallback) | −0.02% (z −0.7) | 3/6 | +0.00% | −0.93% (z −1.7) | +0.50% | fail |
| q_both, 3-seed mean | −0.01% (z −1.0) | 4/6 | −0.04% (z −1.4) | −0.06% (z −2.0) | −0.04% | fail |
| w_both, 3-seed mean | −0.01% (z −0.9) | 4/6 | −0.04% (z −1.4) | +0.01% | +0.01% | fail |

The RB listed forms that pass are level (every number within ±0.01%), and RB's members are pooled with WR and TE
in H5 on the columns all three matrices share, so a derived input at RB would join that pool too. Nothing was
adopted at RB.

### Leans on PR 64's served number (references, used only where no in-model form passed)

| Lean (w 0.5 toward the champion on the gap's rows) | Pooled | 2026 | Gap rows | Gap starters | Sound |
|---|---|---|---|---|---|
| WR listed | +0.04% (z 1.1) | +0.11% | +0.69% | +2.56% (z 2.3) | pass, not used (in-model form passes) |
| WR QB change | −0.00% | +0.08% | −0.11% | +2.07% (z 1.6) | pass, not used |
| TE QB change | +0.00% | +0.09% | −0.00% | +1.24% | pass, used on top of combo_TE2 |
| TE listed | −0.03% (z −0.9) | −0.09% (z −1.2) | −0.81% | +0.38% | fail |

Worth noting: the WR leans do more for the gap's starters (+2.6%, +2.1%) than the in-model forms (+1.1%, +0.1%),
at the same pooled level. The brief puts in-model forms first, so the leans are not used; if the WR listed and QB
gaps persist on graded weeks, the lean is the measured next step.

## 3. Weekly expert rank at WR: a quarter-weight member

R3m (the RB/TE rank member) at ¼, with L2 and M1 at ⅜ each, against PR 64's served number. Forms registered
before scoring; the PRIMARY is r_age3 (the rank member only on rows whose weekly scrape is at most 3 days old,
otherwise the rank-free blend).

| Form | Pooled | 2021 .. 2026 | 2025 | 2026 | Sound |
|---|---|---|---|---|---|
| r_all: every row with a scrape | +0.26% (z 2.9) | +0.42 +0.66 +0.58 +0.28 −0.17 −0.20 | −0.17% | −0.20% (z −0.6) | pass |
| **r_age3 (PRIMARY)** | +0.31% (z 3.8) | +0.61 +0.61 +0.62 +0.35 −0.02 −0.31 | −0.02% | −0.31% (z −1.1) | **fail** |
| r_age2: at most 2 days old | +0.27% (z 3.4) | +0.57 +0.53 +0.54 +0.24 −0.03 −0.23 | −0.03% | −0.23% (z −0.8) | pass |
| r_age3t: r_age3 with R3m also fitted only on fresh rows | +0.31% (z 3.8) | +0.61 +0.62 +0.63 +0.37 −0.02 −0.33 | −0.02% | −0.33% (z −1.1) | fail |

**It does not pass as registered.** The primary fails the 2026 bar (z −1.1). More telling than the bar: every form
gains 0.2–0.6% a season in 2021–24 and loses in both 2025 and 2026. The 2-SE path fails too (2026 is worse). r_all
and r_age2 pass the sound path, but choosing them after seeing the primary fail would be a post-hoc pick, and they
share the same fade. On stale rows (scrape more than 3 days old) r_all loses (−0.28%, z −1.0). The served number
still under-uses the rank (leftover on log-rank: all rows −1.37, z −7.5; starters −1.76, z −5.3), so the
information is real; the quarter-weight member is not the way to add it in this design. Not adopted.

## 5. Re-checks

- **Home:** at WR the starters' gap is gone on PR 64 (leftover +0.14, z 0.4; served vs champion +0.10%). All rows
  still show +0.20 (z 2.0), outside the starters. TE +0.37 (z 0.9), RB +0.58 (z 1.0) on starters. Nothing to do.
- **Starter quality in M1 for the WR low-QB tercile (3 seeds):** fails (above). The low-QB-tercile starters trail
  the champion by 2.24% on PR 64 and by 2.13% (adopted vs PR 64 on them: +0.11%, z 0.8) after this round.

## The rebuilt history and the combined result

Everything adopted, rebuilt from scratch and served through `blend_model.lean_weight_for` (the line lean, plus TE's
QB-change lean on this week's rows), against PR 64's served number (`scripts/dev/blendfix2/final_eval.py`; tables
in `.cache/blend/fix2/tables/WR_final.md`, `TE_final.md`).

| WR (13,068 rows) | Pooled | 2021 .. 2026 | 2026 | Gap rows | Gap starters | Top 12 | Top 24 |
|---|---|---|---|---|---|---|---|
| control | +0.00% | 0 0 0 0 0 0 | 0 | 0 | 0 | 0 | 0 |
| any gap | +0.04% (z 1.8) | +0.09 +0.12 +0.02 −0.01 +0.00 +0.02 | +0.02% | +0.14% (z 1.2) | +0.69% (z 1.9) | +0.15% (z 2.1) | +0.13% (z 2.5) |
| listed | | | | +0.41% (z 1.3) | +1.48% (z 1.7) | | |
| QB change | | | | +0.00% | +0.35% (z 0.7) | | |
| wind | | | | +0.22% (z 1.9) | +0.39% (z 1.4) | | |
| members alone (unleaned) | +0.04% (z 1.8) | | +0.03% | +0.13% | +0.76% (z 2.0) | +0.18% | +0.15% |

| TE (7,801 rows) | Pooled | 2021 .. 2026 | 2026 | Gap rows | Gap starters | Top 12 | Top 24 |
|---|---|---|---|---|---|---|---|
| control | +0.00% | 0 0 0 0 0 0 | 0 | 0 | 0 | 0 | 0 |
| any gap | +0.05% (z 1.1) | −0.07 +0.20 −0.01 −0.08 +0.13 +0.11 | +0.11% | +0.25% (z 0.8) | +0.62% (z 1.0) | +0.11% (z 1.3) | +0.09% (z 1.5) |
| listed | | | | +0.51% (z 1.7) | +1.13% (z 2.0) | | |
| QB change | | | | +0.08% | +0.54% (z 0.3) | | |
| wind | | | | +0.22% (z 0.6) | −0.33% (z −0.3) | | |
| members alone (unleaned) | +0.04% (z 2.2) | | +0.04% | +0.20% | +0.29% | +0.06% | +0.06% |

Leftover on starters (points, given the number), PR 64 → this round:

| | WR | TE |
|---|---|---|
| listed | −2.72 (z −4.1) → −2.05 (z −3.1) | −1.69 (z −1.3) → −1.49 (z −1.2) |
| QB change | −2.86 (z −3.9) → −2.81 (z −3.9) | −0.51 → −0.27 |
| wind | −0.92 → −0.79 | −0.10 → +0.06 |
| home | +0.14 → +0.13 | +0.35 → +0.34 |

Low-QB-tercile starters: WR −2.24% → −2.13% against the champion (z −2.1); TE +0.41% → +0.50%.

**Parity** (`scripts/dev/blendfix/parity_new.py`, now reading the L2 penalty vector): the standard-library scorer
against numpy's L2 and LightGBM's M1 at 2025 W7, 2026 W10 and 2026 W12, for both positions. Largest differences:
L2 6e-14, M1 0, recipe (E4, E6, R3) against the walk-forward file 3e-13. The scorer computes the derived inputs
from the row's fields, so this also checks the float32 product on real rows.

## Live Week 13

One build (`live_pair.py --alt-models`), scored from the same rows with PR 64's exports (served as before: the
line lean only) and the new ones (served with TE's QB-change lean).

| Kind | RB | WR | TE |
|---|---|---|---|
| this week: rows, moved > 1, moved > 0.5, largest | 105, 0, 0, 0.00 | 182, 0, 0, 0.48 | 104, 0, 3, 0.71 |
| next week | 98, 0, 0, 0.00 | 168, 0, 0, 0.12 | 96, 0, 0, 0.07 |

**No row moves more than 1 point.** The largest movers and why:

| Player | Before → after | Why |
|---|---|---|
| Juwan Johnson (TE, NO) | 4.18 → 4.89 | QB change for NO: the QB lean (w 0.5) toward own_model's 5.59 |
| Kyle Pitts Sr. (TE, ATL) | 8.13 → 8.68 | QB change: lean toward 9.23 |
| Zach Ertz (TE, PHI) | 2.51 → 3.06 | QB change: lean toward 3.61 |
| Josh Oliver (TE, MIN) | 1.18 → 1.67 | QB change: lean toward 2.21 |
| Hunter Henry (TE, NE) | 6.77 → 6.36 | QB change (quality index −0.12): lean toward 5.86 |
| Carnell Tate (WR, TEN) | 12.09 → 11.61 | listed: `qd_x`, L2 12.82 → 11.86 |
| Tank Dell (WR, HOU) | 7.63 → 7.16 | listed and wind 15.7 mph: L2 6.83 → 5.89 |
| Christian Watson (WR, GB) | 12.93 → 12.50 | listed: L2 11.93 → 11.05 |
| Malik Nabers (WR, NYG) | 13.55 → 13.13 | listed: L2 13.63 → 12.79 |

Live rows with a non-zero derived input: WR listed 18, QB-quality change 129 (mostly tiny deltas), QB swapped 6,
wind 13; TE listed 3, wind 7. WR L2 moves by −0.02 on average (SD 0.20), TE by +0.00 (SD 0.23); M1 is unchanged.

- **Full vs fast** (`scripts/dev/rankdrift_check.py` on the saved state): RB 108, WR 182, TE 104 rows, 0 differ
  (largest 0.0), every row served (RB E3/R3, WR E4, TE R3), no kicked-off player moved, no warnings.
- **Blend step:** 78.9 s and 4.46 GB peak with the scoring doubled for the two-export check (PR 64's round: 85.1 s,
  4.45 GB). The refit takes 101.5 s at WR (63.2 s of it guards) and 32.8 s at TE.
- `data/trade_values_history.json` was reverted after each build.

**Found while checking (not this round's change):** the first live build tonight (00:30 UTC Monday, after Sunday's
games and before their stats are published) fell back to own_model at **every** blend position, RB included with
its export untouched. Next week's column guard tripped on the last-game snap columns (`p_snap_offense_pct_l1`,
`p_snap_offense_snaps_l1`: null share 0.32–0.34 against 0.00–0.002), because players who have just played have no
published last game yet. The live check above was run with that null-share test off for next week's rows
(`live_pair.py --next-null-off`); every other guard ran and none tripped. The production builds between Sunday's
games and the stats' publication are probably falling back the same way; the fix belongs to the guard (treat the
last-game columns as status-dependent for next week's rows while this week's games are unpublished), not to this
round.

## Tests

- `tests/test_blend_derived.py` (16 tests, in OFFLINE_TESTS): the registry and its forms, the penalties, no
  derived input at RB, not stored in the champion group, the threshold, the product and missing rule, float32
  parity with the matrix, the matrix append, the scorer computing from the fields (never a stale stored value),
  `derive`, `missing_cols`, and the QB-change lean (registration, the rule, the weight, the recipe and `finish`
  this week only). Breaking a form, a penalty, the threshold, the rounding, the stored-value rule or the lean's
  scope fails one of them.
- `tests/test_fs_champ.py`: the stored-extras test skips the derived names and asserts they are not stored.
- The existing walk-forward and export input checks (`test_train_workflow`, `test_blend_extra_train`) now cover the
  derived names through `INPUT_EXTRA`.
- `python3 scripts/dev/gate.py --no-numpy`: 2,339 tests OK (57 skipped).
- OFFLINE_TESTS + TRAIN_TESTS with numpy: 2,339 tests OK (4 skipped).

## Finding for the chief of staff (PR 64)

PR 64's WR/TE matrices add `qb_good`, `om_qvol` and `om_newqb`, which RB's matrix also has, so they enter the
columns all three positions share. RB's pooled member H5 reads those common columns: at the next weekly fit H5
will see three new columns, but RB's walk-forward file was not rebuilt on them. Either rebuild RB's history with
H5 on the new common set, or pin H5's column list to the old common set. This round leaves it as found (RB is
unchanged here).

## Not done

- WR q_both and c_both (the listing and QB-change columns in M1 too) were not run: stopped for time after every
  other M1 form failed on single seeds. TE and RB q/c/w both-member forms were run and all fail.
- The WR QB-change gap is not closed: the in-model form passes but moves the starters' leftover only from −2.86 to
  −2.81. The reference lean on WR QB-change rows did more for those starters (+2.07%, z 1.6, sound) but the brief
  puts in-model forms first. Recommended next test once a few graded weeks are in: the WR QB lean on top of this
  round's members.
- The weekly expert rank at WR is not adopted (above).
- RB's walk-forward file was not rebuilt for PR 64's new common columns (the H5 finding above).
- No midweek replay of earlier 2026 weeks with the new exports.
- The bt store commit is local only (as briefed).

## CLAUDE.md lines (for the chief of staff)

Under "Everything uses our own model" / the blend section:

- **Blend gaps worked in (Dec 2026, `reports/blendfix2_round.md`).** WR and TE L2 read derived inputs, an event
  times the player's level (`blend_model.DERIVED_X`, computed by the matrix and the scorer alike): listed
  Questionable/Doubtful (WR, TE; light penalty), the expected QB's quality change and a swapped QB (WR), wind 15+
  mph (WR, TE). A TE row whose team's QB changed this week takes the line lean's full weight, 0.5, toward
  own_model (`QB_LEAN_POS`). Sound path: WR +0.04% (z 1.8), TE +0.05% (z 1.1), every season level or better;
  listed starters WR +1.5%, TE +1.1%. RB unchanged (its forms were level or failed 2026).
  - Dropped: the weekly expert rank as a quarter-weight WR member (the registered fresh-scrape form fails 2026,
    z −1.1; every form loses in 2025 and 2026), every derived input in M1 (3 seeds), the starter-quality inputs in
    WR M1 (−0.02%, low-QB starters −0.20%), the RB wind lean and the TE listed lean.
  - Still open: WR QB-change starters (leftover −2.8 points); a WR QB lean is the next test.

## Review fixes (after `reports/blendfix2_review.md`)

Code only: no refit, no new store, and the `bt` store is not retagged (the H5 pin lives in the code). Exports and
walk-forward files are unchanged.

**1. H5 pin (review S4; its own commit, 05392ff, cherry-picks cleanly onto main).**

- `train_blend.h5_columns`: H5's shared columns are RB's, in RB's order, that WR and TE also have, minus every name
  in `INPUT_EXTRA["WR"]` or `INPUT_EXTRA["TE"]` (the derived names included). With PR 64's or this branch's WR/TE
  matrices that removes exactly `qb_good`, `om_qvol` and `om_newqb`, and the list is the old 1,634 columns in the old
  order (sha `08d52cfe79d6bca5` on the old matrices, and on PR 64's and this branch's after the exclusion).
- `H5_COLS_SHA` pins that list; `fit_h5` calls `check_h5_columns` before it fits, so any other change to the shared
  set (a new store column in all three matrices) raises `WalkForwardGap` ("rebuild RB's walk-forward file on the
  new set, then update the pin"), never a silent refit. RB's walk-forward tag carries no inputs, so the pin is the
  check that names it.
- **Proof.** `fit_h5(RB, 2026, 13)` on this branch's matrices (RB `.cache/blend/mat`, WR/TE `fix2/mat2_*`) and on
  PR 64's (`fix2/mat_*`): 1,628 columns after the zero-variance drop, the same names and order as the shipped
  `data/models/blend_RB/H5.json`, every number identical (largest difference 0.0, `b` 0.0). `extend RB 2026 12
  --force` on scratch copies of the `bt` store (868ff03) with both matrix sets: every stored series of the week
  (A4, E3, E6, H5, L2, L3, M1, R3, R3m, champ; 87 rows each) reproduced exactly (largest difference 0.0), every
  other week untouched.
- Tests (`tests/test_blend_extra_train.py`, `H5Pin`, numpy job): WR/TE extra inputs never enter the list (also a
  new one added to `INPUT_EXTRA`), RB's order is kept, the pin refuses an added or reordered column, and `fit_h5`
  refuses a changed shared set before fitting. Removing the exclusion or the check fails a test.
- PR 64's `claude/nextweek-guard` changes no column names (its round report: values identical on history), so the
  pin holds for Tuesday's run with it merged.

**2. S1: an unread report no longer trips the input guard.** `blend_live._null_base`: a derived input whose event
field is on the guard's live-different list (`a_rep_qd`, `wind`: `qd_x` and `w15_x` today) has its null share read
only on the rows whose event field is known, in the input guard and the column guard alike. On the Week 13 rows:
as built, pass; `a_rep_qd` nulled for every row (no report read), pass (was a trip on `qd_x` 1.0 vs 0.0); report
read but `qd_x` never derived, still a trip (1.0 vs 0.0) at WR and TE. `qbd_x`/`qsw_x` (events not live-different)
are read on every row, as before. Tests: `GuardsUnreadReport` (unread passes, read passes, broken trips in both
guards, other events still read on every row); reverting the rule fails one.

**3. S2: the neutral game carries no event of this week's.** `fs_live.neutral` sets `blend_model.NEUTRAL_GAME` on
the row, and `derived_value` is None there, so `qd_x`, `qbd_x`, `qsw_x` and `w15_x` take the training fill (the
mean, an average game) in every later week. The flat columns are untouched (decision 8). `live_replay.slim` keeps
the flag for the dev replays.

Week 13 saved state, neutral-game numbers (`scripts/dev/blendfix2/neutral_check.py`, full build, scratch cache):

| | WR | TE | RB |
|---|---|---|---|
| PR 64 (main) → reviewed branch | 9 rows over 0.25; −0.48 to +0.15 (Tank Dell −0.48, Carnell Tate −0.48, Christian Watson −0.44) | 2 over 0.25; −0.41 to +0.12 (Dalton Schultz −0.41, Pat Freiermuth −0.38) | 0 |
| reviewed → fixed | 11 over 0.25; −0.04 to +0.59 (Malik Nabers +0.59, Tank Dell +0.58, Carnell Tate +0.55) | 2 over 0.25; −0.03 to +0.45 (Freiermuth +0.45, Schultz +0.43) | 0 |
| **PR 64 (main) → fixed** | **0 over 0.25; −0.08 to +0.18** | **0 over 0.25; −0.06 to +0.10** | 0 |

This week's numbers: reviewed → fixed, 0 of 394 rows move (largest 0.00); PR 64 → fixed is the table under "Live
Week 13" above (Juwan Johnson +0.71, Carnell Tate −0.48). Full vs fast after the fix: 0 rows differ, this week and
the neutral game (and `rankdrift_check.py`: 0 differ, no kicked-off player moved, no warnings).

Training's later-weeks history agrees with what is now served: the later-weeks evidence (`review.py later`,
`wirein.later`, the job-1 test behind decision 8) builds its neutral rows through the same `fs_live.neutral`, so
they carry the flag too, and its next-week replays (`live_replay.build_next`) already had `a_rep_qd` null (no
statuses) there. The `later` recipe itself is fitted on each row's own game, where the derived inputs are that
game's; no history row ever paired a derived input with another game.

**The same carry-over in the flat columns (already merged, not fixed).** The neutral row keeps this week's 58
status-dependent store columns that the RB/WR/TE members read (own listing, practice, body part, teammates out or
returning, line injuries) and the flat `wind`/`cold`. Measured on the same state, as a check only:

| Neutral rows, fixed code → variant | RB | WR | TE |
|---|---|---|---|
| status-dependent columns nulled (as next week's rows) | 41 over 0.25; −0.67 to +0.64 | 140 over 0.25; mean +0.41, up to +1.49 | 1 over 0.25; ±0.28 |
| wind 8 mph, cold 0 | none over 0.25; −0.15 to +0.14 | none; −0.20 to +0.16 | ±0.03 |

That is decision 8 ("weather and rest kept"), and the job-1 later-weeks test that adopted it built its neutral rows
from week w's own rows, statuses included, so it is the validated design, not a train/serve gap. It is not the
same small fix either: nulling the columns moves most WR rows (mean +0.41: the fill is not "not listed") and would
also drop lasting absences (a teammate on IR). Left for the chief of staff: a measured test of "this week's
one-week listings out of the neutral game, lasting absences kept" on the later-weeks history.

**4. S3: `_score`'s derive step is tested.** `ScoreDerives`: a WR export whose L2 reads `qd_x` and whose input
profile holds it; `_score` passes the guard, keeps WR, warns nothing, and the rows carry the computed values; the
neutral kind scores the fill. Removing `BM.derive(...)` from `_score` fails it (and the S2 marker removals fail
`NeutralGame`).

**5. Dev hazard (N11).** `scripts/dev/blendfix2/common2.py` reads the base walk-forward files from blend-train
77de5da (`git show 77de5da:wf/<pos>.json.gz`, extracted once to `.cache/blend/fix2/wf_base_77de5da/`; blob ids
match), never from the `bt` worktree; `FIX2_WF` still overrides. A test asserts the pin.

**Checks run with this code.** `scripts/dev/gate.py --no-numpy`: 2,354 tests OK (61 skipped); with numpy (OFFLINE +
TRAIN): 2,354 OK (4 skipped). Parity (`parity_new.py` at 2026:12): WR L2 vs numpy 5.7e-14, M1 vs LightGBM 0, E4 vs
file 2.8e-13; TE L2 3.0e-14, M1 0, E6 1.9e-13, R3 1.4e-13 (as before). Preflight on a copy of the `bt` store
(868ff03): up to date; `--week 13` todo with weeks 13 to add; `--week 12 --force` todo. Verify on it: exports as of
2026 W13, every export and walk-forward week carries the inputs, the live loader loads RB, WR and TE; the store's
models equal the branch's `data/models`.
