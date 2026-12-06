# Foundation: final review before the PR to main (6 Dec 2026)

Scope: guard fixes (46384ac, 71fe45c, 4931366) and CI/training fixes (333e590 … 69de60c), plus the whole
`origin/main...HEAD` diff of every file the live build or `board.yml` touches. Read-only on production code;
mutations ran on copies under `.cache/blend/rev5/`.

**Verdict: merge-safe with the switch off: yes.** No blocker. One action at merge (seed `blend-train` before
Tue 8 Dec 13:17 UTC), one fix before switch-on (the ledger re-dates old scrapes).

## Findings

### Blocker for merge
None.

### Do at merge (not code)
1. **`train_blend.yml` fails red every Tue/Wed until `blend-train` is seeded** (`.github/workflows/train_blend.yml:17,20,67`).
   The cron is not gated on the switch; `git ls-remote origin blend-train` is empty today, so the first run after
   merge (Tue 8 Dec 13:17 UTC) exits 1 at "Check out the training branch" (~1 min, a failed-run email). It never
   touches main, the board or the data cache. Fix: seed the branch right after merge (report
   `foundation_training_job.md` §7 step 1), or, if seeding waits, make "no branch" a notice + `todo=false`.

### Fix before switch-on
2. **The ledger re-dates a scrape every time a later week's signals file records it: confirmed**
   (`scripts/ecr_hist.py:313-326`, `add_ledger`). `ledger.update_signals` dedupes a scrape only within one week's
   file, so the same scrape sits in several files with different `first_seen`; `add_ledger` adds it once per file
   under `max(d, first_seen[:10])`. Real ledger: the 27 Nov scrape is in week 12 (`first_seen` 29 Nov) and week 13
   (1 Dec), so the provider holds it as a "29 Nov" and a "1 Dec" scrape. Synthetic check: a 27 Nov scrape re-seen on
   2 Dec is returned as `2026-12-02` for a 6 Dec game. Effect live (blend on only): `blend_model.add_ranks` measures
   the RB 3-day rule from that date (`blend_model.py:620-625`), so a week-old rank can pass as fresh (e.g. a Thursday
   game two days after a re-sighting); TE's and the ROS ranks' `MAX_AGE` window is stretched the same way. Training
   rows read the same function, so train/live parity holds but both are wrong for the rule.
   Smallest fix (`scripts/ecr_hist.py`, `add_ledger` only): a first pass over the files collecting each scrape date's
   earliest `first_seen` (ranks are the same scrape), then one `e.add` per scrape at
   `max(d, earliest[:10])`. Better still for the age rule: key by `d` and gate by `seen` (`ECR.available`), which
   is right wherever the caller passes `at` (the live path does; check the training feats before relying on it).
   Add a test with one scrape in two weeks' files.

### Notes
3. **Published content that changes regardless of the switch** (both deliberate, both earlier commits):
   `display.py` drops `change` under the wrap's `challengers` in the public board (bad5e25; the page's challenger
   table reads `challenger`, not `change`; `expRow`'s `e.change` reads the experiments list, untouched);
   `calibrate.LAST_WEEK` 11 → 12 (offline only; `challengers.py` imports `calibrate` only inside `build_evidence`,
   offline numpy).
4. **Deploy gate is ~12 s longer**: OFFLINE_TESTS gains 8 suites (timed with numpy, scipy and PyYAML hidden, as
   CI): blend_live 6.1 s, fs_champ 2.8, features_store 1.3, train_workflow 1.0 (2 PyYAML skips, no failure),
   fs_live 0.9, blend_model 0.2 (13 scipy skips), fs_facts 0.1, rank_ledger 0.1; all OK. Fine for the 4–7.5-min
   team-news job.
5. **numpy-tests job** installs `requirements-train.txt` + PyYAML and runs OFFLINE+TRAIN; nothing `needs:` it
   (`deploy` needs `build` only; `numpy-tests` runs on PR/push only), so it can't block or delay a deploy.
6. **Training cache size**: each successful training run saves a new `train-<run_id>` entry. LRU eviction takes the
   oldest entries first and the board's newest `data-` entry is used several times a day, so it is not at risk; watch
   the repository's 10 GB total once the job runs weekly.
7. **Guards: no false-trip path found.** RB rank columns under the 3-day rule: with no fresh scrape every row's
   `ecr_wk_na` is null, `known` is empty, the null share is not read and the column is skipped (<20 values); a split
   week (Thursday rows fresh, Sunday not) reads the null share only on the fresh rows. Weeks 1–2 unchecked; bye
   weeks change counts, not per-column distributions; a week with most games kicked off has <20 rows or full
   pregame rows; near-constant columns skip the spread test. Any guard exception sits inside `apply`'s try or, for
   `_output_guards`/`_merge_kind` (outside it), inside `model.blend_values`' try: a fallback line, never a crash.

## Switch-off table (diff `origin/main...HEAD`)

| File | Switch-off behaviour | How verified |
|---|---|---|
| `.github/workflows/board.yml` | Unchanged except +8 gate suites (~12 s) and the cache split. Every blend step is `if: steps.blend.outputs.on == 'true'` (the switch step prints `on=false` on any error). Data cache: `cache/restore` + `cache/save`, same path `.cache`, key `data-${{ github.run_id }}`, restore-keys `data-`; save is the last step, runs only if every step succeeded (as the old `post-if: success()`), and a save failure is a warning in both. The two "keep out" steps run always: with the switch off no `blend_facts_*.pkl` exists (key empty, save skipped) and the moved globs (`pbp_raw`, `fs_role`, `fs_scheme`, `pbp_participation_*`, `ftn_charting_*`, `ngs_*`, `qbr_week_level.csv*`, `all_playcallers.csv*`) are read by no live module (only fs_*/research/eval code, `ngs.py`, `route_share.py`, `coverage.py`, `blitz.py`, none imported by the build). Default shell is `bash -e` (no pipefail), so `ls … \| head` on no match is safe. | Read; PyYAML 6.0.2 parse of both workflows; `${{`/`}}` balanced (18/18, 13/13); grep of every live module for the moved names; test_train_workflow + test_ci_gate with `REQUIRE_PYYAML=1` (60 OK). |
| `scripts/model.py` | Unchanged. `blend_values` → `blend_live.apply` returns the same three dict objects and loads nothing when all positions are off; `with_without_rows` shift is 0 without `recipe` and `shifted(…, 0, …)` returns the old expression. `blend_live` imports stdlib only (no numpy risk in CI). | Read; test_blend_live switch-off tests pass. |
| `scripts/ledger.py` | Unchanged: `recipe` only when `matrix.recipe` exists (blend only). | Read. |
| `scripts/grade_ledger.py` | Same grades; output gains `blend_vs_own: {}`; markdown unchanged (empty dict is falsy; players table label unchanged without blend rows). | Read. |
| `scripts/ecr_hist.py` | Live provider output identical: ranks, dates, preseason, sources equal and 2,334 `features()` calls identical, old (main) vs new provider on the real ledger (weeks 12–13) and local cache. With the switch off nothing on the live path calls the provider (only `blend_live` does). | Script: `cmp.py` in the scratch dir; test_rank_ledger 6 OK. |
| `scripts/display.py` | Changed on purpose: `challengers.*.change` dropped from the public board (note 3). | Read; index.html check. |
| `scripts/build_board.py` | One log line, only when `ctx.blend_summary` is set (never with the switch off). | Read. |
| `scripts/calibrate.py` | `LAST_WEEK` 12; offline only. | grep of importers. |
| `scripts/league_boards.py`, `scripts/features.py`, `index.html`, `tests/smoke.mjs` | No diff. | `git diff --stat`. |
| `data/models/*`, `data/blend_switch.json` | Read only with a position on; the switch is all false. | Read. |

## Run vs read
- Run: `.cache/venv/bin/python -m unittest tests.test_blend_live tests.test_blend_model tests.test_train_workflow
  tests.test_ci_gate tests.test_rank_ledger`: 211 tests, OK (1 skip: PyYAML absent from the venv), 7.8 s.
  With PyYAML 6.0.2 (scratch install) and `REQUIRE_PYYAML=1`: test_train_workflow + test_ci_gate 60 OK.
- Run: `python3 scripts/dev/gate.py --no-numpy` (77 modules, network blocked, numpy hidden): 2,282 tests OK (48 skips), 4 min 7 s.
- Run: the 8 new gate suites with numpy/scipy/yaml hidden (timings above).
- Mutations (copies under `.cache/blend/rev5/m1..m3`, test_blend_live): SF1 relative floor removed →
  `test_mean_shift_needs_both_ten_sds_and_the_relative_floor` fails; near-constant spread exemption removed →
  `test_a_near_constant_column_has_no_spread_test` fails; rank columns' null share read on all rows →
  `test_rank_columns_null_share_is_read_on_rows_with_a_scrape` fails.
- Run: old vs new `ecr_hist.provider` on the real ledger; the re-dating reproduced on a synthetic two-file ledger and
  seen in the real week 12/13 files.
- Read: `train_blend.yml` (preflight: `SystemExit` → exit 1 fails the job; `todo=false` skips every later step, no
  cache saved; ledger step is `git fetch --depth 1` + `git archive`, no worktree, no push, no permission change; a
  missing week's file just leaves those rows unranked, no file at all fails the job), `train_weekly.py`
  preflight/overlay, the guard code in `blend_live.py`.
