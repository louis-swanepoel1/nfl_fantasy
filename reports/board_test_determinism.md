# Board test determinism (CI flake, 26 Dec 2026)

`tests.test_blend_live.Board.test_switch_off_board_identical_to_no_blend_step` failed once in CI (PR #154's
build job) and passed on re-run: the first fixture board had a `qb` block (`new_qb false, quality 0.7`) on a
player, the second (same inputs) had none.

## Cause

`scripts/qb_context.py:484-489` (before the fix) cached each matrix's QB context under `id(U)` and never
cleared it:

    def context_for(U):
        key = id(U)
        if key not in _CACHE:
            _CACHE[key] = build(U.f, U.raw, ...)

CPython reuses a freed object's id for the next object of a similar size (a `type("U", ...)()` stub freed and
recreated gets the same id 1000 times in 1000). Earlier test modules leave QB contexts behind for matrices they
then free: by `tests.test_blend_live` in CI order there are 10 stale entries (`test_qb_context`,
`test_qb_proj`, `test_with_without`, `test_matrix_pit`; probe of the OFFLINE_TESTS order). The board test's stub
matrix has no `raw`, so `qb_context` normally fails softly and no block is added; when the stub happened to be
allocated at a freed matrix's address it read that matrix's context instead, and the next build's stub (a new
address) did not. The same pattern sat in `qb_quality.quality_for`, `qb_avail.avail_for`,
`qb_proj.projector_for`, `qb_rush.model_for`, `def_absences.absences_for` and `def_components.history_for` (these
two also cache `None` for a matrix without history, which a later real matrix could read), the `_MODELS` cache
in `def_components` keyed `(id(U), season, week)`, and `team_state.preseason_prior` keyed by `id(schedule)`.

In production one build holds one matrix for its whole life, so the live board was not affected; any process
that builds more than one matrix (tests, replays, research loops) could be.

## Fix

`scripts/obj_cache.py`: `get(cache, obj, build, key=None)` / `remember(cache, obj, value, key=None)` store the
entry under `id(obj)` (or a key tied to it) and register `weakref.finalize` to remove it when `obj` is freed, so
a reused id can never read it; an object without weak references (the schedule list) is pinned instead, so its
id is never reused while the entry stands. A build that raises stores nothing, as before. All nine caches above
go through it; their key format is unchanged, so tests that inject `_CACHE[id(U)]` and clean up still work.

## Reproduction

Not reproduced naturally in local runs (the address coincidence is luck: CI order up to `test_blend_live`, and
three shorter orders, all passed on the old code). Reproduced deterministically by forcing the condition:
`test_freed_matrices_qb_context_never_reaches_a_later_board` builds 500 freed board-shaped stub matrices through
`context_for` (with a stale context for every team), then builds the board twice. Old code: the stale QB block
reaches 10 players. New code: passes.

## Tests

- `tests/test_obj_cache.py` (new, in OFFLINE_TESTS): the helper (dropped on free, failed build stores nothing,
  custom keys, a newer entry survives, unweakrefable objects pinned) and every module cache (build, free, entry
  gone); 9 of 14 fail on the old code.
- `tests/test_blend_live.py`: the board-level regression above.
- Touched suites (qb_context, qb_proj, def_absences, def_components, qb_rush, qb_quality, team_state, team_news,
  blend_live, hurt_this_week, challengers, obj_cache): 368 OK. Full gate (`scripts/dev/gate.py --no-numpy`, network
  blocked): 178 modules, 4,405 tests OK (103 skipped).
