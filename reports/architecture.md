# Faster learning and the model class (Nov 2026)

The owner asked whether the matrix can react within a season instead of waiting a whole season for a promotion, with small adjustments that grow as evidence comes in. He also asked whether we keep improving one model when the architecture itself needs an upgrade. Code: `scripts/online.py` (stdlib, runtime), `scripts/arch_eval.py` (numpy, offline) and `tests/test_online.py`. Numbers: `reports/architecture.json`.

## Bottom line
1. **The biggest gain is the target, not the learning speed.** The ridge predicts the *mean*, but we are scored on MAE, which the median minimises. Fantasy points are skewed: 57–60% of RB/WR/TE results fell *below* our projection. The "own" designs already get a median offset per projection bin. Giving the live designs the same offset (QB, RB, WR and TE) is **+1.43% of MAE pooled 2021–26 (z 11.2), better in 6 of 6 seasons, +0.86% on 2026**. It passes `protocol.adopt` at QB, RB, WR and TE separately. It more than doubles our edge over Sleeper's projection, from +1.05% to +2.45% pooled on these rows. The cost is plain: the mean bias rises from +0.28 to +1.10 points a player. That is deliberate: about 50% of results now fall below the projection, against 54–60% before. Decisions barely move: weekly rank correlation goes from 0.632 to 0.630 for the FLEX pool. The gain is level accuracy, not better start/sit ordering.
2. **Soft challenger weights work as a safety mechanism but have little to learn today.** A weight that grows with evidence never cost more than noise: the worst pooled result is −0.07%. On the raw champion it found the TE calibration gap by itself, blending in the median-calibrated "own" TE model (+0.67%, adopted). Once the median offsets are in, no challenger blend clears the bar (ALL +0.04%, z 1.2). The challengers (form, trend, QB quality, coverage…) carry almost no signal that the champion doesn't already have.
3. **Reacting faster within a season hurts.** A Bayesian update of last season's weights, with a prior strength per factor group (usage vs environment vs Sleeper/our model vs intercept) and forgetting, is **worse** than today's ramp in every variant (ALL −0.12% to −0.22%, z −2.5 to −4.7). The strengths that looked best on earlier seasons don't carry to the next one.
4. **Boosted trees are only a little better.** LAD-boosted residual trees (depth 2, 60 trees) on top of the median-calibrated champion add +0.22% at WR (z 3.1) and +0.28% at TE (z 2.2). That is under the 0.5% floor. At QB they are −0.51%. They stay a challenger.

Every loss and comparison here is against the points actually scored. Sleeper's projection appears only as an input factor and as a benchmark line.

## Research notes

- **Hedge, or the exponentially weighted forecaster** ([Cesa-Bianchi & Lugosi, via Mourtada & Gaïffas 2019](https://arxiv.org/abs/1809.01382)). Each expert's weight is ∝ exp(−η × cumulative loss). Regret against the best expert grows as √(T log N). With a decreasing rate it adapts to easy, stochastic regimes. It works here as a weight over blend levels 0…1 with prior mass on the champion. The catch: weekly loss differences between our variants are mostly noise, so Hedge jumps around unless η is small, and then it learns nothing.
- **Forecast combination** ([50-year review, Wang et al. 2022](https://arxiv.org/abs/2205.04216)). The "combination puzzle": estimated weights often lose to simple averages because of estimation noise. Time-varying weights pay off only under real instability ([Diebold & Pauly 1987](https://ideas.repec.org/p/mse/cesdoc/16036r.html) and the papers that followed). This is why our soft weights are shrunk toward the champion.
- **Stacking** ([Yao, Vehtari, Simpson & Gelman 2018](https://arxiv.org/abs/1704.02030)). Combine models by weights fitted on out-of-sample predictions rather than by posterior model probability. That is the right tool when no candidate is the true model, which is our case. Our soft weights are stacking on walk-forward predictions with a ridge prior centred on 0.
- **Recursive least squares with a forgetting factor = Kalman filter on the weights** ([Lai & Bernstein 2024](https://arxiv.org/abs/2404.10914); [MathWorks online estimation](https://www.mathworks.com/help/ident/ug/algorithms-for-online-estimation.html)). The weights follow a random walk. λ < 1 (typically 0.98–0.995) forgets old data so the weights can track drift. A conjugate Bayesian ridge with a prior centred on last week's weights is the same update. Prototype b is that update, with a prior strength per factor group.
- **Dynamic models in the NFL** ([Glickman & Stern 1998](https://data.zhenzhi.com/details/1/910771823); [Lopez, Matthews & Baumer 2018](https://arxiv.org/abs/1701.05976)). Team strength follows an AR(1) state-space model with week-to-week and season-to-season variance. It beat the betting line on a small test set. NFL weekly outcomes are very noisy relative to the signal, so the learned process noise is small: the weights should move slowly.
- **Partial pooling and empirical Bayes** ([Efron & Morris 1975](https://www.medicine.mcgill.ca/epidemiology/hanley/bios602/MultilevelData/EfronMorrisJASA1975.pdf); [Brown 2008, in-season batting averages](https://arxiv.org/abs/0803.3697)). Shrink each estimate toward the group mean by a factor estimated from all of them. Brown's in-season field test is the closest analogue to our weekly problem. The weight of a new factor can be shrunk the same way: it grows with evidence rather than flipping from 0 to 1.
- **Practitioners** ([Fantasy Football Analytics, robust average](https://www.r-bloggers.com/2017/03/who-has-the-best-fantasy-football-projections-2017-update/); [FantasyPros accuracy method](https://fantasypros.com/about/faq/football-inseason-accuracy-methodology)). Aggregating sources beats single sources. Accuracy is scored against actual points. A third to a half of the variance in points is unexplained, which is the noise floor.
- **Model class** ([Grinsztajn et al. 2022](https://arxiv.org/abs/2207.08815); [Friedman 2001, LAD-TreeBoost](https://projecteuclid.org/journals/annals-of-statistics/volume-29/issue-5/Greedy-function-approximation-A-gradient-boosting-machine/10.1214/aos/1013203451.full)). Boosted trees lead on medium tabular data (~10k rows) and handle irregular, interacting effects. LAD boosting fits the conditional median directly. Small trees export as JSON and evaluate in a few lines of stdlib Python (`online.eval_trees`).

## Setup
- **Rows:** packed 2020–25 plus the 2026 cache, Weeks 2–11. Graded rows are played, actual known, and someone projected 3+ (`calibrate.Data.graded`). Every comparison is paired on identical rows and clustered by team-game.
- **Champion:** the live design per position (QB all, RB helped, WR all, TE split, K all, DEF own), with each season's own "helped" factors (rolling). This matches `select_design.challenger_evidence`. It is the live design applied to every season, so its edge over Sleeper (+1.05%) is above the protocol's +0.6%, which uses each season's own design. That doesn't matter for these comparisons, because each change is measured against the same champion.
- **Rolling origin:** each season is predicted week by week. Every tuned setting for season Y (prior strength N0, forgetting ρ, carry across seasons, Hedge rate η, group strengths) is chosen only on the seasons before it (`protocol.selection_seasons`, equal weights). 2021 tunes on the 2020 warm-up, except prototype b, which has no 2020 prior and uses a pre-declared 1000 for everything.
- **Bar:** `protocol.adopt`: pooled > 2 SE and ≥ 0.5%, wins or ties in ≥ 4 of 6 seasons, not worse on 2026. Gains are % of MAE (+ means better than the champion).

## a. Soft challenger weights (`online.py`)
value = champion + Σ α_c (challenger_c − champion). α is the posterior mean of a regression of the champion's walk-forward residual (actual − champion) on the challenger's difference. The prior is centred on 0 and worth N0 player-weeks. Evidence fades by ρ a week, and the off-season counts as 4 weeks. α is clipped to non-negative with Σα ≤ 1, so the result is a convex blend that is exactly the champion until evidence exists. Grid: N0 ∈ {30 … 10000}, ρ ∈ {1, .98, .95, .9, .8}, carry ∈ {yes, no}. Hedge over α ∈ {0, .1, …, 1} with half the prior mass on 0 was also run for the champion's own +group challengers.

Joint blend of every challenger, against the live (raw) champion:

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Pooled (z) | Wins/ties | Adopt |
|---|---|---|---|---|---|---|---|---|---|
| QB | +0.36 | -0.23 | -0.07 | +0.08 | +0.39 | -0.30 | +0.05% (0.46) | 6/6 | no |
| RB | +0.10 | +0.00 | +0.08 | -0.06 | +0.08 | +0.26 | +0.08% (1.8) | 5/6 | no |
| WR | +0.19 | -0.01 | -0.07 | -0.03 | +0.11 | +0.04 | +0.04% (2.76) | 5/6 | no |
| TE | +1.21 | +0.89 | +0.17 | +0.60 | +0.59 | +0.52 | +0.67% (6.93) | 6/6 | **yes** |
| K | -0.23 | +0.12 | +0.02 | +0.32 | -0.27 | +0.00 | +0.00% (-0.03) | 6/6 | no |
| DEF | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00% (0.0) | 6/6 | no |
| ALL | +0.28 | +0.08 | +0.00 | +0.09 | +0.18 | +0.10 | +0.12% (5.38) | 6/6 | no |

The TE pass is the "own" TE model's median calibration leaking in through the blend. A constant −1 point shift alone takes TE MAE from 3.853 to 3.749. On the median-calibrated champion (`--median`) nothing passes:

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Pooled (z) | Wins/ties | Adopt |
|---|---|---|---|---|---|---|---|---|---|
| QB | +0.21 | -0.04 | -0.17 | +0.33 | +0.20 | -0.59 | -0.01% (-0.06) | 5/6 | no |
| RB | +0.04 | -0.02 | +0.00 | +0.07 | +0.12 | +0.05 | +0.05% (0.88) | 6/6 | no |
| WR | +0.21 | -0.15 | -0.02 | +0.01 | +0.05 | +0.10 | +0.03% (0.8) | 5/6 | no |
| TE | +0.59 | -0.29 | -0.17 | +0.10 | +0.21 | -0.22 | +0.04% (0.36) | 6/6 | no |
| K | -0.01 | +0.01 | +0.10 | +0.05 | -0.38 | -0.04 | -0.05% (-0.57) | 4/6 | no |
| DEF | +0.37 | -0.12 | +0.16 | +0.30 | +0.17 | +0.24 | +0.19% (1.2) | 6/6 | no |
| ALL | +0.22 | -0.11 | -0.03 | +0.11 | +0.09 | -0.05 | +0.04% (1.23) | 5/6 | no |

Single challengers (median baseline) range from −0.07% (QB contender) to +0.19% (DEF elim_late, z 1.2) and +0.12% (WR own_split, z 2.9). Hedge was never better than the Bayesian weight (best +0.03%). **Weight paths, 2026 Weeks 2–11** (median baseline; setting chosen on 2021–25):
- WR all+form: 0.35 0.35 0.34 0.34 0.33 0.34 0.35 0.35 0.35 0.37
- WR all+trend: 0.00 0.00 0.00 0.00 0.03 0.23 0.56 0.54 0.23 0.18
- WR all+qb_quality: 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.21
- WR all+coverage: 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00
- TE split+form: 0.37 0.74 0.35 0.00 0.00 0.00 0.99 0.00 0.14 0.00

Coverage never earns weight. QB quality earns some only in Week 11. Form sits at about 0.35, but its difference from the champion is tiny, so the effect is under 0.01 points. The weights are noisy where the signal is: TE form jumps between 0 and 1. This is the forecast-combination puzzle in small: estimated weights add variance about as fast as they add signal.

## b. Split weights and adapting within a season
Prior = the champion fitted on earlier seasons. Each week the current season's earlier rows update it: (Z'Z + Λ) β = Z'y + Λ β_prior. Λ is the prior strength in player-weeks for the intercept, the anchors (Sleeper, our K/DEF model, qb_own), usage factors and environment factors, with optional forgetting (ρ 0.85). That gives 2,592 combinations, tuned per position on the seasons before each target.

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Pooled (z) | Wins/ties | Adopt |
|---|---|---|---|---|---|---|---|---|---|
| QB | -0.96 | +0.14 | -0.76 | +0.20 | -0.27 | +0.04 | -0.28% (-1.41) | 4/6 | no |
| RB | +0.16 | -0.65 | -0.02 | -0.12 | +0.28 | -0.14 | -0.08% (-0.9) | 5/6 | no |
| WR | -0.14 | +0.35 | -0.44 | -0.13 | -0.37 | +0.24 | -0.08% (-1.14) | 3/6 | no |
| TE | +0.35 | -0.25 | -0.39 | -0.60 | -0.53 | -0.34 | -0.29% (-2.49) | 2/6 | no |
| K | -0.18 | +0.28 | +0.01 | +0.02 | +0.06 | +0.05 | +0.04% (0.32) | 6/6 | no |
| DEF | -0.05 | +0.19 | -0.16 | +0.24 | +0.14 | +0.03 | +0.06% (0.44) | 5/6 | no |
| ALL | -0.13 | +0.00 | -0.34 | -0.09 | -0.16 | +0.02 | -0.12% (-2.46) | 4/6 | no |

| Variant | ALL pooled (z) | Wins/ties |
|---|---|---|
| split (a prior strength per group + forgetting) | -0.12% (-2.46) | 4/6 |
| equal (one prior strength for all) | -0.22% (-4.74) | 1/6 |
| level only (intercept adapts) | -0.17% (-3.33) | 2/6 |
| usage fast (usage + intercept adapt) | -0.19% (-4.02) | 2/6 |

Reacting faster helps in some seasons and hurts in others (TE 2021 +1.3% with intercept-only, 2025 −1.05%), and nothing predicts which. Today's ramp, with the current season's share at 0.6·n/(n+10) inside one ridge, is better than any tuned split. The earlier recency test (half-life 4 or 8 weeks: +0.0005 ± 0.0007, `reports/calibration.md`) agrees.

## c. Model class
**Median, not mean** (matrix's own offsets on the live designs; `arch_eval.py median`). These are in-sample training rows of this season and last, per position and projection bin, exactly `Models.offsets`:

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Pooled (z) | Wins/ties | Adopt |
|---|---|---|---|---|---|---|---|---|---|
| QB | +0.65 | -0.06 | +0.32 | +1.78 | +0.88 | +0.15 | +0.63% (2.7) | 6/6 | **yes** |
| RB | +2.24 | +2.83 | +1.77 | +0.42 | +0.66 | +0.86 | +1.45% (5.26) | 6/6 | **yes** |
| WR | +2.36 | +2.50 | +2.49 | +1.97 | +1.61 | +0.04 | +1.83% (7.16) | 6/6 | **yes** |
| TE | +2.67 | +2.90 | +0.86 | +2.62 | +2.69 | +4.57 | +2.76% (6.88) | 6/6 | **yes** |
| K | +0.79 | -0.29 | +0.20 | +0.42 | -0.26 | +0.02 | +0.15% (0.7) | 6/6 | no |
| DEF | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00% (0.0) | 6/6 | no |
| ALL | +1.82 | +1.89 | +1.42 | +1.43 | +1.17 | +0.86 | +1.43% (11.21) | 6/6 | **yes** |

With the QB backup hook also applied to QB "all", QB is +0.00% (z −0.01). Keep the hook on own designs only. Mean bias (actual − projection) and the share of results below the projection, 2021–26:

| | QB | RB | WR | TE |
|---|---|---|---|---|
| Champion: mean bias / share below | +0.11 / 53.6% | +0.42 / 57.4% | +0.23 / 58.1% | +0.04 / 60.1% |
| + median offsets | +0.49 / 51.3% | +1.34 / 50.0% | +1.45 / 49.3% | +0.94 / 51.1% |
| Sleeper (benchmark) | −0.27 / 53.1% | +0.55 / 53.5% | +0.14 / 56.1% | −0.14 / 59.0% |

**LAD boosted residual trees** (`arch_eval.fit_gbm`; Friedman's LAD-TreeBoost; depth 2, 60 trees, rate 0.1, min leaf 200, or 60 for QB). Refitted every week on the champion's walk-forward residuals of all earlier weeks, rows weighted by the data policy. Features: the group's factors, every challenger factor, the champion's value and position. Against the median-calibrated champion:

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Pooled | Adopt |
|---|---|---|---|---|---|---|---|---|
| QB | −1.27 | −1.57 | −0.72 | +0.26 | −0.36 | +0.56 | −0.51% (−1.7) | no |
| RB | −0.11 | +0.32 | +0.16 | +0.17 | −0.22 | +0.33 | +0.10% (1.1) | no |
| WR | +0.50 | +0.35 | −0.01 | +0.12 | +0.07 | +0.27 | +0.22% (3.1) | no: under 0.5% |
| TE | +0.06 | +0.36 | +0.63 | +0.39 | −0.01 | +0.25 | +0.28% (2.2) | no: under 0.5% |

Against the raw champion, the trees score +1.61% ALL. Most of that (+1.42%) is the same median shift: an out-of-sample median offset alone gives +1.42%. On K and DEF, trees and calibration both lose (−0.2% to −0.8%). The trees evaluate in the stdlib (`online.eval_trees`; the latest fit is in `reports/architecture_trees.json`). Fitting them needs numpy offline every week, and that cost isn't worth +0.2%.

## The stack, step by step (2021–26, same rows)
| Step | MAE QB / RB / WR / TE / ALL | vs champion | vs Sleeper (benchmark) | FLEX rank corr |
|---|---|---|---|---|
| 0 champion (live) | 7.884 / 4.7601 / 4.9065 / 3.8533 / 4.8848 | +0.00% (z 0.0) | +1.05% (z 6.56) | 0.6317 |
| 1 + median offsets (QB/RB/WR/TE) | 7.8308 / 4.6877 / 4.8105 / 3.7518 / 4.8132 | +1.42% (z 11.27) | +2.45% (z 12.3) | 0.6304 |
| 2 + soft challenger blend (none) | 7.8308 / 4.6877 / 4.8105 / 3.7518 / 4.8132 | +1.42% (z 11.27) | +2.45% (z 12.3) | 0.6304 |
| 3 + LAD boosted residual trees (RB/WR/TE/QB) | 7.8763 / 4.6836 / 4.8 / 3.7415 / 4.8112 | +1.48% (z 10.57) | +2.51% (z 12.06) | 0.6327 |

## Recommendation, in order
1. **Adopt the median offsets on the live designs at QB, RB, WR and TE** (hook 1). This one switch is worth +1.4%, passes every gate at every one of those positions, and is cheap: it is existing `Models.offsets` code with no new parameters. Before it ships, refit the floor/ceiling quantiles and change the scorecard's bias warning, because the mean bias rises by design. If the owner would rather keep unbiased means for team totals, keep the mean for `sim.py` and show the median as "our number". MAE is the agreed target.
2. **Replace all-or-nothing promotion with soft weights in the weekly loop, but show them for now** (hook 2, `online.enabled = []`). The weights are safe, update every week and fall back to the champion. Today they find nothing worth applying. A position gets weight only once its own rolling-origin verdict passes, re-run by `arch_eval.py soft --median`. Complexity: about 150 lines of stdlib and sufficient statistics per week.
3. **Don't speed up within-season adaptation.** Keep the ramp. Split ramps, group strengths, intercept-only updates and forgetting are all worse.
4. **Keep boosted trees as a challenger.** They are a little better at WR/TE (+0.2–0.3%) but under the floor, worse at QB, and they need an offline numpy refit every week.
5. The owner's instinct that we "hammer away at one model" is right in one place: the loss/target mismatch was worth more than every factor and challenger tried this season combined. Look next at the K and DEF scoring targets, and at the QB backup level, the same way.

## Hooks (for the chief of staff: these files are not mine to edit)

### 1. Median offsets on every fitted design (QB, RB, WR, TE)
`matrix.py`
```python
CALIBRATE_OWN = True
CALIBRATE_POS = ("QB", "RB", "WR", "TE")   # NEW: also median-calibrate the non-own designs here (reports/architecture.md)
```
In `Models.predict`, replace
```python
        if CALIBRATE_OWN and design.split("+")[0] in ("own", "own_split"):
```
with
```python
        own = design.split("+")[0] in ("own", "own_split")
        if CALIBRATE_OWN and (own or r["pos"] in CALIBRATE_POS):
```
and gate the QB backup hook inside that block on `own` (`if r["pos"] == "QB" and own:`). The backup hook on "all" was tested: it loses at QB (+0.00% pooled, 2022–24 worse).

`calibrate.py`, in `design_fn.fn(pos)`, return `calib or pos in M.CALIBRATE_POS` as the fourth element. In `walk`, apply the QB hook only when the design is own: pass a fifth element `own` and test `sp[4]`. `tests/test_calibrate.py` parity then covers the new path.

`challengers.records_key`: add `M.CALIBRATE_POS` to the hashed list.

`scripts/sim.py` / `sim_fit.py`: refit the actual ÷ projection quantiles, because the projection level moves to the median. `stats.scorecard`: bias by position will read about +1 point by design. Judge the level by the share of actuals under the projection (about 50%), or report median bias, so the 2-SE warning doesn't fire on a deliberate median.

### 2. Soft challenger weights (weekly)
`challengers.py`, in `main()` after `recs = walk(...)`:
```python
import online
alphas = online.weekly_alphas(recs, season, next_week,
                              {p: [c["id"] for c in reg[p]["challengers"]] for p in reg})
log_entry["soft_alphas"] = alphas          # shown on the Wrap tab beside watch/promote
```
`matrix.live` (or `Models.predict` for the champion):
```python
v = online.blend(champ_value, {cid: models.predict(r, d)[0] for cid, d in ch_designs[pos]}, alphas[pos])
```
Settings per position come from `reports/architecture.json` → `online.settings`, with `online.DEFAULT` as the fallback. With no graded week, every alpha is 0 (the champion as is). The hard promotion rule stays as it is. A soft weight is the in-between, and only where `online.enabled` lists the position.

### 3. Boosted residual trees (only if adopted; see the verdict)
`online.eval_trees(model, {**factors, "champion": value, "pos_code": POSITIONS.index(pos)})` is added to the value. The models live in `reports/architecture_trees.json`. They are refitted offline with `python scripts/arch_eval.py final` (numpy), so CI never fits them.

## Reproduce
```
python scripts/arch_eval.py walk            # walk-forward predictions, cached (~2 min)
python scripts/arch_eval.py soft [--median] # a (~1-3 min)
python scripts/arch_eval.py split           # b (~3 min)
python scripts/arch_eval.py median          # c, median offsets (~3 min)
python scripts/arch_eval.py trees           # c, boosted trees (~2 min)
python scripts/arch_eval.py final           # the stack step by step, online settings, tree export (~4 min)
python -m unittest tests.test_online -v
```
