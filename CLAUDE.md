# Fantasy Coach

A phone-first helper for my Sleeper fantasy league. It reads league and NFL data, ranks my players, and flags the risks behind start/sit, waiver and trade calls. It never changes my lineup (Sleeper's API is read-only).

- **Full rules and evidence:** `reports/rules_detail.md`, archived 27 Nov 2026. Read a section there only when the task needs it.
- **Open requests in priority order:** `BACKLOG.md`.

## League
Read live settings from Sleeper (`roster_positions`, `scoring_settings`); never hard-code them.
- **Format:** 12 teams, full PPR.
- **Lineup:** QB, RB, WR, WR, TE, FLEX, FLEX, K, DEF, with 4 bench spots and 1 IR slot.
- **Kickers:** distance-weighted.
- **Waivers:** FAAB with a $250 budget, and **daily waivers**:
  - Every add is a claim at the 07:00 Pacific run (17:06 SAST), until the week's last game.
  - On a player's game day, after that day's run, he's a free add until his kickoff.
  - A pickup who can't be added before his game this week kicks off is compared with his drop from next week, and doesn't "start this week" (`waivers.helps_this_week`).
- **Median game:** on (`league_average_match`).
- **Playoffs:** Weeks 15–17, top 6, reseeded.
- **Toilet bowl:** seeds 7–12 play a bracket where the loser advances.
  - Week 15: 7 v 10 and 8 v 9. The two worst records (11 and 12) get byes.
  - The loser of the Week 17 toilet-bowl final finishes last.
  - Sleeper records that game's loser as `w`.
- **Keepers:** two a team, from 2027. A player can be kept at most two seasons in a row, and the limit follows him across teams.
  - His cost is the round before the one he was drafted (or kept) in. That round survives drops and pickups.
  - Undrafted players cost round 7. First-rounders can't be kept.
  - Without his round's pick (traded away), he can't be kept, unless I trade back for that pick.
  - K and DEF are never keepers. "Keep nobody" is a valid verdict when nobody beats his pick cost.
  - Young WR and TE are valued on a prospect model (`keepers_fit.py prospect`, `reports/keepers_prospect.md`): draft capital, team scoring, role trend and opportunity share (targets + carries of the team's, season and last 4; added 28 Nov 2026, `reports/research_2026_11_28.md`). It's adopted on error in points above replacement, the unit keeper value uses.
  - **WR also uses its FantasyPros dynasty rank and the off-season context** (Dec 2026, `reports/research_prospects_2026_12.md`, 2-SE path).
    - Inputs: dynasty rank within position, from the latest scrape at most 45 days old (history in `data/training/dyn_ranks.json.gz`); vacated team targets; same-position rookies drafted in the top 100; a team change.
    - Held out 2022–25: +9.3% (z 2.2), every season. The keeper error falls 4.45 → 4.11 (carryover 5.46), and draft capital's weight falls again.
    - Unknown inputs read their training mean (`fill`), so in season the off-season inputs sit at the mean until `keepers.set_prospect_offseason` runs.
    - RB with the dynasty rank is only level with the carryover, and TE is worse; both are unchanged. The usage trend, healthy-game share, efficiency, rookie-page rank and QB context added nothing.
  - **Keeper count** (owner, 2 Dec 2026: "Other teams have keepers ... Add a count of keeper values"; `keepers.team_keepers`, one function, once a build): per team in `keepers.league[]`, the players worth more than their pick who can be kept, the best two with the round each uses, the picks they need, hold and can spare. A team with three or more is a seller: `keepers.surplus[]` lists its third and later, with the cheapest fair pick offer for me on next-season terms only (`trades.keeper_market`, `KEEPER_BASIS`: keeper value over the pick, picks at chart value, FAAB 0, rest of season 0).
    - **A pick a team needs is not for sale:** under Get a pick, a holder that needs its only pick in the round for one of its own best two keepers is marked "needs it for <player>" and ranks last; the rest are "spare". A pick-back suggestion names only holders who can spare it; when none can, there is no suggestion and the verdict says "No team can spare a 6th for X: keep ...".
- **Config:** `config.json` holds the league id, my roster id (11, "Questionable at Best") and my `goals` weights.

## The objective and the model
- **The objective is the fantasy points actually scored** (league scoring on Sleeper's stat lines). Every fit and test minimises error against them.
- **Everything uses our own model, always (owner's standing rule, 30 Nov 2026).** Every position, every view, every number on the page comes from `scripts/own_model.py` (no Sleeper input). The goal is the best model possible: where ours trails, the fix is to improve ours, never to fall back to Sleeper's.
  - The decision matrix that uses Sleeper's projection (`scripts/matrix.py`) and Sleeper's projection itself are benchmarks only.
  - `data/own_switch.json` has every position on. QB, WR, TE, K and DEF pass `own_model.switch_verdict` (K since 1 Dec: +0.10% vs the matrix after the kicker inputs); RB (−0.63% vs the matrix pooled, +2.2% on 2026; it fails only the 0.5% pooled-loss limit) is on by the owner's rule while research closes the gap.
  - Where Sleeper's projection is 3+ points above ours, only ~36–41% score under our median at TE, WR and RB alike (`reports/te_totals.md`): an input gap at every position, not a TE one. TE-only component changes tested worse.
  - It isn't shrinkage (28 Nov 2026, `reports/research_2026_11_28.md`): our median is calibrated at the top of the range, high-usage players included. Weaker shrinkage, tiered or top-range offsets and level inputs (13 variants) were dropped. The gap is information we lack (news, roles, preseason expectations).
  - **Expert ranks are an input** (29 Nov 2026, `reports/research_2026_11_29.md`, `scripts/ecr_hist.py`): FantasyPros weekly, rest-of-season and preseason rank within position, from the latest scrape dated before his game's date. Weekly is the one that counts; the week's-first-kickoff version is much weaker, so freshness matters.
    - RB and WR use all three, TE weekly (chosen rolling-origin). Gain over 2021–26: RB +1.5%, WR +1.3%, TE +0.9% (z 3.6–5.7, 2-SE path, every season level or better). Our model vs Sleeper went from +1.3% to +2.2%.
    - QB, K and DEF gained nothing; no ranks there. A row with no usable scrape runs on the model without them (`own_model.NEEDS`).
    - Big seasons: the over-performers' late residual falls only 5.8 → 5.5. JSN and Puka don't move up. Most of that gap is still unexplained.
    - Next Gen Stats (separation, air-yard share, YAC over expected, rush yards over expected) and route share (participation, 2021–25) added nothing on top. Route share is dormant until nflverse publishes 2026 participation (`route_share.py available`).
  - **Matchups are priced by the lines** (30 Nov 2026, `reports/research_2026_11_30.md`).
    - Before game information, a defense's effect on a QB has a true SD of 2.1 points. The implied total and spread take it to 1.1, and our inputs to 0.6 (QB residual SD 10.2). On top of the lines, the opponent inputs gain 0.00%.
    - Play-by-play defensive rates (`scripts/def_rates.py`: EPA, success, YPA, explosives, TD/INT, pressure, rushing, targets by position, red zone), allowed-over-projection, multiplicative forms, defensive absences and weaker shrinkage in `qb_proj`: 207 tests, best +0.16% (z 1.4). None adopted.
    - The RB gap to the matrix sits in returners, backups and teammate-out rows: role news. Depth-chart moves and shares with a returning back didn't close it.
  - **Kicker: points a try and implied squared** (Dec 2026, `reports/research_k_2026_12.md`, `own_model.add_k`). K inputs add `om_k_ppa`, expected points a field-goal try: the team's distance mix (its 50+ share half the kicker's own) × his make chance by distance (league logistic curve + his shrunk skill) × the league's 3/4/5 and −1, from nflverse's distance lists. They also add `om_k_imp2`, implied points squared: kicker points flatten at high totals as TDs replace field goals.
    - Sound path: +0.44% (z 2.5), wins or ties every season. K vs the matrix: −0.35% → +0.10% (z 0.35), so it now passes `switch_verdict`.
    - Level or worse, on its own and on top: drive and stall-rate models (play-by-play), 4th-down choices, weather or dome × distance, opponent red zone, XP volume, new kickers.
  - **Injury news is an input** (1 Dec 2026, `reports/research_2026_12_01.md`, `scripts/news.py`). The free, dated sources are nflverse injury reports (final practice and status, by week) and nflverse weekly rosters (reserve list, designated to return, inactive). ESPN, RotoWire, RotoBaller, CBS, NFL.com, PFR, Reddit and the archive are blocked here, and Sleeper's news fields keep no history.
    - Returners are two groups that one flag mixed. Those back from an injury (on a report or a reserve list during the absence) beat our projection: RB listed starters 11.3 vs 8.8. Those absent with no injury listing (healthy scratches, depth players) fall short.
    - `nw_r_inj` and `nw_r_inj × om_shr` are RB and WR inputs, adopted on the sound path: RB +0.08%, WR +0.15% (z 2.8); on returners RB +2.5%, WR +1.6%. TE gains nothing, so it doesn't use them. The RB gap to the matrix goes from −1.21% to −1.13%, and on returners from −8.7% to −6.0%.
    - Point-in-time: only earlier weeks' rosters are read; this week's status comes from the row (nflverse report, or Sleeper's live status before it). Without news for a season the inputs are 0.
    - Tested and dropped (all within ±0.15%): practice path, reserve list, designated to return, return-week status, injury type, 4+ games missed, this week's report for everyone, the game he left hurt, a teammate returning or listed Questionable, pre-absence shares and expert ranks. Knowing game-day inactives would gain nothing either (+0.0%). A return ramp (owner, 1 Dec, on Etienne) is in the data only in game 1 (a back's carry share is 83% of his old level, then back to it); in games 2–5 we don't under-rate returners, and ramp inputs (share and snap gaps, ÷ games since return, points gap) are worse at RB (−0.06% to −0.13%), none adopted (`reports/research_return_ramp.md`).
    - The ledger now records Sleeper's news fields on every change (`news` in `signals_week_*.json`, `ledger.news_before`), so they become testable.
  - **RB backups are ranked by the experts' view of the backfield** (Dec 2026, `reports/research_rb_2026_12.md`, `scripts/research_rb.py`). The RB gap was backups, and it was ranking, not level: our backups are calibrated in every role (an ex-post role offset closes 0% of it), but ordered worse than the matrix (rank correlation 0.552 vs 0.576).
    - Two RB inputs, adopted on the sound path: `om_rb_esh` (his share of his team's backs' 1/weekly expert rank; `NEEDS`, as the ranks) and `om_b_snap_jump` (last game's snap share minus the 3 before, 0 for a returner). RB +0.48% (z 3.2, every season), backups +0.68%; full check with rows rebuilt. RB vs the matrix −1.13% → −0.63%.
    - Tested and dropped: role offsets and tiers, RB1 Questionable/limited or chance of missing × shares, team and head-coach RB1 share (2020+), carry-share volatility, pass-down role (targets per touch, third-down and two-minute share from play by play), separate RB1/backup fits (−1.2%), a two-stage role × points model (−2.5%). K: median offsets and ridge strength, nothing.
  - **Written news is collected, not used** (1 Dec 2026, `reports/research_news_text.md`, `scripts/news_text.py`).
    - The unlocked news hosts have no usable history: ESPN's player feed keeps the latest 25–48 items, and the others keep only the latest. Their terms (RotoWire, NBC/Rotoworld, NFL.com, ESPN/Disney) bar automated collection, so they aren't scraped.
    - The collector polls Sleeper's player news feed (`api.sleeper.app/players/nfl/{id}/news`, the latest 10) only for players whose `news_updated` moved, at most 200 a build at 4 calls a second.
    - Readable phrase rules, applied per clause about the player, turn each item into signals: role (lead, start, split, limited, promoted, demoted, no_start), availability (out, doubtful, questionable, return), practice, hurt and recap.
    - The ledger keeps the signals with the time we first saw them (`news_text`; never the text), and `news_text.features` reads them point-in-time.
    - No weight until tested. The first useful test is about 24 recorded weeks out, at the end of 2027: the RB-backup gap (2.8%) at 2 SE.
    - Wired: `news_text.live` runs in `features.live_signals` (its own try/except) and `write_signals` keeps `news_text`.
  - **DEF vs a new starter:** a career backup or late pick (under 16 starts, pick 101+ or undrafted) making his first start for the opponent adds about +1.8 DEF points (`def_nq_late`, own_model DEF input; ex post +1.9, INTs z 3.1). High picks and veterans add nothing.
- **Our own indicators (owner, 2 Dec 2026: "we've been making use of all the general stats/derivations, but need to add our own or even replace general ones with those we create").** General stats (target share, snap share, published advanced stats) are a starting point. We build indicators from raw data (play by play, snaps, depth charts, lines) and test each as an addition and as a replacement for the general stat it refines. The list, ranked, is `BACKLOG.md` §3 "Own-built indicators"; adoption follows the usual rules.
- **Recent games matter most.** Players have good and bad spells; follow a hot or cold patch only as far as the data shows it lasts.
  - Usage persists (RB half-life about 2 games). Points barely do.
- **Median, not mean,** at QB/RB/WR/TE, because we're graded on MAE.
  - **The median shift never reverses** (owner, 2 Dec 2026: "Do the interp"; `own_model.CALIB_MODE = "interp"`, `reports/research_offsets.md`). The shift from mean to median is fitted by projection level and joined by straight lines between band centres, not flat steps, so a higher projection is never published lower. Reversals 2021–26: 7,464 → 85. Sound path: all positions +0.07% (z 1.93), TE +0.23% (z 2.0); no position, 2026 or targeted row worse than z −1. "Isotonic" is worse at QB, RB and WR.
  - Sums use the mean (`mean_pts`): team totals, win %, ranges, league odds.
  - League odds pick each team's best lineup on the raw chance of playing (an Out, Doubtful or reserve-list player counts half in later weeks there, unlike the return curve used everywhere else: `BACKLOG.md`, round B second wave). The learned share of ruled-out starters that managers still start (`lineup_dnp_factor`) applies only to lineups set in Sleeper before kickoff. A starter whose game has kicked off is locked: points so far plus the unplayed share of his range by the clock, nothing more if he's ruled out; points already scored count whether or not he has a projection.
- **Value** = chance of playing × value if he plays.
  - The chance of playing is learned from 2020+ injury reports, depth charts and practice.
  - Once a player is confirmed active, use his healthy value.
  - **Ruled out before missing a game** (1 Dec 2026, `reports/returns.md`, `returns.absence`, `returns_fit.py zero`). A player who played his team's last game and is Out or Doubtful (the week's report, or Sleeper) has a return curve: the chance he is back by his team's j-th game, by status, position and body part. Out: about a quarter back by the next game, four in five by the fourth (fitted curve; raw 28% and 78%). A coach's decision or other non-injury listing is not an absence.
    - **One absence rule on every card, any position** (`waivers.priced_ros`, called from `model.build_board`): the curve where a state exists, else the same curve by status alone (QB, K, no id match), counted from his team's next game if he has already played this week's. This week stays our mean × his chance of playing. His card, drops, bids, free-agent targets and trades read the same priced weeks (`ros.p_back`, `ros.before_returns`, `ros.absence_rule`) and never scale them again.
    - **Later weeks read the card's priced number** (2 Dec 2026, `future.week_lineup`, `coming.classify`): `ros.weekly`, chance × value, never priced twice and never zeroed while the chance is above 0; each week's lineup is chosen on it with `lineup.py`, like This week. Coming weeks counts a need only for a certain absence (bye, IR or reserve, a chance of about 0). This week follows This week's lineup: only a player hurt in his last game and not ruled on (`model.hurt_pending`) is in doubt; a plain Out or Doubtful is missing. A starter in doubt is its own sentence with his position and chance ("In doubt: Watson (WR, 49% to play Week 13)") and shows his chance in Future lineups; he is never a need (`coming.P_BACK_AVAILABLE` sets only whether the chance is named). A hole suggestion names only certainties ("can't play").
    - Adopted on rest-of-season points, rolling origin 2021–26: error 3.13 against 4.49 for counting every week (z 11.5, all six seasons). Level with "half" (z 0.1). Questionable is not an absence (69% play that week).
    - On a reserve list, suspended or not with the team, with no game missed: later weeks count 0. The measured curve (18% back by the fourth game, 53% by the eighth) loses to 0 on points (z −1.5), so it is fitted and not used.
    - The cells for 1+ games missed are unchanged. Tested and dropped: fitting a player listed Out and put on a reserve list the same week as a reserve-list player (truer on the chance of being back, 5% worse on points, z −6.8).
  - **Hurt in the game just played** (owner, 1 Dec 2026: "Strange suffered a concussion. If he can get through the protocol, he can play this week"; `reports/returns.md`, `returns.report_pending`). He played his team's latest game, Sleeper now says Out or Doubtful, and the coming game's report hasn't ruled (no game status for his team on that week's nflverse report, and more than 24 hours before kickoff). That status is left over from the game, not a ruling.
    - Fitted on players who left their last game early and are on the next report, practice-only listings included (1,259 cases): 46% play the next game, 67% are back by the one after. Concussions: 33% and 68%.
    - **This week's chance is the family's, for every injury and position the fit's table serves** (2 Dec 2026, `reports/returns.md` "This week's chance"; `matrix.hurt_this_week`, live only, the row carries `p_basis: "hurt"`). The table sits in `data/returns_params.json` (`returns_fit.py hurt-served`), not in code: ten injury groups, QB, RB, WR and TE; kickers aren't served.
      - **Adopted on calibration, not on points**, a stated exception to "How a change is adopted". Brier 0.463 → 0.246 (z +15.4, all six seasons, 2026 z +4.8). On this week's absolute error it is worse (−21.8%, z −4.8): under absolute error the best number for a chance under a half is 0. The chance of playing is a probability everywhere else (Value = chance × value if he plays), so it is graded as one.
      - The family barely tells injuries apart (42–48% said, 33–72% played) and runs high for QBs (40% said, 27% played).
      - **Later weeks:** concussions follow the family (chosen after seeing the body-part table; pooled z −0.13, 2026 z −0.21). Every other injury keeps the Out curve (the family loses there on points, −10.4%, z −5.0), joined so the chance of being back never falls (−0.5%, z −0.9; TE −4.0%, z −3.6: watch it).
      - **He is in doubt, not out** (`model.hurt_pending`: `p_basis` "hurt", chance above 0; one rule for any chance and position). The lineup ranks him on expected points, rule 5 plans for him as for a Questionable starter, and he is nobody's sound sub or manual backup. The page says his chance and "listed Out, not ruled on yet", never "is out": cards, lineup rows ("Listed Out" in the in-doubt colour) and Players to gamble on (`waivers.hurt_pending_ids`, `spikes.mates_out`).
      - **A starting QB in this state** is priced as his team's starter at the family's chance, uncapped (`qb_context.out_starter`, the anchor `model.qb_ros` uses); a backup keeps a backup's value and cap. His receivers still read the fill-in. Evidence is thin and in sample: 40 starters, 38% played the next game (the family says 40%), 13.7 points against a 14.7 level.
    - Once the report lists or clears him, the rules above apply.
  - **Later weeks are counted at what players deliver** (2 Dec 2026, `reports/research_delivery.md`, `scripts/delivery.py`). Players score a falling share of a later-week number because they miss games; when they play they score at the published level. One pooled factor by weeks ahead: 0.919, 0.896, 0.875, 0.854, then 0.847 five weeks out and beyond, for QB, RB, WR, TE and K; a DEF counts in full; this week is never scaled. Adopted on both paths: squared error +3.0% (z about 6 with team-season clusters), all six seasons. Position, state and returner cells rank players worse and are not served.
    - **One place, beside the absence rule** (`waivers.priced_ros` = `absence_ros`, then `waivers.delivered`): every card's `ros.weekly` is delivered, with `ros.weekly_if_plays` and `ros.delivery` beside it; `value` and `playoff_avg` are delivered, `value_if_plays` and `playoff_avg_if_plays` are not. Waiver gains, drop costs, stakes' later weeks and trades read the delivered weeks; the K/DEF block and Second look go through the same function.
    - **Never on the return curve:** a card priced for an absence keeps that pricing and gets no factor (the two together were measured worse). A healthy fill-in re-priced for a teammate's return is delivered. The factor is never stored under `p_back`.
    - **The lineup-importance simulation draws missed games from the same table** (`bid_value._hazard` = 1 − `delivery()`) and is fed if-plays weeks (`waivers.sim_weeks`), so bids count a missed game once.
    - **The page shows "if he plays" per week:** Future lineups, bye cover, the playoff-schedule suggestion and a card's tiles read the if-plays numbers, with "counting missed games: 15.6" beside the tile; a waiver gain says "+1.9 points a week, counting missed games". League and matchup odds, keeper and prospect values and the ledger are unchanged.
    - It is a level shift: start/sit and order within a position don't move. It changes comparisons between a healthy player and one priced for an absence (a healthy pickup's gain over a drop on a return curve shrinks), a K/DEF against a skill player, and players against picks and FAAB in trades.
- **Data policy:** fit on every season from 2020. Current-season weight in the matrix ramps up: 0.6·n/(n+10) after n weeks, with past seasons at 0.7 each.
- **The page shows our number.** Sleeper's projection appears only in the accuracy benchmark; the owner has the Sleeper app.

## Decision rules (from Week 11 of 2026; detail in `reports/rules_detail.md`)
1. **Volume before matchup.** Expected targets = target share × projected team pass attempts.
   - The share blends 75% season (healthy games) and 25% last 4 games.
   - Matchup only nudges, using the opponent's last 5 games, capped at ±10%.
   - Team volume and catch rate follow the expected starting QB's own career starts.
   - **QB news moves his receivers on the next build.** The expected starter (`qb_context`) skips a QB ruled out by the nflverse report or by Sleeper's current status, whichever is more serious (Sleeper is first with news and inactives). Everything built on it follows: own_model's QB volume and catch rate, the QB-downgrade layer, the QB's chance of playing, "held, don't drop" and the new-QB sign.
   - **League-wide QB-change alert** (`board.qb_changes`, `scripts/qb_changes.py`): two kinds of row, never the same man on both sides (owner, 1 Dec 2026: "QB changes showing a change from and to the same player? Fix it").
     - A **change** (the expected starter isn't the last game's starter) reads old → new, then why and the new man's starts in the last six, with my affected players and that team's free agents. A QB is named as out only when he is listed Out or Doubtful (the report or Sleeper; `qb_context`'s `skipped` and listed view); otherwise the reason is "depth chart". When Sleeper's first healthy QB is someone else, the row adds "Sleeper lists X next".
     - A **check** (same starter, but Sleeper's depth chart lists another QB first who isn't ruled out) reads "Sleeper lists X first; we expect Y (2 starts in last 6)", with no arrow.
     - A Sleeper QB1 who is ruled out raises no row.
2. **Game script.** Pass attempts come from the spread and total. Flag a third WR or second TE on a team favoured by 7+.
3. **One game is noise.** A 45+ pass game, or a game whose role was inflated by a teammate's absence, counts at half weight.
   - It counts fully when that teammate is out again this week (RB, WR).
   - A teammate traded or released this season is gone for good and counts as out, so games his absence inflated count fully (`model.out_now_from_statuses`).
   - **Missed games:** only team games with published stats count as missed. A scheduled game that is unplayed or not yet published neither makes a player a returner nor feeds his injury-news inputs (`own_model.History.played`/`news_week`). Next week's rows are built while this week is unplayed, so before this rule everyone looked like a returner (code review, 30 Nov 2026).
4. **Injuries.** Rank on value × chance of playing, and show both. Add a re-aggravation note for back and soft-tissue injuries.
5. **Auto-subs and late swap** (owner, 1 Dec 2026: "When a player is questionable, there can be a suggestion to set an auto-sub, like moving Smith to flex and setting his auto sub to whoever is projected best").
   - **Where the league has Sleeper's AutoSubs** (`settings.max_subs` > 0, read live; this league 2 a week), each starter in doubt whose game is still to come gets an auto-sub, not a manual swap (`model._auto_subs`). A listing we don't know counts as in doubt; so does a player hurt in the game just played whose report hasn't ruled (`model.hurt_pending`).
   - A sub is a bench player expected to play who fits the starter's slot. The starter may trade slots with another starter to reach a better sub (a receiver to FLEX, so a back can cover him); the lineup's players and total stay the same, and Your lineup shows the move.
   - Subs are chosen together: most starters covered, then the most valuable starters (their value if they play), then sound subs, then sub points, then fewest moves. One sub covers one starter. A sub in doubt is used only when no sound one fits, and the text says so.
   - A sub may play before the starter in this league (owner, 1 Dec: "We do let a sub who plays earlier cover a later starter if set as auto sub prior to their kickoff"; `sub_start_time_eligibility`, read in `model.sub_must_not_play_first`). The pair locks at the earlier kickoff, which is the deadline on the card (the slot-trade partner's kickoff counts too).
   - Once the sub has kicked off and the starter hasn't, the pair is locked in: the card says so and never offers a manual swap. A starter nobody on the bench can cover is told so plainly, in the same words in the suggestion's title and its why (`late_swap[].no_cover`: "no bench player fits his slot"). The close call for a starter and his own auto-sub is dropped.
   - **The words** (owner, 1 Dec: "Concise with maybe some data to back it up, not a article"): the action, then the numbers, e.g. "Auto-sub: Etienne (8.0), set by Sun 20:00. Smith 72% to play, 12.1 if active." At most 2 sentences and 140 characters on every variant and its suggestion (`model.SAY_MAX`, `model._say`); with long names the last numbers give way, never the action. Names are last names, with the first name when two players on the roster share one (`suggestions.short_names`, the one place). Nothing explains Sleeper.
   - **Slot worth** (2 Dec 2026, `model.slot_value`, `lineup_worth`): a starter with an auto-sub is worth chance × his value if he plays + (1 − chance) × the sub's number. The lineup choice, the lineup rows and Starters total, close calls, waiver importance and this week's odds read it. The card says it inside its numbers ("slot worth 11.4 (8.6 alone)") when it fits the cap.
     - **With auto-subs the lineup is chosen by search** (`model._plan_week`): after the plain lineup and its plan, every bench player is tried against every starter (any position), each candidate planned by rule 5 itself. The best switch is kept when the lineup gains 0.5+ (`SLOT_SWITCH_MIN`), at most once per slot. So a bench player in doubt can start with the starter he displaces as his sub, and a sound starter can sit to be a sub. Locked players never change sides. No auto-subs, or nobody in doubt: the plain lineup, unchanged.
     - Against brute force on 1,500 random rosters: 270 lineups were 0.5+ short of a one-switch lineup before, 0 after. Two-for-two switches aren't searched (1 of 600 short).
   - **Leagues without auto-subs, and starters beyond the allowance,** keep the manual plan: his kickoff against the first lock and a later-game replacement, planned within locks (a locked player never moves), latest kickoff first. Each adopted swap fixes its player and reserves its backup; no backup is named twice and a questionable player is never a backup. A rearrangement is adopted only when it costs 1 projected point or less (each swap), and a backup is named only when his swap is adopted; otherwise the card and the suggestion say no bench player fits his slot (`no_fit`). This also holds without auto-subs. A player who already starts is never named as the backup unless that swap is adopted (`model._swap_plan`, `starter_hold`).
6. **Byes and playoffs.** Coming weeks shows what each position needs by week (byes, IR, Out) and the Weeks 15–17 opponents. Check both before any waiver bid.
7. **News is outside the app.** Show when each source was refreshed and link each player's news.
8. **Waivers.**
   - Rank by rest-of-season points over the player I'd drop, with Weeks 15–17 counting 1.5×.
   - **A free agent is a target when adding him raises my lineup's expected points** (owner, 1 Dec 2026: "When a player is projected higher than a starter of mine, he should be a waiver target, right? Otherwise, if he would replace the auto-sub, still a waiver target. We want the most points"). Count both ways he can help this week, with the auto-subs planned again as if he were on my bench: he beats a starter's slot outright, or he is a better auto-sub than the one set (gain = the chance the starter sits × his points over the current sub's). Later weeks count as before.
   - Pair every add with a drop.
   - A second K or DEF is a spare. It's worth only what it adds over the kept one each week, so it can be dropped for a player.
   - **K/DEF streams** only when the claim lands before his game kicks off (`waivers.helps_this_week`) and my slot isn't locked. A K/DEF who can't play for me this week is a switch valued from the first week he can, against mine over the same weeks, and claimed at the first run after my K/DEF's game. My K/DEF and free agents are valued the same way (`waivers.kdef_ros_live`).
   - A one-week stream may only drop a **bench** player who costs less than the stream gains (2 Dec 2026, `waivers.drop_cost`, `stream_drop_costs`, `keeper_loss`). His cost is what the team loses: his priced rest of season after this week (`Ctx.ros_live`, Weeks 15–17 at 1.5x) over the free agent likely still there next week (the 4th best at his position), floored at 0 each week, plus the keeper value he takes with him, plus, when the plan's bench-depth claim wants the same drop, that claim's gain over the same weeks. A spare K/DEF is priced over the kept one. He must also be worth no more than the best free agent still on waivers at his position. Otherwise the next cheapest drop is used, or there is no stream and the plan says why (`plan.stream_off`). A stream with no drop is never suggested.
   - Each K/DEF step is measured on the roster after the steps above it: a stream gains only what it adds over a switch claimed above it, and must clear the card's 1.5-point bar. The K and DEF cards say what the plan does (`waivers.kdef_advice_from_plan`, then `stakes.prune_plan`): a stream or switch the plan doesn't make, or drops as not needed, is a hold with the plan's reason.
   - Bids follow the player's worth to my lineup (starter now / soon / future / bench) and are capped at my FAAB.
     - **This week is the lineup card's own number** (owner, 1 Dec 2026: "When a player is projected higher than a starter of mine, he should be a waiver target, right? Otherwise, if he would replace the auto-sub, still a waiver target. We want the most points."). With auto-subs, a pickup's this-week gain is the planner's lineup worth after the move less today's (`waivers.WeekMoves`, `model.week_planner`). He counts when he beats a starter's slot or is a better auto-sub than mine (class "auto-sub": "Better auto-sub for Smith than Etienne: 9.4 v 8.0, +0.4 this week"). A pickup I needn't use never costs points. Without auto-subs it is the plain best lineup.
     - **The plan's RB/WR/TE step is the row worth most to my lineup** (`waivers.plan_top`), whatever its class. A bench-depth step bids $1 and says so, comes after the K and DEF moves and never costs one its drop. A row left unclaimed is explained by worth, never by "he'd sit on your bench".
     - **"Future" needs a sign** (`bid_value.future_sign`): a rising projection or keeper value above $0. A rookie alone is bench.
     - **The drop list's "starter" is the board's suggested lineup** (`waivers.board_lineup`), not Sleeper's.
     - **Suggestions never contradict the plan:** no "Nothing worth claiming" beside a K/DEF move (then "No RB, WR or TE worth claiming"), and a switch the plan refused or pruned is not suggested.
     - Lineup importance is simulated in full for at most 20 RB/WR/TE rows, plus any row that ranks in the ten shown or is the plan's claim; a longer list is ranked first on a 50-draw simulation (`waivers.IMPORTANCE_ROWS`, `QUICK_SIMS`; rows left on it carry `quick: True`).
   - **Each move is a decision** (`scripts/stakes.py`): claim now, wait for the run after the dropped player's game, or skip.
     - Options are scored on my goals: playoffs × Δ playoff odds + title × Δ title odds + avoid_last × Δ odds of not finishing last.
     - Points are converted week by week through the matchup's win-probability slope and `league_sim` swings, playoff and toilet-bowl weeks included.
     - Waiting counts the chance another team claims him first (this league's claims per run at his position).
   - **This week's moves must move this week's result** (`stakes.prune_plan`). A move that only helps this week (a K/DEF stream and its fallbacks) is left out unless it adds 0.5+ points of chance to win the matchup or beat the median. When no 3-point swing can do that, the week is decided, won or lost: the page says "No moves needed this week" or "No pickup can save this week", and only moves for later weeks stay.
   - **No flip-flopping:** a player I dropped this week (and haven't re-added) is never suggested as an add (`waivers.recent_drops`).
9. **Weekly wrap.** Once a week's games are done, compare what the board projected with what each player scored, explain each miss, and list scenarios.
   - Suggest a model change only with a measured improvement (see below).

## How a change is adopted
Tests are rolling origin, 2021–26: each week is predicted only from data before it. Rows are compared row by row on identical rows, with paired SEs clustered by team-game. The no-change control must score exactly 0.
- **2-SE path:** pooled gain over 2 SE and ≥ 0.5% of the error, a win or tie in 4 of 6 seasons, and not worse on 2026.
- **Sound-and-not-harmful path** (owner, 27 Nov): a change that models something real and measured is adopted when pooled, 2026 and targeted-rows z are all ≥ −1. "If our data makes sense but doesn't approve our rating, it should still be included."
- **Small wins count** (owner, 2 Dec 2026: "0.23% is something and getting something like that every other day accumulates over time to the best model possible"). A measured gain under 0.5% is not a reason to drop a change. Until the small-win bar is tested (`BACKLOG.md` §3), such a change is adopted on the sound path when it models something real, and is re-checked after 4 graded weeks like every adopted change.
- **Every evaluation also reports** (`scripts/own_views.py`):
  - **event subsets:** QB change, a teammate out, returners, a new team;
  - **a player-season view:** top and bottom 10% of residuals, and how fast we catch up.
- **Case studies** (e.g. Walker, JSN) only suggest hypotheses. Each becomes a point-in-time trigger tested on all eligible player-weeks.
- **Quick checks and full checks.** `scripts/own_model_exp.py` variants give a short table. A full check rebuilds rows from raw data and covers every view and a live replay. Run a full check:
  - before adopting anything that changes inputs or rows;
  - when a quick result is within 1 SE of a bar;
  - for each adopted change after 4 graded weeks and at season end;
  - for everything monthly in season and once in the off-season.
- **Record everything:** tried-and-dropped ideas go in `reports/`, and the evidence goes in the report each change points to.

## Data (all free)
- **Sleeper API** (`/v1`, read-only, no key): league, rosters, users, matchups, transactions, brackets, players (at most once a day), trending adds. Also its unofficial projections and stat lines.
  - Every live build refetches the coming week's projection files (news moves them) and takes Sleeper's current injury statuses from the player objects inside (`actuals.live_statuses`, `Fetcher.status_overlay`), so news and inactives don't wait for the daily player file. For every player, the more serious of the nflverse report and Sleeper's status counts (`matrix.merge_live_report`: Questionable on Friday, inactive on Sunday).
- **nflverse:** weekly player and team stats, snap counts, injury reports, depth charts, schedules and lines, play-by-play.
- **Others:** PFR advanced stats, ffopportunity expected points, DynastyProcess ID map and FantasyPros ranks, Open-Meteo weather, nflverse Next Gen Stats and participation (tested, not inputs).
  - **FantasyPros rank history:** DynastyProcess's archive (`db_fpecr.csv.gz`, to Aug 2025) plus the git history of its `db_fpecr_latest.csv` (each weekly version dated by the later of its scrape and its commit) cover 2020–26. Packed in `data/training/ecr_hist.json.gz`; refresh it each season with `ecr_hist.py pack`. Live builds add the scrapes the ledger recorded and the current file.
- **Point-in-time or nothing.** A feature that can't be dated isn't fitted. Expert ranks are dated by scrape (strictly before the game's date); trending adds are display only and recorded in the ledger until they can be tested.
  - **Games under way or over** (owner, 1 Dec 2026: Strange, hurt in Week 12's game and ruled out, showed 0 projected): a player whose game has kicked off keeps the projection, chance of playing and range known before kickoff, on This week's played rows, in the matchup odds and in the Wrap. First the ledger's entry published before his kickoff (`ledger.pregame`); else a re-run of the matrix with Sleeper's statuses left out for games that have kicked off, so the week's nflverse report stands (`matrix.live_pregame`, run before the live pass). Sleeper's projection is the line it served before his kickoff (`actuals.pregame_records`, `.cache/sleeper_proj_pregame_*`): Sleeper strips a player's line once he's ruled out, even for a game already played. His points stand as scored. Later weeks (rest of season, waivers, league odds) use what we know now.
- **Times:** store kickoffs in UTC, show them in SAST (Africa/Johannesburg).

## Page (one static `index.html` reading `data/board.json` on GitHub Pages)
- **Phone first:**
  - 44px touch targets and no sideways scroll.
  - Light and dark themes follow the phone, with Auto/Light/Dark in the menu.
- **Navigation:**
  - A bottom bar: This week, Waivers, Trades (when `board.trades` exists) and Wrap.
  - More opens a sheet with Switch team ("Now: <team>"), League, Coming weeks, How this works and the theme.
  - The ⓘ button opens How this works, and the current view sits in the URL hash.
- **Every league member's board (multi-user page, owner-reviewed mockups, 30 Nov):**
  - Which board: `?pick` shows "Which team is yours?" (team, manager, record); `?team=<roster id>` opens `data/boards/{id}.json`; otherwise the team this device remembers (localStorage, works without it); otherwise the owner's `data/board.json`. So the owner's link never shows the picker; share `?pick` with the league. Picking the owner's team clears the choice.
  - `data/teams.json` is fetched only for another team, `?pick` or Switch team, never on the owner's default load. Records come from any board's league odds.
  - Header, matchup, lineup and suggestions all read from the chosen board; no text names the owner's team on another team's page.
  - Another team's board over 30 hours old (they're rebuilt once a day) shows "This board is N days old", the reason from `teams.json` in words, and "Check Sleeper before you lock"; the owner's 8-hour warning doesn't apply to them.
  - A team with no board (or one that fails to load) gets a clear message and the team list, never the owner's board in its place.
- **Decision first:**
  - Each view leads with its decision; details open in place.
  - **Suggestions** (`board.suggestions`) sit under each view's hero: at most 3 a view, the why one tap away. All show, unless the view's decision would then start below the first screen; only then the first shows and the rest open from "N more" (`fitSuggestions` in `index.html`).
  - **Words are capped by rule** (2 Dec 2026): every card, flag, suggestion line and why is at most 2 sentences and 140 characters (`model.SAY_MAX`). One helper family in `model.py`: `_say` composes a card, `say_cap` caps words written elsewhere (the last clauses give way), `say_fit` takes the fullest wording that fits; `suggestions.item`, `future.suggestions` and `model.cap_flags` apply it. A why never explains Sleeper or the league.
  - **One wording for a chance:** "46% to play" and "67% back by Week 15" (`model.to_play`, `model.back_by`), wherever a card, flag, note, Coming weeks or Future lineups states it. Absence notes say each number once: "Hurt in Week 12 (knee), not ruled on yet: 46% to play Week 13. 46% back by Week 14."; "Role inflated: Washington out, 67% back by Week 15. Target share 20% falls to ~11% when he returns."
  - **Written for seasoned fantasy managers (owner, 1 Dec 2026: "Concise with maybe some data to back it up, not a article").** Each card and suggestion is the decision in one line, then the numbers behind it. Never explain how Sleeper or fantasy football works.
  - Advice is direct and never contradicts itself. Lineup changes are one line, "Start Strange at TE and Etienne at FLEX; bench Warren and McConkey", never pairs across positions. A close swap folds into that line instead of a separate close call.
- **How this works:**
  - It holds every explanation, the model card and the data refresh times.
  - It also holds the only Sleeper numbers on the page (the accuracy benchmark). No other view shows Sleeper values.
- **Header:**
  - The team's name as the title, "Week N" small above it and "Updated <build time>" in the viewer's local time.
  - A warning once the owner's board is over 8 hours old.
- **Type scale:** 12/13/16/18/20px; line-height 1.5, 1.4 for secondary text.
- **This week:** matchup odds, then **Your lineup**: Starters, Bench and IR as labelled bands.
  - Each row has a slot badge (a FLEX shows his position), the name and the big projection, with a floor–ceiling bar. Matchup, kickoff and injury are one tap away.
  - **One number per row, and the rows add to the Starters total** (`rowPts` in `index.html`): what he scored once his game has kicked off; his slot's worth for a starter with an auto-sub still to play (his own number, his chance and a chip naming his sub sit under it; the sub's bench row says "Auto-sub for <starter>"); our projection for everyone else.
  - **The range bar is shaded by likelihood** (owner, 2 Dec 2026: "Colour on the bar indicating likelihood?"): darkest at the median, fading to the 1-in-10 floor and ceiling, each side at its own rate (a two-piece normal read from p10, p50, p90; `shadeMask` in `index.html`). The numbers stay one tap away.
  - **One fact, one place, in the fewest marks** (owner, 2 Dec 2026: "Conciseness. Better design. ... find all the places in the app it happens and fix it"). Nothing Sleeper already shows; symbols before sentences.
    - The opponent sits beside the name in small text ("@TEN", "vs TEN"). No position · matchup · kickoff line, no "Ours" line, no "Pts if he plays" tile; kickoff shows only where a decision needs it.
    - "If he plays" is never written on a row: a player in doubt (a listing, or a chance under 95%) carries an asterisk on his number, and his opened row has one line ("72% to play · Questionable (Back)").
    - Spread and total show once, in one tile: "▲5.5" favoured or "▼3" underdog over "O/U 47.5", with team implied beside it. Adjustment chips are a title and a number, plus a short mark only for a fact not shown elsewhere ("Matchup +3.0% · 1.52× allowed").
    - A QB's quality never shows on his own row; on his receivers it is one line ("QB Milton 0.78× · 16th pct · −1.8 pts"). "Playoff odds", not "NFL playoff odds".
  - **Close calls:** a bench player within 10% of the weakest starter he could replace is flagged. The weakest starter is measured on slot worth, and with auto-subs the card never talks of holding a starter out.
  - **After kickoff:** the row shows only what he scored. No injury chip, close call, start/sit, late swap or "check news" mentions him (`suggestions.played`).
- **Waivers:**
  - **Best adds** comes first, ranked, one line each. Tapping one shows the drop(s) and the decision: claim now, wait or skip (`stakes`).
  - Then Your moves and **Players to gamble on** (`waivers.spikes`, `scripts/spikes.py`): free agents with a snap or usage step-up, a core teammate out, a new QB, or heavy trending adds. Each comes with its reasons and the trigger's hit rate.
    - A key teammate out (20%+ of the targets, 40%+ of the carries) always surfaces the up-to-3 free agents in his group our projection rates best this week, beyond the six rows (`key_mate_out`). A teammate hurt in his last game and not ruled on reads "listed Out, not ruled on yet".
  - K, DEF and the rest are folded.
- **Future lineups** (`scripts/future.py`, `board.future`): while this week's games are still on, a tab per coming week (to Week 17) with the lineup I'd set, the bench and up to 3 suggestions (an unfillable slot, changes from this week's lineup, close calls one per slot), and a Must-win label. Projections are each player's rest-of-season weekly value with that week's opponent and game, 0 on a bye or a long absence; they update once the week's games are in. **Next week runs our own model on that week's game** (`ctx.next_values`, its lines are out a week ahead; fast team-news builds reuse the last full build's copy, `.cache/next_values_*`, and warn when there is none or it's over 30 hours old), for every position. **RB/WR/TE weeks after next** are (next week's value + our own model on a neutral game) / 2, held flat; byes stay empty (`scripts/later_weeks.py`, `reports/research_later_weeks.md`: +0.91% vs the volume model's weeks × `matrix.scale`, z 6.3, all six seasons; RB 2026 −0.85%, watch it). One function values every player's rest of season, whatever his position, roster or view (`model.Ctx.ros_live`: RB/WR/TE `skill_ros_live`, QB `model.qb_ros`, K/DEF `waivers.kdef_ros_live`; trades read it through `trades.ros_weekly`), so a waiver target and his drop, or the two sides of a trade, are compared like for like (owner, 1 Dec 2026: Sampson over Etienne came from a free agent valued on the volume model's weeks × k, 12.0 a week for a back we had at 9.8, against a rostered back valued on our model). QBs' later weeks (`model.qb_ros`) scale from that next-week value by how the QB component model (`qb_proj`) rates each week against it, clipped 0.75–1.30. Owner, 30 Nov: scaling from this week carried Williams's 56.5-total shootout boost into Week 13 (21.9 vs Daniels 20.8); run on Week 13 itself, Daniels 21.6, Williams 19.5. Close calls that repeat a change line are dropped. Tested rolling origin 2021–26 (`scripts/research_qbros.py`, `QBProjector.as_of`): +0.94% vs holding the level (z 2.6, 5 of 6 seasons), +2.0% a week ahead (every season). Damped ratios, the component model alone and an opponent factor are no better. It leads Coming weeks; This week ends with a "Week N lineup" teaser.
  - **Schedule tags: the schedule is shown, not priced** (owner, 1 Dec 2026: "upcoming schedule makes me think Okonkwo can be dropped next week instead of Strange"; `scripts/sched_view.py`, `board.sched`). Wherever a later week's number shows, its opponent and rank against his position show with it ("@DAL 22nd"): Future lineups under each number, playoff opponents per week, and on Waivers a strip of the next four weeks and Weeks 15–17 on each Best-adds row and each drop row.
    - The rank is the model's own opponent-allowed measure (`matrix.allowed_recent`: points allowed to the position over the last 5 published games; 1 = toughest, `sched_view.TOUGHEST`; no rank under 3 games). K and DEF use the same definition; a DEF is ranked against the opposing offence. Red and green mark the toughest and softest thirds; the rank number is always there.
    - One table a build on the shared Ctx; cards (`players[].ros_sched`) and waiver rows (`sched_sum`) get it in a last add-only pass, so `players[].ros` stays exactly `Ctx.ros_live`. Display only: no projection, ranking, lineup, plan, bid or suggestion reads it.
  - **An absent starting QB keeps a starter's level in later weeks** (`model.qb_out_starter`, `qb_ros`): a QB who is ruled out but is his team's starter when healthy is anchored on the component model's projection of him as the starter, then priced by his chance of being back. A backup who is out stays at a backup's level.
  - **A team on bye or already playing still has later weeks:** a QB or K/DEF on bye scales from next week's value; a player whose game has kicked off uses his pre-kickoff value (`Ctx.live_values`).
  - **A QB we can't value never outranks one we can** (`model._keep_qbs`); his card says "No projection". The one exception: Sleeper's own starter keeps his slot when my only valued QB is on the bench.
- **Trades:**
  - **Find a trade player** comes first. The search says when an offer needs one of my draft picks.
  - A player the trade engine can't value is named in the board's warnings and the tab's notes (`trades.unvalued_note`); he counts 0 in the chart, offers and Future lineups.
  - **Get a pick** (`trades.pick_hunt`) sits under the search: choose any round of next season's draft (it opens on the round one of my keepers needs). Each team holding it shows the cheapest fair way to get it, per currency: the smallest FAAB amount (FAAB is worthless after the season), a pick swap at chart value, or a player. Cheapest for me first, then the likelier yes.
  - Then 3 suggested trades (fair only, `trade_tools.fair`), the analyser, the value chart and past trades.
  - There's no default target. A watch list appears only when `config.json` `trade_targets` names players.
- **Wrap:**
  - Result hero, then **Week N player review** (`wrap.review`; N is the reviewed week, since the header shows the current one): per player, expected vs actual for snaps, targets, receptions, catch rate, carries, yards per touch or target, TDs and points, with the reason for the miss.
  - Then lineup calls, scenarios and the model-check folds.
- **League (More):** playoff, title and last-place odds; **Your path to the playoffs**; keepers, verdict first.
  - **Path, not must-wins (owner, 30 Nov):** per-week "58% with a win, 14% with a loss" made every close week look like a must-win. The page leads with how many of my remaining win points (head-to-head and median each count one) get me in, from the season simulation (`league_sim.win_path`, `path_text`), e.g. "2 win points in hand this week; 3 of the 4 left gets you in about 77% of the time". Per-week odds stay folded under "Each week on its own".
  - **A week under way is drawn from what's scored** (`league_sim.live_dist`): starters whose game is final count their points, the rest are projected, with no form blend or team-strength offset. Week 12 had been a 46% coin flip in the season odds while the live matchup was 99.9%.
- **Coming weeks (More)** (`board.coming`, `scripts/coming.py`):
  - Replaces the Byes tab.
  - For each week to Week 17: have vs need at each position from byes, IR and Out/Doubtful, flex included.
  - Weeks 15–17 opponents.
- **Smoke test** (`tests/test_page.py`, `tests/smoke.mjs`) fails on:
  - any JS error;
  - a missing key section;
  - a sideways scroll;
  - a control under 44px;
  - Sleeper numbers outside How this works;
  - a suggestion line or why over 140 characters, a waiver importance class without a label, QB-changes rows out of line with their header;
  - a later-week row with an opponent on the board and no tag, or a tag without its rank number;
  - a row that says "if he plays", repeats the spread or total in a chip, shows an "Ours" line or a QB's quality on his own row, or a player in doubt without his asterisk;
  - suggestions folded where everything fits, or not folded where the lineup would leave the first screen (360x640 and 390x664);
  - a QB-changes line with the same man on both sides of the arrow, or one that is neither a change nor a check;
  - an Auto-subs / Late swap item over 2 sentences or 140 characters, or one that explains Sleeper;
  - the lineup comparison, the ranked adds or the trade search starting below the first screen;
  - starter rows that don't add to the Starters total, or a covered starter's row without his slot's worth, his own number and his sub;
  - the team picker flow (`teams.json` and two boards): the owner's board by default with no picker, `?team=`, Switch team, the remembered choice, the stale notice, a missing board's message and `?pick`.

## Build and deploy
- **Build:** `python scripts/build_board.py` (`--week N`, `--replay N`).
- **CI** (`.github/workflows/board.yml`): offline tests → build → browser smoke test → deploy from `main`.
  - Live-data tests warn only.
  - A failing section is left out and named at the top of the page.
- **Schedule** (UTC; times in `board.yml`): 19 regular builds a week at :10 (04:10 daily, 16:10 Mon–Sat after the waiver run, 01:10 Thu/Sat/Sun, 22:10 Thu/Fri/Sat).
  - **Team-news builds** start after inactives (kickoff − 90 min) and finish before kickoff. GitHub starts scheduled runs 5–160 minutes late and skips many, so each window (Sun 18:00, 21:05/21:25, SNF, MNF, TNF, and 2026's Saturday and Christmas games) has a cron every 15 minutes; a gate job (`scripts/ci_gate.py`) lets the first in time build and stops the rest.
  - Those builds take the fast path (`FAST_BUILD=1`: the weekly wrap and next week's projections from the cache): a 4–7.5-minute job. The wrap is rebuilt at most daily until 3 days after the week's last game, then kept.
  - About 250 Actions minutes a week if every cron runs (~1,080 a month of the 2,000), plus up to ~345 a month for the other teams' boards (8 builds a week, capped at 10 minutes each).
- **Every league member's board** (`scripts/league_boards.py`): `data/boards/{roster_id}.json` per team and `data/teams.json` (the picker's index); `data/board.json` stays the owner's. League-wide work (data, fits, matrix values, next week, league odds, trade contention, K/DEF models) runs once on a shared `Ctx` (`model.shared`); each team adds only its own lineup, matchup, waivers, trades, keepers, future, wrap part and suggestions (~20 s a team locally).
  - **Owner first (owner, 30 Nov: "I am the one paying and the main user"):** the owner's board is built and written, complete, before any other team's work; other teams are best effort within `OTHER_TEAMS_BUDGET` seconds (0 on team-news builds), a failure or timeout never fails the build, and a team not rebuilt keeps its last good board (`.cache/boards`), marked stale in `teams.json`. Minutes go to the owner: others are rebuilt only on the 04:10 build and Wednesday's 16:10.
- **Prediction ledger** (`ledger` branch): freezes what was published before each kickoff, for grading. A player's entry also freezes the factor table (intercept and each factor's points) and the mean behind the projection; an older entry without them shows no factor table rather than a later model's. Each build also records the live expert ranks (with scrape date and when first seen) and Sleeper trending adds (with fetch time) in `signals_week_WW.json`.
  - Each player entry also records `sleeper_pts`, `own_pts`, `mean_pts` and `own_model` (which model published it). `python scripts/grade_ledger.py --git-ref origin/ledger` grades what was published (`reports/scorecard_2026.md`); it needs 3+ weeks before any bias call.
- **Champions and challengers** (`scripts/challengers.py`): each week the wrap scores the current design against alternatives; promotion follows the adoption rules.
- **Live site:** https://louis-swanepoel1.github.io/nfl_fantasy/

## Tests
- `python -m unittest discover tests`.
- The deploy gate runs every offline suite listed in `board.yml`, with no network, plus the browser smoke test.
- CI has no numpy: test with numpy hidden (a `numpy.py` that raises `ImportError` on `PYTHONPATH`).
- Every new rule or data source gets an offline test. Deliberately breaking a rule must fail a test.

## Working agreement
- **Standard library only** at runtime; numpy offline only. Small, explainable models: the page shows every factor's contribution.
- **Build in small slices** and run each against live data before calling it done. Propose a plan before any large change.
- **Examples expose bugs; fixes are general** (owner, 28 Nov 2026). When a specific player shows a problem (Herbert → McConkey, the Steelers QB change, BTJ with Parker Washington out, Warren vs Okonkwo), fix the general mechanism for every team and player. Test it on synthetic cases, and use the named players only to check the live result. Never add player-specific code or special cases.
- **When a rule changes,** update this file briefly and put the evidence in `reports/`.
- **Something the owner mentions that we don't take into account becomes a backlog note (owner, 1 Dec 2026; always, unasked).** Add it to `BACKLOG.md` §3 with his words, what the model or page does today, anything already tested, and the test or display change that would incorporate it. Say so in the reply.
- **One method per quantity** (code review, 30 Nov 2026, `reports/code_review_2026_11_30.md`). Before writing a helper, use the shared one:
  - rest of season: `Ctx.ros_live`;
  - a week-keyed dict (int in process, str after JSON): `scripts/weekkeys.py` (`wk_get`, `wk_items`), never `d.get(str(w))`;
  - best lineup and slot rules: `scripts/lineup.py` (slots from the league's `roster_positions`); bye cover respects slot eligibility (`suggestions.slots_filled`);
  - this week's lineup worth after a roster move: `model.week_planner` (never a second lineup fill);
  - an absent starting QB: `qb_context.out_starter`;
  - a player's short name: `suggestions.last_name` (multi-word surnames, suffixes dropped) and `suggestions.short_names` for a roster. Still on their own copies: `future.short` and the page's `qbLast`;
  - injury statuses: `scripts/status.py` (one table: healthy, questionable, doubtful, out this week, long term, not with the team).
  - The board, the sims, suggestions, Future lineups, Coming weeks, the wrap, the ledger grader and the projection pipeline call them (1 Dec 2026). Still on their own copies until the second wave: `waivers.py`, `trades.py`, `returns.py` and the page's JavaScript (`reports/lineup_status_inventory.md`, section 5). `model.UNAVAILABLE` and `model.SLOT_ELIGIBLE` are aliases kept for them.
  - **One status rule:** ruled out (chance of playing 0): Out, IR, PUP, NFI, suspended, COV, NA, DNR. Expected out (not started; out for teammates' roles): those and Doubtful. An unknown string counts as questionable.
  - A section that fails softly appends to `inp.warnings`; `build_board` shows that list at the top of the page.
- **Agents.** Larger work goes to specialist agents in their own worktrees (`.claude/worktrees/`, git-ignored). Each gets a written brief: task, data, deliverables, tests, what not to touch, report format.
  - **Small jobs, fresh agents (owner, 30 Nov 2026; always, unasked):** one well-scoped job per agent; split big work into phases (e.g. build side, then page) and start a new agent for each phase instead of extending one. Follow what's known to give Claude its best coding results: a clear goal and acceptance tests up front, the relevant files named, explicit don't-touch lists so parallel agents never edit the same file, tests run before reporting, and the chief of staff reviewing and integrating every result.
  - Agents commit but never push. The chief of staff integrates and opens one PR per round.
  - **Keep working, few agents at a time (owner, 1 Dec 2026: "let's do less parallel work and keep on working instead of limiting... when a task is fully done, continue with the next even if I haven't merged. We can rebase if needed").** **One agent at a time** (owner, 2 Dec: "We are still hitting the limit. Do one agent at a time. Stay as chief of staff agent. You keep the plan on track"): build, then its review, then its fix, in turn. The chief of staff builds nothing itself: it briefs, checks each result, integrates, keeps `BACKLOG.md`'s ranked plan current and reports. When a task is reviewed, tested and its pull request is up, start the next one on top of it without waiting for the merge; rebase or merge main in when needed. Tell the owner what each pull request holds as it grows.
  - **Two agents for smaller tasks, one for big (owner, 2 Dec 2026, evening).** Two small jobs may run side by side when they edit different files; a big job (a model change, a wiring job, anything over about 60 calls) runs alone. This replaces "one agent at a time" of earlier that day.
  - **Reviews stay; watch the usage (owner, 30 Nov 2026).** Every build job that touches decision logic or the model gets an independent reviewer. **A page-only change (words, layout, display) is reviewed by the chief of staff** (owner, 2 Dec 2026: "Review page-only changes yourself, keep reviewers for the rest"): he reads the whole diff and the before/after text of all 12 boards, and checks the cases a roster can produce that the owner's doesn't (two players with one surname, long names, an unknown listing, no bench cover). Jobs run in turn, one agent at a time (owner, 2 Dec), and a review never runs alongside its build. Each agent commits a checkpoint after every step, and pauses come between rounds rather than inside one. The owner says "pause" to stop a run; finished work is kept.
- **Backlog order (owner, 2 Dec 2026: "ranked according to time dependency, like development time and model improvement likelihood. If UI changes are requested and can be implemented quite simply, they top the backlog").** `BACKLOG.md` opens with one ranked execution plan, and work is taken from the top:
  1. simple page changes the owner asked for;
  2. work already built that only needs its review or fix;
  3. everything else by chance of improving the model (or the decision) against development time: short and likely first. A dated need (this week's games, the playoff weeks) moves an item up.
  - Each row carries its development time (S hours, M a day, L several days) and its chance of helping, with the evidence. Re-rank when an item lands, a result changes a chance, or the owner adds a request.
- **Save tokens:**
  - New ideas go into `BACKLOG.md` §3, the research queue, which one agent runs weekly (Tuesday, after the games).
  - Agents run on the model the owner selected for the session, with no per-agent override (owner, 1 Dec 2026; this replaces "cheaper models for wiring, tests and PR chores").
  - Read result tables, not logs.
  - Use a saved board instead of a fresh live build when a check allows it.
  - **Where the tokens go (owner, 2 Dec 2026: "can we do this more efficiently? What is costing us the most?"; measured on 23 agents, `BACKLOG.md` §2).** Every tool call re-reads the agent's whole conversation, so cost grows with calls × conversation length: a 240-call agent cost 91M re-read tokens, a 22-call one 2.5M.
    - **A call budget in every brief:** about 60 tool calls for a build, 40 for a review, 30 for a fix. An agent that runs out commits and reports what is left; the next agent is fresh.
    - **Smaller jobs:** one mechanism per agent. A job that needs more than its budget is two jobs.
    - **The fix round closes blocking findings only.** Minor findings go to `BACKLOG.md`.
    - **Shared check tools, not a new harness per agent** (`scripts/dev/`, to be built once: 12 boards from the cache before and after with a text diff, the mutation run, the gate with the network blocked). Commands print a table or the last lines, never a log.
    - **Checks sized to the change:** a words-only or page-only change needs the gate, the page test and the before/after text of the boards; fuzzing and mutation runs are for decision logic and model changes.
