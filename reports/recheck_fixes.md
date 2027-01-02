# Re-check fix round (recheck_fixes)

Pre-registered primary `four_faults_fixed` (reports/registry/recheck_fixes.jsonl, commit 762f5861). Fix round, no
model arm: nothing that makes a number changes, 0 seeds, nothing refits, so miss size (MAE) and pick-right on close
pairs are 0 by construction.

Owner decisions in force (reports/owner_decisions.jsonl on origin/main aff95206, 134 lines; this branch's copy
has 102 because it forked at cda8d6a0, and the merge brings the rest): 29 Dec 2026, "For the work completed on
opus, if a fable check can ensure accuracy on what opus did, I want it to run when the limit resets" (this fix
round); 30 Dec 2026, "Record them in the second build (Recommended)" (bug 3); 1 Jan 2027, "How is this a
suggested waiver? ... Every waiver needs a reason. If no reason, it's a \"gamble\". Also, no more weeks after this
one." (bug 4; also line 102 of this branch's copy); 2 Jan 2027, "Keep the 0.5 bar (Recommended)" (untouched
here). An earlier draft of this report said the 29 Dec, 30 Dec and 2 Jan lines were not in the file: that was
wrong (the workers read a stale origin/main); corrected by the PM review. No line was added.

## Summary (all four faults fixed; no number changed)

| Bug | Cause | Fix | Test | Before -> after |
|---|---|---|---|---|
| 1 pre-kickoff win chances never kept | `league_boards.pregame_dir()` with no argument passed None to `_store` (AttributeError inside soft guards) | scripts/league_boards.py:100, default `_STORE` | tests.test_league_boards `PregameStore` (2 tests) | errors=2 -> OK; live boards with "Pre-kickoff matchup odds unreadable": 12 of 12 -> 0 of 12 (task 1's live build); the store's live write is NOT yet shown (post-lock build) |
| 2 a gate test needed the private assets | `test_assets.NoteWritten` read the real data/models | tests/test_assets.py `NoteWritten` (own temp tree; 4 assertions unchanged) | tests.test_assets_missing `NoAssetsTree` | whole gate without assets: failures=1 -> the one failure fixed; new test FAIL -> OK |
| 3 second build recorded 0 players | the ledger collector copied `ctx.matrix_values` before any board set it | scripts/ledger_wide.py:645 `Collector._late_values` | tests.test_ledger_others `OthersOrder` (2 tests) | "0 players from 11 boards" -> live "163 players from 10 boards" (38 free agents); failures=1, errors=1 -> OK |
| 4 final-week "Second choice" printed rest-of-season means as "this week" | the why was built from pieces (`' this' if final else ' a'`) around `c['ros']` and `my_ros` | scripts/waivers.py:2337 and `_second_vs` (line 2344) | tests.test_waiver_rules `SecondChoiceWordsAreThisWeeks` (3 tests) | failures=2 -> OK; rebuilt final-week boards: lines equal to the rows' This week numbers 0 of 4 -> 4 of 4 |

**No number changed.** Miss size (MAE against actual fantasy points) and pick-right on close pairs are exactly 0
apart: nothing that makes a number was touched (0 seeds, nothing refits). On 12 boards rebuilt from the same
snapshot (origin/main cda8d6a0 vs this branch), 0 numeric, true/false or empty leaves changed; the only text changes
are the 4 second-choice lines.

**Registered primary `four_faults_fixed` (reports/registry/recheck_fixes.jsonl): NOT YET A PASS. (a), (c) and (d)
pass; (b) is partly open.** The registration says the primary passes only if every condition holds, and one part
of (b) is unshown, so the first result line ("pass", 4 of 4) was wrong and a corrected result line follows it in
the registry (verdict "inconclusive", 3 of 4). No model arm, so there is no protocol.verdict path or z to report:
the verdict is the registered checklist.
- (a) PASS, 4 of 4 faults: each has an offline test that fails on origin/main's code, passes on the branch with numpy
  and with numpy hidden, and fails again when the fix is undone (re-run by the fresh checker: same four results).
- (b) PARTLY OPEN. Met: the live build (task 1) shows 0 of 12 boards with the pregame warning (was 12 of 12);
  rebuilt final-week boards: 4 of 4 "Second choice: a this week vs b" lines equal the rows' This week numbers
  (was 0 of 4). NOT met: "a local build writes the pregame_matchups store". Task 1's build ran after Week 17's
  first lock (03:15 SAST, 1 Jan), when `keep_pregame` writes nothing by design, and `.cache/pregame_matchups`
  does not exist. The write is shown only by the offline round trip (`PregameStore`). The PM tried a pre-lock
  offline build (scripts/dev/boards.py build, clock 29 Dec 18:00 SAST) to show it: it stopped with "No space
  left on device" (5.2 GB free on the shared machine, the cache snapshot is 5.3 GB), and the checker's own try
  stopped at the network block. Still open until a build before a week's first lock runs (CI, or Week 1 2027).
- (c) PASS: 0 numeric, true/false or empty leaves changed on 12 boards; text changed only in 4 second-choice lines.
  The pregame warning is on neither side of the snapshot rebuild (clock 29 Dec 2026, 18:00 SAST, before the week's
  first lock), so its removal is shown by task 1's live build, not by this diff.
- (d) PASS: gate, docs and merge all PASS on every touched offline suite against the branch's base cda8d6a0, and
  the whole tests.test_page module passes in both modes (lines at the end of this report). Against today's
  origin/main (aff95206) merge is PASS and docs lists 84 BACKLOG.md lines main added since; the merge keeps them.
- Nothing adopted, nothing switched.

**Every variant.** Diagnostic `best_adds_gamble_page_mutant` (never adopted): **caught**. The new page test fails with
batch A's mutant N3d' applied and passes on the real index.html.

**Open.** The live write of `.cache/pregame_matchups/` waits for the next build before a week's first lock (Week 1,
2027). The first deployed others.yml run after the merge, while games remain, should print a non-zero ledger line.

**Owner decisions.** See the top of this report (corrected: the 29 Dec, 30 Dec, 1 Jan and 2 Jan lines are all in
reports/owner_decisions.jsonl on origin/main). The 1 Jan 2027 line binds bug 4: "How is this a suggested waiver? This player
would not start, would he? If he would, state that as the reason. Every waiver needs a reason. If no reason, it's a
\"gamble\". Also, no more weeks after this one."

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
- **Owner decisions.** The 30 Dec line ("Record them in the second build (Recommended)") is line 127 of
  reports/owner_decisions.jsonl on origin/main (corrected by the PM review; the worker read a stale copy).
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

## Task 3: final-week "Second choice" words (bug 4) and the Best adds page test

### Bug 4: "Second choice: 10.0 this week vs 8.2 for Bengals" beside rows showing 8.9 and 7.5
- **Cause.** `waivers.second_choice` built its why as `{c['ros']:.1f}{' this' if final_week else ' a'} week vs
  {my_ros:.1f}`: in the season's last week the words said "this week" but the numbers were the rest-of-season means.
  The source scan `FinalWeekNumbersAreThisWeeks` looks for "this week" and `['ros']` on one line, so the
  piece-built line passed it (Fable re-check batch A, item 4: 0 of 4 such lines right).
- **Fix (words only).** scripts/waivers.py:2337 calls the new `_second_vs` (line 2344). In the final week it says this
  week's two numbers, the same ones the step's `gain_week` uses: "8.9 this week vs 7.5 for Bengals". With no number
  for mine this week (no game left, locked) it names the candidate's alone, with no false comparison: "8.9 this week,
  in place of Bengals". In every other week the text is as before ("10.0 a week vs 8.2 for ..."). The selection gate
  (the ros edge over `PIVOT_GAIN`), bid, `gain_week`, `gain_ros` and every other field are unchanged.
- **Test.** tests/test_waiver_rules.py `SecondChoiceWordsAreThisWeeks`, on the built step (candidate ros 10.0 / this
  week 8.9, mine 8.2 / 7.5): `test_final_week_says_this_weeks_numbers` (holds "8.9 this week vs 7.5", neither 10.0 nor
  8.2, no later-week words, within `model.SAY_MAX`, the step's numbers unchanged), `test_other_weeks_keep_the_rest_of_season_words`
  (the exact old text), `test_final_week_without_a_number_for_mine` (no " vs ", no rest-of-season figure).
- **Before/after.** Fix undone (stashed): `FAIL: test_final_week_says_this_weeks_numbers`, `FAIL:
  test_final_week_without_a_number_for_mine`, `Ran 3 tests ... FAILED (failures=2)`, with numpy and with numpy
  hidden. Fixed: `Ran 3 tests ... OK` in both modes.
- **Twins checked: 9 texts, 1 fault (this one).** Every `final_week` hit in scripts/waivers.py and
  scripts/suggestions.py and the f-string it steers: the K/DEF switch step why (line 2161, already this week's numbers),
  "Free agent now" (2248) and "Free agent" (2287) (this week's number; the ros part is dropped in the final week),
  this second choice (2337), `gain_span` (2697) and `add_reason` (2582); suggestions.py `gain_words` (973), the
  no-move why and the best-unclaimed why (about 1034). `gain_span` and the best-unclaimed why print the row's `gain`;
  on the rebuilt final-week boards each of the 4 "(+N this week over X)" lines equals the same row's this-week mark
  ("Starts now · +N over ..."), so no second fault.
- **Boards.** Rebuilt offline (scripts/dev/boards.py build, the batch A snapshot, clock 29 Dec 2026 18:00 SAST, all 12
  teams, Week 17 as the final week; a `git archive` of origin/main cda8d6a0 vs this branch). `boards.py diff`: 8 of 12
  identical; teams 3, 4, 5 and 12 differ in one field each, `waivers.plan.steps[1].why`, e.g. team 4 "Second choice:
  10.0 this week vs 8.2 for Bengals" -> "Second choice: 8.9 this week vs 7.5 for Bengals". 0 numeric, true/false or
  empty leaves changed. "Second choice: a this week vs b" lines equal to the rows' This week numbers: 0 of 4 -> 4 of 4.
  data/trade_values_history.json and reports/challenger_log.json were not touched (the build ran in a scratch copy).

### Page test: a gamble in waivers.targets is never a Best add (diagnostic `best_adds_gamble_page_mutant`: caught)
- **What.** tests/test_page.py `Page.test_best_adds_skip_a_gamble_in_targets`: the final-week reasons board with a
  row in `waivers.targets` whose `add_reason.kind` is "gamble" and that `waivers.gamble` does not list; Best adds
  shows the reasoned target and not the gamble. `Page.test_best_adds_gamble_filter_is_load_bearing` (`@on_purpose`,
  the breaks set) removes `, ...(w.targets || []).filter(isGamble)` from `gambleIds` and asserts the smoke test fails.
- **Before/after.** Real index.html: `Ran 2 tests ... OK`, numpy and numpy hidden. With mutant N3d' applied to
  index.html (restored after): `smoke [gamble in targets, not a Best add] FAILED: light: "#adds" shows "Target
  Gamby"; dark: ...`. index.html itself is unchanged.

### Checks
`python3 scripts/dev/pr_ready.py --only tests.test_league_boards tests.test_wrap_live tests.test_assets tests.test_assets_missing tests.test_private_assets_ci tests.test_ledger_others tests.test_ledger_wide tests.test_ledger tests.test_ledger_push tests.test_waiver_rules tests.test_waivers tests.test_waiver_streams tests.test_page`:

`tests.test_waivers` is left out: it is a live-data suite (board.yml runs it in the live step, line 685) and its
`LiveWaivers.setUpClass` needs api.sleeper.app, which the gate blocks (`ERROR tests.test_waivers.LiveWaivers.setUpClass
| URLError ... network blocked`, the only error, identical without this branch's changes). `tests.test_page` ran apart,
as CI splits it, because pr_ready's 1800 s gate limit is shorter than the whole module run serially (it timed out in
both modes).

`python3 scripts/dev/pr_ready.py --base cda8d6a0 --only tests.test_league_boards tests.test_wrap_live tests.test_assets tests.test_assets_missing tests.test_private_assets_ci tests.test_ledger_others tests.test_ledger_wide tests.test_ledger tests.test_ledger_push tests.test_waiver_rules tests.test_waiver_streams`:

    gate: PASS | numpy: Ran 374 tests in 64.850s OK | no numpy: Ran 374 tests in 66.135s OK
    docs: PASS | missing lines and tokens: 0
    merge: PASS | no conflicts with cda8d6a0

Against today's origin/main (aff95206, 35 commits past this branch's base cda8d6a0, moved while this task ran):
`merge: PASS | no conflicts with origin/main`; docs_check reports 84 missing lines, all 84 in BACKLOG.md, all lines
main added after cda8d6a0 (`git diff --stat cda8d6a0 origin/main -- BACKLOG.md`: 93 insertions). This branch never
touches BACKLOG.md, so the merge keeps them; against the branch's own base the docs line is PASS (above). Not merged
here (workers never merge).

`tests.test_page`, the whole module (`tests/run_smoke.py --set all --workers 3 tests.test_page`):

    numpy: Ran 144 tests in 1146.687s (3 workers; selected 144) OK (skipped=1)
    no numpy: Ran 144 tests in 1314.991s (3 workers; selected 144) OK (skipped=1)

## PM review (2 Jan 2027): the fresh checker's three gaps

Steps that ran on Opus because Fable was limited: none.

1. **Primary recorded as PASS with part of (b) unmet: accepted, record corrected.** The registry now carries a
   corrected result line (verdict "inconclusive", 3 of 4 checks, superseding the first) and the summary above says
   so. The code fix is right (no-argument `pregame_dir()` works, warning gone on 12 of 12 boards); what is missing is
   only the sight of a pre-lock build writing `.cache/pregame_matchups`. The PM's pre-lock offline build could not
   run (disk: 5.2 GB free, snapshot 5.3 GB). Open.
2. **"Owner lines not in owner_decisions.jsonl": accepted, text corrected.** origin/main (aff95206) has 134 lines;
   lines 118 (29 Dec), 127 (30 Dec), 131 (1 Jan) and 132 (2 Jan) are the ones the brief cites. The work already
   followed them; only the statement was wrong.
3. **pr_ready docs FAIL against today's origin/main: not a fault of the branch.** The 84 lines are BACKLOG.md lines
   main added after the fork. On a throwaway detached worktree with origin/main (aff95206) merged into this branch
   (the branch itself is not merged: this job never merges), pr_ready on the 10 touched offline suites gives:

       gate: PASS | numpy: Ran 279 tests in 28.308s OK (skipped=11) | no numpy: Ran 279 tests in 29.472s OK (skipped=11)
       docs: PASS | missing lines and tokens: 0
       merge: PASS | no conflicts with origin/main

   (skipped=11: that worktree has no private assets.) The chief of staff's integration merge gives the same tree.

**Switches.** None touched: `git diff origin/main...HEAD --stat` has no switch file, no model code, no data/ file,
no data/models, no workflow. data/blend_switch.json and data/own_switch.json are as on main.
