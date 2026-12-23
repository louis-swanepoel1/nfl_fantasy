# Round 2 redo: the K/DEF bars, the close-call ratio and the bid rungs, derived

23 Dec 2026. Owner, 23 Dec: "Our thumb sucking value can't be what we use. It must be derived from data. I think
the test groups are too massive and should be done better." This redoes the Stage 5, 7 and 10 constants that were
left as "within noise of today's", by `reports/derivation_protocol.md`. `waivers.MIN_GAIN` is another job's.

- Code: `scripts/dev/r2/` (`register.py`, `derive.py`, `kdef.py`, `pairs.py`, `bids.py`, `seats_wide.py`,
  `record.py`). Registry: `reports/registry/redo_r2_bars_rungs.jsonl` (registered in commit `6ecf296`, before any
  score); every number below: `reports/registry/redo_r2_bars_rungs.json`.
- **No live number changes.** Values that passed sit behind `waivers.DERIVED_R2 = False` and
  `bid_value.DERIVED_R2 = False` (`True` turns all on; a set of names turns on only those), tested by
  `tests/test_derived_r2.py` in the deploy gate.

## Verdict

| Constant | Today | Derived | Interval (95%) | Walk-forward picks | Sound path (pooled / 2026 / changed rows) | Wired (off) |
|---|---|---|---|---|---|---|
| `waivers.STREAM_GAIN` | 1.5 | **1.875**, one value for K and DEF | 0.875 to 2.875 (plateau 1.25 to 2.25) | 1.875, 0.875, 1.875 | z 0.63 / 1.55 / 0.63: passes | `STREAM_GAIN` 1.875 |
| `waivers.PIVOT_GAIN` | 0.75 | Replay built. K **0.75**; DEF 0.375 | K 0.625 to 2.25; DEF 0.25 to 2.875 | K 0.625, 0.625, 0.75; DEF 0.25, 0.375, 0.375 | K: same as today's. DEF z 0.58 / −1.92 / 0.58: fails | No |
| `model.KDEF_KEEP` | 0.5 | **0.0**, one value | −0.375 to 0.25 | 0.0, 0.125, 0.0, 0.0, 0.0 | z 0.91 / 0.44 / 0.91: passes | `KDEF_KEEP` 0.0 |
| `future.CLOSE`, `suggestions.CLOSE` | 0.9 | **0.905**, one value | 0.869 to 0.926 | 0.923, 0.901, 0.905 | Same as today's at two decimals | No change needed |
| `model._swap_plan` close call | 0.85 | **0.9** (the same ratio) | as above | as above | calls it drops are right 59.3% (z 1.37 over 55%; 2026 68%): passes | `SWAP_CLOSE` 0.9 |
| `waivers.FA_EDGE` | 0.5 | **No fixed edge: a rule on the landing chance** | main run: 0.75 to "always"; other runs: anything | main 3.0, 4.0, 3.5; other 0, never, 0 | rule: main z 1.42 / 1.03; other z 1.65 / 0.25: passes | `FA_EDGE` "landing" |
| `bid_value.LADDER_Q` | 0.75 | **0.10** | 0.05 to 0.10 (the low end is the $1 bid) | 0.10, 0.10, 0.10 | z 6.28 / 2.26 / 6.44: passes (projected-worth check z 1.18) | `LADDER_Q` 0.10 |
| `bid_value.NO_RUSH` | 1.1 | **1.0** (the rule's floor alone) | 0.5 to 0.7 bid the same as 1.0 | 0.8, 0.7, 0.7 | z 3.45 / 2.53 / 11 bids: passes | `NO_RUSH` 1.0 |
| `bid_value.SOON_P` | 0.5 | Under 0.5 loses (z −4.8). Over it: 6 seats | thin | 0.7, 0.7, 0.7 | 3 bids change: thin | No |
| `bid_value.SOON_GAIN` | 1.0 | 0 to 1.0 bid the same. Over it: 2 bids | thin | 1.5, 2.0, 2.0 | 2 bids change: thin | No |
| `bid_value.MIN_START_GAIN` | 0.3 | **0.3** at the derived ladder; under 0.3 loses (z −5.6) | 0.3 to 2.4 | 0.6, 0.3, 0.3 | Same as today's | No |
| `go_for_it.BID_Q` | 0.75 | **0.80** wins 3 in 4. On value alone: 0.35 (wins 30%) | 0.65 to 0.95 | 0.9 (won 80%, 91%) | z 0.13 / 0.70: passes | `GO_BID_Q` 0.80 |
| `go_for_it.CHASE_Q` | 0.90 | 0.95 wins 9 in 10 | 0.85 to 1.0 | 0.95, 0.95 | z −0.30 / −4.93: fails | No |

**Owner decisions.**
1. **`LADDER_Q` 0.10** is the big one. A "starts now" or empty-spot bid a dollar over the 10th percentile of
   comparable wins kept 198 of 217 claims for $277 against $2,670. It gives up 19 claims (9%) at $126 saved each.
   It also lowers the rule's floor (today a bid never goes under the market's median).
2. **Go for it.** 0.80 is the quantile that does what "price to win" says. On value alone the data says not to pay:
   a class claim returned $16 on average (RB $2, WR/TE $28), and past the median each extra win cost $33 to $96.
3. The rest are small: `STREAM_GAIN` 1.875, `KDEF_KEEP` 0, `SWAP_CLOSE` 0.9, `FA_EDGE` by landing chance,
   `NO_RUSH` 1.0.

## Method (the protocol, as registered)
- **Three readings.** Plateau centre (median of the grid values within 1 paired SE of the best); pooled optimum
  with a bootstrap interval over clusters (2,000 draws); walk-forward (each season scored at the plateau centre of
  the seasons before it). **The derived value is the pick of the seasons before 2026**, so 2026 is out of sample.
- **Sound path:** z of derived against today's ≥ −1 pooled, on 2026 and on the rows whose decision changes.
- **Cells** keep their own value only with about 300 rows (30 team-seasons) and an optimum over 2 SE from the
  pooled one. None did; each is listed.
- **Costs** from this league's won K/DEF claims, 2023–26 (FAAB at $2.56 a point):

| | Contested | Claim lands | Median winning bid |
|---|---|---|---|
| K, main run | 20% | 85% | $3 (1.17 points) |
| K, other runs | 5% | 96% | $1 (0.39) |
| DEF, main run | 51% (33% in 2023–24, 65% in 2025–26) | 56% (72%, 44%) | $5 (1.95) |
| DEF, other runs | 14% | 88% | $1 (0.39) |
| Any run | K 12%, DEF 31% | K 91%, DEF 74% | K $2 (0.78), DEF $3 (1.17) |

## 1. `STREAM_GAIN`: 1.875
Stage 5's replay: 652 K and 689 DEF team-weeks, incumbent against the best projected free one. Net = landing chance
× (points gained − the bid). Grid −1 to 4 by 0.125, cut to the edges the sample holds. The drop is priced by
`DropCost` live and is not part of this bar.

| Sample or cell | n | Plateau | Centre | 95% interval | Picks | Note |
|---|---|---|---|---|---|---|
| **K + DEF, any-run cost** | 1,341 | 1.25 to 2.25 | 1.625 | 0.875 to 2.875 | 1.875, 0.875, 1.875 | **derived 1.875** |
| K | 652 | 0.875 to 1.875 | 1.75 | 0.75 to 2.125 | 0.75, 0.75, 1.125 | v pooled z 0.95; its own pick fails (2026 z −1.3) |
| DEF | 689 | 0.0 to 2.25 | 1.125 | 0.125 to 2.875 | 0.25, 0.625, 1.0 | v pooled z −0.78 |
| K, main-run / other-run cost | 652 | 1.875 / 0.625 to 1.875 | 1.875 / 1.0 | | | z 1.74 |
| DEF, main-run / other-run cost | 689 | 1.25 to 2.25 / 0.125 to 2.875 | 1.5 / 1.625 | | | z −0.1 |
| K, Weeks 1–6 / 7–12 / 13–17 | 226 / 244 / 182 | | 1.5 / 1.75 / 0.875 | | | z −0.46, 0.0, −1.16; thin |
| DEF, Weeks 1–6 / 7–12 / 13–17 | 229 / 261 / 199 | | 2.25 / 1.75 / 0.125 | | | z 0.88, 0.76, −0.95; thin |
| DEF, candidate claimed by 2+ teams | 82 | −0.75 to 4.0 | 1.5 | | | z 0.26; thin. At the contested cost its pick (2.25) fails |
| K, candidate claimed by 2+ teams | 18 | | | | | thin |
| Top 12, 2021–26: K / DEF | 880 / 975 | 0.125 to 2.625 / −0.75 to 1.5 | 1.375 / 0.125 | | 2026 pick 1.375 / 0.75 | a check, not a roster replay |
| Real won claims: K / DEF | 59 / 180 | −0.625 to 0.625 / −1.0 to 3.125 | 0.0 / 0.375 | | | thin; contested DEF claims lean higher (3.0, z 1.96) |

- Against 1.5, on all rows: 1.875 +40 points (z 0.63), 2026 z 1.55, the 56 changed team-weeks z 0.63. Walk-forward
  −44 ± 67 (z −0.66; 2024 +5, 2025 −83, 2026 +34). Today's 1.5 is inside the plateau.
- **K's edge is not stable:** its best bar was 0.75 in 2023–24 and 2.0 in 2025–26. Only 7% of K team-weeks clear 1.5.
- Late weeks lean lower at both positions, under 2 SE and under 300 rows. A follow-up for 2027, not a cell.

## 2. `PIVOT_GAIN`: the replay now exists; no value passes
**The replay.** A point-in-time rest-of-season number on `kdef_ros_live`'s method: this week's walk-forward number,
carried to each later week by our K/DEF number's own response to the line (K +0.14 to +0.19 points a point of
implied total; DEF −0.47 to −0.52 a point of the opponent's). Week w reads its closing line; later weeks a line
known then, from team ratings fitted on closing lines before week w.
- **Named approximation:** the live board reads the book's look-ahead line, never cached. The rated line tracks
  the closing one at r 0.73 a week ahead and 0.64 six weeks ahead (RMSE 2.6 to 3.1 against an SD of 3.9).
- **Policy replay, sequential:** each team starts with its real K/DEF and switches to the best free one when the
  mean edge over the weeks left clears the bar. Objective: the spot's points over the season, less bids. A lost
  claim retries; a lost job forces a switch; a bye is a one-week stream. 48 team-seasons a position.

| Bar | K: points a team-season (switches) | DEF: points a team-season (switches) |
|---|---|---|
| 0 | 104.5 (9.1) | 126.8 (5.3) |
| 0.25 | 103.8 (5.5) | 131.5 (4.3) |
| 0.5 | 111.6 (4.2) | 132.2 (3.5) |
| 0.75 (today) | 115.5 (2.1) | 130.2 (3.0) |
| 1.0 | 115.1 (1.5) | 131.1 (2.6) |
| 1.5 | 117.0 (0.4) | 129.6 (2.2) |
| 2.0 | 119.9 (0.2) | 129.5 (1.5) |
| 3.0 | 120.0 (0.04) | 129.3 (0.7) |

- **K.** Under 0.5 loses clearly (0.25: z −4.5). Over the bars where teams still switch (to 2.125) the plateau is
  0.625 to 2.0 and the picks are 0.625, 0.625, **0.75: today's value**. On the full grid the pick is 3.0 ("never
  switch"; pooled z 1.26, 2026 z 3.57), a grid edge. The top-12 check disagrees with it (centre 0.375; 2.0 and
  above z −1.7). Derived: 0.75, interval 0.625 to 2.25.
- **DEF.** Level from 0.25 to 3.4. The picks (0.25, 0.375, 0.375) lost to 0.75 in each of 2024, 2025 and 2026
  (−193 ± 48, z −4.0; 2026 z −1.92), so 0.375 fails. The top-12 check prefers 1.375 (z 3.1 there; −52, z −0.57
  in the league). No value passes on the league's own teams.
- **Cells.** Era: K 0.625 (2023–24) v 1.875; DEF 0.375 v 2.5 (z −2.05), 24 team-seasons each: thin. Week bands:
  K 2.75, 3.0, 2.625; DEF 2.75, 0.5, 3.75 (z 0.18, −1.66, 1.21).
- The 2026 wide ledger holds this-week rows only, so it cannot serve the switch.
- **Logging to make it exact (proposed job, S):** `ledger_wide.py` keeps each K/DEF row's `ros.weekly` and the
  switch's `my_ros`; the ledger's signals keep the look-ahead line each build read. One season of that replaces
  the rated line.

## 3. `KDEF_KEEP`: 0.0
Policy: bench Sleeper's starter for the other K/DEF when other − starter clears the bar. Pairs among the top 12,
2021–26, in both orientations so the grid runs below zero (−2 to 3 by 0.125).

| Sample or cell | n | Plateau | Centre | 95% interval | Picks | v pooled |
|---|---|---|---|---|---|---|
| **K + DEF** | 18,256 | −0.375 to 0.375 | **0.0** | −0.375 to 0.25 | 0.0, 0.125, 0.0, 0.0, 0.0 | |
| K | 8,228 | −0.125 to 0.125 | 0.0 | −0.375 to 0.5 | | z 0.0 |
| DEF | 10,028 | −0.375 to 0.375 | −0.125 | −0.5 to 0.25 | | z −0.44 |
| Weeks 1–6 / 7–12 / 13–17 | 5,658 / 7,064 / 5,534 | | 0.0 / 0.0 / 0.0 | | | z 0.0 |
| This league, two DEF | 51 | −2.0 to 0.875 | | | | thin; borrows |
| This league, two K | 5 | | | | | thin; borrows |

- Against 0.5: z 0.91 pooled, 0.44 on 2026, 0.91 on the 2,163 pairs with a gap of 0 to 0.5.
- Does Sleeper's starter know something our number lacks? On 15 league near-ties the other one scored +0.47 ±
  2.55 more: no sign of it. Wired as 0 with a tie still keeping Sleeper's starter.

## 4. The close call: 0.905, on both populations
Pick-right against the ratio lower ÷ higher, fitted as P = 1 / (1 + exp(−b × (1 − ratio))); the derived ratio is
where a call **at** that ratio is right 55%.

| Population | n | Ratio at 55% | 95% interval | Walk-forward |
|---|---|---|---|---|
| **League bench calls (the decision)** | 1,310 | **0.903 ± 0.015** | 0.869 to 0.926 | 0.923, 0.901, **0.905** |
| All same-position pairs | 177,723 | 0.907 ± 0.002 | 0.902 to 0.911 | 0.908, 0.904, 0.900, 0.904, 0.905 |
| All pairs, re-weighted to the league calls' mix | 177,723 | 0.901 ± 0.005 | 0.889 to 0.910 | |

- **Stage 7's 0.9 against 0.8 is resolved.** Its rule pooled every call at or above an edge, which mixes in the
  coin flips near 1 and so depends on the population's mix. Read at the ratio itself, the two populations agree.
  The decision population is the league bench calls.
- **Cells (league):** RB 0.926 ± 0.012 (z 1.2), WR 0.862 ± 0.039 (z −0.98), TE 0.938 ± 0.017 (z 1.54, 180 calls).
  All pairs: RB 0.908, WR 0.907, TE 0.905. Weeks: 0.917, 0.906, 0.859 ± 0.115. Starter under or over 10.6 points:
  0.920, 0.885. Era: 0.901, 0.904. One value.
- Calls flagged at 0.905+ were right 54.5% ± 3.1 (2026: 54.0%). 0.905 is today's 0.9 at the two decimals the code
  holds (16 of 1,310 calls differ): no change.
- **`model._swap_plan`'s 0.85** is the same decision. Calls between 0.85 and 0.905 were right 59.3% ± 3.2 (2026:
  68%), so they are not close. Wired as `SWAP_CLOSE` 0.9.
- The 55% line itself is the brief's choice, not derived.

## 5. `FA_EDGE`: the landing chance decides
343 DEF stream team-weeks where the second-best free defence also clears the stream bar. The best scored +3.31
over the incumbent, the second +1.84; their projected gap averaged 0.82 and predicts nothing.

| Landing chance of the claim | Plateau of the edge | Best edge | Reading |
|---|---|---|---|
| 0.14 (contested) to 0.56 | 0.75 to "always free" | 4.0 | take the free add |
| 0.70 to 1.0 | the whole grid | 3.25 to 3.5 | no edge differs |
| DEF main run (56%, $5) | 0.75 to "always" | 4.0; picks 3.0, 4.0, 3.5 | free add: z 1.42, 2026 z 1.03 |
| DEF other runs (88%, $1) | the whole grid | 0.0; picks 0, never, 0 | claim the best: z 1.37, 2026 z −0.11 |

- **That is why the sign flipped in Stage 7.** At the main run, 0.56 × (3.31 − 1.95) = 0.76 points for the claim
  against 1.84 for the free add. At other runs, 0.88 × (3.31 − 0.39) = 2.57 against 1.84. Break-even is a claim
  about 86% to land.
- **Derived form (registered):** take the free add when its gain ≥ landing chance × (the claim's gain − its bid in
  points). Against today's 0.5: main run +398 points over 343 team-weeks (z 1.42; 2026 z 1.03); other runs +185
  (z 1.65; 2026 z 0.25). Era cost cells: z 1.21 to 1.67 at the main run; other runs 1.35 and 0.02.
- K: 30 team-weeks, thin; it borrows the form.

## 6. The bid rungs
Stage 10's seats, rebuilt with market quantiles from 0.05 to 0.99. **Primary objective, realised:** on the real
winners' seats, a bid that beats the best losing bid earns what the player then gave the winner in his dollars,
less the bid. Beside it, Stage 10's objective on all seats (projected worth).

### `LADDER_Q`: 0.10
280 winners' seats that start now or fill an empty spot (one quantile for both since the owner's switch today).

| Quantile | Claims won | FAAB | Surplus v 0.75 (realised) | All seats, projected |
|---|---|---|---|---|
| 0.05 | 196 | $247 | +2,261 (z 6.4) | +452 (z 0.9) |
| 0.15 | 198 | $301 | +2,218 (z 6.3) | +569 (z 1.1) |
| 0.25 | 201 | $481 | +2,011 (z 5.8) | +884 (z 1.9) |
| 0.45 | 208 | $1,230 | +1,232 (z 6.8) | +447 (z 1.0) |
| 0.65 | 213 | $2,079 | +566 (z 5.0) | +293 (z 1.6) |
| 0.75 (today) | 217 | $2,670 | 0 | 0 |
| 0.85 | 220 | $3,597 | −951 (z −7.0) | −901 (z −5.2) |
| 0.95 | 222 | $5,150 | −2,504 (z −9.3) | −2,330 (z −5.6) |

- Plateau 0.05 to 0.15, centre 0.10; the low end is the $1 bid, a structural edge. Picks 0.10 in each test
  season; walk-forward +1,709 ± 340 (z 5.0; +540, +764, +404). 2026 z 2.26. On projected worth the best is 0.25
  and 0.10 reads +593 (z 1.18; 2026 z −0.12).
- **Cells (all thin, none over 2 SE by more than one grid step):** RB 0.40 (plateau 0.05 to 0.55, z 1.77, 71
  seats); WR/TE 0.10; QB 0.05. Weeks 0.05 each. Era 0.10, 0.05. Contested seats 0.45 (plateau 0.05 to 0.75, z 1.63,
  43 seats); uncontested 0.05. Empty spot 0.10.
- **Limits.** Rivals do not react in a replay. 13 to 23% of the league's budget goes unspent, so a saved dollar is
  worth less than a dollar to some teams. Contested and RB seats lean higher. This is the owner's call.

### The other rungs
- **`NO_RUSH` 1.1 → 1.0.** 69 "starts soon" winners' seats. 0.5 to 1.0 bid the same (the floor, likely + 1): the
  same 48 claims for $11 less (z 3.45; 2026 z 2.53). 1.3: −$53 (z −5.5); 1.5: −$105. The floor is structural.
- **`SOON_P` 0.5.** 0.1: −$407 (z −5.1); 0.3: −$368 (z −4.8); 0.6 to 0.9: +$36 on 3 bids (all seats −$25).
  Seats classed "soon": 210 at 0.1, 125 at 0.4, 97 at 0.5, 91 from 0.6. Under 0.5 loses; over it 6 seats move:
  thin, stays. Logging that would settle it: each row's `p_start` by week in the wide ledger.
- **`SOON_GAIN` 1.0.** 0 to 1.0 bid the same; 1.5 to 3.0: +$28 to +$36 on 2 bids. Thin, stays.
- **`MIN_START_GAIN` 0.3.** At today's ladder the curve never falls (8.0: +$1,207, z 4.5): a higher bar re-classes
  starters as bench, which bid $1, so it is the ladder's level again. At the derived ladder (0.10) the plateau is
  0.3 to 2.6 and the picks are 0.6, 0.3, **0.3**. Under 0.3 loses at either ladder (z −5.6). Stays 0.3.

## 7. Go for it: the price to win
53 class claims with 8+ earlier ones (of 69). What a claim returned: $16.2 on average, median $0 (RB $1.9 on 24;
WR/TE $28.0 on 29).

| Quantile | Won | Mean price | FAAB on wins | Each extra win cost | Surplus (realised) |
|---|---|---|---|---|---|
| 0.35 | 30% | $3 | $57 | $5 | +19 |
| 0.45 | 38% | $5 | $126 | $22 | +67 |
| 0.50 | 53% | $8 | $258 | $17 | −38 |
| 0.60 | 62% | $13 | $438 | $33 | −193 |
| **0.75 (bid)** | 70% | $19 | $732 | $65 | −498 |
| 0.80 | 75.5% | $22 | $865 | $44 | −484 |
| **0.90 (chase)** | 85% | $29 | $1,352 | | −904 |
| 0.95 | 92.5% | $38 | $1,857 | | −1,009 |

- **The X that pays:** the surplus plateau is 0.10 to 0.45 (best 0.45, 95% interval 0.20 to 0.50): winning 30 to
  38% of class claims. Past the median each extra win costs $33 to $96 against $16 returned. WR/TE alone is flat
  from 0.35 to 0.95; RB never pays. Cells are thin (24, 29); 2023–24 leans higher (z 2.2, 15 claims).
- **The quantile that wins what the name says:** 3 in 4 needs **0.80** (95% interval 0.65 to 0.95); 9 in 10 needs
  0.95. 0.80 against 0.75: +$14 (z 0.13), 2026 z 0.70 (won 83% against 74%): passes, wired. 0.95 against 0.90:
  −$106, 2026 z −4.9 (the same 91% for $108 more): fails; 0.90 won 91% in 2026 as it is.
- **Cheapest rule:** the last 16 claims at 0.75 win the same 75.5% for $863 against $865. No gain from recency.

## What was not done
- No board rebuild with a switch on; the switches change only the lines named in `tests/test_derived_r2.py`.
- `PIVOT_SHARE_CAP`, `FUTURE_DISCOUNT`, `FUTURE_CAP`, `MIN_CLAIMS`, `SWAP_MAX_COST` and `SLOT_SWITCH_MIN` were
  not in this brief.
- The bid replay uses flat Sleeper projections for worth (no point-in-time board before 2026).

## Reproduce
`python3 scripts/dev/r2/seats_wide.py --cache .cache --out <pad>/r2/seats.json` (2 minutes), then `kdef.py <pad>`
(4 minutes), `pairs.py <pad>`, `bids.py <pad>`, `record.py <pad>`. Needs Stage 5's `kdef_rows.json`, Stage 6's
`cuts_*.npz` and Stage 10's `seats.json` in the sibling scratch folders.
