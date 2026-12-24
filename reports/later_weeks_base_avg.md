# Later weeks: a Base share (the `tri_direct` lead, tested)

24 Dec 2026. Lead: `reports/later_weeks_blend_recheck.md`, diagnostic `tri_direct` (+0.36%, z 5.2, found after the
scores). Script: `scripts/dev/tridirect/base_avg.py`. Numbers: `reports/later_weeks_base_avg.json`. Registry:
`reports/registry/later_weeks_base_avg.jsonl` (8 variants, registered and committed before any score).

## Verdict

- **The registered primary passes.** A week after next = (1 − b) × today's value + b × own_model's (the Base's)
  number for that week's own game, b per position chosen walk-forward: weekly MAE **+0.30% (z 4.9)**, 2026 −0.01%
  (z −0.1), starters +0.21% (z 1.9); ROS sum **+0.83% (z 5.6)**, starters +1.16% (z 4.0); pick-right on close pairs
  +2.2 points (z 5.6). Sound path (`protocol.verdict`; expected realised about +0.05%). Derived b: **RB 0.45, WR 0.325,
  TE 0.225**.
- **It is model averaging, not the later week's game, and it is specific to later weeks.** The same share of
  own_model's *own* next-week/neutral mix (no later game in it) scores +0.27% (z 4.5); the primary beats it by +0.03%
  (z 1.1); the game alone adds +0.03% (z 1.5). The same averaging on **this** week's served number does nothing
  (−0.02%, z −1.7): this week already carries its Base share (R1: RB/WR 0.30), later weeks carry none.
- **Wired behind `later_weeks.DERIVED_BASE`, OFF.** Off, every number is today's and nothing extra runs. Not
  recommended for switch-on as it stands: the gain fades (2025 +0.21%, 2026 −0.01%), it was measured on the median
  basis only, and the Base pass per later week costs about 1.5 minutes each on a full build. See "Before a switch-on".

## The frame

- The Blend re-check frame, rebuilt on this tree (own_model `FIELDS_VERSION` 19): `research_later_weeks.build` re-run
  here (78,386 rows; the earlier frame's own_model rows were v18), joined to the Blend's point-in-time next-week and
  neutral numbers of the re-check (`scripts/dev/blendrecheck/frame.py`, built on PR 131's tree, which is now main:
  between that tree and this branch `scripts/` differs only in dev scripts and in the OFF later-weeks switches of
  `later_weeks.py` / `model.py`). The Blend numbers were not refitted.
- 55,658 graded player-weeks (weeks w + 2 to w + 5), 20,228 player-origins, RB 16,380 / WR
  26,793 / TE 12,485, starters 12,533. Origin week 2 dropped (no export; 6,224 rows).
- **Control C** = today's served later week: 0.5 × next week + 0.5 × neutral game on the Blend's median.
  **D** = own_model's number for week w's own game as of the origin (`direct`: the origin's fit on his row with the
  game inputs swapped for week w's; lines estimated where none are posted). **B** = own_model's own later value,
  0.5 × its next week + 0.5 × its neutral game.
- Weekly MAE alone: C 4.780, D 4.826, B 4.822. The Blend is the better single number; the mix is
  better than either.

| | Corr. C–D | Corr. C–B | Corr. D–B | This week: served–Base |
|---|---|---|---|---|
| RB | 0.9566 | 0.9626 | 0.9923 | 0.9952 |
| WR | 0.9374 | 0.939 | 0.9964 | 0.9886 |
| TE | 0.956 | 0.9608 | 0.9928 | 0.9893 |

The Blend's later-week number sits 0.94–0.96 from the Base's; this week's served number sits 0.99 from it. There
is room to average in later weeks and almost none this week.

**Caveats of the frame**

- The player-weeks are the ones the lead was found on. What is new: the registered rule, the walk-forward choice of
  b, and the controls. The lead was one of about 10 diagnostics; z 4.9 survives that count.
- The frame builder's own spot check printed "level vs walk-forward: 1,555 rows, max |diff| 5.70" (own_model's level
  in the frame against `own_model_eval.walk`). Not investigated here; whether the original frame showed the same is
  not recorded.
- The Blend numbers came from the re-check worktree's `.cache/blend_recheck/vals_*.json` (copied, read only). That
  folder is outside the two caches this job was told it may read; rebuilding them is about 40 minutes of fits and
  would give the same files.

## Results: later weeks (against today's value; weekly MAE paired, clustered by team-game)

| Variant | Role | Weekly MAE | Seasons | 2026 | Starters | ROS sum | Pick-right |
|---|---|---|---|---|---|---|---|
| `b_by_position_nested` | **primary** | +0.30% (z 4.9) | 6 of 6 | -0.01% (z -0.1) | +0.21% (z 1.9) | +0.83% (z 5.6); starters +1.16% (z 4.0) | +2.24 pts (z 5.6); starter pairs +1.16 (z 2.4) |
| `one_b_nested` | diagnostic | +0.30% (z 5.0) | 6 of 6 | +0.05% (z 0.2) | +0.20% (z 1.9) | +0.79% (z 5.1); starters +1.11% (z 3.8) | +2.25 pts (z 5.7); starter pairs +1.27 (z 2.6) |
| `tri_direct_fixed (b = 1/3, the lead)` | diagnostic | +0.36% (z 5.2) | 6 of 6 | +0.06% (z 0.3) | +0.26% (z 2.1) | +0.96% (z 5.5); starters +1.32% (z 4.0) | +2.59 pts (z 5.8); starter pairs +1.64 (z 3.0) |
| `base_later_nested` | averaging control | +0.27% (z 4.5) | 6 of 6 | -0.06% (z -0.3) | +0.17% (z 1.6) | +0.73% (z 5.0); starters +0.94% (z 3.3) | +2.15 pts (z 5.2); starter pairs +0.83 (z 1.6) |
| `game_only_nested` | game control | +0.03% (z 1.5) | 6 of 6 | +0.01% (z 0.2) | +0.05% (z 1.1) | +0.13% (z 3.2); starters +0.24% (z 2.7) | +0.04 pts (z 0.3); starter pairs +0.23 (z 1.1) |
| `by_horizon_nested` | diagnostic | +0.31% (z 5.0) | 6 of 6 | +0.05% (z 0.3) | +0.20% (z 1.9) | +0.82% (z 5.3); starters +1.12% (z 3.8) | +2.28 pts (z 5.6); starter pairs +1.29 (z 2.6) |
| `in_sample` | ceiling, not a test | +0.37% (z 5.0) | 6 of 6 | +0.02% (z 0.1) | +0.25% (z 1.9) | +1.03% (z 5.7); starters +1.38% (z 3.9) | +2.58 pts (z 5.8); starter pairs +1.64 (z 3.0) |
| `primary against base_later_nested` | paired | +0.03% (z 1.1) | 6 of 6 | +0.05% (z 0.5) | +0.04% (z 0.7) | +0.10% (z 2.1); starters +0.22% (z 2.1) | +0.03 pts (z 0.3); starter pairs +0.17 (z 0.7) |
| `primary against tri_direct_fixed` | paired | -0.06% (z -1.8) | 3 of 6 | -0.07% (z -1.5) | -0.05% (z -0.8) | -0.13% (z -1.5); starters -0.17% (z -0.9) | -0.36 pts (z -2.4); starter pairs -0.42 (z -1.6) |

**The primary by season** (2021 is the control by construction: no earlier season to choose b from):

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Weekly MAE | +0.00% (z 0.0) | +0.47% (z 3.7) | +0.55% (z 3.4) | +0.59% (z 3.5) | +0.21% (z 1.4) | -0.01% (z -0.1) |
| ROS sum | +0.00% (z 0.0) | +1.07% (z 3.8) | +1.32% (z 3.9) | +1.38% (z 2.6) | +0.73% (z 1.8) | +0.43% (z 1.2) |
| Averaging control, weekly | +0.00% (z 0.0) | +0.50% (z 3.7) | +0.53% (z 3.1) | +0.56% (z 3.5) | +0.11% (z 0.7) | -0.06% (z -0.3) |
| b chosen (RB / WR / TE) | control | 0.175 / 0.3 / 0.25 | 0.375 / 0.3 / 0.25 | 0.425 / 0.325 / 0.25 | 0.475 / 0.325 / 0.25 | 0.45 / 0.325 / 0.225 |

**The primary by cell** (weekly MAE):

| RB | WR | TE | Starters RB | Starters WR | Starters TE | Rest | w + 2 | w + 3 | w + 4 | w + 5 |
|---|---|---|---|---|---|---|---|---|---|---|
| +0.42% (z 3.6) | +0.33% (z 3.9) | +0.15% (z 1.8) | +0.25% (z 1.2) | +0.19% (z 1.2) | +0.14% (z 0.9) | +0.38% (z 5.8) | +0.42% (z 5.9) | +0.32% (z 4.1) | +0.21% (z 2.6) | +0.32% (z 3.9) |

ROS sum by position: RB +1.31% (z 5.2), WR +0.83% (z 3.9), TE +0.10% (z 0.4); non-starters +0.72% (z 4.6).
Pick-right by position: RB +1.50 pts (z 2.7), WR +2.48 (z 5.1), TE +2.40 (z 4.1).

**The curve** (gain against b = 0, % of weekly MAE; z; in sample):

| Share | 0.1 | 0.2 | 0.3 | 0.4 | 0.5 | 0.7 | 1.0 | Optimum | Plateau | Centre |
|---|---|---|---|---|---|---|---|---|---|---|
| All | +0.197 (9.3) | +0.323 (7.7) | +0.383 (6.1) | +0.379 (4.5) | +0.313 (3.0) | -0.013 (-0.1) | -0.968 (-4.7) | 0.35 | 0.3–0.4 | 0.35 |
| RB | +0.220 (6.1) | +0.371 (5.2) | +0.465 (4.3) | +0.502 (3.5) | +0.485 (2.7) | +0.272 (1.1) | -0.507 (-1.4) | 0.4 | 0.35–0.55 | 0.45 |
| WR | +0.217 (6.8) | +0.359 (5.6) | +0.424 (4.5) | +0.412 (3.3) | +0.329 (2.1) | -0.059 (-0.3) | -1.168 (-3.8) | 0.35 | 0.25–0.4 | 0.325 |
| TE | +0.104 (2.7) | +0.148 (1.9) | +0.138 (1.2) | +0.080 (0.5) | -0.022 (-0.1) | -0.377 (-1.4) | -1.219 (-3.3) | 0.25 | 0.1–0.35 | 0.225 |
| Starters | +0.145 (4.0) | +0.230 (3.1) | +0.258 (2.4) | +0.237 (1.6) | +0.166 (0.9) | -0.133 (-0.5) | -0.958 (-2.7) | 0.3 | 0.2–0.45 | 0.325 |
| Rest | +0.221 (8.9) | +0.367 (7.4) | +0.442 (6.0) | +0.445 (4.6) | +0.381 (3.1) | +0.042 (0.2) | -0.972 (-4.1) | 0.35 | 0.3–0.4 | 0.35 |
| w + 2 | +0.227 (8.9) | +0.388 (7.6) | +0.489 (6.4) | +0.522 (5.2) | +0.497 (3.9) | +0.247 (1.4) | -0.575 (-2.4) | 0.4 | 0.35–0.5 | 0.425 |
| w + 3 | +0.195 (6.9) | +0.313 (5.6) | +0.353 (4.2) | +0.334 (3.0) | +0.265 (1.9) | -0.082 (-0.4) | -1.038 (-3.9) | 0.3 | 0.25–0.4 | 0.325 |
| w + 4, 5 | +0.179 (7.0) | +0.288 (5.6) | +0.334 (4.4) | +0.314 (3.1) | +0.224 (1.8) | -0.139 (-0.8) | -1.177 (-4.7) | 0.3 | 0.3–0.4 | 0.35 |
| Averaging control, all | +0.180 (8.9) | +0.297 (7.4) | +0.355 (5.9) | +0.350 (4.4) | +0.289 (2.9) | -0.005 (-0.0) | -0.880 (-4.5) | 0.35 | 0.3–0.35 | 0.325 |
| Averaging control, starters | +0.107 (3.2) | +0.166 (2.5) | +0.179 (1.8) | +0.151 (1.1) | +0.083 (0.5) | -0.178 (-0.8) | -0.881 (-2.7) | 0.3 | 0.15–0.4 | 0.275 |
| Game control, all | +0.017 (2.4) | +0.025 (1.8) | +0.026 (1.3) | +0.019 (0.7) | +0.005 (0.1) | -0.044 (-0.9) | -0.166 (-2.4) | 0.25 | 0.1–0.45 | 0.275 |
| Game control, TE | +0.040 (2.5) | +0.071 (2.2) | +0.093 (1.9) | +0.108 (1.7) | +0.116 (1.5) | +0.119 (1.1) | +0.064 (0.4) | 0.65 | 0.1–0.95 | 0.525 |

- **The registered decision:** `protocol.verdict` adopts on weekly MAE (sound path), ROS sum pooled z 5.6 and
  starters z 4.0, pick-right z 5.6: **passes**.
- **The registered reading: "model averaging".** `game_only_nested` z 1.5 and the primary against `base_later_nested`
  z 1.1; both needed 2. On the ROS sum the game does add a little (+0.10%, z 2.1; `game_only` +0.13%, z 3.2), mostly
  at RB and TE.
- **Fading.** +0.47% / +0.55% / +0.59% in 2022–24, +0.21% (z 1.4) in 2025, −0.01% (z −0.1) on 2026's eight origins.
  2026 passes the bar (z ≥ −1) but shows no gain. The ROS sum holds better (2026 +0.43%, z 1.2).
- **One share would do as well.** `one_b_nested` scores the same (+0.30%, z 5.0); the position split is not what earns it.
  The nested rule costs a little against the fixed 1/3 (−0.06%, z −1.8) because 2021 stays at the control and 2022's
  RB share is chosen from one season.
- **Not a level effect** (checked after the scores, not registered): the best single multiplier on C gains 0.04% (RB),
  0.00% (WR), 0.08% (TE); the share with D rescaled to C's level gains the same as the share itself (RB 0.46% against
  0.50%, WR 0.43% / 0.43%, TE 0.17% / 0.15%, in sample).

## The control: the same averaging on this week's number

Frame: every graded RB/WR/TE row of 2021–26 with a walk-forward Blend number (29,530 rows; `scripts/dev/redo_r1/frame.py`
on the v19 matrices and walk-forward files). Control = this week's number as served today, R1 on (RB/WR Base share
0.30 + 0.10 × the line term, QB-change lean, WR QB trigger 0.5, high-line clip 0.05): MAE 4.029; the Base alone 4.053.
Candidate = (1 − b) × served + b × Base, the same rule.

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Pooled | Starters |
|---|---|---|---|---|---|---|---|---|
| Weekly MAE | +0.00% (z 0.0) | -0.10% (z -1.8) | -0.01% (z -0.3) | +0.01% (z 0.4) | -0.03% (z -0.8) | -0.02% (z -0.6) | **-0.02% (z -1.7)** | +0.01% (z 0.3) |
| b chosen (RB / WR / TE) | control | 0.4 / 0.15 / 0.325 | 0.25 / 0.1 / 0.025 | 0.125 / 0.15 / 0.225 | 0.125 / 0.15 / 0.25 | 0.1 / 0.1 / 0.2 | | |

RB -0.05% (z -2.1), WR +0.00% (z 0.3), TE -0.05% (z -1.2).

| Share (in sample) | 0.05 | 0.1 | 0.2 | 0.3 | 0.5 | Optimum | Plateau |
|---|---|---|---|---|---|---|---|
| All | +0.002 (0.5) | +0.001 (0.1) | -0.013 (-0.7) | -0.042 (-1.5) | -0.134 (-2.9) | 0.05 | 0.0–0.15 |
| RB | -0.001 (-0.2) | -0.006 (-0.4) | -0.023 (-0.8) | -0.050 (-1.3) | -0.126 (-1.9) | 0.0 | 0.0–0.2 |
| WR | +0.005 (0.6) | +0.006 (0.4) | -0.005 (-0.2) | -0.036 (-0.8) | -0.141 (-1.9) | 0.1 | 0.0–0.2 |
| TE | +0.001 (0.1) | -0.001 (-0.1) | -0.017 (-0.4) | -0.045 (-0.7) | -0.129 (-1.2) | 0.05 | 0.0–0.3 |
| Starters | +0.012 (1.5) | +0.023 (1.4) | +0.028 (0.9) | +0.021 (0.4) | -0.023 (-0.3) | 0.2 | 0.0–0.45 |

- **More Base on top of what is served this week helps nothing**: every plateau contains 0, the lead's 1/3 costs
  0.05% (z −1.8), 0.5 costs 0.13% (z −2.9). "Averaging helps everywhere" is false.
- So the lead is not about the later game and not a general law of averaging. This week's number already holds
  its Base share (R1 derived 0.30 for RB/WR; TE's rows picked none). R1's flat share is applied to this week's row
  alone (`blend_model.r1_lean_weight`), so the later-week numbers hold none, and want about the same: RB 0.45,
  WR 0.325, TE 0.225. (That R1 is the cause was not tested; it is the reading that fits both results.)

## What moves on boards

Nothing: the switch is off. Switched on, a starter's later week would move (frame, against today's value):

| | b | Mean move (pts) | Mean signed | 95th pct | Largest | 2026 origins where the top 3 change |
|---|---|---|---|---|---|---|
| RB | 0.45 | 0.71 | +0.29 | 1.914 | 4.852 | 3 of 8 |
| WR | 0.325 | 0.507 | +0.27 | 1.295 | 3.374 | 2 of 8 |
| TE | 0.225 | 0.254 | +0.11 | 0.682 | 1.629 | 1 of 8 |

On: only the per-week numbers on the median basis (the weeks cards and Future lineups show). The sums (mean basis:
`ros.value`, drop cost, waivers, trades) do not move, because the share was not measured there (`BASE_BASES`).

## What was wired (OFF)

- `scripts/later_weeks.py`: `DERIVED_BASE = False`, `BASE_SHARE`, `BASE_BASES = ("median",)`, `base_share`,
  `with_base`; `weekly` takes `base_weeks` and `basis`. One method: `Ctx.ros_live` → `skill_ros_live` → `weekly`.
- `scripts/model.py`: `base_later_values` (own_model, i.e. `matrix.live` before the blend, on each week after next,
  RB/WR/TE only; full build runs and keeps `base_later_<season>_<week>.json`, fast build reads the copy, a replay
  runs nothing, a failed week keeps today's value and says so), `Ctx.base_later`, and the call in the build, made
  only when the switch is on.
- **Point-in-time:** `matrix.live(U, season, w)` for a later week is the Base's own path (the one `next_week_values`
  uses for w + 1), with `model.Data.lines`' estimated line where none is posted. On a live build nothing after today
  exists, so it is point-in-time. On a replay a later week's inputs would hold games played after the replayed
  week, so a replay never runs it. The Blend's `ctx.next_values` are not read: the Base numbers come before the blend.
- **Build-time cost (measured here: cache-only universe, every position, the gate running beside it, so an upper
  figure):** 92 to 106 seconds per later week cold (1.4 s for a repeat of the same week). `next_week_values`' docstring says 37 s for
  next week on CI's cached data. A full build at Week w runs 16 − w passes: Week 13 three (2 to 5 minutes), Week 5
  eleven (7 to 19 minutes). Over 19 regular builds a week that is far beyond the Actions budget (about 1,650 of 2,000
  minutes used); run only on the daily 04:10 build with the copy reused by the others it is still roughly 150 to 400
  minutes a month.
- Tests: `tests/test_derived_base.py` (14 tests, in `OFFLINE_TESTS`): off is identical on both bases and ignores the
  table; on is the derived share per position, median basis only, byes stay empty, a week without a Base number keeps
  today's value, QB/K untouched; the full/fast/replay paths of `base_later_values`. Breaking the switch check or
  widening `BASE_BASES` fails 2 and 3 tests. With numpy hidden and the network blocked the whole gate passes
  (`scripts/dev/gate.py --no-numpy`: 152 modules, 3,815 tests, OK).

## Before a switch-on (recommendation: leave OFF)

1. **Use the cheap member instead.** The averaging control (the Base's own next-week and neutral numbers, both
   already computed on every build) earns +0.27% of the +0.30% with no extra pass. It was a diagnostic here, so it
   needs its own registered primary; the board would also have to keep own_model's neutral number beside the
   Blend's. That removes the whole build cost.
2. **Mean basis.** The decisions read the mean-basis sums. The frame has no own_model mean for D, so the share was
   not tested there. A mean-basis frame is needed before the sums may read it.
3. **2026.** No gain on 2026's eight origins (weekly). Re-run at season end on the full season, with the re-check.
4. **Where the share belongs.** If later weeks simply lack R1's Base share, the cleaner fix may be inside the Blend
   (a Base share on the `later` recipe's next-week and neutral numbers, derived as R1 was), not a third member in
   `later_weeks`. Not tested here.

## How to re-run

```
python scripts/research_later_weeks.py                 # own_model rows (10 min); writes .cache/research_later_weeks_rows.json.gz
#   .cache/blend_recheck/vals_*.json from scripts/dev/blendrecheck/frame.py (see later_weeks_blend_recheck.md)
for p in RB WR TE: python scripts/dev/redo_r1/frame.py $p .cache/blend/mat .cache/blend/wf .cache/tridirect/cuts .cache/tridirect/r1
python scripts/dev/tridirect/base_avg.py register | frame | run
```

## Registry

| Idea | Variant | Role | Spec | Registered | Result |
|---|---|---|---|---|---|
| later_base_share | b_by_position_nested | primary | Frame: the Blend re-check frame rebuilt on this tree (own_model FIELDS_VERSION 19): research_later_weeks.build rows (origins 2021-26 weeks 2..15, RB/WR/TE, graded weeks w0+2..w0+5 he played for the same team) with the Blend's point-in-time next week N and neutral game (scripts/dev/blendrecheck/frame.py: export refitted as of each origin, scored through blend_live.healthy, recipe 'later'; origin week 2 has no export and is dropped). CONTROL = today's served later week, C = 0.5 N + 0.5 neutral on the Blend's median (both later-weeks switches are off). D = own_model's number for week w's own game as of the origin (research_later_weeks 'direct': the origin's fit on his origin row with the game inputs swapped for week w's, lines estimated where none are posted, as model.Data.lines does live). Candidate value = (1 - b) x C + b x D, b on 0..1 step 0.05; b = 0 scores exactly 0. The player-weeks are the ones the lead was found on (tri_direct, a diagnostic of the re-check): not a fresh sample; what is new is the registered rule, the walk-forward choice of b and the controls. Selection: plateau centre = the median of the grid values whose weekly MAE is within 1 SE (paired against the best, clustered by target team-game) of the best. Nested walk-forward: a season's rows take the plateau centre of the seasons before it (2021 at b = 0, the control); a cell under 300 earlier rows takes the pooled centre. PRIMARY: one b per position (RB, WR, TE), each from its own rows. Objective 1 (deciding): weekly MAE of weeks w0+2..w0+5, paired, clustered by target team-game, protocol.verdict with the sound path open, targeted rows = starters (top 24 RB/WR, top 12 TE by the Blend's level at the origin). Objective 2: ROS-sum MAE (one row per player-origin: the sum of his graded weeks against the sum of the values; clustered by team-season). Checks: pick-right on same-origin same-position pairs whose control values are within 10%, and the starters cell on both objectives. DECISION RULE, fixed now: PASSES when protocol.verdict adopts on objective 1 AND, on objective 2, pooled z >= -1 and starters z >= -1 AND pick-right (all pairs) z >= -1. If it passes it is wired behind a switch, OFF, with b per position = the 2021-26 plateau centre of its rows. If it fails nothing is wired. HOW IT IS READ, fixed now: 'the later game' only if `game_only_nested` gains with z >= 2 and the primary beats `base_later_nested` paired with z >= 2; otherwise 'model averaging'. 'Averaging helps everywhere' if `this_week_control` gains with pooled z >= 2; that control is never adopted from here (this week's Base share is blend_model.R1_DERIVED's, with its own registered derivation). | 2026-12-24T00:03:04 | weekly +0.300% z 4.91, 6 seasons, 2026 z -0.05785676473334777, starters +0.207% z 1.8864346537890575; ROS sum +0.830% z 5.6, starters z 3.9596636674799264; pick-right +2.24 pts z 5.61; adopt True (sound); decision {"weekly_adopt": true, "ros_pooled_z": 5.6, "ros_starters_z": 3.9596636674799264, "pick_right_z": 5.61, "passes": true, "reading": "model averaging", "averaging_helps_this_week": false} |
| later_base_share | one_b_nested | diagnostic | Frame: the Blend re-check frame rebuilt on this tree (own_model FIELDS_VERSION 19): research_later_weeks.build rows (origins 2021-26 weeks 2..15, RB/WR/TE, graded weeks w0+2..w0+5 he played for the same team) with the Blend's point-in-time next week N and neutral game (scripts/dev/blendrecheck/frame.py: export refitted as of each origin, scored through blend_live.healthy, recipe 'later'; origin week 2 has no export and is dropped). CONTROL = today's served later week, C = 0.5 N + 0.5 neutral on the Blend's median (both later-weeks switches are off). D = own_model's number for week w's own game as of the origin (research_later_weeks 'direct': the origin's fit on his origin row with the game inputs swapped for week w's, lines estimated where none are posted, as model.Data.lines does live). Candidate value = (1 - b) x C + b x D, b on 0..1 step 0.05; b = 0 scores exactly 0. The player-weeks are the ones the lead was found on (tri_direct, a diagnostic of the re-check): not a fresh sample; what is new is the registered rule, the walk-forward choice of b and the controls. Selection: plateau centre = the median of the grid values whose weekly MAE is within 1 SE (paired against the best, clustered by target team-game) of the best. Nested walk-forward: a season's rows take the plateau centre of the seasons before it (2021 at b = 0, the control); a cell under 300 earlier rows takes the pooled centre. One b for every position. | 2026-12-24T00:03:04 | weekly +0.300% z 4.97, 6 seasons, 2026 z 0.2454898176549628, starters +0.200% z 1.8984647205853336; ROS sum +0.790% z 5.1, starters z 3.8020940201654922; pick-right +2.25 pts z 5.65; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| later_base_share | tri_direct_fixed | diagnostic | Frame: the Blend re-check frame rebuilt on this tree (own_model FIELDS_VERSION 19): research_later_weeks.build rows (origins 2021-26 weeks 2..15, RB/WR/TE, graded weeks w0+2..w0+5 he played for the same team) with the Blend's point-in-time next week N and neutral game (scripts/dev/blendrecheck/frame.py: export refitted as of each origin, scored through blend_live.healthy, recipe 'later'; origin week 2 has no export and is dropped). CONTROL = today's served later week, C = 0.5 N + 0.5 neutral on the Blend's median (both later-weeks switches are off). D = own_model's number for week w's own game as of the origin (research_later_weeks 'direct': the origin's fit on his origin row with the game inputs swapped for week w's, lines estimated where none are posted, as model.Data.lines does live). Candidate value = (1 - b) x C + b x D, b on 0..1 step 0.05; b = 0 scores exactly 0. The player-weeks are the ones the lead was found on (tri_direct, a diagnostic of the re-check): not a fresh sample; what is new is the registered rule, the walk-forward choice of b and the controls. The lead as found: b = 1/3 everywhere, no fitting (now with own_model v19's D). | 2026-12-24T00:03:04 | weekly +0.360% z 5.23, 6 seasons, 2026 z 0.3295997167988223, starters +0.256% z 2.105846906074372; ROS sum +0.960% z 5.54, starters z 4.018776565899876; pick-right +2.59 pts z 5.78; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| later_base_share | base_later_nested | diagnostic | Frame: the Blend re-check frame rebuilt on this tree (own_model FIELDS_VERSION 19): research_later_weeks.build rows (origins 2021-26 weeks 2..15, RB/WR/TE, graded weeks w0+2..w0+5 he played for the same team) with the Blend's point-in-time next week N and neutral game (scripts/dev/blendrecheck/frame.py: export refitted as of each origin, scored through blend_live.healthy, recipe 'later'; origin week 2 has no export and is dropped). CONTROL = today's served later week, C = 0.5 N + 0.5 neutral on the Blend's median (both later-weeks switches are off). D = own_model's number for week w's own game as of the origin (research_later_weeks 'direct': the origin's fit on his origin row with the game inputs swapped for week w's, lines estimated where none are posted, as model.Data.lines does live). Candidate value = (1 - b) x C + b x D, b on 0..1 step 0.05; b = 0 scores exactly 0. The player-weeks are the ones the lead was found on (tri_direct, a diagnostic of the re-check): not a fresh sample; what is new is the registered rule, the walk-forward choice of b and the controls. Selection: plateau centre = the median of the grid values whose weekly MAE is within 1 SE (paired against the best, clustered by target team-game) of the best. Nested walk-forward: a season's rows take the plateau centre of the seasons before it (2021 at b = 0, the control); a cell under 300 earlier rows takes the pooled centre. AVERAGING CONTROL (later weeks): the same rule per position with D replaced by own_model's own later-week value, 0.5 x own N + 0.5 x own neutral (no later game in it). If this gains as much as the primary, the lead is two models averaging each other out, not the later week's game. Also reported: the primary against this variant, paired. | 2026-12-24T00:03:04 | weekly +0.270% z 4.5, 6 seasons, 2026 z -0.3286554426921443, starters +0.166% z 1.565190633011662; ROS sum +0.730% z 5.02, starters z 3.2615701100576024; pick-right +2.15 pts z 5.18; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| later_base_share | game_only_nested | diagnostic | Frame: the Blend re-check frame rebuilt on this tree (own_model FIELDS_VERSION 19): research_later_weeks.build rows (origins 2021-26 weeks 2..15, RB/WR/TE, graded weeks w0+2..w0+5 he played for the same team) with the Blend's point-in-time next week N and neutral game (scripts/dev/blendrecheck/frame.py: export refitted as of each origin, scored through blend_live.healthy, recipe 'later'; origin week 2 has no export and is dropped). CONTROL = today's served later week, C = 0.5 N + 0.5 neutral on the Blend's median (both later-weeks switches are off). D = own_model's number for week w's own game as of the origin (research_later_weeks 'direct': the origin's fit on his origin row with the game inputs swapped for week w's, lines estimated where none are posted, as model.Data.lines does live). Candidate value = (1 - b) x C + b x D, b on 0..1 step 0.05; b = 0 scores exactly 0. The player-weeks are the ones the lead was found on (tri_direct, a diagnostic of the re-check): not a fresh sample; what is new is the registered rule, the walk-forward choice of b and the controls. Selection: plateau centre = the median of the grid values whose weekly MAE is within 1 SE (paired against the best, clustered by target team-game) of the best. Nested walk-forward: a season's rows take the plateau centre of the seasons before it (2021 at b = 0, the control); a cell under 300 earlier rows takes the pooled centre. GAME CONTROL: value = C + g x (D - (0.5 x own N + 0.5 x own neutral)): the Blend's level kept, only own_model's view of week w's game (against its own next-week/neutral mix) added, g per position by the same rule on 0..1. | 2026-12-24T00:03:04 | weekly +0.030% z 1.46, 6 seasons, 2026 z 0.1706193628407529, starters +0.051% z 1.0740830353717175; ROS sum +0.130% z 3.17, starters z 2.67391661507381; pick-right +0.04 pts z 0.35; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| later_base_share | this_week_control | diagnostic | THIS-WEEK CONTROL. Frame: every graded RB/WR/TE row of 2021-26 with a walk-forward Blend number (scripts/dev/redo_r1/frame.py on the v19 matrices and walk-forward files). CONTROL = this week's number as served today: recipe + shift, the Base lean with blend_model.R1_DERIVED on (RB/WR base 0.30 + max 0.10 x the line term, the QB-change lean), triggered recency (WR qb 0.5), the high-line lift (clip 0.05). Candidate = (1 - b) x served + b x own_model's walk-forward number on the same row: the SAME averaging on top of what is served. Selection: plateau centre = the median of the grid values whose weekly MAE is within 1 SE (paired against the best, clustered by target team-game) of the best. Nested walk-forward: a season's rows take the plateau centre of the seasons before it (2021 at b = 0, the control); a cell under 300 earlier rows takes the pooled centre. One b per position; weekly MAE, paired, clustered by team-game; starters = the frame's top 24 by the reference number. If averaging in the Base helps here as much as in later weeks, the lead is about averaging, not about later weeks. Never adopted from here. | 2026-12-24T00:03:04 | this week -0.020% z -1.69, 5 seasons, 2026 z -0.6465399109338025, starters +0.007% z 0.26730090485431884; picks {"2022/RB": 0.4, "2022/TE": 0.325, "2022/WR": 0.15, "2023/RB": 0.25, "2023/TE": 0.025, "2023/WR": 0.1, "2024/RB": 0.125, "2024/TE": 0.225, "2024/WR": 0.15, "2025/RB": 0.125, "2025/TE": 0.25, "2025/WR": 0.15, "2026/RB": 0.1, "2026/TE": 0.2, "2026/WR": 0.1}; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| later_base_share | by_horizon_nested | diagnostic | Frame: the Blend re-check frame rebuilt on this tree (own_model FIELDS_VERSION 19): research_later_weeks.build rows (origins 2021-26 weeks 2..15, RB/WR/TE, graded weeks w0+2..w0+5 he played for the same team) with the Blend's point-in-time next week N and neutral game (scripts/dev/blendrecheck/frame.py: export refitted as of each origin, scored through blend_live.healthy, recipe 'later'; origin week 2 has no export and is dropped). CONTROL = today's served later week, C = 0.5 N + 0.5 neutral on the Blend's median (both later-weeks switches are off). D = own_model's number for week w's own game as of the origin (research_later_weeks 'direct': the origin's fit on his origin row with the game inputs swapped for week w's, lines estimated where none are posted, as model.Data.lines does live). Candidate value = (1 - b) x C + b x D, b on 0..1 step 0.05; b = 0 scores exactly 0. The player-weeks are the ones the lead was found on (tri_direct, a diagnostic of the re-check): not a fresh sample; what is new is the registered rule, the walk-forward choice of b and the controls. Selection: plateau centre = the median of the grid values whose weekly MAE is within 1 SE (paired against the best, clustered by target team-game) of the best. Nested walk-forward: a season's rows take the plateau centre of the seasons before it (2021 at b = 0, the control); a cell under 300 earlier rows takes the pooled centre. b per horizon (w0+2, w0+3, w0+4 and 5 together), pooled over positions: does the Base share change with distance. | 2026-12-24T00:03:04 | weekly +0.310% z 5.02, 6 seasons, 2026 z 0.26534340018450886, starters +0.201% z 1.8663205604782647; ROS sum +0.820% z 5.27, starters z 3.7846281179941244; pick-right +2.28 pts z 5.6; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| later_base_share | in_sample | diagnostic | Frame: the Blend re-check frame rebuilt on this tree (own_model FIELDS_VERSION 19): research_later_weeks.build rows (origins 2021-26 weeks 2..15, RB/WR/TE, graded weeks w0+2..w0+5 he played for the same team) with the Blend's point-in-time next week N and neutral game (scripts/dev/blendrecheck/frame.py: export refitted as of each origin, scored through blend_live.healthy, recipe 'later'; origin week 2 has no export and is dropped). CONTROL = today's served later week, C = 0.5 N + 0.5 neutral on the Blend's median (both later-weeks switches are off). D = own_model's number for week w's own game as of the origin (research_later_weeks 'direct': the origin's fit on his origin row with the game inputs swapped for week w's, lines estimated where none are posted, as model.Data.lines does live). Candidate value = (1 - b) x C + b x D, b on 0..1 step 0.05; b = 0 scores exactly 0. The player-weeks are the ones the lead was found on (tri_direct, a diagnostic of the re-check): not a fresh sample; what is new is the registered rule, the walk-forward choice of b and the controls. b per position at its 2021-26 pooled optimum; in sample, not a test: the ceiling. | 2026-12-24T00:03:04 | weekly +0.370% z 5.01, 6 seasons, 2026 z 0.08140673424410015, starters +0.249% z 1.8811346499817607; ROS sum +1.030% z 5.7, starters z 3.889595622281351; pick-right +2.58 pts z 5.76; adopt False (not the pre-registered primary variant (diagnostic variant)) |
