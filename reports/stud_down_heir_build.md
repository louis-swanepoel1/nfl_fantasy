# Stud down, one heir: the label on the waiver row (build, 26 Dec 2026)

**Decision (owner, 16 Dec 2026: "Name it, show the record (Recommended)"):** when a stud RB lead goes down early and his team has one clear heir who is a free agent here, the heir's waiver row says **"Stud down, one heir · 13 since 2016: 1 kept the job"**. Display only: his bid stays the Go for it price. The price-based `all_in` tier is gone; the All in? record button stays. Registered before any build (`reports/registry/stud_down_heir_20261226.jsonl`, commit 3a8b978c, 26 Dec 23:09 SAST); the primary passes on all six counts (below), and the PM review's correction of the lead's share window (registered as `stud_down_heir_share_window` before the change, commit 07624fed) passes too: the live trigger now fires all 10 of the research's 2021–26 cases and no other. The label first shows in Weeks 1–10 of 2027 (owner, 25 Dec 2026: build what passes now, even if it only matters next season).

## What the row says, and when
- One line on the heir's Go for it band row, else on his Best adds row, never both: the label in bold, then the record. No other number, no new button (owner, 24 Dec 2026: "KISS: keep it simple stupid").
- Only when the trigger fires for his team and he is its heir, in Weeks 1–10, and he is a free agent in this league. A rostered heir gets nothing.

## The trigger (live, point-in-time; `go_for_it.stud_down`, `waivers.stud_heirs`)
An RB lead whose points a game over his last 4 played games (this season, then last season's; 3+ games; `go_for_it.rb_ranks` on the game history, `own_model.History`) rank top 12, with 40%+ of his team's backs' carries in those same games of his (`go_for_it.lead_share`, as the research measures the lead), who has played for the team this season (`go_for_it.team_games`), ruled out long-term this week: on a reserve list or not with the team having played one of the team's last 3 games, or listed Out for a third straight game (statuses by the one rule, `spikes._status_now` with this week's report; never Doubtful, never hurt-pending, `hurt_pending_ids`; not traded or released, from Sleeper's team now on live builds; the first such week of his season, `go_for_it.earlier_ruled` on the dated weekly rosters `hist.news.ros` and the reports). Heir: the healthy back with the most carries over the team's last 4 games (`go_for_it.backs_shares` on this season's stat lines, `ctx.cur`), every other healthy back under 15% and under half the heir's share. It runs once a build on the shared Ctx (every board reads the same), returns nobody after Week 10 or without game history, and its failure warns at the top of the page and labels nobody.

## Removed and kept
- **Removed:** `go_for_it.tier` and the `all_in` tier value (a Go for it row whose price went over the All in record's quarter-of-budget mark). `tier` is now `best_add` or `go_for_it`.
- **Kept:** the All in? button and its record (`go_for_it.all_in_record`, `all_in_text`); every bid, price, importance, plan step, suggestion and row order.

## Results (registered primary `live_trigger_registered_primary`)
Miss size (MAE) and pick-right on close pairs do not apply: nothing served moves. The lead results are invariance and label-only-on-trigger.

| Check | Result | Evidence |
|---|---|---|
| (A) 12 boards before/after, one snapshot | pass | Snapshot of 24 Dec 13:45 SAST (Week 16), merge base 1a06c8fd vs this branch: 12 of 12 boards, `board.json`, `ledger_board.json`, `teams.json` identical (0 data diffs, 0 text diffs in 236 lines). Trivially so: no Go for it row that week and Week 16 is past Week 10 (0 tier changes, 0 `stud_heir` keys). |
| (B) label if and only if trigger and heir | pass | `tests/test_stud_heir.py` (25 tests; 30 after the review): fires on the reserve route and the third straight Out; not for a lead ranked 13+, Week 11, two healthy backups, a short absence, a rostered heir, a traded or already-out lead. Page: `tests/test_page.py` fixture, `tests/smoke.mjs` checks. |
| (C) bid equals the Go for it price, trigger on or off | pass | `test_bids_and_tiers_are_the_same_with_the_trigger_on_and_off`: bids, importance, tier, chase, bid text, basis, price and order deep-equal. |
| (D) no tier from a price | pass | `test_no_tier_from_a_price`; `go_for_it.TIERS = ("best_add", "go_for_it")`, `tier()` deleted. |
| (E) words, smoke test, full gate | pass | "Stud down, one heir · 13 since 2016: 1 kept the job" within `model.SAY_MAX`; page gate with smoke test 209 tests OK (numpy hidden); full offline gate 178 modules, 4415 tests OK (3 skipped), network blocked. |
| (F) mutations | pass | Trigger: 11 of 11 caught (`scripts/dev/studdown/mutations.py`, numpy hidden). Page: 6 of 6 caught. |

**Verdict.** `protocol.verdict` scores paired errors season by season; this build has none (display only: no served number or decision moves, so no miss size and no pick-right on close pairs, pooled or by season, 2026 included). The verdict is the registered PASS list: (A)–(F) for `live_trigger_registered_primary`, (G)–(I) for `lead_share_own_last4`. Both primaries pass. Variants run: the two primaries and the two diagnostics below; nothing else.

**The share window, corrected (PM review, fresh checker's gap 1; registry `stud_down_heir_share_window`, primary `lead_share_own_last4`).** The first registration measured the lead's 40% share over the team's last 4 games; the research's primary, which the brief says the build implements, measures it over the lead's own last 4 played games. On the third-straight-Out route the team window always holds two games he missed, so the first build missed 3 of the 10 research cases (2021 W6 McCaffrey 32% v 74%, 2021 W10 Chubb 35% v 65%, 2026 W6 Hall 37% v 68%). Registered before any code change; no threshold moved. `go_for_it.lead_share` reads the game history (his carries over his team's backs' carries in his last 4 played games, this season then last season's); the heir and the other backs keep the team's last-4-games share, as in the research.

| Check | Result | Evidence |
|---|---|---|
| (G) history fidelity | pass | 10 of 10 research cases fire with the research's heir and route, 0 extra (table below). |
| (H) a team-window lead share fails a test | pass | Mutation S12 caught by `test_the_league_pass_finds_the_third_straight_out_on_his_own_games`. |
| (I) (B)–(F) still hold | pass | `tests/test_stud_heir.py` 30 tests; trigger mutations 13 of 13 caught (numpy hidden); full offline gate 178 modules, 4420 tests OK (103 skipped), network blocked, numpy hidden. |

**One thing the first run of (G) showed, reported as registered.** With the own-games window alone the script fired 14 cases: the 10, plus 4 leads on a reserve list since August who had not played that season (2021 W2 Jeff Wilson, 2024 W2 and W3 McCaffrey, 2025 W3 Spears; their last 4 games are last season's). The cause is not the window: "played one of the team's last 3 games" was coded as 2 or fewer straight games missed, which is also true in Weeks 2–3 for a back who has played none. The team window had hidden it (his share there is 0). The research requires a game played this season before the week (`all_in_heir.py lead_event`), so the trigger now does too (`missed < team games`, `go_for_it.team_games`; mutation S13 caught). After that: 10 of 10, 0 extra. No threshold was changed in either step.

**Diagnostic `history_fidelity`** (`scripts/dev/studdown/fidelity.py`, out `scripts/dev/studdown/out/fidelity.json`): the live functions run on every Weeks 1–10 team-week of 2021–26 (nflverse PPR points, dated weekly rosters for teams and reserve lists, injury reports for Out and Doubtful; hurt-pending is live-only).

| Case | Research | Live function | Lead (rank, own-games share), heir's share |
|---|---|---|---|
| 2021 W6 McCaffrey (CAR) | Hubbard, reserve | same | RB3, 74%; 57% |
| 2021 W7 Hunt (CLE) | D'Ernest Johnson, reserve | same | RB9, 43%; 3% |
| 2021 W9 Henry (TEN) | McNichols, reserve | same | RB5, 97%; 1% |
| 2021 W10 Chubb (CLE) | D'Ernest Johnson, reserve | same | RB11, 65%; 41% |
| 2022 W2 Mitchell (SF) | Jeff Wilson, reserve | same | RB6, 87%; 60% |
| 2022 W8 Hall (NYJ) | Michael Carter, reserve | same | RB8, 60%; 39% |
| 2024 W3 Pacheco (KC) | Steele, reserve | same | RB9, 83%; 21% |
| 2024 W7 Taylor (IND) | Sermon, third Out | same | RB8, 89%; 38% |
| 2025 W7 Irving (TB) | Rachaad White, third Out | same | RB10, 75%; 46% |
| 2026 W6 Hall (NYJ) | Braelon Allen, third Out | same | RB12, 68%; 60% |

First build (team window), for the record: 7 of 10, 0 extra.

**Diagnostic `week17_boards`:** no Week 17 snapshot builds offline here; the Week 16 snapshot above stands in (same argument, w > 10): 0 text diffs.

## Limits
- The record is fixed from the research (13 cases since 2016, 0 Go big, 1 season-long starter), not recomputed live. It rests on 13 cases.
- The first-week check needs dated weekly rosters for the season. Without them, a reserve lead can label for up to 3 weeks.
- The live ranks use the league's points where the build has the league's scoring. The research used nflverse PPR.
- Traded or released is read from Sleeper's team now, on live builds only.
- (A) was not re-run after the share-window fix: the trigger returns nobody after Week 10 before it reads a share, so the Week 16 snapshot cannot differ; a Weeks 1–10 board with a Go for it row has never been compared (none exists yet).
- It cannot fire before Week 1 of 2027.

## For the chief of staff (BACKLOG.md)
- Tick "All in: owner's choice (16 Dec 2026)" as built: `go_for_it.stud_down`, `stud_heir_text`, `waivers.stud_heirs`, this report.
- The share-window follow-up is done in this branch (above); no §3 note needed for it.
- Confirm the design choice: the label is its own row key (`stud_heir`), not a third tier.
- The 16, 24 and 25 Dec owner quotes this build rests on are in BACKLOG.md and CLAUDE.md but are not lines of `reports/owner_decisions.jsonl`; add them.
