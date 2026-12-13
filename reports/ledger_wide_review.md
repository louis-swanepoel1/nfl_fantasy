# Review: the wide prediction ledger (`claude/ledger-wide`, Dec 2026)

This is an independent review of the code: 4 commits on `origin/main`, plus the reviewer's fix.

**Verdict: approve with fixes.** One clear defect is fixed, in its own commit with a test. The other findings are low, and none of them blocks the merge.

## Findings, ranked

1. **Fixed (medium-high): playoff weeks would have recorded wrong games.**
   - `sim.matchup_block` paired games by Sleeper's raw `matchup_id`. In playoff weeks those ids are regular-schedule placeholders until Sleeper processes the bracket.
   - So Week 15–17 snapshots would have frozen games that are never played. `grade_ledger.matchup_rows` doesn't check pairings, so it would then grade those games against unrelated scores, and their Brier scores would count.
   - Fix: league games are listed only in regular-season weeks (`sim.playoff_week`, from the league's `playoff_week_start`). The owner's own odds are unchanged.
   - Test: `test_no_league_games_from_sleepers_playoff_placeholders`. It fails with the guard removed.
2. **Low: the scorecards that read `ledger.pregame_entries` now include `league` entries.**
   - The affected scorecards are `wrap.season_scorecard` and `challengers.published_scorecard`.
   - From Week 15 more rows count as "published" and fewer as "recomputed". `published_scorecard`'s "what the site showed" now covers every board, not just the owner's.
   - This is the truer number, so it's correct. It changes what those scorecards measure, though, so it should be named when they are read.
3. **Low: `league_games` costs time on every board.**
   - It adds about 0.15 s to each `matchup_block` (12 teams × 9 starters, n = 20,000: 1.60 s → 1.75 s). That is the owner's board on a team-news build, and about 1.8 s across 12 boards on a full build.
   - The report's "0.05 s" counts only the collector.
   - Only the owner's board's games are recorded. Running it only on the owner's board, or folding it into the median loop that already sorts each draw, would save the rest.
4. **Low: other teams' sides are their lineups as set in Sleeper at the snapshot** (the last build before Thursday's kickoff).
   - Managers still change lineups after that, so other games' Brier score measures odds on early-set lineups.
   - Grade the owner's game separately, or note this when reading the calibration.
5. **Low: some zero rows count in "other teams".**
   - Players on reserve, or Out at 0, with no `slot` (their team's board wasn't built that week) are graded 0 against 0 in `grade_wide`'s other-teams group. The owner rows skip only IR.
   - Consider skipping `p_play == 0` rows in the wide groups.
6. **Info: a free agent's `shown` is the current build's list only.**
   - Where he was shown earlier is lost once he stops being shown; `first` doesn't keep it.

## Readers (check 1)

**Correct readers**
- `model.use_published`: it copies only `PUBLISHED_KEYS`.
  - A wide entry's numbers are the league-wide `ctx.matrix_values` (the blend included: `blend_live.apply` returns the merged `mv`), the same as every board's.
  - So no other team's context (lineup, slot, suggestion) reaches the owner's page.
  - Wide factor tables have no labels. The page strips `matrix` (`display.STRIP_PLAYER`), so nothing displayed changes.
- `matrix.live_pregame` stays the fallback when there's no entry.
- `blend_live.frozen_entry`: the recipe is recorded whenever `mv` carried one, so a blended number isn't reverted to own_model's.

**Owner vs league entries**
- `pregame_entries` takes the later pre-kickoff entry where both exist; same build goes to the owner, since `update_league` skips the owner's board players anyway.
- A stale `league` entry can't override a fresher owner entry.
- A `league` entry wins only when it is later. Examples: the owner dropped him and another board then showed him; or the owner's entry was first seen after kickoff.
- In both cases that entry is the last pre-kickoff number the site published.

## Playoff weeks and the merge with `origin/claude/bracket-odds` (check 2)

`git merge-tree --write-tree origin/claude/bracket-odds HEAD` gives two conflicts. Everything else auto-merges, including `build_board.py`, `grade_ledger.py` and `league_boards.py`.

- **`scripts/sim.py`, `matchup_block`:**
  - Take bracket-odds' `use_league = ... and median_week(settings, board.get("week"))`.
  - Keep this branch's `games`/`pairs` block (with the playoff guard) and its `simulate_matchup(..., league_ids=ids if use_league else None, pairs=pairs)`.
- **`.github/workflows/board.yml`:** keep both test additions: `tests.test_ledger_wide` and `tests.test_bracket_odds`. `tests.test_bracket` auto-merges.

I checked that resolution in a throwaway detached worktree, since removed. `test_ledger`, `test_ledger_wide`, `test_sim`, `test_bracket`, `test_bracket_odds`, `test_league_boards`, `test_wrap_live`, `test_odds_cover` and `test_league_sim` gave 250 tests OK with numpy hidden.

After the merge:
- `matchup_block` gets `inputs.matchups` as `build_board.playoff_matchups` rewrote them, so pairs would come from the brackets.
- But `median_week` turns the league simulation off in playoff weeks, so no league games exist there in either branch.
- To record playoff and consolation games later, run the league simulation in playoff weeks for `league_games` only (no median output), and drop this branch's playoff guard. That changes the owner's draws, so check the owner's odds.

## `matchup.league_games` on every board (check 3)

- About 0.8 KB a board (6 games × 7 fields).
- It holds our simulation's means and chances only, never a Sleeper projection: `matchup_block` gets no `fallback`.
- The page never reads it, so no displayed number changes. `test_every_game_from_the_same_draws` checks that the owner's block is identical with or without it.

## Point-in-time, owner first, isolation, size, tests (check 4)

**Point-in-time**
- The collector skips teams kicked off at collection time.
- `update_league` writes nothing whose kickoff is at or before the ledger step's own time, or at or before the build time.
- `_freeze_league` freezes on the ledger step's clock. Matchups are recorded only before the week's first game (`first_lock_utc` is the week's minimum kickoff).

**Owner first and isolation**
- `board.json` and `ledger_board.json` are written before `wide_rows`.
- A collector failure deletes `ledger_wide.json`. An `on_board` failure is logged and the team stays built. An unreadable wide file leaves `ledger.py update` on the owner's board alone.
- `ledger_wide.json` is git-ignored and isn't copied to `_site`.

**Size:** the report measured 1.11 MB for a week, under 2 MB.

**Tests:** these are real. They patch `Collector` and `build_others` in `build_board.main` and assert the call order, and they exercise the freeze, rank-safe and calibration paths on synthetic data.

## Tests run (numpy hidden, foreground)

- On the branch:
  - `test_ledger`, `test_ledger_wide`, `test_sim`, `test_league_boards`, `test_wrap`, `test_wrap_live`, `test_blend_live`, `test_challengers`, `test_public_board`, `test_display`, `test_ranges`, `test_odds_cover`, `test_gameclock`: 385 OK.
  - `test_offline`, `test_auto_sub`, `test_cards_absence`, `test_future`, `test_switch_board`, `test_switch_views`, `test_week_timing_j467`, `test_timing_model`, `test_suggestions`, `test_with_without`, `test_league_sim`: 524 OK.
- The merged tree: as above, 250 OK.
- Not run: the browser smoke test (`tests/test_page.py`). `league_games` isn't rendered.
