# I1: estimated routes per game, checked against real participation (25 Dec 2026)

Working note for BACKLOG row I1 (research only, nothing live changes). Branch `claude/est-routes`.
Pre-registration: `reports/registry/est_routes.jsonl` (idea `est_routes`; commit 04e0c8e0). Pick frozen in
`reports/registry/est_routes_pick.json` before any I2 score.

**Result.** The pick is **E1_game_adjusted**: pooled route-share MAE over WR+TE player-games 2021-25 is
**0.0505** against 0.0540 for E0 (n 21,468; snap share alone 0.0672). Routes per game at WR: **r 0.987**,
MAE 1.68 routes (target r >= 0.95: met, and met by snap share alone at 0.984). TE r 0.977 (MAE 1.96), RB r 0.987
(MAE 1.25). E1 wins every position in every season. **The jump is where the estimate adds least:** at WR+TE the
estimated jump tracks the real one at r 0.936, against 0.929 for the plain snap-share jump.

"Routes" are `scripts/route_share.py`'s: plays he is on the field for with `qb_dropback = 1` (pass blocking
included). A season-S row reads snap counts and play-by-play of S and participation of seasons < S only.

## 1. Pooled, 2021-25 (walk-forward: fitted on seasons before S, scored on S)

| Position | Estimator | n | r routes | MAE routes | r share | MAE share | bias share |
|---|---|---|---|---|---|---|---|
| WR | Snap share (baseline) | 13,316 | 0.984 | 2.13 | 0.977 | 0.0606 | -0.0302 |
| WR | E0 trait x snaps | 13,316 | 0.985 | 1.85 | 0.979 | 0.0505 | -0.0032 |
| WR | E1 game adjusted | 13,316 | 0.987 | 1.68 | 0.982 | 0.0475 | -0.0011 |
| TE | Snap share (baseline) | 8,152 | 0.964 | 2.77 | 0.952 | 0.0780 | +0.0296 |
| TE | E0 trait x snaps | 8,152 | 0.974 | 2.14 | 0.966 | 0.0599 | -0.0000 |
| TE | E1 game adjusted | 8,152 | 0.977 | 1.96 | 0.970 | 0.0553 | -0.0029 |
| RB | Snap share (baseline) | 7,342 | 0.963 | 2.14 | 0.951 | 0.0601 | +0.0042 |
| RB | E0 trait x snaps | 7,342 | 0.968 | 1.96 | 0.958 | 0.0550 | -0.0020 |
| RB | E1 game adjusted | 7,342 | 0.987 | 1.25 | 0.982 | 0.0354 | -0.0021 |
| WR+TE | Snap share (baseline) | 21,468 | 0.976 | 2.37 | 0.967 | 0.0672 | -0.0075 |
| WR+TE | E0 trait x snaps | 21,468 | 0.982 | 1.96 | 0.976 | 0.0540 | -0.0020 |
| WR+TE | E1 game adjusted | 21,468 | 0.985 | 1.79 | 0.979 | 0.0505 | -0.0018 |

Mean real route share: WR 0.547, TE 0.411, RB 0.371. Every row is a WR/TE/RB snap-count row with offensive
snaps; all three estimators are scored on identical player-games.

## 2. By season (r routes / MAE routes / MAE share)

| Position | Estimator | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|
| WR | Snap share (baseline) | 0.985 / 2.15 / 0.0600 | 0.986 / 2.06 / 0.0593 | 0.984 / 2.13 / 0.0589 | 0.985 / 2.07 / 0.0597 | 0.978 / 2.25 / 0.0654 |
| WR | E0 trait x snaps | 0.986 / 1.80 / 0.0489 | 0.987 / 1.80 / 0.0491 | 0.985 / 1.88 / 0.0497 | 0.986 / 1.82 / 0.0500 | 0.980 / 1.95 / 0.0547 |
| WR | E1 game adjusted | 0.988 / 1.66 / 0.0462 | 0.989 / 1.62 / 0.0462 | 0.987 / 1.72 / 0.0474 | 0.988 / 1.63 / 0.0467 | 0.982 / 1.77 / 0.0512 |
| TE | Snap share (baseline) | 0.968 / 2.72 / 0.0748 | 0.962 / 2.72 / 0.0776 | 0.966 / 2.73 / 0.0748 | 0.961 / 2.85 / 0.0807 | 0.962 / 2.83 / 0.0820 |
| TE | E0 trait x snaps | 0.977 / 2.13 / 0.0587 | 0.974 / 2.10 / 0.0599 | 0.973 / 2.17 / 0.0592 | 0.974 / 2.13 / 0.0602 | 0.973 / 2.16 / 0.0615 |
| TE | E1 game adjusted | 0.980 / 1.93 / 0.0532 | 0.976 / 1.99 / 0.0575 | 0.977 / 1.97 / 0.0539 | 0.977 / 1.96 / 0.0557 | 0.977 / 1.95 / 0.0560 |
| RB | Snap share (baseline) | 0.961 / 2.20 / 0.0609 | 0.963 / 2.08 / 0.0592 | 0.961 / 2.24 / 0.0610 | 0.965 / 2.07 / 0.0581 | 0.964 / 2.11 / 0.0613 |
| RB | E0 trait x snaps | 0.966 / 2.03 / 0.0562 | 0.968 / 1.94 / 0.0552 | 0.966 / 2.06 / 0.0561 | 0.972 / 1.84 / 0.0515 | 0.968 / 1.94 / 0.0560 |
| RB | E1 game adjusted | 0.986 / 1.29 / 0.0360 | 0.986 / 1.24 / 0.0355 | 0.987 / 1.30 / 0.0355 | 0.989 / 1.18 / 0.0339 | 0.988 / 1.24 / 0.0360 |
| WR+TE | Snap share (baseline) | 0.977 / 2.36 / 0.0655 | 0.978 / 2.32 / 0.0664 | 0.977 / 2.35 / 0.0648 | 0.976 / 2.37 / 0.0678 | 0.970 / 2.47 / 0.0718 |
| WR+TE | E0 trait x snaps | 0.984 / 1.93 / 0.0526 | 0.984 / 1.92 / 0.0533 | 0.981 / 1.99 / 0.0532 | 0.982 / 1.94 / 0.0540 | 0.978 / 2.03 / 0.0573 |
| WR+TE | E1 game adjusted | 0.986 / 1.76 / 0.0488 | 0.986 / 1.76 / 0.0506 | 0.984 / 1.81 / 0.0498 | 0.985 / 1.76 / 0.0502 | 0.981 / 1.84 / 0.0531 |

Rows a season: 2021 5,772, 2022 5,743, 2023 5,771, 2024 5,781, 2025 5,743. 2025 is the weakest season for every estimator at WR, the baseline included.

## 3. The jump (last game minus the mean of the up to 3 before, this season and last): estimated against real route share

| Position | Estimator | n | r | MAE | r by season 2021-25 | real step >= 0.10 caught, right sign | estimated step >= 0.10 that is real |
|---|---|---|---|---|---|---|---|
| WR | Snap share (baseline) | 13,003 | 0.940 | 0.0542 | 0.944, 0.947, 0.939, 0.940, 0.928 | 80.8% of 6,134 | 79.8% of 6,212 |
| WR | E0 trait x snaps | 13,003 | 0.942 | 0.0537 | 0.945, 0.949, 0.941, 0.943, 0.929 | 81.7% of 6,134 | 79.2% of 6,323 |
| WR | E1 game adjusted | 13,003 | 0.948 | 0.0506 | 0.951, 0.955, 0.946, 0.949, 0.936 | 81.9% of 6,134 | 81.3% of 6,179 |
| TE | Snap share (baseline) | 7,990 | 0.902 | 0.0576 | 0.904, 0.909, 0.908, 0.894, 0.893 | 76.2% of 3,483 | 73.3% of 3,619 |
| TE | E0 trait x snaps | 7,990 | 0.902 | 0.0562 | 0.903, 0.908, 0.911, 0.893, 0.894 | 72.5% of 3,483 | 76.5% of 3,305 |
| TE | E1 game adjusted | 7,990 | 0.906 | 0.0555 | 0.906, 0.912, 0.914, 0.900, 0.898 | 74.6% of 3,483 | 76.2% of 3,407 |
| RB | Snap share (baseline) | 7,153 | 0.922 | 0.0521 | 0.928, 0.931, 0.917, 0.920, 0.911 | 75.8% of 3,603 | 82.8% of 3,302 |
| RB | E0 trait x snaps | 7,153 | 0.919 | 0.0529 | 0.926, 0.929, 0.911, 0.916, 0.909 | 74.5% of 3,603 | 82.9% of 3,239 |
| RB | E1 game adjusted | 7,153 | 0.957 | 0.0381 | 0.955, 0.959, 0.958, 0.959, 0.954 | 83.4% of 3,603 | 86.5% of 3,475 |
| WR+TE | Snap share (baseline) | 20,993 | 0.929 | 0.0555 | 0.932, 0.936, 0.931, 0.926, 0.917 | 79.1% of 9,617 | 77.4% of 9,831 |
| WR+TE | E0 trait x snaps | 20,993 | 0.930 | 0.0547 | 0.933, 0.938, 0.933, 0.928, 0.919 | 78.4% of 9,617 | 78.3% of 9,628 |
| WR+TE | E1 game adjusted | 20,993 | 0.936 | 0.0524 | 0.938, 0.943, 0.937, 0.935, 0.925 | 79.2% of 9,617 | 79.5% of 9,586 |

The games before a 2021 game include 2020 games, estimated from 2019 alone. The window follows
`own_model.trend`'s `b_snap_jump` in spirit (up to 3 earlier games, this season and last) but is built here from
snap-count rows, not from own_model's History; I2 must build the input inside the harness with the real
published-game rule.

**What this says for I2.** E1's jump is closer to the real jump than the snap-share jump at every position, but
at WR and TE the margin is small (r +0.008 and +0.004; MAE 0.0506 v 0.0542 and 0.0555 v 0.0576). At RB it is
large (r 0.957 v 0.922), because targets and carries tell a pass snap from a run snap. As registered, the
`snap_jump_add` diagnostic is the one that says whether the route estimate adds anything over snaps at WR/TE.

## 4. Players with no earlier-season participation (role prior only), pooled 2021-25

| Position | Estimator | n | r routes | MAE routes | r share | MAE share | bias share |
|---|---|---|---|---|---|---|---|
| WR | Snap share (baseline) | 2,369 | 0.983 | 2.04 | 0.978 | 0.0582 | -0.0232 |
| WR | E0 trait x snaps | 2,369 | 0.985 | 1.79 | 0.979 | 0.0502 | -0.0031 |
| WR | E1 game adjusted | 2,369 | 0.986 | 1.70 | 0.981 | 0.0481 | -0.0018 |
| TE | Snap share (baseline) | 1,286 | 0.969 | 2.44 | 0.957 | 0.0697 | +0.0360 |
| TE | E0 trait x snaps | 1,286 | 0.973 | 2.01 | 0.963 | 0.0572 | +0.0036 |
| TE | E1 game adjusted | 1,286 | 0.976 | 1.86 | 0.966 | 0.0534 | -0.0024 |
| RB | Snap share (baseline) | 1,373 | 0.964 | 1.95 | 0.954 | 0.0553 | +0.0152 |
| RB | E0 trait x snaps | 1,373 | 0.964 | 1.95 | 0.953 | 0.0552 | +0.0128 |
| RB | E1 game adjusted | 1,373 | 0.986 | 1.17 | 0.981 | 0.0334 | +0.0064 |

No worse than players with history (share MAE with history, E1: WR 0.0474, TE 0.0556, RB 0.0358). The trait adds little: the role prior carries most of it.

## 5. Regulars only (15+ offensive snaps), pooled: the same check without the near-zero rows that lift r

| Position | Estimator | n | r routes | MAE routes | r share | MAE share |
|---|---|---|---|---|---|---|
| WR | Snap share (baseline) | 9,878 | 0.971 | 2.42 | 0.946 | 0.0688 |
| WR | E0 trait x snaps | 9,878 | 0.973 | 2.05 | 0.952 | 0.0554 |
| WR | E1 game adjusted | 9,878 | 0.976 | 1.83 | 0.958 | 0.0516 |
| TE | Snap share (baseline) | 6,044 | 0.949 | 3.14 | 0.927 | 0.0884 |
| TE | E0 trait x snaps | 6,044 | 0.963 | 2.43 | 0.947 | 0.0681 |
| TE | E1 game adjusted | 6,044 | 0.968 | 2.24 | 0.952 | 0.0634 |
| RB | Snap share (baseline) | 4,823 | 0.933 | 2.53 | 0.897 | 0.0703 |
| RB | E0 trait x snaps | 4,823 | 0.942 | 2.30 | 0.913 | 0.0636 |
| RB | E1 game adjusted | 4,823 | 0.978 | 1.43 | 0.965 | 0.0403 |

## 6. The pick and why

Rule (registered): lower pooled walk-forward MAE of route share over WR+TE player-games, 2021-25; ties E0.
E0 0.0540, E1 0.0505, n 21,468 -> **E1_game_adjusted**. E1 is ahead in all five seasons at WR, TE and RB.

- **Shrinkage k (pass snaps), nested walk-forward** (chosen per position on the seasons before the scored one,
  each of those estimated from the seasons before it; grid 0, 5, 10, 20, 40, 80, 160, 320, 640, 1280, 2560):

  - 2021: WR 640, TE 320, RB 160
  - 2022: WR 640, TE 160, RB 160
  - 2023: WR 640, TE 160, RB 160
  - 2024: WR 640, TE 160, RB 160
  - 2025: WR 640, TE 160, RB 160
- **Depth role** is his snap rank at his position on his team in that game (1, 2, 3, fourth or lower). It was
  used instead of the depth charts because the 2026 depth-chart file has a different layout (ESPN slots) from
  2019-25; snap rank is the same in every season.
- **Team offensive plays** = the most offensive snaps any player on the team has in the snap counts. Team
  dropbacks = `qb_dropback = 1` in play-by-play (no aborted plays, no two-point tries), as the truth counts them.
- **E1 columns**: constant, E0 routes, pass snaps (snaps x dropback rate), targets, carries, pass snaps x
  (dropback rate - 0.6), pass snaps x final margin / 10, snaps; least squares per position on seasons before S
  (training rows' E0 built from the seasons before their own); then floored at his targets, capped at his snaps
  and the team's dropbacks. Coefficients for 2025 rows (fitted on 2020-24):

  - WR: one +0.070, e0 +0.918, pass_snaps -0.010, targets +0.204, carries -0.153, ps_x_passrate -0.070, ps_x_margin +0.007, snaps +0.030
  - TE: one -0.819, e0 +0.697, pass_snaps +0.304, targets +0.540, carries +0.043, ps_x_passrate -0.151, ps_x_margin -0.002, snaps -0.028
  - RB: one -0.264, e0 +0.189, pass_snaps +0.251, targets +0.209, carries -0.639, ps_x_passrate +0.019, ps_x_margin +0.001, snaps +0.514

## 7. Files

- `scripts/dev/estroutes/est.py`: both candidates, `Estimator`, `pack`, `load` (standard library only).
- `scripts/dev/estroutes/validate.py`: the walk-forward tables; `--freeze` wrote the pick and the registry results.
- `tests/test_est_routes.py`: 12 offline tests (synthetic). Mutation-checked: reading the row's own season in
  `History` fails 3 tests, in `choose_k` / `fit_e1` fails 2. Passes with numpy hidden.
- `.cache/est_routes.json.gz` (not in git): `{season: {gsis: {week: [team, estimated routes, team dropbacks]}}}`,
  `route_share.pack`'s shape with a float for routes, seasons 2020-26 (2026 through Week 15: 4,785
  player-games, 528 players). 2020 is estimated from 2019 alone and is there only for the last-season games the
  jump reads. Rebuild: `python scripts/dev/estroutes/est.py agg`, then `pack`.
- `.cache/estroutes/agg_<season>.json.gz`, `validate.json`: per-season aggregates and every number above.

## 8. Not checked, and limits

- **The grid was widened once after the first scored run.** The first run's grid stopped at 640 and WR chose
  640, its edge, so 1280 and 2560 were added before the freeze. The nested choice stayed 640 and no number moved.
- **Unmapped snap rows are dropped**: 3 to 18 WR/TE/RB rows a season (5 in 2026) have a PFR id in neither
  DynastyProcess's map nor the draft picks. Players with routes in participation but no snap-count row are not
  scored.
- **2026 cannot be validated** (no participation published). Its rows are built by the same code from 2019-25.
- **The published-game rule** (snap counts arrive after stats; `reports/snapjump_round.md`) is not applied in the
  pack: a game without snap counts has no estimate, and I2 must treat it as unpublished, as `b_snap_jump` does.
- **Final score margin** is a whole-game fact: fine for a game already played, which is the only use here.
- **The trait weighs every earlier season equally**; no recency weighting was tried (not registered).
- **Depth charts** were not used (see section 6); a depth-chart role was not compared with snap rank.
- **Real routes include pass blocking** (the truth is on-field dropbacks). Against a charted routes-run count
  (PFF) the estimate at TE and RB would be worse than shown; there is no free source to check that.
- No adoption verdict belongs to I1: these are accuracy numbers only.
