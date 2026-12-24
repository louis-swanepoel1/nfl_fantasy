# Later weeks: R1's flat 0.30 Base share at RB/WR, as its own registered primary

24 Dec 2026. Follows `reports/later_weeks_base_cheap.md` (its diagnostic `r1_flat_030`). Script:
`scripts/dev/r1flat/r1_flat.py`. Numbers: `reports/later_weeks_r1_flat.json`. Registry:
`reports/registry/later_weeks_r1_flat.jsonl` (5 variants, registered in commit `6f6969f9` before this run).

The rule: a week after next = 0.70 × today's Blend later value + 0.30 × own_model's own later value
(0.5 next week + 0.5 neutral game), at RB and WR, on both bases. TE unchanged. Nothing fitted.

## Verdict

**The registered primary does not pass: it needs both legs, and the median leg fails one check.**

| Leg | Miss size (MAE) | Pick-right, close pairs | `protocol.verdict` | Registered checks | Leg |
|---|---|---|---|---|---|
| Median (weekly MAE) | 4.780 → 4.763, **+0.32% (z 6.0)** | **+2.29 points (z 5.6)** | adopts, **small-win path**; expected realised +0.05% | (1) (2) (4) hold; **(3) fails at RB: 2026 z −1.6** | **fails** |
| Mean (ROS-sum MAE) | 9.424 → 9.336, **+0.88% (z 7.0)** | **+2.50 points (z 6.3)** | adopts, **2-SE path**; expected realised +0.61% | all hold; **RB 2026 z −0.997, inside the bar by 0.003** | **passes** |

Per position, on each leg's own loss:

| | RB | WR | TE |
|---|---|---|---|
| Median leg | **fails** (2026 −0.34%, z −1.6) | passes | exactly 0 |
| Mean leg | passes, barely (2026 −0.27%, z −1.0) | passes | exactly 0 |

**What the rule implies for wiring. The scoring run wired nothing; the part both readings agree on was wired afterwards behind `later_weeks.DERIVED_R1_FLAT`, OFF (see Wiring).** The registered
wiring has two clauses, and they disagree here because the median leg fails only on check (3) at RB:

- "One leg passes → that basis only": **mean basis RB/WR at 0.30; the median basis keeps today's value.**
- "A position failing (3) on a leg gets no share on that basis": **mean basis RB/WR; median basis WR only.**

Both readings agree on the mean basis (RB and WR) and on no RB share on the median basis. They differ only on WR on
the median basis. The stricter reading is the first. That choice is the chief of staff's and the owner's; this
report does not make it.

Things to weigh before any switch:

- **2026 is flat.** Median +0.05% (z 0.4), mean +0.17% (z 0.6). RB is negative in 2026 on both bases.
- **The mean leg's RB pass is a coin-flip against the bar** (z −0.997 against −1).
- **Not a fresh sample** (next section). No live replay was run.

## The honesty note

- **Same rows as the 24 Dec diagnostic.** This exact rule was scored on these exact rows as
  `later_base_cheap / r1_flat_030`. The pooled result was known when the primary was registered. The registration
  says so.
- **What keeps it legitimate:** 0.30 was derived on this-week rows (R1, `reports/redo_r1_blend_leans.md`), not chosen
  on these later-week rows. Nothing is tuned here.
- **Reproduction gate: passed.** Every cell of the saved diagnostic (pooled, six seasons, starters, position cells,
  horizons, pick-right, on both bases and both losses) matches exactly, not just to rounding.
- **New at this run:** the fixed decision rule, the RB and WR cells (pooled, 2026, starters), the neighbour shares,
  the bye-fallback caveat. The RB 2026 cell that fails the median leg was not seen before registration.
- **Fresh evidence** only comes from weeks graded after a switch-on (re-check after 4 graded weeks).
- **No live replay** was run. The scoring run changed no live code; the switch added afterwards (`later_weeks.DERIVED_R1_FLAT`, see Wiring) is OFF.

Exact-zero checks, all passed: the control scores exactly 0 on both losses and both bases; the 12,485 TE rows of the
primary are identical to the control; TE starters (2,490 rows, 848 player-origins) score exactly 0.

## Results (each against today's value on its own basis)

Frame: 55,658 graded player-weeks, 20,228 player-origins, origins 2021–26 weeks 3–15, weeks w + 2 to w + 5.
"Starters" here are the moved starters: top 24 RB and top 24 WR (10,043 rows, 3,411 player-origins).
The loss that decides each leg is in bold.

| Variant | Role | Basis | Weekly MAE | 2026 | Starters | ROS-sum MAE | 2026 | Starters | Pick-right (pts) |
|---|---|---|---|---|---|---|---|---|---|
| `flat_030_rbwr` | **primary** | median | **+0.32% (z 6.0)** | +0.05% (z 0.4) | +0.21% (z 1.9) | +0.84% (z 6.2) | +0.15% (z 0.6) | +1.12% (z 3.6) | +2.29 (z 5.6); starter pairs +1.03 (z 2.2) |
| | | mean | +0.45% (z 8.8) | +0.17% (z 1.4) | +0.15% (z 1.5) | **+0.88% (z 7.0)** | +0.17% (z 0.6) | +0.66% (z 2.5) | +2.50 (z 6.3); starter pairs +1.08 (z 2.8) |
| `flat_020_rbwr` | neighbour | median | +0.27% (z 7.3) | +0.07% (z 0.9) | +0.19% (z 2.5) | +0.65% (z 7.2) | +0.16% (z 0.9) | +0.85% (z 4.0) | +2.18 (z 5.9); starter pairs +0.88 (z 2.2) |
| | | mean | +0.34% (z 9.9) | +0.15% (z 1.8) | +0.13% (z 2.0) | +0.67% (z 8.0) | +0.16% (z 0.9) | +0.52% (z 2.9) | +2.09 (z 6.2); starter pairs +0.75 (z 2.5) |
| `flat_040_rbwr` | neighbour | median | +0.33% (z 4.6) | −0.01% (z 0.0) | +0.20% (z 1.3) | +0.94% (z 5.3) | +0.11% (z 0.3) | +1.27% (z 3.1) | +2.36 (z 5.5); starter pairs +0.90 (z 1.7) |
| | | mean | +0.53% (z 7.7) | +0.18% (z 1.1) | +0.14% (z 1.1) | +1.01% (z 6.0) | +0.12% (z 0.3) | +0.74% (z 2.1) | +2.74 (z 6.3); starter pairs +1.13 (z 2.4) |
| `flat_030_all` | TE also 0.30 | median | +0.33% (z 5.7) | +0.08% (z 0.6) | +0.21% (z 1.9) | +0.79% (z 5.3) | +0.14% (z 0.5) | +1.12% (z 3.6) | +2.46 (z 5.6); starter pairs +1.19 (z 2.3) |
| | | mean | +0.49% (z 8.9) | +0.23% (z 1.6) | +0.15% (z 1.5) | +0.90% (z 6.4) | +0.16% (z 0.5) | +0.66% (z 2.5) | +2.51 (z 6.3); starter pairs +1.24 (z 3.0) |
| `vs_cheap_fitted` | primary against the fitted shares (+ = flat better) | median | +0.05% (z 1.6) | +0.11% (z 1.8) | +0.02% (z 0.3) | +0.11% (z 1.2) | +0.12% (z 1.1) | +0.05% (z 0.3) | +0.16 (z 0.8) |
| | | mean | 0.00% (z 0.0) | +0.07% (z 0.7) | +0.07% (z 0.9) | +0.09% (z 0.8) | +0.31% (z 1.1) | +0.22% (z 1.0) | +0.29 (z 1.1) |

MAE in points, control → primary: median weekly 4.780 → 4.763, median ROS sum 9.503 → 9.418; mean weekly
4.926 → 4.902, mean ROS sum 9.424 → 9.336. Every variant wins or ties all six seasons against the control.

## The registered decision table

Applied mechanically. A check holds at z ≥ −1.

| Check | Median leg (weekly MAE) | Mean leg (ROS-sum MAE) |
|---|---|---|
| `protocol.verdict`, targeted rows = moved starters | adopts, small win (pooled z 6.0, 6 of 6 seasons, 2026 z 0.4, starters z 1.9; under the 0.5% size floor) | adopts, 2-SE (pooled z 7.0, 6 of 6 seasons, 2026 z 0.6, starters z 2.5) |
| Expected realised gain | +0.05% | +0.61% |
| (1) Pick-right, all close pairs | z 5.6, holds | z 6.3, holds |
| (2) The other loss, pooled | ROS sum z 6.2, holds | weekly z 8.8, holds |
| (3) RB: pooled / 2026 / starters | z 4.3 / **−1.6** / 1.0, **fails** | z 5.0 / **−1.0** (−0.997) / 1.2, holds |
| (3) WR: pooled / 2026 / starters | z 4.7 / 1.4 / 1.6, holds | z 5.3 / 0.9 / 2.3, holds |
| (4) TE rows and TE starters exactly 0 | holds | holds |
| **Leg** | **fails** | **passes** |

The primary passes only when both legs pass. It does not.

## By position and starters

On each leg's own loss. Starters: top 24 RB, top 24 WR, top 12 TE by the Blend's level at the origin.

| Leg | Cell | Pooled | 2026 | Starters | Non-starters |
|---|---|---|---|---|---|
| Median (weekly) | RB | +0.42% (z 4.3) | **−0.34% (z −1.6)** | +0.16% (z 1.0) | +0.60% (z 5.4) |
| | WR | +0.43% (z 4.7) | +0.34% (z 1.4) | +0.27% (z 1.6) | +0.49% (z 4.5) |
| | TE | 0 | 0 | 0 | 0 |
| Mean (ROS sum) | RB | +1.02% (z 5.0) | **−0.27% (z −1.0)** | +0.40% (z 1.2) | +1.40% (z 5.5) |
| | WR | +1.21% (z 5.3) | +0.54% (z 0.9) | +0.93% (z 2.3) | +1.30% (z 5.0) |
| | TE | 0 | 0 | 0 | 0 |

The other loss, for the record: median basis ROS sum, RB 2026 −0.01% (z 0.0), RB starters +0.97% (z 2.3), WR
starters +1.28% (z 3.0). Mean basis weekly, RB 2026 −0.17% (z −1.0), RB starters +0.16% (z 1.2), WR starters
+0.13% (z 1.0).

All rows, non-starters: median weekly +0.43% (z 6.5), mean ROS sum +1.09% (z 6.9). Most of the gain is on the
bench; starters gain less but not nothing.

Pick-right by position (points; pairs within 10% on the leg's basis):

| Basis | All | RB | WR | TE | Starter pairs |
|---|---|---|---|---|---|
| Median | +2.29 (z 5.6; 73,444 pairs) | +1.75 (z 2.8) | +2.93 (z 5.7) | 0 | +1.03 (z 2.2; 14,604) |
| Mean | +2.50 (z 6.3; 91,705 pairs) | +2.41 (z 4.3) | +3.02 (z 6.1) | 0 | +1.08 (z 2.8; 15,233) |

## By season

| Leg | Cell | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| Median (weekly) | all | +0.28% (z 1.8) | +0.56% (z 4.2) | +0.47% (z 3.5) | +0.45% (z 3.5) | +0.15% (z 1.3) | +0.05% (z 0.4) |
| | RB | +0.03% (z 0.1) | +1.14% (z 4.3) | +0.57% (z 2.0) | +0.77% (z 3.5) | +0.05% (z 0.3) | −0.34% (z −1.6) |
| | WR | +0.55% (z 2.1) | +0.38% (z 1.7) | +0.57% (z 2.9) | +0.42% (z 2.1) | +0.28% (z 1.3) | +0.34% (z 1.4) |
| Mean (ROS sum) | all | +0.95% (z 2.6) | +1.14% (z 4.2) | +1.32% (z 5.5) | +0.93% (z 2.8) | +0.75% (z 2.3) | +0.17% (z 0.6) |
| | RB | +1.01% (z 2.0) | +2.03% (z 3.5) | +0.76% (z 1.6) | +1.41% (z 2.7) | +0.55% (z 1.3) | −0.27% (z −1.0) |
| | WR | +1.22% (z 1.9) | +0.92% (z 1.6) | +2.09% (z 4.8) | +0.98% (z 2.1) | +1.19% (z 2.1) | +0.54% (z 0.9) |

The gain fades over the last two seasons. WR holds up in every season. RB is positive in five seasons and negative
in 2026 (1,455 player-weeks, 576 player-origins: a small cell).

## By horizon

Weekly MAE, weeks w + 2 to w + 5. (The mean leg's own loss is a sum, so it has no horizon; its weekly loss is shown.)

| Basis | w + 2 | w + 3 | w + 4 | w + 5 |
|---|---|---|---|---|
| Median | +0.40% (z 5.9) | +0.32% (z 4.4) | +0.27% (z 3.5) | +0.39% (z 4.9) |
| Mean | +0.52% (z 8.1) | +0.45% (z 6.4) | +0.41% (z 5.6) | +0.54% (z 7.1) |

No trend with distance.

## Size of the move (starters, at 0.30)

Points. "Sum" is over a player-origin's graded weeks; "4-week sum" only where all four weeks were graded.

| Basis | Position | Mean abs, one week | Signed | 95th pct | Largest | Sum, mean abs | 4-week sum, mean abs | 4-week signed | 4-week 95th pct | 4-week largest |
|---|---|---|---|---|---|---|---|---|---|---|
| Median | RB (top 24) | 0.40 | +0.15 | 1.13 | 3.21 | 1.18 | 1.55 | +0.61 | 4.04 | 9.63 |
| | WR (top 24) | 0.45 | +0.23 | 1.17 | 3.12 | 1.33 | 1.84 | +0.83 | 4.79 | 8.09 |
| Mean | RB (top 24) | 0.36 | +0.02 | 1.03 | 2.87 | 1.05 | 1.36 | +0.10 | 3.73 | 7.47 |
| | WR (top 24) | 0.40 | +0.07 | 1.05 | 3.27 | 1.17 | 1.66 | +0.17 | 4.47 | 9.51 |

A starter's later week moves by about 0.4 points, a four-week sum by about 1.5. On the median basis the move is
upward on average (own_model's median sits about 0.5 to 0.75 above the Blend's for starters); on the mean basis it
is level.

## Neighbour shares (0.20 / 0.30 / 0.40) and TE

- **0.30 sits on a flat stretch.** Median weekly: +0.27% / +0.32% / +0.33%. Mean ROS sum: +0.67% / +0.88% / +1.01%.
  More share gains a little more pooled, with a lower z and a weaker 2026 (median 2026: +0.07% / +0.05% / −0.01%).
  Nothing here argues for moving off 0.30, and nothing was chosen from this table.
- **TE at 0.30 adds nothing reliable.** TE rows alone: median weekly +0.04% (z 0.4), median ROS sum −0.29%
  (z −1.0); mean weekly +0.22% (z 2.4), mean ROS sum +0.08% (z 0.4); TE starters about 0 on every cell.
  The primary against `flat_030_all`, paired: median weekly −0.01% (z −0.5), mean ROS sum −0.01% (z −0.3). TE at 0 is
  as good, which matches R1 this week. A TE share would be its own idea.

## Against the fitted shares

The primary against `later_base_cheap / cheap_b_by_position_nested` (fitted per position, nested walk-forward),
paired, + = the flat share is better. The fitted shares rebuilt exactly as in that report.

| Basis | Weekly MAE | ROS-sum MAE | 2026 (leg's loss) | Pick-right |
|---|---|---|---|---|
| Median | +0.05% (z 1.6) | +0.11% (z 1.2) | +0.11% (z 1.8) | +0.16 (z 0.8) |
| Mean | 0.00% (z 0.0) | +0.09% (z 0.8) | +0.31% (z 1.1) | +0.29 (z 1.1) |

The flat share is as good as the fitted ones or slightly better, with nothing to fit. Part of that is 2021, where
the nested fit is the control by construction (flat better by +0.28%, z 1.8, median weekly). The fitted shares are
better in 2023 and 2024 (median weekly −0.07% and −0.12%, z −1.3 and −2.4). RB in 2026 is where the flat share does
better than the fitted one (median weekly +0.40%, z 2.5): the fitted RB share is larger (0.525) and RB lost in 2026.

## Caveats

- **Bye-fallback rows.** In 5,794 player-weeks (4,514 at RB/WR; 1,855 player-origins) the control's next-week member
  was missing (his bye, or no next-week number) and fell back to the Blend's level. Live, that level now carries
  R1's share; the frame's does not. Without those rows the primary scores the same or a little better:

  | Basis | Weekly, without | 2026 | Moved starters | ROS sum, without | 2026 | Moved starters |
  |---|---|---|---|---|---|---|
  | Median | +0.39% (z 6.7) | +0.07% (z 0.6) | +0.23% (z 2.0) | +0.90% (z 6.3) | +0.12% (z 0.5) | +1.05% (z 3.4) |
  | Mean | +0.52% (z 9.4) | +0.22% (z 1.8) | +0.15% (z 1.5) | +0.97% (z 7.3) | +0.27% (z 0.9) | +0.61% (z 2.2) |

  On the fallback rows alone: median weekly 0.00% (z 0.0), mean ROS sum +0.60% (z 2.2). The result does not rest
  on them.
- **The frame's this-week level does not carry R1's share anywhere.** The control is the Blend before R1. Live, the
  next-week member is also a Blend number without R1's this-week share applied to it, so the control matches what
  later weeks serve today, apart from the fallback rows above.
- **Inherited from `later_weeks_base_cheap.md`:** the same player-weeks as the lead and both earlier runs; the Blend
  values and the frame were read from the basecheap worktree's `.cache` (read only; file sizes and times checked
  unchanged after the run); the frame builder's spot check "level vs walk-forward: 1,555 rows, max |diff| 5.70" is
  still not investigated.
- **Per-position 2026 cells are small** (RB 1,455 player-weeks, 576 player-origins). The median leg fails on one such
  cell; the mean leg passes on the same cell by 0.003 of z. Neither is strong evidence about RB.
- **The registered wiring rule is ambiguous** in exactly this outcome (see Verdict). It was not re-read to fit the
  result; both readings are stated.
- **One process note.** The first run recorded the five results, then the wording of the implied wiring in the
  result was changed to state both readings. The uncommitted result lines were dropped and the run repeated; every
  number is identical. The five `register` lines were never touched.

## How to re-run

    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
    python scripts/dev/r1flat/r1_flat.py run        # about 12 seconds; needs the basecheap worktree's .cache

A re-run rewrites the JSON and leaves recorded registry results as they are.

## Registry

`reports/registry/later_weeks_r1_flat.jsonl`: 5 `register` lines (commit `6f6969f9`, before any score at this run),
then 5 `result` lines (commit `7bb23c4c`, with the script and the JSON).

| Variant | Role | Result |
|---|---|---|
| `flat_030_rbwr` | **primary** | median leg fails check (3) at RB; mean leg passes; primary does not pass |
| `flat_020_rbwr` | diagnostic | close to the primary, a little smaller |
| `flat_040_rbwr` | diagnostic | close to the primary, a little larger pooled, weaker 2026 |
| `flat_030_all` | diagnostic | a TE share adds nothing reliable |
| `vs_cheap_fitted` | diagnostic | flat as good as fitted or slightly better |

## Wiring

24 Dec 2026, after the run. **`later_weeks.DERIVED_R1_FLAT`, OFF.** A switch changes only on the owner's word; no
live replay was run with it on.

- **What is wired: the mean basis only, RB and WR at 0.30, TE none** (`R1_FLAT_BASES = ("mean",)`,
  `R1_FLAT_SHARE = {"RB": 0.30, "WR": 0.30}`). That is the part both readings of the registered rule agree on:
  the median leg failed (check 3, RB 2026 z −1.6) and the mean leg passed (RB 2026 z −0.997, WR held). WR on the
  median basis, where the two readings differ, is **not** wired; adding it is the chief of staff's and the owner's
  call (one edit to `R1_FLAT_BASES` would serve it at RB too, so it would need a per-basis share table).
- **One mechanism:** the cheap Base share's path. `cheap_share(pos, basis)` returns `R1_FLAT_SHARE` while the switch
  is on and the basis is in `R1_FLAT_BASES`, whatever `DERIVED_BASE_CHEAP` says; `with_cheap_base` mixes it with
  `base_own_value` (0.5 own_model next week + 0.5 own_model neutral game). **Precedence:** on a flat basis neither
  `CHEAP_SHARE`'s table nor `DERIVED_BASE`'s per-week share is added (one Base share, never two; TE takes none); a
  basis not in `R1_FLAT_BASES` keeps what the other switches say. `later_weeks.base_own_wanted()`
  (`DERIVED_BASE_CHEAP or DERIVED_R1_FLAT`) now decides at both `model.py` sites whether the build keeps and reads
  own_model's own later numbers (`ctx.base_raw_values`, `skill_ros_live`'s `base_own`).
- **Off is identical:** with both switches off nothing is kept or read; a fuzz of the old against the new
  `later_weeks.weekly` (48,000 random calls over all 16 combinations of the other four switches) matched exactly.
  No board before/after was built (no saved snapshot).
- **Tests:** `tests/test_r1_flat.py` (11, offline, stdlib), in `board.yml`'s offline list: the switch is pinned off;
  off is identical on both bases and ignores the share table; the share equals `blend_model.R1_DERIVED["lean"][pos]
  ["base"]` and TE has none; the wired bases are `("mean",)`; on, only weeks after next on the mean basis move, to
  round(0.7 × value + 0.3 × Base, 1), at RB/WR only, byes empty, no Base number keeps today; with all three Base
  switches on a wired week takes 0.30 once; through `Ctx.skill_ros_live`, this week and next never move.
  `tests/test_base_cheap.py`'s source pin follows the new `base_own_wanted()` reads. Mutations: switch on → 4 tests
  fail (`test_switch_is_off` among them); `cheap_share` ignoring the switch → 3 On tests fail; the per-week share
  added on a flat basis → `test_one_share_never_two` fails. Gate (`scripts/dev/gate.py --no-numpy`): 154 modules,
  3,839 tests, OK.
- **What a switch-on would move:** RB and WR weeks after next on the mean basis: `ros.weekly` (mean), `ros.value`,
  playoff averages, drop cost, waiver gains and bids, trade values. The shown per-week numbers (median basis), this
  week and next week do not move. Expected realised gain on the ROS sum about +0.6% (the 2-SE path's 0.69 × 0.88%),
  with 2026 flat (+0.17%, z 0.6) and RB in 2026 slightly worse (−0.27%).

## Review

24 Dec 2026, independent reviewer (did not build this). **No blocking finding; nothing in the scoring, the verdict or
the switch was changed.** This section is the only edit.

**What stands** (miss size, then pick-right):

- Median leg, weekly MAE +0.32% (z 6.0), 2026 +0.05% (z 0.4), moved starters +0.21% (z 1.9), pick-right +2.29 points
  (z 5.6): the verdict adopts as a small win, and the leg **fails** check (3) at RB on 2026 (−0.34%, z −1.6).
- Mean leg, ROS-sum MAE +0.88% (z 7.0), 2026 +0.17% (z 0.6), moved starters +0.66% (z 2.5), pick-right +2.50 points
  (z 6.3): 2-SE path, every check holds, the leg **passes**. RB 2026 is −0.27%, z −0.997.
- The primary (both legs) does not pass. Wired: `DERIVED_R1_FLAT`, **OFF**, mean basis only, RB and WR at 0.30, the
  part both readings of the registered wiring agree on. WR on the median basis is not wired.

**What was checked:**

1. Registration: the five `register` lines are byte-identical to commit `6f6969f9` (the diff only appends five
   `result` lines); `SPECS` is unchanged (the only deleted line in the script is the `run()` stub); one primary; every
   registered variant has a result; the report shows no unregistered variant as a candidate.
2. The numbers, recomputed separately (own numpy code for the candidate, the paired loss and the clustered SE; only
   the frame loader shared): every primary cell agrees: weekly and ROS sum on both bases, 2026, moved starters, RB and
   WR pooled / 2026 / starters, each season. TE rows identical to the control. 20 report numbers traced to the JSON.
3. The rule as registered: paths are right (median 0.32% is under the 0.5% floor, so small win; mean is 2-SE with
   2026 not worse), checks (1) to (4) and the position cells are applied mechanically, and the report's verdict is
   what the rule yields. The only cells under −1 are RB 2026 on the median basis (stated, and it fails the leg).
4. Honesty: the report says the rows and the pooled result were known at registration, never says "adopted", shows
   2026 as flat, and counts and scores the bye-fallback rows.
5. The switch: off changes no served number (every changed line read; `r1_flat()` is False, so `cheap_share` and the
   per-week share line reduce to the old code; `base_own_wanted()` equals the old `DERIVED_BASE_CHEAP` read). The five
   suites pass with numpy and with numpy hidden (64 tests); the offline gate passes (154 modules, 3,839 tests).
   13 mutations of `later_weeks.py`, each reverted, **all fail a test**: switch on; share 0.35 (both, and WR alone);
   the share reaching next week; TE by default and TE in the table; bases widened to both or moved to the median;
   the basis ignored; two shares; the per-week share on a flat basis; the build not keeping the Base numbers; the
   flat share needing the cheap switch.
6. Scope: the files named, plus `tests/test_base_cheap.py` (its source pin had to follow the new `base_own_wanted()`
   wording). `data/trade_values_history.json`, `reports/challenger_log.json`, `BACKLOG.md`, `CLAUDE.md` untouched.
   Nothing pushed.

**Notes, not blocking:**

- **Two ways to pool.** The headline percentages are `protocol.verdict`'s (the six seasons pooled the protocol's
  way), as in the earlier diagnostic. The MAE pairs beside them are over all rows, and dividing them gives a slightly
  larger number: median weekly 4.7799 → 4.7633 is +0.35% (z 6.2), mean ROS sum 9.424 → 9.336 is +0.93% (z 7.2).
  Nothing changes; the registered figures are the smaller ones.
- **RB's pass on the mean basis rests on the SE convention.** z −0.997 uses the repo's clustered SE with its
  small-sample correction (32 team clusters in 2026); without the correction it is −1.013 and RB would fail. The
  registered method is the repo's, so the pass stands as recorded, but it is no evidence that RB is safe in 2026.
  Serving WR only on the mean basis is the cautious alternative, and would need a decision, not a new run.
- On, the sums (mean basis) would move while the shown weeks (median basis) do not: by design of the outcome, worth
  knowing before a switch-on. No live replay has been run with the switch on.
