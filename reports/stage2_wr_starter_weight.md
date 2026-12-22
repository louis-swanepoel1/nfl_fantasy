# Stage 2: the WR starter weight, fitted (22 Dec 2026)

Owner, 22 Dec 2026: "Keep it off. Why only compare 1.5 and 2? Should we not discover our own interger for this us?
Every metric and dimension we use needs to show how it was derived." Objective, his option card: "Starters, pooled
as guard": graded on the top 36 WRs' error and pick-right; it may not make all WRs worse.

**Result: the derived value is 1 (a = 0, no weighting).** Chosen walk-forward, the weight lands on 0 for 2024, 2025
and 2026; where an earlier, thinner history picked a weight (2022, 2023) it lost in the season it was scored on.
No point on the curve from 1.25x to 4x beats no weighting on top-36 error (every |z| under 1.2), and the heavy
end starts to cost all WRs (4x: z -1.2). The switch stays off; nothing was pushed; no runtime change.

![The curve](stage2_wr_starter_weight.svg)

## The curve
Served WR number against a = 0, rolling origin 2021-26, 13,331 identical graded rows (top 36: 3,528), + = better,
z from paired SEs clustered by team-game (pick-right: clustered by week). Weight of a starter's row = 1 + a.

| a | Weight | Top 36 MAE | All WRs MAE | Seasons won/tied (all) | Top 36, 2026 | All WRs, 2026 | Pick-right, top-24 pairs | Top-36 pairs | Top-36 close calls (within 3) |
|---|---|---|---|---|---|---|---|---|---|
| **0 (today)** | 1x | 6.7224 points | 4.4513 points | – | – | – | 58.31% | 59.04% | 54.70% |
| 0.25 | 1.25x | -0.01% (z -0.3) | -0.01% (z -0.5) | 4/6 | +0.03% (z 1.0) | +0.03% (z 1.8) | 58.36% (z 0.8) | 59.05% (z 0.3) | 54.72% (z 0.3) |
| 0.5 | 1.5x | -0.04% (z -1.1) | -0.02% (z -1.0) | 3/6 | +0.05% (z 1.0) | +0.06% (z 1.9) | 58.40% (z 1.2) | 59.08% (z 0.7) | 54.75% (z 0.7) |
| 0.75 | 1.75x | -0.00% (z -0.0) | -0.00% (z -0.0) | 5/6 | +0.04% (z 0.6) | +0.06% (z 1.3) | 58.36% (z 0.6) | 59.07% (z 0.4) | 54.74% (z 0.4) |
| 1 | 2x | -0.01% (z -0.2) | -0.01% (z -0.3) | 6/6 | +0.06% (z 0.7) | +0.06% (z 1.0) | 58.30% (z -0.1) | 59.05% (z 0.2) | 54.72% (z 0.2) |
| 1.5 | 2.5x | -0.00% (z -0.0) | -0.00% (z -0.0) | 6/6 | +0.05% (z 0.5) | +0.05% (z 0.8) | 58.29% (z -0.1) | 59.09% (z 0.6) | 54.77% (z 0.6) |
| 2 | 3x | +0.01% (z 0.1) | -0.03% (z -0.9) | 6/6 | +0.09% (z 0.7) | +0.07% (z 0.9) | 58.30% (z -0.1) | 59.10% (z 0.7) | 54.79% (z 0.7) |
| 3 | 4x | -0.02% (z -0.2) | -0.06% (z -1.2) | 5/6 | +0.07% (z 0.4) | +0.05% (z 0.5) | 58.29% (z -0.2) | 59.13% (z 0.8) | 54.83% (z 0.8) |

- **Flat.** Top-36 error moves between -0.04% and +0.01% (0.003 of a point at most); the largest gain is a
  thousandth of a point at 3x, z 0.1. Measured: level between 1x and 3x; 4x costs all WRs.
- **Pick-right drifts up with the weight but never clears noise:** top-36 pairs +0.01 to +0.09 of a point (best z
  0.8, at 4x), top-36 close calls +0.02 to +0.13 (z 0.8). Top-24 pairs are level.
- **2026 likes every weight** (top 36 +0.03% to +0.09%, all WRs +0.03% to +0.07%, top-36 pairs 61.34% -> about
  61.6%, z 1.1 to 2.3), against small losses in 2021-24. One season of six; the walk-forward choice below could
  not have known it.

By season, top 36 / all WRs (% of MAE):

| a | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| 0.25 | -0.10 / -0.06 | +0.01 / +0.01 | +0.01 / +0.01 | -0.01 / -0.03 | +0.02 / +0.01 | +0.03 / +0.03 |
| 0.5 | -0.24 / -0.12 | +0.04 / +0.02 | -0.07 / -0.03 | -0.04 / -0.05 | +0.03 / +0.01 | +0.05 / +0.06 |
| 0.75 | +0.04 / -0.01 | +0.04 / +0.01 | -0.11 / -0.04 | -0.05 / -0.04 | +0.02 / +0.01 | +0.04 / +0.06 |
| 1 | -0.01 / -0.03 | +0.02 / -0.00 | -0.09 / -0.03 | -0.05 / -0.04 | +0.02 / +0.01 | +0.06 / +0.06 |
| 1.5 | -0.02 / -0.00 | +0.00 / -0.03 | -0.01 / +0.02 | -0.05 / -0.05 | +0.00 / +0.01 | +0.05 / +0.05 |
| 2 | +0.11 / -0.11 | -0.03 / -0.07 | -0.07 / -0.02 | -0.04 / -0.06 | -0.02 / -0.01 | +0.09 / +0.07 |
| 3 | +0.01 / -0.13 | -0.06 / -0.10 | -0.05 / -0.01 | -0.05 / -0.09 | -0.04 / -0.05 | +0.07 / +0.05 |

## Nested choice
For each test season, a* is picked on the seasons before it: among the weights whose all-WR error there is not
worse than a = 0 by more than 1 SE, the lowest top-36 MAE (tie: top-36 pick-right, then the smaller a).

| Test season | Chosen on | Weights that pass the guard | a* | Top-36 MAE there (vs a = 0) | Next best |
|---|---|---|---|---|---|
| 2022 | 2021 | 0, 0.75, 1, 1.5, 2, 3 | **2** | 6.7195 (+0.11%, z 0.5) | 0.75: 6.7240 |
| 2023 | 2021-22 | 0, 0.25, 0.75, 1, 1.5 | **0.75** | 6.6147 (+0.04%, z 0.7) | 1: 6.6170; 0: 6.6174 |
| 2024 | 2021-23 | 0, 0.25, 0.75, 1, 1.5 | **0** | 6.7721 | 1.5: 6.7726 |
| 2025 | 2021-24 | 0, 0.75, 1, 1.5 | **0** | 6.7607 | 1.5: 6.7618 |
| 2026 | 2021-25 | 0, 0.25, 0.75, 1, 1.5 | **0** | 6.6887 | 0.75: 6.6894 |

Each season scored at its a* (2021 at 0, no earlier season):

| | Nested result |
|---|---|
| Top 36 (the objective) | **-0.02% (z -0.9)**; by season 0, -0.03, -0.11, 0, 0, 0; MAE 6.7224 -> 6.7240 |
| All WRs (the guard) | **-0.02% (z -1.3)**; by season 0, -0.07, -0.04, 0, 0, 0; MAE 4.4513 -> 4.4521 |
| Pick-right | top-24 pairs 58.31% -> 58.30% (z -0.1); top-36 pairs 59.04% -> 59.02% (z -0.7); top-36 close calls 54.70% -> 54.67% (z -0.7) |
| 2026 confirmation (a chosen on 2021-25 = 0) | exactly today's numbers: 0 on every measure |
| `protocol.verdict`, objective reading (top 36; all WRs as the guard) | **no path**: the guard rows are worse beyond noise (z -1.29) |
| `protocol.verdict`, pooled reading (all WRs; top 36 targeted) | **no path**: pooled worse beyond noise (z -1.29) |
| Expected realised gain | -0.003% |

- **Verdict: not adopted; the fitted weight is 1.** The procedure's own answer on all the history we have
  (2021-25) is a = 0, and it has been 0 since 2024. The two early picks (3x on one season, 1.75x on two) were noise:
  each lost on the season it served (2022 -0.03% top 36 and -0.07% all; 2023 -0.11% and -0.04%).
- **Why the weight does nothing by the time the number is served** (from the full check, unchanged here): the
  median-regression member is 0.25 to 0.30 of the served number on rank-recipe rows, and the level-shift table,
  refitted each week on the weighted member, takes the starters' lift back.
- **What is left open:** 2026 alone favours a weight (z up to 1.9 on all WRs at 1.5x, 2.3 on top-36 pairs at
  1.25x). The nested choice re-reads it for free once 2027 is graded: rerun `stage2.py score` with 2027 as a test
  season. Not run: the inventory's continuous form (1 + a × clip(number / 12, 0, 1)).

## What turning it on would need (not recommended)
Set `blend_model.STARTER_W_POS = ("WR",)` and `STARTER_W` to the chosen 1 + a on `main`, then rebuild WR's
walk-forward file with the weights and push it and the export to `blend-train` (the tag refuses a file fitted the
other way), both only on the owner's word. With a* = 0 there is nothing to switch on.

## How it was run
- **Registered before any score** (commit debd0fa; `reports/registry/research_wr_fit_tests.jsonl`, idea
  `wr_starter_weight_fit`): primary `nested`; the seven fixed weights are diagnostics. Seen before registering:
  1.5x and 2x (the full check, `reports/research_wr_fit_tests.md`).
- **Form:** a starter is a row the Base model's walk-forward number (point-in-time, in the training matrix for
  every fitted season) ranks in the top 24 WRs of his week (`blend_model.starter_flags`), as in the full check.
  The served number can't define it in the fit: it exists only from 2021.
- **One rebuild per weight** (`scripts/dev/wrtests/fullcheck.py rebuild`): the version 18 walk-forward file copied
  to the scratchpad and rewritten week by week, 98 weeks, the member refitted every week, then E4, the rank member
  and its learned weight. Served as today (`fullcheck.served`): constant and level-table shifts, rank recipe, line
  and QB-change leans, triggered recency. The a = 0 rebuild is byte-identical to the source file (same md5), so the
  control scores exactly 0 (0.0e+00). The shared `.cache` was not written; nothing went to `blend-train`.
- **Scores:** `scripts/dev/wrtests/stage2.py` (`frame`, `score --record --svg`): `wrfix/score.compare`, pick-right
  by `wscore.pick` (`pairwise.hit`), `protocol.verdict` with the registry entry. Top 36 and top 24 = the rows the
  control's served number ranks there, so every weight is scored on the same rows.
