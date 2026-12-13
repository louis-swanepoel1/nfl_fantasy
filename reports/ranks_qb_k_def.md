# Expert ranks at QB, K and DEF (13 Dec 2026)

**Added on the owner's word, without an adoption test.** Owner, 13 Dec 2026: "Include ranks in qb, k, and def". Asked how to test it, he chose "add without a test". So this change was wired, not adopted through the 2-SE or sound path. On 29 Nov the ranks gained nothing at these positions (`reports/research_2026_11_29.md`). RB, WR and TE have read them since PR 81 (`reports/ranks_back_build.md`).

## What was wired, and where

One rule for every position. There is no second copy of it.

- **Inputs** (`scripts/own_model.py`, `FEATURES`): QB, K and DEF each add the full rank set `_ECR`, the same set RB and WR use:
  - weekly rank: log rank, its square, 1/rank, and an unranked flag;
  - rest-of-season rank: the same four;
  - preseason rank: log rank, an unranked flag, and the rank faded by games played.

  The history has all three for every position: `data/training/ecr_hist.json.gz` holds weekly and rest-of-season `QB`, `K` and `DEF` pages from 2020 to 2026, and preseason `QB` and `DEF` from 2020, `K` from 2021. The live file's `qb`, `k` and `dst` pages pack the same way (`ecr_hist.WEEK_PAGES` / `ROS_PAGES`). A K row in 2020 has no preseason rank, so it trains and runs on the rank-free model.
- **Reader:** `own_model.add_ecr` now fills every position in `ECR_POS` (RB, WR, TE, QB, K, DEF). It reads the latest scrape dated strictly before his game's date and records its age (`ecr_wk_age`). A defense is keyed by its nflverse team code, the way the rank history keys DEF (`_ecr_key`: Sleeper's `LAR` is `LA`).
- **Freshness gate:** `RANK_GATED_POS` is now RB, WR, QB, K and DEF. These positions use the same 3-day gate (`rank_fresh`, `RANK_FRESH_DAYS`), so a midweek build serves today's number. TE is still ungated.
- **Fallback:** a row without a usable or fresh scrape runs on the rank-free model (`NEEDS`, `OwnModels.model_for`). A position with no ranked training rows falls back the same way.
- **Refill:** rows cached or packed before this change get only the QB, K and DEF ranks (`ensure_fields` → `add_ecr(..., positions=("QB","K","DEF"))`). RB, WR and TE rows are not touched. `own_model_eval.augmented_rows` does the same on its cached rows.

**Where the served number is produced.** The board's QB, K and DEF number this week is `own_model.OwnModels.predict`, run in `matrix.py`'s live pass and shown as `own_pts`. Next week's number is the same model on next week's game (`ctx.next_values`). The ranks enter that ridge fit directly. The component models are inputs to it, not served numbers:
- `qb_proj` → `qb_own`;
- `kdef.py` → `model`.

Later weeks scale from these values:
- QB: `model.qb_ros` scales from the next-week value.
- K/DEF: `waivers.kdef_ros_live` multiplies the kdef weeks by `k = matrix.scale(...)` from this week's or next week's row, and serves next week directly.

So the ranks reach every QB, K and DEF number on the page through those two rows. `qb_proj` and `kdef` themselves are unchanged.

## The Blend is untouched

- `FIELDS_VERSION` stays 15.
- RB, WR and TE rows and `FEATURES` are unchanged.
- `blend_model.champion_version` hashes only the blended position's own `FEATURES`, and QB, K and DEF are never blended (`data/blend_switch.json`).

The Blend's exports stay valid.

## On the page

Ranks are not shown anywhere on the page. The chips show only `model.ADJ_GROUPS`, which has no rank factor in it. The smoke test's existing bans still apply. The factor tables in `board.json` carry the new rows as they do at RB, WR and TE. That part is being handled separately (rank values in factor tables).

## Tests

`tests/test_ranks_qb_k_def.py` is on the offline list. It checks:
- the inputs and the gate;
- that fresh ranks move the number;
- that a stale scrape (age 0, 4, 5, 7, 10 or none) serves the rank-free number exactly, even with poisoned ranks;
- that a row with no ranks, or with one input missing, runs rank-free;
- that the model falls back when no ranked training rows exist;
- that a game-day scrape is never read, and the scrape's age;
- the DEF team-code key;
- the `positions` filter;
- that `ensure_fields` refills QB, K and DEF without touching RB rows;
- that no rank appears in the page chips.

`tests/test_own_model.py` was updated so that QB, K and DEF read the ranks, and its synthetic rows now carry ranks at every position. Gate: `scripts/dev/gate.py --no-numpy` passed, 2,804 tests OK.

## Record only, not a gate: the baseline for the 4-week check

Setup:
- `own_model_eval.walk`, rolling origin 2021–26, with gated ranks against the rank-free model on identical graded rows.
- Paired SEs clustered by team-game, seasons pooled with equal weights.
- The no-change control scores exactly 0.
- Rows with a scrape: 99.8% at each position. Served on ranks, meaning fresh within 3 days in the history's dating: QB 86%, K 74%, DEF 86%.

| Pos | Pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| QB | −0.22% (z −0.64) | −0.34 (−0.4) | −1.18 (−0.9) | +0.19 (+0.2) | −0.46 (−0.8) | +0.04 (+0.1) | +0.39 (+0.5) |
| K | −0.93% (z −3.66) | −2.84 (−2.8) | −0.68 (−1.0) | −0.45 (−0.9) | −0.58 (−0.9) | −0.67 (−1.6) | −0.39 (−1.0) |
| DEF | −0.26% (z −1.23) | +0.78 (+1.2) | −0.50 (−1.2) | −0.15 (−0.4) | −0.50 (−0.8) | −0.13 (−0.2) | −1.15 (−2.9) |
| All three | −0.38% (z −1.99) | −0.52 | −0.87 | −0.04 | −0.50 | −0.15 | −0.20 |

Each cell is % of MAE (+ means the ranks are better), with z in brackets. Mean absolute error, rank-free → ranked: QB 7.897 → 7.915, K 3.700 → 3.734, DEF 4.913 → 4.926.

How this reads against the adoption rules, for the record:
- **K** is worse in every season. It would fail the sound path (pooled z −3.7).
- **DEF** would fail it too (2026 z −2.9).
- **QB** is level (z −0.6).

This matches 29 Nov: the ranks add nothing at these positions, and at K they cost accuracy. The numbers are the baseline for the 4-week check of the graded ledger. The script was a one-off run in the scratchpad, not repo tooling. It called `own_model_eval.augmented_rows`, `walk` and `by_pos_season`, with the rank-free names as the control.
