# Later weeks: R1's flat 0.30 Base share at RB/WR, as its own registered primary

Round 2 (WR only, mean basis; exploratory, chosen after round 1): last section; script `scripts/dev/r1flat/r1_flat_wr.py`, numbers `reports/later_weeks_r1_flat_wr.json`, registry `reports/registry/later_weeks_r1_flat_wr.jsonl`.

Live setting (24 Dec 2026): on for RB and WR, mean basis only (owner: "RB and WR for 2027 (Recommended)"); see the
last section, "Round 2 of the switch-on: RB and WR, 24 Dec 2026".

24 Dec 2026. Follows `reports/later_weeks_base_cheap.md` (its diagnostic `r1_flat_030`). Script:
`scripts/dev/r1flat/r1_flat.py`. Numbers: `reports/later_weeks_r1_flat.json`. Registry:
`reports/registry/later_weeks_r1_flat.jsonl` (5 variants, registered in commit `6f6969f9` before this run).

The rule: a week after next = 0.70 × today's Blend later value + 0.30 × own_model's own later value
(0.5 next week + 0.5 neutral game), at RB and WR, on both bases. TE unchanged. Nothing fitted.

## Verdict

**The registered primary does not pass: it needs both legs, and the median leg fails one check.**

Round 2 changes none of this. What it added, and what a switch-on would change on today's boards (nothing, for the
rest of 2026), is in the last two sections: "What switching on changes today (Week 16 boards)" and "Round 2: what
changed and why".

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

### Round 2: the WR-only setting (24 Dec 2026)

- **Constant:** `later_weeks.R1_FLAT_POS = ("RB", "WR")`, the set round 1 wired, so the default changes nothing.
  **WR only: set `R1_FLAT_POS = ("WR",)`** (one edit in `scripts/later_weeks.py`), then `DERIVED_R1_FLAT = True`
  on the owner's word. **Still OFF:** `DERIVED_R1_FLAT` stays `False` and no other switch was turned on.
- **Mechanism:** the same one. `cheap_share(pos, basis)` returns `R1_FLAT_SHARE[pos]` only for a position in
  `R1_FLAT_POS`, else 0. `R1_FLAT_POS` is read only while the switch is on.
- **Precedence:** on a flat basis (`R1_FLAT_BASES`, the mean basis), a position outside `R1_FLAT_POS` is treated as TE
  is today. It gets no flat share, no `CHEAP_SHARE` value and no `DERIVED_BASE` per-week share (one Base share, never
  two), so its later weeks keep today's value on that basis. The median basis keeps whatever the other switches say.
- **Off is identical:** 32,000 random calls compared the old `later_weeks.weekly` (HEAD before this change) with the
  new one: all 16 combinations of the other four switches × two `BASE_BASES`, with `R1_FLAT_POS` drawn from six
  settings. They matched exactly (`repr` equal). No model.py change and no board build.
- **Tests:** `tests/test_r1_flat.py`, now 17 tests (11 + 6 in `ThePositions`, all offline and stdlib):
  - the switch is pinned off and the default set is pinned to `("RB", "WR")`;
  - off is identical whatever the set is (six settings);
  - on with the default set, only RB/WR weeks after next on the mean basis move, to round(0.7 × value + 0.3 × Base,
    1), and their sums move with them;
  - on with `("WR",)`, only WR moves; RB, TE and the median basis are identical to off, weekly and through
    `Ctx.skill_ros_live` (weeks and sum);
  - in every on setting, this week and next week never move, through `weekly` and through `Ctx.skill_ros_live`;
  - with all three Base switches on, RB and TE outside a WR-only set take no share on the mean basis, and WR takes
    0.30 once.

  Suites `test_r1_flat`, `test_base_cheap`, `test_derived_base`, `test_derived_stack`, `test_derived_next` and
  `test_later_weeks` give 90 tests, OK with numpy and OK with numpy hidden (1 skip there: a research-harness test
  that needs numpy).
- **Mutations: 8 of 8 caught** (`scripts/dev/mutate.py`, plus one by hand; every one reverted):

  | Mutation | Failing tests, among them |
  |---|---|
  | switch on | 6, including `test_pinned_off_and_default_set` and `test_off_whatever_the_set` |
  | `R1_FLAT_POS` ignored (RB gets the share under WR-only) | `test_on_wr_only_moves_wr_mean_only`, `test_outside_the_set_never_two_shares` |
  | default changed to `("WR",)` | 4, including `test_pinned_off_and_default_set` |
  | the flat share reaches next week (on only) | 5, including `test_this_week_and_next_never_move` |
  | next week rewritten for everyone | 7 |
  | the flat share reaches the median basis | 6, including both `_on_` tests of the new class |
  | a position outside the set takes `CHEAP_SHARE` on the flat basis | `test_outside_the_set_never_two_shares`, `test_one_share_never_two` |
  | the set read while off | `test_off_whatever_the_set` |
- **What the test says:** the WR-only mean-basis primary (`flat_030_wr_mean`, exploratory, chosen after seeing round
  1) **passed the rule registered for it**: 2-SE path, ROS-sum MAE +0.58% (z 5.2) over all rows, WR rows +1.21%
  (z 5.3), 2026 +0.26% (z 0.9), pick-right +1.96 points (z 6.1), and all four extra checks held (section "Round 2"
  below). It is post-hoc on rows already seen, so its z values overstate the evidence. Against round 1's RB+WR
  mix it gives up about a third of the mean-leg gain (−0.31%, z −4.8). **Round 1's registered primary
  (`flat_030_rbwr`) still does not pass** (median leg, RB 2026 z −1.6).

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

## Round 2: WR only, mean basis (exploratory, chosen after round 1)

**This variant was chosen after seeing round 1's table on the same rows. It is not a fresh sample, its z values
overstate the evidence, and round 1's registered primary (`flat_030_rbwr`) still does not pass.**

24 Dec 2026. Script `scripts/dev/r1flat/r1_flat_wr.py`, numbers `reports/later_weeks_r1_flat_wr.json`, registry
`reports/registry/later_weeks_r1_flat_wr.jsonl` (3 variants, registered in commit `0be71c93` before any WR-only
score; results in commit `cba86c6e`). The rule: a WR's week after next = 0.70 × today's Blend later value + 0.30 ×
own_model's own later value, **on the mean basis only** (the sums). RB and TE keep today's value; the median basis
(the shown weeks) keeps today's value. Same frame, control, losses and pick-right definition as round 1. Nothing
tuned. No switch is turned on.

### Headline (each against today's value)

Miss size first, then pick-right on close pairs. The mean leg decides; the median leg is shown and decides nothing.

| Leg | Rows | Miss size (MAE, points) | Gain | 2026 | WR starters (top 24) | Pick-right, close pairs |
|---|---|---|---|---|---|---|
| **Mean (ROS-sum MAE), decides** | all 20,228 player-origins | 9.424 → 9.367 | **+0.58% (z 5.2)** | +0.26% (z 0.9) | +0.93% (z 2.3) | **+1.96 points (z 6.1)**; starter pairs +0.92 (z 2.9) |
| | WR only (9,717) | 9.717 → 9.599 | +1.21% (z 5.3) | +0.54% (z 0.9) | 13.283 → 13.159, +0.93% (z 2.3) | WR pairs +3.02 (z 6.1) |
| Median (weekly MAE), decides nothing | all 55,658 player-weeks | 4.780 → 4.770 | +0.21% (z 4.6) | +0.16% (z 1.4) | +0.27% (z 1.6) | +1.88 points (z 5.7); starter pairs +0.88 (z 2.4) |
| | WR only (26,793) | 4.927 → 4.905 | +0.43% (z 4.7) | +0.34% (z 1.4) | 6.955 → 6.936, +0.27% (z 1.6) | WR pairs +2.93 (z 5.7) |

- The all-rows gain is the WR gain diluted: RB and TE rows are identical to the control and add exactly 0.
- Pooled percentages are `protocol.verdict`'s (seasons pooled the protocol's way). Dividing the all-row MAE pairs
  gives a little more: mean ROS sum +0.60% (z 5.3), median weekly +0.21% (z 4.7).
- **2026 is positive but not beyond noise** on the deciding leg (+0.26%, z 0.9; WR rows +0.54%, z 0.9).
- Pick-right pairs: 91,705 on the mean basis (59,530 WR), 73,444 on the median basis (47,318 WR). RB and TE pairs
  score exactly 0.

### Gates before anything was recorded: all passed

| Gate | Result |
|---|---|
| (a) Control scores exactly 0, both bases, both losses | holds |
| (b) RB rows (16,380; 5,874 player-origins) and TE rows (12,485; 4,637) identical to the control | holds; top-24 RB starters (4,995 rows, 1,702 origins) and top-12 TE starters (2,490 rows, 848 origins) score exactly 0 on both losses |
| (c) WR cells equal round 1's | every WR cell of round 1's JSON matches exactly (pooled, 2026, starters, non-starters, six seasons, WR pick-right, both bases); the eight quoted figures match |
| (d) Round 1's RB+WR mix re-run | equals round 1's JSON exactly (median weekly +0.32%, z 6.0; mean ROS sum +0.88%, z 7.0) |

The input cache was unchanged after the run (file sizes and times checked).

### The registered decision table

Applied mechanically. A check holds at z ≥ −1. Targeted rows for the verdict = top-24 WR starters.

| Check | Mean leg (ROS-sum MAE), decides | Median leg (weekly MAE), decides nothing |
|---|---|---|
| `protocol.verdict` over all frame rows | adopts, **2-SE path** (pooled +0.58%, z 5.2; 6 of 6 seasons; 2026 z 0.9; WR starters z 2.3) | by the rule alone: small-win path (pooled +0.21%, z 4.6, under the 0.5% size floor; 6 of 6; 2026 z 1.4; WR starters z 1.6). The registry refuses it: a diagnostic variant, never adoptable |
| Expected realised gain | +0.40% | +0.03% |
| (1) Pick-right, all close pairs | z 6.1, holds | z 5.7, holds |
| (2) The other loss, pooled | weekly MAE on the mean basis +0.31% (z 7.0), holds | ROS sum on the median basis +0.53% (z 4.6), holds |
| (3) WR rows: pooled / 2026 / starters | z 5.3 / 0.9 / 2.3, holds | z 4.7 / 1.4 / 1.6, holds |
| (4) RB and TE rows identical to the control | holds | holds |
| **Result** | **passes its registered rule** | same checks hold; not wired |

**Reading: the WR-only mean-basis variant passes the rule registered for it. That is a pass of a post-hoc subset on
rows already seen, not a pre-registered result.** What is new at this run is only the all-rows pooled figures with RB
unmoved, the verdict path, and the comparison against RB+WR below; the WR cells were known at registration. The only
fresh evidence would be weeks graded after a switch-on.

### WR rows and WR starters

| Basis | Loss | WR pooled | WR 2026 | WR starters | WR non-starters |
|---|---|---|---|---|---|
| Mean | **ROS sum** | 9.717 → 9.599, +1.21% (z 5.3) | 8.606 → 8.560, +0.54% (z 0.9) | 13.283 → 13.159, +0.93% (z 2.3) | 8.956 → 8.839, +1.30% (z 5.0) |
| Mean | weekly | 5.113 → 5.080, +0.63% (z 7.1) | 5.031 → 5.008, +0.47% (z 2.0) | 7.049 → 7.040, +0.13% (z 1.0) | 4.663 → 4.626, +0.81% (z 7.5) |
| Median | **weekly** | 4.927 → 4.905, +0.43% (z 4.7) | 4.893 → 4.877, +0.34% (z 1.4) | 6.955 → 6.936, +0.27% (z 1.6) | 4.456 → 4.434, +0.49% (z 4.5) |
| Median | ROS sum | 9.664 → 9.554, +1.14% (z 4.7) | 8.690 → 8.662, +0.33% (z 0.5) | 13.327 → 13.157, +1.27% (z 3.0) | 8.882 → 8.786, +1.09% (z 4.2) |

WR rows: 26,793 player-weeks, 9,717 player-origins; 2026: 2,608 and 1,037; starters: 5,048 and 1,709. Most of the
gain is on the bench; a starter's ROS sum improves by about 0.12 points of error on 13.3.

All rows, non-starters: mean ROS sum +0.69% (z 5.0); median weekly +0.26% (z 4.5).

### By season

| Leg | Cell | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| Mean (ROS sum) | all rows | +0.60% (z 1.9) | +0.44% (z 1.6) | +1.09% (z 4.8) | +0.49% (z 2.0) | +0.59% (z 2.1) | +0.26% (z 0.9) |
| | WR | +1.22% (z 1.9) | +0.92% (z 1.6) | +2.09% (z 4.8) | +0.98% (z 2.1) | +1.19% (z 2.1) | +0.54% (z 0.9) |
| Mean (weekly, the other loss) | all rows | +0.32% (z 3.1) | +0.26% (z 2.3) | +0.52% (z 5.1) | +0.24% (z 2.2) | +0.30% (z 2.7) | +0.23% (z 2.0) |
| Median (weekly) | all rows | +0.27% (z 2.1) | +0.19% (z 1.7) | +0.30% (z 2.9) | +0.21% (z 2.1) | +0.13% (z 1.3) | +0.16% (z 1.4) |
| | WR | +0.55% (z 2.1) | +0.38% (z 1.7) | +0.57% (z 2.9) | +0.42% (z 2.1) | +0.28% (z 1.3) | +0.34% (z 1.4) |

Positive in all six seasons on every row. 2026 is the smallest season on the deciding leg.

### By horizon (weekly MAE; the ROS sum has no horizon)

| Basis | Rows | w + 2 | w + 3 | w + 4 | w + 5 |
|---|---|---|---|---|---|
| Mean | all | +0.35% (z 6.6) | +0.28% (z 4.8) | +0.27% (z 4.3) | +0.37% (z 5.6) |
| | WR | +0.69% (z 6.6) | +0.56% (z 4.8) | +0.53% (z 4.3) | +0.74% (z 5.6) |
| Median | all | +0.26% (z 4.6) | +0.17% (z 2.9) | +0.17% (z 2.6) | +0.26% (z 4.0) |
| | WR | +0.52% (z 4.6) | +0.34% (z 2.9) | +0.34% (z 2.6) | +0.52% (z 4.0) |

No trend with distance.

### Size of the move (WR starters, top 24)

Identical to round 1's WR row (checked). Mean basis: one week moves 0.40 points on average (signed +0.07, 95th
percentile 1.05, largest 3.27); a four-week sum moves 1.66 (signed +0.17, 95th percentile 4.47, largest 9.51; 598
player-origins with all four weeks graded). Median basis, not wired: 0.45 a week (signed +0.23), four-week sum 1.84.

### Bye-fallback rows (round 1's caveat)

5,794 player-weeks (2,783 at WR; 1,855 player-origins, 890 at WR) where the control's next-week member fell back to
the Blend's level. Without them:

| Basis | Weekly, without | WR rows | 2026 | WR starters | ROS sum, without | WR rows | 2026 | WR starters |
|---|---|---|---|---|---|---|---|---|
| Mean | +0.34% (z 7.3) | +0.68% (z 7.4) | +0.29% (z 2.4) | +0.12% (z 0.9) | +0.62% (z 5.3) | +1.25% (z 5.3) | +0.36% (z 1.2) | +0.78% (z 1.8) |
| Median | +0.24% (z 5.0) | +0.48% (z 5.0) | +0.18% (z 1.6) | +0.25% (z 1.5) | +0.55% (z 4.6) | +1.13% (z 4.6) | +0.13% (z 0.4) | +1.14% (z 2.6) |

On the fallback rows alone: mean ROS sum +0.44% (z 1.9), median weekly +0.02% (z 0.2). The result does not rest on
them.

### Diagnostic `flat_030_wr_median`: the median basis in its own right (not wired)

Weekly MAE 4.780 → 4.770, +0.21% (z 4.6), six of six seasons, 2026 +0.16% (z 1.4), WR starters +0.27% (z 1.6),
pick-right +1.88 points (z 5.7). By the rule alone it would take the small-win path (expected realised +0.03%); as a
registered diagnostic it cannot adopt. Its ROS sum on the median basis: 9.503 → 9.450, +0.53% (z 4.6), 2026 +0.16%
(z 0.5), WR starters +1.27% (z 3.0). A median-basis WR share would be its own idea.

### Diagnostic `wr_vs_rbwr`: what leaving RB out gives up, and what it avoids

WR-only against round 1's RB+WR, paired on the same rows; **+ = WR-only is better**. WR and TE rows are identical
between the two, so the whole difference is the RB rows, and each RB cell equals minus round 1's RB cell (checked:
same points, opposite sign, same z).

| Basis | Loss | All rows, pooled | All rows, 2026 | RB rows, pooled | RB rows, 2026 | RB starters | Pick-right, all pairs |
|---|---|---|---|---|---|---|---|
| Mean | **ROS sum** | 9.336 → 9.367, **−0.31% (z −4.8)** | +0.09% (z 1.0) | −1.03% (z −5.0) | +0.26% (z 1.0) | −0.40% (z −1.2) | −0.46 points (z −3.9); RB pairs −2.04 |
| Mean | weekly | 4.902 → 4.910, −0.15% (z −5.3) | +0.06% (z 1.0) | −0.52% (z −5.7) | +0.17% (z 1.0) | −0.16% (z −1.2) | |
| Median | **weekly** | 4.763 → 4.770, −0.11% (z −3.8) | +0.11% (z 1.6) | −0.42% (z −4.3) | +0.34% (z 1.6) | −0.16% (z −1.0) | −0.30 points (z −2.3); RB pairs −1.31 |
| Median | ROS sum | 9.418 → 9.450, −0.32% (z −4.5) | 0.00% (z 0.0) | −1.05% (z −4.5) | +0.01% (z 0.0) | −0.98% (z −2.3) | |

By season, mean ROS sum, all rows (+ = WR-only better): 2021 −0.35% (z −2.0), 2022 −0.71% (z −3.6), 2023 −0.23%
(z −1.6), 2024 −0.45% (z −2.7), 2025 −0.17% (z −1.3), 2026 +0.09% (z 1.0).

- **Gives up (pooled):** about a third of round 1's mean-leg gain. All rows +0.58% instead of +0.88%; RB+WR is
  better in five of six seasons, and by more than noise pooled (z −4.8). RB rows lose the +1.02% (z 5.0) the RB
  share earned over 2021–26, and RB close pairs lose 2.04 points of pick-right. Expected realised gain +0.40%
  instead of +0.61%.
- **Avoids (2026):** the RB share's one losing season. RB rows in 2026 are 0.26% better without it (z 1.0; 576
  player-origins), all rows 2026 +0.09% (z 1.0). That is inside noise: WR-only is not shown to be better in 2026,
  only not worse, and it removes the cell that sat at z −0.997 against the −1 bar in round 1.
- So WR-only is the cautious choice, not the more accurate one on the record. It trades a measured pooled gain at RB
  for not carrying a position that went the wrong way in the latest season.

### Largest moves at the frame's latest 2026 origin (frame data, not a board)

`moves_2026_last_origin` in the JSON: the 15 largest changes in the mean-basis later-week sum under RB+WR and under
WR-only, at origin Week 10 of 2026 (236 player-origins). **These are research-frame rows, not today's board**, and
at that origin every player has one graded week (the frame's 2026 is graded to Week 12), so a "sum" here is one week. The frame carries player
ids only, no names. Largest moves are about 1.3 points either way (the top four are WRs and are the same under both
settings); under RB+WR five of the 15 are RBs (largest −1.09), under WR-only none are.

### What this run does not show

- No fresh sample, no live replay, no board before/after: this task built no board and read none (this worktree
  holds no `data/board.json`). The project manager's note that the saved boards are Week 16, with no weeks after
  next left, was not checked here.
- The mean basis feeds the sums (ROS value, drop cost, waiver gains and bids, trade values). The shown weeks (median
  basis) would not move, so a WR's shown weeks and his sums would rest on slightly different numbers.
- Inherited from round 1: the frame, the Blend before R1 as the control, the uninvestigated frame spot check.

### Registry (round 2)

| Variant | Role | Result |
|---|---|---|
| `flat_030_wr_mean` | **primary (exploratory, post-hoc)** | mean leg: 2-SE path, checks (1)–(4) hold; passes its registered rule |
| `flat_030_wr_median` | diagnostic | positive, small (small-win size); not wired |
| `wr_vs_rbwr` | diagnostic | WR-only is worse than RB+WR pooled (z −4.8), level or slightly better in 2026 (z 1.0) |

Re-run: `python scripts/dev/r1flat/r1_flat_wr.py run` (about 5 seconds; `run dry` prints without recording). A
re-run rewrites the JSON and leaves recorded registry results as they are.

## What switching on changes today (Week 16 boards)

24 Dec 2026. **Switching `DERIVED_R1_FLAT` on today changes nothing for the rest of 2026, in either setting (RB+WR or
WR only): no rest-of-season value moves, so no drop candidate, waiver add or trade value moves, for the owner's team
or any other.** The share only reaches weeks after next week. The saved boards are Week 16 and the fantasy season
ends with Week 17, so the weeks left are this week and next week, and neither ever moves. The first builds a
switch-on would touch are next season's, from Week 1 through Week 15.

No board was built for this. The answer rests on three checks of the code and of the saved boards. The switch stays
OFF; it was patched only in-process (`unittest.mock`) in a scratch script.

**(a) Code.** `later_weeks.weekly` keeps every week `wi <= week + 1` as it is and gives the later value (and so the
flat share) only to weeks `wi >= week + 2`. `Ctx.skill_ros_live` (`scripts/model.py`) calls it with `start` = the
board's week, on weeks `start .. 17` (`model.LAST_REG_WEEK = 17`).

| Board week | Weeks that can take the share |
|---|---|
| 16 | none |
| 15 | 17 |
| 14 | 16, 17 |

`cheap_share`, `base_own` and the `R1_FLAT_*` names are read only in `scripts/later_weeks.py` and at the two
`scripts/model.py` sites (`skill_ros_live`, and the build keeping own_model's own numbers). Keepers, next-season
values, league odds and Future lineups do not read the share themselves; they could only move through a
rest-of-season week that moved, and none does.

**(b) Saved boards.** 13 files, all season 2026, Week 16: the owner's board and the 12 team boards
(`rangek/board_on.json`, `rangek/boards_on/1..12.json` in the session scratchpad; published boards, built with an
unrelated range switch on). `ros.weekly` appears only on `players[]`: 177 entries, of which 127 are RB/WR/TE (44 RB,
66 WR, 17 TE). Every one holds exactly the keys 16 and 17. None has a week above 17 or a week two or more past the
board's week (0 of 127). No week-keyed table anywhere in the 13 files goes past 17. Waiver rows, drop candidates and
trades carry no per-week rest-of-season table in the published boards, and `future` is empty on the owner's board.

**(c) Compute.** The owner's 11 RB/WR/TE (8 WR, 2 RB, 1 TE), their real `ros.weekly` from the saved board,
`later_weeks.weekly` at start 16 with a made-up Base number (25.0) and a made-up neutral game (7.0), on both bases,
under off, on with `("RB", "WR")` and on with `("WR",)`: 22 cases, 22 identical in all three and equal to the input.
Through `Ctx.skill_ros_live` on the test's stand-in board (`tests/test_r1_flat.py`'s pattern) at start 16: RB, WR and
TE on both bases, weeks and sum identical in all three settings (6 of 6). The same harness does move when a later
week exists, so the check is not blind: at start 15 on the mean basis Week 17 goes 12.0 → 13.2 at RB and WR under
RB+WR and at WR only under WR-only; at start 14 Weeks 16 and 17 move the same way.

**So the three requested comparisons are all "no change":** the owner's top drop candidate, top waiver add and
trade value order are the same under off, RB+WR and WR-only, because every number they are built from is the same.
This was established by the checks above, not by re-ranking: the published boards do not carry own_model's own
later numbers (no such field in the 13 files), so a re-ranked list could only come from a build.

**For scale, NOT today's board** (research frame, when later weeks exist):

- Round 1's "Size of the move (starters, at 0.30)", mean basis: a starter's later week moves about 0.4 points on
  average (RB 0.36, WR 0.40; 95th percentile about 1.05; largest 2.87 at RB, 3.27 at WR). A four-week sum moves
  1.36 at RB and 1.66 at WR on average (largest 7.47 and 9.51).
- `moves_2026_last_origin` in `reports/later_weeks_r1_flat_wr.json`: origin Week 10 of 2026, 236 player-origins,
  one graded week each, ids only. Largest moves are about 1.3 points either way (+1.33, −1.30, −1.11, −1.10, all
  WRs, the same under both settings). Under RB+WR five of the 15 largest are RBs (largest −1.09); under WR-only no
  RB moves.

**Not run.** No board build, live or replay. A real earlier-week before/after (how the drop, waiver and trade order
would have changed in, say, Week 10) needs a `--replay` build with the switch patched, once per setting. This job
did not run one.

## Round 2: what changed and why

The chief of staff's six points, in order.

1. **Round 1's verdict stands, unchanged.** The registered primary `flat_030_rbwr` does not pass: the median leg
   fails check (3) at RB (2026 z −1.6); the mean leg passes. Round 1's registry and JSON were not touched.
2. **WR only, mean basis: registered before scoring, and post-hoc.** `flat_030_wr_mean` was registered as the
   primary of its own file (`reports/registry/later_weeks_r1_flat_wr.jsonl`, commit `0be71c93`) before any WR-only
   score, labelled exploratory and chosen after seeing round 1's table on the same rows. It is not a fresh sample
   and its z values overstate the evidence. Scored on both legs:
   - **Miss size (mean leg, decides):** ROS-sum MAE 9.424 → 9.367, +0.58% (z 5.2), 6 of 6 seasons, 2026 +0.26%
     (z 0.9). WR rows alone 9.717 → 9.599, +1.21% (z 5.3).
   - **Pick-right on close pairs:** +1.96 points (z 6.1); WR pairs +3.02 (z 6.1).
   - **Median leg (decides nothing):** weekly MAE 4.780 → 4.770, +0.21% (z 4.6); pick-right +1.88 points (z 5.7).
   - **Registered checks, mean leg:** `protocol.verdict` 2-SE path (targeted rows = top-24 WR starters, z 2.3);
     (1) pick-right z 6.1; (2) weekly MAE on the mean basis +0.31% (z 7.0); (3) WR rows pooled / 2026 / starters
     z 5.3 / 0.9 / 2.3; (4) RB and TE rows identical to the control. All hold: **it passes the rule registered for
     it.** Expected realised gain +0.40%.
   - Against round 1's RB+WR mix it is worse pooled (mean ROS sum −0.31%, z −4.8) and inside noise in 2026
     (+0.09%, z 1.0).
3. **The WR-only setting is wired, OFF.** `later_weeks.R1_FLAT_POS = ("RB", "WR")` by default (nothing changes);
   `("WR",)` selects WR only, and only while `DERIVED_R1_FLAT` is on, which it is not. `tests/test_r1_flat.py` has 17
   tests (pinned off and default set; off identical whatever the set; on changes only the chosen positions' weeks
   after next on the mean basis; this week and next week never move). 8 of 8 mutations caught; a 32,000-call fuzz
   of the off path matched exactly. Detail: Wiring, "Round 2: the WR-only setting".
4. **Before/after on today's boards:** nothing moves in either setting; see the section above (13 Week 16 boards,
   127 RB/WR/TE entries, 0 with a week after next; 22 of 22 computed cases identical).
5. **Commit trailers.** From round 2 on, every commit ends with exactly these two lines; earlier commits were not
   rewritten.

   ```
   Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
   Claude-Session: https://claude.ai/code/session_01JLYG4YP2hKJTYWyZYUPUpY
   ```
6. **Full offline gate** (`python scripts/dev/gate.py --no-numpy`, run last, on the round's final code): 154 modules, 3,845 tests, OK
   (89 skipped; network blocked, numpy hidden). Round 1's figure was 154 modules, 3,839 tests; the 6 more are
   `tests/test_r1_flat.py`'s new `ThePositions` class.

**Where this leaves the choice.** Round 1's primary does not pass. The WR-only mean-basis variant passes its own
rule but was chosen after seeing round 1, so the only fresh evidence would be weeks graded after a switch-on, and
there are none left in 2026. Nothing is switched on; a switch changes only on the owner's word.

## Round 2: project manager's review (24 Dec 2026)

Checked against the files, not the workers' summaries:

- **Pre-registration order holds.** The three register lines of `reports/registry/later_weeks_r1_flat_wr.jsonl` are
  stamped 09:19:56 UTC (11:19 SAST) and unchanged since commit `0be71c93`; the three result lines are stamped
  09:24:36 UTC (11:24 SAST). The script's diff against `0be71c93` removes only the `run()` stub. Round 1's registry
  file has no diff since `84a9ef06`.
- **Numbers.** The report's round-2 tables match `reports/later_weeks_r1_flat_wr.json` (`decision`,
  `reproduction_gates`, `exact_zero`): mean leg 9.424 → 9.367, +0.58% (z 5.16), 2-SE path, 6 of 6 seasons, 2026
  +0.26% (z 0.87), WR starters +0.93% (z 2.33), pick-right z 6.08; median leg +0.21% (z 4.63), small-win by the rule
  alone, refused by the registry as a diagnostic.
- **Switches.** `DERIVED_R1_FLAT`, `DERIVED_BASE_CHEAP`, `DERIVED_BASE`, `DERIVED_NEXT` and `DERIVED_STACK` are all
  `False`; `R1_FLAT_POS == ("RB", "WR")`. The six later-week suites re-run with numpy hidden: 90 tests, OK (1 skip).
- **Week 16 boards.** Re-read independently: all 13 saved boards are Week 16 and every `ros.weekly` holds only
  weeks 16 and 17, so no week after next exists and a switch-on moves nothing for the rest of 2026.
- **Gate.** The saved log reads 154 modules, 3,845 tests, OK (89 skipped), exit 0; not re-run in this review.

Still open: no replay build, so there is no real before/after of the owner's drop, waiver and trade order for a week
where later weeks exist; "no change today" rests on no rest-of-season number moving, not on a re-rank.


## Switched on, 24 Dec 2026

The owner, 24 Dec 2026 (option card): **"WR-only on for 2027"**; and on how a change is judged: "You mention 2026
when stating whether or not something is successful. That view is too narrow. What happened previous season? 2026
should not be the final call every time". `later_weeks.DERIVED_R1_FLAT = True`, `R1_FLAT_POS = ("WR",)`, share 0.30,
mean basis (commit eae0da5a). RB and TE are unchanged; this week and next week never move. (Widened to RB and WR
the same day, on the owner's later answer: see "Round 2 of the switch-on: RB and WR, 24 Dec 2026" below.)

**Miss size and pick-right first, pooled over every season (2021-26):** rest-of-season sums MAE 9.424 → 9.367,
+0.58% (z 5.16; the plain all-rows pooled figure is +0.60%, z 5.3); close pairs picked right +1.96 points (z 6.08,
91,705 pairs; WR pairs +3.02). Better in 6 of 6 seasons on the deciding leg, 2025 +0.59% (z 2.1) and 2026 +0.26%
(z 0.9); best 2023 +1.09%. With 2026 left out the pooled gain is +0.64% (from the stored pooled and 2026 sums), so
2026 pulls the figure down a little and decides nothing. Table (+ = smaller misses; from
`reports/later_weeks_r1_flat_wr.json`, nothing re-scored; "won or tied" counts a season within 1 SE as a tie, as
`protocol.verdict` does):

| Change, leg (rows) | Pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Won or tied (1 SE) | Pooled without 2026 |
|---|---|---|---|---|---|---|---|---|---|
| WR-only, mean leg (decides), rest-of-season sum, all rows | +0.60% z 5.3 (MAE 9.4242 -> 9.3675) | +0.60% z 1.9 | +0.44% z 1.6 | +1.09% z 4.8 | +0.49% z 2.0 | +0.59% z 2.1 | +0.26% z 0.9 | 6 of 6 | +0.64% (n 18125); z not available without a re-score |
| WR-only, mean leg, weekly, all rows | +0.32% z 7.1 (MAE 4.9257 -> 4.9102) | +0.32% z 3.1 | +0.26% z 2.3 | +0.52% z 5.1 | +0.24% z 2.2 | +0.30% z 2.7 | +0.23% z 2.0 | 6 of 6 | +0.32% (n 50343); z not available without a re-score |
| WR-only, median leg (decides nothing), weekly, all rows | +0.21% z 4.7 (MAE 4.7799 -> 4.7697) | +0.27% z 2.1 | +0.19% z 1.7 | +0.30% z 2.9 | +0.21% z 2.1 | +0.13% z 1.3 | +0.16% z 1.4 | 6 of 6 | +0.22% (n 50343); z not available without a re-score |
| WR-only, median leg, rest-of-season sum, all rows | +0.56% z 4.7 (MAE 9.5026 -> 9.4499) | +0.88% z 2.3 | +0.47% z 1.9 | +0.80% z 4.1 | +0.48% z 2.0 | +0.37% z 1.2 | +0.16% z 0.5 | 6 of 6 | +0.60% (n 18125); z not available without a re-score |
| WR-only, mean leg, ros_sum, WR rows | +1.21% z 5.3 | +1.22% z 1.9 | +0.92% z 1.6 | +2.09% z 4.8 | +0.98% z 2.1 | +1.19% z 2.1 | +0.54% z 0.9 | 6 of 6 | +1.28% (n 8680); z not available without a re-score |
| WR-only, median leg, weekly, WR rows | +0.43% z 4.7 | +0.55% z 2.1 | +0.38% z 1.7 | +0.57% z 2.9 | +0.42% z 2.1 | +0.28% z 1.3 | +0.34% z 1.4 | 6 of 6 | +0.44% (n 24185); z not available without a re-score |
| WR-only, close-pair pick-right (mean leg) | +1.96 pts z 6.08 (91,705 pairs; WR pairs +3.02 z 6.08; RB, TE 0.00) | not stored by season |||||| - | not available without a re-score |
| For reference: round 1 RB+WR, mean leg, rest-of-season sum, all rows | +0.88% z 6.98 | +0.95% z 2.6 | +1.14% z 4.2 | +1.32% z 5.5 | +0.93% z 2.8 | +0.75% z 2.3 | +0.17% z 0.6 | 6 of 6 | not available without a re-score |

Honesty line, unchanged: WR-only was chosen after round 1 on these rows, so the only fresh evidence is weeks graded
after the switch-on.

**Diagnostic `rb_by_season` (exploratory, chosen after round 1, not wired in this round; RB was wired in round 2: see
the section "Round 2 of the switch-on: RB and WR, 24 Dec 2026").** Round 1
left RB out on its 2026 cell alone. RB per season, from `reports/later_weeks_r1_flat.json` (`position_cells_leg_loss`)
and the round-1 re-run's pick-right:

| Round 1 flat 0.30, RB cell (exploratory; not wired in round 1, wired in round 2) | Pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Won or tied (1 SE) | Pooled without 2026 |
|---|---|---|---|---|---|---|---|---|---|
| mean leg, rest-of-season sum, RB rows | +1.02% z 5.0 (n 5874) | +1.01% z 2.0 | +2.02% z 3.5 | +0.76% z 1.6 | +1.41% z 2.7 | +0.55% z 1.3 | -0.27% z -1.0 | 6 of 6 | not available without a re-score |
| median leg, weekly, RB rows | +0.42% z 4.3 (n 16380) | +0.03% z 0.1 | +1.14% z 4.3 | +0.57% z 2.0 | +0.77% z 3.5 | +0.05% z 0.3 | -0.34% z -1.6 | 5 of 6 | not available without a re-score |
| RB close-pair pick-right, mean leg | +2.41 pts z 4.29 (20,611 pairs) | not stored by season |||||| - | not available without a re-score |
| RB close-pair pick-right, median leg | +1.75 pts z 2.83 (17,110 pairs) | not stored by season |||||| - | not available without a re-score |

RB gained in each of 2021-25 on both legs; 2025 was small (+0.55% mean, z 1.3; +0.05% median, z 0.3) and 2026 was
the only loss (−0.27%, z −1.0 on the mean leg, a tie within 1 SE; −0.34%, z −1.6 on the median leg, a loss). On the
mean leg RB is 6 of 6 won or tied, on the median leg 5 of 6. The owner then answered "RB and WR for 2027
(Recommended)" (24 Dec 2026): `R1_FLAT_POS` was widened to `("RB", "WR")` in round 2 (see "Round 2 of the switch-on: RB and WR, 24 Dec 2026" below).

Registry: `reports/registry/qb_later_on_20261224.jsonl` (idea `qb_later_on`, registered at 47966fdf before any score,
committed 42d7ef38; primary `switch_on_as_approved`, diagnostics `off_control`, `by_season_view`, `rb_by_season`).
Branch `claude/qb-later-on`, not pushed, not merged: nothing is live until the chief of staff's PR is merged.

Result of the round (all four registered conditions pass):
1. QB frame re-run (`scripts/dev/qbdoubt/inputs.py`, `run.py`, `compare.py`; no `--record`): 0 differences in
   3,117 numeric leaves against `reports/registry/qb_in_doubt_cut.json`. `inputs.py` printed MOVED for the cache's
   2026 matrix rows (weeks 2-15 now hash 23cdfe8c..., round 1 b7379f77...); the scores did not move.
2. WR-only frame re-run (`scripts/dev/r1flat/r1_flat_wr.py run dry`: nothing recorded or written): reproduction
   gates (a)-(d) pass, RB and TE rows identical to the control; mean leg ROS-sum MAE 9.424 → 9.367, +0.58% (z 5.16),
   6 of 6 seasons, WR starters +0.93% (z 2.33), pick-right +1.96 points (z 6.08).
3. The 12 boards of 24 Dec 13:45 SAST (Week 16, `scripts/dev/boards.py`, offline, snapshot of the shared cache),
   switches on against both patched off: 14 leaves differ in all, one per file, `in_doubt_p.QB` 0.95 → 0.83. No
   number, chance or flag moved for any player; no QB asterisk changed (unlisted QBs all read 95.5%; Burrow 62% and
   Lawrence 66%, both Questionable, stay starred). No WR later-week sum moved: Week 16's `ros.weekly` holds only
   weeks 16 and 17, so no week after next exists this season. `off_control`: the both-off tree's 12 boards equal a build of commit 47966fdf on the same snapshot, leaf for leaf (0 differing leaves in 15 files).
4. `scripts/dev/gate.py --no-numpy`, full: 157 modules, "Ran 3890 tests in 415.697s ... OK (skipped=89)".

### Project manager's review, 24 Dec 2026 (switch-on round)

- **Primary `switch_on_as_approved`: passes, 4 of 4 registered conditions.** `protocol.verdict` on the deciding mean
  leg (stored, reproduced by the dry re-run): adopt, 2-SE path, rest-of-season sum MAE 9.424 → 9.367, +0.58% (z 5.16),
  6 of 6 seasons won (2025 +0.59%, z 2.1; 2026 +0.26%, z 0.9), WR starters z 2.33; close pairs picked right +1.96
  points (z 6.08). The weekly loss on the same leg adopts as a small win (+0.31%, z 6.97, 6 of 6).
- Checked against the files: every per-season cell above against `reports/later_weeks_r1_flat_wr.json`; the on and
  off boards diffed again (no later-week number moved: Week 16 has no week after next); in a scratch copy
  `DERIVED_R1_FLAT = False` fails 3 pins and `R1_FLAT_POS = ("RB", "WR")` fails 2; full gate on the head 3890 tests
  OK. The WR frame was not re-run a second time.
- Open: the setting was chosen after round 1 on the same rows; no board this season shows the change moving a
  number; per-season pick-right and the pooled z without 2026 need a re-score. `R1_FLAT_POS` was `("WR",)` as this
  project was briefed; it was widened to `("RB", "WR")` in round 2, with the pins updated (see "Round 2 of the switch-on: RB and WR, 24 Dec 2026" below).

## Round 2 of the switch-on: RB and WR, 24 Dec 2026

**What changed and why.** The owner answered later the same day: **"RB and WR for 2027 (Recommended)"** (24 Dec
2026, relayed and confirmed first-hand by the chief of staff; it replaces that morning's "WR-only on for 2027"). RB
had been left out in round 1 on its 2026 cell alone; under the owner's new season rule one season does not decide. The
change is one line, `later_weeks.R1_FLAT_POS = ("RB", "WR")` (was `("WR",)`); `DERIVED_R1_FLAT` stays on,
`R1_FLAT_SHARE` 0.30, `R1_FLAT_BASES` `("mean",)`. Mean basis only: an RB's or a WR's weeks after next on the sums
(value, drop cost, waivers, trades) are round(0.70 × value + 0.30 × own_model's own later value, 1), once. TE, QB, K
and DEF are unchanged, the shown median weeks are unchanged (the median basis is not wired), and this week and next
week never move. Pins in `tests/test_r1_flat.py` (`Shipped`) updated: on for RB and WR on the mean basis, TE
identical to off, this week and next week never move, and narrowing back to `("WR",)` leaves RB identical to off.
Registry: `reports/registry/qb_later_on_r2_20261224.jsonl` (idea `qb_later_on_r2`, primary
`switch_on_rbwr_as_approved`, registered at ef7ae138 before any round-2 score). Honesty: this is round 1's registered
primary `flat_030_rbwr` on its passing mean leg; every figure below was seen before the switch-on, so the only fresh
evidence is weeks graded after it.

**Miss size and pick-right, pooled 2021-26 first** (from stored files only, nothing re-scored; + = smaller misses or
more close pairs picked right; all rows from `reports/later_weeks_r1_flat_wr.json` `round1_rbwr_rerun`, cells from
`reports/later_weeks_r1_flat.json` `position_cells_leg_loss`):

- Mean leg (wired): rest-of-season sum MAE 9.424 → 9.336, +0.88% (z 6.98, 2-SE path); weekly MAE 4.9257 → 4.9022,
  +0.45% (z 8.77, small win). Close pairs picked right +2.50 points (z 6.26, 91,705 pairs); starter pairs +1.08
  (z 2.76, 15,233); RB pairs +2.41 (z 4.29, 20,611); WR pairs +3.02 (z 6.08, 59,530); TE pairs 0.00 (11,564).
- Median leg (not wired): weekly MAE 4.7799 → 4.7633, +0.32% (z 5.95, small win); rest-of-season sum MAE 9.503 →
  9.418, +0.84% (z 6.22). Close pairs +2.29 points (z 5.55, 73,444 pairs); RB +1.75 (z 2.83, 17,110); WR +2.93
  (z 5.67, 47,318); TE 0.00.

**Then every season** (z in brackets; "won or tied" counts a season within 1 SE as a tie, as `protocol.verdict`
does):

| Cell, leg, measure (rows) | Pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Won or tied |
|---|---|---|---|---|---|---|---|---|
| All rows, mean leg (wired), ROS sum | +0.88% (6.98) | +0.95% (2.6) | +1.14% (4.2) | +1.32% (5.5) | +0.93% (2.8) | +0.75% (2.3) | +0.17% (0.6) | 6 of 6 |
| All rows, mean leg (wired), weekly | +0.45% (8.77) | +0.52% (3.6) | +0.60% (4.6) | +0.66% (5.5) | +0.40% (3.3) | +0.38% (3.2) | +0.17% (1.4) | 6 of 6 |
| All rows, median leg (not wired), weekly | +0.32% (5.95) | +0.28% (1.8) | +0.56% (4.2) | +0.47% (3.5) | +0.45% (3.5) | +0.15% (1.3) | +0.05% (0.4) | 6 of 6 |
| All rows, median leg (not wired), ROS sum | +0.84% (6.22) | +0.80% (1.7) | +1.29% (4.5) | +1.14% (4.3) | +1.04% (2.9) | +0.60% (1.9) | +0.15% (0.6) | 6 of 6 |
| RB cell, mean leg (wired), ROS sum (5,874) | +1.02% (4.96) | +1.01% (2.0) | +2.03% (3.5) | +0.76% (1.6) | +1.41% (2.7) | +0.55% (1.3) | −0.27% (−1.0) | 6 of 6 |
| WR cell, mean leg (wired), ROS sum (9,717) | +1.21% (5.33) | +1.22% (1.9) | +0.92% (1.6) | +2.09% (4.8) | +0.98% (2.1) | +1.19% (2.1) | +0.54% (0.9) | 6 of 6 |
| RB cell, median leg (not wired), weekly (16,380) | +0.42% (4.29) | +0.03% (0.1) | +1.14% (4.3) | +0.57% (2.0) | +0.77% (3.5) | +0.05% (0.3) | −0.34% (−1.6) | 5 of 6 |
| WR cell, median leg (not wired), weekly (26,793) | +0.43% (4.68) | +0.55% (2.1) | +0.38% (1.7) | +0.57% (2.9) | +0.42% (2.1) | +0.28% (1.3) | +0.34% (1.4) | 6 of 6 |

The other measure of each cell is stored pooled and for 2026 only (per season not stored, not re-scored): RB mean
leg weekly +0.51% (z 5.70; 2026 −0.17%, z −1.0); WR mean leg weekly +0.63% (z 7.11; 2026 +0.47%, z 2.0); RB median
leg ROS sum +1.04% (z 4.46; 2026 −0.01%, z −0.0); WR median leg ROS sum +1.14% (z 4.72; 2026 +0.33%, z 0.5).
Close-pair pick-right is not stored by season. On the wired mean leg every season gains at all rows and at WR; RB
gains in 2021-25 and is level in 2026 (−0.27%, a tie within 1 SE).

### Verification

**Verdict: PASS, 4 of 4 registered conditions** (primary `switch_on_rbwr_as_approved`; checked on head 9a55894d,
24 Dec 2026, from 16:20 SAST). It is a pass on round 1's rows: nothing below is fresh evidence.

**Miss size and pick-right, pooled 2021-26** (mean leg, the wired one; re-scored by the dry run, equal to the stored
figures): rest-of-season sum MAE 9.424 → 9.336, +0.88% (z 6.98), `protocol.verdict` adopt on the 2-SE path; weekly
MAE 4.9257 → 4.9022, +0.45% (z 8.77, small win). Close pairs picked right +2.50 points (z 6.26, 91,705 pairs); RB
pairs +2.41 (z 4.29, 20,611); WR pairs +3.02 (z 6.08, 59,530); TE pairs 0.00 (11,564: TE's share is 0, so its picks
are the control's).

**Every season** (mean leg, all rows, re-scored): rest-of-season sum 2021 +0.95% (z 2.6), 2022 +1.14% (4.2), 2023
+1.32% (5.5), 2024 +0.93% (2.8), 2025 +0.75% (2.3), 2026 +0.17% (0.6): six gains in six seasons. Weekly: +0.52%,
+0.60%, +0.66%, +0.40%, +0.38%, +0.17% (z 3.6, 4.6, 5.5, 3.3, 3.2, 1.4). Diagnostic `rb_cell_by_season` (stored,
not re-scored, never adoptable): RB rows, mean leg, rest-of-season sum pooled +1.02% (z 4.96, 5,874 rows); 2021
+1.01% (2.0), 2022 +2.03% (3.5; stored 2.025), 2023 +0.76% (1.6), 2024 +1.41% (2.7), 2025 +0.55% (1.3), 2026 −0.27%
(−1.0); five gains and one small loss inside 1 SE. Median leg (not wired), weekly, RB rows: pooled +0.42% (z 4.29,
16,380 rows); +0.03% (0.1), +1.14% (4.3), +0.57% (2.0), +0.77% (3.5), +0.05% (0.3), −0.34% (−1.6): five gains, one
loss. RB close pairs: mean leg +2.41 points (z 4.29), median leg +1.75 (z 2.83, 17,110 pairs); not stored by season.

The four conditions:

1. **Frame: pass, re-run.** `scripts/dev/r1flat/r1_flat_wr.py run dry` printed "gates (a)-(d): passed" and "DRY RUN:
   nothing recorded, nothing written" (gate (d) is round 1's RB+WR mix against `reports/later_weeks_r1_flat.json`).
   Dry mode computes the `round1_rbwr_rerun` block but does not print it, so it was read from the run's memory by a
   scratch wrapper outside the repo (the script was not edited; the wrapper only copies the block at the script's
   last input check): all 120 leaves, both legs, equal the stored `reports/later_weeks_r1_flat_wr.json` block
   exactly. TE: the mix's share at TE is 0.0 and gate (b) passed; TE close pairs gain 0.000. `git status` clean after.
2. **Wiring: pass.** `tests.test_r1_flat`, numpy hidden: 21 tests OK. `scripts/dev/mutate.py` in a scratch copy:
   `DERIVED_R1_FLAT = False` is caught (first failing test `Shipped.test_narrowing_to_wr_leaves_rb_as_off`);
   `R1_FLAT_POS = ("WR",)` is caught (`Shipped.test_pinned_on_rb_and_wr_mean_basis`). 2 of 2 caught.
3. **Boards: pass, with nothing to see.** The 12 boards built offline by `scripts/dev/boards.py` on one snapshot of
   the shared cache (clock frozen at 13:45 SAST, 24 Dec; Week 16), head 9a55894d against ef7ae138: **0 differing
   leaves in 18 files (384,415 leaves compared; only `generated_at` ignored); 12 of 12 boards identical.** That is the
   expected result and shows nothing about the change: a Week 16 board holds weeks 16 and 17 only, so no week after
   next exists for the share to move. Both sides also ran as the tool's offline build, whose warnings say RB, WR and
   TE used the earlier model (no earlier full build of the week to start from), so these boards would not have shown
   a move even with a later week. QB asterisks, the same on both sides: `in_doubt_p.QB` 0.83; 19 QBs on the boards,
   two starred, Burrow (62% to play, Questionable, 26.3 healthy) and Lawrence (66%, Questionable, 23.1); every
   unlisted QB reads 95.5% and is unstarred; no QB projection moved. Diagnostic `wr_only_control`: the head with
   `R1_FLAT_POS` patched to `("WR",)` in a scratch copy, same snapshot and clock, equals ef7ae138's boards: 0
   differing leaves in 18 files. Scores exactly 0.
4. **Gate and docs: pass.** `scripts/dev/gate.py --no-numpy`, full: 157 modules, "Ran 3890 tests in 558.450s ... OK
   (skipped=89)". `scripts/dev/docs_check.py --base origin/main`: "missing lines and tokens: 0" (CLAUDE.md rule
   tokens 1361, 0 missing). Both on 9a55894d; this section's commit (a88b4dc4) changes only this file and the registry
   file, and both were run again on it: the same 157 modules, "Ran 3890 tests in 527.620s ... OK (skipped=89)", and
   "missing lines and tokens: 0".

**Diagnostic `early_week_replay`: run, and it could not show the change.** `build_board.py --replay 14` (numpy
hidden, network blocked, clock frozen, scratch copies with their own cache copy) built Week 14 on the head and on the
`("WR",)` copy: 0 differing leaves of 19,513. It is not evidence either way. The cache holds only the Blend export
fitted for Week 16, which the loader rightly refuses for a Week 14 build (in sample), so RB, WR and TE fell back to
own_model on both sides. The value and the Base number are then the same number and a 30% lean changes nothing.
Missing, exactly: a Blend export fitted for Week 14 or earlier at today's field version (the exports in git history
for earlier weeks are at older field versions). The replay board also carries only the owner's 2 RBs (4
later-week leaves). Nearest stored view, frame data and not a board (`moves_2026_last_origin`, origin Week 10 of
2026, 236 player-origins): 5 of the 15 largest moves of the later-week sum are RBs, the largest −1.09 (12.92 →
11.82), −1.08 (8.63 → 7.56) and −0.82 (10.73 → 9.91) points.

**Owner's board, once** (`python3 scripts/build_board.py`, numpy hidden, live data, output to the scratch folder;
17:28 SAST): built, Week 16, 14 players, exit 0. `in_doubt_p.QB` 0.83; Williams 95.5%, unstarred. Its two warnings
are not from this change: the weather fill stopped on HTTP 429, and "WR numbers use the earlier model this build:
its player data looks unusual" (the WR input guard: 2 of 1,737 inputs out of range, `t_ftn_plays_s_n` among them).
The chief of staff should look at that guard before the next live build. `data/trade_values_history.json` and
`reports/challenger_log.json` were restored; `git status` clean.

**What this does not show.**
- The setting comes from round 1's rows (its registered primary `flat_030_rbwr`, mean leg). There are no fresh rows;
  the only fresh evidence will be weeks graded after the switch-on, from Week 1 of 2027.
- No board or replay shows an RB number moving: Week 16 has no week after next, and the one replay the cache serves
  runs without the Blend. The wiring is shown by the unit tests only.
- Pick-right is not stored by season, on either leg; the per-season view is miss size only.
- Not re-scored: the RB and WR cells by season (stored `position_cells_leg_loss`), and the pooled figure without any
  one season. Re-scored: the all-rows block on both legs.
- The median basis (the shown weeks) is not wired and is unchanged.

Registry: results recorded for all four variants in `reports/registry/qb_later_on_r2_20261224.jsonl`. Unregistered
and unadoptable, said for completeness: the scratch wrapper that read the dry run's block, and a first attempt at
the boards with the clock at the snapshot's time (16:20 SAST), which stopped before any board because the cached
schedule had expired by then; no number came from it.

### Project manager's review of round 2, 24 Dec 2026

Verdict on the registered primary `switch_on_rbwr_as_approved`: **passes, 4 of 4 conditions**, as a confirmation of
the owner's decision on rows already seen; nothing here is fresh evidence. Miss size and pick-right, mean leg (the
wired one), pooled 2021-26: rest-of-season sum MAE 9.424 -> 9.336, +0.88% (z 6.98; `protocol.verdict`: adopt, 2-SE
path); weekly +0.45% (z 8.77); close pairs picked right +2.50 points (z 6.26), RB pairs +2.41 (z 4.29), WR +3.02,
TE 0.00. Every season, rest-of-season sum: +0.95, +1.14, +1.32, +0.93, +0.75, +0.17%. I read these again from
`reports/later_weeks_r1_flat_wr.json` (`round1_rbwr_rerun`); they match.

Checked by me on the files: the only code change since ef7ae138 is `R1_FLAT_POS = ("RB", "WR")`
(`DERIVED_R1_FLAT` True, share 0.30, `R1_FLAT_BASES` ("mean",) unchanged); `QB_IN_DOUBT_P` is in `derived_r6.ON`;
no other switch moved; `data/` and `BACKLOG.md` untouched. `tests.test_r1_flat` + `tests.test_qb_in_doubt`, numpy
hidden: 36 OK. The independent review passed with notes; I closed its three text notes (the `model.py` comment and
the `On` class docstring in `tests/test_r1_flat.py` now say RB and WR, commit f1a44025; Verification item 4 above
now carries the final-head counts). Its other two notes stand as disclosed: line 525's "wrong way in the latest
season" is history of the earlier WR-only choice, and RB 2022 is stored as 2.025 (shown as +2.02 or +2.03).

Gate on f1a44025 (the last commit that touches code or tests): `scripts/dev/gate.py --no-numpy`, 157 modules, "Ran
3890 tests in 484.768s ... OK (skipped=89)". `scripts/dev/docs_check.py --base origin/main` on the final head:
"missing lines and tokens: 0".

What nobody has shown: an RB number moving on a built board. Week 16 has no week after next (12 boards: 0 differing
leaves, expected), and the Week 14 replay fell back to the earlier model on both sides for want of a Blend export
fitted for Week 14 or earlier. The wiring rests on the unit pins and three caught mutations. Separate from this
change: the live build's WR input guard sent WR to the earlier model (2 of 1,737 inputs out of range); the chief of
staff should look at it before the next live build.
