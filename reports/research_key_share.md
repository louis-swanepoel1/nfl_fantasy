# Key-teammate cut (spikes.KEY_SHARE): derived from data

Research only. Nothing live changed, no switch added. Pre-registration: `reports/registry/key_share.jsonl`
(`scripts/dev/keyshare/reg.py`); rows: `reports/research_key_share/rows.json.gz` (sha256 `344930dc59d8f5a3...`);
scoring: `scripts/dev/keyshare/score.py`; every number: `reports/research_key_share.json`.

**What is judged.** KEY_SHARE decides which out teammate makes Waivers surface up to 3 free agents from his group.
So the test is what those surfaced players did: how often they would have started in a 12-team PPR lineup (hit:
top-24 RB/WR, top-12 TE that week) and how far they beat our number for them (lift = actual minus our number, the
miss in fantasy points). "Net lift" takes off what the same kind of player does with no teammate out.

### RB: surfaced players at today's cut (0.4) and at the walk-forward cut

| Seasons | Cut used | Today: n | hit | lift | net lift | Derived: n | hit | lift | net lift |
|---|---|---|---|---|---|---|---|---|---|
| 2021-26 (merged) | 0.05, 0.5, 0.7 | 31 | 6.5% | +0.02 | +0.27 | 57 | 10.5% | +0.42 | +1.62 |
| **2021-26** | walk-forward | 31 | 6.5% | +0.02 | +0.27 | 57 | 10.5% | +0.42 | +1.62 |

Rows per season (today / derived): 2021 10/49, 2022 4/3, 2023 5/0, 2024 4/0, 2025 3/2, 2026 5/3.

### REC: surfaced players at today's cut (0.2) and at the walk-forward cut

| Seasons | Cut used | Today: n | hit | lift | net lift | Derived: n | hit | lift | net lift |
|---|---|---|---|---|---|---|---|---|---|
| 2021-22 (merged) | 0.05 | 82 | 12.2% | +1.80 | +0.86 | 790 | 14.4% | +1.35 | +0.40 |
| 2023 | 0.05 | 36 | 5.6% | +1.55 | +0.61 | 277 | 14.4% | +1.71 | +0.76 |
| 2024 | 0.05 | 79 | 10.1% | +1.03 | +0.05 | 334 | 14.1% | +2.09 | +1.13 |
| 2025 | 0.05 | 54 | 7.4% | +1.66 | +0.64 | 367 | 11.7% | +1.08 | +0.06 |
| 2026 | 0.05 | 39 | 15.4% | +1.75 | +0.73 | 236 | 14.8% | +1.14 | +0.11 |
| **2021-26** | walk-forward | 290 | 10.3% | +1.53 | +0.55 | 2004 | 13.9% | +1.45 | +0.47 |

Rows per season (today / derived): 2021 26/366, 2022 56/424, 2023 36/277, 2024 79/334, 2025 54/367, 2026 39/236.

Columns: n = surfaced player-weeks. "Derived" is the cut each season would have been served walk-forward (picked on
the seasons before it). Seasons with under 30 rows on either side are merged with their neighbours; RB has so few
rows that all six seasons merge into one line.

## Verdict

- **RB (carry share): thin, not derivable for this group: today's cut stands.** 171 surfaced rows in seven seasons at a
  share of 0.10 or more (the bar is about 300), 31 at today's 0.40. The walk-forward pick moved between
  0.05, 0.5 and 0.7 from season to season. Pooled gain against today's cut +0.259 points a row
  (SE 0.130, z +1.99), nearly all of it from 2021, when the pick came from 2020 alone.
  The registered rule on its own would pass (better pooled, no season under z -2, `protocol.verdict` path
  "sound"), but a thin group gets no value of its own and carries and targets share no pooled value to
  borrow. Today's 0.40 stays. What would make it derivable: real weekly rosters (who was in fact a free agent), so
  the team's second back counts as a candidate; with the share-rank proxy he never does, and he is the player
  this sign is about.
- **REC (WR and TE, target share): measured, stands: the pick is the extended grid's edge, which is never an answer.** The data points
  lower than today's 0.20: pooled gain +0.388 points a row (SE 0.123, z +3.15), no season
  under z -2, `protocol.verdict` path "small win". But every season's pick is 0.05, the floor of the row pack
  (an absent teammate needs a 0.05 share to be in it), so the curve never turns down inside the data. The
  registration says a grid edge is never the answer, so no value is adopted and no switch module is written.
  What would make it derivable: rebuild the pack with absent teammates under 0.05 (`rows.MIN_SHARE` to 0), register
  a new primary on a grid from 0.0, and score again. The useful reading meanwhile is the plateau: 0.05 to 0.125.

Season by season, gain in net points per row against today's cut (2026 is one season among six):
- RB: 2021 +1.814 (z +2.6, 39 of 49 rows change), 2022 -0.006 (z -1.0, 1 of 45 rows change), 2023 +0.075 (z +1.0, 5 of 37 rows change), 2024 -0.401 (z -1.1, 4 of 24 rows change), 2025 +0.043 (z +1.0, 1 of 20 rows change), 2026 +0.028 (z +1.0, 2 of 44 rows change).
- REC: 2021 -0.003 (z -0.0, 340 of 366 rows change), 2022 +0.583 (z +2.0, 368 of 424 rows change), 2023 +0.680 (z +1.9, 241 of 277 rows change), 2024 +1.115 (z +4.0, 255 of 334 rows change), 2025 -0.036 (z -0.1, 313 of 367 rows change), 2026 -0.011 (z -0.0, 197 of 236 rows change).

Rows the change targets (in at one cut, out at the other), pooled: RB +1.61 (z +2.37, n 52);
REC +0.46 (z +3.22, n 1714).

## Lift and hit by share cell (2021-26, surfaced rows)

Cells are 0.025 wide; neighbours under 30 rows are merged and marked. Net lift uses the 2020-26 baseline.

**RB**

| Largest known-out share | n | hit | lift | net lift |
|---|---|---|---|---|
| 0.050-0.075 | 42 | 9.5% | +0.77 | +0.15 |
| 0.075-0.100 | 41 | 12.2% | +1.41 | +0.79 |
| 0.100-0.175 (merged) | 34 | 2.9% | -0.17 | -0.79 |
| 0.175-0.250 (merged) | 31 | 6.5% | +0.42 | -0.20 |
| 0.250-0.350 (merged) | 33 | 9.1% | +0.71 | +0.08 |
| 0.350+ (merged) | 38 | 7.9% | +0.34 | -0.28 |

**REC**

| Largest known-out share | n | hit | lift | net lift |
|---|---|---|---|---|
| 0.050-0.075 | 418 | 13.6% | +1.18 | +0.12 |
| 0.075-0.100 | 314 | 14.6% | +1.15 | +0.09 |
| 0.100-0.125 | 321 | 13.7% | +1.25 | +0.18 |
| 0.125-0.150 | 277 | 17.0% | +2.02 | +0.96 |
| 0.150-0.175 | 222 | 14.9% | +1.52 | +0.47 |
| 0.175-0.200 | 162 | 13.6% | +1.93 | +0.87 |
| 0.200-0.225 | 98 | 13.3% | +1.48 | +0.42 |
| 0.225-0.250 | 57 | 8.8% | +1.99 | +0.92 |
| 0.250-0.275 | 61 | 11.5% | +1.64 | +0.57 |
| 0.275-0.300 | 38 | 5.3% | +0.75 | -0.31 |
| 0.300+ (merged) | 36 | 8.3% | +1.56 | +0.51 |

For REC the lift over the no-sign baseline is small from 0.05 to 0.125 (about +0.1 a row) and clear from 0.125 up
(+0.4 to +1.0), apart from one cell at 0.275. For RB no cell stands clear of zero.

### The same, cumulative (every event at or above the cut)

**RB**

| Cut | n | hit | lift | net lift | U (net points) |
|---|---|---|---|---|---|
| 0.05 | 219 | 8.2% | +0.61 | -0.01 | -2.7 |
| 0.075 | 177 | 7.9% | +0.57 | -0.05 | -8.9 |
| 0.1 | 136 | 6.6% | +0.32 | -0.30 | -41.1 |
| 0.125 | 121 | 7.4% | +0.39 | -0.24 | -29.0 |
| 0.15 | 108 | 7.4% | +0.42 | -0.20 | -21.8 |
| 0.175 | 102 | 7.8% | +0.48 | -0.14 | -14.2 |
| 0.2 | 94 | 8.5% | +0.58 | -0.04 | -3.7 |
| 0.225 | 82 | 8.5% | +0.45 | -0.18 | -14.5 |
| 0.25 | 71 | 8.5% | +0.51 | -0.11 | -8.0 |
| 0.275 | 65 | 7.7% | +0.40 | -0.23 | -14.9 |
| 0.3 | 59 | 6.8% | +0.49 | -0.13 | -7.7 |
| 0.325 | 49 | 6.1% | +0.07 | -0.56 | -27.3 |
| 0.35 | 38 | 7.9% | +0.34 | -0.28 | -10.8 |
| 0.375 | 34 | 8.8% | +0.54 | -0.09 | -2.9 |
| 0.4 | 31 | 6.5% | +0.02 | -0.61 | -18.8 |
| 0.425 | 26 | under 30 rows | - | - | -8.6 |
| 0.45 | 19 | under 30 rows | - | - | -1.7 |
| 0.475 | 17 | under 30 rows | - | - | -1.7 |
| 0.5 | 12 | under 30 rows | - | - | +8.9 |
| 0.55 | 8 | under 30 rows | - | - | +7.1 |
| 0.6 | 5 | under 30 rows | - | - | +3.6 |

**REC**

| Cut | n | hit | lift | net lift | U (net points) |
|---|---|---|---|---|---|
| 0.05 | 2004 | 13.9% | +1.45 | +0.39 | +778.3 |
| 0.075 | 1586 | 14.0% | +1.52 | +0.46 | +730.2 |
| 0.1 | 1272 | 13.8% | +1.61 | +0.55 | +702.3 |
| 0.125 | 951 | 13.9% | +1.74 | +0.68 | +643.8 |
| 0.15 | 674 | 12.6% | +1.62 | +0.56 | +378.6 |
| 0.175 | 452 | 11.5% | +1.67 | +0.61 | +275.5 |
| 0.2 | 290 | 10.3% | +1.53 | +0.46 | +134.2 |
| 0.225 | 192 | 8.8% | +1.55 | +0.49 | +93.3 |
| 0.25 | 135 | 8.9% | +1.37 | +0.30 | +41.0 |
| 0.275 | 74 | 6.8% | +1.14 | +0.08 | +6.2 |
| 0.3 | 36 | 8.3% | +1.56 | +0.51 | +18.2 |
| 0.325 | 21 | under 30 rows | - | - | +17.3 |
| 0.35 | 12 | under 30 rows | - | - | -7.6 |
| 0.375 | 6 | under 30 rows | - | - | -6.6 |

## The no-sign baseline

The same kind of player (top 3 free-agent proxies by our number) in team-weeks with no absent teammate of a 0.10
share or more. Our number is a median, so the mean lift is above zero even with no sign.

**RB**

| Seasons | RB: lift / hit / n |
|---|---|
| 2020 | -1.44 / 11.2% / 304 |
| 2021 | +0.91 / 8.9% / 395 |
| 2022 | +0.86 / 8.0% / 438 |
| 2023 | +0.87 / 7.0% / 372 |
| 2024 | +0.73 / 5.6% / 340 |
| 2025 | +0.93 / 7.1% / 381 |
| 2026 | +1.43 / 11.0% / 210 |
| **2020-26** | +0.62 / 8.2% / 2440 |

**REC**

| Seasons | TE: lift / hit / n | WR: lift / hit / n |
|---|---|---|
| 2020 | +0.95 / 16.7% / 406 | +1.01 / 13.6% / 751 |
| 2021 | +1.28 / 21.2% / 410 | +0.63 / 10.9% / 823 |
| 2022 | +1.14 / 22.5% / 413 | +0.98 / 12.4% / 752 |
| 2023 | +1.33 / 19.9% / 376 | +0.90 / 9.8% / 891 |
| 2024 | +1.02 / 20.7% / 386 | +1.37 / 13.1% / 803 |
| 2025 | +1.69 / 21.1% / 331 | +0.95 / 12.2% / 870 |
| 2026 | +1.07 / 23.0% / 226 | +1.24 / 13.5% / 591 |
| **2020-26** | +1.21 / 20.6% / 2548 | +1.00 / 12.1% / 5481 |

## The three readings

- **RB.** Walk-forward pick (2020-25, proposed for 2026 on): **0.5**; season by season 0.05, 0.5, 0.7, 0.7, 0.5, 0.5. Pooled optimum 2021-26: **0.5**, team-season bootstrap interval 0.05 to 0.7 (1000 resamples). Plateau centre: **0.275** (grid values within 1 SE of the best: 0.05 to 0.8, 20 of 25). Today's 0.4 is inside the interval and off the plateau.
- **REC.** Walk-forward pick (2020-25, proposed for 2026 on): **0.05** (the extended edge); season by season 0.05, 0.05, 0.05, 0.05, 0.05, 0.05. Pooled optimum 2021-26: **0.05** (the extended edge), team-season bootstrap interval 0.05 to 0.125 (1000 resamples). Plateau centre: **0.075** (grid values within 1 SE of the best: 0.05 to 0.125, 4 of 25). Today's 0.2 is outside the interval and off the plateau.

Today's value is the control and scores exactly 0 (asserted in the run).

## Every variant

Gain = net points per row against today's cut, paired on identical rows, SE clustered by team-game; for
nested_net_hit the gain is in hit rate.

| Variant | Group | Cuts 2021..26 | Proposed | Pooled gain | SE | z | Seasons z (2021..26) | Rows changed |
|---|---|---|---|---|---|---|---|---|
| nested_net_lift | RB | 0.05 0.5 0.7 0.7 0.5 0.5 | 0.5 | +0.2587 | 0.1297 | +1.99 | +2.6 -1.0 +1.0 -1.1 +1.0 +1.0 | 52 of 219 |
| nested_net_lift | REC | 0.05 0.05 0.05 0.05 0.05 0.05 | 0.05 (edge) | +0.3878 | 0.1231 | +3.15 | -0.0 +2.0 +1.9 +4.0 -0.1 -0.0 | 1714 of 2004 |
| nested_net_hit | RB | 0.125 0.125 0.7 0.2 0.2 0.2 | 0.2 | -0.0032 | 0.0104 | -0.31 | +0.3 -5.7 +1.6 +1.1 -2.5 -3.3 | 68 of 219 |
| nested_net_hit | REC | 0.05 0.05 0.275 0.05 0.45 0.45 | 0.45 | +0.0045 | 0.0052 | +0.85 | -0.2 +0.3 +1.9 +0.6 +1.9 -0.3 | 1080 of 2004 |
| absent_any_dnp | RB | 0.05 0.05 0.05 0.05 0.15 0.15 | 0.15 | +1.0562 | 0.1665 | +6.34 | +8.1 +5.1 +0.7 +1.6 +1.2 +1.4 | 378 of 498 |
| absent_any_dnp | REC | 0.05 0.05 0.05 0.05 0.05 0.05 | 0.05 (edge) | +0.4894 | 0.0925 | +5.29 | +1.0 +2.1 +2.9 +3.9 +1.4 +1.6 | 2815 of 3365 |
| fa_below_top3 | RB | 0.05 0.225 0.225 0.225 0.225 0.225 | 0.225 | +1.3911 | 0.4255 | +3.27 | +2.9 +1.7 -1.0 +0.0 +1.0 -1.0 | 16 of 54 |
| fa_below_top3 | REC | 0.05 0.05 0.05 0.05 0.05 0.05 | 0.05 (edge) | +0.3340 | 0.1024 | +3.26 | +0.6 +1.9 +2.2 +2.5 +0.7 +0.2 | 1672 of 1947 |
| surfaced_top1 | RB | 0.425 0.5 0.7 0.7 0.5 0.5 | 0.5 | -0.0230 | 0.0633 | -0.36 | +1.4 -1.0 +1.0 -1.1 +1.0 +1.0 | 12 of 174 |
| surfaced_top1 | REC | 0.05 0.05 0.075 0.075 0.05 0.05 | 0.05 (edge) | +0.4670 | 0.2299 | +2.03 | +0.1 +0.3 +1.5 +3.5 -0.2 +0.0 | 537 of 672 |
| first_game_only | RB | 0.225 0.425 0.45 0.45 0.45 0.45 | 0.45 | +0.0883 | 0.0594 | +1.49 | +0.0 +0.0 +1.2 +1.0 +0.0 +1.1 | 10 of 78 |
| first_game_only | REC | 0.05 0.05 0.05 0.05 0.05 0.05 | 0.05 (edge) | +0.5279 | 0.1647 | +3.20 | +0.4 +1.9 +1.6 +4.0 -0.9 +0.7 | 822 of 1058 |
| wr_te_split (WR) | REC | 0.05 0.05 0.05 0.05 0.05 0.05 | 0.05 (edge) | +0.3973 | 0.1505 | +2.64 | +0.3 +2.0 +1.6 +3.2 -0.6 -0.8 | 1188 of 1388 |
| wr_te_split (TE) | REC | 0.05 0.05 0.05 0.05 0.05 0.05 | 0.05 (edge) | +0.4080 | 0.2109 | +1.93 | -0.7 +0.7 +1.1 +2.4 +0.5 +1.0 | 526 of 616 |

- **today (control):** exactly 0 in every season, both groups.
- **nested_net_hit:** on "would start" the sign does not help. Surfaced receivers hit 10.3% at today's cut and
  13.9% at 0.05, against a no-sign baseline of 12.1% (WR) and 20.6% (TE). The hit objective's
  proposed cut is 0.45 for REC (no event reaches it: surface nobody) and 0.2 for RB; RB has seasons under z -2
  on it (2022, 2025, 2026).
- **pooled_optimum:** in the three readings above. On the hit objective (200 resamples): RB 0.475
  (interval 0.125 to 0.7), REC 0.45 (interval 0.075 to 0.45).
- **wr_te_split:** pooled optimum WR 0.075 (interval 0.05 to 0.125), TE 0.05
  (interval 0.05 to 0.375). Difference 0.025, SE 0.0795, z 0.31: under 2 SE,
  so one value for WR and TE.
- **absent_any_dnp, fa_below_top3, surfaced_top1, first_game_only:** the same direction for REC under every
  definition (the pick stays on the floor, pooled z +2.0 to +5.3). RB picks move with the definition (0.15, 0.225,
  0.5, 0.45), which is what a thin group looks like.

## Pick-right on close pairs

Our number on each surfaced player against each non-surfaced free-agent proxy at his position in the same
team-week (`pairwise.hit_rate`, close = 3 points), 2021-26.

| Group | Events | Pairs | Pick-right | Close pairs | Pick-right, close |
|---|---|---|---|---|---|
| RB | today's cut (0.4) | 0 | - | 0 | - |
| RB | the walk-forward pick (0.5) | 0 | - | 0 | - |
| RB | no absence of 0.10+ | 3 | 66.7% | 1 | 0.0% |
| REC | today's cut (0.2) | 214 | 76.2% | 107 | 69.6% |
| REC | the walk-forward pick (0.05) | 1585 | 74.2% | 700 | 64.3% |
| REC | no absence of 0.10+ | 6890 | 76.1% | 2497 | 62.9% |

RB has almost no pairs: few teams have a fourth candidate back who played. For REC our ordering is right on
close pairs about as often with the sign as without it; the higher rate at today's cut rests on 107 close pairs.

## Limits

- **Outcome rows are played rows only.** The walk-forward file has no number for a player who did not play, so
  a surfaced player who then sat is missing, from events and baseline alike.
- **2026 covers Weeks 2-12** (where the walk-forward numbers end).
- **The free-agent proxy is share rank, not real rosters.** A candidate is anyone below his team's top 2 by prior
  share. A second back who is on the wire in our league is not a candidate here; a deep-roster stash is.
- **Our number is own_model's walk-forward, not the served Blend.** The Blend's own handling of a teammate out
  could leave less lift on the table than this shows.
- The baseline is "no absent teammate of 0.10 or more", so events from 0.05 to 0.10 sit in the baseline too. Their
  net lift is close to zero partly for that reason.
- A known-out teammate is one whose matrix row says Out, Doubtful or a reserve status, or who has no row. Many
  reserve-list players have a clean row and do not count (the row builder's report); absent_any_dnp is the
  check on that. For REC it points the same way. For RB it does not leave the answer alone: see the review note
  at the end.
- The sum objective rewards volume: a lower cut that adds rows a little over the baseline wins on net points even
  if the page would then show a line on most team-weeks with any absence (2,004 rows against 290 in six seasons).
  Whether the page wants that many lines is a display call the numbers do not make.

## Wiring note (nothing wired)

No derived cut passed, so there is no `scripts/derived_keyshare.py`. If one is adopted later, the readers of
`spikes.KEY_SHARE` are `spikes.key_mates`, `spikes.key_doubts`, `with_without.TGT_KEY` / `CAR_KEY`, `good_stash`,
`go_for_it.KEY_SHARE` and `blend_model.TRIG_KEY_*`. The last is a Blend input pinned by a test: following it
would need a `FIELDS_VERSION` bump and a `blend-train` rebuild, which the owner approves.

## MATE_SHARE

`spikes.MATE_SHARE` (today RB 0.30 of carries, WR and TE 0.15 of targets) is the out teammate's share at which a candidate in Players to gamble on gets the "teammate out" sign (`spikes.triggers`' mates filter). Registered as `mate_share_cut` in the same commit as the first idea, before any row was built.

- **Unit:** every free-agent-proxy candidate row (below the team's top 2 of the group), any rank by our number; s is the largest known-out same-group teammate share.
- **Grid:** 0.05 to 0.4 step 0.025, extended up to 0.8. There is no extension down: the row pack holds no absence under 0.05, so a pick of 0.05 is an edge and never an answer.
- **Baseline:** the same candidates in team-week-groups with no known-out teammate of share 0.05 or more (the rows allow it: every absence in the pack is 0.05 or more, so these are the team-weeks with no known absence at all). The first idea's 0.10 bar would put this grid's 0.05 to 0.10 events inside their own baseline. The literal 0.10 reading is the diagnostic `baseline_s10`, registered before scoring.
- **Scoring:** as the first idea: nested walk-forward pick (2020 warm-up), paired against today's cut on identical rows (every candidate row of an event with a known-out share of 0.05 or more), SE clustered by team-game, `protocol.verdict` with `protocol.season_check`.

### Verdict

- **RB: thin, not derivable for this group: today's cut stands.** Today 0.3; walk-forward pick 0.375 (by season 0.05, 0.05, 0.35, 0.375, 0.375, 0.375). Pooled gain +0.255 net points a row (SE 0.165, z +1.54); season z +2.5, -0.1, +0.6, -0.8, +1.1, +0.4 (82 of 219 rows change). Rows that change: +1.00 (z +1.92, n 82). `protocol.verdict`: adopt True, path sound; seasons below z -2: none. Candidate rows 2020-26: 2615 in all, 273 in events, 172 at a share of 0.10 or more (thin: under 300).
- **REC: measured, stands: the pick is the extended grid's edge, which is never an answer.** Today 0.15; walk-forward pick 0.05 (edge) (by season 0.05, 0.05, 0.05, 0.05, 0.05, 0.05). Pooled gain +0.207 net points a row (SE 0.068, z +3.04); season z +1.0, +1.4, +1.5, +3.5, -0.0, -0.1 (2263 of 3350 rows change). Rows that change: +0.31 (z +3.06, n 2263). `protocol.verdict`: adopt True, path small win; seasons below z -2: none. Candidate rows 2020-26: 16598 in all, 3820 in events, 2361 at a share of 0.10 or more.

### What the numbers say

- **RB is thin and flat.** 172 candidate rows at a share of 0.10 or more in seven seasons (the bar is about 300)
  and 59 at today's cut in 2021-26. Every grid value is within 1 SE of the best (the plateau is the whole grid),
  the pooled optimum is the floor and the walk-forward pick moves from 0.05 to 0.375. The registered rule alone
  would pass on the sound path (z +1.54, worst season z -0.8), but nearly all of the gain is 2021, whose cut and
  baseline come from 2020 alone (the 2020 RB baseline is -1.47 against +0.7 to +1.4 in later seasons). As for
  KEY_SHARE, a thin group gets no value.
- **REC points below 0.15 but cannot say how far.** Every season's pick is 0.05, the row pack's floor, and an
  edge is never an answer. Per row, the net lift is +0.05 to +0.15 in the cells from 0.05 to 0.125 and +0.3 to
  +0.7 in the cells from 0.125 to 0.275 (cell table): the step in lift per row is at 0.125, one grid step under
  today's 0.15. The sum objective takes the lower cells because they are a little over the baseline and many
  (3,350 rows at 0.05 against 1,087 at 0.15 in six seasons).
- **The sign marks players who beat our number, not players who would start.** On the hit objective no cut
  gains for REC (z +0.40) and RB loses (z -1.13, with 2024 at z -7.3 on 24 rows). Candidates at today's REC cut
  start 8.6% of the time, about what the same players do with no teammate out (baseline table).
- **The baseline reading changes nothing.** With the first idea's 0.10 bar (`baseline_s10`) the picks are the
  same and the pooled z is +2.47 (REC) and +1.43 (RB).
- **Two baselines appear in the tables.** The lead tables net each season against its own nested baseline; the
  cell and cut tables use the pooled 2020-26 baseline. That is why RB at today's cut reads +0.64 net in the lead
  table and -0.12 in the cut table: the 2021 rows are netted against 2020's low baseline.
- **To make REC derivable:** rebuild the pack with absent shares under 0.05 (`rows.MIN_SHARE` to 0) and register
  a new primary on a grid from 0.0, for both cuts at once. A per-row objective with a minimum n would also answer
  the volume question the sum objective leaves open.
- **Nothing is wired.** No cut passed for either constant, so there is no `scripts/derived_keyshare.py`. The
  reader of `spikes.MATE_SHARE` is `spikes.triggers`' mates filter (the `mate_out` sign); `spikes.py` is unchanged.

### Lead tables (candidate player-weeks 2021-26)

hit = would start in a 12-team PPR lineup; lift = actual minus our number; net = lift minus the no-sign baseline. Seasons with under 30 rows on either side are merged.

### RB: candidates at today's cut (0.3) and at the walk-forward cut

| Seasons | Cut used | Today: n | hit | lift | net lift | Derived: n | hit | lift | net lift |
|---|---|---|---|---|---|---|---|---|---|
| 2021-26 (merged) | 0.05, 0.35, 0.375 | 59 | 6.8% | +0.49 | +0.64 | 113 | 8.0% | +0.43 | +1.06 |
| **2021-26** | walk-forward | 59 | 6.8% | +0.49 | +0.64 | 113 | 8.0% | +0.43 | +1.06 |

Rows per season (today / derived): 2021 14/49, 2022 12/45, 2023 10/6, 2024 7/5, 2025 5/3, 2026 11/5.

### REC: candidates at today's cut (0.15) and at the walk-forward cut

| Seasons | Cut used | Today: n | hit | lift | net lift | Derived: n | hit | lift | net lift |
|---|---|---|---|---|---|---|---|---|---|
| 2021 | 0.05 | 154 | 9.1% | +0.97 | +0.03 | 619 | 10.0% | +1.11 | +0.17 |
| 2022 | 0.05 | 234 | 8.6% | +1.66 | +0.78 | 725 | 9.9% | +1.36 | +0.48 |
| 2023 | 0.05 | 116 | 8.6% | +2.06 | +1.16 | 463 | 9.3% | +1.47 | +0.57 |
| 2024 | 0.05 | 251 | 7.6% | +1.18 | +0.26 | 531 | 9.0% | +1.64 | +0.72 |
| 2025 | 0.05 | 192 | 6.2% | +1.06 | +0.12 | 616 | 7.3% | +0.98 | +0.03 |
| 2026 | 0.05 | 140 | 12.9% | +1.65 | +0.68 | 396 | 10.3% | +1.21 | +0.23 |
| **2021-26** | walk-forward | 1087 | 8.6% | +1.39 | +0.46 | 3350 | 9.3% | +1.28 | +0.36 |

Rows per season (today / derived): 2021 154/619, 2022 234/725, 2023 116/463, 2024 251/531, 2025 192/616, 2026 140/396.

### The three readings

- **RB.** Walk-forward pick **0.375**. Pooled optimum 2021-26 **0.05** (edge), team-season bootstrap interval 0.05 to 0.375 (1000 resamples). Plateau centre **0.325** (0.05 to 0.8, 23 of 23 grid values within 1 SE of the best). Today's 0.3 is inside the interval and on the plateau. On the hit objective the pooled optimum is 0.2 (interval 0.05 to 0.6, 200 resamples).
- **REC.** Walk-forward pick **0.05** (edge). Pooled optimum 2021-26 **0.05** (edge), team-season bootstrap interval 0.05 to 0.125 (1000 resamples). Plateau centre **0.075** (0.05 to 0.125, 4 of 23 grid values within 1 SE of the best). Today's 0.15 is outside the interval and off the plateau. On the hit objective the pooled optimum is 0.075 (interval 0.05 to 0.6, 200 resamples).

### Every variant

| Variant | Group | Cuts 2021..26 | Proposed | Pooled gain | SE | z | Seasons z (2021..26) | Rows changed |
|---|---|---|---|---|---|---|---|---|
| nested_net_lift | RB | 0.05 0.05 0.35 0.375 0.375 0.375 | 0.375 | +0.2546 | 0.1652 | +1.54 | +2.5 -0.1 +0.6 -0.8 +1.1 +0.4 | 82 of 219 |
| nested_net_lift | REC | 0.05 0.05 0.05 0.05 0.05 0.05 | 0.05 (edge) | +0.2072 | 0.0681 | +3.04 | +1.0 +1.4 +1.5 +3.5 -0.0 -0.1 | 2263 of 3350 |
| nested_net_hit | RB | 0.05 0.05 0.05 0.05 0.2 0.05 | 0.05 (edge) | -0.0136 | 0.0121 | -1.13 | +0.6 -2.1 -0.3 -7.3 -1.8 +0.8 | 149 of 219 |
| nested_net_hit | REC | 0.05 0.05 0.05 0.05 0.05 0.05 | 0.05 (edge) | +0.0017 | 0.0042 | +0.40 | +0.6 +0.8 -0.0 +0.8 -1.0 -0.1 | 2263 of 3350 |
| baseline_s10 | RB | 0.05 0.05 0.35 0.375 0.375 0.375 | 0.375 | +0.2361 | 0.1650 | +1.43 | +2.4 -0.2 +0.6 -0.8 +1.1 +0.4 | 82 of 219 |
| baseline_s10 | REC | 0.05 0.05 0.05 0.05 0.05 0.05 | 0.05 (edge) | +0.1677 | 0.0680 | +2.47 | +0.5 +1.1 +1.3 +3.4 -0.2 -0.2 | 2263 of 3350 |

`today` (the control) scores exactly 0 in every season for both groups (asserted in the run). `nested_net_hit` gains are in hit-rate points a row; the others in net fantasy points a row. `pooled_optimum` is the three-readings list above.

### RB: by share cell (2021-26; neighbours under 30 rows merged)

| Largest known-out share | n | hit | lift | net lift |
|---|---|---|---|---|
| 0.050-0.075 | 42 | 9.5% | +0.77 | +0.15 |
| 0.075-0.100 | 41 | 12.2% | +1.41 | +0.79 |
| 0.100-0.175 (merged) | 34 | 2.9% | -0.17 | -0.78 |
| 0.175-0.250 (merged) | 31 | 6.5% | +0.42 | -0.19 |
| 0.250-0.350 (merged) | 33 | 9.1% | +0.71 | +0.09 |
| 0.350+ (merged) | 38 | 7.9% | +0.34 | -0.28 |

### RB: every candidate at or above each cut (2021-26)

| Cut | n | hit | lift | net lift | U (net points) |
|---|---|---|---|---|---|
| 0.05 | 219 | 8.2% | +0.61 | -0.01 | -1.4 |
| 0.075 | 177 | 7.9% | +0.57 | -0.04 | -7.8 |
| 0.1 | 136 | 6.6% | +0.32 | -0.30 | -40.3 |
| 0.125 | 121 | 7.4% | +0.39 | -0.23 | -28.2 |
| 0.15 | 108 | 7.4% | +0.42 | -0.20 | -21.1 |
| 0.175 | 102 | 7.8% | +0.48 | -0.13 | -13.6 |
| 0.2 | 94 | 8.5% | +0.58 | -0.03 | -3.1 |
| 0.225 | 82 | 8.5% | +0.45 | -0.17 | -14.0 |
| 0.25 | 71 | 8.5% | +0.51 | -0.11 | -7.6 |
| 0.275 | 65 | 7.7% | +0.40 | -0.22 | -14.5 |
| 0.3 | 59 | 6.8% | +0.49 | -0.12 | -7.3 |
| 0.325 | 49 | 6.1% | +0.07 | -0.55 | -26.9 |
| 0.35 | 38 | 7.9% | +0.34 | -0.28 | -10.5 |
| 0.375 | 34 | 8.8% | +0.54 | -0.08 | -2.7 |
| 0.4 | 31 | 6.5% | +0.02 | -0.60 | -18.6 |
| 0.45 | 19 | under 30 rows | - | - | -1.6 |
| 0.5 | 12 | under 30 rows | - | - | +9.0 |
| 0.55 | 8 | under 30 rows | - | - | +7.2 |
| 0.6 | 5 | under 30 rows | - | - | +3.6 |

### RB: the no-sign baseline (no known-out teammate of share 0.05 or more)

| Seasons | RB: lift / hit / n |
|---|---|
| 2020 | -1.47 / 11.1% / 288 |
| 2021 | +0.85 / 8.5% / 377 |
| 2022 | +0.87 / 8.0% / 423 |
| 2023 | +0.92 / 7.2% / 359 |
| 2024 | +0.71 / 5.7% / 331 |
| 2025 | +0.91 / 6.7% / 372 |
| 2026 | +1.44 / 10.4% / 192 |
| **2020-26** | +0.62 / 8.0% / 2342 |

### REC: by share cell (2021-26; neighbours under 30 rows merged)

| Largest known-out share | n | hit | lift | net lift |
|---|---|---|---|---|
| 0.050-0.075 | 722 | 8.5% | +1.15 | +0.15 |
| 0.075-0.100 | 538 | 9.8% | +1.05 | +0.05 |
| 0.100-0.125 | 534 | 9.6% | +1.15 | +0.15 |
| 0.125-0.150 | 469 | 11.3% | +1.68 | +0.68 |
| 0.150-0.175 | 363 | 10.7% | +1.48 | +0.48 |
| 0.175-0.200 | 252 | 8.7% | +1.45 | +0.45 |
| 0.200-0.225 | 156 | 9.0% | +1.35 | +0.35 |
| 0.225-0.250 | 101 | 5.0% | +1.52 | +0.52 |
| 0.250-0.275 | 94 | 7.4% | +1.30 | +0.30 |
| 0.275-0.300 | 63 | 3.2% | +0.56 | -0.44 |
| 0.300+ (merged) | 58 | 6.9% | +1.43 | +0.43 |

### REC: every candidate at or above each cut (2021-26)

| Cut | n | hit | lift | net lift | U (net points) |
|---|---|---|---|---|---|
| 0.05 | 3350 | 9.3% | +1.28 | +0.28 | +953.8 |
| 0.075 | 2628 | 9.5% | +1.32 | +0.32 | +846.6 |
| 0.1 | 2090 | 9.4% | +1.39 | +0.39 | +821.0 |
| 0.125 | 1556 | 9.4% | +1.48 | +0.48 | +742.6 |
| 0.15 | 1087 | 8.6% | +1.39 | +0.39 | +423.2 |
| 0.175 | 724 | 7.5% | +1.34 | +0.34 | +247.3 |
| 0.2 | 472 | 6.8% | +1.28 | +0.28 | +133.1 |
| 0.225 | 316 | 5.7% | +1.25 | +0.25 | +78.3 |
| 0.25 | 215 | 6.0% | +1.12 | +0.12 | +25.5 |
| 0.275 | 121 | 5.0% | +0.98 | -0.02 | -2.7 |
| 0.3 | 58 | 6.9% | +1.43 | +0.43 | +25.0 |
| 0.325 | 30 | 6.7% | +1.61 | +0.61 | +18.3 |
| 0.35 | 15 | under 30 rows | - | - | -10.1 |
| 0.375 | 8 | under 30 rows | - | - | -8.4 |

### REC: the no-sign baseline (no known-out teammate of share 0.05 or more)

| Seasons | TE: lift / hit / n | WR: lift / hit / n |
|---|---|---|
| 2020 | +0.84 / 9.6% / 757 | +1.02 / 9.5% / 981 |
| 2021 | +0.97 / 11.1% / 812 | +0.72 / 7.8% / 1119 |
| 2022 | +0.94 / 11.3% / 813 | +0.95 / 8.8% / 940 |
| 2023 | +1.02 / 9.1% / 854 | +0.96 / 6.8% / 1241 |
| 2024 | +0.88 / 10.1% / 873 | +1.15 / 9.3% / 1099 |
| 2025 | +1.24 / 9.0% / 813 | +1.03 / 9.6% / 1125 |
| 2026 | +1.08 / 9.7% / 576 | +1.30 / 10.8% / 775 |
| **2020-26** | +0.99 / 10.0% / 5498 | +1.00 / 8.8% / 7280 |

## Close-out: both cuts

| Constant | Group | Today | Walk-forward pick | Pooled gain (net points a row) | z | Worst season z | Rows 0.10+ (2020-26) | Verdict |
|---|---|---|---|---|---|---|---|---|
| KEY_SHARE | RB | 0.4 | 0.5 | +0.259 | +1.99 | -1.1 | 171 | thin, not derivable for this group: today's cut stands |
| KEY_SHARE | REC | 0.2 | 0.05 (edge) | +0.388 | +3.15 | -0.1 | 1448 | measured, stands: the pick is the extended grid's edge, which is never an answer |
| MATE_SHARE | RB | 0.3 | 0.375 | +0.255 | +1.54 | -0.8 | 172 | thin, not derivable for this group: today's cut stands |
| MATE_SHARE | REC | 0.15 | 0.05 (edge) | +0.207 | +3.04 | -0.1 | 2361 | measured, stands: the pick is the extended grid's edge, which is never an answer |

Every variant registered in `reports/registry/key_share.jsonl` has a result line (15 registered: 10 for `key_share_cut`, 5 for `mate_share_cut`). Both controls score exactly 0. Today's four values stand.

## Review note (project manager, 24 Dec 2026)

Checked: the run reproduces `reports/research_key_share.json` and this report byte for byte from the frozen pack; 15 registrations and 15 results in the registry, one primary per idea; 29 tests pass with numpy hidden; `spikes.py` is unchanged and there is no switch module.

- **What `protocol.verdict` says, and what was decided.** All four primaries return adopt True with no season below z -2 (KEY RB sound, KEY REC small win, MATE RB sound, MATE REC small win). None is adopted, on two rulings that sit beside the verdict: an edge of the data is never the answer (both REC cuts; in the registration), and a thin group gets no value (both RB cuts; the registration names a group thin, the no-value consequence was the scorer's ruling, written in `score.py` before scoring). The owner may overrule the second.
- **The would-start test fails at every cut.** Surfaced receivers start 10.3% of the time at today's cut and 13.9% at 0.05; the same kind of player with no teammate out starts 12.1% (WR) and 20.6% (TE). The sign finds players who beat our number by about half a point, not starters. Pick-right on close pairs is 69.6% at today's cut (107 pairs), 64.3% at 0.05 (700) and 62.9% with no sign (2,497).
- **RB is thin partly because of the known-out rule.** Reserve-list players with a clean matrix row do not count as out (450 of 910 did-not-play absences of share 0.10 or more). Counting every did-not-play (`absent_any_dnp`) gives RB 393 surfaced rows at 0.10 or more, over the 300 bar, picks of 0.05 to 0.15 and a pooled gain of +1.056 a row (z +6.34, no season below +0.7). That reading is not point-in-time (gameday inactives are known 90 minutes before kickoff, healthy scratches not at all), so it is a diagnostic only, but it says today's RB 0.40 is more likely too high than right.
- **Next run (one registration for both constants):** count a reserve-list roster status as known out, rebuild the pack with absent shares from 0, grid from 0.0, and a per-row objective with a minimum n beside the sum.

