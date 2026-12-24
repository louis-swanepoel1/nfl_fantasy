# The bid ladder with rivals reacting (`bid_value.LADDER_Q`)

> Owner, 23 Dec 2026, on round 2's finding that "starts now" bids should sit a dollar over the 10th percentile of
> comparable wins instead of the 75th: **"Re-test with rivals reacting"**. Round 2 held rivals at what they really
> bid; a league that sees cheap bids could bid more.

- Protocol: `reports/derivation_protocol.md`. Registered before any score (`reports/registry/ladder_react.jsonl`,
  commit `a836d72`; the entry diagnostic was registered after models a to e were first scored and before its own
  score, and says so). Code: `scripts/dev/ladderreact/` (`register.py`, `score.py`). Every number:
  `reports/registry/ladder_react.json`.
- Seats: round 2's (`scripts/dev/r2/seats_wide.py`), this league's claims 2023–26. The 280 winners' seats that
  start now or fill an empty spot; **43 had a rival bid, 237 had none**. Bid = round 2's `ladder(seat, q)`, grid
  0.05 to 0.99.
- Objective: lineup points the claim then gave its winner, less 0.39 points for each FAAB dollar, when the bid
  beats the best rival bid the model gives. Clusters: season-weeks. Control: 0.75 (today) scores 0; the fixed
  model reproduces round 2 exactly (217 claims for $2,670 at 0.75; 198 for $277 at 0.10).

## Verdict
**`LADDER_Q` stays at the derived 0.10, one value for every class.** Rivals who react on the claims they already
contest cannot move it: every model picks 0.05 to 0.10, and 0.10 gives up at most 9 points of about 2,370 under
any of them. The stronger the rivals, the lower the pick, because a contested claim returned too little to be
worth outbidding a rival who bids up.

The one thing that moves it is rivals **entering** claims nobody contests today. 0.10 stays the best rung until
about 1 in 3 of those claims draws a rival, and still beats today's 0.75 until about 2 in 3 do. The data put the
entry a cheap market draws at under 1 claim in 100.

Wired, off: `LADDER_Q` 0.10 (unchanged) and a second option, **`LADDER_Q_HEDGE` 0.35**, on by name only, for an
owner who expects entry (it is the least-regret rung if anything from none to all of the unopposed claims drew a
rival).

## 1. The rival models
| | Model | What the rivals on a claim bid |
|---|---|---|
| a | Fixed | What they bid (round 2). |
| b | Drift | What this league's teams do, fitted (below), replayed team-season by team-season. |
| b× | Drift, adverse | The same with each fitted coefficient 2 SE toward higher rival bids. |
| c | Adversarial | The higher of its real bid and its own 90th percentile for the class (bids before that run; under 4, the league's), capped at its FAAB. Mean best rival bid $7.9 → $25.0. |
| d | Runner-up + $X | The best rival adds the median winning gap of the class in earlier seasons (pooled: RB $10, WR/TE $9, QB $12.50). Mean best rival bid $16.7. |
| d75 | Runner-up, wide | X at the 75th percentile gap (RB $18, WR/TE $19, QB $16). Mean $22.6. |
| e | Phantom entry | c, plus a rival on **every** unopposed claim at the median losing top bid of the class. A bound, not a model of this league. |

### What the drift fit says (model b)
736 pairs of consecutive bids by one team in one class and season (48 team-seasons, 180 after a lost claim).
Level = log((bid + 1) / (market median + 1)).

| Term | Estimate | SE | Reading |
|---|---|---|---|
| After a loss | −0.16 | 0.15 | A team that lost does **not** bid higher next time. |
| × how far it lost by | −0.15 | 0.09 | The more it lost by, the lower its next bid. |
| Won with room to spare × that room | +0.08 | 0.11 | Level. |
| Pull of the league's winning level, last 14 days | +0.25 | 0.13 | Bids follow recent winning prices a quarter of the way. |
| Return to its own usual level | 0.76 | 0.04 | A high or low bid is mostly gone by the next one. |

- Plain means: level change after a loss −0.13, after a win +0.15.
- Per team-season (40 with both a loss and a win): after-loss change less after-win, 10th / 50th / 90th percentile
  −2.12 / −0.33 / +0.93. The spread is all sampling noise (between team-season variance 0), so every team-season
  shrinks to the pooled −0.28. No team is a measurable riser.
- Fits leaving each season out agree in sign on every term but the room-to-spare one.
- **So the league's measured reaction to cheap winning bids is to bid a little less.** In the replay a rival meets
  the same winner again in only 7 of 49 pairs, and one team's claims are 6% of the winning bids a rival sees.

## 2. The derived quantile under each model
All 280 seats. "Derived" is the nested walk-forward pick (2023–25 pick, 2026 confirms). z is the derived value
against 0.75 under the same model.

| Model | Derived q | Plateau | Nested picks 24 / 25 / 26 | Claims won (q / 0.75) | $ spent (q / 0.75) | Surplus v 0.75, pts | z pooled | z 2026 | z changed bids |
|---|---|---|---|---|---|---|---|---|---|
| a fixed | **0.10** | 0.05–0.15 | 0.10 / 0.10 / 0.10 | 198 / 217 | 277 / 2,670 | +830 | 5.7 | 1.6 | 5.8 |
| b drift | **0.10** | 0.05–0.15 | 0.10 / 0.10 / 0.10 | 201 / 218 | 280 / 2,671 | +838 | 5.8 | 1.7 | 5.9 |
| b× drift, adverse | **0.10** | 0.05–0.15 | 0.10 / 0.10 / 0.10 | 201 / 217 | 280 / 2,644 | +859 | 5.9 | 1.9 | 6.0 |
| c adversarial | **0.05** | 0.05 | 0.10 / 0.05 / 0.05 | 191 / 198 | 240 / 2,393 | +886 | 7.0 | 3.7 | 7.3 |
| d runner-up + $X | **0.05** | 0.05 | 0.10 / 0.05 / 0.05 | 191 / 204 | 240 / 2,509 | +920 | 7.1 | 3.5 | 7.3 |
| d75 | **0.05** | 0.05 | 0.10 / 0.05 / 0.05 | 191 / 200 | 240 / 2,445 | +930 | 7.2 | 4.1 | 7.6 |
| e phantom entry (bound) | 0.50 | 0.40–0.70 | 0.65 / 0.55 / 0.50 | 114 / 161 | 1,043 / 2,285 | +145 | 1.0 | 0.3 | 1.0 |

- 0.05 is the grid's structural edge (the $1 bid); 0.05 and 0.10 differ by 2 claims and $20 to $30.
- Sound path (pooled, 2026 and changed-bid z all ≥ −1): passed by the derived value under every model.
- **How cheap a dollar would have to be:** under the fixed model the 19 extra claims the 75th wins returned 104
  points for $2,393 more. The 10th wins unless a FAAB dollar is worth under 0.04 points, a ninth of the measured
  0.39.

### Cells (segment before pooling)
Cell value = the cell's plateau centre; "diff z" tests it against the pooled value (joint bootstrap). Every cell is
under the 300-seat minimum, so every cell is thin.

| Model | Cell | Seats | Cell q (plateau) | Claims won (q / 0.75) | $ (q / 0.75) | Surplus v 0.75 | z | z 2026 | Diff z | At 0.10: won, $, surplus (z) |
|---|---|---|---|---|---|---|---|---|---|---|
| a | RB | 71 | 0.15 (0.05–0.35) | 42 / 54 | 60 / 873 | +192 | 2.4 | 0.0 | 0.3 | 42, $55, +194 (2.4) |
| a | WR/TE | 151 | 0.10 (0.05–0.20) | 111 / 117 | 149 / 1,251 | +451 | 4.3 | 2.7 | 0.0 | same |
| a | QB | 58 | 0.05 (0.05–0.10) | 45 / 46 | 73 / 546 | +184 | 4.1 | 2.6 | −1.2 | 45, $73, +184 (4.1) |
| a | Contested | 43 | 0.25 (0.05–0.55) | 10 / 26 | 52 / 421 | +32 | 0.3 | −1.0 | 0.7 | 7, $17, +54 (0.4) |
| a | Uncontested | 237 | 0.05 (0.05) | 191 / 191 | 240 / 2,249 | +784 | 10.1 | 5.6 | −1.2 | 191, $260, +776 (10.0) |
| b | RB | 71 | 0.15 (0.05–0.35) | 44 / 54 | 64 / 873 | +200 | 2.5 | 0.1 | 0.3 | 44, $57, +202 (2.5) |
| b | WR/TE | 151 | 0.10 (0.05–0.20) | 112 / 118 | 150 / 1,252 | +451 | 4.3 | 2.7 | 0.0 | same |
| b | QB | 58 | 0.05 (0.05–0.10) | 45 / 46 | 73 / 546 | +184 | 4.1 | 2.6 | −1.2 | same |
| b | Contested | 43 | 0.40 (0.05–0.80) | 17 / 27 | 115 / 422 | +35 | 1.1 | 1.3 | 1.3 | 10, $20, +62 (0.5) |
| b | Uncontested | 237 | 0.05 (0.05) | 191 / 191 | 240 / 2,249 | +784 | 10.1 | 5.6 | −1.2 | 191, $260, +776 (10.0) |
| c | RB | 71 | 0.05 (0.05) | 41 / 46 | 48 / 715 | +218 | 4.5 | 1.6 | none | 41, $52, +216 (4.5) |
| c | WR/TE | 151 | 0.05 (0.05) | 108 / 109 | 122 / 1,156 | +487 | 4.9 | 4.4 | none | 108, $138, +480 (4.8) |
| c | QB | 58 | 0.05 (0.05–0.10) | 42 / 43 | 70 / 522 | +182 | 3.9 | 2.7 | none | same |
| c | Contested | 43 | 0.30 (0.05–0.70) | 2 / 7 | 10 / 144 | +101 | 1.0 | −0.8 | 1.4 | 0, $0, +103 (1.1) |
| d | RB | 71 | 0.05 (0.05) | 41 / 50 | 48 / 799 | +215 | 3.7 | 0.7 | 0.0 | 41, $52, +213 (3.6) |
| d | WR/TE | 151 | 0.05 (0.05) | 108 / 111 | 122 / 1,188 | +524 | 5.1 | 5.0 | none | 108, $138, +518 (5.0) |
| d | QB | 58 | 0.05 (0.05–0.10) | 42 / 43 | 70 / 522 | +182 | 3.9 | 2.7 | none | same |
| d | Contested | 43 | 0.15 (0.05–0.70) | 0 / 13 | 0 / 260 | +137 | 1.3 | −0.9 | 0.4 | 0, $0, +137 (1.3) |

- **No class keeps its own value.** RB, WR/TE and QB all sit within 1.3 SE of the pooled value under every model.
- **Contested claims:** the plateau runs from 0.05 to 0.55 or wider under every model; no model separates it from
  the pooled value (largest diff z 1.6, 43 seats). On the 2026 seats the contested cell's own value is no better
  than today's under a, c and d (z −0.7 to −1.0), so it is not a value to wire.
- **RB contested (17 seats) is the one cell over 2 SE**, under the models where rivals don't bid up: a 0.45
  (0.35–0.55, diff z 2.9), b 0.60 (diff z 3.2), b× 0.35. Under c, d and d75 it has no optimum (plateau
  0.05–0.75). 17 seats against a 300-seat minimum: it borrows the pooled value and is named, not wired. Under the
  fixed model 0.10 on these 17 seats is 29 points behind today's 0.75 and 99 behind their best rung, over four
  seasons.
- A surplus can be positive with no claim won (contested rows under c and d): the claims given up had returned
  less than their bids.
- The live rule already lifts a hot name (the rule's `hot` flag) to a dollar over the usual contested win
  (`suggest_bid`'s `hot and contested`); the replay does not count that lift.

## 3. One choice across models (regret)
Regret = the model's best surplus less the surplus at that quantile, in points, all 280 seats.

| Model | 0.05 | 0.10 | 0.25 | 0.35 | 0.40 | 0.50 | 0.75 (today) |
|---|---|---|---|---|---|---|---|
| a fixed | 0 | 9 | 97 | 227 | 292 | 425 | 839 |
| b drift | 0 | 9 | 98 | 229 | 293 | 433 | 847 |
| b× drift, adverse | 0 | 9 | 98 | 229 | 293 | 433 | 868 |
| c adversarial | 0 | 8 | 75 | 212 | 269 | 415 | 886 |
| d runner-up + $X | 0 | 8 | 75 | 212 | 269 | 449 | 921 |
| d75 | 0 | 8 | 75 | 212 | 269 | 415 | 930 |
| **Worst of a–d** | **0** | **9** | 98 | 229 | 293 | 449 | 921 |
| e phantom entry (bound) | 599 | 599 | 375 | 229 | 83 | 21 | 166 |

- **Minimax regret over the four models asked for: 0.05; 0.10 is 9 points behind, a tie in any practical sense.**
  By class the minimax value is 0.05 for RB (0.10: 30 points), WR/TE and QB; for contested seats 0.05 (0.10: 16).
- A single choice is robust across a to d. It is not robust to e: that is the entry question below.

## 4. Entry: the only reaction that matters
Uncontested seats: 191 of 237 are won at every quantile from 0.05 up, so a lower rung only saves money there
unless a rival appears.

**Measured.** 677 skill claims; contested (2+ bidders) on the league's winning level over the 14 days before, the
market median, main run and class. A market one log-unit cheaper drew 4.1 points more contests (SE 3.2, z −1.3).
Moving one team's bids from 0.75 to 0.10 lowers its winning level by 1.26 and it is 6% of the winning bids in a
window: **+0.3 points of entry (2 SE: +0.8)**.

**Break-even.** Each unopposed seat meets, with chance π, a rival at the median losing top bid of its class.

| π (unopposed claims that draw a rival) | Best q | Plateau | Regret 0.10 | Regret 0.25 | Regret 0.35 | Regret 0.50 | Regret 0.75 | 0.10 v 0.75: z pooled / 2026 | 0.35 v 0.75: z pooled / 2026 |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 0.05 | 0.05–0.15 | 9 | 97 | 227 | 425 | 839 | 5.7 / 1.6 | 8.0 / 4.2 |
| 10% | 0.05 | 0.05–0.15 | 8 | 67 | 169 | 326 | 707 | 5.1 / 1.4 | 7.4 / 4.0 |
| 20% | 0.05 | 0.05–0.35 | 7 | 37 | 111 | 227 | 575 | 4.1 / 1.1 | 6.1 / 3.6 |
| 30% | 0.05 | 0.05–0.55 | 7 | 7 | 53 | 128 | 443 | 3.0 / 0.7 | 4.5 / 3.1 |
| 40% | 0.25 | 0.05–0.60 | 28 | 0 | 17 | 51 | 334 | 1.9 / 0.3 | 3.1 / 2.6 |
| 50% | 0.40 | 0.05–0.60 | 106 | 49 | 37 | 30 | 280 | 1.0 / −0.2 | 2.0 / 2.0 |
| 75% | 0.55 | 0.25–0.65 | 326 | 196 | 114 | 4 | 172 | −0.6 / −1.1 | 0.3 / 1.0 |
| 100% | 0.65 | 0.40–0.70 | 585 | 382 | 229 | 16 | 103 | −1.6 / −1.6 | −0.6 / 0.3 |

- The best rung leaves 0.05–0.15 at π = 32.5%; 0.10 equals 0.75 at π = 63%.
- Least-regret rung by how much entry is thought possible: up to 30%: 0.05 (0.10: 9 points); up to 50%: 0.15
  (worst case 91; 0.10: 106); anything up to 100%: **0.35** (worst case 229; 0.10: 585; 0.75: 839).
- 0.35 as bid today (fixed model): 205 claims for $864, +612 points against 0.75 (z 8.0; 2026 z 4.2; changed bids
  z 8.4). Under b, c and d: z 5.9 to 8.2, 2026 z 2.7 to 4.7. It passes the sound path under every model a to d and
  at every π. It costs 227 points against 0.05 if nobody enters.

## 5. What is wired
- `bid_value.DERIVED_R2_VALUES["LADDER_Q"]` stays **0.10**.
- New: `DERIVED_R2_VALUES["LADDER_Q_HEDGE"] = 0.35`, listed in `bid_value.BY_NAME_ONLY`: `DERIVED_R2 = True` never
  turns it on; naming it does, and it wins over `LADDER_Q` when both are named (`bid_value.ladder_q`). The market's
  own mark (`pq`) and the bid's words ("over 35% of similar wins") follow it with no other change.
- `DERIVED_R2` is still `False`. Tests: `tests/test_derived_r2.py` (`test_hedge_is_on_by_name_only`; numpy hidden).

## 6. Limits
- **Entry is measured thinly.** The contest regression sees how this league behaved while most "starts now" bids
  were well over the median; it cannot see a league that has learned one team bids a dollar. The break-even table
  is the honest answer: the owner's belief about π picks the rung.
- **Logging that would settle it:** once a low rung is live, the wide ledger already records `plan_n` per free
  agent; add, per claim the plan made, the bid, whether it won and the best losing bid. Four weeks of contest
  rate on our claims against the league's 15% on such claims reads π directly.
- A lost claim counts 0, not the next-best add it would have been replaced by (this favours higher bids).
- FAAB left is not rolled forward in the replay; 13 to 23% of the league's budget goes unspent, so a saved dollar
  is worth less than 0.39 points to some teams (the result holds down to 0.04).
- The drift replay moves one team at a time; twelve boards bidding low together would lower the winning level
  twelve times as much, and by the fit the rest would follow it down, not up.
- c takes a rival's 90th percentile from its own past bids in dollars, not scaled to the market of the claim.

## 7. Variants run (all reported)
a_fixed (primary), b_drift, b_drift_x, c_adversarial, d_runner_up, d_p75, e_phantom, f_entry. Two changes after
the registration and before any pick was scored (the first run stopped on an error after printing the drift
coefficients only): the drift fit's single "toward the winning level" term was split into the league's pull and the
team's own return (one term mixed the two; unsplit it read 0.74), and the adverse corner's sign on the after-loss
term was corrected. Scores were then run twice: the second run fixed the sign of the implied-entry line (it had
printed −0.3 points for +0.3) and added 0.35 to the printed tables; no pick changed.
