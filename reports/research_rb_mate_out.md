# RB with a key teammate out (18 Dec 2026)

Owner, 18 Dec 2026: picked "RB with key mate out" from the Fable option card (gap hunt row 4, `reports/research_gap_hunt.md`).

Code: `scripts/research_rb_mate_out.py` (`frame | splits | cause | register | score`). Registry:
`reports/registry/research_rb_mate_out.jsonl` (registered and committed before scoring). Wiring, **off**:
`blend_model.MATE_OUT_POS = ()`, `blend_model.mate_out_lift`, `train_blend.mate_out_g`; tests `tests/test_mate_out_lift.py`.

## Verdict

**Leave it off.** The registered fix is level: +0.01% (z 0.2). It passes only the sound-and-not-harmful path, centres
the rows (52.9% to 51.0% above our number) and does nothing for accuracy; among each week's top 24 it is slightly
negative (-0.12%, z -0.2). The gap itself is smaller on today's main than the gap hunt measured: the high-line lift
and triggered recency, both merged since, already closed about half of it.

## Result (rolling origin 2021-26, today's served RB number, 7,876 rows)

| Variant | Rows lifted | Pooled | W/T | 2021 .. 2026 % | 2026 | Targeted rows (top 48) | Above our number, targeted | Top 24 with the event | Above, top 24 | Latest g | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| rb_back_out (primary) | 1405 | +0.010% (z 0.18) | 6/6 | +0.01 -0.10 +0.08 +0.08 -0.05 +0.01 | z 0.11 | +0.13% (z 0.42, n 800) | 52.9% -> 51.0% | -0.12% (z -0.21, n 321) | 53.0% -> 50.5% | +0.049 | sound |
| rb_om_flag | 2246 | +0.010% (z 0.13) | 6/6 | -0.03 -0.04 +0.01 -0.10 +0.05 +0.15 | z 1.07 | +0.09% (z 0.38, n 1321) | 52.3% -> 49.4% | -0.01% (z -0.02, n 630) | 54.0% -> 50.3% | +0.055 | fail (not adopted: pooled gain not above 2 SE (z 0.13)) |
| rb_key_out | 2047 | -0.030% (z -0.58) | 4/6 | +0.04 -0.10 -0.07 -0.04 -0.02 +0.01 | z 1.34 | -0.15% (z -0.63, n 1154) | 51.0% -> 52.3% | -0.12% (z -0.34, n 556) | 50.5% -> 51.4% | +0.011 | fail (not adopted: pooled gain not above 2 SE (z -0.58)) |
| rb_back_out_first | 162 | +0.000% (z 0.11) | 6/6 | +0.00 +0.00 -0.01 -0.01 +0.00 +0.02 | z 0.45 | -0.36% (z -0.44, n 99) | 50.5% -> 50.5% | -0.15% (z -0.11, n 46) | 52.2% -> 52.2% | +0.069 | fail (not adopted: pooled gain not above 2 SE (z 0.11)) |
| rb_back_out_window | 412 | +0.000% (z 0.07) | 6/6 | +0.01 -0.08 -0.06 +0.21 +0.02 -0.08 | z -0.52 | +0.43% (z 0.28, n 225) | 56.4% -> 50.2% | +1.32% (z 0.53, n 103) | 59.2% -> 54.4% | +0.121 | fail (not adopted: pooled gain not above 2 SE (z 0.07); worse on 2026 (-0.0037)) |
| rb_back_out_lead | 440 | -0.030% (z -0.46) | 5/6 | +0.00 -0.26 +0.19 +0.02 -0.08 -0.01 | z -0.06 | -0.42% (z -0.55, n 426) | 54.7% -> 50.9% | -1.20% (z -1.17, n 278) | 54.0% -> 50.0% | +0.076 | fail (not adopted: pooled gain not above 2 SE (z -0.46); worse on 2026 (-0.0003)) |
| rb_rec_out | 925 | -0.050% (z -0.79) | 3/6 | +0.17 -0.20 +0.24 -0.08 -0.29 -0.15 | z -1.7 | -0.59% (z -0.76, n 516) | 48.8% -> 53.7% | -0.60% (z -0.55, n 293) | 48.5% -> 54.3% | -0.030 | fail (not adopted: 2026 worse beyond noise (z -1.7)) |

- **Primary: rb_back_out.** Pooled +0.010% (z 0.18); 6/6 seasons by `protocol`'s win-or-tie count (two are
  slightly negative, inside its tie band, and two are +0.01%); 2026 +0.01% (z 0.11); targeted rows +0.13% (z 0.42, n 800); top 24 with the event -0.12%
  (z -0.21, n 321); beat rate 52.9% to 51.0% (top 24: 53.0% to 50.5%). `protocol.verdict`: sound path, not 2-SE,
  not small win. Expected realised gain 0.002%.
- The gap hunt's own form on today's number (`rb_om_flag`): +0.01% (z 0.13); it was +0.06% (z 1.12) on the
  16 Dec frame. The rows the lift is aimed at have mostly been handled since.
- No variant reaches z 1 pooled. The narrow ones (first game, the first three games, lead backs) centre their rows
  and gain nothing: too few rows a season (first game: 17 to 27 a season depending on the definition, about 11 in the top
  48) for a walk-forward size to be stable. The receiver-out control is negative, as it should be (no gap there).

### Views (gain on the view's rows; every RB row in it, changed or not)

| Variant | top 24 | top 12 | top 48 | teammate out (Base flag) | QB change | returner (0.5+ return points a game) | new team | back from 2+ missed | lead back | not the lead | Expected realised |
|---|---|---|---|---|---|---|---|---|---|---|---|
| rb_back_out | -0.02% (z -0.21) | -0.04% (z -0.38) | +0.02% (z 0.42) | +0.03% (z 0.32) | -0.13% (z -0.67) | -0.06% (z -0.71) | +0.04% (z 0.19) | +0.11% (z 0.63) | +0.03% (z 0.51) | -0.02% (z -0.58) | 2e-05 |
| rb_om_flag | +0.00% (z -0.02) | -0.02% (z -0.11) | +0.03% (z 0.38) | +0.00% (z -0.0) | +0.35% (z 0.88) | -0.02% (z -0.2) | -0.27% (z -1.3) | -0.13% (z -0.61) | +0.08% (z 0.82) | -0.08% (z -1.63) | 2e-05 |
| rb_key_out | -0.03% (z -0.34) | +0.07% (z 0.55) | -0.04% (z -0.63) | -0.08% (z -0.66) | +0.44% (z 1.9) | -0.01% (z -0.17) | -0.17% (z -0.98) | -0.04% (z -0.17) | -0.03% (z -0.45) | -0.02% (z -0.47) | -4e-05 |
| rb_back_out_first | +0.00% (z -0.11) | +0.03% (z 1.08) | -0.01% (z -0.44) | -0.05% (z -1.19) | -0.09% (z -1.09) | -0.03% (z -0.65) | -0.01% (z -0.51) | -0.11% (z -1.66) | +0.00% (z -0.04) | +0.00% (z 0.08) | 0.0 |
| rb_back_out_window | +0.06% (z 0.54) | +0.16% (z 1.1) | +0.02% (z 0.28) | -0.10% (z -0.63) | -0.19% (z -1.16) | -0.01% (z -0.06) | -0.42% (z -1.14) | -0.16% (z -0.7) | +0.07% (z 0.78) | -0.06% (z -1.22) | 0.0 |
| rb_back_out_lead | -0.14% (z -1.17) | -0.22% (z -1.2) | -0.04% (z -0.55) | -0.05% (z -0.35) | +0.15% (z 0.44) | +0.01% (z 0.05) | -0.14% (z -0.5) | +0.36% (z 1.41) | -0.06% (z -0.51) | +0.00% (z 0.0) | -4e-05 |
| rb_rec_out | -0.08% (z -0.56) | +0.01% (z 0.05) | -0.07% (z -0.76) | -0.20% (z -1.08) | +0.24% (z 0.37) | -0.09% (z -0.78) | +0.27% (z 1.2) | -0.23% (z -0.68) | -0.05% (z -0.38) | -0.05% (z -0.78) | -7e-05 |

The views are computed on the frame's own columns (the Base model's event flags and the triggers), not through
`own_views.py`; the player-season view was not run. No view moves by z 2.

## Where the gap lives (step 1)

Re-measured on today's main: `FIELDS_VERSION` 17 stores (`origin/blend-train` 7b64861), the rank member behind the
3-day gate, median shift, line and QB-change lean, the high-line lift (walk-forward g) and triggered recency.

### 1. Re-measure

| Rows | n | Above our number | Mean miss | v the position | Mean served |
|---|---|---|---|---|---|
| all RB | 7876 | 49.0% (z -1.9) | +1.29 | +0.00 (z +0.0) | 7.2 |
| rosterable (top 48) | 4704 | 49.7% (z -0.4) | +1.35 | +0.06 (z +0.5) | 10.7 |
| starters class (top 24) | 2352 | 49.5% (z -0.5) | +1.19 | -0.10 (z -0.6) | 14.2 |
| Base flag om_mate_out, all | 2246 | 50.4% (z +0.4) | +1.58 | +0.29 (z +2.2) | 7.1 |
| Base flag, top 48 | 1321 | 52.3% (z +1.8) | +1.80 | +0.51 (z +2.5) | 10.5 |
| Base flag, top 24 | 630 | 54.0% (z +2.0) | +1.91 | +0.62 (z +1.8) | 14.2 |
| store flag a_mate_key_out, all | 2047 | 49.9% (z -0.1) | +1.53 | +0.24 (z +1.7) | 6.9 |
| store flag, top 48 | 1154 | 51.0% (z +0.7) | +1.68 | +0.39 (z +1.7) | 10.4 |
| store flag, top 24 | 556 | 50.5% (z +0.3) | +1.70 | +0.41 (z +1.1) | 14.0 |
| either flag, top 48 | 1769 | 51.6% (z +1.4) | +1.67 | +0.38 (z +2.2) | 10.5 |
| neither flag, top 48 | 2935 | 48.6% (z -1.6) | +1.15 | -0.14 (z -1.0) | 10.8 |

### 2. Where it lives: store flag, rosterable (top 48)

| Rows | n | Above our number | Mean miss | v the position | Mean served |
|---|---|---|---|---|---|
| the mate is a back (40%+ carries out) | 638 | 52.7% (z +1.3) | +1.88 | +0.59 (z +2.1) | 9.8 |
| the mate is a receiver (20%+ targets out, no lead back out) | 516 | 48.8% (z -0.5) | +1.42 | +0.13 (z +0.4) | 11.2 |
| first game without him (the key usage is newly out) | 159 | 50.3% (z +0.1) | +2.37 | +1.08 (z +1.6) | 10.8 |
| later games (the key usage already missed the last game) | 995 | 51.1% (z +0.7) | +1.56 | +0.27 (z +1.2) | 10.4 |
| back mate, first game | 68 | 58.8% (z +1.5) | +3.59 | +2.30 (z +2.3) | 10.2 |
| back mate, later games | 570 | 51.9% (z +0.9) | +1.68 | +0.39 (z +1.3) | 9.7 |
| receiver mate, first game | 91 | 44.0% (z -1.2) | +1.45 | +0.16 (z +0.2) | 11.2 |
| receiver mate, later games | 425 | 49.9% (z -0.1) | +1.41 | +0.12 (z +0.3) | 11.2 |
| no game of his own without them yet (om_cond_n 0) | 556 | 49.1% (z -0.4) | +1.56 | +0.27 (z +0.8) | 10.3 |
| 1-2 games without them | 252 | 56.3% (z +2.0) | +2.26 | +0.97 (z +1.9) | 10.5 |
| 3+ games without them | 305 | 47.2% (z -1.0) | +1.26 | -0.03 (z -0.1) | 10.6 |
| lead back | 655 | 51.0% (z +0.5) | +1.75 | +0.46 (z +1.4) | 12.7 |
| not the lead back | 499 | 50.9% (z +0.4) | +1.58 | +0.29 (z +1.0) | 7.4 |
| lead back, back mate out | 337 | 54.6% (z +1.7) | +2.07 | +0.78 (z +1.8) | 12.0 |
| not lead, back mate out | 301 | 50.5% (z +0.2) | +1.67 | +0.39 (z +1.0) | 7.3 |
| triggered recency fired (mate) | 995 | 51.1% (z +0.7) | +1.56 | +0.27 (z +1.2) | 10.4 |
| rank member served (fresh rank) | 971 | 51.6% (z +1.0) | +1.76 | +0.48 (z +1.9) | 10.5 |
| rank-free recipe | 183 | 47.5% (z -0.6) | +1.20 | -0.09 (z -0.2) | 9.9 |
| carry share out 40-60% | 268 | 54.5% (z +1.5) | +2.40 | +1.11 (z +2.3) | 10.5 |
| carry share out 60%+ | 370 | 51.4% (z +0.5) | +1.51 | +0.22 (z +0.6) | 9.2 |

### 2. Where it lives: store flag, starters class (top 24)

| Rows | n | Above our number | Mean miss | v the position | Mean served |
|---|---|---|---|---|---|
| the mate is a back (40%+ carries out) | 263 | 52.9% (z +0.9) | +1.84 | +0.55 (z +1.1) | 13.6 |
| the mate is a receiver (20%+ targets out, no lead back out) | 293 | 48.5% (z -0.5) | +1.56 | +0.28 (z +0.5) | 14.3 |
| first game without him (the key usage is newly out) | 85 | 48.2% (z -0.3) | +2.68 | +1.39 (z +1.3) | 14.0 |
| later games (the key usage already missed the last game) | 471 | 51.0% (z +0.4) | +1.52 | +0.23 (z +0.6) | 14.0 |
| back mate, first game | 31 | 61.3% (z +1.3) | +3.97 | +2.68 (z +1.8) | 13.6 |
| back mate, later games | 232 | 51.7% (z +0.5) | +1.56 | +0.27 (z +0.5) | 13.6 |
| receiver mate, first game | 54 | 40.7% (z -1.5) | +1.94 | +0.65 (z +0.5) | 14.3 |
| receiver mate, later games | 239 | 50.2% (z +0.1) | +1.48 | +0.19 (z +0.3) | 14.4 |
| no game of his own without them yet (om_cond_n 0) | 261 | 51.3% (z +0.4) | +2.09 | +0.81 (z +1.5) | 13.8 |
| 1-2 games without them | 122 | 54.9% (z +1.1) | +2.69 | +1.40 (z +1.6) | 14.1 |
| 3+ games without them | 151 | 43.0% (z -1.8) | +0.08 | -1.21 (z -1.7) | 14.2 |
| lead back | 484 | 51.0% (z +0.5) | +1.76 | +0.47 (z +1.2) | 14.3 |
| not the lead back | 72 | 47.2% (z -0.5) | +1.29 | -0.00 (z -0.0) | 11.7 |
| lead back, back mate out | 227 | 54.2% (z +1.3) | +1.88 | +0.59 (z +1.0) | 13.9 |
| not lead, back mate out | 36 | 44.4% (z -0.7) | +1.62 | +0.34 (z +0.2) | 11.5 |
| triggered recency fired (mate) | 471 | 51.0% (z +0.4) | +1.52 | +0.23 (z +0.6) | 14.0 |
| rank member served (fresh rank) | 469 | 49.9% (z -0.0) | +1.69 | +0.40 (z +1.0) | 14.1 |
| rank-free recipe | 87 | 54.0% (z +0.7) | +1.73 | +0.44 (z +0.5) | 13.1 |
| carry share out 40-60% | 141 | 58.2% (z +2.0) | +2.92 | +1.63 (z +2.2) | 13.6 |
| carry share out 60%+ | 122 | 46.7% (z -0.7) | +0.60 | -0.69 (z -1.0) | 13.5 |

### 2. Where it lives: store flag, every row

| Rows | n | Above our number | Mean miss | v the position | Mean served |
|---|---|---|---|---|---|
| the mate is a back (40%+ carries out) | 1122 | 50.6% (z +0.4) | +1.67 | +0.38 (z +2.0) | 6.6 |
| the mate is a receiver (20%+ targets out, no lead back out) | 925 | 49.0% (z -0.7) | +1.35 | +0.07 (z +0.3) | 7.3 |
| first game without him (the key usage is newly out) | 266 | 51.5% (z +0.5) | +2.16 | +0.87 (z +1.9) | 7.4 |
| later games (the key usage already missed the last game) | 1781 | 49.6% (z -0.4) | +1.43 | +0.14 (z +1.0) | 6.8 |
| back mate, first game | 104 | 59.6% (z +2.1) | +3.19 | +1.90 (z +2.5) | 7.6 |
| back mate, later games | 1018 | 49.7% (z -0.2) | +1.51 | +0.22 (z +1.2) | 6.5 |
| receiver mate, first game | 162 | 46.3% (z -0.8) | +1.51 | +0.22 (z +0.4) | 7.3 |
| receiver mate, later games | 763 | 49.5% (z -0.3) | +1.32 | +0.03 (z +0.2) | 7.3 |
| no game of his own without them yet (om_cond_n 0) | 1005 | 48.7% (z -0.8) | +1.54 | +0.25 (z +1.2) | 6.7 |
| 1-2 games without them | 454 | 51.5% (z +0.7) | +1.66 | +0.37 (z +1.3) | 6.9 |
| 3+ games without them | 510 | 49.2% (z -0.4) | +1.30 | +0.01 (z +0.0) | 7.4 |
| lead back | 671 | 51.1% (z +0.6) | +1.78 | +0.49 (z +1.5) | 12.5 |
| not the lead back | 1376 | 49.2% (z -0.6) | +1.40 | +0.11 (z +0.8) | 4.2 |
| lead back, back mate out | 349 | 54.7% (z +1.8) | +2.13 | +0.84 (z +1.9) | 11.7 |
| not lead, back mate out | 773 | 48.7% (z -0.7) | +1.46 | +0.17 (z +0.9) | 4.3 |
| triggered recency fired (mate) | 1781 | 49.6% (z -0.4) | +1.43 | +0.14 (z +1.0) | 6.8 |
| rank member served (fresh rank) | 1708 | 49.9% (z -0.1) | +1.57 | +0.28 (z +1.8) | 7.0 |
| rank-free recipe | 339 | 49.7% (z -0.1) | +1.32 | +0.03 (z +0.1) | 6.5 |
| carry share out 40-60% | 502 | 48.9% (z -0.5) | +1.87 | +0.58 (z +2.0) | 6.7 |
| carry share out 60%+ | 620 | 51.9% (z +1.0) | +1.50 | +0.22 (z +0.9) | 6.5 |

### 3. By season (store flag, top 48) and by number

| Rows | n | Above our number | Mean miss | v the position | Mean served |
|---|---|---|---|---|---|
| 2021 | 245 | 44.9% (z -1.5) | +1.09 | -0.20 (z -0.4) | 9.9 |
| 2022 | 216 | 51.9% (z +0.6) | +1.53 | +0.24 (z +0.5) | 10.6 |
| 2023 | 161 | 54.0% (z +1.1) | +1.96 | +0.67 (z +1.1) | 10.5 |
| 2024 | 214 | 51.4% (z +0.4) | +1.64 | +0.35 (z +0.7) | 10.7 |
| 2025 | 192 | 51.0% (z +0.3) | +2.14 | +0.85 (z +1.5) | 10.7 |
| 2026 | 126 | 56.3% (z +1.5) | +2.05 | +0.76 (z +1.1) | 10.2 |

### 4. Same rows, each number (store flag, top 48; then back mate out, top 48)

| Number | Above (key mate out) | Mean miss | MAE | Above (back mate out) | Mean miss | MAE |
|---|---|---|---|---|---|---|
| served | 51.0% (z +0.7, n 1154) | +1.68 | 5.903 | 52.7% (z +1.3, n 638) | +1.88 | 5.696 |
| lifted | 51.4% (z +1.0, n 1154) | +1.75 | 5.916 | 53.4% (z +1.7, n 638) | +2.00 | 5.718 |
| leaned | 52.3% (z +1.6, n 1154) | +1.87 | 5.915 | 54.4% (z +2.2, n 638) | +2.09 | 5.733 |
| raw | 52.6% (z +1.8, n 1154) | +1.89 | 5.917 | 54.9% (z +2.5, n 638) | +2.11 | 5.739 |
| champ | 51.0% (z +0.7, n 1154) | +1.63 | 5.928 | 53.0% (z +1.5, n 638) | +1.79 | 5.709 |
| L2 | 53.0% (z +2.1, n 1154) | +2.04 | 6.080 | 56.7% (z +3.4, n 638) | +2.51 | 5.959 |
| M1 | 53.3% (z +2.3, n 1154) | +2.15 | 6.123 | 56.6% (z +3.3, n 638) | +2.65 | 5.971 |
| L3 | 53.2% (z +2.3, n 1154) | +2.04 | 6.073 | 57.1% (z +3.6, n 638) | +2.51 | 5.894 |
| A4 | 52.9% (z +2.1, n 1154) | +2.03 | 6.080 | 56.6% (z +3.3, n 638) | +2.51 | 5.959 |
| H5 | 50.7% (z +0.5, n 1154) | +1.39 | 6.094 | 53.8% (z +1.9, n 638) | +1.85 | 5.850 |
| E6 | 52.2% (z +1.5, n 1154) | +1.94 | 5.975 | 54.7% (z +2.4, n 638) | +2.32 | 5.807 |
| sleeper | 46.0% (z -2.8, n 1131) | +0.58 | 5.999 | 46.6% (z -1.7, n 622) | +0.71 | 5.794 |

Reading it:

- **The gap is smaller than reported.** Base flag, top 48: 52.3% above (z 1.8), +0.51 against the position (z 2.5);
  the gap hunt had 53.6% (z 2.7), +0.44. Top 24: 54.0% (z 2.0, n 630). The brief's "250 starters-class rows, 62.0%"
  is not reproduced by any cut here (top 12 with the Base flag: 52.0%, n 306). On the store's flag (the 20% / 40%
  key-share definition) the top 48 is 51.0% (z 0.7).
- **What closed it:** on the store-flag rows the number before the layers is 52.6% above; after the line lean 52.3%,
  after the high-line lift 51.4%, after triggered recency 51.0% (table 4). The "mate" trigger fires on 995 of the
  1,154 rows.
- **Mate's position:** it is a back, not a receiver. A 40%+ carry back out: 52.7% above, +0.59 (z 2.1), top 48.
  A 20%+ target share out with no lead back out: 48.8%, +0.13 (level).
- **First game v later:** the first game without the lead back is the largest cell: +1.90 points against the
  position on every row (z 2.5, n 104), 59.6% above; top 48 +2.30 (z 2.3, n 68). Later games together are level
  (51.9%, +0.39, z 1.3).
- **How long out:** by the back's own games without them (`om_cond_n`): 1-2 games 56.3% above (z 2.0, top 48),
  3+ games 47.2% (level to slightly under). The lean is a first-three-games effect.
- **Rule 3's half weight:** the walk-forward rows carry no flag for it. The closest fact on the row is `om_cond_n`
  (games of his own with those teammates out, which the conditional rule counts fully). Where it is 3+, there is no
  gap, so rule 3's "counts fully when he is out again" is not leaving points behind once there are games to count.
- **This week v next week:** only this week's number is in the walk-forward stores. The later-weeks recipe (E6)
  scored on the same rows leans the same way (52.2% above on key-mate rows, 54.7% on back-mate rows, before its
  layers), so next week's number probably has it too; that was not measured directly.
- **Lead v not:** the lead back among those playing, with a back out: 54.6% above (z 1.7), +0.78 (z 1.8). Not the
  lead: 50.5%.
- **By season:** 2021 is the other way (44.9%); 2022-26 run 51-56%. No single season carries it.

## Cause (step 2)

### Usage against the expectation, rosterable (top 48)

| Rows | n | Carries | Pro-rata expected | Conditional expected | Actual / conditional | Season a game | Targets | Conditional expected | Actual / conditional | Base above | Served above | Served miss v the position |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| no key mate out | 2862 | 11.33 | 11.24 | 11.27 | 1.01 | 11.35 | 2.83 | 2.92 | 0.97 | 48.6% (z -1.6) | 48.5% (z -1.7) | -0.13 (z -0.9) |
| receiver mate out | 509 | 11.73 | 11.33 | 11.44 | 1.03 | 11.95 | 3.18 | 3.29 | 0.97 | 48.5% (z -0.7) | 48.7% (z -0.6) | +0.16 (z +0.4) |
| back mate out, first game | 68 | 12.54 | 15.95 | 15.33 | 0.82 | 6.69 | 3.06 | 2.37 | 1.29 | 55.9% (z +1.0) | 58.8% (z +1.5) | +2.30 (z +2.3) |
| back mate out, later; no game of his own without them | 260 | 11.53 | 9.03 | 9.03 | 1.28 | 8.85 | 2.36 | 2.08 | 1.13 | 50.4% (z +0.1) | 48.8% (z -0.4) | +0.19 (z +0.4) |
| back mate out, later; 1-2 games of his own without them | 112 | 12.95 | 10.86 | 11.23 | 1.15 | 8.38 | 3.02 | 2.75 | 1.10 | 58.0% (z +1.8) | 59.8% (z +2.2) | +0.86 (z +1.4) |
| back mate out, later; 3+ games of his own without them | 169 | 11.73 | 9.96 | 10.51 | 1.12 | 9.82 | 2.70 | 2.64 | 1.02 | 49.7% (z -0.1) | 48.5% (z -0.4) | +0.08 (z +0.1) |
| back mate out, lead back | 337 | 15.01 | 14.65 | 14.61 | 1.03 | 11.38 | 3.12 | 2.85 | 1.10 | 53.7% (z +1.4) | 54.6% (z +1.7) | +0.78 (z +1.8) |
| back mate out, not the lead | 285 | 8.41 | 5.34 | 5.70 | 1.48 | 5.75 | 2.20 | 1.88 | 1.17 | 51.9% (z +0.6) | 50.2% (z +0.1) | +0.38 (z +1.0) |

### Usage against the expectation, every row

| Rows | n | Carries | Pro-rata expected | Conditional expected | Actual / conditional | Season a game | Targets | Conditional expected | Actual / conditional | Base above | Served above | Served miss v the position |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| no key mate out | 4697 | 7.79 | 7.81 | 7.85 | 0.99 | 7.95 | 2.04 | 2.12 | 0.97 | 48.0% (z -3.0) | 48.2% (z -2.7) | -0.14 (z -1.5) |
| receiver mate out | 913 | 7.72 | 7.63 | 7.74 | 1.00 | 8.19 | 2.15 | 2.26 | 0.95 | 48.2% (z -1.1) | 48.8% (z -0.7) | +0.09 (z +0.4) |
| back mate out, first game | 104 | 9.56 | 11.58 | 11.38 | 0.84 | 4.95 | 2.39 | 1.93 | 1.24 | 58.2% (z +1.7) | 59.6% (z +2.1) | +1.90 (z +2.5) |
| back mate out, later; no game of his own without them | 461 | 7.85 | 6.31 | 6.31 | 1.24 | 6.22 | 1.84 | 1.63 | 1.13 | 48.0% (z -0.8) | 47.5% (z -1.1) | +0.17 (z +0.6) |
| back mate out, later; 1-2 games of his own without them | 218 | 8.19 | 7.19 | 7.47 | 1.10 | 5.80 | 2.07 | 1.89 | 1.10 | 49.3% (z -0.2) | 52.5% (z +0.8) | +0.24 (z +0.7) |
| back mate out, later; 3+ games of his own without them | 282 | 8.44 | 7.04 | 7.56 | 1.12 | 6.99 | 2.05 | 2.06 | 0.99 | 49.3% (z -0.2) | 49.5% (z -0.2) | +0.07 (z +0.2) |
| back mate out, lead back | 349 | 14.85 | 14.51 | 14.45 | 1.03 | 11.20 | 3.08 | 2.79 | 1.10 | 53.9% (z +1.5) | 54.7% (z +1.8) | +0.84 (z +1.9) |
| back mate out, not the lead | 745 | 5.12 | 3.70 | 3.98 | 1.29 | 3.82 | 1.52 | 1.38 | 1.09 | 48.1% (z -1.0) | 48.6% (z -0.8) | +0.16 (z +0.8) |

Members and the absence inputs (origin/blend-train export, 2026 Week 15):

- L2: 20 absence columns (a_mate_key_out, a_mate_out_csh, a_mate_out_new_csh, om_csh_c, om_xcar_cq, vacated, ...)
- L3: 20 absence columns (a_mate_key_out, a_mate_out_csh, a_mate_out_new_csh, om_csh_c, om_xcar_cq, vacated, ...)
- H5: 14 absence columns (a_mate_key_out, a_mate_out_csh, a_mate_out_new_csh, vacated, ...)
- M1: 16 absence columns (a_mate_out_csh, a_mate_out_new_csh, om_csh_c, om_xcar_cq, vacated, ...)
- stack members ['champ', 'L3', 'A4', 'H5', 'M1', 'R3m']; weights by split ['lead', 'early', 'low'] (off, on): [[[0.82, 0.01, 0.0, 0.17, 0.0, 0.0], [0.48, 0.0, 0.06, 0.09, 0.23, 0.15]], [[0.73, 0.0, 0.0, 0.11, 0.0, 0.16], [0.6, 0.08, 0.0, 0.15, 0.15, 0.02]], [[0.51, 0.0, 0.01, 0.17, 0.28, 0.02], [0.67, 0.07, 0.0, 0.1, 0.0, 0.16]]]

- **The Blend reads the absence.** Every fitted member has the out shares, the newly-out shares, the key flag, the
  conditional carry share and `vacated`. Nothing is missing from the inputs.
- **It is not the carry denominator in the first game.** There the conditional share expects 15.3 carries and the
  back gets 12.5 (0.82); the models over-read his carries and still under-read his points (Base alone: 55.9% above
  on the same rows). Targets run 29% over the expectation, and the rest is what a lead role is worth per touch.
  That last part is a reading of the table, not something this job measured (no red-zone or goal-line split was
  run).
- **In later games the carries are under-read** (actual 12-28% over the conditional expectation, which is shrunk
  toward the pro-rata share by `COND_K` = 3 games), but the points are level there except at 1-2 games, so the
  under-read share is mostly offset elsewhere in the number.
- **So:** a newly promoted back's number is anchored on his backup-level points history for his first one to three
  games; the fitted members move only part of the way on about 20 first games a season, and the RB stack gives the
  Base model 48% on lead backs (82% on the rest). Triggered recency cannot fire in the first game (it needs the
  absence already in the window) and carries 10% weight after.

## The fix tested (step 3) and the wiring (step 4)

- Primary `rb_back_out`: this week's RB row with `a_mate_out_csh` >= 0.40 is served x (1 + g) after every other
  layer; g = served-weighted median of scored/served - 1 on earlier event rows minus earlier other rows, 100+ rows
  a side, clipped to +-0.3, refit each week. The high-line lift's form. g is +0.049 at 2026 Week 15
  (`train_blend.mate_out_g` on the real matrix: +0.050).
- **The event was chosen after the splits above were read on the same rows** (the brief asked for the split, then
  one fix). The size is walk-forward, the choice of rows is not, so the result is, if anything, flattering.
- Wired off: `blend_model.MATE_OUT_POS = ()`; `mate_out_event`, `mate_out_lift`; `Blend.from_members` applies it
  last, to this week's median only (never next week's, the neutral game, the mean or the output guard's number);
  `train_blend.mate_out_g` writes `export["mate_out"]` only under the switch, so today's exports are byte-for-byte
  what they were. With the switch off nothing changes (tested).
- **Stores:** no feature-store or walk-forward rebuild is needed. Switching on needs one training run so the export
  carries g; until then an on switch serves g 0. Nothing was pushed to `blend-train`; local inputs sit under
  `.cache/rbmate/`.
- **Not wired, needed before any switch-on:** the ledger field (`blend_live.KEEP`, `ledger.py`, `ledger_wide.py`,
  `model.py`, as `hi_line` has), and the suite in `board.yml`'s `OFFLINE_TESTS` (this job may not edit `.github/`;
  until then `tests/test_hi_line.py` imports the suite so the gate runs it).
- Tests: `tests/test_mate_out_lift.py`, numpy hidden; five deliberate breaks each fail it (switch on by default,
  the bar at 0.2, the lift on later weeks, the lift at every position, no clip). Offline gate with numpy hidden:
  3,348 tests pass.

## What was dropped, and what was not done

- Dropped: every variant in the table. The first-game lift is the only cell with a real gap (+1.9 points, z 2.5)
  and it cannot be sized walk-forward on 17 to 27 rows a season; it gains 0.00%.
- Not done: a full check (rows rebuilt from raw, a live replay). The frame is the 17 Dec stores, and 159 of 7,876
  matrix rows have no Base row to join (they carry no Base flag). The row set is the training matrix's (7,876), not
  the gap hunt's harness rows (7,308), so cell counts differ a little from that report.
- Not done: next week's number measured directly; rule 3's half weight read from a flag; `own_views.py`'s
  player-season view.
- If this is picked up again, the place to look is the first game without a lead back, as an input rather than a
  lift: what a lead role is worth per touch (goal-line and red-zone share of the absent back, which
  `research_rz_window.md` lists as its next step), tested inside the Base model where lead backs get their number.
