## Phase 2 job 8 (Availability, news and room structure)
- **Status:** complete (5 Dec 2026). Files: `scripts/fsg/avail.py` (group `avail`, 77 pw columns + the interaction
  `x_a_r_inj_shr`), `tests/test_fs_avail.py` (14 tests). No fixture files (the facts are built in the test).
- **Tests:** `python3 -m unittest discover tests -p "test_fs*.py"` 104 OK and `tests.test_features_store` 38 OK, both
  also with numpy hidden. The group is reached through `FS.discover()` + `sys.modules["fsg_avail"]`.
  - T1/T2 through the store's checkers on a synthetic league (two backs, three receivers, two TEs and a kicker a
    team; absences with and without listings, reserve stints, mid-week lines, post-kickoff listings, weekly charts).
  - Own week's roster status unreachable (flipping it changes nothing; the next week reads it; a roster status in a
    report record raises `BlockedField`). A mid-week line is never read as final (only mid-week lines: every
    report/news-this-week/mates/room column null, `a_report_final` 0; next to a final line, even a later one: the
    final is read). Status table: `avail.AV is status`, no string constant of avail.py is a status.STATUS key.
  - Hand values: back from two missed games (a_miss 2, a_back 1, a_nw_r_inj 1, hamstring -> a_nw_r_soft 1; the
    second game back: share gap .15 - .075, snap gap .3, points gap 3); a teammate Out with 60 of 240 targets
    (a_mate_out_tsh .25, key teammate out, room best share .25 at severity 3); a depth demotion (1st -> 3rd: +2).
- **Deliberate breaks (restored, `__pycache__` deleted):** the roster read past the view (week <= w) fails T1, T2 and
  the own-week roster test; `final` ignored fails the mid-week test.
- **Columns (pw):** report 8 (QRWTK), report body 10 (QRWT), news 11 (QRWT), return 13 (QRWT), hurt 4 (RWT), depth 5
  (QRWTK), roster 8 (QRWTK), mates 10 (QRWT), mates news 3 (RWT), room 5 (QRWT). By position: QB 70, RB/WR/TE 77, K 21.
- **2025 real run** (cached facts, the champion's universe + Week 1 rows, 9,163 rows: QB 989, RB 1,957, WR 3,217,
  TE 1,871, K 585; DEF none): load 35 s, universe 10 s, compute 13 s, peak 2.0 GB. Mean non-null share QB .92, RB
  .88, WR .89, TE .90, K .98. All-null: none. Constant: `a_report_final` (1: history holds final reports only; live
  writes 0). Duplicates: `a_depth_ord` = `a_depth` (2025 snapshots rank every player; they differ on 2020-24 weekly
  charts), `a_ret_back1` = `a_back` at RB and WR in 2025 (they differ by construction: a player back from a
  season-start absence is a_back 1, back1 0; no such RB/WR row in the 2025 universe; TE differs).
  Cross-check on the champion's RB/WR/TE rows: a_back = om_back and min(a_miss, 8) = om_miss on 6,555 of 6,555;
  a_nw_r_inj = nw_r_inj on 4,803 of 4,809 (the 6 are absences of 9+ games: the champion passes the capped om_miss
  to news.py, so its look-back misses the listings; decision 4).
- **Decisions:** the module docstring of `scripts/fsg/avail.py` (9 items).
- **Shared-file changes wanted (not made):** none needed. Optional: `news.News` could take the season set
  (`seasons_rep`) as an argument instead of the group setting the attribute after construction.
- **Not built (by design):** game-day inactives (the row's own week's roster), Sleeper statuses/depth/news (no history).
- **Resume / check:** `cd /home/user/nfl_fantasy/.claude/worktrees/fj8 && git pull -q origin claude/foundation-p2-j8 &&
  python3 -m unittest tests.test_fs_avail -v`. Real run: the scratch script used `fs_facts.load([2025], sources=[...])`,
  `champ.pw_universe`, `FS.compute(facts, FS.REGISTRY.by("avail", "pw"), U, "pw")`.
