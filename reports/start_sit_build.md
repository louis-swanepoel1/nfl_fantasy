# Start/sit section: build side (phase 1, 14 Dec 2026)

Owner, 14 Dec 2026: "What I want as a main tab is a start-sit tab where any two players can be selected and one is lit green to show you should start him." Update the same day: "No preselected players in start sit. Absolutely any player can be selected... Should work in the same timing as 'this week' tab."

`scripts/start_sit.py` writes `board.start_sit`. `model.build_board` calls it once, after the matchup block and before the clock and suggestions. If it fails, it adds "Start/sit unavailable (...)" to the warnings and the section is left out. The rows are league-wide: they are made once per build on the shared `Ctx` (`model.shared`, key `("start_sit", week)`), and every league member's board gets the same section. Nothing is compared pairwise and there's no default pair: the page compares two rows itself.

## Which number
`v` is the number Your lineup picks starters on: the row's `exp_pts` (`model._score`; `slot_value` without a sub). That is our own model's chance of playing × value if he plays, with the median at QB/RB/WR/TE. It's read from the same place the board rows read it, not worked out again:
- **Before kickoff:** `ctx.matrix_values`, after the blend and teammate-in-doubt mixes.
- **After kickoff:** first the ledger entry published before his kickoff (`ledger.pregame`, as `model.use_published` reads it), then `ctx.pregame_values`, then today's value.

Points scored are shown beside that number. Sleeper's projection is never read.

How it differs from the lineup:
- **Auto-subs.** The lineup values a starter who has an auto-sub at his slot value (his chance × his value + the rest × the sub's). That belongs to a slot, not a player, so `v` is his own number.
- **Players the lineup won't start.** These get `x: 1` (`model._available`: ruled out, Doubtful, in an IR slot, on bye). A player who is ruled out (`status.is_out_now`, and not hurt in the game just played, `model.hurt_pending`) gets `v` 0 and `pp` 0.
- **QBs our model can't value.** The lineup ranks these by Sleeper's order. Here they read `v` null with "no projection".

## Week and clock
The week is `board["week"]`, the one This week uses. "Kicked off" uses the board's `now` and `gameclock.kicked_off` / `gameclock.state`, the same calls as `model.lock_played`. A test checks that, after the week's last game, every row's locked flag and game state match the board's players.

## Section schema
| key | meaning |
|---|---|
| `week` | the board's week (This week's) |
| `slots` | the league's starting slots, from live `roster_positions` (`lineup.starting_slots`) |
| `ps` | `{position: [slot codes he can fill]}` from `lineup.can_start`. Two players can share a slot when their positions' lists intersect (the same answer as `lineup.share_slot`). Slots depend only on position, so they're given once per position, not on every row |
| `g` | `{NFL team: {"op": opponent, "ko": kickoff UTC ISO}}` this week, once per team. A team missing from it is on bye |
| `rows` | sorted QB, RB, WR, TE, K, DEF, then `v` descending, nulls last |

## Row schema
Optional keys are left out when they don't apply.
| key | meaning |
|---|---|
| `id` | Sleeper player id (a team code for DEF) |
| `n` | name (DEF: the nickname, `model.player_name`) |
| `p` | position: QB, RB, WR, TE, K or DEF |
| `t` | NFL team (nflverse code; the published copy shows page codes such as LAR) |
| `o` | fantasy owner: roster id (int), or `"fa"`. The section carries no team names: another member's board must not name the owner's team (CLAUDE.md), so the page names a roster id from `data/teams.json` |
| `v` | the start/sit number (see above); `null` when our model has no number |
| `why` | when `v` is null or 0: `"no projection"`, `"on bye"`, `"no team"` (rostered, released) or `"ruled out"` |
| `h` | value if he plays (`healthy_pts`) |
| `pp` | chance of playing (0–1) |
| `r` | `[floor p10, median p50, ceiling p90]`: the lineup row's range (`sim.published_range` on the same inputs, or the range published before kickoff). Left out for a ruled-out row |
| `rp` | in doubt only: `[p10, p50, p90]` if he plays (`range.plays`, which the page's `rangeOf` draws for an in-doubt player) |
| `st` | injury listing in words (`status.norm`: "Questionable", "Out", "IR", ...). Live, it's the more serious of Sleeper's injury or roster status and the nflverse report; a replay uses the report. Left out when healthy, and once his game has kicked off |
| `bp` | body part, when known |
| `d` | 1: in doubt (`status.in_doubt`; the page's asterisk) |
| `x` | 1: the lineup wouldn't start him this week (`model._available`), or he has no number |
| `lk` | 1: his game has kicked off |
| `gs` | `"live"` or `"final"` (`gameclock.state`) |
| `pts` | points so far once he has kicked off. Rostered players: Sleeper's matchup `players_points`. Free agents: Sleeper's stat line scored with the league's `scoring_settings` (`actuals.score`), when the live-wrap stat lines were fetched (no line for him reads 0); else null |

## Which players get a row
Every rostered player, every player our model values, and every QB/RB/WR/TE/K/DEF on an NFL team in Sleeper's player file who isn't marked inactive (`active` is not false).

## Size
Estimated from the real Sleeper player file and Week 15 schedule. Valued players were stood in by Sleeper's Week 15 projection list, for the count only; the saved boards supplied the 12 rosters. I didn't run a full live build, to save time and minutes.
- 910 rows, 518 with a number.
- **101 KB compact JSON (about 19 KB gzipped).** The other teams' boards are written compact (`league_boards.write_board`).
- The owner's `data/board.json` is written with `indent=1` (`build_board.py`), which takes the section to about 140 KB (the owner's board is about 600 KB).
- Building the rows takes about 0.05 s.
- Moving opponent and kickoff to `g` and slots to `ps` saved about 35%.

## Tests
`tests/test_start_sit.py` has 25 offline tests and is in `OFFLINE_TESTS`; it passes with numpy hidden. It covers:
- the number, chance and range equal the lineup rows';
- the ledger entry, then the pregame value, after kickoff, with points shown;
- an entry published after kickoff is not used;
- ruled out reads 0, while a player hurt in the game just played keeps his chance;
- any active player can be picked (no projection, bye, inactive and non-skill players handled);
- no preselected pair;
- slots come from `roster_positions`, and a superflex league lets a QB share with a WR;
- the week and lock rules match This week, including after the week's last game;
- the section is computed once and identical on every member's board;
- the published copy keeps it;
- soft failure, both in `attach` and on the whole board;
- no Sleeper value (a planted 77.7 must not appear).

Deliberately breaking each of these fails the suite: using the healthy number as `v`, ignoring the pregame values, taking every slot for every position, not zeroing a ruled-out player, and never locking.
