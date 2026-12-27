# Backlog archive (finished items, moved from BACKLOG.md on 4 Dec 2026)

Items done, adopted, merged, or closed as "not adopted" with no open follow-up, under the headings they had in `BACKLOG.md`. A parent line that still has open children stays in `BACKLOG.md` too and is repeated here for context. A moved item that had been built without being ticked reads "[x] (built: <citation>)", naming the code or report that shows it done. A "[ ]" line here is only a parent repeated for context; it is open in `BACKLOG.md`. Open work: `BACKLOG.md`.

## Execution plan (ranked; owner, 2 Dec 2026)
| # | Item | Kind | Time | Chance it helps | State |
|---|---|---|---|---|---|
| 1 | QB changes that aren't changes; Auto-subs / Late swap card in one line plus numbers (§0 "POINT TWO") | Page, simple | S | Certain (owner-reported) | **Done**, merged 2 Dec (pull request 41) |
| 2 | Hurt in the game just played, every injury: this week's measured chance; lineup line and empty slot agree with the card; QB value if he plays (§0 "FIRST ON RESUME") | Model + page | S left | Certain on calibration (Brier 0.463 → 0.246, z 15) | **Built, reviewed, fixed** 2 Dec (six small jobs, one review, one fix); pull request 42 open |
| 3 | Auto-sub priced into the slot, and waiver targets count the auto-sub (rule 8); "future" class and stream-with-no-drop contradictions | Decisions | M left | High: fixes the faulty Waivers reasons | **Built, reviewed, fixed** 2 Dec, same pull request as row 2 |
| 3a | Shared check tools in `scripts/dev/` (12 boards from the cache before and after with a text diff, the mutation run, the gate with the network blocked), so no agent writes its own harness again (§2 "Where the tokens go") | Tooling | S | No model gain; cuts every later job's cost | **Built** 2 Dec (18 tool calls); in the same pull request |
| 4 | Concise text on every other card and suggestion, with a length check in the page test; and the page faults the row-1 review found on other teams' boards (§3 "Page faults seen on other teams' boards"); and the page items left by rows 2–3 (§3 "Left by the auto-sub and hurt round": the "auto-sub" chip label, the hurt notes over the cap, one wording for one chance) | Page | S–M | Certain | **Done**, merged 2 Dec (pull request 43) |
| 5 | Show each later week's opponent and its rank beside the number (Future lineups, Coming weeks, waiver and drop rows) (§3 "Later weeks ignore the schedule") | Page | S–M | Certain as display; no model claim | **Built** 2 Dec (two jobs, 58 tool calls; page reviewed by the chief of staff); pull request open |
| 6 | Delivery factor: later weeks count what a player delivers, missed games included; then rerun the hurt family for later weeks (§3) | Model | M left | High: measured 91% next week falling to 78% | **Built, reviewed twice at high effort, fixed** 2 Dec; pull request after 46 merges. The hurt-family rerun for later weeks is still to do |
| 7 | Challengers scored on our own model (review only) | Learning loop | S | Medium: lets tests promote changes on the live model | **Reviewed and fixed** 2 Dec (independent review: stale verdicts in the evidence file, a broken arch_eval call; both fixed); no change promoted now |
| 9 | Ranges from role stability; fix the 10–90% coverage (67% against 80% on the ledger) (§3, I4) | Model research | S–M | Medium–high on coverage | Done 3 Dec: coverage was 81.6% overall, wrong by position; the card's range now has its own spread (+1.01% pinball, z 8.6); role stability added nothing (`reports/research_ranges.md`) |
| 10 | Monotone median offsets | Calibration | M left | Medium | **Adopted** 2 Dec: "interp" on the sound path (owner: "Do the interp"); reversals 7,464 → 85 |
| 13 | CI: numpy job, daylight-time crons, live tests off the deploy path (careful review: it changes the deploy workflow) | CI | S | No model gain; fewer skipped tests and missed builds | **Reviewed** 2 Dec (ok; integrated by its diff, the conflict in the test list resolved into `OFFLINE_TESTS`) |
**Model per item (owner, 2 Dec 2026: switched the session to Opus 5.5 on medium "because of the usage"; "continue first with everything that opus 5.5 on medium is sufficient for. We will switch to fable and do the tasks for it later then"; agreed plan: "We will continue as you suggested").** Opus 5.5 medium now: row 5 (schedule display), the Coming weeks/Future lineups 0.5 cut-off, the waiver fixes (star stream drops, stacked K/DEF steps, a stream with nobody to drop), then rows 7, 13, 14 and 10. Decision-logic items keep an independent review agent. Switch to Fable around Thursday 3 Dec so row 6 (delivery factor) lands before the Week 14 waiver runs, then rows 8, 9 and 12. Fable effort: medium for builders; high only for the independent review of a model change, if the owner says so (no per-agent effort change otherwise).
**Model per item, 3 Dec (owner: "Can I switch to opus again?" then "Yes, queue only Opus work until I switch back").** Opus 5.5 now: page and wiring work only (the conciseness sweep on Waivers, Wrap, Trades, Coming weeks and League; build-side texts still quoting chance-weighted numbers; the board-wide "if he plays" smoke check once the wrap rebuilds; the small-win rule in code; the bench close-call mark). Held for Fable: the full checks on the four small-win candidates, the hurt-family rerun on a Monday-only level, the own-built indicators (rows 8, 12).
Order between 2 and 3: they need each other's files, so they are merged first and fixed in turn on one tree, then go up as one pull request after row 1. Each UI change also needs the page smoke test (`tests/test_page.py`) updated.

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
- [ ] **Codebase review and tech-debt fixes** (owner, 30 Nov: "Run the build, and then we need a code base review. I don't want to leave tech debt as we continue developing at a rapid pace. Our model is the focus etc. The review must be encompassing and have deep dives. Manage the agents that do it"). Review done 30 Nov (10 reviewers + 10 verifiers, `reports/code_review_2026_11_30.md`): 124 confirmed findings, a six-phase fix plan. 
  - [x] **Late swap named a starter as the backup (owner, 1 Dec, screenshot: "The suggested swap of Pickens for Smith if out is wrong. Pickens in the lineup already. Fix it").** The only later player was a starter; benching him to hold cost 4.8 points, so the swap wasn't adopted, but the card and the suggestion still said "swap in Pickens". Now a starter is a backup only when the swap is adopted (1 point or less); otherwise a bench player is named, or the entry says none is left and why (`model._swap_plan`; tests in `tests/test_offline.py`, `LateSwapCoverage`).
- [x] **Questionable starters get an auto-sub, not a late swap (owner, 1 Dec, after the Phase 2 merge: "The pickens, smith thing. No. Just no. When a player is questionable, there can be a suggestion to set an auto-sub, like moving smith to flex and setting his auto sub to whoever is projected best. Fix this first"; then "Tell me when the auto-sub PR is green", "How about making those two one MR?", "Keep them separate then").** Built, reviewed and fixed (`model._auto_subs`, `tests/test_auto_sub.py`); its own pull request. The league allows 2 auto-subs a week (`max_subs`); any starter can have one; the sub must fit the starter's slot, so moving him to FLEX widens the choice; both lock at the earlier kickoff; set in the Sleeper mobile app.
  - [x] Confirmed by the owner, 1 Dec: "We do let a sub who plays earlier cover a later starter if set as auto sub prior to their kickoff." So `sub_start_time_eligibility: 0` means the sub may play earlier, and the pair must be set before the earlier kickoff.
  - [x] (built: scripts/model.py slot_value, lineup_worth; CLAUDE.md rule 5 "Slot worth") Follow-up: price a questionable starter's slot with his auto-sub (chance × his value + (1 − chance) × the sub's) in the lineup choice, the matchup odds and waiver importance; record auto-subs in the ledger.
- [x] **A status left over from the game he was hurt in is not a certain miss (owner, 1 Dec: "Strange suffered a concussion. If he can get through the protocol, he can play this week").** Running. The board read his left-over Sleeper "Out" as out of Week 13 for certain (0%, then 33% by Week 14). Counted on 2020–26: after a new concussion listing, 32% of RB/WR/TE play the next game, 67% are back by the one after and 80% by the third (237 cases). The job fits that state from history and serves it until the week's report rules on him.
  - Done for later weeks (concussions): Strange's Weeks 14–17 go from 3.1, 5.8, 6.9, 7.6 to 6.5, 7.5, 8.2, 8.4; his drop value from 5.2 to 6.6 a week. The first version fitted only players who ended the week with a game status and left out those cleared by Friday (the reviewer caught it): 22% → 46% play the next game once they are counted.
  - [x] **This week's chance.** Live since 2 Dec (`matrix.hurt_this_week`); expected-points test added 4 Dec (`reports/research_hurt_this_week.md`: +31.7% squared error, z 6.2, every season).
  - [x] (built: rerun done 3 Dec, not adopted, reports/research_hurt_later_rerun.md; its new tests stay open in BACKLOG.md §3) Other injuries: 46% play the next game but the page says 0% then the Out curve; the family lost on points because returners score under their level. Retest with the healthy-delivery factor.
  - [x] (built: scripts/waivers.py WeekMoves; CLAUDE.md rule 8 "A target is any free agent who raises my lineup's expected points") **Waiver targets count the auto-sub (owner, 1 Dec: "When a player is projected higher than a starter of mine, he should be a waiver target, right? Otherwise, if he would replace the auto-sub, still a waiver target. We want the most points. Your reasoning seems faulty").** He is right: I said Allgeier "wouldn't start" once Etienne covers Smith and to treat the claim with caution. The right test is the lineup's expected points with the auto-subs planned again as if the free agent were on the bench: Allgeier (9.3) is a better sub than Etienne (8.0), worth about 0.35 × 1.3 = 0.5 points this week, on top of his rest-of-season gain over the drop. Next job after the auto-sub slot pricing lands: lineup importance re-plans the auto-subs with the candidate; the reason text says which way he helps ("better auto-sub for Smith than Etienne").
  - [x] (built: scripts/model.py SAY_MAX, healthy_words; scripts/qb_changes.py check rows; plan row 1, pull request 41) **NEXT, POINT TWO: concise page text, and QB changes that aren't changes (owner, 1 Dec, two screenshots: "For the auto-sub. Dude. Seasoned nfl fantasy managers. Concise with maybe some data to back it up, not a article. QB changes showing a change from and to the same player? Fix it. Put this as point two in what will be worked on next").**
    - [x] (built: scripts/model.py SAY_MAX, _say; tests/test_auto_sub.py) The Auto-subs card ran to six lines ("Set Travis Etienne Jr. (8.0) as DeVonta Smith's auto-sub. If Smith is inactive, Sleeper puts Etienne in for you. Set it in the Sleeper mobile app before... Etienne plays first, so the pair locks at his kickoff, before Smith's inactives are out...; if Smith sits, Etienne's points count."). Readers are seasoned managers: one line of action plus the numbers that back it, e.g. "Auto-sub: Etienne (8.0). Smith 65% to play, 13.3 if active. Set by Sun 20:00." No explaining how Sleeper works. The rule is general: every card and suggestion on the page gets the same treatment (decision, then the data; nothing a manager already knows), with a length check in the page test so it can't creep back.
    - [x] (built: scripts/qb_changes.py change/check kinds; tests/smoke.mjs same-man check; plan row 1, pull request 41) QB changes listed "LAC: DJ Uiagalelei → DJ Uiagalelei" and "SF: Mac Jones → Mac Jones". A team whose expected starter is the same man as its last game's starter is not a change. Fix the rule in `scripts/qb_changes.py` for every team (if the point is that he is new this season, show who he replaced, e.g. the regular starter → him, with how many starts he has made), and add a test that no entry ever has the same player on both sides.
    - Diagnosis (2 Dec, from the saved board): both rows are "check news" rows, not changes. Sleeper's depth chart still lists the regular starter first (Herbert, Purdy) while we expect the man who started last game. Three faults, all general: (a) the page prints `old → new` for every row, whatever its kind (`index.html`, the `qb_changes` block); (b) `qb_changes.rows` builds the reason from `prev_starter`, so "DJ Uiagalelei ruled out (injury report)" names the wrong man: the report ruled out the regular starter, whom `qb_context` skipped and does not pass on; (c) a Sleeper QB1 who is himself ruled out (`scripts/status.py`) is not a disagreement and should raise no row. Fix: `qb_context` returns who was skipped and why; a row is a change only when new ≠ last game's starter; a same-starter row appears only when Sleeper's QB1 is available, and then reads "LAC: Sleeper lists Herbert first; we expect Uiagalelei (2nd start)". Tests on synthetic teams: no row with the same man on both sides, the reason names the skipped QB, no row when Sleeper's QB1 is ruled out.
    - Order of work (owner): 1. waiver targets count the auto-sub; 2. this; 3. the delivery factor; then the paused learning-loop, CI, calibration and test-gap jobs.
  - **Working rule from now (owner, 1 Dec):** fewer agents at once; finish a task, put its pull request up, and start the next on top without waiting for the merge.
  - **FIRST ON RESUME: the Strange fix must not be a one-case fix (owner, 1 Dec: "Ensure the Strange fix is not tunnel view fixed. We spoke about this, the examples I give should be used to fix underlying issues and not zone in on a singular player necessarily").** What is merged is general code but narrow in effect: the "hurt in the game just played" curve is served for concussions only (`returns.HURT_SERVED`), a split chosen after looking at the results, and this week still counts every such player as Out. The underlying issues, for every player and every injury:
    - [x] (superseded: owner 4 Dec "Every injury is different and should be handled as such"; new acceptance in BACKLOG.md §5) Acceptance: no constant, list or test that is true only for concussions or only for a tight end; the before/after table covers every rostered player in the state on all 12 boards, not one name.
    - [x] (built: scripts/matrix.py hurt_this_week; data/returns_params.json) A status left over from the game he was hurt in is read as a ruling. Across all injuries 46% play the next game; the page says 0%, then the Out curve. Serve the fitted state for every injury, this week's chance included (the paused job `worktree-wf_a9e7f210-42d-2` does this week for concussions only: widen it before it merges).
    - [x] (built: scripts/delivery.py delivery; scripts/waivers.py delivered; plan row 6) Why the all-injury curve lost on points: every later week counts in full, while players deliver 91% of their level next week falling to 78% (returners less). That is the real gap, for healthy players too. Fit the delivery factor in the rest-of-season path (`Ctx.ros_live`), then retest the curve for all injuries; expect the concussion-only split to go.
    - [x] (built: CLAUDE.md Value, "Adopted on calibration, Brier"; reports/research_hurt_this_week.md) The chance of playing is a probability: grade it on calibration everywhere, not as a points forecast (the reason "0 this week" survived).
  - **SAVE POINT, 1 Dec evening (owner: "Usage limit. Save everything and stop. Also, use fable 5.2 as I selected even in subagents when we continue").** Six jobs were stopped mid-run. Their work is committed and kept reachable from this branch by history-only merges (`git log --merges`: the second parent of each "Save point" commit is the job's branch tip); the files on this branch are exactly main plus this backlog. To resume: recreate each job's branch from its tip, restart this branch from main, and finish each job as its own pull request. Agents run on the model the owner selected for the session, with no per-agent override.
  - **Phases 3 to 6 (owner, 1 Dec: "Continue with the phases in parallel").** Run in waves of jobs whose files don't overlap, each built, independently reviewed and fixed.
    - **Wave 1, running:** 3b the champion/challenger loop on our own model (`challengers.py`); 3d + 5b CI: a numpy job so the leakage tests stop skipping, daylight-time team-news crons, live tests off the deploy path, `ci_gate` counting only real builds; 4d monotone median offsets (`own_model.py`, research, adopted only by the rule); 6c the test gaps (rules 1 to 3, matrix rows point-in-time, trades, defence scoring and the fetch layer, waiver decisions).
    - **Also running (follow-ups to today's fixes):** the auto-sub priced into a starter's slot (lineup, waiver reasons, matchup odds); this week's measured chance for a player hurt in the game just played.
  - **Phase 2 pull request: louis-swanepoel1/nfl_fantasy#38** (opened 1 Dec; CI green on the first head). All four agent jobs merged and reviewed: return timelines (two reviews), round B board, views and model-inputs groups, plus an integration review of the whole branch.
    - [x] (built: scripts/waivers.py priced_ros; CLAUDE.md "One absence rule on every card") Last job before merge (running): one absence rule on every card, any position, and Future lineups and Coming weeks read it (integration review: a ruled-out QB was full value on his card and in Future lineups while Trades marked him down; Future and Coming disagreed on a player ruled out after he played).
  - **Phase 2, round B, first wave done** (owner, 1 Dec: "Can we deploy parallel agents or is that bad for token usage and quality of work?", then "Run the next round in parallel then"). Three file groups in parallel, each with its own reviewer: the board, sims and suggestions; Future lineups, Coming weeks, wrap, ledger grader and research lineup copies; statuses inside the projection pipeline. A second wave (waivers, trades, returns, the page) follows the return-timeline job.
    - [x] (built: scripts/waivers.py, trades.py import lineup and status, returns.py imports status; model.UNAVAILABLE gone; page rows L19/S34 stay open in BACKLOG.md) Switch callers to `lineup.py` and `status.py` in file groups from `reports/lineup_status_inventory.md`, each with a before/after diff on a saved board.
- [x] (built: scripts/league_boards.py; index.html team picker; CLAUDE.md "Every league member's board") **FIRST: other users can use the app/site (owner, 30 Nov: "Start with backlog items… First item… Should be other users can use app/site").** Every member of the league opens the site and picks their team; each gets their own This week, Waivers, Trades, Keepers, Wrap and suggestions. Later: any Sleeper league.
  - **Owner first (owner, 30 Nov):** "My profile must be prioritised in GitHub builds if user count affects whether or not the build finishes. I am the one paying and the main user. For them this is a gift." The owner's board is always built first and complete; other teams are best-effort within a time budget, never fail or delay the build, keep their last good board when skipped, and get fewer builds before the owner does.
  - [x] **Build side (30 Nov):** every team's board in `data/boards/{roster_id}.json` plus `data/teams.json`; league-wide work once (`scripts/league_boards.py`, `model.shared`); the owner's board first and never held up by the others (owner, 30 Nov); deployed by `board.yml`.
  - [x] **Page (30 Nov):** team picker (`?pick` list, remembered per device, `?team=`, "Switch team" first in More), the chosen team's name as the header title and every view from its board, a stale notice for another team's board over 30 hours old, and a message plus the team list for a missing board. The owner's plain link is unchanged (no picker, no `teams.json` fetch). Records in the list come from a board's league odds; `teams.json` could carry them (build side) to save the background `board.json` fetch on `?pick`.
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
- [x] **Matchups are nearly flat (owner, 30 Nov):** "Titans give up much more than Jags; there is a set or sets of data we are missing. This week you projected Daniels too high too." TEN allow 27.4 QB pts a game over the last 5 (most), JAX 14.2; Daniels' 1.19x matchup moved him +1.2% (17.9 projected, 6.1 scored). Done (`reports/research_2026_11_30.md`): the lines already price the matchup; 207 defensive-data tests, none adopted; the QB week ratio passes; next week now runs our model directly.
- [x] **Every week a must-win? (owner, 30 Nov):** "How can every week be a must win with a 56% chance of playoff if winning this week, and 60 the next? It's confusing. Rather something like, 3 win points over the next 6 likely goes to playoffs or something in that line. Other matchups obviously matters for the top and bottom six, but your percentages are wack." League shows "Your path to the playoffs" (win points needed, from the simulation); must-win labels removed; the season odds now use this week's scored points (Week 12 was a 46% coin flip there vs 99.9% live).
- [x] **Daniels vs Williams makes no sense (owner, 30 Nov):** "Tennessee is one of the easiest QB matchups. How can it be close?" Season: Williams 20.2 a game, Daniels 18.3 (about 10%); our model had 30% because this week's 56.5-total shootout boost was carried into later weeks. Next week now runs our model on that week's own game: Week 13 Daniels 21.6, Williams 19.5, "Start Daniels at QB; bench Williams".
- [x] **News for workload (owner: "Yes, look at it", 30 Nov):** free, dated sources of injury and role news (returning starters, backup workloads), the biggest piece of the RB gap. Done (`reports/research_2026_12_01.md`): injury-returner inputs adopted at RB/WR; text news is blocked here; Sleeper's news fields now recorded in the ledger.
- [x] **Small jobs, fresh agents (owner, 30 Nov):** "Don't overuse a single agent. Limited work per agent and redeploying a new agent will achieve better results… This must always be done in the building of this app." Recorded in CLAUDE.md (Working agreement); multi-user split into a build phase and a page phase.
- [x] **Wire the adopted later-weeks rule (after multi-user merges):** `scripts/later_weeks.py` (RB/WR/TE weeks after next = (next week + neutral game)/2, +0.91% vs live, z 6.3, all six seasons; `reports/research_later_weeks.md` has the exact hooks for `matrix.live`, `model.build_board` and `waivers.py`). Done 1 Dec with the Etienne/Sampson bug: `matrix.live` adds `neutral`; `model.Ctx.skill_ros_live` values every RB/WR/TE (my players, free agents in `waivers.py`, trade targets in `trades.py`) the same way; return timelines scale those weeks (`waivers.returns_adjust`). Test: `tests/test_offline.py` LikeForLike.
- [x] **Drop Etienne for Sampson makes no sense (owner, 1 Dec):** "Etienne looks like the lead back with a solid floor and goal-line work. Sampson is in a committee." Root cause: the target and the drop were valued by different methods. Etienne (rostered) had next week from our own model; Sampson (free agent) had every week from the volume model × `matrix.scale` (k clipped at 0.5–1.5), the method tested worst for later weeks. Fixed by the wiring above. The owner's follow-up (Etienne still ramping up after his absence) was tested: `reports/research_return_ramp.md`.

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
| 2026-11-30 | k_ppa_imp2 (`research_k.py --only full`; K isn't in the config harness) | K +0.44% (+2.5) | K +1.05% (+2.0) | — | rows rebuilt from raw (FIELDS_VERSION 11); weeks 10 (9 better); vs the matrix −0.35% → +0.10% (+0.35); switch_verdict yes | adopt K (sound) |
| 2026-11-30 | rb_backfield | RB +0.48% (+3.2) | RB +0.71% (+1.5) | RB +0.68% (+3.2) | weeks 10; events z: qb_change 1.62 teammate_out 0.98 returner 1.4 new_team -1.39; late over -0.72 under 0.1 | adopt RB |
| 2026-11-30 | rb_esh | RB +0.23% (+2.1) | RB +0.29% (+0.9) | RB +0.36% (+2.3) | weeks 10; events z: qb_change 0.6 teammate_out 0.63 returner 1.28 new_team -0.92; late over -0.69 under -1.55 | passes; in rb_backfield (the pair is adopted) |
| 2026-11-30 | rb_snap_jump | RB +0.22% (+1.7) | RB +0.33% (+0.9) | RB +0.35% (+1.9) | weeks 10; events z: qb_change 1.49 teammate_out 0.74 returner -0.06 new_team -1.33; late over -0.16 under 1.33 | passes; in rb_backfield (the pair is adopted) |

### Where the tokens go (owner, 2 Dec 2026)
Owner: "Tokens are being consumed at a ridiculously rate. The thoroughness I do really enjoy, but can we do this more efficiently? What is costing us the most?"

Measured from the agents' own usage records (23 agents, 30 Nov to 2 Dec):

| Job | Agents | Tool calls | Re-read tokens | Written tokens |
|---|---|---|---|---|
| QB changes + card words (a page change) | build, takeover, review, fix | 557 | 145M | 0.87M |
| Hurt in the game just played | build, 2 reviews, fix | 463 | 135M | 0.65M |
| Auto-sub slot pricing | 2 builds, 3 reviews, 2 fixes | 788 | 158M | 0.89M |

- **The cost is re-reading.** Each tool call re-reads the agent's whole conversation (250,000 to 380,000 tokens a call for the long agents). A 240-call build cost 91M; a 22-call fix cost 2.5M. Halving an agent's length cuts its cost by well over half.
- **What fills the calls:** each agent writes its own test harness, builds all 12 boards twice, runs 30 to 40 mutation checks and fuzzes tens of thousands of rosters, then the reviewer and the fixer each learn the same files again from nothing. The fix round also closed minor findings.
- **Small costs:** `CLAUDE.md` (about 12,000 tokens) is 4% of a long agent's call. Not worth cutting rules for.
- **Adopted (CLAUDE.md, Save tokens):** call budgets (60 build, 40 review, 30 fix), one mechanism per agent, fix round for blocking findings only, shared check tools in `scripts/dev/`, checks sized to the change.
- **First run under the new rules (2 Dec, rows 2–3):** 8 agents in turn (six builds, one review, one fix), 300 tool calls, 90M re-read tokens, 1.0M written, about 3 hours. The same two jobs had already used 1,251 calls and 293M before the rules, without finishing. A call still re-reads about 0.3M tokens, so the saving comes from fewer calls, not cheaper ones. Every agent stayed inside its budget (29 to 55 calls).
- **Decided (owner, 2 Dec 2026: "Review page-only changes yourself, keep reviewers for the rest"):** a words-only or page-only change is reviewed by the chief of staff (the whole diff, and the before/after text of all 12 boards). An independent review agent stays for decision logic and model changes.

## 3. Research queue (run weekly)
- [ ] **Return timelines: follow-ups from the no-game-missed fit (1 Dec, `reports/returns.md`).** Measured while fitting the curve, not built:
  - [x] (built: scripts/delivery.py delivery; scripts/waivers.py delivered; reports/research_delivery.md) **Healthy players don't deliver every later week either.** A healthy player delivers 91% of his level next week, falling to 78% by week +5 (missed games, lost roles), but every later week counts in full. That is why "half" beats the return curve on raw points (−2.5%, z −1.0) while losing badly on calibration. The general fix is a delivery factor in `Ctx.ros` for everyone; test rolling origin on weeks +2 to +5.
    - **Run 2 Dec 2026** (`reports/research_delivery.md`, `scripts/delivery.py`, not wired): measured 92% next week → 85% at +5 (78% not reproduced); it is the chance of playing, the level when he plays is 1.00. Level × d passes both paths as a level shift (+3.6% absolute, +3.0% squared error, every season) but reorders nobody usefully (flipped pairs right 46–52%); state cells not recommended (the returner cell passes the sound path on error and orders WRs worse). Next: independent review, then wire `delivery(position, horizon)` into sums only.
  - [x] (built: scripts/matrix.py hurt_this_week; scripts/returns.py report_pending) **Hurt in the game just played.** A Sleeper "Out" left over on Monday is read as out for the next game (0%, then the curve). In 340 past cases 21% played the next game. Fit it as its own state from `left_injured`, so the number doesn't flip when stats publish, and so a QB (24% on the fallback) and a receiver (0%) are read the same way.
- [ ] **Later weeks ignore the schedule (owner, 1 Dec: "upcoming schedule makes me think Okonkwo can be dropped next week instead of Strange"; then "If I mention something not taken into account, make a backlog note to incorporate it").** Weeks after next are (next week's value + our model on a neutral game) / 2, held flat, so a run of hard or soft opponents isn't in the number. Okonkwo's Weeks 14–17 opponents rank 5th, 19th, 2nd and 7th toughest against tight ends; Strange gets the softest (WAS) in Week 17.
  - [x] (built: scripts/sched_view.py; CLAUDE.md "Schedule tags"; the narrower model test stays open in BACKLOG.md) Whatever the test says, show it: each later week's opponent and its rank against the position beside the number in Future lineups, Coming weeks, waiver targets and drop rows, so a schedule call can be made by eye.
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
- [x] **Test RB/WR/TE later weeks (chief of staff, 1 Dec).** `ros.weekly` beyond next week came from `skill_ros` (the volume model's week × k = `matrix.scale`, 0.5–1.5), never tested. It feeds Future lineups, rest-of-season and trade values, bids and league odds.
  - **Run 1 Dec 2026** (`reports/research_later_weeks.md`, `scripts/research_later_weeks.py`): rolling origin 2021–26, weeks +2 to +5, 59,606 graded rows, point-in-time (own_model fitted before the origin, `model.Ctx` cut at it, no lines after next week).
    - The volume model's week-to-week moves hurt: our level held flat beats it scaled by the volume ratio. The live method was the worst that uses our own level.
    - **Adopted (2-SE): later weeks = (next week's value + our own model on a neutral game) / 2, held flat.** +0.91% vs live (z 6.3, all six seasons, 2026 +0.29%); RB +1.5%, WR +0.6%, TE +0.7%. `scripts/later_weeks.py`, `tests/test_later_weeks.py`.
    - RB 2026 is −0.85% (z −1.0): watch it.
    - Challengers under the 0.5% floor: a fitted stack with his season average (+0.29%, z 3.5); week w's own run on estimated lines (+0.06%).
    - To wire in (chief of staff): `matrix.live` adds `neutral`, `build_board` calls `later_weeks.weekly`, `waivers.py` does the same for free agents, and CLAUDE.md "Rest of season" is updated (hook in the report).
- [x] **Matchup data (owner, 30 Nov: "Titans give up much more than Jags").** Run 30 Nov 2026 (`reports/research_2026_11_30.md` §1–3):
  - The lines carry the opponent: QB opponent true SD 2.1 → 1.1 points after the lines, 0.6 after our inputs.
  - Play-by-play defensive rates (`scripts/def_rates.py`), allowed-over-projection, multiplicative forms and weaker `qb_proj` shrinkage: 207 tests, best +0.16% (z 1.4). None adopted.
  - Daniels' Week 12 was a −1.2 SD game: the TDs went to the back and the defense. No dated input pointed down.
  - Follow-up: alignment (slot vs wide) has no free dated source.
- [x] **RB on our own model (owner asked, 29 Nov).** Superseded on 30 Nov: RB runs on our model by the owner's standing rule (`data/own_switch.json`, all on).
  - Researched 30 Nov and 1 Dec (`reports/research_2026_11_30.md` §5, `reports/research_2026_12_01.md`): RB vs the matrix −1.21% → −1.13%; returners −8.7% → −6.0%.
  - Adopted: the injury-returner inputs `nw_r_inj` and `nw_r_inj_shr` (RB, WR).
  - Dropped: depth-chart moves, depth rank, goal-line and red-zone shares, a returning RB1, and the practice and reserve paths.
  - What's left is backups' workload, which only text news carries. No free dated source is reachable.
  - **Dec 2026: the backups** (`reports/research_rb_2026_12.md`, `scripts/research_rb.py`):
    - The backup gap is ranking, not level. Our backups are calibrated in every role (median error ~0, ~50% under); an ex-post offset per role closes 0% (MAE 3.855 → 3.854 vs the matrix's 3.758). Rank correlation 0.552 vs 0.576. Concentrated in change-of-pace backs (47% of the gap), backups to a bell cow (team RB1 share 70%+: 78%) and RB1-Questionable weeks.
    - Adopted (sound path; full check +0.48%, z 3.2, every season, 2026 +0.71%, backups +0.68%): `om_rb_esh` (experts' share of the backfield) and `om_b_snap_jump` (last game's snap jump, 0 for a returner). RB vs the matrix −1.13% → −0.63% (2026 +2.2%). Worse: new-team backs −1.1% (z −1.4).
    - Dropped: role offsets and tiers, RB1 status × shares, team/coach RB1 share, volatility, pass-down role and third-down share, separate fits (−1.2%), two-stage (−2.5%), and on top of the pair: opportunity jump, ROS share, rank gaps, RB1's weekly vs ROS rank. K: nothing quick.
    - RB's `switch_verdict` now fails only on the pooled loss (0.63% > 0.5%; wins or ties in 4 of 6 seasons, 2026 a win).
- [x] **Defense vs a new QB, by tier** (owner, 28 Nov 2026). Done 28 Nov (`reports/research_2026_11_28.md` §2).
  - A career backup's first start is worth about +1.9 DEF points (INTs z 3.1). High picks and veterans add nothing.
  - `def_nq_late` is adopted as an own_model DEF input (sound path).
- [x] **Same gap seen from Sleeper's side / big seasons** (`reports/te_totals.md`).
  - 28 Nov: it isn't shrinkage; all 13 variants were dropped.
  - 29 Nov (`reports/research_2026_11_29.md`): dated FantasyPros ranks were adopted at RB/WR/TE (2-SE path). Sleeper-gap rows gained RB +3.4%, WR +2.7%, TE +0.9%.
  - Next Gen Stats added nothing. The over-performers' late residual fell only 5.8 → 5.5 (JSN and Puka didn't move up).
  - WR switched to our model on 29 Nov.
- [x] **Prospect value misses late-round breakouts** (owner, 27 Nov 2026; Puka Nacua).
  - **28 Nov:** opportunity share adopted at WR and TE (sound path).
  - **Dec 2026** (`reports/research_prospects_2026_12.md`): WR adds the FantasyPros dynasty rank and the off-season context (vacated targets, drafted rookies at his position, a team change), on the 2-SE path.
    - +9.3% (z 2.2), better in all 4 held-out seasons. Keeper error 4.45 → 4.11 (carryover 5.46).
    - Puka after 2024 goes from 4th to 2nd of his class.
    - Dropped: usage trend (sound, not chosen), healthy-game target share, efficiency (YPTPA), the rookie-page rank, QB context and the dynasty rank move.
    - RB with the dynasty rank is only level with the carryover (z 0.1), and TE is worse; both are unchanged.
  - Puka's pre-NFL miss (the rookie draft) is the off-season draft item.
- [x] **K on our own model: close the gap to the matrix** (chief of staff, Dec 2026). own_model K was −0.35% vs the matrix (our K model + Sleeper's projection). Decompose the error; test a team drive model (drives × stall rate in range), the distance mix (kicker leg, coach 4th downs), weather × distance, kicker accuracy by distance, XP volume, the opponent's red zone as a stall model, dome × distance, new kickers.
  - **Run Dec 2026** (`reports/research_k_2026_12.md`, `scripts/research_k.py`, `scripts/k_pbp.py`):
    - The gap was accuracy and scoring shape, not volume. Low-skill kickers held 99% of it (own over-projected weak kickers, under-projected good ones); Sleeper's extra information loaded on kicker skill (r 0.22) and points a try (r 0.20).
    - Adopted (sound path): `om_k_ppa` (expected points a try: distance mix × make chance × 3/4/5/−1) and `om_k_imp2` (implied squared; kicker points flatten at high totals). +0.44% (z 2.5), wins or ties every season. K vs the matrix: −0.35% → +0.10%; it now passes `switch_verdict`.
    - Level or worse, alone and on top: play-by-play drive and stall-rate models, team and opponent; 4th-down go rates; weather and dome × distance; XP volume and two-point rate; games kicked and new to the team (first game for a team −0.12%, z −2.3).
- [ ] **Written news for expected workload** (owner unlocked ESPN, RotoWire, NBC/Rotoworld, CBS, NFL.com, Reddit and the archive on 30 Nov). Aim: RB backups, returners and role changes announced in the week.
  - **Open:**
    - Wire the build hook (`news_text.live` in `features.live_signals`; `"news_text"` in `build_board.write_signals`).

### Page faults seen on other teams' boards (review of the QB-changes and Auto-subs job, 2 Dec 2026)
Found by the independent reviewer on the 12 cache-built boards; all are on main already and none is on the owner's board. They go with row 4 of the plan.
- **A lineup line that ends in "and".** Teams 5 and 6: "Start Downs at FLEX and Samuel at FLEX; bench Gordon, Watson and". The list of benched players loses its last name. Fix in the line builder (`suggestions.week_lineup`), with a synthetic test of three or more benched players.
- **Your lineup starts below the first screen when a board has three suggestions.** Teams 5, 6 and 8: "#compare starts 507px down" (519px for team 8) when their board is served as `data/board.json`. CI only smoke-tests the owner's board. Fix: run the smoke test's first-screen check on every built board, and make the suggestions fold so the lineup stays on the first screen.
- **QB-changes rows sit 17px from the left; the card's header sits at 33px.** Align them.
- **A manual late-swap suggestion's why is a line of times** ("Smith kicks off Sun 20:00 SAST; inactives ~Sun 18:30, then Etienne (Sun 23:25) at FLEX"), with no chance of playing or value. `tests/test_switch_board.py` fixes its opening words; change both together. This league uses auto-subs, so it shows only for starters beyond the allowance.
- **Three copies of the last-name helper** (`qb_changes.short`, `model._last`, `suggestions.short`), and all turn "Amon-Ra St. Brown" into "Brown". `suggestions.short_names` is now the one place for a roster's names; move the other callers to it (CLAUDE.md, one method per quantity).

### Left by the auto-sub and hurt round (builders and reviewer, 2 Dec 2026)
- **Star drops for one-week streams.** The drop list now reads the board's lineup, so a star the board benches (Out, bye, or behind an auto-sub) can be the drop: team 3 "Claim Eagles, drop Bowers", "Claim Stevens (K), drop Barkley"; team 2 "drop Jacobs"; team 7 "drop Tank Dell"; team 9 "drop Woody Marks". Inside the stream cap as written. Change: a stream drop also has to be worth less than the stream's gain on keeper value and on his priced rest of season (`waivers.as_drop` or `stream_caps`); test on synthetic rosters.
- **Stacked K/DEF steps count one slot twice.** Team 3: Zvada "+8.6 this week" and Stevens "+9.6" for one empty K slot; teams 3 and 5 plan a DEF switch and also advise a stream measured against the old defense; team 10's K section says "Switch to Zvada: 9.2 vs 7.8 a week" while the plan says "worth $0"; teams 4 and 5 show "Stream Eagles at DEF" with nobody to drop. Change: one valuation for a K/DEF move (`waivers.kdef_ros_live` against `importance_pivot`), later steps measured against the roster after earlier ones, and `claim_plan` records "no bench player to drop".
- **Coming weeks and Future lineups cut at a chance of 0.5** while This week starts the same player: team 1 "Need 1 TE: Loveland (just under 1 in 2 play Week 13)", team 6 "Need 1 QB", Week 14 benches Watson (team 5). Change: read the same expected points as the lineup (`coming.week_absence`, `future.py`).
- The waiver class "auto-sub" has no label in `index.html` `IMP_LABEL`, so the chip shows the raw word; `plan.skipped` and `plan.best_unclaimed` aren't rendered.
- 43 of 593 texts are over 140 characters. New ones are the hurt notes (245 characters on teams 1 and 8, 249 on 9, 194 on the owner's Strange card); lineup reasons on teams 2, 4 and 5 are 150–196.
- One chance, three wordings: flag "46%", note "about 1 in 2", Coming weeks "just under 1 in 2". The opened row and the flag still say "Out (Concussion)" beside the "Listed Out" chip.
- `#compare` starts below the first screen for teams 1, 4, 6 and 8 when loaded as the owner's board with the "Built 15h ago" banner and three suggestions; it would bite the owner's board when stale.

### Small wins should be banked (owner, 2 Dec 2026)
Owner: "Do the interp, but I think we should incorporate the wins. 0.23% is something and getting something like that every other day accumulates over time to the best model possible."
- Today: the 2-SE path needs a pooled gain of 0.5% of the error, so a real +0.2% to +0.4% change is dropped unless it also fits the sound path. Examples waiting: QB no_median_offsets +0.40% (z 2.03), TE -breakouts (2026 z 2.2, pooled z 1.33), DEF +elim_late (z 1.16); the opponent tests' best +0.16% (z 1.4).
- The risk to price: with hundreds of ideas tested, a z of 2 alone lets noise in (about 1 in 40 nulls passes one-sided), and noise adopted every other day accumulates too.
- Test (Fable, with the model queue): a small-win path with no 0.5% floor, e.g. pooled z ≥ 2, a win or tie in 4 of 6 seasons, 2026 not worse, and the re-check after 4 graded weeks removing it if it turns negative. Replay it over every change tested in `reports/` since 2021 as if adopted in order (rolling origin), and compare the cumulative error of "strict", "small wins" and "sound path only". Adopt the bar that gives the lowest cumulative error; record how many of its adoptions later reversed.
- Then let the weekly challengers loop (`challengers.py`) promote on that bar.

### A lead back sliding into a 1A/1B split (owner, 2 Dec 2026)
Owner: "I have a problem with chase brown's prediction. Initially I believe he was RB1, but now it looks like a 1A/1B split with perine. Perine is getting more work in certain weeks, more redzone touches. Could be more in wet/windy games or just the latest trend, but either way our prediction is making a mistake somewhere. Find it and fix it."
- Today: the board has Brown at 14.5 this week (mean 16.0) and 14.7–14.9 a week for Weeks 14–17. A back's role comes from his share (75% season, 25% last 4), the experts' view of the backfield (`om_rb_esh`) and last game's snap jump; red-zone and goal-line share by recent games is not known to be an input. Already tested and dropped at RB: role offsets, carry-share volatility, pass-down role.
- Running 2 Dec (Fable): diagnose the CIN backfield by week (snaps, carries, red-zone and inside-the-10 share, residuals), then test the general trigger on every RB week 2021–26: a back whose recent share of carries, snaps or red-zone carries is below (or above) his season share; candidate inputs are a recency-weighted share, last-3 minus season, red-zone share and its change, and the teammate's rising share; weather × share only if the data shows it. Adopt only what passes a path; report `reports/research_backfield_split.md`.

### The opened player row says everything twice: make it concise (owner, 2 Dec 2026)
Owner, on a screenshot of an opened lineup row: "Next to name in smaller text the opponent. @ten or vsten type thing. Remove the long line of text under name. (People using has have sleeper and use it. No use in repeating) Remove 'ours' entire line. QB stats like quality x 0.84 should not show for himself. The title of game script etc can stay. But 45 total, favoured by 4.5 is bad. Use op or down arrows showing favoured by and get something for total. NFL playoff odds should just be playoff ods. Remove the if he plays everywhere. Make it an asterisk or something if player is questionable. Back to total and spread. It is literally in scorecards and then it's mentioned again. Wind can also just be a direction arrow and value. You get what I want? Conciseness. Better design. Focus on what I mean, find all the places in the app it happens and fix it".
- The rule behind it: one fact, one place, in the fewest marks; nothing Sleeper already shows; symbols before sentences. Apply it to every view, not only the opened row.
- [x] (built: index.html oppTag; tests/smoke.mjs line 615) Row: the opponent beside the name in small text ("@TEN", "vs TEN"); the line "QB · WAS @ TEN · Sun, 06 Dec, 20:00 SAST" under the name goes (kickoff only where a decision needs it: the auto-sub and late-swap deadlines).
- [x] (built: tests/smoke.mjs lines 49 and 615, no "if he plays" and no "Ours" line; index.html asterisk rows) Remove the "Ours 19.6 · 95% to play, 20.5 if he does · own model 20.5" line. "If he plays" wording goes everywhere; a player in doubt gets a mark (an asterisk on the number, his chance one tap away).
- [x] (superseded and built: owner 4 Dec "Team points only", no spread; tests/smoke.mjs line 649; CLAUDE.md game tile) Spread and total sit in the tiles only; adjustment chips keep their title and number ("Game script +7.6%") and lose the repeated words; favoured or underdog as an up or down arrow with the spread, a compact mark for the total.
- [x] (built: tests/smoke.mjs line 647, no QB quality on his own row; scripts/model.py wind_dir_deg arrow; "Playoff odds" in index.html) "QB: X · quality 0.84×" never shows on the QB's own row. "NFL playoff odds" reads "Playoff odds". Wind is a direction arrow and a value.
- [x] (built: scripts/stakes.py marks; bid_value.suggest_bid; rules_detail.md Part 2 Page "The sweep beyond This week, 3 Dec 2026") Sweep every view for the same faults (waiver rows, Future lineups, Coming weeks, Wrap review, trades): repeated facts, sentences where a mark would do, labels that explain Sleeper. Queued behind the keeper counts (both edit `index.html`); page-only, reviewed by the chief of staff from before/after screenshots.

### A count of keeper values per team; a pick another team needs for its own keeper is not for sale (owner, 2 Dec 2026)
Owner: "Trades are done. I can do trades after the season, but to work that value out is something. Other teams have keepers and wouldn't trade for both ... so a pick swap for caleb in 6th seems like a stretch. Add a count of keeper values."
- Today: the page suggests "Trade for a 2027 6th to keep Williams ... a 6th costs about 14.8 (Brown's Recovery Centre holds two)" and Get a pick prices every holder of a round the same way. It does not ask whether that team needs the pick for its own keeper, or has more keeper-worthy players than its two slots.
- [x] (built: scripts/keepers.py team_keepers; keepers.league[]) Per team (League → Keepers, and beside each holder under Get a pick): the count of players with keeper value above $0, the best two with their rounds, and the rounds they therefore need. Simple display; top of the plan after the range bar.
- [x] (built: scripts/keepers.py "needs it for"; trades.pick_hunt spare/needs ranking) Get a pick and the "trade for a 6th" suggestion: a holder who needs that round for one of his own best two keepers is marked "needs it for <player>" and ranked last (or left out); a holder with a spare pick in the round, or with no keeper in it, is "likelier yes". A team with three or more keeper-worthy players is a seller of keepers (the mirror trade: my pick for his third keeper).
- [x] (built: scripts/trades.py keeper_market, KEEPER_BASIS) After-season trade value: work out a trade's worth on next season's terms only (keeper value over the pick it costs, picks at chart value, FAAB worthless), since rest-of-season points are 0 by then.

### A market trade chart to compare with, and keeper value on waiver targets (owner, 2 Dec 2026)
- [x] (built: scripts/keepers.py pickup; scripts/waivers.py keeper row on free agents) **Waiver targets carry no keeper value** (`keeper: None` on the row). Douglas was drafted in round 11 (pick 124, by the owner), so he keeps at a 10th; the page doesn't say so and the bid ignores it (suggested $0 against a likely $2). Show the keep round and the prospect value (`keepers_fit.py prospect`) on every free agent's row, and let the bid count it (`bid_value.future_sign` already reads keeper value above $0).

### Colour on the range bar showing likelihood (owner, 2 Dec 2026: "Colour on the bar indicating likelihood?")
Simple page change, so it tops the plan. Today each row's floor–ceiling bar is one flat colour from the 10th to the 90th percentile with a tick at the median. Change: shade the bar by how likely each score is (darkest where scores are most likely, fading toward the floor and ceiling), from the same range the board already carries (p10, p50, p90, mean), so a long thin tail reads differently from a tight range; never colour alone (the numbers stay one tap away). Running 2 Dec.

### Left by the concise redesign, the keeper counts and the range bar (2 Dec 2026)
- [x] (built: scripts/model.py wind_dir_deg arrow; scripts/waivers.py "home" on K/DEF rows) No wind direction on the board (the chip shows "8 mph" with no arrow): carry direction from the weather source. K/DEF stream rows have no `home` field, so the page prints "vs" for away games.
- [x] (built: scripts/stakes.py marks; bid_value.suggest_bid) The sweep outside This week was light: the bid-reasoning sentence on waiver rows ("This week +0.0 pts (+0.0% to win ...); later weeks +2.6 pts ...") should be marks; Coming weeks, Wrap review, Trades and League were not changed.
- Left by the range research (3 Dec 2026, `reports/research_ranges.md`):
  - [x] The range's p50 was not the board's projection: done 3 Dec, p50 is the row's number for a player expected to play.
  - [x] (built: index.html rangeOf reads range.plays) Page: for a player in doubt read `range.plays` and `range.p_zero` (the board carries them) with the asterisk convention; today the bar still shows the mixed range ("Median 0.0" beside 3.7 for Strange).

### A player with surgery read as "hurt, not ruled on"; teammates not moved (owner, 3 Dec 2026)
Owner: "For Antonio Williams, he should be out of the lineup. How did we miss the injury/surgery? And he is like wr2 so the other commanders receivers data mist be update too. We've discussed this, why is it not included?"
- Found: Sleeper has listed him Out since 2 Dec 18:30 UTC with the note "Knee - Meniscus Surgery". He played Washington's last game and the week's report hasn't ruled, so the "hurt in the game just played" rule reads his Out as left over from the game and gives him the family's chance (about 1 in 2) as a player in doubt. Nothing in the code reads Sleeper's injury note (no "surgery", "IR", "season" words), so a surgery is treated like a knock. Because he counts as in doubt, not out, his teammates' roles are not re-priced for his absence (rule 3: a teammate out this week counts in full), which is the owner's second point. `hurt_pending` also exists twice (`model.py`, `suggestions.py`).
- [x] (built: scripts/status.py ruled_long_term; returns.ruled_out_state) Running 3 Dec (Opus): a note or status that rules him out for longer than the game (surgery, IR or reserve designation, "out for the season", "weeks") overrides the hurt-pending state: Out this week and a long-term absence; his teammates are re-priced as with any teammate out. One rule in `scripts/status.py`, one `hurt_pending`. Live check on Washington's receivers.

### With and without a questionable teammate (owner, 3 Dec 2026)
- [x] Display, 3 Dec (Opus, `scripts/with_without.py`, `model.with_without_rows`): the opened row's line "If Tuten sits 14.2 · plays 9.1 (Tuten 60% to play)", from `matrix.live` re-run for his team with the teammate's report entry forced Out and cleared (`week_rows(force=)`); `players[].with_without`, display only (no existing board number moved on the 1 Dec snapshot, 12 boards). `row_assumes` says which of the two the row's number is.

### Is this the best model skeleton? (owner, 3 Dec 2026)
- **His words:** "I also want fable to review our model. Are we using the best skeleton/model type? I'm thinking like actuarial science. There must be models in math best suited for what we're doing, al though I expect a combination of models for different parts and a final model to be the ideal setup. This must be researched and then we can discuss implementation and affects thereof".
- **Today:** per position, a ridge-style linear model on shrunk component inputs, fitted to points with a median calibration; separate pieces for the chance of playing, return curves, delivery, ranges and the season simulation.
- **Asked for:** research first (frequency × severity, credibility, hurdle and mixture models, survival curves, hierarchical/state-space, boosted trees, stacking), with a small rolling-origin test of each family on our rows; then a discussion with him before any implementation. Report: `reports/research_model_structure.md`.

### Model-structure research, 3 Dec 2026 (`reports/research_model_structure.md`; quick probes, nothing adopted)
- 19 named variants from 8 families on the full check's rows. Frequency × severity, Tweedie/log-link, hurdle and splines: level or worse (−0.1% to −1.8%). The skeleton stays.
- **One real swap: fit the median directly** (not the mean, then shifted): RB +0.39%, WR +0.24%, TE +0.67% (z 2.5, 6 of 6); QB −0.24%, K level. A blend of champion + direct median + small trees: +0.27% over QB/RB/WR/TE (z 4.6, every season).
- **Next (awaiting the owner's go):** full check of the direct median fit at TE, then RB and WR (keep today's fit for `mean_pts`; ranges refit; fit cached daily, ~30 passes); then a guarded blend. Watch items, pre-named: WR player effect shrunk at k = 30 (+0.28%, z 3.0), trees at TE as one row (+0.38%).
- **Owner, 3 Dec, on Caleb Douglas:** "caleb douglas bid upped to 11? Getting him feels huge". The board says bench, worth $0, keeper value −9.1 at a round-10 cost; it counts no upside from a QB change next season (see §4, keeper upside when a team's QB may change).

### Full check the median fit; compare every other model type (owner, 3 Dec 2026)
- **His words:** "Yes, full check the median fit. What are trees at TE? Check and compare other data science models too. I mentioned actuarial science because they use a lot of data, but it doesn't help we use a model that is not ideal for what we want, because then improving becomes all the more difficult. Any other models which could improve our predictions should be researched."
- **Today:** the first round probed 8 families (19 variants) as swaps for the final model only.
- **Queued, in order:** (1) full check of the direct median fit, TE then RB and WR, rows rebuilt, every view, ranges and `mean_pts` kept; (2) a second, wider round: full-strength boosted trees and random forests on all inputs (not only on our misses), neural nets, nearest-neighbour/similar-player models, Gaussian processes, mixed-effects and Bayesian hierarchical models, state-space role tracking, per-part swaps (volume, efficiency, TDs) and not only the final model, sequence models on game logs, ensembles. Each named before it runs, same rolling-origin test, with the cost to the stdlib runtime and the factor table stated.

### QB changes: show only what touches my team (owner, 3 Dec 2026)
- **His words:** "QB changes should only show when it actually affects your team, or your defence who plays against them".
- **Today:** `board.qb_changes` lists every team whose expected starter changed, league-wide, with my players and that team's free agents (`qb_changes.rows`, sorted mine first).
- **Change:** each board shows a row only when a rostered player of that board's team is on the changed team, or its DEF plays that team this week. The league-wide list and the free agents on it are no longer shown (a free agent helped by a new QB already surfaces under Players to gamble on). Same rule on every team's board; test with a synthetic league; smoke-test fixture updated. Small page-and-rows job, first in line after the running model job.
- **Owner, later on 3 Dec:** "I want opponent qb change in. Indicate it as an opponent qb change.", then "Actually no. Leave it out". Not built: opponent QB changes stay off the page.
- **Also from 3 Dec (Antonio Williams still starting on another team's page):** the fix was live, the other team's board was older than the merge. Offered: rebuild the other teams' boards on every merge to main (~2 Actions minutes each); awaiting his answer.

### The game tile: team points and the total, no spread (owner, 4 Dec 2026)
- **His words:** "Plus and minus for over/under is confusing." Asked how it should read, he chose "Team points only": drop the spread; the tile reads "Team 26.5" over "O/U 47.5". Reverses the ± spread of earlier today; the separate "Team implied" tile merges into it. Opus page job now.

## §6 Coverage audit, done items
- [x] (built: scripts/model.py _swap_plan via could_sub, _lineup_total; tests/test_auto_sub.py AnyPosition; reviewed 4 Dec) **P3 Manual late swap at every position:** `model._swap_plan` only names and costs RB/WR/TE backups. A QB, K or DEF starter in doubt gets "no later bench cover" when a bench QB or K fits. Use `lineup.py` slot rules, as the auto-sub path does.
- [x] (built: scripts/suggestions.py deadline, waiver_item, after_kickoff; index.html stepStale/koGone; tests WaiversAfterKickoff, test_waivers_after_kickoff; reviewed 4 Dec) **P1 Waivers after kickoff:** a free agent or K/DEF stream still shows "free now / Add now" after his game starts. Waiver suggestions carry no player ids, so the page filter can't drop them. Apply `suggestions.played` to the Waivers view and give its suggestions ids.
- [x] (built: scripts/stakes.py median_slope, week_values; scripts/league_sim.py swing median_prob, gap_h/gap_m by the exact counterfactual, my result alone flipped and the standings re-ranked, review fixes 4 Dec; tests/test_stakes.py test_median_game_counts_a_second_win_point, tests/test_league_sim.py test_win_point_gaps_are_the_exact_counterfactual; 4 Dec) **P4 Claim / wait / skip counts the median game:** `stakes.week_values` ignores the league-median game, while `week_help` in the same module counts it. Extra points are undervalued, so "wait" can wrongly beat "claim now".
- [x] (built: scripts/spikes.py mates_out reads d.out_now on live builds only, _gone_words; tests/test_offline.py test_traded_wr1_is_a_key_teammate_out; 4 Dec) **P5 Traded teammates trigger "key teammate out"** in Players to gamble on, as rule 3 says (`model.out_now_from_statuses`).

## Superseded BACKLOG wording (5 Dec 2026)
- **Fix (Opus job `defgone-round`):** a defender who has since played for another team (snap counts, point-in-time) or, in the live week, whom Sleeper lists on another team or as a free agent, is gone: absent with certainty, labelled "traded to X" or "released", and kept apart from injury absences on the card. Check the DEF model's quick result before and after (sound path). Same class as rule 3's traded teammates on offense (audit item P5/M3).
  (Original plan line; the shipped label is "now with X" / "released": see BACKLOG "Traded defenders read as out".)
- [x] (built: scripts/status.py in_doubt, IN_DOUBT_P; scripts/model.py player_in_doubt, stamp_in_doubt, players[].in_doubt; scripts/suggestions.py week_risks; index.html inDoubt; tests test_status.InDoubt, test_auto_sub.OneInDoubtRule, test_page test_the_page_reads_the_boards_in_doubt_flag; 4 Dec) **P2 One "in doubt" definition:** today there are three. The page uses under 95% or listed, the auto-sub planner uses listed only, and the risk suggestion uses under 85%. Okonkwo (92%, unlisted) is starred but never offered an auto-sub. Put one rule in `status.py` and make all three read it.
- [x] (built: scripts/model.py PracticeLines, practice_line_day, final_report_day, practice_note; index.html playerDetail; tests/test_practice_note.py, test_page test_practice_notes; PR 68, 7 Dec) **Say which day's practice line the card shows** ("DNP Thursday; final report Friday"): display, `model.py`.
- [x] (built: scripts/model.py PracticeLines, practice_line_day, final_report_day, practice_note; index.html playerDetail; tests/test_practice_note.py, test_page test_practice_notes; PR 68, 7 Dec) **The card still shows a cleared mid-week line** (`model._status` reads the raw nflverse practice text; review, 5 Dec): show it as "not read: mid-week, not injury related" or drop it while `practice_midweek` is set on the row. `model.py`.

Plan row as it stood before PR 68 merged (7 Dec 2026):
| 1 | Mid-week news on the card: say which day's practice line it shows ("DNP Thursday; final report Friday"), and stop showing a cleared mid-week line as if it counted (§3 "Catching news mid-week") | Page | S | Owner asked (Etienne) | Built and reviewed 7 Dec (PR pending) |

- [x] (built: scripts/blend_model.py L2_PENALTY, WR long-view columns; blend-train stores 31cb3c0; PR 69, 7 Dec) Full check of the long-view columns at a light penalty in the WR Blend (K3: pooled +0.04%, 6/6 seasons, 2026 +0.15% z 2.4 on the quick check; flips the pair by 0.07). Building.

(7 Dec 2026, plan row 2 done)
| 2 | Non-injury reasons in the final-report table: a no-status Friday DNP for rest or personal reasons plays 90%, injured 29% (Brier gain every season); full check, since it moves teammates' roles (§3 "Catching news mid-week") | Model | S–M | High (measured) | Split built; served to all readers it failed RB/TE 2026 (z −1.26) through teammates' roles, so it is off; now building it for the player's own chance only |
- [x] (built: scripts/model.py PlayProbability SPLIT, p_roles; scripts/own_model.py _p_roles; matrix.merge_live_report reasons; PR 70, 7 Dec) **Non-injury reasons in the final-report table** (`practice_primary_injury` "Not injury related"): a no-status Friday DNP plays 90% resting or personal vs 29% injured (pooled 70%). Rolling origin 2021–26: Brier 0.1228 → 0.1204, every season; log loss 5 of 6. It changes training `p_play` (teammates' roles), so it needs a full check.

(7 Dec 2026, Shaheed wording)
- [x] (built: scripts/suggestions.py waivers_plan, from_later_week, from_week_text; tests/test_suggestions.py WaiversAfterKickoff; PR 71, 7 Dec) Fix built, in review: a claim valued from a later week drops the kickoff deadline and says "from Week N (the claim lands after his Week M game)".

(7 Dec 2026, healthy segments researched and dropped; rows 2b and 3 status changed)
| 2b | Healthy and hurt segments: a player's share and efficiency when healthy vs playing hurt (owner, 7 Dec; McConkey) | Model | M | Medium–high | Queued (after the WR review) |
| 3 | Points history on league scoring: return yards and the 40+/200-yard bonuses are missing from every points-history input (returns were 11% of RB/WR/TE points) (§6 M2) | Model | M | High | Queued |
- [x] (built: research only, dropped; scripts/research_healthy.py, reports/research_healthy_segments.md, branch claude/healthy-segments, 7 Dec) Build: a player's healthy segment, point-in-time, 2020–26. Mark each game as played hurt (on that week's report or with a listed injury, a low snap share for him, left early) or healthy, and give the model his share and efficiency in each segment and which segment this week's game is likely in (listing, practice). Test rolling origin on the sound path, at WR first, then RB and TE.

(7 Dec 2026, keeper stashes merged)
| 2a | Keeper stashes on Waivers: free agents worth keeping as a 7th-rounder next season (owner, 7 Dec; waivers close soon) | Waivers, page | S–M | Owner asked; dated | Building |
- [x] (built: scripts/keepers.py stash_list; scripts/waivers.py keeper_stash, price_stashes; scripts/suggestions.py waivers_stash; index.html Keeper stashes fold; tests/test_keeper_stash.py; PR 72, 7 Dec) Build: a "Keeper stashes" fold on Waivers: free agents whose chance to beat a 7th-round pick next season (the keeper model) is worth a bench spot, with the drop it costs this season and the weeks of waivers left.

(7 Dec 2026, QB seed fix merged)
- [x] (built: scripts/qb_avail.py Avail.game_starter, games_from_qbproj sorted; tests/test_qb_rush.py StarterTie; PR 73, 7 Dec) `qb_ps`, `qb_av` and some QB `qb_pfield` values change between runs from 2021 Week 6 on: on 2021 Week 6, seeds 2, 4–7 give 13–41 QB rows different from seeds 0, 1, 3, split or not. Probably a tie broken in set order in `qb_avail` or `qb_context`. Make it deterministic (sort before choosing), then re-check that QB-dependent numbers are stable across seeds; the earlier "qb_av/qb_ps moved on 51 rows" in `reports/research_noninjury_reasons.md` was this noise.
- [x] (built: scripts/dev/gate.py PYTHONPYCACHEPREFIX; tests/test_dev_tools.py test_a_stale_pyc_is_never_read; PR 73, 7 Dec) The gate can fail on stale bytecode after a same-length edit (`features` `.pyc`): have `scripts/dev/gate.py` clear `__pycache__` or run with `PYTHONDONTWRITEBYTECODE=1`.

(7 Dec 2026, row 3 status changed)
| 3 | Points history on league scoring: return yards and the 40+/200-yard bonuses are missing from every points-history input (returns were 11% of RB/WR/TE points) (§6 M2) | Model | M | High | Building (7 Dec): returners under-projected (RB 40+ return yards a game +1.46 median miss; Shaheed ~1.7 a game low) |

(7 Dec 2026, PR 74 merged)
- Built 7 Dec (PR 72, awaiting merge): the fold, the cheapest drop priced in playoff odds, one suggestion at most (4+ games). Review found the keeper carryover over-rated players with 1–3 games (projected 104, scored 47): fixed on `claude/keeper-fewgames` (season points / max(games, 4); +1.7% pooled, z 5.5; review ready), PR after PR 72.
- [x] (built: own_model._game on model.total_points, LEAGUE_PTS, om_ret, FIELDS_VERSION 14; PR 76, 7 Dec) **M2 Points history on league scoring:** `own_model._game` uses nflverse's standard PPR, so return yards and the 40+/200-yard bonuses are missing from every points-history input. Returns were 11% of RB/WR/TE points in 2025 (Turpin 8.3 a game). This breaks "never hard-code scoring". Rebuild the points history on the league's `scoring_settings`, then test it. Points must still be graded on the league's own scoring.
| 4 | A key teammate in doubt: the row's number becomes the chance-weighted mix of "if he sits" and "if he plays" (the display is built), and a hurt-pending teammate's mates stop being priced as if he were fully out (§3 "With and without a questionable teammate") | Model | M | Medium–high; dated (playoffs) | Queued |
| 5 | Wind: fill the 2026 history hole (no wind for 84 of 128 outdoor games since Week 5; rows carry 8 mph), then a route that reaches lead backs for the RB wind gap (starters about 3.1 points high, z −3.3) (§3 blend items) | Data, then model | S + M | Medium (measured gap) | Queued |
| 8 | Matchup odds: every team's doubtful starter replaced by its best bench player when he sits (2 Dec row 11) | Odds | M | Medium–high on calibration | Queued |
- [x] (built: CLAUDE.md culture section, index.html title; daily bundle, 7 Dec) **Site name and culture (owner, 7 Dec 2026).** The site is now "NFL Fantasy Nerd"; the culture paragraph leads CLAUDE.md.
| 6 | WR on a QB change: starters still about 2.8 points high; test a WR QB lean on the sound path (§3 blend items) | Model | S | Medium (measured gap) | Queued |
| 6 | WR on a QB change: starters still about 2.8 points high; test a WR QB lean on the sound path (§3 blend items) | Model | S | Medium (measured gap) | Built and reviewed (approve); in the 8 Dec PR (`reports/research_wr_qb_lean.md`) |

| 5 | Wind: fill the 2026 history hole (no wind for 84 of 128 outdoor games since Week 5; rows carry 8 mph), then a route that reaches lead backs for the RB wind gap (starters about 3.1 points high, z −3.3) (§3 blend items) | Data, then model | S + M | Medium (measured gap) | Fill built (PR 75); backfill of past games waits on Open-Meteo's daily limit (8 Dec 08:30 SAST), then refit and full check |

| 5 | Wind: fill the 2026 history hole (no wind for 84 of 128 outdoor games since Week 5; rows carry 8 mph), then a route that reaches lead backs for the RB wind gap (starters about 3.1 points high, z −3.3) (§3 blend items) | Data, then model | S + M | Medium (measured gap) | Fill **done** 8 Dec (`claude/wind-fill-1208`, `reports/wind_fill.md`: 2022–25 complete, 8 recent 2026 games left, re-run `fill`). Next: repack, refit the wind and cold inputs, full check |

| 10 | Floor or ceiling by the matchup: pick the lineup that maximises the chance to win, not the points (§3 "Floors in a start/sit call") | Decision | M | Medium | Queued |

Superseded 14 Dec 2026 (renamed Go for it; owner):
- [x] (superseded: renamed Go for it, owner 14 Dec; BACKLOG "Go for it built") Go big built (owner chose row + price + bids; `reports/go_big_build.md`, review approved). Follow-ups: a dropped player who was a starter while rostered is never flagged (stricter than the research; test the free-agent-only version); a shared FAAB cap across the band and the plan's claim; history rows miss the reserve list (1,751 rows; full check); no gamble sign can fire for a Week 2 claim; test stashing the heir before the injury.

- [x] (built: reports/research_recency_weight.md on claude/recency-weight, 14 Dec) Research (Fable, running from 14 Dec, `claude/recency-weight`): where each season-vs-recent weight reaches today's served numbers; the best fixed weight and half-life per position; an adaptive weight that leans recent only when usage changed. Report: `reports/research_recency_weight.md`.
- [x] (built: PR 97, merged 14 Dec) Fix (Opus, running from 14 Dec, `claude/start-sit-next-game`): each player's next game still to play. Final → his next week's game and our next-week number (`next_values`), labelled "Week 15 vs …"; under way → live; to come → this week. Two players in different weeks get one plain line saying so. Plus a site-wide audit for any other final or live game shown as still to come. Report: `reports/start_sit_next_game.md`.
- [x] (built: good_stash.backup and waivers.stash_usage, 16 Dec, claude/stash-usage; Tucker in for TB on the Week 15 caches, Hill still cut by the number) **Good stashes: pick the backup from recent usage** (Opus, S): last-4 carries and snaps among the team's backs when Sleeper's depth chart disagrees; RB share among backs for stashes only (QB runs excluded).

- Next up row 3 as it stood before 16 Dec 2026 (done: `blend_model.RANK_RET_POS = ("WR",)`, `reports/research_return_blend.md`):

| 3 | Return men in the Blend's training job (the lasting fix for the WR return lean) | Fable | Lean only helps when ranks are fresh | M | Queued |
- [x] (built: reports/research_time_of_season.md, research only, nothing live; own_model.ELIM_LATE_POS wired off; 16 Dec, claude/time-of-season) **Time of season** (Fable, M): do some players reliably score more late (or early) in a season, point in time; Chase Brown as the check, never player-specific.
- [x] (built: scripts/research_stash_if_sits.py, reports/research_stash_if_sits.md, 16 Dec, claude/stash-if-sits; measured, the form does not beat 0.7 so the cut stays; follow-ups open in BACKLOG.md) **Good stashes: measure "if he sits"** (Fable, M): his number with the lead out, from past lead absences (with/without flip, point in time), replacing the 0.7 cut; check Hill and Tucker come in, never special-cased.

### Next up table as of 16 Dec 2026 (replaced by the playoff re-rank)
| # | Work | Model | Why | Size | State |
|---|---|---|---|---|---|
| 1 | Red-zone window bug: `matrix._window_mean` skips games with no red-zone touch instead of counting 0 (§3 entry below); fix, rows rebuilt, full check | Fable | A real bug in every RB/WR input; before the 29 Dec check | M | Started 15 Dec |
- **Row 1, 15 Dec:** fix built (`claude/rz-window`, `reports/research_rz_window.md`); Base level (RB +0.06%, TE −0.03%, WR −0.03%). Owner: "On for all three now" (fact fix; Blend stores rebuilt, pushed to `blend-train` right after the merge). Owner: "Goal line/red zone work/targets need to be in the model, but likely as a small-ish input. The weight should be investigated/determined." Today `rz`/`gl` are fitted Base inputs at RB/WR/TE (the fit sets the weight) and Blend legacy columns; the report adds each position's fitted weight and points contribution. Next: test red-zone targets and carries as separate inputs and inside-the-10 vs inside-the-20, by position.
| 2 | Strong wind: lead backs about 3 points too high in 15+ mph (z −3.3), defences too low | Fable | Largest open measured gap; wind history now filled | M | Queued |
| 3 | Return men in the Blend's training job (the lasting fix for the WR return lean) | Fable | Lean only helps when ranks are fresh | M | Done 16 Dec (on at WR) |
- **Row 3, 16 Dec:** `om_ret` as an input of WR's rank member (`claude/return-blend`, `reports/research_return_blend.md`): +0.30% (z 5.0, 6/6), returners +1.11%; RB no change. Owner (option card): "On, push after merge (Recommended)": `blend_model.RANK_RET_POS = ("WR",)`; the rebuilt WR stores (wf/WR.json.gz, R3m, export) are prepared locally and go to `blend-train` right after the merge; until then the old export keeps the return lean. **Watch:** 2026 top-12 WRs −0.59% (z −1.4) against today's number, read at the 29 Dec 4-week check under the rank member's drop rule (drop if 2026 falls below z −1). **Open:** a Saturday-to-Monday live replay with a fresh rank (only a midweek build was replayed) and the other 11 boards.
| 4 | McConkey case: a WR's share in his healthy games (70%+ snaps) above his season share | Fable | Open idea from the McConkey–Douglas research | M | Queued |
| 5 | 29 Dec full check (scheduled), incl. the WR rank member's drop rule | Fable | Required after 4 graded weeks | M | Scheduled 29 Dec |
| 6 | Small fixes: Future weeks review nits; the Blend's play-caller copy refreshed in CI; daily caller fetch falls back to yesterday's copy; caller history line can read as a boost | Opus | Cheap, numbers unchanged | S | Started 15 Dec |
| 7 | Projection-sort test: do we miss free agents Sleeper ranks high? | Fable | Needs Weeks 15–17 in the wide record | M | After Week 17 |
| 8 | Season rollover and Get a pick reopening | Opus | Ready a month before the keeper deadline | L | January |


### Next up rows P2/P3 as of 16 Dec 2026 (done on claude/stash-sits-all)
| P2 | Good stashes: measure "if he sits" (replaces the 0.7 guess) | Fable | Playoff gambles; owner's Hill example | M | Running 16 Dec |
| P3 | Good stashes: backup choice on thin usage. Owner claimed Josh Williams (TB, depth RB2) for $9 on 16 Dec; the usage rule merged the same day now names Tucker on 5 touches to 3. Require a usage margin before overriding the depth chart, or show both | Opus | Owner's own playoff gamble contradicts the list | S | Queued |
- [x] (built: good_stash.sits_pairs, run_sits and waivers.stash_sits, 16 Dec, claude/stash-sits-all) **Good stashes: run with / without's flip for every stash lead** (Fable, M): today "sits" exists only for a lead in doubt. Run `matrix.week_rows force` Out for each key lead whose usage backup is a free agent (one lead a team a round, as `with_without.compute`), feed `good_stash.find`'s `sits`, measure the build time; check Hill and Tucker come in, never special-cased. Evidence: `reports/research_stash_if_sits.md` (RB +0.74 points of MAE over 0.7, z 2.1).

## Next up rows replaced 22 Dec 2026 (states refreshed in BACKLOG.md)
| P1 | Saturday check: first fresh-rank build with the new WR model (return points in the rank member, export d5ba8d2); WR numbers, returners, top 12, no fallback | Me | Playoff numbers this weekend | S | Sat 19 Dec |
| O3 | Rain: catch rate and points by rain band, per position | Fable | Owner, 16 Dec | M | Off-season |
| O4 | Time of season: late- vs early-season players | Fable | Owner, 16 Dec | M | Off-season |
| O5 | Red-zone targets vs carries, inside 10 vs 20, by position | Fable | Owner, 15 Dec | M | Off-season |

## Closed 26 Dec 2026 (starter-bias research, `reports/research_starter_bias.md`)
- [x] (superseded: closed 26 Dec 2026, reports/research_starter_bias.md) **Pro-rata share denominator** (Fable, M): normalise to players who actually drew targets; needs a `FIELDS_VERSION` bump and store rebuild. The "input lags" group is only z +1.1.
- [x] (superseded: closed 26 Dec 2026, reports/research_starter_bias.md) **Why 2024 and 2026 starters run 1.4–1.8 over us** (Fable, M).

## Season rollover, closed 26 Dec 2026 (built and merged in PR 122)
| O1 | Season rollover and Get a pick reopening (build and test on synthetic data now; switch on when Sleeper renews the league) | Opus | Ready a month before the keeper deadline | L | Can start now |
  - [x] (built: PR 122, scripts/season_state.py) D1 season rollover (off-season mode reading the renewed league; config switch only once nflverse has 2027 data).
  - [x] (built: PR 122, scripts/season_state.py) D2 Get a pick reopens in the off-season, on next-season terms, no FAAB.
  - [x] (built: PR 122, scripts/season_state.py) D6 refit `keepers_fit` through 2026 (drop its hard-coded 2026/week 11).
  - [x] (built: PR 122, scripts/season_state.py) D5 off-season prospect inputs (`set_prospect_offseason` never called; dynasty-rank scrape timing after 10 Jan).

## Stud down, one heir, closed 27 Dec 2026 (PR 158)
- [x] (built: PR 158, go_for_it.stud_down, waivers.stud_heirs) **Build (Opus, off-season, ready by Week 1):** when the stud-lead, one-heir trigger fires (the research's registered primary), label the row "Stud down, one heir" with the record from the research, display only; the bid stays at the Go for it price; the amount stays the owner's. Replaces today's price-based all_in tier label (`go_for_it.tier`); keep the All in? record button.
