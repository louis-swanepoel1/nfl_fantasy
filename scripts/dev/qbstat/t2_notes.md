# qb-statline task 2 notes (qb_avail's three, qb_quality's five)

Full numbers: `reports/research_qb_statline.json` key `t2`; every run in `reports/registry/qb_statline_20261228.jsonl`.
Files: `t2.py` (grids, specs, register, round2, report), `avail.py` (part A), `quality.py` + `quality2.py` (part B).

**Outcome: nothing for task 3's switch that changes a number.** Seven of eight stand; the eighth moves no projection.

| constant | today | nested pick 2027; pooled optimum interval; plateau | change, + better | verdict |
|---|---|---|---|---|
| `qb_avail.K_CELL` | 10 | 5; [2.5, 20]; 7.5 | Brier -0.08% (z -0.98), targeted z -1.11 | MEASURED-STANDS |
| `qb_avail.K_STATUS` | 20 | 2.5; [0, 40]; 5 | Brier -0.15% (z -1.31) | MEASURED-STANDS |
| `qb_avail.BLOWOUT` | 10 | 7; [5.5, 8.5]; 6 | Brier +0.12% (z +0.63); 2023 z -2.6 and 2026 z -2.3 | MEASURED-STANDS (two seasons block) |
| `qb_quality.SEASON_DECAY` | 0.3 | 0.3; [0, 1]; 0.3 | Base miss -0.0004 pts (z -1.74); pick-right 0.00pp | MEASURED-STANDS (pick is today's) |
| `qb_quality.OPP_SHRINK` | 400 | 400; [50, 12800]; 300 | Base miss -0.0002 (z -1.24); pick-right +0.00pp (z +0.6) | MEASURED-STANDS (pick is today's) |
| `qb_quality.MIN_DB` | 5 | 4; [1, 25]; 5 | Base miss -0.0003 (z -1.71); pick-right +0.01pp (z +0.9) | MEASURED-STANDS |
| `qb_quality.PPT_EFFECT` | 0.63 | 1.0; [0.7, 1.25]; 0.9 | own outcome -0.02% (z -0.62) | DERIVED-OFF on the bar only, no gain; moves no projection |
| `qb_quality.TEAM_TGT_SLOPE` | 14 | 15.5; [8, 26]; 15.5 | own outcome -0.07% (z -1.06) | MEASURED-STANDS |

Base miss today: 4.478 points a row (RB/WR/TE, 23,298 scored rows, 2021-26). Brier today: 0.0709 (starter starts,
7,038 team-weeks, 2013-26), 0.1604 (backup takes a snap, 6,999). Every pick is interior to its grid (11-13 points).

**Reader map.**
- **qb_avail (all three)** -> `start_prob` -> `qb_ps`, `qb_av` (challenger group `qb_avail` only) and `qb_pfield`, which
  becomes the QB row's `p_play` / `p_play_roles` (his chance of playing on the page). **Not `qb_start`**: that is
  `qb_context`'s expected starter (`matrix.qb_factors`). No Base QB feature reads qb_avail (`FEATURES['QB']` = `qb_own`,
  `qb_start`): the served QB number is identical under every value (MAE and pick-right change exactly 0). The brief's
  "served check through qb_start / qb_av" is therefore empty; what a changed value would move is the QB's chance.
- **SEASON_DECAY, OPP_SHRINK, MIN_DB** -> `QBQuality.index` -> stored `qb_good`, `qb_good_delta`, `qb_up`,
  `qb_good_pts`, `qb_vol_pts`, `qb_up_pts`; Base at **RB only** (`qb_good`, `qb_good_delta`, `qb_up`, `om_qbdown`);
  the QB-downgrade layer (`qb_upgrade_adj`, down side on at RB, WR, TE, threshold 0.08); **Blend fields** `qb_good`,
  `qbq_x_tsh`, `qbq_x_xtgt`, `qbd_x`, `rqbdc_x`, `rqbdt_x`, the QB-lean columns. `SEASON_DECAY` is the constructor's
  default (`decay=SEASON_DECAY`, bound at import): setting the module attribute does nothing; a reader must pass
  `decay=` (or set `qq.decay`) and clear the object cache. `OPP_SHRINK` and `MIN_DB` are read at call time.
- **TEAM_TGT_SLOPE** -> stored `qb_vol_pts`, `qb_up_pts` (challenger groups `qb_quality`, `qb_up` only) and
  `pts_effect` (display). No Base feature, layer or Blend field. Moves no projection.
- **PPT_EFFECT** -> `pts_effect` -> `players[].qb.pts_effect`, removed by `display.STRIP_QB`. Moves nothing served or shown.

**Blend flags.** Only the three index constants touch Blend fields (a change would need a `FIELDS_VERSION` bump and a
blend-train rebuild, the owner approves). All three stand, so nothing is flagged for a rebuild.

**For task 3.**
- Nothing from this task enters the joint arm: no qb_avail or qb_quality constant both passes and reaches the served
  QB number. The joint primary is task 1's passing qb_proj constants only.
- `PPT_EFFECT` 1.0 passes the sound bar with a nested loss (z -0.62): the same caution as task 1's `CAL_SEASONS`. Its
  least-squares re-estimate on 2021-26 is 0.633, today's value. A reader would change nothing a build serves; I would
  not wire one.
- `BLOWOUT`: the pooled curve favours 5.5-7 (7.0: z +2.1 as a fixed value) but the nested arm loses 2023 and 2026
  clearly, and 2021-26 alone is z -1.8. The gain is in 2013-20. Stands.
- `K_STATUS`: 2021-26 alone favours a smaller value (z +1.4) and 2013-20 a larger one; pooled it fails. Stands.

**Found on the way (not in scope, for the chief of staff).** Today's qb_quality code reproduces the stored `qb_good` /
`qb_good_delta` on every 2026 row (3,971 of 3,971) but on only 3,042 of 38,170 rows of the 2020-25 packs (correlation
0.992, mean absolute difference 0.009): the packs' values predate today's code or data; cause not traced. Re-making
them changes Base by +0.0005 points (z +1.6; WR z +2.1), pick-right -0.01pp (z -1.0): `pack_drift` in the report.
Because of it the index constants were scored with every arm re-made by today's code (registered `spec_amendment`,
before any Base score); the control still scores exactly 0. Acceptance "reproduce stored qb_good on a 200-row sample"
fails for the packs (30 of 200). qb_ps control: wide 200 of 200, six 189 of 200 (max difference 0.0018).

**Where today's values came from.** `K_CELL`, `K_STATUS`, `BLOWOUT`, `OPP_SHRINK`, `MIN_DB`: chosen. `SEASON_DECAY`:
three points on 2021-25 (0.3, 0.6, 0.9), nothing below 0.3 tried. `PPT_EFFECT`, `TEAM_TGT_SLOPE`: each estimated once,
in sample, 2020-26 (the lower of two estimates taken for `PPT_EFFECT`).

**Switches.** As on this branch: RB/WR/TE median fit, ridge 1.0; layer on, its params not refitted; QB mean shift,
ridge 1000. No seeded fit: one run, the three-seed rule does not apply.

**Not done.** The per-cell optimum / 2-SE interaction test (cells carry the nested arm's gain only); the cause of the
pack drift; 2013-20 for qb_quality (owner, 26 Dec: wide window QB, K, DEF only); the Blend (not rebuilt, by the brief).
