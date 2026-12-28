# QB stat-line constants derived (job 4b, 28 Dec 2026)

Job 4 of "every number derived" (owner, 22 Dec 2026). 23 constants in `qb_proj`, `qb_rush`, `qb_avail` and
`qb_quality`. Method: `reports/derivation_protocol.md`; pre-registration and every run:
`reports/registry/qb_statline_20261228.jsonl`; numbers: `reports/research_qb_statline.json` (keys `t1`, `t2`, `t3`);
harness: `scripts/dev/qbstat/`. Research only: nothing is switched on.

Miss size = MAE of the served number against the fantasy points scored (+ = derived misses less). Pick-right = the
share of close pairs (within 3.0 points, same season-week) put in the right order (+ = derived better), in
percentage points. The served QB number misses by 8.24 points a row today (6,756 graded QB rows, 2013-26).

## The table

| constant | today | derived (2027 pick) | miss size change | pick-right change | verdict |
|---|---|---|---|---|---|
| `qb_proj.K_GAMES` | 6 | 3 | +0.0019 pts (+0.02%, z +1.15) | -0.03pp (z -0.38) | DERIVED-OFF (in the switch) |
| `qb_proj.CAL_SEASONS` | 3 | 8 | -0.0009 (z -0.47) | +0.03pp (z +0.58) | DERIVED-OFF (in the switch) |
| `qb_proj.K_DEF` | 400 | 12800 | -0.0027 (z -0.93) | 0.00pp (z -0.01) | DERIVED-OFF (in the switch) |
| `qb_proj.SEASON_WEIGHT` | d 0.5 (1, 0.5, 0.25) | d 3 (1, 3, 9) | +0.0016 (z +0.24) | +0.01pp (z +0.05) | DERIVED-OFF (in the switch; see below) |
| `qb_proj.QB_GAMES` | 16 | 16 | 0 (pick is today's) | 0 | MEASURED-STANDS |
| `qb_proj.K_ATT` | 300 | (75) | -0.0065 (z -1.56) | -0.10pp (z -0.84) | MEASURED-STANDS |
| `qb_proj.DEF_EXP` | 0.5 | (0.0) | -0.0032 (z -1.17) | +0.02pp | MEASURED-STANDS |
| `qb_proj.TD_IMPLIED_EXP` | 1.0 | (2.0) | -0.0048 (z -2.02) | +0.04pp | MEASURED-STANDS |
| `qb_proj.PRIOR_DB` | 60 | (1600) | -0.0057 (z -1.21) | -0.04pp | MEASURED-STANDS |
| `qb_rush.K_SCR_DB` | 150 | 12 | own rushing error 0.83% smaller (z +8.3); no served number | n/a | DERIVED-OFF (in the switch; 2026 guard) |
| `qb_rush.K_RUN_GAMES` | 4 | (0.25) | own error: fails | n/a | MEASURED-STANDS |
| `qb_rush.K_YPC` | 20 | (2.5) | own error: fails | n/a | MEASURED-STANDS |
| `qb_rush.K_GL_SHARE` | 6 | (2) | own error: fails | n/a | MEASURED-STANDS |
| `qb_rush.K_TEAM_GL` | 6 | (96) | own error: fails | n/a | MEASURED-STANDS |
| `qb_rush.K_40` | 60 | (2.5) | own error: fails | n/a | MEASURED-STANDS |
| `qb_avail.K_CELL` | 10 | (5) | Brier -0.08% (z -0.98), targeted z -1.11 | served number unchanged | MEASURED-STANDS |
| `qb_avail.K_STATUS` | 20 | (2.5) | Brier -0.15% (z -1.31) | unchanged | MEASURED-STANDS |
| `qb_avail.BLOWOUT` | 10 | (7) | Brier +0.12% (z +0.63); 2023 z -2.6, 2026 z -2.3 | unchanged | MEASURED-STANDS (two seasons block) |
| `qb_quality.SEASON_DECAY` | 0.3 | 0.3 | 0 (pick is today's) | 0.00pp | MEASURED-STANDS |
| `qb_quality.OPP_SHRINK` | 400 | 400 | 0 (pick is today's) | +0.00pp | MEASURED-STANDS |
| `qb_quality.MIN_DB` | 5 | (4) | Base RB/WR/TE -0.0003 (z -1.71) | +0.01pp (z +0.9) | MEASURED-STANDS |
| `qb_quality.PPT_EFFECT` | 0.63 | 1.0 | own outcome -0.02% (z -0.62); display only | n/a | DERIVED-OFF (in the switch; display only) |
| `qb_quality.TEAM_TGT_SLOPE` | 14 | (15.5) | own outcome -0.07% (z -1.06) | n/a | MEASURED-STANDS |

A value in brackets is the nested pick that failed its bars: today's stands, the curve is the evidence. Every pick is
interior to its grid. The four `qb_proj` rows give each constant's own nested result; together they are the joint
primary below.

## The joint primary (what the switch would ship)

Idea `qb_statline`, variant `joint_nested_served`, registered by the PM before any score. The four DERIVED-OFF
constants that reach the served QB number, each at its own nested pick season by season, all together, against
today's. Task 2 added nothing that moves a served number.

- **Miss size: -0.0031 points a row (-0.04%, SE 0.0071, z -0.44).** No measured gain; not worse beyond noise.
- **Pick-right on close pairs: -0.02pp (54.35% -> 54.33%, z -0.16)**, 31,430 close pairs.
- Targeted rows (served number moves 0.05+): 5,391 of 6,756, -0.0046 (z -0.55).
- 2021-26 alone: +0.0059 (z +0.40), pick-right z +0.13.
- **Verdict: passes the sound path** (`protocol.verdict`, season check rule `season-guard-r3-2026-12-25`): pooled
  and targeted z both above -1, no season below z -2, pick-right not clearly worse. No season guard needed.

| season | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| miss change | -0.038 | -0.018 | -0.038 | +0.003 | +0.011 | -0.008 | +0.008 | +0.006 | +0.015 | +0.010 | +0.009 | -0.006 | +0.002 |
| z | -1.63 | -1.07 | -1.89 | +0.31 | +0.95 | -0.44 | +0.47 | +0.44 | +0.57 | +0.22 | +0.34 | -0.18 | +0.03 |

2013 reads today's values (exactly 0). 2013-20 are pooled only; 2021-26 each count in the season check, 2026 as one
season among them. Pick-right by season 2021-26: +0.15, -0.47, +0.35, -0.03, -0.42, +0.78pp (all |z| < 1).

Cells (the joint's change; + better): new starters n 654 -0.043 (z -1.76); QB-change weeks n 121 **thin** +0.015
(z +0.26, borrows the pooled value); weeks 1-6 n 2,109 +0.006 (z +0.46); 7-12 n 2,461 -0.013 (z -1.14); 13-17
n 2,186 -0.001 (z -0.12); top 12 QBs n 2,628 -0.003 (z -0.31); the rest n 4,128 -0.003 (z -0.31). New starters are the
weakest cell, as in task 1; no per-cell value was tested.

Diagnostics (never adoptable, all recorded):

| variant | miss change | z | pick-right z | would pass |
|---|---|---|---|---|
| `joint_minus_K_GAMES` | -0.0023 | -0.33 | +0.46 | yes |
| `joint_minus_CAL_SEASONS` | -0.0018 | -0.26 | -0.47 | yes |
| `joint_minus_K_DEF` | -0.0003 | -0.05 | -0.24 | yes (2016 z -2.07, 2020 z +2.16) |
| `joint_minus_SEASON_WEIGHT` | -0.0030 | -0.84 | **-1.15** | no (pick-right) |
| `joint_fixed` / `pooled_opt` (2027 values every season; in sample) | +0.0167 | +1.86 | +0.21 | yes |
| `predict_only` (2027 values, fit on today's rows) | +0.0195 | +2.33 | -0.33 | - |
| `raw_qb_own` (2027 values, no refit) | -0.0485 | -2.32 | - | - |
| `six_season_only` | +0.0059 | +0.40 | +0.13 | - |
| `pick_right_close1` (close = 1.0) | - | - | -0.42 (-0.16pp) | - |

The joint passed, so no part was dropped: the switch holds all four. The in-sample `joint_fixed` gain (+0.0167,
z +1.86) is what the 2027 values do on the seasons that chose them; the nested arm (-0.0031) is the honest estimate.
The raw `qb_own` gets worse at the 2027 values (z -2.32): Base's refit absorbs it. That is why a switch-on must refit.

## What the owner decides

**Switch on `scripts/derived_qbstat.py` or not.** It holds six values; nothing is on.

- The four `qb_proj` values pass the sound path together, with **no measured gain** (-0.0031 points a row, z -0.44;
  pick-right z -0.16). They are read from the data, chosen only on earlier seasons, which is the sound reason; the
  data cannot tell them from today's. Expected realised gain: about 0.
- `SEASON_WEIGHT` d 3 means a season one back counts 3 times this one, two or more back 9 times. Its curve is flat
  (interval [0.125, 3], plateau centre 1.0 = equal weight), so the pick is not identified. Taking it out of the set
  fails the pick-right bar (`joint_minus_SEASON_WEIGHT`, z -1.15), so it stays in as the rule reads. If the owner
  wants a value that reads sensibly, d 1.0 (equal seasons) is the plateau centre; it was not scored jointly.
- `qb_rush.K_SCR_DB` 150 -> 12: a real gain on qb_rush's own rushing error (+0.83%, z +8.3), but **no build reads
  qb_rush**, so nothing on the page changes. One season clearly worse (2026, z -2.11): a switch-on also needs this
  `data/season_guard.json` entry (proposed, not written; `data/` is off limits to this job):
  `{"idea": "qb_statline.qb_rush.K_SCR_DB", "season": 2026, "z": -2.11, "rule": "season-guard-r3-2026-12-25"}`.
- `qb_quality.PPT_EFFECT` 0.63 -> 1.0: display only (`players[].qb.pts_effect`, stripped from the public board).
  It passes the sound bar with no gain (z -0.62); the least-squares re-estimate is 0.633, today's. Weak; the owner
  may leave it out.

**What a switch-on needs.** For the four `qb_proj` values: they move the stored QB row field `qb_own` (a Base QB
input) on almost every QB row (5,755 of 5,819 in 2020-26, 6,647 of 6,726 in 2012-20), so `own_model.FIELDS_VERSION`
bump, `data/training` repack (the 2020-25 packs and `.cache/longhist` re-made, as `walk.py` does) and a Base QB refit.
QB is not a Blend position: no blend-train rebuild. Live readers move at once: matrix's own QB value, `model.qb_ros`
and the QB-vs-defense card's rates (`def_absences._qb_rates`). `K_SCR_DB` and `PPT_EFFECT` need nothing but the
switch (and the guard entry for `K_SCR_DB`). No seeded fit anywhere: one run, the three-seed rule does not apply.

## Detail by module

### qb_proj (served QB number)
Origins: `K_ATT`, `DEF_EXP`, `TD_IMPLIED_EXP`, `QB_GAMES` were **tuned on 2025 only** (`qb_proj_eval.GRID`, two or
three points, raw MAE; `TD_IMPLIED_EXP` and `QB_GAMES` at the top of their grids). `K_GAMES`, `K_DEF`, `PRIOR_DB`,
`SEASON_WEIGHT`, `CAL_SEASONS` were **chosen** (no grid in `qb_proj_eval` or the reports).

| constant | grid | nested pick 2027 | pooled optimum [interval] | plateau centre |
|---|---|---|---|---|
| `K_GAMES` | 1-30, 11 points | 3 | 3 [1, 3.5] | 2.5 |
| `CAL_SEASONS` | 1-12, 9 points | 8 | 8 [2, 8] | 8 |
| `K_DEF` | 50-1,000,000, 12 points | 12800 | 12800 [50, 1e6] | 1000 |
| `SEASON_WEIGHT` d | 0-8, 16 points | 3 | 3 [0.125, 3] | 1.0 |
| `QB_GAMES` | 4-48, 11 points | 16 | 16 [8, 48] | 21 |
| `K_ATT` | 12.5-1500, 12 points | 75 | 75 [12.5, 300] | 62.5 |
| `DEF_EXP` | -0.25-1.5, 13 points | 0.0 | 0.0 [-0.25, 1.25] | 0.19 |
| `TD_IMPLIED_EXP` | 0-2.5, 11 points | 2.0 | 2.0 [0.5, 2.5] | 1.63 |
| `PRIOR_DB` | 1-1,000,000, 15 points | 1600 | 1600 [1, 3200] | 175 |

Cells of each nested arm: new starters n 654 (worst readings under `K_ATT`, `QB_GAMES`, `TD_IMPLIED_EXP` at z -2.0,
`CAL_SEASONS` -1.8); QB-change weeks n 121, thin. `K_GAMES` alone is the one clean pass (2021-26 z +1.68).
`CAL_SEASONS` 8 equals "every season the Universe holds" (8, 10 and 12 score the same). `K_DEF` is not identified
(interval the whole grid).

### qb_rush (read by nothing served)
All six **chosen** ("settings fixed in advance, no tuning", `qb_rush_eval.py`; `reports/qb_rushing.md`). Scored on
the module's own rushing-points error, 6,015 starter team-weeks 2013-26. `K_SCR_DB` 150 -> 12: 2-SE path, +0.83%
(z +8.3), interval [3, 25], plateau 4.5; 2026 z -2.11 (one season: adopts with a guard). `K_RUN_GAMES` (pick 0.25),
`K_YPC` (2.5), `K_GL_SHARE` (2), `K_TEAM_GL` (96), `K_40` (2.5): the nested arm fails pooled z or has two seasons
below -2. qb_rush's copies of `QB_GAMES`, `SEASON_WEIGHT`, `CAL_SEASONS`, `PRIOR_DB` reach nothing served, so the
registered `rush_copy_follows` equals the primary exactly (not run as a separate arm). No new-starter or QB-change
cells for qb_rush.

### qb_avail (the QB's chance of playing, Brier)
All three **chosen** (`BLOWOUT` a round 10-point spread). Brier on 7,038 team-weeks (did the expected starter start,
Brier 0.0709) and 6,999 (did a backup take a snap, 0.1604), 2013-26. They reach `qb_ps`, `qb_av` (challenger only)
and `p_play`, **not** `qb_start` (that is `qb_context`'s) and no Base QB feature: the served QB number is identical
under every value. `K_CELL` 10 (pick 5, interval [2.5, 20], plateau 7.5): Brier z -0.98 but targeted z -1.11.
`K_STATUS` 20 (pick 2.5, [0, 40], plateau 5): z -1.31 (2021-26 alone z +1.4). `BLOWOUT` 10 (pick 7, [5.5, 8.5],
plateau 6): z +0.63 but 2023 z -2.6 and 2026 z -2.3, two seasons block.

### qb_quality (receivers, through Base and the downgrade layer)
Origins: `SEASON_DECAY` **three points on 2021-25** (0.3 beat 0.6 and 0.9; nothing below tried); `OPP_SHRINK`,
`MIN_DB` **chosen**; `PPT_EFFECT` and `TEAM_TGT_SLOPE` **estimated once in sample, 2020-26** (`reports/qb_quality.md`).
`SEASON_DECAY`, `OPP_SHRINK`, `MIN_DB` were scored on own_model Base MAE of RB, WR and TE rows (23,298 rows, 2021-26,
miss 4.478) with the QB-downgrade layer applied: all stand (picks 0.3, 400 = today's; `MIN_DB` 4 fails, z -1.71).
These three move Blend fields (`qb_good`, `qb_good_delta`, `qbq_x_tsh`, `qbq_x_xtgt`, the interactions); since all
stand, **no FIELDS_VERSION bump or blend-train rebuild is asked for**. `PPT_EFFECT` (display) and `TEAM_TGT_SLOPE`
(stored `qb_vol_pts`, `qb_up_pts`, challengers only) were scored on their own outcomes (17,591 receiver-games;
2,982 team-games). Caution from task 2: today's code reproduces stored `qb_good` on 2026 rows but only 3,042 of
38,170 rows of the 2020-25 packs (correlation 0.992), so every arm was re-made by today's code; the cause is not traced.

## Tests and checks
- Off: `qb_own` re-made through `walk.Remaker` is identical to before the reader edits on all 12,545 QB rows (and the
  200-row sample). On (in a test process only): identical to the harness's 2027-value files (max difference 0.0).
  `scripts/dev/qbstat/wirecheck.py`.
- `tests/test_derived_qbstat.py` (numpy hidden; in `OFFLINE_TESTS`): ON is False; off returns the very object and each
  reader is byte-identical to today's path; each value on alone moves its reader; names exist. Breaking a reader
  (qb_rush, qb_quality) fails it.

## NOT-DONE and NOT-DERIVABLE
- NOT-DONE: the per-cell optimum and 2-SE interaction test (cells report only the nested arm's change); the joint
  with `SEASON_WEIGHT` at its plateau centre 1.0; `rush_copy_follows` as a separate run; the cause of the qb_quality
  pack drift. None is NOT-DERIVABLE.
- Constants-status counts (section 2 total line) were not re-counted here: the chief of staff updates them.

## PM review and fresh checker (28 Dec 2026)
- PM review: registry order checked (24 primaries, each registered before its first result); the joint primary's
  recorded `protocol.verdict` is adopt on the sound path, no guard, no season blocked; the switch is `ON = False`
  with `state() == ""`; the five QB suites pass with numpy hidden (71 tests). One wording fix in the table
  (`K_SCR_DB`: the rushing error is 0.83% smaller, not "-0.83%").
- Fresh checker: no gaps. It re-ran the joint scorer from committed inputs (every headline number matched), the gate
  with numpy hidden (4,474 tests OK) and the don't-touch diff (empty).
- Steps that ran on Opus because Fable was limited: none.
- Switch states: `derived_qbstat.ON` False (new; absent on main; a switch-on is the owner's word, 24 Dec 2026
  "Re-score, then ask me (Recommended)"); `derived_calib` untouched, as on main (27 Dec 2026, "QB shrink 1 -> 1000").
