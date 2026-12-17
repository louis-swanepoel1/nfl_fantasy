# Honest K/DEF odds, a second choice and the plan count (17 Dec 2026)

Owner's decision (option card, 17 Dec 2026): "Close it, honest K/DEF words (Recommended)": no demand pricing; the
K/DEF step states its real odds and names a free second choice at the big run; the ledger records each player's
plan count so contests can be retested next season. Evidence: `reports/research_rival_demand.md` (§1, §4, proposal
items 2 and 4); follows `reports/bid_bye_fixes.md` §3. Every team's board gets the same mechanism.

## What changed

1. **Words** (`waivers.contest_odds`, `contest_words`, used by `claim_plan`'s switch step). The switch no longer says
   "uncontested DEF claims this season went for $U: it wins one, maybe not a bidding war" (or ", so it may lose").
   It states the measured contest rate at its run and, under the usual contested winning bid, how often such a bid
   wins one, as per cents: the board has one wording for a chance (CLAUDE.md Page, "One wording for a chance";
   `tests/test_hurt_this_week.py` fails on "1 in 7"), so the owner card's "about 1 in 7" reads "14%". The step
   carries `contest_rate`. Constants (named in `waivers.py`, from
   `reports/registry/rival_demand_20261217.json` q1 and §4):

   | Constant | DEF | K | Source |
   |---|---|---|---|
   | `CONTEST_RATE` main run / other runs / any | 0.51 / 0.14 / 0.31 | 0.20 / 0.05 / 0.12 | won claims with a second team (DEF 54 of 106 main, 18 of 129 other; K 11 of 55, 3 of 59) |
   | `PLAYOFF_CONTEST_RATE` | 0.07 | 0.07 | Weeks 15-17, every position (8 of 110) |
   | `CONTEST_WIN` | 0.14 | 0.27 | the bid rule's contested seats won (15 of 106, 4 of 15) |
   | `CONTEST_PAID` | $8 | $5 | median contested winning bid |
   | `CONTEST_FALLBACK` | 0.25 | 0.25 | the proposal's threshold for a second choice |

   "Main run" is timing's `next_main_run_utc` (the weekday with most claims in the last 21 days, as the research's
   "week's biggest run"); a switch that waits for a later run (`switch_run`) reads that run. Playoff weeks
   (`goal_weeks`) read the playoff rate. With no timing, the position's rate over every run.
2. **Second choice** (`waivers.second_choice`): when the switch's run has a contest rate of 25%+ (in practice a DEF
   at the main run outside the playoffs), the plan adds the next switch candidate `kdef_block` already ranked, on
   the same drop (mine), as a fallback step: Sleeper tries it only if the switch loses, so no FAAB unless it does.
   Only if he can be added before his game this week (`this_week` not None), clears the switch's own bars
   (`PIVOT_GAIN` a week over mine, worth $1+), is on no other step and isn't the stream the card advises. Its bid
   is its row's rule, under the switch's (claims run highest bid first), capped like the switch. Plan spend counts
   the switch only (fallbacks never count).
3. **Plan count** (`ledger_wide.plan_adds`, `Collector.plan_n`): each free agent's wide-ledger row carries `plan_n`
   (boards whose plan adds him this build, a board once) and `plan_boards` (boards seen). `display.STRIP_ANY` strips
   both, so no published board can carry them.

## Before → after (synthetic boards, `claim_plan`; the old text from HEAD's `waivers.py`)

| Case | Before | After |
|---|---|---|
| DEF, main run, $3 | "... The bid follows his worth to your lineup, $3; uncontested DEF claims this season went for $2: it wins one, maybe not a bidding war." | "... Contested 51% of the time at this run; a $3 bid wins 14% of those." + #2 Texans $2, "Only if the Chiefs claim loses": "Second choice: 9.5 a week vs 8.0 for Buccaneers. Costs nothing unless the Chiefs claim loses." |
| DEF, main run, $9 | "... worth to your lineup, $20; uncontested DEF claims ... it wins one, maybe not a bidding war." | "... Contested 51% of the time at this run; $9 meets the usual contested win, $8." + second choice at $3 |
| DEF, later run, $3 | as above | "... Contested 14% of the time at this run; a $3 bid wins 14% of those." (no second choice) |
| K, main run, $2 | "... uncontested K claims this season went for $2: it wins one, maybe not a bidding war." | "... Contested 20% of the time at this run; a $2 bid wins 27% of those." (no second choice) |
| DEF, playoff week, $3 | "In the games that count ... it wins one, maybe not a bidding war." | "In the games that count 10.5 a week vs 8.0 for Buccaneers. Contested 7% of the time in playoff weeks; a $3 bid wins 14% of those." |

The old "beats every contested claim" words (a switch row with no importance block) and "Capped at 40% of your
FAAB" are unchanged. No live board was rebuilt here; the chief of staff's 12-board diff is the live check.

## Tests

`tests/test_kdef_odds.py` (11 tests, in `board.yml` OFFLINE_TESTS): no "uncontested"/"it wins one"; the rate per
run, position and playoff week; the under/at-price sentences; second choice only at 25%+, only when addable, only
above both bars, same drop, lower bid, spend unchanged; `plan_n` counted per board, recorded by `ledger.update`,
absent on rostered rows and stripped by `public_board`. `tests/test_bid_bye_fixes.py`'s two word checks now read
the new words. Mutation run (6 reverts: words, second-choice gate, addable check, $1 bar, `plan_n`, strip): all
killed.
