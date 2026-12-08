# Week timing audit: J4, J6, J7 built (8 Dec 2026)

Three small build-side fixes from `reports/week_timing_audit.md`. The clock is `scripts/gameclock.py` (4 h games); `now` is always passed in.

## J4: `scripts/spikes.py` (D7, Players to gamble on)

**Rule.** A free agent whose game this week has kicked off has no "This week" value. The row says which week counts now. Once his game is final, the triggers that are about that game (`mate_out`, `new_qb`) no longer apply; a row left with no trigger is dropped, and a row with a lasting trigger (snap or usage step-up, trending) stays without the this-week reasons. While the game is under way the reasons are still told, only the tile goes.

**API.** `spikes.rank(cands, n=MAX_ROWS, now=None)`. `spikes.candidate(..., week=None, kickoff=None)`: `kickoff` is his game's kickoff in the board week (datetime or ISO string; None on a bye); without it `availability.kickoff_utc` stands in. The candidate now also holds `week`, `kickoff_utc` and `weekly` (his rest-of-season weekly values).

**Keys added on every spike row** (nothing removed; the names match J3's):
- `this_week_played`: true or false from the clock; `null` when `now` was not passed (unknown; nothing else changes then).
- `value_from_week` / `value_from`: this week and this week's number while he hasn't played; after kickoff, the first later week with a number in `ros.weekly` (a bye is skipped; `null`, `null` when none).
- `kickoff_utc`: his game this week, so the page can gate a stale board itself.
- Changed content: `this_week` is `null` once his game has kicked off.

Example (Fant-type row, week 13, kickoff 18:00Z, weekly {13: 2.5, 14: 7.4}):
- before kickoff: `this_week 2.5, this_week_played false, value_from_week 13, value_from 2.5`
- live or final: `this_week null, this_week_played true, value_from_week 14, value_from 7.4`
- final with only a teammate-out reason: no row.

**Wiring still to do (waivers.py was off limits):** in `waivers.py` (~line 2826) pass `week=wk, kickoff=(ctx.cur.games.get((prof["team"], wk)) or {}).get("kickoff")` to `spikes.candidate` and `now=now` to `spikes.rank(cands, now=now)`. Until then rows carry `this_week_played: null` and the kickoff from `availability` (claim-week kickoff, which is this week's game while any of this week's games are still to come).

**Page job reads:** `this_week_played` (hide the "This week" tile; show "From Week {value_from_week}: {value_from}" instead), `value_from_week`, `value_from`.

**Tests** (`tests/test_week_timing_j467.py`, `SpikesClock`, 7): kickoff - 1 s, kickoff, kickoff + 4 h - 1 s, kickoff + 4 h; final drops a this-week-only row (mate out and new QB); a lasting reason survives without the this-week text and key mate; JSON str week keys, no later week, a bye week skipped; bye and no clock; `candidate` inputs. Breaks checked and restored: `this_week` not nulled (3 fail), this-week triggers kept after final (2), `value_from` always this week (3).

## J6: `scripts/coming.py` (D9, Coming weeks)

**Rule.** The block starts at the next week once Week N is locked or over: every one of my starters who has a game has kicked off (`locked`), or the week's last game is final (`over`, from `board.clock.kickoffs`, else my players' kickoffs). In the partial case (some starters have played, some are to come) the week stays, because a pickup can still cover a starter whose game is to come; the row says so.

**API.** `coming.coming_block(board, at=None)`. The clock `at` defaults to `board.clock.built`, else `generated_at` (at build time the clock isn't on the board yet, `generated_at` is the build's now). It is `at`, not `now`, because `now` was already the board's week inside the function. New `coming.week_state(board, at)`.

**Keys added on `board.coming`:** `from_week` (first week listed), `skipped` (`{"week": 13, "why": "Week 13: every starter's game has kicked off, so the lineup is locked"}` or `"Week 13 is over"`; `null` when nothing skipped). `weeks` no longer holds the skipped week. On the current week's row in the partial case: `partial: true` and `note`, e.g. "1 of your 2 starters have played; Week 13 still counts for the 1 to come". `summary` is built from the weeks that remain. Weeks 15 to 17 opponents are unchanged.

**Page job reads:** `weeks` (the first entry may not be the board's week), `skipped` if it wants a line, `partial`/`note` on the first row. Nothing in `model.py` has to change.

**Tests** (`ComingStart`, 6): before any kickoff week 13 is first with "no spare at TE"; partial (note text); all starters kicked off starts at 14 and `skipped` is set; `board.clock.built` beats `generated_at` and an explicit `at` beats both; week over by the clock with starters on bye (3 h in: still 13); no clock at all unchanged. Breaks checked and restored: no skip (3), skip on over only (2), locked on any starter (1), no partial row (1).

## J7: `scripts/grade_ledger.py`

`FINAL_AFTER` is gone; a game is graded when `gameclock.game_over(kickoff, now)` (kickoff + 4 h, inclusive, as before: was `now < ko + 4h` pending, so the same instant). `ci_gate.py` untouched. Test `test_a_game_is_graded_when_final_on_the_shared_clock` in `tests/test_ledger.py` (4 h before, 3 h 59 m 30 s in, exactly 4 h). Break checked (half length: fails).

## Gate and files

`.github/workflows/board.yml`: `tests.test_week_timing_j467` added to `OFFLINE_TESTS`. Existing tests asserting the old behaviour: none needed changing (gate: 90 modules, 2600 tests, OK, 67 skipped, numpy hidden).
