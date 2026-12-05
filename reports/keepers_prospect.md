# Keepers: prospects (rookies and second-year players)

Built by `python scripts/keepers_fit.py prospect` (2026-12-04). Why: the carryover model is fitted on players with 4+ games and fantasy-relevant points, so a rookie with one game (De'Zhaun Stribling, 2026) got next season's points from one zero-point game.

Rows: RB/WR/TE in their first or second NFL season with at least one game, season s → Weeks 1–14 points in s+1 (1084 rows, 2020–2025 → 2021–2026). Features: points a game, share of games played, draft capital (log overall pick), rookie season, team points a game vs league average, last 4 games vs his season (role trend), opportunity share (targets + carries of the team's), season, opportunity share, last 4 games; WR adds team targets vacated by next season, same-position rookies drafted (top 100), changed teams (the off-season context from next season's Week-1 rosters; no expert or dynasty rank, owner 5 Dec 2026). Ridge on standardised features, data-policy weights on the target season.

## Held out (each target season predicted from earlier ones)

Keeper value is expected points above replacement, E[max(X − replacement, 0)], so the model is adopted on its error in that quantity (points above replacement). Raw-points error is shown too: the prospect model is a mean, worse on raw points (a skewed target with many zeros), but better at telling who will clear replacement, which is what a keeper is for.

| Pos | Rows | Above-replacement error: prospect | carryover | Raw points MAE: prospect | carryover | RMSE: prospect | carryover | Seasons won (above repl.) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| RB | 167 | 7.64 | 7.15 | 34.3 | 31.2 | 48.1 | 47.7 | 1 of 3 |
| WR | 242 | 4.29 | 5.46 | 28.4 | 27.7 | 38.4 | 41.2 | 3 of 3 |
| TE | 126 | 1.39 | 2.2 | 18.9 | 17.8 | 27.5 | 28.6 | 3 of 3 |
| all | 535 | 4.65 | 5.22 | 28.0 | 26.4 | 39.6 | 40.9 | 3 of 3 |

Adopted for: WR, TE (smaller above-replacement error pooled and in at least 2 of 3 held-out seasons). Elsewhere the carryover stays.

## Coefficients (all seasons)

| Pos | Intercept | points a game | share of games played | draft capital (log overall pick) | rookie season | team points a game vs league average | last 4 games vs his season (role trend) | opportunity share (targets + carries of the team's), season | opportunity share, last 4 games | team targets vacated by next season | same-position rookies drafted (top 100) | changed teams | SD | n |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| RB | 106.56 | 3.59 | 1.52 | -21.19 | 0.84 | 1.05 | 0.35 | 83.29 | 59.95 |  |  |  | 43 | 287 |
| WR | 28.37 | 2.85 | 1.33 | -5.89 | -2.15 | 1.16 | -0.17 | 194.96 | 200.66 | 37.36 | -18.71 | -16.97 | 40 | 416 |
| TE | 30.55 | 3.03 | 0.87 | -6.74 | -0.52 | 0.17 | 0.70 | 185.29 | 198.05 |  |  |  | 25 | 212 |

Unknown extra inputs read the training mean: WR vac 0.2472, comp 0.2453, moved 0.0967.
