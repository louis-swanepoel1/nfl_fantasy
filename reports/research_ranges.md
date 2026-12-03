# Are the published ranges truthful? (plan row 9, I4; 3 Dec 2026)

Script `scripts/research_ranges.py` (`prep`, `score`, `params`); numbers in `reports/research_ranges.json`.
Runtime: `sim.published_range`, `data/range_params.json`. Tests: `tests/test_ranges.py`.

## Verdict

- **The range was not 67% wide.** Rolling origin 2021–26, 36,116 published rows: **81.6% ± 0.2** of results
  land inside p10–p90 (8.9% under, 9.5% over). The ledger's 67% was 14 rows.
- **It was wrong by position, and wrong where the floor is a real number.** TE 67.3% inside with 20.0%
  under the floor; WR 86.7% (floor too low); DEF 85.4% (ceiling too high); RB projected in the middle
  third 73.4% with 18.5% under the floor. On rows whose floor is above 0, 75.4% inside and 14.7% under.
- **Cause:** the distributions were fitted on the decision matrix's projection (24 Nov) and are applied
  to our own model's projection since 30 Nov. Results spread differently around ours. The TE spread
  setting (0.9, pulled toward the median) also lifts a floor of 0 to a tenth of the median.
- **Adopted (candidate E, 2-SE path):** the published range takes its floor and ceiling side from the
  same kind of distribution fitted on our own model's rolling-origin projection. The median (p50) and
  the chance of playing stay the simulator's. Pinball loss at 0.1 + 0.9 on all published rows:
  **+1.01% (z 8.6)**, better in all five scored seasons, 2026 +0.56% (z 1.7).
- **On rows where the player played the gain is +0.72% (z 5.9), and it is QB (+2.6%), DEF (+2.4%) and
  TE (+1.0%).** RB (−0.01%; floor −0.45%, z −2.1), WR (−0.17%) and K (0.00%) are level: E carries no
  measured gain there on played rows. The gain decays: 2022 +2.2%, 2023 +1.3%, 2024–26 +0.31% (z 2.0).
- **The median on the bar is now the row's number** (fix round, 3 Dec): for a player expected to play
  (chance 0.9+), p50 = the number on his row, clipped into [p25, p75]. Pinball at 0.5 on played
  startable rows: +1.04% (z 7.6). A player in doubt also carries the range if he plays and the chance
  of a zero.
- **Role stability (I4) adds nothing:** coverage is flat across thirds of his last-4 share spread, and a
  width by stability on top of E is −0.06% (z −1.3). Dropped.
- **The simulations are untouched.** Matchup odds, league odds, trades and the auto-sub slot range read
  `data/sim_params.json` as before; on the 12 rebuilt boards nothing but `players[].range` changed.

Unit: pinball loss at 0.1 and 0.9, with coverage beside it, because a range is a pair of quantiles.
The projection, and so MAE, cannot move: every candidate keeps the range's p50 (checked row by row;
pinball at 0.5 gain exactly 0), and the later median change only makes the bar's tick the row's number.

## What is measured

- **Projection:** our own model's mean (no median offset), the number `sim.board_player` hands the range,
  fitted only on earlier weeks (`own_model_eval.walk`).
- **Range:** `sim.player_quantiles` with the distributions `sim.fit` learns from weeks before it, from the
  matrix's walk-forward projections (`.cache/sim_proj.json`, as `data/sim_params.json` is built), the live
  spread (TE 0.9, DEF 1.1) and the row's point-in-time chance of playing.
- **Rows ("published"):** the graded set's level (someone projected 3+), 2021–26, weeks 2–17: 31,134 played
  rows (exactly own_model's graded set) plus 4,982 rows expected to play who didn't (not played, chance of
  playing above 0, not ruled out or on a reserve list, a Sleeper id, not a replaced kicker). Those score 0.
- SEs clustered by team-game; seasons pooled with equal weights; the no-change control scores exactly 0.
- "Under p10" is strictly under. Where the floor is 0, a 0 counts inside, so those rows read above 80%
  by construction; the rows with a floor above 0 are the cleaner check.

## Today's range (2021–26)

| Rows | n | under p10 % | inside % ± SE | over p90 % | pinball .1 | .5 | .9 |
|---|---:|---:|---:|---:|---:|---:|---:|
| All | 36,116 | 8.9 | 81.6 ± 0.2 | 9.5 | 0.734 | 2.237 | 1.357 |
| Played | 31,134 | 7.8 | 81.2 ± 0.2 | 11.0 | 0.832 | 2.462 | 1.444 |
| Expected to play, sat | 4,982 | 15.9 | 84.1 ± 0.5 | 0.0 | 0.126 | 0.835 | 0.812 |
| Floor above 0 | 19,617 | 14.7 | 75.4 ± 0.3 | 9.9 | 0.938 | 2.667 | 1.459 |
| Floor at 0 | 16,499 | 2.1 | 88.9 ± 0.2 | 9.0 | 0.492 | 1.726 | 1.235 |
| Startable (QB 10+, RB/WR/TE 5+, K, DEF) | 24,347 | 9.0 | 81.2 ± 0.3 | 9.8 | 0.972 | 2.800 | 1.558 |
| QB | 4,058 | 5.9 | 83.0 ± 0.6 | 11.1 | 1.169 | 3.103 | 2.072 |
| RB | 8,196 | 10.4 | 81.0 ± 0.4 | 8.7 | 0.694 | 2.208 | 1.340 |
| WR | 12,930 | 4.8 | 86.7 ± 0.3 | 8.5 | 0.669 | 2.187 | 1.339 |
| TE | 5,550 | 20.0 | 67.3 ± 0.6 | 12.7 | 0.539 | 1.800 | 1.113 |
| K | 2,697 | 6.9 | 81.9 ± 0.7 | 11.2 | 0.735 | 1.932 | 0.926 |
| DEF | 2,685 | 8.4 | 85.4 ± 0.7 | 6.3 | 0.917 | 2.472 | 1.351 |
| Startable RB | 5,304 | 14.0 | 77.0 ± 0.6 | 9.0 | 0.949 | 2.837 | 1.607 |
| Startable WR | 8,312 | 6.9 | 84.0 ± 0.4 | 9.1 | 0.910 | 2.785 | 1.563 |
| Startable TE | 2,774 | 11.8 | 73.7 ± 0.9 | 14.5 | 0.812 | 2.504 | 1.442 |
| Level (thirds within position): low | 12,039 | 6.9 | 84.4 ± 0.3 | 8.8 | 0.292 | 1.140 | 0.922 |
| Level: mid | 12,038 | 11.9 | 79.0 ± 0.4 | 9.0 | 0.737 | 2.361 | 1.442 |
| Level: high | 12,039 | 8.0 | 81.3 ± 0.4 | 10.7 | 1.174 | 3.211 | 1.706 |
| RB level mid | 2,732 | 18.5 | 73.4 ± 0.9 | 8.1 | 0.665 | 2.239 | 1.342 |
| TE level low / mid / high | 1,850 each | 27.6 / 22.3 / 10.0 | 61.8 / 64.7 / 75.6 | 10.7 / 13.0 / 14.4 | | | |
| State: healthy, nothing flagged | 14,226 | 9.9 | 80.9 ± 0.3 | 9.2 | 0.772 | 2.359 | 1.356 |
| Questionable | 1,737 | 0.6 | 89.8 ± 0.7 | 9.6 | 0.613 | 2.420 | 1.472 |
| Returner | 6,368 | 11.6 | 81.2 ± 0.5 | 7.2 | 0.266 | 1.070 | 1.006 |
| A teammate out | 7,784 | 10.0 | 80.3 ± 0.4 | 9.7 | 0.642 | 2.128 | 1.330 |
| QB change | 2,715 | 8.5 | 82.6 ± 0.7 | 8.9 | 0.457 | 1.613 | 1.089 |
| New team | 1,750 | 8.5 | 83.7 ± 0.9 | 7.9 | 0.366 | 1.384 | 1.005 |
| Role stability (RB/WR/TE), share SD ÷ mean over last 4: low | 8,222 | 10.0 | 79.9 ± 0.4 | 10.1 | 0.929 | 2.788 | 1.562 |
| mid | 8,220 | 11.1 | 79.8 ± 0.4 | 9.1 | 0.683 | 2.184 | 1.307 |
| high | 8,215 | 8.9 | 81.7 ± 0.4 | 9.4 | 0.422 | 1.586 | 1.098 |
| under 3 games | 2,019 | 5.8 | 86.5 ± 0.8 | 7.6 | 0.306 | 1.214 | 0.922 |
| Share SD over last 4: low / mid / high | 8,600 each | 8.3 / 9.5 / 11.2 | 82.3 / 81.3 / 79.0 | 9.4 / 9.2 / 9.8 | | | |
| Snap-share SD over last 4: low / mid / high | 8,500 each | 8.5 / 9.5 / 11.1 | 81.9 / 80.8 / 79.9 | 9.6 / 9.7 / 9.0 | | | |
| Season 2021 … 2026 | | 9.1, 8.2, 9.1, 8.8, 9.6, 8.9 | 81.5, 82.2, 81.6, 81.8, 81.0, 81.1 | 9.4, 9.6, 9.3, 9.4, 9.5, 10.0 | | | |

Share = targets of the team's (RB: carries of the team's backs'), his last 4 games this season or last.
States from `own_views.events` and the row's status. A Questionable player's floor is 0 almost always
(his chance of sitting is over 10%), so 0.6% "under" is the tie rule, not a wide range.

Reading it:
- Role stability moves coverage by 1–3 points, not 13. The least steady third by share SD has 11.2%
  under the floor against 8.3%: real, small, and gone once the spread is refitted (below).
- Returners' results sit low on both sides (11.6% under, 7.2% over): a level effect, not a width one.
- **The range's p50 is not the board's projection.** On healthy played rows 46.8% (RB), 45.5% (WR) and
  40.9% (TE) score under the range's p50, against 49.8%, 49.8% and 50.3% under the board's own median;
  pinball at 0.5 is 2.329 / 2.336 / 1.861 for the range's p50 against 2.297 / 2.326 / 1.834 for the
  board's. Not changed here (the brief: p50 stays); see Open.

## Candidates

Each fitted on earlier seasons only (2021 has none: exactly 0 there, a tie). Gain = fall in pinball loss
at 0.1 + 0.9 against today's range, identical rows. Coverage is 2022–26 (today there: 8.9 / 81.6 / 9.5).

| Candidate | gain % | z | floor (.1) % (z) | ceiling (.9) % (z) | 2022 … 2026 % | under / inside / over | 2-SE path |
|---|---:|---:|---:|---:|---|---|---|
| control | 0.00 | 0.0 | 0.00 | 0.00 | 0 | 8.9 / 81.6 / 9.5 | |
| (a) A: one width factor a position | +0.12 | 1.3 | +0.14 (0.9) | +0.11 (1.0) | +0.47, −0.21, −0.07, +0.13, +0.40 | 7.1 / 83.3 / 9.6 | no: under 2 SE, under 0.5% |
| (a) A2: floor and ceiling factors a position | +0.05 | 0.3 | +0.42 (4.1) | −0.16 (−0.7) | +0.52, −0.34, −0.30, +0.08, +0.30 | 6.9 / 82.1 / 11.0 | no |
| (b) B: A2 by projection third | +0.42 | 2.8 | +0.93 (7.5) | +0.15 (0.7) | +1.55, +0.37, −0.03, +0.23, +0.42 | 5.1 / 83.8 / 11.1 | no: under 0.5% |
| (c) C1: A2 by role-stability third | +0.10 | 0.7 | +0.52 (4.5) | −0.12 (−0.6) | | 5.8 / 83.3 / 11.0 | no |
| (c) CS: A2 × Questionable, returner, teammate out | +0.38 | 2.3 | +0.76 (6.1) | +0.17 (0.7) | | 5.7 / 82.8 / 11.5 | no: under 0.5% |
| (c) C: C1 and CS together | +0.38 | 2.4 | +0.75 (5.8) | +0.18 (0.8) | +1.23, −0.01, +0.09, +0.65, +0.36 | 5.2 / 83.4 / 11.5 | no: under 0.5% |
| (d) D: each quantile regressed directly | +0.54 | 3.3 | +1.26 (9.9) | +0.15 (0.6) | +1.55, +0.48, +0.10, +0.80, +0.38 | 8.3 / 80.4 / 11.4 | yes |
| **(e) E: spread refitted on our own projection** | **+1.01** | **8.6** | +0.46 (4.8) | +1.30 (7.6) | +2.79, +1.58, +0.53, +0.66, +0.56 | 6.6 / 83.2 / 10.2 | **yes** |
| (e) E_sits: E with its own chance of sitting | +1.21 | 9.5 | +0.82 (6.3) | +1.43 (7.7) | +3.51, +1.65, +0.64, +0.82, +0.73 | 4.7 / 84.7 / 10.5 | yes (see below) |

- (a) Factors fitted on 2021–25: QB 0.94 floor / 0.84 ceiling, RB 1.14 / 0.88, WR 1.00 / 0.92,
  TE 1.14 / 1.16, K 1.00 / 1.04, DEF 0.94 / 0.80. One factor a side cannot repair a shape that is
  wrong by level, so the ceiling side gets worse in two seasons.
- (d) D per position and quantile: y − p50 on the published distance to p50 × (1, role spread,
  Questionable, returner, teammate out, log level), iteratively reweighted least squares.
- (e) E: `sim.fit` (the same buckets, 100 quantiles, data-policy season shares) on our own model's
  walk-forward mean instead of the matrix's; no spread setting. The floor and ceiling quantiles come
  from it, p50 from today's range, order enforced.

By position, E against today on all published rows: QB +2.51% (z 5.6), RB +0.69% (3.1), WR +0.32% (2.2),
TE +1.12% (3.2), K +0.06% (0.3), DEF +2.41% (5.6). The RB and WR gains are on the rows that sat; see
the next section but one.

On rows where the player played (31,134):

| | gain % (z) | floor % (z) | ceiling % (z) |
|---|---:|---:|---:|
| All | +0.72 (5.9) | | |
| QB | +2.62 (5.7) | +0.78 (2.5) | +3.76 (5.2) |
| RB | −0.01 (−0.1) | −0.45 (−2.1) | +0.23 (0.7) |
| WR | −0.17 (−1.1) | 0.00 (0.0) | −0.25 (−1.1) |
| TE | +1.03 (2.8) | +0.94 (3.3) | +1.08 (2.0) |
| K | 0.00 (0.0) | −0.15 (−0.6) | +0.11 (0.3) |
| DEF | +2.41 (5.6) | +1.08 (3.4) | +3.32 (4.7) |
| 2022 / 2023 / 2024 / 2025 / 2026 | +2.15 (4.4) / +1.29 (4.2) / +0.35 (1.4) / +0.27 (1.3) / +0.31 (0.9) | | |
| 2024–26 pooled | +0.31 (2.0) | | |

**E at RB, WR and K carries no measured gain on played rows**; the RB floor is slightly worse. The
early seasons' gain is large because the first refits replace distributions built on little data.

### On top of E

| Added to E | gain over E % | z | 2023 … 2026 % | targeted rows z | |
|---|---:|---:|---|---:|---|
| A | −0.02 | −0.7 | −0.11, −0.07, +0.01, +0.06 | | nothing left to rescale |
| A2 | −0.08 | −2.0 | −0.37, −0.19, −0.03, +0.09 | | worse |
| B (level thirds) | +0.05 | 0.9 | −0.11, −0.05, +0.13, +0.32 | | under 1 SE |
| C1 (role stability, I4) | −0.06 | −1.3 | −0.36, −0.24, +0.08, +0.13 | −0.8 | dropped |
| CS (states) | +0.12 | 1.8 | −0.14, +0.16, +0.47, +0.25 | 4.9 | see below |
| C | +0.11 | 1.5 | −0.16, +0.11, +0.49, +0.23 | 4.4 | |
| D (direct quantiles) | +0.12 | 1.3 | −0.19, 0.00, +0.84, +0.07 | | 80.0% inside on 2026, floor +0.61% (z 5.0), ceiling −0.16% |

Nothing on top of E reaches 2 SE or 0.5%, so the simplest that passes is E alone.

**CS is the one left open.** Its state table is Questionable 1.05 floor / 0.97 ceiling, teammate out
1.00 / 1.04, and returner 1.52 / 0.73: the returner's floor further down and his ceiling further in.
That is his whole distribution sitting lower, a level effect that belongs in the projection (returners
absent with no injury listing fall short: `reports/research_2026_12_01.md`), not a width. It would pass the
sound path on the numbers (pooled z 1.8, 2026 z 1.1, targeted z 4.9); it is not adopted because it would
paper over the level. Owner's call if he wants it in the range meanwhile.

### E or E_sits: who is "expected to play"

E_sits also refits the chance that a healthy-looking player sits. Around our own projection that chance
is far higher than the simulator's: RB projected about 4.5, 23.5% against 1.4%; about 7.5, 11.4% against
0.6%; WR about 4.5, 17.8% against 5.6%. The matrix's projection includes Sleeper's, which drops to
nothing when a player won't play, so its sitters sit in the bottom bucket; ours doesn't know.

| Rows | n (sat) | E gain % (z) | E_sits gain % (z) | E_sits over E % (z) |
|---|---:|---:|---:|---:|
| All published | 36,116 (4,982) | +1.01 (8.6) | +1.21 (9.5) | +0.21 (5.0) |
| Played only | 31,134 (0) | +0.72 (5.9) | +0.56 (4.3) | −0.16 (−4.1) |
| Sat only if Sleeper projected 3+ | 31,179 (45) | +0.72 (5.9) | +0.57 (4.3) | −0.15 (−4.0) |
| Startable | 24,347 (1,252) | +0.89 (6.6) | +1.07 (7.4) | +0.19 (4.1) |
| Startable, sat only if Sleeper projected 3+ | 23,116 (21) | +0.80 (5.8) | +0.67 (4.6) | −0.13 (−3.1) |

The 4,982 "sat" zeros are mostly rows a board would not publish: 69% carry the returner flag (he had
already been missing games), 35% had a chance of playing under 0.9, and only 45 had a Sleeper
projection of 3+. Sleeper's historical line is not point-in-time for sitters either (it is stripped
once a player is ruled out), so that last count is a hint, not a filter. How many of those zeros a
live card would really have carried is not known from these rows. E_sits wins only if they all
count; on played rows its floor is worse than today's at RB (−0.65%, z −2.3) and WR (−0.35%, z −2.0).
E is ahead of today pooled on each row set (+0.72% to +1.01%), but not at every position: on played
rows it is level at RB, WR and K (table above). E is adopted with the chance of sitting left as the
simulator's. The ledger records real published cards and settles this (Open).

## After the change (2022–26, same rows)

| Rows | today: under / inside / over | E: under / inside / over |
|---|---|---|
| All | 8.9 / 81.6 / 9.5 | 6.6 / 83.2 / 10.2 |
| Floor above 0 | 14.3 / 75.7 / 10.0 | 11.3 / 78.8 / 10.0 |
| Played only | 8.0 / 81.0 / 11.0 | 6.0 / 82.3 / 11.8 |
| QB | 5.9 / 82.5 / 11.6 | 6.7 / 82.3 / 11.0 |
| RB | 9.5 / 81.8 / 8.7 | 8.8 / 81.1 / 10.0 |
| WR | 5.0 / 86.6 / 8.5 | 4.3 / 85.8 / 9.8 |
| TE | 20.5 / 67.1 / 12.3 | 6.4 / 83.2 / 10.4 |
| K | 7.1 / 81.6 / 11.3 | 7.4 / 81.5 / 11.1 |
| DEF | 8.1 / 85.6 / 6.2 | 10.3 / 79.9 / 9.7 |
| Startable RB | 13.1 / 77.7 / 9.2 | 12.0 / 78.0 / 10.0 |
| Startable TE | 11.3 / 74.3 / 14.4 | 10.1 / 79.7 / 10.2 |
| Startable DEF | 8.1 / 85.6 / 6.3 | 10.3 / 79.9 / 9.7 |
| Level low / mid / high (inside) | 84.3 / 78.9 / 81.6 | 87.1 / 80.7 / 81.8 |
| Healthy / returner / teammate out (inside) | 81.0 / 81.7 / 80.6 | 82.0 / 85.9 / 83.4 |
| Role stability low / mid / high (inside) | 80.3 / 79.6 / 81.8 | 82.7 / 82.5 / 85.3 |
| 2026 | 8.9 / 81.1 / 10.0 | 7.2 / 82.2 / 10.6 |

Inside p25–p75 (new on the board): 58.0% on all rows, 50.1% where the floor is above 0.
Still off: startable RBs' floor (12.0% under), and WR floors at the low levels (ties at 0).

## The median on the bar, and a player in doubt (fix round, 3 Dec)

The range's p50 was the matrix-fitted ratio median × our mean; the row shows our calibrated median ×
the chance of playing. On the boards a manager saw "Median 8.9" under a 10.0 (Okonkwo), 9.9 against
9.3 (Buccaneers), 7.8 against 8.3 (Bates).

- **Expected to play (chance 0.9+):** p50 = the row's number (`exp_pts`), clipped into E's [p25, p75].
  Floor and ceiling keys unchanged. Rolling origin (p50 = board median × chance of playing):

| Rows | n | pinball at 0.5, gain % (z) | under p50: before → after |
|---|---:|---:|---|
| Played, startable | 23,095 | **+1.04 (7.6)** | 47.2% → 48.3% |
| Played | 31,134 | +1.12 (9.1) | 44.2% → 47.7% |
| All published (with the rows that sat) | 36,116 | −0.01 (−0.0) | 45.6% → 50.1% |

  Played startable by position: QB +2.8% (z 5.4), RB +1.1% (4.4), WR +0.3% (1.5), TE +1.4% (3.1),
  K +1.4% (4.9), DEF +0.3% (1.0). On all published rows WR is −1.1% (z −7.1): the rows that sat score 0
  and the row's number is higher than the old p50. The clip binds on 0.4% of rows. The reviewer's
  figure for played startable rows was +0.33% (z 3.7); the base or seasons may differ, the sign agrees.
  Not tried again here (the reviewer tested both, worse): refitting or rescaling the spread around the
  new median.
- **In doubt (chance under 0.9):** the mixture's median flips to 0 near a coin flip ("Median 0.0" beside
  3.7 for Strange). The mixed keys stay as they were, for old readers: `grade_ledger.py` reads the
  mixed p10 and p90 for coverage, and they are exactly what was measured above. Two keys are added:
  `range.plays` (p10, p25, p50, p75, p90 if he plays; p50 = `healthy_pts`, same clip) and
  `range.p_zero` (the chance of the zero the mixture uses). A player ruled out (chance 0) has neither.
- The page is not changed: the bar still reads the mixed p10/p50/p90. Reading `range.plays` on the bar
  is three lines, but the row's big number for a player in doubt is still value × chance, so the
  bar's median would then disagree with the row; it belongs with the page's asterisk change.

## What was built

- `sim.published_range(pos, proj, p_play, params, range_params, shown, healthy)`: p10, p25, p50, p75,
  p90; floor and ceiling side from `data/range_params.json`, the chance of playing from the simulator's
  parameters, p50 the row's number when he is expected to play (else the simulator's), order enforced;
  `plays` and `p_zero` for a player in doubt. Without the file, the floor and ceiling are the simulator's.
- `sim.matchup_block` publishes it as `players[].range` (the one place the range is made). The page is
  unchanged; it reads p10/p50/p90.
- `data/range_params.json`: fitted on 43,688 rows, 2021 to 2026 Week 11 (`research_ranges.py prep`, then
  `params`; numpy offline). Refresh it whenever `sim_fit.py params` is refreshed.
- **Consumers of the spread, none moved:** `sim.simulate_matchup` (win odds, beat the median, team
  p10/p90), `sim.slot_range` (a starter with an auto-sub), `league_sim` (season odds, path),
  `trades` (through `league_sim`). All read `data/sim_params.json` only.
- **Boards:** 12 rebuilt offline against the reference build: 0 differences outside `players[].range`
  on every board and `teams.json`; the owner's matchup 47.79% to win before and after. After the fix
  round: again 0 differences outside `players[].range`, no floor or ceiling key moved, all 125
  expected-to-play players' p50 equals the row's number (largest gap 0.0), and 21 players in doubt
  carry `plays` and `p_zero`.

| Owner's board, Week 13 | row | before p10 / p50 / p90 | after p10 / p25 / p50 / p75 / p90 |
|---|---:|---|---|
| Chase Brown (RB) | 15.1 | 6.4 / 15.0 / 26.6 | 6.7 / 9.8 / 15.1 / 20.4 / 26.9 |
| Travis Etienne (RB) | 7.9 | 2.5 / 8.2 / 18.6 | 2.4 / 4.9 / 7.9 / 13.5 / 18.4 |
| Chig Okonkwo (TE) | 10.0 | 2.8 / 8.9 / 19.0 | 2.3 / 5.2 / 10.0 / 14.5 / 20.7 |
| Jayden Daniels (QB) | 19.6 | 2.7 / 19.3 / 35.0 | 4.7 / 12.1 / 19.6 / 28.2 / 35.5 |
| Buccaneers (DEF) | 9.3 | 1.3 / 9.9 / 23.2 | 2.1 / 5.2 / 9.3 / 15.3 / 20.4 |
| Jake Bates (K, 96% to play) | 8.3 | 1.7 / 7.8 / 14.7 | 1.7 / 4.8 / 8.3 / 11.5 / 15.2 |
| Brenton Strange (TE, 50% to play) | 3.7 | 0.0 / 0.0 / 12.9 | mixed 0.0 / 0.0 / 0.0 / 7.5 / 13.6; if he plays 1.6 / 3.8 / 7.4 / 12.7 / 18.4; zero 50.4% |

Brown and Etienne barely move: the spread was already about right for backs at their level. The owner's
question now has numbers: Brown is under about 10 one week in four and under about 7 one in ten;
Etienne is under about 5 one week in four.

## Dropped

- (a) one or two width factors a position: +0.12% and +0.05%, under 2 SE.
- (b) width by projection level: +0.42% alone (under 0.5%), +0.05% on E.
- (c) width by role stability (I4): +0.10% alone, −0.06% on E. Coverage is flat across the thirds.
- (c) width by state: +0.38% alone, +0.12% on E (open, above).
- (d) direct quantile regression: passes alone (+0.54%), +0.12% on E (z 1.3); not worth six
  coefficients a position and quantile.
- E with its own p50: same floor and ceiling score; the bar's median is now the row's number instead.
- E_sits: depends on zeros the live board may not have carried.

## Open

- The chance a healthy-looking fringe player sits, around our own projection: settle on the ledger's
  published cards (a few weeks), then decide E_sits.
- The page still reads the mixed keys for a player in doubt; `range.plays` and `p_zero` wait for the
  asterisk change. No "chance under X" text yet.
- E at RB, WR and K: no measured gain on played rows, RB floor −0.45% (z −2.1). Kept for one method
  at every position; recheck after 4 graded weeks on the ledger, and drop those positions back to the
  simulator's spread if the floor stays worse.
- The simulator still draws from the matrix-fitted distributions. Refitting it on our own projection
  needs the matchup and league backtests (`sim_fit.py confirm`, `league_backtest.py`); not done here.
- Returners' level (see CS).
- Quick check on the cached rows; no rebuild of rows from raw data (the change touches no model input).
- The auto-sub slot range (`slot_value.range`) is still the simulator's.
