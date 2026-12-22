# Stage 3: the line lean's four values, searched (22 Dec 2026)

Owner's rule (22 Dec 2026): every number must show how it was derived. The line lean, served = (1 − w) × Blend +
w × Base, w = MAX × clip((|implied − CENTRE| − DEAD) / SPAN, 0, 1), went live on 22 / 3 / 9 / 0.5. The form was
tested (`reports/blendfix_round.md`); the four values never were. This stage searches them.

![MAE against today's set as LEAN_MAX moves](stage3_line_lean.svg)

## Result

- **Today's 22 / 3 / 9 / 0.5 stand. They are now measured, not chosen.** Chosen walk-forward, one set for RB, WR
  and TE, the search picks **23 / 0 / 4 / 0.5** (no dead zone, full weight from 4 points off 23) for 2024, 2025
  and 2026. Scored nested on this week's served number it is **+0.022% (z +0.9)** against today's set, 3 of 5
  test seasons better, 2026 +0.007% (z +0.1). That is inside the noise.
- **It is not the same for each position.** The pooled choice is WR **+0.090% (z +2.2)**, RB −0.036% (z −1.1),
  TE −0.057% (z −1.1; 2026 −0.27%, z −1.7). A set chosen for each position on its own rows does worse: RB −0.083%
  (z −2.0), TE −0.041% (z −1.8), WR +0.078% (z +1.9). More freedom overfits.
- **What the search finds is not about the line.** A flat 0.3 toward the Base model on every row, whatever the
  line, scores the same as the chosen set (+0.058% against +0.056%; WR +0.117%, z 2.3). Removing the dead zone
  only gives the Base model more share. So the open question is the Base model's share in WR's recipe, not the
  lean's shape.
- **The lean itself is confirmed.** No lean is −0.029% (z −2.0) pooled and −0.058% (z −2.4) at WR; level at RB and
  TE (−0.001%, +0.001%).
- **Pick-right:** the pooled choice is level at RB and TE and a little better at WR (top-36 pairs 59.04% →
  59.28%, z +2.7; top-36 close calls 54.70% → 55.08%), level in 2026 (61.34% → 61.43%, z +0.4).
- **`protocol.verdict` on the registered primary: sound path** (pooled z +0.9, 2026 z +0.1, moved rows z +0.9; not
  2-SE, not a small win). It passes by the letter at a level effect, so the set is wired **off**
  (`blend_model.LEAN_PARAMS_TUNED = False`, `LEAN_TUNED`). **Recommendation: leave it off.** It fails the same bar
  at RB and TE taken alone, and the flat-weight check says the gain is not the lean's.
- **Next week could not be tested properly.** The point-in-time next-week rows of the first check are no longer on
  disk. A proxy (the later recipe's rank-free number on the same week's rows) says lean much harder: +0.40%
  (z +6.5), every season. But a flat 0.5 beats that again (+0.63%), so it too is the Base model's share in the
  rank-free recipe, and the proxy overstates the lean (it puts the lean at +0.12% where the real next-week rows
  gave +0.04% to +0.07%). Nothing changes on a proxy; the real rows need rebuilding first (a follow-up, M).
- **QB-change lean (flag only, unchanged):** it should be its own number, not `LEAN_MAX` by another name. At WR
  0.5 is the best of the grid on all rows (0.25 level; 0.75 −0.02%, z −1.4; 1.0 −0.07%, z −2.1). At TE more is
  level to slightly better (0.75 +0.017%, z +0.9). Today's 0.5 is confirmed at both. With the switch on it already
  keeps 0.5 whatever the line lean's MAX is (a test pins it). Suggest writing `QB_LEAN_W = 0.5` in Stage 6, where
  its 0.08 cut is searched.
- **No training file changes.** The lean is applied when a row is served (`blend_model.lean_weight`), so nothing
  goes to `blend-train` on or off. One second-order link: the high-line lift's g is learned on leaned numbers, so
  a switch-on would move g a little at the next weekly export (held at today's in this test).

## Needs the owner
Nothing changes live. One decision is open only if he wants it: switching the searched set on (all three, or WR
alone by leaving RB and TE out of `LEAN_TUNED`). Recommended: no. The WR gain is better chased as its own
registered idea, the Base model's share in WR's this-week recipe (flat 0.3: +0.117%, z 2.3, in-sample).

## Registration (before any score)
`reports/registry/stage3_line_lean.jsonl`, idea `line_lean_params`; tool `scripts/dev/stage3/lean.py`.
- **Primary `nested_pooled`:** one set for RB, WR and TE. For each test season S in 2022–26, the set with the
  lowest summed absolute error of this week's served number on every row of the seasons before S (ties to today's
  set); S is scored at that set, 2021 at today's.
- **Grid (501 distinct sets):** CENTRE {20, 21, 22, 23, 24} × DEAD {0, 1.5, 3, 4.5, 6} × SPAN {4, 6, 9, 12, 16} ×
  MAX {0, 0.25, 0.5, 0.75, 1}; MAX 0 is "no lean", one set.
- **Secondary (never adopted):** a set per position; next week by proxy; the curves; the QB-change weight.
  `flat_weight` was registered after the first score, as a diagnostic, when the search chose no dead zone.
- **Rows:** rolling origin 2021–26, identical graded rows (RB 7,876, WR 13,331, TE 7,984), paired SEs clustered by
  team-game, seasons at equal weight. Today's set against itself scores exactly 0 in all 8 views.
- **Served number:** as `Blend.from_members` orders it: the recipe's unleaned number with its walk-forward shift
  (WR's by level) → the lean (QB-change lean at 0.5 in every set) → triggered recency → the high-line lift at RB
  and TE (g walk-forward, held at today's). The vector path reproduces `blend_model`'s own functions on every row
  (max difference 0.0). No member was refitted: the frames read `.cache/blend/mat` and `wf` only.

## What was not done
- Next week on real point-in-time rows (not on disk; a proxy only).
- A finer grid, or a different form (one-sided, a different weight above and below the centre).
- The live look-ahead line: history holds closing lines only.
- A live replay: no number changes with the switch off.

## Tables
`+` = better than today's set. Sets are CENTRE / DEAD / SPAN / MAX.

grid: 501 distinct sets; today's 22 / 3 / 9 / 0.5

- RB: 7876 rows; vector path against blend_model's own, max difference 0.0e+00; leaned by the line today 3464, QB-change rows 0, served MAE 4.4574
- WR: 13331 rows; vector path against blend_model's own, max difference 0.0e+00; leaned by the line today 5814, QB-change rows 1309, served MAE 4.4455
- TE: 7984 rows; vector path against blend_model's own, max difference 0.0e+00; leaned by the line today 3449, QB-change rows 689, served MAE 2.9393
- control (today's set against itself): exactly 0 in all 8 views

### Nested choice, this week

| Rows | Horizon | Set chosen for each test season (CENTRE / DEAD / SPAN / MAX) | Nested vs today | 2021 .. 2026 % | 2026 | Moved rows | Path |
|---|---|---|---|---|---|---|---|
| All | this | 2022: 23 / 0 / 6 / 0.5 · 2023: 23 / 0 / 4 / 0.25 · 2024: 23 / 0 / 4 / 0.5 · 2025: 23 / 0 / 4 / 0.5 · 2026: 23 / 0 / 4 / 0.5 | +0.022% (z +0.9) | +0.00 -0.05 +0.08 +0.14 -0.04 +0.01 | +0.007% (z +0.1) | +0.029% (z +0.9) (n 21664) | sound |
| RB | this | 2022: 23 / 0 / 4 / 0.75 · 2023: 22 / 0 / 4 / 0.5 · 2024: 22 / 0 / 4 / 0.25 · 2025: 20 / 3 / 4 / 0.5 · 2026: 20 / 3 / 4 / 0.5 | -0.083% (z -2.0) | +0.00 -0.41 -0.13 +0.02 +0.00 -0.01 | -0.010% (z -0.2) | -0.103% (z -1.9) (n 5494) | none: pooled worse beyond noise (z -2.03); worse on the rows it targets (z -1.8947049298686462, n 5494) |
| WR | this | 2022: 24 / 3 / 6 / 0.75 · 2023: 24 / 0 / 12 / 0.75 · 2024: 23 / 0 / 4 / 0.5 · 2025: 23 / 0 / 4 / 0.5 · 2026: 23 / 0 / 4 / 0.5 | +0.078% (z +1.9) | +0.00 -0.02 +0.15 +0.23 +0.05 +0.06 | +0.061% (z +0.5) | +0.104% (z +1.7) (n 8799) | none: pooled gain not above 2 SE (z 1.94) |
| TE | this | 2022: no lean (MAX 0) · 2023: 20 / 6 / 4 / 0.25 · 2024: 20 / 6 / 4 / 0.5 · 2025: 24 / 0 / 4 / 0.25 · 2026: 20 / 4.5 / 4 / 0.5 | -0.041% (z -1.8) | +0.00 -0.03 +0.01 -0.01 -0.09 -0.12 | -0.118% (z -1.5) | -0.098% (z -1.6) (n 3244) | none: pooled worse beyond noise (z -1.77); 2026 worse beyond noise (z -1.4547185784233945); worse on the rows it targets (z -1.5513201538853847, n 3244) |

### The pooled choice scored on each position (this week)

| Position | Nested pooled set vs today | 2021 .. 2026 % | 2026 |
|---|---|---|---|
| RB | -0.036% (z -1.1) | +0.00 -0.17 -0.06 +0.01 -0.12 +0.12 | +0.116% (z +1.1) |
| WR | +0.090% (z +2.2) | +0.00 +0.04 +0.16 +0.23 +0.05 +0.06 | +0.061% (z +0.5) |
| TE | -0.057% (z -1.1) | +0.00 -0.09 +0.09 +0.08 -0.15 -0.27 | -0.274% (z -1.7) |

### Nested choice, next week (proxy)

| Rows | Horizon | Set chosen for each test season (CENTRE / DEAD / SPAN / MAX) | Nested vs today | 2021 .. 2026 % | 2026 | Moved rows | Path |
|---|---|---|---|---|---|---|---|
| All | next | 2022: 22 / 0 / 4 / 0.5 · 2023: 23 / 0 / 4 / 0.5 · 2024: 23 / 0 / 4 / 0.75 · 2025: 23 / 0 / 4 / 0.75 · 2026: 23 / 0 / 4 / 0.75 | +0.396% (z +6.5) | +0.00 +0.39 +0.58 +0.77 +0.24 +0.42 | +0.420% (z +2.0) | +0.498% (z +6.5) (n 23292) | none: not the pre-registered primary variant (diagnostic variant) |
| RB | next | 2022: 23 / 0 / 4 / 0.75 · 2023: 22 / 0 / 4 / 0.5 · 2024: 20 / 0 / 4 / 0.5 · 2025: 21 / 0 / 4 / 0.75 · 2026: 21 / 0 / 4 / 0.75 | +0.197% (z +1.9) | +0.00 -0.07 +0.15 +0.56 +0.17 +0.38 | +0.382% (z +1.2) | +0.246% (z +1.9) (n 6346) | none: pooled gain not above 2 SE (z 1.9) |
| WR | next | 2022: 21 / 0 / 4 / 0.5 · 2023: 24 / 0 / 4 / 0.75 · 2024: 24 / 0 / 4 / 0.75 · 2025: 24 / 0 / 4 / 0.75 · 2026: 24 / 0 / 4 / 0.75 | +0.582% (z +5.5) | +0.00 +0.54 +1.20 +0.87 +0.36 +0.55 | +0.547% (z +1.6) | +0.723% (z +5.4) (n 10614) | none: not the pre-registered primary variant (diagnostic variant) |
| TE | next | 2022: 23 / 0 / 4 / 0.5 · 2023: 24 / 0 / 4 / 0.5 · 2024: 24 / 0 / 4 / 0.5 · 2025: 24 / 0 / 4 / 0.75 · 2026: 24 / 0 / 4 / 0.75 | +0.290% (z +2.7) | +0.00 +0.31 +0.52 +0.68 +0.11 +0.15 | +0.148% (z +0.4) | +0.360% (z +2.6) (n 6449) | none: not the pre-registered primary variant (diagnostic variant) |

This week's pooled choices scored on the next-week proxy: +0.305% (z +7.9), seasons +0.00 +0.33 +0.31 +0.60 +0.27 +0.34.

### Fixed sets in every season (2021-26; the best is in-sample, so optimistic)

| Rows | Horizon | No lean vs today | Chosen on 2021-25 | it vs today, 2026 alone | Chosen on 2021-26 | it vs today, in-sample | Sets within 1 SE of the best | Today's rank of 501 |
|---|---|---|---|---|---|---|---|---|
| All | this | -0.029% (z -2.0) | 23 / 0 / 4 / 0.5 | +0.007% (z +0.1) | 23 / 0 / 4 / 0.5 | +0.056% (z +1.5) | 50 | 188 |
| RB | this | -0.001% (z -0.1) | 20 / 3 / 4 / 0.5 | -0.010% (z -0.2) | 20 / 3 / 4 / 0.5 | +0.058% (z +1.7) | 47 | 226 |
| WR | this | -0.058% (z -2.4) | 23 / 0 / 4 / 0.5 | +0.061% (z +0.5) | 23 / 0 / 4 / 0.5 | +0.133% (z +2.3) | 3 | 223 |
| TE | this | +0.001% (z +0.0) | 20 / 4.5 / 4 / 0.5 | -0.118% (z -1.5) | 20 / 4.5 / 4 / 0.25 | +0.020% (z +1.5) | 147 | 105 |
| All | next | -0.122% (z -6.1) | 23 / 0 / 4 / 0.75 | +0.420% (z +2.0) | 23 / 0 / 4 / 0.75 | +0.505% (z +6.2) | 2 | 272 |
| RB | next | -0.090% (z -2.7) | 21 / 0 / 4 / 0.75 | +0.382% (z +1.2) | 22 / 0 / 4 / 0.75 | +0.426% (z +3.2) | 10 | 270 |
| WR | next | -0.149% (z -4.7) | 24 / 0 / 4 / 0.75 | +0.547% (z +1.6) | 24 / 0 / 4 / 0.75 | +0.691% (z +5.3) | 2 | 277 |
| TE | next | -0.103% (z -2.7) | 24 / 0 / 4 / 0.75 | +0.148% (z +0.4) | 24 / 0 / 4 / 0.75 | +0.377% (z +2.5) | 4 | 264 |

### Curve: CENTRE moved alone, the others at today's (22 / 3 / 9 / 0.5), this week

| CENTRE | RB | WR | TE | All |
|---|---|---|---|---|
| 20 | +0.032% (z +2.2) | +0.024% (z +1.5) | -0.005% (z -0.3) | +0.020% (z +2.1) |
| 21 | +0.015% (z +2.1) | +0.012% (z +1.5) | +0.002% (z +0.2) | +0.011% (z +2.1) |
| 22 (today) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) |
| 23 | -0.013% (z -1.8) | -0.004% (z -0.5) | -0.007% (z -0.7) | -0.007% (z -1.5) |
| 24 | -0.018% (z -1.3) | +0.002% (z +0.2) | -0.022% (z -1.2) | -0.009% (z -0.9) |

### Curve: DEAD moved alone, the others at today's (22 / 3 / 9 / 0.5), this week

| DEAD | RB | WR | TE | All |
|---|---|---|---|---|
| 0 | +0.036% (z +1.4) | +0.086% (z +3.2) | -0.046% (z -1.3) | +0.045% (z +2.6) |
| 1.5 | +0.017% (z +1.4) | +0.041% (z +3.2) | -0.018% (z -1.1) | +0.022% (z +2.7) |
| 3 (today) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) |
| 4.5 | -0.010% (z -1.1) | -0.024% (z -2.4) | +0.003% (z +0.2) | -0.015% (z -2.3) |
| 6 | -0.010% (z -0.7) | -0.037% (z -2.3) | +0.001% (z +0.0) | -0.022% (z -2.1) |

### Curve: SPAN moved alone, the others at today's (22 / 3 / 9 / 0.5), this week

| SPAN | RB | WR | TE | All |
|---|---|---|---|---|
| 4 | -0.000% (z -0.0) | +0.023% (z +1.1) | -0.027% (z -0.9) | +0.006% (z +0.4) |
| 6 | -0.002% (z -0.2) | +0.014% (z +1.3) | -0.011% (z -0.7) | +0.004% (z +0.6) |
| 9 (today) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) |
| 12 | +0.001% (z +0.2) | -0.010% (z -1.7) | +0.002% (z +0.2) | -0.004% (z -1.2) |
| 16 | +0.001% (z +0.1) | -0.021% (z -2.0) | +0.003% (z +0.2) | -0.010% (z -1.5) |

### Curve: MAX moved alone, the others at today's (22 / 3 / 9 / 0.5), this week

| MAX | RB | WR | TE | All |
|---|---|---|---|---|
| 0 | -0.001% (z -0.1) | -0.058% (z -2.4) | +0.001% (z +0.0) | -0.029% (z -2.0) |
| 0.25 | +0.001% (z +0.1) | -0.025% (z -2.1) | +0.003% (z +0.2) | -0.012% (z -1.6) |
| 0.5 (today) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) |
| 0.75 | -0.008% (z -0.7) | +0.011% (z +0.9) | -0.012% (z -0.7) | +0.001% (z +0.1) |
| 1 | -0.024% (z -1.1) | +0.009% (z +0.4) | -0.029% (z -0.9) | -0.008% (z -0.6) |

### Curve: CENTRE moved alone, the others at the 2021-25 pooled choice (23 / 0 / 4 / 0.5), this week

| CENTRE | RB | WR | TE | All |
|---|---|---|---|---|
| 20 | +0.008% (z +0.1) | +0.061% (z +0.9) | -0.154% (z -1.9) | +0.002% (z +0.1) |
| 21 | +0.030% (z +0.5) | +0.095% (z +1.5) | -0.152% (z -2.0) | +0.026% (z +0.7) |
| 22 | +0.049% (z +0.9) | +0.126% (z +2.1) | -0.140% (z -1.9) | +0.049% (z +1.3) |
| 23 | +0.036% (z +0.7) | +0.133% (z +2.3) | -0.108% (z -1.5) | +0.056% (z +1.5) |
| 24 | +0.003% (z +0.0) | +0.116% (z +2.0) | -0.071% (z -1.0) | +0.044% (z +1.2) |

### Curve: DEAD moved alone, the others at the 2021-25 pooled choice (23 / 0 / 4 / 0.5), this week

| DEAD | RB | WR | TE | All |
|---|---|---|---|---|
| 0 | +0.036% (z +0.7) | +0.133% (z +2.3) | -0.108% (z -1.5) | +0.056% (z +1.5) |
| 1.5 | +0.013% (z +0.4) | +0.077% (z +2.0) | -0.055% (z -1.1) | +0.031% (z +1.3) |
| 3 | -0.030% (z -1.4) | +0.013% (z +0.6) | -0.036% (z -1.2) | -0.009% (z -0.7) |
| 4.5 | -0.043% (z -3.9) | -0.006% (z -0.5) | -0.033% (z -2.1) | -0.022% (z -2.9) |
| 6 | -0.027% (z -2.0) | -0.026% (z -1.8) | -0.010% (z -0.5) | -0.023% (z -2.5) |

### Curve: SPAN moved alone, the others at the 2021-25 pooled choice (23 / 0 / 4 / 0.5), this week

| SPAN | RB | WR | TE | All |
|---|---|---|---|---|
| 4 | +0.036% (z +0.7) | +0.133% (z +2.3) | -0.108% (z -1.5) | +0.056% (z +1.5) |
| 6 | +0.021% (z +0.5) | +0.111% (z +2.6) | -0.076% (z -1.4) | +0.047% (z +1.7) |
| 9 | +0.019% (z +0.7) | +0.088% (z +3.3) | -0.041% (z -1.3) | +0.042% (z +2.5) |
| 12 | +0.020% (z +1.2) | +0.065% (z +3.8) | -0.022% (z -1.1) | +0.034% (z +3.1) |
| 16 | +0.018% (z +1.5) | +0.042% (z +3.4) | -0.012% (z -0.8) | +0.024% (z +3.1) |

### Curve: MAX moved alone, the others at the 2021-25 pooled choice (23 / 0 / 4 / 0.5), this week

| MAX | RB | WR | TE | All |
|---|---|---|---|---|
| 0 | -0.001% (z -0.1) | -0.058% (z -2.4) | +0.001% (z +0.0) | -0.029% (z -2.0) |
| 0.25 | +0.049% (z +2.0) | +0.087% (z +3.4) | -0.022% (z -0.8) | +0.054% (z +3.4) |
| 0.5 | +0.036% (z +0.7) | +0.133% (z +2.3) | -0.108% (z -1.5) | +0.056% (z +1.5) |
| 0.75 | -0.029% (z -0.3) | +0.073% (z +0.8) | -0.270% (z -2.3) | -0.027% (z -0.5) |
| 1 | -0.155% (z -1.4) | -0.096% (z -0.8) | -0.518% (z -3.2) | -0.199% (z -2.5) |

### Curve: CENTRE moved alone, the others at today's (22 / 3 / 9 / 0.5), next week (proxy)

| CENTRE | RB | WR | TE | All |
|---|---|---|---|---|
| 20 | +0.072% (z +3.2) | +0.062% (z +2.9) | +0.041% (z +1.6) | +0.060% (z +4.4) |
| 21 | +0.028% (z +2.5) | +0.023% (z +2.1) | +0.016% (z +1.3) | +0.023% (z +3.3) |
| 22 (today) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) |
| 23 | -0.014% (z -1.3) | +0.003% (z +0.3) | -0.005% (z -0.4) | -0.003% (z -0.5) |
| 24 | -0.015% (z -0.7) | +0.034% (z +1.7) | -0.006% (z -0.2) | +0.012% (z +0.9) |

### Curve: DEAD moved alone, the others at today's (22 / 3 / 9 / 0.5), next week (proxy)

| DEAD | RB | WR | TE | All |
|---|---|---|---|---|
| 0 | +0.192% (z +5.0) | +0.307% (z +8.4) | +0.169% (z +4.0) | +0.245% (z +10.4) |
| 1.5 | +0.081% (z +4.5) | +0.128% (z +7.5) | +0.077% (z +3.8) | +0.104% (z +9.3) |
| 3 (today) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) |
| 4.5 | -0.050% (z -3.5) | -0.072% (z -5.3) | -0.055% (z -3.4) | -0.062% (z -7.1) |
| 6 | -0.080% (z -3.3) | -0.109% (z -4.9) | -0.086% (z -3.1) | -0.096% (z -6.6) |

### Curve: SPAN moved alone, the others at today's (22 / 3 / 9 / 0.5), next week (proxy)

| SPAN | RB | WR | TE | All |
|---|---|---|---|---|
| 4 | +0.077% (z +2.5) | +0.084% (z +2.9) | +0.068% (z +1.9) | +0.079% (z +4.2) |
| 6 | +0.033% (z +2.1) | +0.047% (z +3.3) | +0.034% (z +1.9) | +0.040% (z +4.3) |
| 9 (today) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) |
| 12 | -0.018% (z -2.2) | -0.029% (z -3.7) | -0.021% (z -2.2) | -0.024% (z -4.9) |
| 16 | -0.035% (z -2.4) | -0.055% (z -4.0) | -0.039% (z -2.3) | -0.046% (z -5.3) |

### Curve: MAX moved alone, the others at today's (22 / 3 / 9 / 0.5), next week (proxy)

| MAX | RB | WR | TE | All |
|---|---|---|---|---|
| 0 | -0.090% (z -2.7) | -0.149% (z -4.7) | -0.103% (z -2.7) | -0.122% (z -6.1) |
| 0.25 | -0.040% (z -2.4) | -0.065% (z -4.1) | -0.046% (z -2.4) | -0.054% (z -5.4) |
| 0.5 (today) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) |
| 0.75 | +0.027% (z +1.6) | +0.045% (z +2.9) | +0.034% (z +1.8) | +0.037% (z +3.8) |
| 1 | +0.046% (z +1.3) | +0.070% (z +2.3) | +0.058% (z +1.5) | +0.060% (z +3.0) |

### Curve: CENTRE moved alone, the others at the 2021-25 pooled choice (23 / 0 / 4 / 0.75), next week (proxy)

| CENTRE | RB | WR | TE | All |
|---|---|---|---|---|
| 20 | +0.381% (z +2.6) | +0.506% (z +3.6) | +0.242% (z +1.5) | +0.416% (z +4.7) |
| 21 | +0.408% (z +3.0) | +0.529% (z +4.0) | +0.231% (z +1.5) | +0.433% (z +5.1) |
| 22 | +0.426% (z +3.2) | +0.585% (z +4.6) | +0.267% (z +1.8) | +0.474% (z +5.8) |
| 23 | +0.384% (z +2.9) | +0.652% (z +5.2) | +0.324% (z +2.2) | +0.505% (z +6.2) |
| 24 | +0.276% (z +2.1) | +0.691% (z +5.3) | +0.377% (z +2.5) | +0.504% (z +6.0) |

### Curve: DEAD moved alone, the others at the 2021-25 pooled choice (23 / 0 / 4 / 0.75), next week (proxy)

| DEAD | RB | WR | TE | All |
|---|---|---|---|---|
| 0 | +0.384% (z +2.9) | +0.652% (z +5.2) | +0.324% (z +2.2) | +0.505% (z +6.2) |
| 1.5 | +0.210% (z +2.2) | +0.356% (z +3.9) | +0.192% (z +1.8) | +0.280% (z +4.8) |
| 3 | +0.048% (z +0.8) | +0.111% (z +1.9) | +0.057% (z +0.8) | +0.082% (z +2.2) |
| 4.5 | -0.059% (z -1.7) | +0.014% (z +0.4) | -0.038% (z -1.0) | -0.018% (z -0.9) |
| 6 | -0.083% (z -3.6) | -0.065% (z -3.0) | -0.075% (z -2.9) | -0.072% (z -5.3) |

### Curve: SPAN moved alone, the others at the 2021-25 pooled choice (23 / 0 / 4 / 0.75), next week (proxy)

| SPAN | RB | WR | TE | All |
|---|---|---|---|---|
| 4 | +0.384% (z +2.9) | +0.652% (z +5.2) | +0.324% (z +2.2) | +0.505% (z +6.2) |
| 6 | +0.305% (z +3.0) | +0.552% (z +5.6) | +0.280% (z +2.4) | +0.424% (z +6.7) |
| 9 | +0.223% (z +3.3) | +0.453% (z +7.0) | +0.240% (z +3.2) | +0.342% (z +8.2) |
| 12 | +0.177% (z +3.9) | +0.364% (z +8.2) | +0.193% (z +3.8) | +0.274% (z +9.7) |
| 16 | +0.129% (z +4.4) | +0.271% (z +9.3) | +0.143% (z +4.4) | +0.203% (z +10.9) |

### Curve: MAX moved alone, the others at the 2021-25 pooled choice (23 / 0 / 4 / 0.75), next week (proxy)

| MAX | RB | WR | TE | All |
|---|---|---|---|---|
| 0 | -0.090% (z -2.7) | -0.149% (z -4.7) | -0.103% (z -2.7) | -0.122% (z -6.1) |
| 0.25 | +0.171% (z +4.8) | +0.323% (z +9.2) | +0.175% (z +4.5) | +0.248% (z +11.0) |
| 0.5 | +0.336% (z +4.1) | +0.583% (z +7.4) | +0.316% (z +3.5) | +0.456% (z +8.9) |
| 0.75 | +0.384% (z +2.9) | +0.652% (z +5.2) | +0.324% (z +2.2) | +0.505% (z +6.2) |
| 1 | +0.307% (z +1.7) | +0.530% (z +3.1) | +0.192% (z +1.0) | +0.394% (z +3.6) |

### Pick-right (scripts/pairwise.py; pairs of each week's top N by today's number; z clustered by week)

| Position | Candidate | Top-24 pairs | Top-36 pairs | Top-36 close calls (within 3) | 2026: top 24 | 2026: top 36 | 2026: close |
|---|---|---|---|---|---|---|---|
| RB | nested pooled | 59.73% → 59.84% (z +1.7, 27048) | 63.42% → 63.42% (z -0.1, 61740) | 55.46% → 55.46% (z -0.1, 26620) | 64.48% → 64.95% (z +2.2, 3588) | 65.15% → 65.24% (z +0.9, 8190) | 54.98% → 55.19% (z +0.9, 3365) |
| RB | nested per position | 59.73% → 59.76% (z +0.4, 27048) | 63.42% → 63.39% (z -0.8, 61740) | 55.46% → 55.38% (z -0.8, 26620) | 64.48% → 64.59% (z +1.2, 3588) | 65.15% → 65.20% (z +0.6, 8190) | 54.98% → 55.10% (z +0.6, 3365) |
| RB | no lean | 59.73% → 59.70% (z -0.5, 27048) | 63.42% → 63.43% (z +0.2, 61740) | 55.46% → 55.48% (z +0.2, 26620) | 64.48% → 64.59% (z +1.1, 3588) | 65.15% → 65.21% (z +1.5, 8190) | 54.98% → 55.13% (z +1.5, 3365) |
| WR | nested pooled | 58.31% → 58.53% (z +1.7, 27048) | 59.04% → 59.28% (z +2.7, 61740) | 54.70% → 55.08% (z +2.7, 37960) | 57.65% → 57.68% (z +0.1, 3588) | 61.34% → 61.43% (z +0.4, 8190) | 56.14% → 56.30% (z +0.4, 4606) |
| WR | nested per position | 58.31% → 58.54% (z +1.7, 27048) | 59.04% → 59.25% (z +2.5, 61740) | 54.70% → 55.04% (z +2.5, 37960) | 57.65% → 57.68% (z +0.1, 3588) | 61.34% → 61.43% (z +0.4, 8190) | 56.14% → 56.30% (z +0.4, 4606) |
| WR | no lean | 58.31% → 58.36% (z +0.6, 27048) | 59.04% → 59.09% (z +1.0, 61740) | 54.70% → 54.78% (z +1.0, 37960) | 57.65% → 57.76% (z +0.4, 3588) | 61.34% → 61.29% (z -0.2, 8190) | 56.14% → 56.06% (z -0.2, 4606) |
| TE | nested pooled | 61.40% → 61.39% (z -0.1, 27048) | 65.74% → 65.73% (z -0.1, 61740) | 57.50% → 57.49% (z -0.1, 31411) | 62.15% → 62.04% (z -0.3, 3588) | 64.64% → 64.60% (z -0.2, 8190) | 56.98% → 56.92% (z -0.2, 4410) |
| TE | nested per position | 61.40% → 61.42% (z +0.4, 27048) | 65.74% → 65.74% (z +0.0, 61740) | 57.50% → 57.50% (z +0.0, 31411) | 62.15% → 62.37% (z +1.5, 3588) | 64.64% → 64.68% (z +0.5, 8190) | 56.98% → 57.05% (z +0.5, 4410) |
| TE | no lean | 61.40% → 61.46% (z +1.0, 27048) | 65.74% → 65.75% (z +0.3, 61740) | 57.50% → 57.52% (z +0.3, 31411) | 62.15% → 62.29% (z +1.0, 3588) | 64.64% → 64.75% (z +1.4, 8190) | 56.98% → 57.19% (z +1.4, 4410) |

### Flat weight toward the Base model on every row with a line (diagnostic)

| Horizon | Candidate | RB | WR | TE | All | All: vs the horizon's 2021-25 choice |
|---|---|---|---|---|---|---|
| this | flat 0.1 | +0.028% (z +1.4) | +0.027% (z +1.2) | -0.008% (z -0.3) | +0.020% (z +1.5) | -0.036% (z -1.0) |
| this | flat 0.2 | +0.043% (z +1.3) | +0.086% (z +2.5) | -0.031% (z -0.8) | +0.049% (z +2.3) | -0.006% (z -0.2) |
| this | flat 0.3 | +0.041% (z +0.8) | +0.117% (z +2.3) | -0.068% (z -1.2) | +0.058% (z +1.8) | +0.002% (z +0.1) |
| this | flat 0.4 | +0.021% (z +0.3) | +0.121% (z +1.7) | -0.119% (z -1.5) | +0.043% (z +1.0) | -0.013% (z -0.5) |
| this | flat 0.5 | -0.019% (z -0.2) | +0.091% (z +1.0) | -0.188% (z -1.8) | +0.002% (z +0.0) | -0.053% (z -1.7) |
| this | 2021-25 choice 23 / 0 / 4 / 0.5 | +0.036% (z +0.7) | +0.133% (z +2.3) | -0.108% (z -1.5) | +0.056% (z +1.5) | +0.000% (z +0.0) |
| next | flat 0.1 | +0.074% (z +2.5) | +0.162% (z +5.6) | +0.082% (z +2.5) | +0.120% (z +6.6) | -0.388% (z -4.9) |
| next | flat 0.2 | +0.206% (z +4.3) | +0.416% (z +8.9) | +0.228% (z +4.5) | +0.316% (z +10.6) | -0.190% (z -2.9) |
| next | flat 0.3 | +0.311% (z +4.3) | +0.611% (z +8.6) | +0.336% (z +4.4) | +0.467% (z +10.3) | -0.039% (z -0.7) |
| next | flat 0.4 | +0.382% (z +3.9) | +0.744% (z +7.7) | +0.409% (z +3.9) | +0.569% (z +9.3) | +0.064% (z +1.4) |
| next | flat 0.5 | +0.419% (z +3.4) | +0.820% (z +6.7) | +0.446% (z +3.3) | +0.626% (z +8.0) | +0.121% (z +2.7) |
| next | 2021-25 choice 23 / 0 / 4 / 0.75 | +0.384% (z +2.9) | +0.652% (z +5.2) | +0.324% (z +2.2) | +0.505% (z +6.2) | +0.000% (z +0.0) |

### QB-change lean weight (WR, TE; line lean at today's set; flag only)

| Position | QB weight | All rows vs 0.5 | QB-change rows | 2026 QB-change rows | Nested choice by season |
|---|---|---|---|---|---|
| WR | 0 | -0.031% (z -1.2) | -0.361% (z -1.1) (n 1309) | -1.29% (z -1.8, n 223) | 2022: 0.5 2023: 0.5 2024: 0.5 2025: 0.25 2026: 0.25 |
| WR | 0.25 | -0.004% (z -0.3) | -0.024% (z -0.1) (n 1309) | -0.69% (z -1.8, n 223) |  |
| WR | 0.5 (today) | +0.000% (z +0.0) | +0.000% (z +0.0) (n 1309) | +0.00% (z +0.0, n 223) |  |
| WR | 0.75 | -0.023% (z -1.4) | -0.328% (z -1.5) (n 1309) | +0.43% (z +1.1, n 223) |  |
| WR | 1 | -0.069% (z -2.1) | -0.966% (z -2.3) (n 1309) | +0.69% (z +0.9, n 223) |  |
| WR | nested | -0.006% (z -0.7) | -0.039% (z -0.4) | | |
| TE | 0 | -0.057% (z -1.8) | -0.792% (z -1.7) (n 689) | -0.22% (z -0.2, n 108) | 2022: 1 2023: 1 2024: 0.5 2025: 0.75 2026: 1 |
| TE | 0.25 | -0.026% (z -1.5) | -0.365% (z -1.4) (n 689) | -0.28% (z -0.4, n 108) |  |
| TE | 0.5 (today) | +0.000% (z +0.0) | +0.000% (z +0.0) (n 689) | +0.00% (z +0.0, n 108) |  |
| TE | 0.75 | +0.017% (z +0.9) | +0.224% (z +0.9) (n 689) | +0.21% (z +0.3, n 108) |  |
| TE | 1 | +0.022% (z +0.6) | +0.274% (z +0.5) (n 689) | +0.31% (z +0.2, n 108) |  |
| TE | nested | +0.003% (z +0.1) | +0.002% (z +0.0) | | |
