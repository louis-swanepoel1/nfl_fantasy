# WR's median shift by level: full check (22 Dec 2026)

Owner, 22 Dec 2026, on Stage 6's finding: "Full check now". The layer: `blend_model.LEVEL_SHIFT_POS = ("WR",)`,
on since 16 Dec (`reports/research_mcconkey_gap.md`): this week's WR recipes read a walk-forward median shift by
level (five bands) in place of one constant. Registry `reports/registry/level_shift_full_check.jsonl`; scorer
`scripts/dev/lvlcheck/check.py`. No switch was changed and no code outside the scorer: the owner decides.

## Verdict

- **The table now scores worse than the constant it replaced: all WRs −0.065% (z −2.5),** worse in each of
  2021–25 (−0.19, −0.09, −0.03, −0.06, −0.03), level in 2026 (+0.02%, z 0.4). Top 24: −0.03% (z −0.4), 2026
  +0.13% (z 1.4). Pick-right level (top-24 pairs 58.37% → 58.34%, z −0.6; top 36 and close calls unchanged).
- **Owner's rule ("on unless pooled or targeted-rows z < −2"): pooled z −2.52, so off.** `protocol.verdict` agrees:
  the table passes no path (sound path: "pooled worse beyond noise"; wins or ties in 3 of 6 seasons).
- **Cause, reconciled exactly: the rank member's rebuild on return points, pushed the same day the layer was
  switched on.** The adoption's own script on the adoption's own file reproduces +0.05% (z 1.2) to the digit. On the
  next file (rank member reading `om_ret`, 16 Dec 15:17 SAST) the same script reads −0.03% (z −1.0); the share fix
  and veteran input (17 Dec) take it to −0.05%, rain (19 Dec) to −0.06%. The gain lived only on rank-served rows of
  the old recipe: its learned rank weight for 2025–26 was 0.18 and is now 0.48, which stretches the board on its
  own (top 24 above the constant number 52.4% → 51.4%), and the old recipe's table rose steadily with level
  (−0.39 at 2 points to +0.30 at 15) where today's is half the size and not even ordered (−0.14, −0.30, −0.27,
  −0.11, +0.14). What is left for the table to fit is mostly noise.
- **Not a stale table.** The export's two tables are identical to the ones re-learned here from today's
  walk-forward file's earlier rows, on the recipe they are served on; the weekly training job relearns them every
  run. A stale table (learned on the adoption file's series, applied to today's numbers) would read −0.02%
  (z −0.6), better than the fresh one.
- **Recommendation: switch off** (`blend_model.LEVEL_SHIFT_POS = ()`). No refit form is worth registering today:
  learning each table only on its own recipe's rows is worse (−0.09%, z −3.1), raising-only is level (−0.02%,
  z −0.9). Keep on the watch list: 2026 top 24 still run over the number (55.8% above, median miss +1.6) and the
  table helps them a little (+0.13%, z 1.4); that is the open "starters weighted 2×" line, not this layer.
- **Switching off needs no push and no retrain.** With the switch off `spec_shift` ignores a table on the export
  and the constant (already on every export) serves; the next training run writes none. It needs one line in
  `blend_model.py` and the pinned assertion in `tests/test_wr_rank_member.py` (line 147) turned to `()`; the
  off path is already tested there. Effect on a board: Week 15's 214 WR rows move by 0.07 on average, the top 24
  come down 0.17 (largest 0.29), and no pair of the top 24 changes order.

## Method

- Registered before this scorer ran (one primary, six diagnostics). Stage 6's diagnostic had already shown the
  primary's number, and the adoption script was re-run on the old files (section 2, first table) before the
  registration; neither chose the method, which is the adoption's.
- Primary: this week's served WR number as `blend_model.from_members` orders it (recipe + shift → line and
  QB-change lean → triggered recency), table against constant, rolling origin 2021–26 on today's FIELDS_VERSION 18
  walk-forward file (13,331 graded rows, 2026 to Week 14), identical rows, paired SEs clustered by team-game,
  seasons at equal weight. The frame is Stage 6's, rebuilt here from the files (byte-identical arrays) and equal to
  `blend_model`'s own functions on every row. Targeted rows: each week's top 24 by the constant-served number.
- The layer changes no input and no fitted member, so "rows rebuilt from raw" is the walk-forward file itself;
  nothing was refitted. No graded week has been served with the layer yet inside this frame (on since 16 Dec; the
  frame ends at Week 14), so this is the rolling-origin check, not a live scorecard.

## 1. The registered run

## Primary

- rows 13331; served MAE constant 4.4424, table 4.4455; rows moved 11783, mean |move| 0.081, top 24 mean move +0.119, largest +0.97 / -1.06
- control (the table against itself): 0.0
- table against the constant, all WRs: -0.065% (z -2.5); seasons 2021..2026 %: -0.19 -0.09 -0.03 -0.06 -0.03 +0.02; 2026 +0.017% (z +0.4); per-season z: -1.9 -1.4 -0.7 -1.2 -0.5 +0.4
- targeted rows (top 24 by the constant-served number): -0.025% (z -0.4); seasons -0.10 -0.16 -0.07 +0.12 -0.09 +0.13; 2026 +0.133% (z +1.4)
- protocol.verdict (the table as the change): adopt False, path None, wins or ties 3; 2-SE: ['pooled gain not above 2 SE (z -2.52)', 'pooled gain under 0.5% of the error (-0.07%)', 'wins or ties in 3 of 6 seasons (needs 4)']; small win: ['pooled gain not above 2 SE (z -2.52)', 'wins or ties in 3 of 6 seasons (needs 4)']; sound: ['pooled worse beyond noise (z -2.52)']
- protocol.verdict (switching it off as the change, constant against table): adopt False, path None, wins or ties 6; pooled +0.065% (z +2.5); small win: ['worse on 2026 (-0.0008)']; expected realised 0.0001
- owner's rule (on unless pooled or targeted-rows z < -2): pooled z -2.52, targeted z -0.42 -> OFF

## Views (table against the constant; + = the table is better)

| Rows | n | Pooled | 2021 .. 2026 % | 2026 | Above the number: constant | table |
|---|---|---|---|---|---|---|
| all WR rows | 13331 | -0.065% (z -2.5) | -0.19 -0.09 -0.03 -0.06 -0.03 +0.02 | +0.017% (z +0.4) | 48.8% (median miss +0.00) | 49.0% (median miss +0.00) |
| top 12 (by the constant number) | 1176 | -0.031% (z -0.3) | +0.04 -0.37 +0.01 +0.08 -0.11 +0.16 | +0.156% (z +0.9) | 51.4% (median miss +0.44) | 51.1% (median miss +0.31) |
| top 24 | 2352 | -0.025% (z -0.4) | -0.10 -0.16 -0.07 +0.12 -0.09 +0.13 | +0.133% (z +1.4) | 51.2% (median miss +0.39) | 51.1% (median miss +0.25) |
| top 36 | 3528 | -0.045% (z -0.9) | -0.09 -0.15 -0.15 +0.10 -0.07 +0.08 | +0.084% (z +1.1) | 50.8% (median miss +0.19) | 50.8% (median miss +0.17) |
| outside the top 36 | 9803 | -0.080% (z -3.3) | -0.25 -0.05 +0.05 -0.17 -0.01 -0.03 | -0.029% (z -0.5) | 48.1% (median miss +0.00) | 48.3% (median miss +0.00) |
| served under 4 | 5320 | -0.043% (z -2.3) | -0.11 -0.04 +0.03 -0.09 -0.03 -0.01 | -0.011% (z -0.2) | 46.6% (median miss +0.00) | 46.6% (median miss +0.00) |
| served 4 to 10 | 4704 | -0.087% (z -2.2) | -0.25 -0.05 +0.04 -0.21 +0.02 -0.05 | -0.053% (z -0.6) | 49.8% (median miss -0.03) | 50.3% (median miss +0.03) |
| served 10+ | 3307 | -0.056% (z -1.1) | -0.17 -0.18 -0.14 +0.10 -0.08 +0.11 | +0.113% (z +1.4) | 50.9% (median miss +0.24) | 50.8% (median miss +0.21) |
| rank served | 11573 | -0.073% (z -2.6) | -0.21 -0.08 -0.05 -0.05 -0.05 +0.00 | +0.003% (z +0.1) | 48.8% (median miss +0.00) | 49.0% (median miss +0.00) |
| rank not served | 1758 | -0.013% (z -0.2) | -0.06 -0.21 +0.08 -0.13 +0.08 +0.17 | +0.166% (z +1.0) | 48.9% (median miss +0.00) | 48.9% (median miss +0.00) |
| weeks 2-4 | 2420 | -0.128% (z -2.8) | +0.00 -0.25 -0.31 -0.09 -0.12 +0.00 | +0.001% (z +0.0) | 50.6% (median miss +0.08) | 50.9% (median miss +0.12) |
| weeks 13+ | 4598 | -0.116% (z -2.2) | -0.58 -0.13 +0.04 -0.03 -0.02 +0.02 | +0.017% (z +0.1) | 48.5% (median miss +0.00) | 48.6% (median miss +0.00) |
| Thursday games | 979 | +0.025% (z +0.2) | -0.04 +0.01 +0.10 -0.32 +0.22 +0.18 | +0.181% (z +1.0) | 49.8% (median miss +0.00) | 49.5% (median miss +0.00) |
| Saturday games | 388 | -0.273% (z -1.2) | -0.18 -0.63 +0.10 -0.41 -0.29 n/a | n/a | 48.2% (median miss +0.00) | 48.7% (median miss +0.00) |
| Sunday games | 10914 | -0.053% (z -2.0) | -0.19 -0.08 -0.04 -0.02 -0.01 +0.02 | +0.018% (z +0.4) | 48.9% (median miss +0.00) | 49.0% (median miss +0.00) |
| Monday games | 969 | -0.197% (z -1.5) | -0.50 +0.15 -0.22 -0.01 -0.43 -0.21 | -0.212% (z -1.4) | 47.2% (median miss -0.05) | 47.4% (median miss -0.05) |
| Saturday or Monday | 1357 | -0.247% (z -2.3) | -0.42 -0.26 -0.11 -0.11 -0.39 -0.21 | -0.212% (z -1.4) | 47.5% (median miss -0.00) | 47.8% (median miss -0.00) |
| event: qb_change | 1158 | -0.105% (z -2.2) | -0.25 -0.20 -0.09 -0.05 +0.03 -0.06 | -0.060% (z -0.9) | 46.5% (median miss -0.05) | 46.5% (median miss -0.06) |
| event: teammate_out | 3584 | -0.108% (z -2.3) | -0.20 -0.22 -0.01 -0.09 -0.05 -0.09 | -0.095% (z -1.0) | 50.7% (median miss +0.10) | 51.0% (median miss +0.12) |
| event: returner | 1777 | +0.059% (z +1.0) | +0.08 +0.02 +0.09 -0.13 +0.08 +0.20 | +0.200% (z +1.7) | 42.1% (median miss +0.00) | 42.0% (median miss +0.00) |
| event: new_team | 31 | too few | | | | |
| line lean applied | 5814 | -0.043% (z -1.2) | -0.17 -0.00 -0.04 -0.03 -0.06 +0.04 | +0.043% (z +0.7) | 48.4% (median miss -0.01) | 48.6% (median miss -0.01) |
| QB-change lean (0.5) | 1309 | -0.123% (z -2.8) | -0.22 -0.23 -0.12 -0.06 -0.06 -0.06 | -0.056% (z -0.8) | 46.7% (median miss -0.06) | 46.7% (median miss -0.06) |
| triggered recency fired | 3756 | -0.107% (z -2.2) | -0.32 -0.08 -0.01 -0.17 -0.07 +0.01 | +0.011% (z +0.1) | 49.7% (median miss +0.00) | 49.9% (median miss +0.00) |

Top 24 by season, share scoring above the number (constant -> table):
- 2021: 50.7% (median miss +0.33) -> 50.7% (median miss +0.25)
- 2022: 48.5% (median miss -0.17) -> 49.3% (median miss -0.29)
- 2023: 51.7% (median miss +0.46) -> 51.0% (median miss +0.32)
- 2024: 53.7% (median miss +1.02) -> 53.7% (median miss +0.86)
- 2025: 47.8% (median miss -0.36) -> 47.5% (median miss -0.52)
- 2026: 55.8% (median miss +1.57) -> 55.4% (median miss +1.50)

## Player-season view (own_views.player_season_view; 8+ graded games, top and bottom 10% of residuals)

- player-seasons: 916
- over: late-season |residual| gain (+ = the table closer) +0.065 (se 0.016, z 4.13)
- under: late-season |residual| gain (+ = the table closer) -0.001 (se 0.01, z -0.13)

## Pick-right (scripts/pairwise.py; constant -> table)

| Pairs | Seasons | n | Constant | Table | z (by week) |
|---|---|---|---|---|---|
| top 24 | 2021-26 | 27048 | 58.37% | 58.34% | -0.6 |
| top 24 | 2026 | 3588 | 57.51% | 57.54% | +0.4 |
| top 36 | 2021-26 | 61740 | 59.05% | 59.05% | -0.2 |
| top 36 | 2026 | 8190 | 61.43% | 61.47% | +0.9 |
| top 36 close calls (within 3) | 2021-26 | 39190 | 54.84% | 54.83% | -0.2 |
| top 36 close calls (within 3) | 2026 | 4739 | 56.41% | 56.48% | +0.9 |

## Diagnostics (never adopted)

| Variant | All WRs | 2021 .. 2026 % | 2026 | Top 24 | 2026 top 24 |
|---|---|---|---|---|---|
| own_rows_table | -0.089% (z -3.1) | -0.17 -0.12 -0.04 -0.10 -0.04 -0.06 | -0.064% (z -1.1) | -0.061% (z -1.0) | +0.074% (z +0.7) |
| top_only | -0.018% (z -0.9) | -0.09 -0.07 +0.01 +0.03 -0.03 +0.04 | +0.039% (z +1.3) | -0.006% (z -0.1) | +0.134% (z +1.4) |

## The table the export carries

- export (fitted on graded rows before 2026 week 15) ranked recipe (R3): table [[1.89, -0.14], [5.39, -0.3], [8.41, -0.27], [11.52, -0.11], [15.24, 0.14]], constant -0.150 on 13331 rows; re-learned here from today's walk-forward file's rows before 2026 week 15: identical; constant identical
  rank weight in the export: {'a': 0.5, 'b': -0.05, 'form': 'season', 'from_season': 2025, 'rows': 13331, 'w': 0.45}
- export (fitted on graded rows before 2026 week 15) unranked recipe (E4): table [[1.95, -0.15], [5.4, -0.25], [8.41, 0.09], [11.49, 0.01], [15.3, 0.23]], constant -0.137 on 13331 rows; re-learned here from today's walk-forward file's rows before 2026 week 15: identical; constant identical

## 2. Reconciliation with the 16 Dec run

The adoption's own script (`scripts/dev/mccgap/gap.py frame`, `test`; unchanged code, `MCCGAP_WF` pointed at each
file from `blend-train`'s history; scored points and lean columns from today's cache):

| Walk-forward file | What changed | level_shift (primary) row |
|---|---|---|
| 0565752 (15 Dec, the adoption's) | FIELDS_VERSION 16 | +0.05% (z +1.2) · 6/6 · +0.01 -0.07 -0.03 +0.26 -0.03 +0.16 · +0.16% (z +1.7) · +0.20% (z +1.9) · +0.52% (z +2.0) · pass  |
| fcadcb8 (16 Dec 15:17 SAST) | rank member and rank recipe refitted on `om_ret` | -0.03% (z -1.0) · 5/6 · -0.02 -0.12 -0.06 -0.01 -0.03 +0.04 · +0.04% (z +0.7) · +0.04% (z +0.5) · +0.16% (z +1.1) · pass  |
| 7b64861 (17 Dec) | FIELDS_VERSION 17: share denominator, veteran input | -0.05% (z -1.8) · 4/6 · -0.09 -0.09 -0.05 -0.05 -0.02 +0.03 · +0.03% (z +0.6) · +0.01% (z +0.1) · +0.14% (z +1.4) · fail  |
| today's (19 Dec) | FIELDS_VERSION 18: rain | -0.06% (z -2.2) · 4/6 · -0.17 -0.10 -0.03 -0.04 -0.01 +0.02 · +0.02% (z +0.5) · +0.00% (z +0.1) · +0.13% (z +1.4) · fail  |

Columns of that row: pooled, seasons won or tied, 2021..2026 %, 2026, top 24, 2026 top 24, sound path. The first
row is the report of 16 Dec to the digit, so the old result was right for its file.

The same four files through this check's scorer (adds triggered recency and the training job's rank-served rule,
hence +0.07 where the adoption script reads +0.05):

| Walk-forward file | Fields | Served MAE (constant) | Table vs constant, all WRs | 2021 .. 2026 % | 2026 | Top 24 | 2026 top 24 | Rank served | Not rank served | Top 24 above the constant number | Implied rank weight 2021-24 / 2025-26 | SD of the number |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| adoption_0565752 | 16 | 4.4739 | +0.068% (z +1.6) | -0.01 -0.00 -0.03 +0.26 +0.01 +0.18 | +0.182% (z +1.9) | +0.211% (z +1.9) | +0.525% (z +1.9) | +0.082% (z +1.7) | -0.021% (z -0.3) | 52.4% (median miss +0.65) | 0.47 / 0.18 | 4.701 |
| rank_om_ret_fcadcb8 | 16 | 4.4447 | -0.035% (z -1.1) | -0.01 -0.12 -0.06 -0.02 -0.05 +0.04 | +0.035% (z +0.6) | +0.037% (z +0.4) | +0.136% (z +0.9) | -0.036% (z -1.0) | -0.021% (z -0.3) | 51.8% (median miss +0.48) | 0.50 / 0.48 | 4.796 |
|  ↳ largest change against the first file | | | E4 0.000, R3 4.319, rank member 9.075, Base 0.000 | | | | | | | | | |
| v17_7b64861 | 17 | 4.4450 | -0.054% (z -2.0) | -0.10 -0.09 -0.05 -0.06 -0.04 +0.02 | +0.023% (z +0.5) | -0.008% (z -0.1) | +0.149% (z +1.4) | -0.062% (z -2.1) | +0.005% (z +0.1) | 51.4% (median miss +0.31) | 0.50 / 0.45 | 4.797 |
|  ↳ largest change against the first file | | | E4 1.255, R3 4.453, rank member 9.075, Base 1.348 | | | | | | | | | |
| v18_today | 18 | 4.4440 | -0.065% (z -2.5) | -0.18 -0.10 -0.03 -0.06 -0.03 +0.02 | +0.018% (z +0.4) | -0.017% (z -0.3) | +0.146% (z +1.5) | -0.072% (z -2.6) | -0.013% (z -0.2) | 51.4% (median miss +0.34) | 0.50 / 0.45 | 4.796 |
|  ↳ largest change against the first file | | | E4 2.899, R3 4.461, rank member 9.075, Base 1.348 | | | | | | | | | |

- stale table (today's numbers shifted by the table learned on the first file's series) against today's constant: -0.022% (z -0.6); seasons +0.00 -0.03 -0.13 +0.03 -0.03 +0.03; top 24 +0.072% (z +0.9). Today's own table: -0.065% (z -2.5).
- first file, R3, every graded row: table [[2.04, -0.39], [5.39, -0.23], [8.41, -0.11], [11.49, 0.05], [15.27, 0.3]], constant -0.288
- first file, E4, every graded row: table [[1.94, -0.16], [5.4, -0.27], [8.39, 0.05], [11.47, 0.05], [15.29, 0.12]], constant -0.137
- v18_today, R3, every graded row: table [[1.89, -0.14], [5.39, -0.3], [8.41, -0.27], [11.52, -0.11], [15.24, 0.14]], constant -0.150
- v18_today, E4, every graded row: table [[1.95, -0.15], [5.4, -0.25], [8.41, 0.09], [11.49, 0.01], [15.3, 0.23]], constant -0.137

Reading: between the first two files only the rank member and its recipe changed (E4 and the Base number are
identical), and that step alone turns the layer from +0.07% to −0.04%. The rank member's weight is learned
walk-forward; reading return points it earns 0.48 in 2025–26 where it had 0.18, and the served number itself
improves (MAE 4.474 → 4.445). The level shift was researched on the morning of 16 Dec against the recipe that was
replaced that afternoon. The exports on `blend-train` show it: the one of 16 Dec 15:17 SAST has no table and a
rank weight of 0.175; the first with a table (16 Dec 19:50 SAST) already has 0.45. The layer has never served on
the recipe it was tested on.

## 3. Live replay (the latest saved build state)

The Week 15 build of 19 Dec 14:07 SAST (`.cache/blend_live_2026_15.json`, the export fitted on rows before Week
15), every WR row scored by `blend_live.finish` with the switch on and off. No later build state is on disk and
this check reads the shared cache only, so the coming week was not replayed.

- saved state: 2026 week 15, saved 2026-12-19T12:07:22Z; export fitted on graded rows before 2026 week 15
- WR rows 214; moved 204; mean |move| 0.072; top 24 mean move +0.172; recipes ['E4+s', 'R3+s']
- graded rows 9: MAE on 5.7774, off 5.7557; top 24 (1 graded): on 4.7239, off 4.5329
- pairs of the top 24 whose order changes: 0 of 276

| Player | Off (constant) | On (table) | Move | Scored |
|---|---|---|---|---|
| Carnell Tate (TEN) | 15.69 | 15.98 | +0.29 | n/a |
| Justin Jefferson (MIN) | 16.79 | 17.08 | +0.29 | n/a |
| CeeDee Lamb (DAL) | 18.34 | 18.63 | +0.29 | n/a |
| Amon-Ra St. Brown (DET) | 16.30 | 16.59 | +0.29 | n/a |
| Jaxon Smith-Njigba (SEA) | 21.52 | 21.80 | +0.28 | n/a |
| Drake London (ATL) | 15.00 | 15.26 | +0.27 | n/a |
| Matthew Golden (GB) | 15.09 | 15.31 | +0.22 | n/a |
| Zay Flowers (BAL) | 14.16 | 14.38 | +0.22 | n/a |
| Ja'Marr Chase (CIN) | 20.70 | 20.91 | +0.21 | n/a |
| Chris Olave (NO) | 14.17 | 14.38 | +0.21 | n/a |
| Tetairoa McMillan (CAR) | 14.12 | 14.33 | +0.21 | n/a |
| Quentin Johnston (LAC) | 8.01 | 8.21 | +0.20 | 12.2 |

Every top-24 row moves up by 0.2 to 0.3 together, so no start/sit order changes; only 9 of these rows had a score
in the cache, too few to read.

## What was not done

- A live scorecard of the layer (no graded week served with it is in the frame); a replay of the coming week.
- `own_views`' QB-change event reads `om_newqb` and the quality change only (`om_qchg` is not a matrix column);
  teammate out and new team read the matrix's `a_mate_key_out` and `a_ros_team_chg` (31 new-team rows: too few).
- No new refit form was searched (band edges are Stage 6's, confirmed); `LEVEL_SHIFT_BAND_MIN` untouched.
