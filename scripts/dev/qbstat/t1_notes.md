# qb-statline task 1 notes (qb_proj's nine, qb_rush's six)

Full numbers: `reports/research_qb_statline.json` key `t1`; every run in `reports/registry/qb_statline_20261228.jsonl`.

**Control.** Today's constants through `remake()` reproduce the stored `qb_own` on all 12,545 QB rows (max
difference 0.0; the 200-row sample too) and score exactly 0. Served walk: 6,756 graded QB rows, 2013-26.

**Seasons.** 2021-26 each count in the season check; 2013-20 pooled only. Nothing left out: the 2012-20 inputs
exist (`.cache/seasonwt/work_F2012`, `.cache/longhist/rows_*.json.gz`); 2012 is history only.

**Switches as on this branch.** QB `FIT_MODE` mean_shift, `CALIB_MODE` interp, derived_calib QB ridge 1000
(`DERIVED_R4` on), `DERIVED_QB` off. No seeded fit anywhere here: one run, the three-seed rule does not apply.

**Passed (DERIVED-OFF; nothing switched on).** Sizes are hundredths of a percent of the miss.
- `qb_proj.K_GAMES` 6 -> 3: nested +0.0019 points (+0.02%, z +1.15), 2021-26 only z +1.68, no season below -2.
  The one clean pass: interior optimum, interval [1, 3.5].
- `qb_proj.CAL_SEASONS` 3 -> 8 (= every season the Universe holds; 8, 10 and 12 score the same): fixed value
  +0.0037 (z +1.58) but the nested arm is -0.0009 (z -0.47). Passes only because the sound bar is z >= -1.
- `qb_proj.K_DEF` 400 -> 12800: nested -0.0027 (z -0.93), interval the whole grid. A pass on the bar, no gain.
- `qb_proj.SEASON_WEIGHT` d 0.5 -> 3: nested +0.0016 (z +0.24), interval [0.125, 3]. d above 1 weights an older
  season more than this one; the plateau centre is 1.0 (equal weight). Not identified: put it to the owner as such.
- `qb_rush.K_SCR_DB` 150 -> 12 (component only, +0.83% of rushing error, z +8.3, 2026 z -2.1 so a guard would be
  proposed): changes no served number.

**Stands (MEASURED-STANDS), with the curve as evidence.** `QB_GAMES` (the nested pick is 16, today's),
`K_ATT` (pick 75, nested z -1.56), `DEF_EXP` (pick 0.0, z -1.17), `TD_IMPLIED_EXP` (pick 2.0, z -2.02),
`PRIOR_DB` (pick 1600, z -1.21); qb_rush's `K_RUN_GAMES`, `K_YPC`, `K_GL_SHARE`, `K_TEAM_GL`, `K_40` (nested
arm fails pooled z or two seasons below -2). In each the value picked on earlier seasons did not hold in the next.

**Not done.** Every constant has a recorded primary. Not run: the per-cell optimum / interaction test (above); `rush_copy_follows` (identical to the primary, below) and the
joint primary `joint_nested_served` (task 3's, once tasks 2's values exist).

**For task 3 (the reader).**
- qb_rush is read by nothing served (no module a build runs imports it; `qb_proj` carries its own rushing). Its six
  constants and its copies of `QB_GAMES`, `SEASON_WEIGHT`, `CAL_SEASONS`, `PRIOR_DB` reach no page number, so
  `rush_copy_follows` equals the primary exactly. A reader for `qb_rush.K_SCR_DB` would change nothing served.
- `qb_proj.K_GAMES` is live: designed runs, rushing TDs, 40+ runs, fumbles lost and 2-point plays a game.
- Constants are read at call time from module globals, but `QBProjector` caches `_prior`, `_vol`, `_cal`,
  `_calproj`: a reader must apply before the projector is built (`qb_proj.projector_for`), or rebuild it.
- `qb_own` only moves here; `qb_start` and `qb_av` are untouched by qb_proj's constants (`qb_av` is not a Base
  QB feature). `qb_own` is stored in rows and packs: a switched-on value needs the QB rows re-made (the 2020-25
  packs and `.cache/longhist`) before Base is refitted, as this harness does. QB is not served by the Blend.
- Cells (the nested arm's gain in each, in the report): new starters n 654, top 12 n 2,628; QB-change weeks n 121
  are thin (borrow the pooled value). A per-cell optimum and the 2-SE interaction test (protocol 2) were NOT run:
  one pooled value per constant is assumed, not shown. Worst cell readings: new starters under `K_ATT` (z -2.0),
  `QB_GAMES` (z -2.0), `TD_IMPLIED_EXP` (z -2.0), `CAL_SEASONS` (z -1.8). qb_rush cells: week bands and top 12 only.
- Per-season z of the qb_rush nested arms is large and of mixed sign (tiny paired differences, no refit; the
  2013-20 seasons picked values the 2021-26 seasons reject). Treat those as component curves, not adoptions.

**Where today's values came from.** `K_ATT`, `DEF_EXP`, `TD_IMPLIED_EXP`, `QB_GAMES`: tuned on 2025 only, three
(or two) grid points, raw MAE (`scripts/qb_proj_eval.py` GRID). `K_GAMES`, `K_DEF`, `PRIOR_DB`, `SEASON_WEIGHT`,
`CAL_SEASONS` and all six of qb_rush's: chosen ("settings fixed in advance, no tuning", `qb_rush_eval.py`).
