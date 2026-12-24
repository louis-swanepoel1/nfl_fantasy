# Redo R1: the Blend's serve-time leans, derived (23 Dec 2026)

Owner (23 Dec 2026): "Our thumb sucking value can't be what we use. It must be derived from data. I think the test
groups are too massive." Stages 3 and 6 showed today's values "within noise"; this job follows
`reports/derivation_protocol.md` and reads each value from the data, cell by cell.

## Result

- **Three values move, wired behind one switch that is off** (`blend_model.DERIVED_R1 = False`, values in
  `blend_model.R1_DERIVED`; test `tests/test_redo_r1.py`, in `OFFLINE_TESTS`):
  1. **Base share at RB and WR: 0.30 on every row of this week, plus 0.10 × the line term** (today: no flat
     share, 0.5 × the line term). The data supports a flat Base share, not the line form.
  2. **Triggered recency on WR rows with a QB change: 0.5** (today 0.10).
  3. **High-line lift capped at 0.05** at RB and TE (today's cap 0.3 never binds).
- **Four values stay, each for a stated reason:** TE's lean (its rows pick no Base share; its line max is flat),
  the QB-change lean's 0.08 and 0.5 (the derived 0.06 and 0.4 fail the sound path), the high-line threshold 25
  (derived as 25 on the quantity it was built for; MAE cannot place it), the pooled trigger weight 0.10 (the
  derived −0.025 fails 2026).
- **Switch on against off, the fixed set on 2021–26** (in-sample to 2025): RB +0.089% (z 1.8), WR +0.151%
  (z 2.6), TE +0.102% (z 1.9); **2026 alone, out of sample: RB +0.101% (z 1.2), WR +0.201% (z 1.6), TE +0.062%
  (z 0.7)**. Pick-right level to better at all three (2026 top-24 pairs: RB 64.42% → 64.81%, WR 57.65% → 57.71%,
  TE 62.15% → 62.32%).
- **Next week's rows are not on disk**, so nothing was derived for next week or later weeks, and the switch
  changes this week's row only. Proposed job below.

## The decision rule used (set before the second pass)

- **Derived value** = the nested walk-forward pick (2021–25 picks the value for 2026). On a flat curve (the
  plateau within 1 SE covers more than half the grid) = the plateau centre.
- **A cell gets its own value** only where its optimum differs from the rest by more than 2 SE (bootstrap over
  team-games, 400 draws, the same draws for both sides). Where about 35 cells were scanned (trigger types), only
  cells over 3 SE were taken.
- **Minimum cell:** 300 player-weeks; smaller cells are marked thin and borrow the pooled value.
- **Adoption:** `protocol.verdict` on the nested series; sound path = pooled, 2026 and moved-rows z all ≥ −1.
- **Rows:** rolling origin 2021–26, identical graded rows (RB 7,876, WR 13,331, TE 7,984), this week's served
  number as `Blend.from_members` orders it, paired SEs clustered by team-game, seasons at equal weight. Today's
  value scores exactly 0. The vector path reproduces `blend_model`'s own number on every row (max difference 0.0);
  the high-line g is re-learned here by the same rule as `train_blend.hi_line_g` (largest g difference 0.011).
- **Starters** = each week's top 24 at the position by today's served number.

## 1. Line lean and Base share

| Constant | Today | Derived | 95% interval | Nested picks 2022–26 | Cells | Verdict |
|---|---|---|---|---|---|---|
| Base share, RB + WR (new: `R1_DERIVED["lean"][pos]["base"]`) | 0 | **0.30** (optimum 0.30–0.35, plateau centre 0.30) | 0.20 to 0.45; 0 in none of 400 draws | 0.30 0.25 0.30 0.35 0.30 | RB 0.25 and WR 0.35 not apart (z 0.8): one value. Starters 0.45 against the rest 0.25 (z 1.6): one value | **sound path, wired** |
| Line max with that share, RB + WR (`LEAN_MAX`) | 0.5 | **0.10** | 0 to 0.5; 0 in 44% of draws | 0.2 0.1 0.1 0.0 0.1 | RB 0, WR 0.3 (z 1.5): one value | wired with the share |
| Base share, TE | 0 | **0** | 0 to 0.30 | 0 0 0 0.10 0.05 | **TE against the rest: −0.35, z −3.1: its own cell** | no change |
| Line max, TE (`LEAN_MAX`) | 0.5 | **0.5** (flat curve: plateau 0 to 1, centre 0.5; optimum 0.3, nested pick 0.4) | 0 to 1 | 0 0 0 0.3 0.4 | starters 0.5 | no change |
| `LEAN_CENTRE` / `LEAN_DEAD` / `LEAN_SPAN` | 22 / 3 / 9 | not separable from the share: dead 0 wins pooled and at WR (interval 0 to 0) because it adds Base share on every row; centre and span intervals cover their grids | – | – | TE dead 4 (2 to 6) | no change; kept as the line term's shape |

- **Nested, RB + WR, flat + line (the registered family): +0.052% (z 1.7), 2026 +0.108% (z 1.4), moved rows
  +0.067% (z 1.7), 6 of 6 seasons won or tied: sound path.** On each position: WR +0.099% (z 2.2), 2026 +0.125%
  (z 1.1); RB −0.027% (z −0.8), 2026 +0.079% (z 0.9).
- **Which form the data supports: the flat share.** Flat alone scores the same (+0.054%, z 1.7). With the share at
  its optimum, the line term's best max is 0 at RB and 0.2 at WR, and its gain over flat alone is +0.000% to
  +0.004% (z ≤ 0.5). The line-only form cannot place its max (0.3 to 1.0) and gains nothing (nested −0.000%).
- **One-sided:** no. Above and below the centre pick the same flat share (0.30 and 0.30, z 0.0); the one-sided
  line family is level to worse (nested −0.005%, z −1.0).
- **One band stands out:** rows implied 22–25 pick no Base share (0, interval 0 to 0.25; z −3.4 against the
  rest, six bands scanned). A share outside 22–25 only (0.40 out, 0 in) nests at +0.063% (z 1.9), but is not
  better than the flat share on the same rows (+0.009%, z 0.4) and fails at RB alone (z −2.0). Not wired; logged
  as a hypothesis.
- **Side effect to watch:** the share scoring above the number moves from 49.9% to 48.8% at WR (RB 49.0% → 48.6%).
  WR's level shift is learned on the unleaned number; re-learning it on the leaned one is the follow-up.

## 2. High-line lift (RB, TE)

| Constant | Today | Derived | 95% interval | Nested picks 2022–26 | Cells | Verdict |
|---|---|---|---|---|---|---|
| `HI_LINE_IMPLIED`, on MAE | 25 | 26.5 (optimum and 2021–25 pick) | 22 to 31: the grid | 22 30 26.5 26.5 26.5 | RB 27, TE 26.5 (z 0.1): one value | **fails**: nested −0.046% (z −1.3), moved rows z −1.3 |
| `HI_LINE_IMPLIED`, on starters' share above the number | 25 | **25** | 22.5 to 27 | 27 27 27 25 25 | RB starters 27 (22.5 to 27.5), TE starters 25 (20.5 to 27) | no change: derived value is today's |
| Form: step against continuous | step | step | – | – | – | proportional form nested −0.093% (z −2.3); fitted slope −0.028% (z −0.8): both worse than the step |
| `HI_LINE_CLIP` | 0.3 | **0.05** | 0 to 0.075 | 0 0 0.025 0.05 0.05 | RB 0.025, TE 0.05 (z 0.6): one value | **sound path, wired**: nested −0.003% (z −0.1), 2026 +0.039% (z 1.0), moved rows z −0.2 |
| `HI_LINE_MIN_ROWS` | 100 | not derivable | – | – | – | binds only in the first 5–6 weeks of 2021 (0 to 1,012 rows move over 25–800; all within noise) |

- **MAE cannot place the threshold**, and no lift at all scores level with today's (+0.027%, z 0.5). The lift was
  built for the share scoring above the number, so the threshold was derived on that: on starters the best
  threshold is 25 (RMS gap to 50% by band 1.87 points against 3.82 with no lift).
- **The lift helps starters and overshoots everyone else.** Rows at 25+ scoring above the number, no lift → today's
  lift: starters 54.6% → 50.5%; served 1+ but not starters 48.9% → 46.9%. That is why MAE prefers a smaller lift.
- **The 0.05 cap** keeps most of it for starters (54.6% → 51.7%) and halves the overshoot for the rest (served 1+:
  48.6% → 49.5%). In-sample the fixed cap is +0.068% (z 2.7) on RB + TE, +0.203% (z 2.6) on rows at 25+.
- **Hypothesis for a next job (not tested here):** a lift for starters only (by level), which needs g re-learned on
  those rows in `train_blend` (read-only for this job).

## 3. QB-change lean (WR, TE)

| Constant | Today | Derived | 95% interval | Nested picks 2022–26 | Cells | Verdict |
|---|---|---|---|---|---|---|
| `QB_LEAN_W` | 0.5 | 0.4 (nested pick; optimum 0.5, plateau centre 0.5) | 0.2 to 0.8 | 0.7 0.7 0.4 0.4 0.4 | WR 0.4 against TE 1.0: z 2.0, at the bar, not over it: one value. Starters 0.5 | **fails**: nested −0.011% (z −1.7), 2026 z −1.4. Today's stays |
| `QB_LEAN_DELTA` | 0.08 | 0.06 (nested pick and optimum; plateau centre 0.05) | 0.02 to 0.12 | 0.04 0.08 0.08 0.06 0.06 | WR 0.08, TE 0.06 (z 0.3): one value | **fails**: nested −0.017% (z −1.4); the pair (0.06, 0.4) −0.023% (z −1.8). Today's stays |

- **By size of the quality change** (the weight each band's own rows pick, WR + TE): 0.02–0.05 → 0.2 (0 to 0.5);
  0.05–0.08 → 0 (0 to 0.7); **0.08–0.11 → 0.7 (0.2 to 1.0)**, the first band whose interval excludes no lean;
  0.11–0.14 → 0.1 (0 to 0.9); 0.14+ thin (278 rows). A swap or first start: 0.5 (0.2 to 1.0). That reading puts the
  cut at 0.08 and the weight near 0.5, which is today's pair.
- **TE alone wants more** (weight 1.0, the top of the scale, interval 0.2 to 1.0; nested −0.000%, z 0.0). Its curve
  is flat (plateau 0.2 to 1.0, centre 0.6), and the gap to WR is exactly 2.0 SE, so it stays pooled. Watch.
- RB: the delta only moves triggered recency's QB trigger; its interval is the whole grid.

## 4. Triggered recency weight

| Constant | Today | Derived | 95% interval | Nested picks 2022–26 | Cells | Verdict |
|---|---|---|---|---|---|---|
| `TRIGGER_RECENT_W`, pooled | 0.10 | −0.025 (nested pick; optimum 0, plateau centre 0.025) | −0.10 to 0.125 | 0.075 −0.025 −0.025 0 −0.025 | RB 0.075, WR 0, TE −0.025: none over 2 SE (z 1.0, −0.2, −0.5). Starters −0.025 against the rest 0.05 (z −0.7) | **fails**: nested −0.001% (z 0.0), 2026 −0.058% (z −1.5). Today's stays |
| WR rows with a QB change (new: `R1_DERIVED["trigger_w"]["WR"]["qb"]`) | 0.10 | **0.5** (optimum 0.55) | 0.20 to 0.95 | 0.65 0.65 0.65 0.5 0.5 | 620 rows; z +3.8 against WR's other triggered rows | **sound path, wired**: nested +0.014% (z 0.5), 2026 +0.076% (z 1.2), moved rows +0.365% (z 0.5), 6 of 6 |
| RB rows with a key teammate out | 0.10 | 0.275 (optimum 0.175) | 0.10 to 0.35 | 0.3 0.3 0.3 0.325 0.275 | 1,283 rows; z +3.1 against RB's other triggered rows | **fails**: 2026 −0.097% (z −1.2). Today's stays |

- **The weight is not at the old grid's edge by accident.** The grid now runs from −0.10 to 0.40. The pooled
  optimum is 0 with 0.10 inside the interval; 0.15 is already worse (z −2.1) and 0.30 clearly so (z −3.6).
- **By trigger type** (pooled positions): return 0.10, mate 0.10, jump 0.075, qb 0.20, caller −0.05; team is thin
  (97 rows). Two position × type cells pass 3 SE: WR qb and RB mate. Others between 2 and 3 SE are left pooled
  (WR jump +2.6, RB qb −2.4, weeks 13+ +2.1), since about 35 cells were scanned.
- **The WR QB cell was found on the first pass and then registered** (`typed`), so its z 3.8 is selected. Its
  nested test is clean but small (620 rows). It is wired off; the 4-week check should read it before it goes on.

## What needs a blend-train retrain (flag only)

- **No store, column or `FIELDS_VERSION` change.** Everything here is applied when a row is served.
- **High-line g is re-learned by the next weekly export once the switch is on:** `train_blend.hi_line_g` rebuilds
  the served number through `blend_model.lean_weight_for`, so RB's g follows the new RB lean by itself (held at
  today's g in these tests). No code change in `train_blend`.
- **WR's level shift** is learned on the unleaned number and is not re-learned by the switch; the 1.1-point move in
  WR's share above the number says it should be checked (a follow-up, needs `train_blend`).

## Next week's rows: not on disk

The point-in-time next-week rows of the first lean check (`scripts/dev/blendfix/next_lean.py`) are gone; only the
walk-forward files for this week's rows are in `.cache/blend`. Stage 3's proxy overstated the lean, so no proxy is
used here. **Proposed job (M):** rebuild next week's rows point-in-time (the store as of each week, scored on the
following game with its own implied total), save them beside the walk-forward files, then derive the same Base
share and line max for next week on its own cells.

## What was not done
- Next week and later weeks (above).
- A live replay: nothing changes with the switch off.
- The high-line lift for starters only, and the 22–25 band: hypotheses, logged above.
- The nerd report's "Nudges" read `blend_model.lean_weight`; with the switch on it should read the row's lean
  from the ledger (`lean`), which already records the served weight.

## Registration
`reports/registry/redo_r1_blend_leans.jsonl`; tools `scripts/dev/redo_r1/` (`frame.py`, `core.py`, `score.py
derive`, `final.py`). Four ideas registered before any score (`r1_base_share`, `r1_hi_line`, `r1_qb_lean`,
`r1_trigger_w`). Five variants were registered after the first pass, each named as such in its entry: `rb_wr` (TE
split out by the 2-SE rule), `band_hole`, `calibration`, `clip`, `typed`. Every variant run is in the tables below.

## Tables: first pass (score.py derive)

`+` = better than today's value. Lean values are b (flat share) / max below / max above the centre.

### Controls
- RB: 7876 rows; vector path with the frame's g against blend_model's own number: exact; with this job's g learner: max |g| difference 0.0068, served MAE 4.4574 -> 4.4575; starters 2352, QB-change rows 837
- WR: 13331 rows; vector path with the frame's g against blend_model's own number: exact; with this job's g learner: max |g| difference 0.0000, served MAE 4.4455 -> 4.4455; starters 2352, QB-change rows 1309
- TE: 7984 rows; vector path with the frame's g against blend_model's own number: exact; with this job's g learner: max |g| difference 0.0110, served MAE 2.9393 -> 2.9392; starters 2352, QB-change rows 689

### 1. Line lean and Base share

#### 1a. Flat Base share b (no line term): the share each cell's rows pick

| Cell | Rows | Optimum | 95% interval | Plateau (within 1 SE): centre [range] | Nested picks 2022..26 | 2021-25 pick | Optimum vs today | 2021-25 pick on 2026 | Cell vs rest: diff (z) |
|---|---|---|---|---|---|---|---|---|---|
| All | 29191 | 0.3 | 0.15 to 0.4 | 0.275 [0.2 to 0.35] | 0.3 0.25 0.25 0.3 0.3 | 0.3 | +0.058% (z +1.8) | +0.049% (z +0.7) | n/a |
| RB | 7876 | 0.25 | 0 to 0.45 | 0.2 [0 to 0.4] | 0.4 0.3 0.25 0.25 0.2 | 0.2 | +0.045% (z +1.1) | +0.053% (z +1.0) | -0.05 (z -0.4) |
| WR | 13331 | 0.35 | 0.25 to 0.5 | 0.35 [0.25 to 0.45] | 0.3 0.25 0.35 0.4 0.35 | 0.35 | +0.122% (z +2.0) | +0.131% (z +1.0) | +0.2 (z +1.7) |
| TE | 7984 | 0 EDGE | 0 to 0.30125 | 0.15 [0 to 0.3] | 0 0 0 0.1 0.05 | 0.05 | +0.001% (z +0.0) | -0.002% (z -0.0) | -0.35 (z -3.1) |
| Starters (top 24) | 7056 | 0.4 | 0.15 to 0.55 | 0.325 [0.15 to 0.5] | 0.3 0.2 0.35 0.4 0.4 | 0.4 | +0.082% (z +1.1) | +0.084% (z +0.5) | +0.15 (z +1.2) |
| Rest | 22135 | 0.25 | 0.1 to 0.35125 | 0.225 [0.1 to 0.35] | 0.3 0.25 0.25 0.25 0.25 | 0.25 | +0.052% (z +1.5) | +0.038% (z +0.5) | -0.15 (z -1.2) |
| RB starters | 2352 | 0.35 | 0.05 to 0.7 | 0.35 [0 to 0.7] | 0.35 0.3 0.3 0.45 0.35 | 0.35 | +0.073% (z +0.9) | +0.058% (z +0.4) | +0.15 (z +0.7) |
| WR starters | 2352 | 0.45 | 0.2 to 0.7 | 0.5 [0.3 to 0.7] | 0.35 0.2 0.45 0.4 0.4 | 0.4 | +0.230% (z +1.4) | +0.516% (z +1.8) | +0.15 (z +1.0) |
| TE starters | 2352 | 0.1 | 0 to 0.6 | 0.275 [0 to 0.55] | 0 0 0.15 0.3 0.25 | 0.25 | -0.025% (z -0.5) | -0.320% (z -1.7) | +0.1 (z +0.5) |
| Above the centre (22+) | 15754 | 0.3 | 0.15 to 0.40125 | 0.275 [0.15 to 0.4] | 0.2 0.1 0.2 0.25 0.25 | 0.25 | +0.033% (z +0.8) | +0.021% (z +0.3) | +0 (z +0.0) |
| Below the centre | 13437 | 0.3 | 0.15 to 0.5 | 0.325 [0.2 to 0.45] | 0.45 0.35 0.35 0.4 0.3 | 0.3 | +0.106% (z +2.1) | +0.081% (z +0.8) | +0 (z +0.0) |
| RB above | 4303 | 0.3 | 0.05 to 0.6 | 0.325 [0.05 to 0.6] | 0.35 0.3 0.3 0.4 0.35 | 0.35 | +0.060% (z +1.0) | -0.081% (z -0.7) | +0.05 (z +0.2) |
| RB below | 3573 | 0.25 | 0 to 0.5 | 0.2 [0 to 0.4] | 0.55 0.3 0.1 0 0 | 0 | +0.053% (z +0.8) | -0.020% (z -0.3) | -0.05 (z -0.2) |
| WR above | 7160 | 0.35 | 0.15 to 0.5 | 0.3 [0.15 to 0.45] | 0.15 0.1 0.25 0.25 0.25 | 0.25 | +0.062% (z +0.7) | +0.135% (z +1.1) | -0.1 (z -0.7) |
| WR below | 6171 | 0.45 | 0.25 to 0.7 | 0.425 [0.25 to 0.6] | 0.45 0.5 0.55 0.55 0.5 | 0.5 | +0.228% (z +1.9) | -0.085% (z -0.3) | +0.1 (z +0.7) |
| TE above | 4291 | 0 EDGE | 0 to 0.45 | 0.25 [0 to 0.5] | 0 0 0 0 0.1 | 0.1 | -0.028% (z -0.5) | +0.005% (z +0.1) | +0 (z +0.0) |
| TE below | 3693 | 0 EDGE | 0 to 0.5 | 0.175 [0 to 0.35] | 0 0.05 0.2 0.3 0 | 0 | +0.026% (z +0.9) | -0.074% (z -1.0) | +0 (z +0.0) |

#### 1b. The same flat share by implied-total band (if the line form is real, the share rises away from 22)

| Band | Rows | Optimum | 95% interval | Plateau (within 1 SE): centre [range] | Nested picks 2022..26 | 2021-25 pick | Optimum vs today | 2021-25 pick on 2026 | Cell vs rest: diff (z) |
|---|---|---|---|---|---|---|---|---|---|
| implied < 17 | 2374 | 0 EDGE | 0 to 0.4 | 0.175 [0 to 0.35] | 0.35 0.25 0 0 0 | 0 | +0.037% (z +0.4) | +0.337% (z +1.6) | -0.3 (z -2.2) |
| 17-19 | 3435 | 0.35 | 0 to 0.7 | 0.35 [0.05 to 0.65] | 0.7 0.45 0.35 0.35 0.3 | 0.3 | +0.104% (z +0.9) | +0.023% (z +0.1) | +0.05 (z +0.3) |
| 19-22 | 7628 | 0.4 | 0.2 to 0.65 | 0.425 [0.2 to 0.65] | 0.35 0.4 0.5 0.55 0.4 | 0.4 | +0.178% (z +1.8) | +0.155% (z +0.8) | +0.15 (z +1.0) |
| 22-25 | 8057 | 0 EDGE | 0 to 0.25 | 0.125 [0 to 0.25] | 0 0 0 0 0 | 0 | +0.000% (z +0.0) | +0.000% (z +0.0) | -0.35 (z -3.4) |
| 25-28 | 5419 | 0.45 | 0.25 to 0.7 | 0.5 [0.3 to 0.7] | 0.2 0.2 0.35 0.4 0.45 | 0.45 | +0.202% (z +1.7) | -0.137% (z -0.5) | +0.2 (z +1.5) |
| 28+ | 2278 | 0.35 | 0.04875 to 0.6 | 0.375 [0.15 to 0.6] | 0.45 0.35 0.35 0.4 0.35 | 0.35 | +0.054% (z +1.1) | +0.034% (z +0.3) | +0.1 (z +0.7) |
| RB within 3 of 22 | 4020 | 0.25 | 0 to 0.55 | 0.275 [0 to 0.55] | 0.3 0.35 0.25 0.2 0.2 | 0.2 | +0.033% (z +0.5) | +0.067% (z +0.8) | +0 (z +0.0) |
| RB 3+ from 22 | 3856 | 0.25 | 0 to 0.5 | 0.2 [0 to 0.4] | 0.4 0.3 0.25 0.25 0.25 | 0.25 | +0.051% (z +1.2) | +0.047% (z +0.6) | +0 (z +0.0) |
| WR within 3 of 22 | 6865 | 0.25 | 0 to 0.45 | 0.2 [0.05 to 0.35] | 0.1 0.15 0.25 0.25 0.2 | 0.2 | +0.074% (z +1.1) | +0.104% (z +0.9) | -0.2 (z -1.6) |
| WR 3+ from 22 | 6466 | 0.45 | 0.3 to 0.65 | 0.475 [0.35 to 0.6] | 0.45 0.35 0.45 0.45 0.45 | 0.45 | +0.216% (z +2.2) | +0.145% (z +0.7) | +0.2 (z +1.6) |
| TE within 3 of 22 | 4146 | 0 EDGE | 0 to 0.55 | 0.175 [0 to 0.35] | 0 0 0 0.1 0 | 0 | +0.000% (z +0.0) | +0.000% (z +0.0) | +0 (z +0.0) |
| TE 3+ from 22 | 3838 | 0 EDGE | 0 to 0.45 | 0.225 [0 to 0.45] | 0 0 0 0.15 0.15 | 0.15 | -0.002% (z -0.0) | -0.122% (z -1.2) | +0 (z +0.0) |

#### 1c. Line max m (today's form, b = 0)

| Cell | Rows | Optimum | 95% interval | Plateau (within 1 SE): centre [range] | Nested picks 2022..26 | 2021-25 pick | Optimum vs today | 2021-25 pick on 2026 | Cell vs rest: diff (z) |
|---|---|---|---|---|---|---|---|---|---|
| All | 29191 | 0.6 | 0.3 to 1 | 0.7 [0.4 to 1] | 0.6 0.5 0.6 0.7 0.7 | 0.7 | +0.002% (z +0.5) | -0.004% (z -0.2) | n/a |
| RB | 7876 | 0.4 | 0 to 1 | 0.5 [0 to 1] | 0.7 0.4 0.1 0.4 0.2 | 0.2 | +0.001% (z +0.3) | -0.004% (z -0.1) | -0.3 (z -0.8) |
| WR | 13331 | 0.8 | 0.4 to 1 | 0.75 [0.5 to 1] | 0.7 0.7 0.8 0.8 0.8 | 0.8 | +0.011% (z +0.8) | -0.004% (z -0.1) | +0.5 (z +1.4) |
| TE | 7984 | 0.3 | 0 to 1 | 0.5 [0 to 1] | 0 0 0 0.3 0.4 | 0.4 | +0.003% (z +0.2) | +0.006% (z +0.4) | -0.4 (z -1.0) |
| Starters (top 24) | 7056 | 0.9 | 0.1 to 1 | 0.7 [0.4 to 1] | 0.8 0.5 0.8 0.8 0.9 | 0.9 | +0.016% (z +0.7) | +0.004% (z +0.1) | +0.5 (z +1.5) |
| Rest | 22135 | 0.4 | 0 to 0.9 | 0.5 [0.1 to 0.9] | 0.4 0.4 0.4 0.4 0.5 | 0.5 | +0.000% (z +0.0) | +0.000% (z +0.0) | -0.5 (z -1.5) |
| RB starters | 2352 | 0.9 | 0 to 1 | 0.5 [0 to 1] | 1 0.5 0.8 1 1 | 1 | +0.007% (z +0.2) | -0.040% (z -0.5) | +0.9 (z +1.9) |
| WR starters | 2352 | 1 EDGE | 0.4 to 1 | 0.75 [0.5 to 1] | 0.8 0.7 0.8 0.8 1 | 1 | +0.046% (z +0.9) | +0.060% (z +0.5) | +0.3 (z +1.0) |
| TE starters | 2352 | 0.5 | 0 to 1 | 0.5 [0 to 1] | 0 0 0.5 0.5 0.6 | 0.6 | +0.000% (z +0.0) | -0.004% (z -0.1) | +0.5 (z +1.0) |
| Above the centre (22+) | 15754 | 0.8 | 0.4 to 1 | 0.7 [0.4 to 1] | 0.5 0.4 0.6 0.7 0.7 | 0.7 | +0.009% (z +0.7) | +0.009% (z +0.4) | +0.4 (z +1.0) |
| Below the centre | 13437 | 0.4 | 0 to 1 | 0.5 [0 to 1] | 1 1 0.5 0.5 0.5 | 0.5 | +0.000% (z +0.0) | +0.000% (z +0.0) | -0.4 (z -1.0) |
| RB above | 4303 | 0.6 | 0 to 1 | 0.5 [0 to 1] | 0.7 0.4 0.6 0.7 0.6 | 0.6 | +0.002% (z +0.2) | -0.001% (z -0.0) | +0.6 (z +1.2) |
| RB below | 3573 | 0 EDGE | 0 to 1 | 0.35 [0 to 0.7] | 1 0 0 0 0 | 0 | +0.023% (z +0.9) | -0.020% (z -0.3) | -0.6 (z -1.2) |
| WR above | 7160 | 0.9 | 0.4 to 1 | 0.7 [0.4 to 1] | 0.5 0.4 0.7 0.7 0.8 | 0.8 | +0.022% (z +0.8) | +0.055% (z +1.1) | +0 (z +0.0) |
| WR below | 6171 | 0.9 | 0 to 1 | 0.5 [0 to 1] | 1 1 1 1 1 | 1 | +0.007% (z +0.3) | -0.147% (z -1.7) | +0 (z +0.0) |
| TE above | 4291 | 0.5 | 0 to 1 | 0.5 [0 to 1] | 0 0 0.5 0.5 0.7 | 0.7 | +0.000% (z +0.0) | -0.051% (z -1.0) | +0.5 (z +1.0) |
| TE below | 3693 | 0 EDGE | 0 to 1 | 0.35 [0 to 0.7] | 0 0 0 0 0 | 0 | +0.026% (z +0.9) | -0.074% (z -1.0) | -0.5 (z -1.0) |

#### 1d. Nested choice by family (one value set for the rows named)

| Rows / family | Value chosen for each test season | Nested vs today | 2021 .. 2026 % | 2026 | Moved rows | Seasons won or tied | Path | Chosen on 2021-26 |
|---|---|---|---|---|---|---|---|---|
| All: flat | 2022: b 0.3 / below 0 / above 0 · 2023: b 0.25 / below 0 / above 0 · 2024: b 0.25 / below 0 / above 0 · 2025: b 0.3 / below 0 / above 0 · 2026: b 0.3 / below 0 / above 0 | +0.034% (z +1.4) | +0.00 -0.03 +0.13 +0.10 -0.05 +0.05 | +0.049% (z +0.7) | +0.044% (z +1.4) (n 21723) | 6 | sound | b 0.3 / below 0 / above 0 |
| All: line | 2022: b 0 / below 0.6 / above 0.6 · 2023: b 0 / below 0.5 / above 0.5 · 2024: b 0 / below 0.6 / above 0.6 · 2025: b 0 / below 0.7 / above 0.7 · 2026: b 0 / below 0.7 / above 0.7 | -0.000% (z -0.0) | +0.00 -0.01 +0.00 +0.01 +0.00 -0.00 | -0.004% (z -0.2) | -0.000% (z -0.0) (n 7205) | 5 | sound | b 0 / below 0.6 / above 0.6 |
| All: flat_line | 2022: b 0.25 / below 0.2 / above 0.2 · 2023: b 0.2 / below 0.1 / above 0.1 · 2024: b 0.25 / below 0.1 / above 0.1 · 2025: b 0.3 / below 0.1 / above 0.1 · 2026: b 0.25 / below 0.2 / above 0.2 | +0.032% (z +1.5) | +0.00 -0.02 +0.11 +0.10 -0.05 +0.04 | +0.045% (z +0.8) | +0.041% (z +1.5) (n 21739) | 6 | sound | b 0.25 / below 0.1 / above 0.1 |
| All: one_sided | 2022: b 0 / below 1 / above 0.5 · 2023: b 0 / below 1 / above 0.4 · 2024: b 0 / below 0.5 / above 0.6 · 2025: b 0 / below 0.5 / above 0.7 · 2026: b 0 / below 0.5 / above 0.7 | -0.005% (z -1.0) | +0.00 -0.01 -0.04 +0.01 +0.01 +0.01 | +0.005% (z +0.4) | -0.012% (z -0.5) (n 6046) | 5 | sound | b 0 / below 0.3 / above 0.7 |
| All: full | 2022: b 0.25 / below 0.45 / above 0.15 · 2023: b 0.2 / below 0.3 / above 0 · 2024: b 0.25 / below 0 / above 0.15 · 2025: b 0.3 / below 0 / above 0.15 · 2026: b 0.25 / below 0 / above 0.3 | +0.030% (z +1.3) | +0.00 -0.02 +0.09 +0.11 -0.04 +0.05 | +0.053% (z +0.9) | +0.038% (z +1.4) (n 21812) | 6 | sound | b 0.25 / below 0 / above 0.3 |
| RB: flat | 2022: b 0.4 / below 0 / above 0 · 2023: b 0.3 / below 0 / above 0 · 2024: b 0.25 / below 0 / above 0 · 2025: b 0.25 / below 0 / above 0 · 2026: b 0.2 / below 0 / above 0 | -0.032% (z -1.0) | +0.00 -0.08 -0.14 +0.03 -0.07 +0.05 | +0.053% (z +1.0) | -0.040% (z -1.0) (n 6316) | 4 | sound | b 0.25 / below 0 / above 0 |
| RB: line | 2022: b 0 / below 0.7 / above 0.7 · 2023: b 0 / below 0.4 / above 0.4 · 2024: b 0 / below 0.1 / above 0.1 · 2025: b 0 / below 0.4 / above 0.4 · 2026: b 0 / below 0.2 / above 0.2 | -0.009% (z -1.2) | +0.00 -0.04 +0.01 -0.01 +0.00 -0.00 | -0.004% (z -0.1) | -0.023% (z -1.1) (n 2720) | 5 | none | b 0 / below 0.3 / above 0.3 |
| RB: flat_line | 2022: b 0.4 / below 0 / above 0 · 2023: b 0.3 / below 0 / above 0 · 2024: b 0.25 / below 0 / above 0 · 2025: b 0.25 / below 0 / above 0 · 2026: b 0.2 / below 0 / above 0 | -0.032% (z -1.0) | +0.00 -0.08 -0.14 +0.03 -0.07 +0.05 | +0.053% (z +1.0) | -0.040% (z -1.0) (n 6316) | 4 | sound | b 0.25 / below 0 / above 0 |
| RB: one_sided | 2022: b 0 / below 1 / above 0.7 · 2023: b 0 / below 0 / above 0.4 · 2024: b 0 / below 0 / above 0.6 · 2025: b 0 / below 0 / above 0.7 · 2026: b 0 / below 0 / above 0.6 | -0.004% (z -0.5) | +0.00 -0.07 +0.05 +0.01 +0.00 -0.01 | -0.009% (z -0.3) | -0.010% (z -0.4) (n 2720) | 5 | sound | b 0 / below 0 / above 0.6 |
| RB: full | 2022: b 0.4 / below 0 / above 0 · 2023: b 0.3 / below 0 / above 0 · 2024: b 0.25 / below 0 / above 0.15 · 2025: b 0.25 / below 0 / above 0.15 · 2026: b 0.2 / below 0 / above 0.3 | -0.032% (z -1.0) | +0.00 -0.08 -0.14 +0.04 -0.07 +0.05 | +0.052% (z +0.9) | -0.040% (z -1.0) (n 6347) | 4 | sound | b 0.25 / below 0 / above 0.15 |
| WR: flat | 2022: b 0.3 / below 0 / above 0 · 2023: b 0.25 / below 0 / above 0 · 2024: b 0.35 / below 0 / above 0 · 2025: b 0.4 / below 0 / above 0 · 2026: b 0.35 / below 0 / above 0 | +0.100% (z +2.1) | +0.00 +0.06 +0.24 +0.18 -0.01 +0.13 | +0.131% (z +1.0) | +0.133% (z +2.1) (n 9657) | 6 | small win | b 0.35 / below 0 / above 0 |
| WR: line | 2022: b 0 / below 0.7 / above 0.7 · 2023: b 0 / below 0.7 / above 0.7 · 2024: b 0 / below 0.8 / above 0.8 · 2025: b 0 / below 0.8 / above 0.8 · 2026: b 0 / below 0.8 / above 0.8 | +0.009% (z +1.0) | +0.00 -0.00 +0.02 +0.02 +0.02 -0.00 | -0.004% (z -0.1) | +0.028% (z +0.9) (n 4046) | 6 | sound | b 0 / below 0.8 / above 0.8 |
| WR: flat_line | 2022: b 0.25 / below 0.3 / above 0.3 · 2023: b 0.25 / below 0.2 / above 0.2 · 2024: b 0.3 / below 0.2 / above 0.2 · 2025: b 0.35 / below 0.2 / above 0.2 · 2026: b 0.3 / below 0.3 / above 0.3 | +0.102% (z +2.3) | +0.00 +0.05 +0.26 +0.17 +0.01 +0.12 | +0.119% (z +1.0) | +0.134% (z +2.3) (n 9691) | 6 | small win | b 0.35 / below 0.2 / above 0.2 |
| WR: one_sided | 2022: b 0 / below 1 / above 0.5 · 2023: b 0 / below 1 / above 0.4 · 2024: b 0 / below 1 / above 0.7 · 2025: b 0 / below 1 / above 0.7 · 2026: b 0 / below 1 / above 0.8 | -0.000% (z -0.0) | +0.00 +0.02 -0.03 +0.02 +0.02 -0.03 | -0.031% (z -0.7) | +0.009% (z +0.2) (n 3650) | 6 | sound | b 0 / below 1 / above 0.8 |
| WR: full | 2022: b 0.25 / below 0.6 / above 0.15 · 2023: b 0.25 / below 0.6 / above 0 · 2024: b 0.3 / below 0.45 / above 0.15 · 2025: b 0.35 / below 0.45 / above 0.15 · 2026: b 0.3 / below 0.6 / above 0.3 | +0.092% (z +2.0) | +0.00 +0.08 +0.22 +0.17 +0.01 +0.08 | +0.078% (z +0.6) | +0.121% (z +2.0) (n 9751) | 6 | small win | b 0.35 / below 0 / above 0.15 |
| TE: flat | 2022: b 0 / below 0 / above 0 · 2023: b 0 / below 0 / above 0 · 2024: b 0 / below 0 / above 0 · 2025: b 0.1 / below 0 / above 0 · 2026: b 0.05 / below 0 / above 0 | -0.024% (z -1.0) | +0.00 -0.03 -0.03 -0.04 -0.04 -0.00 | -0.002% (z -0.0) | -0.063% (z -1.0) (n 3669) | 6 | none | b 0 / below 0 / above 0 |
| TE: line | 2022: b 0 / below 0 / above 0 · 2023: b 0 / below 0 / above 0 · 2024: b 0 / below 0 / above 0 · 2025: b 0 / below 0.3 / above 0.3 · 2026: b 0 / below 0.4 / above 0.4 | -0.017% (z -0.9) | +0.00 -0.03 -0.03 -0.04 -0.00 +0.01 | +0.006% (z +0.4) | -0.053% (z -0.9) (n 2402) | 6 | sound | b 0 / below 0.3 / above 0.3 |
| TE: flat_line | 2022: b 0 / below 0 / above 0 · 2023: b 0 / below 0 / above 0 · 2024: b 0 / below 0 / above 0 · 2025: b 0.1 / below 0.1 / above 0.1 · 2026: b 0 / below 0.4 / above 0.4 | -0.022% (z -1.1) | +0.00 -0.03 -0.03 -0.04 -0.03 +0.01 | +0.006% (z +0.4) | -0.059% (z -1.0) (n 3080) | 6 | none | b 0 / below 0.3 / above 0.3 |
| TE: one_sided | 2022: b 0 / below 0 / above 0 · 2023: b 0 / below 0 / above 0 · 2024: b 0 / below 0 / above 0.5 · 2025: b 0 / below 0 / above 0.5 · 2026: b 0 / below 0 / above 0.7 | -0.015% (z -0.8) | +0.00 -0.03 -0.03 -0.01 +0.04 -0.06 | -0.061% (z -1.4) | -0.020% (z -0.3) (n 1798) | 5 | none | b 0 / below 0 / above 0.5 |
| TE: full | 2022: b 0 / below 0 / above 0 · 2023: b 0 / below 0 / above 0 · 2024: b 0 / below 0 / above 0.45 · 2025: b 0.05 / below 0 / above 0.45 · 2026: b 0 / below 0 / above 0.6 | -0.016% (z -0.8) | +0.00 -0.03 -0.03 -0.01 +0.03 -0.05 | -0.047% (z -1.3) | -0.058% (z -1.0) (n 3102) | 5 | none | b 0 / below 0 / above 0.6 |

#### 1e. The pooled nested choice (flat + line) and the flat choice, scored on each position

- flat_line: RB -0.016% (z -0.6), 2026 +0.068% (z +0.9); WR +0.089% (z +2.4), 2026 +0.114% (z +1.2); TE -0.038% (z -0.9), 2026 -0.154% (z -1.3)
- flat: RB -0.015% (z -0.5), 2026 +0.078% (z +0.9); WR +0.095% (z +2.4), 2026 +0.125% (z +1.1); TE -0.044% (z -1.0), 2026 -0.174% (z -1.3)
- full: RB -0.024% (z -0.8), 2026 +0.066% (z +0.9); WR +0.093% (z +2.5), 2026 +0.144% (z +1.5); TE -0.046% (z -1.1), 2026 -0.184% (z -1.5)

#### 1f. Does the line add to the flat share? m (both sides, and one side at a time) with b at each position's 2021-26 flat optimum
- RB (b 0.25), m both sides: optimum 0, 95% 0 to 0.6, share of draws at 0: 70%, gain over flat alone +0.000% (z +0.0)
- RB (b 0.25), m below only: optimum 0, 95% 0 to 0.1, share of draws at 0: 96%, gain over flat alone +0.000% (z +0.0)
- RB (b 0.25), m above only: optimum 0.2, 95% 0 to 0.6, share of draws at 0: 40%, gain over flat alone +0.001% (z +0.1)
- WR (b 0.35), m both sides: optimum 0.2, 95% 0 to 0.6, share of draws at 0: 30%, gain over flat alone +0.002% (z +0.2)
- WR (b 0.35), m below only: optimum 0, 95% 0 to 0.6, share of draws at 0: 60%, gain over flat alone +0.000% (z +0.0)
- WR (b 0.35), m above only: optimum 0.2, 95% 0 to 0.6, share of draws at 0: 23%, gain over flat alone +0.004% (z +0.5)
- TE (b 0), m both sides: optimum 0.3, 95% 0 to 0.6, share of draws at 0: 44%, gain over flat alone +0.002% (z +0.1)
- TE (b 0), m below only: optimum 0, 95% 0 to 0.6, share of draws at 0: 78%, gain over flat alone +0.000% (z +0.0)
- TE (b 0), m above only: optimum 0.5, 95% 0 to 0.6, share of draws at 0: 32%, gain over flat alone +0.010% (z +0.3)

#### 1g. Shape curves (centre, dead, span moved alone) at today's maxima, pooled and by position

| centre | Rows | Optimum | 95% interval | Plateau (within 1 SE): centre [range] | Nested picks 2022..26 | 2021-25 pick | Optimum vs today | 2021-25 pick on 2026 | Cell vs rest: diff (z) |
|---|---|---|---|---|---|---|---|---|---|
| All | 29191 | 18 EDGE | 18 to 26 | 19 [18 to 20] | 26 26 19 18 18 | 18 | +0.031% (z +1.6) | +0.012% (z +0.3) | n/a |
| RB | 7876 | 18 EDGE | 18 to 26 | 18.5 [18 to 19] | 18 18 18 18 18 | 18 | +0.054% (z +1.9) | -0.025% (z -0.5) | +0 (z +0.0) |
| WR | 13331 | 18 EDGE | 18 to 26 | 22 [18 to 26] | 26 26 26 26 26 | 26 | +0.039% (z +1.3) | -0.045% (z -0.7) | -1 (z -0.2) |
| TE | 7984 | 21 | 18 to 26 | 22 [18 to 26] | 23 23 21 21 19 | 19 | +0.002% (z +0.2) | -0.126% (z -1.8) | +3 (z +0.8) |

| dead | Rows | Optimum | 95% interval | Plateau (within 1 SE): centre [range] | Nested picks 2022..26 | 2021-25 pick | Optimum vs today | 2021-25 pick on 2026 | Cell vs rest: diff (z) |
|---|---|---|---|---|---|---|---|---|---|
| All | 29191 | 0 EDGE | 0 to 0 | 0 [0 to 0] | 0 0 0 0 0 | 0 | +0.045% (z +2.6) | +0.013% (z +0.3) | n/a |
| RB | 7876 | 0 EDGE | 0 to 6 | 0 [0 to 0] | 0 0 0 0 0 | 0 | +0.036% (z +1.4) | +0.025% (z +0.5) | +0 (z +0.0) |
| WR | 13331 | 0 EDGE | 0 to 0 | 0 [0 to 0] | 0 0 0 0 0 | 0 | +0.086% (z +3.2) | +0.059% (z +1.0) | +0 (z +0.0) |
| TE | 7984 | 4 | 0 to 6 | 4 [2 to 6] | 6 6 4 4 4 | 4 | +0.005% (z +0.6) | +0.026% (z +1.2) | +4 (z +2.3) |

| span | Rows | Optimum | 95% interval | Plateau (within 1 SE): centre [range] | Nested picks 2022..26 | 2021-25 pick | Optimum vs today | 2021-25 pick on 2026 | Cell vs rest: diff (z) |
|---|---|---|---|---|---|---|---|---|---|
| All | 29191 | 3 EDGE | 3 to 15 | 9 [3 to 15] | 3 9 7 3 3 | 3 | +0.006% (z +0.3) | -0.016% (z -0.4) | n/a |
| RB | 7876 | 3 EDGE | 3 to 15 | 9 [3 to 15] | 3 3 15 3 3 | 3 | +0.004% (z +0.2) | -0.010% (z -0.2) | -2 (z -0.3) |
| WR | 13331 | 3 EDGE | 3 to 11.05 | 7 [3 to 11] | 5 7 5 3 3 | 3 | +0.023% (z +0.9) | +0.017% (z +0.3) | -12 (z -2.1) |
| TE | 7984 | 15 EDGE | 3 to 15 | 9 [3 to 15] | 15 15 15 15 11 | 11 | +0.003% (z +0.2) | +0.006% (z +0.4) | +12 (z +2.2) |

### 2. High-line lift (RB, TE)

#### 2a. Threshold, step form

| Cell | Rows | Optimum | 95% interval | Plateau (within 1 SE): centre [range] | Nested picks 2022..26 | 2021-25 pick | Optimum vs today | 2021-25 pick on 2026 | Cell vs rest: diff (z) |
|---|---|---|---|---|---|---|---|---|---|
| All | 15860 | 26.5 | 22 to 31 | 29.75 [26.5 to 32] | 22 30 26.5 26.5 26.5 | 26.5 | +0.060% (z +1.3) | +0.069% (z +0.8) | n/a |
| RB | 7876 | 27 | 22 to 31 | 26.75 [21 to 32] | 22 30 30.5 30.5 27 | 27 | +0.041% (z +0.7) | +0.095% (z +0.6) | +0.5 (z +0.1) |
| TE | 7984 | 26.5 | 24.4875 to 30.5 | 31 [26.5 to 32] | 20 29.5 26.5 26.5 26.5 | 26.5 | +0.132% (z +1.7) | +0.017% (z +0.1) | -0.5 (z -0.1) |
| Starters (top 24) | 4704 | 26.5 | 24 to 31 | 26.75 [24 to 27.5] | 27.5 30 26.5 26.5 26.5 | 26.5 | +0.099% (z +1.1) | +0.102% (z +0.5) | +6 (z +1.3) |
| Rest | 11156 | 20.5 | 20 to 30.5 | 29.25 [20 to 32] | 20 20.5 29.5 30.5 29.5 | 29.5 | +0.100% (z +2.6) | +0.149% (z +1.8) | -6 (z -1.3) |
| RB starters | 2352 | 24 | 24 to 28 | 27 [24 to 28] | 24 27.5 27.5 24 24 | 24 | +0.154% (z +1.5) | +0.299% (z +1.2) | +2 (z +0.7) |
| TE starters | 2352 | 26.5 | 21.5 to 30.5 | 26.5 [26.5 to 26.5] | 22.5 26.5 26.5 26.5 26.5 | 26.5 | +0.205% (z +1.4) | -0.039% (z -0.1) | +1 (z +0.4) |
| Rows implied 22+ | 8594 | 26.5 | 21.5 to 31 | 31 [26.5 to 32] | 22 30 26.5 26.5 26.5 | 26.5 | +0.105% (z +1.4) | +0.122% (z +0.8) | n/a |

#### 2b. Threshold, prop form

| Cell | Rows | Optimum | 95% interval | Plateau (within 1 SE): centre [range] | Nested picks 2022..26 | 2021-25 pick | Optimum vs today | 2021-25 pick on 2026 | Cell vs rest: diff (z) |
|---|---|---|---|---|---|---|---|---|---|
| All | 15860 | 21.5 | 20 to 31 | 28.75 [21.5 to 32] | 22 30 30.5 30.5 21.5 | 21.5 | +0.030% (z +0.7) | +0.020% (z +0.2) | n/a |
| RB | 7876 | 22 | 20 to 31 | 28.5 [21.5 to 32] | 22 30 22 22 22 | 22 | +0.062% (z +0.9) | +0.092% (z +0.7) | -8.5 (z -1.7) |
| TE | 7984 | 30.5 | 20.5 to 30.5 | 27.25 [20 to 32] | 22 29.5 29.5 30 26 | 26 | +0.048% (z +0.5) | -0.027% (z -0.2) | +8.5 (z +1.7) |
| Starters (top 24) | 4704 | 21.5 | 21.5 to 31 | 28.5 [21.5 to 32] | 26.5 30 30.5 21.5 21.5 | 21.5 | +0.002% (z +0.0) | -0.042% (z -0.2) | +1.5 (z +0.3) |
| Rest | 11156 | 20 EDGE | 20 to 31 | 29.75 [20 to 32] | 20 20 29.5 30.5 20 | 20 | +0.099% (z +2.7) | +0.088% (z +1.4) | -1.5 (z -0.3) |
| RB starters | 2352 | 23 | 21.5 to 31 | 26.5 [21.5 to 32] | 23 30 30.5 24 26.5 | 26.5 | +0.015% (z +0.2) | -0.114% (z -0.3) | +3 (z +0.7) |
| TE starters | 2352 | 21.5 | 20.5 to 30.5 | 28.75 [21.5 to 32] | 22 29.5 21.5 21.5 21.5 | 21.5 | +0.030% (z +0.3) | -0.143% (z -0.7) | -4.5 (z -1.2) |
| Rows implied 22+ | 8594 | 21.5 | 20.4875 to 31 | 28.25 [21.5 to 32] | 22 30 30.5 30.5 21.5 | 21.5 | +0.038% (z +0.5) | +0.038% (z +0.2) | n/a |

#### 2c. Threshold, fit form

| Cell | Rows | Optimum | 95% interval | Plateau (within 1 SE): centre [range] | Nested picks 2022..26 | 2021-25 pick | Optimum vs today | 2021-25 pick on 2026 | Cell vs rest: diff (z) |
|---|---|---|---|---|---|---|---|---|---|
| All | 15860 | 21 | 20 to 31 | 28.5 [21 to 32] | 26.5 30 30.5 21 21 | 21 | +0.051% (z +1.3) | +0.026% (z +0.4) | n/a |
| RB | 7876 | 21 | 20 to 31 | 28 [20 to 32] | 26.5 30 30.5 21.5 21.5 | 21.5 | +0.049% (z +1.3) | +0.081% (z +0.9) | -5 (z -1.0) |
| TE | 7984 | 26 | 20.5 to 30.5 | 24.5 [20 to 32] | 28.5 26 26 21 26 | 26 | +0.071% (z +0.8) | +0.000% (z +0.0) | +5 (z +1.0) |
| Starters (top 24) | 4704 | 22.5 | 20 to 31 | 21.5 [20 to 23] | 21.5 30 21 21 21 | 21 | +0.061% (z +0.9) | -0.032% (z -0.2) | -6 (z -1.6) |
| Rest | 11156 | 28.5 | 20.5 to 31 | 30.25 [28.5 to 32] | 29.5 30 29.5 30.5 30.5 | 30.5 | +0.096% (z +2.8) | +0.132% (z +1.5) | +6 (z +1.6) |
| RB starters | 2352 | 21 | 20 to 31 | 23.25 [20 to 26.5] | 21.5 27.5 21.5 21.5 21 | 21 | +0.064% (z +0.9) | +0.071% (z +0.4) | -7.5 (z -1.8) |
| TE starters | 2352 | 22.5 | 20 to 30.5 | 29 [20.5 to 32] | 22 22 26 21 21 | 21 | +0.063% (z +0.5) | -0.165% (z -0.8) | -7 (z -1.7) |
| Rows implied 22+ | 8594 | 21 | 20 to 31 | 29 [21 to 32] | 26.5 30 30.5 21 21 | 21 | +0.078% (z +1.2) | +0.056% (z +0.5) | n/a |

#### 2d. Curve, step form (vs today's 25) and the forms against each other


| Threshold | All | RB | TE | Starters | 2026 |
|---|---|---|---|---|---|
| 25.0 | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) |
| 20.0 | -0.050% (z -0.9) | -0.044% (z -0.6) | -0.061% (z -0.6) | -0.213% (z -1.8) | +0.014% (z +0.1) |
| 21.0 | -0.037% (z -0.7) | -0.024% (z -0.4) | -0.056% (z -0.6) | -0.154% (z -1.4) | +0.030% (z +0.3) |
| 22.0 | +0.002% (z +0.0) | +0.035% (z +0.6) | -0.045% (z -0.5) | -0.096% (z -0.9) | +0.051% (z +0.5) |
| 23.0 | -0.051% (z -1.2) | -0.020% (z -0.4) | -0.097% (z -1.3) | -0.134% (z -1.6) | +0.062% (z +0.6) |
| 24.0 | +0.003% (z +0.1) | +0.035% (z +0.7) | -0.043% (z -0.7) | +0.042% (z +0.6) | +0.058% (z +0.7) |
| 26.0 | -0.028% (z -0.6) | -0.079% (z -1.7) | +0.053% (z +0.5) | -0.088% (z -1.0) | +0.093% (z +1.3) |
| 27.0 | +0.048% (z +1.0) | +0.041% (z +0.7) | +0.059% (z +0.7) | +0.090% (z +1.0) | +0.075% (z +0.7) |
| 28.0 | +0.026% (z +0.5) | +0.020% (z +0.3) | +0.037% (z +0.4) | -0.007% (z -0.1) | +0.091% (z +0.8) |
| 29.0 | +0.007% (z +0.1) | -0.003% (z -0.1) | +0.021% (z +0.2) | -0.087% (z -0.8) | +0.031% (z +0.2) |
| 30.0 | +0.012% (z +0.2) | -0.007% (z -0.1) | +0.039% (z +0.4) | -0.076% (z -0.7) | +0.047% (z +0.3) |
| 31.0 | +0.027% (z +0.5) | +0.012% (z +0.2) | +0.048% (z +0.5) | -0.047% (z -0.4) | +0.066% (z +0.4) |
| 32.0 | +0.027% (z +0.5) | +0.012% (z +0.2) | +0.048% (z +0.5) | -0.047% (z -0.4) | +0.066% (z +0.4) |
| off | +0.027% (z +0.5) | +0.012% (z +0.2) | +0.048% (z +0.5) | -0.047% (z -0.4) | +0.066% (z +0.4) |

| Rows / family | Value chosen for each test season | Nested vs today | 2021 .. 2026 % | 2026 | Moved rows | Seasons won or tied | Path | Chosen on 2021-26 |
|---|---|---|---|---|---|---|---|---|
| RB + TE: step | 2022: step 22 · 2023: step 30 · 2024: step 26.5 · 2025: step 26.5 · 2026: step 26.5 | -0.046% (z -1.3) | +0.00 -0.11 -0.14 -0.16 +0.05 +0.07 | +0.069% (z +0.8) | -0.199% (z -1.3) (n 3813) | 3 | none | step 26.5 |
| RB + TE: prop | 2022: prop 22 · 2023: prop 30 · 2024: prop 30.5 · 2025: prop 30.5 · 2026: prop 21.5 | -0.093% (z -2.3) | +0.00 -0.17 -0.14 -0.22 -0.07 +0.02 | +0.020% (z +0.2) | -0.392% (z -2.3) (n 4342) | 3 | none | prop 21.5 |
| RB + TE: fit | 2022: fit 26.5 · 2023: fit 30 · 2024: fit 30.5 · 2025: fit 21 · 2026: fit 21 | -0.028% (z -0.8) | +0.00 +0.07 -0.10 -0.22 +0.05 +0.03 | +0.026% (z +0.4) | -0.179% (z -1.1) (n 4661) | 5 | none | fit 21 |
| RB + TE: any form or off | 2022: prop 22 · 2023: step 30 · 2024: step 26.5 · 2025: step 26.5 · 2026: step 26.5 | -0.056% (z -1.6) | +0.00 -0.17 -0.14 -0.16 +0.05 +0.07 | +0.069% (z +0.8) | -0.226% (z -1.4) (n 3706) | 3 | none | step 26.5 |
| RB: step | 2022: step 22 · 2023: step 30 · 2024: step 30.5 · 2025: step 30.5 · 2026: step 27 | -0.049% (z -1.0) | +0.00 +0.05 -0.19 -0.28 +0.01 +0.10 | +0.095% (z +0.6) | -0.261% (z -1.2) (n 1948) | 4 | none | step 27 |
| RB: prop | 2022: prop 22 · 2023: prop 30 · 2024: prop 22 · 2025: prop 22 · 2026: prop 22 | -0.017% (z -0.5) | +0.00 +0.01 -0.18 -0.14 +0.09 +0.09 | +0.092% (z +0.7) | -0.135% (z -1.1) (n 2844) | 4 | none | prop 22 |
| RB: fit | 2022: fit 26.5 · 2023: fit 30 · 2024: fit 30.5 · 2025: fit 21.5 · 2026: fit 21.5 | -0.034% (z -0.9) | +0.00 +0.03 -0.13 -0.28 +0.08 +0.08 | +0.081% (z +0.9) | -0.239% (z -1.4) (n 2278) | 4 | none | fit 21 |
| RB: any form or off | 2022: prop 22 · 2023: step 30 · 2024: prop 22 · 2025: prop 22 · 2026: prop 22 | -0.018% (z -0.5) | +0.00 +0.01 -0.19 -0.14 +0.09 +0.09 | +0.092% (z +0.7) | -0.139% (z -1.2) (n 2844) | 4 | none | prop 22 |
| TE: step | 2022: step 20 · 2023: step 29.5 · 2024: step 26.5 · 2025: step 26.5 · 2026: step 26.5 | -0.090% (z -1.3) | +0.00 -0.52 -0.07 -0.05 +0.06 +0.02 | +0.017% (z +0.1) | -0.196% (z -0.7) (n 2106) | 5 | none | step 26.5 |
| TE: prop | 2022: prop 22 · 2023: prop 29.5 · 2024: prop 29.5 · 2025: prop 30 · 2026: prop 26 | -0.144% (z -1.9) | +0.00 -0.47 -0.07 -0.13 -0.18 -0.03 | -0.027% (z -0.2) | -0.494% (z -1.5) (n 1817) | 5 | none | prop 26 |
| TE: fit | 2022: fit 28.5 · 2023: fit 26 · 2024: fit 26 · 2025: fit 21 · 2026: fit 26 | -0.030% (z -0.5) | +0.00 -0.02 -0.03 -0.10 -0.02 +0.00 | +0.000% (z +0.0) | -0.137% (z -0.4) (n 1934) | 6 | sound | fit 26 |
| TE: any form or off | 2022: prop 22 · 2023: fit 26 · 2024: step 26.5 · 2025: step 26.5 · 2026: step 26.5 | -0.076% (z -1.2) | +0.00 -0.47 -0.03 -0.05 +0.06 +0.02 | +0.017% (z +0.1) | -0.203% (z -0.8) (n 1817) | 5 | none | step 26.5 |

#### 2e. Guards: HI_LINE_MIN_ROWS and HI_LINE_CLIP at today's threshold

- RB: largest |g| served 0.138 (clip 0.3); first week with a lift 202106; min rows 25: 103 rows move, +0.055% (z +0.9); min rows 50: 69 rows move, +0.050% (z +1.1); min rows 100: 0 rows move, +0.000% (z +0.0); min rows 200: 80 rows move, +0.037% (z +1.6); min rows 400: 306 rows move, +0.048% (z +1.4); min rows 800: 769 rows move, +0.059% (z +1.5); clip 0.05: 940 rows move, +0.045% (z +2.6); clip 0.1: 54 rows move, +0.010% (z +1.9); clip 0.15: 0 rows move, +0.000% (z +0.0); clip 0.2: 0 rows move, +0.000% (z +0.0)
- TE: largest |g| served 0.230 (clip 0.3); first week with a lift 202107; min rows 25: 90 rows move, -0.003% (z -0.0); min rows 50: 90 rows move, -0.003% (z -0.0); min rows 100: 0 rows move, +0.000% (z +0.0); min rows 200: 126 rows move, +0.049% (z +0.9); min rows 400: 423 rows move, +0.028% (z +0.4); min rows 800: 1012 rows move, +0.051% (z +0.6); clip 0.05: 1784 rows move, +0.102% (z +1.9); clip 0.1: 402 rows move, +0.056% (z +2.1); clip 0.15: 93 rows move, +0.014% (z +1.1); clip 0.2: 22 rows move, +0.002% (z +0.5)

### 3. QB-change lean (WR, TE)

#### 3a. Weight (delta at today's 0.08)

| Cell | Rows | Optimum | 95% interval | Plateau (within 1 SE): centre [range] | Nested picks 2022..26 | 2021-25 pick | Optimum vs today | 2021-25 pick on 2026 | Cell vs rest: diff (z) |
|---|---|---|---|---|---|---|---|---|---|
| All | 21315 | 0.5 | 0.2 to 0.8025 | 0.5 [0.3 to 0.7] | 0.7 0.7 0.4 0.4 0.4 | 0.4 | +0.000% (z +0.0) | -0.020% (z -1.4) | n/a |
| WR | 13331 | 0.4 | 0.2 to 0.7 | 0.45 [0.2 to 0.7] | 0.6 0.5 0.4 0.4 0.3 | 0.3 | +0.002% (z +0.3) | -0.055% (z -1.7) | -0.6 (z -2.0) |
| TE | 7984 | 1 EDGE | 0.2 to 1 | 0.6 [0.2 to 1] | 0.9 1 0.5 0.7 1 | 1 | +0.022% (z +0.6) | +0.027% (z +0.2) | +0.6 (z +2.0) |
| Starters (top 24) | 4704 | 0.5 | 0 to 1 | 0.5 [0 to 1] | 0.4 0.7 0.2 0.4 0.4 | 0.4 | +0.000% (z +0.0) | -0.007% (z -0.4) | +0 (z +0.0) |
| Rest | 16611 | 0.5 | 0.2 to 0.8 | 0.5 [0.3 to 0.7] | 0.7 0.7 0.4 0.4 0.4 | 0.4 | +0.000% (z +0.0) | -0.028% (z -1.6) | +0 (z +0.0) |
| WR starters | 2352 | 0.1 | 0 to 1 | 0.5 [0 to 1] | 0.4 0.4 0.3 0.3 0.1 | 0.1 | +0.015% (z +0.4) | -0.006% (z -0.1) | -0.4 (z -1.2) |
| TE starters | 2352 | 1 EDGE | 0 to 1 | 0.65 [0.3 to 1] | 0.3 1 0 0.5 1 | 1 | +0.042% (z +0.8) | +0.068% (z +0.4) | +0.1 (z +0.3) |
| QB-change rows (today's rule) | 1998 | 0.5 | 0.2 to 0.8 | 0.45 [0.2 to 0.7] | 0.7 0.7 0.4 0.4 0.4 | 0.4 | +0.000% (z +0.0) | -0.207% (z -1.4) | n/a |
| QB-change starters (thin) | 235 | 0.4 | 0 to 1 | 0.5 [0 to 1] | 0.4 0.7 0.2 0.4 0.4 | 0.4 | +0.014% (z +0.1) | -0.125% (z -0.4) | n/a |

#### 3b. Delta (weight at today's 0.5); 'none' = a swap or first start only, shown as 0.3 in intervals

| Cell | Rows | Optimum | 95% interval | Plateau (within 1 SE): centre [range] | Nested picks 2022..26 | 2021-25 pick | Optimum vs today | 2021-25 pick on 2026 | Cell vs rest: diff (z) |
|---|---|---|---|---|---|---|---|---|---|
| All | 21315 | 0.06 | 0.02 to 0.1215 | 0.05 [0.02 to 0.08] | 0.04 0.08 0.08 0.06 0.06 | 0.06 | +0.000% (z +0.0) | -0.042% (z -1.0) | n/a |
| WR | 13331 | 0.08 | 0.02 to 0.3 | 0.11 [0.02 to 0.3] | 0.04 0.08 0.08 0.04 0.06 | 0.06 | +0.000% (z +0.0) | -0.072% (z -1.4) | +0.02 (z +0.3) |
| TE | 7984 | 0.06 | 0.02 to 0.08 | 0.05 [0.02 to 0.08] | 0.04 0.06 0.12 0.06 0.06 | 0.06 | +0.014% (z +0.6) | +0.029% (z +0.6) | -0.02 (z -0.3) |
| Starters (top 24) | 4704 | 0.06 | 0.02 to 0.12 | 0.09 [0.02 to 0.14] | 0.06 0.06 0.12 0.12 0.06 | 0.06 | +0.012% (z +0.5) | +0.003% (z +0.1) | +0.02 (z +0.3) |
| Rest | 16611 | 0.04 | 0.02 to 0.24 | 0.11 [0.02 to 0.3] | 0.04 0.04 0.04 0.04 0.04 | 0.04 | +0.005% (z +0.2) | -0.002% (z -0.0) | -0.02 (z -0.3) |
| WR starters | 2352 | 0.06 | 0.02 to 0.24 | 0.12 [0.02 to 0.3] | 0.06 0.06 0.06 0.06 0.06 | 0.06 | +0.033% (z +0.8) | -0.061% (z -0.9) | -0.02 (z -0.2) |
| TE starters | 2352 | 0.08 | 0.02 to 0.12 | 0.05 [0.02 to 0.08] | 0.12 0.12 0.12 0.12 0.08 | 0.08 | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.02 (z +0.5) |
| Rows flagged at 0.02 | 6007 | 0.06 | 0.02 to 0.1815 | 0.05 [0.02 to 0.08] | 0.04 0.08 0.08 0.06 0.06 | 0.06 | +0.005% (z +0.1) | -0.144% (z -1.0) | n/a |

#### 3c. Joint (delta, weight): optimum, interval, nested

- WR + TE: optimum delta 0.06, weight 0.4; 95% delta 0.02 to 0.1205, weight 0.2 to 0.9; in-sample vs today +0.001% (z +0.1)
- WR: optimum delta 0.02, weight 0.3; 95% delta 0.02 to 0.3, weight 0.2 to 0.9; in-sample vs today +0.004% (z +0.1)
- TE: optimum delta 0.06, weight 1; 95% delta 0.02 to 0.08, weight 0 to 1; in-sample vs today +0.043% (z +0.7)

| Rows / family | Value chosen for each test season | Nested vs today | 2021 .. 2026 % | 2026 | Moved rows | Seasons won or tied | Path | Chosen on 2021-26 |
|---|---|---|---|---|---|---|---|---|
| WR + TE: (delta, weight) | 2022: 0.04 / 0.5 · 2023: 0.08 / 0.7 · 2024: 0.06 / 0.4 · 2025: 0.06 / 0.4 · 2026: 0.06 / 0.4 | -0.023% (z -1.8) | +0.00 -0.09 -0.05 +0.02 +0.02 -0.05 | -0.050% (z -1.4) | -0.324% (z -2.1) (n 2071) | 3 | none | 0.06 / 0.4 |
| WR + TE: weight only (delta 0.08) | 2022: 0.08 / 0.7 · 2023: 0.08 / 0.7 · 2024: 0.08 / 0.4 · 2025: 0.08 / 0.4 · 2026: 0.08 / 0.4 | -0.011% (z -1.7) | +0.00 +0.00 -0.05 +0.00 +0.00 -0.02 | -0.020% (z -1.4) | -0.164% (z -1.6) (n 1637) | 4 | none | 0.08 / 0.5 |
| WR + TE: delta only (weight 0.5) | 2022: 0.04 / 0.5 · 2023: 0.08 / 0.5 · 2024: 0.08 / 0.5 · 2025: 0.06 / 0.5 · 2026: 0.06 / 0.5 | -0.017% (z -1.4) | +0.00 -0.09 +0.00 +0.00 +0.02 -0.04 | -0.042% (z -1.0) | -0.393% (z -0.9) (n 633) | 4 | none | 0.06 / 0.5 |
| WR: (delta, weight) | 2022: 0.04 / 0.4 · 2023: 0.08 / 0.5 · 2024: 0.08 / 0.4 · 2025: 0.04 / 0.4 · 2026: 0.04 / 0.3 | -0.024% (z -1.6) | +0.00 -0.06 +0.00 +0.01 -0.01 -0.08 | -0.077% (z -1.6) | -0.187% (z -1.3) (n 1463) | 4 | none | 0.04 / 0.3 |
| WR: weight only (delta 0.08) | 2022: 0.08 / 0.6 · 2023: 0.08 / 0.5 · 2024: 0.08 / 0.4 · 2025: 0.08 / 0.4 · 2026: 0.08 / 0.3 | -0.006% (z -0.8) | +0.00 -0.00 +0.00 +0.01 +0.02 -0.06 | -0.055% (z -1.7) | -0.061% (z -0.5) (n 870) | 5 | none | 0.08 / 0.4 |
| WR: delta only (weight 0.5) | 2022: 0.04 / 0.5 · 2023: 0.08 / 0.5 · 2024: 0.08 / 0.5 · 2025: 0.04 / 0.5 · 2026: 0.06 / 0.5 | -0.032% (z -1.8) | +0.00 -0.08 +0.00 +0.00 -0.04 -0.07 | -0.072% (z -1.4) | -1.004% (z -1.9) (n 515) | 4 | none | 0.08 / 0.5 |
| TE: (delta, weight) | 2022: 0.06 / 1 · 2023: 0.06 / 1 · 2024: 0.12 / 0.8 · 2025: 0.08 / 0.7 · 2026: 0.06 / 1 | -0.032% (z -0.8) | +0.00 +0.04 -0.27 -0.11 +0.06 +0.08 | +0.085% (z +0.6) | -0.504% (z -1.1) (n 690) | 4 | none | 0.06 / 1 |
| TE: weight only (delta 0.08) | 2022: 0.08 / 0.9 · 2023: 0.08 / 1 · 2024: 0.08 / 0.5 · 2025: 0.08 / 0.7 · 2026: 0.08 / 1 | -0.000% (z -0.0) | +0.00 +0.05 -0.14 +0.00 +0.06 +0.03 | +0.027% (z +0.2) | -0.064% (z -0.1) (n 424) | 5 | sound | 0.08 / 1 |
| TE: delta only (weight 0.5) | 2022: 0.04 / 0.5 · 2023: 0.06 / 0.5 · 2024: 0.12 / 0.5 · 2025: 0.06 / 0.5 · 2026: 0.06 / 0.5 | -0.024% (z -1.2) | +0.00 -0.10 -0.04 -0.09 +0.05 +0.03 | +0.029% (z +0.6) | -0.497% (z -0.9) (n 340) | 4 | none | 0.06 / 0.5 |

#### 3d. The weight each kind of QB change picks (delta at 0.02 so every band can lean; the cell's own rows)

| Kind of change | Rows | Optimum | 95% interval | Plateau (within 1 SE): centre [range] | Nested picks 2022..26 | 2021-25 pick | Optimum vs today | 2021-25 pick on 2026 | Cell vs rest: diff (z) |
|---|---|---|---|---|---|---|---|---|---|
| swap or first start | 628 | 0.5 | 0.2 to 1 | 0.6 [0.2 to 1] | 0.3 0.4 0.3 0.4 0.4 | 0.4 | +0.000% (z +0.0) | -0.272% (z -1.3) | n/a |
| quality change 0.02-0.05 | 2595 | 0.2 | 0 to 0.5 | 0.25 [0 to 0.5] | 0.1 0.1 0.1 0.1 0.1 | 0.1 | +0.088% (z +1.0) | +0.161% (z +1.5) | n/a |
| quality change 0.05-0.08 | 1414 | 0 EDGE | 0 to 0.7 | 0.35 [0 to 0.7] | 0.4 0 0 0 0.1 | 0.1 | +0.012% (z +0.3) | -0.126% (z -0.9) | n/a |
| quality change 0.08-0.11 | 744 | 0.7 | 0.2 to 1 | 0.65 [0.3 to 1] | 0.7 0.7 0.6 0.5 0.6 | 0.6 | +0.117% (z +0.6) | +0.390% (z +2.0) | n/a |
| quality change 0.11-0.14 | 348 | 0.1 | 0 to 0.9 | 0.45 [0 to 0.9] | 1 0.8 0 0.2 0.2 | 0.2 | +0.356% (z +0.6) | +0.484% (z +0.4) | n/a |
| quality change 0.14-9 (thin) | 278 | 0.3 | 0 to 1 | 0.5 [0 to 1] | 1 0.8 0.4 0.4 0.3 | 0.3 | +0.061% (z +0.1) | +0.146% (z +0.1) | n/a |
| WR swap or first start | 391 | 0.5 | 0.2 to 1 | 0.6 [0.2 to 1] | 0.3 0.3 0.3 0.4 0.3 | 0.3 | +0.000% (z +0.0) | -0.747% (z -1.5) | n/a |
| WR quality change 0.02-0.05 | 1660 | 0.2 | 0.1 to 0.6 | 0.35 [0.1 to 0.6] | 0.4 0.2 0.1 0.2 0.1 | 0.1 | +0.096% (z +0.9) | +0.179% (z +1.4) | n/a |
| WR quality change 0.05-0.08 | 913 | 0 EDGE | 0 to 0.6 | 0.3 [0 to 0.6] | 0.1 0 0 0.4 0.3 | 0.3 | -0.013% (z -0.3) | -0.646% (z -1.4) | n/a |
| WR quality change 0.08-0.11 | 494 | 0.6 | 0.2 to 1 | 0.6 [0.2 to 1] | 0.7 0.7 0.7 0.5 0.5 | 0.5 | +0.032% (z +0.3) | +0.000% (z +0.0) | n/a |
| WR quality change 0.11-0.14 (thin) | 230 | 0 EDGE | 0 to 0.4 | 0.2 [0 to 0.4] | 0 0 0 0 0 | 0 | +0.934% (z +1.0) | +0.289% (z +0.1) | n/a |
| WR quality change 0.14-9 (thin) | 194 | 0.5 | 0 to 1 | 0.25 [0 to 0.5] | 1 1 0.6 0.3 0.3 | 0.3 | +0.000% (z +0.0) | -0.014% (z -0.0) | n/a |
| TE swap or first start (thin) | 237 | 0.1 | 0 to 1 | 0.5 [0 to 1] | 0.7 1 0.3 0 0.9 | 0.9 | +0.034% (z +0.1) | -0.098% (z -0.1) | n/a |
| TE quality change 0.02-0.05 | 935 | 0 EDGE | 0 to 0.8 | 0.15 [0 to 0.3] | 0 0 0 0 0 | 0 | +0.125% (z +2.4) | +0.110% (z +0.8) | n/a |
| TE quality change 0.05-0.08 | 501 | 0.2 | 0 to 1 | 0.5 [0 to 1] | 1 0.7 0 0 0.2 | 0.2 | +0.132% (z +0.8) | +0.410% (z +1.1) | n/a |
| TE quality change 0.08-0.11 (thin) | 250 | 1 EDGE | 0 to 1 | 0.75 [0.5 to 1] | 0.3 0.9 0 0.7 1 | 1 | +0.864% (z +1.0) | +2.131% (z +1.1) | n/a |
| TE quality change 0.11-0.14 (thin) | 118 | 1 EDGE | 0 to 1 | 0.5 [0 to 1] | 1 1 1 1 1 | 1 | +0.526% (z +0.3) | n/a | n/a |
| TE quality change 0.14-9 (thin) | 84 | 0.4 | 0 to 1 | 0.2 [0 to 0.4] | 1 0 0.4 1 0.4 | 0.4 | +0.904% (z +2.4) | n/a | n/a |

#### 3e. RB: the delta only moves triggered recency's qb trigger

| Cell | Rows | Optimum | 95% interval | Plateau (within 1 SE): centre [range] | Nested picks 2022..26 | 2021-25 pick | Optimum vs today | 2021-25 pick on 2026 | Cell vs rest: diff (z) |
|---|---|---|---|---|---|---|---|---|---|
| RB | 7876 | 0.3 EDGE | 0.02 to 0.3 | 0.12 [0.02 to 0.3] | 0.12 0.12 0.3 0.12 0.3 | 0.3 | +0.006% (z +1.3) | -0.007% (z -0.5) | n/a |

### 4. Triggered recency weight

| Cell | Rows | Optimum | 95% interval | Plateau (within 1 SE): centre [range] | Nested picks 2022..26 | 2021-25 pick | Optimum vs today | 2021-25 pick on 2026 | Cell vs rest: diff (z) |
|---|---|---|---|---|---|---|---|---|---|
| All | 29191 | -0 | -0.1 to 0.125 | 0.025 [-0.075 to 0.125] | 0.075 -0.025 -0.025 -0 -0.025 | -0.025 | +0.009% (z +0.6) | -0.058% (z -1.5) | n/a |
| RB | 7876 | 0.075 | -0.1 to 0.15 | 0.025 [-0.1 to 0.15] | 0.275 0.075 0.1 0.1 0.025 | 0.025 | +0.002% (z +0.3) | -0.052% (z -0.9) | +0.1 (z +1.0) |
| WR | 13331 | -0 | -0.1 to 0.200625 | 0.05 [-0.1 to 0.2] | -0 -0.05 -0.1 -0.05 -0.075 | -0.075 | +0.009% (z +0.5) | -0.144% (z -2.1) | -0.025 (z -0.2) |
| TE | 7984 | -0.025 | -0.1 to 0.225 | 0.0125 [-0.1 to 0.125] | -0.1 -0.1 0.025 -0.025 -0.025 | -0.025 | +0.028% (z +0.9) | +0.099% (z +1.7) | -0.05 (z -0.5) |
| Starters (top 24) | 7056 | -0.025 | -0.1 to 0.125 | 0.0125 [-0.1 to 0.125] | -0 -0.1 -0.05 -0.025 -0.05 | -0.05 | +0.024% (z +0.7) | -0.075% (z -0.8) | -0.075 (z -0.7) |
| Rest | 22135 | 0.05 | -0.075625 to 0.225 | 0.0625 [-0.1 to 0.225] | 0.175 0.025 0.025 0.05 -0 | -0 | +0.002% (z +0.3) | -0.043% (z -1.6) | +0.075 (z +0.7) |
| RB starters | 2352 | -0 | -0.1 to 0.15 | 0.0375 [-0.1 to 0.175] | 0.3 -0.025 0.025 0.075 -0.025 | -0.025 | +0.019% (z +0.3) | -0.088% (z -0.5) | -0.15 (z -1.0) |
| WR starters | 2352 | -0.1 EDGE | -0.1 to 0.200625 | 0.075 [-0.1 to 0.25] | -0.1 -0.1 -0.1 -0.1 -0.1 | -0.1 | +0.041% (z +0.5) | -0.265% (z -1.6) | -0.125 (z -0.8) |
| TE starters | 2352 | -0 | -0.1 to 0.325 | 0.1 [-0.1 to 0.3] | -0.1 -0.1 0.05 -0 0.05 | 0.05 | +0.022% (z +0.5) | +0.061% (z +1.4) | +0.1 (z +0.7) |
| Triggered rows | 8182 | 0.025 | -0.075 to 0.15 | 0.025 [-0.075 to 0.125] | 0.075 -0.025 -0.025 -0 -0.025 | -0.025 | +0.018% (z +0.5) | -0.305% (z -1.5) | n/a |
| RB triggered | 2323 | 0.075 | -0.1 to 0.15 | 0.0375 [-0.075 to 0.15] | 0.275 0.075 0.1 0.1 0.025 | 0.025 | +0.003% (z +0.1) | -0.245% (z -0.9) | +0.075 (z +0.7) |
| WR triggered | 3756 | 0.05 | -0.1 to 0.25 | 0.075 [-0.1 to 0.25] | -0 -0.05 -0.1 -0.05 -0.075 | -0.075 | +0.009% (z +0.3) | -0.794% (z -2.1) | +0.025 (z +0.2) |
| TE triggered | 2103 | -0.05 | -0.1 to 0.2 | 0.0125 [-0.1 to 0.125] | -0.1 -0.1 0.025 -0.025 -0.025 | -0.025 | +0.108% (z +0.8) | +0.568% (z +1.7) | -0.125 (z -1.2) |
| type return | 1596 | 0.1 | -0.1 to 0.4 | 0.125 [-0.1 to 0.35] | -0.075 0.175 0.1 0.05 -0.05 | -0.05 | +0.000% (z +0.0) | -0.458% (z -1.4) | +0.075 (z +0.5) |
| type mate | 4719 | 0.1 | -0.05 to 0.2 | 0.0875 [-0.025 to 0.2] | 0.2 0.075 0.1 0.15 0.075 | 0.075 | +0.000% (z +0.0) | -0.039% (z -0.8) | +0.175 (z +2.1) |
| type team (thin) | 97 | 0.4 EDGE | -0.1 to 0.4 | 0.15 [-0.1 to 0.4] | 0.4 0.4 0.4 0.4 0.4 | 0.4 | +0.480% (z +0.2) | n/a | n/a |
| type caller | 536 | -0.05 | -0.1 to 0.4 | 0.15 [-0.1 to 0.4] | 0.4 0.4 0.025 0.025 -0.025 | -0.025 | +0.084% (z +0.4) | n/a | -0.075 (z -0.4) |
| type jump | 2399 | 0.075 | -0.05 to 0.2 | 0.0625 [-0.05 to 0.175] | 0.275 -0.025 -0.025 0.025 -0.025 | -0.025 | +0.002% (z +0.0) | -1.197% (z -1.7) | +0.125 (z +1.4) |
| type qb | 1381 | 0.2 | -0.1 to 0.350625 | 0.15 [-0.1 to 0.4] | 0.4 0.275 0.275 -0.025 0.15 | 0.15 | +0.016% (z +0.2) | +0.043% (z +0.4) | +0.2 (z +1.3) |
| RB return | 431 | 0.375 | -0.1 to 0.4 | 0.15 [-0.1 to 0.4] | 0.275 0.4 0.4 0.375 0.275 | 0.275 | +0.188% (z +0.4) | +0.687% (z +1.1) | +0.3 (z +1.8) |
| RB mate | 1283 | 0.175 | 0.075 to 0.35 | 0.225 [0.1 to 0.35] | 0.3 0.3 0.3 0.325 0.275 | 0.275 | +0.076% (z +0.8) | -0.851% (z -1.1) | +0.275 (z +3.1) |
| RB caller (thin) | 145 | 0.4 EDGE | -0.1 to 0.4 | 0.15 [-0.1 to 0.4] | 0.4 0.4 0.4 0.4 0.4 | 0.4 | +0.956% (z +0.8) | n/a | n/a |
| RB jump | 751 | 0.025 | -0.1 to 0.15 | 0.025 [-0.1 to 0.15] | 0.275 0.025 0.025 -0.025 -0.075 | -0.075 | +0.080% (z +0.3) | -2.669% (z -1.3) | -0.15 (z -1.0) |
| RB qb | 470 | -0.1 EDGE | -0.1 to -0.024375 | -0.1 [-0.1 to -0.1] | -0.1 -0.1 -0.1 -0.1 -0.1 | -0.1 | +0.680% (z +1.8) | +0.487% (z +0.8) | -0.2 (z -2.4) |
| WR return | 696 | -0.05 | -0.1 to 0.4 | 0.15 [-0.1 to 0.4] | -0.05 -0.05 -0.1 -0.1 -0.1 | -0.1 | +0.051% (z +0.3) | -0.749% (z -1.2) | -0.1 (z -0.5) |
| WR mate | 2192 | -0.05 | -0.1 to 0.225 | 0.075 [-0.1 to 0.25] | -0.1 -0.1 -0.1 -0.1 -0.1 | -0.1 | +0.047% (z +0.4) | -0.620% (z -1.0) | -0.2 (z -1.2) |
| WR team (thin) | 97 | 0.4 EDGE | -0.1 to 0.4 | 0.15 [-0.1 to 0.4] | 0.4 0.4 0.4 0.4 0.4 | 0.4 | +0.480% (z +0.2) | n/a | n/a |
| WR caller (thin) | 262 | -0.05 | -0.1 to 0.4 | 0.15 [-0.1 to 0.4] | 0.4 0.025 0.025 0.025 0.025 | 0.025 | +0.098% (z +0.3) | n/a | n/a |
| WR jump | 1052 | 0.225 | -0.075 to 0.325 | 0.1875 [0.025 to 0.35] | 0.325 -0 -0.1 0.075 0.025 | 0.025 | +0.195% (z +0.8) | -1.412% (z -2.1) | +0.325 (z +2.6) |
| WR qb | 620 | 0.4 EDGE | 0.198125 to 0.4 | 0.3625 [0.325 to 0.4] | 0.4 0.4 0.4 0.4 0.4 | 0.4 | +0.659% (z +1.6) | +1.289% (z +1.2) | +0.45 (z +3.8) |
| TE return | 469 | -0.1 EDGE | -0.1 to 0.150625 | -0.0125 [-0.1 to 0.075] | -0.1 -0.1 -0.1 -0.1 -0.1 | -0.1 | +0.226% (z +1.0) | +0.486% (z +0.8) | -0.075 (z -0.6) |
| TE mate | 1244 | -0.05 | -0.1 to 0.250625 | 0.0625 [-0.1 to 0.225] | 0.1 0.125 0.15 0.025 -0.025 | -0.025 | +0.086% (z +0.6) | +0.509% (z +1.2) | +0.05 (z +0.3) |
| TE caller (thin) | 129 | -0.1 EDGE | -0.1 to 0.4 | -0.1 [-0.1 to -0.1] | -0.1 -0.1 -0.1 -0.1 -0.1 | -0.1 | +1.050% (z +1.9) | n/a | n/a |
| TE jump | 596 | -0.025 | -0.1 to 0.35 | 0.125 [-0.1 to 0.35] | -0.1 -0.1 0.15 0.175 0.175 | 0.175 | +0.124% (z +0.4) | -0.976% (z -2.1) | +0.075 (z +0.5) |
| TE qb (thin) | 291 | 0.4 EDGE | -0.1 to 0.4 | 0.4 [0.4 to 0.4] | -0.1 0.4 0.4 0.4 0.4 | 0.4 | +0.650% (z +1.1) | +0.993% (z +1.0) | n/a |
| weeks 5-8 | 926 | -0.1 EDGE | -0.1 to 0.128125 | -0.1 [-0.1 to -0.1] | -0.1 -0.1 -0.1 -0.1 -0.1 | -0.1 | +0.257% (z +1.4) | -0.289% (z -0.5) | -0.15 (z -1.6) |
| weeks 9-12 | 2517 | -0.025 | -0.1 to 0.15 | 0.025 [-0.1 to 0.15] | -0 -0.1 -0.1 -0.075 -0.1 | -0.1 | +0.057% (z +0.6) | -0.383% (z -0.9) | -0.1 (z -0.9) |
| weeks 13+ | 4739 | 0.125 | -0.05 to 0.225 | 0.0625 [-0.05 to 0.175] | 0.2 0.025 0.025 0.1 0.025 | 0.025 | +0.002% (z +0.1) | -0.351% (z -1.3) | +0.2 (z +2.1) |

#### 4b. Curve


| w | All | RB | WR | TE | Triggered | 2026 |
|---|---|---|---|---|---|---|
| -0.1 | -0.007% (z -0.3) | -0.043% (z -0.7) | -0.000% (z -0.0) | +0.023% (z +0.5) | -0.055% (z -0.6) | -0.103% (z -1.7) |
| -0.05 | +0.004% (z +0.2) | -0.018% (z -0.4) | +0.006% (z +0.2) | +0.028% (z +0.7) | -0.008% (z -0.1) | -0.072% (z -1.6) |
| -0 | +0.009% (z +0.6) | -0.004% (z -0.1) | +0.009% (z +0.5) | +0.025% (z +1.0) | +0.015% (z +0.3) | -0.044% (z -1.4) |
| 0.05 | +0.007% (z +1.0) | +0.001% (z +0.1) | +0.007% (z +0.8) | +0.014% (z +1.1) | +0.017% (z +0.7) | -0.020% (z -1.3) |
| 0.1 | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) | +0.000% (z +0.0) |
| 0.15 | -0.014% (z -2.1) | -0.019% (z -1.2) | -0.009% (z -1.0) | -0.019% (z -1.5) | -0.044% (z -1.8) | +0.007% (z +0.5) |
| 0.2 | -0.035% (z -2.6) | -0.051% (z -1.7) | -0.022% (z -1.2) | -0.042% (z -1.6) | -0.114% (z -2.3) | +0.001% (z +0.0) |
| 0.25 | -0.062% (z -3.1) | -0.092% (z -2.0) | -0.041% (z -1.6) | -0.068% (z -1.8) | -0.209% (z -2.9) | -0.015% (z -0.4) |
| 0.3 | -0.098% (z -3.6) | -0.142% (z -2.3) | -0.068% (z -2.0) | -0.100% (z -2.0) | -0.331% (z -3.5) | -0.035% (z -0.6) |
| 0.4 | -0.194% (z -4.9) | -0.280% (z -3.1) | -0.149% (z -3.0) | -0.173% (z -2.3) | -0.668% (z -4.8) | -0.103% (z -1.3) |

| Rows / family | Value chosen for each test season | Nested vs today | 2021 .. 2026 % | 2026 | Moved rows | Seasons won or tied | Path | Chosen on 2021-26 |
|---|---|---|---|---|---|---|---|---|
| RB + WR + TE | 2022: 0.075 · 2023: -0.025 · 2024: -0.025 · 2025: -0 · 2026: -0.025 | -0.001% (z -0.0) | +0.00 +0.02 +0.02 -0.04 +0.06 -0.06 | -0.058% (z -1.5) | -0.021% (z -0.3) (n 6484) | 5 | none | -0 |
| RB | 2022: 0.275 · 2023: 0.075 · 2024: 0.1 · 2025: 0.1 · 2026: 0.025 | -0.046% (z -1.7) | +0.00 -0.21 -0.02 +0.00 +0.00 -0.05 | -0.052% (z -0.9) | -0.317% (z -1.8) (n 1028) | 5 | none | 0.05 |
| WR | 2022: -0 · 2023: -0.05 · 2024: -0.1 · 2025: -0.05 · 2026: -0.075 | -0.009% (z -0.3) | +0.00 +0.06 +0.15 -0.18 +0.07 -0.14 | -0.144% (z -2.1) | -0.091% (z -0.7) (n 2945) | 4 | none | -0.025 |
| TE | 2022: -0.1 · 2023: -0.1 · 2024: 0.025 · 2025: -0.025 · 2026: -0.025 | -0.008% (z -0.2) | +0.00 +0.04 -0.23 +0.04 +0.01 +0.10 | +0.099% (z +1.7) | -0.012% (z -0.1) (n 1678) | 5 | sound | -0.025 |

## Tables: second pass (score.py final)

### F1. Base share and line term, RB + WR (TE its own cell)

| Flat share b | Rows | Optimum | 95% interval | Plateau (within 1 SE): centre [range] | Nested picks 2022..26 | 2021-25 pick | Optimum vs today | 2021-25 pick on 2026 | Cell vs rest: diff (z) |
|---|---|---|---|---|---|---|---|---|---|
| RB + WR | 21207 | 0.35 | 0.2 to 0.45 | 0.3 [0.2 to 0.4] | 0.35 0.3 0.3 0.35 0.3 | 0.3 | +0.090% (z +2.0) | +0.108% (z +1.4) | n/a |
| RB | 7876 | 0.25 | 0 to 0.45 | 0.2 [0 to 0.4] | 0.4 0.3 0.25 0.25 0.2 | 0.2 | +0.045% (z +1.1) | +0.053% (z +1.0) | -0.1 (z -0.8) |
| WR | 13331 | 0.35 | 0.25 to 0.5 | 0.35 [0.25 to 0.45] | 0.3 0.25 0.35 0.4 0.35 | 0.35 | +0.122% (z +2.0) | +0.131% (z +1.0) | +0.1 (z +0.8) |
| Starters | 4704 | 0.45 | 0.24875 to 0.65 | 0.425 [0.25 to 0.6] | 0.35 0.25 0.4 0.4 0.4 | 0.4 | +0.151% (z +1.5) | +0.305% (z +1.7) | +0.2 (z +1.6) |
| Rest | 16503 | 0.25 | 0.1 to 0.4 | 0.3 [0.2 to 0.4] | 0.35 0.3 0.25 0.3 0.25 | 0.25 | +0.071% (z +1.9) | +0.039% (z +0.5) | -0.2 (z -1.6) |

| Line m with b = 0.25 | Rows | Optimum | 95% interval | Plateau (within 1 SE): centre [range] | Nested picks 2022..26 | 2021-25 pick | Optimum vs today | 2021-25 pick on 2026 | Cell vs rest: diff (z) |
|---|---|---|---|---|---|---|---|---|---|
| RB + WR | 21207 | 0.2 | 0 to 0.6 | 0.25 [0 to 0.5] | 0.3 0.1 0.1 0.2 0.2 | 0.2 | +0.088% (z +2.7) | +0.097% (z +1.4) | n/a |
| RB | 7876 | 0 EDGE | 0 to 0.5 | 0.15 [0 to 0.3] | 0.2 0 0 0 0 | 0 | +0.045% (z +1.1) | +0.067% (z +1.0) | -0.4 (z -1.7) |
| WR | 13331 | 0.4 | 0 to 0.6 | 0.3 [0 to 0.6] | 0.3 0.2 0.4 0.4 0.4 | 0.4 | +0.118% (z +2.5) | +0.107% (z +1.0) | +0.4 (z +1.7) |

| Line m with b = 0.3 | Rows | Optimum | 95% interval | Plateau (within 1 SE): centre [range] | Nested picks 2022..26 | 2021-25 pick | Optimum vs today | 2021-25 pick on 2026 | Cell vs rest: diff (z) |
|---|---|---|---|---|---|---|---|---|---|
| RB + WR | 21207 | 0.1 | 0 to 0.4025 | 0.2 [0 to 0.4] | 0.2 0 0.1 0.1 0.1 | 0.1 | +0.091% (z +2.4) | +0.108% (z +1.4) | n/a |
| RB | 7876 | 0 EDGE | 0 to 0.3 | 0.05 [0 to 0.1] | 0.1 0 0 0 0 | 0 | +0.041% (z +0.8) | +0.078% (z +0.9) | -0.3 (z -1.5) |
| WR | 13331 | 0.3 | 0 to 0.6 | 0.3 [0 to 0.6] | 0.3 0.1 0.2 0.3 0.3 | 0.3 | +0.124% (z +2.2) | +0.119% (z +1.0) | +0.3 (z +1.5) |

| Line m with b = 0.35 | Rows | Optimum | 95% interval | Plateau (within 1 SE): centre [range] | Nested picks 2022..26 | 2021-25 pick | Optimum vs today | 2021-25 pick on 2026 | Cell vs rest: diff (z) |
|---|---|---|---|---|---|---|---|---|---|
| RB + WR | 21207 | 0 EDGE | 0 to 0.3 | 0.15 [0 to 0.3] | 0.1 0 0 0 0 | 0 | +0.090% (z +2.0) | +0.116% (z +1.3) | n/a |
| RB | 7876 | 0 EDGE | 0 to 0.2 | 0 [0 to 0] | 0 0 0 0 0 | 0 | +0.034% (z +0.6) | +0.089% (z +0.9) | -0.2 (z -1.1) |
| WR | 13331 | 0.2 | 0 to 0.6 | 0.2 [0 to 0.4] | 0.2 0 0.2 0.2 0.2 | 0.2 | +0.125% (z +2.0) | +0.126% (z +0.9) | +0.2 (z +1.1) |

| Rows / family | Value chosen for each test season | Nested vs today | 2021 .. 2026 % | 2026 | Moved rows | Seasons won or tied | Path | Chosen on 2021-26 |
|---|---|---|---|---|---|---|---|---|
| RB + WR: flat | 2022: b 0.35 / m 0 · 2023: b 0.3 / m 0 · 2024: b 0.3 / m 0 · 2025: b 0.35 / m 0 · 2026: b 0.3 / m 0 | +0.054% (z +1.7) | +0.00 +0.01 +0.13 +0.11 -0.04 +0.11 | +0.108% (z +1.4) | +0.069% (z +1.7) (n 16036) | 6 | sound | b 0.3 / m 0 |
| RB + WR: flat + line | 2022: b 0.3 / m 0.2 · 2023: b 0.25 / m 0.1 · 2024: b 0.3 / m 0.1 · 2025: b 0.35 / m 0 · 2026: b 0.3 / m 0.1 | +0.052% (z +1.7) | +0.00 +0.01 +0.12 +0.12 -0.04 +0.11 | +0.108% (z +1.4) | +0.067% (z +1.7) (n 16036) | 6 | sound | b 0.3 / m 0.1 |
| RB: flat | 2022: b 0.4 / m 0 · 2023: b 0.3 / m 0 · 2024: b 0.25 / m 0 · 2025: b 0.25 / m 0 · 2026: b 0.2 / m 0 | -0.032% (z -1.0) | +0.00 -0.08 -0.14 +0.03 -0.07 +0.05 | +0.053% (z +1.0) | -0.040% (z -1.0) (n 6316) | 4 | sound | b 0.25 / m 0 |
| RB: flat + line | 2022: b 0.4 / m 0 · 2023: b 0.3 / m 0 · 2024: b 0.25 / m 0 · 2025: b 0.25 / m 0 · 2026: b 0.2 / m 0 | -0.032% (z -1.0) | +0.00 -0.08 -0.14 +0.03 -0.07 +0.05 | +0.053% (z +1.0) | -0.040% (z -1.0) (n 6316) | 4 | sound | b 0.25 / m 0 |
| WR: flat | 2022: b 0.3 / m 0 · 2023: b 0.25 / m 0 · 2024: b 0.35 / m 0 · 2025: b 0.4 / m 0 · 2026: b 0.35 / m 0 | +0.100% (z +2.1) | +0.00 +0.06 +0.24 +0.18 -0.01 +0.13 | +0.131% (z +1.0) | +0.133% (z +2.1) (n 9657) | 6 | small win | b 0.35 / m 0 |
| WR: flat + line | 2022: b 0.25 / m 0.3 · 2023: b 0.25 / m 0.2 · 2024: b 0.3 / m 0.2 · 2025: b 0.35 / m 0.2 · 2026: b 0.3 / m 0.3 | +0.102% (z +2.3) | +0.00 +0.05 +0.26 +0.17 +0.01 +0.12 | +0.119% (z +1.0) | +0.134% (z +2.3) (n 9691) | 6 | small win | b 0.35 / m 0.2 |

The RB + WR nested flat + line choice on each position: RB -0.027% (z -0.8), 2026 +0.079% (z +0.9), moved -0.033% (z -0.8); WR +0.099% (z +2.2), 2026 +0.125% (z +1.1), moved +0.130% (z +2.2)

2021-25 pick (proposed for 2026): flat + line b 0.3 / m 0.1; flat b 0.3 / m 0; on 2021-26: b 0.3 / m 0.1
Pooled optimum (flat + line): b 0.3 / m 0.1; 95% b 0.19875 to 0.45, m 0 to 0.5; share of draws with m = 0: 44%, with b = 0: 0%

Band hole (diagnostic): share outside 22-25 / inside

| Rows / family | Value chosen for each test season | Nested vs today | 2021 .. 2026 % | 2026 | Moved rows | Seasons won or tied | Path | Chosen on 2021-26 |
|---|---|---|---|---|---|---|---|---|
| RB + WR: hole | 2022: out 0.45 / in 0 · 2023: out 0.35 / in 0 · 2024: out 0.4 / in 0.1 · 2025: out 0.45 / in 0 · 2026: out 0.4 / in 0 | +0.063% (z +1.9) | +0.00 -0.02 +0.14 +0.20 -0.02 +0.09 | +0.091% (z +1.1) | +0.094% (z +1.6) (n 12524) | 6 | sound | out 0.4 / in 0 |
| RB: hole | 2022: out 0.55 / in 0 · 2023: out 0.35 / in 0.2 · 2024: out 0.25 / in 0.2 · 2025: out 0.25 / in 0.2 · 2026: out 0.25 / in 0.2 | -0.073% (z -2.0) | +0.00 -0.33 -0.16 +0.03 -0.07 +0.07 | +0.073% (z +1.1) | -0.113% (z -2.0) (n 5906) | 3 | none | out 0.25 / in 0.2 |
| WR: hole | 2022: out 0.4 / in 0 · 2023: out 0.35 / in 0 · 2024: out 0.45 / in 0 · 2025: out 0.5 / in 0 · 2026: out 0.45 / in 0 | +0.141% (z +2.8) | +0.00 +0.12 +0.29 +0.32 +0.07 +0.05 | +0.049% (z +0.4) | +0.261% (z +2.8) (n 6900) | 6 | small win | out 0.45 / in 0 |

Hole against the flat nested choice on the same rows: +0.009% (z +0.4)

### F2. High-line lift: the share scoring above the number, and the clip
- Rows at 25+, served 1+: above the number 51.6% without the lift, 48.6% with today's (3187 rows); RB 51.5% -> 49.2%, TE 51.6% -> 47.7%; under 25: 50.3%
- Rows at 25+, starters: above the number 54.6% without the lift, 50.5% with today's (1488 rows); RB 54.3% -> 51.0%, TE 55.0% -> 49.9%; under 25: 49.6%
- Rows at 25+, served 1+, not starters: above the number 48.9% without the lift, 46.9% with today's (1699 rows); RB 49.4% -> 48.0%, TE 47.8% -> 45.1%; under 25: 50.6%

By band, rows served 1+:

| Implied | Rows | Above the number, no lift (RB + TE) | SE | RB | TE | With today's lift |
|---|---|---|---|---|---|---|
| 0-17 | 954 | 50.8% | 1.6 | 50.8% | 50.9% | 50.8% |
| 17-19 | 1364 | 49.6% | 1.4 | 49.2% | 50.3% | 49.6% |
| 19-21 | 2016 | 51.2% | 1.1 | 51.8% | 50.4% | 51.2% |
| 21-22 | 1088 | 48.7% | 1.5 | 48.5% | 49.0% | 48.7% |
| 22-23 | 1125 | 52.3% | 1.5 | 51.6% | 53.2% | 52.3% |
| 23-24 | 1098 | 48.2% | 1.5 | 48.3% | 48.0% | 48.2% |
| 24-25 | 1095 | 50.3% | 1.5 | 50.8% | 49.7% | 50.3% |
| 25-26 | 978 | 52.5% | 1.6 | 51.7% | 53.5% | 49.8% |
| 26-27 | 671 | 51.4% | 1.9 | 51.8% | 50.9% | 48.0% |
| 27-28 | 580 | 50.9% | 2.1 | 51.0% | 50.6% | 47.8% |
| 28-30 | 675 | 51.0% | 1.9 | 51.4% | 50.3% | 48.1% |
| 30-99 | 283 | 51.6% | 3.0 | 50.9% | 52.6% | 48.4% |
- RB + TE, served 1+: calibration optimum threshold 25.5 (RMS gap 0.67 points; today's 25: 1.18; no lift 1.19); 95% 20 to 30.5; nested picks 2022..26 29.5 29.5 30.5 20.5 25.5; on 2021-26 25.5
- RB, served 1+: calibration optimum threshold 25.5 (RMS gap 0.69 points; today's 25: 0.76; no lift 1.23); 95% 20 to 29; nested picks 2022..26 22 20 20 20 25; on 2021-26 25.5
- TE, served 1+: calibration optimum threshold 20.5 (RMS gap 1.11 points; today's 25: 1.92; no lift 1.52); 95% 20 to 29.5125; nested picks 2022..26 26 25.5 20.5 20.5 20.5; on 2021-26 20.5
- RB + TE starters: calibration optimum threshold 25 (RMS gap 1.87 points; today's 25: 1.87; no lift 3.82); 95% 22.4625 to 27; nested picks 2022..26 27 27 27 25 25; on 2021-26 25
- RB starters: calibration optimum threshold 27 (RMS gap 2.31 points; today's 25: 3.10; no lift 4.05); 95% 22.5 to 27.5; nested picks 2022..26 24 27 27 24 27; on 2021-26 27
- TE starters: calibration optimum threshold 25 (RMS gap 1.80 points; today's 25: 1.80; no lift 4.21); 95% 20.5 to 27; nested picks 2022..26 23 23 25 25 25; on 2021-26 25

| HI_LINE_CLIP | Rows | Optimum | 95% interval | Plateau (within 1 SE): centre [range] | Nested picks 2022..26 | 2021-25 pick | Optimum vs today | 2021-25 pick on 2026 | Cell vs rest: diff (z) |
|---|---|---|---|---|---|---|---|---|---|
| RB + TE | 15860 | 0.05 | 0 to 0.075 | 0.025 [0 to 0.05] | 0 0 0.025 0.05 0.05 | 0.05 | +0.068% (z +2.7) | +0.039% (z +1.0) | n/a |
| RB | 7876 | 0.025 | 0 to 0.05 | 0.05 [0.025 to 0.075] | 0 0 0.025 0.025 0.025 | 0.025 | +0.049% (z +1.3) | +0.042% (z +0.4) | -0.025 (z -0.6) |
| TE | 7984 | 0.05 | 0 to 0.1 | 0.05 [0.025 to 0.075] | 0 0.025 0.05 0.05 0.05 | 0.05 | +0.102% (z +1.9) | +0.062% (z +0.7) | +0.025 (z +0.6) |
| Starters | 4704 | 0.05 | 0.025 to 0.1 | 0.05 [0.025 to 0.075] | 0.025 0.025 0.05 0.05 0.05 | 0.05 | +0.097% (z +2.0) | +0.039% (z +0.5) | +0.05 (z +1.8) |
| Rows implied 25+ | 4199 | 0.05 | 0 to 0.075 | 0.0375 [0.025 to 0.05] | 0 0 0.025 0.05 0.05 | 0.05 | +0.203% (z +2.6) | +0.148% (z +1.0) | n/a |

| Rows / family | Value chosen for each test season | Nested vs today | 2021 .. 2026 % | 2026 | Moved rows | Seasons won or tied | Path | Chosen on 2021-26 |
|---|---|---|---|---|---|---|---|---|
| RB + TE: clip | 2022: 0 · 2023: 0 · 2024: 0.025 · 2025: 0.05 · 2026: 0.05 | -0.003% (z -0.1) | +0.00 +0.12 -0.10 -0.09 +0.01 +0.04 | +0.039% (z +1.0) | -0.027% (z -0.2) (n 2909) | 5 | sound | 0.05 |
| RB: clip | 2022: 0 · 2023: 0 · 2024: 0.025 · 2025: 0.025 · 2026: 0.025 | -0.003% (z -0.1) | +0.00 +0.13 -0.12 -0.12 +0.04 +0.04 | +0.042% (z +0.4) | -0.030% (z -0.2) (n 1569) | 4 | sound | 0.025 |
| TE: clip | 2022: 0 · 2023: 0.025 · 2024: 0.05 · 2025: 0.05 · 2026: 0.05 | +0.021% (z +0.4) | +0.00 +0.11 -0.01 -0.01 -0.02 +0.06 | +0.062% (z +0.7) | +0.102% (z +0.4) (n 1505) | 6 | sound | 0.05 |
  served 1+: - clip 0.05: rows at 25+ above the number 48.6% -> 49.5% (no lift 51.6%)
  served 1+: - clip 0.1: rows at 25+ above the number 48.6% -> 48.7% (no lift 51.6%)
  starters: - clip 0.05: rows at 25+ above the number 50.5% -> 51.7% (no lift 54.6%)
  starters: - clip 0.1: rows at 25+ above the number 50.5% -> 50.6% (no lift 54.6%)

### F3. Triggered recency: the two cells over 3 SE

| Weight | Rows | Optimum | 95% interval | Plateau (within 1 SE): centre [range] | Nested picks 2022..26 | 2021-25 pick | Optimum vs today | 2021-25 pick on 2026 | Cell vs rest: diff (z) |
|---|---|---|---|---|---|---|---|---|---|
| RB mate rows | 1283 | 0.175 | 0.099375 to 0.35 | 0.225 [0.1 to 0.35] | 0.3 0.3 0.3 0.325 0.275 | 0.275 | +0.076% (z +0.8) | -0.851% (z -1.1) | n/a |
| RB mate rows, starters | 407 | 0.15 | 0 to 0.35 | 0.2 [0.05 to 0.35] | 0.3 0 0.225 0.3 0.3 | 0.3 | +0.052% (z +0.4) | -3.179% (z -2.0) | -0.2 (z -1.3) |

| Rows / family | Value chosen for each test season | Nested vs today | 2021 .. 2026 % | 2026 | Moved rows | Seasons won or tied | Path | Chosen on 2021-26 |
|---|---|---|---|---|---|---|---|---|
| RB mate rows | 2022: 0.3 · 2023: 0.3 · 2024: 0.3 · 2025: 0.325 · 2026: 0.275 | -0.015% (z -0.4) | +0.00 -0.03 +0.13 +0.08 -0.15 -0.10 | -0.097% (z -1.2) | -0.147% (z -0.5) (n 1013) | 4 | none | 0.25 |

RB mate rows: 2021-25 pick 0.275; on 2021-26 0.25

| Weight | Rows | Optimum | 95% interval | Plateau (within 1 SE): centre [range] | Nested picks 2022..26 | 2021-25 pick | Optimum vs today | 2021-25 pick on 2026 | Cell vs rest: diff (z) |
|---|---|---|---|---|---|---|---|---|---|
| WR qb rows | 620 | 0.55 | 0.19875 to 0.95 | 0.575 [0.25 to 0.9] | 0.65 0.65 0.65 0.5 0.5 | 0.5 | +0.772% (z +1.3) | +1.698% (z +1.2) | n/a |
| WR qb rows, starters (thin) | 79 | 0.15 | 0 to 1 | 0.5 [0 to 1] | 1 1 1 0.65 0.45 | 0.45 | n/a | n/a | n/a |

| Rows / family | Value chosen for each test season | Nested vs today | 2021 .. 2026 % | 2026 | Moved rows | Seasons won or tied | Path | Chosen on 2021-26 |
|---|---|---|---|---|---|---|---|---|
| WR qb rows | 2022: 0.65 · 2023: 0.65 · 2024: 0.65 · 2025: 0.5 · 2026: 0.5 | +0.014% (z +0.5) | +0.00 +0.06 -0.03 -0.06 +0.04 +0.08 | +0.076% (z +1.2) | +0.365% (z +0.5) (n 534) | 6 | sound | 0.55 |

WR qb rows: 2021-25 pick 0.5; on 2021-26 0.55

### F4. The wired set (blend_model.R1_DERIVED), switch on against off

R1_DERIVED = {"lean": {"RB": {"base": 0.3, "max": 0.1}, "WR": {"base": 0.3, "max": 0.1}}, "trigger_w": {"WR": {"qb": 0.5}}, "hi_line_clip": {"RB": 0.05, "TE": 0.05}}

| Position | Fixed set, 2021-26 (in-sample to 2025) | 2021 .. 2026 % | 2026 (out of sample) | Moved rows | Top 24 | Coin rate before -> after |
|---|---|---|---|---|---|---|
| RB lean weight, blend_model's own (switch on) against the vector path: max difference 0.0e+00 | | | | | | |
| RB | +0.089% (z +1.8) | +0.56 -0.00 -0.15 +0.03 -0.05 +0.10 | +0.101% (z +1.2) | +0.089% (z +1.7) (n 7698) | +0.153% (z +2.0) | 49.0% -> 48.6% |
| RB pick-right: top-24 pairs / top-36 pairs / top-36 within 3 | 59.69% -> 59.83% (z +1.3, 27048 pairs) | 63.42% -> 63.49% (z +1.0, 61740 pairs) | 55.44% -> 55.60% (z +1.0, 26637 pairs) | | 2026: 64.42% -> 64.81% (z +1.6, 3588 pairs) | 65.13% -> 65.32% (z +1.8, 8190 pairs) | 54.90% -> 55.37% (z +1.8, 3370 pairs) | | | |
| WR lean weight, blend_model's own (switch on) against the vector path: max difference 0.0e+00 | | | | | | |
| WR | +0.151% (z +2.6) | +0.14 +0.10 +0.28 +0.13 +0.05 +0.20 | +0.201% (z +1.6) | +0.158% (z +2.6) (n 12430) | +0.198% (z +1.7) | 49.9% -> 48.8% |
| WR pick-right: top-24 pairs / top-36 pairs / top-36 within 3 | 58.31% -> 58.37% (z +0.3, 27048 pairs) | 59.04% -> 59.28% (z +1.9, 61740 pairs) | 54.70% -> 55.09% (z +1.9, 37960 pairs) | | 2026: 57.65% -> 57.71% (z +0.1, 3588 pairs) | 61.34% -> 61.44% (z +0.3, 8190 pairs) | 56.14% -> 56.32% (z +0.3, 4606 pairs) | | | |
| TE lean weight, blend_model's own (switch on) against the vector path: max difference 0.0e+00 | | | | | | |
| TE | +0.102% (z +1.9) | +0.40 +0.15 +0.02 -0.01 -0.02 +0.06 | +0.062% (z +0.7) | +0.444% (z +1.9) (n 1784) | +0.140% (z +1.4) | 46.2% -> 46.5% |
| TE pick-right: top-24 pairs / top-36 pairs / top-36 within 3 | 61.41% -> 61.47% (z +0.9, 27048 pairs) | 65.74% -> 65.77% (z +0.8, 61740 pairs) | 57.50% -> 57.56% (z +0.8, 31409 pairs) | | 2026: 62.15% -> 62.32% (z +0.7, 3588 pairs) | 64.64% -> 64.73% (z +0.7, 8190 pairs) | 56.98% -> 57.14% (z +0.7, 4410 pairs) | | | |
