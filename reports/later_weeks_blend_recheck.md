# Later weeks on the Blend: re-check of `DERIVED_NEXT` and `DERIVED_STACK`

23 Dec 2026. Owner (option cards, 23 Dec): "Re-check on Blend, then on" (later-weeks weight) and "Re-check on Blend
with the TE weight" (season-average stack). Originals: `reports/derive_next_weight.md`, `reports/derive_ros_stack.md`.
Scripts: `scripts/dev/blendrecheck/` (`frame.py`, `recheck.py`, `recheck_run.py`). Numbers:
`reports/later_weeks_blend_*.json`. Registry: `reports/registry/later_weeks_blend_recheck.jsonl` (22 variants,
registered before any score).

## Verdict

- **`DERIVED_NEXT` (RB/WR 0.625, TE 0.10) does not hold on the Blend.** Against 0.5 it scores −0.02% of weekly MAE
  (z −1.1), starters z −1.3: it fails the sound path. The TE cell that justified it is gone: on the Blend TE's
  optimum is 0.40 (0.4 SE from the pooled one), and TE at 0.10 loses 0.58% on the ROS sum (z −3.2). The original
  rule re-run on the Blend frame splits no position and returns 0.475 for all three. **0.5 is the Blend's answer.**
- **`DERIVED_STACK` (0.335 / 0.515 / 0.15) does not hold on the Blend.** ROS sum +0.13% (z 1.0), 6 of 6 seasons,
  2026 z −0.1, but **starters lose 0.46% (z −1.7)**: it fails the starters bar. Re-fitted on the Blend frame
  (walk-forward) it fails the same bar (starters −0.35%, z −1.6). With the TE weight it is no better.
- **Nothing moves. Both switches stay OFF and their values are unchanged** (neither "move" primary passed, so by
  the registered rule there is no new value to wire). `scripts/later_weeks.py` now says so beside each switch.
- The same weights on own_model's values, on the same rows, still pass (+0.03%, z 1.7; TE +0.11%, z 1.4). The
  change of verdict comes from the Blend's numbers, not from the rows dropped.

## The Blend frame

The walk-forward files (`.cache/blend/wf/*.json.gz`) hold each week's own row only, so they give no next-week value
known a week earlier. The frame was therefore rebuilt per origin, mirroring the live build (`blend_live._full`,
`ctx.next_values`):

- **Export as of every origin (season, week w):** `train_blend.fit` on the v19 matrices and walk-forward files:
  every member and recipe fitted on graded rows before week w, what the build of week w loads. 234 fits.
- **Next week:** week w's rows with week w + 1's game. Store columns from `fs_live.next_week_rows` on the facts cut
  at w plus w + 1's schedule (`live_replay.next_facts`); the champion's legacy columns from week w with w + 1's
  lines, rest and weather (`review.regame`). Scored by `blend_live.healthy(kind "next")`: recipe `later` (TE and RB
  E6+s, WR E4+s; no rank member, as live), with the line lean, no rain.
- **Neutral:** `fs_live.neutral` on week w's row, `blend_live.healthy(kind "neutral")`: the same function the build
  calls. The Blend scores a neutral row offline; no proxy was needed.
- **Level:** week w's own row, recipe `this_week`.
- **Mean basis (stack):** the scorer's `mean` = unshifted blend + champion mean − champion median, floored at 0:
  the board's `mean_pts` and `neutral`.
- Everything else is the original frame: the same player-origins, graded weeks, actuals and season average.

**Where it differs from a live build (all stated in the registration):**

| Point | What was done |
|---|---|
| Champion member | The export's own champion on the same row. Live, the board passes own_model's number. `foundation_wirein.md`'s later-weeks test used the same stand-in. |
| Origin week 2 | Dropped: the matrix has no graded Week 1, so no export exists (6,226 of 78,421 frame rows). |
| RB level, 2021–24 | Recipe `later` on his own row. Those seasons' this-week family holds members no exporter fits (L5, A3, H3). Next and neutral never read the family, so they are exact. |
| Code and data | PR 131's tree (v19: `claude/share-split-rebuild` at `f96ef0a6`), exported to a scratch folder with a copy of its `.cache`. This branch is still v18, so `frame.py` takes the tree from `BLEND_TREE`. |
| Sample | The weights were derived on the same player-weeks and actuals: a transfer test, not a fresh sample. |

**Size:** 55,685 graded player-weeks (60,517 before), 20,238 player-origins, RB 16,380 / WR 26,804 / TE 12,501,
starters 12,533; 2026 has origins 3–10. Next week is the level on 1,858 origins (own_model frame: 1,836).

| | Level corr., Blend vs own | Next | Neutral | Next − neutral | SD of next − neutral, own / Blend |
|---|---|---|---|---|---|
| RB | 0.966 | 0.961 | 0.962 | 0.85 | 0.71 / 0.81 |
| WR | 0.972 | 0.940 | 0.937 | 0.35 | 0.48 / 0.67 |
| TE | 0.981 | 0.964 | 0.963 | 0.81 | 0.55 / 0.53 |

## `DERIVED_NEXT`: later week = w × next week + (1 − w) × neutral

Weekly MAE, weeks w + 2 to w + 5, against 0.5 everywhere; paired, clustered by team-game.

| Variant | Role | Weekly MAE | Seasons | 2026 z | Starters | TE rows | ROS sum | Pick-right | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| `derived_fixed` (0.625 / 0.625 / 0.10) | **primary: holds?** | −0.02% (z −1.1) | 4 of 6 | +0.2 | −0.05% (z −1.3) | −0.05% (z −0.6) | −0.05% (z −1.4) | +0.10 pts (z 0.8) | **Fails**: pooled and starters under −1 |
| `te_only_fixed` (TE 0.10) | diagnostic | −0.01% (z −0.5) | 5 of 6 | +0.5 | −0.04% (z −1.0) | −0.05% (z −0.6) | −0.10% (z −3.1); TE −0.58% (z −3.2) | 0.00 | Worse on the sum |
| `rbwr_only_fixed` (RB/WR 0.625) | diagnostic | −0.01% (z −1.2) | 4 of 6 | −0.2 | −0.02% (z −0.8) | 0 | +0.05% (z 2.0) | +0.10 (z 0.9) | Mixed; under −1 on the registered objective |
| `cell_rule_nested` (rule re-run) | **primary: moves?** | −0.02% (z −2.3) | 4 of 6 | +0.1 | −0.01% (z −0.2) | −0.04% (z −1.1) | 0.00% (z 0.0) | | **Fails**; no position split in any season |
| `one_weight_nested` | primary (original idea) | −0.02% (z −2.3) | 4 of 6 | +0.1 | −0.01% (z −0.2) | | 0.00% | | Fails (identical: the rule never splits) |
| Same weights, own_model values, same rows | reference | +0.03% (z 1.7) | 6 of 6 | +1.9 | +0.04% (z 0.8) | +0.11% (z 1.4) | | | Would pass: the frame, not the rows |

**The curve on the Blend** (gain against 0.5, % of weekly MAE; z):

| Weight | 0.0 | 0.1 | 0.2 | 0.3 | 0.4 | 0.5 | 0.6 | 0.7 | 0.8 | 1.0 |
|---|---|---|---|---|---|---|---|---|---|---|
| All | −0.154 (−3.7) | −0.095 (−2.8) | −0.049 (−1.9) | −0.018 (−1.1) | −0.002 (−0.2) | 0 | −0.012 (−1.4) | −0.038 (−2.2) | −0.077 (−3.0) | −0.196 (−4.7) |
| RB | −0.170 (−2.1) | −0.103 (−1.6) | −0.052 (−1.0) | −0.019 (−0.6) | −0.001 (−0.1) | 0 | −0.012 (−0.7) | −0.038 (−1.1) | −0.076 (−1.5) | −0.203 (−2.5) |
| WR | −0.168 (−3.2) | −0.108 (−2.6) | −0.059 (−1.8) | −0.024 (−1.1) | −0.005 (−0.4) | 0 | −0.010 (−0.9) | −0.034 (−1.6) | −0.071 (−2.2) | −0.185 (−3.4) |
| **TE** | −0.090 (−0.9) | −0.048 (−0.6) | −0.018 (−0.3) | +0.001 (0.0) | +0.006 (0.3) | 0 | −0.017 (−0.9) | −0.048 (−1.2) | −0.092 (−1.6) | −0.215 (−2.2) |
| TE, own_model values, same rows | +0.117 (1.2) | +0.114 (1.4) | +0.102 (1.7) | +0.078 (2.0) | +0.045 (2.3) | 0 | −0.057 (−3.0) | | −0.212 (−3.7) | −0.414 (−4.4) |

**Cells on the Blend:**

| Cell | Rows | Optimum | Plateau | Centre | Optimum − pooled (SE) | Interaction z | On own_model (original) |
|---|---|---|---|---|---|---|---|
| All | 55,685 | 0.45 | 0.40–0.55 | 0.475 | | | 0.50, plateau 0.30–0.60 |
| RB | 16,380 | 0.45 | 0.30–0.70 | 0.50 | 0.00 (0.10) | 0.0 | 0.55 |
| WR | 26,804 | 0.50 | 0.35–0.60 | 0.475 | +0.05 (0.07) | 0.7 | 0.70 |
| **TE** | 12,501 | **0.40** | 0.10–0.70 | 0.40 | −0.05 (0.12) | **−0.4** | **0.00, z −4.5** |
| w + 2 / w + 3 / w + 4, 5 | | 0.45 / 0.45 / 0.45 | | 0.50 / 0.45 / 0.475 | | 0.0 | no trend there either |
| Starters / rest | 12,533 / 43,152 | 0.45 / 0.45 | 0.30–0.80 / 0.35–0.55 | 0.55 / 0.45 | | 0.0 | |

- **One weight, about 0.45–0.5, for every position and horizon.** The plateau (0.40–0.55) is narrower than on
  own_model's values and contains 0.5. The rule's value, 0.475, is 0.025 from today's and scored −0.02% walk-forward
  (earlier seasons chose 0.775, 0.70, 0.575, 0.55), so 0.5 stays.
- **TE's next-week number on the Blend carries into later weeks like everyone's.** With own_model's values on the
  same rows TE still wants 0.0–0.1, so the original finding was about own_model's TE next-week number, not about
  tight ends. Why the Blend's differs was not tested.
- The other original diagnostics (`decay_by_horizon`, `by_position`, `by_starter`) all fail on the Blend
  (z −2.7, −3.1, −2.9), and the season-average stack on the median basis gains nothing (−0.02%, z −0.7). They are
  in `later_weeks_blend_next.json` and the registry table.
- **One lead, not acted on:** `tri_direct`, which averages in own_model's number for the later week's own game,
  scores +0.36% (z 5.2; starters +0.26%, z 2.1; 2026 z +0.3). It mixes two models' numbers, so some or all of it
  may be the Blend and own_model averaging each other out, not the game. It was a diagnostic, needs a third model
  run per player and week, and would need its own registered test.

## `DERIVED_STACK`: later week = a × next week + b × neutral + c × season average (mean basis)

ROS-sum MAE per player-origin against 0.5 / 0.5 on the Blend's mean; clustered by team-season. Control MAE 9.42.

| Variant | Role | ROS sum | Seasons | 2026 z | Starters | Rest | TE | Weekly MAE | Pick-right | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| `stack_fixed` (0.335 / 0.515 / 0.15) | **primary: holds?** | +0.13% (z 1.0) | 6 of 6 | −0.1 | **−0.46% (z −1.7)** | +0.39% (z 2.8) | −0.24% (z −0.9) | +0.14% (z 2.9); starters −0.27% (z −2.9) | +0.43 pts (z 1.8); starter pairs −0.51 (z −1.4); TE −1.05 (z −2.0) | **Fails**: starters under −1 |
| `stack3_mean_nested` (re-fitted) | **primary: moves?** | +0.09% (z 0.9) | 6 of 6 | +0.2 | **−0.35% (z −1.6)** | +0.27% (z 2.4) | −0.19% (z −0.9) | +0.12% (z 2.9); starters −0.20% (z −2.6) | +0.05 (z 0.3) | **Fails**: starters under −1 |
| `stack_fixed_vs_next_on` | "with the TE weight" (1) | +0.20% (z 1.4) | 6 of 6 | +0.2 | −0.39% (z −1.4) | +0.46% (z 3.1) | −0.31% (z −1.1) | +0.20% (z 3.8) | +0.60 (z 2.4) | Fails starters; its control is itself worse (below) |
| `stack_on_next_split` | "with the TE weight" (2) | +0.02% (z 0.1) | 6 of 6 | −0.5 | −0.53% (z −1.8) | +0.27% (z 1.9) | −0.17% (z −0.6) | +0.05% (z 1.0) | +0.28 (z 1.2) | Fails; −0.11% (z −2.1) against `stack_fixed` |
| `by_position_nested` | diagnostic | +0.05% (z 0.4) | 6 of 6 | +0.4 | −0.46% (z −1.9) | +0.25% (z 2.1) | −0.06% (z −0.3) | +0.08% (z 1.8) | +0.06 (z 0.3) | Fails |
| `nonstarters_only_mean` | diagnostic | +0.12% (z 1.0) | 5 of 6 | **−1.2** | 0 (unchanged) | +0.23% (z 1.3) | −0.19% (z −0.7) | +0.19% (z 4.0) | +0.27 (z 1.3) | Fails 2026, as on own_model |
| `live_source_mean` | diagnostic | +0.15% (z 1.1) | 6 of 6 | +0.2 | −0.18% (z −0.7) | +0.28% (z 2.1) | −0.24% (z −0.9) | +0.10% (z 2.1) | +0.08 (z 0.4) | Diagnostic only |
| `in_sample_mean` (0.254 / 0.652 / 0.094) | in sample | +0.19% (z 2.1) | 6 of 6 | +0.2 | −0.25% (z −1.4) | +0.38% (z 3.8) | 0.00% | +0.19% (z 5.6) | +0.36 (z 1.7) | Not a test; still under −1 for starters |
| `round1_weights_on_mean` | diagnostic | −0.23% (z −1.2) | 5 of 6 | −0.7 | −0.88% (z −2.2) | | −0.79% (z −2.2) | | | Fails |
| DERIVED_NEXT's weights on the mean basis | reference | −0.08% (z −1.7) | 3 of 6 | −0.8 | −0.07% (z −0.8) | | +0.07% (z 0.5) | −0.05% (z −3.1) | −0.29 (z −2.5) | Worse |

**What the Blend frame wants** (mean basis, in sample):

| Cell | Player-origins | Best (a / b / c) | Plateau value | c's plateau | Interaction z on c | Gain at best |
|---|---|---|---|---|---|---|
| All | 20,238 | 0.225 / 0.675 / 0.10 | 0.254 / 0.652 / 0.094 | 0.05–0.15 | | +0.20% (z 2.1) |
| RB | 5,874 | 0.225 / 0.65 / 0.125 | 0.241 / 0.647 / 0.112 | 0.025–0.20 | 0.5 | +0.24% (z 1.2) |
| WR | 9,720 | 0.275 / 0.60 / 0.125 | 0.248 / 0.642 / 0.110 | 0.025–0.20 | 0.7 | +0.26% (z 1.6) |
| **TE** | 4,644 | 0.25 / 0.75 / **0.00** | 0.234 / 0.751 / 0.015 | −0.10–0.125 | **−2.3** | +0.13% (z 1.3) |
| **Starters** | 4,259 | 0.50 / 0.50 / **0.00** | 0.502 / 0.498 / 0.000 | −0.10–0.075 | **−3.6** | 0 |
| Rest | 15,979 | 0.15 / 0.70 / 0.15 | 0.173 / 0.660 / 0.166 | 0.10–0.225 | +1.8 | +0.44% (z 2.9) |

Points per graded week: starters score 14.52 and the Blend's mean control already says 14.55 (season average
15.52); the rest score 6.31, control 6.17, season average 5.89.

- **The season average carries less on the Blend** (c 0.094 against 0.149 on own_model) and **nothing for starters
  or TEs**. The control for starters is exactly the optimum (0.50 / 0.50 / 0).
- **Starters are where it fails.** The Blend's mean is already level with what starters score, and their season
  average overshoots by a point. Every variant that gives starters a season-average weight costs them 0.2–0.5%.
- **Non-starters gain** (+0.25% to +0.46%, z 1.9 to 3.1). Limiting the stack to them fails on 2026 (z −1.2), as it did
  on own_model (z −1.8). It is the one lead left: a `ros_stack` for bench and waiver values only would need its own
  registered primary and one more season of 2026 rows.
- **"With the TE weight":** the two readings were registered as diagnostics. Neither helps: laying the season
  average on the position split is worse than the plain stack (−0.11%, z −2.1), and the position split itself is
  worse than 0.5 / 0.5 on the mean basis (−0.08%, z −1.7).
- On the mean basis the best next : neutral split leans to the neutral game (a about 0.25) while weekly MAE on the
  median wants 0.45. Not registered, not acted on.

## What moves on boards

**Nothing: both switches stay off, and no value changed.** For the record, switching on would have moved a
starter's later week (Blend frame, against today's):

| | RB | WR | TE |
|---|---|---|---|
| `DERIVED_NEXT` on: mean / 95th pct / largest | 0.11 / 0.30 / 0.71 pts | 0.07 / 0.17 / 0.41 | 0.27 / 0.72 / 1.82 (mean −0.15) |
| 2026 origins (of 8) where the top 3 change | 3 | 1 | 2 |
| `DERIVED_STACK` on: mean / 95th pct / largest | 0.37 / 1.01 / 2.78 pts | 0.37 / 1.04 / 3.79 | 0.27 / 0.74 / 1.62 |
| 2026 origins (of 8) where the top 3 change | 3 | 3 | 2 |

## Recommendation

1. Keep `DERIVED_NEXT` and `DERIVED_STACK` off. The owner's "if it holds, both go on" does not apply: neither holds.
2. A later clean-up could remove both switches and their weights (code, `tests/test_derived_next.py`,
   `tests/test_derived_stack.py`). Not done here: removing a switch is the owner's call.
3. Re-run this check at season end on the full 2026 season (`recheck.py frame`, `next`, `stack`; about 40 minutes
   of fits). The non-starter stack is the only variant worth registering then.

## Tests

No served value changed, so no new test. `tests/test_derived_next.py`, `test_derived_stack.py` and
`test_later_weeks.py` pass with numpy hidden (46 tests): off, every number is today's.

## How to re-run

```
export BLEND_TREE=<a checkout on v19 with .cache/blend/{mat,wf}, .cache/fstore and the source caches>
python scripts/dev/blendrecheck/recheck.py register                  # before any score
for s in 2021 .. 2026:  python scripts/dev/blendrecheck/frame.py next $s     # 5-10 min and 4.5 GB a season
for p in TE WR RB:      python scripts/dev/blendrecheck/frame.py score $p    # 234 fits, about 15 s each
python scripts/dev/blendrecheck/recheck.py frame | next | stack
```

`recheck.py` reads the own_model frame from the `nextw` worktree's cache and writes the Blend frame under this
worktree's `.cache` with the file names the original scripts read; those scripts run unchanged.

## Registry

| Idea | Variant | Role | Spec (after the frame sentence) | Registered | Result |
|---|---|---|---|---|---|
| next_blend_fixed | derived_fixed | primary | No value is fitted on this frame: the weights are the ones derived on the own_model frame (the same player-weeks and actuals, so this is a transfer test, not a fresh sample). PRIMARY: does DERIVED_NEXT hold. Median basis. later week = w x N + (1 - w) x neutral with w = RB 0.625, WR 0.625, TE 0.10 against the control 0.5 everywhere. Objective and path as the original: weekly MAE h2-5, paired, clustered by target team-game, protocol.verdict sound path (pooled, 2026 and starters z all >= -1). Also reported, not deciding: the TE, RB and WR rows, ROS-sum MAE (per player-origin, clustered by team-season), pick-right on same-position same-origin pairs whose control values are within 10%. DECISION RULE, fixed now: 'holds' = this variant passes. The values MOVE only if next_weight_cells/cell_rule_nested passes the sound path on this frame and its 2021-26 values differ from the registered ones by 0.05 or more at a position; DERIVED_WEIGHTS then become that rule's 2021-26 values on this frame. If neither passes: stays off, not recommended. | 2026-12-23T22:47:49.172875+00:00 | weekly -0.020% z -1.11, 4 of 6, 2026 z 0.23831020031022673, starters z -1.3015948981647798; TE -0.048% z -0.63; other objective -0.050% z -1.35; pick-right +0.10 pts z 0.78; adopt False (pooled worse beyond noise (z -1.11); worse on the rows it targets (z -1.3015948981647798, n 12533)) |
| next_blend_fixed | te_only_fixed | diagnostic | No value is fitted on this frame: the weights are the ones derived on the own_model frame (the same player-weeks and actuals, so this is a transfer test, not a fresh sample). TE 0.10, RB and WR at the control: the TE cell alone (TE rows are the whole effect). | 2026-12-23T22:47:49.175406+00:00 | weekly -0.010% z -0.48, 5 of 6, 2026 z 0.4924812032604008, starters z -1.0429742614883957; TE -0.048% z -0.63; other objective -0.100% z -3.13; pick-right +0.00 pts z 0.05; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| next_blend_fixed | rbwr_only_fixed | diagnostic | No value is fitted on this frame: the weights are the ones derived on the own_model frame (the same player-weeks and actuals, so this is a transfer test, not a fresh sample). RB and WR 0.625, TE at the control. | 2026-12-23T22:47:49.178326+00:00 | weekly -0.010% z -1.2, 4 of 6, 2026 z -0.18335218148804758, starters z -0.7804610405826506; TE +0.000% z 0.0; other objective +0.050% z 2.02; pick-right +0.10 pts z 0.89; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| next_weight | one_weight_nested | primary | The original primary re-run unchanged on this frame (scripts/dev/nextw/derive.py: one weight, grid -0.20..1.20 step 0.05, nested plateau centre, weekly MAE, sound path, targeted starters). | 2026-12-23T22:47:49.181175+00:00 | weekly -0.020% z -2.33, 2026 z 0.1045266721882143, starters z -0.19138533206198413; ROS sum -0.000% z -0.01; adopt False (pooled worse beyond noise (z -2.33)) |
| next_weight | decay_by_horizon | diagnostic | As the original, on this frame. | 2026-12-23T22:47:49.186831+00:00 | weekly -0.030% z -2.65, 2026 z -0.233328557377292, starters z -0.787343058632471; ROS sum +0.000% z 0.2; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| next_weight | by_position | diagnostic | As the original, on this frame. | 2026-12-23T22:47:49.189820+00:00 | weekly -0.030% z -3.07, 2026 z 0.06390755361297513, starters z -1.3135989401013064; ROS sum -0.030% z -1.22; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| next_weight | by_starter | diagnostic | As the original, on this frame. | 2026-12-23T22:47:49.192779+00:00 | weekly -0.030% z -2.87, 2026 z -0.5865065280492525, starters z -1.6763038027577433; ROS sum -0.010% z -0.34; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| next_weight | stack_season_avg | diagnostic | As the original, on this frame (median basis). | 2026-12-23T22:47:49.195741+00:00 | weekly -0.020% z -0.68, 2026 z -0.821002609589533, starters z -0.480419796998547; ROS sum +0.390% z 3.95; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| next_weight | tri_direct | diagnostic | As the original; its third member is still own_model on week w's estimated lines (no Blend number exists for it), so it is a mixed-basis curiosity here. | 2026-12-23T22:47:49.198744+00:00 | weekly +0.360% z 5.19, 2026 z 0.31775703059222915, starters z 2.115415525927485; ROS sum +0.960% z 5.54; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| next_weight | pooled_optimum_in_sample | diagnostic | As the original, on this frame; in sample. | 2026-12-23T22:47:49.201619+00:00 | weekly +0.000% z 0.18, 2026 z 0.029458721725227434, starters z 0.09456748608068996; ROS sum -0.040% z -3.26; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| next_weight_cells | cell_rule_nested | primary | PRIMARY of this idea: do the derived values MOVE. The original round-2 rule re-run unchanged on this frame (scripts/dev/nextw/derive2.py): walk-forward, a position takes its own plateau centre only if its optimum differs from the pooled one by more than 2 SE (400 team-season draws, seed 20261223), the others share the centre of the rows left; weekly MAE vs 0.5, sound path, targeted starters. See next_blend_fixed/derived_fixed for the decision rule. | 2026-12-23T22:47:49.204597+00:00 | weekly -0.020% z -2.33, 2026 z 0.1045266721882143, starters z -0.19138533206198413; TE rows -0.035% z -1.1332056553680305; ROS sum -0.000% z -0.01; adopt False (pooled worse beyond noise (z -2.33)) |
| next_weight_cells | split_only_rest_at_control | diagnostic | As the original, on this frame. | 2026-12-23T22:47:49.206646+00:00 | weekly +0.000% z 0.0, 2026 z 0.0, starters z 0.0; TE rows +0.000% z 0.0; ROS sum +0.000% z 0.0; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| stack_blend_fixed | stack_fixed | primary | No value is fitted on this frame: the weights are the ones derived on the own_model frame (the same player-weeks and actuals, so this is a transfer test, not a fresh sample). PRIMARY: does DERIVED_STACK hold. MEAN basis. later week = 0.335 N + 0.515 neutral + 0.15 S (S = his season average over this season's games before the origin, the mean level when under 2 games) against the control 0.5 N + 0.5 neutral. Objective and path as the original: ROS-sum MAE (one row per player-origin: the sum of his graded weeks against graded weeks x value; clustered by team-season), protocol.verdict sound path, targeted rows = starters. Also reported: weekly MAE, position and starter cells, pick-right on pairs whose control values are within 10%. DECISION RULE, fixed now: 'holds' = this variant passes. The weights MOVE only if ros_stack_mean/stack3_mean_nested passes the sound path on this frame and its 2021-26 plateau value differs from the registered one by 0.025 or more on a weight; STACK_WEIGHTS then become that value rounded to 0.005. If neither passes: stays off, not recommended. | 2026-12-23T22:47:49.208814+00:00 | ros +0.130% z 0.95, 6 of 6, 2026 z -0.0868625979161678, starters z -1.6827836345789973; TE -0.240% z -0.91; other objective +0.140% z 2.93; pick-right +0.43 pts z 1.84; adopt False (worse on the rows it targets (z -1.6827836345789973, n 4259)) |
| stack_blend_fixed | stack_fixed_vs_next_on | diagnostic | No value is fitted on this frame: the weights are the ones derived on the own_model frame (the same player-weeks and actuals, so this is a transfer test, not a fresh sample). 'With the TE weight' (1): the same stack against the board with DERIVED_NEXT on (control = w_pos x N + (1 - w_pos) x neutral on the mean basis, w = 0.625 / 0.625 / 0.10): what switching the stack on adds once the next-week weight is on. With both on, a stacked (mean-basis) week reads the stack's own split. | 2026-12-23T22:47:49.211935+00:00 | ros +0.200% z 1.43, 6 of 6, 2026 z 0.180118563217882, starters z -1.3894411119026446; TE -0.314% z -1.05; other objective +0.200% z 3.79; pick-right +0.60 pts z 2.4; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| stack_blend_fixed | stack_on_next_split | diagnostic | No value is fitted on this frame: the weights are the ones derived on the own_model frame (the same player-weeks and actuals, so this is a transfer test, not a fresh sample). 'With the TE weight' (2): the season average laid on the position's own split: 0.85 x (w_pos x N + (1 - w_pos) x neutral) + 0.15 x S, against 0.5 / 0.5 and against stack_fixed (paired). | 2026-12-23T22:47:49.214865+00:00 | ros +0.020% z 0.14, 6 of 6, 2026 z -0.4813119470777222, starters z -1.7730913433919913; TE -0.167% z -0.58; other objective +0.050% z 1.0; pick-right +0.28 pts z 1.15; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| stack_blend_fixed | by_position_nested | diagnostic | A triple per position, each the nested plateau value of its own rows (the original grid and rule): whether TE wants its own triple on this frame. | 2026-12-23T22:47:49.216905+00:00 | ros +0.050% z 0.43, 6 of 6, 2026 z 0.43653039872825544, starters z -1.8630714224516627; TE -0.055% z -0.33; other objective +0.080% z 1.76; pick-right +0.06 pts z 0.33; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| ros_stack_mean | stack3_mean_nested | primary | PRIMARY of this idea: do the stack's weights MOVE. The original round-3 primary re-run unchanged on this frame's mean basis (scripts/dev/rosstack/derive3.py: weights a, b, c summing to 1 on the 0.025 grid, plateau value, nested walk-forward, ROS-sum MAE, sound path, targeted starters). See stack_blend_fixed/stack_fixed for the decision rule. | 2026-12-23T22:47:49.219796+00:00 | ROS sum +0.090% z 0.86, 6 of 6, 2026 z 0.2056915360600541, targeted z -1.552573738731271; starters -0.350% z -1.55; weekly +0.120% z 2.86; pick-right +0.05 pts z 0.26; adopt False (worse on the rows it targets (z -1.552573738731271, n 4259)) |
| ros_stack_mean | mean_control_vs_served | diagnostic | As the original: the mean control against the median control. | 2026-12-23T22:47:49.222679+00:00 | ROS sum +0.950% z 1.51, 6 of 6, 2026 z 1.705512051450508, targeted z 0.6796972950896716; starters +0.748% z 0.68; weekly -2.960% z -11.82; pick-right -1.64 pts z -4.32; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| ros_stack_mean | round1_weights_on_mean | diagnostic | As the original: the median frame's plateau value on the mean members. | 2026-12-23T22:47:49.224392+00:00 | ROS sum -0.230% z -1.24, 5 of 6, 2026 z -0.7498311149320719, targeted z -2.2454320287242324; starters -0.883% z -2.25; weekly -0.100% z -1.49; pick-right +0.15 pts z 0.57; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| ros_stack_mean | nonstarters_only_mean | diagnostic | As the original, on this frame. | 2026-12-23T22:47:49.227406+00:00 | ROS sum +0.120% z 0.95, 5 of 6, 2026 z -1.1626181283843948, targeted z 1.3053677596669981; starters +0.000% z 0.0; weekly +0.190% z 4.04; pick-right +0.27 pts z 1.33; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| ros_stack_mean | live_source_mean | diagnostic | As the original (S from own_model's om_ppg), on this frame. | 2026-12-23T22:47:49.230137+00:00 | ROS sum +0.150% z 1.11, 6 of 6, 2026 z 0.23789048106411237, targeted z -0.7082800943781071; starters -0.180% z -0.71; weekly +0.100% z 2.07; pick-right +0.08 pts z 0.35; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| ros_stack_mean | in_sample_mean | diagnostic | As the original, on this frame; in sample. | 2026-12-23T22:47:49.231542+00:00 | ROS sum +0.190% z 2.08, 6 of 6, 2026 z 0.24279249486224846, targeted z -1.3816274041096124; starters -0.245% z -1.38; weekly +0.190% z 5.55; pick-right +0.36 pts z 1.7; adopt False (not the pre-registered primary variant (diagnostic variant)) |

Every spec starts with the same frame sentence (omitted above; in full in `scripts/dev/blendrecheck/recheck.py` and the registry file).
