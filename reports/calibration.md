# Calibration: every week of every season, promotion gates, season weights, draft capital

*Built 24 November 2026. Code: `scripts/calibrate.py` (offline, numpy). Raw numbers: `reports/calibration.json`.
Tests: `tests/test_calibrate.py`.*

## Common rules for every number below
- **Fit:** `fit_np` reproduces `matrix.fit` exactly. It is checked against `matrix.Models.predict` on real 2025
  Week 9 rows (largest difference 1e-12) and in the offline tests.
- **Point-in-time:** every week is predicted from a model fitted only on earlier weeks.
- **Rows:** identical in every comparison. Graded rows are those where the player played, the actual is known,
  and Sleeper, our base model or the last-4 average is at 3+ points: 31,872 player-weeks for 2021–2026
  (2026 is Weeks 2–10).
- **Errors:** MAE in fantasy points a game. Gains are paired, with standard errors clustered by team-game.

## Recommendation
1. **Season weights: the one real improvement.** Replace "current season 50% however few games" with a **ramp**.
   - The current season's share is 0.6 × n/(n+10), where n is the number of weeks it has. The rest is split
     over past seasons, decaying 0.7 per season.
   - At Week 4 the current season gets 10%; at Week 10, 27%; at Week 18, 37%.
   - It wins in **every season 2021–2026** on both models we fit:
     - all-factor model: +0.0157 ± 0.0030 pts (z 5.3, 0.32% of MAE);
     - own projection: +0.0181 ± 0.0030 (z 6.1, 0.35%).
   - Choosing the scheme rolling-origin (pick on Y−1, score on Y) also gained every year.
   - It clears 2 SE comfortably but **not the 0.5% floor**. The data-policy change in `CLAUDE.md` is the
     coordinator's call. I'd run it as a challenger, which needs `matrix.SEASON_SHARE_OVERRIDE` to accept a
     function of weeks played.
2. **Promotion gate: keep 2 SE + 0.5% for the champion. The "1-pointers" don't add up.**
   - Rolling-origin over 2022–2026, 1 SE scores +0.0013 ± 0.0028 against 2 SE (0.03%, z 0.5).
   - 1 SE wins one season, loses one, and 40% of what it promotes doesn't help the next season.
   - 1.5 SE is the only gate never worse in any season, but its edge is +0.0018 ± 0.0008 (0.04%).
   - Use 1 SE as the **entry bar for challengers** (the learning loop), not for weight.
3. **Draft capital: no measurable gain** for any position, except a small TE effect. Don't add it to the matrix.
   Test the TE learned prior as a TE challenger.

## 1. All-weeks backtest 2021–2026

### MAE by design (all positions)

| Design | MAE | Bias (actual − proj ± SE) | Rank corr (within week × position) |
|---|---:|---:|---:|
| **Chosen designs** (`design_selection.json`) | **4.956** | +0.13 ± 0.04 | 0.523 |
| Sleeper as is | 4.984 | +0.08 ± 0.04 | 0.521 |
| Own (every factor except Sleeper's) | 5.243 | +0.10 ± 0.05 | 0.464 |
| Last-4 average | 6.277 | +0.77 ± 0.05 | 0.369 |

### Chosen designs vs Sleeper, by season

| Season | Chosen vs Sleeper (pts a game, z) | Own vs Sleeper (z) |
|---|---|---|
| 2021 | +0.094 (5.9) | −0.12 (−2.8) |
| 2022 | +0.024 (2.2) | −0.30 (−8.8) |
| 2023 | −0.030 (−2.8) | −0.38 (−9.9) |
| 2024 | −0.015 (−1.8) | −0.38 (−11.9) |
| 2025 (selection season) | +0.049 (5.3) | −0.17 (−4.5) |
| 2026 Weeks 2–10 | +0.055 (3.2) | −0.17 (−3.1) |

Positive means the design beats Sleeper.

### Where we are systematically off

- **Designs chosen on one season don't always transfer.** The chosen designs lost to Sleeper in 2023 and 2024.
  RB "Sleeper recalibrated" and WR "all factors" were each worse by 0.04–0.05 points in those seasons. WR "all"
  is the biggest winner when it works: +0.19 in 2021, +0.09 in 2025 and 2026.
- **The top of the QB range is over-projected** (raw Sleeper):
  - projected 20–25: actual 0.96 ± 0.45 lower;
  - projected 25+: **−2.87 ± 0.90** (n 162).
- **The top of the TE range is over-projected:**
  - projected 15–20: **−2.28 ± 0.67**;
  - projected 20+: −4.69 ± 1.48 (n 26).
- Both of those are positions that use Sleeper's projection as is. A slope recalibration would shrink the top.
  The meta-test below picked recalibrated QB models when selecting on 2021 and 2022.
- **Low projections:** players projected under 3 average about +0.6 points more than projected (QB +4.1),
  because the distribution is skewed. The **median** is at or below the projection, so for MAE (lineups) that's
  right. For expected-points uses (rest of season, waiver value) the mean is what counts.
- **RB bias:**
  - The chosen RB projection is +0.4 to +0.8 low at every level, by the mean, and +0.81 ± 0.15 in Weeks 5–8.
  - The median is lower than the projection, so MAE doesn't reward fixing it.
- **Defense:** our DEF model beats Sleeper in all six seasons (+0.03 to +0.18). Its mean bias is +0.3 to +0.7,
  meaning it projects too low.
- **Kickers are close to unrankable** for everyone: rank correlation is 0.05–0.17.
- **By week of season:** Weeks 2–4 are hardest (MAE 5.07 against 4.86–5.00 later). The chosen designs match or
  beat Sleeper in every phase.
- **Own projection vs Sleeper:** it trails by 0.12–0.38 points every season, at QB, RB and TE. It is level at WR
  (+0.04 in 2025) and ahead at DEF.

## 2. Promotion-threshold meta-test (rolling origin, target seasons 2022–2026)

### Procedure

For each target season Y:
- **Factor selection,** walk-forward on Y−1, trained only on earlier rows. Start from the recalibrated
  projection: Sleeper's for RB/WR/TE/QB, ours for K/DEF. Each step adds the factor with the largest paired z.
  Each gate cuts that greedy path at the first step that fails z > gate and gain ≥ floor.
- **Design per position:** a fitted model (group or per-position) replaces the raw projection only if it beats
  it on Y−1 by the same gate.
- **Score:** walk-forward on Y.
- **"All-in":** every factor, with ridge λ chosen on Y−1 from {0.3 … 300}, and the lowest-MAE design.
- **"Two seasons":** select on Y−2 and Y−1 pooled.

### Results (MAE pooled 2022–2026, n 26,014)

| Gate | MAE | vs 2 SE (± SE, z) | Seasons better / worse (\|z\|>1) | Promoted | Didn't help on Y | Hurt (z<−1) |
|---|---:|---|---|---:|---:|---:|
| 0 SE, no floor | 4.9075 | −0.0002 ± 0.0042 (0.0) | 1 / 2 | 58 | **34 (59%)** | 18 |
| 0.5 SE | 4.9029 | +0.0043 ± 0.0031 (1.4) | 1 / 1 | 7 | 3 | 1 |
| 1 SE | 4.9059 | +0.0013 ± 0.0028 (0.5) | 1 / 1 | 5 | 2 | 1 |
| 1 SE, no floor | 4.9043 | +0.0030 ± 0.0030 (1.0) | 2 / 1 | 13 | 5 | 3 |
| 1.5 SE | 4.9055 | +0.0018 ± 0.0008 (2.1) | 1 / 0 | 4 | 1 | 1 |
| **2 SE (current)** | 4.9073 | — | — | 2 | 1 | 1 |
| 1 SE, two seasons | 4.9081 | −0.0008 ± 0.0033 | 1 / 3 | 6 | 2 | 1 |
| 2 SE, two seasons | 4.9082 | −0.0009 ± 0.0031 | 1 / 3 | 4 | 2 | 1 |
| All-in, ridge tuned | 4.9122 | −0.0049 ± 0.0047 | 1 / 1 | — | — | — |
| Sleeper as is | 4.9175 | −0.0102 ± 0.0040 (−2.5) | 1 / 4 | — | — | — |

Every gated variant beats raw Sleeper by about 0.01 points (z 1.9–3.1). Between gates, the whole spread is
**0.005 points a game (0.1%)**.

### Season by season

- **0.5 SE:** wins 2022 (+0.040, z 3.2) and loses 2023 (−0.019, z −3.6).
- **1 SE without the floor:** wins 2026 (+0.017, z 1.8) by adding `li`, `implied` and `cold`.
- **2 SE:** the only factor every gate agreed on for 2026 is `vol`, which was then worth +0.058 (z 3.6) on 2026.

### The trade-off

- Lowering the bar adds factors that are each worth 0.01–0.2% on the selection season. Most of them are the same
  game-script information that Sleeper's projection already carries.
- **At 0 SE, 59% of promotions didn't help the next season.** At 1 SE, 40% (2 of 5). At 2 SE, 1 of 2: QB
  `implied` in 2023.
- The gain from the extras is real in some seasons and negative in others, and it nets to about zero.
- Stronger ridge didn't help either. MAE barely moves across λ from 0.3 to 300, because there are tens of
  thousands of rows.

## 3. Season and recency weights (rolling origin, 2021–2026)

### Schemes searched (38, including the default)
- Geometric: current share 0.2–0.8 × decay 0.5/0.7/0.9.
- Ramps (current share grows with weeks played): c × n/(n+k) for k = 3–16.
- Within-season recency half-lives of 4 and 8 weeks.

### Results

Gains are against the default weights (current share 0.50), pooled 2022–2026.

| Scheme | All-factor model | Own projection | Seasons positive (of 6) |
|---|---|---|---|
| **Ramp 0.6 × n/(n+10), decay 0.7** | **+0.0157 ± 0.0030 (z 5.3)** | **+0.0181 ± 0.0030 (z 6.1)** | 6 / 6 |
| Ramp 0.6 × n/(n+16), decay 0.7 | +0.0167 ± 0.0033 | +0.0191 ± 0.0034 | 6 / 4 |
| Ramp 0.4 × n/(n+6) | +0.0160 ± 0.0031 | +0.0186 ± 0.0031 | 6 / 6 |
| Fixed 0.2, decay 0.7 | +0.0137 ± 0.0026 | +0.0163 ± 0.0026 | 6 / 5 |
| Fixed 0.3, decay 0.7 | +0.0099 ± 0.0017 | +0.0125 ± 0.0017 | 6 / 6 |
| Default + recency half-life 8 weeks | +0.0005 ± 0.0007 | +0.0005 ± 0.0007 | — |
| Fixed 0.6 | −0.008 | −0.009 | 0 / 0 |
| Fixed 0.8 | −0.026 | −0.033 | 0 / 0 |

- **Less weight on the current season is better, especially early.** The ramps from k = 6 to 16 form a flat
  plateau, so the recommendation sits in its middle (k = 10).
- Choosing rolling-origin also gains every year: +0.012 to +0.016 on the all-factor model, +0.009 to +0.027 on
  the own projection.
- Within-season recency weighting adds nothing.
- These schemes only change the fitted designs (WR "all", RB recalibrated Sleeper, own). They don't affect the
  raw QB, TE, K and DEF projections.

## 4. Draft capital (nflverse `draft_picks.csv`; only season, round and pick are used)

### Factors

- `capital` = log(260 / overall pick) in a player's first two seasons. Undrafted players and veterans get 0.
- `young`: an indicator for those first two seasons.
- `cap_few`: capital when the player has fewer than 4 games this season.
- A learned variant, `cap_prior` / `prior_few`: average points a game by position × pick band × year (rookie or
  second year). It is learned only from earlier seasons and shrunk toward the position mean.

### Results (gap vs Sleeper; negative means we trail)

| Season · rows | Own | Own + capital | Own + learned prior | All-factor + capital vs all-factor |
|---|---|---|---|---|
| 2025 · all (4,788) | −0.207 | −0.212 | −0.210 | −0.002 (z −0.6) |
| 2025 · first two seasons (1,444) | −0.303 | −0.316 | −0.314 | −0.027 (z −2.9) |
| 2025 · first two seasons, under 4 games (503) | −0.455 | −0.448 | −0.441 | −0.006 |
| 2026 · all (2,468) | −0.206 | −0.206 | −0.208 | −0.002 |
| 2026 · first two seasons (653) | −0.210 | −0.218 | −0.228 | −0.021 (z −1.4) |
| 2026 · first two seasons, under 4 games (398) | −0.187 | −0.167 | −0.192 | −0.008 |

- **Null overall,** including for players with few games, which is where it was supposed to help.
- Sleeper's projection already uses draft capital (ADP, depth charts). Adding it to the all-factor model
  slightly *hurts* young players.
- **The one consistent signal is TEs, with the learned prior:** +0.018 (z 2.9) in 2025 and +0.012 (z 2.5) in
  2026. That is 0.3–0.4% of TE MAE, below the floor, so it belongs in the TE challenger list.

## Reproduce

```
ln -s <main checkout>/.cache .cache
python scripts/calibrate.py backtest      # ~20 s
python scripts/calibrate.py thresholds    # ~7 min
python scripts/calibrate.py weights       # ~4 min
python scripts/calibrate.py draft         # ~25 s (downloads draft_picks.csv once, to .cache/calib_draft_picks.csv)
python scripts/calibrate.py summary       # re-derives the headline tables
python -m unittest tests.test_calibrate   # 12 offline tests (skipped without numpy)
```
