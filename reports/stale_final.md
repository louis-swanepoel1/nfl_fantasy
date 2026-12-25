# Stale "Final" scores (25 Dec 2026)

Owner, 25 Dec 2026, on a screenshot "DeVonta Smith vs HOU · Final · 1.9": "Smith's 'final' score is wrong. How did we make this mistake? It may not happen again". His real Week 16 score was 7.4. Times below are SAST (UTC+2).

## What happened
- HOU@PHI kicked off Fri 25 Dec 03:15 SAST (Thursday night in the US). A build ran at about **05:40 SAST**, mid-game, and saved Smith's score at that moment: 1.9.
- The **06:10 SAST** regular build (04:10 UTC) was never started by GitHub.
- **There was no post-game build**, because the final-whistle gate (`ci_gate.decide_final`) only followed the week's last game, and Thursday night's game wasn't Week 16's last.
- **The page relabelled the build's live score as "Final".** `finalP` in `index.html` returned true if the build said final *or* the page's own clock did (kickoff + 4 h). At 07:15 SAST the clock said the game was over, so the chip turned from "Live" to "Final" on the 05:40 number. The page never got a new score. The old timing test (rule D2) actually required this behaviour: it failed any row that was over by the clock and had no "Final" chip.

## The two fixes (branch `claude/stale-final`)
1. **The label comes only from the build.** One helper, `scoreState` in `index.html`, returns:
   - "final" only when the build recorded the game final (`game_state` "final");
   - "asof" when the clock says the game is over but the build saw it live, locked or still to come;
   - "live" otherwise.

   `scoreChip` writes "Final", "Live" or "As of HH:MM". The time is the build time, written by the same formatter as the header's "Updated" (`localWhen`), with the weekday when the build was on another day. The helper serves This week's row chip, the Wrap's "so far" tags and its count of starters done, and the Start/Sit meta. The clock still decides navigation (which game a row is about, hiding advice), but never the label.
2. **A post-game build after every game slot.** `decide_final` now takes every kickoff near now (`gate_kickoffs`), not only the week's last. It builds on the fast path at the first gated cron within 3 h of any game's final, unless a build has started since the latest final. A build that started mid-game doesn't count. A fast build refetches the week's matchups, so it shows final points.
   - New crons in `board.yml`, marked "# final whistle".
   - On 25 Dec, the crons at Fri 07:23 and 08:08 SAST would have rebuilt the board after the 07:15 final.

## Which slots get a post-game build (2026 schedule, 122 kickoff slots)
| Slot | Final (SAST) | First gated cron after the final |
|---|---|---|
| Thu night | Fri 07:15 (06:15 in EDT months) | +0.1 h |
| Sun early | Mon 00:00 (Sun 23:00) | +0.1–0.4 h |
| Sun late | Mon 03:05/03:25 (02:05/02:25) | +0.1–0.5 h |
| Sun night | Mon 07:20 (06:20) | +0.1–0.3 h |
| Mon night | Tue 07:15 (06:15) | +0.1 h |
| Late-season Sat night | Sun 07:00–07:20 | +0.1–0.4 h |
| London | 19:30 or 20:30 | +0.1–0.6 h |

All 100 usual slots have at least 2 gated crons inside their 3-hour window, and 114 of the 122 slots have at least one. These 8 are left to the next regular build:

| Game | Kickoff (SAST) | Wait for the next build |
|---|---|---|
| Wednesday opener | Thu 10 Sep 02:20 | 11.8 h |
| Wednesday night | Thu 26 Nov 03:00 | 11.2 h |
| Black Friday | Fri 27 Nov 22:00 | 1.2 h |
| Saturday afternoon | Sun 20 Dec 00:00 | 2.2 h |
| Christmas | Fri 25 Dec 23:30 | 2.7 h |
| Christmas night | Sat 26 Dec 03:15 | 10.9 h |
| Saturday afternoon | Sat 26 Dec 23:30 | 2.7 h |
| Saturday afternoon | Sat 2 Jan 23:30 | 2.7 h |

On any of these the page now says "As of", not "Final", until the next build.

**Actions minutes.** These are simulated with every cron running, at about 1 minute per gate stop and 8.5 per fast build:
- Added: +117 Sep, +202 Oct, +190 Nov, +163 Dec, +70 Jan, a mean of about +148.
- Oct and Nov are over the ~+150 aim.
- New total: about 1,750 a month (about 1,900 in Oct), made of about 1,080 builds, 345 other teams, 175 training and the post-game builds, against 2,000.
- The repo is public, so the minutes are free.
- The 3-hour window wasn't tuned: 113, 114 and 117 of the 122 slots are covered at 2, 3 and 4 h.

## Registered result (`reports/registry/stale_final.jsonl`)
- **Verdict: the primary passes its registered bar.** `protocol.verdict` was not run: it scores a change in model error, and this build changes no model number, so the registration set the pass rule as V = 0 after, V > 0 before on the new moment, build-final rows still "Final", the clock mutation failing, and the suites green. All five hold. There is no switch in this change.
- **Primary `build_final_only`** (registered before any code, commit 4e0ed5cd). The measure is V, the number of rendered "Final" labels on a score the build did not see final. Against origin/main's page, V on the timing boards fell from 80 to 0: 84 to 0 if you count the test's failure lines, which add 4 rows over by the clock with no "As of" chip. At the new moment (built mid-game, read after the game) V fell from 2 to 0. On the saved owner board it fell from 15 to 0. Every row the build saw final still shows "Final". The break "finalP reads the clock again" fails the page test.
- **Miss size** on rows labelled Final: 5.5 before (|1.9 − 7.4|, the live case); after the fix no row is mislabelled.
- **Model MAE and pick-right on close pairs:** unchanged by construction. No model or data file is in the diff.
- **Diagnostics** (never adoptable): `gate_any_final` (the coverage and minutes above) and `final_window_alt` (the 2 h and 4 h windows).

## Known limits
- **The build's own "final" is the game clock too:** `gameclock.state`, kickoff + 4 h. About 0.4% of games run longer than that, so "the build saw it final" means the build ran at least 4 h after kickoff. A long game can be built as "final" while it is still running, and its post-game build can come slightly early.
- **GitHub can drop every cron in a window.** The score is then still late, but it reads "As of HH:MM", not "Final".

## Not verified
- **No live build was run** and no workflow was triggered. The gate was tested offline and the minutes come from a simulation.
- **The Start/Sit "As of" branch is not reached by any test.** Rows that are over by the clock usually move to next week's game.
- **One timing board only:** the Wrap "so far" check runs on the mid-game board alone.
- **The Wrap's live hero is unchanged.** On a board read after a window that was live at build, it still says "still live" with no "as of" line. A small follow-up.

## Project manager's review (25 Dec 2026)
- **Re-run on the branch head:** the offline gate without numpy ran 4,057 tests, 0 failed, 89 skipped. The gate suites (`tests.test_team_news`, `tests.test_ci_gate`) ran 55, 0 failed. `docs_check.py --base origin/main` prints 0 missing. In the browser, `tests.test_week_timing_page` ran 5, 0 failed (its break cases, the two clock mutations among them, all caught), and `tests.test_page` ran 115, 0 failed, 2 skipped.
- **Every "Final" on the page was read against the rule.** The row chip, the Wrap "so far" tags and done count, and the Start/Sit meta go through `scoreState`. The matchup hero and the Wrap hero call a result only from the build's own state (`matchup_state`, `matchup.result`, the Wrap's kept block), so they needed no change. A Start/Sit row whose game ended after the build moves to next week and shows "Week 16: 1.9 pts at the last update", which is true as worded.
- **Minutes are over the brief's aim in three months, not two:** +202 Oct, +190 Nov and +163 Dec against about +150. Since 7 Dec the repo is public and Actions minutes are free, so nothing is refused; the 2,000 figure is the old private-repo allowance.
- **Not settled:** T1 saw two "two week labels" failures on drop candidates when it ran the saved owner board through the timing checks. The page diff touches no Waivers code (three call sites and the helper), so the change can't have caused them, but nobody ran the old page to confirm they were there before.
