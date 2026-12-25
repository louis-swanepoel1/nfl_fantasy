# Season guard, job 2: the second RB arm's evaluation (guard_eval), the rows delta, and the parity primary

Owner, 25 Dec 2026: build the watch-and-tell season guard in full now. Design: `reports/season_guard.md` sections
3.1-3.6 and 3.9 (option A, the second arm in the Tuesday job). Registry:
`reports/registry/season_guard_arm_20261225.jsonl` (idea `season_guard_arm`, primary `eval_parity_FG`, committed
in 18256fd2 before any score). **Watch and tell: nothing in this job changes what a build serves**, and nothing
here is wired into the weekly job's STEPS or a workflow yet (job 2's second worker does that).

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
`actions_minutes` need `guard_arm` (worker 2) and are not run here.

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
