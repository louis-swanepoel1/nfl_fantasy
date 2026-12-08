# Next season's draft board: build side (phase 1, 7 Dec 2026)

Owner, 7 Dec 2026 (BACKLOG.md §3, "Next season's draft board in More"; mockups `adp_mock`, direction A). This is the build side only. It writes `board.draft` and nothing else; the page is a later job. The module is `scripts/draft_board.py`, with `build(ctx, inp) -> dict | None`, and its tests are in `tests/test_draft_board.py`.

The board is **display only.** The ADP and the expert rank are market numbers. They reach no value, bid, keeper verdict or model input, which keeps to the 5 Dec rule that expert ranks stay out of the model. Sleeper's payload also carries projected points; these are dropped when the data is fetched and never cached, recorded or shown.

## What it does
1. **ADP.** It fetches Sleeper's `/projections/nfl/{season+1}?season_type=regular&position[]=…&order_by=adp_ppr`, once for each of QB, RB, WR, TE, K and DEF.
   - `parse_adp` keeps only `adp_ppr`, `adp_half_ppr`, `adp_std`, `adp_2qb`, `adp_dynasty_ppr` and `adp_rookie` where the value is under 999, plus the name, position and team. Every `pts_*` and stat field goes.
   - The result is cached as `.cache/sleeper_adp_<yr>.json` and reused for 12 hours. If a fetch fails, the stale copy is used.
2. **History.** `record_adp` adds a dated snapshot (`first_seen`, `fetched_at`, Sleeper's `updated`, and every player's ADP fields) only when the ADP has changed. The first sighting wins, as with the ledger's rank scrapes.
   - In CI the file is `<LEDGER_DIR>/<season>/adp_<yr>.json`, which the ledger step's `git add -A` commits. Locally it is `.cache/sleeper_adp_hist_<yr>.json`.
   - Only the owner's board writes it (`inp.primary`, not on replays).
3. **Expert rank.** It reads the FantasyPros file the build already fetches (`db_fpecr_latest.csv` from DynastyProcess, with its scrape date).
   - **Redraft preseason** (`ppr-cheatsheets`) is used once one is scraped in next season's year. Until then it uses **dynasty overall**, which is labelled "FantasyPros dynasty overall (no redraft list yet)".
   - Players are matched by FantasyPros id → Sleeper id through the DynastyProcess ID map (`ecr_hist.fp_to_sleeper`), and a defense by its team code. Names are never used.
4. **Our value for every ADP player** uses the keeper fit and writes no new method.
   - A rostered player gets his row from the shared keeper cache (`keepers.league_context`, the same rows `board.keepers` reads).
   - Anyone else gets `keepers.player_row(pid, None, …)`, the free-agent row: carryover, or the prospect model for young RB/WR/TE.
   - `rank` is by points over replacement (`par`) among the listed players; `pos_rank` is by projected Weeks 1–14 points.
   - A player with no games this season and no prospect basis gets `{"none": "No 2026 games: no number until he plays"}`.
5. **Likely keepers** come from the keeper table every view already reads (`keepers.team_keepers`: two a team, worth more than the pick, a pick held, no first-rounders, no K/DEF, the two-season limit).
   - **Same-round rule** (`keepers._assign`, reused): if two keepers fall in a round where the team holds one pick, the second moves to the nearest round it holds, at most one away, earlier first.
   - Each keeper uses his team's pick in that round. If the team holds two picks there, the later one is used.
6. **Projected draft order** follows the rule below, with Sleeper's `traded_picks` applied for next season. In `traded_picks`, `roster_id` is the original owner and `owner_id` the holder now.
   - The order is snake unless Sleeper's last draft says otherwise; `reversal_round` is supported.
   - My picks become dividers: `after` is the number of non-keeper players in ADP order taken before the pick, and `likely` lists the next three.

## The draft-order rule and its evidence
**Rule: the draft order is the reverse of the final finish, toilet bowl included.**
- Picks 1–6 follow the toilet bowl's place games. Sleeper's `losers_bracket` `w` is the team that advances, which in a toilet bowl is the one that lost.
  - LB `p=1`: `w` picks 1st, `l` 2nd.
  - LB `p=3`: `w` 3rd, `l` 4th.
  - LB `p=5`: `w` 5th, `l` 6th.
- Picks 7–12 are the winners bracket reversed.
  - WB `p=5`: `l` picks 7th, `w` 8th.
  - WB `p=3`: `l` 9th, `w` 10th.
  - WB `p=1`: `l` 11th, champion 12th.
- Before a place game is played, the standings fill those places. The standings are Sleeper's records with median wins included: wins, then points for, as `rank_now` in the league odds.
  - The top `playoff_teams` (or the winners bracket's own teams, once Sleeper fills it) take the top places, and the rest take the places below.
  - So the order moves after each finished week, which is what the owner asked for.

Evidence comes from this league's Sleeper brackets for 2023–25 against the next season's `slot_to_roster_id` (drafts 2024–26), roster ids:

| Season → draft | Picks 1–6 (toilet bowl) | Picks 9–12 | Picks 7–8 | Slots matched |
|---|---|---|---|---|
| 2023 → 2024 | 12, 2, 10, 7, 8, 6 ✓ | 5, 4, 3, 1 ✓ | 11, 9 ✓ | 12 / 12 |
| 2024 → 2025 | 10, 2, 7, 6, 3, 8 ✓ | 11, 5, 12, 4 ✓ | 9, 1 ✓ | 12 / 12 |
| 2025 → 2026 | 8, 7, 6, 11, 5, 1 ✓ | 9, 3, 4, 12 ✓ | 2, 10 ✗ (swapped) | 10 / 12 |

- In 2025 the 5th-place game's winner (roster 2, 117.8 v 104.7 in Week 16) picked 7th instead of 8th. It is the only miss in 36 slots and looks like a manual order.
- The 2024 case is a test (`test_brackets_reproduce_the_2025_order`).
- The settings agree: `playoff_teams` is 6, the league is a keeper league (`type` 1, `max_keepers` 2), and `loser_bracket_type` is unset (Sleeper's toilet bowl).

Live (7 Dec, standings after Week 12):
- My projected slot is 5, so I pick 1.05, 2.08, 3.05 and so on.
- I have no 6th, 9th or 11th; Brown's Recovery Centre holds my 6th, as `keepers.reacquire` says.
- I hold Tee'z Nuts' 10th and 12th.

## `board.draft` shape
```text
season            2027
adp               {source "Sleeper", list "PPR ADP", updated (Sleeper's latest updated_at, UTC), fetched_at, n}
experts           {source "FantasyPros via DynastyProcess", list "dynasty"|"redraft", label, scrape_date, matched} | null
order             {basis "standings"|"standings and brackets"|"brackets", after_week, my_slot, rounds, type,
                   rule, illustrative: true, note, slots: [{slot, roster_id, team, me}]}
my_picks          [{overall, round, label "3.05", after, likely: [ids]  |  keeper: id, via?: team name}]
no_pick_rounds    [rounds I hold no pick in]
keepers           [{roster_id, team, me, players: [{id, name, pos, cost_round, round, value, pick}]}]   (teams with any)
players           [{id, name, pos, team, adp, adp_rank, xr?, xr_pos?, ours?, keeper?}]   in ADP order
                   ours:   {proj_pts, par, sd, rank, pos_rank, basis?, keep_round? (rostered)} | {none: why}
                   keeper: {roster_id, team, round, cost_round, pick, me, label "Your keeper · rd 2" |
                            "Likely keeper · <team> · rd N"}
unplaced_keepers  only when a keeper's round has no pick (should not happen: the keeper table checks picks)
```

Here is an example from the live check (trimmed):
```json
{"id": "9488", "name": "Jaxon Smith-Njigba", "pos": "WR", "team": "SEA", "adp": 5.4, "adp_rank": 6, "xr": 1, "xr_pos": "WR1",
 "ours": {"proj_pts": 269.7, "par": 126.0, "sd": 54.5, "keep_round": 6, "rank": 2, "pos_rank": "WR1"}}
{"id": "7525", "name": "DeVonta Smith", "pos": "WR", "adp": 44.9, "adp_rank": 44, "xr": 39, "xr_pos": "WR21",
 "ours": {"proj_pts": 199.3, "par": 59.8, "rank": 12, "pos_rank": "WR4", "keep_round": 2},
 "keeper": {"roster_id": 11, "round": 2, "cost_round": 2, "pick": "2.08", "me": true, "label": "Your keeper · rd 2"}}
my_picks[0:2]: [{"overall": 5, "round": 1, "label": "1.05", "after": 4, "likely": ["4034", "9488", "6813"]},
                {"overall": 20, "round": 2, "label": "2.08", "after": 18, "keeper": "7525"}]
```

## Live check (7 Dec 2026, real Sleeper data, the owner's team and team 4 on one shared Ctx)
- There are 311 ADP players (Sleeper updated them 7 Dec 08:51 UTC).
  - 283 are matched to an expert rank (dynasty overall, scraped 4 Dec).
  - 297 have our number, 13 have no number (no 2026 games), and 1 is not valued (Travis Hunter, listed DB).
- Puka Nacua (WR2, our rank 4) and De'Von Achane now have our number. In the mockup they had none.
- There are 20 likely keepers across 12 teams. Mine is DeVonta Smith on 2.08.
- It takes 3 s cold (the ADP fetch and the free-agent rows), 0.2 s warm, and 0 s for a second team. The block is about 70 KB.
- The ADP cache and history files hold no `pts_`/stat fields.

## Wiring (not done here; `build_board.py` and `model.py` untouched)
Add this to `scripts/model.py` `build_board`, right after the "Keeper values for next season" `try` block and before "Trades tab", so the shared keeper cache is filled first:
```python
    import draft_board; d_ = draft_board.build(ctx, inp); board.update({"draft": d_} if d_ else {})   # next season's draft board (More)
```
- `build` never raises. A failure appends "Draft board unavailable (…)" to `inp.warnings`, which `build_board` shows at the top, and returns None.
- The league-wide part runs once a build (`model.shared(ctx, "draft_board")`), and each team adds only its picks and keeper labels.
- `tests.test_draft_board` is added to `OFFLINE_TESTS` in `board.yml`.

## Gaps
- **CLAUDE.md** needs the one-line amendment from the mockup notes. Sleeper's ADP and the expert rank may appear on the draft board, labelled with source and date; Sleeper's projected points stay off the page.
- **Standings tiebreak.** Before Sleeper fills the brackets, the finish uses wins then points for. Sleeper's seeding can differ: in 2025 a 16–12 team with the most points missed the playoffs. Once the bracket is filled, its own playoff teams are used.
- **Partial playoffs.** A team not yet placed by a played game keeps its standings order. Picks 1–2 and 11–12 aren't simulated from the bracket games still to play.
- **Sleeper's real 2027 order** isn't read. When the league renews and its draft has `slot_to_roster_id`, that should override the projection.
- **Our value** is the keeper fit's Weeks 1–14 projection.
  - Players who missed most of 2026 are shrunk by the few-games rule (`CARRY_MIN_GAMES`). Achane has 52.6 points, rank 197, against ADP 12.5.
  - A player with no 2026 games, and the 2027 rookies (in Sleeper's ADP only after the April draft), have no number.
- **`likely` at my picks** is pure ADP order with keepers removed. It doesn't simulate other teams' needs (that was mockup B, "By round", for later).
- **Two picks held in a round:** a keeper uses the later one. This is a judgment call, not league evidence; there are no keepers before 2027.
- **December ADP is thin** (early drafts or carry-over) and will move a lot by August. The page should show `adp.updated`.

## Rank fix: draft order by points over replacement (8 Dec 2026)
**Causes.** (1) `par` is the keeper fit's `E[max(proj - replacement, 0)]`, floored at 0 and sized to compare with a pick's value, not a draft order. Players whose projection sits under its keeper replacement all read about 0 and sort by noise (Achane `par` 2.7, rank 201). (2) Achane (3 games) and Josh Jacobs (3) were the carryover's shrunk 1-3-game rows; they now get no rank. Barkley (9 games, projected 48) and A.J. Brown (4 games, 30) are low in the carryover itself, not a few-games artifact.

**Rule** (`draft_board.our_values`, `replacement_levels`): `vor` = projected points (`proj_pts`) minus the replacement level at his position. The replacement level comes from filling every team's starting slots (`roster_positions` read live, `lineup.starting_slots`, times the team count) from the listed players with `lineup.pick`, so FLEX goes by value across RB/WR/TE. It is the best player nobody starts at that position. A position with no slot gets the pool's best (value 0). `rank` sorts by `vor`; K and DEF come after everyone (`LAST_POS`). `pos_rank` is still by projected points. `par` is kept in the output (the page does not read it). `our_values` now needs `slots` and `teams`; with no `roster_positions` the block fails softly.

**Constant:** `MIN_GAMES = keepers.CARRY_MIN_GAMES` (4). The carryover is fitted on 4+ games; under that the keeper model only shrinks points a game (`research_keeper_fewgames.md`: error 6.5 even after the shrink, rows are guesses). At 4-6 games the error (14.3) is not worse than at 7+ (17.5), so a higher cut isn't supported. A prospect-basis row is fitted on any games and keeps its number. Reason: "Only 3 games this season: no number from us yet".

**Check.** The live build timed out here (15 min, no output), so the saved Week 13 board's `proj_pts` were re-ranked offline with this league's slots (QB, RB, WR, TE, 2 FLEX, K, DEF; 12 teams) and games counted from the cached Sleeper stat lines (Weeks 1-12). 12 rows have no number.
- Rank correlation with ADP over the top 150 (144 with a number): 0.49; skill positions only (138): 0.45. Top-50 ADP players with a number: 48, of which 35 are inside our top 80 (Achane, Jacobs withheld).
- Our top 30 (ADP rank): Gibbs 1 (1), JSN 2 (6), Walker 3 (23), Nacua 4 (4), Burrow 5 (54), Bowers 6 (21), Hubbard 7 (75), Bijan 8 (2), Purdy 9 (104), Lamb 10 (9), McCaffrey 11 (5), McBride 12 (16), Irving 13 (33), D.Smith 14 (44), St. Brown 15 (8), Likely 16 (118), Stroud 17 (170), Chase 18 (3), Cook 19 (12), J.Williams 20 (38), Prescott 21 (91), Jeanty 22 (14), Coleman 23 (152), Watson 24 (68), Kittle 25 (97), Higgins 26 (34), P.Washington 27 (71), Tuten 28 (59), Swift 29 (65), Olave 30 (28).
- Biggest gaps (ADP rank, ours): A.J. Brown 19, 199 (4 games, 30 pts); Barkley 15, 182 (RB55 by points, 48); Eagles DEF 131, 276, Texans DEF 121, 252 (DEF last by rule); Sutton 78, 205 (22 pts); Henderson 48, 172 (6 games, 53 pts); Herbert 83, 207 (QB27, 72 pts); Ravens, Rams and Seahawks DEF.
- Left over: the QBs rank high (Burrow 5, Purdy 9, Stroud 17) because a 1-QB league's replacement QB is low; drafters take QBs later. The low-points veterans are the carryover's view of this season's poor numbers; no change to the keeper model here. The correlation is modest because those rows (and K/DEF) disagree with ADP by 100+ places.
- A test caveat: mutating a file and restoring it within one second leaves a stale `.pyc` (same size and mtime second); clear `__pycache__` or set `PYTHONDONTWRITEBYTECODE=1` when breaking a rule on purpose.
