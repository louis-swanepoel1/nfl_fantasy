# Keeper verdicts and Draft board: audit before the 2027 off-season

Audit of 13 Dec 2026 (after Week 13; Week 14 under way), branch `claude/keeper-audit`. Code read: `scripts/keepers.py`, `keepers_fit.py`, `draft_board.py`, `trades.py` (`reacquire_rounds`, `pick_hunt`, `keeper_market`), `waivers.py` (keeper context and stashes), `build_board.py`, `league_boards.py`. Data: Sleeper's live league, rosters, 2026 draft and picks, `traded_picks`, all 18 weeks of transactions (348 complete), the 2023–25 leagues through `previous_league_id` (brackets, rosters, drafts), the 12 boards in `.cache/boards` (built 8 Dec), and one live dry-run build with `--week 18` (owner only, `FAST_BUILD=1`, copied cache).

## Verdict

**The keeper rules are applied correctly to today's data.** Every rostered player's cost round matches the rule, every team's 2027 picks match Sleeper, and the two-in-a-row limit works across teams. Every board shows its own team. Two text defects and one silent fallback are fixed.

**The off-season is the risk.**
- **Season rollover:** the code can't see next season's Sleeper league. Once the commissioner renews the league, pick trades, roster moves and keepers made there are invisible.
- **Get a pick never opens again.** It stays "Closed until the off-season" for good, which is exactly when the owner needs it (a 6th for Caleb Williams is +10.7).
- **Off-season prospect inputs can't be served as they were trained.**
- **Keeper parameters are a season behind.**

These need building before the keeper deadline. See the defects and the runbook below.

## What was checked

### 1. Cost round, every path (all 12 teams)
Independent rule: drafted (or kept) in round r costs r − 1, round 1 can't be kept, undrafted costs 7, K/DEF never. I compared it with `keepers.keep_status` for all 165 rostered players on Sleeper today.

| Path (approximate; "dropped" = dropped by anyone at some point) | Players |
|---|---:|
| Drafted, never moved | 55 |
| Drafted in round 1 (one later moved on waivers) | 10 |
| Kept in 2026 (3 then traded, 1 dropped and picked up elsewhere) | 16 |
| Drafted, then traded (one traded away and back) | 6 |
| Drafted, dropped, re-added (21 by another team, 3 by his own) | 24 |
| Drafted, moved by the commissioner | 1 |
| Undrafted pickups (47 waiver, 4 free agent, 2 then traded) | 53 |

- **Mismatches: 0.** No player's round is wrong.
- The 8 Dec boards were checked too: 152 published keeper rows on 11 boards, and the dry run's 14 rows. 0 mismatches.
  - Board 2 in `.cache/boards` was overwritten during the audit (see observation O3).
- Kept players cost the round they were kept in, less one. A drop doesn't reset the cost (the 2027 rule). A free agent's row (roster `None`) reads the same draft round.

### 2. Traded picks and "trade back for the pick"
`keepers.picks_owned(…, 2027, traded_picks, 13)` equals an independent tally of Sleeper's `traded_picks` for all 12 teams:

| Roster | 2027 rounds missing | Extra picks |
|---:|---|---|
| 1 | 2, 5 | 4 ×2, 9 ×2 |
| 3 | 5 | 7 ×2 |
| 4 | 7 | 4 ×2, 6 ×2 |
| 5 | 10, 12 | 9 ×2, 11 ×2 |
| 7 | 9 | 7 ×2 |
| 10 | 4 | 9 ×2 |
| 11 (owner) | 6, 9, 11 | 10 ×2, 12 ×2 |
| 12 | 4, 7, 9 | 2 ×2, 5 ×3 |
| 2, 6, 8, 9 | none | none |

- A team without the round can't keep him. `keep_status` returns `needs_pick`, and the player stays out of `team_keepers`, the Draft board and the verdict.
- The trade-back price is the chart value of the pick × the league's pick price (0.996 from 3 pick-only trades). It is the same in `keepers.reacquire`, `trades.reacquire_rounds` and `pick_hunt`: a 2027 6th is 14.8 everywhere.
- Caleb Williams as a 6th-round keeper: par 25.5 − 14.8 = +10.7, worth it. Two holders need their only 6th for their own keepers and are marked.
- The Draft board places the owner at 1.05, 2.08 …, with no 6th, 9th or 11th, and Tee'z Nuts' 10th and 12th. Correct.

### 3. Two seasons in a row, across teams
- **The data model is ready.** `kept_by_season` reads every draft back through `previous_league_id`. The kept set is league-wide, so the limit follows a player across teams.
- For 2028 decisions (season 2027) it reads the 2026 and 2027 drafts once the build is on the 2027 league.
- **Live counts already apply.** 7 players were kept in both 2025 and 2026 and are back in the pool for 2027: Chase Brown, Ladd McConkey and Jayden Daniels (all the owner's), plus JSN, Bucky Irving, Christian McCaffrey and Brock Bowers.
  - The brief said the count "starts in 2027". The code, `reports/rules_detail.md` ("kept in 2025 and 2026 means back in the pool for 2027") and the league's own history disagree with that.
  - The history: all 5 players kept in 2024 and 2025 (Achane, LaPorta, Cook, Conner, Kyren Williams) went back to the pool in 2026.
  - **Confirm with the commissioner.** If the count really started in 2027, the owner gains Chase Brown, McConkey and Daniels as options.
- **Fixed (a476883).** The limit used to count as checked whenever any two seasons were read. It now needs this season and the one before.

### 4. Value scale
- **Keeper value, Get a pick and the trade engine use one scale.** Value = E[max(proj − replacement, 0)] − the pick curve's value at the middle of the round. The pick curve is fitted on the same floored points above replacement, and the trades engine's `L.pv` is `round_value`.
- The Draft board's "likely keeper" marks come from the same `team_keepers` table. On all 8 Dec boards they match each team's verdict.
- The Draft board's own rank uses a different number: projected points minus this league's replacement level from the pool. It is display only.
  - Its sign agrees with keeper value in 90 of 97 keeper rows (rank before or after the middle of his cost round).
  - The 7 disagreements are all late-round, with keeper values −0.3 to −8.7. The pick curve floors near 10 points for late picks (see D12).
- **"Keep nobody"** fires when no keepable player on a held pick beats his pick (`best_keepers` keeps only value > 0).
- **K and DEF never appear.** `keep_status` excludes them, as do `team_keepers`, the gamble and stash lists (`GAMBLE_POS`), the trade engine's `keeper_value` (0) and the Draft board's keepers.

### 5. Off-season readiness
See defects D1, D2, D5, D6, D7 and the runbook.
- **The dry run with `--week 18` built cleanly**, with keepers, the Draft board and trades present, matchup `None`, and "Week 18" in the header.
  - From 5 Jan (after Week 17) `gameclock.roll_week` serves Week 18, and it keeps serving it until the config changes.
  - The keeper block reads Weeks 1–17 (`prior_lines` range(1, 18)), including the playoff weeks.
  - The page for Week 18 (lineup and waivers for a week the league doesn't play) was not reviewed: it is outside this audit.

### 6. Every member's board
On all 12 boards (8 Dec), `keepers.league[me]`, the verdict, `keepers.best`, `draft.keepers[me]` and the reacquire list each belong to that board's roster. No board shows another team's verdict.

## Defects, ranked

| # | Severity | What's wrong | Who sees it | Fix | Status |
|---|---|---|---|---|---|
| D1 | High (from the renewal) | **Season rollover.** Sleeper links leagues only backwards (`previous_league_id`), and `config.json` names the 2026 league. After the commissioner renews it, the build can't see what happens in the 2027 league: off-season pick trades, adds, drops, trades and keepers, and the real 2027 draft order. So picks held (keepable or needs-a-pick), Get a pick holders, the Draft board's pick table and the verdicts go stale silently. Switching `config.json` to the 2027 league breaks things instead: `gather` exits ("nflverse has no 2027 schedule yet", then no 2027 player stats until Week 1 is played), keepers would compute 2028 costs from an empty draft, and `keepers_fit.league_ids()` labels the config league as 2026. | All 12 boards | **Done:** once the league is complete and Sleeper has a 2027 league renewed from it (`/user/{owner}/leagues/nfl/2027`, cached a day), the page warns at the top (e7814cc). **To build:** an off-season mode that keeps season = 2026 for the model and the cost rule. It reads the successor's rosters, users, `traded_picks`, its transactions (appended to 2026's for `keeper_cost`; the rule is unchanged) and its draft (`draft_order` / `slot_to_roster_id` replace the projected order; keepers from `is_keeper`). Roster ids carry over on renewal. Switch `config.json` only once nflverse has 2027 stats, or make `gather` pick the season's league itself. Add 2026 to `keepers_fit.LEAGUES` and derive the map from the chain. | Warning done; mode to build |
| D2 | High (off-season) | **Get a pick and pick offers never reopen.** `open_ = wk <= deadline`, so from Week 13 on, every round says "Closed until the off-season", for good. Off-season pick trades happen in the renewed league, which D1 can't see. | Every board with a keeper needing a pick: owner (6th), roster 4 (7th), and the rest by round | After D1: open when the successor exists. Price options on `KEEPER_BASIS` (next-season terms: picks at chart value, keeper values, rest of season 0). Drop the FAAB currency (it resets, so 2026 FAAB is worthless and 2027 FAAB isn't tradable until the new league opens it). `keeper_market` already uses that basis. | To build |
| D3 | Medium | **Silent fallback.** If league history failed to load (`trades.gather_inputs`), the block used this season's keepers alone and no pick check. The verdict could name a player kept two seasons in a row, or one whose pick is gone, and the page ignores `checked`. | All boards, on a bad build | The verdict now ends "Not checked this build: the two-seasons-in-a-row limit or traded-away picks (league history didn't load); check before you keep." `checked.consecutive` needs this season and the one before. Test: `test_verdict_says_when_league_history_was_not_checked`. | **Fixed a476883** |
| D4 | Medium | **The verdict contradicted the trade-back line.** The hero read "Keep DeVonta Smith only; no one else beats his pick" right above "Trade for a 2027 6th — worth it" (Caleb Williams, +10.7). With nobody else worth keeping it read "Keep nobody: no one beats his pick". | Owner today; any team with a worth-it trade back | With a worth-it trade back that some team can spare: "Keep DeVonta Smith only; with a 2027 6th traded back, keep DeVonta Smith and Caleb Williams." Test: `test_verdict_names_the_keeper_a_pick_trade_back_would_allow`. | **Fixed 752f24c** |
| D5 | Medium | **Off-season prospect inputs can't be served as trained.** (a) Nothing calls `keepers.set_prospect_offseason`. (b) Its training definition reads next season's **Week-1** rosters (`keepers_fit.next_rosters`, nflverse weekly rosters), which don't exist before the 2027 draft, when keepers are due. So WR `vac`/`comp`/`moved` will read the training mean at keeper time whatever is wired; CLAUDE.md's "until `set_prospect_offseason` runs" overstates it. (c) **Dynasty-rank skew:** training uses the last scrape on or before the last regular-season game. Live reads the latest scrape (≤ 45 days old), so after 10 Jan the input becomes a post-season rank, and by August a post-draft, post-free-agency one. That rank already prices the context the model gives to `vac`/`comp`/`moved` at their mean. | Every board's young WRs (e.g. Douglas, Stribling, Boston) | (c) After 10 Jan, pack the 2026 season-end dynasty ranks (`keepers_fit.py dynasty`), and serve the WR input from that pack until a held-out test says the August rank is better. DynastyProcess's archive has off-season scrapes for 2020–25, so it is testable. (a, b) Either refit `vac`/`comp`/`moved` on a pre-draft snapshot that can be dated, or accept the mean and say so on the card. Don't wire Week-1 inputs into August verdicts. | To decide and build |
| D6 | Medium | **Keeper parameters are a season behind.** The carryover is fitted on targets up to 2025 (`fit_carryover(rows, 2026)`), replacement on 2023–25, the pick curve on the 2023–25 drafts. 2026's Weeks 1–14 complete on 14 Dec, adding the 2025→2026 pairs (the heaviest-weighted season), 2026 replacement and the 2026 draft's 139 non-keeper picks. `keepers_fit.py` hard-codes `now_week = 11`, `SEASONS` to 2026, `target_before = 2026`, the replacement seasons and `last[2026] = 11`. | All verdicts and values | Parameterise the season and the last week. Refit with 2026 as the held-out season, run a full check, and adopt on the usual paths before the keeper deadline. Refresh the prospect fit too. | To build |
| D7 | Low–medium | **Keeper inputs share the matchups try.** The keeper inputs (draft picks, season points, prospect inputs) are gathered inside the "Sleeper matchups" try in `build_board.gather`. Any failure in matchups or brackets drops the whole keepers block and the Draft board, under a "Sleeper matchups unavailable" warning. | All boards, on a bad build | Give the keeper inputs their own try with their own warning. | To do (small) |
| D8 | Low | **Draft order, picks 7–8.** `draft_board.final_places` uses the winners bracket's 5th-place game. The real 2026 order ignored it (2025: roster 2 won it and picked 7th, roster 10 8th). Reverse standings for 5th and 6th fits all three seasons (2023, 2024: both rules agree; 2025: only standings). `reports/draft_board_build.md` called 2025 "a manual order". | Teams finishing 5th or 6th (Draft board only, labelled illustrative) | Ask the commissioner. If confirmed, the winners bracket fixes places 1–4 only. Superseded by the real `draft_order` once D1 reads the 2027 draft. | Ask first |
| D9 | Low–medium | **Middle-of-round pick value.** After Week 17 the order is known, but keeper value still prices the middle of the round. For a round-1 cost (round-2 picks such as Kenneth Walker III and George Pickens), 1.01 is worth 84 and 1.12 is worth 57 against 70 used, a swing of up to ±14 points. | Early-round keepers; Get a pick | Once the order is final (brackets), price each keeper at his team's actual pick in that round (`draft_board.pick_table`), and Get a pick at the traded pick's slot. | To build |
| D10 | Low | **`keep = 2` is hard-coded** in keepers, trades, waivers and the Draft board. The league's `settings.max_keepers` is 2, so it is right today, but CLAUDE.md says to read live settings. | None today | Thread `max_keepers` through `keepers.league_args`. | To do (small) |
| D11 | Low | **`trades.my_keepers[].keeper_value` is the option value.** Smith shows 21.9 there against 6.2 on the mean in Keepers: two numbers under one label in `board.json`. The page doesn't render it today. | Nobody yet | Rename it to `option`, or drop the field. | To do (small) |
| D12 | Info | **Late-round sign disagreements.** The pick curve's late-round floor (about 10 points) makes late keepers rarely beat their pick. The 7 Draft-board rank vs keeper-value disagreements (§4) all sit there. | — | None; worth a look at the next refit (D6). | — |

### Observations
- **O1.** CI keeps 19 builds a week plus the team-news windows through the off-season (about 250 minutes a week if every cron runs). After Week 17 the 04:10 daily build is enough for keepers. Trim `board.yml` in January (not touched here).
- **O2.** In September 2027 the first build on the new league exits until nflverse publishes 2027 player stats (`gather`: "nflverse has no 2027 player stats yet"). Week 1 needs a pre-season path. This is outside keepers but on the same rollover.
- **O3.** `.cache/boards/2.json` was overwritten at 19:32 today with a synthetic Week-5 board (`generated_at` 2026-10-09, a timing-fixture shape). It didn't come from this audit, whose one build used a copied cache, so some test or tool writes to the real board store.

## Off-season runbook

| When | What | Who / command |
|---|---|---|
| **14 Dec (after Week 14)** | 2026 Weeks 1–14 are complete. Parameterise and refit `keepers_fit.py` (D6), then held-out check and full check. Adopt on the usual paths. | Research agent; `python scripts/keepers_fit.py`, then `python scripts/keepers_fit.py prospect` |
| Dec (any time) | Build D1's off-season mode and D2's off-season Get a pick, with offline tests (a fake successor league). Small fixes D7, D10, D11. | Build agent, then reviewer |
| 15 Dec – 4 Jan (Weeks 15–17) | Nothing keeper-specific. The Draft board's order firms as each bracket game is played. | — |
| **5 Jan 2027 (after Week 17)** | Draft order final from the brackets: check the Draft board against the commissioner (D8: 5th and 6th). The board now serves "Week 18"; trim crons (O1). Keeper values could move to the actual slot (D9). | Owner; chief of staff |
| **After 10 Jan (NFL Week 18 done)** | Pack the 2026 season-end dynasty ranks and decide how the WR input is served off-season (D5c). | `python scripts/keepers_fit.py dynasty <db_fpecr.csv.gz> <versions dir>` |
| **When the commissioner renews the league** | The page warns (e7814cc). With D1 built: point the off-season mode at the successor (automatic or a config field). Without it: check picks and rosters in Sleeper before acting. | Owner tells the chief of staff |
| Off-season pick trades | Get a pick needs D1 + D2. Until then, read holders from the 2027 league in Sleeper. | — |
| Late April (NFL draft) | Rookies arrive. `vac`/`comp`/`moved` stay at their mean unless D5 a/b is decided. | — |
| **Before the keeper deadline** (ask the commissioner for the date; Sleeper keepers are set before the 2027 draft) | Fresh full build, final verdicts. Confirm the two-in-a-row reading (§3: 7 players, 3 of them the owner's) and D8. | Owner |
| After the 2027 draft, before Week 1 | Read the real 2027 draft and keepers (D1). Switch `config.json` to the 2027 league only once nflverse has 2027 data, or after the O2 fix. Add 2026 to `keepers_fit.LEAGUES`. | Chief of staff |

## Tests run
- `tests.test_keepers`, with numpy hidden: 67 tests OK. The three new tests fail without their fixes (checked by stashing each change).
- The deploy gate's full offline list (`OFFLINE_TESTS` in `board.yml`), numpy hidden: 2,816 tests OK (77 skipped), 211 s.
- One live dry run: `FAST_BUILD=1 python scripts/build_board.py --week 18 --others-budget 0` on a copy of the cache, output to scratch. It built in 290 s with a normal keepers block (`checked` both true, no "Not checked" note), the Draft board and trades.
