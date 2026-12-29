# One-source audit: every number the page shows in more than one place (before and after)

Owner, 28 Dec 2026: "Same data displaying differently depending on location is inexcusable. Check the entire site.
Not allowed. Is should be pulled from one source, should it not? Keep it simple stupid".

**Lead.** 13 quantity groups, 22 rows, read off the rendered pages of the 12 live boards of 28 Dec 2026 (Week 16,
built 15:03 SAST), phone browser, clock frozen at each board's build time. **8 rows read differently in the browser
today (A), 11 are computed or stored twice and agree today (B), 3 read one field everywhere (C).** The team score is
the worst: the owner's board says 133.3 (hero), 133.6 (Starters band) and 124.6 (Wrap); counting both sides, This
week and Wrap disagree on 12 of 12 boards. Display only: no projection, chance, range or odds is touched, so miss
size (MAE) and pick-right do not apply and none is reported.

**After (Task 3).** 22 rows: 8 read differently in the browser before; after, **6 of those 8 read one field** (rows 1, 2, 3, 4/5/9 as one rule, 8) and **2 are open** (row 6 reserve-list next week, row 7 rest of season basis: each needs the owner's rule, BACKLOG.md §3). Of the 11 B rows, 7 now read one field and 4 were already copies of one field (test only). On the 12 live boards re-rendered with the new page (clock frozen at 15:03 SAST): **one team score per side in every view on 13 of 13 renders** (before: 12 of 12 boards disagreed). 12-board rebuild before/after not run: the 7 GB cache snapshot plus a 7 GB work copy does not fit the 9 GB free disk.

- Harvest: `scripts/dev/onesource/audit.mjs` (README entry in `scripts/dev/README.md`); output
  `/tmp/claude-0/s/411218860976/scratchpad/onesource/audit_before.json` (13 renders: the owner's page and `?team=1..12`;
  `?team=11` equals the owner's page in every audited text).
- Base: origin/main 3694f317. Line numbers are `index.html` unless a file is named.
- Not rendered on these boards, so read from code and the board file only: the median line (Week 16 is a playoff
  week: `beat_median_prob`, `wrap.live.median` null on 12 of 12); "now N%" in Wrap (owner's board only:
  `win_prob_before` is null on the other 11); a starter with an auto-sub still to play (no unplayed starter has
  `slot_value`, so `rowSlot` never ran); a Future lineups tab on teams 2, 3, 9, 11 (season over, no Week 17);
  League's regular-season tiles (bracket weeks); a league suggestion with a win % (in `board.suggestions.league`,
  in no view's text). Start/Sit opens empty (a picker): each rostered player's half is drawn with the page's own
  `ssHalf`; its bar has no text, so the Start/Sit range is the field the bar reads. Trades renders on 12 of 12.

## The table

| # | Quantity | Views and what each reads | Where computed | Before (12 boards) | One field | Readers to change | After |
|---|---|---|---|---|---|---|---|
| 1 | **My team score, this week** | Hero h2 `n1(m.my_mean)` :1708; hero bar label and number `bar(me, m.my_mean…)` :1702-1704, :1711; Starters band `sumStart` :1799, :1895; Wrap hero `n1(M.me)` :2932; Wrap running-score label :2869 and line end `cum_me` :2861 | Simulation mean `scripts/sim.py:952`; page sum of `rowPts` :1447-1452 (viewer's clock, `playedP` :1075); points scored so far `scripts/wrap_live.py:496` | hero / band / Wrap: 11 (owner) 133.3 / 133.6 / 124.6; 1: 143.9 / 142.5 / 131.2; 3: 96.2 / 95.6 / 88.9; 5: 129.4 / 127.2 / 98.5; 6: 115.3 / 115.0 / 103.8; 7: 138.3 / 136.0 / 97.4; 10: 112.2 / 109.5 / 99.0. **7 of 12** (11, 1, 3, 5, 6, 7, 10); 2, 4, 8, 9, 12 (nobody left) agree | new `board.score.me` (+ `left_me`, `final`) | :1708, :1702-1704 and :1711 (number and aria label; the bar's dot and span keep the simulation), :1799 (delete the sum), :1895, :2932, :2869; settled branch :1689 (`m.my_points`); Python: one function beside `model.lineup_worth` (`scripts/model.py:3533`), called once near `scripts/model.py:2583` | **Fixed** (`board.score.me`, `teamScore`): hero / band / Wrap / Wrap line on the re-rendered live boards, owner 133.6 / 133.6 / 133.6 / 133.6, team 7 136.0 everywhere; one value on **13 of 13** renders |
| 2 | **Opponent's score, this week** | Hero h2 `n1(m.their_mean)` :1708; hero bar :1711; Wrap hero `n1(M.them)` :2932; Wrap label :2869 (no Starters band for him) | `scripts/sim.py:952`; `scripts/wrap_live.py:497` | hero / Wrap: 1: 138.7 / 97.4; 7: 144.0 / 131.2; 8: 129.4 / 98.5; 9: 133.3 / 124.6; 12: 112.2 / 99.0; 4: 115.4 / 103.8; 2: 96.2 / 88.9. **7 of 12**; with row 1, **12 of 12** boards have a side that differs | new `board.score.them` (+ `left_them`), from the build's values for his starters (`matchup.opponent_starters` holds no numbers) | same lines as row 1 | **Fixed** (`board.score.them`): team 1 137.6 / 137.6 / 137.6, team 9 133.6 everywhere; one value on **13 of 13** renders |
| 3 | **Starters total, Future lineups** | Band "N projected" `n1(w.total)` :2145; rows `l.proj` / `l.healthy` :2161 | `scripts/future.py:355`: total = sum of **means**; rows are median × chance (`future.py:190`) | band / rows add to: 1: 129.5 / 118.6; 4: 112.1 / 102.9; 5: 120.7 / 112.9; 6: 121.0 / 112.7; 7: 122.6 / 114.5; 8: 133.9 / 126.4; 10: 122.2 / 113.4; 12: 95.0 / 86.0. **8 of 8** boards that have a Week 17 (2, 3, 9, 11 have none) | `future.weeks[].total` = sum of the rows' `proj` (the This week band's rule) | `scripts/future.py:355`; :2145 unchanged. Check `total`'s other readers first | **Fixed** (`future.week_total`: the rows added up as shown; `tests/test_start_sit.py` `test_total_sums_the_rows`, summing means fails). The saved boards carry the old total, so no re-render |
| 4 | **A player in doubt: his number, This week** | Row `shownPts` healthy with asterisk :1480; Start/Sit big number `n1(r.v)` :3469 | `players[].healthy_pts`, `exp_pts`; `start_sit.rows[].v` (`scripts/start_sit.py`) | 1: St. Brown 13.8* (row) / 11.3 (Start/Sit). **1 of 12** (the only unplayed starter in doubt); 9 other pairs agree | one display rule: `shownPts` (healthy with the asterisk; `start_sit.rows[].h` is on the board) | :3469, :3462. Needs the owner's word: the asterisk rule of 3 Dec names This week, Waivers and Future lineups, not Start/Sit | **Fixed** in the page (`ssShown`: healthy* as on his row; the verdict stays on expected points); smoke `same` case "a player in doubt" (fails on the old page: Start/Sit 11.3) |
| 5 | **A player in doubt: his number, next week** | Future lineups row `l.healthy` with asterisk :2161; Start/Sit next game `n1(r.v)` :3469 (`ssEff`, :3343) | `future.py:190-201`; `start_sit.py` next-week row | Start/Sit / Future lineups: 8: Robinson 2.8 / 15.8*; 5: Samuel 3.4 / 12.9*; 6: Tate 3.0 / 12.7*, Monangai 4.8 / 9.4*; 7: Dell 1.3 / 5.4*, Cameron 6.5 / 8.6*; 12: London 4.4 / 13.9*, G. Smith 4.8 / 12.6*, Wilson 10.3 / 11.9*, Boston 5.9 / 7.8*, Kincaid 8.3 / 9.5*. **11 players, 5 of 12** (5, 6, 7, 8, 12); `l.proj` equals Start/Sit's number in all 11; 86 other pairs agree | as row 4 | :3469, :3462 | **Fixed** with row 4 (same helper; Future lineups' healthy* and Start/Sit now one rule) |
| 6 | **Reserve-list player, next week** | Future lineups 0, "IR" :2172 (`l.out`); Start/Sit 2.6, "21% to play · Out (Concussion)" :3462, :3469 | `future.py` out rule; `start_sit.py` next-week value | 5: Charbonnet 0 / 2.6. **1 of 12**, two rules for one player-week | `future.weeks[].lineup/bench/ir[].proj` and `.out` | `scripts/start_sit.py` (next-week `v`, `pp`), or the page reads the Future row for a next-week half | **Open** (BACKLOG.md §3 "One source for every number", Open 2): two served numbers, one changes only by the owner's rule |
| 7 | **Rest of season per week, my players** | Lineup row and card `ros.value_if_plays ?? ros.value` :1970, :1974; Future row :2169; Waivers K/DEF "Yours: … ROS" `k.mine.ros` :2765; Waivers drop line `d.ros` :2756 | `players[].ros` (`Ctx.ros_live`, `waivers.delivered` `scripts/waivers.py:862`); `scripts/waivers.py:4034` (`my_ros`, delivered); drop rows (`scripts/waivers.py:1591`) | row / Waivers: kicker on **12 of 12** (1: Little 9.7 / 9.3; 2: Fairbairn 8.7 / 8.3; 4: Reichard 9.2 / 8.8; …, 0.3-0.4 each; DEF agrees, it has no delivery cut); drop lines on 4 boards (3: Ayomanor 10.2 / 9.9, Helm 8.8 / 8.4, Black 7.2 / 6.8; 9: Henry 12.7 / 12.2, Love 8.2 / 7.8; 11: McConkey 11.7 / 11.2); a spare DEF reads its gain as "/wk" (2: Packers 7.0 / 0.0; 9: Ravens 5.8 / 1.7). Row vs Future row: 97 pairs agree | `players[].ros.value_if_plays` (the rule: "the page shows if-plays per week") | :2765, :2756 (and `scripts/waivers.py:4034` if the line keeps its own field) | **Open** (BACKLOG.md §3, Open 1): if-plays (lineup) vs delivered (Waivers, whose gains subtract delivered values); one basis needs the owner |
| 8 | **Keeper value of a player** | Keepers row "option pts" `n1(x.option)` :3145, :3161; Trades chart "Keep" `n1(c.keeper_value)` :3690 | `scripts/keepers.py:871` (`option_value`); `scripts/trades.py:362-382` (its own keeper value) | Keepers / Trades: 11: Williams 23.0 / 23.1; 1: Coker 12.2 / 12.3; 2: Warren 17.8 / 17.9; 4: Mahomes 23.2 / 23.1; 8: Burrow 31.4 / 31.3. **5 of 114 pairs, 5 of 12 boards**, 0.1 each | `keepers.mine[].option` (and its league rows) | `scripts/trades.py:362-382` reads the keepers row's option; :3690 unchanged | **Fixed** in the page (`keepVal`: the Keepers `option` wherever Keepers lists him; chart value only for the rest) |
| 9 | Range of a player in doubt | Row bar `rangeOf` (his if-plays range) :1484; Start/Sit bar `spanMini(r.r)` :3470 | `players[].range.plays`; `start_sit.rows[].r` (the mixed range) | 1: St. Brown row 5.7-27.8 / Start/Sit field 0.0-26.2 (field, the bar has no text). 1 of 12; 9 other pairs agree | `rangeOf`'s rule (`range.plays` for a player in doubt) | :3470. Goes with row 4 | **Fixed** with row 4 (`ssRange`: `rp`, his if-plays range, for a player in doubt) |
| 10 | Win % this week | Hero ring `Math.round(m.win_prob*100)` :1700, :1706; Wrap "now" `pct(M.win_prob_now)` :2916, :2929; league suggestion "(61% to win)" | `scripts/sim.py:951`; copied at `scripts/wrap_live.py:533`; league simulation `scripts/league_sim.py:447`, `:472`, worded at `scripts/suggestions.py:1427`, `:1456` | ring equals Wrap's field on 12 of 12 (Wrap prints it on the owner's board only: 100% / 100%). `league_odds.playoff_swing[week].win_prob` differs in the board file on 8 boards (1: 64 / 61; 5: 94 / 92; 7: 36 / 39; 8: 6 / 8; 10: 100 / 95; 12: 0 / 5; 6: 100 / 98; 4: 0 / 2), printed in no view today | `matchup.win_prob` | :2929 reads `b.matchup.win_prob`; `scripts/suggestions.py:1427`, `:1456` read `board["matchup"]["win_prob"]` for the board's week | **Fixed**: Wrap "now N%" reads `matchup.win_prob` (the ring's field); smoke `same` (fails on the old page: "now 55%"). The league simulation's own win % is printed in no view (unchanged) |
| 11 | Win % next week | League "Week 17 47% to win" :3248; Future lineups tab "47% to win" :2134 | `league_odds.playoff_swing[].win_prob`; `future.weeks[].matchup.win_prob` | agree on 8 of 8 boards with a Week 17 (1: 47 / 47; 8: 57 / 57) | `league_odds.playoff_swing[].win_prob` | :2134, or leave if `future.py` copies it (check) | One field: `future._matchup` copies `league_odds.playoff_swing[].win_prob`; agree 8 of 8; no change |
| 12 | Chance to play, in words | Row `astWords` `Math.round(chance*100)` :1476, :1961; with / without :1946; Future row :2167; Waivers :2551; Start/Sit `pct(r.pp)` :3462; build texts `model.to_play` `scripts/model.py:3042` | `players[].p_play` (4 decimals); `start_sit.rows[].pp` (2 decimals); `future…chance` (2 decimals) | 10 this-week and 11 next-week pairs agree (St. Brown 82% in both). Three roundings of one chance: 0.815 can read 81% in one view and 82% in another | `players[].p_play`, one page helper (`astWords`' rounding) | :3462, :1946, :1961 call one helper | **Fixed**: one wording `toPlay` (every "N% to play"); Start/Sit `pp` keeps `p_play`'s 4 decimals. Future's 2-decimal chance left (agrees today) |
| 13 | Pre-kickoff projection of a played player | Row "Projected N before kickoff" `p.exp_pts` :1964; Wrap misses `p.pre.exp_pts` :2892 | `players[].exp_pts` (ledger pregame); `wrap.live.players[].pre` (`scripts/wrap_live.py`) | 155 pairs on 12 boards, all agree | `players[].exp_pts` | none needed if `pre` is a copy; say so in a test | Copy of one field (`wrap_live` copies the ledger pregame); agree 155 of 155; no change |
| 14 | Points a player scored | Row `actual_pts` :1449; Wrap `p.pts` :2906; Start/Sit "Week 16: N pts" `r.wp` :3460 | three board fields from Sleeper's points | every played row agrees on 12 of 12 | `players[].actual_pts` | none; test only | Copies of Sleeper's points; agree on every played row; no change |
| 15 | Who is still to play | Wrap `M.my_left` :2916; Wrap median line `med.my_left` :2930; Future weeks note "8 of your 9 starters have played" (`scripts/coming.py:287`); the page's own `playedP` :1075 (viewer's clock) feeding the band | `scripts/wrap_live.py:499`, `:568`; `scripts/coming.py:287`; :1075 | counts agree on 12 of 12 at the build's clock (11: 1; 5 and 7: 2); four computations, and the page's moves with the viewer's clock | `board.score.left_me`, `left_them` | :2916, :2930; `scripts/coming.py:287` | **Fixed** for Wrap and its median line (`board.score.left_me`); the coming-weeks note is **open** (BACKLOG.md §3, Open 3; agrees 12 of 12) |
| 16 | Median game | Hero "N% to top the median" `m.beat_median_prob` :1709; Wrap "Median: …" :2930 | `scripts/sim.py:964`; `scripts/wrap_live.py:534`, `:580` | not rendered on any of 12 (playoff week); two computations | `matchup.beat_median_prob`; the cut and margin from `wrap.live.median` with `board.score.me` | :2930 | **Fixed**: the median line's "N to play" reads `board.score`; smoke `same` (fails on the old page: ", 5 to play") |
| 17 | Free agent's number this week | Waivers tile `x.this_week` :2539, :2579, :2664; Start/Sit `r.v` :3469 | `scripts/waivers.py`; `scripts/start_sit.py` | 36 pairs, all agree | `start_sit.rows[].v` | none today; test only | Copies of one number; agree 36 of 36; no change |
| 18 | FAAB left | Best adds header `w.faab_left` :2562; plan tile `P.faab_left ?? w.faab_left` :2715; League FAAB :2793-2794 | `waivers.faab_left`; `waivers.plan.faab_left` | 12 of 12 agree (11: $0 everywhere; 6: $195) | `waivers.faab_left` | :2715 | **Fixed**: the plan tile reads `waivers.faab_left`; smoke `same` (fails on the old page: "$7") |
| 19 | Title, playoff, last-place odds | League tile `p0(me.title_prob)` :3243, :3281-3282; table :3272; More line `Math.round(…*100)` :3093-3094; suggestion text `pct()` (`scripts/suggestions.py`) | one field, `league_odds.teams[]`; three formatters | 12 of 12 agree (1: 31% / 31%; 12: 53% / 53%). Under 0.5% the tile says "<1%" and the More line "0%" | same field, one formatter (`p0`) | :3093-3094 | **Fixed**: the More line uses the League tab's formatter (`pOdds`: "<1%" in both) |
| 20 | Keeper round | Keepers row :3144; Trades chart `c.keep_round` :3687; Waivers mark `keepMark` :2413 | `keepers.py` rows; `trades.chart[].keep_round`; `waivers…keeper.round` | 32 Keepers-Trades and 10 Keepers-Waivers pairs agree | `keepers` rows | none today | Copies; agree 42 of 42; no change |
| 21 | Future weeks summary line | More line `C.summary` :2332; view flag | one field `coming.summary` | 12 of 12 agree | – | – | – |
| 22 | League table (record, points, odds per team) | League view :3255, :3272, on every board | `league_odds.teams[]` | identical text on 12 of 12 boards | – | – | – |

Also one field everywhere (C): last week's result in Wrap (`wrap.prev.lineup`: "124.0 – 103.5", tile "You 124.0").

## Ranked fix list

**A: wrong in the browser today**
1. Team score, mine (row 1): 7 of 12 boards, up to 40.9 apart (team 7: 138.3 hero, 97.4 Wrap). `board.score.me`.
2. Team score, the opponent's (row 2): 7 of 12, up to 41.3 (team 1). `board.score.them`. Rows 1 and 2 together: 12 of 12.
3. Future lineups Starters total against its own rows (row 3): 8 of 8, 7.5 to 10.9. `scripts/future.py:355`.
4. Rest of season per week, lineup row against Waivers (row 7): 12 of 12 (kickers), 0.3 to 0.5. :2765, :2756.
5. A player in doubt in Start/Sit against his row or Future lineups (rows 4, 5, 9): 6 of 12 boards, 12 players, up to 13.0 (Robinson). One display rule; needs the owner's word.
6. Reserve-list player next week (row 6): 1 of 12 (Charbonnet 0 against 2.6). `scripts/start_sit.py`.
7. Keeper value, Keepers against Trades (row 8): 5 of 12 boards, 0.1. `scripts/trades.py:362-382`.

**B: two computations, agree today**
8. Win % this week (row 10): :2929; `scripts/suggestions.py:1427`, `:1456` (the league simulation's own win % is already 2 to 5 points off the ring in 8 board files, shown in no view on these boards).
9. Who is still to play (row 15): :2916, :2930, :1075; `scripts/coming.py:287`; `scripts/wrap_live.py:499`, `:568`.
10. Median game (row 16): :1709, :2930; `scripts/sim.py:964`, `scripts/wrap_live.py:580`.
11. Chance to play, three roundings (row 12): :1476, :1946, :1961, :3462.
12. Win % next week (row 11): :2134, :3248.
13. Odds formatters (row 19): :3093-3094 against :3243, :3281.
14. FAAB (row 18): :2715.
15. Pre-kickoff projection, points scored, free agent's number, keeper round (rows 13, 14, 17, 20): two or three board fields each, equal on every pair; a test that they stay equal is the whole fix.

**C: one field everywhere, no action:** rows 21, 22, last week's result.

## Diagnostics (never gating)
- My board's opponent score against his own board's hero: 1 sees 138.7, team 7's own page 138.3; 4 sees 115.4, team 6's
  own 115.3; the other 10 match. Against his own Starters band: 9 sees 133.3, team 11's band says 133.6.
- Gap between the simulation mean and the sum of the rows (what `board.score` will show), my side: 11: −0.3;
  1: +1.4; 3: +0.6; 5: +2.2; 6: +0.3; 7: +2.3; 10: +2.7; 0 where nobody is left.

## Project review (29 Dec 2026): verdict and how the fresh checker's gaps were answered

**Verdict: not passing yet (inconclusive).** Pre-registered primary `one_source_totals / board_score` (one variant,
reported). Display only: nothing is scored, so `protocol.verdict` (per-season MAE gains) has no input and returns no
adoption path; miss size (MAE) and pick-right do not apply because no served player number moves. The registered PASS
list decides: items 1, 2, 3 and 5 pass; **item 4 (boards before/after on all 12 boards) has not run**, and the
registration says a missing item means not merged.

Fixes in this review (commit 15dbe3d2), then `python3 -m unittest tests.test_page tests.test_week_timing_page`:
"Ran 133 tests in 2994.676s OK (skipped=2)" (before: 8 failures).

1. **Full page suite (8 failures): closed.** All eight pass; see 2 to 5.
2. **A starter kicked off since the build: closed.** `teamScore` (index.html) takes off the number the build counted
   for a starter the page's clock says has kicked off (his spot's worth or projection × chance) and drops him from
   the to-play mark, once, so hero, Starters band and Wrap still print one number and the rows add to it (week timing
   D2: never his projection). The smoke check now compares the rows with the shown total on every board, with no
   same-clock exemption. The opponent's side can't be adjusted the same way (a board has no per-player rows for him).
3. **Start/Sit, a player in doubt: tests closed; the rule waits for the owner.** The smoke check now expects his
   healthy number with the asterisk once (as his lineup row), and the four Start/Sit cases pass. The brief's audit
   list names Start/Sit and says every mismatch is fixed by reading one field; the asterisk rule itself names This
   week, Waivers and Future lineups only, and no line of `reports/owner_decisions.jsonl` covers Start/Sit. Kept as
   built; the owner's yes or no is the open question (no: revert `ssShown`/`ssRange`, three lines).
4. **Fixtures with a stale total: closed.** `as_built` recomputes `board.score` from the edited rows also when
   `stamp=False` (which only keeps the fixture's in-doubt flags).
5. **League menu line's deliberate break: closed.** The break targets the `pOdds` string the page now uses and fails
   the test again.
6. **Boards diff on 12 boards: open.** Not run: a build needs a 7 GB private copy of the cache and the shared disk
   had 8.2 GB free with other jobs running. Partial evidence only, not the registered check: the offline fixture
   board built at origin/main and at HEAD (with and without waivers, numpy hidden) differs in exactly one key,
   `score` (absent before); every other value is identical. `future.week_total` and Start/Sit's `pp` (3 to 4
   decimals) are read by the page only (no Python reader of a future week's `total`).
7. **The opponent's covers: rebutted, wording corrected.** The auto-subs on a board are the ones that board
   recommends to its own team; the build knows of none for the opponent, so "slot worth with an auto-sub still to
   play" has no case on his side and each of his starters counts projection × chance. The simulation's bench covers
   (`sim.attach_covers`, share = 1 − `lineup_dnp_factor`) are an odds input, not a set sub, and stay in the win %.
   The checker is right that the 26 Dec line "Assume none were set" is about subs set earlier, not this; the
   docstring no longer cites it. His own board can show another number before kickoff (his suggested lineup): the
   registered non-gating diagnostic (team 1 142.5 on its own board, 144.2 as team 7's opponent).

Switches: none touched (`data/blend_switch.json`, `data/own_switch.json` and every `data/*params*.json` equal main).

`scripts/dev/pr_ready.py --only` (17 offline modules: team_score, future, start_sit, public_board, dev_tools, wrap_live,
offline, league_boards, display, suggestions, auto_sub, sub_slot_value, gameclock, final_confirmed, words, matrix, trades):

    gate: PASS | numpy: Ran 777 tests in 63.560s OK (skipped=1) | no numpy: Ran 777 tests in 60.473s OK (skipped=1)
    docs: PASS | missing lines and tokens: 0
    merge: PASS | no conflicts with origin/main
