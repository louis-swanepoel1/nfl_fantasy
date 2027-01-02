# Fable re-check, batch B (2 Jan 2027)

Scope: every measured claim of five items whose steps ran on Opus (PRs 172, 174, 175, 176, 177), re-run on Fable
from origin/main 49b42b3d. Findings only: no code, switch, workflow or test changed.

- **Model:** this task (t1, items 1 and 2) ran on Fable 5.2 (`claude-fable-5-2`). So did t2 (items 3, 4) and t3 (item 5, summary).
- **Not in owner_decisions.jsonl:** the re-check itself. Worktree and origin/main copies are both 101 lines, 0 with
  "limit resets". Source is the project brief, owner 29 Dec 2026: "For the work completed on opus, if a fable check
  can ensure accuracy on what opus did, I want it to run when the limit resets". The chief of staff should add it.
- **No MAE, no pick-right:** no model arm. `protocol.verdict`, seasons and seeds are not exercised (0 seeds, nothing
  refits). None is claimed.
- **Pre-registered:** `reports/registry/fable_recheck_b_20270102.jsonl` (commit cc9820c0), primary `all_five_hold`.
- **Classes:** CONFIRMED, CORRECTED, OVERTURNED, CAN'T CHECK, as the registry fixes them.
- Times are SAST (UTC + 2); UTC beside each cron. Check time: 2 Jan 2027 13:17 SAST (11:17 UTC).

## Summary

What changed from the previous round and why: New re-check round; numbers in tables, no prose (chief of staff).
All three tasks ran on Fable 5.2 (`claude-fable-5-2`). Counts are the five diagnostics in the registry.

| item | PR | claims checked | confirmed | corrected | overturned | can't check | verdict |
|---|---|---|---|---|---|---|---|
| 1 on-time builds | 172 | 21 | 19 | 0 | 0 | 2 | confirmed |
| 2 private assets | 174 | 26 | 22 | 0 | 2 | 2 | OVERTURNED on one cause (2 rows) |
| 3 board parity r2 | 175 | 16 | 9 | 1 | 1 | 5 | OVERTURNED on one claim |
| 4 others' ledger r1 | 176 | 12 | 9 | 0 | 0 | 3 | confirmed |
| 5 faster smoke r1 | 177 | 20 | 15 | 4 | 0 | 1 | corrected, nothing overturned (1 flag) |
| **all five** | | 95 | 74 | 5 | 3 | 13 | **primary all_five_hold: FAIL** (3 rows overturned, 2 causes) |

Overturned: back to the owner
- **Item 2 (PR 174), 2 rows, 1 cause.** On a checkout with no `data/models` folder `tests.test_assets` fails 1 of 16, so the offline gate fails (4705 tests, failures=1; recorded 4667 OK). The suite is in board.yml's OFFLINE_TESTS: a failed asset fetch would stop the deploy instead of falling back. Not seen live (3 of 3 fetches got 34 files).
- **Item 3 (PR 175), 1 row.** The fallback store for pre-kickoff win chances is never written: `league_boards.pregame_dir()` raises AttributeError in 6 of 6 CI builds; the warning shows on 12 of 12 live boards.

Corrected (the item's bar still holds)
| item | what | old | new |
|---|---|---|---|
| 3 | others' deploy lag B, median | about 6.5 min (estimate) | 4.85 min (max 6.1; 4 second deploys) |
| 5 | guard command, local | 349.8 s median of 2 | 573.7 s median of 3 (730.6, 573.7, 532.3), shared machine |
| 5 | breaks command, local | 327.9 s, 25 of 25 | 445.5 s, 26 of 26 |
| 5 | speed-up ratio | 6.44x | 3.93x (old before 2,252 s / new after 573.7 s; before not re-measured) |
| 5 | CI smoke step before | 2,010 to 2,497 s | 1,961 to 2,389 s |

Flagged, not classed overturned (chief of staff to rule)
- Item 5's local bar (under 600 s) is not reproduced like for like: another job used 0.8 to 4 of the 4 CPUs in every run. First two runs' median 652.2 s (over); median of 3 573.7 s (under); CI 14 of 14 under 600 s, max 597 s.
- One main build failed at the smoke step (run 53206863324, 2 Jan 00:06 SAST): a real page fault, fixed by PR 179.
- Item 5's known gap is still open: a "Bench slot" header passes the smoke test.
- origin/main moved from 49b42b3d to cda8d6a0 (PRs 180 to 182) during task 3; every number here is at 49b42b3d.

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

## 2. Private assets (PR 174, merged 30 Dec 01:31 SAST)

Opus steps: all four run records (`grep -il 'on opus' reports/runs/private-assets/*.json` = plan, t1-assets-tool,
t2-missing-fallback, t3-workflows-remove). Every row below re-checks an Opus number.

| claim | source file | old | new | class |
|---|---|---|---|---|
| tests.test_assets, assets present | runs/private-assets/r1-t1-assets-tool.json | 16 OK both modes | 16 OK / 16 OK | CONFIRMED |
| tests.test_assets_missing, assets present | r1-t2-missing-fallback.json | 21 OK both modes | 21 OK / 21 OK | CONFIRMED |
| tests.test_private_assets_ci, assets present | r1-t3-workflows-remove.json | 17 | 17 OK / 17 OK | CONFIRMED |
| tests.test_ledger_push.TokenScope | reports/others_ledger.md:124 (PR 176) | pass | 5 OK / 5 OK | CONFIRMED |
| TokenScope: 20 breakages each caught | others_ledger.md:124 (PR 176) | 20 of 20 | not redone here | CAN'T CHECK (out of budget; item 4's task) |
| `assets.py check`, assets present | scripts/assets.py | in place | exit 0, "all 19 expected in place (34 files)" | CONFIRMED |
| MANIFEST entries | reports/private_assets.md:71 | 17 | 17 | CONFIRMED |
| asset files and size | private_assets.md:71 | 34 files, 2.79 MB | 34 files, 2,790,016 bytes = 2.79 MB | CONFIRMED |
| none tracked on origin/main | private_assets.md:202 | 0 of 34 | 0 of 34 (`git ls-tree -r origin/main`); 34 of 34 git-ignored | CONFIRMED |
| none in a Pages upload | private_assets.md P2/P5 | 0 | 0 of 34 (`_site` = index.html, board.json, boards/, teams.json, usage.json; board.yml 569-578, others.yml 207-243) | CONFIRMED |
| none in a run-report upload | private_assets.md P5 | 0 | 0 (only `.cache/blend/train_weekly.json`, train_blend.yml:358) | CONFIRMED |
| private repo is private | private_assets.md | private | `private: true` (gh api) | CONFIRMED |
| fetch, CI without the secret | r1-t1-assets-tool.json | exit 0, `::warning::` | exit 0, "::warning::assets not fetched (LEDGER_TOKEN secret missing)" | CONFIRMED |
| same, `--strict` | r1-t1-assets-tool.json | exit 1 | exit 1 | CONFIRMED |
| fetch, repo unreachable | r1-t1-assets-tool.json | exit 0 soft, strict 1 | exit 0 "(repo unreachable)", strict 1 | CONFIRMED |
| fixture board with no assets | r1-t3-workflows-remove.json | builds, 16 warnings | builds, exit 0, 12 players, 16 warnings (15 file lines + 1 line-estimate line) | CONFIRMED |
| replay board with no assets | r1-t2-missing-fallback.json | builds, 18 warnings incl. "RB/WR/TE numbers use the earlier model this build" | not run | CAN'T CHECK (needs a network build; the brief bars it). Its unit tests pass (BlendMissing 3 of 3) |
| asset suites on a tree with no assets | r1-t2-missing-fallback.json | all OK, skips only | test_assets_missing 21 OK (skipped=2); test_private_assets_ci 17 OK (skipped=3); **test_assets 16, FAILED (failures=1)** | **OVERTURNED** |
| whole gate on a tree with no assets, numpy hidden | r1-t2-missing-fallback.json | 4667 OK (skipped=233), 0 failures | 4705 tests, **FAILED (failures=1, skipped=241)**, exit 1, 405 s; the 1 failure is the test_assets test above | **OVERTURNED** (same cause; +38 tests and +8 skips are main's since) |
| redaction tests | tests/test_assets.py | pass | test_redact, test_token_never_printed, test_no_branch_and_ci_without_token: 3 OK | CONFIRMED |
| token in the fetch step's log | private_assets.md P3 | 0 | 0 of `ghp_`, `github_pat_`, `x-access-token` in 11 lines (run 53267402429) | CONFIRMED |
| token in the whole build log | private_assets.md P3 | 0 | `ghp_` 0, `github_pat_` 0; `x-access-token` 2, both the workflow's own text `x-access-token:${LEDGER_TOKEN}`; value shown as `***` | CONFIRMED |
| fetch seconds, local bare repo | registry/private_assets.jsonl fetch_seconds | 0.3, 0.3, 0.3 (1.8 MB packed) | 0.3, 0.3, 0.3 (1.8 MB packed), 34 files byte-identical | CONFIRMED |
| fetch seconds in CI | private_assets.md:289 ("well under 30") | not measured | 0.9, 0.5, 0.6 s by the tool (median 0.6); step 1, 0, 1 s | CONFIRMED (new number) |
| CI fetch step outcome | private_assets.md:289 | expected success | success in 3 of 3, "assets: fetched 34 files, 2.8 MB" | CONFIRMED |
| board built with the blend | private_assets.md:289 | no fallback line | 0 "private assets not fetched", 0 "earlier model this build" in 3 of 3 logs | CONFIRMED |

The overturned row, in numbers:

- A fresh checkout has no `data/models` folder (nothing under it is tracked). Then
  `tests.test_assets.NoteWritten.test_prints_for_manifest_paths_only` fails: 1 of 16.
- With an empty `data/models` folder made by hand the same suite is 16 OK. So the old "OK" was measured on a tree
  that still had the folder (files removed, folder kept).
- Effect: `tests.test_assets` is in board.yml's `OFFLINE_TESTS` (line 255), run at line 355 before the build. If the
  fetch ever soft-fails in CI (secret expired, private repo down), the gate fails and nothing deploys.
- What still holds: the fetch step exits 0 with its warning, and the board itself builds without assets (16 warnings).
  The registered bar "a build without assets still builds with a warning" holds for the build, not for the workflow.
- Not seen live: 3 of 3 latest main builds fetched all 34 files.

Also new (not a claim, no class): outside CI with no token, `assets.py fetch` tries the plain GitHub URL. In this
session that fetched all 34 files in 0.6 s, because the session's own GitHub sign-in covers the private repo.

Latest 3 main runs with a finished build (all commit a747589d):

| run | event | started (SAST) | fetch step | tool's line | blend fallback lines | ledger |
|---|---|---|---|---|---|---|
| 53267402429 | schedule | Sat 2 Jan 09:39 | success, 1 s | 34 files, 2.8 MB, 0.6 s | 0 | recorded (attempt 1 of 5) |
| 53236910283 | schedule | Sat 2 Jan 04:38 | success, 0 s | 34 files, 2.8 MB, 0.5 s | 0 | recorded (attempt 1 of 5) |
| 53224210300 | push | Sat 2 Jan 02:39 | success, 1 s | 34 files, 2.8 MB, 0.9 s | 0 | recorded (attempt 1 of 5) |

Commands:
```
python3 -m unittest tests.test_assets | tests.test_assets_missing | tests.test_private_assets_ci | tests.test_ledger_push.TokenScope (each with numpy and with PYTHONPATH=<nonp>)
python3 scripts/assets.py check; assets.files(), assets.MANIFEST; git ls-tree -r --name-only origin/main; git check-ignore
scratch export (git archive HEAD, git init): python3 scripts/assets.py check  -> exit 1, 19 lines
  env -u LEDGER_TOKEN GITHUB_ACTIONS=true python3 scripts/assets.py fetch [--strict]
  env -u LEDGER_TOKEN ASSETS_URL=<no such repo> python3 scripts/assets.py fetch [--strict]
  PYTHONPATH=<nonp> python3 -m unittest tests.test_assets (then mkdir data/models and again)
  PYTHONPATH=<nonp> python3 -m unittest $OFFLINE_TESTS (the 192 modules of board.yml 236-256)
  model.build_board(fixtures.inputs(with_waivers=True / False)), numpy hidden
local bare repo of the 34 files: ASSETS_URL=<bare> python3 scripts/assets.py fetch --root <new dir>, 3 times
gh api repos/louis-swanepoel1/nfl_fantasy/actions/jobs/<build job id>/logs (3 runs); gh api repos/louis-swanepoel1/nfl_fantasy_ledger
```

**Verdict, item 2: overturned on one claim, back to the owner.** 22 confirmed, 0 corrected, 2 overturned (one cause: the gate fails by 1 test on a checkout with no assets), 2 can't check. The other numbers hold:
34 files, 2.79 MB, 0 public, 0.3 s local, 0.5-0.9 s in CI, token never printed.

Sections 3 to 5 and the summary follow from the later tasks.

## 3. Board parity round 2 (PR 175)

Task t2 (items 3 and 4) ran on Fable 5.2 (`claude-fable-5-2`). Check time: 2 Jan 2027 13:36 SAST (11:36 UTC).
Opus marker: `grep -il 'on opus'` hits only `r2-plan.json` (the PM plan step); the three task records name no model, so every measured claim is re-checked.
No MAE or pick-right: no model arm, 0 seeds, nothing refits; none claimed.

| claim | source file | old | new | class |
|---|---|---|---|---|
| The suites pass, numpy and numpy hidden | `r2-r2-t1/t2/t3*.json` | PASS | 12 modules, 482 tests, OK in both modes (list below) | CONFIRMED |
| Test counts of the narrow gates | `r2-r2-t1-schedule.json`, `r2-r2-t2-fields.json` | 244, 259 | not comparable: the records don't list the modules behind 244 and 259 | CAN'T CHECK |
| Owner's start to upload at most round 1's p90 (bar 2,967 s, class main) | `board_parity.jsonl` `two_publishes` (1) | to be measured on CI | 958 / 1,164 / 1,187 / 1,238 / 2,842 s; over the bar 0 of 5 | CONFIRMED |
| `pages-main` held at most 60 s longer at p90 | same, (1); `separate_workflow` `hold_change_s_main` 0 | 0 s | 0 s in 5 of 5 (holds 976 to 2,876 s; round 1 p90 3,034 s) | CONFIRMED |
| Others' lag B at most 10 min median (full builds) | same, (2); `separate_workflow` `B_min_est` | about 6.5 min, estimated | 4.85 min median, 6.1 max (4 second deploys); counting the held-back run as over 14 min, median 4.9 | CORRECTED |
| B with trades open | `B_min_est_trades_open` | about 9.5 min | Week 17, trade window closed in all 5 runs | CAN'T CHECK |
| Local timings | `r2-r2-t1-schedule.json` | owner-only 134 s, plain 160 s, others-only 153 s | snapshot gone (below). CI instead: owner build step 195 / 250 / 313 / 409 / 1,889 s; others build step 203 / 217 / 237 / 241 / 307 s | CAN'T CHECK |
| Owner's board byte-identical under `--owner-only` (local) | same | identical | `nextw` slimmed snapshot gone (40 KB left); `deliveryon/snap` is 5.3 GB, `boards.py` copies it, 4.5 GB free | CAN'T CHECK |
| 11 of 11 other boards identical under `--others-only` (local) | same | 11 of 11 | same reason | CAN'T CHECK |
| Owner's board unchanged in the second site (`cmp` in others.yml) | `others.yml` line 218 | by test | `cmp` ran and passed in 5 of 5 runs | CONFIRMED |
| Second deploy never replaces a newer owner board | `two_publishes` (4), `others_gate.py` | by test | guard skipped 1 of 5 (run 53290335980: "skip: newer run 53289858239 builds or deployed a newer owner board"); 0 wrong deploys | CONFIRMED |
| `deploy-others` works from `workflow_run` (open point of the partial task) | `r2-r2-t1-schedule.json` | open | 4 of 4 tried succeeded, 0 failures, 0 error lines | CONFIRMED |
| Every other board on every build | `two_publishes` (3) | 11 of 11, no "skipped:" row | 11 boards in 5 of 5 runs; live `teams.json` 0 "skipped:" rows | CONFIRMED |
| Other boards carry the Wrap (row 24; blocked shipping in task 1) | `r2-r2-t2-fields.json`, `r2-r2-t3-page-docs.json` | fixed | live 13:35 SAST: wrap keys the same on 12 of 12 boards (`live, prev, season, week`) | CONFIRMED |
| One others run costs at most 10 billed minutes | `deploy_lag.OTHERS_RUN_MIN` | 10 | 7 to 8 (check 1 + others 5 to 6 + deploy 1) | CONFIRMED |
| Row 6: without the ledger, pre-kickoff win chances come from a store beside `.cache/boards` that pre-lock builds write; "No shared warning fired" | `r2-r2-t2-fields.json` | works, 0 warnings (local) | the store is never written: 6 of 6 CI builds log "pre-kickoff win chances not kept (AttributeError: 'NoneType' object has no attribute 'parent')"; 12 of 12 live boards warn "Pre-kickoff matchup odds unreadable (AttributeError)" | OVERTURNED |

Cause of the overturned row, reproduced on a clean export of this commit: `league_boards.pregame_dir()` with no argument always raises.
`pregame_dir(store=None)` passes `None` to `_store`, which maps only the `_STORE` sentinel, so `None.parent` fails (`scripts/league_boards.py` lines 59-60, 100-102).
Both callers pass no argument (`scripts/build_board.py` lines 139 and 528); the tests pass a folder, so they stay green.

Tests, numpy / numpy hidden (all OK): `test_build_due` 23/23, `test_ci_gate` 52/52, `test_dev_tools` 52/52, `test_league_boards` 28/28, `test_ledger` 20/20, `test_ledger_wide` 45/45, `test_public_board` 18/18, `test_season_guard_tell` 38/38, `test_trades` 39/39, `test_train_workflow` 62/62 (skipped=2 hidden), `test_wrap_live` 62/62, `test_on_time_builds` 43/43.
`tests.test_stale_board`, `test_wrap_for_roster`, `test_build_status_breaks` named in the records are not modules (classes inside other suites or the browser test).

The latest 5 main `board.yml` runs that deployed, each with its `others.yml` run (all full builds, `FAST_BUILD: 0`; no team-news build among them, so the fast class is not measured):

| board run | event | start to upload s (bar 2,967) | owner deploy end (SAST) | others run | others' end (SAST) | B min (bar 10) | hold s | hold change s (bar 60) |
|---|---|---|---|---|---|---|---|---|
| 53288585160 | push | 958 | Sat 2 Jan 13:22:13 | 53290335980 | 13:26:13 built, deploy held back by the guard | not deployed (4.0 to the build's end) | 976 | 0 |
| 53267402429 | schedule | 1,238 | Sat 2 Jan 10:01:22 | 53269525870 | 10:06:12 | 4.8 | 1,270 | 0 |
| 53236910283 | schedule | 1,164 | Sat 2 Jan 04:58:00 | 53238923797 | 05:02:53 | 4.9 | 1,195 | 0 |
| 53224210300 | push | 1,187 | Sat 2 Jan 02:59:41 | 53226419930 | 03:05:48 | 6.1 | 1,211 | 0 |
| 53139352508 | schedule | 2,842 | Fri 1 Jan 15:24:22 | 53144668222 | 15:28:52 | 4.5 | 2,876 | 0 |

- B: median 4.85 min, max 6.1 (n = 4 deployed). Start to upload over p90: 0 of 5 (closest 2,842 s, 96% of the bar; its build step took 1,889 s). Hold change at p90: 0 s.
- Held-back run: at 13:35 SAST the site had the owner's board of 13:11 and the others' of 10:01 (3 h 10 min older); run 53289858239 was still building.
- `deploy_lag.py` has one baseline class for main (p90 2,967 s), no full/fast split.
- Not the latest 5: run 53206863324 (Fri 1 Jan, failed at the smoke test) made no deploy; its others run 53209703485 read `built=false` and skipped. Four more others runs had every job skipped.

What task 1 (partial) left open, and where it stands on main:
- Other boards' Wrap empty on fast builds: closed (row above).
- B to be measured on CI: closed here (4.85 min).
- github-pages accepting a `workflow_run` deploy: closed (4 of 4).
- The wide ledger losing the others' free agents: PR 176 (section 4).
- Sleeper league calls made live in `--others-only`, and the mild cache race: still open, not measured.

Commands:
```
python3 -m unittest tests.<module>  (each of the 12, with numpy and with PYTHONPATH=<nonp>)
gh api repos/louis-swanepoel1/nfl_fantasy/actions/workflows/{board,others}.yml/runs
gh api repos/louis-swanepoel1/nfl_fantasy/actions/runs/<id>/jobs > b_<id>.json | o_<id>.json
python3 scripts/dev/parity/deploy_lag.py b_<id>.json --others o_<id>.json   (5 pairs)
gh api repos/louis-swanepoel1/nfl_fantasy/actions/jobs/<job id>/logs   (6 build, 5 others, 4 deploy-others, 2 check)
curl https://louis-swanepoel1.github.io/nfl_fantasy/data/{board,teams}.json, data/boards/<id>.json (11)
clean export: python3 -c "import league_boards as LB; LB.pregame_dir()"  -> AttributeError
```

**Verdict, item 3: overturned on one claim, back to the owner.** 9 confirmed, 1 corrected (B 6.5 min estimated, 4.85 measured), 1 overturned (row 6's store is never written; all 12 boards show a warning), 5 can't check.
The three registered bars hold: start to upload 0 of 5 over 2,967 s, hold change 0 s against 60, B 4.85 min against 10.

## 4. Others' ledger round 1 (PR 176)

Opus marker: only `r1-plan.json` carries the words; both task records name no model, so every measured claim is re-checked.
No MAE or pick-right: no model arm, 0 seeds, nothing refits; none claimed.

| claim | source file | old | new | class |
|---|---|---|---|---|
| `tests.test_ledger_others` | `r1-r1-t1-merge.json` | 10 tests, numpy-free | 10 OK / 10 OK (numpy / hidden) | CONFIRMED |
| `tests.test_ledger_push`, PushRetry 5 checks | `r1-r1-t2-push.json`, `others_ledger_20261230.jsonl` `push_retry` | 5 of 5 (8 tests named) | 14 OK / 14 OK; PushRetry 9 tests (8 named + `test_5b`), 5 of 5 checks pass | CONFIRMED |
| TokenScope, 20 breakages each caught | `token_scope` | pass, 20 | 5 tests OK; 2 redone on the real workflow files: each FAILED (failures=2) | CONFIRMED |
| Five mutations of the merge each fail a test | `others_ledger.md` section 1 | each fails | 2 redone: owner ids written FAILED (failures=1), kickoff ignored FAILED (failures=1) | CONFIRMED |
| Owner's step records on main | `board.yml` line 550 | wired | "ledger: recorded" in 5 of 5 deployed builds (4 of the latest 5 runs; the 5th failed before the step) | CONFIRMED |
| Second build records on main | `others.yml` line 186 | wired | "ledger: recorded" in 5 of 5 runs that ran | CONFIRMED |
| Push needs no retry in normal running; warnings | `ledger_push.py` | none measured | "attempt 1 of 5" in 10 of 10; `ledger_push` warnings 0 | CONFIRMED |
| Token never printed | `push_retry` check 4 | by test | 0 token strings in 18 job logs (22 lines show the literal `${LEDGER_TOKEN}`, no value) | CONFIRMED |
| Linear history, both writers kept | `push_retry` check 2 | by test | last 30 commits: 0 merges, every parent is the commit before; last 5 cycles 5 "Ledger update" + 5 "Ledger others", alternating; update numbers 20 to 24 in order | CONFIRMED |
| Owner's files byte-identical, main vs branch | `r1-r1-t1-merge.json` (e) | identical | snapshot of 29 Dec: same reason as section 3 | CAN'T CHECK |
| The others-only file test fails on origin/main 7618b016 | same | fails | not re-run (out of budget) | CAN'T CHECK |
| Full gate counts | both records | 4806, 4829 | not re-run here (task 1 ran the full gate: 4705 on an export with no assets) | CAN'T CHECK |

Mutations (scratch export with the 34 private files copied in; each file restored, suites OK again after):

| mutation | suite | result | failing tests |
|---|---|---|---|
| owner ids written: fresh rows, derive row and weights guards removed | `test_ledger_others` | FAILED (failures=1) | `test_owner_rows_in_the_others_doc_are_never_written` |
| derive row guard alone / weights guard alone | same | FAILED (failures=1) each | same test |
| `_pre_kickoff` always true | same | FAILED (failures=1) | `test_kicked_off_rows_never_written_and_frozen_stays` |
| others.yml record step without `continue-on-error` | `test_ledger_push.TokenScope` | FAILED (failures=2) | `test_the_workflows_hold_every_rule`, `test_each_deliberate_breakage_fails` |
| board.yml record step no longer main-only | same | FAILED (failures=2) | same two |

The latest main runs (record step `if`: board.yml not a pull request and on main; others.yml `workflow_run` and a cache hit):

| run | workflow | event | should record | step | "ledger: recorded" | the line's counts |
|---|---|---|---|---|---|---|
| 53288585160 | board | push | yes | success | yes, attempt 1 of 5 | week 17: 14 players, 1 frozen; 216 more league-wide (14 frozen); 2.11 MB; update #24 |
| 53267402429 | board | schedule | yes | success | yes, attempt 1 of 5 | same counts; 2.07 MB; update #23 |
| 53236910283 | board | schedule | yes | success | yes, attempt 1 of 5 | same counts; 2.03 MB; update #22 |
| 53224210300 | board | push | yes | success | yes, attempt 1 of 5 | same counts; 1.99 MB; update #21 |
| 53206863324 | board | schedule | no: the smoke test failed first | skipped | no | none; 0 ledger commits from it |
| 53139352508 | board | schedule | yes | success | yes, attempt 1 of 5 | 215 more league-wide; 1.93 MB; update #20 |
| 53290335980 | others | workflow_run | yes | success | yes, attempt 1 of 5 | others' boards (11) folded in; 216 league-wide, 66 free agents |
| 53269525870 | others | workflow_run | yes | success | yes, attempt 1 of 5 | same |
| 53238923797 | others | workflow_run | yes | success | yes, attempt 1 of 5 | same |
| 53226419930 | others | workflow_run | yes | success | yes, attempt 1 of 5 | same |
| 53144668222 | others | workflow_run | yes | success | yes, attempt 1 of 5 | 215 league-wide, 65 free agents |

- Totals: board 5 of 5 that should record; others 5 of 5; retries used 0 of 10; warnings 0; token strings 0.
- Two others runs between them (53228870395, 53228364812) had every job skipped: nothing to record.
- Ledger repo `louis-swanepoel1/nfl_fantasy_ledger` was readable. A force push can't be seen from the commit list; the unbroken parent chain and update numbers 20 to 24 show none lost.
- Sampled "Ledger others" commits change `2026/week_17.json`: +184 −14, +4,543 −2,203, +4,887 −2,359 lines.

New, no class (not recorded claims):
- In 5 of 5 second builds the log says "others' wide ledger rows: 0 players from 11 boards". Marks and counts still reach the ledger (line changes above); whether 0 rows is right in Week 17 is not checked.
- On an export with no private assets, 6 of 10 `test_ledger_others` tests skip, and both merge mutations pass unseen there.
- Removing the owner-id guard on the fresh rows alone, or on the start/sit loop alone, fails no test (failures=0 each).

Commands:
```
python3 -m unittest tests.test_ledger_push | tests.test_ledger_others  (numpy and PYTHONPATH=<nonp>)
scratch export (git archive HEAD), 34 asset files copied in: 7 mutations, python3 -m unittest <suite> after each
gh api repos/louis-swanepoel1/nfl_fantasy/actions/jobs/<job id>/logs   (the same 18 logs as section 3)
grep -E 'gh[pousr]_[A-Za-z0-9]{20,}|github_pat_|x-access-token:[^$*@{]{8,}@' log_*.txt   -> 0
gh api "repos/louis-swanepoel1/nfl_fantasy_ledger/commits?sha=ledger&per_page=30"; .../commits/<sha> (4)
```

**Verdict, item 4: confirmed.** 9 confirmed, 0 corrected, 0 overturned, 3 can't check. "ledger: recorded" in 10 of 10 runs that should record, each on attempt 1 of 5.

## 5. Faster smoke round 1 (PR 177, on main since 30 Dec 14:26 SAST)

Opus steps: plan, t1-timing, pm-review (`grep -il 'on opus' reports/runs/faster-smoke/*.json`); t2 and t3 name no
model. Every measured claim is re-checked; "Opus" marks the ones an Opus step measured or re-stated.
This task (t3) ran on Fable 5.2 (`claude-fable-5-2`). Checked 2 Jan 2027, 13:40 to 14:35 SAST, at 49b42b3d.

| # | claim | source file | old | new | class |
|---|---|---|---|---|---|
| 1 | test ids in the two page modules | runs/faster-smoke/r1-t3-score-docs.json; pm-review (Opus) | 141 | 143 | CONFIRMED (+2 on main, PR 178: 1 guard, 1 break) |
| 2 | guard set | same | 116 | 117 | CONFIRMED (+1: `test_projection_under_the_score_when_opened`) |
| 3 | breaks set | same | 25 | 26 | CONFIRMED (+1: `test_projection_shown_on_a_closed_played_row_fails_the_smoke_test`) |
| 4 | overlap / missing | same | 0 / 0 | 0 / 0 (143 unique ids, 0 loader failures) | CONFIRMED |
| 5 | test_smoke_split + test_ci_gate + test_private_assets_ci, numpy hidden | r1-pm-review.json (Opus) | 85 OK | 85 OK (16 + 52 + 17); numpy 85 OK | CONFIRMED |
| 6 | guard command, local wall time (bar: under 600 s) | r1-t3-score-docs.json; registry faster_smoke | 343.5, 356.0; median 349.8 s | 730.6, 573.7, 532.3 s; median of 3 = 573.7; first two = 652.2 | CORRECTED, flagged (machine shared: table below) |
| 7 | guard result and skips | same | 116 OK (skipped=2) | 117 OK (skipped=2) in 3 of 3 runs; the same two skips | CONFIRMED |
| 8 | breaks command, local | same | 327.9 s, 25 of 25 | 445.5 s, 26 of 26 | CORRECTED (+36%; no bar on it; longest test 405.5 s, old 318) |
| 9 | speed-up ratio | same | 6.44x (2,252 / 349.8) | 3.93x = old before 2,252 / new after 573.7 | CORRECTED (the before is not re-measured: main no longer runs it) |
| 10 | CI smoke step before, 5 runs | r1-t1-timing.json (Opus) | 2,010 to 2,497 s | 1,961 to 2,389 s (5 successful main builds before the merge; 2,222 and 2,389 match) | CORRECTED (other window of runs; the point stands) |
| 11 | pre-deploy smoke step in CI under 600 s | registered bar (no CI number recorded) | none | last 5: 418 / 466 / 481 s (min / median / max); all 14 since the merge: 389 / 470 / 597, 14 of 14 under 600 | CONFIRMED (margin 3 s at the max; 3 of 14 over 580) |
| 12 | smoke-breaks job runs and passes on push | board.yml 734-761; r1-t2 | new job | 3 of 3 push runs success: job 371 / 436 / 505 s; skipped on the 11 schedule and dispatch runs (its `if`) | CONFIRMED |
| 13 | deploy needs build only | r1-pm-review.json (Opus); board.yml 626 | `needs: build` | `needs: build` | CONFIRMED |
| 14 | both smoke jobs on pull_request and push | r1-t3-score-docs.json; board.yml | yes | yes (lines quoted below) | CONFIRMED |
| 15 | no failure, timeout or flake from the parallel runner | r1-t1-timing.json (Opus) | 0 in 911 node calls | local 0 in 4 runs (377 test runs); CI 14 smoke steps: 13 pass, 1 real page fault | CONFIRMED |
| 16 | a visible "slot" makes the guard fail | r1-t3-score-docs.json (4) | exit 1, 111 failures | `test_full_board` alone fails: light/dark week and about say "slot" | CONFIRMED (1 test re-run, not the whole 111-failure run) |
| 17 | unmarking a break test fails test_smoke_split | r1-t3-score-docs.json | fails | FAILED (failures=1) | CONFIRMED |
| 18 | nothing weakened in tests/ | r1-t3-score-docs.json (3) | 25 `@on_purpose` + import lines only | 7618b016..8299ba61: test_page +25, test_week_timing_page +2, 0 lines removed; 0 `.mjs` changes | CONFIRMED |
| 19 | gap: a "Bench slot" header passes the smoke test | r1-pm-review.json (Opus); faster_smoke_timing.md 115 | open | still open: `test_full_board` OK (6.8 s) with the header changed | CONFIRMED (the stated fact; no fix) |
| 20 | full pr_ready gate | r1-t3-score-docs.json (5) | 4,822 OK both modes | not re-run | CAN'T CHECK (out of budget) |

Row 6, local runs (4 shared CPUs, `REQUIRE_BROWSER=1`, `OPENBLAS_NUM_THREADS=1`, 4 workers, one at a time):

| run | start SAST | wall s | result | load start → end | other jobs on the machine |
|---|---|---|---|---|---|
| guard 1 | 13:40 | 730.6 | 117 OK (skipped=2) | 5.65 → 15.16 | another job's browser smoke suite (4 + 3 workers) the whole run |
| guard 2 | 14:00 | 573.7 | 117 OK (skipped=2) | 4.57 → 11.25 | one process at 80% of a core from minute 3 |
| guard 3 | 14:10 | 532.3 | 117 OK (skipped=2) | 9.77 → 11.29 | 1 to 2 processes, 0.8 to 1.6 cores, all 8 samples |
| breaks | 14:19 | 445.5 | 26 OK | 9.45 → 11.97 | 2 processes, 1.1 to 1.7 cores, all 7 samples |
| old guard (t3) | 30 Dec | 343.5, 356.0 | 116 OK (skipped=2) | to 6.62, 5.89 | not recorded |

- No run here had the machine to itself, so 349.8 s is not reproduced (+52% to +109%). Sum of per-test seconds: 2,921 / 2,295 (runs 1, 2).
- The bar: 2 of 3 local runs under 600 s; CI, the deploy path itself, 14 of 14 under 600 s. Classed CORRECTED on that.
- The other reading, for the chief of staff: the registered measure was the median of 2 runs; the first two here give 652.2 s, over the bar.

Row 11 and 12, CI (last 5 completed main builds; `gh api .../actions/runs/<id>/jobs`):

| run | start SAST | event | smoke step s | build job s | build start → deploy end s | smoke-breaks |
|---|---|---|---|---|---|---|
| 53288585160 | 2 Jan 13:05 | push | 442 (117 OK, skipped=1) | 965 | 976 | success, 505 s (26 OK in 456.6 s) |
| 53267402429 | 2 Jan 09:39 | schedule | 481 (116 OK, skipped=1) | 1,245 | 1,259 | skipped (schedule) |
| 53236910283 | 2 Jan 04:38 | schedule | 466 | 1,175 | 1,187 | skipped (schedule) |
| 53224210300 | 2 Jan 02:39 | push | 418 (116 OK, skipped=1) | 1,198 | 1,211 | success, 371 s (25 OK in 343.4 s) |
| 53206863324 | 2 Jan 00:06 | schedule | 475, FAILED (failures=1, skipped=1) | 1,413 | no deploy | skipped (schedule) |
| min / median / max | | | 418 / 466 / 481 | 965 / 1,198 / 1,413 | 976 / 1,199 / 1,259 (4 deployed) | 371 / 436 / 505 (3 push runs since the merge) |

- All 14 builds since the merge, smoke step: 389, 404, 408, 418, 442, 466, 466, 474, 475, 481, 489, 584, 593, 597 s. Before: median 2,356 s, so about 5.0x in CI.
- Run 53206863324 is the failure item 1 noted: `test_live_board_if_built`, "no Auto-subs card" on the built board (a week with no game). A real page fault the guard caught; PR 179 (a747589d) fixed it and the next 4 builds pass. Not a runner fault.
- CI breaks step 343 s → 457 s between the two push runs (25 → 26 tests; the longest test sets the time).

board.yml lines (49b42b3d):
```
196:  push:
197:    branches: [main]
200:  pull_request:
544:        run: python tests/run_smoke.py --set guard --workers 0 tests.test_page tests.test_week_timing_page
626:    needs: build
735:    if: github.event_name == 'pull_request' || github.event_name == 'push'
761:        run: python tests/run_smoke.py --set breaks --workers 0 tests.test_page tests.test_week_timing_page
```
The build job has no event filter (its `if` reads only the gate and slot jobs, both skipped on push and pull_request).

New, no class:
- origin/main moved to cda8d6a0 (PRs 180 to 182) while this task ran; test_page.py grew 214 lines there. Counts above are at 49b42b3d.
- The breaks job does not run on schedule or dispatch builds (11 of 14 since the merge), as designed.

Commands:
```
python3: smoke_split.load([...]); select(tests, 'guard' | 'breaks'); ids vs reports/runs/faster-smoke/timing.json
python3 -m unittest tests.test_smoke_split tests.test_ci_gate tests.test_private_assets_ci   (numpy and PYTHONPATH=<nonp>)
REQUIRE_BROWSER=1 python tests/run_smoke.py --set guard --workers 0 tests.test_page tests.test_week_timing_page   (3 runs)
REQUIRE_BROWSER=1 python tests/run_smoke.py --set breaks --workers 0 tests.test_page tests.test_week_timing_page  (1 run)
gh api "repos/louis-swanepoel1/nfl_fantasy/actions/workflows/board.yml/runs?branch=main&status=completed&per_page=30"
gh api repos/louis-swanepoel1/nfl_fantasy/actions/runs/<id>/jobs (19 runs); .../actions/jobs/<job id>/logs (6)
scratch export (git archive HEAD): header "Bench slot" | "Your lineup slots" | one @on_purpose removed, then
  REQUIRE_BROWSER=1 python3 -m unittest tests.test_page.Page.test_full_board | tests.test_smoke_split
git diff --stat 7618b016 8299ba61 -- tests/
```

**Verdict, item 5: corrected, nothing overturned.** 15 confirmed, 4 corrected, 0 overturned, 1 can't check. Corrected: local guard time 349.8 → 573.7 s on a shared machine (one run 730.6 s); breaks 327.9 → 445.5 s; ratio 6.44x → 3.93x; CI before 2,010-2,497 → 1,961-2,389 s.

## PR-ready lines (task 3)

`python3 scripts/dev/pr_ready.py --only tests.test_on_time_builds tests.test_build_due tests.test_ci_gate tests.test_train_workflow tests.test_assets tests.test_assets_missing tests.test_private_assets_ci tests.test_ledger_push tests.test_ledger_others tests.test_smoke_split` (2 Jan 14:30 SAST):

```
gate: PASS | numpy: Ran 274 tests in 31.318s OK | no numpy: Ran 274 tests in 30.144s OK (skipped=2)
docs: FAIL | missing lines and tokens: 50
merge: PASS | no conflicts with origin/main
```

- docs FAIL is not this report: origin/main moved to cda8d6a0 while the task ran, and its new docs lines (PRs 180 to 182) are not on this branch. `python3 scripts/dev/docs_check.py --base 49b42b3d` (the base this round is pinned to): "missing lines and tokens: 0". No other doc was edited.

## Project manager's review (2 Jan 2027, Fable 5.2)

**Verdict: primary `all_five_hold` FAIL.** 95 claims: 74 confirmed, 5 corrected, 3 overturned (2 causes), 13 can't check. No MAE or pick-right exists (no model arm; `protocol.verdict`, seasons and seeds not exercised, 0 seeds). Steps that ran on Opus this round: none.

Re-run by the project manager at origin/main cda8d6a0 (main moved 49b42b3d → cda8d6a0 during the round; both overturned causes are still there):

| check | command | result |
|---|---|---|
| item 3, store never written | `cd scripts && python3 -c "import league_boards as LB; LB.pregame_dir()"` | `AttributeError: 'NoneType' object has no attribute 'parent'`; `pregame_dir(store=None)` passes None to `_store`, which maps only the `_STORE` sentinel (origin/main lines 59-60, 100-102) |
| item 2, gate needs the assets | origin/main `tests/test_assets.py` 134-143; board.yml line 255 | `note_written(ROOT/data/models)` must print, which fails with no `data/models` folder; `tests.test_assets` is in OFFLINE_TESTS (the fresh checker's export of cda8d6a0: 16 tests, failures=1; 16 OK after `mkdir data/models`) |
| scope | `git diff --name-only origin/main...HEAD` | 6 files, all under `reports/`; nothing in scripts/, data/, index.html, .github/ |
| registration order | registry timestamps | registered 11:13:01 UTC (13:13 SAST), first result 11:31:20 UTC (13:31 SAST) |

Rulings on the flags
- **Item 5 local guard time stays CORRECTED, not overturned.** The registered bar is the pre-deploy smoke under 600 s, which runs in CI: 14 of 14 CI smoke steps since the merge are under 600 s (389 / 470 / 597 s). The local runs (730.6, 573.7, 532.3 s) shared 4 CPUs with another job and are not like for like. Margin is thin: 3 of 14 CI steps over 580 s, 3 s at the max; PR 178 added 2 tests since. Listed under open issues.
- **Item 2 is OVERTURNED as classed**, though not seen live (3 of 3 CI fetches got all 34 files): the registered bar is "build without assets still builds with a page warning and exit 0", and in CI the offline gate runs before the build.
- **Item 3 is OVERTURNED as classed**: a stated fact (the fallback store is written) is false in 6 of 6 CI builds, and 12 of 12 live boards carry the warning.

Fresh checker: no gaps; its full gate, numpy hidden, 4847 tests OK (skipped=104). Its `docs: FAIL | 50` is main's new lines (PRs 180-182) against a branch based on 49b42b3d; `docs_check --base 49b42b3d` gives 0 and this branch edits no rules file.

Switches: none touched. `data/blend_switch.json`, `data/own_switch.json` and every module constant are unchanged from main.

Owner decision not yet recorded: the 29 Dec re-check quote is in neither copy of `reports/owner_decisions.jsonl` (worktree 101 lines, origin/main 102, 0 matches); the chief of staff should add it. Not added here: the file records owner answers and this job reports findings only.

Open, for the owner and the backlog (nothing fixed here: the brief bars code changes)
1. `league_boards.pregame_dir()` default argument (item 3): one-line fix plus a test that calls it with no argument.
2. `tests.test_assets` on a tree without assets (item 2): make the test independent of the folder, or have the failed-fetch path skip it, so a failed fetch falls back as designed.
3. CI smoke margin (item 5): max 597 s against 600.
4. Item 4, no class: "others' wide ledger rows: 0 players from 11 boards" in 5 of 5 second builds; 6 of 10 `test_ledger_others` tests skip without private assets.
5. Item 1: the cron-job.org timer is not set up (0 slot dispatches); GitHub's own cron ran 268 / 373 / 506 min late (min / median / max), 10 of 10 over 1 h.
6. Can't check, 13 rows: listed per item above.
