# Review: `claude/ranks-followups` (13 Dec 2026)

Independent review of 841ef82, 947e81e, f23a9b8 and b04d5f6 against origin/main. I read the code myself and did not rely on the author's report.

**Verdict: approve with fixes.** I made two small fixes on the branch: acbf118 and 88aecf7.

## Goal 1: fit notes keyed by (pos, ranked)
- `OwnModels.model` passes `ranked = any(n in NEEDS for n in names)` to `_median`, and both note writers use `(pos, ranked)`.
  - A position without NEEDS inputs (QB, K, DEF) writes a single key, `(pos, False)`, whatever `without_needs` was. That is correct.
- The median cache file is already keyed by a hash of the input names, so the two fits never share a cached beta. This predates the branch.
- `warnings`:
  - When both fits give the same note, the position is named once.
  - When the notes differ, or the other fit was made without a note (`_made`), each fit is named "(with ranks)" or "(rank-free)".
  - Otherwise the bare position is named.
  - The logic is correct. The text names no rank number.
- Test `test_fit_notes_keyed_by_fit`: it would fail if the change were reverted, because it asserts the key set `{(pos, True), (pos, False)}`.

## Goal 2: `rank_safe`
- **Field coverage is complete.**
  - `RANK_FIELDS` = `_ECR` (11 ecr_wk/ros/pre names) + `om_rb_esh`.
  - Every FEATURES name that contains ecr, esh, rank, dyn or exp is in it.
  - Every LABELS entry that says "Expert" or "rank" is in it.
  - There are no gated or suffixed variants: the RB/WR freshness gate swaps models rather than renaming inputs.
  - The matrix design (`matrix.FACTORS`, used by the wrap's `models.predict`) has no rank input.
  - `with_without.mix` adds only `MIX_FACTOR` to the matrix values, upstream of `build_board`, so that path is covered.
- **Exit paths:**
  - `model.build_board`'s `p["matrix"]` covers the board, every league member's board (`league_boards` calls `build_board`) and data/ledger_board.json.
  - `ledger.update` covers the frozen table.
  - `wrap` covers `top_factors`. This is defensive only: the matrix design behind it carries no rank today, and no test covers it.
  - The published `board.json` and `boards/*.json` already strip `factors` and `top_factors` (`display.STRIP_ANY`).
  - `own_week.py` is a dev CLI that writes to a local `--out` file, not a page path.
  - `trades`, `future` and `suggestions` read no factor table.
- **In-process consumers are unchanged.** `adjustments(m["factors"], ...)` still reads the full table. Nothing else reads `p["matrix"]["factors"]`: the other `p.get("matrix")` reads are truthiness checks, and the `qb_backup` check reads the matrix values `v`. So no served number or text changes, and `exp_pts`, `healthy_pts` and `mean_pts` come from `m` as before.
- **The Draft board is untouched.** No diff in `draft_board.py` or its page code.
- **The tests are real.**
  - I reverted the model.py line and `test_no_rank_value_reaches_the_board` failed.
  - I reverted the ledger.py line and `test_frozen_factor_table_has_no_rank_value` failed.

## Goal 3: `--rb-export`
- `served` reads `export_path or RB_EXPORT` at call time.
- `rb_export_arg` strips the flag and sets the module global.
- `verify_wired.py` sets it before `score`, which calls `research_ranks_back.served` from the same module object.
- The default is unchanged.

## Findings (ranked)
1. **Medium, fixed in acbf118.** `model.use_published` copies a pregame ledger entry's `matrix` onto the board for games that have kicked off.
   - Ledger entries frozen 7–13 Dec, after the ranks returned and before this branch, can hold a rank input's value. Those values went back into the in-process board and data/ledger_board.json, which goal 2 says is covered.
   - Fix: the copied table now goes through `rank_safe`. The ledger entry itself is not edited.
   - Test: `test_offline.PreKickoffProjection.test_published_factor_table_comes_back_rank_safe`. It fails without the fix.
   - Exposure was private only: ledger_board.json is git-ignored and never deployed.
2. **Low, fixed in 88aecf7.** `RanksBackExportPath` was defined after `if __name__ == "__main__": unittest.main()` in tests/test_own_model.py, so it never ran when the file was run directly. Discover was unaffected. I moved the class above the guard.
3. **Low, not fixed (history).** Entries already frozen on the `ledger` branch for 7–13 Dec keep their rank values. Rewriting frozen history is out of scope. The grader reads points, not values.
4. **Low, note.** The wrap's `rank_safe` has no test. The wrap's factor source (the matrix design) has no rank input, so nothing leaks today. A test would only guard against a future design change.

## Tests run (numpy hidden via a `numpy.py` that raises ImportError on PYTHONPATH, one process at a time)

| Suite | Tests | Result |
|---|---|---|
| test_own_model | 116 | OK, 7 skipped |
| test_ledger | 20 | OK |
| test_blend_live | 96 | OK |
| test_offline | 138 | OK |
| test_wrap | 26 | OK |
| test_wrap_live | 46 | OK |
| test_own_model.RanksBackExportPath (with numpy) | 1 | OK |
