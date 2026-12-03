# Is our model the right type? (3 Dec 2026)

The owner asked: "Are we using the best skeleton/model type? I'm thinking like actuarial science. There must be models in math best suited for what we're doing, although I expect a combination of models for different parts and a final model to be the ideal setup."

Code: `scripts/research_structure.py` (offline, numpy; nothing at runtime changed). Numbers: `reports/research_model_structure.json`. Earlier work this builds on: `reports/architecture.md` (Nov: median target, boosted trees, faster learning), `reports/research_rb_2026_12.md` (two-stage RB model), `reports/research_ranges.md` (quantiles for ranges).

## The answer in five lines
1. **We already have the setup you describe**: separate models for the parts (volume and role, efficiency, QB components, kicker tries, chance of playing, return curves, ranges, teammate correlation) and one final model per position that weighs them.
2. **The skeleton is close to its ceiling.** Of 19 named variants from 8 model families, the textbook actuarial ones (frequency × severity, Tweedie/log-link, hurdle, splines) are level or worse: −0.1% to −1.8%.
3. **One swap shows a real, small gain: fit the median directly** instead of fitting the average and shifting it. RB +0.39%, WR +0.24%, TE +0.67% (TE: z 2.5, better in all six seasons). QB is worse (−0.24%), K level.
4. **A final blend of our model, the direct-median fit and small trees** reaches +0.27% over all four positions (z 4.6, every season); TE +0.54%. That is about 0.013 points a player-week: real, but a tenth of what the expert ranks gave.
5. **So model type is not where the points are.** The gaps left are information (role news), not mathematics. The actuarial toolkit earns its place in the decision layer (ranges, absences, odds), and most of it is already there.

These are quick probes on the last full check's rows, not full checks. Nothing here is proposed for adoption yet.

## Today's skeleton

| Part | What it predicts | Model type | Loss / how fitted | Structural assumptions |
|---|---|---|---|---|
| Volume and role inputs (`own_model.add_fields`, `team_context`) | Each player's share of team targets and carries × team volume × his points per target and carry | Hand-built products of shrunk rates, renormalised over the teammates expected to play | No loss: rates with a fixed prior (3 games of the position's average, last season at half weight) | Opportunity × efficiency, multiplicative. Shares add to one within a team. Fixed shrinkage, the same for every player. |
| Trend inputs | Role level drifting over time | Local-level Kalman filters on points and opportunities, step-up triggers | Fixed variance ratios | A role is a slowly moving level plus noise. |
| QB (`qb_proj`) | Dropbacks, sacks, attempts, yards, TDs, INTs, rushing, each scored | A components model: team-volume regression × his shrunk rates × opponent rates | Squared error per component | Multiplicative chain; a backup gets a learned share of a full game. |
| Kicker (`add_k`) | Expected points a field-goal try | Logistic make-curve by distance + shrunk kicker skill × team distance mix | Logistic likelihood | Tries are independent; distance drives the make chance. |
| **Final model per position** (`own_model.fit`) | Points if he plays | **Ridge regression** (a straight-line weighted sum, weights pulled toward zero) on about 65 standardised inputs at RB/WR, 50 at TE, 13 at QB, 7 at K, 4 at DEF | Squared error (fits the average), seasons weighted by the data policy | **Linear and additive**: each input adds points regardless of the others (a few hand-made products aside). One set of weights per position. No player-specific effect. |
| Median shift (`calib_fit`, "interp") | The typical (median) result from the average | A monotone curve through eight projection bins, from this season and last | Median of the misses per bin | The shift depends only on the size of the projection, not on who or why. K has none. |
| QB-change layer | Receivers after a QB downgrade | A multiplier | Fitted separately | Multiplicative on the final number. |
| Chance of playing | Plays this week or not | Learned table from injury reports, practice and depth charts, plus a small "healthy scratch" rate | Frequencies | Value = chance × value if he plays (a hurdle, done outside the points model). |
| Absences (`returns.py`) | Chance he is back by his team's j-th game | A table by status, games missed, position and body part, each cell shrunk to its parent | Frequencies with shrinkage | This is a discrete-time survival curve with credibility shrinkage. |
| Later weeks (`delivery.py`, `later_weeks.py`) | Share of the published number he goes on to score | One pooled factor by horizon | Ratio of sums | A flat haircut on the mean. |
| Ranges (`sim.py`, `published_range`) | Floor and ceiling | Empirical distribution of actual ÷ projection, by position and projection level (100 quantiles) | Empirical quantiles | The spread depends on position and level only; the zero for not playing is separate. |
| Matchup odds (`sim.simulate_matchup`) | Win chance | Each player drawn from his own distribution, tied together by a **Gaussian copula** with learned same-game correlations | Correlations from normal scores | Teammates are **not** independent here. Games are independent of each other. |
| League odds (`league_sim.py`) | Playoff, title, last place | Team total drawn as a normal (mean, variance, same-game covariance) + one season-long strength offset per team (SD 48 points) | Variance chosen on past league seasons | Normal team totals; a shared random team effect. |

Two honest notes. First, the final model fits the average and then corrects to the median; that two-step is the one place where the loss we fit is not the loss we are graded on. Second, the weekly number treats teammates as independent in the fit (errors are clustered only when we test), while the sims do model them together.

Checks on the champion (graded rows 2021–26): about half of results fall under our number at every position (49.9–51.9%); misses are skewed right (RB/WR/TE skew 1.2–1.3: a few big games); the errors of a QB and his WR correlate 0.24, QB–TE 0.20, WR–WR about 0, the same as the sim's stored values (0.25, 0.23, 0.00).

## Survey of model families

| Family | Which part of our problem it fits | What it would replace | Verdict |
|---|---|---|---|
| **Frequency × severity** (compound models: claims count × claim size) | Points = opportunities × points per opportunity | The final model | **Already inside, as inputs.** As the model itself it is clearly worse (−0.6% to −1.8%): multiplying two noisy predictions multiplies their errors, and per-touch efficiency barely persists. Actuaries use it because exposure is known and claims are counted; our "exposure" (role) is itself the hard part. |
| **Credibility (Bühlmann–Straub)** | How much to trust a player's own games against the position's average | The fixed "3 games of prior" | **Already our form.** The data imply 1.4–2.8 games within a season; ours is 3 with last season mixed in, and the final model re-weights it anyway. A per-player credibility effect on our misses finds almost nothing left (SD 0.0–0.3 points). |
| **Hurdle / zero-inflated** | Duds: 15% of WR and 23% of TE results are zero or less | The final model | Level (+0.03% to +0.08%). The big zero (not playing) is already a separate model. The RB version in December was −2.5%. |
| **Tweedie / log-link GLM** (the insurance pricing standard) | Skewed, never-negative totals with multiplicative effects | The ridge | **Worse** (−0.7% to −1.7% at RB/WR/TE). Our inputs are already in points; forcing them to multiply over-reacts at the top. Its fame comes from pricing many small risks on squared error, a different target from a median. |
| **GAMs / monotone splines** | Curved effects (diminishing returns) | Straight lines | Worse (−0.1% to −0.5%). The inputs were built to be straight-line in points; curves add noise. Hype for this data size. |
| **Quantile regression** | The median directly; floors and ceilings | Average-then-shift; range tables | **Best measured swap** for the median (+0.2% to +0.7% RB/WR/TE). For ranges it was tested in `research_ranges.md`: +0.12% on top of today's method, not worth it. |
| **Gradient-boosted trees (median loss)** | Interactions and thresholds nobody hand-built | The ridge, or a layer on top | Small: TE +0.38% (z 3.1), WR +0.09%, RB 0, QB −1.4%. Same as November's finding. Trees win public competitions on hundreds of thousands of rows; we have 9–15 thousand a position and the signal is weak. They also break the per-input factor table. |
| **Hierarchical / empirical-Bayes player effects** | "This player keeps beating our number" | Nothing; an add-on | Heavy shrinkage (30 games) gains +0.28% at WR (z 3.0, all six seasons); light shrinkage (10) is worse everywhere. One to watch at WR, nothing elsewhere. |
| **State-space / Kalman** | Drifting roles | The trend inputs | **Already inside** (adopted 27 Nov). Faster adaptation of the weights themselves was worse in every form (`architecture.md`). |
| **Survival models** | Time until a hurt player returns | The return tables | **Already our form** (a discrete survival curve with shrinkage, adopted on points at z 11.5). A smooth parametric curve would only smooth cells we already shrink. |
| **Copulas / shared team factors** | Teammates rising and falling together in the sims | Nothing | **Already inside** the matchup sim (Gaussian copula) and the league sim (covariance + a team random effect). Measured again here: the stored correlations still match. A possible refinement is tail dependence (shootouts), unmeasured. |
| **Stacking / blending as the final model** | Combining models that err differently | Champion-only | Works only when the members differ usefully: champion + direct median + trees +0.27% (z 4.6). Blends with the worse families give 0. The literature's "simple averages are hard to beat" holds: the equal-weight average of everything is +0.16%. |
| Neural nets / deep learning | — | — | Not tested and not recommended: too few rows, no explanation, no stdlib runtime. Hype for this problem. |

On evidence from outside: the public record I know agrees with these results. Simple shrinkage systems are very hard to beat in player projection (baseball's Marcel is the classic case); consensus rankings beat most single experts (FantasyPros' accuracy studies); the big forecasting competitions were won by combinations rather than a single clever model; boosted trees lead on large tabular data. None of that predicts a large gain from changing model type at our sample size, and we measured none.

## Probe results

Rolling origin 2021–26, each week fitted only on earlier weeks, identical graded rows, paired SEs clustered by team-game, seasons pooled equally. "+" means the variant beats the champion. "Won" is seasons better out of six. The no-change control is exactly 0, a second champion walk is identical, and this script's own walker reproduces the champion to 14 decimal places. Champion error (MAE): QB 7.91, RB 4.74, WR 4.80, TE 3.75, K 3.71, DEF 4.91.

| Variant (named before running) | Position | Pooled % | z | Won |
|---|---|---|---|---|
| **lad**: direct median fit, same inputs, no shift after | QB | −0.24 | −1.1 | 2/6 |
| | RB | +0.39 | 1.8 | 5/6 |
| | WR | +0.24 | 1.8 | 4/6 |
| | TE | **+0.67** | 2.5 | 6/6 |
| | K / DEF | 0.00 / +0.16 | 0.0 / 1.0 | 3/6, 4/6 |
| | all six | +0.23 | 2.7 | 6/6 |
| lad_cal: the same + our median shift | QB / RB / WR / TE | −0.55 / +0.45 / +0.18 / +0.47 | −2.5 / 2.1 / 1.4 / 1.7 | 0, 5, 3, 6 |
| lad_5it: stopped after 5 passes (what a build could afford) | QB / RB / WR / TE | −0.03 / +0.23 / −0.08 / +0.51 | −0.2 / 1.2 / −0.6 / 2.2 | 3, 3, 3, 6 |
| tweedie15: log-link GLM, power 1.5 | QB / RB / WR / TE | −0.36 / −1.62 / −0.76 / −1.72 | −1.9 / −5.3 / −4.1 / −4.2 | 2, 0, 1, 0 |
| poisson: log-link GLM, power 1 | QB / RB / WR / TE | +0.11 / −1.18 / −0.66 / −1.28 | 0.7 / −4.9 / −4.4 / −3.7 | 3, 0, 1, 0 |
| gam: hinge curves on the main inputs | QB / RB / WR / TE | −0.35 / −0.38 / −0.08 / −0.47 | −1.4 / −2.5 / −0.6 / −2.6 | 2, 1, 3, 1 |
| two_part: carries and targets × points per each | RB / WR / TE | −0.56 / −1.78 / −0.93 | −3.1 / −10.1 / −3.5 | 1, 0, 0 |
| two_part_in: that product as one more input | RB / WR / TE | −0.41 / +0.07 / −0.36 | −2.7 / 0.8 / −2.0 | 2, 3, 1 |
| hurdle: chance of scoring × points when scoring | RB / WR / TE | +0.08 / +0.03 / +0.03 | 0.9 / 0.5 / 0.2 | 4, 3, 5 |
| eb10: player's own average miss, 10 games of prior | QB / RB / WR / TE | −0.61 / −0.33 / −0.03 / −0.77 | −2.2 / −1.5 / −0.2 / −3.0 | 1, 0, 2, 1 |
| eb30: the same, 30 games of prior | QB / RB / WR / TE | −0.11 / +0.10 / **+0.28** / −0.18 | −0.8 / 0.9 / 3.0 / −1.4 | 1, 5, 6, 2 |
| gbm: median-loss boosted trees on our misses | QB / RB / WR / TE | −1.40 / +0.01 / +0.09 / **+0.38** | −4.3 / 0.1 / 1.2 / 3.1 | 0, 4, 4, 6 |
| stack_lad_cal: champion blended with lad_cal, weight learned weekly | QB / RB / WR / TE | −0.02 / +0.34 / +0.22 / +0.42 | −0.6 / 2.0 / 3.1 / 2.3 | 0, 5, 4, 6 |
| stack_gbm: champion blended with gbm | QB / RB / WR / TE | 0.00 / +0.03 / +0.09 / +0.36 | 0.0 / 0.5 / 2.8 / 3.0 | 0, 4, 4, 6 |
| **stack_lad_gbm**: final blend of champion, lad_cal and gbm | QB | −0.02 | −0.6 | 0/6 |
| | RB | +0.38 | 2.2 | 5/6 |
| | WR | +0.24 | 3.2 | 4/6 |
| | TE | **+0.54** | 3.2 | 6/6 |
| | all four | **+0.27** | 4.6 | 6/6 |
| stack_tweedie15, stack_gam, stack_two_part_in | all four | −0.05 / +0.03 / +0.03 | −1.9 / 0.9 / 1.1 | — |
| avg_all: equal-weight average of champion and five alternatives | QB / RB / WR / TE | −0.15 / +0.16 / +0.26 / +0.27 | −1.5 / 1.8 / 4.9 / 2.5 | 3, 5, 6, 6 |

How to read it:
- **Only TE's direct median fit clears the 2-SE bar on this quick check** (+0.67%, z 2.5, 6 of 6, 2026 +0.8%). Its gain is front-loaded: +1.4% in 2021 and +1.1% in 2023, about +0.1% in 2024 and 2025. RB is +0.39% pooled but −0.3% on 2026.
- With 19 variants at up to six positions, one or two results at z 2.5 are expected by luck alone. The direct-median result is believable because it shows at three positions and in the blend, not because of any single z.
- The learned blend weights say the same thing: by 2026 the blend puts 50–70% on the direct-median fit at RB, WR and TE, 30–50% on the trees, and nothing on either at QB.
- The trees mostly split on our own projection (the "champion" input: 250–510 of the splits a position), which means they are re-doing the median shift with a finer brush, not finding hidden interactions.

## Recommended target architecture

**Measured.** The parts are right. The final model's form (weighted sum) is right. The one structural mismatch is fitting the average and shifting to the median; fitting the median directly is worth about +0.2% to +0.7% at RB, WR and TE, and nothing at QB, K or DEF. A blend adds a little more.

**Judgement.** The remaining error is mostly luck (a third to a half of weekly points is not predictable by anyone) plus information we lack. Changing model type again would cost explanation and build time for hundredths of a point.

The plan, in order:

1. **Keep the skeleton.** Parts → linear final model per position → median → chance of playing → ranges and sims. No rebuild. *Page: no change.*
2. **Full check of the direct median fit at TE, then RB and WR** (rows rebuilt, event subsets, player-season view, live replay). It needs a design decision first, because sums (team totals, rest of season, odds) need the average: keep today's fit for `mean_pts` and use the median fit for the number shown. *Page: the factor table keeps its shape (every input still shows its points); the "median shift" row disappears or shrinks; ranges must be refitted on the new number.* Risk: build time. One stdlib ridge fit at WR takes 10.6 s here; the median fit needs about 30 such passes (5 passes keeps TE's gain but loses WR's). It would have to be fitted once a day or week and cached, not on every build.
3. **Only if step 2 passes: make the final model a guarded blend** of the champion and the median fit, weights learned on the ledger's walk-forward record, starting at 0. *Page: one line in How this works ("blend: 60% median fit").* This is the "final model" in your sentence, and it protects against the median fit going wrong in one season.
4. **Queue two small tests in the backlog, pre-named:** (a) a heavily shrunk "this player keeps beating our number" effect at WR (eb30: +0.28%, z 3.0, 6 of 6); (b) trees at TE only, as a single "pattern adjustment" row. Both are under the 0.5% floor today, so they are watch items.
5. **Point structural effort at the decision layer, where the actuarial tools fit best and the grading is not MAE:** this week's calibrated chance of playing for a player hurt in the last game, the return curve inside the league odds (both already in `BACKLOG.md`), and a check of whether the sims understate shootouts (tail dependence). *Page: ranges and odds, not the projection.*

What should **not** be done:
- Replace the final model with frequency × severity, a Tweedie/log-link GLM, a hurdle model or splines. All measured level or worse.
- Use trees at QB (−1.4%), or as the main model anywhere: they cost the factor table and a weekly numpy fit.
- Add player effects with light shrinkage, or make the weights react faster within a season (both worse; `architecture.md`).
- Deep learning, or any model that can't run in the standard library and show its factors.
- Adopt anything from this report without its full check: these are probes.

## Doubts and limits
- Three variants (lad_5it, hurdle, stack_lad_gbm) were named in a second batch, after the first batch's results were seen; each was named before it ran.
- Quick checks on the last full check's rows; no event subsets, player-season view or live replay were run.
- The direct median fit's penalty is scaled by rule of thumb, not matched exactly to the ridge's; a different strength could move it either way. Nothing was tuned.
- The two-part model here is deliberately plain (four ridge fits). A richer one might lose less, but December's RB two-stage model lost more.
- The trees were trained on the champion's training-row misses, which are slightly smaller than real out-of-sample misses.
- Ranges and the sims were described from code and earlier reports, not re-tested, apart from the teammate correlations.

## Open questions for the owner
1. Is +0.2% to +0.7% at RB/WR/TE worth a second fit (median for the number shown, average for sums) and a fit that runs daily rather than every build?
2. Would you accept one factor-table row that can't be split by input ("pattern adjustment", from trees) for about +0.4% at TE? My advice is no.
3. Should the next structural round go to the decision layer (ranges, chance of playing, odds)? If so, how should those be graded: coverage of the range, calibration of the win chance, or points gained by the decisions?
4. The WR "keeps beating our number" effect is small but steady. Queue it for the Tuesday research run?
