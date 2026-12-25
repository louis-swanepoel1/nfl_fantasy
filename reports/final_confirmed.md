# Confirmed final: "Final" only when a feed says the game is over (25 Dec 2026)

**For the owner.** PR 137 fixed the page: a score says "Final" only when the build saw the game final. But the
build decided "final" by the clock alone: kickoff + 4 h. About 0.4% of games run longer (overtime, long reviews,
weather delays). For one of those, a build at kickoff + 4 h 08 marked the game final with a score from mid-game.
The page then showed that score as "Final". The post-game build also counted that build as done, so nothing
rebuilt when the game really ended. Now a game is final only when Sleeper's schedule feed says "complete" (or
nflverse has the result). Until then its rows stay live, and the post-game build waits for the feed and then
builds. If no feed answers, the clock decides as before and the page says so. By kickoff + 7 h the clock decides
in every case, with a warning.

Registry: `reports/registry/final_confirmed.jsonl` (primary `confirmed_after_clock`, three diagnostics; registered
at afb543fb before any build; results recorded below). Commits on `claude/final-confirmed`: e0f18480, 04544c28,
3aed27e0, e4162d9d, 5b6d174a (the rule and build-side callers), f21e0ed6 (gate, crons, timing fixture), dd1a3782
(docs, this report, registry results).

## Verdict (pre-registered primary `confirmed_after_clock`)
**Passes its registered bar; there is no switch (the rule is the build's clock, live once merged).**
- **Miss size (MAE): 0 change. Pick-right on close pairs: 0 change.** Pooled and in each season 2021 to 2026 (2026 as
  one season among six), by the identical-board proof below (24 of 24 boards). Nothing was rescored.
- **The registered bar:** V1 36 → 0, V2 15 → 0 of 60, V3 0; identical boards when every game is confirmed or the feed
  is missing; at most one extra build per unconfirmed game; gate, page, timing suites and docs_check pass; each
  offline rule has a test that fails when the rule is broken.
- **`protocol.verdict`:** the registration says its score bars do not apply. Called on the zero comparison all the
  same (gain 0 and SE 0 in each of the six seasons, with the stated reason "a game is final only when a feed says it
  is over"), it returns path **"sound"**: pooled z 0.0, 6 of 6 seasons tied, no season blocked (`season_check` empty);
  2-SE and small-win do not pass because there is no gain to measure. No targeted-rows comparison exists to pass in.
- **Every variant:** `early_final`, `nflverse_only`, `gate_runs_only` were registered as diagnostics, not built, and
  are reported under Diagnostics. None is adoptable here.

## The rule (one function, `scripts/gameclock.py`)
`gameclock.state(kickoff, now, confirmed)` returns `final` iff now ≥ kickoff + 4 h and one of these holds:
- (a) a feed confirms the game is over (`confirmed_of`): Sleeper's schedule feed says `complete`, or nflverse `result`
  is filled;
- (b) no feed speaks for the game: the fetch failed, the game isn't matched, the status is unknown, and there is no
  nflverse result. The clock decides, with one page warning ("Final scores: N game(s) called final by the clock ...");
- (c) the wait has run out (kickoff + 4 h + `CONFIRM_WAIT` 3 h = kickoff + 7 h). The clock decides, with the warning.

Otherwise (past 4 h, Sleeper says not complete, nflverse empty) the game is `live`. The rows show the points so far.
`sim.game_left` already reaches 0 at 3 h 05, so the numbers don't change; only the label does. An empty nflverse result
alone never makes a game unconfirmed. Nothing is final before 4 h, so the week roll, the Wrap's settle and the grader
can only wait for confirmation. They never move earlier.

`board.clock` gains `confirm_wait_h`, `feed` (`sleeper` / `nflverse` / `none`), and `confirmed`, `unconfirmed`,
`clock_final`: team codes of games past 4 h, by what the build saw. These fields survive `display.public_board`.

## The feed
`GET https://api.sleeper.app/schedule/nfl/regular/<season>` (already-allowed host; `api.sleeper.com` is blocked here)
returns a list of 272 rows like `{"status": "complete", "date": "2026-09-13", "home": "CAR", "away": "CHI", "week": 1,
"game_id": "202610105"}`.
- **Statuses seen (25 Dec 2026):** `complete` (225) and `pre_game` (47). No game was on, so the in-game string was
  not observed.
- **Read as not complete:** `pre_game`, `in_game`, `in_progress`, `halftime` (`gameclock.SLEEPER_OPEN`). Any other
  string counts as no feed for that game: the clock, with the warning.
- **Team codes:** mapped by `sources.SLEEPER_TO_NFLVERSE_TEAM`. All 272 rows matched nflverse games (LA@SEA included).
- **Who reads it:**
  - the build: one call (`build_board.game_feed`, 5-minute cache, never raises);
  - the gate: one call, only while some game's final window is open.
- **Live check (25 Dec, about 14:48 SAST):** HOU@PHI (kickoff Fri 25 Dec 03:15 SAST) read `complete` with nflverse
  result −4: confirmed by both feeds. The other 15 Week 16 games read `pre_game`.

## Results against the registered bar
Moments after kickoff: 3:59, 4:00, 4:08, 5:30, 6:59, 7:00. Feed states: complete, in_game, feed missing.

**V1: rows marked 'final' on a build whose feed says the game is not complete.** Fixture boards, 9 rows each.
| moment | complete (before / after) | in_game (before / after) | feed missing (before / after) |
|---|---|---|---|
| 3:59 | 0 / 0 | 0 / 0 | 0 / 0 |
| 4:00, 4:08, 5:30, 6:59 | 9 / 9 | **9 / 0** each | 9 / 9 |
| 7:00 (wait over) | 9 / 9 | 9 / 9, with the warning | 9 / 9 |

V1 before = 36, after = **0**. The 9s in the complete and feed-missing columns are correct finals, not V1.

**V2: gate decisions where a build that saw the game unconfirmed closes the window.**
- **Grid:** the 6 moments × 3 feeds × 4 run scenarios (no run, run before final, run after final unconfirmed, run
  after final confirmed). At 3:59 no window is open, which leaves 60 decisions
  (`tests/test_ci_gate.py ConfirmedFinalGate.test_v2_grid_before_and_after`).
- **Results:**

| | V2 | where |
|---|---|---|
| before (claude/stale-final `decide_final`) | **15 of 60** | every moment 4:00 to 7:00 × every feed, after an unconfirmed run |
| after (`ci_gate.final_windows`) | **0 of 60** | |
| diagnostic `gate_runs_only` | 6 of 60 | complete and feed missing at 5:30, 6:59, 7:00 |

**V3: builds that raise on a missing, malformed or partial feed.**
- **After: 0.** Tested on these feed bodies: the fetch raises, a dict, an HTML string, `None`, a list of junk, a partial
  list, an unknown status, an unmatched game. Both the build (`game_feed`) and the gate (`feed_status`, `site_seen`,
  `main`) were tested with the network failing.
- **Before: 0.** The old path made no feed call.

**At most one extra build per unconfirmed game.**
- **Setup:** a 15-minute cron grid over the 3 h window. A regular build at 4 h 10 saw the game unconfirmed, the game
  ends at 4 h 40 and the feed says complete from 4 h 45.
- **Result:** exactly 1 gate build, and it comes after the game is complete. With a flapping feed, where every build
  sees it unconfirmed, the cap still holds it to 1 (`test_at_most_one_extra_build_on_the_15_minute_grid`).

**Miss size (MAE) and pick-right on close pairs: unchanged by construction, 0 change.**
- **Scope:** 0 change pooled and in every season, 2021, 2022, 2023, 2024, 2025 and 2026 alike (2026 is one season
  among them). The rule changes when a game is labelled final, never a projection, a chance or a range. A game past
  4 h already has `sim.game_left` 0, so live and final rows carry the same number.
- **Identity proof:** the fixture board was built at 12 moments (Sunday and Monday kickoffs, each at + 3:59, 4:00,
  4:08, 5:30, 6:59, 7:00) from a checkout of `origin/claude/stale-final`. It was built again from this branch with
  every game confirmed, and again with the feed missing. The boards were compared after removing `generated_at`,
  `clock.built`, the new clock fields and the "Final scores:" warning. **All 24 comparisons were identical.**
- **Test:** the same holds in `tests/test_final_confirmed.py test_identity_confirmed_or_missing`.
- **Not applied:** protocol.verdict's score bars (nothing is scored).

## The gate (`scripts/ci_gate.py`)
**The bug.** The gate built once per game after kickoff + 4 h, within 3 h. Any counted build that started after the
4 h mark closed the window. So the 4 h 08 build of a long game saw it unfinished and closed the window, and nothing
rebuilt when the game ended.

**The fix.** `decide_final` keeps its signature. With no new keywords it is exactly the old rule, with the same
reasons. `final_windows` decides each open window (kickoff + 4 h to + 7 h). `FINAL_WINDOW = gameclock.CONFIRM_WAIT`,
so the gate and the clock cannot drift apart.

| feed now (`feed_status`) | runs since the 4 h mark | deployed board saw (`board_saw`) | verdict |
|---|---|---|---|
| not complete | any | (not read) | **waiting**: skip, "waiting: ... not confirmed final"; window open |
| complete, or no feed | none | (not read) | **build** (today's behaviour; "(no feed for it: the clock)" noted) |
| complete, or no feed | one running, or started < 25 min ago (`DEPLOY_LAG`) | (not read) | **pending**: skip; window open |
| complete, or no feed | finished | final (`confirmed`, `clock_final`, or the board already past that week) | **closed** |
| complete, or no feed | finished | unreadable, or an older board without the lists | **closed** (today's rule; never a loop) |
| complete, or no feed | 1 finished | unconfirmed, or built before the 4 h mark | **build** (the one extra) |
| complete, or no feed | 2+ finished | unconfirmed | **cap**: closed, "leaving it to the clock" (`MAX_EXTRA` = 1) |

- **Other games:** each game in its own window is decided separately. One game waiting never stops another game's
  build.
- **Network reads:**
  - Sleeper's feed: one GET, only when some final window is open.
  - The deployed board (`https://louis-swanepoel1.github.io/nfl_fantasy/data/board.json`, its `clock`): one GET, only
    for a decision that needs it (a finished counted build since the 4 h mark and a feed that isn't "not complete").
    It is memoised for the run.
- **Why board.json and not a sidecar:** the owner's board is about 90 KB in the fixture, and the last saved league
  board is 0.6 MB. It is read at most once or twice per game window, so a sidecar file (build, publish and page-test
  changes) isn't worth it. I could not reach `github.io` from this machine to measure the live size; CI can.
- **Feed missing:** this is today's rule, with one difference. If the deployed board shows the game unconfirmed (the
  build's feed worked but the gate's didn't), the window stays open for the one extra build. This is what keeps V2 at
  0 in the feed-missing column. The brief said "today's rule exactly"; see the open points.

**Cron coverage.** A game that ends near kickoff + 4 h 30 to 5 h needs a gated cron after about kickoff + 5 h 05.
Several slots had only crons near 4 h 08 to 4 h 58:
- Thu night: last cron at 4 h 53;
- Sun late 21:25: 4 h 58;
- Sun night: 4 h 48;
- Sat night 01:20: 4 h 48;
- EDT Sun late: 4 h 48 and 4 h 28;
- the Christmas and Saturday 21:30 games: only 4 h 08.

Added (gated, fast path, "# final whistle"):
- `38 6 * 11,12,1 5`: Thu night, 5 h 23
- `53 2 * 11,12,1 1`: Sun late, 5 h 28 / 5 h 48
- `38 6 * 9-12,1 1`: Sun night, 5 h 18
- `38 6 * 12,1 0`: late-season Sat night, 5 h 18 / 5 h 38
- `38 1 * 9-11 1`: EDT Sun late, 5 h 13 / 5 h 33
- dated: `38 2 26 12 *`, `38 6 26 12 *`, `38 2 27 12 *`, `38 2 3 1 *`

A new test, `test_every_usual_slot_has_a_gated_cron_for_a_long_game`, requires a gated cron from kickoff + 5 h 05 to
+ 7 h in every usual slot.

**Actions minutes.**
- **Cost of the new crons:** about 4 a week. Each costs about 1 minute when it stops in the gate, so about
  **+17 minutes a month**.
- **Builds stay the same:** a long game's build moves later, it doesn't double. The 4 h 08 cron now waits instead of
  building, and the later cron builds.
- **Worst case:** one extra fast build (about 8.5 minutes) per game whose window was crossed by a non-gate build while
  it was unconfirmed. That is rare (about 0.4% of games run past 4 h).
- **Total:** about 1,650 to 1,670 of 2,000 a month, and the repo is public.
- **Test bounds:** final crons per week ≤ 19 in Dec–Jan (was 15) and ≤ 16 in Sep–Oct (was 14).

## Callers (from the rule's build, e0f18480 to 5b6d174a)
**Changed to read the confirmation:**
- model: `board_clock`, the fallback warning, `lock_played`, `done_teams`, `played_teams`, `started_teams`;
- `start_sit`: `moved`, the row's `gs`;
- suggestions: `settled`, `matchup_state`, `_week_over_at`;
- `coming.week_state`;
- `spikes.clock` and `candidate`;
- `waivers.game_over` and the spike candidates;
- wrap_live: `state`, `build`, `run`, `median_block`, `frozen_week`, `has_finals`;
- build_board: `pick_week`, `last_finished_week` (through gameclock) and `wrap_week`;
- `ledger_wide.final_points`.

**Already correct through the row's `game_state`:** model `known_pts` and the sim.

**Kept on the clock, because they ask about kickoff or timing, not a final label:**
- `start_sit` 308 and 341, `coming` 175 and 183, suggestions 665 and 668;
- `wrap_live.final_at` and `SETTLE`, `trades.LATE_HOURS`;
- the waivers claim-run estimates;
- `grade_ledger` and `nerd_report` (after the fact).

**The page (`index.html`): unchanged.**
- `scoreState` already says "Final" only for `game_state` "final". A row the build left "live" at 4 h 08 reads
  "As of HH:MM" once the page clock passes 4 h, and "Live" before.
- Navigation still reads the page clock. For example, Start/Sit moves to his next game with "Week N: x pts at the last
  update". No score is labelled "Final" from it.
- **New timing fixture:** `timing_fixture.board("unconfirmed")` is built at BBB's kickoff + 4 h 08 with
  `clock.unconfirmed` = BBB. It is read at + 4 h 20 and later moments
  (`test_week_timing_page.test_an_unconfirmed_long_game_never_reads_final`).
- **Break check:** with the "final label reads the clock again" break, that fixture fails on "stale Final" (This week
  rows, the Wrap's "so far" chips and the starters-done count).

## Mutations (each run on a copy; the failing tests)
**Gate (this round):**
| mutation | failing tests |
|---|---|
| an unconfirmed build closes the window (`elif saw:` → `elif saw is not None:`) | `test_v2_grid_before_and_after`, `test_the_408_build_that_saw_it_unconfirmed_does_not_close_the_window`, `test_decision_table_row_by_row`, `test_at_most_one_extra_build_on_the_15_minute_grid` |
| no waiting while the feed says not complete | `test_decision_table_row_by_row`, `test_at_most_one_extra_build...` |
| no cap | `test_decision_table_row_by_row`, `test_at_most_one_extra_build...` |
| no pending check | `test_decision_table_row_by_row` |
| unreadable board builds | `test_decision_table_row_by_row`, `test_main_never_raises_when_the_feeds_fail`, `test_v2_grid...` |
| the feed reader raises | `test_feed_status_through_gameclocks_parser`, `test_main_never_raises...` |
| window not tied to `CONFIRM_WAIT` | `test_clock_constants_cannot_drift`, `test_v2_grid...`, `test_main_passes_every_kickoff...` |

**The four offline rules (previous round):**
| mutation | failing tests |
|---|---|
| `complete` read as open | 7 tests, e.g. `test_lock_played_reads_live`, `test_week_waits_for_its_last_game` |
| nflverse result ignored | `test_nflverse_result_confirms` and one more |
| unconfirmed final at 4 h | 12 tests |
| no limit on the wait | 3 tests |
| unknown string read as not complete | `test_clock_rule_without_a_feed` |
| the parser raises | 2 tests |
| confirmed final before 4 h | 3 tests |
| each caller ignoring the confirmation | its own test |

## Diagnostics (registered, not built)
**`early_final`: final before 4 h as soon as the feed says complete.**
- **How much sooner:** a median game (3 h 05) would read Final about **55 minutes sooner**, at most 4 h minus the game
  length, if Sleeper's feed turns `complete` within minutes. How fast it turns is unmeasured; no game was on today.
- **Callers it would move:**
  - the week roll (`roll_week`, `last_finished_week`, `pick_week`, `wrap_week`);
  - the Wrap's settle (`wrap_live.frozen_week`, `has_finals`);
  - the grader's realised points (`ledger_wide.final_points`);
  - the page's labels, through rows' `game_state`;
  - suggestions, coming weeks and spikes' "over";
  - the gate's window, which would open earlier.
- **Suggested BACKLOG.md §3 note (text only, not edited):** "Early final (diagnostic `early_final`, reports/final_confirmed.md):
  call a game final as soon as Sleeper's schedule feed says complete, before kickoff + 4 h (a median game ends 3 h 05,
  so ~55 minutes sooner on the page, the week roll, the Wrap settle and the grader). Today: final only from 4 h, with
  confirmation. Needs first: how fast the feed turns complete after the whistle (log the feed's status per build for a
  few Sundays), then a gate window starting at the confirmation. S–M."

**`nflverse_only`: confirmation from nflverse `result` alone.**
- **The lag is not measurable here.**
  - The one data point: `.cache/games.csv.meta.json` shows a fetch at 25 Dec 09:54 UTC (11:54 SAST) with HOU@PHI's
    result present. That game ended at about 04:20 UTC, so the result appeared within about 5 h 34 of the whistle.
  - There is no earlier fetch time to bound it from below.
  - The build also reuses a cached `games.csv`, which adds its own age.
- **Consequence:** with nflverse alone, finished games would often read live until the result lands, or until the clock
  ends the wait at kickoff + 7 h. That makes Sleeper's feed the one that matters.

**`gate_runs_only`: skip while the feed says not complete, and otherwise keep "any run since the 4 h mark closes the
window".**
- **V2 = 6 of 60** on the same grid (after 0, before 15): a build that saw the game unconfirmed still closes the
  window once the feed turns complete or goes missing.
- **Conclusion:** reading what the deployed build saw is needed.

## Not done, and open points for the reviewer
- **Feed missing in the gate:** the brief said "today's rule exactly". I also read the deployed board in that case
  (one GET, cap 1) so that a build that saw the game unconfirmed doesn't close the window. Drop it if the reviewer
  wants the literal rule; V2 would then be 3 in the feed-missing column.
- **The cap is stateless:** at most 2 counted builds since the 4 h mark while the deployed board is unconfirmed. Two
  non-gate builds (regular or team-news) that both see the game unconfirmed before it ends would use up the cap, and
  today's rule then closes the window. This is rare, because the gate itself never builds while the feed says not
  complete. A per-window state file would remove it.
- **The live site couldn't be reached from here** (`github.io` is blocked by this session's proxy), so the deployed
  board's live size and clock shape are unchecked. Older deployed boards have no `confirmed` lists, and those read as
  unreadable, which is today's rule.
- **Feed coverage:** how fast Sleeper's feed turns `complete` after the whistle, and its in-game string, are still
  unobserved. A slow feed delays "final" (and the week roll) to at most kickoff + 7 h. The feed covers the regular
  season only; playoff games use the nflverse result or the clock.
- **Page navigation:** the page's own clock (Start/Sit's next game, `ccKicked`, `spikeCaller`) still treats a game
  past 4 h as over. No score reads "Final" from it. Teaching the page `clock.unconfirmed` is a possible follow-up
  (page-only).

## Independent review (final-3-review, 25 Dec 2026): ship, no blocking findings
The reviewer changed nothing and recomputed the measures with its own scripts on the real functions.
- **V1:** 48 → 0 on its wider grid (the report's 36 on the Sunday game plus the Monday game's 3 rows × 4 moments).
  **V2:** 15 → 0 of 60. **V3:** 0.
- **Identity:** 24 of 24 boards identical to `origin/claude/stale-final` apart from the five new clock fields, the
  warning and `generated_at`.
- **Mutations of its own:** 11, all caught.
- **Live feed (about 17:02 SAST):** 272 of 272 games matched; 225 complete, 47 pre_game; Sleeper and the nflverse
  result disagree on no game.
- **Registration order:** register lines at 12:37 UTC (14:37 SAST), first code commit 12:43 UTC, results 13:32 UTC.

**Notes, none blocking; none is fixed on this branch:**
- **N1. A feed that never says complete gets no gate build.** The gate waits to kickoff + 7 h and its window shuts
  there (as registered), so the clock's final at 7 h is shown only by the next regular build. Night slots have their
  last gated cron at about + 5 h 18 to 5 h 23: a game that ends after that, or a feed still not complete then, leaves
  a truthful but stale "As of HH:MM" for up to about 11 to 15 hours. It also bites a normal game if Sleeper is slow
  to turn complete, which is unmeasured. Smallest fix: read "not complete" as no feed from kickoff + 7 h, widen the
  gate window by about 30 minutes and add one cron near + 7 h 05 per night slot.
- **N2. Sunday early has no gated cron between + 4 h 23 and + 5 h 58,** and the status is pooled per kickoff
  (`ci_gate._all`). One early game not complete at + 4 h 24 delays "Final" for every early game to about + 6 h 11
  (before: 4 h 36). Smallest fix: crons at about 22:53 and 23:23 UTC Sunday (00:53 and 01:23 SAST Monday), about
  + 9 minutes a month.
- **N3.** The cap is itself a closure after two builds that both saw the game unconfirmed: the price of "at most one
  extra build", outside the registered grid.
- **N4.** Reading the deployed board when the gate's feed is missing: the reviewer agrees with it.
- **N5.** A Sleeper in-game word outside `pre_game`, `in_game`, `in_progress`, `halftime` falls to the clock rule
  with the page warning, which is the behaviour before this branch. The real word has never been observed.
- `grade_ledger.py:160` and `nerd_report.py:493` still read the clock alone (grading after the fact).
- The reviewer's browser page run took 46 minutes on the shared CPUs (115 OK, 2 skipped).

**What can still show a wrong "Final".** A game longer than 4 h (about 0.4% of games) and, at that same build, one
of: Sleeper's feed unreachable or using a word we don't read (the clock decides, with the page warning); Sleeper
marking it complete early; or the game still on 7 h after kickoff.

## Project manager's check (25 Dec 2026)
- Full offline gate, `python3 scripts/dev/gate.py --no-numpy`, re-run on dd1a3782: 4,090 tests, 0 failed, 89 skipped, 165 modules.
- The rule recomputed directly from `gameclock.state` on the registered moments: live at 3:59 for every feed; from
  4:00 to 6:59 final for complete and for no feed, live for not complete; final for all at 7:00. `confirmed_of`: a
  result of 0 (a tie) confirms, an empty result or an unknown status is no feed.
- Targeted suites with numpy hidden (`test_final_confirmed`, `test_gameclock`, `test_ci_gate`, `test_team_news`,
  `test_timing_model`, `test_week_timing_j467`, `test_start_sit`): 178 tests OK; the V2 test prints before 15, after
  0, `gate_runs_only` 6 of 60.
- docs_check: 0 missing. The diff from `claude/stale-final` touches no `data/` file, no switch, no blend file, not
  `BACKLOG.md` and not `index.html`.
- Not re-run by me: the browser page suite and the page timing suite (worker and reviewer runs stand).
