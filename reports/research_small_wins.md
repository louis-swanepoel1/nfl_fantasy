# Small wins: which adoption bar gives the best model over time?

3 Dec 2026. Script `scripts/research_small_wins.py` (offline, numpy; reads the per-season results the reports already hold, about 5 s), results `reports/research_small_wins.json`. Research only: no adoption code changed, nothing promoted.

Owner, 2 Dec 2026: "I think we should incorporate the wins. 0.23% is something and getting something like that every other day accumulates over time to the best model possible."

## Verdict

1. **Drop the 0.5% floor; keep z > 2 and the season conditions.** A change under 0.5% that clears z > 2 (with a win or tie in two thirds of the seasons and the latest season not worse) was worth **+0.051% of the error a season** afterwards (SE 0.040), against +0.33% measured when it passed. The first season after adoption was −0.01% (SE 0.07); the gain shows only over the later seasons, and all of it is within noise. There is no sign these changes harm, so the floor was not protecting accuracy.
2. **It is worth about a sixth of what was measured (a quarter counting every variant), not the measured number.** The stack with these changes beat the strict stack by +1.05 summed points of position-% over four seasons of decisions (SE 1.32): positive, and not distinguishable from zero. A +0.23% result at z 2 should be booked at about +0.05%.
3. **A small win on its own is close to a coin flip.** 43% of the small-win adoptions averaged zero or worse over the seasons that followed, against 12% for the strict bar. Those that held up were mostly pieces of an idea that also had a big version (the backfield inputs, the kicker inputs, injury news). Outside those families the z 2 to 3 results realised -0.033% the next season (SE 0.086).
4. **z > 1.5 scored highest in the replay but cannot be told apart from z > 2** (+2.01, SE 2.01), with nearly twice the adoptions and 41% of them not holding. Not recommended now; re-run this replay at season end. Below z 1.5 nothing is gained; "any positive gain" is worse.
5. **Re-check on the pooled evidence, not on one season.** Removing a change after one season under −1 SE cost value (-0.49, SE 0.90; it removed a third of the adoptions, mostly on noise). Keeping a change while its pooled z with the new data stays at 1 or more did slightly better than never removing (+0.30, SE 0.24).
6. **Today it adopts nothing from the challengers.** The nearest miss, QB no_median_offsets, is at z 1.69 with 2026 slightly worse.

## The pool

873 one-change tests (a variant at one position, six seasons of paired gains on identical rows) in 167 ideas. An idea is a name family within a report, joined with any same-position variant whose six season gains move together (correlation 0.97+): siblings, or the same test recorded in two reports. 6 ideas have a member above z 3 over six seasons.

| Position | Tests | | Kind | Tests |
|---|---|---|---|---|
| QB | 66 | | add an input or a rule | 829 |
| RB | 271 | | adopted change (a remove-a-group challenger, sign flipped) | 24 |
| WR | 190 | | setting (ridge, offsets, plain shares) | 20 |
| TE | 192 | | own-model era / matrix era | 851 / 22 |
| K | 93 | | | |
| DEF | 61 | | | |

By source: challengers 59, own_model_exp 123, own_model_exp2 21, experiments_latest 52, research_2026_11_29 78, research_2026_11_30 193, research_2026_12_01 91, research_rb_2026_12 64, research_k_2026_12 52, research_return_ramp 20, own_model_breakout 81, research_offsets 10, def_newqb 7, protocol 10, def_components 12.

**Not in the pool:**
- Ideas tested once and deleted, or reported only in prose. This is survivorship we cannot fix; it makes the pool look better than what was really tried.
- Tests on another target: rest-of-season points (returns, later weeks, QB rest of season, delivery), ranges, prospects and keepers, bids, trades.
- The QB-quality, QB-change, DEF-component board variants and the matrix-era design search, apart from 22 matrix-era challenger rows.
- The variants in `own_model_exp.py` and `own_model_exp2.py` were read from their saved outputs, not re-run. Baselines differ by report: each test is against the champion of its day.

Where a report kept only a season's % and z, its SE is % ÷ z; a season whose SE the rounding hides takes the variant's median. Pooled gains weight seasons equally.

## The replay

After each of 2022, 2023, 2024 and 2025 a bar sees seasons 2021 to then and decides. An idea is adopted the first time one of its variants passes, and held to 2026. "Seasons" means a win or tie (z ≥ −1) in two thirds of the seasons seen (4 of 6 today) and the latest season's gain not negative. Gains are % of the position's error.

| Bar | Ideas adopted | Next season up | Measured when it passed (all passes) | Realised next season (SE) | Later seasons not above 0 | Sum over seasons held (n) | Per season held (SE) |
|---|---|---|---|---|---|---|---|
| A strict: z>2, >=0.5%, seasons | 8 | 88% | +1.07% | +0.71% (0.20) | 12% | +22.25 (30) | +0.742% (0.147) |
| B small wins: z>2, seasons | 18 | 56% | +0.87% | +0.31% (0.13) | 33% | +23.30 (58) | +0.402% (0.124) |
| C z>1.5, seasons | 32 | 47% | +0.65% | +0.15% (0.08) | 41% | +25.31 (104) | +0.243% (0.079) |
| D z>1, seasons | 53 | 49% | +0.49% | +0.09% (0.05) | 45% | +22.73 (185) | +0.123% (0.049) |
| E any gain>0 | 107 | 39% | +0.20% | +0.02% (0.03) | 59% | +18.72 (393) | +0.048% (0.026) |
| G shrunk gain>=0.05% | 11 | 64% | +0.97% | +0.45% (0.19) | 18% | +22.16 (38) | +0.583% (0.149) |
| H z>2.5, seasons | 13 | 69% | +1.01% | +0.43% (0.16) | 31% | +18.83 (42) | +0.448% (0.141) |
| S sound path's numbers: z>=-1 | 155 | 37% | +0.07% | -0.02% (0.02) | 65% | +6.46 (612) | +0.011% (0.018) |

What each looser bar adds on its own:

| Bar | Ideas adopted | Next season up | Measured when it passed (all passes) | Realised next season (SE) | Later seasons not above 0 | Sum over seasons held (n) | Per season held (SE) |
|---|---|---|---|---|---|---|---|
| -- only B adds: z>2, <0.5% | 14 | 43% | +0.33% | -0.01% (0.07) | 43% | +2.08 (41) | +0.051% (0.040) |
| -- only C adds: 1.5<z<=2 | 25 | 44% | +0.23% | -0.00% (0.04) | 44% | +6.08 (76) | +0.080% (0.035) |
| -- only D adds: 1<z<=1.5 | 43 | 42% | +0.21% | -0.02% (0.03) | 44% | +2.83 (136) | +0.021% (0.027) |

Differences in the sum over seasons held, ideas resampled: B small wins minus A strict: +1.05 (SE 1.32); C z>1.5 minus B small wins: +2.01 (SE 2.01); C z>1.5 minus A strict: +3.06 (SE 2.45); D z>1 minus C z>1.5: -2.58 (SE 2.69); E any gain>0 minus D z>1: -4.02 (SE 3.03); B small wins +F minus B small wins: -0.49 (SE 0.90); B small wins +F2 minus B small wins: +0.30 (SE 0.24); C z>1.5 +F2 minus C z>1.5: +0.03 (SE 0.84); C z>1.5 +F minus C z>1.5: -1.74 (SE 1.53). (+F removes a change after a season under −1 SE; +F2 removes it when the pooled z with the new season falls under 1.)

The shrinkage bar (G) adopts on the prior-shrunk gain. The prior fitted on the pool: 70% of tests have no effect, 4% a positive one (mean 0.8%), the rest a negative one. It behaves like a z > 3 rule and lands between strict and small wins.

"S" is the sound path's numeric conditions alone (pooled z ≥ −1), with no story required: +0.011% a season held. The sound path's value is the judgement that a change models something real, not its numbers.

**The same replay without the six big-winner ideas** (so no sibling of a real, large effect counts):

| Bar | Ideas adopted | Next season up | Measured when it passed (all passes) | Realised next season (SE) | Later seasons not above 0 | Sum over seasons held (n) | Per season held (SE) |
|---|---|---|---|---|---|---|---|
| A strict: z>2, >=0.5%, seasons | 2 | 50% | +0.51% | +0.01% (0.11) | 50% | +0.33 (6) | +0.055% (0.067) |
| B small wins: z>2, seasons | 12 | 33% | +0.29% | +0.00% (0.08) | 50% | +1.38 (34) | +0.041% (0.043) |
| C z>1.5, seasons | 26 | 35% | +0.23% | -0.03% (0.04) | 50% | +3.39 (80) | +0.042% (0.028) |
| D z>1, seasons | 47 | 43% | +0.22% | -0.02% (0.03) | 51% | +0.82 (161) | +0.005% (0.022) |
| E any gain>0 | 101 | 36% | +0.10% | -0.03% (0.02) | 62% | -3.20 (369) | -0.009% (0.012) |
| -- only B adds: z>2, <0.5% | 12 | 33% | +0.28% | -0.01% (0.08) | 42% | +1.78 (34) | +0.052% (0.043) |
| -- only C adds: 1.5<z<=2 | 22 | 41% | +0.19% | -0.00% (0.05) | 50% | +3.25 (65) | +0.050% (0.037) |
| -- only D adds: 1<z<=1.5 | 40 | 40% | +0.21% | -0.03% (0.03) | 48% | +0.96 (127) | +0.008% (0.026) |

**Decided after 2025 only, scored on 2026** (five seasons seen, the nearest to today's decision; one part-season of outcome):

| Bar | Ideas adopted | Next season up | Measured when it passed (all passes) | Realised next season (SE) | Later seasons not above 0 | Sum over seasons held (n) | Per season held (SE) |
|---|---|---|---|---|---|---|---|
| A strict: z>2, >=0.5%, seasons | 5 | 100% | +1.02% | +1.00% (0.32) | 0% | +5.01 (5) | +1.002% (0.317) |
| B small wins: z>2, seasons | 10 | 90% | +0.79% | +0.60% (0.22) | 10% | +6.00 (10) | +0.600% (0.217) |
| C z>1.5, seasons | 20 | 75% | +0.56% | +0.39% (0.12) | 25% | +7.79 (20) | +0.390% (0.122) |
| D z>1, seasons | 33 | 70% | +0.40% | +0.24% (0.09) | 30% | +8.06 (33) | +0.244% (0.087) |
| E any gain>0 | 84 | 51% | +0.16% | +0.08% (0.05) | 49% | +7.04 (84) | +0.084% (0.046) |
| -- only B adds: z>2, <0.5% | 5 | 80% | +0.32% | +0.20% (0.13) | 20% | +0.99 (5) | +0.198% (0.127) |
| -- only C adds: 1.5<z<=2 | 13 | 69% | +0.16% | +0.22% (0.10) | 31% | +2.85 (13) | +0.220% (0.102) |
| -- only D adds: 1<z<=1.5 | 20 | 60% | +0.16% | +0.05% (0.08) | 40% | +1.02 (20) | +0.051% (0.078) |

## Realised gain by z bucket

Every test at every decision season (whole pool; SEs resample ideas):

| z when decided | Tests | Ideas | Measured | Realised next season (SE) | Next season up | Share kept |
|---|---|---|---|---|---|---|
| under -1 | 965 | 105 | -1.55% | -0.120% (0.031) | 34% | n/a |
| -1 to 0 | 1272 | 130 | -0.07% | -0.024% (0.009) | 41% | n/a |
| 0 to 1 | 818 | 101 | +0.06% | -0.000% (0.023) | 48% | n/a |
| 1 to 1.5 | 180 | 46 | +0.21% | +0.106% (0.057) | 54% | 52% |
| 1.5 to 2 | 92 | 26 | +0.22% | +0.104% (0.032) | 61% | 47% |
| 2 to 3 | 84 | 18 | +0.52% | +0.298% (0.090) | 76% | 57% |
| 3+ | 81 | 8 | +1.20% | +0.792% (0.165) | 90% | 66% |

Without the big-winner ideas:

| z when decided | Tests | Ideas | Measured | Realised next season (SE) | Next season up | Share kept |
|---|---|---|---|---|---|---|
| under -1 | 821 | 103 | -1.79% | -0.136% (0.032) | 33% | n/a |
| -1 to 0 | 1074 | 126 | -0.07% | -0.029% (0.010) | 39% | n/a |
| 0 to 1 | 637 | 97 | +0.06% | -0.012% (0.024) | 44% | n/a |
| 1 to 1.5 | 152 | 43 | +0.20% | +0.084% (0.052) | 53% | 42% |
| 1.5 to 2 | 54 | 23 | +0.19% | +0.073% (0.045) | 56% | 39% |
| 2 to 3 | 24 | 12 | +0.29% | -0.033% (0.086) | 42% | -12% |
| 3+ | 2 | 2 | +0.33% | -0.260% (0.007) | 0% | -79% |

Base rate: 44% of all tests were up the next season, mean -0.008%.

## Multiple testing

- **Chance alone:** 873 tests would give 19.9 results above z 2 if nothing worked. We have 61 (and 63 below −2), in 15 ideas. 167 ideas tested once each would give 3.8 by chance, and more with several variants each. Six of the 15 have a big winner; the other nine are in line with chance once each idea has several variants (not computed exactly).
- **A change seen at z 2:** the prior puts its expected true gain at +0.013% (measured 0.2%), +0.025% (0.3%) and +0.038% (0.4%), with about a 90% chance of no positive effect. At z 3 and 0.3% measured: +0.145%.
- **The replay's own answer for that cell** (z 2 to 3, measured 0.2% to 0.5%): +0.111% the next season (SE 0.120; 35 tests, 9 ideas); without the big-winner ideas -0.088% (SE 0.117; 14 tests, 7 ideas). At z 1.5 to 2: +0.156% (SE 0.064) and +0.096% (SE 0.101).
- **So:** a +0.2% to +0.4% result at z 2 is worth between 0 and about +0.1% a season. The prior says a tenth of the measured gain, the replay a quarter.
- **Adopting noise costs little directly:** tests at z 0 to 1 realised -0.000% the next season and z −1 to 0 -0.024%. The cost of a loose bar is the number of changes to carry and re-check, not a measurable loss per change.

## Do one-change gains add?

Summing one-change gains is an approximation; siblings and overlapping inputs make it too generous. One direct check on today's champion, the two nearest QB misses fitted alone and together (rolling origin 2021–26):

| QB change | Pooled | z | 2026 z |
|---|---|---|---|
| no median offsets | +0.32% | 1.69 | -0.11 |
| remove matchup | +0.12% | 1.31 | 0.18 |
| both | +0.38% | 1.95 | 0.01 |

Together they give 86% of the sum. No larger stack was fitted together.

## What the recommended bar adopts today

From the current challengers (`reports/challenger_evidence.json`): nothing.

| Challenger | Pooled | z | Wins or ties | 2026 | Shrunk gain | Bars passed |
|---|---|---|---|---|---|---|
| QB|no_median_offsets | +0.32% | +1.69 | 6 of 6 | -0.06% | +0.016% | E |
| QB|-matchup | +0.12% | +1.32 | 6 of 6 | +0.04% | -0.001% | D, E |
| RB|ridge_double | +0.03% | +1.13 | 4 of 6 | -0.03% | -0.001% | E |
| DEF|+elim_late | +0.18% | +1.06 | 5 of 6 | -0.10% | -0.002% | E |
| K|ridge_half | +0.01% | +0.90 | 6 of 6 | +0.01% | -0.001% | E |
| DEF|ridge_double | +0.03% | +0.70 | 5 of 6 | +0.26% | -0.003% | E |

- QB no_median_offsets has slipped from +0.40% (z 2.03) on 2 Dec to +0.32% (z 1.69) on the latest rows, which is the regression this report measures. With "remove matchup" it reaches z 1.95.
- From older research rounds, four ideas outside the model clear z > 2 with the season conditions on the champion of their day: TE YAC over expected (+0.32%, z 2.18 on the adopted model), TE interpolated offsets (+0.23%, z 2.10), TE return flag + games since (+0.17%, z 2.04) and RB third-down share (+0.06%, z 2.36). Each needs a full check on today's champion before the bar applies. Four is also about what chance gives from 160 ideas, so expect roughly +0.05% each, and some to be zero.

## Proposed CLAUDE.md wording (not applied)

Replace the "Small wins count" bullet under "How a change is adopted" with:

> - **Small-win path** (owner, 2 Dec 2026; tested 3 Dec, `reports/research_small_wins.md`): pooled gain over 2 SE, a win or tie in 4 of 6 seasons and not worse on 2026, with no size floor. A change of 0.5% or more that passes is "proven" (it kept about two thirds of its gain; 1 in 8 reversed). A smaller one is a "small win": book it at a fifth of its measured gain (about +0.05% a season each; 4 in 10 reversed).
>   - Re-check after 4 graded weeks and at season end on the pooled evidence with the new data. Keep it while the pooled z is 1 or more. Never remove on one season alone (that rule lost value).
>   - One variant per idea: the one named before the run, not the best of a tuned family.
>   - z 1.5 to 2 is a watch list, not an adoption (level with z > 2 in the replay, twice the changes). Re-run the replay at season end.

## Doubts and what was not checked

- **Survivorship.** Deleted ideas are missing, so the true share of nulls is higher than the pool's.
- **Not a true forward test.** Almost every idea was written in November or December 2026 with all six seasons in view. The bar only saw earlier seasons, but the researcher who shaped the variant saw the "next" one. Realised gains are biased up, most for the middle z buckets.
- **Siblings.** Weaker versions of a real effect sit at z 1 to 3 and hold up, but would add nothing on top of the adopted version. The no-big-winner tables remove them and are biased the other way (they condition on the six-season result). The truth for a stand-alone small win lies between: 0 to +0.05% a season.
- **Interaction.** Sums treat changes as additive. Only the QB pair was fitted together.
- **Few seasons.** Four decision points, 2026 is Weeks 2–11, and ideas, not tests, are the unit: the strict stack is 8 ideas and small wins adds 10. No difference between bars A, B and C reaches 2 SE.
- **SEs rebuilt from rounded % and z** for most sources; pooled z differs slightly from the reports'.
- **Not checked:** mid-season decisions and the 4-graded-weeks re-check (only season-end re-checks were replayed); the sound path as actually used (the "models something real" judgement cannot be replayed); a re-run of the older variants on today's champion; the weekly loop's repeated looks at the same challenger, which raise the false-adoption rate above what one look gives.
