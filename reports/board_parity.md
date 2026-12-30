# Board parity: every team's board the same as the owner's

Owner, 29 Dec 2026: "Other teams' boars should look the same as mine. Work it as a template. I want anyone to be
able to use it next year". Option cards the same day: "Same look, same schedule (Recommended)" (every board: same
sections, same build status, same schedule; measure the extra minutes first) and "Any Sleeper league" (the
template is a separate off-season job). Owner first stays (30 Nov 2026: "I am the one paying and the main user").
The two 29 Dec answers are in the project brief but **not yet in `reports/owner_decisions.jsonl`** (93 lines, the
same on origin/main); the chief of staff adds them.

Pre-registration: `reports/registry/board_parity.jsonl`, idea `board_parity_schedule`, primary
`all_every_build_one_job` (commit 782ab1f4). Round 1 changes nothing live.

## Summary

- **23 differences** from your board on the other 11: **11 must go**, 10 are legitimate, **2 need your answer**
  (6 questions in all, section 3.4). No section, menu or view is missing on any board.
- **Today** the others are rebuilt 8 times a week (06:10 SAST daily, Wednesday 18:10 SAST) and at merges, yours
  19 times plus game days; on Tue 29 Dec, 09:40 SAST, all 11 were **11.79 hours behind yours**.
- **Cost of parity:** the 11 boards take **92 s median, 134 s at the worst tenth** (132 builds; 8.4 s a team).
- **Minutes are not billed** (public repository, 0 billable ms on 4 runs): the 2,000 budget does not bind. Run
  time is about 20,000 minutes a month today (18,262 from 1 to 29 Dec); parity adds about 132 to 145.
- **Your board** is published about 39 minutes after its build starts (30 are the browser test). The chosen
  variant moves it **0 s** later; the registered primary would move it 92 s median, 134 s at the worst tenth.
- **Verdict:** the primary (all boards before one deploy) **fails**, 134 s against a 60 s bar. **By the registered
  rule no fallback qualifies either** (the kickoff test fails for today's build with no other board added), so
  round 2 has no variant to build until you answer Q1 and Q2. The recommendation is **`two_deploys`** (yours as
  today, the others about 2.5 minutes later; 2.6 on the one fast build timed, locally, section 6).
- **Round 2:** 3 build tasks, 17 named tests that fail on today's main, 9 rule lines to change (section 3).

## 1. Differences (round 1, task 1: audit)

**What was compared.** The live site on Tue 29 Dec 2026, fetched 09:40 SAST: `data/board.json` (the owner's,
roster 11), `data/teams.json` and `data/boards/1..12.json`.

- By script: `python3 -I scripts/dev/parity/audit.py <data dir>` (standard library; key tree to depth 4, sections,
  list lengths, card kinds, warnings, freshness; exits 0). Every count below marked (audit) is its output.
- By rendering: `node scripts/dev/parity/render.mjs <index.html> <data dir> <out.json>` (after `tests/smoke.mjs`;
  playwright from `/opt/node-tools`): this branch's `index.html` over the fetched data at 390x664, the owner's page,
  `?team=1..12`, `?pick`, `?team=99` and Switch team, all 12 views (This week, Waivers, Start/Sit, Trades, Wrap,
  League, Keepers, Future weeks, Team usage, Draft board, How this works, Switch team), the page clock pinned 1 h
  after the owner's build, plus the age warnings at +1, +9, +20 and +44 h. Counts marked (render) are its output.

**Headline numbers.**

- Freshness (audit): the owner's board was built Tue 29 Dec 02:50 SAST; all 11 other boards Mon 28 Dec 15:03 SAST,
  **11.79 hours older**, each `stale: true` in `teams.json` with reason "skipped: owner-only build" (11 of 11).
  The owner's own copy `boards/11.json` equals `board.json` exactly.
- Sections (audit): all 33 top-level keys exist on all 12 boards; the same 21 keys under `trades`; warnings 0 on
  every board. The only top-level difference is `future` (null on the owner's, filled on 8) and `late_swap` /
  `qb_changes` emptiness, all from the 11.79 h gap or the roster (below).
- Page (render): 15 pages, 0 JavaScript errors; the bottom bar and the More menu are the same on 11 of 11; no view
  is switched off on any board. No heading, legend or empty-state line differs because of who the team is, except
  the rows marked MUST GO below.
- Shape (audit): 79 paths differ on at least one board, 5 of them on all 11. **Two differ on all 11 because the
  team is not the owner** (`wrap.live.matchup.win_prob_before`, `wrap.prev.by_roster`); the other 77 follow the
  roster or the build time (for example `keepers.best[]` on 11 others and not the owner's: the owner's verdict is
  "Keep nobody on the picks you hold").

### 1.1 The table

Verdicts: **MUST GO** = differs because the team is not the owner, against "Same look, same schedule";
**LEGITIMATE** = the board is about that team, the picker flow, or the same rule for everyone; **ASK** = the
owner's call. "Boards" is how many of the 11 show it today; "code" means the branch exists but today's data does
not exercise it.

| # | Difference | Where seen | Boards of 11 | Cause: file › function | Verdict | What round 2 changes |
|---|---|---|---|---|---|---|
| 1 | Built less often: only the 04:10 UTC (06:10 SAST) build, Wednesday's 16:10 UTC (18:10 SAST), a merge to main or a manual run; every other build serves the last good board | `generated_at` 11.79 h behind; `teams.json` `stale: true`, "skipped: owner-only build" | 11 (audit) | `.github/workflows/board.yml` › step "Build data/board.json", `OTHER_TEAMS_BUDGET` 600 or 0; `scripts/league_boards.py` › `budget`, `build_others` (`left <= 0` → skipped) | MUST GO | The primary: every build type builds all 11 after the owner's (task 2 measures A, B, C first) |
| 2 | No team-news (fast) build at all: `FAST_BUDGET = 0.0`, so inactives and today's statuses never reach another board before kickoff | code; today's gap is a fast final-whistle build (owner 02:50 SAST, others not) | 11 (audit, same rows as 1) | `scripts/league_boards.py` › `FAST_BUDGET`, `budget(fast)`; `scripts/build_board.py` › `main` (`others = LB.budget()`) | MUST GO | Fast builds build the others too; owner written first; gate (2) of the registered primary (latest cron still deploys before kickoff) |
| 3 | Age notice differs: the owner's page warns at 8 h ("Built 9h ago: the update may have failed."); another team's only past 30 h ("This board is 1 day old … Check Sleeper before you lock.", header " · 1 day ago") | render: +9 h owner flag, team none; +20 h and +44 h team notice | 11 (code; render probe on team 1) | `index.html` › `render` (`meta.other`, `OTHER_STALE_H = 30`, the `ageH <= 8` branch) | MUST GO | One status rule for every board. Build-status work (row 20) replaces the owner's 8 h flag; the `meta.other` 30 h branch then has to read the same status |
| 4 | Notice wording names the owner and the daily schedule: "Other teams are updated once a day, after the owner's." | render: stale notice; also the no-board message | 11 (code) | `index.html` › `reasonText` (teams.json reasons "skipped:", "timed out:", "failed:") | MUST GO | Reword once the schedule is the same: "skipped:" no longer the normal case; "timed out" / "failed" keep their words (best effort stays) |
| 5 | Switch team legend: "Boards for other teams can be a few hours older than the owner's." | render: Switch team view, every board (the owner's too) | 12 pages | `index.html` › `openTeams` | MUST GO | Remove with row 1 |
| 6 | Wrap hero lacks "Before kickoff we gave you 58%." : `wrap.live.matchup.win_prob_before` filled on the owner's (0.5783), null on the others | audit: null on 11; `index.html` › `renderWrap` live hero (`odds` line) | 11 (audit) | `scripts/wrap_live.py` › state dict, `"pregame_matchup": … if inp.primary else None`; the value is the ledger's `decisions.matchup` for the owner only (`scripts/build_board.py` › `gather`, `inputs.pregame_matchup`) | MUST GO | Keep each team's pre-kickoff win chance (per-team store or the wide ledger) and pass it for every roster |
| 7 | Trade search gets 8 s for another team, 25 s for the owner (fewer or shallower fair trades and search results when the clock runs out) | code; not visible today: trades are closed, `trades.suggested` 0 on all 12 (audit list lengths) | 11 (code) | `scripts/league_boards.py` › `OTHER_TRADE_BUDGET`, `team_inputs(trade_budget=…)`; `scripts/model.py` › `build_board` (`tools_budget=inp.trade_budget`); `scripts/trade_tools.py` › `TIME_BUDGET` | MUST GO | Same budget for all; task 2 measures what 11 x up to 25 s costs, else one shared search (diagnostic `faster_others`) |
| 8 | Per-team time limits: 180 s a team, 600 s for all (900 in code), over it the team keeps its last board | code; 0 timed out today (reasons: 11 "skipped: owner-only build") | 0 today | `scripts/league_boards.py` › `PER_TEAM_MAX`, `FULL_BUDGET`, `_alarm`, `build_others` | LEGITIMATE (owner first: another team never fails or delays the build) but its **result** must show as the same build status, see row 3 | Keep the guard; size it from task 2's timings |
| 9 | A team not rebuilt keeps its last good board; `teams.json` row `stale`, `built_at`, `reason` | audit: 11 stale | 11 | `scripts/league_boards.py` › `last_good`, `teams_index` | LEGITIMATE as a fallback; MUST GO as the normal case (row 1) | After round 2 a stale row means a failure, not the schedule |
| 10 | The owner's board carries every team's wrap part: `wrap.prev.by_roster` (11 teams, 106,837 bytes compact) | audit: on the owner's only, 11 of 11 | 11 (audit) | `scripts/wrap.py` › `for_roster` strips it for others; the owner's board is built from `inp.wrap` without `for_roster` (`scripts/build_board.py` › `main`) | MUST GO (no visible effect; a field that differs by owner, 107 KB on the phone) | Owner's wrap through `for_roster` too |
| 11 | Season-guard lines only for the owner: a page warning and the Wrap Scorecard's guard notes ("Switch it off?") | code; no guard has fired: warnings 0 on all 12 (audit) | 0 today | `scripts/build_board.py` › `main` (`season_guard.owner_warnings` after the others' snapshot); `scripts/wrap.py` › `for_roster` (drops `guard` notes) | ASK: the guard asks the owner a model question. Show the same line to every team, or keep it the owner's? | As answered |
| 12 | Warning "Week N's final scores unavailable …; the Wrap keeps its last scores" only on the owner's | code | 0 today | `scripts/wrap_live.py` › `refresh_frozen` (`if getattr(inp, "primary", True)`) | MUST GO | Same warning for the team it concerns |
| 13 | Other teams' warnings start from a snapshot taken before the owner's board is built, so a section that fails softly while building the shared work shows on the owner's page only | code; 0 warnings anywhere today | 0 today | `scripts/build_board.py` › `main` (`base_warnings = list(inputs.warnings)`); `scripts/league_boards.py` › `team_inputs(warnings=list(base_warnings))` | MUST GO for league-wide warnings (shared `Ctx` work); LEGITIMATE for the owner's roster-only ones | Split shared-work warnings from roster ones and pass the shared ones on |
| 14 | Waiver moves on every board are scored on the owner's `config.json` goals ("scored on your goals: playoff odds x 1 …") | audit: `goals` the same on 11 of 11 | 11 | `scripts/model.py` › `build_board` (reads `config.json` "goals"); `scripts/stakes.py` › `goals` | LEGITIMATE today (same look, same numbers rule); template blocker (list below) | None |
| 15 | A `config.json` `trade_targets` watch list would show on every team's Trades | code; `trades.targets` 0 on all 12 (audit) | 0 today | `scripts/trades.py` › `trades_block` (reads `config.json`) | ASK: the owner's watch list on another team's page; none is set. Owner's board only, or drop the key? | As answered; template blocker |
| 16 | Trade chart history and the ADP history are written by the owner's build only | code | no visible effect | `scripts/model.py` › `build_board` (`write_history=inp.primary`); `scripts/draft_board.py` › `build` (`inp.primary and not replay`) | LEGITIMATE (one shared file, written once a build; every board reads it) | None |
| 17 | Ledger: `data/ledger_board.json`, signals and the wide rows come from the owner's build; others add only their free agents | code | no visible effect | `scripts/build_board.py` › `main`, `wide_rows`, `on_board` | LEGITIMATE (private grading; accuracy and the Wrap's league parts are the same on 11 of 11, audit) | None; row 6 may reuse the wide ledger |
| 18 | League odds: with others to build, one simulation serves every board (`league_view`); on an owner-only build the owner's board takes `_odds()` alone | code | no visible effect claimed ("same draws, same owner numbers") | `scripts/model.py` › `build_board` (`inp.all_teams`), `shared`; `scripts/build_board.py` › `main` (`inputs.all_teams = others > 0`) | LEGITIMATE; goes away with row 1 (every build then takes the shared path) | Task 2 confirms the owner's numbers are the same on both paths |
| 19 | File form and load path: `board.json` indented, `boards/{id}.json` compact; `teams.json` fetched only for another team, `?pick` or Switch team; `?team=<owner id>` clears the choice; picker, "No board for X yet" and the team list | render: `?pick` 12 rows, `?team=99` "Team not found", Switch team → `?team=1#/week`, remembered "1" | all | `scripts/league_boards.py` › `write_board`; `index.html` › `loadTeam`, `loadOwner`, `startPick`, `showMissing`, `teamsHTML` | LEGITIMATE (the picker flow; same content) | None |
| 20 | Build status coming for the owner (branch `claude/build-status`, local, not on origin yet): `board.build_due_utc` (`scripts/build_due.py`), a green / orange / red line atop How this works (`buildStatus`, cut-offs 1 h and 6 h), the 8 h flag removed from the main page. Another team's board is stamped with `others=True`: its "next build" is only the crons that rebuild other teams (`build_due.OTHERS_CRONS`) | branch diff: `index.html` +28, `scripts/league_boards.py` +5, `scripts/model.py` +8 | 11 (once merged) | `scripts/league_boards.py` › `build_others` (`build_due.stamp(board, …, others=True)`); `index.html` › `buildStatus`, `render` | MUST GO: the status is on every board already, but against a slower schedule | With row 1, stamp every board from the one cron list (drop `others=True` / `OTHERS_CRONS`), and fold rows 3 and 4 into this one status |
| 21 | `public_board` strips weights, coefficients and factor tables | audit: owner's copy equals `board.json`; same writer for all | all | `scripts/display.py` › `public_board`; `league_boards.write_board`, `last_good` | LEGITIMATE (same for every team; owner, 5 Dec 2026) | None |
| 22 | The owner's team name on another board | audit: 11 of 11, only where it is a league member: opponent (1), league and waiver tables, draft order, pick holders, past trades, trade chart | 11 | league-wide lists | LEGITIMATE (no text names it as the owner's; the only "owner" wording on a page is rows 4 and 5) | None |
| 23 | Sections that differ with the team's own state, not with ownership: `future` (null on the owner's, filled on 8: the owner's build came after the week's last game); "Future lineups" on 8; Wrap "Bye week" hero and no review / Scorecard / Challengers folds on the 4 teams with no Week 15 game (12 headings); League "Title odds" vs "Last place" (6 / 6); Keepers "Gamble on" open vs "Long shots (N)" (10); `suggestions.trades[]` (owner and 1 other: a pick worth trading back for); "Your calls" (6 without: no lineup change to report); K/DEF pivots, plans, second looks | audit shape rows; render headings | as stated | `index.html` › `renderWrap`, `renderLeague`, `renderKeepers`, `renderComing`; `scripts/future.py`, `scripts/keepers.py`, `scripts/waivers.py` | LEGITIMATE (the same rule gives the owner the same page in the same state) | None. Re-run both scripts on a same-build set in task 2 to remove the build-time rows |

Every other-team branch the brief's greps found is in the table: `OTHER_STALE_H`, `meta.other` (3), `reasonText`
and the three reason words (4), `loadIdx` and the picker (19), the Switch team legend (5), "This board is N days
old" (3), the 8-hour warning (3, 20), `team_inputs` (7, 13), `build_others` (1, 8), `OTHER_TRADE_BUDGET` (7),
`PER_TEAM_MAX` / `FULL_BUDGET` / `FAST_BUDGET` (2, 8), `last_good` and `teams_index` (9), `build_board.py` owner-only
additions (11, 13, 17), `model.shared` and `all_teams` (18), `display.public_board` (21), `wrap.for_roster` (10, 11),
`inp.primary` in `model.py`, `draft_board.py`, `wrap_live.py` (6, 12, 16), `config.json` `goals` and `trade_targets`
(14, 15). `roster_id` from `config.json` elsewhere (`backtest.py`, `grade_ledger.py`, `own_week.py`) is research
and grading: no visible effect.

**Tally.** MUST GO 11 rows (1–7, 10, 12, 13 in part, 20); LEGITIMATE 10 (8, 9, 14, 16–19, 21–23); ASK 2 (11, 15).

**Limits of this audit.**

- The other boards are 11.79 h older than the owner's, from a different kind of build (a full build after a merge
  against a fast final-whistle build), so build-time and roster differences are mixed in the 77 "state" paths.
  Rows 6 and 10 hold on every board whatever the time; the rest of the MUST GO rows are traced in code. A
  same-build set (task 2 builds one) settles the remainder: run both scripts on it.
- Trades are closed for the season, so row 7's effect cannot be seen in data; no season-guard fire and no warning
  exists today, so rows 11–13 are code-only.
- Not checked: whether a kicked-off player on another board reads the same pre-kickoff record (`ledger.pregame`)
  as on the owner's. No owner gate in the code (`inp.primary` has only the uses in rows 6, 12, 16).

### 1.2 Questions for the owner (ASK rows)

1. Row 11: when the season guard fires, should every team's page show the line, or only yours (today's rule,
   25 Dec "Watch and tell")?
2. Row 15: a trade watch list from `config.json` would show on every team's Trades. Yours only, or remove the key?

### 1.3 "Any Sleeper league" template blockers met on the way (not worked on)

- `config.json` holds one `league_id` and one `roster_id` (11): the build has one owner; `data/board.json` is that
  roster's and the page's default.
- `config.json` `goals` and `trade_targets` are one person's, applied to every board (rows 14, 15).
- `scripts/ci_gate.py` › `SITE_BOARD` is this repo's Pages URL; CLAUDE.md names the live site.
- The page says "the owner's" twice (rows 4, 5) and `teams.json` has `owner_roster_id`.
- Times are written as SAST in board fields and page text (`first_lock_sast`, "Built … SAST", the build-status line).
- The private `ledger` and `blend-train` branches, the Actions caches (`.cache/boards`) and the cron list in
  `board.yml` belong to this repo; a new league starts with none of them.
- League rules that Sleeper does not publish are written in code and CLAUDE.md (keepers, toilet bowl); seen in
  board fields (`keepers`, `bracket`), not examined.
- `scripts/backtest.py` has the team name "Questionable at Best" as a literal (research only).

## 2. Schedule and minutes (round 1, task 2)

Every number below is printed by `scripts/dev/parity/minutes.py` from saved `gh api` REST output (runs, jobs, the
kept lines of 325 gate and build logs, 4 timing calls) for `board.yml`, 1 Dec 2026 02:00 SAST to 29 Dec 2026
08:56 SAST: 506 completed runs, ids 46556543386 to 52468506354. The raw files are committed as
`scripts/dev/parity/inputs/actions_runs_2026-12-01_29.tar.xz` (352 KB; unpack it and pass its `runs/` directory to
the script; section 6 has the commands). Cells are median / p90 in seconds unless they say otherwise. Nothing
live changed.

### 2.1 Verdict

- **Primary `all_every_build_one_job`: FAIL** by the registered rule, unchanged. The 11 other boards add **92 s
  median, 134 s p90** to the owner's publish (132 CI builds, all 11 built every time, max 192 s, never near the
  600 s budget); the bar is 60 s. Conditions: (1) no, (2) no, (3) yes, (4) yes (not billed).
- **Condition (2) fails for today's build, before any other board is added.** A build takes a median 39 minutes
  from start to deployed (team-news builds: 2,361 s median, 2,743 s p90, n = 16), of which the browser smoke test
  is 30 minutes (1,787 / 2,037 s). A cron at kickoff - 22 min would deploy 24 minutes after kickoff. So by the
  letter **no variant passes**, the diagnostics included, although two of them leave the owner's path exactly as
  it is. The threshold was not changed; this needs the chief of staff's or the owner's word.
- **`two_deploys` is the first diagnostic in the registered order that meets every condition a variant can
  affect**: (1) A = 0 by construction, (3) every board on every build, (4) not billed, B about 2.5 minutes on full builds
  and 2.6 on the one local fast build (bar 10).
  It is estimated, not built.
- **How much 60 s matters:** the owner's board is published a median 39 minutes after its run starts, and the run
  itself starts a median 4 h 46 after its cron (regular builds, n = 74; 68 over an hour late, 44 over four hours).
  The 134 s is 5% of one and under 1% of the other.

### 2.2 Measured, by build class

| Build class | runs | built | deployed | gate s | build job s | tests s | board step s | smoke s | deploy job s | start to deployed s | minutes a run |
|---|---|---|---|---|---|---|---|---|---|---|---|
| pull request | 185 | 173 | 0 | - | 2,046 / 2,970 | 287 / 410 | 290 / 587 | 1,300 / 1,997 | - | - | 55 / 74 |
| push to main (full + others) | 118 | 117 | 117 | - | 2,233 / 3,031 | 295 / 419 | 400 / 741 | 1,522 / 1,969 | 10 / 15 | 2,337 / 3,244 | 46 / 60 |
| gate stop | 72 | 0 | 0 | 7 / 10 | - | - | - | - | - | - | 1 / 1 |
| regular full, owner only | 45 | 40 | 40 | - | 2,049 / 2,634 | 266 / 356 | 321 / 476 | 1,071 / 1,903 | 10 / 12 | 2,222 / 2,861 | 35 / 44 |
| regular full + others | 29 | 29 | 28 | - | 2,189 / 3,171 | 266 / 419 | 419 / 810 | 1,543 / 1,870 | 10 / 11 | 2,268 / 3,428 | 38 / 54 |
| no jobs (cancelled before start) | 22 | 0 | 0 | - | - | - | - | - | - | - | - |
| fast team-news | 19 | 16 | 16 | 7 / 8 | 2,322 / 2,612 | 326 / 408 | 155 / 199 | 1,787 / 2,037 | 10 / 11 | 2,361 / 2,743 | 40 / 45 |
| manual run (full, or stopped in the gate) | 9 | 6 | 5 | 7 / 9 | 2,269 / 2,871 | 258 / 374 | 282 / 692 | 1,496 / 1,948 | 10 / 11 | 2,406 / 2,926 | 27 / 64 |
| fast final-whistle | 7 | 7 | 7 | 7 / 8 | 2,667 / 3,054 | 378 / 464 | 210 / 511 | 2,016 / 2,261 | 10 / 11 | 3,084 / 4,379 | 47 / 53 |

Inside the board step (build log), median / p90 seconds:

| Build class | n | data | owner's board | 11 others |
|---|---|---|---|---|
| push to main (full + others) | 117 | 27 / 63 | 268 / 439 | 92 / 134 |
| regular full, owner only | 40 | 29 / 50 | 272 / 423 | - |
| regular full + others | 29 | 31 / 197 | 254 / 429 | 92 / 144 |
| fast team-news | 16 | 29 / 49 | 128 / 160 | - |
| manual run (full, or stopped in the gate) | 6 | 34 / 331 | 245 / 367 | - |
| fast final-whistle | 7 | 46 / 370 | 136 / 177 | - |

Other boards on CI (budget 600 s): 132 builds, 132 built 11 of 11, 0 short, 0 'not built' lines, 0 over 600 s. All 11: median 92 s, p90 134 s, max 192 s; per team median 8.4 s, p90 12.2 s, max 17.5 s. By ISO week (n, median, p90): wk 49: 18, 104, 133; wk 50: 30, 118, 171; wk 51: 36, 66, 86; wk 52: 44, 98, 131; wk 53: 4, 131, 147.
Local fast build: none saved.
Team-news builds (schedule 1, fallback dispatch 18): deployed before the kickoff the gate named in 16 of 16; minutes from deploy to kickoff (negative: after kickoff) median 33, worst tenth 10; the run started a median 72 min before kickoff. A cron at kickoff - 22 min with today's p90 start-to-deployed (2,743 s) ends 24 min after kickoff.

Cron delay (scheduled firing to run start; latest firing at or before the start, so a lower bound): regular n 74, median 286 min, p90 578 min, max 888 min; gated n 56, median 309 min, p90 500 min, max 651 min. Scheduled in the period: 77 regular, 262 gated, 88 new-ranks; ran: 74 regular, 80 gated or new-ranks, 7 with no jobs. Regular builds over 1 h late: 68, over 4 h: 44. Worst regular: run 49150157587, fired 2026-12-13T04:10 UTC, started 2026-12-13T18:58 UTC, 888 min.

Billing: timing endpoint, 4 runs, billable ms total 0 (run ids [46960364669, 47029620045, 47327496931, 50991577805]). Measured minutes if they were billed (each job rounded up), 2026-12-01 to 2026-12-29: 18262 in all; by event {'workflow_dispatch': 890, 'schedule': 2892, 'pull_request': 9410, 'push': 5070}; over 31 days at this rate 20012.

| Month | today (simulated, every cron runs) | regular owner-only builds | regular with others | fast builds (est.) | new-ranks builds (est.) |
|---|---|---|---|---|---|
| Sep | 1,854 | 45 | 35 | 28.1 | 0.0 |
| Oct | 1,939 | 52 | 35 | 27.9 | 0.0 |
| Nov | 1,970 | 46 | 34 | 36.3 | 0.0 |
| Dec | 1,826 | 48 | 36 | 25.2 | 0.0 |
| Jan | 1,736 | 50 | 35 | 23.6 | 0.0 |

| Variant | A full med / p90 s | A fast med / p90 s | B max min | kickoff margin s | C Dec | C worst | C Dec, measured rate | (1) | (2) | (3) | (4) | PASS |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all_every_build_one_job | 92 / 134 | 140 / 140 | 0.0 | -1,563 | 1,958 | 2,125 (Nov) | 20,144 | no | no | yes | yes | no |
| two_deploys (est.) | 0 / 0 | 0 / 0 | 2.6 | -1,423 | 1,971 | 2,139 (Nov) | 20,157 | yes | no | yes | yes | no |
| second_job (est.) | 0 / 0 | 0 / 0 | 3.8 | -1,423 | 2,216 | 2,405 (Nov) | 20,402 | yes | no | yes | yes | no |
| faster_others (est.) | - / 60 | - / 60 | 0.0 | -1,483 | 1,899 | 2,052 (Nov) | 20,085 | yes | no | yes | yes | no* |
| full_only_fast_rescore (est.) | 92 / 134 | - / - | 0.0 | - | 1,900 | 2,041 (Nov) | 20,086 | no | no | no | yes | no |

Reading the tables:

- **Classes.** A regular build is a minute-10 cron (gate skipped); "+ others" is one whose log shows
  `OTHER_TEAMS_BUDGET: 600` (04:10 UTC daily, Wednesday 16:10 UTC). Fast builds are those the gate let through,
  named by the gate's own line; 18 of the 19 team-news builds were started by a fallback dispatch
  (`workflow_dispatch` with `inputs.fallback`), 1 by a cron. No new-ranks build ran in the period (the ranks gate
  stopped each time).
- **The build is slow, and the workflow's comments are stale.** `board.yml` says a scheduled build job takes 4 to
  7.5 minutes and `ci_gate.LAST_START_MIN = 13` rests on that; the build job is 34 to 44 minutes (median by class
  2,049 to 2,667 s). The smoke test step is 1,071 to 2,016 s median; the owner's board itself is 128 to 272 s.
- **Team-news builds did reach the site before kickoff, 16 of 16,** because they started a median 72 minutes
  before it: deployed a median 33 minutes before kickoff, the worst tenth 10 minutes before. A start later than
  about 46 minutes before kickoff (the p90) lands after it.
- **Crons.** Of 77 regular firings 74 ran; of 350 gated and new-ranks firings 80 ran. The delay is counted from
  the latest firing at or before the run's start, so it is a lower bound. Monday 28 Dec's 18:10 SAST build
  started Tuesday 02:35 SAST (8 h 25); the worst, Sunday 13 Dec's 06:10 SAST build, started 20:58 SAST (14 h 48).
- **Per team.** 8.4 s median, 12.2 s at p90 (total / 11; the log has one line for all 11 and no split by part, so
  what a team's seconds are spent on is **not measured**). Trades are capped at 8 s a team
  (`league_boards.OTHER_TRADE_BUDGET`; the owner's search has 25 s, `trade_tools.TIME_BUDGET`). Section 1 lists
  that cap as a difference to remove: at 25 s the other boards could take up to 17 s x 11 = 187 s more while
  trades are open (from the constants, not measured).
- **Fast path: one local timing (n = 1), labelled local as registered.** Fast builds have never built the other
  boards in CI. Task 2's local `FAST_BUILD=1` build with `--others-budget 600` was stopped after 13 minutes; the
  project manager's review ran it to the end (29 Dec, 10:23 to 10:46 SAST, 4 shared CPUs, output to the
  scratchpad, nothing live written): data 998 s, the owner's board 228 s, then **11 of 11 other boards in 139.9 s**
  (3.9 to 18.9 s a team, median 16.4). So the fast path is **not cheaper** for the other boards: the variant table
  reads fast A as 140 s (the larger of the local run and the CI full-build p90). Limits: one run, a shared machine,
  and none of CI's saved state (the blend fell back at RB, WR and TE with "no_copy", no cached median fit), so a
  CI runner's seconds are still to be measured. That stays the first job of round 2.

### 2.3 Billing

- **GitHub's documented rule: not verified today.** `docs.github.com` is outside this session's allowed network
  (it has to be allowed in the session's network settings) and the docs repository is not attached. From memory,
  not read on 29 Dec 2026: standard GitHub-hosted runners are free in public repositories; private repositories
  on the Free plan get 2,000 minutes a month, each job rounded up to a minute; larger runners are always billed.
- **This repository's facts (read 29 Dec 2026):** `gh api repos/louis-swanepoel1/nfl_fantasy` says `visibility:
  public`; every job in `board.yml` and `train_blend.yml` runs on `ubuntu-latest`; the `timing` endpoint reports
  **0 billable ms** for 4 runs (a push, a regular build, a gate stop and a final-whistle build; 45 minutes of run
  time on the longest).
- **So the 2,000-minute budget does not apply while the repository is public.** It would apply if the repository
  were made private or the jobs moved to larger runners. If the minutes were billed, December would be about
  **20,000** (18,262 measured in 28.3 days: pull requests 9,410, pushes 5,070, scheduled 2,892, manual 890), ten
  times the allowance, because a build is 35 to 47 billed minutes, not the 7 the estimate in `board.yml` and
  `reports/rules_detail.md` ("~1,080 a month of the 2,000"; CLAUDE.md no longer carries a budget line: task 3's
  correction) uses. `board.yml` line 9 still says "private repo: 2,000 a month"; line 92
  says "The repo is public, so minutes are free".
- **Limits that apply either way** (measured here where it says so, otherwise from memory, not verified):
  scheduled runs start late or not at all (measured above); one run at a time holds the `pages-<ref>`
  concurrency group and a newer waiting run replaces an older waiting one (22 runs in the period have no jobs);
  job time limit 6 hours; cache 10 GB a repository (the data cache is saved on every build); Pages deploys: 213
  in 28.3 days today, about 7.5 a day; a second deploy per build doubles that.

### 2.4 The five variants

A = seconds the other boards add to the owner's publish. B = minutes after the owner's that the other boards are
published. Kickoff margin = 22 minutes less the p90 start-to-deployed of team-news builds less A (negative: after
kickoff). C = Actions minutes a month: "C Dec" and "C worst" start from the simulation that
`tests/test_ci_gate.py::test_new_crons_fit_the_minutes` uses (every cron runs, ~7 minutes a build); "measured rate"
starts from December's measured 20,012 per 31 days. The added minutes are seconds / 60 on each build that gains
the other boards: the regular owner-only builds (exact, from the crons) and fast builds (23 seen in 28.3 days,
scaled to other months by their gated cron firings: an estimate). (4) is "yes" because nothing is billed; on the
simulated figures every variant's worst month (November) is over 2,000, as today's nearly is (1,970).

| Variant | What it is | Result |
|---|---|---|
| `all_every_build_one_job` (primary) | others in the board step on every build, one deploy | FAIL: A 92 / 134 s on full builds; fast 140 s on one local build; +132 minutes in December |
| `two_deploys` | owner deployed as today, then the others and a second deploy | A 0; B about 2.5 min on full builds (134 s p90 + the deploy job's 12 s p90, upload not counted), 2.6 on the local fast build (140 s + 12 s); +145 minutes; estimated |
| `second_job` | a job after the build restores the cache, rebuilds the shared state, builds the others, deploys | A 0; B about 3.8 min (setup 48 s + data 29 s + others + deploy); +390 minutes; the shared `Ctx` is in memory and must be rebuilt; estimated |
| `faster_others` | the primary with the 11 boards inside 60 s | needs 2.2 times faster (12.2 s a team at p90 to 5.5 s); which part and what the boards would lose: not measured |
| `full_only_fast_rescore` | others on full builds, a re-score on fast builds | FAIL: A 92 / 134 s on full builds; no board rebuilt on fast builds; the re-score does not exist |

### 2.5 The simplest schedule that gives every board the owner's

`two_deploys`, on every build type, pending the word on condition (2):

1. The owner's board is built, smoke-tested and deployed exactly as today; nothing about it moves later.
2. Then the same job builds the 11 others on the shared `Ctx` (92 s median) and deploys a second time. They
   follow the owner's by about 2.5 minutes, on all 19 regular builds a week and on every team-news,
   final-whistle, new-ranks and push build.
3. What changes, by function: `board.yml`'s `OTHER_TEAMS_BUDGET` expression on the `Build data/board.json` step
   (today 600 on two crons, pushes and `inputs.others`, else 0) and the `deploy` job (a second deploy needs the
   Pages steps after the others are built); `league_boards.FAST_BUDGET` (0 today) and the module's "0 on the
   team-news builds" note; `build_board.py`'s single call that builds the owner's board and then
   `LB.build_others`; `tests/test_league_boards.py` (`test_fast_build_gives_others_no_time`,
   `test_owner_only_build_skips_others`); CLAUDE.md's Build bullets ("rebuilt only at 04:10, Wednesday's 16:10
   and every merge to main", "0 on team-news builds") and the `teams.json` reason "skipped: owner-only build".
4. No speed-up is needed for the owner. Open for round 2: the fast-path seconds on a CI runner; whether the
   others, built after the smoke test, need their own check before the second deploy (today the smoke test's
   team-picker flow reads boards built in the same step); the trade cap (8 s or 25 s).

Assumptions: the other boards cost the same on every build type as on the 132 full builds measured; the smoke
test and the deploy job take the same time with fresh other boards as with kept ones; "start to deployed" is the
run's start to the deploy job's end.

Outside this project, for the chief of staff: the 30-minute smoke test decides when the owner's board is
published and whether a team-news build beats kickoff; `ci_gate.LAST_START_MIN` and the minutes notes in
`board.yml` and CLAUDE.md rest on a 4 to 7.5 minute build.

Template blockers met in this task (not worked on): `board.yml`'s crons carry 2026 dates (19, 20, 25, 26, 27 Dec,
3 Jan) and UTC kickoff slots; `ci_gate.SITE_BOARD` is this site's URL.

## 3. Round 2 build plan (round 1, task 3)

**Check of sections 1 and 2 first (29 Dec 2026).** `audit.py` re-run on the saved live data gives the same
`audit.json` as task 1's (equal object; 11.79 h, 11 stale, 79 shape paths, 2 by ownership, 106,837 bytes).
`minutes.py` re-run on the saved 506 runs prints the same tables as section 2 (the build-class table and the
variant table compared line by line). Every constant and branch the table cites was found where it says
(`league_boards.py` lines 38–41, 182, 231–234; `index.html` `OTHER_STALE_H`, `reasonText`, `openTeams`, the
`ageH <= 8` branch; `wrap_live.py` lines 737 and 810; `wrap.for_roster`; `build_board.py` `base_warnings`;
`trade_tools.TIME_BUDGET` 25). **One mismatch, corrected in 2.3:** section 2 quoted "Budget ~1,080 of 2,000" as
CLAUDE.md's; CLAUDE.md's Schedule bullet has no budget line today (it says "Actions minutes are free: **the repo
is public**"); the 1,080 figure lives in `reports/rules_detail.md` line 677. The project brief's "total about
1,650 of 2,000" (training job) is not in CLAUDE.md either: nothing to change there. No number changed.

**What round 2 builds: `two_deploys`,** pending the owner's word on Q1 and Q2 (3.4). By the registered rule no
variant passes, because condition (2) fails for today's build before any board is added; `two_deploys` is the
first in the registered order that meets every condition a variant can change, and it leaves the owner's path
exactly as it is.

### 3.1 The three build tasks, in order

Each task writes its tests from 3.2 first, sees them fail, then makes the change. One agent a task, one after the
other (they share `build_board.py`, `league_boards.py` and the test files). Decision logic and workflow: an
independent reviewer for tasks 1 and 2; task 3 is page and docs, reviewed by the chief of staff.

**Order against the two branches that merge first** (read 29 Dec 2026, origin/main c9c39aa9):

| Branch | State | Touches that round 2 also touches |
|---|---|---|
| `claude/build-status` | local only, 19 commits ahead of main, **not on origin** | `index.html` › `render(b, meta)` (the 8-hour branch, beside `meta.other`), `renderAbout`, `leagueOdds`; `scripts/league_boards.py` › `build_others` (+5: `build_due.stamp(..., others=True)`); `scripts/model.py` › `build_board` (+8); `scripts/build_due.py` (new: `OTHERS_CRONS`, `counts(others=)`); `.claude/rules/page.md` line 54 (Header); `board.yml` (the offline test list); `tests/smoke.mjs` (+99), `tests/test_page.py` (+83), `tests/test_build_due.py` (new), `tests/test_dev_tools.py`, `scripts/dev/README.md` |
| `claude/one-source-totals` | on origin, 41 commits ahead | `index.html` (152 lines: `renderWeek`, `renderWaivers`, `renderTrades`, `renderLeague`, `matchupHero`, `playerDetail`, `addsCard`, `planCard`, `fwRow`, `ssHalf`; not `render`, `openTeams` or `reasonText`); `.claude/rules/page.md` (three other bullets), `CLAUDE.md` (two other bullets), `reports/rules_detail.md`, `reports/owner_decisions.jsonl` (+2 lines), `board.yml` (the offline test list), `scripts/model.py` (+22), `tests/smoke.mjs` (+92), `tests/test_page.py` (+217), `tests/test_dev_tools.py`, `tests/test_public_board.py`, `scripts/dev/README.md` |

- Round 2 starts from main **after both are merged**. The real overlap is `claude/build-status`: its
  `others=True` stamp and `OTHERS_CRONS` are exactly what row 20 removes, and its edit to `render` sits on the
  lines rows 3 and 4 change. Task 1 can start before it merges only without the row 20 part; task 2 cannot.
- Page changes below are named by function and rule, never by line number: both branches move `index.html`.
- Every rule quote in 3.3 is from origin/main c9c39aa9; the builder greps each again after the merges.

**Task 1: build and schedule (rows 1, 2, 7, 9, 20 and the schedule).** Big job, alone; about 60 calls.

- `.github/workflows/board.yml`: the `Build data/board.json` step's `OTHER_TEAMS_BUDGET` expression (600 on two
  crons, pushes and `inputs.others`, else 0) becomes 600 on every build; the comment block above it ("To keep the
  Actions minutes for the owner, the others are rebuilt only on ...") and the header's "private repo: 2,000 a
  month" note are rewritten. Two deploys: the owner's board is built, smoke-tested, assembled and deployed as
  today; then a step builds the others, the site is assembled again and deployed again. The `build` job already
  holds `pages: write` and `id-token: write`; today the one deploy is the separate `deploy` job (`needs:
  build`), so the builder chooses between a deploy step inside `build` for the owner's and the `deploy` job for
  the second, or two artifacts with two deploy jobs. The concurrency group `pages-<ref>` stays. First thing to
  measure, on the PR's own CI run and one manual fast run: the 11 boards' seconds on the fast path (never run in
  CI) and B, the others' lag.
- `scripts/build_board.py` › `main`: a way to run the owner's board alone and, later in the same job, the others
  alone from the saved state without rewriting `data/board.json` (for example `--others-only`); if the shared
  `Ctx` cannot be kept between the two steps, the builder reports the rebuild cost (task 2 estimated setup 48 s
  + data 29 s for a second job) before going on. `inputs.all_teams` must stay true on the owner's step so the
  owner's league odds take the shared path on every build (row 18).
- `scripts/league_boards.py`: `FAST_BUDGET` 0 → the full budget; `budget`; the module note "0 on the team-news
  builds"; `OTHER_TRADE_BUDGET` 8 → `trade_tools.TIME_BUDGET` (25 s; up to 187 s more for the 11 boards while
  trades are open, none of it before the owner's deploy); `FULL_BUDGET` (900 in code, 600 in CI: one number) and
  `PER_TEAM_MAX` sized from the measured 134 s p90 + 187 s, guard kept; `build_others` reason "skipped:
  owner-only build" only for a replay or `--others-budget 0`; `teams_index` unchanged (stale = not rebuilt).
- `scripts/build_due.py` (after `claude/build-status`): drop `OTHERS_CRONS` and the `others` argument of `counts`,
  `build_due` and `stamp`; `league_boards.build_others` stamps every board from the one cron list.
- Tests: 3.2 numbers 1–8.

**Task 2: the same fields and the same page (rows 3, 4, 5, 6, 10, 12, 13, 20's page half).** About 60 calls.

- `scripts/wrap_live.py`: the state dict's `"pregame_matchup": ... if inp.primary else None` → every roster's
  pre-kickoff win chance, kept point-in-time (frozen before kickoff, never recomputed after); source in order of
  preference: the private ledger's `decisions` per roster, else a small per-week store beside `.cache/boards`.
  `refresh_frozen`'s `if getattr(inp, "primary", True)` warning → the team it concerns.
- `scripts/build_board.py` › `main` and `scripts/wrap.py` › `for_roster`: the owner's wrap goes through
  `for_roster` too, so `wrap.prev.by_roster` (107 KB) leaves the owner's board. `base_warnings`: shared-work
  warnings (raised while building the shared `Ctx`) reach every board; roster-only ones stay with their roster;
  the season-guard line as Q3 answers. `scripts/league_boards.py` › `team_inputs` takes the shared list.
- `index.html` › `render` (`meta.other` branch, `OTHER_STALE_H`, the `#stale` notice and the "· N days ago"
  header), `reasonText`, `openTeams` (the legend "Boards for other teams can be a few hours older than the
  owner's."), `buildStatus` (after `claude/build-status`): one status rule for every board; no text says "the
  owner's"; a board that kept its last good copy says "Its last update ran out of time." or "Its last update
  didn't finish." in the status line; the age notice as Q5 answers.
- Tests: 3.2 numbers 9–15.

**Task 3: rules, the same-look checks and the re-audit.** About 40 calls; page and docs.

- The rule lines of 3.3 in `CLAUDE.md`, `.claude/rules/page.md`, `reports/rules_detail.md`; the two 29 Dec
  answers are in `reports/owner_decisions.jsonl` by then (chief of staff).
- `tests/smoke.mjs` team flow and `tests/test_page.py` › `test_league_other_team`: the same-look step (3.2
  number 16) replaces the stale-notice step.
- `scripts/dev/parity/audit.py`: a `--strict` mode that exits 1 when a path differs by ownership, with its test
  (3.2 number 17); then both parity scripts on one same-build set of 12 boards (round 1 could only compare
  boards built 11.79 h apart): the 77 "state" paths should fall to roster-only ones, rows 7 and 11–13 seen in
  data where a fixture can show them.
- `tests/test_ci_gate.py` minutes simulation and `scripts/ci_gate.py` notes (3.2 number 8 lands in task 1; the
  wording of the notes here).

**What must not change, in any task.**

- Owner first: the owner's board is built, written and deployed, complete, before any other team's work; nothing
  the others do can delay, fail or rewrite it (owner, 30 Nov 2026: "I am the one paying and the main user").
- Another team's board never fails the build, and a team not rebuilt keeps its last good board (`.cache/boards`).
- Every published board goes through `display.public_board` (owner, 5 Dec 2026), the kept ones too.
- No text names the owner's team on another's page; `?pick`, `?team=<id>`, the remembered team, Switch team and
  "No board for X yet" work as today; the owner's default load fetches only `data/board.json`.
- No number changes on any board: no model file, switch, fit or `config.json` value; the owner's board bytes are
  the same before and after, apart from `wrap.prev.by_roster` leaving it.
- `ci_gate`'s gates and the cron list; the ledger's contents apart from an added per-roster field if task 2
  takes that route; `blend-train`; `BACKLOG.md` (chief of staff).

### 3.2 Tests that fail on today's main

Not written; each is offline. "Row" is section 1.1's table. Rows 8, 9 (as a fallback), 14, 16–19, 21–23 are
LEGITIMATE and need none; rows 11 and 15 wait for Q3 and Q4.

| # | Row | File › test | Assertion | Why it fails today |
|---|---|---|---|---|
| 1 | 1, schedule | `tests/test_ci_gate.py` › `test_every_build_builds_every_board` | for every schedule string in `board.yml`, a push to main and both manual inputs, the build step's `OTHER_TEAMS_BUDGET` evaluates above 0 | 0 on 17 of the 19 regular crons and on every gated cron |
| 2 | 2 | `tests/test_league_boards.py` › `test_fast_build_builds_the_others` | `LB.budget(fast=True) == LB.budget(fast=False) > 0` | `FAST_BUDGET` is 0.0 |
| 3 | 1, 9 | `tests/test_league_boards.py` › `test_a_skipped_team_is_a_fault_not_the_schedule` | a default build (no replay, no `--others-budget 0`) of a fixture league leaves no `teams.json` row with `stale: true` or a "skipped:" reason | a fast or owner-only default build marks all others "skipped: owner-only build" |
| 4 | 7 | `tests/test_league_boards.py` › `test_other_teams_get_the_same_trade_search_time` | `LB.team_inputs(...).trade_budget` equals the owner's (`trade_tools.TIME_BUDGET`) | 8.0 against 25.0 |
| 5 | 20 | `tests/test_build_due.py` › `test_every_board_is_due_at_the_owners_time` | for one build time, `stamp` gives another team's board the owner's `build_due_utc`; `build_due` has no `OTHERS_CRONS` | no `build_due.py` on main; after `claude/build-status`, `others=True` gives a later time |
| 6 | schedule | `tests/test_ci_gate.py` › `test_owner_is_deployed_before_the_others_are_built` | in `board.yml` the owner's deploy comes before the step that builds the others, and a second deploy after it | one build step, one deploy |
| 7 | schedule (owner first) | `tests/test_league_boards.py` › `test_others_only_run_never_rewrites_the_owners_board` | the others-only run leaves `data/board.json` byte for byte and still exits 0 when every other team fails | no such run exists |
| 8 | schedule | `tests/test_ci_gate.py` › `test_minutes_count_the_other_boards_on_every_build` | the month simulation counts the others' seconds on every build that reaches the build step, and the total printed equals the figure the workflow note states | 8 builds a week counted; note says "~345 a month" |
| 9 | 6 | `tests/test_wrap_live.py` › `test_every_team_keeps_its_pre_kickoff_win_chance` | a state built with `primary=False` and a pre-kickoff matchup has `matchup.win_prob_before` filled, and a kicked-off build never overwrites it | `None` unless `inp.primary` |
| 10 | 10 | `tests/test_league_boards.py` › `test_owner_board_carries_no_other_teams_wrap` | `"by_roster"` is not in the owner's written `wrap.prev` | the owner's wrap skips `for_roster` |
| 11 | 12 | `tests/test_wrap_live.py` › `test_frozen_scores_warning_reaches_every_team` | `refresh_frozen` with `primary=False` and no final scores appends the same warning | guarded by `primary` |
| 12 | 13 | `tests/test_league_boards.py` › `test_shared_work_warnings_reach_every_board` | a warning raised while the shared `Ctx` is built is on every team's board; an owner-roster one is on the owner's only | others start from the snapshot taken before |
| 13 | 6, 10 | `tests/test_league_boards.py` › `test_same_sections_and_fields_on_every_board` | fixture league, one build: the key tree to depth 4 of the owner's board equals another team's with the same roster state | `wrap.prev.by_roster`, `wrap.live.matchup.win_prob_before` |
| 14 | 3, 20 | `tests/test_page.py` › `test_one_build_status_for_every_board` | the owner's page and `?team=<id>` drawn from boards with the same build time show the same status and notices at +1, +9, +20 and +44 h; `OTHER_STALE_H` is not in `index.html` | 8 h flag on one, 30 h notice on the other |
| 15 | 4, 5 | `tests/test_page.py` › `test_no_page_text_says_the_owners` | no string the page can draw holds "the owner's", "once a day" or "few hours older" | `reasonText`, `openTeams` |
| 16 | 3, 4, 5, 20 | `tests/smoke.mjs` team flow › same-look step (run by `tests/test_page.py` › `test_league_other_team`) | headings, bottom bar, More menu and the build-status line of `?team=<id>` equal the owner's for the same fixture state, at 360x640 and 390x664 | the stale-notice step asserts today's difference |
| 17 | all MUST GO | `tests/test_dev_tools.py` › `test_parity_audit_strict` | `audit.py --strict` on a fixture set exits 0 only when no path differs by ownership | no `--strict`; two ownership paths |

Existing tests that assert today's behaviour and **change**:

- `tests/test_league_boards.py` › `test_fast_build_gives_others_no_time` (reverses), `test_owner_only_build_skips_others`
  (stays for a replay or budget 0), `test_wrap_for_roster` (extended to the owner).
- `tests/test_ci_gate.py` › `test_new_crons_fit_the_minutes`: `BOARD_YML_MINUTES` and its 1,975 bar; with the
  others on every build the simulated November is 2,125 to 2,139, so the bar is restated (minutes are free).
- `tests/test_page.py` › `test_league_other_team` ("This board is 3 days old", "didn't finish", "Check Sleeper
  before you lock"; no "update may have failed"), `test_stale_board`; `test_a_board_without_schedule_fields_still_draws`
  (its docstring says "rebuilt once a day at most").
- `tests/smoke.mjs` team flow, step 4 ("This board is N days old", "N days ago" in the header) and the fresh-board
  check before it.
- `tests/test_season_guard_tell.py` › `test_the_line_goes_after_the_other_teams_snapshot`,
  `test_other_teams_inputs_never_hold_it`: they read `base_warnings` in the source; they change with row 13 and Q3.
- After `claude/build-status`: `tests/test_build_due.py` › `test_others_count_only_the_crons_that_rebuild_other_teams`,
  `test_others_crons_match_the_workflow_budget_line`, `test_the_real_condition_and_its_crons_agree`,
  `test_owner_and_other_boards_carry_the_field`; the smoke test's `buildStatusCheck` gains a non-owner page.

Tests that must keep passing unchanged (owner first): `tests/test_league_boards.py` ›
`test_owner_board_unchanged_by_the_split`, `test_failing_other_team_keeps_owner_and_last_good_board`,
`test_slow_other_team_times_out`, `test_budget_runs_out_before_the_next_team`,
`test_main_writes_owner_board_even_if_others_crash`, `test_team_without_any_board_is_listed_without_one`;
`tests/test_public_board.py`; `tests/test_ci_gate.py` › `test_offline_tests_never_see_the_fast_build_switch`.

### 3.3 Rule lines to change

Each "Today" block is the file's text on origin/main c9c39aa9, checked with a fixed-string search. Only what
"Same look, same schedule" changes is reworded; "owner first" stays. The wording assumes `two_deploys` (Q1) and
the recommended answers to Q3 to Q5.

**`CLAUDE.md` line 101**

Today:

```text
- **Every league member's board** (`scripts/league_boards.py`): `data/boards/{roster_id}.json`, `data/teams.json`; `data/board.json` is the owner's. League-wide work once on a shared `Ctx` (`model.shared`).
```

New:

```text
- **Every league member's board** (`scripts/league_boards.py`): `data/boards/{roster_id}.json`, `data/teams.json`; `data/board.json` is the owner's. League-wide work once on a shared `Ctx` (`model.shared`). **Every board is the same** (owner, 29 Dec 2026: "Other teams' boars should look the same as mine", "Same look, same schedule"; `reports/board_parity.md`): the same sections, fields, build status and schedule; only the roster differs.
```

**`CLAUDE.md` line 102**

Today:

```text
  - **Owner first (owner, 30 Nov: "I am the one paying and the main user"):** the owner's board is built and written, complete, first; others best effort within `OTHER_TEAMS_BUDGET` (0 on team-news builds), never failing the build, keeping their last good board (`.cache/boards`, stale in `teams.json`); rebuilt only at 04:10, Wednesday's 16:10 and every merge to main.
```

New:

```text
  - **Owner first (owner, 30 Nov: "I am the one paying and the main user"):** the owner's board is built, written and deployed, complete, first; then every build, team-news builds included, builds every other team's board and deploys again, about 2.5 minutes later (`two_deploys`); best effort within `OTHER_TEAMS_BUDGET`, never failing the build, keeping their last good board (`.cache/boards`, stale in `teams.json`: a failure, never the schedule).
```

**`CLAUDE.md` line 99** (the Schedule bullet; only this sentence changes)

Today:

```text
1,731–1,946 a month in all (worst Nov).
```

New:

```text
1,731–1,946 a month in all (worst Nov), plus about 125 for the other teams' boards on every build (`reports/board_parity.md`).
```

**`.claude/rules/page.md` line 50** (the rest of the bullet stays; the age wording follows Q5)

Today:

```text
No text names the owner's team on another's page. Another board over 30 hours old: "This board is N days old", the reason, "Check Sleeper before you lock".
```

New:

```text
No text names the owner's team on another's page, and no page text says "the owner's". **Same look on every board** (owner, 29 Dec 2026: "Same look, same schedule"): the same sections, the same build status against the same schedule, no age notice of its own; a board that kept its last good copy says why in the status line ("Its last update ran out of time.", "Its last update didn't finish.").
```

**`.claude/rules/page.md` line 54** (`claude/build-status` replaces this line first; round 2 adds one sentence to its version)

Today:

```text
- **Header:** team name as title, "Week N" above, "Updated <build time>" in local time; warning when the owner's board is over 8 hours old.
```

New:

```text
(the line `claude/build-status` puts here, unchanged, plus:) The same line, cut-offs and schedule on every league member's board (`build_due.stamp`, one cron list).
```

**`reports/rules_detail.md` line 584**

Today:

```text
  - Another team's board over 30 hours old (they're rebuilt once a day) shows "This board is N days old", the reason from `teams.json` in words, and "Check Sleeper before you lock"; the owner's 8-hour warning doesn't apply to them.
```

New:

```text
  - Every board shows the same build status against the same schedule (owner, 29 Dec 2026: "Same look, same schedule"); another team's board has no age notice of its own. One that kept its last good copy adds the reason from `teams.json` in words.
```

**`reports/rules_detail.md` line 599** (under Header)

Today:

```text
  - A warning once the owner's board is over 8 hours old.
```

New:

```text
  - The build status atop How this works (`claude/build-status`), the same on every league member's board.
```

**`reports/rules_detail.md` line 677**

Today:

```text
  - About 250 Actions minutes a week if every cron runs (~1,080 a month of the 2,000), plus up to ~345 a month for the other teams' boards (8 builds a week, capped at 10 minutes each).
```

New:

```text
  - Actions minutes are free while the repo is public (0 billable ms, 29 Dec 2026). Every build also builds the other teams' boards: about 92 s a build (134 s at the worst tenth), about 125 minutes a month on the cron simulation; measured run time is about 20,000 minutes a month (`reports/board_parity.md` section 2).
```

**`reports/rules_detail.md` line 682**

Today:

```text
  - **Owner first (owner, 30 Nov: "I am the one paying and the main user"):** the owner's board is built and written, complete, before any other team's work; other teams are best effort within `OTHER_TEAMS_BUDGET` seconds (0 on team-news builds), a failure or timeout never fails the build, and a team not rebuilt keeps its last good board (`.cache/boards`), marked stale in `teams.json`. Minutes go to the owner: others are rebuilt only on the 04:10 build, Wednesday's 16:10 and every merge to main (owner, 3 Dec 2026, so a fix shows on every team's page at once; ~2 minutes a merge).
```

New:

```text
  - **Owner first (owner, 30 Nov: "I am the one paying and the main user"):** the owner's board is built, written and deployed, complete, before any other team's work. **Same schedule (owner, 29 Dec 2026: "Same look, same schedule"):** every build then builds every other team's board (team-news builds too) and deploys a second time, about 2.5 minutes after the owner's; best effort within `OTHER_TEAMS_BUDGET` seconds, a failure or timeout never fails the build, and a team not rebuilt keeps its last good board (`.cache/boards`), marked stale in `teams.json` with the reason.
```

**Not in CLAUDE.md today (the project brief quoted older wording):** "Budget ~1,080 of 2,000 Actions minutes a
month, + ~345 for other teams" and the training job's "total about 1,650 of 2,000". The first survives only in
`reports/rules_detail.md` line 677 (above) and in its "Superseded CLAUDE.md wording" part (left as history).

**Only if Q3 is answered "every team":** CLAUDE.md line 79, "is flagged on the owner's board, the Wrap and the scorecard", and `wrap.for_roster`'s guard filter.

**Left as it is:** `reports/rules_detail.md` line 290, "the page warns once a board is over 8 hours old" (Part 1, the archived text of 27 Nov);
`claude/build-status` owns the 8-hour wording.

Not rule files, changed in task 1: the comment block above `Build data/board.json` in `board.yml`, its header
note "private repo: 2,000 a month", and the module notes of `scripts/league_boards.py` and `scripts/build_due.py`.

### 3.4 Questions for the owner

1. **Which way to build every board on every build?** *Recommended: two deploys.* Yours is published as today
   (0 s later); the other 11 follow about 2.5 minutes after; the workflow gains a second deploy (about 15 a day
   instead of 7.5). The other way, everything before one deploy, is simpler but puts yours 92 s later on a median
   build and 134 s on the worst tenth: over the 60 s tolerance registered before measuring. For scale, your board
   goes out about 39 minutes after its build starts.
2. **Today's build already misses one registered test, with or without other boards.** A team-news build takes
   39 minutes (46 at the worst tenth), 30 of them the browser test, so the last cron of a window (22 minutes
   before kickoff) would publish 24 minutes after kickoff. In December all 16 team-news builds still beat
   kickoff, by a median 33 minutes, because they started earlier. *Recommended: judge parity on "your board is
   never later than today" (cost 0) and make the 30-minute browser test its own backlog job.* The alternative,
   holding round 2 until the browser test is faster, delays parity by that job.
3. **Season-guard lines (row 11): every team's page, or only yours?** *Recommended: only yours* (today's rule,
   25 Dec "Watch and tell": the line asks you whether to switch a model change off). Cost 0 either way; none has
   fired yet.
4. **A trade watch list in `config.json` (row 15) would show on every team's Trades.** *Recommended: your board
   only.* Cost 0; none is set today.
5. **The age notice.** Yours has no notice on the main page once the build status lands (28 Dec); another team's
   says "This board is N days old ... Check Sleeper before you lock" past 30 hours. *Recommended: the same for
   everyone: the build-status line only, which turns red on its own for a board that failed.* The alternative
   keeps a main-page notice, then on every board, yours included, past the same age.
6. **Trade search time (row 7): 25 s for every team, as yours?** *Recommended: yes.* Up to 187 s more for the 11
   boards while trades are open (from the constants, not measured); with two deploys none of it touches yours,
   and the others would follow by about 5.6 minutes instead of 2.5. With one deploy it would add up to 187 s to
   yours.

### 3.5 For the chief of staff

- **The two 29 Dec answers are not in `reports/owner_decisions.jsonl`** (93 lines here and on origin/main;
  `claude/one-source-totals` adds two 28 Dec lines). Proposed lines, in the file's form:

```json
{"date": "2026-12-29", "quote": "Other teams' boars should look the same as mine. Work it as a template. I want anyone to be able to use it next year", "decision": "Every league member's board has the same sections, fields, build status and schedule as the owner's; owner first stays", "binds": "board parity, league_boards, board.yml, index.html other-team branches", "source": "owner message 29 Dec 2026"}
{"date": "2026-12-29", "quote": "Same look, same schedule (Recommended)", "decision": "Other teams' boards are rebuilt on every build the owner's is; the extra minutes measured first (reports/board_parity.md)", "binds": "board parity round 2, OTHER_TEAMS_BUDGET, FAST_BUDGET", "source": "option card 29 Dec 2026"}
{"date": "2026-12-29", "quote": "Any Sleeper league", "decision": "'Anyone' is any Sleeper league; the template is a separate off-season job, not board parity", "binds": "BACKLOG template job", "source": "option card 29 Dec 2026"}
```

- **The registered rule cannot be met by any variant** (condition 2, section 2.1). Round 2 needs Q2 answered, or
  your ruling that a condition no variant can affect does not block; the threshold was not changed here.
- **`claude/build-status` is not on origin.** Round 2's row 20 and task 2 wait for it; say if it will not merge.
- **The project brief quotes CLAUDE.md wording that is gone** (3.3). Workers were told to grep quotes, which caught it.
- **Outside this project, measured in section 2:** the browser smoke test is 30 of a build's 39 minutes; regular
  crons start a median 4 h 46 late; `ci_gate.LAST_START_MIN` 13 and `board.yml`'s "4 to 7.5 minute job" rest on a
  build that is now 34 to 44 minutes; `board.yml` says both "private repo: 2,000 a month" and "minutes are free".
- **BACKLOG.md line to add** (not edited here), §3: "Template for any Sleeper league (owner, 29 Dec 2026: 'Work it
  as a template. I want anyone to be able to use it next year'; 'Any Sleeper league'). Today: one league and one
  owner in `config.json`. Off-season job, L. Blockers listed in `reports/board_parity.md` 3.5. Also: browser smoke
  test takes 30 minutes a build (M; decides when every board is published)."
- **"Any Sleeper league" template blockers** (met on the way, not worked on; sections 1.3 and 2 have the detail):
  1. `config.json`: one `league_id`, one `roster_id` (11), one person's `goals` and `trade_targets` on every board.
  2. `data/board.json` is the owner's and the page's default; `teams.json` has `owner_roster_id`.
  3. `scripts/ci_gate.py` › `SITE_BOARD` and CLAUDE.md name this site's URL.
  4. `board.yml`: crons with 2026 dates and UTC kickoff slots; the `ledger` and `blend-train` branches and the
     Actions caches belong to this repository.
  5. Times are written as SAST in board fields and page text.
  6. League rules Sleeper does not publish (keepers, toilet bowl) are in code and CLAUDE.md.
  7. `scripts/backtest.py` holds the team name as a literal (research only).
  8. After `claude/build-status`: `build_due.OTHERS_CRONS` names this workflow's crons (row 20 removes it).

## 4. Registry

`python3 -c "import sys; sys.path.insert(0,'scripts'); import protocol; print(protocol.registry_table('reports/registry/board_parity.jsonl'))"`,
29 Dec 2026. One primary, four diagnostics. Task 2 recorded five results; the project manager's review recorded five more
(a re-score once the registered local fast timing existed, section 6). The table shows the latest of each; the
file keeps both.

| Idea | Variant | Role | Spec | Registered | Result |
|---|---|---|---|---|---|
| board_parity_schedule | all_every_build_one_job | primary | Measurement project, no model arm (no MAE or pick-right applies: nothing that makes a number changes). PRIMARY all_every_build_one_job: every build of board.yml (regular full, team-news fast, final-whistle, new-ranks, push to main) builds all 11 other boards after the owner's, in the same job, one Pages deploy at the end (OTHER_TEAMS_BUDGET above 0 on every build, league_boards.FAST_BUDGET above 0). Measure A = added owner publish latency: seconds from 'owner's board written' to 'deploy finished' that the other boards add, per build type, median and p90, from completed Actions runs since 1 Dec 2026 (at least 10 runs per type where they exist; per-team seconds from the build log line 'other teams: N of M built in Xs' and status seconds; the fast-build per-team cost, never run in CI, from one local FAST_BUILD=1 timing, labelled local). Measure B = other-board lag: how long after the owner's board each other board is published. Measure C = Actions minutes a month (each job rounded up to a minute) for December 2026 and the worst month (November, EDT copies), today and under the variant, and whether they are billed. PASS only if all hold: (1) p90 of A is at most 60 s on fast builds and at most 60 s on full builds (60 s is a stated judgment tolerance for 'the owner's board is never later than today'; report A exactly so the owner can tighten it); (2) on the latest team-news cron of a window (kickoff - 22 min) the p90 cron-to-deploy time with all boards still ends before kickoff; (3) every other board is built on every build type (B = 0 builds skipped); (4) if GitHub bills this repository's Actions minutes, worst-month C is at most 2,000; if it does not bill them (public repository, standard runners), C is reported and the 2,000 budget is stated as not binding. If PASS, round 2 builds the primary. If FAIL, round 2 builds the first diagnostic in the registered order that meets (1)-(4) with B at most 10 minutes; every variant is reported. Nothing live changes in round 1. | 2026-12-29T07:39:31 | FAIL (re-score with the registered local fast timing). Full builds: 92 s median, 134 s p90 (CI, n=132). Fast: one local FAST_BUILD=1 build, 11 of 11 in 139.9 s (16.4 s a team median, 4 shared CPUs, no CI saved state), so the fast path is not cheaper; p90 read as max(local, CI p90) = 140 s; bar 60 s. Condition 2 fails for today's build itself (p90 2,743 s start to deployed). |
| board_parity_schedule | two_deploys | diagnostic | Same job: build and deploy the owner's board first (as today), then build the 11 others and deploy a second time. A = 0 by construction; report B, C and the deploy-concurrency risk. | 2026-12-29T07:39:31 | Estimated, not built. A = 0 by construction. B about 2.6 min on fast builds from the local timing (140 s + deploy job 12 s p90), 2.5 on full: under the 10 min bar on every build type measured. Meets (1), (3), (4); fails (2) exactly as today's build does. Under the registered rule it does not qualify; building it needs the owner's word. |
| board_parity_schedule | second_job | diagnostic | The owner's job is untouched and deploys as today; a second job (needs: build) restores the shared state (.cache) and builds the 11 others, then deploys. Report whether the shared Ctx can be reused across jobs or must be rebuilt, B and C. | 2026-12-29T07:39:31 | Estimated, not built. B about 3.8 min; fails (2) as today's build does. Shared Ctx is in memory, not reusable across jobs. |
| board_parity_schedule | faster_others | diagnostic | Primary plus a speed-up of the per-team cost (what dominates a team's seconds: trades, waivers importance sims, wrap) so that A meets the 60 s bar; report which part, the seconds saved and what the other boards would lose (anything lost breaks 'same look'). | 2026-12-29T07:39:31 | Not measured (no per-part timing). Locally a team took 3.9 to 18.9 s on the fast path; the bar needs 5.5 s a team. Fails (2) as today's build does. |
| board_parity_schedule | full_only_fast_rescore | diagnostic | Others built on every full build; on fast builds each other board is only re-scored with today's statuses from the saved state. Report A, B, C and which sections would then differ from the owner's on fast builds (a partial parity: needs the owner's word). | 2026-12-29T07:39:31 | FAIL. Fails (1) on full builds and (3); the re-score does not exist. |

## 5. What was not done

- Nothing was built: `two_deploys` and `second_job` are estimates from measured parts; no workflow, code, page,
  data, switch or rule file changed in round 1.
- The fast path with other boards has never run on a CI runner; its seconds are one local build's (139.9 s,
  section 6). Round 2, task 1 measures it on CI first.
- No same-build set of 12 boards from CI exists: the audit compared live boards built 11.79 h apart, so rows 7
  and 11–13 are traced in code only. One local fast build gave a same-build set (section 6, row 24). Round 2,
  task 3 re-runs both parity scripts on one CI build.
- What a team's 8.4 s is spent on is not measured (one log line for all 11), so `faster_others` has no number.
- GitHub's billing rule was not read today (`docs.github.com` is outside this session's network); the 0 billable
  ms on 4 runs and the public visibility are this repository's own facts.
- The tests of 3.2 are named, not written. `reports/owner_decisions.jsonl` and `BACKLOG.md` were not edited.
- The template for any Sleeper league: a separate off-season job (owner, 29 Dec 2026: "Any Sleeper league").

### Checks (task 3)

`python3 scripts/dev/pr_ready.py --only tests.test_ci_gate tests.test_league_boards tests.test_protocol tests.test_dev_tools`:

```text
gate: PASS | numpy: Ran 167 tests in 11.026s OK | no numpy: Ran 167 tests in 10.195s OK (skipped=4)
docs: PASS | missing lines and tokens: 0
merge: PASS | no conflicts with origin/main
```

## 6. Project manager's review (round 1, 29 Dec 2026)

**Verdict: the registered primary `all_every_build_one_job` FAILS**, and by the registered rule no diagnostic
qualifies for round 2. `protocol.verdict` was not called: it scores error against fantasy points, and this
project has no model arm (registered so: "no MAE or pick-right applies: nothing that makes a number changes").
Miss size and pick-right: not applicable, unchanged by construction. The pass rule is the four registered
conditions, scored by `scripts/dev/parity/minutes.py`:

| Condition | Primary | Measured |
|---|---|---|
| (1) A at most 60 s at p90, full and fast | no | full 92 / 134 s (CI, n = 132); fast 140 s (local, n = 1) |
| (2) kickoff - 22 min cron deploys before kickoff at p90 | no | 26 min after kickoff; today's build alone 24 min after |
| (3) every other board on every build type | yes | 11 of 11 on 132 CI builds and on the local fast build |
| (4) minutes | yes | not billed (0 billable ms on 4 runs, public repository); worst month 2,125 if they were |

Checked against the files: `audit.py` and `minutes.py` re-run and match sections 1 and 2; the pre-registration
commit (782ab1f4) is before the first measurement commit; the branch holds only this report, the registry file,
the run records and `scripts/dev/parity/`. No step ran on Opus.

**The fresh checker's three gaps:**

1. *The scorer could not be re-run from committed inputs.* **Closed.** The saved API output is now in the branch:
   `scripts/dev/parity/inputs/actions_runs_2026-12-01_29.tar.xz` (351 KB: 506 runs, the jobs files, the log
   extracts, 4 timing calls, the fetch script, `local_fast.log`) and, for the audit,
   `scripts/dev/parity/inputs/live_site_2026-12-29_0940sast.tar.xz` (252 KB: the 12 live boards and `teams.json`).
   Unpacked into a fresh directory, `minutes.py` printed the same 48 lines as on the scratchpad copy (`cmp`:
   identical, before `local_fast.log` was added) and `audit.py` gave a byte-identical `audit.md` (`audit.json`
   differs only in its `data_dir` line). To re-run:
   `mkdir X && tar xJf scripts/dev/parity/inputs/actions_runs_2026-12-01_29.tar.xz -C X && python3 scripts/dev/parity/minutes.py X/runs`;
   `mkdir Y && tar xJf scripts/dev/parity/inputs/live_site_2026-12-29_0940sast.tar.xz -C Y && python3 -I scripts/dev/parity/audit.py Y/live/data --out Y/out`.
2. *The registered fast-build measure was never taken.* **Closed for the registered measure, open for CI.** The
   one local `FAST_BUILD=1` timing now exists (section 2.2): 11 of 11 other boards in 139.9 s. It shows the fast
   path is not cheaper than the full one, so "upper bound" was wrong as a label; the numbers moved a little: fast
   A 140 s (was 134), `two_deploys` B 2.6 min on fast builds (was 2.5), added minutes 132 / 145 / 390 a month
   for the primary / `two_deploys` / `second_job` (were 112 / 124 / 370). `two_deploys` stays under the 10 min bar
   on full and fast builds. Five re-score lines are in the registry. Still open: the same seconds on a CI
   runner, with CI's saved state (round 2, task 1).
3. *No variant qualifies under the registered rule, and no decision is recorded.* **Open: it is the owner's.**
   Every variant has condition (2) false and `pass` false, because today's build misses it with no other board
   added. The rule and its thresholds were not changed. This report recommends `two_deploys`; it does not select
   it. Round 2 builds nothing until the owner answers 3.4 Q1 and Q2 and the answer is a line in
   `reports/owner_decisions.jsonl`. The two 29 Dec answers ("Same look, same schedule (Recommended)", "Any
   Sleeper league") are still not in that file: this branch's copy has 93 lines and origin/main's 95 (27f92b9b,
   after PR 165 added two 28 Dec lines), neither with a 29 Dec line; they bind through the project brief only. The file is outside this project's
   commit list; the chief of staff adds the three lines proposed in 3.5.

**New from the local fast build: the first same-build set of 12 boards** (`audit.py` on it; local, not CI). All 12
carry the same build time and the same three warnings, and `teams.json` marks none stale. On all 11 other boards
`wrap.players` and `wrap.scenarios` are empty lists and `wrap.lineup` is null, where the owner's has 14 players
and 6 scenarios: on this fast build the Wrap's player list reached only the owner's board. Not traced to code
and seen on one local build without CI's cache, so it is **row 24, to confirm on a CI fast build in round 2,
task 1**: if it holds, it must go (same sections on every build type), and `two_deploys` on fast builds would
publish boards with an empty Wrap until it is fixed.

**Switches:** none touched. The branch changes no code, data, workflow or switch file; `league_boards.FAST_BUDGET`
(0.0), `board.yml`'s `OTHER_TEAMS_BUDGET` expression, `data/blend_switch.json` and `data/own_switch.json` are as
on origin/main. After the local build `data/trade_values_history.json` and `reports/challenger_log.json` were
reverted.

**Checks (review).** `python3 scripts/dev/pr_ready.py --only tests.test_ci_gate tests.test_league_boards tests.test_protocol tests.test_dev_tools`:

```text
gate: PASS | numpy: Ran 167 tests in 12.123s OK | no numpy: Ran 167 tests in 10.655s OK (skipped=4)
docs: FAIL | missing lines and tokens: 41
merge: PASS | no conflicts with origin/main
```

The docs line fails because origin/main moved during the review (c9c39aa9 to 27f92b9b, PR 165
`claude/one-source-totals`): the 41 are rule lines and tokens that PR added, which this branch does not have yet.
Against the branch's own base (`docs_check.py --base c9c39aa9`) it is 0 missing, and this branch edits no rule
file. The chief of staff merges main into the branch before the PR (agents do not merge); round 2 builds on main
after PR 165 in any case.

## 7. Round 2 (30 Dec 2026)

### 7.1 Task 1: every board on every build, two publishes (r2-t1-schedule)

**No number changes (miss size and pick-right unchanged by construction).** One cache snapshot (the `nextw`
worktree's `.cache` without its research folders), clock frozen at 2026-12-29T20:40Z, network blocked,
`FAST_BUILD=1` (local, 4 shared CPUs; label: local). The owner's `board.json` from `build_board.py --owner-only` is
**byte-identical** to a plain `build_board.py` build's (`cmp`), and all **11 of 11** other boards from
`--others-only` (run afterwards on the cache `--owner-only` left) are byte-identical to the plain build's. No model
file, switch, fit or `config.json` value was touched; no refit; deterministic, 1 seed; `protocol.verdict` does not
apply (no model arm). `wrap.prev.by_roster` still on the owner's board: task 2.

**Design: `separate_workflow`** (registered mechanism; recommended in the brief, chosen on the measurement).

- `board.yml`: the build step runs `python scripts/build_board.py --owner-only` (no `OTHER_TEAMS_BUDGET`
  expression); every other step and job up to and including `deploy` is unchanged, in order and content. A new
  job `others` (`needs: build`, pull requests only) calls `others.yml` (`workflow_call`, no deploy); on main it
  is skipped at once.
- `.github/workflows/others.yml` (new): `on: workflow_run` of "Build board and deploy Pages", `types:
  [completed]`, and `workflow_call`. Jobs: `check` (did that run's `build` job succeed? `scripts/others_gate.py
  built`; no concurrency group, so a gated run never cancels anything), `others` (concurrency `others-main`,
  cancel-in-progress true: same private-assets fetch with `LEDGER_TOKEN`, that run's exact data cache
  `data-<run id>`, the blend's fast-build state, the blend-train exports and line params as the owner's job took
  them, then `build_board.py --others-only` with `FAST_BUILD=1` and `OTHER_TEAMS_BUDGET=600`; the site is that
  run's own `github-pages` artifact with the other boards and `teams.json` on top, the owner's `board.json`
  checked unchanged with `cmp`; the guard; the data cache saved as `data-<run id>-others-<id>` so the next owner
  run's existing "Restore data cache" (restore-keys `data-`) and "Assemble site" publish these boards; upload),
  `deploy-others` (environment `github-pages`; the guard asked again with no wait, then `actions/deploy-pages@v4`).
- Why not `same_workflow_job`: board.yml's concurrency is workflow-level (`pages-<ref>`, cancel-in-progress
  false), so a job after `deploy` keeps the group for its whole length: setup (~2 min) + others-only (153 s
  local) + a second deploy, about 390 s against the 60 s bar (`deploy_lag.py`'s test shows a 6-minute job after
  the deploy as +360 s hold). It fails invariant (ii) by construction.
- `actions/deploy-pages@v4` (cloned v4 tag, d6db9016, v4.0.5): `create()` throws on any create-deployment error
  (400 included, the Pages API's answer while another deployment is in progress) with no retry, so two
  overlapping deploys fail the second. Hence the guard, `scripts/others_gate.py` (standard library): deploy only
  when the triggering run's own `deploy` job succeeded and no newer board.yml run on main has its `build` job
  running or done (that run deploys a newer owner board no sooner than a build job's length, 34 min median, and
  its own others run publishes); a newer run still in its gate or slot job is waited for (300 s, polls of 20 s);
  one that ended without building does not count; any API error or a timeout means no second deploy.
- The others run always takes the fast path: it reads what the owner's run saved (fits, next week, the blend's
  state, the wrap), so no league-wide number is recomputed from newer data.

**Invariants, one by one.**

| | Invariant | Shown by |
|---|---|---|
| (i) | The owner's steps up to the deploy are today's except the build step's flags; `all_teams` true | diff of `board.yml` (only the step's `run`, its comment and env line); `tests/test_ci_gate.py` › `test_owner_is_deployed_before_the_others_are_built`; `build_board.main` sets `all_teams` for `--owner-only` when the league has rosters; owner's bytes identical to a plain build (above) |
| (ii) | A queued owner build never starts later | others work is outside `pages-<ref>`: on main the board.yml run's hold is unchanged (the PR-only job is skipped; `deploy_lag.py` hold change 0 on round 1's runs); the PR's CI run is measured with `deploy_lag.py` by the chief of staff |
| (iii) | The second deploy never replaces a newer owner board, never fails the owner's | `test_second_deploy_never_replaces_a_newer_owner_board` (9 cases + API failure); the guard asked twice (before the cache save, and again just before `deploy-pages`) |
| (iv) | Others read the owner's snapshot; save `.cache/boards`; a failed team keeps its last good board with the reason | exact cache key `data-<run id>`; `test_others_only_run_never_rewrites_the_owners_board` (byte for byte, exit 0, `failed:` reason); cache save step |
| (v) | Runs on pull requests (no deploy) | board.yml's `others` job (`uses: ./.github/workflows/others.yml`, pull requests only); `test_every_build_builds_every_board` |

**Timings (local, `FAST_BUILD=1`, one snapshot, Week 17: the trade window is closed, so the 25 s search was not
exercised).** Plain build 160 s (data 8 s, owner's board 115 s, 11 others 36 s). `--owner-only` 134 s (data 7 s,
owner's board 125 s). `--others-only` 153 s: data and `Ctx` 7 s (the `Ctx` is lazy), boards 145 s, of which the
first other board 111 s (it pays the league-wide work the owner's board paid in the plain build) and the other 10
2.8 to 5.1 s each. So the "Ctx rebuild" cost is about 108 s plus job setup. No full (non-fast) local run: the
offline snapshot cannot run the full path, and CI's others run is always the fast path. B estimated at ~6.5 min
median (setup ~2 min + 153 s + cache save ~1 min + deploy job ~0.5 min), ~9.5 min while trades are open (+11 x 17 s);
under the 10 min bar but close: measure on the PR's run (`deploy_lag.py`). If it is over, moving the cache save
after the deploy saves about a minute.

**Row 24: yes.** On this fast build every other board's `wrap.players` and `wrap.scenarios` are empty and
`wrap.lineup` is null (plain build and `--others-only` alike), while the owner's has 14 players and 6 scenarios.
Code path: `scripts/wrap.py` › `build`, line 496, `if any_age or all_rosters is None or "by_roster" in cached:
return cached`: on the fast path the cached wrap (written by the owner's build, without `by_roster`) is returned
as is, so `wrap.for_roster` finds no part for the other team. **It now matters on every build:** the owner's step
never calls `wrap_fn` and the others run is always fast, so until task 2 fixes this path every other board's Wrap
is empty. Task 2 must land before this ships.

**Minutes.** One others run per build that reaches the build step: regular crons + 37 gated builds + 127 pushes a
month (round 1's saved runs) at 10 runner minutes a run (check 1 + others ~8 + deploy 1, billed rounding,
estimated): **~2,510 in the busiest month (Oct)**, stated in board.yml's header and checked by
`test_minutes_count_the_other_boards_on_every_build`. Billed: 0 (public repo; round 1: 0 billable ms on 4 runs).
`test_new_crons_fit_the_minutes` (owner board.yml only) is unchanged; its bar still holds, and the others'
minutes are counted by the new test instead.

**What changed against round 1's plan.**

- `build_due`: `OTHERS_CRONS` and the `others` argument of `counts`, `build_due` and `stamp` are gone;
  `build_others` stamps every board from the one cron list. `scripts/dev/build_lag.py` keeps the December
  history as its own `OTHERS_CRONS_BEFORE_PARITY`.
- Slot dispatch: the slot runs the same build step as its cron; the `others` dispatch input is kept as a no-op
  (description says so), because the outside timer and `SLOT_EXTRA` still pass it.
- Private assets: `others.yml` fetches them first with the same env and secret; the blend-train steps it needs are
  copied (the season guard step is not: its line stays on the owner's board only).
- Ledger: the two ledger steps stay in the owner's job, untouched. `--others-only` writes no ledger file.
- `league_boards`: `FAST_BUDGET` removed, one `FULL_BUDGET` 600 in code and in `others.yml` (134 s p90 + 187 s,
  ~1.9x headroom; `PER_TEAM_MAX` 180 kept); `OTHER_TRADE_BUDGET` = `trade_tools.TIME_BUDGET` (25 s);
  "skipped: owner-only build" only for `--replay` or `--others-budget 0`; `--owner-only` marks the others
  "queued: built after the owner's board" (stale, last good board) until the second publish.
- Existing tests changed: `test_fast_build_gives_others_no_time` reversed (`..._the_full_time`);
  `tests/test_build_due.py`'s two `others` tests replaced by `test_others_count_the_same_crons_as_the_owner` and
  `test_no_budget_line_names_crons`, the stamp test's `others=True` line and the boards test's `others=True`
  dropped; `tests/test_on_time_builds.py`'s budget tests replaced by
  `test_the_build_step_is_the_same_for_schedule_and_slot`. `tests/test_season_guard_tell.py` passes unchanged.

**Open points.**

1. Row 24 (above): blocking before the PR ships; task 2.
2. `--others-only` calls `gather`, which asks Sleeper live for the league endpoints that are not cached (rosters,
   matchups, users; the snapshot served 22 from cache): other boards can read rosters a few minutes newer than the
   owner's. nflverse and history come from that run's cache. Freezing them was not built (no frozen-time switch in
   `sources.py`); say if it should be.
3. The wide ledger no longer gets the other boards' free agents (it did on the 8 builds a week that built the
   others in the owner's step): the ledger steps stay untouched in the owner's job by the brief.
4. Cache race: an owner run that starts between the others' guard and its cache save restores the older cache; the
   next one restores the others' save (a cache one build older). Mild; named here.
5. CI measures still to take on the PR's own run: the others job's seconds, B, start to upload and hold
   (`deploy_lag.py` on `gh api .../runs/<id>/jobs`), and that the `github-pages` environment accepts a
   `workflow_run` deploy from main.

### 7.2 Task 2: the same fields on every board (r2-t2-fields)

**No number changes (miss size and pick-right unchanged by construction).** One cache snapshot (`deliveryon/snap`,
taken from the `nextw` worktree's `.cache` on 29 Dec), clock frozen at 2026-12-29T18:00Z (the snapshot's
nflverse schedule is fresh only to 18:42Z), network blocked, `FAST_BUILD=1`, `scripts/dev/boards.py build`
(a plain build: owner, then the others in the same process; label: local). Before = the branch head before task 2
(`bd236a4c`), after = this task's code. Result:

- The owner's `board.json` is **byte-identical** (548,792 bytes both). On this snapshot the owner's wrap carried
  no `by_roster` (the fast path's cached wrap was written without it), so 0 bytes were saved here; on a board whose
  wrap cache has every team's part, `wrap.prev.by_roster` (106,837 bytes compact in the round 1 audit) now leaves
  it. No shared warning fired on this build, so none was added.
- All **11 of 11** other boards are **byte-identical** before and after (0 changed paths).
- No model file, switch, fit or `config.json` value was touched; no refit; deterministic, 1 seed;
  `protocol.verdict` does not apply (no model arm). Nothing recorded in the registry (no diagnostic is this task's).

**Key tree of the 12 boards (depth 4, local).** Every difference between the owner's and another board is an
optional key that follows roster state (`late_swap`, `qb_changes`, `waivers.held`, `waivers.returns_demoted`,
`players[].ros.*` of an absence, `suggestions.week`), plus `wrap.lineup` and `wrap.players` missing on the others:
on this offline snapshot every team's wrap part cannot be built ("wrap for other teams unavailable: network
blocked: Sleeper stat lines, Week 16"); in CI it has the network. The fixture test
`test_same_sections_and_fields_on_every_board` (same roster state, one `build_board.main`) finds no difference but
the two owner-only items.

**What changed.**

| Row | Change | Where |
|---|---|---|
| 6 | Every roster's pre-kickoff win chance: the private ledger's `matchups.last.league_games` (read through `LEDGER_DIR` only, published before the first kickoff), else a per-week store `pregame_matchups/pregame_<season>_<week>.json` beside `.cache/boards`, written by a build before the week's first lock from its board's one simulation and never after; `team_inputs` hands each team its own; the live state keeps it for every team (no `inp.primary` gate). The owner keeps the ledger's `decisions.matchup` first. | `wrap_live.pregame_from_ledger`, `keep_pregame`, `read_pregame`; `build_board.live_wrap_inputs`, `main`; `league_boards.team_inputs`, `pregame_dir` |
| 10 | The owner's wrap goes through `wrap.for_roster` before his board is built (his guard notes kept); the league's wrap is restored for the others. A frozen block kept before today with `by_roster` in its `prev` is stripped when read. | `build_board.main`, `wrap_for`; `wrap_live.attach` |
| 12 | "Week N's final scores unavailable" goes on the board of the team it concerns (no `primary` gate). | `wrap_live.refresh_frozen` |
| 13 | Warnings raised while building the shared `Ctx` join `base_warnings` (counted after the season guard's line); warnings the shared `Ctx`'s inputs are told during a team's build (e.g. `line_estimate`'s later-week lines, deduped against that list) are collected on a fresh list for that build and added to that team's board. Roster-only lines stay with their roster; the season guard stays the owner's (parity point 1). `--others-only` does the same. | `build_board.main`, `others_only`; `league_boards.build_others` |
| 15 | `config.json` `trade_targets` only on the board of `config.json`'s `roster_id` (parity point 2). | `trades.watch_targets`, `trades_block` |
| 24 | On the fast path a cached wrap without every team's part gets it added once (no experiments) and kept, so each other board has its own lineup, players and scenarios on every build type. `wrap_fn` gets `WRAP_MAX` 300 s (one board keeps 180 s). | `wrap._build`; `league_boards.WRAP_MAX` |

**Tests (written first, seen failing in `5a40484e`: 8 failures and 1 error; passing in `392d99eb`).** 9
`test_wrap_live.EveryTeam.test_every_team_keeps_its_pre_kickoff_win_chance`; 10
`test_league_boards.SameFields.test_owner_board_carries_no_other_teams_wrap`; 11
`test_wrap_live.FinalWhistle.test_frozen_scores_warning_reaches_every_team`; 12
`SameFields.test_shared_work_warnings_reach_every_board`; 13
`SameFieldsSameRoster.test_same_sections_and_fields_on_every_board`; `WatchList.test_trade_watch_list_is_the_owners_only`;
`FastWrap.test_every_board_gets_its_wrap_review_on_fast_builds` (row 24);
`SameFields.test_season_guard_line_stays_on_the_owners_board` passed before the change too (it guards today's
owner-only rule, so it could not fail first). Changed: `test_wrap_for_roster` (extended to the owner),
`test_season_guard_tell`'s two source-reading tests (follow the new structure, still assert owner-only).

**Open points.**

1. Row 24's one-off rebuild of every team's wrap part could not be timed offline (it needs Sleeper's stat lines);
   it runs in the others' step only, once per wrap cache, inside `WRAP_MAX` 300 s. Measure it on the PR's CI run;
   if it ever passes 300 s, the others get the league part only and the next run tries again.
2. In the two-publish split, the per-roster store is written by the owner's step and read by the others' step from
   that run's data cache; the ledger is the first source wherever `LEDGER_DIR` is set.
3. `team_usage`'s warning is raised only in the owner's step, so `--others-only` boards do not carry it.

### 7.3 Task 3: the same page, the rules, the strict audit (r2-t3-page-docs)

**No number changes (miss size and pick-right unchanged by construction).** `scripts/dev/boards.py build`, one cache
snapshot (`deliveryon/snap` plus Sleeper's Week 16 stat lines, `sleeper_root_stats_nfl_2026_16_...json`, fetched
on 30 Dec and dated 29 Dec 17:58Z so the offline build can make every team's wrap part; without them the branch's
others get no Wrap offline, the network block task 2 met), network blocked, `FAST_BUILD=1`, `--teams all`, two
frozen clocks (2026-12-29T18:00Z and 15:30Z; local, 4 shared CPUs). Before = an `origin/main` 143c4706 checkout,
after = this branch (task 2's head; this task changes no build code). At both clocks the owner's `board.json` is
**byte-identical** (526,240 and 526,885 bytes) and `teams.json` is byte-identical. No model file, switch, fit or
`config.json` value touched; no refit; deterministic, 1 seed; `protocol.verdict` does not apply; nothing recorded
in the registry.

**Page (`index.html`).**

- `OTHER_STALE_H`, `render`'s `meta.other` branch, the `#stale` notice ("This board is N days old ... Check Sleeper
  before you lock"), the header's " · N days ago" and the subtitle's `stale` style are gone (parity point 3).
- `reasonText` says only a failure: "timed out:" → "Its last update ran out of time.", "failed:" → "Its last update
  didn't finish."; the schedule's own reasons ("queued:" until the second publish, "skipped:" on a replay) say
  nothing. The Switch team legend ("Boards for other teams can be a few hours older than the owner's.") is gone.
- `buildStatus` is the one status rule for every board. A board kept after a failed update (`teams.json` stale with
  one of those reasons) adds the reason as its own line **under** the status line (`#build-why`, 13 px, muted).
  The brief said "in the status line"; the status line must stay one line at 360 and 390 px
  (`.claude/rules/page.md` Header, smoke `buildStatusCheck`), and "A little behind · Wed, 16 Sept, 23:59 SAST" plus
  a sentence does not fit, so the reason sits directly below it. The rule lines say "under the status line".
- Kept: `?pick`, `?team=<id>`, the remembered team, Switch team, "No board for X yet", the owner's default load
  fetching only `data/board.json` (smoke step 1), no owner's team name on another's header (smoke step 3).

**Tests (written first, seen failing in `85c58ec2`, passing in `346dba11`).**

| # | Test | Seen failing on the old page |
|---|---|---|
| 14 | `tests/test_page.py` › `Page.test_one_build_status_for_every_board` (owner's page and `?team=4` from boards with the same build time at +1, +9, +20, +44 h; next build due 3.5 h after the build: green, orange, red, red; smoke `bsSame`) | `OTHER_STALE_H` found; with that line bypassed, +44 h: alerts "This board is 2 days old ... Check Sleeper before you lock.", subtitle "· 2 days ago", stale style on the team's page only |
| 15 | `tests/test_page.py` › `PageWords.test_no_page_text_says_the_owners` (static, comments taken out; runs without a browser) | 3 lines: `reasonText`'s "once a day, after the owner's.", the Switch team legend |
| 16 | `tests/smoke.mjs` `multiFlow` step 4, `sameLook` + kept board (run by `test_league_other_team`, which now carries the `multi` flow) | kept board: age notice shown, header "· 3 days ago", no reason under the status (light and dark). The same-look half (headings, bottom bar, More menu labels, build status, alerts, subtitle at 360x640 and 390x664) passes on the old page for a board built with the owner's: the old notice began only past 30 h, which test 14 covers |
| 17 | `tests/test_dev_tools.py` › `ParityAuditStrict.test_parity_audit_strict` | no `--strict` (exit 0 on every fixture) |

Changed as 3.2 lists: `test_league_default_owner` (no picker flow now; plain owner checks), `test_league_other_team`
(the flow, `#subtitle` without "ago"), `test_league_stale_team` (no notice; "Its last update didn't finish." under the
status), `test_stale_board` (no notice, no age in the header), `test_a_board_without_schedule_fields_still_draws`
(docstring: a kept board, not "once a day"), the fixture league (the other team built with the owner, every board's
next build due 3 h after it). `test_build_status_breaks`' "old warning back" break now patches the new comment line
(the old anchor went with the `meta.other` block); it still fails the smoke as before. The More menu is compared by
item and label (its sub-lines carry the team's own odds and needs).

**Rules.** CLAUDE.md: Every league member's board gains "Every board is the same" with the two owner-only items
(season guard's lines, `config.json`'s trade watch list); Owner first: built, written and deployed first, then every
build builds the other 11 and deploys again (~6.5 min later, estimated), stale "a failure, never the schedule"; the
Schedule bullet's minutes sentence adds ~2,510 runner minutes in the busiest month, not billed. `.claude/rules/page.md`:
the age-notice sentence becomes the same-look sentence; the Header bullet adds "the same line, cut-offs and schedule
on every league member's board (`build_due.stamp`, one cron list)". `reports/rules_detail.md` Part 2: Page › Every
league member's board, Page › Header, Build › Schedule (minutes, Owner first) with task 1's numbers. Replaced wording:
`reports/archive/2026-12-30-claude-board-parity.md`. `docs_check.py --base origin/main`: 0 missing.

**Strict audit (`scripts/dev/parity/audit.py --strict`).** Exit 1 when a path differs by ownership: on the owner's
board and on none of the 11 others (or the reverse, or null or typed that way on all 11), outside the roster-state
keys of 7.2 (`ROSTER_STATE`: `late_swap`, `qb_changes`, `waivers.held`, `waivers.returns_demoted`, `players[].ros`,
`suggestions.week`) and `--allow`; also on a "skipped:" or "queued:" `teams.json` row, a missing board,
`wrap.prev.by_roster` on the owner's board, a warning on all 11 others but not his, or one only he has that is not
the season guard's. A failed team is listed, not a fault.

| Set | strict |
|---|---|
| branch, 18:00Z | **PASS** (0 faults) |
| branch, 15:30Z | **PASS** (0 faults) |
| origin/main, 18:00Z | FAIL (3): `wrap.players[]`, `wrap.scenarios[]` on the owner's only, `wrap.lineup` null on all 11 others (row 24) |

Without the Week 16 stat lines (the plain snapshot) the branch set fails on the same three wrap paths: offline only,
the others' wrap part needs Sleeper's stat lines (CI has the network).

**Before/after text of the 12 boards** (`boards.py diff`, every field; roster 11 is the owner's).

| Clock | Boards | What differs | Intended? |
|---|---|---|---|
| 18:00Z, plain snapshot | 12 of 12 identical | nothing (all parity changes dormant here: the trade window is closed, Week 17's next build at 04:10 is in both cron lists, no `by_roster` in the cached wrap, no shared warning, no pre-kickoff win chance yet, others' wrap offline) | yes |
| 18:00Z, with Week 16 lines | 11 others change, owner identical | `wrap` (469 to 598 fields a board: lineup, players with review and lessons, scenarios) and `suggestions.wrap` (14 fields: "Week 16: N points left on your bench", "Lesson: ...", the scorecard line moves to third) | yes: row 24 / parity (same sections on every board) |
| 15:30Z, with Week 16 lines | 11 others change, owner identical | the same wrap fields, plus `build_due_utc` 2026-12-30T04:10Z → 2026-12-29T16:10Z (the owner's) on all 11 | yes: build status, one cron list |

No other path changed: 512 changed lines at 15:30Z, 401 under `wrap.players`, 51 `wrap.scenarios`, 45
`suggestions.wrap`, 11 `build_due_utc`. Not exercised on these snapshots (unit-tested in tasks 1 and 2): the 25 s
trade search (window closed), `by_roster` leaving the owner's board, per-team `win_prob_before`, shared warnings.
`boards.py texts` on the branch set: 184 texts on 12 boards, 0 over 140 characters. **Odd rosters:** the lineup,
waiver and card texts (shared surnames, long names, unknown listings, no cover) are byte for byte the same on all 12
boards; the new Wrap text names players in full ("Jalen Coker instead of Nico Collins (WR)") and is the owner's
existing wording; the page fixtures keep the long team name (team 12) and the sideways-scroll checks, which pass.
The audit's "owner's team name on another board" (11 of 11) is `waivers.league[].team`, the league table, not text
naming the owner.

**Summary of the three tasks against the registered conditions (primary `two_publishes`).**

| Condition | Status | Shown by |
|---|---|---|
| (1) owner never later than today (no step before his deploy; start to upload-pages-artifact ≤ today's p90; `pages-<ref>` hold ≤ +60 s at p90) | by construction: no new step or job before the owner's deploy, the others outside `pages-<ref>` (7.1); **to measure on the PR's CI run with `scripts/dev/parity/deploy_lag.py`** | `test_owner_is_deployed_before_the_others_are_built`; `board.yml` diff (7.1) |
| (2) others' lag B ≤ 10 min median (full builds and a local `FAST_BUILD=1` others-only run) | local others-only run 153 s; B estimated ~6.5 min median, ~9.5 min with trades open; **to measure on the PR's CI run with `scripts/dev/parity/deploy_lag.py`** | 7.1 timings |
| (3) every other board on every build type, no "skipped:" row on a default build | met offline | 3.2 tests 1-3 (7.1); strict audit PASS on the branch set (no skipped or queued row); every other board carries its Wrap (row 24, 7.2; before/after above) |
| (4) owner safety | met offline | `test_others_only_run_never_rewrites_the_owners_board`, `test_second_deploy_never_replaces_a_newer_owner_board`, `scripts/others_gate.py` (7.1); owner's board byte-identical before/after at both clocks |
| (5) the 17 tests of 3.2 written first, seen failing, then passing | met | 1-8: `a62b1006` → `df8f9f6c`; 9-13: `5a40484e` → `392d99eb`; 14-17: `85c58ec2` → `346dba11` |
| (6) 12-board before/after differs only as intended | met on the exercised paths | table above (build status, Wrap on every board); the other intended items unit-tested (7.1, 7.2) |

Extra runner minutes: ~2,510 in the busiest month (Oct), not billed (public repo; 7.1).

**Open points.**

1. Conditions (1) and (2), the `github-pages` environment accepting a `workflow_run` deploy, and row 24's one-off
   rebuild time: the PR's CI run (7.1, 7.2).
2. The strict audit passes offline only with Sleeper's Week 16 stat lines added to the snapshot; on the plain
   snapshot it fails on the three wrap paths for want of the network (CI has it).
3. `scripts/dev/parity/render.mjs` (round 1's render probe) still reports the old notice's fields, now always empty;
   research only, run by no test.

**Checks (task 3).** Browser (local Playwright): `python3 -m unittest tests.test_page`, Ran 132 tests in 2475 s, OK
(skipped=2). `scripts/dev/pr_ready.py` (full gate list, no `--only`: the round's last task):

```text
gate: PASS | numpy: Ran 4805 tests in 551.065s OK (skipped=3) | no numpy: Ran 4805 tests in 566.703s OK (skipped=104)
docs: PASS | missing lines and tokens: 0
merge: PASS | no conflicts with origin/main
```

## 8. Project manager's review (round 2, 30 Dec 2026)

This PM step and round 2's PM plan ran on Opus, because the Fable call failed (owner, 26 Dec 2026: "Carry on on
Opus (Recommended)"). Owner decisions used: the 29 Dec brief (same look, same schedule; two publishes; all four parity
points; not yet a line in `reports/owner_decisions.jsonl`, whose worktree and `origin/main` copies are identical),
26 Dec "Do all three", 24 Dec seasons equal (not exercised: no model arm).

**Primary `two_publishes`: not scored yet, so no verdict (inconclusive).** It has no model arm and no refit (1 seed),
so `protocol.verdict` has no MAE arm to judge: miss size (MAE) and pick-right on close pairs are unchanged by
construction, checked as byte-identical boards. Task 1: the owner's `board.json` from `--owner-only` and all 11 of 11
other boards from `--others-only` matched a plain build byte for byte. Task 2 matched 12 of 12 before and after.
Task 3: the owner's board matched at both clocks, and the other 11 differ only as intended. Conditions (3)-(6) are met
offline (7.3). Conditions (1) (owner's start to upload at most today's p90, `pages-<ref>` hold at most +60 s) and (2)
(B at most 10 min median) are measured only on the PR's own CI run (`scripts/dev/parity/deploy_lag.py`). This branch
has no PR or CI run yet, so the registry holds no primary result. The diagnostics `separate_workflow`,
`same_workflow_job` and `one_deploy` are recorded as diagnostics (7.1).

**Fresh checker's gaps and how they were answered.**

1. *The second publish was skipped whenever any board.yml job failed.* **Closed.** `others.yml`'s `check` job
   filtered on `workflow_run.conclusion == 'success'`. A run ends 'failure' when `numpy-tests` fails on a push, or
   when the fail-open `slot` job fails on a schedule run, even though the owner's board still deploys. That filter is
   removed. `others_gate.py built` already reads the build job, and the deploy gate reads the deploy job. New test
   `tests.test_ci_gate.BoardParity.test_a_failed_side_job_never_skips_the_others` failed before the fix and passes
   after it. *Related, still open (to measure under condition 2):* `workflow_run` fires only when the whole run ends.
   So B on a push includes any part of `numpy-tests` (parallel to build, timeout 20 min) that outlasts build plus
   deploy, and B on a manual dispatch includes `live-tests` (after build, timeout 30 min). The 6.5 min estimate
   counts build plus deploy only. If the PR's CI run puts B over 10 min on those classes, start others.yml from a job
   after `deploy` (`workflow_dispatch` with the run id) instead of `workflow_run`.
2. *Conditions (1) and (2) are not measured.* **Open.** This step can't push or open a PR. The chief of staff opens
   the PR and runs `deploy_lag.py` on its run: owner's start to upload and hold against round 1's p90, B per class
   (push and manual counted apart, see 1), and row 24's one-off wrap rebuild time under `WRAP_MAX` 300 s. The
   primary's result line goes into the registry then.
3. *The private ledger records fewer free agents.* **Open (a decision).** On `origin/main`, the 04:10 build,
   Wednesday's 16:10 build and every push to main added the other boards' free agents to `data/ledger_wide.json`
   before the ledger step. With `--owner-only`, the ledger step runs before the other boards exist, so their free
   agents (other teams' waiver rows) are frozen on no build. All rostered players and the owner's free agents are
   still recorded. Restoring this means a ledger write from `others.yml`, and the brief forbids touching the private
   ledger steps. Raised for the chief of staff and owner below.

**Checks (PM).** Changed: `.github/workflows/others.yml` (the `check` job's condition and its comment),
`tests/test_ci_gate.py` (one test). Nothing under `data/`, the model code, switches, `scripts/assets.py` or the
ledger steps.
