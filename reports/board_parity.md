# Board parity: every team's board the same as the owner's

Owner, 29 Dec 2026: "Other teams' boars should look the same as mine. Work it as a template. I want anyone to be
able to use it next year". Option cards the same day: "Same look, same schedule (Recommended)" (every board: same
sections, same build status, same schedule; measure the extra minutes first) and "Any Sleeper league" (the
template is a separate off-season job). Owner first stays (30 Nov 2026: "I am the one paying and the main user").
The two 29 Dec answers are in the project brief but **not yet in `reports/owner_decisions.jsonl`** (93 lines, the
same on origin/main); the chief of staff adds them.

Pre-registration: `reports/registry/board_parity.jsonl`, idea `board_parity_schedule`, primary
`all_every_build_one_job` (commit 782ab1f4). Round 1 changes nothing live.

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
08:56 SAST: 506 completed runs, ids 46556543386 to 52468506354. The raw files are outside the repo
(`/tmp/claude-0/s/411218860976/scratchpad/parity/runs/`); re-fetch with the calls in the script's docstring. Cells
are median / p90 in seconds unless they say otherwise. Nothing live changed.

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
  affect**: (1) A = 0 by construction, (3) every board on every build, (4) not billed, B about 2.5 minutes (bar 10).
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
| all_every_build_one_job (est.) | 92 / 134 | 92 / 134 | 0.0 | -1,557 | 1,938 | 2,096 (Nov) | 20,124 | no | no | yes | yes | no |
| two_deploys (est.) | 0 / 0 | 0 / 0 | 2.5 | -1,423 | 1,950 | 2,110 (Nov) | 20,136 | yes | no | yes | yes | no |
| second_job (est.) | 0 / 0 | 0 / 0 | 3.8 | -1,423 | 2,196 | 2,376 (Nov) | 20,382 | yes | no | yes | yes | no |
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
- **Fast path: not measured.** Fast builds have never built the other boards in CI. A local `FAST_BUILD=1` build
  with `--others-budget 600` (4 shared CPUs, output to the scratchpad) was stopped after 13 minutes before it
  wrote the owner's board, so the fast figure in the variant table is the full-build seconds as an upper bound.
  Timing it on a CI runner is the first job of round 2.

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
  CLAUDE.md ("Budget ~1,080 of 2,000") uses. `board.yml` line 9 still says "private repo: 2,000 a month"; line 92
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
| `all_every_build_one_job` (primary) | others in the board step on every build, one deploy | FAIL: A 92 / 134 s on full builds; fast estimated at the same; +112 minutes in December |
| `two_deploys` | owner deployed as today, then the others and a second deploy | A 0; B about 2.5 min (134 s p90 + the deploy job's 12 s p90, upload not counted); +124 minutes; estimated |
| `second_job` | a job after the build restores the cache, rebuilds the shared state, builds the others, deploys | A 0; B about 3.8 min (setup 48 s + data 29 s + others + deploy); +370 minutes; the shared `Ctx` is in memory and must be rebuilt; estimated |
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
