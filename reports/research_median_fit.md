# Fitting the median directly: full check (3 Dec 2026)

Code: `scripts/research_median_fit.py` (offline, numpy). Numbers: `reports/research_median_fit.json`. The probe that led here: `reports/research_model_structure.md` (variant `lad`).

## The answer
1. **RB, WR and TE now show a direct median fit; it was adopted on the sound path, not proven on the 2-SE path.** The owner's reason (3 Dec 2026): we are graded on absolute error, so fit absolute error. Expect about +0.3% of the error, not the measured figures below.
2. **The family test is the evidence to trust:** RB, WR and TE together +0.36% (z 3.4), better in all six seasons (as wired: +0.37%, z 3.5).
3. **TE's +0.67% (z 2.5) is selected.** TE and this variant were picked from the probe on these same rows, and the full check reproduces the probe exactly. On 2024–26 alone TE is +0.35% (z 1.04). The gain is on tight ends projected under 6 (+1.64%); among starters (10+) it is −0.20%.
4. **RB and WR meet the sound path's conditions** (pooled, 2026 and every event subset z ≥ −1): RB +0.42% (z 2.0; 2026 z −0.65), WR +0.23% (z 1.7; worst subset returners, z −0.77). Neither passes the 2-SE or small-win path.
5. **RB now passes the matrix benchmark:** −0.57% → −0.15% (z −0.3), so `switch_verdict` holds at every position.
6. **QB, K and DEF stay on the mean fit + shift.** QB is −0.24% (z −1.08), which fails the sound path; K and DEF are level.
7. **A model without expert ranks stays on the mean fit + shift.** That model serves rows with no dated rank and next week's numbers; its median fit gained nothing on all rows.
8. **`mean_pts` and the published ranges are unchanged.** Ranges are drawn around the mean, so they need no refit.
9. **Watch item:** rows where the median number is 3 or more points under the mean (RB 161 rows, WR 92, TE 41 over six seasons; almost none before). Error on those rows is better at RB and slightly worse at WR and TE.

One variant per position was named before any run, with its penalty rule: the penalty keeps the champion's ratio to the total weight at every reweighting pass. Nothing was tuned on results. The independent review confirmed the rule doesn't matter (other floors, pass counts and fixed penalties give +0.59% to +0.68% at TE).

## Round 2: the sound path at RB and WR, and the model as wired (3 Dec 2026)
Code: `scripts/research_median_round2.py`; numbers under `round2` in the JSON. No new variant. "As wired" is the median fit where the model has its expert ranks and the mean fit + shift on the few rows without them; "before" is the mean fit + shift everywhere.

| Position | Pooled % | Pooled z | 2026 z | QB change z | Teammate out z | Returners z | New team z | Sound path | Switched |
|---|---|---|---|---|---|---|---|---|---|
| RB | +0.42 | 1.97 | −0.65 | 2.07 | 1.31 | 1.40 | 1.52 | met | yes |
| WR | +0.23 | 1.68 | 1.40 | 0.61 | 1.27 | −0.77 | 0.95 | met | yes |
| TE | +0.69 | 2.55 | 1.36 | 2.30 | 1.11 | 1.27 | 1.12 | met | yes |
| QB | −0.24 | −1.08 | −0.91 | n/a | n/a | 0.66 | n/a | not met (pooled) | no |

- **By season, RB:** +1.55, +0.42, +0.29, +0.32, +0.23, −0.33%. **WR:** −0.22, +0.97, −0.32, +0.39, +0.13, +0.40%.
- **Player-season view (not a path condition):** RB and WR are slower on both tails. RB: over-performers −0.27 points late in the season (z −2.5), over-rated players −0.09 (z −1.2). WR: −0.17 (z −2.5) and −0.15 (z −2.5). TE: −0.19 (z −1.5) and +0.26 (z 2.8).
- **Family as wired:** +0.37% (z 3.46); seasons +0.63, +0.69, +0.12, +0.32, +0.17, +0.27%.
- **Against the matrix, as wired:** RB −0.15% (z −0.3, passes), WR +1.48% (z 4.8), TE +2.54% (z 5.2). QB, K and DEF are unchanged.

### The model without expert ranks
Its median fit against its own mean fit + shift, on all rows (it serves 20 RB, 31 WR and 14 TE graded rows, and next week's numbers):

| Position | Pooled % | z | 2026 z | Worst event subset | Sound path |
|---|---|---|---|---|---|
| RB | +0.14 | 0.64 | −0.70 | teammate out, z −0.26 | met, but no gain |
| WR | −0.26 | −1.85 | −1.05 | returners, z −2.93 | not met |
| TE | +0.16 | 0.54 | 0.67 | returners, z −1.87 | not met |

**All three keep the mean fit + shift there** (`own_model.uses_median`, mirrored in `own_model_eval.fit_np`). RB meets the conditions but gains nothing, so one rule for the three is simpler.

### Rows where the median number is 3+ under the mean
| Position | Rows (before) | In 2026 | Error on those rows, before → after |
|---|---|---|---|
| RB | 161 (4) | 0 | 6.08 → 5.86 |
| WR | 92 (14) | 1 | 6.60 → 6.76 |
| TE | 41 (0) | 0 | 5.01 → 5.14 |

### Review fixes
- **Challengers:** `FIT_MODE` is in `challengers.model_config`, so the model key changed and old evidence is stale. The engine fits the mean from stored moments and cannot make a median fit, so RB, WR and TE are no longer labelled served and never promote. **The weekly loop is research-only at those three positions until its engine can make a median fit.**
- **Wiring tests:** `tests/test_matrix.py` (`MedianFitWiring`) runs a switched position through `matrix.live`, `model.build_board` and the ledger. The review's mutations R6, R7, R8, R10 and R13 are caught; 19 of 20 run. R14's text no longer exists after the no-ranks change, so it was not applied; N6 covers the walker's no-ranks rule.
- **Cache:** the file stores the constants it was made under (`FIELDS_VERSION`, floor, passes, ridge) and is refused on a mismatch. A fast build with no fit for this training set serves the latest earlier week's median fit for the same inputs (label `median_earlier_fit`, with a warning) before falling back to the mean fit + shift.

### Build time (Week 13 owner board, offline)
| Build | Seconds |
|---|---|
| Full build, no cached fits (three fits: RB, WR, TE) | 264 |
| Full build, fits cached | 183 |
| Fast build, fits cached | 103 |

- **The first full build of a training set costs about 81 s more**, under the 2-minute line. Later full builds of the same week read the cache.
- A fast build never fits. With the cache it showed the same numbers as the full build; with none it serves the earlier week's fit or the mean fit + shift, labelled, with a warning.

### Week 13 owner board, before → after (every shown number that moves 0.3 or more)
| Player | Before | After |
|---|---|---|
| George Pickens (WR, starter) | 12.3 | 11.3 |
| Brenton Strange (TE, if he plays) | 7.4 | 8.3 |
| Chase Brown (RB, starter) | 15.1 | 15.6 |
| Ladd McConkey (WR, starter) | 9.8 | 10.1 |
| Devaughn Vele (WR, free agent) | 7.9 | 6.9 |
| Savion Williams (WR, free agent) | 6.4 | 5.6 |
| Ameer Abdullah (RB, free agent) | 6.9 | 7.7 |
| LeQuint Allen Jr. (RB, free agent) | 4.4 | 3.7 |
| Tylan Wallace (WR, free agent) | 1.1 | 0.5 |
| Zavion Thomas (WR, free agent) | 6.5 | 7.1 |
| Makai Lemon (WR, free agent) | 7.5 | 8.0 |
| Kaleb Johnson (RB, free agent) | 7.1 | 7.5 |
| Rico Dowdle (RB, free agent) | 7.4 | 7.0 |
| Dohnte Meyers (WR, free agent) | 6.3 | 6.7 |
| Cooper Kupp (WR, free agent) | 5.5 | 5.9 |
| Nate Boerkircher (TE, free agent) | 3.2 | 2.9 |

- **`mean_pts` is unchanged for every player; the lineup is unchanged; no QB, K or DEF number moved.**
- Best adds: the same six players and the same drop; Dylan Sampson and Devaughn Vele trade third and fourth place.

- **Gate after round 2:** 1,649 tests OK with numpy (2 skipped) and 1,649 OK with numpy hidden (33 skipped).

The sections below are the first round (TE's full check), kept as run.

## Results
Rows rebuilt from raw data, rolling origin 2021–26, identical graded rows, paired SEs clustered by team-game, seasons pooled equally. Control: the no-change comparison is exactly 0, a second champion walk is identical, and this script's walker with the ridge core matches the champion to 2e-14. "+" means the median fit beats the champion (mean fit + interp shift).

| Position | Pooled % | z | Seasons won or tied | 2026 % | Verdict | Expected realised |
|---|---|---|---|---|---|---|
| **TE** | **+0.67** | 2.48 | 6 of 6 (better in all 6) | +0.84 | **adopt, 2-SE path** | +0.46% |
| RB | +0.39 | 1.81 | 6 of 6 (better in 5) | −0.33 | no: under 2 SE, under 0.5%, worse on 2026 | +0.06% |
| WR | +0.24 | 1.76 | 5 of 6 (better in 4) | +0.40 | no: under 2 SE (watch list) | +0.04% |
| QB | −0.24 | −1.08 | 5 of 6 | −0.53 | no (reported once; stays) | — |
| K | 0.00 | −0.02 | 5 of 6 | +0.18 | no (stays) | — |
| DEF | +0.16 | 0.98 | 6 of 6 | +0.49 | no (stays) | — |

Champion error (MAE): QB 7.91, RB 4.74, WR 4.80, TE 3.75, K 3.71, DEF 4.91. TE's error falls 3.746 → 3.720.

TE by season: 2021 +1.43%, 2022 +0.42%, 2023 +1.11%, 2024 +0.11%, 2025 +0.08%, 2026 +0.84%.

### Named diagnostics
| Variant | TE | RB | WR |
|---|---|---|---|
| Median fit + the interp shift on top | +0.47% (z 1.7): the shift hurts | +0.45% (z 2.1), 2026 −0.35% | +0.18% (z 1.4) |
| Iteration count: 3 passes a week from last week's coefficients | +0.63% (z 2.3), still 2-SE | +0.42% (z 2.0), 2026 −0.53% | +0.21% (z 1.5) |

- The 30-pass fit has converged: the largest coefficient move in the last pass is under 0.01 points a standard deviation at every position, and 30 more passes move TE's coefficients by 0.006 at most.
- The warm-started 3-pass fit keeps TE's gain, but its result depends on the fits before it. The shipped fit is the tested 30-pass one, which a build can afford (see Runtime).

### Event subsets and the player-season view (median fit vs champion)
| Position | QB change | Teammate out | Returners | New team |
|---|---|---|---|---|
| TE | +2.44% (z 2.2, n 380) | +0.60% (z 1.1, n 1,488) | +1.23% (z 1.3, n 729) | +1.57% (z 0.9, n 237) |
| RB | +1.63% (z 2.1, n 697) | +0.45% (z 1.1, n 1,930) | +1.40% (z 1.4, n 696) | +1.58% (z 1.4, n 360) |
| WR | +0.31% (z 0.7, n 1,020) | +0.34% (z 1.4, n 3,222) | −0.41% (z −0.8, n 1,188) | +0.54% (z 0.9, n 636) |

- **TE is better on every event subset.**
- **Player seasons, TE:** on the players we over-rated most, the late-season error improves by 0.26 points (z 2.8). On the big over-performers it is 0.19 worse (z −1.5). The median fit sits a little lower, so it catches busts sooner and breakouts slightly later.
- **RB and WR:** worse on both tails (z −1.2 to −2.5). That is one more reason they don't pass.

### Against the matrix benchmark (`switch_verdict`)
| Position | Champion vs matrix | Median fit vs matrix | Passes with the median fit? |
|---|---|---|---|
| TE | +1.87% (z 4.1) | +2.52% (z 5.2) | yes (already did) |
| WR | +1.25% (z 4.1) | +1.49% (z 4.8) | yes (already did) |
| RB | −0.57% (z −1.2): fails the 0.5% limit | −0.19% (z −0.4) | **would pass** |
| QB | +0.11% | −0.12%: fails on seasons and 2026 | no |

**RB's gap to the matrix would shrink by two thirds with the median fit**, but the fit itself doesn't pass the adoption rule (z 1.8, 2026 worse), so RB is not switched. It is the first thing to retest when 2026 is complete.

## Downstream
### Calibration: share of results under our number
| TE band (our number) | Champion | Median fit |
|---|---|---|
| under 3 | 50.1% (n 2,050) | 48.8% (n 2,075) |
| 3–5 | 49.5% | 49.1% |
| 5–7 | 45.5% | 47.2% |
| 7–9 | 53.0% | 50.9% |
| 9–12 | 53.0% | 50.9% |
| 12–15 | 53.9% (n 228) | 50.5% (n 194) |
| 15–20 | 56.6% (n 76) | 65.1% (n 63) |
| all | 50.4% | 49.4% |

- The median fit is closer to 50% in the 5–15 bands, where most starters sit. The 15–20 band is worse on 63 rows; watch it.
- 2026 alone: 51.3% under (champion 52.4%).
- RB and WR are level overall (RB 49.8%, WR 51.0%).

### Published ranges: no refit needed
- `sim.published_range` draws the floor and ceiling around `mean_pts`, and `data/range_params.json` is fitted on the mean. The mean doesn't change, so the table and its coverage don't change.
- The bar's middle is the shown number clipped into the 25th–75th percentile. The median fit is clipped on 0.36% of TE rows (champion 0%).
- Unrelated to this change: TE's 25th–75th band holds 56.7% of results and the 10th–90th 83.5%, so the range is slightly wide today.
- The walker's `calib=False` (what `research_ranges.py prep` reads as the mean) returns the ridge fit in every fit mode, with a test.

### Factor table (today's TE fit, 8,877 rows, 48 inputs)
- **Still explainable:** the coefficients correlate 0.91 with the mean fit's. The intercept falls 4.64 → 3.48 (a median sits under a mean), and the "median shift" row disappears from TE cards.
- **One sign flip:** non-touchdown points a game (last 6), +0.29 → −0.21 points a standard deviation. It is one of several overlapping level inputs, so the flip is a trade between them, not a change of meaning.
- **Five biggest moves (points a standard deviation):**

| Input | Mean fit | Median fit |
|---|---|---|
| Expected targets with this QB (`om_xtgt_q`) | +1.36 | +0.38 |
| Expert rank this week (log, squared) | −2.89 | −3.82 |
| Expected points with this QB (`om_xpts_q`) | −1.42 | −0.62 |
| Non-touchdown points a game (last 6) | +0.29 | −0.21 |
| Expert rank this week (log) | +1.46 | +1.88 |

- The median fit leans more on the weekly expert rank and less on the opposing pair of QB-volume inputs.
- For the record, not wired: RB has no flips (correlation 0.97); WR flips the rest-of-season rank (−0.35 → +1.77; correlation 0.86); QB flips implied points and the spread.

## Runtime and design
| Position | Rows × inputs | Mean fit today | Median fit, 30 passes (stdlib) |
|---|---|---|---|
| TE | 8,877 × 48 | 3.8 s | 16.5 s |
| RB | 8,825 × 71 | 10.1 s | 32.2 s |
| WR | 14,923 × 65 | 16.9 s | 44.9 s |

(Measured with other jobs running; the stdlib coefficients match numpy's to 5e-11.)

- A pass accumulates the normal equations over the upper triangle only, about a twentieth of the cost of `model.wls` with penalty rows. That is what makes 30 passes affordable without numpy.
- **Design as wired:**
  - A full build makes the fit once per training set and keeps it in `.cache/own_median_<season>_<weeks>_<pos>_<inputs>.json`, keyed by a fingerprint of the training data.
  - The training set changes once a week, so most full builds read the cache too.
  - A fast team-news build never fits. It reads the week's cached fit, even if the data were revised since.
  - With no cached fit for the week, a fast build serves the mean fit + shift, labels those players `mean_shift_fallback` in the ledger, and puts a warning at the top of the page.
- **Cost:** up to two TE fits a training set (with and without expert ranks), about 15–35 s on the first full build of a week.

## What was wired
- `own_model.FIT_MODE`: one table, a mode per position (`mean_shift` or `median`); TE was `median` after this round, RB and WR after round 2. No position is named in the logic; a test switches each position in turn.
- `own_model.fit_median`, `median_model`, `OwnModels._median` (cache and fallback), and `mean_of` reading the ridge coefficients a median model carries.
- `matrix.live`: the mean comes from the model (`OwnModels.mean_for`); each player's value carries `fit`; the summary carries `own_fit` and any fallback warning, which `model.build_board` adds to `inp.warnings`.
- Ledger: each entry records `own_fit`; `grade_ledger` grades our model's rows by fit beside the existing split.
- `own_model_eval.fit_np` follows `FIT_MODE`, so future full checks walk the served champion. The wired walker equals the tested variant to 5e-13 on all 5,051 TE rows.

### Live replay (Week 13 board, offline at the cache snapshot's time)
| Tight end | Before | After | Mean (unchanged) |
|---|---|---|---|
| Brenton Strange (if he plays) | 7.4 | 8.3 | 9.1 |
| Chig Okonkwo | 10.0 | 9.9 | 11.1 |
| Nate Boerkircher (free agent) | 3.2 | 2.9 | — |
| AJ Barner (free agent) | 7.5 | 7.8 | — |
| Colby Parkinson (free agent) | 6.2 | 6.4 | — |

- The lineup is unchanged. No non-TE number moved.
- A full build gave no warning and labelled TE `median`. A fast build with the cache gave the same numbers. A fast build with an empty cache gave the old numbers, the `mean_shift_fallback` label and the warning.

Biggest movers on the last graded week (2026 Week 11, 50 tight ends; mean move −0.02, mean absolute move 0.4, a third move by 0.5 or more):

| Tight end | Champion | Median fit | Scored |
|---|---|---|---|
| Chig Okonkwo | 8.4 | 9.6 | 10.6 |
| Tyler Warren | 11.8 | 10.7 | 3.2 |
| Gavin Bartholomew | 2.9 | 1.8 | 1.5 |
| Brenton Strange | 8.0 | 9.1 | 4.6 |
| Travis Kelce | 10.8 | 11.8 | 25.4 |
| Mike Gesicki | 6.9 | 7.9 | 12.7 |
| Oronde Gadsden II | 5.3 | 4.4 | 0.0 |
| Mark Andrews | 7.6 | 8.4 | 3.4 |

## Doubts for the reviewer
- **Selection.** TE's direct median fit was picked from a 19-variant probe on these same rows, and the full check reproduces the probe exactly because the rebuilt rows are identical. So the full check adds the views, the control and the downstream work, but it is not independent evidence. With three positions tested, one z of 2.5 is not rare. The gain is front-loaded (2021 and 2023; about +0.1% in 2024 and 2025).
- **Champions and challengers.** The weekly loop's engine fits from stored moments, which cannot do a median fit. At RB, WR and TE it is now research-only (round 2); giving the engine a median fit is open work.
- **The shift helps nowhere on top** (TE +0.47% with it against +0.67% without), which supports "no shift" but was seen on the same rows.
- **The 15–20 band** at TE is 65% under on 63 rows.
- **Cache key.** The fingerprint is the ridge solution plus the inputs and constants. Two different training sets with the same ridge solution to nine decimals would share a fit; that is not a realistic case.
- **Replays share the cache folder.** A replay of another week writes its own file (the file name carries the season and weeks), so it cannot overwrite the live week's fit.
- **Not edited here** (outside this job's files): `CLAUDE.md` (the median fit at RB, WR and TE, `FIT_MODE`, the cache and fallback, the no-ranks rule), `BACKLOG.md` (re-check each position after 4 graded weeks with `grade_ledger`'s `own_fit` split and at season end; the challengers engine; the 3-under-the-mean watch item), and How this works on the page, which still describes a median shift at every position.
