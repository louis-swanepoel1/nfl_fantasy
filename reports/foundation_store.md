# Foundation rebuild: the built store (Phase 2 job 10, 5 Dec 2026)

Design: `reports/foundation_design.md` (3.6 tests, 3.7 storage, 3.8 budgets). Status and resume:
`reports/foundation_status.md`. Numbers: `scripts/dev/fs_store_report.py` (commands in each section).

**In brief.** 2020-26 built cold in 10.9 min, peak 2.88 GB, 96 MB (the design's 6 MB a season was for a third of
the columns: the real figure is about 15 MB a full season, section 7). 54,360 champion rows plus Week 1 rows; usable
columns per position QB 1,650, RB 1,805, WR 1,732, TE 1,715, K 564, DEF 541. After the clean-up: all-null 0;
constant 3-8 a position (live-only flags and three champion inputs that are 0 at WR/TE); exact duplicates 3-22 a
position, each explained (section 3); 13 columns removed (`vol` at QB, always null there; 12 duplicate counts in role.py).
T1 clean for every group on 2025; T6 clean every season (max difference 0.0); T9 flags 0 columns against the champion's
best input and 9 on the staler screen, each explained, none a leak (section 4).

## 1. The build (2020-26, cold, every group)

`python3 scripts/features_store.py build 2020-2026` with `.cache/fstore` emptied first (the source cache kept),
then `fs_facts.write_labels(2020..2026)` (labels, 14 s). One facts load for every season (history 2018/19-2026),
then the parts a season at a time (`fs_build.build`, the memo cleared between seasons).

- **Wall time 652 s (10.9 min)**: facts 56 s (fs_facts 2019-26, play-by-play, game and scheme facts), then 66-98 s a
  season. 105 parts written, 0 skipped. `features_store.py validate`: ok.
- **Peak memory 2.88 GB** (the whole process; facts for 2019-26 held once).
- **Size:** 96 MB on disk: pw 89 MB, tw 3.5 MB, gm 56 KB, labels 0.9 MB, manifest 2.8 MB (after the clean-up of
  section 3).

Seconds per season and part, first build (the first pw part of a season also holds the season's universe, about
10 s; role and role_team before the clean-up, which rebuilt them in 188 s with the facts load):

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

MB on disk a season (gzip, after the clean-up):

| table | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| pw | 12.51 | 14.41 | 14.39 | 14.10 | 14.03 | 14.30 | 8.60 |
| tw | 0.47 | 0.50 | 0.54 | 0.54 | 0.54 | 0.54 | 0.42 |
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
| pw role | 161 | 0.93 | 0.94 | 0.94 | 0.94 | 0.94 | 0.93 | 0.92 | 2020 |
| pw scheme_player | 37 | 0.63 | 0.64 | 0.79 | 0.89 | 0.90 | 0.89 | 0.90 | 2020 |
| pw unplayed | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 2020 |
| tw game_team | 16 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.90 | 2020 |
| tw role_team | 60 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 2020 |
| tw scheme_def | 57 | 0.70 | 0.71 | 0.88 | 0.97 | 0.94 | 0.96 | 0.96 | 2020 |
| tw scheme_off | 31 | 0.29 | 0.29 | 0.74 | 0.97 | 0.97 | 0.97 | 0.97 | 2020 |
| tw scheme_oracle | 7 | 0.95 | 0.95 | 0.95 | 0.95 | 0.95 | 0.95 | 0.14 | 2020 |
| tw team | 141 | 0.97 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 2020 |
| tw team_def | 209 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 2020 |
| gm game | 22 | 0.92 | 0.92 | 0.92 | 0.92 | 0.92 | 0.92 | 0.87 | 2020 |

Every group has values from 2020. Columns that start later (manifest `first_season`):
- FTN charting from 2022: `d_ftn_*` (14 columns; `_ps` from 2023), `t_ftn_*` (22), `p_ftn_*` (10). Hence the low
  2020-21 shares of scheme_off (0.29) and scheme_player/scheme_def (0.63-0.71); 2022 is partial for `_ps`.
- `t_proe_ps` from 2021 (no 2019 `pbp_agg`, section 9); legacy `om_ppg_prev` from 2021 (the champion's history
  starts in 2020).
- 2026: tw and gm hold the unplayed Weeks 14-18 (lines and some game facts not yet published), hence game_team 0.90
  and game 0.87; scheme_oracle 0.14 (no 2026 participation; the oracle is unusable anyway); legacy 0.87 (Week 1
  rows are a larger share of 2026's 11 weeks).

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

### 4.2 Second screen: one week staler (2025, every non-legacy group)

`python3 scripts/dev/fs_store_report.py stale 2025` (430 s, peak 3.82 GB). Each 2025 Week w row (w >= 2) is
recomputed, every non-legacy group, from facts truncated as of Week w - 1's first kickoff (`Facts.truncated(2025,
w - 1, kickoff)`): the row loses last week's games and every pre-game record of its own week. Joined as `matrix()`
joins (t_ by team, o_ by opponent, g_ by game) and compared with the stored values on the same rows. The legacy
group is not rebuilt (its values are the champion's rows, frozen per week; T6 and T1 cover it).

| position | columns scored both ways | median fall in abs rho | falls 0.05-0.10 | **falls 0.10+** | null when a week staler |
|---|---|---|---|---|---|
| QB | 1,528 | 0.003 | 79 | 0 | 78 |
| RB | 1,638 | 0.004 | 41 | 0 | 83 |
| WR | 1,570 | 0.002 | 35 | **6** | 83 |
| TE | 1,512 | 0.004 | 15 | 0 | 83 |
| K | 500 | 0.000 | 8 | **3** | 48 |
| DEF | 489 | 0.000 | 2 | 0 | 41 |

**Flagged (falls 0.10+), each explained, none removed:**
- WR `p_rush_pts_per_car_l1` (-0.240 -> -0.081), `p_yds_per_car_l1` (-0.264 -> -0.122), `p_ybc_per_car_l1` (-0.260 ->
  -0.123), `p_pfr_rushing_yards_before_contact_l1` (-0.201 -> -0.069), `p_rushing_epa_l1` (-0.136 -> -0.031),
  `p_yaco_per_car_l1` (-0.111 -> +0.010). A receiver's rushing efficiency in his last game, on the ~300 2025 WR rows
  with a carry in it. One week staler the l1 window is a different game (another ~300 rows), so the two
  correlations share almost no rows; the standard error of their difference is about 0.08, and the falls are 1.3-2
  of those. The sign is the opposite of a leak (a leak of this week's game would correlate positively with
  `y_pts`). The player group is clean on T1 and T2 (section 5; job 4) and PFR is read with its one-week lag.
- K `a_ros_res`, `a_ros_res_n` (-0.158 -> -0.025), `a_ros_act` (+0.235 -> +0.132): a kicker's roster status in his
  team's last roster week (class roster_prev: week w - 1's weekly roster, published before Week w). Of 537
  labelled 2025 K rows, 29 were not active in that roster week (reserve list or other); they average 3.5-4.6 points
  (15 of the 29 played) against 8.0 for the active ones, so the correlation rests on those few rows, and a week
  older the status points at other rows. This is the expected decay of
  availability information, not hindsight (the own week's roster status is blocked by `BlockedField`).

**Null when a week staler (not scored), by construction:** the pre-game facts of the row's own week, which a row a
week staler cannot have: this week's injury report and everything built on it (`a_rep_*`, `a_nw_r_*`, `a_mate_*`,
`a_room_*`, `q_swap`, `t_ol_core_out`, `t_ol_core_q`), the row's own game from the schedule (`g_*`: lines, kickoff
slot, roof, surface, division, climate; `t_g_*`: the team's side of the line, rest, travel) and the head coach of the
row's game (`t_rb1_share_hc`, `_n`). All are class pregame, report or static, dated before kickoff; T1 (section 5)
checks they are dated so.

## 5. T1 on a real cached season, every group

`python3 scripts/dev/fs_store_report.py t1 2025` (the store's own checker, `features_store.truncation_check`, one
group at a time, on freshly executed group modules each side). 2025, every kickoff slot of Weeks 1, 2, 10 and 18: each slot's rows rebuilt from facts holding
only what that slot may see, compared with the full-season compute, every column. Facts load 49 s; 77
min in all (most of each group's time is the per-slot truncated facts); peak 4.58 GB.

| group | table | result | seconds |
|---|---|---|---|
| avail | pw | clean | 329 |
| cross | pw | clean | 315 |
| game | gm | clean | 320 |
| game_team | tw | clean | 291 |
| legacy | pw | clean | 297 |
| player | pw | clean | 386 |
| role | pw | clean | 285 |
| role_team | tw | clean | 295 |
| scheme_def | tw | clean | 297 |
| scheme_off | tw | clean | 293 |
| scheme_oracle | tw | clean | 310 |
| scheme_player | pw | clean | 314 |
| team | tw | clean | 326 |
| team_def | tw | clean | 291 |
| unplayed | pw | clean | 281 |

**Clean for every group, `legacy` included: no column of any group changes when the facts the row may not see are
removed.** T2 (poison) is not repeated here: on real data job 7 ran it for the scheme tw groups (2025 Weeks 1, 2, 4,
9, 13, 18, clean); every group runs it on the synthetic league (or its fixture) in the unit tests.

## 6. T6: champion parity, every season

`python3 scripts/fsg/champ.py parity 2020-2026` (reference: the champion's offline path, calibrate.load_rows +
own_model_eval.history_from_cache + own_model.add_fields at FIELDS_VERSION 13; store side built and read back
through features_store). Reference load 5 s.

| Season | Rows | Keys equal | Max abs diff | Cells compared | Store s | Reference s |
|---|---|---|---|---|---|---|
| 2020 | 7,424 | yes | 0.0 | 325,284 | 9.0 | 1.9 |
| 2021 | 8,607 | yes | 0.0 | 380,721 | 6.3 | 3.6 |
| 2022 | 8,599 | yes | 0.0 | 381,615 | 5.5 | 3.6 |
| 2023 | 8,336 | yes | 0.0 | 366,543 | 6.1 | 4.4 |
| 2024 | 8,293 | yes | 0.0 | 361,890 | 5.9 | 3.5 |
| 2025 | 8,524 | yes | 0.0 | 375,427 | 6.2 | 3.9 |
| 2026 | 4,577 | yes | 0.0 | 201,202 | 3.4 | 1.8 |

**Clean: 54,360 rows, every key equal, every input equal (max difference 0.0).** The cell counts are job 3's less
the QB rows' `vol` (no longer registered at QB; e.g. 2025: 376,331 -> 375,427, 904 champion QB rows).

## 7. Sizes and timings against the design (3.7, 3.8), and the real budget

| | Design | Built | Verdict |
|---|---|---|---|
| Size a season | about 6 MB (pw 550 columns) | 12.5-14.5 MB a full season (pw 1,840 columns, 8-9k rows) | **over, 2.4x**: the pw table has 3.4x the columns the design assumed (every metric at 7 windows, every source); values compress to about 0.9 bytes each |
| Size 2020-26 | 42 MB | 96 MB (pw 89, tw 3.5, gm 0.06, labels 0.9, manifest 2.8) | over, explained above |
| Facts, cold, per season | <= 3 min | 56-68 s for all of 2019-26 at once (every fact module's per-season cache warm; play-by-play passes 1-3 s a season cold, job 5) | met |
| Features per season | <= 4 min | 66-98 s | met |
| Whole history, cold | <= 45 min | 10.9 min (2020-26) | met |
| Peak memory | (3.7: readers load a season at a time) | build 2.88 GB; `matrix("WR", 2020-26, all 1,732 columns)` 2.46 GB for two copies (11) | fits a 7 GB runner |

**Restated budget (what Phase 3 and a CI runner need):**
- **Disk:** about 15 MB a full season for the built store (pw 14.5, tw 0.55, labels 0.13), about 100 MB for 2020-26
  with the manifest; plus the source files it is built from (nflverse play-by-play, participation, FTN, stats,
  snaps, injuries, rosters, PFR, NGS: about 0.85 GB in `.cache`) and the champion's row files.
- **Memory:** 3 GB for a build (the facts for 2019-26 are held once; `fs_build.build` frees each season's memo).
  A standard private-repo runner (7 GB) fits it; two builds in one process do not.
- **Time:** 11 min cold for 2020-26 on this machine (4 vCPU at 2.1 GHz, one core used); allow up to twice that
  on a runner (about 20 min cold) and about 2 min for a current-season refresh (facts load 1 min + one season's
  parts 70-100 s; every finished season is skipped as fresh).
- The design's "about 6 MB a season" cannot hold this store; the right figure is 15 MB, and it should not be
  committed to the repo (design Q3): rebuild it, or cache it as a CI artifact keyed on the registry hash.

## 8. The scheme estimate's quality (job 7)

Out of sample, 2023-25, 1,471 defense-weeks with 40+ labelled plays to date (`python3 scripts/fs_facts_scheme.py
quality 2023 2024 2025`):

| | R^2 | corr |
|---|---|---|
| `d_man_est` | 0.209 | 0.468 |
| `d_man_prior` | 0.193 | 0.451 |
| `d_sh1_est` | 0.132 | 0.401 |
| `d_sh1_prior` | 0.218 | 0.487 |

Walk-forward per season (each season's estimate fitted on the seasons before it, RIDGE 100; R^2 against the
season-to-date rate):

| season | rows | man est | man prior | man gain | sh1 est | sh1 prior | sh1 gain |
|---|---|---|---|---|---|---|---|
| 2020 | 456 | 0.370 | 0.447 | -0.076 | 0.267 | 0.266 | +0.001 |
| 2021 | 489 | 0.501 | 0.247 | +0.253 | 0.231 | 0.136 | +0.095 |
| 2022 | 486 | 0.327 | 0.146 | +0.182 | 0.396 | 0.446 | -0.051 |
| 2023 | 492 | 0.045 | 0.086 | -0.040 | 0.110 | 0.059 | +0.050 |
| 2024 | 487 | 0.265 | 0.226 | +0.039 | -0.058 | 0.109 | -0.167 |
| 2025 | 492 | 0.315 | 0.267 | +0.048 | 0.344 | 0.494 | -0.150 |

Plainly: no measured gain that survives selection. Man's +0.016 appears only at the chosen ridge; single-high loses
to its prior at every setting. Both are stored; `d_sh1_best` is the prior, `d_man_best` the estimate only when it
beat the prior walk-forward on the seasons before the row's (2022-26 from Week 2). 2026 has no participation, so
every 2026 scheme rate is carried and estimated (design 2.4); the coverage labels changed definition in 2023
(league man rate 29% -> 42% -> 49% -> 32%), so rates are relative to the same season's league.

## 9. Source weeks missing or late

`python3 scripts/dev/fs_store_report.py sources` (one facts load of 2020-26 with history: 68 s, 2.7 GB). Every
source below has every week of every season it covers, except as listed; "games short" compares each source's
game ids with the played games (`results`) week by week.

| Source | Seasons | Missing or late |
|---|---|---|
| nflverse play-by-play (role, def_game, scheme_pbp_def) | 2018/19-2026 | none; 2026 refreshed through Week 13 (stats' latest week). The cached file had stopped at Week 11 (job 5); `fs_facts_pbp` refetches when it lags the stats |
| `pbp_agg` (proe_team) | 2020-2026 | **2019 absent**: `t_proe_*_ps` null on 2020 rows (first season with a value 2021) |
| participation (scheme_part_*, scheme_oracle_def) | 2018-2025 | **2026 absent** (404 on 5 Dec 2026; the 2025 file came in February 2026). Every 2026 coverage/shell/personnel rate is last season's, carried by the play caller (design 2.4) |
| FTN charting (scheme_ftn_*) | 2022-2026 | **none before 2022** (`d_ftn_*`, `t_ftn_*`, `p_ftn_*` null 2020-21; `_ps` from 2023). Lag 1 week (2 on a short week) by design |
| PFR advanced (pass, rush, rec, def) | 2018-2026 | **2026 Week 13 not yet published** (Thursday's KC at LA, the one Week 13 game played): the lag1 class; a fresh history build is a week fresher than a live one would have been (job 2) |
| Next Gen Stats | 2019-2026 | games where no player qualified: passing 1 (2025 Wk 16 MIN-NYG), receiving 1 (2022 Wk 2 CHI-GB), rushing 15 (2019 Wks 9, 15, 16; 2020 Wks 1, 9; 2021 Wks 6, 16; 2022 Wks 3, 7, 8; 2023 Wk 15; 2024 Wks 3, 5, 12; 2026 Wk 7). NGS lists only qualifying players: rare events, not gaps |
| QBR (ESPN via nflverse) | 2019-2026 | none (cached file as it is; the live job refreshes it) |
| stats, snaps, injuries, rosters, usage_ep, depth, schedule, results, play callers, fixtures | 2019-2026 | none; 2026 through Week 13 (depth and fixtures to 18) |
| Sleeper stat lines (the labels) | 2020-2026 | **Week 1 of 2020, 2021 and 2022 were not cached** (review, 5 Dec 2026): `_sleeper_file` skipped them silently, so 0 of 1,946 Week 1 pw rows in those seasons had a label. Fetched from api.sleeper.app on 5 Dec 2026 and `lb_2020..2022` rewritten. Week 1 pw rows with a label: 2020 521 of 628, 2021 581/654, 2022 567/664 (2023-26: 562, 560, 570, 571; gradable, `y_played` 1: 478-489 every season). A stat file still missing now logs one warning per season naming each file (`fs_facts` logger; `test_missing_stat_file_is_loud`) |
| neutral pass rate 2019 | - | `proe_team` has no 2019 (above), so 2020's last-season pass rate over expected is null; the play-by-play role facts have 2019, so `t_neu_pass_rate_ps` exists for 2020 |

## 10. Deliberately not in the store

| Not stored | Why |
|---|---|
| Expert ranks (weekly, rest-of-season, preseason, dynasty) and anything derived (`om_rb_esh`) | Banned (owner, 5 Dec 2026); T5 checks names, sources and imports |
| Sleeper's projection | Benchmark only: `bm_{s}.jsonl.gz` via `fs_facts.write_benchmarks`, never a feature; `matrix()` refuses `bm_*` |
| The matrix's own number | A benchmark, as Sleeper's |
| Referee crews | No pre-kickoff source: games.csv fills `referee` after the game and nflverse `officials.csv` has no date per assignment (job 6 decision 5); history would know every crew and live none |
| Game-day inactives (the row's own week's roster status) | Known about 90 minutes before kickoff, after most builds; history has them for every row. The own week's roster record is blocked (`BlockedField`); the final injury report stands in |
| Sleeper statuses, depth charts and news | No history (Sleeper keeps none); the live rows read Sleeper's statuses through the merged report (job 9), the history rows cannot |
| Measured-this-season coverage (participation) | Published after the season (class `season_after`, known (s, 99)): null on every in-season row by construction, so not stored (scheme.py decision 2) |
| The oracle columns `d_oo_*` | Stored but `usable = false` (the row's own season's labels): a yardstick for the estimate, never an input |
| Betting player props | None free and dated |

## 11. The manifest, and how Phase 3 loads a matrix

**Manifest** (`.cache/fstore/manifest.json`, 2.8 MB: every feature's group, table, positions, sources, classes,
status_dependent, na_flag, usable, nullable, fill, legacy, source hash, first season, and non-null share per season
and position):
- **Registry hash** (`fs_live.registry_hash()`, every group's hash and every formula): `33c3263cc7de220f`.
- **Columns by table:** pw 1,848 (player 1,486, role 161, legacy 81, avail 76, scheme_player 37, cross 6,
  unplayed 1), tw 521 (team_def 209, team 141, role_team 60, scheme_def 57, scheme_off 31, game_team 16,
  scheme_oracle 7, unusable), gm 22 (game), x 7 formulas. Status-dependent: pw 57, tw 13. Unusable: the 7 oracle
  columns.
- **Group hashes** (first 12): avail 5a4d7af502d5, cross b1b0ce941387, game ff1dc41c2c58, game_team 5643b0772c71,
  legacy cf4d2316f987, player 2673b4bb7cc5, role 8f7e2c51dd92, role_team 7674c03aade1, scheme_def 1caf77e6ee9f,
  scheme_off fd25a8912828, scheme_oracle a3f50a595242, scheme_player b864d78fd5db, team 1cd9fcbe73cd, team_def
  f0a9fa1115df, unplayed 797c58b07e1f.
- **Facts stamp** (each part's `facts_through`): loader `fs_facts-1+complete-1+fs_role_pbp-1+fs_facts_game-1+fs_scheme-3`,
  plus each season's source stamps; sha256 of the 2026 parts' stamp `e74fb87bc4e1f588` (2025: `ee4fc4351978c137`).
- **Labels** `lb_2020..2026` (y_pts and its parts, from Sleeper's stat lines and the league's scoring); benchmarks
  are not written by this build (`fs_facts.write_benchmarks`, Phase 3).

**Loading a matrix.** Phase 3 reads features only through `features_store.matrix`:

```python
import sys; sys.path.insert(0, "scripts")
import features_store as FS
man = FS.load_manifest()
cols = [...]   # e.g. every usable column at WR: scripts/dev/fs_store_report.py usable_cols(man, "WR")
M = FS.matrix("WR", range(2020, 2027), cols, impute="fold_mean", train=lambda r: r["season"] < 2026, manifest=man)
# M["ids"]: season, week, pid, pos, team, opp, game_id, home, sleeper_id, in_champ; M["X"]: {column: list};
# M["cols"]: the columns plus each na-flagged column's __na indicator; M["fill"]: the training means.
y = FS.read_labels(range(2020, 2027), ["y_pts", "y_played"])   # joined on (season, week, pid); never an input
# Grade only what the champion grades (played true, actual set): y_played == 1 and y_pts not None. Some rows have
# y_pts = 0 with y_played = 0 (a stat line without a game played); they are not gradable rows.
graded = {}
for s, (ids, c) in y.items():
    for w, pid, pts, pl in zip(ids["week"], ids["pid"], c["y_pts"], c["y_played"]):
        if pl == 1 and pts is not None:
            graded[(s, w, pid)] = pts
```

**Worked example** (`python3 scripts/dev/fs_store_report.py wr`): WR, 2020-26, every usable column at WR (1,732:
pw 1,190, t_ 248, o_ 266, g_ 22, x_ 6): 20,969 rows. `impute="none"` 11.1 s; `impute="fold_mean"` with training rows
2020-25 15.5 s; peak 2.46 GB for the two matrices held at once (pure-Python lists; an offline reader converts each
column to a float32 array, about 145 MB for this one). No manifest column sets `na_flag`, so `fold_mean` adds no
`__na` indicators; Phase 3 adds missing-value indicators itself if a candidate wants them.

## 12. Notes for Phase 3

History rows and live rows differ in these ways (collected from every job's block in `foundation_status.md`); a
backtest on history overstates what a live build knows wherever they apply:

1. **Closing lines.** `spread`, `total`, `implied`, `opp_implied`, `li` (legacy) and the store's `g_*`/`t_g_*` lines
   are games.csv's closing lines; live reads the line of the moment. Built on them: `snap_x_imp`, `opp_x_imp`,
   `om_opp_x_imp`, `om_xpts_imp_q`, `om_xpts_imp_cq`, `om_k_imp2`, the K/DEF `model` column.
2. **As-played weather and roof** in the legacy columns `wind`, `cold` (as-played) and `dome` (a retractable roof's
   actual state): the champion's own train/serve difference, stored as it is for parity. The store's own `g_*`
   climate and roof columns never read the row's game (job 6).
3. **The final report is always there in history** (`a_report_final` 1 on history rows; no mid-week practice-only
   lines). Exception: a team-week whose final report lists nobody has no
   line to read, so it reads "not yet" (`a_report_final` 0, report columns null): 2020 Wk 1 MIN, 2022 Wks 2 and 12
   JAX and Wk 7 CHI, 2023 Wk 5 ATL, 2024 Wk 1 DEN (12-20 rows each). Live, job 9's merged report carries a
   team record, so an empty final report there reads as final; history and live differ on these rows (avail.py
   is job 8's file; not changed here). Live builds before Friday see mid-week lines and Sleeper's statuses (job 9 merges them).
   Recommended (job 8): score on the final report, and rebuild history with the view's cutoff at kickoff - 72 h to
   measure the live gap separately.
4. **PFR is a week fresher offline.** PFR is class lag1 (known the week after), and every history week has it; live,
   the newest week is often missing (2026 Week 13 is now). `pfr_blitz_dev` counts only team-weeks PFR has (job 7).
   `xfp`, `yac`, `broken`, `drops`, `rz`, `gl` (legacy) likewise always have last week in history.
5. **Play callers:** the list is dated kickoff - 24 h; at most about 75 team-game rows 2018-26 (the first game after
   each of 25 defensive and 50 offensive in-season changes) could carry a change not knowable before kickoff.
6. **Coverage labels shift by season** (participation's man rate 29% -> 42% -> 49% -> 32% around 2023): use rates
   relative to the season's league; 2026 has no participation (carried and estimated, section 8).
7. **The champion's rows end at calibrate's `LAST_WEEK`** (2026 Week 11). 2026 Weeks 12-13 are played and cached but
   not in the pw universe until that constant moves; the legacy group's hash folds in the row files, so moving it
   rebuilds every season's legacy part (about 2 s a season).
8. **`.cache/own_model_rows.json.gz` is stale** (FIELDS_VERSION 12, expert-rank fields inside): never use it as the
   champion. Phase 3 rebuilds the champion at FIELDS_VERSION 13 (T6 above is against that path) and checks
   `champ` = 0 and `champ_fs` to 1e-9 first.
9. **Known champion bug in `news.py`** (job 8): `news.News.features` looks back miss + 2 calendar weeks and reads the
   reserve flag only from week w - 1. 2025: 60 of 4,809 champion RB/WR/TE rows differ (49 healthy-scratch absences
   read as injuries, 11 reserve-list absences after a bye missed). The legacy `nw_r_inj` keeps the champion's value
   (parity); the store's `a_nw_r_inj` is the corrected one. `news.py` is unchanged (a sound-path test is owed).
10. **Legacy rounding:** `matrix.pack` rounds the champion's row inputs to 3 decimals in history; live
    (`champ.week_rows_live`) does not (T7, job 9: the only live/history differences, all in the legacy group).
11. **Week 1 rows** (`in_champ` = 0: every team's Week 1 roster at QB/RB/WR/TE, a kicker, the defense) have null
    legacy columns; the champion never had them.
12. **2026 tw and gm hold every scheduled week to 18**; weeks not yet played carry what was known then (lines only
    once published), so they read as partly null.
13. **Live-only flags** (`a_unplayed_before`, `p_role_pbp_missing_*`, `t_pbp_missing_*`) are 0 on every history row:
    a fit cannot learn them; they are for the runtime's warnings.
14. **One of each duplicate pair** (section 3): `o_sh1_best`/`o_sh1_prior` always; the PFR-count, snap-count and
    `p_pbp_adot` pairs at the positions listed. Trees don't care; a linear fit should drop one.
15. **Upkeep:** a new season's games abroad go in `game.NEUTRAL_INTL` when the schedule is published; QBR's cached
    file is read as it is (refresh it live); `fs_facts_game`'s `dr` stamp is now the latest week and game count, so
    a recomputed play-by-play aggregate of the same extent does not rebuild the parts (a change to def_rates' code
    should bump `fs_facts_game.VERSION`).
16. **Grading filter:** grade rows with `y_played == 1` and `y_pts` not null (section 11), as the champion does. The
    T9 screen (section 4, `scripts/dev/fs_store_report.py labels()`) still uses every row with `y_pts`; the change is
    two lines but that file is outside the store job's files, so it is owed in Phase 3.
17. **Efficiency and career columns are weaker in 2025-26 than 2020-24** (e.g. QB `p_comp_pct_h2` rho about 0.30 in
    2020-24 vs 0.09 in 2025-26; WR `p_pts_per_opp_c` 0.25 vs 0.12): drift to watch in a fit's season weights, not a leak.
18. **`a_depth_ord` is stronger from 2025,** when depth charts became dated snapshots (RB rho -0.42..-0.58 before, -0.70
    after); history reads the game-morning snapshot about 10 hours before kickoff. Point-in-time, not a leak; live
    builds earlier in the week see an older chart.
