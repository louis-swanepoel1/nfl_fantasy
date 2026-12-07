# WR QB-change lean: independent review

Branch `claude/wr-qb-lean` (40375a9..01b99de), reviewed 7 Dec 2026 against origin/main. Builder's report:
`reports/research_wr_qb_lean.md`.

## Verdict

**Approve.** The evaluation is honest and reproduces exactly. Serving matches testing, the tests catch both
deliberate breaks, and the gate passes. No code fixes were needed. One low-severity scope note (finding 4) is for the
chief of staff.

## 1. Evaluation

- **Re-run:** `python3 scripts/dev/wrqb/lean_eval.py` takes 2 s. Every number matches the report: 13,068 rows, 1,286
  QB-change rows, control exactly +0.00% everywhere, and the primary at pooled +0.08% (z 2.7), 6/6 seasons, 2026
  +0.26% (z 2.7), QB-change rows +0.95% (z 2.5), starters +1.35% (z 1.0). The script's own assert ("the code's
  served number equals the primary on every row") passes with the branch's `QB_LEAN_POS`.
- **Identical rows:** base and candidate are scored on one mask: graded rows from 2021–26 with both the shipped
  number and the champion present. The SE is paired and clustered by team-game (`common2.evaluate`).
- **Point-in-time:** the flag comes from `qb_good_delta`, `q_swap` and `om_newqb`. Each is built from
  `qb_context.expected_starter`, which uses the depth chart before kickoff, that week's pre-game report (Out or
  Doubtful skips him) and earlier games only. It is never the QB who actually started. The walk-forward numbers
  (`blend-train` wf/WR.json.gz) are point-in-time, as earlier rounds established.
- **Same flag in test and serve:** `common2.affected("qb_change")` is the same rule as `blend_model.qb_change`
  (|delta| ≥ 0.08, `q_swap` = 1, `om_newqb` = 1). The test serves through `blend_model.lean_weight_for` itself.
- **Registration:** the script was committed first (40375a9, 23:06:57). The outputs are timed 23:08:39 and the code
  commit 23:08:43. Two edits followed registration:
  - a `serve()` fix, so the base stays `("TE",)` once the code has WR (without it the base would equal the
    candidate);
  - the assert that the code as wired serves the tested primary.
  - Neither changes the weights or the primary. 0.5 is TE's existing `QB_LEAN_W`, so there was little room to choose
    it. The two-minute gap cannot rule out an unrecorded earlier run, but nothing suggests one.

## 2. Serving

- **One function:** `Blend.from_members` and `blend_live.finish` both call `lean_weight_for`. `qb_row` is passed only
  for `QB_LEAN_KINDS = ("this",)`, so next week and the neutral game keep the line lean. The QB fields are in
  `ROW_KEEP`, so a fast build gives the same result as a full one (new test `test_wr_fast_equals_full`).
- **Live statuses:** live rows take Sleeper's status where it is more serious (`merge_live_report`), so a live
  `q_swap` can fire before the nflverse report rules. TE already works this way, and it matches the project's status
  rule, so this is not new.
- **Locked or kicked-off players:** the mechanism is unchanged. The ledger's pregame entry stands; otherwise the
  matrix is re-run with Sleeper's statuses left out for teams already playing (`_full`/`_refresh_fast`:
  `without_statuses(locked_teams)`), and the lean applies the same way there.
- **Ledger:** `lean` and `median_raw` are already recorded (`model.py:1710`, `ledger.py:88`), so
  `grade_ledger.lean_vs_raw` grades the WR lean separately. The output guard reads `median_raw`, which the lean
  doesn't touch.
- **Page:** the "QB change" chip comes from own_model's `qb_change` factor (`model.adjustments`). The lean pulls the
  served number toward own_model, whose QB layer already prices the change, so the chip's direction and the number
  agree. There is no separate lean line, as for TE.

## 3. Tests and gate

| Break | Result |
|---|---|
| WR removed from `QB_LEAN_POS` | 4 failures (QBLean: registered, weight, recipe_and_finish, wr_fast_equals_full) |
| `QB_LEAN_KINDS = ("this", "next")` | 2 failures (registered, recipe_and_finish) |
| Clean (blend suites) | 221 tests OK |

`python3 scripts/dev/gate.py --no-numpy`: 88 modules, network blocked, numpy hidden, **2,557 tests OK (67
skipped)**, exit 0.

## 4. Findings, by severity

1. **Low: a fallback lets the lean reach later weeks.** `Ctx.skill_ros_live` normally takes next week from
   `next_values`, which has no QB lean. When `next_values` lacks the player (for example, a fast build with no
   cached full build), `later_weeks.later_value` uses this week's mean (`level_v`) in its place. That mean is now
   QB-leaned at WR, so next week and the later weeks inherit the lean, and waivers, trades and Future lineups read
   those weeks through `ros_live`. The same fallback already carries this week's lines and TE's lean, and it only
   runs on a degraded path. It isn't clearly a bug, so it was left alone. A tidier stand-in would be `median_raw`,
   the mean before the lean; that change belongs to `later_weeks`, not this round.
2. **Info:** the "a new team" subset is −3.72% (z −2.1), but on only 30 fringe rows with no starters. It isn't a bar.
3. **Info:** QB-change starters are still about 2.6 points high after the lean, and that bias belongs to own_model.
   The builder records it for the research queue.
4. **Housekeeping:** a full `unittest discover` run modifies `reports/challenger_log.json`, a test side effect that
   predates this branch. Revert it before committing.

## Fixes

None. No clear bug was found in the diff.
