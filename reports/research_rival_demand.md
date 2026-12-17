# Rival demand: how often a claim is contested, and can we see it coming (17 Dec 2026)

Owner's decision (option card, 17 Dec 2026): "Start now (Recommended)" for "Start the rival-demand research
(Fable) now? It measures how many teams chase the same player (e.g. Chiefs DEF in 7 of 12 plans at an
'uncontested' $2) from this league's claims, so bids account for it."

Code: `scripts/research_rival_demand.py` (offline, about a minute). Results: `reports/registry/rival_demand_20261217.json`;
registered rule and every variant: `reports/registry/rival_demand_20261217.jsonl`. Research only: no bid, plan,
page or data file changed. Follows `reports/research_gap_hunt.md` (item 2) and `reports/bid_bye_fixes.md`.

## Summary

| Finding | Evidence | Rows | Proposal | Effort |
|---|---|---|---|---|
| Contested claims are common, most of all for a DEF at the week's big run | 21% of won claims drew a second team (DEF 31%, RB 24%, WR 21%, QB 16%, TE 14%, K 12%); at the week's biggest run 34% (DEF 51%, 23% with three or more teams) | 1,035 won claims, 2023-26 | Say the odds on the K/DEF step instead of "it wins an uncontested claim" | S |
| The "uncontested" price is the wrong price when a rival shows up | Contested: winner paid $14, runner-up $5 (median). The runner-up alone was at or over our uncontested price in 73% of contested claims (DEF 92%) and at or over the market's likely price in 59% | 221 contested claims | Same words fix; price below | S |
| **We cannot tell which claims will be contested from how many teams he helps** | Chance of a second bidder, given a claim, by teams whose lineup he raises 0.5+: 30%, 25%, 23%, 28%, 20% (0, 1, 2, 3-4, 5+ teams). By his rank among free agents: 24%, 23%, 27%, 28%. Walk-forward Brier 0.0709 v 0.0714 for the base rate | 2,341 candidates, 605 claimed | No demand count in the bid, and no "N other teams gain" mark | none |
| Our own boards did not predict Week 15 either | Chiefs DEF led 7 of 12 plans: no team claimed it at the 16 Dec run. Of 5 players on any plan, 1 was claimed (by a team whose board did not plan him); of 7 players claimed, 1 was on a plan | 12 boards, 1 run | Record the count in the ledger so it can be tested on real boards | S |
| The registered demand-aware price buys little and wastes most of it | Contested seats won 16.8% → 24.0% (+39 wins), FAAB on wins $5,305 → $8,330; 206 of 346 raises landed on claims nobody else made ($1,723 for nothing); $78 an extra win against a $14 median contested price | 1,351 bidder seats | Not adopted | none |
| Half our contested losses are not a pricing problem | Of 264 contested losses where we bid: 143 the rival's bid was above his worth to that team (never bid above worth), 121 the worth was enough and the bid too low | 264 | A floor that beat 3 in 4 past runner-ups (exploratory: +7 wins for $61, DEF 15 → 21) | S |
| K/DEF "own rule, may lose" loses most bidding wars and it costs little | DEF: 51% of the seats we would claim were contested and we lose 86% of those; each loss costs 0.36 projected points that week (SE 0.10) against the best DEF nobody claimed, 1.45 scored (SE 0.78). The old "beat every contested claim" rule wins 51% at 4.3 times the FAAB | 209 DEF, 67 K seats | Keep the owner's rule; add a free second choice to the plan | S |

## What Sleeper gives us

- **Failed claims are in the transactions** (`status: "failed"`, with the bid): 780 failed and 1,036 winning waiver claims
  over 2023-26 (the league ran daily FAAB waivers, $250, all four seasons). 443 failed as "claimed by another
  owner", 336 as "roster will have too many players", 1 over budget. So losing bids are measured, not inferred.
- **A run** is one day's processing (season, week, UTC date); **a claim row** is one player in one run with every
  team that bid on him (a team's highest bid); "contested" is two or more teams. 1,436 rows, 1,035 with a winner.
- Left out of the price tables: 401 rows with no winner in that run. 113 of them hold a claim lost "to another
  owner" whose winner was not a waiver claim in the same day's run; the rest failed on roster size alone.
- A roster-size failure counts as a bidder (the bid was real; some are a team's own second choice).

## 1. How often, and what was paid

Median dollars. "To take him" is a dollar over the winner (what one more bidder needed); "winner needed" is a
dollar over the runner-up, $0 when nobody else bid.

| Cut | Won claims | Contested | 3+ teams | Paid, uncontested | Paid, contested | Runner-up | To take him 50 / 75 / 90% | Winner needed 75 / 90% |
|---|---|---|---|---|---|---|---|---|
| All | 1,035 | 21% | 6% | $3 | $14 | $5 | 6 / 14 / 26 | 0 / 7 |
| QB | 115 | 16% | 3% | $5 | $17 | $1 | 6 / 17 / 26 | 0 / 1 |
| RB | 188 | 24% | 9% | $5 | $22 | $9 | 8 / 21 / 33 | 0 / 12 |
| WR | 265 | 21% | 5% | $5 | $15.5 | $6 | 7 / 16 / 27 | 0 / 7 |
| TE | 118 | 14% | 2% | $6 | $17 | $6 | 7 / 16 / 26 | 0 / 1 |
| K | 114 | 12% | 3% | $1 | $5 | $2 | 3 / 5 / 7 | 0 / 2 |
| DEF | 235 | 31% | 12% | $2 | $8 | $4 | 4 / 10 / 18 | 2 / 8 |
| Week's biggest run | 412 | 34% | 12% | $6 | $15 | $6 | 9 / 18 / 31 | 3 / 12 |
| DEF, biggest run | 106 | 51% | 23% | $3 | $8 | $4.5 | 6 / 12 / 20 | 6 / 12 |
| RB, biggest run | 68 | 31% | 13% | $10 | $30 | $14 | 16 / 27 / 39 | 6 / 22 |
| WR, biggest run | 92 | 32% | 10% | $11 | $26 | $10 | 14 / 27 / 41 | 4 / 14 |
| Other runs | 623 | 13% | 3% | $2 | $11.5 | $5 | 3 / 11 / 21 | 0 / 1 |
| Top free agent at his position | 280 | 20% | 6% | $2 | $15 | $5 | 6 / 16 / 26 | 0 / 6 |
| 2nd or 3rd | 230 | 20% | 4% | $3 | $14 | $6 | 6 / 12 / 22 | 0 / 7 |
| 4th or lower | 525 | 22% | 7% | $4 | $11 | $5 | 6 / 14 / 26 | 0 / 7 |
| Playoff weeks (15-17) | 110 | 7% | 1% | $5 | $23.5 | $0 | 6 / 21 / 26 | 0 / 0 |
| Regular weeks | 925 | 23% | 7% | $3 | $13 | $5 | 6 / 13 / 26 | 0 / 7 |
| 2023 / 2024 / 2025 / 2026 | 226 / 264 / 273 / 272 | 16 / 19 / 22 / 28% | 3 / 4 / 7 / 11% | | | | | |

- **Being the top free agent does not make a claim more contested** (20% v 20% v 22%).
- **Playoff weeks are the least contested** (8 of 110): half the league has stopped bidding. Block moves aside,
  a playoff claim rarely needs more than the rule's bid.
- **The league is bidding against each other more each season** (16% → 28%).
- Against our prices, on contested claims: the runner-up was at or over the season's uncontested median at his
  position 73% of the time (158 of 218; DEF 66 of 72, K 12 of 14), and at or over the market's likely price
  (`bid_value.market_before`) 59% (130 of 221). The winner paid a median $6 over the runner-up.

## 2. Can we see a contest coming?

Candidates: at each week's biggest run, the top 5 free agents at each position plus anyone claimed, 2023-26
(2,341 rows; 605 claimed, 164 contested). Signals known before the run: `n_help` (teams whose best lineup this
week rises 0.5+ with him, from rosters rebuilt to just before the run), his rank among free agents, position,
playoff week.

| Teams he helps | Rows | Claimed | Contested | Contested, if claimed | Paid (median / 75th) |
|---|---|---|---|---|---|
| 0 | 850 | 36% | 10.8% | 30% (92 of 306) | $10 / $19 |
| 1 | 549 | 24% | 6.0% | 25% (33 of 134) | $6 / $13 |
| 2 | 362 | 17% | 3.9% | 23% (14 of 61) | $12 / $20 |
| 3-4 | 349 | 14% | 4.0% | 28% (14 of 50) | $8 / $16 |
| 5+ | 231 | 23% | 4.8% | 20% (11 of 54) | $4 / $10 |

- **No signal.** Half of all claims are on players who raise nobody's lineup this week on a projection: the league
  bids on news, roles and stashes, not on this week's gain. Rank among free agents is as flat (24%, 23%, 27%, 28%).
- **Calibration of the simple rule** (chance of a contest from the `n_help` cell of earlier seasons, scored on
  2024-26): Brier 0.0709 against 0.0714 for the plain base rate; 2024 worse, 2025 level, 2026 slightly better. It
  under-calls every bin because contests keep rising (predicted 8.5%, actual 16.5% in the top bin, n 248).
- **What does carry information** is the kind of claim, not the player: position and run (DEF at the biggest run
  51%, RB/WR/QB there about 31%, any other run 13%, playoff weeks 7%).
- **Week 15 of 2026, the real boards** (12 plans built 16 Dec 02:50 SAST against the 16 Dec 17:06 SAST run; the 17 Dec
  run had not processed when this was read): Chiefs DEF on 7 plans, Texans DEF on 3, one QB on 3, one TE and one K on
  1 each. Claimed by anyone: the TE only, by a team whose board did not plan him. The league claimed 7 players; our
  plans held 1 of them. One week, but it is the only week with real board counts, and it says the count measures
  what our model likes, not what rivals do.

## 3. Today's bid rule, replayed

Every team that bid on a won claim is a seat (1,351: 1,035 winners, 316 others). Our bid is `bid_value.importance`
from that team's roster and FAAB before the run, the market strictly before the claim, K and DEF capped at 40% of
FAAB. It wins when it is above every rival's actual bid (a tie loses). The replay says "no claim" on 530 seats
(worth under $1 on a flat Sleeper projection); those count as not won.

| Seats | n | The league's own bids won | Ours won | Ours, of the seats it bids on | FAAB on wins |
|---|---|---|---|---|---|
| Uncontested | 814 | 100% | 57% (467) | 100% (467 of 467) | $3,995 |
| Contested | 537 | 41% | 16.8% (90) | 25% (90 of 354) | $1,310 |
| Contested, "starts now" | 192 | 58% | 34% (65) | 49% (65 of 132) | $1,164 |

Contested seats won by position: QB 9 of 40, RB 30 of 117, WR 28 of 131, TE 4 of 34, K 4 of 31, DEF 15 of 184.
Of the 264 contested losses with a bid: **143 the top rival bid more than his worth to that team** (no price rule
may win those), **121 the worth was enough and the bid was not**.

**The registered rule** (fixed in the script before any bid was scored): when 3+ teams gain 0.5+ from him, the bid
rises to the 75th percentile of this league's past contested winning bids at his position (share of average FAAB
left, strictly earlier claims), never above worth, FAAB or the K/DEF cap, never lowered.

| Rule | Contested seats won (of 537) | FAAB on all wins | Bids raised | Raised on an uncontested claim |
|---|---|---|---|---|
| Today | 90 (16.8%) | $5,305 | | |
| **Registered: 3+ teams, 75th** | 129 (24.0%) | $8,330 | 346 | 206 ($1,723) |
| 2+ teams | 139 | $9,133 | 445 | 274 |
| 4+ teams | 121 | $7,703 | 274 | 158 |
| Top free agent instead of the count | 127 | $7,830 | 271 | 155 |
| 3+ teams, 90th | 142 | $12,222 | 367 | 223 |
| Exploratory, no count: a dollar floor that beat 3 in 4 past runner-ups (position × biggest run or not) | 97 | $5,366 | 108 | 13 ($27) |

- The registered rule wins 39 more contested claims in four seasons across all 12 teams for $3,025 more FAAB:
  **$78 a win**, against a $14 median contested price, because 60% of its raises hit claims nobody else made. Every
  count threshold and the rank form behave the same. Each season gains (2023 +5, 2024 +14, 2025 +11, 2026 +9),
  so it is real, and too dear. **Not adopted.**
- The exploratory floor was added after the primary was scored, so it is a lead, not a result: +7 wins (6 at DEF)
  for $61, $9 a win. It only moves where contests are routine (DEF, RB, WR at the biggest run).

## 4. K and DEF: what "own rule, may lose" costs

Owner, 17 Dec 2026: "Own rule, may lose (Recommended)". Seats where the replayed rule would claim.

| | DEF | K |
|---|---|---|
| Seats we would claim | 209 | 67 |
| Contested | 106 (51%) | 15 (22%) |
| Lost, when contested | 91 (86%) | 11 (73%) |
| Lost, of every claim (bidder seats) | 44% | 16% |
| Lost, from the winner's seat (one a claim) | 13 of 125 (10%) | 2 of 56 (4%) |
| Projected points lost that week v the best one nobody claimed | 0.36 (SE 0.10) | 0.09 (SE 0.06) |
| Scored points v that fallback | +1.45 (SE 0.78, n 84) | +1.64 (SE 1.46, n 11) |
| Bid that would have won (median / 75th) | $12 / $18 | $7 / $7 |
| Winnable inside his worth | 49 of 91 | 6 of 11 |
| Playoff weeks: lost when contested | 3 of 4 | none contested |

| K/DEF policy | Contested DEF seats won | FAAB on DEF wins | of it on uncontested claims |
|---|---|---|---|
| Own rule (today) | 15 of 106 (14%) | $542 | $439 |
| Old rule: a dollar over every contested claim this season | 54 (51%) | $2,306 | $1,534 |
| Registered demand rule | 33 (31%) | $1,457 | $1,049 |
| Exploratory 3-in-4 floor | 21 (20%) | $576 | $444 |

- A team makes about 4.4 such DEF claims a season and loses about 1.9 of them: **0.7 projected points a season**
  (2.8 on the scored difference, which is within 2 SE of zero). Winning them all needs about $12 each and only
  half are winnable inside his worth.
- The old rule won half the bidding wars at 4.3 times the FAAB, two thirds of it spent where nobody else bid.
  **The owner's choice holds on the numbers.** The cheap improvements are a second choice in the plan and the
  3-in-4 floor.

## Proposal (for an Opus build with an independent review; the owner decides)

1. **No demand count in bids or on the page.** `n_help` (and a board count) does not predict a contest, so by the
   culture rule it changes no decision. Close gap hunt item 2's "N other teams gain from him" mark.
2. **Honest words and a second choice on the K/DEF step** (S; `waivers.kdef_market`, `claim_plan`, after the block
   moves PR merges, same file):
   - `kdef_market` adds, from every season's claims (as `go_for_it.class_bids` does, 8+ rows): the contest rate
     at the position for the week's biggest run and for other runs, and the 75th percentile of "winner needed".
   - Words: "About 1 in 2 DEF claims at this run draw a rival; $6 beat 3 in 4." replaces "it wins an uncontested
     claim". Other runs: "Rarely contested after the first run."
   - The plan names a second choice (the best DEF or K on no plan step, same drop) whenever the step's run is the
     week's biggest and the rate is 25%+: `CONTEST_FALLBACK = 0.25`. Sleeper takes a team's claims in order, so it
     costs no FAAB unless the first loses.
3. **Optional, needs the owner's word and a registered test first:** the 3-in-4 floor, bid = max(rule, min(worth,
   75th percentile of "winner needed" at position × run kind)), `CONTEST_FLOOR_Q = 0.75`, `MIN_POOL = 8`, in
   `bid_value.suggest_bid`'s "starter now" branch and the K/DEF switch. Lead only: +7 wins for $61.
4. **Record the board count** (S, `scripts/ledger_wide.py`): per build, each player's number of plans that claim
   him, so real board counts can be tested against claims after a season (today only one week exists).

**For the owner:** (a) accept "no demand count" and close the item; (b) K/DEF stays "own rule, may lose" (about
0.7 projected points a season), or add the 3-in-4 floor; (c) build item 2 (words + second choice) and item 4.

## What was unavailable, and limits

- **Past board plans.** Boards exist for the current week only; the wide ledger freezes players, not plans. The
  history test uses a proxy (lineup gain on Sleeper's weekly projection, the bid backtest's basis in
  `scripts/bid_value_eval.py`): a benchmark input, used for research only. Our own model's past values for every
  free agent were not rebuilt. The one week of real board counts agrees with the proxy's answer.
- **Trending adds.** No dated history outside the private ledger's 2026 signals, which this job did not read. It is a
  display-only signal; it was not used, even as a test input.
- **Go for it** bids are not replayed (they need our model's weekly ranks), so "ours" understates bids on first-time
  starters.
- Sleeper's projection files are the last ones served before each week's games, so a Wednesday claim is valued
  with news from later in that week. Rosters before a run are rebuilt from the week's final rosters by undoing
  later moves. Ties count as losses (Sleeper breaks them on waiver order).
- Seats over-sample contested claims (a contested claim has two or more seats), so the K/DEF table gives both the
  seat view and the winner's-seat view.
- Playoff-week cells are small (110 claims, 8 contested).
