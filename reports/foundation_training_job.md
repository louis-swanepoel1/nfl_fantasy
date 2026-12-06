# Blend: CI wiring and the weekly training job (Phase 5 job 3, 6 Dec 2026)

Files: `.github/workflows/board.yml`, `.github/workflows/train_blend.yml`, `scripts/dev/train_weekly.py`,
`scripts/dev/gate.py`, `scripts/ecr_hist.py` (`add_ledger`), `scripts/dev/bakeoff/ranks/feats.py` (`source`),
`requirements-train.txt`, `tests/test_train_workflow.py`, `tests/test_ci_gate.py`, `tests/test_rank_ledger.py`.

**Fix round (6 Dec, after `reports/foundation_training_review.md`):** M1, M2, S1, S2, S3, S4 and the test gaps are
fixed; S5 and `matrix_rows_*` on the branch stay open (section 8). The sections below describe the fixed state.

## 1. Offline suites
- `OFFLINE_TESTS` (the deploy gate, every build job) gains 8 modules: `test_blend_model`, `test_blend_live`,
  `test_features_store`, `test_fs_champ`, `test_fs_facts`, `test_fs_live`, `test_train_workflow`,
  `test_rank_ledger`. They guard the switch step, `blend_live.apply`'s early return, the workflows and the rank
  source, and run with numpy hidden, the network blocked and no `.cache`.
- **`TRAIN_TESTS` (review M1):** the feature store's six slow suites (`test_fs_team`, `test_fs_avail`,
  `test_fs_player`, `test_fs_scheme`, `test_fs_cross`, `test_fs_role`) are a second folded list in `board.yml`'s env.
  Only the numpy job runs them (pull requests and pushes: the only way code changes arrive). The board reaches that
  code only through `blend_live` with the switch on.
  - `tests/test_ci_gate.py` parses both lists, forbids overlap, requires every module to exist, and requires the
    gate to read `OFFLINE_TESTS` only and the numpy job to read both.
  - `scripts/dev/gate.py` reads both (`env_list`, `gate_list`), so the local gate still runs everything CI runs.
- **Gate cost, measured here with numpy hidden:**

| | Modules added to the gate | Seconds a build job | Minutes a month (~113 build jobs) |
|---|---|---|---|
| Before (job 3 as reviewed) | 13 | +69 (the review measured +83 on its copy) | ~130 (review: ~150) |
| After | 8 | **+13** | **~25** |

  - The whole build gate now takes 178 s here (71 modules, 2,143 tests).
  - The six suites (57 s) move to the numpy job, which already ran them. Its time is unchanged.
- **Owner option, not done:** skip the whole offline gate on scheduled builds when the same commit has already passed
  it (a small cache marker keyed on `github.sha`). It would save about 3 minutes × ~100 scheduled builds a month. It
  is sound only if no offline test depends on the clock, which nobody has checked.
- **numpy job:** installs `numpy pyyaml==6.0.2 -r requirements-train.txt` and sets `REQUIRE_PYYAML=1`, so the
  PyYAML agreement test runs there and fails rather than skips. About +2 minutes per pull request or push.

## 2. Board caches (`board.yml`)
- The data cache uses explicit `actions/cache/restore` and `save` steps: the same key `data-<run_id>`, prefix
  `data-` and path `.cache`, saved at the end of successful runs (no `if`), fast builds included. The live tests
  still restore this run's entry. Tests pin the key, the path and the absence of `always()`.
- **Fast builds still save the data cache (S3, checked).** Skipping it would lose what later builds read:
  - `sleeper_proj_pregame_<s>_<ww>.json`: the team-news builds are the last ones before kickoff, and Sleeper strips
    a ruled-out player's line, so a later build needs these copies;
  - `blend_live_<s>_<ww>.json` refreshed ranks, `.cache/boards`, and the daily player file.
  - The wrap and `next_values_*` a fast build only reads. The ledger is a git branch and the gate reads the GitHub
    API, so neither depends on the cache. The save stays.
- **Fast-build pickle** (`.cache/blend_facts_<s>_<ww>.pkl`, 311 MB raw, about 46 MB compressed): moved out of `.cache`
  at the end of every run; full builds save it as `blend-facts-<s>-<ww>-<run_id>`; fast builds with the blend on
  restore the newest. A pickle that doesn't match the full build's member copy is refused by `blend_live`.
- **The blend's source files (S3):** the files only the facts loader reads leave the data cache, in every build.
  They are `pbp_raw/`, `pbp_participation_*`, `ftn_charting_*`, `ngs_*`, `qbr_week_level.csv`,
  `all_playcallers.csv` (with their `.meta.json`), `fs_role/` and `fs_scheme/`. With the blend off, nothing is there
  and nothing moves.
  - No board-path module (an import walk from `build_board` and `league_boards`, `fs_*` and `blend_*` excluded)
    names any of them. The files the board also reads stay in the data cache: `play_by_play_*`, `depth_charts_*`,
    `advstats_week_*`, `ep_weekly_*`, `draft_picks.csv` and `combine.csv`.
  - Full builds with the blend on restore the newest `blend-src-` entry into `.cache` before the build.
  - They save `blend-src-<UTC day>` only when that day's key was not the one restored, so at most once a day.
  - A test runs the move step on a synthetic cache. Pregame lines, `blend_live_*`, the board's play-by-play, the wrap
    and `next_values_*` stay in place.
- **Exports from the training branch (S2):** while the switch is on, the build fetches `blend-train` (depth 1) and
  `train_weekly.py overlay` decides for each position:
  - it takes the branch's export only when it is as of a later (season, week) than the checkout's `data/models` (a
    tie keeps main's);
  - and not dated after the build's week (`build_week`: `build_board.pick_week` on the cached `games.csv`, as the
    build picks it);
  - and only when **the live loader accepts it** (`check_export`: `blend_model.load` with the position, today's
    `champion_version` and the build week, the same `expect` `blend_live.load_models` passes; a test keeps the two
    equal).
  - Any refusal, or an unreadable `export.json`, keeps main's export and logs why, e.g.
    `blend_RB: kept (2026, 13) (branch (2026, 14) refused: ExportMismatch: ... sha256 ...)`.
  - Checked locally on the real export: on 6 Dec (build week 13) a branch export as of week 14 is skipped as after
    the build's week, and it is taken for a week 14 build.
  - The step stays `continue-on-error`.
- **The switch step matches `blend_live`:** it calls `blend_live.load_switch()` (only JSON `true` is on). A test runs
  the step's code on synthetic switch files: `"true"`, `1`, a QB key and bad JSON all read as off.
- **Switch off:** the blend's restore, overlay and save steps are skipped; the two move-out steps find nothing. About
  2 s in all.
- **GitHub's limits:** 10 GB per repository. An entry unused for 7 days is removed, and over 10 GB the least recently
  used go first. Entries are immutable, so each run saves under a new key and restores by prefix. Sizes measured on
  local copies (gzip -3):

| Entry | Compressed | New entries a week |
|---|---|---|
| Board data cache, blend off | ~230 MB | ~25 |
| Board data cache, blend on: before the fix (with the source files) | ~450–500 MB (estimate) | ~25 |
| Board data cache, blend on: after the fix | ~285–335 MB | ~25 |
| Blend source files (`blend-src-<day>`) | ~165 MB (measured: 163.5 MB) | ≤ 7 |
| Fast-build pickle (blend on) | 46 MB | ~19 (full builds) |
| Training cache | 343 MB | 1 (Tuesday; a Wednesday catch-up saves one only when it trains) |

- **Weekly totals:**
  - Blend off: 25 × 0.23 + 0.34 = **~6.1 GB**, unchanged.
  - Blend on, before the fix: 25 × 0.45–0.50 + 19 × 0.046 + 0.34 = **12.5–13.7 GB**.
  - Blend on, after: 25 × 0.285–0.335 + 7 × 0.165 + 0.87 + 0.34 = **~9.5–10.8 GB**.
  - Still at the limit. What remains is the history depth charts, PFR and xFP the facts loader adds; the board's own
    code reads those files' current seasons under the same names, so they stay.
  - Over 10 GB, the oldest board entries go first. Only the newest is ever restored, so that loses nothing. The
    weekly training entry is the likeliest to go, so **plan on the cold path every week** (section 3).

## 3. Weekly training (`train_blend.yml`)
- **Schedule:** Tuesday 13:17 UTC (15:17 SAST), **September to December**. A **Wednesday catch-up** runs at the same
  time, for when Tuesday stopped on late nflverse data ("re-run later") or failed. `workflow_dispatch` takes
  `season`, `week` (the last graded week) and `force`.
  - January is dropped. The last fit that serves a fantasy week is as of Week 17 (the league's last), after Week 16's
    games (`LAST_FIT_WEEK = 17`; a test keeps it equal to `model.LAST_REG_WEEK`).
- **Order of steps (M2):**
  1. Checkout.
  2. **Training branch:** `blend-train` must exist, or the job stops at once with "seed it first (report §7, step 1)".
     There is no orphan fallback: that path could never commit.
  3. **Preflight** (`train_weekly.py preflight ../blend-train`, the runner's own `python3`, standard library, about a
     minute: a checkout and a `games.csv` download). It finds the season and graded week W, then:
     - **Nothing to fit** (W < 2 or W ≥ 17: off-season, after Week 16, before Week 2): `todo=false`.
     - **No walk-forward store** on the branch: fails, naming the seeding step.
     - **Season not set up:** fails with the fix. That means no frozen `L2`, `M1`, `L3`, `L1`, `H5` choice for the
       season in a position's `wf/<pos>.json.gz`, or no RB family picks for it in
       `bakeoff/E3/RB_2026_final.npz` (read with the standard library). A new season needs its tuning units and
       family picks, then `train_blend.py freeze`.
     - **Up to date** (every export as of W + 1, the newest of the branch's and main's, and the walk-forward file
       through W) and no `force`: `todo=false`.
     - Otherwise `todo=true`, plus the season and week.
  4. Every later step needs `todo == 'true'`: Python 3.13 and the pip install, both cache restores, the branch's
     stores, the ledger, Train, the commit and the cache save. Only the run report uploads with `always()`. So a run
     with nothing to do installs nothing, restores nothing and **saves no cache**.
  5. `run` repeats the store and season checks (`ready`) before its first step, and takes the season and week from
     the preflight's outputs.
- **Settings:** Python 3.13 (the local venv's); `pip install -r requirements-train.txt` (pinned: numpy 2.5.5, scipy
  1.18.1, scikit-learn 1.9.1, lightgbm 4.7.0, joblib, threadpoolctl, narwhals, cloudpickle); one thread; timeout 90
  minutes; concurrency group `train-blend`; permissions exactly `contents: write`.
- **Steps** (`scripts/dev/train_weekly.py run`; each step runs in its own process, timed, with peak RSS):
  1. `refresh`: the current season's sources and Sleeper's stat lines for weeks 1..W, each written atomically. Then
     it checks that `matrix_rows_<S>_<ww>.json` exists for weeks 2..W and that nflverse's stats reach week W.
  2. `store`: `features_store build 2020-S`.
  3. `labels`.
  4. `matrices`, into `.cache/blend/mat`.
  5. `extend`, for every week up to W that the walk-forward file lacks, in order.
  6. `current S W+1`.
  7. `verify` (S4): **the live loader itself**, `blend_live.load_models` for a week W + 1 build (position, format,
     member hashes, build week, `champion_version`). Any refusal fails the run, so nothing is committed.
  - Every train_blend call passes `root=.cache/blend/mat`.
- **Training ranks (S1):** the rank member's training rows read the same scrapes the live build serves.
  - `ecr_hist.add_ledger` is the provider's former ledger loop, now shared. Each scrape the ledger recorded
    (`<season>/signals_week_*.json`) is dated by the later of its scrape date and its first sighting.
  - `feats.source()` adds those scrapes on top of the history pack, keyed by gsis id (Sleeper → gsis from
    `db_playerids.csv`). It ranks over every recorded Sleeper id first, then re-keys, so a player has the same rank
    live and in training.
  - Rows read the latest scrape strictly before the game's date, as before. The RB 3-day rule is unchanged (in
    `blend_live`'s recipe choice).
  - The job fetches the `ledger` branch read only (`git fetch --depth 1` and `git archive` of the signals files: no
    worktree, nothing can push) and sets `LEDGER_DIR=../ledger` for `run`. A missing ledger fails the job rather than
    training unranked weeks.
  - **Checked against `origin/ledger` today** (two signals files; scrapes of 27 Nov, seen 29 Nov and 1 Dec, and of
    4 Dec):
    - Week 11: identical to the pack-only rows (96 RB, 98 TE).
    - Week 12: identical except Monday's game, where the ledger's copy of the same 27 Nov scrape is read (re-dated
      29 Nov by its first sighting). 3 RB and 1 TE rows deep in the list move by one rank (e.g. 78th vs 79th): the
      pack ranks over the whole FantasyPros page, the ledger over the Sleeper ids it recorded.
    - Week 13: Thursday reads that same scrape (one TE row differs, as above). Sunday and Monday read the 4 Dec scrape
      the live build used, where the pack alone would read 27 Nov (RB 83 of 109 rows differ, TE 51 of 103).
    - **Week 14 coverage today:** with the pack alone, 0 rows have a usable weekly scrape (the pack's last is 13 days
      old by 10 Dec). With the ledger, every row does (W12's backs and tight ends on their W14 game days: RB 114 of
      114, 84 on the page; TE 111 of 111, 83 on the page), from the 4 Dec scrape. The scrape the builds record later
      this week takes over when the job runs on 15 Dec.
  - **Redoing a week that was extended without ranks (`--force`):** extend's numbers for a week can feed later weeks,
    so redo every week from the first affected one, in order.
    - On Actions: dispatch `train_blend.yml` with `week` = that week and `force` = true, once per week in order, and
      last with the latest graded week. Each dispatch re-extends only its `week` (`--force` re-extends W, never
      W-1). Its commit carries exports as of `week + 1`, so run them back to back (the concurrency group queues them).
      The last one leaves the exports current.
    - Locally, with no intermediate commits: `LEDGER_DIR=<ledger copy> train_weekly.py run --season S --week W
      --force` for each week. Delete `.cache/blend/ranks/` first if only the ledger changed: train_blend rebuilds its
      own rank file only when the matrix changes. On a runner that folder is never cached. Then `save-store` into a
      `blend-train` worktree, commit and push.
    - Today nothing needs a redo: the walk-forward file ends at Week 12, whose rows had the pack's 27 Nov scrape.
- **Bot commits follow the ledger's pattern:** a side branch, `blend-train`, never main.
  - It holds `models/` (the exports) and the must-not-lose stores: `wf/*.json.gz`, `fstore/lb_*` and `bm_*`,
    `bakeoff/champ.json.gz`, `bakeoff/E3/RB_2026_final.npz`, `facts/defrates_pbp_<finished season>.json` and
    `last_run.json`. First commit about 10 MB, then about 5 MB a week.
  - It commits only when `success() && github.ref == 'refs/heads/main' && steps.pre.outputs.todo == 'true'` (tested
    as exactly that string). Exactly one push exists in the file, `git push -q origin blend-train`; tests catch any
    other push however written (`git -C … push`, `HEAD:main`, another ref).
  - The run overlays the branch's newer exports (accepted by the live loader for week W + 1) before training, so a
    commit never copies main's older exports over the branch's.
- **Caches** are a speed-up only: the training cache first, the board's newest data cache on top (it has this
  season's files and the `matrix_rows`), then the branch's stores.
- **Recovery:** a bad or lost walk-forward file: `git checkout blend-train~1 -- wf/`. Without the branch: re-freeze
  from the bake-off units (`train_blend.py freeze --until 2026 11`), then `extend` each week after. Without the units
  too: re-run the bake-off's walk-forward and tuning for 2021–26 first (hours).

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
- **Preflight** (added in the fix round): about 1 minute on a runner (checkout, `games.csv`, the branch fetch); a run
  with nothing to do stops there.
- **Runner estimate:** warm 15–20 minutes, cold 30–40, including setup, the pip install (about 62 MB of wheels),
  cache restores and saves; the timeout of 90 minutes is about twice the cold estimate.
- **Not timed here:** a real runner's CPU, its downloads and cache transfers, and the board build's own cold facts
  download with the blend on (job 2's open risk, unchanged).

## 5. Actions minutes a month
- Training, September to December (about 4.3 Tuesday runs a month): about 65 warm, about 175 cold. Plan on about 175.
  - The Wednesday catch-up: about 1 minute when up to date (preflight only), about 4 a month.
  - January to August: 0 (no January cron; the preflight would stop any dispatch in about a minute).
- Board gate: +13 s a build job, about +25 a month (was +69 s, about +130; the review's figure was +83 s, ~150).
- Numpy job: about +2 minutes per pull request or push.
- Blend on:
  - the pickle save, about 10–20 s per full build;
  - the source-file entry, a restore of about 165 MB per full build (about 10 s) and one save a day;
  - every build's data cache is about 165 MB smaller to restore and save, which roughly pays for the restore.
- **Total:** today's 1,080 + 345 plus about 210–225 is about **1,640–1,650 of 2,000** (was 1,760–1,780).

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
- **Weekly ranks:** fixed (section 3, S1). The training rows read the ledger's scrapes, so the rank member keeps
  updating after the pack's last scrape. Two things are noted and not changed:
  - The ledger re-dates a scrape by its first sighting in each week's file, and keeps each copy. So the 27 Nov scrape
    also exists as 29 Nov and 1 Dec copies, and the 1 Dec copy stays usable until 11 Dec. That is more than
    `MAX_AGE` (10 days) from the real scrape date. Live and training behave the same.
  - A possible fix is one key per scrape at its earliest sighting, and the pack's copy when it has that date. It
    would change the live ranks, so it belongs to whoever owns `ecr_hist`.
- **New season:** 2027 needs tuning units, frozen choices and RB family picks before its first fit. The preflight stops
  at once with that message, before any setup. `calibrate.CURRENT` and `protocol.CURRENT` also need their yearly
  update.
- **Determinism across machines:** proven only on the local venv. The first Actions run's `current` should be
  compared with a local refit of the same week.
- **matrix_rows come only from board builds.** If the board's cache is evicted and no board build ran since, `refresh`
  stops the job with the missing weeks named.

## 7. First run, after the merge
1. **Seed the branch** (required: the job now stops at once without it). Use a checkout of main that has the shared
   `.cache`: the walk-forward store through W12 and exports as of W13. Do it before Tuesday 8 Dec 13:17 UTC.
   - `git worktree add --detach ../bt && cd ../bt && git checkout --orphan blend-train && git rm -rfq .`
   - `cd - && python3 scripts/dev/train_weekly.py save-store ../bt`
   - `cd ../bt && git add -A && git commit -m "Seed blend training stores" && git push origin blend-train`
   - Check: `python3 scripts/dev/train_weekly.py preflight ../bt --season 2026 --week 12` prints "up to date", and
     with `--week 13` prints `todo=true`, extending week 13 for every position.
2. **Dispatch** `train_blend.yml` with no inputs. The preflight runs in about a minute. Before the Monday-night game
   is graded it says "up to date" (W12); after, it trains (W13).
3. **Dispatch again with `force: true`, week 12** for a real cold run. Read the artifact's `train_weekly.json` (step
   seconds, peak GB) against section 4. Diff its `data/models` with main's (expect small member changes, section 6).
   The ledger step should list the signals files.
4. **Tuesday 8 Dec, 13:17 UTC:** the scheduled run trains as of W14 (week 13 extended with the 4 Dec scrape). Check
   the commit on `blend-train`. Wednesday's catch-up should then stop in the preflight.
5. **Before the switch goes on:**
   - Time a board build with the blend on (cold facts, job 2's risk). Its first full build saves `blend-src-<day>`.
   - Watch Settings → Actions → Caches against 10 GB (section 2).
   - Confirm the build log shows `blend_<pos>: branch (2026, 14)` on a week 14 build. A refusal shows as
     `kept … (branch … refused: …)`.

## 8. Open (not in this round)
- **S5, the scheme columns drift on every cold run** (`o_man_est`, `o_sh1_est`, `o_man_best`, `x_cov_edge*`,
  `x_q_cov`). It needs `fs_facts_scheme.py`: a content key, or a frozen cache for finished seasons stored on the
  branch, plus a frozen 2019 aggregate. Determinism, not correctness.
- **`matrix_rows_*` on the branch.** The training job still needs the board's data cache for them (16.7 MB raw for 12
  weeks). If that cache is evicted and no board build ran since, `refresh` stops with the missing weeks named.
- **Owner option:** skip the offline gate on scheduled builds for a commit that already passed it (section 1).
- **Ledger re-dating** of a scrape by each later sighting (section 6).

## Tests
- `tests/test_train_workflow.py`: 48 tests, standard library only.
  - Both workflows parse with a small YAML-subset reader. It now refuses a colon and space inside a plain scalar
    (`name: Blend: switch`) and an unclosed `${{`. It agrees with PyYAML, which the numpy job installs (the agreement
    test is required there).
  - Board: both test lists' modules exist; the pickle and the source files have their own entries, saved by full
    builds only (the move step run on a synthetic cache); the data cache's key and path are unchanged and it is saved
    only on success; permissions are unchanged; the one push is to the ledger; the switch step reads as
    `blend_live` does (run on synthetic switch files).
  - Training: the schedule (Tuesday and Wednesday, Sep–Dec), the preflight first and every heavy step gated on it;
    no orphan branch; permissions exactly `contents: write`; the exact commit and cache-save conditions; the one
    push; the ledger read only; inputs through env.
  - Driver:
    - `--root` on every train_blend call;
    - the graded week, walk-forward gaps, the preflight (no store, unset season, missing family picks, season
      window, up to date, CLI outputs) and `run`'s own store check;
    - the stdlib `.npz` reader against numpy's own file;
    - the LAST_WEEK pin;
    - refresh failures and the store round trip;
    - the overlay (newer wins; a corrupted member, a stale `champion_version`, unreadable JSON and an export after
      the build's week all keep main's);
    - `build_week`, `verify` through `blend_live.load_models`, and `check_export` matching it.
- `tests/test_ci_gate.py`: both lists parsed, no overlap, the gate reads one and the numpy job both, and the local
  gate reads both.
- `tests/test_rank_ledger.py` (6, in `OFFLINE_TESTS`): a scrape after the pack's last date is picked up; one dated on
  or after the game (or first seen then) is not; live and training read the same ranks; `LEDGER_DIR`.
- **Mutations** (each applied to a copy, every one caught): data-cache save `if: always()`;
  `git -C ../blend-train push origin HEAD:main`; a push to another ref; permissions widened (workflow, job, board);
  the ref check weakened with `|| true`; the training cache saved `always()`; a second colon in a name; an unclosed
  `${{`; the preflight gate removed from Train; fast builds skipping the data cache; the switch step reading any
  truthy value.
- **Runs:**
  - `python3 -m unittest tests.test_train_workflow tests.test_ci_gate`: 60 tests (48 + 12), OK.
  - The numpy-job emulation (the venv, PyYAML, both lists, `REQUIRE_PYYAML=1`): 2,282 tests, OK, 3 skips (none for
    numpy or PyYAML).
  - `python3 scripts/dev/gate.py --no-numpy`: **77 modules, 2,282 tests, OK (48 skipped), 236 s.**
