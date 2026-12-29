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
