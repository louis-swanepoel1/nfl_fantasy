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

## Task 2: the second build records the other teams' free agents (bug 3)

### Bug 3: "others' wide ledger rows: 0 players from 11 boards"
- **Evidence on main.** others.yml run 53300611592 (job 165065452839), 2 Jan 2027 at 15:02 SAST: `others' wide ledger
  rows: 0 players from 11 boards`, then `ledger: recorded (attempt 1 of 5)`. It was not "everything kicked off":
  Week 17 still had 14 games to come (WAS at JAX, 23:30 SAST on 2 Jan, the rest on 3 and 4 Jan; `.cache/games.csv`).
  Batch B saw the same line in 5 of 5 runs.
- **Cause (likely cause a).** `build_board.others_only` makes the collector (`others_wide`) right after `Ctx(inputs)`.
  `ledger_wide.Collector.__init__` copied `ctx.matrix_values` once, but `model.Ctx.__init__` never sets it (only
  `model.build_board` does, per board), so the copy was `{}`, and `_row` returns for every player with no value. In
  the owner's step the collector is made after the owner's board is built, so the values are there. The existing
  others-only tests handed in a Ctx with `matrix_values` already filled, which hid it. Causes b to d not needed: the
  synthetic reproduction in the real call order prints the same 0 line on the unfixed code.
- **Fix.** scripts/ledger_wide.py `Collector.__init__` keeps the Ctx (line 539); new `Collector._late_values` (about
  line 652), called first in `add_board`: for the second build only (`owner_board=False`) and only while the values are
  empty, it copies `ctx.matrix_values` once from the Ctx the first board was built on and clears the name index. The
  owner's step (`owner_board=True`) never takes this path, so `data/ledger_wide.json` is as before. Kickoff and owner
  rules are unchanged: `_row` still skips kicked-off games and the merge still skips owner ids.
- **Tests.** tests/test_ledger_others.py `OthersOrder` (no private assets needed; a `ShellCtx` with the week's games
  and no `matrix_values`, as `Ctx(inputs)` leaves it; `build_others` sets the values per board as `model.build_board`
  does, then calls `on_board`; driven through `build_board.main --others-only`, so `others_wide`, the callback and
  `write_others_wide` run in the workflow's order):
  - `test_second_build_records_the_other_boards_free_agents`: rows for free agents only the other boards show,
    roster `fa`, the printed line matches the doc, and `ledger.update_others` adds them to a hand-written week record.
  - `test_owner_guards_each_hold_alone` (batch B's two gaps): the owner's league entry keeps its start/sit call, and
    `update_league` is never handed an owner id.
- **Before/after.** Unfixed (fix stashed): `AssertionError: set() is not true : no row for a free agent only the other
  boards show: ["others' wide ledger rows: 0 players from 11 boards", ...]`, `FAILED (failures=1, errors=1)` with numpy
  and with numpy hidden. Fixed: `Ran 2 tests ... OK` in both modes. Mutations on scripts/ledger.py `update_others`,
  each alone: start/sit loop without `pid in owner_ids` -> `FAIL: test_owner_guards_each_hold_alone`; fresh rows
  without `pid not in owner_ids` -> `FAIL: test_owner_guards_each_hold_alone` (before: failures=0 each).
  tests.test_ledger_others, test_ledger_wide, test_ledger, test_ledger_push: `Ran 92 tests OK` with numpy and hidden.
- **Numbers.** Nothing a board shows changes: the fix touches only what the second build writes to
  data/ledger_wide_others.json (private ledger).
- **Owner decisions.** The 30 Dec line ("Record them in the second build (Recommended)") is quoted in code only
  (build_board.others_wide, ledger.update_others); it and the 29 Dec and 2 Jan lines the brief cites are not in
  reports/owner_decisions.jsonl (worktree or origin/main). No line added.
- **Live run.** `python3 scripts/build_board.py --others-only` on this branch, 2 Jan 2027 at 15:12 SAST (Week 17,
  before the 23:30 SAST game): `others' wide ledger rows: 163 players from 10 boards` (was 0 from 11 on main 10
  minutes earlier); 38 free agents, each with its shown marks; 0 rows on the owner's roster; 0 rows kicked off at
  the doc's time. One board (roster 1) timed out locally on the shared 4-CPU machine and kept its last board
  (`10 of 11 built`), unrelated to this change. data/ledger_wide_others.json deleted after; trade_values_history and
  challenger_log reverted.

### Checks
`python3 scripts/dev/pr_ready.py --only tests.test_ledger_others tests.test_ledger_wide tests.test_ledger tests.test_ledger_push`:

    gate: PASS | numpy: Ran 92 tests in 7.485s OK | no numpy: Ran 92 tests in 7.562s OK
    docs: PASS | missing lines and tokens: 0
    merge: PASS | no conflicts with origin/main

Open: none for bug 3. The first deployed others.yml run after merge should print a non-zero line while games remain.
