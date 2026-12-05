# Foundation rebuild: status

- **Phase:** 1, inventory and design: **complete** (branch `claude/foundation-p1`, worktree `.claude/worktrees/foundation`).
- **Deliverable:** `reports/foundation_design.md`, sections 1-7 (inventory, scheme inputs, store schema, bake-off protocol, runtime plan, risks and questions, Phase 2 work list).
- **Done:** all seven sections; probes in `scripts/dev/foundation_probes/` (participation coverage by season, play-caller list, scheme persistence, URL checks, cache coverage).
- **Last commit:** "Foundation P1: section 7 and consistency pass" (see `git log -1`).
- **Next step:** the owner reads section 6.1 (seven questions, each with a recommendation; Phases 2-3 build on the recommendations until he answers). Then Phase 2 starts with job 1 of section 7 on a new branch `claude/foundation-p2`, cut from this one.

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

## Phase 2 job 9 (Live rows, neutral games and the one load call)
- **Status:** in progress (5 Dec 2026). Branch `claude/foundation-p2`, worktree `.claude/worktrees/foundation`.
- **Done (item 1, the one load call):** `scripts/fs_build.py` `load(seasons, history=True, cache_dir=None, fetch=True,
  log=None, timings=None)`: `fs_facts.load` + `fs_facts_pbp.add` (2019..last) + `fs_facts_game.add` +
  `fs_facts_scheme.add` (2018..last); `loader_version` gains `+complete-1`. The CLI (`features_store.py build`) now
  calls it (decision 12 of features_store.py updated; the only edit there).
- **2025 through the CLI, every group** (`python3 scripts/features_store.py build 2025`, root `.cache/fstore`):
  149 s, peak 2.61 GB (the cross group added later: 56 s, of which the facts load is nearly all). Rows: pw 9,163
  (QB 989, RB 1,957, WR 3,217, TE 1,871, K 585, DEF 544), tw 544, gm 272. Columns: pw 1,881 (QB 1,129, RB 1,296,
  WR 1,208, TE 1,191, K 28, DEF 5), tw 528, gm 22, x 7. Parts 15 MB gzipped (player 11.6 MB), manifest 1.3 MB.
  `FS.validate()` clean.
- **Done (item 3, cross-group interactions):** `scripts/fsg/cross.py` (group `cross`, pw RB/WR/TE, status_dependent):
  `q_cov_ypa_man_d`, `q_cov_ypa_zone_d`, `q_cov_sack_blitz_d`, `q_cov_n_man`, `q_cov_n_zone` (the team's expected QB's
  coverage splits: player.py's expected QB, replaced from the chart when the final report rules him out; scheme.py's
  `qb_hist` of him) and `q_swap`; interactions `x_cov_edge_share` = (p_ppt_man_d - p_ppt_zone_d) * o_man_best *
  p_target_share_h4 and `x_q_cov` = (q_cov_ypa_man_d - q_cov_ypa_zone_d) * o_man_best (RB/WR/TE; job 7's `x_qb_cov`
  stays on the QB's row). `tests/test_fs_cross.py` (11 tests: hand cases, interactions, T1/T2); breaking the final
  check or the swap fails them. Built for 2025 through the CLI (pw_2025__cross, 6 columns).
- **In progress (item 2):** `scripts/fs_live.py` and `tests/test_fs_live.py` (16 tests pass) written; T7 on 2025
  Week 10 run (exceptions: legacy columns only, see the final block); 2026 Week 13 and timings next.
- **Remaining:** item 2's T7 for 2026 and timings, item 4 (fold the per-job status files into this one).
- **Resume:** `cd /home/user/nfl_fantasy/.claude/worktrees/foundation && git pull -q origin claude/foundation-p2`;
  then the next remaining item.
