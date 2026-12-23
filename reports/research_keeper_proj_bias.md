# Keeper projection bias: where it is, the derived correction, the cut again

23 Dec 2026. Owner, 23 Dec: "Our thumb sucking value can't be what we use. It must be derived from data."
Method: `reports/derivation_protocol.md`. Follow-up to `reports/redo_r3_odds_keepers.md` section 4 ("the keeper
projection reads 7 points low at every week"). Nothing live changes: the correction is wired behind a switch that
is off.

- Code: `scripts/dev/kproj/kproj_prep.py` (the replay), `scripts/dev/kproj/kproj_score.py` (scores).
- Registry: `reports/registry/keeper_proj_bias.jsonl`. Three registrations, each before its scores: the level,
  games and shrink forms; then the level's half-step refinement and the cell split; then the under-replacement form.
- Switch: `keepers.DERIVED_KPROJ = False`, `KPROJ_REST_B = 12.5`, `keepers.kproj`. Test:
  `tests/test_keeper_proj_bias.py`, in `OFFLINE_TESTS`.

## Summary

| Question | Answer |
|---|---|
| Is the projection low? | Yes: +7.1 points (SE 2.2) held out, 0.2 / 10.8 / 10.3 / 7.6 by origin 2022–25. |
| Level or slope? | Both, in different places. At the season's end the slope is 0.99 (SE 0.05): a level. In season it is 0.77 before Week 5, rising to 0.93 before Week 14: too much spread. |
| Where is the level? | In players projected under replacement (+9.4, SE 2.3). Not in projected starters (−3.3, SE 5.7). The two differ by 2.5 SE on the derived level. |
| Position, model, age? | No cell is 2 SE from pooled. One value. |
| Derived correction | Under replacement only: +12.5 points, capped at replacement (68% 10–17.5, 95% 7.5–22.5). |
| Sound path | Passes: Brier z +2.7 pooled, +1.7 on the 2025 origin, +2.2 on rows at 10–50%. Points MAE z +0.7. |
| `POSSIBLE_P` on the corrected projection | Derived 0.24 (68% 0.13–0.38). **Fails** the 2025 origin (z −2.3). Worse than R3's −1.6. |
| Proposed for switch-on? | **Not on its own.** With the cut left at 0.25 the hold rule on bench rows loses 1.6 points a team-season (z −1.8). It needs the owner's call on the cut (section 5). |

Also found and fixed: R3 added `keepers.season_share()` (no arguments), which replaced
`keepers.season_share(season, current)`, the data-policy weight the keeper fits read. `keepers_fit.fit_carryover`
and `fit_prospect` raised a TypeError, so the next keeper refit would have failed. R3's function is now
`keepers.season_played()`; a test pins both.

## 1. Data

- Stage 8 / R3's replay, rebuilt with each row's age, his team's games so far and every league team's keepable
  players. Origins 2022–25 (outcomes 2023–26), decision weeks 5, 8, 11, 14 and the season's end, strict refits.
  The projections match Stage 8's on every 2022–25 row.
- General sample: 4,156 rows on 1,025 player-seasons (QB/RB/WR/TE at or above `RELEVANT_PPG`, a game played).
  The Brier is on rounds 2–13, as R3.
- League sample: 36 team-seasons (2023–25). 523 keepable bench rows for the hold rule; 180 team-weeks for the best two.
- SEs: bootstrap over player-seasons (general) and team-seasons (league). Four origins only, and seasons move
  together, so the SEs flatter the precision.
- "Held out" means each origin is scored at the value picked on the origins before it (2023 at 2022's, 2024 at
  2022–23's, 2025 at 2022–24's). Positive z is better than today.

## 2. Where the bias is

Mean of points scored less projection, and the slope of scored on projected.

| Cell | Rows (player-seasons) | Projected | Scored | Bias ± SE | Slope ± SE |
|---|---|---|---|---|---|
| All | 4,156 (1,025) | 106.5 | 113.6 | **+7.1 ± 2.2** | 0.88 ± 0.04 |
| Before Week 5 | 724 | 107.4 | 114.9 | +7.5 ± 2.7 | 0.77 ± 0.05 |
| Week 8 | 811 | 106.3 | 113.3 | +7.0 ± 2.3 | 0.84 ± 0.05 |
| Week 11 | 842 | 107.6 | 114.0 | +6.4 ± 2.3 | 0.85 ± 0.05 |
| Week 14 | 866 | 106.5 | 113.8 | +7.3 ± 2.2 | 0.93 ± 0.05 |
| Season's end | 913 | 104.9 | 112.1 | +7.2 ± 2.1 | 0.99 ± 0.05 |
| QB | 666 (170) | 137.0 | 149.8 | +12.8 ± 7.6 | 0.83 ± 0.10 |
| RB | 1,102 (264) | 107.6 | 115.8 | +8.2 ± 4.7 | 0.86 ± 0.10 |
| WR | 1,735 (425) | 104.8 | 107.9 | +3.1 ± 3.0 | 0.87 ± 0.06 |
| TE | 653 (166) | 77.8 | 87.8 | +10.0 ± 3.6 | 0.85 ± 0.12 |
| Carryover (veterans) | 3,553 (864) | 107.0 | 114.6 | +7.5 ± 2.4 | 0.88 ± 0.04 |
| Prospect model (young RB/WR/TE) | 603 (161) | 103.3 | 107.7 | +4.4 ± 4.3 | 0.86 ± 0.12 |
| Age next season under 25 | 1,017 (255) | 117.5 | 124.7 | +7.2 ± 4.1 | 0.94 ± 0.10 |
| Age 25–28 | 1,937 (479) | 110.2 | 117.6 | +7.4 ± 3.2 | 0.85 ± 0.06 |
| Age 29+ | 1,202 (291) | 91.3 | 97.7 | +6.4 ± 4.2 | 0.86 ± 0.08 |
| Played under half his team's games | 228 (148) | 81.4 | 73.0 | −8.4 ± 6.5 | 0.85 ± 0.11 |
| Played 50–80% | 708 (373) | 96.5 | 98.6 | +2.1 ± 4.0 | 0.85 ± 0.08 |
| Played 80%+ | 3,220 (867) | 110.5 | 119.7 | +9.3 ± 2.3 | 0.86 ± 0.05 |
| Season's end, under half | 94 | 85.5 | 65.0 | −20.5 ± 7.0 | 0.81 ± 0.16 |
| Season's end, 80%+ | 617 | 111.4 | 125.2 | +13.8 ± 2.5 | 0.95 ± 0.06 |
| Projected starter (at or over replacement) | 757 (248) | 182.1 | 178.8 | −3.3 ± 5.7 | 0.69 ± 0.12 |
| The rest (under replacement) | 3,399 (942) | 89.6 | 99.0 | +9.4 ± 2.3 | 0.93 ± 0.06 |
| Origin 2022 / 2023 / 2024 / 2025 | 263 / 236 / 250 / 276 seasons | | | +0.2 ± 3.9 / +10.8 ± 4.3 / +10.3 ± 4.7 / +7.6 ± 4.2 | 1.00 / 0.85 / 0.72 / 0.91 |

What it says:
- **Decision week:** the level is the same at every week (6.4 to 7.5). The slope is what changes: 0.77 early, 0.99
  at the end. Early projections are too spread out, because four games of points a game are noisy.
- **Position:** WR is lowest (+3.1) and QB highest (+12.8), but no position is 2 SE from pooled.
- **Model path:** carryover +7.5, prospect +4.4. Not different (z 0.6). The prospect model is not the cause.
- **Age:** flat.
- **Games played:** real. At the season's end a player who played under half his team's games is projected 20.5
  points too high and one who played 80%+ is 13.8 too low. The carryover's games coefficient is 2 to 10 points
  for a full season (its fit shrinks it toward 0), far less than this gap.
- **Projected starters:** no level bias. The low reading is in the players under replacement.
- **The fit's one-season lag** (the strict fit can't use the pair that has just completed): refitting with that
  pair moves the season's-end bias from +7.7 to +5.6 and makes the Brier worse (z −1.8). Not the cause.
- **Replacement level** (mean of the last three seasons against next season's): errors of up to 21 points a
  position, both signs by origin. Noise, no bias.

## 3. The derived correction

Form tested: projection′ = max(0, c + (1 − s × share of season left) × (projection − c) + b + d × (played share − 1)).
b is a level, d a games term, s an in-season shrink toward the position's mean projection c.
Picked on the Brier of "worth keeping" (the quantity `p_worth` reads); MAE, the option's error and the best-two
choice are reported beside it.

### 3.1 The level alone (the registered primary)

| Reading | b | Note |
|---|---|---|
| Pooled optimum, 1.25 step | 8.75 | Brier 0.00145 better than today in sample (z 1.3) |
| Bootstrap of the optimum | median 8.75, 68% 5–12.5, 95% 2.5–15 | today's 0 is outside the 95% interval |
| Plateau centre | 8.75 | plateau 2.5–15, 11 of 15 values |
| Walk-forward picks | 5 (2023), 6.25 (2024), 6.25 (2025), 8.75 (for 2026) | |
| Optimum by other objectives | MAE 2.5; squared error 7.5; option error 2.5 | the mean residual is 7.1 |

Curve (Brier less today's, z): 2.5 −0.0007 (2.2); 5 −0.0012 (1.8); 7.5 −0.0014 (1.5); **8.75 −0.0015 (1.3)**;
10 −0.0014 (1.1); 12.5 −0.0012 (0.7); 15 −0.0007 (0.4); 20 +0.0012 (−0.5); 30 +0.0090 (−2.2); −10 +0.0045 (−3.7).
It falls on both sides.

### 3.2 Cells: one level, except projected starters

Level optimum by cell (2.5 step; pooled 10 on that grid), and its distance from the pooled optimum.

| Cell | Rows (player-seasons) | Optimum b | 68% | Less pooled, z |
|---|---|---|---|---|
| Before Week 5 / 8 / 11 / 14 / end | 724 / 811 / 842 / 866 / 913 | 5 / 7.5 / 7.5 / 10 / 10 | about ±4 | −2.2 / −1.7 / −2.1 / 0 / 0 |
| QB / RB / WR / TE | 170 / 264 / 425 / 166 seasons | 22.5 / 10 / 5 / 10 | wide | +0.9 / 0 / −1.3 / 0 |
| Carryover / prospect | 864 / 161 | 10 / 10 | | 0 / 0 |
| Age under 25 / 25–28 / 29+ | 255 / 479 / 291 | 10 / 7.5 / 7.5 | | 0 / −0.6 / −0.3 |
| Played under half / 50–80% / 80%+ | 148 / 373 / 867 | −2.5 / 10 / 10 | | −1.3 / 0 / 0 |
| Season's end, played under half | 94 (thin) | −15 (the grid's edge) | −15 to 0 | −3.1 |
| **Projected starter / the rest** | 248 / 942 | **0 / 12.5** | −5 to 5 / 10 to 15 | **−2.5** / +1.2 |
| Starter, in season / at the end | 229 / 158 | −2.5 / 5 | | −2.9 / −1.0 |

- **Position, model, age: one value.** No cell is 2 SE from pooled.
- **Decision week:** early weeks sit 2.5 to 5 points under the pooled level, over 2 SE by the bootstrap. Tested as
  registered (one level in season, one at the end, walk-forward): against the single level Brier z −0.8, MAE
  z −1.2. No gain, so one level.
- **Played under half, season's end:** differs, but 94 player-seasons is under the minimum cell. It borrows the
  pooled value and is named as thin. It is the games finding of section 2 (see 3.4).
- **Projected starters keep their own value: 0.** 757 rows, 2.5 SE from pooled. This is the cell that matters
  most, because keepers are mostly projected starters.

### 3.3 The form that cell gives: a level under replacement, capped

projection′ = projection if it is at or over replacement, else min(projection + b, replacement). The cap keeps
the order: nobody under replacement passes a projected starter.

| Reading | b | Note |
|---|---|---|
| Pooled optimum, 1.25 step | **12.5** | Brier 0.0020 better than today in sample (z 2.1) |
| Bootstrap of the optimum | median 12.5, 68% 10–17.5, 95% 7.5–22.5 | today's 0 is far outside |
| Plateau centre | 15 | plateau 7.5–22.5, 13 of 21 values: over half the grid, so the pooled optimum is the value |
| Walk-forward picks | 6.25 (2023), 10 (2024), 11.25 (2025), 12.5 (for 2026) | |
| Optimum by other objectives | MAE 3.75; squared error 10; option error 18.75 | |

The grid runs 0 to 25 and the curve falls on both sides (25: z 0.5).

### 3.4 Every form, held out against today

| Form | Derived | Brier z: pooled / 2025 origin / rows at 10–50% | Points MAE z: pooled (2025) | Option error z: pooled (2025) | Best two, points a team-season (z; 2025 z) | With R3's spread on, Brier z |
|---|---|---|---|---|---|---|
| Level (primary) | b 8.75 | +1.7 / +1.8 / +1.7 | +1.0 (−0.3) | +0.4 (+2.1) | −1.0 ± 0.8 (−1.4; −1.1) | +0.4 / +1.1 / +0.6 |
| **Level under replacement, capped** | **b 12.5** | **+2.7 / +1.7 / +2.2** | +0.7 (−1.2) | +2.5 (+2.0) | **+0.8 ± 0.7 (+1.2; −0.6)** | +0.3 / +0.3 / +0.4 |
| Level + games | b 10, d 10 | +1.6 / +1.8 / +1.5 | +1.7 (+0.2) | +0.2 (+2.1) | +1.0 ± 1.2 (+0.8; −0.1) | +0.3 / +1.1 / +0.5 |
| Level + in-season shrink | b 12.5, s 0.5 | +3.2 / +2.1 / +2.7 | +0.1 (−1.4) | +0.9 (−0.8) | +0.5 ± 1.2 (+0.4; −1.9) | +0.2 / +0.2 / +1.1 |
| All three | b 15, d 20, s 0.5 | +3.1 / +1.9 / +2.5 | +0.9 (−0.8) | +0.8 (−1.0) | +1.8 ± 1.3 (+1.4; 0.0) | +0.1 / +0.1 / +1.0 |

Best two: the two keepers the mean verdict picks for each league team, scored on their realised surplus over the
pick. Today's choice realises 24.7 points a team-season; perfect foresight 98.9.

- **The flat level passes its registered sound path, but it is the wrong shape.** It lifts projected starters,
  who are not low, and the best-two choice gets worse (z −1.4). The interaction test already said so.
- **The capped level passes every leg** and is the only form that also improves the option (z +2.5). Paired
  against the flat level: Brier z +1.4, MAE level. Bias after it, held out: +9.5 → +2.3 (QB +9.4, RB +6.3,
  WR −4.0, TE +4.7). Calibration slope of worth on `p_worth` 0.80 → 0.82 (0.93 → 0.95 at the season's end).
- **Games term: not kept, by the registered rule.** Its 95% interval includes 0 on the Brier (68% 0–30) and it
  adds nothing to the Brier (z −0.1). It clearly helps the points error (paired MAE z +3.4; MAE's own optimum is
  d = 60). So it is real, but it belongs in the carryover fit, not in a correction on top. Follow-up below.
- **In-season shrink: real, and the same thing as R3's spread.** s = 0.5 (68% 0.4–0.6, 95% 0.25–0.7), paired
  against the level Brier z +2.2. On the in-season rows the shrink (Brier z +3.1 against today) and R3's spread
  (z +3.1) do the same job; head to head the spread is a little better (z 1.1), and with the spread on the
  shrink adds z +0.2. The shrink also fails the 2025 origin on best two (z −1.9). Not kept: R3's spread covers it.
- **With R3's spread on, every correction adds little** (z +0.1 to +1.1). They pass the bar (z ≥ −1), not more.

Sound path for the derived correction (level under replacement, 12.5), held out:

| Test | Rows | z |
|---|---|---|
| Brier, pooled (origins 2023–25) | 3,078 | +2.7 |
| Brier, 2025 origin (2026 outcomes) | 1,103 | +1.7 |
| Brier, targeted: rows at 10–50% today | | +2.2 |
| Brier by origin 2023 / 2024 / 2025 | | +1.9 / +1.3 / +1.7 |
| Brier, season's end / in season | | +2.4 / +2.7 |
| Points MAE, pooled | 3,078 | +0.7 (−0.21 points) |
| Points MAE, 2025 origin (not a registered leg) | 1,103 | −1.2 |
| Brier by cell: QB / RB / WR / TE | | +1.5 / +1.6 / +1.2 / +1.2 |
| Brier by cell: carryover / prospect | | +2.5 / +1.0 |
| Brier by cell: projected starters / the rest | | +1.3 / +2.7 |
| Brier by cell: played under half | | −0.4 |
| MAE by cell: played under half / 50–80% | | −2.3 / −2.3 (the games finding) |

**Passes** (pooled, latest and targeted all z ≥ −1; MAE pooled z ≥ −1). Not a 2-SE win on the 2025 origin.
Size: Brier 0.0025 lower held out (R3's spread was worth 0.0045 on the in-season rows).

## 4. `POSSIBLE_P` re-derived on the corrected projection

R3's method: cut* = the freed bench spot's worth ÷ the keeper value held, league bench rows 2023–25.

| Projection | cut* on `sd_proj` | 68% (95%) | cut* with R3's spread on | 68% |
|---|---|---|---|---|
| Today's | 0.233 | 0.12–0.36 (0.02–0.51) | 0.229 | 0.12–0.36 |
| **Corrected (level under replacement)** | **0.242** | **0.13–0.38 (0.01–0.52)** | 0.250 | 0.14–0.38 |
| Flat level | 0.261 | 0.15–0.40 | 0.243 | 0.13–0.37 |
| Level + shrink | 0.259 | 0.15–0.38 | 0.270 | 0.17–0.38 |
| All three | 0.277 | 0.15–0.42 | 0.269 | 0.17–0.38 |

**The derived cut is 0.24**, the same value R3 read (0.23). The correction changes who clears the cut, not where
the cut is.

Policy on the league's bench rows, corrected projection, net points a team-season against today's rule
(today's projection, `p_worth` ≥ 0.25, 137 rows held):

| Cut on the corrected chance | Net ± SE | z | 2023 / 2024 / 2025 | 2025 origin z | Changed rows z | Rows changed | Rows held |
|---|---|---|---|---|---|---|---|
| 0.15 | −1.6 ± 3.1 | −0.5 | −4.9 / +11.6 / −11.6 | −2.9 | −0.5 | 132 | 269 |
| 0.20 | −1.1 ± 1.9 | −0.6 | −3.2 / +5.9 / −5.8 | −3.1 | −0.6 | 74 | 211 |
| **0.242, the derived cut** | **−1.1 ± 1.1** | **−1.0** | −1.4 / +2.3 / −4.2 | **−2.3** | −1.0 | 37 | 174 |
| 0.25 (today's cut) | −1.6 ± 0.9 | **−1.8** | −1.5 / +0.8 / −4.0 | −2.2 | −1.8 | 26 | 163 |
| 0.30 | +2.1 ± 1.7 | +1.3 | +0.1 / 0.0 / +6.3 | +1.3 | +1.4 | 11 | 130 |
| 0.35 | +1.6 ± 1.9 | +0.8 | −0.4 / −0.9 / +5.9 | +1.2 | +0.8 | 30 | 107 |
| 0.40 | +1.9 ± 2.4 | +0.8 | +0.3 / −2.0 / +7.2 | +1.3 | +0.8 | 60 | 77 |
| 0.50 | +0.2 ± 3.1 | +0.1 | −1.2 / −6.6 / +8.5 | +1.2 | +0.1 | 98 | 39 |
| With the spread on: 0.25 (cut* there) | −0.7 ± 2.6 | −0.3 | −4.8 / +10.3 / −7.6 | −2.6 | −0.3 | 106 | 243 |
| With the spread on: 0.30 / 0.35 | −0.6 ± 1.2 / +1.7 ± 1.1 | −0.5 / +1.5 | | −1.2 / +1.4 | | 40 / 12 | 175 / 131 |

- **The derived cut does not pass.** Pooled z −1.0, changed rows −1.0, 2025 origin −2.3. R3's 0.23 failed the same
  leg at −1.6; the corrected projection makes it worse, not better.
- **Why:** the correction lifts the chance of bench players under replacement, so more of them clear a cut near
  0.25 (163 held against 137), and in 2025 those extra holds cost more in freed bench spots than they returned.
- **A cut of 0.30 on the corrected chance holds about today's rows (130) and passes every leg** (z +1.3 / +1.3 /
  +1.4). With the spread on as well, 0.35 does (131 rows; z +1.5 / +1.4). Neither is the cost-ratio value, but
  both are inside its 68% interval. As R3 found, each season wants a different cut; the grid cannot pick one.
- The other forms: the flat level's cut (0.26) fails the 2025 origin (z −1.3); level + shrink (0.26) and all
  three (0.28) pass on `sd_proj` (z +0.8 / +0.8 / +0.8 and +1.3 / +1.3 / +1.4) but fail it with the spread on
  (z −2.3, −1.2).
- This season's bench rows (no outcome yet), possible keepers today → corrected at 0.25 → corrected at 0.30:
  before Week 5, 3 → 6 → 4 of 51; Week 8, 12 → 16 → 14 of 56; Week 11, 9 → 12 → 9 of 54; Week 14, 12 → 16 → 11 of 53.

## 5. The switch, and what it needs

- `keepers.DERIVED_KPROJ = False`. On, `keepers.player_value` passes the projection (carryover or prospect)
  through `keepers.kproj(pos, proj, replacement)`: QB/RB/WR/TE under `params["replacement"]` gain
  `KPROJ_REST_B` = 12.5, capped at replacement. So `proj_pts`, `par`, `value`, `margin`, `option`, `p_worth`,
  `keeper_loss` and the stash odds all read the corrected number. K and DEF never move. A projected starter
  never moves, so the keeper verdict for starters is unchanged.
- **Trades needs nothing for this switch.** `trades.py` builds its rows with `keepers.player_value` (line 706)
  and reads `proj_par` and `sd_proj` from them (lines 371, 378), so its option and chance follow the corrected
  projection. R3's gap is unchanged: line 378 computes the chance on `sd_proj` and would need
  `keepers.spread_sd(sd_proj)` to follow `keepers.DERIVED_R3`.
- The Draft board reads `proj_pts` and `par` from the same rows, so players under replacement would move up to
  12.5 points there too (never past replacement).
- **Not proposed for switch-on by itself.** The correction is right on its own objectives (chance, option, best
  two). But "a possible keeper is never a drop" reads `p_worth` at 0.25, and on the corrected chance that rule
  loses 1.6 points a team-season on bench rows (z −1.8; 2025 origin −2.2). The choices for the owner:
  1. switch on with the cut at 0.30 (passes every leg, holds about today's rows; 0.35 if R3's spread is also on);
  2. switch on and keep 0.25, accepting the bench-row result;
  3. leave it off until 2027's outcomes are in.

## 6. What this can't see
- Four origins. The level was +0.2 in the first and +7.6 to +10.8 in the next three; season-to-season movement is
  not in the player-season SEs.
- One league for the best two and the cut: 36 team-seasons; the season's-end best-two reading is 5 changed
  choices.
- The best-two check ignores pick conflicts between two keepers of the same round and scores a kept player's
  surplus even when it is negative.
- The replay's known leaks are Stage 8's (prospect inputs, today's cost rule).
- The under-replacement form was registered after the cell test showed where the level was. It is the cell rule's
  result, not a free choice, but it was not the first registration.

## 7. Follow-ups (to register)
- **The carryover's games term.** A player who missed over half the season is projected 20 points too high at the
  season's end and a full-season player 14 too low; the fit's games coefficient is shrunk to 2–10 points. Refit
  `keepers_fit.fit_carryover` without the shrink on games (or with missed games as their own input), and count
  games to date fairly in season, as the prospect model already does (`keepers.season_games`). Its own job: it
  changes `data/keepers_params.json`. Held out here, a games term on top was worth MAE z +3.4.
- **The in-season mean.** R3's spread fixes the chance only. A shrink of the in-season projection toward the
  position mean (s = 0.5 at the season's start) does the same for the chance and would also move the option;
  it failed the 2025 origin on best two (z −1.9). Re-run with 2027.
- **The cut.** Every calibration of the chance (R3's spread, this correction) moves bench rows over a cut near
  0.25, and each time the 2025 origin loses. A rule that reads the freed spot's worth row by row, instead of one
  cut, is the thing to test.
- **Trades:** `keepers.spread_sd` at line 378 (R3's note).

## 8. Reproduce
```
python scripts/dev/kproj/kproj_prep.py <scratch>                      # about a minute; shared cache only
python scripts/dev/kproj/kproj_score.py register
python scripts/dev/kproj/kproj_score.py score <scratch> <stage8 scratch>   # -> <scratch>/kproj.json
```
Every variant run is in the registry: `level` (primary), `level_fine`, `level_split`, `level_rest`, `level_games`,
`level_shrink`, `level_games_shrink`, `fresh_fit`, `cut_on_corrected_p` (primary of its idea).
