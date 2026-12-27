# Calib-season switch-on (round 2): results

Owner, 27 Dec 2026: "Job 2 (Base calibration and season weights): Range season weights (Recommended), DEF shrink
1 → 100 (Recommended), QB shrink 1 → 1000, WR shrink 1 → 3". This report switches the parts on one step at a time
under the registration `reports/registry/calib_season_on_20261227.jsonl` (committed c7498b23 at 00:04 SAST on
28 Dec 2026, before any score). One primary per step; only a step's primary can keep its switch on. Every time here is
SAST.

## Step 1: QB and DEF shrink on (own_model.RIDGE QB 1000, DEF 100; matrix.RIDGE rides along)

**Result: both stay on.** QB and DEF each pass on the sound path with no season clearly worse; close-pair pick-right
is level (inside the bar). Scored 00:11 SAST on 28 Dec 2026.

- **QB:** the miss falls from 8.262 to 8.242 points a game (−0.24%, z +1.58), and by 0.49% among the weekly top 12
  (z +2.79). Close-pair pick-right 54.5% → 54.3% (z −0.95). 2021-26 alone: −0.09% miss (z +0.34), won or tied in 4
  of 6 seasons; pick-right z −1.56. Verdict: **adopt, sound path**; no scored season below z −2.
- **DEF:** the miss falls from 5.159 to 5.155 (−0.09%, z +1.46); top 12 −0.03% (z +0.42). Pick-right 56.5% → 56.5%
  (z −0.19). 2021-26 alone: −0.13% (z +1.24), 5 of 6 seasons. Verdict: **adopt, sound path**; the one season below
  z −2 (2017, z −2.26) is before 2021 and counts in the pool only (owner, 25 Dec: "Widen; old seasons pooled only").
- The gains are small: expect them to be mostly noise-sized in any one week. The owner chose these values on 27 Dec;
  the registered ship rule (a path and no scored season below z −2) is met at both positions, so no
  `data/season_guard.json` entry is needed.

How it was scored (as registered): the served Base number (own_model, today's fit mode and calibration, every other
switch as on the branch) walked rolling-origin through `own_model_eval.walk_window` (round 1's harness,
`scripts/dev/calibseason/base_calib.py`), both arms walked fresh in this run (`scripts/dev/calibseason/switch_on.py
step1`). The on arm is identical, row for row, to round 1's fixed-value walk (largest difference 0). Paired on the same
graded rows, SE clustered by team-game, seasons at equal weight, seasons 2013-2020 in the pool only, 2026 one season
among the rest. The off arm against itself scores exactly 0 (asserted). Pick-right: `scripts/pairwise.py` rule, pairs
within 3 points at the same position and week.

### QB, season by season

| season | rows | miss today | miss on | change | z | close pairs right, today | on | z |
|---|---|---|---|---|---|---|---|---|
| **pooled, 14 seasons at equal weight** | 6756 | 8.262 | 8.242 | +0.24% | +1.58 | 54.5% | 54.3% | -0.95 |
| targeted rows (top 12 by today's number each week) | 2628 | 8.987 | 8.943 | +0.49% | +2.79 | | | |
| 2013 (pooled only) | 448 | 8.749 | 8.711 | +0.43% | +0.64 | 53.0% | 54.1% | +0.90 |
| 2014 (pooled only) | 447 | 8.568 | 8.485 | +0.97% | +1.87 | 55.9% | 56.0% | +0.02 |
| 2015 (pooled only) | 477 | 8.295 | 8.311 | -0.19% | -0.39 | 55.5% | 55.7% | +0.26 |
| 2016 (pooled only) | 486 | 7.785 | 7.677 | +1.39% | +3.10 | 55.5% | 56.2% | +0.80 |
| 2017 (pooled only) | 479 | 8.446 | 8.547 | -1.20% | -1.68 | 54.6% | 54.6% | +0.07 |
| 2018 (pooled only) | 482 | 8.713 | 8.671 | +0.49% | +1.79 | 54.2% | 54.3% | +0.11 |
| 2019 (pooled only) | 479 | 8.983 | 8.963 | +0.22% | +0.54 | 53.7% | 53.5% | -0.27 |
| 2020 (pooled only) | 505 | 8.766 | 8.708 | +0.66% | +1.79 | 52.7% | 51.5% | -2.98 |
| 2021 | 525 | 8.199 | 8.135 | +0.78% | +1.07 | 54.7% | 54.9% | +0.09 |
| 2022 | 497 | 7.566 | 7.655 | -1.18% | -1.17 | 54.8% | 52.9% | -1.76 |
| 2023 | 533 | 7.849 | 7.869 | -0.26% | -0.43 | 55.2% | 54.0% | -1.28 |
| 2024 | 531 | 7.924 | 7.920 | +0.05% | +0.16 | 54.7% | 53.4% | -1.56 |
| 2025 | 526 | 7.928 | 7.898 | +0.37% | +0.92 | 53.4% | 54.9% | +2.14 |
| 2026 | 341 | 7.894 | 7.840 | +0.68% | +1.24 | 55.2% | 53.9% | -1.09 |

### DEF, season by season

| season | rows | miss today | miss on | change | z | close pairs right, today | on | z |
|---|---|---|---|---|---|---|---|---|
| **pooled, 14 seasons at equal weight** | 6495 | 5.159 | 5.155 | +0.09% | +1.46 | 56.5% | 56.5% | -0.19 |
| targeted rows (top 12 by today's number each week) | 2628 | 5.541 | 5.539 | +0.03% | +0.42 | | | |
| 2013 (pooled only) | 470 | 5.516 | 5.497 | +0.34% | +1.16 | 56.0% | 55.9% | -0.10 |
| 2014 (pooled only) | 479 | 5.590 | 5.584 | +0.11% | +0.55 | 55.0% | 55.1% | +0.40 |
| 2015 (pooled only) | 479 | 5.503 | 5.486 | +0.32% | +1.77 | 56.3% | 56.5% | +0.44 |
| 2016 (pooled only) | 477 | 5.106 | 5.097 | +0.17% | +0.86 | 57.1% | 57.0% | -0.46 |
| 2017 (pooled only) | 481 | 5.322 | 5.335 | -0.25% | -2.26 | 56.8% | 56.9% | +0.28 |
| 2018 (pooled only) | 452 | 5.274 | 5.275 | -0.02% | -0.24 | 56.5% | 56.5% | +0.25 |
| 2019 (pooled only) | 474 | 5.559 | 5.562 | -0.04% | -0.25 | 56.0% | 56.2% | +0.57 |
| 2020 (pooled only) | 467 | 4.924 | 4.934 | -0.21% | -0.85 | 55.5% | 55.5% | -0.02 |
| 2021 | 478 | 5.058 | 5.050 | +0.14% | +0.51 | 56.5% | 56.3% | -0.48 |
| 2022 | 478 | 4.709 | 4.700 | +0.19% | +0.75 | 55.2% | 55.4% | +0.83 |
| 2023 | 480 | 5.205 | 5.201 | +0.09% | +0.43 | 57.5% | 57.4% | -0.41 |
| 2024 | 479 | 4.809 | 4.791 | +0.37% | +1.21 | 58.3% | 57.7% | -3.14 |
| 2025 | 478 | 5.050 | 5.036 | +0.27% | +0.96 | 57.3% | 57.4% | +0.18 |
| 2026 | 323 | 4.603 | 4.615 | -0.28% | -1.11 | 56.7% | 56.8% | +0.36 |

Two single seasons have pick-right below z −2 (QB 2020, DEF 2024); the registered stop reads the pooled pick-right
only (QB z −0.95, DEF z −0.19), so neither blocks. Noted for the season-end check.

### matrix.RIDGE (benchmark only; `matrix_ridge_benchmark`)

The matrix model's own miss, 2021-26, round 1's walk at each value. Nothing served reads it.

| position | ridge | miss at 1 | miss on | change | z |
|---|---|---|---|---|---|
| QB | 1000 | 7.897 | 7.875 | +0.28% | +1.00 |
| K | 10 | 3.716 | 3.716 | +0.01% | +0.56 |
| DEF | 3 | 4.918 | 4.917 | +0.02% | +0.80 |

### Checks before scoring (`refit_caches_rekey`)

- With step 1 on, the QB and DEF cache fingerprints (`own_model.median_cfg`, `pe_cfg`, `median_key`) carry the new
  ridge, so no median fit or residual pack is read under the old key; RB, WR, TE and K keys are unchanged.
- `blend_model.champion_version` for RB, WR and TE is unchanged (the export spec records `own_model.RIDGE`, WR 1), and
  `blend_model.load` accepts today's RB, WR and TE exports with numpy hidden.
- Committed data fitted on the Base walk that includes QB and DEF rows: `data/sim_params.json` (`sim_fit.py params`)
  and `data/range_params.json` (`research_ranges.py prep`/`params`) were fitted on the walk-forward mean with the
  ridge at 1. They are stale at QB and DEF by the size above (a 0.2% shift in the mean), not regenerated here: the
  brief keeps both files untouched in this task because step 2 refits both under the new season weights, which then
  reads the step 1 ridge too. Nothing else committed is fitted from the QB or DEF Base fit.

### Boards before and after, 12 teams (`boards_on_off_12_teams`)

Built with `scripts/dev/boards.py` (fast build, network blocked) on a snapshot of the shared cache, the clock frozen at
Sat 26 Dec 2026 00:00 SAST, Week 16 (the snapshot's own clock left the Week 15 stat file too old to read, so the matrix
did not run; the clock was set to when every cached file was fresh). "Before": commit c7498b23 in its own
`git worktree`; "after": this branch with step 1 on. All 12 boards differ; **no lineup, late swap, claim, drop or plan
step changes on any board; no RB, WR, TE or K number moves** (every numeric field of every player row and start/sit
row compared: only QB and DEF rows move).

- **QB:** 26 of 122 QBs on the start/sit list move this week; mean −0.23, range −2.1 to +0.8. Largest: Daniel Jones
  11.1 → 9.0, Joe Burrow 25.9 → 24.6, Matthew Stafford 12.0 → 11.0, Carson Beck 11.8 → 10.8, Justin Herbert
  14.6 → 15.4, Trevor Lawrence 22.5 → 21.8. The heavier ridge pulls QBs toward the fitted average: the high and the
  thin-history ones come down a little.
- **DEF:** 14 of 32 move by 0.1-0.2 (mean −0.11): Chiefs 5.3 → 5.1, Dolphins 5.2 → 5.0, Commanders 4.9 → 4.7,
  Bills 4.8 → 4.6.

| team | what changes |
|---|---|
| 1 | QB/DEF numbers only |
| 2 | one DEF stream row (Packers) worth $1 → $2, verdict "value-capped" → "bench", bid stays $1; start/sit suggestion text numbers only (Goff 21.6 → 21.0, Cousins 17.9 → 17.7), same call |
| 3 | Ravens DEF stream skip → "bid to win" $1, added as a fallback under "not needed" (drop Kaelon Black); plan steps unchanged; stream margins +0.1 |
| 4 | one DEF stream row "starter now" → "bench" (worth under $1, no claim either way) |
| 5 | Bryce Young (QB) gains a matchup chip; DEF stream margins ±0.1 only |
| 6 | Lamar Jackson (QB) gains a matchup chip; numbers only |
| 7 | DEF stream margins 0.1 only |
| 8 | Texans spare-DEF margin 2.3 → 2.2; a $25 go-for-it alternative's margin −0.8 → −0.7, same bid |
| 9 | DEF stream worth up $1-2 (margins +0.1-0.2); bids stay $1; plan unchanged |
| 10 | start/sit suggestion numbers only (Lawrence 22.5 → 21.8, Herbert 14.6 → 15.4), same call |
| 11 (owner) | DEF stream margins ±0.1 only; no plan, lineup or suggestion change |
| 12 | DEF stream margins 0.1 only |

### Switch, tests, docs

- `scripts/derived_calib.py`: `ON` is now a table, one entry per part: `own_model.RIDGE` ("QB", "DEF"),
  `matrix.RIDGE` True, `sim.SEASON_SHARE` False. A part that is off returns today's very object.
- `tests/test_derived_calib.py`: `Shipped` pins this state (QB 1000 and DEF 100, WR and the sim weights byte-identical
  to before, only QB/DEF cache keys move, Blend export spec unchanged); `Off` keeps the byte-identical check with every
  part off. Mutations (`scripts/dev/mutate.py`): setting QB/DEF back off, DEF alone back off, WR on early, matrix off,
  sim on early, and a position-blind switch: 6 of 6 caught.
- CLAUDE.md (Model › RB, WR and TE fit the median) names the QB and DEF shrink; the replaced line is at the end of
  `reports/rules_detail.md`. `reports/constants_status.md` row 14 updated.
