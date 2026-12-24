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

## 7. Verification (independent check, 24 Dec 2026, T3)

**Miss size and pick-right are unchanged by construction.** Board JSON before vs after on all 12 boards differs in 117
fields, all display-only: 45 new `qb_changes` keys (`effect` 15, of which 6 carry a word and 9 are null, `new_short`
15, `old_short` 15) and 72 `good_stashes` text fields (`reason` 60, `behind` 12); first written as 108, corrected in
section 8 and recounted in section 9. No projection, chance, lineup, bid or verdict differs.

**How the after-boards were made.** The saved boards (`rangek/boards_on/1..12.json`) are public boards. Script:
`/tmp/claude-0/s/411218860976/scratchpad/t3/replay.py`. For each board:
- each `qb_changes` row was re-made by the current `qb_changes.league_rows`, fed the qb_context team-week rebuilt from
  the saved row. `quality_delta` is team-level, taken from the owner's full board: PHI −0.222, ATL −0.342. The replay
  asserts that team, change, new, old, kind, mine and my_def match the saved row, and keeps only `effect`, `new_short`
  and `old_short`;
- `good_stashes` was re-named by the current `good_stash.name_leads`;
- the whole board then went through the current `display.public_board`.

The before-boards are the saved boards as they are. Before = caad8560's index.html; after = HEAD's.

A full rebuild was not run: an owner build takes about 10 minutes on this shared machine. One effect of that: the saved
public boards have no `quality_delta` for JAX and PIT, so those rows show names with no word. A fresh build fills
`effect` wherever qb_context has a delta.

Fixture `fx` is board 11 plus:
- a check row (NYJ: expect Fields, with an owned WR);
- a second owned Smith on PHI (shared surname);
- a +2% orange QB change chip on DeVonta Smith;
- a 36-character stash name with "Jr.".

Renders: Playwright, 12 boards plus `fx`, at 360x640 and 390x664, views week, waivers, startsit, trades, wrap, league,
keepers, future-weeks and about (`t3/count.mjs`).

### Counts, 12 boards × 2 sizes (fx excluded unless stated)

| Check | Before | After |
|---|---|---|
| QB-changes rows (incl. fx) | 36 | 36 |
| Rows with a forbidden word (Out, starts in last, depth chart, Sleeper lists, Your players, Your defence, faces, →) | 36 | 0 |
| Better/worse lines vs expected (mine + my_def on change rows; incl. fx) | 0 / 38 | 38 / 38 |
| Rows with a line-count mismatch | n/a | 0 |
| Same man on both sides | 0 | 0 |
| Check row (fx): text | "NYJ: Sleeper lists Taylor first; we expect Fields (6 starts in last 6) Your players: Garrett Wilson" | "NYJ: expect Fields", no lines |
| Start/Sit "lit green" (incl. fx) | 26 | 0 |
| Start/Sit "Spread and total are our estimate" | 0 | 0 |
| Sentences of that meaning behind ⓘ (index.html `note("Start/Sit", ...)`) | 0 | 1 |
| Good stashes rows (incl. fx) | 130 | 130 |
| ... number shown once | 0 | 130 |
| ... number on the name's line | 0 | 130 |
| ... height ≥ 44px | 130 | 130 |
| ... left and right padding > 0 (17px each after; 1px / 292-322px before) | 130 | 130 |
| ... divider between rows (rows 2+) | 0 / 104 | 104 / 104 |
| ... reads as his own backup | n/a | 0 (Brian Robinson Jr.: "Bijan Robinson's backup, if he sits") |
| Views with sideways scroll | 0 | 0 |
| JS errors | 0 | 0 |

### Sign source for every line (390x664; identical at 360x640)

| Board | Row | Line | Word / tone | Source | Chip | Row effect |
|---|---|---|---|---|---|---|
| 1 | JAX: Lawrence for Ewers | Tuten (RB) | - | none (no delta on saved board) | - | - |
| 1 | JAX: Lawrence for Ewers | Strange (TE) | - | none (no delta on saved board) | - | - |
| 2 | PIT: Howard for Rudolph | Warren (RB) | - | none (no delta on saved board) | - | - |
| 3 | PHI: McKee for Milton | Worse for Barkley (RB) | Worse / bad | row effect | - | worse |
| 4 | PIT: Howard for Rudolph | Bernard (WR) | - | none (no delta on saved board) | - | - |
| 7 | JAX: Lawrence for Ewers | Cameron (WR) | - | none (no delta on saved board) | - | - |
| 7 | PIT: Howard for Rudolph | Metcalf (WR) | - | none (no delta on saved board) | - | - |
| 8 | ATL: Jones for Dalton | Worse for Robinson (RB) | Worse / bad | row effect | - | worse |
| 8 | JAX: Lawrence for Ewers | Washington (WR) | - | none (no delta on saved board) | - | - |
| 8 | PHI: McKee for Milton | Better for your DEF (HOU) | Better / good | row effect | - | worse |
| 9 | JAX: Lawrence for Ewers | Meyers (WR) | - | none (no delta on saved board) | - | - |
| 10 | JAX: Lawrence for Ewers | Lawrence (QB) | - | none (owned QB, see fix) | - | - |
| 11 | PHI: McKee for Milton | Worse for Smith (WR) | Worse / bad | row effect | - | worse |
| 11 | ATL: Jones for Dalton | Better for your DEF (TB) | Better / good | row effect | - | worse |
| 12 | ATL: Jones for Dalton | Worse for London (WR) | Worse / bad | row effect | - | worse |
| 12 | PIT: Howard for Rudolph | Dowdle (RB) | - | none (no delta on saved board) | - | - |
| fx | PHI: McKee for Milton | Better for DeVonta Smith (WR) | Better / warn | chip (+2%, orange) | +2% meh | worse |
| fx | PHI: McKee for Milton | Worse for Jaylen Smith (TE) | Worse / bad | row effect | - | worse |
| fx | NYJ: expect Fields | (check row: no lines) | - | - | - | - |
| fx | ATL: Jones for Dalton | Better for your DEF (TB) | Better / good | row effect | - | worse |

No saved board has a QB change chip, so the chip path is exercised only by `fx` and the page test fixture.

### Text diff, 12 boards (`t3/textdiff.txt`, `t3/textdiff_summary.txt`)

Every changed line falls under a row of the table in section 1:
- QB rows (1-5);
- the Start/Sit note (6), now one sentence under ⓘ;
- Good stashes (8-9): the row splits name, position and reason onto separate lines;
- Keeper stashes (12-14);
- Keepers (15-17);
- Wrap (18);
- How this works notes, added or extended.

Tokens (numbers, times, percents, capitalised words) shown before and missing after, per view, across all 12 boards:
- QB first names, "Out", "Sleeper", and "5"/"6" from "starts in last 6": rows 1-2;
- "Open": the gamble note, row 16;
- "It's": the Start/Sit note, row 6.

No decision, number, name, deadline, chance or warning is missing outside the table. Odd rosters were also checked:
- shared surnames: Robinson stash vs lead; two owned Smiths in fx get full names;
- a long name (fx: number on its line, no sideways scroll);
- a check row (fx);
- boards with no QB rows (5, 6): no card.

Unknown listings and no-cover items are not touched by this round; their text is identical before and after.

Public boards: no `quality_delta` on any board. The qb row keys are the old ones plus `effect`, `new_short` and
`old_short`; mine[] and my_def carry no points or percent. The old reason strings (`note`, `text`, `why`, `source`)
are still in the JSON but no longer shown.

### Fixed (blocking)
- **An owned QB took the receivers' sign** (28cb6f29). `qb_changes.MINE` includes QB. With a delta, a man who just won
  the job would read "Worse for McKee (QB)", and an old starter benched for a better QB would read "Better for ...".
  Now an owned QB's line follows his own chip, else shows his name alone. The page fixture adds an owned QB ("Kilo
  (QB)", no "for Kilo").
- **The smoke test waited 30s for a QB-changes card that wasn't there** (b376e933). `page.textContent("#qb-changes").catch(...)`
  ran in light and dark on every board without the card, adding about 60s to each smoke run.
  `test_playoff_rules_are_load_bearing` then hit its 120s timeout: its broken-page run took 125s, against 65s at
  caad8560. The card is now read with `page.evaluate`, with no wait, and that run takes 66s. In the same commit,
  `goodStashCheck` puts the Good stashes fold back the way it found it.

### Tests (numpy hidden)
- Full offline gate (`gate.py --no-numpy`): 151 modules, 3808 tests, OK (89 skipped), in 586 s. The gate ran before
  28cb6f29 and b376e933, which change only index.html, test_page.py and smoke.mjs; those are covered by the next run.
- Browser smoke suites as CI runs them (`tests.test_page`, `tests.test_week_timing_page`), at HEAD b376e933, in 10
  shards: 115 tests, 0 failures, 2 skipped. Each run drives smoke.mjs in light and dark, with first-screen checks at
  360x640 and 390x664 where a test asks for them. The earlier run, before b376e933, had 1 error: the timeout above.
- `docs_check.py`: 0 missing.

### Mutations (`scripts/dev/mutate.py`, spec `t3/mut.py`): 5 of 5 caught
| id | Break | First failing test |
|---|---|---|
| M1 | QB reason line back under the head | test_page.Page.test_qb_changes_board |
| M2 | Start/Sit note back under the halves | test_page.Page.test_start_sit_flow |
| M3 | Good stashes number back in the sentence | test_waiver_tiers.Stashes.test_the_lead_is_named_by_short_names_and_the_number_stated_once |
| R1 | Round 1: Future weeks card back on This week | test_page.Page.test_auto_sub_board |
| R2 | Round 1: auto-sub "Kicks off · sub" meta line back | test_page.Page.test_auto_sub_board |

### Non-blocking, left
- No saved board has a QB change chip, so the chip path is tested on fixtures only.
- JAX and PIT lines show bare names on the replayed boards because the saved public boards have no delta. A fresh
  build should fill them; check the first live board.
- Kept, ask (new, 15): should an owned QB on a change row read "Better for <new QB>" because he won the job, and
  "Worse for <old QB>"? Today his line is his name alone unless he has a chip.
- The public `qb_changes` rows still carry the old reason strings (`note`, `text`, `why`, `source`), which the page no
  longer shows. They are kept for older pages and the ledger.

## 8. Project manager's review (24 Dec 2026)

Verdict: **PASS** on the pre-registered primary `kiss_round2` (idea `page_kiss_1224`), a pass/fail acceptance of
(a)-(f). `protocol.verdict` gives no verdict here: no projection, chance, lineup, bid or verdict changes, so miss
size (MAE) and pick-right on close pairs are the same before and after. No other variant was run. No switch was
touched (`data/blend_switch.json`, `data/own_switch.json` unchanged); nothing was pushed or merged.

Re-run at HEAD f5717108, numpy hidden:
- `python3 scripts/dev/gate.py --no-numpy`: 151 modules, 3808 tests, OK, 89 skipped (453 s). This run is after the
  two index.html / smoke fixes (28cb6f29, b376e933); section 7's run was before them.
- `tests.test_page` + `tests.test_week_timing_page` (the browser smoke suites): 115 tests, OK, 2 skipped (2866 s).
- `tests.test_qb_changes`, `tests.test_display`, `tests.test_waiver_tiers`: 86 tests, OK.
- `scripts/dev/docs_check.py`: missing lines and tokens 0.

Checked by reading: the QB-changes page code (sign from the player's own QB change chip, else the row's `effect`,
reversed for the DEF; an owned QB without a chip shows his name alone), `qb_changes.league_rows` (a word only, no
delta), the `note("Lineup", ...)` lines and `BACKLOG.md` (no diff since caad8560).

One count corrected. Recounting the board JSON diff from `t3/after_json` against `rangek/boards_on` gives **117**
differing fields, not 108: `effect` is a new key on all 15 QB rows (6 with a word, 9 null), `new_short` 15,
`old_short` 15, `good_stashes` `reason` 60 and `behind` 12. Section 7 counted only the 6 non-null `effect` values.
Every one of the 117 is display-only; the conclusion stands.

Not verified, for the first live build:
- No saved board has a QB change chip, so the chip-driven sign and colour were seen on fixtures only.
- 9 of the 38 effect lines (JAX, PIT) show a bare name, because the saved public boards carry no delta for those
  teams. Whether a fresh build fills them was not run (no full rebuild in this round).
- The slow full page suite takes about 48 minutes on this machine.

## 9. Round 3 (chief of staff review of round 2)

**Page-only, so miss size (MAE against actual fantasy points) and pick-right on close pairs are unchanged by
construction, and `protocol.verdict` / `protocol.season_check` give no verdict, pooled or by season (2026 included).**
Between round 2's boards and round 3's, board JSON differs in 16 fields on the 12 boards, all the play-caller note
text (`caller_changes[].note` 12, `players[].caller_note` 4). No projection, chance, lineup, bid or verdict differs.
The primary (`page_kiss_r3_1224` / `kiss_round3`, registered at dc8b6118 before any build) is pass/fail on (a)-(g).

**Result: PASS on (a)-(g), with one registered number that was wrong.** The spec expected "29 signed lines" from
"9 of 38 bare" in round 2. The recount of round 2's own output (`t3/out_after2/res.json`) is 38 lines over 12 boards
plus the fixture board at two sizes, of which 20 were bare names and 18 signed (12 on the 12 boards, 6 on the
fixture); the "9" was the number of QB rows with a null `effect`, not of bare lines. The substance of (a) holds: no
bare line, and every round 2 signed line is still there with its sign and colour (12 of 12).

### What changed and why

1. **QB changes: signed lines only** (`index.html` `qbEffLines`). A player with no Better/Worse word gets no line; a
   row whose owned players all lack a sign is its head alone ("JAX: Lawrence for Ewers"). This answers the owned-QB
   question: an owned QB without his own chip gets no line, never "Better/Worse for <QB>" from the row's word.
2. **Kept-ask decisions** (owner's rule: KISS, explanations behind ⓘ How this works):
   - #4 League fold "Each week on its own": the summary text "if you win or lose it, the rest open" is gone; the fold
     stays.
   - #5, #6 Trades, Get a pick: the FAAB-worth and pick-swap sentences and their fold "Why only these offers" left
     the view; each is one sentence under ⓘ Trades. `scripts/trades.py` and the JSON are unchanged.
   - #7 Play-caller research finding: out of the card, once under ⓘ Lineup as "New play caller research: ...".
   - #8 Opened row: "Our number still counts the earlier games." dropped (`caller_changes.note_for`).
   - #10 `keepers.surplus_basis`: out of "Teams with keepers to spare", once under ⓘ Keepers (the fallback sentence
     went with it).
   - Start/Sit under ⓘ: one sentence split into two (108 and 61 characters).
   - Kept as they are: #1 quips, #2 waiver schedule, #3, #9 hit rates, #11, #12, #13, #14.
3. **The public QB rows keep `note`, `text`, `why` and `source`** (15 rows on the 12 boards, all four present on
   each), although the page no longer shows them: the ledger and other readers may use them.
4. **Registry count fixed**: round 2's `board_json_diff` reads 117 (`effect` 15, `new_short` 15, `old_short` 15,
   `reason` 60, `behind` 12), recounted here from `rangek/boards_on` against `t3/after_json`; section 7 corrected.

One fix by the verifier (dafae381): the build step left three lines of `index.html` uncommitted (the pick-hunt notes
recorded at the top of `pickHuntCard`, and `surplus_basis` noted whether or not a seller is shown). They are what its
report described, and the committed version without them would not note the sentences on a board with no pick round
or no seller. Committed as found; all counts and test runs below are on that tree.

### Strings, before and after

| View | Before | After | Source file |
|---|---|---|---|
| This week, QB changes | A bare name under the head: "Tuten (RB)", "Strange (TE)", "Lawrence (QB)" (10 a size on the saved boards: JAX 6, PIT 4) | no line; the row is "JAX: Lawrence for Ewers" | `index.html` `qbEffLines` |
| This week, New play caller card | "After 26 changes since 2020, scoring and target shares didn't move on average, beyond a first-game bounce that faded within four games." | removed from the card; ⓘ Lineup: "New play caller research: After 26 changes since 2020, ..." | `index.html` (text from `caller_changes.HISTORY`) |
| This week, opened row and card | "New play caller (Shane Day, 2 games): roles can shift. Our number still counts the earlier games." | "New play caller (Shane Day, 2 games): roles can shift." | `scripts/caller_changes.py` `note_for` |
| Trades, Get a pick | Fold "Why only these offers" | removed | `index.html` `pickHuntCard` |
| Trades, Get a pick | "FAAB is worth about nothing to other teams this late by our values (no waiver pickup beats a roster by enough), so no FAAB offer clears their side; the offers use players." | moved, unchanged, to ⓘ Trades | `index.html` (text from `scripts/trades.py`) |
| Trades, Get a pick | "A pick swap must give them about chart value (the league trades picks near the chart); two of your later picks usually cost you more than the one you get." | moved, unchanged, to ⓘ Trades | `index.html` (text from `scripts/trades.py`) |
| Keepers, Teams with keepers to spare | "After the season a trade is valued on next-season terms only: a player counts his keeper value (points above replacement over the pick his round costs the team keeping him), a pick its chart value, FAAB 0 and rest-of-season points 0." | moved, unchanged, to ⓘ Keepers | `index.html` (text from `keepers.surplus_basis`) |
| Keepers, same fold, no `surplus_basis` | "A third keeper-worthy player can't be kept: he may be had for a pick after the season." (fallback) | removed | `index.html` |
| League, fold summary | "Each week on its own · if you win or lose it, the rest open" | "Each week on its own" | `index.html` |
| ⓘ Start/Sit | "The higher number, his chance to play times his healthy points in his next game still to play, is lit green; spread and total are our estimate until the lines are posted." | "The higher number, his chance to play times his healthy points in his next game still to play, is lit green." "Spread and total are our estimate until the lines are posted." | `index.html` |

### Counts, 12 boards × 2 sizes (360x640, 390x664), every fold opened

Before = `index.html` at 941db49f on `t3/after_json`; after = HEAD on the same boards with the one-sentence note
replayed into 16 fields. Tools and output: `/tmp/claude-0/s/411218860976/scratchpad/r3/pt/` (`count3.mjs`, `an.py`,
`out_before`, `out_after`). Views: week, waivers, startsit, trades, wrap, league, keepers, future-weeks, usage,
draft, about.

| Point | Check | Before | After |
|---|---|---|---|
| (a) | QB-changes rows | 30 | 30 |
| (a) | Effect lines | 32 | 12 |
| (a) | Lines starting "Better for " / "Worse for " | 12 (4 / 8) | 12 (4 / 8) |
| (a) | Bare-name lines | 20 | 0 |
| (a) | Signed lines whose text or chip colour changed | n/a | 0 (Better = `chip good`, Worse = `chip bad`) |
| (a) | Head-only rows | 0 | 18 (JAX: Lawrence for Ewers 10, PIT: Howard for Rudolph 8) |
| (a) | Rows without a head; same man on both sides | 0; 0 | 0; 0 |
| (b) | FAAB-worth sentence in #week/#waivers/#trades/#keepers | 22 | 0 |
| (b) | FAAB-worth sentence in How this works (11 boards carry it) | 0 | 22 = once a board and size |
| (b) | Pick-swap sentence in the four views | 24 | 0 |
| (b) | Pick-swap sentence in How this works (12 boards) | 0 | 24 = once each |
| (b) | Play-caller finding in the four views | 24 | 0 |
| (b) | Play-caller finding in How this works (12 boards) | 0 | 24 = once each |
| (b) | Keepers `surplus_basis` in the four views | 24 | 0 |
| (b) | Keepers `surplus_basis` in How this works (12 boards) | 0 | 24 = once each |
| (b) | Any of the four in the other six views | 0 | 0 |
| (c) | "Our number still counts the earlier games" on the page | 8 | 0 |
| (c) | "...: roles can shift." ending the note | 0 | 8 (4 boards show the note) |
| (c) | The same in board JSON (`note` 12, `caller_note` 4) | 16 | 0 |
| (d) | Fold "Each week on its own" present; opens | 16; 16 | 16; 16 (8 boards have the fold, as before) |
| (d) | "if you win or lose it, the rest open" | 16 | 0 |
| (e) | ⓘ Start/Sit: two sentences, each ≤ 140 characters | 0 of 12 | 12 of 12 (108 and 61) |
| (f) | Lines of text removed outside the strings above (390x664, all 11 views) | n/a | 0 |
| (f) | "Display only: our numbers don't change" | 24 | 24 |
| (f) | Public QB rows carrying note / text / why / source (JSON) | 15 / 15 / 15 / 15 | 15 / 15 / 15 / 15 |
| (g) | JS errors; views with sideways scroll | 0; 0 | 0; 0 |
| (g) | Controls under 44px (button, select, summary, input, link buttons; same loose probe both sides) | 36 | 36 (unchanged; the smoke test's own 44px rule is the gate) |

(f) is shown by a line-by-line diff of every view's text: the only lines removed are the bare names, the four method
sentences, "Why only these offers", the fold summary, the old Start/Sit sentence and the two-sentence note; the only
lines added are the moved sentences and the new Start/Sit line in How this works and the one-sentence note. So the
quips, waiver schedule, Wrap control line, hit rates, empty states and weak-stream warning are text-identical.

(g) lost facts (numbers, names, times, percents shown before and missing after, per view), all inside the named
strings, no exception: week "26", "2020", "After" (the finding), "Our" (second sentence), and the ten bare names with
their positions; trades "FAAB", "Why"; keepers "After", "FAAB", "0" (twice a board: "FAAB 0", "points 0").

### Deliberate breaks: 5 of 5 caught

Run on a copy of HEAD (`git archive`), so the worktree was never changed; each ran only the named test.

| Break | Test that fails |
|---|---|
| A bare-name QB effect line put back | `tests.test_page.Page.test_qb_changes_board` (smoke [qb changes]) |
| Pick-hunt method sentences rendered in Trades | `tests.test_page.Page.test_pick_hunt_board` (smoke [pick hunt]) |
| `surplus_basis` rendered in Keepers | `tests.test_page.Page.test_matchup_board` (smoke [matchup + league]) |
| Play-caller finding rendered in the card | `tests.test_page.Page.test_caller_changes_alert_and_notes` (smoke [caller alert]) |
| The old second play-caller sentence | `tests.test_caller_changes` (2 of 24 fail) |

### Tests (numpy hidden, run once at dafae381's tree)

- `scripts/dev/gate.py --no-numpy`: 151 modules, 3808 tests, 89 skipped, 0 failures, 631 s.
- `tests.test_page` + `tests.test_week_timing_page`: 2 modules, 115 tests, 2 skipped, 0 failures, 2958 s.
- `scripts/dev/docs_check.py`: 0 missing lines and tokens.
- Diff read (`git diff 941db49f..HEAD`): `index.html`, `scripts/caller_changes.py` (the note string and its
  docstring only), tests, CLAUDE.md, `reports/rules_detail.md`. No model or decision code; `scripts/trades.py`,
  `scripts/keepers.py`, `scripts/qb_changes.py`, `BACKLOG.md`, `data/blend_switch.json`, `data/own_switch.json` and
  the Lineup info note are untouched.

### Not verified

- No board was rebuilt. The after-boards are round 2's boards with the new note replayed into 16 fields; a fresh
  build would show the one-sentence note from `caller_changes.note_for` (covered by `tests.test_caller_changes`).
- All 12 signed lines on the saved boards take their sign from the row's `effect` word. A sign from a player's own
  chip, the DEF's reversed sign and an owned QB with his own chip exist only on test fixtures.
- JAX and PIT are head-only because the saved public boards carry no delta for those rows; a fresh build may sign them.
- The fixture board (`fx`) was not re-rendered here; the page suite covers its cases.
- Off season, the keeper basis sits in three JSON blocks at once; "once in How this works" then rests on `noteOnce`
  and was checked only as far as these in-season boards go (`surplus_basis` and `keeper_market.basis` are equal and
  appear once).
- The 44px count above is a loose probe, equal before and after; it is not the smoke test's rule.

## 10. Project manager's review of round 3 (24 Dec 2026)

**Verdict: the pre-registered primary (`page_kiss_r3_1224` / `kiss_round3`, registered at dc8b6118 before the page
changed) PASSES (a)-(g). Miss size (MAE against actual fantasy points) and pick-right on close pairs are unchanged
by construction: no projection, chance, lineup, bid or verdict in board JSON differs, so `protocol.verdict` and
`protocol.season_check` have nothing to score, pooled or for any season (2026 included).** One variant, no other run.
No switch was added; `data/blend_switch.json` and `data/own_switch.json` are untouched (the owner's settings).

Checked against the files at c815a3da:

| Claim | Check | Result |
|---|---|---|
| Registered before the build | `git log`: dc8b6118 precedes 25192e5c; registry has register then result for all three ideas | holds |
| Signed QB lines only | `index.html` `qbEffLines` returns "" without a sign; an owned QB without his chip returns no sign | holds |
| Method sentences behind ⓘ once | `noteOnce` in `pickHuntCard`, `renderKeepers`, the play-caller card; Keepers and Trades render before How this works (`index.html` about line 1091-1099), so the joined Trades line drops what is already noted | holds |
| One-sentence play-caller note | `caller_changes.note_for`; the old sentence is left only in the smoke test's check | holds |
| League fold, Start/Sit | both `fold("Each week on its own", "", ...)`; Start/Sit note is two sentences | holds |
| Untouched | no diff since 941db49f in `BACKLOG.md`, `data/`, `scripts/trades.py`, `scripts/keepers.py`, `scripts/qb_changes.py` | holds |
| Targeted tests, numpy hidden (re-run) | `tests.test_qb_changes`, `test_caller_changes`, `test_display`, `test_protocol`: 111 tests, 4 skipped, OK | pass |
| Round 3 page tests (re-run) | the five `tests.test_page.Page` tests with the deliberate breaks: 5 OK, 168 s | pass |
| `docs_check` (re-run) | 0 missing lines and tokens | pass |

Not re-run here (the verifier's single run stands): the full `gate.py --no-numpy` (151 modules, 3808 tests, 0
failures) and the full page suites (115 tests, 0 failures); the 12-board counts in section 9.

Open, for the chief of staff:

- The registered "29 signed lines" was a miscount (12 signed lines on the 12 boards; 0 bare). The pass is on the
  rule, not that number.
- No board was rebuilt. On the saved boards JAX and PIT are head-only rows (18 of 30 rows over both sizes), and
  chip-driven signs, the DEF's reversed sign and an owned QB with his own chip are covered by fixtures only. Look at
  the first live build's QB changes card.
- Off season the keeper basis sits in three JSON blocks; "once in How this works" then rests on `noteOnce` and has
  no off-season board behind it.
- The moved pick-swap sentence is over 140 characters; it sits in How this works, where the cap is not applied.
