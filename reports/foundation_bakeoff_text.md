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
<!-- /tables -->
