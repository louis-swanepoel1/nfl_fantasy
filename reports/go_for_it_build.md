# Go for it: built (13 Dec 2026)

> Owner, 14 Dec 2026: "Not entirely. This should be a 'go for it' type player. The go big is where you put in a lot of faab. Like really a lot. The go for it type is ollie gordon and jcm." This tier is **Go for it**; "Go big" is reserved for a future, rarer tier (massive FAAB, $100+), researched separately.

**Owner's ask:** "Every season, sometimes multiple times a season, a player not drafted becomes the guy to
get. Massive faab is normally dumped on him… This app should have suggested I go aggressively for them."
After `reports/research_faab_breakouts.md` he chose a "Go for it" row, a price to win, and bids allowed to reach
that price. This report is the build; the evidence stays in the research report (sections 4, 6 and 7).

## What it does

- **Trigger** (`scripts/go_for_it.py`): a free agent (RB/WR/TE; never QB, K or DEF) whose value this week on our
  model (`ctx.matrix_values`, the number the Waivers page already uses; never Sleeper's) ranks inside the
  league's starters at his position, the first week this season he does.
  - **The cut** comes from the league's live `roster_positions` and team count (`go_for_it.starter_counts`): a
    slot that takes one position counts in full for it; a flex is split evenly between RB and WR (TE only when
    neither can fill it); a slot a QB can fill goes to the QB. Here: RB 24, WR 36, TE 12, the research cut. Ten
    teams give 20/30/10; two RB slots give RB 30.
  - **First time** is read from our own model's rows for this season's earlier weeks
    (`matrix._live_models`, the fit behind this build's numbers; `go_for_it.week_ranks`, `first_weeks`). Each
    row's inputs are dated before its game; the fit is today's. Why not the ledger: it starts in Week 12 of
    2026 and holds only rostered players and the free agents a board showed, so it can't tell whether a deep
    free agent qualified earlier. The board keeps no history of its own.
- **Reason in words** (`go_for_it.reason`): a key teammate out ("Starter's role with X out"), his first starter's
  workload of the season (snap share at the research's workload bar), a snap or usage step-up (the page's
  own sign words), else "Our numbers have him RB14 this week".
- **Measured rate** (`go_for_it.RATE`, league-wide 2021–26, first firing): RBs held a starter's workload in 3 of
  their next 4 games 60% of the time, 23% season-long starters; WR/TE 58% and 20%; about 4 in 10 lose the
  role within a month.
  **Corrected 14 Dec 2026** (`reports/research_go_big_tier.md`, "Side finding": the earlier free-agent proxy counted
  rostered stars as free agents in Weeks 2–3): RBs 58% and 17%; WR/TE 57% and 18%; all flags 57% and 18%.

## How the price is computed

Every build, from the claim history the board already fetches (`build_board.league_claims` → waivers'
`w["history"]`; no new fetch):
1. Our model ranks every RB/WR/TE row of the claim seasons and this one, week by week, with the same cut.
2. A claim belongs to the class (RB, or WR/TE) when it was for the first week that player ranked as a
   starter that season (the week whose game kicks off after the claim was processed; Sleeper's leg without
   kickoffs). One per player-season, the winning bid. Claims for this week or later never count.
3. The **75th percentile** of those winning bids is the suggested bid, the **90th** "if several teams will
   chase" (the research's percentile, `go_for_it.quantile`), both capped at the team's FAAB left.
4. Fewer than 8 such claims at a group: any claim for a week our model rated him a starter; still fewer: no
   price ("Too few claims like this here to price him") and the bid is left alone.

The research measured the same class at RB $20 / $37 / $50 and WR/TE $7 / $14 / $25 (median / 75th / 90th);
the live numbers move with the league's claims and our model's ranks.

**Live check (fast build, Week 14 of 2026, 13 Dec):** RB $16 / **$35** / **$50** from 39 claims; WR/TE $8 /
**$20** / **$26** from 51, both on the first-week basis. 147 RB/WR/TE had already qualified earlier this
season. One free agent ranked inside the cut this week (Shaheed, WR33), but he first qualified in Week 2, so
nobody is flagged: no band on any of the 12 boards, no warning, and every bid as before. Late in the season
that is expected; the research's trigger fires mostly in Weeks 2–9.

## Bids

`bid_value.go_for_it_bid`: a Go for it player who **starts for me now** (bid_value's "starter now" class) and is
worth $1+ to my goals (`value_dollars`; the playoff and eliminated week weights already in it, so a team with
nothing left to play for keeps its $0) has his suggested bid raised to the price, never above my FAAB and
never lowered; his row's why says "bid $37 (go for it: this league's price to win)". The plan reads the row's
bid, so his claim step bids it and stays paired with its drop. Every other bid is exactly as before
(`waivers.go_for_it_rows`; test `Wiring.test_band_rows_and_the_bid_rule`).

## Page

- A **Go for it** band at the top of Best adds (inside `#adds`, so Best adds still leads the view and starts on
  the first screen), only when there is a row; at most 3 rows, the rest behind "N more". Each row: name,
  position, one line why, the bid ("Bid $37; $50 if others chase"; "Goes for about $14; he wouldn't start for
  you now"; "Free to add now"). Tap: the measured rate, the 4-in-10 risk, where the price comes from, the drop.
- His Best adds box says "Go for it" instead of the bid (one number, once); the suggestion card's claim leads
  "Go for it on X: bid $37, drop Y" with his reason and the rate (`suggestions.waivers_plan`).
- How this works has a "Go for it" note.
- Every league member's board gets it: the history and ranks are league-wide, once per build on the shared
  `Ctx` (`model.shared`); FAAB, starts-for-me and the drop are each team's. A failure appends "Go for it list
  unavailable (…)" to the warnings and leaves bids as they were.

## Tests

- `tests/test_go_for_it.py` (20, numpy hidden): the cut from live slots (12 and 10 teams, two RB slots,
  superflex), first-time only, QB/K/DEF never, week ranks from model rows (0 to play never qualifies),
  reason words, price percentiles, point in time (this week's claims excluded), the fallback basis, the claim
  week from kickoffs, FAAB cap and words with each figure once, the bid rule (only starter now; never above
  FAAB, never lowered, not when worth under $1), the waivers wiring (only the Go for it starter-now row moves;
  no history, no change; each team's FAAB), and the suggestion lead. Added to `OFFLINE_TESTS`.
- Page smoke (`tests/smoke.mjs`, every board): the band shows exactly when there are rows, sits above the
  Best adds list, says each dollar figure once (opened included), and a player whose bid it carries shows
  "Go for it" in his Best adds box. `tests/test_page.py`: the band with two rows, a board without, and three
  deliberate breaks that must fail (a figure twice, the bid twice, no band).

## Review notes (13–14 Dec 2026)
- Stricter than the research: "first time" is his first starter week this season whether rostered or not, for the trigger and the price. A player who ranked as a starter while rostered and is dropped later is never flagged.
- Nits left: the band's bid caps at full FAAB, not FAAB less the plan's claim; past weeks are valued as predict × chance of playing, this week as the matrix value; players on bye are left out of each week's cut.

## Go big research built: rookie mark, heir line, All in (14 Dec 2026)
Owner, 14 Dec 2026: "The go big is where you put in a lot of faab. Like really a lot… Last year there was a player
who went for over 100 fab in our league. That's go big." The research (`reports/research_go_big_tier.md`) found no
dated signal that picks the rare season-long star (best z 2.7 with 50 tests) and no support for a $100+ bid. The
owner chose: the rookie upside mark, the heir line, and a manual "all in" button.

- **Rates corrected** in `go_for_it.RATE` (above), so the row's rate line says 58%/17% (RB) and 57%/18% (WR/TE).
- **Rookie upside mark** (`go_for_it.is_rookie`, `waivers._rookie`): his first NFL season by Sleeper's `rookie_year`
  (player metadata), else the DynastyProcess draft year (own_model's `om_rookie`, the research's rookie). His row
  carries "Higher ceiling" on its line, sorts first in the band, and its price to win is the 90th percentile of the
  class claims (`price()["chase"]`, recomputed each build like the 75th; `go_for_it.price_bid`). The bid still rises
  only through `bid_value.go_for_it_bid` (starts for me now, worth $1+, capped at FAAB); otherwise the row shows the
  price line only ("Goes for about $X"). No "if others chase" figure above the 90th. Tap: "1 in 3 like him scored like
  a top starter for the rest of the season; 2 in 3 did not." (7 of 21 rookie flags, z 2.7; display, not 2-SE.)
- **Reserve-list heir line** (`go_for_it.heir_mate`, `heir_bids`, `waivers.go_for_it_market`): an RB whose key
  teammate (40%+ of the backs' carries, the one the reason names) is on a reserve list or away from the team
  (`spikes.mates_out` now marks such rows `reserve`; doubt and traded/released rows never count). Tap: "The league
  has paid up to $X for backs like this; 1 in 25 became a top-12 back." X is the top winning bid on this league's
  past RB claims made while a teammate with 40%+ of that season's earlier backs' carries was RES on nflverse's weekly
  roster that week (claim week by kickoff, as the price). The 1 in 25 is the research's league-wide count (a cited
  constant, `HEIR_RATE`). No such claim in history, or no weekly rosters: no line.
- **All in** (`go_for_it.all_in_record`, `all_in_text`): a 44px "All in?" button in each opened row. It opens the
  record and the FAAB left, e.g. "Since 2023, five claims over $63 in this league; one became a season-long
  starter." / "You have $9." / "How much is your call." It never sets or suggests an amount.
  - Counted from the claim history: winning claims on RB/WR/TE not picked in that season's league draft
    (`build_board.league_claims` now marks `drafted` from `/draft/{id}/picks`, cached), with a bid over a quarter of
    the league's `waiver_budget` (the figure the panel says), before this build's week.
  - Graded with the research's season-long starter (`go_for_it.season_starter`): from the claim week to Week 17
    (games published so far), his points ranked startable at his position (the league's cut) in at least
    max(3, half) of his team's games. Without game history the research's numbers stand (`ALL_IN_RESEARCH`).
  - Each dollar figure once on the row: a FAAB left equal to the bid reads "That bid is all the FAAB you have
    left"; a threshold already on the row reads "a quarter of the budget". Counts up to ten are words.
- **Every league member's board:** the history (heir bids, record) is computed once per build on the shared Ctx
  (`model.shared`); each team's row adds its own FAAB. A failure appends "Go for it claim record unavailable" to
  the warnings and keeps the band without the heir line and All in.

**On this league's real claim history (14 Dec 2026, Week 15 cut):** heir claims' top bid **$201** (26 claims in the
class); all-in record **five claims over $63 since 2023, one season-long starter** (Nacua 2023; Guerendo, Benson,
Marks, Shaheed not), which matches the research. Counting drafted players too would add Golden 2026 ($76, a
season-long starter), which is why drafted claims are left out.

**Tests:** `tests/test_go_for_it.py` (Rates, Rookie, Heir, AllIn, MatesReserve: rookie detection, sort first, the
90th only for a rookie who starts now, capped at FAAB, others unchanged; heir line only on an RB with a long-term
absent key teammate, X from history, point in time; record from history, drafted and under-threshold claims left
out, research fallback; words never name an amount; each figure once; each team's FAAB; soft failure; league-wide
once). Deliberate breaks checked by hand: dropping the rookie sort, the reserve check, the 90th or the drafted filter
each fail a test. `tests/smoke.mjs` + `tests/test_page.py`: the mark shows on rookie rows only, rookies sit first,
All in opens the record, is 44px, names no amount, and no dollar figure repeats; six deliberate breaks fail.


### Review (14 Dec 2026)
- **Fixed: a claim this season was graded on games not yet played.** `season_starter` cut the window at the latest
  published week, so a Week 13 claim graded in Week 15 needed 3 starts from 1 game (a sure "miss") and a Week 8 claim
  needed half of the games so far, not of the window to Week 17 (an early "hit"). Now `go_for_it.season_outcome`
  counts the whole window as scheduled: a hit once he has started enough of it, a miss once the games left can't
  get him there (or the window is over; a window under 3 games stays a miss, as the research counted Shaheed 2023),
  otherwise too early to call. Such claims are left out of the record's count and the panel adds "One more this
  season is too early to call." On this league's history the record is unchanged (five over $63, one starter).
- **Fixed: false rookies from the ID map.** Without a Sleeper `rookie_year`, the DynastyProcess draft year alone
  decided, and it dates some undrafted second-years to this year's draft (Foster, Tyus in today's file, saved only by
  their Sleeper rookie year). Sleeper's `years_exp` 1+ now rules him out.
- Checked: non-rookie bids unchanged (`price_bid` is the 75th, the same `bid_of` call); `spikes.rank` output
  identical with and without the `reserve` mark on 30 synthetic candidates; keepers appear in Sleeper's draft picks
  (`is_keeper`), so they count as drafted.
- Nits left: a draft-picks list fetched before the draft is cached empty for 7 days (claims that week count as
  undrafted); the heir test reads nflverse's roster for the claim's week, which can postdate the waiver run by a few
  days (history only).
