# Review: QB starter tie and the hash seed (`claude/qb-seed`, 7 Dec 2026)

**Verdict: ready after fixes** (one small test fix, committed). The cause, the fix and the "champion unaffected"
claim hold. The stale 2024–25 training fields are challenger-only or offline inputs: leave them until the next
routine repack.

Reviewed `git diff origin/main...HEAD` (5 commits) and `reports/qb_seed_fix.md`.

## Findings

1. **Tie-break is sound and point-in-time.** `scripts/qb_avail.py:96-102`, info, nothing to fix.
   `Avail.game_starter` labels a past game, so it may read that game's play-by-play. `qb_context.game_starter`
   (`scripts/qb_context.py:180-182`) takes `max` on dropbacks over a dict built from the play-by-play JSON in play
   order (`aggregate_pbp`, `pbp_qb_games`; insertion order survives the JSON cache). I checked the cache for all three
   tied games: the two QBs tie on dropbacks there too (SF 20/20, SEA 19/19, LV 21/21), so `first` is the QB who
   dropped back first: Garoppolo, Wilson and Minshew, as the report says. `max(sorted(qbs), …)` keeps the
   lower id when there is no play order. One wording nit: the docstring says "dropped back first", but that holds
   only when qb_context's dropback counts also tie. When they differ, `first` is the QB with the most dropbacks
   there. Both counts come from the same play-by-play, so this is harmless.
2. **No other set or hash-order dependence in the QB paths.** Info. I grepped `qb_avail`, `qb_context`, `qb_proj`
   and `qb_changes` for `set(`, `max(`, `min(` and `.keys()`. The only set iterations were the two now sorted in
   `games_from_qbproj` (`qb_avail.py:235,239`). Other tied `max` calls (`qb_proj.py:335` `qb_at`,
   `qb_context.py:182`, `Avail.roles`' sort) run over dicts or lists built in JSON or file order, so they are
   deterministic. The builder's 121-week check (seeds 0, 3 and 5 byte-identical) agrees. A pre-existing quirk
   that is deterministic and not changed here: `Avail.key`'s "cont" and `relief_mean` use
   `qb_context.game_starter` (dropbacks only), while `cases` now uses (dropbacks, plays, first). The two can name
   different starters only when dropbacks tie and plays differ.
3. **The champion is unaffected; QB `p_play` is served but computed live.** Info.
   - `qb_ps` and `qb_av` appear only in `matrix.CHALLENGER_GROUPS["qb_avail"]` (`matrix.py:101`), in
     `challengers.py` and `arch_eval.py`, and in research scripts. They are not in `reports/design_selection.json`.
   - `own_model.FEATURES["QB"]` (`own_model.py:105`) has neither, and own_model fits on played rows only.
   - QB `p_play` (= `qb_pfield`, `matrix.py:849-857`) is served: exp_pts = healthy × p_play, lineup doubt flags,
     league_sim. It is computed live from `qb_avail` on every build, never read from the training rows. So served QB
     chances move by at most 0.01 (mean 0.0014 on the 746 historical rows) and now no longer change from one CI run
     to the next. That is the intended effect.
   - `own_model._p_roles` (`own_model.py:251`) reads a QB's `p_play_roles` only to pick between two
     `qb_start == 1` QBs on one team. The builder found no non-QB field moved in 56k rows, which fits.
4. **Training rows 2024–25: leave them until the next repack.** Info, open as a chore. Readers of the packed
   `qb_ps`/`qb_av`/`qb_pfield`/QB `p_play` are:
   - `challengers.py`: the weekly qb_avail challenger is fitted on old 2024–25 values and scored on fixed live
     rows. That is a small train/serve mismatch in a benchmark that is never served.
   - `sim_fit.py`: offline. 32 QB rows move by 0.01 or less, out of about 100k.
   - research scripts.

   No served fit reads them. Note that packed QB rows have no `p_play_roles` (None), so the four fields the report
   names are the complete set.

   If a repack is wanted, here is a safe recipe for one small reviewed job:
   1. Rebuild 2024 and 2025 with `matrix.py build 2024-2025 --rebuild` into a scratch cache.
   2. For each packed row with `pos == "QB"`, keyed by (season, week, sleeper_id), set `qb_ps`, `qb_av`,
      `qb_pfield` and `p_play` from the rebuild, rounded to 3 as `pack` does.
   3. Assert that every other key of every row, and every non-QB row, is byte-identical.
   4. Assert that the changed-row counts match the report (about 286/287/19 and 267/283/13).
   5. Rewrite with `gzip.compress(..., 9)` in `pack`'s JSON format.

   It is not done here because it is a data change that needs a long rebuild, and nothing served depends on it.
5. **Stale-pyc test failed when `SOURCE_DATE_EPOCH` was set.** `tests/test_dev_tools.py:176`, low, **fixed**.
   `py_compile.compile` defaults to hash-checked `.pyc` files when `SOURCE_DATE_EPOCH` is set (reproducible-build
   environments, some CI images). Python then detects the stale `.pyc`, so the test's own precondition assert
   failed. I reproduced this with `SOURCE_DATE_EPOCH=1`. The test now pins
   `invalidation_mode=PycInvalidationMode.TIMESTAMP`, and it passes with and without the variable.
6. **The gate change works; CI does not use gate.py.** `scripts/dev/gate.py:81-110`, info.
   `PYTHONPYCACHEPREFIX` is set in the subprocess env that `run_tests` passes, and an inherited prefix is
   cleared when none is given. The `.pyc` folder's dot name cannot be imported from the numpy-hiding PYTHONPATH
   entry. CI (`board.yml:177`) runs `python -m unittest $OFFLINE_TESTS` on a fresh checkout and does not cache
   `__pycache__` (only `.cache`, `.blend_*` and `_site`), so the stale-pyc risk is local only. `test_qb_rush` and
   `test_dev_tools` are both in OFFLINE_TESTS.

## Break tests (run by the reviewer)

| Reverted | Result |
|---|---|
| `game_starter` back to `max(qbs, key=(db, plays))` | `test_qb_rush` fails 2, seeds 0, 1, 2 |
| `games_from_qbproj` loops unsorted | fails 1–2 at seeds 0, 1, 2 |
| tie-break on `first` dropped (sorted kept) | fails 1 (the lower id wins instead of the starter) |
| gate without `PYTHONPYCACHEPREFIX` | `test_a_stale_pyc_is_never_read` fails |

## Gate

`python scripts/dev/gate.py --no-numpy`: 84 modules, 2,446 tests, OK (67 skipped), before the test fix. After it,
`tests.test_dev_tools` passes with and without `SOURCE_DATE_EPOCH`.
