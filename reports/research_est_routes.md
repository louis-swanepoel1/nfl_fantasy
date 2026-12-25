# Estimated routes and the route-share jump (I1, I2), with the I3 and I5 call (25 Dec 2026)

Research only. Nothing live changed, no switch was touched, nothing is adopted here.
Branch `claude/est-routes`. Working notes: `reports/research_est_routes_i1.md`, `reports/research_est_routes_i2.md`.
Numbers: `reports/registry/est_routes.jsonl` (the pre-registration and every result) and
`reports/research_est_routes_i2.json`. "+" always means the candidate is better.

**The short version.**
- **I1.** Routes per game can be estimated well from what a live build has: r 0.987 at WR, 0.977 at TE, 0.987 at RB
  (2021-25, walk-forward). But at WR, snap share alone is already at 0.984.
- **I2.** The route-share jump, added to own_model, cuts the miss by 0.0025 points a row at WR (+0.05%, z 0.93) and
  0.0049 at TE (+0.13%, z 2.08). Close-pair pick-right rises 0.43 points of rate at WR (z 1.76) and 0.37 at TE (z 1.54).
  `protocol.verdict`: WR passes on the sound path, TE on the small-win path.
- **The catch.** The plain snap-share jump scores the same or better. The route estimate adds nothing over snaps at
  WR and TE. The WR pass is thin: 2025 is z -1.98 against a block at -2.
- **I3: no. I5: no.** Both rest on the estimate being more than a rescaled snap share at WR and TE. It is not (part 6).

**Checks made for this report (all pass; no code was changed).**

| Check | Result |
|---|---|
| Registry: one primary for `route_share_jump` | Yes: `om_b_rte_jump_add`. Idea `est_routes` has no primary (accuracy only). |
| Registered before any result | Yes. All 12 registrations at 04:11:57 SAST, 25 Dec (commit 04e0c8e0). First result 04:17:11 SAST (I1), I2 results from 04:32:01 SAST. |
| Every registered variant has a result | Yes: 12 registered, 12 results, none twice. No variant "not run". |
| Any variant run without registration | None. The five walked variants and four slices in the i2 json, plus `served_layer`, are all registered. |
| `protocol.verdict` recomputed from the i2 json's per-season numbers | Matches the note: WR adopt True, sound, watch no, 5 of 6 (4 needed), no season blocks, expected realised 0.00008. TE adopt True, small win, watch no, 6 of 6, no blocks, 0.00019. Same with and without the registry entry (rule `season-equal-r2-2026-12-24`). |
| `tests/test_est_routes.py` | 12 pass; 12 pass with numpy hidden. |
| Project review (25 Dec) | `protocol.verdict` run again from the i2 json for the primary: same result at both positions. Registry: 12 registrations, 12 results, one primary. `tests/test_est_routes.py` and `tests/test_protocol.py` pass with numpy hidden. The branch adds only research files (`scripts/dev/estroutes/`, `reports/`, one test); no live script or switch reads them, and no switch was created. |
| Point-in-time, 5 random WR/TE player-weeks (2021-25) | Estimate: rebuilt with the participation of season S and later removed, each equals the packed value exactly (33.06, 13.24, 5.09, 11.93, 22.91 routes); the history used stops at S-1. Jump: the games read are all before the row's week (at most four, this season and last); overwriting the row's week and every later one leaves the jump unchanged. |

One thing to know when tracing numbers: the E0 and E1 figures in part 1 are in the registry's result lines. The
snap-share baseline, the regulars-only rows and the "caught with the right sign" rates are only in the I1 note and
in `.cache/estroutes/validate.json`, which is not in git.

## 1. I1: how good is the estimate?

"Routes" are `scripts/route_share.py`'s: plays he is on the field for with a dropback, pass blocking included.
Walk-forward: fitted on seasons before S, scored on S. All three estimators are scored on identical player-games.

**Pooled, 2021-25**

| Position | Estimator | n | r routes | MAE routes | r share | MAE share |
|---|---|---|---|---|---|---|
| WR | Snap share (baseline) | 13,316 | 0.984 | 2.13 | 0.977 | 0.0606 |
| WR | E0 trait x snaps | 13,316 | 0.985 | 1.85 | 0.979 | 0.0505 |
| WR | E1 game adjusted | 13,316 | 0.987 | 1.68 | 0.982 | 0.0475 |
| TE | Snap share (baseline) | 8,152 | 0.964 | 2.77 | 0.952 | 0.0780 |
| TE | E0 trait x snaps | 8,152 | 0.974 | 2.14 | 0.966 | 0.0599 |
| TE | E1 game adjusted | 8,152 | 0.977 | 1.96 | 0.970 | 0.0553 |
| RB | Snap share (baseline) | 7,342 | 0.963 | 2.14 | 0.951 | 0.0601 |
| RB | E0 trait x snaps | 7,342 | 0.968 | 1.96 | 0.958 | 0.0550 |
| RB | E1 game adjusted | 7,342 | 0.987 | 1.25 | 0.982 | 0.0354 |
| WR+TE | Snap share (baseline) | 21,468 | 0.976 | 2.37 | 0.967 | 0.0672 |
| WR+TE | E0 trait x snaps | 21,468 | 0.982 | 1.96 | 0.976 | 0.0540 |
| WR+TE | E1 game adjusted | 21,468 | 0.985 | 1.79 | 0.979 | 0.0505 |

**By season (r routes / MAE routes / MAE share)**

| Position | Estimator | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|
| WR | Snap share | 0.985 / 2.15 / 0.0600 | 0.986 / 2.06 / 0.0593 | 0.984 / 2.13 / 0.0589 | 0.985 / 2.07 / 0.0597 | 0.978 / 2.25 / 0.0654 |
| WR | E0 | 0.986 / 1.80 / 0.0489 | 0.987 / 1.80 / 0.0491 | 0.985 / 1.88 / 0.0497 | 0.986 / 1.82 / 0.0500 | 0.980 / 1.95 / 0.0547 |
| WR | E1 | 0.988 / 1.66 / 0.0462 | 0.989 / 1.62 / 0.0462 | 0.987 / 1.72 / 0.0474 | 0.988 / 1.63 / 0.0467 | 0.982 / 1.77 / 0.0512 |
| TE | Snap share | 0.968 / 2.72 / 0.0748 | 0.962 / 2.72 / 0.0776 | 0.966 / 2.73 / 0.0748 | 0.961 / 2.85 / 0.0807 | 0.962 / 2.83 / 0.0820 |
| TE | E0 | 0.977 / 2.13 / 0.0587 | 0.974 / 2.10 / 0.0599 | 0.973 / 2.17 / 0.0592 | 0.974 / 2.13 / 0.0602 | 0.973 / 2.16 / 0.0615 |
| TE | E1 | 0.980 / 1.93 / 0.0532 | 0.976 / 1.99 / 0.0575 | 0.977 / 1.97 / 0.0539 | 0.977 / 1.96 / 0.0557 | 0.977 / 1.95 / 0.0560 |
| RB | Snap share | 0.961 / 2.20 / 0.0609 | 0.963 / 2.08 / 0.0592 | 0.961 / 2.24 / 0.0610 | 0.965 / 2.07 / 0.0581 | 0.964 / 2.11 / 0.0613 |
| RB | E0 | 0.966 / 2.03 / 0.0562 | 0.968 / 1.94 / 0.0552 | 0.966 / 2.06 / 0.0561 | 0.972 / 1.84 / 0.0515 | 0.968 / 1.94 / 0.0560 |
| RB | E1 | 0.986 / 1.29 / 0.0360 | 0.986 / 1.24 / 0.0355 | 0.987 / 1.30 / 0.0355 | 0.989 / 1.18 / 0.0339 | 0.988 / 1.24 / 0.0360 |

2025 is the weakest WR season for every estimator, the baseline included.

**Players with no earlier-season participation (rookies and others on the role prior only), pooled**

| Position | n | Snap share: r routes / MAE share | E0 | E1 |
|---|---|---|---|---|
| WR | 2,369 | 0.983 / 0.0582 | 0.985 / 0.0502 | 0.986 / 0.0481 |
| TE | 1,286 | 0.969 / 0.0697 | 0.973 / 0.0572 | 0.976 / 0.0534 |
| RB | 1,373 | 0.964 / 0.0553 | 0.964 / 0.0552 | 0.986 / 0.0334 |

No worse than players with history (E1 share MAE with history: WR 0.0474, TE 0.0556, RB 0.0358). The player trait
adds little; the role prior and the game's own facts carry it.

**Regulars only (15+ snaps), E1 r routes:** WR 0.976, TE 0.968, RB 0.978 (snap share: 0.971, 0.949, 0.933).

**The jump (last game minus the mean of up to three before), estimated against real, pooled**

| Position | n | Snap share: r / MAE | E0: r / MAE | E1: r / MAE |
|---|---|---|---|---|
| WR | 13,003 | 0.940 / 0.0542 | 0.942 / 0.0537 | 0.948 / 0.0506 |
| TE | 7,990 | 0.902 / 0.0576 | 0.902 / 0.0562 | 0.906 / 0.0555 |
| RB | 7,153 | 0.922 / 0.0521 | 0.919 / 0.0529 | 0.957 / 0.0381 |
| WR+TE | 20,993 | 0.929 / 0.0555 | 0.930 / 0.0547 | 0.936 / 0.0524 |

A real step of 0.10 or more is caught with the right sign 79.2% of the time by E1 at WR+TE, against 79.1% by the
plain snap-share jump.

**Reading it.**
- **Did WR reach r >= 0.95?** Yes, 0.987 (0.982 to 0.989 by season). Snap share alone also clears it at 0.984, so the
  target was not a hard one.
- **TE** landed at 0.977 and **RB** at 0.987, both over 0.95. RB is where the estimate beats snaps most (0.987 against
  0.963; the jump 0.957 against 0.922), because targets and carries tell a pass snap from a run snap.
- **At WR and TE the estimate is close to a rescaled snap share.** The level is better (share MAE 0.0475 against
  0.0606 at WR, 0.0553 against 0.0780 at TE), mostly by removing snap share's bias (-0.030 at WR, +0.030 at TE). The
  ordering of players and the week-to-week change barely move (r share 0.982 against 0.977 at WR; the jump above).
- **The pick: E1_game_adjusted.** Rule, registered before any score: the lower pooled walk-forward MAE of route share
  over WR+TE player-games 2021-25, ties to E0. E1 0.0505, E0 0.0540, n 21,468. E1 leads at every position in every
  season. Frozen in `reports/registry/est_routes_pick.json` before any I2 score. I1 carries no adoption verdict.

## 2. I2: the route-share jump at WR and TE

**Scored in own_model** (`scripts/own_model.py`, the Blend's member and the fallback) with
`own_model_exp.Runner.run`: `OM.FEATURES[pos] + [om_b_rte_jump]`, nothing else changed. Rolling origin 2021-26,
identical graded rows, paired SE clustered by team-game, seasons pooled equally. The re-walked control scores
exactly 0 (largest row difference 0.0).

**Miss size and pick-right, pooled over six seasons**

| Pos | Rows | MAE control | MAE with the jump | Gain (pts) | Gain % | SE | z | Close pairs | Pick-right control | With the jump | Difference (SE, z) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| WR | 11,227 | 4.7148 | 4.7123 | +0.0025 | +0.05% | 0.0027 | 0.93 | 84,179 | 52.91% | 53.33% | +0.43 (0.24, 1.76) |
| TE | 5,106 | 3.7109 | 3.7060 | +0.0049 | +0.13% | 0.0024 | 2.08 | 24,003 | 53.75% | 54.12% | +0.37 (0.24, 1.54) |

Close pairs: same position and week, control numbers within 1 point. All pairs: WR 71.95% to 72.00% (z 1.66), TE
71.70% to 71.76% (z 1.54).

**Each season (2026 is one season among six)**

| Pos | Measure | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| WR | Rows | 2,063 | 1,942 | 1,999 | 1,917 | 1,969 | 1,337 |
| WR | Gain (pts) | +0.0018 | +0.0153 | +0.0047 | 0.0000 | -0.0099 | +0.0034 |
| WR | Gain %, z | +0.04%, 0.22 | +0.32%, 2.03 | +0.10%, 0.70 | 0.00%, 0.00 | -0.22%, -1.98 | +0.07%, 0.77 |
| WR | Close-pair difference | +0.68 | +1.76 | +0.44 | +0.08 | -0.25 | -0.29 |
| TE | Rows | 915 | 942 | 867 | 860 | 910 | 612 |
| TE | Gain (pts) | -0.0025 | +0.0074 | +0.0057 | +0.0129 | +0.0020 | +0.0039 |
| TE | Gain %, z | -0.07%, -0.80 | +0.21%, 1.14 | +0.16%, 1.12 | +0.35%, 2.24 | +0.05%, 0.29 | +0.10%, 0.63 |
| TE | Close-pair difference | +0.37 | +0.64 | +0.39 | +0.47 | -0.52 | +1.11 |

**Targeted rows (|jump| >= 0.10; 41% of WR rows, 39% of TE rows)**

| Pos | Rows | Gain (pts) | Gain % | z |
|---|---|---|---|---|
| WR | 4,629 | +0.0061 | +0.13% | 1.02 |
| TE | 1,983 | +0.0142 | +0.37% | 2.48 |

**Verdict (`protocol.verdict` with `protocol.season_check`; recomputed for this report)**

| Pos | adopt | Path | Seasons won or tied | Season check | Watch | Expected realised | Why the stricter paths failed |
|---|---|---|---|---|---|---|---|
| WR | True | sound | 5 of 6 (4 needed; the sound path has no count) | no season below z -2 (lowest: 2025, -1.98) | no | +0.008% of the error (x 0.16) | pooled z 0.93 is under 2 SE; under 0.5% |
| TE | True | small win | 6 of 6 (4 needed) | no season below z -2 (lowest: 2021, -0.80) | no | +0.019% of the error (x 0.15) | under 0.5% of the error |

The verdict is the rule's output. Three cautions belong beside it:
- **The route estimate is not what helps.** The plain snap-share jump, added the same way, scores WR +0.08% (z 1.25)
  and TE +0.13% (z 2.24). The two columns correlate 0.967 at WR and 0.960 at TE.
- **The WR pass is thin.** 2025 is z -1.98; the block is at -2. With real participation the same season is -2.06.
- **The expected realised gain is tiny:** about 0.0004 points a row at WR and 0.0007 at TE.

**What `served_layer` says about the Blend.** It adds b x jump to the served Blend number, b fitted by least absolute
error on earlier weeks only. WR +0.07% (z 1.14, n 13,048), TE +0.14% (z 2.70, n 7,801): the same size as in own_model.
So the Blend does not already carry the signal. It is also not clean there: WR 2025 z -2.08, TE 2021 z -2.36, and 2026
is slightly negative at both (WR -0.04%, TE -0.10%). The fitted b falls over time at WR (1.73 at the end of 2021 to
0.98 in 2026).

## 3. Every variant

All nine diagnostics were run and recorded. None is adoptable (registered `primary: false`).

| Variant | Pos | Rows | Gain % | z | Seasons won or tied | Lowest season (z) | Targeted % (z) | Close pairs: difference (SE) |
|---|---|---|---|---|---|---|---|---|
| **om_b_rte_jump_add (primary)** | WR | 11,227 | +0.05% | 0.93 | 5 of 6 | 2025 (-1.98) | +0.13% (1.02) | +0.43 (0.24) |
| **om_b_rte_jump_add (primary)** | TE | 5,106 | +0.13% | 2.08 | 6 of 6 | 2021 (-0.80) | +0.37% (2.48) | +0.37 (0.24) |
| snap_jump_add | WR | 11,227 | +0.08% | 1.25 | 5 of 6 | 2025 (-1.89) | +0.15% (1.10) | +0.47 (0.26) |
| snap_jump_add | TE | 5,106 | +0.13% | 2.24 | 6 of 6 | 2021 (-0.65) | +0.35% (2.62) | +0.25 (0.23) |
| rte_and_snap_jump_add | WR | 11,227 | +0.06% | 0.95 | 5 of 6 | 2025 (-1.93) | +0.14% (0.99) | +0.46 (0.26) |
| rte_and_snap_jump_add | TE | 5,106 | +0.09% | 1.41 | 5 of 6 | 2021 (-2.37) | +0.34% (2.26) | +0.25 (0.26) |
| real_route_jump_add (2021-25) | WR | 9,890 | +0.12% | 1.57 | 4 of 5 | 2025 (-2.06) | +0.31% (1.77) | +0.74 (0.26) |
| real_route_jump_add (2021-25) | TE | 4,494 | +0.12% | 1.97 | 5 of 5 | 2021 (+0.08) | +0.34% (2.34) | +0.27 (0.25) |
| rte_jump_add_rb | RB | 6,887 | -0.06% | -1.76 | 3 of 6 | 2026 (-1.84) | -0.07% (-1.22) | +0.10 (0.14) |
| served_layer | WR | 13,048 | +0.07% | 1.14 | 5 of 6 | 2025 (-2.08) | +0.15% (1.08) | not computed |
| served_layer | TE | 7,801 | +0.14% | 2.70 | 5 of 6 | 2021 (-2.36) | +0.30% (2.35) | not computed |

Slices of the primary's predictions (the other four diagnostics; seasons pooled equally):

| Slice | WR rows | WR % (z) | TE rows | TE % (z) |
|---|---|---|---|---|
| slice_teammate_out | 3,263 | +0.14% (1.11) | 1,509 | +0.21% (1.63) |
| slice_depth_change | 2,627 | -0.12% (-0.80) | 779 | +0.04% (0.21) |
| slice_jump_up (>= +0.10) | 2,527 | -0.18% (-1.08) | 1,077 | +0.29% (1.41) |
| slice_jump_down (<= -0.10) | 2,102 | +0.56% (2.63) | 906 | +0.50% (2.24) |

- **Snap twin.** It matches the primary at TE and is slightly ahead at WR. With both columns in, TE gets worse.
- **Real routes (the ceiling).** About +0.12% at both positions, and WR 2025 is clearly worse (z -2.06). Its one clear
  result is WR close-pair pick-right: +0.74 points of rate (z 2.78).
- **RB.** Worse beside `om_b_snap_jump`, although RB is where the estimate is best.
- **Teammate out.** Positive but inside noise at both positions. By season (%, z) WR: -0.04 (-0.13), +0.39 (1.07),
  +0.21 (0.75), +0.27 (0.75), -0.19 (-0.93), +0.22 (0.88). TE: +0.02 (0.15), +0.36 (0.99), +0.34 (1.18), +0.58 (1.63),
  -0.39 (-1.04), +0.32 (1.07).
- **Depth-chart change.** Nothing: WR slightly worse, TE level.
- **The gain is in the drops.** A one-game fall in route share is read well. A one-game rise at WR is not (2025
  z -1.94). This is a hypothesis for a later registration, not a result to act on.

**`own_views` event subsets (primary against control)**

| Event | WR rows | WR % (z) | TE rows | TE % (z) |
|---|---|---|---|---|
| qb_change | 1,033 | +0.47% (1.89) | 394 | -0.70% (-2.65) |
| teammate_out | 3,263 | +0.12% (0.93) | 1,509 | +0.18% (1.41) |
| returner | 1,196 | -0.09% (-0.62) | 733 | -0.17% (-1.38) |
| new_team | 637 | +0.16% (0.39) | 234 | -0.50% (-0.90) |

- TE rows with a QB change are clearly worse (394 rows).
- The teammate-out rows appear twice: the registered slice (+0.14% / +0.21%) and this view (+0.12% / +0.18%). Same
  rows; the two tools pool slightly differently.
- Returner rows carry a 0 in the column, so their small losses come from the refit.
- Player-season view (late-season absolute residual, + = closer): WR under-performers +0.043 (z 3.37), WR
  over-performers +0.007 (z 0.56); TE -0.005 (z -0.29) and -0.003 (z -0.22). Games until the residual halves are
  unchanged.

**The column.** Run on own_model's snap shares, the same function reproduces `om_b_snap_jump` exactly (difference
0.0), so the games, the missing-value rule and the return rule are mirrored. Non-zero on 85.1% of WR and 83.4% of TE
graded rows (80% to 87% in every season).

## 4. What an adoption would need (none of it done here)

- **As an own_model input.** It changes inputs, so a full check first: rows rebuilt from raw, every view, a live
  replay. Then a live 2026 estimate path inside the build: the estimator's history and fit shipped as data, run on
  the standard library, and respecting late snap counts (`History.snap_published`: a game without snap counts has no
  estimate and must read as unpublished). An offline test, and one that fails when the row's own season is read.
- **As a Blend input.** A `FIELDS_VERSION` bump, a training rebuild on `blend-train`, and the owner's OK. A switch
  changes only on the owner's word.
- **The cheaper twin.** `om_b_snap_jump` is already built at every position and scores the same at WR and TE. It
  needs no estimate path. It was a diagnostic here, so it cannot be adopted from this run. Its score is now known, so
  a new registration would not be blind; the fair test is new graded weeks or the owner's call.
- **A WR adoption would stand on 0.02 of z in one season** (2025 at -1.98). A full check could move it either way.

## 5. What was not checked

- **2026 estimates cannot be validated.** No 2026 participation is published. The rows come from the same code as
  2021-25.
- No full check, no live replay, no board build. Only `tests/test_est_routes.py` was run (with and without numpy).
- The point-in-time spot check covered five random player-weeks, not every row.
- `served_layer`'s base number is rebuilt as `scripts/dev/mccgap/gap.py` does it. It was not compared with a published
  board, and it has no pick-right. Its b stays 0 until 300 earlier non-zero rows (stated, not tuned).
- `slice_depth_change` mixes two chart layouts (weekly nflverse 2020-25, dated snapshots for 2026). Rows a season run
  from 775 to 141 at WR.
- `real_route_jump_add` reads the real routes held in I1's aggregates, 2021-25 only.
- Pick-right SEs resample weeks, not team-games.
- "Routes" include pass blocking. Against a charted routes-run count TE and RB would look worse than shown.
- The shrinkage grid was widened once after the first I1 run (WR sat on the 640 edge). The choice stayed 640 and no
  number moved. The trait weighs earlier seasons equally; a depth-chart role was not compared with snap rank.
- 3 to 18 snap rows a season have no id match and are dropped.
- The snap-share baseline numbers in part 1 are not in git (see the note under the checks table).

## 6. Next round: I3 and I5

**The evidence both calls rest on**

| Question | Measured |
|---|---|
| Is the estimate more than a rescaled snap share? | WR: barely (r share 0.982 against 0.977; jump r 0.948 against 0.940). TE: a little (0.970 against 0.952; jump 0.906 against 0.902). RB: yes (0.982 against 0.951; jump 0.957 against 0.922). |
| Does the estimated jump beat the snap jump in the model? | No. WR +0.05% against +0.08%; TE +0.13% against +0.13%. |
| What is the ceiling with real routes? | Jump: +0.12% at WR (z 1.57) and TE (z 1.97). 29 Nov, real route share plus targets per route as added inputs: WR +0.19% (z 1.8), RB +0.05% (z 0.3), TE -0.01% (z 0.0). |
| Does it help where a teammate is out? | Inside noise: WR +0.14% (z 1.11), TE +0.21% (z 1.63). Depth-chart change rows: nothing. |
| Does RB, where the estimate is real, pay? | No: -0.06% (z -1.76). |

**I3 (routes x targets per route in place of the 75/25 target share): no. Size M.**
- At WR and TE the estimated routes are close to snaps times a constant. Then routes x targets per route is close to
  snaps x targets per snap, which the model's snap share and target share already span.
- With real routes, the same pair of inputs reached +0.19% at WR (z 1.8) and nothing at TE or RB. An estimate cannot
  beat the real thing, so that is the most I3 could hope for at WR.
- I3 is a replacement of rule 1's expected targets. That needs a full check and a live estimate path, for an expected
  realised gain near zero.
- What was not tested: the exact I3 shape (routes on a short memory, targets per route on a long one). The 29 Nov
  test used last-4 and season memories as additions. If the idea is wanted anyway, the cheap form is snaps on a
  short memory x targets per snap on a long one. It needs no estimate. Size S, one registered primary.

**I5 (vacated routes down the depth chart): no for now. Size M.**
- On teammate-out rows the route jump gains +0.14% (WR) and +0.21% (TE), both inside noise, and no more than snaps
  would give. On depth-chart-change rows it gains nothing.
- Vacated routes at WR and TE would be close to vacated snaps, which the share-based teammate-out bump already reads.
- RB is the one position where routes differ from snaps, and the RB jump made the model worse.
- I5 also needs a depth-chart role, and the 2026 chart has a different layout from 2019-25 (I1 used snap rank for
  that reason).
- What was not tested: the redistribution itself. This is indirect evidence. Look again when nflverse publishes 2026
  participation (`route_share.available`), with real routes.

**What the round does support (not asked, for the backlog owner to weigh)**
- The snap-share jump at WR and TE: same score, already built, size S. Not blind any more (part 4).
- Drops only: the gain sits in falls of 0.10 or more (WR +0.56%, z 2.63; TE +0.50%, z 2.24). A hypothesis; it would
  need its own registered primary on every eligible row.
- I6 and I7 (gamble triggers and the rookie ramp) need a route level, not a week-to-week change. The level is good
  for rookies too (WR r 0.986, TE 0.976 on the role prior alone). Those rows are not ruled out by this result.

## 7. Files

- `scripts/dev/estroutes/est.py`, `validate.py`, `jump.py`, `score.py`; `tests/test_est_routes.py`
- `reports/registry/est_routes.jsonl`, `reports/registry/est_routes_pick.json`
- `reports/research_est_routes_i1.md`, `reports/research_est_routes_i2.md`, `reports/research_est_routes_i2.json`
- `.cache/est_routes.json.gz`, `.cache/estroutes/` (not in git)
