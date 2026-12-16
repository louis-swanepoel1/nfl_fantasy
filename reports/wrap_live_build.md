# The Wrap during the week under way: build side (7 Dec 2026)

Phase 1 of the owner's Wrap redesign (`BACKLOG.md` §3, "The Wrap is about the week under way, and shows what hit"; structure B with A's per-stat pips and verdict colours). Build side only: `board.json` data. The page comes in a later job.

## The switch
- `build_board.wrap_week(schedule, now)` → `(week, under_way)`. From a week's first kickoff until 4 hours after its last game, the Wrap's week is that week (`under_way` True). Before the first kickoff it is `last_finished_week`, as before.
- `build_board.live_wrap_inputs` sets `inputs.wrap_live_week` when the board's week is under way, and fetches what the block needs (below).
- `model.build_board` calls `wrap_live.attach` after the matchup odds and ranges are set (so a locked player's published range is on his row). It sets:
  - **before the first kickoff:** `board.wrap` = the finished week's wrap, unchanged;
  - **from the first kickoff:** `board.wrap = {"season", "week": this week, "live": {...}, "prev": <the finished week's wrap>}`.
- The finished week's wrap is still built by `wrap.build` every build as before (experiments, challengers, scorecard, the challenger log), so nothing stops when the page stops showing it. `wrap.prev` keeps it reachable.
- Readers of the finished wrap use `wrap_live.finished(board["wrap"])` (either shape). `suggestions.py` does (`_finished_wrap`). **`index.html` still reads `b.wrap` directly** (`renderWrap`, and the accuracy table in How this works at `b.wrap.accuracy`). During a week under way the current page would show an empty wrap and no benchmark table, so the page job must land in the same PR or before this one is deployed.
- Every other league member's board gets its own `live` block: `league_boards.team_inputs` copies the inputs. The ledger's per-player suggestions and the pre-kickoff matchup odds cover the owner's roster only. Other teams' lineup calls therefore name no change for a locked player, and `win_prob_before` is null.

## Sources (point-in-time or nothing)
- **Points:** Sleeper's live matchup `players_points`, which is league scoring. For a player who has no matchup entry, his stat line is scored on the league's `scoring_settings` (`actuals.score`: Sleeper stat keys × settings, the reader for Sleeper lines; `model.total_points` reads nflverse rows).
- **Stat lines:** Sleeper weekly stats, `/stats/nfl/{season}/{week}`, refetched every build (`LIVE_LINES_AGE` 120 s; `build_board.live_lines`, standard library, cached in `.cache`). Earlier weeks come from `actuals.week_stats(final=True)`, now fetched once into `inputs.prior_lines` and shared with the keepers' season points. A fetch failure adds the warning "This week's stat lines unavailable … the Wrap shows points only", and the block still builds.
- **Pre-kickoff numbers:** the board row of a locked player. That row is the prediction ledger's entry when it was published before kickoff (`model.use_published`: `exp_pts`, `healthy_pts`, `mean_pts`, `p_play`, `range`), else the pre-kickoff recompute (`matrix.live_pregame`). The source is recorded in `pre.source`.
- **Our suggestion:** the ledger entry's `suggested` for a player whose game has kicked off. For a game to come, the board's current plan. A locked player with no ledger entry is unknown, and no call is claimed for him.
- **Expected volume:** `matrix.live` now adds `vol = {snap: snap4, tgt: exp_targets, car: om_xcar, td: om_td}` to each values entry. For a locked team that is the `pregame_values` entry (statuses before kickoff). Rates come from his own earlier games this season (Sleeper lines): catch rate (5+ targets), yards per target and per carry. QB, K and DEF stats are judged against his per-game average.
- **Pre-kickoff matchup odds:** the ledger's `decisions.matchup` when it was published before the week's first kickoff (owner's board only).

## Rules
- **State:** `final` from kickoff + 3h30 (`model.GAME_LENGTH`), `live` after kickoff, `to come` before, `bye` with no game. A game to come has `pts: null`.
- **Verdict** (final games only): above p90 `over`, below p10 `under`, else `hit` (both ends inclusive). `band` is `middle` inside p25–p75 and `edge` elsewhere in the range (A's colours). A player who played and was in doubt is judged on the range if he plays (`range.plays`).
- **Stats against expected** (`stats[]`; skill positions: snaps, targets, receptions, carries (a receiver only with some or 1+ expected), yards, TDs; QB: snaps, passes, pass yards, pass TDs, INTs, rush yards; K: tries, field goals, extra points; DEF: sacks, INTs, fumbles, points allowed). A stat has a `gap` (`up`/`down`) once the difference reaches the tolerance. The tolerances are `wrap.review`'s, extended: snaps 10 points; targets and receptions max(2, 30%); carries max(3, 30%); yards max(20, 30%); TDs 1; passes max(6, 20%); pass yards 40; rush yards 15. `impact` is the gap in fantasy points (league scoring and his own rates; snaps as a share of his expected share × his healthy number).
- **The stat that drove it** (`driver`): of the stats with a gap, the one with the largest `impact`. When he missed his number by 3+ points, it is one that moved his points the same way, if any. It is null when every stat was about as expected.
- **In-game injury:** he played, took under half his expected snap share (expected 30%+), and is listed now with any status but healthy. Then `hurt: true`, the driver is his snaps with `reason: "hurt"`, and the sentence ends "Not knowable before kickoff."
- **Per-stat hit counts** (`metrics`): my starters whose game is final and who played. A stat with no gap is a hit. `range_hits` counts verdicts over final starters.
- **Windows:** kickoffs on the same ET day within 45 minutes share a window (16:05 and 16:25 ET are one). `label` is SAST ("Sun 23:05"). `name` is Thursday night, Morning game, Early games, Late games, Sunday night, Monday night, Saturday, Friday or Christmas. Each window carries my starters' points, theirs, and the expectations. Expectations use the mean (mean if he plays × chance of playing; CLAUDE.md: sums use the mean). Mine come from the board rows (pre-kickoff); the opponent's come from `{**matrix_values, **pregame_values}`.
- **Lineup calls:** each of my starters our suggestion had on the bench is paired, by slot eligibility (same position first), with a benched player we suggested to start. `gain` = his points − ours. `ours` = `yours − net`.
- **Median:** rank by points now. The top half beats the median. `margin` is to the first team outside the top half (or, below it, to the last team inside it). `left` counts each team's starters whose game is not final.

## Shape (`board.wrap` during a week under way)
```
wrap = {season, week, prev: <finished wrap, unchanged shape>, live: {
  season, week, as_of,
  matchup: {me, them, opponent, opponent_roster_id, me_exp, them_exp,
            state: leading|trailing|level|won|lost|tied, my_left: [names], their_left: [names],
            win_prob_before, win_prob_now, beat_median_now},
  median: {rank, teams, above, points, cut_points, margin, my_left,
           table: [{roster_id, name, points, left}]},
  windows: [{key, label, name, kickoff_utc, state, me, them, me_exp, them_exp,
             cum_me, cum_them, cum_me_exp, cum_them_exp, net, mine: [ids], theirs: [ids]}],
  players: [{id, name, pos, team, started, slot, state, kickoff_utc, window, pts, played,
             pre: {exp_pts, healthy_pts, mean_pts, p_play, range, suggested, source},
             verdict: hit|under|over|null, band: middle|edge|null, hurt,
             driver: {k, label, gap, reason: stat|hurt, why} | null,
             stats: [{k, label, exp, act, fmt: pct|n0, gap: up|down|null, impact}]}],   # whole roster
  opponent_players: [{id, name, pos, team, state, window, kickoff_utc, pts, exp}],   # their starters
  metrics: [{k, label, hit, n, misses: [{id, name, gap}]}],
  range_hits: {hit, n, middle, over, under},
  swing: {id, name, side: mine|theirs, state, pts, exp, diff, reason} | null, swings: [top 5],
  lineup: {yours, ours, net, followed, known, starters,
           changes: [{slot, started, started_name, started_pts, instead_of, instead_of_name,
                      instead_of_pts, gain, state}]}}}
```

## Live check (real Week 13, Mon 7 Dec 2026, before Monday night)
I ran `gather` + `build_board` on live data with `FAST_BUILD=1` and the ledger branch as `LEDGER_DIR`. The owner's board only.
- **Cost:** the stat lines fetch took 0.6 s (1.8 MB from api.sleeper.app). Building the block took under 0.01 s. The earlier weeks' lines were already being read for the keepers and are now read once. No warnings. The live block is about 21 KB of JSON.
- **Result:** `board.wrap = {season, week: 13, live, prev: week 12's wrap}`.
  - **Matchup:** 102.1 v 63.7 against O-Bijan Kenobi, "leading". Pickens (MNF) is left. Pre-kickoff odds 32% (ledger decisions); now 100%.
  - **Median:** 6th of 12, 9.0 over the cut.
  - **Windows:** Sun 20:00 Early games 86.1 v 56.7 (expected 78.1 v 106.3); Sun 23:05 Late games 16.0 v 7.0; Tue 03:15 Monday night, to come.
  - **Verdicts:** 6 of 8 final starters in range (4 in the middle half); Odunze over (driver "2 TDs"); Daniels under.
  - **Drivers:** Etienne "124 yards" (17 carries v 7.7); Brown "4 carries"; Williams "3 passing TDs"; Okonkwo "12 yards"; Bucs "12 points allowed".
  - **Lineup:** yours 102.1, ours 92.8, net +9.3 (Etienne for Brown +3.1, McConkey for Douglas +6.2), as in the mockup.
- **Fixed after the check:** Daniels (9 snaps, 17%) first read "not hurt": a locked row keeps its pre-kickoff status (none), so the rule now reads Sleeper's status today (Out, ankle). With that he is `hurt`, with driver "9 snaps". A test covers it.
- **Pending:** the 15-minute team-news builds were not timed separately. They add the same 0.6 s fetch and no model work.

## Example (one player, trimmed)
```json
{"id": "11620", "name": "Rome Odunze", "pos": "WR", "team": "CHI", "started": true, "slot": "WR",
 "state": "final", "kickoff_utc": "2026-12-06T18:00:00Z", "window": "2026-12-06T18:00:00Z", "pts": 33.9, "played": true,
 "pre": {"exp_pts": 11.6, "healthy_pts": 11.6, "mean_pts": 13.5, "p_play": 1.0,
         "range": {"p10": 3.8, "p25": 7.2, "p50": 11.6, "p75": 18.1, "p90": 23.9}, "suggested": "start", "source": "ledger"},
 "verdict": "over", "band": null, "hurt": false,
 "driver": {"k": "td", "label": "2 TDs", "gap": "up", "reason": "stat", "why": "2 TDs against the 0.3 we expected."},
 "stats": [{"k": "snap", "label": "Snaps", "exp": 0.912, "act": 0.719, "fmt": "pct", "gap": "down", "impact": -2.5},
           {"k": "tgt", "label": "Targets", "exp": 6.0, "act": 7.0, "fmt": "n0", "gap": null, "impact": 1.7},
           {"k": "td", "label": "TDs", "exp": 0.3, "act": 2.0, "fmt": "n0", "gap": "up", "impact": 10.2}]}
```

## Tests (`tests/test_wrap_live.py`, in the deploy gate's list)
- Switch: before the first kickoff it is the last finished week; at and after the first kickoff it is this week; after the last game + 4 h the week is no longer under way. `compose` keeps `prev`. The suggestions read the finished wrap in both shapes. `attach` does nothing before the first kickoff. End to end, `build_board` on the fixtures nests the live week.
- Verdict boundaries (p10 and p90 inclusive), `band`, and the `plays` range for a player who was in doubt.
- Driver: the largest points gap (a snaps gap loses to 2 TDs), the same-direction rule on a 3+ miss, none when nothing is clear, and the in-game injury (needs a listing and an expected share of 30%+).
- Per-stat counts: played final starters only (bench, to come excluded); `range_hits`.
- Locked numbers: the ledger's suggestion over the board's current one; my expectation from the board row's pre-kickoff mean, never the values' later mean; the published range judges the verdict.
- Soft failure: a stat-line fetch failure leaves a warning, and the block builds on points only; a broken block keeps the finished wrap and warns; nothing is fetched before kickoff.
- Breaks that fail a test (mutation run): switch on the last kickoff, `>=` at the ceiling or `<=` at the floor, no direction rule, driver by raw gap, hurt without a listing, bench counted, the board's suggestion for a locked player, window expectation dropped, no try around the fetch, switch ignoring the clock.

## Review follow-ups (8 Dec 2026)
Applies the independent review's design points (`reports/wrap_live_review.md`). Culture rule: only the few stats that changed the result; never a number twice.

**What `board.wrap` holds at each clock** (`wrap_live.attach`, `frozen_week`, `review_ready`)
- Before the week's first kickoff: the finished week's wrap, old shape.
- Mid-week, live: `{season, week: N, live, prev: week N-1's wrap}`. Each build also keeps the block in `.cache/wrap_live_{season}_{week}_{roster}.json` (one per team).
- After the last game + 4 h (the board is on N+1, no week under way), review not ready: `{week: N, live: <cached block> + frozen: true, prev: what prev was (week N-1's wrap)}`. No block cached: the finished wrap stands, old shape.
- After the review is ready (it is week N's, has its result, and at least `REVIEW_MIN_SHARE` 50% of my starters have a player review, since the box score lags a day): same, with `prev` = week N's review. Last week's wrap is gone.
- From week N+1's first kickoff: `{week: N+1, live, prev: week N's review}`; the frozen block is no longer read.
- The frozen block is read from the cache (cheap on the fast path), not rebuilt. It is the last live build before the roll; a build gap near the end could leave it with a game not final (`live.over` says whether everything was).

**Build side** (`scripts/wrap_live.py`; `build_board.py` and `wrap_week` untouched: `frozen_week` is its own pure function)
- Starter who didn't play: no verdict or band, not in `range_hits`. Without any stat lines (fetch failed) `played` is null (unknown), so the range check still runs and the page doesn't say "Didn't play".
- What hit publishes a stat only with `WHAT_HIT_MIN_N` = 3 players, or when one miss drove it: his driver is that stat and its `impact` is `DRIVE_IMPACT` = 6 points or more. A player hurt in his game (`hurt`) is counted once, under the range check, not in any stat.
- `metrics[].miss_n` is the full count of misses (misses are already complete); misses carry `impact`.

**Page** (`index.html`, Wrap code only)
- One mark per player: the driver's stat (the second chip is gone); the sentence carries only the numbers ("2 against the 0.3 we expected."). What hit's Off lists names only for players whose driver isn't that stat (chosen over dropping names, which would leave "0 of 2" unexplained). The range check keeps its names.
- "Scores as of" dropped when it equals the header's Updated to the minute, and when the week is over. "As expected:" names replaced by a count: "N more starters in line with our number".
- DEF points allowed: chip reads "Fewer/More points allowed"; the Off list says fewer/more; the legend adds "fewer points allowed is good".
- "Off: a, b, c, d and N more".
- Frozen block: "Week 13: won", the score once, "Before kickoff we gave you 39%." (no "now"), no "to play", eyebrow "final"; the fold reads "Week N review" when the review is that week's, else "Week M wrap".

**Left alone, as asked:** the Suggestions strip above the Wrap still reads the finished wrap, so in a live week it still shows last week's lines (`suggestions.py`, another agent). `wrap_live.state` keeps its own 3h30 clock (the shared `gameclock.py` is on another branch); a new roll clock is not added: the roll uses the existing 4 h of `pick_week`/`wrap_week`.

**Tests:** `tests/test_wrap_live.py` (43): Roll (each clock), WhatHit, didn't play; `tests/test_page.py`: frozen result, review pending, repeats cut, live. Breaks that failed a test, then restored: no verdict guard for DNP, min n 3 to 1, hurt counted in stats, driving-miss rule dropped, roll clock 4 h to 0, frozen branch off, review always used, review share 0, frozen flag missing, "and N more" dropped, Off total, Off driver filter, "Scores as of" always, review label, result headline, points-allowed wording.

## After the final whistle (16 Dec 2026)
Owner: "wrap update needs to happen after the last game ended. It can't still say data as of before last game ended."
- **Build:** `scripts/ci_gate.py` `decide_final`: once a week's last game is final (its last kickoff from the schedule + `gameclock.GAME_LENGTH`), the first gated cron within `FINAL_WINDOW` (3 h) builds on the fast path, unless a counted build already started after the final. Crons (`# final whistle` in `board.yml`): Tue 05:23–06:38 UTC, EDT copy Tue 04:23–04:53 (Sep–Nov), Mon 05:38 and 06:08 (a Sunday-night last game); Sep–Jan. About one ~8-minute build and ~7 one-minute gate stops a week, ~15 minutes (~18 Sep–Nov).
- **Block:** the kept block now stores its inputs (`frozen_inputs`: board rows, opponent values, earlier lines, slots, scoring, names, starters' teams). `refresh_frozen` rebuilds it from the week's Sleeper matchups and stat lines once the week is final and the block's `as_of` is earlier, and keeps it again; the published block carries `final_in`. A failed fetch warns (owner's board) and keeps the old block.
- **Page:** a kept block with `final_in` false (older boards: `over` false) reads "Week N is over" and "Final scores aren't in yet; they land after the next build." (was "Scores as of <time>, before the last game ended."), no result named.

- **Review fixes (16 Dec 2026):** the refresh keeps the live block's pairs (`frozen_inputs.matchup_ids`, bracket-applied in playoff weeks), never Sleeper's raw placeholder pairs, so a bye gets no opponent after the final (`playoff_audit.md` #2). A block kept without inputs (written before this change) publishes `final_next: false` and reads only "Final scores aren't in yet." (no build can bring them). Tests: `test_refresh_keeps_the_live_blocks_pairs_not_sleepers_placeholders`, `test_a_block_kept_without_inputs_promises_no_next_build`, page `test_wrap_frozen_read_before_the_last_games_final`.
