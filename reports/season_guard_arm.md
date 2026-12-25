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
