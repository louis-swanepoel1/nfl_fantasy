# Simulator settings re-derived on the clean pre-kickoff rows (23 Dec 2026)

Follow-up of `reports/sim_params_refit.md` (PR 127), under `reports/derivation_protocol.md`. Research only: nothing
live changes. Code: `scripts/sim_tune.py`, `scripts/sim_tune_analyse.py`; registry
`reports/registry/sim_tune_clean.jsonl` (registered before any score); switch `data/sim_tune_switch.json` (**off**),
candidate `data/sim_params_tuned.json`; test `tests/test_sim_tune_switch.py` (in `OFFLINE_TESTS`).

## Verdict (re-run on the recalibrated chance of playing, PR 128 on main)
| Setting | Today | Derived before the pair | **Derived on the pair** | Plateau (pair) | Sound path (pooled / 2026 / targeted z) |
|---|---|---|---|---|---|
| `spread` QB | 1.0 | 0.9 | **0.9** | 0.875-0.925 | +1.9 / +0.4 / +1.3: pass |
| `spread` RB | 1.0 | 0.95 | **0.975** | 0.95-0.975 | +0.3 / -0.6 / -0.5: pass |
| `spread` WR | 1.0 | 0.975 | **0.975** | 0.95-0.975 | +0.0 / -0.5 / +0.4: pass |
| `spread` TE | 0.9 | 0.975 | **1.0** | 0.975-1.0 | +2.3 / -0.3 / +1.8: pass |
| `spread` K | 1.0 | 0.95 | **0.95** | 0.925-0.975 | +0.1 / -0.1 / +1.3: pass |
| `spread` DEF | 1.1 | 0.975 | **0.975** | 0.95-1.0 | +3.6 / +2.8 / +2.4: pass |
| `lineup_dnp_factor` | 0.08 | 0.16 | **0.23** | 27 sat of 115.0 expected, 2023-25 (90% 0.11-0.35) | odds: -0.4 / -0.1 / -0.3: pass |
| `corr_scale` | 1.0 | 1.0 | **1.0** (no move) | 0-2.25, centre 1.125, nested pick 1.0 | the control |
| The set | | | | Brier + median Brier -0.0001 (SE 0.0007) | -0.1 / -0.2 / -0.5: pass |

- **The pair did what §8 expected.** With the chance recalibrated (in-scope rows read 87% on average, was 80%), the
  rows in doubt no longer ask for a narrow spread (RB best 0.9 → 1.025, WR 0.875 → 0.925, TE 0.85 → 0.975), so RB
  and TE move a half step toward 1.0. QB, WR, K and DEF are unchanged (QB, K and DEF rows are outside the layer).
- **The factor rises because the expected sitters fall.** The same 27 starters sat, against 115.0 expected (was
  172.1). Over the nested seasons 2024-26, 24 sat: 0.08 expects 8.3, the nested ratios expect 26.1.
- **Odds: no gain, no harm.** The set is level with today's on the 300 matchups (z -0.1; spread alone +0.4, factor
  alone -0.4). TE 0.9 and DEF 1.1 are still clearly mis-set on the player ranges (z +2.3 and +3.6).
- **The card range still does not read `spread`** (`range_params.json` carries none): no card changes.
- **Candidate behind the switch, off.** `data/sim_params_tuned.json` now holds the pair values. Part A below is the
  first run (before the pair), kept as the record; Part B is the re-run.

# Part A: first run, before the pair (report's chance of playing)

## 1. Rows
- **Player rows:** `sim_fit.attach` on `sim_fit.pregame_projections` (rebuilt for this job: 2020 `recent` 7,375 rows;
  2021-25 `own` 39,308; 2026 Weeks 2-12 `own` 5,163; reserve-list rows ruled out 5,261; `require_pregame` passes).
  Scored: 24,165 relevant rows with a chance to play, 2021-26 (2021-25: 21,218; 2026: 2,947). Each row's p10 and p90
  come from `sim.fit` on the weeks before his.
- **League rows:** this league's regular-season matchups, final lineups, 2023-26 (the league's first season is 2023,
  so there is no 2021-22): 78 a season in 2023-25 (Weeks 2-14), 66 in 2026 (Weeks 2-12, the weeks our own model has
  walked): **300 matchups, 600 median games** (the median game was on every season), 48 team-seasons.
  5,397 starters; 5,353 have a row. The other 44 (0.8%) take Sleeper's cached projection as `sim_fit.brier` always
  has; that number is stored after the game, a small leak left as it was (the same in every variant).
- One 4,000-draw simulation a league-week (`sim.simulate_matchup`, the live code, seed 7), the same draws for every
  variant; fits and correlations known before the week.

## 2. Method (pre-registered)
- **Grids:** spread 0.60-1.40 step 0.05, then half steps from 0.875 to 1.075 (registered amendment
  `half_step_refinement`, protocol §3; no optimum near an edge). corr_scale 0-2.5 step 0.25. Factor grid
  0, .02, .04, .06, .08, .10, .15, .25, .50, 1.0 (diagnostic).
- **Objectives:** spread: pinball loss of p10 and p90 (hit rates beside it). The old tune's objective, the gap of the
  two hit rates from 10%, is a diagnostic: a player over 10% to sit has p10 = 0 and can never fall below it, so the
  pooled "below p10" rate reads low by construction (1-2% on rows in doubt). corr_scale: Brier of the win chance +
  Brier of beating the median; log loss and team p10/p90 as diagnostics. Factor: the count it states (starters who
  sat / expected sitters), with the odds as its sound-path check.
- **Derived value:** the plateau centre (median of the grid values within 1 paired SE of the best) on the seasons
  before 2026; 2026 is the holdout. Nested picks, the pooled optimum with a cluster bootstrap and the cells are
  reported for each. Paired SEs: team-games (players), league-weeks (matchups), team-seasons (factor).
- **Stated limitation:** the corr_scale grid runs at the spread and factor derived on 2021-25 / 2023-25, so only
  2026 is fully out of sample for it.

## 3. Spread: player p10/p90 (pinball loss; hit rates beside it)

| Pos | Rows 2021-26 | Today | Best 2021-25 | Plateau 2021-25 | Centre (derived) | Pooled best 2021-26 (90% boot) | Nested picks 22/23/24/25/26 | Nested gain vs today, z | 2026 z | League starters z |
|---|---|---|---|---|---|---|---|---|---|---|
| QB | 2,596 | 1.0 | 0.925 | 0.875-0.925 | **0.9** | 0.925 (0.875-0.95) | 0.925 / 0.9 / 0.9 / 0.925 / 0.9 | +0.0193, z +1.9 | +0.4 | +1.3 (n 591) |
| RB | 5,132 | 1.0 | 0.95 | 0.925-0.975 | **0.95** | 0.95 (0.925-0.975) | 0.95 / 0.975 / 0.95 / 0.95 / 0.95 | +0.0021, z +0.8 | -0.7 | +0.4 (n 1,154) |
| WR | 8,322 | 1.0 | 0.95 | 0.95-0.975 | **0.975** | 0.95 (0.95-0.975) | 0.925 / 0.95 / 0.95 / 0.975 / 0.975 | +0.0012, z +0.6 | -0.4 | +1.6 (n 1,790) |
| TE | 2,740 | 0.9 | 1.0 | 0.95-1.0 | **0.975** | 0.975 (0.95-1.0) | 0.975 / 0.95 / 0.975 / 1.0 / 0.975 | +0.0099, z +1.8 | -0.2 | +1.6 (n 614) |
| K | 2,651 | 1.0 | 0.95 | 0.925-0.975 | **0.95** | 0.95 (0.925-0.975) | 0.95 / 0.925 / 0.95 / 0.975 / 0.95 | +0.0001, z +0.1 | -0.1 | +1.3 (n 586) |
| DEF | 2,724 | 1.1 | 1.0 | 0.95-1.0 | **0.975** | 0.975 (0.95-1.0) | 1.025 / 0.975 / 0.975 / 0.975 / 0.975 | +0.0273, z +3.6 | +2.8 | +2.4 (n 595) |

By the row's chance to play (2021-25): is the spread correcting the range, or the chance to play?

| Pos | Rows | Share of rows | Below p10 at 1.0 | Above p90 at 1.0 | Best spread | Plateau | Below / above at the derived value | Cost of the pooled value (SE) | Own value? |
|---|---|---|---|---|---|---|---|---|---|
| QB | no listing (99%+ to play) | 3 rows: thin | | | | | |
| QB | in doubt (under 99%) | 2,279 (100%) | 7.1% | 8.9% | 0.925 | 0.875-0.925 | 9.9% / 10.8% | 0.0006 (0.0030) | no |
| RB | no listing (99%+ to play) | 3,442 (76%) | 9.0% | 9.6% | 0.975 | 0.925-0.975 | 11.3% / 10.1% | 0.0002 (0.0016) | no |
| RB | in doubt (under 99%) | 1,070 (24%) | 1.9% | 10.9% | 0.9 | 0.85-0.925 | 2.8% / 12.0% | 0.0055 (0.0054) | no |
| WR | no listing (99%+ to play) | 5,401 (74%) | 6.6% | 9.2% | 0.975 | 0.95-1.0 | 11.6% / 9.6% | 0.0000 (0.0000) | no |
| WR | in doubt (under 99%) | 1,886 (26%) | 1.6% | 10.4% | 0.875 | 0.85-0.925 | 3.2% / 10.8% | 0.0144 (0.0079) | no |
| TE | no listing (99%+ to play) | 1,851 (78%) | 9.1% | 10.6% | 1.0 | 0.975-1.0 | 10.9% / 11.0% | 0.0012 (0.0019) | no |
| TE | in doubt (under 99%) | 529 (22%) | 0.9% | 10.6% | 0.85 | 0.8-1.075 | 4.9% / 10.8% | 0.0094 (0.0163) | no |
| K | no listing (99%+ to play) | 0 rows: thin | | | | | |
| K | in doubt (under 99%) | 2,359 (100%) | 6.7% | 10.7% | 0.95 | 0.925-0.975 | 8.9% / 12.0% | 0.0000 (0.0000) | no |
| DEF | no listing (99%+ to play) | 2,398 (100%) | 10.0% | 10.2% | 1.0 | 0.95-1.0 | 11.0% / 10.8% | 0.0003 (0.0017) | no |
| DEF | in doubt (under 99%) | 0 rows: thin | | | | | |

Pinball loss by spread, 2021-25 (lower is better):

| Pos | 0.6 | 0.65 | 0.7 | 0.75 | 0.8 | 0.85 | 0.875 | 0.9 | 0.925 | 0.95 | 0.975 | 1.0 | 1.025 | 1.05 | 1.075 | 1.1 | 1.15 | 1.2 | 1.25 | 1.3 | 1.35 | 1.4 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| QB | 4.1495 | 4.0186 | 3.9152 | 3.8393 | 3.7858 | 3.7532 | 3.7446 | 3.7403 | 3.7398 | 3.7440 | 3.7532 | 3.7644 | 3.7786 | 3.7942 | 3.8121 | 3.8323 | 3.8757 | 3.9227 | 3.9746 | 4.0321 | 4.0938 | 4.1621 |
| RB | 2.8035 | 2.7166 | 2.6446 | 2.5873 | 2.5450 | 2.5153 | 2.5050 | 2.4976 | 2.4933 | 2.4921 | 2.4932 | 2.4964 | 2.5012 | 2.5076 | 2.5159 | 2.5260 | 2.5521 | 2.5843 | 2.6220 | 2.6639 | 2.7110 | 2.7632 |
| WR | 2.7508 | 2.6690 | 2.6030 | 2.5518 | 2.5134 | 2.4868 | 2.4778 | 2.4717 | 2.4680 | 2.4665 | 2.4673 | 2.4699 | 2.4764 | 2.4849 | 2.4957 | 2.5083 | 2.5391 | 2.5749 | 2.6156 | 2.6617 | 2.7131 | 2.7689 |
| TE | 2.5338 | 2.4515 | 2.3827 | 2.3277 | 2.2862 | 2.2561 | 2.2448 | 2.2363 | 2.2303 | 2.2268 | 2.2248 | 2.2247 | 2.2270 | 2.2314 | 2.2381 | 2.2465 | 2.2683 | 2.2971 | 2.3305 | 2.3700 | 2.4153 | 2.4641 |
| K | 1.8650 | 1.8049 | 1.7554 | 1.7169 | 1.6886 | 1.6689 | 1.6623 | 1.6579 | 1.6553 | 1.6540 | 1.6543 | 1.6566 | 1.6616 | 1.6676 | 1.6743 | 1.6808 | 1.6950 | 1.7077 | 1.7238 | 1.7423 | 1.7633 | 1.7881 |
| DEF | 2.5578 | 2.4716 | 2.3992 | 2.3396 | 2.2934 | 2.2601 | 2.2485 | 2.2392 | 2.2331 | 2.2284 | 2.2262 | 2.2258 | 2.2289 | 2.2334 | 2.2403 | 2.2486 | 2.2710 | 2.3009 | 2.3347 | 2.3763 | 2.4260 | 2.4791 |

Hit rates (target 10% each side) at today's value, the derived value and the coverage-error best (diagnostic `coverage_error`):

| Pos | Value | Below p10 2021-25 | Above p90 2021-25 | Coverage error | Below p10 2026 | Above p90 2026 | Pinball 2021-25 | Pinball 2026 |
|---|---|---|---|---|---|---|---|---|
| QB | 0.9 (derived) | 9.9% | 10.8% | 0.009 | 8.6% | 14.0% | 3.7403 | 3.5517 |
| QB | 1.0 (today) | 7.1% | 8.9% | 0.041 | 5.7% | 10.5% | 3.7644 | 3.5641 |
| RB | 0.925 | 10.1% | 11.0% | 0.011 | 9.8% | 12.6% | 2.4933 | 2.6509 |
| RB | 0.95 (derived) | 9.3% | 10.5% | 0.012 | 9.7% | 12.4% | 2.4921 | 2.6451 |
| RB | 1.0 (today) | 7.3% | 9.9% | 0.028 | 7.9% | 11.3% | 2.4964 | 2.6401 |
| WR | 0.95 | 10.0% | 10.3% | 0.004 | 11.3% | 11.3% | 2.4665 | 2.4048 |
| WR | 0.975 (derived) | 9.4% | 9.9% | 0.007 | 10.9% | 10.6% | 2.4673 | 2.4016 |
| WR | 1.0 (today) | 5.4% | 9.5% | 0.052 | 6.0% | 10.2% | 2.4699 | 2.4006 |
| TE | 0.9 (today) | 11.1% | 12.5% | 0.036 | 13.1% | 9.2% | 2.2363 | 2.1070 |
| TE | 0.95 | 10.1% | 11.3% | 0.014 | 12.2% | 8.6% | 2.2268 | 2.1057 |
| TE | 0.975 (derived) | 9.6% | 11.0% | 0.014 | 11.7% | 7.5% | 2.2248 | 2.1090 |
| K | 0.95 (derived) | 8.9% | 12.0% | 0.031 | 8.2% | 12.7% | 1.6540 | 1.6701 |
| K | 0.975 | 8.3% | 11.4% | 0.031 | 7.5% | 12.3% | 1.6543 | 1.6690 |
| K | 1.0 (today) | 6.7% | 10.7% | 0.040 | 7.2% | 11.6% | 1.6566 | 1.6695 |
| DEF | 0.975 (derived) | 11.0% | 10.8% | 0.018 | 9.8% | 8.6% | 2.2262 | 2.0647 |
| DEF | 1.0 | 10.0% | 10.2% | 0.002 | 9.5% | 8.0% | 2.2258 | 2.0727 |
| DEF | 1.1 (today) | 7.7% | 8.5% | 0.038 | 5.5% | 6.1% | 2.2486 | 2.1188 |

Cells by season stage (2021-25):

| Pos | Weeks | Rows 2021-25 | Cell best | Cell plateau | Cost of the pooled value in the cell (SE) | Own value? |
|---|---|---|---|---|---|---|
| QB | W2-6 | 743 | 0.9 | 0.85-0.925 | 0.0000 (0.0000) | no |
| QB | W7-12 | 817 | 0.925 | 0.875-0.95 | 0.0016 (0.0051) | no |
| QB | W13+ | 722 | 0.925 | 0.85-0.95 | 0.0020 (0.0054) | no |
| RB | W2-6 | 1,406 | 1.0 | 0.925-1.05 | 0.0022 (0.0048) | no |
| RB | W7-12 | 1,641 | 0.925 | 0.9-0.95 | 0.0018 (0.0023) | no |
| RB | W13+ | 1,465 | 0.95 | 0.925-1.025 | 0.0000 (0.0000) | no |
| WR | W2-6 | 2,395 | 0.95 | 0.925-1.0 | 0.0007 (0.0019) | no |
| WR | W7-12 | 2,644 | 0.925 | 0.9-0.95 | 0.0046 (0.0034) | no |
| WR | W13+ | 2,248 | 1.0 | 0.95-1.0 | 0.0006 (0.0019) | no |
| TE | W2-6 | 728 | 1.0 | 1.0-1.05 | 0.0032 (0.0030) | no |
| TE | W7-12 | 890 | 1.0 | 0.925-1.05 | 0.0002 (0.0027) | no |
| TE | W13+ | 762 | 0.925 | 0.875-1.025 | 0.0023 (0.0058) | no |
| K | W2-6 | 761 | 0.975 | 0.925-1.0 | 0.0013 (0.0023) | no |
| K | W7-12 | 849 | 0.925 | 0.875-1.0 | 0.0003 (0.0022) | no |
| K | W13+ | 749 | 0.95 | 0.9-1.0 | 0.0000 (0.0000) | no |
| DEF | W2-6 | 772 | 0.95 | 0.9-1.0 | 0.0013 (0.0029) | no |
| DEF | W7-12 | 862 | 1.0 | 0.95-1.025 | 0.0005 (0.0029) | no |
| DEF | W13+ | 764 | 1.0 | 1.0-1.075 | 0.0032 (0.0031) | no |

## 4. lineup_dnp_factor: starters in final lineups who sat / expected sitters (2026: Weeks 2-12)

| Seasons | Weeks | Starters | With a row | Sat | Expected | Ratio |
|---|---|---|---|---|---|---|
| 2023 | 2-14 | 1,404 | 1,392 | 9 | 59.0 | 0.153 |
| 2024 | 2-14 | 1,404 | 1,385 | 15 | 66.1 | 0.227 |
| 2025 | 2-14 | 1,403 | 1,398 | 3 | 46.9 | 0.064 |
| 2026 | 2-14 | 1,186 | 1,178 | 6 | 42.1 | 0.142 |
| 2023-25 (derived) | 2-14 | 4,211 | 4,175 | 27 | 172.1 | 0.157 |
| 2023-26 | 2-14 | 5,397 | 5,353 | 33 | 214.2 | 0.154 |
| 2023-26 | W2-6 | 2,160 | 2,146 | 11 | 80.0 | 0.137 |
| 2023-26 | W7-12 | 2,589 | 2,563 | 17 | 105.8 | 0.161 |
| 2023-26 | W13+ | 648 | 644 | 5 | 28.4 | 0.176 |
| 2023-26, unlisted (chance 99%+) | 2-14 | 3,250 | 3,250 | 2 | 5.7 | 0.352 |
| 2023-26, listed or doubtful (under 99%) | 2-14 | 2,103 | 2,103 | 31 | 208.5 | 0.149 |

Bootstrap over team-seasons (90%): 2023-25 [0.071, 0.243] (36 team-seasons), 2023-26 [0.082, 0.231] (48). Nested ratio from the seasons before: 2024: 0.153, 2025: 0.192, 2026: 0.157.

## 5. corr_scale: matchup odds (at the derived spread and factor)

All 300 regular-season matchups 2023-26:

| Value | Brier | Median-game Brier | Objective (sum) | Log loss | Team below p10 | Team above p90 | Brier 2023-25 | Brier 2026 |
|---|---|---|---|---|---|---|---|---|
| 0.0 | 0.2278 | 0.2292 | 0.4570 | 0.6452 | 8.7% | 12.2% | 0.2270 | 0.2306 |
| 0.25 | 0.2278 | 0.2293 | 0.4572 | 0.6453 | 8.7% | 12.2% | 0.2270 | 0.2307 |
| 0.5 | 0.2279 | 0.2293 | 0.4572 | 0.6454 | 8.8% | 12.0% | 0.2271 | 0.2306 |
| 0.75 | 0.2279 | 0.2293 | 0.4572 | 0.6456 | 8.7% | 11.8% | 0.2271 | 0.2309 |
| 1.0 (today) | 0.2281 | 0.2292 | 0.4573 | 0.6460 | 8.7% | 11.7% | 0.2273 | 0.2310 |
| 1.25 | 0.2282 | 0.2292 | 0.4573 | 0.6461 | 8.5% | 11.7% | 0.2272 | 0.2314 |
| 1.5 | 0.2281 | 0.2292 | 0.4573 | 0.6461 | 8.2% | 11.7% | 0.2270 | 0.2319 |
| 1.75 | 0.2280 | 0.2292 | 0.4572 | 0.6457 | 8.2% | 11.5% | 0.2269 | 0.2316 |
| 2.0 | 0.2279 | 0.2292 | 0.4571 | 0.6456 | 8.2% | 11.3% | 0.2269 | 0.2315 |
| 2.25 | 0.2280 | 0.2294 | 0.4575 | 0.6459 | 8.2% | 11.3% | 0.2269 | 0.2321 |
| 2.5 | 0.2283 | 0.2295 | 0.4578 | 0.6465 | 8.0% | 11.3% | 0.2272 | 0.2324 |

**Brier + median Brier (primary).** Best 2023-25: 2.0; plateau 0.0-2.25 (10 of 11 grid values); centre **1.125** (pick 1.0). Pooled best 2023-26: 0.0 (90% bootstrap 0.0-2.0; plateau 0.0-2.25). Nested picks: {2024: 1.5, 2025: 1.0, 2026: 1.0}. Nested gain vs 1.0: pooled -0.00016 (z -1.06, n 222), 2026 z +0.00, close games z -0.80 (n 164).

| Weeks | Matchups 2023-26 | Cell best | Cell plateau | Cost of the pooled pick in the cell (SE) | Own value? |
|---|---|---|---|---|---|
| W2-6 | 120 | 0.0 | 0.0-0.25 | 0.00093 (0.00056) | no |
| W7-12 | 144 | 2.0 | 0.5-2.25 | 0.00046 (0.00066) | no |
| W13+ | 36 | 1.75 | 0.0-1.75 | 0.00198 (0.00143) | no |

**log loss (diagnostic).** Best 2023-25: 2.25; plateau 0.0-2.25 (9 of 11 grid values); centre **1.25** (pick 1.25). Pooled best 2023-26: 0.0 (90% bootstrap 0.0-2.25; plateau 0.0-2.25). Nested picks: {2024: 1.0, 2025: 0.75, 2026: 1.25}. Nested gain vs 1.0: pooled -0.00020 (z -0.82, n 222), 2026 z -1.46, close games z -1.45 (n 164).

### Diagnostics (registered, never adoptable)

`brier_grid`: lineup_dnp_factor on the matchups (derived spread, derived corr_scale):

| Value | Brier | Median-game Brier | Objective (sum) | Log loss | Team below p10 | Team above p90 | Brier 2023-25 | Brier 2026 |
|---|---|---|---|---|---|---|---|---|
| 0.0 | 0.2279 | 0.2294 | 0.4572 | 0.6460 | 9.0% | 11.0% | 0.2274 | 0.2296 |
| 0.02 | 0.2280 | 0.2292 | 0.4572 | 0.6459 | 9.0% | 11.7% | 0.2269 | 0.2318 |
| 0.04 | 0.2280 | 0.2291 | 0.4571 | 0.6458 | 9.0% | 11.7% | 0.2270 | 0.2315 |
| 0.06 | 0.2280 | 0.2292 | 0.4572 | 0.6459 | 8.8% | 11.7% | 0.2270 | 0.2316 |
| 0.08 (today) | 0.2281 | 0.2292 | 0.4573 | 0.6460 | 8.8% | 11.7% | 0.2271 | 0.2314 |
| 0.1 | 0.2280 | 0.2292 | 0.4573 | 0.6459 | 8.7% | 11.7% | 0.2271 | 0.2313 |
| 0.15 | 0.2281 | 0.2292 | 0.4574 | 0.6461 | 8.7% | 11.7% | 0.2273 | 0.2311 |
| 0.25 | 0.2282 | 0.2292 | 0.4573 | 0.6461 | 8.3% | 12.2% | 0.2275 | 0.2306 |
| 0.5 | 0.2291 | 0.2295 | 0.4586 | 0.6479 | 7.0% | 13.0% | 0.2289 | 0.2300 |
| 1.0 | 0.2311 | 0.2310 | 0.4621 | 0.6518 | 5.8% | 14.8% | 0.2317 | 0.2289 |

`global_multiplier_matchups`: every position's derived spread x g:

| Value | Brier | Median-game Brier | Objective (sum) | Log loss | Team below p10 | Team above p90 | Brier 2023-25 | Brier 2026 |
|---|---|---|---|---|---|---|---|---|
| 0.7 | 0.2299 | 0.2309 | 0.4608 | 0.6510 | 14.0% | 25.2% | 0.2279 | 0.2370 |
| 0.8 | 0.2287 | 0.2297 | 0.4584 | 0.6473 | 12.0% | 20.3% | 0.2272 | 0.2341 |
| 0.9 | 0.2282 | 0.2292 | 0.4573 | 0.6459 | 9.8% | 15.8% | 0.2269 | 0.2325 |
| 1.0 (today) | 0.2281 | 0.2292 | 0.4573 | 0.6460 | 8.7% | 11.7% | 0.2273 | 0.2310 |
| 1.1 | 0.2284 | 0.2294 | 0.4578 | 0.6469 | 7.2% | 9.3% | 0.2278 | 0.2305 |
| 1.2 | 0.2288 | 0.2298 | 0.4585 | 0.6478 | 5.8% | 7.8% | 0.2284 | 0.2302 |
| 1.3 | 0.2292 | 0.2304 | 0.4595 | 0.6489 | 4.5% | 6.3% | 0.2289 | 0.2301 |

## 6. The set against today's values (the same draws)

`control` = today's; `candidate` = the three derived values; `spread_only`, `dnp_only` = one moved at a time; `corr_centre_1.125` = the candidate at the plateau centre.

| Setting | Brier | Median Brier | Log loss | Favourite won | Team below p10 | Team above p90 | Gain in Brier + median Brier vs today (SE), z | 2026 z | Close games z |
|---|---|---|---|---|---|---|---|---|---|
| control | 0.2283 | 0.2292 | 0.6466 | 58.0% | 8.3% | 10.7% | +0.00000 (0.00000), z +0.00 | +0.00 | +0.00 |
| candidate | 0.2281 | 0.2292 | 0.6460 | 57.0% | 8.7% | 11.7% | +0.00021 (0.00060), z +0.34 | +0.52 | +0.15 |
| spread_only | 0.2281 | 0.2292 | 0.6460 | 57.7% | 8.8% | 11.7% | +0.00021 (0.00046), z +0.45 | +0.09 | +0.10 |
| dnp_only | 0.2284 | 0.2292 | 0.6467 | 57.0% | 7.8% | 10.8% | -0.00007 (0.00033), z -0.20 | +0.75 | +0.06 |
| corr_centre_1.125 | 0.2281 | 0.2292 | 0.6460 | 57.5% | 8.7% | 11.7% | +0.00025 (0.00061), z +0.42 | +0.58 | +0.31 |

By season (Brier / median Brier / log loss):

| Season | Matchups | Today | Candidate |
|---|---|---|---|
| 2023 | 78 | 0.2279 / 0.2307 / 0.6461 | 0.2278 / 0.2307 / 0.6460 |
| 2024 | 78 | 0.2122 / 0.2255 / 0.6096 | 0.2120 / 0.2256 / 0.6084 |
| 2025 | 78 | 0.2422 / 0.2375 / 0.6784 | 0.2421 / 0.2375 / 0.6785 |
| 2026 | 66 | 0.2315 / 0.2221 / 0.6532 | 0.2310 / 0.2219 / 0.6523 |

### Calibration tables, before and after

Today's values: favourite's chance against how often he won; chance to beat the median against how often.

| Favourite's chance | Games | Mean chance | Won | | Beat-median chance | Teams | Mean chance | Did |
|---|---|---|---|---|---|---|---|---|
| 50%-60% | 175 | 54.1% | 47.4% | | 0%-25% | 32 | 17.6% | 9.4% |
| 60%-70% | 86 | 64.6% | 69.8% | | 25%-45% | 153 | 37.9% | 39.2% |
| 70%-80% | 30 | 74.7% | 76.7% | | 45%-55% | 194 | 50.5% | 50.5% |
| 80%-100% | 9 | 88.0% | 88.9% | | 55%-75% | 211 | 61.9% | 61.6% |
| | | | | | 75%-100% | 10 | 78.1% | 90.0% |

Candidate: favourite's chance against how often he won; chance to beat the median against how often.

| Favourite's chance | Games | Mean chance | Won | | Beat-median chance | Teams | Mean chance | Did |
|---|---|---|---|---|---|---|---|---|
| 50%-60% | 170 | 54.2% | 44.7% | | 0%-25% | 32 | 16.6% | 9.4% |
| 60%-70% | 85 | 64.6% | 69.4% | | 25%-45% | 155 | 37.4% | 38.7% |
| 70%-80% | 35 | 74.7% | 77.1% | | 45%-55% | 191 | 50.5% | 51.8% |
| 80%-100% | 10 | 88.2% | 90.0% | | 55%-75% | 209 | 62.2% | 61.2% |
| | | | | | 75%-100% | 13 | 78.3% | 76.9% |

### The owner's 2026 win odds, week by week (roster 11; final lineups, pre-kickoff numbers)

| Week | Win chance today | Candidate | Beat median today | Candidate | Points for-against | Result | Beat median |
|---|---|---|---|---|---|---|---|
| 2 | 41% | 41% | 44% | 44% | 80.1-125.8 | L | no |
| 3 | 36% | 36% | 29% | 28% | 71.9-157.7 | L | no |
| 4 | 31% | 30% | 39% | 39% | 132.2-120.1 | W | yes |
| 5 | 41% | 40% | 44% | 43% | 140.7-127.8 | W | no |
| 6 | 53% | 52% | 43% | 42% | 128.5-110.8 | W | yes |
| 7 | 67% | 67% | 53% | 51% | 119.3-96.6 | W | no |
| 8 | 53% | 53% | 53% | 52% | 98.7-86.3 | W | no |
| 9 | 41% | 42% | 47% | 47% | 124.6-146.9 | L | yes |
| 10 | 55% | 56% | 28% | 28% | 134.9-101.0 | W | no |
| 11 | 60% | 61% | 58% | 58% | 91.5-124.4 | L | no |
| 12 | 51% | 51% | 56% | 56% | 149.3-115.2 | W | yes |
| Sum | 5.3 wins expected | 5.3 | | | | 7 wins | |

## 7. Reading the results
- **Spread.** Every position has a narrow plateau just under 1.0. No stage cell and no chance-to-play cell earns its
  own value (none costs 2 SE under the pooled value), so one value a position. The half-step grid moved four picks by
  0.025-0.05 from the first pass (QB .95 → .9, WR .95 → .975, TE 1.0 → .975, DEF 1.0 → .975); those differences are
  inside the plateau.
- **Factor.** The clean rows give 0.157 on 2023-25, and 2026 alone gives 0.142. The 0.08 in service came from 2025
  alone (3 sat of 46.9 expected), the lowest of the four seasons. Over the nested seasons 2024-26, 24 starters sat:
  0.08 expects 12.4, the nested ratios expect 25.7. The interval is wide (0.07-0.24; 27 events), and the odds cannot
  tell 0 from 0.25, so the count is the evidence. `league_sim` and `sim.attach_covers` read the same number as
  "the share managers cover", 1 - factor: 92% → 84%.
- **corr_scale.** 300 matchups cannot place it: every value from 0 to 2.25 is inside 1 SE of the best, the pooled
  optimum is 0 with a bootstrap interval of 0-2.0. The nested pick for 2026 is 1.0 and the plateau centre is 1.125,
  between two grid points; 1.125 scored beside 1.0 differs by 0.00004 (registered diagnostic). No move and no switch
  for it: scale 1.0 is the measured correlation itself. More league-weeks would not settle this within years; the
  ledger's league-wide odds (every board, every week) are the data that could.
- **Team totals:** under both sets about 8-9% of team scores fall below the team p10 and 11-12% above the team p90;
  the multiplier diagnostic puts the best odds at g 0.9-1.0 and the best team coverage at g 1.0-1.1, so no global
  factor is called for.

## 8. Switch, and what must happen before it goes on
- **Why a switch:** `spread` and `lineup_dnp_factor` move, and they feed matchup odds, league odds, win lineups,
  trades and the auto-sub range. `sim.load_params()` (the live read, no path) overlays the three settings from
  `data/sim_params_tuned.json` only while `data/sim_tune_switch.json` says JSON `true`; the fitted file is never
  rewritten, so a later `sim_fit.py params` refit keeps working either way. Off: the parameters are the fitted file,
  byte for byte (tested). A missing or malformed candidate never serves: the fitted values stay and the page gets a
  warning (`params["tune_error"]`, `model.build_board`). `range_params.json` and any explicit path are read as they are.
- **Tests** (`tests/test_sim_tune_switch.py`, numpy hidden, 12 tests, in `OFFLINE_TESTS`): off = identical parameters,
  odds and ranges; only JSON true is on; on replaces the three settings and nothing else; the correlation rescale;
  a broken candidate never serves; the range table never takes the settings; the candidate records the values it
  replaces (a refit that changes them fails the test until the tune is rerun). Four deliberate breaks each fail.
- **Before switching on (for the chief of staff):**
  1. **Chance of playing (done: Part B).** The rows' chance is today's. The recalibrated chance + plays-hurt pair (owner: "Review,
     then on") changes it for every row. Rows with no listing want a spread of 0.975-1.0 (RB, WR, TE, DEF); rows in
     doubt want 0.85-0.9, a sign that the spread is partly absorbing a chance that reads too low. Re-run
     `sim_tune.py` on the recalibrated chance before or with this switch; the factor's "expected sitters" changes too.
  2. **`sim_fit.py tune` is superseded** (2025 only, 5-point grid, leaked-era logic); `sim_fit.py params` still
     writes the old tune's values into the fitted file. Left untouched here; retire it when the switch goes on.
  3. **Card range (not derivable from this setting).** `published_range` reads `range_params.json` at spread 1.0. Its
     coverage is the "1.0" rows above (same projection, same fit): below p10 QB 7.1%, RB 7.3%, WR 5.4%, K 6.7%. A
     `spread` in the range table, derived by the same run on the range rows, is a small separate job.
  4. Full check after 4 graded weeks if switched on; the ledger's `league_games` grades the odds.

## 9. Registry
`reports/registry/sim_tune_clean.jsonl`: 11 registrations, 11 results.

| Idea | Variant | Primary | Result |
|---|---|---|---|
| sim_spread | per_position_pinball | yes | QB .9, RB .95, WR .975, TE .975, K .95, DEF .975; sound path passes at every position |
| sim_spread | coverage_error | no | best QB .9, RB .925, WR .95, TE .95/.975, K .95/.975, DEF 1.0: within 0.025 of the primary |
| sim_spread | half_step_refinement | no | applied before the league runs; first pass QB .95, RB .95, WR .95, TE 1.0, K .95, DEF 1.0 |
| sim_spread | global_multiplier_matchups | no | best 0.9-1.0; no global factor |
| sim_lineup_dnp_factor | sat_over_expected | yes | 0.157 → 0.16 (90% 0.07-0.24); nested 0.153 / 0.192 / 0.157 |
| sim_lineup_dnp_factor | brier_grid | no | flat 0-0.25, worse from 0.5 |
| sim_corr_scale | matchup_brier | yes | plateau 0-2.25, centre 1.125, pick 1.0: no move |
| sim_corr_scale | logloss | no | plateau 0-2.25, centre 1.25; nested 2026 z -1.5 against 1.0: no support for a move |
| sim_corr_scale | team_range | no | team p10/p90 hit rates move under 1 point across the grid |
| sim_corr_scale | plateau_centre_1.125 | no | +0.00004 against 1.0: not measurable |
| sim_tuned_set | candidate_vs_today | yes | Brier .2283 → .2281, log loss .6466 → .6460, z +0.3 / 2026 +0.5 / close +0.2: sound path passes |

Re-run: `python scripts/sim_fit.py proj --work W`, then `sim_tune.py register|players|league --stage
control|corr|diag|final|analyse --work W` (about 6 minutes on 3 cores; needs Sleeper for the matchups and numpy
for the analysis).


# Part B: re-run on the recalibrated chance of playing (23 Dec 2026, after PR 128)

## B1. What changed in the rows
- **Chance of playing** (`sim_tune.recalibrate`, `--pair`): each week's in-scope rows (`play_calib.in_scope`: RB, WR,
  TE with a report line and a chance strictly between 0 and 1) read the layer fitted on the in-scope rows of every
  earlier week from 2021, the layer's own recipe (`scripts/dev/pcalib/run.py`: `irls` on b0, logit p, active,
  starter, unlisted; `MIN_ROWS` 300). **Earlier weeks:** 2021 Weeks 2-7 have under 300 earlier rows and keep the
  report's chance, as do all 2020 rows (2% of a 2026 fit); 93 weeks from 2021 Week 8 are recalibrated, 5,669 rows,
  mean chance 0.801 → 0.870. The served file (fitted through 2026 Week 11) is never applied to an earlier week. The
  last walk-forward fit (b0 0.06, b1 0.93, active 0.19, starter 0.78, unlisted 1.42) is close to the served one
  (-0.06, 0.92, 0.31, 0.76, 1.49); the scope differs slightly (the packed rows carry no gsis id, so `active` and
  `starter` key on the Sleeper id, and `active` reads these rows' earlier weeks, as pcalib's frame does).
- **Plays-hurt is not applied, by its own rule:** it moves the number shown if he plays; the simulator reads the mean
  (`sim.matchup_block`: `mean`, else `healthy`), which the discount leaves alone (`plays_hurt.py`). Projections,
  reserve rule, matchups, grids, objectives and the plateau rule are Part A's. Registered first (`*_pair` ideas).
- QB, K and DEF rows are outside the layer, so their rows and results are Part A's.

## B2. Spread: player p10/p90 (pinball loss; hit rates beside it)

| Pos | Rows 2021-26 | Today | Best 2021-25 | Plateau 2021-25 | Centre (derived) | Pooled best 2021-26 (90% boot) | Nested picks 22/23/24/25/26 | Nested gain vs today, z | 2026 z | League starters z |
|---|---|---|---|---|---|---|---|---|---|---|
| QB | 2,596 | 1.0 | 0.925 | 0.875-0.925 | **0.9** | 0.925 (0.875-0.95) | 0.925 / 0.9 / 0.9 / 0.925 / 0.9 | +0.0193, z +1.9 | +0.4 | +1.3 (n 591) |
| RB | 5,132 | 1.0 | 0.975 | 0.95-0.975 | **0.975** | 0.975 (0.95-1.0) | 0.975 / 1.0 / 0.975 / 0.975 / 0.975 | +0.0003, z +0.3 | -0.6 | -0.5 (n 1,154) |
| WR | 8,322 | 1.0 | 0.975 | 0.95-0.975 | **0.975** | 0.975 (0.95-1.0) | 0.95 / 0.975 / 0.975 / 0.975 / 0.975 | +0.0001, z +0.0 | -0.5 | +0.4 (n 1,790) |
| TE | 2,740 | 0.9 | 1.0 | 0.975-1.0 | **1.0** | 0.975 (0.95-1.0) | 0.975 / 0.95 / 0.975 / 1.0 / 1.0 | +0.0130, z +2.3 | -0.3 | +1.8 (n 614) |
| K | 2,651 | 1.0 | 0.95 | 0.925-0.975 | **0.95** | 0.95 (0.925-0.975) | 0.95 / 0.925 / 0.95 / 0.975 / 0.95 | +0.0001, z +0.1 | -0.1 | +1.3 (n 586) |
| DEF | 2,724 | 1.1 | 1.0 | 0.95-1.0 | **0.975** | 0.975 (0.95-1.0) | 1.025 / 0.975 / 0.975 / 0.975 / 0.975 | +0.0273, z +3.6 | +2.8 | +2.4 (n 595) |

By the row's chance to play (2021-25): is the spread correcting the range, or the chance to play?

| Pos | Rows | Share of rows | Below p10 at 1.0 | Above p90 at 1.0 | Best spread | Plateau | Below / above at the derived value | Cost of the pooled value (SE) | Own value? |
|---|---|---|---|---|---|---|---|---|---|
| QB | no listing (99%+ to play) | 3 rows: thin | | | | | |
| QB | in doubt (under 99%) | 2,279 (100%) | 7.1% | 8.9% | 0.925 | 0.875-0.925 | 9.9% / 10.8% | 0.0006 (0.0030) | no |
| RB | no listing (99%+ to play) | 3,705 (82%) | 9.1% | 9.4% | 0.95 | 0.95-1.0 | 10.4% / 9.6% | 0.0004 (0.0015) | no |
| RB | in doubt (under 99%) | 807 (18%) | 4.2% | 11.9% | 1.025 | 0.875-1.05 | 4.7% / 12.0% | 0.0014 (0.0058) | no |
| WR | no listing (99%+ to play) | 5,764 (79%) | 6.8% | 9.2% | 0.975 | 0.95-1.0 | 11.5% / 9.6% | 0.0000 (0.0000) | no |
| WR | in doubt (under 99%) | 1,523 (21%) | 3.7% | 9.9% | 0.925 | 0.9-1.0 | 5.6% / 10.2% | 0.0015 (0.0045) | no |
| TE | no listing (99%+ to play) | 1,965 (83%) | 9.1% | 10.5% | 1.0 | 0.975-1.0 | 9.1% / 10.5% | 0.0000 (0.0000) | no |
| TE | in doubt (under 99%) | 415 (17%) | 6.3% | 9.9% | 0.975 | 0.875-1.1 | 6.3% / 9.9% | 0.0007 (0.0035) | no |
| K | no listing (99%+ to play) | 0 rows: thin | | | | | |
| K | in doubt (under 99%) | 2,359 (100%) | 6.7% | 10.7% | 0.95 | 0.925-0.975 | 8.9% / 12.0% | 0.0000 (0.0000) | no |
| DEF | no listing (99%+ to play) | 2,398 (100%) | 10.0% | 10.2% | 1.0 | 0.95-1.0 | 11.0% / 10.8% | 0.0003 (0.0017) | no |
| DEF | in doubt (under 99%) | 0 rows: thin | | | | | |

Pinball loss by spread, 2021-25 (lower is better):

| Pos | 0.6 | 0.65 | 0.7 | 0.75 | 0.8 | 0.85 | 0.875 | 0.9 | 0.925 | 0.95 | 0.975 | 1.0 | 1.025 | 1.05 | 1.075 | 1.1 | 1.15 | 1.2 | 1.25 | 1.3 | 1.35 | 1.4 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| QB | 4.1495 | 4.0186 | 3.9152 | 3.8393 | 3.7858 | 3.7532 | 3.7446 | 3.7403 | 3.7398 | 3.7440 | 3.7532 | 3.7644 | 3.7786 | 3.7942 | 3.8121 | 3.8323 | 3.8757 | 3.9227 | 3.9746 | 4.0321 | 4.0938 | 4.1621 |
| RB | 2.8113 | 2.7214 | 2.6470 | 2.5883 | 2.5439 | 2.5122 | 2.5006 | 2.4921 | 2.4868 | 2.4841 | 2.4839 | 2.4858 | 2.4892 | 2.4948 | 2.5026 | 2.5124 | 2.5383 | 2.5712 | 2.6102 | 2.6546 | 2.7049 | 2.7607 |
| WR | 2.7646 | 2.6795 | 2.6103 | 2.5558 | 2.5137 | 2.4832 | 2.4725 | 2.4649 | 2.4600 | 2.4573 | 2.4567 | 2.4582 | 2.4643 | 2.4730 | 2.4840 | 2.4973 | 2.5299 | 2.5684 | 2.6123 | 2.6621 | 2.7176 | 2.7774 |
| TE | 2.5412 | 2.4583 | 2.3884 | 2.3328 | 2.2905 | 2.2580 | 2.2451 | 2.2352 | 2.2279 | 2.2231 | 2.2203 | 2.2196 | 2.2217 | 2.2260 | 2.2329 | 2.2416 | 2.2642 | 2.2948 | 2.3295 | 2.3704 | 2.4174 | 2.4688 |
| K | 1.8650 | 1.8049 | 1.7554 | 1.7169 | 1.6886 | 1.6689 | 1.6623 | 1.6579 | 1.6553 | 1.6540 | 1.6543 | 1.6566 | 1.6616 | 1.6676 | 1.6743 | 1.6808 | 1.6950 | 1.7077 | 1.7238 | 1.7423 | 1.7633 | 1.7881 |
| DEF | 2.5578 | 2.4716 | 2.3992 | 2.3396 | 2.2934 | 2.2601 | 2.2485 | 2.2392 | 2.2331 | 2.2284 | 2.2262 | 2.2258 | 2.2289 | 2.2334 | 2.2403 | 2.2486 | 2.2710 | 2.3009 | 2.3347 | 2.3763 | 2.4260 | 2.4791 |

Hit rates (target 10% each side) at today's value, the derived value and the coverage-error best (diagnostic `coverage_error`):

| Pos | Value | Below p10 2021-25 | Above p90 2021-25 | Coverage error | Below p10 2026 | Above p90 2026 | Pinball 2021-25 | Pinball 2026 |
|---|---|---|---|---|---|---|---|---|
| QB | 0.9 (derived) | 9.9% | 10.8% | 0.009 | 8.6% | 14.0% | 3.7403 | 3.5517 |
| QB | 1.0 (today) | 7.1% | 8.9% | 0.041 | 5.7% | 10.5% | 3.7644 | 3.5641 |
| RB | 0.95 | 10.2% | 10.4% | 0.005 | 10.2% | 12.3% | 2.4841 | 2.6342 |
| RB | 0.975 (derived) | 9.4% | 10.1% | 0.007 | 9.7% | 11.1% | 2.4839 | 2.6294 |
| RB | 1.0 (today) | 8.2% | 9.8% | 0.020 | 8.9% | 10.6% | 2.4858 | 2.6273 |
| WR | 0.975 (derived) | 10.3% | 9.7% | 0.006 | 11.4% | 10.3% | 2.4567 | 2.3894 |
| WR | 1.0 (today) | 6.2% | 9.3% | 0.045 | 6.7% | 9.9% | 2.4582 | 2.3880 |
| TE | 0.9 (today) | 11.9% | 12.4% | 0.044 | 13.9% | 8.9% | 2.2352 | 2.0985 |
| TE | 0.975 | 10.2% | 10.8% | 0.011 | 11.7% | 7.5% | 2.2203 | 2.0988 |
| TE | 1.0 (derived) | 8.6% | 10.4% | 0.018 | 10.3% | 6.7% | 2.2196 | 2.1045 |
| K | 0.95 (derived) | 8.9% | 12.0% | 0.031 | 8.2% | 12.7% | 1.6540 | 1.6701 |
| K | 0.975 | 8.3% | 11.4% | 0.031 | 7.5% | 12.3% | 1.6543 | 1.6690 |
| K | 1.0 (today) | 6.7% | 10.7% | 0.040 | 7.2% | 11.6% | 1.6566 | 1.6695 |
| DEF | 0.975 (derived) | 11.0% | 10.8% | 0.018 | 9.8% | 8.6% | 2.2262 | 2.0647 |
| DEF | 1.0 | 10.0% | 10.2% | 0.002 | 9.5% | 8.0% | 2.2258 | 2.0727 |
| DEF | 1.1 (today) | 7.7% | 8.5% | 0.038 | 5.5% | 6.1% | 2.2486 | 2.1188 |

Cells by season stage (2021-25):

| Pos | Weeks | Rows 2021-25 | Cell best | Cell plateau | Cost of the pooled value in the cell (SE) | Own value? |
|---|---|---|---|---|---|---|
| QB | W2-6 | 743 | 0.9 | 0.85-0.925 | 0.0000 (0.0000) | no |
| QB | W7-12 | 817 | 0.925 | 0.875-0.95 | 0.0016 (0.0051) | no |
| QB | W13+ | 722 | 0.925 | 0.85-0.95 | 0.0020 (0.0054) | no |
| RB | W2-6 | 1,406 | 1.0 | 0.95-1.05 | 0.0006 (0.0024) | no |
| RB | W7-12 | 1,641 | 0.925 | 0.9-0.975 | 0.0035 (0.0046) | no |
| RB | W13+ | 1,465 | 0.975 | 0.95-1.05 | 0.0000 (0.0000) | no |
| WR | W2-6 | 2,395 | 0.975 | 0.925-0.975 | 0.0000 (0.0000) | no |
| WR | W7-12 | 2,644 | 0.95 | 0.925-0.975 | 0.0014 (0.0017) | no |
| WR | W13+ | 2,248 | 1.0 | 0.975-1.0 | 0.0012 (0.0020) | no |
| TE | W2-6 | 728 | 1.0 | 0.975-1.05 | 0.0000 (0.0000) | no |
| TE | W7-12 | 890 | 1.0 | 0.95-1.05 | 0.0000 (0.0000) | no |
| TE | W13+ | 762 | 0.95 | 0.875-1.025 | 0.0028 (0.0058) | no |
| K | W2-6 | 761 | 0.975 | 0.925-1.0 | 0.0013 (0.0023) | no |
| K | W7-12 | 849 | 0.925 | 0.875-1.0 | 0.0003 (0.0022) | no |
| K | W13+ | 749 | 0.95 | 0.9-1.0 | 0.0000 (0.0000) | no |
| DEF | W2-6 | 772 | 0.95 | 0.9-1.0 | 0.0013 (0.0029) | no |
| DEF | W7-12 | 862 | 1.0 | 0.95-1.025 | 0.0005 (0.0029) | no |
| DEF | W13+ | 764 | 1.0 | 1.0-1.075 | 0.0032 (0.0031) | no |

## B3. lineup_dnp_factor (2026: Weeks 2-12): starters in final lineups who sat / expected sitters

| Seasons | Weeks | Starters | With a row | Sat | Expected | Ratio |
|---|---|---|---|---|---|---|
| 2023 | 2-14 | 1,404 | 1,392 | 9 | 38.3 | 0.235 |
| 2024 | 2-14 | 1,404 | 1,385 | 15 | 44.7 | 0.335 |
| 2025 | 2-14 | 1,403 | 1,398 | 3 | 32.0 | 0.094 |
| 2026 | 2-14 | 1,186 | 1,178 | 6 | 27.0 | 0.222 |
| 2023-25 (derived) | 2-14 | 4,211 | 4,175 | 27 | 115.0 | 0.235 |
| 2023-26 | 2-14 | 5,397 | 5,353 | 33 | 142.0 | 0.232 |
| 2023-26 | W2-6 | 2,160 | 2,146 | 11 | 55.2 | 0.199 |
| 2023-26 | W7-12 | 2,589 | 2,563 | 17 | 68.1 | 0.250 |
| 2023-26 | W13+ | 648 | 644 | 5 | 18.7 | 0.267 |
| 2023-26, unlisted (chance 99%+) | 2-14 | 3,603 | 3,603 | 2 | 8.3 | 0.240 |
| 2023-26, listed or doubtful (under 99%) | 2-14 | 1,750 | 1,750 | 31 | 133.7 | 0.232 |

Bootstrap over team-seasons (90%): 2023-25 [0.109, 0.354] (36 team-seasons), 2023-26 [0.128, 0.34] (48). Nested ratio from the seasons before: 2024: 0.235, 2025: 0.289, 2026: 0.235.

## B4. corr_scale: matchup odds (at the derived spread and factor)

All 300 regular-season matchups 2023-26:

| Value | Brier | Median-game Brier | Objective (sum) | Log loss | Team below p10 | Team above p90 | Brier 2023-25 | Brier 2026 |
|---|---|---|---|---|---|---|---|---|
| 0.0 | 0.2280 | 0.2294 | 0.4574 | 0.6457 | 8.7% | 12.2% | 0.2270 | 0.2315 |
| 0.25 | 0.2279 | 0.2294 | 0.4573 | 0.6455 | 8.7% | 12.2% | 0.2269 | 0.2313 |
| 0.5 | 0.2280 | 0.2295 | 0.4575 | 0.6458 | 8.7% | 11.7% | 0.2271 | 0.2313 |
| 0.75 | 0.2282 | 0.2294 | 0.4576 | 0.6462 | 8.7% | 11.7% | 0.2272 | 0.2317 |
| 1.0 (today) | 0.2283 | 0.2294 | 0.4577 | 0.6464 | 8.7% | 11.3% | 0.2272 | 0.2320 |
| 1.25 | 0.2284 | 0.2293 | 0.4576 | 0.6466 | 8.5% | 11.3% | 0.2273 | 0.2321 |
| 1.5 | 0.2284 | 0.2292 | 0.4576 | 0.6467 | 8.2% | 11.2% | 0.2272 | 0.2326 |
| 1.75 | 0.2282 | 0.2294 | 0.4575 | 0.6462 | 8.2% | 11.2% | 0.2271 | 0.2321 |
| 2.0 | 0.2281 | 0.2293 | 0.4575 | 0.6461 | 8.2% | 11.2% | 0.2270 | 0.2321 |
| 2.25 | 0.2282 | 0.2295 | 0.4578 | 0.6463 | 8.2% | 11.2% | 0.2270 | 0.2325 |
| 2.5 | 0.2283 | 0.2296 | 0.4580 | 0.6465 | 7.8% | 11.2% | 0.2272 | 0.2326 |

**Brier + median Brier (primary).** Best 2023-25: 2.0; plateau 0.0-2.25 (10 of 11 grid values); centre **1.125** (pick 1.0). Pooled best 2023-26: 0.25 (90% bootstrap 0.0-2.25; plateau 0.0-2.25). Nested picks: {2024: 1.5, 2025: 1.0, 2026: 1.0}. Nested gain vs 1.0: pooled -0.00014 (z -0.98, n 222), 2026 z +0.00, close games z -1.18 (n 165).

| Weeks | Matchups 2023-26 | Cell best | Cell plateau | Cost of the pooled pick in the cell (SE) | Own value? |
|---|---|---|---|---|---|
| W2-6 | 120 | 0.0 | 0.0-0.25 | 0.00124 (0.00056) | yes |
| W7-12 | 144 | 2.25 | 0.0-2.25 | 0.00023 (0.00086) | no |
| W13+ | 36 | 1.75 | 0.0-2.25 | 0.00153 (0.00085) | no |

**log loss (diagnostic).** Best 2023-25: 0.25; plateau 0.0-2.5 (7 of 11 grid values); centre **1.75** (pick 1.75). Pooled best 2023-26: 0.25 (90% bootstrap 0.0-2.25; plateau 0.0-2.25). Nested picks: {2024: 1.0, 2025: 1.25, 2026: 1.75}. Nested gain vs 1.0: pooled -0.00025 (z -0.64, n 222), 2026 z -0.05, close games z +0.25 (n 165).

### Diagnostics (registered, never adoptable)

`brier_grid`: lineup_dnp_factor on the matchups (derived spread, derived corr_scale):

| Value | Brier | Median-game Brier | Objective (sum) | Log loss | Team below p10 | Team above p90 | Brier 2023-25 | Brier 2026 |
|---|---|---|---|---|---|---|---|---|
| 0.0 | 0.2278 | 0.2294 | 0.4572 | 0.6459 | 8.8% | 11.0% | 0.2274 | 0.2294 |
| 0.02 | 0.2280 | 0.2292 | 0.4572 | 0.6458 | 8.7% | 11.3% | 0.2268 | 0.2319 |
| 0.04 | 0.2280 | 0.2292 | 0.4572 | 0.6458 | 8.7% | 11.3% | 0.2269 | 0.2318 |
| 0.06 | 0.2281 | 0.2293 | 0.4573 | 0.6460 | 8.7% | 11.3% | 0.2270 | 0.2318 |
| 0.08 (today) | 0.2281 | 0.2293 | 0.4574 | 0.6461 | 8.7% | 11.3% | 0.2271 | 0.2319 |
| 0.1 | 0.2281 | 0.2293 | 0.4574 | 0.6461 | 8.7% | 11.3% | 0.2271 | 0.2318 |
| 0.15 | 0.2282 | 0.2293 | 0.4575 | 0.6463 | 8.7% | 11.3% | 0.2271 | 0.2320 |
| 0.25 | 0.2283 | 0.2294 | 0.4577 | 0.6465 | 8.7% | 11.3% | 0.2273 | 0.2319 |
| 0.5 | 0.2290 | 0.2295 | 0.4585 | 0.6479 | 7.8% | 12.3% | 0.2282 | 0.2320 |
| 1.0 | 0.2306 | 0.2305 | 0.4611 | 0.6509 | 6.8% | 12.7% | 0.2301 | 0.2324 |

`global_multiplier_matchups`: every position's derived spread x g:

| Value | Brier | Median-game Brier | Objective (sum) | Log loss | Team below p10 | Team above p90 | Brier 2023-25 | Brier 2026 |
|---|---|---|---|---|---|---|---|---|
| 0.7 | 0.2300 | 0.2309 | 0.4609 | 0.6512 | 14.3% | 24.8% | 0.2278 | 0.2377 |
| 0.8 | 0.2288 | 0.2297 | 0.4585 | 0.6475 | 12.0% | 20.0% | 0.2270 | 0.2349 |
| 0.9 | 0.2283 | 0.2293 | 0.4576 | 0.6463 | 10.0% | 15.5% | 0.2269 | 0.2331 |
| 1.0 (today) | 0.2283 | 0.2294 | 0.4577 | 0.6464 | 8.7% | 11.3% | 0.2272 | 0.2320 |
| 1.1 | 0.2285 | 0.2296 | 0.4581 | 0.6471 | 7.0% | 9.2% | 0.2277 | 0.2313 |
| 1.2 | 0.2289 | 0.2299 | 0.4588 | 0.6481 | 5.8% | 7.5% | 0.2283 | 0.2310 |
| 1.3 | 0.2293 | 0.2305 | 0.4599 | 0.6492 | 4.5% | 6.2% | 0.2289 | 0.2309 |

## B5. The set against today's values (the same draws)

`pre_pair_candidate` = the Part A set scored on the recalibrated rows (registered diagnostic).

| Setting | Brier | Median Brier | Log loss | Favourite won | Team below p10 | Team above p90 | Gain in Brier + median Brier vs today (SE), z | 2026 z | Close games z |
|---|---|---|---|---|---|---|---|---|---|
| control | 0.2283 | 0.2292 | 0.6467 | 58.7% | 8.3% | 10.7% | +0.00000 (0.00000), z +0.00 | +0.00 | +0.00 |
| candidate | 0.2283 | 0.2294 | 0.6464 | 58.0% | 8.7% | 11.3% | -0.00009 (0.00071), z -0.13 | -0.24 | -0.48 |
| spread_only | 0.2281 | 0.2293 | 0.6461 | 58.7% | 8.7% | 11.3% | +0.00016 (0.00039), z +0.42 | -0.32 | -0.29 |
| dnp_only | 0.2285 | 0.2293 | 0.6470 | 58.2% | 8.2% | 10.8% | -0.00021 (0.00050), z -0.42 | -0.13 | -0.33 |
| pre_pair_candidate | 0.2282 | 0.2292 | 0.6463 | 57.7% | 8.7% | 11.7% | +0.00011 (0.00059), z +0.19 | -0.20 | -0.22 |

By season (Brier / median Brier / log loss):

| Season | Matchups | Today | Candidate |
|---|---|---|---|
| 2023 | 78 | 0.2280 / 0.2307 / 0.6462 | 0.2274 / 0.2308 / 0.6449 |
| 2024 | 78 | 0.2121 / 0.2254 / 0.6094 | 0.2124 / 0.2258 / 0.6094 |
| 2025 | 78 | 0.2422 / 0.2374 / 0.6784 | 0.2419 / 0.2376 / 0.6780 |
| 2026 | 66 | 0.2317 / 0.2223 / 0.6537 | 0.2320 / 0.2223 / 0.6546 |

### Calibration tables, before and after

Today's values: favourite's chance against how often he won; chance to beat the median against how often.

| Favourite's chance | Games | Mean chance | Won | | Beat-median chance | Teams | Mean chance | Did |
|---|---|---|---|---|---|---|---|---|
| 50%-60% | 175 | 54.1% | 48.6% | | 0%-25% | 32 | 17.6% | 9.4% |
| 60%-70% | 86 | 64.5% | 69.8% | | 25%-45% | 151 | 37.8% | 39.7% |
| 70%-80% | 30 | 74.7% | 76.7% | | 45%-55% | 197 | 50.4% | 49.7% |
| 80%-100% | 9 | 88.0% | 88.9% | | 55%-75% | 209 | 61.9% | 62.2% |
| | | | | | 75%-100% | 11 | 77.9% | 81.8% |

Candidate: favourite's chance against how often he won; chance to beat the median against how often.

| Favourite's chance | Games | Mean chance | Won | | Beat-median chance | Teams | Mean chance | Did |
|---|---|---|---|---|---|---|---|---|
| 50%-60% | 173 | 54.3% | 46.8% | | 0%-25% | 32 | 16.7% | 9.4% |
| 60%-70% | 84 | 64.8% | 69.0% | | 25%-45% | 153 | 37.3% | 39.2% |
| 70%-80% | 33 | 74.9% | 78.8% | | 45%-55% | 191 | 50.4% | 50.8% |
| 80%-100% | 10 | 88.0% | 90.0% | | 55%-75% | 211 | 62.1% | 61.6% |
| | | | | | 75%-100% | 13 | 78.0% | 76.9% |

### The owner's 2026 win odds, week by week (roster 11; final lineups, pre-kickoff numbers)

| Week | Win chance today | Candidate | Beat median today | Candidate | Points for-against | Result | Beat median |
|---|---|---|---|---|---|---|---|
| 2 | 41% | 41% | 44% | 43% | 80.1-125.8 | L | no |
| 3 | 36% | 37% | 29% | 29% | 71.9-157.7 | L | no |
| 4 | 31% | 30% | 39% | 39% | 132.2-120.1 | W | yes |
| 5 | 41% | 40% | 44% | 44% | 140.7-127.8 | W | no |
| 6 | 53% | 51% | 43% | 41% | 128.5-110.8 | W | yes |
| 7 | 68% | 68% | 53% | 52% | 119.3-96.6 | W | no |
| 8 | 54% | 54% | 54% | 53% | 98.7-86.3 | W | no |
| 9 | 41% | 42% | 47% | 48% | 124.6-146.9 | L | yes |
| 10 | 55% | 56% | 28% | 28% | 134.9-101.0 | W | no |
| 11 | 60% | 61% | 58% | 58% | 91.5-124.4 | L | no |
| 12 | 51% | 51% | 56% | 56% | 149.3-115.2 | W | yes |
| Sum | 5.3 wins expected | 5.3 | | | | 7 wins | |

## B6. Registry (re-run)
| Idea | Variant | Primary | Result |
|---|---|---|---|
| sim_spread_pair | per_position_pinball | yes | QB .9, RB .975, WR .975, TE 1.0, K .95, DEF .975; sound path passes at every position |
| sim_spread_pair | coverage_error | no | recorded |
| sim_spread_pair | global_multiplier_matchups | no | see the diagnostics table |
| sim_lineup_dnp_factor_pair | sat_over_expected | yes | 0.235 → 0.23 (90% 0.11-0.35); nested 0.235 / 0.289 / 0.235 |
| sim_lineup_dnp_factor_pair | brier_grid | no | flat 0-0.10 (.4572-.4574), .4577 at 0.25, worse from 0.5 |
| sim_corr_scale_pair | matchup_brier | yes | plateau 0-2.25, centre 1.125, pick 1.0: no move |
| sim_corr_scale_pair | logloss | no | plateau 0-2.5: no support for a move |
| sim_tuned_set_pair | candidate_vs_today | yes | z -0.1 / 2026 -0.2 / close -0.5: sound path passes, no gain on the odds |
| sim_tuned_set_pair | pre_pair_candidate | no | z +0.2 / -0.2 / -0.2: the Part A set is level with the new one on the odds |

Re-run: as Part A with `--pair` on every `sim_tune.py` step.
