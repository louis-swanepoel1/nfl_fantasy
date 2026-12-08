# Week timing audit (8 Dec 2026)

**Trigger (owner, 8 Dec 2026):** "You are mentioning burrow, but his game as my opponent has passed. The timing
during the week deciding what gets shown needs a review over the entire site."

**Scope:** an audit only. No behaviour was changed. The tools are in `scripts/dev/timing_audit/`:
- `render_views.mjs` draws `index.html` with a board at a frozen page clock in Playwright Chromium (iPhone 13), opens every fold, and saves each view's text.
- `scan.py` gives every name on the board a kickoff and lists the lines that speak of a played player in this-week terms. Names come from my roster, the opponent's starters, waiver rows, K/DEF rows and their DEF card's QB, and the trade engine's league list. A name's kickoff is his own, or else his NFL team's.
- `fixture_after_last_game.py` builds moment 4 from a saved board.
- `run_moments.sh` runs all of the above.

The scanner's hits were reviewed by hand. Name collisions (Williams, Smith) and future-week lines are false positives and were dropped.

## Summary

| Severity | Count | Defects |
|---|---|---|
| Wrong advice | 2 | D4, D8 |
| Stale wording or a misleading number | 7 | D1 (Burrow), D2, D3, D5, D6, D7, D9 |
| Cosmetic or root cause | 2 | D10, D11 |

There is also one integration note (N1, the in-flight Wrap live branch), which is not counted.

Top five by harm:
1. **D2:** a stale board shows "Live" with the projection as the score.
2. **D1:** the Burrow case. A K/DEF "Rest of season" row shows this week's opponent and his QB after the game.
3. **D4:** the keeper-stash suggestion disappears once the drop's game kicks off.
4. **D3:** the matchup hero and the matchup suggestion keep forecast wording, and pre-game odds on a stale board.
5. **D8:** "Held this week … wait a game to see" outlives the game it waits for.

What is already right:
- My own players on This week: rows, close calls, late swap, auto-subs, risks, the QB-change card and suggestions (`playedP`, `suggestions.played`).
- Waiver adds and plan steps (`koGone`, `waiver_item` deadlines).
- The K/DEF "Stream this week" table.
- Trades (`lk`: a player who plays before a trade clears).
- League odds once games are under way (`league_sim.live_dist`).

## Moments replayed

The boards come from builds of the current code (scratch copies), all from Week 13 of 2026. Week 13's first kickoff was TNF (LAR @ KC, 4 Dec 01:15 UTC). None of my matchup's players played in it.

| # | Moment | Board (generated_at UTC) | How |
|---|---|---|---|
| 1 | Before my matchup's first kickoff (TNF teams played) | Sat 6 Dec 09:14 | saved build, page clock = build |
| 1s | The same board read Sunday night (as other teams' boards are: rebuilt at 04:10 only) | Sat 09:14 | page clock Mon 7 Dec 02:00 |
| 2 | Mid-slate: early games live, late games under way | Sun 6 Dec 21:19 | saved build |
| 3 | The opponent's starters have all played (Burrow, CIN, final); mine still has Pickens (MNF) | Mon 7 Dec 23:38 | saved live build |
| 4 | After the week's last game, before the roll (the 04:10 Tue build is still Week 13: `pick_week` rolls 4 h after MNF's kickoff) | fixture from the Mon board | `fixture_after_last_game.py`: played flags and a 0.0 stand-in score set, `generated_at` moved to Tue 04:50, suggestions re-run; other sections as built Monday |
| 5 | After the roll | Mon board read Wed 9 Dec 12:00 | page clock only |

For moment 5, a fresh Week 14 build couldn't be replayed offline: freezing the clock after the cache's time makes every cached file stale, and `boards.py` blocks the network. That moment is covered by code reading: everything week-keyed resets with `board.week`. A fresh Week 4/5 build was not attempted (no live build was used).

## Inventory: view → line → code → clock → verdict at each moment

Moment key: ✓ right · ✗ wrong · – not shown.

| View | Line or field | Code | Clock it reads | 1 | 1s | 2 | 3 | 4 | 5 | Severity |
|---|---|---|---|---|---|---|---|---|---|---|
| This week | Matchup hero "This week vs X · 30% · 109.7–128.9 · Underdog" | `index.html matchupHero`; `board.matchup` (`sim.py` via `model`) | build only | ✓ | ✗ pre-game odds after the games | ✓ | ~ "Favoured" at 100% | ~ | ✗ | stale (D3) |
| This week | Suggestion "Favoured vs X: 100% to win — 116.6 vs 63.7 projected" | `suggestions.week_matchup` | none | ✓ | ✗ | ~ | ✗ "projected" for a final score | ✗ | ✗ | stale (D3) |
| This week | Lineup row: chip, big number, close call, injury chip | `index.html playedP`, `rowPts`, `projCell`; `model` sets `locked`/`game_state` (`GAME_LENGTH` 3h30) | build `locked`/`game_state`; page kickoff (played only, never final) | ✓ | ✗ "Live 17.5" = projection | ✓ | ✓ | ✓ | ✗ Pickens "Live 13.0" on Wed | stale (D2) |
| This week | Played row's detail: QB matchup "Defenders out … 85% miss the next", DEF "Line starters out" | `index.html playerDetail` → `qbMatchup`, `defCard` (not gated by `done`) | none | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | cosmetic (D10) |
| This week | Late swap and auto-sub card; QB-changes card | `suggestions.week_late_swap`; `index.html` lines 1222, 1245 | build `played` + page kickoff | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – |
| This week | Week suggestions: start/sit, auto-sub, close call, "Check news" | `suggestions.week_lineup/close_calls/risks` (`played`, `_gone`); page `renderSuggestions` (players) | build + page | ✓ | ✓ hidden | ✓ | ✓ | ✓ | ✓ | – |
| Waivers | Best adds row: "This week" tile, "Free now", decision | `index.html addsCard` (`koGone`, `addGone`) | page kickoff | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – |
| Waivers | Your moves (plan steps, "Add now") | `index.html planCard`; `waivers.helps_this_week`; `suggestions.waiver_item` | build + page | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – |
| Waivers | K/DEF "Stream this week" table | `index.html kd()` (filtered by `koGone`, row and slot) | page | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – |
| Waivers | **K/DEF "Rest of season" rows: "vs CIN", "2.1 sacks · 0.6 INT vs Joe Burrow"** | `waivers.py` K/DEF section (`"opp"` = this week's game; `def_components.board_cards(…, wk, …)`) → `index.html kd()` `row(c,"ros")` and `comp(c)`, unfiltered | none | ✗ Chiefs "vs LAR · vs Stafford" (TNF) | ✗ | ✗ | ✗ Browns vs Burrow | ✗ | ✗ | stale (D1) |
| Waivers | K/DEF "Yours: Buccaneers · Wk 8.8" | `index.html kd()` `k.mine.this_week` | none | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | stale (D6) |
| Waivers | Drop candidates "Caleb Douglas · 0.1/wk from W14 · 9.1 this wk" | `waivers.py` drops (`this_week` = `exp_pts`); `index.html` drops fold | none | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | stale (D5) |
| Waivers | Players to gamble on: "2.5 This week" tile (Noah Fant, TEN, final) | `spikes.py` `this_week`; `index.html spikeRow` (its Claimable tile uses `koGone`, its This week tile doesn't) | none | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | stale (D7) |
| Waivers | **Held this week: "NO starts a new QB (S.Rattler) this week: wait a game to see"** | `waivers.py` `held` (new QB with 0 starts) | none | ✓ | ✗ | ✗ | ✗ | ✗ | ✓ resets (if nflverse has published) | wrong advice (D8) |
| Waivers | Suggestion "Stash Maye as a keeper; drop Douglas" | `suggestions.waivers_stash` (players, no `kickoff_utc`) → `index.html renderSuggestions fresh()` hides it when any named player has kicked off | page kickoff of the *drop* | ✓ | ✗ hidden | ✗ hidden from 21:05 | ✗ hidden | ✗ hidden | ✓ | wrong advice (D4) |
| Waivers | "Next waiver run", claim timing | `suggestions.waivers_timing`; `waivers.timing` | build | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – |
| Coming weeks | Week 13 column and "Week 13 · No spare at TE" | `coming.py` (from `now` = current week, no clock) | none | ✓ | ✗ | ~ | ✗ slot locked | ✗ | ✗ | stale (D9) |
| Coming weeks | Future lineups (Week 14+), "update once Week 13's games are in" | `future.py`, `later_weeks.py` | week roll | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – |
| League | Path, "1 win point in hand this week", per-week odds | `league_sim.win_path`, `live_dist` (`played_teams`); `suggestions.league_odds` ("as good as won" at ≥ 98%) | build | ✓ | ~ stale odds | ✓ | ✓ | ✓ | ✓ | – |
| Trades | Analyser and offers: "plays before the trade could clear" | `trades.py` `locked` (kickoff ≤ clears), `trade_tools.engine` `lk`; `index.html` 2878 | build (forward-looking) | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – |
| Keepers | Verdicts | `keepers.py` | none needed | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – |
| Wrap | "Week N so far" (my played starters) | `index.html weekSoFar` (`locked` + `actual_pts`) | build | ✓ | – | ✓ | ✓ | ✓ | ✓ | – |
| Wrap | Last week's wrap | `wrap.py`; `build_board.last_finished_week` (4 h after the last kickoff) | build | ✓ | ✓ | ✓ | ✓ | ✓ (still Week 12 until 05:15) | ✓ | – |
| Header | "Updated …", 8 h warning (owner only), 30 h for other teams | `index.html render` | page | ✓ | ✗ 18 h old other-team board, no notice | ✓ | ✓ | ✓ | ✓ warns | (part of D2) |

Clocks in the code today:
- **"Kicked off":** five separate implementations.
  - `model` (`locked_teams`, `p.locked`)
  - `suggestions.played` (`generated_at`)
  - `waivers.kicked_off` and `helps_this_week`
  - `trades` `locked` (kickoff ≤ trade clears)
  - `index.html playedP` and `koGone` (page clock)
- **"Final" (game over):**
  - 3 h 30: `model.GAME_LENGTH`, `sim.GAME_HOURS`
  - 4 h: `waivers.GAME_LENGTH`, `build_board.pick_week`, `last_finished_week`, `grade_ledger.FINAL_AFTER`, `ci_gate.RECENT`
  - Never: the page moves "Live" to "Final" only through a rebuild.
- **Week over and roll:** 4 h after the last kickoff (`build_board`).

## Confirmed defects

**D1 — the Burrow case: a K/DEF "Rest of season" row names this week's opponent and his QB after that game** (stale wording; the owner's report).
- **Where it shows:** Waivers › Defense › Rest of season, on the Monday 23:38 board (moment 3). The text shown:
  > Browns · vs CIN · waivers · 2.1 sacks · 0.6 INT vs Joe Burrow · 8.7 · 8.6 · $0
- **Why it's wrong:**
  - CLE–CIN kicked off Sunday 18:00 UTC and is final.
  - The row's switch counts only from Week 14 (`ros_from_week` 14, `this_week` null, availability "his game this week has kicked off").
  - So the words describe a played Week 13 game next to Week 14+ numbers.
  - Joe Burrow is also my opponent's QB (O-Bijan Kenobi, `wrap.live.opponent_players[0]`, final 5.24). That is why he reads as "my opponent's player whose game has passed".
- **Path:**
  1. `waivers.py`, the K/DEF section, builds each candidate with `"opp"` from this week's game.
  2. It attaches `def_components.board_cards(inp.matrix, inp.season, wk, …)` (the card is week `wk`'s, so `opp_qb` is the expected Week 13 starter, `def_components.py:811`) to `stream + pivot`.
  3. In `index.html` `renderWaivers` → `kd()`, `row(c, "ros")` prints `"vs " + c.opp`, and `comp(c)` prints `" vs " + c.def_card.opp_qb.name`, for every `k.pivot` row with no kickoff check.
  4. The "Stream this week" table above it is filtered by `koGone`; the "Rest of season" table isn't.
- **Same class:**
  - From Saturday, the TNF teams: "Chiefs vs LAR · 1.7 sacks · 0.7 INT vs Matthew Stafford" and "Rams vs KC · vs Patrick Mahomes".
  - Kicker rest-of-season rows: "Dominic Zvada vs SF".

**D2 — a stale board shows "Live" and the projection as the score** (stale wording, misleading number).
- **Where it shows:** the Saturday 09:14 board read Sunday night (moment 1s).
  - Every played starter shows "Live" and his pre-game projection as the big number: "QB Jayden Daniels @TEN Live 17.5", "Starters 94.3 pts".
  - The Monday board read on Wednesday (moment 5) shows "WR George Pickens @SEA Live 13.0", days after MNF.
- **Path:**
  - In `index.html`, `playedP` treats a kickoff since the build as played, but there is no game-over clock: the chip is "Live" unless the build said "final".
  - `rowPts`/`projCell` fall back to `exp_pts` when there is no `actual_pts`.
- **Who sees it:**
  - Every other team's board on every game day: they are rebuilt only at 04:10 (and Wednesday 16:10), and the 30-hour notice doesn't fire inside the same day.
  - The owner's board when crons are skipped.

**D3 — the matchup is shown as a forecast after it's decided or played** (stale wording).
- **On fresh builds** (moments 3 and 4), the suggestion is "Favoured vs O-Bijan Kenobi: 100% to win — 116.6 vs 63.7 projected" (`suggestions.week_matchup`), and the hero says "Favoured".
- **On a stale board** (moment 1s): "This week vs O-Bijan Kenobi · 30% · 109.7–128.9 · Underdog", with every early game final.
- `league_odds` already says "as good as won" at ≥ 98%; the matchup line doesn't.
- `matchupHero` reads no clock.

**D4 — a keeper stash disappears once its drop has kicked off** (wrong advice: a valid move goes missing).
- **Where it shows:** the Monday board.
  - The build's waiver suggestions include "Stash Maye as a keeper; drop Douglas — 4th-round keeper: 28% worth it, adds 13.9 keeper pts for 2027".
  - The page shows only the two claims.
- **Path:**
  - `suggestions.waivers_stash` sends `players` and no `kickoff_utc`.
  - `renderSuggestions` `fresh()` drops any item without `kickoff_utc` in which any named player has played.
  - Douglas kicked off Sunday 21:05, so the move is hidden from then until the roll, the window when Week 14 claims are made.
- The `players` heuristic was written for This week items; it applies to every view.

**D5 — a drop candidate shows "this wk" after his game** (stale wording).
- **Where it shows:** moments 2–5, e.g. "Caleb Douglas WR · 0.1/wk from W14 · 9.1 this wk" (he scored 11.0).
- **Path:** `waivers.py` drop list (`"this_week": p["exp_pts"]`) → `index.html` "Drop candidates" fold.

**D6 — K/DEF "Yours: … · Wk 8.8" after my K/DEF has played** (stale wording).
- **Where it shows:** moments 2–5, "Yours: Buccaneers · Wk 8.8 · ROS 8.3 · Playoffs 8.1" (scored 12.0).
- **Path:** `index.html kd()` `k.mine.this_week`; `waivers.py` sets `mine.locked` but the page doesn't read it.

**D7 — Players to gamble on: "This week" tile for a free agent whose game is over** (stale wording).
- **Where it shows:** moment 3, Noah Fant (TEN, final): "2.5 This week".
- **Path:** `spikes.py` `this_week`; `index.html spikeRow`.

**D8 — "Held this week" outlives the game it waits for** (wrong advice).
- **Where it shows:** moments 2–4. "Travis Etienne Jr. RB — NO starts a new QB (S.Rattler) this week: wait a game to see", after NO's game is final.
- **Path:** `waivers.py` `held` (new QB, 0 starts, from `qb_context`) has no clock.
- **Why it's wrong:** after the game, the hold has had its game. It still takes Etienne off the drop list (`held_ids`) through Monday and Tuesday, while Week 14 claims are being chosen.

**D9 — Coming weeks counts the current week after its lineup is locked** (stale wording).
- **Where it shows:** moment 3, "Week 13 · No spare at TE" and the W13 column of the have/need grid, with every TE slot game final.
- **Path:** `coming.py` starts at the current week whatever the clock.

**D10 — a played row's detail keeps pre-game context** (cosmetic).
- **Where it shows:** moment 3, Daniels (final −0.6): "Defenders out: Cordale Flott CB … (85% of such players miss the next)". Buccaneers (final 12.0): "Line starters out: Logan Taylor · Out".
- **Path:** `index.html playerDetail` gates the flags and injury text on `done`, but not `qbMatchup`/`defCard`.

**D11 — several clocks** (root cause; cosmetic on its own).
- "Final" is 3 h 30 in `model`/`sim` and 4 h in `waivers`, `build_board`, `grade_ledger` and `ci_gate`. The page never applies it.
- "Kicked off" has five implementations (listed above).
- The page has no kickoff for most names on the board: free agents outside the waiver rows, the opponent's starters, a DEF card's QB, and other teams' players.

**N1 — integration note** (not counted).
- The Monday board carries `wrap: {live, prev}` (branch `claude/wrap-live`; its page is in the `wraplive` worktree, commit 66aec54, not pushed).
- Main's `index.html` reads `wrap.lineup` directly. With that build and main's page, the Wrap shows an empty "Week 13 wrap – · Final · – left on the bench" hero and loses Week 12's wrap.
- The wrap-live page handles it, and its opponent lines are correct by window state. **Merge the two together.**

## Proposed design (short)

1. **One clock helper, `scripts/gameclock.py`** (standard library):
   - `GAME_LENGTH` (one value; 4 h to match the roll and the grader)
   - `state(kickoff, now)` → `"upcoming" | "live" | "final"`
   - `kicked_off(kickoff, now)`
   - `week_over(kickoffs, now)`
   - `roll_week(schedule, now)` (today's `pick_week`)
   - `last_finished_week`

   Every module above imports it; no module keeps its own constant.
2. **The board carries the clock.**
   - `board.clock = {built, game_length_h, first_kickoff, last_kickoff, week_over_at, roll_at}`.
   - `board.kickoffs = {TEAM: kickoff_utc}` for all 32 teams this week (null on bye).
   - Every row that names a player for this week already has `team`, so the page can price any name: mine, the opponent's, a free agent's, a DEF card's QB.
3. **The page mirrors the helper:** `gameState(kickoff)` uses `board.clock.game_length_h` and `Date.now()`. `playedP`, `koGone` and the "Live"/"Final" chip all use it. A kickoff since the build with no score shows "–" and "score at the next update", never the projection.
4. **Rule per kind of line:**
   - **My player:** after kickoff, his score only (today's rule). In Waivers, "Yours: Wk", the drop's "this wk" and holds end at his kickoff (a hold ends at his game's final).
   - **Opponent's player:** named only in the matchup and Wrap live, with his score after kickoff; never in advice.
   - **Free agent:** this-week words and numbers ("This week", "vs OPP", the DEF card's QB, stream, "Free now") only while his game is to come. Afterwards, rest of season from next week, with **next week's** opponent and card (or none).
   - **Other teams' players** (trades, keepers, league): no this-week words; trades keep `lk`.
   - **The matchup itself** (hero, suggestion, Coming's current week), by `board.clock`:
     - before the first kickoff: projected;
     - under way: "X–Y, N to play";
     - all my matchup's players done or ≥ 98%: "as good as won/lost";
     - after `week_over_at`: the result.

     Coming weeks starts at next week once my lineup's games are all kicked off.
5. **Suggestions expire explicitly.** Every item carries `expires_utc` (null: never), set by the build from the one helper. The page drops an item, or swaps in its `after_kickoff` text, by that field alone, never by guessing from `players`.
6. **Smoke test** (one defect class per check):
   - A timing fixture board in which my starter, my bench player, an opponent starter, a waiver target, a spike, a drop candidate and a K/DEF pivot with a DEF card have all kicked off. It is rendered with the page clock after them, and after `week_over_at`.
   - The test fails if any of their names shares a line with advice words, using the regex in `scan.py`: start/sit, bench, watch, questionable, in doubt, check news, auto-sub, swap, stream, this week or this wk, "Wk n", "vs OPP" for this week, "sacks … vs", free now, add now.
   - It also fails when:
     - a row says "Live" past `game_length_h`;
     - a played row shows a number without `actual_pts`;
     - the matchup hero says "Favoured"/"Underdog" after `week_over_at`;
     - a non-week suggestion disappears only because a named player kicked off.
   - A Python twin runs `suggestions.suggestions` on the same fixture at each moment.

## Fix as small jobs (no two share a file)

| Job | Files | What | Page? |
|---|---|---|---|
| J1 clock | new `scripts/gameclock.py`, new `tests/test_gameclock.py`; `scripts/build_board.py` (`board.clock`, `board.kickoffs`, `pick_week` → helper) | the helper and the board fields; the board.yml gate list | no |
| J2 model and sim | `scripts/model.py`, `scripts/sim.py`, `scripts/league_sim.py` | import `GAME_LENGTH`/`state` from J1; no behaviour change beyond the 3 h 30 → 4 h "final" | no |
| J3 waivers | `scripts/waivers.py` | D1 build side (pivot rows: `opp`/`def_card` for the first week the switch counts; `this_week_opp` kept only while to come), D5/D6 (`this_week` null after kickoff), D8 (`held` ends at his game's final), `GAME_LENGTH` → helper | no |
| J4 spikes and DEF cards | `scripts/spikes.py`, `scripts/def_components.py` | D7 (`this_week` null after kickoff); `board_cards` takes the week to describe | no |
| J5 suggestions | `scripts/suggestions.py` | D3 (`week_matchup` by state), D4 (`expires_utc` on every item; `keeper_stash` never expires on kickoff), `played` → helper | no |
| J6 coming | `scripts/coming.py` | D9 (start at next week once my lineup's games are all kicked off) | no |
| J7 grader and gate | `scripts/grade_ledger.py`, `scripts/ci_gate.py` | constants → helper | no |
| J8 page | `index.html` | `gameState`; D1 page side (no "vs OPP"/QB card on a kicked-off row), D2, D3 hero, D4 (`expires_utc`), D5/D6/D7 tiles, D10 detail gating. **Touches index.html: run after the in-flight page work (wrap-live, draft board) merges** | **yes** |
| J9 tests | `tests/smoke.mjs`, `tests/test_page.py`, new `tests/test_week_timing.py`, fixture under `tests/` | the timing fixture and the checks above (port `scan.py`); deliberately breaking any rule must fail | page tests only |

Order:
1. J1 first.
2. Then J2–J7 in parallel (separate files).
3. Then J8.
4. Then J9 (J9 may start from the fixture while J8 runs, but must not edit `index.html`).
5. One independent reviewer per job.

## Reproduce

```
scripts/dev/timing_audit/run_moments.sh BOARDS_DIR OUT_DIR
```

`BOARDS_DIR` holds `sat_0914.json`, `sun_2119.json` and `mon_2338.json`: the saved Week 13 builds. They are not committed; they are copies of scratch builds of the current code. Each moment writes `OUT_DIR/<moment>.json` (each view's text) and `<moment>.scan.txt` (the lines that name a played player, before the hand review).

## J1 built (8 Dec 2026)

**`scripts/gameclock.py`** (standard library; every function takes `now`, kickoffs are UTC datetimes):
- `GAME_LENGTH = timedelta(hours=4)`; `UPCOMING, LIVE, FINAL`.
- `state(kickoff, now)` → `"upcoming" | "live" | "final"`, `None` with no game. Live from kickoff (inclusive) to kickoff + 4 h (exclusive).
- `kicked_off(kickoff, now)`, `game_over(kickoff, now)`: `False` with no game.
- `week_games(schedule, season, week)`, `team_kickoffs(schedule, season, week)` → `{team: kickoff}`, bye teams absent.
- `team_kicked_off(kickoffs, team, now)`: a bye team or no team is `False`.
- `last_kickoff(kickoffs)`, `week_over(kickoffs, now)` (no games: `False`).
- `roll_week(schedule, now)`: the earliest week with a game not final; after the season, its last week (one season's schedule).
- `last_finished_week(schedule, now)`: the latest week whose games are all final.
- `board_clock(schedule, season, week, now)` → `board.clock`.

**`board.clock`** (every team's board, built through `build_board.board_with_clock`):
```
{"built": "2026-12-06T19:00:00Z", "week": 13, "game_length_h": 4.0,
 "kickoffs": {"CIN": "2026-12-06T18:00:00Z", "CLE": "2026-12-06T18:00:00Z", ...},   # bye teams absent
 "last_kickoff": "2026-12-08T01:15:00Z"}
```
`built` equals `generated_at` (the build's `now`; a replay's is an hour before the first kickoff). Team codes go through `public_board` like the rest of the board (LA → LAR).

**`build_board.py`:** `pick_week` and `last_finished_week` are thin wrappers on `gameclock` (kept by name: `challengers.py` and `dev/train_weekly.py` import them). Same 4 h as before; the only difference is the exact instant kickoff + 4 h, now "final" in `last_finished_week` (was `<`). No other change: every other number and line on the board is as before.

**Game length: 4 h.** Measured on nflverse play-by-play (time of the last play against the schedule's kickoff, 2024–25, 570 games with playoffs): median 3 h 05, 90th percentile 3 h 22, 99th 3 h 47, overtime median 3 h 29. At 3 h 30, 26 games (4.6%) were still being played; at 4 h, 2 (0.4%: a weather-delayed game and a long opener). 3 h 30 calls about one game in twenty "final" while it is on; 4 h almost never does, and matches the week roll, the Wrap and the ledger grader.

**Call sites still on their own copies** (for the later jobs):

| File | Today | Used for | Job |
|---|---|---|---|
| `scripts/model.py:2216` `GAME_LENGTH` | 3 h 30 | `game_state` live/final (1883), finals and live games (1976, 2001, 2004) | J2 |
| `scripts/sim.py:66` `GAME_HOURS` | 3.5 | **the unplayed share of a live game** (109: 1 − elapsed / 3.5): a progress fraction, not a "final" test. At 4 h the share left after 3 h goes 0.14 → 0.25 against a median game of 3 h 05. J2 should decide it separately (e.g. keep a typical length for progress), not just swap the constant | J2 |
| `scripts/waivers.py:1552` `GAME_LENGTH` | 4 h | first run after my K/DEF's game (1558–1569), `game_over_utc` (2686) | J3 |
| `scripts/grade_ledger.py:45` `FINAL_AFTER` | 4 h | a game is graded once final | J7 |
| `scripts/ci_gate.py:38` `RECENT` | 4 h | **lookback for recent workflow runs**, not a game length: leave it | J7 (no change) |
| `scripts/backtest.py:75` | 4 h | `finished_weeks` | not assigned |
| `scripts/matrix.py:1299` | 4 × 3600 s | last week to build in the `build` command | not assigned |
| `scripts/dev/train_weekly.py:666` | 4 × 3600 s | the season of the next game (then `pick_week`) | not assigned |
| `index.html` | none | the page has no game-over clock (D2) | J8 |

`league_sim.py`, `suggestions.py`, `coming.py` and `wrap*.py` have no game-length constant.

**Tests:** `tests/test_gameclock.py` (12 tests, in `OFFLINE_TESTS`): states at kickoff − 1 s, kickoff, 3 h 30, 4 h − 1 s and 4 h; no game; a bye team; the last game and `week_over`; the week roll at MNF + 4 h; `roll_week` against the old 4-hour rule every 17 minutes over a week; `build_board` wrappers; `board.clock` shape; `board.clock` on a fixture build through `public_board` (kickoffs equal the schedule's, bye teams absent). Breaks checked, then restored: `<` → `<=` at the end of live (4 failures), 3 h 30 (5), `<` → `<=` at kickoff (1), kicked off `>=` → `>` (2), roll on kicked off instead of final (2), a team dropped from the kickoffs (2), `board.clock` not written (1).

## J5 built (8 Dec 2026)

`scripts/suggestions.py` only (plus `tests/test_suggestions.py`). The clock is `gameclock` (`GC.week_over`, `GC.kicked_off`, `GC.last_kickoff`, `GC.GAME_LENGTH`). `suggestions(board, now=None)`: `now` defaults to `board.clock.built`, else `generated_at`; the wall clock is never read.

**Keys added or changed** (nothing removed; `players` unchanged on every item):
- `expires_utc` on **every** item, in every tab (null: no expiry this week). Set after the rules run (`suggestions.expiry`):
  - `lineup`, `late_swap`, `close_call`, `risk`: the earliest kickoff among the players it names, e.g. `"2026-11-29T18:00:00Z"`.
  - waiver items with a `kickoff_utc` (claim, K/DEF stream): that kickoff (copy of `kickoff_utc`).
  - `timing` ("Next waiver run"): `waivers.timing.next_run_utc`. `deadline`: `trades.accept_by_utc`, else `deadline_utc`.
  - `matchup`: the week's last kickoff + 4 h, from `board.clock.kickoffs` (null without a clock).
  - everything else, including `keeper_stash`, "Claim X in Thursday's run", `*_pivot`, offers, keepers, wrap, league: null.
- `matchup_state` on the matchup item only: `projected | live | decided | over`.
- Matchup item content (kind `matchup`, week tab) now follows the state:
  - `projected`: unchanged ("Favoured vs X: 61% to win", "… projected").
  - `live`: "Live vs X: 62% to win", why "41.2 scored; 5 of your starters still to play; <path>".
  - `decided` (a starter's game has kicked off and the odds are 98%+ or 2%-): "Vs X: as good as won", priority 3.
  - `over` (`GC.week_over` on `board.clock.kickoffs`): "Week 12 vs X is over" or, at 98%+/2%-, "Won Week 12 vs X"; why "Your starters scored N; the final score is in Sleeper". No "Favoured/Underdog/projected" in live, decided or over.

**D4 rule:** expiry follows what the item is about, never a player it names. The audit's stash item has `expires_utc: null` and the same `players` as before. **D3 rule:** state from the clock and odds as above.

**Tests** (`tests/test_suggestions.py`, classes `Expiry`, `MatchupState`; the Contract key set widened): lineup expiry at the earliest kickoff; stash null with its drop kicked off; waiver run and trade deadline expiry; no other kind expires; matchup before the first kickoff (and 99.5% before anything played is still projected), after a starter's kickoff, decided both ways, one second before and at the last game's final, `now` argument overrides the board's. Mutations checked and restored (7): decided removed, over removed, started check removed, stash made to expire, other kinds given an expiry, earliest to latest kickoff, +4 h dropped: each fails at least one test.

**For the model.py / build job:** `model.build_board` calls `suggestions.suggestions(board)` before `build_board.board_with_clock` adds `board.clock`. At build time the suggestions therefore see no clock: the matchup's `expires_utc` is null and `over` can't fire (it is only reachable for a board re-run with a clock, which is fine for the live site since the build rolls the week when the last game is final). Fix: add `board["clock"]` before the suggestions hook (or call `suggestions(board, now)` after the clock). `decided`/`live` work today from `generated_at`. The board has no opponent kickoffs, so `live` starts at my first starter's kickoff, not the opponent's; the opponent's side shows only through `over` and the odds.

**For the page job (J8):** switch `fresh()` to `expires_utc` (hide when `expires_utc <= now`; null never hides), drop the `players` guess; show `matchup_state` words for the hero; the page's hero still needs its own state until then.

## J3 built (8 Dec 2026): `scripts/waivers.py`

The clock is `gameclock` (4 h). `waivers.GAME_LENGTH` is now `gameclock.GAME_LENGTH`; `kicked_off` and the new `game_over` call it (same behaviour at 4 h). New helpers: `game_over`, `counting_from`, `held_rows`, `hold_ends`.

- **D1 (K/DEF row names the played game).** Each K/DEF candidate's `opp`/`home` now come from the week the row counts from (`ros_from_week`: this week when he can still play for me, else next week; `None` on that week's bye). DEF cards are fetched per week (`def_components.board_cards(..., week)`, no edit to that file), so a switch valued from next week carries next week's opposing QB. New keys on every K/DEF row (stream and pivot): `opp_week` (e.g. `13`; equals `ros_from_week`) and, with a card, `def_card_week` (e.g. `13`). `opp`, `home`, `def_card` keep their meaning for rows that can still play this week. Test `D1RestOfSeasonRowMatchup` (three clocks; next week's matchups made different from this week's).
- **D5 (drop candidate "this wk").** New keys on every `drop_candidates` row (and the plan's `drop_all`): `this_week_played` (bool), `value_from_week` (e.g. `14`), `value_from` (e.g. `9.1`). `this_week` is now `None` once his game has kicked off (changed content; unchanged before). Test `D5D6AfterHisGame.test_drop_candidates`.
- **D6 ("Yours: K/DEF Wk N.N").** Same three keys on `defense.mine` and `kicker.mine`. `mine.this_week` is NOT nulled: the claim plan's maths reads it; the page must read `this_week_played` and show `value_from_week`/`value_from` instead. Test `test_yours_k_or_def`; unit `test_counting_from_unit` (JSON str keys, bye, no later week).
- **D8 (hold outlives the game).** `held` (in `waivers.held`) drops a player once his team's game is final (kickoff + 4 h); under way it still holds. New key on each held row: `ends_utc` (e.g. `"2026-12-06T22:00:00Z"`, `None` on bye) so the page can end a stale board's hold. After it, he is a normal drop candidate. Test `D8HoldEndsWithTheGame`.
- **Tests:** `tests/test_waiver_streams.py` (+13). Breaks checked and restored: opponent from this week, DEF card from this week, `this_week` not nulled, `mine` keys fixed at "not played", hold not ended: each failed a test.

Left for the page job: `index.html` `kd()` ("Yours: ... Wk"), the drop-candidate fold ("this wk"), the K/DEF rows (use `opp_week`; label "vs OPP" with the week when it isn't this week), and the Held fold (hide when now >= `ends_utc`). `switch_run`/`game_over_utc` unchanged in value.
