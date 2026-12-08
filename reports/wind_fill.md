# Wind data hole: cause, fix and rebuild impact (7 Dec 2026)

BACKLOG plan row 5 (data part), §3 "Wind data hole". Code: `scripts/game_wx.py`, `features.game_weather`,
`matrix.py` (`wind_src`), `build_board.py` (`game_wx.refresh`). Tests: `tests/test_game_wx.py` (in OFFLINE_TESTS).

## Cause
- Game weather has one entry point, `features.game_weather(game, live)`, called by `matrix.week_rows` for every row
  (`wind`, and `cold` / `late_cold` from the temperature).
  - Dome or closed roof: wind 0, 70F.
  - Otherwise the schedule's `wind` and `temp` (nflverse `games.csv`, PFR's as-played conditions: **observed**).
  - Live (the coming week only): Open-Meteo's forecast at the kickoff hour.
  - Otherwise **8.0 mph and 55F, silently** (source "default", which nothing downstream read).
- nflverse stopped filling `temp`/`wind` after 2026 Week 4 (Weeks 1–4: 44 of 45 outdoor games; Weeks 5–12: 0 of 78).
  It is an upstream lag, not our code: our forecast was never stored, and history rows never read it anyway.
- The hole is older than 2026. Played REG outdoor games without the schedule's wind (roof `outdoors`):

  | season | outdoor | schedule wind | missing |
  |---|---|---|---|
  | 2020 | 165 | 165 | 0 |
  | 2021 | 182 | 182 | 0 |
  | 2022 | 177 | 96 | **81** |
  | 2023 | 180 | 150 | **30** |
  | 2024 | 178 | 173 | 5 |
  | 2025 | 180 | 176 | 4 |
  | 2026 (to Wk 12) | 114 | 43 | **71** |

  Plus 9–11 retractable-roof games a season left `open` (PFR never records those; see below).
- Rows (packed `data/training/rows_*` and `.cache/matrix_rows_2026_*`), share of outdoor rows at exactly 8.0 mph,
  and at 15+ mph:

  | season | rows = 8.0 | rows 15+ (of outdoor) |
  |---|---|---|
  | 2020 | 9.5% | 16.0% |
  | 2021 | 17.0% | 13.6% |
  | 2022 | **45.6%** | 7.7% |
  | 2023 | 21.6% | 7.0% |
  | 2024 | 9.8% | 8.5% |
  | 2025 | 13.2% | 11.4% |
  | 2026 | **77.0%** | **0.0%** |

  2022's low 15+ share is partly the same hole, so "5–11% in 2020–25" understated the real rate.
- Two smaller gaps found on the way:
  - New England and Tennessee play at `BOS00` / `NAS00`, which `features.STADIUMS` did not list (it had `NWE00` /
    `TEN00`), so **their live forecast never ran**: every NE and TEN home game got the 8.0 default live.
    International venues were missing too, and a London "home" game keeps the home team's id (`JAX00` at
    Tottenham), so coordinates by id alone would fetch Jacksonville's weather.

## Fix
1. **Observed fill for history** (`game_wx.fill`, committed to `data/weather/game_wx.json`). Open-Meteo's archive
   (`archive-api.open-meteo.com`, ERA5 reanalysis, free, no key) at the venue's coordinates and the kickoff hour
   (UTC). One request per venue and season, spanning that venue's games, so games that do have the schedule's wind
   come along at no extra call as the **calibration sample**: a least-squares line of the schedule's wind (and
   temperature) on the archive's, applied to filled games (`game_wx.calibrate`, identity under 60 pairs). The raw
   archive value is stored, the rescaled one is served.
2. **Builds keep it current** (`game_wx.refresh`, from `build_board.gather`, not on replays): this season's played
   outdoor games the schedule and the fill both lack, once they are 6+ days old (the archive's lag), at most 6 calls
   a build, into `.cache/game_wx.json` (the Actions data cache). A failure is a page warning, never a build failure.
3. **Order in `features.game_weather`:** dome → schedule → (history) archive fill → (live) forecast → default.
   The schedule always wins over the fill. The archive is never read live.
4. **Venues:** `STADIUMS` moved to `game_wx` (features imports it) with `BOS00`, `NAS00`, London (2), Munich,
   Frankfurt, Mexico City, São Paulo and Carson; the stadium name wins over the id for venues abroad
   (`game_wx.venue`). Live forecasts now run for NE and TEN home games.
5. **Not filled, left missing:** roof `open` (a retractable roof left open; PFR never records them and the archive's
   10 m wind is not the bowl's), roof unknown, venues without coordinates.

## Point-in-time choice
- **Training uses observed weather; live uses the forecast.** The 2020–25 rows every wind fit learned from are
  PFR's as-played values, so a filled 2026 row must be observed too, or one season would sit on a different scale.
  A coefficient fitted on observed weather and applied to an unbiased forecast is what we want live; the forecast's
  error only adds noise there. Historical forecasts (Open-Meteo's `historical-forecast-api`) would be the
  point-in-time alternative, but that host is refused by this session's proxy and covers only 2022+, so 2020–21
  would still be observed: not adopted.
- **Live, a game already kicked off** (`matrix.live_pregame`, the live pass) reads the forecast **logged before its
  kickoff** (`.cache/wx_forecasts.json`, latest pre-kickoff fetch wins). A forecast fetched at or after kickoff is
  never logged, and a log record dated at or after kickoff is never served. With no logged forecast the old
  behaviour stands (a fresh fetch, not logged).

## Missing handling
- `game_weather` now returns `wind_missing` (True only for the default) and the source; matrix rows carry
  `wind_src` (`schedule`, `Open-Meteo archive`, `Open-Meteo forecast`, `Open-Meteo forecast (before kickoff)`,
  `dome`, `default`), added to `matrix.PACK_KEYS` so packed rows keep it.
- The **value is unchanged** (8.0 / 55F) so no model input moves in this job; the later refit decides between
  excluding defaulted rows from the wind coefficient and imputing (e.g. the venue-month climate, as `fsg/game.py`
  already does). `def_components` already reads the schedule's wind as None when blank.

## Before / after
- Before: see the tables above (2026: 43 of 114 outdoor games with a real wind; rows at 15+: 0.0%).
- After: **not yet measured.** The archive host is reachable, but Open-Meteo's free-tier limit for this session's
  shared egress address is spent ("Daily API request limit exceeded", HTTP 429). One request got through
  (Baltimore 2026: 5 games, stored); the rest of the backfill (about 170 venue-season requests, 2020–26) is one
  command once the limit resets: `python scripts/game_wx.py fill` (resumes, one call a second, saves after each
  request), then `python scripts/game_wx.py status` for coverage and `check --n 5` for the spot check. No
  workaround was attempted. The calibration needs the full run (60+ pairs); with the 2 pairs stored now it is the
  identity.
- The live builds (GitHub's addresses) will fill 2026 on their own through `refresh`, 6 calls a build, but without
  the committed calibration sample those values are raw archive (identity scale) until the backfill runs.

## What a rebuild would change (later job, after own_model's current rebuild)
- **Inputs that read the wind** (all from the matrix row's `wind`):
  - own_model: `wind` at RB/WR/TE (`_SKILL_BASE`), QB, K and DEF; `cold` at RB/WR/TE and K (temperature).
  - matrix (benchmark): `wind` in skill, QB, K, DEF; `cold` skill and K; `late_cold`.
  - blend: `w15_x` (wind 15+) at WR and TE, `rw15i_x` (wind 15+ × implied) at RB; `fs_live` passes `wind`.
  - Not touched by the fill: `fsg/game.py` climate columns (`g_wx_*`) read `games.csv` through `fs_facts`
    (results class), so they still see the holes; a later change can feed the fill there.
- **Rows that change on rebuild:** every row of a played outdoor game whose schedule lacks wind: 2022 (81 games),
  2023 (30), 2024 (5), 2025 (4) on a repack of `data/training/rows_*.json.gz`; 2026 (71 games, more each week)
  as soon as the merged code rebuilds `.cache/matrix_rows_2026_*` (6-hour cache) **once the fill data exists**.
  Their `wind` moves off 8.0, `cold`/`late_cold` can switch on (55F stand-in → real late-season temperatures), and
  every row gains `wind_src`.
- **Needed:** run the backfill; repack 2020–25 (`matrix.py pack`) and rebuild own_model rows; refit own_model's
  QB, K, DEF and skill fits and the blend's wind columns; re-run the wind input's 2026 check and the K/DEF
  switch verdicts; decide the missing rule (exclude vs impute) on the sound path. Until then, note that merging
  this code alone already changes 2026 rows that the fill covers (only Baltimore's 5 so far, plus whatever builds
  fill), and NE/TEN live wind (forecast instead of 8.0).

## Tests (`tests/test_game_wx.py`, offline, fixture `tests/fixtures/game_wx/archive_buf.json`)
- archive parse at the kickoff hour (ET → UTC), blank and absent hours give no value, the request's units and zone;
- plan: one request per venue and season, domes, closed and open roofs, unplayed, recent (< 6 days) and unknown
  venues skipped, a London game by the stadium name;
- fill keeps what it got when the quota stops it; calibration line, identity under 60 pairs, never below 0 mph;
- refresh writes only the missing games to the cache file;
- history uses the fill, the schedule wins, domes have no weather and are not "missing";
- a default is never a value (`wind_missing`, `wind_src` in `PACK_KEYS`), and the archive is never read live;
- point-in-time: a pre-kickoff forecast is logged and served after kickoff instead of a fresh fetch; one fetched
  after kickoff is not logged, and a record dated at or after kickoff is never served; the latest pre-kickoff wins.

## Backfill run, 8 Dec 2026 (after Open-Meteo's daily limit reset)

`python scripts/game_wx.py fill`, re-run until it filled nothing more (the archive dropped the connection several times; each run keeps what it filled).

| Season | Outdoor games | Missing before | From the archive now | Missing after |
|---|---|---|---|---|
| 2022 | 177 | 77 | 81 | 0 |
| 2023 | 180 | 30 | 30 | 0 |
| 2024 | 178 | 5 | 5 | 0 |
| 2025 | 180 | 4 | 4 | 0 |
| 2026 | 122 | 58 | 71 | 8 |

- The 8 still missing in 2026 are the most recent games; the archive lags a few days. The next `fill` picks them up.
- Calibration of the archive against the schedule's wind, now on 291 games (was 23): wind = 1.15 + 0.78 × archive, error 2.26 mph (2.40 raw); temperature error 2.0 °F.
- `check --n 5` on 2022 Week 1: archive winds 3.8 to 7.3 mph, plausible for September.
- Not done here: the repack and the refit of the wind and cold inputs on real 2026 wind, with a full check (BACKLOG plan row 5).
