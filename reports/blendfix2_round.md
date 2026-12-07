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

FINAL_SUMMARY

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
  derived names. `board.yml` OFFLINE_TESTS gains `tests.test_blend_derived`.
- **Exports, walk-forward files:** FINAL_EXPORTS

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
  as the weekly job does, M1 at seed 1 on its schedule) and served through the live functions: FINAL_METHOD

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

TE c_both and w_both: TE_EXTRA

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
RB_EXTRA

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
  the champion by 2.24% on PR 64 and by FINAL_LOWQB after this round.

## The rebuilt history and the combined result

FINAL_RESULT

## Live Week 13

LIVE

## Tests

TESTS

## Finding for the chief of staff (PR 64)

PR 64's WR/TE matrices add `qb_good`, `om_qvol` and `om_newqb`, which RB's matrix also has, so they enter the
columns all three positions share. RB's pooled member H5 reads those common columns: at the next weekly fit H5
will see three new columns, but RB's walk-forward file was not rebuilt on them. Either rebuild RB's history with
H5 on the new common set, or pin H5's column list to the old common set. This round leaves it as found (RB is
unchanged here).

## Not done

NOTDONE

## CLAUDE.md lines (for the chief of staff)

CLAUDEMD
