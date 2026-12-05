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

