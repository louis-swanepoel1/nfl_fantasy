# Foundation rebuild: the model bake-off (Phase 3, 5 Dec 2026)

**Question.** For QB, RB, WR and TE, which model has the lowest error against the fantasy points actually scored, on the feature store's columns, with no expert ranks anywhere? K and DEF are out of scope.

**Answer.**

| Position | Winner | Gain on the champion | z | Seasons won or tied | 2026 | Against Sleeper | Against the matrix |
|---|---|---|---|---|---|---|---|
| QB | **keep the champion** | best challenger +0.20% (E5) | 0.5 | 5/6 | +0.67% (z 0.6) | champion −0.04% | champion −0.11% |
| RB | **E3, the context stack** (champion + one linear, one credibility, one hierarchical and one tree model) | +1.36% | 5.7 | 6/6 | +1.90% (z 2.6) | +0.38% (z 0.7) | −0.70% (z −1.5) |
| WR | **E4, the average of the median regression (L2) and the boosted trees (M1)**, or E3 (the literal tie rule; owner's call, see Review corrections) | +2.29% | 9.2 | 6/6 | +2.55% (z 3.6) | +4.51% (z 10.7) | +1.95% (z 6.1) |
| TE | **weak candidate only: E6, the average of the champion, L2 and M1** (second wave). Honest selection: +0.14% (z 0.5); registered variants only +0.25% (z 1.0). Registered E1: +0.70% (z 2.6) | +0.63% | 2.8 | 6/6 | +1.05% (z 1.8) | +4.39% (z 7.3) | +1.52% (z 3.2) |

- No single model beats the champion at QB, RB or TE by 2 SE. At WR the plain median regression on every store column does (+1.96%, z 7.5, every season). The wins at RB and TE come from blending.
- The largest gain anywhere is 2.4%. Nothing crossed the 5% line that would mark a suspected leak.
- The champion here is the current one, with the expert ranks already removed (`own_model.RANK_FIELDS`, 5 Dec). No candidate reads a rank, Sleeper's projection or the matrix's number.
- Every variant tried, losers included, is in the tables at the end. The registry, frozen before any candidate was fitted, is `reports/registry/foundation_bakeoff_20261205.json`; what was added after seeing results is listed there under `second_wave` and marked below.

## Review corrections (5 Dec 2026)

An independent review reproduced every number and found no leak. It corrected the reading in these places (the lines above are fixed; the evidence below is kept).

1. **WR, E3 against E4.** E3 beats E4 by 0.09% at z 1.014 clustered by game, 1.04 by team-game. That is not within 1 SE: read literally, the tie rule gives E3. E4 against E3 is the owner's decision. E4 is far simpler to export: no champion, no fitted weights, no per-player state.
2. **TE.** The headline is the honest-selection figure the registry names: +0.14% (z 0.5), and +0.25% (z 1.0) on registered variants only. E6 is a second-wave pick. Registered E1 is +0.70% (z 2.6); champion + L3 + M1 gives +0.84% (z 3.8). TE is a weak, sound-and-not-harmful candidate, not a 2-SE win. E6 wins or ties in 6 of 6 seasons, not 5.
3. **RB.** E6, the cheaper option, trails the matrix by 0.93% (z −2.1; behind in 2021–25, ahead in 2026). E3 trails it by 0.69% (z −1.5). Registered-only honest selection: +1.20% (z 6.1).
4. **Context for the owner.** Removing the expert ranks cost the champion RB 1.95%, WR 1.87%, TE 1.52% (on different row sets, so rough). Against the old champion that used ranks, RB and TE are likely still behind; WR is likely ahead.
5. **Disclosures.**
   - `family_members` made L7 eligible when the ensembles ran; it was never picked.
   - E1–E3 at RB and WR use the bug-fixed A4 re-run.
   - E2's weights are fitted on the last 6,000 earlier rows (`max_rows`), not on all earlier weeks.
   - SEs in the registry and these tables are clustered by game. CLAUDE.md says team-game; game is the more conservative choice (both teams of a game share one cluster).
   - Benchmark percentages: in section 3 the base is the champion's MAE on the rows that have the benchmark. "Against Sleeper" and "against the matrix" in the answer table and section 5 are the candidate's gain over the benchmark divided by the benchmark's own MAE on those rows.
6. **Extra results from the review.**
   - A walk-forward median shift (a constant: the median residual of earlier rows) on top of each winner: TE +0.31% (z 8.0, 6/6; +0.93%, z 4.0, against the champion), RB +0.10% (z 2.5), WR +0.08% (z 1.7).
   - Without the final injury-report and status columns: WR (L2+M1)/2 +2.05% (z 8.3) against +2.29%; RB (champion+L2+M1)/3 +1.01% (z 4.0) against +1.15%.

## 1. Protocol

- **Rows.** The store's champion rows (`in_champ` = 1) that were played and have points, Weeks 2–18, 2021–26 (2026 to Week 11): QB 3,165, RB 7,630, WR 12,918, TE 7,701 (31,414). Every variant is scored on exactly these rows.
- **Rolling origin.** Each week is predicted from rows before it. Linear and credibility models refit every week; trees, networks, GLMs and mixed models refit every 4 weeks (Weeks 2, 6, 10, 14). The champion refitted every 4 weeks is 0.07–0.34% worse than the weekly champion (`champ_4w`), so a 4-week variant carries a small handicap.
- **Weights.** The champion's season ramp (`model.ramp_share`) for every variant.
- **Tuning.** Each grid point is refitted at each season's start and scored on that season; the point used for season Y is the best on Y−2 and Y−1. No test season tunes itself.
- **Inputs.** F1 = every usable store column at the position (QB 1,650, RB 1,805, WR 1,732, TE 1,715), read only through `features_store.matrix`. Gaps are filled with the training mean (trees read gaps as gaps). Nothing is dropped by hand; the fit weights the columns.
- **Scoring.** d = |champion miss| − |variant miss| by row; a season's mean and its SE clustered by game; the pooled gain weights seasons equally. "Won or tied" counts seasons with z ≥ −1.
- **Tie rule.** Variants within 1 SE of the best (paired, on the direct comparison) go to the simpler one. The pairwise tables are from `score.py pairs`.

## 2. Controls

Both passed before any candidate was fitted (`.cache/bakeoff/controls_<pos>.json`).

- `champ` against itself: exactly 0.
- `champ_fs` (the champion refitted from the store's legacy columns by this harness): largest difference 7e-12 on any of the 31,414 rows; none over 1e-9.

The first attempt failed by up to 7 points. The harness had assumed a flat 0.7 for past seasons; the champion's ramp shares the remainder among them. It now calls `model.ramp_share`.

## 3. Benchmarks (the champion without ranks)

| Position | Champion MAE | Sleeper against it | Matrix against it (rows with one) |
|---|---|---|---|
| QB | 7.847 | −0.04% (z 0.0) | −0.11% (z −0.2) |
| RB | 4.608 | **+0.97% (z 1.6)** | **+2.07% (z 4.1)** |
| WR | 4.617 | −2.33% (z −5.2) | +0.36% (z 1.2) |
| TE | 3.030 | −3.93% (z −6.0) | −1.07% (z −2.1) |

Plus means the benchmark beats the champion. Without ranks the champion trails both at RB.

## 4. What each family did

Gains are against the champion, pooled.

### Regularised linear
- **L2, median regression with a ridge penalty on every column,** is the best single model: QB −2.18%, RB +0.09%, WR **+1.96% (z 7.5)**, TE −0.26%.
- L1 (ridge + median shift) is worse everywhere: fitting the median directly beats fitting the mean and shifting.
- L3 (elastic net) is the best single model at RB (+0.45%, z 1.3) and TE (+0.42%, z 1.3); it keeps few columns.
- L4 (a penalty per column group), L5 (interactions), L6 (principal components) and L7 (median fit with an elastic-net penalty, second wave) add nothing over L2 or L3.
- The first grids ended at their strongest penalty. Wider grids (L1b, L2b, L3b, second wave) did not help: the fits want about as much shrinkage as the first grids' top.

### Actuarial
- **A4, Bühlmann credibility on L2's residuals,** is level with L2 (WR +1.95%). A3, the champion's 30-game player effect on the same residuals, is the same or slightly worse.
- A1 (frequency × severity), A2 (Tweedie), A5 (log-points median) lose by 2–21%: the log link explodes on thin rows, and stronger penalties (A2b, A5b, QB only) bring them back to −3%, not to level.
- A6 (hurdle for low projections) is worse than L2 alone.

### Hierarchical and Bayesian
- H1 (random intercept and slope per player), H2 (player, team-season, opponent-season), H5 (RB, WR and TE pooled with a deviation per position) all lose to L2.
- H3 (a Kalman level on L2's residuals) lost because it added the mean miss of a median fit to every player. Centred (H3c, second wave) it is level with L2.
- H4 (the frequency model with filtered shares) was not built: A1, its base, lost by 4–13%.

### Machine learning
- **M1, boosted trees with an absolute-error objective:** QB −1.61%, RB +0.08%, WR **+1.63% (z 5.9)**, TE −0.04%. Refitted weekly: QB −1.13%, RB +0.59% (z 1.5), TE −0.04%.
- M2 (trees on L2's residual) is level with M1. M3 (monotone), M4 (extra trees) were run for QB only and lost (−1.5%).
- Networks lost badly: M5 −7.7% (QB) and −8.4% (TE); M6 (with embeddings) −8.1% (QB).

### Ensembles
- E1 (plain average of the champion and each season's best member of the four families), E2 (weights by least absolute deviation on the last 6,000 earlier rows, `max_rows`; corrected from "earlier weeks"), E3 (E2 fitted on each side of three splits), E4 (average of L2 and M1).
- Second wave, to price the cheapest exports: E5 (champion + L2), E6 (champion + L2 + M1), plain averages.

| | QB | RB | WR | TE |
|---|---|---|---|---|
| E1 | −0.35 | +1.12 (z 3.9) | +2.28 (z 11.0) | +0.70 (z 2.6) |
| E2 | +0.08 | +1.18 (z 5.1) | +2.27 (z 10.3) | +0.73 (z 2.9) |
| E3 | +0.14 | **+1.36 (z 5.7)** | +2.38 (z 10.9) | +0.73 (z 2.9) |
| E4 | −1.24 | +0.66 (z 1.8) | **+2.29 (z 9.2)** | +0.30 (z 0.9) |
| E5 (2nd wave) | +0.20 | +0.96 (z 4.9) | +1.80 (z 13.3) | +0.46 (z 2.5) |
| E6 (2nd wave) | +0.11 | +1.15 (z 4.6) | +2.18 (z 12.8) | **+0.63 (z 2.8)** |

The members miss in different places. At RB the champion, L2 and M1 are each level with one another, and their average is 1.15% better than any of them.

## 5. Winner by position

### QB: keep the champion
Forty variants; none is better by 1 SE. The best blend is +0.20% (z 0.5). On F1 every single model loses 1–4%: 3,165 rows cannot weight 1,650 columns, and `L2-new` (the champion's columns only, median fit) is −0.21%. More columns do not help QB.

### RB: E3, the context stack
- +1.36% (z 5.7), every season, 2026 +1.90% (z 2.6).
- It beats the next blends on the direct comparison: E2 by 0.17% (z 2.8), E6 by 0.21% (z 2.1), E1 by 0.24% (z 2.6). No tie to break.
- Where it gains: backs who aren't the lead (+2.64%, z 7.1), champion number under 6 (+3.17%, z 6.5), a QB change (+3.36%, z 3.3), a teammate out (+1.64%, z 3.9), returners (+2.05%, z 2.0). Starters at 10+ are level (+0.25%).
- Rank correlation within a week 0.679 → 0.690.
- **It is still 0.70% behind the matrix** (z −1.5) and only level with Sleeper (+0.38%, z 0.7).
- Cheaper choice: **E6** (+1.15%, z 4.6, 6/6) gives up 0.21% and needs three models and no fitted weights. It trails the matrix by more: 0.93% (z −2.1; behind in 2021–25, ahead in 2026). E3 trails it by 0.69% (z −1.5).
- Registered variants only, honest selection gives +1.20% (z 6.1).

### WR: E4, the average of L2 and M1
- +2.29% (z 9.2), every season, 2026 +2.55% (z 3.6).
- E3 is the lowest error (+2.38%). *Corrected:* E3 beats E4 by 0.09% at z 1.01 clustered by game (1.04 by team-game). That is not within 1 SE, so read literally the tie rule gives **E3**. E4 vs E3 is the owner's decision: E4 is far simpler to export (no champion, no fitted weights, no per-player state).
- The simplest option, one linear model, is `L2-scheme` (L2 without the scheme columns): +2.15% (z 8.3). E4 beats it by 0.14% (z 1.2) and E3 by 0.23% (z 2.1).
- Where it gains: a teammate out (+3.13%, z 6.7), the first games of a season (+2.54%, z 4.8), not the lead (+3.27%), rookies (+1.30%). Starters at 10+ level (+0.25%).
- The gain is the new inputs: L2 on the champion's own columns (`L2-new`) is −0.03%.

### TE: a weak candidate (E6, the average of the champion, L2 and M1)
- *Corrected headline:* honest selection, the figure the registry names, is **+0.14% (z 0.5)**; on registered variants only +0.25% (z 1.0). E6 is a second-wave pick. Read TE as a sound-and-not-harmful candidate, not a 2-SE win.
- E6: +0.63% (z 2.8), every season (6/6), 2026 +1.05% (z 1.8). Registered E1: +0.70% (z 2.6). Champion + L3 + M1: +0.84% (z 3.8).
- E2 and E3 are the lowest (+0.73%); E1 and E6 are within 1 SE of them (z 0.3 and 0.8), and E6 is the simplest of the four. E6 is second wave; E1, registered, gives the same verdict at +0.70% (z 2.6).
- **The weakest of the three wins.** It passes z ≥ 2 with 6 of 6 seasons (corrected from 5 of 6), not z ≥ 3, and the honest selection figure (section 8) is only +0.14%. Gains are spread thin: no event subset reaches 2 SE.

## 6. Checks on the winners

### Calibration (a flaw to fix in Phase 4)
The blends sit above the median. Share of results under the number: RB E3 52.4% (champion 48.7%), WR E4 51.8% (49.7%), TE E6 56.4% (49.1%); for numbers under 6, TE 58.8%. An average of medians and trees isn't a median. The error is lower anyway, but a median shift after the blend is untested and may add a little.

### Leak sanity
No gain is over 5%. L2's WR coefficients were traced anyway (`trace.py`, `.cache/bakeoff/trace_WR_L2.md`): they are diffuse (the largest is 0.13 points a standard deviation). The top inputs are the position room's availability shares, last game's snap share, the champion's volume inputs, and kickoff-return windows. The return columns are real: this league scores return yards, and the champion has no return input.

### Scheme columns
They add nothing. `L2-scheme` against L2: QB −0.12% worse, RB +0.18%, WR +0.19% (z 3.7), TE +0.11% better without them. The champion's columns plus the scheme columns (`L2F0+scheme`) lose 0.6–0.9% to the champion.

### History against live
History holds closing lines, as-played weather, last week's PFR stats and the final injury report; a live build early in the week has less. Each row is L2 refitted without that column set, so the drop is the most the set can be worth (L2's gain on the champion, pooled):

| L2 without | RB | WR | TE |
|---|---|---|---|
| nothing (L2) | +0.09 | +1.96 | −0.26 |
| lines and what is built on them | −0.10 | +1.93 | −0.34 |
| weather | +0.09 | +1.91 | −0.28 |
| PFR-only columns | +0.09 | +1.96 | −0.26 |
| injury-report and status columns | −0.47 | +1.61 | −0.75 |

- Lines, weather and PFR are worth at most 0.2%: the wins don't rest on closing lines.
- The report and status columns are worth 0.35–0.56%. A build before the week's final report would give up part of that; the champion's own status inputs have the same exposure, so the comparison is fair, but the absolute error on a Wednesday is higher than these tables say.
- Run on L2 (a member of every winner), not on the blends themselves. QB wasn't run: no winner there.

### Refit frequency
The blends mix weekly members (champion, L2) with 4-week members (M1, L3). Weekly L3 scores the same as the 4-week one (RB +0.44%, TE +0.41%). Weekly M1 is 0.5% better at RB and QB and the same at TE, so blends on weekly trees should be level or a little better than these tables; that wasn't run.

## 7. What exporting takes

Measured with `export.py`: fit on every graded row, write JSON, score 600 rows (more than a week at one position) in pure Python, compare with the fitting library.

| Piece | Size (gzip) | 600 rows, pure Python | Fit | Difference |
|---|---|---|---|---|
| L2, WR (1,722 columns: fill, mean, sd, coefficient) | 180 KB (74 KB) | 0.17 s | 41 s | 8e-14 |
| L2, RB / TE | 188 / 179 KB (77 / 73 KB) | 0.13 / 0.11 s | 17 / 15 s | 6e-14 |
| M1, WR (400 trees, 15 leaves) | 429 KB (139 KB) | 0.14 s | 24 s | 0 |
| M1, RB (400 trees, 15 leaves) | 433 KB (137 KB) | 0.12 s | 17 s | 0 |
| M1, TE (200 trees, 7 leaves) | 123 KB (31 KB) | 0.03 s | 7 s | 0 |

- **WR (E4):** two data files, about 610 KB (215 KB gzipped), a third of a second a week. The scorers are 10 and 15 lines of standard library (`export.score_row`, `export.score_trees`, tested).
- **TE (E6):** the same two files plus the champion's number, which the build already has.
- **RB (E3):** the champion, an elastic net (a short coefficient list), the tree file, a pooled ridge (one coefficient list for RB), six weight vectors of five numbers, and A4. **A4 needs state:** each player's walk-forward L2 residuals and the credibility constants, written by the weekly fit. That is the one piece that isn't a plain file of coefficients. E6 at RB avoids it for 0.21%.
- **The real cost is the inputs, not the scorer.** Every winner reads the store's 1,700–1,800 columns for the live week. Fitting needs numpy, scikit-learn or LightGBM, in the separate weekly job the owner approved; the build only scores.
- The mean (`mean_pts`), ranges and factor tables were not evaluated. A blend with trees has no per-factor table in the page's present form.

## 8. Honest selection (nested)

Each season uses the variant that was best on the test seasons before it (2021: the champion), across everything on disk, second wave included.

| Position | Nested gain | z | Picks 2022 → 2026 |
|---|---|---|---|
| QB | −0.09% | −0.3 | E5, E5, E5, E5, E3 |
| RB | +1.15% | 5.5 | E6, E6, E6, E3, E3 |
| WR | +1.84% | 9.3 | E1, E3, E3, E3, E3 |
| TE | +0.14% | 0.5 | L3b, L3, L3, E1, E2 |

This is what picking by past results would have delivered, with 2021 at 0 by construction. RB and WR hold. TE's gain mostly goes: its early picks were single models that then lost.

## 9. Deviations and what is unfinished

- **Not run at every position (compute):** M3 and M4 (QB only), M5 (QB and TE), M6 (QB; the TE run was stopped), A2b and A5b (QB), weekly L3 and weekly M1 at WR. All lost where run, bar the weekly variants (section 6).
- **H4** not built (above). **H2 and M6** have no play-caller identities; they use team-season.
- **Week 1** has no side table: the champion has no Week 1 numbers to compare with.
- **E1–E3 members** come from the first wave's variants, with one correction: `family_members` made L7 eligible when E ran (it was never picked). L3b and H3c were not eligible (their names are not a letter and digits).
- **E1–E3 at RB and WR** use the bug-fixed A4 re-run.
- **M3** uses scikit-learn's histogram boosting: LightGBM refuses monotone constraints with an absolute-error objective.
- **A4** was re-run after a bug (its between-player variance was biased below 0, so it had no effect).
- **Store code changed:** `scripts/dev/fs_store_report.py labels()` now filters `y_played == 1` (the owed T9 fix). Nothing else outside `scripts/dev/bakeoff/`, `tests/test_bakeoff.py` and `reports/`.

## 10. Reproduce

- Setup, controls, batches, tables: `reports/foundation_status.md`, Phase 3.
- Tables: `.cache/venv/bin/python scripts/dev/bakeoff/score.py && .cache/venv/bin/python scripts/dev/bakeoff/report.py`.
- Pairwise: `score.py pairs WR E3 E4 E6 L2-scheme`. Views: `views.py RB E3 E2 E6`. Export: `export.py WR L2`, `export.py WR M1`.

## 11. Every variant

Gain % is against the champion on identical rows (+ = better than the champion); z is the pooled gain over its SE. `champ_fs` is the control. `sleeper` and `matrix` are benchmarks on the rows that have one (+ = the benchmark beats the champion). `_wk` = refitted weekly. `L2-x` = L2 without column set x. The second table per position is the grid point chosen for each season.

<!-- tables -->
### QB

| Variant | MAE | Champion MAE | Gain % | z | Won or tied | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2026 z | Rows |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| champ_4w | 7.8523 | 7.8468 | -0.07 | -0.6 | 5/6 | +0.37 | -0.03 | -0.16 | +0.14 | -0.13 | -0.62 | -1.7 | 3165 |
| champ_fs | 7.8468 | 7.8468 | -0.00 | -1.0 | 5/6 | +0.00 | -0.00 | +0.00 | -0.00 | +0.00 | -0.00 | -0.7 | 3165 |
| L1 | 8.0350 | 7.8468 | -2.40 | -3.0 | 3/6 | -1.41 | -1.43 | -1.96 | -2.75 | -6.78 | -0.04 | -0.0 | 3165 |
| L2 | 8.0178 | 7.8468 | -2.18 | -2.8 | 4/6 | -1.31 | -0.31 | -1.12 | -1.95 | -7.62 | -0.67 | -0.3 | 3165 |
| L3 | 8.1367 | 7.8468 | -3.70 | -4.9 | 2/6 | -11.88 | -5.00 | -0.87 | -2.14 | -2.93 | +0.80 | +0.5 | 3165 |
| L4 | 7.9311 | 7.8468 | -1.08 | -1.8 | 4/6 | -1.84 | +0.81 | -0.90 | -2.28 | -2.65 | +0.56 | +0.6 | 3165 |
| L5 | 7.9758 | 7.8468 | -1.64 | -2.2 | 4/6 | -0.98 | -0.03 | -0.67 | -1.70 | -6.71 | +0.30 | +0.2 | 3165 |
| L6 | 8.2881 | 7.8468 | -5.63 | -6.1 | 1/6 | -10.06 | -4.81 | -0.88 | -6.41 | -8.77 | -2.56 | -1.2 | 3165 |
| A1 | 8.8487 | 7.8468 | -12.77 | -9.4 | 0/6 | -30.09 | -11.50 | -8.65 | -9.91 | -7.82 | -8.00 | -2.3 | 3165 |
| A2 | 8.7942 | 7.8468 | -12.07 | -9.7 | 0/6 | -27.41 | -11.88 | -8.38 | -9.63 | -6.51 | -8.14 | -2.4 | 3165 |
| A3 | 8.0308 | 7.8468 | -2.35 | -3.0 | 4/6 | -1.59 | -0.99 | -0.69 | -2.29 | -7.96 | -0.48 | -0.2 | 3165 |
| A4 | 8.0178 | 7.8468 | -2.18 | -2.8 | 4/6 | -1.31 | -0.31 | -1.12 | -1.95 | -7.62 | -0.67 | -0.3 | 3165 |
| A5 | 9.5209 | 7.8468 | -21.34 | -12.7 | 0/6 | -24.11 | -18.49 | -18.80 | -21.39 | -21.80 | -23.06 | -4.6 | 3165 |
| A6 | 8.0730 | 7.8468 | -2.88 | -3.7 | 3/6 | -2.38 | -1.21 | -1.60 | -2.56 | -7.69 | -1.75 | -0.9 | 3165 |
| H1 | 8.0711 | 7.8468 | -2.86 | -3.5 | 2/6 | -2.61 | -1.45 | -2.35 | -2.72 | -6.66 | -1.29 | -0.5 | 3165 |
| H2 | 8.1328 | 7.8468 | -3.65 | -4.3 | 1/6 | -2.60 | -3.88 | -2.35 | -3.98 | -7.07 | -2.03 | -0.8 | 3165 |
| H3 | 8.0177 | 7.8468 | -2.18 | -2.8 | 4/6 | -1.31 | -0.83 | -0.93 | -2.23 | -7.84 | +0.13 | +0.1 | 3165 |
| M1 | 7.9731 | 7.8468 | -1.61 | -2.2 | 4/6 | -1.75 | -0.49 | -1.36 | -0.43 | -3.69 | -1.86 | -1.0 | 3165 |
| M2 | 8.0343 | 7.8468 | -2.39 | -3.0 | 3/6 | -2.29 | -1.34 | -0.74 | -2.06 | -7.01 | -0.81 | -0.4 | 3165 |
| M3 | 7.9649 | 7.8468 | -1.51 | -2.1 | 4/6 | -3.26 | -1.50 | -0.29 | -0.82 | -2.38 | -0.72 | -0.4 | 3165 |
| M4 | 7.9624 | 7.8468 | -1.47 | -2.2 | 4/6 | -0.03 | -0.98 | -0.14 | -1.42 | -4.51 | -1.75 | -1.1 | 3165 |
| M5 | 8.4539 | 7.8468 | -7.74 | -7.3 | 0/6 | -6.46 | -6.21 | -6.33 | -8.82 | -14.09 | -4.44 | -1.5 | 3165 |
| M6 | 8.4794 | 7.8468 | -8.06 | -7.5 | 0/6 | -6.70 | -6.76 | -7.51 | -10.10 | -12.77 | -4.51 | -1.5 | 3165 |
| E1 | 7.8746 | 7.8468 | -0.35 | -0.6 | 5/6 | +0.22 | +1.33 | +0.85 | -0.69 | -4.58 | +0.86 | +0.7 | 3165 |
| E2 | 7.8402 | 7.8468 | +0.08 | +0.2 | 5/6 | -0.42 | +1.71 | +1.44 | -0.25 | -1.77 | -0.05 | -0.1 | 3165 |
| E3 | 7.8354 | 7.8468 | +0.14 | +0.3 | 5/6 | -0.34 | +1.86 | +1.33 | -0.25 | -1.70 | +0.14 | +0.2 | 3165 |
| E4 | 7.9443 | 7.8468 | -1.24 | -1.8 | 5/6 | -0.87 | +0.39 | -0.48 | -0.74 | -5.09 | -0.56 | -0.3 | 3165 |
| NESTED | 7.8538 | 7.8468 | -0.09 | -0.3 | 5/6 | +0.00 | +1.76 | +1.06 | -0.24 | -3.11 | +0.14 | +0.2 | 3165 |
| A2b | 8.0813 | 7.8468 | -2.99 | -3.8 | 2/6 | -1.44 | -1.96 | -3.20 | -2.34 | -6.88 | -2.13 | -1.0 | 3165 |
| A5b | 8.1272 | 7.8468 | -3.57 | -4.2 | 2/6 | -2.43 | -1.41 | -2.36 | -4.32 | -8.21 | -2.57 | -1.0 | 3165 |
| E5 | 7.8314 | 7.8468 | +0.20 | +0.5 | 5/6 | +1.12 | +1.76 | +1.06 | -0.24 | -3.11 | +0.67 | +0.6 | 3165 |
| E6 | 7.8378 | 7.8468 | +0.11 | +0.2 | 5/6 | +0.77 | +1.84 | +0.89 | +0.02 | -2.89 | +0.16 | +0.1 | 3165 |
| H3c | 8.0149 | 7.8468 | -2.14 | -2.8 | 4/6 | -1.31 | -0.85 | -0.91 | -2.26 | -7.67 | +0.20 | +0.1 | 3165 |
| L1b | 8.0466 | 7.8468 | -2.55 | -3.1 | 2/6 | -0.97 | -2.47 | -1.96 | -2.75 | -7.15 | -0.04 | -0.0 | 3165 |
| L2-new | 7.8636 | 7.8468 | -0.21 | -0.6 | 5/6 | +0.03 | +0.30 | +0.78 | -1.22 | -0.62 | -0.51 | -0.7 | 3165 |
| L2-scheme | 8.0271 | 7.8468 | -2.30 | -3.0 | 5/6 | -1.37 | -0.61 | -0.90 | -1.55 | -8.48 | -0.78 | -0.4 | 3165 |
| L2F0+scheme | 8.1308 | 7.8468 | -3.62 | -5.5 | 1/6 | -3.87 | -4.81 | -4.60 | -3.30 | -4.44 | -0.83 | -0.6 | 3165 |
| L2b | 8.0178 | 7.8468 | -2.18 | -2.8 | 4/6 | -1.31 | -0.31 | -1.12 | -1.95 | -7.62 | -0.67 | -0.3 | 3165 |
| L3_wk | 8.0688 | 7.8468 | -2.83 | -3.9 | 2/6 | -8.39 | -5.77 | -0.92 | -2.05 | -2.72 | +2.81 | +1.5 | 3165 |
| L3b | 7.8771 | 7.8468 | -0.39 | -0.8 | 5/6 | +0.62 | -1.37 | +0.52 | -0.49 | -1.05 | -0.64 | -0.5 | 3165 |
| L7 | 7.9708 | 7.8468 | -1.58 | -2.4 | 3/6 | -2.39 | -1.63 | -0.14 | -2.05 | -2.89 | -0.33 | -0.3 | 3165 |
| M1_wk | 7.9358 | 7.8468 | -1.13 | -1.6 | 5/6 | -0.91 | -0.78 | -0.31 | +0.12 | -3.45 | -1.46 | -0.8 | 3165 |
| matrix | 7.9219 | 7.9128 | -0.11 | -0.2 | 3/6 | -3.21 | -0.74 | +2.22 | +1.26 | -0.75 | +0.62 | +0.7 | 2918 |
| sleeper | 7.8497 | 7.8468 | -0.04 | -0.0 | 4/6 | -5.97 | -3.47 | +4.68 | +3.29 | -0.05 | +1.29 | +0.8 | 3165 |

Chosen grid point per season (2021-26), in the registry's key order:

| Variant | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| L1 | 10000 | 10000 | 10000 | 10000 | 10000 | 10000 |
| L2 | 1000 | 1000 | 1000 | 1000 | 1000 | 1000 |
| L3 | 0.3,0.9 | 0.3,0.9 | 0.3,0.9 | 0.3,0.9 | 0.3,0.9 | 0.3,0.9 |
| L5 | 1000 | 1000 | 1000 | 1000 | 1000 | 1000 |
| L6 | 30,0.95 | 30,0.8 | 30,0.8 | 30,0.8 | 30,0.8 | 300,0.9 |
| A1 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| A2 | 1.0,1.8 | 1.0,1.8 | 1.0,1.8 | 1.0,1.8 | 1.0,1.8 | 1.0,1.8 |
| A5 | 300 | 300 | 300 | 300 | 300 | 300 |
| A6 | 0.01 | 0.001 | 0.001 | 0.001 | 0.001 | 0.001 |
| M1 | 7,50,200 | 15,50,200 | 15,50,200 | 7,50,200 | 15,150,200 | 15,150,800 |
| M2 | 7,150,50 | 15,50,50 | 15,50,50 | 7,150,50 | 7,150,50 | 15,150,400 |
| M3 | 7,50,100 | 7,50,100 | 7,50,200 | 7,150,100 | 7,50,200 | 7,50,400 |
| M4 | 0.333,10 | 0.333,10 | 0.333,10 | 0.333,50 | 0.333,10 | 0.333,10 |
| M5 | 0.2,[32, 16] | 0.2,[32, 16] | 0.2,[32, 16] | 0.2,[32, 16] | 0.2,[32, 16] | 0.2,[32, 16] |
| M6 | 0.2,[32, 16] | 0.2,[32, 16] | 0.2,[32, 16] | 0.2,[32, 16] | 0.2,[32, 16] | 0.2,[32, 16] |
| A2b | 100.0,1.8 | 100.0,1.8 | 100.0,1.8 | 100.0,1.2 | 100.0,1.2 | 10.0,1.8 |
| A5b | 10000 | 10000 | 10000 | 10000 | 10000 | 10000 |
| L1b | 30000 | 100000 | 10000 | 10000 | 30000 | 10000 |
| L2-new | 10 | 10 | 3 | 3 | 3 | 3 |
| L2-scheme | 1000 | 1000 | 1000 | 1000 | 3000 | 1000 |
| L2F0+scheme | 100 | 30 | 30 | 100 | 100 | 100 |
| L2b | 1000 | 1000 | 1000 | 1000 | 1000 | 1000 |
| L3_wk | 0.3,0.9 | 0.3,0.9 | 0.3,0.9 | 0.3,0.9 | 0.3,0.9 | 0.3,0.9 |
| L3b | 1.0,1.0 | 1.0,1.0 | 1.0,0.9 | 1.0,0.9 | 1.0,1.0 | 0.6,1.0 |
| L7 | 0.16,0.5 | 0.16,0.5 | 0.08,0.9 | 0.04,0.9 | 0.04,0.9 | 0.04,0.9 |
| M1_wk | 7,50,200 | 15,50,200 | 15,50,200 | 7,50,200 | 15,150,200 | 15,150,800 |

### RB

| Variant | MAE | Champion MAE | Gain % | z | Won or tied | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2026 z | Rows |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| champ_4w | 4.6180 | 4.6083 | -0.21 | -1.7 | 3/6 | -0.86 | +0.26 | +0.02 | -0.28 | +0.03 | -0.36 | -1.5 | 7630 |
| champ_fs | 4.6083 | 4.6083 | -0.00 | -0.6 | 5/6 | -0.00 | -0.00 | -0.00 | +0.00 | -0.00 | -0.00 | -0.5 | 7630 |
| L1 | 4.6421 | 4.6083 | -0.74 | -1.7 | 5/6 | -0.56 | -0.55 | -0.33 | -1.43 | -0.82 | -0.72 | -0.6 | 7630 |
| L2 | 4.6043 | 4.6083 | +0.09 | +0.2 | 5/6 | -0.54 | +0.64 | +0.02 | -1.07 | +1.13 | +0.31 | +0.3 | 7630 |
| L3 | 4.5874 | 4.6083 | +0.45 | +1.3 | 6/6 | -0.75 | -0.35 | +1.20 | -0.06 | +1.81 | +0.91 | +0.9 | 7630 |
| L4 | 4.5963 | 4.6083 | +0.26 | +0.9 | 6/6 | -0.95 | +0.59 | +0.77 | -0.42 | +1.48 | +0.15 | +0.2 | 7630 |
| L5 | 4.6033 | 4.6083 | +0.11 | +0.3 | 5/6 | -0.37 | +0.77 | +0.14 | -1.02 | +1.11 | -0.01 | -0.0 | 7630 |
| L6 | 4.6623 | 4.6083 | -1.17 | -2.8 | 2/6 | -2.17 | -2.73 | -1.51 | -1.56 | +1.04 | -0.24 | -0.2 | 7630 |
| A1 | 4.8648 | 4.6083 | -5.57 | -7.8 | 1/6 | -11.36 | -8.37 | -3.89 | -6.33 | -1.63 | -1.68 | -0.9 | 7630 |
| A2 | 4.7761 | 4.6083 | -3.64 | -5.6 | 0/6 | -6.09 | -4.42 | -2.28 | -4.04 | -2.57 | -2.28 | -1.2 | 7630 |
| A3 | 4.6111 | 4.6083 | -0.06 | -0.2 | 5/6 | -0.53 | +0.46 | +0.11 | -1.11 | +0.75 | -0.06 | -0.1 | 7630 |
| A4 | 4.6047 | 4.6083 | +0.08 | +0.2 | 5/6 | -0.54 | +0.64 | +0.02 | -1.08 | +1.08 | +0.30 | +0.3 | 7630 |
| A5 | 5.4318 | 4.6083 | -17.87 | -15.3 | 0/6 | -20.80 | -17.89 | -20.08 | -16.78 | -14.03 | -17.76 | -5.4 | 7630 |
| A6 | 4.6203 | 4.6083 | -0.26 | -0.7 | 5/6 | -1.04 | -0.13 | +0.35 | -1.81 | +0.65 | +0.41 | +0.4 | 7630 |
| H1 | 4.6335 | 4.6083 | -0.55 | -1.2 | 4/6 | -0.81 | -1.17 | +0.06 | -1.91 | +0.12 | +0.35 | +0.3 | 7630 |
| H2 | 4.6374 | 4.6083 | -0.63 | -1.4 | 4/6 | -0.81 | -1.23 | -0.00 | -1.97 | -0.20 | +0.35 | +0.3 | 7630 |
| H3 | 4.6694 | 4.6083 | -1.33 | -2.8 | 2/6 | -0.54 | -1.56 | -1.72 | -2.08 | -0.48 | -1.72 | -1.1 | 7630 |
| H5 | 4.6367 | 4.6083 | -0.62 | -1.3 | 3/6 | -0.55 | -1.72 | -1.14 | -1.27 | +0.92 | -0.13 | -0.1 | 7630 |
| M1 | 4.6046 | 4.6083 | +0.08 | +0.2 | 6/6 | -0.78 | +0.76 | +0.22 | -0.81 | +1.21 | -0.09 | -0.1 | 7630 |
| M2 | 4.6105 | 4.6083 | -0.05 | -0.1 | 4/6 | -1.62 | +0.45 | +0.25 | -1.46 | +1.33 | +0.77 | +0.7 | 7630 |
| E1 | 4.5564 | 4.6083 | +1.12 | +3.9 | 6/6 | +0.87 | +1.27 | +0.99 | -0.05 | +2.02 | +1.57 | +1.9 | 7630 |
| E2 | 4.5537 | 4.6083 | +1.18 | +5.1 | 6/6 | +0.83 | +1.56 | +1.00 | +0.28 | +1.84 | +1.55 | +2.1 | 7630 |
| E3 | 4.5457 | 4.6083 | +1.36 | +5.7 | 6/6 | +0.88 | +1.64 | +1.11 | +0.36 | +2.17 | +1.90 | +2.6 | 7630 |
| E4 | 4.5777 | 4.6083 | +0.66 | +1.8 | 6/6 | +0.25 | +1.31 | +0.55 | -0.42 | +1.58 | +0.67 | +0.6 | 7630 |
| NESTED | 4.5554 | 4.6083 | +1.15 | +5.5 | 6/6 | +0.00 | +1.63 | +0.92 | +0.23 | +2.17 | +1.90 | +2.6 | 7630 |
| E5 | 4.5639 | 4.6083 | +0.96 | +4.9 | 6/6 | +1.02 | +1.10 | +0.74 | +0.17 | +1.38 | +1.29 | +2.2 | 7630 |
| E6 | 4.5554 | 4.6083 | +1.15 | +4.6 | 6/6 | +1.12 | +1.63 | +0.92 | +0.23 | +1.72 | +1.20 | +1.6 | 7630 |
| H3c | 4.6027 | 4.6083 | +0.12 | +0.3 | 6/6 | -0.54 | +0.55 | +0.26 | -0.82 | +1.05 | +0.21 | +0.2 | 7630 |
| L1b | 4.6281 | 4.6083 | -0.43 | -1.0 | 5/6 | -0.56 | -0.55 | -0.33 | -0.91 | -0.05 | -0.22 | -0.2 | 7630 |
| L2-lines | 4.6127 | 4.6083 | -0.10 | -0.2 | 5/6 | -0.70 | +0.62 | -0.20 | -1.33 | +0.97 | +0.03 | +0.0 | 7630 |
| L2-new | 4.6044 | 4.6083 | +0.08 | +0.5 | 5/6 | +0.35 | +0.38 | +0.53 | -0.78 | +0.25 | -0.22 | -0.8 | 7630 |
| L2-pfr | 4.6041 | 4.6083 | +0.09 | +0.2 | 5/6 | -0.54 | +0.65 | +0.03 | -1.07 | +1.13 | +0.31 | +0.3 | 7630 |
| L2-report | 4.6297 | 4.6083 | -0.47 | -1.2 | 4/6 | -0.69 | +0.13 | -1.83 | -1.44 | +0.71 | +0.14 | +0.1 | 7630 |
| L2-scheme | 4.5959 | 4.6083 | +0.27 | +0.7 | 5/6 | -0.56 | +0.72 | +0.51 | -0.94 | +1.19 | +0.69 | +0.6 | 7630 |
| L2-weather | 4.6042 | 4.6083 | +0.09 | +0.2 | 5/6 | -0.53 | +0.65 | +0.03 | -1.10 | +1.13 | +0.31 | +0.3 | 7630 |
| L2F0+scheme | 4.6512 | 4.6083 | -0.93 | -3.0 | 2/6 | +0.07 | -2.00 | -1.08 | -1.05 | +0.32 | -1.99 | -2.3 | 7630 |
| L2b | 4.6043 | 4.6083 | +0.09 | +0.2 | 5/6 | -0.54 | +0.64 | +0.02 | -1.07 | +1.13 | +0.31 | +0.3 | 7630 |
| L3_wk | 4.5880 | 4.6083 | +0.44 | +1.3 | 6/6 | -0.65 | -0.17 | +1.08 | +0.13 | +1.47 | +0.83 | +0.8 | 7630 |
| L3b | 4.6033 | 4.6083 | +0.11 | +0.3 | 4/6 | -1.44 | -1.72 | +1.20 | -0.07 | +1.81 | +0.91 | +0.9 | 7630 |
| L7 | 4.6072 | 4.6083 | +0.02 | +0.1 | 3/6 | -1.03 | -0.80 | -0.08 | -0.76 | +1.60 | +1.13 | +1.1 | 7630 |
| M1_wk | 4.5811 | 4.6083 | +0.59 | +1.5 | 6/6 | +0.65 | +1.44 | -0.19 | -0.26 | +1.43 | +0.37 | +0.3 | 7630 |
| matrix | 4.7126 | 4.8122 | +2.07 | +4.1 | 6/6 | +3.86 | +2.58 | +2.60 | +1.72 | +1.67 | +0.04 | +0.0 | 6810 |
| sleeper | 4.5662 | 4.6110 | +0.97 | +1.6 | 5/6 | +1.58 | +1.60 | +2.43 | +2.05 | +0.45 | -2.00 | -1.1 | 7627 |

Chosen grid point per season (2021-26), in the registry's key order:

| Variant | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| L1 | 10000 | 10000 | 10000 | 10000 | 10000 | 10000 |
| L2 | 1000 | 3000 | 3000 | 3000 | 3000 | 3000 |
| L3 | 0.3,0.9 | 0.3,0.9 | 0.3,0.9 | 0.3,0.9 | 0.3,0.9 | 0.3,0.9 |
| L5 | 1000 | 3000 | 3000 | 3000 | 3000 | 3000 |
| L6 | 30,0.8 | 30,0.8 | 300,0.8 | 300,0.8 | 300,0.8 | 30,0.8 |
| A1 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| A2 | 1.0,1.8 | 1.0,1.8 | 1.0,1.8 | 1.0,1.8 | 1.0,1.8 | 1.0,1.8 |
| A5 | 300 | 300 | 300 | 300 | 300 | 300 |
| A6 | 0.001 | 0.001 | 0.001 | 0.001 | 0.001 | 0.001 |
| H5 | 3000,100 | 3000,100 | 3000,100 | 3000,10 | 3000,100 | 3000,100 |
| M1 | 7,150,800 | 7,150,400 | 15,150,200 | 7,150,200 | 7,150,200 | 15,150,400 |
| M2 | 15,50,50 | 7,150,50 | 7,150,50 | 7,50,50 | 7,150,100 | 7,50,200 |
| L1b | 10000 | 10000 | 10000 | 30000 | 30000 | 30000 |
| L2-lines | 1000 | 3000 | 3000 | 3000 | 3000 | 3000 |
| L2-new | 100 | 100 | 100 | 30 | 10 | 3 |
| L2-pfr | 1000 | 3000 | 3000 | 3000 | 3000 | 3000 |
| L2-report | 1000 | 3000 | 1000 | 3000 | 3000 | 3000 |
| L2-scheme | 1000 | 3000 | 3000 | 3000 | 3000 | 3000 |
| L2-weather | 1000 | 3000 | 3000 | 3000 | 3000 | 3000 |
| L2F0+scheme | 100 | 300 | 300 | 300 | 1000 | 1000 |
| L2b | 1000 | 3000 | 3000 | 3000 | 3000 | 3000 |
| L3_wk | 0.3,0.9 | 0.3,0.9 | 0.3,0.9 | 0.3,0.9 | 0.3,0.9 | 0.3,0.9 |
| L3b | 1.0,0.9 | 0.6,1.0 | 0.3,1.0 | 0.3,1.0 | 0.3,0.9 | 0.3,0.9 |
| L7 | 0.08,0.9 | 0.08,0.9 | 0.08,0.5 | 0.04,0.9 | 0.04,0.9 | 0.04,0.9 |
| M1_wk | 7,150,800 | 7,150,400 | 15,150,200 | 7,150,200 | 7,150,200 | 15,150,400 |

### WR

| Variant | MAE | Champion MAE | Gain % | z | Won or tied | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2026 z | Rows |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| champ_4w | 4.6325 | 4.6168 | -0.34 | -4.2 | 2/6 | -0.83 | -0.58 | -0.06 | -0.04 | -0.23 | -0.28 | -1.7 | 12918 |
| champ_fs | 4.6168 | 4.6168 | +0.00 | +0.1 | 5/6 | -0.00 | -0.00 | +0.00 | +0.00 | -0.00 | -0.00 | -1.4 | 12918 |
| L1 | 4.5488 | 4.6168 | +1.47 | +4.6 | 6/6 | +2.02 | +0.69 | +0.79 | +0.51 | +2.98 | +1.83 | +2.2 | 12918 |
| L2 | 4.5262 | 4.6168 | +1.96 | +7.5 | 6/6 | +2.64 | +1.14 | +0.87 | +1.44 | +3.57 | +2.09 | +3.0 | 12918 |
| L3 | 4.5357 | 4.6168 | +1.76 | +6.9 | 6/6 | +1.67 | +1.47 | +1.06 | +1.40 | +2.51 | +2.41 | +4.0 | 12918 |
| L4 | 4.5563 | 4.6168 | +1.31 | +5.9 | 6/6 | +1.18 | +0.36 | +0.13 | +1.84 | +2.05 | +2.25 | +3.2 | 12918 |
| L5 | 4.5266 | 4.6168 | +1.95 | +7.5 | 6/6 | +2.57 | +1.16 | +0.99 | +1.50 | +3.48 | +2.01 | +2.9 | 12918 |
| L6 | 4.5807 | 4.6168 | +0.78 | +2.7 | 6/6 | +1.51 | -0.45 | -0.31 | +0.37 | +2.64 | +0.91 | +1.1 | 12918 |
| A1 | 4.7167 | 4.6168 | -2.16 | -4.5 | 4/6 | -9.78 | -2.63 | +0.68 | -0.60 | +0.62 | -0.90 | -0.9 | 12918 |
| A2 | 4.6495 | 4.6168 | -0.71 | -1.7 | 4/6 | -4.13 | -2.05 | -0.04 | +0.34 | +1.55 | +0.23 | +0.2 | 12918 |
| A3 | 4.5315 | 4.6168 | +1.85 | +6.7 | 6/6 | +2.60 | +0.88 | +0.78 | +1.47 | +3.48 | +1.85 | +2.4 | 12918 |
| A4 | 4.5270 | 4.6168 | +1.95 | +7.4 | 6/6 | +2.64 | +1.05 | +0.84 | +1.52 | +3.60 | +2.01 | +2.9 | 12918 |
| A5 | 5.0687 | 4.6168 | -9.79 | -13.0 | 0/6 | -12.96 | -12.90 | -12.87 | -6.91 | -5.20 | -7.87 | -3.8 | 12918 |
| A6 | 4.5910 | 4.6168 | +0.56 | +2.0 | 6/6 | +0.84 | -0.37 | +0.82 | +0.61 | +1.20 | +0.27 | +0.4 | 12918 |
| H1 | 4.5626 | 4.6168 | +1.17 | +3.6 | 6/6 | +0.90 | +0.11 | +1.58 | +0.41 | +2.60 | +1.48 | +1.7 | 12918 |
| H2 | 4.5626 | 4.6168 | +1.17 | +3.6 | 6/6 | +0.90 | +0.11 | +1.58 | +0.41 | +2.60 | +1.48 | +1.7 | 12918 |
| H3 | 4.6017 | 4.6168 | +0.33 | +0.9 | 4/6 | +2.64 | -2.33 | -0.79 | +0.39 | +0.93 | +1.02 | +1.0 | 12918 |
| H5 | 4.5603 | 4.6168 | +1.22 | +3.6 | 6/6 | +1.32 | -0.62 | +1.26 | +0.05 | +2.58 | +2.75 | +3.2 | 12918 |
| M1 | 4.5417 | 4.6168 | +1.63 | +5.9 | 6/6 | +1.71 | +0.92 | +1.39 | +0.99 | +2.60 | +2.15 | +2.6 | 12918 |
| M2 | 4.5411 | 4.6168 | +1.64 | +5.8 | 6/6 | +1.30 | +0.42 | +1.39 | +1.44 | +3.18 | +2.13 | +2.8 | 12918 |
| E1 | 4.5116 | 4.6168 | +2.28 | +11.0 | 6/6 | +2.92 | +1.21 | +1.89 | +1.80 | +3.43 | +2.42 | +4.1 | 12918 |
| E2 | 4.5120 | 4.6168 | +2.27 | +10.3 | 6/6 | +2.81 | +1.49 | +1.82 | +1.71 | +3.48 | +2.31 | +3.7 | 12918 |
| E3 | 4.5068 | 4.6168 | +2.38 | +10.9 | 6/6 | +2.88 | +1.52 | +1.93 | +1.83 | +3.63 | +2.51 | +3.9 | 12918 |
| E4 | 4.5109 | 4.6168 | +2.29 | +9.2 | 6/6 | +2.83 | +1.48 | +1.60 | +1.69 | +3.59 | +2.55 | +3.6 | 12918 |
| NESTED | 4.5320 | 4.6168 | +1.84 | +9.3 | 6/6 | +0.00 | +1.21 | +1.93 | +1.83 | +3.63 | +2.51 | +3.9 | 12918 |
| E5 | 4.5335 | 4.6168 | +1.80 | +13.3 | 6/6 | +2.25 | +1.30 | +1.23 | +1.32 | +2.61 | +2.09 | +5.6 | 12918 |
| E6 | 4.5162 | 4.6168 | +2.18 | +12.8 | 6/6 | +2.68 | +1.58 | +1.71 | +1.57 | +2.99 | +2.52 | +5.1 | 12918 |
| H3c | 4.5360 | 4.6168 | +1.75 | +6.1 | 6/6 | +2.64 | -0.14 | +0.83 | +1.53 | +3.47 | +2.14 | +2.7 | 12918 |
| L1b | 4.5571 | 4.6168 | +1.29 | +4.7 | 6/6 | +0.80 | +0.28 | +1.03 | +0.69 | +2.95 | +2.02 | +2.8 | 12918 |
| L2-lines | 4.5276 | 4.6168 | +1.93 | +7.3 | 6/6 | +2.67 | +1.14 | +0.78 | +1.44 | +3.52 | +2.03 | +2.9 | 12918 |
| L2-new | 4.6184 | 4.6168 | -0.03 | -0.3 | 4/6 | +0.79 | -0.43 | -0.35 | +0.10 | -0.28 | -0.08 | -0.5 | 12918 |
| L2-pfr | 4.5262 | 4.6168 | +1.96 | +7.5 | 6/6 | +2.64 | +1.14 | +0.86 | +1.45 | +3.57 | +2.09 | +3.0 | 12918 |
| L2-report | 4.5425 | 4.6168 | +1.61 | +6.1 | 6/6 | +2.27 | +0.91 | +0.47 | +1.03 | +3.16 | +1.78 | +2.5 | 12918 |
| L2-scheme | 4.5174 | 4.6168 | +2.15 | +8.3 | 6/6 | +2.86 | +1.32 | +1.20 | +1.50 | +3.65 | +2.35 | +3.3 | 12918 |
| L2-weather | 4.5286 | 4.6168 | +1.91 | +7.3 | 6/6 | +2.43 | +1.13 | +0.84 | +1.43 | +3.55 | +2.08 | +3.0 | 12918 |
| L2F0+scheme | 4.6448 | 4.6168 | -0.61 | -3.1 | 2/6 | +0.54 | -1.20 | -0.70 | -0.37 | -0.45 | -1.47 | -3.2 | 12918 |
| L2b | 4.5262 | 4.6168 | +1.96 | +7.5 | 6/6 | +2.64 | +1.14 | +0.87 | +1.44 | +3.57 | +2.09 | +3.0 | 12918 |
| L3b | 4.5755 | 4.6168 | +0.89 | +3.7 | 6/6 | +0.55 | -0.06 | +1.06 | +0.76 | +1.17 | +1.88 | +3.0 | 12918 |
| L7 | 4.5444 | 4.6168 | +1.57 | +6.1 | 6/6 | +1.31 | +1.18 | +0.13 | +1.16 | +3.31 | +2.29 | +3.1 | 12918 |
| matrix | 4.8579 | 4.8756 | +0.36 | +1.2 | 5/6 | +0.44 | -3.22 | +2.10 | +1.53 | +1.05 | +0.31 | +0.3 | 11099 |
| sleeper | 4.7242 | 4.6168 | -2.33 | -5.2 | 2/6 | -5.75 | -1.56 | -0.63 | -0.32 | -3.23 | -2.32 | -1.8 | 12918 |

Chosen grid point per season (2021-26), in the registry's key order:

| Variant | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| L1 | 10000 | 10000 | 10000 | 10000 | 10000 | 10000 |
| L2 | 1000 | 3000 | 3000 | 3000 | 3000 | 3000 |
| L3 | 0.3,0.9 | 0.3,0.9 | 0.3,0.9 | 0.3,0.5 | 0.1,0.9 | 0.3,0.5 |
| L5 | 1000 | 3000 | 3000 | 3000 | 3000 | 3000 |
| L6 | 30,0.8 | 300,0.8 | 300,0.8 | 300,0.8 | 30,0.8 | 30,0.8 |
| A1 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| A2 | 1.0,1.8 | 1.0,1.8 | 1.0,1.8 | 1.0,1.8 | 1.0,1.8 | 1.0,1.8 |
| A5 | 300 | 300 | 300 | 300 | 300 | 300 |
| A6 | 0.001 | 0.001 | 0.001 | 0.001 | 0.001 | 0.001 |
| H5 | 3000,100 | 3000,100 | 3000,100 | 3000,10 | 3000,100 | 3000,100 |
| M1 | 7,50,200 | 15,150,200 | 15,150,200 | 7,150,400 | 7,150,400 | 15,50,400 |
| M2 | 7,50,50 | 7,150,50 | 7,150,50 | 7,50,200 | 15,50,50 | 15,50,50 |
| L1b | 100000 | 100000 | 30000 | 30000 | 30000 | 30000 |
| L2-lines | 1000 | 3000 | 3000 | 3000 | 3000 | 3000 |
| L2-new | 300 | 300 | 300 | 100 | 30 | 10 |
| L2-pfr | 1000 | 3000 | 3000 | 3000 | 3000 | 3000 |
| L2-report | 1000 | 3000 | 3000 | 3000 | 3000 | 3000 |
| L2-scheme | 1000 | 3000 | 3000 | 3000 | 3000 | 3000 |
| L2-weather | 1000 | 3000 | 3000 | 3000 | 3000 | 3000 |
| L2F0+scheme | 300 | 300 | 1000 | 1000 | 1000 | 1000 |
| L2b | 1000 | 3000 | 3000 | 3000 | 3000 | 3000 |
| L3b | 0.6,0.9 | 0.6,0.9 | 0.3,0.9 | 0.3,0.9 | 0.3,0.9 | 0.3,0.9 |
| L7 | 0.08,0.9 | 0.08,0.5 | 0.08,0.5 | 0.04,0.5 | 0.02,0.5 | 0.02,0.5 |

### TE

| Variant | MAE | Champion MAE | Gain % | z | Won or tied | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2026 z | Rows |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| champ_4w | 3.0332 | 3.0302 | -0.10 | -0.9 | 4/6 | -0.17 | +0.04 | -0.20 | -0.27 | -0.35 | +0.35 | +1.7 | 7701 |
| champ_fs | 3.0302 | 3.0302 | -0.00 | -0.8 | 5/6 | +0.00 | -0.00 | -0.00 | -0.00 | +0.00 | -0.00 | -0.7 | 7701 |
| L1 | 3.0616 | 3.0302 | -1.04 | -2.2 | 4/6 | +0.44 | -2.43 | -0.55 | +0.10 | -2.86 | -1.00 | -0.8 | 7701 |
| L2 | 3.0382 | 3.0302 | -0.26 | -0.7 | 3/6 | +0.86 | -1.02 | -0.64 | -0.85 | -1.01 | +0.93 | +0.9 | 7701 |
| L3 | 3.0175 | 3.0302 | +0.42 | +1.3 | 6/6 | +2.34 | -0.03 | +0.22 | +0.37 | -0.54 | +0.09 | +0.1 | 7701 |
| L4 | 3.0310 | 3.0302 | -0.03 | -0.1 | 6/6 | +0.29 | -0.40 | +0.05 | -0.23 | -0.27 | +0.35 | +0.4 | 7701 |
| L5 | 3.0319 | 3.0302 | -0.06 | -0.2 | 6/6 | +1.02 | -0.75 | -0.35 | -0.49 | -0.58 | +0.69 | +0.7 | 7701 |
| L6 | 3.0512 | 3.0302 | -0.69 | -1.7 | 4/6 | -0.96 | -1.65 | -1.16 | -0.59 | -0.42 | +0.50 | +0.5 | 7701 |
| A1 | 3.1526 | 3.0302 | -4.04 | -6.1 | 0/6 | -8.77 | -3.85 | -3.91 | -1.46 | -4.12 | -2.03 | -1.1 | 7701 |
| A2 | 3.1962 | 3.0302 | -5.48 | -7.6 | 0/6 | -11.98 | -4.32 | -5.46 | -3.77 | -4.20 | -3.00 | -1.6 | 7701 |
| A3 | 3.0327 | 3.0302 | -0.08 | -0.2 | 4/6 | +1.07 | -0.94 | -0.27 | +0.27 | -1.37 | +0.62 | +0.6 | 7701 |
| A4 | 3.0365 | 3.0302 | -0.21 | -0.6 | 4/6 | +0.86 | -0.90 | -0.52 | -0.75 | -1.00 | +0.91 | +0.9 | 7701 |
| A6 | 3.0339 | 3.0302 | -0.12 | -0.3 | 4/6 | -0.44 | -1.31 | +0.26 | +0.40 | -1.07 | +1.31 | +1.3 | 7701 |
| H1 | 3.0740 | 3.0302 | -1.45 | -3.1 | 4/6 | -1.04 | -2.58 | -0.70 | -0.29 | -3.64 | -0.52 | -0.4 | 7701 |
| H2 | 3.0840 | 3.0302 | -1.78 | -3.7 | 3/6 | -1.04 | -2.77 | -0.70 | -0.46 | -3.65 | -2.06 | -1.4 | 7701 |
| H3 | 3.1019 | 3.0302 | -2.37 | -4.9 | 1/6 | +0.86 | -2.94 | -2.13 | -2.43 | -4.40 | -3.23 | -2.2 | 7701 |
| H5 | 3.0585 | 3.0302 | -0.93 | -2.0 | 2/6 | +0.32 | -1.75 | -1.90 | -1.58 | -1.71 | +0.80 | +0.7 | 7701 |
| M1 | 3.0313 | 3.0302 | -0.04 | -0.1 | 5/6 | +0.28 | -1.02 | +0.09 | +0.23 | -0.40 | +0.52 | +0.6 | 7701 |
| M2 | 3.0463 | 3.0302 | -0.53 | -1.4 | 3/6 | -0.16 | -1.19 | -0.46 | -0.87 | -1.42 | +0.79 | +0.8 | 7701 |
| M5 | 3.2848 | 3.0302 | -8.40 | -11.7 | 0/6 | -11.24 | -8.41 | -8.28 | -7.72 | -8.23 | -6.53 | -3.2 | 7701 |
| E1 | 3.0089 | 3.0302 | +0.70 | +2.6 | 6/6 | +1.47 | -0.04 | +0.78 | +0.87 | -0.12 | +1.18 | +1.8 | 7701 |
| E2 | 3.0082 | 3.0302 | +0.73 | +2.9 | 6/6 | +1.30 | +0.28 | +0.65 | +0.71 | +0.33 | +1.03 | +1.9 | 7701 |
| E3 | 3.0082 | 3.0302 | +0.73 | +2.9 | 6/6 | +1.31 | +0.34 | +0.58 | +0.84 | +0.15 | +1.07 | +2.1 | 7701 |
| E4 | 3.0210 | 3.0302 | +0.30 | +0.9 | 6/6 | +1.24 | -0.61 | +0.05 | +0.13 | -0.24 | +1.13 | +1.3 | 7701 |
| NESTED | 3.0260 | 3.0302 | +0.14 | +0.5 | 6/6 | +0.00 | -0.76 | +0.22 | +0.37 | -0.12 | +1.03 | +1.9 | 7701 |
| A2b | 3.0806 | 3.0302 | -1.66 | -3.2 | 2/6 | -1.24 | -3.37 | -1.75 | -1.58 | -2.55 | +0.32 | +0.2 | 7701 |
| E5 | 3.0162 | 3.0302 | +0.46 | +2.5 | 6/6 | +1.27 | +0.15 | +0.30 | +0.02 | +0.01 | +0.95 | +1.8 | 7701 |
| E6 | 3.0111 | 3.0302 | +0.63 | +2.8 | 6/6 | +1.39 | +0.12 | +0.47 | +0.40 | +0.26 | +1.05 | +1.8 | 7701 |
| H3c | 3.0325 | 3.0302 | -0.08 | -0.2 | 4/6 | +0.86 | -0.89 | -0.39 | +0.08 | -1.08 | +0.84 | +0.7 | 7701 |
| L1b | 3.0551 | 3.0302 | -0.82 | -2.0 | 3/6 | +0.44 | -2.07 | -1.21 | +0.08 | -2.03 | -0.26 | -0.2 | 7701 |
| L2-lines | 3.0404 | 3.0302 | -0.34 | -0.9 | 3/6 | +0.77 | -1.16 | -0.63 | -0.92 | -1.01 | +0.78 | +0.8 | 7701 |
| L2-new | 3.0253 | 3.0302 | +0.16 | +0.9 | 5/6 | +0.92 | -0.37 | +0.39 | +0.44 | -0.28 | -0.14 | -0.4 | 7701 |
| L2-pfr | 3.0380 | 3.0302 | -0.26 | -0.7 | 3/6 | +0.88 | -1.01 | -0.63 | -0.83 | -1.02 | +0.92 | +0.9 | 7701 |
| L2-report | 3.0528 | 3.0302 | -0.75 | -2.0 | 3/6 | -0.48 | -1.48 | -0.79 | -1.17 | -1.26 | +0.57 | +0.6 | 7701 |
| L2-scheme | 3.0347 | 3.0302 | -0.15 | -0.4 | 3/6 | +0.89 | -1.04 | -0.17 | -0.79 | -0.82 | +0.91 | +0.9 | 7701 |
| L2-weather | 3.0386 | 3.0302 | -0.28 | -0.8 | 3/6 | +0.87 | -1.04 | -0.64 | -0.85 | -1.10 | +0.94 | +0.9 | 7701 |
| L2F0+scheme | 3.0519 | 3.0302 | -0.72 | -2.4 | 2/6 | +0.10 | -1.99 | -0.98 | -0.91 | -0.64 | -0.00 | -0.0 | 7701 |
| L2b | 3.0392 | 3.0302 | -0.30 | -0.8 | 3/6 | +0.86 | -1.64 | -0.37 | -0.85 | -1.01 | +1.05 | +1.1 | 7701 |
| L3_wk | 3.0177 | 3.0302 | +0.41 | +1.2 | 6/6 | +2.08 | -0.12 | +0.28 | +0.45 | -0.26 | -0.01 | -0.0 | 7701 |
| L3b | 3.0280 | 3.0302 | +0.07 | +0.2 | 5/6 | +2.46 | -0.76 | -0.25 | +0.22 | -1.38 | +0.03 | +0.0 | 7701 |
| L7 | 3.0400 | 3.0302 | -0.32 | -0.9 | 4/6 | +0.48 | -1.68 | -1.77 | -0.44 | -0.05 | +1.33 | +1.7 | 7701 |
| M1_wk | 3.0314 | 3.0302 | -0.04 | -0.1 | 5/6 | +1.44 | -1.51 | -0.33 | +0.11 | -0.48 | +0.38 | +0.4 | 7701 |
| matrix | 3.8167 | 3.7765 | -1.07 | -2.1 | 4/6 | +0.15 | -4.10 | -4.38 | +0.26 | -0.00 | +1.17 | +0.9 | 5051 |
| sleeper | 3.1493 | 3.0302 | -3.93 | -6.0 | 2/6 | -6.93 | -5.87 | -0.31 | -0.62 | -4.68 | -4.98 | -2.7 | 7701 |

Chosen grid point per season (2021-26), in the registry's key order:

| Variant | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| L1 | 10000 | 10000 | 10000 | 10000 | 10000 | 10000 |
| L2 | 3000 | 3000 | 3000 | 3000 | 3000 | 3000 |
| L3 | 0.3,0.9 | 0.3,0.9 | 0.3,0.9 | 0.3,0.5 | 0.3,0.5 | 0.3,0.5 |
| L5 | 3000 | 3000 | 3000 | 3000 | 3000 | 3000 |
| L6 | 300,0.8 | 300,0.8 | 300,0.8 | 300,0.8 | 300,0.8 | 30,0.8 |
| A1 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| A2 | 1.0,1.8 | 1.0,1.8 | 1.0,1.8 | 1.0,1.5 | 1.0,1.5 | 1.0,1.8 |
| A6 | 0.001 | 0.001 | 0.001 | 0.001 | 0.001 | 0.001 |
| H5 | 3000,100 | 3000,100 | 3000,100 | 3000,10 | 3000,100 | 3000,100 |
| M1 | 7,150,200 | 7,150,200 | 7,50,200 | 7,150,400 | 7,150,400 | 7,150,200 |
| M2 | 7,150,50 | 7,150,50 | 7,150,50 | 7,50,50 | 15,150,50 | 15,150,50 |
| M5 | 0.2,[64, 32] | 0.2,[32, 16] | 0.2,[32, 16] | 0.2,[32, 16] | 0.2,[32, 16] | 0.2,[64, 32] |
| A2b | 100.0,1.5 | 100.0,1.8 | 100.0,1.8 | 10.0,1.2 | 100.0,1.2 | 100.0,1.2 |
| L1b | 10000 | 100000 | 300000 | 30000 | 30000 | 30000 |
| L2-lines | 3000 | 3000 | 3000 | 3000 | 3000 | 3000 |
| L2-new | 100 | 100 | 30 | 10 | 30 | 30 |
| L2-pfr | 3000 | 3000 | 3000 | 3000 | 3000 | 3000 |
| L2-report | 1000 | 3000 | 3000 | 3000 | 3000 | 3000 |
| L2-scheme | 3000 | 3000 | 3000 | 3000 | 3000 | 3000 |
| L2-weather | 3000 | 3000 | 3000 | 3000 | 3000 | 3000 |
| L2F0+scheme | 100 | 100 | 300 | 300 | 300 | 1000 |
| L2b | 3000 | 10000 | 10000 | 3000 | 3000 | 10000 |
| L3_wk | 0.3,0.9 | 0.3,0.9 | 0.3,0.9 | 0.3,0.5 | 0.3,0.5 | 0.3,0.5 |
| L3b | 0.3,1.0 | 1.0,0.9 | 0.6,0.9 | 0.6,1.0 | 0.6,1.0 | 0.3,0.9 |
| L7 | 0.16,0.5 | 0.16,0.5 | 0.08,0.9 | 0.04,0.5 | 0.04,0.5 | 0.02,0.9 |
| M1_wk | 7,150,200 | 7,150,200 | 7,50,200 | 7,150,400 | 7,150,400 | 7,150,200 |

<!-- /tables -->
