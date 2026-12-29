# League template plan (round 1: inventory, design, plan)

Owner, 29 Dec 2026 (project brief, verbatim; not yet a line in `reports/owner_decisions.jsonl`): "Other teams' boars should look the same as mine. Work it as a template. I want anyone to be able to use it next year". Option cards the same day: "Any Sleeper league"; "Same look, same schedule (Recommended)".
Pre-registered: `reports/registry/league_template_20261229.jsonl`, idea `league_template`, primary `inventory_design_plan_r1` (pass/fail (a) to (h); no MAE or pick-right is scored, nothing in the model changes).
This round changes no code, data, workflow, page or switch.

## Summary

1. **Ties found: 96.** 82 classed (already read from Sleeper 11, `config.json` 9, hard-coded or fitted 28, words only 18, infrastructure 16) plus 14 differences between the owner's board and another team's. The completeness greps leave 0 hits uncovered (1b).
2. **What already works in another league:** scoring of live points, lineup slots (superflex included), team count in lineups and league odds, no median game, no AutoSubs, a first build with no `ledger` or `blend-train` branch (section 3, 10 of 11 cases probed).
3. **Recommended setup path:** a separate, clean, public template repo copied with "Use this template" (a fork is rejected: it carries this league's history and branches); one `config.json` where only `league_id` is required; ledger off by default; every copy starts a season on the base model until its own training runs (section 2). The guide has 15 steps, 8 work today (section 4).
4. **The three biggest jobs:** (a) scoring inside the fitted models, full PPR only (items 21, 22: model runs, L); (b) keepers, house rules with no off switch (items 11, 19: M then L); (c) playoff weeks and the league's shape, fixed in five copies with about 30 readers (item 3: M, wide).
5. **Round 2 should be items 1 to 3:** a made-up second league as shared test fixtures with a whole-board offline build, one config loader, one module that reads the league's shape from Sleeper. No number on this league's boards may change.
6. **Same look, same schedule for the other teams** is item 9 (M): about 1,800 to 2,850 Actions minutes a month for 12 boards against about 1,740 to 1,970 today (estimate; team-news builds for 11 more boards never timed). The repo is public, so the minutes are not billed (assumed).
7. **Biggest risk:** a league of another shape gets confident advice that is wrong with nothing on the page saying so: PPR-fitted numbers in a half-PPR league, "never a drop" keeper rules in a redraft league, every claim skipped in a league without FAAB (section 6).
8. No MAE or pick-right was scored: nothing in the model changed. Five questions for the owner are in section 7.

## 1. Inventory: every tie to this league and this owner

Checked at branch head `384f8c9d` (= `origin/main` `c9c39aa9` plus the registry file and run records). Every `file:line` was read with `grep -n` or `sed -n`. Scope of "scripts": `scripts/*.py` without `scripts/dev`, `research_*`, `*_eval.py`.

Class: **live** = already read from Sleeper; **config** = a `config.json` field; **const** = hard-coded constant (a fitted table counts); **text** = words or a comment only; **infra** = workflow, branch, URL, permission.
Size: S hours, M about a day, L days. "model run" = changes numbers, so it needs its own pre-registered run.

### 1.1 League id

| # | Where | Class | Today | A template needs | Size |
|---|---|---|---|---|---|
| L1 | `config.json:2` | config | `league_id` 1313900125680054272 | The one value a copy must set. Keep. | S |
| L2 | `scripts/build_board.py:205`, `:207` | config | The build reads `league_id` and `roster_id` | Nothing. Works today. | - |
| L3 | `scripts/backtest.py:44`, `:176`; `scripts/challengers.py:1263`; `scripts/fit_script_adj.py:197`; `scripts/fs_facts.py:794`; `scripts/fs_live.py:616`; `scripts/grade_ledger.py:738`; `scripts/keepers_fit.py:110`, `:123`; `scripts/sim_fit.py:480`, `:617`; `scripts/trades_fit.py:153`; `scripts/model.py:2491`; `scripts/trades.py:1125` | config | Twelve more places open `config.json` themselves | One loader (S), so a new field is added once | S |
| L4 | `scripts/keepers_fit.py:39`; `scripts/sim_fit.py:52` | const | This league's 2023, 2024, 2025 ids in a `LEAGUES` dict | Walk `previous_league_id` only (`scripts/keepers_fit.py:107` already does); drop the dict | S |
| L5 | `scripts/season_state.py:36`, `:42`; `scripts/build_board.py:62` | config | Sleeper makes a new league id each season; the page warns "set config.json's league_id to ..." | A yearly step in the setup guide | S (text) |
| L6 | `data/sim_params.json`, `data/league_backtest.json`, `data/keepers_params.json`, `data/trade_values_history.json`; `scripts/playoff_weight.py:10`; `scripts/bid_value.py:29`, `:69`, `:77`, `:87` | const | Tables fitted on this league's own history: matchups, drafts, FAAB claims, the 1.5x playoff weight | Ship them as defaults and say so; a refit per copy needs 2+ seasons of that league's history | L, model run |

### 1.2 Owner roster id

| # | Where | Class | Today | A template needs | Size |
|---|---|---|---|---|---|
| O1 | `config.json:3` | config | `roster_id` 11 | Keep; add a helper that lists team names with roster ids so a stranger can find theirs | S |
| O2 | `scripts/build_board.py:207`, `:214`; `scripts/grade_ledger.py:761`; `scripts/backtest.py:44` | config | The owner's roster drives the main board and the graded matchup | Nothing | - |
| O3 | `scripts/backtest.py:91` | const | `roster_name="Questionable at Best"` | Read the name from Sleeper users, as `scripts/build_board.py:216` does | S |
| O4 | `tests/` | text | Fixtures: league id 1 hit in 1 file; roster id 11: 38 hits in 8 files; team name: 18 hits in 8 files | Fixtures may stay; none is read at runtime | - |

### 1.3 Goals

| # | Where | Class | Today | A template needs | Size |
|---|---|---|---|---|---|
| G1 | `config.json:4`; `scripts/stakes.py:103`, `:112` | config | playoffs 1.0, title 1.0, avoid_last 0.5; defaults in code | Keep. `avoid_last` only means something with a toilet bowl (row B2) | S |
| G2 | `scripts/model.py:2490` | config | Every board, the other teams' too, is scored on the owner's goals | Decide: defaults for other teams, or goals per roster in config. Owner question | S |
| G3 | `scripts/trades.py:83`, `:1124` | config | Optional `trade_targets` watch list (none set) | Document as optional | - |

### 1.4 Team count

| # | Where | Class | Today | A template needs | Size |
|---|---|---|---|---|---|
| N1 | `scripts/trades.py:774`; `scripts/waivers.py:4168`; `scripts/draft_board.py:459`; `scripts/go_for_it.py:90` | live | Count comes from the rosters or `num_teams` | Nothing | - |
| N2 | `scripts/play_calib.py:42`; `scripts/trades_fit.py:38`, `:159`; `scripts/keepers_fit.py:176`, `:405`; `scripts/league_backtest.py:154` | const | 12-team frames: starters RB 24, WR 36, TE 12; replacement ranks; round = (pick - 1) // 12 + 1; naive odds 6/12 | Derive from team count and lineup. `play_calib` and the replacement ranks move numbers | M, model run |
| N3 | `scripts/go_for_it.py:13`; `scripts/nerd_report.py:41`; `scripts/keepers_fit.py:394`; `scripts/sim_fit.py:671`; `scripts/league_boards.py:38`; `scripts/trades.py:661`; `scripts/ledger_wide.py:79` | text | "12 teams" in comments and report text | Reword | S |
| N4 | `tests/` | text | `range(1, 13)` rosters: 23 hits in 10 files | Add one 10-team and one 14-team fixture | S |

### 1.5 Scoring

| # | Where | Class | Today | A template needs | Size |
|---|---|---|---|---|---|
| S1 | `scripts/model.py:862`; `scripts/own_model.py:468`; `scripts/actuals.py:3`; `scripts/build_board.py:314`, `:382`; `scripts/grade_ledger.py:741`; `scripts/wrap_live.py:806` | live | Points are computed from the league's `scoring_settings` | Nothing | - |
| S2 | `scripts/own_model.py:441`, `:483` | const | `LEAGUE_PTS`: RB and WR history in league points, TE history in nflverse PPR points | Check TE (and QB, K, DEF) under other scoring | M, model run |
| S3 | `scripts/blend_model.py:189`; `data/training/rows_2020.json.gz` to `rows_2025.json.gz`; `data/models/blend_RB`, `blend_WR`, `blend_TE` | const | The blend's inputs are PPR columns; labels and exports were fitted on this league's scoring | A copy with other scoring must refit, or the blend switch stays off and it falls back to own_model | L, model run |
| S4 | `scripts/fs_facts_scheme.py:41`; `scripts/derived_mategap.py:35` | const | Feature formulas use full-PPR points a target | Read the reception value | M, model run |
| S5 | `scripts/draft_board.py:43`; `scripts/ecr_hist.py:38`, `:41` | const | Sleeper `adp_ppr` and FantasyPros `ppr-*` pages | Pick the list from `scoring_settings.rec` | S |
| S6 | `scripts/grade_ledger.py:115`; `scripts/ledger_wide.py:460` | text | Benchmark presence checks name `pts_ppr`, `pts_half_ppr`, `pts_std` | Nothing | - |

### 1.6 Roster slots

| # | Where | Class | Today | A template needs | Size |
|---|---|---|---|---|---|
| R1 | `scripts/lineup.py:8`, `:52`; `scripts/coming.py:182`; `scripts/future.py:336`; `scripts/league_sim.py:826`; `scripts/ledger_wide.py:152`; `scripts/fa_check.py:72`; `scripts/draft_board.py:378`; `scripts/status.py:339` | live | Slots, flex kinds (SUPER_FLEX known) and IR slots come from `roster_positions` and `reserve_slots` | Nothing for QB/RB/WR/TE/K/DEF lineups | - |
| R2 | `scripts/keepers.py:41`, `:42`; `scripts/lineup.py:63`; `scripts/fa_check.py:74` | const | Six positions only; IDP slots are left out; trades skip K and DEF | Documented assumption: no IDP. Section 4 tests superflex and no K/DEF | S (text) |

### 1.7 FAAB and waiver timing

| # | Where | Class | Today | A template needs | Size |
|---|---|---|---|---|---|
| W1 | `scripts/waivers.py:2956`, `:3327`, `:206`, `:4278`; `scripts/trades.py:656`; `scripts/block_value.py:139` | live | `waiver_budget`, `waiver_bid_min`, FAAB used | Nothing | - |
| W2 | `scripts/waivers.py:184`, `:205`, `:211`, `:1666`; `scripts/waivers.py:181` | live | `daily_waivers`, `daily_waivers_hour` (default 7), `waiver_clear_days`; run days are learned from the league's own claims | Nothing; the default 7 only applies if Sleeper sends none | - |
| W3 | none found: `grep -nE 'waiver_type' scripts/*.py` = 0 hits | const | FAAB is assumed; the waiver type is never read | Read it; without FAAB, hide bids and rank by priority | M |
| W4 | `scripts/waivers.py:29` | infra | Runs are computed in Pacific time (Sleeper's clock) | Nothing; true for every league | - |
| W5 | `scripts/suggestions.py:1164`; `index.html:2805`; `scripts/bid_value.py:27`; `scripts/go_for_it.py:75`; `scripts/waivers.py:244`; `.github/workflows/board.yml:6` | text | "07:00 Pacific", "250 / 17", "$63 of $250", "17:06" written out | Build the words from the settings | S |
| W6 | `tests/` | text | `"waiver_budget": 250`: 3 hits in 3 files | Nothing | - |

### 1.8 Median game

| # | Where | Class | Today | A template needs | Size |
|---|---|---|---|---|---|
| M1 | `scripts/league_sim.py:499`, `:892`, `:909`; `scripts/sim.py:1103`, `:1107`; `scripts/stakes.py:86`; `scripts/block_value.py:143`; `scripts/draft_board.py:475`; `scripts/wrap_live.py:809` | live | `league_average_match` switches the median game on and off | Nothing in code | - |
| M2 | `index.html:3280` | text | The League note says "median games included" | Show it only when `league_odds.median_game` is true (check in section 4) | S |

### 1.9 Playoff weeks, playoff teams, last week

| # | Where | Class | Today | A template needs | Size |
|---|---|---|---|---|---|
| P1 | `scripts/model.py:40`; `scripts/bid_value.py:42`; `scripts/trades.py:63`; `scripts/coming.py:47`; `scripts/team_weight.py:25` | const | `PLAYOFF_WEEKS = (15, 16, 17)`, five copies | One function from `playoff_week_start`, `playoff_teams`, `playoff_round_type` | M |
| P2 | `scripts/model.py:938`; `scripts/bid_value.py:138`; `scripts/coming.py:281`, `:300`; `scripts/returns.py:47`, `:1008`; `scripts/sched_view.py:109`, `:114`; `scripts/team_weight.py:55`, `:101`; `scripts/trade_tools.py:107`, `:108`, `:242`; `scripts/trades.py:134`, `:1035`; `scripts/waivers.py:24`, `:3512`, `:3888` | const | Every reader of those five constants | Follow P1 | with P1 |
| P3 | `scripts/model.py:39`; `scripts/bid_value.py:44`; `scripts/future.py:41`; `scripts/team_weight.py:26`; `scripts/trades.py:65`; `scripts/go_for_it.py:77`; `scripts/bracket.py:128`; `scripts/returns.py:867`, `:917`; `scripts/league_backtest.py:48`; `scripts/trades_fit.py:44`, `:165` | const | Last fantasy week 17 (`LAST_REG_WEEK`, `LAST_WEEK`, `last=17`, `range(..., 18)`) | Use `waivers.last_week` (`scripts/waivers.py:3308`), which already derives it | M |
| P4 | `scripts/bracket.py:39`; `scripts/bracket_odds.py:209`; `scripts/build_board.py:298`; `scripts/draft_board.py:435`; `scripts/league_sim.py:500`, `:501`, `:815`, `:891`, `:907`, `:938`; `scripts/sim.py:1109`; `scripts/stakes.py:197`, `:269`; `scripts/trades.py:780`, `:848`, `:1262` | live | Read from Sleeper with a bare default `or 15` / `or 6` (16 hits) | One helper; the default never fires on a real league | S |
| P5 | `scripts/league_sim.py:502`; `scripts/bracket_odds.py:210`; `scripts/bracket.py:45` | live | Reseeding is read. Only one week a round is supported (`playoff_round_type` 0) | Two-week rounds: documented as unsupported, or built | M |
| P6 | `scripts/trades.py:1271`; `index.html:816`, `:1641`, `:2331`, `:2337`, `:4208`; `scripts/model.py:1572`; `.github/workflows/train_blend.yml:11` | text | "Weeks 15-17", "to Week 17", "From Week 15" written out | Words from the board's own weeks | S |
| P7 | `tests/` | text | `playoff_week_start` 15: 25 hits in 14 files | Add a fixture with start 14 and 4 teams | S |

### 1.10 Toilet bowl

| # | Where | Class | Today | A template needs | Size |
|---|---|---|---|---|---|
| B1 | `scripts/bracket.py:3`; `scripts/draft_board.py:528`; `scripts/bracket_odds.py:335` | live | Both brackets are fetched; the losers bracket is used when Sleeper serves one | Nothing | - |
| B2 | `scripts/league_sim.py:481`, `:588`, `:889`; `scripts/bracket.py:20`, `:145`; `scripts/draft_board.py:241` | const | The losers bracket is always a toilet bowl (lower score advances, its final's loser is last). The league's consolation-or-toilet setting is not read: `grep -nE 'playoff_type' scripts/*.py` = 0 hits | Read the setting; in a consolation league drop last-place odds and `avoid_last` | M |
| B3 | `scripts/draft_board.py:52` | const | "Draft order is the reverse of the final finish": a rule of this league | Config field, or hide the draft-order line | S |
| B4 | `scripts/league_sim.py:748`; `index.html:1648`, `:1669` | text | "the toilet bowl" in page words | Follow B2 | S |

### 1.11 Keepers

Sleeper does not publish these rules; they are this league's house rules. `grep -nE 'max_keepers' scripts/*.py` = 0 hits.

| # | Where | Class | Today | A template needs | Size |
|---|---|---|---|---|---|
| K1 | `scripts/keepers.py:42`, `:44`, `:45`, `:46`, `:49`, `:54` | const | Never K or DEF; undrafted costs round 7; cost one round earlier; two seasons in a row; first-rounders barred; rule text | A `keepers` block in config: on/off, count, cost rule, undrafted round, max seasons, first-round bar, start season | L |
| K2 | `scripts/keepers.py:10`; CLAUDE.md League | text | "from 2027" | Config start season | with K1 |
| K3 | `index.html:2625`, `:3156`, `:3173`, `:4211`; `scripts/keepers.py:383` | text | "best two", "kept two seasons in a row"; the count of two has no named constant (not located as one) | Count from config | with K1 |
| K4 | `scripts/keepers_fit.py:39`, `:176`, `:394`, `:405`; `data/keepers_params.json`; `data/keepers_carry_params.json` | const | Pick-value curve from this league's 2023-25 drafts, 12 teams | Default curve by team count; refit optional | M, model run |
| K5 | `scripts/keepers.py:787`; `index.html:2616`; Keepers view, Waivers keeper mark, Trades keeper value, drop cost, bids | const | Keeper value feeds drops, bids and trades on every board | With keepers off: value 0 everywhere, the view and marks hidden | M |

### 1.12 The owner concept

| # | Where | Class | Today | A template needs | Size |
|---|---|---|---|---|---|
| OW1 | `scripts/league_boards.py:38`, `:39`, `:41`, `:50` | const | Other teams: 900 s budget (600 in CI), 0 s on team-news builds, 8 s trade search | See 1.12b; budgets become config or go | M |
| OW2 | `scripts/league_boards.py:74`, `:154`, `:188`, `:219`, `:239` | const | Other boards are built after the owner's, never fail the build, keep their last good board; `teams.json` carries `owner_roster_id` | "Owner" becomes "the copy's main team"; the mechanism stays | S |
| OW3 | `scripts/build_board.py:453`, `:461`, `:475`, `:480`, `:483`, `:490`, `:519` | const | Owner's board first and complete; `data/board.json` is the owner's | Nothing; a copy's owner is whoever set `roster_id` | - |
| OW4 | `scripts/model.py:165`, `:2465`, `:2533`; `scripts/draft_board.py:565`; `scripts/wrap.py:693`; `scripts/wrap_live.py:810`; `scripts/season_guard.py:437` | const | `Inputs.primary` gates owner-only parts | See 1.12b | S |
| OW5 | `scripts/ledger.py:113`, `:177`; `scripts/ledger_wide.py:184` | const | The ledger grades the owner's board; other teams' players go under "league" | Nothing | - |
| OW6 | `index.html:881`, `:893`, `:895`, `:897`, `:919`, `:957`, `:1001`, `:1004`, `:1111` | const | Picker, remembered team, owner's link never shows the picker, 30-hour and 8-hour notices | See 1.12b | S |
| OW7 | `.github/workflows/board.yml:199`, `:431`, `:440` | infra | Other teams only on the 04:10 UTC (06:10 SAST) build, Wednesday 16:10 UTC (18:10 SAST), merges to main, or a manual run | See 1.12b and 1.16 | S |

### 1.12b What the owner's board has that another team's lacks (feeds "same look, same schedule")

| # | Difference | Where | Owner | Other team | To make them the same |
|---|---|---|---|---|---|
| D1 | How often rebuilt | `.github/workflows/board.yml:440` | Every build: 19 regular a week, team-news and final-whistle builds | 8 a week: daily 06:10 SAST and Wednesday 18:10 SAST, plus merges | Budget on every regular build. Cost below |
| D2 | Team-news builds | `scripts/league_boards.py:39` | Yes | No (budget 0) | Fast path for 11 more boards before kickoff; unmeasured |
| D3 | Time limit | `scripts/league_boards.py:38`, `:178`; `.github/workflows/board.yml:440` | None | 600 s shared in CI; over it the board is skipped and marked stale | Keep as a safety net |
| D4 | Trade search | `scripts/league_boards.py:41`; `scripts/trade_tools.py:51` | 25 s | 8 s: can find fewer fair trades | Same 25 s: up to +3 min a build for 11 teams |
| D5 | Trade-chart history | `scripts/model.py:2533` | Written | Not written (it is league-wide, so no page gap) | Nothing |
| D6 | Season-guard line | `scripts/build_board.py:475`, `:480`; `scripts/wrap.py:703` | Shown | Removed | Owner's call: it is a model notice, not team advice |
| D7 | Wrap | `scripts/wrap.py:706`; `scripts/league_boards.py:170` | Full | Own review from `by_roster`; from an older cache only the league parts (no lineup, players, scenarios); none when the budget is 0 | Always build `by_roster` |
| D8 | Wrap pre-game matchup | `scripts/wrap_live.py:810` | Kept | None | Keep one per roster |
| D9 | Goals | `scripts/model.py:2490` | His own | The owner's | Row G2 |
| D10 | Old-board notice | `index.html:895`, `:1111`, `:1119` | Over 8 hours: "Built Nh ago: the update may have failed" | Over 30 hours: "This board is N days old ... Check Sleeper before you lock" | One threshold once the schedule is the same |
| D11 | Page words | `index.html:897`, `:957` | - | "Other teams are updated once a day, after the owner's."; "Boards for other teams can be a few hours older than the owner's." | Remove once true |
| D12 | Link | `index.html:1001`, `:1004` | Plain link, `data/board.json` | `?team=<id>`, `data/boards/<id>.json` plus `data/teams.json` | Keep: a copy's own owner gets the plain link |
| D13 | Warnings | `scripts/league_boards.py:82` | All | The shared ones only | Nothing |
| D14 | ADP record, ledger grading | `scripts/draft_board.py:565`; `scripts/ledger.py:113` | Yes | No (no page effect) | Nothing |

Cost of the same schedule, from the workflow's own measured figures (`.github/workflows/board.yml:94`: about 3.5 minutes locally for 11 teams, "at most ~10 more minutes" in CI): 19 regular builds a week instead of 8 is 11 more a week, about 48 a month, so about 170 to 480 more Actions minutes a month on top of today's ~345. Team-news builds are not in that figure: the fast path for 11 more boards has never been timed. `.github/workflows/board.yml:9` budgets 2,000 minutes for a private repo; `.github/workflows/board.yml:92` says the repo is public and minutes are free. The two lines disagree (see I4).

### 1.13 GitHub Pages URL and repo name

| # | Where | Class | Today | A template needs | Size |
|---|---|---|---|---|---|
| U1 | `scripts/ci_gate.py:92` | const | `SITE_BOARD` = the owner's Pages URL; the gate reads the deployed board from it | Build it from `GITHUB_REPOSITORY`, as `scripts/ci_gate.py:379` and `:396` already do | S |
| U2 | CLAUDE.md "Live site" line | text | The only other place the URL is written. `index.html`, workflows, tests: 0 hits | A copy's own docs | S |
| U3 | `index.html:8`, `:712`, `:1103` | text | Page name "NFL Fantasy Nerd"; all data paths are relative | Nothing | - |

### 1.14 Ledger, blend-train, secrets, permissions

| # | Where | Class | Today | A template needs | Size |
|---|---|---|---|---|---|
| I1 | `.github/workflows/board.yml:204`, `:273`, `:479`, `:531`, `:536` | infra | `contents: write` for the ledger push, `pages: write`, `id-token: write`, deploy-pages | A copy must switch Pages to "GitHub Actions" and allow workflow write access: guide steps | S (text) |
| I2 | `.github/workflows/board.yml:421`, `:425`, `:464`, `:468` | infra | The `ledger` branch is created if missing, then pushed every build | Works on a fresh copy | - |
| I3 | `.github/workflows/board.yml:370`, `:375`, `:386`, `:403` | infra | `blend-train` exports are taken when the branch exists; else `data/models` as checked out | Works on a fresh copy, with this league's models | - |
| I4 | `.github/workflows/board.yml:9`, `:92` | infra | The ledger holds weights and factor tables (owner, 5 Dec 2026: private). It is a branch of the same repo, so it is only as private as the repo. Line 9 says private, line 92 says public | A public copy publishes its ledger. Template: ledger in a private repo, or off by default. Owner question | M |
| I5 | `.github/workflows/train_blend.yml:17`, `:20`, `:23`, `:37`, `:50`, `:66`, `:68`, `:167` | infra | Weekly training: needs a seeded `blend-train` branch and the `ledger` branch, else it stops; commits as "board-bot" | A copy starts with training off, or a seeding step | M |
| I6 | none found: `grep -nE 'secrets\.' .github/workflows/*.yml` = 0 hits; `.github/workflows/board.yml:261`; `scripts/ci_gate.py:388` | infra | No secrets. Only the built-in `github.token` | Nothing | - |
| I7 | `scripts/ci_gate.py:98`; `scripts/ecr_hist.py:3` | infra | Expert ranks come from DynastyProcess's public archive of FantasyPros scrapes | Terms and load with many copies: section 7 | - |
| I8 | `.github/workflows/board.yml:496` | infra | Build state is kept in the Actions cache | Works per copy | - |

### 1.15 Time zone and cron schedule

| # | Where | Class | Today | A template needs | Size |
|---|---|---|---|---|---|
| Z1 | `scripts/sources.py:28`, `:265`; `scripts/suggestions.py:61`, `:140`; `index.html:758` | const | Africa/Johannesburg, three copies | One config field `timezone` with its label; or the page shows every time in the viewer's zone, as `index.html:1017` does for "Updated" | M |
| Z2 | `scripts/blend_live.py:925`, `:932`, `:1361`; `scripts/model.py:1563`, `:3032`; `scripts/suggestions.py:144`, `:1167`, `:1169`, `:1259`, `:1260`; `scripts/trades.py:1800`, `:1801`; `scripts/waivers.py:207`; `scripts/wrap_live.py:24`, `:438`; `index.html:1884`, `:1914`, `:2613`, `:2732`, `:2803`, `:2804`, `:3331`, `:4116` | text | The word "SAST" in page text, and board fields named `*_sast` | Follow Z1 | with Z1 |
| Z3 | `.github/workflows/board.yml:100` to `:104`; `.github/workflows/board.yml:6`, `:10` | infra | Regular builds are timed after this league's 07:00 Pacific waiver run (16:10 UTC, 18:10 SAST) | A league with other waiver days or hours needs other times | S |
| Z4 | `.github/workflows/board.yml:105` to `:111`, `:123` to `:144`, `:152` to `:156`, `:164` to `:167`, `:171` to `:183` | infra | Team-news, final-whistle and new-ranks crons follow the NFL week, split by month for US daylight time | Same for every league; kept | - |
| Z5 | `.github/workflows/board.yml:112` to `:121`, `:145` to `:149`, `:157` to `:160`, `:168` to `:170` | infra | Dated one-offs for 2026: 19 and 20 Dec, 25, 26 and 27 Dec, 3 Jan | Wrong next season. A yearly generator from the NFL schedule, run in August | M |
| Z6 | `.github/workflows/train_blend.yml:11`, `:17`, `:20` | infra | Tuesday 13:17 UTC (15:17 SAST), Wednesday catch-up, September to December | Same for every league | - |
| Z7 | `scripts/ci_gate.py:60` | infra | The gate decides from the cron string that fired | Nothing | - |
| Z8 | `tests/` | text | SAST or Johannesburg: 28 hits in 7 files | Follow Z1 | S |

### 1.16 Actions-minutes budget

| # | Where | Class | Today | A template needs | Size |
|---|---|---|---|---|---|
| A1 | `.github/workflows/board.yml:9`, `:36`, `:38`, `:92`, `:94`, `:95`; CLAUDE.md "Schedule" and "Weekly blend training" | text | ~1,080 minutes a month for the owner, ~345 for other teams, ~175 for training: ~1,650 of 2,000 | Each copy pays its own. Public repo: free. Private: this schedule nearly fills the free 2,000 | S (text) |
| A2 | `tests/test_ci_gate.py:989` | const | A test holds new crons inside the minutes | Keep | - |
| A3 | `.github/workflows/train_blend.yml:50` | infra | Training job limit 130 minutes | Keep | - |

### 1.17 Other ties found on the way

| # | Where | Class | Today | A template needs | Size |
|---|---|---|---|---|---|
| X1 | CLAUDE.md, `BACKLOG.md`, `reports/`, `reports/owner_decisions.jsonl`, `.claude/rules/` | text | The owner's rules, decisions and research | A copy keeps them as history or starts clean; not needed to run | S |
| X2 | `scripts/calibrate.py:44` | const | `LAST_WEEK = {2026: 12}`: a season constant, not a league one | Yearly step | S |
| X3 | Sleeper AutoSubs: `scripts/model.py:3001`, `:3011` | live | `max_subs`, `sub_start_time_eligibility` | Nothing | - |
| X4 | Trades: `scripts/trades.py:651`, `:772` | live | `trade_review_days`, `trade_deadline` | Nothing | - |

## 1b. Completeness check

File set (134 files): `scripts/*.py` without `research_*` and `*_eval.py` (and so without `scripts/dev/`), `index.html`, `.github/workflows/*.yml`, `config.json`.

```
cd /home/user/nfl_fantasy/.claude/worktrees/template
FILES=$(ls scripts/*.py | grep -vE '/research_|_eval\.py$'; echo index.html; ls .github/workflows/*.yml; echo config.json)
grep -nE '1313900125680054272' $FILES | wc -l      # 1
grep -nE 'louis-swanepoel' $FILES | wc -l          # 1
grep -nE 'Questionable at Best' $FILES | wc -l     # 1
grep -nE 'Johannesburg|SAST' $FILES | wc -l        # 31
grep -nE 'PLAYOFF_WEEKS' $FILES | wc -l            # 26
grep -nE '\bor (15|6|17)\b' $FILES | wc -l         # 16
```

| Pattern | Hits | By file (hits) | Covered by |
|---|---|---|---|
| `1313900125680054272` | 1 | config.json (1) | L1 |
| `louis-swanepoel` | 1 | scripts/ci_gate.py (1) | U1 |
| `Questionable at Best` | 1 | scripts/backtest.py (1) | O3 |
| `Johannesburg\|SAST` | 31 | scripts/sources.py (2) | Z1 |
| | | scripts/suggestions.py (6) | Z1 (2), Z2 (4) |
| | | index.html (10) | Z1 (lines 758, 1017), Z2 (8) |
| | | scripts/blend_live.py (3), scripts/model.py (2), scripts/trades.py (2), scripts/wrap_live.py (2) | Z2 |
| | | scripts/waivers.py (1, line 244) | W5 |
| | | .github/workflows/board.yml (2, lines 6 and 10) | W5, Z3 |
| | | .github/workflows/train_blend.yml (1, line 11) | P6, Z6 |
| `PLAYOFF_WEEKS` | 26 | scripts/bid_value.py (2), scripts/coming.py (3), scripts/model.py (4), scripts/team_weight.py (3), scripts/trades.py (4) | P1 (definitions), P2 (uses); trades.py:1271 also P6 |
| | | scripts/returns.py (2), scripts/sched_view.py (2), scripts/trade_tools.py (3), scripts/waivers.py (3) | P2 |
| `\bor (15\|6\|17)\b` | 16 | scripts/bracket.py (1), scripts/bracket_odds.py (1), scripts/build_board.py (1), scripts/draft_board.py (1), scripts/league_sim.py (6), scripts/sim.py (1), scripts/stakes.py (2), scripts/trades.py (3) | P4 (all 16 lines listed) |

Uncovered hits: **0**. No hit for `or 17` exists (the 17 is a named constant: row P3).

Three ties the spec's patterns miss, found by other searches and given rows:
- Past seasons' league ids: `grep -nE '"[0-9]{17,19}"' $FILES` = 2 hits (row L4).
- Sleeper settings never read: `waiver_type` 0 hits (W3), `playoff_type` 0 hits (B2), `max_keepers` 0 hits (1.11).
- Last week 17 and 12-team frames (P3, N2): found with `grep -nE 'LAST_WEEK\s*=|LAST_REG_WEEK\s*=|range\([^)]*18\)|12 teams|12-team|/ 12\b'`.

Diagnostic, rows per class (96 rows: 82 in the main tables, 14 in 1.12b, which are not classed):

| Class | Rows |
|---|---|
| live (already read from Sleeper) | 11 |
| config (`config.json` field) | 9 |
| const (hard-coded or fitted) | 28 |
| text only | 18 |
| infra | 16 |

Spot check of `file:line` (22 rows, each line printed with `sed -n 'Np' file` and matching the row): L1, L4 (both files), O3, G1 (stakes.py:103), G2, N2 (play_calib.py:42, trades_fit.py:38, league_backtest.py:154), S2 (own_model.py:441), S5 (draft_board.py:43), R1 (lineup.py:52), W2 (waivers.py:184), W5 (suggestions.py:1164, index.html:2805, bid_value.py:27), P1 (all five), P3 (model.py:39, bid_value.py:44, trades.py:65, returns.py:867, bracket.py:128), B2 (league_sim.py:481, :889), K1 (keepers.py:44, :46), OW1 (league_boards.py:38), OW2 (league_boards.py:239), OW6 (index.html:895, :957), OW7 (board.yml:440), U1, I4 (board.yml:9, :92), I5 (train_blend.yml:17, :37), Z1 (index.html:758), M1 (league_sim.py:499), G3 (trades.py:1124), X2. A script also checked that all 375 `file:line` references in the tables name an existing file and a line inside it.

Could not locate or did not check:
- The keeper count of two as a named constant (row K3): the code takes "the best two" without one.
- Whether the "median games included" note (M2) is already hidden when the league has no median game.
- The exact name and values of Sleeper's consolation-or-toilet setting (B2): no Sleeper call was made for it.
- The repo's real visibility (I4): the workflow comments disagree; it was not queried.

The five ties that will cost most:
1. **Scoring in the fitted models** (S2, S3, S4): blend exports, training rows and two feature formulas assume full PPR. L, model runs.
2. **Keepers** (K1 to K5): house rules in code, value wired into drops, bids and trades. L.
3. **Playoff weeks and last week** (P1 to P3): five copies of (15, 16, 17), about 30 readers, last week 17 in 12 places. M, wide.
4. **Tables fitted on this league's history** (L6, N2, K4): odds, bids, pick values, 12-team frames. L, model runs.
5. **Crons and time zone** (Z1, Z2, Z5): SAST in about 30 places; dated 2026 one-off crons need a yearly generator. M.

## 2. Design

Evidence words: **read** = a `file:line` or a file key I read; **ran** = a read-only probe run from the scratchpad (no board build; no Sleeper call), or one `gh api` read of this repo's own settings. **assumed** = GitHub's rules as I know them, not fetched this round; verify before the guide is final.

### 2.1 Setup path

| | "Use this template" (recommended) | Fork (rejected) |
|---|---|---|
| History | Fresh, one commit | All of this repo's history: owner quotes, reports, decisions |
| Branches | Default branch only, unless "Include all branches" is ticked (assumed) | Can bring `ledger` and `blend-train`: this league's predictions and stores (assumed) |
| Visibility | The copier chooses private or public | A fork of a public repo is public (assumed) |
| Actions | On from the start (assumed) | Workflows and crons stay off until the copier turns them on (assumed) |
| Upstream fixes | Not automatic: needs a documented update step (work item, M) | One click ("Sync fork") |

Recommended: **a separate, clean, public template repo**, copied with "Use this template". This repo itself must not be the template: it holds this league's `config.json`, boards, `ledger` branch and reports with owner quotes (2.5).
Rejected: the fork. Its one gain is easy updates; it costs the private history, a public-only copy, and crons that are off by default. Also rejected: one hosted build for many leagues (one repo's minutes, every league's ledger in one place, against "each copy pays its own").

What a copy holds on day one:

| Item | In the template | Note |
|---|---|---|
| `scripts/`, `tests/`, `index.html`, `.github/workflows/` | Yes | As on main, after the work list's fixes |
| `config.json` | Yes, as an example with no league in it | Fields below |
| `data/models/blend_<pos>/` | Yes | Full-PPR fits; refused in a new season until the copy trains (2.3) |
| `data/training/` packs | Yes | Full-PPR `actual` and point features (2.3) |
| `data/*.json` switches and tables | Yes | Switches as on main; tables are this league's fits, shipped as defaults (2.3) |
| `data/board.json`, `data/boards/`, `data/teams.json`, `data/trade_values_history.json` | No | Built by the copy's first run |
| `ledger`, `blend-train` branches | No | Made by the copy (row I2; 2.3) |
| CLAUDE.md, `BACKLOG.md`, `reports/`, `.claude/` | No, or a short neutral README | Owner's rules and quotes (row X1) |

Proposed `config.json` (only `league_id` is required):

| Field | Required | Default | Replaces |
|---|---|---|---|
| `league_id` | Yes | - | L1 |
| `roster_id` | No | None: the page opens on the team picker and no board is "the owner's" | O1, OW2, OW3 |
| `goals` | No | 1.0 / 1.0 / 0.5; `avoid_last` 0 when there is no toilet bowl | G1, B2 |
| `goals_by_roster` | No | Every other team reads the defaults, not the owner's | G2, D9 |
| `timezone` | No | The viewer's own zone on the page; UTC in build text | Z1, Z2 |
| `keepers` | No | Off unless Sleeper's `settings.type` says keeper; then a rules block (count, cost rule, undrafted round, max seasons, first-round bar, start season) | K1 to K5 |
| `schedule` | No | `all_teams` (every team on every regular build) or `owner_first` (today's) | OW1, OW7, D1, D2 |
| `ledger` | No | `off` in a new copy; `branch` to record and grade | I2, I4 |

### 2.2 The owner in a copy, and what "same look, same schedule" costs

Binding: "I am the one paying and the main user" (owner, 30 Nov 2026, CLAUDE.md Build and deploy): in this repo the owner's board stays first. "Same look, same schedule (Recommended)" (owner, 29 Dec 2026, coordinator session; not yet a line in `reports/owner_decisions.jsonl`) is costed here, not built.

| Option | What it means | Cost |
|---|---|---|
| A. Owner = `roster_id` (recommended) | As today: his board is built first and whole; the other teams follow on the same builds and never fail the build | The minutes below. When time runs out the owner still gets his board |
| B. No owner (no `roster_id`) | Picker first; all boards equal, best effort | Same minutes. No board is protected: one slow team can leave another stale. Team-news builds have no "one board must make kickoff" |

Minutes a month, from the workflow's own figures (read: `.github/workflows/board.yml:17` to `:19`, `:36` to `:40`, `:92` to `:97`; `scripts/league_boards.py:38` to `:41`). Other teams cost 3.5 minutes a build (measured locally for 11 teams) to 10 (the 600 s CI limit, `.github/workflows/board.yml:440`).

| Part | Builds | Today | Same schedule (estimate) |
|---|---|---|---|
| Owner: regular, team-news, gate stops | 19 regular a week + 5 windows | ~1,080 | ~1,080 |
| Other teams, regular builds | 8 a week today, 19 a week | up to ~345 | ~290 to ~820 |
| Other teams, team-news builds | 0 today, 5 windows a week | 0 | ~75 to ~215, never timed |
| Other teams, final-whistle builds | 0 today, about 18 a month | 0 | ~60 to ~180, never timed |
| Final-whistle builds, owner | | ~150 | ~150 |
| New-ranks builds | | ~130 | ~130 |
| Weekly training | | ~175 | ~175 |
| **All** | | ~1,740 to ~1,970 (`.github/workflows/board.yml:97`) | **~1,800 to ~2,850** |

- The repo is **public** (ran: `gh api repos/<owner>/<repo>` returned `"visibility":"public"`, `"private":false`). `.github/workflows/board.yml:92` is right, `.github/workflows/board.yml:9` is out of date. Standard runners on a public repo are not billed (assumed, verify), so the 2,000 cap does not bind here today.
- A **private** copy on the free plan would pass 2,000 on the same schedule, so a private copy needs `schedule: owner_first`. It also cannot use GitHub Pages on the free plan (assumed, verify).
- The risk that is not minutes: a team-news build must end before kickoff. The build job takes 4 to 7.5 minutes (`.github/workflows/board.yml:17`); 11 more boards add 3.5 to 10. Time the fast path for 12 boards before turning it on. Until then: owner first, others after, and a board that misses keeps its last good one (today's mechanism, row OW2).
- A public repo's crons stop after 60 days without repo activity (assumed, verify). A copy must be woken each August: a guide step.

### 2.3 Ledger and trained models

Can a copy run with no `ledger` and no `blend-train` on day one? **Yes.**
- `ledger`: the build creates the branch when it is missing (row I2, read).
- `blend-train`: the build takes its exports only when the branch exists, else `data/models` as checked out (row I3, read).
- Shipped exports are stamped season 2026 (read: `data/models/blend_RB/export.json` keys `season: 2026`, `week: 16`). A 2027 build refuses them: "export fitted for season 2026, build is season 2027" (read: `scripts/blend_model.py:558`, `:559`). The loader records `file_mismatch` and that position falls back to own_model with a page warning (read: `scripts/blend_live.py:803` to `:806`; CLAUDE.md "Any doubt falls back to own_model"). So **every copy, this league included, starts each season on own_model** until its training job has run.
- Training does not start by itself: the job stops at once without a seeded `blend-train` (read: `reports/foundation_training_job.md:109`, `:258`). Seeding today is a manual step from a machine with the shared `.cache` (read: same file, `:259` to `:264`). A copy has no such machine: a seeding job is a work item (row I5).
- The RB and TE rank member reads the ledger's scrapes (CLAUDE.md "Training rows read the ledger's rank scrapes"). With the ledger off, the rank member is off and the rank-free blend applies.

Which artefacts carry this league's scoring or shape:

| Artefact | Scoring-dependent? | Evidence | How a copy gets it |
|---|---|---|---|
| nflverse stats, snaps, reports, lines | No | Downloaded raw by each build (CLAUDE.md Data) | Fetched by the copy |
| `data/training/rows_2020` to `rows_2025.json.gz` | **Yes** | read: row keys hold `actual`, `recent`, `xfp`, `sleeper`, `qb_own` in points, no raw stat line; `actual` = `score(st, U.scoring)` (`scripts/matrix.py:1091`); packs are read as they are (`scripts/matrix.py:1459`) | Ships (full PPR). Other scoring: a repack job (`matrix.pack`, `scripts/matrix.py:1489`) or an upstream pack per scoring |
| own_model's fit | **Yes** | read: fitted at build time on those rows' `actual` (`scripts/own_model.py:1977`); RB and WR history in live league points, TE history fixed to nflverse PPR (`scripts/own_model.py:441`, `:493`) | Follows the packs |
| `data/models/blend_RB`, `blend_WR`, `blend_TE` | **Yes** | read: fitted "on graded rows before 2026 week 16" (`export.json` `as_of`); labels are the rows' `actual` (row S3) | Ships; unusable in a new season until refit (above) |
| `blend-train` stores | **Yes** | read: walk-forward files and labels from the same rows (`reports/foundation_training_job.md:258`) | Never copied. Seeded per copy |
| `data/sim_params.json`, `data/range_params.json` | **Yes** | read: spreads around the own_model mean in points (`fitted.projection`); `scripts/sim_fit.py:616` to `:620` reads the league's `scoring_settings` | Ships as a default; refit per scoring |
| `data/keepers_params.json`, `keepers_carry_params.json` | **Yes**, and league shape | read: `replacement` QB 231.6, RB 144.0 in league points (`scripts/keepers_fit.py:305`); pick curve from this league's drafts (row K4) | Ships as a default; off with keepers off |
| `data/returns_params.json` | Partly | read: return chances by status, position, body part; points read on league scoring (`scripts/returns_fit.py:353`) | Ships |
| `data/play_calib.json`, `play_calib_qbk.json` | No scoring; a 12-team frame | read: 0 hits for "scoring" in `scripts/play_calib.py`; row N2 (`scripts/play_calib.py:42`) | Ships |
| `data/league_backtest.json` | League history | read: `seasons: 2023-2025`, this league's results (row L6) | Ships as a default |
| `data/training/ecr_hist.json.gz` | PPR rank lists | row S5 (`scripts/ecr_hist.py:38`, `:41`) | Ships; terms in section 7 |
| `data/training/dyn_ranks`, `player_effect`, `rain_hist` | Not checked | - | Ships |
| `ledger` branch | This league's predictions | row OW5 | Never copied |

### 2.4 Models for a league that is not full PPR

| Option | For | Against |
|---|---|---|
| 1. Ship the PPR fits; warn on the page when `scoring_settings` differ from the fitted ones | Works on day one. Live points are already right (3.1, case 1) | Numbers lean high for catch-heavy players; size not measured |
| 2. Refit in each copy's own Actions | Exact for any scoring | Needs the repack and seeding jobs, numpy stores and a job that already runs to 130 minutes (row A3). Too much for a stranger |
| 3. Upstream publishes packs and exports for full PPR, half PPR and standard | A copy only picks a file | Upstream trains three times a week; odd scoring (TE premium, bonuses) still falls to option 1 |

Recommended for next year: **option 1 on day one, with the warning; option 3 only for a scoring the test below says needs it.** Option 2 stays an opt-in for those who want it.
The test that decides (a later, pre-registered run under the adoption rules; not this round): re-score the 2021-26 rows under half PPR and under standard; compare the PPR-fitted numbers with a refit on that scoring, on miss size (MAE) and pick-right on close pairs, pooled and season by season, with `protocol.verdict` and `protocol.season_check`; the blend refits register 3 seeds. A pooled gain over 2 SE and at least 0.5% of the error means that scoring gets its own pack and exports. Otherwise the PPR fit ships with the warning.

### 2.5 Privacy

| Fact | Evidence | For the template |
|---|---|---|
| This repo is public, so its `ledger` branch (weights, factor tables) is public today | ran: `gh api` visibility; `git ls-remote --heads origin` lists `ledger` and `blend-train`; row I4 | CLAUDE.md calls the ledger private. Owner question 1 |
| A public template publishes the code and the fitted models | The template holds `scripts/` and `data/models/` | "The page never shows the model" still holds through `display.public_board`; the repo is another matter. Owner question 1 |
| Every published board goes through `display.public_board` | CLAUDE.md Build and deploy (owner, 5 Dec 2026) | Unchanged in a copy |
| A copy's `ledger` is a branch of the copy | row I2 | Public copy: public ledger. Default `ledger: off`; a private repo for those who grade |
| League data on the page | Team names, rosters, bids and trades of every member, on a public Pages site | The guide says so before the first build |

Never in the template repo: this league's `ledger` and `blend-train` branches; `config.json` with this league's id and roster; `data/board.json`, `data/boards/`, `data/teams.json`, `data/trade_values_history.json`, `data/ledger_board.json`; `reports/` and `reports/owner_decisions.jsonl` (owner quotes); CLAUDE.md, `BACKLOG.md`, `.claude/`; the Actions cache.

## 3. What breaks in another league

Probes: `/tmp/claude-0/s/411218860976/scratchpad/t2/probe1.py` and `probe2.py`, made-up settings, importing `scripts/` modules read-only. No board was built, so no row shows a whole board; each says what was run.

### 3.1 The cases

| # | Case | What happens today | Evidence | Fix |
|---|---|---|---|---|
| 1 | Half PPR, standard, TE premium | Scored points are right: a 6-catch, 70-yard, 1-TD game reads 19.5 PPR, 16.5 half, 13.5 standard; TE premium 0.5 gives a TE 22.5. But a TE's history stays in PPR points: under standard `own_model._game` returns 19.5 where 13.5 is right. Every past season's `actual` and the blend exports are full PPR. The wrap assumes 1.0 a catch when the setting is missing | **ran**: `model.total_points`, `own_model._game`. **read**: `scripts/own_model.py:441`; `scripts/matrix.py:1091`; `scripts/wrap_live.py:158`; rows S3, S4 | L, model run (2.4) |
| 2 | Superflex or 2 QB | The lineup is right: the second QB takes SUPER_FLEX; two QB slots take two QBs. Replacement QB falls from 15.3 to 10.6 in a made-up pool, so that level follows the slots. Not followed: the QB pickup rule switches itself off; the free-agent check leaves SUPER_FLEX out; bid ladders, trade values and keeper replacement were fitted in a 1-QB league | **ran**: `lineup.best_lineup`, `go_for_it.starter_counts`, `draft_board.replacement_levels`. **read**: `scripts/waivers.py:2406` to `:2408`; `scripts/fa_check.py:78`; `scripts/model.py:2748`; rows K4, L6. Whole board: read only, not run | M, plus model run for the values |
| 3 | No keepers | No off switch. The keepers block is built whenever the league has a draft. A redraft league gets the Keepers view, keeper marks, keeper loss in every drop cost and "a possible keeper is never a drop", all on this league's house rules. Sleeper does send `type` (1 here) and `max_keepers` (2 here); neither is read | **read**: `scripts/model.py:2509`; `scripts/build_board.py:313`; cached league settings (`.cache/sim_league_<id>.json`); 0 hits for `max_keepers` (1.11); row K5. Not run | M for off; L for other rules |
| 4 | 10 teams | League starters scale: RB 20, WR 30, TE 10. Replacement levels rise. The league simulation adds up: playoff chances sum to 4.0, title 1.0, last 1.0. Not scaled: the 12-team frames in fitted tables, the keeper round = (pick - 1) // 12 + 1, "six of twelve" in the bid weights | **ran**: `starter_counts`, `replacement_levels`, `league_sim.simulate` (10 teams, top 4). **read**: row N2; `scripts/bid_value.py:140` | M, refits are model runs |
| 5 | 14 teams | Same as 10: RB 28, WR 42, TE 14; simulation with top 7 sums to 7.0 with one bye. Also: 13 other boards must fit the 600 s limit sized for 11; the "4th-best free agent" floor was chosen in a 12-team league | **ran**: same three. **read**: `scripts/league_boards.py:38`; `scripts/waivers.py:1542` | M |
| 6 | No FAAB (rolling or reverse order) | The waiver type is never read. With a budget of 0 every bid comes back "$0, skip, worth under $1 - no claim", even for a player worth $20, and a skipped bid is no claim. So Best adds would advise no claims at all. Sleeper sends `waiver_type` (2 here, FAAB) | **ran**: `bid_value.suggest_bid` (FAAB 250: bid $10; FAAB 0: skip), `dollars_per_week` = 0. **read**: `scripts/bid_value.py:420`, `:424`; 0 hits for `waiver_type` (row W3); cached league settings | M |
| 7 | Weekly waivers | "Daily" is read, so the page knows. The run day is not read from `waiver_day_of_week`: it is learned from the league's past claims, and reads Wednesday when there are none (a league set to Thursday still read "Wed"). A run hour of 0 reads as 7. The crons are timed for this league's 17:06 SAST run | **ran**: `waivers.timing` with three settings. **read**: `scripts/waivers.py:182`, `:184`; 0 hits for `waiver_day_of_week`; row Z3 | S to M |
| 8 | No median game | Works. Standings count 120 games instead of 240 after 10 weeks of 12 teams; the odds still add up. The League note's "median games included" is text (row M2; not checked whether it is hidden) | **ran**: `league_sim.simulate` with `league_average_match` 0 and 1. **read**: `scripts/league_sim.py:499`; `index.html:3280` | S (text) |
| 9 | Other playoff weeks or teams | The simulation is right for top 4 from Week 14, top 8, and a Week 16 start. `waivers.last_week` is right (start 14, 4 teams: 15). The rest is fixed: `PLAYOFF_WEEKS` is (15, 16, 17) in five modules and the last week is 17. In a Week 14-15 playoff, bid weights give the real playoff Week 14 a plain 1.0 and run on to Week 17; the 1.5x lands on the wrong weeks. Two-week rounds: no bracket at all (`round_of` returns None) | **ran**: `league_sim.simulate` (4 shapes), `waivers.last_week`, `bid_value.week_weights`, `bracket.round_of`; the constants printed. **read**: rows P1 to P3, P5; `scripts/bracket.py:128` | M |
| 10 | No K or no DEF slot | The lineup is right, and a position with no slot gets no value over replacement. But the Waivers tab builds its kicker and defence blocks and plans K/DEF claims without asking whether the slot exists | **ran**: `lineup.best_lineup`, `replacement_levels` (no K/DEF). **read**: `scripts/waivers.py:4196`, `:4197`, `:2660`; no slot check found by grep. Waivers: read only, not run | S to M |
| 11 | No AutoSubs | Handled. `max_subs` 0 or missing gives 0 auto-subs and the manual late-swap plan runs | **ran**: `model.auto_subs_allowed`. **read**: `scripts/model.py:3577`, `:3659` | None; one fixture test (S) |

Ran: 10 of 11 rows hold at least one probe. Not run in any row: a whole board for a made-up league (it needs live Sleeper data for that league).

### 3.2 Ties found in this task that section 1 has no row for

Not added to section 1's tables, so its counts stand; task 3 should carry them into the work list.
- `waiver_day_of_week` is never read (0 hits in `scripts/*.py`); belongs with row W2.
- `daily_waivers_hour` 0 reads as 7 (`scripts/waivers.py:184`, `or 7`); belongs with row W2.
- Sleeper's league `type` (redraft, keeper, dynasty) is never read as a keepers switch; belongs with row K5.
- The repo's visibility is now known: public. It closes the open point under 1b and settles row I4's two comments.
- Exports are refused in a new season (`scripts/blend_model.py:558`): a yearly step for this league too, beside row X2.

### 3.3 The five worst breaks

1. **Scoring** (case 1): the fitted models are full PPR. L, model run.
2. **No FAAB** (case 6): every claim is skipped. M.
3. **No keepers** (case 3): house rules reach drops, bids and trades with no off switch. M.
4. **Playoff weeks** (case 9): bids and waiver ranks weigh the wrong weeks. M.
5. **Superflex** (case 2): the lineup is right, QB values are not. M plus a model run.

### 3.4 Questions for the owner (from this task)

1. **The repo is public, so the ledger with its weights can be read by anyone today, and a public template shows the code and fitted models too.** Recommended: accept it for the template (it must be public to be free), keep the page rule as it is, and decide separately whether your own ledger moves to a private repo.
2. **Who comes first in a copy?** Recommended: whoever sets `roster_id` stays first, as you are here; all teams are rebuilt on every regular build; team-news builds for all teams only after the 12-board fast path is timed.
3. **Leagues that are not full PPR.** Recommended: next year they get the PPR-fitted models with a plain warning, and we test whether half PPR and standard need their own fit.
4. **Keepers in the template.** Recommended: off unless Sleeper says it is a keeper league; then your rules are the default and a config block changes them.

## 4. Setup guide (draft)

For a stranger with a GitHub account and a Sleeper league. "Item N" is a row of section 5. Evidence: **read** = the row or `file:line` named; **assumed** = GitHub's or Sleeper's menus and rules as known, not fetched this round. No step was run in a second league: none exists yet (item 1).

| # | Step | State |
|---|---|---|
| 1 | Check the league fits: QB, RB, WR, TE, K and DEF slots only (no IDP), one-week playoff rounds. Full PPR with FAAB and a toilet bowl is what the numbers were fitted on; section 3 says what is off for other shapes. | Needs work (items 11 to 20) for any other shape |
| 2 | On the template repo press "Use this template" and make the copy **public**. Public is what keeps Actions minutes and Pages free (assumed). | Needs work (item 8): no template repo exists |
| 3 | Find the league id: it is the long number in the league's Sleeper web address. | Works today |
| 4 | Find your roster id: run the roster helper, which lists each team name with its id. | Needs work (item 2). Today: read `https://api.sleeper.app/v1/league/<id>/rosters` and `/users` by hand |
| 5 | Edit `config.json`: set `league_id` and `roster_id`; leave `goals` unless last place matters more or less to you. | Works today for these three (rows L1, O1, G1); the optional fields of 2.1 are item 2 |
| 6 | In the repo's Settings: Actions, General, "Read and write permissions" for workflows; Pages, Source "GitHub Actions". | Works today (row I1; menu names assumed) |
| 7 | Seed no branch. The first build makes `ledger` itself, and without `blend-train` it uses the models that came with the copy. | Works today (rows I2, I3, read). `ledger: off` as the default is item 7 |
| 8 | Run the first build by hand: Actions, "Build board and deploy Pages", Run workflow, tick "others", leave "fast" and "fallback" off. Allow about 8 to 18 minutes (4 to 7.5 for the build job, 3.5 to 10 for the other teams). | Works today in this league. Never run in another: item 1 |
| 9 | Open `https://<your user>.github.io/<repo name>/`. It opens on your team; add `?pick` to choose another, and each league mate uses `?team=<roster id>`. | Works today (rows D12, OW6) |
| 10 | Read the warnings at the top. "export fitted for season ..." means that position runs on the base model until training has run; a named section was left out and the rest stands; "This board is N days old" means a build was missed, so check Sleeper before you lock. | Works today (2.3; CLAUDE.md Build and deploy) |
| 11 | Leave weekly training off. To turn it on, run the seeding job once; it then runs Tuesdays 15:17 SAST, September to December. | Needs work (item 7): seeding is a manual step on the owner's machine today |
| 12 | Minutes: a public copy is not billed (assumed). A private copy must set `schedule: owner_first` (about 1,650 of 2,000 a month) and has no free Pages (assumed). | Needs work (items 6, 9): the field does not exist; today's schedule is `owner_first` |
| 13 | Each August: push any commit (a public repo's crons stop after 60 idle days, assumed), then run the schedule generator for the new NFL season. | Needs work (item 6): the 2026 one-off crons are written by hand (row Z5) |
| 14 | Season roll-over needs one edit a year. When Sleeper marks the league complete the board goes to off-season mode by itself; when the page says "set config.json's league_id to <new id>", make that edit. | Works today (read: `scripts/season_state.py:30`, `:42`; `scripts/build_board.py:62`). The new league is found through `previous_league_id` among the `roster_id` owner's leagues (`scripts/keepers.py:1091`) |
| 15 | Updates: add the template repo as a second remote, merge its `main`, keep your own `config.json`. The tests run before every deploy, so a bad merge does not reach the page. | Needs work (item 8): no documented update step; a template copy has no "Sync" button |

Works today: 8 of 15 (steps 3, 5, 6, 7, 8, 9, 10, 14); step 8 is proven only in this league. Needs work: 7 (steps 1, 2, 4, 11, 12, 13, 15).

## 5. Order of work for the off-season

**Round 2 should be items 1 to 3:** the shared second-league fixtures with a whole-board offline build, one config loader, and one module that reads the league's shape from Sleeper. That is the smallest slice that makes a second league build at all and shows, by test, every place it is still wrong. It changes no number on this league's boards (the acceptance test is a text diff of all 12 boards: 0 lines).

**One shared fixture set** (item 1, used by every later test): `tests/fixtures/league_b/`, a made-up 10-team, half-PPR, superflex, no-keeper (`type` 0), weekly-waiver, no-median league, playoffs top 4 from Week 14. Small switches on the same set: no FAAB (`waiver_budget` 0, rolling type), no K slot, no DEF slot, 14 teams, AutoSubs off, two-week rounds. Offline, synthetic players only; this league's fixtures stay as the control.

Size: S hours, M about a day, L days. Reviewer follows CLAUDE.md: a page-only change is reviewed by the chief of staff; decision logic and model get an independent reviewer. "Rows" are section 1's; "3.1-n" is a case of section 3.1; "3.2" its extra ties. How common a league shape is, in group C, is my judgment: no usage data was read.

### A. What every copy needs

| # | What | Rows closed | Size | Kind | Reviewer | Test that proves it |
|---|---|---|---|---|---|---|
| 1 | Fixture set `league_b` and an offline whole-board build on it. The build must end with a board, or name the failing section; every failure found becomes a line in this table | N4, P7; the gap "no whole board for a made-up league" (3.1) | M | build/CI (tests) | Independent (it becomes the gate for all decision logic below) | `league_b` builds offline with numpy hidden; deliberately breaking the fixture's scoring fails a test; this league's 12 boards unchanged |
| 2 | One config loader used by all 13 readers; example `config.json` with only `league_id` required; `roster_id` optional (picker first); default goals for other teams; a roster-id helper | L1 to L3, O1, G1 to G3, D9 | M | config, decision logic (other teams' stakes move off the owner's goals) | Independent | A config with only `league_id` builds `league_b`; another team's stakes read the defaults, not the owner's; grep finds one `open("config.json")` |
| 3 | One `league_shape` module read live from Sleeper: playoff weeks and teams, last week, round type, waiver type, day and hour, league type, consolation or toilet, which slots exist. The five `PLAYOFF_WEEKS`, the twelve "17"s and the sixteen bare defaults read it | P1 to P5, W3, B2, 3.2 (waiver day, hour 0, league type) | M | decision logic | Independent | `league_b` (Week 14, top 4): bid weights put 1.5x on Weeks 14 and 15 and nothing after; this league: boards unchanged; grep finds one definition of the playoff weeks |
| 4 | Owner strings out of code: Pages URL from `GITHUB_REPOSITORY`, team name from Sleeper, past league ids by walking `previous_league_id` | U1, O3, L4 | S | build/CI | Chief of staff | The completeness greps of 1b return 0 hits outside `config.json` |
| 5 | Time zone: one `timezone` field; page times in the viewer's zone; board fields lose `_sast` | Z1, Z2, Z8 | M | page, words | Chief of staff (words and display only) | `league_b` with `timezone` unset: 0 hits for "SAST" in the board and page; this league: same words as today |
| 6 | Schedule: a yearly generator writes the dated crons from the NFL schedule; regular builds follow the league's waiver run; a `schedule` field (`all_teams` or `owner_first`); the season constants | Z3, Z5, X2, A1, A2 | M | build/CI | Independent (a wrong cron misses a kickoff) | Generator on the 2026 schedule reproduces today's `board.yml` crons; `tests/test_ci_gate.py` holds each profile inside its minutes |
| 7 | Ledger and training in a copy: `ledger` off, branch or private repo; a seeding job that runs in Actions; the yearly "start on the base model" state said plainly | I2, I4, I5, 3.2 (exports refused in a new season) | M | build/CI | Independent (privacy) | With `ledger: off` no push step runs and the rank member is off; the seeding job on an empty repo ends with a `blend-train` the live loader accepts |
| 8 | Cut the template repo: a script that writes the clean tree (the "never in the template" list of 2.5), a README that is section 4, the update step | X1, U2, I1 | M | build/CI | Independent (privacy: nothing of this league may leak) | The cut tree has 0 hits for this league's id, team name, repo name and owner quotes; its tests pass with `league_b` as the only league |

### B. Same look, same schedule for the other teams (owner, 29 Dec 2026)

| # | What | Rows closed | Size | Kind | Reviewer | Test that proves it |
|---|---|---|---|---|---|---|
| 9 | Other teams on every regular build, owner still first; same 25 s trade search; a full wrap for every roster; one old-board notice; the two "updated once a day" lines go | OW1, OW7, D1, D3, D4, D7, D8, D10, D11 | M | build/CI, page | Independent for the build order and budget; chief of staff for the page words | Every regular cron string builds all rosters; an owner-board failure still fails the build and another team's does not; smoke test: one stale threshold, no "after the owner's" text; minutes test within the 2.2 estimate |
| 10 | Time the fast path for 12 boards on a real team-news window, then team-news and final-whistle builds for all teams if it ends before kickoff | D2 | S to measure, M to build | build/CI | Independent | Measured minutes for 12 boards in the report; a slow team keeps its last good board and the owner's is on time |

### C. League shapes, most common first

| # | What | Rows closed | Size | Kind | Reviewer | Test that proves it |
|---|---|---|---|---|---|---|
| 11 | Keepers off: no keeper value, view or mark unless Sleeper's league `type` says keeper | K2, K3, K5, 3.1-3 | M | decision logic, page | Independent | `league_b`: no `keepers` key on the board, drop costs carry 0 keeper loss, no Keepers link; this league unchanged |
| 12 | No FAAB: read the waiver type; hide bids, rank adds by points over the drop, say the priority order | W3, 3.1-6 | M | decision logic, page | Independent | `league_b` with the no-FAAB switch: Best adds lists claims with no "$", none skipped for "worth under $1" |
| 13 | Words and readers that follow item 3: playoff weeks, toilet bowl or consolation, median note, draft-order line, waiver words | P6, B3, B4, M2 (read: `index.html:3280` writes "median games included" with no condition), W5 | S | page, words | Chief of staff | `league_b`: 0 hits for "Week 17", "toilet bowl", "median games" and "$250" on the page |
| 14 | Weekly waivers: run day and hour from Sleeper; the regular build after the run | W2, Z3, 3.1-7 | S | decision logic | Independent | `waivers.timing` on a Thursday league with no claims reads Thursday; hour 0 reads 0 |
| 15 | Scoring, day one: a page warning when the league's scoring differs from the fitted one; ADP and rank lists picked by the reception value; the wrap reads the setting | S5, S6, 3.1-1 (wrap default) | S | page, build | Chief of staff | `league_b` shows the warning once; this league shows none |
| 16 | Superflex readers: the QB pickup rule and the free-agent check count SUPER_FLEX | 3.1-2 (non-fitted part) | M | decision logic | Independent | `league_b`: a second QB is a pickup target and a starter; this league unchanged |
| 17 | No K or no DEF slot: the Waivers tab and the plan skip a position with no slot | 3.1-10 | S | decision logic | Independent | `league_b` with the no-K switch: no kicker block, no kicker step in the plan |
| 18 | Team count outside the fits: keeper round from the real team count, other-team time limit scaled, "12 teams" words | N3, OW1, the non-fitted part of N2 | S | decision logic, words | Independent | 10- and 14-team fixtures: pick 11 is round 2 of 10; this league unchanged |
| 19 | Keeper rules as a config block (count, cost, undrafted round, seasons in a row, first-round bar, start season) | K1 | L | decision logic | Independent | A fixture with 3 keepers at draft-round cost passes; this league's block reproduces today's Keepers view exactly |
| 20 | Two-week playoff rounds: say "not supported" on the page (recommended), or build them | P5 | S (words) or M | page, or decision logic | Chief of staff, or independent | The two-week switch on `league_b` shows the line and no bracket odds |

### D. Model work: each its own pre-registered run

Every item below changes numbers. Each needs **its own registration with `protocol.Registry` before scoring, one primary**, judged with `protocol.verdict` and `protocol.season_check` (owner, 2026-12-25, `reports/owner_decisions.jsonl`: "Adopt as written (Recommended)", one season clearly worse is a guard, not a veto; 2026-12-24: "Equal season, veto only if clearly worse (Recommended)"). Lead with miss size (MAE against actual fantasy points) and pick-right on close pairs, pooled and season by season. Any arm that refits trees or boosted models registers 3 seeds (`protocol.DEFAULT_SEEDS`). Reviewer: independent, always. On this league's full-PPR rows the no-change control must score exactly 0.

| # | What | Rows closed | Size | Test that proves it |
|---|---|---|---|---|
| 21 | Points history on the league's own scoring at every position (TE reads nflverse PPR today); the two feature formulas read the reception value | S2, S4 | M | This league: paired run, primary = TE history on league points. `league_b`: `own_model._game` reads 13.5, not 19.5, for the 6-catch game under standard |
| 22 | Re-scored 2021-26 rows under half PPR and standard; PPR fit against a refit on each (the test of 2.4). A gain over 2 SE and 0.5% of the error gives that scoring its own pack and exports | S3, 2.3 packs | L | The run's table, pooled and by season, 3 seeds for the blend arms; the repack job reproduces today's full-PPR packs byte for byte |
| 23 | Team-count and lineup frames inside fitted tables: starter pools, replacement ranks, the chance-of-playing frames | N2 | M | Paired run on this league (control 0); 10- and 14-team frames derived, not fitted, and said so |
| 24 | Superflex QB values, bid ladders and trade values | L6, 3.1-2 (fitted part) | L | No superflex history is held today: the run must first name its data. Until then the page says QB values assume one QB |
| 25 | Tables fitted on this league's history (odds spreads, bid ladders, pick curve, 1.5x playoff weight): ship as defaults, refit in a copy with 2+ seasons | L6, K4 | L | A refit on this league reproduces today's tables; a copy with no history reads the defaults and the page says so |

## 6. Risks

Likelihood and impact are judgments (High, Medium, Low); nothing here was measured this round unless a section is named.

| # | Risk | Likelihood | Impact | Cheapest mitigation |
|---|---|---|---|---|
| 1 | **The models are fitted on full PPR only.** A half-PPR or standard league gets confident numbers that lean towards catch-heavy players (3.1-1; size not measured) | High: many leagues are not full PPR | High: wrong start/sit calls with nothing on the page saying so | Item 15 (S): a plain page warning on day one. Then item 22 decides by test whether a refit is worth it |
| 2 | **Keepers are this league's house rules**, wired into drops, bids and trades with no off switch (3.1-3) | High: most leagues keep nobody | High: a redraft league is told a player "is never a drop" | Item 11 (M) before any copy is offered; item 19 (L) can wait |
| 3 | **A copy's ledger is public** when the copy is, and so is this repo's today (2.5, ran). It holds weights and factor tables | Certain for a public copy | Medium for a stranger (his own predictions); High against the owner's 5 Dec rule for this league | `ledger: off` by default (item 7); owner question 1 for this repo |
| 4 | **Actions minutes per copy.** The full schedule for 12 boards is about 1,800 to 2,850 minutes a month (2.2, estimate) | High for a private copy; none for a public one if public minutes stay free (assumed) | Medium: builds stop mid-month, boards go stale | `schedule: owner_first` for private copies (item 6); the minutes test (row A2) per profile |
| 5 | **Expert-rank terms.** The RB and TE rank member reads FantasyPros ranks (through DynastyProcess's archive, row I7). Many copies pulling them is not what one league doing so is; the sites' terms were not read this round | Medium | Medium: a blocked source, or a breach of "never scrape sites whose terms bar it" | The template ships with the rank member off (the rank-free blend and the base model need no scrape); read the terms before anyone turns it on |
| 6 | **Sleeper rate limits with many copies.** Every copy fires on the same cron minutes from GitHub's shared runner addresses; a build makes up to 200 news calls at 4 a second plus the league calls. Sleeper asks clients to stay under about 1,000 calls a minute (assumed, not fetched) | Low at a handful of copies, rising with each | High: every copy's team-news build fails at once | The schedule generator (item 6) offsets each copy's minute from its repo name; the players list stays once a day; a blocked call keeps the last good board |
| 7 | A team-news build with 12 boards ends after kickoff (never timed, 2.2) | Medium | High on game day | Item 10: time it first; owner's board first until then |
| 8 | A copy's crons stop after 60 idle days, so the first build of a season never fires (assumed) | High | Medium: caught only when the page is stale | Guide step 13; the old-board notice already says so |
| 9 | A stranger's league has a shape nobody tested (IDP, two-week rounds, odd bonuses) and gets advice with no warning | Medium | High | Item 1's whole-board build plus a "this league's shape is not supported: ..." line from `league_shape` (item 3) |
| 10 | Template work moves this league's own numbers by accident | Medium: items 2, 3, 9, 11 touch shared code | High | The 12-board text diff (0 lines) is in every item's acceptance test |
| 11 | Copies drift from upstream and keep an old model, or a merge breaks them | High over a season | Low to Medium | Item 8's update step; the gate runs before each deploy |

## 7. Questions for the owner

Already answered and not asked again: any Sleeper league; same look, same schedule; each copy pays its own minutes.

1. **Your repo is public, so anyone can read the ledger with the model's weights today, and a public template shows the code and the fitted models too.** Recommended: accept it for the template (public is what makes it free), and move your own ledger to a private repo.
2. **Who comes first in a copy?** Recommended: whoever sets his roster id stays first, as you are here; every team is rebuilt on every regular build; game-day team-news builds for all teams only after we have timed 12 boards.
3. **Leagues that are not full PPR.** Recommended: next year they get the PPR-fitted numbers with a plain warning, and we test whether half PPR and standard need their own fit.
4. **Keepers in the template.** Recommended: off unless Sleeper says it is a keeper league; then your rules are the default and a config block changes them.
5. **Expert ranks in other people's copies.** Recommended: off in the template; a copy's owner turns them on himself after reading the source's terms.

## For the chief of staff

**Suggested `BACKLOG.md` row** (not written by this task):

| # | Work | Model | Why | Size | State |
|---|---|---|---|---|---|
| T1 | League template (owner, 29 Dec 2026: "Other teams' boars should look the same as mine. Work it as a template. I want anyone to be able to use it next year"; "Any Sleeper league"; "Same look, same schedule (Recommended)"). Round 1 done: `reports/league_template_plan.md` (96 ties, design, 11 what-breaks cases, guide, 25 work items). Round 2: items 1 to 3 (second-league fixtures and a whole-board offline build, one config loader, league shape read from Sleeper); then item 9 (same look, same schedule) | Session model | Owner asked; ready before August 2027 | L (off-season; round 2 is M + M + M) | Round 1 researched; 5 owner questions open (section 7) |

**Owner answers of 29 Dec 2026 that still need lines in `reports/owner_decisions.jsonl`** (neither the worktree's copy nor `origin/main`'s, 93 lines each and identical, holds them; no existing line conflicts with this round):

| Quote (verbatim) | Decision | Binds | Source |
|---|---|---|---|
| "Other teams' boars should look the same as mine. Work it as a template. I want anyone to be able to use it next year" | Other teams' boards get the owner's look; the project becomes a template others can copy for next season | `scripts/league_boards.py`, `index.html` (rows D1 to D14), the template repo | Project brief, 29 Dec |
| "Any Sleeper league" | "Anyone" is any Sleeper league: its own copy, its own league id, settings read from Sleeper, its own Actions minutes | `config.json`, every row of section 1 | Option card, 29 Dec |
| "Same look, same schedule (Recommended)" | Other teams' boards are rebuilt as often as the owner's | `.github/workflows/board.yml`, `scripts/league_boards.py` (`OTHER_TEAMS_BUDGET`); CLAUDE.md "rebuilt only at 04:10, Wednesday's 16:10 and every merge to main" changes when item 9 lands | Option card, coordinator session, 29 Dec |

**Carried from section 3.2 into the work list:** waiver day and hour 0 (items 3, 14), league `type` as the keepers switch (items 3, 11), the repo's visibility (question 1, item 7), exports refused in a new season (item 7).
**Not done in round 1:** no whole board for a second league; no step of the guide run outside this league; GitHub's and Sleeper's rules marked "assumed" were not fetched; the sizes of the PPR lean and of the 12-board fast path are unmeasured.

## Project manager's review (29 Dec 2026)

**Verdict of the pre-registered primary `inventory_design_plan_r1`: PASS on all of (a) to (h).** This is a pass/fail test on this report, registered before any work (commit `26fba515`). `protocol.verdict` was not called and gives no verdict here: it judges paired scores, and this round has none. Miss size (MAE) and pick-right: not scored, nothing in the model changed. Variants: none; the one primary is the only arm.

Re-run in this review:
- Branch against `origin/main`: 6 files, all under `reports/` (this report, the registry file, four run records). No code, data, workflow, page or switch file.
- `scripts/dev/pr_ready.py --only tests.test_protocol tests.test_ci_gate`: `gate: PASS | numpy: Ran 108 tests OK | no numpy: Ran 108 tests OK (skipped=4)`; `docs: PASS | missing lines and tokens: 0`; `merge: PASS | no conflicts with origin/main`.
- Repo visibility: `gh api` returns `"private":false,"visibility":"public"`, and `git ls-remote --heads origin` lists `ledger` and `blend-train`. So section 2.5's first row holds: the ledger CLAUDE.md calls private can be read by anyone today. This is the one finding that touches the live setup now, not next year (owner question 1).
- Minutes: the rows of the 2.2 table add up as stated (19 builds a week x 4.33 x 3.5 to 10 minutes = ~290 to ~820, and so on). The "All" line is today's ~1,740 to ~1,970 less today's ~345 for other teams plus the three new other-team rows (~425 to ~1,215): ~1,820 to ~2,840, written as ~1,800 to ~2,850. An estimate; only the regular-build part rests on a measured figure.
- CLAUDE.md says "about 1,650 of 2,000" in all; `.github/workflows/board.yml:97` says ~1,740 to ~1,970. The workflow's figure is the later one (it includes the post-game and wait-out crons). Row A1 quotes CLAUDE.md; section 2.2 uses the workflow. A docs fix for the chief of staff, not made here.

Fixed in this review: two references in 1.12b written as bare `board.yml` now carry the full path (the checker's script could not open them; the lines were right).

Fresh checker: no gaps. Its re-run of the 1b greps gave 1, 1, 1, 31, 26, 16 hits with 0 uncovered, and 413 file:line references with none past the end of its file; its full gate without numpy ran 4,551 tests, OK.

Switches: none touched. `data/blend_switch.json`, `data/own_switch.json` and every constant stand as on `origin/main`.
Steps that ran on Opus because Fable was limited: none. Commit trailers follow the session's attribution line (Claude Fable 5.2), not the brief's.

Limits, as the workers said: no board was built for a second league and no guide step was run outside this league; GitHub's rules (free minutes and Pages on public repos, crons stopping after 60 idle days, what a template copy carries) are assumed, not fetched; the size of the PPR lean and the time for 12 boards on a team-news build are unmeasured. The three owner answers of 29 Dec still need lines in `reports/owner_decisions.jsonl` (chief of staff; table above).
