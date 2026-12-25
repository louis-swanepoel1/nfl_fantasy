# Season guard, job 2: the second RB arm's evaluation (guard_eval), the rows delta, and the parity primary

Owner, 25 Dec 2026: build the watch-and-tell season guard in full now. Design: `reports/season_guard.md` sections
3.1-3.6 and 3.9 (option A, the second arm in the Tuesday job). Registry:
`reports/registry/season_guard_arm_20261225.jsonl` (idea `season_guard_arm`, primary `eval_parity_FG`, committed
in 18256fd2 before any score). **Watch and tell: nothing in this job changes what a build serves.** The Tuesday
workflow runs the guard as its own step after Train (section "The arm"); it is a no-op until the one-off files are on
`blend-train`. Independent review: section "Review" at the end.

## Summary and sign-off (project manager, 25 Dec 2026)

**Build job: nothing adopts, no switch changed, no served number changed.** The RB share split is still off in
`model.SHARE_SPLIT_POS` on this branch (`("WR", "TE")`); the guard is watch and tell and has no switch of its own.

- **Miss size, F (off) -> G (on), 7,967 graded RB rows:** MAE 4.4472 off, 4.4476 on, difference -0.0004 points a
  player-week (-3.2 points over six seasons; + = the on arm misses by less). By season, z clustered by team-game:
  2021 -0.60, 2022 -1.16, 2023 -0.36, 2024 -0.43, 2025 -0.14, 2026 +1.95 (one season of six). No season is clearly
  worse (none below -2).
- **Pick-right on close pairs** (20,103 pairs, same-week RBs within 10% of each other's on number): 52.28% off,
  52.33% on.
- **`protocol.verdict` on these six seasons** (re-run at sign-off, no stated reason): path none, watch no; pooled
  z -0.46 (season-equal), gain -0.01% of the error; wins or ties 5 of 6 (4 needed); `season_check` blocks nothing.
  That is the reading the guard watches for, not an adoption: this job adopts nothing.
- **Registered primary `eval_parity_FG`: PASS** (re-run at sign-off, every number reproduces): largest z gap
  4.4e-16 against the 1e-6 bar, the same rows every week, the same first fire (none in any season).
- **Every variant:** `eval_vs_report_table` number gap 0, z gap 3.3e-16, no fire decision differs;
  `pairing_control` off against itself exactly 0, placebo G -> Gs2 never fires (lowest z -1.99, 2024), four broken
  pairings refused; `off_arm_one_week` fitted members exact, champion series differ by up to 0.483 because F kept
  the published champion numbers (the one-off off file must be built the way the on file is); `actions_minutes`
  18-24 a run, 77-102 a month, total 1,727-1,752 of 2,000 (398 of 864 local seconds measured, no runner timing).
- **Tests at sign-off:** `tests.test_guard_arm` + `tests.test_train_workflow`, numpy hidden: 91 run, OK, 2 skipped.
  Full offline gate once before the review fixes: 164 modules, 4,050 tests, OK.

**Open at sign-off:**
1. `tests.test_guard_arm` is in no CI list (`board.yml` belongs to another branch; integration step 0).
2. Six sub-steps (packs, fstore_seed, rows, store, champ, matrix) have run only on fixtures; their first real run
   is the first Tuesday after the one-off files are pushed.
3. Minutes are about twice the design's 45 a month, and mostly estimated.
4. Time limits: the guard step may run 40 minutes inside the job's 90 (30 since the integrate fix round). A cold Train (30-40 on a runner, plus
   setup) followed by a guard that hangs to its limit leaves about 10 minutes for the commit; the first real runs
   should be read for this, and the guard limit lowered if Train runs long.
5. The evaluator is the built-in fallback until `scripts/season_guard.py` is integrated (steps 1-2).

## Contract

Fixed here first; `scripts/dev/train_weekly.py guard_eval` writes exactly this, and `scripts/season_guard.py`
(branch `claude/season-guard-build`) reads it.

### The pairs file (per change and season)

`guard/<id>/pairs_<season>.json.gz` (gzip, `mtime=0`, JSON):

```
{"version": 1, "id": "rb_share_split", "pos": "RB", "season": 2027, "through_week": 9,
 "rows": [[week, team_game, off, on, actual], ...],
 "keys": [pid, ...]}
```

- `rows` is the shape `season_guard.evaluate(pairs, rule)` takes: (week, team-game, off number, on number,
  actual), sorted by (week, team_game, player key). `keys` is the player key (gsis id) of each row, aligned with
  `rows` (for audits; `evaluate` never reads it).
- **A row** is a graded RB row (the matrix's `played == 1` and actual not empty, `data.Mat.graded`) of the season
  with week <= `through_week`, present in BOTH arms' walk-forward files. `team_game` is the matrix's cluster key,
  `"<season>-<week>-<game_id>"` (or `"<season>-<week>-<team>"` with no game id): the same clusters as
  `data.Mat.cluster`, `rainx.paired` and section 2's replay.
- **The number** of each arm is its walk-forward served number, value if he plays, rebuilt as `rainx.frame` and
  section 2 rebuild it, in the standard library (`train_weekly.guard_served`): the rank recipe `R3` where it
  differs from the rank-free one (`E3`), else `E3`, each plus its walk-forward median shift (the median of
  actual minus number over graded rows of earlier weeks, every season, when there are more than 300), floored at
  0, then leaned toward the champion by `blend_model.lean_weight_for` (the champion from the file's `champ`
  series where it has one, else the matrix's). The number is the export as of week W on week W's rows: what
  section 2 back-tested, so its measured false-alarm rate and detectable size apply.
- **Refusals** (SystemExit naming the reason; nothing written): the two files disagree on the graded weeks of the
  season up to `through_week` (a week missing in one arm); for a week both grade, the graded keys differ or an
  actual differs (by more than 1e-9) or a team-game differs; the off file is not tagged as the off arm of `<id>`
  or the on file is (the tag below); a file of another position or format; no graded week.

### The arm tag

The off arm's walk-forward file carries `"guard_off": ["<id>"]` at its top level (and, where a week records its
`inputs` tag, `inputs.guard_off` agrees). The on arm's file carries no `guard_off`. This is section 3.5's
`blend_model.input_tag` extension seen from the job: `guard_arm` (worker 2) writes the tag when it extends the off
file; job 3 makes `blend_model.wf_input_problem` refuse a file whose tag does not match the build's guard state.

### The state file

`guard/season_guard_state.json`:

```
{"version": 1, "season": 2027, "written": "<UTC ISO time>",
 "changes": {"rb_share_split": {
     "pos": "RB", "through_week": 9, "min_weeks": 6, "z_cut": -2.0,
     "state": "on" | "off", "off_after_week": null | w,
     "path": [{"week": w, "rows": n, "points": p, "z": z | null}, ...],
     "pairs": "guard/rb_share_split/pairs_2027.json.gz", "pairs_sha256": "<sha256 of the gzip bytes>",
     "arms": {"off": {"file": "<path>", "sha256": "...", "weeks": [w, ...]},
              "on":  {"file": "<path>", "sha256": "...", "weeks": [w, ...]}},
     "evaluator": "season_guard.evaluate" | "train_weekly fallback"}}}
```

- **Sign convention.** `points` = the season-to-date sum of |off - actual| - |on - actual| (positive = the on arm
  missed by less). `z` = `stats.paired_diff(errors_a=off - actual, errors_b=on - actual, clusters=team_game)["z"]`
  on rows with week <= w, so a negative z means the on arm missed by more. `z` is null where `stats` gives none
  (under `stats.MIN_CLUSTERS` clusters).
- **The fire.** The first week with at least `min_weeks` (6) distinct graded weeks seen and
  `protocol.clearly_worse(z)` (strictly below `protocol.SEASON_BLOCK_Z`, -2.0; exactly -2.0 does not fire; read
  at run time, never copied). Then `state` = "off", `off_after_week` = that week. **Not reversible within the
  season:** the path keeps being computed every week (both arms keep running), and a state file of the same
  season that is already off stays off at its earlier `off_after_week` whatever later rows say. A new season
  starts on with a new path; another season's state file is replaced, not merged.
- `z_cut` records the cut in force when written (for the reader); the rule itself is `protocol.clearly_worse`.
- **Watch and tell.** The state only reports (wrap, scorecard, a page line in job 4). Nothing reads it to change a
  served number in this job.
- The evaluator is `season_guard.evaluate(pairs, rule)` when `scripts/season_guard.py` is importable and returns
  a state of this shape; otherwise `train_weekly._guard_evaluate_fallback`, the same rule (marked for removal at
  integration).

### Layout

| What | Local (the runner's cache) | On `blend-train` |
|---|---|---|
| on arm's walk-forward file | `.cache/blend/wf/RB.json.gz` (today's) | `wf/RB.json.gz` (today's) |
| on arm's RB matrix | `.cache/blend/mat/mat_RB.npz` | not kept (rebuilt) |
| off arm's walk-forward file | `.cache/guard/<id>/wf/RB.json.gz` | `guard/<id>/wf/RB.json.gz` |
| off arm's RB matrix | `.cache/guard/<id>/mat/mat_RB.npz` | not kept (rebuilt by `guard_arm`) |
| finished seasons' off rows, as a delta from the on packs | `.cache/guard/<id>/rows_delta_<season>.json.gz` | `guard/<id>/rows_delta_<season>.json.gz` |
| off arm's champion numbers | `.cache/guard/<id>/bakeoff/champ.json.gz` | `guard/<id>/bakeoff/champ.json.gz` |
| off arm's feature-store part (worker 2 names the files) | `.cache/guard/<id>/fstore/` | `guard/<id>/fstore/` |
| off arm's export | `.cache/guard/<id>/models/blend_RB/` | `guard/<id>/models/blend_RB/` |
| pairs | `.cache/guard/<id>/pairs_<season>.json.gz` | `guard/<id>/pairs_<season>.json.gz` |
| state | `.cache/guard/season_guard_state.json` | `guard/season_guard_state.json` |

- **One-off files** (made once at switch-on; `train_weekly.guard_ready(root, id)` is True only when all exist
  under `root/guard/<id>/` for the branch or `root/<id>/` for `.cache/guard`): `wf/RB.json.gz`,
  `bakeoff/champ.json.gz` and at least one `rows_delta_<season>.json.gz`. Without them every guard command is a
  no-op: a log line, exit 0.
- **The rows delta** (`scripts/dev/guard_rows.py`): per finished season, for each pack row of the change's
  positions (keyed as `splitr4/rows.py` keys rows: week, sleeper id, position, name, team), the packed fields
  that differ: numbers as on minus off rounded to 3 places (as `matrix.pack` rounds), and explicitly a field
  present on one side only or a non-numeric difference (`{"set": {field: off value}, "del": [field],
  "sub": {field: on - off}}`). `apply(on packs, delta)` gives back the off packs field for field (`check` proves
  it). The rows of every other position must be identical in both packs, and both packs must hold the same rows
  in the same order, or the tool refuses.

## What exists (25 Dec 2026, branch `claude/season-guard-arm`)

- **`scripts/dev/train_weekly.py`** (standard library; runs with numpy hidden):
  - `guard_eval(season, week, change, on_wf, off_wf, on_mat, off_mat, out)`: the contract above. Defaults from
    the layout. Validates everything, then writes the pairs and the state atomically (`_atomic_write`).
  - `guard_served(st, M)`: the served number of section 2 (rainx.frame's recipe, shift and lean) from a
    walk-forward file and the RB matrix. `guard_matrix(mat)`: the matrix's columns read from the `.npz` with
    `zipfile` and a small `.npy` reader (`_npy`; f8, f4, i8, i4, bool, unicode).
  - `guard_pairs`, `guard_tag_problem`, `guard_rule`, `guard_evaluate` (season_guard.evaluate if importable and of
    the contract's shape, else `_guard_evaluate_fallback`, marked for removal), `guard_ready(root, id)`,
    `guard_dir`. Constants `GUARD`, `GUARD_ID`, `GUARD_POS`, `GUARD_MIN_WEEKS` (6), `GUARD_ONE_OFF`.
  - CLI `guard-eval --id --season --week --on-wf --off-wf --on-mat --off-mat --out`: a log line and exit 0 when
    the one-off files are missing (or the named off file is). **Not in `STEPS`** and in no workflow yet.
  - Run time on the real arms: about 2 seconds a season (both files and both matrices read, every season's served
    number rebuilt for the shift): nothing against the Actions budget.
- **`scripts/dev/guard_rows.py`** (standard library): `delta`, `apply`, `check` as in the Layout. Checked on real
  packs (read only, written under `scratch_guard/`, git-excluded):

  | Pair, positions | Rows a season | Rows changed (2020-25) | Fields changed | apply(on, delta) == off |
  |---|---|---|---|---|
  | F -> G (the guard's pair), RB | 7,424-8,607 | 840, 914, 921, 827, 873, 825 | 2,232-3,130 | every season, byte for byte |
  | before the split (`packs_orig`) -> G, RB, WR, TE | same | 1,375-1,957 | 3,349-6,319 | every season |
  | `packs_orig` -> G, RB only | refused: "a TE row differs, outside ['RB']" | | | |

  The F -> G delta is about 14 KB a season (100 KB for 2020-25). A first version compared values with `==`
  and lost one signed zero (`-0.0` read back as `0.0` in 2020): the delta and the check now compare the
  serialised value, and a field put back records the row's field order.
- **`tests/test_guard_arm.py`** (15 tests, numpy hidden): the hand-computed z (3 x sqrt 2 on five rows), pairs
  and state shape, control exactly 0, fire at the 6th graded week and not the 5th, exactly the cut does not fire
  and patching `protocol.SEASON_BLOCK_Z` moves the fire, off for the rest of the season (in one run and across
  runs), a new season starts on, `through_week` limits the rows, the four refusals write nothing, the no-op,
  `guard_rows` round trip and refusals. `tests/test_train_workflow.py` still passes (55 tests, numpy hidden).
- **Mutation run** (`scripts/dev/mutate.py`, numpy hidden, 13 mutations): 13 of 13 caught after one test was
  added (M11, `guard_rows` without its row-key check, was first missed: the only different-row case was in
  another position, refused by the position check). Caught: fire needs one more week (M1), `<=` at the cut (M2),
  a fire not kept across runs (M3), actuals not compared (M4), rows not compared (M5), weeks not compared (M6),
  tag not checked (M7), the paired difference's sign flipped (M8), a file written before the checks (M9), the
  no-op without the rows delta (M10), row keys (M11), another position (M12), signed zero (M13).
- **`scripts/dev/seasonguard/arm_parity.py`** (offline, numpy for the comparison side): the primary and two
  diagnostics below; `record` appended the three results to the registry.

### Left open for worker 2 (`guard_arm`, wiring)

- `guard_arm` must write the off file's tag `"guard_off": ["rb_share_split"]` (top level; and in each week's
  `inputs` tag if it records one); the registered files F and G predate the tag, so `arm_parity.py` scores on a
  tagged scratch copy of F.
- The off arm's RB matrix (`.cache/guard/<id>/mat/mat_RB.npz`) is what `guard_eval` reads for the off side's
  actuals and team-games; it must be built from the off rows each run (the on matrix is not a substitute: the
  split changes its columns, and `guard_eval` refuses if actuals or team-games disagree).
- The store part's file names under `guard/<id>/fstore/`, the `STORES`-style save/restore of `guard/`, adding
  `guard_arm` and `guard_eval` to `STEPS` (after `verify`) and the workflow's commit of `guard/` are worker 2's.
- When `scripts/season_guard.py` lands, `guard_evaluate` uses its `evaluate(pairs, rule)` if it returns
  `{"state", "off_after_week", "path": [{"week", "rows", "points", "z"}]}`; a different shape falls back silently
  to the built-in rule. At integration: delete `_guard_evaluate_fallback` and make a shape mismatch an error.
  Only `ImportError` falls back; any other error from `season_guard` raises.
- `pairs["rows"]` hold full floats (no rounding), so a CI re-check without numpy reproduces the z exactly.

## Primary and diagnostics

Registry `reports/registry/season_guard_arm_20261225.jsonl`: primary `eval_parity_FG` and four diagnostics
registered in 18256fd2 before any score; three results recorded (`arm_parity.py record`). `off_arm_one_week` and
`actions_minutes` were run by worker 2 (section "The arm" and "Minutes" below; both recorded).

### Miss size and pick-right, F (off) -> G (on), the guard's rows (every graded RB row both arms grade)

Difference = MAE off - MAE on (+ = the on arm misses by less); z clustered by team-game. Close pairs: same-week
RBs within 10% of each other's on number whose actual points differ (registered definition; the report's 2.1
table used the week's top 36 only, so its close-pair rates differ).

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2021-26 |
|---|---|---|---|---|---|---|---|
| Rows | 1,370 | 1,443 | 1,366 | 1,339 | 1,380 | 1,069 | 7,967 |
| MAE off (F) | 4.7621 | 4.3245 | 4.1142 | 4.3472 | 4.6625 | 4.4823 | 4.4472 |
| MAE on (G) | 4.7631 | 4.3263 | 4.1148 | 4.3478 | 4.6627 | 4.4798 | 4.4476 |
| Difference (z) | -0.0011 (-0.60) | -0.0018 (-1.16) | -0.0005 (-0.36) | -0.0006 (-0.43) | -0.0002 (-0.14) | +0.0026 (+1.95) | -0.0004 (-0.65) |
| Season total, points | -1.5 | -2.7 | -0.7 | -0.8 | -0.2 | +2.7 | -3.2 |
| Close pairs | 3,409 | 3,660 | 3,362 | 3,429 | 3,393 | 2,850 | 20,103 |
| Pick-right on close pairs, off / on % | 53.24 / 52.86 | 53.01 / 52.70 | 50.54 / 50.83 | 52.67 / 53.43 | 52.58 / 52.46 | 51.40 / 51.47 | 52.28 / 52.33 |

No season clearly worse (all z above -2); 2026 is one season of six. The pooled z here (-0.65) is over every row
clustered by team-game; section 2.1's -0.46 is the season-equal pooling of `protocol.verdict`.

### PRIMARY `eval_parity_FG`: **PASS**

`guard_eval` (standard library, numpy hidden) on the two registered files, per season through week 18, against
`replay.py`'s `replay`/`zstat` (numpy) on the same pairs, N 6, Z `protocol.SEASON_BLOCK_Z` (-2.0):

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Graded weeks | 17 | 17 | 17 | 17 | 17 | 14 |
| Largest abs z gap from the 6th graded week | 2.2e-16 | 4.4e-16 | 1.5e-16 | 3.3e-16 | 3.3e-16 | 2.2e-16 |
| Rows count the same every week | yes | yes | yes | yes | yes | yes |
| First fire, guard_eval / replay | none / none | none / none | none / none | none / none | none / none | none / none |
| Season-to-date z, season end | -0.60 | -1.16 | -0.36 | -0.43 | -0.14 | +1.95 |
| Lowest z from the 6th graded week | -1.75 | -1.16 | -0.51 | -0.57 | -0.75 | +0.27 |

Bar: every gap at most 1e-6, the same rows, the same first fire: met in all six seasons. As expected from section
2.1, no fire on F -> G in any season. The evaluator was the built-in fallback (`scripts/season_guard.py` is not on
this branch).

### Diagnostic `eval_vs_report_table` (no pass bar)

Against section 2's frame cache (`rb_frames.npz`, `rainx.frame` with both arms' ok mask, the table of 2.1):

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Rows, guard_eval / report | 1,370 / 1,370 | 1,443 / 1,443 | 1,366 / 1,366 | 1,339 / 1,339 | 1,380 / 1,380 | 1,069 / 1,069 |
| Largest number gap (off, on, actual) | 0 | 0 | 0 | 0 | 0 | 0 |
| End-of-season z gap | 3.3e-16 | 0 | 1.1e-16 | 1.7e-16 | 1.4e-16 | 0 |
| A fire decision differs | no | no | no | no | no | no |

The standard-library rebuild of the served number reproduces section 2's numbers exactly on the same row
universe: the guard reads the quantity that was back-tested.

### Diagnostic `pairing_control`

- **Off against itself** (F tagged as off, F as on), six seasons: every week's points exactly 0.0 and z exactly
  0.0; never fires.
- **Seed placebo, G (off) -> Gs2 (on)**: no fire in any season; season-end z +0.37, -0.77, +1.89, -0.40, +1.73,
  +0.37 (2021-26); lowest z from the 6th week -1.16, -0.88, +1.41, **-1.99** (2024), +1.21, +0.37. 2024 came
  within 0.01 of the cut on a pure tree-seed difference: the false-alarm caveat of 3.6 stands.
- **Broken pairings refused**, nothing written: a week dropped from one arm ("2025: the arms grade different
  weeks"), one arm's week-9 rows moved to week 10's keys ("different rows"), one actual changed by 1 point
  ("actual points differ"), an untagged off arm ("not tagged as the off arm").

## The arm (worker 2, 25 Dec 2026)

`scripts/dev/train_weekly.py guard_arm` keeps the off arm of a guarded change, one graded week a run, **entirely under
`.cache/guard/<id>/`** (`<gd>`). Nothing under `.cache/blend`, `.cache/fstore`, `data/models` or the on arm's packs is
written; nothing the build serves changes.

- **The change is data:** `guard_change(id)` reads `data/season_guard.json` (job 1's entries on `main`) when it exists,
  else the built-in default `GUARD_DEFAULT` for `rb_share_split` only (`{"pos": "RB", "switch": {"kind":
  "share_split_pos", "remove": ["RB"]}}`; marked for the chief of staff). Any other switch kind is refused: each kind
  needs its own reader.
- **The arm tree** `<gd>/tree` (rebuilt each run, about 0.2 s): `scripts/` copied (real files, so every module's own
  `ROOT`/`CACHE`/`STORE`/`PACKED`/`OUT`/`WORK`/`MODELS`, all derived from `__file__`, land in the tree); every other
  top-level entry (`reports/registry`, `config.json`, ...) and `data/` linked read-only, except `data/models` ->
  `<gd>/models`, and `data/training`, whose non-pack files (rank history, ...) are linked and whose packs are the off
  packs (`<gd>/packs`); `.cache/` linked entry by entry to the shared cache except the rows (`matrix_rows_*`), the
  champion's row cache and the stores, with `.cache/blend/wf` -> `<gd>/wf`, `.cache/blend/mat` -> `<gd>/mat`,
  `.cache/fstore` -> `<gd>/fstore`, `.cache/bakeoff` -> `<gd>/bakeoff` (the frozen RB family picks `E3/` linked; not
  the on champion numbers or the bake-off matrices). This replaces patching module constants one by one: many modules
  copy `CACHE` at import, which an in-memory patch misses.
- **Sub-steps** (`GUARD_SUBSTEPS`, stop at the first failure; seconds and peak GB each, as `run_child`):
  1. `packs` (parent): the finished seasons' off packs = the on packs + the saved delta (`guard_rows.apply`); every
     season from 2020 needs its `rows_delta_<season>.json.gz`, else refused.
  2. `tree` (parent), 3. `fstore_seed` (parent): the on store's parts `<gd>/fstore` lacks are copied in (labels
     reused; a part whose inputs differ in the off arm, the legacy rows' parts, carries another hash and the store
     step rebuilds it); the arm's own parts are kept.
  4. `rows` (fenced child): this season's `matrix_rows_<S>_<ww>.json`, weeks 2..W, regenerated in the tree with
     `model.SHARE_SPLIT_POS` minus the removed positions **in memory** (as `pin_last_week`: no file edited).
  5. `store`: `features_store build 2020-S` on the tree (only stale parts). 6. `champ`: the champion walk
     (`setup_champ.py`, as `splitr4/arm.sh store`) -> `<gd>/bakeoff/champ.json.gz` and the off benchmark parts.
  7. `matrix`: `data.build` for **RB, WR and TE**: RB's pooled member H5 is fitted on the three matrices together
     (`train_blend.fit_h5`, `VS.POOL`), found by the one-week run; the design's "RB matrix only" is not enough.
  8. `extend`: `train_blend.extend('RB', S, w, root=<gd>/mat, wf_dir=<gd>/wf)` for each week the off file lacks
     (`todo_weeks`: a missing off file stops here, as the on arm's preflight does).
  9. `current`: `train_blend.current(S, W + 1, ['RB'], out=<gd>/models)`.
  10. `tag` (parent): `"guard_off": [id]` at the top level of `<gd>/wf/RB.json.gz` and of the export's `export.json`,
      written by this tool on its own files only (each week's `inputs` tag is left as `extend` wrote it, so
      `blend_model.wf_input_problem` sees the usual tag); `guard_eval` refuses an untagged off file.
  11. `verify`: the export as of (S, W + 1), the tag on both files, and the live loader itself
      (`blend_live.load_models(['RB'], S, W + 1)` on the tree, whose `data/models` is `<gd>/models`).
- **The fences** (`guard_fences`, every child): `guard_assert_outputs` before any write (every output path under
  `<gd>` lexically and resolved; `<gd>` must be `<cache>/guard/<id>`); then `open` (builtins and `io`), `os.replace`,
  `rename`, `remove`, `unlink`, `mkdir`, `rmdir` and `shutil.rmtree` refuse any path outside `<gd>` (`GuardFence`). A
  write to a linked raw file replaces the link with a real file (copy on write), so the shared file is never written.
  **Reads of the on arm's rows raise** (`guard_on_patterns`, resolved: the on row cache, `data/training/rows_*`, the
  on walk-forward files and matrices, the on champion numbers and bake-off matrices, the champion's row cache, the on
  exports). The packs step reads the on packs once, outside the fence, only to apply the delta. C-level writers (none
  in these steps' outputs) are outside the fence; `guard_assert_outputs` covers the declared outputs.
- **In `run` and the workflow.** `run(..., guard="auto")`: after a full successful run (verify included),
  `guard_run` when `guard_ready(.cache/guard)`, else one log line; the exit code never changes. The workflow passes
  `--guard off` to Train and runs `train_weekly.py guard --season S --week W` as its own step "Season guard (off arm
  and evaluation)", after Train and before the commit, `if: success() && todo`, `continue-on-error: true`, and inside
  `if [ -f ../blend-train/guard/rb_share_split/wf/RB.json.gz ]` (else "nothing to do"). `guard` also does nothing
  when the run report does not say ok.
- **A failed guard** (decided: **the exports still commit; the guard files are not updated; `last_run.json` names the
  failure**). `guard_run` never raises: it writes `"guard": {"ok": false, "why": "guard_extend exit 1", "arm":
  {...}}` into the run report (`.cache/blend/train_weekly.json`, copied as `last_run.json`), and `save_store` copies
  the guard files only when the report says `"guard": {"ok": true}`. The branch keeps last week's guard state; the
  next run extends the off file from its first missing week (restartable). A guard step never publishes a
  half-written state.
- **Stores:** `GUARD_STORES` (`guard_stores(id)`, apart from `STORES`, so today's "missing or empty: nothing saved"
  rule is unchanged): `guard/<id>/{rows_delta_*.json.gz, pairs_*.json.gz}`, `guard/<id>/wf/RB.json.gz`,
  `guard/<id>/fstore/bm_*.jsonl.gz` (the off benchmark tables: they carry the off champion; labels are the on arm's,
  legacy parts are rebuilt from the rows), `guard/<id>/bakeoff/champ.json.gz`, `guard/<id>/models/blend_RB/*`,
  `guard/season_guard_state.json`. `restore-store` restores them when present (absent: skipped silently);
  `save-store` saves them only after an ok guard.
- **Tests** (`tests/test_guard_arm.py`, 29 tests with worker 1's, 36 after the review, numpy hidden; `tests/test_train_workflow.py` 55
  unchanged): the change as data; `run` without guard files unchanged (same steps, report without `guard`, exit 0);
  no guard after a failed run; a failed or raising guard keeps exit 0 and names the failure; save/restore with guard
  files leaves the `STORES` files identical, saves exactly the seven guard files, and a missing `STORES` file is still
  refused; guard files not saved without an ok guard; output-path assertion (wrong folder, a path outside, a path
  lexically outside resolving inside, a symlinked output resolving outside); fences (write outside refused, copy on
  write); **the off arm never reads on-arm rows** (no tree file resolves to an on pattern; with the fences on, opening
  each on path raises, plain and gzip); packs refused without a delta and linked into the tree; store seed keeps the
  arm's own parts; the tag; the `guard` CLI no-op; the workflow (step after Train, before the commit, conditional,
  `continue-on-error`, Train passes `--guard off`, commit rules unchanged) and its shell run with and without the file
  (a stub `python` on `PATH`).
- **Mutation run** (12 + 2, numpy hidden): all caught. M1 no `guard_ready` check (2 tests), M2 save ignores ok, M3
  no lexical output check (first missed: the resolved check covered the only case; a lexically-outside path that
  resolves inside was added), M4 no read fence, M5 no copy on write, M6 the tree links on rows, M7 the workflow step
  unconditional (2 tests), M8 guard errors propagate, M9 restore skips guard files, M10 tag not written, M11 guard
  after a failed run (first missed; test added), M12 Train runs the guard too.

### Diagnostic `off_arm_one_week` (registered; recorded)

Run once in scratch (`scratch_guard/oneweek/`, git-excluded): code = arm F's tree (`FIELDS_VERSION` 19,
`SHARE_SPLIT_POS` WR,TE: the off arm of the RB split), F's cache linked read-only as the shared cache, off file =
`res/F/wf/RB.json.gz` truncated to end at 2026 Week 14 and tagged, matrices = `res/F/mat` (RB, WR, TE). Sub-steps
`tree`, `extend` (Week 15), `current` (as of Week 16), `tag`, `verify`. **Not run:** `packs`, `fstore_seed`, `rows`,
`store`, `champ`, `matrix` (they need the one-off rows delta, which exists only after the RB rebuild; on this branch
`SHARE_SPLIT_POS` has no RB, so on and off RB rows are the same here, and F is the reference). Nothing under F's arm
or results was modified (checked by mtime).

| Sub-step | Seconds (local, 4 shared cores) | Peak GB | Exit |
|---|---|---|---|
| tree | 0.2 | 0.0 | 0 |
| extend RB, Week 15 (fit 192.6 s, of which the drift guards 118.5 s) | 197.1 | 2.05 | 0 |
| current RB, as of Week 16 | 199.5 | 2.04 | 0 |
| tag | 0.9 | 0.0 | 0 |
| verify (live loader accepted, empty log) | 0.4 | 0.05 | 0 |
| **total** | **398** | **2.05** | ok |

Week 15 against F's stored Week 15 (91 graded RB rows):

| Series | Max abs diff | Share equal to 1e-6 |
|---|---|---|
| L2, M1, L3, A4, H5 (every fitted member) | 0 | 100% |
| R3m | 1.2e-11 | 100% |
| champ | 0.483 | 3.3% |
| E3, E6, R3 (built on champ) | 0.328, 0.161, 0.289 | 3.3% |
| all ten series | 0.483 | 61.3% |
| **the served number** (`guard_served`, the guard's quantity) | **0.347 (mean 0.051)** | 3.3% |

Week 15 MAE of the served number: F 3.749, the arm 3.742. **Read:** the arm refits every member exactly as F's rebuild
did. The only difference is the champion series: F's rebuild kept the published file's champion numbers (its week
entry says `"kept": ["R3m", "champ"]`), while `extend` writes the export's own champion. The weekly on arm is extended
by `extend` too, so both arms use the same source from the first weekly run on; the one-off off file should be built
the way the on arm's rebuilt file is (same tool, same `kept`), so that the two arms differ only by the change.
H1 is in F's rebuild and not in `extend`'s output (not in today's recipe); it does not enter the served number.

## Minutes

Local seconds per run (one graded week), measured where the one-week run measured them, else from the named source:

| Sub-step | Local s | Source |
|---|---|---|
| packs (`guard_rows.apply`, six seasons) | ~15 | estimate |
| tree, tag, verify | 1.5 | measured |
| fstore_seed | ~2 | estimate (about 100 MB copied once; then only new parts) |
| rows (2 s a week, 16 weeks at most) | ~32 | `season_guard.md` 3.3 |
| store (warm; legacy parts rebuild every week in both arms) | ~171 | `foundation_training_job.md` 4 |
| champ walk | ~60 | `season_guard.md` 3.3 ("under a minute") |
| matrices RB, WR, TE | ~173 | `foundation_training_job.md` 4 |
| extend RB, one week | 197 | measured |
| current RB | 200 | measured |
| guard_eval | ~12 | worker 1: about 2 s a season |
| **total** | **~864 (14.4 min)** | |

| | Per run | Per month (4.3 runs, Sept-Dec) | Plan total of 2,000 |
|---|---|---|---|
| Design estimate (`season_guard.md` 3.3) | ~10 | ~45 | ~1,700 |
| **This build, runner ratio 1.25-1.65** | **18-24** | **77-102** | **1,727-1,752** |

- The runner ratio is `foundation_training_job.md` 4's (warm 9.8 min local against 15-20 on a runner, cold 24 against
  30-40, setup taken out); the guard adds no setup (same job). January-August: 0.
- **About twice the design estimate**, for two measured reasons: `extend` and `current` each take about 200 s, most of
  it the drift guards' computation (118 s of the 193 s fit), and the matrix step must build three positions (H5).
  Still within the 2,000 minutes, with about 250 to spare.
- **Cold:** an evicted training cache leaves the arm's store cold too (about +10 minutes local). Job timeout 90
  minutes: warm on-arm 15-20 + guard 18-24 is 33-44; cold about 60-70.
- **Cheaper later (not done):** `current` could reuse `extend`'s fit of the same week when the export as of W + 1 and
  the walk-forward fit as of W share the inputs (they do not today: different weeks); the off arm's store could keep
  its own legacy parts between runs in the Actions cache (the path list change costs one cold run).

## One-off files for blend-train

**Owner's OK each time; never done by an agent.** Made once, after the RB rebuild at version 20
(`season_guard.md` 4.3) and its merge, from a checkout with the rebuild's files; then copied under a checkout of
`origin/blend-train` (`<bt>`) and pushed with the on arm's files (4.4). Until they exist every guard command is a no-op.

| File on blend-train | Made by |
|---|---|
| `guard/rb_share_split/rows_delta_2020.json.gz` .. `_2025.json.gz` | `python3 scripts/dev/guard_rows.py delta <packs before the RB split, i.e. data/training of the commit before rb-split-on> <the rebuilt on packs, data/training after rb-split-on> <bt>/guard/rb_share_split RB --first 2020 --last 2025`, then `guard_rows.py check <off packs> <on packs> <bt>/guard/rb_share_split` (must say equal every season) |
| `guard/rb_share_split/wf/RB.json.gz` | the off arm's walk-forward file through the latest graded week: the RB rebuild's off arm (4.3's tools: `arm.sh make <off> WR,TE 1`, `arm.sh store <off>`, `arm.sh wf <off> RB`), at version 20, then tagged: `python3 -c "import sys; sys.path[:0]=['scripts','scripts/dev']; import train_weekly as T; T.guard_tag_files(T.Path('<off arm>/.cache/guard/rb_share_split'), 'rb_share_split')"` on a `<gd>` holding it as `wf/RB.json.gz` (or copy to `.cache/guard/rb_share_split/wf/` and tag there). It must be built by the same tool and with the same `kept` series as the rebuilt on file (diagnostic above) |
| `guard/rb_share_split/bakeoff/champ.json.gz` | the off arm's `.cache/bakeoff/champ.json.gz` (`arm.sh store <off>`: `setup_champ.py` on the off rows) |
| `guard/rb_share_split/fstore/bm_2020.jsonl.gz` .. `bm_<S>.jsonl.gz` | the off arm's `.cache/fstore/bm_*.jsonl.gz` (written by the same champion walk) |
| `guard/rb_share_split/models/blend_RB/*` | optional (the first run writes it): `train_blend.py current <S> <W+1> RB --root .cache/blend/mat` in the off arm (writes its data/models/blend_RB), then `guard_tag_files` |
| `guard/season_guard_state.json` | none: the first `guard_eval` writes it |

Then `python3 scripts/dev/train_weekly.py restore-store <bt>` on a local checkout must report the guard files, and
`guard_ready(.cache/guard)` must be True. The next Tuesday run does the rest.

## Integration steps (chief of staff)

0. **Gate (review finding B1, not fixable on this branch):** `tests.test_guard_arm` is in no CI list today.
   `.github/workflows/board.yml` (owned by the other branch) must add `tests.test_guard_arm` to its offline list
   beside `tests.test_train_workflow`; it runs with numpy hidden in under 2 seconds. Until then the guard's rules are
   tested only by hand.

1. **Evaluator:** replace `guard_evaluate`'s fallback with `season_guard.evaluate` (branch `claude/season-guard-build`):
   delete `_guard_evaluate_fallback`, and make a result of the wrong shape an error (today it silently falls back).
2. **`data/season_guard.json`:** job 1's entry for `rb_share_split` (`pos`, `switch`, `rule`, `remembers`); then delete
   `GUARD_DEFAULT` (`guard_change` reads the file when it exists; the default is marked for removal).
3. **Board side (jobs 1 and 4, not here):** `board.yml` adds `guard` to its `git archive` of `blend-train`, the overlay
   check and `.cache/season_guard.json`; `blend_model.input_tag`/`wf_input_problem` learn `guard_off` (job 3) so a build
   after a fire refuses the wrong arm; the ledger's `guard_off` per RB entry.
4. **`FIELDS_VERSION` 20 on rb-split-on** changes the input tag of both arms: the off file must be rebuilt at 20 (the
   one-off files above come after the version-20 rebuild, never before).
5. **Season rollover:** a finished season needs its rows delta before the next season's first run (the delta of the
   season just ended: `guard_rows.py delta` on its off and on packs, `--first S --last S`); `guard_packs` refuses
   without it, and the guard step then records the failure and keeps last season's files.

## Limits

- **Watch and tell only.** Nothing here changes what a build serves: the state file reports, and no build reads it
  to pick an arm in this job.
- **The first six graded weeks of a season are unprotected:** no fire is possible before the 6th graded week
  (`GUARD_MIN_WEEKS`), and no z at all under `stats.MIN_CLUSTERS` team-games.
- **False alarms:** a harmless change still trips in about 1 season in 13 (`season_guard.md` 3.6). The seed placebo
  here came within 0.01 of the cut in 2024 (z -1.99) on a tree-seed difference alone.
- **Built, not run end to end.** The one-week run covered `tree`, `extend`, `current`, `tag`, `verify` on F's files;
  `packs`, `fstore_seed`, `rows`, `store`, `champ` and `matrix` ran only in tests (fixtures) and need the one-off files
  to run for real. Their first real run is the first Tuesday after the push; a failure there is recorded and harmless
  (exports commit, guard files kept).
- **`rows` needs the network as the board's rows do** (`matrix.cached_rows` through `Fetcher`): a missing source
  fails the guard step, not the job.
- **The fence is Python-level.** Writes from C code (LightGBM's own file writer, numpy's C paths) bypass it; none of
  the arm's outputs are written that way today, and `guard_assert_outputs` checks every declared output path.
- **Minutes are about twice the design estimate** (Minutes); still within the plan.
- **The champion series source** (diagnostic): the one-off off file must match the on file's construction, or the
  first weeks' paired difference carries a construction difference as well as the change.
- **One guarded change.** Each further change costs the same minutes again; a switch kind other than
  `share_split_pos` needs its own reader in `guard_sub` (refused today).

## Review (independent, 25 Dec 2026)

**Verdict: ready for the chief of staff to integrate,** with integration step 0 (the CI list) done on the branch that
owns `board.yml`. Nothing here adopts; no switch, export or served number changed; nothing was pushed.

### Re-run and reproduced

- **Registry:** one primary (`eval_parity_FG`), registered 11:30:14 UTC (13:30 SAST) in 18256fd2, its result recorded
  11:38:58 UTC in 3881861c; all four diagnostics have a result; no adoption claim rests on a diagnostic.
- **Primary re-run** (`arm_parity.py score`, a fresh scratch folder, arms read only under `splitrebuild/res`): PASS
  again, every number of the tables above to the printed digit. Largest z gap 4.4e-16 (bar 1e-6), the same row
  counts, no fire in any season in either reading.

  | | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2021-26 |
  |---|---|---|---|---|---|---|---|
  | MAE off / on | 4.7621 / 4.7631 | 4.3245 / 4.3263 | 4.1142 / 4.1148 | 4.3472 / 4.3478 | 4.6625 / 4.6627 | 4.4823 / 4.4798 | 4.4472 / 4.4476 |
  | z (negative = on misses by more) | -0.60 | -1.16 | -0.36 | -0.43 | -0.14 | +1.95 | -0.65 |
  | Pick-right on close pairs, off / on % | 53.24 / 52.86 | 53.01 / 52.70 | 50.54 / 50.83 | 52.67 / 53.43 | 52.58 / 52.46 | 51.40 / 51.47 | 52.28 / 52.33 |

  The report-table diagnostic (number gap 0, no fire decision differs) and the controls (off against itself exactly
  0, placebo never fires, lowest z -1.99 in 2024, four broken pairings refused) reproduce too.
- **Hand check** (my own case, numpy hidden): seven weeks, two games a week, two RBs a game, the on arm missing by 1
  point in one game and 3 in the other. By hand the points are -8 a week and z = -2 sqrt(2n - 1) after n weeks;
  `guard_eval` gives -48 points and z -6.0000 at the 6th graded week and fires there, not at the 5th. No z with two or
  three clusters. Arms swapped: z +7.21, stays on. An untagged off file is refused and the output folder is not
  created.
- **Tests:** `tests.test_guard_arm` and `tests.test_train_workflow`, numpy hidden: 91 run, 2 skipped, OK (84 before
  the review's 7).
- **Full offline gate, once** (`scripts/dev/gate.py --no-numpy`, before the fixes): 164 modules, 4,050 tests, OK, 89
  skipped, 452 s. After the fixes the two touched suites again through the gate tool: 91, OK.
- **Don't-touch list:** the branch changes seven files (the workflow, the registry file, this report,
  `guard_rows.py`, `arm_parity.py`, `train_weekly.py`, `test_guard_arm.py`); none of `model.py`, `own_model.py`,
  `blend_*.py`, `splitr4/*`, `season_guard.py`, `grade_ledger.py`, `wrap.py`, `index.html`, `board.yml`, `CLAUDE.md`,
  `BACKLOG.md`. No scratch, cache or large data committed.

### Mutation pass (hand mutations, numpy hidden, on a copy of the tree)

18 run. Caught at once: the paired sign flipped, min weeks 5, the fire one week late, the fire not kept, another
season's state kept, an on file with the off tag accepted, the read fence off, the workflow's file condition dropped,
`continue-on-error` dropped, `through_week` ignored, this week's rows in the median shift (a point-in-time leak),
guard files saved without an ok. **Survived, now caught by a new test each:** the z computed without team-game
clusters; a different team-game in the two arms not refused; the rows child not removing RB from
`model.SHARE_SPLIT_POS` (the off arm would equal the on arm and the guard could never fire); the `guard` command
running after a run that was not ok. One equivalent mutant (the delta check in `guard_packs`: `guard_rows.apply`
refuses the same case).

### Findings

Blocking, fixed here (each with a test):

- **B2. The guard step had no time limit** (`.github/workflows/train_blend.yml:192`). `continue-on-error` covers a
  failure, not the job's 90-minute limit: a slow or hung guard would cancel the job before the commit and the
  exports would be lost for the week. Now `timeout-minutes: 40` on the step (cold on arm 30-40 + 40 fits in 90).
  Test: `test_guard_step_has_its_own_time_limit_inside_the_jobs`.
- **B3. A half-written run report could stop the exports' commit** (`scripts/dev/train_weekly.py`, `guard_run` and
  `save_guard`, about lines 1481 and 1548). `guard_run` rewrote the report in place and `save_guard` parsed it
  without a guard, so a guard stopped mid-write would make `save-store` raise. The report is now written
  atomically and an unreadable report saves no guard files without raising. Tests:
  `test_guard_run_writes_the_report_atomically`, `test_an_unreadable_report_saves_no_guard_files_and_does_not_raise`.
- **Tests added for the four survivors above** (`TestReviewClusters`, `TestReviewArm` in `tests/test_guard_arm.py`).

Blocking for integration, not fixable on this branch:

- **B1. `tests.test_guard_arm` runs in no CI job** (integration step 0).

Not blocking:

- N1. `guard_evaluate` (`train_weekly.py:1011`) falls back silently when `season_guard.evaluate` returns another
  shape (integration step 1 makes it an error).
- N2. `guard_eval` writes the pairs file, then the state file (`train_weekly.py:1075-1076`): each is atomic, the two
  together are not. The state carries `pairs_sha256`, so a reader can tell; a failed run saves neither to the branch.
- N3. The state's `arms.*.file` are the runner's absolute paths (`train_weekly.py:1068`), and `written` changes every
  run, so the state file differs on every commit. Harmless; branch-relative paths would be cleaner.
- N4. The write fence refuses a write under a linked cache subfolder (`inside`, `train_weekly.py:1179`):
  `.cache/fs_role`, `.cache/fs_scheme`, `.cache/pbp_raw` are linked whole, not skipped (`GUARD_TREE_SKIP`, line
  1100). Their caches are keyed by the source files, which the on arm's store step has just refreshed, so the off
  arm should only read them; if it ever writes there the store sub-step fails (recorded, harmless, but the guard
  does not run that week). The first real Tuesday run settles it.
- N5. Six sub-steps (`packs`, `fstore_seed`, `rows`, `store`, `champ`, `matrix`) have run only on fixtures (Limits).
  Review added the unit test of the rows child's in-memory switch; a real run still needs the one-off files.
- N6. `GUARD_DEFAULT` (`train_weekly.py:1094`) stands in for `data/season_guard.json` (integration step 2).
- N7. Minutes: only `tree`, `extend`, `current`, `tag`, `verify` were measured (398 s local); the other 466 s and the
  runner ratio are estimates, and no runner has timed any of it. With the ratio used (1.25-1.65) the plan total is
  1,727-1,752 of 2,000; at the warm runner figure of `foundation_training_job.md` taken whole (up to 2.0, setup
  included) it would be up to 29 minutes a run, about 124 a month, about 1,775. Either way inside 2,000, and about
  twice the design's 45 a month.
- N8. The registered pooled z here (-0.65, all rows) and section 2.1's (-0.46, season-equal) are two poolings of the
  same rows; both are stated above.

### No-op and isolation, as read

- Without guard files: `run` logs one line and returns the same exit code and report; `restore-store` and
  `save-store` return the same `STORES` files (the guard lists are separate and skip silently); the workflow step
  prints "nothing to do". Train passes `--guard off`, so the guard runs once, in its own step.
- The commit step is unchanged: only after success, only from `main`, only to `blend-train`. `git add -A` there now
  also adds `guard/`, which is intended: `save-store` copies guard files only when the run report says the guard was
  ok, so a failed, skipped or timed-out guard leaves last week's guard files on the branch.
- Every arm write is checked to be under `.cache/guard/<id>/`; the child's fences refuse other writes and any read of
  the on arm's rows, walk-forward files, matrices, champion numbers, packs and exports; the change is applied in
  memory in the rows child only. Each off number for week W comes from an export fitted through week W - 1 (`extend`
  and `pin_last_week`, as the on arm), and the median shift reads earlier weeks only (a mutation that leaks the
  current week fails two tests).

