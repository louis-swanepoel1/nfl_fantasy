# Review: free-agent check (`claude/fa-sort-check`), 13 Dec 2026

Independent review of the code against origin/main (`scripts/fa_check.py`, the `model.build_board` hook,
`index.html` How this works fold, `tests/test_fa_check.py`, smoke and page tests, `board.yml`).

**Verdict: approve with fixes** (four small fixes committed on the branch, below).

## What holds
- **Sleeper's number only selects and orders.** `fa_check` reads `ctx.matrix_values[pid]["sleeper"]`
  (already served, no new call) to sort, and for the "we have him lower" reason. It writes only
  `wv["fa_check"]`, after `waivers.build`, and mutates nothing else: targets, bids, drops, plan and
  the other sections are built before it and are untouched. `_fa_pool` is read before `build_board` pops it.
- **No Sleeper number on a row**: rows are name, pos, team, listed, reason. The page shows them only
  in How this works; the smoke test fails if the fold appears elsewhere, is missing, or a row carries
  points (`test_page` breaks each case and asserts the smoke run fails).
- **FLEX positions come from the league** (`lineup.starting_slots`, `FLEX_SLOTS`, `eligible`), not a
  hard-coded RB/WR/TE. Timing uses `waivers.kicked_off`, `availability` and `helps_this_week`.
- **Soft failure**: `build_board` wraps the call in try/except, appends a warning and leaves the key out;
  an empty list draws no fold.

## Findings, ranked
1. **Fixed: a player I dropped this week counted as available** (`gather` built `owned` from rosters only).
   The Waivers page never suggests him (`waivers.recent_drops`, rule 8), so he could top the check with a
   wrong reason. Now excluded.
2. **Fixed: "on your list" missed two places the Waivers page suggests a player**: the plan's claim
   (`plan_top` ranks every target row, not only the ten shown) and the keeper stashes (the five the page
   shows). Both now count.
3. **Fixed: a free agent waivers never ranks got "adds too little" or "we have him lower"**.
   `waivers.build` skips players with too few recent healthy games or not active, so none of the later
   reasons apply. New reason, after "can't play": "too few recent games for us to rank him" (or "no
   projection of ours" when we have no number either).
4. **Fixed: the teammate "only Questionable" check** compared a raw lower-cased string (missing the
   one status table, CLAUDE.md "one method per quantity") and scanned every Sleeper player for every
   candidate (about 1,000 x 11,000 lookups per board, run for each of the 12 boards). Now `status.is_questionable`,
   indexed once per build.
5. **Open (medium): "no gain over the player I'd drop" uses my weakest same-position player's rest of
   season** (`mine[pos]`), not the drop the Waivers page would pair him with (`drop_candidates`, ranked on
   cost, any position, possible keepers excluded, position minimums kept). It's a private approximation:
   it can say "no gain" when the page's real drop is cheaper, or skip it when my weakest same-position
   player can't be dropped. Better: carry the target row's `gain` (or the drop's value) for every ranked
   free agent in `_fa_pool` and read that. Not a small fix, so left for the author.
6. **Open (low): the Waivers questionable line can name a free agent** ("X is the best add before his
   game") by name only; the check doesn't count that as listed. Rare and display-only.
7. **Open (low): the "can't play" reason "on bye in Week N" carries a digit.** It's a week, not points,
   and the smoke regex allows it; the unit test that says reasons hold no digits only covers synthetic rows.
8. **Open (low): no end-to-end test runs `gather` on a real build.** The fixtures have no Sleeper line,
   so `build_board(fixtures.inputs())` yields an empty check. The gather tests stub the waivers timing
   functions. A live build should confirm the five rows before release.

## Fixes (each with a test that fails without it)
- `93e4ac8` a player I dropped this week isn't available (`waivers.recent_drops`)
- `059ac64` the plan's claim and the shown keeper stashes count as on your list
- `9e924cd` a player waivers never ranked says so, not "adds too little"
- `7973f4b` teammate status from `status.py`, indexed once

## Tests run (numpy hidden)
`tests.test_fa_check` (16 OK), `tests.test_public_board`, `tests.test_waiver_rules`, `tests.test_display`: all OK.
`build_board(fixtures.inputs())`: no free-agent-check warning. `tests.test_page` not run (index.html and
smoke.mjs unchanged by this review).
