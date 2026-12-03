# Hurt in the game just played, later weeks: the rerun on a point-in-time level (3 Dec 2026)

Script: `scripts/research_hurt_later_rerun.py` (rule, level and diagnostics named in its docstring and committed before any result, `42e008e`). Numbers: `reports/research_hurt_later_rerun.json`. Nothing is wired.

## The answer

**No. The family curve for every injury, times one return-level constant, does not pass.** On a level built only from what a board had the day after the game, it is level with today's rule on absolute error (−0.14%, z −0.18) and ahead on squared error by less than 2 SE (+3.3%, z 1.64). `protocol.verdict` gives no path on either score, with tight ends in or held out. Tight ends lose on both scores, as before.

**The leak was real and it carried the first run's result.** 733 of the 800 test rows read an expert-rank scrape dated after the day after the game he left. With the ranks re-dated, the level of these players rises from 6.63 to 7.57 a week (they scored 5.44); for the players week W's report then ruled Out, from 5.71 to 7.47 (they scored 3.95). The first run's squared-error gain of +8.6% (z 3.0) is reproduced on the leaky level and falls to +3.3% (z 1.6) on the point-in-time one. Without the constant, the family for every injury now loses on absolute error (−4.1%, z −2.8).

## Results: the one rule against today's rule

Rule: later weeks = level × the hurt family's chance of being back × k, every injury, every position. Today's rule: concussions the family, every other injury the Out curve joined to this week's chance. Level: point-in-time ("pit", below). 800 player-weeks, 2021–26, mean of weeks W+1 to 17; curves and k fitted on earlier seasons; paired SEs clustered by team-game; the no-change control is exactly 0 in every cell. "Pooled" is `protocol.pooled` (each season the same weight); the every-row figure is in the JSON (all: absolute +0.03%, z +0.04; squared +3.1%, z +1.73).

| Rows | n | Absolute error: pooled | z | Seasons won or tied | 2026 | Squared error: pooled | z | Seasons won or tied | 2026 | Bias a week, today → rule | `protocol.verdict` |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **All** | 800 | −0.14% | −0.18 | 5 of 6 | −1.64% (z −0.63) | +3.33% | +1.64 | 6 of 6 | +6.86% (z +1.04) | −0.26 → −0.05 | no path (absolute: not over 2 SE, worse on 2026; squared: not over 2 SE, watch list) |
| **Ex-TE** | 630 | +0.55% | +0.62 | 6 of 6 | −0.50% (z −0.17) | +4.47% | +1.94 | 6 of 6 | +7.79% (z +1.07) | −0.32 → −0.06 | no path (same reasons; squared on the watch list) |
| **TE** | 170 | −4.17% | −2.50 | 2 of 6 | −8.50% (z −1.38) | −7.05% | −2.08 | 3 of 6 | −7.77% (z −0.90) | −0.06 → −0.01 | no path; pooled and 2026 z under −1 |
| Concussion | 87 | −2.14% | −0.57 | 6 of 6 | −14.3% (z −0.97) | −9.09% | −1.39 | 5 of 6 | −44.5% (z −1.29) | −0.28 → −1.21 | no path (here only the constant changes) |
| Other injuries | 713 | −0.02% | −0.03 | 4 of 6 | −0.57% (z −0.22) | +5.10% | +2.43 | 6 of 6 | +10.3% (z +1.57) | −0.26 → +0.09 | absolute: no path; squared alone: 2-SE |

The primary stated both ways: all positions, no path; tight ends held out, no path.

Sound-path numbers, for the reviewer and owner (no reason is written here): pooled z and 2026 z are at or above −1 on both scores for all rows and ex-TE; the rows whose curve changes (other injuries) have z −0.03 and +2.43. Tight ends fail them (z −2.50 and −2.08 pooled), and concussions fail them on squared error (z −1.39, 2026 z −1.29).

By season, all rows, absolute then squared: 2021 −1.5% / +0.1%, 2022 +2.1% / +4.2%, 2023 +2.7% / +5.9%, 2024 −1.8% / −2.8%, 2025 −0.6% / +4.2%, 2026 −1.6% / +6.9%.

The constant k, rolling origin: 0.887, 0.819, 0.854, 0.873, 0.861, 0.850 (2021–26); 0.852 on every season. On the leaky level it was 0.98: the leaked ranks had already taken the return level out.

## Diagnostics (named before running; none is a candidate)

| | All: absolute | All: squared | Ex-TE: absolute | Ex-TE: squared | TE: absolute | TE: squared |
|---|---|---|---|---|---|---|
| **Primary** (pit level) | −0.14% (z −0.18) | +3.33% (z +1.64) | +0.55% (z +0.62) | +4.47% (z +1.94) | −4.17% (z −2.50) | −7.05% (z −2.08) |
| D1 first run's row, ranks re-dated only | −0.01% (z −0.01) | +3.39% (z +1.67) | +0.70% (z +0.80) | +4.51% (z +1.96) | −4.12% (z −2.49) | −6.69% (z −2.02) |
| D2 origin row rebuilt today, real week-W report | −0.09% (z −0.07) | +8.55% (z +2.79) | +0.99% (z +0.71) | +9.76% (z +2.82) | −6.28% (z −2.75) | −2.29% (z −0.69) |
| D3 the rule on the first run's level | −0.08% (z −0.07) | +8.55% (z +2.79) | +1.00% (z +0.72) | +9.76% (z +2.82) | −6.28% (z −2.75) | −2.30% (z −0.69) |
| D4 the family without the constant, pit level | −4.11% (z −2.76) | +1.25% (z +0.36) | −3.05% (z −1.81) | +3.12% (z +0.78) | −9.90% (z −3.48) | −14.5% (z −2.43) |
| Continuity: first run's primary (family, no constant, first run's level) | −0.02% (every row −0.07%, z −0.06) | +9.35% (every row +8.65%, z +2.97) | +1.21% | +10.7% | −7.04% | −2.73% |

- The first run reported −0.1% (z −0.07) and +8.6% (z +2.95) on 801 rows; this harness gives −0.07% (z −0.06) and +8.65% (z +2.97) on 800 (one row has no level here). The harness is the same; only the level moved.
- D1 against the primary: the ranks are the whole leak. The report and the depth chart barely move the result (level 7.63 with ranks re-dated alone, 7.57 with everything).
- D2 equals D3: rebuilding the rows today changes nothing, so the difference is not row drift.
- D4: on the honest level the family alone prices these players 0.84 a week too high. The constant is what brings it level.

## The leak audit

### 1. This test (closed here)

How the point-in-time level is enforced (`research_hurt_later_rerun.py`):
- **Ranks.** `scrape_asof` / `ecr_asof` / `redate`: the latest weekly and rest-of-season scrape dated no later than the day after his team's previous game, usable only if within `ecr_hist.MAX_AGE` of week W's game (the age the live lookup measures); the backfield share (`om_rb_esh`) is recomputed on his team's backs' re-dated ranks. The standard row takes the latest scrape before his week-W game's date (`own_model.py:1010-1012`).
- **Report.** `leftover_report`: week W's report rows are removed before `matrix.week_rows` and the volume model's `Ctx` are built. In their place: every stand-in case that week Out (QBs too), and a player Out or Doubtful for his team's previous game who did not play it, still Out. The expected-starter cache (`qb_context`) is rebuilt under the same report.
- **Depth chart.** `LagDepth`: the chart dated no later than that day (weekly charts: week W − 1's).
- **Fit.** `own_model` is fitted on the standard rows before (season, W), as a live build fits it; only the predicted row changes.

Counts on the 800 test rows:

| | Rows |
|---|---|
| Weekly rank scrape dated after the cut in the first run's row | 733 |
| Rest-of-season rank scrape dated after the cut | 733 |
| Weekly rank input actually different once re-dated | 638 |
| Point-in-time row with a usable scrape (the rest run on the model without ranks) | 738 |
| First run's row carried week W's ruling: Out / Doubtful / Questionable / no status | 268 / 30 / 200 / 302 |
| Depth rank different once lagged | 64 |

Level a later week (points), and what was scored:

| Listed on week W's report | Rows | First run | Ranks re-dated | Point-in-time | Scored |
|---|---|---|---|---|---|
| All | 800 | 6.63 | 7.63 | 7.57 | 5.44 |
| Out | 268 | 5.71 | 7.49 | 7.47 | 3.95 |
| Doubtful | 30 | 6.87 | 8.03 | 8.05 | 5.52 |
| Questionable | 200 | 7.23 | 8.21 | 8.10 | 6.61 |
| No game status | 302 | 7.02 | 7.32 | 7.25 | 5.99 |

Not closed, stated: week W+1's closing line is used for next week's game; the cases themselves are chosen with week W's report (the 1 Dec stand-in: he left early and is listed with an injury, body part from that report); the reserve lists were already read from earlier weeks' rosters.

### 2. The delivery factor (`scripts/delivery.py`, `scripts/research_delivery.py`)

**Against its own stated decision point (before this week's kickoff): no. Against a Monday or Tuesday board, where it is also served: yes, the same family of leak, and it moves the factor.**

- Level: the origin row's own_model inputs, `research_delivery.py:176` (`x0` from the cached rows, `:125`), so week W's ranks (`own_model.py:1010-1012`) and week W's report.
- Population: `research_delivery.py:232` reads week W's final listing; `:280` drops Out, Doubtful and reserve rows; `:305` keeps a chance of playing of 0.5+ (from the final report). A Monday board serves the factor to players week W's report will later rule out.
- Returner cell: `research_delivery.py:267` and `:282` (`om_back`, his first three team games back), inside the same population, so a returner counts only once week W's report expects him to play, and at week W's ranks. These cells are fitted and not served (`delivery.py:98-105` serves the pooled row).

Measured (D5, RB/WR/TE, 36,197 origin rows 2020–26, every season together; scored / published by weeks ahead):

| | +1 | +2 | +3 | +4 | +5 |
|---|---|---|---|---|---|
| As fitted: week-W report population, stored level | 0.917 | 0.892 | 0.867 | 0.847 | 0.840 |
| Same population, Monday level | 0.925 | 0.899 | 0.877 | 0.857 | 0.850 |
| Monday population, Monday level | 0.881 | 0.864 | 0.847 | 0.834 | 0.832 |
| Monday population, stored level | 0.886 | 0.869 | 0.849 | 0.835 | 0.834 |
| Returner cell, as fitted | 0.846 | 0.838 | 0.812 | 0.794 | 0.772 |
| Returner cell, Monday population and level | 0.720 | 0.738 | 0.728 | 0.729 | 0.732 |

- The served factor is 3.6 points too high next week and 0.8 at five weeks on a Monday population (0.917 → 0.881; 0.840 → 0.832). It is the population (who the final report removes), not the ranks: the Monday level alone moves it +0.8 to +1.0.
- The returner cell moves more (0.846 → 0.720 next week). It is not served.
- Scope: RB/WR/TE only (the served factor also pools QB and K: 0.919 … 0.847); a ratio on every season, not the rolling-origin adoption test; the Monday population leaves out every stand-in case (broader than Sleeper's Out). Adopted code is unchanged.

### 3. The return-curve tests (`scripts/returns_fit.py`)

**Ruled out before missing a game (`zero`): no.** The state is week W's own report (`returns_fit.py:126`, `season_rows`), which is the decision point; the level is the volume model's (`:682`, `:691`), which reads no expert ranks.

**Hurt in the game just played (`hurt`, 1 Dec): partly, and already declared.** The cases and the body part come from week W's report (`returns_fit.py:883`), which a Monday board doesn't have: the stand-in. The level is the volume model's (`:1016`, `:1027`): no ranks, but its `Ctx` carries week W's report (teammates out, `model.py:1805`; his own status, `model.py:993`). Not re-measured on its own: here the report and depth chart without the ranks move the level by 0.06 a week (7.63 → 7.57).

## Method

- Cases: the 1 Dec stand-in, unchanged (`returns_fit.HURT_DEF`, RB/WR/TE who left their last game early and are on week W's report), with a published row and a later game; 800 test rows 2021–26 and 161 from 2020 that only train the constant. Outcomes (weeks, points, 0 in a game missed) are the delivery job's rows.
- Published weeks as the board prices them: next week our model on that game, later weeks (next week + a neutral game) / 2 (`later_weeks.later_value`).
- Curves: `returns_fit.season_model` on the seasons before each one (2020: the curve fitted on 2020).
- k for season s: points scored ÷ (level × family chance) over the later weeks of the cases before s. 2020's level is an in-sample fit, so 2021's k (0.887) is a little high.
- Control: the no-change comparison is exactly 0 in every cell. The first run's level recomputed here differs from its stored rows by up to 0.98 points on single values (the stored rows are a day older than the model rows); the means agree (6.63) and its result is reproduced.
- Run: `build` 4 processes, about 7 minutes; `score` seconds; `dlv` about 7 minutes.

## What a reviewer should doubt

1. **The Monday level is 7.57 for players who scored 5.44.** On a Monday the "weekly" rank is last week's. That is what the live lookup returns, so it is the honest level, but it says the live board over-prices these players before any curve. The constant (0.85) absorbs part of it; a rank input that knows its age would be the direct fix. Not tested here.
2. **The left-over statuses are a rule of mine**, not recorded Sleeper data: every stand-in case Out, last game's Out and Doubtful non-players still Out. D1 shows the result does not depend on it.
3. **The stand-in** needs week W's report to find the cases, as on 1 Dec.
4. **Squared error still favours the rule** (+3.3%, z 1.64; other injuries +5.1%, z 2.43) and today's rule is 0.26 a week low. That is short of every path on the house objective.
5. **Concussions get worse with the constant** (bias −0.28 → −1.21): one constant for every injury is too low for the group already served by the family.
6. **The delivery numbers** are a ratio on all seasons for three positions, enough to say the factor moves, not an adoption test.
