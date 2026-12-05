# Foundation Phase 2, job 7 (Scheme and play callers): status

- **Branch:** `claude/foundation-p2-j7` (worktree `.claude/worktrees/fj7`). **Status:** complete (5 Dec 2026).
- **Files:** `scripts/fs_facts_scheme.py` (facts), `scripts/fsg/scheme.py` (features), `tests/test_fs_scheme.py`
  (30 tests), `tests/fixtures/fs_scheme/` (one hand-counted game: play-by-play, participation, FTN; a 2019
  play-caller list and games.csv). Decisions: the two module docstrings.
- **Tests:** `python3 -m unittest tests.test_fs_scheme tests.test_features_store tests.test_fs_facts`: 95 OK, numpy
  hidden too; `python3 -m unittest discover tests -p "test_fs*.py"`: 100 OK (the test gets the group through
  `FS.discover` and `sys.modules`, never executing it twice).
- **Real data:** T1 and T2 on 2025 (tw groups, Weeks 1, 2, 4, 9, 13, 18) through the store's checkers: clean (63 s, 71 s).
- **Deliberate break:** participation made known the week after each game (`records()`, known = (s, w)) fails
  `test_measured_this_season_never_served` and `test_records_known`; restored, `__pycache__` deleted. Review fixes (5 Dec): reverting the PFR
  counting fails `test_pfr_missing_newest_week`; "best" = the estimate whenever there is one fails
  `test_sh1_best_is_the_prior` and `test_man_best_follows_the_walk_forward`; restored.

## Facts (sources, class)
`scheme_pbp_def` (game, 2018-26), `scheme_part_def`, `scheme_part_off`, `scheme_part_player` (season_after, known
(s, 99), 2018-25), `scheme_oracle_def` (game; read only by the unusable oracle group), `scheme_ftn_def`,
`scheme_ftn_off`, `scheme_ftn_player` (ftn, 2022-26), `callers` (pregame, utc kickoff - 24 h, 2018-26). One pass a
season, 2-4 s and under 100 MB; cached in `.cache/fs_scheme/scheme_{s}.json.gz`. Fetched through `sources.Fetcher`:
participation 2018-25, FTN 2022-26, `all_playcallers.csv`, play-by-play 2018.

## Columns
tw: `scheme_def` 57 (`d_*`), `scheme_off` 31 (`t_*`), `scheme_oracle` 7 (`d_oo_*`, usable = false). pw:
`scheme_player` 37 (RB/WR/TE 32, QB 5). Interactions 4 (`x_cov_edge`, `x_cov_edge_tps`, `x_sh_edge`, `x_qb_cov`).
Every name starts with `scheme.PREFIXES`; no clash with `legacy`, `unplayed`, `role` in this tree (tested).

## The estimate: no measured gain, selection-sensitive
Out of sample, 2023-25, 1,471 defense-weeks with 40+ labelled plays to date (`python3 scripts/fs_facts_scheme.py
quality 2023 2024 2025`):

| | R^2 | corr |
|---|---|---|
| `d_man_est` | 0.209 | 0.468 |
| `d_man_prior` | 0.193 | 0.451 |
| `d_sh1_est` | 0.132 | 0.401 |
| `d_sh1_prior` | 0.218 | 0.487 |

Man's +0.016 appears only at `RIDGE` 100 (ridge 1/10/1000: -0.005/0.000/+0.001; `FTN_MIN_SEASONS` 1: -0.035);
single-high loses to the prior at every setting. `RIDGE` and `FTN_MIN_SEASONS` were set after seeing 2020-25.

Per season, walk-forward (`scheme.walk_forward`: each season's estimate fitted on the seasons before it, RIDGE 100,
every defense-week with 40+ labelled plays to date; R^2 against the season-to-date z):

| season | rows | man est | man prior | man gain | sh1 est | sh1 prior | sh1 gain |
|---|---|---|---|---|---|---|---|
| 2020 | 456 | 0.370 | 0.447 | -0.076 | 0.267 | 0.266 | +0.001 |
| 2021 | 489 | 0.501 | 0.247 | +0.253 | 0.231 | 0.136 | +0.095 |
| 2022 | 486 | 0.327 | 0.146 | +0.182 | 0.396 | 0.446 | -0.051 |
| 2023 | 492 | 0.045 | 0.086 | -0.040 | 0.110 | 0.059 | +0.050 |
| 2024 | 487 | 0.265 | 0.226 | +0.039 | -0.058 | 0.109 | -0.167 |
| 2025 | 492 | 0.315 | 0.267 | +0.048 | 0.344 | 0.494 | -0.150 |

**Rule (scheme.py decision 7b):** both estimate and prior columns are stored (the fit weighs them). `d_sh1_best`
is the prior. `d_man_best` is the estimate only when it beats the prior on pooled squared error over the seasons
before the row's (`est_wins`, computed inside the walk-forward, never with the row's season), else the prior.
On live data (5 Dec 2026) `d_man_best` resolves to: 2019-21 the prior (2019-20: no earlier estimate; 2021: 2020
lost), 2022-26 the estimate from Week 2 (Week 1: the prior). `d_man_src` is 1 exactly when `d_man_best` is the
estimate. Selection check: at ridge 1/10/1000 the rule picks the estimate for 2022-26/2022-26/2023-26 (pooled
2020-25 gain 0.050/0.054/0.024; 0.069 at 100), carried by 2021-22; on 2023-25 alone the gain is small.
Reproduce the table: `scheme.walk_forward(FS.AsOf(facts, 2026, 2), 2026, kind)` on the loaded facts.

## Receiver splits (2026, receivers with a 2026 FTN target)
465 active RB/WR/TE; 382 with labelled targets before 2026; 207 with 30+ labelled targets against both man and
zone (RB 41, WR 111, TE 55); 246 with 15+ on each side (counts for orientation only). There is no target cutoff:
shrinkage is continuous, the split times n / (n + 30) (`SPLIT_K`), so a receiver with 30 labelled targets on a
side keeps half his raw split. A receiver with no labelled targets gets 0 with `p_cov_n_man` = `p_cov_n_zone` = 0.

## Play callers
The rule stays: the list's record is dated kickoff - 24 h. In 2018-26 the defensive caller changes within a
team-season 25 times and the offensive caller 50 times; 9 of the 25 defensive changes coincide with a head-coach
change (in the same team-season; 6 in the same week). So at most about 75 team-game rows (the first game after
each change) could carry a change not knowable before kickoff (docstrings: `fs_facts_scheme` decision 6,
`callers_rows`).

## PFR blitz input (review fix)
Live, PFR's newest week can be missing. `pfr_blitz_dev` now counts dropbacks only over the team-weeks PFR has (team
and league alike), so a missing week no longer shrinks both rates; its memo keys carry the view's week in season.

## A 2026 live row
`d_man_ps`, `d_sh1_ps`, shells, blitz, box, personnel `_ps` and `t_pers_*_ps`: 2025 participation. `d_dpc_*`: the
hand-kept list's caller for the game (fallback: the last game's), career rates from 2018-25 participation, pass
allowed from play-by-play including 2026. `d_ftn_*`, `t_ftn_*`, `p_ftn_*`: FTN 2026 (lag 1 week, 2 on a short week)
and 2025. `d_man_prior`: weights fitted on 2019-25. `d_man_est`: from Week 2, fitted on 2019-25 defense-weeks, live
play-by-play, PFR and FTN inputs; `d_man_best` = est (the walk-forward picks it for 2026; Week 1: prior); `d_sh1_best` =
prior; `d_man_src` 1 (Week 1: 2 same caller, 3 caller's history, 5 team's last season under another caller). Receiver and QB splits, route mix, route share: 2018-25
participation. Oracle columns: null.

## Not done / for integration
- Not built (duplicates of job 6 or need another group): `o_def_by_depth/loc/slot` (job 6), `x_cov_edge_share`
  (needs the player group's target share: a formula for job 10), `x_qb_cov` on receivers' rows (needs the expected
  QB). Measured-this-season usable columns are not stored (null by construction; see scheme.py decision 2).
- Shared-file change needed: `fs_facts.load` (or the `features_store build` CLI) should call
  `fs_facts_scheme.add(facts, range(2018, last + 1))` after `schedule` and `pfr_def` are loaded. Not made here.
- Live (job 9): FTN's `pulled` per game can be checked against kickoff; PFR's newest week lag.
- Blocked or missing: `pbp_participation_2026.csv` (404, as expected). Nothing else blocked.

## Resume
`cd /home/user/nfl_fantasy/.claude/worktrees/fj7 && git pull -q origin claude/foundation-p2-j7 && python3 -m unittest
tests.test_fs_scheme`.
