# The card range's own spread, derived (23 Dec 2026)

Follow-up of `reports/sim_tune_clean.md` (PR 129), under `reports/derivation_protocol.md`. Nothing live changes:
the switch is off. Code: `scripts/card_range_tune.py`; registry `reports/registry/card_range_spread.jsonl`
(registered before any score); candidate `data/range_spread.json`, switch `data/range_spread_switch.json` (**off**);
reader `sim.load_range_params` / `sim.apply_range_spread`; test `tests/test_range_spread_switch.py` (in
`OFFLINE_TESTS`).

## Verdict
| Pos | Today | **Derived (low / high side)** | Plateau 2021-25 | Own value for a side? | Sound path: pooled / 2026 / league starters z | Below p10 / above p90, 2021-25: today → derived |
|---|---|---|---|---|---|---|
| QB | 1.0 | **0.9 / 0.9** | 0.875-0.925 | no | +1.9 / +0.4 / +1.3: pass | 7.1% / 8.8% → 9.9% / 10.9% |
| RB | 1.0 | **0.975 / 0.975** | 0.95-0.975 | no | +0.3 / -0.6 / -0.5: pass | 8.2% / 9.8% → 9.4% / 10.1% |
| WR | 1.0 | **0.975 / 0.975** | 0.95-0.975 | no (each side 1 SE from it: low 1.0, high 0.95) | +0.0 / -0.5 / +0.4: pass | 6.2% / 9.3% → 10.3% / 9.7% |
| TE | 1.0 | **1.0 / 1.0** (no move) | 0.975-1.0 | no | the control (nested -0.3 / 0.0 / -0.6) | 8.6% / 10.4%, unchanged |
| K | 1.0 | **0.975 / 0.975** | 0.925-1.0 | no (low side 0.9, 1.5 SE) | +0.1 / +0.2 / +1.8: pass | 6.7% / 10.7% → 8.3% / 11.4% |
| DEF | 1.0 | **0.975 / 0.975** | 0.95-1.0 | no | -0.1 / +1.9 / +0.8: pass | 10.0% / 10.2% → 11.0% / 10.8% |

- **Five positions move, all slightly narrower; TE stays.** Every value passes the sound path. Only QB is a
  measurable gain (pinball +0.5%, z +1.9). RB, WR, K and DEF are level with today on pinball loss (z -0.1 to +0.3):
  the data's value, not an accuracy win.
- **No side earns its own value.** The pre-registered test (one value costs a side over 2 paired SE) fails for all
  twelve sides. WR is the nearest to a split (low side best at 1.0, high side at 0.95) and K's low side (0.9).
- **The card range lands on the simulator's spread.** The values equal PR 129's (QB 0.9, RB 0.975, WR 0.975,
  TE 1.0, DEF 0.975) except K: 0.975 here, 0.95 there. Same rows, same objective, same best value
  (0.95). 1.0 sits on the 1-SE edge of K's plateau: here it falls just inside (0.925-1.0, centre 0.9625, snapped
  toward 1.0), there just outside (0.925-0.975). The likely cause is that quantiles are kept at 3 decimals here
  and 2 there (not checked further). Either K value is inside the other's plateau.
- **WR's low side is fixed mostly by a tie, not by width.** WR below p10 goes 6.2% → 10.3% for a 2.5% narrower
  range, while the pinball loss barely moves (2.4582 → 2.4566). At spread 1.0 a low-projection WR's p10 sits
  exactly on a score many rows land on, and "below" is strict; a hair narrower and those rows count as below.
  Read the coverage as a diagnostic, as registered.
- **Two of 56 cell-sides are flagged, about what chance gives; reported, not wired:** WR Weeks 7-12 low side
  (wants 1.0; cost 0.0021, SE 0.0010) and K in doubt low side (wants 0.825; cost 0.0143, SE 0.0060).
- **Shown bar (second check):** level for every position that moves (pooled z QB +1.6, RB +0.1, WR -0.3, K +0.1,
  DEF -0.1). TE's -1.9 on its in-doubt rows (n 98) is the nested 0.975 of earlier seasons; TE's derived value is
  1.0, so nothing changes there.

## Page effect if switched on
- The floor-ceiling bar (`shadeMask`, from p10/p50/p90) gets slightly narrower at both ends for QB, RB, WR, K and
  DEF; p25 and p75 move the same way; the median, the big number and "N% to play" do not move.
  QB about 2 points an end at the top (Burrow 5.7-41.7 → 7.7-40.1); RB, WR, K, DEF 0.1-0.4 points an end.
- A player in doubt shows `range.plays`: it narrows the same way (Higgins plays 5.1-27.3 → 5.3-26.9).
- Start/sit's next-game ranges (`start_sit.py`) read the same table, so they move with the card.
- Odds, totals, trades and the auto-sub range do not read it (the simulator keeps `sim_params.json` and its own
  tuned settings; tested).

## At switch-on (for the chief of staff)
- `tests/test_sim_tune_switch.py::test_the_range_table_never_takes_the_tuned_settings` asserts the range table has
  no spread: true while this switch is off; reword it when the owner switches on.
- `research_ranges.py params` rewrites `range_params.json` only; the candidate lives in its own file and survives it.
- A missing or malformed candidate leaves the fitted table and adds a page warning (`range_spread_error`,
  `model.py`).

## Rows and method (pre-registered)
- **Rows:** `scripts/sim_tune.py --pair` rows, rebuilt and checked identical to PR 129's (24,165 rows, 0 differ at
  spread 1.0): `sim_fit.attach` on `sim_fit.pregame_projections`, reserve rows out, relevant rows with a chance to
  play, 2021-26 (2026: Weeks 2-12), chance of playing recalibrated walk-forward (5,669 rows moved, mean 80% → 87%).
  Each row's p10/p90 from `sim.fit` on the weeks before his (the recipe of `range_params.json`).
- **Grid:** 0.60-1.40 step 0.05, half steps (0.025) over 0.80-1.20: 25 points. No optimum near an edge.
- **Objective:** pinball loss of the card's p10 (tau 0.1) + p90 (tau 0.9), mixture keys, every row. Low side = the
  p10 loss (plus the p90 loss of the 159 rows under 20% to play, whose p90 sits under the if-plays median); high
  side = the other p90 losses.
- **Derived value:** plateau centre on 2021-25, 2026 the holdout; nested picks, pooled optimum with a cluster
  bootstrap (team-games) and cells beside it. A side keeps its own value only if the one value costs it over 2 SE.
- **Cells:** in doubt (`status.in_doubt` on the row's status and chance) against not; season stage. Minimum 300
  rows. Note: 72% of QB rows and 47% of K rows count as in doubt here, because their chance (about 94%, outside the
  recalibration) sits under the 95% line.
- **Stated limits:** the chance a healthy-looking player sits comes from the same walk-forward fit (live it is the
  simulator's table); quantiles scored at 3 decimals (the card rounds to 1); 2026 is 11 weeks.
- **Void first run:** the registry's first 30 result records (22:44:03-22:44:04 UTC) were scored on incomplete
  rows (this worktree had no `.cache`: no 2026 rows, reserve lists not applied). The inputs were copied in, the rows
  rebuilt and matched to PR 129's, and the analysis rerun (records from 22:45:09 UTC). Only the second set counts.
  The first set is kept in the registry; nothing was chosen from it.

## Tables

### Derived values (2021-25 plateau centre; sound path nested 2022-26)

| Pos | Rows 2021-26 | One value: best, plateau, centre | Low side: best, plateau, centre | Cost of one value (SE), own? | High side: best, plateau, centre | Cost of one value (SE), own? | **Derived lo / hi** | Pooled best 2021-26 sym / lo / hi (90% boot) | Sound path pooled / 2026 / starters z | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| QB | 2,596 | 0.925, 0.875-0.925, 0.9 | 0.925, 0.875-0.925, 0.9 | 0.0000 (0.0000), no | 0.925, 0.85-0.95, 0.9 | 0.0000 (0.0000), no | **0.9 / 0.9** | 0.925 (0.9-0.95) / 0.9 (0.875-0.925) / 0.925 (0.875-0.975) | +1.9 / +0.4 / +1.3 (n 591) | pass |
| RB | 5,132 | 0.975, 0.95-0.975, 0.975 | 0.975, 0.95-1.0, 0.975 | 0.0000 (0.0000), no | 0.95, 0.925-1.0, 0.975 | 0.0000 (0.0000), no | **0.975 / 0.975** | 0.975 (0.95-1.0) / 0.975 (0.95-1.0) / 0.95 (0.925-1.025) | +0.3 / -0.6 / -0.5 (n 1,154) | pass |
| WR | 8,322 | 0.975, 0.95-0.975, 0.975 | 1.0, 0.975-1.0, 1.0 | 0.0006 (0.0006), no | 0.95, 0.925-0.975, 0.95 | 0.0008 (0.0010), no | **0.975 / 0.975** | 0.975 (0.95-1.0) / 1.0 (0.975-1.0) / 0.95 (0.925-0.975) | +0.0 / -0.5 / +0.4 (n 1,790) | pass |
| TE | 2,740 | 1.0, 0.975-1.0, 1.0 | 0.975, 0.95-1.025, 1.0 | 0.0000 (0.0000), no | 1.0, 0.95-1.05, 1.0 | 0.0000 (0.0000), no | **1.0 / 1.0** | 0.975 (0.95-1.0) / 1.0 (0.95-1.0) / 0.975 (0.925-1.025) | -0.3 / +0.0 / -0.6 (n 614) | pass |
| K | 2,651 | 0.95, 0.925-1.0, 0.975 | 0.875, 0.85-0.95, 0.9 | 0.0043 (0.0028), no | 1.0, 0.975-1.05, 1.0 | 0.0008 (0.0010), no | **0.975 / 0.975** | 0.95 (0.925-1.0) / 0.875 (0.85-0.925) / 1.025 (0.975-1.05) | +0.1 / +0.2 / +1.8 (n 586) | pass |
| DEF | 2,724 | 1.0, 0.95-1.0, 0.975 | 1.0, 0.95-1.0, 0.975 | 0.0000 (0.0000), no | 0.975, 0.95-1.05, 1.0 | -0.0000 (0.0015), no | **0.975 / 0.975** | 0.975 (0.95-1.0) / 1.0 (0.95-1.025) / 0.975 (0.925-1.025) | -0.1 / +1.9 / +0.8 (n 595) | pass |

### Nested picks (lo / hi / one value) and gains against 1.0 (pinball, + = better)

| Pos | 2022 | 2023 | 2024 | 2025 | 2026 | Nested gain pooled (SE) | 2026 gain (SE) | One value only: pooled / 2026 / starters z | Shown bar: pooled / 2026 / in-doubt rows z |
|---|---|---|---|---|---|---|---|---|---|
| QB | 0.925 / 0.925 / 0.925 | 0.9 / 0.9 / 0.9 | 0.9 / 0.9 / 0.9 | 0.925 / 0.925 / 0.925 | 0.9 / 0.9 / 0.9 | +0.0193 (0.0101) | +0.0125 (0.0297) | +1.9 / +0.4 / +1.3 | +1.6 / +0.4 / -0.8 (n 44) |
| RB | 0.975 / 0.975 / 0.975 | 1.0 / 1.0 / 1.0 | 0.975 / 0.975 / 0.975 | 0.975 / 0.975 / 0.975 | 0.975 / 0.975 / 0.975 | +0.0003 (0.0013) | -0.0021 (0.0036) | +0.3 / -0.6 / -0.5 | +0.1 / -0.6 / -0.0 (n 194) |
| WR | 0.95 / 0.95 / 0.95 | 0.975 / 0.975 / 0.975 | 0.975 / 0.975 / 0.975 | 0.975 / 0.975 / 0.975 | 0.975 / 0.975 / 0.975 | +0.0001 (0.0014) | -0.0015 (0.0029) | +0.0 / -0.5 / +0.4 | -0.3 / -0.4 / -0.6 (n 414) |
| TE | 0.975 / 0.975 / 0.975 | 0.975 / 0.975 / 0.975 | 0.975 / 0.975 / 0.975 | 1.0 / 1.0 / 1.0 | 1.0 / 1.0 / 1.0 | -0.0003 (0.0013) | +0.0000 (0.0000) | -0.3 / +0.0 / -0.6 | -0.6 / +0.0 / -1.9 (n 98) |
| K | 0.95 / 0.95 / 0.95 | 0.925 / 0.925 / 0.925 | 0.95 / 0.95 / 0.95 | 0.975 / 0.975 / 0.975 | 0.975 / 0.975 / 0.975 | +0.0003 (0.0027) | +0.0007 (0.0039) | +0.1 / +0.2 / +1.8 | +0.1 / +0.2 / +0.5 (n 25) |
| DEF | 1.025 / 1.025 / 1.025 | 0.975 / 0.975 / 0.975 | 0.975 / 0.975 / 0.975 | 0.975 / 0.975 / 0.975 | 0.975 / 0.975 / 0.975 | -0.0001 (0.0018) | +0.0080 (0.0041) | -0.1 / +1.9 / +0.8 | -0.1 / +1.9 / +0.0 (n 0) |

### Coverage, below p10 / above p90 (target 10% / 10%)

| Pos | Rows | n | Today (1.0) | Derived | Pinball today | Pinball derived |
|---|---|---|---|---|---|---|
| QB | 2021-25 | 2,282 | 7.1% / 8.8% | 9.9% / 10.9% | 3.7644 | 3.7403 |
| QB | 2026 | 314 | 5.7% / 10.5% | 8.9% / 14.0% | 3.5641 | 3.5517 |
| QB | 2021-25 not in doubt | 424 | 10.6% / 8.2% | 13.4% / 10.1% | 3.8087 | 3.8133 |
| QB | 2026 not in doubt | 305 | 5.6% / 10.5% | 8.8% / 14.1% | 3.5879 | 3.5733 |
| QB | shown bar 2021-25 | 2,246 | 7.4% / 8.9% | 10.4% / 10.9% |  |  |
| QB | shown bar 2026 | 311 | 5.8% / 10.6% | 9.0% / 14.1% |  |  |
| QB | shown bar, in doubt under 0.9, played, 2021-26 | 55 | 16.4% / 7.3% | 20.0% / 9.1% |  |  |
| RB | 2021-25 | 4,512 | 8.2% / 9.8% | 9.4% / 10.1% | 2.4857 | 2.484 |
| RB | 2026 | 620 | 8.9% / 10.7% | 9.7% / 11.1% | 2.6273 | 2.6295 |
| RB | 2021-25 not in doubt | 4,092 | 9.0% / 9.9% | 10.2% / 10.1% | 2.5088 | 2.5069 |
| RB | 2026 not in doubt | 582 | 9.4% / 11.2% | 10.3% / 11.7% | 2.6954 | 2.6985 |
| RB | shown bar 2021-25 | 4,383 | 9.1% / 9.8% | 10.4% / 10.1% |  |  |
| RB | shown bar 2026 | 607 | 9.7% / 10.7% | 10.5% / 11.2% |  |  |
| RB | shown bar, in doubt under 0.9, played, 2021-26 | 276 | 12.3% / 8.7% | 13.0% / 9.1% |  |  |
| WR | 2021-25 | 7,287 | 6.2% / 9.3% | 10.3% / 9.7% | 2.4582 | 2.4566 |
| WR | 2026 | 1,035 | 6.7% / 9.9% | 11.4% / 10.3% | 2.3879 | 2.3895 |
| WR | 2021-25 not in doubt | 6,528 | 6.8% / 9.4% | 11.3% / 9.8% | 2.4837 | 2.4825 |
| WR | 2026 not in doubt | 960 | 7.1% / 9.9% | 12.2% / 10.3% | 2.4123 | 2.4142 |
| WR | shown bar 2021-25 | 7,112 | 7.0% / 9.3% | 11.5% / 9.7% |  |  |
| WR | shown bar 2026 | 1,013 | 7.1% / 9.8% | 12.1% / 10.3% |  |  |
| WR | shown bar, in doubt under 0.9, played, 2021-26 | 543 | 9.9% / 7.9% | 14.4% / 8.7% |  |  |
| TE | 2021-25 | 2,380 | 8.6% / 10.4% | 8.6% / 10.4% | 2.2196 | 2.2196 |
| TE | 2026 | 360 | 10.3% / 6.7% | 10.3% / 6.7% | 2.1046 | 2.1046 |
| TE | 2021-25 not in doubt | 2,211 | 9.2% / 10.4% | 9.2% / 10.4% | 2.2381 | 2.2381 |
| TE | 2026 not in doubt | 343 | 10.8% / 7.0% | 10.8% / 7.0% | 2.1329 | 2.1329 |
| TE | shown bar 2021-25 | 2,335 | 9.2% / 10.4% | 9.2% / 10.4% |  |  |
| TE | shown bar 2026 | 355 | 10.7% / 6.8% | 10.7% / 6.8% |  |  |
| TE | shown bar, in doubt under 0.9, played, 2021-26 | 123 | 9.8% / 8.9% | 9.8% / 8.9% |  |  |
| K | 2021-25 | 2,359 | 6.7% / 10.7% | 8.3% / 11.4% | 1.6566 | 1.6543 |
| K | 2026 | 292 | 7.2% / 11.6% | 7.5% / 12.3% | 1.6697 | 1.669 |
| K | 2021-25 not in doubt | 1,107 | 8.3% / 10.8% | 10.0% / 11.3% | 1.6776 | 1.6787 |
| K | 2026 not in doubt | 290 | 7.2% / 11.7% | 7.6% / 12.4% | 1.676 | 1.6753 |
| K | shown bar 2021-25 | 2,348 | 6.9% / 10.2% | 8.6% / 10.9% |  |  |
| K | shown bar 2026 | 290 | 7.2% / 11.7% | 7.6% / 12.4% |  |  |
| K | shown bar, in doubt under 0.9, played, 2021-26 | 35 | 14.3% / 2.9% | 14.3% / 2.9% |  |  |
| DEF | 2021-25 | 2,398 | 10.0% / 10.2% | 11.0% / 10.8% | 2.2258 | 2.2262 |
| DEF | 2026 | 326 | 9.5% / 8.0% | 9.8% / 8.6% | 2.0727 | 2.0647 |
| DEF | 2021-25 not in doubt | 2,398 | 10.0% / 10.2% | 11.0% / 10.8% | 2.2258 | 2.2262 |
| DEF | 2026 not in doubt | 326 | 9.5% / 8.0% | 9.8% / 8.6% | 2.0727 | 2.0647 |
| DEF | shown bar 2021-25 | 2,398 | 10.0% / 10.2% | 11.0% / 10.8% |  |  |
| DEF | shown bar 2026 | 326 | 9.5% / 8.0% | 9.8% / 8.6% |  |  |
| DEF | shown bar, in doubt under 0.9, played, 2021-26 | 0 |  |  |  |  |

### Cells (2021-25): each side's own plateau, and what the derived value costs the cell

| Pos | Cell | Rows | Low: best, plateau | Cost of derived (SE), own? | High: best, plateau | Cost of derived (SE), own? | Below / above today | Below / above derived |
|---|---|---|---|---|---|---|---|---|
| QB | not in doubt | 424 | 1.0, 0.925-1.15 | 0.0234 (0.0265), no | 0.875, 0.75-1.0 | 0.0000 (0.0000), no | 10.6% / 8.2% | 13.4% / 10.1% |
| QB | in doubt | 1,858 | 0.875, 0.85-0.925 | 0.0000 (0.0000), no | 0.925, 0.875-0.975 | 0.0009 (0.0024), no | 6.2% / 9.0% | 9.1% / 11.0% |
| QB | W2-6 | 743 | 0.85, 0.8-0.9 | 0.0058 (0.0079), no | 0.975, 0.9-1.075 | 0.0079 (0.0149), no | 5.4% / 10.4% | 7.9% / 12.8% |
| QB | W7-12 | 817 | 0.95, 0.9-1.025 | 0.0047 (0.0111), no | 0.85, 0.8-0.975 | 0.0000 (0.0000), no | 8.5% / 8.2% | 11.0% / 9.8% |
| QB | W13+ | 722 | 0.95, 0.875-0.975 | 0.0038 (0.0043), no | 0.875, 0.8-1.0 | 0.0000 (0.0000), no | 7.2% / 8.0% | 10.7% / 10.1% |
| RB | not in doubt | 4,092 | 0.975, 0.95-1.0 | 0.0000 (0.0000), no | 0.95, 0.9-1.0 | 0.0007 (0.0013), no | 9.0% / 9.9% | 10.2% / 10.1% |
| RB | in doubt | 420 | 1.0, 0.7-1.3 | 0.0000 (0.0012), no | 0.975, 0.7-1.175 | 0.0000 (0.0000), no | 0.9% / 9.3% | 1.4% / 9.5% |
| RB | W2-6 | 1,406 | 1.025, 0.975-1.05 | 0.0012 (0.0014), no | 0.95, 0.9-1.125 | -0.0006 (0.0022), no | 9.8% / 10.1% | 10.9% / 10.2% |
| RB | W7-12 | 1,641 | 0.95, 0.9-0.975 | 0.0012 (0.0012), no | 0.9, 0.875-1.025 | 0.0020 (0.0021), no | 6.7% / 9.3% | 8.4% / 9.6% |
| RB | W13+ | 1,465 | 1.0, 0.925-1.05 | 0.0002 (0.0013), no | 0.975, 0.9-1.05 | 0.0000 (0.0000), no | 8.4% / 10.2% | 9.1% / 10.4% |
| WR | not in doubt | 6,528 | 1.0, 0.975-1.0 | 0.0007 (0.0007), no | 0.95, 0.925-0.975 | 0.0006 (0.0010), no | 6.8% / 9.4% | 11.3% / 9.8% |
| WR | in doubt | 759 | 0.925, 0.8-1.05 | 0.0002 (0.0019), no | 0.875, 0.8-1.025 | 0.0052 (0.0050), no | 1.1% / 8.4% | 1.6% / 8.8% |
| WR | W2-6 | 2,395 | 0.975, 0.975-1.0 | -0.0001 (0.0011), no | 0.95, 0.875-1.0 | 0.0006 (0.0017), no | 6.5% / 9.5% | 9.8% / 9.9% |
| WR | W7-12 | 2,644 | 1.0, 1.0-1.0 | 0.0021 (0.0010), yes | 0.9, 0.85-0.925 | 0.0086 (0.0047), no | 6.4% / 8.0% | 11.7% / 8.3% |
| WR | W13+ | 2,248 | 0.975, 0.9-1.0 | -0.0002 (0.0011), no | 1.025, 0.975-1.075 | 0.0027 (0.0035), no | 5.6% / 10.7% | 9.2% / 11.2% |
| TE | not in doubt | 2,211 | 0.975, 0.95-1.025 | 0.0000 (0.0000), no | 1.0, 0.95-1.05 | 0.0000 (0.0000), no | 9.2% / 10.4% | 9.2% / 10.4% |
| TE | in doubt | 169: thin | | | | | | |
| TE | W2-6 | 728 | 0.975, 0.925-1.025 | 0.0000 (0.0016), no | 1.025, 0.975-1.1 | 0.0014 (0.0026), no | 7.7% / 11.3% | 7.7% / 11.3% |
| TE | W7-12 | 890 | 1.0, 0.95-1.05 | 0.0000 (0.0000), no | 1.0, 0.925-1.075 | 0.0000 (0.0000), no | 9.9% / 10.3% | 9.9% / 10.3% |
| TE | W13+ | 762 | 0.95, 0.9-1.025 | 0.0008 (0.0016), no | 0.925, 0.85-1.125 | 0.0000 (0.0000), no | 7.9% / 9.6% | 7.9% / 9.6% |
| K | not in doubt | 1,107 | 0.975, 0.875-1.0 | -0.0003 (0.0014), no | 1.025, 0.95-1.125 | 0.0020 (0.0029), no | 8.3% / 10.8% | 10.0% / 11.3% |
| K | in doubt | 1,252 | 0.825, 0.8-0.875 | 0.0143 (0.0060), yes | 1.0, 0.95-1.05 | 0.0001 (0.0013), no | 5.3% / 10.7% | 6.9% / 11.4% |
| K | W2-6 | 761 | 0.925, 0.825-1.0 | 0.0008 (0.0034), no | 1.0, 0.95-1.125 | 0.0008 (0.0034), no | 7.9% / 10.8% | 9.1% / 11.6% |
| K | W7-12 | 849 | 0.9, 0.85-1.0 | 0.0024 (0.0031), no | 0.95, 0.875-1.05 | 0.0000 (0.0000), no | 7.1% / 10.1% | 8.6% / 10.6% |
| K | W13+ | 749 | 0.85, 0.8-0.875 | 0.0133 (0.0076), no | 1.05, 0.975-1.15 | 0.0048 (0.0053), no | 5.2% / 11.3% | 7.3% / 12.0% |
| DEF | not in doubt | 2,398 | 1.0, 0.95-1.0 | 0.0000 (0.0000), no | 0.975, 0.95-1.05 | -0.0000 (0.0015), no | 10.0% / 10.2% | 11.0% / 10.8% |
| DEF | in doubt | 0: thin | | | | | | |
| DEF | W2-6 | 772 | 0.975, 0.9-1.025 | 0.0000 (0.0000), no | 0.925, 0.875-1.025 | 0.0015 (0.0025), no | 8.9% / 9.1% | 10.4% / 9.5% |
| DEF | W7-12 | 862 | 0.95, 0.875-1.0 | 0.0003 (0.0016), no | 1.025, 0.95-1.1 | 0.0030 (0.0051), no | 9.0% / 11.6% | 10.0% / 11.8% |
| DEF | W13+ | 764 | 1.05, 0.975-1.075 | 0.0046 (0.0036), no | 1.0, 0.9-1.075 | 0.0001 (0.0027), no | 12.2% / 9.8% | 12.7% / 11.0% |

### Pinball loss by spread, 2021-25: both sides at one value

| Pos | 0.6 | 0.65 | 0.7 | 0.75 | 0.8 | 0.825 | 0.85 | 0.875 | 0.9 | 0.925 | 0.95 | 0.975 | 1.0 | 1.025 | 1.05 | 1.075 | 1.1 | 1.125 | 1.15 | 1.175 | 1.2 | 1.25 | 1.3 | 1.35 | 1.4 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| QB | 4.1495 | 4.0186 | 3.9152 | 3.8393 | 3.7858 | 3.7673 | 3.7533 | 3.7446 | 3.7403 | 3.7399 | 3.7441 | 3.7532 | 3.7644 | 3.7786 | 3.7942 | 3.8121 | 3.8323 | 3.8538 | 3.8757 | 3.8987 | 3.9227 | 3.9746 | 4.0321 | 4.0938 | 4.1621 |
| RB | 2.8113 | 2.7214 | 2.6470 | 2.5883 | 2.5439 | 2.5265 | 2.5122 | 2.5006 | 2.4921 | 2.4867 | 2.4841 | 2.4840 | 2.4857 | 2.4892 | 2.4947 | 2.5026 | 2.5124 | 2.5243 | 2.5383 | 2.5539 | 2.5711 | 2.6102 | 2.6546 | 2.7049 | 2.7607 |
| WR | 2.7647 | 2.6795 | 2.6103 | 2.5558 | 2.5137 | 2.4969 | 2.4833 | 2.4725 | 2.4650 | 2.4600 | 2.4573 | 2.4566 | 2.4581 | 2.4643 | 2.4730 | 2.4840 | 2.4973 | 2.5127 | 2.5299 | 2.5484 | 2.5684 | 2.6123 | 2.6621 | 2.7176 | 2.7774 |
| TE | 2.5412 | 2.4583 | 2.3884 | 2.3329 | 2.2905 | 2.2731 | 2.2579 | 2.2452 | 2.2352 | 2.2279 | 2.2231 | 2.2203 | 2.2196 | 2.2218 | 2.2260 | 2.2330 | 2.2416 | 2.2521 | 2.2642 | 2.2788 | 2.2948 | 2.3295 | 2.3704 | 2.4174 | 2.4688 |
| K | 1.8650 | 1.8049 | 1.7553 | 1.7169 | 1.6886 | 1.6778 | 1.6689 | 1.6623 | 1.6579 | 1.6553 | 1.6541 | 1.6543 | 1.6566 | 1.6615 | 1.6676 | 1.6743 | 1.6808 | 1.6879 | 1.6950 | 1.7007 | 1.7077 | 1.7238 | 1.7423 | 1.7633 | 1.7881 |
| DEF | 2.5577 | 2.4715 | 2.3992 | 2.3396 | 2.2934 | 2.2750 | 2.2601 | 2.2485 | 2.2392 | 2.2331 | 2.2285 | 2.2262 | 2.2258 | 2.2289 | 2.2334 | 2.2403 | 2.2486 | 2.2590 | 2.2710 | 2.2860 | 2.3009 | 2.3347 | 2.3763 | 2.4260 | 2.4790 |

### Pinball loss by spread, 2021-25: low side

| Pos | 0.6 | 0.65 | 0.7 | 0.75 | 0.8 | 0.825 | 0.85 | 0.875 | 0.9 | 0.925 | 0.95 | 0.975 | 1.0 | 1.025 | 1.05 | 1.075 | 1.1 | 1.125 | 1.15 | 1.175 | 1.2 | 1.25 | 1.3 | 1.35 | 1.4 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| QB | 1.9130 | 1.8356 | 1.7744 | 1.7281 | 1.6954 | 1.6844 | 1.6757 | 1.6702 | 1.6677 | 1.6675 | 1.6702 | 1.6759 | 1.6823 | 1.6902 | 1.6982 | 1.7073 | 1.7178 | 1.7288 | 1.7394 | 1.7502 | 1.7603 | 1.7804 | 1.8018 | 1.8243 | 1.8507 |
| RB | 1.1094 | 1.0655 | 1.0285 | 0.9985 | 0.9747 | 0.9653 | 0.9577 | 0.9513 | 0.9464 | 0.9429 | 0.9410 | 0.9403 | 0.9408 | 0.9423 | 0.9449 | 0.9487 | 0.9535 | 0.9593 | 0.9660 | 0.9735 | 0.9817 | 1.0009 | 1.0226 | 1.0472 | 1.0741 |
| WR | 1.0776 | 1.0368 | 1.0026 | 0.9750 | 0.9532 | 0.9444 | 0.9372 | 0.9316 | 0.9273 | 0.9241 | 0.9217 | 0.9202 | 0.9196 | 0.9227 | 0.9273 | 0.9331 | 0.9400 | 0.9480 | 0.9568 | 0.9664 | 0.9766 | 0.9987 | 1.0225 | 1.0485 | 1.0760 |
| TE | 0.9748 | 0.9366 | 0.9043 | 0.8779 | 0.8578 | 0.8500 | 0.8432 | 0.8377 | 0.8336 | 0.8309 | 0.8292 | 0.8283 | 0.8284 | 0.8300 | 0.8326 | 0.8366 | 0.8414 | 0.8473 | 0.8538 | 0.8614 | 0.8695 | 0.8872 | 0.9083 | 0.9332 | 0.9600 |
| K | 0.8245 | 0.7985 | 0.7779 | 0.7629 | 0.7527 | 0.7494 | 0.7471 | 0.7464 | 0.7466 | 0.7475 | 0.7489 | 0.7509 | 0.7539 | 0.7587 | 0.7636 | 0.7685 | 0.7728 | 0.7770 | 0.7801 | 0.7815 | 0.7836 | 0.7888 | 0.7943 | 0.8001 | 0.8081 |
| DEF | 1.0650 | 1.0272 | 0.9951 | 0.9693 | 0.9485 | 0.9400 | 0.9335 | 0.9281 | 0.9238 | 0.9215 | 0.9193 | 0.9183 | 0.9179 | 0.9195 | 0.9217 | 0.9253 | 0.9292 | 0.9342 | 0.9399 | 0.9478 | 0.9551 | 0.9711 | 0.9907 | 1.0131 | 1.0367 |

### Pinball loss by spread, 2021-25: high side

| Pos | 0.6 | 0.65 | 0.7 | 0.75 | 0.8 | 0.825 | 0.85 | 0.875 | 0.9 | 0.925 | 0.95 | 0.975 | 1.0 | 1.025 | 1.05 | 1.075 | 1.1 | 1.125 | 1.15 | 1.175 | 1.2 | 1.25 | 1.3 | 1.35 | 1.4 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| QB | 2.2364 | 2.1830 | 2.1408 | 2.1112 | 2.0904 | 2.0829 | 2.0776 | 2.0744 | 2.0726 | 2.0724 | 2.0739 | 2.0773 | 2.0821 | 2.0884 | 2.0960 | 2.1047 | 2.1145 | 2.1250 | 2.1362 | 2.1486 | 2.1624 | 2.1943 | 2.2303 | 2.2695 | 2.3114 |
| RB | 1.7019 | 1.6559 | 1.6185 | 1.5898 | 1.5693 | 1.5613 | 1.5545 | 1.5493 | 1.5457 | 1.5438 | 1.5431 | 1.5436 | 1.5449 | 1.5469 | 1.5498 | 1.5539 | 1.5589 | 1.5650 | 1.5724 | 1.5805 | 1.5895 | 1.6093 | 1.6320 | 1.6577 | 1.6866 |
| WR | 1.6871 | 1.6426 | 1.6077 | 1.5808 | 1.5605 | 1.5526 | 1.5460 | 1.5410 | 1.5377 | 1.5359 | 1.5356 | 1.5365 | 1.5386 | 1.5416 | 1.5457 | 1.5509 | 1.5572 | 1.5647 | 1.5730 | 1.5820 | 1.5918 | 1.6136 | 1.6396 | 1.6690 | 1.7013 |
| TE | 1.5664 | 1.5216 | 1.4842 | 1.4549 | 1.4326 | 1.4231 | 1.4147 | 1.4074 | 1.4016 | 1.3971 | 1.3940 | 1.3919 | 1.3912 | 1.3917 | 1.3934 | 1.3963 | 1.4002 | 1.4048 | 1.4104 | 1.4174 | 1.4254 | 1.4423 | 1.4621 | 1.4842 | 1.5088 |
| K | 1.0405 | 1.0064 | 0.9775 | 0.9540 | 0.9359 | 0.9284 | 0.9217 | 0.9159 | 0.9112 | 0.9078 | 0.9052 | 0.9034 | 0.9027 | 0.9029 | 0.9041 | 0.9058 | 0.9080 | 0.9109 | 0.9149 | 0.9192 | 0.9241 | 0.9350 | 0.9480 | 0.9633 | 0.9801 |
| DEF | 1.4928 | 1.4444 | 1.4041 | 1.3703 | 1.3448 | 1.3350 | 1.3266 | 1.3204 | 1.3154 | 1.3116 | 1.3091 | 1.3079 | 1.3079 | 1.3094 | 1.3117 | 1.3150 | 1.3195 | 1.3248 | 1.3312 | 1.3382 | 1.3458 | 1.3636 | 1.3856 | 1.4130 | 1.4423 |

## Named players: cards, 2026 Week 12 (live tables; p10 / p25 / p50 / p75 / p90)

| Player | Pos | Projection | To play | Off | On |
|---|---|---|---|---|---|
| Joe Burrow | QB | 26.1 | 95% | 5.7 / 15.9 / 24.7 / 33.5 / 41.7 | 7.7 / 16.9 / 24.7 / 32.7 / 40.1 |
| Dak Prescott | QB | 25.4 | 97% | 8.2 / 16.1 / 24.7 / 32.8 / 41.0 | 9.9 / 17.0 / 24.7 / 32.0 / 39.4 |
| Jahmyr Gibbs | RB | 27.3 | 100% | 11.5 / 18.9 / 26.9 / 35.4 / 46.1 | 11.9 / 19.1 / 26.9 / 35.2 / 45.7 |
| Emmett Johnson | RB | 20.4 | 100% | 8.5 / 13.6 / 19.7 / 26.2 / 34.1 | 8.8 / 13.8 / 19.7 / 26.0 / 33.7 |
| Josh Jacobs | RB | 11.0 | 63% | 0.0 / 0.0 / 5.8 / 12.0 / 17.6; plays 3.2 / 9.9 / 20.7 | 0.0 / 0.0 / 5.8 / 11.9 / 17.4; plays 3.4 / 9.9 / 20.5 |
| Ja'Marr Chase | WR | 22.3 | 100% | 6.3 / 13.7 / 22.4 / 31.8 / 37.6 | 6.7 / 13.9 / 22.4 / 31.6 / 37.3 |
| CeeDee Lamb | WR | 21.7 | 100% | 6.1 / 13.3 / 21.8 / 31.0 / 36.6 | 6.5 / 13.5 / 21.8 / 30.7 / 36.3 |
| Tee Higgins | WR | 15.2 | 70% | 0.0 / 0.0 / 9.8 / 16.8 / 24.4; plays 5.1 / 13.6 / 27.3 | 0.0 / 0.0 / 9.8 / 16.7 / 24.1; plays 5.3 / 13.6 / 26.9 |
| Trey McBride | TE | 15.3 | 100% | 4.5 / 10.1 / 14.8 / 21.1 / 27.7 | 4.5 / 10.1 / 14.8 / 21.1 / 27.7 |
| Colston Loveland | TE | 13.9 | 100% | 4.1 / 9.1 / 13.4 / 19.1 / 25.1 | 4.1 / 9.1 / 13.4 / 19.1 / 25.1 |
| Dalton Kincaid | TE | 9.6 | 83% | 0.0 / 1.7 / 6.0 / 11.8 / 17.8; plays 1.8 / 7.9 / 18.9 | 0.0 / 1.7 / 6.0 / 11.8 / 17.8; plays 1.8 / 7.9 / 18.9 |
| Ka'imi Fairbairn | K | 10.0 | 96% | 1.1 / 4.7 / 9.3 / 13.1 / 16.9 | 1.3 / 4.8 / 9.3 / 13.1 / 16.8 |
| Will Reichard | K | 9.8 | 96% | 1.1 / 4.6 / 9.1 / 12.8 / 16.5 | 1.2 / 4.7 / 9.1 / 12.7 / 16.3 |
| CLE DEF | DEF | 11.5 | 100% | 2.2 / 5.6 / 10.6 / 16.7 / 22.4 | 2.4 / 5.7 / 10.6 / 16.5 / 22.1 |
| DEN DEF | DEF | 11.3 | 100% | 2.2 / 5.5 / 10.3 / 16.3 / 21.8 | 2.4 / 5.6 / 10.3 / 16.1 / 21.5 |

## Registry
`reports/registry/card_range_spread.jsonl`: 30 registrations (per position: `derived_vs_1.0` primary; `one_value`,
`cells`, `shown_bar`, `coverage` diagnostics), registered 22:43 UTC before any score; 60 result records (30 void,
30 valid, see above). Every variant run is in the tables above.

## Tests
`tests/test_range_spread_switch.py` (9 tests, numpy hidden): switch off = the fitted table and identical cards;
only JSON true is on; on = the derived spread, each side scaling on its own about the if-plays median, order kept,
chance of the zero unchanged; a broken candidate never serves; the simulator never takes it. Mutations that fail it:
ignoring the switch, one side's value used for both, a candidate that moves nothing. Offline gate, numpy hidden:
148 modules, 3,769 tests, OK.
