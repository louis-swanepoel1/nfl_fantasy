# The other teams' boards in the private ledger again (others ledger)

Owner, 30 Dec 2026: "Record them in the second build (Recommended)". Since board parity (PR 175, reports/board_parity.md
sections 7.1 and 8 item 3) the owner's run builds only the owner's board and records the ledger; the other 11 boards are
built afterwards by the second publish (others.yml, `build_board.py --others-only`), which wrote no wide-ledger rows. So
the free agents the other boards show, their start/sit calls, K/DEF priced weeks, FAAB, derive tables and per-team weights
were no longer recorded. Pre-registration: reports/registry/others_ledger_20261230.jsonl (primary `combined_equivalent`).

Miss size (MAE against actual fantasy points) and pick-right on close pairs are unchanged by construction: no model or
decision code moves and the owner's board bytes are unchanged (check (e) below). protocol.verdict has no MAE arm to judge
here and no season-by-season table applies.

## 1. Task 1: the second build's wide rows and the merge

**What the second build writes.** `build_board.others_only` starts a `ledger_wide.Collector(..., owner_board=False)` on
the others' Ctx (`build_board.others_wide`), hands it every board through `LB.build_others(..., on_board=add_board)` and
writes `data/ledger_wide_others.json` (`ledger_wide.LEDGER_WIDE_OTHERS`, git-ignored, never deployed: it carries factor
tables) with `build_board.write_others_wide`: Collector.doc's format plus `weights`, `"source": "others"`, the owner's
roster id and the boards counted, stamped at write time (after the last board, so a row whose kickoff passed during the
build is never recorded). The old file is removed at the start of every run; a collector or write failure leaves no file;
others_only still exits 0 and still never writes data/board.json, data/ledger_board.json, data/ledger_wide.json, signals,
usage or the owner's data/boards file.

**Decision: the others' doc carries only what add_board contributes**, not the rostered players' base rows or earlier
entries. The owner's step already writes every rostered player and every earlier entry from the owner's values; the
second build adds exactly what pre-parity's other boards added: their shown free agents (full rows), each team's start/sit
call and slot for its own players, a rostered K/DEF's priced weeks, FAAB, derive tables and drops, plan counts and weights.
The hook in ledger_wide is small: with `owner_board=False` the Collector collects nothing of the owner's (no owner board,
no base or earlier rows, no claims), and add_board takes the model switch from the first board when it has none (the
owner path always has one, so its output is unchanged). Earlier entries (prior ids) are therefore not passed.

**The merge.** `python scripts/ledger.py update-others data/ledger_wide_others.json <ledger_dir>`
(`ledger.update_others`): no record for the doc's week -> nothing written, a `::warning::` line, exit 0 (the owner records
first; a record is never created without the owner's). Otherwise, as one build of all 12 boards would have recorded it:
- entries the owner's latest build wrote (`published_at == rec["last_build"]`) gain the other boards' shown marks after the
  owner's (a union; the owner's marks stay first and unchanged), plan counts and plan boards summed, a K/DEF's priced
  weeks (`ledger._apply_others`), and the other teams' start/sit calls and slots (`suggested_at` = the others' doc);
- free agents only the other boards show are new entries through `update_league` (one method: kicked off, or made at or
  after kickoff, never written; frozen stays frozen; `published_at` = the others' generated_at);
- derive: FAAB filled for teams the owner's board doesn't list, the other teams' `teams` rows, block gains and trending
  adds over the union, realised points for the players the merged tables name; weights for the other teams. These are
  filed under the owner's latest build, which they complete (`ledger._put_completed`: a rewrite of that build that brings
  a value back to the copy kept before it drops the rewrite);
- never touched: `players`, the signals file, `decisions`, `matchups`, the owner's derive `teams` row and weights.

**The seam on the owner's next run.** `update_league` rewrites every free agent with the owner's marks only, so the other
teams' marks, plan counts and K/DEF weeks would vanish until the second build's next merge (and for good when that merge
lands after kickoff). Pre-parity, builds that skipped the other boards (all but 04:10, Wednesday 16:10 and merges) erased
them the same way; with the second build after every owner run they are now restored each time. Kept anyway (smallest
change): the merge stores its contribution in `rec["others"]`, and `ledger.update` re-applies it to the owner's fresh
entries (`_apply_others`), recording what it added in `rec["others_added"]` so the next merge on that build takes it off
first and never counts twice. The owner's `players` and owner-keyed entries are byte-identical to main's output; a
record without `others` (no merge yet) is written exactly as main writes it.

**Results (primary `combined_equivalent`, tests/test_ledger_others.py, 12-team fixture, owner roster 11).**

| Check | Result | Test |
|---|---|---|
| (a) every free agent the other boards show, roster `fa`, with its marks | pass | `CombinedEquivalent.test_owner_then_others_equals_one_combined_build`, `OthersOnlyBuild.test_others_only_writes_every_free_agent_the_other_boards_show` |
| (b) league (timestamps aside), derive and weights equal one combined build | pass | `CombinedEquivalent.test_owner_then_others_equals_one_combined_build`; after the owner's next build and the next merge: `test_next_owner_build_keeps_the_others_marks_then_the_next_merge_matches` |
| (c) players, signals, decisions, owner's derive row, weights and marks unchanged | pass | the same, `test_signals_file_untouched_and_merge_is_idempotent`, `OwnerKeyed.test_owner_rows_in_the_others_doc_are_never_written` |
| (d) point in time: nothing at or after kickoff written, frozen stays | pass | `PointInTime.test_kicked_off_rows_never_written_and_frozen_stays` |
| (e) owner's data/board.json bytes, main vs branch | pass: board.json, boards/11.json, teams.json, signals.json, ledger_board.json and ledger_wide.json byte-identical (board.json md5 ab46517e...) | scripts/dev/boards.py build --teams 11, FAST_BUILD=1, snapshot of 29 Dec, clock 2026-12-29T18:00Z, origin/main 7618b016 vs this branch |

The others-only file test fails on origin/main 7618b016's build_board.py ("data/ledger_wide_others.json not written").
No record -> nothing written, warning (`NoRecord`); broken or missing doc -> exit 0 (`NoRecord.test_cli_exits_zero_on_broken_or_missing_doc`);
collector or write failure, or a failed gather, leaves no stale file (`OthersOnlyBuild`). Mutations, each failing a test:
replacing the shown marks instead of the union; writing owner ids (rows, derive row, weights); dropping the carry on the
owner's next run; dropping the undo on a second merge; ignoring kickoff in the merge.

Left for task 2: others.yml (the merge step after the second publish, workflow_run on main only, LEDGER_TOKEN in that
step's env only), the push helper with retry, `tests.test_ledger_others` in board.yml's gate list, CLAUDE.md and
rules_detail.md wording.

## 2. Task 2: the push and the wiring

Miss size (MAE) and pick-right on close pairs: unchanged by construction (CI wiring only; no model, decision or board
code moves). No season table applies.

**The push helper** (`scripts/ledger_push.py`, standard library): `python3 scripts/ledger_push.py --dir ../ledger
--message "..." [--remote URL] [--tries 5] [--backoff 1] -- <update command>`. No `LEDGER_TOKEN`, no checkout or no
command: one `::warning::` line, nothing run, nothing pushed, exit 0. Otherwise: run the update, `git add -A`, commit
(nothing new -> exit 0), push `ledger:ledger` to the private repo (token in the URL, checkout's extraheader cleared). A
rejected push fetches the branch, `git reset --hard FETCH_HEAD`, re-runs the update on top, commits and pushes again
(backoff 1, 2, 4, 8 s); if that fetch itself fails, the next attempt pushes the same local commit again without re-running the update (PM review fix; `test_5b_failed_fetch_after_a_rejection_pushes_the_same_commit_again`); never `--force`, never a `+` refspec. Out of tries: `::warning::`, exit 0. Every output line goes
through `redact` (the token value and any `x-access-token:...@` become `***`); the URL is never printed.

**Why not "fetch-rebase-retry like the existing step":** the existing owner step pushed once, with no retry; and a text
rebase of a JSON week file conflicts. With a second writer, an others push landing first would make the owner's push fail
non-fast-forward and lose that build's owner records, so the owner's step uses the same helper (owner first: no delay
unless a push is rejected).

**What the build wrote into the ledger folder survives a retry.** The owner's build writes files into `../ledger` itself
(trade values history, ADP history) before the record step, which commits them with `git add -A`. A plain reset would drop
them on a retry, so the helper snapshots the folder's changes before the update command and puts them back after the
reset; a file the other writer also changed keeps the other writer's copy, with a warning
(`test_2b_a_file_the_other_writer_also_changed_keeps_its_copy`).

**Wiring.**
- board.yml `Record predictions in the ledger`: same main-only `if:`, continue-on-error, message format and no-token
  warning; the add/commit/push lines replaced by `ledger_push.py -- python scripts/ledger.py update data/ledger_board.json
  ../ledger`. `tests.test_ledger_others` and `tests.test_ledger_push` added to the offline gate.
- others.yml: `Check out the prediction ledger` before the build (workflow_run only, data cache hit, continue-on-error;
  board.yml's pattern, but it never starts a new branch and writes no `LEDGER_UNRECORDED`, so the other teams' pages get
  no ledger warning); `LEDGER_DIR: ../ledger` on the build step; `Record the other teams' rows in the ledger` right after
  the build (workflow_run only, data cache hit, continue-on-error, no id, token in its env only) running
  `ledger_push.py -- python scripts/ledger.py update-others data/ledger_wide_others.json ../ledger`. Right after the
  build so the merge time stays close to the doc's time (fewer rows lost to kickoff); continue-on-error so Assemble site
  and the deploy never wait on its failure. Permissions unchanged (contents: read).
- On a pull request board.yml calls others.yml (workflow_call), where `github.event_name` is `pull_request`, so neither
  ledger step runs. `data/ledger_wide_others.json` is never copied into `_site` (Assemble site copies only
  `data/boards/*.json` and `teams.json`; run in `test_others_assemble_site_never_copies_the_wide_file`).

**Diagnostics** (registry lines `push_retry`, `token_scope`; tests/test_ledger_push.py, one deterministic run, no seeds):

| Check | Result | Test |
|---|---|---|
| push_retry (1) clean run, one commit | pass | `PushRetry.test_1_clean_run_pushes_one_commit` |
| push_retry (2) competing push kept, linear, ours re-applied on top | pass | `PushRetry.test_2_competing_push_is_kept_and_ours_reapplied_on_top`, `test_2b_...` |
| push_retry (3) no token: warning, exit 0, nothing run or pushed | pass | `PushRetry.test_3_no_token_runs_nothing_and_pushes_nothing` |
| push_retry (4) token never printed (git error with it in the URL) | pass | `PushRetry.test_4_token_never_printed` |
| push_retry (5) all rejected: warning, exit 0, <= tries pushes, never forced | pass | `PushRetry.test_5_every_push_rejected_warns_and_never_forces`, `test_helper_code_has_no_force_and_no_plus_refspec` |
| push_retry (5b, PM review) rejected push then failed fetch: same commit pushed again, records kept | pass (fails on 36278a4c's helper) | `PushRetry.test_5b_failed_fetch_after_a_rejection_pushes_the_same_commit_again` |
| token_scope: workflow_run only, continue-on-error, token reach, no echo/set -x/printenv/env dump, no forced push, main-only owner step, gate list, no wide file in _site | pass; 20 deliberate breakages each caught | `TokenScope.*` |

The open item in reports/board_parity.md section 8 item 3 (the other boards' ledger rows) is closed by this project
(sections 1 and 2 here).

Open: with `LEDGER_DIR` set, the other boards now read the ledger's pre-kickoff entries for kicked-off players and the
pre-lock matchup, as the owner's board does (parity); before, their build had no ledger and recomputed.

## 3. PM review (30 Dec 2026, on Opus: the Fable call failed; owner 26 Dec "Carry on on Opus (Recommended)")

Miss size (MAE) and pick-right on close pairs: unchanged by construction (no model, decision or board code moves; owner's
board bytes identical, check (e)). PRIMARY combined_equivalent (pass/fail, 1 seed, no refit): PASS; diagnostics
push_retry and token_scope: PASS. protocol.verdict has no MAE arm here, so no season table. Switches touched: none.

Fresh checker's gap, closed: after a rejected push, a failed fetch made the next attempt re-run the update, find nothing
new over the unpushed local commit and exit with "nothing new to record", dropping the build's records. The helper now
keeps a flag and pushes that commit again on the next attempt. Regression test 5b (a hook that rejects the first push,
the first fetch forced to fail) fails on the old helper (`2 != 1` update calls) and passes now.

Steps run on Opus because Fable was limited: PM plan (others-ledger r1) and this PM review. The 30 Dec and 29 Dec owner
decisions are followed from the brief; they are not yet lines in reports/owner_decisions.jsonl.
