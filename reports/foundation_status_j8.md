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
