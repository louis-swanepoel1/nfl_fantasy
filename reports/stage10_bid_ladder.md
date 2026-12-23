# Stage 10: the bid ladder

22 Dec 2026. Stage 10 of `reports/constants_inventory.md` (owner, 22 Dec: every number must show how it was
derived). Code: `scripts/dev/stage10/register.py`, `build.py`, `score.py`; registry:
`reports/registry/stage10_bid_ladder.jsonl` (registered in commit `c286bfc`, before any score); every number
below: `reports/registry/stage10_bid_ladder.json`. No live bid changes: the one derived value is wired **off**
(`bid_value.LADDER_TUNED = False`, `tests/test_bid_ladder.py`, in the deploy gate).

## Verdict

| Constant | Today | Verdict | Evidence |
|---|---|---|---|
| `suggest_bid` "starts now" rung (75th percentile + 1); named `bid_value.LADDER_Q` | 0.75 | **MEASURED, stands** | Level from the 50th to the 75th (50th: +$177 ± 255 of surplus, z 0.7; the nested pick +$176 ± 230, 2 of 3 seasons, 2026 −$61). The 90th loses (−$680 ± 186, z −3.7, every season) |
| "Fills an empty spot" rung (90th + 1); named `bid_value.NEED_Q` | 0.90 | **New value 0.75, wired off** | The 75th: 4 fewer claims won of 112 (95 against 99) for $834 less FAAB; surplus +$628 ± 117 (z 5.3), each of 4 seasons, nested +$432 ± 97 (z 4.4), 2026 +$175. The 95th loses (z −2.6) |
| "No rush" rung, likely × 1.1 + 0.5; named `bid_value.NO_RUSH` | 1.1 | **MEASURED, stands** | 1.0, 1.1 and 1.25 win the same claims (143, 143, 144 of 540 seats); 1.0 saves $12 in four seasons across 12 teams. 1.5 loses (z −2.8) |
| `go_for_it.BID_Q` / `CHASE_Q` | 0.75 / 0.90 | **Not derivable as an optimum; they do what they say, a little short** | Walk-forward the 75th-percentile price won 70% and the 90th 85% (53 class claims). Expected surplus falls with every step up; the choice is how often to win, the owner's rule of 13 Dec. Cost table below |
| `FUTURE_DISCOUNT` | 0.5 | **Not derivable** | 15 of 503 skill claims (2023–25) were kept the next season; the league paid them no measurable premium (−0.3 ± 4.0 points of FAAB share). Too few to price a discount |
| `FUTURE_CAP` | 0.25 | **Not derivable; does not bind today** | On the 12 current boards, 0 of 112 waiver rows carry any keeper dollars |
| `MIN_START_GAIN` | 0.3 | **Stands on Stage 7** | Stage 7: a gain under 0.25 is a coin, from 0.25 it pays. Here 9 claims fall between 0 and 0.3 (too few); started that week: 18% at no gain, 70% at 0.3–1, 87% at 1–3, 98% at 3+ |
| `SOON_P` | 0.5 | **MEASURED, stands** | The realised start rate crosses one half there: 46% at a chance of 0.3–0.5 (n 209), 65% at 0.5–0.7 (n 118) |
| `SOON_GAIN` | 1.0 | **Not derivable, stays CHOSEN** | At a chance of 0.5+, rows under a point of gain started as often as the rest (75% of 20 against 68% and 57%) |
| `MIN_CLAIMS` | 8 | **CHOSEN, moot today** | The eighth class claim arrived in 2023 (WR/TE) and 2024 (RB); 69 now. A price from 8 claims moves ±$8.5 (RB), from 12 ±$4.7 |
| `+ 1`, `+ 0.5` in the rungs | | Structural | A dollar over a tie; rounding up. Not tuned |
| `PTS_PER_START` 6.0 (already MEASURED) | 6.0 | Confirmed again | 6.45 lineup points a start over the bench, 6.1–7.1 by season (1,178 starts) |

**Owner decision (one):** switch the empty-spot rung to the 75th percentile (`bid_value.LADDER_TUNED`)? It
changes a live bid only on a row that fills an empty lineup spot this week or next: that bid drops from the
90th + 1 to the 75th + 1 where his worth allows either (in the replay 86 of 112 such bids, median $19 to $11.50).
On today's 12 boards it would lower 10 rows on two other teams' boards (a $13 bid to $4, a $19 bid to $9) and
none on the owner's. Every other bid is unchanged. K/DEF bids keep the owner's rule of 17 Dec ("Own rule, may lose"); they
were left out of every tuning here.

## Data and method
- **Seats.** `research_rival_demand.py`'s harness: every team that bid on a won claim, this league 2023–26
  (1,351 seats: 873 at QB/RB/WR/TE, 478 K/DEF), with the roster and FAAB just before the run, the market from
  strictly earlier claims and `bid_value.importance` on flat Sleeper projections (not our model's numbers: the
  replay has no point-in-time board). Failed claims give every rival's real bid.
- **Objective (registered).** Surplus = won × (worth − bid), in the bidder's own dollars
  (`value_dollars`: lineup points × his FAAB left spread over the weeks left). A bid wins above every rival's
  actual bid; a tie loses. Beside it: claims won, FAAB spent, dollars over the runner-up + 1.
- **Nested.** Each test season (2024, 2025, 2026) is scored at the value its earlier seasons chose; differences
  are paired with SEs clustered by season-week. Controls: today's value against itself scores exactly 0; the
  parameterised ladder reproduces the replayed bid on 870 of 873 seats (3 differ by a rounding of the stored
  worth).
- **Only the primary could adopt** (the "starts now" quantile). The other rows are diagnostics; a value that
  beat today's is wired off and goes to the owner.

## 1. What a FAAB dollar bought
| Won claims | n | FAAB | Lineup points over the bench | Points a dollar | Dollars a start |
|---|---|---|---|---|---|
| All | 1,035 | $9,826 | 7,595 | 0.77 | $8.3 |
| QB/RB/WR/TE | 686 | $8,083 | 3,391 | 0.42 | $11.4 |
| K/DEF | 349 | $1,743 | 4,204 | 2.41 | $3.7 |
| Bid $0–1 | 335 | $69 | 3,804 | | $0.1 |
| $2–5 | 236 | $842 | 1,486 | 1.77 | $4.0 |
| $6–15 | 253 | $2,523 | 1,704 | 0.68 | $9.8 |
| $16–40 | 180 | $4,270 | 460 | 0.11 | $25.7 |
| $41+ | 31 | $2,122 | 141 | 0.07 | $60.6 |

- **The rule's price of a dollar matches the league's.** `dollars_per_point` puts a dollar at 0.38 lineup
  points (median seat; half between 0.32 and 0.51). Skill claims bought 0.42. By season 0.70–0.87 for all
  claims: steady.
- **The marginal dollar buys little.** Bids of $16+ took 65% of the FAAB for 8% of the points. K/DEF points read
  high because a bench rarely holds a second kicker or defence (the comparison is against nothing).
- **Money is left over:** 13–23% of the league's budget was never spent (4–7 teams a season ended with over
  10% of it). A saved dollar is worth less than a dollar to those teams, so the surplus below overstates what
  a lower bid gains. That is a reason to hold a level result at today's value.
- **Worth, checked:** on won skill claims the lineup points the winner then got, in his dollars, were 0.76 ±
  0.19 of the worth the rule gave (686 claims). "Starts now" rows are right ($38.0 said, $35.5 got, n 280);
  "starts soon" rows read three times too high ($21.7 said, $6.9 got, n 69) on the replay's flat projections.

## 2. The chance to win, by bid
Share of seats a bid would have won (bid as a share of the league's average FAAB left; at $150 left 0.05 is $7.50).

| Seat | n | Nobody else bid | 0.01 | 0.03 | 0.05 | 0.08 | 0.12 | 0.20 | 0.30 |
|---|---|---|---|---|---|---|---|---|---|
| Starts now, week's biggest run | 82 | 67% | 76% | 79% | 80% | 84% | 88% | 93% | 98% |
| Starts now, other runs | 251 | 73% | 77% | 79% | 83% | 87% | 90% | 96% | 98% |
| Later or bench, biggest run | 278 | 44% | 48% | 52% | 58% | 64% | 74% | 84% | 93% |
| Later or bench, other runs | 262 | 73% | 80% | 83% | 88% | 91% | 92% | 96% | 99% |
| K/DEF, biggest run | 264 | 36% | 44% | 58% | 75% | 84% | 89% | 93% | 99% |
| K/DEF, other runs | 214 | 78% | 86% | 88% | 90% | 92% | 94% | 95% | 98% |

- **Most of a win is free.** Two "starts now" seats in three face no rival, so the first dollar wins 75%; the
  next $11 buys 9 to 13 points of chance. The bid that maximises chance × (worth − bid) for such a seat is
  **$1 up to a worth of $20–40**, and $1–8 at $80 (at $150 of average FAAB left).
- **Where that sits in our market:** on the 118 "starts now" seats worth more than the 75th percentile, the
  optimal bid was at or under the market's median on 82%; its median was $1 against $13.60 for the 75th + 1.
- **As a rule (exploratory):** the optimal bid wins 334 seats for $870; today's ladder wins 383 for $4,483. The
  49 extra claims cost $74 each. Surplus +$962 ± 552 for the optimal bid (z 1.7), positive in each season
  (2023 +64, 2024 +486, 2025 +377, 2026 +35). Not 2 SE, and it gives up 49 claims: not proposed.
- **Contests are rising.** "Starts now" seats at other runs faced no rival 88% of the time in 2023 and 52% in
  2026; K/DEF at the biggest run 60% and 24%. The newest season is the one that favours today's higher rung.
- **The market's percentile is not the win rate.** A bid a dollar over the 75th percentile of comparable wins
  won 88% of "starts now" seats (59% of the contested ones); over the 90th, 93% (76%); over the median, 82% (38%).

## 3. The rungs
Skill seats only. "Surplus" is the difference to today's value, in dollars over four seasons and 12 teams.

**Starts now** (221 seats; 166 with a bid; the registered primary):

| Quantile | Claims won | Contested won | FAAB on wins | Over the runner-up + 1 | Surplus v 0.75 | By season 2023 / 24 / 25 / 26 |
|---|---|---|---|---|---|---|
| 0.50 | 128 | 23 | $946 | $733 | +177 ± 255 (z 0.7) | +1 / +133 / +104 / −61 |
| 0.60 | 132 | 27 | $1,167 | $911 | +102 ± 227 (z 0.5) | −18 / +100 / +68 / −48 |
| **0.75 (today)** | 141 | 36 | $1,865 | $1,460 | 0 | |
| 0.90 | 149 | 44 | $3,009 | $2,415 | −680 ± 185 (z −3.7) | −277 / −120 / −103 / −180 |

- Nested pick: 0.50 in each test season; +$176 ± 230 (z 0.8); 2024 +133, 2025 +104, **2026 −61**. Under the
  registered rule (2 SE and not worse on 2026) **0.75 stands**, recorded as level between the 50th and the 75th.
- With worth scaled by the realised 0.76, the 50th reads +$353 ± 181 (z 2.0) and wins 2026 by $64: a sensitivity,
  not the registered objective. Each of the 13 extra claims the 75th wins over the 50th cost $71.

**Fills an empty spot** (112 seats, 24 contested, median worth $57):

| Quantile | Claims won | Contested won | FAAB on wins | Surplus v 0.90 | By season |
|---|---|---|---|---|---|
| **0.75 (derived)** | 95 | 9 | $1,250 | +628 ± 117 (z 5.3) | +196 / +108 / +148 / +175 |
| 0.90 (today) | 99 | 13 | $2,084 | 0 | |
| 0.95 | 103 | 17 | $2,630 | −297 ± 116 (z −2.6) | −3 / −80 / −93 / −122 |

- The 90th pays $834 more to win 4 more claims: $208 a claim against a median worth of $57. Most of the raise
  lands on claims nobody else made. Nested +$432 ± 97 (z 4.4), every test season, 2026 +$175.
- The registered grid stopped at the 75th; the curve is still rising there, so 0.75 is the lowest tested, not a
  proven optimum. It makes an empty spot bid as any "starts now" row does (his worth already carries the hole).
- **Wired off:** `bid_value.NEED_Q_DERIVED` 0.75 behind `LADDER_TUNED`. A diagnostic, so the owner decides.

**No rush** (540 seats; 271 with a bid): likely × 1.0 / 1.1 / 1.25 / 1.5 win 143 / 143 / 144 / 145 claims for
$522 / $534 / $595 / $701. 1.0 is +$12 ± 3.5 (the same claims for $12 less in all); 1.5 is −$87 ± 31
(z −2.8). Level from 1.0 to 1.25: **1.1 stands**.

## 4. Go for it: the price to win
A stand-in for the class (our model's past rows were not rebuilt here): the winning claim on a free agent the
first week of a season Sleeper's projection ranks him a starter at his position (RB 24, WR 36, TE 12). 69 class
claims (RB 32, WR/TE 37; 19 contested); 53 have 8+ earlier claims in their group to quote a price from. The
price at quantile q of strictly earlier winning bids, raw dollars as live, wins when it beats the real winner.

| Quantile | Won | Mean price | FAAB on wins | Each extra win cost | Surplus (realised) | RB / WR-TE surplus |
|---|---|---|---|---|---|---|
| 0.50 | 53% (28) | $8 | $258 | | +$57 | −73 / +129 |
| 0.60 | 62% (33) | $13 | $438 | $36 | −$96 | −164 / +68 |
| **0.75 (bid)** | 70% (37) | $19 | $732 | $74 | −$400 | −403 / +4 |
| **0.90 (chase, rookies)** | 85% (45) | $29 | $1,352 | $78 | −$813 | −691 / −123 |
| 0.95 | 92% (49) | $38 | $1,857 | $126 | −$1,106 | −851 / −256 |

- **They do what they say, a little short:** 70% for the 75th and 85% for the 90th, because the league pays
  more each season and the price reads all history evenly. A price from the last 8–16 claims won 77–81%.
- **No optimum to derive.** What a class claim returned to its winner (lineup points over his bench, in dollars)
  averaged $15 with a median of $0: most give nothing and a few give a season. On expected surplus every step up
  loses (0.50 against 0.75: +$456 ± 113), most at RB ($28 a claim at the 75th). A median bid is a coin, though,
  and the owner's rule is "a price to win": the percentile is how often he wants to win, and the table is its
  price. **CHOSEN, tied to the owner's rule of 13 Dec; no switch.**
- Limits: 53 claims, a stand-in class, value counted only as the winner used him. The live rule raises a bid
  only when he starts for me now and is worth $1+, which this does not replay.
- **`MIN_CLAIMS` 8:** has not bound since 2024. Quoted from the last 8 claims an RB price moves ±$8.5 between
  quotes; from 12, ±$4.7; from all, ±$2.1. A quartile needs about that many; chosen, and moot at 69 claims.

## 5. The keeper share of a bid
- **`FUTURE_DISCOUNT` 0.5: not derivable.** Of 503 won skill claims in 2023–25, 15 were kept by a team the next
  season (5, 7, 3). Winning bid, as a share of average FAAB left, on worth, a kept marker and Week 10+:
  kept −0.003 ± 0.040 (about $0 ± $6 at $150 left). Their bids: five at $0, median $10, top $35. The league did
  not visibly pay for next season, but the marker is hindsight and 15 claims cannot separate a discount of 0
  from 0.5. It stays the judgment it is ("next season's points, this season's money: half").
- **`FUTURE_CAP` 0.25: not derivable, and idle.** No claim history can show a cap. On today's 12 boards none of
  112 waiver rows carries keeper dollars at all, so it binds nowhere now (playoff weeks, when a pickup rarely
  changes a team's best two keepers).
- Beside it: bids from Week 10 are 7.2 ± 1.7 points of FAAB share higher at the same worth. Money left has
  fewer weeks to go to, which is the rule's own "FAAB left over the weeks left".

## 6. The small bars
- **`MIN_START_GAIN` 0.3.** Won skill claims by the lineup gain projected for the claim week: no gain, started
  18% (n 214); 0–0.3, 44% (n 9); 0.3–1, 70% (n 30); 1–3, 87% (n 60); 3+, 98% (n 106). Nine rows cannot place a
  bar between 0 and 0.3. Stage 7 measured the same quantity on 647 team-weeks: under 0.25 a coin, from 0.25 it
  pays. 0.3 stands on that.
- **`SOON_P` 0.5.** The simulated chance of starting in each of the next four weeks against what happened
  (625 player-weeks still on the roster): 0–0.1 said, 29% started; 0.1–0.3, 41%; 0.3–0.5, 46%; 0.5–0.7, 65%;
  0.7–0.9, 72%. Low chances read too low (these are players the league chose to claim), and the rate passes one
  half at 0.5. "Starts soon" claims started in the next four weeks 54% of the time, bench claims 32%.
- **`SOON_GAIN` 1.0.** At a chance of 0.5+: under a point of gain 75% started (n 20), 1–3 points 68% (n 82),
  3+ 57% (n 42). No slope and 20 rows: chosen.

## What was not done
- No replay on our model's point-in-time numbers (none exist before 2026's ledger); worth comes from flat
  Sleeper projections, as in `research_rival_demand.md`.
- A value for a claim the bidder lost is his projected worth; realised points exist only for the winner.
- The switch's effect on live boards is read from the 12 published boards' own rows (worth, market, bid), not
  from a rebuild with the switch on.
- Follow-ups, not built: season-weight the Go for it price (it trails a rising market: 70% against 75%); the
  "starts soon" worth reads three times high on the replay; a lower "starts now" rung if 2027 keeps reading level.
