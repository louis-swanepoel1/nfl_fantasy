# New play caller alert and the dated list (build, 14 Dec 2026)

The owner chose "Alert + dated record" (14 Dec 2026) after `reports/research_coach_change.md` found no model change
worth making. This is the data side: the board key, the card note and the ledger copy. **No number changes.** The
page that draws the alert is a later job.

## What was built

| Part | Where |
|---|---|
| The alert, league-wide once per build, then per board | `scripts/caller_changes.py` (`league_rows`, `rows`), called from `model.build_board` through `model.shared` |
| Board key | `board.caller_changes` (every board: the owner's and each league member's) |
| Card note | `caller_note` on lineup rows (`board.players`) and Players to gamble on rows (`waivers.spikes`) of the changed teams |
| The list's fetch | `caller_changes.gather` in `build_board.gather` (live builds; fast builds too), once a day, into `.cache/callers_live/` |
| Dated record | `signals.json` → `ledger.update_signals` → `signals_week_WW.json` key `callers` |
| Tests | `tests/test_caller_changes.py` (in the deploy gate's list) |

### The rule

A team gets a row when the list's record for its **coming game** (its first unplayed game in the board's week or
later) names an offensive play caller or head coach other than its **first game's** this season, and that man has
had **5 or fewer** played games. The regime logic is `scripts/dev/coach_change/cc_common.py`'s, moved into the
runtime module (standard library only):

- **Silent when the list is silent:** the coming game still lists the old caller (the list lagged the Chargers'
  change by up to six days), or the team's coming game has no row.
- **A fill-in ends when the old caller is back:** the coming game's caller equals the first game's.
- **Point-in-time:** games under the new one, shares and absences read only played games (a score in the schedule)
  before the coming game. A later or unplayed game never counts, even when the list fills it in.
- **Announced but not yet played:** the row shows with "first game this week" and no shares.
- A change made before Week 1 is not a change (the first game already has the new man).

### A row

`team`, `role` ("play caller", "head coach", "head coach and play caller" when one man took both, or both roles
named when two men changed), `old`, `new`, `games`, `first_week`, `coming_week`, `changes` (one per role),
`shares` (the team's top 6 receivers by target share, `before`, `before_last4`, `after`, `games_after`; empty until
a game is played), `teammate_out` / `teammate_out_text` (a regular, 10%+ of targets before and in 2+ of the last
four games before, with no stat line and no offensive snaps in a post-change game), `mine` (this roster's
QB/RB/WR/TE on that team), `free_agents` (the team's main receivers on no roster and still on the team, minus
mine), `fetched_at`, `source_updated_at`, `history`, `text`, `note`.

History line (constant `HISTORY`, from the research's table, 26 lasting changes, against 2,182 placebo splits):
"After 26 changes since 2020: teams scored about 4 more points in the first game and 0.4 more over four; target
shares moved about a tenth more than usual."

Every board gets every row (my teams first, then fewest games): a free agent on a changed team matters to any
roster. Unlike the QB-change alert (owner, 3 Dec: only rows that touch the board), nothing is filtered. The page
job can show `mine` rows in full and the rest folded.

### The note

`caller_note`: "New play caller (Shane Day, 1 game): roles can shift. Our number still counts the earlier games."
Before his first game: "(Shane Day, first game this week)". It goes on QB/RB/WR/TE rows of the team; not on a
lineup row whose game has kicked off (`suggestions.played`: the row shows only his points). On Players to gamble on
it is added beside a row another trigger surfaced: no reason, code, rate or score changes, so it is never a trigger.

### The list and its dated copy

- Same source as the Blend's store (`all_playcallers.csv`, samhoppen/NFL_public), fetched through the build's
  Fetcher with a 24-hour age limit into **its own folder** `.cache/callers_live/`. The Blend's copy
  (`.cache/all_playcallers.csv`, kept in the Blend's source cache) is never written, so no Blend input moves.
  The data cache carries the alert's copy, so fast team-news builds read it without a fetch inside a day.
- Its fetch time shows in the refresh times (`sources`, label "Play-caller list (NFL_public)").
- `caller_changes.record` keeps the current season's rows as `[week, team, off caller, def caller, head coach]`
  (about 544 rows, ~25 KB). `ledger.update_signals` appends a copy when the rows differ from the last one kept
  (`first_seen`, `fetched_at`, `last_fetched_at`, `source_updated_at`); an unchanged daily fetch only moves
  `last_fetched_at`. Each week's file starts with one copy. From now on the first game under a new caller is
  datable: the copy that first names him, and when we first saw it.
- A failed fetch adds "Play-caller list unavailable (...); no New play caller alert" to the page's warnings and the
  build carries on; a failure inside the alert adds "New play caller alert unavailable (...)" and the key is `[]`.

## Live check (14 Dec 2026)

A fresh fetch of the list (12:32 UTC, 15,096 rows) with the cached schedule and stats through Week 14 and the
board saved at 00:06 UTC (Week 14, coming game Week 15). One row, the Chargers:

- **LAC: new play caller, Mike McDaniel → Shane Day (1 game under the new one).** Harbaugh is head coach
  throughout, so no head-coach row. Denver's Week 5 change (Payton) is past 5 games and silent.
- Shares before → after: Quentin Johnston 12.4% → 32.0%, Ladd McConkey 14.6% → 28.0%, Tre Harris 16.4% → 0.0%,
  David Njoku 5.9% → 12.0%, Oronde Gadsden II 9.9% → 8.0%, Keaton Mitchell 8.7% → 0.0%: the research's numbers.
- Teammate out: "Tre Harris (16% of targets before) missed Week 14".
- Mine on the owner's board: Ladd McConkey, with the note "New play caller (Shane Day, 1 game): roles can shift.
  Our number still counts the earlier games."
- The list fetched on 8 Dec still had McDaniel for Week 14 and on: on that copy the alert would have been silent.

## Tests

`tests/test_caller_changes.py`, 23 tests, offline, numpy hidden: no change, a change with one game, announced
before the first game, list silent (old caller or no row), never an unplayed or later game, fill-in ends, ends
after five games, a pre-season change, a head-coach change, loose name matching; the shares and teammate out (and
snaps clearing an absence), no shares before a game, my players and free agents, the note on rows (not on a played
row; spikes keep their reasons, codes and rate); the compact record, the ledger's dated copies, `write_signals`;
the fetch's own folder, daily refetch and untouched Blend copy, a failed fetch warning softly; and through
`model.build_board` on the synthetic league: the owner's board and another member's board on the same Ctx, and the
board identical with and without the list except the alert and its notes.

Deliberate breaks, each fails a test: counting unplayed games, comparing with the last game instead of the
first, 6 games, speaking when the coming game has no record, the note becoming a spike reason, a played row
annotated, reading a later week's stats, ignoring snaps for absences, keeping every ledger copy, and
`write_signals` dropping the key.

## Open for the page job

- Draw `board.caller_changes` next to the QB-change alert (text, note, shares table, teammate out, mine, free
  agents, fetch time, history line) and `caller_note` on lineup and Players to gamble on rows, plus a smoke rule.
- Decide whether non-`mine` rows fold (the QB-change alert shows only rows that touch the board).
- The Blend's own copy of the list is never refreshed in CI (`Files` reads an existing file; the source cache
  restores the newest entry). Not changed here (it would move Blend inputs); worth a note for the Blend's owner.

## The page (14 Dec 2026)

`index.html` draws `board.caller_changes` as a "New play caller" card on This week, after the QB changes card
(`#caller-changes`). One tap-open line per team: "LAC: new play caller, Mike McDaniel -> Shane Day · 1 game under him"; opened: the top 4
receivers' target share before and since, the teammate-out line, my players, free agents, the history line and
"Display only: our numbers don't change. Play-caller list as of <SAST time>". A team shows only when one of this
board's players or a listed free agent is on it; the rest fold under "N other teams". The card drops a team once
its game has kicked off (the clock by team, or any of its players on the board flagged live or final). The row
note is a "New play caller" chip on lineup rows (the sentence in the opened row) and on Players to gamble on rows;
a played row has neither. Nothing changes a number. No data-side key was changed.

Tests: `tests.test_page.Page.test_caller_changes_alert_and_notes` (alert for the touching team, fold for the
other, note on the row and on a gamble row, hidden after kickoff; breaks: no alert, unrelated team unfolded, no
note). `tests/smoke.mjs` rules: unrelated team outside the fold, a line that isn't old -> new, "slot", missing
"our numbers don't change"; new `exact` expectation.
