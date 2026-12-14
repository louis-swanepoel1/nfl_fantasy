# Start/Sit: each player's next game still to play (14 Dec 2026)

## The bug
Owner, Monday 14 Dec 2026 (Week 14), on a screenshot of the chooser listing "Jared Goff DET vs TEN" and "Patrick
Mahomes KC vs CIN", both played on Sunday: "This is wrong. These matchups have passed already. Come now. This should
never happen. We've spoken about timing. It must be perfect site-wide."

Cause (verified): `scripts/start_sit.py` built every row on This week's week, which stays Week 14 until Monday
night's game is over. A player whose Week 14 game was final kept that game as his matchup, with its pre-kickoff
number. The page drew `g[team]` for it, and its own clock only changed "to come" to "Game on" / "Final". The owner's
earlier "same timing as This week" meant the same clock, not offering a finished game for a start/sit call.

## The rule (built)
Each row is the player's next game still to play.

| His game this week | Row | Number |
|---|---|---|
| to come | this week's game (`g[team]`), unchanged | `v` as before (the lineup's number) |
| under way | this week's, live: "Game on", points so far | the number known before kickoff (unchanged) |
| final, or on bye once any game of the week has kicked off | next week's game: `wk` = next week, `gn[team]` (opponent, kickoff, lines and weather from the same readers, `ctx.cur.lines(team, wk + 1)`, `features.game_weather`) | our model's next-week value (`ctx.next_values`, the one Future lineups and Coming weeks start from): healthy (median) × the chance for that week, the absence rule's `ros.p_back` (`waivers.ros_priced`, as `coming.week_absence` reads it) where it priced him, else the model's `p_play`; range from `sim.published_range` as before; `x` when the chance is under `coming.P_BACK_AVAILABLE` or he is in an IR spot |

- His points this week ride along as `wp` ("Week 14: 21.4 pts" on the half, small), never as the matchup.
- Missing from `next_values`: no number, `why` "no projection yet". No `next_values` in the build at all (a fast
  build with no full build's copy): `why` and the section's `nvx` say "Week 15 projections aren't in this build".
  After Week 17: "season over".
- Status on a next-week row: only Out/Doubtful/reserve-list listings (the reason for his chance); a Questionable
  left over from the game just played isn't shown as next week's.
- **The page's clock.** A game that ends after the build would have shown its played matchup until the next build.
  Every row still to come or under way carries `nx` (the same next-week fields, only when there is a number), and
  the page's `ssEff` moves it once `gameState` says final (or, for a bye, once a game of the week has kicked off).
  Without `nx` the page says why from `gn` and `nvx`.
- **Different weeks.** The verdict still compares the two numbers and adds one line: "Different weeks: Amon-Ra St.
  Brown plays Week 14 (Monday), Moved Fred's next game is Week 15." (the day in SAST; "is playing Week 14 now" when
  under way). The footer reads "Each player's next game still to play: the higher number is lit green."
- **Once every game is final** the board rolls to next week (`gameclock.roll_week`, existing). Rows are then that
  week's, to come, each once; nothing is moved twice (test `test_rolled_board_does_not_double_count`).

Section keys added: `wn` (next week), `gn` ({team: game} for next week), `nvx` (why there is no next week), row `wk`,
`wp`, `nx`. Size: `nx` only on rows with a next-week number.

## Site-wide audit (the owner's "It must be perfect site-wide")
Every place that shows a matchup, opponent, kickoff or "this week" number, checked against a game that is already
final or under way. Most were fixed in the week-clock round (`reports/week_timing_review.md`, D1–D10, H3, M1, M3).

| Where | Shows | State | Action |
|---|---|---|---|
| Start/Sit chooser and halves (`index.html` ssResults/ssHalf, `scripts/start_sit.py`) | opponent of a final game, pre-kickoff number | **Bug (owner's)** | **Fixed here** |
| Start/Sit footer with estimated lines (`index.html` ssDraw) | three sentences in one line when `px` | over the words cap once a row had estimated lines | **Fixed here** (its own line) |
| This week: Your lineup rows, close calls, late swap, auto-subs (`suggestions.played`, `playedP`) | played rows show only the score | fine | none |
| Best adds and Your moves (`waivers.targets[].this_week_played`, `koGone`) | no "This week" tile once played | fine (H3) | none |
| Players to gamble on (`spikes`, `spikeCaller`) | "From Week 15" for a played row | fine (D7) | none |
| K/DEF streams and switches (`this_week_played`, `SLOT_KO`) | streams hidden after the add's or slot's kickoff | fine (D1, M3) | none |
| QB-change alert (`qb_changes[].played`, `playedP`) | dropped after kickoff | fine | none |
| New play caller alert (`ccDone`: `played`, `ccKicked`) | dropped after kickoff | fine (not touched) | none |
| Future lineups / Coming weeks | later weeks only; partial week counts only starters to come | fine, except the known edge | listed: `scripts/coming.py:170-175` (M2: the week is skipped while a starter on bye's slot could still be filled by a later game) |
| Trades (`trades.py:710` `locked`) | a week whose games kick off before the trade clears doesn't count | fine | none |
| League odds, "Each week on its own" (`index.html` leagueOdds/bracketOdds, `league_sim.live_dist`) | "Week 14 vs X: 58% to win" for the week under way | the build's live number; on a stale page it isn't redrawn by the clock | listed (low): `index.html` ~2866/2887; publishing a per-week `state` would let the page say "under way" / "decided" |
| Go for it band (`scripts/go_for_it.py:471`, `scripts/waivers.py:2534-2538`) | "Our numbers have him WR20 this week", ranked on this week's pre-kickoff number even when his game is final | wording, not a matchup: the rank is the qualifying signal, the claim already reads "Claim at the next run" after kickoff | listed (low): say "Week 14" (the week he qualified) or rank a played player on next week's number; `go_for_it.py` is outside this job's files |
| K/DEF row counted from next week on his bye (L4) | bare "bye" | known | listed (low), `reports/week_timing_review.md` L4 |
| Matchup hero fallback (L1) | "Favoured" from a guess when the suggestion is cut | known | listed (low), L1 |

## Tests
- `tests/test_start_sit.py` `NextGame`: final → next week's game, number from `next_values`, `wk` and `wp`; under way →
  live with `nx`; to come → this week with `nx`; missing next value → no number and "no projection yet"; no
  `next_values` → the build's reason and `nvx`; the absence rule's chance over the model's; bye once the week is under
  way; nothing moves before kickoff; a rolled board has each player once and nothing moved; deliberate break
  (`game_over` reverted) fails. `WeekTiming.test_after_the_weeks_last_game` now asserts every final game moves.
- `tests/test_page.py` / `tests/smoke.mjs` `startSitFlow`: no row whose game is over shows that game's opponent in the
  chooser or a half, nor "Final"/"Game on"; its next game says "Week N"; two weeks compared need the "Different weeks"
  line; the number shown once is the next-week one. Fixture rows: a build-moved row, a row whose game ended after the
  build (page clock), one with no next-week number. `test_start_sit_next_game_breaks`: the page clock ignored, the week
  label dropped, next week's game read from this week's games, the different-weeks line dropped: each fails.

## Review and part 2 (independent review, 14 Dec 2026)
Reviewed 1cfad29, ba6c300, 02ffbaf, 8a3faad after merging main (PR 96).

**Verdict on the Start/Sit rule: sound.** Each state switches as the table above says. Build: `moved` is
`game_over` for a game, "any game kicked off" for a bye; a moved row never carries `lk`/`gs`, so the page never shows
"Final"/"Game on" for it. Page: `ssEff` moves a row only by `gameState` (the one clock; the build-authority rule keeps a
game that kicked off before the build on the build's word), a bye once `ssUnderWay`. Fast builds without the cache
say why (`nvx`), free agents are candidates like anyone, Week 17 says "season over", and a rolled board has nothing
moved (its week is to come). No Sleeper numbers, no "slot", 44px and 390px hold (smoke).

Findings:
- **Bug, fixed (cedaf2f):** "Different weeks" named a bye as a next game ("Bye Man is on bye in Week 15" and
  "Bye Man's next game is Week 15"). The line now needs a game that week on both sides.
- **Not the same number as Future lineups (flag for the owner, not changed).** Both start from `ctx.next_values`,
  but Future lineups / Coming weeks show the rest-of-season week (`Ctx.skill_ros_live`: `mean`, "if he plays", the
  absence rule's chance only for an absence), while Start/Sit shows `healthy` (the median) × the chance (the model's
  `p_play` when the absence rule didn't price him), like This week's half it is compared with. In the 14 Dec cache the
  gap is up to ~2 points a player (e.g. healthy 21.2, mean 23.4). The report's "the one Future lineups and Coming
  weeks start from" is true of the source, not of the number shown. Matching them means choosing median vs mean for a
  later week on one page, a display/projection decision this review doesn't make.
- Minor, left: a row under way carries `nx` built without his listing (`st` is None while locked), so a player hurt
  in a game that ends after the build reads the model's next-week chance, not the absence rule's, until the next build.

### Part 2: the timing items

| Item | State | File | Test |
|---|---|---|---|
| Start/Sit "Different weeks" naming a bye's next game | **fixed** (cedaf2f) | `index.html` ssVerdict | `test_page` pair Bye Man v Amon-Ra (`notNotes`), break in `test_start_sit_next_game_breaks` |
| Go for it "Our numbers have him WR20 this week" for a game under way or over | **fixed** (824edfc): "Our numbers had him WR20 for Week 14"; before kickoff the row carries `why_after`/`week_ko` and the page's clock switches it | `scripts/go_for_it.py` reason/find, `scripts/waivers.py` go_for_it_rows, `index.html` goWhy | `test_go_for_it` `test_reason_words`, `Wiring.test_the_rank_names_the_week_once_his_game_kicked_off` (break: kickoff ignored fails); `test_page` `test_go_for_it_rank_names_the_week_after_kickoff` (break: page clock ignored) |
| League "Each week on its own" not redrawn by the page clock | **fixed** (c0472c0): this week's row dropped once the week is over (and the bracket's win/lose line), "Under way: odds at the last update" while live | `index.html` oddsWeekState, leagueOdds, bracketOdds; `tests/smoke.mjs` | `test_page` `test_each_week_on_its_own_follows_the_clock` (over, under way, to come; break: clock ignored fails both) |
| Coming weeks M2 (`coming.py` week dropped with an open starting spot) | already fixed (a23c650, `week_state` `open`) | `scripts/coming.py` | existing |
| L1 matchup hero fallback | already fixed (9f903ff, `board.matchup.matchup_state`) | `scripts/model.py`, `index.html` matchStates | existing |
| L4 K/DEF bare "bye" | already fixed (9808540, "bye Wk 15") | `index.html` oppTxt | existing |

Sweep (page: kickoff, opponent, "this week", "vs "; builders: week selection). Player cards, This week's rows,
Best adds, spikes, K/DEF, QB changes, play-caller alerts, the matchup hero and Future lineups are guarded by
`playedP`/`koGone`/`matchStates` or the build's flags. Two wording notes, not timing defects of this kind:
- `suggestions.py` "claim later" (`after_drop_plays`): "Dropping X now costs N pts this week" stays on a page read
  after the drop's kickoff. The move itself (claim in the later run) is still right; low.
- Future lineups' out row says "counts 0 this week" meaning the tab's week; low.
