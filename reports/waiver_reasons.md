# Waiver reasons (1 Jan 2027, branch claude/waiver-reasons)

Owner, 1 Jan 2027, on Brown's Recovery Centre's Waivers screenshot in Week 17: "How is this a suggested waiver? This player would not start, would he? If he would, state that as the reason. Every waiver needs a reason. If no reason, it's a "gamble". Also, no more weeks after this one."

Pre-registered before any scoring: `reports/registry/waiver_reasons_20270101.jsonl` (idea `waiver_reasons`, primary `reason_gate`, diagnostic `reason_mix`). Plan: `reports/runs/waiver-reasons/r1-plan.json`.

## What changed

- **One reason function** (Task 1, `scripts/waivers.py`): `waivers.add_reason(row, final_week, week, last, cover)` returns `{kind, text, to}`. It reads only fields the row already has. The kinds are:
  - `start_now`: "Starts at WR over Waddle", or "Fills the empty TE";
  - `start_week`, `bye_cover`, `absence_cover`: "Starts Week 16 over Kupp", "Covers Olave's bye Week 16", "Fills in for Nacua, out Week 16";
  - `auto_sub`: "Covers Smith (40% to play)";
  - `keeper`: "Keeper: rd 10";
  - `block`: "Blocks Daybreakers";
  - `gamble`: "Gamble".

  The reason is on targets, second looks, plan steps, `not_needed`, stashes, blocks and K/DEF stream and pivot rows. A gamble is never a Best add, a plan claim or a claim suggestion. It is published under `waivers.gamble` (at most 6). `waivers.final_week` means no fantasy week follows this one (the week is `waivers.last_week`).
- **Claim words** (`scripts/suggestions.py`):
  - The claim leads with the reason: "Claim Turpin for $1 to start over Waddle; drop Price".
  - A switch whose reason names its own drop reads "Claim Bills for $2 to replace Bengals". It was "to start over and drop Bengals".
  - Once his game has kicked off, a reason that holds only this week is dropped. So the later claim no longer says he starts over anyone now ("Claim Turpin for $1, drop Price").
  - In the final week the words say this week only.
- **Page** (`index.html`, Waivers view only):
  - Every row leads with the reason, then the numbers. Best adds: "Starts at RB over Hampton · +4.7 this week · Wed 17:07" (was "RB ATL · +4.7/wk · Wed 17:07"). The tap's first line now gives position and team ("RB ATL · starts W17 · Bid $2").
  - Your moves steps have a reason line ("Starts at DEF over Bengals · +4.0 this week").
  - Stash for next week: "Covers Olave's bye Week 16, +3.5". Block moves: "Blocks Daybreakers. Bid $1, drop X.".
  - Each K/DEF table row starts with its reason ("Starts at DEF over Bengals · vs MIA · waivers", or "Gamble · vs DAL · waivers").
  - Once a row's game kicks off, a reason that holds only this week (starts now, auto-sub cover, block) reads "Kicked off" (page `leadReason`).
  - Gambles render under Players to gamble on, labelled Gamble, with bid and drop on tap and no gain. The section shows even when gambles are its only rows. A gamble that is also a role-change row gets the label on that row instead.
- **The final week on the page:**
  - Gains read " this week" and drops read this week's number.
  - There is no Rest of season/wk or Playoff avg tile, and no bye/playoffs line.
  - The rest-of-season K/DEF table, its ROS column and the Yours ROS/Playoffs marks are gone, as are the Second look and Pushed-down-by-returns folds.
  - A kicked-off add or step is gone. Nothing says "Moves below are for later weeks".
  - The two "a week" dry lines say "this week". The keeper-stash drop cost uses the title and last-place words.
- **No number changed.** On the 12 boards (below), the only fields that differ are `add_reason`, `final_week`, `gamble` and text: suggestions' text, why and after_kickoff, the plan's step why and skipped lines, K/DEF advice and the stream record. MAE and pick-right on close pairs are unchanged (delta exactly 0). Nothing is refitted, so seeds and `protocol.verdict` don't apply.

## Before / after (12 boards, one frozen Week 17 snapshot, clock 2026-12-29T16:00Z, final week)

Before is a clean checkout of 8299ba61; after is a clean checkout of the branch. The page was rendered with the clock fixed at 2026-12-29T17:00Z and every fold opened.

**Later-week words** (/\/wk|a week|rest of season|playoff|W1[89]|Week 1[89]/i in the rendered Waivers view with its suggestions):

| Board | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Before | 52 | 66 | 93 | 71 | 71 | 83 | 55 | 52 | 66 | 53 | 54 | 71 |
| After | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

No JS errors, and no text over 140 characters (`boards.py texts`: 184 texts, 0 over).

Rendered Waivers lines changed (before only / after only) on the other 10 boards:

| Board | 1 | 2 | 3 | 5 | 6 | 7 | 8 | 9 | 10 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|
| Before only | 56 | 65 | 81 | 67 | 72 | 58 | 57 | 64 | 57 | 67 |
| After only | 27 | 35 | 48 | 38 | 43 | 30 | 28 | 35 | 29 | 38 |

Most of these are removed ROS, playoff and /wk marks.

### Roster 4 (Brown's Recovery Centre)

Suggestion:
- Before: "Claim Bills for $2, drop Bengals" — "Starts now, +4.0 this week, +4.3 a week rest of season, likely winning bid $1."
- After: "Claim Bills for $2 to replace Bengals" — "+4.0 this week, likely winning bid $1."

Best adds:
- Before:
  - "Brian Robinson Jr. · RB ATL · +4.7/wk · Wed 17:07 · $2 Claim"
  - "Bills · DEF BUF · +4.3/wk · Wed 17:07 · $2 Claim (move #2)"
- After:
  - "Brian Robinson Jr. · Starts at RB over Hampton · +4.7 this week · Wed 17:07 · $2 Claim"
  - "Bills · Starts at DEF over Bengals · +4.0 this week · Wed 17:07 · $2 Claim (move #2)"
- His tap: before "Over Hampton · starts W17 · Bid $2"; after "RB ATL · starts W17 · Bid $2". The Rest of season/wk and Playoff avg tiles are gone.
- Drop: before "Drop Dohnte Meyers 8.9/wk"; after "Drop Dohnte Meyers 8.7 this wk".

Your moves:
- Before:
  - "Claim Bills DEF BUF · drop Bengals · +4.0 this week · +4.3/wk rest of season"
  - Why: "Rest of season 12.5 a week vs 8.2 for Bengals (playoffs 12.5 vs 8.2). …"
  - "… Moves below are for later weeks."
- After:
  - "Claim Bills DEF BUF · Starts at DEF over Bengals · +4.0 this week · drop Bengals"
  - Why: "This week 12.5 vs 8.2 for Bengals. …"
  - No later-weeks line.
- The fallback: before "Steelers … +1.4 this week · +1.8/wk rest of season"; after "Steelers · Starts at DEF over Bengals · +1.4 this week".

K/DEF:
- Kicker:
  - Before: "Yours: Will Reichard · Wk 8.6 · ROS 8.9 · Playoffs 8.9"; table Wk / ROS / Bid.
  - After: "Yours: Will Reichard · Wk 8.6"; table Wk / Bid. Each row starts with "Gamble ·", because no free kicker beats Reichard.
- Defense:
  - Before: "Switch to Bills: 12.5 vs 8.2 a week rest of season" plus a Rest of season table.
  - After: "Switch to Bills: 12.5 vs 8.2 this week", no Rest of season table, and rows reading "Starts at DEF over Bengals · vs MIA · waivers".

Stash, Block moves, gambles: none on this snapshot (no reason-less add, no block, no stash in a final week).

### Roster 11 (the owner)

Suggestion:
- Before: "Nothing worth claiming this week" — "Best is Robinson, +4.7 a week over Brown, but worth under $1 to your lineup. K and DEF hold: Bates, Buccaneers."
- After: the same, with "+4.7 this week over Brown".

Best adds:
- Before: "Brian Robinson Jr. · RB ATL · +4.7/wk · Wed 17:07 · $0 Skip", drop "Chase Brown 0.0/wk".
- After: "Brian Robinson Jr. · Starts at RB over Douglas · +4.7 this week · Wed 17:07 · $0 Skip", drop "Chase Brown 0.0 this wk".

Your moves: "No moves this week." (unchanged).

K/DEF: the Yours lines drop ROS and Playoffs. Kicker rows start with "Gamble ·" and Defense rows with "Starts at DEF over Buccaneers ·" where the free defense beats his.

### Odd rosters

- **Shared surnames:** Bijan Robinson (the out starter) and Brian Robinson Jr. (the add) keep their full names on rows. Reasons use last names of the player beaten ("over Hampton").
- **Long names:** the longest reason on the boards, "Starts at DEF over Buccaneers · vs MIA · waivers", wraps inside its table cell. "or drop Jacory Croskey-Merritt RB · 9.3 this wk" also fits. The fixture's 360 px and 390 px smoke runs find no sideways scroll.
- **No moves:** rosters 1, 7, 8, 10 and 11 keep "No moves this week."
- **A gamble-only week:** not on this snapshot (no gamble rows). The page test renders one ("waiver reasons, gambles only").

## Tests

- `tests/test_page.py`:
  - `Page.test_waiver_rows_lead_with_their_reason` covers a final-week board, a regular week and gambles only.
  - `Page.test_waiver_reason_rules_are_load_bearing` (`@on_purpose`, breaks set) covers three deliberate breaks: the reason not leading, a gamble in Best adds, and "/wk" back on a final-week row.
  - First run on the base page: "#adds details.row > summary .who > .meta" lacks "Starts at WR over Bravo", "0 × "#spikes .gamble", expected exactly 1", "the final week says a later week: "… WR BBB · +4.0/wk · Wed 16:06 …"".
- `tests/smoke.mjs`, on every board, checks three things:
  - each Best adds row, plan step, block and stash row opens with its `add_reason.text`;
  - a `waivers.gamble` row is never a Best adds row and appears under Players to gamble on with "Gamble";
  - when `waivers.final_week` is set, neither the view nor the waiver suggestions say a later week.

  The "Yours ROS · Playoffs" one-basis check is skipped in the final week.
- Existing page tests updated for the 1 Jan rule: `test_waivers_after_kickoff` and its breaks test, where the pre-kickoff claim now reads "Add Gainwell now to start over Bravo; drop Charlie" and the kicked-off row leads "Kicked off ·", never "Starts at".
- `tests/test_waiver_rules.py`:
  - `ClaimSuggestionReason.test_a_switch_replaces_the_one_it_drops` fails on the old code with 'Claim Bills for $2 to start over and drop Bengals'.
  - `ClaimSuggestionReason.test_after_kickoff_drops_this_weeks_reason` fails on the old code with 'Claim Turpin for $1 to start over Waddle; drop Price'.
