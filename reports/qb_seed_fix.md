# QB starter odds no longer depend on Python's hash seed (7 Dec 2026)

BACKLOG §3, "Found 7 Dec 2026 (row 2 builder)". `qb_ps`, `qb_av` and some QB `qb_pfield` values changed
between runs from 2020 Week 6 on, following `PYTHONHASHSEED` (`reports/research_noninjury_reasons.md`).

## Cause

`scripts/qb_avail.py` learns its starter-certainty tables from every earlier team-game, and for each it
asks who started: `max(qbs, key=(dropbacks, plays))` in `Avail.cases`. Three team-games since 2020 tie on
both numbers:

| Game | QBs (dropbacks, plays) | Started |
|---|---|---|
| 2020 W5 SF | Garoppolo (20, 20), Beathard (20, 20) | Garoppolo (benched at half time) |
| 2021 W5 SEA | Wilson (19, 20), Smith (19, 20) | Wilson (hurt in the game) |
| 2024 W5 LV | Minshew (21, 21), O'Connell (21, 21) | Minshew (benched) |

`max` keeps the first of equals, and the `qbs` dict was built by iterating `set(qb) | set(run)` in
`games_from_qbproj`; a set of strings iterates in hash order, which changes with the seed. So the
"started" flag of these three games, and every table fitted after them (each QB's `p_start_if_on` = `qb_ps`,
`p_field` = `qb_pfield` and the QB's `p_play`, and `qb_av`), followed the seed.

`qb_context.game_starter` (the expected starter, `qb_context`) was not affected: its games come from the
play-by-play JSON in play order, and its `max` on dropbacks picks the first QB to drop back, which is the
starter in all three games. No other seed dependence was found: after the fix, seeds 0–7 match exactly.

## Fix (general, no player code)

- `Avail.game_starter(s, w, team, qbs)` (`scripts/qb_avail.py`): most dropbacks, then most plays, then the
  QB who dropped back first (`qb_context.game_starter`, play-by-play order), then the lower gsis id. Used by
  `Avail.cases`.
- `games_from_qbproj` iterates its keys and QBs in sorted order, so no dict it builds follows set order.
- The gate (`scripts/dev/gate.py`): tests run with `PYTHONPYCACHEPREFIX` set to an empty temp folder (with
  `PYTHONDONTWRITEBYTECODE=1`, as before), so no `__pycache__` `.pyc` in the tree is ever read. A `.pyc`
  passes Python's mtime-and-size check after a same-length edit in the same second, and the gate then ran
  the old code. `PYTHONDONTWRITEBYTECODE` alone stops writes, not reads.

## Determinism

`matrix.week_rows` rebuilt from the cache (clock fixed), every field of every row compared:

| Check | Result |
|---|---|
| 2021 W6 and 2026 W12, before the fix, seeds 1–7 vs 0 | 0–41 QB rows differ per week by seed (e.g. seed 3: 41 and 36; qb_ps, qb_av, and qb_pfield/p_play on up to 9) |
| Same weeks after the fix, seeds 0–7 | identical (0 rows differ) |
| Every week 2020 W1 – 2026 W14 (121 weeks, 56,270 rows), seeds 0, 3, 5 after the fix | byte-identical output |

## Effect vs the old behaviour under seed 0 (2020 W1 – 2026 W12)

Only QB rows move; no RB, WR, TE, K or DEF row changes in any field (own_model inputs, `vol`, `qb_good*`,
`p_play_roles` included).

| Field (QB rows) | Rows moved (of 5,819) | Mean abs. change | Max |
|---|---|---|---|
| `qb_ps` | 3,448 | 0.0092 | 0.170 |
| `qb_av` | 3,448 | 0.13 pts | 3.67 |
| `qb_pfield`, `p_play`, `p_play_roles` | 746 | 0.0014 | 0.010 |

- **Points test:** 0 at every position. `qb_ps` and `qb_av` are challenger factors only
  (`matrix.CHALLENGER_GROUPS["qb_avail"]`), no own_model or champion input moves, and own_model is graded on
  the healthy value. A rolling-origin walk was not needed.
- **Served QB chance** (`p_play`) on the 746 moved rows with an outcome: Brier 0.21875 → 0.21840 (better, tiny).
- (2026 W13–14 also differed between the two runs in lines, weather and dependent fields at every position:
  live schedule data, not this change; excluded.)

## Training rows (`data/training`)

`rows_YYYY.json.gz` carry `qb_ps`, `qb_av`, `qb_pfield` and `p_play`. Against the fixed rebuild:

| File | QB rows differing | Weeks |
|---|---|---|
| `rows_2020` – `rows_2023` | 0 (already packed with the fixed answer) | – |
| `rows_2024` | qb_ps 286, qb_av 287, qb_pfield / p_play 19 | W6–18 (after the LV tie) |
| `rows_2025` | qb_ps 267, qb_av 283, qb_pfield / p_play 13 | W2–18 |

Not repacked: no routine tool does a field-set repack (the existing ones are one-off delta repacks of
research rebuilds). These fields are challenger-only (`qb_ps`, `qb_av`) or the QB's served chance, so the
champion fits are unaffected. 2026 rows are rebuilt by the build (`matrix.cached_rows`, 6-hour cache).
To carry it: set those four fields on the 2024–25 QB rows to the fixed rebuild's values.

## Tests

- `tests/test_qb_rush.py` `StarterTie`: a dropbacks-and-plays tie goes to the QB who dropped back first in
  either input order; with no play order, to the lower id; `games_from_qbproj` dicts are in sorted order
  (eight QBs, reversed input). Reverting `game_starter` to the old `max` fails 2 tests; reverting the
  sorted iteration fails at every seed tried (0–5).
- `tests/test_dev_tools.py` `Gate.test_a_stale_pyc_is_never_read`: a same-length edit with the old mtime
  leaves a `.pyc` a plain run reads (asserted), and `gate.run_tests` still runs the new code. The old
  `gate.py` fails it.
- Gate: `python scripts/dev/gate.py --no-numpy` (with `__pycache__` cleared), all suites pass.
