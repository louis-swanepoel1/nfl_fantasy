# League points history: independent review

Branch `claude/league-points` (reviewed at 98ce636, `git diff origin/main...HEAD`), 7 Dec 2026. Build report:
`reports/league_points_build.md`; research: `reports/research_league_points.md`.

## Verdict

**Ready** (one small test gap fixed and committed here). The change is point-in-time, the full check is genuine
and reproduces, the Blend serves at RB, WR and TE on a live replay with the committed exports, and the training job
refuses the old stores without committing anything. One open deploy risk to watch (finding 3). It's fail-soft, not a
mix. Adopt WR's bonus-heavy flag as noise (finding 5).

Merge order as the build report says: merge first; then, before Tue 8 Dec 13:17 UTC, push `.cache/lpts/bt_new/` to
`blend-train`, **after checking `origin/blend-train` is still at 31cb3c0** (the tree `bt_new` was made from). If
the branch has moved, rebuild `bt_new` from the new tip. Copying it over would revert someone else's stores.

## Findings

1. **Leakage: none found** (OK).
   - `om_ret` and every league-scored history field read `History.before` (bisect_left on (season, week): strictly
     earlier games; `own_model.py:678`, `:433`).
   - Scoring comes from `U.scoring` (Sleeper's live `scoring_settings`) at `History` construction (`own_model.py:935`).
     Offline it comes from the cached league file (`fs_facts.league_scoring`). The dev-only dated copy
     `scripts/dev/lpts/scoring_2026.json` is identical to the cached file. Nothing is hard-coded.
   - The bonuses (`model.total_points`) come from that past game's own stat line, so the history carries a game's
     points only after it is played. The scoring is today's league rules applied to every season, as the labels
     are; that's the objective, not leakage.
   - Mutations, run on a scratch copy:
     - hard-coded PPR with the switch on: 4 tests fail;
     - `om_ret` reading the row's own week: `test_om_ret_point_in_time` fails;
     - `history_for` given no scoring: `test_history_for_reads_the_league` fails;
     - the `om_fv` stamp check removed: `test_cached_rows_of_an_older_version_are_refilled` fails;
     - the walk-forward `fields` guard removed: `test_blend_derived ... another_champion_is_refused` fails.

2. **Full check is genuine** (OK). From `reports/league_points_build/full_check.json`:
   - Controls are exactly 0. Before vs before, after vs after and before vs the pre-build v13 row cache give 0 rows
     differing at every position, and every field difference is 0.
   - QB, K, DEF and TE are identical before and after.
   - Comparisons are row-identical, with SEs clustered by team-game (`own_model_eval.by_pos_season` / `stats.paired_diff`).
   - WR A then A+B are registered separately. `om_ret` alone on top of the swap gives **+0.39% (z 3.51)**, winning or
     tying 6/6 (+1.00 +0.25 +0.12 +0.13 +0.66 +0.22). That's under the 0.5% size bar, so `om_ret` itself is a
     **sound-path** adoption (pooled z 3.5, 2026 z 0.65, returners z 3.16), not a 2-SE one. The swap alone passes
     2-SE (+1.29%, z 9.0).
   - I reproduced the WR Blend bonus-heavy cell exactly (z −1.0064) from the stored matrices and walk-forward files.

3. **Deploy: the Blend serves, but the next-week output guards have thin margins** (medium, open, fail-soft).
   - A Week 13 replay with this branch's code and the committed exports (`build_board --replay 13`) loads all three
     exports and blends every row: RB 105/113, WR 182/199, TE 104/112 this/next. Input and column guards pass, with
     no fallback.
   - The output guard (blend − own_model mean, `blend_live.output_guard`) is near its upper band on next week, and
     the same replay on main's code with main's exports shows how that has changed:

     | Position:week | Before: mean diff / upper band | After |
     |---|---|---|
     | RB:next | 0.575 / 0.607 | 0.345 / 0.357 |
     | WR:next | 0.887 / 1.208 | **0.842 / 0.869** |

     The change brings the two models closer, but the new exports' bands are narrower, so WR's margin falls from
     0.32 to 0.03. RB's was already 0.03.
   - A trip removes the whole position from the Blend for that build, with a page line (`_output_guards`): safe,
     never mixed, but own_model numbers. The cause predates this change: live next-week pairs are judged against a
     band made from same-week walk-forward pairs.
   - **Check `output_guard` in the first post-merge build log.** If it trips, a band computed on next-week pairs is
     the fix (a backlog item, outside this brief).

4. **Deploy: caches and overlay** (OK). Walked the code paths:
   - `blend_live.load_models` refuses main's v13 exports by `champion_version`. It also refuses the current
     `blend-train` exports (checked: ExportMismatch at all three) and accepts the committed W13 exports for builds
     in weeks 13–15.
   - `train_weekly.overlay` keeps main's on a tie. Simulated: blend-train's old W13 over this branch's
     `data/models` gives "kept" ×3. A later old-version export would be refused by `check_export`.
   - Rows and fits:
     - `matrix_rows_*` cached before the merge are refilled (the `om_fv` stamp, `own_model.py:1413`).
     - `data/training` rows carry no `om_*` and were always refilled.
     - Median fit caches key on `median_cfg` (`FIELDS_VERSION`) and the input names.
     - The own_model row cache signature includes `FIELDS_VERSION`.
     - The feature store's legacy fold hash adds code and scoring.
   - Fast builds (`FAST_BUILD=1`): the full build's member copy is refused once the exports change (`_read_copy` →
     `copy_changed`), and v13 median fits aren't read. So a fast build **before** any post-merge full build would
     serve own_model with a warning: a fallback, never a mix.
   - The push to `main` triggers a full build (`board.yml` `on: push`), which re-saves the member copy, the fast
     state and the median fits, so that window doesn't arise in practice. `.cache/next_values_*` holds values only,
     replaced by that full build.

5. **WR bonus-heavy z −1.01: noise, adopt** (low).
   - Per season (served, % of MAE, n 2,799): 2021 −0.11, 2022 +0.15, 2023 +0.24, 2024 +0.06, 2025 −0.32,
     2026 −0.51 (z −1.9, n 290).
   - The magnitude is 0.005 points a row on an MAE of 6.02. The bias moves the right way (under-projection
     1.530 → 1.515).
   - The Base model gains on the same rows (+0.60%, z 2.1), and so does the champion column inside the Blend
     (+0.38%, z 1.4). The small loss is in the unleaned members (−0.07%, z −0.87) re-reading shifted columns, not
     in the fact being modelled.
   - Under the owner's rule (facts are modelled; sound and not harmful), a −1.006 against a −1 bar on a cell this
     size isn't harm. Holding isn't a real option either: the version bump needs rebuilt exports regardless, and
     holding the whole change gives up RB's served +0.17% (z 2.7) and WR returners +0.61% (z 2.8).
   - **Adopt.** Re-read the bonus-heavy and returner-starter cells (WR 2026) at the 4-graded-week full check.

6. **The preflight's champion check had no test** (low, **fixed**). Removing `check_champ_fields(...)` from
   `train_weekly.preflight` (`train_weekly.py:447`) failed no test: only the function was tested. Added
   `test_league_points.TrainingGuards.test_preflight_refuses_old_champ_numbers`. It passes at today's version,
   refuses v13, and fails when the call is removed (checked).

7. **Training order** (OK).
   - `train_weekly.py preflight` with this branch's code against today's `blend-train` (31cb3c0) exits 1 ("RB.json.gz:
     fitted on the champion's fields version 13 ..."). In `train_blend.yml` every later step is gated on
     `steps.pre.outputs.todo == 'true'` and the commit on `success()`, so nothing is committed.
   - Against a blend-train copy with `bt_new` overlaid:
     - `todo=true`, weeks to add `{RB: [13], WR: [13], TE: [13]}`;
     - week 12 reads "up to date";
     - week 14 reads `[13, 14]` (the late-push case recovers).
   - `bt_old` is byte-identical to `origin/blend-train` (31cb3c0, with the WR K3 store). `bt_new` differs from it only
     in `bakeoff/champ.json.gz`, `fstore/bm_*`, `fstore/lb_2026`, `wf/{RB,WR,TE}` and `models/`, and
     `bt_new/models` equals the committed `data/models`.
   - If Tuesday's job fires before the merge, main's code extends the old stores and commits W14 v13 exports. Those
     are refused after the merge (`champion_version`). Pushing `bt_new` then still works: the next run adds weeks
     13–14.

8. **`ntd` now carries return and 2-pt points at RB/WR** (low, open). `ntd = pts − 6·(rush+rec TDs) − 4·pass TDs`
   (`own_model.py:323`), so a return TD's 6 points and return yards land in "non-TD points". This is measured as
   part of the adopted package. A cleaner split (subtract `st_td`) would be a research-queue variant, not a fix.

9. **Silent PPR fallback if a Universe lacks `scoring`** (low, open). `history_for` reads `getattr(U, "scoring", None)`
   (`own_model.py:935`). Without it the history is PPR and WR's `om_ret` reads its default 0, with no warning. Every
   live Universe (`matrix.Universe`) sets it, so this matters only for a future caller.

10. **No offline test that the members leave `om_ret` out** (low, open). `dev/bakeoff/data.py:122` (`CHAMPION_ONLY`)
    is numpy dev code; the offline test pins only the constant.

11. **Stale note** (info). `data/own_switch.json`'s WR "on by the owner's rule" note: WR now passes
    `switch_verdict`. That file is outside the brief; it's for the chief of staff.

## Gate

`python scripts/dev/gate.py --no-numpy`: 86 modules, 2,489 tests, OK (67 skipped), network blocked, numpy hidden.
