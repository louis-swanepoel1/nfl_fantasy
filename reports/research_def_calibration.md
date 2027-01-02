# DEF calibration: does our defence number read low?

**DEF does not read low; the registered fix fails; closed with no change (task 3, 2 Jan 2027).**

- **Miss size (MAE against points scored), primary `season_drift_shift`:** 5.1495 → 5.1500, −0.0006 points
  (−0.01%), z −0.87 pooled 2013-26 (6,617 rows, seasons equal); 2021-26 −0.00003, z −2.74. Per season z:
  2013 −0.84, 2014 −0.49, 2015 −0.70, 2016 +0.05, 2017 −0.03, 2018 −0.83, 2019 −0.98, 2020 −0.27 (2013-2020 pooled
  only) | 2021 −1.26, 2022 +0.73, 2023 −0.20, 2024 −1.40, 2025 −2.05, 2026 −3.16 (each a few ten-thousandths of a point).
- **Pick-right on close pairs:** change exactly 0 on every season and pooled (65,801 pairs within 3.0, set once from
  the control; control 56.4% right; z 0.00): a league-wide shift cannot reorder defences.
- **Bias:** 50.1% of defences scored above our number on the walk (z +0.22); every season 47.7-52.5%; 2026 51.2%;
  2026 Weeks 13+ 53.3% on 122 rows (z +0.43). The ledger's 60% / Week 16 71% is one week (without it 51.3% on 40
  rows), and the published number is not below the walk's (+0.10 mean).
- **The answer:** `protocol.verdict` not adopted on every path (2-SE and small-win: z not above 2 SE, 2 of 6 seasons
  won or tied; sound path: pooled and targeted z clear −1 but 2025 and 2026 are both below z −2, two seasons block).
  Passing rule (adopt AND pick-right z ≥ −1): FAIL, `primary_passes: false`. The derived K is beyond every grid value
  (extended to 102,400, the curve never turns): "no shift", which is today's served number.
- **Every variant, all failing or diagnostic:** primary on the 7-point grid −0.03% (z −2.11); `drift_unshrunk` −0.40%
  (z −4.06, worse in all 14 seasons); `fit_median_def` −0.04% (z −0.32; pick-right +0.02 points of %, z +0.19);
  `calib_def_edges` −0.07% (z −0.65; pick-right 0); `live_walk_gap`: no live-only bias.
- **Behind an OFF switch:** nothing. No module, switch, model, page or live file changed; `git diff origin/main
  --stat` lists only `reports/` and `scripts/dev/defcalib/`. No season guard is proposed (nothing to switch on).
- **For the owner to decide:** nothing now; this closes the "DEF reads low" question. Recommendation: re-read the
  ledger's DEF coin rate after the first four graded weeks of 2027.
- **Follow-ups named by task 2 (not scored):** (1) Weeks 13+ over all seasons read 52.0% above (z +1.91, one of 96
  cells): if pursued, one registered primary, a late-season level term fitted on earlier seasons only; today's check
  leans against it. (2) 2026 defensive TDs 0.076 a game against 0.117-0.140 in 2020-25: a note for the season-end
  full check (it points down, not up).

Research only; nothing live changed. Registry: `reports/registry/def_calibration_20270102.jsonl` (idea
`def_calibration`, registered 2 Jan 2027 before any fix was scored). Numbers: `reports/research_def_calibration.json`,
made by `scripts/dev/defcalib/measure.py` (reruns from the cached control in about 1 second).

## 1. Where the bias is (task 1, 2 Jan 2027)

**Verdict: DEF does not read low.** (a) On the walk pooled: no, 50.1% of defences scored above our number
(z +0.22). (b) In 2026: no, 51.2% (z +0.39). (c) In 2026 Weeks 13+: no, 53.3% on 122 rows (z +0.43). (d) Only in
the ledger's live numbers: no, the published number is on average 0.10 points *above* the walk's, and the walk's own
number gives the same picture on the same rows (62.0% against the published 59.9%). The evidence that started this
is one week: Week 16 of 2026, when 75% of all 32 defences beat our number on the walk too. Of 96 cells looked at,
2 are beyond 2 SE (chance alone gives about 4), both single weeks of 2026 (Week 16 and Week 9), and none clears
the bar for 96 looks (z 3.47). No fix is scored or proposed here.

### The control: the DEF number as served on main today

own_model Base, inputs `model, opp_implied, wind, def_nq_late, elim_late`, mean + median shift (interp on
`CALIB_EDGES`), ridge 100 (`derived_calib`), `derived_kdef` on (`NQ_VET_STARTS` 1), `FIELDS_VERSION` 22, walked by
`own_model_eval.walk_window` on the wide window. 6,617 scored rows, 2013-26.

- Spot check, 5 rows against own_model's own fit and predict (pure Python, today's switches): largest difference
  2e-14 (PHI 2026 Wk 16, NE 2026 Wk 14, BAL 2024 Wk 10, DEN 2022 Wk 5, HOU 2021 Wk 3).
- The wide rows (2013-2020) store `def_nq_late` at 16 career starts; it was re-made at 1 for them with the K/DEF
  priors job's own code (12 rows flip). Today's rows already store it at 1 (0 of them differ when re-made).
- **2026 weeks present: 2 to 16.** Main's harness stops at Week 12 (`calibrate.LAST_WEEK`), but the row files for
  Weeks 13-16 are in the cache; they are loaded in this script's process only, with their fields made by
  `own_model.add_fields`. No shared cache was rewritten. Week 1 is never on the walk (no earlier game); Week 17 has
  no row file (24 of its 26 ledger rows were still to play when this ran).
- Against the pre-28-Dec control (`.cache/kdefpriors/control_DEF.npy`, 6,495 shared rows): 4,506 rows (69.4%)
  differ by 0.05+, mean difference -0.010; share above 49.9% before, 50.1% now; MAE 5.17 before, 5.16 now.

Saved for task 2: `.cache/defcalib/control_DEF_served.npy` and `control_DEF_served_keys.json` (season, week, team,
points scored), plus `def_rows.json.gz` (each row's inputs and stat line).

### Per season (points scored minus our number)

"Share above" counts ties half. z is against 50%, with the SE clustered by season-week (defences of one week move
together; it is the z led with here, and the plain binomial z differs by under 0.5 everywhere). Pick-right is the
control's own hit rate on close pairs (within 3.0), same week.

| Season | Rows | MAE | Pick-right, close pairs | Share above | z | Mean error | Median error |
|---|---|---|---|---|---|---|---|
| 2013 | 470 | 5.49 | 55.7% | 51.5% | +0.64 | +1.01 | +0.19 |
| 2014 | 479 | 5.58 | 54.9% | 50.1% | +0.06 | +1.02 | +0.00 |
| 2015 | 479 | 5.48 | 56.5% | 48.9% | -0.65 | +0.90 | -0.19 |
| 2016 | 477 | 5.09 | 57.2% | 48.2% | -0.83 | +0.89 | -0.22 |
| 2017 | 481 | 5.33 | 57.0% | 52.2% | +0.99 | +1.22 | +0.27 |
| 2018 | 452 | 5.28 | 56.5% | 48.2% | -0.89 | +0.99 | -0.12 |
| 2019 | 474 | 5.55 | 56.1% | 49.6% | -0.18 | +1.10 | -0.14 |
| 2020 | 467 | 4.93 | 55.3% | 51.8% | +0.68 | +1.16 | +0.19 |
| 2021 | 478 | 5.05 | 56.3% | 49.8% | -0.14 | +1.17 | -0.07 |
| 2022 | 478 | 4.69 | 55.4% | 52.5% | +1.09 | +0.98 | +0.27 |
| 2023 | 480 | 5.20 | 57.4% | 47.7% | -1.41 | +0.91 | -0.25 |
| 2024 | 479 | 4.79 | 57.8% | 50.3% | +0.16 | +0.91 | +0.04 |
| 2025 | 478 | 5.03 | 57.5% | 49.8% | -0.10 | +1.07 | -0.02 |
| 2026 | 445 | 4.60 | 56.2% | 51.2% | +0.39 | +1.05 | +0.31 |
| **2013-26, seasons equal** | 6,617 | 5.15 | | 50.1% | +0.22 | +1.03 | +0.02 |
| **2021-26, seasons equal** | 2,838 | 4.89 | | 50.2% | +0.25 | +1.02 | +0.05 |

The mean error of about +1.0 every season is by design: the number is a median and defence scores have a long
upper tail. The median error is within 0.31 of zero in every season.

### The cuts

Cells under 300 rows are thin. Every 2026 cell below the season level is thin.

| Cut | 2013-26: rows, share above, z | 2021-26 | 2026 |
|---|---|---|---|
| Weeks 1-6 | 2,112, 49.6%, -0.39 | 924, 49.4%, -0.44 | 153, 49.7%, -0.09 |
| Weeks 7-12 | 2,361, 48.9%, -1.14 | 1,029, 49.9%, -0.11 | 170, 51.2%, +0.22 |
| Weeks 13+ | 2,144, 52.0%, **+1.91** | 885, 51.5%, +0.86 | 122, 53.3%, +0.43 |
| Home | 3,329, 49.6%, -0.52 | 1,423, 50.4%, +0.33 | 224, 48.7%, -0.42 |
| Away | 3,288, 50.7%, +0.74 | 1,415, 50.0%, +0.03 | 221, 53.8%, +0.86 |
| Opp QB: expected starter | 6,509, 50.2%, +0.31 | 2,772, 50.2%, +0.21 | 418, 51.4%, +0.45 |
| Opp QB: new starter, late (`def_nq_late`) | 23, 56.5%, +0.63 | 15, 66.7%, +1.29 | 5, 80.0%, +1.34 |
| Opp QB: new starter, other (`def_nq`) | 85, 44.7%, -0.91 | 51, 47.1%, -0.37 | 22, 40.9%, -0.71 |
| Our number, lowest quarter (to 5.7) | 1,655, 51.4%, +1.06 | 896, 50.9%, +0.52 | 161, 55.3%, +1.13 |
| Our number, 2nd quarter | 1,654, 49.3%, -0.57 | 700, 49.0%, -0.60 | 79, 40.5%, -1.56 |
| Our number, 3rd quarter | 1,654, 50.1%, +0.05 | 731, 50.8%, +0.42 | 171, 51.5%, +0.36 |
| Our number, top quarter | 1,654, 49.8%, -0.19 | 511, 49.9%, -0.05 | 34, 55.9%, +0.89 |
| Expected points allowed under 17 | 429, 49.7%, -0.15 | 215, 50.7%, +0.23 | 30, 50.0%, 0.00 |
| 17-20 | 1,217, 52.0%, +1.41 | 561, 51.7%, +0.84 | 85, 54.1%, +0.63 |
| 20-23 | 1,852, 49.9%, -0.05 | 793, 51.3%, +0.89 | 125, 49.6%, -0.11 |
| 23-26 | 1,826, 48.6%, -1.17 | 756, 47.8%, -1.26 | 120, 54.2%, +0.69 |
| 26+ | 1,293, 50.9%, +0.59 | 513, 50.3%, +0.13 | 85, 47.1%, -0.53 |

- The opposing-QB cut uses the rows' own fields: `def_nq` (a new starter this week) and `def_nq_late` (new and a
  career backup or late pick, at today's 1 start). The rows carry no separate "backup" flag; `opp_qb` is only his id.
- The nearest thing to a pattern is **Weeks 13+ over all 14 seasons: 52.0%, z +1.91**, median error +0.21. By
  season it is above 50% in 9 of 14 and not beyond 2 SE in any (2022 +1.94, 2017 +1.76, 2016 +1.69; 2019 -1.88,
  2025 -0.78; 2026 +0.43). It is one of 96 cells and under 2 SE, so it is a lead for task 2's reading, not a finding.
- **2026 week by week** (28-32 rows each): eight weeks below 50%, seven above. Week 16: 75.0% (binomial z +2.83, mean
  error +3.27); Week 9: 73.3% (z +2.56). Week 13: 42.9%, Week 14: 36.7%, Week 15: 56.2%. One week is a single
  cluster, so these z values are binomial and overstate: the 32 defences of a week are not independent.

**By the points the defence actually allowed** (this conditions on the result, so it shows the spread, not a bias;
not counted among the 96 cells):

| Points allowed | Rows 2013-26 | Share above | Median error | 2026 rows, share, median error |
|---|---|---|---|---|
| 0 | 68 | 100.0% | +13.13 | 3, 100%, +13.52 |
| 1-6 | 234 | 99.1% | +9.28 | 16, 100%, +8.18 |
| 7-13 | 926 | 91.4% | +6.35 | 73, 93.2%, +4.48 |
| 14-20 | 1,650 | 64.8% | +1.67 | 101, 61.4%, +1.87 |
| 21-27 | 1,788 | 39.7% | -1.05 | 124, 41.1%, -1.02 |
| 28-34 | 1,186 | 24.7% | -3.30 | 73, 26.0%, -2.91 |
| 35+ | 765 | 12.9% | -5.85 | 55, 16.4%, -4.64 |

2026 looks like every other season here. The line itself was not off in 2026: defences allowed 22.68 points against
22.40 implied (+0.28, SE 0.41); 2025 was +0.93 and 2024 +0.65.

**Components.** The rows carry no expectation for sacks, interceptions, fumbles or touchdowns, only for points
allowed (`opp_implied`, above), so these are the levels scored, per defence-game on the league's settings, from
Sleeper's stat lines (cached from 2020 only; every line adds up to the row's points). 2013-2019: not available.

| Season | Total | Sacks | INT | Fumbles | TDs | Points allowed | Sacks a game | INT a game | TDs a game |
|---|---|---|---|---|---|---|---|---|---|
| 2020 | 7.28 | 2.24 | 1.57 | 1.88 | 0.84 | 0.43 | 2.24 | 0.79 | 0.139 |
| 2021 | 7.74 | 2.27 | 1.68 | 1.70 | 0.83 | 1.05 | 2.27 | 0.84 | 0.138 |
| 2022 | 8.03 | 2.40 | 1.51 | 1.72 | 0.80 | 1.27 | 2.40 | 0.76 | 0.134 |
| 2023 | 8.49 | 2.59 | 1.58 | 1.83 | 0.84 | 1.38 | 2.59 | 0.79 | 0.140 |
| 2024 | 7.67 | 2.45 | 1.44 | 1.74 | 0.70 | 1.02 | 2.45 | 0.72 | 0.117 |
| 2025 | 7.36 | 2.37 | 1.44 | 1.53 | 0.83 | 0.85 | 2.37 | 0.72 | 0.138 |
| 2026 | 7.42 | 2.43 | 1.52 | 1.73 | 0.46 | 1.05 | 2.43 | 0.76 | 0.076 |

(Safeties 0.03-0.09 and blocked kicks 0.16-0.27 points a game, flat.) The one thing that moved in 2026 is
**touchdowns: 0.076 a game against 0.117-0.140**, about 0.35 points a game fewer. That lowers scores, so it cannot
make our number read low; it is why 2026's median error is only +0.31 while sacks, interceptions and fumbles ran at
or above 2025.

### The ledger's live 2026 numbers

Ledger `4a552b42` (fetched 2 Jan 2027) holds Weeks 12-17. Its DEF rows are few before Week 15 because the league-wide
rows started in Week 14. Graded on the cached Sleeper stat lines, as the nerd report does.

| Week | Rows | Share above | z | Mean error | MAE | Published by |
|---|---|---|---|---|---|---|
| 12 | 3 | 33.3% | -0.58 | -0.67 | 5.47 | matrix 1 (before 26 Nov 13:59 SAST), own_model 2 |
| 13 | 1 | 100% | +1.00 | +3.20 | 3.20 | own_model |
| 14 | 11 | 45.5% | -0.30 | +0.62 | 6.07 | own_model |
| 15 | 25 | 54.0% | +0.40 | +1.64 | 4.85 | own_model |
| 16 | 31 | **71.0%** | **+2.33** | +2.99 | 4.84 | own_model |
| 17 | 2 (24 still to play) | 0.0% | -1.41 | -2.90 | 2.90 | own_model |
| **To Week 16** | 71 | **59.9%** | **+1.66** | +2.00 | 5.04 | |
| With Week 17 so far | 73 | 58.2% | +1.40 | +1.86 | 4.98 | |

The nerd report's 71% (z +2.3) and 60% (z +1.7) are confirmed: 31 and 71 rows. 31 of the 71 rows are Week 16.
Without Week 16 the ledger reads 51.3% on 40 rows.

**Registered diagnostic `live_walk_gap`** (recorded in the registry): 71 ledger rows are also on the walk, with the
same points scored on all 71.

| | |
|---|---|
| Published minus the walk's number | mean **+0.10**, median +0.04 (the live number is the higher one) |
| Rows differing by 0.25+ / 1.0+ | 39% / 6% |
| Share above on the published number | 59.9% (z +1.66) |
| Share above on the walk's number, same rows | 62.0% (z +2.02) |
| Week 16 alone | published 71.0%, walk 74.2%, mean gap +0.10 |

So there is no live-only bias: the live path and the walk agree, and both had a high Week 16. Where single rows
differ, the inputs say why (ledger input minus the walk's row, 69 rows with a factor table):

- **Wind** differs on 74% of rows (mean absolute 3.1 mph): the live build reads the forecast, the row the cached value.
- **The line** (`opp_implied`) and the **matrix number** differ on 27% of rows, by 0.12 and 0.07 points on average:
  the build time against the row's line.
- **`def_nq_late`** differs on 2 rows (HOU Weeks 15 and 16: live 1, walk 0), and those and CAR Week 16 (published
  8.8, walk 11.2, same inputs bar wind) are the largest gaps. These numbers were published on 20-27 Dec under the
  constants of that day; the walk uses the constants switched on 27-28 Dec (`NQ_VET_STARTS` 16 to 1, DEF ridge 1 to
  100), which re-define that flag and its weight.
- `elim_late` is missing from the factor table of 13 early rows (published before it was an input).

None of these is a level shift.

### What this means for task 2

The registered primary (`season_drift_shift`) is still scored once as registered. Going in: the control's share
above is within 2 SE of 50% pooled, in every season and in 2026 Weeks 13+, so the report's lead will be "DEF does
not read low". The only leads are late-season weeks over all seasons (52.0%, z +1.91, one of 96 cells) and 2026's
missing defensive touchdowns, which points the other way.

## 2. The registered primary and the diagnostics, scored (task 2, 2 Jan 2027)

Made by `scripts/dev/defcalib/score.py` (`walk` once for the two diagnostic re-walks, about 20 seconds; the tables
rerun from the cached control in about 6 seconds); numbers under `score` in `reports/research_def_calibration.json`;
one result line per variant in the registry. Rows: the 6,617 scored DEF rows of 2013-26, identical in every arm;
2013-2020 count in the pooled gain only. The control against itself scores gain 0, SE 0 on every season (asserted
before anything else). Every arm is deterministic: no tree or boosted refit, **1 run, no seeds**. Miss size is the
paired mean absolute error against points scored (+ = the arm misses by less), SE clustered by team-game, seasons at
equal weight; pick-right is `protocol.pick_right` on 65,801 close pairs (control numbers within 3.0, set once from
the control; the control picks 56.4% right).

**The primary fails.** `season_drift_shift` makes the miss no smaller in any reading, and the weight the data
chooses for it is zero: the derived K runs off the top of the grid, which is "no shift". Verdict from
`protocol.verdict`: **not adopted** on every path; `primary_passes: false`.

### The primary: season_drift_shift (K by nested walk-forward)

| Season | Rows | Our miss (MAE) | With the shift | Miss change (pts) | % | z | K used | Pick-right (control → arm) | Pairs |
|---|---|---|---|---|---|---|---|---|---|
| 2013 (pooled only) | 470 | 5.485 | 5.493 | -0.00747 | -0.14% | -0.84 | 200 | 55.7% → 55.7% (+0.0) | 4,089 |
| 2014 (pooled only) | 479 | 5.584 | 5.584 | -0.00002 | -0.00% | -0.49 | 102400 | 54.9% → 54.9% (+0.0) | 4,658 |
| 2015 (pooled only) | 479 | 5.477 | 5.477 | -0.00001 | -0.00% | -0.70 | 102400 | 56.5% → 56.5% (+0.0) | 5,899 |
| 2016 (pooled only) | 477 | 5.089 | 5.089 | +0.00000 | +0.00% | +0.05 | 102400 | 57.2% → 57.2% (+0.0) | 5,125 |
| 2017 (pooled only) | 481 | 5.328 | 5.328 | -0.00000 | -0.00% | -0.03 | 102400 | 57.0% → 57.0% (+0.0) | 4,503 |
| 2018 (pooled only) | 452 | 5.275 | 5.275 | -0.00003 | -0.00% | -0.83 | 102400 | 56.5% → 56.5% (+0.0) | 3,987 |
| 2019 (pooled only) | 474 | 5.554 | 5.554 | -0.00004 | -0.00% | -0.98 | 102400 | 56.1% → 56.1% (+0.0) | 4,363 |
| 2020 (pooled only) | 467 | 4.934 | 4.934 | -0.00001 | -0.00% | -0.27 | 102400 | 55.3% → 55.3% (+0.0) | 4,334 |
| 2021 | 478 | 5.050 | 5.050 | -0.00002 | -0.00% | -1.26 | 102400 | 56.3% → 56.3% (+0.0) | 4,919 |
| 2022 | 478 | 4.694 | 4.694 | +0.00002 | +0.00% | +0.73 | 102400 | 55.4% → 55.4% (+0.0) | 5,428 |
| 2023 | 480 | 5.198 | 5.198 | -0.00001 | -0.00% | -0.20 | 102400 | 57.4% → 57.4% (+0.0) | 5,416 |
| 2024 | 479 | 4.792 | 4.792 | -0.00002 | -0.00% | -1.40 | 102400 | 57.8% → 57.8% (+0.0) | 4,878 |
| 2025 | 478 | 5.030 | 5.030 | -0.00003 | -0.00% | -2.05 | 102400 | 57.5% → 57.5% (+0.0) | 3,931 |
| 2026 | 445 | 4.602 | 4.602 | -0.00010 | -0.00% | -3.16 | 102400 | 56.2% → 56.2% (+0.0) | 4,271 |
| **Pooled 2013-26** | 6,617 | 5.149 | 5.150 | -0.00055 | -0.01% | -0.87 | | +0.0 (z +0.00) | 65,801 |
| Pooled 2021-26 | 2,838 | 4.894 | 4.894 | -0.00003 | -0.00% | -2.74 | | +0.0 | |

- **Miss size:** pooled -0.0006 points (-0.01%), z -0.87; 2021-26 -0.00003 points, z -2.74. Nothing gained.
- **Pick-right:** exactly 0 on every season and pooled (65,801 pairs), as registered: a league-wide shift moves
  every defence of a week alike and cannot reorder them (the floor at 0 never binds). Pick-right z 0.00, so that
  half of the passing rule is met; the miss-size half is not.
- **Rows it targets** (number moves 0.05+): 375 of 6,617, all in 2013, the one season scored at the registered
  starting K of 200; -0.0094 points, z -0.84. From 2014 on the nested pick is the largest K on the grid and
  no number moves by 0.05.
- **Season check (2021-26; rule `season-guard-r3-2026-12-25`):** 2025 z -2.05, 2026 z -3.16 are below z −2. Two seasons clearly worse block
  (one would have been a guard). Read the size with the z: in those seasons the shift is a few ten-thousandths of a
  point, but it is wrong on nearly every row it touches, so the z is large while the loss is nil.
- **Paths:** 2-SE and small win: pooled gain not above 2 SE (z -0.87); wins or ties in 2 of 6 seasons (needs 4); 2025 clearly worse (z -2.05, below -2); 2026 clearly worse (z -3.16, below -2). Sound path: pooled z -0.87 and
  targeted z -0.84 both clear −1, but the season check blocks (2025 clearly worse; 2026 clearly worse).
  Wins or ties in 2 of 6 seasons (4 needed on the counted paths).
- **Expected realised gain** (`protocol.verdict`): -0.002% of the error, i.e. none.
- **Passing rule as registered** (verdict adopt AND pick-right z ≥ −1): adopt **False**, pick-right z 0.00 → **FAIL**.

### K: the three readings

The registered grid's upper edge was the best value, so it was extended as the protocol says (doubling), six times,
to 102,400 rows, and the curve never turned: the pooled miss falls towards the control's all the way and never gets
under it. A grid edge is never the answer; here the answer the edge points to is K = infinity, **no shift**.

| K (rows) | 25 | 50 | 100 | 200 | 400 | 800 | 1600 | 3200 | 6400 | 12800 | 25600 | 51200 | 72407.7 | 102400 | no shift (control) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Pooled miss 2013-26 | 5.1642 | 5.1617 | 5.1589 | 5.1560 | 5.1535 | 5.1518 | 5.1507 | 5.1501 | 5.1498 | 5.1496 | 5.1495 | 5.1495 | 5.1495 | 5.1495 | **5.1495** |

- **Nested pick** (each season at the K best on the seasons before it): 2013 reads the registered 200; every season
  from 2014, and the pick for 2027, is 102400, the cap (at 450 rows it weighs 0.4%).
- **Pooled optimum:** 102400 (the cap); 95% bootstrap interval 102400 to 102400 resampling
  season-weeks and the same resampling team-games (1000 draws): the interval is the cap alone.
- **Plateau centre:** 102400; no smaller K is within 1 SE of it.
- **Kept to the registered 7-point grid** (no extension; reported, not the verdict): the nested pick is 1,600 from
  2014 on and the arm is worse, -0.0016 points (-0.03%), z -2.11; 2021-26 z -2.91; targeted rows
  (1,538) z -2.11; 2025 z -2.07, 2026 z -3.17. Not adopted on any path either way.
- **Week bands** (cells of 300+ rows; none thin): the optimum is the cap in Weeks 1-6 (2,112 rows), 7-12 (2,361)
  and 13+ (2,144); no band differs from the pooled value by 2 SE, so no band keeps its own K.
  The primary's miss change by band: Weeks 1-6 -0.0004 (z -0.31); Weeks 7-12 -0.0011 (z -0.77); Weeks 13+ -0.0002 (z -0.38);
  2026 Weeks 13+ -0.0002 on 122 rows (thin).

### Every variant

| Variant | Role | Miss change 2013-26 (pts) | % | z | 2021-26 z | Rows moved 0.05+ (z) | Pick-right change (z) | Seasons below z −2 (2021-26) | `protocol.verdict` | Passes |
|---|---|---|---|---|---|---|---|---|---|---|
| `season_drift_shift` | primary | -0.0006 | -0.01% | -0.87 | -2.74 | 375 (-0.84) | +0.00 points of % (+0.00) | 2025 (-2.05), 2026 (-3.16) | not adopted | no |
| `drift_nested_registered_grid` | primary on the 7-point grid (not registered; sensitivity) | -0.0016 | -0.03% | -2.11 | -2.91 | 1,538 (-2.11) | +0.00 points of % (+0.00) | 2025 (-2.07), 2026 (-3.17) | not adopted (no registration); the rule alone: not adopted | no |
| `drift_unshrunk` | diagnostic | -0.0208 | -0.40% | -4.06 | -3.69 | 5,538 (-4.04) | +0.00 points of % (+0.00) | 2025 (-2.29), 2026 (-2.96) | not adopted (diagnostic variant); the rule alone: not adopted | no |
| `fit_median_def` | diagnostic | -0.0020 | -0.04% | -0.32 | -0.93 | 6,004 (-0.36) | +0.02 points of % (+0.19) | 2024 (-2.53) | not adopted (diagnostic variant); the rule alone: adopt with guard, sound path | no |
| `calib_def_edges` | diagnostic | -0.0034 | -0.07% | -0.65 | -0.21 | 5,720 (-0.67) | +0.00 points of % (+0.00) | none | not adopted (diagnostic variant); the rule alone: adopt, sound path | no |
| `live_walk_gap` | diagnostic (measurement, task 1) | no arm | | | | | | | published − walk +0.10 mean, +0.04 median on 71 rows: no live-only bias | n/a |

Season by season, miss change in points with its z (+ = the arm misses by less); pick-right change in points of %
for `fit_median_def` (the only arm that reorders defences):

| Season | drift_unshrunk | fit_median_def | its pick-right | calib_def_edges |
|---|---|---|---|---|
| 2013 | -0.017 (-0.81) | -0.021 (-0.59) | +0.61 (+1.38) | -0.010 (-0.50) |
| 2014 | -0.036 (-1.11) | +0.012 (+0.47) | -0.06 (-0.19) | -0.005 (-0.28) |
| 2015 | -0.013 (-0.88) | -0.004 (-0.46) | -0.12 (-0.37) | -0.010 (-0.79) |
| 2016 | -0.013 (-0.58) | -0.001 (-0.04) | -0.08 (-0.30) | -0.003 (-0.09) |
| 2017 | -0.014 (-1.78) | +0.010 (+0.51) | -0.13 (-0.57) | +0.029 (+1.87) |
| 2018 | -0.018 (-1.03) | +0.010 (+0.60) | -0.13 (-0.50) | -0.027 (-1.54) |
| 2019 | -0.023 (-0.85) | +0.004 (+0.33) | -0.02 (-0.07) | -0.018 (-1.45) |
| 2020 | -0.021 (-0.97) | +0.021 (+0.87) | +0.21 (+0.56) | +0.006 (+0.31) |
| 2021 | -0.018 (-1.27) | -0.041 (-1.41) | +0.02 (+0.06) | -0.013 (-0.74) |
| 2022 | -0.017 (-0.81) | -0.023 (-1.21) | -0.24 (-0.58) | -0.033 (-1.74) |
| 2023 | -0.015 (-1.00) | +0.011 (+0.67) | +0.63 (+1.20) | +0.008 (+0.44) |
| 2024 | -0.019 (-1.61) | -0.051 (-2.53) | -0.02 (-0.06) | -0.010 (-0.61) |
| 2025 | -0.019 (-2.29) | +0.011 (+0.29) | -0.18 (-0.62) | +0.002 (+0.07) |
| 2026 | -0.047 (-2.96) | +0.034 (+1.33) | -0.23 (-0.87) | +0.035 (+1.36) |

- **`drift_unshrunk`** (the full running median, K = 0): clearly worse, -0.0208 points (-0.40%), z -4.06; worse
  in all 14 seasons; 2026 is its worst (-0.047, z -2.96). This is the bound on the idea: a season's earlier DEF
  misses do not tell which way its later ones will fall. In 2026 the running median was below zero in 9 of the 14
  weeks it was read (−0.41 before Week 15, −0.27 before Week 16), so on Week 16 it would have pushed our number *down*
  before the week in which 75% of defences beat it.
- **`fit_median_def`** (DEF fitted on absolute error directly, `own_model_eval` option `fit_mode` median in the
  research process only; `own_model.FIT_MODE` untouched): level, -0.0020 points (-0.04%), z -0.32; 2021-26
  -0.0098, z -0.93; 2024 clearly worse (z -2.53), 2026 better (z +1.33). Pick-right +0.02 points of
  % (z +0.19). The rule alone would read "adopt with guard" on the sound path, which only says it is not
  measurably harmful: its pooled gain is negative, it wins or ties 3 of 6 seasons, and it is a diagnostic. It is
  not a fix and not proposed.
- **`calib_def_edges`** (the shift's bins at the calibration rows' own quintiles, option `calib_bins` 5, 4 edges,
  `CALIB_MODE` interp and `CALIB_MIN` as served; `own_model.CALIB_EDGES` untouched): level, -0.0034 points
  (-0.07%), z -0.65; no season below z −2. Pick-right exactly 0: the shift is monotone, so it never reorders the
  defences of a week. Nothing to gain from DEF's own bins.
- The unpatched re-walk reproduces task 1's cached control exactly (max difference 0e+00 on 6,617 rows), and the served
  settings read the same after the patched walks (fit mean + shift, edges 3/5/7/9/12/15/20, interp, ridge 100).

### Coin rate: share of defences scoring above the number (ties half; z clustered by season-week)

| Rows | Control | season_drift_shift | drift_unshrunk | fit_median_def | calib_def_edges |
|---|---|---|---|---|---|
| 2013 | 51.5% (+0.64) | 50.9% (+0.35) | 49.4% (-0.26) | 51.3% (+0.68) | 52.8% (+1.17) |
| 2014 | 50.1% (+0.06) | 50.1% (+0.06) | 53.4% (+1.81) | 50.3% (+0.19) | 49.9% (-0.07) |
| 2015 | 48.9% (-0.65) | 48.9% (-0.65) | 50.7% (+0.36) | 49.1% (-0.58) | 48.4% (-0.87) |
| 2016 | 48.2% (-0.83) | 48.2% (-0.83) | 50.3% (+0.15) | 47.6% (-1.03) | 48.2% (-0.72) |
| 2017 | 52.2% (+0.99) | 52.2% (+0.99) | 51.6% (+0.69) | 50.5% (+0.25) | 52.2% (+0.95) |
| 2018 | 48.2% (-0.89) | 48.2% (-0.89) | 50.9% (+0.44) | 48.9% (-0.55) | 50.2% (+0.11) |
| 2019 | 49.6% (-0.18) | 49.6% (-0.18) | 47.0% (-1.23) | 47.9% (-0.89) | 49.2% (-0.34) |
| 2020 | 51.8% (+0.68) | 51.8% (+0.68) | 55.5% (+1.79) | 49.0% (-0.37) | 51.0% (+0.36) |
| 2021 | 49.8% (-0.14) | 49.8% (-0.14) | 48.3% (-0.95) | 50.2% (+0.14) | 50.2% (+0.14) |
| 2022 | 52.5% (+1.09) | 52.5% (+1.09) | 48.5% (-0.61) | 52.5% (+1.05) | 51.7% (+0.76) |
| 2023 | 47.7% (-1.41) | 47.7% (-1.41) | 50.2% (+0.10) | 49.2% (-0.53) | 47.1% (-1.61) |
| 2024 | 50.3% (+0.16) | 50.3% (+0.16) | 50.7% (+0.39) | 49.7% (-0.19) | 49.7% (-0.16) |
| 2025 | 49.8% (-0.10) | 49.8% (-0.10) | 50.6% (+0.27) | 47.7% (-0.89) | 48.5% (-0.64) |
| 2026 | 51.2% (+0.39) | 51.2% (+0.39) | 51.2% (+0.37) | 49.2% (-0.25) | 51.9% (+0.64) |
| **Pooled 2013-26** | 50.1% (+0.22) | 50.1% (+0.15) | 50.6% (+0.97) | 49.5% (-0.86) | 50.1% (+0.11) |
| Pooled 2021-26 | 50.2% (+0.25) | 50.2% (+0.25) | 49.9% (-0.06) | 49.7% (-0.28) | 49.8% (-0.17) |
| 2026 Weeks 13+ (122 rows, thin) | 53.3% (+0.43) | 53.3% (+0.43) | 54.1% (+0.52) | 52.5% (+0.35) | 52.5% (+0.35) |
| Weeks 13+, all seasons | 52.0% (+1.91) | 52.0% (+1.85) | 52.0% (+1.81) | 50.7% (+0.68) | 51.6% (+1.47) |
| Ledger 2026, published number (73 rows); z binomial | 58.2% (+1.40) | 58.9% (+1.52) | 60.3% (+1.76) | walk only | walk only |
| Ledger to Week 16 (71); z binomial | 59.9% (+1.66) | 60.6% (+1.78) | 62.0% (+2.02) | walk only | walk only |
| Ledger Week 16 (31); z binomial | 71.0% (+2.33) | 71.0% (+2.33) | 74.2% (+2.69) | walk only | walk only |
| Ledger rows on the walk's numbers (71); z binomial | 62.0% (+2.02) | 62.0% (+2.02) | 63.4% (+2.25) | 60.6% (+1.78) | 60.6% (+1.78) |

On the ledger the shift is the published number plus this season's drift from the walk (K 102400 in 2026, so under
0.002 points). No arm brings the ledger's 2026 rows back to a coin: the primary leaves them where they were (58.9%
against 58.2%; one tied row tips over), and the unshrunk shift moves them further out (60.3%; miss 5.06 against 4.98).

## 3. The answer

- **Does DEF read low?** No (task 1). On 6,617 walked rows 50.1% of defences score above our number (z +0.22); every
  season sits between 47.7% and 52.5%; 2026 is 51.2% and its Weeks 13+ 53.3% on 122 rows (z +0.43). The published
  ledger numbers are not lower than the walk's. What the nerd report saw (Week 16 at 71%, the ledger's season at
  60%) is one week: without Week 16 the ledger reads 51.3% on 40 rows.
- **What the primary did.** Nothing useful. A league-wide shift read from this season's earlier DEF results changes
  the miss by -0.0006 points (-0.01%, z -0.87) and cannot change a single start/sit pick (pick-right 0 on
  65,801 close pairs). Asked how much weight to give it, every season from 2014 answers "none": the K curve falls
  towards the control at every step and never crosses it. At full weight it is clearly worse (-0.40%, z -4.06,
  all 14 seasons).
- **PASS or FAIL: FAIL.** `protocol.verdict`: not adopted. 2-SE path: no (z -0.87, not above 2 SE). Small-win path: no
  (same, and wins or ties in 2 of 6 seasons). Sound path: pooled and targeted z clear −1, but 2025 (z -2.05) and
  2026 (z -3.16) are both below −2, and two such seasons block. Pick-right z 0.00 meets its bar. Expected
  realised gain -0.002%. `primary_passes: false`. Nothing is wired, no switch exists or changes.
- **The derived value** is "no season shift" (K beyond every grid value; nested pick, pooled optimum and plateau
  centre all at the cap, interval the cap only). That is today's served number, so nothing changes.
- **The diagnostics agree.** Fitting DEF on absolute error (-0.04%, z -0.32) and giving the shift DEF's own
  bins (-0.07%, z -0.65) are both level with today's number: the calibration of the level is not where
  points are left. `live_walk_gap` found no live-only bias.
- **Follow-up to register next (not scored here).** Task 1 found no live-versus-walk gap and no component that
  reads low, so there is no fix the primary missed. Two leads remain, both measurements first:
  1. *Late-season weeks, all seasons:* Weeks 13+ read 52.0% above (z +1.91, 2,144 rows), one cell of 96 looked at,
     so not evidence yet. If pursued: register one primary, a Weeks 13+ level term fitted point-in-time on earlier
     seasons only (not on this season's results, which this project shows carry nothing), on the same rows and rule.
     Going in, today's check is against it: the unshrunk arm is worse in that band (z -3.53).
  2. *Defensive touchdowns in 2026:* 0.076 a game against 0.117-0.140 in 2020-25 (about 0.35 points a game fewer).
     It points the other way (scores lower, not higher) and is one season of a rare event; a component expectation
     is not on the rows before 2020. Worth a note at the season-end full check, not a registration now.
  The recommendation is to close this project with no change and re-read the DEF coin rate on the ledger after the
  first four graded weeks of 2027 (3+ weeks before any bias call is the standing rule).

### Registry (`protocol.registry_table`)

| Idea | Variant | Role | Spec | Registered | Result |
|---|---|---|---|---|---|
| def_calibration | season_drift_shift | primary | PRIMARY, registered 2 Jan 2027 before any fix is scored (the PM's only look was the control's own coin rate: the cached pre-28-Dec DEF walk reads 50.0% above on 2021-26, n 2716, every season 2013-26 between 47% and 53%, 2026 Weeks 1-12 50.2%; the live evidence is the ledger's Week 16 71% and season 60%, about 72 graded rows). Hypothesis: within a season, defences run above or below our served DEF number and that run persists. Arm: served DEF number (own_model Base, mean + median shift, as on main today: derived_kdef on, RIDGE DEF 100) plus d(s, w), where d = n/(n + K) x the median of (points scored - served control number) over every graded DEF row of the SAME season in weeks before w (league-wide, one number per season-week, point-in-time; n = those rows; Week 1 and any week with n = 0: d = 0); floored at the control's own floor. K is the only tuned value: grid 25, 50, 100, 200, 400, 800, 1600 rows (extended past an edge and refined at half steps per reports/derivation_protocol.md section 3), chosen by nested walk-forward (each season scored at the K that minimises pooled MAE on the seasons before it; first scored season uses the grid's median, 200). Rows: the wide window, protocol.seasons_for('DEF', wide=True) = 2013-26, identical rows both arms; control = the served number rebuilt by task 1 and scores exactly 0. Scoring: paired MAE against points scored, SE clustered by team-game, per season and pooled at equal season weight; protocol.verdict on the sound path (pooled z >= -1 and targeted-rows z >= -1, targeted = rows the number moves 0.05+; protocol.season_check, rule season-guard-r3-2026-12-25: a season, 2026 included, blocks only below z -2, one such season is a guard not a veto; 2013-2020 pooled only), with the 2-SE and small-win paths read from the same call (two thirds of seasons). Pick-right: protocol.pick_right, control = served, close 3.0, group (season, week, pos), by season. A league-wide shift moves every defence of a week alike, so pick-right is 0 by construction; it is reported, and a non-zero value means a bug. Passing needs protocol.verdict adopt AND pick-right z >= -1. Deterministic: no tree or boosted refit, refits=False, 1 run, no seeds. Also reported beside the verdict, never deciding it: the coin rate (share above, ties half) of control and arm per season and on the ledger's 2026 published rows. If task 1 finds the served number is not low on the walk (share above within 2 SE of 50% pooled, per season and in 2026 Weeks 13+), the primary is still scored once as registered and the report's lead is 'DEF does not read low'. Sound reason: a level read from this season's own graded DEF results, its weight chosen only on earlier seasons. | 2027-01-02T11:16:58 | pooled 2013-26 gain -0.0006 pts (-0.01%), z -0.87; 2021-26 z -2.74; targeted z -0.84; pick-right +0.0000 (z +0.00, 65801 pairs); not adopted; passes False; 1 run, no seeds |
| def_calibration | drift_unshrunk | diagnostic | Diagnostic (never adoptable): the primary with K = 0, the full running median of this season's earlier DEF residuals, no shrinkage (the bound). Same rows, scoring and pick-right. | 2027-01-02T11:16:58 | pooled 2013-26 gain -0.0208 pts (-0.40%), z -4.06; 2021-26 z -3.69; targeted z -4.04; pick-right +0.0000 (z +0.00, 65801 pairs); not adopted; passes False; 1 run, no seeds |
| def_calibration | fit_median_def | diagnostic | Diagnostic (never adoptable): DEF fitted on absolute error directly (own_model.FIT_MODE DEF 'median', own_model.fit_median, no shift) in place of mean + shift, walk-forward on the same rows; MAE, coin rate and protocol.pick_right (this arm reorders defences, so pick-right is informative). Deterministic, no seeds. | 2027-01-02T11:16:58 | pooled 2013-26 gain -0.0020 pts (-0.04%), z -0.32; 2021-26 z -0.93; targeted z -0.36; pick-right +0.0002 (z +0.19, 65801 pairs); not adopted; passes False; 1 run, no seeds |
| def_calibration | calib_def_edges | diagnostic | Diagnostic (never adoptable): the median shift's bins for DEF set at the training rows' own quintiles of the ridge value (4 edges, each bin >= CALIB_MIN rows, CALIB_MODE interp unchanged) in place of own_model.CALIB_EDGES (3, 5, 7, 9, 12, 15, 20), refitted in each walk-forward fit; same rows, scoring and pick-right. Deterministic. | 2027-01-02T11:16:58 | pooled 2013-26 gain -0.0034 pts (-0.07%), z -0.65; 2021-26 z -0.21; targeted z -0.67; pick-right +0.0000 (z +0.00, 65801 pairs); not adopted; passes False; 1 run, no seeds |
| def_calibration | live_walk_gap | diagnostic | Diagnostic measurement (no arm, never adoptable): for every 2026 DEF team-week in the private ledger, the published number (median if he plays) less the walk's served number for the same team-week; mean, median, share above of each, and the coin rate of the ledger rows re-read on the walk's number. A gap names the live path (which build, which input) as the place to look; recorded as a finding for a follow-up registration. | 2027-01-02T11:16:58 | {"actual_equal":71,"coin_published":{"mae":5.038028169014086,"mean_err":1.9957746478873242,"med_err":1.0999999999999996,"n":71,"share":0.5985915492957746,"z":1.6614943214713942},"coin_walk":{"mae":5.080257093563904,"mean_err":2.0910284730977073,"med_err":1.4959457035206079,"n":71,"share":0.6197183098591549,"z":2.01752881892955},"input_gaps":{"def_nq_late":{"mean":0.028985507246376812,"mean_abs":0.028985507246376812,"n":69,"share_differs":0.028985507246376812},"elim_late":{"mean":0.0,"mean_abs":0.0,"n":56,"share_differs":0.0},"model":{"mean":0.018669298816166403,"mean_abs":0.06731961938204688,"n":69,"share_differs":0.2753623188405797},"opp_implied":{"mean":-0.03985507246376811,"mean_abs":0.11956521739130435,"n":69,"share_differs":0.2753623188405797},"wind":{"mean":0.4623188405797102,"mean_abs":3.0942028985507246,"n":69,"share_differs":0.7391304347826086}},"ledger_calib_mean":-1.1513043478260867,"ledger_intercept_mean":7.567391304347826,"ledger_ref":"4a552b42","ledger_season_coin":{"mae":4.97945205479452,"mean_err":1.8616438356164384,"med_err":0.8000000000000007,"n":73,"share":0.5821917808219178,"z":1.4044937663535668},"mean_abs_gap":0.321408532504434,"mean_gap":0.09525382521038359,"median_gap":0.04262663839081915,"n":71,"per_week":{"12":{"coin_published":{"mae":5.466666666666668,"mean_err":-0.6666666666666666,"med_err":-1.4000000000000004,"n":3,"share":0.3333333333333333,"z":-0.5773502691896258},"coin_walk":{"mae":5.342691605236072,"mean_err":-1.0079573871848184,"med_err":-1.6104068863437053,"n":3,"share":0.3333333333333333,"z":-0.5773502691896258},"mean_gap":-0.3412907205181517,"n":3},"13":{"coin_published":{"mae":3.1999999999999993,"mean_err":3.1999999999999993,"med_err":3.1999999999999993,"n":1,"share":1.0,"z":1.0},"coin_walk":{"mae":3.714698560720997,"mean_err":3.714698560720997,"med_err":3.714698560720997,"n":1,"share":1.0,"z":1.0},"mean_gap":0.5146985607209977,"n":1},"14":{"coin_published":{"mae":6.072727272727274,"mean_err":0.6181818181818184,"med_err":-2.2,"n":11,"share":0.45454545454545453,"z":-0.30151134457776374},"coin_walk":{"mae":6.418383736316068,"mean_err":0.5910798612304995,"med_err":-2.683883691615761,"n":11,"share":0.45454545454545453,"z":-0.30151134457776374},"mean_gap":-0.027101956951318954,"n":11},"15":{"coin_published":{"mae":4.848,"mean_err":1.64,"med_err":0.7999999999999998,"n":25,"share":0.54,"z":0.40000000000000036},"coin_walk":{"mae":4.745511572246247,"mean_err":1.8203863621421776,"med_err":0.6786007033054062,"n":25,"share":0.56,"z":0.6000000000000005},"mean_gap":0.18038636214217782,"n":25},"16":{"coin_published":{"mae":4.841935483870968,"mean_err":2.9903225806451603,"med_err":2.0,"n":31,"share":0.7096774193548387,"z":2.334868926348074},"coin_walk":{"mae":4.89404741487016,"mean_err":3.0890534730219597,"med_err":2.3753174868218765,"n":31,"share":0.7419354838709677,"z":2.6940795304016234},"mean_gap":0.09873089237679852,"n":31}},"share_abs_0.25":0.39436619718309857,"share_abs_1.0":0.056338028169014086} |

## 4. Close (task 3, 2 Jan 2027)

Branch A: `primary_passes` is false, so nothing is built. No module, switch, model, page or live file changed; no
`data/season_guard.json` entry is proposed. `git diff origin/main --stat`: `reports/` and `scripts/dev/defcalib/` only.

`python scripts/dev/pr_ready.py --only tests.test_protocol` (no new test module on this branch):

```
gate: PASS | numpy: Ran 61 tests in 1.042s OK | no numpy: Ran 61 tests in 0.345s OK (skipped=4)
docs: PASS | missing lines and tokens: 0
merge: PASS | no conflicts with origin/main
```

## 5. Project manager's review (2 Jan 2027)

Checked against the files, not the workers' summaries.

- **Scorer re-run** (`python3 scripts/dev/defcalib/score.py`, 5 s from the cached control): the rebuilt `score`
  section differs from the committed JSON in the `made` timestamp only. Primary `season_drift_shift`, read from
  `protocol.verdict`'s own dict: `adopt: false`, `path: null`; pooled 5.1495 → 5.1500, −0.0006 points, z −0.87
  (6,617 rows, 14 seasons); wins or ties 2 of 6; targeted rows z −0.84 (n 375); blocking reasons "2025 clearly
  worse (z −2.05)" and "2026 clearly worse (z −3.16)"; pick-right change 0 on 65,801 pairs; `primary_passes: false`.
- **Registry:** 5 register lines at 11:16:58 UTC (one primary), 5 result lines from 11:26 and 11:32 UTC, so the
  registration precedes every score.
- **Every variant is in the report:** the primary, the primary on the registered 7-point grid, `drift_unshrunk`,
  `fit_median_def`, `calib_def_edges`, `live_walk_gap`. Two diagnostics read "adopt" on the sound path by the rule
  alone although their pooled gain is negative (`fit_median_def` −0.04%, "adopt with guard" for 2024 at z −2.53;
  `calib_def_edges` −0.07%, "adopt"). Both were registered as never adoptable and neither is proposed: level with
  today's number is what the sound path lets through, and neither lowers the miss or changes a pick.
- **Switches:** none touched. `scripts/own_model.py`, `scripts/protocol.py`, `scripts/derived_kdef.py`,
  `scripts/delivery.py` and all of `data/` are byte-identical to origin/main. As served at this commit: DEF fit
  mean + shift, `CALIB_MODE` interp, `CALIB_EDGES` (3, 5, 7, 9, 12, 15, 20), DEF ridge 100, derived K/DEF priors
  on (`NQ_VET_STARTS` 1), `data/own_switch.json` DEF on.
- **Owner decisions:** origin/main's `reports/owner_decisions.jsonl` now has 102 lines against the worktree's 101
  (the workers' "identical" was true when written). The new line (1 Jan 2027, waiver reasons) binds
  `scripts/waivers.py`, `scripts/suggestions.py` and the Waivers page, none touched here, and changes no number in
  this report. It ends "Builds run on Opus; no Fable research."; this research ran on Fable after the owner's
  message of 2 Jan, "Fable tokens have reset". The brief's "Hold for Fable" (29 Dec) is in neither copy and is
  cited from the brief only.
- **Fresh checker:** no gaps. It rebuilt the control walk and both re-walked arms from committed code (max
  difference 0.0 against the saved copies) and ran the full numpy-hidden gate (4,847 tests, OK, 104 skipped).
- **No step ran on Opus.** Commit trailers name Fable 5.2, the session's model, not the brief's Opus 5.5.
- **Verdict on the project: the registered primary fails; DEF does not read low; closed with no change.**
- **pr_ready at review time** (`python scripts/dev/pr_ready.py --only tests.test_protocol`):

  ```
  gate: PASS | numpy: Ran 61 tests in 1.315s OK | no numpy: Ran 61 tests in 0.345s OK (skipped=4)
  docs: FAIL | missing lines and tokens: 33
  merge: PASS | no conflicts with origin/main
  ```

  The docs line fails only because origin/main moved after this branch was cut: PR 180 (waiver reasons) changed
  `.claude/rules/waivers.md`, and the check reads this branch's older copy as 3 lines and 30 tokens "missing". This
  branch changes no rules file (`git diff origin/main...HEAD` on `CLAUDE.md`, `BACKLOG.md`, `.claude/`,
  `reports/rules_detail.md`: empty), and against its own base the check passes (`docs_check.py --base 49b42b3d`:
  0 missing, exit 0). It clears once the branch is brought up to main; the merge has no conflicts. Not merged here
  (agents do not merge).
