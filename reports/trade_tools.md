# Trade tools: suggested trades, search, analyser (Nov 2026)

Owner's ask: "Suggested trades, a search bar for who I want to trade for, and a trade analyser if someone offers me one."
Week 12 is the last trade week; a trade has to be accepted by about Monday 30 Nov 06:45 SAST.

`scripts/trade_tools.py` adds three things to `board.trades`, all on the Trades tab's own currency (`scripts/trades.py`):
rest-of-season points over a waiver pickup through each team's best legal lineup each remaining week, playoff Weeks
15–17 at 1.5×, weighted by how much a point moves that team's title odds (0.3–3), plus next-season keeper value × delta.
"Realistic" is the tab's rule: the offer gains me points, and the other team loses no more than max(3, 5% of what it
gives) by its own values and no more than max(5, 25%) on the neutral chart.

## 1. Suggested trades (`suggested`)
- Every QB/RB/WR/TE on another roster is searched as a target (below). Every realistic offer that turns up is pooled,
  analysed and tagged:
  - **Fills a weak spot**: a player I'd get starts at least half the remaining weeks at one of my two weakest positions
    (`trades.weak_positions`).
  - **Playoff weeks**: my lineup gains 3+ points over Weeks 15–17.
  - **Buy low / sell high**: our rest-of-season positional rank vs FantasyPros' ROS rank (`inp.signals.experts`), 6+
    places apart. Display only: expert ranks can't be dated, so they never change a value.
  - **Keeper upside**: 3+ next-season points (× delta), naming the player who becomes a 2027 keeper.
  - **Frees a bench spot**: I give more players than I get.
- Ranked by my gain. The best simple swap (3 players or fewer) and the best of each kind are taken first so every kind
  with an offer shows; at most two with one team and one per main player received; ten in all.
- Each carries one line of why and who it favours (`trades.favours`).

## 2. Search (`search.players`)
- For each QB/RB/WR/TE on another roster (125 this week): what he's worth to me (my gain if he came for nothing,
  after my drop), to his owner (their loss if he left for nothing, by their contention and keepers), the chart value,
  our and FantasyPros' ROS ranks, and the top 3 realistic offers to get him.
- Packages: him alone or with one of their next four by chart value, against every 1–3 player set of mine whose chart
  value is close (|Δ| ≤ 50% + 10), closest 36 evaluated per set; the two most promising are retried with a pick, a pick
  swap or FAAB (`trades._balanced`). An offer that is just a better one plus throw-ins is dropped.
- No realistic offer: "they value him at X; your best package (…) leaves them −Y, more than they'd accept (−tol)",
  with that closest package shown.
- Time budget 25 s (the search stops and says so); live it takes ~10–12 s (22,400 packages) on top of a ~3-minute build.

## 3. Analyser (`engine`, client-side)
- Pick the team, tap players and picks each side, type FAAB. The page runs the same model as the board in JS
  (`ttEngine` in index.html): best-lineup fill per week, current-week locks, IR placement and forced drops, the
  legality check, keepers with the picks held (best two, a round over), contention weights, FAAB value.
- Verdict: **accept** when I gain 1+ point; **decline** when I lose more than max(8, 25% of what I give on the chart);
  in between, **counter** with the one change (keep one of my players, add one of theirs, add one of their picks, or
  ask for FAAB in $5 steps) that gets me 1+ point while they lose no more than their tolerance, the one they'd like
  best; with no such change, accept if I'm not losing points, else decline.
- Why: starts gained and lost per player over the remaining weeks, Weeks 15–17 lineup points, points by week, my best
  two keepers before and after, forced drops on either side, players whose Week 12 game kicks off before the trade
  clears (they count for the old team), and who it favours. "Load the counter" applies it.
- Every offer card has "Analyse this trade".
- Python reference: `trade_tools.analyse` (on `trades.League.evaluate`). `tests/test_trade_tools.py` runs the page's
  engine block under Node on two synthetic leagues (≈140 trades incl. illegal ones, counters, accepts, declines) and
  requires the same legality, verdict, gains (±0.01), weekly points, starts, keepers, drop counts and counters.
  Changing the playoff weight in the JS alone fails it.
- The universe is rounded as exported (`trade_tools.rounded`) and all Python tools run on that, so board and page agree.

## Live, Week 12 (built Thu 26 Nov 11:43 SAST)
Top 5 suggestions (my gain / theirs, by their own values):

| With | You give | You get | You | Them |
|---|---|---|---|---|
| We will we will Brock you | Pickens, Daniels, D. Smith + 2027 R3 | Barkley, K. Walker III + 2027 R1 | +35.1 | +2.8 |
| We will we will Brock you | Chase Brown, Pickens, Daniels + $5 | McCaffrey, K. Walker III | +32.2 | −0.8 |
| Wentz upon a time | Chase Brown, Daniels, Odunze | KC Concepcion Jr., Hubbard + 2027 R7 | +29.2 | −3.1 |
| Brown's Recovery Centre | Daniels, Odunze | Jonah Coleman + 2027 R8 | +26.0 | −3.0 |
| Brookshank Redemption | Daniels, Odunze, McConkey + 2027 R3 | Jordyn Tyson, Tuten + 2027 R1 | +24.8 | +1.5 |

Most of the gain is filling my weak RB spot and keeper value (Walker, Hubbard, Coleman become 2027 keepers);
Jayden Daniels, my backup QB, is in almost every package because he's worth far more to QB-needy teams than to me.

Analyser examples (live):
- Wentz offers Kyren Williams for Caleb Williams + Chase Brown: **decline**, you −19.3, Weeks 15–17 −11.9.
- I offer Chase Brown for Chuba Hubbard: **accept**, you +17.7 (this season +2.2, keeper +15.5); Hubbard becomes a keeper.
- Brookshank offer Tony Pollard for Chase Brown: you −2.8 → **counter**: ask for their 2027 round-6 pick (you +3.1, them +1.1).

## Board size and build time
- `board.trades` grows by 80 KB compact (engine 21 KB, search 54 KB, suggestions 4 KB): the board file (written with
  indent=1) goes from 375 KB to 543 KB, but gzipped as GitHub Pages serves it only from 38 KB to 57 KB (+19 KB).
- Build: +10–12 s for the search and suggestions (no network).

## Not done / caveats
- Values are the Trades tab's: K and DEF count nothing (streamed); a DEF can show as a "keeper" when the keeper model
  says so.
- The chart-closeness prefilter and 36-package cap can miss a lopsided-looking package that is realistic because of
  contention; the time budget never bound this week.
- Drop choices on exact ties can differ between Python and JS (set order); values can't.
