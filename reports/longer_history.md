# Longer history (idea `longer_history`)

Pre-registered in `reports/registry/longer_history.jsonl` (a89f45eb, a3cbe03b) before any score. One primary,
`wide_equal_pooled_only`; the rest are diagnostics. Sections below are added by each build step.

## 1. The fit-season ramp

Results first:
- **2026: nothing moves.** With the cut lifted, every season weight for every current season from 2020 to 2026
  equals today's to the bit: 1,729 cases (seasons 2012 to current + 1, weeks 0-18), 0 different.
- **Walked predictions are identical too.** One Base walk 2021-26 (own_model_eval.walk, unedited) with the cut
  lifted against today: all 31,484 walked predictions equal to the bit, 2026's every week included. Today's walk
  also equals the season-weighting job's saved control (`.cache/seasonwt/pred_exp.npy`) to the bit.
- **2027 is where it bites:** with the cut, 2020 gets 0 though its rows load; without it 2020 keeps 0.7^6 of the
  past weight (2.4% to 3.6% of the total, by week).
- **The under-distribution is real and not neutral:** with fewer than six past seasons (fits for 2021-25) today's
  weights sum to less than 1 (0.54 in 2021 to 0.96 in 2025, week 10). Normalising changes 25,420 of 31,484 walked
  predictions (none in 2026). It is kept as a separate switch, off, not adopted (numbers below).

What changed, file by file:
- `data/fit_seasons.json` (new): `ramp_cut` true (default, today's rule: a season more than six back gets 0);
  false = no cut. `ramp_renorm` false (default, today's six-term normaliser); true = normalise over the past seasons
  that exist. A note in the file says what each does.
- `scripts/model.py`: `fit_seasons()` is the one loader (standard library, read once a process, cached). A missing
  or unreadable file, or a switch that is not true/false, keeps today's rule and returns a warning ("Fit seasons
  file unreadable (...); today's six-season weights kept"), which `build_board` appends to `inp.warnings`.
  `ramp_share(season, current, weeks, first=None)` reads it; `first` is the fit's first season (default
  `FIRST_FIT_SEASON` 2020, = `sources.FIRST_SEASON`; a wide-window fit passes its own, e.g. 2012).
- The rule with the cut off: a past season b back gets (1 - cur) x 0.7^(b-1) / Z, Z = sum of 0.7^k for
  k < max(6, current - first). Seasons up to six back are never touched by this switch; a season more than six
  back before `first` still gets 0. Z is today's six terms whenever current - first <= 6 (every season to 2026 with
  first 2020), and adds 0.7^6 in 2027 (seven past seasons), so 2027's weights sum to 1.
- With `ramp_renorm` on: Z counts only the past seasons from `first` (capped at six while the cut is on); seasons
  before `first` get 0.
- `tests/test_fit_seasons.py` (new, in `OFFLINE_TESTS`), `scripts/dev/longhist/renorm_walk.py` (the walks),
  CLAUDE.md's Data policy line, `reports/rules_detail.md` (Part 1 Data policy, Part 2 Model, the old line archived).
- No caller changed. `calibrate.py`'s synthetic seasons (`ramp_share(100 - back, 100, n)`) keep today's weights
  with the cut off too (season 94 is before 2020), so that research path never lifts the cut.

The switch: ships with the cut kept (`ramp_cut` true). Turning it off is the owner's word (stage 2 of
`reports/season_weighting.md`: "Needs approved: yes, it changes the live fit from 2027"). To lift it, set
`"ramp_cut": false` in `data/fit_seasons.json`; nothing else. Before 2027 it changes nothing.

2026 zero-difference evidence:
- Unit: `tests.test_fit_seasons.test_cut_off_changes_nothing_up_to_2026` compares both settings with today's rule
  written out, `assertEqual` (exact), current 2020-26, weeks 0-18, seasons 2012 to current + 1.
- Predictions: `renorm_walk.py`'s cut-off walk, 31,484 of 31,484 identical (`.cache/longhist/renorm.json`).
- Board: not built. `scripts/dev/boards.py build --teams 11` on the worktree's cache stopped offline before the
  owner's board (the cache lacks `stats_player_week_2026.csv`, and the tool blocks the network), both settings.
  The prediction-level check above stands in for it: every caller (matrix, own_model, challengers, calibrate,
  qb_defense_eval, bakeoff) gets its weights from `ramp_share`, which is bit-identical for every input up to 2026.

2027 weights by season (share of the fit's total weight; the cut against no cut):

| Week | Rule | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2027 | Sum |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | cut | 0 | .0540 | .0772 | .1103 | .1575 | .2250 | .3215 | .0545 | 1 |
| 1 | no cut | .0364 | .0519 | .0742 | .1060 | .1515 | .2164 | .3091 | .0545 | 1 |
| 4 | cut | 0 | .0473 | .0676 | .0966 | .1380 | .1972 | .2817 | .1714 | 1 |
| 4 | no cut | .0319 | .0455 | .0650 | .0929 | .1327 | .1896 | .2709 | .1714 | 1 |
| 11 | cut | 0 | .0392 | .0560 | .0800 | .1142 | .1632 | .2331 | .3143 | 1 |
| 11 | no cut | .0264 | .0377 | .0538 | .0769 | .1098 | .1569 | .2242 | .3143 | 1 |
| 18 | cut | 0 | .0351 | .0501 | .0716 | .1023 | .1462 | .2089 | .3857 | 1 |
| 18 | no cut | .0236 | .0338 | .0482 | .0689 | .0984 | .1406 | .2008 | .3857 | 1 |

(With the cut, 2027's weights still sum to 1: the six-term normaliser fits exactly the six seasons kept.)

The under-distribution (diagnostic `ramp_renorm`), one Base walk 2021-26, renorm on against off; + = on better:
- Miss size (MAE, pooled equal seasons): QB +0.15% (z 1.4), RB +0.01% (0.1), WR -0.02% (-0.4), TE -0.04% (-0.7),
  K +0.08% (2.5), DEF -0.06% (-0.7), all +0.01% (0.5).
- Pick-right, all pairs / close pairs (points of hit rate, z): QB +0.09 (1.2) / +0.12 (0.4); RB -0.00 (-0.1) /
  -0.07 (-0.5); WR -0.03 (-1.1) / -0.04 (-0.7); TE -0.01 (-0.3) / -0.12 (-1.1); K +0.03 (0.2) / +0.01 (0.1);
  DEF +0.01 (0.2) / +0.02 (0.1).
- By season (% of MAE): the change sits in 2021-22, where fewest past seasons exist (QB 2021 +0.7%, WR 2021 -0.3%,
  DEF 2022 -0.4%); 2025 changes little (weights summed to 0.96); 2026 is exactly 0 (0 rows changed).
- Rows changed: 2021 5,141, 2022 5,130, 2023 5,054, 2024 4,966, 2025 5,129, 2026 0.
- Why separate and off: it changes walked predictions, so the brief's fold-in condition fails. It is neutral for
  every live build from 2026 on (six or more past seasons from 2020), so its only effect is on research walks and
  wide-window fits; whether the wide window should use it is the next workers' call, not adopted here.

Tests and mutations (`tests/test_fit_seasons.py`, 7 tests, pass with numpy hidden): shipped default is today; cut on
gives 2020 0.0 in 2027; cut off gives (1 - cur) x 0.7^6 / Z, each older season 0.7 of the next, 2027 sums to 1;
cut off identical to today up to 2026; unreadable, wrong-type or missing file keeps today with a warning of at
most 140 characters; renorm off is today (three past seasons sum below 0.99), on sums to 1 and is neutral only in
2026; `build_board` shows the warning on a fixture board and not without it. Mutations by hand, each caught:
default flipped in code (2 tests fail), in the JSON (1), Z without the max with six (1), Z off by one (2), the cut
ignoring the switch (1), renorm ignored (1), fail-soft narrowed to OSError (2).
Suites: numpy hidden, test_fit_seasons, test_protocol, test_offline, test_calibrate: 201 OK (18 skipped for
numpy); with numpy, test_calibrate, test_bakeoff, test_own_model, test_fit_seasons: 158 OK.
