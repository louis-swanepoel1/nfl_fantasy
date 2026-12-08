# Week timing round: independent review (8 Dec 2026)

Scope: the week-timing round (`reports/week_timing_audit.md`, `_j2`, `_j467`, `_j8`; `scripts/gameclock.py` and its callers; the page clock) and the live Wrap's follow-ups (`reports/wrap_live_build.md`, "Review follow-ups"). Not reviewed: the draft board.

**Verdict: approve with fixes.** The one clock holds on the build side and on the page. Every audit defect D1–D10 reproduces as fixed on a real board built with this code. Four bugs were fixed here, each in its own commit with a test:
- The browser suite had a failing test.
- Best adds still showed a played free agent's "This week" number. The audit missed this; it is the same class as D7.
- A frozen Wrap read "final" and "still live" over a partial score.
- A stale live Wrap showed no "as of" line.

## How it was checked
- **A real board built with this code.** The board is Week 13, Mon 8 Dec 00:10 UTC (`boards.py build` from a snapshot of the main `.cache`, network blocked, owner only).
  - The opponent's starters had all played, including Burrow (CIN). Pickens (MNF) was still to come.
  - Sleeper's stat lines weren't in the cache, so every score is 0.0.
- **Four page clocks.** The page was drawn with `render_views.mjs` at the build time; at MNF live (02:30); after MNF was final (05:20); and on Wednesday at 12:00 (the stale case).
- **A later build failed.** A build at Tue 04:50 couldn't run offline: the cached schedule goes stale.

## D1–D10 on the built code

| # | Fixed? | Shown now (Mon 00:10 board) |
|---|---|---|
| D1 Burrow / K-DEF row | **Fixed** | "Chiefs · vs CIN · Wk 14 · 2.4 sacks · 0.7 INT vs Joe Burrow" (Week 14's game); "Browns · vs ATL · Wk 14 … vs Michael Penix Jr."; kickers "vs SEA · Wk 14". No played game or its QB. |
| D2 stale "Live" + projection | **Fixed** | MNF live, stale board: "WR George Pickens @SEA Live –"; after 4 h: "Final –". Played rows show only their score. |
| D3 forecast after the fact | **Fixed** (partly by design) | At build: "As good as won". Read after the last game: "Week over · The final score is in Sleeper", ring "–". "Won" shows only when the build itself saw the week over. |
| D4 stash hidden at its drop's kickoff | **Fixed** | `keeper_stash` has `expires_utc: null`; the page hides an item only by its expiry. Verified in tests; the stash fell outside this board's top 3. |
| D5 drop "this wk" | **Fixed** | "Caleb Douglas WR · 0.1/wk from W14 · Wk 14 8.6". |
| D6 Yours "Wk 8.8" | **Fixed** | "Yours: Buccaneers · Wk 14 7.2 · ROS 8.3"; "Yours: Jake Bates · Wk 14 8.2". |
| D7 gamble "This week" | **Fixed** | Spikes show "7.7 From Week 14", "4.1 From Week 15" (bye skipped). |
| D8 hold outlives its game | **Fixed** | `held: []`: NO's game was final, so Etienne's hold has ended. Unit tests cover live vs final. |
| D9 Coming counts a locked week | **Fixed** | Partial week: "8 of your 9 starters have played; Week 13 still counts for the 1 to come"; tests cover the skip. See finding M2 for an edge. |
| D10 played row's pre-game detail | **Fixed** | Daniels and Buccaneers rows have no "Defenders out" or DEF card; Pickens (to come) keeps his. |

Same class, not in the audit (fixed here): **Best adds.** On the same board, Keenan Allen (SF, played Sunday) read "Questionable · 7.3* in doubt · This week · 96% to play". Woody Marks and Xavier Hutchinson (HOU, played) showed "7.5 This week". The audit marked this row ✓.

## Findings

**High: fixed**
- **H1. The browser suite failed at review time.** `tests/test_page.py:1621` was a deliberate break whose target string no longer existed: the round added a comment after the Starters-total reduce. It failed on `html.count(old) == 1` before breaking anything, so that guard was off. Fixed in e1c8e48.
- **H2. A frozen Wrap headed "final" and "Ahead, and still live." over a partial score** (`index.html` wrapLive).
  - The last live build before the roll is usually the Tuesday 04:10 one, with Monday night 2 h 55 in. Its kickoff is 01:15 and the clock calls a game final only 4 h after kickoff. If GitHub starts that cron late, the last live build is Monday night's, from before MNF kicked off.
  - So the frozen block normally has `live.over: false`. The builder's note calls this rare; it is the usual case whenever MNF is in my matchup.
  - Now it reads: "Week 13 is over · Scores as of <time>, before the last game ended". It names no result.
  - Fixed in 9b0494c. The real result comes from the review fold once `review_ready` holds.
- **H3. Best adds: played free agents** (above). The build never flagged target rows, and the page clock times only kickoffs after the build.
  - `waivers.targets[].this_week_played` is now set by `gameclock`.
  - The page drops the "This week" tile and the in-doubt words when it is set.
  - Fixed in ce67649.

**Medium**
- **M1. The live Wrap on a stale board kept "to come" / "Still to play" with no time.**
  - The J8 report says it shows "Scores as of …" on an old board. It didn't: the line only appeared when `as_of` differed from `generated_at`, and they are always equal.
  - Other teams' boards are built at 04:10, so the Wrap contradicted This week ("Final –") all Sunday.
  - Fixed in 076c2b4: the as-of line now shows when a window the build had "to come" has kicked off by the page clock.
  - Left as designed: window labels and "Still to play" still say what the build saw.
- **M2. Coming weeks skips the current week too early with a starter on bye or an empty slot** (`scripts/coming.py:170-175`, design point, not changed).
  - `locked` counts only starters who have a game. Once they have all kicked off, the week is dropped, but the slot of a starter on bye could still be filled by a later game (for example a Monday-night free add after that day's run).
  - That is J6's own "partial" logic, which keeps the week while a pickup can still help.
  - Suggest: not locked while any starting slot is empty or on bye and a game of the week is still to come.
- **M3. The page's build-authority rule** ("an unflagged row with a kickoff at or before the build stays 'to come'", J8 §1).
  - It is right for my roster: `model.lock_played` flags a row `locked` at kickoff, whether or not a stat line exists. The build that ran between kickoff and the first stat line was tested: the row shows "Live –" or its score, never "to come". The wrap and the matchup use the clock too.
  - It is **wrong for any row type the build never flags**, which is how H3 slipped through. The J8 claim "real builds never contradict it" is false for those rows.
  - Rows now flagged: drops, spikes, K/DEF (`this_week_played`), targets (H3), qb_changes (`played`).
  - Rows that rely only on a bare kickoff: `koGone(SLOT_KO)`, `runOf` "free now", and `stepStale`. On a real board the build already excludes these (`helps_this_week`).
  - Rule for later work: any new row with a this-week number must carry a build flag.

**Low**
- **L1. The matchup hero's fallback ignores the opponent's starters** (`index.html` `matchStates`, line ~1221). It applies when the 3-item cap drops the matchup suggestion. A game of his before the build then leaves "Favoured" or "Underdog" (projected). Publishing `matchup_state` on `board.matchup` would remove the guess, as J8 suggested.
- **L2. "Final" comes 4 h after kickoff, about 55 minutes after the median game ends** (3 h 05). Rows say "Live", and the Wrap holds "Playing now" with no verdict until then. This is accepted in J2 (only 0.4% of games run past 4 h). Cosmetic.
- **L3. The model reads the wall clock several times in one build** (`model.py:1932, 1978, 1981, 1994, 2032`: `inp.now or datetime.now(...)` instead of `now_`). A game that kicks off or ends during a live build of several minutes can be "to come" on the rows and started in the odds. Replace them with `now_`.
- **L4. A K/DEF row counted from next week shows a bare "bye" when that week is his bye.** It doesn't say which week.
- **L5. Culture (repeats).**
  - The "decided" matchup suggestion ("Vs X: as good as won") repeats the hero's "As good as won" right under it.
  - "Wk 14" is printed on every K/DEF rest-of-season row.
  - A drop reads "0.1/wk from W14 · Wk 14 8.6": two week labels, and the second number doesn't change the drop call.

## One clock: survivors
None changes what the page shows today, except as noted.

| Where | What | Matters? |
|---|---|---|
| `build_board.py:52` `wrap_week` | `last + timedelta(hours=4) < now` (own 4 h, strict) | At exactly +4 h it disagrees with `roll_week` for one instant. Use `GC.game_over`. |
| `wrap_live.py:595-596` `frozen_week` | `last + SETTLE < now` (strict) | Same one-instant edge. |
| `trades.py:78` `LATE_HOURS = 3.5` | trade deadline = deadline week's last kickoff + 3 h 30 | The deadline suggestion expires 30 minutes before the clock's "final". Low. |
| `matrix.py:1299`, `backtest.py:75`, `dev/train_weekly.py:666` | `4 * 3600` / `hours=4` | Offline tools, as the audit listed. No. |
| `sim.py:73` `PROGRESS_HOURS = 37/12` | progress through a game, not "final" | Deliberate; checked below. |
| `waivers.py:185, 230, 299, 327`, `suggestions.py:204, 830, 972`, `ledger.py:93`, `wrap_live.py:689`, `features.py`, `fs_live.py`, `game_wx.py` | hand-written `ko <= now` | All use the same instant as `gameclock.kicked_off`. Consolidating them is tidy-up only. |
| `index.html:891, 896` | `4 * 3600000` | Only when a board has no `clock`. Fine. |

On the page, `Date.now()` is read only in `nowMs`. The other time comparisons are expiries (`expires_utc`, `ends_utc`) and the header's age.

## Regressions checked
- **`PROGRESS_HOURS` 3 h 05.** I re-ran `game_left_forms.py` on 2024–25 play-by-play (570 games, 10,233 player-games). 3 h 05 vs 3 h 30: MAE −8.0% (z −38); predicted ÷ actual points still to come 0.99 (3 h 30: 1.12); quantile score −8.5%. This matches the builder's table.
  - The live ranges are still too wide: 5.7% of outcomes fall below the 10th percentile and 4.2% above the 90th. They are better than before.
  - The live board's odds are sane: 99.7% with one starter (Pickens) left.
- **Suggestions lingering after their kickoff** (the reverse of D4). None found: lineup, late swap, close call and risk items expire at the earliest kickoff of the players they name, and K/DEF streams at their own kickoff.
  - "No moves needed this week" has no expiry. It is only stale on a board read after the roll.
- **Other teams' boards.** Same page code, timed by each board's own `clock`. The 30-hour notice is unchanged, and M1 was the real gap there.
- **Frozen Wrap.** A missing cache file or one from another week falls back to the finished wrap (`_freeze_read` checks the week).
  - On the fast-build path `live_wrap_inputs` and `attach` run as usual; CI saves `.cache` after every successful build.
  - H2 was the real problem.

## Tests are real
Each break was restored from git afterwards, then `__pycache__` was cleared.
- `gameclock` GAME_LENGTH set to 3 h 30: 12 failures in `test_gameclock`, `test_timing_model` and `test_wrap_live`.
- `kicked_off` changed from `>=` to `>`: 4 failures.
- Build side: target `this_week_played` forced False: the new waiver test fails.
- Page: the Best adds flag ignored, the frozen-cut rule off, and the as-of rule off: each new page test fails.

## Test runs
- `python3 scripts/dev/gate.py --no-numpy`: 93 modules, 2683 tests, OK (67 skipped).
- `python3 -m unittest tests.test_page tests.test_week_timing_page tests.test_wrap_live`:
  - before the fixes: 118 tests, **1 failure** (H1), 2 skipped;
  - after the fixes: 121 tests, 1 failure, 2 skipped. That failure was a break test aimed at the asterisk line I had just edited (`!r.gone` → `!played`, `tests/test_page.py:1824`). After updating it, that test passes; the other 120 passed in the full run.
