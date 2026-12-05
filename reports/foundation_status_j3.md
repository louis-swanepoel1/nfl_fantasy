## Phase 2 job 3 (Champion parity and row universe)
- **Status:** complete (5 Dec 2026). Files: `scripts/fsg/champ.py`, `tests/test_fs_champ.py` (20 tests), `tests/fixtures/fs_champ/` (9 small files: Kansas City 2025 Weeks 1-5, the Week 5 rows as packed). `python3 -m unittest tests.test_fs_champ tests.test_features_store tests.test_fs_facts`: 85 tests OK, numpy hidden included (after the review fixes).
- **What it adds:** the pw universe (`@universe("pw")`): the champion's rows exactly (`in_champ = 1`, calibrate.load_rows' rows: packed seasons + 2026 Weeks 2-11) plus Week 1 rows (`in_champ = 0`); group `legacy` (81 columns, the champion's own names, full precision; per position QB 15, RB 60, WR 56, TE 46, K 7, DEF 4); group `unplayed` (`a_unplayed_before`, every position).
- **How:** the champion's rows (matrix's packed/cached rows) have their own fields removed and rebuilt by `own_model.ensure_fields` (FIELDS_VERSION 13) with the History of the champion's offline path; they enter the facts as source `champ` (pregame, utc = kickoff - 90 min) via `champ.attach(facts, seasons)` (the universe calls it when missing). `champ.week_rows_live(U, s, w)` wraps `matrix.week_rows` the same way for job 9.
- **T6 on the cache** (`python3 scripts/fsg/champ.py parity 2020-2026 --out FILE`; reference = calibrate.load_rows + own_model_eval.history_from_cache + own_model.add_fields; store side built and read back through features_store):

| Season | Rows | Keys equal | Max abs diff | Cells | Store s | Ref s |
|---|---|---|---|---|---|---|
| 2020 | 7,424 | yes | 0.0 | 326,036 | 10.0 | 1.8 |
| 2021 | 8,607 | yes | 0.0 | 381,633 | 5.8 | 2.5 |
| 2022 | 8,599 | yes | 0.0 | 382,490 | 7.0 | 3.7 |
| 2023 | 8,336 | yes | 0.0 | 367,467 | 5.8 | 3.5 |
| 2024 | 8,293 | yes | 0.0 | 362,815 | 5.1 | 3.6 |
| 2025 | 8,524 | yes | 0.0 | 376,331 | 6.7 | 3.9 |
| 2026 | 4,577 | yes | 0.0 | 201,661 | 3.1 | 2.3 |

  Total 54,360 rows (the champion's count). Peak memory 0.8 GB; shared reference load 5 s.
- **Week 1 rows:** see review fix 3 below (the first version's counts are its "before" column). `a_unplayed_before` is 0 on every history row, as it should be.
- **Deliberate breaks (each restored):** no strip of stale champion fields fails `test_stale_champion_fields_are_rebuilt`; records dated after kickoff fail the parity tests.
- **Decisions:** the module docstring of `scripts/fsg/champ.py` (7 items, then the Phase 3 list).
- **Review fixes (5 Dec 2026):**
  1. *Rebuild hash.* The legacy group hash now folds in a sha256 of every row file the champion reads (packed seasons, the current season's cached weeks to LAST_WEEK) and the source of matrix.py, own_model.py, news.py, status.py, sources.py and every scripts/ module they import, transitively (`champ.use_config`, run at import for the default Config). Guard: `TestRowFilesRebuild.test_rewritten_rows_rebuild` (`vol` + 5 in the fixture's `rows_2025.json.gz` rebuilds and reads back + 5), `test_group_hash_covers_the_matrix_code`. Limitation: per group, not per season, so one season's file rebuilds every season's legacy part.
  2. *Live keys.* `week_rows_live` now keys through `Champion.keyed` (the name lookup included), so an id-less kicker gets his gsis live as in history. Guard: `TestLiveKeys.test_idless_kicker_same_key`.
  3. *Week 1 universe.* Week 1 rows are now each team's Week 1 roster at QB/RB/WR/TE (status ACT, INA, RES or EXE; rookies included; no cut, practice-squad or retired players), one kicker from the depth chart dated before kickoff (lowest depth; none on the chart: the roster's one ACT/INA kicker, else no K row) and the defense (decision 5 in the module docstring, which also says why roster membership is not a game-day leak). No column exposes a Week 1 reserve-list status (the own week's roster status is blocked; job 8 owns status columns). Guards: `TestUniverse.test_week1_rows`, `test_week1_no_kicker_on_the_chart`, `test_week1_legacy_null_and_build`. Week 1 rows (real facts), before -> after, and Week 2 champion rows with a Week 1 row after:

| Season | Before | After | QB/RB/WR/TE/K/DEF after | On RES/INA/EXE | Teams without one K | Week 2 rows with a Week 1 row |
|---|---|---|---|---|---|---|
| 2020 | 428 | 628 | 84/149/213/118/32/32 | 101 | 0 | 342 of 342 |
| 2021 | 432 | 654 | 86/154/215/135/32/32 | 142 | 0 | 383 of 384 |
| 2022 | 450 | 664 | 85/153/229/133/32/32 | 154 | 0 | 382 of 382 |
| 2023 | 417 | 648 | 84/146/223/132/31/32 | 144 | 1 (LAC: kicker listed as P) | 376 of 377 |
| 2024 | 434 | 633 | 84/140/222/123/32/32 | 119 | 0 | 369 of 369 |
| 2025 | 483 | 639 | 85/149/216/125/32/32 | 124 | 0 (before: 4 none, 2 two) | 375 of 376 (before 342) |
| 2026 | 504 | 670 | 95/141/222/148/32/32 | 154 | 0 | 381 of 381 |

  The 2025 miss is Bo Melton (the roster lists him DB; Sleeper, the champion's source, WR).
  4. *Documented for Phase 3* (module docstring): history values not known before kickoff: `wind`, `cold` (as-played weather; live a forecast); `dome` (a retractable roof's actual state; live the schedule default); `implied`, `spread`, `total`, `li`, `opp_implied` (closing lines) and what is built on them (`snap_x_imp`, `opp_x_imp`, `om_opp_x_imp`, `om_xpts_imp_q`, `om_xpts_imp_cq`, `om_k_imp2`, K/DEF `model`); `xfp`, `yac`, `broken`, `drops`, `rz`, `gl` (last week always present in history, live may be a week short). `Champion.history` is a second copy of `own_model_eval.history_from_cache`, guarded only by the manual parity run (a shared module needs an edit outside this job). 2026 stops at calibrate's `LAST_WEEK` (11).
  After the fixes, T6 re-run for 2025 and 2026: keys equal, max abs diff 0.0 (376,331 and 201,661 cells). Each fix's guard was shown to fail with the fix reverted.
- **Changes wanted in shared files (not made):** a per-(group, season) hook in `features_store` (e.g. `describe_group(group, season_hash=fn)` with fn(season) folded into `_fresh`), so a changed row file rebuilds only its season; and a group-level code-hash hook instead of champ.py folding into its features' `src_hash`.
- **Resume / check:** `cd /home/user/nfl_fantasy/.claude/worktrees/fj3 && git pull -q origin claude/foundation-p2-j3 && python3 -m unittest tests.test_fs_champ -v`.
