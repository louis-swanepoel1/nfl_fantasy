# Mix re-walk T1: WR share window 12 against 4, and the mix rows rebuild (worker note, 25 Dec 2026)

Research only. Nothing live changed, no switch touched. Registry: `reports/registry/mix_rewalk.jsonl`
(registered in commit 559da1ba before any score). Tool: `scripts/dev/mixrewalk/share_window.py`.

## 1. WR share window, Base model (idea `wr_share_window_12_base`, primary `base_12_vs_4`)

A = WR reads the last 4 team games (the entry removed); B = 12 games, as main serves. Base model re-walked today on
this branch, each week fitted on earlier weeks, 11,227 graded WR rows 2021-26 (11,038 moved). Control (A vs A)
exactly 0.

| | A (4 games) | B (12 games) | B − A |
|---|---|---|---|
| Miss size (MAE, seasons equal) | 4.7150 | 4.7149 | +0.0002 pts better (+0.004%), z +0.62 |
| Pick-right, close pairs (84,263) | 52.89% | 52.96% | +0.07 points; 1,123 pairs re-ordered, 593 right at 12 against 530 at 4 |
| Pick-right, close pairs with a teammate-out row (41,987) | 53.22% | 53.29% | +0.07 points |

By season (z, + = 12 games better; 2026 is one season among six, Weeks 2-12):

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | pooled |
|---|---|---|---|---|---|---|---|
| All WR rows, z | +0.56 | −0.13 | +0.02 | +1.37 | +1.16 | −1.42 | +0.62 |
| rows | 2,063 | 1,942 | 1,999 | 1,917 | 1,969 | 1,337 | 11,227 |

No season is below z −2 on all rows; 5 of 6 won or tied.

**Teammate-out rows (the targeted rows; diagnostic `base_12_vs_4_mate_out_by_season`):**

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | pooled |
|---|---|---|---|---|---|---|---|
| z | −0.11 | −1.18 | −0.41 | +0.11 | +0.75 | −2.89 | −1.54 |
| miss size change, pts (+ = 12 better) | −0.0002 | −0.0018 | −0.0004 | +0.0001 | +0.0012 | −0.0040 | −0.0008 |
| rows | 713 | 607 | 565 | 483 | 590 | 305 | 3,263 |
| pick-right 4 → 12, close pairs with such a row | 53.32 → 53.62% | 53.24 → 53.20% | 53.46 → 53.68% | 53.23 → 52.92% | 52.55 → 52.70% | 53.71 → 53.64% | 53.22 → 53.29% |

- The −1.54 is not all six seasons: four are below zero (2021, 2022, 2023, 2026), two above. 2026 carries most of
  it (z −2.89 on 305 rows) with 2022 second (−1.18); without 2026 the other five pool to about z −0.4.
- Every move is tiny: the largest season is 0.004 points of miss size (0.09%).
- Pick-right on those same rows does not agree with the miss size: it is level to slightly better at 12 overall
  (+0.07 points) and mixed by season (better in 3, worse in 3).

**Verdict (`protocol.verdict`, season rule of 24 Dec): FAILS, no path.** Reason recorded: "worse on the rows it
targets (z −1.54, n 3263)". 2-SE and small-win are closed (pooled z +0.62); the sound path needs targeted z ≥ −1.
No season blocks on all rows. The verdict recomputed from the saved per-season numbers equals the recorded one
(`share_window.py check`).

**Against the 25 Dec reading:** identical. The two walks made today equal this morning's saved walks on every row
(`live_A_PART_N_WR.npy`, `live_B_WR.npy`, largest difference 0.0), and every number in
`reports/season_rescore_gaps.md` row "PART_N WR 12" is reproduced. New here: the teammate-out rows by season and
pick-right on the pairs with a teammate-out row.

Inputs the window moves at WR: `om_tsh_c`, `om_xpts_cq`, `om_xpts_imp_cq`, `om_xtgt_cq` (15 fields in all).

## 2. WR share window, the served number (idea `wr_share_window_12_served`, primary `served_12_vs_4`)

**Not scored: needs a Blend store rebuild at PART_N 4.** Recorded as such in the registry, not half-scored.
- The 12 side exists (the served walk-forward series, `scripts/dev/rescoregaps/trig.py` frame()).
- The 4 side does not: no WR matrix or WR walk-forward file was ever made with WR reading 4 while the other R4
  values stay on (the 23 Dec arms were all-off or all-on).
- It could not be made in scratch within this job: this worktree's cache has no feature store and no walk-forward
  files, the system Python has no LightGBM, and the one training venv and the CPUs were in use by another job's
  store rebuild.
- What it needs, all in a scratch arm (as `scripts/dev/splitr4/arm.sh`): a code copy with `R4_VALUES['PART_N']`
  holding no WR; a cache copy with the raw sources and the feature store; the store's player and legacy groups,
  labels, the champion walk and the WR matrix rebuilt (`arm.sh store`); the WR walk-forward file refitted week by
  week from 2021 Week 2 (`arm.sh wf <arm> WR`, 98 weekly refits, the published file's frozen grid choices); then
  both files through trig.py's served frame and `common.per_season`. Time not measured here: a cold feature store
  is 16 minutes (`reports/share_split_r4_rebuild.md`); the walk-forward refit is the long step. Plan on an hour or
  more on one CPU, alone on the training venv. Nothing would be written to a shared `.cache/blend` or blend-train.

So the Base reading above is the only evidence on this window today. Removing the entry is a Blend input change
(FIELDS_VERSION bump and blend-train rebuild, the owner's word), which is also the rebuild that would let the
served number be scored.

## 3. The mix rows rebuild (for the next worker)

- **Finished.** `scripts/research_teammate_doubt.py rows` ran as two detached processes (PIDs 7046 for 2020-2023
  and 7047 for 2024-2026; both exited cleanly, no errors).
- **107 of 107 week files**, 546 flips: 2020-25 Weeks 2-17 (16 each), 2026 Weeks 2-12 (`calibrate.proto_weeks`).
  About 5 seconds a week, 8 minutes of work in all, 54 MB.
- Where: `/tmp/claude-0/s/411218860976/scratchpad/mixrewalk/rows/rows_<season>_<week>.json.gz`; logs `rows_a.log`,
  `rows_b.log`, `rows_pids.txt`, `rows_eta.txt` beside it.
- To read them or resume: `TD_SCRATCH=/tmp/claude-0/s/411218860976/scratchpad/mixrewalk/rows` (existing files are
  skipped). Never run `check` without `TD_OUT` and `TD_REG` pointing at scratch.
- Shared cache: nothing written under `.cache/blend` (newest file times equal before and after) and no
  `.cache/research_teammate_doubt` made. The run did refresh a few top-level derived caches there, as any build
  does (`team_state_2026_*.json`, `pbp_agg_2026.json`).

## Files
- `scripts/dev/mixrewalk/share_window.py` (walk, score, check; writes only scratch and the registry lines)
- `reports/registry/mix_rewalk.jsonl`: three result lines (Base primary, its diagnostic, the served primary as
  not scored)
- Scratch: `/tmp/claude-0/s/411218860976/scratchpad/mixrewalk/r4/` (the two walks, `share_window_result.json`)
