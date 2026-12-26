# Next week's WR number on this week's model: the re-check on version 21

Owner, 26 Dec 2026: "Re-check, then on (Recommended)" (`reports/owner_decisions.jsonl`, line 81 on
`origin/claude/derive-constants`, commit 22a50e9f; not yet in main's copy): re-run next week's WR number from this
week's model on top of version 21 after the WR carry-over merges; switch on (WR only) in its own PR if it still
passes. Registered before any version-21 score: `reports/registry/next_week_wr_on_20261226.jsonl` (commit bc7d52b9),
idea `next_week_only_wr_v21`, primary `this_week_recipe_at_plus1_wr_v21`. It is a confirmation of the WR result in
`reports/future_next_week.md` (test A), not a new idea.

**Status: all three tasks done and reviewed. Result: PASS (no season guard needed). On this branch
`data/next_week_switch.json` has WR true, RB and TE false. One thing is open: the switch's wiring is not in main yet
(it rides in open PR 151), so this branch is not a switch-only PR until that merges. See "PM review".**

## Result

**PASS. On version 21, next week's WR number from this week's model still misses by less and still picks the right
player more often than what the board serves today. The gain is a little smaller than on version 20 and clears all
four registered bars; no season is clearly worse, so no season guard.**

Same 7,943 graded WR next-week games (2021-26), none lost or gained; the no-change control scores exactly 0.

| WR, next week | Version 21 (this run) | Version 20 (first run) |
|---|---|---|
| **Miss size** (MAE vs actual fantasy points, median basis) | **0.32% smaller** (z 3.45): 4.791 -> 4.775 points | 0.34% smaller (z 3.67): 4.794 -> 4.778 |
| **Pick-right on close pairs** | **+0.80 points** (z 2.08): 51.75% -> 52.55% of 34,463 pairs | +0.99 points (z 2.51), 34,598 pairs |
| Five-week sum (mean basis) | +0.21% (z 4.17) | +0.22% (z 4.32) |
| Starters (top 24 on the control): miss size / close pairs / sum | +0.28% (z 1.59) / +0.54 pts (z 0.87) / +0.27% (z 3.10) | +0.32% (z 1.82) / +0.55 pts (z 0.79) / +0.27% (z 3.23) |
| Seasons won or tied on miss size | 6 of 6 | 6 of 6 |
| `protocol.verdict` | adopt, **small-win path** (pooled +0.33%, z 3.53, seasons equal) | adopt, small-win path (+0.35%, z 3.76) |
| Expected realised gain (small win x 0.15) | about **+0.05%** of next week's miss size | about +0.05% |
| Result | **PASS** | PASS |

- **Miss size is better in all six seasons** (2026, one season among six: +0.44%, z 1.75).
- **Close pairs are better in five of six seasons; 2026 is slightly worse** (-0.58 points, z -0.81, inside noise;
  it was +0.50 on version 20). The pooled bar (c) reads the pooled z, 2.08, and passes.
- The gain is small: the 2-SE path fails only on size (0.33% is under the 0.5% floor). It is a small win, kept
  while pooled z stays at 1 or more.
- The switch moves 16.5% of WR next-week numbers by half a point or more (21.4% for starters), 0.2% by two points.

**What this allows.** Per the owner's line ("Re-check, then on (Recommended)", 26 Dec 2026): `data/next_week_switch.json`
WR true in its own PR; RB and TE stay false. Task 3 set it ("Switch-on" below).

## Season by season (2026 is one season among six)

| Season | Rows | Miss size v21 | Miss size v20 | Close pairs v21 (pts) | Close pairs v20 | Five-week sum v21 | Five-week sum v20 |
|---|---|---|---|---|---|---|---|
| 2021 | 1,484 | +0.38% (z 1.4) | +0.39% (z 1.46) | +2.11 (z 2.3) | +1.89 (z 1.97) | +0.14% (z 1.07) | +0.14% (z 1.02) |
| 2022 | 1,394 | +0.36% (z 1.77) | +0.44% (z 2.18) | +2.07 (z 2.0) | +2.26 (z 2.31) | +0.02% (z 0.23) | +0.04% (z 0.35) |
| 2023 | 1,441 | +0.47% (z 2.41) | +0.44% (z 2.3) | +0.17 (z 0.17) | +0.89 (z 0.77) | +0.35% (z 2.88) | +0.33% (z 2.8) |
| 2024 | 1,377 | +0.12% (z 0.58) | +0.12% (z 0.55) | +0.13 (z 0.16) | +0.26 (z 0.35) | +0.17% (z 1.62) | +0.18% (z 1.65) |
| 2025 | 1,413 | +0.21% (z 0.92) | +0.22% (z 0.97) | +0.56 (z 0.61) | +0.17 (z 0.2) | +0.30% (z 2.42) | +0.31% (z 2.5) |
| 2026 | 834 | +0.44% (z 1.75) | +0.51% (z 1.91) | -0.58 (z -0.81) | +0.50 (z 0.39) | +0.31% (z 2.01) | +0.39% (z 2.47) |
| **Pooled** | 7,943 | **+0.32% (z 3.45)** | +0.34% (z 3.67) | **+0.80 (z 2.08)** | +0.99 (z 2.51) | +0.21% (z 4.17) | +0.22% (z 4.32) |

Lowest season z on miss size: 0.58 (2024). No season is below z -2 on any of the three losses.

By build week, version 21 (version 20 in brackets):

| Build weeks | Rows | Miss size | Close pairs (pts) | Five-week sum |
|---|---|---|---|---|
| 3-6 | 2,652 | +0.29% (z 1.81) [+0.36%, z 2.27] | +0.30 (z 0.45) [+1.07, z 1.90] | +0.24% (z 3.42) |
| 7-12 | 3,564 | +0.46% (z 3.23) [+0.45%, z 3.20] | +0.97 (z 1.73) [+0.93, z 1.40] | +0.21% (z 3.51) |
| 13-15 | 1,727 | +0.10% (z 0.50) [+0.10%, z 0.48] | +1.27 (z 1.46) [+1.00, z 1.07] | +0.14% (z 1.20) |

Other cuts on version 21: non-starters +0.34% (z 3.11, 6,557 rows); week +1 on the mean basis +0.56% (z 5.94; was
+0.59%, z 6.26); the five-week sum on player-builds that have a graded next week +0.25% (z 4.16, 7,943).

## The four bars (registered rule, `protocol.RULE` season-guard-r3-2026-12-25)

| Bar | Reading | Verdict |
|---|---|---|
| (a) `protocol.verdict` on miss size, starters as the subset | adopts, small-win path: pooled +0.33% (z 3.53), 6 of 6 seasons won or tied (4 needed), starters z 1.59; 2-SE fails on size only; registry: the pre-registered primary | pass |
| (b) `protocol.season_guard` on miss size's seasons | state "none": no season below z -2, no guard entry needed | pass |
| (b, `score_a.py`'s stricter reading: any season below z -2 blocks) | none | pass |
| (c) close pairs pooled z >= -1 | z 2.08 | pass |
| (d) five-week sum pooled and starters z >= -1 | z 4.17 and 3.10; own_model's own later-week numbers were re-made on version 21, so (d) is confirmed | pass |

**PASS**: the verdict `protocol.verdict` and the registered bars give.

## Rows, control and what moved

- **Rows.** 72,151 frame rows in both runs, the same rows in the same order (player-build, week and actual points
  identical); WR week +1 7,943 in both, 0 lost, 0 gained; WR player-builds 10,165. RB and TE values are the first
  run's (largest difference 0.0); they only complete the frame.
- **Control.** Scores exactly 0 on all three losses; the candidate's weeks +2 to +5 equal the control's exactly.
  The control is built from the version-21 N, neutral game and level, never from the stored `old`; its weeks +2 to
  +5 read the version-21 own_model numbers (61 player-builds gain one, 2 lose it: `2026|8` and `2026|9` for
  00-0040646, 1 next-week row and 1 later row, which read today's value without the 0.30 share, as the frame does
  for any player without one).
- **Starters** are re-ranked on the version-21 control: 1,640 starting player-builds (1,639 before), 65 flags
  changed, 57 of the 7,943 rows; 1,386 starter rows (1,385).
- **Close pairs** are formed on the control, so the set moved: 34,463 pairs (34,598).

## Every variant

| Variant | Role | Result |
|---|---|---|
| `this_week_recipe_at_plus1_wr_v21` | primary | PASS, small-win path; the tables above |
| `wr_v20_stored_reproduces` | diagnostic | Exact: the same code on the first run's frame gives 7,943 rows, miss size +0.344% (z 3.67), close pairs +0.994 (z 2.51), sum +0.216% (z 4.32). This file's build run on the stored version-20 values gives all 13,586 stored WR entries back, every field. A difference on version 21 is the version, not the scorer. |
| `wr_v21_minus_v20_moves` | diagnostic | On the 7,943 graded rows (median basis): today's next-week number moved by 0.127 on average (90th percentile 0.31, largest 0.84; 63.7% by 0.05+, 1.7% by 0.5+); the candidate by 0.093 (0.22, 0.63; 57.5%, 0.2%). Starters: 0.159 and 0.117. Later weeks (mean basis) 0.087. Starter flags changed on 65 of 10,165 player-builds. The switch moves 16.5% of version-21 next-week numbers by 0.5+ (16.8% on version 20). Both arms got slightly better on version 21 (control 4.794 -> 4.791, candidate 4.778 -> 4.775), the control a little more, hence the smaller gap. |
| `wr_v21_on_lean_base` | diagnostic | The three registered losses are identical by construction (at +1 the held lean and today's number are the same; the lean never touches the mean basis). Five-week sum on the median basis: +0.12% (z 2.60) on the lean base, +0.21% (z 4.47) on today's (version 20: +0.13%, z 2.76 and +0.21%, z 4.48). The result does not depend on which later-week method is live. |
| level read as `L_later` | sensitivity, not registered, decides nothing | Identical on miss size, close pairs and sum (+0.322%, +0.801, +0.208%); starters z 1.74. See limits. |

## Limits

- **One departure from the task brief, on the evidence.** The brief said to rebuild the control's `old` "exactly as
  `score_a.build_mix` does for RB", which takes the level from `L_later` up to 2024. At WR the stored control holds
  `L_this` in every season (all 13,586 entries), so that rule would not reproduce the stored WR control. The scorer
  uses `L_this`, proves it gives the stored entries back exactly, and reports the other reading as a sensitivity:
  no registered number moves. The level is read only when next week's number is missing (his bye).
- A confirmation on the same rows as the first run, not fresh data: the two results are not independent evidence.
- Starters alone are positive but inside noise on miss size (z 1.59) and close pairs (z 0.87).
- 2026 close pairs turned slightly negative (z -0.81) and build weeks 3-6 close pairs fell from +1.07 to +0.30;
  both inside noise, neither is a bar.
- Everything in "Version-21 inputs" item 8 still holds: graded rows and actual points come from the version-19
  frame file; five champion-sourced next-week columns were shown version-free, not rebuilt; 2026's own_model
  later-week numbers stop at build week 10 in both versions; the stored P[2..5] in the value files are version 19
  and are never read by this test.
- Not tested here: next week on the build's estimated line (`plus1_estimated_line` of the first run, never run).
- Expected realised gain is about +0.05% of next week's WR miss size: a small, real step, not a visible jump.

## Registry

`reports/registry/next_week_wr_on_20261226.jsonl` (`protocol.registry_table`):

| Idea | Variant | Role | Spec | Registered | Result |
|---|---|---|---|---|---|
| next_week_only_wr_v21 | this_week_recipe_at_plus1_wr_v21 | primary | CONFIRMATION, not a new idea: this re-scores the registered primary this_week_recipe_at_plus1 of idea next_week_only (reports/registry/future_next_week.jsonl, registered 2026-12-26T06:21Z, commit 90b7a182; WR result on version 20: miss size +0.344% z 3.67, close pairs +0.99 points z 2.51, five-week sum +0.216% z 4.32, 7,943 week +1 rows, PASS on the small-win path) at WR ONLY on own_model FIELDS_VERSION 21 (PR 148, the WR carry-over share, merged in main 1e7a2309; version-21 stores on blend-train 79b266bf). Owner, 26 Dec 2026: 'Re-check, then on (Recommended)'. FRAME, CONTROL, CANDIDATE, LOSSES: exactly that registration's (scripts/dev/futuremodel/frame.py and score.py, scripts/dev/futurenext/score_a.py `evaluate`, unedited): rolling origin 2021-26, build weeks 3..15, the WR Blend export refitted as of every (season, w0) by train_blend.fit in a version-21 tree and scored through blend_live.healthy; control = what the board serves today (week +1 = the Blend's next-week value, recipe `later`; weeks +2..+5 today's later-week method), scores exactly 0; candidate = week +1 ONLY replaced by this week's served recipe on next week's own game, no ranks (the frame's P[1]); losses (1) week +1 MAE on the median basis clustered by team-game, (2) pick-right on close pairs at week +1 (scripts/pairwise.py, control values within 10%), (3) the five-week sum on the mean basis with only week +1 changed, clustered by team-season; each pooled, season by season 2021..2026 (six seasons weighted equally, 2026 one season among them), by build-week band and for starters (top 24 WR on the version-21 control at the origin). ROWS: the same graded WR week +1 rows as the version-20 run (7,943); any row lost or gained on version 21 is counted and named, and control and candidate are always scored on identical rows. VERSION-21 INPUTS: every input that differs between version 20 and version 21 at WR is re-made in a version-21 tree (the Blend refits, the matrices' champion columns, N, the neutral game, this week's level, P[1], and own_model's own later-week numbers behind the control's 0.30 share in weeks +2..+5). A file made by the earlier run may be read only where it is shown identical on version 21 (checked column by column and recorded: the store columns and the game of a next-week row, actual points, schedules); no earlier scratch value stands in for a version-21 one. If own_model's own later-week WR numbers cannot be re-made on version 21, bar (d) is 'not confirmed' and the result is not a PASS. RULE (WR only; main's protocol.py as it stands, RULE season-guard-r3-2026-12-25): PASS needs all four: (a) protocol.verdict on loss 1 (per-season paired gains, subset = starters, the sound statement of the first registration) adopts by some path (2-SE and small-win need two thirds of seasons won or tied; sound path pooled and starters z >= -1); (b) the season check on loss 1 through protocol.season_guard: no season below z -2 passes; exactly one (2026 like any other) passes WITH a season-guard entry for it in data/season_guard.json (owner, 25 Dec 2026, 'Adopt as written (Recommended)': one season clearly worse is remembered with a guard, not a veto); two or more block. This replaces score_a.py's bars['b'] (any season blocks), which is stricter than the owner's rule; both readings are reported; (c) close pairs pooled z >= -1; (d) the five-week sum pooled and starters z >= -1. The path, the expected realised gain and every number of the version-20 result beside the version-21 one are reported. CONSEQUENCE: PASS -> data/next_week_switch.json WR true in its own PR (RB and TE stay false); FAIL or not confirmed -> the switch stays off. Nothing is tuned: no constant is chosen here. RB and TE are not re-judged (version 21 changed WR only); their stored values only complete the scorer's frame. | 2026-12-26T15:52:45 | PASS: WR on version 21, 7943 rows, miss size +0.322% (z 3.45), close pairs +0.801 pts (z 2.08), five-week sum +0.208% (z 4.17), starters z 1.59; path small win; season guard none; v20 was +0.344% (z 3.67) |
| next_week_only_wr_v21 | wr_v20_stored_reproduces | diagnostic | DIAGNOSTIC, never adoptable (frame, control and losses as the primary's): the scorer run unchanged on the stored version-20 WR values must reproduce the recorded version-20 WR result to the last digit (7,943 rows, +0.344% z 3.67), so a difference on version 21 is the version, not the scorer. | 2026-12-26T15:52:45 | exact: 7943 rows, miss size +0.344% (z 3.67), close pairs +0.994 (z 2.51), sum +0.216% (z 4.32); build on stored values: 0 of 13586 entries differ |
| next_week_only_wr_v21 | wr_v21_minus_v20_moves | diagnostic | DIAGNOSTIC, never adoptable (frame, control and losses as the primary's): how far version 21 moved the control's and the candidate's week +1 WR numbers (mean, p90, largest absolute move; share moved 0.05+; starter flags changed) and the share of version-21 next-week numbers the switch moves by half a point or more. | 2026-12-26T15:52:45 | control +1 moved mean 0.1268, p90 0.305, max 0.837 (63.7% by 0.05+); candidate mean 0.0925, p90 0.218, max 0.625 (57.5%); starter flags changed 65 of 10165 player-origins; the switch moves 16.5% of v21 next-week numbers by 0.5+ |
| next_week_only_wr_v21 | wr_v21_on_lean_base | diagnostic | DIAGNOSTIC, never adoptable (frame, control and losses as the primary's): the same week +1 swap summed with the held median lean for weeks +2..+5 (score.py's lean_held): the five-week sum on the median basis, as plus1_on_lean_base did on v20. | 2026-12-26T15:52:45 | five-week sum, median basis: +0.123% (z 2.6) on the lean base, +0.211% (z 4.47) on today's; the three registered losses are identical by construction |

## CLAUDE.md clause (for the chief of staff; not applied)

Under Page > Future lineups, after "Next week runs our model on that game (`ctx.next_values`; ...)":

> **Next week's WR number is this week's served model on next week's own game, without ranks**
> (`data/next_week_switch.json`, WR on; owner, 26 Dec 2026: "Re-check, then on"; `reports/next_week_wr_on.md`:
> version 21, 7,943 games, miss size +0.32%, z 3.45, close pairs +0.80 points, small-win path). RB and TE stay off
> (RB failed; TE moves nothing). Weeks after next are unchanged and still read today's next-week number. A switch
> changes only on the owner's word.

`reports/rules_detail.md` (Page > Future lineups) would take the season table and the four bars from this report.
Neither file was edited.

## Files

- `scripts/dev/futurenext/score_a21.py` (new; imports `score_a` and `score`, edits neither): `run`, `run --record`.
- `reports/next_week_wr_on.json`: every number above.
- `.cache/futurenext/v21mix/` (git-ignored): the version-21 frame's value files.
- `reports/runs/next-week-wr-on/r1-task2.json`: the go/no-go task 3 reads.


## Version-21 inputs

Made by `scripts/dev/futurenext/wr_v21.py` (new; it runs `scripts/dev/futuremodel/frame.py`'s `score` unchanged with
its paths pointed at a version-21 tree). Files: `.cache/futurenext/v21/` (git-ignored); run record
`reports/runs/next-week-wr-on/r1-task1.json`.

**1. The tree is the shipped version 21.** The scratch arm `wrcarry_on/arms/WRC21` (own_model `FIELDS_VERSION` 21,
`model.WR_CARRY_ON` true) against `origin/blend-train` 79b266bf, sha256, all identical: `wf/WR.json.gz`
(a01cf1e2...), `bakeoff/champ.json.gz` (8923ff68...), `fstore/bm_2020..2026.jsonl.gz` (7 files),
`models/blend_WR/{export,champ,L2,M1,R3m}.json` (also identical to main's). No rebuild was needed. The arm's code
the frame runs is the worktree's: `train_blend`, `blend_model`, `fs_live`, `fs_build`, `features`, `matrix`,
`review`, `research_later_weeks` byte-identical; `blend_live.healthy` identical (the file differs only by the
next-week switch added later); `own_model.py` differs by a comment; `model.py`, `later_weeks.py` and
`own_model_eval.py` differ by later, switched-off additions (a limit, below).

**2. Column check** (`wr_v21.py check` -> `.cache/futurenext/v21/check.json`): the WR matrix store, 20,237 rows,
1,744 store columns + 57 champion columns, the same rows and column names in all three trees.

| Compared with version 21 | Columns that differ | Kind | Rows |
|---|---|---|---|
| version 20 arm (OFF20) | `vol`, `vacated` | champion ("legacy") | 9,438 and 3,368 (largest move 6.16 and 2.16) |
| version 19 tree (basecheap) | `vol`, `vacated` | champion ("legacy") | the same 9,438 and 3,368 |

No store column differs at WR in either comparison (the `x_` and derived columns included); labels, played flags
and Sleeper's number identical; the champion's own number differs on 12,285 rows, as it should. Feature-store files
by group: version 20 against 21 differ only in `pw__legacy` and `bm` (the champion's columns and numbers); version
19 against 21 also in `pw__cross` and `pw__player` (the version-20 RB change), which the matrix check shows do not
touch a WR row.

A next-week row (1,748 keys) carries all 57 champion columns of the matrix: `review.regame` overwrites every one
from the version-21 week-w0 matrix row. Six champion-sourced keys are not in that list: `om_newqb`, `om_qvol`,
`qb_good`, `qbq_x_tsh`, `qbq_x_xtgt` (the export reads all five) and `rain_mm` (not read). All five are matrix
store columns shown identical on every WR row across versions 19, 20 and 21, so they are version-free;
`om_newqb` is also the one kept column (`blend_live.ROW_KEEP`) the matrix row lacks, and it was re-made anyway
(below).

**3. What was re-made on version 21**

| Input | How | Check |
|---|---|---|
| The Blend refits, N, the neutral game, this week's level, P[1], NT, RO | `frame.score("WR")` in the arm: `train_blend.fit` as of each of 78 origins (2021-26, weeks 3-15), `blend_live.healthy` | six files, no warnings, recipe `E4+s` everywhere |
| Champion columns of every scored row | week w0's version-21 matrix row (`regame`) | column check above |
| `om_newqb` at week w0 (`gap0`) | read from the arm's store (`fs_live.stored_week`), not from the version-19 file | 13,586 values, 0 differ from the earlier file |
| own_model's own level / next week / neutral, median and mean (the control's 0.30 share in weeks +2..+5) | `research_later_weeks.build` and the mean fit of `scripts/dev/rosstack/mean_frame.py`, unchanged, in the arm (`wr_v21.py own`, 2 minutes) -> `.cache/futurenext/v21/own/` | TE rows reproduce the version-19 files exactly (17,558 rows, largest difference 0.0); WR moved (mean 0.035, largest 0.79) |

So bar (d) can be judged: own_model's own later-week WR numbers are version 21.

**4. What was reused, and why it is version-free**

- Next-week rows (`basecheap/.cache/champcheck/later/next_<s>_<w>.json.gz`): only their store columns and week
  +1's game (lines, rest, weather, opponent) are used; see the column check.
- `old` in each entry: the version-19 frame's numbers (`blend_recheck/vals_WR_*.json`), kept only to show the move.
- Week +2..+5 rows: emptied, as `rb_v20.py` does (test A never reads them); `P` holds h = 1 only.

**5. Self-test of the path.** The same script in the version-20 arm (`WR_SELFTEST=1`, season 2021) reproduces the
stored file exactly: 2,321 entries, every field (N, neu, P[1], L_this, L_later, this0, NT, RO, own) identical,
largest difference 0.0. A difference on version 21 is therefore the version, not the path.

**6. Counts** (stored = `.cache/futuremodel/fm_WR_<season>.json`)

| Season | Entries stored / v21 | N and P[1] present | `own` present stored / v21 |
|---|---|---|---|
| 2021 | 2,321 / 2,321 | 2,124 / 2,124 | 1,931 / 1,936 |
| 2022 | 2,275 / 2,275 | 2,083 / 2,083 | 1,738 / 1,746 |
| 2023 | 2,204 / 2,204 | 2,007 / 2,007 | 1,825 / 1,854 |
| 2024 | 2,228 / 2,228 | 2,030 / 2,030 | 1,739 / 1,753 |
| 2025 | 2,225 / 2,225 | 2,040 / 2,040 | 1,841 / 1,843 |
| 2026 | 2,333 / 2,333 | 2,140 / 2,140 | 1,091 / 1,092 |

No player-origin is missing or extra (13,586 in both); N, neu, P[1], L_this, L_later, this0 and NT are present
wherever the stored file has them. Two entries lose `own`: `2026|8|00-0040646` and `2026|9|00-0040646` (own_model
has no graded later week for him on version 21). 2026's `own` stops at build week 10 in both versions (the
own-model frame's last origin), as in the first run.

**7. How far version 21 moved the values** (version 21 minus stored, points, all player-origins with both; no
actual points read; `.cache/futurenext/v21/moves.json`)

| Number | n | Mean move | 90th pct | Largest | Moved 0.05+ | Moved 0.5+ |
|---|---|---|---|---|---|---|
| N, today's next week (median) | 12,424 | 0.125 | 0.301 | 0.908 | 63.5% | 1.6% |
| N (mean basis) | 12,424 | 0.136 | 0.317 | 1.044 | 67.8% | 2.1% |
| P[1], this week's recipe on next week (median) | 12,424 | 0.091 | 0.216 | 0.655 | 56.9% | 0.2% |
| P[1] (mean basis) | 12,424 | 0.100 | 0.234 | 0.806 | 60.2% | 0.4% |
| Neutral game (median) | 13,586 | 0.107 | 0.259 | 0.833 | 59.1% | 0.9% |
| This week's level (median) | 13,586 | 0.066 | 0.163 | 0.894 | 45.4% | 0.2% |
| own_model's own next week (median) | 9,291 | 0.035 | 0.089 | 0.793 | 22.3% | 0.0% |
| own_model's own next week (mean) | 9,291 | 0.053 | 0.121 | 1.013 | 35.9% | 0.2% |

By season, N / P[1] mean move: 2021 0.024 / 0.026, 2022 0.103 / 0.075, 2023 0.141 / 0.101, 2024 0.134 / 0.094,
2025 0.153 / 0.110, 2026 0.195 / 0.139 (2021 moves least). The switch itself
(P[1] minus N) moves 15.3% of version-21 next-week numbers by half a point or more (15.7% on the stored values;
all player-origins, not only graded rows).

**8. Limits, and open points for the scoring task**

- The graded rows and actual points come from the version-19 frame file
  (`basecheap/.cache/tridirect/frame/research_later_weeks_rows.json.gz`), which the scorer reads. The own-model
  frame's row set is itself version-dependent: on version 21 it holds 8,023 WR week +1 rows at build weeks 3-15
  against the frame's 7,954; 9 of the frame's week +1 rows (7 players) have no version-21 own-model row and 78
  version-21 rows are not in the frame (`.cache/futurenext/v21/own_rowset.json` names them). The registration
  fixes the scored rows at the first run's 7,943; the scorer must keep that set and count these.
- The five next-week champion-sourced columns above (`om_newqb`, `om_qvol`, `qb_good`, `qbq_x_tsh`, `qbq_x_xtgt`)
  were not re-made in a version-21 next-week build; they are shown version-free on the matrix rows (all 20,237 WR
  rows, three versions), which is the evidence, not a rebuild of the next-week rows.
- The arm's `model.py`, `later_weeks.py` and `own_model_eval.py` are the WR carry-over branch's, older than main's
  (main added switched-off or default-preserving code since: fit seasons, history window). The exports and stores
  they produced are byte-identical to the shipped ones.
- RB and TE values are not re-made (version 21 changed WR only); the scorer completes its frame with the stored
  ones.

## Switch-on

Task 2's result was PASS with no season guard (`reports/runs/next-week-wr-on/r1-task2.json`), so by the owner's word
of 26 Dec 2026 ("Re-check, then on (Recommended)": WR only, in its own PR) the WR switch goes on.

**What changed**
- `data/next_week_switch.json`: `"WR": true`; RB and TE stay `false`. The note says WR is on by the owner's word of
  26 Dec 2026 after the version-21 re-check (this report), TE passed level and stays off, RB failed and is not wired.
- No `data/season_guard.json` entry: task 2 found no season below z -2 (state `none`), so the 25 Dec rule ("Adopt as
  written (Recommended)") needs no guard.
- `tests/test_next_week_switch.py`: the repo-file test now pins WR on and RB, TE off (WR false, RB true or TE true
  each fail a test: checked by editing the file, 2, 1 and 2 failures); a new test checks that a build with no
  `next_switch` argument reads the repo file and serves WR's next week from this week's recipe. The off test keeps
  `OFF` and a missing file as "today's numbers"; every fallback, ledger and published-board test is kept.
- `tests/test_blend_live.py` (`test_blended_values_carry_nothing_but_the_whitelist`): it read the repo file, so with
  WR on next week's WR entries now carry `later_healthy`, `later_mean` and `next_recipe` (the switch's documented
  fields); the whitelist allows exactly those three on next week's entries only. No other test assumed the file off.
- Replay tools: `scripts/dev/futurenext/replay_run.py`, `replay_cmp.py` (the WR carry-over replay's harness, plus
  next week's values, every WR/RB/TE rest of season on both bases, the ledger board's `next_week_recipe` and whether
  the published board carries it).

**Replay: 2026 Week 16 build (next week = 17).** Week 15 was not run: the replay is offline on the 38 recorded
network responses of the WR carry-over replay, which cover Week 16 only. Before = this branch with the WR switch off,
after = this branch (on); same code otherwise, same copy of the version-21 cache, network blocked.
- **Served (every guard applied): no change.** The WR column guard trips in both arms on the same column as in
  `reports/wr_carry_on.md` (`rn1_x`, rain, null share 0.75 against 0.238: no forecast in a network-blocked replay),
  so WR falls back to own_model ("WR numbers use the earlier model this build ...") and the next-week switch, which
  acts only where the Blend serves WR, changes nothing; the board carries no `next_week_recipe`.
- **Blend level (input, column and event guards recorded, not applied): the next-week output guard also trips.**
  With WR on, `_next_this_guard` keeps today's numbers with the page line "WR next-week numbers use the later-weeks
  method this build: this week's method moved next week's numbers unusually far from the earlier model's." Its
  detail: mean difference to own_model's next-week number +0.75 against the **this-week** band [-1.29, +0.65]
  (mean absolute difference 0.998, band up to 1.64). The same pairs read +0.75 / 0.998 under the `later` guard
  (`WR:next`), which passes ([-1.83, +1.09]): at WR the two recipes' pre-lean number (`median_raw`) is the same, so the
  next-as-this guard judges next week's rows against this week's narrower band. This week's own WR difference in this
  replay is +0.30, already high (the rain column), so the trip is at least partly the replay's; see "For the chief
  of staff" below. Not forced in code.
- **Blend level, all four guards recorded, not applied (the switch's numbers):** next week's WR number if he plays,
  top 36 by the before number. 216 WR: mean move 0.30, **33 moved 0.5+** (15.3%; task 2 found 16.5% on the
  history); top 36: mean move 0.33, **9 moved 0.5+**, largest Davante Adams -1.25 and Puka Nacua -1.17; Zachariah
  Branch enters the top 36 (7.55 -> 10.64), DK Metcalf leaves (10.23 -> 10.29).

| # | Player | Before | After | Move |
|---|---|---|---|---|
| 1 | Jaxon Smith-Njigba | 20.75 | 20.79 | +0.04 |
| 2 | Ja'Marr Chase | 20.40 | 20.53 | +0.13 |
| 3 | Puka Nacua | 19.49 | 18.32 | -1.17 |
| 4 | CeeDee Lamb | 18.79 | 18.68 | -0.11 |
| 5 | Amon-Ra St. Brown | 16.94 | 16.67 | -0.27 |
| 6 | Justin Jefferson | 16.44 | 15.64 | -0.80 |
| 7 | Chris Olave | 15.34 | 15.59 | +0.25 |
| 8 | Drake London | 15.25 | 14.39 | -0.86 |
| 9 | Zay Flowers | 14.80 | 14.81 | +0.01 |
| 10 | George Pickens | 14.56 | 14.10 | -0.46 |
| 11 | Tetairoa McMillan | 14.51 | 14.20 | -0.31 |
| 12 | Christian Watson | 14.46 | 14.47 | +0.01 |
| 13 | Malik Nabers | 13.91 | 14.36 | +0.45 |
| 14 | Tee Higgins | 13.75 | 13.37 | -0.38 |
| 15 | Jameson Williams | 13.60 | 13.27 | -0.33 |
| 16 | Parker Washington | 13.56 | 13.67 | +0.11 |
| 17 | Carnell Tate | 13.52 | 13.49 | -0.03 |
| 18 | Matthew Golden | 13.37 | 12.77 | -0.60 |
| 19 | Deebo Samuel Sr. | 13.28 | 13.49 | +0.21 |
| 20 | Chimere Dike | 13.13 | 13.78 | +0.65 |
| 21 | Khalil Shakir | 13.11 | 13.05 | -0.06 |
| 22 | DeVonta Smith | 12.88 | 12.98 | +0.10 |
| 23 | Rome Odunze | 12.50 | 12.62 | +0.12 |
| 24 | Mike Evans | 12.07 | 12.09 | +0.02 |
| 25 | Nico Collins | 12.05 | 11.71 | -0.34 |
| 26 | Davante Adams | 11.78 | 10.53 | -1.25 |
| 27 | Garrett Wilson | 11.52 | 11.87 | +0.35 |
| 28 | Michael Wilson | 11.48 | 10.95 | -0.53 |
| 29 | Luther Burden III | 11.11 | 10.96 | -0.15 |
| 30 | DJ Moore | 10.84 | 10.86 | +0.02 |
| 31 | KaVontae Turpin | 10.70 | 10.60 | -0.10 |
| 32 | Rashee Rice | 10.63 | 10.53 | -0.10 |
| 33 | KC Concepcion Jr. | 10.53 | 11.03 | +0.50 |
| 34 | DK Metcalf | 10.23 | 10.29 | +0.06 |
| 35 | Jakobi Meyers | 10.09 | 10.55 | +0.46 |
| 36 | Pat Bryant | 9.94 | 10.50 | +0.56 |

- **Unchanged (checked entry by entry):** this week's values (all WR/RB/TE entries: 0 differ), next week's RB (124)
  and TE (125) entries (0 differ), every RB and TE rest of season on both bases (0 differ). Every WR next-week entry
  keeps today's number beside the new one (`later_healthy` equals the before number on 216 of 216) and names the
  recipe (`next_recipe: this_week`, 216). In a Week 16 build there is no week after next (17 is the last), so the
  "weeks after next unchanged" check is the unit test `LaterWeeks.test_weeks_after_next_keep_todays_next_week_number`
  (passes), not this replay; the replay's WR rest of season differs only in Week 17 (354 player-bases).
- **Ledger and page:** the ledger board carries `next_week_recipe: {"WR": "this_week"}` when the new number serves
  (the all-guards-bypassed run); `display.public_board` strips it (the published board does not carry it, both arms);
  no page warning in that run.

**Tests and gate**
- Numpy hidden: `tests.test_next_week_switch` and `tests.test_blend_live`, 112 tests, OK.
- `python3 scripts/dev/gate.py --no-numpy`: 175 modules, network blocked, numpy hidden, **4,329 tests OK** (103
  skipped), 493 s.

**Stale lines for the chief of staff (not edited)**
- `scripts/blend_live.py` line 24 (don't-touch list): "Next week on this week's recipe (data/next_week_switch.json,
  per position, every position OFF; ..." should say WR on (owner, 26 Dec 2026), RB and TE off.
- `scripts/model.py` line 1034 ("data/next_week_switch.json, off") and line 2407 ("blend_live; off"): comments only;
  left alone to keep this PR to the switch.
- `CLAUDE.md` clause: as in "CLAUDE.md clause" above.

**For the chief of staff: the next-as-this output guard's band.** `blend_live._next_this_guard` checks the new next-week
numbers (`median_raw` of next week's row against own_model's next-week number) against the export's `this_week`
output band. At WR those raw numbers equal the `later` recipe's, and own_model's next-week number sits further from the
Blend than its this-week number, so the this-week band (centre about -0.32, SD about 0.24 from the band's ±4 SD) is
narrower than the later band (centre about -0.37, SD about 0.37). A normal week should still pass (+0.65 is about 2.8
later-SD above the later centre), but a week where next week's difference runs high, as this replay's does, falls back
to today's numbers with a page line. The fallback is safe (today's next-week numbers, said on the page); the likely
fix, judging next-as-this pairs against the `later` band, is a `blend_live.py` change (don't-touch here) and needs its
own small job with a test.

**Monitoring:** a full check after four graded weeks with the switch on, i.e. next season (the ledger records
`next_week_recipe` on each build, so next-week WR numbers can be graded by recipe). Until then the switch stays as set and
changes only on the owner's word.

## PM review (26 Dec 2026)

**The result stands; the branch is not yet a switch-only PR.**

Re-run by the reviewer, on the committed version-21 inputs:
- `python3 scripts/dev/futurenext/score_a21.py run`: RESULT PASS, guard state none. 7,943 rows; miss size +0.322%
  (z 3.45); close pairs +0.801 points (z 2.08); five-week sum +0.208% (z 4.17); starters z 1.59.
  `protocol.verdict`: adopt, small-win path, pooled +0.33% (z 3.53), 6 of 6 seasons won or tied (4 needed), rule
  `season-guard-r3-2026-12-25`, expected realised +0.049%. Seasons, variants and the version-20 diagnostic match the
  tables above; the working tree is clean afterwards (`reports/next_week_wr_on.json` unchanged).
- Numpy hidden: `tests.test_next_week_switch`, `tests.test_blend_live`, `tests.test_public_board`,
  `tests.test_ledger`: 149 tests OK. The fresh checker's `gate.py --no-numpy`: 175 modules, 4,329 tests OK.
- This project's commits (83ca3157..HEAD) touch only `data/next_week_switch.json`, the two test files, `reports/` and
  `scripts/dev/futurenext/`. Nothing on the don't-touch list; `data/season_guard.json` unchanged (no season below
  z -2). No step ran on Opus in place of Fable.

**The fresh checker's gap: "in its own PR" is not met yet. Open.** It is real:
- `git show origin/main:data/next_week_switch.json` fails: the switch file and its wiring are not in main.
- The wiring (6e69f05f: `scripts/blend_live.py`, `model.py`, `display.py`, `ledger.py`, `with_without.py`,
  `board.yml`, `tests/test_next_week_switch.py`) and the checkpoint 5157de4f (two `scripts/dev/futurenext/` files) come
  from `claude/future-next-week`, an ancestor of this branch with no PR of its own.
- One correction to the checker: both commits are also ancestors of `claude/line-estimate-live`, **open PR 151**
  (to main), where the switch file has every position false. So once PR 151 merges (a merge commit, as the repo
  uses), a PR from this branch against main holds only this project's commits: the switch, two tests, reports, dev
  scripts.
- A reviewer cannot close it: it needs a merge, and agents neither push nor merge. Until PR 151 (or a wiring-only PR)
  is in main, a PR from this branch would carry the wiring with the switch-on, which is not what the owner's line
  says.

**Two things the owner's line rests on that main does not hold yet**
- The decision line itself ("Re-check, then on (Recommended)") is line 81 of `reports/owner_decisions.jsonl` at
  22a50e9f on `origin/claude/derive-constants` only; main's and this branch's copies have 79 lines without it. It was
  not copied here (an append on two branches would conflict); it should be in main before or with this PR.
- "Future weeks should use the same model that is used for "this week"" (25 Dec) is in `BACKLOG.md` and
  `reports/future_same_model.md`, not in the decisions file.

**What the replay did and did not show** (see "Switch-on")
- The before/after top-36 table is the switch's numbers with every drift guard bypassed. With the guards applied, the
  Week 16 replay served no change at all: the WR column guard tripped (no forecast in an offline replay), and with
  that set aside the next-week output guard tripped (+0.75 against a band ending at +0.65) and kept today's numbers
  with a page warning.
- So the first live builds are the first evidence of how often the switch's numbers are served. If
  `_next_this_guard` trips on ordinary weeks, the owner sees a WR page warning on those builds and today's numbers.
  Checking that guard's band (this-week band against the later-weeks band) is a `blend_live.py` job of its own.
- Week 15 was not replayed (recorded responses cover Week 16 only), and a Week 16 build has no week after next; the
  unit test covers that part.

## Output guard band (26 Dec 2026)

**What the guard compares.** `blend_live._next_this_guard` takes every WR next-week entry, finishes next week's row
with this week's recipe and reads the number before the line lean (`median_raw`), and pairs it with own_model's
next-week number (`champ_of(entry)`, the champion member on that row). `output_guard` then checks that week's mean of
(blend - own_model) and mean |blend - own_model| against a band. Until now that band was the export's `this_week`
band (`train_blend.output_band`): the walk-forward weekly statistic of THIS week's blend against own_model's THIS-week
number on this week's rows, mean +- 4 SD. That is another comparison. Next week's row on this week's recipe against
own_model's next-week number sits higher at WR, so the band's edge (+0.65) sat inside ordinary weeks.

**Why +0.75 happened.** Not a fault: the statistic itself runs higher than the band was built for, and more so in
recent seasons. On the next-week frame (`.cache/futurenext/v21`, version 21, 78 graded weeks 3-15 of 2021-26; the
champion member read from each row, `median_raw` recovered by undoing the hi-line lift, triggered recency and the
lean), the weekly mean difference was, by season (min / mean / max):

| Season | Min | Mean | Max |
|---|---|---|---|
| 2021 | -1.06 | -0.59 | -0.30 |
| 2022 | -0.61 | -0.22 | +0.04 |
| 2023 | -0.04 | +0.09 | +0.37 |
| 2024 | +0.00 | +0.19 | +0.33 |
| 2025 | +0.11 | +0.39 | +0.71 |
| 2026 | +0.21 | +0.37 | +0.58 |

All weeks: centre +0.04 (the this-week band's centre is -0.32), SD 0.385, 5th/50th/95th percentile -0.74 / +0.13 /
+0.58; mean absolute difference 0.96 (SD 0.16, max 1.44). The Week 16 replay's +0.75 (mad 1.00) is just above the
frame's highest week (+0.71, 2025 Week 10) and in line with 2025-26.

**Trip rate as written (the export's this-week band [-1.29, +0.65], mad up to 1.64):** 2 of 78 frame weeks (2.6%; 2025
Weeks 10 and 12), all on the mean difference; but 2 of 26 (7.7%) in 2025-26, the regime the switch serves in, with
2026's weeks at +0.20..+0.58 against the +0.65 edge, and the Week 16 replay tripped. TE (switch off) never trips
(0 of 78; its frame centre -0.00, SD 0.15).

**The fix (general, every position in `NEXT_POSITIONS`).** `scripts/dev/futurenext/next_band.py` measures this
comparison on the frame and writes `data/next_week_band.json` at the export band's coverage (mean +- 4 SD of the
weekly statistic, `train_blend.GUARD_SD`; mad read as an upper bound, as `output_guard` does):
- **WR: mean difference [-1.50, +1.58], mad up to 1.61** (78 weeks, 2021-26). Trips on the frame: 0 of 78 (was 2).
- TE: mean difference [-0.60, +0.60], mad up to 0.72 (`.cache/futurenext/v20mix`, 78 weeks; switch off, no live effect).
- `blend_live.next_band(p)` reads it; `_next_this_guard` passes it to `output_guard(..., band=)` and records which band
  judged (`"band": "next_week_band"` or `"export_this_week"` in the build summary). A missing or unreadable file, or a
  position not in it, reads the export's this-week band as before. Nothing else reads the file; this week's and the
  later guard keep the export's bands.
- It still catches a real fault: every row +2.5 or -2.5 (mean difference outside), or rows scattered 2.5 apart (mad
  2.5 against 1.61) trip it (tests below).
- The chief of staff's suggestion (judge against the export's `later` band, [-1.83, +1.09]) would also pass Week 16;
  the measured band is used because it is this comparison's own distribution (the `later` band is still this week's
  rows) and it is centred where the statistic is (+0.04, not -0.37).
- Open: the band is a fixed file from the frame, not refitted weekly with the export (`train_blend` has no next-week
  rows). Re-run `next_band.py --write` whenever the next-week frame is rebuilt (a new own_model version, or season
  end); 2027's first weeks should be watched against it, as the statistic has drifted up season by season.

**Week 16 replay, every guard applied except one.** Same harness and 38 recorded responses as "Switch-on";
`GUARD_DIAG=3` (`tools/run_band.py` in the scratch replay folder) wraps `column_guard` and passes it only when the
position is WR and every tripped column is `rn1_x` (null share 0.75 against 0.238: no forecast offline); its true
result is recorded. Input, event, column (for other columns and positions) and output guards are applied as live.
- Before (switch off): no warning; WR this-week guard +0.30 (inside), `WR:next` (later band) +0.75 (inside).
- Switch on, export's this-week band (the PM's arm): `WR:next_as_this` +0.75 / 0.998 against [-1.29, +0.65], tripped;
  page line "WR next-week numbers use the later-weeks method this build ...", no `next_week_recipe`.
- **Switch on, this fix: `WR:next_as_this` +0.75 / 0.998 against [-1.50, +1.58] / 1.61, passes; no warning; WR next
  week served on this week's recipe (`next_week_recipe: {"WR": "this_week"}` on the ledger board, not on the
  published board).** 216 WR entries, mean move 0.30, 33 moved 0.5+; this week's entries, next week's RB and TE and every
  weeks-after-next number unchanged (0 differ); `later_healthy` kept on 216 of 216. The top 36 is the same as the
  guards-bypassed table above:

| # | Player | Before | After | Move |
|---|---|---|---|---|
| 1 | Jaxon Smith-Njigba | 20.75 | 20.79 | +0.04 |
| 2 | Ja'Marr Chase | 20.40 | 20.53 | +0.13 |
| 3 | Puka Nacua | 19.49 | 18.32 | -1.17 |
| 4 | CeeDee Lamb | 18.79 | 18.68 | -0.11 |
| 5 | Amon-Ra St. Brown | 16.94 | 16.67 | -0.27 |
| 6 | Justin Jefferson | 16.44 | 15.64 | -0.80 |
| 7 | Chris Olave | 15.34 | 15.59 | +0.25 |
| 8 | Drake London | 15.25 | 14.39 | -0.86 |
| 9 | Zay Flowers | 14.80 | 14.81 | +0.01 |
| 10 | George Pickens | 14.56 | 14.10 | -0.46 |
| 11 | Tetairoa McMillan | 14.51 | 14.20 | -0.31 |
| 12 | Christian Watson | 14.46 | 14.47 | +0.01 |
| 13 | Malik Nabers | 13.91 | 14.36 | +0.45 |
| 14 | Tee Higgins | 13.75 | 13.37 | -0.38 |
| 15 | Jameson Williams | 13.60 | 13.27 | -0.33 |
| 16 | Parker Washington | 13.56 | 13.67 | +0.11 |
| 17 | Carnell Tate | 13.52 | 13.49 | -0.03 |
| 18 | Matthew Golden | 13.37 | 12.77 | -0.60 |
| 19 | Deebo Samuel Sr. | 13.28 | 13.49 | +0.21 |
| 20 | Chimere Dike | 13.13 | 13.78 | +0.65 |
| 21 | Khalil Shakir | 13.11 | 13.05 | -0.06 |
| 22 | DeVonta Smith | 12.88 | 12.98 | +0.10 |
| 23 | Rome Odunze | 12.50 | 12.62 | +0.12 |
| 24 | Mike Evans | 12.07 | 12.09 | +0.02 |
| 25 | Nico Collins | 12.05 | 11.71 | -0.34 |
| 26 | Davante Adams | 11.78 | 10.53 | -1.25 |
| 27 | Garrett Wilson | 11.52 | 11.87 | +0.35 |
| 28 | Michael Wilson | 11.48 | 10.95 | -0.53 |
| 29 | Luther Burden III | 11.11 | 10.96 | -0.15 |
| 30 | DJ Moore | 10.84 | 10.86 | +0.02 |
| 31 | KaVontae Turpin | 10.70 | 10.60 | -0.10 |
| 32 | Rashee Rice | 10.63 | 10.53 | -0.10 |
| 33 | KC Concepcion Jr. | 10.53 | 11.03 | +0.50 |
| 34 | DK Metcalf | 10.23 | 10.29 | +0.06 |
| 35 | Jakobi Meyers | 10.09 | 10.55 | +0.46 |
| 36 | Pat Bryant | 9.94 | 10.50 | +0.56 |

**Tests (numpy hidden).** `tests/test_next_week_switch.py` class `NextBand`: the repo file has a WR band apart from
the export's; an ordinary week (+0.75, and the frame's range -0.6..+0.71) passes it and trips the export's band; a
broken export (+-2.5 every row, or rows 2.5 apart) still trips; a missing, unreadable, position-less or inverted file
reads the export's band; the next-week guard reads the file (a band nothing passes gives the page line; the summary
names the band). Reverting the wiring (no `band=`) fails 1 test; putting the export's band back in the file fails 2.
`tests/test_blend_live.py`'s synthetic exports judge next week with their own band (`NEXT_BAND` points at their
folder); `tests/test_blend_lean.py`'s spy passes the band through.
- `tests.test_next_week_switch tests.test_blend_live tests.test_public_board tests.test_ledger`: 154 tests OK.
- `python3 scripts/dev/gate.py --no-numpy --timeout 3000`: 175 modules, network blocked, numpy hidden, 4,334 tests
  OK (103 skipped), 455 s.
- Stale comments fixed: `scripts/blend_live.py` module docstring (WR on, TE off), `scripts/model.py` lines 1034 and
  2407 (WR on).
