# scripts/dev/qbstat: QB stat-line constants derived (job 4b)

Research only. Reads `.cache`; writes only under `QBSTAT_OUT` (default `.cache/qbstat`) and, through
`protocol.Registry`, `reports/registry/qb_statline_20261228.jsonl`. No build reads anything here. numpy, offline.
A constant is changed by setting the module attribute in the harness process (`walk.apply` / `walk.restore`);
no `scripts/qb_*.py` file is edited.

## walk.py (importable; tasks 2 and 3 reuse it)
| function | what it does |
|---|---|
| `apply(over)`, `restore(saved)` | set / put back module attributes: `{"qb_proj.K_ATT": 150}`; `SEASON_WEIGHT` d means (1, d, d*d) |
| `tag(over)`, `own_path(window, over)` | the cache file of an override: `own_<six|wide>_<tag>.json`, `{season|week|gsis|team: qb_own}` |
| `Remaker(window)` | one `matrix.Universe` (`build_rows.Builder`): `six` = 2020-26 on `.cache`, `wide` = 2012-20 on `.cache/seasonwt/work_F2012`; `classify()` finds the route that reproduces each stored `qb_own` (all 12,545 rows: `qb_proj.qb_value`); `make(over)` re-makes it |
| `remake(overs, window)` | (i) writes every override not on disk. One process per window (the Builder repoints module globals) |
| `load_own(over)` | both windows' maps |
| `Frame()` | the wide window's QB rows (today's 2020-26 first, then 2012-20) as a QB-only `calibrate.Data`; `arm_rows(own)`; `served(rows)` (ii) = `own_model_eval.walk_window` Base QB, rolling origin; `predict_only(rows)` (fit on today's rows) |
| `score(F, a, b)` | (iii) per-season and pooled paired MAE (SE by team-game, `protocol.pooled`), targeted rows (number moves 0.05+), close-pair pick-right with a season-week bootstrap, cells, the 2021-26-only view |
| `nested(F, grid, preds, today)` | (iv) per-season picks, the nested prediction, the 2027 pick, pooled optimum + team-game bootstrap interval, plateau centre |
| `verdict(sc, sound)` | (v) `protocol.verdict` sound path + `season_check` (pre-2021 pooled only) + the pick-right bar |
| `control()` | today's constants through `remake` reproduce the stored `qb_own` and score exactly 0 |

To add a field another module's constant reaches (task 2: `qb_start`, `qb_av`): extend `Remaker._project` /
`make` to return it and `Frame.arm_rows` to set it; `served`, `score`, `nested`, `verdict` are unchanged.
A scorer that is not the served QB number passes a Frame look-alike (`rush.frame()`: `D0` with `rows, n, season,
week, actual, cluster`; `seasons`; `scored`).

## grid.py, rush.py, report.py
- `grid.py register | remake <window> [CONST] | score [CONST] | round2 CONST v...`: qb_proj's nine on the served number.
- `rush.py register | make <window> | score`: qb_rush's six on the module's own rushing error (nothing served reads qb_rush).
- `report.py`: merges `res_*.json` into `reports/research_qb_statline.json` key `t1` and prints the table.

Timing (4 shared CPUs): Universe 10-30 s, one remake 8 s (six) / 16 s (wide), one served walk about 8 s.

## joint.py, wirecheck.py (task 3)
- `joint.py register | remake <window> | score`: the registered joint primary (`qb_statline` / `joint_nested_served`):
  the four DERIVED-OFF `qb_proj` constants at their nested picks season by season, together; diagnostics
  `joint_minus_<part>` and `joint_fixed`. Result `QBSTAT_OUT/res_joint.json`, merged into the report json key `t3`.
- `wirecheck.py six|wide`: `scripts/derived_qbstat.py` off re-makes `qb_own` identically; on equals the harness's
  2027-value files.
