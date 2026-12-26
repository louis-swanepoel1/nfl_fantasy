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


## 4. QB, K and DEF only (owner, 26 Dec 2026)

Owner, 26 Dec 2026: "QB, K, DEF only". Registered as idea `qkd_window` before any score (commit 3a1503ed; one
primary, `qkd_2013_rest_2021_pooled_only`; five diagnostics). Script: `scripts/dev/longhist/qkd_score.py`; numbers
in `reports/qkd_window_score.json`. It reuses the saved predictions from section 3; nothing was re-walked.

**What changed in `scripts/protocol.py`** (the patch `reports/longer_history_protocol.patch`, re-cut and applied):
`ADOPT_FROM` is QB, K and DEF 2013 and RB, WR and TE 2021. `seasons_for(pos, wide=True)` gives each position's
window. `pooled_only_seasons` returns the seasons before 2021 (`POOLED_ONLY_BEFORE`). `verdict(pooled_only=...)` keeps
those seasons in the pooled gain and SE only: they never enter the season check, the wins-or-ties count,
`seasons_needed`, a season guard or a guard trigger. Without `pooled_only`, every verdict is today's.
`scripts/history_window.py` has the same `ADOPT_FROM`. No caller has moved to the wide window yet, and no switch or
live number changed.

### Results first (no bar; B against A, + = B better; pick-right on today's Base top 24 a week, close = within 3 points)

| Comparison | Window | Miss size: gain, SE (% of the miss), z, rows | Pick-right, all pairs, A to B | Close pairs, A to B | Path, guard, watch |
|---|---|---|---|---|---|
| QB own model (matrix "own" design to own_model) | 2021-26 | +0.050%, 0.098, +0.51, 2,953 | 60.92 to 61.03 (25,116) | 54.37 to 54.60 (10,792) | none, none, no |
| | 2013-26 | -0.041%, 0.072, -0.57, 6,756 | 60.21 to 60.29 (60,354) | 54.24 to 54.38 (27,063) | none, none, no |
| QB ridge x2 arm (harness check, no decision) | 2021-26 | -0.020%, 0.020, -1.04, 2,953 | 61.03 to 61.02 | 54.60 to 54.67 (10,718) | none, none, no |
| | 2013-26 | +0.003%, 0.013, +0.19, 6,756 | 60.29 to 60.30 | 54.38 to 54.43 (26,862) | none, none, no |
| K ridge x2 arm | 2021-26 | -0.016%, 0.014, -1.13, 2,594 | 54.37 to 54.46 | 54.32 to 54.41 (24,972) | none, none, no |
| | 2013-26 | -0.004%, 0.006, -0.55, 6,095 | 54.76 to 54.80 | 54.74 to 54.78 (59,544) | none, none, no |
| DEF ridge x2 arm | 2021-26 | +0.013%, 0.018, +0.74, 2,716 | 58.26 to 58.24 | 56.02 to 55.94 (19,947) | none, none, no |
| | 2013-26 | +0.009%, 0.009, +1.00, 6,495 | 58.22 to 58.21 | 55.88 to 55.86 (46,647) | none, none, no |

Season by season (gain as % of the miss, z in brackets; * = pooled only; 2026 is one season among them):

| Season | QB own model | QB ridge x2 | K ridge x2 | DEF ridge x2 |
|---|---|---|---|---|
| 2013* | -0.05 (-0.26) | -0.02 (-0.19) | +0.02 (+0.68) | -0.01 (-0.18) |
| 2014* | -0.72 (-1.62) | +0.04 (+1.59) | +0.01 (+1.60) | +0.02 (+0.61) |
| 2015* | +0.28 (+1.80) | +0.10 (+1.39) | +0.00 (+0.86) | -0.01 (-0.70) |
| 2016* | +0.20 (+0.88) | -0.00 (-0.18) | -0.00 (-0.18) | -0.00 (-0.03) |
| 2017* | +0.09 (+0.36) | +0.01 (+0.23) | +0.01 (+1.84) | -0.00 (-0.52) |
| 2018* | -0.06 (-0.38) | -0.01 (-0.31) | +0.00 (+0.73) | +0.00 (+0.37) |
| 2019* | -0.55 (-1.24) | -0.00 (-0.35) | +0.01 (+1.36) | -0.00 (-0.23) |
| 2020* | +0.04 (+0.15) | +0.03 (+0.96) | -0.00 (-0.80) | +0.04 (+1.33) |
| 2021 | -0.11 (-0.42) | -0.12 (-1.22) | -0.06 (-0.92) | -0.00 (-0.10) |
| 2022 | +0.73 (+2.43) | +0.04 (+0.69) | -0.01 (-0.15) | +0.14 (+1.31) |
| 2023 | -0.23 (-1.10) | -0.01 (-0.64) | -0.00 (-0.17) | -0.01 (-0.66) |
| 2024 | +0.15 (+0.88) | -0.02 (-1.73) | +0.01 (+0.73) | -0.00 (-0.14) |
| 2025 | -0.37 (-1.57) | +0.00 (+0.10) | -0.02 (-0.76) | -0.02 (-1.06) |
| 2026 | +0.15 (+0.60) | -0.01 (-1.22) | -0.02 (-0.88) | -0.02 (-1.57) |
| Won or tied, 2021 on (counted) | 4 of 6 | 3 of 6 | 6 of 6 | 4 of 6 |
| Won or tied, all 14 (pre2021_in_count) | 10 | 11 | 14 | 12 |

SE ratio wide over six (known from section 3, not re-tested): QB own model 0.77, K 0.45, DEF 0.49 (ridge arm; QB
ridge 0.72). No season below z -2 at any of the four, so neither window has a guard or a block.

**Verdicts that differ between the windows: none.** All four comparisons have no path on either window (level,
nothing to adopt), no guard and no watch. The QB own-model figures match section 3's saved numbers exactly.

**Rejected alternatives, beside the primary** (never adoptable): `pre2021_in_check` (pre-2021 seasons also in the
season check) gives no block and no guard anywhere, because no pre-2021 season is below z -2; `pre2021_in_count`
(two thirds of 14 counted) gives 10, 11, 14 and 12 of 14 against 10 needed, and no path changes.

### The primary's verdict: `qkd_2013_rest_2021_pooled_only` passes

| Condition, as registered | Result |
|---|---|
| 1. No-change control exactly 0 in every scored season | **Met.** Gain 0 and SE 0: QB, K, DEF 2013-26; RB, WR, TE 2021-26 (the scored seasons equal `seasons_for(pos, wide=True)` at every position) |
| 2. RB/WR/TE: wide window = ADOPT_SEASONS, no pooled-only season; every recorded verdict unchanged | **Met.** 546 RB/WR/TE verdicts compared, 0 differ (171 captured fixture calls of `tests/test_protocol.py`, `test_season_rescore.py` and `test_longhist_rescore.py` at each of RB, WR and TE; the saved RB share split; the RB/WR/TE ridge arms on 2021-26; 29 season-rule re-score rows with per-season z) |
| 3. A call without `pooled_only` returns today's verdict | **Met.** 208 calls compared with `protocol.py` before the patch, 0 differ (the fixtures plus the saved tables at every position). `verdict` takes no position, so a default call is the same call at every position |
| 4. Composition with the one-season guard | **Met.** `tests.test_longer_history_protocol.PooledOnly`: `test_pre2021_bad_season_never_blocks`, `test_one_pre2021_and_one_2021_on_is_the_guard_alone`, `test_same_season_at_2021_on_behaves_as_today`, `test_pooled_only_season_is_never_a_guard_trigger`, `test_pooled_only_never_moves_seasons_needed`, `test_watch_list_ignores_pooled_only`: all pass |
| 5. `walk_window` keeps the lifted cut for pre-2021 fits and restores the setting | **Met.** `tests.test_wide_window.WideWindow.test_walk_window_lifts_the_cut_for_pre2021_fits_whatever_the_file_says` passes |

All five hold, so the primary passes. This is a frame change: it changes how a QB, K or DEF change is judged, not
any number on the page. No switch was changed. `data/fit_seasons.json` still has `ramp_cut` true (section 1;
whether to turn it off is the owner's call).

Variants run: the primary and all five diagnostics (`six_season_control`, `rb_wr_te_verdicts_unchanged`,
`qkd_verdicts_both_windows`, `pre2021_in_check`, `pre2021_in_count`). Nothing else was run and nothing was tuned.

Registry (`protocol.registry_table`, idea `qkd_window` rows):

| Idea | Variant | Role | Spec | Registered | Result |
|---|---|---|---|---|---|
| qkd_window | qkd_2013_rest_2021_pooled_only | primary | PRIMARY, a FRAME change (it changes how changes are judged, no prediction). The adoption window per position: QB, K and DEF scored on 2013-2026 with every season before 2021 pooled only (in the pooled gain and SE; never in the season check, never in the wins-or-ties count, never a season guard or a guard trigger, whatever its z); RB, WR and TE scored on 2021-2026 exactly as today (ADOPT_FROM RB/WR/TE = 2021, so they have no pooled-only season). Seasons from 2021, 2026 included, keep today's rule (protocol.RULE, season_guard: one season below z -2 is a guard, two or more block; 2026 is one season among them). Passes when ALL hold: (1) the no-change control scores exactly 0 (gain 0, SE 0) in every scored season: QB, K, DEF 2013-26 and RB, WR, TE 2021-26; (2) at RB, WR and TE the patched protocol.seasons_for(pos, wide=True) equals protocol.ADOPT_SEASONS and pooled_only_seasons of it is empty, and every recorded RB/WR/TE verdict re-run through the patched protocol.verdict (the per-season comparisons saved by the longer-history re-score and the saved fixtures of tests/test_protocol.py, tests/test_season_rescore.py and tests/test_longhist_rescore.py) is identical to the unpatched verdict key for key, apart from the one new key pooled_only == []; (3) at every position a call without pooled_only returns today's verdict exactly (same apart from pooled_only == []), so nothing changes until a caller asks for the wide window; (4) composition with the one-season guard: a synthetic frame with one pre-2021 season at z < -2 gives no season_block entry, no guard and no fail; with one pre-2021 and one 2021+ season below -2 the result is exactly the guard on the 2021+ season alone (not a two-season block); the same bad season moved to 2021 or later does block or guard as today; a pooled-only season never raises or lowers seasons_needed; (5) own_model_eval.walk_window keeps the lifted six-season cut for pre-2021 fits whatever data/fit_seasons.json says, and restores the setting afterwards (a test that fails when lifted_cut is removed). Not a pass condition, already measured in idea longer_history and not re-tested here: pooled SE on 2013-26 over 2021-26 is 0.77 (QB own model), 0.45 (K) and 0.49 (DEF), inside the 0.80 bar. REPORTED with no bar, for every recorded QB, K and DEF decision that has per-season comparisons on both windows: miss size (pooled MAE gain and z, each season's z, 2026 as one season) and pick-right on close pairs (scripts/pairwise.py, all pairs and close pairs) on both windows, the path protocol.verdict returns on each, and a list of every verdict whose adopt, path, guard or watch differs. A changed QB/K/DEF verdict is listed for the owner; this job turns no switch on and off and changes no live number. Nothing is tuned, so there is no nested walk-forward pick. | 2026-12-26T06:20:05 | {"condition_1":{"by_pos":{"DEF":{"expected":[2013,2014,2015,2016,2017,2018,2019,2020,2021,2022,2023,2024,2025,2026],"seasons":[2013,2014,2015,2016,2017,2018,2019,2020,2021,2022,2023,2024,2025,2026],"seasons_ok":true,"zero":true},"K":{"expected":[2013,2014,2015,2016,2017,2018,2019,2020,2021,2022,2023,2024,2025,2026],"seasons":[2013,2014,2015,2016,2017,2018,2019,2020,2021,2022,2023,2024,2025,2026],"seasons_ok":true,"zero":true},"QB":{"expected":[2013,2014,2015,2016,2017,2018,2019,2020,2021,2022,2023,2024,2025,2026],"seasons":[2013,2014,2015,2016,2017,2018,2019,2020,2021,2022,2023,2024,2025,2026],"seasons_ok":true,"zero":true},"RB":{"expected":[2021,2022,2023,2024,2025,2026],"seasons":[2021,2022,2023,2024,2025,2026],"seasons_ok":true,"zero":true},"TE":{"expected":[2021,2022,2023,2024,2025,2026],"seasons":[2021,2022,2023,2024,2025,2026],"seasons_ok":true,"zero":true},"WR":{"expected":[2021,2022,2023,2024,2025,2026],"seasons":[2021,2022,2023,2024,2025,2026],"seasons_ok":true,"zero":true}},"passes":true},"condition_2":{"compared":546,"differ":0,"differing":[],"windows_ok":true},"condition_3":{"compared":208,"differ":0,"differing":[]},"condition_4":true,"condition_5":true,"detail":"qkd_window_score.json","fixture_calls_captured":171,"passes":true,"qkd_changed_verdicts":[],"se_ratio_known":"0.77 QB, 0.45 K, 0.49 DEF (idea longer_history, se_ratio_ridge_x2 and rescore_qb_own; stated, not re-tested)"} |
| qkd_window | six_season_control | diagnostic | Control: today's window (every position 2021-26) through the patched protocol; must equal the unpatched verdicts exactly. | 2026-12-26T06:20:05 | {"control_zero":true,"default_call_equals_unpatched":{"compared":208,"differ":0}} |
| qkd_window | rb_wr_te_verdicts_unchanged | diagnostic | Diagnostic for condition 2: count of recorded RB/WR/TE verdicts compared and the number that differ (must be 0); each named. | 2026-12-26T06:20:05 | {"compared":546,"differ":0,"differing":[],"windows":{"RB":{"pooled_only":[],"wide":[2021,2022,2023,2024,2025,2026]},"TE":{"pooled_only":[],"wide":[2021,2022,2023,2024,2025,2026]},"WR":{"pooled_only":[],"wide":[2021,2022,2023,2024,2025,2026]}}} |
| qkd_window | qkd_verdicts_both_windows | diagnostic | Diagnostic, no bar: each recorded QB/K/DEF decision on 2021-26 and 2013-26: pooled gain, z, SE, per-season z, path, guard, watch, pick-right all and close pairs; the differences listed. | 2026-12-26T06:20:05 | {"changed":[],"decisions":[{"differs":[],"name":"QB own model (matrix 'own' design to own_model)","pick_right":{"A":{"six":{"close_hit":0.5437361008154188,"close_pairs":10792,"hit":0.6092331581462016,"pairs":25116},"wide":{"close_hit":0.5424380150020323,"close_pairs":27063,"hit":0.6020727706531465,"pairs":60354}},"B":{"six":{"close_hit":0.5459973875723083,"close_pairs":10718,"hit":0.6102683548335722,"pairs":25116},"wide":{"close_hit":0.5437793165065893,"close_pairs":26862,"hit":0.602884647247904,"pairs":60354}}},"pos":"QB","seasons":{"2013":{"n":448,"pct":-0.0005253950690617918,"pooled_only":true,"z":-0.26496940114563444},"2014":{"n":447,"pct":-0.007219938346435058,"pooled_only":true,"z":-1.6249014416508396},"2015":{"n":477,"pct":0.0027694238314313166,"pooled_only":true,"z":1.7972965618061456},"2016":{"n":486,"pct":0.0020013879661166314,"pooled_only":true,"z":0.8777825939116448},"2017":{"n":479,"pct":0.0008807557777826076,"pooled_only":true,"z":0.3579711665760944},"2018":{"n":482,"pct":-0.0005691924869395189,"pooled_only":true,"z":-0.3786747034272502},"2019":{"n":479,"pct":-0.005522688780034558,"pooled_only":true,"z":-1.2433028540311382},"2020":{"n":505,"pct":0.00036473616328671954,"pooled_only":true,"z":0.15154142506023993},"2021":{"n":525,"pct":-0.0010576302421586475,"pooled_only":false,"z":-0.41748588397385944},"2022":{"n":497,"pct":0.007305396916397181,"pooled_only":false,"z":2.425067440248738},"2023":{"n":533,"pct":-0.0023237571086733994,"pooled_only":false,"z":-1.0961556932981664},"2024":{"n":531,"pct":0.0015483482126047072,"pooled_only":false,"z":0.881034344070558},"2025":{"n":526,"pct":-0.00372460482189613,"pooled_only":false,"z":-1.5749559058574985},"2026":{"n":341,"pct":0.0015027531895343818,"pooled_only":false,"z":0.5983145607864968}},"six":{"pooled":{"effective_seasons":6.0,"gain":0.003928377646610367,"mae_a":7.897177543965539,"mae_b":7.893249166318928,"n":2953,"pct":0.0004974407153366019,"pct_se":0.000983330245862208,"se":0.007765533535925142,"seasons":6,"z":0.5058735022438303},"verdict":{"adopt":false,"guard":null,"path":null,"pooled":{"gain":0.0039,"mae_a":7.8972,"mae_b":7.8932,"n":2953,"pct":0.0005,"se":0.0078,"seasons":6,"z":0.51},"pooled_only":[],"season_block":[],"seasons_needed":4,"verdict":"not adopted","watch":false,"wins_or_ties":4}},"wide":{"pooled":{"effective_seasons":14.0,"gain":-0.003388558924734161,"mae_a":8.258377726947222,"mae_b":8.261766285871955,"n":6756,"pct":-0.0004103177448129114,"pct_se":0.0007238975103261778,"se":0.0059782190758702536,"seasons":14,"z":-0.5668174554544718},"verdict":{"adopt":false,"guard":null,"path":null,"pooled":{"gain":-0.0034,"mae_a":8.2584,"mae_b":8.2618,"n":6756,"pct":-0.0004,"se":0.006,"seasons":14,"z":-0.57},"pooled_only":[2013,2014,2015,2016,2017,2018,2019,2020],"season_block":[],"seasons_needed":4,"verdict":"not adopted","watch":false,"wins_or_ties":4}}},{"differs":[],"name":"QB ridge x2 arm (harness check, no decision)","pick_right":{"A":{"six":{"close_hit":0.5459973875723083,"close_pairs":10718,"hit":0.6102683548335722,"pairs":25116},"wide":{"close_hit":0.5437793165065893,"close_pairs":26862,"hit":0.602884647247904,"pairs":60354}},"B":{"six":{"close_hit":0.5467176426706453,"close_pairs":10724,"hit":0.6102285395763657,"pairs":25116},"wide":{"close_hit":0.5443414833835734,"close_pairs":26871,"hit":0.6029674917983895,"pairs":60354}}},"pos":"QB","seasons":{"2013":{"n":448,"pct":-0.0002125297205783839,"pooled_only":true,"z":-0.19410973843532792},"2014":{"n":447,"pct":0.00043237886091021104,"pooled_only":true,"z":1.5851969605375813},"2015":{"n":477,"pct":0.0010471196266449252,"pooled_only":true,"z":1.389942434799178},"2016":{"n":486,"pct":-1.1253936236520169e-05,"pooled_only":true,"z":-0.1839636937300908},"2017":{"n":479,"pct":8.500507290351983e-05,"pooled_only":true,"z":0.23130073622833053},"2018":{"n":482,"pct":-6.70952755777682e-05,"pooled_only":true,"z":-0.3109089198165752},"2019":{"n":479,"pct":-4.597743222425119e-05,"pooled_only":true,"z":-0.347020307723896},"2020":{"n":505,"pct":0.0002867701629035185,"pooled_only":true,"z":0.9609218607751843},"2021":{"n":525,"pct":-0.0011520530261629823,"pooled_only":false,"z":-1.2160063967706896},"2022":{"n":497,"pct":0.00038355746730680634,"pooled_only":false,"z":0.6929400639880384},"2023":{"n":533,"pct":-0.00010967947306295593,"pooled_only":false,"z":-0.6353591255070627},"2024":{"n":531,"pct":-0.000244564265143076,"pooled_only":false,"z":-1.7315220194090537},"2025":{"n":526,"pct":2.72150225122822e-05,"pooled_only":false,"z":0.09925739324275418},"2026":{"n":341,"pct":-6.648409062814328e-05,"pooled_only":false,"z":-1.223445929584716}},"six":{"pooled":{"effective_seasons":6.0,"gain":-0.0016086063843653586,"mae_a":7.893249166318928,"mae_b":7.894857772703293,"n":2953,"pct":-0.00020379521163849733,"pct_se":0.00019566942536083966,"se":0.0015444675286035514,"seasons":6,"z":-1.041528134825728},"verdict":{"adopt":false,"guard":null,"path":null,"pooled":{"gain":-0.0016,"mae_a":7.8932,"mae_b":7.8949,"n":2953,"pct":-0.0002,"se":0.0015,"seasons":6,"z":-1.04},"pooled_only":[],"season_block":[],"seasons_needed":4,"verdict":"not adopted","watch":false,"wins_or_ties":3}},"wide":{"pooled":{"effective_seasons":14.0,"gain":0.00021616375986362237,"mae_a":8.261766285871955,"mae_b":8.261550122112093,"n":6756,"pct":2.616435183276408e-05,"pct_se":0.00013499479808222147,"se":0.0011152954715637894,"seasons":14,"z":0.19381748189162162},"verdict":{"adopt":false,"guard":null,"path":null,"pooled":{"gain":0.0002,"mae_a":8.2618,"mae_b":8.2616,"n":6756,"pct":0.0,"se":0.0011,"seasons":14,"z":0.19},"pooled_only":[2013,2014,2015,2016,2017,2018,2019,2020],"season_block":[],"seasons_needed":4,"verdict":"not adopted","watch":false,"wins_or_ties":3}}},{"differs":[],"name":"K ridge x2 arm (harness check, no decision)","pick_right":{"A":{"six":{"close_hit":0.5432083934006087,"close_pairs":24972,"hit":0.5437362637362637,"pairs":25025},"wide":{"close_hit":0.5474187155716781,"close_pairs":59544,"hit":0.547643733904144,"pairs":59798}},"B":{"six":{"close_hit":0.5441276578705001,"close_pairs":24973,"hit":0.5445754245754246,"pairs":25025},"wide":{"close_hit":0.5477849801840532,"close_pairs":59548,"hit":0.5479949162179337,"pairs":59798}}},"pos":"K","seasons":{"2013":{"n":369,"pct":0.0001673175211732432,"pooled_only":true,"z":0.6820691149882436},"2014":{"n":445,"pct":0.0001478507132976807,"pooled_only":true,"z":1.60202837659693},"2015":{"n":439,"pct":4.241994777098427e-05,"pooled_only":true,"z":0.8633045081224828},"2016":{"n":446,"pct":-6.271799302396352e-06,"pooled_only":true,"z":-0.1811493935285273},"2017":{"n":442,"pct":5.7855199035130887e-05,"pooled_only":true,"z":1.8414935008696103},"2018":{"n":449,"pct":4.404714362462138e-05,"pooled_only":true,"z":0.7345248506512659},"2019":{"n":452,"pct":5.8160116891530715e-05,"pooled_only":true,"z":1.3619271078782929},"2020":{"n":459,"pct":-3.336092739784931e-05,"pooled_only":true,"z":-0.8005548952178344},"2021":{"n":457,"pct":-0.0005800198454127934,"pooled_only":false,"z":-0.9192994364060544},"2022":{"n":462,"pct":-7.006823475259367e-05,"pooled_only":false,"z":-0.14812643835651373},"2023":{"n":472,"pct":-3.588656829017415e-05,"pooled_only":false,"z":-0.17390760915766548},"2024":{"n":458,"pct":5.2131714517452054e-05,"pooled_only":false,"z":0.7301861981931066},"2025":{"n":456,"pct":-0.0001526621101881369,"pooled_only":false,"z":-0.7605679334341192},"2026":{"n":289,"pct":-0.0001868420714065599,"pooled_only":false,"z":-0.8819384686710315}},"six":{"pooled":{"effective_seasons":6.0,"gain":-0.0005979580687960076,"mae_a":3.6999825289500854,"mae_b":3.7005804870188808,"n":2594,"pct":-0.00016161105197588202,"pct_se":0.00014279941089675479,"se":0.0005283553254623571,"seasons":6,"z":-1.13173472468124},"verdict":{"adopt":false,"guard":null,"path":null,"pooled":{"gain":-0.0006,"mae_a":3.7,"mae_b":3.7006,"n":2594,"pct":-0.0002,"se":0.0005,"seasons":6,"z":-1.13},"pooled_only":[],"season_block":[],"seasons_needed":4,"verdict":"not adopted","watch":false,"wins_or_ties":6}},"wide":{"pooled":{"effective_seasons":14.0,"gain":-0.00013013069368622253,"mae_a":3.6649682277448146,"mae_b":3.665098358438501,"n":6095,"pct":-3.5506636237961765e-05,"pct_se":6.497141751825299e-05,"se":0.00023811818091594005,"seasons":14,"z":-0.5464962531868198},"verdict":{"adopt":false,"guard":null,"path":null,"pooled":{"gain":-0.0001,"mae_a":3.665,"mae_b":3.6651,"n":6095,"pct":-0.0,"se":0.0002,"seasons":14,"z":-0.55},"pooled_only":[2013,2014,2015,2016,2017,2018,2019,2020],"season_block":[],"seasons_needed":4,"verdict":"not adopted","watch":false,"wins_or_ties":6}}},{"differs":[],"name":"DEF ridge x2 arm (harness check, no decision)","pick_right":{"A":{"six":{"close_hit":0.5601594224695443,"close_pairs":19947,"hit":0.5825560073347684,"pairs":25086},"wide":{"close_hit":0.5588355092503269,"close_pairs":46647,"hit":0.582189058022626,"pairs":60373}},"B":{"six":{"close_hit":0.5594061888760721,"close_pairs":19939,"hit":0.582356692976162,"pairs":25086},"wide":{"close_hit":0.5585750734332454,"close_pairs":46641,"hit":0.5821228032398589,"pairs":60373}}},"pos":"DEF","seasons":{"2013":{"n":470,"pct":-5.683577956225405e-05,"pooled_only":true,"z":-0.175251153757246},"2014":{"n":479,"pct":0.00017616716192947807,"pooled_only":true,"z":0.6133728190490001},"2015":{"n":479,"pct":-6.40933649637866e-05,"pooled_only":true,"z":-0.7031737053327602},"2016":{"n":477,"pct":-4.205954125044996e-06,"pooled_only":true,"z":-0.028161692945985025},"2017":{"n":481,"pct":-2.6424635586325446e-05,"pooled_only":true,"z":-0.5204546010713662},"2018":{"n":452,"pct":3.3818277903876784e-05,"pooled_only":true,"z":0.37462336637954974},"2019":{"n":474,"pct":-2.202335751974581e-05,"pooled_only":true,"z":-0.2311613189489215},"2020":{"n":467,"pct":0.00040635306704904544,"pooled_only":true,"z":1.329770070074628},"2021":{"n":478,"pct":-3.3357239091036126e-05,"pooled_only":false,"z":-0.09656041744251487},"2022":{"n":478,"pct":0.0013625696005450751,"pooled_only":false,"z":1.3099193065599317},"2023":{"n":480,"pct":-8.165918515152543e-05,"pooled_only":false,"z":-0.6601101599238092},"2024":{"n":479,"pct":-1.101048786706554e-05,"pooled_only":false,"z":-0.13843732574578982},"2025":{"n":478,"pct":-0.00016853248227883806,"pooled_only":false,"z":-1.056338615703903},"2026":{"n":323,"pct":-0.00021321847444731143,"pooled_only":false,"z":-1.5675606470844083}},"six":{"pooled":{"effective_seasons":6.0,"gain":0.0006561372623844129,"mae_a":4.905487047934909,"mae_b":4.904830910672525,"n":2716,"pct":0.0001337557832632808,"pct_se":0.00018184071473626877,"se":0.0008920172709259931,"seasons":6,"z":0.7355656485252625},"verdict":{"adopt":false,"guard":null,"path":null,"pooled":{"gain":0.0007,"mae_a":4.9055,"mae_b":4.9048,"n":2716,"pct":0.0001,"se":0.0009,"seasons":6,"z":0.74},"pooled_only":[],"season_block":[],"seasons_needed":4,"verdict":"not adopted","watch":false,"wins_or_ties":4}},"wide":{"pooled":{"effective_seasons":14.0,"gain":0.0004392860239847236,"mae_a":5.1590973498171495,"mae_b":5.158658063793164,"n":6495,"pct":8.51478454850814e-05,"pct_se":8.545927750662544e-05,"se":0.00044089273210171965,"seasons":14,"z":0.9963557845253268},"verdict":{"adopt":false,"guard":null,"path":null,"pooled":{"gain":0.0004,"mae_a":5.1591,"mae_b":5.1587,"n":6495,"pct":0.0001,"se":0.0004,"seasons":14,"z":1.0},"pooled_only":[2013,2014,2015,2016,2017,2018,2019,2020],"season_block":[],"seasons_needed":4,"verdict":"not adopted","watch":false,"wins_or_ties":4}}}]} |
| qkd_window | pre2021_in_check | diagnostic | Rejected alternative, reported only: pre-2021 seasons at QB/K/DEF also enter the season check and can guard or block. Verdicts under it listed beside the primary's. Never adoptable. | 2026-12-26T06:20:05 | {"DEF ridge x2 arm (harness check, no decision)":{"adopt":false,"blocks":[],"guard":null,"path":null,"state":"none"},"K ridge x2 arm (harness check, no decision)":{"adopt":false,"blocks":[],"guard":null,"path":null,"state":"none"},"QB own model (matrix 'own' design to own_model)":{"adopt":false,"blocks":[],"guard":null,"path":null,"state":"none"},"QB ridge x2 arm (harness check, no decision)":{"adopt":false,"blocks":[],"guard":null,"path":null,"state":"none"}} |
| qkd_window | pre2021_in_count | diagnostic | Rejected alternative, reported only: pre-2021 seasons at QB/K/DEF also enter the wins-or-ties count (two thirds of 14). Verdicts under it listed beside the primary's. Never adoptable. | 2026-12-26T06:20:05 | {"DEF ridge x2 arm (harness check, no decision)":{"adopt":false,"count_ok":true,"needed":10,"of":14,"path":null,"wins_or_ties":12},"K ridge x2 arm (harness check, no decision)":{"adopt":false,"count_ok":true,"needed":10,"of":14,"path":null,"wins_or_ties":14},"QB own model (matrix 'own' design to own_model)":{"adopt":false,"count_ok":true,"needed":10,"of":14,"path":null,"wins_or_ties":10},"QB ridge x2 arm (harness check, no decision)":{"adopt":false,"count_ok":true,"needed":10,"of":14,"path":null,"wins_or_ties":11}} |

Tests: the touched suites with numpy hidden (`test_protocol`, `test_longer_history_protocol`, `test_history_window`,
`test_season_rescore`, `test_longhist_rescore`, `test_fit_seasons`, `test_rules_volume`): 134 tests, OK, 10 skipped.
Deploy gate (`scripts/dev/gate.py --no-numpy`, network blocked, numpy hidden): 4,292 tests, OK, 103 skipped.
`scripts/dev/docs_check.py`: 0 missing. Build side-effect files reverted; no switch changed.

### Review and what is still open (26 Dec 2026)

Independent review (commit 20d15a75): numbers reproduced from the saved packs (`reports/qkd_window_score.json`
byte-identical), 3,000 random frames against the protocol before the patch (0 differ on a default call), 3,000 with
pooled-only seasons (the season check, guard, count and `seasons_needed` always equal the 2021-26 frame's; a
verdict moves only through the pooled gain or SE), seven mutations, none survived. Two fixes after it:

- **A season from 2021 on can never be pooled only.** `protocol._pooled_only` refuses it (ValueError) in `verdict`
  and `season_check`; before, a caller naming 2023 and 2024 would have taken them out of the check and the count
  without a word. Test: `test_a_season_from_2021_on_can_never_be_pooled_only` (removing the check fails it). The
  stored patch was re-cut (round trip from 397be781 gives today's `protocol.py`); `qkd_score.py` re-run:
  identical output. Suites that import protocol, numpy hidden: 764 tests OK, 12 skipped.
- **CLAUDE.md says where the window applies.** Only `own_model_exp.py --window wide` judges QB, K and DEF on
  2013-26 today. `own_model.adopt_verdict` and the weekly challengers loop still judge on 2021-26.

Open:

1. Move `own_model.adopt_verdict` and the challengers loop to the wide window at QB, K and DEF (they need the
   pre-2021 predictions walked, which the weekly job does not build). Until then the 2013-26 window is used in
   research runs only.
2. `data/fit_seasons.json` `ramp_cut` is still true (the cut kept, 2020 drops out of training in 2027). The repo
   records no owner word to turn it off; it is the owner's switch and his question.
3. Pick-right is reported per window, not season by season (the registered spec asked for both windows only).
4. `test_wide_window` (the `walk_window` lifted-cut test) skips with numpy hidden, so the deploy gate's
   numpy-free run does not cover it; `board.yml`'s numpy job runs the same `OFFLINE_TESTS` list with numpy.
5. `seasons_for("ALL", wide=True)` is 2013-26 while RB, WR and TE rows start in 2021 (documented; an ALL frame on
   the wide window mixes the two).
