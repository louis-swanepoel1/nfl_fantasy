# Rain as a WR and TE input to the Blend (19 Dec 2026)

> **Resume note (19 Dec 2026).** Done and committed: 1 history fill (`data/training/rain_hist.json.gz`), 2 measurement,
> 3 registration (5276005, before scoring), 4 scoring (results recorded in the registry), 5 wiring OFF
> (`blend_model.RAIN_X_POS = ()`) with tests, gate green (3,359 tests, numpy hidden), 6 this report and `BACKLOG.md`.
> Nothing is left in this job. Next, only on the owner's word: section 6 (the store rebuild). To re-run the
> scoring: matrices and walk-forward files are in the `wrfix` worktree's `.cache/blend/{mat,wf}`; the raw fill is
> `.cache/rain_wx.json` in the main checkout; commands in `scripts/dev/rainx/rainx.py`'s docstring.

Branch `claude/rain-blend`. Owner, 16 Dec 2026: "Also, I feel rain is much more relevant. It makes it much harder to
catch the ball. We've seen this in the past weeks, so this is something we should add to the off-season train."
Option cards: 16 Dec "Off-season Blend input"; 19 Dec "Rain history + WR/TE input". Follows `reports/research_rain.md`.
Tools: `scripts/dev/rainx/hist.py` (`build`, `coverage`), `scripts/dev/rainx/rainx.py` (`register`, `measure`, `walk`,
`score`). Registry: `reports/registry/research_rain_blend.jsonl`, registered and committed (5276005) before any
variant was scored. Nothing live changes: `blend_model.RAIN_X_POS = ()`.

## Results first

Rolling origin 2021-26, identical rows, SEs clustered by team-game, on the served number. One registered primary for
WR and TE together (`rain1_xtgt_lvl`): in the median-regression member, [1+ mm of rain in the kickoff hour] × his
expected targets and × his level, both at the light penalty. Top rows: our top 24 WR / top 12 TE of the week.
Close calls: two players of the week's top 48 WR / 24 TE whose numbers are within 2 points; right = the one we
rank higher scored more.

| | WR | TE |
|---|---|---|
| Miss (MAE), all rows | 4.4449 → 4.4438, **+0.03%** (z 1.1) | 2.9422 → 2.9419, **+0.01%** (z 0.8) |
| Miss, rows in 1+ mm | **+0.90%** (z 1.3, 423 rows) | **+0.29%** (z 0.9, 262 rows) |
| Miss, top rows in 1+ mm | **+3.07%** (z 2.1, 65 rows) | 36 rows, too few a season to score |
| Miss, top rows, any weather | +0.10% (z 2.3, 2,352 rows) | +0.00% (z 0.1, 1,176 rows) |
| Close calls picked right, all | 53.81% → 53.88% (43,039 pairs) | 54.50% → 54.52% (12,669 pairs) |
| Close calls picked right, one player in 1+ mm | **52.94% → 53.63%** (2,343 pairs) | 54.34% → 54.47% (783 pairs) |
| Seasons won or tied | 4 of 6 (+0.15 +0.05 −0.04 −0.03 +0.00 +0.01) | 3 of 6 (−0.01 +0.04 +0.04 −0.02 −0.01 +0.02) |
| 2026 | +0.01% (z 0.4) | +0.02% (z 0.8) |
| What it does to a number in 1+ mm | −0.42 points on average, −0.72 on top rows | −0.11, −0.20 on top rows |
| `protocol.verdict` | **sound path** (pooled, 2026 and targeted z all ≥ −1) | **sound path** |

- **Verdict: passes the sound-and-not-harmful path at both positions; level overall, a real gain only where rain is.**
  No small-win or 2-SE path (pooled z 1.1 and 0.8). Expected realised gain: about nothing on the season's error; on
  the roughly 3% of WR rows played in 1+ mm, about 1% of their error, and 3% for lead receivers (65 rows, so soft).
- **Wired, OFF:** `blend_model.RAIN_X_POS = ()`. The history is committed. A switch-on needs the feature store and
  the walk-forward files rebuilt (section 6); it is the off-season job the owner chose, not a this-week change.
- **The catch: history is the rain that fell; live is a forecast.** 19 logged forecasts can be checked (section 5):
  too few to size it. The live gain will be smaller than the table's until the forecast is calibrated.
- **Recommendation:** keep it off now, do the store job in the off-season with a season of logged forecasts behind
  it, and put it on at WR (TE is level; it can ride along on the same rebuild, sound path).

## 1. The rain history (finished)

`data/training/rain_hist.json.gz` (12 KB). Source: Open-Meteo's archive (ERA5, `archive-api.open-meteo.com`) at the
stadium (`game_wx.STADIUMS`), one call per venue and season as the wind fill, resumed from `.cache/rain_wx.json`
(`scripts/research_rain.py fill`: 111 calls this run, no refusal). Per outdoor game: mm in the hour ending at the
kickoff hour (the label the live forecast reads), the game's three-hour total, snowfall over those hours, the
kickoff temperature. A dome or closed roof is rain 0 (583 games); 42 open retractable roofs are unread, as for wind.

| Season | Played | Indoor | Open roof | Outdoor | Read | Missing | none | light | moderate | heavy | snow |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2020 | 256 | 91 | 0 | 165 | 165 | 0 | 128 | 27 | 6 | 0 | 4 |
| 2021 | 272 | 79 | 11 | 182 | 182 | 0 | 145 | 23 | 5 | 4 | 5 |
| 2022 | 271 | 84 | 10 | 177 | 177 | 0 | 138 | 26 | 6 | 2 | 5 |
| 2023 | 272 | 81 | 11 | 180 | 180 | 0 | 145 | 25 | 5 | 2 | 3 |
| 2024 | 272 | 94 | 0 | 178 | 178 | 0 | 146 | 25 | 3 | 1 | 3 |
| 2025 | 272 | 92 | 0 | 180 | 180 | 0 | 153 | 18 | 2 | 2 | 5 |
| 2026 | 208 | 62 | 10 | 136 | 124 | 12 | 90 | 20 | 8 | 6 | 0 |

- **Fill rate: 1,186 of 1,198 outdoor games (99.0%).** The 12 missing are 2026 Week 14 (the archive lags; the fill
  takes games 6+ days old). `python3 scripts/research_rain.py fill`, then `scripts/dev/rainx/hist.py build`, adds them.
- Bands on the kickoff hour: none under 0.1 mm, light under 1, moderate 1 to 2.5, heavy 2.5+; snow is 0.1+ mm at
  0 °C or colder, or 0.1+ cm of snowfall in the game. Snow is counted wider than in the first report (it had no
  snowfall reading for most games), so the bands move by a few games.
- **How often:** 1+ mm in the kickoff hour is 55 games in seven seasons, about 8 a season, 3% of player rows; any
  rain 13%; snow 25 games.
- **The kickoff hour is a weak stand-in for the game.** 55 games had 1+ mm in the hour before kickoff, 57 averaged
  1+ mm an hour over the game, and only 25 are both.

## 2. What rain does, on the full history

Graded rows 2021-26 from the Blend's training matrices (`mat_<POS>.npz`), the served number rebuilt from the
walk-forward files as `research_strong_wind.measure` does. "Against dry": the band minus dry outdoor games, z
clustered by team-game. Catch rate is against the player's own career rate; targets against the Base model's
expected targets; "game 1+ mm" is the game's own three hours.

**WR** (12,865 rows)

| Band | Rows | Share | Catch rate | v own rate, against dry | Targets v expected, against dry | Yards a target, against dry | TDs a game, against dry | Points − number, against dry | Above the number |
|---|---|---|---|---|---|---|---|---|---|
| indoor | 4,080 | 31.7% | 63.8% | +0.5 (z 0.9) | +0.13 (z 2.2) | 8.22, +0.30 (z 2.8) | 0.226, +0.03 (z 3.4) | +0.33 (z 2.4) | 50.5% |
| none | 7,072 | 55.0% | 62.9% | | | 7.92 | 0.194 | | 48.2% |
| light | 1,117 | 8.7% | 62.0% | −1.1 (z −1.3) | −0.00 (z −0.0) | 7.76, −0.16 (z −1.0) | 0.190, −0.00 | −0.16 (z −0.7) | 46.4% |
| moderate | 254 | 2.0% | 58.7% | −4.2 (z −2.7) | +0.02 (z 0.1) | 7.46, −0.46 (z −1.6) | 0.177, −0.02 | −0.20 (z −0.5) | 44.9% |
| heavy | 152 | 1.2% | 59.7% | −4.1 (z −1.7) | −0.16 (z −1.1) | 7.49, −0.42 (z −0.9) | 0.138, −0.06 (z −1.6) | −0.66 (z −1.4) | 46.7% |
| snow | 190 | 1.5% | 58.3% | −4.1 (z −2.4) | −0.07 (z −0.3) | 7.04, −0.87 (z −2.5) | 0.163, −0.03 | −0.46 (z −0.9) | 43.7% |
| **1+ mm** | 406 | 3.2% | 59.1% | **−4.1 (z −3.1)** | −0.04 (z −0.3) | 7.47, −0.45 (z −1.7) | 0.163, −0.03 (z −1.4) | −0.37 (z −1.1) | 45.6% |
| game 1+ mm | 400 | 3.1% | 59.6% | −4.4 (z −4.0) | −0.14 (z −1.0) | 7.31, −0.61 (z −2.7) | 0.147, −0.05 (z −2.2) | **−1.00 (z −3.2)** | 43.2% |

Top 24 in 1+ mm (64 rows): points − number +0.05 against +1.17 dry; above the number 39% against 50%.

**TE** (7,675 rows)

| Band | Rows | Share | Catch rate | v own rate, against dry | Targets v expected, against dry | Yards a target, against dry | TDs a game, against dry | Points − number, against dry | Above the number |
|---|---|---|---|---|---|---|---|---|---|
| indoor | 2,482 | 32.3% | 71.0% | −0.1 (z −0.2) | −0.05 (z −1.0) | 7.41, +0.06 | 0.141, +0.00 | −0.07 (z −0.6) | 43.2% |
| none | 4,184 | 54.5% | 71.4% | | | 7.35 | 0.140 | | 44.7% |
| light | 645 | 8.4% | 69.9% | −0.4 (z −0.3) | −0.05 (z −0.6) | 7.08, −0.27 (z −1.2) | 0.110, −0.03 (z −2.1) | −0.34 (z −1.9) | 42.2% |
| moderate | 158 | 2.1% | 65.2% | −5.4 (z −2.2) | −0.05 (z −0.3) | 6.69, −0.66 (z −1.4) | 0.101, −0.04 (z −1.5) | −0.49 (z −1.3) | 38.0% |
| heavy | 96 | 1.3% | 65.8% | −5.3 (z −1.4) | −0.38 (z −2.1) | 6.66, −0.69 (z −1.0) | 0.125, −0.02 | −0.51 (z −1.1) | 42.7% |
| snow | 110 | 1.4% | 71.9% | +1.6 (z 0.5) | −0.08 (z −0.5) | 8.19, +0.84 (z 1.4) | 0.136, −0.00 | −0.08 (z −0.2) | 44.5% |
| **1+ mm** | 254 | 3.3% | 65.4% | **−5.4 (z −2.5)** | −0.17 (z −1.4) | 6.68, −0.67 (z −1.7) | 0.110, −0.03 (z −1.3) | −0.50 (z −1.7) | 39.8% |
| game 1+ mm | 223 | 2.9% | 66.6% | −3.2 (z −1.3) | −0.17 (z −1.5) | 6.62, −0.74 (z −1.9) | 0.085, −0.06 (z −2.6) | **−0.84 (z −3.1)** | 37.7% |

**RB** (7,599 rows)

| Band | Rows | Share | Catch rate | v own rate, against dry | Targets v expected, against dry | Yards a target, against dry | TDs a game, against dry | Points − number, against dry | Above the number |
|---|---|---|---|---|---|---|---|---|---|
| indoor | 2,429 | 32.0% | 78.0% | −0.3 (z −0.4) | −0.07 (z −1.5) | 5.82, +0.05 | 0.327, +0.02 (z 1.5) | +0.05 (z 0.3) | 48.5% |
| none | 4,140 | 54.5% | 77.9% | | | 5.76 | 0.305 | | 50.0% |
| light | 649 | 8.5% | 77.1% | −0.2 (z −0.1) | −0.22 (z −2.9) | 5.69, −0.07 | 0.280, −0.02 (z −1.1) | −0.55 (z −2.1) | 43.6% |
| moderate | 153 | 2.0% | 77.5% | −0.1 (z −0.0) | −0.08 (z −0.4) | 5.45, −0.31 | 0.163, −0.14 (z −4.0) | −0.87 (z −1.9) | 44.4% |
| heavy | 95 | 1.3% | 75.1% | −2.2 (z −0.8) | −0.10 (z −0.5) | 5.92, +0.16 | 0.168, −0.14 (z −3.1) | −1.29 (z −2.6) | 46.3% |
| snow | 133 | 1.8% | 73.1% | −5.5 (z −2.1) | −0.05 (z −0.3) | 6.03, +0.26 | 0.353, +0.05 (z 1.2) | +0.91 (z 1.5) | 48.9% |
| **1+ mm** | 248 | 3.3% | 76.5% | −0.9 (z −0.5) | −0.09 (z −0.6) | 5.64, −0.12 | 0.165, **−0.14 (z −4.9)** | **−1.03 (z −3.0)** | 45.2% |
| game 1+ mm | 231 | 3.0% | 74.8% | −2.2 (z −1.1) | −0.39 (z −3.2) | 5.31, −0.46 (z −1.3) | 0.229, −0.07 (z −2.2) | −1.18 (z −3.5) | 45.0% |

- **Catching: confirmed on the full history.** WR −4.1 points of catch rate in 1+ mm (z −3.1), TE −5.4 (z −2.5); the
  step is still at about 1 mm; light rain costs a point at most. Targets hold up (the ball is still thrown), yards a
  target fall by about half a yard, touchdowns a little.
- **Backs lose touchdowns, not catches:** RB TDs a game 0.165 in 1+ mm against 0.305 dry (z −4.9). Rain games score
  less; that is the RB gap, and the lines only partly carry it.
- **Rain during the game matters more than rain before it:** on the game's own three hours the points gap is −1.00
  (WR), −0.84 (TE), −1.18 (RB), each z −3 or beyond, about double the kickoff-hour reading at WR and TE.
- Snow: WR catch rate −4.1 (z −2.4) and yards a target −0.87; TE and RB nothing consistent. 25 games.

## 3. Registered variants (`protocol.Registry`, `protocol.verdict`)

The member walk is `scripts/dev/wrfix/l2walk.py`'s: WR's and TE's median-regression member refitted at Weeks 2, 6,
10 and 14 of each target season on the graded rows before it, the season's frozen penalty, `L2_PENALTY`'s
multipliers, the new inputs at λ/100; the control is fitted the same way (it scores 0 against itself). A variant
reaches the served number at the member's weight in the recipe (WR ½, 0.425 with the rank member; TE ⅓, ¼ with the
rank) × (1 − the lean's weight). Targeted rows: 1+ mm in the kickoff hour.

| Variant | Role | Pos | Served, pooled | W/T | 2021 .. 2026 % | 2026 | 1+ mm rows | Top rows in 1+ mm | Member alone | Close calls, one player in 1+ mm | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| rain1_xtgt_lvl | **primary** | WR | +0.025% (z 1.1) | 4/6 | +0.15 +0.05 −0.04 −0.03 +0.00 +0.01 | z 0.4 | +0.90% (z 1.3) | +3.07% (z 2.1) | +0.011% (z 0.2) | 52.94 → 53.63% | **sound path** |
| rain1_xtgt_lvl | **primary** | TE | +0.009% (z 0.8) | 3/6 | −0.01 +0.04 +0.04 −0.02 −0.01 +0.02 | z 0.8 | +0.29% (z 0.9) | n/a | +0.026% (z 0.6) | 54.34 → 54.47% | **sound path** |
| game3_xtgt_lvl (the game's hours; as played, a ceiling) | diagnostic | WR | +0.028% (z 1.8) | 6/6 | +0.04 +0.02 +0.04 +0.01 +0.02 +0.05 | z 1.0 | +0.47% (z 1.9) | +0.86% (z 1.4) | +0.024% (z 0.7) | 52.94 → 53.71% | never adoptable |
| game3_xtgt_lvl | diagnostic | TE | −0.017% (z −2.0) | 3/6 | −0.05 −0.07 +0.00 −0.02 +0.00 +0.04 | z 1.5 | +0.20% (z 1.4) | n/a | −0.093% (z −2.5) | 54.34 → 54.21% | fails |
| rain1_catch (× career catch rate) | diagnostic | WR | +0.027% (z 1.2) | 4/6 | +0.14 +0.06 −0.03 −0.03 +0.00 +0.01 | z 0.4 | +0.84% (z 1.3) | +2.81% (z 2.0) | +0.007% (z 0.1) | 52.94 → 53.20% | never adoptable |
| rain1_catch | diagnostic | TE | +0.007% (z 0.7) | 3/6 | −0.01 +0.03 +0.03 −0.02 −0.01 +0.01 | z 0.5 | +0.25% (z 0.8) | n/a | +0.021% (z 0.5) | 54.34 → 54.21% | never adoptable |
| heavy_xtgt_lvl (2.5+ mm only) | diagnostic | WR | +0.006% (z 0.6) | 4/6 | −0.00 +0.01 +0.04 +0.00 +0.02 −0.05 | z −1.0 | +0.22% (z 0.8) | +0.80% (z 1.4) | +0.006% (z 0.2) | 52.94 → 53.63% | never adoptable |
| heavy_xtgt_lvl | diagnostic | TE | −0.008% (z −1.8) | 1/6 | −0.01 −0.02 +0.00 −0.01 −0.01 −0.00 | z −0.2 | −0.29% (z −2.6) | n/a | −0.050% (z −1.4) | 54.34 → 53.83% | fails |
| rain2band_lvl (light and 1+ × level) | diagnostic | WR | +0.035% (z 1.3) | 2/6 | +0.18 +0.06 −0.01 −0.02 −0.01 −0.01 | z −0.3 | +0.91% (z 1.3) | +3.01% (z 2.1) | −0.008% (z −0.1) | 52.94 → 53.80% | never adoptable |
| rain2band_lvl | diagnostic | TE | +0.005% (z 0.4) | 3/6 | −0.01 +0.02 +0.03 −0.01 +0.01 −0.01 | z −0.3 | +0.30% (z 0.9) | n/a | +0.022% (z 0.4) | 54.34 → 55.11% | never adoptable |
| rb_rain_imp (RB: any rain × implied total) | diagnostic | RB | member only: −0.01% (z −0.3) | | +0.06 −0.08 +0.01 −0.11 −0.07 +0.18 | | rain rows +0.33% (z 1.9, n 1,005) | | | | level; the member is about 4% of RB's stack |

- **The fitted effect** (the Week 14, 2026 fit): WR −0.08 points per expected target and −0.11 per point of level in
  1+ mm, in the member; about half reaches the served number. A receiver at 8 expected targets and a level of 12
  comes down about 1 point. TE: −0.16 per point of level, +0.09 per expected target (they offset on low-level,
  high-target rows): a top tight end comes down about 0.2.
- **WR's gain is 2021 and 2022** (+0.15%, +0.05%); 2023-26 are level (−0.04 to +0.01). 2026, the season the owner
  saw it in, moves +0.01% (z 0.4): the number comes down in rain, and the error barely notices, as in the first
  report (a missing big game moves the mean more than the median).
- **Share of 1+ mm rows above the number:** WR 45.6% → 47.5%, TE 39.3% → 41.2% (dry: 48%, 45%). It closes about
  half of the level gap.
- The catch-rate form is the primary under another name (same rows, same size). Heavy-only is too rare to fit
  (17 games) and hurts TE. Rain during the game is steadier at WR (6 of 6 seasons) but is not known before kickoff.
- RB: nothing through the Blend's member, as with every RB event; the RB layer of the first report
  (`RAIN_LAYER_POS`, off) stays the RB route.

**Limits of the scoring.** The served number is rebuilt as the earlier research did: no high-line lift, triggered
recency or WR level shift, the walk-forward shifts not refitted after the change, the member's weight a constant
on rank-served rows. These sit on both sides of every comparison. The walk uses 4-weekly refits (the job refits
weekly); a full check is the walk-forward files rebuilt off and on, part of the switch-on job.

## 4. What is wired (OFF)

- `scripts/blend_model.py`: `RAIN_X_POS: tuple = ()`, `RAIN_X_MM = 1.0`, `RAIN_X_FLAG = "rain_mm"`,
  `RAIN_X_TARGETS`, `RAIN_X_PENALTY`, `rain_x_specs(pos, on=None)`. On, the position's `DERIVED_X` gains `rn1t_x`
  and `rn1_x`, so `INPUT_EXTRA`, `L2_PENALTY`, the walk-forward tag, the event guard (per team, `EVENT_TEAM`) and
  the scorer follow with no other code; a neutral game never reads them. `derived_value` takes an optional `spec`.
- `scripts/game_wx.py`: `rain_hist()`, `rain_at(game)` read the committed history (standard library).
- `scripts/features.py`: `rain_row(game, wx, live, on=None)`: `{}` while both rain switches are off; on, history
  reads the archive and live reads the forecast's kickoff hour (None on the flagged default). `matrix.py`'s row
  takes it (`**F.rain_row(g, wx, live)`): off, no key is added.
- `tests/test_rain_x.py` (11 tests, run in the deploy gate through `tests/test_blend_lean.py`, which `board.yml`
  lists; `board.yml` untouched): off adds no name in any table and no row key; the specs; the 1.0 mm cut; missing
  rain and a neutral game are missing; the module reloaded with the switch on (tables, penalties, tag changes,
  `derive`); the row's live and history reading; the committed history's shape and fill rate; `rain_at`.
  Six mutations, all caught (switch on, cut at 0.1, full penalty, level swapped for targets, the row's off gate
  removed, the dome rule removed).

## 5. Live: the forecast

- The live row would read `features.game_weather`'s `rain_mm`: Open-Meteo's forecast `precipitation` at the kickoff
  hour's label (the hour ending at kickoff), as wind does; a game under way reads the forecast logged before
  kickoff. The history's column is the same label from the archive, so the two are the same quantity.
- **Is the forecast as good as the archive? Not shown.** 19 logged forecasts (2026 Week 11 on, fetched days
  ahead) have an archive value: wet (0.1+) forecast 6, archive 8, both 6; r 0.93 on the mm; 1+ mm over the game:
  forecast 3, game 3, both 2. Too few to calibrate, and the archive is the same model family's analysis.
- **A calibration is needed before the gain can be claimed live.** With a season of logged forecasts: the share of
  forecast 1+ mm games that were 1+ mm, by lead time; if under about two in three, raise the live cut or scale the
  flag by that share. Thursday's build reads a 3-day forecast, Sunday morning's a same-day one: the number would
  step between builds, like the ranks.
- Next week's row must not carry rain (a 7-day rain forecast is noise); the registered form is this week only.

## 6. What a switch-on needs (not done here; the off-season job)

1. **Owner's word**, then `RAIN_X_POS = ("WR", "TE")` (or `("WR",)`). The tag changes, so today's walk-forward files
   and exports are refused until rebuilt: by design.
2. **`rain_mm` in the feature store as a flag-only column.** `fsg/champ.py` `STORED` gains `rain_mm` at the switched
   positions; `dev/bakeoff/data.build` and the scorer's column list must drop it after the derived inputs are made
   (a new "flag only" list, like `CHAMPION_ONLY`), so no member reads raw rain as a flat column and RB's pooled
   member keeps its pinned columns (`train_blend.H5_COLS_SHA`).
3. **History rows.** The packed rows (`data/training/rows_2020..2025`) have no rain: `fsg/champ.py` joins
   `game_wx.rain_at` by game (or a repack); `matrix.PACK_KEYS` gains `rain_mm`; `own_model.FIELDS_VERSION` 17 → 18.
4. **Live row.** This week: already there through `features.rain_row` once the switch is on. Next week's row: set
   `rain_mm` to None (one line and a test). `blend_live`'s fast-state version bumped; the guards need no change.
5. **Rebuild locally, off and on, from the same raw files** (`scripts/dev/rzfix/rebuild_blend.sh`'s sequence):
   champion walk, feature store 2020-26, labels, matrices, WR's and TE's walk-forward files from scratch
   (`blendfix/rebuild_wf.py`), exports (`train_blend.py current`), `train_weekly.py _step verify`, a week's replay.
   That is the full check: score the two files against each other with every view (`own_views`).
6. **After the code is on main:** stores to `blend-train` (`train_weekly.py save-store`), then the training run.
   Never before the merge (main's code would extend the new files with the old inputs).
7. **Forecast log kept for the season** (`.cache/wx_forecasts.json`; it needs keeping across CI runs, e.g. in the
   ledger's signals), and section 5's calibration before the first live week.
8. Full check after 4 graded weeks: 1+ mm rows, lead receivers, Thursday against Sunday builds.

## 7. Dropped, and open

- Dropped: heavy-only (too rare, hurts TE), the catch-rate product (the primary again), the two-band form (light
  rain adds nothing), RB through the Blend's member (level).
- Open: rain during the game is the stronger signal (section 2); a forecast for the game's three hours instead of
  the hour before kickoff, tested once forecasts are logged for a season. RB touchdowns in rain (−0.14 a game,
  z −4.9): a Base input × the implied total, or the first report's layer, at the red-zone-weight job. Snow at WR
  (25 games) at season end. QB in rain (first report: −1.29 in 1+ mm, z −1.0) untested here.
