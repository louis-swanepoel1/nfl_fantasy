# Stage 5: the K/DEF move bars (`STREAM_GAIN` 1.5, `PIVOT_GAIN` 0.75, `PIVOT_SHARE_CAP` 0.4)

22 Dec 2026. Stage 5 of `reports/constants_inventory.md` (owner, 22 Dec: every number must show how it was
derived). Research only: no live number or advice changes. Code: `scripts/dev/stage5/bars.py`, `bars_score.py`;
registry: `reports/registry/stage5_kdef_bars.jsonl` (registered in commit `ebaea6f`, before any score).

## Verdict
- **`STREAM_GAIN` 1.5 stands, now measured.** On this league's 2023–26 team-weeks the points a stream nets are level
  for a bar anywhere from 1.0 to 2.0, at K and at DEF (every value within 1 SE of today's). Outside that it costs:
  a DEF bar of 2.5 or more gives points away (3.0: −0.40 ± 0.26 a team-week; 4.0: −0.73 ± 0.36), a K bar under 0.75
  loses a little (0.5: −0.34 ± 0.29). The bar picked on the other seasons never beat 1.5 (K −0.16 ± 0.08, z −2.0;
  DEF −0.18 ± 0.13, z −1.4). Nothing to adopt, so no switch was wired.
- **`PIVOT_GAIN` 0.75: not derivable from what we hold; it stays a chosen number.** The live rest-of-season K/DEF
  number (the K/DEF model's later weeks on each game's line) can't be replayed point-in-time from the cache. Two
  stand-ins bracket it and disagree: with a number as good as our own week-of projection, DEF is best at 0.25 and
  level from 0 to 0.75 (1.0 already loses, z −2.2); with a number that knows no schedule, nothing from 0 to 2
  differs from 0.75.
  At K the answer turns on one fact the stand-ins can't see: whether the free kicker keeps kicking.
- **`PIVOT_SHARE_CAP` 0.4: a judgment, not derivable.** 30 of this league's 611 K/DEF claims (4.9%) bid 40% or more of
  the bidder's FAAB left, 24 of them with $36 or less left. The cap is a limit on risk with a nearly empty budget;
  no outcome in the data says where it should sit.
- **Two things the curves show beside the bars.** A DEF stream at 1.5+ is real: +3.15 ± 0.92 points scored over
  the incumbent, 64% won, every season, and the edge was there in 60% of team-weeks. A K stream at 1.5+ is rare
  (7% of team-weeks) and level in this league: +0.07 ± 1.05, 52% won (46 moves).
- **Owner decisions:** none needed. One flag: rule 8's "must clear 1.5 points" has no owner quote in the docs. It
  is now measured rather than chosen, so it can stay as it is whether or not he counts it as his.

## Registration (before any score)
- **Primary, `stream_bar`:** the Base model's K and DEF numbers, rolling origin 2021–26, against points scored.
  Bar grid 0 to 4 by 0.25. The bar is the value that maximises the sum over moves made (edge ≥ bar) of
  (realised − cost), with cost read three ways: 0, the 0.5-point "worth a move" bar (primary), and the FAAB price.
  Nested: each season scored at the bar the other seasons chose; walk-forward picks beside it. A new value needs
  the nested bar to beat 1.5 by over 2 SE, in 3 of 4 league seasons, not worse on 2026.
- **Primary of its own idea, `pivot_bar`:** the same on a rest-of-season edge a week, on two named stand-ins;
  registered as able to confirm or report "not derivable", never to adopt.
- **Diagnostics:** `share_cap` (claim history), `curve`, `slope_by_season`.

## Data and method
- **Our numbers:** `own_model_eval.walk` for K and DEF, each week fitted on earlier weeks only, weeks 2–17
  (2026: 2–15). About 480 DEF and 460 K rows a season.
- **League sample (primary), 2023–26:** for each team and week, the incumbent is the K (DEF) on its roster in the
  week before's matchup (the better projected if it held two); the candidate is the best projected K (DEF) on no
  roster that week. Edge = candidate − incumbent on our numbers; realised = the same on points scored. An
  incumbent with no game or no number is a hole, not a bar question, and is left out. 652 K and 689 DEF team-weeks.
- **Top-12 sample, 2021–26 (no league needed):** the 12 K (DEF) with the most points a game to date count as
  rostered, each compared with the best projected of the rest. 880 K and 975 DEF rows. A check on the league
  sample, not a replay of anyone's roster.
- **Costs.** FAAB in points on the bid rule's own scale (`bid_value.dollars_per_point`: $250 over 16.25 weighted
  weeks ÷ 6 points a start = $2.56 a point): the median uncontested claim (K $1, DEF $2) costs 0.39 and 0.78
  points. A lost claim costs no FAAB, so it shrinks a move's gain without changing its sign: at the main run a
  DEF claim lands about 56% of the time (contested 51%, won 14% of those), a K claim 85%.
- **SEs:** bootstrap over season-weeks (every team in a week faces the same free candidate).
- **What this can't see.** Rosters are a week old (no mid-week moves); the drop a stream needs is priced elsewhere
  (`DropCost`); kickers are those who kicked that week (a row is graded only if he played).

## Streams: the curves
### Points gained by a stream, by projected edge

| Projected edge | K, league | K, top 12 | DEF, league | DEF, top 12 |
|---|---|---|---|---|
| under 0 | −2.59 ± 0.90 (n 159, won 33%) | −0.99 ± 0.72 (n 162, won 40%) | −1.83 ± 1.30 (n 90, won 43%) | −0.41 ± 1.13 (n 114, won 47%) |
| 0 to 0.5 | −0.68 ± 0.74 (n 174, won 45%) | +0.87 ± 0.66 (n 228, won 54%) | −0.76 ± 1.31 (n 49, won 41%) | +0.47 ± 1.17 (n 62, won 47%) |
| 0.5 to 1.0 | −0.72 ± 0.80 (n 176, won 43%) | +0.50 ± 0.77 (n 215, won 48%) | +0.84 ± 1.48 (n 63, won 56%) | +3.34 ± 1.21 (n 74, won 60%) |
| 1.0 to 1.5 | +0.39 ± 0.74 (n 97, won 50%) | +1.08 ± 0.76 (n 116, won 51%) | −0.01 ± 1.36 (n 71, won 45%) | +0.60 ± 1.09 (n 73, won 47%) |
| 1.5 to 2.0 | −0.73 ± 1.38 (n 26, won 50%) | +1.27 ± 0.89 (n 95, won 52%) | +2.04 ± 1.66 (n 49, won 61%) | +3.92 ± 1.15 (n 93, won 68%) |
| 2.0 to 3.0 | +1.12 ± 1.34 (n 17, won 53%) | +2.62 ± 1.19 (n 53, won 68%) | +2.24 ± 1.12 (n 115, won 62%) | +3.26 ± 0.97 (n 168, won 63%) |
| 3.0+ | n 3 | +2.27 ± 1.53 (n 11, won 64%) | +3.78 ± 1.05 (n 252, won 65%) | +4.72 ± 0.91 (n 391, won 69%) |
| Line on edges 0+ (a + b × edge) | a −0.97 ± 0.69, b 0.71 ± 0.45 | a +0.33 ± 0.67, b 0.70 ± 0.41 | a −0.19 ± 1.12, b 0.82 ± 0.25 | a +2.06 ± 0.93, b 0.50 ± 0.19 |

- The candidate is the best of about 20 projections, so some of his edge is luck: in the league sample the line
  sits below "realised = edge" at K (a −0.97) and a small edge loses outright (under 1 point: −0.70 ± 0.66 at K,
  +0.14 ± 1.15 at DEF). That is the reason for a bar at all.
- The line's crossing (edge at which realised = cost), league sample: K 1.4 (no cost), 1.9 (FAAB), 2.1 (0.5 a
  move); DEF 0.2, 1.2, 0.8, and 1.3 once the main run's chance of losing the claim is counted. Each is ± 1 point
  or more, so the line alone pins nothing; 1.5 is inside every reading's range.
- Slope by season (league): K 0.60, 1.76, 0.95, −0.01 (2023–26); DEF 0.99, 1.24, 1.03, 0.49. Top 12: K 0.65,
  0.38, 0.20, 2.11, 1.55, −0.14 (2021–26); DEF 0.24, 0.41, 0.57, 0.73, 0.77, 0.36. DEF's edge carried through
  every season; K's did not in 2026.
- Moves at 1.5+ by season (league, count and points gained): DEF 102 +3.44, 113 +4.02, 117 +2.55, 84 +2.46;
  K 9 +0.22, 10 +4.20, 18 +0.44, 9 −5.44.

### Net points a team-week against today's 1.5 (cost 0.5 a move; share of team-weeks that move)

| Bar | K, league | K, top 12 | DEF, league | DEF, top 12 |
|---|---|---|---|---|
| 0 | −0.66 ± 0.42 (76%) | +0.17 ± 0.37 (82%) | −0.11 ± 0.27 (87%) | +0.22 ± 0.18 (88%) |
| 0.5 | −0.34 ± 0.29 (49%) | +0.08 ± 0.24 (56%) | −0.02 ± 0.23 (80%) | +0.22 ± 0.14 (82%) |
| 0.75 | −0.09 ± 0.21 (33%) | +0.12 ± 0.18 (43%) | −0.14 ± 0.20 (77%) | +0.14 ± 0.11 (78%) |
| 1.0 | −0.02 ± 0.11 (22%) | +0.08 ± 0.10 (31%) | −0.05 ± 0.13 (71%) | +0.01 ± 0.08 (74%) |
| 1.25 | −0.02 ± 0.06 (13%) | +0.03 ± 0.04 (23%) | −0.01 ± 0.12 (67%) | +0.01 ± 0.06 (71%) |
| 1.5 | +0.00 ± 0.00 (7%) | +0.00 ± 0.00 (18%) | +0.00 ± 0.00 (60%) | +0.00 ± 0.00 (67%) |
| 1.75 | +0.06 ± 0.04 (4%) | −0.04 ± 0.08 (12%) | −0.01 ± 0.07 (58%) | −0.21 ± 0.07 (62%) |
| 2.0 | +0.05 ± 0.05 (3%) | −0.08 ± 0.10 (7%) | −0.11 ± 0.12 (53%) | −0.33 ± 0.11 (57%) |
| 2.5 | +0.05 ± 0.07 (1%) | −0.15 ± 0.13 (3%) | −0.25 ± 0.21 (44%) | −0.53 ± 0.20 (48%) |
| 3.0 | +0.03 ± 0.07 (0%) | −0.21 ± 0.14 (1%) | −0.40 ± 0.26 (37%) | −0.80 ± 0.24 (40%) |
| 4.0 | +0.03 ± 0.07 (0%) | −0.22 ± 0.14 (0%) | −0.73 ± 0.36 (24%) | −1.51 ± 0.41 (25%) |

| Sample | Cost | Best bar, all seasons | Best bar by season | Bar the other seasons chose | Walk-forward picks | Nested v today |
|---|---|---|---|---|---|---|
| K, league | none | 1.0 | 2023: 0.0, 2024: 1.75, 2025: 1.25, 2026: 2.25 | 2023: 2.25 (+0.00, z 0.0), 2024: 1.0 (−0.12, z −0.7), 2025: 1.0 (−0.01, z −0.1), 2026: 0.75 (−0.49, z −1.7) | 2024: 0.0, 2025: 0.0, 2026: 0.75 | −0.138 ± 0.099 (z −1.4) |
| K, league | 0.5 a move | 2.25 | 2023: 0.0, 2024: 1.75, 2025: 1.25, 2026: 2.25 | 2023: 2.25 (+0.02, z 0.3), 2024: 2.25 (−0.16, z −2.2), 2025: 1.75 (+0.01, z 0.1), 2026: 0.75 (−0.58, z −2.0) | 2024: 0.0, 2025: 0.75, 2026: 0.75 | −0.155 ± 0.079 (z −2.0) |
| K, league | FAAB 0.39 | 1.75 | 2023: 0.0, 2024: 1.75, 2025: 1.25, 2026: 2.25 | 2023: 2.25 (+0.02, z 0.2), 2024: 2.25 (−0.17, z −2.2), 2025: 1.75 (+0.00, z 0.0), 2026: 0.75 (−0.56, z −2.0) | 2024: 0.0, 2025: 0.75, 2026: 0.75 | −0.155 ± 0.081 (z −1.9) |
| K, top 12 | none | 0.0 | 2021: 0.25, 2022: 2.75, 2023: 0.0, 2024: 0.25, 2025: 0.0, 2026: 1.0 | 2021: 0.0 (+0.90, z 1.5), 2022: 0.0 (−0.60, z −0.7), 2023: 0.25 (+0.55, z 0.6), 2024: 0.0 (+0.76, z 0.8), 2025: 0.0 (+0.76, z 1.0), 2026: 0.0 (+0.28, z 0.3) | 2022: 0.25, 2023: 0.25, 2024: 0.25, 2025: 0.25, 2026: 0.0 | +0.427 ± 0.345 (z 1.2) |
| K, top 12 | 0.5 a move | 0.25 | 2021: 0.25, 2022: 2.75, 2023: 0.0, 2024: 0.25, 2025: 0.0, 2026: 1.0 | 2021: 0.75 (+0.14, z 0.5), 2022: 0.0 (−0.91, z −1.1), 2023: 0.25 (+0.23, z 0.2), 2024: 0.25 (+0.57, z 0.8), 2025: 0.25 (+0.32, z 0.5), 2026: 0.25 (−0.14, z −0.2) | 2022: 0.25, 2023: 0.75, 2024: 0.25, 2025: 0.25, 2026: 0.25 | +0.017 ± 0.302 (z 0.1) |
| K, top 12 | FAAB 0.39 | 0.25 | 2021: 0.25, 2022: 2.75, 2023: 0.0, 2024: 0.25, 2025: 0.0, 2026: 1.0 | 2021: 0.0 (+0.67, z 1.1), 2022: 0.0 (−0.84, z −1.0), 2023: 0.25 (+0.30, z 0.3), 2024: 0.0 (+0.54, z 0.6), 2025: 0.25 (+0.37, z 0.6), 2026: 0.25 (−0.10, z −0.1) | 2022: 0.25, 2023: 0.25, 2024: 0.25, 2025: 0.25, 2026: 0.25 | +0.148 ± 0.339 (z 0.4) |
| DEF, league | none | 0.25 | 2023: 0.25, 2024: 0.5, 2025: 1.5, 2026: 1.0 | 2023: 1.25 (−0.12, z −0.5), 2024: 0.25 (+0.20, z 0.4), 2025: 0.25 (−0.46, z −1.1), 2026: 0.25 (+0.22, z 0.4) | 2024: 0.25, 2025: 0.25, 2026: 0.25 | −0.049 ± 0.213 (z −0.2) |
| DEF, league | 0.5 a move | 1.5 | 2023: 0.25, 2024: 0.5, 2025: 1.5, 2026: 1.0 | 2023: 1.25 (−0.14, z −0.6), 2024: 1.5 (+0.00, z 0.0), 2025: 0.25 (−0.54, z −1.3), 2026: 1.5 (+0.00, z 0.0) | 2024: 0.25, 2025: 0.25, 2026: 1.5 | −0.179 ± 0.131 (z −1.4) |
| DEF, league | FAAB 0.78 | 1.75 | 2023: 2.25, 2024: 1.0, 2025: 1.5, 2026: 1.0 | 2023: 1.25 (−0.16, z −0.6), 2024: 2.25 (−0.13, z −0.4), 2025: 0.25 (−0.59, z −1.4), 2026: 2.25 (−0.21, z −0.8) | 2024: 2.25, 2025: 0.5, 2026: 2.25 | −0.274 ± 0.162 (z −1.7) |
| DEF, top 12 | none | 0.0 | 2021: 0.0, 2022: 0.75, 2023: 0.75, 2024: 0.0, 2025: 0.75, 2026: 0.25 | 2021: 0.25 (+0.60, z 1.5), 2022: 0.0 (−0.12, z −0.2), 2023: 0.0 (+0.48, z 1.3), 2024: 0.5 (−0.12, z −0.5), 2025: 0.0 (−0.20, z −0.5), 2026: 0.5 (+0.86, z 2.3) | 2022: 0.0, 2023: 0.5, 2024: 0.5, 2025: 0.0, 2026: 0.5 | +0.228 ± 0.159 (z 1.4) |
| DEF, top 12 | 0.5 a move | 0.5 | 2021: 0.0, 2022: 1.25, 2023: 0.75, 2024: 1.5, 2025: 1.5, 2026: 0.25 | 2021: 0.25 (+0.47, z 1.2), 2022: 0.0 (−0.25, z −0.5), 2023: 0.0 (+0.36, z 1.0), 2024: 0.5 (−0.17, z −0.7), 2025: 0.0 (−0.26, z −0.7), 2026: 0.5 (+0.78, z 2.2) | 2022: 0.0, 2023: 0.5, 2024: 0.5, 2025: 0.5, 2026: 0.5 | +0.134 ± 0.160 (z 0.8) |
| DEF, top 12 | FAAB 0.78 | 0.5 | 2021: 0.0, 2022: 1.25, 2023: 0.75, 2024: 1.5, 2025: 1.5, 2026: 0.25 | 2021: 0.75 (+0.12, z 0.5), 2022: 0.0 (−0.32, z −0.7), 2023: 0.5 (+0.39, z 1.3), 2024: 0.5 (−0.20, z −0.8), 2025: 0.0 (−0.29, z −0.8), 2026: 0.5 (+0.74, z 2.0) | 2022: 0.0, 2023: 0.5, 2024: 0.5, 2025: 0.5, 2026: 0.5 | +0.050 ± 0.148 (z 0.3) |

- **Reading.** Today's 1.5 is the league sample's own best DEF bar at the primary cost and within 1 SE of the best
  at K (2.0 to 2.5: +0.05 ± 0.05). The per-season best bars run from 0 to 2.25, which is the noise: no season's pick
  carries to the others. The top-12 sample would take a lower DEF bar (0.5: +0.22 ± 0.14, z 1.6), the league
  sample would not (−0.02 ± 0.23); under the registered rule that is no evidence either way, and it is the same
  direction the Stage 7 gap bars will test.

## Switches: two stand-ins, no derivation
The switch compares rest-of-season numbers a week. What the board serves for a K or DEF's later weeks reads each
game's line as known that day, which the cache does not hold for past weeks, so no curve of the live number exists.
- **(a) Point-in-time:** the mean of our last four weekly numbers up to this week. It knows the team, not the
  schedule ahead.
- **(b) Upper bound:** the mean of our own numbers for the weeks left, each made the week of its game. Better than
  anything known on the day.
- Realised = points a week over the weeks left to 17 (about 7.5 on average); a week his team played and he did
  not counts 0. A claim's cost is paid once, so it weighs less the more weeks are left.

### Switch, stand-in (a), point-in-time: points a week gained over the weeks left

| Projected edge | K, league | K, top 12 | DEF, league | DEF, top 12 |
|---|---|---|---|---|
| under 0 | −2.34 ± 0.79 (n 142, won 32%) | −1.23 ± 0.53 (n 157, won 37%) | −0.61 ± 0.48 (n 155, won 44%) | +0.03 ± 0.43 (n 127, won 46%) |
| 0 to 0.5 | −2.01 ± 0.62 (n 197, won 36%) | +0.20 ± 0.43 (n 239, won 51%) | −0.00 ± 0.56 (n 90, won 46%) | −0.09 ± 0.57 (n 83, won 49%) |
| 0.5 to 1.0 | −2.25 ± 0.55 (n 186, won 32%) | +0.25 ± 0.52 (n 237, won 55%) | −0.05 ± 0.58 (n 100, won 44%) | +0.31 ± 0.47 (n 117, won 51%) |
| 1.0 to 1.5 | −2.65 ± 0.85 (n 41, won 24%) | −0.09 ± 0.67 (n 95, won 50%) | +0.58 ± 0.59 (n 80, won 56%) | +0.57 ± 0.50 (n 142, won 58%) |
| 1.5 to 2.0 | −1.10 ± 1.07 (n 10, won 30%) | −0.21 ± 0.88 (n 47, won 51%) | +0.46 ± 0.62 (n 61, won 48%) | +0.81 ± 0.55 (n 105, won 60%) |
| 2.0 to 3.0 | n 1 | +1.35 ± 1.45 (n 17, won 59%) | +1.22 ± 0.70 (n 67, won 57%) | +1.15 ± 0.39 (n 169, won 64%) |
| 3.0+ | n 0 | n 0 | +0.16 ± 0.58 (n 40, won 60%) | +0.67 ± 0.87 (n 88, won 55%) |
| Line on edges 0+ (a + b × edge) | a −2.00 ± 0.65, b −0.29 ± 0.61 | a +0.16 ± 0.49, b 0.02 ± 0.42 | a +0.09 ± 0.51, b 0.19 ± 0.19 | a +0.45 ± 0.44, b 0.11 ± 0.23 |

### Switch, stand-in (a), point-in-time: net points a decision against today's 0.75

| Bar | K, league | K, top 12 | DEF, league | DEF, top 12 |
|---|---|---|---|---|
| 0 | −9.78 ± 2.42 (75%) | −1.32 ± 1.53 (80%) | −0.35 ± 0.86 (74%) | −0.31 ± 0.50 (85%) |
| 0.25 | −6.92 ± 1.83 (59%) | −0.71 ± 1.26 (66%) | −0.52 ± 0.65 (66%) | +0.03 ± 0.34 (79%) |
| 0.5 | −4.32 ± 1.16 (41%) | −0.85 ± 0.80 (50%) | −0.06 ± 0.44 (59%) | +0.02 ± 0.20 (75%) |
| 0.75 | +0.00 ± 0.00 (21%) | +0.00 ± 0.00 (33%) | +0.00 ± 0.00 (50%) | +0.00 ± 0.00 (68%) |
| 1.0 | +2.53 ± 0.96 (9%) | −0.20 ± 0.70 (20%) | +0.26 ± 0.35 (42%) | +0.25 ± 0.40 (61%) |
| 1.25 | +3.95 ± 1.26 (4%) | −0.15 ± 1.11 (13%) | +0.24 ± 0.62 (35%) | +0.32 ± 0.56 (53%) |
| 1.5 | +4.13 ± 1.33 (2%) | −0.09 ± 1.28 (8%) | −0.29 ± 0.89 (28%) | +0.23 ± 0.73 (44%) |
| 2.0 | +4.24 ± 1.35 (0%) | −0.02 ± 1.66 (2%) | −0.43 ± 1.19 (18%) | +0.01 ± 1.04 (31%) |
| 3.0 | +4.27 ± 1.28 (0%) | −0.19 ± 1.70 (0%) | −1.26 ± 1.62 (7%) | −1.25 ± 1.47 (11%) |

| Sample | Cost | Best bar, all seasons | Best bar by season | Bar the other seasons chose | Walk-forward picks | Nested v today |
|---|---|---|---|---|---|---|
| K, league | none | 1.75 | 2023: 1.25, 2024: 1.75, 2025: 1.75, 2026: 2.75 | 2023: 1.75 (+4.32, z 1.7), 2024: 2.75 (+7.72, z 2.3), 2025: 1.75 (+2.05, z 1.2), 2026: 1.75 (+1.91, z 1.0) | 2024: 1.25, 2025: 1.75, 2026: 1.75 | +4.157 ± 1.341 (z 3.1) |
| K, league | 0.5 a move | 1.75 | 2023: 1.25, 2024: 1.75, 2025: 1.75, 2026: 2.75 | 2023: 1.75 (+4.41, z 1.7), 2024: 2.75 (+7.84, z 2.3), 2025: 1.75 (+2.17, z 1.2), 2026: 1.75 (+1.97, z 1.0) | 2024: 1.25, 2025: 1.75, 2026: 1.75 | +4.258 ± 1.356 (z 3.1) |
| K, league | FAAB 0.39 | 1.75 | 2023: 1.25, 2024: 1.75, 2025: 1.75, 2026: 2.75 | 2023: 1.75 (+4.39, z 1.7), 2024: 2.75 (+7.82, z 2.4), 2025: 1.75 (+2.15, z 1.2), 2026: 1.75 (+1.96, z 1.0) | 2024: 1.25, 2025: 1.75, 2026: 1.75 | +4.236 ± 1.310 (z 3.2) |
| K, top 12 | none | 0.75 | 2021: 0.75, 2022: 2.25, 2023: 2.0, 2024: 2.0, 2025: 0.0, 2026: 0.75 | 2021: 2.0 (−3.27, z −1.4), 2022: 0.25 (−3.12, z −1.8), 2023: 0.75 (+0.00, z 0.0), 2024: 0.75 (+0.00, z 0.0), 2025: 2.0 (−8.61, z −2.1), 2026: 1.5 (−3.11, z −0.8) | 2022: 0.75, 2023: 2.5, 2024: 2.5, 2025: 2.0, 2026: 1.5 | −2.978 ± 1.072 (z −2.8) |
| K, top 12 | 0.5 a move | 0.75 | 2021: 0.75, 2022: 2.25, 2023: 2.0, 2024: 2.0, 2025: 0.0, 2026: 0.75 | 2021: 2.0 (−3.13, z −1.3), 2022: 0.75 (+0.00, z 0.0), 2023: 0.75 (+0.00, z 0.0), 2024: 0.75 (+0.00, z 0.0), 2025: 2.0 (−8.48, z −2.1), 2026: 2.0 (−2.62, z −0.6) | 2022: 0.75, 2023: 2.5, 2024: 2.5, 2025: 2.0, 2026: 2.0 | −2.305 ± 1.094 (z −2.1) |
| K, top 12 | FAAB 0.39 | 0.75 | 2021: 0.75, 2022: 2.25, 2023: 2.0, 2024: 2.0, 2025: 0.0, 2026: 0.75 | 2021: 2.0 (−3.16, z −1.3), 2022: 0.75 (+0.00, z 0.0), 2023: 0.75 (+0.00, z 0.0), 2024: 0.75 (+0.00, z 0.0), 2025: 2.0 (−8.51, z −2.1), 2026: 2.0 (−2.66, z −0.6) | 2022: 0.75, 2023: 2.5, 2024: 2.5, 2025: 2.0, 2026: 2.0 | −2.320 ± 1.059 (z −2.2) |
| DEF, league | none | 1.0 | 2023: 0.0, 2024: 2.5, 2025: 4.0, 2026: 0.5 | 2023: 2.5 (−5.79, z −2.4), 2024: 0.5 (−1.16, z −1.2), 2025: 1.25 (−0.46, z −0.4), 2026: 1.0 (−0.20, z −0.4) | 2024: 0.0, 2025: 1.25, 2026: 1.0 | −2.014 ± 0.819 (z −2.5) |
| DEF, league | 0.5 a move | 1.0 | 2023: 0.0, 2024: 2.5, 2025: 4.0, 2026: 0.5 | 2023: 2.5 (−5.62, z −2.3), 2024: 0.5 (−1.21, z −1.3), 2025: 1.25 (−0.39, z −0.3), 2026: 1.0 (−0.15, z −0.3) | 2024: 0.0, 2025: 1.25, 2026: 1.0 | −1.954 ± 0.808 (z −2.4) |
| DEF, league | FAAB 0.78 | 1.0 | 2023: 0.0, 2024: 2.5, 2025: 4.0, 2026: 0.5 | 2023: 2.5 (−5.52, z −2.3), 2024: 0.5 (−1.23, z −1.3), 2025: 1.25 (−0.35, z −0.3), 2026: 1.25 (−0.16, z −0.2) | 2024: 0.0, 2025: 1.25, 2026: 1.25 | −1.925 ± 0.837 (z −2.3) |
| DEF, top 12 | none | 1.25 | 2021: 2.5, 2022: 1.75, 2023: 0.25, 2024: 0.0, 2025: 4.0, 2026: 1.0 | 2021: 0.5 (−0.16, z −0.2), 2022: 1.25 (+1.09, z 1.1), 2023: 2.25 (−8.88, z −5.0), 2024: 1.5 (−2.58, z −1.0), 2025: 0.0 (−4.08, z −2.7), 2026: 1.25 (−0.22, z −0.3) | 2022: 2.5, 2023: 2.5, 2024: 1.25, 2025: 0.0, 2026: 1.25 | −2.571 ± 0.758 (z −3.4) |
| DEF, top 12 | 0.5 a move | 1.25 | 2021: 2.5, 2022: 1.75, 2023: 0.25, 2024: 0.0, 2025: 4.0, 2026: 1.0 | 2021: 0.5 (−0.22, z −0.3), 2022: 1.25 (+1.19, z 1.2), 2023: 2.25 (−8.60, z −4.9), 2024: 1.5 (−2.43, z −0.9), 2025: 0.0 (−4.14, z −2.7), 2026: 1.75 (−1.21, z −1.2) | 2022: 2.5, 2023: 2.5, 2024: 1.25, 2025: 0.0, 2026: 1.75 | −2.633 ± 0.757 (z −3.5) |
| DEF, top 12 | FAAB 0.78 | 1.25 | 2021: 2.5, 2022: 1.75, 2023: 0.25, 2024: 0.0, 2025: 4.0, 2026: 1.0 | 2021: 0.5 (−0.26, z −0.4), 2022: 1.25 (+1.24, z 1.3), 2023: 2.25 (−8.45, z −4.8), 2024: 1.5 (−2.35, z −0.9), 2025: 0.0 (−4.18, z −2.7), 2026: 1.75 (−1.14, z −1.1) | 2022: 2.5, 2023: 2.5, 2024: 1.25, 2025: 0.0, 2026: 1.75 | −2.585 ± 0.760 (z −3.4) |

### Switch, stand-in (b), upper bound: points a week gained over the weeks left

| Projected edge | K, league | K, top 12 | DEF, league | DEF, top 12 |
|---|---|---|---|---|
| under 0 | −2.16 ± 0.91 (n 143, won 34%) | −0.09 ± 0.47 (n 136, won 52%) | −1.07 ± 0.58 (n 99, won 41%) | −0.43 ± 0.51 (n 131, won 43%) |
| 0 to 0.5 | −1.62 ± 0.59 (n 166, won 39%) | +0.21 ± 0.45 (n 228, won 55%) | −0.57 ± 0.60 (n 67, won 42%) | +0.14 ± 0.39 (n 95, won 54%) |
| 0.5 to 1.0 | −1.18 ± 0.64 (n 187, won 49%) | +0.71 ± 0.43 (n 207, won 60%) | +0.55 ± 0.34 (n 99, won 60%) | +0.70 ± 0.36 (n 120, won 64%) |
| 1.0 to 1.5 | −1.15 ± 0.76 (n 52, won 36%) | +1.25 ± 0.61 (n 128, won 67%) | +1.23 ± 0.42 (n 86, won 62%) | +1.15 ± 0.27 (n 133, won 69%) |
| 1.5 to 2.0 | −1.85 ± 1.47 (n 11, won 46%) | +1.42 ± 0.85 (n 33, won 67%) | +2.01 ± 0.48 (n 75, won 76%) | +2.83 ± 0.34 (n 128, won 80%) |
| 2.0 to 3.0 | +0.60 ± 1.68 (n 7, won 57%) | +3.40 ± 0.74 (n 26, won 88%) | +2.83 ± 0.47 (n 104, won 82%) | +3.03 ± 0.43 (n 146, won 81%) |
| 3.0+ | n 0 | +0.47 ± 1.85 (n 5, won 60%) | +3.06 ± 0.86 (n 63, won 76%) | +2.88 ± 0.85 (n 78, won 74%) |
| Line on edges 0+ (a + b × edge) | a −1.84 ± 0.58, b 0.76 ± 0.56 | a −0.01 ± 0.45, b 1.00 ± 0.29 | a +0.00 ± 0.41, b 0.90 ± 0.2 | a +0.40 ± 0.28, b 0.87 ± 0.19 |

### Switch, stand-in (b), upper bound: net points a decision against today's 0.75

| Bar | K, league | K, top 12 | DEF, league | DEF, top 12 |
|---|---|---|---|---|
| 0 | −7.27 ± 2.81 (75%) | +0.81 ± 1.81 (82%) | +0.21 ± 0.55 (83%) | +0.40 ± 0.45 (84%) |
| 0.25 | −4.75 ± 2.35 (62%) | +0.72 ± 1.24 (70%) | +0.26 ± 0.44 (78%) | +0.54 ± 0.36 (78%) |
| 0.5 | −2.81 ± 1.65 (45%) | +0.41 ± 0.69 (52%) | +0.25 ± 0.28 (72%) | +0.24 ± 0.26 (73%) |
| 0.75 | +0.00 ± 0.00 (24%) | +0.00 ± 0.00 (37%) | +0.00 ± 0.00 (64%) | +0.00 ± 0.00 (65%) |
| 1.0 | +0.61 ± 0.77 (12%) | −0.82 ± 0.55 (25%) | −1.00 ± 0.45 (55%) | −0.68 ± 0.32 (58%) |
| 1.25 | +1.55 ± 1.06 (6%) | −1.96 ± 1.09 (14%) | −1.73 ± 0.70 (48%) | −1.35 ± 0.44 (50%) |
| 1.5 | +1.66 ± 1.46 (3%) | −2.27 ± 1.46 (8%) | −2.93 ± 0.85 (41%) | −2.35 ± 0.51 (42%) |
| 2.0 | +1.87 ± 1.57 (1%) | −2.66 ± 1.63 (4%) | −5.00 ± 1.20 (28%) | −5.44 ± 0.85 (27%) |
| 3.0 | +1.80 ± 1.54 (0%) | −3.60 ± 1.67 (1%) | −9.07 ± 1.64 (11%) | −9.07 ± 1.14 (9%) |

| Sample | Cost | Best bar, all seasons | Best bar by season | Bar the other seasons chose | Walk-forward picks | Nested v today |
|---|---|---|---|---|---|---|
| K, league | none | 2.25 | 2023: 1.0, 2024: 1.5, 2025: 2.25, 2026: 2.0 | 2023: 2.25 (−0.05, z −0.0), 2024: 2.25 (−0.16, z −0.0), 2025: 1.25 (+3.67, z 2.5), 2026: 2.25 (+0.99, z 1.0) | 2024: 1.0, 2025: 1.25, 2026: 2.25 | +1.122 ± 1.318 (z 0.9) |
| K, league | 0.5 a move | 2.25 | 2023: 1.0, 2024: 1.5, 2025: 2.25, 2026: 2.0 | 2023: 2.25 (+0.05, z 0.0), 2024: 2.25 (+0.01, z 0.0), 2025: 1.25 (+3.75, z 2.5), 2026: 2.25 (+1.04, z 1.0) | 2024: 1.0, 2025: 1.25, 2026: 2.25 | +1.224 ± 1.375 (z 0.9) |
| K, league | FAAB 0.39 | 2.25 | 2023: 1.0, 2024: 1.5, 2025: 2.25, 2026: 2.0 | 2023: 2.25 (+0.03, z 0.0), 2024: 2.25 (−0.03, z −0.0), 2025: 1.25 (+3.73, z 2.5), 2026: 2.25 (+1.03, z 1.1) | 2024: 1.0, 2025: 1.25, 2026: 2.25 | +1.202 ± 1.340 (z 0.9) |
| K, top 12 | none | 0.0 | 2021: 0.75, 2022: 1.75, 2023: 0.0, 2024: 0.0, 2025: 0.0, 2026: 0.25 | 2021: 0.0 (−0.78, z −0.5), 2022: 0.0 (−13.29, z −2.2), 2023: 0.75 (+0.00, z 0.0), 2024: 0.5 (+2.66, z 2.5), 2025: 0.25 (−1.29, z −1.0), 2026: 0.0 (+2.17, z 0.5) | 2022: 0.75, 2023: 1.75, 2024: 1.75, 2025: 0.25, 2026: 0.0 | −1.996 ± 1.435 (z −1.4) |
| K, top 12 | 0.5 a move | 0.0 | 2021: 0.75, 2022: 1.75, 2023: 0.0, 2024: 0.0, 2025: 0.5, 2026: 0.25 | 2021: 0.25 (−1.58, z −1.4), 2022: 0.0 (−13.55, z −2.4), 2023: 0.75 (+0.00, z 0.0), 2024: 0.75 (+0.00, z 0.0), 2025: 0.25 (−1.43, z −1.1), 2026: 0.0 (+2.01, z 0.5) | 2022: 0.75, 2023: 1.75, 2024: 1.75, 2025: 0.25, 2026: 0.0 | −2.682 ± 1.392 (z −1.9) |
| K, top 12 | FAAB 0.39 | 0.0 | 2021: 0.75, 2022: 1.75, 2023: 0.0, 2024: 0.0, 2025: 0.5, 2026: 0.25 | 2021: 0.25 (−1.55, z −1.4), 2022: 0.0 (−13.50, z −2.2), 2023: 0.75 (+0.00, z 0.0), 2024: 0.75 (+0.00, z 0.0), 2025: 0.25 (−1.40, z −1.1), 2026: 0.0 (+2.04, z 0.5) | 2022: 0.75, 2023: 1.75, 2024: 1.75, 2025: 0.25, 2026: 0.0 | −2.656 ± 1.384 (z −1.9) |
| DEF, league | none | 0.25 | 2023: 0.0, 2024: 0.5, 2025: 0.0, 2026: 1.0 | 2023: 0.5 (+0.64, z 1.2), 2024: 0.0 (−0.27, z −0.3), 2025: 0.25 (+0.64, z 0.9), 2026: 0.0 (−1.75, z −1.9) | 2024: 0.0, 2025: 0.25, 2026: 0.0 | −0.089 ± 0.397 (z −0.2) |
| DEF, league | 0.5 a move | 0.25 | 2023: 0.0, 2024: 0.5, 2025: 0.0, 2026: 1.0 | 2023: 0.5 (+0.58, z 1.1), 2024: 0.0 (−0.33, z −0.4), 2025: 0.25 (+0.59, z 0.8), 2026: 0.0 (−1.91, z −2.1) | 2024: 0.0, 2025: 0.25, 2026: 0.0 | −0.168 ± 0.399 (z −0.4) |
| DEF, league | FAAB 0.78 | 0.5 | 2023: 0.0, 2024: 0.5, 2025: 0.0, 2026: 1.25 | 2023: 0.5 (+0.55, z 1.0), 2024: 0.0 (−0.37, z −0.4), 2025: 0.5 (+0.56, z 1.1), 2026: 0.0 (−2.00, z −2.2) | 2024: 0.0, 2025: 0.25, 2026: 0.0 | −0.211 ± 0.373 (z −0.6) |
| DEF, top 12 | none | 0.25 | 2021: 0.25, 2022: 0.0, 2023: 0.0, 2024: 0.25, 2025: 1.0, 2026: 0.0 | 2021: 0.25 (+0.82, z 1.3), 2022: 0.25 (+0.57, z 1.1), 2023: 0.25 (+0.35, z 0.6), 2024: 0.25 (+2.58, z 1.9), 2025: 0.0 (−2.54, z −2.2), 2026: 0.25 (+0.34, z 0.7) | 2022: 0.25, 2023: 0.0, 2024: 0.0, 2025: 0.0, 2026: 0.25 | +0.360 ± 0.405 (z 0.9) |
| DEF, top 12 | 0.5 a move | 0.25 | 2021: 0.25, 2022: 0.0, 2023: 0.0, 2024: 0.25, 2025: 1.0, 2026: 0.0 | 2021: 0.25 (+0.75, z 1.3), 2022: 0.25 (+0.50, z 0.9), 2023: 0.25 (+0.28, z 0.5), 2024: 0.25 (+2.51, z 1.9), 2025: 0.0 (−2.61, z −2.3), 2026: 0.25 (+0.28, z 0.6) | 2022: 0.25, 2023: 0.0, 2024: 0.0, 2025: 0.0, 2026: 0.25 | +0.290 ± 0.413 (z 0.7) |
| DEF, top 12 | FAAB 0.78 | 0.25 | 2021: 0.25, 2022: 0.0, 2023: 0.5, 2024: 0.25, 2025: 1.0, 2026: 0.0 | 2021: 0.25 (+0.71, z 1.2), 2022: 0.25 (+0.46, z 0.9), 2023: 0.25 (+0.24, z 0.4), 2024: 0.25 (+2.48, z 1.9), 2025: 0.0 (−2.66, z −2.3), 2026: 0.25 (+0.24, z 0.5) | 2022: 0.25, 2023: 0.0, 2024: 0.0, 2025: 0.0, 2026: 0.25 | +0.251 ± 0.406 (z 0.6) |

- **DEF.** On (b) the edge carries almost in full (slope 0.90 ± 0.20) and a low bar is best: 0.25, level from 0 to
  0.75, with 1.0 already worse (−1.00 ± 0.45 league, −0.68 ± 0.32 top 12). On (a) the edge barely carries (slope
  0.19 ± 0.19) and no bar from 0 to 2 differs from 0.75. The live number sits between the two, so the data says
  "under 1.0 if the number is good, anywhere if it is not"; 0.75 is inside both.
- **K.** In the league sample the rostered kicker outscored the best free one by about 2 points a week at every
  edge, and a bar of 1.75+ (almost never switch) beat 0.75 on (a) by z 3.1. That result is the zeros: counted on
  played games only, the same sample is level on (a) (line a −0.49, b 0.50) and prefers a low bar on (b) (0.25:
  +2.0 ± 0.9). So the K switch turns on whether the free kicker keeps the job, which `kdef.team_kickers` decides
  live and these stand-ins cannot. The top-12 sample is level throughout.
- **Verdict:** not derivable. A real derivation needs the served rest-of-season edge and what followed: the wide
  ledger has frozen every rostered player and shown free agent since 13 Dec, so the 2027 season gives it.

## The 40% cap: this league's K/DEF claims, 2023–26
| | Claims (won) | Median bid | Largest | Bid as a share of FAAB left: median / 90th | At 20%+ | At 40%+ | At 50%+ |
|---|---|---|---|---|---|---|---|
| K | 168 (110) | $1 | $15 | 1.2% / 6.2% | 6 | 5 | 3 |
| DEF | 443 (231) | $3 | $69 | 2.9% / 22.9% | 49 | 25 | 18 |
| Both | 611 (341) | $3 | $69 | 2.2% / 17.8% | 55 | 30 | 21 |

- Of the 30 bids at 40%+, 24 came from a budget of $36 or less (a $5 bid with $10 left), and 17 won. Six had real
  money behind them, all DEF: $69 of $119, $51 of $106, $29 of $56, $23 of $52, $17 of $38, $16 of $37.
- 16 of the 341 winning K/DEF claims (4.7%) were above 40% of the winner's FAAB: bids our rule would not match.
  6.7% of K/DEF claims were made with under $25 left, which is where a cap of 40% falls below the usual contested
  DEF price ($8) and starts to decide.
- Whether the cap ever changed one of our own bids was not replayed (our bid rule's history exists only on boards
  since 13 Dec). It is a guard on spending, and nothing here measures what a different guard would have won or lost.

## What was not done
- No new value, so no switch and no new test; `waivers.py` changes are comments only.
- The stream sample does not replay claim order, the drop, or a free add on game day (no FAAB): each would move the
  cost a little, and the curve is flat across every cost read here.
- K and DEF were read with one bar each as registered; a bar per position was not registered and is not claimed.

## Follow-ups
- (S, after 2027 Week 8) Re-read `PIVOT_GAIN` on the wide ledger's served rest-of-season K/DEF edges and the
  points that followed; needs the ledger to keep each K/DEF row's later weeks (check `ledger_wide.py` first).
- (S) How often the best-projected free kicker is still his team's kicker two and four weeks on, by how he got the
  job: the fact the K switch turns on.
- (with Stage 7) The top-12 sample's lower DEF bar (0.5) alongside the 0.5-point gap bars.
