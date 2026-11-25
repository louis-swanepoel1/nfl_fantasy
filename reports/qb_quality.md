# QB quality: how good is the quarterback, and what is it worth to his receivers?

**The owner's point:** a better QB extends drives and makes every target worth more, so wherever passes
are projected the QB should carry a weight for how good he is. Earlier work (`reports/qb_context.md`,
`reports/qb_change.md`) used one quality number and found little inside the decision matrix. This study
starts again. It defines "good" from 14 candidate measures, measures the effect inside each receiver's own
seasons, and tests it in the usage model, in our own projections ("own"/"own_split") and in the live
designs.

**Short answer.**
- **The QB effect is real and large.** Within the same receiver's season, a better QB raises his points
  per target (catch rate, yards per target and TD rate all rise) and raises team pass volume.
  - A top-5 starter against a bottom-5 starter is worth about **+2.7 PPR points a game to a WR with a 25%
    target share**: +1.6 from efficiency and +1.1 from team volume.
  - Against an average starter, a top-5 QB is worth about +1.2 to +1.5 points a game.
- **It doesn't make our projections more accurate.** No variant clears the adoption rule. That holds in
  the usage model, in our own designs and in the live designs, at RB, WR, TE and QB.
  - The best result is +0.11% (z 2.2, 6 of 6 seasons) at RB in the "own" design, which is under the 0.5%
    floor.
  - There are two reasons. First, a receiver's recent numbers already carry his QB: most weeks the QB is
    the same, so the delta is zero. Second, QB changes are rare (about 1 row in 6 has a delta of 0.03 or
    more) and the effect on those rows is 0.5 to 1.5 points against a mean absolute error of 5 to 6.
  - Sleeper's projection prices most of it in. The one gap is that Sleeper under-reacts to an upgrade
    (below).
- **Recommendation.**
  - Show it on the board: the `players[].qb` contract is built in `qb_quality.describe`.
  - Track it as a challenger. Do not weight it.
  - Make no change to `model.py`.

Code:
- `scripts/qb_quality.py` (runtime, stdlib)
- `scripts/qb_quality_eval.py` (offline, numpy)
- `tests/test_qb_quality.py`

Numbers are in `reports/qb_quality.json`. To rerun: `python scripts/qb_quality_eval.py` (about 3 minutes on
cached data; play-by-play aggregates to `.cache/qbq_pbp_{season}.json`).

## 1. What "good" means

**Rows.** Every starter's game from 2020 to 2026: 3,036 team-games where the QB took the most dropbacks,
15 or more.

**Target.** What his receivers scored per target in that game (PPR points per target, relative to the
league).

**Method.**
- Each measure is the QB's shrunk, point-in-time rate before the game.
- Each is scored by how much it cuts the target-weighted squared error against "league average".
- The fit uses earlier seasons only and scores 2021–2026.

| Measure (shrunk, before the game) | Receivers' pts/target | z | Team receiving pts/game | Team targets/game | Year-to-year r |
|---|---|---|---|---|---|
| EPA per dropback | **+7.4%** | 8.8 | +7.1% | 0.0% | 0.47 |
| Receivers' PPR points per target with him | **+7.3%** | 8.2 | +6.2% | −0.2% | 0.43 |
| Passing fantasy points per dropback | +6.5% | 8.2 | **+8.3%** | +0.6% | 0.42 |
| ANY/A | +6.0% | 7.2 | +6.9% | +0.2% | 0.34 |
| First downs per dropback (drive extension) | +5.8% | 6.8 | +6.2% | −0.1% | 0.52 |
| Success rate | +5.2% | 6.4 | +6.6% | 0.0% | 0.48 |
| Team points per drive in his starts | +4.9% | 6.1 | +5.3% | −0.1% | 0.39 |
| Series conversion in his starts | +4.5% | 6.0 | +5.3% | −0.2% | 0.47 |
| CPOE | +4.2% | 6.0 | +3.8% | −0.3% | 0.40 |
| Completed air yards per attempt (deep accuracy) | +2.8% | 4.6 | +1.2% | −0.2% | 0.38 |
| Sacks per dropback | +1.5% | 4.2 | +5.6% | **+2.3%** | 0.48 |
| Turnovers per dropback | +1.2% | 2.8 | +2.6% | +0.7% | 0.07 |
| Deep (20+ air yards) completion rate | +1.1% | 3.6 | +1.9% | −0.3% | 0.27 |
| Team plays per game in his starts | −0.3% | −2.2 | +1.1% | +1.4% | 0.20 |

Year-to-year r is the correlation of raw season rates for QBs with 250+ dropbacks in both seasons (n 150).

**The combined index ("good").** It is a ridge fit of receivers' points per target on his shrunk receiver
points per target plus his EPA per dropback, refitted rolling-origin for every season.
- It cuts the error by **+7.7% (z 8.6)**. It is better in all six seasons: 2021–2026 are +5.3, +4.8, +7.6,
  +10.2, +7.2 and +12.2%.
- Adding more measures did not help: all 14 together (ridge) scored +6.7% to +6.9%, and adding passing
  points per dropback scored +7.7%, which is the same.
- Runtime weights (fitted on 2020–2025): index = 1.027 + 0.286 × (ppt − league) + 0.299 × (EPA/dropback −
  league).
- The index is 1.0 at league level. This week's starters average about 1.00–1.01, because backups drag
  the league down.
- The weekly spread: the top 5 average 1.086, the median 1.005 and the bottom 5 0.910 (SD 0.059).

**Drive extension.** It is real but not the best signal.
- First-down rate, series conversion and points per drive predict receivers' efficiency at about +5%.
- They barely predict team plays per game. The only signal is his teams' own plays per game in his
  starts (+1.5%).
- Team targets per game follow sacks, because a sack is a pass that never got thrown. A volume index built
  from sacks, passing points per dropback and plays gains +2.8%, but it is worse in 2023 and 2024. That
  makes it too unstable to weight. It is used for display only, through `vol_index`.

**Settings.** Each was chosen on 2021–2025 only (the "sel" pooled score) and confirmed on 2026.
- **Prior strength.** k = 100 dropbacks (or targets). It beat 200, 400, 800 and 1,600 with the earlier
  decay of 0.6.
- **Season decay.** 0.3. It beat 0.15, 0.6 and 0.9.
- **Not re-tuned.** With decay 0.3, k = 50 and a 3× prior were marginally better on 2021–2025 (+0.1–0.2%
  of squared error, within noise). They were not re-tuned.
- **Prior for QBs with little history.** QBs with under 150 earlier dropbacks did worse in 2020–2025:
  - drafted in round 1: −7% receiver ppt and −0.04 EPA per dropback;
  - rounds 2–3: −6% and −0.08;
  - later rounds or undrafted: −8% and −0.10.

  Twice those offsets predicted best (×1, 1.5, 2 and 3 tried). They are the `PRIOR_DEV` constants, measured
  with decay 0.6 and within 0.03 of the final table. Without the draft prior, EPA scores +6.2% against
  +7.4% with it.
- **Opponent adjustment.** Each game is corrected for what that defense allowed, shrunk. It made no
  difference (±0.05%). It is kept for fairness.
- **Supporting cast.** There is no direct adjustment. Section 2 separates the QB from the receiver by
  comparing within the receiver's own season.

## 2. The effect on receivers (within receiver)

**Rows.** Receiver-games from 2020 to 2026 in which one QB took 80%+ of the dropbacks (15 or more).

**Method.**
- Receiver-season fixed effects, weighted by targets.
- Each QB is rated as he entered the season. A within-season rating partly reflects the same receivers'
  earlier games, and with fixed effects that biases the slope to zero (the in-season rating gives −0.08 ±
  0.23).
- SEs are clustered by receiver-season.
- Slopes are per unit of index. +0.1 is roughly a median starter against a top-3 one.

| Per target (WR+TE) | slope | z | mean |
|---|---|---|---|
| PPR points per target | **+1.56 ± 0.32** | 4.8 | 1.75 |
| Catch rate | +0.20 ± 0.08 | 2.6 | 0.66 |
| Yards per target | +5.9 ± 1.6 | 3.8 | 7.9 |
| TD per target | +0.127 ± 0.030 | 4.3 | 0.051 |
| Points per target, receiver-seasons with a QB change only (581) | +1.10 ± 0.37 | 3.0 | |
| WR / TE / RB points per target | +1.73 ± 0.40 / +1.14 ± 0.53 / +0.73 ± 0.57 | | |

**Pass-through.** A receiver keeps 63% (QB-change seasons) to 89% (all) of the QB's index gap in his own
points per target. The display uses 63%.

**Volume within team-season** (each QB rated at the start of the season):
- Per +0.1 of index, team targets rise by 1.4 a game (14.3 ± 5.9) and red-zone trips by 0.49 (± 0.13).
- Team points rise by 3.0 (± 0.8) and team receiving points by 6.6 (± 1.1, z 6.2).
- Drives fall by 0.19 (± 0.12): drives get longer, not more numerous.
- A receiver's own target share falls slightly (−0.08 per unit), because the extra targets are spread
  across the offense.
- Per receiver, targets a game don't move (−0.4 ± 0.8).

**Effect size.** A WR with a 25% target share gets 8 targets a game at 1.75 points a target. Top-5 against
bottom-5 QB is a gap of 0.176 in the index:
- Efficiency: 8 × 1.75 × 0.176 × 0.63 = **+1.6 points**. At 0.89 pass-through it is +2.2.
- Volume: 0.25 × 14.3 × 0.176 × 1.75 = **+1.1 points**.
- Total: **+2.7 points a game** (up to 3.3).

**The caveat.** The effect is concentrated in short changes.
- Compare the better-rated and worse-rated QB in the same receiver-season. When each QB started 1 game or
  more, the slope through zero is 1.4. With 2 or more games each it is 1.0. With 3 or more (373
  receiver-seasons) it is ≈ 0: points per target +0.005 ± 0.039.
- Spot starts by backups hurt receivers as the index says. Backups who keep the job are better than their
  prior, and the starters they replace were often declining.
- The in-season rating tracks those longer stints (slope ≈ 1.0 with 4+ games each).

## 3. Case studies (QB's index at the time; per-target lines are the receiver's)

| Receiver | Season | QB | G | QB index | Tgt/G | Pts/tgt | Catch | Yds/tgt | PPR/G |
|---|---|---|---|---|---|---|---|---|---|
| Smith-Njigba | 2024 | G. Smith | 16 | 1.02 | 7.8 | 1.85 | 72% | 8.4 | 14.7 |
| Smith-Njigba | 2025 | **Darnold** | 16 | **1.09** | 9.8 | **2.15** | 73% | 10.8 | **21.2** |
| Smith-Njigba | 2026 | Darnold | 6 | 1.05 | 11.2 | 2.21 | 70% | 10.6 | 25.2 |
| Smith-Njigba | 2026 | Lock | 4 | 0.98 | 10.5 | 2.66 | 76% | 11.9 | 28.0 |
| D. Smith | 2026 | Hurts | 3 | 1.04 | 9.0 | 1.80 | 70% | 8.7 | 16.2 |
| D. Smith | 2026 | **Milton** | 1 | **0.86** | 12.0 | **0.76** | 42% | 3.4 | 9.1 |
| D. Smith | 2026 | McKee | 1 | 0.89 | 14.0 | 1.46 | 50% | 5.4 | 20.5 |
| T. Hill | 2024 | Huntley | 4 | 0.90 | 7.2 | 1.47 | 72% | 7.5 | 11.2 |
| T. Hill | 2024 | Tagovailoa | 10 | 1.07 | 8.1 | 1.93 | 65% | 8.3 | 15.8 |
| J. Ferguson | 2024 | Rush | 5 | 0.89 | 5.0 | 1.10 | 60% | 5.0 | 5.1 |
| J. Ferguson | 2024 | Prescott | 5 | 1.03 | 7.6 | 1.40 | 74% | 6.6 | 10.6 |
| M. Andrews | 2022 | Jackson | 10 | 1.03 | 7.9 | 1.80 | 66% | 7.6 | 14.5 |
| M. Andrews | 2022 | Huntley | 4 | 0.90 | 7.0 | 1.50 | 68% | 8.2 | 10.5 |
| C. Lamb | 2024 | Rush | 6 | 0.88 | 9.7 | 1.82 | 72% | 8.8 | 17.8 |
| C. Lamb | 2024 | Prescott | 6 | 1.03 | 9.7 | 1.97 | 66% | 9.0 | 19.3 |
| J. Chase | 2023 | Browning | 6 | 0.99 | 6.5 | 1.88 | 74% | 9.8 | 12.2 |
| J. Chase | 2023 | Burrow | 9 | 1.01 | 11.0 | 1.83 | 70% | 8.3 | 20.1 |
| J. Chase | 2025 | Flacco | 5 | 0.91 | 14.4 | 1.50 | 65% | 6.8 | 21.5 |

**Smith-Njigba.**
- Darnold rated in the 95th percentile of starters at Week 10 of 2025 (1.13), against Geno Smith at
  about league average.
- Smith-Njigba's points per target rose 16% and his targets rose by 2 a game. His points a game went from
  14.7 to 21.2.
- The index explains about +0.1 points per target and +1 point a game of that. The rest is his own
  breakout and the targets other receivers left behind.
- In 2026 he has scored more per target with Lock (4 games) than with Darnold. The sample is small, but it
  is a reminder that the receiver's own growth is the larger part of his jump.

**DeVonta Smith.**
- Milton's game (index 0.86, 6th percentile) cost him 1.04 points per target on 12 targets.
- The model expects −15% per target, about −1.6 points on 12 targets. The actual loss was −12.5 points. One
  game is mostly noise.

**The other cases.** Hill, Ferguson and Andrews all lost 15–30% per target with a backup, which is in line
with or above the index. Chase 2025 is the volume counter-case: Flacco threw a lot, so Chase's points a
game held up while his points per target fell.

## 4. Does it improve the projections? (rolling origin 2021–2026, % of MAE, + = better)

**Factors tested.** All are point-in-time, on the expected starter before kickoff (`qb_context`):
- `qb_good`: the starter's index − 1. In QB rows it is the QB's own index.
- `qb_good_delta`: the starter's index minus the index of the QBs behind the player's last 4 games,
  weighted by his targets.
- `qb_good_pts`: expected targets × his points per target × (now ÷ then − 1). This is the usage model's
  efficiency change, in points.
- `qb_vol_pts`: target share × 14 × delta × points per target. This is the team-volume change, in points.
- `qb_up` and `qb_up_pts`: the same for upgrades only.
- `vol → vol_qb`: the usage model's `vol` replaced by `vol + qb_good_pts`.

**Usage model alone** (`vol` against `vol` with the QB terms), pooled with season wins or ties:

| Position | Efficiency vs QBs behind him (×1) | ×0.5 | Efficiency vs league | + team volume |
|---|---|---|---|---|
| RB | −0.04% (4/6) | −0.02% | −0.03% | −0.06% |
| WR | −0.06% (3/6) | −0.01% | −0.26% (z −2.3) | −0.12% |
| TE | +0.07% (6/6) | +0.05% | −0.20% | +0.08% |

- "vs league" double counts: his own history already carries his QB.
- On QB-change rows only (|delta| ≥ 0.03): WR −0.06%, TE +0.5% (z 1.1).
- The usage model over-projects these rows whatever the QB does. Actual ÷ `vol` is 0.84 for a downgrade
  of 0.08 or more and 0.79 for an upgrade of 0.08 or more, against 0.96 on unchanged rows. Changes come
  with other disruption.

**Decision matrix**, pooled % (z, seasons won or tied out of 6). Each line is the best 1–2 variants per
position; every variant is in the JSON.

| Design | Position | Variant | Pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|
| own | RB | + qb_good_pts + qb_vol_pts | **+0.11% (z 2.2, 6/6)** | 0.00 | +0.12 | +0.08 | +0.25 | +0.09 | +0.15 |
| own | RB | + qb_good_delta | −0.06% (z −2.1) | −0.01 | −0.03 | −0.20 | −0.03 | −0.01 | −0.11 |
| own | WR | + qb_up (upgrades only) | +0.15% (z 2.6, 6/6) | +0.34 | +0.11 | +0.11 | +0.17 | +0.23 | −0.07 |
| own | WR | + qb_good | +0.03% (z 1.0) | +0.20 | −0.08 | +0.02 | +0.02 | +0.01 | +0.01 |
| own | TE | + all QB terms | +0.12% (z 1.2, 6/6) | +0.26 | +0.37 | −0.16 | +0.06 | +0.19 | +0.02 |
| own | QB | + qb_good | −0.33% (z −1.6) | −0.26 | +0.08 | −0.63 | −0.31 | −0.34 | −0.51 |
| own_split | RB | + qb_good_pts + qb_vol_pts | +0.06% (z 0.5) | +0.50 | −0.18 | −0.12 | +0.09 | +0.04 | −0.02 |
| own_split | WR | + qb_up | +0.11% (z 1.4) | +0.37 | −0.16 | +0.34 | −0.12 | +0.38 | −0.16 |
| own_split | TE | + qb_good_pts + qb_vol_pts | +0.07% (z 0.6) | −0.54 | −0.13 | +0.12 | +0.12 | +0.42 | +0.37 |
| live: RB helped | RB | + qb_good_pts + qb_vol_pts | +0.03% (z 0.9) | +0.08 | −0.13 | −0.02 | −0.03 | +0.19 | +0.07 |
| live: WR all | WR | + qb_good_pts | +0.01% (z 0.2) | +0.11 | −0.07 | +0.02 | −0.03 | −0.01 | +0.03 |
| live: TE split | TE | vol → vol_qb | +0.02% (z 2.1, 6/6) | +0.02 | 0.00 | 0.00 | 0.00 | +0.06 | +0.03 |
| live: QB all | QB | + qb_good | −0.04% (z −0.5) | −0.02 | −0.02 | −0.11 | +0.02 | −0.09 | −0.01 |

- **Nothing passes.** The closest are:
  - "own" RB + qb_good_pts + qb_vol_pts, which meets 2 SE and 6/6 seasons but gains 0.11%, against a 0.5%
    floor;
  - "own" WR + qb_up, which is under 0.5% and worse on 2026.
- **Our own projection against Sleeper's is unchanged** (pooled):
  - RB "own" −7.37% becomes −7.32% with every QB term;
  - WR −0.24% becomes −0.24%;
  - TE +0.46% becomes +0.58%;
  - QB +0.86% becomes +0.54%.

  The RB gap is not a QB gap.
- **QB-change rows only** (2,248 WR, 1,279 RB and 969 TE rows over six seasons). The best gains are:
  - "own_split" TE + all terms: +0.9% (z 1.6);
  - "own" RB + all terms: +0.5% (z 1.9);
  - live WR + qb_good_pts: +0.1%.

  None reaches 2 SE.

**What Sleeper misses.** These are residuals, actual minus Sleeper, on graded rows 2021–2026.
- When the starter is 0.08 or more better than the QBs behind a player's recent numbers (a starter back
  from injury, or a benching that upgrades), players beat Sleeper's projection:
  - WR score 1.15× it (n 254);
  - RB 1.27× (n 149);
  - TE 1.02× (n 101).
- After a downgrade of the same size Sleeper is about right: WR 1.01×, RB 1.05×, TE 0.78× (n 164).
- The slopes on the delta are WR +3.1 ± 1.6, RB +5.3 ± 2.0 and TE +3.6 ± 2.2 points per unit.
- It is the one real gap. It is also too rare to move the error.

## 5. Display (players[].qb)

`qb_quality.describe(...)` and `receiver_qb(U, season, week, team, exp_targets, ppt, window, share)`
return:

```json
{"starter": "S.Darnold", "good_pct": 95, "pts_effect": 1.8,
 "basis": "S.Darnold ranks in the 95th percentile of this week's starters (based on 424 weighted dropbacks). From his receivers' points per target and his EPA per dropback, pass catchers are expected to score 12% more per target than with an average starter. On 8.0 expected targets that is +1.8 pts a game."}
```

- `good_pct` is the index's percentile among this week's expected starters.
- `pts_effect` = expected targets × points per target × (index ÷ starters' average − 1) × 0.63, plus
  target share × 14 × (index − average) × points per target.
- When the receiver's recent numbers came with a different QB (|gap| ≥ 0.03), the basis adds a sentence
  saying so.

## Tried and dropped
- Points per target scaled by the QB against the league, rather than against the QBs behind his targets.
  It double counts and is worse at every position.
- An upgrade-only usage adjustment (`vol + qb_up_pts`) is −0.4 to −0.6% at every position, because `vol`
  already over-projects QB-change rows.
- Within-season QB rating in the fixed-effects effect estimate, which is biased to zero (see section 2).
- A QB's own index as a factor in QB rows: −0.33% in "own" and −0.04% in "all". `qb_own` already carries
  efficiency.
