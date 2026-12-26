# Final follow-up: a build after a long game, per-game status, and one page rule for an unconfirmed game (25 Dec 2026)

**For the owner.** After the confirmed-final change, three gaps were left (issues 1, 2 and 7 of
`reports/final_confirmed.md`). First, a game whose feed never said "complete" got no build after the 7-hour mark, so it
waited for the next regular build: 15 to 31 hours later. Now the gate counts "not complete" as no feed from kickoff
+ 7 h and builds once, by 7 h 30. Second, one long Sunday game held back the eight finished games beside it: the
first build that showed them final came at about 5 h 58. The gate now decides each game on its own, so those eight
show final by 4 h 23 and the long one by 4 h 53. Third, the page's own clock called any game over at 4 h even when the
build had seen it still running: the row showed "As of" and Start/Sit jumped to next week's game. The page now
holds such a game live until 7 h, then its clock rules as before. No projection, odds or other number changed.

Registry: `reports/registry/final_followup.jsonl` (primary `waitout_pergame_pageclock`, three diagnostics), committed at
e4d06f90 before any code. Base for every "before": main at 5c185906 (PR 139 merged). Branch `claude/final-followup`.

## Verdict against the registered bar: every bar holds; adopt (a build project, no switch)
The independent review said "fix first" on four test gaps; three are closed and one is left open (see "Close-out after the
review" at the end).
- **Miss size (MAE vs actual fantasy points) and pick-right on close pairs: unchanged by construction, 0.000** pooled
  and in each season 2021, 2022, 2023, 2024, 2025 and 2026 (2026 one season among six). Nothing in the model, the
  matrix, the blend or any board number is touched. Proofs:
  - **Board identity:** the diff touches only `scripts/ci_gate.py`, comments in `scripts/gameclock.py`, `board.yml`,
    `index.html` and tests/docs. No builder code changed, so a build is byte-identical apart from `generated_at` and
    `clock.built`. `tests/test_final_confirmed.py` (`test_identity_confirmed_or_missing`, the 12 final_confirmed
    moments × {confirmed, feed missing, in game}) and `tests/test_gameclock.py` are unchanged and pass. The
    `gameclock.state` truth table is unchanged.
  - **Page identity:** 200 view texts on every timing fixture and moment without an unconfirmed game were compared,
    base page against new. They are identical apart from headshot initials, which come and go with the image CDN
    (blocked here). Details under F3.
- **`protocol.verdict` with `protocol.season_check` on the zero comparison** (per season `{gain 0, se 0, z 0, n 0}`,
  subset the same, sound reason "a build project ... proved by board identity"): `season_check` → `[]` (no season
  blocks). `verdict` → `adopt: False`, **`path: None`**: "no rows", since no model number moved. Rule
  `season-equal-r2-2026-12-24`. As registered, the project is judged on F0–F3, identity, minutes and tests, not on a
  model path.

## F0: a normal week (every game complete by 3 h 30)
Exactly 1 gate build per kickoff in every usual slot, and it saw every game final; every later cron skips, new ones
included. Slots: 14 night, Saturday and holiday slots; Sun early, Sun late 21:05 and 21:25 (also together), EDT Sun
early, EDT Sun late 20:05 and 20:25. Test `test_f0_a_normal_week_builds_once_per_kickoff`. The Sun early wait-out cron
sits at 01:03 UTC (03:03 SAST): at 01:08 it opened the 21:05 window before 21:25's and gave the late slot 2 builds.

## F1: a feed that never says complete; a counted build at 4 h 08 saw it unconfirmed
Hours from kickoff to the first build that shows it final. "Before" had no gate build; the figure there is the time
to the next regular build. Simulator: the real `board.yml` crons through the real `ci_gate` functions
(`tests/test_ci_gate.py`).

| slot | kickoff SAST (UTC) | before | crons_only | after, delay 0 | after, +15 min | gate builds |
|---|---|---|---|---|---|---|
| Thu night | Fri 03:15 (01:15) | 14 h 55 | none | 7 h 08 | 7 h 23 | 1 |
| Sun night | Mon 03:20 (01:20) | 14 h 50 | none | 7 h 03 | 7 h 18 | 1 |
| Mon night | Tue 03:15 (01:15) | 14 h 55 | none | 7 h 08 | 7 h 23 | 1 |
| EDT Thu night | Fri 02:15 (00:15) | 15 h 55 | none | 7 h 08 | 7 h 23 | 1 |
| EDT Thu night 2027 | Fri 5 Nov 02:15 (00:15) | 15 h 55 | none | 7 h 08 | 7 h 23 | 1 |
| EDT Sun night | Mon 02:20 (00:20) | 15 h 50 | none | 7 h 03 | 7 h 18 | 1 |
| EDT Mon night | Tue 02:15 (00:15) | 15 h 55 | none | 7 h 08 | 7 h 23 | 1 |
| Sat night 01:20 | Sun 03:20 (01:20) | 26 h 50 | none | 7 h 03 | 7 h 03 | 1 |
| Sat night 01:00 | Sun 03:00 (01:00) | 27 h 10 | none | 7 h 08 | 7 h 23 | 1 |
| Sat night 3 Jan | Sun 03:00 (01:00) | 27 h 10 | none | 7 h 08 | 7 h 23 | 1 |
| Christmas late | Fri 25 Dec 23:30 (21:30) | 18 h 40 | none | 7 h 08 | 7 h 23 | 1 |
| Christmas night | Sat 26 Dec 03:15 (01:15) | 14 h 55 | none | 7 h 08 | 7 h 23 | 1 |
| Sat 26 Dec late | 23:30 (21:30) | 30 h 40 | none | 7 h 08 | 7 h 23 | 1 |
| Sat 2 Jan late | 23:30 (21:30) | 30 h 40 | none | 7 h 08 | 7 h 23 | 1 |
| Sun early | 20:00 (18:00) | 10 h 10 | none | 7 h 03 | not asserted | 1 |
| Sun late 21:05 | 23:05 (21:05) | 7 h 05 (regular build at 06:10 SAST) | 7 h 05 | 7 h 05 (regular) | 7 h 20 (regular) | 0 |
| Sun late 21:25 | 23:25 (21:25) | 18 h 45 | none | 7 h 13 | 7 h 00 (regular) | 1 |
| EDT Sun early | 19:00 (17:00) | 11 h 10 | none | 7 h 08 | 7 h 08 | 1 |
| EDT Sun late 20:05 | 22:05 (20:05) | 8 h 05 | 8 h 05 | 7 h 03 | 7 h 18 | 1 |
| EDT Sun late 20:25 | 22:25 (20:25) | 7 h 45 | 7 h 45 | 7 h 03 | 7 h 18 | 1 |

- **Bar (≤ 7 h 30, exactly one such build, and it is the last): holds in all 14 night, Saturday and holiday slots,
  at both delays.** It also holds when two earlier builds both saw the game unconfirmed (the old cap). Tests
  `test_f1_a_feed_that_never_says_complete_gets_one_build_by_7_h_30`, `test_f1_sunday_slots_get_their_wait_out_build`.
- **Feed turning complete at 6 h 50:** one gate build by 7 h 30 in every night slot (`test_f1_a_feed_that_turns_complete_at_6_h_50`).
  Sunday early differs: the 6 h 53 team-news cron builds, and the 7 h cron then finds the window closed.

## F2: Sunday early, 9 games, 8 complete by 3 h 30, one complete in the feed from 4 h 45
(a) the first build that sees the 8 final; (b) the build that sees the long game final; (c) gate builds.

| kickoff | delay | before a / b / c | pooled_status | after |
|---|---|---|---|---|
| EST Sun 20:00 SAST (18:00 UTC) | 0 | 5 h 58 / 5 h 58 / 1 | 4 h 53 / 4 h 53 / 1 | **4 h 23 / 4 h 53 / 2** |
| EST | +15 | 6 h 13 / 6 h 13 / 1 | 5 h 08 / 5 h 08 / 1 | 4 h 38 / 5 h 08 / 2 |
| EDT Sun 19:00 SAST (17:00 UTC) | 0 | 5 h 58 / 5 h 58 / 1 | 4 h 53 / 4 h 53 / 1 | **4 h 08 / 4 h 53 / 2** |
| EDT | +15 | 6 h 13 / 6 h 13 / 1 | 5 h 08 / 5 h 08 / 1 | 4 h 08 / 5 h 08 / 2 |

Bars (a ≤ 4 h 30, b ≤ 5 h 30, c ≤ 2) hold at delay 0 in both kickoff times
(`test_f2_one_long_game_does_not_hold_back_the_other_early_games`). With a 15-minute delay, the EST (a) is 4 h 38 (open point).

## F3: the page's clock and an unconfirmed game (R3, `index.html`)
**The rule.** `setClock` reads `board.clock.confirm_wait_h` and `unconfirmed`. One function, `stateAt(ko, t, team)`,
holds the only kickoff + 4 h test. A team in `clock.unconfirmed` is "live" until kickoff + `game_length_h` +
`confirm_wait_h` (7 h), at this week's kickoff only (`holdMs`, never his next week's game). After that the clock
rules, and the label is "As of", never "Final" (`scoreState` unchanged). A game the build saw final is final
(`gameState`). Every other game keeps 4 h. A board without the fields behaves as before. The page makes no network call.

**Readers, and what each showed for `timing_fixture.board('unconfirmed')` (BBB kicked off Sun 11 Oct 22:25 SAST,
20:25 UTC; board built at 4 h 08) at 4 h 20 to 6 h 59, before the change:**

| reader | change | before (4 h 20–6 h 59) | after |
|---|---|---|---|
| `gameState` → `scoreState` / `scoreChip` (This week's row chip) | passes the row's team to `stateAt` | "As of 02:33" | "Live" |
| `finalP` / Wrap "Week 5 so far" chip and done count | via `gameState` | "As of 02:33" | "Live" |
| Start/Sit `ssState` / `ssEff` (which game a row is about) | `ssRowGame` passes his team (only with a kickoff) | moved to "Week 6 vs AAA", "Week 5: 8.4 pts at the last update" | "vs AAA", "8.4 so far · Game on" |
| Start/Sit score label (`scoreState` in `ssHalf`) | `ssRowGame` | not shown (row had moved) | "Game on" |
| `kickedOff`, `playedP` (advice hiding) | via `gameState` | kicked off | kicked off (unchanged: live and final both count) |
| `settledAt` (matchup settled) | `stateAt(ko, t, r.team)`, no own 4 h test | not settled (MNF to come) | unchanged |
| `matchStates` "week over" | every kickoff final by `stateAt`, no own 4 h test | not over | unchanged (identical to "last kickoff + 4 h" without a hold) |
| `ccKicked` (play-caller alert) | `stateAt(..., team)` | kicked off | unchanged: asks "kicked off" only |
| `spikeCaller` (New play caller chip) | `stateAt(..., x.team)` | kicked off | unchanged: asks "kicked off" only |
| kickoff-only callers (QB-change rows, late swap, waiver `koGone`, `goWhy`, live-wrap hero) | no team, no hold | kicked off | unchanged: ask "kicked off" only |

- **F3 count (statements treating BBB's game as over, 4 h 20 / 5 h 30 / 6 h 59): before 9, after 0.** Before: 3 at each
  moment (row "As of", Wrap "As of", Start/Sit moved). The harness logged 18 failure lines on the unchanged page
  (also "no Live chip" twice per moment). The assertions were added first and failed on the unchanged page; then the
  page was fixed.
- **At 7 h 00 (Mon 12 Oct 05:25 SAST, 03:25 UTC) the clock rules:** "As of 02:33", never "Final", and Start/Sit moves
  to his next game. These are moment `m8d_unconfirmed_7h00_clock_rules` and the later moments.
- **Older board** (`board('unconfirmed_old')`, the fields removed): at 4 h 20 "As of" and Start/Sit on the next game,
  exactly as before (`test_an_older_board_without_the_unconfirmed_list_reads_as_before`).
- **Identity** (base page `git show 5c185906:index.html` against the new one, every view's text with folds opened):
  pre × 6 moments, live × 4, midgame × 4, unconfirmed_old × 7, unconfirmed from 7 h × 4: **200 of 200 view texts
  identical** (headshot initials stripped; they vary with the blocked CDN). The 3 held moments differ only on the
  lines above ("As of 02:33" → "Live" on This week and Wrap).
- **Page suite:** `test_start_sit_unconfirmed_game_stays_this_week` uses the main fixture plus one locked row, his
  team in `clock.unconfirmed`, read 4 h 20 after kickoff. It checks "7.4 so far", "Game on" and "vs KKK", and that
  "at the last update", "Week N+1", "Final" and "As of" are absent. `smoke.mjs`'s `ssOver` follows the hold, so CI's
  smoke test on a real board built at 4 h 08 cannot fail on a held game.

## Every variant
| variant | kind | result |
|---|---|---|
| `waitout_pergame_pageclock` | primary | F0, F1 and F2 (delay 0) and F3 hold, along with identity, minutes, tests and docs_check; adopt |
| `crons_only` | diagnostic | F1: no gate build in any night slot (the base window shuts at 7 h); the gate change is needed |
| `pooled_status` | diagnostic | F2: a = b = 4 h 53, 1 build (+15: 5 h 08); (a) fails, (b) holds |
| `page_hold_all` | diagnostic | holding every game the build didn't see final to 7 h: **5 of the 14 existing timing moments** would keep a game that is in fact over "Game on" (5 games; 10 of my rows, 3 opponent starters) |

`page_hold_all` detail (from the fixtures' moments table, no page code): pre m2 (opponent's 11:30 SAST London game at
4 h 30), pre m5, live m5 and midgame m5 (Monday night at 4 h 45: 3 of my rows, 1 opponent starter, and the "Week
over" hero would wait), midgame m7 (BBB at 4 h 05). It confirms that holding only `clock.unconfirmed` teams is the right scope.

## Crons added (all gated, "# final whistle", fast path; UTC, SAST in brackets)
- Wait-out at about kickoff + 7 h:
  - `23 8 * 11,12,1 1,2,5` (10:23): Thu, Sun and Mon night;
  - `23 7 * 9,10 1,2` (09:23): EDT Sun and Mon night;
  - `23 7 * 9-11 5` (09:23): EDT Thu night;
  - `8,23 8 * 12,1 0` (10:08, 10:23): late-season Sat night;
  - `38 4 26,27 12 *` and `38 4 3 1 *` (06:38): Christmas and Saturday 21:30 games;
  - `23 8 26 12 *` (10:23): Christmas night;
  - `3 1 * 11,12,1 1` (03:03): Sun early;
  - `38 4 * 11,12,1 1` (06:38): Sun late 21:25;
  - `8,28 3 * 9,10 1` (05:08, 05:28): EDT Sun late.
- Per game (R2):
  - `53 22` and `23 23 * 11,12,1 0` (00:53, 01:23 Mon): 4 h 53 and 5 h 23 after Sun early;
  - `53 21` and `23 22 * 9,10 0` (23:53, 00:23): the EDT copies.

## Actions minutes (2026 schedule, 1 minute a gate stop)
| month | before PR 139 | PR 139 long-game | wait-out | per-game | total |
|---|---|---|---|---|---|
| Sep | 1,817 | 8 | 21 | 8 | 1,854 |
| Oct | 1,902 | 8 | 21 | 8 | 1,939 |
| Nov | 1,890 | 19 | 27 | 10 | **1,946** (worst) |
| Dec | 1,763 | 19 | 32 | 8 | 1,822 |
| Jan | 1,670 | 19 | 32 | 10 | 1,731 |

- **This follow-up adds 29 (Sep, Oct), 37 (Nov), 40 (Dec) and 42 (Jan) a month.** The worst month is 1,946, under
  1,975 and 2,000.
- **That is above the +9 to +20 estimate,** for three reasons: every night slot needs its own firing in EST and EDT;
  the Sunday wait-out crons fit under 1,975, so they were added; and the R2 crons have EDT copies.
- **R2's extra fast builds (about 8.5 minutes each):** one per multi-game kickoff where the feed still calls a game not
  complete at the first cron after 4 h.
  - If Sleeper marks games complete within minutes of the whistle (unmeasured): about 0.04 a Sunday, about 1.5
    minutes a month.
  - If the feed always lags: about +112 a month, and November would be about 2,058.
  - The repo is public, so minutes are free.

## Mutations → failing tests
- **Gate (14 of 14 caught):**
  - M1, no wait-out: `test_f1_*`, `test_the_gates_wait_out_is_the_clocks_final`, `test_wait_out_decision_rows`.
  - M2, window not widened: `test_clock_constants_cannot_drift`, `test_f1_*`,
    `test_at_most_one_extra_build_on_the_15_minute_grid`.
  - M3 and M3b, the cap or the close applied to pre-7 h builds: `test_f1_*`, `test_wait_out_decision_rows`,
    `test_v2_grid_before_and_after`.
  - M4 and M4b, status pooled again: `test_f2_one_long_game_does_not_hold_back_the_other_early_games`,
    `test_per_game_decision_rows`, `test_feed_status_through_gameclocks_parser`.
  - M5 to M5c, a 7 h cron removed: `test_every_night_slot_has_a_wait_out_cron`, `test_f1_*`.
  - M6 to M6c, a Sunday per-game cron removed: `test_sunday_early_has_the_per_game_crons`.
  - M7, a rebuild at 7 h of a game already seen final: `test_f0_a_normal_week_builds_once_per_kickoff`, `test_f2_...`.
- **Page (R3), the page ignoring `clock.unconfirmed`:** fails
  `tests.test_week_timing_page...test_each_rule_broken_on_purpose_fails` (subtest "the page ignores
  clock.unconfirmed", failure word "over too early"), and `tests.test_page...test_start_sit_unconfirmed_game_stays_this_week`
  ("Game on" missing).
- **Page, two more breaks run on a copy of the page, timing harness on the held moments:**
  - Start/Sit without his team (`ssRowGame` team null): fails with 3 "over too early".
  - `gameState` without the team: fails with 9 "over too early".

## The owner's board, before / after (page text)
Board: the last good owner's board `.cache/boards/11.json` (Week 16, built Thu 24 Dec 17:28 SAST). It was edited on a
copy; nothing was built locally. The mechanical edits:
- `generated_at` and `clock.built` = 2026-12-25T22:08Z (Sat 00:08 SAST): GB@CHI kicked off Fri 25 Dec 20:00 SAST
  (18:00 UTC), so this is 4 h 08 after kickoff.
- `clock`: `game_length_h` 4, `confirm_wait_h` 3, `feed` "sleeper", `confirmed` [HOU, PHI], `unconfirmed` [CHI, GB],
  `clock_final` [].
- Caleb Williams and Rome Odunze (my CHI starters): `locked` true, `game_state` "live", `actual_pts` = 0.8 × `exp_pts`
  (15.68, 9.92).
- HOU/PHI rows (DeVonta Smith): `locked`, `game_state` "final", `actual_pts` = `exp_pts` where none was set.
- Their Start/Sit rows: `lk` 1, `gs` "live", `pts` = 0.8 × `v`.

Page read at Sat 26 Dec 00:20 SAST (4 h 20) and 02:30 SAST (6 h 30). Start/Sit shows Williams against Odunze. The
lines that changed:

| view | base page | new page |
|---|---|---|
| This week, Williams row chip | As of 00:08 | Live |
| This week, Odunze row chip | As of 00:08 | Live |
| Wrap so far, Williams | QB Caleb Williams As of 00:08 · 19.6 · 15.7 · -3.9 | QB Caleb Williams Live · 19.6 · 15.7 · -3.9 |
| Wrap so far, Odunze | WR Rome Odunze As of 00:08 · 12.4 · 9.9 · -2.5 | WR Rome Odunze Live · 12.4 · 9.9 · -2.5 |
| Start/Sit, Williams | Week 17 vs DET · 21.7 · Week 16: 15.7 pts at the last update (O/U 52.5, team 28.0) | vs GB · 19.6 · 15.7 so far · Game on (O/U 48.5, team 26.0) |
| Start/Sit, Odunze | Week 17 vs DET · 13.4 · Week 16: 9.9 pts at the last update | vs GB · 12.4 · 9.9 so far · Game on |
| Start/Sit verdict | (none) | Both games have started |

Waivers is identical. At 03:05 SAST (7 h 05), every view is identical to the base page: the clock rules.

## Suites
- `REQUIRE_BROWSER=1 python3 -m unittest tests.test_page tests.test_week_timing_page -v`: **123 tests, OK, 2
  skipped**, in 46 min 08 s (on 4 shared CPUs).
- `python3 scripts/dev/gate.py --no-numpy` (network blocked, numpy hidden): **165 modules, 4,102 tests, OK, 0 failed,
  89 skipped**, in 7 min 53 s.
- The timing suite alone on the held fixture: 7.9 s.
- `python3 scripts/dev/docs_check.py`: missing lines and tokens 0.

## Not done, and open points
- **Sunday early (a) under a 15-minute cron delay is 4 h 38** (bar 4 h 30 at delay 0 holds). A cron at about 22:08
  UTC (00:08 SAST Mon) would fix it, at +4–5 stops a month.
- **A build started 0–25 minutes before 7 h** that hasn't deployed can be followed by one more build at the 7 h cron
  (only builds since 7 h count as pending, as registered). It is bounded and never loops.
- **No wait-out cron** for the Wednesday openers, Thanksgiving, Black Friday or the Friday 00:35 UTC (02:35 SAST)
  international game. Week 18's Saturday games have no times yet.
- **The gate reads only the last 20 runs.** That the 4 h 08 build is still among them at 7 h isn't asserted.
- **How fast Sleeper's feed turns "complete" is unmeasured.** It sets R2's real build count.
- **Page:** while held, the row says "Live" with the 4 h 08 build's points. A page read hours later, with no build
  since (a skipped cron), shows the same points as "Live" until 7 h. The registered rule chooses this, with no page
  fetch. `gameState` now also returns "final" for a row the build saw final even if the viewer's clock is behind the
  build's; no fixture moment changes.
- No backlog note: the owner's words here are all taken into account.

## Independent review

Reviewer: a separate agent, 25 Dec 2026, on HEAD af85957e against main at 5c185906. No code, test, workflow or doc
was changed; this section is the only write. Own tools (not the builders' simulator): a cron parser over
`board.yml` driving the real `ci_gate.decide_any`, `window_games`, `board_saw` and `gameclock.state` on **every 2026
kickoff from the real schedule** (`.cache/games.csv`, 102 kickoffs), with the gate's 20-run and 4-hour run list, a
9-minute fast build and a 15-minute regular build modelled. Times are UTC with SAST in brackets where a clock time is named.

### Verdict: fix first (4 test gaps; no behaviour is wrong)
Every registered bar holds on my own numbers, and I found no loop, no missed build, no wrong "over" and no cron at
the wrong time on the 2026 schedule. But 4 of my 25 deliberate breaks pass every test I ran, and the brief counts a
surviving break as blocking. All four fixes are tests only.

| # | break that survives | where | why it matters | smallest fix |
|---|---|---|---|---|
| B1 | after 7 h, "pending" taken from every build since 4 h instead of since 7 h | `scripts/ci_gate.py:188-189` | a build started 6 h 35–7 h 00 would make the 7 h cron skip, and a feed that never says complete gets no build (R1's "since the 7 h mark") | one row in `tests/test_ci_gate.py::test_wait_out_decision_rows` (line 837): now = kickoff + 7 h 05, builds at 4 h 08 and 6 h 50 (the latter still running), status not complete, deployed board unconfirmed → "build" |
| B2 | `settledAt` back on its own 4 h test | `index.html:1612` | with the held game the last one of both line-ups, the hero would call the matchup settled before 7 h | a timing moment on a copy of `board('unconfirmed')` with no starter on a later game, read at 4 h 20: hero not settled; settled at 7 h 00 |
| B3 | the hold applied to any kickoff of an unconfirmed team (guard `CLOCK.kick[team] === ko` dropped) | `index.html:1046` | only on a board a week old: his next game would stay "Game on" 3 h too long | a Start/Sit check on `board('unconfirmed')` at next week's kickoff + 4 h 30: not "Game on" |
| B4 | `gameState`'s "the build saw it final → final" line removed | `index.html:1065` | only when the viewer's clock is behind the build's; part of registered R3 and untested (the report says "no fixture moment changes") | a moment on `board('midgame')` read before an early game's kickoff + 4 h: Start/Sit has moved to his next game |

B1 and B2 guard real behaviour; B3 and B4 are near-equivalent on any fresh board. The suites I ran them against:
`tests.test_ci_gate` + `tests.test_team_news` (gate, crons), the timing harness on all five fixture boards, and
`tests.test_page -k unconfirmed -k settled -k final` (3 tests). The full `tests.test_page` was not run against the
page breaks.

### Miss size and pick-right: 0 change, confirmed
`git diff 5c185906..HEAD --stat` touches 15 files: `ci_gate.py`, comments only in `gameclock.py`, `board.yml`,
`index.html`, tests, docs, the registry. No model, matrix, blend or builder code, no `data/*.json`, not `BACKLOG.md`.
So MAE and pick-right on close pairs are unchanged by construction, pooled and in each of 2021–2026 (2026 one season
among six). `protocol.season_check` on the zero comparison returns `[]`; `protocol.verdict` returns `adopt False`,
`path None`, rule `season-equal-r2-2026-12-24`: exactly as the report quotes. `gameclock.state` matches the base file on
3:59, 4:00, 4:08, 5:30, 6:59, 7:00 × confirmed True / False / None (18 of 18). `ci_gate.WAIT_OUT` = 7 h =
`GAME_LENGTH + CONFIRM_WAIT`; `FINAL_WINDOW` 3 h 30.

### Registration
The register lines are in e4d06f90, the first commit after base and before any code (5be5fb33). One primary, three
diagnostics, a result line for each, and the report's table states all four.

### F0 to F3, recomputed
| bar | report | mine |
|---|---|---|
| F0, normal week, delay 0 | 1 gate build per kickoff | same final-whistle builds as the base gate in all 18 weeks of 2026 (5–9 a week); no kickoff with 2 |
| F0, 15-minute delay | not stated | same as base in 17 weeks; **week 12 has 1 more** (below) |
| F1, feed never complete, 4 h 08 build saw it unconfirmed | 7 h 03–7 h 08, one build, the last | every night, Saturday-night and holiday kickoff of 2026: one build at 7 h 03–7 h 08, none after for that game; base: none, next regular build at 14 h 50–15 h 55 |
| F1, 15- and 20-minute delay | 7 h 18–7 h 23 | 7 h 18–7 h 23 and 7 h 23–7 h 28: inside 7 h 30, but only 2 minutes to spare at 20 |
| F1, feed complete at 6 h 50 | one build by 7 h 30 | 7 h 03–7 h 08 (6 h 50–7 h 00 on Sat 26 Dec's night game with a delay) |
| F1, two earlier builds unconfirmed | one build | 7 h 03–7 h 08 in every night slot |
| F1, deployed board unreadable | closed | no build after the 4 h 08 one, as registered |
| F1, no feed at all | — | final at 4 h 03–4 h 08 by the clock, nothing at 7 h |
| F2 EST 18:00 (20:00 SAST), 11 Sundays | 4 h 23 / 4 h 53 / 2 | 4 h 23 / 4 h 53 / 2 |
| F2 EDT 17:00 (19:00 SAST), 7 Sundays | 4 h 08 / 4 h 53 / 2 | 4 h 08 / 4 h 53 / 2 |
| F2 with a 15-minute delay | EST 4 h 38 / 5 h 08 | 4 h 38 / 5 h 08 (EST), 4 h 08 / 5 h 08 (EDT): (a) misses 4 h 30 in EST |
| `pooled_status` | 4 h 53 / 4 h 53 / 1 | 4 h 53 / 4 h 53 / 1 |
| F3 | 9 before, 0 after | not recounted on the base page; the timing suite passes on HEAD and the 7 h 00 and held moments fail when broken (below) |
| new gate stops a month | 29, 29, 37, 40, 42 | 29, 29, 37, 40, 42 (14 new cron lines, counted minute by minute Sep–Jan) |

The post-7 h builds my first count flagged as "second builds" are other kickoffs' own final-whistle builds (for
example 01:33 Mon, 03:33 SAST, for the late games); none names the waited-out game. No timeline had two post-7 h
builds for one game.

### Crons
All 14 new lines fire where their comments say, in EST and EDT (offsets recomputed: 7 h 03 to 7 h 13 for the
wait-out lines, 4 h 53 and 5 h 23 for the Sunday lines). Sunday-night and Monday-night marks fall on Monday and Tuesday
UTC and the weekday fields say so. None starts with `10 ` (the workflow's test for a regular build), none is a
ranks cron, none fires in the same minute as a regular build. Changing any one I tried (10 of 10) fails a test.

### Page (R3), read whole
One rule: `stateAt` holds the only 4 h test (`lenMs` appears nowhere else). An older board has `waitMs` 0 and an
empty list, so nothing is held. "Final" still comes only from the build's `game_state`. No new page text at all, so
the 140-character, "slot" and "if he plays" rules are untouched. Odd cases by reading the code: a bye team has no
kickoff and no state; a team missing from `clock.kickoffs` or a row with a kickoff but no team gets no hold; a
board over 30 hours old is past every hold (a hold ends at most 3 h after its build). The `matchStates` "week
over" rewrite is provably the same as before (it applies only when the last kickoff is after the build, and any
held game ends at least an hour earlier), so it cannot be tested apart.

### Breaks of my own (25: 20 caught, 4 survive, 1 equivalent and so uncatchable)
- **Gate, 7 of 8 caught:** grace 10 minutes; wait-out 10 minutes late; "the rest seen, one still on" builds again;
  a lone unfinished game builds; an unreadable board builds at 7 h; not complete read as no feed from 4 h; wait-out
  at 6 h. Survivor: B1.
- **Crons, 10 of 10 caught:** Thursday dropped from the EST line; EDT 20:25 dropped; EDT 5 h 23 dropped; Sunday
  early wait-out at 01:08; Sat 2 Jan, EDT Sunday night, Christmas night and 21:25 lines dropped; the EST line an
  hour late; a wait-out line written as a regular build.
- **Page, 3 of 7 caught:** still live at exactly 7 h 00; a 2-hour hold; Start/Sit's score label without the team.
  Survivors: B2, B3, B4. The seventh (week over by last kickoff + 4 h) is the equivalent one above.

### Notes (not blocking)
1. **A normal game can be rebuilt once at the 7 h cron** when a build that started less than 25 minutes before 7 h
   has not deployed and no earlier build ran after the 4 h mark. On the 2026 schedule this happens once, with a
   15-minute delay: the Thanksgiving 21:30 UTC (23:30 SAST) game, where the 04:10 regular build is followed by the
   EDT Thursday line at 7 h 08. One fast build a year. It is the report's open point, seen here on a game that was
   already final. Counting pre-7 h builds as pending would cure it but would break B1's case, so leave it.
2. **A build between the two Sunday builds spends the one extra.** With a push or other build at 4 h 35, the long
   game's final shows at 5 h 58 (the team-news build) or, in weeks without one, at 7 h 03, against 5 h 08–5 h 23 on
   the base gate. A game complete only at 6 h 20 shows at 7 h 03–7 h 08, against 6 h 23 before. The 7 h build is the
   backstop in both, as registered (`MAX_EXTRA` 1).
3. **Two long games at one kickoff:** the first waits for the second (both final at 5 h 53–5 h 58 for 4 h 45 and
   5 h 40); builds stay at 2.
4. **Minutes if the feed is routinely slow.** With one game at every multi-game kickoff complete only at 4 h 30,
   I count 2 more fast builds a week than a normal week (1 from per-game status on Sunday early, 1 that PR 139
   already allows on Sunday late): about 8 in November, about +68 minutes, so about 2,014; per-game status alone
   about +34, about 1,980. The report's 2,058 is the more cautious figure. Either way the registered bar (gate stops
   at 1 minute; worst month 1,946) holds, and the 2,000 budget holds only if Sleeper marks games complete quickly,
   which nobody has measured. I did not recompute the base monthly totals (1,890 + 19 for November).
5. **2027:** `23 7 * 9,10 1,2` and `8,28 3 * 9,10 1` stop at October. In 2027 daylight time runs to 7 November, so
   the Sunday 31 October late and night games and Monday 1 November's game get their wait-out cron an hour late,
   outside the window. `9-11`, as the older EDT lines use, would cover it (about +9 stops in November, 1,955).
6. **Cron delay.** The wait-out lines at 7 h 08 have 22 minutes before the window shuts; a GitHub delay over that
   loses the build until the next regular one.
7. **Team codes.** The gate reads nflverse's "LA" for the Rams while the board lists "LAR". The gate still decides
   correctly through the opponent's code or its "unreadable → closed" rule; from PR 139, not this change.
8. In my model the ranks crons went through the final-whistle gate; in the workflow they don't. It affects no number above.

### Suites run
- `python3 scripts/dev/gate.py --no-numpy`: 165 modules, 4,102 tests, OK, 89 skipped (480 s).
- `tests.test_ci_gate tests.test_gameclock tests.test_final_confirmed`, numpy hidden: 82 tests, OK.
- `REQUIRE_BROWSER=1 python3 -m unittest tests.test_week_timing_page`: 7 tests, OK (137 s).
- `python3 scripts/dev/docs_check.py`: missing lines and tokens 0. Both replaced `CLAUDE.md` lines are verbatim under
  "Replaced in CLAUDE.md, 25 Dec 2026" at the end of `reports/rules_detail.md`.

### Not run
- The full `tests.test_page` (46 minutes): the builder's run stands; I ran 3 of its tests, which pass.
- The base-page count for F3 (9 statements) and the 200-text page identity were not repeated.
- No board was built, nothing fetched from Sleeper, nothing pushed.

## Close-out after the review (project manager, 25 Dec 2026)
The review found no wrong behaviour, and four deliberate breaks that no test caught. Three now fail a named test; each
break was run against the new test and seen to fail. No gate, cron or page code changed in this step: tests only.

| # | break | now caught by |
|---|---|---|
| B1 | after 7 h, "pending" taken from every build since 4 h | `tests/test_ci_gate.py::test_wait_out_decision_rows`: at 7 h 05 with builds at 4 h 08 and 6 h 50 (running, or just not deployed) the verdict is "build" |
| B2 | `settledAt` back on its own 4 h test | `tests/test_week_timing_page.py::test_a_held_last_game_keeps_the_matchup_unsettled`: the held game last on both line-ups; hero not settled at 4 h 20, settled at 7 h 00 |
| B4 | `gameState`'s "the build saw it final" line removed | `tests/test_week_timing_page.py::test_a_game_the_build_saw_final_is_final_on_a_slow_clock`: read at kickoff + 3 h 30 on a board built at + 4 h 10, Start/Sit is on his next game. The timing harness (`tests/smoke_timing.mjs`) now takes the build's "final" on a Start/Sit row as final |
| B3 | the hold applied to any kickoff of an unconfirmed team (`CLOCK.kick[team] === ko` dropped) | **still open.** On a board from one build the Start/Sit kickoff and `board.clock`'s are the same time, so no fixture moment separates them; the readers that pass another kickoff with a team only ask "has it kicked off". A defensive guard, not tested |

Suites after these changes:
- `tests.test_ci_gate` with numpy hidden: 44 tests OK.
- `REQUIRE_BROWSER=1 python3 -m unittest tests.test_week_timing_page`: 9 tests OK (146 s).
- `python3 scripts/dev/gate.py --no-numpy`: 165 modules, 4,102 tests OK, 89 skipped.
- `python3 scripts/dev/docs_check.py`: missing lines and tokens 0.
- The full `tests.test_page` (46 minutes) was not re-run after this step; the step changed no page code, and the
  harness change is inside the timing flow only.

Checked again here: the minutes table adds up row by row (worst month November, 1,946); no `data/*.json` switch, model,
blend file or `BACKLOG.md` is in the diff; there is no switch in this project.

One number to keep in view: if Sleeper's feed is routinely slow to say "complete", per-game status costs extra fast
builds and November would pass 2,000 (the report's estimate is about 2,058, the reviewer's about 2,014). The feed's
speed is unmeasured. The repo is public, so the minutes are free either way.

## Fix round (25 Dec 2026, after PR 140 merged into the branch)
Owner, 25 Dec: "If we found something that could improve or could be helpful, it should be implemented regardless of
when it's necessary". The repo is public, so Actions minutes are free. Closed in this round:

| open point | change | test |
|---|---|---|
| Sunday early (a) under a 15-minute cron delay was 4 h 38 (bar 4 h 30) | `.github/workflows/board.yml`: gated `8 22 * 11,12,1 0` (22:08 UTC, 00:08 SAST Mon; EST months). Its EDT twin, 21:08 Sunday, is already there all year (`8 21 * * 0`, team-news). The gate stops it when no 18:00 game is in its final window or a build since the 4 h mark saw them final | `test_f2_sunday_early_meets_4_h_30_with_a_15_minute_cron_delay` (8 games' build at 4 h 23 in Nov, Dec, Jan; EDT 4 h 08), `test_the_2208_cron_is_a_no_op_when_nothing_is_due` |
| Review note 5, 2027: daylight time runs to 7 Nov, so the Sun 31 Oct late and night games and Mon 1 Nov's game had no wait-out cron | `23 7 * 9,10 1,2` and `8,28 3 * 9,10 1` now `9-11` (the other EDT lines already ran Sep-Nov; Sunday-day EDT lines never fall in November, as the first Sunday of November is always EST). In EST November weeks the extra stops land at 6 h 03 in the window and stop in the gate | `test_2027_daylight_time_into_november_has_its_crons`: every 2027 slot from 31 Oct to 11 Nov (EDT and EST) has a gated cron at 4 h 00-4 h 30 and a cron at 7 h 00-7 h 21 |
| Issue 11 (review note 7): the gate read nflverse's "LA" while the deployed board lists "LAR" | One code for comparisons, the existing `sources.nflverse_team` (already the model's; `SLEEPER_TO_NFLVERSE_TEAM`: LAR, WSH, JAC to LA, WAS, JAX). `ci_gate.board_saw` reads both the board's clock lists and the schedule's teams through it; `gameclock.sleeper_status` uses it too (same mapping as before). LV/OAK don't appear in the feeds the gate reads | `test_board_saw_reads_the_deployed_clock` (a Rams game: "LAR" unconfirmed reads False, "LAR"/"WSH" confirmed reads True) |

Minutes: November's gate stops rise 37 to 61 (+24), the worst month 1,946 to 1,970, under the test's 1,975
(`test_new_crons_fit_the_minutes`; the stop cap there 45 to 65; `tests/test_team_news.py` week cap 28 to 29 crons).
Each change was broken on purpose and its test failed (the two `9-11` lines, the 22:08 line, the team-code mapping).

Still open, as written above: B3; the 0-25-minute pre-7 h build that can be followed by one more; no wait-out cron
for the odd games; the gate reads only the last 20 runs; the feed's speed is unmeasured; the page's held "Live" row.

