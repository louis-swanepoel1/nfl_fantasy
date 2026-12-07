# Wind fill: independent review (7 Dec 2026)

Branch `claude/wind-fill` (74aa855, 74b3bab, d6f78cd), reviewed as `git diff origin/main...HEAD`; report
`reports/wind_fill.md`. Open-Meteo was not called: fixtures, `data/weather/game_wx.json`, `.cache/games.csv` and the
saved boards (`data/board.json`, `data/boards/*.json`) only. Review fixes: commit 0917cbf.

## Verdict: ready after fixes (fixed in 0917cbf); 4 findings left open, none blocking

What holds:
- One entry point (`features.game_weather`), and the order dome → schedule → archive (history only) → forecast
  (live only) → flagged default.
- The archive is never read for a live row. The 6-day rule can't leak into the current week's rows: the
  live branch never calls `observed()`, whatever the game's age, and a row with `live=False` can only read a game
  whose kickoff is 6+ days past. `--replay` rows read the archive as they read the schedule's as-played values,
  so nothing changes there.
- Calibration units are right: the archive request asks for `wind_speed_unit=mph`, and the temperature is
  converted from °C.

## Findings

1. **An uncalibrated fill went into the rows on merge** (`scripts/game_wx.py:252-268`, high, **fixed**).
   - What was wrong: `observed()` served the archive at the identity scale while the calibration had fewer than
     60 pairs (it has 23 now). `refresh` fills every 2026 hole within about 4 builds (6 calls a build, ~24
     venues), and `.cache/matrix_rows_2026_*` rebuilds every 6 hours. So within a day of merging, 71 games' 2026
     history rows would have moved off 8.0 mph / 55F (wind, `cold`, `late_cold`), and own_model's live fits would
     move with them. That contradicts "no model input changed", and it skips the full check that CLAUDE.md requires
     for any change to rows.
   - The scale is off, too: at Baltimore (23 pairs), raw ERA5 10 m wind averages 8.2 mph against PFR's 6.1, so
     filled rows would have read about 2 mph windier.
   - Fix: `observed()` serves only once `calibration.wind.n >= MIN_CAL` (`game_wx.calibrated`).
     `status` and `check` still see raw fills (`require_cal=False`), and builds still collect them into
     `.cache/game_wx.json`.
   - Effect: committing the full backfill (60+ pairs) is now the moment of adoption. Do the refit and the full
     check in the same round.
   - Test: `test_an_uncalibrated_fill_is_never_served`.
2. **The forecast log was rewritten once per player row** (`scripts/game_wx.py:296-315`, low, **fixed**).
   - What was wrong: `matrix.week_rows` calls `game_weather` for every row through `common()`, so each live
     build wrote the whole `.cache/wx_forecasts.json` hundreds of times, each time re-stamping `fetched`.
   - Fix: a record with the same values and kickoff is left as it is, so the log is written once per game a
     process, or again when the forecast changes. The latest forecast still wins.
   - Test: `test_one_write_per_forecast_not_per_row`.
3. **Network fill on team-news builds, with long stalls and no warning** (`scripts/build_board.py:192-200`,
   `scripts/game_wx.py:336-375`, medium, **fixed**).
   - What was wrong: `refresh` also ran on `FAST_BUILD=1`. For example, Monday-night games turn 6 days old at about
     01:15 UTC Sunday, so the Sunday team-news windows would make the first calls. Each call went through
     `sources._get` (60 s timeout, 2 tries, about 2 minutes of worst-case stall on a slow host). A 429 or a timeout
     was swallowed inside `fill` and returned as `error`, which `gather` ignored, so the page never showed the
     warning the report promises.
   - Fix:
     - The fill is skipped on fast builds.
     - Builds fetch with one try and a 20 s timeout (`_build_fetch`); the command line keeps `_fetch`.
     - `res["error"]` becomes the page warning "Game weather fill stopped (…); the next build tries again".
   - The fill writes only to `.cache/game_wx.json`, never into the repo. That cache persists through the data
     cache, which is saved on successful runs only.
   - No offline test covers the `gather` wiring; a test would need a stubbed `gather`.
4. **A forecast fetched after kickoff is still served when no pre-kickoff record exists**
   (`scripts/features.py:451-456`, low, **fixed (labelled), behaviour open**).
   - This is the old behaviour, kept on purpose: for example, the first build after the data cache was lost.
   - Its `wind_src` now reads `Open-Meteo forecast (after kickoff)`, so it can be told apart and never passes as a
     pre-kickoff value. `ledger.pregame` still comes first for published numbers.
   - Serving the flagged default instead would be stricter point-in-time, but it would change live numbers.
     That is the owner's call.
   - Test: `test_a_late_fetch_without_a_log_is_labelled`.
   - `tests/test_matrix.py` and `tests/test_words.py` now accept either label: their fixed 6 Dec kickoff has passed.
5. **The calibration line compresses the tails** (`scripts/game_wx.py:185-212`, medium, **open**, for the refit).
   - Least squares of PFR wind on ERA5 wind has a slope below 1 whenever the archive is noisy (MAE 3.5 mph on 23
     pairs). That pulls filled values toward the mean, so the 15+ mph flags (`w15_x`, `rw15i_x`, the bake-off's
     `wind >= 15`) fire less on filled rows than on schedule rows.
   - After the backfill, compare the 15+ share of filled rows with schedule rows in the same seasons and venues.
     If it is low, try a ratio or quantile mapping, or a per-venue offset, before the refit.
6. **The STADIUMS fix changes live numbers today** (`scripts/game_wx.py:52-66`, info, intended).
   - Before the fix, `BOS00` and `NAS00` games got the 8.0 mph / 55F default live. They now get the Open-Meteo
     forecast.
   - Checked coordinates:
     - Gillette Stadium: 42.091, −71.264.
     - Nissan Stadium: 36.166, −86.771.
     - Wembley: 51.556, −0.280.
     - Tottenham: 51.604, −0.066.
     - Allianz Arena: 48.219, 11.625.
     - Frankfurt: 50.069, 8.645.
     - Azteca/Banorte: 19.303, −99.150.
     - Corinthians: −23.545, −46.474.
     - Carson: 33.864, −118.261.
   - The 2026 `JAX00` game at Tottenham is caught by the stadium name.
   - Not covered (no harm today): `RIO00` (roof `open`, so never filled, and the live default as before). `MUN01`,
     `PAR00`, `MAD01` and `MEL00` are dome or closed.
   - **Games affected:**
     - Week 13 (played): WAS@TEN and BUF@NE, only when `ledger.pregame` has no entry, and then labelled as
       fetched after kickoff.
     - Week 14: MIN@NE (Thursday 10 Dec, 20:15 ET).
     - Week 15: IND@TEN.
     - Week 17: DEN@NE and PIT@TEN.
     - Week 18: MIA@NE.
   - **Size:** wind slopes from the published factor tables on the saved boards (own_model's factors, fitted
     across each board's rows):

     | position | points per mph |
     |---|---|
     | QB | −0.075 |
     | WR | −0.047 |
     | K | −0.031 |
     | RB | −0.011 |
     | TE | −0.007 |
     | DEF | +0.011 |

     A 15 mph night in Foxborough instead of 8.0 costs a QB about 0.5 points, a WR 0.33 and a K 0.22. A calm
     4 mph adds about 0.3, 0.19 and 0.12. On a December night below 32F, the forecast temperature can also switch
     `cold` on (K and skill). That size could not be measured here, because no saved row has `cold` = 1.
   - This fixes a bug, not a new input: the forecast was always meant to run for outdoor games. It needs no
     adoption test.
7. **Other weather paths outside the single method** (low, **open**). Not edited (fsg is off limits here):
   - `scripts/fsg/game.py:240-250`: the climate columns (`g_wx_wind_clim`, `g_wx_windy`, `g_wx_cold`) read
     `games.csv` through `fs_facts` and still see the holes.
   - `scripts/def_components.py:178` stores the schedule's raw `wind`, with None when it is blank. Nothing reads it
     today.
   - `fs_live.py:715` and `blend_live` pass the matrix row's `wind`, so they are consistent.
8. **A game whose archive hour comes back blank is re-requested on every build**
   (`scripts/game_wx.py:114-118, 336-355`, low, **open**). It stays bounded at 6 calls a build. A per-game "tried"
   stamp with a retry after a few days would stop the repeats.
9. **`wind_src` in `PACK_KEYS`** (`scripts/matrix.py:1290`, info, no issue).
   - The packers (`matrix.pack`, `own_model_exp2`) copy strings through, and only floats are rounded.
   - No fit reads the field: `_vector` takes named inputs only.
   - No test pins the full tuple; `test_matrix` and `test_challengers` check membership only.
   - `own_model.FIELDS_VERSION` and the fit signatures don't include `PACK_KEYS`.
   - The fsg champion's code hash covers `matrix.py`'s source, so this branch, like any `matrix.py` edit, rebuilds
     the champion's legacy part once. That is expected.
10. **Tests in other suites read the real forecast log** (`tests/test_matrix.py:112-119`,
    `tests/test_words.py:118-129`, low, **open**).
    - They call `game_weather(live=True)` without patching `game_wx.FORECAST_LOG`, so they read
      `.cache/wx_forecasts.json`.
    - Their kickoff (6 Dec 2026) is past, so they never write it, and their keys can't match a real game id.
      Harmless, but worth isolating if they are touched again.
11. **Report wording** (`reports/wind_fill.md`, info).
    - The report says one request got through (Baltimore 2026, 5 games). The committed store holds 30 Baltimore
      games from 2020–22 and 2026 (4 venue-season requests): 23 calibration pairs and 7 filled games.
    - The "81 of 177" (roof `outdoors`) and "91 of 187" (outdoors plus open) counts for 2022 in the docstring are
      both right.

## Rules broken on purpose (each must fail `tests.test_game_wx`)

| mutation | failing tests |
|---|---|
| archive read live (`if not live` → `if True`) | `the_archive_is_never_read_live`, plus 2 point-in-time tests |
| default flagged `wind_missing: False` | `a_default_never_passes_as_a_value`, `an_uncalibrated_fill_is_never_served` |
| forecast logged after kickoff (no `now >= ko` check) | `a_forecast_fetched_after_kickoff_is_never_logged_or_served` |
| record dated after kickoff served | the same test |
| uncalibrated fill served (gate removed) | `an_uncalibrated_fill_is_never_served` |
| `wind_src` dropped from `PACK_KEYS` | `a_default_never_passes_as_a_value` |

## Gate
`python scripts/dev/gate.py --no-numpy`:
- Before the fixes: 2,489 tests, OK (67 skipped).
- After the fixes (0917cbf): 2,492 tests, OK (67 skipped).
