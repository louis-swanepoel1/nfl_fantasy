# Review: Phase 5 job 3 (CI wiring, weekly training job), 6 Dec 2026

Scope: bdbcf0c, cd967de..50dc498 (`board.yml`, `train_blend.yml`, `scripts/dev/train_weekly.py`, `requirements-train.txt`,
`tests/test_train_workflow.py`, `reports/foundation_training_job.md`). I only read production code. Experiments ran on a
`git archive` copy in the scratch directory.

**Verdict:** it is safe to merge to main with the switch off. Nothing here can break the owner's build or deploy. The
only thing that slows it is the gate's extra **+83 s a build job (~+150 min a month)**. Fix that, and seed (or guard)
the training branch, before merging. Fix the rank feed before the 15 Dec run. Fix the overlay and the cache plan before
switch-on.

## Blockers
None.

## Should fix before merge
**M1. The gate costs ~150 Actions minutes a month for suites that don't protect the board while the switch is off.**
`board.yml:120-122`.
- Timed with numpy hidden on the archive copy: the 13 modules take 69 s here. Of that, `test_fs_team` takes 38 s, and
  one test in it (`TestPointInTime.test_t1_t2_synthetic_league`) takes 25.6 s. The six slow suites (`fs_team`,
  `fs_avail`, `fs_player`, `fs_scheme`, `fs_cross`, `fs_role`) take 57 s together.
- The report's ~26 gated build jobs a week × 83 s gives ~150 min a month. That figure is right.
- These suites test training code. The board reaches them only through `blend_live` with the switch on. Code changes
  only arrive on a pull request or a push, and the numpy job already runs on both.
- Recommended change (not applied):
  - `board.yml` env: take the six slow suites out of `OFFLINE_TESTS`. Put them in a second folded block, for example
    `TRAIN_TESTS: >-` with a comment that they run on pull requests and pushes only, in the numpy job.
  - `board.yml` numpy job: `loadTestsFromNames((os.environ["OFFLINE_TESTS"] + " " + os.environ["TRAIN_TESTS"]).split())`.
  - `tests/test_ci_gate.py::test_offline_list_is_written_once_and_every_test_module_runs`: parse both blocks, require
    no overlap and that every module exists, and require that the numpy job reads both names. Keep `test_blend_live`,
    `test_blend_model` and `test_train_workflow` in `OFFLINE_TESTS` (they take 7 s and guard the switch step and
    `blend_live.apply`'s early return).
  - `scripts/dev/gate.py::gate_list`: read `TRAIN_TESTS` too, so the local gate still runs everything.
  - `tests/test_train_workflow.py::test_every_offline_module_exists...`: accept either list.
- Saves ~57 s a job (~105 min a month), which brings the total to ~1,650-1,670.
- A further option, for the owner to decide: skip the whole offline gate on scheduled builds when the same commit has
  already passed it (a small cache marker keyed on `github.sha`). That saves ~4 min × ~100 builds a month. It is only
  sound if no offline test depends on the clock.

**M2. Before the branch is seeded, a scheduled run burns ~40 minutes and fails.** `train_blend.yml:104-117`,
`train_weekly.py:300-302, 379`.
- When `blend-train` is missing, the job creates an empty orphan worktree, and `restore-store` copies nothing without
  an error.
- `up_to_date` short-circuits on the export check (main's export is as of W13; W14 is wanted after Tuesday). So
  refresh, store, labels and matrices all run (cold: about 25-35 min on a runner) before `extend` reaches
  `todo_weeks` and exits ("has no 2026 week").
- There are no side effects: no push, no cache save. But it wastes minutes and sends a failure email.
- Fix:
  - At "Check out the training branch", `exit 1` with "seed blend-train first (report §7)" instead of creating an
    orphan. That path can never commit anyway: without a walk-forward store the run fails, and a fresh orphan's push
    would be non-fast-forward.
  - In `run()`, call `todo_weeks` for every position before the first step.
  - Or simply seed `blend-train` before merging: the branch doesn't depend on main.

## Should fix before switch-on (rank feed: before the 15 Dec run)
**S1. From Week 14 on, the rank member gets no new training rows, and the walk-forward file keeps the gap.**
`scripts/dev/bakeoff/ranks/feats.py:78-88`, `train_blend.py:160-163`.
- Training ranks come only from `ecr_hist.json.gz`, whose last weekly scrape is 2026-11-27 (checked). The weekly
  rank expires after 10 days (`ecr_hist.MAX_AGE`), so Week 13 games (Dec 3-7) are still ranked and Week 14 games
  (Dec 10-14) are not.
- `Inputs.ranked()` sends unranked rows to the rank-free series. So R3, the rank member, **doesn't degrade on
  mislabelled rows. It stops updating**, while live scoring uses fresh ranks through `ecr_hist.provider`, which reads
  the ledger.
- `extend` only appends. The 15 Dec run extends W14 with no ranked rows, and that gap stays in `wf/RB` and `wf/TE`
  unless each week is re-extended by hand with `--force`. This harms TE, whose recipe is the rank blend, and RB this
  week.
- Smallest correct fix: give training the same ranks the live build serves.
  - `scripts/ecr_hist.py`: move the ledger loop out of `provider()` (lines 313-329) into a shared
    `add_ledger(e, ledger_dir, id_map)` (one method per quantity).
  - `feats.source()`: call it with Sleeper ids mapped to gsis ids from `db_playerids.csv` (`sleeper_id` → `gsis_id`),
    keeping `first_seen` dating, which is point-in-time-sound.
  - `train_blend.yml`: fetch the `ledger` branch read-only (`git fetch origin ledger` plus a worktree) and set
    `LEDGER_DIR`.
- A weekly `ecr_hist.py pack` is the wrong fix. It needs the DynastyProcess archive and a clone of its git history
  every week, and it commits a data file to main, and every push to main redeploys and rebuilds every team's board.

**S2. The overlay trusts the branch's `export.json` week alone.** `train_weekly.py:463-483`.
- Verified on the copy: I gave the branch RB export week 14 and corrupted one member file. `overlay` replaced main's
  good export (`blend_RB: branch (2026, 14)`), and `blend_model.load` then refused it (sha256 mismatch).
- The build doesn't fail: the loader catches the error, and `continue-on-error` is set. But the position falls back to
  own_model with a page line, not to main's export.
- The same happens with a branch export dated after the build's week, for example a `--week` or `--replay` build: it
  is refused as in sample.
- What the overlay fetches is JSON data from the same repository, and the code that runs it comes from main's
  checkout. Nothing from the branch is executed. (`git archive | tar` would follow a symlink planted on the branch, but
  that needs write access to the repository.)
- Fix: before the swap, `BM.load(tmp, build=None, expect={"pos": p, "champion_version": "current"})` must succeed,
  else keep main's export and log why. When the board's week is known, pass it so an in-sample export is also skipped.

**S3. Cache plan with the blend on.** `board.yml:312-316`.
- The arithmetic holds and is slightly low: board entries of 450-500 MB × ~25 a week (11-12.5 GB), plus pickles
  46 MB × 19, plus 343 MB of training cache, comes to **12.5-13.7 GB a week** against 10 GB.
- With the switch off: 230 MB × 25 plus 343 MB is about 6.1 GB, which is fine.
- Fix:
  - Move the facts' sources the blend adds (~+220 MB compressed) out of `.cache` into their own entry, keyed by date
    and saved only when that day's key is absent (`lookup-only: true` restore first), like the pickle.
  - Skip the data-cache save on fast builds (`if: env.FAST_BUILD != '1'`). Their cache changes are rebuilt by the next
    build: the wrap and next week's values are already read from the cache there.
  - Together these keep a week under ~7 GB and stop every build downloading 500 MB.

**S4. `verify` is weaker than the live loader.** `train_weekly.py:343-353`.
- It passes `expect={"pos": p}`. Live passes `champion_version: "current"` (`blend_live.py:466`).
- Mirror the live check so an export the board would refuse is never committed.

**S5. Seven scheme columns still drift on every cold run.**
- `o_man_est`, `o_sh1_est`, `o_man_best`, `x_cov_edge`, `x_cov_edge_share`, `x_cov_edge_tps` and `x_q_cov` are in all
  three exports' column lists (checked).
- `fs_scheme` invalidates its history cache by the play-by-play file's size and mtime (`fs_facts_scheme.py:444`).
  2019's defensive rates are computed in memory every time (`fs_facts_game.py:27`).
- Cheap fix: the finished seasons' `fs_scheme/scheme_*.json.gz` are 2.2 MB in all. Store them on the branch
  (`STORES` in `train_weekly.py`) and make `fs_facts_scheme` read a finished season's cache without the source key.
  Freeze a 2019 aggregate too.
- Low urgency: this costs determinism, not correctness.

## Notes
- **board.yml, line by line (switch off):**
  - The new steps cost about 1-2 s. The switch step is a one-line Python read. The move-out step does nothing.
    Restore, overlay and pickle steps are skipped.
  - Cache behaviour is unchanged:
    - `actions/cache@v4` saved only on job success (`post-if: success()`). The new save steps have the default
      `success()` and run last, after the Pages upload, as the post step did.
    - Same key, same prefix and same path (so the same cache version).
    - Pull-request entries stay in the pull request's scope.
    - A run the gate stops skips the build job in both versions. A cancelled or failed build saves nothing in both.
    - Fast builds save the data cache as before.
  - One change: re-running a successful attempt now tries to save an existing key. The old action skipped that on an
    exact hit; the new one logs a warning and doesn't fail.
  - The pickle move-out runs after `build_board.py` (other teams' boards included) and after the ledger step, so no
    later step needs it.
  - Concurrency, permissions and the deploy and live-tests jobs are untouched.
  - Action tags match the repository's (`@v4` and `@v5`). Both files load in PyYAML.
  - `board.yml:181` treats any truthy value as on, while `blend_live.load_switch` needs `is True`. A string value
    would run the blend steps for no effect.
- **Season boundary** (`train_weekly.py:376`, `train_blend.py:234-240`):
  - Jan 2027 Tuesdays and Sept Tuesdays before 2027 Week 2 exit 0 ("nothing to fit"). Each still pays for setup, pip
    and ~570 MB of cache restores, and saves a 343 MB training entry.
  - From 2027 Week 2, every Tuesday runs ~30-40 min, then fails at `extend`: no 2027 walk-forward weeks, and
    `picks` is hard-wired to `RB_2026_final.npz`.
  - Also needed then: `calibrate.CURRENT` and `protocol.CURRENT`.
  - Add a preflight to `run()`: for the season, check walk-forward weeks or family picks exist, else stop at once.
  - The W18 fit (the run after Week 17) serves no fantasy week: playoffs end in Week 17. Consider capping at the
    league's last week minus one and dropping month 1 from the cron.
- **No retry when nflverse is late:** `check_inputs` exits ("re-run later"), and the next run is a week away. A
  Wednesday catch-up cron would cover it. It is nearly free once the up-to-date check runs before pip and the
  caches.
- **Commit and failure paths are sound:**
  - `run` exits non-zero on any step failure, and commit and cache save need `success()` on main.
  - `save_store` checks everything before it copies.
  - A rejected push fails the job with nothing published.
  - Re-runs restore from the branch tip, so they are idempotent.
  - Missed weeks catch up in order. `--force` with several missing weeks re-extends only W.
  - The LAST_WEEK pin covers the only reader (`fsg/champ.py` through `Path.read_text`). `setup_champ.py` imports
    `calibrate` but is unused.
  - Pins match `.cache/venv` `pip freeze` exactly (8 packages, Python 3.13.18). Threads are 1 through the
    environment, and LightGBM has `num_threads: 1` and sklearn `n_jobs=1`.
  - A 90-minute timeout is ~2× the cold estimate.
- **Dependence on the board cache:** the training job needs `matrix_rows_2026_*`, which only exist in the board
  cache (16.7 MB raw for 12 weeks). Consider storing them on the branch too.
- **Numpy job:** +2 min per pull request or push for the training wheels. `setup-python`'s `cache: pip` would cut
  that.

## Tests (`tests/test_train_workflow.py`)
- Run here: `python3 -m unittest tests.test_train_workflow tests.test_ci_gate` gives **38 tests, OK** (27 + 11, no
  skips; PyYAML is installed here, so the agreement test ran).
- Mutations on copies:

| Mutation | Result |
|---|---|
| `root=MAT` removed from `T.current` | caught (1 failure, 1 error) |
| `root=MAT` removed from `T.extend` | caught (1 failure, 1 error) |
| pickle save made unconditional (no `if`) | caught |
| pickle `mv` replaced by `cp` | caught |
| plain `git push origin HEAD:main` added | caught |
| commit `if: always()` | caught |
| overlay switch gate removed | caught |
| **data-cache save `if: always()`** (a failed build's cache saved) | **not caught** |
| **`git -C ../blend-train push origin HEAD:main`** | **not caught** (regex wants `git push`) |
| **`permissions:` widened (actions, pages write)** | **not caught** |
| ref check weakened (`... \|\| true`) | not caught (substring check) |

- Suggested tests: the data-cache save has no `if` (or exactly `success()`); match any push with
  `git\b[^\n]*\bpush`; train permissions equal `{contents: write}`; compare `if` strings exactly.
- **The YAML-subset reader** accepts `name: Blend: switch` and an unclosed `${{`. GitHub rejects the first, and the
  second fails at run time. CI has no PyYAML, so the agreement test always skips there.
  - Cheapest fix: add `pyyaml` to the numpy job's pip install. Its skip reason doesn't name numpy, so the agreement
    test then runs on every pull request and push.
  - With that, the reader is adequate as a no-dependency smoke check.
