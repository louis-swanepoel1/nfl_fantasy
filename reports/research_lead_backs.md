# Lead backs by condition: the gap on the version 21 served RB number (26 Dec 2026)

Branch `claude/lead-backs`. Script: `scripts/research_lead_backs.py` (`register`, `measure`, `wind_extra`).
Registry: `reports/registry/lead_backs.jsonl` (pre-registered in 65fbed6b, before any measurement). Gate file:
`reports/runs/lead-backs/t1-gate.json`. Backlog O7 and "Lead backs by week". Task T1; nothing live changed; no
variant scored.

## Result

**No lead-back gap above 2 SE pooled remains on the version 21 served number; stopped.**

- **The gate (registered, `gap_gate`): no cell is open.** Lead rows (`om_lead` >= 0.5, 2,809 rows), share scoring
  over the number, cell minus its reference, pooled 2021-26: strong wind -1.2 points of share (z -0.3, 169 rows,
  thin), indoor +1.3 (z +0.6), Weeks 5-12 +2.2 (z +1.2), Weeks 13+ +0.4 (z +0.2). The bar was |z| >= 2.
- **Miss size.** Lead backs: MAE 6.37, median leftover +0.18 points, 51.0% over the number. Every RB row: MAE
  4.4476 on 7,967 rows, median leftover 0.00.
- **No season holds a sign.** Strong wind is under the reference in 2021-24 and well over it in 2025 (+18.5 points
  of share, z +2.5, 36 rows); indoor swings -4.4 to +7.1; Weeks 5-12 is above in all six seasons but never past
  z 1.2.
- **Indoor is a gap in the mean only** (+0.82 points given the number, z +2.3; above-rate z +0.6). That is a
  `mean_pts` question (team totals, win %, ranges), not a reason to move the median number.
- **Outside the gate:** on the week's top 24 by the served number, Weeks 5-12 is 5.6 points of share over its
  reference (z +2.8) and Weeks 13+ 4.3 under (z -2.0). The registered lead group is `om_lead`, where both are
  level, so the gate stays shut. A top-24 week-band idea would be a new idea under a new name.
- **Per the registration, the project stops here:** the primary `lead_cell_offset` and the diagnostics are not
  scored and nothing is wired.

## Frame

| | |
|---|---|
| Matrix | own_model `FIELDS_VERSION` 21, `wrcarry_on/arms/WRC21/.cache/blend/mat/mat_RB.npz` (11,959 rows) |
| Walk-forward series | the shipped one: `origin/blend-train` ca55a27d ("Blend exports as of 2026 week 16"), `wf/RB.json.gz`, `inputs.fields` 21; its keys cover all 7,967 graded rows |
| Served number | `scripts/dev/rainx/rainx.py` `frame`: R3 where it differs, else E3, each plus its walk-forward median shift, leaned to the Base |
| Graded rows 2021-26 | 7,967 (2026 through Week 15) |
| Served MAE | **4.4476** (sanity band 4.40-4.50; `reports/rb_split_on.md` 4.447) |
| Lead rows | 2,809 (35% of graded rows) |

The arm's own walk-forward file gives MAE 4.4477 on the same rows (largest difference in a member series 0.19
points, mean 0.0006).

## 1. The gate: lead rows (`om_lead` >= 0.5)

Above-rate = share of rows scoring over the number. Difference = cell minus reference, in points of share, from a
regression of the over flag on the cell flags, SEs clustered by team-game. Wind cells against outdoor rows with
known wind under 15 mph (1,650 lead rows); a week band against the other week bands. Mean leftover = points
regressed on the number and the cell flags.

| Cell | Rows | Above-rate | Reference | Difference | z | Median leftover, cell / reference | Mean leftover given the number | MAE, cell / reference |
|---|---|---|---|---|---|---|---|---|
| wind15 | 169 (thin) | 49.1% | 50.4% | -1.2 | **-0.32** | -0.47 / +0.08 | -0.96 (z -1.74) | 5.64 / 6.26 |
| indoor | 871 | 51.7% | 50.4% | +1.3 | **+0.63** | +0.32 / +0.08 | +0.82 (z +2.29) | 6.75 / 6.26 |
| wk5_12 | 1,312 | 52.2% | 50.0% | +2.2 | **+1.21** | +0.44 / -0.00 | +0.53 (z +1.71) | 6.60 / 6.16 |
| wk13 | 930 | 51.3% | 50.9% | +0.4 | **+0.21** | +0.19 / +0.17 | -0.45 (z -1.39) | 6.20 / 6.45 |

**By season** (difference in points of share, z, cell rows; 2026 is one season)

| Cell | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| wind15 | -8.0 (z -1.0, n 46) | -1.4 (z -0.2, n 37) | -18.2 (z -2.0, n 24) | -6.8 (z -0.6, n 24) | +18.5 (z +2.5, n 36) | n 2 |
| indoor | -4.4 (z -0.9, n 136) | +1.4 (z +0.3, n 148) | -2.3 (z -0.5, n 146) | +5.6 (z +1.2, n 170) | +7.1 (z +1.4, n 158) | -0.3 (z -0.1, n 113) |
| wk5_12 | +2.3 (z +0.5, n 218) | +5.4 (z +1.2, n 219) | +1.8 (z +0.4, n 224) | +0.6 (z +0.1, n 224) | +0.7 (z +0.2, n 216) | +3.6 (z +0.7, n 211) |
| wk13 | -1.3 (z -0.3, n 161) | -3.7 (z -0.8, n 173) | +3.1 (z +0.7, n 177) | -0.6 (z -0.1, n 171) | -0.5 (z -0.1, n 168) | +7.5 (z +1.3, n 80) |

**All lead rows by season**

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Pooled |
|---|---|---|---|---|---|---|---|
| Rows | 473 | 487 | 497 | 489 | 478 | 385 | 2,809 |
| Above-rate | 52.4% | 50.9% | 53.9% | 50.1% | 49.2% | 49.1% | 51.0% |
| Median leftover | +0.49 | +0.15 | +0.84 | +0.06 | -0.16 | -0.03 | +0.18 |
| MAE | 6.45 | 6.32 | 6.31 | 6.18 | 6.64 | 6.30 | 6.37 |

**Wind bands and Weeks 1-4, lead rows** (bands against outdoor 0-10 mph; Weeks 1-4 against the other weeks)

| Band | Rows | Above-rate | Difference | z | Median leftover | Mean leftover given the number | MAE |
|---|---|---|---|---|---|---|---|
| 0-10 mph | 1,291 | 50.3% | reference | | +0.07 | | 6.28 |
| 10-15 | 359 | 50.4% | +0.1 | +0.02 | +0.14 | +0.21 (z +0.44) | 6.18 |
| 15-20 | 135 (thin) | 49.6% | -0.7 | -0.16 | -0.40 | -1.07 (z -1.73) | 5.57 |
| 20+ | 34 (thin) | 47.1% | -3.3 | -0.39 | -0.60 | -0.28 (z -0.26) | 5.92 |
| Weeks 1-4 | 567 | 47.8% | -4.0 | -1.76 | -0.26 | -0.19 (z -0.53) | 6.09 |
| Unknown wind | 119 (thin) | 58.0% | not compared | | +1.90 | | 6.04 |

## 2. The same cells on other groups (reported, not read by the gate)

| Group, cell | Rows | Above-rate | Reference | Difference | z | Median leftover, cell / reference | Mean leftover given the number | MAE, cell / reference |
|---|---|---|---|---|---|---|---|---|
| Top 24, wind15 | 143 (thin) | 44.1% | 49.5% | -5.5 | -1.26 | -0.94 / -0.06 | -1.53 (z -2.59) | 5.52 / 6.58 |
| Top 24, indoor | 769 | 52.9% | 49.5% | +3.4 | +1.55 | +0.76 / -0.06 | +0.86 (z +2.24) | 6.90 / 6.58 |
| Top 24, wk5_12 | 1,152 | 53.5% | 47.9% | +5.6 | +2.79 | +0.70 / -0.26 | +0.95 (z +2.78) | 6.93 / 6.33 |
| Top 24, wk13 | 792 | 47.7% | 52.0% | -4.3 | -2.02 | -0.32 / +0.44 | -0.93 (z -2.63) | 6.29 / 6.79 |
| Top 12, wind15 | 67 (thin) | 43.3% | 47.8% | -4.5 | -0.70 | -0.80 / -0.42 | -2.16 (z -2.40) | 5.64 / 7.02 |
| Top 12, indoor | 409 | 53.3% | 47.8% | +5.5 | +1.78 | +1.04 / -0.42 | +1.48 (z +2.51) | 7.73 / 7.02 |
| Top 12, wk5_12 | 576 | 52.3% | 47.5% | +4.7 | +1.65 | +0.61 / -0.45 | +1.34 (z +2.51) | 7.61 / 6.77 |
| Top 12, wk13 | 396 | 45.7% | 51.9% | -6.2 | -2.03 | -1.06 / +0.41 | -1.97 (z -3.67) | 6.70 / 7.42 |
| All RB, wind15 | 489 | 47.0% | 48.5% | -1.5 | -0.66 | -0.07 / +0.00 | -0.44 (z -1.56) | 4.15 / 4.46 |
| All RB, indoor | 2,458 | 48.0% | 48.5% | -0.5 | -0.42 | +0.00 / +0.00 | +0.09 (z +0.57) | 4.47 / 4.46 |
| All RB, wk5_12 | 3,727 | 48.0% | 48.7% | -0.7 | -0.65 | -0.02 / +0.00 | +0.03 (z +0.20) | 4.53 / 4.38 |
| All RB, wk13 | 2,860 | 48.4% | 48.4% | +0.0 | +0.01 | +0.00 / -0.02 | -0.09 (z -0.66) | 4.26 / 4.55 |

**Top 24 by season** (difference in points of share, z, rows)

| Cell | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| wind15 | -11.8 (z -1.3, n 40) | -9.6 (z -1.1, n 31) | -16.2 (z -1.7, n 20) | -9.1 (z -0.8, n 19) | +12.2 (z +1.5, n 31) | n 2 |
| indoor | +1.5 (z +0.3, n 135) | +2.5 (z +0.5, n 122) | +3.3 (z +0.6, n 132) | +3.8 (z +0.8, n 149) | +6.7 (z +1.3, n 133) | +1.4 (z +0.2, n 98) |
| wk5_12 | +8.6 (z +1.7, n 192) | +12.2 (z +2.5, n 192) | +3.6 (z +0.7, n 192) | +2.7 (z +0.6, n 192) | +3.8 (z +0.8, n 192) | +2.4 (z +0.4, n 192) |
| wk13 | -9.1 (z -1.8, n 144) | -8.5 (z -1.7, n 144) | +1.3 (z +0.3, n 144) | -6.6 (z -1.3, n 144) | -2.8 (z -0.5, n 144) | +1.8 (z +0.3, n 72) |

**Top 12 by season**

| Cell | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| wind15 | -14.8 (z -1.1, n 15) | +0.0 (z +0.0, n 16) | -35.5 (z -2.8, n 8) | +7.7 (z +0.4, n 9) | +2.9 (z +0.3, n 17) | n 2 |
| indoor | +7.3 (z +1.0, n 74) | +4.8 (z +0.6, n 68) | +4.3 (z +0.6, n 65) | +9.8 (z +1.4, n 78) | -0.7 (z -0.1, n 71) | +7.2 (z +0.8, n 53) |
| wk5_12 | +12.8 (z +1.9, n 96) | +14.3 (z +2.1, n 96) | -1.3 (z -0.2, n 96) | -9.6 (z -1.4, n 96) | +7.9 (z +1.1, n 96) | +2.8 (z +0.4, n 96) |
| wk13 | -20.1 (z -2.9, n 72) | -7.6 (z -1.1, n 72) | +1.6 (z +0.2, n 72) | +5.6 (z +0.7, n 72) | -10.7 (z -1.5, n 72) | -3.8 (z -0.4, n 36) |

- The top 24 overlaps the lead rows but is not the same group (2,376 against 2,809 rows). Its week-band gap is
  carried by 2021 and 2022; from 2023 on no season passes z 0.8 in Weeks 5-12.
- Top 24 wind bands: 15-20 mph 46.1% over (z -0.7, 115 rows), 20+ 35.7% (z -1.5, 28 rows); both thin. The mean
  is 1.5 under the number in 15+ (z -2.6), the same reading as `reports/research_strong_wind.md` and again a gap
  in the mean.
- Every RB row: no cell moves the above-rate (|z| under 0.7); 15-20 mph is 0.87 under in the mean (z -3.2).

## 3. Wind coverage

`features.game_weather(game, live=False)`: the schedule's as-played wind, else the Open-Meteo archive fill. The
fill is `data/weather/game_wx.json` (committed, 1,176 games) plus 8 later 2026 games that builds had filled on this
machine, copied to `reports/runs/lead-backs/wind_fill_extra.json` so that `measure` reads committed files only.
Played regular-season games; "not indoor" counts every roof that is not a dome or closed.

| Season | Played | Indoor | Not indoor | Wind from the schedule | From the fill | From neither |
|---|---|---|---|---|---|---|
| 2021 | 272 | 79 | 193 | 182 | 0 | 11 |
| 2022 | 271 | 84 | 187 | 96 | 81 | 10 |
| 2023 | 272 | 81 | 191 | 150 | 30 | 11 |
| 2024 | 272 | 94 | 178 | 173 | 5 | 0 |
| 2025 | 272 | 92 | 180 | 176 | 4 | 0 |
| 2026 (to Week 16) | 228 | 67 | 161 | 44 | 79 | 38 |

- 2021-23: every game with wind from neither is an open retractable roof (PFR records none).
- **2026: 38 games from neither:** 28 outdoor games (Week 13: 6, Week 14: 8, Week 15: 10, Week 16: 4) and 10 open
  retractable roofs. In the frame that is 181 RB rows, 58 of them lead rows; they sit in no wind cell and not in
  the reference.
- **The archive could not be reached for more.** `game_wx.fill` into a scratch copy, 26 Dec about 20:08 SAST: 23
  games were due (Weeks 13-15; Week 16 is inside the archive's 6-day delay) and the host answered 429, "Daily API
  request limit exceeded". Nothing new was filled; `data/weather/game_wx.json` is untouched.
- So 2026 has 2 lead rows in strong wind. The wind cell is read on 2021-25.

## 4. What this means

- The earlier "lead backs 1.5 under in 15+ mph" and "lead backs indoors +0.9" were gaps in the mean, measured on
  the top 24. On the number we are graded on (the median) and on the stack's own lead rows, neither is there.
- The registered offset moves the median of `om_lead` rows in an open cell. With no cell open it has nothing to
  correct.
- **`mean_pts` question, for the backlog:** lead backs indoors average 0.8 points over what the number implies
  (z +2.3), and the top 24 in 15+ mph 1.5 under (z -2.6). Sums (team totals, win %, ranges) read the mean; a test
  there would be its own registered idea.
- **Top-24 week bands** (Weeks 5-12 over, Weeks 13+ under, z +2.8 and -2.0 pooled, carried by 2021-22) is not this
  idea's group. It is recorded here and left for the chief of staff to rank.

## Reproduce

    PY scripts/research_lead_backs.py measure            # prints the gate table; rewrites t1-gate.json (unchanged on a re-run)
    PY scripts/research_lead_backs.py measure --record   # also appends the gap_gate result to the registry (done once)

Needs the version 21 matrix at the scratch path in the script and `origin/blend-train` at ca55a27d.

Owner decisions followed: 23 Dec "We want to be correct as frequently as possible" (miss size and above-rate lead);
24 Dec "2026 should not be the final call every time" (pooled and each season, 2026 one of six); 16 Dec "Keep off
(Recommended)" (the QB and DEF wind layer is untouched). None conflicts with the brief.

## Verdict, variants and review (project manager, 26 Dec 2026)

- **Primary `lead_cell_offset`: not scored, so `protocol.verdict` was never called and there is no adopt verdict.**
  The registered gate stopped the project first (no cell at |z| >= 2). Read as: not adopted, nothing to wire.
- **Miss size and pick-right:** served RB MAE stays 4.4476 on 7,967 graded rows (lead rows 6.37). Close-pair
  pick-right is unchanged because no variant moves any number; it was not measured.
- **Every registered variant:** `gap_gate` run once, result in the registry (no cell open). `lead_cell_offset`
  (primary), `k300`, `k0`, `all_rb`, `top24`, `prop`, `only_wind15`, `only_indoor`, `only_wk5_12`, `only_wk13`,
  `control`: registered at 18:04 UTC (20:04 SAST), none scored, per the stop rule.
- **Tasks:** T1 measured the gate (ef4e38c9). T2 (score) and T3 (wire off) applied the registered stop and wrote
  run records only. No step ran on Opus.
- **Review re-run:** `measure` again prints MAE 4.4476, wind15 z -0.32, indoor z +0.63, wk5_12 z +1.21, wk13
  z +0.21, "open cells: none | mean-only: ['indoor'] | gate file unchanged".
- **Fresh checker:** no gaps. Its runs: the gate reproduced byte for byte; `gate.py --no-numpy` 4,356 tests OK
  (103 skipped); `tests.test_protocol` 51 OK; nothing on the don't-touch list changed.
- **Switches:** none touched or created. Every `data/*_switch.json` is identical to main.
- **Caveats:** the version 21 RB matrix is a scratch file, not committed, so a re-run needs it rebuilt if the
  scratchpad is cleared. 2026 strong wind has 2 lead rows (38 games without wind; Open-Meteo answered 429), so
  the wind cell is a 2021-25 reading.
- **Left as new ideas, for the chief of staff to rank:** the indoor mean-only gap (+0.82 points, z +2.3, a
  `mean_pts` question) and the top-24 week bands (Weeks 5-12 z +2.8, Weeks 13+ z -2.0, carried by 2021-22).
