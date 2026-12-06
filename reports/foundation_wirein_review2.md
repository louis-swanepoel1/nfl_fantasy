# Phase 5 job 2: second review (commits d462941..d6a8d3a)

Independent review of the eight fixes to the blend wire-in (`scripts/blend_live.py`, `scripts/model.py`,
`scripts/display.py`, `scripts/grade_ledger.py`, `scripts/blend_model.py`, `scripts/train_blend.py`). Reviewed
6 Dec 2026. No production file was changed.

**Verdict: ready for job 3.** Nothing here is a blocker while `data/blend_switch.json` stays off. Fix the two
should-fix items before the switch is turned on (S1 and S2 are small), and give job 3's brief the notes for
job 3 (N1 and N2).

## What was run, and what was only read

Run:
- `.cache/venv/bin/python -m unittest tests.test_blend_live tests.test_blend_model`: **119 tests, OK** (6 s).
- `python3 scripts/dev/gate.py --no-numpy`: **63 modules, 1,812 tests, OK, 34 skipped** (172 s; network blocked,
  numpy hidden).
- Mutations, each in a scratch copy of the tree and then thrown away:

  | Mutation | Result |
  |---|---|
  | input guard ignores null jumps | 2 tests fail |
  | output guard always passes | 2 tests fail |
  | fast state accepted from another full build | 1 test fails |
  | fast state accepted from another facts loader | 1 test fails |
  | `MAX_MISSED_FITS` refusal removed | 1 test fails |
  | fast state's own week/version check removed | 0 tests fail; the copy's week and build-id checks make it redundant (note N4) |
  | fast state's own over-30-hours flag removed | 0 tests fail; redundant with the copy's `saved_at` (the same build id) |

- Corruption experiment on real 2026 Week 13 rows, read from the saved state `.cache/blend_facts_2026_13.pkl`:
  - Clean rows pass both guards for RB, WR and TE.
  - For the most influential columns, scaled ×10, scaled ÷100 or set null, the guards respond as shown under S1.
  - Caveat: the stand-in for own_model was the export's champion member.
- `train_blend.py guards 2026 13 RB WR TE --root .cache/blend/mat` in a scratch copy reproduces the committed
  `export.json` files **byte for byte**, so it is deterministic.

Read only:
- The fast-build point-in-time logic.
- That the switch-off board is byte-identical: no build was run; this rests on the diff and
  `test_switch_off_board_identical_to_no_blend_step`.
- That `fit` writes the same guards: it calls the same `guards(I, s, w, columns)`.
- The grader's `blend_vs_own`.
- The memory figures: taken from the report, not re-measured.

## Should fix (before the switch goes on)

**S1. A units change in one important column gets past both guards when it shrinks numbers**
(`blend_live.py:344-369`, `:372-386`).
- The input guard needs 25 columns out of range at once (`GUARD_OUT_COLS`). Scaling any single column never trips
  it: at most 2 columns go out of range. A column that goes null does trip it, through the null-share rule.
- The output guard is mean ± 4 SD of the weekly blend − own difference:
  - RB band: mean diff −1.15 to +0.89, mean absolute diff up to 2.03.
  - TE band: −0.76 to +0.41.
- Measured on Week 13:

  | Corruption | Change in the blend | Caught? |
  |---|---|---|
  | ×10 on any top column | 1.3 to 27 points | Yes, by the output guard |
  | RB `snap4` ÷100 | 0.86 points a player | No |
  | RB `om_shr` ÷100 | 0.67 | No |
  | RB `recent` ÷100 | 0.60 | No |
  | RB `om_b_kal` ÷100 | 0.54 | No |
  | TE `snap_x_imp` ÷100 | 0.32 | No |
  | TE `om_lead` ÷100 | 0.18 | No |
  | WR, any single top column | at most 0.5 | No (the WR blend is insensitive to any one column) |

  A silent 0.5 to 0.9 point bias on every RB is several percent of the error, and the project adopts changes on
  0.5%.
- `om_xpts_imp_cq` (`LIVE_DIFFERENT`) is RB's single most influential column, and the input guard never reads it.
- Rank-key mismatches are handled separately: `add_ranks` coverage sends rows to the rank-free recipe with a page
  line (tested).
- **Fix:** add a per-column rule for each export's top-k columns, ranked by influence. Measure influence with the
  same ×10 scan offline in `train_blend.guards` and store the list in the export. The rule trips when one of them
  is out of range, or when its live mean is more than 6 weekly SDs from the profile mean (`mu`, `sd` are already
  stored). Exempt `LIVE_DIFFERENT` columns from the range test but still check them for scale (mean ratio). Test
  it with a ÷100 on one top column.

**S2. A full build loads the facts before it checks that any export is usable** (`blend_live.py:685-691`).
- `_full` builds the rows (about 95 s and +2.2 GB) and saves the 311 MB pickle. Only then does it call
  `load_models`.
- If every export is refused (three fits missed, another season, a champion-version change), each full build pays
  that cost for nothing. This will happen every Week 1 until a new season's export exists, and whenever the
  training workflow stops.
- **Fix:** run `load_models(on, season, wk)` without `row_cols` first. Skip `facts_rows` and the pickle when it
  returns no models. Keep the column check after the rows.

## Notes

**N1. Job 3: the `guards` command needs `--root`** (`train_blend.py:765-777`).
- Run without `--root .cache/blend/mat`, it reads the stale `.cache/bakeoff` matrices (no Week 12). It then writes
  a different profile (8 weeks ending Week 11) and band (95 weeks) into `data/models` with no error.
- `fit` refuses a walk-forward gap; `add_guards` does not.
- Fix: have `add_guards` refuse when the matrix has no graded rows for week w − 1, as `fit` does. In the workflow,
  always pass `--root`.

**N2. Job 3: the Actions cache.**
- Each run saves the whole `.cache` under a new key (`data-<run_id>`), and each copy now holds a 311 MB pickle.
- Restore takes the newest entry, so correctness holds. A fast build after a full build of the same week finds the
  matching copy and pickle. An older week, older full build, other loader or changed registry is refused
  (`load_fast_state` and `fs_live.fast_rows`' registry-hash check). An export changed since the full build
  (`copy_changed`) falls back with a page line.
- Size against the 10 GB limit: measure the saved cache entry in job 3. Consider giving the pickle its own cache
  key, saved only by full builds.
- `pickle.load` reads only `<cache_dir>/blend_facts_<season>_<week>.pkl`, from our own Fetcher cache. Pull-request
  caches cannot reach `main`'s scope. Acceptable.

**N3. Fast builds are point-in-time and match the full path on kicked-off games.**
- Facts come from the pickle, so they are never newer than the full build.
- Statuses come from `matrix.without_statuses(sleeper_players, locked_teams)`, which drops Sleeper's status for
  games that have kicked off. The full path does the same (`blend_live.py:684` and `:721`). The champion is
  `_champs(mv, pv, …)` in both.
- One residual difference: for a game already kicked off, the fast build's nflverse report is the one in the
  pickle. If the final report came out after the last full build, the fast build uses the earlier report. Builds
  run at 04:10 daily, so in practice the full build before Sunday already has Friday's report.

**N4. Two checks in `load_fast_state` are redundant** (week/version at `:266`, and the age flag at `:724`).
- Removing either fails no test, because the copy's checks cover them.
- Harmless. Either add a test for `FAST_STATE_VERSION` or drop the duplicate.

**N5. The switch-off board is unchanged** (reasoning over the diff).
- `BL.apply` returns the same objects when every position is off.
- `with_without`: `shift()` is 0 without a `recipe`, so `shifted` returns `v["healthy"]` or `v["value"]` exactly.
  Before, it returned that value × 1.0; the two agree for the rounded floats `matrix.live` gives.
- The only intended change is that `display._strip` drops `change` under `wrap.challengers`. `index.html` reads
  `x.challenger` there, never `change` (the `e.change` it does read is under `w.experiments`).
- The grader is not on the board.

**N6. Other points checked:**
- Shift: `with_without` uses blend − own, floored at 0, and the expected number is that × the entry's chance of
  playing. `own` is own_model's healthy number (`matrix.py:1327`), so the two are on the same scale.
- Grader: blend rows are out of the `own_model (fit)` buckets. `blend_vs_own` compares `own_pts` (own_model's
  healthy number, `model.py:1425`) with the blend's `healthy_pts` on played rows, using
  `stats.paired_diff` clustered by team-game.
- Stale exports (`blend_model.py:181-187`) count weeks within one season; another season is refused first. Byes
  don't affect the count. A Week 1 build needs an export "as of (S, 1)", so job 3 should schedule a preseason fit
  (see S2).
- Page lines are plain words. A test scans more than 20 distinct warnings for jargon.
- A failure is cached on the shared `Ctx`, so other teams don't re-run it (tested).
- No player-specific code. No numpy on the live path; `blend_live` imports only the standard library, `fs_*` and
  `blend_model`.

**N7. Memory.**
- The 4.44 GB full-build peak is the facts load (about 3 GB, `fs_build.load`) on top of the board's 2.2 GB, while
  `facts_rows` holds the facts, `res` and next week's rows together. The pickle dump adds its memo on top.
- 4.5 GB is a self-set budget. GitHub's standard runner has 7 GB (private repository) or 16 GB (public), so there
  are 2.5 GB or more of real headroom.
- The memory guard (3.5 GB free before loading) degrades softly. Not a real risk now. A peak that drifts past
  5 GB is worth a look, because the other teams' boards run in the same process after it.
