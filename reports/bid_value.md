# What a waiver pickup is worth to my lineup (Nov 2026)

`scripts/bid_value.py` (runtime, stdlib), wired into `scripts/waivers.py`; backtest
`scripts/bid_value_eval.py` → `reports/bid_value.json`.

The old bid was market-only: about 10% over what the 12 most similar past winners went
for. It didn't know whether the player would start for me. Now every target, second-look
player, K/DEF stream and K/DEF switch gets an `importance` block, and the bid follows it.

## Method

1. **Lineup impact.** For each remaining week (this week to Week 17) my best lineup is
   filled with and without the player (and without his paired drop). It uses the board's
   numbers: this week, chance of playing × value; later weeks, the rest-of-season weekly
   values, with byes, IR and return timelines.
   - Points are counted over the player he'd push out of the **lineup**, not over the
     bench drop. If the drop would have started, his lost starts are netted off.
   - Later weeks are uncertain, so each one is simulated 300 times. Every projection
     drifts by Sleeper's own week-to-week change, 2023–25 (log SD: skill players 0.27 a
     week ahead to 0.41 five ahead; QB 0.13–0.18; K 0.07; DEF 0.3). There's also a chance
     of dropping to nothing (injury, benching): skill players 6% next week to 14% five
     weeks out, QB 10–24%, K 4–12%.
   - From next week on, a hole can be filled off waivers. The 4th-best free agent at the
     position (also drifting) is always available, so depth is worth only what it adds
     over him. This week's holes are real.
2. **Classes.**
   - **Starter now:** in my lineup this week, adding at least 0.3 points.
   - **Starter soon:** in my lineup in a later week at today's numbers, or at least half
     the time with at least 1 point gained that week.
   - **Future:** a rookie, a rising projection (later weeks 15%+ over the next two), or
     keeper value over my current second keeper. Keeper value comes from
     `keepers.player_value` at a pickup's round-7 cost and is counted at half, capped at
     25% of my FAAB.
   - **Bench:** none of these. His depth value still counts in dollars, but a bench
     player's bid is capped at $1.
   - **Need:** he fills a lineup slot I can't fill this week. He's then worth the whole
     slot's points over an empty one.
3. **Weights.** Regular weeks count 1. Playoff Weeks 15–17 count 1.5 × my playoff chance
   (`league_sim.league_block`, 2,000 runs; one half without league data).
4. **Dollars.** $ per starter-week = FAAB left ÷ weighted weeks left, because money left
   after Week 17 is worth nothing. A paid waiver start here adds about 6 lineup points
   over the best bench alternative, so $ per lineup point = $ per starter-week ÷ 6. The
   value is the weighted points gained × $ per point, plus the capped keeper part. It
   never exceeds my FAAB.
5. **Bid.**
   - Worth under $1: skip.
   - Worth less than the likely winning bid: $1 ("worth $3 to you; similar players went
     for $7: not worth chasing").
   - Need: up to the 90th percentile of similar winning bids + 1.
   - Starter now: up to the 75th percentile + 1. If he's a hot name (100k+ Sleeper adds),
     also above this season's contested claims at the position.
   - Starter soon or future: about 10% over the likely winner, since he can come back
     next run.
   - Every bid is capped at my value and my FAAB.
   - K/DEF: a stream is a one-week starter, valued on this week only. A switch replaces
     mine for the rest of the season. Its "beat every contested claim" bid is now also
     capped at its value, and a switch worth under $1 isn't claimed.

## The $ baseline, reviewed

The owner's baseline is 250 ÷ the weeks with waivers, about $15 a starter-week. This
league has waiver runs in all 17 weeks (claims every week 1–17 in 2023–25).

| Season | FAAB spent | Paid claims | Their starts for the claimer | $ per start | Lineup pts over bench per start | $ per lineup point | Paid claims never started | $ on never-started |
|---|---|---|---|---|---|---|---|---|
| 2023 | 77% | 158 | 133 | $17.4 | 7.2 | $2.42 | 98 (62%) | $1,517 (65%) |
| 2024 | 86% | 200 | 242 | $10.7 | 5.7 | $1.88 | 113 (57%) | $1,703 (66%) |
| 2025 | 87% | 208 | 209 | $12.4 | 5.3 | $2.34 | 131 (63%) | $1,754 (67%) |
| 2026 (to Week 12) | 63% | 160 | 119 | $15.9 | 6.3 | $2.54 | 95 (59%) | $1,167 (62%) |

- **The baseline holds up as a price.** A start from a paid claim cost $11–17 (2023–25
  pooled: $12.85). Teams leave 13–23% of their FAAB unspent, so the effective budget is
  nearer $210 than $250.
- **The waste is the bigger finding.** About 60% of paid claims never started for the
  team that paid, and about two thirds of all FAAB went on them.
- **So the rule keeps the owner's idea and scales it.** A starter-week is worth FAAB
  left ÷ weighted weeks left, which is $14.7 a week in Week 1 with full playoff odds.
  For me now ($48 left, Weeks 12–17, 28.9% playoff chance) it's about $11 a starter-week,
  or $1.85 a lineup point.
- **It's measured in lineup points, not in "starts".** A start that adds 1 point is
  worth a sixth of one that adds 6.

## Backtest (2023–26, walk-forward)

The backtest takes 570 winning claims, each judged from the claimer's roster that week:
- Sleeper's claim-week projection, scored with the league's settings and held flat
  afterwards (byes from the schedule);
- the claimer's FAAB left at the time;
- the market from claims strictly before it.

A new bid "wins" if it beats every other team's bid on that player in that run.
Outcomes come from the league's own matchups.

**The classes separate pickups that started from those that didn't:**

| Class | Claims | Started that week | Any start | Starts in first 4 weeks | Lineup pts over bench per $ actually paid | Actual spend | New spend |
|---|---|---|---|---|---|---|---|
| starter now | 349 | 93% | 97% | 1.77 | 2.66 | $2,350 | $3,414 |
| starter soon | 57 | 18% | 56% | 0.70 | 0.25 | $468 | $427 |
| bench | 164 | 18% | 46% | 0.68 | 0.77 | $1,083 | $67 |

119 claims were flagged "need" (he fills an empty slot). 99% of them started that week.

**Bids:**

| Group | Claims | Actual spend | New rule (spend on claims won) | New win rate | Old rule win rate |
|---|---|---|---|---|---|
| All | 570 | $3,901 | $3,810 | 92.1% | 88.9% |
| Useful (2+ starts in first 4 weeks) | 190 | $1,575 | $1,511 | 93.7% | 90.0% |
| Never started | 125 | $649 | $272 (−58%) | 88.8% | 87.2% |
| Contested (2+ teams bid) | 96 | $1,207 | $686 | 53.1% | 54.2% |

- **About the same total money, moved to starters.** Spend on players who never started
  falls by 58%. Useful pickups are won more often (93.7% against 90.0% for the old rule,
  better or level in every season; 2026: 93.8% against 81.2%).
- **No better in bidding wars** (53% against 54%). The market model still underestimates
  them (see `reports/bid_eval.json`). When the gap is the market, "need" and hot-name
  bids are what help.
- **12 useful claims would have been lost.** Mostly DEF streams capped at $1–2, and two
  RBs judged "starter soon" who went for $32–35 in bidding wars.
- **The chance of starting in a later week is conservative.** Predicted 0.4 → actually
  started 57%; predicted 0.6 → 75%. Managers start their new pickups more than a lineup
  that could also pick up another free agent would, and the backtest holds projections
  flat. Treat the later-week numbers as a lower bound. This week's call (starter now or
  not) is the reliable part.
- **Limits.**
  - Only winning claims are scored: there's no record of a claim the new rule would have
    made that nobody made.
  - Playoff odds are fixed at one half in the backtest.
  - Contested winners pay their own bid, so "new spend" counts the new bid, not what the
    runner-up would have made them pay.

## This week's board (Week 12, 2026)

**Money:** $48 left, Weeks 12–17, and a 28.9% playoff chance. That's 4.3 weighted weeks:
$11.2 a starter-week, or $1.86 a lineup point.

**Replacement level** (4th-best free agent): RB 8.0, WR 8.3, TE 7.5.

| Player | Class | In my lineup | Pts over lineup (weighted) | Worth to me | Likely winner (25–75%) | Old bid | New bid |
|---|---|---|---|---|---|---|---|
| Rhamondre Stevenson RB (drop Flournoy) | starter now | Wk 12 over McConkey (+0.8); Wk 14 (bye cover); ~40–50% later | 4.8 | $9 | $7 ($3–26) | $9 | **$8** (value-capped) |
| Dylan Sampson RB | bench | ~40% from Wk 13 | 2.4 | $4 | $5 | $6 | **$1** |
| Tyler Higbee TE | bench | behind Okonkwo/Warren | 2.3 | $4 | $3 | $5 | **$1** |
| Jakobi Meyers WR | bench | 20–37% later | 1.1 | $2 | $4 | $5 | **$1** |
| Kalif Raymond WR | bench | – | 0.0 | $0 | $2 | $4 | **$0** (skip) |
| Jacory Croskey-Merritt RB (second look) | bench (blended 7.4 a week) | – | −1.1 | $0 | $7 ($5–26) | $9 | **$0** (skip) |
| … on our usage model's numbers (10.1 a week) | starter now, Wk 12 only | Wk 12 | 2.8 | $5 | $7 | – | $1 (below market) |
| Tampa Bay DEF, switch from KC | starter now | Wks 12–16 | 6.3 | $12 | $3 (contested $8–18) | $19 | **$11** |
| Washington DEF, Week 12 stream | starter now (one week) | Wk 12, +4.1 over KC | 4.1 | $8 | $3 | $4 | $7 cap (no stream drop qualifies, so not in the plan) |
| Kickers (Zvada, Stevens) | +0.4 over Bates | Wk 12 | 0.4 | $1 | – | – | $0 (skip) |

**The plan:** Stevenson $8 (drop Flournoy) and Tampa Bay $11 (drop KC). That's $19 of
$48, against $28 before.

- **Stevenson** is a small upgrade on my flex this week and the Week 14 bye cover, not a
  must-have. $8 wins only if nobody else really wants him (25–75% range $3–26).
- **The bench receivers and tight ends** go to $0–1, whatever similar players went for.
- **Tampa Bay** stops at its $12 value instead of beating every contested DEF claim
  ($19).

## Fields

Every waiver target and second-look row gets `importance`:
- `class`, `start_weeks`, `p_start` {week}, `pts_over_lineup` (weighted),
  `pts_over_lineup_week`, `replaces_now`;
- `need`, `need_weeks`;
- `value_dollars`, `future_dollars`, `dollars_per_point`;
- `market_likely`, `market_range`;
- `suggested`, `verdict` (skip / below market / bid to win / value-capped / bench /
  free agent), `why`;
- `weeks` [{week, starts, p_start, gain, proj, replaces, fills_hole}].

Other changes:
- `bid.suggested` now follows `importance.suggested`; the old market-only number stays
  as `bid.market_suggested`.
- `bid.p90` is new.
- Second-look rows add `importance_usage`, the same on our usage model's numbers.
- K/DEF candidates get `importance_stream` and/or `importance_pivot`, plus `importance`
  (the larger of the two).
- `waivers.bid_value` gives the playoff chance, week weights, replacement levels,
  $ per starter-week, $ per point and a note.
- Plan steps carry `importance`. `plan.skipped` lists moves not claimed and why (a
  bench-only target, a switch worth under $1).
- Targets now sort by value to my lineup, then by rest-of-season gain. The plan's
  RB/WR/TE step is the most valuable non-bench target.
