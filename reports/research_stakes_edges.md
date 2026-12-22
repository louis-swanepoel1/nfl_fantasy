# Stakes, not points: what seasoned managers do that the site doesn't

Research for the owner's messages of 23 Dec 2026 (as dated in `BACKLOG.md`), in order:

> "The points counting the same amount is fine. But stakes matter. Not coming in last place is a priority in a
> toilet bowl i.e. win a matchup as soon as possible. In the championship, the first win is the priority, and
> then the next one. Waivers should replicate it so. If a matchup is almost a sure loss or no waiver helps this
> week, looking one or two weeks ahead should show on waivers. That's value. [...] Your builds have been missing
> those "blind spots" where a user wants an edge and would be why they open this app."

> "This should show so for the entire season: or no pickup helps, Waivers shows the best moves for the next one
> or two weeks, with the reason."

> "On the fantasy managers content, this is also focused on the whole app and whole season. Not just playoff.
> Don't get shot sighted. Also don't just incorporate everything they say. The generate content as a job and
> aren't always right. We can use their content to identify blind spots or improve our own model and/or app"

and his correction of how the look-ahead was first framed (as a "this week is lost" block):

> "You don't understand it correctly. If there is a stand-out stash (get a player for next week), that should be
> shown. The trigger is not only for a losing week. It's more about who starts. If no player on waivers would
> start this week for me, but would next week, they can be a stash suggestion on waivers."

So: **the look-ahead is about who starts, every week of the season.** A free agent who would not start for me
this week but would next week (or the week after) is a stash suggestion on Waivers, with the reason. A losing
week is not the trigger. That is job 1. The report covers the whole season (draft and keepers, early weeks, byes,
the trade deadline, playoffs, off-season) and treats every writer's claim as a hypothesis, marked:

- **Test**: a claim our data can check; a Fable measurement before anything is built.
- **Show**: something the site already knows and doesn't say (a blind spot).
- **Have**: the site already does it.
- **Reject**: not taken, with the reason.

No code changed. Nothing here was measured; every number a job needs is named as that job's measurement.

## 1. Sources

**How they were read.** This session's network allows few hosts. "Read" = the page was opened. "Search" = only
the search engine's summary of the page was seen, because the host was blocked (espn.com, yahoo.com,
fantasypros.com, footballguys.com, rotoballer.com, 4for4.com, si.com, thescore.com, sleeper.com; reddit.com and
web.archive.org were refused too). A "Search" row must be opened and checked before a job quotes it; authors and
dates are given only where seen. No Reddit thread could be read, so these are writers, not forum posts.

### Lineups and the week's stakes
| # | Source | How | The idea in one line |
|---|---|---|---|
| 1 | Yahoo Sports, "3 tips for fantasy football playoff success" https://uk.sports.yahoo.com/news/3-tips-for-fantasy-football-playoff-success-152813421.html | Search | A clear underdog should take a few swings on high-variance players; never bench a clearly better player in a must-win. |
| 2 | Yahoo Sports, "Fact or Fluke: playoff tips" https://sports.yahoo.com/fact-or-fluke-follow-these-fantasy-playoff-tips-to-avoid-your-biases-messing-up-your-lineup-decisions-173700608.html | Search | Floor gets you to the playoffs, ceiling gets you through; you only have to beat one opponent. |
| 3 | Footballguys, "The New Reality No.253: Consistency is a Myth", 2026 https://www.footballguys.com/article/2026-the-new-reality-no253-consistency-is-myth | Search | "Consistent" players are mostly players without a ceiling. |
| 4 | Fantasy Index, "Hail Mary", 2 Dec 2025 https://fantasyindex.com/2025/12/02/viva-murillo/hail-mary | Search | How much risk to take follows where you stand in the matchup. |
| 5 | Yahoo Sports, "Make or Break: volatility in Championship Week" https://ca.sports.yahoo.com/news/fantasy-football-make-or-break-how-to-approach-volatility-in-championship-week-174034878.html | Search | Volatility is a choice in a final: pick it or avoid it by the game you face. |
| 6 | Footballguys, "Dynasty, in Theory: No One Is Good at Setting Lineups", Week 14 2026 https://www.footballguys.com/article/2026-dynasty-in-theory-week14-no-one-is-good-at-setting-lineups | Search (title only) | The sceptic's view: start/sit choices beyond the projection add little. A check on sources 1–5. |
| 7 | RotoWire, "10 common start/sit mistakes" https://apps.rotowire.com/football/article/common-fantasy-football-start-sit-mistakes-97758 | Search | Trust the number over the name. |
| 8 | The Fantasy Footballers, "Mythbusters: bye weeks, short weeks and jet lag" https://www.thefantasyfootballers.com/articles/the-fantasy-mythbusters-are-bye-weeks-short-weeks-jet-lag-significant/ (and "Flip the (game) script", "Making the most of matchups") | Search (findings not seen) | Folk rules (post-bye bump, Thursday games, travel, matchups) tested on play-by-play: a list of claims to test, whatever they found. |
| 9 | ESPN, "Five tips for Week 16", Dec 2026 https://www.espn.com/fantasy/football/story/_/id/50856885/espn-fantasy-football-how-navigate-week-16-tips-win | Search | Flex for the late game; a game-time decision needs a backup from the same or a later game; **grab next week's player a week early** with a spot you won't use; block the opponent's fill-in. |
| 10 | ESPN, Matt Bowen, "Ultimate guide to the fantasy football playoffs" https://www.espn.com/fantasy/football/story/_/id/47023923/fantasy-football-playoffs-tips-strategy-pickups | Search | A listed or late-window player sits in the flex. |
| 11 | RotoStreetJournal, 4 Aug 2023, "What is league median" https://www.rotostreetjournal.com/2023/08/04/fantasy-football-league-settings-what-is-league-median-and-why-your-league-should-implement-it/ | Search | The median game is a second result every week. No writer found says how it should change a lineup. |

### Waivers and FAAB, all season
| # | Source | How | The idea in one line |
|---|---|---|---|
| 12 | FantasyPros, Aug 2025, "FAAB waiver wire advice" https://www.fantasypros.com/2025/08/fantasy-football-strategy-faab-waiver-wire-advice | Search | Spend early (an early add helps for months); FAAB loses value weekly; keep about a quarter for the playoffs; blocking pays most late. |
| 13 | FantasyPros, Sep 2025, "Waiver wire pickups win championships" https://www.fantasypros.com/2025/09/fantasy-football-waiver-wire-pickups-win-championships/amp/ | Search | Many Week 1 adds were back on waivers by Weeks 3–4; the best Week 1 values came from small bids. |
| 14 | FantasyPros, Aug 2019, "Managing early season FAAB" https://www.fantasypros.com/2019/08/managing-early-season-faab-budget-fantasy-football | Search | Managers get burned spending big on the hot Week 1 name. (It contradicts 12: a claim to test.) |
| 15 | 4for4, 2026 preseason, "Ultimate guide to winning the waiver wire" https://www.4for4.com/2026/preseason/ultimate-guide-winning-waiver-wire-2026 | Search (title only) | A season-long waiver method; open before use. |
| 16 | RotoBaller, "Using FAAB strategically to make a playoff run" https://www.rotoballer.com/using-faab-strategically-for-the-playoffs/581508 | Search | When rivals' budgets are low a $1 bid blocks; read the budgets of the teams still playing. |
| 17 | FantasySP, "FAAB late in the season" https://fantasysp.com/news/nfl/3053756/fantasy-football-faab-budget-management-handling-your-money-late-in-the-season | Search | A bubble team plays for this week, not for weeks it may never reach. |
| 18 | CBS Sports, Dave Richard, 15 Dec 2026, "Playoff planner" https://www.cbssports.com/fantasy/football/news/fantasy-football-2026-playoff-planner-best-waiver-wire-options/ | Read | **Every pickup is tagged by the week it helps: "worth adding and speculating on for Week 16, not 15"**; before a drop ask "would another team chase him at once?" |
| 19 | CBS Sports, Dave Richard, 10 Dec 2024, "Five step plan to playoff-proof your roster" https://www.cbssports.com/fantasy/football/news/fantasy-football-playoffs-strategy-five-step-plan-to-playoff-proof-your-roster-prepare-for-championship-run | Read | Drop who you'd never start; keep a handcuff; keep-away from your next opponent (never at your lineup's cost); two DSTs, one for a later game. |
| 20 | RotoWire, KC Joyner, 11 Dec 2025, "Strategy for fantasy football playoffs" https://www.rotowire.com/football/article/strategy-for-fantasy-football-playoffs-100437 | Read | The bench is free agency; handcuff elite backs; build for upside; refresh the K/DEF list each week; bench a star in a bad matchup for a close player in a far better one. |
| 21 | NBC Sports, Gary Davenport, 22 Sep 2026, "Getting defensive: Week 3" https://www.nbcsports.com/fantasy/football/news/getting-defensive-week-3-fantasy-plays-led-by-seahawks-chiefs-top-streaming-defenses | Read | A defense is a schedule: "get in while you can" before its soft run. |
| 22 | PFF, "Best DSTs to stream", 2019 https://www.pff.com/news/fantasy-football-streaming-defenses-week-7-2019 | Search | Each stream column ends "looking ahead": next week's best matchup, unowned today. |
| 23 | NFL.com, "Streaming defenses to stash for the fantasy playoffs" https://www.nfl.com/_amp/streaming-defenses-to-stash-for-the-fantasy-playoffs-0ap3000000748779 | Search (page errored) | A second defense when it has the better later game. |
| 24 | ESPN, "Waiver wire adds: bye week fills" https://africa.espn.com/fantasy/football/story/_/id/46607981/fantasy-football-waiver-wire-adds-bye-week-fills | Search | Make the bye move a week early, before the rush. |
| 25 | Yardbarker, "Tips for navigating bye weeks" https://www.yardbarker.com/nfl/articles/fantasy_football_strategy_tips_for_navigating_bye_weeks/s1_17615_43712784 | Search | Waiver choices read the schedule weeks out; the bye fill's drop should have no later use. |
| 26 | 4for4, 2023 preseason, "How to manage bye weeks" https://www.4for4.com/2023/preseason/how-manage-2023-bye-weeks-your-fantasy-football-league | Search | Stacking byes gives up one week on purpose; their own staff split on it. |
| 27 | Footballguys, "Cutting the Cord: Week 13", 2026 https://www.footballguys.com/article/2026-cutting-the-cord-waiver-wire-drops-week13 | Search | The drop test: "in what situation will this player make my lineup?" |
| 28 | RotoBaller, 2025, "RB plan for Weeks 15–17" https://www.rotoballer.com/?p=1753756 | Search | A handcuff is the cheapest insurance. |
| 29 | 4for4, "How long to hold onto a rookie wide receiver" https://www.4for4.com/node/153922; Dynasty Nerds https://www.dynastynerds.com/?p=159254 | Search | Rookie receivers score more in the second half (11 at 10+ a game over the first 9 games, 16 over the last 8). Small samples; "countless studies" not linked. |

### Trades, keepers, draft, standing
| # | Source | How | The idea in one line |
|---|---|---|---|
| 30 | RotoWire, Steve Bulanda, 18 Nov 2023, "Trade deadline strategy" https://www.rotowire.com/football/article/trade-deadline-strategy-players-to-buy-low-sell-high-76888 | Read | Deadline buys and sells judged on the Weeks 15–17 opponents. |
| 31 | RotoWire, weekly "Trade targets: buy low & sell high", 2025 https://www.rotowire.com/football/article/fantasy-football-trade-targets-players-to-buy-low-sell-high-98269 | Search | Sell a line inflated by touchdowns before it regresses. |
| 32 | FantasyPros, Aug 2019, "A lesson in value: selling high, buying low" https://www.fantasypros.com/2019/08/lesson-in-value-selling-high-buying-low-fantasy-football | Search | Judge by usage (targets, snaps, goal-line work), not the points. |
| 33 | FantasyPros, May 2020, "Leveraging your assets as a non-contender" https://www.fantasypros.com/2020/05/navigating-the-trade-deadline-leveraging-your-assets-as-a-non-contender-fantasy-football | Search | A team that is out sells what has no value past this season. |
| 34 | Dynasty League Football, 7 Dec 2026, "Dynasty dilemma: late trade deadline" https://dynastyleaguefootball.com/2026/12/07/dynasty-dilemma-late-trade-deadline/ | Search | Late selling needs a named buyer, not a trade-block post. |
| 35 | Footballguys, "Gut Check No.483: Your team stinks, now what?", 2019 https://www.footballguys.com/article/2019-gutcheck-483-your-team-stinks | Search | Early on you are what your points say, not your record. |
| 36 | FantasyPros, Jul 2026, "Keepers guide: values for 2026 drafts" https://www.fantasypros.com/2026/07/fantasy-football-keepers-guide-values-for-2026-drafts-july/ | Search | Keeper worth = his value less the pick's; near zero means draft him instead. |
| 37 | PFF, "Fantasy football keeper value: a primer" https://www.pff.com/news/fantasy-football-keeper-value-a-primer | Search | When every team keeps players the draft pool thins: picks and replacement levels move. |
| 38 | Footballguys, "Trapping the best keeper", 2021 https://www.footballguys.com/article/2021-trapping-the-best-keeper | Search | Late-round steals are the best keepers; shop for them before the season ends. |
| 39 | Sleeper support, "Consolation bracket vs toilet bowl" https://support.sleeper.com/en/articles/2203534-consolation-bracket-vs-toilet-bowl | Search | In the toilet bowl the loser advances: leave it as early as you can. |

## 2. Each idea: claim, blind spot, have or reject

"Where" names code read for this audit (`stakes.py`, `waivers.py`, `bid_value.py`, `suggestions.py`, `future.py`,
`coming.py`, `bracket_odds.py`, `index.html`, CLAUDE.md's rules). Not run on a board.

| Season phase | Idea (sources) | Site today (where) | Mark | What follows |
|---|---|---|---|---|
| Every week | **Get next week's starter a week early** (owner; 9, 18, 22, 24, 25) | A later starter can be a Best adds row with a green week strip, but only on his average over all weeks left, with no "stash for Week N" and no reason (§3a) | **Show** (blind spot A, the owner's case) | Job 1 |
| Every week | A week is worth what its result decides | Claim / wait / skip is scored in goal odds through the win slope (`stakes.week_values`, `weigh`) | **Have**, for timing only | — |
| Every week | ...so the *choice* of add, drop and bid should follow it (owner: "stakes matter") | Rows rank on points × a flat week weight (1; playoff weeks 1.5 × chance or bracket share): `waivers` `rank`, `DropCost`, `bid_value.week_weights` | **Test** (blind spot B) | Job 2 |
| Every week | Underdog chases ceiling, favourite keeps floor (1–5) | Start/Sit: higher number wins; close calls on expected points; the range is drawn and decides nothing | **Test** (blind spot C). Source 6 says the gain may be nothing; our ledger can say | Job 3 |
| Every week | Trust the number over the name (7) | The whole site | **Have** | — |
| Every week | Bench a star in a bad matchup for a close player in a great one (20) | Matchups are priced by the lines; tested, opponent inputs add nothing on top | **Reject**: our own tests say the number already holds it | — |
| Every week | Post-bye bump, Thursday short week, travel (8) | Not inputs | **Test**, cheap: three flags on the feature store | Job 9 |
| Every week | Flex for the late game; same-game backup (9, 10) | Auto-subs with slot trades (rule 5); the Questionable line | **Have** | — |
| Every week | Median game changes the lineup (11) | A second win point in every stake (`stakes.median_slope`) | **Have**; ceiling v floor against the median rides on job 3 | — |
| Early season | Spend FAAB early (12) | Dollars a week = FAAB left ÷ weighted weeks left; Go for it prices a first-time starter | **Test**: does our bid curve under-spend in Weeks 1–4 against what early claims delivered here? | Job 8 |
| Early season | Week 1 names are overpaid (13, 14), the opposite of 12 | Go for it's measured rate: held the job 57%, season-long starter 18% | **Test**, same data: the rate by week of season | Job 8 |
| Early season | You are your points, not your record (35) | League odds simulate from our projections | **Have** | — |
| Early–mid | Rookie receivers rise in the second half (29) | Rookie mark on Go for it; triggered recency; no rookie × week-of-season input | **Test**: rookie WR/TE residuals by week in the walk-forward files | Job 7 |
| Byes | Make the bye move a week early (24, 25) | Future weeks shows the need; nothing says "claim him now for Week 9" | **Show**: the same row as the owner's case | Job 1 |
| Byes | Stack byes, punt one week (26) | — | **Reject**: a draft-day gamble their own staff split on; add and drop costs already price each week's hole | — |
| All season | Next week's DEF or K a week early; two DSTs (19, 21–23) | A switch is valued from its first playable week; the contest rate is measured by run (DEF 51% main run, 14% others) but no advice picks the quiet run | **Show** (blind spot D): our own number, unused | Job 4 |
| All season | Keep-away; "would another team chase him?" (9, 18, 19) | Block moves, this week's opponent only | **Test**: this week's base rate was 12 of 1,198 drops, so next week's is likely nothing | Job 10 |
| All season | Read rivals' budgets; $1 blocks (16) | League FAAB fold; a block is 0 when "they can't pay" | **Show** | Job 5 |
| All season | Handcuffs (19, 20, 28) | Good stashes (≤ 5, "14.1 a week if he sits"), RB heir pricing | **Have**; my own lead's backup isn't marked | Job 11 |
| All season | The bench is for the games left; drop test (20, 27) | `DropCost`; QB bar | **Have** | — |
| Late | Keep a quarter of FAAB for the playoffs (12) | — | **Reject as a rule**: a fixed reserve ignores what the money buys; job 8 checks our curve | — |
| Deadline | Sell touchdown-inflated lines, buy usage (31, 32) | The model is built on usage; buy-low/sell-high marks left with the expert ranks (5 Dec). Our own gap (our number v his points to date) is never shown | **Test**, then **Show** | Job 6 |
| Deadline | Trade for the Weeks 15–17 schedule (30) | Shown, not priced (owner's rule) | **Reject** the schedule part (the lines price matchups; an opponent rank five weeks out is noise) | — |
| Deadline | Out of it: sell for next year (33, 34, 38) | Keeper surplus and pick market exist; nothing changes for a team near 0% in the regular season | **Show** (blind spot E) | Job 12 |
| Playoffs | Toilet bowl: get out early (39; owner) | Bracket shares; place games and byes weigh 0 | **Have**, with the gap in §3b | Job 2 |
| Keepers / draft | Keeper worth = value less the pick (36) | Option value over replacement and pick (`keepers.option_value`) | **Have**, further than the writers go | — |
| Keepers / draft | Others' keepers thin the pool (37) | Not read in this audit | **Check**, then Test or Have | Job 13 |
| Off-season | Shop for cheap keepers before the season ends (38) | Keeper stashes fold, Get a pick | **Have** | — |

## 3. The owner's case

### (a) The stash for next week: who starts, every week
**The rule (owner).** A free agent who would not start for me this week but would start next week, or the week
after, is a stash suggestion on Waivers, with the reason. Any week of the season, winning or losing.

**What exists.**
- `importance.weeks` holds, per row and week, whether he'd be in my best lineup (`starts`) and the points he
  adds (`waivers.start_week_gain`: a bye, a certain absence, or a starter beaten on the priced weekly values).
  `waivers.weeks_in_lineup` draws it as the green week strip on Best adds.
- A row is a target when `plays_for_me`: his start-week points, averaged over **all** weighted weeks from his
  first playable week, reach 0.5 a week. So a later starter can already be a Best adds row.
- Go for it says "Starts for you from Week 16; bid $7". `suggestions.from_later_week` says "+1.0 a week from Week
  14", but only when the claim can't land before his game or he is on bye this week.
- Good stashes are backups who start only if a lead is hurt; Keeper stashes are for next season; Players to
  gamble on are roles that may open. None is "he starts for me next week on what we know today".

**Where it falls short.**
1. **The stand-out one-week stash is averaged away.** A receiver worth +3.5 in Week 9 only (my starter's bye)
   reads 3.5 over eight weeks = 0.44 a week, under the 0.5 bar: no row at all. The best bye cover is the case
   the bar removes.
2. **No row says it is a stash, or for which week.** A next-week starter sits in Best adds ranked by dollars over
   the whole rest of season, under rows that start now; the strip shows a green block but the words don't.
3. **No reason.** `start_week_gain` knows why he starts that week (a hole, or whom he beats) and drops it. The
   third reason the owner names, a role opening or a better game, is in next week's number
   (`ctx.next_values`: our model on that game) but nothing says which.
4. **The plan carries one QB/RB/WR/TE step** (`plan_top`: worth most in dollars). A stash for next week is
   rarely it, so it never reaches Your moves or the suggestions under the hero.
5. **The drop is priced as if he started now** only when he does; that part is right. But the drop list can name
   a player who starts for me *this* week when the stash doesn't: the claim should then wait for the run after
   that player's game (`stakes.weigh` already prices the wait) or use a bench drop.

**What to build (job 1): "Stash for next week" rows.**
- **Who:** a free agent (QB/RB/WR/TE; K and DEF are job 4) with `starts` false this week (or no game I can use
  him in) and `starts` true in week + 1 or week + 2, by rule 8's own start test, never a second lineup method.
- **Stand-out:** his gain in *that* week, net of his drop, not the season average. The bar is the owner's call:
  rule 8's 0.5 points in that week, or a higher "stand-out" bar derived from how often a next-week starter at a
  given gain did out-score the man he replaced (a Fable measurement on the wide ledger).
- **The reason, one of three, from the board:** a hole ("Olave's bye"; a certain absence); a starter beaten
  ("over Dobbins"), with what moved his number when the Effect chips have it (a teammate out, the game's total);
  his own game ("@ARI, team total 27.5").
- **Words:** "Stash Shaheed for Week 9: starts for Olave (bye), +3.5. Bid $2." ≤ 140 characters, last names.
- **Where:** in Best adds, right after the rows that start now, marked "Stash · W9", at most 3; the best one is a
  plan step after the this-week step and may be one of the 3 suggestions. When no free agent starts for me this
  week, the stash rows lead Best adds: that is the owner's sentence exactly.
- **Drop:** `DropCost` as today; never a player who starts for me this week or in the stash's week; if the only
  drop plays this week, the claim waits for the run after his game and says so.
- **Unchanged:** a row that starts now stays an ordinary Best add; nobody's number moves.

**Then the stakes on top (small, job 6b).** When this week is decided (`stakes.decided`) or no pickup helps,
"No pickup can save this week" stops being a dead end: it names the stash and next week's game ("Week 8 is gone.
Shaheed starts for you in Week 9 vs Bob."). The trigger for the stash itself stays who starts.

### (b) Stakes: this week first, by bracket, and where `playoff_goal_weeks` stops
**Does.** In playoff weeks every waiver value is `goal_avg`: a weighted mean over the weeks left, a week's weight
1.5 × (title weight × the chance I play a title-path game then + avoid-last weight × the chance I play a
last-place game then). A bye, a place game and a finished season weigh 0, and this week's starter is never a
drop. For a team with a live game that is "first win first, then the next".

**Stops short.**
1. **The weight is the chance of playing the game, not the chance a point changes it.** A toilet-bowl team 8% to
   win this week weighs this week 1 and next week 0.92; this week still leads. `stakes.week_values` holds the
   right number per week (chance of playing × win slope × what the game moves) but only claim / wait / skip
   reads it.
2. **A heavy favourite's bid still pays for this week** as if a point could move it.
3. **"This week's starter is the last drop for any add"** (`DropCost(playoff=True)`) blocks a stash for next
   week's game in a week that is already gone.
4. **The regular season has no stake weight at all:** every week counts 1, whether it is 50–50 with the playoffs
   on it or 97–3. Stage 9's per-team weight covers Weeks 15–17 only.

One rule would serve all four: a week's weight in rows, drops and bids = its stake a point
(`stakes.week_values[w]["utility"]`, an even live week = 1), every week. That is job 2; it needs measuring first.

## 4. Ranked job plan

Order follows the backlog rule (chance of helping against time). Opus builds from a settled rule; Fable measures
first. Decision-logic jobs get an independent reviewer; page-only jobs the chief of staff. A **Test** job that
measures level or worse is recorded in `reports/` and dropped.

### Waivers
| Rank | Job | What the user sees | Files | Rule | Test that proves it | Size | Model | Owner |
|---|---|---|---|---|---|---|---|---|
| 1 | **Stash for next week** | §3a: "Stash Shaheed for Week 9: starts for Olave (bye), +3.5. Bid $2.", in Best adds, the plan and the suggestions | `waivers.py` (`start_week_gain` keeps the cause; a stash test beside `plays_for_me`; `build_plan` step), `suggestions.py`, `index.html` | §3a | Synthetic boards in Weeks 3, 9 and 15, at 20% and 90% to win: not a starter now, +3.5 next week on a bye → a stash row with that reason, though his season average is under 0.5; starts now → an ordinary row, never a stash; week + 3 only → none; the drop never starts this week or the stash's week; words capped; each reason reachable; removing the per-week test fails | M | Opus + reviewer | **Yes, one number**: the stand-out bar (0.5 in that week now, or have Fable derive it) |
| 2 | **Stake a point** | Nothing new on screen: adds, drops and bids follow what each week decides | `scripts/dev/` replay, then `bid_value.week_weights`, `playoff_weight.py`, `waivers.DropCost` | §3b | Fable: on saved boards (2026 Weeks 6–16, 12 teams) how often the top add, cheapest drop and bid change, and goal odds gained by the exact counterfactual. Then the build: a sure-loss toilet-bowl week ranks next week's add first; a title-bracket one doesn't; an even week is unchanged | M + M | Fable, then Opus + reviewer | **Yes**: on only after the numbers; it absorbs his Stage 9 "per-team weight" |
| 4 | **Next week's DEF or K at the quiet run** | "Week 9's DEF now: Denver vs LV. Contested 14% at this run, 51% on Wednesday." | `waivers.py` (K/DEF plan, `second_choice`), `suggestions.py` | Job 1's rule for K/DEF: my unit kept this week, a free agent beats it next week by the switch's bar, a bench drop under the gain, claimed at the first non-main run | The claim moves to the quiet run with both rates in its words; no passing drop → no card; "never a stream without a drop" still fails when broken | S–M | Opus + reviewer | No |
| 5 | **Who can outbid me** | Only when it changes the bid: "Only 2 teams hold more than $12." | `bid_value.py`, `waivers.py`, `index.html` | A bid never exceeds the largest FAAB among teams that can use him + 1 | Every rival under $5: a $20 worth bids $6. First check `bid_value` doesn't already cap on rivals' money (not seen in this audit) | S | Opus + reviewer | No |
| 8 | **Early or late money** | Nothing, unless it moves bids | `scripts/dev/`, this league's claims 2023–26 | Sources 12 and 13 disagree; our data decides: points delivered per dollar and the hold rate of a first-time starter, by week of season | Registered before scoring; the adoption rules | M | Fable | Only if it changes bids |
| 10 | **Block next week's opponent** | A Block mark naming next week's opponent | `block_value.py` | Today's formula on week + 1 | Fable: 2023–26 drops started against the dropper the *following* week; build only above zero | S (+ M) | Fable | Only if above zero |
| 11 | **My own lead's backup first** | "Your Irving's backup" leads Good stashes | `good_stash.py` | Equal value × chance: my lead's backup first | Synthetic roster with and without the lead | S | Opus, chief reviews | No |

### Start/Sit and This week
| Rank | Job | What the user sees | Files | Rule | Test | Size | Model | Owner |
|---|---|---|---|---|---|---|---|---|
| 3 | **Ceiling or floor** | On a close call only: "34% to win: Williams' ceiling (24 v 19) wins more often." Same against the median | `start_sit.py`, `model` close calls, `sim.py`, `index.html` | Between two players inside the close-call bar, the matchup simulation's win chance with each decides, said only over a measured minimum | Fable first, on the ledger's graded matchups: are our ranges good enough to rank two close players, and how many wins a season is it? Source 6 says about none; if so, drop. Then: equal medians, different ranges, flip between a 25% and a 75% board | L | Fable, then Opus + reviewer | **Yes**: it lights the lower number green; today "higher number wins" |
| 6b | **A decided week points forward** | "Week 8 is gone. Shaheed starts for you in Week 9 vs Bob." in place of "No pickup can save this week"; the hero adds "Next: Week 9 vs Bob, 46% to win" | `suggestions.py` (`waivers_plan`), `index.html` | Only decided or settled; names job 1's stash when there is one; never what losing means (owner, 16 Dec) | Page and unit tests: the states, with and without a stash, a dead next week | S | Opus, chief reviews | No |
| 9 | **Folk rules** | Nothing, unless one passes | feature store, `own_model_exp.py` | Post-bye game, Thursday short week, long travel: one pre-registered flag each | Rolling origin 2021–26, the sound path | S each | Fable | No |

### Trades and Keepers
| Rank | Job | What the user sees | Files | Rule | Test | Size | Model | Owner |
|---|---|---|---|---|---|---|---|---|
| 6 | **Running hot or cold, on our numbers** | Trades: "Scoring 4.1 a game over our number since Week 4" on a player to sell; the reverse to buy | ledger, `trade_tools.py`, `index.html` | Sources 31–32 as a claim: does a player's gap to our number close over his next 4 games? | Fable on the wide ledger and nflverse rows; if the gap doesn't close our way, no mark | M | Fable, then Opus | No |
| 7 | **Rookie second half** | Nothing on screen; a model input if real | walk-forward files, `blend_model.py` | Rookie WR/TE × weeks into his season, light penalty | Residuals by week first; then the sound path | M | Fable | No (sound path is his standing rule) |
| 12 | **Out of it: play for next year** | Near 0% for the playoffs and for last place: Waivers leads with Keeper stashes, Trades with "Sell: no keeper value; contenders who gain most" | `waivers.py` (order), `trades.py`, `trade_tools.py`, `index.html` | The regular-season twin of "an eliminated team bids only for keeper value"; reads Sleeper's trade deadline live | 0.5% / 1% leads with stashes; 20% doesn't; past the deadline no sell line | M | Opus + reviewer | **Yes**: the cut, and whether the site should say "sell" |
| 13 | **Keepers thin the draft pool** | Keeper verdicts that don't shift when the league's keepers are known | `keepers.py`, `draft_board.py` | Replacement level and pick value with every team's likely keepers removed | Read the code first (unread here); Fable: 2024–26 drafts, pick value with and without kept players | S check, M | Fable | No |

### Future lineups and League
| Rank | Job | What the user sees | Files | Rule | Test | Size | Model | Owner |
|---|---|---|---|---|---|---|---|---|
| 6c | **Each week names its game and its stash** | A week tab's top line: "vs Bob · 46% to win"; a hole names job 1's stash for that week | `future.py`, `index.html` | Display, from `league_odds.swing` and job 1's rows; no per-week "must-win" (owner, 30 Nov) | Page test | S | Opus, chief reviews | No |
| 14 | **Grade the advice in stakes** (ours only) | A weekly line for the chief of staff's memo: did advised claims and stashes deliver what they promised, by kind (this week, stash, K/DEF, block)? | `nerd_report.py`, `grade_ledger.py`, wide ledger `plan_n` | Promised points and Δ odds against the realised points of add and drop; for a stash, did he start and out-score the man he replaced? | Frozen ledger week; never on a board | M | Fable | No |

**Rejected, with why:** bench a star for a matchup (our tests: the lines already price it); stack byes; a fixed
25% FAAB reserve; pricing the Weeks 15–17 opponents (owner's rule: shown, not priced); the flex-for-late-game tip
and a "roster clogger" mark (auto-subs and the drop list already do both); what losing a toilet-bowl game means
on the matchup card (owner, 16 Dec: title only).

## 5. The three biggest blind spots
1. **Next week's starter is invisible today.** The board knows, per free agent and week, whether he'd start for
   me and why, then averages it over the season and drops the reason. The best one-week stash falls under the
   bar (job 1).
2. **Stakes decide when to claim, not whom to claim, drop or pay for.** The win slope lives in
   `stakes.week_values`; ranking, drop cost and bids read a flat weight all season (job 2).
3. **Numbers we hold go unused where a manager wants the edge:** the range on a close call (job 3), the contest
   rate by run for next week's K/DEF (job 4), rivals' money beside a bid (job 5), our gap to a player's points
   in a trade (job 6).

## 6. Owner's decisions
- Job 1: the stand-out bar: 0.5 points in that week (rule 8's number) or have Fable derive it.
- Job 2: switch stake-a-point on after its numbers (it replaces 1.5 × and the Stage 9 per-team weight).
- Job 3: may advice light the lower number when the matchup calls for ceiling or floor?
- Job 12: should the site tell a team that is out to sell, and at what odds is a team "out"?
- Jobs 8 and 10: only if their measurements would change a bid or add a mark.
