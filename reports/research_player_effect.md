# Player effect (Dec 2026)

**Question.** Some players keep beating (or missing) our number week after week. Does a player's own
record against our model, shrunk hard, make the next projection better?

**Pre-registered variant, named before any run: `pe30`.** After everything else, the shown number moves by
n / (n + 30) × (his mean residual − his position's mean residual). A residual is actual points minus the
champion's walk-forward shown number (before this effect), from graded games strictly before the predicted
week: this season at weight 1, last season at 0.7; n is the sum of the weights. Primary cell WR;
secondary cells RB, TE, QB. k = 15, k = 60 and the effect used as a model input were diagnostics only.
The mean (`mean_pts`), the ranges and the neutral-game value don't move.

**Method.** Rolling origin, 2021–26, rows rebuilt from raw data (54,369 rows, identical to the cache).
Each week is predicted only from data before it. Paired comparison on identical rows, SEs clustered by
team-game. The no-change control scores exactly 0 at every position, and a second walk matches the first.
Script `scripts/research_player_effect.py`, results `reports/research_player_effect.json`, pack
`data/training/player_effect.json.gz` (through 2026 Week 11; runtime matches offline to 0.0001 pts).

**Result: gain in error (%, z), pe30 vs today's model**

| Pos | Pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Verdict |
|---|---|---|---|---|---|---|---|---|
| WR | **+0.30 (2.8)** | +0.28 | +0.13 | +0.37 | +0.16 | +0.40 | +0.49 | adopt (small-win path, 6 of 6 seasons) |
| RB | +0.10 (0.8) | +0.09 | +0.09 | +0.25 | −0.07 | −0.04 | +0.30 | not adopted (z under 2) |
| TE | −0.18 (−1.2) | −0.17 | −0.15 | +0.14 | +0.33 | −0.87 | −0.31 | not adopted (worse on 2026) |
| QB | −0.16 (−1.0) | −0.28 | −0.60 | −0.40 | −0.28 | −0.34 | +0.91 | not adopted (2 of 6 seasons) |

The effect is small: WR mean absolute move 0.38 pts, 5th–95th percentile −0.7 to +1.0. Expect about
+0.05% realised (the protocol's realised factor).

**Event subsets (WR).** QB change +1.34% (z 3.2), teammate out +0.68% (z 3.5), returners +0.63% (z 1.6),
new team −0.28% (z −0.7). By projection band it helps low projections (0–5: +1.35%, z 7.7) and costs a
little at 9–12 (−0.74%, z −3.1). Player seasons: the over-performers' late residual falls 6.46 → 5.60 and we
catch up faster; the gap is still mostly unexplained.

**Against Sleeper's matrix.** WR +1.48% → +1.78%; TE +2.54% → +2.37% (one more reason TE stays off);
RB −0.15% → −0.05%; QB +0.11% → −0.05%.

**Leak audit.** 35,287 rows with history; 0 use a residual that is not from an earlier week. Poisoning every
actual from an origin (2026 Week 8, 2023 Week 10) changes no champion or effect value before or at that
origin.

**Verdict.** WR passed, but is OFF (owner, 4 Dec 2026: "Not immediate adoption. Just testing for now";
see the banded test below). When switched on it shows as one factor row, "His own results against our number
so far" (value: weighted games). RB, TE, QB off. K and DEF not tested.

**Dropped.** k = 15 (WR +0.17%, z 1.1; TE −0.55%), k = 60 (WR +0.26%, z 4.0; RB +0.16%, z 2.0: noted, not
chosen after the fact), and the effect as a model input (WR +0.31%, z 3.2, no better than pe30 and it
moves the fit). A new-team reset was not tested; the new-team subset is the one to watch.

## Banded test: pe30 below 8 points only (4 Dec 2026)

An independent review split pe30 after the fact by the champion's projection: 0–5 +1.35% (z 7.7), 9–12
−0.74% (z −3.1), 12–15 −0.29%, 15+ −0.08%. The effect helps low projections and hurts the start/sit range.
Pre-registered before any run (`reports/registry/player_effect_banded.json`, committed first): one primary,
**pe30_lt8**, the pe30 effect on WR rows whose champion projection (before the effect) is under 8.0, rows at
8.0+ unchanged. The cut was informed by the post-hoc table, so this is not an independent confirmation: the
0–5 rows are the same rows the review saw. Diagnostic only: the cut at 6.0. Same rebuilt rows, champion walk,
`effect()` and scorer as pe30 (`research_player_effect.py banded`, results
`reports/research_player_effect_banded.json`). Control exactly 0.

WR, % of MAE (z); rolling origin 2021–26, 11,099 graded rows:

| Variant | Pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 0–5 | 5–8 | 8+ |
|---|---|---|---|---|---|---|---|---|---|---|
| **pe30_lt8** | **+0.47 (6.8)** | +0.41 (3.1) | +0.71 (3.6) | +0.40 (2.6) | +0.33 (2.3) | +0.59 (3.6) | +0.40 (1.9) | +1.35 (7.7) | +0.51 (2.3) | 0 (identical) |
| pe30_lt6 (diagnostic) | +0.39 (6.6) | +0.35 | +0.56 | +0.30 | +0.34 | +0.42 | +0.38 | +1.35 (7.7) | +0.10 (0.7) | 0 |
| pe30 (reference) | +0.30 (2.8) | +0.28 | +0.13 | +0.37 | +0.16 | +0.40 | +0.49 | +1.35 (7.7) | +0.51 (2.3) | −0.36 (−2.3) |

Rows: 0–5 4,506; 5–8 2,351; 8+ 4,242 (8–15 3,461: pe30 −0.44%, z −2.7; pe30_lt8 0). pe30_lt8 moves 6,405 rows.
Event subsets (pe30_lt8): QB change +1.01% (z 3.2), teammate out +0.79% (6.2), returner +0.81% (2.4), new
team −0.25% (−0.7). Player-season view: the late residual falls for over- and under-performers (z 5.4, 6.9).

**Bars.** (a) pooled z 6.84 > 2, a win in 6 of 6 seasons, 2026 +0.40%: passes (small-win path; the 2-SE
path misses only on size, 0.47% < 0.5%). (b) 4,242 rows at 8.0+: max abs difference 0: passes. (c) 8–15
unchanged by construction; 5–8 +0.51% (z 2.3) ≥ −1: passes. Expected realised about +0.07%.

**Status.** Passes every registered bar; **not switched on** (owner: testing only). `PLAYER_EFFECT` is off at
every position. If adopted, the runtime would need the same cut on the shown number before the effect.
