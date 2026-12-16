# Why McConkey sits low: the served WR number, taken apart (16 Dec 2026)

**Owner, 16 Dec 2026:** "Mcckonkey as a drop is also a horrible call. I still believe he is projected too low. Why
haven't we fixed this?" After the healthy-games test failed (`reports/research_healthy_share.md`): "Keep off, look
elsewhere."

Code: `scripts/dev/mccgap/` (`case15.py` the case, `gap.py frame | bias | bias2 | test` the rolling-origin
tables, `cand.py` the candidate), `blend_model.level_shift_table`, `level_shift`, `spec_shift`,
`LEVEL_SHIFT_POS` (off), `train_blend.shift_table`; tests in `tests/test_wr_rank_member.py` (`LevelShift`,
`Training.test_level_tables_are_written_only_on_the_switch`). Registry: `reports/registry/mcconkey_gap_20261216.json`.
Earlier rounds: `research_mcconkey_douglas.md`, `wr_longview_review.md`, `research_return_points.md`,
`research_healthy_share.md`.

## Verdict

- **McConkey is not in a group we under-project.** On 13,331 graded WR rows (rolling origin, 2021-26, the served
  number), receivers with 25%+ of the targets over their last 4 games score above our number 51% of the time
  (z +0.5 to +0.9), a rising role 53% (z +1.0), a share input that lags his last 4 by 6+ points 53% (z +1.1), and a
  player who beat our number by 4+ a game over his last four 51%. None is beyond noise. His own number is low for
  reasons the history says are right on average: half a season of 12-49% snap games in his points line, and a
  team that throws 26 times.
- **What is systematic is small and is about every starter, not him:** the top 24 WR by our number score above it
  52.6% of the time (z +2.6, median miss +0.66), and rows served under 4 points only 46% (z -5.2). One constant
  median shift fits neither end. The starters' miss is concentrated in 2024 (+1.4) and 2026 (+1.8, 57% above).
- **Candidate (registered, one): the median shift read by level.** Sound path **passes**: pooled +0.05% (z +1.2),
  2026 +0.16% (z +1.7), targeted rows (top 24) +0.20% (z +1.9; 2026 +0.52%, z +2.0). It is not a 2-SE or a
  small-win result. **Wired behind a switch, off** (`blend_model.LEVEL_SHIFT_POS = ()`); a switch changes only on
  the owner's word. No store rebuild is needed: the table is built from the walk-forward series the store already
  holds, so nothing was built or pushed to `blend-train`.
- **It does not fix McConkey:** on would move his Week 15 number from 11.4 to about 11.6. The other 2.6 points to
  Sleeper are not in any group we can find; where Sleeper is 3+ above us the player scores above our number 56% of
  the time (z +6.0), which is information we lack (and Sleeper is never an input).

## 1. The case: McConkey, Week 15 v SF (build of 16 Dec 02:35 SAST)

How the 11.4 is made (WR export fitted on graded rows before Week 15):

| Step | Value | Note |
|---|---|---|
| Median-regression member | 12.06 | |
| Boosted-trees member | 11.02 | |
| Mean of the two | 11.54 | the WR recipe |
| Median shift | -0.14 | one constant for every WR (walk-forward, 13,331 rows) |
| Rank member | not served | the weekly scrape is 6 days old; the 3-day gate is closed until Friday. Open, the member reads about 13.0 at weight 0.175 and its own shift (-0.29): **11.5** |
| Line lean | 0.00 | LAC implied 20.0, inside the 3-point dead zone around 22 |
| QB-change lean, return lean | 0.00 / 0.01 | no QB change; return points 0.04 a game |
| **Served median** | **11.4** | |
| Mean | 12.4 | the unshifted number + the Base model's mean minus its median (+0.86): by design, not a bias. WR points are skewed, so the middle outcome sits under the average |
| Base model (fallback, the leans' target) | 13.1 | 1.7 above the Blend |
| Sleeper (benchmark) | 14.2 | |
| His last 4 games | 15.4 | 78% of snaps, 29.1% of targets |

Where he loses, against his last 4 and against Sleeper:

| Gap | Points | What it is |
|---|---|---|
| Last 4 (15.4) to the Base model (13.1) | -2.3 | regression every model applies: his peers' numbers sit 3.4 under their last 4 on average, he sits 4.0 under |
| Base model (13.1) to the Blend's members (11.5) | -1.6 | the Blend reads his season as it was: a 17.1% share input (the Base model's last 6 games, pro rata over every LAC player expected to play) and 4.4 expected targets, where the volume model has 26.6% and 8.9 |
| Median shift | -0.1 | |
| **Served (11.4) to Sleeper (14.2)** | **-2.8** | his peers average +0.7 (Nacua's 0.0 left out); only Smith-Njigba's gap is larger |

Against the WRs like him this week (top 24 by our number, 25%+ of the targets over the last 4 games). McConkey is
WR32 by our number, the only 25%+ receiver outside the top 24:

| Player | Last-4 share | Targets a game | Last-4 points | Snaps | Share input (Blend) | Expected targets: volume model / Blend input | Median regression | Trees | Unleaned | Lean | Base | Served | With the rank member (Fri-Mon) | Sleeper | Served - last 4 | Sleeper - served |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Ladd McConkey (LAC) | 29.1% | 7.5 | 15.4 | 78% | 17.1% | 8.9 / 4.4 | 12.06 | 11.02 | 11.41 | 0.01 | 13.13 | **11.4** | 11.5 | 14.2 | -4.0 | +2.8 |
| Puka Nacua (LA) | 37.8% | 12.0 | 24.2 | 91% | 33.1% | 12.1 / 8.4 | 21.98 | 21.06 | 21.39 | 0.14 | 19.58 | **21.1** | 17.8 | 0.0 | -3.1 | -21.1 |
| Ja'Marr Chase (CIN) | 34.4% | 11.2 | 13.7 | 89% | 25.3% | 11.4 / 8.3 | 21.63 | 19.68 | 20.52 | 0.25 | 22.52 | **21.0** | 20.0 | 19.6 | +7.3 | -1.5 |
| Jaxon Smith-Njigba (SEA) | 41.1% | 7.5 | 27.1 | 77% | 34.7% | 10.6 / 6.3 | 22.07 | 19.88 | 20.84 | 0.03 | 21.47 | **20.9** | 20.8 | 25.3 | -6.2 | +4.4 |
| CeeDee Lamb (DAL) | 32.1% | 11.0 | 23.2 | 84% | 27.9% | 10.8 / 9.6 | 19.12 | 19.21 | 19.03 | 0.00 | 19.69 | **19.0** | 15.8 | 19.4 | -4.2 | +0.3 |
| Justin Jefferson (MIN) | 37.4% | 13.8 | 23.6 | 88% | 30.9% | 12.9 / 11.4 | 18.13 | 16.26 | 17.06 | 0.00 | 16.37 | **17.1** | 17.0 | 19.4 | -6.5 | +2.3 |
| Amon-Ra St. Brown (DET) | 30.6% | 9.5 | 18.4 | 84% | 27.1% | 10.2 / 8.3 | 18.16 | 15.64 | 16.76 | 0.02 | 17.30 | **16.8** | 17.2 | 18.6 | -1.6 | +1.8 |
| Drake London (ATL) | 31.7% | 11.2 | 20.8 | 88% | 27.5% | 9.9 / 10.0 | 16.69 | 15.54 | 15.98 | 0.06 | 13.95 | **15.9** | 15.4 | 18.4 | -4.9 | +2.5 |
| Carnell Tate (TEN) | 26.8% | 8.5 | 20.4 | 92% | 25.5% | 8.9 / 8.1 | 17.19 | 14.73 | 15.82 | 0.00 | 16.67 | **15.8** | 15.6 | 15.4 | -4.6 | -0.4 |
| Zay Flowers (BAL) | 25.6% | 8.5 | 17.6 | 84% | 21.0% | 9.4 / 7.0 | 16.18 | 15.25 | 15.58 | 0.06 | 15.05 | **15.5** | 15.2 | 17.1 | -2.1 | +1.6 |
| Chris Olave (NO) | 33.3% | 11.0 | 17.4 | 86% | 25.5% | 9.1 / 8.2 | 16.14 | 14.09 | 14.98 | 0.06 | 14.74 | **15.0** | 14.6 | 13.7 | -2.4 | -1.2 |
| Tetairoa McMillan (CAR) | 25.2% | 7.8 | 18.6 | 84% | 20.7% | 8.2 / 6.4 | 15.26 | 14.64 | 14.81 | 0.06 | 15.80 | **14.9** | 14.5 | 16.7 | -3.7 | +1.9 |
| George Pickens (DAL) | 30.7% | 10.5 | 21.1 | 78% | 20.4% | 8.3 / 7.0 | 14.52 | 13.68 | 13.97 | 0.00 | 11.69 | **14.0** | 11.6 | 14.4 | -7.1 | +0.4 |
| Parker Washington (JAX) | 28.5% | 8.8 | 16.9 | 74% | 23.4% | 7.2 / 7.8 | 13.13 | 14.45 | 13.66 | 0.23 | 10.20 | **12.9** | 12.1 | 14.1 | -4.0 | +1.2 |
| Jakobi Meyers (JAX) | 32.4% | 11.2 | 16.4 | 85% | 24.3% | 6.8 / 8.1 | 12.39 | 12.42 | 12.27 | 0.00 | 9.63 | **12.3** | 12.1 | 8.3 | -4.1 | -4.0 |
| peers' mean (14) | 32.0% | 10.2 | 20.0 | 85% | 26.2% | 9.7 / 8.2 | 17.33 | 16.18 | 16.62 | 0.06 | 16.05 | **16.6** | | 15.7 | -3.4 | -0.8 |

"Share input" is `om_tsh_c`, his last 6 games' targets over the same for every teammate expected to play; LAC lists
13 players with targets and their usage sums to 36 a game against the 26 the team throws, so each share reads
about 30% low there (his 6.2 targets a game become 4.4 expected). The Blend is fitted on that input, so the
level is learned, but a team with more rotation than usual reads lower than it should.

**The Base model's inputs** (points against an average WR row; before its calibration and QB layer)

| Input | McConkey's value | McConkey | Peers' mean | McConkey - peers |
|---|---|---|---|---|
| om_shr | 10.5 | +2.26 | +6.20 | -3.93 |
| om_lead | 1 | +1.07 | +0.88 | +0.20 |
| om_b_kalo | 6.49 | +0.83 | +2.30 | -1.47 |
| om_b_kalo_ad | 6.49 | -0.73 | -2.05 | +1.32 |
| om_l2 | 17.6 | +0.73 | +1.09 | -0.36 |
| recent | 15.4 | -0.67 | -1.12 | +0.45 |
| depth1 | 1 | +0.63 | +0.42 | +0.20 |
| vol | 17.4 | +0.60 | +0.68 | -0.08 |
| om_ppg_prev | 11.5 | -0.44 | -1.05 | +0.61 |
| om_pick | 3.53 | +0.38 | +0.48 | -0.10 |
| om_xpts_imp_cq | 7.66 | +0.17 | +2.49 | -2.32 |
| om_t_form_hot_x | 0 | +0.23 | -0.98 | +1.21 |
| om_xpts_cq | 8.42 | -0.26 | -1.37 | +1.12 |
| om_t_form_hot | 0 | -0.18 | +0.51 | -0.69 |
| om_ntd | 8.25 | +0.34 | +0.95 | -0.61 |
| sum of every input | | +4.95 | +8.75 | -3.80 |

His season line (`om_shr` 10.5 a game, against the peers' 16) is the largest single input: -3.9 points against
them. It holds Weeks 2, 4 and 6 (6.5, 0.0 and 2.7 points on 46%, 34% and 12% of snaps).

**Family swaps**: McConkey's number when he takes a peer's values for one family (mean over the 14 peers; + = the family costs him against them)

| Input family | Median regression | Trees | Blend (mean of the two) |
|---|---|---|---|
| other | +1.93 | +2.20 | +2.06 |
| usage:short | +1.04 | +0.66 | +0.85 |
| usage:season | +0.89 | +0.53 | +0.71 |
| availability | -0.97 | -0.15 | -0.56 |
| efficiency:short | +0.60 | +0.17 | +0.38 |
| qb | +0.48 | +0.27 | +0.38 |
| team | +0.33 | +0.28 | +0.30 |
| points:career | +0.41 | +0.11 | +0.26 |
| usage:none | -0.19 | +0.71 | +0.26 |
| opponent | -0.32 | -0.04 | -0.18 |
| usage:prior | +0.11 | +0.22 | +0.16 |
| efficiency:season | +0.28 | +0.01 | +0.15 |
| points:prior | +0.17 | +0.10 | +0.14 |
| points:season | +0.18 | +0.08 | +0.13 |
| lines | +0.11 | +0.09 | +0.10 |
| talent_static | +0.17 | +0.04 | +0.10 |
| points:short | +0.10 | +0.10 | +0.10 |
| usage:career | -0.21 | +0.09 | -0.06 |
| weather | -0.04 | -0.07 | -0.06 |
| efficiency:prior | +0.13 | -0.04 | +0.05 |
| efficiency:career | +0.06 | +0.01 | +0.03 |
| efficiency:none | +0.01 | +0.00 | +0.01 |
| sum of the swaps | +5.28 | +5.36 | +5.32 |
| peers' mean - McConkey | +5.26 | +5.16 | +5.21 |

**Median regression, largestsingle inputs against the peers** (+ = costs him)

| Column | family | McConkey | Peers' mean | His points | Peers' points | Peers - him |
|---|---|---|---|---|---|---|
| p_fantasy_points_ppr_c | points:career | 12.7 | 16.4 | +0.51 | +0.86 | +0.35 |
| vacated | usage:none | 3.94 | 1.16 | +0.29 | +0.07 | -0.23 |
| p_fantasy_points_ppr_ps | points:prior | 11.3 | 16.2 | +0.13 | +0.30 | +0.17 |
| p_lvl_top | other | 0 | 5.62 | -0.02 | +0.14 | +0.16 |
| p_lvl_hiue | other | 0 | 0.857 | -0.03 | +0.12 | +0.15 |
| a_room_best_sev | availability | 3 | 0.714 | +0.16 | +0.02 | -0.15 |
| a_ret_gpts | availability | -11.1 | -3.25 | +0.14 | +0.00 | -0.14 |
| a_ret_gsnap | availability | -0.218 | -0.0462 | +0.13 | +0.00 | -0.13 |
| a_ret_since | availability | 4 | 2 | +0.14 | +0.01 | -0.13 |
| om_pick | talent_static | 3.53 | 3.3 | +0.46 | +0.57 | +0.12 |
| a_room_n | availability | 3 | 3.79 | +0.19 | +0.10 | -0.10 |
| p_lvl_pl_rel | other | 4.16 | 10.8 | +0.00 | +0.08 | +0.08 |
| p_ep_tgt_share_c | usage:career | 0.209 | 0.262 | -0.12 | -0.20 | -0.08 |
| t_prot_sack_rate_s | team | 0.111 | 0.059 | -0.07 | +0.01 | +0.08 |
| qd_x | availability | 0 | 1.55 | +0.03 | -0.05 | -0.08 |
| om_t_form_hot_x | team | 0 | 4.63 | +0.01 | -0.06 | -0.08 |
| qbq_x_tsh | qb | -0.00366 | 0.00965 | -0.02 | +0.05 | +0.08 |
| om_opp_x_imp | usage:none | 2.44 | 3.83 | +0.05 | +0.12 | +0.08 |
| om_xpts_imp_cq | lines | 10.6 | 18.8 | +0.03 | +0.11 | +0.07 |
| a_room_act_sh | availability | 0.258 | 0.333 | +0.24 | +0.16 | -0.07 |
| p_receiving_yards_after_catch_h4 | efficiency:short | 16.9 | 33.4 | +0.02 | +0.10 | +0.07 |
| o_dr_sack_ps | opponent | -0.48 | 0.0236 | +0.07 | -0.00 | -0.07 |

"other" is the level family (his proven level, career and last season's points): the peers are proven WR1s. The
usage families cost him 1.6 together, the QB 0.4, last season's and career points 0.4.

His own 2026 rows (week, served, Base, Sleeper, scored, cut-short games in his last 6 / season, how far his full
games sit over his season line):

| Week | Served | Base | Sleeper | Scored | Cut short: last 6 / season | Full games over season line |
|---|---|---|---|---|---|---|
| 2 | 10.3 | 12.2 | 13.8 | 6.5 | 0 / 0 | +0.0 |
| 3 | 9.8 | 9.8 | 14.8 | 10.6 | 0 / 0 | +0.0 |
| 4 | 8.3 | 8.8 | nan | 0.0 | 0 / 0 | +0.0 |
| 6 | 7.0 | 6.8 | 11.8 | 2.7 | 0 / 0 | +0.0 |
| 8 | 5.3 | 6.5 | 11.7 | 13.6 | 0 / 0 | +0.0 |
| 11 | 6.5 | 6.5 | 12.7 | 20.7 | 0 / 0 | +0.0 |
| 12 | 8.8 | 9.0 | 12.4 | 5.8 | 2 / 2 | +3.6 |
| 13 | 8.1 | 8.9 | 11.5 | 17.2 | 2 / 2 | +2.8 |
| 14 | 9.7 | 10.7 | 14.0 | 18.0 | 2 / 2 | +2.6 |

Sleeper has been 3 to 6 points above us every week, and closer in four of his last five games.

## 2. Is it systematic? Rolling origin 2021-26, the served number

The served number is rebuilt from the training job's walk-forward file (`origin/blend-train` 0565752: both members,
the rank recipe, the Base model) joined to the Base model's weekly rows: the constant median shift from earlier rows
only, then the line, QB-change and return leans (`gap.py frame`). MAE 4.463 against the Base model's 4.534 and
Sleeper's 4.829. "Miss" is scored minus served; a calibrated median has half the rows above it. z for the share
is against 50%, clustered by team-game. Shares and targets are nflverse's, from his games before the week.

### A. level

| Rows | n | Served (avg) | Scored (avg) | Mean miss | z | Median miss | Scored above served | z vs 50% | 2026 above (n) |
|---|---|---|---|---|---|---|---|---|---|
| all graded WR rows | 13331 | 6.2 | 7.7 | +1.50 | +27.4 | -0.00 | 49.3% | -1.6 | 50% (1719) |
| served 0-4 | 5405 | 1.9 | 3.2 | +1.30 | +22.4 | -0.05 | 46.4% | -5.2 | 46% (613) |
| served 4-7 | 2863 | 5.4 | 7.0 | +1.59 | +14.1 | -0.02 | 49.8% | -0.2 | 51% (437) |
| served 7-10 | 1924 | 8.4 | 10.0 | +1.62 | +10.1 | +0.31 | 52.0% | +1.7 | 51% (319) |
| served 10-13 | 1728 | 11.4 | 13.2 | +1.74 | +8.7 | +0.49 | 52.4% | +2.0 | 57% (193) |
| served 13-+ | 1411 | 15.2 | 16.9 | +1.70 | +6.6 | +0.62 | 51.9% | +1.4 | 55% (157) |
| top 24 by served | 2352 | 13.9 | 15.6 | +1.74 | +9.0 | +0.66 | 52.6% | +2.6 | 57% (312) |
| top 12 by served | 1176 | 15.5 | 17.5 | +1.99 | +6.9 | +0.74 | 52.4% | +1.6 | 54% (156) |

### B. last-4 target share (4 games this season)

| Rows | n | Served (avg) | Scored (avg) | Mean miss | z | Median miss | Scored above served | z vs 50% | 2026 above (n) |
|---|---|---|---|---|---|---|---|---|---|
| 0-10% | 3741 | 2.7 | 4.1 | +1.46 | +19.2 | +0.00 | 49.3% | -0.9 | 48% (411) |
| 10-15% | 1736 | 5.5 | 7.0 | +1.52 | +10.5 | -0.05 | 49.5% | -0.4 | 50% (217) |
| 15-20% | 1476 | 8.4 | 10.0 | +1.57 | +8.2 | +0.04 | 50.1% | +0.1 | 51% (185) |
| 20-25% | 1196 | 11.1 | 12.6 | +1.55 | +6.6 | +0.21 | 51.3% | +0.9 | 57% (145) |
| 25-30% | 808 | 13.0 | 14.7 | +1.69 | +5.5 | +0.25 | 50.9% | +0.5 | 50% (76) |
| 30%+ | 441 | 15.4 | 17.1 | +1.72 | +3.7 | +0.26 | 51.7% | +0.7 | 55% (51) |
| 25%+ and top 24 by served (McConkey's group) | 1038 | 14.6 | 16.2 | +1.61 | +5.5 | +0.40 | 51.4% | +0.9 | 53% (112) |
| 25%+, snaps 70%+ | 1186 | 13.9 | 15.6 | +1.72 | +6.5 | +0.32 | 51.3% | +0.9 | 54% (121) |

### C. role rising: last-4 share minus season share

| Rows | n | Served (avg) | Scored (avg) | Mean miss | z | Median miss | Scored above served | z vs 50% | 2026 above (n) |
|---|---|---|---|---|---|---|---|---|---|
| fell 5+ points | 254 | 7.9 | 9.8 | +1.89 | +4.5 | +0.74 | 53.9% | +1.3 | n 7 |
| within 5 | 8785 | 6.5 | 8.0 | +1.50 | +22.0 | +0.00 | 49.8% | -0.4 | 50% (1056) |
| rose 5-8 points | 283 | 9.4 | 11.0 | +1.60 | +3.6 | +0.04 | 50.2% | +0.1 | n 19 |
| rose 8+ points | 76 | 10.1 | 13.2 | +3.04 | +3.2 | +0.34 | 55.3% | +0.9 | n 3 |
| rose 5+, snaps 70%+ | 262 | 10.6 | 12.5 | +1.95 | +4.0 | +0.22 | 53.1% | +1.0 | n 20 |
| rose 5+, snaps 70%+, last-4 share 20%+ | 212 | 11.6 | 13.5 | +1.88 | +3.3 | +0.16 | 51.9% | +0.6 | n 14 |

### D. the Blend's share input behind his last 4 (last-4 share minus om_tsh)

| Rows | n | Served (avg) | Scored (avg) | Mean miss | z | Median miss | Scored above served | z vs 50% | 2026 above (n) |
|---|---|---|---|---|---|---|---|---|---|
| input within 3 points | 6989 | 5.8 | 7.3 | +1.49 | +20.3 | +0.00 | 49.8% | -0.3 | 50% (842) |
| input 3-6 behind | 1311 | 9.1 | 10.6 | +1.45 | +6.8 | -0.13 | 49.5% | -0.4 | 49% (136) |
| input 6-9 behind | 359 | 11.0 | 13.0 | +2.01 | +5.0 | +0.77 | 52.9% | +1.1 | 59% (32) |
| input 9+ behind | 107 | 12.4 | 15.2 | +2.82 | +3.0 | +0.25 | 52.3% | +0.5 | n 15 |
| input 9+ behind, snaps 70%+ | 98 | 12.5 | 15.5 | +2.96 | +3.0 | +0.35 | 53.1% | +0.6 | n 14 |
| input 6+ behind, last-4 share 25%+ | 284 | 13.4 | 15.5 | +2.10 | +3.9 | +0.77 | 53.2% | +1.1 | 61% (33) |
| input 3+ ahead | 632 | 7.7 | 9.4 | +1.64 | +5.8 | +0.15 | 50.3% | +0.2 | 50% (60) |

### E. expected targets: volume model minus the Blend's input

| Rows | n | Served (avg) | Scored (avg) | Mean miss | z | Median miss | Scored above served | z vs 50% | 2026 above (n) |
|---|---|---|---|---|---|---|---|---|---|
| under 1 | 9724 | 5.9 | 7.4 | +1.48 | +23.2 | -0.01 | 49.2% | -1.6 | 48% (1217) |
| 1-2 | 2233 | 6.8 | 8.4 | +1.58 | +11.4 | +0.00 | 49.5% | -0.4 | 55% (295) |
| 2-3 | 834 | 8.0 | 9.7 | +1.70 | +6.8 | +0.27 | 50.7% | +0.4 | 57% (122) |
| 3-4 | 310 | 7.6 | 8.9 | +1.26 | +3.6 | +0.11 | 51.0% | +0.3 | 51% (51) |
| 4+ | 230 | 5.8 | 7.2 | +1.36 | +2.9 | -0.15 | 46.5% | -1.1 | 59% (34) |

### F. high volume (last-4 share 22%+) by recent efficiency (points / expected points)

| Rows | n | Served (avg) | Scored (avg) | Mean miss | z | Median miss | Scored above served | z vs 50% | 2026 above (n) |
|---|---|---|---|---|---|---|---|---|---|
| under 0.8 (weak) | 253 | 11.6 | 13.5 | +1.89 | +3.9 | +0.75 | 52.6% | +0.8 | 56% (39) |
| 0.8-1.0 | 583 | 12.4 | 14.1 | +1.69 | +4.5 | -0.12 | 49.6% | -0.2 | 46% (65) |
| 1.0-1.2 | 662 | 13.4 | 15.5 | +2.06 | +6.1 | +1.06 | 54.2% | +2.2 | 64% (66) |
| 1.2+ (hot) | 446 | 14.2 | 14.8 | +0.62 | +1.5 | -0.46 | 48.0% | -0.8 | 46% (39) |

### G. Base model minus the Blend's unleaned number

| Rows | n | Served (avg) | Scored (avg) | Mean miss | z | Median miss | Scored above served | z vs 50% | 2026 above (n) |
|---|---|---|---|---|---|---|---|---|---|
| Base 1.5+ lower | 857 | 9.4 | 11.1 | +1.68 | +6.5 | -0.06 | 49.7% | -0.2 | 50% (101) |
| within 1.5 | 10395 | 5.7 | 7.2 | +1.47 | +24.3 | -0.01 | 49.0% | -2.1 | 50% (1441) |
| Base 1.5-3 higher | 1696 | 6.9 | 8.6 | +1.72 | +10.2 | +0.15 | 50.9% | +0.7 | 50% (152) |
| Base 3+ higher | 383 | 9.4 | 10.6 | +1.21 | +3.5 | +0.03 | 50.1% | +0.1 | n 25 |

### H. Sleeper minus served (benchmark only)

| Rows | n | Served (avg) | Scored (avg) | Mean miss | z | Median miss | Scored above served | z vs 50% | 2026 above (n) |
|---|---|---|---|---|---|---|---|---|---|
| Sleeper 2+ lower | 549 | 6.1 | 6.6 | +0.54 | +2.4 | -0.18 | 48.3% | -0.8 | 50% (183) |
| within 2 | 7463 | 5.6 | 6.8 | +1.18 | +17.3 | -0.10 | 47.3% | -4.7 | 47% (983) |
| Sleeper 2-3 higher | 2231 | 7.6 | 9.6 | +1.98 | +12.7 | +0.31 | 52.2% | +2.1 | 58% (246) |
| Sleeper 3+ higher | 2522 | 7.9 | 10.3 | +2.41 | +16.6 | +0.90 | 55.9% | +6.0 | 59% (241) |

### I. early games drag his season: last-4 points minus season points a game (xfp basis)

| Rows | n | Served (avg) | Scored (avg) | Mean miss | z | Median miss | Scored above served | z vs 50% | 2026 above (n) |
|---|---|---|---|---|---|---|---|---|---|
| recent 4+ over season, 6+ games | 632 | 8.5 | 10.7 | +2.17 | +7.1 | +0.53 | 54.6% | +2.3 | 49% (71) |
| recent 2-4 over | 1158 | 7.6 | 9.1 | +1.53 | +7.5 | +0.16 | 51.0% | +0.7 | 51% (123) |
| within 2 | 4194 | 6.1 | 7.6 | +1.51 | +15.4 | +0.00 | 49.7% | -0.3 | 50% (458) |
| recent 2+ under | 1106 | 8.6 | 10.2 | +1.56 | +7.0 | +0.24 | 51.0% | +0.7 | 57% (93) |

### J. cut-short games (snap share under half his usual) in his history this season

| Rows | n | Served (avg) | Scored (avg) | Mean miss | z | Median miss | Scored above served | z vs 50% | 2026 above (n) |
|---|---|---|---|---|---|---|---|---|---|
| 4+ games with snap counts | 8771 | 6.5 | 8.0 | +1.54 | +22.3 | +0.00 | 49.9% | -0.1 | 51% (1000) |
| none cut short | 7133 | 6.6 | 8.2 | +1.60 | +20.5 | +0.04 | 50.2% | +0.4 | 51% (843) |
| 1+ cut short this season | 1638 | 5.8 | 7.1 | +1.29 | +8.5 | -0.18 | 48.7% | -1.1 | 49% (157) |
| 1+ in his last 6 games | 1260 | 5.5 | 6.7 | +1.21 | +7.1 | -0.27 | 47.5% | -1.8 | 49% (120) |
| 1+ in his last 6, snaps back to 60%+ | 869 | 6.4 | 7.8 | +1.36 | +6.1 | -0.22 | 48.3% | -1.0 | 52% (77) |
| 1+ this season, snaps back, served 7+ | 450 | 10.7 | 12.6 | +1.91 | +4.9 | +0.47 | 52.4% | +1.1 | 53% (58) |
| 1+ this season, snaps back, last-4 share 20%+ | 237 | 11.7 | 13.3 | +1.58 | +2.8 | -0.23 | 49.4% | -0.2 | 56% (32) |
| full games average 1+ point over his season line, snaps back | 526 | 7.6 | 8.8 | +1.27 | +4.3 | -0.20 | 48.3% | -0.8 | 42% (59) |
| full games average 2+ over, snaps back | 197 | 8.2 | 9.8 | +1.56 | +3.2 | +0.11 | 52.3% | +0.6 | n 20 |

### K. starters (top 24 by served) by season: scored above the number

| Season | n | Served | Base | Sleeper | Served median miss | Base median miss | Sleeper median miss |
|---|---|---|---|---|---|---|---|
| 2021 | 405 | 51.1% (z +0.5) | 48.6% (z -0.5) | 38.8% (z -4.8) | +0.63 | -0.20 | -2.96 |
| 2022 | 408 | 48.8% (z -0.5) | 49.8% (z -0.1) | 38.5% (z -4.6) | -0.18 | -0.01 | -2.13 |
| 2023 | 408 | 54.2% (z +1.7) | 53.7% (z +1.5) | 48.0% (z -0.8) | +0.94 | +0.65 | -0.47 |
| 2024 | 408 | 56.1% (z +2.6) | 54.2% (z +1.7) | 48.8% (z -0.5) | +1.37 | +1.17 | -0.30 |
| 2025 | 407 | 49.9% (z -0.0) | 50.6% (z +0.2) | 40.0% (z -4.2) | -0.03 | +0.11 | -1.77 |
| 2026 | 309 | 57.3% (z +2.5) | 55.7% (z +1.9) | 48.2% (z -0.6) | +1.83 | +1.40 | -0.20 |

### L. his own last 4 misses this season (scored - served), rows served 7+

| Rows | n | Served (avg) | Scored (avg) | Mean miss | z | Median miss | Scored above served | z vs 50% | 2026 above (n) |
|---|---|---|---|---|---|---|---|---|---|
| 4 earlier graded rows this season, served 7+ | 3493 | 11.4 | 13.1 | +1.70 | +12.0 | +0.44 | 52.1% | +2.4 | 55% (403) |
| mean miss -4 or lower | 116 | 11.2 | 12.6 | +1.36 | +1.8 | -0.06 | 49.1% | -0.2 | n 4 |
| -4 to -1 | 583 | 10.7 | 12.3 | +1.60 | +4.7 | +0.72 | 52.3% | +1.1 | 58% (59) |
| -1 to +1 | 656 | 10.7 | 12.5 | +1.75 | +5.6 | +0.50 | 51.8% | +0.9 | 51% (83) |
| +1 to +4 | 984 | 11.1 | 12.8 | +1.72 | +6.7 | +0.42 | 52.1% | +1.3 | 57% (128) |
| +4 to +7 | 712 | 11.9 | 13.8 | +1.96 | +6.1 | +0.76 | 53.8% | +2.0 | 60% (90) |
| +7 or more | 442 | 13.0 | 14.4 | +1.37 | +3.3 | -0.03 | 50.0% | +0.0 | 41% (39) |
| beat the number in all 4 | 328 | 12.0 | 13.9 | +1.91 | +3.7 | +0.28 | 51.5% | +0.5 | n 25 |
| beat it in 3 of 4, mean +4 or more | 937 | 12.4 | 13.9 | +1.48 | +5.3 | +0.17 | 51.0% | +0.6 | 55% (104) |
| any level: mean +4 or more | 1661 | 10.0 | 11.9 | +1.86 | +9.7 | +0.50 | 53.1% | +2.6 | 51% (175) |
| any level: mean +7 or more | 530 | 11.8 | 13.5 | +1.69 | +4.7 | +0.39 | 52.1% | +1.0 | 43% (46) |

Reading:

- **A, K: starters.** The one group beyond noise. Top 24: 52.6% above (z +2.6), median miss +0.66; in 2026 57%
  (median +1.83), in 2024 56% (+1.37); 2021, 2022 and 2025 level. The Base model shows the same pattern, a little
  weaker. Sleeper's starters were 2 to 3 points too high in 2021, 2022 and 2025 and are level in 2023, 2024 and 2026,
  which is why it reads above us this season.
- **B, C, D, E: target share.** No band, no rising role and no lagging share input is under-projected beyond noise.
  The closest to McConkey (share input 6+ points behind his last 4, last-4 share 25%+): 53.2% above, z +1.1, n 284.
- **F: efficiency.** High-volume receivers with weak recent efficiency: 52.6% (z +0.8). Not a group.
- **G: Base model above the Blend** (his case, +1.7): 50.9% above. The lean to the Base model would not help.
- **H: Sleeper 3+ above us:** 55.9% above (z +6.0), median miss +0.90. Real, and outside our inputs by rule.
- **I, J, L: his kind of season.** Recent points 4+ over his season line: 54.6% (z +2.3) pooled, 49% in 2026. A
  cut-short game (snaps under half his usual) in his history with snaps back: 48 to 52%. Beat our number in 3 of
  his last 4 by 4+ on average: 51%. The model catches up at the speed the data supports.

## 3. The candidate (registered before scoring)

Idea `mcconkey_gap`, `reports/registry/mcconkey_gap_20261216.json`. Rolling origin 2021-26, identical rows, paired,
SE clustered by team-game, seasons equally weighted (`research_ranks_back.compare`); the control scores exactly 0.
Targeted rows: the top 24 WR by today's served number each week.

| Variant | Role | What it is |
|---|---|---|
| `level_shift` | **primary** | the walk-forward median shift read by level: bands of the unshifted number (edges 0, 4, 7, 10, 13), each with 200+ earlier graded rows gives (mean number, median miss); the shift is linear between band points and flat beyond the ends; under two bands, today's constant. Rank-served rows read their own series' table. Then the leans, unchanged |
| `level_shift_top` | diagnostic | the primary only where it raises a number |
| `base_up_lean` | diagnostic | + 0.25 x max(Base - number, 0): a one-sided lean to the Base model |
| `season_top_shift` | diagnostic, registered after the primary's result and table K | rows at 10+: this season's own median miss at 10+, shrunk by 100 rows |
| `control` | diagnostic | today's number through the same path |

| Variant | Pooled | Won/tied | 2021 .. 2026 (%) | 2026 | Targeted (top 24) | Targeted 2026 | Sound path |
|---|---|---|---|---|---|---|---|
| control | +0.00% (z +0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | pass |
| level_shift (primary) | +0.05% (z +1.2) | 6/6 | +0.01 -0.07 -0.03 +0.26 -0.03 +0.16 | +0.16% (z +1.7) | +0.20% (z +1.9) | +0.52% (z +2.0) | pass |
| level_shift_top | +0.03% (z +0.7) | 5/6 | +0.00 -0.11 -0.02 +0.22 -0.09 +0.14 | +0.14% (z +1.5) | +0.19% (z +1.8) | +0.52% (z +2.0) | pass |
| base_up_lean | -0.05% (z -1.3) | 4/6 | -0.19 -0.11 +0.11 -0.04 -0.12 +0.02 | +0.02% (z +0.3) | +0.05% (z +0.6) | +0.14% (z +0.9) | fail |
| season_top_shift | +0.05% (z +1.0) | 4/6 | -0.00 -0.03 +0.04 +0.15 -0.08 +0.23 | +0.23% (z +1.2) | +0.11% (z +0.7) | +0.64% (z +1.1) | pass |

| Rows | n | level_shift (primary) | 2026 | base_up_lean | 2026 |
|---|---|---|---|---|---|
| all graded rows | 13331 | +0.05% (z +1.2) | +0.16% (z +1.7) | -0.05% (z -1.3) | +0.02% (z +0.3) |
| targeted: top 24 by served | 2352 | +0.20% (z +1.9) | +0.52% (z +2.0) | +0.05% (z +0.6) | +0.14% (z +0.9) |
| top 12 | 1176 | +0.14% (z +0.8) | +0.48% (z +1.1) | -0.04% (z -0.4) | -0.16% (z -0.7) |
| served under 4 | 5405 | +0.08% (z +2.8) | +0.04% (z +0.5) | -0.41% (z -4.4) | -0.22% (z -1.2) |
| last-4 share 25%+ | 1249 | +0.20% (z +1.2) | +0.27% (z +0.6) | +0.05% (z +0.5) | +0.02% (z +0.1) |
| last-4 share 25%+ and top 24 | 1038 | +0.25% (z +1.4) | +0.33% (z +0.7) | +0.06% (z +0.6) | -0.02% (z -0.1) |
| share input 6+ behind his last 4 | 466 | +0.31% (z +1.1) | +0.66% (z +1.3) | +0.11% (z +0.9) | +0.41% (z +1.6) |
| QB-change or return lean applied | 4682 | -0.01% (z -0.2) | +0.08% (z +1.0) | +0.15% (z +1.8) | +0.15% (z +1.0) |
| rank served | 10815 | +0.06% (z +1.2) | +0.16% (z +1.5) | -0.06% (z -1.2) | +0.02% (z +0.2) |
| rank not served | 2516 | -0.02% (z -0.4) | +0.17% (z +1.0) | -0.01% (z -0.2) | +0.08% (z +0.4) |
| weeks 2-4 | 2420 | -0.01% (z -0.2) | +0.10% (z +0.5) | -0.05% (z -0.5) | +0.11% (z +0.6) |

Share scored above the number, today -> primary:

| Rows | n | Today | Primary | Median miss |
|---|---|---|---|---|
| all | 13331 | 49.3% (z -1.6) | 48.9% (z -2.6) | median miss -0.00 -> +0.00 |
| served under 4 | 5405 | 46.4% (z -5.2) | 46.7% (z -4.8) | median miss -0.05 -> -0.01 |
| top 24 | 2352 | 52.6% (z +2.6) | 51.5% (z +1.5) | median miss +0.66 -> +0.36 |
| top 12 | 1176 | 52.4% (z +1.6) | 51.1% (z +0.8) | median miss +0.74 -> +0.34 |
| top 24, 2026 | 312 | 57.1% (z +2.5) | 55.8% (z +2.0) | median miss +1.72 -> +1.34 |

- **Primary:** sound path passes (pooled z +1.2, 2026 z +1.7, targeted z +1.9); every season wins or ties at
  z -1 or better; the gain is in 2024 and 2026, the two seasons where starters ran over the number. It is under
  2 SE pooled, so it is neither a 2-SE nor a small-win adoption. Mean move 0.14 points; top 24 +0.28 on average,
  largest +1.2 / -0.9. Starters move from 52.6% above to 51.5%; it removes under half of their median miss.
- The table today (every graded row, unranked series): -0.16 at 1.9, -0.27 at 5.4, +0.05 at 8.4, +0.05 at 11.5,
  +0.12 at 15.3, against the constant -0.14. **McConkey, Week 15: 11.4 -> 11.6.**
- `base_up_lean` fails (pooled z -1.3; it hurts low rows, z -4.4). `season_top_shift` passes the sound path
  (2026 +0.23%) but loses 2025 and is weaker on the targeted rows; it stays a diagnostic.
- Not tested (one variant per idea): other band edges, a table per season, the shift on later weeks' numbers.

## 4. What is wired (off)

- `blend_model.LEVEL_SHIFT_POS = ()`. Off, a recipe's constant shift serves exactly as today, even if an export
  carries a table (`spec_shift`), and `train_blend.recipes` writes today's export to the byte.
- On (`("WR",)`): the weekly training job writes `shift_table` on this week's two WR recipes
  (`train_blend.shift_table`, earlier graded rows only), and this week's served median reads it; later weeks, the
  mean rule, the leans and the walk-forward series keep the constant. A table that would let the shifted number fall
  as the number rises (slope under -0.5) is refused and the constant serves. Until an export carries a table the
  constant serves, so the order is: owner's word, switch on main, next Tuesday's training run.
- Tests (offline, numpy hidden for the scorer's): the switch is off; bands, medians and the rows bar; the refused
  table; interpolation and flat ends; off, a table on the export changes nothing to the last bit; on, this week
  reads the table and later weeks the constant; the training job writes tables only on the switch, from earlier rows
  only. Deliberate breaks checked: section 5.
- If switched on: a full check after 4 graded weeks (top 24, 2026, rank-served rows), as for every sound-path
  adoption.

## 5. Checks

- Offline gate, numpy hidden (`scripts/dev/gate.py --no-numpy`): 109 modules, 3,137 tests, pass (80 skipped for
  numpy). With numpy: `tests.test_wr_rank_member` 44 tests pass.
- Six deliberate breaks, each caught by `tests/test_wr_rank_member.py`: the switch ignored; later weeks reading the
  table; a mean in place of the band median; a reversing table kept; tables written with the switch off; the table
  reading later rows.
- The control scores exactly 0, and the candidate script asserts its "today" equals the frame's served number.
- Limits of the frame: the served number is rebuilt here, not read from a build. The members, the rank recipe and
  the Base number are the training job's own walk-forward series; the constant shift is recomputed walk-forward
  the same way (`train_blend.shift_const`); the leans' columns for 2021-25 come from `.cache/own_model_rows.json.gz`
  (FIELDS_VERSION 15, which differs from 16 only in the red-zone window). Scored points are the Base rows'
  `actual`. The case reads the saved state of the 16 Dec 02:35 SAST build and reproduces its 11.4.
- Not done: a live replay with the switch on (it needs an export carrying tables, which only the training job
  writes), and the other views of a full check. Both belong to the adoption step if the owner says on.

## 6. Tried and dropped, and what is next

- Dropped: the one-sided lean to the Base model (fails); excluding cut-short games (no bias to fix, table J, as the
  healthy-games round found for listed games); a player-level catch-up on his recent misses (table L: none).
- Next candidates, for the backlog (each its own registered round): (1) the share input's denominator, own_model's
  pro-rata share over every rostered player expected to play (LAC 36 targets a game against 26 thrown), normalised
  to the players who actually drew targets in the window; a Base input, so it needs a FIELDS_VERSION bump and a
  store rebuild. (2) Why 2024 and 2026 starters run 1.4 to 1.8 over the number while 2021, 2022 and 2025 are
  level: a season-level scoring check (the `season_top_shift` diagnostic says part of it can be learned in season).
