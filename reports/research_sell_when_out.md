# Research: should a team that is out sell points for keepers?

22 Dec 2026. Job 12 of `reports/research_stakes_edges.md` (owner, 23 Dec 2026, on whether the site should ever
suggest selling current points for keepers or picks once playoff odds are low: "Yes, research it"; creators
"aren't always right", so their advice is a hypothesis). Research only: no live code or number changes.
Code: `scripts/dev/sellout/measure.py`, `history.py` (numpy; read Stage 4's point-in-time cases, `scripts/dev/stage4/odds.py`).

## Verdict
- **There is a measurable sell rule, and half of it is already in the trade engine.** On the owner's goals
  (playoffs 1, title 1, avoid last 0.5) a point sold by a team under 2% for the playoffs costs a quarter of what
  it costs the average team (0.26×; under 5%: 0.34×). `trades.C_MIN` 0.3 is that number: the floor was a
  judgment ("even a team out of the race plays its season out"); it is now measured, and it is the toilet bowl.
- **The threshold depends on the price.** Break-even keeper points per chart point sold (next season counted in
  full): 0.38 under 2%, 0.47 at 2–5%, 0.73 at 5–10%, 0.96 at 10–15%, 1.14 at 15–20%, about 1.5 from 30% up.
  **At one keeper point per chart point, selling is net positive under about 15% playoff odds (interval 10% to
  20%).** Under 10% it is clear (0.73, interval 0.70 to 0.77). No team under 25% in Weeks 6–12 made the playoffs
  (0 of 13 team-seasons, 2023–26).
- **The toilet bowl is the whole cost for a team that is out.** Under 2%, 100% of the cost is last-place odds:
  selling a 3-point-a-week starter at Week 9 adds 1.4 points to last-place odds (from about 15%). With
  avoid last at 0 the cost is nil and any price is a good sale; at 0.5 the seller needs 0.4 keeper points a point.
- **What the engine does not do:** (a) it never says "sell": a team at 1% sees the same Trades tab; (b) its
  contention weight reads title odds only, so it under-weights a point for bubble teams (10–25%: 0.64× v 0.86× on
  the goals; 25–50%: 0.89× v 1.12×) and over-weights it for locks (75%+: 1.45× v 0.87×); (c) it counts a
  next-season point at 0.30 of a point now (fitted on the league's trades); the simulation on the goals says 0.74
  at Weeks 6–12. With 0.30 the engine's break-even for an out team is about 1.0 keeper point a point, so it would
  not have proposed 5 of the 6 sales this league's low teams made.
- **Small data, said plainly.** 9 team-seasons under 10%, 13 under 25%, 3 decided last places. The intervals are
  bootstraps over team-seasons of a simulated quantity: they carry which teams were low, not the simulator's own
  error (Stage 4: skill 11.5%, title and last-place columns too few to grade). The rule is a model result checked
  for sense against 30 trades, not a fitted threshold.
- **Proposed:** a "Sell" line on Trades for a team under 10% before the deadline (job A below), and a registered
  test of the contention weight on the owner's goals (job B). Both need the owner.

## 1. Creator view (hypotheses, not rules)
Read through search summaries only: the sites could not be fetched from this session (fantasypros.com and the
others have to be allowed in the session's network settings to read them in full). One line each.

| # | Source | Claim (hypothesis) |
|---|---|---|
| 1 | FantasyPros, May 2020, "Leveraging your assets as a non-contender" https://www.fantasypros.com/2020/05/navigating-the-trade-deadline-leveraging-your-assets-as-a-non-contender-fantasy-football/ | A team that is out sells what has no value past this season; standing still is the worst choice. |
| 2 | FantasyPros, Oct 2022, "Trade deadline guide" https://www.fantasypros.com/2022/10/fantasy-football-trade-deadline-guide-strategy-advice-2022/ | With 1–3 keepers treat the deadline like redraft; from half a roster kept, like dynasty. Be honest about contending. |
| 3 | RotoWire, 2026, "Fantasy football trade deadline 2026" https://www.rotowire.com/football/article/when-is-the-fantasy-football-trade-deadline-2026-dates-for-espn-yahoo-and-sleeper-146380 | In redraft a team that is out gains little from trading; in keeper leagues it sells ageing players to contenders. |
| 4 | RotoWire, "How to run a keeper league" https://www.rotowire.com/football/article/how-to-run-a-fantasy-football-keeper-league-13514 | Owners who are out take the first offer and sell contributors "for peanuts". |
| 5 | Footballguys, "Incorporating keepers" https://www.footballguys.com/article/Incorporating_Keepers | Late sales swap players who won't be kept for picks; the return falls toward the deadline as sellers pile up. Each league has its own prices. |
| 6 | ESPN, 2026, "Dynasty and keeper league advice at the trade deadline" https://www.espn.com/fantasy/football/story/_/id/50585589/dynasty-league-trade-deadline-advice | Keep fielding a competitive team while rebuilding; act rather than wait. |
| 7 | Footballguys forum, "Keeper leaguers: how do you combat teams tanking?" https://forums.footballguys.com/threads/keeper-leaguers-how-do-you-combat-teams-tanking.735365/ | Leagues police fire sales (notice to all, traded players not keepable): selling hurts the league's games. |
| 8 | Footballguys, 2021, "Trapping the best keeper" https://www.footballguys.com/article/2021-trapping-the-best-keeper | The best keepers are late-round steals; shop for them before the season ends. |
| 9 | Sleeper support, "Consolation bracket vs toilet bowl" https://support.sleeper.com/en/articles/2203534-consolation-bracket-vs-toilet-bowl | In a toilet bowl the loser advances, so a team that is out still has something to lose. |

**Against our data.** 1, 3, 8: hold, with a price (§2c). 2: holds here in size, two keepers bound the gain (§2e).
4: holds, 3 of 4 sales by teams at 5% or less went under break-even (§2d). 5: not testable (too few trades).
6 and 9: hold, the cost of selling is not zero and it is all last place (§2b). Nobody gives an odds cut: ours is new.

## 2. Measurement on this league, 2023–26

### a. Method
- **Point in time:** Stage 4's cases (`league_backtest.py` inputs: rosters as of each week, results from earlier
  weeks, walk-forward projections), as-of Weeks 6–12 (the deadline is Week 12 in all four seasons): 336
  team-weeks, 48 team-seasons. Simulator: Stage 4's numpy copy of `league_sim.simulate` at today's `TAU` 48 and
  `BLEND` 0.5, 20,000 draws, the same draws for base and sale.
- **Goal:** G = 1 × P(playoffs) + 1 × P(title) + 0.5 × (1 − P(last)) (`config.json` `goals`).
- **Now:** a team's lineup 3 (and 6) points a week weaker from the as-of week through Week 17; cost in G per
  chart point sold (a point a week, Weeks 15–17 at 1.5×: `trades.py`'s currency). 3 and 6 give the same rate.
- **Next:** each season's as-of Week 1 case, one team 3 points a week stronger all season: G per season point
  = 0.00068 (48 team-seasons, interval 0.00067 to 0.00069). A keeper point (`keepers` value: season points over
  replacement, less the pick) is taken as one such point. So 10 keeper points = +0.68 points of G next season.
- **Break-even rate** = cost now ÷ 0.00068: the keeper points a team must get per chart point sold. Next season
  counts in full (no discount); §2c shows the league's discount.

### b. Cost of a point sold, by playoff odds (Weeks 6–12)
| Playoff odds | Team-weeks (team-seasons) | Made playoffs | Finished last (decided) | Cost, G ×10⁻³ a chart point | of which playoffs / title / last | Break-even keeper points a point (95%) |
|---|---|---|---|---|---|---|
| under 2% | 15 (8) | 0 | 1 of 10 | 0.26 | 1% / 0% / 99% | 0.38 (0.36–0.39) |
| 2–5% | 5 (4) | 0 | 0 of 4 | 0.32 | 28% / 8% / 64% | 0.47 (0.38–0.55) |
| 5–10% | 6 (6) | 0 | 0 of 5 | 0.50 | 46% / 17% / 36% | 0.73 (0.70–0.77) |
| 10–25% | 27 (13) | 0 | 1 of 21 | 0.80 | 58% / 19% / 22% | 1.17 (1.07–1.29) |
| 25–50% | 109 (30) | 34 | 13 of 77 | 1.04 | 66% / 20% / 14% | 1.52 (1.46–1.59) |
| 50–75% | 125 (33) | 91 | 6 of 101 | 1.01 | 64% / 26% / 10% | 1.48 (1.43–1.53) |
| 75%+ | 49 (16) | 43 | 0 of 34 | 0.83 | 45% / 47% / 8% | 1.22 (1.08–1.41) |

Finer, around the cut: 10–15% 0.96 (0.83–1.11; 4 team-weeks), 15–20% 1.14 (0.98–1.25; 9), 20–25% 1.25
(1.12–1.41; 14), 25–30% 1.35 (1.21–1.51; 16), 30–40% 1.57.

- **What the rest of the season bought the low teams:** nothing in the playoffs (0 of 9 team-seasons under 10%,
  0 of 13 under 25%); 1 of the 7 decided team-seasons under 10% finished last.
- **Toilet bowl:** the last-place share of G is weighted 0.5 already. A team under 10% selling 3 points a week at
  Week 9 (31.5 chart points) loses 1.0 point of G and adds 1.4 points to its last-place odds. Its stated
  last-place odds are only 13–16% against 10% for a bubble team: the toilet bowl is close to a lottery among
  seeds 7–12 (two of the three decided last places were at 25–50% in Weeks 6–12).
- **By week:** the league-average cost of a point rises from 1.19 (Week 6) to 1.48 (Week 12) keeper points; for
  teams under 10% it falls from 0.78 (Week 8) to 0.40 (Week 12). The case for selling is strongest at the deadline.
- **Stated odds run a little soft in the middle** (25–50%: 31% made it against 40% stated; 10–25%: 0 of 27), so a
  cut on stated odds is, if anything, cautious.

### c. Which price, and so which threshold
| Price a seller gets (keeper points per chart point) | Selling is net positive on the goals when playoff odds are |
|---|---|
| 0.4 | under 2% |
| 0.75 | under 10% |
| 1.0 (the engine's own fair price for an out team: 0.3 ÷ 0.305) | under about 15% (interval 10–20%) |
| 1.5 or more | at any odds |

- **If next season counts less than this one,** divide the price by the weight. The league's trades price a
  next-season point at 0.30 of a point now where the goals say 0.74, a weight of 0.41. At 0.41 a team under 2%
  needs 0.9 keeper points a point, 5–10% needs 1.8, 20–25% needs 3.0. The weight is the owner's to choose.
- **The engine's title-only weight for next season** read 0.11 on the Week 13 board; the same sum on title odds
  at Weeks 6–12, with the keeper counted in the playoff weeks too, is 0.52 to 0.86.

### d. The league's trades (30 since 2023, `reports/trades.json`, values as charted then)
- In 9 the side with the lower playoff odds gave points and got keeper or pick value; 6 of those sellers were at
  26% or less, all in Weeks 8–12: 2025 Week 10 (21%, 0.69 keeper points a point; 0%, 0.10), 2026 Week 8 (26%,
  2.2), Week 9 (4%: 0.55 and 0.20), Week 12 (0%, 0.32: 71 chart points for 23 keeper points).
- So the low teams here already sell, at the deadline, at a median 0.44 keeper points a point. For the four
  sales at 5% or less the break-even is 0.38–0.47 and they got 0.10, 0.20, 0.32, 0.55: three of four sold too
  cheaply even with next season in full. Creator claim 4 fits; four trades prove nothing.
- 3 trades went the other way (the lower side at 17–40% bought points with keeper value); none under 10%.

### e. What there is to buy (Week 13 board of 1 Dec 2026, one snapshot)
- Three teams were at 1% or less. One held no keeper worth a point; the other two already held two (34 + 16 and
  76 + 28 season points), so a third keeper adds nothing unless it beats their second.
- Spare keepers (a team's third and later) across the league: 23, 13, 9, 8, 6, 5, 4, 4 season points, 71 in all;
  the two teams already in the playoffs held 23 and 6 of them. The best buy for the team with none, 23 + 8
  points, is +2.1 points of G next season, against about 1.0 lost for 31.5 chart points sold.
- **Two keepers a team bound the gain:** a sale is worth what it adds to the seller's best two, and the supply is
  a handful of players. This is a small, real edge once or twice a season, for one to three teams.

## 3. Proposed jobs (both need the owner)
**A. "Sell" line on Trades (M; Opus build + reviewer; `trades.py`, `trade_tools.py`, `index.html`).**
- When: regular season, trades open, the board's team under the cut for the playoffs (proposed 10%: the cost is
  0.73 or less and nobody under it made the playoffs; 15% is the edge of the interval).
- What: one line leading Trades, then at most three offers from the existing search, restricted to my players
  with rest-of-season value and no keeper value against keepers that would enter my best two (a team's spare
  keepers first, `keepers.surplus`). Fair = the existing fair test with my point weighted at the measured weight
  for my odds. Our numbers only; no "tank"; the last-place cost is stated.
- Words (≤ 140 characters; names are an example): "3% for the playoffs. Sell points for a keeper: Kupp for Tuten adds 23 next season;
  last-place odds up 1 point."
- Tests: 0.5% and 5% lead with it, 20% doesn't; past the deadline or off-season no line; a team with two better
  keepers gets none; no offer names a pick a team needs.

**B. Contention weight on the owner's goals (research first; registered; Opus + reviewer; `trades.contention`).**
- Today's weight is title odds only, floor 0.3. On the goals: under 5% 0.26–0.34 (the floor holds), 10–25% 0.86
  v 0.64, 25–50% 1.12 v 0.89, 75%+ 0.87 v 1.45. Test: the 13 finished trades with a clear call and the chart's
  outcome record, old weight against new; `stakes.py` already scores waiver moves on these goals.
- With it, the next-season weight (0.30 from the league's trades against 0.74 from the goals): which one prices
  my side of an offer.

**Owner's decisions:** 1. Should the site say "sell" at all? 2. The cut: 10% (proposed) or 15%. 3. How much a
next-season goal counts against this season's (1.0, the league's 0.41, or between). 4. Job B: go or no.

## Limits
- Simulated costs, not realised ones: 48 team-seasons cannot show a 1-point change in last-place odds.
- The keeper point = lineup point step assumes `keepers` values are unbiased; their SD is large (the option).
- Trade values are the chart's as recorded then; six sales are an anecdote.
- The keeper market is one snapshot after the deadline; point-in-time keeper values for 2023–25 were not rebuilt.
- A seller's weaker lineup also moves rivals' odds (their head-to-head and median games); not measured.
