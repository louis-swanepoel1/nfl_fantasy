# I2: the route-share jump at WR and TE (working note, 25 Dec 2026)

Research only. Nothing live changed and no switch was touched. Numbers: `reports/research_est_routes_i2.json`.
Registry: `reports/registry/est_routes.jsonl`, idea `route_share_jump`, primary `om_b_rte_jump_add` (registered at
commit 04e0c8e0, before any score). Estimator: E1_game_adjusted, frozen by I1 (`reports/registry/est_routes_pick.json`).

**Scored in own_model** (`scripts/own_model.py`, the Blend's member and the fallback), with
`own_model_exp.Runner.run`: `OM.FEATURES[pos] + [om_b_rte_jump]` at WR and TE, nothing else changed. Rolling origin
2021-26, identical graded rows, paired SE clustered by team-game, seasons pooled equally. The re-walked control
scores exactly 0 (largest difference on any WR/TE row 0.0). "+" means the candidate is better.

## 1. The answer

- **Miss size:** WR +0.0025 points a row (+0.05% of the error, z 0.93). TE +0.0049 (+0.13%, z 2.08).
- **Pick-right on close pairs** (same position and week, control numbers within 1 point): WR 52.91% to 53.33%
  (+0.43 points of rate, SE 0.24, z 1.76). TE 53.75% to 54.12% (+0.37, SE 0.24, z 1.54).
- **`protocol.verdict`:** WR passes on the **sound** path. TE passes on the **small-win** path.
- **The route estimate is not what helps.** The plain snap-share jump, added the same way, does as well or better on
  miss size (WR +0.08% z 1.25; TE +0.13% z 2.24). The two columns correlate 0.97 (WR) and 0.96 (TE). With both in,
  TE gets worse (+0.09%, 2021 z -2.37).
- **The WR pass is thin.** 2025 sits at z -1.98 against a block at -2.

## 2. Primary: `om_b_rte_jump_add`

| Pos | Rows | MAE control | MAE candidate | Gain (pts) | Gain % | SE | z | Seasons won or tied |
|---|---|---|---|---|---|---|---|---|
| WR | 11,227 | 4.7148 | 4.7123 | +0.0025 | +0.05% | 0.0027 | 0.93 | 5 of 6 |
| TE | 5,106 | 3.7109 | 3.7060 | +0.0049 | +0.13% | 0.0024 | 2.08 | 6 of 6 |

By season (gain % of error, z):

| Pos | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| WR | +0.04%, 0.22 | +0.32%, 2.03 | +0.10%, 0.70 | 0.00%, 0.00 | -0.22%, -1.98 | +0.07%, 0.77 |
| TE | -0.07%, -0.80 | +0.21%, 1.14 | +0.16%, 1.12 | +0.35%, 2.24 | +0.05%, 0.29 | +0.10%, 0.63 |

Pick-right (`pairwise.hit_rate`; SE by bootstrap over weeks, 2,000 draws):

| Pos | Close pairs | Control | Candidate | Difference | SE | z | All pairs: control to candidate (z) |
|---|---|---|---|---|---|---|---|
| WR | 84,179 | 52.91% | 53.33% | +0.43 | 0.24 | 1.76 | 71.95% to 72.00% (1.66) |
| TE | 24,003 | 53.75% | 54.12% | +0.37 | 0.24 | 1.54 | 71.70% to 71.76% (1.54) |

Close-pair difference by season (points of rate): WR +0.68, +1.76, +0.44, +0.08, -0.25, -0.29. TE +0.37, +0.64, +0.39,
+0.47, -0.52, +1.11.

Targeted rows (|jump| >= 0.10; 41% of WR rows, 39% of TE rows):

| Pos | Rows | Gain % | z |
|---|---|---|---|
| WR | 4,629 | +0.13% | 1.02 |
| TE | 1,983 | +0.37% | 2.48 |

Verdict (`protocol.verdict` with `season_check`, registry entry given):

| Pos | adopt | Path | Watch | Expected realised | Why the stricter paths failed |
|---|---|---|---|---|---|
| WR | True | sound | no | +0.008% of the error | pooled z 0.93 is under 2 SE; under 0.5% |
| TE | True | small win | no | +0.019% of the error | under 0.5% of the error |

No season blocks at either position (all z >= -2). The verdict is the rule's output; nothing is adopted here.

## 3. Diagnostics (never adoptable)

| Variant | Pos | Rows | Gain % | z | Seasons won or tied | Targeted % (z) | Close pairs: difference (SE) |
|---|---|---|---|---|---|---|---|
| snap_jump_add | WR | 11,227 | +0.08% | 1.25 | 5 of 6 | +0.15% (1.10) | +0.47 (0.26) |
| snap_jump_add | TE | 5,106 | +0.13% | 2.24 | 6 of 6 | +0.35% (2.62) | +0.25 (0.23) |
| rte_and_snap_jump_add | WR | 11,227 | +0.06% | 0.95 | 5 of 6 | +0.14% (0.99) | +0.46 (0.26) |
| rte_and_snap_jump_add | TE | 5,106 | +0.09% | 1.41 | 5 of 6 | +0.34% (2.26) | +0.25 (0.26) |
| real_route_jump_add (2021-25) | WR | 9,890 | +0.12% | 1.57 | 4 of 5 | +0.31% (1.77) | +0.74 (0.26) |
| real_route_jump_add (2021-25) | TE | 4,494 | +0.12% | 1.97 | 5 of 5 | +0.34% (2.34) | +0.27 (0.25) |
| rte_jump_add_rb | RB | 6,887 | -0.06% | -1.76 | 3 of 6 | -0.07% (-1.22) | +0.10 (0.14) |
| served_layer | WR | 13,048 | +0.07% | 1.14 | 5 of 6 | +0.15% (1.08) | not computed |
| served_layer | TE | 7,801 | +0.14% | 2.70 | 5 of 6 | +0.30% (2.35) | not computed |

- **snap_jump_add:** the snap twin matches the route estimate. At WR and TE the estimate adds nothing over snaps, the
  limit stated at registration.
- **real_route_jump_add:** the ceiling with real participation is about +0.12% at both positions. At WR, 2025 is
  z -2.06 (clearly worse) and real routes lift close-pair pick-right by +0.74 (z 2.78), the one clear result here.
- **rte_jump_add_rb:** worse at RB beside `om_b_snap_jump`.
- **served_layer:** on the served Blend number the layer gives the same size of gain as in own_model, so the Blend
  does not already carry it. By season (gain %, z): WR -0.11% (-0.54), +0.36% (2.43), +0.22% (1.88), +0.19% (1.41),
  -0.22% (-2.08), -0.04% (-0.36); TE -0.12% (-2.36), +0.13% (1.31), +0.32% (2.76), +0.41% (3.13), +0.20% (1.30),
  -0.10% (-0.63). Two seasons are clearly worse (WR 2025, TE 2021) and 2026 is slightly negative at both. The fitted
  b falls over time (WR 1.73 at the end of 2021 to 0.98 in 2026).

Slices of the primary's predictions (`Runner.slice`, seasons pooled equally):

| Slice | WR rows | WR % (z) | TE rows | TE % (z) |
|---|---|---|---|---|
| slice_teammate_out | 3,263 | +0.14% (1.11) | 1,509 | +0.21% (1.63) |
| slice_depth_change | 2,627 | -0.12% (-0.80) | 779 | +0.04% (0.21) |
| slice_jump_up (>= +0.10) | 2,527 | -0.18% (-1.08) | 1,077 | +0.29% (1.41) |
| slice_jump_down (<= -0.10) | 2,102 | +0.56% (2.63) | 906 | +0.50% (2.24) |

The gain is in the drops. A one-game drop in route share is read well; a one-game rise at WR is not (2025 z -1.94).

## 4. The column

- `om_b_rte_jump` (`scripts/dev/estroutes/jump.py`): estimated route share in his last game minus the mean of the
  (up to) three before, this season and last, from `History.before` (published games strictly before the row's week).
  A game the estimate does not hold is skipped among the three; none in the last game, or none before, gives 0; a
  return row (om_back == 1) is 0.
- **Mirror check:** the same function on own_model's snap shares reproduces the rows' `om_b_snap_jump` exactly
  (largest difference 0.0 at WR, TE and RB).
- Coverage (graded rows with a non-zero value): WR 85.1% (82.7, 84.4, 85.8, 87.3, 85.0, 86.3 for 2021 to 2026);
  TE 83.4% (82.7, 80.3, 83.0, 85.0, 84.0, 87.1).
- Correlation with the plain snap-share jump: WR 0.967, TE 0.960, RB 0.910. With the real-participation jump
  (2021-25): WR 0.928, TE 0.874, RB 0.932.

## 5. Event subsets and the player-season view (`own_views`, primary against control)

| Event | WR rows | WR % (z) | TE rows | TE % (z) |
|---|---|---|---|---|
| qb_change | 1,033 | +0.47% (1.89) | 394 | -0.70% (-2.65) |
| teammate_out | 3,263 | +0.12% (0.93) | 1,509 | +0.18% (1.41) |
| returner | 1,196 | -0.09% (-0.62) | 733 | -0.17% (-1.38) |
| new_team | 637 | +0.16% (0.39) | 234 | -0.50% (-0.90) |

TE rows with a QB change are clearly worse (z -2.65, 394 rows). Returner rows carry a 0 in the column, so their small
losses come from the refit, not the input.

Player-season view (top and bottom 10% of season residuals; late-season absolute residual, + = candidate closer):
WR over-performers +0.007 (z 0.56), under-performers +0.043 (z 3.37); TE -0.003 (z -0.22) and -0.005 (z -0.29).
Games until the residual halves are unchanged (WR 5, TE 6 and 4.5).

## 6. What an adoption would need (none of it done here)

- **As an own_model input:** it changes inputs, so a full check (rows rebuilt from raw, every view, a live replay) and
  a live 2026 estimate path that respects late snap counts (`History.snap_published`), with an offline test.
- **As a Blend input:** a `FIELDS_VERSION` bump, a training rebuild on `blend-train` and the owner's OK.
- **The cheaper twin:** `om_b_snap_jump` already exists at every position and scores the same at WR and TE. It needs
  its own registration before it could be adopted there; here it is a diagnostic only.

## 7. Choices and limits

- `slice_depth_change`: the top two rungs at his position on his team differ between the week of his last game (same
  season and team) and this week. 2020-25 use nflverse's weekly chart, taken as known before that week's game. 2026
  uses the latest dated snapshot before the game's day. Rows a season vary (WR 775 in 2021, 202 in 2025, 141 in 2026),
  so the two layouts are not strictly comparable.
- `served_layer`: the served number is rebuilt as `scripts/dev/mccgap/gap.py` does (origin/blend-train walk-forward
  file read with `git show`, base series E4 at WR and E6 at TE, the rank recipe where it differs, walk-forward median
  shift, the lean as `scripts/dev/trigrec/score.py`). It was not checked against a published board. b is 0 until 300
  earlier rows have a non-zero jump (stated, not tuned). Pick-right was not computed for it.
- `real_route_jump_add` reads the real routes I1's aggregates hold (`route_share.season_games`), 2021-25 only.
- 2026 route estimates cannot be validated (no participation published).
- Pick-right SEs resample weeks, not team-games.
- No board build, no test suite and no numpy-hidden run: no runtime file changed.

## 8. Files

- `scripts/dev/estroutes/jump.py` (the column, the depth-chart slice; standard library)
- `scripts/dev/estroutes/score.py` (`prep`, `walk`, `served`, `report`; numpy)
- `reports/research_est_routes_i2.json`, `reports/registry/est_routes.jsonl` (10 result lines added)
- `.cache/estroutes/i2/` (cached walks and columns, not in git), `.cache/estroutes/score.log`
