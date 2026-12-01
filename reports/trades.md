# Trades: value chart, keeper rules and offers

Runtime `scripts/trades.py` (board.trades), offline `scripts/trades_fit.py` (past trades, `reports/trades.json`), keeper rules in `scripts/keepers.py`. Standard library only. Built 25 Nov 2026 (Week 12, the trade deadline week).

## Rules applied
- Two keepers a team; they may be the same position.
- Cost: the round before the round he was drafted (or kept) in this season. The draft round survives a drop and re-pickup by anyone (Caleb Douglas: drafted round 11 by roster 11, dropped Week 3, claimed by Skattle Ranch Week 7 for $26: a round-10 keeper for whoever holds him). Undrafted pickups cost round 7; first-rounders can't be kept; traded players carry their cost.
- At most two seasons in a row, whoever keeps him (from `is_keeper` on every draft back through `previous_league_id`): kept 2025 and 2026 (Daniels, McConkey, Chase Brown, Bowers, CMC, Irving, JSN, ...) means back in the pool for 2027. A gap resets the count (Prescott 2024, 2026).
- A team needs a 2027 pick in the round the keeper costs (`/league/{id}/traded_picks`); two keepers on one round need two picks there, else one moves a round.
- History check: the old rule (a pickup reset the cost to round 7) fits 47 of 51 keepers in 2024–26; today's rule would have fitted 44, so the closed loophole is a real change from 2027. `keeper_cost(..., drop_resets=True)` keeps the old rule for `keepers_fit.py`.
- Deadline: `trade_deadline` 12. Sleeper locks trades when Week 12's last game ends (Monday night, about Tue 1 Dec 06:45 SAST); review is 1 day, so accept by about Mon 30 Nov 06:45 SAST. Draft rounds are read from the draft (13), not `draft_rounds` (3, stale).

## Value chart
One currency: projected points over a waiver pickup, counted like the Waivers tab (rest of season, Weeks 15–17 at 1.5x).
- Rest of season: every player's weeks come from the one function the board uses (`Ctx.ros_live` through `trades.ros_weekly`, since 30 Nov 2026): our own model this week and next, later weeks as on the cards, byes empty, return timelines applied. Every roster and every free agent is valued the same way, so one player has one value on all 12 boards (before, 9 of 165 differed between boards and other teams' QBs were held flat at this week's mean). A team's value is its best legal lineup each remaining week, with a waiver pickup (second-best free agent at the position) filling holes, so need and depth are built in. Games that kick off before a trade could clear review stay with the old team.
- Chart value = the average gain to the other 11 teams' lineups + delta x keeper value (points above replacement next season minus the pick he costs; 0 if not keepable).
- Contention c per team: title odds gained from +10 points a week in `league_sim`, relative to the league average, bounded 0.3–3. Today 0.3 (Brown's Recovery Centre, LAW's Daybreakers) to 1.8 (O-Bijan Kenobi); me 0.68.
- delta (a next-season Weeks 1–14 point in today's points): 0.30 from the league's 30 past trades (the rate that makes them fairest; median trade within 22% of even). Title odds alone say 0.08. The fit is weak: at 0.25 the median imbalance is about the same (21.6%), so treat 0.3 as "keepers matter, but a third as much as this season".
- Picks: the pick curve at mid-round x delta (round 1 = 21, round 10 = 3 points now). FAAB: best waiver target's gain over the league's average FAAB left (0 this week: no free agent beats my roster).
- History: every build writes the week's values to `trade_values_history.json` (ledger branch in CI, `data/` locally); `trend` is the change from the previous week. `score_history` grades each stored week: rank correlation and MAE of its rest-of-season points a week against points a game since. Starts this week, so no score yet.

## Past trades (reports/trades.json)
30 trades since 2023, each valued point in time at the start of its week (half points a game so far shrunk to replacement, half Sleeper's pre-kickoff projection; keeper value under that season's rules) and graded on what each side scored over replacement afterwards plus next season's points if kept. On finished seasons the side our chart favoured outscored the other in 8 of 13 trades with a clear call (62%; small sample).

## Caleb Douglas (WR, MIA, Skattle Ranch)
- Rest of season 10.2 points a week; WR replacement is 10.2, so about +1 over a pickup in an average lineup. Role: 28% target share last four, but Miami is starting Kyle McCord (new, 0.63x league QB efficiency), implied 17.7 a game, out of the NFL playoff race; playoff weeks @GB, LAC, BUF.
- Keeper: round 10, keepable (I hold two 2027 round-10 picks). Projection 118 Weeks 1–14 points next season against a 144 WR replacement; with his upside that's +0.9 over a round-10 pick (+0.3 now). The carryover model can't see rookie growth, so this is the cautious view. Still my best non-DEF keeper option, because every other keeper of mine is spent (two seasons) or costs a traded pick.
- Skattle Ranch: 10-12 with medians, 40% playoff and 8% title odds, c 1.38: they value this season, not keepers. They hold their 2027 round 10, so he's keepable for them too.
- Offers (their loss within tolerance):
  1. Jayden Daniels for Douglas: you +0.3, them −0.2, even. Daniels is spent as a keeper and Caleb Williams covers QB.
  2. Chase Brown + DeVonta Smith for Douglas + Cam Skattebo: you +1.9 (ROS +0.9, keeper +0.9), them −2.7, favours you.
  3. The same plus Xavier Hutchinson: you +3.1, them −2.7, favours you (you drop a spare DEF).
  Bigger gains are elsewhere (trade ideas): e.g. Daniels + Odunze for Jonah Coleman (+21, a round-7 keeper), Daniels + Brown for Hubbard + Breece Hall (+20).

## Tolerances
Offers need my gain > 0, their loss by their own needs and odds no more than max(3 points, 5% of what they give), and by the neutral chart no more than max(5 points, 25%). "Even" when the gains are within max(3, 15%). K/DEF aren't offered (streamed).
