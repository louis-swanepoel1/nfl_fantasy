# Stud down, one heir: the label on the waiver row (build, 26 Dec 2026)

**Decision (owner, 16 Dec 2026: "Name it, show the record (Recommended)"):** when a stud RB lead goes down early and his team has one clear heir who is a free agent here, the heir's waiver row says **"Stud down, one heir · 13 since 2016: 1 kept the job"**. Display only: his bid stays the Go for it price. The price-based `all_in` tier is gone; the All in? record button stays. Registered before any build (`reports/registry/stud_down_heir_20261226.jsonl`, commit 3a8b978c, 26 Dec 23:09 SAST); the primary passes on all six counts (below). The label first shows in Weeks 1–10 of 2027 (owner, 25 Dec 2026: build what passes now, even if it only matters next season).

## What the row says, and when
- One line on the heir's Go for it band row, else on his Best adds row, never both: the label in bold, then the record. No other number, no new button (owner, 24 Dec 2026: "KISS: keep it simple stupid").
- Only when the trigger fires for his team and he is its heir, in Weeks 1–10, and he is a free agent in this league. A rostered heir gets nothing.

## The trigger (live, point-in-time; `go_for_it.stud_down`, `waivers.stud_heirs`)
An RB lead whose points a game over his last 4 played games (this season, then last season's; 3+ games; `go_for_it.rb_ranks` on the game history, `own_model.History`) rank top 12, with 40%+ of his team's backs' carries over the team's last 4 games (`go_for_it.backs_shares` on this season's stat lines, `ctx.cur`), ruled out long-term this week: on a reserve list or not with the team having played one of the team's last 3 games, or listed Out for a third straight game (statuses by the one rule, `spikes._status_now` with this week's report; never Doubtful, never hurt-pending, `hurt_pending_ids`; not traded or released, from Sleeper's team now on live builds; the first such week of his season, `go_for_it.earlier_ruled` on the dated weekly rosters `hist.news.ros` and the reports). Heir: the healthy back with the most carries in the window, every other healthy back under 15% and under half the heir's share. It runs once a build on the shared Ctx (every board reads the same), returns nobody after Week 10 or without game history, and its failure warns at the top of the page and labels nobody.

## Removed and kept
- **Removed:** `go_for_it.tier` and the `all_in` tier value (a Go for it row whose price went over the All in record's quarter-of-budget mark). `tier` is now `best_add` or `go_for_it`.
- **Kept:** the All in? button and its record (`go_for_it.all_in_record`, `all_in_text`); every bid, price, importance, plan step, suggestion and row order.

## Results (registered primary `live_trigger_registered_primary`)
Miss size (MAE) and pick-right on close pairs do not apply: nothing served moves. The lead results are invariance and label-only-on-trigger.

| Check | Result | Evidence |
|---|---|---|
| (A) 12 boards before/after, one snapshot | pass | Snapshot of 24 Dec 13:45 SAST (Week 16), merge base 1a06c8fd vs this branch: 12 of 12 boards, `board.json`, `ledger_board.json`, `teams.json` identical (0 data diffs, 0 text diffs in 236 lines). Trivially so: no Go for it row that week and Week 16 is past Week 10 (0 tier changes, 0 `stud_heir` keys). |
| (B) label if and only if trigger and heir | pass | `tests/test_stud_heir.py` (25 tests): fires on the reserve route and the third straight Out; not for a lead ranked 13+, Week 11, two healthy backups, a short absence, a rostered heir, a traded or already-out lead. Page: `tests/test_page.py` fixture, `tests/smoke.mjs` checks. |
| (C) bid equals the Go for it price, trigger on or off | pass | `test_bids_and_tiers_are_the_same_with_the_trigger_on_and_off`: bids, importance, tier, chase, bid text, basis, price and order deep-equal. |
| (D) no tier from a price | pass | `test_no_tier_from_a_price`; `go_for_it.TIERS = ("best_add", "go_for_it")`, `tier()` deleted. |
| (E) words, smoke test, full gate | pass | "Stud down, one heir · 13 since 2016: 1 kept the job" within `model.SAY_MAX`; page gate with smoke test 209 tests OK (numpy hidden); full offline gate 178 modules, 4415 tests OK (3 skipped), network blocked. |
| (F) mutations | pass | Trigger: 11 of 11 caught (`scripts/dev/studdown/mutations.py`, numpy hidden). Page: 6 of 6 caught. |

**Diagnostic `history_fidelity`** (`scripts/dev/studdown/fidelity.py`, out `scripts/dev/studdown/out/fidelity.json`): the live functions run on every Weeks 1–10 team-week of 2021–26 (nflverse PPR points, dated weekly rosters for teams and reserve lists, injury reports for Out and Doubtful; hurt-pending is live-only). 7 of the research's 10 primary cases from 2021 on fire, with the same heir and route; no extra case fires.

| Case | Research | Live function | Why different |
|---|---|---|---|
| 2021 W6 McCaffrey (CAR) | Hubbard, reserve | – | Lead's share over the team's last 4 games 32% (missed 2 of them); research: 74% over his own last 4 |
| 2021 W7 Hunt (CLE) | D'Ernest Johnson, reserve | same | – |
| 2021 W9 Henry (TEN) | McNichols, reserve | same | – |
| 2021 W10 Chubb (CLE) | D'Ernest Johnson, reserve | – | Share 35% over the team's last 4 (Hunt took carries); research 65% |
| 2022 W2 Mitchell (SF) | Jeff Wilson, reserve | same | – |
| 2022 W8 Hall (NYJ) | Michael Carter, reserve | same | – |
| 2024 W3 Pacheco (KC) | Steele, reserve | same | – |
| 2024 W7 Taylor (IND) | Sermon, third Out | same | – |
| 2025 W7 Irving (TB) | Rachaad White, third Out | same | – |
| 2026 W6 Hall (NYJ) | Braelon Allen, third Out | – | Share 37% over the team's last 4 (missed 2 of them); research 68% |

All three misses come from one registered choice: the lead's share is over the team's last 4 games (the `spikes.team_shares` window), where the research used the lead's own last 4 played games. On the third-straight-Out route the window always holds two games he missed, so a lead under about 80% falls below 40%. No threshold was changed. The research's form would be a new registered idea (follow-up for the chief of staff).

**Diagnostic `week17_boards`:** no Week 17 snapshot builds offline here; the Week 16 snapshot above stands in (same argument, w > 10): 0 text diffs.

## Limits
- The record is fixed from the research (13 cases since 2016, 0 Go big, 1 season-long starter), not recomputed live. It rests on 13 cases.
- The first-week check needs dated weekly rosters for the season. Without them, a reserve lead can label for up to 3 weeks.
- The live ranks use the league's points where the build has the league's scoring. The research used nflverse PPR.
- Traded or released is read from Sleeper's team now, on live builds only.
- The registered share window misses 3 of 10 research cases, including 2026 W6 Hall (above).
- It cannot fire before Week 1 of 2027.

## For the chief of staff (BACKLOG.md)
- Tick "All in: owner's choice (16 Dec 2026)" as built: `go_for_it.stud_down`, `stud_heir_text`, `waivers.stud_heirs`, this report.
- New §3 note: the lead's share over his own last 4 played games, as the research measured it. Register it as its own idea before testing; all three misses above are of this kind.
