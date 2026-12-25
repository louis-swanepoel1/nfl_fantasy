# RB check-downs under a new QB (research; nothing live changed)

> Owner, 2 Dec 2026: "Etienne the lead back and the passing back ... and a new qb. Lot of check downs for new
> qb's right? Higher floor maybe?"

Pre-registration: `scripts/dev/rbcheck/reg.py` (commit f67c5b2f, before any score), registry
`reports/registry/rb_checkdowns.jsonl`. Tables: `reports/rb_checkdowns.json` (key `measure`). Scripts:
`scripts/dev/rbcheck/flags.py`, `measure.py`. Rows: graded RB rows 2021-26, Weeks 2-18 (7,967; 1,240 in a new QB's
starts 1-4, 287 of them pass-catching backs).

## Verdict so far

**The data does not show check-downs for a new QB.** In a new starter's first four starts the backs' share of the
team's targets is level with the six games before him (18.5% against 18.6%: −0.10 points, z −0.2, 208 spells), and no
season, start number or QB type shows a lift. Backs score slightly *fewer* receiving points there than like backs
under a settled QB (−0.33 a game, z −3.3). The floor is the same: at the same projected number, backs under a new QB
fall under 5 points as often as the rest.

**The registered gate passes all the same, on its second leg, and for a reason that is not about new QBs.** G2 (the
mean of actual − served on pass-catching backs in those starts) is +1.04 points (z +2.3, 287 rows), above the bar. But
we serve a median, so the *mean* miss is positive for every group of backs: +1.53 (z +6.7) for pass-catching backs
under a settled QB, +1.21 on the placebo rows. Against that, the new-QB rows are 0.49 points *lower* (z −1.0), and
their median miss is −0.06, which is where a median number should sit. So: gate passed as written (G1 failed, G2
passed), the primary is to be scored as registered, and nothing measured here says it will find anything. The sound
path is closed (it was open only if G1 passed).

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
  baseline games. Placebo rows = the team's games 5-8 counting from start 1, same season, not themselves D (1,609
  rows, 1,161 graded; mean served miss +1.21, pass-catching +1.88: described only, not scored).
- **Served** = `rainx.frame('RB')` on scratch arm HRB (`FIELDS_VERSION` 20); Base = the frame's `champ`.
- **Caveats:** the gate reads the same rows the slope is later fitted on (walk-forward scoring guards it; apply the
  expected-realised discount). RB's served recipe gives the median-regression member zero weight in `rainx.frame`,
  which is why the primary is a served-layer term. Cells under 300 player-weeks are named thin; every single-season
  cell is.

## Step 3: the correction, scored

Not run yet (next worker). Flags for it: `/tmp/claude-0/s/411218860976/scratchpad/rbcheck/flags.npz` (`key`, `D`,
`k`, `start_no`, `spell`, `qb`, `career`, `first_career`, `censored`, `placebo`, `om_newqb`; row order = the frame's).
