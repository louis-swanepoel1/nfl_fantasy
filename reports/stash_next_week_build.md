# Stand-out stash for next week: build

23 Dec 2026. Owner: "If there is a stand-out stash (get a player for next week), that should be shown. The trigger
is not only for a losing week. It's more about who starts. If no player on waivers would start this week for me,
but would next week, they can be a stash suggestion on waivers." "This should show so for the entire season".
Bars: "Build with 3.0 / 6.0". Research: `reports/research_stash_next_week.md`; blind spot 1 of
`reports/research_stakes_edges.md`.

## What it does
- `waivers.stash_next` (`board.waivers.stash_next`): a free RB, WR or TE whose importance block says he doesn't
  start for me this week (the planner's start) but starts in week + 1 with that week's gain (start_week_gain, net
  of his `best_drop`) at `STASH_GAIN_1` 3.0+, or in week + 2 at `STASH_GAIN_2` 6.0+. Read from every waiver row's
  importance **before** `plays_for_me`'s listing cut, so a one-week cover whose season average is under 0.5 shows
  (the blind spot). One lineup method: nothing new is simulated.
- Only target weeks that count (`bid_value.week_weights` > 0): a playoff bye, a place game, a finished season or
  a week past the season's last (`last_week`) give none. Off-season: no waivers section, so no row.
- One row per uncovered spot: the starter of mine (this week's lineup) with no value that week on DropCost's
  priced basis (a bye or a certain absence), same position first, else one whose FLEX he can take; with none, whom
  he replaces. Best gain per spot, one row per player, at most `STASH_MAX` 3, most gain first.
- Row: id, name, pos, team, week, gain, reason ("covers Olave's bye", "fills in for X, out Week N", "starts over
  X", "starts at TE"), bye_cover, bid (the row's own bid rule, class "starter soon"; none for a free add), class,
  drop (the row's `best_drop`; a possible keeper is never one, checked again via `kept`), worth_claim
  (`worth_adding`), text ("Stash Tucker for Week 16: covers Olave's bye, +3.5. Bid $2.").
- K/DEF left out: they stream week to week (`kdef_block`, switches) and a stash would duplicate that.
- **Plan:** the stash is the plan's QB/RB/WR/TE step when no add starts for me this week and it is worth more to my
  lineup ($) than the best later-week add, or when it already is the top row; the bid rule still decides (a
  skipped bid is no step). The step carries `stash: {week, reason, gain}`; `suggestions.waivers_plan` says
  "Stash X for Week 16: covers Olave's bye, +3.5" / "Bid $2, drop Y." with no kickoff deadline (stakes'
  wait/skip verdicts still come first).
- **Page:** "Stash for next week" card right after Best adds: one line a row (name, pos team; "Week 16: covers
  Olave's bye, +3.5"; the bid or "Free"), tap for "Drop Y."; hidden when empty; 44px rows (the Go for it band's
  row style). A stash row is left out of Best adds (one fact, one place).

## Tests
`tests/test_stash_next.py` (in OFFLINE_TESTS): bye cover at 3.5 shows; 2.9 next week doesn't (ordinary row only on
plays_for_me); week + 2 at 6.0 shows, 5.9 doesn't; at most 3, one per spot; certain-absence and beats-a-starter
reasons; a this-week starter isn't a stash; a possible keeper is never the drop; K/DEF/QB left out; a week that
doesn't count (and past the last week) shows none; free add has no bid; words <= 140 characters, no "slot"; the
plan takes the stash with no add, keeps a this-week starter, and takes no skipped bid; the suggestion's words.
`tests/test_page.py::test_stash_next_block`: three rows of four, text and drop on tap, the row gone from Best adds,
no card when empty. Gate (numpy hidden): 3,517 tests OK (89 skipped).

## Boards before / after
- Before: no board has the field or the card (new).
- After, fixture board (offline, Week 5): `stash_next` empty, no warning; plan and targets unchanged.
- **Live boards: not measured.** No saved boards in the worktree (`data/board.json` absent; the main checkout's is
  from 1 Dec), and a live `build_board.py` run was killed for memory after 27 minutes (it ran beside the gate).
  Re-run a live build alone (or read the next CI board) to list which teams get a row; the research expects a row
  in about 18% of team-weeks (about two teams a week), 90% of them bye cover.

## Open
- Live before/after per team (above).
- The research's bars are on a six-spot skill lineup and next week's median; the live gain is start_week_gain on
  priced weekly values with QB, K and DEF in the lineup (same scale, not the same number). Re-score at season end.
