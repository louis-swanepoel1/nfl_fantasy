# Page KISS sweep, 24 Dec 2026 (round 2 of the page trims)

The owner's messages on 24 Dec 2026: "Check the site and fix based on my previous two ui messages". The two messages were:
state a thing once, and remove explanations ("KISS: keep it simple stupid"). Also "Good stashes spacing is wrong", and
the QB changes block: "remove all the explanations. Just list what the projected affect is".
Pre-registration: `reports/registry/page_trim_20261224.jsonl`, idea `page_kiss_1224`, primary `kiss_round2` (a980462c).

This is a page-only change. No projection, chance, lineup, bid or verdict in the board JSON changes. The script changes
are display-only:
- `qb_changes` rows gain `effect`, `new_short` and `old_short` (25d80bad).
- `good_stashes` changes `reason` and `behind` (715bb3ff).

Replaying `good_stash.name_leads` on the 12 saved boards plus the owner's full board changes only 65 `reason` fields
and 13 `behind` fields. Nothing else differs. The diff is in
`/tmp/claude-0/s/411218860976/scratchpad/pagekiss/stash_diff.txt`.

## 1. Every removed or shortened string

"Where it lives now": "ⓘ X" means the `note("X", ...)` text under How this works.

| # | View | Card | Before | After | Where the meaning lives now |
|---|---|---|---|---|---|
| 1 | This week | QB changes | "PHI: Joe Milton III → Tanner McKee" (full names, arrow) | "PHI: McKee for Milton" | Same fact, short names (`new_short`/`old_short`) |
| 2 | This week | QB changes | Reason line under the head, e.g. "Milton Out; 0 starts in last 6" / "depth chart; 0 starts in last 6; Sleeper lists Dalton next" | removed | Not shown (owner: "remove all the explanations"). Sleeper shows the listing. |
| 3 | This week | QB changes | "Your players: DeVonta Smith" | "Worse for Smith (WR)" (one line per owned player; sign from his QB change chip, else the row's `effect`) | The line itself |
| 4 | This week | QB changes | "Your defence: TB faces Jones (new QB)" | "Better for your DEF (TB)" | The line itself |
| 5 | This week | QB changes | Check row: "Sleeper lists X first; we expect Y" | "TEAM: expect Y" | Same fact, no reason |
| 6 | Start/Sit | under the two halves | "Week 16: the higher number is lit green. It's his chance to play times his healthy points." | removed | ⓘ Start/Sit (one sentence) |
| 7 | Start/Sit | under the two halves | "Spread and total are our estimate until the lines are posted." | removed | ⓘ Start/Sit (same sentence, after a semicolon) |
| 8 | Waivers | Good stashes | "Charbonnet's backup: 15.3 a week if he sits" above a "15.3" on its own line | "SEA · Charbonnet's backup, if he sits", with 15.3 once, on the name's line | The big number |
| 9 | Waivers | Good stashes | "Robinson's backup: 12.3 a week if he sits" (under Brian Robinson Jr.; the lead is Bijan Robinson) | "ATL · Bijan Robinson's backup, if he sits" | The lead is named by `suggestions.short_names` |
| 10 | Waivers | Good stashes (page fallback when a row has no reason) | "Behind <behind>" | "<behind>'s backup, if he sits" | Same as the source wording |
| 12 | Waivers | Keeper stashes intro | "Last waiver run Mon, 04 Jan, 17:00 SAST (Week 17); he must be on your roster when the season ends." | "Last waiver run Mon, 04 Jan, 17:00 SAST (Week 17)." | ⓘ Keeper stashes: "...claims run daily to Week 17, and he must be on your roster when the season ends." |
| 13 | Waivers | Keeper stashes row (opened, cheap kind) | "A cheap option: a late pick, a long shot that costs little." | "A cheap option." | ⓘ Keeper stashes: "a cheap option is a 7th or later, a long shot that costs little" (already there) |
| 14 | Waivers | Keeper stashes row (opened) | "Drop Ladd McConkey: 0.0 lineup pts this season, no change to your title or last-place odds." (the name is already in the row's line "· drop Ladd McConkey") | "The drop costs 0.0 lineup pts this season, no change to your title or last-place odds." | The name stays once, in the row's line |
| 15 | Keepers | Your candidates row (opened) | "On the mean −29 over the pick; the option (his upside if he beats it, else nothing) is 23.0." | "On the mean −29 over the pick; the option is 23.0." | ⓘ Keepers: "his upside if he beats it, nothing if he doesn't" (already there) |
| 16 | Keepers | Gamble on / Long shots (N) | The JSON `keepers.gamble_note`: "A long-shot list, not advice to keep: late-round keeps (a 7th or later), mostly unlikely to beat the pick, but a hit costs little. Open when fewer than 2 of your players are possible keepers, folded otherwise. Free agents keep at their draft round less one, or a 7th undrafted; a few games make a shaky projection." (page fallback: "A long-shot list: late-round keeps whose odds of beating the pick are small, but a hit costs little.") | removed (the page no longer shows it; the JSON field stays) | ⓘ Keepers (Gamble on note), extended with "mostly unlikely to beat the pick, but a hit costs little. Free agents keep at their draft round less one, or a 7th undrafted; a few games make a shaky projection." |
| 17 | Keepers | Teams with keepers to spare (fold) | "... A pick is named only where a fair offer gains you something." | removed (the `surplus_basis` text before it stays) | ⓘ Keepers: "Teams with keepers to spare: a pick is named only where a fair offer gains you something." |
| 18 | Wrap | Model check, model ideas | "Up to ~14.7% better if half of it were fixed (a ceiling, not a measurement)." | "Up to ~14.7% better if half of it were fixed." | ⓘ Wrap: "Model ideas: "Up to N% better if half of it were fixed" is a ceiling, not a measurement." |

Counts:
- The previous worker's QB-changes and Start/Sit strings: rows 1-7.
- This worker's strings: rows 8-18, with no row 11 (it was reverted, see Kept, ask 13). Removed outright: 2 (rows 16
  and 17). Shortened: 8.
- Kept, ask: 14 (section 2).

Check on boards 11, 8 and 1: every number, capitalised word, time and percent on the 11 views before and after was
compared (`lost.py`, below). Each token lost is in this table:
- the QB rows' first names, "Out", "Sleeper", "Your" and "0/5/6 starts";
- the second copy of each Good stashes number;
- the repeated drop name in Keeper stashes;
- "2", "7", "Free" and "Open" from the gamble note.

No decision, number, name, deadline, chance or warning is lost otherwise. No card, control or feature is removed.

## 2. Kept, ask

Each of these was left in place. The reason it might go is given after the string.

1. Waivers and This week, the quips (`QUIPS` in index.html, e.g. "18 gambles listed. Gamble on the ones you can explain
   to your group chat.", "A win is a win. Don't tell the other side what the bench scored."). They are a feature, but
   they add words, not facts.
2. Waivers, Waiver schedule: "Runs Wed, Thu, Fri, Sat, Sun at 07:00 Pacific. Dropped players wait 1 day on waivers." It
   describes Sleeper's settings ("never explain Sleeper"), but it also gives the run days.
3. Wrap, Challengers: "Control (no change): 0.00% ± 0.00% ...: the comparison is sound." The clause explains a method,
   but its failure form is a warning.
4. League: the fold "Each week on its own" has the summary "if you win or lose it, the rest open". This restates what
   the fold is.
5. Trades, Find a trade player (JSON, `scripts/trades.py`): "FAAB is worth about nothing to other teams this late by
   our values (...), so no FAAB offer clears their side; the offers use players." This explains a method.
6. Trades, Find a trade player (JSON, `scripts/trades.py`): "A pick swap must give them about chart value (the league
   trades picks near the chart); two of your later picks usually cost you more than the one you get." This explains a
   method.
7. This week, Play-caller changes (JSON, `scripts/caller_changes.py`): "After 26 changes since 2020, scoring and
   target shares didn't move on average, beyond a first-game bounce that faded within four games." This is a research
   finding, not a fact about this week.
8. This week, opened row (JSON): "New play caller (Shane Day, 2 games): roles can shift. Our number still counts the
   earlier games." The second sentence is a method.
9. Waivers, Players to gamble on (JSON, `scripts/spikes.py`): "Players with this sign beat their level over the next 4
   games 66% of the time" and "Key starters listed Questionable missed 20% of the time. Their best free-agent backup
   was ...". These are hit rates, which CLAUDE.md asks for ("with reasons and hit rates"), but they are long.
10. Keepers, Teams with keepers to spare (JSON `keepers.surplus_basis`): "After the season a trade is valued on
    next-season terms only: ...". This explains a method.
11. Keepers, empty state: "Nobody on your roster can be kept: first-rounders, kickers, defenses and players kept two
    seasons in a row can't be." This is an empty-state message with a reason.
12. Trades, analyser empty state: "Pick the team that offered, then tap what each side sends." This is an instruction,
    but it is the empty state.
13. This week, Play-caller changes (opened item): "Display only: our numbers don't change." The meaning is already
    under ⓘ ("Our numbers don't move for it"). It was removed and then restored, because CLAUDE.md requires it: "The
    smoke test fails on ... a missing "our numbers don't change"". The smoke test failed on it. Dropping it needs the
    owner's word and a CLAUDE.md change.
14. Waivers, Defense: "Weak stream year: 42% of 26 beat the defense replaced (-0.02/wk), 76% in 2025. Stream only on
    a clear edge." This is a warning with numbers; kept.

Also kept, as the brief asks:
- the asterisk line in an opened row;
- effect chips;
- schedule tags;
- `inp.warnings`, the stale-board and "check Sleeper" lines;
- How this works, in full.

## 3. Good stashes measurements

Boards 11, 8 and 1 were measured with Playwright, before (a980462c) and after.

Terms:
- Padding: the name's left edge minus the card's left edge, and the card's right edge minus the number's right edge.
  Both include the card's 1px border.
- y: the offset from the row's top.

| Size | | Left pad | Right pad | Row height | Name y | Number y | Number on name's line | Number shown | Divider |
|---|---|---|---|---|---|---|---|---|---|
| 360x640 | before | 1px | 292px | 66px | 0 | 44 | no | 2x | none |
| 360x640 | after | 17px | 17px | 61-62px (80px when the line wraps) | 10-11 | 10-11 | yes | 1x | 1px from row 2 on |
| 390x664 | before | 1px | 322px | 66px | 0 | 44 | no | 2x | none |
| 390x664 | after | 17px | 17px | 61-62px | 10-11 | 10-11 | yes | 1x | 1px from row 2 on |

Cause: the rows were bare `div.row` elements inside `.list`, which has a −16px margin to bleed full width. Only
`details.row > summary` and `.row.static` carry the 16px padding and the grid. The fix:
- The rows are now `div.row.static.noslot`, the existing layout.
- Three CSS lines are added: the no-slot grid, the divider, and two settings for wrapping. The line wraps instead of
  cutting off the lead's name, and the number stays at the top, on the name's line.

Long name: a name of 36 characters with a suffix (a fixture) is cut with an ellipsis. The number stays on its line,
there is no sideways scroll, and the row is 61px tall.

The other Waivers lists all measured 17px on each side at both sizes:
- Keeper stashes (`details.row`): rows 79px, 1px dividers.
- Players to gamble on: rows 61px, 1px dividers.

Both state each number once, and neither was changed, apart from rows 13 and 14 of section 1. Stash for next week has
no rows on any saved board. Its `gbrow` layout has its own `var(--s2) var(--s3)` padding and 44px rows inside the
bordered `.goforit` box, and was not changed.

Shared surnames: the lead is named by `suggestions.short_names` over every name the card shows (the stashes and their
leads), exactly as it returns: the last name, or first and last when two of those names share it. Example on the
owner's board: "Bijan Robinson's backup, if he sits" under Brian Robinson Jr. That is 35 characters, so there was no
need to fall back to the first name alone. `behind` carries the same form.

## 4. Reproduce the text dumps

All paths are under `/tmp/claude-0/s/411218860976/scratchpad/pagekiss/`:
- `site_before/{11,8,1}/` holds index.html at a980462c and `rangek/boards_on/{id}.json` (public boards) as
  `data/board.json`.
- `site_after/{11,8,1}/` holds this branch's index.html and `boards_after/{id}.json`, which is the same board with
  `replay_stash.py` applied.
- `python3 replay_stash.py boards_after` (run from the worktree) rewrites `good_stashes` with `name_leads` and prints
  every changed field.
- `node dump.mjs site_before before` and `node dump.mjs site_after after` write `{board}_{view}.txt` for these views:
  week, waivers, startsit, trades, wrap, league, keepers, future-weeks, usage, draft and about. The dump is taken at
  390x664 with every `<details>` opened. It also writes `good_stashes.json`, the measurements at 360x640 and 390x664.
- `python3 lost.py` lists every number, name, time and percent shown before and missing after, by board and view.
- `node rowpad.mjs site_after` measures the padding of the other Waivers lists.

## 5. For the docs task

CLAUDE.md (Page, Good stashes) and `reports/rules_detail.md` still give the old reason example: "Irving's backup: 14.1 a
week if he sits". The new wording is "Irving's backup, if he sits", and the lead is named by `short_names`. This worker
does not touch either file (task 5 does).

## 6. Tests run (numpy hidden)

- `tests.test_waiver_tiers`, `tests.test_ledger_wide` and `tests.test_derived_r6`: 90 ran, all OK. This includes the
  new `test_the_lead_is_named_by_short_names_and_the_number_stated_once`.
- `tests.test_page`: 6 tests run (good stashes, keeper stashes, the gamble list, caller changes, the keeper mark).
  All pass after the play-caller revert. Before that revert, `test_caller_changes_alert_and_notes` failed on the
  removed "our numbers don't change".
- Breaks that fail the smoke test (inside `test_good_stashes_render`):
  - the old line with the number ("states its number");
  - "Robinson's backup" under Brian Robinson Jr. ("names himself as the lead");
  - the old flush markup ("off the name's line").
- Smoke test on the saved boards 11, 8 and 1 with `{"firstScreen": {}}` at 360x640 and 390x664: no Good stashes
  failure and no JS error. Each board fails only "0 of N suggestions show with no 'more' control". The previous
  worker's index.html (d8920566) gives the same failure on the same board, so it does not come from this change.
  The suggestions on these saved boards are past their time.
- The full gate was not run here; task 3 runs it.
