## Phase 2 job 3 (Champion parity and row universe)
- **Status:** complete (5 Dec 2026). Files: `scripts/fsg/champ.py`, `tests/test_fs_champ.py` (16 tests), `tests/fixtures/fs_champ/` (9 small files: Kansas City 2025 Weeks 1-5, the Week 5 rows as packed). `python3 -m unittest tests.test_fs_champ tests.test_features_store tests.test_fs_facts`: 81 tests OK, numpy hidden included.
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
- **Week 1 rows** (real facts: schedule, player_stats, team_stats, depth): 2020 428, 2021 432, 2022 450, 2023 417, 2024 434, 2025 483, 2026 504 (32 defenses each). `a_unplayed_before` is 0 on every history row, as it should be.
- **Deliberate breaks (each restored):** no strip of stale champion fields fails `test_stale_champion_fields_are_rebuilt`; records dated after kickoff fail the parity tests.
- **Decisions:** the module docstring of `scripts/fsg/champ.py` (7 items). Flag for Phase 3: legacy `wind`/`cold` are as-played weather in history (the champion's own train/serve difference).
- **Changes wanted in shared files (not made):** a group-hash hook in `features_store` (e.g. `describe_group(group, code_hash=...)` folded into `group_hash`) instead of champ.py folding the champion's code hash into its features' `src_hash`; with it, a data hash of the row files too.
- **Resume / check:** `cd /home/user/nfl_fantasy/.claude/worktrees/fj3 && git pull -q origin claude/foundation-p2-j3 && python3 -m unittest tests.test_fs_champ -v`.
