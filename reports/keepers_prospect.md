# Keepers: prospects (rookies and second-year players)

Built by `python scripts/keepers_fit.py prospect` (2026-11-30). Why: the carryover model is fitted on players with 4+ games and fantasy-relevant points, so a rookie with one game (De'Zhaun Stribling, 2026) got next season's points from one zero-point game.

Rows: RB/WR/TE in their first or second NFL season with at least one game, season s → Weeks 1–14 points in s+1 (1084 rows, 2020–2025 → 2021–2026). Features: points a game, share of games played, draft capital (log overall pick), rookie season, team points a game vs league average, last 4 games vs his season (role trend), opportunity share (targets + carries of the team's), season, opportunity share, last 4 games; WR adds dynasty rank within position (log), not in the dynasty ranks, team targets vacated by next season, same-position rookies drafted (top 100), changed teams (dynasty rank: the latest FantasyPros scrape on or before the season's last game, data/training/dyn_ranks.json.gz; the off-season context from next season's Week-1 rosters). Ridge on standardised features, data-policy weights on the target season.

## Held out (each target season predicted from earlier ones)

Keeper value is expected points above replacement, E[max(X − replacement, 0)], so the model is adopted on its error in that quantity (points above replacement). Raw-points error is shown too: the prospect model is a mean, worse on raw points (a skewed target with many zeros), but better at telling who will clear replacement, which is what a keeper is for.

| Pos | Rows | Above-replacement error: prospect | carryover | Raw points MAE: prospect | carryover | RMSE: prospect | carryover | Seasons won (above repl.) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| RB | 167 | 7.64 | 7.15 | 34.3 | 31.2 | 48.1 | 47.7 | 1 of 3 |
| WR | 242 | 4.11 | 5.46 | 28.1 | 27.7 | 37.9 | 41.2 | 3 of 3 |
| TE | 126 | 1.39 | 2.2 | 18.9 | 17.8 | 27.5 | 28.6 | 3 of 3 |
| all | 535 | 4.57 | 5.22 | 27.9 | 26.4 | 39.4 | 40.9 | 3 of 3 |

Adopted for: WR, TE (smaller above-replacement error pooled and in at least 2 of 3 held-out seasons). Elsewhere the carryover stays.

## Coefficients (all seasons)

| Pos | Intercept | points a game | share of games played | draft capital (log overall pick) | rookie season | team points a game vs league average | last 4 games vs his season (role trend) | opportunity share (targets + carries of the team's), season | opportunity share, last 4 games | dynasty rank within position (log) | not in the dynasty ranks | team targets vacated by next season | same-position rookies drafted (top 100) | changed teams | SD | n |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| RB | 106.58 | 3.59 | 1.52 | -21.19 | 0.84 | 1.05 | 0.35 | 83.26 | 59.94 |  |  |  |  |  | 43 | 287 |
| WR | 78.12 | 2.32 | 1.19 | -2.67 | -3.05 | 1.08 | 0.06 | 148.38 | 168.62 | -12.57 | -4.97 | 37.70 | -17.81 | -16.69 | 39 | 416 |
| TE | 30.55 | 3.03 | 0.87 | -6.74 | -0.52 | 0.17 | 0.70 | 185.29 | 198.05 |  |  |  |  |  | 25 | 212 |

Unknown extra inputs read the training mean: WR dyn_l 4.3548, dyn_na 0.2777, vac 0.2472, comp 0.2453, moved 0.0967.
