# Stage 6: the Blend's cut points (22 Dec 2026)

Owner's rule (22 Dec 2026): "Every metric and dimension we use needs to show how it was derived." Stage 6 of
`reports/constants_inventory.md`: where the high-line lift starts, the bands of WR's level shift, how big a QB-quality
change counts as a QB change, and the return lean's 40 yards. Tool `scripts/dev/stage6/cuts.py`; registry
`reports/registry/stage6_blend_cuts.jsonl` (registered at commit 98d695e, before any score).

## Result

| Constant | Today | Derived | Nested choice against today | 2026 (the 2021–25 choice) | Changes a live number? |
|---|---|---|---|---|---|
| `HI_LINE_IMPLIED` (RB, TE) | 25 | **25 confirmed** (level from 22 to 28) | RB + TE −0.04% (z −1.1), 3 of 6 seasons won or tied | +0.07% (z 0.7) at 27 | No |
| `LEVEL_SHIFT_EDGES` (WR) | 0, 4, 7, 10, 13 | **confirmed** (3, 4, 6 and 8 equal-count bands all within 1 SE) | −0.01% (z −0.7); top 24 −0.02% (z −0.7) | +0.00% (z 0.1) at 3 bands | No |
| `QB_LEAN_DELTA` (WR, TE) | 0.08 | **0.08 confirmed** (0.04–0.08 level; 0.10+ worse) | WR + TE −0.02% (z −1.4) | −0.04% (z −1.0) at 0.06 | No |
| `RET_LEAN_FULL` | 40 yards | **retired, not tuned** | not run | | No: no export serves the return lean |
| `QB_LEAN_W` | `LEAN_MAX` (0.5) | **its own number, 0.5** (Stage 3's curve) | refactor, value unchanged | | No (identical output, tested) |

No new value is supported, so no switch was added and nothing needs a `blend-train` push.

**One finding outside the cut points, for the owner (below, "The level shift itself"):** on today's walk-forward
files WR's level shift scores worse than the plain constant it replaced, pooled −0.065% (z −2.5).

## What each search found

### `HI_LINE_IMPLIED`: 25 stands
- Each threshold from 22 to 28 with g re-learned walk-forward by `train_blend.hi_line_g` itself (100+ rows a side,
  clipped to ±0.3). Against 25, every threshold is inside 1.3 SE on RB + TE (best 27: +0.045%, z 0.9; worst 23:
  −0.055%, z −1.2). No shape: 26 is worse and 27 better than 25, which is noise.
- The threshold the earlier seasons chose (22, 28, 27, 27, 27) lost to 25: −0.042% (z −1.1), the rows it moved
  −0.17% (z −1.0), TE −0.10% (z −1.5). No path. Pick-right level (RB top-24 pairs 59.73% → 59.72%).
- What the lift does at 25 holds: starters of a 25+ team (top 24 RB, top 12 TE) scored above the number 53.9% (RB)
  and 55.2% (TE) without it, 50.2% and 48.6% with it. On error the lift is level against no lift (+0.03%, z 0.4
  for no lift), as when it was adopted.
- `HI_LINE_CLIP` 0.3 has never bound: the largest |g| any week learned at any threshold is 0.25 (RB) and 0.23 (TE).
  `HI_LINE_MIN_ROWS` 100 was not searched (fewest rows a side when a g was learned: 108 and 101).
- Had a new threshold won: g is written by the training job at the code's threshold and the export records it
  (`hi_line.implied`), but `blend_model.hi_line_lift` does not check that the export's threshold is the code's. A
  change would need a training run and a `blend-train` push after the merge. Follow-up noted in the backlog.

### `LEVEL_SHIFT_EDGES`: today's five bands stand
- Today's fixed bands against 3, 4, 6 and 8 equal-count bands (edges are quantiles of the earlier rows' unshifted
  numbers, re-read each week; the table re-learned each way, 200+ rows a band, the slope guard on).
- All WRs: 3 bands +0.02% (z 0.7), 4 bands +0.02% (z 0.6), 6 bands −0.01% (z −0.4), 8 bands −0.01% (z −0.3). Top
  24: every scheme within 1 SE of today's, none better in 2026 (−0.02% to −0.08%).
- The scheme the earlier seasons chose (8, 8, 3, 3, 3) scored −0.011% (z −0.7), top 24 −0.02% (z −0.7).
  `protocol.verdict` reads that as "sound" by the letter (nothing below z −1), but it gains nothing, so today's
  bands are kept: confirmed by the search. Pick-right level (top-36 pairs 59.04% → 59.00%, z −1.7).
- Finer bands are refused more often by the guards (8 bands: 26 of 190 week-series tables; today's: 10).
  `LEVEL_SHIFT_BAND_MIN` 200 was not searched (fewest rows in a qualifying band at today's edges: 205).

### The level shift itself (a registered diagnostic; the owner's decision)
- The curve's reference row "no table" is the constant shift the level shift replaced on 16 Dec. On today's
  walk-forward files it **beats** today's table on all WRs: +0.065% (z +2.5), better in 2021–25 (+0.19, +0.09,
  +0.03, +0.06, +0.03) and level in 2026 (−0.02%, z −0.4). On each week's top 24 the two are level pooled
  (+0.03%, z 0.5) and the table is ahead in 2026 (+0.13%, z 1.4).
- When it was adopted (`reports/research_mcconkey_gap.md`, the files of 16 Dec) the table read +0.05% (z 1.2),
  2026 +0.16%, top 24 +0.20%. WR's walk-forward file has been rebuilt twice since (share fix and veteran input,
  17 Dec; rain, 19 Dec). I did not reconcile the two runs row by row.
- The owner's rule for layers he ordered is "on unless pooled or targeted z < −2". Pooled is now z −2.5 against
  the layer. This was a diagnostic of this stage, not the layer's registered full check, so nothing was changed.
  `blend_model.LEVEL_SHIFT_POS = ()` turns it off at once (an export's table is then ignored; no push needed).

### `QB_LEAN_DELTA`: 0.08 stands
- The cut decides who takes the QB-change lean (WR, TE) and who fires triggered recency's QB trigger (RB, WR, TE).
  QB-change rows at WR fall from 2,608 at 0.04 to 1,309 at 0.08 and 483 at 0.16; 391 are a swapped or new QB
  whatever the cut.
- 0.04 and 0.06 are level with 0.08 (WR + TE −0.005% and +0.000%). 0.10 and above are worse: 0.10 −0.027%
  (z −2.5), QB-change rows −0.16% (z −2.4), 2026 −0.06% (z −2.6); 0.16 costs TE −0.06% (z −2.5). So the cut
  should not be higher, and nothing is gained below.
- The value the earlier seasons chose (0.04, 0.08, 0.08, 0.06, 0.06) lost: −0.017% (z −1.4), 2026 −0.04%
  (z −1.0). No path. RB (triggered recency only) is level at every value (|z| ≤ 1.1). Pick-right level.

### `RET_LEAN_FULL`: retired, not tuned
- The return lean is served only by an export whose rank member lacks the return history
  (`Blend.rank_reads_returns`). WR's rank member on `main` and on `blend-train` (both 2026 Week 15) reads `om_ret`,
  so no served row takes the lean. There is nothing live to tune. `tests.test_blend_cuts`
  fails if the committed WR export loses `om_ret`.

### `QB_LEAN_W`: its own number
- `blend_model.QB_LEAN_W = 0.5`, no longer `LEAN_MAX`. Stage 3's curve (0, 0.25, 0.5, 0.75, 1) picked 0.5: best at
  WR, level at TE. Output identical: the scorer's tables are byte-identical before and after; `tests.test_blend_cuts`
  checks every (line, row, position) weight, that the module loaded with another `LEAN_MAX` keeps 0.5, and fails
  if the number is tied to `LEAN_MAX` again. `RET_LEAN_W` still reads `LEAN_MAX` (retired with its lean).

## Method
- Rolling origin 2021–26, identical graded rows (RB 7,876, WR 13,331, TE 7,984; 2026 to Week 14), paired SEs
  clustered by team-game, seasons at equal weight. Today's value against itself scores exactly 0 for each constant.
- This week's served number as `Blend.from_members` orders it: the recipe's number + its walk-forward shift → the
  lean (line, QB change) → triggered recency → the high-line lift. At today's values the vector path equals
  `blend_model`'s own functions and Stage 3's frame on every row (max difference 0.0). No member was refitted;
  the frames read `.cache/blend/mat` and `wf` only.
- Nested: each test season 2022–26 is scored at the value its earlier seasons chose (a tie goes to today's);
  the 2021–25 choice is the 2026 confirmation. One registered primary per constant; every value run is in the tables.

## What was not done
- Next week's number (the high-line lift is served there too): its point-in-time rows are not on disk.
- Other fixed band placements for the level shift (only equal-count schemes); `LEVEL_SHIFT_BAND_MIN`,
  `HI_LINE_MIN_ROWS` and `HI_LINE_CLIP` were observed, not searched.
- The high-line g was held at today's while the QB cut moved (the cut enters g's rebuild at TE, second order).
- The level-shift finding was not reconciled with the 16 Dec run, and no live replay was run (no number changes).

## Tables
`+` = better than today's value.

- RB: 7876 rows; vector path against blend_model's own, max difference 0.0e+00; against Stage 3's frame 0.0e+00; served MAE 4.4574
- WR: 13331 rows; vector path against blend_model's own, max difference 0.0e+00; against Stage 3's frame 0.0e+00; served MAE 4.4455
- TE: 7984 rows; vector path against blend_model's own, max difference 0.0e+00; against Stage 3's frame 0.0e+00; served MAE 2.9393

## HI_LINE_IMPLIED

- control (25 against itself): exactly 0

### Curve: each threshold in every season, against today's 25

| Threshold | RB | TE | RB + TE | 2026 RB + TE | Rows at it or above (RB / TE) | Above the number, no lift → lifted: RB | TE | g at the last week: RB / TE | Starters there (top 24 RB / top 12 TE), above the number: RB | TE |
|---|---|---|---|---|---|---|---|---|---|---|
| 22 | +0.040% (z +0.6) | -0.044% (z -0.5) | +0.006% (z +0.1) | +0.053% (z +0.5) | 4024 / 3922 | 48.7% → 47.8% | 43.9% → 42.5% | 0.041 / 0.038 | 52.8% → 51.9% (1334) | 52.2% → 48.3% (724) |
| 23 | -0.027% (z -0.5) | -0.096% (z -1.3) | -0.055% (z -1.2) | +0.066% (z +0.7) | 3376 / 3260 | 48.2% → 46.9% | 43.3% → 41.8% | 0.033 / 0.021 | 52.8% → 50.9% (1147) | 51.3% → 48.1% (638) |
| 24 | +0.028% (z +0.6) | -0.043% (z -0.7) | -0.001% (z -0.0) | +0.057% (z +0.7) | 2724 / 2634 | 48.6% → 45.9% | 44.0% → 42.0% | 0.059 / 0.045 | 54.7% → 50.1% (937) | 52.8% → 48.0% (538) |
| 25 (today) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) | 1990 / 1914 | 48.1% → 46.0% | 44.1% → 41.3% | 0.054 / 0.084 | 53.9% → 50.2% (713) | 55.2% → 48.6% (420) |
| 26 | -0.077% (z -1.7) | +0.054% (z +0.6) | -0.026% (z -0.6) | +0.098% (z +1.3) | 1348 / 1272 | 47.8% → 45.7% | 43.6% → 42.8% | 0.055 / 0.058 | 54.4% → 50.8% (500) | 56.6% → 54.9% (288) |
| 27 | +0.037% (z +0.6) | +0.060% (z +0.7) | +0.045% (z +0.9) | +0.073% (z +0.7) | 905 / 824 | 48.0% → 45.0% | 42.6% → 39.8% | 0.079 / 0.084 | 56.6% → 52.2% (341) | 58.9% → 52.5% (202) |
| 28 | +0.017% (z +0.3) | +0.038% (z +0.4) | +0.025% (z +0.5) | +0.091% (z +0.8) | 517 / 435 | 48.5% → 46.8% | 44.8% → 42.8% | 0.074 / 0.069 | 56.4% → 53.5% (202) | 56.4% → 52.7% (110) |
| off (no lift) | +0.010% (z +0.1) | +0.049% (z +0.5) | +0.026% (z +0.4) | +0.067% (z +0.4) |  | | | | | |

Largest |g| any week learned at any threshold: RB 0.250, TE 0.230 (the clip is 0.3); fewest rows on a side when a g was learned: RB 108, TE 101 (the floor is 100).

### Nested choice

| Rows | Value chosen for each test season | Nested vs today | 2021 .. 2026 % | 2026 (the 2021-25 choice) | Moved rows | Seasons won or tied | Path | Chosen on 2021-26 |
|---|---|---|---|---|---|---|---|---|
| RB + TE | 2022: 22 · 2023: 28 · 2024: 27 · 2025: 27 · 2026: 27 | -0.042% (z -1.1) | +0.00 -0.12 -0.10 -0.17 +0.05 +0.07 | +0.073% (z +0.7) | -0.171% (z -1.0) (n 3813) | 3 | none: pooled worse beyond noise (z -1.09); worse on the rows it targets (z -1.0438400809896675, n 3813) | 27 |
| RB | 2022: 22 · 2023: 22 · 2024: 22 · 2025: 22 · 2026: 27 | -0.025% (z -0.6) | +0.00 +0.04 -0.11 -0.24 +0.05 +0.09 | +0.093% (z +0.6) | -0.018% (z -0.1) (n 3023) | 4 | none: pooled gain not above 2 SE (z -0.6) | 22 |
| RB, at the RB + TE choice | | -0.002% (z -0.0) | +0.00 +0.04 -0.11 -0.17 +0.11 +0.09 | +0.093% (z +0.6) | | | | |
| TE | 2022: 22 · 2023: 28 · 2024: 27 · 2025: 27 · 2026: 27 | -0.102% (z -1.5) | +0.00 -0.37 -0.10 -0.16 -0.04 +0.05 | +0.046% (z +0.3) | -0.350% (z -1.3) (n 1865) | 4 | none: pooled worse beyond noise (z -1.51); worse on the rows it targets (z -1.261644986932528, n 1865) | 27 |
| TE, at the RB + TE choice | | -0.102% (z -1.5) | +0.00 -0.37 -0.10 -0.16 -0.04 +0.05 | +0.046% (z +0.3) | | | | |

### Pick-right

| Position | Candidate | Top-24 pairs | Top-36 pairs | Top-36 close calls (within 3) | 2026: top 24 | 2026: top 36 | 2026: close |
|---|---|---|---|---|---|---|---|
| RB | nested RB + TE choice | 59.73% → 59.72% (z -0.2, 27048) | 63.42% → 63.38% (z -0.9, 61740) | 55.46% → 55.37% (z -0.9, 26620) | 64.48% → 64.51% (z +0.1, 3588) | 65.15% → 65.05% (z -0.9, 8190) | 54.98% → 54.74% (z -0.9, 3365) |
| RB | nested own choice | 59.73% → 59.86% (z +1.3, 27048) | 63.42% → 63.44% (z +0.3, 61740) | 55.46% → 55.50% (z +0.3, 26620) | 64.48% → 64.51% (z +0.1, 3588) | 65.15% → 65.05% (z -0.9, 8190) | 54.98% → 54.74% (z -0.9, 3365) |
| RB | no lift | 59.73% → 59.68% (z -0.5, 27048) | 63.42% → 63.37% (z -0.9, 61740) | 55.46% → 55.34% (z -0.9, 26620) | 64.48% → 64.06% (z -1.3, 3588) | 65.15% → 64.82% (z -1.7, 8190) | 54.98% → 54.18% (z -1.7, 3365) |
| TE | nested RB + TE choice | 61.40% → 61.28% (z -1.3, 27048) | 65.74% → 65.68% (z -1.0, 61740) | 57.50% → 57.39% (z -1.0, 31411) | 62.15% → 62.07% (z -0.4, 3588) | 64.64% → 64.66% (z +0.2, 8190) | 56.98% → 57.03% (z +0.2, 4410) |
| TE | nested own choice | 61.40% → 61.28% (z -1.3, 27048) | 65.74% → 65.68% (z -1.0, 61740) | 57.50% → 57.39% (z -1.0, 31411) | 62.15% → 62.07% (z -0.4, 3588) | 64.64% → 64.66% (z +0.2, 8190) | 56.98% → 57.03% (z +0.2, 4410) |
| TE | no lift | 61.40% → 61.39% (z -0.1, 27048) | 65.74% → 65.71% (z -0.4, 61740) | 57.50% → 57.44% (z -0.4, 31411) | 62.15% → 62.12% (z -0.1, 3588) | 64.64% → 64.64% (z +0.0, 8190) | 56.98% → 56.98% (z +0.0, 4410) |

## LEVEL_SHIFT_EDGES (WR)

- control (today's bands against themselves): exactly 0
- week-series tables learned at today's edges: 190; refused (the constant served): 5 fixed (today) 10, 3 equal-count 4, 4 equal-count 6, 6 equal-count 16, 8 equal-count 26, 5 equal-count 10; fewest rows in a qualifying band at today's edges: 205 (the floor is 200)
- equal-count edges at the last week (rank series): q3: [0.0, 3.47, 8.33]; q4: [0.0, 2.53, 5.47, 10.2]; q6: [0.0, 1.58, 3.47, 5.47, 8.33, 12.01]; q8: [0.0, 1.12, 2.53, 3.91, 5.47, 7.5, 10.2, 12.97]; q5: [0.0, 1.96, 4.21, 7.07, 11.31]

### Curve: each scheme in every season, against today's

| Bands | All WRs | 2021 .. 2026 % | 2026 | Top 24 | Top 36 | 2026 top 24 | Top 24 above the number |
|---|---|---|---|---|---|---|---|
| 5 fixed (today) | +0.000% (z +0.0) | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) | 51.1% |
| 3 equal-count | +0.023% (z +0.7) | +0.05 +0.04 +0.02 +0.01 +0.01 +0.00 | +0.003% (z +0.1) | -0.055% (z -0.6) | -0.015% (z -0.2) | -0.078% (z -0.9) | 51.7% |
| 4 equal-count | +0.017% (z +0.6) | +0.03 +0.05 +0.02 +0.00 -0.00 -0.01 | -0.005% (z -0.2) | -0.026% (z -0.3) | -0.001% (z -0.0) | -0.048% (z -0.8) | 51.3% |
| 6 equal-count | -0.008% (z -0.4) | -0.05 +0.02 -0.01 +0.01 -0.02 -0.00 | -0.002% (z -0.1) | -0.040% (z -0.8) | -0.029% (z -0.7) | -0.082% (z -1.3) | 51.0% |
| 8 equal-count | -0.007% (z -0.3) | +0.14 -0.03 -0.07 -0.02 -0.02 -0.06 | -0.059% (z -1.6) | +0.023% (z +0.6) | +0.006% (z +0.2) | -0.024% (z -1.0) | 51.2% |
| 5 equal-count (diagnostic) | +0.000% (z +0.0) | -0.03 +0.06 +0.03 -0.00 -0.00 -0.05 | -0.052% (z -1.4) | -0.070% (z -0.9) | -0.023% (z -0.4) | -0.121% (z -1.2) | 51.4% |
| no table (diagnostic) | +0.065% (z +2.5) | +0.19 +0.09 +0.03 +0.06 +0.03 -0.02 | -0.017% (z -0.4) | +0.030% (z +0.5) | +0.049% (z +0.9) | -0.131% (z -1.4) | 51.2% |

### Nested choice

| Rows | Value chosen for each test season | Nested vs today | 2021 .. 2026 % | 2026 (the 2021-25 choice) | Moved rows | Seasons won or tied | Path | Chosen on 2021-26 |
|---|---|---|---|---|---|---|---|---|
| WR | 2022: 8 equal-count · 2023: 8 equal-count · 2024: 3 equal-count · 2025: 3 equal-count · 2026: 3 equal-count | -0.011% (z -0.7) | +0.00 -0.03 -0.07 +0.01 +0.01 +0.00 | +0.003% (z +0.1) | -0.014% (z -0.7) (n 10553) | 5 | sound | 3 equal-count |

The nested choice on each week's top 24: -0.021% (z -0.7), 2026 -0.078% (z -0.9); top 36: -0.020% (z -0.9), 2026 -0.053% (z -0.8).

### Pick-right

| Position | Candidate | Top-24 pairs | Top-36 pairs | Top-36 close calls (within 3) | 2026: top 24 | 2026: top 36 | 2026: close |
|---|---|---|---|---|---|---|---|
| WR | nested choice | 58.31% → 58.26% (z -1.0, 27048) | 59.04% → 59.00% (z -1.7, 61740) | 54.70% → 54.62% (z -1.7, 37960) | 57.65% → 57.65% (z +0.0, 3588) | 61.34% → 61.43% (z +1.2, 8190) | 56.14% → 56.30% (z +1.2, 4606) |
| WR | 3 equal-count | 58.31% → 58.25% (z -1.0, 27048) | 59.04% → 59.02% (z -0.7, 61740) | 54.70% → 54.66% (z -0.7, 37960) | 57.65% → 57.65% (z +0.0, 3588) | 61.34% → 61.43% (z +1.2, 8190) | 56.14% → 56.30% (z +1.2, 4606) |
| WR | 4 equal-count | 58.31% → 58.30% (z -0.1, 27048) | 59.04% → 59.03% (z -0.4, 61740) | 54.70% → 54.68% (z -0.4, 37960) | 57.65% → 57.73% (z +1.0, 3588) | 61.34% → 61.39% (z +1.2, 8190) | 56.14% → 56.23% (z +1.2, 4606) |
| WR | 6 equal-count | 58.31% → 58.30% (z -0.1, 27048) | 59.04% → 59.11% (z +1.7, 61740) | 54.70% → 54.80% (z +1.7, 37960) | 57.65% → 57.65% (z +0.0, 3588) | 61.34% → 61.50% (z +1.5, 8190) | 56.14% → 56.43% (z +1.5, 4606) |
| WR | 8 equal-count | 58.31% → 58.35% (z +1.0, 27048) | 59.04% → 59.05% (z +0.1, 61740) | 54.70% → 54.70% (z +0.1, 37960) | 57.65% → 57.68% (z +0.3, 3588) | 61.34% → 61.37% (z +0.4, 8190) | 56.14% → 56.19% (z +0.4, 4606) |
| WR | 5 equal-count | 58.31% → 58.34% (z +0.5, 27048) | 59.04% → 59.09% (z +1.3, 61740) | 54.70% → 54.77% (z +1.3, 37960) | 57.65% → 57.71% (z +0.7, 3588) | 61.34% → 61.40% (z +1.5, 8190) | 56.14% → 56.25% (z +1.5, 4606) |
| WR | no table | 58.31% → 58.34% (z +0.6, 27048) | 59.04% → 59.05% (z +0.1, 61740) | 54.70% → 54.71% (z +0.1, 37960) | 57.65% → 57.68% (z +0.6, 3588) | 61.34% → 61.31% (z -0.9, 8190) | 56.14% → 56.08% (z -0.9, 4606) |

## QB_LEAN_DELTA

- control (0.08 against itself): exactly 0
- RB: QB-change rows by value 0.04: 1651, 0.06: 1165, 0.08: 837, 0.1: 578, 0.12: 444, 0.16: 293; of them a swapped or new QB whatever the value: 220
- WR: QB-change rows by value 0.04: 2608, 0.06: 1847, 0.08: 1309, 0.1: 934, 0.12: 717, 0.16: 483; of them a swapped or new QB whatever the value: 391
- TE: QB-change rows by value 0.04: 1429, 0.06: 993, 0.08: 689, 0.1: 505, 0.12: 392, 0.16: 273; of them a swapped or new QB whatever the value: 237

### Curve: each value in every season, against today's 0.08

| Value | WR | TE | WR + TE | 2026 WR + TE | Rows that are a QB change at 0.04: WR | TE | WR + TE | RB (triggered recency only) |
|---|---|---|---|---|---|---|---|---|
| 0.04 | -0.009% (z -0.3) | +0.002% (z +0.1) | -0.005% (z -0.2) | -0.009% (z -0.2) | -0.039% (z -0.2) | -0.022% (z -0.1) | -0.026% (z -0.2) | -0.004% (z -0.6) |
| 0.06 | -0.006% (z -0.3) | +0.014% (z +0.6) | +0.000% (z +0.0) | -0.042% (z -1.0) | -0.020% (z -0.2) | +0.074% (z +0.5) | +0.009% (z +0.1) | -0.003% (z -1.1) |
| 0.08 (today) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) |
| 0.1 | -0.027% (z -1.9) | -0.027% (z -1.9) | -0.027% (z -2.5) | -0.061% (z -2.6) | -0.152% (z -1.8) | -0.163% (z -1.9) | -0.157% (z -2.4) | -0.001% (z -0.2) |
| 0.12 | -0.023% (z -1.3) | -0.034% (z -1.7) | -0.027% (z -1.9) | -0.083% (z -2.3) | -0.125% (z -1.2) | -0.206% (z -1.7) | -0.150% (z -1.7) | +0.004% (z +1.1) |
| 0.16 | -0.019% (z -0.9) | -0.061% (z -2.5) | -0.031% (z -1.8) | -0.082% (z -1.6) | -0.097% (z -0.8) | -0.379% (z -2.5) | -0.177% (z -1.7) | +0.004% (z +0.9) |

### Nested choice

| Rows | Value chosen for each test season | Nested vs today | 2021 .. 2026 % | 2026 (the 2021-25 choice) | Moved rows | Seasons won or tied | Path | Chosen on 2021-26 |
|---|---|---|---|---|---|---|---|---|
| WR + TE | 2022: 0.04 · 2023: 0.08 · 2024: 0.08 · 2025: 0.06 · 2026: 0.06 | -0.017% (z -1.4) | +0.00 -0.09 +0.00 +0.00 +0.02 -0.04 | -0.042% (z -1.0) | -0.393% (z -0.9) (n 633) | 4 | none: pooled worse beyond noise (z -1.43); 2026 worse beyond noise (z -1.0168920532858434) | 0.06 |
| WR | 2022: 0.04 · 2023: 0.08 · 2024: 0.08 · 2025: 0.04 · 2026: 0.06 | -0.032% (z -1.8) | +0.00 -0.08 +0.00 +0.00 -0.04 -0.07 | -0.072% (z -1.4) | -1.004% (z -1.9) (n 515) | 4 | none: pooled worse beyond noise (z -1.82); 2026 worse beyond noise (z -1.3807191392402804); worse on the rows it targets (z -1.9182754086912701, n 515) | 0.08 |
| TE | 2022: 0.04 · 2023: 0.06 · 2024: 0.12 · 2025: 0.06 · 2026: 0.06 | -0.024% (z -1.2) | +0.00 -0.10 -0.04 -0.09 +0.05 +0.03 | +0.029% (z +0.6) | -0.497% (z -0.9) (n 340) | 4 | none: pooled worse beyond noise (z -1.24) | 0.06 |
| RB, at the WR + TE choice | | -0.003% (z -0.8) | +0.00 -0.00 +0.00 +0.00 -0.00 -0.01 | -0.011% (z -0.9) | | | | |
| WR, at the WR + TE choice | | -0.024% (z -1.5) | +0.00 -0.08 +0.00 +0.00 +0.01 -0.07 | -0.072% (z -1.4) | | | | |
| TE, at the WR + TE choice | | -0.002% (z -0.1) | +0.00 -0.10 +0.00 +0.00 +0.05 +0.03 | +0.029% (z +0.6) | | | | |

### Pick-right

| Position | Candidate | Top-24 pairs | Top-36 pairs | Top-36 close calls (within 3) | 2026: top 24 | 2026: top 36 | 2026: close |
|---|---|---|---|---|---|---|---|
| WR | nested WR + TE choice | 58.31% → 58.30% (z -0.2, 27048) | 59.04% → 59.06% (z +0.9, 61740) | 54.70% → 54.73% (z +0.9, 37960) | 57.65% → 57.62% (z -0.2, 3588) | 61.34% → 61.39% (z +0.6, 8190) | 56.14% → 56.23% (z +0.6, 4606) |
| WR | nested own choice | 58.31% → 58.29% (z -0.4, 27048) | 59.04% → 59.06% (z +0.7, 61740) | 54.70% → 54.73% (z +0.7, 37960) | 57.65% → 57.62% (z -0.2, 3588) | 61.34% → 61.39% (z +0.6, 8190) | 56.14% → 56.23% (z +0.6, 4606) |
| TE | nested WR + TE choice | 61.40% → 61.39% (z -0.5, 27048) | 65.74% → 65.74% (z +0.3, 61740) | 57.50% → 57.51% (z +0.3, 31411) | 62.15% → 62.18% (z +0.3, 3588) | 64.64% → 64.70% (z +0.7, 8190) | 56.98% → 57.10% (z +0.7, 4410) |
| TE | nested own choice | 61.40% → 61.37% (z -0.8, 27048) | 65.74% → 65.72% (z -0.5, 61740) | 57.50% → 57.48% (z -0.5, 31411) | 62.15% → 62.18% (z +0.3, 3588) | 64.64% → 64.70% (z +0.7, 8190) | 56.98% → 57.10% (z +0.7, 4410) |
