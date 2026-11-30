# Backlog (owner's requests, in order received)

Work through these in order. Tick an item off only when it's merged. Each UI change also needs the page smoke test (`tests/test_page.py`) updated.

## 1. UI/UX redo (owner, 27 Nov 2026)
The owner's message, verbatim:

> Ui: change what id do to suggestions.
> Remove the how this work. Make that an option since that's similarly repeated. We need like a menu function instead of too many tabs.
>
> You need not show sleeper values.
>
> We can remove the byes tab. Not something i would use daily. We can have a future looking segment or section for what is needed per position based on byes.
>
> Waivers tab sucks. Top it with concise ranking based get's. Also show player/s who could have a big spike like "trending" in coming week/s because of most recent gameweek relevant events/stats/news. If a player waiver is suggested, selecting him show show player names suggested to be dropped. Wrap tab needs improvement. Maybe we need a tab for player review almost like you have in wrapped below player. What we predicted vs what they did in each major stat grouping like yards per touch etc. league tab info is quite nice. Your keepers are wack though. Tampa should definitely not be kept. Not keeping anyone can be a recommendation. I believe keeping stribling is good. Good prospect, firing offense. Could be wr1/2.
>
> Trade: find trade player at the top. Take out all the caleb douglass stuff. It was an example ,could change any day.
> Suggested trades can stay. More concise there. Only 3. Less sleeper info. I have the app. When searching for a player to trade for and a draft sopt is neede therefor, mention it.
>
> All suggested trades should be fair, but if close it can favour me/user. Future idea for a time i have many tokens left and not enough time to soend before each individual reset, is that any user can use it.
>
> Also be a bit more creative with the ui/ux. redo it. Incorporate feedback given

Broken into tasks:
- [x] **Navigation:** a menu instead of so many tabs. Rename "What I'd do" to **Suggestions**.
- [x] **"How this works" text:** move it behind one option (an info toggle or a menu item) instead of repeating it in every card.
- [x] **Sleeper's numbers:** stop showing them everywhere (`sleeper_pts`, "Slp" columns, Sleeper notes). The owner has the Sleeper app. Keep them only in the accuracy benchmark.
- [x] **Byes tab:** remove it. Replace it with a forward-looking section: what each position needs in the coming weeks because of byes, plus the playoff schedule (Weeks 15–17).
- [x] **Waivers:**
  - [x] Lead with a short ranked list of the best adds.
  - [x] Add a **"could spike"** list: players likely to break out in the coming week or weeks because of last week's events, stats or news (a teammate hurt, a QB change, snap or usage step-ups, Sleeper trending adds). Use the breakout triggers from `reports/own_model.md`.
  - [x] Tapping a suggested add shows who to drop.
- [x] **Wrap:** improve it. Add a **player review** view: for each player, what we predicted vs what he did, by stat group (targets, carries, yards per touch, catch rate, TDs, snaps), with the reason for the miss.
- [x] **Keepers:** the current advice is wrong.
  - [x] Never recommend a DEF or K as a keeper (Tampa Bay was recommended).
  - [x] "Keep nobody" must be a possible recommendation when no one beats his pick cost.
  - [x] Re-check De'Zhaun Stribling. The owner rates him: a good prospect in a high-scoring offense, a possible WR1/WR2. Value rookies and young WRs on prospect upside (draft capital, team offense, role trend), not just this season's points. He shows 0.0 projected now: check why (injury? no games?).
- [x] **Trades:**
  - [x] Put **find a trade player** (the search) at the top.
  - [x] Remove the Caleb Douglas defaults: no fixed `trade_targets` example.
  - [x] Show 3 suggested trades only, more concisely.
  - [x] Less Sleeper info.
  - [x] When a search result needs a draft pick to make the trade work, say so.
  - [x] Every suggested trade must be fair. When it's close, it can lean towards the owner.
- [x] **Overall:** be more creative with the UI/UX and redo it, using all the feedback above. Phone-first stays: 44px targets, light and dark themes, no sideways scroll.

## 0. Next up (owner, 27 Nov 2026; start when the owner says, "tomorrow")
**Order (owner):** do the UI/UX items first, in their own pull request. Do the rest after that, in separate pull requests.
- [x] **Played players: no stale advice.**
  - Once a player's game has kicked off, no injury chip, suggestion, close call, late swap or "check news" item mentions him. Williams played but still showed "Close call at QB: Williams or Daniels" and "Check news on Williams before his lock".
  - Injuries are a forward-looking thing only, so show them only for games still to come.
- [x] **Cleaner played rows:** drop the small "final · proj x" line under a played player's score. Show just the score. Check the whole site for similar clutter.
- [x] **Top of page:** under "Week 12", drop the lock sentence. Show only when the board was last built, in local time (SAST).
- [x] **Warren vs Okonkwo:** Sleeper ranks Warren much higher than we do. Find what makes our TE totals wrong. Leads:
  - how the median offset is applied;
  - the TE regression's negative weight on the points component;
  - the TE-only QB catch-rate adjustment;
  - missing usage such as route share.

  Decide whether the fix applies to every position and test it on the rolling-origin harness.
- [x] **Readability pass (owner, 27 Nov):**
  - Line spacing is cramped and hard to read. Fix the text sizes and the separation between segments.
  - Research what the best sports and fantasy apps do; Sleeper does it well (spacing, type scale, sections).
  - Make clear where the bench starts and where IR starts on This week (section headers or dividers).
- [x] **Titles:**
  - "Lineup vs bench" isn't an accurate title; rename it (e.g. "Your lineup").
  - "Could spike" on Waivers becomes something like "Players to gamble on" (owner: not "Rising").
- [x] **Player rows put the projection first.** The position, matchup and kickoff line underneath takes attention away from the projection, which is what the app is about. Show it compact or on tap. Rework how players are grouped by position.

- [x] **QB-change audit (Steelers, Week 12):** check whether the board picked up Pittsburgh's QB change, how soon (depth chart, Sleeper status, news), and whether it reached:
  - the QB-specific volume and catch rate;
  - the QB-downgrade layer;
  - the "held, don't drop" rule;
  - Players to gamble on;
  - waiver rankings.

  Add a league-wide alert whenever any team's expected starting QB changes, with who's affected on my roster and on waivers. In a different week this could have been a big swing.

- [x] **Teammate-out pickups missing (Week 12):** Parker Washington (JAX) is out, so Brian Thomas Jr. (BTJ) should show in Players to gamble on, or among the waiver adds if he's a free agent.
  - Check: is BTJ rostered?
  - Did `spikes.py` see Washington's status (Sleeper statuses before the nflverse report)?
  - Did the teammate-out trigger fire?
  - Is the core-teammate threshold too strict?
  - Fix it so a key teammate out always surfaces the players who benefit.

- [x] **QB news moves his receivers at once (Week 12):** Justin Herbert has a small chance of missing the game with an injury. If the news says he's out, McConkey's projection must update straight away (QB-specific volume and catch rate, the downgrade layer, chance of playing). Check that a QB's status change flows to all his receivers on the next build.
- [x] **Build after each team-news window:** besides the 3-hourly schedule, Sunday builds go about 10–15 minutes after each wave of inactives and actives (published about 90 minutes before kickoff):
  - early games (18:00 UTC kickoff): build at about 16:40 UTC;
  - late games (21:05/21:25 UTC): build at about 19:50 UTC;
  - SNF (01:20 UTC Monday): build at about 23:55 UTC Sunday;
  - MNF and TNF: about 90 minutes before kickoff, plus 10 minutes.

  Fit this inside the free Actions minutes; trim off-peak builds if needed.

- [x] **Teammate gone for good (owner, 28 Nov):** Etienne's game with Miller out was down-weighted as an inflated role, rightly at the time. Miller has since gone to the Cowboys and won't be back, so that game is now his real role and should count fully. Fix it generally: a teammate traded, released or otherwise off the team counts as permanently out under rule 3, for every team and player.
- [x] **Scheduled fallback for team-news builds (owner approved, 28 Nov):** GitHub can drop every cron in a window. Add exact-time scheduled tasks that start the workflow (manual run, fast) in each team-news window. The workflow's gate makes it a no-op if a cron already built that window.

- [x] **Screenshot feedback (owner, 28 Nov, before the research job):**
  - **Player review is ambiguous.** It's last week's review, so say so: "Week 11 review", not under a "Week 12" header with no week.
  - **This week's moves only when they help this week.** "Best adds: Patriots" when I'm ~100% to win: why? A move for the current week must raise my chance of winning the matchup (or of beating the median). When the week is decided, suggest moves for next week and the future, or say "No moves needed this week".
  - **A decided week works both ways (owner, 28 Nov):** won or lost, this-week-only moves are left out. The League line uses the live odds, so a decided week is never called a must-win.
  - **No flip-flopping.** The plan suggested dropping the Browns for Strange, I did it, and now it suggests claiming the Browns again (fallback stack). Never suggest re-adding a player I dropped this week, and keep suggestions consistent with each other.
  - **Lineup advice must read clearly.** "Start Etienne over Warren" and "Start Strange over McConkey" pair players of different positions, and "Close call at TE: Strange or Warren" then contradicts it. Say it directly and concisely: which players to start, which to bench, and the slot when it matters.
- [x] **Research: the stats behind big seasons (owner: yes, after the feedback above).** Done 29 Nov (`reports/research_2026_11_29.md`).
  - Dated FantasyPros ranks were adopted at RB/WR/TE: +1.5% / +1.3% / +0.9%, on the 2-SE path. DynastyProcess's archive plus its live file's git history cover 2020–26.
  - Our model vs Sleeper went from +1.3% to +2.2%. WR and TE now pass the switch rule.
  - Big seasons moved only a little: the over-performers' late residual fell 5.8 → 5.5, and JSN and Puka didn't move up.
  - Next Gen Stats added nothing. Route share is dormant until 2026 participation is published.
  - The ledger now records the live ranks and trending adds. The Wayback Machine is blocked here and wasn't needed.
- [x] **Switch WR to our own model (owner, 29 Nov):** "Yes, switch to our own model". WR passes `switch_verdict` since the expert ranks; `data/own_switch.json` WR on.
- [x] **Get a pick (owner, 29 Nov):** "I want to get a sixth for keeping either Caleb or Warren. Can we add a segment to assist in determining trades where the priority is actually a pick instead of a player?" Then: "Any pick should be selectable. Don't hardcode the example used." Trades tab, under the search: a round selector over every round of next season's draft (default: the round a keeper needs), each holder with its cheapest fair offer by FAAB, pick swap or player.
- [x] **Why isn't RB on our model? (owner, 29 Nov):** answered: −1.2% vs the matrix pooled (z −2.5), 2 of 6 seasons; +1.5% on 2026. RB gap goes to the Tuesday research queue (depth-chart moves, starter designations, returning-teammate shares).
- [x] **Future view (owner, 29 Nov):** "For a time like now where all games are not done, I would like to look at the future weeks lineup and the data suggestions. That will obviously update when the latest week's data is pulled into our calcs, but add a future view." Future lineups (week tabs) on Coming weeks; a next-week teaser on This week. Also fixed: QB-change alerts dropped once that team's game kicks off.
- [x] **QB weeks ignore the opponent (owner, 30 Nov):** "Surely Daniels is the better QB choice in 13? Against the Titans where Williams has the Jags who are good." The future view held each QB at this week's level. Now `model.qb_ros`: the live level × the QB component model's week ratio (opponent, lines). Week 13: Williams 21.9 (JAX, −7%) vs Daniels 20.8 (@TEN, +14%), a close call; the component model alone has Daniels 19.7 vs Williams 18.2.
- [x] **Everything on our own model, always (owner, 30 Nov):** "Everything should use our own model. Always. Remember it. Our goal is to have the best model possible." RB and K switched on by the owner's rule (`data/own_switch.json` all on); recorded as a standing rule in CLAUDE.md.
- [ ] **Matchups are nearly flat (owner, 30 Nov):** "Titans give up much more than Jags; there is a set or sets of data we are missing. This week you projected Daniels too high too." TEN allow 27.4 QB pts a game over the last 5 (most), JAX 14.2; Daniels' 1.19x matchup moved him +1.2% (17.9 projected, 6.1 scored). Research job running: why the opponent signal is weak, missing defensive data (EPA/dropback, success rate, pressure, explosive plays allowed), Daniels' Week 12, the QB week ratio, and the RB/K gaps.
- [x] **Every week a must-win? (owner, 30 Nov):** "How can every week be a must win with a 56% chance of playoff if winning this week, and 60 the next? It's confusing. Rather something like, 3 win points over the next 6 likely goes to playoffs or something in that line. Other matchups obviously matters for the top and bottom six, but your percentages are wack." League shows "Your path to the playoffs" (win points needed, from the simulation); must-win labels removed; the season odds now use this week's scored points (Week 12 was a 46% coin flip there vs 99.9% live).
- [x] **Daniels vs Williams makes no sense (owner, 30 Nov):** "Tennessee is one of the easiest QB matchups. How can it be close?" Season: Williams 20.2 a game, Daniels 18.3 (about 10%); our model had 30% because this week's 56.5-total shootout boost was carried into later weeks. Next week now runs our model on that week's own game: Week 13 Daniels 21.6, Williams 19.5, "Start Daniels at QB; bench Williams".
- [ ] **News for workload (owner: "Yes, look at it", 30 Nov):** free, dated sources of injury and role news (returning starters, backup workloads), the biggest piece of the RB gap. Research job running.

## 2. Token savings (agreed 27 Nov 2026)
- [x] Trim CLAUDE.md to the rules and current numbers (53 KB → 10 KB); the full text is in `reports/rules_detail.md`.
- [x] Turn `own_model_exp.py` variants into config (`data/experiments.json`), so each run outputs a short result table: `own_model_exp.py run [names]`, and `full [names]` for the full check (logged below).
  - Add a **full check** at a cadence set by how likely the quick check is to be wrong. A full check rebuilds rows from raw data and covers every view: week by week, event subsets, player-season catch-up, and a live replay. Run it:
    - before adopting anything that changes inputs or rows;
    - whenever a quick result lands within 1 SE of a bar;
    - for each adopted change after 4 graded weeks and again at season end;
    - for everything monthly in season and once in the off-season.
- [x] Weekly research queue: ideas collect in §3, and one agent runs them each Tuesday after the games.

#### Full checks (`own_model_exp.py full`)

| date | variant | pooled | 2026 | targeted | views | result |
|---|---|---|---|---|---|---|
| 2026-11-28 | big_pl | RB -0.07% (-1.1) / WR +0.03% (+0.5) / TE -0.29% (-1.7) | RB +0.19% (+1.3) / WR +0.15% (+1.2) / TE -0.11% (-0.2) | RB -0.08% (-0.6) / WR +0.18% (+1.2) / TE -0.64% (-0.9) | weeks 10; events z: qb_change -0.72 teammate_out 0.32 returner -2.82 new_team -2.08; late over 0.72 under 0.56 | adopt WR |
| 2026-11-28 | big_career | RB -0.12% (-1.4) / WR -0.01% (-0.2) / TE -0.10% (-0.7) | RB -0.20% (-1.1) / WR -0.04% (-0.3) / TE -0.20% (-0.4) | RB -0.06% (-0.3) / WR +0.28% (+2.2) / TE +0.01% (+0.0) | weeks 10; events z: qb_change -1.31 teammate_out -1.06 returner 0.37 new_team -1.8; late over 0.37 under -1.05 | adopt WR,TE |
| 2026-11-28 | big_top | RB -0.04% (-0.5) / WR -0.03% (-0.7) / TE -0.05% (-0.6) | RB -0.08% (-0.4) / WR +0.11% (+0.8) / TE -0.34% (-1.1) | RB -0.01% (-0.1) / WR +0.12% (+1.1) / TE -0.13% (-0.7) | weeks 10; events z: qb_change 0.45 teammate_out -0.05 returner -0.04 new_team -0.26; late over 1.05 under 1.35 | adopt RB,WR |
| 2026-11-28 | big_calib_max15 | RB -0.35% (-2.9) / WR -0.18% (-1.9) / TE -0.01% (-0.4) | RB -0.54% (-1.4) / WR +0.01% (+0.0) / TE +0.00% (+0.0) | RB +0.14% (+0.6) / WR +0.14% (+0.6) / TE -0.03% (-0.4) | weeks 10; events z: qb_change 0.25 teammate_out -1.5 returner 0.32 new_team -0.69; late over 6.65 under -3.07 | no |
| 2026-11-28 | big_tier_offsets | RB -0.20% (-3.0) / WR -0.11% (-1.7) / TE -0.27% (-1.9) | RB -0.20% (-1.3) / WR -0.05% (-0.2) / TE -0.29% (-0.7) | RB -0.22% (-1.6) / WR -0.01% (-0.1) / TE -0.08% (-0.3) | weeks 10; events z: qb_change -1.5 teammate_out -2.92 returner -1.01 new_team -0.59; late over 0.04 under 0.19 | no |
| 2026-11-29 | ecr_remove | RB -1.55% (-5.0) / WR -1.31% (-5.7) / TE -0.95% (-3.6) | RB -1.70% (-2.2) / WR -0.50% (-0.9) / TE -1.04% (-1.3) | RB -1.37% (-1.9) / WR -0.67% (-1.1) / TE +0.64% (+0.9) | weeks 10; events z: qb_change -2.87 teammate_out -4.57 returner -1.67 new_team -5.11; late over -2.94 under 0.55 | no |
| 2026-11-29 | ecr_te_ros_pre | TE -0.28% (-1.4) | TE +0.66% (+1.1) | TE -0.31% (-0.5) | weeks 10; events z: qb_change -0.94 teammate_out -0.56 returner -0.78 new_team 1.15; late over -0.14 under -0.67 | no |
| 2026-11-30 | news_inj_level | RB +0.08% (+0.7) / WR +0.15% (+2.8) / TE -0.00% (-0.0) | RB +0.12% (+0.5) / WR +0.38% (+2.1) / TE +0.05% (+0.1) | RB +2.45% (+1.9) / WR +1.60% (+2.9) / TE +0.37% (+0.6) | weeks 10; events z: qb_change 1.65 teammate_out 0.74 returner 3.21 new_team 0.82; late over -1.42 under 1.32 | adopt RB,WR,TE |

## 3. Research queue (run weekly)
- [x] **Grade what the site published, now that every position runs on our own model (30 Nov).** `scripts/grade_ledger.py` scores the prediction ledger on actual points: MAE, bias ± SE (team-game clusters), share under, 10–90% coverage, chance-of-playing Brier, Sleeper on the same rows, before/after each position's switch, the same player's number either side of the switch (ledger history), lineup / late swap / waiver / K-DEF calls. Report: `reports/scorecard_2026.md` (+ .json). Re-run after each week: `python scripts/grade_ledger.py --git-ref origin/ledger`.
  - **Run 30 Nov 2026 (Week 12, MNF pending):** the ledger only holds Week 12 (it started 24 Nov) and only my rostered players: 15 graded rows, 7 of them published by our own model (QB 2, TE 3, WR 1, DEF 1, RB 0, K 0). No bias can be tested (no SE under 5 games, warnings need 3+ weeks).
    - Overall bias +2.4 ± 2.6 (DeVonta Smith's 56.0 alone is +2.9); QB/RB/WR/TE 50% scored under (target 50%), coverage 67% (target 80%). MAE 8.4 vs Sleeper 8.8 on the same 14 rows (z 0.6); Sleeper's pre-kickoff numbers from a 25 Nov build give the same (8.4 vs 9.1 on 12).
    - The switch itself moved the same player's number by QB −3% / −13% (Williams, Daniels), TE +30% / −8% (Warren, Okonkwo), WR +8% (McConkey), DEF 0%. In the right direction for Daniels (6.1), Warren (12.3) and Okonkwo (6.8), wrong for McConkey (5.8).
    - Lineup: the board said start Etienne and Strange over McConkey and Okonkwo at every build before Sunday's 18:00 lock; following it would have scored +10.1 (159.4 vs 149.3; best 167.7). No late swaps or waiver targets were published at the first lock; K/DEF "hold": 7 of 19 free-agent kickers outscored Bates (9.0, median 7.0) and 7 of 17 free-agent defenses outscored CLE (8.0, median 6.0).
    - No bug found. One gap fixed: the ledger didn't keep Sleeper's number, so the benchmark had to come from Sleeper's file after the games (edited: Strange, ruled out after his game, lost his projection). `ledger.py` now records `sleeper_pts`, `own_pts`, `mean_pts`, which model published each number (`own_model`), and each waiver target's week projection (test: `tests/test_ledger.py`).
    - Next: re-run each Tuesday. The ledger only grades ~15 rostered players a week, so a position needs several weeks before it has an SE (5+ team-games) and 3+ before a warning can fire; the Wrap's walk-forward scorecard remains the larger sample.
- [x] **Test the QB week ratio (owner asked, 30 Nov).** `model.qb_ros` scales a QB's live level by the component model's week-w / this-week ratio. Rolling origin 2021–26: predict weeks 1–5 ahead with the ratio vs flat vs the component model alone, on actual points; also try the same for RB/WR/TE ros. Adopt the best; report the QB level gap (own_model rates Williams 28% over Daniels, the component 13%).
  - **Run 30 Nov 2026** (`reports/research_2026_11_30.md` §4, `scripts/research_qbros.py`):
    - The live ratio beats flat: +0.94% (z 2.6, 5 of 6 seasons) and +2.0% a week ahead (every season). It stays as it is.
    - Damped ratios, the component alone and an opponent factor are no better.
    - The level gap: when own_model and the component disagree by 10%+, own_model's ratio averages 1.38, the component's 1.16, and the actual 1.25.
    - RB/WR/TE weeks weren't tested; they come from the volume model.
- [x] **Matchup data (owner, 30 Nov: "Titans give up much more than Jags").** Run 30 Nov 2026 (`reports/research_2026_11_30.md` §1–3):
  - The lines carry the opponent: QB opponent true SD 2.1 → 1.1 points after the lines, 0.6 after our inputs.
  - Play-by-play defensive rates (`scripts/def_rates.py`), allowed-over-projection, multiplicative forms and weaker `qb_proj` shrinkage: 207 tests, best +0.16% (z 1.4). None adopted.
  - Daniels' Week 12 was a −1.2 SD game: the TDs went to the back and the defense. No dated input pointed down.
  - Follow-up: alignment (slot vs wide) has no free dated source.
- [ ] **RB on our own model (owner asked, 29 Nov).** Our RB model is −1.2% vs the matrix pooled (z −2.5, 2 of 6 seasons; +1.5% on 2026). Leads: depth-chart moves within the week, listed starters, carry and goal-line shares when a teammate returns. Bring the switch back to the owner once RB passes `switch_verdict`.
  - **Run 30 Nov 2026** (`reports/research_2026_11_30.md` §5):
    - The gap is in returners (−8.7%, 45% of the gap), backs not listed RB1 (113%) and teammate-out rows (44%). Listed RB1s are level (+0.3%).
    - Tested and dropped, level or worse:
      - depth-chart moves (180 promotions, 158 demotions);
      - depth rank;
      - goal-line and red-zone shares among the backs expected to play;
      - an RB1 teammate back;
      - others' shares from games with a returning core back;
      - returner × depth / level / share;
      - matchup data.
    - What's missing is the expected workload from news.
    - K: own and opponent red-zone and field-goal rates, worse or nothing.
  - **Run 1 Dec 2026: free, dated news** (`reports/research_2026_12_01.md`, `scripts/news.py`, `scripts/research_news.py`):
    - Reachable and dated: nflverse injury reports (final practice and status only, no Wednesday–Friday detail) and nflverse weekly rosters (reserve, designated to return, game-day inactive). Blocked: ESPN, RotoWire, RotoBaller, CBS, NFL.com, PFR, FantasyPros, NBC, Reddit, the archive. Sleeper's news fields have no history.
    - Adopted (sound path): `nw_r_inj` and `nw_r_inj_shr` at RB and WR. A returner from an injury absence differs from one absent with no injury listing. RB +0.08%, WR +0.15% (z 2.8); returners +2.5% / +1.6%. RB vs the matrix: −1.21% → −1.13%; returners −8.7% → −6.0%.
    - Dropped, all within ±0.15%: practice path, reserve list, designated to return, return-week status and practice, injury type, 4+ missed, this week's report for everyone, the game he left hurt, a teammate returning or Questionable, pre-absence shares and expert ranks, and game-day inactives (an upper bound: +0.0%).
    - Injury returners' bias is fixable (pre-absence inputs take RB listed starters from 41% to 55% under), but MAE doesn't move: their outcomes are too spread out.
    - Follow-ups:
      - Sleeper's news fields (status, notes, injury start, practice, depth chart, news time) are now recorded on change in the ledger (`news`). Test them once a season is recorded.
      - What's left of the RB gap is backups (not listed RB1: −2.8%). The only free source of workload news would be text, and none is reachable.
- [ ] **Defense vs a new QB, by tier** (owner, 28 Nov 2026). The hunch: a defense facing a new starter scores more (picks, sacks), but new QBs come in levels.
  - Example: a highly rated rookie like Fernando Mendoza (an excellent college record, a high pick) should be closer to an established starter than a career backup like a team's second or third option.
  - What exists: `reports/kdef_qb.md` tested opp_new, opp_backup and opp_q flat (no tiers), and none was adopted. `def_components` found sacks follow the QB.
  - To test: tier the opposing new starter by prior quality using draft capital and college production (and the qb_quality prior by draft round): high pick or prospect, mid, career backup or late pick. Test DEF points, sacks and INTs by tier, rolling origin, on every new-starter game 2020–26, under both adoption paths.
  - Apply it generally to every defense and every QB change, not to named players.
  - **Run 28 Nov 2026** (`reports/research_2026_11_28.md`): a career backup's first start adds about +1.9 DEF points ex post (INTs z 3.1). High picks and veterans add nothing. `def_nq_late` was adopted as an own_model DEF input on the sound path.
  - Follow-up: before kickoff we catch only 65 of 179 new starters. Test an earlier expected-starter signal, such as a practice-report QB1 out or a Sleeper depth-chart change.
- [ ] **Same gap seen from Sleeper's side** (`reports/te_totals.md`): when Sleeper is 3+ points above us, we run low at every position (only 35–41% score under our median). Over-performers stay under-projected by about 5–6 points all season (the open problem in `reports/own_model.md`). Next to test: shrink less at the top of the range for players high in both usage and efficiency.
  - **Run 28 Nov 2026:** it isn't shrinkage. Our median is calibrated at the top, high-usage players included. All 13 variants were dropped.
  - The gap is information we lack. Next: a dated free source for roles and news (FantasyPros weekly ECR history, if one exists), and route share once it's published point-in-time.
  - **Run 29 Nov 2026:** dated expert ranks were adopted (RB/WR/TE). Sleeper-gap rows gained RB +3.4%, WR +2.7% and TE +0.9%. The over-performers' late residual fell only 5.8 → 5.5, and the stars at the very top (JSN, Puka) didn't move. What's left is the information about how high a star can go; no free dated source for it is known.
  - Follow-ups:
    - The owner decides whether WR switches to our model: it passes `switch_verdict` now, +1.1% vs the matrix.
    - Test the ranks in the matrix's own designs too (the benchmark).
    - TE YAC over expected (NGS, +0.32%, z 2.1 on top of the ranks) is a challenger candidate.
    - Re-test route share when nflverse publishes 2026 participation (`route_share.py available`).
    - Test trending adds once a season is recorded in the ledger.
    - Each off-season, refresh `data/training/ecr_hist.json.gz` from the archive and the live file's git history (`ecr_hist.py pack`).
- [ ] **Prospect value misses late-round breakouts** (owner, 27 Nov 2026). The prospect model (`keepers_fit.py prospect`) leans on draft capital, so it misses players like Puka Nacua: a 5th-round pick in 2023 whom nobody expected to become a fantasy WR1. Capture the potential being missed. Ideas to test:
  - college production: dominator rating, breakout age, yards per route run;
  - athletic testing: nflverse combine data;
  - landing spot: vacated targets, QB, offensive pace;
  - early-season usage: rookie snap and route share in Weeks 1–4;
  - preseason and camp reports, where free.
  Grade on past late-round hits and misses (2020–25 rookie classes), not just pooled error.
  - **Run 28 Nov 2026:** opportunity share (season and last 4) was adopted for WR and TE on the sound path. It moves Puka 2024→25 from 8th to 4th of his class, and draft capital's weight falls from −10.8 to −6.3.
  - Combine data, efficiency, landing spot and rookie Weeks 1–4 snaps were dropped.
  - No free player-level college source is reachable. Route share isn't point-in-time.
  - The pre-NFL miss (Puka at the 2023 rookie draft) belongs to the off-season draft item.
- [ ] Rookie and young-player prospect value, for keepers, and for the draft in the off-season.
- [ ] Draft functionality (off-season).

## 4. Future
- [ ] **Multi-user:** let any league member (any user) use the app. The owner suggests this as a project for when he has tokens left over before a reset.
