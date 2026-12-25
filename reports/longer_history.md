# Longer history (idea `longer_history`)

Pre-registered in `reports/registry/longer_history.jsonl` (a89f45eb, a3cbe03b) before any score. One primary,
`wide_equal_pooled_only`; the rest are diagnostics. Sections below are added by each build step.

## The answer in five lines

- **The wider test window fails its own pre-registered bar, so it is not ready to adopt as built.** It works for QB,
  K and DEF (2013-26: the test is about a quarter sharper, SE 0.77 of today's on the QB decision). It does not
  work for RB, WR and TE (2019-26: the test got noisier, SE 1.14 of today's on the RB share split; bar 0.95).
- **Why RB/WR/TE fail:** 2019 is fitted on one season, and 2020 is the first season with expert ranks, so Base's
  rank model is fitted on only the few 2020 weeks already played and swings (a harmless ridge change moves 2020 25
  to 100 times more than any other season).
- **Only two of the four live decisions can be scored before 2021** (RB share split on Base alone; QB own model
  against the matrix design without Sleeper). The later-weeks lean needs the Blend; the hurt-teammate mix needs
  injury-return history that starts in 2020.
- **Nothing about today's decisions changes on sound evidence.** QB: level on both windows. RB split: level on six
  seasons (sound path), worse on the wide window (z -1.85, no path), but that reading rests on the unstable 2020.
- **The mechanics are right:** control exactly 0 in every season and position, 2021-26 identical to today's harness,
  a pre-2021 season never blocks alone. The ramp switch (section 1) stands on its own and still waits for the owner.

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

## 3. Four live decisions on the wider window

Every number is "B against A, + = B better", on rows both arms grade, paired, SE clustered by team-game, seasons
pooled with equal weights. Six seasons = 2021-26 (`protocol.verdict`). Wide = QB 2013-26, RB 2019-26, with
pre-2021 seasons pooled only (the patched rule). Pick-right = `scripts/pairwise.py` on the 24 highest numbers of
today's Base each week; close pairs are within 3 points. Script: `scripts/dev/longhist/rescore.py`
(`rboff`, `rb`, `qb`, `diag`, `record`); numbers in `reports/longer_history_rescore.json`.

Results first:
- **Miss size.** RB share split on Base: six seasons -0.009% (z -0.56), wide -0.032% (z -1.85). QB own model
  against the matrix design without Sleeper: six +0.050% (z +0.51), wide -0.041% (z -0.57). All inside noise
  except the wide RB reading, which leans worse.
- **Pick-right on close pairs.** RB split: 54.07% to 54.18% (six), 54.39% to 54.46% (wide). QB own model: 54.37%
  to 54.60% (six), 54.24% to 54.38% (wide). Small moves, all in favour of today's choice.
- **Precision.** QB: the wide SE is 0.77 of the six-season SE (bar 0.80, predicted 0.67): passes. RB: 1.14 (bar
  0.95, predicted 0.87): fails. The earlier prediction scaled each old season's SE by its row count; it did not
  allow for early seasons being fitted on far less history.
- **Paths.** RB split: sound on six seasons, none on the wide window (pooled z -1.85 is under the sound path's
  -1). QB own model: no adoption path on either window (level), and the switch rule says "stay on own model" on
  both.

| Decision | What was scored | Six seasons: gain, SE, z | Wide: gain, SE, z | SE ratio (bar, predicted) | Pick-right close pairs, A to B: six / wide | Path: six / wide |
|---|---|---|---|---|---|---|
| RB share split | Base alone, RB, split off to on, 2019-26 (the Blend cannot go before 2020) | -0.009%, 0.016, -0.56 (6,885 rows) | -0.032%, 0.017, -1.85 (9,315) | **1.14** (0.95, 0.87): fails | 54.07 to 54.18 / 54.39 to 54.46 | sound / **none** |
| QB own model | Matrix "own" design (live factors without Sleeper's) to own_model, 2013-26; live design on six only | +0.050%, 0.098, +0.51 (2,953) | -0.041%, 0.072, -0.57 (6,756) | **0.77** (0.80, 0.67): passes | 54.37 to 54.60 / 54.24 to 54.38 | none / none (switch rule: stay on own model, both) |
| Later-weeks lean (WR 0.30) | Not computable before 2021: it is a share between the Blend and Base | saved: +0.58%, z 5.2, 2-SE path (not re-walked) | none | none | not run | 2-SE (saved) / none |
| Hurt-teammate mix | Not computable before 2021: the hurt family's chance starts with 2020 data | saved: +0.07%, z 2.72, targeted +1.15% (z 2.58), small win (not re-walked) | none | none | not run | small win (saved) / none |

SE ratio basis (project manager's check, 26 Dec): the ratio is taken on the pooled SE in points (RB 0.00083 / 0.00073 =
1.14; QB 0.00598 / 0.00777 = 0.77). The table's SE column is in % of the miss, where the ratios are 1.12 and 0.74.
Same result against the bars on either basis.

Project manager's re-check (26 Dec): weights re-computed (0 of 133 season-week sets differ through 2026; 2027 rows as
in section 1), the patch still applies, `scripts/protocol.py` unmodified, `data/fit_seasons.json` ships `ramp_cut`
true and `ramp_renorm` false, touched suites pass with numpy hidden (77, 17 skipped) and with numpy (35),
docs_check 0. The figures above match `reports/longer_history_rescore.json`.

Pick-right on all pairs: RB 59.34% to 59.38% (six, 25,116 pairs), 60.00% to 59.98% (wide, 33,947). QB 60.92% to
61.03% (six, 25,116), 60.21% to 60.29% (wide, 60,354).

Season by season (gain as % of the miss, z in brackets; 2026 is one season among them; * = pooled only):

| Season | RB share split (Base) | QB own model v matrix own |
|---|---|---|
| 2013* | | -0.05 (-0.26) |
| 2014* | | -0.72 (-1.62) |
| 2015* | | +0.28 (+1.80) |
| 2016* | | +0.20 (+0.88) |
| 2017* | | +0.09 (+0.36) |
| 2018* | | -0.06 (-0.38) |
| 2019* | -0.02 (-0.30) | -0.55 (-1.24) |
| 2020* | **-0.17 (-2.35)** | +0.04 (+0.15) |
| 2021 | +0.00 (+0.08) | -0.11 (-0.42) |
| 2022 | -0.03 (-0.69) | +0.73 (+2.43) |
| 2023 | -0.05 (-1.40) | -0.23 (-1.10) |
| 2024 | +0.01 (+0.29) | +0.15 (+0.88) |
| 2025 | +0.00 (+0.02) | -0.37 (-1.57) |
| 2026 | +0.01 (+0.22) | +0.15 (+0.60) |
| Won or tied, 2021 on | 5 of 6 | 4 of 6 |
| Won or tied, all | 6 of 8 | 10 of 14 |

### The primary's verdict: `wide_equal_pooled_only` fails

| Condition, as registered | Result |
|---|---|
| 1. Control against itself exactly 0 in every scored season, every position | **Met.** Gain 0 and SE 0 at all six positions, every season, re-run here |
| 2. 2021-26 inside the wide window equal the six-season harness exactly | **Met.** Tables identical for both decisions and for the ridge check at all six positions; Base's walk equals today's to the bit |
| 3. SE ratio wide / six on the four decisions: 0.95 or less (RB/WR/TE), 0.80 or less (QB/K/DEF) | **Not met.** RB split 1.14. QB 0.77 (met). Two decisions cannot be scored before 2021 |
| 4. A pre-2021 season at z under -2 never blocks alone; the same season from 2021 does | **Met.** Synthetic z -3 at 2019 or 2020: no block, path kept. At 2021, 2023 or 2026: blocks |

All four had to hold. Condition 3 does not, so the primary fails. No switch was changed.

### Why RB, WR and TE got noisier (traced)

- **2020 swings.** Base at RB/WR/TE is two models: one with the expert-rank inputs (`ecr_*`, `om_rb_esh`), fitted
  only on rows that have them and used when the rank is fresh, and one without. In the wide rows the rank inputs
  are empty in 2018 (0% of RB rows), nearly empty in 2019 (8%) and filled in 2020 (99%). So in 2020 the rank model
  is fitted on only the 2020 weeks already played. Today's 2021 fits have all of 2020 behind them.
- **The size of it** (extra diagnostic `se_ratio_ridge_x2`, registered before reading: the harness check that
  doubles every ridge penalty, which should barely move anything): SE of the change in 2020 is 0.104 points at RB
  and 0.116 at WR, against 0.002 to 0.005 in every other season. Wide-to-six SE ratio: RB 9.1, WR 16.6, TE 1.5.
  At QB, K and DEF it is 0.72, 0.45 and 0.49, all inside the bar.
- **2019 is thin too.** It is fitted on 2018 alone. On the RB split its SE is 0.0033 points against 0.0012 to
  0.0022 for 2021-26. Arithmetic on the table above, not a registered run: without 2020 the ratio would still be
  about 1.07.
- **What it means:** RB/WR/TE have no usable season before 2021 on today's Base. The three PFR inputs stop them at
  2018, ranks at 2020. The six-season window stays the test for them.

### Each decision

**RB share split** (`rescore_rb_split`)
- Scored: Base alone, because the recorded decision was on the Blend's served number and the Blend cannot be
  scored before 2020. Off arm: every RB row from 2018 takes the five fields the split moves (`vol`, `vacated`,
  `qb_good_pts`, `qb_vol_pts`, `qb_up_pts`). For 2020-26 they come from the 25 Dec run's off arm; for 2018-20
  from a rebuild with the split off (`rescore.py rboff`). Checked on the rebuilds: only those five fields move,
  only on RB rows, no `om_*` field. 8,559 of 16,480 RB rows moved; 2026 Week 16 has no off row and is left out.
- Six seasons reproduce the record's reading: -0.009% (z -0.56) here against -0.006% (z -0.41) recorded for the
  Base member. Not identical: the record used the Blend frame's rows (7,717, the training job's weekly Base);
  this is the Base harness's graded rows (6,885). Single seasons differ (2026 z +1.91 there, +0.22 here).
- Wide: -0.032% (z -1.85). First four games of a season -0.055% (z -2.12, 2,719 rows); rows whose volume moved
  0.05+ -0.019% (z -0.64). Event subsets (wide): teammate out -0.08% (z -2.22), new team -0.12% (z -1.40),
  returner +0.10% (z +1.38), QB change level.
- **For the owner:** the path changes from sound to none on the wide window. That rests on 2020 (z -2.35), the
  unstable season, so it is not grounds to turn the split off. The live decision was made on the Blend, where it
  was level.

**QB own model** (`rescore_qb_own`)
- The live design reads Sleeper's projection (2021 and 2023-26), so it cannot be fitted before 2020. Scored
  instead: the matrix "own" design (same factors, no Sleeper) against own_model, 2013-26. Pre-2021 matrix fits use
  the wide rows from 2012 with the same season weights as Base's (cut lifted).
- Six seasons, own design: +0.050% (z +0.51); the saved table says +0.06% (z 0.61). The saved file dates from
  FIELDS_VERSION 15; rows and own_model have changed since (own_model's QB miss 7.897 then, 7.893 now).
- Six seasons, live design (with Sleeper), re-run: own_model +0.05% (z +0.08), level. Pick-right close pairs
  54.43% to 54.60%. **The switch rule now says no on this table:** 3 of 6 seasons won or tied (needs 4) and 2023
  at z -2.04. The season-rule job already flagged 2023; the count dropped from 4 to 3 because 2026 moved from
  z -0.79 to -1.13 with the newer rows. Reported for the owner. Nothing changes: the standing rule is own model
  always, and Sleeper's number is a benchmark.
- Wide, own design: -0.041% (z -0.57), 10 of 14 seasons won or tied, no season under -2. Returner rows -0.05%
  (z -0.55, 631 rows); the other event flags do not exist on QB rows.

**Later-weeks lean** (`rescore_later_lean`): not computable before 2021. The candidate is (1 - 0.30) x the
Blend's later week + 0.30 x Base; with no Blend before 2021 there is nothing to lean from, and no Base-only
analogue exists because the decision is the share between the two. Six seasons were not re-walked: the frame's
inputs (`.cache/blend_recheck`) are not in this worktree. The saved per-season table through today's rule gives
the same answer as recorded: +0.58%, z 5.1, 6 of 6, 2-SE path.

**Hurt-teammate mix** (`rescore_mate_doubt`): not re-walked.
- The adopted part needs the hurt family's chance that the teammate plays, fitted on earlier seasons of
  injury-return data. That data starts in 2020, so the first chance is for 2021. 2019-20 cannot be scored without
  extending `returns_fit` back, which this job may not touch.
- The Questionable/Doubtful part (level, sound path) could go back to 2019, since `p_play` exists there. Not run:
  it needs every week 2019-26 rebuilt with each key teammate forced out and in (no saved copy; about 20 minutes)
  and a wide version of its walk. On RB/WR/TE it would meet the same 2019-20 problem.
- Six seasons: the saved table through today's rule still gives small win (+0.07%, z 2.72, 6 of 6, no block).

Player-season view (`own_views`): not run. It needs per-player item lists the wide harness does not build.

### Diagnostics

| Diagnostic | RB share split | QB own model |
|---|---|---|
| `six_season_control` | Base walk equals today's to the bit; -0.009% (z -0.56) against -0.006% (z -0.41) recorded | Base walk equal; own design +0.050% against +0.06% saved; live design +0.05% (z 0.08) against +0.10% (z 0.17) saved |
| `wide_all_seasons_block` (pre-2021 may block, and counts) | 2020 blocks (z -2.35); 6 of 8, needs 6; no path | no block; 10 of 14, needs 10; no path |
| `wide_pre2021_in_count` (counts, cannot block) | 6 of 8 (needs 6) against 5 of 6; no path either way | 10 of 14 (needs 10) against 4 of 6; no path either way |
| `wide_decay_0.7` (0.7 a season back) | -0.011% (z -0.74); 5.1 effective seasons; SE 0.95 of six equal | -0.003% (z -0.03); 5.6 effective seasons; SE 1.03 of six equal |

- **Pooled only against blocking:** on these two decisions the path is the same either way (none). The readings
  differ only in what is reported: with blocking, RB's 2020 is named as a block.
- **The count:** including pre-2021 seasons changes no path here.
- **Decay 0.7 throws the window away,** as predicted: 14 seasons become 5.6 effective seasons and the QB SE is no
  better than today's.

### What could not go back, and why

- RB/WR/TE before 2019: the three PFR inputs start in 2018.
- RB/WR/TE 2019-20 as a fair test: 2019 has one training season; 2020 is the first season with expert ranks.
- Anything on the Blend, ranks or Sleeper's projection: 2020 or 2021 at the earliest. Scored on the Base analogue
  where one exists (RB split, QB), not at all where none does (later-weeks lean).
- The hurt-teammate mix: return data from 2020.
- 2013 at QB/K/DEF is scored on thinner labels (section 2).

### What the chief of staff does next

1. **Owner's call on the window.** As registered it fails. A defensible next step, to be registered as a new
   idea before any score: QB, K and DEF on 2013-26, RB/WR/TE left at 2021-26.
2. **Hold `reports/longer_history_protocol.patch`** until that call. Its mechanics are tested and correct. If the
   QB/K/DEF version goes ahead: change `ADOPT_FROM` for RB/WR/TE to 2021 in the patch and in
   `scripts/history_window.py`, apply it after claude/adopt-and-guard merges, add
   `tests/test_longer_history_protocol.py` to OFFLINE_TESTS, and update CLAUDE.md's adoption line then.
3. **The ramp switch** (`data/fit_seasons.json`, section 1) is separate: no effect before 2027, off until the
   owner says so.
4. **For the owner to see, no action taken:** the QB switch rule against the Sleeper-reading live design now
   reads "no" (3 of 6; 2023 z -2.04). The standing rule (own model always) is unchanged by it.
5. If a wider RB/WR/TE window is still wanted: score pre-2021 seasons on Base's rank-free model only, as its own
   registered idea. 2019 would still be fitted on one season.

### Tested and dropped / registry

All in `reports/registry/longer_history.jsonl`. Nothing here is adoptable except through the primary, which failed.

| Variant | Kind | Result |
|---|---|---|
| `wide_equal_pooled_only` | primary | **Fails.** Conditions 1, 2, 4 met; 3 not (RB 1.14 against 0.95; QB 0.77 against 0.80; two not computable) |
| `six_season_control` | diagnostic | Base identical to today's; decisions reproduced with the differences traced above |
| `wide_all_seasons_block` | diagnostic | RB: 2020 blocks. QB: no block. No path changes against pooled only |
| `wide_pre2021_in_count` | diagnostic | RB 6 of 8, QB 10 of 14; no path changes |
| `wide_decay_0.7` | diagnostic | SE 0.95 (RB) and 1.03 (QB) of six equal: no precision gained |
| `graded_rule_no_sleeper` | diagnostic | 674 of 33,368 rows lost on 2021-26, none gained (section 2) |
| `rows_rebuilt_2020_25` | diagnostic | +0.003% pooled; harness flag only (section 2) |
| `ramp_no_cut` | diagnostic | Identical to today through 2026; behind a switch, off (section 1) |
| `ramp_renorm` | diagnostic | Changes 2021-25 predictions; separate switch, off, not adopted (section 1) |
| `rescore_rb_split` | diagnostic | Six -0.009% (z -0.56), sound; wide -0.032% (z -1.85), no path; SE ratio 1.14 |
| `rescore_later_lean` | diagnostic | Not computable before 2021 (needs the Blend); saved six-season table: 2-SE |
| `rescore_qb_own` | diagnostic | Six +0.050% (z +0.51); wide -0.041% (z -0.57); SE ratio 0.77; switch rule stays yes on the own design |
| `rescore_mate_doubt` | diagnostic | Not re-walked (hurt family from 2020); saved six-season table: small win |
| `se_ratio_ridge_x2` | diagnostic, added before reading | SE ratio QB 0.72, K 0.45, DEF 0.49, TE 1.5, RB 9.1, WR 16.6 |

Tests: `tests/test_longhist_rescore.py` (numpy; skips without it; in OFFLINE_TESTS): equal-weight and decayed
pooling, the SE ratio and its bar, a pre-2021 block showing only in the diagnostic, the count with and without
pre-2021 seasons.

Mutations, each caught: pooled SE added instead of root-sum-square (4 failures); the count ignored (1); the SE bar
ignored (1); the blocking diagnostic given the pooled-only list (1).

Deploy gate (`scripts/dev/gate.py --no-numpy`, network blocked, numpy hidden): 4,224 tests, OK, 102 skipped.
`scripts/dev/docs_check.py`: 0 problems. `scripts/protocol.py` unmodified; no board was built.

Commits (step 6): b7872ef5 (re-scores, registry), d1aace4e (this section), 82f3eb6c (test), and the closing note.

Not done: the Questionable/Doubtful teammate mix on the wide window, the six-season re-walks of the later-weeks
lean and the teammate mix, and the player-season view, each for the reason given above.

