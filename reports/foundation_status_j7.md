# Foundation Phase 2, job 7 (Scheme and play callers): status

- **Branch:** `claude/foundation-p2-j7` (worktree `.claude/worktrees/fj7`). **Status:** complete (5 Dec 2026).
- **Files:** `scripts/fs_facts_scheme.py` (facts), `scripts/fsg/scheme.py` (features), `tests/test_fs_scheme.py`
  (25 tests), `tests/fixtures/fs_scheme/` (one hand-counted game: play-by-play, participation, FTN; a 2019
  play-caller list and games.csv). Decisions: the two module docstrings.
- **Tests:** `python3 -m unittest tests.test_fs_scheme tests.test_features_store tests.test_fs_facts`: 90 OK, numpy
  hidden too.
- **Real data:** T1 and T2 on 2025 (tw groups, Weeks 1, 2, 4, 9, 13, 18) through the store's checkers: clean (63 s, 71 s).
- **Deliberate break:** participation made known the week after each game (`records()`, known = (s, w)) fails
  `test_measured_this_season_never_served` and `test_records_known`; restored, `__pycache__` deleted.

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

## The estimate (out of sample, 2023-25, 1,471 defense-weeks with 40+ labelled plays to date)
| | R^2 | corr |
|---|---|---|
| `d_man_est` | 0.209 | 0.468 |
| `d_man_prior` | 0.193 | 0.451 |
| `d_sh1_est` | 0.132 | 0.401 |
| `d_sh1_prior` | 0.218 | 0.487 |
Gain over the prior: man +0.016, sh1 -0.086 (under 0.05: stored all the same, numbers in the manifest's group
metadata). Per season, man est: 2023 0.05, 2024 0.26, 2025 0.32 (2023 is the label change). `RIDGE` (100) and
`FTN_MIN_SEASONS` (2) were set after seeing the 2020-25 results (with one FTN season to fit on, 2023 read -0.22),
so the numbers are a little optimistic. Reproduce: `python3 scripts/fs_facts_scheme.py quality 2023 2024 2025`.

## Receiver splits (2026, receivers with a 2026 FTN target)
465 active RB/WR/TE; 382 with labelled targets before 2026; **207 with 30+ labelled targets against both man and
zone** (RB 41, WR 111, TE 55); 246 with 15+ on each side. Below that the split is shrunk toward 0 (his overall).

## A 2026 live row
`d_man_ps`, `d_sh1_ps`, shells, blitz, box, personnel `_ps` and `t_pers_*_ps`: 2025 participation. `d_dpc_*`: the
hand-kept list's caller for the game (fallback: the last game's), career rates from 2018-25 participation, pass
allowed from play-by-play including 2026. `d_ftn_*`, `t_ftn_*`, `p_ftn_*`: FTN 2026 (lag 1 week, 2 on a short week)
and 2025. `d_man_prior`: weights fitted on 2019-25. `d_man_est`: from Week 2, fitted on 2019-25 defense-weeks, live
play-by-play, PFR and FTN inputs; `d_man_best` = est (Week 1: prior); `d_man_src` 1 (Week 1: 2 same caller, 3
caller's history, 5 team's last season under another caller). Receiver and QB splits, route mix, route share: 2018-25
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
