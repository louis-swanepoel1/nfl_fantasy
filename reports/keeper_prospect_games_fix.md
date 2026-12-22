# Keeper prospect model: games played (21 Dec 2026)

Two fixes to how the live prospect model (young RB/WR/TE keepers, `keepers.prospect_features`) reads games
played. Found on the owner's question about Pat Bryant's 3% chance to be worth keeping.

## Cause
- `keepers_fit.prospect_rows` fits the model on each season's **raw game count** (the row's `games`
  overwrites the feature). Live fed **games ÷ 17**, so the per-game coefficient (WR about 1.19 points a
  game played) was applied to a share: every live prospect read about 1.19 × (games − games/17) low
  (commit d2cf296).
- Training counts games over a **full season**; live counts **games so far**. At Week 14 a prospect who
  played every game read 13 games, not 17: about 4 games, ~4.7 WR points, low.

## Fix
- `keepers.season_games(games, team_games)`: min(17, 17 × games ÷ team games), team games = his team's
  regular-season games with a final score through the weeks `season_points` reads (`keepers.team_games`,
  nflverse games.csv, weeks 1..build week − 1; a bye counts no game). Set once a build through
  `set_prospect_inputs(..., team_games)`; `player_value` passes his team's count to `prospect_features`.
  Missed games still show (9 of 14 → 10.9). 17 team games or team unknown: the raw count. Params unchanged.
- Season over (review, 21 Dec 2026): the build then serves Week 18 and reads Weeks 1–17 (16 team games), so the
  count is scaled by 17/16, which matches training's full season (Weeks 1–18, 17 games; live never reads Week 18).
  Training's pre-2021 rows are 16-game seasons; live always scales to 17 (small, accepted).
- Owner's decision, 21 Dec 2026: "Count games to date fairly".
- Tests (`tests/test_keepers.py`): the count, the scaling (9/14 → 10.9; 17 team games = raw count;
  through `player_value`), `team_games` counting; dropping the scaling fails.

## Effect (2026, p_worth = chance he's worth his keeper round)
Bryant (DEN, second season, round 7; same inputs as the diagnosis):

| Cut | Share (before d2cf296) | Count (d2cf296) | Count scaled (this fix) |
|---|---|---|---|
| Weeks 1–14 (9 of 13 DEN games) | 2.8% | 4.9% | 5.8% (proj 91.9 → 95.2) |
| With Week 15 (10 of 14) | | 7.5% | 8.5% (proj 100.5 → 103.1) |

Other prospect WRs, Weeks 1–14 (every team 13 games), count → scaled:

| Player | Games | Proj | p_worth |
|---|---|---|---|
| Tetairoa McMillan | 13 | 145.9 → 150.6 | 39.1% → 43.8% |
| Luther Burden III | 13 | 128.2 → 133.0 | 23.3% → 27.2% (crosses the 25% possible-keeper cut) |
| Carnell Tate | 11 | 135.5 → 139.5 | 29.4% → 33.0% |
| Emeka Egbuka | 11 | 111.0 → 115.0 | 12.1% → 14.3% |

Bryant stays low: his dynasty rank (WR50–57), missed games and low share before Week 11 outweigh his
recent role. The veteran (carryover) model would give him about 34%.

## Review (21 Dec 2026)
- Training's `games` is the raw count over Weeks 1–17 (2020) or 1–18 (2021+): 0–16 / 0–17; `min(games, 17)` and
  the scaling match it. Every other prospect input reads the same function or unit live and in training
  (ppg and last-4 raw points a game, the trend gate on the raw count, opportunity shares over his games,
  team scoring vs the league average, log draft pick, dynasty log rank): no other unit mismatch.
- Known limits, not fixed: a traded player's denominator is his current team's games (±1 game from byes);
  a player with no team reads the raw count; if games.csv lags Sleeper's stat lines by a game the ratio can
  read up to about one game high (capped at 17). `team_offense` reads every scored game of the season, so a
  `--replay` build sees later weeks' team scoring (older, outside these commits); `team_games` is bounded.
- Owner's board (roster 11, Weeks 1–15, approximate rounds): Warren p_worth 8.1% → 17.2%, Bryant 3.7% → 7.1%,
  Douglas 1.8% → 4.1%; none crosses the 25% possible-keeper cut, so no drop candidate changes on that flag.
