# A key teammate in doubt surfaces his backups (the "Vaki case", 13 Dec 2026)

Owner, 8 Dec 2026: "sione vaki should be a suggested player. Gibbs went down with an injury and the rb2 of lions will definitely have so much work." (BACKLOG §3, "Waivers: drop Okonkwo, not Douglas; Vaki and Bryant above Shaheed".)

Before this change, `spikes.key_mate_out` surfaced a key teammate's backups only when that teammate was expected out (Out, Doubtful, a reserve list, or traded or released). A Questionable starter's backup wasn't listed until the news firmed up, a day too late for a claim.

## Rule (`scripts/spikes.py`, `waivers.mates_out`)
- **A key teammate** is defined as before (`spikes.KEY_SHARE`): 20%+ of his team's targets, or 40%+ of its carries, over the last four team games.
- **The teammate is "in doubt"** (`mates_out` returns a `doubt` row) in two cases:
  - `"questionable"`: he is listed Questionable, or has a listing nobody has named (`status.category`: an unknown string counts as questionable).
  - `"hurt"`: he was hurt in the game just played and the report hasn't ruled (`model.hurt_pending`, the card's own rule). Before, this case went down the teammate-out path with the Out sign's 66% rate. It now uses the in-doubt sign and its own rate. The words stay "listed Out, not ruled on yet".
- **Which status counts:** on a live board, the more serious of this week's nflverse report and Sleeper's live status (`spikes._status_now`, the same rule as `matrix.merge_live_report`). A replay with the week's report reads the report alone. Sleeper's own status counts even when the report has nothing.
- **Doubtful is expected out** (`status.expected_out`), so it stays on the teammate-out sign. A teammate gets one row, never both.
- **The in-doubt sign (`mate_doubt`)** puts his group's best three free agents by our projection this week on the list, beyond the six rows, as teammate-out already does. The reason reads, for example, "Gibbs (55% of the carries) is Questionable, so his backups could start".
  - The rows are ordered with key-teammate-out first, then key-teammate-in-doubt, then everything else. Within each of the first two groups they are ranked by the sign's rate × the size of the role.
  - Each row stores `key_mate_doubt` = {name, share, status, kind}.
- **Projections are not changed.** The backup's number is still our model's. A Questionable or hurt-pending key teammate is already priced by the adopted with/without mix (`with_without.py`), and no extra bump is added.
- **When the sign stops:**
  - once his team's game kicks off (`game_started`, from the clock);
  - when the teammate is cleared (no row);
  - when he is ruled out or Doubtful: he becomes an out row and the existing path applies.
- **It runs on every league member's board.** The code is in `waivers.build`, which runs per team, and nothing in it is player-specific.

## Measured record (`scripts/research_q_backup.py` → `reports/q_backup.json`)
Data: the point-in-time rows `research_teammate_doubt.py` built (`matrix.week_rows` from raw data, every week 2020–26). The events are the key teammates that harness flags as in doubt, with their final-report status. Graded events fall in 2021–26.

How the terms are defined:
- **Backup:** a teammate in the same group, other than the key teammate, who looks like a free agent in a 12-team league, meaning he ranks below RB40, WR55 or TE16 on pre-game form (`recent`, his last 4 healthy games). Among those, the best by `recent`; "any of 3" uses the top three.
  - `recent` stands in for our model's ranking, because the rolling-origin fit isn't stored in these rows.
- **Usable start:** at least that week's RB24, WR36 or TE12 score.

| Event | n | Starter missed | Best backup usable | Any of 3 usable | Best usable if starter sat | if he played |
|---|---|---|---|---|---|---|
| Key teammate Questionable | 381 | **20%** (±2) | **17%** (±2) | 31% | 25% (±5) | 15% |
| – RB | 135 | 24% | 13% | 23% | 30% (±8) | 8% |
| – WR/TE | 246 | 18% | 19% | 36% | 21% | 19% |
| Key teammate hurt-pending (left last game early, on this week's report) | 110 | **44%** (±5) | **14%** (±3) | 29% | 21% (±6) | 8% |
| No sign at all (base rate) | 2,923 | – | 18% | 30% | – | – |
| – RB base | 1,866 | – | 16% | 22% | – | – |

Every season from 2021 to 2026 has Questionable events (57–81 a season; 31 in 2026).

**What it says:**
- A Questionable key starter misses one game in five. His best free-agent backup is a usable start about as often as a backup with no sign at all (17% vs 18%).
- The payoff comes only when the starter sits. At RB, the backup is then a usable start 30% of the time, against 8% when the starter plays.
- So the sign is a cheap option on a one-in-four or one-in-five absence, not a projected gain.
- The page shows that record, worded for the sign: "Key starters listed Questionable missed 20% of the time; their best free-agent backup was a usable start 17% of the time (25% when the starter sat; 18% with no sign)". It never shows the Out sign's "beat their level" rate. The row's `rate` (shown as "hit N%") is the usable-start rate.
- The constants are in `spikes.DOUBT_RATE` and `DOUBT_BASE`.

## FLEX free-agent check (`scripts/fa_check.py`)
- `waivers.questionable_add` is the selection rule that `questionable_line` already used, split out into its own function.
- The board writes the free agent that line names as `waivers.questionable_add` = {id, name}, and `fa_check.listed_ids` counts him as on my list.
- The gamble rows were already counted, because `spikes` is in `listed_ids`.

## Tests
- **New file:** `tests/test_q_backup.py`, 16 tests, added to the deploy gate's `OFFLINE_TESTS`. It covers:
  - Questionable;
  - Doubtful (out sign only, never both);
  - hurt-pending (own kind and rate);
  - ruled out (out path);
  - cleared (nothing);
  - kicked off (the doubt sign stops; the out sign keeps its own rule);
  - unknown string (counts as questionable);
  - a Sleeper-only status;
  - a report-only status, live;
  - Sleeper Out over the report's Questionable;
  - a replay reading the report;
  - a non-key teammate (no row);
  - surfacing beyond six rows;
  - the projection left untouched;
  - the measured rate rather than the Out rate;
  - `questionable_add` and `fa_check` counting it;
  - the board wrapper reading the nflverse report.
- **Mutation checks:** each of these breaks fails at least one test: ignoring kickoff, Doubtful as a doubt row, reusing the Out rate, dropping the report, the old expected-out-only rule, pending treated as out, and fa_check ignoring the named add.
- **Updated tests:**
  - `test_offline.Spikes.test_mates_out_from_team_shares`: a Questionable back is now a doubt row, and still not a key teammate out.
  - `test_hurt_this_week.TestTeammateWords`: hurt-pending words now come from the in-doubt sign.

## Left
- **No live check yet.** Gibbs's game is long past, so no live build was run to show it with real players.
- **The page's "hit N%"** reads the in-doubt row's usable-start rate under the same label as the other signs' "beat their level" rate. The history line beneath says which measure it is.
- **The research uses a stand-in for "free agent".** It uses ranks below RB40, WR55 and TE16 on recent form, not the league's rosters, which aren't known for 2021–25. The backup ranking uses `recent`, not our model.
