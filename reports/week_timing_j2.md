# Week timing J2 built (8 Dec 2026): model, sim and the build order on the one clock

Job J2 of `reports/week_timing_audit.md`. Files: `scripts/model.py`, `scripts/sim.py`, `scripts/build_board.py` (`board_with_clock` only), new `tests/test_timing_model.py` (in `OFFLINE_TESTS`), new `scripts/dev/timing_audit/game_left_forms.py`, and two tests whose "half played" instant moved (`test_sim`, `test_switch_board`, `test_sub_slot_value`).

## 1. One clock in model.py
- **Rule:** `model.GAME_LENGTH` (3 h 30) is gone. Played rows use `gameclock` through a new helper, `model.lock_played(players, live_pts, now)`: `locked` from kickoff (`GC.kicked_off`) and `game_state = GC.state(ko, now)`. The matchup odds' `done_teams` and the league odds' `played_teams` use `GC.game_over`, and `started_teams` uses `GC.state == LIVE`.
- **What changes, and when:**
  - From kickoff + 3 h 30 to kickoff + 4 h, a row's `game_state` is `"live"` where it was `"final"`. The page's "Final" chip, and its count of finished starters (`game_state === "final"`), therefore arrive 30 minutes later.
  - A team in that window is in `started_teams` with a share left of 0, not in `played_teams`. Its points are the same: points so far, nothing to come.
  - `league_sim.live_dist` needs at least one finished team. Before the first window's games reach 4 h (Thursday night aside), the season odds now wait 30 minutes longer before drawing the week from what has been scored.
  - Nothing changes at kickoff (`>=` as before).

## 2. sim.py: the share of a game left
`GAME_HOURS` (3.5) is now `PROGRESS_HOURS = 37/12` (3 h 05, the median game measured in J1).
- `game_left` is still linear: 1 at kickoff, 0 at 3 h 05. It measures progress through the game. Whether a game is "final" is still decided by `gameclock` (4 h), through `game_state` and `done_teams`.
- **Evidence:** `scripts/dev/timing_audit/game_left_forms.py` on nflverse play-by-play for 2024–26: 757 finished games and 13,423 player-games (PPR offense plus K, 4+ games, a leave-one-out season mean of 3+ points used as the projection).
  - The estimate tested is the one `sim.board_player` builds: points so far + left × projection, taken every 5 minutes from kickoff to 4 h.
  - z values are paired and clustered by game.

| Left reaches 0 at | Point MAE | vs 3 h 30 (z) | Predicted ÷ actual points still to come | Same, at 1 h / 2 h / 2 h 30 / 3 h | Below the 10th pct | Above the 90th pct | Quantile score | vs 3 h 30 (z) |
|---|---|---|---|---|---|---|---|---|
| 3 h 00 | 2.536 | −8.7% (−37.6) | 0.958 | 1.01 / 0.87 / 0.77 / 0.00 | 0.051 | 0.052 | 1.210 | −9.6% (−53.6) |
| **3 h 05** | **2.562** | **−7.7% (−40.6)** | **0.984** | **1.03 / 0.92 / 0.88 / 0.51** | **0.056** | **0.044** | **1.226** | **−8.4% (−58.1)** |
| 3 h 15 | 2.633 | −5.2% (−47.0) | 1.036 | 1.05 / 1.00 / 1.07 / 1.45 | 0.067 | 0.032 | 1.266 | −5.4% (−67.6) |
| 3 h 30 (old) | 2.778 | 0 | 1.114 | 1.09 / 1.12 / 1.33 / 2.69 | 0.084 | 0.020 | 1.339 | 0 |
| 3 h 45 | 2.957 | +6.5% (+66.6) | 1.191 | 1.12 / 1.22 / 1.55 / 3.76 | 0.101 | 0.014 | 1.423 | +6.3% (+100.8) |
| 4 h 00 | 3.163 | +13.9% (+76.4) | 1.269 | 1.14 / 1.30 / 1.74 / 4.71 | 0.119 | 0.010 | 1.513 | +13.0% (+117.6) |

- **Decision: 3 h 05.** The 3 h 30 form overstated the points still to come by 11% overall, and by 2.7× at 3 h. Swapping in 4 h would make that worse (+14% error).
  - 3 h 05 is close to unbiased overall (0.98), and it is the measured median length.
  - 3 h 00 scores about 1% better on error, but it understates the points to come (0.96, and 0.77 at 2 h 30), and it would be a fitted constant rather than a measured one.
- **How I checked that matchup-odds calibration is not worse:**
  - The odds take a live player's range as points so far + left × his fitted quantile table (`sim._sim_input`). I scored that range on the same rows with the real `data/sim_params.json` marginals.
  - Its tails go from 8.4% below / 2.0% above to 5.6% below / 4.4% above (10% each would be calibrated), and the quantile score improves 8.4% (z −58).
  - The odds are built from these ranges, so their calibration in live games can only improve.
  - Not done: a full replay of win odds against matchup outcomes. There are no stored live boards with outcomes.

## 3. The clock is on the board before the suggestions
- `model.build_board` writes `board["clock"] = GC.board_clock(inp.schedule, inp.season, week, now_)` just before the suggestions hook. This is the one place it is computed.
- `build_board.board_with_clock` now only calls `build_board`. Its name is kept for its callers.
- `generated_at` is now `iso(now_)`, so `clock.built == generated_at` holds on live builds as well (it was two reads of the wall clock).
- `board.clock` has the same shape as before.
- **What changes, and when:** from the last game's kickoff + 4 h, the matchup item says `over` ("Won Week N vs X" or "Week N vs X is over"), and its `expires_utc` is filled in.

## 4. Opponent kickoffs
- The board had no rows for the opponent's players at all, so there was no team to read.
- `sim.matchup_block` now adds `matchup.opponent_starters: [{id, pos, team}]`: his Sleeper starters, with each one's nflverse team (null if unknown). `public_board` maps the team codes as it does `clock.kickoffs`.
- `model.py` is unchanged for this.
- **Change still needed in `suggestions.py` (for the chief of staff).** In `matchup_state`, after `started = any(...)`, add:
  ```python
  kmap = (b.get("clock") or {}).get("kickoffs") or {}
  started = started or any(now and GC.kicked_off(_ts(kmap.get(r.get("team"))), now) for r in m.get("opponent_starters") or [])
  ```
  "Live" would then start at the first kickoff on either side.

## 5. D10
- **Choice: stop publishing.** `lock_played` drops `qb_matchup` and `def_card` from a played row.
- Nothing else reads them on my players' rows: only the page's `playerDetail`, plus `smoke.mjs`, which reads a static fixture.
- Waivers' `def_card` (J3/J4) is untouched.
- The page job needs no change for D10.

## 6. league_sim.py
Confirmed: it has no clock and no constant. It takes `played_teams`/`started_teams` from `model.py`, which now come from `gameclock`. Unchanged.

## Tests
`tests/test_timing_model.py` has 8 tests on fixture builds and synthetic rows:
- `game_state` at kickoff − 1 s, kickoff, 3 h 30, 4 h − 1 s and 4 h;
- `lock_played`, including D10;
- `known_pts` at 1 h, 3 h 04, 3 h 05, 3 h 30 and 4 h − 1 s;
- the `done`/`played`/`started` team sets at the same boundaries;
- the matchup item reaching `over` at the last game + 4 h, and not 1 s before;
- the suggestions hook seeing `board.clock`;
- the opponent starters timed by the clock;
- no constant left in `model`, `sim` or `league_sim`.

`test_sim` also covers `game_left` at 3 h 04 and 3 h 05.

Deliberately broken, then restored, with `__pycache__` cleared; each one fails:

| Break | Failures |
|---|---|
| final at 3 h 30 | 3 |
| kicked off with `<` instead of `>=` | 2 |
| `PROGRESS_HOURS` back to 3.5 | 4 |
| clock written after the suggestions | 2 |
| `opponent_starters` removed | 1 |
| D10 pop removed | 1 |
| `done` at 3 h 30 | 2 |
| `played` at 3 h 30 | 2 |
| `started` at 3 h 30 | 2 |
| `generated_at` ≠ `clock.built` | 1 |

**Gate:** `python3 scripts/dev/gate.py --no-numpy` passes: 2,587 tests, 67 skipped. No data files were rewritten.

## Left for the page job (J8)
- "Final" now comes at 4 h: the page should use `board.clock.game_length_h`.
- Time the opponent's starters with `matchup.opponent_starters` and `clock.kickoffs`.
- `scripts/dev/timing_audit/scan.py` still uses 3.5 h for its own scan. It is an audit tool, not changed here.
