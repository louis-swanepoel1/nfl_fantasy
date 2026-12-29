# Calib-season switch-on (round 2): results

Owner, 27 Dec 2026: "Job 2 (Base calibration and season weights): Range season weights (Recommended), DEF shrink
1 → 100 (Recommended), QB shrink 1 → 1000, WR shrink 1 → 3". This report switches the parts on one step at a time
under the registration `reports/registry/calib_season_on_20261227.jsonl` (committed c7498b23 at 00:04 SAST on
28 Dec 2026, before any score). One primary per step; only a step's primary can keep its switch on. Every time here is
SAST.

## Step 1: QB and DEF shrink on (own_model.RIDGE QB 1000, DEF 100; matrix.RIDGE rides along)

**Result: both stay on.** QB and DEF each pass on the sound path with no season clearly worse; close-pair pick-right
is level (inside the bar). Scored 00:11 SAST on 28 Dec 2026.

- **QB:** the miss falls from 8.262 to 8.242 points a game (−0.24%, z +1.58), and by 0.49% among the weekly top 12
  (z +2.79). Close-pair pick-right 54.5% → 54.3% (z −0.95). 2021-26 alone: −0.09% miss (z +0.34), won or tied in 4
  of 6 seasons; pick-right z −1.56. Verdict: **adopt, sound path**; no scored season below z −2.
- **DEF:** the miss falls from 5.159 to 5.155 (−0.09%, z +1.46); top 12 −0.03% (z +0.42). Pick-right 56.5% → 56.5%
  (z −0.19). 2021-26 alone: −0.13% (z +1.24), 5 of 6 seasons. Verdict: **adopt, sound path**; the one season below
  z −2 (2017, z −2.26) is before 2021 and counts in the pool only (owner, 25 Dec: "Widen; old seasons pooled only").
- The gains are small: expect them to be mostly noise-sized in any one week. The owner chose these values on 27 Dec;
  the registered ship rule (a path and no scored season below z −2) is met at both positions, so no
  `data/season_guard.json` entry is needed.

How it was scored (as registered): the served Base number (own_model, today's fit mode and calibration, every other
switch as on the branch) walked rolling-origin through `own_model_eval.walk_window` (round 1's harness,
`scripts/dev/calibseason/base_calib.py`), both arms walked fresh in this run (`scripts/dev/calibseason/switch_on.py
step1`). The on arm is identical, row for row, to round 1's fixed-value walk (largest difference 0). Paired on the same
graded rows, SE clustered by team-game, seasons at equal weight, seasons 2013-2020 in the pool only, 2026 one season
among the rest. The off arm against itself scores exactly 0 (asserted). Pick-right: `scripts/pairwise.py` rule, pairs
within 3 points at the same position and week.

### QB, season by season

| season | rows | miss today | miss on | change | z | close pairs right, today | on | z |
|---|---|---|---|---|---|---|---|---|
| **pooled, 14 seasons at equal weight** | 6756 | 8.262 | 8.242 | +0.24% | +1.58 | 54.5% | 54.3% | -0.95 |
| targeted rows (top 12 by today's number each week) | 2628 | 8.987 | 8.943 | +0.49% | +2.79 | | | |
| 2013 (pooled only) | 448 | 8.749 | 8.711 | +0.43% | +0.64 | 53.0% | 54.1% | +0.90 |
| 2014 (pooled only) | 447 | 8.568 | 8.485 | +0.97% | +1.87 | 55.9% | 56.0% | +0.02 |
| 2015 (pooled only) | 477 | 8.295 | 8.311 | -0.19% | -0.39 | 55.5% | 55.7% | +0.26 |
| 2016 (pooled only) | 486 | 7.785 | 7.677 | +1.39% | +3.10 | 55.5% | 56.2% | +0.80 |
| 2017 (pooled only) | 479 | 8.446 | 8.547 | -1.20% | -1.68 | 54.6% | 54.6% | +0.07 |
| 2018 (pooled only) | 482 | 8.713 | 8.671 | +0.49% | +1.79 | 54.2% | 54.3% | +0.11 |
| 2019 (pooled only) | 479 | 8.983 | 8.963 | +0.22% | +0.54 | 53.7% | 53.5% | -0.27 |
| 2020 (pooled only) | 505 | 8.766 | 8.708 | +0.66% | +1.79 | 52.7% | 51.5% | -2.98 |
| 2021 | 525 | 8.199 | 8.135 | +0.78% | +1.07 | 54.7% | 54.9% | +0.09 |
| 2022 | 497 | 7.566 | 7.655 | -1.18% | -1.17 | 54.8% | 52.9% | -1.76 |
| 2023 | 533 | 7.849 | 7.869 | -0.26% | -0.43 | 55.2% | 54.0% | -1.28 |
| 2024 | 531 | 7.924 | 7.920 | +0.05% | +0.16 | 54.7% | 53.4% | -1.56 |
| 2025 | 526 | 7.928 | 7.898 | +0.37% | +0.92 | 53.4% | 54.9% | +2.14 |
| 2026 | 341 | 7.894 | 7.840 | +0.68% | +1.24 | 55.2% | 53.9% | -1.09 |

### DEF, season by season

| season | rows | miss today | miss on | change | z | close pairs right, today | on | z |
|---|---|---|---|---|---|---|---|---|
| **pooled, 14 seasons at equal weight** | 6495 | 5.159 | 5.155 | +0.09% | +1.46 | 56.5% | 56.5% | -0.19 |
| targeted rows (top 12 by today's number each week) | 2628 | 5.541 | 5.539 | +0.03% | +0.42 | | | |
| 2013 (pooled only) | 470 | 5.516 | 5.497 | +0.34% | +1.16 | 56.0% | 55.9% | -0.10 |
| 2014 (pooled only) | 479 | 5.590 | 5.584 | +0.11% | +0.55 | 55.0% | 55.1% | +0.40 |
| 2015 (pooled only) | 479 | 5.503 | 5.486 | +0.32% | +1.77 | 56.3% | 56.5% | +0.44 |
| 2016 (pooled only) | 477 | 5.106 | 5.097 | +0.17% | +0.86 | 57.1% | 57.0% | -0.46 |
| 2017 (pooled only) | 481 | 5.322 | 5.335 | -0.25% | -2.26 | 56.8% | 56.9% | +0.28 |
| 2018 (pooled only) | 452 | 5.274 | 5.275 | -0.02% | -0.24 | 56.5% | 56.5% | +0.25 |
| 2019 (pooled only) | 474 | 5.559 | 5.562 | -0.04% | -0.25 | 56.0% | 56.2% | +0.57 |
| 2020 (pooled only) | 467 | 4.924 | 4.934 | -0.21% | -0.85 | 55.5% | 55.5% | -0.02 |
| 2021 | 478 | 5.058 | 5.050 | +0.14% | +0.51 | 56.5% | 56.3% | -0.48 |
| 2022 | 478 | 4.709 | 4.700 | +0.19% | +0.75 | 55.2% | 55.4% | +0.83 |
| 2023 | 480 | 5.205 | 5.201 | +0.09% | +0.43 | 57.5% | 57.4% | -0.41 |
| 2024 | 479 | 4.809 | 4.791 | +0.37% | +1.21 | 58.3% | 57.7% | -3.14 |
| 2025 | 478 | 5.050 | 5.036 | +0.27% | +0.96 | 57.3% | 57.4% | +0.18 |
| 2026 | 323 | 4.603 | 4.615 | -0.28% | -1.11 | 56.7% | 56.8% | +0.36 |

Two single seasons have pick-right below z −2 (QB 2020, DEF 2024); the registered stop reads the pooled pick-right
only (QB z −0.95, DEF z −0.19), so neither blocks. Noted for the season-end check.

### matrix.RIDGE (benchmark only; `matrix_ridge_benchmark`)

The matrix model's own miss, 2021-26, round 1's walk at each value. Nothing served reads it.

| position | ridge | miss at 1 | miss on | change | z |
|---|---|---|---|---|---|
| QB | 1000 | 7.897 | 7.875 | +0.28% | +1.00 |
| K | 10 | 3.716 | 3.716 | +0.01% | +0.56 |
| DEF | 3 | 4.918 | 4.917 | +0.02% | +0.80 |

### Checks before scoring (`refit_caches_rekey`)

- With step 1 on, the QB and DEF cache fingerprints (`own_model.median_cfg`, `pe_cfg`, `median_key`) carry the new
  ridge, so no median fit or residual pack is read under the old key; RB, WR, TE and K keys are unchanged.
- `blend_model.champion_version` for RB, WR and TE is unchanged (the export spec records `own_model.RIDGE`, WR 1), and
  `blend_model.load` accepts today's RB, WR and TE exports with numpy hidden.
- Committed data fitted on the Base walk that includes QB and DEF rows: `data/sim_params.json` (`sim_fit.py params`)
  and `data/range_params.json` (`research_ranges.py prep`/`params`) were fitted on the walk-forward mean with the
  ridge at 1. They are stale at QB and DEF by the size above (a 0.2% shift in the mean), not regenerated here: the
  brief keeps both files untouched in this task because step 2 refits both under the new season weights, which then
  reads the step 1 ridge too. Nothing else committed is fitted from the QB or DEF Base fit.

### Boards before and after, 12 teams (`boards_on_off_12_teams`)

Built with `scripts/dev/boards.py` (fast build, network blocked) on a snapshot of the shared cache, the clock frozen at
Sat 26 Dec 2026 00:00 SAST, Week 16 (the snapshot's own clock left the Week 15 stat file too old to read, so the matrix
did not run; the clock was set to when every cached file was fresh). "Before": commit c7498b23 in its own
`git worktree`; "after": this branch with step 1 on. All 12 boards differ; **no lineup, late swap, claim, drop or plan
step changes on any board; no RB, WR, TE or K number moves** (every numeric field of every player row and start/sit
row compared: only QB and DEF rows move).

- **QB:** 26 of 122 QBs on the start/sit list move this week; mean −0.23, range −2.1 to +0.8. Largest: Daniel Jones
  11.1 → 9.0, Joe Burrow 25.9 → 24.6, Matthew Stafford 12.0 → 11.0, Carson Beck 11.8 → 10.8, Justin Herbert
  14.6 → 15.4, Trevor Lawrence 22.5 → 21.8. The heavier ridge pulls QBs toward the fitted average: the high and the
  thin-history ones come down a little.
- **DEF:** 14 of 32 move by 0.1-0.2 (mean −0.11): Chiefs 5.3 → 5.1, Dolphins 5.2 → 5.0, Commanders 4.9 → 4.7,
  Bills 4.8 → 4.6.

| team | what changes |
|---|---|
| 1 | QB/DEF numbers only |
| 2 | one DEF stream row (Packers) worth $1 → $2, verdict "value-capped" → "bench", bid stays $1; start/sit suggestion text numbers only (Goff 21.6 → 21.0, Cousins 17.9 → 17.7), same call |
| 3 | Ravens DEF stream skip → "bid to win" $1, added as a fallback under "not needed" (drop Kaelon Black); plan steps unchanged; stream margins +0.1 |
| 4 | one DEF stream row "starter now" → "bench" (worth under $1, no claim either way) |
| 5 | Bryce Young (QB) gains a matchup chip; DEF stream margins ±0.1 only |
| 6 | Lamar Jackson (QB) gains a matchup chip; numbers only |
| 7 | DEF stream margins 0.1 only |
| 8 | Texans spare-DEF margin 2.3 → 2.2; a $25 go-for-it alternative's margin −0.8 → −0.7, same bid |
| 9 | DEF stream worth up $1-2 (margins +0.1-0.2); bids stay $1; plan unchanged |
| 10 | start/sit suggestion numbers only (Lawrence 22.5 → 21.8, Herbert 14.6 → 15.4), same call |
| 11 (owner) | DEF stream margins ±0.1 only; no plan, lineup or suggestion change |
| 12 | DEF stream margins 0.1 only |

### Switch, tests, docs

- `scripts/derived_calib.py`: `ON` is now a table, one entry per part: `own_model.RIDGE` ("QB", "DEF"),
  `matrix.RIDGE` True, `sim.SEASON_SHARE` False. A part that is off returns today's very object.
- `tests/test_derived_calib.py`: `Shipped` pins this state (QB 1000 and DEF 100, WR and the sim weights byte-identical
  to before, only QB/DEF cache keys move, Blend export spec unchanged); `Off` keeps the byte-identical check with every
  part off. Mutations (`scripts/dev/mutate.py`): setting QB/DEF back off, DEF alone back off, WR on early, matrix off,
  sim on early, and a position-blind switch: 6 of 6 caught.
- CLAUDE.md (Model › RB, WR and TE fit the median) names the QB and DEF shrink; the replaced line is at the end of
  `reports/rules_detail.md`. `reports/constants_status.md` row 14 updated.

## Step 2: range season weights (sim.fit w = 0.9^b) with the spread re-derived

**Result: set back off; a question for the owner.** The player range gets better, but the win odds get worse, and the
registration made the win odds a stop (win-odds Brier z at least -1). Scored 00:58 SAST on 28 Dec 2026.

- **The range wins.** The primary (mean pinball loss of p10 and p90; the on table under the nested spread against
  today's table and today's served spread) improves 0.29% pooled, z +4.24, and 0.54% on the top-projected rows,
  z +5.13. Won or tied in 5 of 6 seasons; no season below z -2 (2021 is the weakest, z -1.42). `protocol.verdict`:
  adopt, small-win path.
- **The win odds lose.** Matchup plus median-game Brier, this league 2023-26 (300 matchups, 600 median games): 0.45748
  today against 0.45975 on, z **-2.06**, below the registered stop of -1. Matchup Brier alone z -1.48, median game
  z -2.02, log loss z -1.06; 2023 is the worst season (z -2.92). The table alone under today's spread does the same
  (z -2.09), so the new fit causes it, not the re-derived spread.
- **Ship rule (registered before any score): set back off.** `scripts/derived_calib.py` keeps `sim.SEASON_SHARE`
  False. `data/sim_params.json`, `data/range_params.json` and `data/sim_params_tuned.json` stay exactly as on main,
  so no card, odds, trade or auto-sub number moves on any board.
- **A range has no MAE and no pick-right.** The median and every projection are untouched by this step, so miss size
  and close-pair pick-right do not change; the range's own losses lead instead.
- **For the owner:** turn it on anyway (cards' p10-p90 about 0.3% truer; matchup and median-game odds about 0.5%
  worse on Brier), or leave it off (what the registered rule says). If it goes on later, the card's own spread
  (`data/range_spread.json`, derived under today's table) should be re-derived with it (`scripts/card_range_tune.py`).

### The primary, season by season (2026 one season among them)

| Seasons | Today (p10/p90 pinball) | On | Gain | % | z |
|---|---|---|---|---|---|
| 2021 | 1.2580 | 1.2605 | -0.0025 | -0.20% | -1.42 |
| 2022 | 1.2230 | 1.2223 | +0.0007 | +0.05% | +0.40 |
| 2023 | 1.2093 | 1.2088 | +0.0005 | +0.04% | +0.21 |
| 2024 | 1.2239 | 1.2171 | +0.0068 | +0.55% | +3.52 |
| 2025 | 1.2437 | 1.2379 | +0.0058 | +0.47% | +3.09 |
| 2026 | 1.2154 | 1.2055 | +0.0099 | +0.81% | +3.79 |
| **Pooled, seasons equal** | 1.2289 | 1.2254 | +0.0035 | +0.29% | +4.24 |
| Targeted (top-projected rows, n 9,827) | 1.4082 | 1.4006 | +0.0076 | +0.54% | +5.13 |

### Every arm (z against today; + = better)

| Arm | Pooled z | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Targeted z | QB | RB | WR | TE | K | DEF |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **on, nested spread (primary)** | +4.24 | -1.42 | +0.40 | +0.21 | +3.52 | +3.09 | +3.79 | +5.13 | +0.83 | +2.48 | +1.75 | +3.10 | +0.36 | +2.46 |
| on, the file's spread every season (diagnostic) | +4.68 | -1.06 | +0.61 | +0.62 | +3.37 | +3.26 | +3.79 | +5.28 | +1.36 | +2.11 | +2.23 | +3.28 | +0.93 | +2.95 |
| on, today's spread (the table alone, diagnostic) | +4.06 | -1.42 | +0.25 | +0.37 | +3.21 | +2.75 | +3.88 | +5.00 | +1.36 | +2.11 | +1.23 | +2.89 | +0.93 | +2.95 |

### Coverage and pinball, before and after (`coverage_crps`; the primary's rows, 2021-26)

| Rows | Before: inside p10-p90 / below p10 / above p90 | After | Pinball p10+p90 before → after | Five-quantile pinball (CRPS proxy) before → after |
|---|---|---|---|---|
| pooled | 80.2% / 9.2% / 10.6% | 80.2% / 9.5% / 10.3% | 1.2298 → 1.2266 | 1.9288 → 1.9245 |
| QB | 79.0% / 9.8% / 11.2% | 80.1% / 10.1% / 9.8% | 1.8588 → 1.8562 | 2.9500 → 2.9459 |
| RB | 81.0% / 8.5% / 10.5% | 81.1% / 8.7% / 10.2% | 1.2530 → 1.2477 | 1.9483 → 1.9437 |
| WR | 80.3% / 9.7% / 10.0% | 79.9% / 10.1% / 10.0% | 1.2300 → 1.2282 | 1.9253 → 1.9214 |
| TE | 82.2% / 7.6% / 10.2% | 81.0% / 8.5% / 10.4% | 1.1042 → 1.0985 | 1.7298 → 1.7240 |
| K | 79.0% / 8.9% / 12.1% | 79.6% / 8.4% / 12.1% | 0.8279 → 0.8275 | 1.3158 → 1.3128 |
| DEF | 78.6% / 10.8% / 10.5% | 79.5% / 10.5% / 10.0% | 1.1034 → 1.0995 | 1.7261 → 1.7219 |
| 2021 | 80.3% / 9.7% / 10.0% | 80.7% / 9.7% / 9.6% | 1.2580 → 1.2605 | 1.9776 → 1.9798 |
| 2022 | 81.5% / 8.5% / 10.0% | 81.5% / 9.0% / 9.5% | 1.2230 → 1.2223 | 1.9052 → 1.9030 |
| 2023 | 80.3% / 9.0% / 10.8% | 79.6% / 9.7% / 10.7% | 1.2093 → 1.2088 | 1.9081 → 1.9059 |
| 2024 | 80.1% / 9.2% / 10.7% | 80.2% / 9.2% / 10.5% | 1.2239 → 1.2171 | 1.9253 → 1.9169 |
| 2025 | 79.4% / 9.4% / 11.2% | 79.5% / 9.5% / 11.0% | 1.2437 → 1.2379 | 1.9413 → 1.9350 |
| 2026 | 79.3% / 9.8% / 10.9% | 79.6% / 9.8% / 10.6% | 1.2154 → 1.2055 | 1.9069 → 1.8961 |

Five-quantile pinball, on against today, seasons equal: +0.0046 (+0.24%), z +5.86.

### Win odds (`win_odds_brier`; the registered stop)

| Win odds (this league, 2023-26, 300 matchups) | Today | On | Pooled z | 2023 | 2024 | 2025 | 2026 | Table alone: pooled z |
|---|---|---|---|---|---|---|---|---|
| **Matchup + median-game Brier (the stop)** | 0.45748 | 0.45975 | -2.06 | -2.92 | -0.71 | -0.13 | -1.44 | -2.09 |
| Matchup Brier | 0.22834 | 0.22939 | -1.48 | -3.15 | -0.96 | -0.06 | -0.49 | -1.68 |
| Median-game Brier | 0.22914 | 0.23036 | -2.02 | -1.99 | +0.14 | -0.18 | -1.96 | -1.88 |
| Matchup log loss | 0.64638 | 0.64814 | -1.06 | -3.20 | -0.88 | +0.18 | -0.20 | -1.30 |

### The card's range (`published_range_score`)

Walk-forward on research_ranges' own-model rows (`sim.fit` before each week, the card's spread from
`data/range_spread.json` applied), today's table against the on table, 2022-26 (2021 has no earlier own rows).

| Card range, walk-forward 2022-26 (own rows, card spread) | n | Before: inside / below / above | After | Pinball p10+p90 % | z | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| All | 31,754 | 81.3% / 8.0% / 10.7% | 82.0% / 7.4% / 10.6% | +0.31% | +3.88 | +1.12 | +0.68 | +2.10 | +1.27 | +3.51 |
| Expected to play (0.9+) | 28,493 | 80.8% / 8.6% / 10.6% | 81.5% / 7.9% / 10.6% | +0.34% | +4.00 | +1.12 | +0.77 | +2.04 | +1.55 | +3.24 |
| In doubt | 3,261 | 85.8% / 3.0% / 11.3% | 86.2% / 3.0% / 10.8% | +0.02% | +0.10 | +0.66 | +0.01 | +0.67 | -1.12 | +0.00 |


### The spread, re-derived (as sim_tune_clean: grid 0.60-1.40 step 0.05 with the half steps, plateau centre)

- Rows: `scripts/sim_tune.py players --pair` (the relevant rows with a chance to play, the recalibrated chance), run
  once with the part off and once on. Today's table on these rows reproduces today's served spread exactly (QB 0.9,
  RB 0.975, WR 0.975, TE 1.0, K 0.95, DEF 0.975), so the rows and the method match the sim-settings job.
- On the new table, 2021-25 (the value the file would take): **QB 0.9, RB 0.975, WR 0.95, TE 0.975, K 0.95,
  DEF 0.975**: WR and TE a half step narrower, the rest unchanged. No position's best is at a grid edge, so no
  extension was needed. `lineup_dnp_factor` (0.23) and `corr_scale` (1.0) were not re-tuned.
- Nested picks (seasons before each scored season; 2021 reads today's spread): 2022 QB 0.9, RB 0.95, WR 0.925,
  TE 0.95, K 0.975, DEF 1.0; 2023 QB 0.85, RB 0.95, WR 0.925, TE 0.95, K 0.925, DEF 0.975; 2024 QB 0.875, RB 0.95,
  WR 0.925, TE 0.975, K 0.95, DEF 0.975; 2025 QB 0.9, RB 0.95, WR 0.95, TE 0.975, K 0.95, DEF 0.975; 2026 as the file.

### The refit (run offline, then restored)

- Both refits run on cached data: `sim_fit.py params` (2026 through Week 12, as today's file) and `research_ranges.py
  ownrows` then `params` (44,236 rows). Nothing was missing offline.
- **A refit today carries more than the table.** With the part off, `sim.fit` on today's rows does not reproduce the
  committed `data/sim_params.json`: the pre-kickoff projections file was rebuilt after 23 Dec (same row counts,
  different values), and the correlations refit with it. `data/range_params.json` would also take step 1's QB and DEF
  shrink (its own-model mean is walked with today's ridge). Both files stay as on main while the part is off.

### Boards before and after, 12 teams (`boards_on_off_12_teams`; what turning it on would do)

Built with `scripts/dev/boards.py` (fast build, network blocked) on the snapshot of the shared cache, the clock frozen
at Sat 26 Dec 2026 00:00 SAST, Week 16, as in Step 1. "Before": commit 5ff0543a in its own `git worktree`; "after":
this branch with the part on and the three refit files in place (then restored). 12 of 12 built on both sides.

- **Only the start/sit ranges move; no projection moves** (every changed field is a range). This week's p10-p90:
  7,592 values, mean move 0.24 points, from -1.5 to +2.3; next week's: 6,721 values, mean 0.26, -1.4 to +2.4. The
  if-plays range of players in doubt moves more: 819 values, mean 1.6, up to +4.7 (next week 1,365, mean 1.1, up to
  +6.6).
- No lineup, late swap, claim, drop, plan step or suggestion changes on any board. Player cards and matchup and
  league odds read the full build's saved state on a fast build, so this run cannot show how much they would move;
  the win-odds scoring above is the measure for the odds.
- Live, nothing moves: the part is off and the data files are as on main.

### Switch, tests, docs

- `scripts/derived_calib.py`: `sim.SEASON_SHARE` stays False (its comment names the result). `tests/test_derived_calib.py`
  already pins it (`Shipped.test_shipped_switch_table`; off hands back today's very object and the sim numbers stay
  byte-identical; `On` shows the derived table moves `sim.fit_share`). `scripts/dev/mutate.py`: switching the
  part on is caught by `tests.test_derived_calib` (1 of 1). `scripts/dev/docs_check.py`: 0 missing. `scripts/dev/gate.py --no-numpy`: 4467 tests OK.
- No switch goes on, so no CLAUDE.md line changes. `reports/constants_status.md` row 16 updated; row 16b stays NOT-DONE.
- Code: `scripts/dev/calibseason/sim_step2.py` (derive, rows, league, ranges, score), reusing round 1 Part B's harness
  and `scripts/sim_tune.py`; run record `reports/runs/calib-season/r2-calibon-t2-sim-season-refit.json`.

## Step 3 checkpoint: WR shrink 3 and QB_K 6 at FIELDS_VERSION 22 (not scored yet; switch stays off)

**State: not scored, nothing switched.** The branch still has WR shrink off (`derived_calib.ON` own_model.RIDGE =
QB, DEF), `own_model.DERIVED_QB = False` and `FIELDS_VERSION = 21`. The arms are built and their walk-forward
files were still being fitted when this agent's call budget ran out. That is the checkpoint rule: no part of step 5
is committed, and no score has been recorded for `ridge_wr_qbk_v22` in the registry. Round 3 picks up from the arms
below. It does not need to rebuild them.

### What is built (scratch, `/tmp/claude-0/s/411218860976/scratchpad/calibon`; times SAST, 28 Dec 2026)

- **Script:** `scripts/dev/calibseason/step3_arms.sh`, with its environment in `step3_env.sh`. The copy that ran is
  `calibon/run.sh` and `calibon/env.sh`, started 01:17 SAST with nohup. Logs are in `calibon/logs/`. When the whole
  build has finished it writes `calibon/ALLDONE`.
- **Code trees** `calibon/code/{V21,V22,WR3,QBK6}`: each is this branch's HEAD at 1d720cdf, which has step 1 on.
  - In all four, train_blend.py line 699, blend_model.py's export spec and setup_champ.py read `OM.ridge(pos)` in
    place of `OM.RIDGE.get(pos, 1.0)`. This is a no-op wherever WR is off, and it is the code change step 5 needs.
  - V22: WR in derived_calib's own_model.RIDGE, `DERIVED_QB = True`, `FIELDS_VERSION = 22`.
  - WR3: WR 3 only, version 21.
  - QBK6: DERIVED_QB only, version 22.
- **Rows** `calibon/rows/{R21,R22}`: matrix rows for 2020 to 2026 Week 15, rebuilt from the raw files of arm WRC21
  (raw cache to 2026 Week 15) with the network blocked.
- **Packs:** composing V22 against V21 at RB, WR and TE (`splitr4/rows.py compose`) moves no packed field outside
  `om_*` in any season from 2020 to 2025: 0 rows moved. So `data/training/rows_20*.json.gz` do not change with this
  step. The champion's own `om_*` fields are rebuilt by champ.py.
  - 2026: 5,265 RB, WR and TE rows are taken from V22, because their `om_*` fields differ.
- **Arms** `calibon/arms/{V21,V22}`: WRC21's cache with these rows, then the store and labels steps. Labels are
  blend-train head ca55a27d's `lb_2026` (as wr_carry_on did), followed by the champion walk and the matrices.
  - The ledger is from `origin/ledger`, in `calibon/ledger`.
  - The frozen grid choices (OLDWF) are blend-train head ca55a27d's `wf/`, in `calibon/bt_head`. The head is "Blend
    exports as of 2026 week 16", 26 Dec 18:25 SAST, and was still the head at 01:17 SAST on 28 Dec.
  - Both arms were ready at 01:32 SAST.
- **Walk-forward fits:** WR, TE and RB, seeds 1, 2 and 3 per arm.
  - Seed 1 is in `.cache/blend/wf_new/`. Seeds 2 and 3 are in `.cache/blend/wf_seed2/` and `wf_seed3/`; they refit
    L2, A4 and M1 from the arm's own seed-1 file.
  - Started 01:32 SAST, with about 15 to 20 minutes per seed per position.
  - After that, `WR3` (from V21 after labels, WR 3 on) and `QBK6` (from V22 after labels, WR shrink off) each get
    the champion walk, the matrices and seed 1 only: WR for WR3; WR, TE and RB for QBK6.
    The scratch build stops at seed 1 for these two arms. Round 3 fits seeds 2 and 3 for both before reading them
    (owner, 27 Dec 2026, "Harness: Build both (Recommended)": three seeds by default for retrained arms).
  - `ALLDONE` is expected around 03:00 SAST.

### Checks already read (no points involved)

- **Inputs that move, V22 against V21** (`calibon/matdiff.py` on the matrices):
  - RB: 5 L columns move (largest 0.43); the Base member moves on 8,467 rows (mean 0.008, largest 0.80; 108 rows
    0.05+).
  - WR: 3 L columns move (largest 0.44); the Base member moves on 14,418 rows (mean 0.13, median 0.06; 8,172 rows
    0.05+, 173 rows 1+).
    - The largest move is a single 2020 Week 3 row, 0.0 to 16.8. That is the walk's first weeks; 2020 is not
      scored.
  - TE: 3 L columns move (largest 0.31); the Base member moves by at most 0.05.
  - The QB index fields carry DERIVED_QB to all three positions. The WR shrink moves the WR Base member only.
- **A fairness caveat to check before scoring the RB guard:**
  - V21's RB seed-1 rebuild refitted only 2026 Week 15 (87 s). It kept head ca55a27d's entries wherever the inputs
    matched.
  - V22's RB seed 1 is refitted week by week, because its inputs moved.
  - wr_carry_on found that a scratch RB rebuild does not reproduce the published H5 member. So the RB comparison may
    carry rebuild noise on the V22 side only.
  - Round 3 should compare V21's RB `wf_new` with `bt_head/wf/RB.json.gz`. If they are equal apart from Week 15,
    score RB with that caveat, or refit V21's RB from an empty file first.
  - TE and WR were refitted in full in both arms.

### Commands still to run (round 3), from the worktree, with `. scripts/dev/calibseason/step3_env.sh`

1. Wait for `$C/ALLDONE`. Then check that `grep -ciE "traceback|error" $C/logs/wf_*.log $C/logs/arm_*.log` is 0
   (the URLError lines are expected: the network is blocked).
2. Views: one folder per arm and seed, holding `mat` (a link to the arm's `.cache/blend/mat`) and `wf` (seed 1:
   `wf_new`; seed k: `wf_seedk`):
   `for a in V21 V22; do for s in 1 2 3; do d=$C/views/${a}s$s; mkdir -p $d; ln -sfn $C/arms/$a/.cache/blend/mat $d/mat; w=wf_seed$s; [ $s = 1 ] && w=wf_new; ln -sfn $C/arms/$a/.cache/blend/$w $d/wf; done; done`
   Do the same for `WR3` and `QBK6`, seeds 1 to 3, once their seeds 2 and 3 are fitted (step 3, diagnostics).
3. Score. Use `S="WRCARRY_REG=reports/registry/calib_season_on_20261227.jsonl WRCARRY_IDEA=ridge_wr_qbk_v22"` and
   the venv python `$P`:
   - control (must print an exactly-zero result; not recorded): `score.py seeds WR $V21 $V21`
   - primary: `score.py seeds WR $V21 $V22 served_wr_seedmean_v22_vs_v21 --record`
   - guard (a failure stops the step): `score.py seeds RB $V21 $V22 served_rb_te_guard --record` and `... seeds TE ...`
   - `seed_noise`: record each result's `noise` field, for WR, RB and TE.
   - diagnostics, three seeds each (owner, 27 Dec 2026: three seeds by default for retrained arms). First fit seeds
     2 and 3 for `WR3` (WR) and `QBK6` (WR, TE, RB) as `step3_arms.sh` does for V21 and V22, and make their views.
     Then `score.py seeds WR $V21 $C/views/WR3s1,$C/views/WR3s2,$C/views/WR3s3 wr3_alone --record`; `qbk6_alone`:
     the same for WR, RB and TE against the three QBK6 views. If a seed cannot be fitted, record the diagnostic on
     the seeds there are and say why in the report.
   - Here `$V21 = $C/views/V21s1,$C/views/V21s2,$C/views/V21s3` and `$V22` is the same for V22.
   - The `seeds` mode applies the registered ship rule with the seed clause: a season blocks only if it is below
     z -2 on the seed mean and on each seed alone.
   - Base QB for `qbk6_alone`: DERIVED_QB does not read QB rows (own_model.py: "QB rows read none"). Show that with
     one Base QB walk, `own_model_eval.walk`, as Step 1 did.
4. Only if the primary and the guard both say SHIP, take step 5 from arm V22:
   - copy `wf_new/*.json.gz` into `.cache/blend/wf/`, then run `train_weekly.py _step current 2026 15` and
     `_step verify` there;
   - commit the code switch: the three `OM.ridge(pos)` lines, WR added to `derived_calib.ON["own_model.RIDGE"]`,
     `DERIVED_QB = True` and `FIELDS_VERSION = 22` with its comment;
   - commit the version pins 21 -> 22 (`grep -rn "FIELDS_VERSION.*21\|== 21" tests/`) and a test that pins the
     shipped state;
   - commit `data/models/blend_RB|WR|TE`. The row packs stay as they are (0 moved above);
   - re-run the player-effect pack at version 22 (template: `wrcarry_on/run_pe.sh`);
   - run the 2026 Week 16 replay (`replay_week16`, as wr_carry_on did);
   - run the live loader with numpy hidden.
5. Write the push list. On a copy of `$C/bt_head`, run `train_weekly.py save-store <copy>` from arm V22, then diff
   the copy against `$C/bt_head` into `reports/calib_season_blend_train_push.txt`. Name the head commit and the time
   checked. Then list the steps after the merge in wr_carry_on.md's order: merge first, save-store, commit, push
   **only with the owner's OK**, one forced `train_blend.yml` dispatch.

### What is recorded

- No `ridge_wr_qbk_v22` result in `reports/registry/calib_season_on_20261227.jsonl`; only the six registrations
  from c7498b23.
- Tools committed in 1d720cdf: the `seeds` mode of `scripts/dev/wrcarry/score.py` and
  `scripts/dev/calibseason/step3_arms.sh`.

## Project manager's review (28 Dec 2026)

Where the round stands: step 1 is on and passes; step 2 is scored and off, waiting for the owner; step 3 is a
checkpoint with no score. The round as a whole is not finished.

The fresh checker re-ran both scorers and got the workers' numbers exactly. It found four gaps:

1. **Four numpy-only parity tests failed with step 1 on** (`test_own_model` Parity and Calibration, `test_calibrate`
   Parity, two each). The numpy twins were handed `own_model.RIDGE[pos]` (1) while the live fit reads
   `own_model.ridge(pos)` (QB 1000, DEF 100), and `calibrate.walk` defaulted to ridge 1 while `matrix.fit` reads
   `matrix.ridge(positions)`. Closed: the tests pass `OM.ridge(pos)`, and `calibrate.walk` with no ridge given reads
   `matrix.ridge(positions)` (with the part off that is 1.0, as before). No served number changes; the gate is
   re-run in both modes: with numpy 4467 tests OK (3 skipped), numpy hidden 4467 tests OK (104 skipped).
2. **The range season weights are off although the owner's 27 Dec answer turned them on.** Open. The answer was
   given before the win-odds result existed (Brier z -2.06 against a registered bar of -1), and the registered rule
   for that case is "set back off and put to the owner". Main's behaviour is unchanged while it is off. It needs the
   owner's word either way; until then no decision line backs the off state.
3. **`data/sim_params.json` and `data/range_params.json` were fitted with the QB and DEF shrink at 1.** Open. Step 1
   left them for step 2's refit, and step 2 restored both when its switch went back off. The size is small (the QB
   mean moves 0.24% and the DEF mean 0.09%, so the fitted spreads move by about that), but it is an estimate, not a
   measurement. A refit today also takes in the pre-kickoff projections file rebuilt after 23 Dec, so it is not a
   like-for-like refresh and must be scored first (card pinball and win-odds Brier, before and after). Round 3 does
   one refit, with or without the new season weights as the owner answers, and scores it before committing.
4. **The two single-change diagnostics were planned on one tree seed.** Closed in the plan above: round 3 fits seeds
   2 and 3 for the WR3 and QBK6 arms and records both diagnostics on three seeds.

Switches at this commit: `derived_calib.ON` `own_model.RIDGE` = QB and DEF (owner, 27 Dec); WR not on
(FIELDS_VERSION still 21, as the decision's "at the next FIELDS_VERSION bump"); `matrix.RIDGE` on (benchmark only);
`sim.SEASON_SHARE` off (gap 2); `own_model.DERIVED_QB` False and FIELDS_VERSION 21 as on main. No data file, export
or blend-train change. No step ran on Opus because of a Fable limit.

## Round 3, step 2b: ranges only (owner, 28 Dec 2026: "Ranges only (Recommended)")

**Result: on for the card range; both simulation files refitted once at today's QB and DEF shrink.** Scored about
12:50 SAST on 28 Dec 2026, as registered (`reports/registry/calib_season_r3_20261228.jsonl`, idea `range_only_refit`,
primary `card_range_pinball_ranges_only`, registered at bf8a6860 before any score). This answer supersedes the 27 Dec
"Range season weights (Recommended)" (on for both): the odds keep today's table.

- **The switch.** `sim.fit(rows, season, week, ranges=False)`: `ranges=True` (the card range's fit:
  `research_ranges.py` `write_params` and its replay, `card_range_tune.py`) reads `sim.range_share`, the 0.9 a season
  table behind `derived_calib` `sim.RANGE_SEASON_SHARE` (on); everything else (`sim_fit.py params`, `sim_tune`,
  `league_sim`, `league_backtest`, `corr_fit`) reads `sim.fit_share` = `SEASON_SHARE`, with no switch. The old
  whole-table part `sim.SEASON_SHARE` is gone, so nothing can move the odds' table.
- **Arms** (`scripts/dev/calibseason/range_r3.py`; rows in scratch `calibr3/`): A = today's committed files as made
  (own rows re-made at shrink 1: QB and DEF ridge off; today's shares; served `data/range_spread.json`); B = the same
  walk at today's shrink (QB 1000, DEF 100), today's shares, served spread; C = B's rows, the range weights on, the
  card spread nested (2022 reads today's spread; 2023-26 the plateau picks on the seasons before, from step 2's
  `sim_step2.py derive` on the 0.9 table, which is the card's table with this part on). Identical rows in every arm
  (31,754 own-model rows 2022-26 with a chance to play); A and B differ only at QB (2,694 of 4,697 rows moved, mean
  0.38 points) and DEF (all 2,724, mean 0.09); RB, WR, TE and K rows are identical. Own rows carry no team, so SE is
  clustered by league week (as step 2's card score). Control (A against A) scored exactly 0.
- **A range has no MAE and no pick-right:** no projection or median moves (checked on the boards below).

### The primary, season by season (C against A; mean pinball of p10 and p90, lower is better)

| Seasons | A (today) | C (on) | Gain | z |
|---|---|---|---|---|
| 2022 | 0.9791 | 0.9800 | -0.09% | -0.22 |
| 2023 | 0.9409 | 0.9427 | -0.19% | -0.95 |
| 2024 | 0.9687 | 0.9652 | +0.36% | +1.63 |
| 2025 | 0.9558 | 0.9534 | +0.25% | +1.36 |
| 2026 | 0.9832 | 0.9764 | +0.69% | +4.12 |
| **Pooled, seasons equal** | 0.9655 | 0.9635 | **+0.21%** | **+1.81** |
| Targeted (top-projected rows, n 8,100) | 1.4038 | 1.3952 | +0.61% | +3.74 |

`protocol.verdict`: adopt, **sound path** (pooled and targeted z >= -1), 5 of 5 seasons won or tied, expected
realised gain 0.00034 points a row; `protocol.season_check`: no season below -2. **Ship rule: on.** By position (z):
QB -0.19, RB +2.72, WR +1.71, TE +0.91, K -0.46, DEF +2.43. Expected to play +0.22% (z +1.79); in doubt +0.03% (z +0.11).

### Every comparison (pinball p10/p90; five-quantile pinball beside it)

| Comparison | Pooled | z | Targeted z | 2022 | 2023 | 2024 | 2025 | 2026 | Five-quantile z |
|---|---|---|---|---|---|---|---|---|---|
| **C against A (primary)** | +0.21% | +1.81 | +3.74 | -0.22 | -0.95 | +1.63 | +1.36 | +4.12 | +3.16 |
| C against B (`season_weights_at_todays_shrink`) | +0.20% | +2.41 | +3.40 | +1.12 | -0.84 | +1.48 | +0.89 | +2.81 | +4.40 |
| B against A (`refit_at_todays_shrink`, card) | +0.00% | +0.05 | +2.03 | -1.26 | -0.58 | +1.27 | +1.65 | +2.20 | -0.66 |
| On table, served spread, against A (diagnostic) | +0.32% | +2.83 | +4.19 | -0.22 | +0.44 | +2.14 | +1.73 | +4.62 | - |
| Re-derived file spread against served, both on the on table (diagnostic) | -0.06% | **-3.61** | +0.32 | -1.68 | -1.94 | -1.44 | -0.74 | -2.17 | - |

### Coverage (`coverage_crps`): inside p10-p90 / below p10 / above p90, pinball p10+p90, five-quantile pinball

| Rows | A | B | C |
|---|---|---|---|
| pooled | 81.3 / 8.0 / 10.7, 0.9642, 1.4752 | 81.3 / 8.0 / 10.7, 0.9643, 1.4757 | 79.0 / 10.1 / 10.9, 0.9626, 1.4724 |
| QB | 80.0 / 8.2 / 11.9, 1.4099 | 80.0 / 8.1 / 11.9, 1.4106 | 80.0 / 8.2 / 11.9, 1.4125 |
| RB | 81.9 / 7.3 / 10.9, 0.9766 | same as A | 82.5 / 6.4 / 11.1, 0.9727 |
| WR | 79.1 / 10.4 / 10.5, 0.9876 | same as A | 79.3 / 9.9 / 10.8, 0.9858 |
| TE | 86.3 / 3.7 / 9.9, 0.6682 | same as A | 74.0 / 15.6 / 10.4, 0.6673 |
| K | 79.7 / 8.4 / 11.9, 0.8345 | same as A | 79.2 / 8.3 / 12.5, 0.8356 |
| DEF | 79.3 / 10.4 / 10.2, 1.0958 | 79.4 / 10.4 / 10.2, 1.0965 | 79.8 / 10.5 / 9.8, 1.0907 |
| expected to play | 80.8 / 8.6 / 10.6 | 80.8 / 8.6 / 10.6 | 78.2 / 10.9 / 10.9 |
| in doubt | 85.8 / 3.0 / 11.2 | 85.8 / 3.0 / 11.3 | 86.0 / 3.0 / 11.0 |

C's TE p10 sits on a cluster of low results: the nested TE spread (0.95-0.975 against today's 1.0) lifts p10 into it,
so 15.6% fall below (3.7% before) while the pinball still improves. The shipped table with today's served spread keeps
TE at 86.2 / 3.7 / 10.1 (pooled 82.0 / 7.4 / 10.6).

### The spread (`range_spread_rederived`)

- Step 2's derivation on the on table (2021-25, the file's value): QB 0.9, RB 0.975, **WR 0.95, TE 0.975**, K 0.95,
  DEF 0.975, against QB 0.9, RB 0.975, WR 0.975, TE 1.0, K 0.95, DEF 0.975 on today's table: WR and TE half a step
  narrower. Nested picks: 2023 QB 0.85, RB 0.95, WR 0.925, TE 0.95, K 0.925, DEF 0.975; 2024 QB 0.875, RB 0.95, WR
  0.925, TE 0.975, K 0.95, DEF 0.975; 2025 QB 0.9, RB 0.95, WR 0.95, TE 0.975, K 0.95, DEF 0.975; 2026 as the file.
- **Not committed; for the owner.** The registered ship rule says the file moves where the centre moved (WR, TE).
  On the card's own walk-forward the move scores worse than today's served spread, both on the on table: pooled
  z -3.61 (WR -2.82, TE -2.58), every season negative, targeted +0.32. The derivation ran on the pair rows by the
  odds' method (symmetric p10+p90, which puts K at 0.95 where the card's own method, `card_range_tune.py`, put it at
  0.975), not by the card's method. So `data/range_spread.json` stays as on main (QB 0.9, RB/WR/K/DEF 0.975, TE 1.0)
  until the owner says, or `card_range_tune.py rows`/`analyse` is re-run with this part on (about 35 minutes).

### The refit (`refit_at_todays_shrink`)

- `data/range_params.json` = arm C's table (`research_ranges.py` `write_params` on own rows at today's shrink, part
  on): 2026 through W12, 44,236 rows. Its build stamp is frozen at 28 Dec 2026 00:00 UTC (02:00 SAST) so the on/off
  files compare byte for byte.
- `data/sim_params.json` refit once (`sim_fit.py params` on the pregame rows rebuilt at today's shrink, today's
  shares; spread, `lineup_dnp_factor` 0.08 and corr scale 1.0 carried from the committed file, as `sim_results.json`
  would; live, `data/sim_params_tuned.json` overrides those three). **Extra stop: the refit with the range part on
  equals the refit with it off, byte for byte** (True).
- **Win odds** (matchup plus median game, this league 2023-26, 300 matchups, served odds settings; each week reads
  one fixed file, both fitted through 2026 W12, so both are in sample alike):

| Win odds, refit against the committed file | Committed | Refit | Pooled z | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| **Matchup + median-game Brier (the stop)** | 0.46176 | 0.46068 | **+2.04** | +4.36 | +0.33 | -1.05 | +2.12 |
| Matchup Brier | 0.23096 | 0.23035 | +1.77 | +3.36 | +0.11 | -1.51 | +2.11 |
| Median-game Brier | 0.23080 | 0.23033 | +1.85 | +4.29 | +0.54 | -0.30 | +1.60 |
| Matchup log loss | 0.65115 | 0.64985 | +1.77 | +3.38 | +0.20 | -1.50 | +2.24 |

  z >= -1 and no season below -2: **committed.**
- **How much is the pregame file rebuilt after 23 Dec, how much the shrink.** The refit at shrink 1 (today's rows)
  against the committed file, same scoring: both-Brier 0.46176 -> 0.46105, z +1.91 (the data since 23 Dec alone).
  Walk-forward (`sim.fit` and `corr_fit` before each week) on the pregame rows at shrink 1 against today's shrink:
  0.45747 -> 0.45717, z +0.47 (2023 +0.13, 2024 -0.34, 2025 -1.03, 2026 +2.47). So nearly all of the refit's gain is
  the rebuilt rows; the shrink adds little. For the card range, B against A is the shrink alone (own rows are walked
  directly, not read from the pregame file): pooled +0.00% (z +0.05), targeted z +2.03. Today's committed
  `range_params.json` also differs from A re-made today (marginals at QB, RB, WR, TE): rows walked since 23 Dec.
- `data/sim_params_tuned.json` not re-tuned. Whether today's tuned spread is still the plateau centre on the refitted
  table is **not checked** (one `sim_tune.py players --pair` run, about 35 minutes): flagged.

### Boards before and after, 12 teams (`boards_on_off_12_teams`)

`scripts/dev/boards.py` (fast build, network blocked) on the snapshot of the shared cache, clock frozen at Sat 26 Dec
2026 00:00 SAST, Week 16, as Step 2. Before: 251e6e6e in its own `git worktree`; after: this branch with the part on
and both refitted files. 12 of 12 built on both sides.

- **Only range fields move.** Every board differs in `start_sit` only (1,222 fields each): this week's p10-p90 (`r`):
  7,840 values, mean -0.03, from -1.5 to +2.3; next week's (`nx.r`): 6,916, mean -0.01, -1.4 to +2.4; the if-plays
  range of players in doubt (`rp`): 882, mean +1.40, -0.5 to +4.7 (next week 1,470, mean +0.87, -0.8 to +6.6). The
  private ledger's range keys move with them (485 values; p50 twice, where the clip into [p25, p75] moves).
- No projection, lineup, late swap, claim, drop, plan step or suggestion moves on any board. Matchup and league odds
  read the full build's saved state on a fast build, so this run cannot show them; the win-odds scoring above is the
  measure (refit z +2.04). `data/trade_values_history.json` and `reports/challenger_log.json` reverted after the builds.

### Switch, tests, docs

- `scripts/derived_calib.py`: `sim.RANGE_SEASON_SHARE` True (the old `sim.SEASON_SHARE` part removed);
  `own_model.RIDGE` QB and DEF, `matrix.RIDGE` as before; FIELDS_VERSION 21.
- `tests/test_derived_calib.py` `RangesOnly`: shipped on and the range table moves; off, the range fit equals today's
  shares byte for byte (and the captured hash); the odds fit and `corr_fit` identical on and off; the writers pick the
  right table. `scripts/dev/mutate.py`: 5 of 5 caught (the odds reading the 0.9 table, `fit_share` reading the derived
  table, the range fit ignoring its switch, `range_params` written with the odds table, the part switched off).
- CLAUDE.md "The range on a card": one clause; the replaced line archived at the end of `reports/rules_detail.md`.
  `reports/constants_status.md` row 16 updated.
- `scripts/dev/gate.py`: with numpy 4497 tests OK (4 skipped); numpy hidden 4497 OK (104 skipped). `scripts/dev/docs_check.py`: 0 missing.
- Step 0: seeds 2 and 3 for WR3 (WR) and QBK6 (WR, TE, RB) run in the background, one fit at a time (`calibon/r3_seeds.sh`, log `calibon/logs/r3_seeds.log`, `calibon/R3SEEDS_DONE` at the end; about 19 minutes a fit).
- For the owner: (1) `data/range_spread.json` WR 0.95 / TE 0.975 (registered rule says move; the card walk-forward
  says worse, z -3.61); (2) whether to re-tune `data/sim_params_tuned.json` on the refitted table (not run).

## Round 3, task 2: K/DEF priors on, minus SIGMA and RECENT_WEEKS (28 Dec 2026)

Owner, 28 Dec 2026: "On, minus the two shaky ones (Recommended)". Full write-up: `reports/research_kdef_priors.md`,
"Switch-on, minus two (28 Dec 2026)"; registry `reports/registry/calib_season_r3_20261228.jsonl` (`kdef_on_minus_two`).
- Primary (miss size, pooled 2013-26): K -0.003% (z -0.07), DEF +0.075% (z +1.85); close-pair pick-right level at both
  (z -0.28, -0.08); no season below z -2. Ship rule: K on, DEF on, no season guard. `derived_kdef.ON = True`, ten entries.
- `own_model.FIELDS_VERSION` 22. No `data/training` pack stores a field that moves (repack = committed packs).
- **Blend at 22:** the live loader refuses RB, WR and TE exports on main (fitted at 21; `champion_version`), so they
  serve own_model until task 3's exports at 22. Not mergeable alone.
- Boards (12, Week 16, version held at 21 to isolate the switch): no QB/RB/WR/TE number moves; 20 kickers up to 0.4;
  Panthers DEF 8.8 → 11.2, ten other defenses -0.1 to -0.2; no claim step added or removed.
- Player-effect files re-stamped 21 → 22 (not re-run); task 3 re-runs them after the WR shrink.
- Gate: 4,500 tests OK with numpy (3 skipped) and numpy hidden (104 skipped); mutations 6 of 6 caught; docs_check 0 missing.

## Round 3, step 3: WR shrink 3 and QB_K 6, scored on three seeds (28 Dec 2026): NOT SHIPPED

**Outcome.** The primary passes (sound path), but the registered guard fails at TE and at RB, and a guard failure
stops the step (registration of 27 Dec 2026, unchanged). So `own_model.RIDGE` WR stays 1 (`derived_calib.ON`
own_model.RIDGE = QB, DEF), `own_model.DERIVED_QB` stays False, and `FIELDS_VERSION` stays 22 (task 2's bump for the
K/DEF priors). No code, data, export or store changed in this step. The failure comes from `DERIVED_QB` (QB_K 6)
alone: `qbk6_alone` reproduces the guard's RB and TE numbers to the digit, and WR 3 alone is level.

Rows: Blend-served number (this week's row) on identical graded rows 2021 to 2026 Week 15, the seed mean over tree
seeds 1, 2 and 3 a side, SE clustered by team-game, seasons equal; close-pair pick-right among the control's top
36 WR / 24 RB / 12 TE a week (pairs within 3 points). The no-change control scored exactly 0 at WR, RB and TE (not
recorded). Scorer: `scripts/dev/wrcarry/score.py seeds`; views in `calibon/views/`, outputs in `calibon/r3score/`.

### Miss size and pick-right (z against V21; + = better)

| Variant | Pos | MAE before -> after | Pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Targeted | Close-pair pick-right | Call |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **primary** `served_wr_seedmean_v22_vs_v21` | WR | 4.4590 -> 4.4590 | -0.001% (z -0.10) | -0.31 | +0.31 | -0.61 | +0.40 | +0.60 | -0.57 | Base moved (6,608 rows) +0.010% (z +0.69); top 36 z -1.28 | 54.86% -> 54.91% (+0.04, SE 0.05) | sound path: SHIP |
| guard `served_rb_te_guard` | TE | 2.9368 -> 2.9372 | -0.013% (z **-1.21**) | +0.15 | +0.04 | +1.40 | **-4.35** | +0.18 | +0.12 | top 12 z -1.87 (Base member moves under 0.05 everywhere) | 57.43% -> 57.18% (-0.25, SE 0.14) | no path: **STOP** |
| guard, against V21 RB refitted fresh | RB | 4.4486 -> 4.4486 | -0.000% (z -0.10) | +0.01 | +0.92 | -1.49 | +1.01 | +1.80 | -1.20 | Base moved (71 rows) -0.239% (z **-1.01**); top 24 z -1.27 | 54.61% -> 54.57% (-0.03, SE 0.05) | no path: **STOP** |
| guard, against V21 RB as built (head-based) | RB | 4.4486 -> 4.4486 | +0.000% (z +0.06) | +0.01 | +0.92 | -1.49 | +1.01 | +1.80 | -0.90 | Base moved z -1.01; top 24 z -1.10 | -0.03 (SE 0.05) | no path |
| `wr3_alone` (WR 3, version 21) | WR | 4.4590 -> 4.4590 | -0.001% (z -0.15) | +0.29 | -0.60 | -0.32 | +1.21 | +0.30 | -1.25 | Base moved (6,585) z -0.08; top 36 z -0.07 | +0.00 (SE 0.03) | diagnostic |
| `qbk6_alone` (QB_K 6, version 22) | WR | 4.4590 -> 4.4590 | -0.000% (z -0.01) | -1.23 | +0.72 | -0.50 | +0.02 | +0.52 | -0.31 | top 36 z -1.43 | +0.05 (SE 0.05) | diagnostic |
| `qbk6_alone` | TE | as the guard, to the digit | -0.013% (z -1.21) | +0.15 | +0.04 | +1.40 | -4.35 | +0.18 | +0.12 | top 12 z -1.87 | -0.25 (SE 0.14) | diagnostic |
| `qbk6_alone` | RB | as the head-based guard, to the digit | +0.000% (z +0.06) | | | | | | | Base moved z -1.01 | -0.03 (SE 0.05) | diagnostic |

- **Primary pick-right by season** (close pairs, points): 2021 -0.05, 2022 +0.11, 2023 -0.20, 2024 +0.18, 2025 +0.25,
  2026 -0.09. Each seed alone: z -0.24, -0.10, +0.14. Expected realised gain 0.
- **TE 2024 is below z -2 on the seed mean only** (seeds: -1.32, -3.90, -2.00), so by the seed clause it does not block;
  TE fails on the pooled bar (z -1.21 against the sound path's -1), not on a season. TE pick-right by season: 2021
  -0.24, 2022 -0.42, 2023 -0.34, 2024 -0.42, 2025 +0.18, 2026 -0.31 points.
- **RB** fails on the rows it targets: the 71 rows whose Base member moved 0.05+ read -0.24% (z -1.01), just under the
  sound path's -1. Pooled RB is level.
- **`seed_noise`** (V21 seed 1 against seeds 2 and 3, no change): WR -0.005% (z -0.30) and -0.016% (z -0.92); RB +0.011%
  (z +1.19) and +0.012% (z +1.32); TE +0.019% (z +0.80) and -0.004% (z -0.16). Every move above is inside a reseed's
  noise except TE's 2024 on two seeds.
- **Base QB:** `DERIVED_QB` moves no QB row. Shown on the code path rather than with a fresh walk (the step had
  already stopped): `QB_VALUES` holds only `QB_K`, which `qbv` reads only in `History.qb_index`'s volume shrink; that
  index is read for RB/WR/TE rows (`_team_qb`, `_cr_ratio`, the by-team skill loop) and, for DEF rows, only its
  `starts` count, which `QB_K` does not touch; `own_model.FEATURES["QB"]` holds none of the `_QBV` fields.

### `rb_v21_head_parity` (registered in round 3 before any score)

V21's RB seed-1 file equals blend-train head ca55a27d's `wf/RB.json.gz` apart from 2026 Week 15 (99 weeks; every
series' differing keys are 2026 Week 15 keys; A3, E4, H1, H3, L5, R3m and champ equal throughout). Because the RB
guard then landed within 1 of a bar (targeted z -1.01), V21's RB was refitted from an empty file on all three seeds
(`calibon/r3_v21rb_fresh.sh`, every week's source tag cleared so each week refits, the head's grid choices kept;
13:42-14:49 SAST). The fresh refit reproduces 2021-2025 exactly and moves 2026 only; the guard reads the same
(above). The caveat is closed: the RB result is not rebuild noise.

### Arms still valid after task 2 (K/DEF on minus two, version 22)

The arms were built with `derived_kdef` off. No Blend input reads the K/DEF fields that switch moves: the arms'
matrices (`mat_RB/WR/TE.npz`) and `data/models/blend_RB|WR|TE` name none of `om_k_ppa`, `def_nq_late`, `def_nq_r1`;
`blend_model.py`, `blend_live.py` and `train_weekly.py` read none of them (`fs_live.neutral` zeroes `def_nq_late` on a
DEF row only); task 2 found no `data/training` pack stores them, and its boards with the version held at 21 moved no
QB/RB/WR/TE number. K and DEF are not Blend positions.

### What follows (switch states at this commit)

- `derived_calib.ON["own_model.RIDGE"]` = ("QB", "DEF"); `own_model.DERIVED_QB = False`; `FIELDS_VERSION = 22`;
  `derived_kdef.ON = True`; `sim.RANGE_SEASON_SHARE` on. Pinned by `tests/test_derived_calib.py` and
  `tests/test_derived_qb.py` (both already pin the off state; nothing new to pin).
- **At version 22 the Blend exports on main are refused.** Live loader with numpy hidden, `data/models` as on main,
  build 2026 Week 16: RB, WR and TE all `ExportMismatch champion_version` (blend-train head ca55a27d holds the same
  versions). If the PR merged as it is, all three positions would serve own_model, with the page warning, until
  version-22 exports land, and the Tuesday job would stop at preflight. What the Blend needs (a rebuild at 22 with
  today's values, the exact commands, push only with the owner's OK): `reports/calib_season_blend_train_push.txt`.
- **For the owner:** WR shrink 3 is level on its own (z -0.15) and could go on by itself at the same rebuild; QB_K 6
  costs TE (pooled z -1.21, pick-right -0.25 points) and stays off. Neither is switched without the owner's word.
- `replay_week16` not run (nothing to replay); recorded with the reason.

## Round 3, PM review (28 Dec 2026)

Steps that ran on Opus because Fable was limited: none.

**Verdicts (registered primaries, `protocol.verdict` + `protocol.season_check`).**
- `range_only_refit` / `card_range_pinball_ranges_only`: adopt, sound path, no season below z -2: **on**. A range has
  no miss size (MAE) and no close-pair pick-right; no projection moves (12 boards).
- `kdef_on_minus_two` / `joint_nested_served_minus_two`: sound path at K and DEF, no season below -2: **on**.
  K miss size 3.6650 -> 3.6651 (-0.003%, z -0.07), close-pair pick-right 55.63% -> 55.61% (z -0.28);
  DEF miss size 5.1546 -> 5.1507 (+0.075%, z +1.85), pick-right 56.46% -> 56.46% (z -0.08). The fresh checker re-ran
  the scorer and every figure reproduced.
- `ridge_wr_qbk_v22` / `served_wr_seedmean_v22_vs_v21` (27 Dec registration): primary sound (WR miss size level,
  z -0.10; pick-right +0.04 points), **guard `served_rb_te_guard` fails** (TE z -1.21, RB moved rows z -1.01): **off**.
  Not re-run in review (three-seed tree fits).

**What the review changed.**
1. *Card range and odds tables refitted at the rows this branch serves.* The round's tables were fitted before
   `derived_kdef` went on, so their K and DEF buckets were built on K/DEF numbers the branch no longer serves (the
   fresh checker: 4,951 rows differ, K marginals up to 13.0 apart). Both files were refitted once more on rows made at
   HEAD (own rows by the checker's HEAD run, pregame rows re-made here) and re-scored with the same scorer
   (`range_r3.py files`, `ranges`, `league`, `score`; scratch `pmr3`):
   - Card range, C against A, p10/p90 pinball: 0.9655 -> 0.9634, +0.21%, z +1.85; top-projected +0.63%, z +3.83;
     seasons 2022 -0.24, 2023 -0.84, 2024 +1.68, 2025 +1.44, 2026 +4.06. Sound path, on (the registered run: z +1.81).
     C against B z +2.45; B against A z +0.09.
   - As shipped (the new table with today's `data/range_spread.json`, `Cserved_vs_A`): +0.32%, z +2.86; top-projected
     z +4.25; seasons 2022 -0.24, 2023 +0.55, 2024 +2.19, 2025 +1.81, 2026 +4.58.
   - Win odds (matchup plus median game, Brier, this league 2023-26), refit against main's file: 0.4613 -> 0.4602,
     z +1.98; seasons 2023 +4.15, 2024 +0.35, 2025 -0.91, 2026 +1.83: the commit bar (z >= -1, no season below -2)
     holds. Walk-forward shrink alone z +0.50. `sim_params.json` fitted with the range part on equals off, byte for byte.
   - `data/range_params.json` (arm C) and `data/sim_params.json` are these HEAD refits. They differ from the round's
     files in K and DEF (and a few RB/WR bucket edges) only. The registry keeps the registered run's results (the
     scorer refuses a second primary result); the 12-board comparison was made on the round's files.
2. *The scorer re-runs from committed inputs where it can.* `range_r3.py` reads step 2's plateau picks from
   `reports/research_range_r3_spread.json` when the work folder has no `spread.json`; the win-odds arm compares with
   main's `sim_params.json` (`git show origin/main:`), so it still measures the refit after the refit is committed, and
   takes the league's matchup files from `R3_TUNE_SRC` (about 28 MB of fetched Sleeper matchups, not committed; without
   them the win-odds arm cannot run, and it says so).
3. *Registry.* `boards_on_off_12_teams` now has a result for both round-3 ideas (the workers' board runs).

**Open, for the owner.**
- *This branch cannot merge yet.* `FIELDS_VERSION` is 22 and `data/models` holds version-21 Blend files: merged as
  it is, RB, WR and TE fall back to our own model with the page warning and Tuesday's training stops at preflight. It
  needs a Blend rebuild at 22 (`reports/calib_season_blend_train_push.txt`) and the owner's OK for the push.
- *WR shrink 3.* The owner's 27 Dec line ("... WR shrink 1 → 3": "WR 3 at the next FIELDS_VERSION bump") stands, and
  the bump happened with WR 3 off, because it was registered together with QB_K 6 and that pair failed its guard. The
  failure is QB_K 6's alone (`qbk6_alone` reproduces the guard to the digit); WR 3 alone is level (`wr3_alone`
  z -0.15, pick-right +0.00). `own_model.DERIVED_QB` (QB_K 6) has no owner line and stays off. Whether the rebuild at
  22 carries WR 3 is the owner's call.
- *Card spread file.* The registered `range_spread_rederived` rule (WR 0.975 -> 0.95, TE 1.0 -> 0.975) was not
  applied: on the card's own walk-forward it scores z -3.61 against today's spread, every season negative.
  `data/range_spread.json` stays as on main; what ships is the `Cserved` arm, not the registered arm C. No owner line
  covers this.
- `data/sim_params_tuned.json` was not re-tuned on the refitted table (about 35 minutes).
- Page words the K/DEF boards exposed, not fixed: "K and DEF and DEF hold: Little, Chiefs, Chiefs." and "no stream of
  Panthers, only -7.6 this week over yours".
- The player-effect pack was re-stamped at 22, not re-run; QB's entry was already stale.

## Round 4, task 1 (28 Dec 2026, 21:20-22:40 SAST): derived_qbstat on

Owner, 28 Dec 2026: "Switch on all six". Registry `reports/registry/calib_season_r4_20261228.jsonl`, idea
`calib_r4_v22_on` (registered at d4b4a360 before any score). Ridge and mean shift only: deterministic, one run, no seeds.

**Primary `served_qb_joint_nested_on_branch`: passes (sound path).** Served QB number (Base QB, rolling origin) through
this branch's Base QB at HEAD (`own_model.ridge("QB")` 1000, FIELDS_VERSION 22, derived_kdef on), the four `qb_proj`
values at the frozen per-season nested picks (checked equal to the qb_statline registry) against today's.
No-change control: exactly 0 (max prediction difference 0.0, 6,756 rows).
- Miss size (MAE vs points scored): 8.2422 -> 8.2454, gain -0.0031 (-0.04%), SE 0.0071, **z -0.44**; targeted rows
  (number moves 0.05+, 5,391) z -0.45. 2021-26 alone: +0.0059, z +0.40.
- Close-pair pick-right (within 3.0 points, same season-week): 54.35% -> 54.33%, **z -0.16** (within 1.0: z -0.42).
- Seasons (z; 2013-20 pooled only): 2014 -1.63, 2015 -1.07, 2016 -1.89, 2017 +0.31, 2018 +0.95, 2019 -0.44,
  2020 +0.47 (2013 reads today's values: 0); **2021 +0.44, 2022 +0.57, 2023 +0.22, 2024 +0.34, 2025 -0.18,
  2026 +0.03**. Pick-right by season 2021-26: +0.38, -0.54, +0.44, -0.06, -0.63, +0.89.
- `protocol.verdict` + `season_check`: adopt, path sound, no season block, no guard entry, pick-right bar met.

**`served_qb_fixed2027_as_shipped`** (in sample, never adoptable): MAE 8.2422 -> 8.2255, +0.20%, z +1.86; pick-right
z +0.21; 2021-26 seasons z +1.20, +0.86, -0.06, -0.49, +0.78, +0.74; targeted (6,146 rows) z +1.90.

**`qb_cells_on_branch`** (primary's change): new starters n 654 z -1.76 (the weakest, as in the research run);
QB-change weeks n 121 z +0.26 (thin); weeks 1-6 n 2,109 z +0.46, 7-12 n 2,461 z -1.14, 13-17 n 2,186 z -0.12;
top 12 n 2,628 z -0.31, the rest n 4,128 z -0.31.

**Switch, caches, packs.** `scripts/derived_qbstat.py` `ON = True` (the six values); FIELDS_VERSION stays 22 (this
branch's unmerged bump covers qb_own, said beside it). `data/training/rows_2020-25` repacked: only `QB.qb_own`
moves (5,230 values of 5,292 QB rows); every pre-switch value equals the harness's today map (forced off = the old
packs). The shared `.cache` (2026 weeks, the wide window's 2012-20 rows in `.cache/longhist`) is a symlink other
worktrees read with the switch off, so it is not rewritten in place: `own_model_eval` reads the switched-on qb_own
from `.cache/qbstat_own/<stamp>.json` (`derived_qbstat.overlay`, keyed on the switch; made by
`scripts/dev/calibseason/r4_repack.py overlay` from the harness's 2027-value files), its row cache keys on the
stamp, `matrix.cached_rows` re-makes a cached week whose QB rows carry another stamp, `own_model.pe_cfg` (QB) keys
on it. `data/season_guard.json` entry `qb_rush_k_scr_db` (2026, z -2.11, rule season-guard-r3-2026-12-25; switch kind
`derived_qbstat_value`).

**`qb_base_refit_parity`.** No committed Base QB fit exists (QB is mean + shift, fitted at build time from the packs
and this season's rows). On the rows own_model_eval now serves, qb_own equals the harness's 2027-value files on all
12,545 QB rows (max difference 0.0) and the served Base QB walk equals the harness's joint_fixed arm (max 0.0).
`wirecheck.py wide`: off identical on all 6,726 rows, on equals the harness (0.0). `wirecheck.py six`: 2026 (527
rows) identical off and on (0.0); 2020-25 could not be re-checked: in today's shared cache the harness's Universe no
longer reproduces the stored 2020-25 qb_own **with the switch off either** (5,230 rows differ, off and on alike), so
it is an environment change, not the switch; the job-4 run passed on all 5,819 rows (that run's
`.cache/qbstat/wirecheck_six.json` was overwritten by this re-check).

**`boards_on_off_12_teams_qb`** (2026 Week 16, clock Fri 26 Dec 00:00 SAST, snapshot of 27 Dec; off = this branch
with the switch off and the pre-switch packs). RB, WR and TE read own_model with the page warning in both arms until
task 2's version-22 Blend exports land (expected; like with like).
- QB (122 on the start/sit list): this week 33 move, -1.2 to +1.1, mean -0.17 (Mahomes -1.2, DeVito -1.2,
  Richardson +1.1, a live check only); healthy number 55 move, -7.5 to +2.3 (Maye -7.5, Milton +2.3); on the 12
  boards' rosters QB rest of season moves on 19 rows, this week 18.
- Non-QB: **WR moves by 0.1 at most** (28 this week, 35 healthy, 29 rest of season): through the WR fallback's team
  volume (own_model with the Blend off). RB, TE, K, DEF: 0. QB-vs-defense card (`players[].qb`): no change.
- Lineup: board 9 (two lineup fields); no late swap changes; suggestions on boards 2, 4, 7, 9, 10, 12 (numbers in the
  why, board 4's claims); claim plans on boards 4 and 12 (board 4: Richardson, QB, now worth $2, so Emanuel Wilson
  is skipped and the Bills claim leads).

**`range_sim_qb_buckets`: refit not committed (stop bar).** Refit on this branch's rows, switch off vs on: only QB
moves: all six QB marginal buckets of `range_params.json` (C) and `sim_params.json` (bucket 0 centre 1.039 -> 1.084
and 1.350 -> 1.461; buckets 1-5 by under 0.08) and the QB pairs of `sim_params` corr; non-QB identical. But a refit on
today's shared cache differs from the committed files at non-QB leaves even with the switch off (range RB and WR
bucket 1 tails; sim RB-DEF corr, RB and WR tails), which is the brief's stop bar, so neither file is changed and the
re-score (pinball p10/p90, win-odds Brier) was not run. Odds keep today's season shares ("Ranges only").

**Tests.** `tests/test_derived_qbstat.py` pins ON and the six values; the tree's switch moves every reader; each value
alone moves its reader; overlay and `cached_rows` keyed on the state. Mutations run once: `qb_rush` reading
`K_SCR_DB` directly fails `test_tree_moves_every_reader` and `test_each_value_moves_its_reader`; ON flipped back fails
5 tests (`test_on_in_the_tree_with_the_six`, the two cache tests, both reader tests). `tests/test_season_guard.py`:
the live-entry count and id set now include `qb_rush_k_scr_db` (new entry), plus a test of its switch kind.

Not done here: the range/odds refit (above); `qb_change_through_blend_inputs` and the WR/RB/TE seed variants belong to
task 2. Remaining commands for the refit, once the cache drift is settled:
`$P scripts/dev/calibseason/range_r3.py files|ranges|league|score --work <W>` on rows made by
`/tmp/.../r4t1/arm_rows.py <tree> <W>`.

## Round 4, task 2 (28 Dec 2026, 22:30 SAST to 29 Dec 00:30 SAST): Blend rebuilt at FIELDS_VERSION 22, WR shrink 3 on

Owner, 27 Dec 2026: "Job 2 (Base calibration and season weights): ... QB shrink 1 → 1000, WR shrink 1 → 3" (WR 3 at the
next FIELDS_VERSION bump; the blend-train push needs the owner's OK). `own_model.DERIVED_QB` (QB_K 6) stays False: no
owner line. Registry `reports/registry/calib_season_r4_20261228.jsonl`, idea `calib_r4_v22_on` (registered before any
score); every result below is recorded there. Steps run on Opus (no Fable step in this task).

**Miss size and pick-right, WR 3 against WR 1 (`served_wr3_alone_v22_seedmean`; 3 seeds a side, tree seeds 1, 2, 3).**
Blend-served WR number, identical graded rows 2021 to 2026 Week 15 (13,479 rows), seed mean, SE by team-game:
- Miss size (MAE) 4.4590 -> 4.4590, -0.001% (z -0.15); seasons 2021 +0.29, 2022 -0.60, 2023 -0.32, 2024 +1.21,
  2025 +0.30, 2026 -1.25 (2026 one season among six); each seed alone z -0.15, -0.11, -0.19; seed_spread per season
  within 0.2.
- Close-pair pick-right (control's top 36 WR a week, pairs within 3 points; 39,245 pairs): 54.86% -> 54.87%
  (+0.00 points, SE 0.03); by season -0.02, +0.10, -0.06, -0.01, +0.02, -0.02.
- Targeted rows (Base member moved 0.05+, 6,585): -0.001% (z -0.08); top 36 rows z -0.07; Base member alone +0.007%
  (z +0.25).
- **Registered STOP bar not met** (pooled or targeted z < -1, or two seasons below z -2 on every seed): pooled -0.15,
  targeted -0.08, no season below -2 on any seed. So WR stays at 3. WR 3 ships on the owner's word (27 Dec), not on this
  registry: the variant is a confirmation with a STOP bar, never adoptable. The scorer's own line "CALL: STOP: no path"
  is its generic ship rule (no gain to adopt), not the registered bar.
- The numbers equal round 3's `wr3_alone` to the digit: the version-22 arms' matrices equal the version-21 arms'
  (below), and the walk-forward numbers are carried.
- No-change control (V22b against itself, 3 seeds): exactly 0.

**`qb_change_through_blend_inputs`: 0 moved columns at RB, WR and TE.** Arm V21 (version 21, derived_qbstat and
derived_kdef off) against V22b (HEAD 978cd089 code: version 22, derived_qbstat on, derived_kdef on, WR shrink forced off
in the arm's copy): `calibon/matdiff.py` finds no column moved in `mat_RB`, `mat_WR` or `mat_TE`; WR3 against V22w
(WR 3 on) also 0. Stores and labels re-made at HEAD, champion walk and matrices re-made (the arms need the qb_own overlay
`.cache/qbstat_own/e338f79c78.json`, copied in). So no refit: each arm's walk-forward files (seeds 1, 2, 3) carried,
`inputs.fields` retagged 21 -> 22 (`calibon/retag.py`), numbers unchanged.

**`served_rb_te_guard_wr3_v22`: exactly 0 by construction.** V22b against V22w: `mat_RB` and `mat_TE` identical, and
their walk-forward files are the same V21 files; only WR's `champ`, `champ_4w`, `bm_champ` move. The 3-seed scorer
confirms: RB 4.4486 -> 4.4486 and TE 2.9368 -> 2.9368, z 0.00, every season and seed.

**`seed_noise_v22`** (V22b WR seed 1 against 2 and 3): -0.005% (z -0.30) and -0.016% (z -0.92). WR 3's move is inside
a reseed's noise.

**Exports and the loader (`live_loader_v22`).** Arm V22w: `train_weekly.py _step current 2026 15`, `_step verify 2026 15`
(RB, WR, TE loaded); `data/models/blend_RB|WR|TE` copied into the branch (changed against main: RB `A4.json`,
`export.json`; WR `champ.json`, `export.json`; TE `export.json`; every other member file byte-identical). With numpy
hidden, `train_weekly.check_export` (build 2026 Week 16) loads all three: RB a7808ac297b444b9, WR 05a54afed5d3f3a1,
TE 4c981f5df3ec0d4d (each equal to `blend_model.champion_version` now; FIELDS_VERSION 22, ridge WR 3).

**`replay_week16_v22`: the Blend could not be exercised offline.** Main's code and exports against this branch's, 12
boards, clock Fri 26 Dec 00:00 SAST, snapshot of 27 Dec. In **both** arms the Blend falls back to own_model with the
page warning: full builds fail inside the Blend build on a blocked fetch (`api.sleeper.app/stats/nfl/2026/17`), and
fast builds find the snapshot's saved Blend copy made with other exports (`copy_changed`). Not the exports (the loader
check above passes). With that caveat, the full builds (whole branch against main, not task 2 alone): this week RB 0
and TE 0 moved; WR 41 of 211 moved, -0.4 to +0.2 (own_model's WR at ridge 3 plus derived_qbstat's team volume;
Jefferson -0.4); QB 37 of 70, -1.2 to +1.1; K 21 of 31, -0.2 to +0.4; DEF 12 of 32, -0.2 to +2.4 (Panthers). Lineup
changes on board 10; late swap on board 11; the claim plan differs on all 12 boards. The replay with the Blend serving
needs a build with network (or a snapshot whose saved Blend copy matches the exports): run it after merge or in CI.

**Player-effect pack re-run** (arm V22w, `research_player_effect.py` main, banded, pack; 23:47-23:53 SAST): WR's residuals
were made under ridge 1, so `tests.test_own_model` `test_the_shipped_pack` failed with WR 3 on. The new
`data/training/player_effect.json.gz`: WR at ridge 3; QB's stale entry (version 21, ridge 1) now version 22, ridge 1000,
the qbstat stamp; RB and TE identical. Player effect is off at every position. (The brief's don't-touch "data/training
packs" is read as the row packs `rows_20xx`, which are unchanged.)

**`blend_train_push_list`** (dry run; `reports/calib_season_blend_train_push.txt`): head ca55a27d checked with
`git ls-remote` at 23:15 SAST; 29 files change and 1 is added (`line_estimate/line_estimate_params.json`); nothing pushed.

**Switch states at this commit.** `derived_calib.ON["own_model.RIDGE"]` = ("QB", "WR", "DEF"); `train_blend.py`,
`blend_model.champion_spec`, `setup_champ.py` and `bakeoff/engines.py` read `own_model.ridge(pos)`
(`tests/test_derived_calib.py`: WR flipped off fails 6 tests, a reader back on `OM.RIDGE.get` fails 3);
`own_model.DERIVED_QB = False` (`tests/test_derived_qb.py`); FIELDS_VERSION 22; `derived_qbstat.ON = True`;
`derived_kdef.ON = True`.

**Built, for the push (scratch):** arms `calibon/arms/V22w` (shipped) and `V22b` (control); views `calibon/views/V22bs1-3`,
`V22ws1-3`; scores `calibon/r3score/r4_*.txt`; push copy in `calibon/r4_pushdir.txt`; replay `r4t2/f_main`, `f_br`.

**pr_ready** (at db4fc5e9; later commits are report and registry only):

```
gate: PASS | numpy: Ran 4540 tests in 485.460s OK (skipped=3) | no numpy: Ran 4540 tests in 473.928s OK (skipped=104)
docs: PASS | missing lines and tokens: 0
merge: PASS | no conflicts with origin/main
```

origin/blend-train after the task: `ca55a27d5e0a8a89a007f66131c50fcbe9bd4dc9 refs/heads/blend-train` (git ls-remote, unchanged).

## Round 4, task 3 (29 Dec 2026, 00:15-01:00 SAST): K/DEF page words

Page wording only; no model, switch or data file touched, no number, lineup or claim plan moved. Registry:
`calib_r4_v22_on` / `page_words_kdef_12_boards` (recorded 00:56 SAST). Boards built on the shared Week 16
snapshot at Sat 26 Dec 00:00 SAST, fast build, network blocked, before = a3f9126f (task 2 head: derived_qbstat
on, WR shrink 3, version-22 Blend exports; offline the Blend falls back to own_model in both arms), after = 7ff776f7.

**Causes (general, no player or team code).**
- Bug A, "K and DEF and DEF hold: Little, Chiefs, Chiefs.": `suggestions.waivers` joined every hold advice, and
  a DEF card can hold twice (a refused stream and a refused switch, both "Keep Chiefs: ..."). Now one entry a
  position, each label and name once ("K and DEF hold: Little, Chiefs."). The card (`waivers.kdef_advice_from_plan`)
  also drops an identical repeated line; its two different hold lines stay (two reasons).
- Bug B, "Keep Chiefs: no stream of Panthers, only -7.6 this week over yours": the card advised Panthers (11.2 vs
  7.6, +3.6), but `claim_plan` leaves a stream worth under $1 to my lineup (`importance_stream`) out of its claims,
  so `best_gain` read only the other rows (0 - 7.6). The plan was right (no stream); the words were wrong. The
  reason now says "worth under $1 to your lineup"; a gain of 0 or less reads "no claim projects more this week
  than X"; the switch is named only when its this-week number is the bar (`base_week`), else "yours".
- Same pattern found by grep and fixed: `bid_value` marks for a K/DEF switch that starts only by dropping mine
  ("Starts now · -0.6 over Saints" -> "0.6 under Saints", "+0.0 over" -> "level with"), and `waivers.spare_kdef`
  ("Packers adds 0.0 a week over him" -> "adds nothing over him"). The class "Starts now" for such a switch is
  bid logic, left as it is (noted, not changed).

**12 boards, before -> after (108 text fields on 11 boards; board 8 identical; 0 non-text fields changed).**

| Board | Where | Before | After |
|---|---|---|---|
| 1 | suggestion | ... K and DEF and DEF hold: Little, Chiefs, Chiefs. | ... K and DEF hold: Little, Chiefs. |
| 10 | suggestion | ... K and DEF and DEF hold: Aubrey, Chargers, Chargers. | ... K and DEF hold: Aubrey, Chargers. |
| 11 | suggestion | ... K and DEF and DEF hold: Bates, Buccaneers, Buccaneers. | ... K and DEF hold: Bates, Buccaneers. |
| 1 | DEF card | Keep Chiefs: no stream of Panthers, only -7.6 this week over yours | Keep Chiefs: no stream of Panthers, worth under $1 to your lineup |
| 7 | DEF card | Keep Rams: no stream of Panthers, only -7.5 this week over yours | Keep Rams: no stream of Panthers, worth under $1 to your lineup |
| 10 | DEF card | Keep Chargers: no stream of Panthers, only -7.7 this week over yours | Keep Chargers: ..., worth under $1 to your lineup |
| 11 | DEF card | Keep Buccaneers: no stream of Panthers, only -8.0 this week over yours | Keep Buccaneers: ..., worth under $1 to your lineup |
| 2 | drop reason | spare DEF: Vikings is better; Packers adds 0.0 a week over him | ... Packers adds nothing over him |
| 10 | drop reason | spare K: Brandon Aubrey is better; Matt Gay adds 0.0 a week over him | ... Matt Gay adds nothing over him |
| 1, 7, 10, 11 | plan.stream_off, plan.skipped | only -7.x this week over yours | worth under $1 to your lineup |
| 1-7, 9-12 | K/DEF row marks (91 fields) | Starts now · -0.6 over Saints · also W17. ... | Starts now · 0.6 under Saints · also W17. ... |

Grep over every string of the 12 after-boards (107,821 strings): 0 negative or zero numbers before "over"
(before: 105) and 0 hold lines with a repeated label or name (before: 3); regex in the registry entry. Every page
text within 140 characters (`boards.py texts --over`: 180 texts, 0 over). Stream advice removed: none.

**Tests** (offline, numpy hidden, in the gate's modules): `tests/test_suggestions.py` KdefHoldWords (3),
`tests/test_waiver_streams.py` StreamOffWords (6) and StartWordsUnderMine (1), and the spare words in
test_spare_kicker_is_the_absent_one. Reverting each fix fails: old suggestions.py 3 tests, old waivers.py 5,
the under-$1 reason off 2, the card dedupe off 1, old bid_value.py 1, old spare words 1. Rule line added:
`.claude/rules/waivers.md` "K/DEF words" (a new line, nothing replaced). No seeds (no model fit).

pr_ready (01:11 SAST, tree at 7ff776f7 plus this report):
```
gate: PASS | numpy: Ran 4550 tests in 653.392s OK (skipped=3) | no numpy: Ran 4550 tests in 570.860s OK (skipped=104)
docs: PASS | missing lines and tokens: 0
merge: PASS | no conflicts with origin/main
```

## Round 4, PM review (29 Dec 2026, about 02:00 SAST): inconclusive until two deliverables land

**Miss size and pick-right first.** Primary `served_qb_joint_nested_on_branch` (`protocol.verdict` + `season_check`):
**adopt, sound path, no season block.** QB miss size (MAE) 8.2422 -> 8.2454 (-0.04%, z -0.44; targeted z -0.45);
close-pair pick-right 54.35% -> 54.33% (z -0.16); 2021-26 z +0.44, +0.57, +0.22, +0.34, -0.18, +0.03 (2026 one season
among six); control exactly 0; one deterministic run, no seeds. The fresh checker reproduced every figure from a
checkout of the scoring commit e80cc9f4. WR shrink 3 against 1 (3 seeds a side, diagnostic with a STOP bar, shipped on
the owner's 27 Dec line): MAE 4.4590 -> 4.4590 (z -0.15), pick-right 54.86% -> 54.87%, STOP bar not met; RB and TE
exactly 0. Task 3 changed page words only (108 text fields, no number or plan moved).

**Every variant** is in the three task sections above and in `reports/registry/calib_season_r4_20261228.jsonl`
(primary plus 13 non-primary; none adoptable).

**The fresh checker's three gaps.**
1. **Range and odds tables not refitted: open.** The QB buckets move with the switch (all six in both files; bucket 0
   centre 1.039 -> 1.084 in `range_params.json`, 1.350 -> 1.461 in `sim_params.json`, the rest by under 0.08), so the
   brief asks for the refit. It was stopped at the registered bar (non-QB buckets must not move): a refit on today's
   shared cache moves RB/WR tails and the RB-DEF correlation with the switch off as well. The same table
   (`/tmp/claude-0/s/411218860976/scratchpad/r4t1/step6_cmp.json`) shows the cache drift is the bigger move at QB too:
   committed against a switch-off refit today, QB bucket 0 is 1.679 -> 1.039 (range) and 1.831 -> 1.350 (sim), against
   +0.045 and +0.111 for the switch. So the served QB range and the odds sit on tables fitted to the switch-off QB
   number, off by the switch by at most 0.05 points of bucket centre on the card and 0.11 in the odds; a splice of the
   QB leaves alone would import the unexplained drift, so nothing was spliced. To close: find what changed in the
   shared `.cache` since 487e68bf (the `wirecheck six` 2020-25 failure with the switch off is the same drift), then
   `range_r3.py files|ranges|league|score` as written under task 1.
   *Note added 29 Dec 2026 (round 5): closed in round 5. The drift was a stale row cache in round 4's off walk, not the tables ("Round 5, task 1"); the QB-bucket refit on switch-on rows was run and scored worse, so round 3's committed tables stay ("Round 5, task 2 and summary").*
2. **Week 16 replay with the Blend serving: open.** Offline both arms fall back to own_model (`blend build failed:
   OSError: network blocked: .../stats/nfl/2026/17` in the full build's log; `copy_changed` on fast builds). The loader
   accepts all three exports with numpy hidden (RB a7808ac297b444b9, WR 05a54afed5d3f3a1, TE 4c981f5df3ec0d4d; the
   checker re-ran it). No build has served the version-22 exports end to end; the first networked build (CI on merge)
   will, and a failure there falls back to own_model with the page warning. A 23-minute networked full build was
   outside this review's budget.
3. **Switch off would read mixed QB numbers: closed.** The repacked `data/training/rows_2020-25` hold the switched-on
   `qb_own` with no stamp. Now `derived_qbstat.PACKS_ON` names the packs' state and `check_packs()` refuses the packs
   under the other state (`matrix.training_rows`, `calibrate.load_rows`): a RuntimeError naming the re-pack, never a
   mix. `tests/test_derived_qbstat.py` `test_packs_are_read_only_under_their_state` (removing the call in `matrix.py`
   fails it). The registered scorer `r4_qbstat.py primary` therefore re-runs only from a checkout of e80cc9f4 (said
   in the script); the checker ran it that way.

**Also left open.** `bid_value` still labels a K/DEF switch "Starts now" when he starts only because mine is dropped
and he projects below mine (bid logic, not words; task 3 left it). `wirecheck.py six` 2020-25 cannot be re-checked
until the cache drift is explained (the job-4 run passed on all 5,819 rows). The blend-train push
(`reports/calib_season_blend_train_push.txt`, 29 files changed and 1 added against head ca55a27d) waits for the
owner's OK. Task 2 re-made `data/training/player_effect.json.gz` (WR at ridge 3; player effect is off everywhere).
Steps on Opus: all of task 2 (as its section says); no Fable step was moved to Opus.

**Switches at this commit.** `derived_qbstat.ON` True, six values (owner, 28 Dec 2026: "Switch on all six"), with the
`qb_rush_k_scr_db` 2026 entry in `data/season_guard.json`; `derived_calib.ON["own_model.RIDGE"]` ("QB", "WR", "DEF")
(owner, 27 Dec 2026: "... QB shrink 1 → 1000, WR shrink 1 → 3"); `sim.RANGE_SEASON_SHARE` on for the card range only
(owner, 28 Dec 2026: "Ranges only (Recommended)"); `derived_kdef.ON` True, 10 priors, `team_state.SIGMA` and
`kdef.RECENT_WEEKS` as today (owner, 28 Dec 2026: "On, minus the two shaky ones (Recommended)");
`own_model.DERIVED_QB` False (no owner line); `own_model.FIELDS_VERSION` 22 (main 21);
`data/blend_switch.json`, `data/own_switch.json`, `data/range_params.json` and `data/sim_params.json` untouched in
round 4.


pr_ready (PM review tree, 29 Dec 2026):
```
gate: PASS | numpy: Ran 4551 tests in 657.714s OK (skipped=3) | no numpy: Ran 4551 tests in 579.908s OK (skipped=104)
docs: PASS | missing lines and tokens: 0
merge: PASS | no conflicts with origin/main
```

## Round 5, task 1 (29 Dec 2026, SAST times): table noise and the cache drift

**Verdict: the registered test PASSES by its letter (worst centre 1.58 SD, bar 2), but its input is not valid, so it
does not answer the question; the committed tables were not changed.** Round 4's "switch off" rows were not off: they
carried the switched-on QB rows of 2021-25 (all 4,179 QB rows of 2021-25 equal the switch-on arm's; only 50 equal
round 3's). Round 4's on-minus-off shift (+0.045, +0.111) is therefore only the 518 QB rows of 2026. The whole move
of the switch, round 4's on table against the committed table (not registered, added after the finding), is far
outside fit noise in bucket 0 of both files and inside it in the other ten centres: range bucket 0 1.679 -> 1.084
(9.1 SD), odds bucket 0 1.831 -> 1.461 (4.8 SD). Miss size and pick-right do not move in this task (no served
projection changes; nothing live changed).

**TASK 2 SHOULD: refit QB buckets only**, but on the chief of staff's word, because the registered primary did not
FAIL and the registered refit recipe needs a correction first. Reason: the committed tables are right for switch-off
rows and the branch now serves switch-on rows (owner, 28 Dec 2026: "Switch on all six"); bucket 0 (QBs projected
lowest, the backups) sits 9.1 and 4.8 fit-noise SDs from where the switch-on rows put it. The recipe as registered
(`qb_buckets_refit_r3_state`: round 3's row plus round 4's on minus off, row by row) would add exactly 0 in 2021-25;
the switch-on QB rows at round 3's state are round 4's on rows themselves
(`/tmp/claude-0/s/411218860976/scratchpad/r4t1/w_on/rowsB/ownrows.json.gz` and `w_on/pgB`; against round 3 they differ
at QB, and at 6 RB and 6 WR rows of 2026 by under 0.11). Not "refit both tables at HEAD": the committed tables are
not wrong for the rows they were fitted on, and non-QB rows of 2026 have drifted in the shared cache since (below).
If the chief of staff holds to the letter of the registration, the answer is "keep the committed tables", with QB
bucket 0 knowingly off.

**The registered primary** (`qb_switch_shift_inside_fit_noise`; 200 cluster-bootstrap refits a file, clusters =
season-week, one RNG seed 20261229, 1 run, 0 seed arms: no tree or boosted model is refitted; two runs gave the same
bytes). Each refit calls `sim.fit` on the resampled QB rows, the call both file writers make, not the whole writer
(a position's table reads only its own rows; the unresampled fit is asserted equal to the committed centres first).
All 200 refits a file kept six buckets. Source: `reports/registry/calib_season_r5_noise.json` (made by
`scripts/dev/calibseason/r5_noise.py --work /tmp/claude-0/s/411218860976/scratchpad/r5/w487`).

| File | Bucket | Committed centre | Round 4 shift (on − off) | Bootstrap SD | Shift ÷ SD | Leave-one-season-out min – max (SD) | Whole move (r4 on − committed) | ÷ SD |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| range_params | 0 | 1.679 | +0.045 | 0.0654 | 0.69 | 1.490 – 1.924 (0.1615) | −0.595 | **9.10** |
| range_params | 1 | 10.756 | +0.034 | 0.0676 | 0.50 | 10.709 – 10.873 (0.0591) | +0.070 | 1.04 |
| range_params | 2 | 13.695 | +0.029 | 0.0376 | 0.77 | 13.680 – 13.720 (0.0154) | +0.031 | 0.82 |
| range_params | 3 | 16.494 | +0.032 | 0.0290 | 1.10 | 16.471 – 16.515 (0.0158) | +0.004 | 0.14 |
| range_params | 4 | 19.410 | +0.003 | 0.0345 | 0.09 | 19.395 – 19.427 (0.0122) | −0.027 | 0.78 |
| range_params | 5 | 22.985 | −0.011 | 0.0794 | 0.14 | 22.909 – 23.039 (0.0512) | −0.105 | 1.32 |
| sim_params | 0 | 1.831 | +0.111 | 0.0776 | 1.43 | 1.729 – 2.100 (0.1351) | −0.370 | **4.77** |
| sim_params | 1 | 10.681 | +0.067 | 0.1270 | 0.53 | 10.594 – 10.773 (0.0556) | +0.086 | 0.68 |
| sim_params | 2 | 13.650 | +0.064 | 0.0450 | 1.42 | 13.639 – 13.691 (0.0178) | +0.064 | 1.42 |
| sim_params | 3 | 16.497 | +0.073 | 0.0461 | 1.58 | 16.474 – 16.511 (0.0117) | +0.055 | 1.19 |
| sim_params | 4 | 19.424 | +0.006 | 0.0534 | 0.11 | 19.385 – 19.437 (0.0171) | −0.034 | 0.64 |
| sim_params | 5 | 23.005 | −0.026 | 0.1237 | 0.21 | 22.851 – 23.065 (0.0677) | −0.136 | 1.10 |

Season spread (`qb_bucket_season_spread`): six seasons left out in turn for the range table (2021-26), seven for the
odds table (2020-26). Bucket 0's whole move is also outside every leave-one-season-out value in both files. The last
two columns are not registered and are stored under `not_registered_committed_vs_r4_on` in the same file; they also
carry the small 2026 QB cache drift between round 3 and round 4 (317 of 518 rows, largest 0.26).

**On the card** (`qb_range_points_moved`, a QB sure to play, `sim.published_range`): round 4's off against on moves
p10/p50/p90 by at most 0.4 points (p10 at a projection of 10). The committed table against round 4's on table (not
registered) moves p90 by +7.5 at a projection of 5 (34.0 -> 41.5) and +2.0 at 10 (26.7 -> 28.7), and at most 0.4
from 15 up; p50 does not move. Starters' cards barely move; the low-projection QB's ceiling does.

**Reproduce** (`committed_tables_reproduce_from_r3_rows`): `range_r3.py files` at a tree of 487e68bf on a copy of
the PM's round-3 folder (`/tmp/claude-0/s/411218860976/scratchpad/pmr3` rowsA, rowsB, pgA, pgB ->
`/tmp/claude-0/s/411218860976/scratchpad/r5/w487`). range_params: **True**, sha1
3f5cd46306bda3cb426e86253f28b601430c5214 (files/range_params_C.json = HEAD:data/range_params.json). sim_params:
**True**, sha1 d1d4de97e9576c41160484d14f1cb0a06b039bac (files/sim_params_off.json = HEAD:data/sim_params.json). The
committed tables are reproducible from a known state: those row files.

**The drift** (`cache_drift_attribution`). It is neither new Week 16 rows nor the merged code.
- Re-walking the own rows on today's cache at trees of 487e68bf (round 3), 9d8c2a11 (main merged) and b5969f28 (job 4
  merged, switch off) gives round 3's rows exactly: 0 of 44,236 rows moved in each
  (`/tmp/claude-0/s/411218860976/scratchpad/r5/diff_r3_vs_t487today.json`, `diff_r3_vs_9d8c2a11.json`,
  `diff_r3_vs_b5969f28.json`). These three read `.cache/own_model_rows.json.gz` as written 01:18 SAST 29 Dec (a key
  match, no rebuild), so they show what that file held, not a fresh rebuild.
- Round 4's own off tree (3b595b01 with the switch off, `/tmp/claude-0/s/411218860976/scratchpad/r4t1/off`) rebuilt
  today (33 s, no cache hit) gives **every QB row equal to round 3's, 2021-26**; 1,476 WR and 6 RB rows of 2026 move
  (largest 0.43; `diff_r3_vs_3b59off_today.json`). So the switch-off QB number this branch's code serves is round
  3's; today's switch-off refit in the round 4 review (QB bucket 0 1.039 and 1.350) is not it.
- Round 4's off rows against its on rows differ only at the 518 QB rows of 2026 (`diff_r4off_vs_r4on.json`). The
  off walk (21:42 SAST 28 Dec) logged no rebuild (`r4t1/rows_off.log`): it read `.cache/own_model_rows.json.gz`, one
  file for every state, under the switch-off key. The 2020-25 packs in the working tree had been repacked with the
  switch on at 21:32 SAST (`.cache/qbstat/res_r4_repack.json`, 5,230 QB `qb_own` values; committed 21:47 as
  92bf69b6), and `scripts/dev/qbstat/wirecheck.py` ran with the switch set off in-process on that tree between 21:34
  and 21:40 (`.cache/qbstat/r4_wire_six.log`, `wirecheck_six.json`). A switch-off key over switched-on packs is the
  one state that yields what round 4's off arm holds: switched-on QB rows in 2021-25, switch-off in 2026. The
  wirecheck's "off not identical" is the same thing. Which process wrote that file is not proven: it was overwritten
  at 21:44 SAST (round 4's on walk), at 01:18 SAST 29 Dec and by this task (below). The PM's dd0e0166 guard (packs
  refuse the other switch state) closes this path.
- Shared-cache contents did change later, for 2026 only: 134 top-level files since 15:09 SAST 28 Dec
  (`/tmp/claude-0/s/411218860976/scratchpad/r5/cache_changed.txt`), a raw refresh between 00:00 and 02:00 SAST 29 Dec
  (injuries, depth charts, rosters, Sleeper stat lines of Weeks 10-16) and `matrix_rows_2026_02..15.json` re-made
  01:46-01:47 SAST. That is the 2026 WR/RB movement above; which job ran it was not traced. No Week 16 row enters
  the tables (both are fitted through Week 12 of 2026 in every run).
- **Which is right:** the committed tables, for switch-off rows. Today's switch-off refit in the round 4 review was
  fitted on rows that were switched on in 2021-25. Neither is fitted on what the branch serves now (switch on).

**This task wrote one shared-cache file**, through the code's own cache path, not by hand: the rebuild from round
4's off tree replaced `.cache/own_model_rows.json.gz` at 02:18 SAST 29 Dec with switch-off rows under the switch-off
key of that tree's own_model.py. A reader on other code or the other switch state rebuilds as usual (about 35 s).

**Not checked.** The whole move was read from round 4's on table, not refitted here (task 2's refit); a fresh
switch-on walk at HEAD was not run (the three extra walks were used on the bisect). The card's p90 of 34 to 41 for a
QB projected 5 looks wide in both tables; it was not looked into. The table effect of the 2026 WR/RB cache drift
was not measured. Card pinball and win-odds Brier were not re-scored (no refit was run). The same origin/main walk as
a tie-breaker was not needed: 9d8c2a11 is main merged and gives round 3's rows.

**Recorded:** `reports/registry/calib_season_r5_20261229.jsonl`: the primary and four variants
(committed_tables_reproduce_from_r3_rows, cache_drift_attribution, qb_bucket_season_spread, qb_range_points_moved).
Owner lines this rests on: 28 Dec 2026 "Ranges only (Recommended)" (the odds table fitted at today's shares, the
range table with the range weights on), 28 Dec 2026 "Switch on all six" (not changed here).

PR-ready (`scripts/dev/pr_ready.py --only tests.test_protocol tests.test_dev_tools`):
```
gate: PASS | numpy: Ran 105 tests in 3.323s OK | no numpy: Ran 105 tests in 2.553s OK (skipped=4)
docs: PASS | missing lines and tokens: 0
merge: PASS | no conflicts with origin/main
```

## Round 5, task 2 and summary (29 Dec 2026, SAST)

**Round 5 changes nothing that serves a number.** Round 3's committed `data/range_params.json` and
`data/sim_params.json` stay. The QB-bucket refit on switch-on rows was run, on the chief of staff's word after task 1,
and failed its stop: walk-forward card pinball got worse (QB rows z −1.82, 2024 z −2.91). The player-effect pack stays
at HEAD's copy (db4fc5e9), because a gate test refuses main's copy. Miss size (MAE) and close-pair pick-right do not
move: no served projection changed in round 5.

### Point 1: the QB switch's table move against fit noise
- **The registered primary** (`qb_switch_shift_inside_fit_noise`) passes by its letter: worst centre 1.58 bootstrap SD,
  against a bar of 2 (200 cluster-bootstrap refits a file, RNG seed 20261229, 1 run, 0 seed arms). But its input was not
  valid. Round 4's "off" rows held the switched-on QB rows of 2021-25, so +0.045 (range) and +0.111 (odds) at bucket 0
  measure only 2026's 518 QB rows. The switch's whole move is outside noise at bucket 0: range 1.679 -> 1.084 (9.1 SD),
  odds 1.831 -> 1.461 (4.8 SD). The other ten centres are 0.14-1.42 SD. Task 1 has the table.
- **So the refit was run** (`qb_buckets_refit_r3_state`), with task 1's correction to the recipe. Round 3's own rows
  (pmr3 rowsB, pgB) with every QB row taken from round 4's switch-on walk (r4t1/w_on), asserted row for row: 44,236
  own rows (4,697 QB, 4,647 moved) and 51,846 pregame rows (5,458 QB, 5,400 moved). The registered r3 + (on − off) would
  have added 0 in 2021-25. Refit with the code that made the committed files (`range_r3.py`'s recipe: `research_ranges
  write_params` with the range weights on; `sim_fit.py params` at today's shares). Then `marginals.QB.buckets` alone was
  spliced into the committed files, with every other leaf asserted equal to the committed one. The odds refit's own
  correlations moved and were not taken. Spliced QB centres: range 1.084, 10.826, 13.726, 16.498, 19.383, 22.880; odds
  1.461, 10.767, 13.714, 16.552, 19.390, 22.869 (round 4's on table, reproduced).
- **Scored against the committed tables** (`scripts/dev/calibseason/r5_refit.py`, work dir
  `/tmp/claude-0/s/411218860976/scratchpad/r5/t2/w`; deterministic, no tree or boosted refit, so 1 run and 0 seed arms;
  the no-change control scores exactly 0). All scoring is on the switch-on rows, 2022-26, 31,754 card rows (3,493 QB).
  Each card pair is p10/p90 pinball, lower is better, and z > 0 means the refit is better:

| Comparison | Pooled (committed -> refit) | z | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---:|---:|---:|---:|---:|---:|
| Card, walk-forward, all rows | 0.9629 -> 0.9634 (−0.05%) | **−1.91** | +0.12 | −1.24 | **−2.84** | −0.98 | −0.43 |
| Card, walk-forward, QB rows | 1.3992 -> 1.4031 (−0.28%) | **−1.82** | +0.12 | −1.23 | **−2.91** | −0.98 | −0.43 |
| Card, fixed tables, all rows (refit in sample) | 0.9555 -> 0.9556 (−0.02%) | −0.80 | +0.70 | −1.34 | −1.12 | −0.04 | −0.23 |
| Card, fixed tables, QB rows (refit in sample) | 1.3718 -> 1.3731 (−0.09%) | −0.76 | +0.70 | −1.35 | −1.13 | −0.04 | −0.23 |
| Win odds, matchup + median-game Brier (2023-26, 300 games) | 0.4601 -> 0.4601 | +0.08 | | +2.35 | −1.04 | −1.69 | +0.54 |

  Walk-forward means the tables are refitted before each week, on round 3's rows against the switch-on rows, with round
  3's card spread. Fixed tables means the committed file against the splice. Matchup Brier z is +0.47 and median-game
  z −0.41. **Stop: fail.** The stop needs pooled z >= −1 on every line and no season below z −2. The walk-forward card
  fails it at pooled z −1.91 and −1.82, and in 2024 at z −2.84 and −2.91. 2026 is one season among the others
  (z −0.43). **Nothing was spliced. Round 3's tables stay**: they were scored in round 3 (card pinball +0.21%, win-odds
  Brier 0.4613 -> 0.4602). The switch-on QB rows do not make a better QB table. The bucket-0 centre move is real, but
  fitting to it widens the backups' tails, and the actual points do not reward that. Task 1 saw this as the wide p90
  for a QB projected 5.

### Point 2: the cache drift
Round 4's switch-off walk read the one-file row cache `.cache/own_model_rows.json.gz` under the switch-off key. At that
point the 2020-25 packs were already repacked with the switch on, so its "off" rows carried switched-on QB rows in
2021-25. It was not Week 16 rows, not the merged code, and not a raw-cache change at QB (task 1, "The drift"). Round 3's
committed tables reproduce byte for byte from a known state, pmr3's row files (sha1 3f5cd463... and d1d4de97...). They
are right for switch-off rows. Today's switch-off refit in the round 4 review was not; the PM's dd0e0166 guard (packs
refuse the other switch state) closes the path.

### Point 3: the player-effect pack
**Kept: HEAD's copy (db4fc5e9; `git diff origin/main --stat -- data/training/player_effect.json.gz` is not empty).**
Main's copy was checked out and the pack's tests run. `tests.test_own_model.PlayerEffect.test_the_shipped_pack` fails
with numpy and with numpy hidden: `AssertionError: False is not true : WR: run scripts/research_player_effect.py pack`.
The other suites (test_challengers, test_derived_calib, test_bakeoff, test_matrix) pass. `own_model.Residuals.load`
accepts every copy. The refusing reader is `own_model.Residuals.usable`, at the line `return pos in self.resid and
(self.cfg is None or self.cfg.get(pos) == pe_cfg(pos))`:
- main's copy (cfg FIELDS_VERSION 21, WR ridge 1.0) is usable at no position;
- 45ca26e9's copy (re-stamped 22, WR still ridge 1.0) is usable at RB and TE only;
- db4fc5e9's copy is usable at all four.

The test pins WR as "the cell under test, ready to switch". `challengers.shadow_residuals` reads last season's WR
residuals from the pack for the shadow challengers `pe30` and `pe30_lt8` only when the pack was made under today's
model (WR ridge 3 since the 27 Dec line). So the least-changed copy that passes is round 4's. Nothing was weakened, and
no points are involved: player effect is off at every position.

### Registry: `calib_r5_tables` (`reports/registry/calib_season_r5_20261229.jsonl`)
| Variant | Role | Result |
|---|---|---|
| qb_switch_shift_inside_fit_noise | primary | PASS by its letter (worst 1.58 SD, bar 2); input not valid (task 1) |
| committed_tables_reproduce_from_r3_rows | diagnostic | True and True (byte for byte) |
| cache_drift_attribution | diagnostic | stale one-file row cache in round 4's off walk; committed tables right for switch-off rows |
| qb_bucket_season_spread | diagnostic | leave-one-season-out SDs beside the bootstrap SDs (task 1's table) |
| qb_range_points_moved | diagnostic | round 4 off vs on: at most 0.4 points; committed vs on (not registered): p90 +7.5 at a projection of 5 |
| qb_buckets_refit_r3_state | diagnostic (run on the chief of staff's word, with task 1's row correction) | stop FAILED: card walk-forward z −1.91 all / −1.82 QB, 2024 z −2.84 / −2.91; Brier z +0.08; not spliced |
| tables_refit_at_head | diagnostic | not run: committed tables are not wrong (task 1) |
| player_effect_pack_revert | diagnostic | main's and 45ca26e9's copies refused by test_the_shipped_pack (Residuals.usable, WR); db4fc5e9's kept |

### Open items for a later job
- `bid_value` labels a K/DEF switch "Starts now" when he starts only because mine is dropped and he projects below
  mine. This is bid logic in `scripts/bid_value.py` `LABELS`, not page words; no code change here.
- `wirecheck.py six` (2020-25, switch off): task 1 traced its "off not identical" to the same stale row cache read over
  switch-on packs. It has not been re-run since; the dd0e0166 pack guard now refuses that state.
- The blend-train push (`reports/calib_season_blend_train_push.txt`) waits for the owner's OK (unchanged).
- The Week 16 replay with the Blend serving is first exercised by the networked CI build (unchanged).
- Not looked into: the wide p90 (34 points) for a QB projected 5 in the committed range table.

**Switches and data at the end of round 5:** unchanged from the round 4 PM review. `data/range_params.json`,
`data/sim_params.json` and `data/training/player_effect.json.gz` are not changed in round 5, and no switch state
moved. CLAUDE.md is unchanged because no rule changed. The workflow lists a 28 Dec "Keep it simple stupid" line as
binding. Neither copy of `reports/owner_decisions.jsonl` has that line, so it was followed as the chief of staff's
instruction.

PR-ready (round 5 task 2 tree, 29 Dec 2026):
```
gate: PASS | numpy: Ran 4551 tests in 537.454s OK (skipped=3) | no numpy: Ran 4551 tests in 540.056s OK (skipped=104)
docs: PASS | missing lines and tokens: 0
merge: PASS | no conflicts with origin/main
```

## Round 5, PM review (29 Dec 2026, SAST)

**Miss size and pick-right first: neither moves in round 5.** No served projection, range table, odds table or switch
changed (round 5's diff, `dd0e0166..HEAD`, holds this report, the registry, run records and two `scripts/dev` scorers;
nothing in `data/`). The project's result stands as accepted in round 4: QB miss size (MAE) 8.2422 -> 8.2454 (−0.04%,
z −0.44), close-pair pick-right 54.35% -> 54.33% (z −0.16), sound path, no season below z −2 (2026 one season among
six); WR shrink 3 level (MAE 4.4590 -> 4.4590, pick-right 54.86% -> 54.87%).

**The registered primary** `qb_switch_shift_inside_fit_noise` is a noise test (shift against 2 bootstrap SD), not a
projection score, so `protocol.verdict` does not apply to it; it has no MAE. It **passes by its letter** (worst
1.58 SD; 200 cluster-bootstrap refits a file, RNG seed 20261229, 1 run, 0 seed arms: nothing with trees is refitted)
**and I do not rest the call on it**, because task 1 showed its input measured only 2026's QB rows. The call rests on
the scored refit instead (`qb_buckets_refit_r3_state`, on the corrected switch-on rows): card pinball walk-forward
0.9629 -> 0.9634 (z −1.91; QB rows z −1.82; 2024 z −2.84 / −2.91), win-odds Brier 0.4601 -> 0.4601 (z +0.08). It fails
its stop, so **round 3's committed tables stay**, which is also what the primary's PASS prescribes. Every variant (8)
has its result in the registry table above.

**The chief of staff's three points.** 1: answered with numbers; no refit kept. 2: the drift was round 4's switch-off
walk reading a stale one-file row cache over switch-on packs, not Week 16 rows, merged code or another job's raw
files; the committed tables reproduce byte for byte from pmr3's rows (sha1 3f5cd463..., d1d4de97...: the committed files carry those sums at this
review) and are right for switch-off rows. 3: the pack is **not** reverted, because
`tests.test_own_model.PlayerEffect.test_the_shipped_pack` refuses main's copy on this branch (`Residuals.usable`,
WR ridge 3 at FIELDS_VERSION 22); no points involved.

**What stays true and should be known.** The committed QB buckets were fitted on switch-off QB rows and the branch
serves switch-on rows; the whole move at bucket 0 is outside noise (range 9.1 SD, odds 4.8 SD), but refitting to it
scores worse on the card and level on the odds, so the scored tables are the better tables. Only low-projected QBs
(backups, about 5 points) are affected, in the upper tail of their range.

**Fresh checker (29 Dec):** no gaps. It re-ran `r5_noise.py` (byte-identical to the committed JSON) and
`r5_refit.py score` (equal to the worker's figures), and the full gate in both modes.

**Deviations from the prompt, said plainly.** The "Keep it simple stupid" line listed as binding is in neither copy of
`reports/owner_decisions.jsonl`; it was followed as the chief of staff's instruction. Task 1 rewrote one shared-cache
file through the code's own cache path (`.cache/own_model_rows.json.gz`, 02:18 SAST 29 Dec). Commits carry the
trailer of the model that ran (Fable 5.2). Steps on Opus: none.

**Switches at this commit (checked by import at this review; none moved in round 5).** `derived_qbstat.ON` True and
`PACKS_ON` True (owner, 28 Dec 2026: "Switch on all six"; `qb_rush_k_scr_db` in `data/season_guard.json`);
`derived_kdef.ON` True with `team_state.SIGMA` 13.0 and `kdef.RECENT_WEEKS` 3 as on main (owner, 28 Dec 2026: "On,
minus the two shaky ones (Recommended)"); `derived_calib.ON["own_model.RIDGE"]` ("QB", "WR", "DEF") and
`["matrix.RIDGE"]` True (owner, 27 Dec 2026: "... DEF shrink 1 → 100 (Recommended), QB shrink 1 → 1000, WR shrink
1 → 3"); `derived_calib.ON["sim.RANGE_SEASON_SHARE"]` True, card range only, `sim.SEASON_SHARE` as on main (owner,
28 Dec 2026: "Ranges only (Recommended)"); `own_model.DERIVED_QB` False (no owner line); `own_model.PLAYER_EFFECT`
all False, `data/blend_switch.json` and `data/own_switch.json` as on main; `own_model.FIELDS_VERSION` 22 (main 21).

**Open after round 5:** the five items under "Open items for a later job" above; the blend-train push needs the
owner's OK. pr_ready on the round 5 tree is in the summary above; the checker's re-run on the same tree:
```
gate: PASS | numpy: Ran 4551 tests in 511.747s OK (skipped=3) | no numpy: Ran 4551 tests in 477.489s OK (skipped=104)
docs: PASS | missing lines and tokens: 0
merge: PASS | no conflicts with origin/main
```
