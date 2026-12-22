# Season rollover and Get a pick reopening (build, 22 Dec 2026)

Backlog O1 (D1, D2, D5, D6). Owner: "Start both". Branch `claude/season-rollover`. Built and tested on
synthetic leagues; it switches on by itself only when Sleeper marks the league complete. Built, not merged.

## How off-season mode is detected (D1)
- `season_state.detect(league, successor)`: config.json's league `status == "complete"` → off-season; any
  other status (pre_draft, drafting, in_season) → None, and nothing in the build or page changes.
- The renewal: `keepers.successor_league` (already there) looks through the owner's leagues for season + 1
  (`/user/{id}/leagues/nfl/{season+1}`, cached a day) for one whose `previous_league_id` is ours. `detect`
  accepts it only if it links back to our league id.
- `config_switch_ready(schedule, next_season)`: true once nflverse has a scored game of next season. Only
  then does a build warning ask to set config.json's league_id to the renewed league's id. No season or
  setting is hard-coded.

## What the off-season build does
- `build_board.offseason` (called in `gather` where the old renewal warning was): sets `inputs.season_state`.
  With a readable renewal, `season_state.renewed_inputs` fetches the renewed league's rosters, traded picks
  and draft rounds, and `apply_renewal` puts them on the inputs **in the finished league's roster ids**
  (`roster_map`: same owner, else same roster id; sorted, so the same answer every run). Traded picks are
  remapped the same way, so `keepers.picks_owned` reads next season's picks from the new league. Keeper costs
  still come from the finished season's draft and keeps (unchanged rule). If the renewal can't be read, the
  old "Sleeper has opened the 2027 league" warning stays.
- `season_state.finish` (via `board_with_clock`, so every team's board): `board.season_state` (headline
  "Season over. Keepers are open.", lead views keepers, trades), `suggestions` emptied, `waivers` replaced by
  `{"season_over": ...}` (no bids), `start_sit` and `future` dropped. In season `finish` returns the board
  untouched.
- Page (`index.html`, `offSeason`): with `board.season_state`, This week, Waivers and Start/Sit show one
  card with the headline and Keepers / Trades buttons (44px `.btn`), and the default view is Keepers. Without
  it, nothing changes.

## Get a pick reopens (D2)
- `trades.collect` marks `u.offseason` and sets FAAB's worth to 0; `trades.build` closes in-season offers
  (even in a league with no deadline) and runs `pick_hunts(..., keeper=True)`.
- `trades.keeper_pick_options`: for each holder, the best pick swap (one or two of my picks) and the best
  player of mine, each on `KEEPER_BASIS` (`League.next_value` on both sides: picks at chart value plus the
  best two keepers the picks allow; FAAB 0, rest of season 0), fair by `trade_tools.fair` and costing them
  nothing. Same offer shape as in season. `KP.mark_holders` still runs: a pick a team needs for a keeper
  is "needs it for X", ranked last, and the head says when no team can spare one. Notes lead with
  `KEEPER_BASIS`. The keeper market (`keeper_market`) was already on next-season terms; unchanged.

## D5 and D6
- D5: `season_state.set_offseason_prospects` calls `keepers.set_prospect_offseason` in off-season builds
  once the draft inputs (`keepers.draft_by_sleeper`) hold next season's rookies (the NFL draft is done, so
  free agency and teams are set). next_team = Sleeper's player teams by gsis id; drafted = next season's
  rookies in the top `ROOKIE_COMP_PICK`, exp(−pick/64) each (the training rule). Before that the model reads
  the fill, as today. The dynasty-rank page date rule is unchanged.
- D6: `keepers_fit.set_window()` reads config.json's league and Sleeper's state: a complete season counts
  its whole regular season (`season_state.regular_last_week`), one under way the weeks before Sleeper's
  week. `league_ids()` walks `previous_league_id` instead of adding 2026; held-out seasons, replacement
  weights, cache ages and report years follow the fitted season. Not run here (needs numpy and the cache).

## Tests (`tests/test_season_rollover.py`, 19, in OFFLINE_TESTS)
- (a) in season: inputs, warnings and board identical; Sleeper not asked about next season.
- (b) complete, no renewal: off-season on the finished league; board stripped of advice; keepers/trades kept.
- (c) renewed pre_draft league with traded 2027 picks: rosters (new roster id mapped by owner), my roster
  players, traded picks remapped and read by `picks_owned`; unreadable renewal keeps the warning; the
  config-switch warning; roster map same in any order.
- Get a pick off-season: options only pick swaps or players, no FAAB, ros 0, fair; no in-season ideas
  even with no deadline; a needed pick stays last and "needs it for"; in season after the deadline unchanged;
  same answer twice.
- D5: waits for the rookie class; wired with next teams and rookie weights; the real setter fills vac/comp.
- fit_window cases (complete, 2020, under way, clipped).
- Mutations (each made by hand, each failed a test): ignoring the status, no keeper options, no pick
  remap, suggestions kept, in-season offers left open, no rookie gate, needed picks for sale.

## Checks
- `scripts/dev/gate.py`: 3,428 tests, all passing once the Start/Sit/Future drop was restored (one
  failure in the first run, fixed).
- Local build of today's board (`build_board.py --others-budget 0`, Week 16, in season) on this branch and
  on main's code, same cache: 12 differences, all build times, fetch times and Sleeper's live trending-add
  counts (13 minutes apart). No `season_state` key; the in-season path is unchanged.
  `data/trade_values_history.json` and `reports/challenger_log.json` reverted, not committed.

## Open for the owner
- Keeper deadline and draft day for 2027 (sets when the off-season view matters most).
