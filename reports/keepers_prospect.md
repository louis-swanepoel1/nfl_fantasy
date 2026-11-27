# Keepers: prospects (rookies and second-year players)

Built by `python scripts/keepers_fit.py prospect` (2026-11-27). Why: the carryover model is fitted on players with 4+ games and fantasy-relevant points, so a rookie with one game (De'Zhaun Stribling, 2026) got next season's points from one zero-point game.

Rows: RB/WR/TE in their first or second NFL season with at least one game, season s → Weeks 1–14 points in s+1 (1084 rows, 2020–2025 → 2021–2026). Features: points a game, share of games played, draft capital (log overall pick), rookie season, team points a game vs league average, last 4 games vs his season (role trend). Ridge on standardised features, data-policy weights on the target season.

## Held out (each target season predicted from earlier ones)

Keeper value is expected points above replacement, E[max(X − replacement, 0)], so the model is adopted on its error in that quantity (points above replacement). Raw-points error is shown too: the prospect model is a mean, worse on raw points (a skewed target with many zeros), but better at telling who will clear replacement, which is what a keeper is for.

| Pos | Rows | Above-replacement error: prospect | carryover | Raw points MAE: prospect | carryover | RMSE: prospect | carryover | Seasons won (above repl.) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| RB | 167 | 7.56 | 7.15 | 35.0 | 31.2 | 48.4 | 47.7 | 1 of 3 |
| WR | 242 | 4.55 | 5.46 | 30.8 | 27.7 | 41.0 | 41.2 | 2 of 3 |
| TE | 126 | 1.42 | 2.2 | 19.5 | 17.8 | 28.1 | 28.6 | 3 of 3 |
| all | 535 | 4.75 | 5.22 | 29.4 | 26.4 | 40.9 | 40.9 | 3 of 3 |

Adopted for: WR, TE (smaller above-replacement error pooled and in at least 2 of 3 held-out seasons). Elsewhere the carryover stays.

## Coefficients (all seasons)

| Pos | Intercept | points a game | share of games played | draft capital (log overall pick) | rookie season | team points a game vs league average | last 4 games vs his season (role trend) | SD | n |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| RB | 133.14 | 5.03 | 1.82 | -24.99 | -0.39 | 0.88 | 0.87 | 43 | 287 |
| WR | 61.48 | 4.99 | 1.69 | -10.80 | -1.22 | 0.69 | 0.63 | 43 | 416 |
| TE | 56.50 | 5.11 | 1.09 | -10.85 | -0.23 | 0.02 | 1.37 | 25 | 212 |
