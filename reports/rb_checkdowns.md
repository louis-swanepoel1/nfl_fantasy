# RB check-downs under a new QB (research; nothing live changed)

> Owner, 2 Dec 2026: "Etienne the lead back and the passing back ... and a new qb. Lot of check downs for new
> qb's right? Higher floor maybe?"

Pre-registration: `scripts/dev/rbcheck/reg.py` (commit f67c5b2f, before any score), registry
`reports/registry/rb_checkdowns.jsonl`. Tables: `reports/rb_checkdowns.json` (keys `measure`, `score`). Scripts:
`scripts/dev/rbcheck/flags.py`, `measure.py`, `score.py`. Rows: graded RB rows 2021-26, Weeks 2-18 (7,967; 1,240 in a
new QB's starts 1-4, 287 of them pass-catching backs).

## Verdict

**There is nothing here: a new QB does not mean more check-downs to the backs, and it does not raise a back's floor.
Nothing is adopted and nothing live changes.**

- **Pick-right on close pairs: no real change.** Close calls 53.90% → 53.99% (19,095 pairs); pairs holding a
  new-QB back 53.21% → 53.49% (5,686 pairs: 328 ordered differently, 171 won, 155 lost, net +16, about 0.9 SE of a
  coin flip); top 24 a week, numbers within 3 points, 54.63% → 54.78%.
- **Miss size: a touch worse.** MAE 4.4476 → 4.4485, −0.020% (z −0.80) on all 7,967 rows; on the 1,240 new-QB rows
  4.333 → 4.338, −0.13% (z −0.8).
- **Season by season** (z; 2026 is one of six): 2021 0.00 (the slope is not fitted yet), 2022 −0.27, 2023 +0.51,
  2024 −1.37, 2025 −1.53, 2026 −0.48. No season blocks (none below z −2); one season of six is a gain.
- **`protocol.verdict`: no path.** Not above 2 SE (it is below 0), so neither the 2-SE nor the small-win path; the
  sound path was closed before scoring because the target-share measure (G1) failed. Not on the watch list.
  It is that registered rule, not the z bars, that shuts the sound path: pooled and new-QB-row z are both −0.8,
  inside the −1 bar, so with G1 passed the same numbers would have read "sound". The path exists for something
  real and measured; here the measured effect (target share, receiving points) is absent or negative.
- **The fitted correction points the wrong way.** The walk-forward slope is negative in every fitted week (−0.19 at
  its lowest, −0.03 by the end of 2026): the data would take a little *off* backs under a new QB, and less with every
  season of rows.
- **Floor (the owner's question): no.** At the same projected number, backs under a new QB score under 5 points as
  often as backs under a settled one (10-14 points: 11.6% against 10.7%; pass-catching 14+: 4.9% against 3.5%; all
  within noise). Over all new-QB rows, 43.0% of games are under 5 and 41.8% of our numbers are.
- **Targets (Step 1):** the backs' share of team targets in a new QB's starts 1-4 is 18.5% against 18.6% in the six
  games before him (−0.10 points, z −0.2, 208 spells). Backs score 0.33 *fewer* receiving points there (z −3.3).
- **Placebo:** the same fit on the team's games 5-8 after the change scores −0.020% (z −1.2), the size of the
  primary. The primary cannot be told from it.
- **By QB experience:** first-career starters −0.017% (z −0.7), veteran new starters −0.012% (z −0.6); both slopes
  negative. The backs' target share moves +0.12 points (z +0.2) for first-career QBs and −0.22 (z −0.4) for veterans.
- **By back role:** pass-catching backs (expected share 10%+) are the rows the correction hurts most: −0.58%
  (z −1.3, 287 rows, thin); other backs +0.07% (z +0.5); lead backs −0.08% (z −0.3). A flat offset for pass-catching
  backs alone: −0.012% (z −1.5), worse in each of the four seasons it is on.
- **Base alone:** the same term on own_model's number: −0.015% (z −0.8). Base does not under-project there, so the
  Blend has nothing to absorb.

**Why the correction was scored at all.** The registered gate passed on its second leg only: G2, the *mean* of
actual − served on pass-catching backs in those starts, is +1.04 points (z +2.3, 287 rows). But we serve a median, so
the mean miss is positive for every group of backs: +1.53 (z +6.7) for pass-catching backs under a settled QB. Against
them the new-QB rows are 0.49 points lower (z −1.0), and their median miss is −0.06. The gate's wording was a flaw
found only by running it; the registration was not changed after the fact, and the score confirms there was nothing
behind it.

**Caveats.**
- The gate read the same rows the slope is fitted on. Walk-forward fitting guards the score (each week's slope comes
  from earlier weeks only; proof in Step 3), and the result is negative anyway.
- Expected realised gain: none. Nothing adopts; `verdict` books a non-adopting result at × 0.15 of −0.020%, which is nil.
- The expected starter is the true point-in-time one (the stored `qb_start` row `own_model.add_fields` uses), not a
  proxy. A first start is rarely expected beforehand, so start 1 is thin (55 graded rows) and the stored `om_newqb`
  flag (97 graded rows) never reaches the registered 200 rows to fit: that diagnostic scores exactly 0.
- RB's served recipe gives the median-regression member zero weight, so the primary is a term on the served number,
  not a model input.
- Research only. Had it passed, wiring it (a Base or Blend input, `FIELDS_VERSION` bump, blend-train rebuild, switch)
  would have needed the owner's word. It did not pass, so there is nothing to wire.
- Left open, as hypotheses only (two of fourteen cells in Step 1, both thin): lead-only backs' target share +1.32
  points over expected (z +3.4, 252 rows) and pass-catching-only backs' −2.67 (z −3.2, 81 rows).

## Step 1: targets and receiving points

**G1, team level (the registered measure).** Per new-QB spell: the RB group's share of team targets in the D games
minus the same team's RB share in its 6 played games before start 1. Mean over spells, SE clustered by team-season.
Percentage points.

| cut | change | z | spells |
|---|---|---|---|
| **all (G1)** | **−0.10** | **−0.2** | 208 |
| only games he threw 10+ passes | −0.08 | −0.2 | 182 |
| first-career QB (under 8 career games) | +0.12 | +0.2 | 77 |
| veteran new starter | −0.22 | −0.4 | 131 |
| baseline in the same season | −0.03 | −0.0 | 97 |
| baseline reaches last season | −0.15 | −0.2 | 111 |
| start 1 (thin: 21) / 2 / 3 / 4 | +0.34 / −0.24 / +0.07 / +0.07 | +0.2 / −0.4 / +0.1 / +0.1 | 21 / 158 / 153 / 132 |
| 2021 | −1.07 | −1.1 | 39 |
| 2022 | −0.40 | −0.4 | 32 |
| 2023 | +0.97 | +0.8 | 40 |
| 2024 | −1.11 | −1.1 | 34 |
| 2025 | +2.09 | +1.6 | 34 |
| 2026 (thin: 29) | −1.30 | −1.2 | 29 |

Three seasons up, three down, none past z 2. Start 1 is thin because the model rarely *expected* a first start
before it happened (see Method). A hindsight version on the QB who actually started, Week 1 included, reads +0.47
points (z +1.2, 231 spells), start 1 alone +0.77 (z +1.3, 187), first-career +0.61 (z +0.9), 2 of 6 seasons down:
half a target share point at most, not significant, and not something a point-in-time flag can use.

**Player level.** Each D row against the non-D mean of the same season and expected-share band (`om_tsh_c` cut at
5, 10, 15%); SE clustered by team-game. Share = his targets ÷ team targets that game, less his Base expected share.
Receiving points = catches × 1 + yards × 0.1 + TDs × 6 (the league's scoring; distance bonuses are not in the row).

| cell | rows | share − expected (pts) | targets | receiving points |
|---|---|---|---|---|
| all D | 1,240 | +0.01 (z +0.1) | −0.02 (z −0.3) | −0.33 (z −3.3) |
| start 1 (thin) | 55 | +0.58 (z +0.6) | −0.09 (z −0.3) | −0.67 (z −1.7) |
| start 2 | 412 | −0.25 (z −1.0) | −0.10 (z −1.0) | −0.36 (z −2.0) |
| start 3 | 424 | +0.04 (z +0.1) | −0.02 (z −0.2) | −0.39 (z −2.7) |
| start 4 | 349 | +0.20 (z +0.6) | +0.09 (z +0.8) | −0.15 (z −0.7) |
| first-career QB | 461 | +0.08 (z +0.3) | −0.12 (z −1.3) | −0.43 (z −2.7) |
| veteran QB | 779 | −0.03 (z −0.1) | +0.04 (z +0.6) | −0.26 (z −2.1) |
| lead only (thin) | 252 | +1.32 (z +3.4) | +0.48 (z +3.9) | +0.34 (z +1.4) |
| pass-catching only (thin) | 81 | −2.67 (z −3.2) | −1.15 (z −4.7) | −2.38 (z −6.1) |
| lead and pass-catching (thin) | 206 | +0.43 (z +0.7) | +0.19 (z +1.0) | −0.10 (z −0.3) |
| neither | 701 | −0.27 (z −1.5) | −0.13 (z −2.0) | −0.40 (z −4.0) |
| pass-catching, all (thin) | 287 | −0.44 (z −0.9) | −0.19 (z −1.2) | −0.74 (z −2.6) |
| pass-catching, first-career QB (thin) | 100 | −0.32 (z −0.4) | −0.46 (z −1.8) | −1.05 (z −2.1) |
| pass-catching, veteran QB (thin) | 187 | −0.51 (z −0.8) | −0.04 (z −0.2) | −0.57 (z −1.7) |

By season, all D rows (every season cell is thin, 174-234 rows): receiving points 2021 −0.33, 2022 −0.54, 2023 −0.32,
2024 −0.24, 2025 +0.04, 2026 −0.56: five of six down. Pass-catching backs by season (41-57 rows each): −0.75, −2.02,
+0.05, −0.62, −0.78, −0.50.

Read plainly: the one role that gains is the lead back who is *not* the passing back (about half a target more than
expected; thin, 252 rows), and the pure passing back loses (thin, 81 rows). Those two cells were not registered as
tests, they are two of fourteen, and they point the opposite way to the idea for the passing back. They are
hypotheses at most.

## Step 2: the served number, the Base number, the floor

Actual − number, graded rows; SE clustered by team-game. "v matched" = the D rows against the non-D mean of the same
season and expected-share band.

| rows | n | served: mean | served: median | Base: mean | served, non-D mean | served D v matched non-D | served MAE D / non-D |
|---|---|---|---|---|---|---|---|
| all | 1,240 | +1.16 (z +7.1) | −0.10 | +1.07 (z +6.2) | +1.42 (z +18.9) | −0.27 (z −1.6) | 4.33 / 4.47 |
| **pass-catching (G2)** | 287 | **+1.04 (z +2.3)** | −0.06 | +1.09 (z +2.3) | +1.53 (z +6.7) | −0.42 (z −0.9) | 5.81 / 6.37 |
| pass-catching, first-career QB (thin) | 100 | +1.48 (z +1.9) | −0.12 | +1.47 (z +1.9) | | +0.02 (z +0.0) | 6.39 |
| pass-catching, veteran QB (thin) | 187 | +0.81 (z +1.4) | +0.15 | +0.87 (z +1.5) | | −0.65 (z −1.2) | 5.50 |
| lead only (thin) | 252 | +1.49 (z +3.1) | −0.46 | +1.31 (z +2.6) | +1.79 (z +8.3) | −0.02 (z −0.1) | 5.73 / 6.13 |
| pass-catching only (thin) | 81 | +1.24 (z +1.7) | +1.04 | +1.27 (z +1.7) | +2.07 (z +6.1) | −0.24 (z −0.3) | 4.97 / 5.15 |
| lead and pass-catching (thin) | 206 | +0.96 (z +1.7) | −0.21 | +1.01 (z +1.7) | +1.30 (z +4.5) | −0.49 (z −0.9) | 6.14 / 6.88 |
| neither | 701 | +1.08 (z +6.3) | −0.06 | +0.97 (z +5.4) | +1.26 (z +16.3) | −0.29 (z −1.7) | 3.23 / 3.22 |
| start 1 (thin) / 2 / 3 / 4 | 55 / 412 / 424 / 349 | +1.37 / +1.33 / +1.08 / +1.00 | +0.17 / −0.12 / −0.11 / −0.06 | +1.23 / +1.31 / +0.95 / +0.89 | | −0.04 / −0.11 / −0.34 / −0.40 | 4.57 / 4.58 / 4.20 / 4.16 |

Season by season (all D rows; each thin, 174-234 rows): served D mean miss 2021 +0.53, 2022 +0.86, 2023 +1.09, 2024
+1.04, 2025 +1.91, 2026 +1.55; non-D +1.65, +1.20, +1.20, +1.41, +1.59, +1.51; D v matched non-D −1.16 (z −2.7),
−0.32, −0.14, −0.44, +0.37, +0.09. Pass-catching D rows by season (41-57 rows): +0.09, +0.88, +1.14, +1.02, +0.93,
+2.52 against non-D +1.10, +1.49, +0.99, +2.03, +1.72, +2.03: under the non-D figure in four of six.

- Neither the Blend nor Base under-projects backs under a new QB by more than it does every back; if anything the
  new-QB rows come in a little lower (−0.27, z −1.6).
- The Blend and Base tell the same story: the Blend has not absorbed something Base misses.
- Our numbers are no worse there: MAE 4.33 on D rows against 4.47 on the rest.

**Floor: share of rows under 5 points, at the same served number.**

| served number | D rows | D under 5 | non-D rows | non-D under 5 | difference |
|---|---|---|---|---|---|
| under 6 | 616 | 68.5% | 3,364 | 70.2% | −1.7 pts (z −0.8) |
| 6-10 | 287 | 27.2% | 1,315 | 27.0% | +0.2 (z +0.1) |
| 10-14 | 232 | 11.6% | 1,087 | 10.7% | +1.0 (z +0.4) |
| 14+ | 105 | 5.7% | 961 | 4.4% | +1.3 (z +0.6) |
| pass-catching, 6-10 | 75 | 21.3% | 281 | 22.8% | −1.4 (z −0.3) |
| pass-catching, 10-14 | 109 | 14.7% | 408 | 12.0% | +2.7 (z +0.7) |
| pass-catching, 14+ | 81 | 4.9% | 628 | 3.5% | +1.4 (z +0.6) |

No higher floor. For the backs anyone starts (10+), the share of duds is a touch higher under a new QB, within noise.

## The gate, as registered

| leg | value | z | n | passes |
|---|---|---|---|---|
| G1: RB target share, D games − the 6 before | −0.10 points | −0.2 | 208 spells, 129 team-seasons | no |
| G2: mean (actual − served), D rows with `om_tsh_c` ≥ 0.10 | +1.04 points | +2.3 | 287 rows | yes |

Gate: **passed** (either leg is enough). The G2 leg compares a mean with a median number, so it would pass for
almost any group of backs; the like-for-like comparison is the −0.49 (z −1.0) above. This is a flaw in the gate's
wording, found only by running it; the registration is not changed after the fact. For Step 3: the primary's slope
is a least-absolute-error fit, so it reads the median miss (about 0 here), not this mean.

## Method

- **D (new-QB start), as registered:** the team's expected starter has at most 3 earlier games of 10+ pass attempts
  for this team among the team's last 16 played games before the week (his starts 1-4). No constant was searched.
- **The expected starter is the true point-in-time one, not a proxy:** the team's QB row with `qb_start` = 1 in the
  stored week rows (`data/training/rows_*.json.gz`, `.cache/matrix_rows_2026_*`), which `own_model.add_fields` uses
  for `om_newqb`. Check: `om_newqb` recomputed from that starter equals the stored column on 10,275 of 10,275 rows.
  117 of 10,392 RB rows (1.1%) have no stored starter; they are never D.
- **Start 1 is rare by construction:** before a first start the chart often still named the old QB, so the model did
  not expect it. Start-1 rows: 78 in the matrix (55 graded), every one with `om_newqb` = 1; `om_newqb` = 1 rows 137,
  of which 78 are start 1 and 129 are D (the other 8: a QB back after 7+ team games away). Week 1 is not in the frame.
- **Counts (all matrix rows / graded):** D rows 2021-26: 264, 303, 310, 236, 265, 253 (1,631); graded 211, 221, 234,
  174, 211, 189 (1,240). Spells 39, 34, 41, 34, 35, 30. Graded start 1/2/3/4: 55 / 412 / 424 / 349. First-career QB
  461 graded rows, veteran 779.
- **Career count:** games of 10+ passes before the week, any team: nflverse weekly stats from 2020 plus PFR's weekly
  passing file for 2018-19 (attempts inferred from bad-throw share). A QB drafted before 2018 with under 8 counted
  games cannot be counted fully and is classed veteran (76 graded D rows).
- **Point-in-time proof** (`flags.py pit`): k, career count and D recomputed on a history holding only games before
  the week, for CHI 2021 Week 2, SEA 2021 Week 8 and LV 2025 Week 2: identical on all three.
- **Spells and placebo (bookkeeping, not searched):** a QB's D weeks for a team join one spell when at most 8 team
  games apart; the spell's start 1 is his first 10+ pass game in the window, else its first D week. G1 needs 3+
  baseline games (a bookkeeping rule in `measure.py`, not in the registration; it drops 0 of 208 spells). Placebo rows = the team's games 5-8 counting from start 1, same season, not themselves D (1,609
  rows, 1,161 graded; mean served miss +1.21, pass-catching +1.88: described only, not scored).
- **Served** = `rainx.frame('RB')` on scratch arm HRB (`FIELDS_VERSION` 20); Base = the frame's `champ`.
- **Caveats:** the gate reads the same rows the slope is later fitted on (walk-forward scoring guards it; apply the
  expected-realised discount). RB's served recipe gives the median-regression member zero weight in `rainx.frame`,
  which is why the primary is a served-layer term. Cells under 300 player-weeks are named thin; every single-season
  cell is.

## Step 3: the correction, scored

Script `scripts/dev/rbcheck/score.py` (`--record`; `check` for the point-in-time proof). Tables: `reports/rb_checkdowns.json` (key `score`). Every variant below was registered before any score (f67c5b2f); the control is the number each one corrects and scores exactly 0 (asserted on every run). No path is a sound path: G1 failed, so that path was closed before scoring.

**Primary `newqb4_xtgt_served`: served + b × D × expected targets, b fitted walk-forward.**

Pick-right on close pairs (control → candidate):

| pairs | control | candidate | pairs |
|---|---|---|---|
| close calls, all (top 36 a week, within 2 points) | 53.90% | 53.99% | 19,095 |
| close calls holding a D row | 53.21% | 53.49% | 5,686 |
| top 24 a week, every pair (`pairwise.hit_rate`) | 59.57% | 59.65% | 27,324 |
| top 24 a week, numbers within 3 points | 54.63% | 54.78% | 14,639 / 14,610 |

Of the 5,686 close pairs holding a D row the candidate orders 328 differently: 171 won, 155 lost, net +16 (a coin-flip z of about +0.9). That is noise, and the miss size moves the other way.

Miss size (MAE against actual points), identical rows, SE clustered by team-game:

| season | rows | MAE control | MAE candidate | change | z | D rows | D rows: MAE control → candidate | D change | D z |
|---|---|---|---|---|---|---|---|---|---|
| 2021 | 1,370 | 4.7631 | 4.7631 | +0.000% | +0.00 | 211 | 4.418 → 4.418 | +0.00% | +0.00 |
| 2022 | 1,443 | 4.3263 | 4.3273 | −0.024% | −0.27 | 221 | 3.840 → 3.846 | −0.17% | −0.26 |
| 2023 | 1,366 | 4.1148 | 4.1128 | +0.049% | +0.51 | 234 | 4.356 → 4.344 | +0.27% | +0.51 |
| 2024 | 1,339 | 4.3478 | 4.3511 | −0.077% | −1.37 | 174 | 4.366 → 4.392 | −0.59% | −1.36 |
| 2025 | 1,380 | 4.6627 | 4.6649 | −0.048% | −1.53 | 211 | 4.882 → 4.897 | −0.30% | −1.55 |
| 2026 | 1,069 | 4.4796 | 4.4803 | −0.016% | −0.48 | 189 | 4.142 → 4.146 | −0.10% | −0.47 |
| **pooled** | 7,967 | 4.4476 | 4.4485 | **−0.020%** | **−0.80** | 1,240 | 4.333 → 4.338 | −0.13% | −0.80 |

2021 scores exactly 0 because the slope is 0 until 200 earlier D rows exist (first fitted week 3 of 2022). Won or tied (within 1 SE) 4 of 6 seasons; no season below z −2 (`season_check`: none blocks). **`protocol.verdict`: no path.** 2-SE: pooled gain not above 2 SE (z -0.82); pooled gain under 0.5% of the error (-0.02%). Small win: pooled gain not above 2 SE (z -0.82). Sound: closed (G1 failed). Watch list: no.

**The slope is negative in every fitted week**: it runs from −0.186 to 0 and ends at −0.029 points per expected target (1,137 rows). By season, first and last week: 2021 +0.000 → +0.000; 2022 +0.000 → −0.120; 2023 −0.120 → −0.120; 2024 −0.120 → −0.082; 2025 −0.077 → −0.038; 2026 −0.042 → −0.029. So the fit takes points *off* backs under a new QB, the opposite of the check-down idea, and it shrinks toward 0 as rows arrive. The correction is small: mean move 0.16 points on D rows, largest 1.51, 79 rows moved half a point or more.

Cells of the primary (same rows, same candidate):

| rows | n | MAE change | z |
|---|---|---|---|
| D first-career QB | 461 | −0.053% | −0.21 |
| D lead back | 458 | −0.076% | −0.28 |
| D other backs | 953 | +0.069% | +0.55 |
| D pass-catching (thin) | 287 | −0.575% | −1.29 |
| D start 1-2 | 467 | −0.212% | −0.96 |
| D start 3-4 | 773 | −0.077% | −0.33 |
| D veteran QB | 779 | −0.178% | −0.80 |
| non-D | 6,727 | +0.000% | +0.00 |
| top 24 | 2,376 | −0.008% | −0.17 |

**Floor on D rows: games under 5 points against numbers under 5.**

| D rows | n | games under 5 | control numbers under 5 | candidate numbers under 5 | median game | mean control → candidate |
|---|---|---|---|---|---|---|
| all, every number | 1,240 | 43.0% | 41.8% | 42.8% | 6.1 | 6.87 → 6.71 |
| all, served 0-6 | 616 | 68.5% | 84.1% | 86.2% | 2.4 | 2.89 → 2.81 |
| all, served 6-10 (thin) | 287 | 27.2% | 0.0% | 0.0% | 8.7 | 7.98 → 7.79 |
| all, served 10-14 (thin) | 232 | 11.6% | 0.0% | 0.0% | 10.9 | 11.79 → 11.53 |
| all, served 14+ (thin) | 105 | 5.7% | 0.0% | 0.0% | 15.5 | 16.27 → 15.95 |
| pass-catching, every number (thin) | 287 | 16.0% | 3.1% | 5.2% | 11.4 | 11.75 → 11.41 |
| pass-catching, served 0-6 (thin) | 22 | 45.5% | 40.9% | 68.2% | 5.8 | 4.83 → 4.54 |
| pass-catching, served 6-10 (thin) | 75 | 21.3% | 0.0% | 0.0% | 9.3 | 8.29 → 7.98 |
| pass-catching, served 10-14 (thin) | 109 | 14.7% | 0.0% | 0.0% | 11.7 | 11.99 → 11.65 |
| pass-catching, served 14+ (thin) | 81 | 4.9% | 0.0% | 0.0% | 14.6 | 16.50 → 16.14 |

Over all D rows the share of numbers under 5 already matches the share of games under 5 (41.8% against 43.0%); the candidate lowers numbers, so it adds numbers under 5 (42.8%). A number is a median, so a 10-14 back never shows under 5 while one game in nine lands there: that gap is the same under a settled QB (Step 2's floor table). **A new QB does not raise a back's floor.**

**Diagnostics (never adoptable), each scored against its own control.**

| variant | flagged rows | MAE change pooled | z | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 (z) | flagged rows | close pairs holding a flagged row | changed, net | correction (min..max, last) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `newqb4_xtgt_served` (primary) | 1,240 | −0.020% | −0.80 | +0.00 | −0.27 | +0.51 | −1.37 | −1.53 | −0.48 | −0.131% (z −0.8) | 53.21% → 53.49% (5,686) | 328, +16 | −0.186..+0.000, −0.029 |
| `newqb4_xtgt_firstcareer` | 461 | −0.017% | −0.73 | +0.00 | −0.09 | +0.17 | −1.06 | −0.11 | −1.35 | −0.304% (z −0.7) | 52.81% → 53.00% (2,099) | 201, +4 | −0.329..+0.000, −0.048 |
| `newqb4_xtgt_veteran` | 779 | −0.012% | −0.58 | −0.38 | −0.01 | +0.21 | −0.79 | −1.83 | −0.05 | −0.128% (z −0.6) | 53.50% → 53.65% (3,858) | 220, +6 | −0.167..+0.000, −0.029 |
| `newqb1_xtgt_matonly` | 97 | +0.000% | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.000% (z +0.0) | 54.33% → 54.33% (485) | 0, +0 | +0.000..+0.000, +0.000 |
| `newqb4_flat_passback` | 287 | −0.012% | −1.45 | +0.00 | +0.00 | −0.23 | −1.21 | −1.50 | −1.46 | −0.253% (z −1.5) | 51.95% → 52.06% (2,643) | 71, +3 | −0.577..+0.193, +0.157 |
| `newqb4_xtgt_base` | 1,180 | −0.015% | −0.81 | +0.00 | −0.48 | +0.37 | −1.09 | −1.71 | −1.24 | −0.098% (z −0.8) | 53.86% → 54.04% (5,447) | 203, +10 | −0.147..+0.000, −0.009 |
| `placebo_shift4` | 1,161 | −0.020% | −1.23 | −1.78 | −1.08 | +0.52 | −0.19 | +0.38 | −0.86 | −0.148% (z −1.2) | 54.90% → 54.67% (4,888) | 197, −11 | −0.142..+0.171, +0.046 |

- `newqb4_xtgt_firstcareer`: first-career QBs, the case the idea is strongest for: slope negative throughout, MAE a touch worse. Nothing.
- `newqb4_xtgt_veteran`: veteran new starters: the same.
- `newqb1_xtgt_matonly`: the stored `om_newqb` flag has 97 graded rows in six seasons (86 fit rows by the end), so the registered 200-row minimum is never reached and the correction is never switched on: it scores exactly 0. Too few first starts are expected beforehand to fit anything on them.
- `newqb4_flat_passback`: the correction is a flat offset in points, not a slope: negative through 2025 (a median miss just under 0), turning positive during 2026; MAE a touch worse in every season it is on.
- `newqb4_xtgt_base`: the same term on Base alone (7,717 rows with a Base number): negative slope, MAE a touch worse. Base does not under-project there either, so there is nothing for the Blend to have absorbed.
- `placebo_shift4`: the team's games 5-8 after start 1: the same size as the primary (−0.020%, z −1.2 against −0.020%, z −0.8) with a slope that is mostly positive. The primary cannot be told from the placebo: both are noise.

**Point-in-time proof of the fit** (`score.py check`): the slope for Week 9 of 2024 is −0.102760 from 717 rows, the latest of them Week 8 of 2024, none from Week 9 or later; a brute-force search over every ratio finds the same slope and loss (3,157.325); with every score of Week 9 of 2024 and later replaced by 999 the slope is unchanged.

**Expected realised gain:** nothing adopts, so nothing is booked. For the record, `verdict` books a non-adopting result at the small-win share (× 0.15): −0.0030% of the error, which is nil.

## Every registered variant

| Idea | Variant | Role | Spec | Registered | Result |
|---|---|---|---|---|---|
| rb_checkdowns | gate_measure | diagnostic | Steps 1-2, descriptive, run FIRST; they decide whether the primary is scored. D (new-QB start, point-in-time): the team's expected starter as own_model reads him for that week (the `starter` add_fields uses for om_newqb / _team_qb) has at most 3 earlier games of 10+ pass attempts for this team among the team's last 16 played games before the week (History.team_qbs, games before the week only): his starts 1-4. Check: D's start-1 rows against the stored om_newqb column (a 6-game window, so not identical; the overlap is reported). G1: per new-QB spell, the RB group's share of team targets in the D games minus the same team's RB share in its 6 played games before start 1 (mean over spells, SE clustered by team-season). G2: mean (actual - served) on graded RB D rows with om_tsh_c >= 0.1 (SE clustered by team-game), served = rainx.frame('RB') on arm HRB. GATE: the primary and the scored diagnostics run only if G1 > 0 with z >= 2 or G2 > 0 with z >= 2; otherwise they are recorded 'not run: gate' and the report says there is nothing there. Also reported, no gate: player target share and receiving points v his Base expected share, by start number 1..4, QB experience (first career: under 8 career games of 10+ passes; veteran: the rest), role (om_lead; pass-catching om_tsh_c >= 0.1), the Base number's residual (champ), season by season, cells under 300 rows named thin | 2026-12-25T16:47:40 | {"G1":{"clusters":129,"n_spells":208,"pass":false,"se":0.004754096580875085,"value":-0.0009622437425999328,"z":-0.20240306990625187},"G2":{"median":-0.06347718644436018,"n_rows":287,"pass":true,"se":0.4538033616441296,"value":1.0413591510194158,"z":2.2947365291578525},"G2_context":{"D_minus_nonD":-0.4890546311830999,"D_minus_nonD_z":-0.9621543954918408,"nonD_pass_catching_mean_resid":1.5304137822025157,"nonD_z":6.6842104646122396,"vs_matched_nonD":-0.41634700385596657,"vs_matched_nonD_z":-0.9086060431081782},"counts":{"D":1240,"D_by_season":{"2021":211,"2022":221,"2023":234,"2024":174,"2025":211,"2026":189},"D_pass_catching":287,"D_pc_by_season":{"2021":56,"2022":46,"2023":57,"2024":46,"2025":41,"2026":41},"career_count_censored":76,"first_career":461,"graded_2021_26":7967,"om_newqb":97,"om_newqb_and_D":89,"spells_by_season":{"2021":39,"2022":34,"2023":41,"2024":34,"2025":35,"2026":30},"start1_and_om_newqb":55,"start_no":{"1":55,"2":412,"3":424,"4":349},"veteran":779,"with_expected_starter":7885},"flags":"/tmp/claude-0/s/411218860976/scratchpad/rbcheck/flags.npz","gate":true,"tables":"reports/rb_checkdowns.json (measure)"} |
| rb_checkdowns | newqb4_xtgt_served | primary | PRIMARY. A new-QB-start x expected-targets term on RB's served number, fitted walk-forward: candidate = max(served + b_t x D x om_xtgt_cq, 0); served unchanged where D = 0. D (new-QB start, point-in-time): the team's expected starter as own_model reads him for that week (the `starter` add_fields uses for om_newqb / _team_qb) has at most 3 earlier games of 10+ pass attempts for this team among the team's last 16 played games before the week (History.team_qbs, games before the week only): his starts 1-4. Check: D's start-1 rows against the stored om_newqb column (a 6-game window, so not identical; the overlap is reported). b_t for target week t = the least-absolute-error slope of (actual - served) on om_xtgt_cq through the origin over graded RB D rows of weeks strictly before t in 2021-26 (the weighted median of resid/xtgt, weights xtgt, xtgt > 0); b_t = 0 until 200 such rows exist; no clip, no other tuning (one slope for every QB and every back). Served = the Blend as served (dev/rainx/rainx.frame, mat and wf of scratch arm HRB, FIELDS_VERSION 20), control = served (scores exactly 0). Scored on identical graded rows 2021-26, paired, SE clustered by team-game (rainx.paired), protocol.verdict with season_check (2026 one season of six; a season blocks only below z -2); targeted rows = D rows. Led by pick-right on close pairs (rainx.pick_right: all close pairs and pairs holding a D row; pairwise.hit_rate on the top 24) and miss size (MAE); plus the floor: share of D rows scoring under 5 points, actual v share of numbers under 5, control v candidate. The sound path is open only if gate G1 passed (a measured target-share lift). Passing is a research finding: wiring it as a Base/Blend input is a separate, owner-approved job (FIELDS_VERSION bump, blend-train rebuild) | 2026-12-25T16:47:40 | primary; rows 7967, D 1240; MAE 4.4476 -> 4.4485 -0.020% z -0.80; seasons 2021 +0.000% z +0.00 2022 -0.024% z -0.27 2023 +0.049% z +0.51 2024 -0.077% z -1.37 2025 -0.048% z -1.53 2026 -0.016% z -0.48; D rows -0.13% (z -0.8, n 1240); close pairs 53.90% -> 53.99% (19095), holding a D row 53.21% -> 53.49% (5686; changed 328, net +16); top-24 close 54.63% -> 54.78%; slope -0.186..+0.000, last -0.029; path None (2-SE: pooled gain not above 2 SE (z -0.82); pooled gain under 0.5% of the error (-0.02%); small win: pooled gain not above 2 SE (z -0.82); sound closed, G1 failed) |
| rb_checkdowns | newqb4_xtgt_firstcareer | diagnostic | The primary with D limited to first-career-start QBs (under 8 career games of 10+ passes); slope fitted on those rows only, 0 until 100 rows | 2026-12-25T16:47:40 | diagnostic; rows 7967, flagged 461; MAE 4.4476 -> 4.4484 -0.017% z -0.73; seasons 2021 +0.000% z +0.00 2022 -0.005% z -0.09 2023 +0.017% z +0.17 2024 -0.078% z -1.06 2025 -0.002% z -0.11 2026 -0.044% z -1.35; flagged rows -0.30% (z -0.7, n 461); close pairs 53.90% -> 53.92% (19095), holding a flagged row 52.81% -> 53.00% (2099; changed 201, net +4); top-24 close 54.63% -> 54.70%; slope -0.329..+0.000, last -0.048; path None (rule alone None; not the pre-registered primary variant (diagnostic variant)); never adoptable |
| rb_checkdowns | newqb4_xtgt_veteran | diagnostic | The primary with D limited to veteran new starters (8+ career games); slope on those rows only, 0 until 100 rows | 2026-12-25T16:47:40 | diagnostic; rows 7967, flagged 779; MAE 4.4476 -> 4.4481 -0.012% z -0.58; seasons 2021 -0.006% z -0.38 2022 -0.000% z -0.01 2023 +0.013% z +0.21 2024 -0.027% z -0.79 2025 -0.045% z -1.83 2026 -0.001% z -0.05; flagged rows -0.13% (z -0.6, n 779); close pairs 53.90% -> 53.93% (19095), holding a flagged row 53.50% -> 53.65% (3858; changed 220, net +6); top-24 close 54.63% -> 54.68%; slope -0.167..+0.000, last -0.029; path None (rule alone None; not the pre-registered primary variant (diagnostic variant)); never adoptable |
| rb_checkdowns | newqb1_xtgt_matonly | diagnostic | The primary with D = the stored om_newqb column alone (first start, 6-game window): a check that the result does not hang on rebuilding the starts 2-4 flag | 2026-12-25T16:47:40 | diagnostic; rows 7967, flagged 97; MAE 4.4476 -> 4.4476 +0.000% z +0.00; seasons 2021 +0.000% z +0.00 2022 +0.000% z +0.00 2023 +0.000% z +0.00 2024 +0.000% z +0.00 2025 +0.000% z +0.00 2026 +0.000% z +0.00; flagged rows +0.00% (z +0.0, n 97); close pairs 53.90% -> 53.90% (19095), holding a flagged row 54.33% -> 54.33% (485; changed 0, net +0); top-24 close 54.63% -> 54.63%; slope +0.000..+0.000, last +0.000; path None (rule alone None; not the pre-registered primary variant (diagnostic variant)); never adoptable |
| rb_checkdowns | newqb4_flat_passback | diagnostic | A flat walk-forward offset in place of the slope: + median(actual - served) of earlier D rows with om_tsh_c >= 0.1, applied to D rows with om_tsh_c >= 0.1 only; 0 until 100 rows | 2026-12-25T16:47:40 | diagnostic; rows 7967, flagged 287; MAE 4.4476 -> 4.4481 -0.012% z -1.45; seasons 2021 +0.000% z +0.00 2022 +0.000% z +0.00 2023 -0.010% z -0.23 2024 -0.020% z -1.21 2025 -0.013% z -1.50 2026 -0.036% z -1.46; flagged rows -0.25% (z -1.5, n 287); close pairs 53.90% -> 53.92% (19095), holding a flagged row 51.95% -> 52.06% (2643; changed 71, net +3); top-24 close 54.63% -> 54.64%; slope -0.577..+0.193, last +0.157; path None (rule alone None; not the pre-registered primary variant (diagnostic variant)); never adoptable |
| rb_checkdowns | newqb4_xtgt_base | diagnostic | The primary's term fitted on and added to the Base member alone (own_model's number, the frame's champ): does Base under-project there, and does the Blend already absorb it. Not a served number | 2026-12-25T16:47:40 | diagnostic; rows 7717, flagged 1180; MAE 4.4860 -> 4.4866 -0.015% z -0.81; seasons 2021 +0.000% z +0.00 2022 -0.021% z -0.48 2023 +0.032% z +0.37 2024 -0.046% z -1.09 2025 -0.035% z -1.71 2026 -0.017% z -1.24; flagged rows -0.10% (z -0.8, n 1180); close pairs 53.72% -> 53.78% (18444), holding a flagged row 53.86% -> 54.04% (5447; changed 203, net +10); top-24 close 53.97% -> 54.02%; slope -0.147..+0.000, last -0.009; path None (rule alone None; not the pre-registered primary variant (diagnostic variant)); never adoptable |
| rb_checkdowns | placebo_shift4 | diagnostic | Placebo: D moved to the same team's games 5-8 after start 1 (same season, no new spell); the same slope fit. A gain here of the primary's size means the primary is a general RB shift, not a new-QB effect | 2026-12-25T16:47:40 | diagnostic; rows 7967, flagged 1161; MAE 4.4476 -> 4.4485 -0.020% z -1.23; seasons 2021 -0.040% z -1.78 2022 -0.071% z -1.08 2023 +0.011% z +0.52 2024 -0.008% z -0.19 2025 +0.014% z +0.38 2026 -0.024% z -0.86; flagged rows -0.15% (z -1.2, n 1161); close pairs 53.90% -> 53.84% (19095), holding a flagged row 54.90% -> 54.67% (4888; changed 197, net -11); top-24 close 54.63% -> 54.63%; slope -0.142..+0.171, last +0.046; path None (rule alone None; not the pre-registered primary variant (diagnostic variant)); never adoptable |
