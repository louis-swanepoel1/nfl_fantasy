# Sim and range parameters refitted on pre-kickoff projections (23 Dec 2026)

Owner, 23 Dec 2026 (option card): "Refit both now". A fact fix. Finding: `reports/play_chance_calib.md` §6
(branch `claude/play-chance-calib`). Code: `scripts/sim_fit.py`, `scripts/research_ranges.py`,
`scripts/research_odds_cover.py`; test `tests/test_sim_refit.py` (in the deploy gate).

## 1. What was wrong
- **`data/sim_params.json`:** `sim_fit.py params` fitted on `.cache/sim_proj.json`, the matrix's walk-forward value.
  The matrix reads the row's `sleeper`, Sleeper's projection as stored **after** the game: about 0 for a man who sat.
  So every sitter fell into the lowest projection level: an RB or WR projected under 3 was capped at 61% to play in
  `sim.play_prob` (matchup odds, league odds, win lineups), and every level above it read about 0% to sit.
- **`data/range_params.json`:** not leaked (our own model's mean), but a player on a reserve list has no
  injury-report line, so he counted as "no listing, sat": an RB projected 3-6 read 23.5% to sit.

## 2. The pre-kickoff projection (`sim_fit.pregame_projections`)
One precedence per row, each a number known before his kickoff:

| Season | Source | Rows |
|---|---|---|
| 2020 | `recent`: a + b x his points a game before the week (a, b per position: our own mean on points a game, both pre-kickoff). K and DEF rows carry no points a game: the position's mean of our own numbers | 7,375 |
| 2021-25 | `own`: the Base model's walk-forward mean (`own_model_eval.walk`, no median shift, fitted on earlier weeks only, every row's `sleeper` blanked first) | 39,308 |
| 2026 W2-12 | `own` | 5,162 |
| any week the ledger covers in full | `ledger`: the mean the board froze before kickoff (`ledger.pregame_entries`) | 0 today |

- 2020 carries 2% of a 2026 fit (`sim.SEASON_SHARE`), so the fallback hardly matters.
- **A week counts only when our own model walked it** (the whole player pool). The ledger holds rostered and shown
  players only, so its rows alone would be a picked sample: 2026 Weeks 13-16 wait for `calibrate.LAST_WEEK` to
  move.
- **One source per week** (review N3): the ledger's number is the served mean (the Blend's at RB, WR and TE), our
  own is the Base model's, and their levels differ, so a week takes the ledger only when it holds every walked row
  of it; a part-covered week stays on our own mean. No week qualifies today (the first run mixed in one ledger
  row, a DEF in 2026 Week 12 at 8.8; it is the Base number now).
- **Reserve lists:** a row whose nflverse weekly roster status that week is not ACT or INA is ruled out (chance 0;
  `sim_fit.reserve_status`, the registered amendment of `pcalib/frame.py`): 5,261 sim rows, 4,458 range rows.
- Fitted through 2026 Week 12 (was Week 11): the weeks the walk covers.

## 3. Guards (a refit can't leak again)
- `sim_fit.POST_GAME_FIELDS` (`sleeper`, `actual`, `played`, any other key with "sleeper" but the id);
  `pregame_pick` reads only `pregame_view(row)`, and `own_means` blanks `sleeper` on every row before the model.
- A projection is `[value, source]` with source in `ledger`, `own`, `recent`. `sim_fit.attach` raises `LeakError`
  on anything else: the old `sim_proj.json` (plain numbers) is refused. `leaked_ok=True` lets a benchmark read it;
  such rows carry `src: "leaked"` and `write_params` (both scripts: `require_pregame`) refuses them.
- Both files record what they were fitted on (`fitted.projection`, `fitted.reserve_out`); the test reads it.
- `sim_fit.py` and `research_ranges.py` take `--work` (projection cache and results); `research_ranges.py ownrows`
  writes only the rows `params` reads (one walk), so the range file can be refitted without the long `prep`.
- **Now fail loudly until moved to the pre-kickoff file** (research only, no live output):
  `league_backtest.py`, `research_win_lineup.py`, `scripts/dev/stage4/odds.py` (they pass `sim_proj.json` to `attach`).

## 4. Parameters, before → after
Chance that a player with no listing sits, by projection level (`dnp`, the cap in `sim.play_prob`):

| `sim_params.json` | Before | After |
|---|---|---|
| QB 0 / 8 / 12+ | 80.4 / 0.3 / 0.0% | 0.0 / 0.0 / 0.0% (too few rows: no cap, see below) |
| RB 0 / 3 / 6 / 9 / 12 / 15 / 19 | 39.4 / 1.4 / 0.6 / 0.1 / 0.7 / 0.0 / 0.0% | 16.9 / 7.7 / 2.1 / 0.3 / 0.0 / 0.0 / 0.0% |
| WR 0 / 3 / 6 / 9 / 12 / 15 / 19 | 39.3 / 5.6 / 0.4 / 0.0 / 0.5 / 0.0 / 2.6% | 17.5 / 3.3 / 0.5 / 0.8 / 0.0 / 0.0 / 0.0% |
| TE 0 / 3 / 6 / 9 / 12 | 14.4 / 0.5 / 0.1 / 0.6 / 0.0% | 4.9 / 1.1 / 0.1 / 0.0 / 0.2% |
| K 0 / 7.5 / 9 | 7.1 / 4.3 / 1.1% | 0.0 / 0.0 / 0.0% (too few rows: no cap) |
| DEF 0 / 6 / 8 | 0.6 / 0.5 / 0.0% | 0.0 / 0.0 / 0.0% |

| `range_params.json` | Before | After |
|---|---|---|
| RB 0 / 3 / 6 / 9 / 12 / 15 / 19 | 33.2 / 23.5 / 11.4 / 2.7 / 0.7 / 0.3 / 0.1% | 17.0 / 7.8 / 2.1 / 0.2 / 0.0 / 0.0 / 0.0% |
| WR 0 / 3 / 6 / 9 / 12 / 15 / 19 | 42.4 / 17.8 / 4.7 / 1.4 / 0.1 / 0.0 / 0.1% | 17.5 / 3.3 / 0.5 / 0.8 / 0.0 / 0.0 / 0.0% |
| TE 0 / 3 / 6 / 9 / 12 | 14.2 / 7.8 / 1.2 / 0.3 / 0.2% | 4.9 / 1.0 / 0.1 / 0.0 / 0.2% |
| QB 0 / 8 / 12+ | 0.0 / 50.0 / 0.0% | 0.0 / 0.0 / 0.0% (the 50% came from 4 rows) |
| K, DEF | 0.0% | 0.0% (their quantiles moved slightly: Week 12 added) |

Served cap, chance to play with no listing (sim file): RB projected 2: 63% → 84%, 5: 98.7% → 93.1%, 8: 99.5% → 98.3%,
12+: 99.6% → 99.9%. WR 2: 61.5% → 83.4%, 5: 95.3% → 97.1%, 8+: level. TE 2: 89% → 96%. QB 5: 56% → 100%, 12: 99.8% → 100%.
K 6: 92.9% → 100%, 8: 95.2% → 100%, 10: 99.0% → 100%. DEF 5: 99.4% → 100%.

- **A thin level can't set a cap** (review N1; `sim.fit`, `MIN_SURE_ROWS` 30, `MIN_SURE_SEASONS` 2, a season
  counting at `SURE_SEASON_ROWS` 5+; stated, not derived): the cap is learned only from rows served 99%+ to play.
  A level short of that reads the position's pooled rate under the same test, else 0. QB has 98 such rows (94 of
  2020, 4 of 2021: a QB's chance is his chance to start, rarely 99%) and K 32 (all 2020, one flat projection),
  so both read no cap; before this floor the first refit gave QB 8.3 / 4.7% and K 0 / 3.1 / 0% from those rows.
  A QB's and a kicker's own chance (starter chance, `kdef.team_kickers`) carries the risk. The same code fits the
  range file: its QB 50% at 8-12 (4 rows) is gone. RB, WR, TE and DEF levels all pass (the thinnest, RB 19+, has
  244 rows over 7 seasons) and are unchanged by the floor.
- **The honest low-level number is 83-84%, not the 98% the leak note estimated.** That note priced a sitter at his
  points a game in the games he played; our own model knows he has been a scratch. Of the unlisted RBs projected
  under 3 who sat (304 of 1,418, 2021-26), 225 were game-day inactives and only 22% had played the week before
  (71% of those who played had). WR the same (425 of 2,391; 26% v 72%). At 9+ points 4 of 2,283 RBs and 7 of
  3,321 WRs sat.
- **Healthy distributions moved a little** in the sim file, because its projection is now our own mean instead of
  the matrix's (they now match the range file's, plus 2020): e.g. RB projected 5: p10/p50/p90 0.1/4.4/12.6 →
  0.0/3.5/11.7; RB 12: 3.8/10.6/22.5 → 3.6/10.7/22.9; WR 12: 3.2/10.8/22.8 → 3.1/10.6/22.6; TE 8: 1.2/6.6/14.8 →
  2.0/6.9/16.3; DEF 7: −0.6/6.4/16.0 → −0.6/5.5/15.4; QB 18+: level. Bucket centres and counts move with them.
- **Correlations** (`corr`, refitted on the new rows at the kept scale 1.0): mean |change| 0.014; largest
  same-team TE-TE 0.126 → 0.066, opponents RB-RB −0.094 → −0.041, same-team RB-RB −0.051 → −0.085.
- **Kept, not refitted** (`sim_fit.py params` reads them from the last `tune`): `spread` (QB 1, RB 1, WR 1, TE 0.9,
  K 1, DEF 1.1), `corr_scale` 1.0 and **`lineup_dnp_factor` 0.08**. On the clean rows the factor reads 0.064 (2025
  lineups: 1,398 starters, 3 sat, 46.9 expected); on the leaked rows 0.067. Immaterial; a `tune` rerun would write
  0.06. `sim.FA_COVER_SHARE` 0.32 untouched.

## 5. Calibration, before → after
**Matchup odds** (`research_odds_cover.py calibrate --proj ... --fit leaked|pregame`, 2,000 draws): 300 league
matchups 2023-26, Weeks 2-14 (2026 to Week 12). Both arms play the same pre-kickoff lineups and values (reserve
lists out); "before" fits the distributions as the old live file was fitted (leaked rows, old correlations).
Paired by matchup, + = after better.

| Path | Brier before → after | gain (z) | 2026 z | Log loss | Median-game Brier (z) | Team mean − actual |
|---|---|---|---|---|---|---|
| Final lineups, bench and free-agent cover (live matchup path) | 0.2345 → 0.2328 | +0.0017 (+0.9) | −0.4 | 0.6585 → 0.6551 (z +0.9) | 0.2318 → 0.2312 (+0.5) | −3.7 → −4.2 |
| Final lineups, no cover (old path) | 0.2332 → 0.2315 | +0.0017 (+0.9) | −0.4 | 0.6563 → 0.6529 (z +0.8) | 0.2311 → 0.2299 (+0.9) | −1.5 → −2.0 |
| Best lineup before news, covers | 0.2429 → 0.2428 | +0.0001 (+0.1) | −0.3 | 0.6783 → 0.6782 | 0.2345 → 0.2341 (+0.3) | −3.5 → −4.0 |
| Best lineup before news, raw chance (league odds) | 0.2435 → 0.2431 | +0.0003 (+0.2) | −0.3 | 0.6794 → 0.6789 | 0.2354 → 0.2351 (+0.2) | −4.9 → −5.4 |

- The "after" arm was rerun with the QB/K floor in (the numbers above; they moved in the 4th decimal).
- Not worse anywhere (every z ≥ −1; pooled level to slightly better, 2026 level).
- **Team means read about half a point lower** (3.7 → 4.2 low on the live path): mid-level players (RB 3-9) now
  carry their honest 2-8% chance to sit. The 6.5-point gap in `reports/odds_doubtful_cover.md` was measured on the
  leaked rows, where a sitter's own value read about 0.
- Free-agent covers named per matchup: 6.4 → 7.5 (more starters under the cap at the mid levels); bench cover share
  (1 − 0.08) unchanged.
- **Wide ledger:** it holds no scored regular-season game (it started in Week 14; Weeks 15-16 hold only the owner's
  two playoff matchups), and its published odds can't be replayed without a live build. Nothing to score yet.

**Ranges** (walk-forward `sim.fit` on our own mean, `sim.player_quantiles`, 2022-26, rows projected 3+; reserve-list
rows out, as a live board rules them out; pinball loss at p10 + p90, + = after better):

| Position | n | Below p10 before → after | Above p90 | Pinball gain (z) | 2026 z |
|---|---|---|---|---|---|
| RB | 5,218 | 3.5% → 6.7% | 11.2% → 10.6% | +0.0124 (+4.6) | +1.8 |
| WR | 8,632 | 4.0% → 4.7% | 10.6% → 10.1% | +0.0012 (+0.7) | −0.1 |
| TE | 3,178 | 4.3% → 7.5% | 10.9% → 10.7% | +0.0007 (+0.4) | −0.1 |
| QB / K / DEF | 2,263 / 2,186 / 2,226 | 6.8 / 7.2 / 10.1% | 11.3 / 11.2 / 9.6% | 0 (unchanged) | 0 |

- Better or level at every position (row-level SEs, not clustered). Below-p10 reads under 10% because a low
  player's p10 is 0 and a zero is not below it.
- Counting reserve-list rows as surprise zeros (the old scoring set) the new file scores worse (RB z −3.6, WR −2.2,
  TE −2.2), as it must: those zeros are the ones a live board already shows as out.
- The sim file's own check (`sim_fit.coverage`, kept spread, all positions): 2025 below p10 8.7% → 7.5%, above p90
  10.3% → 10.4%; 2026 Weeks 2-12 8.0% → 7.4%, 10.2% → 10.2%. TE 2025 above p90 12.0% → 13.5% is the widest miss
  (its spread 0.9 was tuned on the leaked rows; a `tune` rerun is the follow-up).

## 6. Left open
- **Follow-up: rerun `sim_fit.py tune`** on the pre-kickoff rows (spread, `lineup_dnp_factor`, correlation scale; not rerun now, kept values, §4): expect the factor at 0.06 and check TE's spread 0.9.
- A roster-less row (no weekly roster line at all: 54 RB and 106 WR low-level sitters) still counts as a sitter;
  the registered rule rules out only a known reserve status.
- Extend to 2026 Weeks 13-16 when `calibrate.LAST_WEEK` moves.
