# Foundation rebuild: status

- **Phase:** 4, the champion check: **complete** (6 Dec 2026, branch `claude/foundation-p4`; see the Phase 4 block at the end and `reports/foundation_champion_check.md`). Earlier: phase 2, the feature store: **complete** (5 Dec 2026, branch `claude/foundation-p2`; see the job 10 block at the end and `reports/foundation_store.md`). Phase 1, inventory and design: complete (branch `claude/foundation-p1`, worktree `.claude/worktrees/foundation`).
- **Deliverable:** `reports/foundation_design.md`, sections 1-7 (inventory, scheme inputs, store schema, bake-off protocol, runtime plan, risks and questions, Phase 2 work list).
- **Done:** all seven sections; probes in `scripts/dev/foundation_probes/` (participation coverage by season, play-caller list, scheme persistence, URL checks, cache coverage).
- **Last commit:** "Foundation P1: section 7 and consistency pass" (see `git log -1`).
- **Next step:** Phase 3 (the bake-off): see "Phase 3 starts with" in the job 10 block at the end. (Phase 1's next step, the owner's answers on design 6.1, is recorded below.)

## Resume
- Phase 1 needs no resuming. To revise the design: `cd /home/user/nfl_fantasy/.claude/worktrees/foundation && git pull -q origin claude/foundation-p1`, edit `reports/foundation_design.md`, commit only `reports/foundation_*.md` and `scripts/dev/foundation_probes/`, push `claude/foundation-p1`.
- To re-run a probe: `python3 scripts/dev/foundation_probes/<name>.py` (network needed except `probe_cache.py`; `probe_scheme_persistence.py` downloads about 250 MB and takes a few minutes).
- Phase 2 (new agent per job): read `reports/foundation_brief.md`, then `reports/foundation_design.md` sections 3 and 7, then this file. Start a section "Phase 2" below with: job number, done, last commit, next step, the exact command to resume. Jobs run in the order 1 -> 2 -> {3, 4, 5} -> {6, 7, 8} -> 9 -> 10.
- Phase 1 wrote no model or feature-store code and touched nothing outside `reports/foundation_*.md` and `scripts/dev/foundation_probes/`.

## Phase 2 job 1 (Core)
- **Status:** complete, review findings fixed (5 Dec 2026). Files: `scripts/features_store.py`, `tests/fs_synth.py` (synthetic league, toy groups, the planted leaks, a scaled-up league), `tests/test_features_store.py` (38 tests). All pass, numpy hidden included.
- **Review fixes (all done; each test failed with its fix reverted, then restored):**
  1. Module-level caches can't defeat T1/T2: each side runs on `fresh_registry` (freshly executed group modules) and an empty memo; `view.memo` is the legitimate cache, scoped to the Facts object (`TestFreshModules`).
  2. `fold_mean` with a `fill` lacking a column and no `train` raises (`test_fold_fill_without_train_must_cover_every_column`).
  3. The group hash covers the module's whole file; `facts_through` carries `Facts(loader_version=...)` (`test_hash_covers_function_and_module_source`, `test_loader_version_rebuilds`).
  4. `read_table` reads only parts whose group and hash match the manifest; `build` deletes parts of unregistered groups; `matrix` refuses a column no current part holds (`test_old_group_parts_never_read`).
  5. One UTC format (`canon_utc`): offsets converted, date-only and naive times refused (`test_utc_canonical`).
  6. `Facts.add` refuses post-game records known before their own week and pre-game/report/snapshot records without `utc` (`test_add_validates_known_and_utc`).
  7. Formulas may read `o_*`; a direct `d_*` is refused in formulas and `matrix` (`test_formula_over_opponent_and_defense_refused`).
  8. `matrix` fetches each column once per season and compiles formulas once: about 1.5 ms a column a season on 8,160 pw rows (`test_matrix_speed`, limit 25 ms).
  9. `legacy=True` features keep the champion's names and full precision (`test_legacy_full_precision_and_own_names`).
  10. T2 poisons text and booleans too; T1 removes same-week pre-game records not dated before kickoff (`test_text_leaks_caught`; hash test above).
  - Nits: banned tokens `sl`, `fpros` and the word `fantasypros`; `audit` flags `read_table("lb")`; unindexed `records()` is cached on the view as a tuple (`test_nits`).
- **For job 2 (facts):** `Facts(stamps={season: str}, loader_version="<facts code version>")`; every `pregame`/`report`/`snapshot` record needs `utc` (ISO with an offset or `Z`; date-only refused: choose a conservative time); post-game classes need `known >= (season, week)` when the record has those fields. `AsOf.records(source)` without `by` returns a tuple.
- **Decisions:** the module docstring of `scripts/features_store.py` (15 items; 13-15 new with the review fixes).
- **Review fixes (5 Dec 2026, done):** (1) bio: each player's earliest REG roster row, `known=(s, w)`, utc = his team's kickoff - 24 h (bye: the week's first kickoff - 24 h); a changed value (weight, position, ...) is a new record from its first week (`TestBio`). (2) depth: a snapshot serves every week it is the last before kickoff, so unplayed weeks all get the latest chart (`TestDepthUnplayed`). (3) `final` = 1 on report records (`test_injury_reports_are_final`). (4) docstring 4 (closing lines) and 6 (PFR a week fresher offline); the roster-status guard is by field in any source (`test_roster_status_guarded_by_field_in_any_source`); draft teams KAN -> KC etc. (`PFR_TEAM`, `test_draft_team_codes_are_the_stores`). Each test fails with its fix reverted.
- **API changes for jobs 3-8:** roster status fields renamed `roster_status`, `roster_status_abbr` (plain `status` is the report's); bio may hold several records per player-season (read `latest("bio", "pid", p)`), each with `week`; reports carry `final`; depth (2025+) repeats the latest snapshot under each unplayed week; `roster_rows(head, rows, files, season, games)`.
- **Real data after the fixes:** `load([2025])` 45 s, 2.6 GB peak: bio 3,412 records for 3,131 players (277 with an in-season change), 0 known before the player's first REG week, 0 of 84 late joiners visible in Week 1; 38,585 reports all `final`. 2026 depth (5 Dec): every team with an unplayed game in Weeks 13-18 has a chart.
- **Resume / check:** `cd /home/user/nfl_fantasy/.claude/worktrees/foundation && git pull -q origin claude/foundation-p2 && python3 -m unittest tests.test_features_store -v`. Not in any CI list yet (a later phase wires it in).

## Owner's answers on the design's questions (option cards, 5 Dec 2026)
- **Q1 training job:** yes. A separate weekly job may fit a tree or blend and save it as data; the build and site stay standard library.
- **Q2 2026 scheme:** yes. Carry last season, move with the play caller, estimate from blitz, box and what the defense allows; re-test February 2027.
- **Q4 play callers:** use the hand-kept list, keep a dated copy in the ledger each week, fall back to the last game's caller.
- **Q7 ties:** within 1 SE the simpler model wins (linear, then trees, then a blend).
- **Q3, Q5, Q6:** not asked; the design's recommendations stand (store not committed; Week 1 rows built and scored separately; ledger explanations by input group).

## Phase 2 job 2 (Facts)
- **Status:** complete (5 Dec 2026). Files: `scripts/fs_facts.py`, `tests/test_fs_facts.py` (27 tests), `tests/fixtures/fs_facts/` (27 small files: real rows of 2025 Weeks 4-6, Kansas City). All pass with `tests.test_features_store`, numpy hidden included.
- **API for jobs 3-10:** `fs_facts.load(seasons, sources=None, history=True, cache_dir=None, fetch=True, timings=None) -> Facts` (history: 2019 on, PFR 2018 on); `write_labels(seasons, root)` -> `lb_{s}.jsonl.gz`; `write_benchmarks(seasons, root, extra={"bm_champ": {(s, w, pid): v}})` -> `bm_{s}.jsonl.gz`; `labels(s)`, `benchmarks(s)`; `summary(facts, season)`; `fs_facts.add(facts, source, cls, rows)` (the guarded add, for later fact modules); `python3 scripts/fs_facts.py check 2025`.
- **Sources (class):** schedule (pregame, with the lines as `spread`/`total`, coaches, referee), results (game: scores, as-played weather, starting QBs), player_stats, team_stats, snaps, usage_ep (game), pfr_pass/rush/rec/def (lag1), ngs_pass/rush/rec (game), injuries (report: `status`, `practice`, `injury`, `final` = 1), rosters (roster_prev: `roster_status`, `roster_status_abbr`), bio (static, dated by the first REG roster week), draft (team in the store's codes), combine (static), depth (snapshot, one shape for both formats: group, slot, depth).
- **Deliberate breaks (each restored):** the report time after kickoff (`REPORT_LEAD` -1 h) fails `test_report_and_chart_before_kickoff_only`, `test_injuries_rosters_bio_draft_combine`, `test_same_rows`; game facts known a week early fails loading (`Facts.add` refuses) in every class that loads facts.
- **Real data (2025, cached, history 2018/19-2025):** load 53 s, 2.5 GB peak; per-source counts in the job's report. Labels match every 2025 champion row's `actual` (8,545 rows, 0 mismatches); `bm_sleeper` matches the rows' `sleeper` (7,777 rows, 0 mismatches). Added to the cache (new files only): 2019 season files, PFR 2018-19, `ngs_*.csv.gz`, `draft_picks.csv`, `combine.csv`.
- **Decisions:** the module docstring of `scripts/fs_facts.py` (12 items).
- **Resume / check:** `cd /home/user/nfl_fantasy/.claude/worktrees/foundation && git pull -q origin claude/foundation-p2 && python3 -m unittest tests.test_fs_facts tests.test_features_store -v`.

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

## Phase 2 job 4 (Player windows and profile)

- **Branch / worktree:** `claude/foundation-p2-j4`, `.claude/worktrees/fj4`.
- **Files:** `scripts/fsg/player.py` (group `player`), `tests/test_fs_player.py` (20 tests), `tests/fixtures/fs_player/hand.json`.
- **Done:** window engine (per-player state in `view.memo`, extended game by game, rebuilt when out of order or a lagged source arrives); S1, snaps, usage expected points, PFR and Next Gen Stats; pooled rates; source counts; games with the team and the expected QB; profile (age, size, combine, draft, experience); level and form variants via `own_model`.
- **Review trim (no metric dropped; only mechanical duplication):**
  - Windows l1 l4 s ps c h2 h4 (l2, l8 gone). Per-game means and rates at all 7; source counts and the EPA `_n` at l1 l4 s ps c.
  - One `_n` per distinct (numerator source, denominator), named `p_den_<denominator>[_w_<source>]_<w>_n`: 25 counts for 62 rates (the 33 old rates need 18). `RATE_N` (rate -> count) and `N_COLS` (column -> count column) are importable; the docstring table is checked against `RATE_N` by a test.
  - `_shr` only for the champion's shrunk rates (rec_pts_per_tgt, rush_pts_per_car, pts_per_opp, ybc/yaco/brk_per_car).
  - Registered only where the 2019-26 data has them: NGS passing QB, NGS rushing RB, NGS receiving WR TE, PFR passing QB, PFR receiving RB WR TE; return stats RB WR TE (punt return yards RB WR); `p_lvl_top`/`p_lvl_hiue` RB WR TE (own_model has no QB thresholds); `p_cmb_bench` RB WR TE.
  - Renamed off fsg/role.py's prefixes: `p_tgt_wq` -> `p_wq_tgt`, `p_tgt_per_snap` -> `p_targets_per_snap`; the group declares `PREFIX` and `FOREIGN_PREFIXES` (tested).
- **Nits:**
  - Form deviations (`p_form_dev2`, `p_form_odev2`, `p_form_hot`) are null with no games (3.4), tested.
  - `c` capped at the last 3 seasons (`CAREER_SEASONS`: this season and the two before), tested.
  - Averages and percentages pooled: PFR percentages -> drop_rate, pass_drop_rate (new), bad_throw_rate, pressure_rate; PFR contact averages -> ybc/yaco_per_car; PACR, RACR, NGS completion/catch rate, average rush yards, RYOE per attempt from their counts; CPOE, the other NGS averages and PFR's rating when targeted weighted by attempts, rush attempts, targets or receptions. Team shares (target_share, air_yards_share, wopr, offense_pct, st_pct) stay per-game means (the team's denominator is about constant and can't be recovered on a game where his count is 0); snap_share dropped as offense_pct's pooled twin.
- **Tests:** T1/T2 on the synthetic league (now with independent source gaps, a mid-season team change, QB targets); hand checks for each window type, the shared `_n`, pooled NGS averages, the career cap, a lagged source, a rookie, the profile, the QB count, the level variants; no exact duplicate columns per position on the synthetic league; declared prefixes; per-position sources. With `tests.test_features_store` and `tests.test_fs_facts`: 85 tests pass, also with numpy hidden. Deliberate breaks (cap at 10 seasons; form deviation 0) fail their tests.
- **Real data (2025, cached, `fetch=False`, scratch universe):** facts load 33 s, group build 34 s for 7,514 pw rows (was 49 s), peak 2.1 GB, part 11.1 MB gzipped (was 17.9 MB); `FS.validate` clean.
  - Columns 1,486 (was 2,292): QB 950 (was 1,619), RB 927, WR 934, TE 927 (1,569 each).
  - All-null: 0 at every position. One value only: QB 0, RB 0, WR 6, TE 25, all rare events in a single season (2-point runs, 40-yard runs, TE returns), none structurally empty.
  - Exact duplicates on 2025: QB 23, RB 9, WR 6, TE 25, none mechanical. Either a count from another source with the same coverage in history (snaps; PFR on every game with a pass, target or carry; these part live, when PFR's newest week lags), or small-sample coincidences (last-season windows of TEs with one carry).
- **For job 3 / core:** no change needed in shared files. The CLI needs job 3's `@universe("pw")`.
- **Remaining:** none (re-review next).
- **Resume:** `cd /home/user/nfl_fantasy/.claude/worktrees/fj4 && python3 -m unittest tests.test_fs_player tests.test_features_store tests.test_fs_facts`. Real run: a scratch script building group `player` for 2025 with `fs_facts.load([2025], sources=[...])` and a weekly-roster pw universe (job 3 owns the real universe), root in the scratchpad.

## Phase 2 job 5 (Play-by-play role detail)

Branch `claude/foundation-p2-j5`, worktree `.claude/worktrees/fj5`.

### Done
1. **The pass** (`scripts/fs_facts_pbp.py`): one streaming pass a season -> `pbp_player` and `pbp_team` facts
   (class game), cached at `.cache/fs_role/pbp_role_{s}.json.gz` keyed by the source file's size, mtime and VERSION.
   2025: 2.1 s cold, 33 MB peak. Targets equal nflverse stats for every 2025 player-game; carries for every non-QB.

2. **Features** (`scripts/fsg/role.py`): groups `role` (pw, 194 columns) and `role_team` (tw, 67 columns).
3. **Tests** (`tests/test_fs_role.py`, 23; fixture `tests/fixtures/fs_role/plays.csv`, 361 plays, six games,
   hand-counted): pass, cache and refresh, features, T1/T2 on the fixture and the synthetic league. With
   test_features_store and test_fs_facts: 88 OK, numpy hidden too.
   Correction: an earlier version of this file said that changing `_coach_table`'s `known < cut` to `<=` fails
   tests. It does not, and cannot: a schedule record of the row's own week only maps a coach to that week's games,
   whose `pbp_team` records (class game) the view never shows. The comparison is redundant; it is kept with a
   comment saying so.

4. **Real data:** every season 2019-2026 passed and cached (`.cache/fs_role/`; 2019 fetched through
   `sources.Fetcher` into `.cache/play_by_play_2019.csv.gz`). 2026 was the cached file to Week 11 while the stats
   ran to Week 13; it is now refetched (review fix 2) into `.cache/play_by_play_2026.csv.gz`, Weeks 1-13. Pass 1.1-2.6 s a
   season, under 40 MB. Features on 2025 (player_stats + snaps + pbp 2024-25): load 6 s, all 6,041 pw rows 3.9 s,
   T1 for Week 10 on the real season: no difference.

### Review fixes
1. **Name clash with job 4 (fixed).** `p_adot_*` (7 columns) renamed `p_pbp_adot_*`: air yards over targets with
   air yards, where job 4's `p_adot` divides by all targets. Every pw and tw name was compared with job 4's
   registry (`claude/foundation-p2-j4`, 2,292 names) and job 3's (82): no other clash. `role.PREFIXES` declares
   this group's prefixes; `test_names_inside_declared_prefixes` fails on any name outside them (checked by
   reverting the rename).

2. **Current-season play-by-play never refreshed (fixed).** (a) `fs_facts_pbp.add` passes the current season's
   latest played week (the latest `player_stats` week; only the latest season) to `season_facts`; with
   `fetch=True` a file that stops before it is refetched through `Fetcher` (into the cache root; the newest file
   wins), at most once per `REFRESH_AGE` (6 h). Finished seasons are never refetched; offline, the lag is logged.
   Real run: 2026 refetched, Weeks 1-13, 2.2 s. (b) `fsg/role.py` keeps a played game without play-by-play in
   place: every window holding it is null (value and `_n`), never shifted; new flags `p_role_pbp_missing_l4`/`_s`
   and `t_pbp_missing_l4`/`_s` count such games. Week 14 of 2026 (refreshed) and Week 18 of 2025: 0 flagged.
   Tests: `test_current_season_refetched_when_behind_the_stats`, `test_refetch_waits_after_a_recent_fetch`,
   `test_played_game_without_pbp_nulls_its_windows`.
3. **Surviving mutations (fixed).** The fixture's P10 carry is now at exactly the 5-yard line (guards `ylf <= 5`;
   counts unchanged); two 2024 games were added (2024 Weeks 16-17) and KC WR3 plays 5 of the 6 games, missing 2025
   Week 2 (`test_last_four_played_skip_a_missed_game`; with the WR's 6 games, `[-5:]` fails too). The `<=`
   claim is corrected above.
4. **Nits (done).** The team `car` (denominator of `t_rb_car_sh`) is documented to include QB scrambles.
   Positions are as of the game (his `player_stats` line's position; bio as fallback;
   `test_position_as_of_the_game`). "Played" is now job 4's rule: a weekly stats line (`player_stats`; a team's:
   `team_stats`); snaps and play-by-play no longer make a game played.
   Every fix was proved once by reverting it (8 mutations, all caught).

### Remaining
- Nothing in job 5. For integration: `fs_facts.load` should call `fs_facts_pbp.add(facts, span)` (a change to a
  shared file: not made here); the review job.

### Resume
`cd /home/user/nfl_fantasy/.claude/worktrees/fj5 && git pull -q origin claude/foundation-p2-j5`; then the next
remaining step. Check the pass: `python3 scripts/fs_facts_pbp.py check 2025 --no-cache`.

## Phase 2 job 6 (Team, opponent and game)

Branch `claude/foundation-p2-j6`, worktree `.claude/worktrees/fj6`. **Complete** (5 Dec 2026), review findings
fixed (section "Review fixes").

### Files
- `scripts/fs_facts_game.py`: facts `def_game` (def_rates' per-game vectors: its cache, or computed in memory from
  play-by-play when the cache is missing or lags; nothing written), `proe_team` (`pbp_agg` caches, 2020+), `qbr`
  (nflverse espn_data `qbr_week_level.csv`, fetched once into `.cache` through `fs_facts.Files`), all class game;
  `fixtures` (class static: every REG pairing of the season, known from mid-May).
- `scripts/fsg/team.py`: groups `team` (tw, 141 columns: `t_vol_`, `t_pace_`, `t_proe_`, `t_prot_`, `t_ol_`, `t_mix_`,
  `t_state_` with playoff odds, `t_qbr_`) and `team_def` (tw, 209: `d_dr_` = def_rates wrapped, `d_abs_` =
  def_absences wrapped, `d_pa_`, `d_tmix_`, `d_qbr_`).
- `scripts/fsg/game.py`: groups `game` (gm, 22: lines, slot, roof, surface, climate bands; no referee) and
  `game_team` (tw, 16 `t_g_`: the team's side of the line, implied, li, win chance, script flags, rest, travel,
  road streak). `NEUTRAL_INTL`: the 38 regular-season games abroad of 2019-26.
- `tests/test_fs_team.py` (33 tests), `tests/fixtures/fs_team/` (2025 Weeks 4-5 games, the champion's Week 5 lines,
  a QBR excerpt with a traded passer's row and a row whose opponent has no game).
- Decisions: the module docstrings (team.py 7, game.py 5, fs_facts_game.py 5).

### Tests
`python3 -m unittest tests.test_fs_team tests.test_features_store tests.test_fs_facts tests.test_fs_role`: OK,
also with numpy hidden; `python3 -m unittest discover tests -p "test_fs*.py"`: OK (test_fs_team takes about 40 s:
T1/T2 rerun the playoff simulation per kickoff slot). Covered: a hand-computed value for each family; d_dr_ and d_abs_ equal the research modules'
own output; champion parity (implied, spread, total, short_rest) on every 2025 Week 5 team; as-played weather and
a retractable roof's state never reach the own game; T1/T2 on a synthetic league and the hand league; names inside
`PREFIXES`, none shared with another group (the full `scripts/fsg` registry loads), no all-null or duplicate column.
Deliberate break: `_past`'s `known < cut` -> `<=` in game.py fails `test_retractable_state_never_read` and T1/T2
(`g_roof_closed_prior`); restored. A mixed-id lineman case fails `test_line_continuity_and_report` when snaps are
keyed by gsis id first.

### Real run, 2025 (history 2019+)
After the review fixes (`fs_facts_pbp.add` given 2019-25): facts load 45 s, extra facts 3 s, build tw 23 s (the
playoff simulation about 15 s of it) and gm 0.1 s, peak 2.5 GB. tw 544 rows x 366 columns, non-null 99.1%; gm 272 x
22, 92.2% (`g_roof_closed_prior` is for retractables only; climate is null where a venue has no earlier game in
that month; g_turf null for the 7 games abroad). All-null 0, constant 0, exact duplicates 1 (`g_neutral` =
`g_intl`: every 2025 neutral game was abroad; they differ in 2020-22), linear twins 0. g_intl 7 (was 0).
t_state_po_prob on all 544 rows, t_state_elim_late 71. QBR: 3,079 records 2021-26, 0 whose opponent is not in the
joined game (59 rows re-attached from the passer's later team). Before the fixes: tw 371 x gm 28, and parity on the
cache: 512 team-weeks (Weeks 2-18) equal the champion's implied, spread, total and short_rest, 0 mismatches; T1 on
real Week 10: no difference (41 s).

### Review fixes (5 Dec 2026)
Each has a test that fails without it (checked by reverting the code, `__pycache__` removed, then restored).
1. QBR on the wrong team: ESPN's `team_abb` is the passer's latest team. The game is now found through `opp_abb`
   and the team is its other side; no game for the opponent drops the row. Test `test_qbr_team_follows_the_opponent`.
2. Referee: games.csv fills `referee` after the game, and nflverse `officials.csv` (fetched into `.cache`; 2015-26,
   no date per assignment, on 5 Dec it holds 2026 Week 1 only, last changed 2 Sep) cannot show an assignment was
   public before kickoff. History would know every crew and live none, so the six `g_ref_*` columns are removed
   (game.py decision 5), the pass-interference rate too. Test `test_referee_never_read`. Note for integration:
   `fs_facts.schedule_rows` still puts `referee` on the pregame schedule record; no job 6 column reads it.
3. Games abroad: `NEUTRAL_INTL` (found through `location` "Neutral"): 2019 5, 2020 0, 2021 2, 2022 5, 2023 5,
   2024 5, 2025 7, 2026 9. Their g_intl = 1, zone, venue roof type and venue climate come from the table, g_turf
   is null; games.csv's roof and surface for them are never read. Tests `TestGamesAbroad` (3).
4. Blank surface: the venue's latest earlier surface. Test `test_blank_surface_takes_the_stadiums_latest`.
5. Team state: `t_state_po_prob` and `t_state_elim_late` wrap `team_state.team_state` (2,000 simulations, Week
   13+ for late) on a schedule rebuilt from what the row can see plus the new `fixtures` source; this week's
   lines are left out (a Thursday row can't see Sunday's). About 1 s a week. Test `test_playoff_odds_wrapped`
   (equal to the module's own output), T1/T2 cover it.
6. Duplicates dropped: `d_pa_*_ps_d` (= `_ps` less a season constant), `d_dr_n_s` (= `t_vol_n_s`), `t_prot_n_ps`
   (= 17 x `t_vol_db_g_ps` when PFR covers last season). The by-construction test now also fails on columns that
   are exact linear functions of each other (`linear_twins`), and the hand test asserts the three are absent.
7. Streak tie rule: `test_streak_tie_rule`.
8. Documented (fs_facts_game.py decision 7, team.py's d_tmix_ entry): `fs_facts_pbp.add` must be given the
   history seasons; with `[2025]` only, the ten `d_tmix_*_ps` are null.

### Gaps and notes
- `proe_team` has no 2019 (no `pbp_agg_2019`): 2020 rows' `t_proe_*_ps` are null.
- Referee crew columns: not built until crew assignments are recorded with the time first seen.
- A new season's games abroad must be added to `NEUTRAL_INTL` when the schedule is published (until then a game
  counts as abroad only if games.csv gives it a foreign stadium id).
- tests.test_fs_champ executes champ.py under its own module name, so a later `FS.discover()` in the same process
  registers `def_nq_late` twice; test_fs_team therefore loads only game.py under discover's name (`fsg_game`).
- QBR: the cached file is read as it is (the live job must refresh it); ESPN's `rank` column is dropped.
- Shared-file note for integration: `fs_facts.load` (or the CLI) should call `fs_facts_game.add(facts, seasons)`
  after `fs_facts_pbp.add` (given the history seasons), as job 5 noted for its own module. `fs_facts` snaps give some players a gsis id in some
  games and not others (seen for KC's linemen); team.py keys by PFR id, but other readers should know.

### Resume
Nothing remains. Check: `cd /home/user/nfl_fantasy/.claude/worktrees/fj6 && git pull -q origin
claude/foundation-p2-j6 && python3 -m unittest tests.test_fs_team -v`.

## Phase 2 job 7 (Scheme and play callers)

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

### Facts (sources, class)
`scheme_pbp_def` (game, 2018-26), `scheme_part_def`, `scheme_part_off`, `scheme_part_player` (season_after, known
(s, 99), 2018-25), `scheme_oracle_def` (game; read only by the unusable oracle group), `scheme_ftn_def`,
`scheme_ftn_off`, `scheme_ftn_player` (ftn, 2022-26), `callers` (pregame, utc kickoff - 24 h, 2018-26). One pass a
season, 2-4 s and under 100 MB; cached in `.cache/fs_scheme/scheme_{s}.json.gz`. Fetched through `sources.Fetcher`:
participation 2018-25, FTN 2022-26, `all_playcallers.csv`, play-by-play 2018.

### Columns
tw: `scheme_def` 57 (`d_*`), `scheme_off` 31 (`t_*`), `scheme_oracle` 7 (`d_oo_*`, usable = false). pw:
`scheme_player` 37 (RB/WR/TE 32, QB 5). Interactions 4 (`x_cov_edge`, `x_cov_edge_tps`, `x_sh_edge`, `x_qb_cov`).
Every name starts with `scheme.PREFIXES`; no clash with `legacy`, `unplayed`, `role` in this tree (tested).

### The estimate: no measured gain, selection-sensitive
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

### Receiver splits (2026, receivers with a 2026 FTN target)
465 active RB/WR/TE; 382 with labelled targets before 2026; 207 with 30+ labelled targets against both man and
zone (RB 41, WR 111, TE 55); 246 with 15+ on each side (counts for orientation only). There is no target cutoff:
shrinkage is continuous, the split times n / (n + 30) (`SPLIT_K`), so a receiver with 30 labelled targets on a
side keeps half his raw split. A receiver with no labelled targets gets 0 with `p_cov_n_man` = `p_cov_n_zone` = 0.

### Play callers
The rule stays: the list's record is dated kickoff - 24 h. In 2018-26 the defensive caller changes within a
team-season 25 times and the offensive caller 50 times; 9 of the 25 defensive changes coincide with a head-coach
change (in the same team-season; 6 in the same week). So at most about 75 team-game rows (the first game after
each change) could carry a change not knowable before kickoff (docstrings: `fs_facts_scheme` decision 6,
`callers_rows`).

### PFR blitz input (review fix)
Live, PFR's newest week can be missing. `pfr_blitz_dev` now counts dropbacks only over the team-weeks PFR has (team
and league alike), so a missing week no longer shrinks both rates; its memo keys carry the view's week in season.

### A 2026 live row
`d_man_ps`, `d_sh1_ps`, shells, blitz, box, personnel `_ps` and `t_pers_*_ps`: 2025 participation. `d_dpc_*`: the
hand-kept list's caller for the game (fallback: the last game's), career rates from 2018-25 participation, pass
allowed from play-by-play including 2026. `d_ftn_*`, `t_ftn_*`, `p_ftn_*`: FTN 2026 (lag 1 week, 2 on a short week)
and 2025. `d_man_prior`: weights fitted on 2019-25. `d_man_est`: from Week 2, fitted on 2019-25 defense-weeks, live
play-by-play, PFR and FTN inputs; `d_man_best` = est (the walk-forward picks it for 2026; Week 1: prior); `d_sh1_best` =
prior; `d_man_src` 1 (Week 1: 2 same caller, 3 caller's history, 5 team's last season under another caller). Receiver and QB splits, route mix, route share: 2018-25
participation. Oracle columns: null.

### Not done / for integration
- Not built (duplicates of job 6 or need another group): `o_def_by_depth/loc/slot` (job 6), `x_cov_edge_share`
  (needs the player group's target share: a formula for job 10), `x_qb_cov` on receivers' rows (needs the expected
  QB). Measured-this-season usable columns are not stored (null by construction; see scheme.py decision 2).
- Shared-file change needed: `fs_facts.load` (or the `features_store build` CLI) should call
  `fs_facts_scheme.add(facts, range(2018, last + 1))` after `schedule` and `pfr_def` are loaded. Not made here.
- Live (job 9): FTN's `pulled` per game can be checked against kickoff; PFR's newest week lag.
- Blocked or missing: `pbp_participation_2026.csv` (404, as expected). Nothing else blocked.

### Resume
`cd /home/user/nfl_fantasy/.claude/worktrees/fj7 && git pull -q origin claude/foundation-p2-j7 && python3 -m unittest
tests.test_fs_scheme`.

## Phase 2 job 8 (Availability, news and room structure)
- **Status:** complete, review findings fixed (5 Dec 2026). Files: `scripts/fsg/avail.py` (group `avail`, 76 pw
  columns + the interaction `x_a_r_inj_shr`), `tests/test_fs_avail.py` (19 tests). No fixture files (the facts are
  built in the test).
- **Tests:** `python3 -m unittest discover tests -p "test_fs*.py"` 109 OK and `tests.test_features_store` 38 OK, both
  also with numpy hidden. The group is reached through `FS.discover()` + `sys.modules["fsg_avail"]`.
  - T1/T2 through the store's checkers on a synthetic league (two backs, three receivers, two TEs and a kicker a
    team; absences with and without listings, reserve stints, mid-week lines, post-kickoff listings, weekly charts).
  - Own week's roster status unreachable (flipping it changes nothing; the next week reads it; a roster status in a
    report record raises `BlockedField`). A mid-week line is never read as final. Status table: `avail.AV is
    status`, no string constant of avail.py is a status.STATUS key.
  - Hand values: back from two missed games (a_miss 2, a_back 1, a_nw_r_inj 1, hamstring -> a_nw_r_soft 1; the
    second game back: share gap .15 - .075, snap gap .3, points gap 3); a teammate Out with 60 of 240 targets
    (a_mate_out_tsh .25, key teammate out, room best share .25 at severity 3); a depth demotion (1st -> 3rd: +2).
- **Review fixes (each test fails with the fix reverted, `__pycache__` deleted; restored):**
  1. No final line of the team this week (only mid-week lines, or none: every Monday or Tuesday live build) is "not
     yet": `a_report_final` 0 and the report, news-this-week, mates, mates-news and room columns null (a_hurt_last
     too when this week's listing would decide it). Before, "no line" read as nobody listed: everyone healthy and
     returners `a_nw_r_clean` 1. Test: `test_no_line_is_not_healthy`.
  2. The store's own injury-return fields (decision 4): the absence is the weeks after his last played game, the
     reserve flag is the latest roster record inside it, no cap. Tests: `test_injury_return_reads_the_absence_only`,
     `test_reserve_list_across_a_bye`, `test_long_absence_uncapped`. No champion-faithful copy: it would be the
     legacy group's `nw_r_inj` exactly (RB/WR).
  3. `test_post_kickoff_chart_never_read`: a same-week chart dated after kickoff is never read (fails when `_charts`
     reads any same-week chart).
  4. `a_depth` dropped (`a_depth_ord` kept); `a_ros_prev_wk` compares with the team's last roster week, so a bye
     doesn't zero a team (`test_reserve_list_across_a_bye`).
  5. Phase 3 note: decision 10 in the docstring and below.
- **Champion bug (log for a sound-path test of the live model; `news.py` unchanged, the legacy group keeps its
  value).** `news.News.features` (a) looks back miss + 2 calendar weeks (`news.py:165`), reaching the listing of the
  week he last played, and (b) reads the reserve flag only from week w - 1 (`news.py:180`), which has no roster
  record after a bye. 2025: 60 of 4,809 champion RB/WR/TE rows differ from the store's `a_nw_r_inj`:
  - 49 rows (23 players), champion 1, store 0: an absence of healthy scratches read as an injury, e.g. `00-0040646`
    (KC WR) Weeks 8-14: last played Week 4 (listed that week), then active or inactive with no listing.
  - 11 rows (11 players), champion 0, store 1: on a reserve list the whole absence, bye the week before, e.g.
    `00-0033293` (MIN RB) Week 7: RES Weeks 3-5, bye Week 6; `00-0033699` (WAS RB) Week 13: RES Weeks 3-11, bye 12.
  - The cap (om_miss capped at 8) causes none on its own in 2025; the 6 "cap" rows of the first run were these two
    bugs, hidden or shown by the window length.
- **Columns (pw):** report 8 (QRWTK), report body 10 (QRWT), news 11 (QRWT), return 13 (QRWT), hurt 4 (RWT), depth 4
  (QRWTK), roster 8 (QRWTK), mates 10 (QRWT), mates news 3 (RWT), room 5 (QRWT). By position: QB 69, RB/WR/TE 76, K 20.
- **2025 real run** (cached facts, the champion's universe + Week 1 rows, 9,163 rows: QB 989, RB 1,957, WR 3,217,
  TE 1,871, K 585; DEF none): load 34 s, universe 10 s, compute 12 s, peak 2.0 GB. Mean non-null share QB .92, RB
  .88, WR .89, TE .90, K .99. All-null: none. Constant: `a_report_final` (1 everywhere: every team that played had
  a final line), `a_ros_prev_wk` at QB only (every QB's latest record is in his team's last roster week).
  Duplicates: `a_ret_back1` = `a_back` at RB, WR and TE in 2025 (they differ by construction: back from a
  season-start absence is a_back 1, back1 0; no such row in the 2025 universe). Cross-check on the champion's RB/WR/TE
  rows: a_back = om_back and min(a_miss, 8) = om_miss on 6,555 of 6,555; a_nw_r_inj = nw_r_inj on 4,749 of 4,809
  (the 60 above).
- **For Phase 3 (history vs live):** in history `a_report_final` is always 1 and there are no practice-only mid-week
  lines, so a model can't learn the mid-week gap and a backtest on these rows overstates availability accuracy for
  early-week builds; live also adds Sleeper's status, which the store never sees. Recommended: score on the final
  report, then rebuild history with the view's cutoff at kickoff - 72 h and report that live gap separately.
- **Decisions:** the module docstring of `scripts/fsg/avail.py` (10 items).
- **Shared-file changes wanted (not made):** a sound-path test of the corrected absence in `news.py` (above).
- **Not built (by design):** game-day inactives (the row's own week's roster), Sleeper statuses/depth/news (no history).
- **Resume / check:** `cd /home/user/nfl_fantasy/.claude/worktrees/fj8 && git pull -q origin claude/foundation-p2-j8 &&
  python3 -m unittest tests.test_fs_avail -v`. Real run: the scratch script used `fs_facts.load([2025], sources=[...])`,
  `champ.pw_universe`, `FS.compute(facts, FS.REGISTRY.by("avail", "pw"), U, "pw")`.

## Phase 2 job 9 (Live rows, neutral games and the one load call)
- **Status:** complete (5 Dec 2026). Branch `claude/foundation-p2`, worktree `.claude/worktrees/foundation`.
- **Files:** `scripts/fs_build.py` (the one load call), `scripts/fs_live.py` (live rows), `scripts/fsg/cross.py`
  (group `cross`), `tests/test_fs_live.py` (16 tests), `tests/test_fs_cross.py` (11). Edited elsewhere: only
  `scripts/features_store.py`'s CLI (it calls `fs_build.load`; decision 12 reworded). No fix in another job's files
  was needed (T7 found no difference outside the legacy group).
- **Tests:** `python3 -m unittest discover tests -p "test_fs*.py"` 199 OK and `tests.test_features_store` 38 OK, both
  also with numpy hidden. Breaking cross.py's final-report check or its swap fails its tests.
- **Item 1, the one load call:** `fs_build.load(seasons, history=True, cache_dir=None, fetch=True, log=None,
  timings=None)`: `fs_facts.load` + `fs_facts_pbp.add` (2019..last) + `fs_facts_game.add` + `fs_facts_scheme.add`
  (2018..last); `loader_version` gains `+complete-1`. 2025 through the CLI, every group
  (`python3 scripts/features_store.py build 2025`, root `.cache/fstore`): 149 s, peak 2.61 GB (cross added later in a
  second run, 56 s, nearly all facts load). Rows: pw 9,163 (QB 989, RB 1,957, WR 3,217, TE 1,871, K 585, DEF 544),
  tw 544, gm 272. Columns: pw 1,881 (QB 1,129, RB 1,296, WR 1,208, TE 1,191, K 28, DEF 5), tw 528, gm 22, x 7.
  Parts 15 MB gzipped (player 11.6 MB), manifest 1.3 MB. `FS.validate()` clean.
- **Item 2, live rows** (`fs_live`, decisions in its docstring): `live_facts` (overlay copy; this week's report
  re-read for finality by `returns.report_pending`; Sleeper statuses by `matrix.merge_live_report`, never after
  kickoff), `champion_rows`/`attach_champion` (pw universe = the champion's live rows), `live_rows`, `fast_rows`
  (status_dependent features; legacy refreshed only when fresh champion rows are passed), `next_week_rows`, `join`,
  `league_values`, `neutral`, `registry_hash`, `check_export`, T7 helpers; CLI `parity` and `time`.
- **T7** (`python3 scripts/fs_live.py parity 2025 10`; `... parity 2026 12 --last-week 12`; facts truncated at the
  week, no statuses, now = the week's last kickoff):
  - 2026 Week 12 (latest finished; history side computed in memory with the champion's rows to Week 12): 586 pw, 32
    tw, 16 gm rows; keys equal; **0 columns differ**.
  - 2025 Week 10 (against the stored parts): tw and gm equal; every non-legacy pw column equal. Exceptions, all in
    the legacy group (the champion's packed rows vs matrix.week_rows today): (a) `matrix.pack` rounds the row inputs
    to 3 decimals (coach, li, opp_allowed, vol, snap4, xfp, ... 23 columns); (b) the om_* fields rebuilt from
    those rounded inputs; (c) one row the matrix makes today and the pack lacks (Scott Matlock, LAC RB) and the LAC
    team-share fields it moves (om_tsh, om_xpts_q, ... on 4-13 rows); (d) inputs 0.001 apart after rounding
    (opp_allowed, vol, vacated: data refreshed since the pack).
  - An earlier run on 2026 Week 13 was not a finished week (its games are 3-7 Dec); its legacy differences were
    lines and QB news moving since the cached rows (games.csv, injuries and depth refreshed after them).
- **Timings** (cached current week, 2026 Week 13, 515 pw rows; facts load 52-59 s and the matrix Universe 3 s are
  shared with the build and not counted): full 23.5-26.3 s, of which the champion's rows (matrix.week_rows +
  own_model fields, which the board makes anyway) 14-16 s and the store's compute 9 s (pw 5.5, tw 3.4); fast
  1.8-2.1 s; week + 1 11.3 s. Peak 3.25 GB. With the clock at Sat 5 Dec 17:00 UTC Sleeper's 6,280 cached statuses
  move nothing: nflverse had no Sunday game statuses yet and it is before kickoff - 24 h, so `report_pending` says
  not yet and avail reads "not yet" (a_report_final 0). At Sun 12:00 UTC they move 51 columns (avail's report,
  mates, room and news columns).
- **Neutral check** (WR 00-0038543 SEA v DAL in the run log; earlier v NYG): g_spread_home 7 -> 0, g_home_wp .73 ->
  .5, g_total 42.5 -> league mean 44.5, o_pa_wr_s_d -> 0, o_* raw -> league mean, t_g_home 1 -> .5, t_g_implied ->
  22.25 (half the mean total), legacy implied 24.75 -> 22, spread 7 -> 0, opp_x_imp and snap_x_imp rescaled by
  22/24.75, wind kept (the champion's rule), player and team columns unchanged, x_* recomputed.
- **Item 3, cross:** `q_cov_ypa_man_d`, `q_cov_ypa_zone_d`, `q_cov_sack_blitz_d`, `q_cov_n_man`, `q_cov_n_zone`, `q_swap`
  (pw RB/WR/TE, status_dependent: player.py's expected QB, replaced from the chart when the week's final report rules
  him out or Doubtful; scheme.py's `qb_hist` of him); interactions `x_cov_edge_share` = (p_ppt_man_d - p_ppt_zone_d) *
  o_man_best * p_target_share_h4 and `x_q_cov` = (q_cov_ypa_man_d - q_cov_ypa_zone_d) * o_man_best. Job 7's
  `x_qb_cov` stays on the QB's row.
- **Item 4:** the status files of jobs 3-8 are folded in above, one block per job, unchanged, and deleted. Their
  integration notes done here: the fact modules with history seasons (jobs 5, 6, 7: `fs_build.load`),
  `x_cov_edge_share` and the receivers' QB coverage interaction (job 7: `cross.py`).
- **Review fixes (5 Dec 2026, commits 0ca2138, e86555f and the status commit):**
  - *Must-fix, Sleeper's status at once:* `live_facts` replaces each not-kicked-off team's week records with the
    merged report (`merge_live_report` -> `midweek_lines`, one record a player, `live` = 1, `final` = the team's
    report_pending complement, a pid-None record a team; Sleeper-only players get team/position/full_name from
    their latest roster record and bio). One reader, `avail.report_lines` (final 1 or live 1), used by avail,
    `cross._final_status`, `team.ol_report`, `team.absences`; `a_report_final` stays the finality flag. Tests
    `test_fs_live.TestLiveReport` (Saturday: Sleeper Out -> severity 3, q_swap 1, Rest DNP cleared, injured DNP
    kept; final file Questionable + Sleeper Out -> 3; no statuses -> nulls; team readers incl. a Sleeper-only
    defender in d_abs). Reverting to the final-only reading fails them.
  - History unchanged: 2025 Week 10, avail/cross/team/team_def recomputed vs the stored parts: 432 columns, 0 differ.
    T7 on 2026 Week 12, no statuses: 0 columns differ.
  - Real Saturday (2026 Week 12, now = first Sunday kickoff - 30 h, Sleeper's cached file of 5 Dec): 7 players
    Questionable on the file and Out/IR on Sleeper (Bowers LV TE and McMillan TB WR among them) read a_rep_sev 1
    without statuses, 3 with them.
  - Should-fix: finality re-read for every open week up to the row's (`open_weeks`); depth snapshots after `now`
    dropped, docstring says `now` bounds live use, not replays; `fs_build.loader_version()` folds fs_facts_pbp,
    fs_facts_game (new VERSION) and fs_facts_scheme; two cross mutation tests (backup's own status, the season
    filter); `fs_build.build` clears `facts.memo` between seasons (2024-25 every group: peak 2.87 -> 2.63 GB,
    all 31 parts identical decompressed). Open: `features_store.main` must call `fs_build.build` (file outside
    this job's list).
  - Nits: `neutral()` uses the legacy neutral values (g_total 44, implied 22/22, t_g_li by legacy li's rule, rest
    kept); role.py stores no count another column holds (24 columns: target shares' counts = p_den_targets_*_n,
    per-game counts = p_games_*_n, t_i10_plays_g_*_n and t_ez_tgt_g_s_n = t_ez_tgt_g_*_n / t_vol_n_s). Not done
    (files outside the list): the `dr` stamp's "how" (fs_facts_game.py: stamp `[have, len(g)]` instead of the
    text) and `vol` registered for QB (champ.py's NEEDS via FALLBACK).
- **Notes for Phase 5 / job 10:** the store now reads Sleeper's statuses at once, as the board's matrix does;
  `fast_rows` copies legacy unless given fresh champion rows; the legacy group's hash and
  cross's hash fold in other modules' sources (per group, not per season).
- **Resume / check:** `cd /home/user/nfl_fantasy/.claude/worktrees/foundation && git pull -q origin
  claude/foundation-p2 && python3 -m unittest tests.test_fs_live tests.test_fs_cross -v`. Real runs:
  `python3 scripts/fs_live.py parity 2026 12 --last-week 12`, `python3 scripts/fs_live.py time 2026 13 [--now ISO]`.

## Phase 2 job 10 (Full build and store report)
- **Status:** complete (5 Dec 2026). **Phase 2 is complete.** Branch `claude/foundation-p2`. Deliverable
  `reports/foundation_store.md` (12 sections); its numbers come from `scripts/dev/fs_store_report.py`.
- **Item 1, job 9's leftovers (15d0e8d):** the CLI (`features_store.main`) calls `fs_build.build` (memo cleared a
  season at a time; `test_fs_live.TestBuildSeasons.test_cli_builds_through_fs_build`); `fs_facts_game`'s `dr` stamp is
  `[latest week, games]`, not the `how` text (`test_fs_team.TestLoader.test_dr_stamp_ignores_how_the_aggregate_was_read`);
  `vol` no longer registered at QB (`champ.QB_NEVER`: matrix.week_rows makes `vol` for the skill group only, so the
  QB fill chains that name it always find None; `test_fs_champ.TestColumns.test_vol_not_registered_at_qb`).
- **Build:** `.cache/fstore` emptied, `python3 scripts/features_store.py build 2020-2026`: 652 s, peak 2.88 GB, 105
  parts, 96 MB; labels written (`fs_facts.write_labels(range(2020, 2027))`, 14 s). `validate`: ok.
- **Clean-up (7d716e4):** role.py stores one count per shared denominator: `p_car_{tackle,guard,mid}_sh_*_n` ->
  `p_car_end_sh_*_n`, `t_rb_tgt_sh_*_n` -> `t_deep_sh_*_n` (12 columns; `SHARED_N`, decision 6); role and role_team
  rebuilt (188 s).
- **Results:** T1 clean for all 15 groups on 2025 (Weeks 1, 2, 10, 18; 77 min, peak 4.6 GB); T6 clean 2020-26 (54,360
  rows, max difference 0.0); T9: 0 columns beat the best champion input by 0.05; 9 fall 0.10+ a week staler (6 WR
  last-game rushing-efficiency columns on ~300 rows, 3 K roster-status columns), each explained, none removed.
  All-null 0 at every position. Report 12 lists the history/live differences for Phase 3, and one found here: a
  team-week whose final report lists nobody reads "not yet" in history (6 team-weeks 2020-24; avail.py unchanged).
- **Tests:** `python3 -m unittest discover tests -p "test_fs*.py"` 213 OK, `tests.test_features_store` 38 OK, both also
  with numpy hidden.
- **Phase 3 starts with** (design 4.1 and section 7's last line): write the registry file of 4.1 (variants and
  grids, frozen); rebuild the champion at FIELDS_VERSION 13 and pass both controls (`champ` = 0, `champ_fs` to 1e-9)
  before anything else. It reads features only through `features_store.matrix` (report section 11) and labels
  through `features_store.read_labels`; benchmarks still need writing (`fs_facts.write_benchmarks`). Read report
  section 12 first.
- **Commands:**
  - `cd /home/user/nfl_fantasy/.claude/worktrees/foundation && git pull -q origin claude/foundation-p2`
  - Build or refresh (resumable; fresh parts are skipped): `python3 scripts/features_store.py build 2020-2026`, then
    `python3 -c "import sys; sys.path.insert(0, 'scripts'); import fs_facts as F; F.write_labels(range(2020, 2027))"`
    and `python3 scripts/features_store.py validate`.
  - Checks: `python3 scripts/fsg/champ.py parity 2020-2026` (T6); `python3 scripts/dev/fs_store_report.py t1 2025`
    (T1, about 80 min); `... screen` and `... stale 2025` (T9); `... parts`, `... sources`, `... wr`.
  - Tests: `python3 -m unittest discover tests -p "test_fs*.py" && python3 -m unittest tests.test_features_store`.

### Phase 2, review fixes (5 Dec 2026)
- **Week 1 labels 2020-22:** the three Sleeper stat files were not cached; fetched from api.sleeper.app, `lb_2020..2022`
  rewritten. Week 1 pw rows with a label: 2020 521, 2021 581, 2022 567 (2023-26 562, 560, 570, 571). A missing stat
  file now logs one warning per season naming each file (`fs_facts` logger, `test_fs_facts.test_missing_stat_file_is_loud`).
- **Report:** section 9 row for the labels; section 11's loading example grades `y_played == 1` and `y_pts` not null;
  section 12 notes 16-18 (the T9 screen's filter is owed: `scripts/dev/fs_store_report.py` is outside the store's
  files; efficiency/career drift in 2025-26; `a_depth_ord` stronger from dated depth snapshots, not a leak).
- **Tests:** 214 (`test_fs*.py`) and 38 (`tests.test_features_store`) OK.

## Phase 3 (the bake-off)
- **Branch:** `claude/foundation-p3`, worktree `.claude/worktrees/foundation`. Code `scripts/dev/bakeoff/`, tests `tests/test_bakeoff.py` (numpy; skipped where numpy is hidden), registry `reports/registry/foundation_bakeoff_20261205.json` (frozen before any candidate fit), report `reports/foundation_bakeoff.md`.
- **Tools:** `.cache/venv` (numpy, scipy, scikit-learn, LightGBM; `python3 -m venv .cache/venv && .cache/venv/bin/pip install numpy scipy scikit-learn lightgbm`). Never imported by runtime code.
- **Done:**
  1. Setup: champion rows rebuilt at FIELDS_VERSION 13 (`.cache/own_model_rows.json.gz`), walk-forward numbers `.cache/bakeoff/champ.json.gz` (weekly and 4-week refits), `bm_{s}.jsonl.gz` written (`bm_champ`, `bm_sleeper`, `bm_matrix`), the T9 screen's grading filter (`scripts/dev/fs_store_report.py labels()`).
  2. Registry frozen (commit 568c02c).
  3. Harness: `run.py` (units in `.cache/bakeoff/<variant>/<pos>_<season>_<tune|final>.npz`, skipped when on disk), `engines.py`, `variants.py`, `post.py`, `score.py`, `views.py`, `go.sh`.
  4. Controls pass: `champ` against itself 0; `champ_fs` within 1e-11 of the champion on all 31,414 graded rows (`.cache/bakeoff/controls_<pos>.json`).
  5. Every family run (regularised linear, actuarial, hierarchical, machine learning, ensembles), ablations, history-against-live sensitivity, views, pairwise ties, nested selection, leak trace, export check. Report: `reports/foundation_bakeoff.md` (text in `reports/foundation_bakeoff_text.md`, tables rebuilt by `report.py`).
  6. **Verdict:** QB keep the champion; RB E3 (context stack, +1.36%, z 5.7; cheaper E6 +1.15%); WR E4 (average of L2 and M1, +2.29%, z 9.2); TE E6 (champion + L2 + M1, +0.63%, z 2.8; weak).
- **Status:** complete (5 Dec 2026). Not run: M3/M4 beyond QB, M5 at RB/WR, M6 beyond QB, H4, weekly L3/M1 at WR, blends on weekly trees, a median shift after the blend, `mean_pts`.
- **Next step (Phase 4):** a median shift after each blend (the blends sit above the median: 52-56% of results under the number); blends with weekly trees; then the export job for the winners.
- **Optional leftovers:** `scripts/dev/bakeoff/chain.sh WR "M1" "" --weekly`; `POSITIONS="RB WR" scripts/dev/bakeoff/go.sh "M5 M3 M4"`; then `scripts/dev/bakeoff/go.sh "E E56 NESTED"`, `score.py`, `report.py`.
- **Resume (everything is restartable; finished units are skipped):**
  - `cd /home/user/nfl_fantasy/.claude/worktrees/foundation && git pull -q origin claude/foundation-p3`
  - If `.cache/bakeoff/mat_<pos>.npz` is missing: `python3 scripts/dev/bakeoff/setup_champ.py && python3 scripts/dev/bakeoff/data.py build`
  - Controls: `scripts/dev/bakeoff/go.sh controls`
  - A batch: `scripts/dev/bakeoff/go.sh "L1 L2 A3 A4 H3 H3c M1 A1 A2 H1 H2 L3 L5 L6 A5 A6 M2 M5 M6 M3 M4"` (four positions in parallel, logs in `.cache/bakeoff/logs/`, failures in `logs/failed.log`); `POSITIONS=RB scripts/dev/bakeoff/go.sh H5` (the three positions in one process); then `scripts/dev/bakeoff/go.sh "E NESTED"`.
  - Table: `.cache/venv/bin/python scripts/dev/bakeoff/score.py`; views: `.cache/venv/bin/python scripts/dev/bakeoff/views.py RB E3 E6`; ties: `score.py pairs RB E3 E2 E6`; export: `export.py WR L2`, `export.py WR M1`; report: `report.py`.

## Phase 4 (the champion check)
- **Branch:** `claude/foundation-p4`, worktree `.claude/worktrees/foundation`. Code `scripts/dev/bakeoff/`: `champcheck.py` (rebuild, paths, views, mean), `live_replay.py` (live rows through fs_live; stdlib), `export_live.py` (members as data; numpy), `live_score.py` (stdlib scorer); tests `tests/test_bakeoff_live.py`; report `reports/foundation_champion_check.md`; cache `.cache/champcheck/` (logs in `logs/`).
- **Step 0 (done, daa3fa1):** review corrections in `reports/foundation_bakeoff.md` (source `reports/foundation_bakeoff_text.md`).
- **Step 1 (done):** member refits and blends reproduce to 1.2e-12 (`refit_compare.json`); fresh store build of 2026 = stored, all 15 parts, 0 cells (`store_compare_2026.json`); mats rebuilt from the store = stored, every array (`mat_compare.json`); blend recipes with frozen members = stored E1/E3/E4/E6 exactly; member refits into `.cache/champcheck/refit` (restartable).
- **Steps 2-4 (done):** `champcheck.py analyse` -> `.cache/champcheck/analysis.json`; tables in the report.
- **Steps 5-6 (done):** live replay 2026 W8-11 (gap within 0.06%; only depth snapshots differ), next week and later weeks from W8-10 builds. First replay used STRICT truncation by mistake (kept under `.cache/champcheck/live/strict/` as a diagnostic).
- **Report:** `reports/foundation_champion_check.md` complete.
- **Status:** Phase 4 complete (6 Dec 2026), review follow-up done (6 Dec): report corrections, starter subsets (8a), trailing-window shift (8b), midweek replay (8c), rolling-origin later weeks 2021-26 (8d), scorer NaN/Inf guard + subprocess no-numpy test. Tests: `tests.test_bakeoff_live` 8 OK (2 skip with numpy hidden).
- **Found in the follow-up:** section 6's next-week rows had empty team/opponent/game columns (`Facts.truncated` drops week w+1's schedule) and legacy columns that already held week w's game; superseded by 8d (`live_replay.next_facts`).
- **Updated recommendation (report section 9):** WR E4+s everywhere; RB not E6+s this week (starters level to worse) - E3+s if its cost is accepted, else the champion this week - and E6+s for later weeks / rest of season; TE E6+s everywhere on the sound path; QB champion; mean = unshifted candidate + champion's mean-median gap; expanding shift window.
- **Next step:** the owner's decision per position (report section 9); then Phase 5 (wire in) per report section 6's list (item 6 added by the review).
- **Resume (each restartable; finished units/files are skipped):**
  - `cd /home/user/nfl_fantasy/.claude/worktrees/foundation && git pull -q origin claude/foundation-p4`
  - refits: `for p in RB WR TE; do .cache/venv/bin/python scripts/dev/bakeoff/champcheck.py refit $p & done; wait` then `for p in RB WR TE; do .cache/venv/bin/python scripts/dev/bakeoff/champcheck.py post $p; done; .cache/venv/bin/python scripts/dev/bakeoff/champcheck.py same`
  - analysis: `.cache/venv/bin/python scripts/dev/bakeoff/champcheck.py analyse`
  - review follow-up: `review.py subsets`, `review.py trail`; `live_replay.py midweek 2026 8 11` + `live_score.py midweek 2026 8 11`; `live_replay.py later 2026,2025,2024,2023,2022,2021` + `review.py later export RB|WR|TE` + `review.py later score` (outputs `.cache/champcheck/review_*.json`, `later/`, `live/midweek_score_2026.json`)
  - live: `PYTHONPATH=.cache/champcheck/nonumpy python3 scripts/dev/bakeoff/live_replay.py rows 2026 8 11`, `... next 2026 8 10`; `.cache/venv/bin/python scripts/dev/bakeoff/export_live.py 2026 8 11`; `PYTHONPATH=.cache/champcheck/nonumpy python3 scripts/dev/bakeoff/live_score.py 2026 8 11` and `... next 2026 8 10` (`.cache/champcheck/nonumpy/numpy.py` raises ImportError).
## Ranks test (RB, TE; 6 Dec 2026)
- **Done.** Branch `claude/foundation-ranks`, worktree `.claude/worktrees/ranks`. Code `scripts/dev/bakeoff/ranks/` (registry `registry.json`, frozen before any fit), test `tests/test_bakeoff_ranks.py`, report `reports/foundation_ranks.md`. Outputs only in `.cache/bakeoff_ranks/`; `.cache/bakeoff/` and the store are read only.
- **Result:** controls exact (E3, E6 rebuilt with 0 difference). A rank-only member in the blend (R3) adds RB +0.69% (z 3.3), TE +0.98% (z 8.2); members refitted with ranks (R2) RB +0.45%, TE +0.43%; stack-layer ranks (R1) and a residual fix (R4) add nothing. Ranks at least 3 days old lose RB's gain and half of TE's. Nothing adopted.
- **Last commit:** see `git log -1 claude/foundation-ranks`.
- **Resume:** `cd .claude/worktrees/ranks && scripts/dev/bakeoff/ranks/go.sh` (finished units are skipped).

## Phase 5 job 1 (the model package; 6 Dec 2026)
- **Branch:** `claude/foundation-p5`, worktree `.claude/worktrees/foundation`. Spec: the owner's decisions of 6 Dec 2026 (WR E4+s; TE E6 + the weekly-rank member + shift; RB E3 + rank member + shift this week if its replay holds, E6+s later weeks; QB/K/DEF unchanged; mean = unshifted + the champion's mean - median, floored at 0).
- **Files:** `scripts/train_blend.py` (weekly training job; numpy, LightGBM; offline), `scripts/blend_model.py` (scorer; standard library), `tests/test_blend_model.py`, `scripts/dev/bakeoff/wirein.py` (shipped-recipe tables, Wednesday ranks, offline dump; numpy), `scripts/dev/bakeoff/wirein_live.py` (live replay; stdlib), report `reports/foundation_wirein.md`. Work files in `.cache/blend/` (exports, `parity.json`, `recipes.json`, `midweek.json`, `replay_*.json`, logs).
- **Done:** training job and scorer; current exports in `data/models/` (as of 2026 W12); parity 81 position-weeks (2026 W2-11, 2025 W2-18) trees 0, linear/recipes <= 7.3e-12; shipped-recipe tables (WR +2.37%, TE +1.80%, RB +2.13% vs champion, 6/6 seasons); live replay RB/TE/WR 2026 W8-11; later weeks through the scorer; report `reports/foundation_wirein.md` (job 1 section); tests 29.
- **Verdict for the owner:** RB E3+R3+s holds on Sunday builds (live = offline) but not midweek (replay Wednesday vs E3+s -3.4%, z -2.7; full-history Wednesday ranks vs E3+s -2.38%, z -7.4, 0/6 seasons; Thursday rows also negative). Options (a) ship as specified, (b) freshness gate (needs a registered test), (c) E3+s / E6+s for RB this week. Not decided here.
- **Review fixes (6 Dec 2026, after the independent review; `reports/foundation_wirein.md`, "Review corrections and fixes"):** (1) rank key convention + coverage guard in `add_ranks` (under 30% of keyed rows matched: ranks off for the call + warning; no key = rank-free); (2) per-player state id guard in `Blend.score` (under 30% known: state off + warning); (3) `load(build=(season, week))` required: in-sample or other-season exports refused, >1 week old warns; (4) `train_blend.py freeze/extend/check/extend-check`: keyed walk-forward file `.cache/blend/wf/<pos>.json.gz` (units + frozen hyperparameter choices), `fit` refuses on any coverage gap (`WalkForwardGap`); 2026 W11 rebuilt from scratch twice byte-identical, next exports byte-identical (RB: 67 A4 sums differ by <= 3.4e-13); refits as of W12 from the keyed file equal `data/models` byte for byte; (5) scrapes count from the ledger's `first_seen` (live file: fetch time) at the build's time, game-date rule kept, MAX_AGE from the game date (2026 W8-11 replays unchanged); `score(ranked_rule=)` for a caller's per-row rule (no gate implemented); (6) reports corrected (Phase 4 shift bug: 49 position-weeks, corrected 8d numbers; RB Thursday negative 6/6; reviewer's notes for job 2); (7) exports are folders of uncompressed JSON per member (`data/models/blend_<pos>/`, sha-checked): ~315 KB/week repo growth vs 664 KB; (8) `flat_tree` refuses categorical splits; determinism proven on this machine only.
- **Tests:** `tests.test_blend_model` 58 (numpy hidden: 49 run, 9 skip); bake-off tests 31 OK in the venv; `scripts/dev/gate.py --no-numpy` 1,812 OK (34 skipped).
- **Owed to job 3:** add `tests.test_blend_model` to the offline suites in `.github/workflows/board.yml`.
- **Next:** job 2 wires `blend_model` into own_model/model (API and reviewer's notes in the report). A 2026 W12/13 run needs the caches refreshed through W12, the store and the matrices rebuilt (matrices into `.cache/blend/mat`), then `extend POS 2026 12 --root .cache/blend/mat` and `current 2026 13 --root .cache/blend/mat` (steps in the report).
- **Last commit:** see `git log -1 claude/foundation-p5`.
- **Resume (each restartable; finished exports and parity rows are skipped):**
  - `cd /home/user/nfl_fantasy/.claude/worktrees/foundation && git pull -q origin claude/foundation-p5`
  - parity: `.cache/venv/bin/python -c "import sys; sys.path.insert(0,'scripts'); import train_blend as T; T.parity([(2026,w) for w in range(2,12)] + [(2025,w) for w in range(2,19)], ['WR','TE','RB'])"`
  - tables: `.cache/venv/bin/python scripts/dev/bakeoff/wirein.py recipes`, `... midweek`, `... offline`
  - replay: `PYTHONPATH=.cache/champcheck/nonumpy python3 scripts/dev/bakeoff/wirein_live.py replay 2026 8 11 RB TE WR`
  - later weeks: `.cache/venv/bin/python scripts/dev/bakeoff/wirein.py later`; current exports: `.cache/venv/bin/python scripts/train_blend.py current 2026 12`
  - extend proof: `.cache/venv/bin/python scripts/train_blend.py extend-check RB 2026 11` (and WR, TE; `.cache/blend/extend_check_*.json`); coverage: `... train_blend.py check RB 2026 12`
  - tests: `python3 -m unittest tests.test_blend_model` (numpy hidden: `PYTHONPATH=<dir with a numpy.py that raises ImportError>`) and `.cache/venv/bin/python -m unittest tests.test_blend_model tests.test_bakeoff tests.test_bakeoff_live tests.test_bakeoff_ranks`; `python3 scripts/dev/gate.py --no-numpy`

## Phase 5 job 2 (the live build; 6 Dec 2026)
- **Branch:** `claude/foundation-p5`, worktree `.claude/worktrees/foundation`. Report: `reports/foundation_wirein.md`, "Phase 5 job 2".
- **Done:**
  - `scripts/blend_live.py`, `model.blend_values`, and the ledger and grader fields, behind `data/blend_switch.json` (**off**).
  - Switch-off proof: replay W12 identical except the fetch time; fixture board identical.
  - Data refresh: `calibrate.LAST_WEEK` {2026: 12}; store 2026 plus legacy 2020-25; matrices in `.cache/blend/mat`; `extend` W12; exports as of 2026 W13.
  - Live check with the switch on: 100% coverage, no warnings. Full +107 s, peak 4.3 GB; fast +0.1 s.
  - `tests/test_blend_live.py`: 35 tests.
  - Gate `--no-numpy` (+ blend tests): 1,905 OK.
  - `tests.test_page` on the live board: 49 OK.
- **Review fixes (6 Dec 2026; report, "Review fixes"):** (1) fast builds rebuild this week's rows from the full build's saved state (`.cache/blend_facts_*.pkl`, 311 MB) with today's statuses: forced news (Gibbs, Smith-Njigba Out) moves 20 teammates exactly as a full build (0.00); fast build 174 s, 2.54 GB, blend step 12.8 s; (2) with/without additive (blend − own, floored); (3) input profile and output band in each export, guards fall back on a gross shift (25+ columns out of range or a null rise > 0.6; output outside the walk-forward band), exports re-written as of W13 with guards (no refit); (4) 2 missed weekly fits warn, a third refuses; (5) page lines in plain words, detail to the build log; (6) grader: blend out of the own_model buckets, `blend_vs_own`; (7) failure cached on the shared Ctx, stale flag on a reused copy, challenger `change` stripped; (8) other teams' boards with the switch on, with/without unmocked. Tests: `test_blend_live` 61; gate `--no-numpy` 1,931 OK; venv 158 OK; `test_page` on the switched-on board 49 OK.
- **Owed to job 3:**
  - `tests.test_blend_live` and `tests.test_blend_model` in `OFFLINE_TESTS`.
  - The facts' sources in the Actions cache; **time the cold-cache facts download on a fresh runner** (a hard-failure risk if the job times out).
  - `.cache` entries that must persist: `blend_live_*.json`, `blend_facts_*.pkl`, `next_values_*`, the facts' sources.
  - The weekly training workflow (steps in the report; `fit` now writes the guards).
- **Next:** job 3 (CI), then the owner's switch.
- **Last commit:** `git log -1 claude/foundation-p5`.
- **Resume:** `cd /home/user/nfl_fantasy/.claude/worktrees/foundation && git pull -q origin claude/foundation-p5`
  - Live check: `python3 scripts/dev/blend_check.py --switch on [--fast] [--force-out ID,ID]` (output in `.cache/blend/check/`; the review-fix runs in `.cache/blend/j2fix/`).
  - Tests: `python3 -m unittest tests.test_blend_live`; `python3 scripts/dev/gate.py --no-numpy --extra tests.test_blend_live tests.test_blend_model`.
  - Weekly refresh: see the report's "For job 3", item 3.
