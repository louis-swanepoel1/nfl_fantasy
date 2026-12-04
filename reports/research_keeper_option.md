# Keeper value as an option (4 Dec 2026)

Owner, 4 Dec: "Douglas is a keeper. Your -9 on the prediction makes no sense. Basically everyone
drafted from the 7th round is a gamble. Gambling on a 10th is way smarter. Possible keepers should
not be a drop candidate." (BACKLOG §3, the five items, point 5.)

The keep-or-not choice is made next August, with more information. So what a keeper is worth today
is the value of the right to keep him, E[max(0, surplus)], not max(0, E[surplus]), which was what
`waivers.keeper_loss` used. Caleb Douglas (10th, `value` −9.1) got a `keeper_loss` of 0 and was the
first drop candidate.

Script: `python scripts/research_keeper_option.py --rows ROWS.json` (offline, numpy).

## Data and method

- **Rolling origin, the keeper models' own held-out seasons.** For each target season t from 2022
  to 2025, the carryover (`keepers_fit.fit_carryover`) and, for young WR/TE, the adopted prospect
  model (`fit_prospect`) are fitted on target seasons before t. They predict Weeks 1–14 points in t
  for every row of season t−1. That gives 1,275 player-seasons: 778 carryover and 497 prospect.
- **Each row is priced at every keepable round (2–13)**, as `keepers.player_value` prices it:
  - `value = expected_par(proj − repl, sd_proj) − pick_value(round)`;
  - `sd = √(sd_proj² + band_sd²)`.
- **Realised surplus** S = max(points_t − repl_t, 0) − pick_value(round). This is the pick curve's
  own unit: floored points above replacement, so a bust is a waiver pickup, not negative points.
- **Replacement is point in time.** For the prediction it is the mean of the three seasons before
  t; the realised side uses season t's own. The pick curve is the live one, the same constant on
  both sides.
- **Three keeper worths** are compared against realised max(0, S):
  - **floor:** max(0, value), what `keeper_loss` used;
  - **normal:** E[max(0, N(value, sd))], the option on the published (value, sd), as the brief
    proposed;
  - **exact:** E[max(0, X − repl − pick)] with X ~ N(proj, sd_proj). This is the option on the
    projection itself. For a pick worth more than 0 it equals E[max(0, S)] under the model, because
    max(max(X − repl, 0) − pick, 0) = max(X − repl − pick, 0).

## 1. Is the SD calibrated?

**The projection's SD (`sd_proj`, the one the option reads) is calibrated.** These are held-out
raw-point errors, z = (points − proj) / sd_proj, tiered by the round a player's projected par is
worth (early: his par beats the middle of round 4; mid: down to round 8; late: below):

| tier / model | n | realised RMSE / SD | ±1 SD coverage | z > 1.5 | z > 2 | slope of points on proj |
|---|---|---|---|---|---|---|
| all carryover | 778 | 1.02 | 68% | 10.2% | 3.2% | 0.99 |
| all prospect | 497 | 1.03 | 72% | 8.0% | 4.4% | 1.04 |
| early (2–4) | 176 | **1.24** | 63% | 12.5% | 5.7% | 0.87 |
| mid (5–8) | 151 | 1.06 | 64% | 9.3% | 2.6% | 0.95 |
| late (9–13) | 948 | 0.97 | 72% | 8.8% | 3.5% | 1.07 |
| late, prospect | 462 | 1.00 | 73% | 7.8% | 4.3% | 1.04 |
| late, carryover | 486 | 0.95 | 71% | 9.7% | 2.7% | 1.04 |

(A normal has 68% inside ±1 SD, 6.7% above 1.5 and 2.3% above 2.)

**The published `sd` on `value` is not the spread of the realised surplus,** and is not meant to
be. The surplus is floored at −pick, so its realised spread is about half the SD:

| model | ±1 SD coverage of S − value | realised RMSE / mean SD | mean S − value | slope of S on value |
|---|---|---|---|---|
| all | 95% | 0.49 | +1.7 | 0.97 |
| carryover | 93% | 0.49 | +2.2 | 0.93 |
| prospect | 98% | 0.34 | +1.0 | 1.08 |

The value tiers are identical by round (each player is priced at every round, so the same
players fill every tier). The calibration slope of S on value is 0.91–1.17 in every tier and model.

**Rescaling: none adopted.** The early tier's SD is low by a factor of 1.24 (n 176, about 3.6 SE).
Leave-one-season-out, I estimated the factor on the other seasons and scaled the early tier's
`sd_proj` by it. The option's RMSE against realised max(0, S) moved by −0.52, −0.01, +0.02 and
+0.10 for 2022–2025: better in one season, level in one, worse in two. So the factor stays 1.0.
Those players are kept on the mean anyway: their p_worth is high in every round they cost.

## 2. What the option tracks, and what it doesn't

**The target here, realised max(0, S), is the perfect-foresight worth:** what keeping exactly the
players who turned out worth it would earn. An option on the full-season SD is built to track that,
so winning this test is close to winning by construction. Scaling the SD by 1.2 scores better still
(MSE gain 39.6 against 34.7, z 3.2).

What the test shows is that the full-SD option tracks the perfect-foresight value better than
max(0, value). It does **not** show the option is closer to the truth for today's decision. Today's
worth is the August option, which only the news between December and August moves (§6). The
full-SD option is an upper bound on it, and max(0, value) is the lower bound.

The rows are per player × round (15,300 rows). RMSE is the loss for an expected value, the
quantity `keeper_loss` adds to a drop's cost.

| rows | realised mean | floor: mean / RMSE | normal: mean / RMSE | **exact: mean / RMSE** |
|---|---|---|---|---|
| all | 8.2 | 4.3 / 22.75 | 18.8 / 25.20 | **7.0 / 21.97** |
| early (2–4) | 5.8 | 2.0 / 20.15 | 12.8 / 20.88 | **4.8 / 18.92** |
| mid (5–8) | 8.6 | 4.5 / 23.21 | 19.7 / 25.77 | **7.3 / 22.44** |
| late (9–13) | 9.4 | 5.6 / 23.83 | 21.6 / 27.04 | **8.0 / 23.26** |
| carryover | 11.9 | 6.3 / 28.02 | 25.3 / 30.80 | **10.3 / 27.05** |
| prospect | 2.5 | 1.3 / 9.95 | 8.5 / 12.01 | **1.8 / 9.64** |

- **On RMSE the exact option is best in every tier and for both models.**
  - The MSE gain over the floor is 34.7, z 4.8, with SEs clustered by player-season.
  - It is positive in all four seasons: 2022 49.5 (z 2.9), 2023 30.6 (2.7), 2024 34.7 (2.2) and
    2025 22.8 (1.7).
- **On MAE it is worse:** 9.14 against 7.91 for the floor, z −12.4. The MAE answer is the median,
  and the median of a mostly-zero target is 0, so the floor wins there. `keeper_loss` is added to
  expected points, so RMSE is the loss that matters.
- **Its mean, 7.0,** sits between the floor (4.3, no news by August) and the realised
  perfect-foresight mean (8.2).
- **The normal on (value, sd) is worse than the floor.** It is 2.3× the realised mean, because
  `value` is already floored at −pick: a value near −pick means he is projected below replacement,
  and the normal reads it as a coin flip.

**Chance to be worth the pick** (P(S > 0); held-out bins, all rows):

| predicted | p_worth = Φ(margin / sd_proj): n | mean p | worth | Φ(value / sd) (brief): n | mean p | worth |
|---|---|---|---|---|---|---|
| 0–5% | 7,622 | 1.1% | 2.3% | 166 | 3.4% | 0.6% |
| 5–10% | 1,763 | 7.2% | 10.4% | 151 | 8.7% | 0.0% |
| 10–15% | 1,084 | 12.3% | 15.8% | 351 | 12.3% | 1.4% |
| 15–20% | 777 | 17.4% | 26.5% | 406 | 18.1% | 1.7% |
| 20–25% | 737 | 22.4% | 21.6% | 596 | 23.2% | 2.7% |
| 25–30% | 547 | 27.5% | 31.1% | 796 | 28.0% | 4.5% |
| 30–40% | 843 | 34.8% | 40.5% | 4,288 | 35.9% | 4.3% |
| 40–50% | 607 | 44.7% | 46.3% | 5,324 | 44.7% | 13.3% |
| 50–60% | 471 | 54.9% | 55.8% | 1,777 | 54.2% | 37.8% |
| 60–80% | 541 | 68.8% | 78.7% | 1,093 | 67.8% | 64.7% |
| 80–100% | 308 | 88.8% | 74.7% | 352 | 88.4% | 77.3% |

- **`p_worth` on the margin is calibrated in every bin,** and is slightly conservative in the low
  bins (the tails are a little fat).
- **On rounds 9–13 alone** it reads 1.2% → 2.7%, 12.3% → 16.6%, 22.4% → 21.7%, 27.6% → 32.1% and
  34.8% → 41.2%.
- **On prospect rows alone** (fewer rows, noisier) it reads 0.3% → 1.6%, 7.2% → 18%,
  17.4% → 22.6%, 22.5% → 21.1% and 34.1% → 50%.
- **The brief's Φ(value / sd) is far off:** it says 36% where 4% happened.

## 3. POSSIBLE_P

Each cut on p_worth (all player × round rows; the base rate of "worth keeping" is 17%):

| cut | rows flagged | worth keeping, above the cut | below the cut | share of the worth-keeping caught |
|---|---|---|---|---|
| 0.10 | 39% | 38% | 3.9% | 86% |
| 0.15 | 32% | 43% | 5.1% | 80% |
| 0.20 | 27% | 46% | 6.6% | 72% |
| **0.25** | **22%** | **52%** | **7.5%** | **66%** |
| 0.30 | 18% | 56% | 8.5% | 59% |
| 0.40 | 13% | 62% | 10.5% | 46% |

**`POSSIBLE_P = 0.25` is a judgment cut, not an estimate.**
- **At the cut:** the players at or above it were worth keeping 51.6% of the time. The SE is 2.7
  points, clustered over 317 player-seasons, so that is within 1 SE of 50%.
- **By season:** the cut where that rate first reaches 50% (0.05 grid) is 0.25 in 2022, 0.20 in
  2023, 0.35 in 2024 and 0.30 in 2025.
- **At the line:** because p_worth is calibrated, a player there is worth his pick about one time
  in four (21.6% and 31.1% in the bins either side).
- **Why 0.25 stays:** the owner asked that possible keepers not be drop candidates.

**Counting the option twice (reviewer).** A possible keeper is excluded from drops outright, and
his `keeper_loss` (the option) is also added to his drop cost. For an excluded player the second
count does nothing. Near the cut, though, the exclusion and the loss both reward the same option.
The exclusion stays because it is the owner's rule; the loss is what ranks everyone below the cut.

## 4. What changed in the code

- **`keepers.option_value(mean, sd)`** = E[max(0, N(mean, sd))] and **`keepers.p_worth(mean, sd)`**
  = Φ(mean / sd), both standard library. They are called on the row's **margin** = proj − repl −
  pick_value and **sd_proj**, not on (value, sd).
- **Every keeper row** (`player_row`, so the keeper block, the shared league rows and `pickup`)
  carries `proj_par`, `sd_proj`, `margin`, `option`, `p_worth` and `possible`. A row that needs a
  traded-away pick, or is stopped by the two-season limit, is priced at its keep round too.
- **`keepers.possible(row)`** is true when the row is keepable or `needs_pick`, not K/DEF, not a
  first-rounder, and `p_worth ≥ POSSIBLE_P`.
- **`keepers.keeper_losses(rows, keep)` / `keepers.keeper_loss(kc, pid)`** give the keeper value
  lost by dropping or trading a player.
  - Next August the team keeps the best two whose surplus is above 0. The loss is E[best two with
    him] − E[best two without him], with V_i ~ N(margin_i, sd_proj_i), on 4,000 common seeded draws.
  - A player alone is worth his option. A possible keeper behind two better ones loses only the
    draws where he makes the top two, so his loss is above 0 whenever his option is.
  - `kc` is the waiver keeper context (`keepers.league_context`, which `waivers.keeper_context`
    passes through).
- **`keepers.is_possible_keeper(kc, pid)`** and **`keepers.option_facts(kc, pid)`** give the
  round, p_worth, option, possible and loss for one of my players, for a drop row's `keeper` dict.
- **The keeper block** gains `possible` (ids), `possible_p`, and each row's `keeper_loss`.
- **The verdict is unchanged.** It still keeps on the mean (`best_pair`, `verdict`), because that
  decision is made at keeper time.
- **`trades.League.keeper_value`** (the value chart's keeper points and the "would be a round-N
  keeper" text in offers) is now the option. The text gives the chance: "a round-9 keeper chance for you (38% to
  beat that pick, worth +4 now)". The figure is in now-points (Δ × the option); the line appears when
  that is 0.5 or more, the same threshold as the chart. A player outside the mean's best two adds
  "not in your best two on today's numbers", so it doesn't contradict "next season +N", which is
  the mean of the best two.
  - The offers' team keeper totals (`next_value`, best two given the picks) stay on the mean, like
    the verdict.
  - `KEEPER_BASIS` (after the season) is untouched.
  - `trades.py` never read `keeper_loss`.

## 5. Not wired here (other agents' files)

- **`waivers.keeper_loss`** still uses max(0, value) over the next keeper. The fix is one line:
  `return keepers.keeper_loss(kc, pid)`. Its `kc` already carries `rows` and `keep`.
- **The drop exclusion.** `drop_candidates_by_cost` should skip `keepers.is_possible_keeper(kc, pid)`.
- **The waiver fields.** `mark_keepers` should copy `p_worth`, `option` and `possible`
  (`keepers.pickup` returns them), and drop rows can take `keepers.option_facts(kc, pid)` as their
  `keeper`.
- **The page** should show "4% to be worth a 10th" (Douglas) from `p_worth` and the round.

## 6. Caveats

- **The option uses the full-season SD, so it is an upper bound.**
  - The August choice sees only part of the season's surprises: camp, depth charts and the
    preseason ranks.
  - The right spread is the information that arrives between December and August,
    √(Var_Dec − Var_Aug), where Var_Aug is the error left after the August information.
  - E[max(0, ·)] on the full SD is the upper bound on what the right to keep is worth; the floor is
    the lower bound. The held-out test (§2) shows that the upper bound tracks the perfect-foresight
    worth, not where today's value lies between the bounds.
  - Estimating Var_Aug with the preseason expert ranks as the August information is a follow-up
    (queued by the chief of staff).
- **No correlation between keepers** in `keeper_losses`, and no pick-slot clash (two keepers in a
  round with one pick). The mean-based `best_keepers` still handles picks for the verdict.
- **The pick curve was fitted on 2023–25 drafts,** which overlap the held-out seasons. It is the
  same constant on both sides of every comparison.

By position (held out), sd_proj is calibrated at every position: realised RMSE / SD is QB 1.02,
RB 1.04, WR 0.99 and TE 1.07. Rows at p_worth 0.25–0.40 averaged 32% predicted; the share worth
keeping was QB 30%, RB 38%, WR 41% and TE 26%.

## 7. Before and after (Week 13, 4 Dec snapshot, all 12 boards)

| player (team) | round | value ± sd (before, unchanged) | margin / sd_proj | p_worth | option | possible | keeper_loss before → after |
|---|---|---|---|---|---|---|---|
| Caleb Douglas (11) | 10 | −9.1 ± 39.1 | −69.7 / 39.1 | **3.7%** | 0.6 | no | 0 → 0.3 |
| Caleb Williams (11) | 6 | +6.0 ± 93.2 | −54.0 / 93.1 | 28% | 16.2 | yes | – → 14.8 |
| Rome Odunze (11) | 4 | −13.5 ± 54.7 | −53.1 / 54.5 | 16.5% | 4.8 | no | 0 → 4.0 |
| Matthew Golden (3) | 9 | +0.7 ± 39.1 | −19.8 / 39.1 | 31% | 7.6 | yes | – → 3.2 |
| Ashton Jeanty (2) | 1 | −22.3 ± 67.9 | −35.5 / 67.1 | 30% | 12.7 | yes | – → 10.6 |
| Zay Flowers (3) | 2 | −17.1 ± 54.9 | −32.7 / 54.5 | 27% | 9.2 | yes | – → 4.6 |
| T.J. Hockenson (9) | 7 | −0.1 ± 45.1 | −24.6 / 45.1 | 29% | 8.3 | yes | – → 7.2 |

**Douglas is not a possible keeper on our model.**
- **His projection:** 84 points in Weeks 1–14 next season, 6 a game (rookie, pick 75, Miami
  −7.7 a game vs average, dynasty WR52). A 10th is worth 10 points above replacement, so he needs
  154 points, 11 a game.
- **What history says:** held out, players our model gives a 2–5% chance beat their pick 2–3% of
  the time. On prospect rows alone the 0–5% bin is 0.3% predicted and 1.6% realised.
- **Where the brief's 41% came from:** the normal on (value −9.1, sd 39.1). His value sits 1.1
  above its floor of −10.2 (a bust is a waiver pickup), so almost all of that normal's mass below
  −10.2 is impossible. That is the error the held-out table shows (36% said, 4% happened).
- **What would move him:** his off-season inputs (vacated targets, rookie competition, a team
  change) sit at the training mean until `keepers.set_prospect_offseason` runs, and the August
  dynasty rank will update. If the owner's view is right, it should show up there. **Owner input
  to log:** the owner rates Douglas as a keeper and our model doesn't (BACKLOG §3).

**League-wide:** 38 possible keepers on 12 teams (1 to 6 a team). The owner has two: Smith
(57%) and Caleb Williams (28%).

**Verdicts:** unchanged on all 12 boards (same text, same best two).

**Board diff** (`scripts/dev/boards.py diff`): only `keepers` and `trades` change on every board;
`waivers` is identical, because `waivers.py` is not wired yet.
- **Keepers:** every row gains `proj_par`, `sd_proj`, `margin`, `option`, `p_worth` and
  `possible`; keepable rows gain `keeper_loss`; the block gains `possible` and `possible_p`.
- **Trades:** the chart's `keeper_value` is now the option on 116 of 139 rows (none fell). Chart
  value is rest of season + 0.30 × keeper value, so it moves by 1.2 on average and at most +4.7
  (Swift, rd 2: 0 → 15.5 keeper points). The chart order shifts in places (Coleman moves above
  Bijan Robinson). `my_keepers` reorders on the option: Smith 26.5, Williams 16.2, Odunze 4.8,
  Pickens 4.5. A row whose keeper points round to 0 now says "not worth his round-N pick" only
  below 0.5 points.

**Drop order once `waivers.keeper_loss` reads the option** (owner, cost_gross − old loss + new
loss): Okonkwo 48.6 → 50.5, Douglas 50.2 → 50.5, Pickens 52.8 → 56.8. So Okonkwo and Douglas tie
as the first drop, and Pickens moves further back. Douglas is not a possible keeper, so the planned
drop exclusion would not protect him.
