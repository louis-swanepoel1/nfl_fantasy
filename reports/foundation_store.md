# Foundation rebuild: the built store (Phase 2 job 10, 5 Dec 2026)

Design: `reports/foundation_design.md` (3.6 tests, 3.7 storage, 3.8 budgets). Status and resume:
`reports/foundation_status.md`. Numbers: `scripts/dev/fs_store_report.py` (commands in each section).

## 1. The build (2020-26, cold, every group)

`python3 scripts/features_store.py build 2020-2026` with `.cache/fstore` emptied first (the source cache kept),
then `fs_facts.write_labels(2020..2026)` (labels, 14 s). One facts load for every season (history 2018/19-2026),
then the parts a season at a time (`fs_build.build`, the memo cleared between seasons).

- **Wall time 652 s (10.9 min)**: facts 56 s (fs_facts 2019-26, play-by-play, game and scheme facts), then 66-98 s a
  season. 105 parts written, 0 skipped. `features_store.py validate`: ok.
- **Peak memory 2.88 GB** (the whole process; facts for 2019-26 held once).
- **Size:** 96 MB on disk: pw 89 MB, tw 3.6 MB, gm 56 KB, labels 0.9 MB, manifest 2.8 MB.

Seconds per season and part (the first pw part of a season also holds the season's universe, about 10 s):

| part | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| pw avail | 12.4 | 16.3 | 18.6 | 21.5 | 19.8 | 22.6 | 14.0 |
| pw cross | 0.5 | 0.6 | 0.8 | 0.7 | 0.8 | 0.8 | 0.6 |
| pw legacy | 1.2 | 1.7 | 1.7 | 1.6 | 1.6 | 1.6 | 1.0 |
| pw player | 28.5 | 35.0 | 34.9 | 32.6 | 34.9 | 36.0 | 21.1 |
| pw role | 4.2 | 7.1 | 8.2 | 8.0 | 7.9 | 10.1 | 5.7 |
| pw scheme_player | 0.6 | 0.6 | 1.1 | 1.1 | 1.3 | 0.9 | 0.8 |
| pw unplayed | 0.1 | 0.2 | 0.6 | 0.6 | 0.6 | 0.7 | 0.3 |
| tw game_team | 0.1 | 0.0 | 0.1 | 0.0 | 0.0 | 0.1 | 0.0 |
| tw role_team | 0.1 | 0.3 | 0.9 | 0.6 | 0.5 | 0.4 | 0.6 |
| tw scheme_def | 0.3 | 0.5 | 0.6 | 0.9 | 1.2 | 1.6 | 2.6 |
| tw scheme_off | 0.0 | 0.0 | 0.1 | 0.1 | 0.1 | 0.1 | 0.1 |
| tw scheme_oracle | 0.0 | 0.1 | 0.0 | 0.0 | 0.0 | 0.1 | 0.0 |
| tw team | 14.3 | 20.5 | 17.0 | 18.3 | 18.9 | 17.6 | 17.5 |
| tw team_def | 3.5 | 4.0 | 4.4 | 5.2 | 5.4 | 5.8 | 5.1 |
| gm game | 0.1 | 0.1 | 0.1 | 0.2 | 0.1 | 0.1 | 0.2 |
| **season** | **66** | **87** | **89** | **91** | **93** | **98** | **70** |

Rows a season (pw 2026: the champion's rows end at calibrate's LAST_WEEK, Week 11, plus Week 1 rows; tw and gm
2026 hold every scheduled week to 18; 2022's 271 games: Buffalo at Cincinnati, Week 17, was not completed):

| table | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| pw | 8,052 | 9,261 | 9,263 | 8,984 | 8,926 | 9,163 | 5,247 |
| tw | 512 | 544 | 542 | 544 | 544 | 544 | 544 |
| gm | 256 | 272 | 271 | 272 | 272 | 272 | 272 |

MB on disk a season (gzip):

| table | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| pw | 12.54 | 14.45 | 14.43 | 14.13 | 14.06 | 14.34 | 8.63 |
| tw | 0.47 | 0.50 | 0.54 | 0.54 | 0.54 | 0.55 | 0.43 |
| gm | 0.01 | 0.01 | 0.01 | 0.01 | 0.01 | 0.01 | 0.01 |

## 2. Per group and season: columns and non-null share

Non-null share: the mean over a part's columns of the share of rows holding a value, counting only the positions
the column applies to (pw). First season: the earliest season in which some column of the group has a value.

| table group | columns | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | first season |
|---|---|---|---|---|---|---|---|---|---|
| pw avail | 76 | 0.90 | 0.90 | 0.90 | 0.90 | 0.90 | 0.90 | 0.89 | 2020 |
| pw cross | 6 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 2020 |
| pw legacy | 81 | 0.90 | 0.92 | 0.92 | 0.92 | 0.92 | 0.92 | 0.87 | 2020 |
| pw player | 1486 | 0.90 | 0.91 | 0.91 | 0.91 | 0.91 | 0.90 | 0.89 | 2020 |
| pw role | 170 | 0.94 | 0.94 | 0.94 | 0.94 | 0.94 | 0.93 | 0.93 | 2020 |
| pw scheme_player | 37 | 0.63 | 0.64 | 0.79 | 0.89 | 0.90 | 0.89 | 0.90 | 2020 |
| pw unplayed | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 2020 |
| tw game_team | 16 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.90 | 2020 |
| tw role_team | 63 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 2020 |
| tw scheme_def | 57 | 0.70 | 0.71 | 0.88 | 0.97 | 0.94 | 0.96 | 0.96 | 2020 |
| tw scheme_off | 31 | 0.29 | 0.29 | 0.74 | 0.97 | 0.97 | 0.97 | 0.97 | 2020 |
| tw scheme_oracle | 7 | 0.95 | 0.95 | 0.95 | 0.95 | 0.95 | 0.95 | 0.14 | 2020 |
| tw team | 141 | 0.97 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 2020 |
| tw team_def | 209 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 2020 |
| gm game | 22 | 0.92 | 0.92 | 0.92 | 0.92 | 0.92 | 0.92 | 0.87 | 2020 |

## 3. Per position: usable columns, all-null, constant and duplicate columns (2020-26 together)

`python3 scripts/dev/fs_store_report.py screen`. The columns are exactly what `matrix(pos, ...)` accepts at the
position: usable pw columns that apply to it, the team's `t_*`, the opponent's `d_*` as `o_*`, the game's
`g_*` and the `x_*` formulas (the 7 oracle columns are unusable and not counted). Definitions: all-null, no
row of the position has a value; constant, one distinct value (nulls aside); duplicate, the same value (null
included) on every row as another column. "Before" is the first full build; "after" is after the clean-up below
(the role and role_team parts rebuilt: `features_store.py build 2020-2026 --groups role,role_team`, 188 s, 14
parts, peak 2.72 GB).

| position | rows 2020-26 | with y_pts | usable columns (pw / t / o / g / x) | all-null | constant | duplicates before -> after |
|---|---|---|---|---|---|---|
| QB | 6,354 | 5,466 | 1,650 (1113 / 248 / 266 / 22 / 1) | 0 | 5 | 29 -> 17 |
| RB | 12,518 | 10,665 | 1,805 (1263 / 248 / 266 / 22 / 6) | 0 | 5 | 32 -> 20 |
| WR | 20,969 | 18,011 | 1,732 (1190 / 248 / 266 / 22 / 6) | 0 | 8 | 16 -> 13 |
| TE | 11,712 | 10,276 | 1,715 (1173 / 248 / 266 / 22 / 6) | 0 | 8 | 25 -> 22 |
| K | 3,787 | 3,433 | 564 (28 / 248 / 266 / 22 / 0) | 0 | 3 | 6 -> 3 |
| DEF | 3,556 | 3,460 | 541 (5 / 248 / 266 / 22 / 0) | 0 | 3 | 6 -> 3 |

### Removed (mechanical duplicates, in the owning group file, mapping documented there)

| removed | count | the column that holds it | why equal |
|---|---|---|---|
| `vol` at QB (legacy) | 1 | none (all-null at QB) | `matrix.week_rows` makes `vol` for the skill group only; the QB fill chains that name it always find None. `champ.QB_NEVER` (item 1 of this job) |
| `p_car_tackle_sh_{l4,s,ps}_n`, `p_car_guard_sh_*_n`, `p_car_mid_sh_*_n` (QB, RB) | 9 | `p_car_end_sh_<w>_n` | the four run-gap shares divide by the same count (carries with a run gap) over the same window. role.py `SHARED_N`, decision 6 |
| `t_rb_tgt_sh_{l4,s,ps}_n` (tw) | 3 | `t_deep_sh_<w>_n` | both divide by the team's targets over the same window. role.py `SHARED_N` |

Guards: `test_fs_champ.TestColumns.test_vol_not_registered_at_qb`, `test_fs_role.TestFeatures.test_registry_and_audit`
(the counts now 161 pw and 60 tw), `test_backs_and_qb`, `test_team`.

### Kept, each explained

**All-null:** none at any position.

**Constant (one value over 2020-26):**
- `a_unplayed_before` (every position) = 0: no history row has an unpublished earlier team game; it is a live
  flag (a team game played but not yet published, design 3.9). Live-only by construction.
- `p_role_pbp_missing_l4`, `_s` (QB/RB/WR/TE) and `t_pbp_missing_l4`, `_s` (every position) = 0: every played game
  of 2019-26 has play-by-play now; the flags count games whose play-by-play is not yet published (role.py decision
  2b), so they are live-only too.
- `committee`, `om_csh_c`, `om_xcar_cq` at WR and `committee`, `om_csh`, `om_xcar_q` at TE = 0 (legacy): the
  champion lists them among its WR/TE inputs (own_model.FEATURES) but its rows hold 0 there (carry shares and
  backfield committees are a back's). Kept for parity (T6 reproduces the champion's WR/TE inputs).

**Exact duplicates after the clean-up** (later column -> the one it repeats):
- `o_sh1_best` -> `o_sh1_prior` (every position): scheme.py decision 7b, `d_sh1_best` *is* the prior (the
  estimate never beat it). Kept as the rule's output slot (it and `d_man_best` are what `x_sh_edge`/`x_cov_*`
  read; if the rule ever picks the estimate, only scheme.py changes). A fit should take one of the two.
- `p_role_pbp_missing_*`, `t_pbp_missing_*` -> `a_unplayed_before`: all 0 in history (above).
- `a_ret_back1` -> `a_back` (RB/WR/TE): they differ by construction (back from a season-start absence: `a_back` 1,
  `a_ret_back1` 0) but no such row is in the 2020-26 universe. Kept (job 8's definition; a live row can differ).
- `p_den_attempts_w_pfr_pass_*_n` -> `p_den_attempts_*_n` (QB), `p_den_targets_w_pfr_rec_*_n` -> `p_den_targets_*_n`
  (RB), `p_den_pfr_carries_*_n` -> `p_den_carries_*_n` (TE): PFR covers every game with an attempt (target, carry)
  at that position in history; they differ at the other positions and live when PFR's newest week lags (job 4).
- `p_snap_*_n` -> `p_games_*_n` (QB, WR): every QB and WR game played has a snap-count line; they differ on some RB
  and TE rows, and live when snaps lag.
- `p_pbp_adot_*` -> `p_adot_*` and `p_pbp_adot_*_n` -> `p_den_targets_*_n` (RB, TE): every RB and TE target in
  play-by-play has air yards, so the two definitions agree (job 5: `p_adot` counts a target without air yards as
  0); they differ at WR.

None of these is a leak or a defect; all but `o_sh1_best` differ somewhere (another position, or live).

## 4. T9: "too good to be true", on the real data

Design 3.6: for each feature, its rank correlation with `y_pts`, and the same after rebuilding it one week
staler; flag a feature whose correlation beats the best champion input's by 0.05+, or falls by 0.10+ one week
staler.

### 4.1 First screen: correlation against the best champion input (2020-26, all usable columns)

Spearman (average ranks), absolute value, on rows with both the column and `y_pts` (the labels: every row whose
player has a stat line); columns with fewer than 200 such rows not scored.

| position | best champion input (abs rho) | best store column | flagged (>= best + 0.05) |
|---|---|---|---|
| QB | `qb_own` 0.691 | `qb_own` 0.691 | 0 |
| RB | `om_opp_x_imp` 0.611 | `om_opp_x_imp` 0.611 | 0 |
| WR | `om_opp_x_imp` 0.546 | `om_opp_x_imp` 0.546 | 0 |
| TE | `om_opp_x_imp` 0.575 | `p_den_opp_h2_n` 0.585 | 0 |
| K | `model` 0.163 | `a_ros_act` 0.195 | 0 |
| DEF | `opp_implied` 0.320 | `opp_implied` 0.320 | 0 |

**No column is flagged at any position.** The strongest store columns are the same kind of information as the
champion's best: recent production and opportunity (`p_form_*`, `p_*_h2`, expected points), depth order at QB
(`a_depth_ord`, -0.63, just under `qb_own` 0.69), the lines at K and DEF. At K, `a_ros_act` (on the active roster in
his team's last roster week, 0.195 against the champion's `model` 0.163) is the largest margin, 0.03: a kicker
with a stat line but off the active roster scores little; it is below the bar and point-in-time (roster_prev).
