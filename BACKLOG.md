# Backlog (owner's requests, in order received)

Work from the ranked plan below, top first. Tick an item off only when it's merged.

## Execution plan (ranked; owner, 2 Dec 2026)
Owner: "The backlog execution plan should be ranked according to time dependency, like development time and model improvement likelihood. If UI changes are requested and can be implemented quite simply, they top the backlog. Remember this." Also: "We are still hitting the limit. Do one agent at a time. Stay as chief of staff agent. You keep the plan on track." (Both now in `CLAUDE.md`.)

**How it is ranked:** 1. simple page changes the owner asked for; 2. work already built that only needs its review or fix; 3. the rest by chance of helping against development time (S = hours, M = about a day, L = several days). A dated need (this week's games, playoff Weeks 15–17) moves an item up. One agent at a time: build, review, fix, then the next row. Detail for each row is in the section named.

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
| 8 | Own-built indicators, first batch: estimated routes, route-share jump, routes × targets-per-route in place of the blended target share (§3 "Own-built indicators", I1–I3) | Model research | M | Medium (see the note there on what was already tested) | Queued |
| 9 | Ranges from role stability; fix the 10–90% coverage (67% against 80% on the ledger) (§3, I4) | Model research | S–M | Medium–high on coverage | Done 3 Dec: coverage was 81.6% overall, wrong by position; the card's range now has its own spread (+1.01% pinball, z 8.6); role stability added nothing (`reports/research_ranges.md`) |
| 10 | Monotone median offsets | Calibration | M left | Medium | **Adopted** 2 Dec: "interp" on the sound path (owner: "Do the interp"); reversals 7,464 → 85 |
| 11 | Matchup odds: every team's doubtful starter is replaced by that team's best bench player when he sits (today only auto-sub pairs are); and a starter in doubt with no bench cover is counted as mostly replaced by someone as good as himself (§3 "Left by the auto-sub and hurt round") | Odds | M | Medium–high on calibration of team totals | Queued (review finding) |
| 12 | Own-built indicators, second batch (§3, I5–I12) | Model research | M each | Low–medium each | Queued |
| 13 | CI: numpy job, daylight-time crons, live tests off the deploy path (careful review: it changes the deploy workflow) | CI | S | No model gain; fewer skipped tests and missed builds | **Reviewed** 2 Dec (ok; integrated by its diff, the conflict in the test list resolved into `OFFLINE_TESTS`) |
| 14 | Test gaps | Tests | S–M left | No model gain; protects rules | **Done** 2 Dec: 53 offline tests in 5 files (rules 1-3, matrix rows point-in-time, defence scoring and fetch, trades and Get a pick, waiver decisions); each held rule broken by hand and caught; no bug found. Left: the point-in-time test only partly covers QB, K and DEF rows (no QB passing lines in the fixtures) |
| 15 | Round B second wave and Phases 3–6 waves 2 and 3 (§0) | Tech debt | L | No model gain; removes duplicate rules | Queued |
| 16 | Draft and rookie prospects | Off-season | L | n/a until the season ends | Owner: not now |

**Model per item (owner, 2 Dec 2026: switched the session to Opus 5.5 on medium "because of the usage"; "continue first with everything that opus 5.5 on medium is sufficient for. We will switch to fable and do the tasks for it later then"; agreed plan: "We will continue as you suggested").** Opus 5.5 medium now: row 5 (schedule display), the Coming weeks/Future lineups 0.5 cut-off, the waiver fixes (star stream drops, stacked K/DEF steps, a stream with nobody to drop), then rows 7, 13, 14 and 10. Decision-logic items keep an independent review agent. Switch to Fable around Thursday 3 Dec so row 6 (delivery factor) lands before the Week 14 waiver runs, then rows 8, 9 and 12. Fable effort: medium for builders; high only for the independent review of a model change, if the owner says so (no per-agent effort change otherwise).

**Model per item, 3 Dec (owner: "Can I switch to opus again?" then "Yes, queue only Opus work until I switch back").** Opus 5.5 now: page and wiring work only (the conciseness sweep on Waivers, Wrap, Trades, Coming weeks and League; build-side texts still quoting chance-weighted numbers; the board-wide "if he plays" smoke check once the wrap rebuilds; the small-win rule in code; the bench close-call mark). Held for Fable: the full checks on the four small-win candidates, the hurt-family rerun on a Monday-only level, the own-built indicators (rows 8, 12).

**Integration note (chief of staff):** `main` now holds the save-point merges (history only) of the paused jobs and of the combined tree's old tip, so `git merge` of one of those branches brings only its later commits. Integrate a job by taking its files (`git checkout <branch> -- <files it changed against its true base>`) or by applying its full diff, then run the gate.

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
  - **Phase 1 done** (owner, 30 Nov: "Yes, start"; louis-swanepoel1/nfl_fantasy#37, merged): next-week rows, late swap within locks, K/DEF streams, odds lineups, backup-QB mean and the frozen "Why" table.
  - **Phase 2, round A** (owner, 30 Nov: "Go"; evidence in `reports/phase2_one_path.md`): one rest-of-season path for every player (`Ctx.ros_live`), week keys (`scripts/weekkeys.py`), one lineup module and one status table (new, not yet called), section warnings reach the page, and return timelines for players ruled out before they miss a game (`reports/returns.md`).
    - Owner, 30 Nov: "This is quite a crazy phase. This much time needed? If the quality is excellent it's fine." Then: "Keep the reviews, carry on" and "Just watch the usage. Stop them before limiting." Now in CLAUDE.md (Agents): reviews stay; when usage is tight, one agent at a time; agents commit a checkpoint after each step.
  - [x] **Late swap named a starter as the backup (owner, 1 Dec, screenshot: "The suggested swap of Pickens for Smith if out is wrong. Pickens in the lineup already. Fix it").** The only later player was a starter; benching him to hold cost 4.8 points, so the swap wasn't adopted, but the card and the suggestion still said "swap in Pickens". Now a starter is a backup only when the swap is adopted (1 point or less); otherwise a bench player is named, or the entry says none is left and why (`model._swap_plan`; tests in `tests/test_offline.py`, `LateSwapCoverage`).
- [x] **Questionable starters get an auto-sub, not a late swap (owner, 1 Dec, after the Phase 2 merge: "The pickens, smith thing. No. Just no. When a player is questionable, there can be a suggestion to set an auto-sub, like moving smith to flex and setting his auto sub to whoever is projected best. Fix this first"; then "Tell me when the auto-sub PR is green", "How about making those two one MR?", "Keep them separate then").** Built, reviewed and fixed (`model._auto_subs`, `tests/test_auto_sub.py`); its own pull request. The league allows 2 auto-subs a week (`max_subs`); any starter can have one; the sub must fit the starter's slot, so moving him to FLEX widens the choice; both lock at the earlier kickoff; set in the Sleeper mobile app.
  - [x] Confirmed by the owner, 1 Dec: "We do let a sub who plays earlier cover a later starter if set as auto sub prior to their kickoff." So `sub_start_time_eligibility: 0` means the sub may play earlier, and the pair must be set before the earlier kickoff.
  - [ ] Follow-up: price a questionable starter's slot with his auto-sub (chance × his value + (1 − chance) × the sub's) in the lineup choice, the matchup odds and waiver importance; record auto-subs in the ledger.
  - [ ] Follow-ups from the review: `ledger.py` keeps only id, name and text of an entry (add kind, sub, locked_in); `backtest.py`'s replay ignores the sub; we can't see in Sleeper's API whether the auto-sub was set, so a locked-in pair says "If you set..."; its fallback only looks at players who fit his current slot.
- [x] **A status left over from the game he was hurt in is not a certain miss (owner, 1 Dec: "Strange suffered a concussion. If he can get through the protocol, he can play this week").** Running. The board read his left-over Sleeper "Out" as out of Week 13 for certain (0%, then 33% by Week 14). Counted on 2020–26: after a new concussion listing, 32% of RB/WR/TE play the next game, 67% are back by the one after and 80% by the third (237 cases). The job fits that state from history and serves it until the week's report rules on him.
  - Done for later weeks (concussions): Strange's Weeks 14–17 go from 3.1, 5.8, 6.9, 7.6 to 6.5, 7.5, 8.2, 8.4; his drop value from 5.2 to 6.6 a week. The first version fitted only players who ended the week with a game status and left out those cleared by Friday (the reviewer caught it): 22% → 46% play the next game once they are counted.
  - [ ] **This week's chance.** The page still counts him as Out this week (0) until the report rules, while about 1 in 3 with a new concussion play. As a probability the fitted chance is far better (Brier 0.246 against 0.463); as a points forecast 0 wins while the chance is under a half. Our rule is value = chance × value if he plays, so the chance should be the calibrated one. Next job.
  - [ ] Other injuries: 46% play the next game but the page says 0% then the Out curve; the family lost on points because returners score under their level. Retest with the healthy-delivery factor.
  - [ ] Refit on Sleeper's own Monday statuses once the ledger has a season of them.
  - [ ] **Waiver targets count the auto-sub (owner, 1 Dec: "When a player is projected higher than a starter of mine, he should be a waiver target, right? Otherwise, if he would replace the auto-sub, still a waiver target. We want the most points. Your reasoning seems faulty").** He is right: I said Allgeier "wouldn't start" once Etienne covers Smith and to treat the claim with caution. The right test is the lineup's expected points with the auto-subs planned again as if the free agent were on the bench: Allgeier (9.3) is a better sub than Etienne (8.0), worth about 0.35 × 1.3 = 0.5 points this week, on top of his rest-of-season gain over the drop. Next job after the auto-sub slot pricing lands: lineup importance re-plans the auto-subs with the candidate; the reason text says which way he helps ("better auto-sub for Smith than Etienne").
  - [ ] **NEXT, POINT TWO: concise page text, and QB changes that aren't changes (owner, 1 Dec, two screenshots: "For the auto-sub. Dude. Seasoned nfl fantasy managers. Concise with maybe some data to back it up, not a article. QB changes showing a change from and to the same player? Fix it. Put this as point two in what will be worked on next").**
    - [ ] The Auto-subs card ran to six lines ("Set Travis Etienne Jr. (8.0) as DeVonta Smith's auto-sub. If Smith is inactive, Sleeper puts Etienne in for you. Set it in the Sleeper mobile app before... Etienne plays first, so the pair locks at his kickoff, before Smith's inactives are out...; if Smith sits, Etienne's points count."). Readers are seasoned managers: one line of action plus the numbers that back it, e.g. "Auto-sub: Etienne (8.0). Smith 65% to play, 13.3 if active. Set by Sun 20:00." No explaining how Sleeper works. The rule is general: every card and suggestion on the page gets the same treatment (decision, then the data; nothing a manager already knows), with a length check in the page test so it can't creep back.
    - [ ] QB changes listed "LAC: DJ Uiagalelei → DJ Uiagalelei" and "SF: Mac Jones → Mac Jones". A team whose expected starter is the same man as its last game's starter is not a change. Fix the rule in `scripts/qb_changes.py` for every team (if the point is that he is new this season, show who he replaced, e.g. the regular starter → him, with how many starts he has made), and add a test that no entry ever has the same player on both sides.
    - Diagnosis (2 Dec, from the saved board): both rows are "check news" rows, not changes. Sleeper's depth chart still lists the regular starter first (Herbert, Purdy) while we expect the man who started last game. Three faults, all general: (a) the page prints `old → new` for every row, whatever its kind (`index.html`, the `qb_changes` block); (b) `qb_changes.rows` builds the reason from `prev_starter`, so "DJ Uiagalelei ruled out (injury report)" names the wrong man: the report ruled out the regular starter, whom `qb_context` skipped and does not pass on; (c) a Sleeper QB1 who is himself ruled out (`scripts/status.py`) is not a disagreement and should raise no row. Fix: `qb_context` returns who was skipped and why; a row is a change only when new ≠ last game's starter; a same-starter row appears only when Sleeper's QB1 is available, and then reads "LAC: Sleeper lists Herbert first; we expect Uiagalelei (2nd start)". Tests on synthetic teams: no row with the same man on both sides, the reason names the skipped QB, no row when Sleeper's QB1 is ruled out.
    - Order of work (owner): 1. waiver targets count the auto-sub; 2. this; 3. the delivery factor; then the paused learning-loop, CI, calibration and test-gap jobs.
  - **Working rule from now (owner, 1 Dec):** fewer agents at once; finish a task, put its pull request up, and start the next on top without waiting for the merge.
  - **FIRST ON RESUME: the Strange fix must not be a one-case fix (owner, 1 Dec: "Ensure the Strange fix is not tunnel view fixed. We spoke about this, the examples I give should be used to fix underlying issues and not zone in on a singular player necessarily").** What is merged is general code but narrow in effect: the "hurt in the game just played" curve is served for concussions only (`returns.HURT_SERVED`), a split chosen after looking at the results, and this week still counts every such player as Out. The underlying issues, for every player and every injury:
    - [ ] A status left over from the game he was hurt in is read as a ruling. Across all injuries 46% play the next game; the page says 0%, then the Out curve. Serve the fitted state for every injury, this week's chance included (the paused job `worktree-wf_a9e7f210-42d-2` does this week for concussions only: widen it before it merges).
    - [ ] Why the all-injury curve lost on points: every later week counts in full, while players deliver 91% of their level next week falling to 78% (returners less). That is the real gap, for healthy players too. Fit the delivery factor in the rest-of-season path (`Ctx.ros_live`), then retest the curve for all injuries; expect the concussion-only split to go.
    - [ ] The chance of playing is a probability: grade it on calibration everywhere, not as a points forecast (the reason "0 this week" survived).
    - [ ] Acceptance: no constant, list or test that is true only for concussions or only for a tight end; the before/after table covers every rostered player in the state on all 12 boards, not one name.
  - **SAVE POINT, 1 Dec evening (owner: "Usage limit. Save everything and stop. Also, use fable 5.2 as I selected even in subagents when we continue").** Six jobs were stopped mid-run. Their work is committed and kept reachable from this branch by history-only merges (`git log --merges`: the second parent of each "Save point" commit is the job's branch tip); the files on this branch are exactly main plus this backlog. To resume: recreate each job's branch from its tip, restart this branch from main, and finish each job as its own pull request. Agents run on the model the owner selected for the session, with no per-agent override.
    - [ ] `worktree-wf_a9e7f210-42d-1`, the auto-sub priced into a starter's slot: built and reviewed (3 blocking findings, in the session's saved review); the fix pass was running.
    - [ ] `worktree-wf_a9e7f210-42d-2`, this week's measured chance for a player hurt in the game just played: built; its review was running.
    - [ ] `worktree-wf_5e4edaf1-c68-1`, challengers on our own model: built; its review was running.
    - [ ] `worktree-wf_5e4edaf1-c68-2`, CI (numpy job, daylight-time crons, live tests off the deploy path, `ci_gate`): built; its review was running. Do not merge unreviewed: it changes the workflow that builds and deploys the board.
    - [ ] `worktree-wf_5e4edaf1-c68-3`, monotone median offsets: build interrupted (last commit is a work-in-progress checkpoint).
    - [ ] `worktree-wf_5e4edaf1-c68-4`, test gaps: build interrupted (work-in-progress checkpoint).
  - **Phases 3 to 6 (owner, 1 Dec: "Continue with the phases in parallel").** Run in waves of jobs whose files don't overlap, each built, independently reviewed and fixed.
    - **Wave 1, running:** 3b the champion/challenger loop on our own model (`challengers.py`); 3d + 5b CI: a numpy job so the leakage tests stop skipping, daylight-time team-news crons, live tests off the deploy path, `ci_gate` counting only real builds; 4d monotone median offsets (`own_model.py`, research, adopted only by the rule); 6c the test gaps (rules 1 to 3, matrix rows point-in-time, trades, defence scoring and the fetch layer, waiver decisions).
    - **Also running (follow-ups to today's fixes):** the auto-sub priced into a starter's slot (lineup, waiver reasons, matchup odds); this week's measured chance for a player hurt in the game just played.
    - **Wave 2, after those land** (they share files with the jobs above): 3a the `matrix.live_model(pos)` resolver and the page's model copy; 3c the wrap's scorecard on our own model; 4a freeze 2026 for adoption and re-score the switch verdicts; 4b QB-downgrade and return parameters fitted inside the evaluations; 4c train/serve skew; 5a season rollover; 5c silent fallbacks become warnings; 5d play-by-play fetched once; the stale-board alert (INF-4); the second wave of round B (waivers, trades, returns on the shared modules; league odds on the return curve).
    - **Wave 3:** 4e `trades_fit` out of sample; 6a research scripts to `scripts/research/` and dead code; 6b split `build_board` and the small decision fixes; 6d payload and build time; 6e docs agree with the code.
  - **Phase 2 pull request: louis-swanepoel1/nfl_fantasy#38** (opened 1 Dec; CI green on the first head). All four agent jobs merged and reviewed: return timelines (two reviews), round B board, views and model-inputs groups, plus an integration review of the whole branch.
    - [ ] Last job before merge (running): one absence rule on every card, any position, and Future lineups and Coming weeks read it (integration review: a ruled-out QB was full value on his card and in Future lineups while Trades marked him down; Future and Coming disagreed on a player ruled out after he played).
  - **Round B, second wave (after the pull request merges):**
    - [ ] Switch `waivers.py`, `trades.py` and `returns.py` to `lineup.py` / `status.py` (inventory rows L2, L3, L14, L20, L21, S17a–S22, S28), then delete the aliases `model.UNAVAILABLE` and `model.SLOT_ELIGIBLE`. The page: rows L19 and S34 (`index.html`).
    - [ ] League odds price an absent player at half in every later week (`league_sim.week_play_prob`); move them to the return curve.
    - [ ] The status fallback (QB, K, no id match) counts this week as game 0 even after his game is played, one game ahead of the curve (`waivers.absent_weeks`).
    - [ ] A QB or kicker on a reserve list counts 0 for the season even after games served; suspensions count 0 to Week 17 whatever their length. Neither was measured.
    - [ ] A reserve-list player who has missed games but served 0 off the report reads the placement cells (Brier z +0.9 only): run the points test.
    - [ ] `trades.collect`: the IR-slot rule ignores PUP and NFI (`status.ir_slot_ok` is unused); free agents with roster status Inactive are still used as replacements; a free agent Out on a coach's decision is left out of the replacement pool.
    - [ ] A player in the IR slot or with IR status shows 0 in Future lineups and Coming weeks for every week, while his card and trade value expect a return.
    - [ ] This week's number differs between bids (expected points) and trades (mean × chance of playing).
    - [ ] The free-agent stash minimum (30% back by Week 15) has no test; the ledger grader's pool is an unordered set (ties can name a different player each run; points unaffected).
  - **Phase 2, round B, first wave done** (owner, 1 Dec: "Can we deploy parallel agents or is that bad for token usage and quality of work?", then "Run the next round in parallel then"). Three file groups in parallel, each with its own reviewer: the board, sims and suggestions; Future lineups, Coming weeks, wrap, ledger grader and research lineup copies; statuses inside the projection pipeline. A second wave (waivers, trades, returns, the page) follows the return-timeline job.
    - [ ] Switch callers to `lineup.py` and `status.py` in file groups from `reports/lineup_status_inventory.md`, each with a before/after diff on a saved board.
    - [ ] One absence rule for later weeks everywhere: league odds (`league_sim.week_play_prob`, everything half), Future lineups (Out in full) and Coming weeks (Out back next week) still differ from waivers, bids and trades.
    - [ ] League odds and trade contention still hold this week's mean flat for later weeks and drop a team on bye from them (`league_sim.py`, `trades.py` contention); move both to `Ctx.ros_live`.
    - [ ] Bye cover: a cover can still name an IR bench player or a 0.0 fill-in; `slots_filled` gives a false "no cover" when a starter's position isn't eligible for his slot.
    - [ ] Confirm the IR slot rule in the Sleeper app (IR only, or IR, PUP and NFI) before switching `ir_slot_ok` callers.
    - [ ] Owner's call: Sleeper's own unvalued QB starter keeps his slot when my only valued QB is on the bench (`model._keep_qbs`); one line makes it strict.
    - [ ] On a fast build, a QB cleared since the last full build keeps a backup's later weeks until the next full build.
  - For Phase 6 (clean-up): `bid_value.py` keeps each player's draws between calls (exact, about 1.7 s a build); prune old `next_values_*` copies from the Actions cache; `trades.collect`'s unused `players`, `km`, `dm` parameters; `future.py`'s docstring; the offer search has no time budget.
  - Left for Phase 5c (silent fallbacks): the matrix's mean for a backup QB on the fallback path (`matrix.live`, same slip as OM-3).
  - For sign-off: `lineup_dnp_factor` still applies to my own suggested starters before kickoff (it was fitted on both sides' final lineups).
- [ ] **FIRST: other users can use the app/site (owner, 30 Nov: "Start with backlog items… First item… Should be other users can use app/site").** Every member of the league opens the site and picks their team; each gets their own This week, Waivers, Trades, Keepers, Wrap and suggestions. Later: any Sleeper league.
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
- [ ] **Own-built indicators (owner, 2 Dec 2026, with a chart of WR route participation against targets per route: "we've been making use of all the general stats/derivations, but need to add our own or even replace general ones with those we create. Make list of indicators we can test").** Each is built from free, dated raw data, tested rolling origin 2021–26 as an addition and as a replacement for the general stat it refines, with the event subsets and the player-season view. Ranked by development time and chance.
  - **What the chart says.** Among 66 WRs, route participation and targets per route are almost unrelated (r −0.13). Target share is their product, so one blended share mixes a role (how often he is out there, which moves at once with a depth-chart change) with earning (how often he is thrown to when he is, which moves slowly).
  - **Already tested, so the bar is known** (`reports/research_2026_11_29.md` §3, `scripts/route_share.py`): route share and targets per route from nflverse participation, as two extra inputs on 2021–25: WR +0.19% before the expert ranks (z 1.8), +0.05% on top; RB and TE nothing. Not tested: using them in place of the target share, with separate recency for each; role-change rows; an estimate that works in 2026 (participation for 2026 isn't published).
  - Don't repeat (dropped, with evidence): Next Gen Stats separation, air-yard share, YAC and rush yards over expected; RB goal-line and red-zone shares, pass-down role, third-down share; defensive rates by position (207 tests); efficiency in the prospect model.

  | ID | Indicator | Built from | Replaces or adds | Time | Chance | Test |
  |---|---|---|---|---|---|---|
  | I1 | **Estimated routes and route share.** Snaps × team dropbacks × his routes-per-pass-snap rate (a player trait learned from 2021–25 participation; role prior for rookies) | Snap counts, play by play, participation 2021–25 | Enabler: route share for 2026 | S–M | Needed by I2–I7 | Estimate against real routes 2021–25 by position (target r ≥ 0.95 at WR; TE and RB are the hard ones) |
  | I2 | **Route-share jump:** last game minus the three before | I1 | Adds; the WR/TE twin of the RB snap jump we adopted | S | Medium | Sound path, WR and TE; rows with a teammate out |
  | I3 | **Routes × targets per route in place of the blended target share** (rule 1): project routes on a short memory and targets per route on a long one | I1, targets | Replaces the 75/25 target-share blend | M | Medium pooled; higher on teammate-out, returner and new-team rows | Against today's expected targets on identical rows; then inside our model |
  | I4 | **Role stability → range width:** spread of his route or snap share over the last 4 sets the floor and ceiling | Snaps, I1 | Replaces one range shape per position | S–M | Tested 3 Dec, dropped: coverage is flat across thirds of his last-4 share spread (79.9 / 79.8 / 81.7%), −0.06% (z −1.3) on top of the refitted spread (`reports/research_ranges.md`) | Coverage and pinball loss, not MAE |
  | I5 | **Vacated routes:** when a teammate is out his routes go down the depth chart and targets follow each man's targets per route | I1, depth charts, statuses | Replaces the share-based teammate-out bump | M | Medium on teammate-out rows | Targeted rows; Players to gamble on hit rate |
  | I6 | **Earner without the role / role without earning** (the chart's corners): high targets per route on few routes; many routes, few targets | I1, targets | Adds a gamble trigger and a keeper input | S after I1 | Medium for gambles and keepers; low for the weekly median | Trigger hit rate; prospect model error |
  | I7 | **Rookie ramp:** slope of a rookie's route share by week | I1 | Adds to the prospect model and the gamble list | S after I1 | Medium for keepers | Prospect error, held-out seasons |
  | I8 | **QB fit:** the QB's throw mix by depth and side × the receiver's target profile | Play by play (air yards, pass location) | Adds to the QB-change inputs | M | Medium on QB-change rows; small pooled | QB-change subset |
  | I9 | **Our own expected points:** value of each target (air yards, field position, down) and carry (field position, down), and his points over that | Play by play | Replaces ffopportunity's `xfp` input | M–L | Low–medium; removes an outside dependency | In place of `xfp`, every position |
  | I10 | **Script-conditional share:** his share when the team leads against when it trails × this game's spread | Play by play by score | Replaces rule 2's flag with a number | M | Low–medium (the RB pass-down relatives were dropped) | WR3, TE2, RB backups |
  | I11 | **Catch rate over expected on his targets** (depth, down, distance) | Play by play | Replaces raw catch rate | S–M | Low–medium | WR, TE |
  | I12 | **Expected TDs:** team implied points × his share of inside-10 chances, against TDs scored | Play by play, lines | Adds a TD-regression input | S–M | Low–medium | Over- and under-performers in the player-season view |
  | I13 | **Spike-week index:** target depth × targets per route × implied total → chance of a 20+ game | I1, play by play | Adds a ceiling for underdog weeks | S–M | Medium for the range's top; no MAE claim | Brier on 20+ games |
  | I14 | **Line health for the run game:** starters missing on the offensive line × carries | Depth charts, statuses | Adds (already used for DEF) | M | Low–medium | RB yards per carry, RB points |

- [ ] **Return timelines: follow-ups from the no-game-missed fit (1 Dec, `reports/returns.md`).** Measured while fitting the curve, not built:
  - [ ] **Healthy players don't deliver every later week either.** A healthy player delivers 91% of his level next week, falling to 78% by week +5 (missed games, lost roles), but every later week counts in full. That is why "half" beats the return curve on raw points (−2.5%, z −1.0) while losing badly on calibration. The general fix is a delivery factor in `Ctx.ros` for everyone; test rolling origin on weeks +2 to +5.
    - **Run 2 Dec 2026** (`reports/research_delivery.md`, `scripts/delivery.py`, not wired): measured 92% next week → 85% at +5 (78% not reproduced); it is the chance of playing, the level when he plays is 1.00. Level × d passes both paths as a level shift (+3.6% absolute, +3.0% squared error, every season) but reorders nobody usefully (flipped pairs right 46–52%); state cells not recommended (the returner cell passes the sound path on error and orders WRs worse). Next: independent review, then wire `delivery(position, horizon)` into sums only.
  - [ ] **Hurt in the game just played.** A Sleeper "Out" left over on Monday is read as out for the next game (0%, then the curve). In 340 past cases 21% played the next game. Fit it as its own state from `left_injured`, so the number doesn't flip when stats publish, and so a QB (24% on the fallback) and a receiver (0%) are read the same way.
  - [ ] A body-part level across positions in the no-game-missed ladder: Brier +0.7% (z 2.5, 5 of 6 seasons); concussions 74% → 77% said against 83% back. Points test not run.
  - [ ] QBs and kickers are on the status fallback (`Returns.adjust` serves RB/WR/TE only); a QB out for weeks restarts the four-game count each week.
  - [ ] A confirmed reserve list with 1+ games served reads the off-report cells, which are too fast for real placements (61% back by the fifth game against 14–24%); the four-game floor counts games off the report, not games since the placement.
  - [ ] Routine refit once Week 12 is complete (`returns_fit.py rows`, then `params`).
- [ ] **Later weeks ignore the schedule (owner, 1 Dec: "upcoming schedule makes me think Okonkwo can be dropped next week instead of Strange"; then "If I mention something not taken into account, make a backlog note to incorporate it").** Weeks after next are (next week's value + our model on a neutral game) / 2, held flat, so a run of hard or soft opponents isn't in the number. Okonkwo's Weeks 14–17 opponents rank 5th, 19th, 2nd and 7th toughest against tight ends; Strange gets the softest (WAS) in Week 17.
  - Known (`reports/research_later_weeks.md`, 1 Dec): our model run on each later week's own game (estimated lines, the opponent's points allowed to the position) gained +0.63% against +0.91% for the neutral blend; the three-way blend (+0.96%) didn't clear the 0.5% floor over it. So the general form was tested once and lost.
  - [ ] Retest narrower forms, rolling origin 2021–26, on weeks +2 to +5: a capped opponent factor on top of the neutral blend (points allowed to the position over projection, season and last 5; cap ±10% as rule 1), by position, and on the playoff weeks alone (they count 1.5×).
  - [ ] Whatever the test says, show it: each later week's opponent and its rank against the position beside the number in Future lineups, Coming weeks, waiver targets and drop rows, so a schedule call can be made by eye.
  - [ ] **Defences on extreme runs (owner, 1 Dec, on AJ Barner vs Dallas: "data suggests them and the Titans on generationally bad runs").** True on points: Tennessee allow 29.7 a game (39.6 over the last 5), Dallas 29.2 (34.2); both are bottom two against QBs and WRs. Not true by position: Dallas allow 11.5 to tight ends (22nd most; league 13.1). Today the lines carry the defence and rule 1's nudge is capped at ±10%; 207 opponent tests added nothing on top of the lines (`reports/research_2026_11_30.md`). Not yet tested: the tails alone. Do the lines under-react when a defence's last 5 is in the worst or best two in the league, and does it differ by position (a WR funnel that spares the TE)?
  - [ ] Same conversation: Malachi Fields (snap share 75% → 87% and target share 13% → 18% since his bye) was not on Players to gamble on. Check whether `spikes.py` missed him on a threshold or on the list's size, and whether a "since the bye" step-up is a trigger worth testing.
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
    - Follow-ups: K's 2022 is still −1.1% vs the matrix. A kicker's first game for a new team is −3.0% (n 105), so test dated signing news when a source exists.
- [ ] **Follow-ups from the 28 Nov–1 Dec research** (open):
  - **Prospect off-season context:** call `keepers.set_prospect_offseason(hist, id_map, season, next_team, drafted)` in the build once next season's rosters and rookie class exist (after the NFL draft). Until then those WR inputs read their training mean. Owner of `build_board.py`.
  - **Each off-season, refresh the history files:**
    - `data/training/dyn_ranks.json.gz`: `keepers_fit.py dynasty <db_fpecr.csv.gz> <versions dir>`, using DynastyProcess's archive plus its live file's committed versions;
    - `data/training/ecr_hist.json.gz`: `ecr_hist.py pack`.
  - **DEF vs a new QB:** before kickoff we catch only 65 of 179 new starters. Test an earlier expected-starter signal (a practice-report QB1 out, a Sleeper depth-chart change).
  - **RB backups:** what's left (−0.63% vs the matrix) is RB1-Questionable weeks (who actually sits) and new-team backs (−1.1% with the backfield inputs). A dated text source of workload news would be the lever.
  - **Expert ranks in the matrix's own designs** (the benchmark): not yet tested.
  - **TE YAC over expected** (NGS, +0.32%, z 2.1 on top of the ranks): a challenger candidate, not yet added.
  - **Data once it exists:**
    - re-test route share when nflverse publishes 2026 participation (`route_share.py available`);
    - test trending adds and Sleeper's news fields once a season is recorded in the ledger.
- [ ] **Written news for expected workload** (owner unlocked ESPN, RotoWire, NBC/Rotoworld, CBS, NFL.com, Reddit and the archive on 30 Nov). Aim: RB backups, returners and role changes announced in the week.
  - **Run 1 Dec 2026** (`reports/research_news_text.md`, `scripts/news_text.py`, `tests/test_news_text.py`):
    - No usable dated history. ESPN's player feed keeps the latest 25–48 items a player (about a season), and the rest keep only the latest. Terms bar automated collection at RotoWire, NBC, NFL.com and ESPN/Disney; Reddit disallows robots; the archive is unreachable. Nothing tested, nothing adopted.
    - Built and offline-tested: a collector on Sleeper's player news feed (latest 10, polled when `news_updated` moves), phrase rules per clause, and the ledger record (`news_text`, signals only, with first-seen times) with point-in-time features.
    - Live snapshot, 566 players: 18% of RB backups carry a role signal in a week. Availability rules were right in 20 of 21 hand-checked items, role rules in about 16 of 28.
  - **Open:**
    - Wire the build hook (`news_text.live` in `features.live_signals`; `"news_text"` in `build_board.write_signals`).
    - Test at the end of 2027: about 24 recorded weeks, on the sound path, on RB backups, returners and all RB/WR/TE.
    - Page: the latest dated news tag per player (proposal in the report, §6).
- [ ] Rookie and young-player prospect value for the draft (off-season, owner 30 Nov: not now). Keepers are done above.
- [ ] Draft functionality (off-season). **Owner, 30 Nov: "Wait with the draft. That is off season work. Not now."** Don't start until the season ends.

### Page faults seen on other teams' boards (review of the QB-changes and Auto-subs job, 2 Dec 2026)
Found by the independent reviewer on the 12 cache-built boards; all are on main already and none is on the owner's board. They go with row 4 of the plan.
- **A lineup line that ends in "and".** Teams 5 and 6: "Start Downs at FLEX and Samuel at FLEX; bench Gordon, Watson and". The list of benched players loses its last name. Fix in the line builder (`suggestions.week_lineup`), with a synthetic test of three or more benched players.
- **Your lineup starts below the first screen when a board has three suggestions.** Teams 5, 6 and 8: "#compare starts 507px down" (519px for team 8) when their board is served as `data/board.json`. CI only smoke-tests the owner's board. Fix: run the smoke test's first-screen check on every built board, and make the suggestions fold so the lineup stays on the first screen.
- **QB-changes rows sit 17px from the left; the card's header sits at 33px.** Align them.
- **A manual late-swap suggestion's why is a line of times** ("Smith kicks off Sun 20:00 SAST; inactives ~Sun 18:30, then Etienne (Sun 23:25) at FLEX"), with no chance of playing or value. `tests/test_switch_board.py` fixes its opening words; change both together. This league uses auto-subs, so it shows only for starters beyond the allowance.
- **Three copies of the last-name helper** (`qb_changes.short`, `model._last`, `suggestions.short`), and all turn "Amon-Ra St. Brown" into "Brown". `suggestions.short_names` is now the one place for a roster's names; move the other callers to it (CLAUDE.md, one method per quantity).

### The expected starter when the depth charts disagree behind an injured QB1 (builder and reviewer, 2 Dec 2026)
- **Seen on:** Arizona, Week 13. Beck is Out. We expect Kedon Slovis, the next man on the nflverse depth chart. Sleeper's chart has Josh Johnson second: he started the last game and is healthy; Slovis is fourth there.
- **Today:** `qb_context.expected_starter` follows the nflverse chart. The QB-changes row now adds "Sleeper lists Johnson next", so the page says the sources differ, but the receivers' projections (QB volume, catch rate, the QB-downgrade layer) follow Slovis.
- **Test:** on every 2020–26 team-week where the QB1 is ruled out and the last game's starter is healthy and is not the chart's next man, who started? Compare three rules on the right-starter rate, then on receiver error for those weeks: the chart's next man (today), the last game's healthy starter, and Sleeper's first healthy QB (live only; the ledger has recorded Sleeper's chart since 1 Dec). General rule for every team; Arizona only checks the live result.

### "Backup QB again" has no line on This week (owner's call, 2 Dec 2026)
- The QB-changes card used to carry rows for the Chargers and the 49ers ("Your players: Ladd McConkey", "De'Zhaun Stribling") only because Sleeper's chart still listed the injured starter first. Those rows were not changes (the same backup started last week) and are gone.
- **Today:** nothing on This week says a receiver of mine plays with a backup QB for a second or later week. His projection already counts it (rule 1).
- **If wanted:** a small standing note on the player's row ("backup QB: Uiagalelei, 2nd start"), from `qb_context`, for every team. Display only.

### Left by the auto-sub and hurt round (builders and reviewer, 2 Dec 2026)
None of these blocks the pull request; each is true on the 12 boards built from the 1 Dec cache. Page-only items go with plan row 4, the odds item with row 11.

**Decisions and models**
- **This week's chance for a player hurt in his last game is adopted on calibration, and is worse on this week's absolute error** (−21.8%, z −4.8; QB starters 5.1 → 6.5 on 40 rows). `CLAUDE.md` now states it as an exception. Test: should the adoption rules name probabilities as their own unit (Brier), or should a chance also pass a points bar? QB evidence is in sample; run it rolling origin. Refit on the ledger's recorded Sleeper statuses after the season.
- **Star drops for one-week streams.** The drop list now reads the board's lineup, so a star the board benches (Out, bye, or behind an auto-sub) can be the drop: team 3 "Claim Eagles, drop Bowers", "Claim Stevens (K), drop Barkley"; team 2 "drop Jacobs"; team 7 "drop Tank Dell"; team 9 "drop Woody Marks". Inside the stream cap as written. Change: a stream drop also has to be worth less than the stream's gain on keeper value and on his priced rest of season (`waivers.as_drop` or `stream_caps`); test on synthetic rosters.
- **Stacked K/DEF steps count one slot twice.** Team 3: Zvada "+8.6 this week" and Stevens "+9.6" for one empty K slot; teams 3 and 5 plan a DEF switch and also advise a stream measured against the old defense; team 10's K section says "Switch to Zvada: 9.2 vs 7.8 a week" while the plan says "worth $0"; teams 4 and 5 show "Stream Eagles at DEF" with nobody to drop. Change: one valuation for a K/DEF move (`waivers.kdef_ros_live` against `importance_pivot`), later steps measured against the roster after earlier ones, and `claim_plan` records "no bench player to drop".
- **A free agent who raises this week's lineup but doesn't beat a drop by 0.5 a week rest of season is still not a row.** Rows are built from rest-of-season gain. Owner's rule 8 ("We want the most points") says he is a target; needs a one-week add with a drop in row building and `stakes`.
- **Bid tiers aren't sized by the this-week gain.** Team 12: Gainwell $4 → $16 for +0.9 this week because a Questionable pickup who would start is "starter now". Team 4: Vele +0.25 as a better sub becomes a $1 "Starter soon" claim (gains under `MIN_START_GAIN` count but aren't named). Team 6: a bench row worth $10 loses its drop to a second kicker worth +1.0. Team 1: Dulcich over Barner on a ten-cent rounding. Team 9: the Hill claim is in the plan but not in the three suggestions.
- **Planner.** Two-for-two switches aren't searched (1 of 600 random rosters 0.5+ short). `_auto_subs` still picks subs by most starters covered, then most valuable, not by lineup worth. A benched player in doubt is only tried with a sub already on the bench. The planner's total can dip when a bench player is added, because the manual plan may give up a point to hold a late backup that `lineup_worth` doesn't count. A locked-in pair counts the starter at his own number in the bench close call.
- **Coming weeks and Future lineups cut at a chance of 0.5** while This week starts the same player: team 1 "Need 1 TE: Loveland (just under 1 in 2 play Week 13)", team 6 "Need 1 QB", Week 14 benches Watson (team 5). Change: read the same expected points as the lineup (`coming.week_absence`, `future.py`).
- **A hurt QB's receivers still read the fill-in** whatever his chance; over 0.5 the two would disagree (nobody is today). A backup QB in the state has two chances across builds (uncapped as next week's game in `waivers`' fallback, capped once the week starts).
- **A league without auto-subs now differs from main in two ways** (not this league): a Questionable starter whose only cover costs over 1 point is told no bench player fits, and the waiver changes (`plan_top`, `future_sign`, `board_lineup`) apply. Held by unit tests only; no board was built with auto-subs off.
- **Tests still missing** for two rules of the slot-pricing review: the auto-sub given the manual-swap discount in `sim.py` (line 522) and the chance fallback when `p_play` is missing (`model.py`). Mutation spec: scratch `review_final/muts.json`, ids B6a and B6c.
- **Tied changes.** Team 4: "Start Rodriguez at FLEX; bench Hampton" at 11.6 v 11.6. A change on a tie shouldn't be advised.
- `bid_value.covered_lineup` is now only a stand-in when no planner is passed; no live board reaches it. Remove later.

**Page (row 4)**
- The waiver class "auto-sub" has no label in `index.html` `IMP_LABEL`, so the chip shows the raw word; `plan.skipped` and `plan.best_unclaimed` aren't rendered.
- 43 of 593 texts are over 140 characters. New ones are the hurt notes (245 characters on teams 1 and 8, 249 on 9, 194 on the owner's Strange card); lineup reasons on teams 2, 4 and 5 are 150–196.
- One chance, three wordings: flag "46%", note "about 1 in 2", Coming weeks "just under 1 in 2". The opened row and the flag still say "Out (Concussion)" beside the "Listed Out" chip.
- A covered starter's card drops "slot worth" for length while his row leads with it (team 5, Charbonnet).
- Teams 1 and 8: suggestion title "no later backup on your bench" over the why "Auto-sub a free agent".
- `#compare` starts below the first screen for teams 1, 4, 6 and 8 when loaded as the owner's board with the "Built 15h ago" banner and three suggestions; it would bite the owner's board when stale.
- The matchup hero's total (a simulated mean) and the Starters total (medians and slot worths) differ, and the same matchup has different numbers on the two teams' boards (own side: suggested lineup; opponent: Sleeper's).
- Team 6 has no QB advice on Waivers while its card says "Auto-sub a free agent for Watson" (rows are RB, WR, TE, K, DEF).

### Left by the concise-text round (plan row 4; builders and the chief of staff's review, 2 Dec 2026)
Done in that round: every card, flag, suggestion line and why inside 140 characters on the 12 boards (0 of 593 over; 43 before); one wording for a chance; "Listed Out" on the card; the lineup line no longer ends in "and"; the "Auto-sub" chip label; QB-changes rows in line; one last-name rule ("St. Brown"); a manual late swap's why is the card; suggestions fold only where the lineup would leave the first screen. Of "Page faults seen on other teams' boards" above, all five are closed.
- **Both notices at once** (the age warning and a build-problem notice) plus a three-line first suggestion puts Your lineup at 505px at 360x640 (limit 480), even folded. No board has it. Another team's stale notice was not measured at 360x640.
- **Teams 5 and 10 sit 4px inside the limit** at 390x664 with three suggestions showing; a slightly longer line folds them. The fold is decided when a view is shown and on a width change only.
- **Last-name copies left:** `future.short`/`shorts` (Future lineups would still say "Brown" for St. Brown), the page's `qbLast` and `noSuffix`, and the role note in `returns.py` (it can't see the roster, so a third player with the same surname would be ambiguous). The board's short names sit in a module variable (`suggestions._ROSTER`) while `suggestions()` runs; passing them to each rule is about 40 call sites.
- **Not routed through the cap** (none is over it today): `qb_changes` why and source, waiver row notes and K/DEF advice, trade notes, wrap review texts, Coming-weeks cells.
- **Odd wordings kept:** "0 of the 4 win points left gets you in about 100% of the time" (teams 3, 8; `league_sim.path_text` when the count is already banked); Coming weeks lists every absentee under one need ("Need 1 DEF: Christian Watson (...), New York Jets (bye)", team 5); the hurt reason sits in a bracket inside a bracket ("Loveland (Hurt in Week 12 (knee): 46% back by Week 14)"); "IR with no return timeline: his later weeks count 0" beside "Out, no timeline: 24% back by Week 14".
- **Display choices to confirm with the owner:** a hurt-pending player's injury flag is amber ("Listed Out"), no longer red; the "Auto-sub" waiver chip uses the neutral tone.
- `plan.skipped` and `plan.best_unclaimed` are still not rendered on Waivers. `returns.hurt_text`'s `cautious` argument no longer changes the words and can go.
- With an unknown listing in the action and long names, the chance and value give way under the cap (synthetic only).

### Done 2 Dec: Coming weeks and Future lineups no longer call a player in doubt "out" (Opus item 2; builder, independent review, one fix round)
Left: Coming weeks counts any chance above 0.5% as a full body (a sole TE at 2% back reads "Covered ... In doubt"); team 6 Week 14 shows "Bench Ryland (bye)" with an empty "Projected: ." why beside "No K for Week 14" (older); a player Future marks "no projection" still counts as a body in Coming weeks (older).

### Done 2 Dec: waiver stream drops, K/DEF steps counted once, no stream without a drop (Opus item 3; builder, chief-of-staff redirect on the drop cost, independent review, one fix round)
Left: the drop cost is value over the 4th-best free agent, not lineup-aware (weeks he'd start or cover); the replacement level ignores the plan's own claims and averages playoff-weighted values against raw weekly ones; team 2 still streams over Jacobs (Out; 1.8 over the replacement against a +2.0 stream); team 10's K card says "starts for you" and "worth $0" together (a 9.2 vs 7.8 a week switch valued at $0: upstream importance oddity); keeper_loss is 0 on every board today, so it is held by tests only.

### Left by the CI review (row 13, 2 Dec 2026)
- No test checks that every offline test module is in `OFFLINE_TESTS` (a module dropped while resolving a conflict would go unnoticed); `tests.test_waivers` and `tests.test_week11` are outside it today.
- `ci_gate.decide`'s docstring still says run starts are "runs that succeeded or are still going" (now `build_start`).
- No crons for a Wednesday opener, London morning games or Thanksgiving/Black Friday (all past for 2026; add before 2027). The EDT copies fire and stop in the gate all November (~1 minute each, ~22 a week).
- A manual non-fallback run still runs the ~10-minute live tests after the build and holds the pages-main group until they finish, which can delay a team-news cron.

### Left by the challengers review (row 7, 2 Dec 2026)
- Nearest misses, none promoted: QB no_median_offsets +0.40% (z 2.03; short of the 0.5% bar), TE -breakouts (2026 z 2.2, pooled z 1.33), DEF +elim_late (pooled z 1.16).
- The wrap's watch line still says "promotion needs 2 SE and 0.5%", ignoring the sound path. The graded rows are chosen with Sleeper's projection ≥ 3 (row selection, not an input). Any matrix.py edit throws away the cached weekly records (a cold re-walk, about 2 minutes). No test checks how many rows each challenger covers. The arch_eval registry test is skipped without numpy, so CI never runs it.

### Left by the schedule-tags round (plan row 5, 2 Dec 2026)
- Fields on the board the page doesn't show yet: `sched_sum` on Your moves steps, Players to gamble on, Second look, Pushed down by returns, held players and the K/DEF tables; `coming.weeks[].missing[].sched`; `players[].ros_sched` (no view lists a card's weeks).
- Ties aren't marked ("1st" when three kickers share it); the How-this-works line sits under Coming weeks only and doesn't say a DEF is ranked against the offence.
- Each board grows about 51 KB (owner's 445 → 496 KB). If that matters on a phone, drop `sched_sum` on the gamble and second-look rows first; `board.sched` can rebuild it.
- The narrower model test (a capped opponent factor on top of the neutral blend, weeks +2 to +5, by position and on the playoff weeks) is still open in "Later weeks ignore the schedule".

### Small wins should be banked (owner, 2 Dec 2026)
Owner: "Do the interp, but I think we should incorporate the wins. 0.23% is something and getting something like that every other day accumulates over time to the best model possible."
- Today: the 2-SE path needs a pooled gain of 0.5% of the error, so a real +0.2% to +0.4% change is dropped unless it also fits the sound path. Examples waiting: QB no_median_offsets +0.40% (z 2.03), TE -breakouts (2026 z 2.2, pooled z 1.33), DEF +elim_late (z 1.16); the opponent tests' best +0.16% (z 1.4).
- The risk to price: with hundreds of ideas tested, a z of 2 alone lets noise in (about 1 in 40 nulls passes one-sided), and noise adopted every other day accumulates too.
- Test (Fable, with the model queue): a small-win path with no 0.5% floor, e.g. pooled z ≥ 2, a win or tie in 4 of 6 seasons, 2026 not worse, and the re-check after 4 graded weeks removing it if it turns negative. Replay it over every change tested in `reports/` since 2021 as if adopted in order (rolling origin), and compare the cumulative error of "strict", "small wins" and "sound path only". Adopt the bar that gives the lowest cumulative error; record how many of its adoptions later reversed.
- Then let the weekly challengers loop (`challengers.py`) promote on that bar.

### What the backfield-split research left (2 Dec 2026, `reports/research_backfield_split.md`)
Owner's report: Chase Brown looks like a 1A/1B split with Perine. Found: the split is real since Week 5 (carry share 82% → 53%, Perine ahead in the red zone), and we projected Brown 16.6 against 13.3 scored over Weeks 2–11 (under in 7 of 9). But league-wide, backs whose share fell are not over-projected (median miss +0.5), and all 19 share, red-zone and teammate inputs tested slightly negative: none adopted. Fixed: snap counts listed as "HB" were dropped (`sources.SNAP_POSITIONS`), so some teams' backs had no snaps.
- [ ] **A persistent miss on one player.** The model does not learn from its own running miss on a player within a season (Brown: about 3 points high for nine weeks; his level is held up by expert rank, last season and the lines). Test, rolling origin, all positions: a shrunk mean of a player's last N residuals (N 4, 6, 8; shrink by games) as an input or a post-fit offset; report the over- and under-performers' late residual (the player-season view), and whether it only re-learns form (already tested: points barely persist).
- [ ] **`matrix._window_mean` skips games with no red-zone touch** instead of counting 0 (Perine's `rz` reads 3.5, true 1.75; Brown's `gl` 2.0, true 1.0). Same in training and live; a fix changes every row: full check.
- [ ] **WR target-share step** (last 3 minus season): +0.03% (z 1.2, all six seasons level or better) on a quick check; run the full check under the small-wins bar.
- [ ] Rebuild packed and cached rows for the "HB" backs at the next full check (training rows keep the 0.60 default until then). Two other players show the 0.60 default (Cook, Freiermuth): check whether it is their true value.
- [ ] The wind input read 8 mph for every outdoor CIN game while the board's text said 12 mph this week: reconcile.
### A lead back sliding into a 1A/1B split (owner, 2 Dec 2026)
Owner: "I have a problem with chase brown's prediction. Initially I believe he was RB1, but now it looks like a 1A/1B split with perine. Perine is getting more work in certain weeks, more redzone touches. Could be more in wet/windy games or just the latest trend, but either way our prediction is making a mistake somewhere. Find it and fix it."
- Today: the board has Brown at 14.5 this week (mean 16.0) and 14.7–14.9 a week for Weeks 14–17. A back's role comes from his share (75% season, 25% last 4), the experts' view of the backfield (`om_rb_esh`) and last game's snap jump; red-zone and goal-line share by recent games is not known to be an input. Already tested and dropped at RB: role offsets, carry-share volatility, pass-down role.
- Running 2 Dec (Fable): diagnose the CIN backfield by week (snaps, carries, red-zone and inside-the-10 share, residuals), then test the general trigger on every RB week 2021–26: a back whose recent share of carries, snaps or red-zone carries is below (or above) his season share; candidate inputs are a recency-weighted share, last-3 minus season, red-zone share and its change, and the teammate's rising share; weather × share only if the data shows it. Adopt only what passes a path; report `reports/research_backfield_split.md`.
### Left by the delivery factor (row 6, 2 Dec 2026)
- [ ] Rerun the hurt-in-his-last-game family for later weeks now that healthy players are delivered (it lost −10.4% on later-weeks points before; expect the concussion-only split to go).
- [ ] An absent player's level when he returns is 1.10–1.19 of his published level, and his curve-priced weeks are 5–30% low (Bowers 1.36, 1.13, 1.04; Goedert 1.22, 1.32, 1.17). Test lifting it, and the healthy × factor against absent × return-curve ordering, rolling origin.
- [ ] League odds are not delivered (`league_sim` uses a flat projection; `TAU` and `BLEND` were calibrated on unscaled numbers): re-run `league_backtest` with the factor before wiring it there.
- [ ] QB and K cells were measured against "this week's mean held flat", not `qb_ros`/`kdef_ros_live`: re-test on the board's own method in the full check. The QB cell is a blend (level 16+ plays 0.93/0.88/0.85; under 12, 0.70/0.66/0.60).
- [ ] The trade replacement level is one flat average that includes this week (`trades.py` about 704–726): make it per week at the same horizon. The trade `delta` (`trades_fit`) was fitted on if-plays points: refit. Replay an open-trade week (trades are closed on the Week 13 boards, so suggestions were not seen).
- [ ] The stream cap's eligibility compares an unscaled absence-priced drop with delivered free agents (team 12's Eagles stream over Boston went away for this reason).
- [ ] A waiver row's own "Rest of season/wk" tile is the delivered number with no label; the "counting missed games" words on a K/DEF card were not checked in a browser; the tile check is an offline test, not in the smoke test.
- [ ] Absolute thresholds tuned on if-plays numbers now bind about 10% tighter (`MIN_GAIN` 0.5 a week, `PIVOT_GAIN` 0.75): re-tune or state them on the delivered basis. FAAB points per dollar on the owner's board 0.214 → 0.14 (FAAB asks in trades rise once trades reopen).
- [ ] A full check with rows rebuilt and a live replay over earlier weeks.

### The opened player row says everything twice: make it concise (owner, 2 Dec 2026)
Owner, on a screenshot of an opened lineup row: "Next to name in smaller text the opponent. @ten or vsten type thing. Remove the long line of text under name. (People using has have sleeper and use it. No use in repeating) Remove 'ours' entire line. QB stats like quality x 0.84 should not show for himself. The title of game script etc can stay. But 45 total, favoured by 4.5 is bad. Use op or down arrows showing favoured by and get something for total. NFL playoff odds should just be playoff ods. Remove the if he plays everywhere. Make it an asterisk or something if player is questionable. Back to total and spread. It is literally in scorecards and then it's mentioned again. Wind can also just be a direction arrow and value. You get what I want? Conciseness. Better design. Focus on what I mean, find all the places in the app it happens and fix it".
- The rule behind it: one fact, one place, in the fewest marks; nothing Sleeper already shows; symbols before sentences. Apply it to every view, not only the opened row.
- [ ] Row: the opponent beside the name in small text ("@TEN", "vs TEN"); the line "QB · WAS @ TEN · Sun, 06 Dec, 20:00 SAST" under the name goes (kickoff only where a decision needs it: the auto-sub and late-swap deadlines).
- [ ] Remove the "Ours 19.6 · 95% to play, 20.5 if he does · own model 20.5" line. "If he plays" wording goes everywhere; a player in doubt gets a mark (an asterisk on the number, his chance one tap away).
- [ ] Spread and total sit in the tiles only; adjustment chips keep their title and number ("Game script +7.6%") and lose the repeated words; favoured or underdog as an up or down arrow with the spread, a compact mark for the total.
- [ ] "QB: X · quality 0.84×" never shows on the QB's own row. "NFL playoff odds" reads "Playoff odds". Wind is a direction arrow and a value.
- [ ] Sweep every view for the same faults (waiver rows, Future lineups, Coming weeks, Wrap review, trades): repeated facts, sentences where a mark would do, labels that explain Sleeper. Queued behind the keeper counts (both edit `index.html`); page-only, reviewed by the chief of staff from before/after screenshots.

### A count of keeper values per team; a pick another team needs for its own keeper is not for sale (owner, 2 Dec 2026)
Owner: "Trades are done. I can do trades after the season, but to work that value out is something. Other teams have keepers and wouldn't trade for both ... so a pick swap for caleb in 6th seems like a stretch. Add a count of keeper values."
- Today: the page suggests "Trade for a 2027 6th to keep Williams ... a 6th costs about 14.8 (Brown's Recovery Centre holds two)" and Get a pick prices every holder of a round the same way. It does not ask whether that team needs the pick for its own keeper, or has more keeper-worthy players than its two slots.
- [ ] Per team (League → Keepers, and beside each holder under Get a pick): the count of players with keeper value above $0, the best two with their rounds, and the rounds they therefore need. Simple display; top of the plan after the range bar.
- [ ] Get a pick and the "trade for a 6th" suggestion: a holder who needs that round for one of his own best two keepers is marked "needs it for <player>" and ranked last (or left out); a holder with a spare pick in the round, or with no keeper in it, is "likelier yes". A team with three or more keeper-worthy players is a seller of keepers (the mirror trade: my pick for his third keeper).
- [ ] After-season trade value: work out a trade's worth on next season's terms only (keeper value over the pick it costs, picks at chart value, FAAB worthless), since rest-of-season points are 0 by then.

### A market trade chart to compare with, and keeper value on waiver targets (owner, 2 Dec 2026)
Owner (with a rest-of-season rankings and trade value chart from a public post, final version for trade-deadline week): "Trade target post we can compare with. Interesting to see if we are out, ROS is something that's important along with keepers. Also, caleb douglas dropped in waivers today. Get him and maybe keep for a 10th next year? Could be really good if they get a qb next season".
- Compared by hand on the 2 Dec board (their rank → ours): Gibbs 1 → 1, Smith-Njigba 2 → 3, Chase 3 → 4, McCaffrey 6 → 7, Irving 11 → 10, Henry 40 → 41 agree. We are higher on Hubbard (10 → 2, keeper value), Chase Brown (60 → 33), Warren (81 → 52), Okonkwo (115 → 63), Javonte Williams (21 → 15). We are lower on Walker (5 → 24) and Bowers (12 → 80), both priced on a return curve; on QBs (Allen 13 → 70, Daniels 50 → 93: our value is over a waiver QB in a 1-QB league); on Lamb (4 → 9), Etienne (83 → 100), Perine (94 → 130). James Cook, Gainwell, Hill and Douglas are not on our chart at all (free agents or unvalued: check why Cook is missing).
- [ ] The chart's own basis differs (ours: points over a waiver pickup plus keeper value; theirs: a market consensus). Test whether market value is information we lack: scrape nothing whose terms bar it; FantasyPros rest-of-season rank is already an input. Check the two biggest structural gaps first: players on a return curve (the delivery-factor review found them priced 5–30% low) and QBs.
- [ ] **Waiver targets carry no keeper value** (`keeper: None` on the row). Douglas was drafted in round 11 (pick 124, by the owner), so he keeps at a 10th; the page doesn't say so and the bid ignores it (suggested $0 against a likely $2). Show the keep round and the prospect value (`keepers_fit.py prospect`) on every free agent's row, and let the bid count it (`bid_value.future_sign` already reads keeper value above $0).
- [ ] The prospect model's off-season inputs (vacated targets, a team change, a new QB) are at their mean in season: the owner's reason ("if they get a qb next season") is exactly what `keepers.set_prospect_offseason` would price in the off-season.

### Colour on the range bar showing likelihood (owner, 2 Dec 2026: "Colour on the bar indicating likelihood?")
Simple page change, so it tops the plan. Today each row's floor–ceiling bar is one flat colour from the 10th to the 90th percentile with a tick at the median. Change: shade the bar by how likely each score is (darkest where scores are most likely, fading toward the floor and ceiling), from the same range the board already carries (p10, p50, p90, mean), so a long thin tail reads differently from a tight range; never colour alone (the numbers stay one tap away). Running 2 Dec.

### Floors in a start/sit call, and check-downs under a new QB (owner, 2 Dec 2026)
Owner: "Ettiene over brown for this week maybe? I feel the likelyhood/chance of a little points from brown is high. We need something for that? Etienne the lead back and the passing back ... and a new qb. Lot of check downs for new qb's right? Higher floor maybe? Or still Brown?"
- Today: the lineup is chosen on the median; each row has a floor–ceiling bar (10th to 90th percentile: Brown 6.1 / 14.6 / 26.5, Etienne 2.4 / 8.0 / 18.3 on the 2 Dec board), but nothing states the chance of a bad game, and a close call is flagged only on the median. Measured 3 Dec (`reports/research_ranges.md`): ranges covered 81.6% overall, 77% for startable backs with 14% under the floor; the refitted range has Brown 6.7 / 9.8 / 15.0 / 20.4 / 26.9 and Etienne 2.4 / 4.9 / 8.2 / 13.5 / 18.4 (p10 / p25 / p50 / p75 / p90).
- [ ] Show it: on a close call and on an opened row, the chance he scores under a line that matters (e.g. under 8 points, or under the bench alternative's median), from the same range. Row 9 is done and the board carries p25 and p75, so this can be built (page).
- [ ] Should the lineup ever prefer the higher floor? Only when the matchup odds say so: a favourite wants the floor, an underdog the ceiling. Test on the matchup simulation: choose the lineup that maximises the chance to win (and to beat the median), not the points; measure on graded weeks.
- [ ] **New QB and running-back targets.** Not known to be tested for backs. The QB-change research covered receivers' roles and efficiency across QBs. Test, rolling origin: a back's target share and receiving points in a new starter's first 1–4 starts against his share under the old QB, by the new QB's experience (first career starts against a veteran), and whether `own_model` under-projects pass-catching backs there.

### Left by the concise redesign, the keeper counts and the range bar (2 Dec 2026)
- [ ] Build-side texts still say "if active" (the Auto-subs card "Smith 72% to play, 12.1 if active", close calls, the this-week suggestion): reword in `model.py`/`suggestions.py` to the asterisk convention. The hurt flag repeats the chance beside the new chance line.
- [ ] No wind direction on the board (the chip shows "8 mph" with no arrow): carry direction from the weather source. K/DEF stream rows have no `home` field, so the page prints "vs" for away games.
- [ ] The sweep outside This week was light: the bid-reasoning sentence on waiver rows ("This week +0.0 pts (+0.0% to win ...); later weeks +2.6 pts ...") should be marks; Coming weeks, Wrap review, Trades and League were not changed.
- [ ] Owner to confirm: the asterisk rule (a listing, or under 95%); the team prefix kept before "Playoff odds"; matchup-card sentences folded under "How it's built"; the QB line keeps both the multiplier and the percentile although they can disagree (0.84× but 52nd percentile).
- [ ] Range bar: no tails beyond p10/p90 and no "chance under X" figure until the board carries more percentiles (with plan row 9).
- Left by the range research (3 Dec 2026, `reports/research_ranges.md`):
  - [ ] The chance a healthy-looking fringe player sits is far higher around our own projection than the simulator assumes (RB projected 4.5: 23.5% against 1.4%), but only 45 of 4,982 such rows had a Sleeper projection of 3+. Count it on the ledger's published cards, then decide the variant that refits it (+0.21% more, z 5.0, if those zeros are real).
  - [x] The range's p50 was not the board's projection: done 3 Dec, p50 is the row's number for a player expected to play.
  - [ ] Page: for a player in doubt read `range.plays` and `range.p_zero` (the board carries them) with the asterisk convention; today the bar still shows the mixed range ("Median 0.0" beside 3.7 for Strange).
  - [ ] The refitted spread has no measured gain at RB, WR and K on played rows (RB floor −0.45%, z −2.1): recheck on the ledger after 4 graded weeks.
  - [ ] Refit the simulator itself on our own projection, with the matchup and league backtests; today only the card's range is.
  - [ ] Returners sit low on both sides of the range (floor factor 1.52, ceiling 0.73): a level effect; a state table would pass the sound path (+0.12%, z 1.8; returners z 4.9). Owner's call, or fix the level.
  - [ ] The auto-sub slot range is still the simulator's.
- [ ] Keeper counts: the off-season offer is picks only and splits the surplus evenly although a third keeper is worth 0 to the seller; a holder whose keeper could move to an adjacent round still counts as needing the pick; the "no team can spare" case is held by tests only.

### Research of 3 Dec 2026: what was found, and what is not adopted
- **A persistent miss on one player (the Chase Brown question, `reports/research_running_miss.md`): not adopted.** After the model as is, 2–4% of a player's running miss persists at RB and WR, none at QB, TE, K, DEF. Highly projected backs who have been well under our number are under again only 45% of the time (median miss +0.8). Seven or more misses in nine happens to a correctly projected player about 1 time in 11. One primary variant named first and six others, none above z 1.2. Not run: a count of weeks under our number in place of a mean (bounded at 2–3 percentage points; low priority).
- **The small-wins bar (`reports/research_small_wins.md`): evidence in, owner to decide.** 873 one-change tests in 167 ideas replayed season by season. Dropping the 0.5% floor (z > 2, 4 of 6 seasons, latest season not worse) is not harmful and not shown better than strict: the extra adoptions realise about +0.05% a season against +0.33% measured, and 43% end at zero or worse. Proposed: drop the floor; book a small win at a fifth of its size; keep a change while its pooled z stays at 1 or more; z 1.5–2 is a watch list; one variant per idea, named before the run. Four older ideas clear z 2 and need a full check on today's champion: TE YAC over expected (+0.32%), TE return flag + games since (+0.17%), RB third-down share (+0.06%), and the TE interp offsets already adopted.
- **The hurt family for later weeks (`hurtlater-round`, head 1b290de; reviewed at high effort: NOT YET).** The builder found the family level on absolute error and better on squared error and calibration once priced on our own later-week number, and served every injury but ankle and knee. The review reproduced every number and then showed the test's level already knew the week's ruling through that week's expert rank (Out rows' rank fell 36 → 66; level 0.70 of the week before), which the Monday board does not. On a level without that knowledge the family for every injury fails on absolute error (z about −2.5) and the squared-error win is not significant; only the calibration result stands (Brier z +7.0). Tight ends lose either way (−6.9% to −10.3%). Not merged; the concussion-only rule stays.
  - [ ] Rebuild the hurt rows' level as the board has it on Monday or Tuesday (weekly expert scrape dated no later than the day after the game he left; statuses as Sleeper shows them), rerun the pre-named primary (family for every injury, later weeks), and test the family × one return-level constant on that level. Decide on the pooled result: every injury or stay; no per-group table with single-season legs (shuffled labels fail two or more of eight groups 55% of the time). Hold tight ends out until their loss is explained.
  - [ ] The same leak applies to any research that prices a player at origin week W with W's expert rank when the question is what we knew before W's report: check the delivery factor's hurt/returner cells and the return-curve tests for it.
  - [ ] Whether a later-weeks chance can be adopted on calibration alone is the owner's call (the stated exception covers this week's chance only).

### Adopted groups whose evidence has faded below z 1 (found 3 Dec 2026, rule in code)
The agreed rule keeps a change while its pooled z is 1 or more. Applied literally to groups adopted before the rule (several on the sound path or in a bundle), 11 would be removed today: QB matchup (z −1.31), WR matchup (−0.60), DEF new_qb_opponent (−0.20), WR expert_ros (−0.16), TE breakouts (−0.01), RB expert_preseason (0.02), RB qb_volume (0.10), RB breakouts (0.37), TE matchup (0.37), WR breakouts (0.88), RB matchup (0.94). As coded, a removal challenger is promoted only when it clears the adoption rule itself and the change no longer holds, so nothing is removed on this list alone.
- [ ] (Fable) Full check of each: remove one at a time on the current champion, rolling origin, and decide by the rule; sound-path adoptions keep their stated reason unless the evidence now says harmful (z under −1). Run with the small-win candidates.
- [ ] Schedule the re-check after 4 graded weeks and at season end (today `still_holds` runs only inside the weekly removal challengers). Enforce "one variant per idea, named before the run" in the research harness (a pre-registered name in the variant registry).

## 4. Future
- [ ] Multi-user: moved to §0 as the first item (owner, 30 Nov).

### A free agent's keeper upside when his team's QB may change (owner, 2 Dec 2026)
Owner: "caleb douglas dropped in waivers today. Get him and maybe keep for a 10th next year? Could be really good if they get a qb next season".
- **Today:** every listed free agent carries the roster's keeper row (`keepers.pickup`: round, value over that pick, pick held) and the bid counts what he adds to my best keepers. Douglas keeps at a 10th; on the 1 Dec cache his next-season points over replacement are 1.1 against 10.2 for a 10th-round pick, so about −9 and no keeper dollars.
- **Not taken into account:** a likely QB upgrade next season. The prospect model's QB context was tested and added nothing (`reports/research_prospects_2026_12.md`), and the off-season inputs sit at their mean until `keepers.set_prospect_offseason` runs.
- **Test:** an expected QB change (a starter on an expiring deal, a top-5 pick's team) as a dated off-season input for WR, rolling origin 2022–25 on keeper error. **Display meanwhile:** the row could say "off-season inputs not in yet" beside a keeper value in season.
- **Left by this job:** a free agent worth keeping who doesn't beat his drop this season isn't listed at all (targets need a rest-of-season gain); a traded-away round counts 0 in the bid rather than the cost of getting the pick back (`keepers.reacquire`); the page's keeper mark isn't on K/DEF rows by rule; a rostered player with no weeks at all (but no error) is on the chart at 0 without a note.
