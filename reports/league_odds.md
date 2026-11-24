# League odds: playoffs, byes and the title

Built by `python scripts/league_backtest.py` (2026-11-24). Runtime: `scripts/league_sim.py` (standard library, seeded).

## Method

- Each remaining regular-season week, every team fields its best lineup from its current roster (byes from the nflverse schedule). Player means and variances come from the player distributions in `scripts/sim.py`; teammates and opponents in the same game add covariance. The team total is drawn as a normal with that mean and variance.
- Form: each team's projected strength moves part of the way (blend b) toward how it has actually scored so far, relative to the league. Rosters frozen at today can't see who manages actively.
- Each simulated season also draws one strength offset per team, N(0, τ²) points a week, shared by all its weeks: rosters change through injuries and waivers. τ = 48 and b = 0.5, chosen on 2023–2024 from τ in [0.0, 8.0, 16.0, 24.0, 48.0] and b in [0.0, 0.25, 0.5, 0.75, 1.0] (best mean skill over playoffs, bye and title), then scored on 2025.
- Head-to-head pairs from Sleeper's schedule; each week every team also plays the league median. Standings by wins (median wins included), then points for. Top 6 make the playoffs, top 2 get byes, re-seeded each round (the league's `playoff_seed_type`), Weeks 15–17.
- Backtest: for 2023, 2024 and 2025 and every "as of" week 1–14, rosters as they stood that week, results only from earlier weeks, projections only from rows known before that week (week 1: Sleeper's week-1 projections). 3,000 simulated seasons each. Outcomes from Sleeper's winners bracket.

## Brier skill against naive odds

Skill = 1 − Brier / naive Brier (naive: 6/12 playoffs, 2/12 bye, 1/12 title); ± one standard error. Each row is 36 team-seasons, and teams in one season aren't independent (exactly six make it), so the standard errors flatter the precision.

| As of | Playoffs | Bye | Title |
|---|---:|---:|---:|
| Week 1 | +5% ± 3% | -1% ± 3% | -0% ± 3% |
| Week 5 | +15% ± 7% | +10% ± 11% | +3% ± 4% |
| Week 10 | +38% ± 11% | +33% ± 18% | +8% ± 6% |
| All weeks 1–14, 2023–25 | +27% ± 3% | +21% ± 4% | +5% ± 2% |
| All weeks, 2025 only (τ, b not chosen on it) | +38% ± 4% | +18% ± 6% | +5% ± 2% |
| Projections only (τ 0, b 0), all weeks 2023–25 | +25% | +16% | +10% |
| Projections only, 2025 | +46% | +29% | +18% |

Plainly: the setting chosen on 2023–2024 (wide strength uncertainty, half-weight on form) did **not** hold up on 2025, where projections alone scored better on all three (playoffs +46% vs +38%, bye +29% vs +18%, title +18% vs +5%). Over all three seasons the two are close on playoffs and bye and projections alone are better on the title (+10% vs +5%). With three seasons no setting is clearly best; the protocol keeps the 2023–24 choice, and the grid will be re-run as 2026 finishes.

The league mate's tool reports +21% (playoffs), +10% (bye) and +8% (title) against the same kind of naive baseline; its sample and as-of weeks aren't stated, so the comparison is loose.

| As of week | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Playoff skill | +5% | +6% | +12% | +9% | +15% | +15% | +17% | +22% | +27% | +38% | +42% | +47% | +53% | +73% |
| Bye skill | -1% | -0% | -2% | +1% | +10% | +11% | +14% | +20% | +23% | +33% | +44% | +50% | +45% | +51% |
| Title skill | -0% | +7% | +10% | +9% | +3% | +2% | +2% | +4% | +6% | +8% | +6% | +5% | +4% | +2% |
| Projected wins, mean abs. error | 3.05 | 3.49 | 3.32 | 3.0 | 2.77 | 2.42 | 2.24 | 2.09 | 1.83 | 1.76 | 1.43 | 1.39 | 1.17 | 0.82 |

## Choosing τ and b (2023–2024 only; skill vs naive)

| τ / b | Playoffs | Bye | Title | Mean |
|---|---:|---:|---:|---:|
| 0/0 | +14.0% | +10.3% | +6.8% | +10.4% |
| 0/0.25 | +10.7% | +10.4% | +6.9% | +9.3% |
| 0/0.5 | +6.1% | +9.5% | +5.5% | +7.0% |
| 0/0.75 | +2.3% | +8.9% | +4.0% | +5.1% |
| 0/1 | -0.9% | +8.0% | +2.1% | +3.1% |
| 8/0 | +17.1% | +13.8% | +7.0% | +12.6% |
| 8/0.25 | +14.4% | +14.2% | +7.5% | +12.0% |
| 8/0.5 | +10.4% | +13.5% | +6.3% | +10.1% |
| 8/0.75 | +6.5% | +12.7% | +4.8% | +8.0% |
| 8/1 | +3.3% | +11.8% | +2.9% | +6.0% |
| 16/0 | +20.7% | +17.4% | +6.7% | +14.9% |
| 16/0.25 | +19.2% | +18.1% | +7.2% | +14.8% |
| 16/0.5 | +16.4% | +18.0% | +6.9% | +13.8% |
| 16/0.75 | +13.2% | +17.3% | +6.2% | +12.2% |
| 16/1 | +10.0% | +16.5% | +4.9% | +10.5% |
| 24/0 | +22.0% | +19.4% | +5.8% | +15.7% |
| 24/0.25 | +21.3% | +20.2% | +6.5% | +16.0% |
| 24/0.5 | +19.7% | +20.4% | +6.5% | +15.5% |
| 24/0.75 | +17.5% | +20.1% | +6.2% | +14.6% |
| 24/1 | +15.1% | +19.5% | +5.4% | +13.3% |
| 48/0 | +22.3% | +21.9% | +4.0% | +16.1% |
| 48/0.25 | +22.3% | +22.4% | +4.4% | +16.4% |
| 48/0.5 | +21.9% | +22.7% | +4.8% | +16.5% |
| 48/0.75 | +21.3% | +22.8% | +4.9% | +16.3% |
| 48/1 | +20.4% | +22.7% | +4.4% | +15.8% |

## Checks and caveats

- 2023: with every result known, our standings put 5 of Sleeper's 6 playoff teams in the bracket (ours: roster [2]; Sleeper's bracket: roster [11], with fewer wins: most likely a commissioner edit, as the 2025 bracket's t2_original field shows).
- 2024: with every result known, our standings put 6 of Sleeper's 6 playoff teams in the bracket.
- 2025: with every result known, our standings put 5 of Sleeper's 6 playoff teams in the bracket (ours: roster [5]; Sleeper's bracket: roster [3], with fewer wins: most likely a commissioner edit, as the 2025 bracket's t2_original field shows).
- Three seasons are 36 team-seasons: a title skill near zero cannot be told apart from a few points either way.
- Rosters are frozen at the as-of week: the simulation can't see future waiver pickups or trades, which τ only covers on average.
- Projections are in today's scoring; past outcomes are the league's own (2023–24 had a WR/TE flex and defensive return-yard points).
