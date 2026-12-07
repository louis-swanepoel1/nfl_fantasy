# Review: reason split, own chance only (branch `claude/gap-r2`)

Independent review of `reports/research_noninjury_reasons.md` §5 (commits fffd5d6..3967e25), 7 Dec 2026.
Scratch: `scripts/dev/nireview/` (`rebuild_two_weeks.py`, `training_diff.py`, `mutate.sh`).

**Verdict: ready after fixes.** The served code is right: every live reader that turns a listing into
"out for roles" is on the pooled cell, the zero-diff holds on the weeks re-run, and the training repack
moves `p_play` alone. The fixes are tests (six role reads can be broken without a test failing) and two
offline research readers left on `p_play`.

## 1. Readers of `p_play`

| Reader | Reads | Kind | Verdict |
|---|---|---|---|
| `matrix.rows_out_now` (rule 3), matrix.py:650 | `pplay.p_roles` | roles | pooled, correct |
| `own_model._p_roles`, own_model.py:936–937 (QB starter), 944 (carry den), 945 (target den), 946 (best carry), 949 (best target), 955 (own share den), 973 (conditional out set), 1012 (mate-out flag) | `p_play_roles` | roles | pooled, correct (9 reads) |
| `matrix.week_rows`, matrix.py:804 (off-report absence) and 851 (QB `qb_avail` chance) | sets both fields | both | correct |
| `matrix.hurt_this_week`, matrix.py:572 | sets `p_play` only, after `own_model.add_fields` (902 before 907) | own | correct, as before |
| `model.out_now_from_statuses`, `vacated`/`vacated_who`, `spikes` key-mate-out (`d.out_now`), `qb_context`, `qb_changes`, `fsg/*` (the blend's store reads statuses itself; no store column uses `p_play`) | statuses | roles | unaffected |
| `matrix` values (1407), `model.py` (1048–1097, 1415–1438, 2235–2851), `suggestions`, `waivers` (404, 780–880, 2189, 2442–2446), `trades` (626, 860), `league_sim`, `sim`, `stakes`, `future`, `coming`, `wrap`, `ledger`, `grade_ledger`, `blend_live` (711, 738), `bid_value`, `stats`, `own_week`, `league_backtest`, `sim_fit` | `p_play` | own | correct |
| `with_without.doubts` (41, 63) | `p_play` | own (the teammate's chance shown on the what-if line, and the in-doubt test 0 < p < 1) | correct |
| `own_model_study.rule3_deltas`, own_model_study.py:276 | `p_play < 0.5` | **roles** | **defect (offline)** |
| `def_newqb_eval.expected_starters`, def_newqb_eval.py:73 | highest `p_play` among `qb_start` rows | roles (starter choice) | defect in form only: QB `p_play` is unchanged (0 QB rows move) |
| `research_models2.RAW_QB` (113), `qb_rush_eval` (438) | `p_play`, `qb_pfield` | research inputs / own-chance Brier | not served |

## 2. Defects

1. **Six role reads are untested** (CLAUDE.md: deliberately breaking a rule must fail a test). Breaking
   one read at a time back to `p_play` and running `test_matrix`, `test_own_model`, `test_switch_inputs`,
   `test_hurt_this_week`:

   | Mutation | Result |
   |---|---|
   | own_model.py:936–937 (QB starter) | passes: **not caught** |
   | own_model.py:944 (`car_den`) | passes: **not caught** |
   | own_model.py:946 (`best_c`) | passes: **not caught** |
   | own_model.py:949 (`best_t`) | passes: **not caught** |
   | own_model.py:955 (`pp`, his own share's denominator) | passes: **not caught** |
   | matrix.py:851 (QB `p_play_roles` capped by the split `p_play`) | passes: **not caught** |
   | own_model.py:945, 973, 1012; matrix.py:650; `p_roles` reading the reason; `SPLIT` off | caught |
   | control (no mutation) | passes |

   The report's "5 of 5 mutations caught" broke the whole of own_model at once. `ReasonSplit.test_own_model_reads_the_roles_field`
   uses the `TeammateAbsence` fixture (WR, WR, TE, no RB, no QB) and compares only the TE's fields.
   Fix: give the fixture an RB pair and two `qb_start` QB rows, set the split field on one of each, and
   compare every row's `om_*` fields (not only the TE's). For 851, a source or unit check that the
   capped QB branch reads `row["p_play_roles"]`.
2. **`own_model_study.py:276` reads `p_play` for "teammate expected out".** It regenerates
   `.cache/own_model_rule3.json` (used by `own_model_exp.fam_rule3` and `own_model_exp2.rule3_override`)
   from the training rows, which now carry the split. Case: a no-status injured DNP WR1 reads 0.32
   (split) against 0.70 (pooled); on a rerun he counts as gone there but not in live rule 3. Fix:
   `float(r.get("p_play_roles", r["p_play"]))`. `def_newqb_eval.py:73` the same, for form.
3. **Minor, live:** `merge_live_report` keeps the nflverse line's practice when Sleeper raises the
   status, and `reasons` still comes from the nflverse line, so a raised status reads that line's reason
   cell. Effect is small (Questionable/DNP: 0.447 or 0.469 against 0.450 pooled) but the reason is
   stale when Sleeper's news is new. Optional: drop the reason when the status came from Sleeper.
4. **Minor, live, mid-week:** an injured DNP with no status before the final report (not cleared by
   `midweek_lines`) now reads the final-report injury cell, 0.32, not the pooled 0.70. Sleeper listed 32
   of 32 such players in the one sampled week (`reports/research_midweek_practice.md`), so this is rare,
   but the cell is fitted on Friday lines. Worth a sentence in the report.
5. **Nits:** comments still say `p_play < 0.5` at model.py:270 and own_model.py:969. Serving reads a
   reason only with a practice line (matrix.py:795); the fit also splits status-only lines
   (`status|none|inj`), which are never read. Harmless (the pooled cell is served).

## 3. Live path

- A Sleeper-only listing (no nflverse line, or no practice) gets no reason: the pooled cell. Correct.
- `with_without`'s `force` sets practice None: pooled. Correct.
- Fast build and `league_boards` use the same `week_rows` and shared `Ctx`; nothing new is cached, and
  `_p_roles` falls back to `p_play` for older cached rows (equal there). No problem found.
- Ledger: records `p_play` (the served chance, correct). It does not record the reason class; optional,
  only if the split is to be graded by class later.
- Nothing passes `reasons` to `rows_out_now` (matrix.py:761 and the tests use the 4-argument form).

## 4. What was re-run

- **Rows rebuilt both ways**, `PYTHONHASHSEED=0`, `matrix.week_rows` + `own_model.add_fields`, SPLIT off
  against on: 2025 W9 (477 rows), only `p_play` differs (56 rows); 2026 W12 (586 rows), only `p_play`
  differs (71). `p_play_roles` equals base `p_play` on every QB/RB/WR/TE row; K and DEF have no
  `p_play_roles` (not read for roles).
- **Training rows** against `origin/main`'s `data/training` (2021–25): only `p_play` differs (1,027 / 977
  / 838 / 773 / 992 = 4,607 rows, as claimed); `p_play_roles` is present on exactly those rows and equals
  main's `p_play` on every row (fallback included).
- **Brier protocol** (read, not re-run): `Universe.pplay(s)` fits on seasons before `s` (rolling origin);
  paired on identical rows, clustered by team-game; the form (K = 20, own chance only, pass rule) is in
  ce3e1c7, committed before the results in 3967e25. The "own chance only" form was chosen after the
  roles version failed (5deccc0); the pass rule was still registered before its results. The JSON matches
  the report: Brier z 6.6, log loss z 7.0, every season better (2024 z 0.9), points 0 at every position.
- **Gate:** `python3 scripts/dev/gate.py --no-numpy` after clearing `__pycache__`: 2,412 tests OK (65
  skipped).
- **No player-specific code** in the diff.

## Review fixes (7 Dec 2026)

1. **Role reads tested.** `tests/test_matrix.py` `ReasonSplit.test_every_role_read_takes_the_roles_field`: a
   full team (WR pair, TE, RB pair, two `qb_start` QBs; WR1, RB1 and QB1 at own 0.3 / roles 0.6, QB2 0.45)
   gives every row's `om_*` fields exactly as at the pooled 0.6; at 0.3 for roles too, QB2 starts and RB2
   and WR2 lead (the field matters). `test_capped_qb_chance_caps_the_roles_field`: the capped QB branch
   (now matrix.py:856) sets `p_play_roles` from `row["p_play_roles"]`.
2. **Offline readers.** `own_model_study.rule3_deltas` reads `float(r.get("p_play_roles", r["p_play"])) < 0.5`;
   `def_newqb_eval.expected_starters` reads `p_play_roles`, else `p_play` (its `or 1.0` kept: no output
   moves, QB `p_play` is unchanged). Both need numpy and the network, so the test is a source check
   (`test_offline_readers_of_roles_read_the_roles_field`). `.cache/own_model_rule3.json` was not regenerated.
3. **Stale reason.** `matrix.merge_live_report(report, sleeper_players, id_map, reasons=None)` drops the
   nflverse line's reason when Sleeper raises the status, so the pooled cell is read; `week_rows` passes
   its `reasons`. Test: `test_a_status_raised_by_sleeper_drops_the_stale_reason`.
4. **Mid-week injured DNP** noted in `reports/research_noninjury_reasons.md` §5 Decision (0.32 Friday-fitted
   cell; 32 of 32 listed by Sleeper in the sampled week). `reports/research_midweek_practice.md` still says
   that line reads 0.70 (left as written there).
5. **Nits:** model.py:270, own_model.py:969 (and research_later_weeks.py:126) say `p_play_roles < 0.5`.

Mutations (one at a time, back to `p_play`; `test_matrix`, `test_own_model`, `test_switch_inputs`,
`test_hurt_this_week`): own_model 936–937, 944, 945, 946, 949, 955, 973, 1012; matrix 856; the merge keeping
the stale reason; own_model_study and def_newqb_eval reading `p_play`: **12 of 12 caught**; control passes.

Gate: `python3 scripts/dev/gate.py --no-numpy` after clearing `__pycache__`: 2,416 tests OK (65 skipped).
