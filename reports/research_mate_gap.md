# Mate-out gap: does the Blend's WR/TE number miss a key teammate's absence?

## Bottom line (project review, 24 Dec 2026; written by hand, a re-run of either `report` command drops it)

**The Blend is under on stand-ins in the first game a key teammate is out, but the registered fix does not lower the miss. Nothing changes; the switch stays OFF.**

- **Miss size, the registered primary (`mate_gap_lean / nested_w`, MAE on all served WR+TE rows):** gain -0.00005 a row (SE 0.00031, z -0.17, -0.001% of the error). By season, gain (z): 2021 0 (unchanged), 2022 -0.00015 (-0.16), 2023 -0.00063 (-1.15), 2024 +0.00061 (+0.54), 2025 +0.00008 (+0.10), 2026 -0.00024 (-0.42). Rows it moved: -0.0019 a row (z -0.16).
- **Pick-right on close pairs (within 3.0):** 59.824% before, 59.826% after on the same pairs (+0.002 points, z +0.22). By season, after minus before: 0, +0.009, -0.019, -0.001, +0.042, -0.021 points.
- **n:** 21,563 rows, 489,866 close pairs, 686 leaned rows (562 moved).
- **`protocol.verdict` on the primary:** adopt on the sound path only (pooled z -0.17 and moved-row z -0.16 both at least -1, no season below z -2); 2-SE and small-win fail; expected realised gain 0. A pass by the letter with no gain: `scripts/derived_mategap.py` is wired with `ON` empty and the recommendation is to leave it so.
- **Every variant, MAE gain (z):** nested_w -0.00005 (-0.17); w_0.1 +0.00008 (+0.23); w_0.25 -0.00054 (-0.64); w_0.5 -0.00291 (-1.75; pick-right -0.078 points, z -2.42); control exactly 0. Stage 1's five measurements are below.
- **What Stage 1 found (the bias is real):** stand-in WR, 1st game without him: under by a net +0.95 a row (z 3.20, n 394); stand-in TE, 1st game: +0.54 (z 2.05, n 292, opens on 7 of 11 bootstrap seeds). Every stand-in, WR+TE: net +0.69 (z 3.71, n 829), by season +1.25, +0.57, +0.10, +0.69, +1.10, +0.07. The Blend is further under than own_model on the same rows (+0.54), and its mate trigger barely moves the number (mean factor 0.997 where it acts). From the 2nd game on nothing is measurable (net +0.22, z 0.5).
- **Why the fix fails:** the miss is in the level, not the size of the error (MAE 3.44 on these rows against 3.40 with no teammate out). The vacated-usage number points the right way (4.46 against served 3.47, actual 5.33) but is noisier than the served number (MAE 3.92 against 3.45), so what the lean gains in level it loses in spread.
- **Open:** the RB diagnostic (top-1 back's 1st game, net +2.52, z 3.0, n 97) is outside this registration; a lean below w 0.1 or the first-game term as a Blend input (owner's approval, FIELDS_VERSION bump, training rebuild) would each need a new registration; `tests.test_mategap` and `tests.test_derived_mategap` are not yet in `OFFLINE_TESTS` (`board.yml`).

# Stage 1: the measurement

Research only: nothing fitted, nothing live changed, no switch on. Pre-registration: `reports/registry/mate_gap.jsonl` (commit 94fecad3; definitions in `scripts/dev/mategap/reg.py`). Code: `scripts/dev/mategap/measure.py`, `lib.py`; tests `tests/test_mategap.py`. Every number: `reports/research_mate_gap.json`. This file is written by `measure.py report`.

## Verdict

**The gate is OPEN** for: stand-in WR 1st, stand-in TE 1st. Stage 2 (the registered primary, `mate_gap_lean / nested_w`) may run on those cells only.

- **Miss size, every stand-in (WR+TE, key teammate out, 20%+ of targets):** the Blend is under by +1.79 a row against +1.10 with no teammate out: net +0.69 (SE 0.19, z +3.71), MAE 3.44 against 3.40, n 829. own_model on the same rows: net +0.54 (z +2.84), MAE 3.45.
- **The lead's own rows (top 3 by own_model's number):** own_model +1.96 against +1.14 (net +0.81, z +2.46); the Blend +2.40 against +1.32 (net +1.07, z +3.28), n 423 of the pack's 423.
- **The promoted starter (top-1 present):** Blend net +0.63 (z +0.82), own_model net +0.04 (z +0.06), n 141.
- **Pick-right on close pairs (Blend numbers within 3.0):** a stand-in with a key teammate out against a no-sign stand-in at his position that week: 60.8% of 26648 close pairs ordered right, against 60.3% of 165607 between two no-sign stand-ins: difference +0.6 points (SE 0.4, z +1.34; weeks bootstrap). own_model's number on the same pairs: 60.9% against 59.7%.

What the numbers say:

- The under-shoot is there on the Blend too, and it is larger than on own_model on the same rows (stand-ins: net +0.69 against +0.54). The Blend does not already price it.
- It is a first-game effect: 1st game net +0.77 (z +3.29, n 804); 2nd game net +0.22 (z +0.51, n 159). Both open cells are 1st-game cells.
- WR 1st is the clear one (net +0.95, z +3.20, n 394). TE 1st only just clears the bar (net +0.54, z +2.05, n 292): a different bootstrap seed could close it. It is open as registered, on the registered seed.
- 2026 is the weakest season (stand-ins: net +0.07, z +0.11, n 100); 2021 and 2025 carry most of the pooled z. No season is below z −2 in an open cell.
- The miss is a level miss, not a bigger error: MAE on the stand-in rows is 3.44 against 3.40 with no teammate out, and close pairs are ordered as well as anywhere. Stage 2 has to show the lean lowers MAE; the gate does not say it will.
- The promoted starter (top-1) shows nothing measurable at WR or TE on either number (SE about 0.8 to 1.4 a row). At RB the top-1 back's first game is under by a net +2.52 (z +2.98, n 97): a diagnostic only, outside this registration.

Bias = mean(actual points − our number): plus means we were under. Net = each row less the no-sign bias of its season, position and seat. SE: 1,000 bootstrap resamples of team-games, both sides resampled. 2026 is one season among six.

## Lead tables: miss size, pooled and by season

### Every stand-in, WR and TE together, all games since

| Season | Blend bias | no-sign bias | Blend net | SE | z | Blend MAE | no-sign MAE | own_model bias | own_model net | z | own_model MAE | n | no-sign n |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2021-26 | +1.79 | +1.10 | +0.69 | 0.19 | +3.71 | 3.44 | 3.40 | +1.54 | +0.54 | +2.84 | 3.45 | 829 | 11252 |
| 2021 | +2.15 | +0.91 | +1.25 | 0.38 | +3.31 | 3.74 | 3.54 | +1.99 | +1.29 | +3.33 | 3.84 | 132 | 1643 |
| 2022 | +1.66 | +1.09 | +0.57 | 0.38 | +1.51 | 3.13 | 3.36 | +1.33 | +0.40 | +1.03 | 3.18 | 153 | 1874 |
| 2023 | +1.24 | +1.14 | +0.10 | 0.55 | +0.18 | 3.00 | 3.18 | +0.98 | -0.05 | -0.10 | 2.94 | 97 | 2248 |
| 2024 | +1.84 | +1.14 | +0.69 | 0.46 | +1.50 | 3.56 | 3.33 | +1.56 | +0.49 | +1.04 | 3.52 | 182 | 2057 |
| 2025 | +2.16 | +1.07 | +1.10 | 0.39 | +2.80 | 3.66 | 3.40 | +1.93 | +0.85 | +2.10 | 3.66 | 165 | 2061 |
| 2026 | +1.32 | +1.27 | +0.07 | 0.64 | +0.11 | 3.40 | 3.71 | +1.15 | -0.07 | -0.12 | 3.35 | 100 | 1369 |

### The lead's own rows (top 3 per event by own_model's number)

| Season | Blend bias | no-sign bias | Blend net | SE | z | Blend MAE | no-sign MAE | own_model bias | own_model net | z | own_model MAE | n | no-sign n |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2021-26 | +2.40 | +1.32 | +1.07 | 0.33 | +3.28 | 4.75 | 4.80 | +1.96 | +0.81 | +2.46 | 4.73 | 423 | 5415 |
| 2021 | +2.56 | +1.12 | +1.44 | 0.57 | +2.54 | 4.76 | 4.96 | +2.20 | +1.48 | +2.61 | 4.82 | 66 | 803 |
| 2022 | +2.60 | +1.31 | +1.29 | 0.76 | +1.69 | 4.68 | 4.83 | +2.01 | +1.00 | +1.26 | 4.72 | 78 | 924 |
| 2023 | +1.71 | +1.31 | +0.39 | 0.84 | +0.47 | 4.26 | 4.50 | +1.30 | +0.19 | +0.21 | 4.17 | 48 | 1076 |
| 2024 | +2.90 | +1.49 | +1.39 | 0.75 | +1.86 | 5.19 | 4.79 | +2.44 | +1.06 | +1.37 | 5.12 | 99 | 992 |
| 2025 | +2.46 | +1.23 | +1.23 | 0.75 | +1.64 | 4.66 | 4.80 | +2.02 | +0.83 | +1.09 | 4.67 | 81 | 975 |
| 2026 | +1.50 | +1.45 | +0.00 | 1.09 | +0.00 | 4.63 | 5.13 | +1.17 | -0.24 | -0.23 | 4.54 | 51 | 645 |

Replication before any served number was read: on all pack rows own_model gives n 423, +1.96 against +1.14 (no sign n 5415): the lead's 423, +1.96, +1.14.

### The promoted starter (top-1 present), WR and TE together

| Season | Blend bias | no-sign bias | Blend net | SE | z | Blend MAE | no-sign MAE | own_model bias | own_model net | z | own_model MAE | n | no-sign n |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2021-26 | +1.57 | +0.97 | +0.63 | 0.77 | +0.82 | 5.96 | 6.45 | +0.87 | +0.04 | +0.06 | 5.98 | 141 | 1787 |
| 2021 | +1.93 | +1.04 | +1.14 | 1.65 | +0.69 | 5.25 | 6.45 | +1.07 | +0.70 | +0.42 | 5.04 | 22 | 265 |
| 2022 | +0.67 | +1.12 | -0.19 | 1.87 | -0.10 | 5.96 | 6.81 | -0.18 | -0.74 | -0.38 | 6.24 | 26 | 306 |
| 2023 | +0.14 | +1.75 | -1.54 | 1.31 | -1.17 | 3.85 | 6.77 | -0.35 | -1.91 | -1.41 | 3.80 | 16 | 355 |
| 2024 | +2.50 | +1.51 | +1.01 | 1.92 | +0.53 | 7.17 | 6.30 | +1.83 | +0.33 | +0.17 | 7.32 | 33 | 326 |
| 2025 | +2.63 | -0.44 | +2.47 | 2.29 | +1.08 | 7.55 | 5.82 | +2.10 | +1.82 | +0.78 | 7.57 | 27 | 323 |
| 2026 | +0.38 | +0.71 | -0.40 | 1.48 | -0.27 | 3.98 | 6.56 | -0.42 | -1.14 | -0.78 | 3.76 | 17 | 212 |

### Pick-right on close pairs, by season (Blend number)

| Season | key-mate-out pairs: close right | close pairs | no-sign pairs: close right | close pairs | difference | own_model, key-mate-out | own_model, no sign |
|---|---|---|---|---|---|---|---|
| 2021-26 | 60.8% | 26648 | 60.3% | 165607 | +0.6 | 60.9% | 59.7% |
| 2021 | 59.3% | 3279 | 59.7% | 19219 | -0.4 | 59.2% | 59.0% |
| 2022 | 61.3% | 4647 | 61.1% | 25406 | +0.3 | 61.6% | 60.2% |
| 2023 | 61.4% | 3613 | 60.2% | 38166 | +1.2 | 61.1% | 59.5% |
| 2024 | 62.2% | 6288 | 60.6% | 31823 | +1.6 | 61.9% | 59.7% |
| 2025 | 59.9% | 5521 | 60.5% | 31043 | -0.6 | 60.1% | 60.2% |
| 2026 | 60.1% | 3300 | 59.0% | 19950 | +1.0 | 60.7% | 59.5% |
| WR only | 60.0% | 16508 | 59.6% | 105691 | +0.4 | 59.6% | 59.1% |
| TE only | 62.1% | 10140 | 61.4% | 59916 | +0.7 | 62.9% | 60.9% |

## The 12 gate cells

A cell opens with 40+ rows, pooled net over +0.3 a row, pooled z at least 2 and no season below z −2 (Blend number). Twelve looks at z 2 open by chance about one time in four.

| Cell (seat, position, game since he went out) | Blend bias | no-sign bias | Blend net | SE | z | Blend MAE | no-sign MAE | own_model bias | own_model net | z | own_model MAE | n | no-sign n | season z (Blend) | gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| stand-in TE 1st | +1.46 | +0.94 | +0.54 | 0.26 | +2.05 | 2.65 | 2.77 | +1.38 | +0.43 | +1.66 | 2.64 | 292 | 4643 | 2021 +0.4; 2022 +0.7; 2023 -0.5; 2024 +1.0; 2025 +1.9; 2026 +0.6 | OPEN |
| stand-in TE 2nd | +1.26 | +0.94 | +0.34 | 0.56 | +0.61 | 2.26 | 2.77 | +1.19 | +0.23 | +0.40 | 2.22 | 58 | 4643 | 2021 +1.1; 2022 +0.6; 2023 +11.0; 2024 +0.7; 2025 -0.5; 2026 -3.4 | closed: z 0.608 < 2.0; season z < -2: 2026 |
| stand-in TE 3rd+ | +1.52 | +0.94 | +0.64 | 0.14 | +4.61 | 2.08 | 2.77 | +1.41 | +0.51 | +3.66 | 2.07 | 2 | 4643 | 2024 +4.6 | closed: n 2 < 40 |
| stand-in WR 1st | +2.16 | +1.22 | +0.95 | 0.30 | +3.20 | 4.04 | 3.84 | +1.78 | +0.74 | +2.49 | 4.05 | 394 | 6609 | 2021 +3.0; 2022 +0.8; 2023 +0.6; 2024 +0.9; 2025 +1.9; 2026 +0.6 | OPEN |
| stand-in WR 2nd | +1.44 | +1.22 | +0.21 | 0.58 | +0.37 | 4.22 | 3.84 | +1.17 | +0.13 | +0.21 | 4.31 | 79 | 6609 | 2021 +0.7; 2022 +0.9; 2023 -5.5; 2024 +0.4; 2025 -0.1; 2026 -0.4 | closed: net 0.2147 not > 0.3; z 0.372 < 2.0; season z < -2: 2023 |
| stand-in WR 3rd+ | +3.12 | +1.22 | +1.79 | 0.17 | +10.86 | 4.88 | 3.84 | +2.28 | +1.11 | +6.64 | 4.36 | 4 | 6609 | 2024 +10.9 | closed: n 4 < 40 |
| top-1 TE 1st | +1.71 | +0.94 | +0.75 | 1.40 | +0.54 | 5.79 | 5.73 | +0.99 | -0.01 | -0.01 | 5.59 | 42 | 224 | 2021 +0.4; 2022 +0.7; 2023 -0.4; 2024 +0.8; 2025 -1.0; 2026 +0.1 | closed: z 0.535 < 2.0 |
| top-1 TE 2nd | +1.23 | +0.94 | +0.60 | 1.51 | +0.40 | 3.42 | 5.73 | +1.16 | +0.58 | +0.41 | 2.89 | 8 | 224 | 2021 +3.0; 2022 -0.5; 2023 +2.5; 2025 +0.3; 2026 -0.2 | closed: n 8 < 40; z 0.4 < 2.0 |
| top-1 TE 3rd+ | +5.62 | +0.94 | +4.18 | 0.97 | +4.32 | 5.62 | 5.73 | +4.55 | +2.87 | +3.07 | 4.55 | 1 | 224 | 2024 +4.3 | closed: n 1 < 40 |
| top-1 WR 1st | +1.70 | +0.98 | +0.72 | 1.18 | +0.61 | 6.51 | 6.55 | +0.94 | +0.16 | +0.13 | 6.77 | 76 | 1563 | 2021 +0.2; 2022 -0.7; 2023 -1.3; 2024 +0.3; 2025 +1.6; 2026 -0.0 | closed: z 0.608 < 2.0 |
| top-1 WR 2nd | +0.38 | +0.98 | -0.45 | 1.87 | -0.24 | 4.94 | 6.55 | -0.27 | -0.91 | -0.50 | 4.73 | 14 | 1563 | 2021 +1.7; 2022 -0.2; 2024 -2.0; 2025 +0.5; 2026 -0.9 | closed: n 14 < 40; net -0.4502 not > 0.3; z -0.241 < 2.0; season z < -2: 2024 |
| top-1 WR 3rd+ | n/a | +0.98 | n/a | n/a | n/a | n/a | 6.55 | n/a | n/a | n/a | n/a | 0 | 1563 | n/a | closed: n 0 < 40; net None not > 0.3; z None < 2.0 |

## All games since together (diagnostic `all_games`)

| Cell | Blend bias | no-sign bias | Blend net | SE | z | Blend MAE | no-sign MAE | own_model bias | own_model net | z | own_model MAE | n | no-sign n |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| both seats WR+TE | +1.76 | +1.08 | +0.68 | 0.21 | +3.24 | 3.81 | 3.82 | +1.44 | +0.47 | +2.17 | 3.81 | 970 | 13039 |
| both seats WR+TE 1st | +1.84 | +1.08 | +0.77 | 0.23 | +3.29 | 3.86 | 3.82 | +1.52 | +0.54 | +2.23 | 3.88 | 804 | 13039 |
| both seats WR+TE 2nd | +1.27 | +1.08 | +0.22 | 0.44 | +0.51 | 3.53 | 3.82 | +1.05 | +0.10 | +0.22 | 3.51 | 159 | 13039 |
| both seats WR+TE 3rd+ | +3.02 | +1.08 | +1.80 | 0.18 | +10.11 | 4.19 | 3.82 | +2.36 | +1.19 | +6.70 | 3.73 | 7 | 13039 |
| stand-in TE | +1.43 | +0.94 | +0.51 | 0.25 | +2.03 | 2.59 | 2.77 | +1.35 | +0.40 | +1.61 | 2.56 | 352 | 4643 |
| stand-in WR | +2.05 | +1.22 | +0.83 | 0.27 | +3.10 | 4.08 | 3.84 | +1.68 | +0.64 | +2.36 | 4.10 | 477 | 6609 |
| stand-in WR+TE | +1.79 | +1.10 | +0.69 | 0.19 | +3.71 | 3.44 | 3.40 | +1.54 | +0.54 | +2.84 | 3.45 | 829 | 11252 |
| top-1 TE | +1.71 | +0.94 | +0.79 | 1.20 | +0.66 | 5.42 | 5.73 | +1.09 | +0.14 | +0.11 | 5.15 | 51 | 224 |
| top-1 WR | +1.50 | +0.98 | +0.54 | 1.03 | +0.52 | 6.27 | 6.55 | +0.75 | -0.01 | -0.01 | 6.46 | 90 | 1563 |
| top-1 WR+TE | +1.57 | +0.97 | +0.63 | 0.77 | +0.82 | 5.96 | 6.45 | +0.87 | +0.04 | +0.06 | 5.98 | 141 | 1787 |

## Where the Blend's mate trigger acted (diagnostic `trigger_fired`)

Event rows of both seats, WR and TE. Flag = the matrix's `a_mate_key_out` is 1. Condition = flag and 20%+ of the out targets had already missed the team's last game (the trigger's own rule). Acted (registered) = flag and a triggered-recency factor other than 1; the factor can also move for another trigger (QB change, return, new team, play caller, usage jump), so 'acted' is an upper bound on the mate trigger's own reach. For scale, 22.2% of no-sign rows have a factor other than 1.

| Games since | n | flag | condition | acted | any factor ≠ 1 | mean factor where acted |
|---|---|---|---|---|---|---|
| 1st | 804 | 76.9% | 29.3% | 27.2% | 31.1% | 0.998 |
| 2nd | 159 | 95.0% | 95.0% | 43.4% | 46.5% | 0.995 |
| 3rd+ | 7 | 100.0% | 100.0% | 0.0% | 0.0% | n/a |
| all | 970 | 80.0% | 40.6% | 29.7% | 33.4% | 0.997 |

| Event rows | Blend bias | no-sign bias | Blend net | SE | z | Blend MAE | no-sign MAE | own_model bias | own_model net | z | own_model MAE | n | no-sign n |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| trigger acted | +2.01 | +1.08 | +0.94 | 0.44 | +2.12 | 4.34 | 3.82 | +1.72 | +0.74 | +1.61 | 4.32 | 288 | 13039 |
| trigger did not act | +1.65 | +1.08 | +0.58 | 0.23 | +2.57 | 3.59 | 3.82 | +1.33 | +0.36 | +1.56 | 3.60 | 682 | 13039 |

## RB (diagnostic `rb`; carries, 40%+ out; never a gate cell)

| Cell | Blend bias | no-sign bias | Blend net | SE | z | Blend MAE | no-sign MAE | own_model bias | own_model net | z | own_model MAE | n | no-sign n |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| both seats RB | +2.35 | +1.18 | +1.19 | 0.44 | +2.74 | 4.97 | 4.39 | +1.95 | +0.80 | +1.83 | 4.98 | 264 | 5847 |
| stand-in RB | +1.66 | +1.19 | +0.50 | 0.48 | +1.03 | 3.66 | 3.33 | +1.40 | +0.32 | +0.66 | 3.70 | 137 | 3797 |
| top-1 RB | +3.11 | +1.17 | +1.94 | 0.74 | +2.64 | 6.38 | 6.35 | +2.54 | +1.32 | +1.78 | 6.37 | 127 | 2050 |
| stand-in RB 1st | +1.65 | +1.19 | +0.47 | 0.67 | +0.70 | 3.71 | 3.33 | +1.40 | +0.30 | +0.45 | 3.77 | 95 | 3797 |
| stand-in RB 2nd | +1.26 | +1.19 | +0.13 | 0.68 | +0.19 | 3.03 | 3.33 | +0.98 | -0.07 | -0.10 | 3.07 | 37 | 3797 |
| stand-in RB 3rd+ | +4.73 | +1.19 | +3.76 | 2.07 | +1.82 | 7.33 | 3.33 | +4.54 | +3.63 | +1.81 | 7.04 | 5 | 3797 |
| top-1 RB 1st | +3.67 | +1.17 | +2.52 | 0.85 | +2.98 | 6.45 | 6.35 | +3.12 | +1.91 | +2.23 | 6.49 | 97 | 2050 |
| top-1 RB 2nd | +1.35 | +1.17 | +0.14 | 1.52 | +0.10 | 6.60 | 6.35 | +0.67 | -0.58 | -0.40 | 6.37 | 27 | 2050 |
| top-1 RB 3rd+ | +0.77 | +1.17 | -0.52 | 1.72 | -0.30 | 2.20 | 6.35 | +0.48 | -0.79 | -0.42 | 2.48 | 3 | 2050 |

## Coverage and limits

- **Served frame** (`scripts/dev/stage6/cuts.py frame`, store basecheap `.cache/blend/wf` and `mat`): WR 13479 rows, MAE 4.4438, first week 2021 week 2; TE 8084 rows, MAE 2.9318, first week 2021 week 2; RB 7967 rows, MAE 4.4445, first week 2021 week 2.

| Position | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| WR rows (MAE) | 2375 (4.543) | 2240 (4.445) | 2407 (4.310) | 2286 (4.494) | 2304 (4.309) | 1867 (4.595) |
| TE rows (MAE) | 1337 (3.031) | 1411 (2.844) | 1328 (2.899) | 1385 (2.933) | 1420 (2.975) | 1203 (2.910) |
| RB rows (MAE) | 1370 (4.758) | 1443 (4.341) | 1366 (4.099) | 1339 (4.337) | 1380 (4.667) | 1069 (4.473) |

**Pack rows with no served number (left out), by season: lost / rows.**

| Rows | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | all |
|---|---|---|---|---|---|---|---|
| RB stand-in, key mate out | 0 / 38 | 0 / 20 | 1 / 25 | 0 / 22 | 0 / 18 | 0 / 15 | 1 / 138 |
| RB stand-in, no sign | 0 / 653 | 2 / 727 | 7 / 682 | 1 / 669 | 0 / 710 | 0 / 366 | 10 / 3807 |
| RB top-1, key mate out | 0 / 36 | 0 / 17 | 1 / 27 | 0 / 23 | 0 / 14 | 0 / 11 | 1 / 128 |
| RB top-1, no sign | 0 / 339 | 0 / 368 | 0 / 362 | 0 / 371 | 0 / 389 | 0 / 221 | 0 / 2050 |
| REC stand-in, key mate out | 0 / 132 | 0 / 153 | 0 / 97 | 0 / 182 | 0 / 165 | 0 / 100 | 0 / 829 |
| REC stand-in, no sign | 0 / 1643 | 0 / 1874 | 0 / 2248 | 0 / 2057 | 0 / 2061 | 0 / 1369 | 0 / 11252 |
| REC top-1, key mate out | 0 / 22 | 0 / 26 | 0 / 16 | 0 / 33 | 0 / 27 | 0 / 17 | 0 / 141 |
| REC top-1, no sign | 0 / 265 | 0 / 306 | 0 / 355 | 0 / 326 | 0 / 323 | 0 / 212 | 0 / 1787 |

- Join on (season, week, gsis): 0 joined rows carry a different team in the frame; 0 differ in actual points by more than 0.05.
- WR/TE events: 141 team-weeks in the pack, 141 with at least one served row; by game since: 1st 118, 2nd 22, 3rd+ 1.
- The share is read over the team's last four games, so it fades as the man stays out (after four missed games it is 0): a 3rd+ game with 20%+ still showing is rare, and those cells are thin.
- Played rows only: a number exists only for players who played, so bias and pick-right read them.
- The stand-in is a share-rank proxy (not the team's top-1 present, prior share under the starters' 75th percentile, nested), not real league rosters.
- Twelve looks at z 2: the gate only buys the test; an open cell is not a finding.
- The no-sign baseline against itself is exactly 0 in every season (asserted in the run).

## Readings taken where the registration is silent

- Bootstrap: team-games are resampled within their season (the baseline is per season), one stream of 1,000 resamples per cell from the registered seed; the Blend's and own_model's numbers share the draws; season z uses that season's nets from the same draws. Only team-games holding a row of the cell or of its baseline are in the draw. A resample (or a season of one) that draws no row of the cell is dropped from that list: every resample was kept for the pooled reading of every cell with 40+ rows, but in a cell that rests on one or two team-games (every 3rd+ cell, and single seasons of the 2nd-game cells) the event side barely varies, the SE is the baseline's alone and the z is not a reading. None of those cells has 40 rows.
- A season with too few rows to have a z (no SE) cannot block a cell.
- Top-1 seat: the pack's share_rank 1 (top-1 present by prior share), played, with own_model's number, any prior share (no cap); its baseline is the top-1 seat of no-sign team-weeks, same position and season.
- Stand-in rows use the nested cap (season Y's cap from seasons before Y), as the lead's rows did.
- Largest-share absent teammate: the largest known-out share (out_row, no_row, res_roster, out_report); ties go to the lower gsis. 'Preceding games' are the team's earlier team-weeks of the group in the pack that season, in week order (a bye is not a game).
- Pooled cells of more than one position or seat take each row less the baseline of its own season, position and seat.
- Pick-right: round 2's MATE pairing on the stand-in rows (each pair its own group, formed within season, week and position; other teams only); 'close' is read on the Blend's number, and own_model's rate is on the same pairs. The difference's SE is a bootstrap of weeks (season, week), 1,000, same seed.
- trigger_fired pools both seats and both positions; the frame's factor is the trig column at today's QB_LEAN_DELTA (0.08).
- RB: the same seats and since buckets on the RB group (cap nested on RB starters), event s >= 0.40.

## Stage 2: the vacated-usage lean (primary `mate_gap_lean / nested_w`)

Research only: nothing live changed; the switch module is OFF. Code: `scripts/dev/mategap/lean.py` (`frame`, `score`, `report`); tests `tests/test_mategap.py` (Stage 2 helpers) and `tests/test_derived_mategap.py`. Numbers: `reports/research_mate_gap.json` key `stage2`. Order kept: frame code committed (3767d4b1), scoring code committed, then one scoring run that recorded all five variants, then the verdicts.

### Verdict

**Adopted on the sound path, by the letter of the rule, with a nil effect.** Wired OFF only (`scripts/derived_mategap.py`, `ON = frozenset()`, W 0.1, the two open cells).

- **Miss size (MAE, all served WR+TE rows, n 21563):** gain -0.00005 a row (SE 0.00031, z -0.17; -0.001% of the error). On the 562 rows it moved: -0.0019 a row (z -0.16).
- **Pick-right on close pairs (served numbers within 3, groups season x week x position):** 59.824% before, 59.826% after on the same 489,866 pairs: +0.002 points (z +0.22, weeks bootstrap). On the 28,537 close pairs that hold a leaned row: 60.70% against 60.74% (+0.03 points, z +0.22).
- Paths: 2-SE fails (pooled gain not above 2 SE (z -0.17); pooled gain under 0.5% of the error (-0.0%)); small win fails (pooled gain not above 2 SE (z -0.17)); sound passes (pooled z -0.17 and moved-row z -0.16 both >= -1; no season below z -2; wins or ties in 5 of 6). Expected realised gain: -0.0%.
- **The derived w is 0.1 and it sits on the grid's lower edge.** The control (w 0) wins 43% of team-season resamples against 0.1's 46%, and the WR cell's own optimum is 0. A grid below 0.1 (0.05, 0.025) would be a new registration for a later job; on these numbers it could not show a gain worth having either.
- Why it does so little: V is a noisy number. On the 686 leaned rows V averages 4.46 against the served 3.47 and actual 5.33, so it points the right way, but its own MAE is 3.92 against the served number's 3.45. Leaning closes part of the level miss (Stage 1's net under-shoot) and gives it back in spread: at w 0.5 the bias on the WR cell falls from +2.16 to +1.91 and MAE gets worse. Stage 1 warned of this: the event rows' MAE was already the same as with no teammate out.

**Recommendation to the chief of staff:** keep it OFF. It passes only because the sound path admits a change that does no harm; it does no good either.

### MAE gain by season (served = A, leaned = B; + = the lean better; paired, SE clustered by team-game)

| Variant | w by season | pooled gain | z | 2021 gain (z) | 2022 gain (z) | 2023 gain (z) | 2024 gain (z) | 2025 gain (z) | 2026 gain (z) | moved n | moved-row gain (z) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| nested_w (primary) | 0, 0.1, 0.1, 0.1, 0.1, 0.1 | -0.00005 | -0.17 | +0.00000 (+0.00) | -0.00015 (-0.16) | -0.00063 (-1.15) | +0.00061 (+0.54) | +0.00008 (+0.10) | -0.00024 (-0.42) | 562 | -0.0019 (-0.16) |
| w_0.1 | 0.1, 0.1, 0.1, 0.1, 0.1, 0.1 | +0.00008 | +0.23 | +0.00077 (+0.88) | -0.00015 (-0.16) | -0.00063 (-1.15) | +0.00061 (+0.54) | +0.00008 (+0.10) | -0.00024 (-0.42) | 672 | +0.0027 (+0.24) |
| w_0.25 | 0.25, 0.25, 0.25, 0.25, 0.25, 0.25 | -0.00054 | -0.64 | +0.00074 (+0.37) | -0.00175 (-0.77) | -0.00183 (-1.38) | +0.00098 (+0.34) | -0.00012 (-0.06) | -0.00127 (-0.93) | 672 | -0.0166 (-0.60) |
| w_0.5 | 0.5, 0.5, 0.5, 0.5, 0.5, 0.5 | -0.00291 | -1.75 | -0.00052 (-0.14) | -0.00640 (-1.39) | -0.00491 (-1.79) | -0.00032 (-0.06) | -0.00124 (-0.29) | -0.00409 (-1.46) | 672 | -0.0922 (-1.72) |
| control | 0, 0, 0, 0, 0, 0 | +0.00000 | +0.00 | +0.00000 (+0.00) | +0.00000 (+0.00) | +0.00000 (+0.00) | +0.00000 (+0.00) | +0.00000 (+0.00) | +0.00000 (+0.00) | 0 | n/a |

MAE before is the served number's, per season: 2021 3.9980, 2022 3.8262, 2023 3.8082, 2024 3.9047, 2025 3.8005, 2026 3.9344. The control moves no row and scores exactly 0 in every season (asserted in the run).

### Pick-right on close pairs, before against after (close read on the served number; same pairs)

| Variant | Season | close pairs | before | after | after - before (points) | z | pairs with a leaned row | before | after | difference | z |
|---|---|---|---|---|---|---|---|---|---|---|---|
| nested_w | 2021-26 | 489,866 | 59.82% | 59.83% | +0.002 | +0.22 | 28,537 | 60.70% | 60.74% | +0.03 | +0.22 |
| nested_w | 2021 | 83,716 | 59.39% | 59.39% | +0.000 | n/a | 0 | n/a | n/a | n/a | n/a |
| nested_w | 2022 | 81,995 | 60.31% | 60.32% | +0.009 | +0.33 | 5,951 | 60.44% | 60.55% | +0.12 | +0.31 |
| nested_w | 2023 | 86,352 | 59.53% | 59.51% | -0.019 | -0.77 | 4,611 | 61.42% | 61.07% | -0.35 | -0.83 |
| nested_w | 2024 | 82,967 | 60.46% | 60.46% | -0.001 | -0.08 | 7,644 | 62.18% | 62.17% | -0.01 | -0.08 |
| nested_w | 2025 | 83,940 | 59.48% | 59.52% | +0.042 | +1.51 | 6,715 | 59.80% | 60.32% | +0.52 | +1.84 |
| nested_w | 2026 | 70,896 | 59.80% | 59.77% | -0.021 | -0.82 | 3,616 | 58.81% | 58.39% | -0.41 | -0.87 |
| w_0.1 | 2021-26 | 489,866 | 59.82% | 59.83% | +0.010 | +1.01 | 34,202 | 60.47% | 60.62% | +0.15 | +1.02 |
| w_0.1 | 2021 | 83,716 | 59.39% | 59.44% | +0.048 | +1.81 | 5,665 | 59.28% | 59.99% | +0.71 | +2.30 |
| w_0.1 | 2022 | 81,995 | 60.31% | 60.32% | +0.009 | +0.33 | 5,951 | 60.44% | 60.55% | +0.12 | +0.31 |
| w_0.1 | 2023 | 86,352 | 59.53% | 59.51% | -0.019 | -0.77 | 4,611 | 61.42% | 61.07% | -0.35 | -0.83 |
| w_0.1 | 2024 | 82,967 | 60.46% | 60.46% | -0.001 | -0.08 | 7,644 | 62.18% | 62.17% | -0.01 | -0.08 |
| w_0.1 | 2025 | 83,940 | 59.48% | 59.52% | +0.042 | +1.51 | 6,715 | 59.80% | 60.32% | +0.52 | +1.84 |
| w_0.1 | 2026 | 70,896 | 59.80% | 59.77% | -0.021 | -0.82 | 3,616 | 58.81% | 58.39% | -0.41 | -0.87 |
| w_0.25 | 2021-26 | 489,866 | 59.82% | 59.81% | -0.009 | -0.46 | 34,202 | 60.47% | 60.35% | -0.12 | -0.45 |
| w_0.25 | 2021 | 83,716 | 59.39% | 59.44% | +0.049 | +1.09 | 5,665 | 59.28% | 60.01% | +0.72 | +1.20 |
| w_0.25 | 2022 | 81,995 | 60.31% | 60.28% | -0.030 | -0.71 | 5,951 | 60.44% | 60.01% | -0.42 | -0.69 |
| w_0.25 | 2023 | 86,352 | 59.53% | 59.47% | -0.058 | -1.18 | 4,611 | 61.42% | 60.33% | -1.08 | -1.28 |
| w_0.25 | 2024 | 82,967 | 60.46% | 60.44% | -0.016 | -0.39 | 7,644 | 62.18% | 62.01% | -0.17 | -0.38 |
| w_0.25 | 2025 | 83,940 | 59.48% | 59.53% | +0.046 | +0.97 | 6,715 | 59.80% | 60.38% | +0.58 | +1.01 |
| w_0.25 | 2026 | 70,896 | 59.80% | 59.75% | -0.048 | -1.12 | 3,616 | 58.81% | 57.87% | -0.94 | -1.17 |
| w_0.5 | 2021-26 | 489,866 | 59.82% | 59.75% | -0.078 | -2.42 | 34,202 | 60.47% | 59.35% | -1.12 | -2.36 |
| w_0.5 | 2021 | 83,716 | 59.39% | 59.43% | +0.038 | +0.45 | 5,665 | 59.28% | 59.85% | +0.56 | +0.46 |
| w_0.5 | 2022 | 81,995 | 60.31% | 60.25% | -0.060 | -0.68 | 5,951 | 60.44% | 59.61% | -0.82 | -0.64 |
| w_0.5 | 2023 | 86,352 | 59.53% | 59.36% | -0.168 | -2.23 | 4,611 | 61.42% | 58.27% | -3.15 | -3.01 |
| w_0.5 | 2024 | 82,967 | 60.46% | 60.33% | -0.131 | -2.32 | 7,644 | 62.18% | 60.75% | -1.43 | -2.35 |
| w_0.5 | 2025 | 83,940 | 59.48% | 59.46% | -0.019 | -0.21 | 6,715 | 59.80% | 59.56% | -0.24 | -0.18 |
| w_0.5 | 2026 | 70,896 | 59.80% | 59.66% | -0.135 | -1.78 | 3,616 | 58.81% | 56.15% | -2.66 | -2.13 |

Read on each number's own close set (`pairwise.hit_rate` run on before and on after separately), nested_w: 59.824% of 489,866 against 59.820% of 489,820 (-0.004 points, z -0.43). w 0.5 is the only variant that moves pick-right measurably, and it moves it down (-0.078 points, z -2.42).

### The three readings (derivation_protocol.md section 1), on the leaned rows

- **Nested walk-forward pick:** 2021 0, 2022 0.1, 2023 0.1, 2024 0.1, 2025 0.1, 2026 0.1. The value 2021-25 picks for 2026: **0.1**.
- **Pooled optimum:** 0.1; team-season bootstrap (92 team-seasons, 1,000 resamples, 0 included as the control) 5th-95th percentile 0 to 0.25; share of resamples won: 0.0 42.6%, 0.1 45.9%, 0.25 11.1%, 0.5 0.4%.
- **Plateau centre** (median of grid values within 1 SE of the best): 0.1. Curve, gain a leaned row (z): w 0.1 +0.0027 (+0.24), w 0.25 -0.0163 (-0.60), w 0.5 -0.0903 (-1.72).
- **On the grid's edge:** yes, 0.1 is the lowest registered value, and 0 (the control) is inside the interval. Per section 3 an edge is never the answer; extending the grid is a new registration.
- **By cell** (section 2; both cells are under ~300 rows or near it, so they borrow the pooled value): standin TE 1st n 292, optimum 0.1 (control wins 31%); standin WR 1st n 394, optimum 0 (control wins 56%). WR's optimum is 0, TE's 0.1; the difference is far inside 2 SE, so one pooled value.

### Rows and inputs

- Leaned rows: 686 (stand-in WR 1st 394, stand-in TE 1st 292); by season 2021 111, 2022 122, 2023 91, 2024 155, 2025 134, 2026 73. Under nested_w the 2021 rows are served unchanged, so 562 rows moved; at a fixed w 672 move (14 rows have served 0 and V 0: no prior share).
- **T (projected team volume):** own_model's `History.team_recent(team, season, week)['tgt']` (the team's RB/WR/TE targets a game over its last four played games, point in time) x the expected starter's volume index `om_qvol`: the quantity own_model multiplies by the share for expected targets. Recovered per row as `om_xtgt_cq / om_tsh_c` (WR) and `om_xtgt_q / om_tsh` (TE) from the Blend matrices. Sources: {'team_week': 38, 'row': 648}; a row with share 0 takes its team-week's value from another row (the value is team-level: largest spread within a team-week 8e-06). The registered fallback (`t_vol_att_g_l4`) was never needed. It is targets, not pass attempts: the number own_model's expected targets use.
- **ppt:** `p_rec_pts_per_tgt_s_shr` on every leaned row ({'s_shr': 686}); the `_c_shr` and walk-forward-mean fallbacks were never needed.
- V's parts on the leaned rows (means): prior share 0.0533, extra 0.0284, T 31.83, ppt 1.711.
- Present players (for the extra share's denominator) = the pack's REC players not in the event's known-out list; a surprise inactive (dnp_row) counts as present, as Stage 1 counted him.

### Every variant run

One scoring run, all five registered variants (registered at 94fecad3, results recorded after): nested_w (primary), w_0.1, w_0.25, w_0.5, control. No other variant was run. The diagnostics are refused by the registry check (not the primary), as registered.

### What switching on would need

- As built it is a post-model lean on the served number for two cells: no FIELDS_VERSION bump, no blend-train rebuild. The live path would need the games-since counter, the event's known-out shares and the stand-in seat at build time, then `derived_mategap.lean`; none is wired.
- As a Blend input instead (V, or prior share + extra and the games-since bucket, beside the `a_mate_*` columns) it changes Blend inputs: the owner's approval, a FIELDS_VERSION bump and a training rebuild.
- `tests/test_derived_mategap.py` belongs in `OFFLINE_TESTS` (`.github/workflows/board.yml`); this job may not touch `.github`, so the chief of staff adds it.

### Limits

- Close pairs that hold a leaned row are about 6% of close pairs; a pick-right effect on the whole board could not be larger than a few hundredths of a point.
- TE 1st only just opened the gate (z 2.05 on the registered seed).
- The lean's weight grid was registered as 0.1, 0.25, 0.5; the optimum on its lower edge is reported, not extended.
- Rows are the pack's seats joined to the walk-forward served frame; the live recipe could differ in detail (the constants of the day are cuts.py's).

## Review note (independent review, 24 Dec 2026)

Reviewer did not build this. Nothing was fixed: no blocking finding. This section is written by hand; `measure.py report` or `lean.py report` re-writes the file and would drop it.

**Checked, all pass**

1. Registry order: `reg.py` and the ten registrations are commit 94fecad3, before any scoring code (182bfbe0 onward). One primary (`mate_gap_lean / nested_w`). Each of the ten result lines names a registration made earlier; Stage 1's five were recorded at 20:51 UTC, Stage 2's five at 20:57 UTC in one run, after the gate opened. Every variant run is in the report.
2. Reproduced from the stores: the three cuts frames rebuilt with `stage6/cuts.py frame` are identical array for array; `measure.py join`, `run`, `lean.py frame`, `score` and both `report` commands then give `research_mate_gap.json` and this file byte for byte (`git diff` empty), the bootstrap included (seeded).
3. Row sets: the lead reproduces on own_model before any served number is read (n 423, +1.9623 against +1.1362). Events use s >= 0.20 with `keyshare/rows.eligible2` and `score.r2_cap` (imported, not copied). The no-sign baseline is keyed by season, position and seat. The games-since counter matches an independent brute-force count on every REC team-week of the pack (0 mismatches; 118 / 22 / 1 events in the 1st / 2nd / 3rd+ buckets) and three hand-read events: GB 2021 Week 8 (1st game), LA 2024 Week 5 (out Weeks 3, 4, 5: 3rd), TEN 2021 Week 12 (out Week 4, played Weeks 5 to 11, out again: 1st).
4. Gate: applied literally from `lib.gate_cell` (40 rows, net over +0.3, z at least 2, no season under z -2); the constants are those registered and no cell, bucket or floor moved after the numbers.
5. Point in time: prior share and absent shares are the pack's (known-out classes only); T is own_model's `team_recent` x `om_qvol` (earlier played games); ppt is the feature store's season-to-date rate shrunk to last season's league rate; no same-week stat. The nested w for a season reads earlier seasons only, 2021 is unchanged, the control is exactly 0 in every season, SEs are clustered by team-game, and `protocol.verdict` gets the per-season comparison with the primary's registry entry; 2026 is one season among six.
6. Pick-right: Stage 1 uses `pairwise.hit_rate`; Stage 2's tally uses `pairwise.hit` and its before and after rates equal `pairwise.hit_rate` run directly on the frame (59.824% of 489,866 and 59.820% of 489,820). It leads both verdict sections beside the miss size, pooled and by season, before n.
7. Switch: `ON` is empty, no build path imports `derived_mategap`, off returns the served number exactly. Five hand mutations (ignore the switch, switch on, ignore the cell, W 0.25, no floor at 0) each fail `tests.test_derived_mategap`; restored.
8. Tests: 27 tests pass with and without numpy; `gate.py --no-numpy --extra tests.test_mategap tests.test_derived_mategap`: 3,955 tests OK (89 skipped). No don't-touch file in the diff since 94fecad3; the tree is clean.
9. Report: says the Blend does not already price it, states the limits, and the wiring note is right (a post-model lean needs no FIELDS_VERSION bump; a Blend input would).

**Not blocking, for the chief of staff**

- The registered verdict subset is "the leaned rows" (686); the code passes the rows the lean moved (562, 2021 and the 0-and-0 rows left out). On all 686 the z is -0.16 as well, so the verdict is the same.
- Stage 2's lead pick-right line is the same-pairs reading (+0.002 points, z +0.22). The literal `pairwise.hit_rate` before against after, each on its own close set, is -0.004 points (z -0.43); it is in the Stage 2 pick-right section, not the lead. Both are nil.
- The TE 1st cell is seed-dependent: over eleven seeds its z runs 1.96 to 2.06 and it opens on 7 of 11 (the WR cell opens on all 11, z 3.0 to 3.2). It is open on the registered seed, as registered.
- Which cells are leaned was chosen on all six seasons, the scored ones included (as registered: the gate only buys the test). That favours the lean, and it still shows nothing.
- The sound path's "5 of 6 seasons won or tied" counts 2021, a forced tie; the lean is worse in 3 of the 5 seasons it moved. Adoption here is the letter of the rule with a gain of nil; keeping it OFF is the right recommendation.
- The pack starts at Week 2, so a man out from Week 1 can read as a 1st game in Week 2 (5 event team-weeks are in Week 2).
- `tests/test_derived_mategap.py` and `tests/test_mategap.py` are not in `OFFLINE_TESTS` (`.github/workflows/board.yml`).
