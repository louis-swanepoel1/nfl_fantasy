# Other model types, at full strength (round 2, 3 Dec 2026)

The owner asked: "Check and compare other data science models too. I mentioned actuarial science because they use a lot of data, but it doesn't help we use a model that is not ideal for what we want, because then improving becomes all the more difficult. Any other models which could improve our predictions should be researched."

Code: `scripts/research_models2.py` (offline; scikit-learn 1.9, LightGBM 4.7 and numpy in a private venv; nothing at runtime changed). Numbers: `reports/research_model_types.json`. Round 1: `reports/research_model_structure.md`, `reports/research_median_fit.md`.

## The answer in five lines
1. **No, the linear skeleton is not holding us back.** Used as the main model, every heavier type loses to it: boosted trees −0.4% to −0.9%, neural net −0.9%, forests −0.4% to −2.3%, nearest neighbours −1.3% to −1.8%, Gaussian process −1.3% (all four positions pooled; minus = worse than ours).
2. **The most a change of model type buys is about half a percent.** A plain average of our model with boosted trees, a neural net and a player-effects model gains +0.44% over QB/RB/WR/TE (z 5.6, all six seasons): RB +0.66%, WR +0.46%, TE +0.67%, QB nothing. That is about 0.02 points a player-week.
3. **Part of that half percent is round 1's finding again** (fit the median directly, about +0.3%): three of the four blended models are fitted on the median. The two gains should not be added.
4. **More seasons will not flip it soon.** Trained on 1 to 5 seasons, trees close the gap to ours from −1.2% to −0.6% and then stop closing; ours is still improving too (+0.3% from 3 to 5 seasons).
5. **The error left is mostly luck, then information.** For a player with a steady role, our error is already equal to that of a forecaster who knew his level for the whole season. Knowing his real workload in advance would cut the error 28–32%. Model type is worth 0.5%; role information is worth fifty times that.

## What was tested
Every variant was named in the script before it ran, and every one is reported. Rolling origin 2021–26, identical graded rows, MAE of points, paired SEs clustered by team-game, seasons pooled equally. "+" beats the champion. "Won" is seasons better out of six.

Controls: the champion against itself is exactly 0, and this script's walker reproduces the champion to 14 decimal places. Heavy models are refitted every 4 weeks, not weekly; that alone costs our own model 0.10% (`ridge_4w`), so read the heavy models as about 0.1% better than shown.

Settings were fixed in advance from common practice, or chosen on an inner split of the training rows (`gbm_l1_inner`). Nothing was tuned on test rows.

| Variant | QB | RB | WR | TE | All four | Won |
|---|---|---|---|---|---|---|
| ridge_4w: ours, refitted every 4 weeks (the handicap) | −0.05 (−0.4) | −0.06 (−0.5) | −0.24 (−2.7) | +0.10 (0.6) | — | — |
| **1. Boosted trees as the main model** | | | | | | |
| gbm_l1: median loss, our inputs | −3.03 (−5.2) | −0.41 (−1.1) | −0.55 (−2.2) | +0.06 (0.2) | −0.87 | 0/6 |
| gbm_l1_inner: size chosen on an inner split | −1.06 (−2.7) | −0.28 (−0.8) | −0.29 (−1.3) | +0.17 (0.4) | −0.36 | 0/6 |
| gbm_l1_raw: + 50 to 70 raw fields the linear model does not use | −2.29 (−4.1) | −0.56 (−1.5) | −0.33 (−1.3) | +0.08 (0.2) | −0.68 (−3.7) | 0/6 |
| gbm_l2cal: average loss + our median shift | −9.10 (−9.5) | −5.13 (−8.4) | −4.43 (−10.2) | −4.30 (−5.7) | −5.43 | 0/6 |
| **2. Forests** | | | | | | |
| rf_med: random forest, median of trees | −2.14 (−3.7) | −1.87 (−3.9) | −2.74 (−7.7) | −1.75 (−3.0) | −2.27 | 0/6 |
| et_med: extra trees | +0.11 (0.3) | −0.46 (−1.3) | −0.70 (−2.9) | +0.12 (0.3) | −0.37 | 1/6 |
| **3. Neural net** | | | | | | |
| mlp_l1: 32-16 net, median loss, 5 seeds averaged | −0.38 (−0.9) | −1.07 (−2.9) | −1.16 (−4.1) | −0.44 (−1.1) | −0.89 | 0/6 |
| **4. Neighbours and kernels** | | | | | | |
| knn50: median of the 50 most similar past rows | −1.17 (−2.3) | −2.32 (−5.1) | −1.79 (−5.6) | −1.75 (−3.4) | −1.80 | 0/6 |
| knn50_w: the same, inputs weighted by importance | −1.23 (−2.7) | −1.86 (−4.2) | −1.42 (−5.1) | +0.06 (0.1) | −1.27 | 0/6 |
| gp_res: Gaussian process on our misses | +0.13 (0.5) | −1.87 (−5.3) | −0.83 (−5.0) | −3.13 (−6.0) | −1.26 (−8.5) | 0/6 |
| **5. Mixed effects (player effects)** | | | | | | |
| mix_int: a random intercept per player | −0.03 (−0.5) | 0.00 (0.0) | **+0.13 (3.3)** | −0.07 (−0.9) | +0.04 (1.5) | 4/6 |
| mix_slope: + a random slope on usage | 0.00 (0.0) | −0.04 (−0.5) | **+0.16 (2.8)** | −0.15 (−1.1) | +0.03 (0.8) | 4/6 |
| **6. State-space role tracking, as inputs to ours** | | | | | | |
| kal_add: Kalman levels of target, carry and snap share added | — | −0.15 (−1.1) | +0.03 (0.3) | +0.07 (0.3) | −0.02 (−0.2) | 3/6 |
| kal_swap: the same replacing the 75/25 blend | — | −0.13 (−0.9) | +0.04 (0.4) | +0.02 (0.1) | −0.01 (−0.2) | 3/6 |
| **7. Part swaps** | | | | | | |
| td_part: touchdowns as a separate Poisson part | — | +0.06 (0.3) | −0.08 (−0.8) | −0.72 (−3.5) | −0.15 (−1.7) | 2/6 |
| td_in: the Poisson TD number as one more input | — | −0.04 (−0.6) | −0.02 (−0.7) | +0.06 (0.7) | −0.01 (−0.3) | 2/6 |
| gbparts_in: volume and efficiency by trees, fed to ours | — | −0.14 (−1.7) | −0.12 (−1.9) | −0.19 (−1.3) | −0.14 (−2.9) | 0/6 |
| **8. Sequence model** | | | | | | |
| gbm_lags: trees on our inputs + the last 6 game logs | −2.33 (−4.1) | −0.69 (−1.8) | −0.59 (−2.3) | −0.62 (−1.4) | −0.94 (−5.0) | 0/6 |
| **9. Ensembles** | | | | | | |
| **avg_pre**: plain average of ours, gbm_l1, mlp_l1, mix_slope (named in advance) | −0.11 (−0.5) | **+0.66 (4.0)** | **+0.46 (3.9)** | **+0.67 (3.6)** | **+0.44 (5.6)** | 6/6 |
| **stack_pre**: the same four, weights learned week by week | +0.09 (0.5) | +0.61 (3.2) | +0.47 (4.8) | +0.67 (2.7) | **+0.47 (5.8)** | 6/6 |
| avg_best: ours + the 3 best single challengers (picked on the results) | 0.00 (0.1) | +0.04 (0.8) | +0.17 (4.7) | +0.08 (1.0) | +0.09 (3.8) | 6/6 |
| stack_best: the same, learned weights | −0.03 (−1.3) | −0.02 (−0.4) | +0.19 (3.7) | +0.07 (0.4) | +0.08 (2.2) | 4/6 |

Cells are pooled % of our error, with z in brackets. "All four" for the variants run at six positions is the four-position pooled figure computed for the ensemble stage (no z was kept for those). Season wins are for all four positions together.

Kicker and defense, where it was cheap: gbm_l1 −3.0% / −3.5%, gbm_l1_inner −0.4% / −0.8%, mlp_l1 −0.6% / +0.05%, forests −0.7% to −4.3%, neighbours −1.1% to −1.4%. Nothing gains.

How to read it:
- **Trees want to be small.** The inner split picked the smallest size on offer almost every season (100–200 trees of 7 leaves). Given the choice, the data asks for something close to a straight line.
- **Raw fields and game logs make trees worse, not better** (−0.68% and −0.94%). There are no hidden interactions for them to find at this sample size.
- **gbm_l2cal's −5% is partly my set-up.** Its median shift was fitted on the trees' own training rows, where they fit too well, so the shift is too small. It shows that the average-then-shift recipe does not transfer to trees. It does not show trees are 5% worse.
- **The blend works because the members miss differently**, not because any of them is good. On its own each heavy member loses. By 2026 the learned weights are 40% ours and 40% trees at RB and TE, and 60% player effects and 30% trees at WR. At QB the blend gains nothing.
- **Kalman share tracking is level with the fixed 75/25 blend.** The champion already carries Kalman levels of points and opportunities, so the share filters add nothing new.

### Ranges (quantile trees)
Pinball loss at the 10th, 25th, 75th and 90th percentiles, 2022–26, players who played.

| | QB | RB | WR | TE |
|---|---|---|---|---|
| Quantile trees vs our kind of range table, rebuilt walk-forward | +15.0% (z 9.7) | −0.9% (−2.1) | −0.2% (−0.6) | −0.1% (−0.3) |
| Share of results under the 10th / 90th: trees | 14% / 84% | 13% / 87% | 13% / 88% | 11% / 87% |
| Share under the 10th / 90th: walk-forward table | 10% / 91% | 6% / 89% | 4% / 89% | 4% / 88% |

At RB, WR and TE the simple table is as sharp as quantile trees. The QB result is large, but my rebuilt table is crude there (one ratio table that mixes starters and backups), so treat it as a lead and not a finding. Against the published file the trees score +2.7%, but that comparison is not like for like: the published range includes the chance that a healthy player sits, and these rows all played.

## Learning curve
Both models trained on only the last 1 to 5 seasons (plus the season to date), tested on 2025–26, same rows, both refitted every 4 weeks. MAE, all four positions:

| Seasons of training | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Ours (linear) | 5.082 | 5.047 | 5.038 | 5.032 | 5.022 |
| Boosted trees (gbm_l1) | 5.144 | 5.096 | 5.069 | 5.044 | 5.053 |
| Trees vs ours | −1.2% (z −3.2) | | −0.6% (−1.8) | | −0.6% (−2.1) |

- **Ours is still improving with data**: +0.33% from 3 to 5 seasons (z 4.0). Each added season is worth about 0.15%.
- **Trees improve faster early, then stall**: +0.3% from 3 to 5 seasons (z 2.0), and slightly worse from 4 to 5 (−0.2%, z −1.4).
- By position at 5 seasons: WR level (+0.07%), TE −0.5%, RB −1.1%, QB −1.7%.
- Judgement: the heavy model does not overtake within the next two or three seasons. If it ever does it will be at WR first, the position with the most rows. Worth one re-run each off-season.

## Noise ceiling
Three estimates on graded rows 2021–26. Method in `noise()` in the script.

| | QB | RB | WR | TE |
|---|---|---|---|---|
| Our MAE, steady-role players (10+ games, snap share SD ≤ 0.10) | 8.46 | 5.00 | 5.80 | 4.81 |
| A forecaster who knew his level for the season (median of his other games) | 8.58 | 5.10 | 5.93 | 5.01 |
| Floor for any one number per player-season (uses the game itself) | 7.73 | 4.54 | 5.29 | 4.48 |
| Our MAE, rows with a stat line | — | 4.92 | 4.94 | 4.04 |
| A median model given the game's real carries, targets and snaps | — | 3.56 | 3.71 | 2.75 |

- **For steady roles we are at the ceiling.** We beat the forecaster who knows the season's level by 1–4%, because we also use the matchup and the lines. The absolute floor is 7–9% below us, and that floor cheats (it has seen the game), so the true room is smaller.
- **So for a steady player, roughly 90% or more of our error is week-to-week luck** that no model type removes.
- **Workload is where the room is**: knowing it exactly cuts the error by 28% (RB), 25% (WR) and 32% (TE). Nobody can know it exactly, but each step toward it (role news, expert ranks, injury news) is worth far more than a new model type. The 25–30% left after that is touchdowns and efficiency: luck.

## Where the blend wins and loses
`avg_pre` against ours, pooled 2021–26.

| | RB | WR | TE | QB |
|---|---|---|---|---|
| Projected under 6 | **+1.37% (z 4.7)** | **+0.85% (4.6)** | +0.53% (2.4) | +0.43% (0.9) |
| Projected 6–12 | +0.19% (0.7) | +0.22% (1.2) | +0.79% (2.5) | −0.07% |
| Projected 12–18 | +0.15% (0.5) | −0.08% (−0.3) | +1.10% (1.5) | −0.68% (−2.1) |
| Projected 18+ | +1.52% (1.6) | +1.95% (2.2) | — | +0.21% (0.5) |
| QB change | +1.27% (2.0) | +0.22% (0.5) | +0.51% (0.7) | — |
| Teammate out | +0.62% (1.9) | +0.39% (1.6) | +0.85% (2.3) | — |
| Returner | +0.98% (1.4) | +0.78% (1.8) | +0.55% (0.9) | −0.31% |
| New team | +0.44% (0.6) | −0.05% (−0.1) | +0.31% (0.3) | — |
| No event | +0.60% (2.8) | +0.44% (2.9) | +0.67% (2.8) | −0.12% |

- **Most of the gain is on bench-level players** (projected under 6), who rarely decide a lineup. In the 6–18 range, where start/sit calls are made, RB and WR gain 0.2% or less.
- No event subset loses. Nothing here closes the returner or new-team gaps.
- The best single heavy model (gbm_l1_inner) loses most where it matters: projected 12–18 (QB −2.1%, RB −0.9%, WR −1.0%) and WR on a new team (−2.6%).

## Cost of each promising option

| Option | Gain | Standard-library runtime? | Fit time | Factor table |
|---|---|---|---|---|
| Direct median fit (round 1) | about +0.3% RB/WR/TE | Yes | About 30 ridge passes; daily, cached | Unchanged: every input keeps its points |
| Player effect at WR (mix_int / mix_slope; round 1's eb30) | +0.13% to +0.28% at WR | Yes: a few sums per player | Seconds | One new row: "this player vs our number" |
| Blend with trees and a net (avg_pre) | +0.44% all four | **No.** Trees and a net need numpy or LightGBM to fit; predicting from stored trees in the standard library is possible | Minutes a fit, offline, weekly | **Broken**: 50–75% of the number comes from models with no per-input points |
| Quantile trees for ranges | Level at RB/WR/TE | No | Minutes | Not affected |

## Recommendation

**Measured.** No model type beats the linear final model as the main model. A four-model blend gains +0.44%, mostly on players projected under 6. The linear model is still learning from each added season, and trees are not catching up. For steady-role players we are at the noise ceiling.

**Judgement.** The owner's worry was that a wrong model type makes every later improvement harder. The evidence points the other way: the linear model is the one that keeps improving as inputs and seasons are added, and it is the only one that can show its factors. Keep it.

The plan, in order:
1. **Keep the linear skeleton.** No rebuild.
2. **Run the full check of the direct median fit** already proposed in round 1 (TE, then RB and WR). It captures most of what the blend offers, in the standard library, with the factor table intact.
3. **Queue the WR player effect for a full check.** It has now shown up in two rounds under three forms (eb30 +0.28%, mix_int +0.13%, mix_slope +0.16%; all six seasons each time). It is under the 0.5% floor, so it would go through the sound-and-not-harmful path if at all.
4. **Do not ship the blend.** Half a percent, mostly on bench players, is not worth the factor table and a non-standard-library fit. Re-test it only if step 2 passes: the question then is what the blend adds on top of the median fit. My guess is 0.1–0.2%.
5. **Re-run the learning curve each off-season** (one command, about 6 minutes). If trees reach level with ours at WR with 7 seasons, look again.
6. **Spend research effort on information, not model type.** The workload oracle says where the points are: role news, depth-chart moves, the written-news signals already being collected.

Not recommended: trees, forests, nets, neighbours or a Gaussian process as the main model at any position; raw fields or game logs fed to trees; a separate touchdown part; tree-built volume and efficiency parts; replacing the 75/25 share blend with Kalman share filters.

## Doubts and limits
- **Multiple comparisons.** 23 variants at up to six positions is about 100 cells. Four or five at |z| ≥ 2 are expected by luck. The results I trust are those that repeat: every heavy main model losing at RB and WR, the blend winning at three positions in every season, the WR player effect across two rounds. Single cells such as et_med at QB (+0.11%) or knn50_w at TE (+0.06%) are noise.
- **The blend's members were named in advance, but its size was not predicted.** `avg_best` and `stack_best` were picked on the test rows and are marked so; they are also the weaker pair.
- **The blend was not compared with the direct median fit on the same rows.** Round 1's predictions were not in this worktree's cache, so the overlap in line 3 of the answer is a judgement, not a measurement.
- **These are probes on the last full check's rows**, not full checks: no rebuilt rows, no live replay, no player-season view.
- **No GRU.** torch could not be installed (no wheel reachable), so the sequence family is the flattened-lags form the brief allowed. The neural net is my own numpy code, not a library's.
- **Heavy models were refitted every 4 weeks** against a weekly champion. The measured handicap is 0.10%; no verdict depends on it.
- **Trees were not tuned beyond one inner split** (trees × leaves). A wider search could move them a few tenths; the inner split's preference for the smallest size suggests not upward.
- **The mixed-effects models are two-stage** (our ridge, then player effects on its misses by EM), not one joint fit.
- **The noise ceiling is an estimate.** "Steady role" is my definition (snap share SD ≤ 0.10 over 10+ games); the workload oracle was fitted with later seasons in training, which is fair for an oracle but makes it slightly optimistic.
- **Ranges:** the walk-forward table is my rebuild of our method, not the published numbers; the QB result needs a proper check before anyone acts on it.
