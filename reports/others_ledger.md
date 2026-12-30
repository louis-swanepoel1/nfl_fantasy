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
