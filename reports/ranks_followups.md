# Ranks back: the review's follow-ups, 13 Dec 2026

The three follow-ups left by `reports/ranks_back_review.md`. Each fix is in its own commit with an offline test that
fails when its rule is broken. **No served projection changes.**

## 1. Fit notes keyed by fit, not position

- **Problem:** `OwnModels._fit_notes` was keyed by position. A position with expert-rank inputs (`NEEDS`) has two
  median fits, one with the ranks and one without. So one fit's fallback note could overwrite the other's. This
  affected display only.
- **Fix** (`scripts/own_model.py`):
  - Notes are keyed `(pos, ranked)`, where `ranked` means the fit uses a `NEEDS` input.
  - `warnings` names a position once when both its fits say the same thing, or when only one of its fits was made
    on this build.
  - When the two fits differ, it names each one: "RB (with ranks) uses the mean fit …" and "RB (rank-free) uses the
    median fit of 7 weeks …".
  - The readers are unchanged: `matrix.live` → `own_fit_warnings` → the page warnings.
- **Test:** `tests/test_own_model.py` `FitMode.test_fit_notes_keyed_by_fit`. The existing one-line-per-reason test
  now writes the fit keys.

## 2. No expert-rank value in a factor table

- **Where the rank values were:**
  - The published boards (`data/board.json`, `data/boards/*.json`) already carry no factor tables:
    `display.public_board` strips `matrix` (5 Dec).
  - The values still reached the in-process board.
  - They reached the private `data/ledger_board.json`.
  - They reached the `ledger` branch's frozen "Why" table (`ledger.MATRIX_KEYS` copies `factors`).
  - They reached the wrap's `top_factors`.
- **Fix:** `own_model.rank_safe(factors)` returns a copy. In it, every `RANK_FIELDS` input (weekly, rest-of-season
  and preseason ranks, and `om_rb_esh`) has no `value` and reads "Expert view". Its points stay, so the table still
  sums to the number. It is applied in three places:
  - `model.build_board` (each player's `matrix.factors`; `adjustments` still reads the full table in process);
  - `wrap.py` (`top_factors`);
  - `ledger.update` (the frozen table, in case a board arrives unsanitised).
- **Page:** `index.html` renders neither `matrix.factors` nor any rank factor, so nothing new appears. The smoke
  test's bans still hold (browser suite below).
- **Tests:**
  - `FitMode.test_rank_safe_drops_every_rank_value` (every `RANK_FIELDS` name; the table sum is preserved);
  - `tests/test_ledger.py` `test_frozen_factor_table_has_no_rank_value`;
  - `tests/test_blend_live.py` `Board.test_no_rank_value_reaches_the_board`. This runs `build_board` end to end with
    rank factors on every value. It checks the board, `public_board` and the ledger files for the rank value and for
    "Expert rank".
  - With `rank_safe` made the identity, all three fail.

## 3. Dev reproducibility of the RB served row

- `scripts/research_ranks_back.py`: `served(..., export_path=None)` reads `RB_EXPORT`. That is the checked-out
  `data/models/blend_RB/export.json` by default, or the file named by `--rb-export PATH`.
- `scripts/dev/ranksback/verify_wired.py score --rb-export PATH` passes it through.
- `reports/ranks_back_build.md` now says how to reproduce each RB served row:
  - the +0.24% row uses main's pre-refit export (`git show 012623d:data/models/blend_RB/export.json`);
  - the checked-out refit export gives +0.14% instead;
  - the +0.48% row is `rbstack`.
- **Test:** `tests/test_own_model.py` `RanksBackExportPath` (numpy; it runs in the numpy job). With the path
  hard-coded again, it fails.

## Served numbers unchanged

- **Fixture board:** `build_board` runs on the fixture league with rank factors injected, blend off and on.
  Main and this branch give byte-identical boards once the unpublished `matrix` field is set aside: every
  `healthy_pts`, `exp_pts`, `mean_pts`, lineup, waiver and odds field.
- **Saved board:** on the saved owner board (1 Dec, 12 players with factor tables), `rank_safe` relabels 76 rank
  rows. The largest change in any table's sum is 0.

## Gate and browser

- `python3 scripts/dev/gate.py --no-numpy` (network blocked, numpy hidden): 97 modules, 2799 tests, OK (70 skipped).
- `python3 -m unittest tests.test_page` (browser): 75 tests, OK (2 skipped).
- `reports/challenger_log.json` and `data/trade_values_history.json` were not rewritten.
