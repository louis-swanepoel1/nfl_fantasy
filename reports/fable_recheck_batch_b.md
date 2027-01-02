# Fable re-check, batch B (2 Jan 2027)

Scope: every measured claim of five items whose steps ran on Opus (PRs 172, 174, 175, 176, 177), re-run on Fable
from origin/main 49b42b3d. Findings only: no code, switch, workflow or test changed.

- **Model:** this task (t1, items 1 and 2) ran on Fable 5.2 (`claude-fable-5-2`).
- **Not in owner_decisions.jsonl:** the re-check itself. Worktree and origin/main copies are both 101 lines, 0 with
  "limit resets". Source is the project brief, owner 29 Dec 2026: "For the work completed on opus, if a fable check
  can ensure accuracy on what opus did, I want it to run when the limit resets". The chief of staff should add it.
- **No MAE, no pick-right:** no model arm. `protocol.verdict`, seasons and seeds are not exercised (0 seeds, nothing
  refits). None is claimed.
- **Pre-registered:** `reports/registry/fable_recheck_b_20270102.jsonl` (commit cc9820c0), primary `all_five_hold`.
- **Classes:** CONFIRMED, CORRECTED, OVERTURNED, CAN'T CHECK, as the registry fixes them.
- Times are SAST (UTC + 2); UTC beside each cron. Check time: 2 Jan 2027 13:17 SAST (11:17 UTC).

## 1. On-time builds (PR 172, merged 30 Dec 00:29 SAST)

Opus steps: all four run records (`grep -il 'on opus' reports/runs/on-time-builds/*.json` = plan, t1-board,
t2-train-docs, t3-check). Every row below re-checks an Opus number.

| claim | source file | old | new | class |
|---|---|---|---|---|
| 4 suites, numpy | runs/on-time-builds/r1-t1-board.json, r1-t2-train-docs.json | 156 OK (t1), 174 OK (t2, at merge) | 180 OK | CONFIRMED (+6 on main since: test_build_due 22 → 23, test_ci_gate 47 → 52) |
| 4 suites, numpy hidden | same | 156 / 174 OK (skipped=2) | 180 OK (skipped=2) | CONFIRMED (same +6) |
| tests.test_on_time_builds | same | 25 (t1), 43 (t2, at merge) | 43 | CONFIRMED |
| tests.test_train_workflow | r1-t2-train-docs.json | 62 at merge | 62 | CONFIRMED |
| board slots = the regular crons | reports/on_time_builds.md S1 | 5 | 5 of board.yml's 74 crons | CONFIRMED |
| training slots = its crons | on_time_builds.md S1 | 2 | 2 | CONFIRMED |
| regular firings a week | on_time_builds.md | 19 | 19 (7 + 5 + 1 + 3 + 3) | CONFIRMED |
| timer rows = the workflows' crons | docs/timer_setup.md 62-68 | 7 | 7 of 7 (table below) | CONFIRMED |
| slot_gate accepts the 7 rows | scripts/slot_gate.py `check` | 7 | 7 accepted | CONFIRMED |
| slot_gate rejects a bad slot | on_time_builds.md S1 | 4 bad rejected | 7 of 7 bad rejected | CONFIRMED |
| doc time zone = column typed | docs/timer_setup.md §2, §3.3, table | UTC per job, "UTC (type this)" | same in all 3 places | CONFIRMED |
| cron-job.org has a per-job time zone | docs/timer_setup.md §3.3 | stated | not opened | CAN'T CHECK (no cron-job.org account) |
| mutation: delete the slot job | r1-t1-board.json | FAILED (errors=2) | FAILED (errors=2) | CONFIRMED |
| mutation: decide always builds | r1-t1-board.json | FAILED (failures=7), 25 tests | FAILED (failures=11), 43 tests | CONFIRMED (caught; +18 tests from t2) |
| simulated builds per firing | registry/on_time_builds.jsonl double_count | 19 / 19 = 1.00 | 19 / 19 = 1.00 | CONFIRMED |
| simulated December training | r1-t2-train-docs.json | 10 firings, 1 each | 10, 1 each (test asserts 10) | CONFIRMED |
| live: one build per regular firing | registered bar | none (simulated only) | 10 builds / 10 started firings = 1.00; 0 doubles; 11th not started yet | CONFIRMED |
| live: slot step named "Slot <cron>" | docs/timer_setup.md §4.2 | stated | 10 of 10 regular schedule runs | CONFIRMED |
| timer dispatches arrived | registry lag_dispatch | "not yet measurable" | timer not set up yet: 0 dispatches | CONFIRMED |
| dispatch lateness vs the slot | registry lag_dispatch | none | none (0 dispatches) | CAN'T CHECK (needs the owner's timer) |
| GitHub's cron starts over 1 h late | on_time_builds.md | 33 of 35, median 5 h 13 min | 10 of 10, min 4 h 28, median 6 h 13, max 8 h 26 | CONFIRMED (new window, later than before) |

The 7 timer rows (slot text = a cron in the workflow, exactly, for all 7):

| row | slot | cron in workflow | UTC | SAST | match |
|---|---|---|---|---|---|
| Board 04:10 | `10 4 * * *` | board.yml:112 | 04:10 every day | 06:10 every day | yes |
| Board 16:10 | `10 16 * * 1,2,4,5,6` | board.yml:113 | 16:10 Mon Tue Thu Fri Sat | 18:10 Mon Tue Thu Fri Sat | yes |
| Board Wed 16:10 | `10 16 * * 3` | board.yml:114 | 16:10 Wed | 18:10 Wed | yes |
| Board 01:10 | `10 1 * * 0,4,6` | board.yml:115 | 01:10 Sun Thu Sat | 03:10 Sun Thu Sat | yes |
| Board 22:10 | `10 22 * * 4,5,6` | board.yml:116 | 22:10 Thu Fri Sat | 00:10 Fri Sat Sun | yes |
| Training Tue | `17 13 * 9-12 2` | train_blend.yml:18 | 13:17 Tue, Sep-Dec | 15:17 Tue, Sep-Dec | yes |
| Training Wed | `17 13 * 9-12 3` | train_blend.yml:21 | 13:17 Wed, Sep-Dec | 15:17 Wed, Sep-Dec | yes |

Rejected: `10 4 * * 1`, `15 * * * *`, `10 4 * * * ` (trailing space), empty, `38,53 16 * * 0` (a team-news cron), a
training slot sent to board.yml, a board slot sent to train_blend.yml.

Live, main, 30 Dec 00:29 SAST to 2 Jan 13:17 SAST (all `schedule`; no slot dispatch):

| firing (UTC) | firing (SAST) | started (SAST) | late (min) | build |
|---|---|---|---|---|
| Wed 30 Dec 04:10 | Wed 06:10 | Wed 13:45 | 455 | success |
| Wed 30 Dec 16:10 | Wed 18:10 | Thu 00:01 | 351 | success |
| Thu 31 Dec 01:10 | Thu 03:10 | Thu 09:53 | 403 | success |
| Thu 31 Dec 04:10 | Thu 06:10 | Thu 14:08 | 478 | success |
| Thu 31 Dec 16:10 | Thu 18:10 | Thu 23:49 | 340 | success |
| Thu 31 Dec 22:10 | Fri 00:10 | Fri 04:38 | 269 | success |
| Fri 1 Jan 04:10 | Fri 06:10 | Fri 14:36 | 506 | success |
| Fri 1 Jan 16:10 | Fri 18:10 | Sat 00:06 | 357 | **failure** at "Browser smoke test (gate)" (run 53206863324) |
| Fri 1 Jan 22:10 | Sat 00:10 | Sat 04:38 | 268 | success |
| Sat 2 Jan 01:10 | Sat 03:10 | Sat 09:39 | 390 | success |
| Sat 2 Jan 04:10 | Sat 06:10 | not started at 13:17 (7 h 07 so far) | - | - |

- Firings 11, runs started 10, build jobs 10 (9 success, 1 failure), builds per started firing 1.00, doubles 0.
- `workflow_dispatch` runs on main since the merge: 1 (Fri 1 Jan 02:02 SAST, no slot input, slot job skipped).
  Slot dispatches: 0. The dedupe has never run against a real dispatch.
- Training since the merge: 1 schedule run (Wed 30 Dec 22:17 SAST for the 15:17 slot, 420 min late), success.
- New fact for item 5's task: the Fri 18:10 SAST build failed in the smoke test and nothing rebuilt that slot.

Commands:
```
python3 -m unittest tests.test_on_time_builds tests.test_build_due tests.test_ci_gate tests.test_train_workflow
PYTHONPATH=<nonp> python3 -m unittest (same four)
python3: slot_gate.regular_slots / train_slots / check on each doc row's slot and 7 bad slots; build_due.crons
scratch export (git archive HEAD): sed -i '295,317d' .github/workflows/board.yml; then the four suites
scratch export: decide() returns (True, ...) first; then the four suites; both files restored, 180 OK again
gh api 'repos/louis-swanepoel1/nfl_fantasy/actions/workflows/board.yml/runs?branch=main&per_page=100' (pages 1-3)
gh api repos/louis-swanepoel1/nfl_fantasy/actions/runs/<id>/jobs?filter=latest&per_page=100 (26 runs since the merge)
gh api 'repos/louis-swanepoel1/nfl_fantasy/actions/workflows/train_blend.yml/runs?branch=main&per_page=30'
```

**Verdict, item 1: confirmed.** 19 confirmed, 0 corrected, 0 overturned, 2 can't check (no cron-job.org account;
the owner's timer isn't set up, so 0 dispatches to time).

Section 2 and sections 3 to 5 follow.
