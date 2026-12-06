# Blend: CI wiring and the weekly training job (Phase 5 job 3, 6 Dec 2026)

Files: `.github/workflows/board.yml`, `.github/workflows/train_blend.yml`, `scripts/dev/train_weekly.py`,
`requirements-train.txt`, `tests/test_train_workflow.py`.

## 1. Offline suites
- `OFFLINE_TESTS` gains 13 modules: `test_blend_model`, `test_blend_live`, `test_features_store`, `test_fs_avail`,
  `test_fs_champ`, `test_fs_cross`, `test_fs_facts`, `test_fs_live`, `test_fs_player`, `test_fs_role`,
  `test_fs_scheme`, `test_fs_team`, `test_train_workflow`. Each passes with numpy hidden, the network blocked and no
  `.cache` (a `git archive` tree), as the deploy gate runs before the cache is restored.
- `scripts/dev/gate.py` reads the list from `board.yml`; it has no list of its own.
- **Cost:** +411 tests, **+83 s** a build job here (179 s → 258 s; `test_fs_team` alone 34 s). The gate runs in every
  build job (about 26 a week), so about **+150 Actions minutes a month**. To save about 120 of them, the slow
  feature-store suites (`fs_team`, `fs_avail`, `fs_player`, `fs_scheme`, `fs_cross`, `fs_role`; about 57 s) could
  run only in the numpy job on pull requests and pushes. That needs a second list and a small change to
  `tests/test_ci_gate.py`. It is not done here.
- **numpy job:** it now installs `numpy -r requirements-train.txt`. Without scipy, `test_blend_model`'s training tests
  skip with a reason that names numpy, and that skip fails the job. The job then runs 2,223 tests (OK; 4 skips, none
  for numpy), about +2 minutes per pull request or push.

## 2. Board caches (`board.yml`)
- The data cache uses explicit `actions/cache/restore` and `save` steps (same key `data-<run_id>`, prefix `data-`,
  saved at the end of successful runs, as the old post step did). The live tests still restore this run's entry.
- **Fast-build pickle** (`.cache/blend_facts_<s>_<ww>.pkl`, 311 MB raw, about 46 MB compressed):
  - At the end of every run it is moved out of `.cache`, so the data cache never carries it.
  - Full builds save it under its own key, `blend-facts-<s>-<ww>-<run_id>`.
  - Fast builds with the blend on restore the newest `blend-facts-` entry into `.cache` before the build.
  - A pickle that doesn't match the full build's member copy is refused by `blend_live`. The page then gets a line
    and the build takes the old path.
- `blend_live_*.json` and `next_values_*` stay in the data cache, as today.
- **Exports from the training branch:** while the switch is on, the board build fetches `blend-train` with depth 1. A
  position takes the branch's export when it is as of a later (season, week) than the checkout's `data/models`; a
  tie keeps main's (`train_weekly.py overlay`). The step is `continue-on-error`.
- **Switch off costs nothing:** every blend step is gated on `steps.blend.outputs.on` (a one-line read of
  `data/blend_switch.json`, about 1 s). With every position off, `blend_live.apply` returns before loading anything
  and writes no pickle, so the move-out step finds nothing and the pickle save is skipped. Checked in
  `test_train_workflow.Board` and by reading `blend_live.apply` (it returns at once when no position is on).
- **GitHub's limits:** 10 GB per repository. An entry unused for 7 days is removed. Over 10 GB, the least recently
  used entries are evicted first. Entries are immutable, so each run saves under a new key and restores by prefix.
  The Actions cache API is blocked from this session (403), so the sizes below are measured on local copies:

| Entry | Raw | Compressed (gzip -3) | New entries a week |
|---|---|---|---|
| Board data cache (board-like copy) | ~1.0 GB | ~230 MB | ~25 |
| Same, with the blend on (+ the facts' sources) | ~1.7 GB | ~450–500 MB (estimate) | ~25 |
| Fast-build pickle (blend on) | 311 MB | 46 MB | 19 (full builds) |
| Training cache (facts' sources + store) | 750 MB | 343 MB | 1 |

- With the blend on, new entries add up to about 12 GB a week, so the repository passes 10 GB within a week.
  - Old board entries go first; only the newest board entry is ever restored.
  - The training entry, touched once a week, will usually be gone by the next Tuesday (the 7-day rule alone makes
    that likely). **Plan on the cold path every week.**
  - That is why nothing the job cannot rebuild lives in a cache (section 3).

## 3. Weekly training (`train_blend.yml`)
- **Schedule:** Tuesday 13:17 UTC (15:17 SAST), September to January; plus `workflow_dispatch` with `season`, `week`
  (the last graded week) and `force`.
  - Why this time: Monday night's game ends about 04:00 UTC, nflverse publishes overnight, and the 04:10 build
    refreshes the board's cache. The run lands before Tuesday's 16:10 build and Wednesday's builds.
  - The job finds the graded week itself from a freshly downloaded `games.csv`. It stops at once ("up to date") when
    the exports are already as of W+1 and the walk-forward file covers W.
- **Settings:** Python 3.13 (the local venv's); `pip install -r requirements-train.txt` (pinned from `pip freeze`:
  numpy 2.5.5, scipy 1.18.1, scikit-learn 1.9.1, lightgbm 4.7.0, joblib, threadpoolctl, narwhals, cloudpickle;
  wheels checked for cp312 and cp313); one thread (`OMP_NUM_THREADS=1` and others); timeout 90 minutes; concurrency
  group `train-blend`.
- **Steps** (`scripts/dev/train_weekly.py run`; each step runs in its own process, timed, with peak RSS):
  1. `refresh` downloads again the current season's files the facts loader reads (nflverse stats, team stats, snaps,
     injuries, rosters, depth charts, PFR, xFP, play-by-play, FTN, participation, NGS, schedule, id map, QBR, play
     callers) and Sleeper's stat lines for weeks 1..W, each atomically.
     - A required file that fails fails the job and keeps the cached copy. A 404 for a file nflverse hasn't
       published is skipped.
     - Then it checks that `matrix_rows_<S>_<ww>.json` exists for weeks 2..W and that nflverse's stats reach week W.
  2. `store`: `features_store build 2020-S`, every group, one facts load; fresh parts are skipped.
  3. `labels`: season S, plus any past season whose label table is missing.
  4. `matrices` into `.cache/blend/mat`.
  5. `extend` for every week up to W that the walk-forward file lacks, in order (missed weeks catch up).
  6. `current S W+1`.
  7. `verify`: `blend_model.load` of each export as of (S, W+1).
  - Every train_blend call passes `root=.cache/blend/mat` (review N1). `guards` is never called.
- **`calibrate.LAST_WEEK`:** no hand edit. Each step process pins it to {S: W} in memory (`pin_last_week`: any read
  of `calibrate.py`'s text sees `LAST_WEEK = {S: W}`), and the champion's Config is checked after each step. No file
  changes. Tested in a fresh process.
- **Bot commits follow the ledger's pattern:** a side branch, `blend-train`, never main.
  - It holds `models/` (the exports) and the must-not-lose stores: `wf/*.json.gz`, `fstore/lb_*` and `bm_*`,
    `bakeoff/champ.json.gz`, `bakeoff/E3/RB_2026_final.npz`, `facts/defrates_pbp_<finished season>.json` and
    `last_run.json`.
  - First commit about 10 MB, then about 5 MB a week (the gzip walk-forward files don't delta), about 90 MB a season.
  - It commits only after `run` exits 0, verify included, and only on `refs/heads/main`. Other refs upload the
    exports as an artifact.
  - The run overlays the branch's newer exports before it starts, so a run never copies main's older exports over
    the branch's.
  - Why not commit to main: every push to main redeploys the board and rebuilds every team's board (about 15+
    minutes). The ledger already set this pattern.
- **Caches** are a speed-up only.
  - The training cache (the facts' sources and the store; the same path list restores and saves) is restored first.
  - The board's newest data cache is restored on top: it has this season's files and the `matrix_rows`, which only
    board builds write.
  - The branch's stores are copied in last.
- **Recovery:**
  - A bad or lost walk-forward file: `git checkout blend-train~1 -- wf/` (the branch keeps every week).
  - Without the branch: re-freeze from the bake-off units on the dev machine (`train_blend.py freeze --until 2026
    11` on `.cache/bakeoff`), then `extend` each week after (about 2 minutes a week for the three positions here).
  - Without the units too: re-run the bake-off's walk-forward and tuning for 2021–26 first (hours), since `extend`
    needs each season's frozen choices.

## 4. Timings (local, 4 cores; 2026, graded W12, exports as of W13, `--force`)

| Step | Warm: s | Warm: peak GB | Cold: s | Cold: peak GB |
|---|---|---|---|---|
| refresh (32 files, 159 MB) | 14 | 0.14 | 16 | 0.14 |
| store | 171 (one call; 13 parts written) | 2.75 | 770 (105 parts, history downloads included) | 2.91 |
| labels | 1 | 0.07 | 1 | 0.07 |
| matrices | 173 | 1.68 | 158 | 1.68 |
| extend | 116 | 1.97 | 244 | 1.97 |
| current | 114 | 1.98 | 265 | 1.97 |
| verify | 0.1 | 0.02 | 0.1 | 0.02 |
| **total** | **~590 (9.8 min)** | **2.76** | **~1,455 (24 min)** | **2.91** |

- **Warm** means a copy of the shared caches.
  - The documented two-call store (S, then legacy 2020..S-1) took 253 s; the single call takes 171 s.
  - The refit's member files are **byte-identical** to the committed W13 exports. `export.json` differs only in
    the input-guard profile (refreshed source data) and the two hashes.
- **Cold** means a board-like cache (995 MB): no store and no play-by-play, participation, FTN, NGS, QBR, play-caller
  or history depth/PFR/xFP files.
  - The cold extend and current were slower here (they also rebuild the rank columns), so treat 24 minutes as the
    bound.
- **Runner estimate:** warm 15–20 minutes, cold 30–40, including setup, the pip install (about 62 MB of wheels),
  cache restores and saves; the timeout of 90 minutes is about twice the cold estimate.
- **Not timed here:** a real runner's CPU, its downloads and cache transfers, and the board build's own cold facts
  download with the blend on (job 2's open risk, unchanged).

## 5. Actions minutes a month
- Training, September to January (about 4.3 runs a month): about 65 if warm, about 175 if cold. Plan on about 175.
- Board gate: +83 s a build job, about +150.
- Numpy job: about +2 minutes per pull request or push.
- Blend on: the pickle save is about 10–20 s per full build (about 25 a month); restoring on fast builds about 10 s.
- **Total:** today's 1,080 + 345 plus about 330–350 is about **1,760–1,780 of 2,000**. Moving the slow feature-store
  suites off the gate (section 1) would bring it to about 1,650.

## 6. Risks
- **nflverse republishes history.**
  - Every 2023 game's defensive-rate aggregate differs between the Dec 2 and Dec 6 play-by-play files. A cold store
    rebuild moved 91 history columns and every refit member.
  - Freezing the finished seasons' `defrates_pbp_*.json` on the branch brings that down to **7 columns**: the scheme
    estimates `o_man_est`, `o_sh1_est`, `o_man_best` and the formulas `x_cov_edge*` and `x_q_cov`. `fs_scheme`
    rebuilds its history cache when the play-by-play file changes, because the cache is keyed by the file's size and
    mtime.
  - The first Actions run is cold, so its exports will differ a little from the locally validated ones. Check them
    (checklist) before the switch goes on.
  - Freezing the scheme history too needs a change in `fs_facts_scheme.py`: a content key, or a frozen cache for
    finished seasons. It is not done here.
- **Weekly ranks stop at the history pack.**
  - Training rank columns come only from `data/training/ecr_hist.json.gz`, whose last weekly scrape is 2026-11-27.
    Weeks from 13 on train the rank member with no ranked rows for those weeks.
  - The live build reads current ranks.
  - Refreshing the pack (`ecr_hist.py pack`, a main-branch data file) weekly, or adding the ledger's scrapes to
    `feats.source()`, is the fix. It is not done here.
- **New season:** 2027 needs tuning units and RB family picks before its first fit (`train_blend.picks` raises; the
  job fails loudly, nothing is committed).
- **Determinism across machines:** proven only on the local venv. The first Actions run's `current` should be
  compared with a local refit of the same week.
- **matrix_rows come only from board builds.** If the board's cache is evicted and no board build ran since, `refresh`
  stops the job with the missing weeks named.

## 7. First run, after the merge
1. **Seed the branch** from a checkout of main that has the shared `.cache` (walk-forward through W12, exports as of
   W13):
   - `git worktree add --detach ../bt && cd ../bt && git checkout --orphan blend-train && git rm -rfq .`
   - `cd - && python3 scripts/dev/train_weekly.py save-store ../bt`
   - `cd ../bt && git add -A && git commit -m "Seed blend training stores" && git push origin blend-train`
2. **Dispatch** `train_blend.yml` with no inputs. It should say "up to date" in about 3 minutes; this checks the
   cache restores, the branch and the overlay.
3. **Dispatch again with `force: true`, week 12.** This is a real cold run. Read the artifact's
   `train_weekly.json` (step seconds, peak GB) against section 4, and diff its `data/models` with main's (expect
   small member changes from section 6).
4. **Tuesday 8 Dec, 13:17 UTC:** the scheduled run trains as of W14. Check the commit on `blend-train`.
5. **Before the switch goes on:**
   - Time a board build with the blend on (cold facts, job 2's risk).
   - Watch Settings → Actions → Caches against 10 GB.
   - Confirm the build log shows `blend_<pos>: branch (2026, 14)`.

## Tests
- `tests/test_train_workflow.py` has 27 tests, standard library only:
  - Both workflows parse. CI has no PyYAML, so a small YAML-subset reader is the check; it agrees with PyYAML and
    Ruby's parser here.
  - Every OFFLINE_TESTS module exists.
  - The pickle is saved by full builds only, never in the data cache, and restored by fast builds with the blend on.
  - Every blend step is gated on the switch.
  - The training workflow: schedule, timeout, pinned libraries, commits only after success on main and only to
    `blend-train`, inputs passed through env, the same cache paths on restore and save.
  - The driver:
    - `--root` (`MAT`) on every train_blend call (mocked);
    - the graded week, walk-forward gaps and up-to-date;
    - the LAST_WEEK pin (in this process and in a fresh one);
    - refresh failures, and Sleeper lines for every graded week;
    - the store round trip, which refuses a missing store;
    - the overlay's newer-wins rule.
- Gate: `python3 scripts/dev/gate.py --no-numpy` gives **76 modules, 2,223 tests, OK (46 skipped), 260 s**.
- Numpy-job emulation (the venv, the same runner snippet): 2,223 tests, OK, no numpy skip.
