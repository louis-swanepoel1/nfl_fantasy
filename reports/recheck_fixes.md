# Re-check fix round (recheck_fixes)

Pre-registered primary `four_faults_fixed` (reports/registry/recheck_fixes.jsonl, commit 762f5861). Fix round, no
model arm: nothing that makes a number changes, 0 seeds, nothing refits, so miss size (MAE) and pick-right on close
pairs are 0 by construction.

Owner decisions: the 29 Dec (Fable re-checks), 30 Dec (others' free agents) and 2 Jan lines the project brief cites
are not in reports/owner_decisions.jsonl, on this branch or on origin/main (102 lines each, checked 2 Jan 2027); the
30 Dec wording appears only in code docstrings (build_board.others_wide, ledger.update_others). No line was added.

## t1: bugs 1 and 2 (pregame store default; test_assets without private assets)

### Bug 1: the pre-kickoff win chances were never kept
- **Cause.** `league_boards.pregame_dir(store=None)` passed None to `_store`, which maps only the `_STORE` sentinel to
  `STORE`, so the no-argument calls in build_board (read before the Wrap, keep after the owner's board) raised
  `AttributeError: 'NoneType' object has no attribute 'parent'` inside soft guards. Nothing was kept, and every
  board warned "Pre-kickoff matchup odds unreadable (AttributeError)".
- **Fix.** scripts/league_boards.py:100, default `store=_STORE`, as `build_others` (line 174) and `teams_index`
  (line 257). An explicit path still means that store.
- **Test.** tests/test_league_boards.py `PregameStore`: `test_no_argument_is_beside_the_store` (no argument, STORE
  patched to a temp dir → `<temp>/pregame_matchups`) and `test_keep_then_read_through_the_default_dir`
  (wrap_live.keep_pregame → read_pregame through `LB.pregame_dir()` on a synthetic board).
- **Before/after.** Before the fix: `FAILED (errors=2)`, both `AttributeError: 'NoneType' object has no attribute
  'parent'`. After: `Ran 2 tests ... OK`, numpy and numpy hidden.
- **Live.** A full local build (2 Jan 2027, Week 17, after its first lock at 03:15 SAST 1 Jan) ran clean: `wrap`/`live wrap inputs` with no AttributeError, `other teams: 11 of 11 built`, exit 0; 0 of 12 boards (data/board.json plus data/boards/1-12) carry "Pre-kickoff matchup odds unreadable". Before, the last post-lock owner board in .cache/boards (11.json, built 02:00 SAST 2 Jan) carried it. The store folder was not written because this build came after the week's first lock, where keep_pregame writes nothing by design; the write path is shown by the offline round trip. The next pre-lock build (Week 1, 2027) writes `.cache/pregame_matchups/`.

### Bug 2: a gate test needed the private assets
- **Cause.** `tests.test_assets.NoteWritten` passed the real `data/models` to `assets.note_written`, which prints for
  a folder only when it exists. On a checkout without the private assets the test failed, and it runs in the deploy
  gate before the build, so a failed asset fetch stopped the deploy instead of reaching the fallback (own_model with
  a page warning, PR 174).
- **Fix (the test, not the rule).** tests/test_assets.py `NoteWritten.test_prints_for_manifest_paths_only` builds its
  own temp tree (data/range_params.json, data/models) with `assets.ROOT` patched; the four assertions are unchanged
  (two manifest paths print; a non-manifest path and a path outside the root print nothing).
- **New test.** tests/test_assets_missing.py `NoAssetsTree.test_gate_suites_pass_without_private_assets`: copies the
  tracked files (working-tree versions; the MANIFEST assets are untracked) to a temp dir, checks data/models is
  absent and `assets.missing` is non-empty, and runs the gate's asset suites there (tests.test_assets,
  tests.test_assets_missing, tests.test_private_assets_ci) in a subprocess; fails on any failure or error, skips
  allowed. `NO_ASSETS_SUITES=all` runs every OFFLINE_TESTS module there instead (about 8 minutes, so not by default).
  Already in the gate (tests.test_assets_missing is in OFFLINE_TESTS); board.yml unchanged.
- **Before/after.** With the old NoteWritten: `FAIL: test_gate_suites_pass_without_private_assets` citing
  `FAIL: test_prints_for_manifest_paths_only ... not found in '' : .../repo/data/models`. With the fix: `Ran 1 test
  in 11.7s OK`. test_assets and test_assets_missing pass with data/models present, numpy and numpy hidden.
- **Whole gate without assets.** Every OFFLINE_TESTS module, numpy hidden, in a `git archive` of origin/main cda8d6a0
  (no private assets): `Ran 4756 tests in 490s FAILED (failures=1, skipped=244)`, the one failure
  `tests.test_assets.NoteWritten.test_prints_for_manifest_paths_only`, now fixed. No other gate suite fails or errors
  without the assets.

### Checks
`python3 scripts/dev/pr_ready.py --only tests.test_league_boards tests.test_wrap_live tests.test_assets tests.test_assets_missing tests.test_private_assets_ci`:

    gate: PASS | numpy: Ran 147 tests in 36.902s OK | no numpy: Ran 147 tests in 34.641s OK
    docs: PASS | missing lines and tokens: 0
    merge: PASS | no conflicts with origin/main

Open: the live store write itself (needs a pre-lock build); nothing else.
