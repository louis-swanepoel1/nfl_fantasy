# Full check after four graded weeks (2026 Weeks 13-16): median fit, TE blend, ranges, chance to play

29 Dec 2026 (SAST). Research and report only: no switch, model, export, params file or page changed. The owner decides (25 Dec 2026: "Watch and tell (Recommended)").

**In one line:** every adopted change this check covers still holds on the rolling origin (the TE blend on midweek builds included); the live-replay leg was not done as asked (no same-timestamp rebuild is possible from what is stored); two items are flagged as weakened for the owner (the card range's 80% band ran too wide before the 24 Dec spread change, and the TE blend is only level with own_model once own_model keeps its rank inputs); nothing reads reversed.

## Verdict table

Words as registered before any score (holds / weakened / reversed / not judged). + = the adopted change is better. 2026 is one season among six; its Weeks 13-16 stand beside 2021-25, never alone. Ledger columns are the 2026 ledger's rows (rostered players and shown free agents), Weeks 13-16.

| Change | Verdict | Rolling origin 2021-26, pooled | 2021-25 beside 2026 (Weeks 13-16 beside, never alone) | still_holds | Ledger 2026 Weeks 13-16 | Note |
|---|---|---|---|---|---|---|
| **Median fit, RB+WR+TE (the primary)** | **holds** | +0.45%, z +4.14; 6/6 seasons | 2021-25 +0.47%, z +3.79; 2026 +0.36%, z +1.73; 2021-25 Wk13-16 +0.61%, z +2.83; 2026 Wk13-16 +0.27%, z +0.69 (n 1058) | True | RB/WR/TE n 381; own_model median MAE 5.25 vs its mean 5.28 (+0.031, z +0.43); pick-right not split by fit on the ledger | Small-win path (2-SE fails only the 0.5% size floor). Adoption figure +0.37%, z 3.46. Close pairs 58.7% vs 58.2%. No season below z -2. |
| Median fit, RB | holds | +0.67%, z +3.19; 6/6 seasons | 2021-25 +0.73%, z +3.03; 2026 +0.34%, z +1.01; 2021-25 Wk13-16 +1.16%, z +2.54; 2026 Wk13-16 +0.40%, z +0.63 (n 305) | True | n 128; own_model median MAE 4.78 vs its mean 4.92 (+0.134, z +1.01) | Worst view returners z +1.41. Close pairs 59.2% vs 58.5%. |
| Median fit, WR | holds | +0.25%, z +1.77; 6/6 seasons | 2021-25 +0.25%, z +1.58; 2026 +0.22%, z +0.83; 2021-25 Wk13-16 +0.27%, z +0.91; 2026 Wk13-16 +0.22%, z +0.42 (n 513) | True | n 182; own_model median MAE 6.04 vs its mean 5.88 (-0.162, z -1.27) | Sound path; on the small-win path alone it is a watch-list result (z under 2). Worst view returners z -0.20. Close pairs 58.1% vs 57.8%. |
| Median fit, TE | holds | +0.67%, z +2.55; 4/6 seasons | 2021-25 +0.65%, z +2.19; 2026 +0.78%, z +1.43; 2021-25 Wk13-16 +0.60%, z +1.05; 2026 Wk13-16 +0.21%, z +0.21 (n 240) | True | n 71; own_model median MAE 4.09 vs its mean 4.43 (+0.338, z +2.78) | 4 of 6 seasons won. Worst view teammate out z +1.14; top 12 +0.09%, z +0.17. Close pairs 60.0% vs 59.7%. |
| TE blend, all rows (vs the store's rank-free own_model) | holds | +1.47%, z +5.66; 6/6 seasons | 2021-25 +1.25%, z +4.28; 2026 +2.53%, z +4.57; 2021-25 Wk13-16 +1.10%, z +2.03; 2026 Wk13-16 +2.99%, z +3.23 (n 240) | True | n 71; MAE 3.98 vs own_model 4.09 (+0.106, z +1.57); close pairs 57.8% vs 57.3% | Read from the training job's store, no refit, seeds none. Close pairs 60.2% vs 58.7%. |
| TE blend, top 12 | holds | +0.51%, z +1.11 (top 24 +0.96%, z +2.90) | season z -0.16 / -0.62 / -0.45 / +0.24 / +1.47 / +2.34 (2021..2026) | n/a (a view) | top 12 on the ledger: MAE 4.46 (n 38) | View z above -1. |
| TE blend, QB change | holds | +1.09%, z +1.29 (n 411; equal seasons z +1.14) | season z -0.12 / -0.46 / +1.56 / +1.42 / +0.36 / +0.56 | n/a (a view) | not split on the ledger | View z above -1. |
| TE blend, midweek builds (added by the PM review: `te_blend_midweek_refit`) | holds | Wednesday ship vs the store's champion +0.93%, z +2.94; 5/6 seasons | season z +1.83 / +0.11 / +1.76 / +0.86 / -0.27 / +2.77 (2021..2026); 2021-25 Wk13-16 +0.73%, z +1.07; 2026 Wk13-16 +3.19%, z +2.31 (n 240) | True | first publication 48+ h before kickoff: n 54, +0.065, z +1.13; frozen rows 48+ h: n 1 | Rank member refitted weekly, scored on the scrape a Wednesday build reads (96.1% of rows ranked, 99.7% fresh). Top 12 -0.36%, z -0.57; QB change z -0.19 (both above -1). Stale ranks cost -0.56% (z -3.32) against the fresh ship; vs the rank-free recipe +0.21%, z +1.13. Close pairs 60.3% vs 59.3%. Control not exact (below). Adoption reference +1.30% (z 4.5). |
| TE blend vs own_model as wired (extra cut, rank inputs on) | **weakened** | +0.00%, z +0.02; 3/6 seasons | 2021-25 -0.09%, z -0.32; 2026 +0.45%, z +0.82; 2021-25 Wk13-16 +0.38%, z +0.78; 2026 Wk13-16 +2.20%, z +2.36 (n 240) | False | n 71; MAE 3.98 vs own_model 4.09 (+0.106, z +1.57); close pairs 57.8% vs 57.3% | Level, not worse: QB-change rows -1.78%, z -1.69 put it in the weakened band; new team -4.44%, z -2.44. Registered after its two MAE levels were seen. Option card below. |
| Range on a card (refit, by position) | p10-p90 **weakened**; p25-p75 holds | ledger only | ledger only | n/a | n 556 played: inside p10-p90 85.1% (target 80), p25-p75 52.2% (target 50). RB 88.3% / 53.1%; WR 82.4% / 50.0%; K 92.3% / 55.8%; QB 81.8% / 52.7%; TE 87.3% / 56.3%; DEF 80.9% / 48.5% | Too wide at RB and K in Weeks 13-15; the one week under the 24 Dec spread change (Week 16) holds at RB, WR, DEF. No graded row yet under the 0.9-a-season table. Never 'reversed' from four weeks. |
| Chance to play (recalibration) | holds | ledger only | ledger only | n/a | Brier 0.0111 vs 0.0592 everyone-plays (n 591, z +6.30); after the pair (Week 16 only) 0.0059 vs 0.0531; first publication 0.0517 vs 0.0602 (z +1.03) | Frozen numbers are mostly published after inactives. The first-publication cut barely holds: left-over Out statuses on the Monday build (12 of 24 players given under 20% played). |
| Plays-hurt discount | not judged | ledger only | ledger only | n/a | 0 ledger rows store plays_hurt; listed players who played: actual minus healthy number +0.59 +- 0.82 (n 67; after the pair n 4) | Not gradable from the ledger as it is written today. |
| Watch rows: median 3+ under the mean | not judged (watch item, report only) | 252 rows (RB 136, WR 80, TE 36); median vs mean+shift: RB z +1.52, WR z +0.41, TE z -0.77 | 2026: RB 2, WR 8, TE 0 rows | n/a | own_model's median 3+ under on 21 of 381 rows (5.5%): MAE 6.43 vs mean 5.36, z -1.52; the served blend number on 4 rows | Few rows; no sign either way. Keep watching. |
| Live replay (Week 16 saved state, RB and TE) | **not done as asked** (descriptive only) | n/a | n/a | n/a | 92 rows: 12.0% identical to 0.05, mean abs difference 0.85; the 7 rows frozen before the next export reached main: mean abs 0.08, max 0.19 | Week 15 has no saved state. Differences trace to the rank member arriving, newer exports and late statuses (below). |

## Recommendations for the owner (nothing was changed)

No row reads reversed. Two read weakened:

**1. TE blend against own_model with its rank inputs (extra cut): recommended option, re-test.**
- The number: served TE blend vs own_model as wired +0.00%, z +0.02, 3 of 6 seasons; QB-change rows -1.78%, z -1.69, new-team rows -4.44%, z -2.44. Against the rank-free own_model (what the store calls the champion, and what the 6 Dec adoption compared with) it is +1.47%, z +5.66. On the 2026 ledger the TE blend is ahead: n 71; MAE 3.98 vs own_model 4.09 (+0.106, z +1.57); close pairs 57.8% vs 57.3%.
- Why it differs: own_model as it runs today still reads the expert-rank inputs (own_model.NEEDS is not empty; CLAUDE.md says it is). With ranks on both sides the blend adds nothing at TE; with ranks only in the blend it wins. Which own_model is the true fallback is the question.
- Options: **re-test** (recommended): register one primary, 'TE blend as served vs own_model as wired', with the QB-change and new-team views as targeted rows, on the training job's own frame (stage6 cuts, with triggered recency and q_swap, which this check's frame lacks). **Keep**: nothing to do; the blend is not worse pooled (z 0.0) and wins on this season's ledger. **Switch off**: `data/blend_switch.json` "TE": false; no blend-train push or retrain needed (the fallback is own_model); it would give up the ledger's +0.106 a row this season.

**2. Card range, p10-p90 band: recommended option, keep and re-check.**
- The number: 85.1% of actuals inside p10-p90 over Weeks 13-16 (target 80%; RB 88.3%, K 92.3%: too wide). The p25-p75 band holds (52.2%).
- The too-wide rows are mostly Weeks 13-15, before the card range spread went on (24 Dec 11:47 SAST). Week 16, the one graded week under it, holds at RB, WR and DEF. The 0.9-a-season table (29 Dec 08:36 SAST) has no graded row yet.
- Options: **keep** (recommended) and re-run `range_coverage_wk13_16` on Weeks 16-17 plus the wild-card week once graded. **Re-test**: the same diagnostic by params version at season end. **Switch off** is not on the table from four weeks (a ledger-only item never reads reversed); it would touch `data/range_params.json` only, no retrain.

**Also for the owner's eye (not verdicts):**
- WR on the 2026 ledger runs low: actual minus published +1.91 +- 0.51, and DEF +2.11 +- 0.61. Four weeks; a bias call needs more, but it is the largest signal in the ledger tables.
- Sleeper picks the better of two close players more often than we do at every position but QB (table below; no SE, pairs share players).
- The Monday build's chance to play: 12 of 24 players first published under 20% went on to play (a left-over Out from the week before). `returns.report_pending` is the rule that should catch these; worth a backlog look.
- `calibrate.LAST_WEEK` still says Week 12 for 2026 on main; any walk that does not set it stops there.

## What was registered, and when

- Registry `reports/registry/full_check_2026_wk16.jsonl`, idea `full_check_2026_wk16`, committed in a67d7353 before any score.
- **One primary, `median_fit_family`:** own_model as wired (median fit at RB, WR, TE; interp shift) against the same walk with mean fit + shift everywhere; RB+WR+TE rows together; rows rebuilt from raw; rolling origin 2021-26 through 2026 Week 16; paired MAE against actual fantasy points; SEs clustered by team-game; seasons pooled equally. Deterministic fits: no seeds.
- **13 diagnostics registered with it** (none can stand in for the primary): median_fit_RB, median_fit_WR, median_fit_TE, median_fit_player_season, te_blend_all, te_blend_top12, te_blend_qb_change, te_blend_midweek, ledger_grade_wk13_16, range_coverage_wk13_16, chance_brier_wk16, watch_rows_3_under, live_replay_one_week.
- **Two extra cuts, each registered primary=False before its paired score:** chance_brier_first_pub; te_blend_vs_wired_own_model (registered after its two MAE levels had been seen; said in its spec).
- Verdict words were fixed in the registry before scoring (2-SE/small-win: holds = still_holds true and no season under z -2; sound path: holds = pooled and every targeted view at z -1 or better and no season under z -2).

## Method and controls

- Rows: 57237 rebuilt now (data/training/rows_2020..2025.json.gz + .cache/matrix_rows_2026_02..16.json; every own_model field recomputed by own_model.add_fields from the stat history (history_from_cache)); FIELDS_VERSION 22. Graded RB/WR/TE rows: 24359.
- Controls: the no-change control scores exactly 0 at every position (True); a second walk equals the first (True); mean fit + shift equals the wired model at QB, K, DEF (True).
- TE blend: read from `origin/blend-train` 3776b85a (walk-forward store rebuilt from raw by the weekly training job; last week held 2026 Week 16). Nothing refitted; seed count none.
- Ledger: `origin/ledger` cdc7d849, Weeks [12, 13, 14, 15, 16] graded; Week 17 pending. It reconciles exactly with `reports/scorecard_2026.json` (True).
- protocol.verdict on the primary: adopt, small-win path; 2-SE path fails only on size (pooled gain under 0.5% of the error (0.45%)).

## Median fit, season by season (rolling origin)

MAE a = mean fit + shift, b = median fit as wired. z per season; a season blocks only under z -2.

### RB+WR+TE (primary): holds (still_holds True)

| Season | n | MAE a | MAE b | Gain | z | Close pairs b vs a |
|---|---|---|---|---|---|---|
| 2021 | 4205 | 4.6086 | 4.5677 | +0.89% | +2.60 | 58.0% vs 57.3% |
| 2022 | 4189 | 4.4226 | 4.3988 | +0.54% | +1.89 | 59.0% vs 58.3% |
| 2023 | 4100 | 4.2925 | 4.2744 | +0.42% | +1.68 | 59.1% vs 58.6% |
| 2024 | 3982 | 4.5186 | 4.5050 | +0.30% | +1.13 | 59.1% vs 58.9% |
| 2025 | 4107 | 4.5223 | 4.5139 | +0.19% | +0.85 | 58.3% vs 58.0% |
| 2026 | 3776 | 4.5600 | 4.5435 | +0.36% | +1.73 | 58.5% vs 58.3% |
| **Pooled (equal seasons)** | 24359 | 4.4874 | 4.4672 | +0.45% | +4.14 | 58.7% vs 58.2% |

### RB: holds (still_holds True)

| Season | n | MAE a | MAE b | Gain | z | Close pairs b vs a |
|---|---|---|---|---|---|---|
| 2021 | 1225 | 4.9550 | 4.8739 | +1.64% | +2.19 | 58.6% vs 56.5% |
| 2022 | 1295 | 4.5178 | 4.5018 | +0.35% | +0.66 | 60.1% vs 59.4% |
| 2023 | 1206 | 4.3691 | 4.3470 | +0.51% | +1.00 | 59.7% vs 59.0% |
| 2024 | 1177 | 4.6001 | 4.5767 | +0.51% | +1.19 | 59.0% vs 58.9% |
| 2025 | 1219 | 4.9500 | 4.9211 | +0.59% | +1.52 | 59.2% vs 58.8% |
| 2026 | 1071 | 4.7523 | 4.7360 | +0.34% | +1.01 | 58.8% vs 58.5% |
| **Pooled (equal seasons)** | 7193 | 4.6907 | 4.6594 | +0.67% | +3.19 | 59.2% vs 58.5% |

### WR: holds (still_holds True)

| Season | n | MAE a | MAE b | Gain | z | Close pairs b vs a |
|---|---|---|---|---|---|---|
| 2021 | 2065 | 4.7552 | 4.7506 | +0.10% | +0.26 | 57.4% vs 57.0% |
| 2022 | 1952 | 4.7818 | 4.7527 | +0.61% | +1.85 | 58.2% vs 57.4% |
| 2023 | 2027 | 4.5421 | 4.5353 | +0.15% | +0.45 | 58.7% vs 58.3% |
| 2024 | 1945 | 4.8161 | 4.7986 | +0.36% | +0.87 | 58.8% vs 58.5% |
| 2025 | 1978 | 4.5895 | 4.5889 | +0.01% | +0.04 | 57.6% vs 57.4% |
| 2026 | 1853 | 4.7964 | 4.7857 | +0.22% | +0.83 | 58.1% vs 58.0% |
| **Pooled (equal seasons)** | 11820 | 4.7135 | 4.7020 | +0.25% | +1.77 | 58.1% vs 57.8% |

### TE: holds (still_holds True)

| Season | n | MAE a | MAE b | Gain | z | Close pairs b vs a |
|---|---|---|---|---|---|---|
| 2021 | 915 | 3.8139 | 3.7449 | +1.81% | +2.14 | 59.6% vs 59.5% |
| 2022 | 942 | 3.5473 | 3.5241 | +0.65% | +0.90 | 60.1% vs 59.5% |
| 2023 | 867 | 3.6025 | 3.5633 | +1.09% | +1.88 | 60.2% vs 59.6% |
| 2024 | 860 | 3.7339 | 3.7428 | -0.24% | -0.41 | 60.6% vs 60.8% |
| 2025 | 910 | 3.8032 | 3.8052 | -0.05% | -0.10 | 59.6% vs 59.2% |
| 2026 | 852 | 3.8041 | 3.7746 | +0.78% | +1.43 | 59.7% vs 59.5% |
| **Pooled (equal seasons)** | 5346 | 3.7175 | 3.6925 | +0.67% | +2.55 | 60.0% vs 59.7% |

### Top rows a week

| Variant | Top 12 | Top 24 | Top 36 | Top 12 close pairs b vs a |
|---|---|---|---|---|
| RB+WR+TE | +0.47%, z +1.71 | +0.40%, z +2.14 | +0.44%, z +2.80 | 54.3% vs 54.2% |
| RB | +0.90%, z +1.86 | +0.63%, z +1.97 | +0.55%, z +2.08 | 53.1% vs 52.2% |
| WR | +0.35%, z +0.80 | +0.14%, z +0.49 | +0.27%, z +1.12 | 53.5% vs 54.0% |
| TE | +0.09%, z +0.17 | +0.47%, z +1.23 | +0.54%, z +1.71 | 56.3% vs 56.3% |

### Weeks 13-16: 2026 beside 2021-25

| Variant | 2021-25 Weeks 13-16 | 2021-25 season z | 2026 Weeks 13-16 | 2026 all weeks |
|---|---|---|---|---|
| RB+WR+TE | +0.61%, z +2.83 | -0.23 / +3.78 / +1.15 / +1.13 / +0.99 | +0.27%, z +0.69 (n 1058) | +0.36%, z +1.73 |
| RB | +1.16%, z +2.54 | -0.11 / +3.00 / +0.72 / +2.21 / +0.78 | +0.40%, z +0.63 (n 305) | +0.34%, z +1.01 |
| WR | +0.27%, z +0.91 | -0.18 / +2.52 / +0.59 / -0.66 / +0.58 | +0.22%, z +0.42 (n 513) | +0.22%, z +0.83 |
| TE | +0.60%, z +1.05 | -0.08 / +0.93 / +0.73 / +0.94 / +0.14 | +0.21%, z +0.21 (n 240) | +0.78%, z +1.43 |
| TE blend | +1.10%, z +2.03 | +1.62 / +1.05 / +0.85 / +0.82 / +0.03 | +2.99%, z +3.23 (n 240) | +2.53%, z +4.57 |
| TE blend vs wired own_model | +0.38%, z +0.78 | -0.51 / +0.80 / +0.38 / +0.42 / +0.57 | +2.20%, z +2.36 (n 240) | +0.45%, z +0.82 |

Four weeks alone decide nothing; the season guard needs 6 graded weeks.

### Event views (own_views), every variant

| Variant | qb change | teammate out | returner | new team |
|---|---|---|---|---|
| RB+WR+TE | +1.69%, z +4.08 (n 2246) | +0.51%, z +2.47 (n 7061) | +0.59%, z +1.34 (n 2795) | +1.24%, z +2.26 (n 1256) |
| RB | +2.64%, z +3.33 (n 748) | +0.60%, z +1.47 (n 2043) | +1.40%, z +1.41 (n 743) | +2.09%, z +1.91 (n 368) |
| WR | +0.65%, z +1.40 (n 1087) | +0.41%, z +1.62 (n 3436) | -0.11%, z -0.20 (n 1285) | +0.48%, z +0.72 (n 650) |
| TE | +2.79%, z +2.78 (n 411) | +0.60%, z +1.14 (n 1582) | +1.21%, z +1.38 (n 767) | +2.28%, z +1.31 (n 238) |
| TE blend | +1.09%, z +1.29 (n 411) | +0.63%, z +1.35 (n 1582) | +3.43%, z +3.44 (n 767) | +4.55%, z +2.65 (n 238) |
| TE blend vs wired own_model | -1.78%, z -1.69 (n 411) | -0.31%, z -0.72 (n 1582) | -0.21%, z -0.20 (n 767) | -4.44%, z -2.44 (n 238) |

Season z of each view, 2021..2026:

| Variant | qb change | teammate out | returner | new team |
|---|---|---|---|---|
| RB+WR+TE | +1.89 / +2.43 / +2.05 / +1.46 / -0.43 / +2.39 | +1.18 / +1.37 / +0.54 / +1.13 / +1.11 / +0.54 | +0.94 / +1.68 / +0.48 / -0.72 / -0.74 / +1.25 | +2.38 / +1.51 / +0.81 / +0.19 / +0.03 / -0.31 |
| RB | +1.82 / +1.55 / +1.93 / +1.21 / -0.06 / +1.45 | +0.74 / +1.33 / -0.74 / +0.59 / +0.50 / +1.22 | +1.32 / -0.13 / +1.07 / -0.28 / +1.35 / -0.13 | +1.65 / +1.16 / +0.74 / +0.13 / +1.05 / -0.63 |
| WR | +0.71 / +1.38 / -0.04 / +0.05 / -0.45 / +1.34 | +1.11 / +1.02 / -0.14 / +0.89 / +0.50 / +0.38 | +0.17 / +1.39 / -1.91 / -0.54 / -1.28 / +1.26 | +0.13 / +1.14 / +0.46 / +0.93 / -1.34 / +0.07 |
| TE | +1.01 / +0.91 / +2.31 / +1.16 / -0.32 / +1.63 | +0.10 / +0.01 / +2.38 / +0.34 / +1.00 / -0.49 | -0.23 / +2.15 / +1.80 / -0.37 / -0.64 / +0.77 | +2.93 / +0.25 / +0.10 / -1.81 / +1.21 / +0.02 |
| TE blend | -0.12 / -0.46 / +1.56 / +1.42 / +0.36 / +0.56 | -0.22 / +0.06 / +0.76 / -0.58 / +0.98 / +2.96 | +2.03 / +0.33 / +2.88 / +0.49 / +1.95 / +1.19 | +1.31 / +0.06 / +0.58 / +0.96 / +3.93 / +1.12 |
| TE blend vs wired own_model | -1.30 / -1.41 / +1.19 / -1.48 / -0.26 / -0.78 | +0.15 / +0.84 / -1.40 / -2.09 / -1.04 / +1.44 | -0.59 / -0.23 / +1.46 / +0.48 / -0.56 / -0.46 | -0.65 / -1.02 / -0.50 / -1.45 / -1.33 / -1.56 |

### Player-season view (report only)

Top and bottom 10% of player-season residuals; late gain = the median fit's change in late-season miss on that decile (negative = the median fit is slower to catch up).

| Variant | Over-predicted decile: late gain (z) | Under-predicted decile: late gain (z) |
|---|---|---|
| family | -0.205 (-4.24) | -0.007 (-0.18) |
| RB | -0.294 (-3.50) | -0.132 (-1.72) |
| WR | -0.164 (-2.37) | -0.046 (-0.87) |
| TE | -0.144 (-1.19) | +0.222 (+2.78) |

The median fit is closer on the typical row but catches up more slowly on the players it over-predicts most (family z -4.2). A view, never a path condition; noted for the model backlog.

## TE blend (training job's store, no refit)

### Served TE number vs the store's champion (rank-free own_model): holds (still_holds True)

| Season | n | MAE a | MAE b | Gain | z | Close pairs b vs a |
|---|---|---|---|---|---|---|
| 2021 | 915 | 3.8053 | 3.7569 | +1.27% | +1.65 | 59.8% vs 58.3% |
| 2022 | 942 | 3.5311 | 3.5064 | +0.70% | +1.02 | 61.0% vs 59.7% |
| 2023 | 867 | 3.6346 | 3.5827 | +1.43% | +2.41 | 60.9% vs 58.2% |
| 2024 | 860 | 3.8125 | 3.7592 | +1.40% | +2.24 | 61.2% vs 60.0% |
| 2025 | 910 | 3.8447 | 3.7909 | +1.40% | +2.50 | 58.5% vs 57.2% |
| 2026 | 852 | 3.8555 | 3.7578 | +2.53% | +4.57 | 59.8% vs 58.6% |
| **Pooled (equal seasons)** | 5346 | 3.7473 | 3.6923 | +1.47% | +5.66 | 60.2% vs 58.7% |

### Extra cut: served TE number vs own_model as wired (rank inputs on): weakened (still_holds False; that flag is the 2-SE-path reading, pooled z is above -1)

| Season | n | MAE a | MAE b | Gain | z | Close pairs b vs a |
|---|---|---|---|---|---|---|
| 2021 | 915 | 3.7449 | 3.7569 | -0.32% | -0.43 | 59.8% vs 59.5% |
| 2022 | 942 | 3.5241 | 3.5064 | +0.50% | +0.98 | 61.0% vs 60.4% |
| 2023 | 867 | 3.5633 | 3.5827 | -0.54% | -0.98 | 60.9% vs 60.8% |
| 2024 | 860 | 3.7428 | 3.7592 | -0.44% | -0.74 | 61.2% vs 60.9% |
| 2025 | 910 | 3.8052 | 3.7909 | +0.38% | +0.70 | 58.6% vs 59.6% |
| 2026 | 852 | 3.7746 | 3.7578 | +0.45% | +0.82 | 59.8% vs 59.4% |
| **Pooled (equal seasons)** | 5346 | 3.6925 | 3.6923 | +0.00% | +0.02 | 60.2% vs 60.1% |

| Other arm | Pooled | Season z 2021..2026 |
|---|---|---|
| recipe and shift only vs champion | +1.47%, z +5.12 | +2.31 / +0.59 / +2.20 / +1.98 / +1.78 / +3.91 |
| rank free E6 shift vs champion | +0.72%, z +2.83 | +1.17 / +0.12 / +1.05 / +1.04 / +1.14 / +2.68 |
| served vs rank free E6 shift | +0.75%, z +4.01 | +0.57 / +1.16 / +1.94 / +2.21 / +2.27 / +2.69 |
| ranked rows only served vs champion | +1.46%, z +5.64 | +1.65 / +1.00 / +2.43 / +2.24 / +2.44 / +4.57 |
| top 12 (served vs champion) | +0.51%, z +1.11 | -0.16 / -0.62 / -0.45 / +0.24 / +1.47 / +2.34 |
| top 24 | +0.96%, z +2.90 | +0.74 / +0.11 / +0.91 / +0.28 / +2.18 / +3.04 |
| QB change | +1.09%, z +1.29 | -0.12 / -0.46 / +1.56 / +1.42 / +0.36 / +0.56 |

- **Midweek builds: holds (added by the PM review, `te_blend_midweek_refit`, registered in 37dfb7db before its score).** The first pass left this leg out because the registered `te_blend_midweek` said "do not refit". The new variant repeats `reports/foundation_wirein.md` "Midweek (Wednesday) ranks, TE" on this check's frame: the rank member (a LAD line on the weekly rank, deterministic, no seeds) is refitted each week on the fresh ranks of the rows before it, then scored on the scrape a Wednesday build reads; the other members are the store's series.

| Wednesday ship against | Pooled | Seasons 2021..2026 (z) |
|---|---|---|
| the store's champion (the word) | +0.93%, z +2.94, MAE 3.7473 -> 3.7126, n 5346; 5/6 won; still_holds True | +1.83 / +0.11 / +1.76 / +0.86 / -0.27 / +2.77 |
| the rank-free recipe (E6 + shift) | +0.21%, z +1.13 | +1.83 / +0.01 / +1.61 / +0.06 / -1.65 / +1.31 |
| the fresh ship (cost of a stale scrape) | -0.56%, z -3.32 | -1.10 / -1.01 / -0.40 / -1.57 / -2.90 / -0.90 |
| top 12 a week, vs champion | -0.36%, z -0.57 (top 24 +0.63%, z +1.41) | |
| top 12 a week, vs E6 + shift | -0.22%, z -0.58 | +0.17 / -0.82 / +0.79 / -0.49 / -1.51 / +0.58 |
| QB-change rows, vs champion | -0.29%, z -0.19 (n 411) | |
| Weeks 13-16, vs champion | 2021-25 +0.73%, z +1.07 (n 1152) beside 2026 +3.19%, z +2.31 (n 240) | |

  - Pick-right on close pairs: 60.3% vs the champion's 59.3% on the same 69,031 pairs (no SE).
  - Reading: a Wednesday build still beats the champion, by about two thirds of the fresh gain (+0.93% against +1.47%). Among the top 12 and on QB-change rows it is level, not better. Against the rank-free recipe the stale rank member adds little (z 1.1; it was +0.37%, z 2.2 at adoption) and 2025 went against it (z -1.65). Nothing here is below the registered bars.
  - **Control, not exact:** the refit on fresh ranks differs from the store's rank member by 0.10 points on average (70% of rows within 0.05, largest 4.70), because this check's rows are not the training job's matrices. As registered for that case, the number used is the store's member plus the refit's Wednesday-minus-fresh difference, so the fit mismatch cancels to first order. The other two controls are exact (R3 rebuilt from its members: 0.0; the fresh ship rebuilt: 0.0). No lean, high-line lift or triggered recency (recipe and shift only, as the adoption test). File `reports/full_check_2026_wk16_midweek.json`.
- Ledger 2026 instead: frozen TE rows published 48+ hours before kickoff n 1 (decides nothing); first publications 48+ hours before kickoff n 54: blend MAE 4.38 vs own_model 4.45 (+0.065, z +1.13).
- Unranked TE rows only (served vs champion): n 14 over 4 seasons, no SE: not judged.
- Not modelled in this frame: triggered recency (TRIGGER_RECENT_W 0.10 at TE): needs the feature store's expected-points columns; q_swap in the QB-change lean (not on the rebuilt rows; qb_good_delta and om_newqb are); the shift's earlier rows are the frame's graded weeks 2-17 (the job also counts Week 18 rows it holds).

## Ledger grading, 2026

Benchmark only: Sleeper's projection never feeds a page number. Rows are players the ledger holds a pre-kickoff publication for (rostered players and free agents a board showed), not the whole NFL. Weeks 12-13 are the owner's board only, so the season figure is nearly Weeks 14-16.

**Plain caveat:** from Week 14 every RB/WR/TE row is own_fit median and served by the blend, so the own_fit and recipe splits coincide with position. The only real contrasts are the paired ones on the same row: served number vs own_model's (blend_vs_own), vs its mean, vs Sleeper.

### Weeks 13-16

| Position | n | MAE ours | MAE Sleeper | z (+ = ours better) | Close-pair pick-right, ours vs Sleeper | Bias (actual - published) | Share scored under |
|---|---|---|---|---|---|---|---|
| All | 591 | 5.03 | 5.02 | -0.12 | 55.7% vs 58.1% (4787 pairs) | +1.09 +- 0.28 | 45.1% |
| RB/WR/TE | 414 | 4.87 | 4.85 | -0.23 | 57.0% vs 59.5% (3689 pairs) | +1.14 +- 0.28 | 46.2% |
| QB | 56 | 7.86 | 8.18 | +1.36 | 51.4% vs 45.2% (210 pairs) | +0.44 +- 1.56 | 49.1% |
| RB | 142 | 4.37 | 4.27 | -0.37 | 57.7% vs 59.3% (974 pairs) | +0.67 +- 0.43 | 47.7% |
| WR | 196 | 5.67 | 5.49 | -0.97 | 56.7% vs 59.1% (2333 pairs) | +1.91 +- 0.51 | 43.4% |
| TE | 76 | 3.77 | 4.25 | +1.89 | 57.3% vs 62.8% (382 pairs) | +0.06 +- 0.45 | 50.7% |
| K | 53 | 3.33 | 3.42 | +0.72 | 47.3% vs 51.5% (405 pairs) | +0.07 +- 0.60 | 42.3% |
| DEF | 68 | 5.02 | 4.76 | -1.21 | 54.1% vs 58.1% (483 pairs) | +2.11 +- 0.61 | 38.2% |

### Season so far (Weeks 12-16)

| Position | n | MAE ours | MAE Sleeper | z (+ = ours better) | Close-pair pick-right, ours vs Sleeper | Bias (actual - published) | Share scored under |
|---|---|---|---|---|---|---|---|
| All | 607 | 5.11 | 5.12 | +0.02 | 55.7% vs 58.1% (4799 pairs) | +1.11 +- 0.28 | 45.3% |
| RB/WR/TE | 424 | 4.98 | 4.96 | -0.25 | 57.0% vs 59.6% (3699 pairs) | +1.20 +- 0.28 | 46.3% |
| QB | 58 | 7.87 | 8.29 | +1.69 | 51.4% vs 45.2% (210 pairs) | +0.30 +- 1.52 | 49.1% |
| RB | 144 | 4.38 | 4.29 | -0.33 | 57.6% vs 59.3% (975 pairs) | +0.60 +- 0.43 | 47.7% |
| WR | 201 | 5.91 | 5.73 | -1.03 | 56.7% vs 59.1% (2341 pairs) | +2.07 +- 0.53 | 43.9% |
| TE | 79 | 3.69 | 4.20 | +1.88 | 57.4% vs 62.9% (383 pairs) | +0.07 +- 0.44 | 50.0% |
| K | 54 | 3.28 | 3.36 | +0.75 | 47.3% vs 51.5% (405 pairs) | +0.08 +- 0.59 | 41.5% |
| DEF | 71 | 5.04 | 4.81 | -1.10 | 54.1% vs 58.0% (485 pairs) | +2.00 +- 0.60 | 39.4% |

### Top rows of the ledger, Weeks 13-16

| Position | Rows | n | MAE ours | MAE Sleeper | z | Close pairs ours vs Sleeper |
|---|---|---|---|---|---|---|
| QB | top 12 | 35 | 9.05 | 9.48 | +1.43 | 51.7% vs 43.8% |
| QB | top 24 | 55 | 8.00 | 8.33 | +1.36 | 51.4% vs 45.2% |
| QB | top 36 | 56 | 7.86 | 8.18 | +1.36 | 51.4% vs 45.2% |
| RB | top 12 | 38 | 4.98 | 4.84 | -0.31 | 57.8% vs 66.3% |
| RB | top 24 | 69 | 5.02 | 5.12 | +0.33 | 63.0% vs 60.9% |
| RB | top 36 | 93 | 4.88 | 4.79 | -0.34 | 52.4% vs 57.1% |
| WR | top 12 | 41 | 9.16 | 8.74 | -0.91 | 40.5% vs 43.5% |
| WR | top 24 | 77 | 7.27 | 7.06 | -0.66 | 56.7% vs 55.1% |
| WR | top 36 | 101 | 7.31 | 7.11 | -0.70 | 57.9% vs 57.9% |
| TE | top 12 | 38 | 4.46 | 5.13 | +1.54 | 58.7% vs 65.1% |
| TE | top 24 | 62 | 4.36 | 4.82 | +1.59 | 56.1% vs 61.9% |
| TE | top 36 | 76 | 3.77 | 4.25 | +1.89 | 57.3% vs 62.8% |

### Blend vs own_model on the same rows (played), Weeks 13-16

| Cut | n | MAE blend | MAE own_model | Gain | z | Close pairs blend vs own_model |
|---|---|---|---|---|---|---|
| All | 381 | 5.20 | 5.25 | +0.053 | +1.44 | 56.5% vs 54.7% |
| RB | 128 | 4.75 | 4.78 | +0.034 | +0.71 | 58.0% vs 56.7% |
| WR | 182 | 5.99 | 6.04 | +0.046 | +0.61 | 55.7% vs 53.5% |
| TE | 71 | 3.98 | 4.09 | +0.106 | +1.57 | 57.8% vs 57.3% |
| recipe E3+s | 15 | 4.30 | 4.55 | +0.253 | +1.19 | 52.2% vs 43.5% |
| recipe E4+s | 27 | 6.30 | 6.49 | +0.193 | +0.94 | 42.6% vs 44.1% |
| recipe R3+s | 339 | 5.15 | 5.19 | +0.033 | +0.88 | 56.8% vs 55.2% |
| Week 13 | 8 | 7.00 | 7.07 | +0.075 | +0.12 | 25.0% vs 50.0% |
| Week 14 | 52 | 5.19 | 5.10 | -0.092 | -0.71 | 64.8% vs 61.0% |
| Week 15 | 162 | 5.27 | 5.29 | +0.026 | +0.71 | 56.0% vs 54.8% |
| Week 16 | 159 | 5.04 | 5.17 | +0.127 | +2.24 | 56.1% vs 53.9% |

The WR rows on the rank-free recipe (E4+s, mostly Week 16) are small and behind Sleeper (MAE 6.05 vs 5.07, z -1.8, close pairs 41% vs 69% on 68 pairs): a flag, not a finding.

## Range coverage (ledger, players who played)

Share of actual scores inside the published band; targets 80% and 50%. Registered rule: holds when the target is within 2 SE.

### Weeks 13-16

| Position | n | In p10-p90 | In p25-p75 | Below p10 | Above p90 |
|---|---|---|---|---|---|
| All | 556 | 85.1% +- 1.6% | 52.2% +- 2.3% | 6.8% | 8.1% |
| RB | 128 | 88.3% +- 2.4% | 53.1% +- 4.7% | 7.0% | 4.7% |
| WR | 182 | 82.4% +- 2.8% | 50.0% +- 3.1% | 6.0% | 11.5% |
| K | 52 | 92.3% +- 3.5% | 55.8% +- 6.3% | 3.8% | 3.8% |
| QB | 55 | 81.8% +- 5.3% | 52.7% +- 6.9% | 9.1% | 9.1% |
| TE | 71 | 87.3% +- 4.0% | 56.3% +- 6.2% | 9.9% | 2.8% |
| DEF | 68 | 80.9% +- 4.2% | 48.5% +- 6.0% | 5.9% | 13.2% |

### Params in force on main: v0 before PR 127 (refit 2dbf6131) (weeks [13, 14, 15])

| Position | n | In p10-p90 | In p25-p75 | Below p10 | Above p90 |
|---|---|---|---|---|---|
| All | 324 | 85.8% +- 2.3% | 52.8% +- 2.8% | 6.2% | 8.0% |
| RB | 73 | 90.4% +- 3.5% | 56.2% +- 5.3% | 5.5% | 4.1% |
| WR | 107 | 81.3% +- 4.0% | 48.6% +- 4.6% | 6.5% | 12.1% |
| K | 30 | 96.7% +- 3.3% | 63.3% +- 6.5% | 3.3% | 0.0% |
| QB | 35 | 77.1% +- 7.5% | 45.7% +- 8.3% | 8.6% | 14.3% |
| TE | 42 | 92.9% +- 4.0% | 59.5% +- 8.7% | 4.8% | 2.4% |
| DEF | 37 | 81.1% +- 5.9% | 48.6% +- 8.2% | 8.1% | 10.8% |

### Params in force on main: v1 refit on main, 23 Dec 19:07 SAST (PR 127, 6c874174)

No graded row yet.

### Params in force on main: v2 card range spread on, 24 Dec 11:47 SAST (PR 132, 4b5a5dd3) (weeks [16])

| Position | n | In p10-p90 | In p25-p75 | Below p10 | Above p90 |
|---|---|---|---|---|---|
| All | 232 | 84.1% +- 2.3% | 51.3% +- 3.9% | 7.8% | 8.2% |
| RB | 55 | 85.5% +- 3.4% | 49.1% +- 8.5% | 9.1% | 5.5% |
| WR | 75 | 84.0% +- 4.0% | 52.0% +- 3.8% | 5.3% | 10.7% |
| K | 22 | 86.4% +- 6.7% | 45.5% +- 11.3% | 4.5% | 9.1% |
| QB | 20 | 90.0% +- 6.4% | 65.0% +- 11.9% | 10.0% | 0.0% |
| TE | 29 | 79.3% +- 7.0% | 51.7% +- 8.6% | 17.2% | 3.4% |
| DEF | 31 | 80.6% +- 6.4% | 48.4% +- 9.0% | 3.2% | 16.1% |

### Params in force on main: v3 0.9-a-season range weights, 29 Dec 08:36 SAST (PR 164, c9c39aa9)

No graded row yet.

The registered split used commit times; builds read main, so merge times are the in-force split shown here (both are in the JSON).

## Chance to play (ledger)

| Cut | n | Did not play | Brier ours | Brier everyone-plays | z | Word |
|---|---|---|---|---|---|---|
| Frozen pre-kickoff, Weeks 13-16 | 591 | 35 | 0.0111 | 0.0592 | +6.30 | holds |
| before the pair (Weeks 13-15) | 346 | 22 | 0.0148 | 0.0636 | +4.79 | holds |
| after the pair (Week 16 only) | 245 | 13 | 0.0059 | 0.0531 | +4.00 | holds |
| listed players | 100 | 33 | 0.0441 | 0.3300 | +6.08 | holds |
| First publication of the week, Weeks 14-16 | 565 | 34 | 0.0517 | 0.0602 | +1.03 | holds |
| first publication, listed | 84 | 31 | 0.3107 | 0.3690 | +1.04 | holds |

Reliability (chance given vs share who played):

| Chance given | Frozen: n | Frozen: played | First publication: n | First publication: played |
|---|---|---|---|---|
| 0.0-0.2 | 31 | 0.0% | 24 | 50.0% |
| 0.2-0.4 | 1 | 100.0% | 1 | 100.0% |
| 0.4-0.6 | 4 | 75.0% | 7 | 28.6% |
| 0.6-0.8 | 14 | 100.0% | 32 | 75.0% |
| 0.8-1.0 | 541 | 99.4% | 501 | 98.2% |

- The pair (recalibrated chance + plays-hurt discount) reached main 23 Dec 21:42 SAST; it covers one graded week. The kicker layer reached main 24 Dec 11:46 SAST.
- Plays-hurt discount: not gradable (0 ledger rows store it). Report-only chance: 1 row carries it: not comparable.

## Watch rows: the median 3+ points under the mean

| Source | Position | Rows 3+ under | Share | Median vs the other number on those rows |
|---|---|---|---|---|
| Rolling origin 2021-26 | RB | 136 | 1.9% | +0.34 +- 0.22 (z +1.52) vs mean + shift |
| Rolling origin 2021-26 | WR | 80 | 0.7% | +0.11 +- 0.27 (z +0.41) vs mean + shift |
| Rolling origin 2021-26 | TE | 36 | 0.7% | -0.38 +- 0.49 (z -0.77) vs mean + shift |
| Ledger Weeks 13-16, own_model median vs its mean | RB | 9 | 7.0% | -1.19 +- 0.94 (z -1.27) |
| Ledger Weeks 13-16, own_model median vs its mean | WR | 12 | 6.6% | -0.97 +- 1.11 (z -0.88) |
| Ledger Weeks 13-16, own_model median vs its mean | TE | 0 | 0.0% | n/a |
| Ledger Weeks 13-16, own_model median vs its mean | RB+WR+TE | 21 | 5.5% | -1.07 +- 0.70 (z -1.52) |
| Ledger Weeks 13-16, served number vs its mean | RB | 2 | 1.6% | too few rows |
| Ledger Weeks 13-16, served number vs its mean | WR | 2 | 1.1% | too few rows |
| Ledger Weeks 13-16, served number vs its mean | TE | 0 | 0.0% | too few rows |
| Ledger Weeks 13-16, served number vs its mean | RB+WR+TE | 4 | 1.0% | too few rows |

At adoption the counts were RB 161, WR 92, TE 41. On the rolling origin the median is level or better on these rows; on the ledger's 21 rows it is behind, inside the noise (z -1.5). Too few rows to act on.

## Live replay of one graded week

- **Week 15 could not be replayed:** its saved build state (`.cache/blend_live_2026_15.json`) is not on this machine. Week 16 was used, as registered.
- **What was replayed** (`scripts/dev/fullcheck4/replay.py`, offline): the saved state of a full build at 24 Dec 17:28 SAST (member numbers and inputs for RB and TE), re-scored by today's `blend_live.finish` with the exports that build read (main at 0ad6b6c2, FIELDS_VERSION 19; the state's export hashes match exactly: {'RB': True, 'TE': True}), set beside the ledger's frozen pre-kickoff number for the same player.
- **WR: not replayed.** That build's WR had fallen back to own_model (`why: inputs`), so the state holds no WR rows. QB, K and DEF are not in a blend state: not replayed.
- **Not a same-timestamp rebuild:** the ledger keeps each player's first and last pre-kickoff publication, not one per build, and the state is from a local build, not a CI build. So the frozen number is 1-4 days later than the state for most rows. A full `build_board.py --replay` was not run: it needs the network, prices statuses from the nflverse report instead of Sleeper, and today's export (fitted for Week 17) would make the blend fall back for Week 16.

| Rows | n | Identical to 0.05 | Within 0.5 | Mean abs difference | Largest |
|---|---|---|---|---|---|
| RB: frozen publication | 61 | 9.8% | 42.6% | 1.10 | 6.57 |
| RB: frozen before the next export reached main (25 Dec 16:46 SAST) | 5 | 40.0% | 100.0% | 0.08 | 0.19 |
| RB: frozen after it | 56 | 7.1% | 37.5% | 1.19 | 6.57 |
| RB: same recipe published and rebuilt | 16 | 18.8% | 75.0% | 0.58 | 5.26 |
| RB: recipe differs | 45 | 6.7% | 31.1% | 1.29 | 6.57 |
| RB: before the line lean (median_raw) | 61 | 8.2% | 44.3% | 1.00 | 6.35 |
| RB: first publication of the week | 61 | 4.9% | 45.9% | 0.86 | 7.15 |
| TE: frozen publication | 31 | 16.1% | 71.0% | 0.35 | 1.62 |
| TE: frozen before the next export reached main (25 Dec 16:46 SAST) | 2 | 0.0% | 100.0% | 0.09 | 0.09 |
| TE: frozen after it | 29 | 17.2% | 69.0% | 0.37 | 1.62 |
| TE: same recipe published and rebuilt | 31 | 16.1% | 71.0% | 0.35 | 1.62 |
| TE: recipe differs | 0 | n/a | n/a | n/a | n/a |
| TE: before the line lean (median_raw) | 31 | 12.9% | 74.2% | 0.32 | 1.25 |
| TE: first publication of the week | 31 | 9.7% | 54.8% | 0.46 | 1.54 |
| all: frozen publication | 92 | 12.0% | 52.2% | 0.85 | 6.57 |
| all: frozen before the next export reached main (25 Dec 16:46 SAST) | 7 | 28.6% | 100.0% | 0.08 | 0.19 |
| all: frozen after it | 85 | 10.6% | 48.2% | 0.91 | 6.57 |
| all: same recipe published and rebuilt | 47 | 17.0% | 72.3% | 0.43 | 5.26 |
| all: recipe differs | 45 | 6.7% | 31.1% | 1.29 | 6.57 |
| all: before the line lean (median_raw) | 92 | 9.8% | 54.4% | 0.77 | 6.35 |
| all: first publication of the week | 92 | 6.5% | 48.9% | 0.72 | 7.15 |

The clean comparison is the 7 rows frozen before the next export reached main: all within 0.19 points (mean 0.08), the size of rounding to one decimal plus a small line move: on unchanged exports the saved state reproduces what was published. Everything later carries known changes, attributed here, not hidden:

- **The rank member arrived.** On the saved build every RB row ran the rank-free recipe (E3+s: the rank member is empty in the state, so no fresh weekly scrape was in on that build); 45 of 61 RB rows were published near kickoff on the ranked recipe (R3+s). Those rows differ by 1.29 on average; rows on the same recipe by 0.58 (RB) and 0.35 (TE).
- **Exports moved.** RB share split exports (FIELDS_VERSION 20) reached main 25 Dec 16:46 SAST; version 21 on 26 Dec 17:48 SAST; version 22 on 29 Dec 08:35 SAST (after Week 16).
- **Statuses and lines moved** between 24 Dec and kickoff.

Ten largest differences:

| Player | Published (frozen, SAST) | Rebuilt from the state | Difference | Cause |
|---|---|---|---|---|
| Bucky Irving (RB, TB) | 9.6 (27 Dec 18:54) | 16.17 | +6.57 | listed Out at publication (after the state was saved); recipe E3+s at the state, R3+s published (rank member in); export version 21 at publication (19 at the state) |
| Samaje Perine (RB, CIN) | 14.5 (26 Dec 22:32) | 8.14 | -6.36 | recipe E3+s at the state, R3+s published (rank member in); export version 21 at publication (19 at the state); line lean moved |
| Emanuel Wilson (RB, SEA) | 14.6 (26 Dec 02:00) | 9.34 | -5.26 | export version 20 at publication (19 at the state) |
| Brian Robinson Jr. (RB, ATL) | 11.7 (27 Dec 18:54) | 6.72 | -4.98 | recipe E3+s at the state, R3+s published (rank member in); export version 21 at publication (19 at the state); teammate Bijan Robinson listed Out by then |
| Bijan Robinson (RB, ATL) | 11.8 (27 Dec 18:54) | 14.78 | +2.98 | listed Out at publication (after the state was saved); recipe E3+s at the state, R3+s published (rank member in); export version 21 at publication (19 at the state) |
| Christian McCaffrey (RB, SF) | 23.3 (27 Dec 22:18) | 20.42 | -2.88 | recipe E3+s at the state, R3+s published (rank member in); export version 21 at publication (19 at the state) |
| Jahmyr Gibbs (RB, DET) | 30.5 (29 Dec 02:08) | 27.75 | -2.75 | recipe E3+s at the state, R3+s published (rank member in); export version 21 at publication (19 at the state); line lean moved |
| Rhamondre Stevenson (RB, NE) | 10.1 (27 Dec 18:54) | 12.25 | +2.15 | recipe E3+s at the state, R3+s published (rank member in); export version 21 at publication (19 at the state) |
| Sean Tucker (RB, TB) | 21.5 (27 Dec 18:54) | 19.53 | -1.97 | recipe E3+s at the state, R3+s published (rank member in); export version 21 at publication (19 at the state); teammate Bucky Irving listed Out by then |
| Gunnar Helm (TE, TEN) | 8.2 (27 Dec 22:18) | 6.58 | -1.62 | export version 21 at publication (19 at the state) |

Causes are read from the row (status, recipe, publication time, lean); the teammate notes for Tucker and B. Robinson come from the same table (Irving and Bijan Robinson listed Out at publication). Export versions are those on main at the publication time. Perine's and Wilson's jumps were not traced to a named input here; no difference was traced input by input.

## Every variant run

| Variant | Role | Result |
|---|---|---|
| median_fit_family | primary | +0.45%, z +4.14, 6/6 seasons: holds |
| median_fit_RB | diagnostic | +0.67%, z +3.19: holds |
| median_fit_WR | diagnostic | +0.25%, z +1.77: holds |
| median_fit_TE | diagnostic | +0.67%, z +2.55: holds |
| median_fit_player_season | diagnostic | report only (table above) |
| te_blend_all | diagnostic | +1.47%, z +5.66: holds |
| te_blend_top12 | diagnostic | +0.51%, z +1.11; top 24 +0.96%, z +2.90 |
| te_blend_qb_change | diagnostic | +1.09%, z +1.29 |
| te_blend_midweek | diagnostic | rolling origin not computed under its own spec (no refit); ledger split given |
| te_blend_midweek_refit | extra diagnostic (PM review, registered 37dfb7db before its score) | Wednesday ship vs champion +0.93%, z +2.94, 5/6: holds; top 12 z -0.57, QB change z -0.19; vs E6+shift z +1.13; vs fresh ship z -3.32 |
| te_blend_vs_wired_own_model | extra diagnostic | +0.00%, z +0.02: weakened (QB-change view) |
| ledger_grade_wk13_16 | diagnostic | descriptive (tables above) |
| range_coverage_wk13_16 | diagnostic | p10-p90 weakened, p25-p75 holds |
| chance_brier_wk16 | diagnostic | holds; plays-hurt and report-only parts not gradable (not stored on ledger rows) |
| chance_brier_first_pub | extra diagnostic | holds, barely (z +1.03) |
| watch_rows_3_under | diagnostic | report only (ledger and rolling) |
| live_replay_one_week | diagnostic | not done as asked: a re-score of one saved state (Week 16, RB and TE), 7 of 92 rows close in time to their publication; no same-timestamp rebuild |
| RB and WR blend store reads | optional, not registered | not run |

## How the fresh checker's two gaps were answered (PM review)

1. **The TE blend's midweek-builds leg was missing: closed.** `te_blend_midweek_refit` was registered (commit 37dfb7db) before scoring and run: Wednesday ship vs the store's champion +0.93%, z +2.94, 5 of 6 seasons, top 12 z -0.57, QB change z -0.19: holds. The TE blend's verdict now covers top 12, QB change and midweek builds. Caveat: the rank-member control is not exact on this frame (see the TE section).
2. **The live replay is not a rebuild at the publication's timestamp: open.** It cannot be made from what is stored (one saved state, no dated inputs). The verdict row now says "not done as asked". This leg of the full check remains unmet; the owner's question is whether to keep each build's state so the season-end check can do it.

The checker's re-run of the registered scorers matched every committed number (0 differing leaves in the rolling and ledger JSON).

## Limits

- The ledger holds rostered players and free agents a board showed, not the league; Weeks 12-13 are the owner's board only. Pick-right has no standard error (pairs share players).
- The play-chance pair covers about one graded week (Week 16); the card range spread one week; the 0.9-a-season range table none.
- TE blend: read from the training job's store, no refit, seed count none. The frame was rebuilt here from the store's series, without triggered recency or q_swap; the shift counts Weeks 2-17.
- 'From raw' means the training packs plus this season's matrix rows with every own_model field recomputed now; the packs' matrix columns were not re-derived from nflverse files.
- own_model as wired is not rank-free (own_model.NEEDS holds rank inputs); both arms of the primary carry them, so the median-fit comparison is unaffected.
- **The live-replay leg of the full check is not met.** What ran is a re-score of one local build's saved state (24 Dec 17:28 SAST) against publications mostly 1 to 4 days later, RB and TE only; 7 of 92 rows are close in time (mean abs 0.08, max 0.19). A rebuild at a publication's own timestamp needs the build's inputs as they were (Sleeper statuses, lines, the export in force); only the latest blend state is kept, and `build_board.py --replay` needs the network and today's export (fitted for Week 17) would fall back for Week 16. To make the next full check able to do it, each full build's blend state would have to be kept with the ledger publication (a build change, for the owner to decide).
- The midweek check's rank-member control is not exact on this frame (mean abs 0.10); the registered fallback (stored member plus the refit's Wednesday-minus-fresh difference) was used.
- The plays-hurt discount and the report-only chance cannot be graded until the ledger stores them on frozen rows.

## Owner decisions relied on

From `reports/owner_decisions.jsonl`:

- 24 Dec 2026: "Equal season, veto only if clearly worse (Recommended)": 2026 is one season among the others; a season blocks only when clearly worse.
- 25 Dec 2026: "Adopt as written (Recommended)": one season clearly worse is remembered with a guard, not a veto.
- 25 Dec 2026: "Keep seasons equal (Recommended)": seasons count equally.
- 25 Dec 2026: "Watch and tell (Recommended)": a flagged change is switched off only on the owner's word.
- 27 Dec 2026: "Harness: Build both (Recommended)": three seeds for retrained arms (none retrained here); the PR-ready check.
- 24 Dec 2026: "Switch all five on (Recommended)": card ranges on at all five positions.
- 28 Dec 2026: "Ranges only (Recommended)": 0.9-a-season weights for the card range only.
- 23 Dec 2026: "Add plays-hurt discount, then both (Recommended)" and "Review, then on (Recommended)": the play-chance pair, one switch, on after review (PR 128).
- 24 Dec 2026: "Switch on for K (Recommended)": kicker chance of playing on.
- 26 Dec 2026: "Do all three (Recommended)" and "Split it, rules unchanged (Recommended)": the decisions file; the rules split.

From CLAUDE.md (not in the decisions file):

- 3 Dec 2026: "we are graded on absolute error, so fit absolute error" (median fit at RB, WR, TE).
- 6 Dec 2026: "Turn it on across the board" (blend switch on at RB, WR, TE).

## Files

- `reports/full_check_2026_wk16_ledger.json`, `reports/full_check_2026_wk16_rolling.json`, `reports/full_check_2026_wk16_replay.json`; `reports/scorecard_2026.md`; registry `reports/registry/full_check_2026_wk16.jsonl`.
- `scripts/dev/fullcheck4/ledger.py`, `rolling.py`, `replay.py`, `midweek.py`; `reports/full_check_2026_wk16_midweek.json`.

## PR-ready check

`python3 scripts/dev/pr_ready.py --only tests.test_protocol tests.test_dev_tools` (29 Dec 2026):

```
gate: PASS | numpy: Ran 108 tests in 4.544s OK | no numpy: Ran 108 tests in 4.053s OK (skipped=4)
docs: PASS | missing lines and tokens: 0
merge: PASS | no conflicts with origin/main
```

Full `python3 scripts/dev/pr_ready.py` (every offline suite, 19 minutes):

```
gate: PASS | numpy: Ran 4576 tests in 578.493s OK (skipped=3) | no numpy: Ran 4576 tests in 550.207s OK (skipped=104)
docs: PASS | missing lines and tokens: 0
merge: PASS | no conflicts with origin/main
```

After the PM review's midweek addition, `python3 scripts/dev/pr_ready.py --only tests.test_protocol tests.test_dev_tools tests.test_ledger`:

```
gate: PASS | numpy: Ran 128 tests in 4.272s OK | no numpy: Ran 128 tests in 3.584s OK (skipped=4)
docs: PASS | missing lines and tokens: 0
merge: PASS | no conflicts with origin/main
```
