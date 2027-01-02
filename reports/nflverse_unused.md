# nflverse: what we read and what we don't (inventory and connection check)

Research only, 2 January 2027. Nothing live changed. Owner, 29 Dec 2026: "Nflverse.com was mentioned in a post. Saying it
contains a multitude of data. Ensure we have a connection to it. In the offseason I want a review on what we're not using
and where we could incorporate it to add value". This is step 1: the list. The shortlist and signal checks follow.

Files: `reports/nflverse_unused_inventory.json` (every dataset, every column, grouped into families, each with its
status and a file:line), `scripts/dev/nflverse_unused/inventory.py` (`probe`, `fetch`, `write`, `table`).

## In short

- **The connection works.** 22 of the 23 files our code asks for answer 200 and are current. The one 404 is 2026
  play-by-play participation, which nflverse publishes only after the post-season (expected, not a fault).
- **Next Gen Stats and ESPN QBR are current again.** The board reported them stuck at Week 13; both files now hold
  2026 Weeks 1 to 17 with no week missing (changed Sat 2 Jan 09:01 and Fri 1 Jan 14:01 SAST).
- **Week 17 is under way** (1 of 16 games played, Thu 31 Dec). Play by play, stats, snaps, NGS, QBR and ffopportunity
  already hold that game. PFR advanced stats and FTN charting stop at Week 16 (last changed 31 Dec and 30 Dec).
- **26 of 26 nflreadr `load_*` functions are in the inventory**: 30 datasets (some functions serve two or three
  files) plus `load_from_url`, a helper with no data. 18 datasets are read by a build or the Blend training, 12 are
  not read at all. nflverse.com's own dictionary lists 29 tables; every one is served by an nflreadr function.
- **Play by play: 372 columns, 72 read live, 11 research only, 289 unused** (372 of 372 dictionary columns, each in
  exactly one family). **Player stats (week): 150 columns, 90 read live, 60 unused** (150 of 150).
- **Never read:** season rosters, players, contracts, officials, NFL trades, transactions, teams, season-level
  player and team stats, season-level PFR and QBR, ffopportunity per-play files.

## Part 1: Connection

One row per file our code reads today, at the URL exactly as the code builds it for 2026. HEAD requests, 2 Jan 2027
early afternoon SAST. "Newest rows" is read from the file itself.

| Dataset | Our code builds it at | HTTP | Size MB | Last changed (SAST) | Newest rows | 2026 weeks in the file |
|---|---|---|---|---|---|---|
| player stats (week) | `scripts/sources.py:155` | 200 | 7.43 | Sat 02 Jan 2027 12:02 | 2026 Week 17 | 1-17 |
| team stats (week) | `scripts/sources.py:160` | 200 | 0.2 | Sat 02 Jan 2027 12:02 | 2026 Week 17 | 1-17 |
| snap counts (PFR) | `scripts/sources.py:164` | 200 | 2.03 | Fri 01 Jan 2027 14:01 | 2026 Week 17 | 1-17 |
| injury reports | `scripts/sources.py:169` | 200 | 0.64 | Sat 02 Jan 2027 09:01 | 2026 Week 17 | 1-17 |
| rosters (weekly) | `scripts/sources.py:176` | 200 | 13.95 | Sat 02 Jan 2027 09:02 | 2026 Week 17 | 1-17 |
| schedules, results and lines (nfldata games.csv) | `scripts/sources.py:22` | 200 | 2.2 | not sent | 2026 Week 17 (latest game with a result) |  |
| depth charts | `scripts/qb_context.py:425` | 200 | 95.0 | Sat 02 Jan 2027 09:01 | snapshot 2027-01-02T07:00:59Z (first and last 256 KB of the file; over 50 MB, not fetched whole) |  |
| play by play (.csv) | `scripts/qb_context.py:106` | 200 | 84.43 | Sat 02 Jan 2027 12:01 | 2026 Week 17 (first and last 256 KB of the file; over 50 MB, not fetched whole) |  |
| play by play (.csv.gz) | `scripts/fs_facts_pbp.py:90` | 200 | 16.84 | Sat 02 Jan 2027 12:01 | 2026 Week 17 | 1-17 |
| play-by-play participation | `scripts/fs_facts_scheme.py:96` | 404 |  | not sent | no file |  |
| FTN charting | `scripts/fs_facts_scheme.py:97` | 200 | 6.92 | Wed 30 Dec 2026 16:01 | 2026 Week 16 | 1-16 |
| PFR advanced stats week pass | `scripts/def_components.py:156` | 200 | 0.06 | Thu 31 Dec 2026 14:02 | 2026 Week 16 | 1-16 |
| PFR advanced stats week rush | `scripts/features.py:249` | 200 | 0.17 | Thu 31 Dec 2026 14:02 | 2026 Week 16 | 1-16 |
| PFR advanced stats week rec | `scripts/features.py:249` | 200 | 0.33 | Thu 31 Dec 2026 14:02 | 2026 Week 16 | 1-16 |
| PFR advanced stats week def | `scripts/def_absences.py:110` | 200 | 0.79 | Thu 31 Dec 2026 14:03 | 2026 Week 16 | 1-16 |
| Next Gen Stats passing | `scripts/fs_facts.py:109` | 200 | 0.63 | Sat 02 Jan 2027 09:01 | 2026 Week 17 | 1-17 |
| Next Gen Stats receiving | `scripts/ngs.py:32` | 200 | 1.06 | Sat 02 Jan 2027 09:01 | 2026 Week 17 | 1-17 |
| Next Gen Stats rushing | `scripts/ngs.py:32` | 200 | 0.36 | Sat 02 Jan 2027 09:01 | 2026 Week 17 | 1-17 |
| ESPN QBR (week level) | `scripts/fs_facts_game.py:63` | 200 | 3.75 | Fri 01 Jan 2027 14:01 | 2026 Week 17 | 1-17 |
| draft picks (PFR) | `scripts/calibrate.py:47` | 200 | 1.66 | Wed 30 Dec 2026 07:03 | season 2026 |  |
| combine (PFR) | `scripts/fs_facts.py:764` | 200 | 0.89 | Thu 12 Mar 2026 19:51 | season 2026 |  |
| ffopportunity expected points (weekly) | `scripts/features.py:29` | 200 | 4.55 | Fri 01 Jan 2027 15:59 | 2026 Week 17 | 1-17 |
| player id map (DynastyProcess) | `scripts/sources.py:24` | 200 | 2.65 | not sent | 12558 rows (no season or week column) |  |

Notes:
- `raw.githubusercontent.com` sends no last-modified header (games.csv, the id map). The same schedule on the
  release (`schedules/games.csv`) was last changed Sat 2 Jan 14:06 SAST.
- Depth charts for 2026 are 95 MB: since 2025 every daily update is appended with a timestamp. The newest snapshot
  is 2 Jan 2027 09:00 SAST.
- Participation exists for 2016 to 2025; the 2025 file was published on 10 Feb 2026.
- Refused here, not retried: the GitHub API, the github.com releases pages and status.nflverse.com (nflverse's
  own update-status page). So release tags that no nflreadr function serves could not be listed.

## Part 2: Inventory

One row per dataset. Sizes are the .csv content-length from HEAD (2021 to 2026 summed; for a one-file dataset the
whole file). We can read csv and csv.gz on the standard library; parquet, rds and qs we cannot. Seasons were probed
at 1999 and 2016 to 2026, and bisected in between when 1999 was missing.

| Dataset (nflreadr function) | Status | Columns | Read live | Research only | Unused | Seasons | MB 2021-26 | Formats | A week's rows before its kickoffs? | First citation |
|---|---|---|---|---|---|---|---|---|---|---|
| play by play (`load_pbp`) | read_live | 372 | 72 | 11 | 289 | 1999-2026 | 582.47 | csv, csv.gz, parquet, rds | no | `scripts/coverage.py:56` |
| play-by-play participation (`load_participation`) | read_live | 26 | 10 | 1 | 15 | 2016-2025 | 193.5 | csv, parquet, rds | no | `scripts/coverage.py:54` |
| player stats (week) (`load_player_stats`) | read_live | 150 | 90 | 0 | 60 | 1999-2026 | 49.74 | csv, csv.gz, parquet, rds | no | `scripts/build_board.py:109` |
| player stats (reg/post/regpost season totals) (`load_player_stats`) | unused | 148 | 0 | 0 | 148 | 1999-2026 | 5.26 | csv, csv.gz, parquet, rds | no |  |
| team stats (week) (`load_team_stats`) | read_live | 138 | 78 | 0 | 60 | 1999-2026 | 1.34 | csv, csv.gz, parquet, rds | no | `scripts/build_board.py:116` |
| team stats (reg/post/regpost season totals) (`load_team_stats`) | unused | 136 | 0 | 0 | 136 | 1999-2026 | 0.12 | csv, csv.gz, parquet, rds | no |  |
| snap counts (PFR) (`load_snap_counts`) | read_live | 16 | 16 | 0 | 0 | 2012-2026 | 14.0 | csv, csv.gz, parquet, rds | no | `scripts/def_absences.py:188` |
| injury reports (`load_injuries`) | read_live | 16 | 16 | 0 | 0 | 2009-2026 | 4.38 | csv, csv.gz, parquet, rds | yes | `scripts/def_absences.py:188` |
| rosters (season) (`load_rosters`) | unused | 36 | 0 | 0 | 36 | 1999-2026 | 6.05 | csv, csv.gz, parquet, rds | yes |  |
| rosters (weekly) (`load_rosters_weekly`) | read_live | 36 | 25 | 0 | 11 | 2002-2026 | 90.57 | csv, csv.gz, parquet, rds | unknown | `scripts/features_store.py:101` |
| depth charts (`load_depth_charts`) | read_live | 12 | 7 | 0 | 5 | 2001-2026 | 161.65 | csv, csv.gz, parquet, rds | yes from 2025 | `scripts/features.py:123` |
| Next Gen Stats (passing, receiving, rushing) (`load_nextgen_stats`) | read_live | 51 | 41 | 1 | 9 | 2016-2026 | 6.17 (one file, all seasons) | csv, csv.gz, parquet, rds | no | `scripts/features_store.py:99` |
| PFR advanced stats (week: pass, rush, rec, def) (`load_pfr_advstats`) | read_live | 50 | 33 | 0 | 17 | 2018-2026 | 9.47 | csv, csv.gz, parquet, rds | no | `scripts/def_absences.py:188` |
| PFR advanced stats (season: pass, rush, rec, def) (`load_pfr_advstats`) | unused | 78 | 0 | 0 | 78 | unknown | 1.78 (one file, all seasons) | csv, csv.gz, parquet, rds | no |  |
| ESPN QBR (week level) (`load_espn_qbr`) | read_live | 32 | 20 | 0 | 12 | 2006-2026 | 3.75 (one file, all seasons) | csv, csv.gz, parquet, rds | no | `scripts/features_store.py:105` |
| ESPN QBR (season level) (`load_espn_qbr`) | unused | 24 | 0 | 0 | 24 | unknown | 0.57 (one file, all seasons) | csv, csv.gz, parquet, rds | no |  |
| FTN charting (`load_ftn_charting`) | read_live | 29 | 19 | 0 | 10 | 2022-2026 | 38.53 | csv, parquet, rds | no | `scripts/fs_facts_scheme.py:140` |
| schedules, results and lines (`load_schedules`) | read_live | 46 | 42 | 0 | 4 | 1999-2026 | 2.2 (one file, all seasons) | csv, csv.gz, parquet, rds | yes for kickoff, rest, lines, roof, surface, coaches, stadium; no for scores, overtime, as-played temp and wind | `scripts/actuals.py:93` |
| draft picks (PFR) (`load_draft_picks`) | read_live | 36 | 18 | 0 | 18 | 1980-2026 | 1.66 (one file, all seasons) | csv, csv.gz, parquet, rds | yes for the pick itself; career totals | `scripts/calibrate.py:71` |
| combine (PFR) (`load_combine`) | read_live | 18 | 17 | 0 | 1 | 2000-2026 | 0.89 (one file, all seasons) | csv, csv.gz, parquet, rds | yes | `scripts/features_store.py:101` |
| contracts (OverTheCap) (`load_contracts`) | unused | 26 | 0 | 0 | 26 | unknown | 2.12 (one file, all seasons) | csv.gz, parquet, rds | unknown |  |
| officials (`load_officials`) | unused | 8 | 0 | 0 | 8 | unknown | 3.45 (one file, all seasons) | csv, csv.gz, parquet, rds | unknown |  |
| players (ids and bio) (`load_players`) | unused | 39 | 0 | 0 | 39 | unknown | 7.71 (one file, all seasons) | csv, csv.gz, parquet, rds | yes |  |
| teams (names, colours, logos) (`load_teams`) | unused | 16 | 0 | 0 | 16 | unknown | 0.02 (one file, all seasons) | csv, csv.gz, parquet, rds | yes |  |
| NFL trades (`load_trades`) | unused | 11 | 0 | 0 | 11 | unknown | 0.29 (one file, all seasons) | csv, csv.gz, parquet, rds | yes |  |
| transactions (`load_transactions`) | unused | 12 | 0 | 0 | 12 | 1999-2026 | 4.68 | csv, csv.gz, parquet, rds | yes |  |
| ffopportunity expected points (weekly) (`load_ff_opportunity`) | read_live | 159 | 43 | 0 | 116 | 2006-2026 | 31.71 | csv, parquet, rds | no | `scripts/features.py:106` |
| ffopportunity expected points (per pass play, per rush play) (`load_ff_opportunity`) | unused | 75 | 0 | 0 | 75 | 2006-2026 | 92.33 | csv, parquet, rds | no |  |
| player id map (DynastyProcess) (`load_ff_playerids`) | read_live | 35 | 14 | 0 | 21 | unknown | 2.65 (one file, all seasons) | csv, rds | yes | `scripts/build_board.py:595` |
| FantasyPros expert ranks (DynastyProcess: draft, week, all) (`load_ff_rankings`) | read_live | 25 | 11 | 0 | 14 | unknown | 0.96 (one file, all seasons) | csv, rds | yes, dated by scrape; policy | `scripts/ci_gate.py:351` |
| (helper: loads any URL; no dataset) (`load_from_url`) | not a dataset | | | | | | | | | |

How "read" was decided: a column counts as read when its name is a string, or a word in a field list, in one of
our files that reads that dataset. Read live = that file is imported by a board build or the weekly Blend training
(or is an offline fit whose saved parameters are live). Research only = named only by a research script. The
feature store keeps every column of the files it loads, so for those datasets a column is read only when a feature
generator (`scripts/fsg/*.py`) names it. A name shared by two datasets in one file counts for both, so the unused
lists are if anything short.

### Play by play: unused columns by family (289)

| Family | Unused | Read live | Examples of what is unused |
|---|---|---|---|
| Expected pass | 1 | 1 | `xpass` (we read `pass_oe`) |
| Completion probability | 1 | 1 | `cp` (we read `cpoe`) |
| Expected YAC | 5 | 0 | `xyac_mean_yardage`, `xyac_epa`, `xyac_success`, `xyac_fd` |
| Win probability | 26 | 1 | `wpa`, `vegas_wp`, `home_wp_post`, air and YAC WPA |
| Expected points and EPA | 28 | 2 | `ep`, `air_epa`, `yac_epa`, `comp_air_epa`, scoring chances (`td_prob`, `fg_prob`) |
| Drive and series | 20 | 4 | `drive_play_count`, `drive_time_of_possession`, `drive_inside20`, `drive_start_yard_line`, `series_result` |
| Penalties and replay | 9 | 0 | `penalty_type`, `penalty_yards`, `penalty_player_id` |
| Pressure, sacks and hits | 15 | 2 | who hit or sacked (`qb_hit_1_player_id`, `sack_player_id`), `tackled_for_loss` |
| Tackles and pass defence | 33 | 0 | tackler and `pass_defense_1_player_id` ids |
| Fumbles | 24 | 1 | `fumble_forced`, who fumbled and recovered |
| Special teams | 32 | 1 | punt and kickoff outcomes, returner ids |
| Kicks and conversions | 6 | 3 | `two_point_conv_result` (4 more are research only: `kick_distance`, `kicker_player_id`) |
| Clock, down, field position | 13 | 4 | `qtr`, `play_clock`, `end_yard_line` (3 research only: `goal_to_go`, `ydstogo`, `game_seconds_remaining`) |
| Personnel and formation | 2 | 0 | `shotgun`, `no_huddle` (personnel itself is in participation) |
| Pass and run detail | 4 | 17 | `pass_length`, `yards_after_catch`, `incomplete_pass` |
| Timeouts, score state, scoring plays, down conversions | 26 | 6 | `posteam_timeouts_remaining`, `third_down_converted`, `td_player_id` |
| Ids, names, laterals, venue, description | 44 | 29 | `receiver_id`, `fantasy_player_id`, `desc`, `surface`, lateral ids |

### Other unused columns worth knowing

- **Player stats (week), 60 unused:** defensive player lines (`def_tackles_solo`, `def_qb_hits`, `def_pass_defended`:
  11), kicking detail (`fg_long`, `fg_missed_40_49`, `gwfg_att`, `pat_blocked`: 20), punting (13), fumble detail (12),
  penalties and misc yards (3), `position_group`.
- **Participation (2016-2025), 15 unused:** `offense_formation`, `defense_players`, `players_on_play`, `n_offense`,
  `n_defense`, `time_to_throw`, `ngs_air_yards`, position lists. `was_pressure` is research only.
- **FTN charting, 10 unused:** `read_thrown`, `is_interception_worthy`, `is_throw_away`, `is_qb_fault_sack`,
  `is_trick_play`, `n_offense_backfield`, `starting_hash`, `is_qb_sneak`.
- **PFR advanced stats (week), 17 unused:** coverage allowed by each defender (`def_adot`, `def_yards_allowed_per_tgt`,
  `def_passer_rating_allowed`, `def_completions_allowed`), `def_missed_tackles`, and rate versions of counts we read.
- **ffopportunity weekly, 116 unused:** 73 are the team-level `*_team` columns; the rest are actuals and
  actual-minus-expected splits (`*_yards_gained_diff`, `*_touchdown_diff`, `*_first_down_diff`, two-point).
- **Next Gen Stats, 9 unused:** plain totals we already have elsewhere; `avg_rush_yards` is rebuilt as a rate.
- **Injuries:** the dictionary lists `date_modified` (when a line was posted); the 2026 file no longer has it.

## Found on the way

- `CLAUDE.md` says "NGS and participation tested, not inputs". That holds for `own_model.py`. The Blend (live at RB,
  WR and TE) does train on Next Gen Stats, FTN charting, PFR advanced stats, ESPN QBR, ffopportunity and past-season
  participation through the feature store (export features such as `p_ngs_rush_*`, `p_ftn_*`, `o_ftn_blitz_*`).
- nflreadr's own dictionary for player stats is the old 48-column one; nflverse.com/dictionary has the current 150.
- `BACKLOG.md` has no section "nflverse: what we don't use yet" (checked in this worktree and on origin/main); none
  was created. The owner's 29 Dec request and the 2 Dec own-indicators rule are not lines in
  `reports/owner_decisions.jsonl`; they come from the brief and `BACKLOG.md` line 732.
- Downloads for this step: 44 requests, 72.8 MB (log in the scratch folder), every file under 50 MB.
