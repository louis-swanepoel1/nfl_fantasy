# Floor, ceiling and win odds: method and calibration

Built by `python scripts/sim_fit.py all` (2026-11-24). Runtime: `scripts/sim.py` (standard library), parameters in `data/sim_params.json`.

## Method

- **Projection.** For every player-week since 2020 the board's own projection if he plays (the decision matrix with the chosen design, fitted walk-forward on rows before that week), its chance of playing (`p_play`, from the injury report) and what he scored (Sleeper stat lines, league scoring).
- **Player distribution.** Per position and projection level (e.g. WR 0–3, 3–6, … 19+), the empirical distribution of actual ÷ projection among players who played, kept as 100 quantiles and interpolated between levels. Weighted by the data policy (current season 50%, then 20/12/8/5/3/2%), fitted only on weeks before the one predicted. Not playing is a separate zero: `p_play`, capped by the learned chance that a player with no designation still sits. `player_range(pos, proj, p_play)` returns the 10th/50th/90th percentile and mean of that mixture.
- **Correlations.** Each healthy result becomes a normal score, z = Φ⁻¹(F(actual)), under its own point-in-time distribution. Pearson correlation of z for every pair of fantasy-relevant players (QB 10+, RB/WR/TE 5+ projected, all K and DEF) in the same game, by position pair and same team vs opponents. The sim uses a season-weighted estimate shrunk toward 0 by n/(n+100).
- **Simulation.** Gaussian copula: one correlated normal per player (Cholesky per NFL game; a non-PSD block is repaired by eigenvalue clipping), mapped through his own quantile function; an independent draw decides whether he plays. 20,000 weeks, seeded (`seed=7`), so the same board gives the same odds. Win % counts ties as half; beat-the-median compares with the median of all 12 teams' totals in the same simulated week.
- **Selection protocol.** Everything tunable was chosen on 2025 (weeks 2–14) and then run once on 2026 weeks 2–10, untouched.

## Correlations (normal scores, 2020–2025)

n = player pairs; SE ≈ (1 − r²)/√n, an underestimate because pairs within a game share players. Stability: the same correlation on 2020–2022 and 2023–2025, and 2026 to date (not used for the table's r).

| Pair | n | r | SE | 2020–22 | 2023–25 | 2026 (n) |
|---|---:|---:|---:|---:|---:|---:|
| DEF vs the QB it faces (`opp:QB-DEF`) | 2,824 | -0.55 | 0.013 | -0.53 | -0.57 | -0.60 (276) |
| DEF vs opposing K (`opp:K-DEF`) | 2,919 | -0.33 | 0.016 | -0.34 | -0.33 | -0.33 (259) |
| QB and his WR (`same:QB-WR`) | 8,041 | +0.27 | 0.010 | +0.26 | +0.28 | +0.23 (758) |
| QB and his TE (`same:QB-TE`) | 2,893 | +0.25 | 0.017 | +0.23 | +0.25 | +0.22 (300) |
| K and his own DEF (`same:K-DEF`) | 2,919 | +0.24 | 0.017 | +0.23 | +0.25 | +0.10 (259) |
| DEF vs opposing RB (`opp:RB-DEF`) | 5,154 | -0.22 | 0.013 | -0.21 | -0.23 | -0.19 (521) |
| DEF vs DEF, same game (`opp:DEF-DEF`) | 1,519 | -0.20 | 0.025 | -0.22 | -0.17 | -0.16 (146) |
| QB vs QB, same game (`opp:QB-QB`) | 1,314 | +0.18 | 0.027 | +0.24 | +0.13 | +0.19 (130) |
| TE and TE, same team (`same:TE-TE`) | 456 | +0.14 | 0.046 | +0.10 | +0.21 | +0.10 (37) |
| K vs K, same game (`opp:K-K`) | 1,402 | -0.13 | 0.026 | -0.11 | -0.16 | -0.05 (114) |
| DEF vs opposing WR (`opp:WR-DEF`) | 8,605 | -0.11 | 0.011 | -0.09 | -0.13 | -0.09 (803) |
| QB and opposing TE (`opp:QB-TE`) | 2,904 | +0.11 | 0.018 | +0.08 | +0.13 | +0.14 (302) |
| TE and his own DEF (`same:TE-DEF`) | 3,127 | -0.10 | 0.018 | -0.10 | -0.09 | -0.14 (317) |
| QB and opposing K (`opp:QB-K`) | 2,719 | -0.09 | 0.019 | -0.09 | -0.10 | -0.02 (247) |
| QB and opposing WR (`opp:QB-WR`) | 8,003 | +0.09 | 0.011 | +0.12 | +0.07 | +0.05 (758) |
| QB and his K (`same:QB-K`) | 2,714 | +0.09 | 0.019 | +0.08 | +0.10 | +0.09 (245) |
| RB and his K (`same:RB-K`) | 4,956 | +0.09 | 0.014 | +0.08 | +0.10 | +0.07 (457) |
| RB and RB, same team (`same:RB-RB`) | 2,273 | -0.09 | 0.021 | -0.10 | -0.07 | -0.03 (244) |
| QB and his RB (`same:QB-RB`) | 4,792 | +0.07 | 0.014 | +0.06 | +0.08 | +0.02 (493) |
| DEF vs opposing TE (`opp:TE-DEF`) | 3,127 | -0.07 | 0.018 | -0.07 | -0.07 | -0.12 (317) |
| RB and opposing K (`opp:RB-K`) | 4,954 | -0.07 | 0.014 | -0.06 | -0.07 | +0.01 (459) |
| WR and his own DEF (`same:WR-DEF`) | 8,605 | -0.06 | 0.011 | -0.07 | -0.05 | -0.04 (803) |
| RB vs RB, same game (`opp:RB-RB`) | 4,389 | -0.05 | 0.015 | -0.06 | -0.04 | -0.14 (465) |
| TE vs TE, same game (`opp:TE-TE`) | 1,616 | +0.05 | 0.025 | +0.04 | +0.05 | +0.04 (175) |
| WR and his K (`same:WR-K`) | 8,276 | +0.04 | 0.011 | +0.04 | +0.04 | +0.02 (715) |
| RB and his own DEF (`same:RB-DEF`) | 5,154 | +0.04 | 0.014 | +0.04 | +0.03 | +0.03 (521) |
| WR vs WR, same game (`opp:WR-WR`) | 12,254 | +0.03 | 0.009 | +0.04 | +0.03 | +0.01 (1107) |
| WR and opposing TE (`opp:WR-TE`) | 8,862 | +0.03 | 0.011 | +0.04 | +0.03 | -0.02 (863) |
| QB and his own DEF (`same:QB-DEF`) | 2,824 | -0.03 | 0.019 | -0.03 | -0.02 | -0.05 (276) |
| TE and opposing K (`opp:TE-K`) | 2,999 | -0.03 | 0.018 | -0.01 | -0.04 | +0.09 (278) |
| WR and opposing K (`opp:WR-K`) | 8,271 | +0.03 | 0.011 | +0.04 | +0.01 | +0.01 (710) |
| RB and WR, same team (`same:RB-WR`) | 14,598 | -0.02 | 0.008 | -0.02 | -0.02 | -0.07 (1424) |
| QB and opposing RB (`opp:QB-RB`) | 4,780 | +0.02 | 0.014 | +0.01 | +0.03 | +0.02 (493) |
| RB and opposing WR (`opp:RB-WR`) | 14,609 | +0.02 | 0.008 | +0.02 | +0.02 | +0.02 (1432) |
| RB and TE, same team (`same:RB-TE`) | 5,342 | -0.02 | 0.014 | -0.04 | -0.00 | -0.02 (567) |
| RB and opposing TE (`opp:RB-TE`) | 5,307 | +0.01 | 0.014 | +0.03 | -0.00 | +0.06 (569) |
| TE and his K (`same:TE-K`) | 3,014 | +0.01 | 0.018 | +0.01 | +0.02 | +0.04 (286) |
| WR and WR, same team (`same:WR-WR`) | 8,688 | -0.01 | 0.011 | -0.02 | -0.01 | -0.01 (808) |
| WR and TE, same team (`same:WR-TE`) | 8,772 | -0.01 | 0.011 | -0.01 | -0.01 | +0.00 (842) |

Stable: 38 of 39 pair types differ between 2020–22 and 2023–25 by less than two standard errors; the exceptions are QB and opposing WR. Pairs with fewer than 30 games (two QBs or two kickers on one team) are left out.

## Tuned on 2025

- **Spread** (scales each distribution around its median), chosen per position so 10% fall below p10 and 10% above p90 on 2025: QB 1, RB 1, WR 1, TE 0.9, K 1, DEF 1.1. Grid [0.8, 0.9, 1.0, 1.1, 1.2]; 1.0 = the fitted distribution as is.
- **Starters who sit.** Of 2025 league starters, 3 did not play against 38.6 expected from `p_play`: managers bench players ruled out before their game. In matchups only 0.08× the chance of a zero reaches a final lineup (player ranges on roster cards keep the full chance).
- **Correlation scale**: 1 (grid [0.0, 0.5, 1.0, 1.5]; another scale had to beat 1.0 by 0.002 Brier).

| Correlation scale | Brier | Log loss | Favourite won |
|---:|---:|---:|---:|
| 0.0 | 0.2360 | 0.6648 | 61.5% |
| 0.5 | 0.2360 | 0.6648 | 61.5% |
| 1.0 | 0.2355 | 0.6639 | 62.8% |
| 1.5 | 0.2353 | 0.6635 | 62.8% |

Without the starters-who-sit factor: Brier 0.2362. 2025 matchups: 78.

## Player ranges: coverage

Share of results below the 10th and above the 90th percentile (target 10% each, 20% outside). Fantasy-relevant players (QB 10+, RB/WR/TE 5+, all K and DEF) with any chance of playing; a non-playing player scores 0.

| Position | 2026 n | Below p10 | Above p90 | Outside | 2026 with spread 1.0 (below / above) | 2025 (selection) |
|---|---:|---:|---:|---:|---:|---:|
| QB | 254 | 6.7% | 12.2% | 18.9% | 6.7% / 12.2% | 8.9% / 11.9% |
| RB | 480 | 9.2% | 11.3% | 20.5% | 9.2% / 11.3% | 9.6% / 9.6% |
| WR | 739 | 6.8% | 9.5% | 16.3% | 6.8% / 9.5% | 8.6% / 9.2% |
| TE | 289 | 13.5% | 10.7% | 24.2% | 11.1% / 8.0% | 10.2% / 12.0% |
| K | 246 | 10.6% | 11.8% | 22.4% | 10.6% / 11.8% | 10.1% / 9.1% |
| DEF | 268 | 7.1% | 7.8% | 14.9% | 10.4% / 8.2% | 7.6% / 11.5% |
| all | 2,276 | 8.6% | 10.4% | 19.0% | 8.7% / 10.1% | 9.1% / 10.2% |

## Matchup win odds: 2026 weeks 2–10 (untouched)

Every league matchup (54), each team's final starters, projections as the board would have had them before kickoff. 10 of 971 starters had no matrix row and used Sleeper's projection. Team totals are league scoring of Sleeper's stat lines (108 of 108 team-weeks match the league's own score to 0.05).

| Model | Brier | vs coin flip (0.25) | Log loss | Favourite won | Team totals below p10 / above p90 |
|---|---:|---:|---:|---:|---:|
| Simulation (chosen) | 0.2307 | -0.0193 ± 0.0189 | 0.6556 | 59.3% | 4.6% / 9.3% |
| Players independent (no correlations) | 0.2300 | -0.0200 | 0.6539 | 58.3% | 4.6% / 10.2% |
| Without the starters-who-sit factor | 0.2291 | -0.0209 | 0.6501 | 63.0% | 4.6% / 11.1% |
| Coin flip | 0.2500 | 0 | 0.6931 | – | – |

Plainly: the odds beat a coin flip by 0.019 Brier, about one standard error, so with 54 matchups the edge is real-looking but not proven. Neither the correlations nor the starters-who-sit factor measurably changes win odds (differences of +0.0007 and +0.0016, far inside the noise; both were fixed on 2025 before 2026 was scored). Correlations matter for the spread of a team's total and for stacks, not for which of two average lineups is favoured.

± is one standard error of the Brier difference over 54 matchups. Beat-the-median odds: Brier 0.2238 over 108 team-weeks (coin flip 0.25). Team totals: 4.6% below the team's p10 and 9.3% above its p90 (108 team-weeks).

For reference, 2025 (used for choosing): Brier 0.2355, favourite won 62.8%, team totals 10.9% below p10 / 12.2% above p90.

## Compared with the league mate's tool

| | League mate | Ours (2020–2025, n) |
|---|---:|---:|
| DEF vs the QB it faces | −0.35 | -0.55 (2,824) |
| DEF vs opposing RB/WR/TE | −0.12 | -0.14 (16,886) |
| QB and his WR / TE / RB | not stated | +0.27 / +0.25 / +0.07 |
| RB and RB, same team | not stated | -0.09 |
| QB vs QB, same game | not stated | +0.18 |
| Skill vs skill, opponents | not stated | +0.02 (47,037) |
| Results outside the 10–90 range | “should be ~20%” | 19.0% on 2026 (untouched) |
| Simulated weeks | 20,000 | 20,000, seeded |

Differences in approach: ranges here come from the observed distribution of results at each projection level (skewed: a WR's ceiling sits further above his projection than his floor sits below), not a fitted normal; every correlation is split by position pair and side of the ball and reported with its sample size and stability; not playing is a separate zero tied to the injury report; and both the ranges and the win odds are scored on games the parameters never saw.

## Caveats

- League matchups are few (54 in the confirmation weeks), so a Brier difference smaller than about 0.038 (two standard errors) is within noise.
- Final starters are used for every team. Managers set them after inactives, so starters sit less than `p_play` implies; the factor above corrects the average, not who gets swapped in (a bench player usually scores less).
- In the backtest Sleeper's projection (a matrix factor) is its last snapshot, which can already know who is inactive; live boards built days earlier carry more uncertainty than the backtest shows.
- 2025 league outcomes are rescored with today's settings (2025 also gave defenses return-yard points).
- Kickers have no injury model (`p_play` is always 1), so their learned chance of sitting includes released and injured kickers.
