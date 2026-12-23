# Build: sell line on Trades (job A)

23 Dec 2026. Owner's decision on `reports/research_sell_when_out.md` §3 job A: "Yes, under 10%".
Code: `scripts/trades.py` (`sell_block`, `sell_words`, `sell_weight`, `SELL_*`), `index.html` (`renderTrades`),
tests `tests/test_sell_line.py` (in `OFFLINE_TESTS`), `tests/test_page.py::test_sell_line_board`.

## What the user sees
- Trades, regular season, before the deadline (`deadline_week` from settings) and before `playoff_week_start`,
  for the board's team under 10% for the playoffs (its own odds, on every league member's board): one line leads
  the tab, e.g. "Under 1% for the playoffs. Sell points for a keeper: Kupp for Tuten adds 23 next season;
  last-place odds up 1 point." Tapping it opens up to three offer cards (the Suggested-trades card shape).
- Nothing at 10% or more, past the deadline, in the playoffs, off-season, or when no fair offer exists.
- An offer that gives only a bench player (no points sold) reads "Trade for a keeper: ...; last-place odds unchanged."

## How
- `board.trades.sell` = `{playoff_prob, line, offers[]}` or null. Offers are `describe()` rows plus `partner`,
  `spare`, `next_pts` (next-season keeper points to my best two) and `last_pts` (last-place odds points).
- Give pool: my QB/RB/WR/TE with chart rest-of-season value > 0 and keeper value under 0.5 now-points
  (`SELL_KEEP_MAX`, describe's keeper-chance bar). Targets: other teams' keepable players who enter my best two
  (`League.keepers_of` with my picks), a team's spare keepers first (`keepers.league_surplus` on `keeper_table`),
  then by what they add; at most 8 tried (`SELL_TARGETS`).
- Search: the existing `search()` with `must_get` the keeper, `their_pool=[]`, `max_side=2`, `picks=False`
  (player for player, so no offer can name a pick a team needs), my contention set to the measured weight for my
  odds for the search only (`SELL_WEIGHT`: under 2% 0.26 → floor `C_MIN` 0.3, 2–5% 0.34, 5–10% 0.50; the
  League's before-values cache is cleared before and after, and `c` restored). Kept: realistic (search) and
  `trade_tools.fair` (even band), my next-season gain > 0, the keeper in my best two after.
- Last-place cost: chart points sold (my lineup loss over the weeks left, Weeks 15–17 at 1.5×, unweighted) ×
  the research's rate (`SELL_LAST`: cost × last-place share ÷ avoid_last 0.5; under 2% 0.051, 2–5% 0.041,
  5–10% 0.036 odds points a chart point; 31.5 points sold ≈ 1.1–1.6 points, the research's 1.4).
- Words: `model._say` (≤ 140 characters, two sentences); the deal shortens first (names, then "X adds N",
  then none), the last-place clause never gives way. Last names via `suggestions.short_names`.
- One unit for next season (review, 23 Dec): the offer card's "next season +N for you" is the line's
  "adds N next season" (keeper points), not the engine's now-points (+4 beside the line's 13 before); the
  card's lost points are lineup points (unweighted); `my_keeper` in the data stays in now-points.

## Fixture before/after (synthetic league, `tests/test_sell_line.py`; before: no `sell` key)
| Case | After |
|---|---|
| base, 0.5% | "Under 1% for the playoffs. Sell points for a keeper: WR1 for Douglas adds 13 next season; last-place odds up 0.4 points." (Skattle Ranch, me +1.5, them +0.8, −7.5 lineup points) |
| spare keeper, 0.5% | "... Trade for a keeper: RB3 for WR2 adds 7 next season; last-place odds unchanged." then the Douglas offer (spare first) |
| spare keeper, 5% / 8% | the spare offer only (at 0.5× my point the Douglas sale no longer gains me anything) |
| spare keeper, 20% | none |
| base, 0.5%, Week 13 (past the Week 12 deadline) | none |

The offline fixture build (`fixtures.inputs()`) has no trade inputs, so its board has no Trades block before or after.

## Tests
`tests/test_sell_line.py` (19): 0.5% and 5% lead, 20% and exactly 10% don't, no odds none; past the deadline,
playoffs (deadline Week 16, Week 15), off-season none; two better keepers none; give pool and target rule; no pick
in any offer; spare first; fair at the weight; weights and floor; the League left as it was; words ≤ 140, ≤ 2
sentences, no "slot"/"tank"/"if he plays", the owner's example verbatim, long names keep the cost, no-cost wording;
`display.public_board` keeps the block. `test_page.py::test_sell_line_board`: the line is the tab's first child,
offers render, hidden when null or absent (mutation: removing it from `innerHTML` fails the test).
`test_trades.CONTRACT` gains `sell`.

## Open
- Weights and the last-place rate are the research's simulated bands (9 team-seasons under 10%); job B (contention
  on the goals) would replace the title-only `c` everywhere; this build changes `c` only inside the sell search.
- Next season counts at the engine's `delta` (0.30 from the league's trades); the owner's decision 3 (how much a
  next-season goal counts) is still open, and with 0.30 fewer sales pass the fair test than the research's 0.74 would allow.
- Not checked on a live board (no full build by brief); first live look when a team is under 10% before a deadline
  (next season, Weeks 6–12).
