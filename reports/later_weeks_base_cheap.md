# Later weeks: the cheap Base share (own_model's own next-week / neutral mix), on both bases

24 Dec 2026. Follows `reports/later_weeks_base_avg.md` ("Before a switch-on", points 1, 2 and 4). Script:
`scripts/dev/basecheap/base_cheap.py`. Numbers: `reports/later_weeks_base_cheap.json`. Registry:
`reports/registry/later_weeks_base_cheap.jsonl` (6 variants, registered and committed before any score).

## Verdict

- **The registered primary passes on both bases, by the sound path.** A week after next = (1 − b) × today's Blend
  value + b × own_model's own (0.5 next week + 0.5 neutral game), b per position, nested walk-forward.
  Median basis: weekly MAE **+0.27% (z 4.5)**. Mean basis: ROS-sum MAE **+0.80% (z 4.1)**. Pick-right on close pairs
  +2.1 points on both (z 5.2 and 5.3). Derived b: median **RB 0.45, WR 0.35, TE 0.15**; mean **RB 0.60, WR 0.50,
  TE 0.225**.
- **It costs nothing to build.** Both Base numbers are already on every build, full and fast, before the blend
  replaces them. No extra model pass (the first version: 92 to 106 seconds per later week).
- **Wired behind `later_weeks.DERIVED_BASE_CHEAP`, OFF, read by both bases.** Three things weigh against a
  switch-on today: 2026 shows no gain on either basis (median −0.06%, mean −0.14%, both z −0.3); starters gain
  little on the mean basis (+0.36%, z 1.1); and a flat 0.30 at RB/WR with nothing fitted (R1's share) does as well or
  better. No live replay was run with the switch on.

## The frame

- The frame of the first run, unchanged: 55,658 graded player-weeks (weeks w + 2 to w + 5), 20,228 player-origins,
  origins 2021–26 weeks 3–15, RB 16,380 / WR 26,793 / TE 12,485, starters 12,533 (top 24 RB/WR, top 12 TE by the
  Blend's level at the origin).
- **Control C** = today's served later week, 0.5 × Blend next week + 0.5 × Blend neutral game, on each basis.
  **B** = own_model's own later value on the same basis, 0.5 × its next week + 0.5 × its neutral game.
- **Median leg:** loss = weekly MAE, clustered by team-game. The same rows the averaging control was scored on in the
  first run, so this leg is a confirmation with a registered rule, not new evidence (it reproduces +0.27%, z 4.5).
- **Mean leg (new):** loss = ROS-sum MAE (one row per player-origin: the sum of his graded weeks against the sum of
  the mean-basis values; clustered by team-season). The Blend's means come from the re-check's point-in-time values.
  own_model's means were rebuilt on this tree (`scripts/dev/rosstack/mean_frame.py`: 78,386 rows, 0 differ from the
  cached frame; own level check against the frame: max difference 0.0).

| | Weekly MAE, C alone | Weekly MAE, B alone | ROS-sum MAE, C alone | ROS-sum MAE, B alone | Corr. C–B (RB / WR / TE) |
|---|---|---|---|---|---|
| Median basis | 4.780 | 4.822 | 9.503 | 9.595 | 0.963 / 0.939 / 0.961 |
| Mean basis | 4.926 | 4.918 | 9.424 | 9.439 | 0.967 / 0.940 / 0.972 |

On the mean basis the Base alone is about as good as the Blend alone, which is why that leg wants a larger share.

**Caveats of the frame**

- Same player-weeks as the lead and the first run. Only the mean leg and the R1 diagnostic are new scores.
- The Blend values and the frame were copied from the tridirect worktree's `.cache` (read only there); nothing was
  refitted on the Blend side.
- The frame builder's spot check still prints "level vs walk-forward: 1,555 rows, max |diff| 5.70". Not
  investigated, as in the first run.
- 2021 is the control by construction in every nested variant (no earlier season to choose b from).

## Results (each against today's value on its own basis; walk-forward)

| Variant | Role | Basis | Weekly MAE | 2026 | Starters | ROS sum | 2026 | Starters | Pick-right (pts) |
|---|---|---|---|---|---|---|---|---|---|
| `cheap_b_by_position_nested` | **primary** | median | **+0.27% (z 4.5)** | −0.06% (z −0.3) | +0.17% (z 1.6) | +0.73% (z 5.0) | +0.03% (z 0.1) | +0.94% (z 3.3) | +2.15 (z 5.2); starter pairs +0.83 (z 1.6) |
| | | mean | +0.45% (z 5.9) | +0.10% (z 0.5) | +0.06% (z 0.5) | **+0.80% (z 4.1)** | −0.14% (z −0.3) | +0.36% (z 1.1) | +2.08 (z 5.3); starter pairs +0.80 (z 1.7) |
| `r1_flat_030` (RB/WR 0.30, TE 0) | diagnostic | median | +0.32% (z 6.0) | +0.05% (z 0.4) | +0.18% (z 1.9) | +0.84% (z 6.2) | +0.15% (z 0.6) | +0.93% (z 3.6) | +2.29 (z 5.6); starter pairs +1.03 (z 2.2) |
| | | mean | +0.45% (z 8.8) | +0.17% (z 1.4) | +0.12% (z 1.5) | +0.88% (z 7.0) | +0.17% (z 0.6) | +0.55% (z 2.5) | +2.50 (z 6.3); starter pairs +1.08 (z 2.8) |
| primary against `r1_flat_030` | paired | median | −0.05% (z −1.6) | −0.11% (z −1.8) | −0.01% (z −0.2) | −0.11% (z −1.2) | −0.12% (z −1.1) | +0.01% (z 0.1) | +0.03 (z 0.1) |
| | | mean | +0.00% (z 0.0) | −0.07% (z −0.7) | −0.06% (z −0.9) | −0.09% (z −0.8) | −0.31% (z −1.1) | −0.19% (z −1.0) | −0.10 (z −0.4) |
| `one_b_nested` | diagnostic | median | +0.28% (z 4.8) | +0.06% (z 0.3) | +0.16% (z 1.6) | +0.68% (z 4.5) | +0.11% (z 0.3) | +0.91% (z 3.2) | +2.19 (z 5.3) |
| | | mean | +0.49% (z 6.0) | +0.20% (z 0.9) | +0.10% (z 0.8) | +0.82% (z 4.0) | −0.04% (z −0.1) | +0.49% (z 1.4) | +2.09 (z 5.3) |
| `median_b_on_mean` | diagnostic | mean | +0.40% (z 7.0) | +0.13% (z 0.8) | +0.12% (z 1.3) | +0.74% (z 5.2) | −0.02% (z −0.1) | +0.50% (z 2.0) | +1.93 (z 5.4) |
| mean primary against it | paired | mean | +0.05% (z 2.3) | −0.03% (z −0.6) | −0.06% (z −1.5) | +0.05% (z 0.9) | −0.12% (z −0.8) | −0.13% (z −1.3) | +0.26 (z 1.8) |
| `vs_direct` (cheap against the first run's primary; + = cheap better) | paired | median | −0.03% (z −1.1) | −0.05% (z −0.5) | −0.04% (z −0.7) | −0.10% (z −2.1) | −0.40% (z −2.4) | −0.22% (z −2.1) | +0.01 (z 0.1) |
| `in_sample` | ceiling, not a test | median | +0.35% (z 4.9) | −0.01% (z −0.0) | +0.17% (z 1.4) | +0.92% (z 5.2) | +0.08% (z 0.3) | +1.12% (z 3.2) | +2.50 (z 5.5) |
| | | mean | +0.59% (z 6.9) | +0.11% (z 0.6) | +0.07% (z 0.5) | +1.07% (z 5.0) | −0.10% (z −0.2) | +0.56% (z 1.4) | +2.73 (z 6.1) |

Every variant won or tied 6 of 6 seasons against today's value on both losses (2021 a tie by construction for the
nested ones).

**The registered decision** (`protocol.verdict` per leg, then the checks):

| Leg | Verdict on its loss | Path | Expected realised | Pick-right z | Starters z | Its other loss | Passes |
|---|---|---|---|---|---|---|---|
| Median (weekly MAE) | adopt | sound | about +0.04% | 5.2 | 1.6 | ROS sum z 5.0, starters z 3.3 | yes |
| Mean (ROS-sum MAE) | adopt | sound | about +0.13% | 5.3 | 1.1 | weekly z 5.9 | yes |

Both legs take the sound path, not the 2-SE or small-win path: the median leg is under the 0.5% size floor and is
slightly worse on 2026; the mean leg is slightly worse on 2026.

## By season

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| **Primary, median: weekly** | control | +0.50% (z 3.7) | +0.53% (z 3.1) | +0.56% (z 3.5) | +0.11% (z 0.7) | **−0.06% (z −0.3)** |
| Primary, median: ROS sum | control | +1.16% (z 4.0) | +1.28% (z 3.8) | +1.29% (z 2.5) | +0.57% (z 1.3) | +0.03% (z 0.1) |
| **Primary, mean: ROS sum** | control | +1.50% (z 3.9) | +1.44% (z 3.8) | +1.14% (z 1.8) | +0.78% (z 1.3) | **−0.14% (z −0.3)** |
| Primary, mean: weekly | control | +0.78% (z 4.2) | +0.82% (z 4.2) | +0.60% (z 2.7) | +0.44% (z 2.1) | +0.10% (z 0.5) |
| b chosen, median (RB / WR / TE) | control | 0.225 / 0.325 / 0.175 | 0.45 / 0.325 / 0.175 | 0.475 / 0.325 / 0.175 | 0.525 / 0.375 / 0.2 | 0.525 / 0.35 / 0.175 |
| b chosen, mean (RB / WR / TE) | control | 0.475 / 0.4 / 0.2 | 0.7 / 0.35 / 0.25 | 0.575 / 0.55 / 0.25 | 0.7 / 0.475 / 0.225 | 0.625 / 0.475 / 0.225 |
| R1 flat 0.30, median: weekly | +0.28% (z 1.8) | +0.56% (z 4.2) | +0.47% (z 3.5) | +0.45% (z 3.5) | +0.15% (z 1.3) | +0.05% (z 0.4) |
| R1 flat 0.30, mean: ROS sum | +0.95% (z 2.6) | +1.14% (z 4.2) | +1.32% (z 5.5) | +0.93% (z 2.8) | +0.75% (z 2.3) | +0.17% (z 0.6) |

- **The gain fades, as in the first run.** 2022–24 carry it; 2025 is about a third of that; 2026 (eight origins) is
  nothing. 2026 clears the bar (z ≥ −1) on both legs and shows no gain on either.
- 2026's own curve is flat around zero: median plateau 0.05–0.45 (best 0.20, +0.10%, z 1.0), mean plateau 0.00–0.60
  (best 0.25, +0.16%, z 0.8). The walk-forward shares used on 2026 (RB 0.525 median, 0.625 mean) sit at or past the
  top of those plateaus.

## What moves for starters

**Accuracy, starters only** (primary, walk-forward):

| | Starters, all | RB | WR | TE | Non-starters |
|---|---|---|---|---|---|
| Median: weekly MAE | +0.17% (z 1.6) | +0.20% (z 1.0) | +0.18% (z 1.1) | +0.04% (z 0.4) | +0.36% (z 5.3) |
| Median: ROS sum | +0.94% (z 3.3) | +1.34% (z 2.7) | +0.80% (z 1.9) | +0.31% (z 1.1) | +0.71% (z 4.3) |
| Mean: ROS sum | +0.36% (z 1.1) | +0.10% (z 0.2) | +0.80% (z 1.5) | −0.02% (z −0.1) | +1.05% (z 4.6) |
| Mean: weekly MAE | +0.06% (z 0.5) | +0.06% (z 0.3) | +0.09% (z 0.5) | −0.02% (z −0.2) | +0.68% (z 7.5) |

- **On the mean basis the gain is mostly outside the starters.** Starters pass the bar and gain little; RB and TE
  starters gain nothing measurable. The decision sums (drop cost, waivers, trades) mostly compare bench players and
  free agents, where the gain is.
- **Starters want a smaller mean-basis share than the one derived.** Their plateau on the mean ROS sum is 0.25–0.55
  (centre 0.40); the derived RB share is 0.60. On the median basis starters and all rows agree (0.15–0.40 against
  0.30–0.35).
- By position, all rows: median weekly RB +0.37% (z 3.1), WR +0.33% (z 3.7), TE +0.09% (z 1.5); mean ROS sum RB
  +0.97% (z 2.7), WR +1.04% (z 3.5), TE +0.13% (z 0.8). **TE is not shown to want a share:** its plateau reaches
  0.05 on the median and 0.00 on the mean.
- Pick-right by position, mean basis: RB +2.14 pts (z 3.4), WR +2.45 (z 5.2), TE +0.03 (z 0.1).

**Size of the move, a starter's later week** (switched on, at the derived shares, against today's value):

| Basis | Pos | b | Mean move, one week (pts) | Mean signed | 95th pct | Largest | Mean move, 4-week sum | 95th pct, sum | 2026 origins where the top 3 change |
|---|---|---|---|---|---|---|---|---|---|
| Median | RB | 0.45 | 0.60 | +0.23 | 1.70 | 4.82 | 1.77 | 5.35 | 3 of 8 |
| Median | WR | 0.35 | 0.52 | +0.26 | 1.36 | 3.64 | 1.55 | 4.62 | 3 of 8 |
| Median | TE | 0.15 | 0.15 | +0.05 | 0.39 | 0.95 | 0.43 | 1.26 | 0 of 8 |
| Mean | RB | 0.60 | 0.71 | +0.05 | 2.06 | 5.75 | 2.10 | 6.31 | 0 of 8 |
| Mean | WR | 0.50 | 0.66 | +0.11 | 1.74 | 5.45 | 1.95 | 5.85 | 3 of 8 |
| Mean | TE | 0.225 | 0.18 | −0.03 | 0.49 | 1.02 | 0.53 | 1.63 | 2 of 8 |

Switched on, the shown weeks (median) and the sums (mean: `ros.value`, drop cost, waivers, trades) both move, each
with its own share. Off, nothing moves.

## The curves (gain against b = 0, %; z; in sample)

| Share | 0.1 | 0.2 | 0.3 | 0.4 | 0.5 | 0.7 | 1.0 | Optimum | Plateau | Centre |
|---|---|---|---|---|---|---|---|---|---|---|
| Median weekly, all | +0.180 (8.9) | +0.297 (7.4) | +0.355 (5.9) | +0.350 (4.4) | +0.289 (2.9) | −0.005 (−0.0) | −0.880 (−4.5) | 0.35 | 0.30–0.35 | 0.325 |
| Median weekly, RB | +0.190 (5.8) | +0.325 (5.0) | +0.417 (4.3) | +0.462 (3.6) | +0.456 (2.8) | +0.305 (1.4) | −0.335 (−1.1) | 0.45 | 0.35–0.55 | 0.45 |
| Median weekly, WR | +0.217 (7.0) | +0.361 (5.8) | +0.433 (4.7) | +0.427 (3.5) | +0.353 (2.3) | −0.003 (−0.0) | −1.046 (−3.5) | 0.35 | 0.30–0.40 | 0.35 |
| Median weekly, TE | +0.063 (1.8) | +0.079 (1.1) | +0.041 (0.4) | −0.043 (−0.3) | −0.168 (−1.0) | −0.541 (−2.2) | −1.368 (−3.9) | 0.20 | 0.05–0.25 | 0.15 |
| Median weekly, starters | +0.107 (3.2) | +0.166 (2.5) | +0.179 (1.8) | +0.151 (1.1) | +0.083 (0.5) | −0.178 (−0.8) | −0.881 (−2.7) | 0.30 | 0.15–0.40 | 0.275 |
| Median weekly, 2026 | +0.071 (1.5) | +0.098 (1.0) | +0.081 (0.6) | +0.023 (0.1) | −0.068 (−0.3) | −0.365 (−1.1) | −1.104 (−2.3) | 0.20 | 0.05–0.45 | 0.25 |
| Mean ROS sum, all | +0.413 (8.7) | +0.728 (7.7) | +0.948 (6.7) | +1.069 (5.7) | +1.090 (4.7) | +0.870 (2.7) | −0.155 (−0.3) | 0.45 | 0.40–0.60 | 0.50 |
| Mean ROS sum, RB | +0.417 (5.9) | +0.761 (5.5) | +1.024 (5.0) | +1.206 (4.4) | +1.322 (3.9) | +1.325 (2.8) | +0.690 (1.1) | 0.60 | 0.45–0.75 | 0.60 |
| Mean ROS sum, WR | +0.530 (7.0) | +0.933 (6.1) | +1.214 (5.3) | +1.368 (4.5) | +1.388 (3.7) | +1.108 (2.1) | −0.157 (−0.2) | 0.45 | 0.40–0.60 | 0.50 |
| Mean ROS sum, TE | +0.082 (1.0) | +0.110 (0.7) | +0.082 (0.4) | +0.003 (0.0) | −0.140 (−0.4) | −0.595 (−1.1) | −1.659 (−2.1) | 0.20 | 0.00–0.45 | 0.225 |
| Mean ROS sum, starters | +0.252 (3.1) | +0.436 (2.7) | +0.548 (2.3) | +0.596 (1.9) | +0.552 (1.4) | +0.232 (0.4) | −0.873 (−1.2) | 0.40 | 0.25–0.55 | 0.40 |
| Mean ROS sum, 2026 | +0.103 (1.0) | +0.161 (0.8) | +0.161 (0.5) | +0.106 (0.2) | −0.038 (−0.1) | −0.494 (−0.6) | −1.521 (−1.3) | 0.25 | 0.00–0.60 | 0.30 |

Wide, flat tops: any share from about 0.2 to 0.5 at RB/WR earns most of the gain. The z falls as the share rises
(a small share is the surest; the largest gain is less sure).

## The diagnostic: do later weeks just lack R1's share?

- **A flat 0.30 at RB/WR and none at TE, nothing fitted, does as well or better than the fitted shares.** Median
  weekly +0.32% (z 6.0) against the primary's +0.27%; mean ROS sum +0.88% (z 7.0) against +0.80%. It is positive in
  every season on both bases, 2026 included (+0.05%, +0.17%; neither is significant).
- Paired, the primary against it: median −0.05% (z −1.6), mean ROS sum −0.09% (z −0.8). Registered reading: R1's
  flat share is within 1 SE of the primary on the mean leg and ahead of it on the median leg, so **"later weeks
  lack the Base share this week already has" fits**. It is not proven to be the cause.
- Part of that edge is 2021, where the nested primary is the control and the flat share is not (median +0.28%,
  mean ROS +0.95% in 2021). From 2022 the two trade seasons: median −0.06, +0.07, +0.12, −0.04, −0.11 points of a
  percent.
- The mean-basis optimum (0.45–0.60) is above 0.30, but the fitted mean shares do not beat 0.30 out of sample.
  The fitted position split and the higher mean share are not shown to earn anything.
- `median_b_on_mean`: the median table used on the mean basis scores +0.74% (z 5.2) on the ROS sum; the mean's
  own table beats it by +0.05% (z 0.9) and is worse for starters (−0.13%, z −1.3). One table for both bases would
  do.
- **Against the expensive version** (`vs_direct`, median basis): weekly −0.03% (z −1.1), level. On the ROS sum the
  expensive one is ahead by 0.10% (z 2.1), and by 0.40% on 2026 (z 2.4). The later game adds a little to the sums
  and nothing measurable to the weekly number; the cheap version gives that up.

## Live availability (task 2)

Both Base numbers are on every build, before the blend, at no cost.

| Number | Where it is made | Full build | Fast (team-news) build | After the blend |
|---|---|---|---|---|
| Base next week (median `healthy`, `mean`) | `model.next_week_values` → `matrix.live(week + 1)`; shared key `("next", wk)` | run, copy kept (`next_values_<season>_<week>.json`) | the full build's copy, which is own_model's (saved before the blend) | `ctx.next_values` holds the Blend's; the shared key still holds own_model's |
| Base neutral game (`neutral_med`, `neutral`) and level | `matrix.live(week)`, on every entry; shared key `("live", wk)` | run | run | `ctx.matrix_values` holds the Blend's; the shared key still holds own_model's |

- `blend_live.merged` copies each entry, so the shared dicts keep own_model's numbers. `model._raw_values` already
  reads them for the with/without mix. The wiring keeps a reference to the two dicts (`ctx.base_raw_values`) and
  reads them per player (`Ctx.base_own`).
- **Timing:** no model pass. `skill_ros_live` per call, synthetic board: 4.5 µs off, 4.8 µs on. Against 92 to 106
  seconds per later week for the first version (2 to 19 minutes a full build).
- **Gaps, each handled as today:** no next-week row (his bye, or a fast build with no copy) → own_model's level
  stands in, as the Blend's does; no neutral game → no Base number, the week keeps today's value; a replay reads the
  same two passes it already runs, so it is point-in-time.
- **Not in the Base number:** the with/without mix (`with_without.MIX_NEXT` moves next week after the blend) and
  plays-hurt. The share was measured without them.
- **Not checked:** a live build or replay with the switch on. This was verified by reading the code and by unit
  tests on synthetic data only (no live change was allowed here).

## What was wired (OFF)

- `scripts/later_weeks.py`: `DERIVED_BASE_CHEAP = False`, `CHEAP_SHARE` (per basis and position), `CHEAP_NEXT`,
  `cheap_share`, `base_own_value`, `with_cheap_base`; `weekly` takes `base_own`. One method: `Ctx.ros_live` →
  `skill_ros_live` → `later_weeks.weekly`, the only caller of the later-week value.
- `scripts/model.py`: `Ctx.base_own` (own_model's next week, neutral game and level on the asked basis),
  `ctx.base_raw_values` set in the build only when the switch is on, and `skill_ros_live` passing the Base value for
  the basis it was asked for. Both bases read it: "median" (the shown weeks) and "mean" (the sums).
- **One Base share, never two:** a week that takes the cheap share does not also take `DERIVED_BASE`'s per-week
  share. `base_own_value` never reads `DERIVED_NEXT` or `DERIVED_STACK`. With `DERIVED_STACK` on the share would sit
  on top of the stack; that combination was not measured.
- Tests: `tests/test_base_cheap.py` (13 tests, in `OFFLINE_TESTS`): off is identical on both bases, ignores the
  table and reads nothing; on is the derived share per position and basis, byes stay empty, no Base number keeps
  today's value, QB/K/DEF untouched, never two shares, the board serves both bases. Six deliberate breaks (switch
  check, basis ignored, two shares, the model's switch guard, median reading the mean, the 0.5 mix) each fail 1 to 3
  tests. With numpy hidden: and the network blocked the whole gate passes
  (`scripts/dev/gate.py --no-numpy`: 153 modules, 3,828 tests, OK).

## Before a switch-on (recommendation: leave OFF for now)

1. **Which table.** The registered rule wired the fitted shares. The flat 0.30 / 0.30 / 0 scores the same or
   better with nothing fitted, holds on 2026, is kinder to starters on the mean basis, and matches what this week's
   number already does. It was a diagnostic, so it needs the owner's call or its own registered primary. If the
   share belongs in the Blend's `later` recipe instead (so the ledger and the page read one number), that is a
   Blend change with its own check.
2. **A live replay with the switch on** (rows rebuilt from raw, every view), which this job did not run.
3. **2026.** No gain on either basis this season. Re-run at season end with the re-check.
4. **The expensive version is not needed.** It is level on the weekly number and ahead only on the ROS sum
   (+0.10%, z 2.1). `DERIVED_BASE` can stay off.

## How to re-run

```
cp -r <tridirect worktree>/.cache .cache                # the frame, the Blend values (read only there)
python scripts/dev/rosstack/mean_frame.py               # own_model's means (2 min); .cache/research_ros_stack_mean.json.gz
python scripts/dev/basecheap/base_cheap.py register | run
```

## Registry

| Idea | Variant | Role | Spec | Registered | Result |
|---|---|---|---|---|---|
| later_base_cheap | cheap_b_by_position_nested | primary | Frame: the one of reports/later_weeks_base_avg.md (own_model FIELDS_VERSION 19; origins 2021-26 weeks 3..15, RB/WR/TE, graded weeks w0+2..w0+5 he played for the same team; the Blend's point-in-time next week N and neutral game, recipe 'later'). The same player-weeks the averaging control was scored on (median basis, a diagnostic there: +0.27%, z 4.5), so the median leg is a confirmation with a registered rule, not a fresh sample; the mean leg has never been scored. CONTROL = today's served later week on each basis, C = 0.5 x Blend N + 0.5 x Blend neutral (median basis: the Blend's medians; mean basis: its means; N missing on his bye -> the Blend's level). B = own_model's own later value on the same basis, 0.5 x own N + 0.5 x own neutral (median: own_model's served numbers; mean: its mean fit, scripts/dev/rosstack/mean_frame.py rebuilt on this tree; own N missing -> own level). Candidate = (1 - b) x C + b x B, b on 0..1 step 0.05; b = 0 scores exactly 0. Nothing of the later week's own game is read: no extra model pass. Selection: plateau centre = the median of the grid values whose loss is within 1 SE (paired against the best, clustered) of the best. Nested walk-forward: a season's rows take the plateau centre of the seasons before it (2021 at b = 0, the control); a cell under 300 earlier rows takes the pooled centre. MEDIAN LEG: loss = weekly MAE of weeks w0+2..w0+5 on the median values, clustered by target team-game; b per position from it. MEAN LEG: loss = ROS-sum MAE (one row per player-origin: the sum of his graded weeks' points against the sum of the mean-basis values; clustered by team-season); b per position from it, chosen on player-origins. PRIMARY: one b per position and basis. DECISION RULE, fixed now. Each leg is judged by protocol.verdict on its own loss with the sound path open, targeted rows = starters (top 24 RB/WR, top 12 TE by the Blend's level at the origin), and needs these checks: pick-right on same-origin same-position pairs whose control values are within 10% (per-graded-week averages on that leg's basis) z >= -1; the starters cell on that leg's loss z >= -1; and the leg's OTHER loss not harmed (median leg: its ROS sum pooled and starters z >= -1; mean leg: its weekly MAE pooled z >= -1). THE PRIMARY PASSES when both legs pass. A leg that passes is wired behind one switch, OFF, with b per position = the 2021-26 plateau centre of that leg's loss; a leg that fails is not wired (that basis keeps today's value); if neither passes nothing is wired. 2026 is reported per leg; the sound path's bar is 2026 z >= -1. | 2026-12-24T00:42:03 | MEDIAN: weekly +0.270% z 4.5, 6 seasons, 2026 [-0.06, -0.3286554426921443], starters +0.166% z 1.565190633011662; pick-right +2.15 pts z 5.18 / ros_sum +0.730% z 5.02, 6 seasons, 2026 [0.03, 0.10746158991420215], starters +0.940% z 3.2615701100576024; pick-right +2.15 pts z 5.18 // MEAN: ros_sum +0.800% z 4.11, 6 seasons, 2026 [-0.14, -0.25990941967294245], starters +0.365% z 1.1012248716798252; pick-right +2.08 pts z 5.29 / weekly +0.450% z 5.91, 6 seasons, 2026 [0.1, 0.47828484887887607], starters +0.058% z 0.4749554696226541; pick-right +2.08 pts z 5.29 // decision {"legs": {"median": {"verdict_adopt": true, "path": "sound", "pick_right_z": 5.18, "starters_z": 1.565190633011662, "other_loss": {"ros_pooled_z": 5.02, "ros_starters_z": 3.2615701100576024}, "passes": true}, "mean": {"verdict_adopt": true, "path": "sound", "pick_right_z": 5.29, "starters_z": 1.1012248716798252, "other_loss": {"weekly_pooled_z": 5.91}, "passes": true}}, "passes": true, "wired_bases": ["median", "mean"]} |
| later_base_cheap | r1_flat_030 | diagnostic | Frame: the one of reports/later_weeks_base_avg.md (own_model FIELDS_VERSION 19; origins 2021-26 weeks 3..15, RB/WR/TE, graded weeks w0+2..w0+5 he played for the same team; the Blend's point-in-time next week N and neutral game, recipe 'later'). The same player-weeks the averaging control was scored on (median basis, a diagnostic there: +0.27%, z 4.5), so the median leg is a confirmation with a registered rule, not a fresh sample; the mean leg has never been scored. CONTROL = today's served later week on each basis, C = 0.5 x Blend N + 0.5 x Blend neutral (median basis: the Blend's medians; mean basis: its means; N missing on his bye -> the Blend's level). B = own_model's own later value on the same basis, 0.5 x own N + 0.5 x own neutral (median: own_model's served numbers; mean: its mean fit, scripts/dev/rosstack/mean_frame.py rebuilt on this tree; own N missing -> own level). Candidate = (1 - b) x C + b x B, b on 0..1 step 0.05; b = 0 scores exactly 0. Nothing of the later week's own game is read: no extra model pass. DIAGNOSTIC (the suspected cause): R1's flat Base share (blend_model.R1_DERIVED: RB 0.30, WR 0.30, TE none) applied to the Blend's 'later' recipe, i.e. to its next-week and neutral numbers alike, which is b = 0.30 at RB/WR and 0 at TE on both bases; no fitting. Read: if this scores within 1 SE of the primary (paired), later weeks simply lack R1's share and the fix could live in the Blend's recipe; reported, never adopted from here. | 2026-12-24T00:42:03 | MEDIAN: weekly +0.320% z 5.95, 6 seasons, 2026 [0.05, 0.39720621221702684], starters +0.177% z 1.8800279653141097; pick-right +2.29 pts z 5.55 // MEAN: ros_sum +0.880% z 6.98, 6 seasons, 2026 [0.17, 0.5640411760939442], starters +0.552% z 2.4868730486561983; pick-right +2.50 pts z 6.26 // primary against it: median weekly -0.050% z -1.62, 3 seasons, 2026 [-0.11, -1.7855790142748675], starters -0.011% z -0.18857663868652577; pick-right +0.03 pts z 0.13; mean ros_sum -0.090% z -0.78, 4 seasons, 2026 [-0.31, -1.1271609009351808], starters -0.187% z -0.9836265630189817; pick-right -0.10 pts z -0.36 |
| later_base_cheap | one_b_nested | diagnostic | Frame: the one of reports/later_weeks_base_avg.md (own_model FIELDS_VERSION 19; origins 2021-26 weeks 3..15, RB/WR/TE, graded weeks w0+2..w0+5 he played for the same team; the Blend's point-in-time next week N and neutral game, recipe 'later'). The same player-weeks the averaging control was scored on (median basis, a diagnostic there: +0.27%, z 4.5), so the median leg is a confirmation with a registered rule, not a fresh sample; the mean leg has never been scored. CONTROL = today's served later week on each basis, C = 0.5 x Blend N + 0.5 x Blend neutral (median basis: the Blend's medians; mean basis: its means; N missing on his bye -> the Blend's level). B = own_model's own later value on the same basis, 0.5 x own N + 0.5 x own neutral (median: own_model's served numbers; mean: its mean fit, scripts/dev/rosstack/mean_frame.py rebuilt on this tree; own N missing -> own level). Candidate = (1 - b) x C + b x B, b on 0..1 step 0.05; b = 0 scores exactly 0. Nothing of the later week's own game is read: no extra model pass. Selection: plateau centre = the median of the grid values whose loss is within 1 SE (paired against the best, clustered) of the best. Nested walk-forward: a season's rows take the plateau centre of the seasons before it (2021 at b = 0, the control); a cell under 300 earlier rows takes the pooled centre. MEDIAN LEG: loss = weekly MAE of weeks w0+2..w0+5 on the median values, clustered by target team-game; b per position from it. MEAN LEG: loss = ROS-sum MAE (one row per player-origin: the sum of his graded weeks' points against the sum of the mean-basis values; clustered by team-season); b per position from it, chosen on player-origins. One b for every position, per basis. | 2026-12-24T00:42:03 | MEDIAN: weekly +0.280% z 4.75, 6 seasons, 2026 [0.06, 0.33425077596255565], starters +0.159% z 1.633194930005285; pick-right +2.19 pts z 5.32 // MEAN: ros_sum +0.820% z 3.96, 6 seasons, 2026 [-0.04, -0.06370375430330137], starters +0.492% z 1.4291135553302208; pick-right +2.09 pts z 5.34 |
| later_base_cheap | median_b_on_mean | diagnostic | Frame: the one of reports/later_weeks_base_avg.md (own_model FIELDS_VERSION 19; origins 2021-26 weeks 3..15, RB/WR/TE, graded weeks w0+2..w0+5 he played for the same team; the Blend's point-in-time next week N and neutral game, recipe 'later'). The same player-weeks the averaging control was scored on (median basis, a diagnostic there: +0.27%, z 4.5), so the median leg is a confirmation with a registered rule, not a fresh sample; the mean leg has never been scored. CONTROL = today's served later week on each basis, C = 0.5 x Blend N + 0.5 x Blend neutral (median basis: the Blend's medians; mean basis: its means; N missing on his bye -> the Blend's level). B = own_model's own later value on the same basis, 0.5 x own N + 0.5 x own neutral (median: own_model's served numbers; mean: its mean fit, scripts/dev/rosstack/mean_frame.py rebuilt on this tree; own N missing -> own level). Candidate = (1 - b) x C + b x B, b on 0..1 step 0.05; b = 0 scores exactly 0. Nothing of the later week's own game is read: no extra model pass. Selection: plateau centre = the median of the grid values whose loss is within 1 SE (paired against the best, clustered) of the best. Nested walk-forward: a season's rows take the plateau centre of the seasons before it (2021 at b = 0, the control); a cell under 300 earlier rows takes the pooled centre. The median leg's nested b applied to the mean-basis values: would one table serve both bases. Scored on the mean leg's loss; also the mean leg's primary against it, paired. | 2026-12-24T00:42:03 | MEAN: ros_sum +0.740% z 5.17, 6 seasons, 2026 [-0.02, -0.051257864841804786], starters +0.496% z 2.0216057137907106; pick-right +1.93 pts z 5.35 // mean primary against it: ros_sum +0.050% z 0.9, 6 seasons, 2026 [-0.12, -0.8161880842893625], starters -0.131% z -1.2646630143626456; pick-right +0.26 pts z 1.77 |
| later_base_cheap | vs_direct | diagnostic | Frame: the one of reports/later_weeks_base_avg.md (own_model FIELDS_VERSION 19; origins 2021-26 weeks 3..15, RB/WR/TE, graded weeks w0+2..w0+5 he played for the same team; the Blend's point-in-time next week N and neutral game, recipe 'later'). The same player-weeks the averaging control was scored on (median basis, a diagnostic there: +0.27%, z 4.5), so the median leg is a confirmation with a registered rule, not a fresh sample; the mean leg has never been scored. CONTROL = today's served later week on each basis, C = 0.5 x Blend N + 0.5 x Blend neutral (median basis: the Blend's medians; mean basis: its means; N missing on his bye -> the Blend's level). B = own_model's own later value on the same basis, 0.5 x own N + 0.5 x own neutral (median: own_model's served numbers; mean: its mean fit, scripts/dev/rosstack/mean_frame.py rebuilt on this tree; own N missing -> own level). Candidate = (1 - b) x C + b x B, b on 0..1 step 0.05; b = 0 scores exactly 0. Nothing of the later week's own game is read: no extra model pass. The cheap primary (median leg) against the first run's primary (later_base_share / b_by_position_nested: own_model on the later week's own game, D, with its own nested b), paired, median basis: what the extra pass per later week would still buy. | 2026-12-24T00:42:03 | cheap against the first run's primary (+ = cheap better), median: weekly -0.030% z -1.12, 5 seasons, 2026 [-0.05, -0.4597877110335201], starters -0.041% z -0.7322617699211104; pick-right +0.01 pts z 0.08 / ros_sum -0.100% z -2.12, 4 seasons, 2026 [-0.4, -2.439682701101873], starters -0.221% z -2.1446563639415595; pick-right +0.01 pts z 0.08 |
| later_base_cheap | in_sample | diagnostic | Frame: the one of reports/later_weeks_base_avg.md (own_model FIELDS_VERSION 19; origins 2021-26 weeks 3..15, RB/WR/TE, graded weeks w0+2..w0+5 he played for the same team; the Blend's point-in-time next week N and neutral game, recipe 'later'). The same player-weeks the averaging control was scored on (median basis, a diagnostic there: +0.27%, z 4.5), so the median leg is a confirmation with a registered rule, not a fresh sample; the mean leg has never been scored. CONTROL = today's served later week on each basis, C = 0.5 x Blend N + 0.5 x Blend neutral (median basis: the Blend's medians; mean basis: its means; N missing on his bye -> the Blend's level). B = own_model's own later value on the same basis, 0.5 x own N + 0.5 x own neutral (median: own_model's served numbers; mean: its mean fit, scripts/dev/rosstack/mean_frame.py rebuilt on this tree; own N missing -> own level). Candidate = (1 - b) x C + b x B, b on 0..1 step 0.05; b = 0 scores exactly 0. Nothing of the later week's own game is read: no extra model pass. b per position and basis at its 2021-26 pooled optimum; the ceiling, not a test. | 2026-12-24T00:42:03 | MEDIAN: weekly +0.350% z 4.91, 6 seasons, 2026 [-0.01, -0.04905648886687328], starters +0.174% z 1.3633537560814346; pick-right +2.50 pts z 5.5 // MEAN: ros_sum +1.070% z 5.04, 6 seasons, 2026 [-0.1, -0.20253915767428365], starters +0.555% z 1.4418969224548814; pick-right +2.73 pts z 6.13 |
