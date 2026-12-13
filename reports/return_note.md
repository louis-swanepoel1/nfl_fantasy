# Return-yard note on suggested waiver players (13 Dec 2026)

Owner: "If a player is suggested for a waiver, it should be stated concisely that it's for/with return yards. Users generally don't want that type of player so it should be stated."

Display only. No ranking, projection, bid or drop changes. Every league member's board gets it (one function on the shared `Ctx`; no player-specific code).

## What is computed
`scripts/ret_note.py`, called once from `model.build_board` after the waivers block and the free-agent check.
- Points are the league's own `scoring_settings`, read live (`model.return_points`: `kr_yd`, `pr_yd`, `st_td`; here 1/15 a yard and 6 a return touchdown). A league that scores none gets a share of 0 and no note.
- Window: the one the waiver rows already read, his last four healthy games with last season filling a short window (`Ctx.profile` -> `model.role`), point in time.
- `ret_share` = return points / all his fantasy points over that window (0-1). `ret_note` = True when `ret_share >= RET_SHARE_MIN` (0.20) and returns scored in `RET_GAMES_MIN` (2) or more of those games.
- Rows marked: `targets`, `second_look`, `spikes`, `fa_check` (now carries `pid`), `keeper_stash.rows`, `questionable_add`, and the plan's `steps[].add` / `not_needed[].add`. K and DEF have no note. Drops are not marked.

## Threshold (data)
RB/WR/TE four-game windows 2021-26 on this league's scoring, windows averaging 5+ points (13,342, so deep bench noise is out):
- 20% of recent points flags 10.0% of windows; their median is 3.8 return points a game. 15% flags 11.1%, 25% 8.9%, 30% 7.8%: the curve is smooth with no gap, so one point in five is the line.
- Requiring returns in 2+ games removes only 31 windows (all one-game return touchdowns, median 1.9 a game); two games or more is a role, one is a fluke.

## Page
`index.html`: a small orange chip "Return yards" beside the name (Best adds, Your moves, Players to gamble on, Keeper stashes, Second look, the free-agent check in How this works) and, when a row opens, one sentence: "A good part of his recent points came from kick and punt returns." The Questionable-starter line adds "<name>'s recent points lean on return yards." The claim suggestion under the Waivers hero names him with "(return yards)", e.g. "Claim Smith (return yards) for $3, drop Bench" (`suggestions.waivers_plan`; review, 13 Dec). No percentage on screen. Chip size and touch targets are the existing ones.

## Tests
- `tests/test_ret_note.py` (offline): returner, non-returner, small share, league without return scoring, lone return TD, few games and no lines, zero total, every surface marked, a failure leaves the row alone.
- `tests/test_fa_check.py`: row now carries `pid`.
- `tests/test_page.py`: a flagged row shows the chip and sentence and an unflagged row neither; a board with no flag shows nothing; deliberate breaks (no chip, chip on every row) fail the smoke test.
