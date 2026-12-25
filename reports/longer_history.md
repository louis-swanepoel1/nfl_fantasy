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

## 2. The wider adoption window

Results first:
- **The wide control scores exactly 0 everywhere.** Gain 0 and SE 0 in every scored season at every position (QB,
  K, DEF 2013-2026; RB, WR, TE 2019-2026) and pooled. One wide control walk takes **65 seconds** (not the 5 minutes
  estimated); 119,601 rows (54,946 today's + 64,655 wide).
- **2021-26 inside the wide window equal the six-season harness to the bit.** Every walked prediction 2021-26 is
  identical, for the control and for a second arm (every ridge penalty doubled, a comparison that moves every
  position; no decision). The per-season tables (gain, SE, z, n, MAE) are identical at all six positions.
- **The default path did not move.** HEAD's harness (0d6f97f9) and this one, run on the same rows: control,
  ridge-x2 arm, `by_pos_season` tables and `own_model_exp.verdicts` all identical. The control also still equals
  the season-weighting job's saved control (`.cache/seasonwt/pred_exp.npy`).
- **Graded rows in the wide window** (control, per season): QB 448-505 a season 2013-20 (2021-25: 497-533), K
  369-459, DEF 452-481; RB 1,167 / 1,265 in 2019 / 2020, WR 1,838 / 1,993, TE 785 / 946.
- **Rows are reproducible:** one command rebuilds 2012-2020. The rebuilt 2012-2019 equal the season-weighting job's
  hand-run files row for row (every field, same order; 56,700 rows).
- **The stale packs barely matter:** Base on rows rebuilt with today's code against the committed packs is +0.003%
  MAE pooled (4.7933 to 4.7931 on 30,921 common rows). Kept as a harness flag, not adopted.
- **The no-Sleeper graded rule drops 2.0% of 2021-26 rows** (674 of 33,368; mostly WR 298 and TE 259), gains none.

How to run it (exact commands, wall time on this machine):
- Rows: `python scripts/dev/longhist/rows.py all` (2012-2020, first 2012; about 5.5 min) and
  `python scripts/dev/longhist/rows.py rebuilt` (2020-25 on today's code, first 2020; about 5.5 min). Both fetch only
  missing raw files. `rows.py compare` checks 2012-19 against `.cache/seasonwt`; `rows.py manifest` rewrites the
  manifest from the per-season meta files.
- Experiments: `python scripts/own_model_exp.py --window wide [--only FAMILY] --primary ...` adds a `wide` verdict
  beside today's in every result. In code: `D, cols, rows = own_model_eval.window_data(Window("wide"))`, then
  `walk_window(D, cols, names_fn, window)` and `by_pos_season(D, a, b, window=window)`;
  `own_model_exp.wide_verdicts(...)` gives the wide verdict.
- Checks: `python scripts/dev/longhist/wide_check.py default | control | stale | graded` (about 4, 2, 1.5 and 0.5
  min). Results in `reports/longer_history_checks.json`.

Row manifest (`reports/longer_history_rows.json`, copy of `.cache/longhist/manifest.json`):
- `all`: 2012-2020, 64,655 rows, 327 s of builds. 2020 rebuilt with history from 2012 has 7,955 rows (the 2020
  pack has 7,424; the extra rows come from a History that already knows 2012-19 players).
- `rebuilt`: 2020-25 on today's code, 49,817 rows, 326 s.
- Each season: rows, labelled share by position, sha256 of the rows JSON (decompressed; files now written with gzip
  mtime 0), the row-code signature (modules loaded; seasons from 2018 load one module more, so two signatures),
  build seconds; `row_code_files_sha` over every `scripts/*.py` and the builder at manifest time.

The stale packs (diagnostic `rows_rebuilt_2020_25`):
- **What differs** (2021, share of rows): `coach` 99.7%; QB quality `qb_good` 78%, `qb_good_pts` 54%, `qb_vol_pts`
  47%, `qb_good_delta` 42%, `qb_up_pts` 35%, `qb_up` 23%; `p_play_roles` 86%; keys the packs lack (`rain_mm`,
  `wind_src`, `om_opp_x_imp`, `snap_pending`); 2023-25 also `cov_edge` 80-89%. Field agreement 84-86% a season.
- **Cause, `coach`:** the packs are older than the repository's history. The first commit that holds them
  (41b02b58, 7 Dec 2026) imports the whole repo; later commits (15, 23, 25 Dec) repack only `rz`/`gl`, `vol` and RB
  rows. `features.coach_lean` has not changed since 7 Dec, and the 23 Dec cache build agrees with today's code, so
  the packs' `coach` comes from code or data before 7 Dec. That commit cannot be named from this history.
- **Cause, QB quality:** `qb_context.DERIVED` turned on 23 Dec 2026 (ad82ebf2, owner's card), after the packs; the
  qb_* fields were never repacked. The other keys were added later (rain: FIELDS_VERSION 18, 00aebb08, 19 Dec).
- **Size** (Base control, MAE on the 30,921 rows both grade, + = rebuilt better): pooled QB +0.015%, RB +0.001%,
  WR +0.013%, TE -0.012%, K -0.024%, DEF -0.014%, all +0.003%. Single seasons -0.18% to +0.27% (QB 2022, QB 2023).
- **Done in the harness only:** `window_data(..., rows_source="rebuilt")` trains on the rebuilt 2020-25 rows. The
  default stays the committed packs, so every 2021-26 number is unchanged. `data/training/` untouched. Replacing the
  packs is its own change.

The graded-row rule (diagnostic `graded_rule_no_sleeper`):
- Before 2020 no Sleeper projection exists, so a row is graded when played, actual known and max(our base, recent)
  is 3+. That is `calibrate.Data`'s own rule with the Sleeper term absent, so no code changed for it.
- The same rule on 2021-26 loses 674 of 33,368 rows (2.0%) and gains none: QB 58, RB 30, WR 298 (2.5%), TE 259
  (4.8%), K 0, DEF 29. Lost rows score low (mean actual 3.1-4.3 at RB/WR/TE). Base MAE on the kept rows changes by
  -0.011 (QB) to +0.040 (TE) points. Each decision's gain on this population is left to the re-scores.

The protocol patch (`reports/longer_history_protocol.patch`, cut against 0d6f97f9; `scripts/protocol.py`
unmodified, `git apply --check` passes):
- Adds `ADOPT_FROM` (QB/K/DEF 2013, RB/WR/TE 2019), `seasons_for(pos, wide)`, `POOLED_ONLY_BEFORE = 2021`,
  `pooled_only_seasons()`.
- `season_check(per_season, pooled_only=())`: a pooled-only season is never returned as a block, whatever its z.
- `_conditions` keeps pooled-only seasons in the pooled gain and SE, but out of the wins-or-ties count. The count
  needs two thirds of the 2021+ seasons.
- `verdict(..., pooled_only=None)` threads it through and lists the pooled-only seasons with rows in
  `"pooled_only"`. With none, the verdict is today's (plus `"pooled_only": []`).
- Docstring and module rule text updated. `RULE` is unchanged, since verdicts with no pooled-only seasons are today's.
- Apply after claude/adopt-and-guard merges: `git apply reports/longer_history_protocol.patch`. If it no longer
  applies, re-cut it (edit a copy, `diff -u`, keep the header). Until then `scripts/dev/longhist/patched.load()`
  applies it to a temp copy. It returns protocol itself once `verdict` takes `pooled_only`, and raises "regenerate
  the patch" if it cannot apply.

Tests and mutations:
- `tests/test_history_window.py` (standard library, added to OFFLINE_TESTS): the six window is today; the wide
  seasons, fit-from seasons, union and pooled-only lists match the registered frame. It checks the constants
  against protocol's once the patch lands.
- `tests/test_wide_window.py` (numpy, skips without it; in OFFLINE_TESTS beside `test_own_model`): on synthetic
  rows, the control is 0 in every scored season and pooled; 2021+ predictions and tables equal the six-season
  harness; today's 2020 rows are never scored and never train a pre-2021 fit; RB/WR/TE ignore rows before 2018; the
  default path (window None or six) is unchanged; the lifted cut gives seasons seven and eight back weight and
  restores the switch afterwards.
- `tests/test_longer_history_protocol.py` (standard library, via `patched.load()`): a pre-2021 season at z -3 (and
  -8) blocks no path (2-SE, small win, sound); the same season at 2022/2023/2024 blocks. A pre-2021 season moves the
  pooled gain and SE. It is not in the count: 3 of 6 fails, though the other reading, 11 of 14, would pass. With
  no pooled-only seasons the verdict equals `protocol.verdict` on 5 frames x 3 option sets. Per-position seasons
  are checked, and a patch that cannot apply raises. **Not in OFFLINE_TESTS:** the chief of staff adds it with the
  patch.
- Runs: numpy hidden, 209 tests OK (11 skipped); with numpy, 195 OK (history_window, protocol patch, wide window,
  own_model, protocol, fit_seasons; offline too).
- Mutations, each caught: season-check skip removed from the patch (3 failures); count including pooled-only seasons
  (1); 2021+ fits training on wide rows too (2); pre-2021 fits ignoring FIT_FROM (1). One equivalent mutant: the
  six window routed through the wide scorer gives identical tables (nothing to catch).

Limits:
- 2012 is a warm-up and is never scored (no last season). 2012-13 are short of labels (the id map lacks players who
  did not last): QB labelled 86% / 95%, RB 60% / 75%. 2013 is scored at QB/K/DEF, but on a thinner, survivor-leaning
  sample.
- RB/WR/TE cannot go before 2019 (the three PFR inputs start in 2018). The Blend, expert ranks and Sleeper's
  projection cannot go before 2020/2021: such comparisons are re-scored on their Base-member analogue only.
- Pre-2021 fits use `ramp_share(first = FIT_FROM)` with the cut lifted and renorm off (today's six-term normaliser;
  a 2013 fit's past weights sum to well under 1, as today's 2021 fits do).
- The existing backup-QB chance-of-playing leak (0.003-0.009) is in these rows as in today's.

Commits: 0f615b89 (rows), 15fb09e8 (harness), a7a7da40 (patch), c3c083ed (tests), and this report.

Not done: the four decision re-scores and `six_season_control` (next worker). Also not run: the wide-window
diagnostics `wide_all_seasons_block`, `wide_pre2021_in_count` and `wide_decay_0.7`; they need the re-scores. The
full deploy gate was not run here.
