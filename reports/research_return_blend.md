# Return men inside the Blend's training (16 Dec 2026)

Branch `claude/return-blend`. BACKLOG "Next up" row 3: the lasting fix for the WR return lean. Scripts:
`scripts/dev/retblend/` (`rb_measure.py`, `rb_parity.py`, `mutations.json`). Registry: `reports/registry/return_blend.jsonl`,
committed before any scoring (233b7f7). Rows rebuilt from raw data on own_model `FIELDS_VERSION` 16 (feature store and
matrices built locally, 2026 through Week 14); the Blend's members are the training branch's stored walk-forward
(`origin/blend-train` 0565752, read only). No Blend store was rebuilt, written or pushed.

## Verdict

| Position | Primary (registered) | Pooled | Seasons | 2026 | Returners 20+ | 2-SE path | Small-win path | Sound path | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| WR | `om_ret` as an input of the rank member, weight and shifts refitted, **return lean retired**, against today's served number with the lean | **+0.30% (z 5.0)** | 6 of 6 | +0.22% (z 1.1) | +1.11% (z 3.3) | fail (size: 0.30% < 0.5%) | **pass** (expected realised gain 0.15 x 0.30% = 0.045%) | **pass** | **Adopt on the owner's word; wired behind `blend_model.RANK_RET_POS`, off** |
| RB | a fitted add b x return points a game on this week's number, against today's served number | +0.09% (z 1.8) | 6 of 6 tied or won, but the gain is 2025-26 only | +0.32% (z 1.4) | **+0.02% (z 0.0)** | fail | fail (z < 2) | passes the three z bars, at a level effect | **Not wired.** The quick check's +0.19% (z 2.8) halves on rebuilt rows and nothing of it is on returners (40+ yards: -1.08%, z -0.9) |

What the WR result says:

1. **The rank member was the problem and one input fixes it.** A return point a game is worth +1.16 points in the rank
   member (0.84 at the first fit, 1.18 as of 2026 Week 14). The placebo (the same input shuffled across the rows of
   each week) fits +0.14 and scores exactly like switching the lean off (-0.27%, z -5.2).
2. **The lean can be retired with no loss.** With the member fixed, keeping the lean at 0.5 scores +0.28%, at 0.25
   +0.30%, without it +0.30%. On returners the lean now costs a little (+0.77% with it, +1.11% without).
3. **The rank weight comes back.** The learned weight fell from 0.47 (2023-24) to 0.17-0.20 (2025-26) because the new
   kickoff made returns worth more and the member could not see them. With the input it is 0.44-0.48 in 2025-26
   (0.150 -> 0.425 as of 2026 Week 14). That is why rows with no return history gain too (+0.27%, z 3.8): the member
   at today's weights gains +0.17% (z 3.8), the refitted weight the rest.
4. **The rank member's weak 2026 starter cells improve but one cell needs watching.** Its own gain on 2026 starters
   goes from -0.22% (z -0.9) to -0.05% (z -0.1); on the 2026 top 12 it goes from -0.09% to -0.64% (z -0.9) at the
   higher weight (constant-shift basis -0.73%, z -1.2). Against today's served number the top 12 is level (-0.04%).
5. **Midweek builds** (no fresh rank) lose the lean and nothing else changes there: level (+0.05%, z 0.6; returners
   +0.81%, z 1.0). The rank-free recipe still sits at 57% over for full-weight returners; `om_ret` as an L2/M1 column
   was level in `reports/research_league_points.md` 5.8 and is not reopened here.

## WR tables

Base = the number served today: the training branch's members, the rank member at its learned weight behind the
freshness gate, the median shift by level (`LEVEL_SHIFT_POS`, on since 16 Dec), then the line, QB-change and return
leans. Paired on identical rows, SEs clustered by team-game, seasons pooled equally (`rc_common.paired`).

```
rank member rebuilt vs stored: 11573 rows, max |difference| 7.11e-15; rows with a stored number but none rebuilt 0
ranked recipe rebuilt vs stored: 13331 rows, max |difference| 7.11e-15
constant-shift number rebuilt vs train_blend.stored_numbers: max |difference| 7.11e-15
numpy lean vs blend_model.lean on the base: max |difference| 0.00e+00
om_ret in the rank member: +1.161 points per return point a game on average (first +0.836, as of (2026, 14): +1.179); rank weight as of (2026, 14): 0.150 today, 0.425 with it; mean weight 2025-26 0.184 -> 0.462
placebo (om_ret shuffled within the week): slope +0.143, rank weight as of (2026, 14): 0.150
fitted add: b 0.396 to 0.790 on today's number; 0.096 to 0.598 on the primary's
```

### WR: every variant against the number served today (13331 rows)

| Variant | Pooled (z) | W/T | 2021 .. 2026 % | 2026 (z) | Returners 20+ (z) | Rows moved 0.5+ | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|
| control | +0.00% (z +0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (+0.0) | +0.00% (z +0.0) | 0 | fail | pass |
| lean_off | -0.25% (z -5.1) | 0/6 | -0.41 -0.14 -0.14 -0.23 -0.34 -0.22 | -0.22% (-1.6) | -2.02% (z -4.8) | 700 | fail | fail |
| r3m_ret (PRIMARY) | +0.30% (z +5.0) | 6/6 | +0.23 +0.47 +0.25 +0.25 +0.42 +0.22 | +0.22% (+1.1) | +1.11% (z +3.3) | 1278 | fail | pass |
| r3m_ret_lean | +0.28% (z +4.6) | 6/6 | +0.27 +0.29 +0.27 +0.24 +0.42 +0.22 | +0.22% (+1.0) | +0.77% (z +2.2) | 1502 | fail | pass |
| r3m_ret_lean25 | +0.30% (z +5.1) | 6/6 | +0.26 +0.39 +0.26 +0.25 +0.43 +0.24 | +0.24% (+1.2) | +1.00% (z +3.1) | 1289 | fail | pass |
| wt_ret | -0.01% (z -0.3) | 4/6 | -0.19 +0.17 -0.17 +0.10 +0.08 -0.08 | -0.08% (-0.7) | -0.04% (z -0.1) | 730 | fail | pass |
| recipe_add | +0.03% (z +0.4) | 4/6 | -0.25 +0.10 +0.10 +0.23 +0.30 -0.30 | -0.30% (-1.1) | +0.52% (z +1.0) | 1312 | fail | fail |
| r3m_ret_add | +0.27% (z +3.4) | 6/6 | +0.13 +0.33 +0.21 +0.32 +0.54 +0.14 | +0.14% (+0.5) | +0.86% (z +1.5) | 1884 | fail | pass |
| r3m_ret_w0 | +0.17% (z +3.8) | 6/6 | +0.09 +0.35 +0.19 +0.24 +0.10 +0.03 | +0.03% (+0.3) | +1.12% (z +3.4) | 697 | fail | pass |
| r3m_shuf | -0.27% (z -5.2) | 0/6 | -0.44 -0.17 -0.19 -0.22 -0.34 -0.23 | -0.23% (-1.7) | -2.03% (z -4.8) | 745 | fail | fail |
| rank_free | -0.64% (z -6.0) | 0/6 | -0.85 -0.91 -0.91 -0.65 -0.24 -0.29 | -0.29% (-1.8) | +0.55% (z +1.2) | 3693 | fail | fail |

### WR: views (gain against served today, z)

| Rows | n | lean_off | r3m_ret | r3m_ret_lean | r3m_ret_lean25 | wt_ret | recipe_add | r3m_ret_add | r3m_ret_w0 | r3m_shuf | rank_free |
|---|---|---|---|---|---|---|---|---|---|---|---|
| All rows | 13331 | -0.25% (z -5.1) | +0.30% (z +5.0) | +0.28% (z +4.6) | +0.30% (z +5.1) | -0.01% (z -0.3) | +0.03% (z +0.4) | +0.27% (z +3.4) | +0.17% (z +3.8) | -0.27% (z -5.2) | -0.64% (z -6.0) |
| Returners, 20+ return yards a game | 1763 | -2.02% (z -4.8) | +1.11% (z +3.3) | +0.77% (z +2.2) | +1.00% (z +3.1) | -0.04% (z -0.1) | +0.52% (z +1.0) | +0.86% (z +1.5) | +1.12% (z +3.4) | -2.03% (z -4.8) | +0.55% (z +1.2) |
| Returners, 40+ yards (full lean weight) | 847 | -2.68% (z -3.6) | +1.31% (z +2.2) | +0.67% (z +1.1) | +1.06% (z +1.9) | +0.37% (z +0.5) | +0.33% (z +0.4) | +0.73% (z +0.8) | +1.16% (z +2.0) | -2.64% (z -3.5) | +0.46% (z +0.6) |
| No return history | 8283 | +0.00% (z +0.0) | +0.27% (z +3.8) | +0.27% (z +3.8) | +0.27% (z +3.8) | +0.03% (z +1.6) | -0.00% (z -0.4) | +0.27% (z +3.8) | +0.10% (z +2.7) | -0.02% (z -1.0) | -0.79% (z -6.5) |
| Top 12 by projection | 1176 | -0.01% (z -0.2) | -0.04% (z -0.3) | -0.06% (z -0.5) | -0.04% (z -0.4) | -0.09% (z -1.4) | -0.08% (z -1.4) | -0.09% (z -0.7) | -0.08% (z -1.1) | -0.03% (z -0.4) | -0.37% (z -1.7) |
| Starters (top 24) | 2352 | -0.06% (z -1.0) | +0.07% (z +0.8) | +0.08% (z +0.9) | +0.08% (z +0.9) | -0.03% (z -0.5) | +0.11% (z +1.7) | +0.11% (z +1.1) | -0.04% (z -0.7) | -0.09% (z -1.5) | -0.46% (z -2.7) |
| Outside the top 24 | 10979 | -0.32% (z -5.1) | +0.40% (z +5.2) | +0.37% (z +4.7) | +0.39% (z +5.2) | -0.01% (z -0.2) | -0.01% (z -0.1) | +0.34% (z +3.3) | +0.25% (z +4.3) | -0.33% (z -5.1) | -0.71% (z -5.4) |
| Returner and a starter (top 24) | 74 | -2.21% | -0.08% | +0.18% | +0.23% | +0.60% | +1.98% | +0.35% | +0.36% | -2.50% | +1.00% |
| Fresh weekly rank (Sat-Mon builds) | 11573 | -0.29% (z -5.5) | +0.34% (z +5.0) | +0.33% (z +4.7) | +0.34% (z +5.1) | -0.03% (z -0.5) | +0.04% (z +0.6) | +0.30% (z +3.3) | +0.18% (z +3.8) | -0.32% (z -5.5) | -0.75% (z -6.1) |
| No fresh rank (midweek builds) | 1758 | +0.05% (z +0.6) | +0.05% (z +0.6) | +0.00% (z +0.0) | +0.02% (z +0.4) | +0.05% (z +0.6) | -0.15% (z -0.6) | +0.10% (z +1.0) | +0.05% (z +0.6) | +0.05% (z +0.6) | +0.05% (z +0.6) |
| Fresh rank, returners | 1530 | -2.42% (z -5.2) | +1.15% (z +3.2) | +0.88% (z +2.1) | +1.09% (z +3.0) | -0.17% (z -0.4) | +0.62% (z +1.2) | +0.80% (z +1.3) | +1.16% (z +3.3) | -2.42% (z -5.2) | +0.50% (z +1.0) |
| No fresh rank, returners | 233 | +0.81% (z +1.0) | +0.81% (z +1.0) | +0.00% (z +0.0) | +0.37% (z +0.8) | +0.81% (z +1.0) | -0.56% (z -0.3) | +1.22% (z +1.4) | +0.81% (z +1.0) | +0.81% (z +1.0) | +0.81% (z +1.0) |
| 2025-26, fresh rank | 3534 | -0.30% (z -2.8) | +0.37% (z +2.4) | +0.36% (z +2.3) | +0.38% (z +2.5) | +0.01% (z +0.1) | +0.08% (z +0.4) | +0.39% (z +2.0) | +0.08% (z +1.1) | -0.31% (z -2.9) | -0.29% (z -2.1) |
| 2026 starters (top 24) | 312 | -0.28% (z -1.5) | -0.11% (z -0.4) | -0.01% (z -0.0) | -0.05% (z -0.2) | +0.02% (z +0.1) | +0.43% (z +1.7) | +0.09% (z +0.2) | -0.01% (z -0.1) | -0.36% (z -1.8) | -0.06% (z -0.3) |
| Event: qb_change | 1244 | +0.00% (z +0.0) | +0.63% (z +3.0) | +0.64% (z +3.0) | +0.64% (z +3.0) | +0.23% (z +1.7) | +0.16% (z +0.6) | +0.54% (z +1.9) | +0.54% (z +2.9) | -0.03% (z -0.6) | -0.33% (z -1.3) |
| Event: teammate_out | 3837 | -0.37% (z -4.0) | +0.27% (z +2.2) | +0.30% (z +2.3) | +0.28% (z +2.3) | -0.10% (z -1.0) | +0.34% (z +2.3) | +0.40% (z +2.5) | +0.25% (z +2.9) | -0.42% (z -4.3) | -0.40% (z -1.9) |
| Event: returner | 1777 | +0.03% (z +0.2) | +0.87% (z +2.7) | +0.71% (z +2.2) | +0.81% (z +2.5) | +0.03% (z +0.2) | -0.47% (z -2.1) | +0.54% (z +1.5) | +0.41% (z +2.8) | +0.00% (z +0.0) | -1.77% (z -3.9) |
| Event: new_team | 743 | -0.33% (z -1.7) | +0.76% (z +2.2) | +0.89% (z +2.5) | +0.83% (z +2.4) | -0.31% (z -1.5) | +0.04% (z +0.1) | +0.71% (z +1.7) | +0.37% (z +1.8) | -0.39% (z -2.1) | -1.94% (z -3.5) |

### WR: share of rows scoring over the number, by return points a game

| Return points a game | control | lean_off | r3m_ret | r3m_ret_lean | r3m_ret_lean25 | wt_ret | recipe_add | r3m_ret_add | r3m_ret_w0 | r3m_shuf | rank_free | Base model |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 46.7% | 46.7% | 47.5% | 47.5% | 47.5% | 47.0% | 46.7% | 47.5% | 47.4% | 46.7% | 47.2% | 45.8% |
| 0-1 | 49.7% | 49.8% | 49.8% | 49.7% | 49.7% | 50.1% | 48.6% | 49.1% | 49.5% | 49.8% | 49.1% | 48.6% |
| 1-2.67 | 55.4% | 57.6% | 53.3% | 52.1% | 52.9% | 56.7% | 50.4% | 50.4% | 53.5% | 57.3% | 54.3% | 50.3% |
| 2.67+ | 56.3% | 63.5% | 53.1% | 51.7% | 52.7% | 57.1% | 49.0% | 48.6% | 54.2% | 63.3% | 56.1% | 48.8% |

### WR: the rank member's own gain (each ranked recipe against the rank-free recipe, return lean off)

| Rows | today's member, lean off | today's member, lean on both sides | r3m_ret |
|---|---|---|---|
| All rows | +0.39% (z +3.7) | +0.55% (z +5.7) | +0.94% (z +7.4) |
| Returners, 20+ return yards a game | -2.59% (z -5.2) | -1.00% (z -3.2) | +0.57% (z +1.3) |
| Top 12 by projection | +0.36% (z +1.7) | +0.37% (z +1.7) | +0.33% (z +1.2) |
| Starters (top 24) | +0.40% (z +2.5) | +0.44% (z +2.7) | +0.53% (z +2.5) |
| 2025-26, fresh rank | -0.01% (z -0.1) | +0.20% (z +1.8) | +0.66% (z +2.7) |
| 2026 starters (top 24) | -0.22% (z -0.9) | -0.08% (z -0.4) | -0.05% (z -0.1) |
| 2026 | +0.07% (z +0.4) | +0.20% (z +1.4) | +0.51% (z +1.6) |
| 2026 top 12 | -0.09% (z -0.3) | -0.08% (z -0.3) | -0.64% (z -0.9) |
| 2025 | -0.10% (z -0.6) | +0.16% (z +1.1) | +0.66% (z +2.3) |

### WR: rank weight by season (mean of the weekly weights)

| Season | today | with om_ret in the member |
|---|---|---|
| 2021 | 0.400 | 0.412 |
| 2022 | 0.435 | 0.500 |
| 2023 | 0.471 | 0.500 |
| 2024 | 0.474 | 0.500 |
| 2025 | 0.199 | 0.475 |
| 2026 | 0.165 | 0.444 |

Primary vs served today: 1278 rows by more than 0.5, 202 by more than 1; largest +2.20 / -4.53; mean -0.002

### WR: the member change with the return lean off on both sides

| Rows | r3m_ret vs lean_off | wt_ret vs lean_off |
|---|---|---|
| All rows | +0.55% (z +6.8), n 13331 | +0.23% (z +5.1) |
| Returners, 20+ return yards a game | +3.07% (z +5.3), n 1763 | +1.94% (z +4.9) |
| Returners, 40+ yards (full lean weight) | +3.88% (z +3.9), n 847 | +2.97% (z +3.9) |
| No return history | +0.27% (z +3.8), n 8283 | +0.03% (z +1.6) |
| Top 12 by projection | -0.03% (z -0.2), n 1176 | -0.08% (z -1.6) |
| Starters (top 24) | +0.13% (z +1.2), n 2352 | +0.03% (z +0.8) |
| Outside the top 24 | +0.72% (z +6.9), n 10979 | +0.31% (z +5.1) |
| Returner and a starter (top 24) | +2.08%, n 74 | +2.74% |
| Fresh weekly rank (Sat-Mon builds) | +0.63% (z +6.9), n 11573 | +0.27% (z +5.1) |
| No fresh rank (midweek builds) | +0.00% (z +0.0), n 1758 | +0.00% (z +0.0) |
| Fresh rank, returners | +3.49% (z +5.4), n 1530 | +2.20% (z +4.9) |
| No fresh rank, returners | +0.00% (z +0.0), n 233 | +0.00% (z +0.0) |
| 2025-26, fresh rank | +0.67% (z +3.4), n 3534 | +0.31% (z +3.5) |

### WR: the same run on the constant median shift (the recipe before 16 Dec)

| Variant | Pooled (z) | W/T | 2021 .. 2026 % | 2026 (z) | Returners 20+ (z) | Rows moved 0.5+ | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|
| lean_off | -0.26% (z -5.4) | 0/6 | -0.39 -0.20 -0.15 -0.24 -0.36 -0.24 | -0.24% (-1.7) | -2.14% (z -5.0) | 706 | fail | fail |
| r3m_ret (PRIMARY) | +0.39% (z +5.8) | 6/6 | +0.24 +0.52 +0.27 +0.52 +0.45 +0.33 | +0.33% (+1.4) | +1.15% (z +3.2) | 1483 | fail | pass |
| r3m_ret_lean | +0.36% (z +5.4) | 6/6 | +0.30 +0.33 +0.29 +0.50 +0.43 +0.33 | +0.33% (+1.4) | +0.79% (z +2.1) | 1681 | fail | pass |
| r3m_ret_w0 | +0.26% (z +5.6) | 6/6 | +0.21 +0.40 +0.21 +0.49 +0.14 +0.11 | +0.11% (+1.0) | +1.16% (z +3.4) | 682 | fail | pass |
| rank_free | -0.55% (z -5.3) | 0/6 | -0.69 -0.76 -0.97 -0.44 -0.24 -0.19 | -0.19% (-1.2) | +0.56% (z +1.2) | 3571 | fail | fail |

## RB tables

Return points a game from own_model's rebuilt rows (`om_ret` is a row field at RB, not a model input and not a store
column). Base = today's served number (the stack with the rank member, the shift, the line lean).

```
RB rows 7876; with a return history 3344; returners 20+ 919
fitted add: b 0.105 to 0.467; as of (2026, 14): 0.276
```

### RB: every variant against the number served today (7876 rows)

| Variant | Pooled (z) | W/T | 2021 .. 2026 % | 2026 (z) | Returners 20+ (z) | Rows moved 0.5+ | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|
| control | +0.00% (z +0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (+0.0) | +0.00% (z +0.0) | 0 | fail | pass |
| rb_ret_add (PRIMARY) | +0.09% (z +1.8) | 6/6 | -0.05 -0.07 -0.02 +0.01 +0.31 +0.32 | +0.32% (+1.4) | +0.02% (z +0.0) | 279 | fail | pass |
| rb_ret_add_half | +0.06% (z +2.6) | 6/6 | -0.02 -0.02 -0.01 +0.01 +0.19 +0.21 | +0.21% (+1.8) | +0.16% (z +0.8) | 32 | fail | pass |
| rb_ret_add_capped | +0.09% (z +1.9) | 6/6 | -0.03 -0.06 -0.02 +0.01 +0.31 +0.33 | +0.33% (+1.6) | +0.06% (z +0.2) | 279 | fail | pass |

### RB: views (gain against served today, z)

| Rows | n | rb_ret_add | rb_ret_add_half | rb_ret_add_capped |
|---|---|---|---|---|
| All rows | 7876 | +0.09% (z +1.8) | +0.06% (z +2.6) | +0.09% (z +1.9) |
| Returners, 20+ return yards a game | 919 | +0.02% (z +0.0) | +0.16% (z +0.8) | +0.06% (z +0.2) |
| Returners, 40+ yards (full lean weight) | 210 | -1.08% (z -0.9) | -0.08% (z -0.1) | -0.97% (z -0.8) |
| No return history | 4532 | +0.00% (z +1.0) | +0.00% (z +1.0) | +0.00% (z +1.0) |
| Top 12 by projection | 1176 | +0.02% (z +1.0) | +0.01% (z +1.0) | +0.02% (z +1.0) |
| Starters (top 12) | 1176 | +0.02% (z +1.0) | +0.01% (z +1.0) | +0.02% (z +1.0) |
| Outside the top 12 | 6700 | +0.11% (z +1.7) | +0.08% (z +2.5) | +0.11% (z +1.8) |
| Returner and a starter (top 12) | 16 | -0.42% | -0.21% | -0.42% |
| Fresh weekly rank (Sat-Mon builds) | 7856 | +0.09% (z +1.8) | +0.06% (z +2.6) | +0.09% (z +2.0) |
| No fresh rank (midweek builds) | 20 | -0.46% | -0.23% | -0.46% |
| Fresh rank, returners | 917 | +0.03% (z +0.1) | +0.17% (z +0.8) | +0.08% (z +0.2) |
| No fresh rank, returners | 2 | -8.54% | -4.27% | -8.54% |
| 2025-26, fresh rank | 2352 | +0.32% (z +2.5) | +0.20% (z +3.2) | +0.32% (z +2.7) |
| 2026 starters (top 12) | 156 | +0.14% (z +1.5) | +0.07% (z +1.5) | +0.14% (z +1.5) |
| Event: qb_change | 812 | +0.33% (z +1.6) | +0.23% (z +2.2) | +0.36% (z +1.9) |
| Event: teammate_out | 2246 | +0.12% (z +1.1) | +0.08% (z +1.6) | +0.12% (z +1.1) |
| Event: returner | 965 | -0.17% (z -0.7) | -0.07% (z -0.5) | -0.18% (z -0.7) |
| Event: new_team | 409 | +0.35% (z +1.5) | +0.18% (z +1.5) | +0.36% (z +1.6) |

### RB: share of rows scoring over the number, by return points a game

| Return points a game | control | rb_ret_add | rb_ret_add_half | rb_ret_add_capped | Base model |
|---|---|---|---|---|---|
| 0 | 46.9% | 46.9% | 46.9% | 46.9% | 46.0% |
| 0-1 | 49.6% | 48.9% | 49.3% | 48.9% | 48.5% |
| 1-2.67 | 55.1% | 52.7% | 53.7% | 52.7% | 51.1% |
| 2.67+ | 57.1% | 47.6% | 51.4% | 48.1% | 48.6% |

The add closes the calibration gap (57% over -> 48% for 40+ yard returners) without reducing the error on them: the
RB miss on returners is spread, not level. Every season before 2025 is level or slightly negative.

## Registry

One primary a position, registered before scoring. Three WR diagnostics were added after the first run and are
marked POST HOC in their spec; none can adopt.

| Idea | Variant | Role | Spec | Registered | Result |
|---|---|---|---|---|---|
| wr_return_in_training | r3m_ret | primary | WR. The rank member R3m gains one input, the Base model's om_ret (return points a game, earlier games only; the matrix's legacy block, already in the store), same LAD-ridge (lambda 3), same rows; the rank weight (train_blend.rank_weight) and both shifts refitted walk-forward on the new series; L2, M1 and the champion untouched. Served WITHOUT the return lean (RET_LEAN_POS = ()), against today's served number WITH it. Passes if a path of CLAUDE.md 'How a change is adopted' holds (targeted rows: returners, 20+ return yards a game). | 2026-12-16T11:43:48 | {"n":13331,"pooled_pct":0.003045294895755271,"returners_pct":0.011109238685173047,"returners_z":3.2967100353861114,"sound":true,"two_se":false,"won_or_tied":6,"z":4.994801229946088,"z_2026":1.0821230076066943} |
| wr_return_in_training | lean_off | diagnostic | Today's recipe with the return lean off (what retiring it costs with no fix). | 2026-12-16T11:43:48 | {"n":13331,"pooled_pct":-0.0024546418977778933,"returners_pct":-0.020228960519547392,"returners_z":-4.804033053431923,"sound":false,"two_se":false,"won_or_tied":0,"z":-5.127774925112472,"z_2026":-1.5735254728180954} |
| wr_return_in_training | r3m_ret_lean | diagnostic | The primary's recipe with the return lean kept at 0.5. | 2026-12-16T11:43:48 | {"n":13331,"pooled_pct":0.002828078770838734,"returners_pct":0.0077146171194112136,"returners_z":2.152252468856739,"sound":true,"two_se":false,"won_or_tied":6,"z":4.612529807729213,"z_2026":1.043736083994495} |
| wr_return_in_training | r3m_ret_lean25 | diagnostic | The primary's recipe with the return lean at 0.25. | 2026-12-16T11:43:48 | {"n":13331,"pooled_pct":0.0030159943272737555,"returners_pct":0.010025797319136472,"returners_z":3.08881767734571,"sound":true,"two_se":false,"won_or_tied":6,"z":5.069532554811336,"z_2026":1.1563674373418438} |
| wr_return_in_training | wt_ret | diagnostic | No member change: the rank member's weight tapers with return history, w x (1 - clip(om_ret / 2.67, 0, 1)); shifts refitted; return lean off. | 2026-12-16T11:43:48 | {"n":13331,"pooled_pct":-0.00014509823213199104,"returners_pct":-0.0004330543229092159,"returners_z":-0.10143272627818736,"sound":true,"two_se":false,"won_or_tied":4,"z":-0.2926990930906337,"z_2026":-0.7160103658533942} |
| wr_return_in_training | recipe_add | diagnostic | No member change: today's unleaned number + b x om_ret, b the walk-forward LAD slope of its miss on om_ret (0 until 400 earlier rows with a return history); return lean off. | 2026-12-16T11:43:48 | {"n":13331,"pooled_pct":0.0002524120555677496,"returners_pct":0.005207318780043497,"returners_z":0.9840819596258505,"sound":false,"two_se":false,"won_or_tied":4,"z":0.3519506585597977,"z_2026":-1.07253113631535} |
| wr_return_in_training | r3m_ret_add | diagnostic | The primary plus recipe_add's fitted add on its own unleaned number. | 2026-12-16T11:43:48 | {"n":13331,"pooled_pct":0.0027462222889979796,"returners_pct":0.008571148620145606,"returners_z":1.5298444346339597,"sound":true,"two_se":false,"won_or_tied":6,"z":3.4330969757731458,"z_2026":0.5052885110863516} |
| rb_return_in_training | rb_ret_add | primary | RB. This week's unleaned served number + b x return points a game (own_model's om_ret row field, earlier games only), b the walk-forward LAD slope of the number's miss on it (0 until 400 earlier rows with a return history), fitted in the training job as a recipe term; then the line lean as today. Against today's served number. Targeted rows: returners, 20+ return yards a game; new-team rows watched. | 2026-12-16T11:43:48 | {"n":7876,"pooled_pct":0.0008794949843265445,"returners_pct":0.00015733194623217725,"returners_z":0.03839701484042902,"sound":true,"two_se":false,"won_or_tied":6,"z":1.7585112046790212,"z_2026":1.397063112721736} |
| rb_return_in_training | rb_ret_add_half | diagnostic | The primary at half the fitted slope. | 2026-12-16T11:43:48 | {"n":7876,"pooled_pct":0.000637350824114914,"returners_pct":0.0015856408712175843,"returners_z":0.7748865926399705,"sound":true,"two_se":false,"won_or_tied":6,"z":2.5589464289957355,"z_2026":1.8440417412431553} |
| rb_return_in_training | rb_ret_add_capped | diagnostic | The primary with the add capped at 1 point a row. | 2026-12-16T11:43:48 | {"n":7876,"pooled_pct":0.0009216934465573322,"returners_pct":0.0006010536205188923,"returners_z":0.1535321889881271,"sound":true,"two_se":false,"won_or_tied":6,"z":1.9435134227294948,"z_2026":1.560533034308936} |
| wr_return_in_training | r3m_ret_w0 | diagnostic | POST HOC (registered after the first run showed the rank weight rising from 0.15 to 0.43): the primary's member at today's rank weights, return lean off: the member change without the weight change. | 2026-12-16T11:57:59 | {"n":13331,"pooled_pct":0.0016745658152065512,"returners_pct":0.01116691379428773,"returners_z":3.4033373120143944,"sound":true,"two_se":false,"won_or_tied":6,"z":3.80958769376938,"z_2026":0.3035362583301652} |
| wr_return_in_training | r3m_shuf | diagnostic | POST HOC placebo: the primary with om_ret shuffled across the rows of each week (seed 0) before the fit and the scoring; weight and shifts refitted; return lean off. | 2026-12-16T11:57:59 | {"n":13331,"pooled_pct":-0.0026574225908315065,"returners_pct":-0.020260104693781974,"returners_z":-4.829459677433398,"sound":false,"two_se":false,"won_or_tied":0,"z":-5.191234150469296,"z_2026":-1.6785711874676355} |
| wr_return_in_training | rank_free | diagnostic | POST HOC reference: the rank-free recipe on every row (no rank member), return lean off; the rank member's own gain is each ranked variant against it. | 2026-12-16T11:57:59 | {"n":13331,"pooled_pct":-0.00640614925381111,"returners_pct":0.0054806369296790235,"returners_z":1.1870303013858634,"sound":false,"two_se":false,"won_or_tied":0,"z":-6.009408652139851,"z_2026":-1.8117644021453982} |

## What is wired (off)

- `scripts/blend_model.py`: `RANK_RET_POS = ()` (off), `RANK_RET_COL = "om_ret"`, `rank_extra(pos)`. The scorer
  (`rank_basis`) reads a rank member's own `"extra"` list, so an export without it scores exactly as today whatever
  the switch says. `Blend.rank_reads_returns()`: an export whose rank member reads `om_ret` serves **no return lean**
  (`lean_weight_for(..., ret=False)`); the line and QB-change leans stay. So the lean retires by itself with the
  first export that carries the input, and comes back if an older export is served. `input_tag` records
  `rank_extra` only when on; `wf_input_problem` refuses a walk-forward file or week of the other design.
- `scripts/train_blend.py`: `fit_r3m` adds the position's extra inputs from the matrix's legacy block and records
  them as the member's `"extra"`.
- `scripts/dev/wrrank/backfill.py --replace`: refits R3m and R3 for every week in order and tags the weeks and the file.
- Tests (`tests/test_ret_lean.py`, already in `board.yml`'s list): off by default and the tag unchanged; an export
  without the input scores as before under either switch; a member with it reads the returns (missing: the fill; no
  scrape: no number); the lean retires only for such an export; a file or week of the other design is refused;
  `fit_r3m` off = the rank alone, on = `om_ret` added, another position's switch changes nothing, same answer every
  run. 16 deliberate breaks, 16 caught (`python3 scripts/dev/mutate.py scripts/dev/retblend/mutations.json`; 4 are the
  review's, on the drift guard).
- **Off = identical to today:** `backfill.py --replace` with the switch off rewrites WR's walk-forward file
  byte-identical to the training branch's; the export fitted with the switch off has no `extra`.
- **On = the measured form:** with the switch patched on, the backfill's R3m and R3 (the training job's own
  `fit_r3m`, `rank_weight`, `recipes` and `blend_model.score_rank`) equal the measurement on all 11,573 and
  13,331 rows (largest difference 1e-14). An export fitted as of 2026 Week 15 on that file (LightGBM in a scratch
  install) loads through `blend_model.load`; champion, L2, M1, the later-weeks and the unranked recipes are identical
  to the switch-off export; only R3m (8 inputs) and the ranked recipe differ (rank weight 0.175 -> 0.45, shift
  -0.288 -> -0.149). The three biggest returners of Week 14: rank member 1.7, 2.9, 1.4 today; 9.5, 9.5, 6.8 with it.

## What a blend-train push would contain

Nothing was pushed. No `FIELDS_VERSION` change, no store column change (`om_ret` is already in WR's legacy block and
on every live WR row), no feature store, label, champion, RB or TE file. In order:

1. Code on main with `RANK_RET_POS = ("WR",)` (the owner's word). Until step 4 the weekly training job refuses WR's
   file ("its rank member was fitted with the extra inputs []") and the live build keeps today's export and the lean.
2. `python scripts/dev/wrrank/backfill.py WR --root .cache/blend/mat --wf-dir .cache/blend/wf --replace` (98 weeks,
   about 90 seconds): rewrites **`wf/WR.json.gz`**: the R3m and R3 series, each week's `rank_weight` and
   `inputs.rank_extra`, the file's `inputs.rank_extra`. L2, M1, E4 and the champion's series are untouched.
3. `train_blend.py current SEASON WEEK --root .cache/blend/mat`: **`models/blend_WR/R3m.json`** and
   **`models/blend_WR/export.json`** change; `L2.json`, `M1.json`, `champ.json` do not.
4. Push those three files (and `last_run.json`) to `blend-train`.

## Before switching on (open)

- **A live replay** (independent review, 16 Dec): done for a midweek build, the owner's board. Today's Week 15 cache,
  frozen clock Wed 16 Dec 14:45 SAST, network blocked, a scratch export fitted as of Week 15, switch off against on:
  no fallback, no new warning, WR's column guard reads `om_ret` and passes on this week's and next week's rows (19
  columns checked against 18). The rank gate is closed midweek, so all 214 WR rows take the rank-free recipe and only
  the lean goes: 19 of 77 ledger WRs change, every one with a return history, largest +0.7 and -0.5; `median_raw`,
  RB, TE and every other position identical; lineup and suggestions identical. **Not replayed live: a Saturday to
  Monday build (fresh rank) and the other 11 boards**; the fresh-rank numbers are the walk-forward rows above.
- **`om_ret` is in the drift guard** (review fix): an export whose rank member reads it carries its column profile
  always and lists it in the influence scan (`train_blend.rank_member_extra`, `col_values`, `influence`,
  `influential`; `tests.test_ret_lean.RankReturnsGuard`). In the Week 15 export it is the second most influential
  column of this week's recipe (0.87 points; the rank 7.1). A live week without it, or with it stuck at 0, trips the
  guard and WR falls back to the Base model. An export fitted with the switch off is byte-identical to before.
- **2026 top 12 against the number served today: -0.59% (z -1.4, 156 rows)** (review). It is all the higher rank
  weight (the member at today's weights: -0.02%); 2025's top 12 is the mirror, +0.60% (z 1.4), 2025-26 together
  -0.02%. Not a bar of the sound path, but it is the rank member's own watch cell, made larger.
- **2026 top 12** at the higher rank weight (-0.64%, z -0.9 for the rank member's own gain): the rank member's
  4-week check (drop it if 2026 falls below z -1) should be read on this recipe once it is on.
- **The weight sits at its 0.5 cap in 2022-24** (`RANK_WEIGHT["WR"]["max"]`): a higher cap is a separate research line.
- **Largest single move -4.53 points** (1,278 rows move by more than 0.5, 202 by more than 1; mean -0.002).
- Next week's and later weeks' numbers are unchanged (the rank member is this week's only).

## Tried and dropped

| Idea | Result | Why dropped |
|---|---|---|
| Retire the lean with no fix (`lean_off`) | -0.25% (z -5.1), returners -2.02% | The lean is needed while the member lacks the input |
| Keep the lean on top of the fixed member (`r3m_ret_lean`, `r3m_ret_lean25`) | +0.28% / +0.30% | Adds nothing; costs on returners |
| Taper the rank weight with return history, no member change (`wt_ret`) | -0.01% (z -0.3) | Equal to today's lean, not better |
| A fitted add on today's number (`recipe_add`) | +0.03% (z 0.4), 2026 -0.30% (z -1.1) | Fails the sound path; over-corrects (49% over) |
| The fitted add on top of the primary (`r3m_ret_add`) | +0.27% (z 3.4) | No better than the primary alone |
| RB: fitted add (`rb_ret_add`), half slope, capped at 1 point | +0.09% (z 1.8), +0.06% (z 2.6), +0.09% (z 1.9); returners +0.02% to +0.16% | Not return-specific; the gain is 2025-26 only. A real RB form would also need `om_ret` as an RB store column (a `FIELDS_VERSION`/store change), not done |
| RB: `om_ret` in RB's rank member | not run | RB's Base model is short on returners too and the stack would need its own rebuild tool (`scripts/dev/blendrb/rebuild_rb.py`) |
| `om_ret` as an L2/M1 column | not rerun | Level in `reports/research_league_points.md` 5.8 |

## Method and limits

- The script's own rebuild of the stored design matches the training branch's series (rank member, ranked recipe,
  constant-shift number: largest difference 7e-15), the numpy lean equals `blend_model.lean` (0.0), and the control
  scores exactly 0 (asserted).
- L2, M1 and the champion's walk-forward numbers are the training branch's (fitted on its own FV16 rows), not
  refitted on this rebuild; return points, ranks, labels and lines are from the rebuild. `om_ret` is point-in-time
  (`reports/return_lean_full_check.md`: 0 of 12,026 rows closer to a version that includes the game).
- "No fresh rank" rows stand in for midweek builds: in history every row has the Friday scrape's age at its game.
- The first WR run was made with `--no-record`; the recorded run is the same code and data and the same numbers.
- Reproduce: `python3 scripts/dev/train_weekly.py run --season 2026 --week 14 --steps store,matrices` in a private
  tree holding the training branch's stores, then `RC_MAT=.cache/blend/mat RC_WF=.cache/blend/wf LEDGER_DIR=<ledger>
  python3 scripts/dev/retblend/rb_measure.py run WR|RB [--const-shift]` and `rb_parity.py SCRATCH`.
