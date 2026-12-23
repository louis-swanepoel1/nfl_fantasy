# Who can outbid me: do rivals' budgets change what a bid must be? (23 Dec 2026)

Research only. **Nothing is wired and no switch was added:** no rule passed the sound path.
Script `scripts/research_outbid.py` (`register`, then `score`; offline, cache only). Registry
`reports/registry/outbid_20261223.jsonl`; tables `outbid_20261223.json` and `outbid_20261223_ledgerB.json`.
Follows `reports/derivation_protocol.md`.

## The short answer
- **Budgets almost never bind in this league.** On 820 replayed bids (ours, every seat of a won claim, 2023–26)
  the richest rival always had at least $111 more than the bid; at least 7 of the 11 rivals could top it every
  time. A cap of "richest rival's FAAB + 1" changes **0 of 820 bids**, and 0 of 25 bids on today's 12 boards.
- **A line like "Only 2 teams can bid over $12" would never have been true** (fewest teams able to top a bid: 7).
  Boards where it would move a bid by $3+: **0**.
- **Counting only rivals who could use him turns this into the demand question the owner closed on 17 Dec.**
  Every cap that binds does so because no rival gains from him (bid $1), never because of a budget. It saves
  FAAB on uncontested claims and loses the contested ones: the registered rule fails (changed contested seats
  z −3.2).

## Data and method
- Seats: `research_rival_demand.py`'s harness (1,351 seats of 1,035 won claims; 221 contested, 316 losing
  bids), with every team's FAAB left and lineup gain just before the run added. Today's bid is the replayed
  `bid_value.importance` bid on flat Sleeper projections (820 bids of $1+).
- Objective (registered before any score): surplus = won × (worth − bid) against today's bid, a tie loses;
  paired, SEs clustered by season-week; control scores exactly 0. A dollar is about 0.39 points.
- Rule: bid = min(today's bid, 1 + the most FAAB left among rivals whose lineup gains G+ points this week
  with him; nobody: $1). G is the derived constant: grid all rivals, 0.01, 0.5, 1, 1.5, 2, 3, 5, extended after
  the first score with 8, 12 and "nobody" (the curve rose to the edge; registered as a late diagnostic).
- **The FAAB ledger is not exact.** Sleeper's season totals differ from the transactions: 2026 all 12 teams
  by $10–50 (the differences add to zero, so FAAB moved between teams outside the cached transactions; trades
  carry an empty `waiver_budget`), 2025 three teams (up to $26), 2024 three (up to $12), 2023 one ($200). The
  move dates are unknown, so every table was run twice: ledger A (transactions as they stand) and ledger B
  (Sleeper's total applied from Week 1). The truth lies between; no conclusion differs.
- Two diagnostic counts were corrected after the first run (a loser with a negative ledger balance; "wins
  lost" on real bids); the primary's scoring was not touched and reads the same.

## 1. How often budgets bind (real bids)
| Weeks | Contested claims | Losing bids | Losers at their budget (A / B) | ... of them with $0 | Runner-up at his budget (A / B) | Median FAAB left | Teams under $5 |
|---|---|---|---|---|---|---|---|
| 1–6 | 96 | 145 | 2 / 0 | 2 / 0 | 2 / 0 | $230 | 0–2% |
| 7–12 | 96 | 133 | 3 / 0 | 2 / 0 | 3 / 0 | $128–135 | 0–2% |
| 13–17 | 29 | 38 | 8 / 7 | 6 / 3 | 5 / 5 | $55 | 6–11% |
| All | 221 | 316 | 13 / 7 | 10 / 3 | 10 / 5 | | |

- Weeks 1–12: under ledger B no loser was at his budget (the A counts are ledger errors: 11 bids sit above
  the ledger's balance).
- Weeks 13–17: 7 or 8 of 38 losing bids were all the team had (about 1 in 5), half of them $0 bids from
  broke teams. The runner-up was at his budget in 5 of 29 contested claims; in 1 or 2 he had money.
- **Winner's price set by a capped rival with money: 1–2 of 221 contested claims.**
- No loser was worth more to his team (by our rule) than the winner paid yet short of the money (0 of 316).
- No winner paid more than the richest rival could have bid (0 of 1,035); once nobody else could top him.

## 2. The rule against today's bid
All seasons, 1,351 seats; today wins 550 claims for $4,302. Ledger A (B within $11 of every row).

| Rivals who count | Bids changed | ... by a budget | Claims won | FAAB on wins | Surplus | z | Contested seats | Uncontested |
|---|---|---|---|---|---|---|---|---|
| All (budget only) | 0 | 0 | 550 | $4,302 | 0 | – | 0 | 0 |
| Gain 0.01+ | 43 | 0 | 549 | $3,940 | +$314 ± 77 | 4.1 | −$22 (z −1.0) | +$336 |
| 0.5+ | 55 | 0 | 549 | $3,875 | +$379 ± 79 | 4.8 | −$22 (z −1.0) | +$401 |
| 1.0+ | 94 | 0 | 547 | $3,529 | +$625 ± 124 | 5.0 | −$58 (z −1.4) | +$683 |
| 1.5+ | 114 | 0 | 543 | $3,339 | +$623 ± 196 | 3.2 | −$211 (z −1.4) | +$834 |
| 2.0+ | 141 | 0 | 541 | $3,169 | +$728 ± 197 | 3.7 | −$249 (z −1.6) | +$977 |
| 3.0+ | 186 | 0 | 537 | $2,853 | +$747 ± 209 | 3.6 | −$465 (z −2.4) | +$1,212 |
| 5.0+ | 270 | 0 | 526 | $2,184 | +$830 ± 239 | 3.5 | −$781 (z −3.3) | +$1,611 |
| 8.0+ (late) | 333 | 4 | 519 | $1,779 | +$729 ± 325 | 2.2 | −$1,187 (z −3.2) | +$1,916 |
| 12.0+ (late) | 422 | 0 | 505 | $1,086 | +$865 ± 364 | 2.4 | −$1,565 (z −3.9) | +$2,430 |
| Nobody: always $1 (late) | 480 | 0 | 492 | $492 | +$531 ± 553 | 1.0 | −$2,194 (z −3.7) | +$2,725 |

- **Primary (nested by season): fails.** Picks: 2024 → 1.0, 2025 → 5.0, 2026 → 5.0. Surplus +$482 ± 162
  (z 3.0; about +188 points over three seasons and 12 teams), 2026 +$223 (z 1.8), but on the changed contested
  seats −$490 (z −3.2): 15 of 17 contested wins lost. 411 claims won against 426, $2,116 against $3,468.
  Sound path needs all three z ≥ −1.
- **The three readings.** Nested pick 5.0; pooled best 5.0 on the first grid (bootstrap share 56%) and 12.0 on
  the extended one; plateau within 1 SE: 1.0 to 12.0, centre 2.0–3.0. The curve has no top inside the grid:
  it keeps rising towards "always bid $1", because a won uncontested claim is cheaper at any lower bid. That is
  not information about rivals; it is the known fact that 4 in 5 claims are uncontested and nothing dated says
  which (`reports/research_rival_demand.md`).
- **No budget is ever the cap.** In every row the bids that change do so through "no rival counts: $1" (4
  exceptions in one late row).
- **Cells** (protocol 2): best G by week band 2.0 / 3.0 / 5.0 (weeks 1–6 / 7–12 / 13–17; none differs from
  the pooled value by 2 SE: +$12 ± 159, +$23 ± 72, 0); QB/RB/WR/TE 5.0, K/DEF 3.0 (+$91 ± 136, no). Contested
  seats alone pick "all rivals" (differs by 3.3 SE): where it matters, no cap is the answer. Weeks 13–17 has
  278 seats and K/DEF 478; the contested changed cells are thin (9–83 seats).
- **Other diagnostics.** Second-richest rival + 1: 0 bids changed. Rivals who start him and have $1+: same as
  0.5+ (+$379). On the bids teams really made: budget-only cap changes 0 of 769 winning bids; the 5.0 cap
  would have saved $4,019 and lost 127 of 769 claims.
- **The mildest form (0.5+, the waiver rule's own bar) is the only one near the line:** bid $1 when no rival's
  lineup gains 0.5+ this week. 55 bids changed in four seasons, $427 saved, 1 claim lost of 550; contested
  changed seats z −1.0 on 14 seats. A diagnostic, so not adoptable; its cell is far under the protocol's
  minimum; and it is a demand rule (no budget in it), which the owner closed ("Close it, honest K/DEF words").
  Worth about $9 a team a season. If the owner wants it, it needs its own registration and our model's values
  in place of flat Sleeper projections.

## 3. Would the display change a decision?
| Weeks | Bids | Fewest rivals able to top it | 2 or fewer able | Richest rival's FAAB over the bid (least) | Bid moved $3+ by a budget |
|---|---|---|---|---|---|
| 1–6 | 339 | 10–11 | 0 | $168–180 | 0 |
| 7–12 | 343 | 10 | 0 | $138 | 0 |
| 13–17 | 138 | 7 | 0 | $111–123 | 0 |
| Today's 12 boards (Week 15) | 25 | – | 0 | richest rival $195 | 0 |

No. A team or two always holds a large balance to the end (13–23% of the league's budget is never spent,
`reports/stage10_bid_ladder.md`), so "who can outbid me" is nearly always "almost everyone". By the culture
rule the line stays off the page.

## 4. Verdict
- **Budget cap: derived and inert.** The value is "all rivals" where it is safe, and it never binds. Not wired.
- **Need-based cap: fails the sound path** (changed contested z −3.2). Not wired; no `bid_value.OUTBID_CAP`.
- **Not derivable today (protocol 6): exact FAAB left at a past run.** Sleeper's totals and the transactions
  disagree and the moves are undated. Logging that would fix it: each build already has every team's
  `faab_left` (`board.waivers.league`); freeze it in the wide ledger's `builds` entry. With a season of that,
  re-run this for Weeks 13–17, the one band where budgets touch 1 in 5 losing bids.
- Limits: one league, four seasons; today's bid is a replay on Sleeper projections; the surplus overstates a
  saved dollar for teams that end with money; in-run order is ignored (a team's earlier win in the same run
  lowers what it can bid on the next player).
