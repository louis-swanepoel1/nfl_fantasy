# One lineup module and one status table: inventory and migration map

30 Nov 2026. Code review Phase 2, job 2c (findings QB-9, MX-3, BM-12 and the verifier's note on the copies of `best_lineup`).

This round adds two modules and their tests and changes no caller:

- `scripts/lineup.py`: who may start where, and the best lineup (`tests/test_lineup.py`, 41 tests).
- `scripts/status.py`: every availability status string in one table (`tests/test_status.py`, 30 tests).

The next round switches the callers one group at a time. Section 5 is its brief: the exact replacement for each caller and whether its output changes. Every replacement in it was pasted into a scratch copy of the repo and run (5.0).

## 1. What was found

- **Lineups.** Slot eligibility is written out 8 times in `scripts/` and twice more in `index.html`. The best-lineup fill exists 9 times in Python and twice in JavaScript.
  - Eight of the Python fills are the same greedy rule. On this league's slots they are optimal and seat the same players.
  - They are wrong for a league with `WRRB_FLEX` beside `REC_FLEX` (a 19-point lineup scored as 11). Only `grade_ledger.best_lineup` is right there.
  - They disagree on three smaller things: whether a player worth 0 starts, what an unlisted slot code takes, and which player wins a tie.
  - `suggestions.ELIG` isn't limited to the league's slots. It says a QB and an RB share a slot (`SUPER_FLEX`) in a league without one, so a bench RB is offered as cover for a QB's bye.
  - **Five places hard-code this league's lineup** instead of reading `roster_positions` (2.5): two `DEFAULT_SLOTS` lists, the waiver drop rule's minimums, the trade tab's starters per position, and the keeper fit's replacement level.
- **Statuses.** 19 lists in 14 modules say which strings mean "out". No two groups agree on NA, DNR, COV, NFI and Suspended.
  - NFI is the widest gap: only Future lineups, Coming weeks and the returns model treat it as out. An NFI player can be started and is ranked at 60% of his healthy value.
  - NA, DNR and COV are out for the lineup, waivers and the defense card, but get a 60% chance of playing in the projection, stay the expected starting QB, and count as healthy in Future lineups and Coming weeks.
  - "Note" (a note on the injury report, not a game status) is healthy in one reader, a listing in three, and can get the unknown listing's 60% chance of playing (4.2, disagreement 8).
- **Rule 3's `out_now`** has three definitions (BM-12). They differ on Questionable players who missed practice, on five status strings, and on traded or released teammates.
- **Today's page is not affected.** In the cached Sleeper file (29 Nov), 15 fantasy-position players on NFL teams would be treated differently, and none is rostered in the league.

## 2. Lineups: every copy

### 2.1 Slot eligibility tables

| Where | Shape | K, DEF | An unlisted code | Used by |
|---|---|---|---|---|
| `scripts/model.py:37` `SLOT_ELIGIBLE` | slot → positions | yes | takes nobody | `_fill` (1591), `_swap_plan` (1647), `wrap.py:26`, `backtest.py:32` |
| `scripts/bid_value.py:41` `SLOT_ELIGIBLE` | slot → positions | yes | takes nobody | `best_lineup` (105), `bid_value_eval.py:167, 263` |
| `scripts/league_sim.py:37` `SLOT_ELIGIBLE` | slot → positions | yes | slot skipped | `best_lineup` (75) |
| `scripts/trades.py:59` `SLOT_ELIGIBLE` | slot → positions | no | slot skipped | `lineup_points` (132), `trade_tools.py:120` |
| `scripts/grade_ledger.py:45` `SLOT_ELIGIBLE` | slot → positions | yes | its own position | `_feasible` (248) |
| `scripts/future.py:26` `ELIG` | slot → positions | yes | its own position | `best_lineup` (70), lines 111 and 140 |
| `scripts/coming.py:14` `FLEX_SLOTS` | flex slot → positions | (base positions apart) | not counted | flex count (43, 65) |
| `scripts/suggestions.py:36` `ELIG` | position → slots | yes | none | lines 189, 235, 347 |
| `index.html:521` `ELIG` | position → slots | yes | none | close calls (895) |
| `index.html:1834` `TT_ELIG` | slot → positions | no | slot skipped | trade analyser (1849, 1868) |

### 2.2 Starting-slot lists

Every caller filters `roster_positions` itself, and the filters differ.

| Where | Left out | Note |
|---|---|---|
| `model.py:992`, `waivers.py:1117`, `wrap.py:535`, `backtest.py:187`, `grade_ledger.py:293` | BN, IR | A `TAXI` slot would count as a starting slot nobody can fill |
| `league_sim.py:554`, `trades.py:817`, `league_backtest.py:121`, `bid_value_eval.py:100, 244` | BN, IR, TAXI | |
| `trades.py:733` | BN, IR, TAXI, K, DEF | Trade values leave out K and DEF on purpose |
| `future.py:164`, `coming.py:41` | read the board's lineup rows | Fall back to a hard-coded `DEFAULT_SLOTS` (2.5) |

### 2.3 Best-lineup fills

"Greedy" means: slots sorted by how few positions they take, each taking the best eligible player left.

| Where | Algorithm | Input | Output | A player worth 0 or less | Ties | Calls a board |
|---|---|---|---|---|---|---|
| `model.py:1591` `_fill` | greedy | board players, slots, `fixed`, `exclude`; value is `_score` | `[(slot, id or None)]` | starts | roster order | 23 |
| `bid_value.py:105` `best_lineup` | greedy | `[{"id","pos"}]`, slots, `{id: pts}` | `(total, {slot index: id})` | doesn't start | list order | **34,800** |
| `future.py:70` `best_lineup` | greedy | slots, `[{"id","pos","proj"}]` | `(lineup rows, bench)` | doesn't start | list order | 12 |
| `league_sim.py:75` `best_lineup` | greedy | roster, slots, week, byes, params | `[(player, mean, variance)]` in seating order | doesn't start | roster order | not counted (tens of thousands, by the job's brief) |
| `trades.py:132` `lineup_points` | greedy, replacement level per slot | `[(pos, pts)]`, slots, `{pos: replacement}` | total | doesn't start | list order | not counted (every roster, week and candidate trade) |
| `trade_tools.py:115` `lineup_assign` | the same, named | `[(id, pos, pts)]` | `(total, [(slot, id, pts)])` in seating order | doesn't start | **by id** | not counted |
| `wrap.py:207` `best_lineup` | greedy | slots, ids, `{id: value}`, `{id: pos}` | `[id or None]` per slot | starts | list order | not counted |
| `backtest.py:151` `lineup_points` | greedy (research script) | as `wrap` | `(total, ids)` | starts | list order | – |
| `grade_ledger.py:266` `best_lineup` | **optimal** (best first, kept while everyone chosen can still be seated) | `{id: (pos, pts)}`, slots | ids, best first | starts | dict order | – |
| `index.html:1849` `lineupPoints`, `:1868` `lineupAssign` | greedy (JavaScript copies of the two trade fills) | engine payload | as Python | doesn't start | by id | on the page |

"Calls a board" was counted on the test fixture's board (`tests.test_offline.board()`), which has no trades, league odds or wrap.

Not a fill, but the same question answered by counting: `coming.py:42-69` (have against need at each position, then one pooled flex count) and `bid_value.holes` (142, slots the best lineup leaves empty).

### 2.4 Where the copies disagree

Each case was run against the code as it stands.

**1. Slots that aren't nested.** Slots `WRRB_FLEX`, `REC_FLEX`; roster WR 10.0, RB 9.0, TE 1.0.

| Copy | Lineup | Points |
|---|---|---|
| `model._fill`, `bid_value`, `future`, `wrap`, `league_sim`, `trades`, `trade_tools` | WR in WRRB_FLEX, TE in REC_FLEX | 11.0 |
| `grade_ledger.best_lineup` | WR and RB | 19.0 |
| `lineup.py` `best_lineup` | RB in WRRB_FLEX, WR in REC_FLEX | 19.0 |

The greedy fill is exact only when the slots are nested: any two slots either share no position, or one takes everything the other takes. This league's slots are nested, and so were the 2024 league's (`FLEX` + `REC_FLEX`). `WRRB_FLEX` beside `REC_FLEX` is the one Sleeper mix that isn't. The wrap and the ledger would then show two different "best possible" lineups for the same week.

**2. A player worth 0, and a DEF worth −1.** Slots `RB`, `FLEX`, `DEF`; roster RB 12.0, RB 0.0, DEF −1.0.

| Copy | Lineup |
|---|---|
| `model._fill`, `wrap`, `grade_ledger` | all three start (11.0) |
| `bid_value`, `future`, `league_sim`, `trades`, `trade_tools` | only the first RB starts (12.0); two slots empty |

Both are deliberate. This week's lineup starts somebody in every slot. Later-week views leave a slot empty so it can be flagged as a hole. The one module keeps both: `above=0` gives the second behaviour.

**3. A slot code the tables don't list** (`LB`). `future` and `grade_ledger` seat an LB there. `model`, `bid_value` and `wrap` leave it empty. `league_sim` and `trades` skip the slot.

**4. Ties.** Slots `RB`, `FLEX`; RBs `b` and `a` both worth 10.0, listed in that order. Every copy seats `b` at RB except `trade_tools.lineup_assign`, which sorts by id and seats `a` (to match the page's JavaScript).

**5. `suggestions.ELIG` ignores the league's slots.** `ELIG["QB"] & ELIG["RB"]` is `{"SUPER_FLEX"}`, so lines 189 and 347 treat a QB and an RB as interchangeable in a league with no `SUPER_FLEX`. Reproduced with `byes_single` on a board whose starting QB is on bye in Week 13 and whose only bench player is an RB:

> Week 13: cover Back's bye. Runner projects 11.2 that week as the fill-in.

`LU.share_slot("QB", "RB", slots)` is False for this league's slots.

**6. `coming.py`'s flex count pools every flex position.** Slots `TE`, `WRRB_FLEX`, `REC_FLEX`; three TEs available. Coming weeks reports FLEX need 2, have 2: "Covered, no spare at FLEX". Only 2 of the 3 slots can be filled, because `WRRB_FLEX` can't take a TE (`LU.pick` fills 2). The count is exact for this league, where both flex slots take RB, WR and TE.

**7. A player listed twice** starts twice in none of the copies (each tracks the ids it has used). `lineup.py` does the same: a repeat is dropped, the first listing counts. No caller passes one today.

### 2.5 Hard-coded lineup shapes

CLAUDE.md: "Read live settings from Sleeper (`roster_positions`, `scoring_settings`); never hard-code them." Five places do. None changes a number on this league today; each is wrong for another league, or for this one if the commissioner changes the lineup.

| Where | What is hard-coded | Used for |
|---|---|---|
| `future.py:29`, `coming.py:17` `DEFAULT_SLOTS` | QB, RB, WR, WR, TE, FLEX, FLEX, K, DEF | The fallback when the board has no lineup rows |
| `waivers.py:28` `LINEUP_MIN = {RB 1, WR 2, TE 1}` and the literal `5` at `:1052` | This league's fixed RB, WR and TE slots, and "all but one" of its six skill slots | `can_drop`: a drop must leave these on the roster |
| `trades.py:1065` `need = {QB 1, RB 2, WR 3, TE 1}` | "Fixed slots plus a share of the flex" | `weak_positions`: my starters against the league's, per position |
| `keepers_fit.py:155` `need = {QB 12, RB 12, WR 24, TE 12, K 12, DEF 12}` and `rest[:24]` | A 12-team league with QB, RB, 2 WR, TE, 2 FLEX, K, DEF | The replacement level behind the keeper fit (offline) |
| `coming.py:74` the words `RB/WR/TE` | What a flex slot takes | The "Need 1 RB/WR/TE" line |

Migration rows L8 and L20–L23 replace them.

## 3. The one lineup module

`scripts/lineup.py`, standard library only, imports nothing from the app. **Import it as `LU`** (5.0 says why).

```python
import lineup as LU
slots = LU.starting_slots(league["roster_positions"])                # never a hard-coded lineup
ids = LU.best_lineup(slots, players, value, fixed=None, exclude=None, *, pos=None, key=None, above=None)
total, rows = LU.lineup_points(slots, players, value, ..., replacement={"RB": 6.1})
picks = LU.pick(slots, positions, values, replacement=None, floors=None)        # the fast core: indices
total, picks = LU.pick_total(slots, positions, values, replacement=None, floors=None)   # hot loops
total = LU.best_total(slots, positions, values, replacement=None, floors=None)
LU.eligible(slot)  LU.can_start(pos, slot)  LU.slots_for(pos, slots)
LU.share_slot(pos_a, pos_b, slots)  LU.fill_order(slots)  LU.is_nested(slots)
LU.feasible(positions, slots)  LU.bench(players, ids)  LU.slot_floors(slots, replacement)
```

**The rule.**
1. As many slots filled as the players allow.
2. Among those, the highest total value.
3. Ties go to the player listed first.

The starters are then seated the way a manager reads a lineup: the most restrictive slot first, equal slots in league order, each taking the best starter who can sit there. `above=0` starts only players worth more than 0. `replacement` lets any slot take a waiver pickup at replacement level instead (trade values).

**How.** On nested slots the greedy fill is optimal, and that is the fast path. Otherwise the starters are chosen best first, keeping a player when he and everyone chosen before him can still all be seated. That is exact for any slot mix. They are then seated in the same order as the fast path.

**Details a caller can rely on.**
- An unlisted slot code takes its own position (as `future` and `grade_ledger` do today).
- A player listed twice starts once, as first listed.
- `fixed` is `{slot index: id}`. An index that came back from JSON as text (`{"5": id}`) is the same lock; a key that isn't a slot index is ignored.
- Totals are added slot by slot in seating order. The fills being replaced add them that way, and float addition depends on the order (5.9 + 10.7 + 8.7 is 25.3 in seating order and 25.299999999999997 in slot order, or with the built-in `sum`). So a migrated total is the same number to the last bit, and a no-change check can ask for exact equality.

**Checks** (`tests/test_lineup.py`):
- equal to an exhaustive search on 400 random rosters and slot mixes (156 of them not nested), on 300 more with ties and `above=0`, on 300 with a fixed slot and excluded players, and on 300 with replacement levels;
- the fast and the general path give the same players in the same slots on nested slots (ties included, with and without replacement levels);
- a wider run outside the suite (first build): 20,000 random cases, 23,606 nested comparisons identical, 16,394 non-nested runs, none short of the exhaustive optimum;
- `fixed` (with text keys too), `exclude`, a player listed twice, empty slots, an empty roster, tie order and the order totals are added in each have their own test.

**Today's copies.** While a copy still exists, `tests/test_lineup.TodaysCopies` checks that the one module gives the same lineup on this league's slots, on 150 random rosters each: `model._fill` (with locks, written as row L4), `bid_value` (row L6), `future`, `wrap`, `grade_ledger` (same set of starters), `trades.lineup_points`, `trade_tools.lineup_assign` and `league_sim.best_lineup`. All eight agree, and the three totals (`bid_value`, `trades`, `trade_tools`) are the same float, not just close. Each check skips once its copy is gone; the class is deleted with the last one.

**Speed.** Microseconds a lineup, best of 5 to 7 runs. League odds: a 14-player roster on this league's 9 slots, 200 rosters. Trades and bids: a 12-player roster, 500 rosters.

| What | Old copy | The one module |
|---|---|---|
| `league_sim.best_lineup`, the whole call (player moments + selection) | 141 | – |
| `league_sim`'s selection alone (moments already known) | 5.7 | 4.2 (`LU.pick`, row L9) |
| `bid_value.best_lineup` | 7.2 | 5.2 (`LU.pick_total`, row L6); 8.4 with the friendly `LU.lineup_points` |
| `trades.lineup_points` | 5.5 | 4.0 (`LU.best_total` with `floors=`, row L14); 5.5 without `floors=` |
| `trade_tools.lineup_assign` | 6.4 | 10.3 (`LU.lineup_points`, row L15) |
| `LU.best_lineup`, the friendly form with reader functions | – | 8 |
| `LU.pick`, general path (`WRRB_FLEX` + `REC_FLEX`) | – | 45 |

- The selection is 4% of `league_sim.best_lineup`'s time; the rest is `player_moments`.
- **The hot loops must use the index forms** (`LU.pick`, `LU.pick_total`, `LU.best_total`): `bid_value.best_lineup` runs 34,800 times for one board. With the friendly form there, `tests.test_offline` took 21.2 s instead of 14.4 s; with `LU.pick_total` it takes 12.5 s.
- `trade_tools.lineup_assign` is the one row that gets slower a call (L15, the friendly form). With every row applied `tests.test_trade_tools` took 13.2 s against 14.2 s before, so it isn't a hot loop; if it becomes one, write it with `LU.pick_total` as L6 is.
- The general path is about 10 times slower and runs only in a league whose slots aren't nested.

## 4. Statuses

### 4.1 Every status string, by source

Counts are from the cached files (the Sleeper player file of 29 Nov 2026; nflverse injury reports and weekly rosters, 2020–26).

| Source | Values |
|---|---|
| Sleeper `injury_status` | none 11,364; IR 296; Questionable 244; Out 208; NA 92; PUP 20; Sus 3; COV 2. In the code but not in the file: Doubtful, Suspended, NFI, DNR |
| Sleeper roster `status` | Active 8,302; Inactive 3,650; Injured Reserve 227; none 45 (the 32 team defenses and 13 entries with no position); Physically Unable to Perform 3; Practice Squad 1; Non Football Injury 1 |
| nflverse `report_status` | blank 20,774; Questionable 9,711; Out 7,157; Doubtful 998; Note 6 |
| nflverse `practice_status` | Full Participation in Practice 18,097; Did Not Participate In Practice 10,789; Limited Participation in Practice 9,539; blank 220; Note 1 |
| nflverse weekly roster `status` (QB, RB, WR, TE, K) | ACT, DEV, RES, INA, CUT, RET, NWT, UFA, RSR, EXE, TRC, RSN, SUS, TRD, E14, PUP, RFA, E01, TRT |
| Sleeper `practice_participation` | "Out" once; recorded in the ledger, read nowhere |
| Made by the app | `"IR (off report)"`: `matrix.py:551` labels a row that way when the player is missing games while off the report. 1,678 rows in the 113 cached matrix-row files (2020–26), chance of playing at most 0.245. It reaches `league_sim` (`league_sim.py:572`), `news.features` (`own_model.py:955`) and the ledger through the row's `status` |
| Sleeper, with a reason in brackets | `"Out (Coach's Decision)"`: named in the code (`qb_context.py:401`, `returns.py:141`); none in the cached file |

A missing roster status (the 45) is healthy in the table, as it should be: a team defense has no roster status. Four players in the file have `injury_status` Out on roster status Inactive (none at a fantasy position on an NFL team); 4.3 says which category wins.

### 4.2 Status × module, as the code stands

Produced by calling each module. "this/next" is this week and next week.

| Rule | none | Questionable | Doubtful | Out | IR | PUP | Sus | Suspended | NFI | NA | DNR | COV |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `matrix.merge_live_report` stores (`matrix.py:408`) | – | Questionable | Doubtful | Out | Out | Out | Out | Out | NFI | NA | DNR | COV |
| Chance of playing (`features.py:149`) | 1 | 0.57 | 0 | 0 | 0 | 0 | 0 | 0 | **0.6** | **0.6** | **0.6** | **0.6** |
| `qb_context.sleeper_status` (`:401`) | – | Questionable | Doubtful | Out | IR | PUP | Sus | Suspended | – | – | – | – |
| Expected starting QB (`qb_context.py:55, 267`) | starts | starts | skipped | skipped | skipped | skipped | skipped | skipped | **starts** | **starts** | **starts** | **starts** |
| Lineup pool (`model._available`, `:958`) | in | in | out | out | out | out | out | out | **in** | out | out | out |
| `model.UNAVAILABLE` (`:35`), `sim.UNAVAILABLE` (`:55`) | – | – | – | out | out | out | out | out | **–** | out | out | out |
| Rule 3 on the board (`model.OUT_STATUSES`, `:280`) | – | – | out | out | out | out | out | **–** | **–** | **–** | **–** | **–** |
| Rule 3 in the matrix rows (chance under 0.5, `matrix.py:503`) | – | – | out | out | out | out | out | out | **–** | **–** | **–** | **–** |
| Vacated usage (`matrix.py:270`) | – | – | gone | gone | gone | gone | gone | gone | **–** | **–** | **–** | **–** |
| Teammate out, gambles (`spikes.py:35`) | – | – | out | out | out | out | out | out | **–** | **–** | **–** | **–** |
| Defense card, live (`def_absences.py:49`) | – | – | out | out | out | out | out | out | **–** | out | out | out |
| OL absences, live (`def_components.py:44`) | – | – | out | out | out | out | out | **–** | **–** | out | out | out |
| Later weeks, league odds (`league_sim.py:72`) | 1 | 1 | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 | **1** | 0.5 | 0.5 | 0.5 |
| Later weeks, trades (`trades.py:592`) | 1 | 1 | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 | **1** | 0.5 | 0.5 | 0.5 |
| Waiver lineup entry, 10 points this/next (`waivers.py:436`) | 10/10 | 10/10 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | **10/10** | 0/5 | 0/5 | 0/5 |
| *After job 2a:* later weeks, trades and bids (`waivers.absent_share`) | 1 | 1 | 0.5 | 0.5 | 0 | 0 | 0 | 0 | 0 | **0.5** | **0.5** | **0.5** |
| *After job 2a:* waiver lineup entry this/next (`waivers.lineup_entry`) | 10/10 | 10/10 | 0/5 | 0/5 | 0/0 | 0/0 | 0/0 | 0/0 | **10/0** | 0/5 | 0/5 | 0/5 |
| Future lineups, 10 points next week (`future.py:55`) | 10 | 10 | 10 | 10 | 0 | 0 | 0 | 0 | 0 | **10** | **10** | **10** |
| Coming weeks this/next (`coming.py:27`) | – | – | doubtful/– | out/– | IR/IR | PUP/PUP | susp./susp. | susp./susp. | NFI/NFI | **–/–** | **–/–** | **–/–** |
| Confirmed off the report (`returns.py:43`) | – | – | – | – | IR | IR | IR | IR | IR | IR | IR | IR |
| "is out" in the lineup line (`suggestions.py:181`) | – | – | out | out | out | – | – | – | – | – | – | – |
| Status chip on the page (`index.html:847`) | – | amber | red | red | red | red | red | red | **amber** | **amber** | **amber** | **amber** |

Other lists with the same strings: `qb_avail.py:40` `SOFT_OUT` (a copy of `qb_context`'s), `waivers.py:425` `LONG_OUT` (a copy of `trades`' and `league_sim`'s), `coming.py:18` (a copy of `future`'s), `features.py:30` `SOFT` (unused).

**Disagreements** (bold above):

1. **NA, DNR, COV** (QB-9, MX-3). Out for the lineup pool, waivers, the matchup simulation and both defense lists. But the projection gives them a 60% chance of playing (`merge_live_report` stores the raw string and `PlayProbability.p` doesn't know it), a QB with one stays the expected starter, his teammates get no rule-3 or vacated adjustment, and Future lineups and Coming weeks count him as healthy.
2. **NFI.** Out only in `future`, `coming` and `returns`. Elsewhere he is in the lineup pool with a 60% chance of playing. After job 2a he also counts 0 in later weeks for trades and bids, while still startable this week (10/0 above).
3. **Suspended** (spelled out). Missing from `model.OUT_STATUSES` and `def_components.SLEEPER_OUT`; present as "Sus" in both.
4. **Out and Doubtful in later weeks.** Half value in trades, waivers and league odds; full value in Future lineups (unless a return timeline has already discounted the weeks). Job 2a made trades and waivers one rule (`waivers.absent_share`: a reserve list 0, the rest half). League odds still halves a reserve list (`league_sim.py:72`), and Future lineups still shows Out and Doubtful in full.
5. **The IR slot.** `trades.py:615` reads the league's `reserve_allow_*` settings and always allows IR only. `waivers.py:1217` says "he can go in the IR slot" for IR and PUP, whatever the settings.
6. **The roster status.** `model._unavailable_names` (`:1568`) reads "Inactive" and "Injured Reserve". `waivers.py:1080` treats anything but "Active" as hurt. Nothing else reads the field.
7. **Practice.** The same three-word reader is written out three times (`features.py:144`, `news.py:58`, `qb_avail.py:43`) and a fourth time as text (`wrap.py:196`). They agree.
8. **"Note".** `news.py:81` reads it as no status. `news.py:144` (this week's row), `qb_proj.py:518` and `qb_avail.py:74` read it as a listing. The chance-of-playing table keys on it, and a key it hasn't learned falls to the unknown listing's 0.6: the two cached rows with the status (a QB and a WR, neither with a practice entry) read 0.93 and 0.60. It is 6 report rows, all in 2024. The table says healthy; row S35 is the fix, and it moves training rows, so it needs the full check.
9. **`"IR (off report)"`** is in no list. League odds halves his later weeks only because his chance of playing is under 0.3 (it is, in all 1,678 cached rows); `news.py:145` catches it with `startswith("IR")`.

### 4.3 The one table and the rule chosen

`scripts/status.py` maps every string in 4.1 to one of six categories. The questions the app asks are predicates on the category. **Import it as `AV`** (5.0 says why).

| Category | Strings | `is_out_now` | `expected_out` | `is_long_term` | `report_status` |
|---|---|---|---|---|---|
| `healthy` | none, Active, ACT, Note, Probable | no | no | no | none |
| `questionable` | Questionable, and any string not in the table | no | no | no | Questionable |
| `doubtful` | Doubtful | no | yes | no | Doubtful |
| `out_this_week` | Out, INA | yes | yes | no | Out |
| `long_term` | IR, PUP, NFI, Sus, Suspended, COV, Injured Reserve, Physically Unable to Perform, Non Football Injury, RES, SUS, RSN | yes | yes | yes | Out |
| `not_with_team` | NA, DNR, Inactive, Practice Squad, DEV, CUT, RET, RSR, NWT, EXE, E01, E14, UFA, RFA, TRC, TRD, TRT | yes | yes | yes | Out |

Other helpers: `norm`, `known`, `category`, `severity`, `more_serious`, `merge(report, live)`, `player_category(sp)` and `player_out_now(sp)` (both Sleeper fields), `known_p_play`, `reason` (the page's words), `ir_slot_ok(status, league_settings)`, `practice(text)`, `likely_out(status, p_play)`, `out_now(entries, gone)`.

**The rule, where today's lists disagree.** CLAUDE.md says "the more serious of the nflverse report and Sleeper's status counts" and "value = chance of playing × value if he plays".

- **NA, DNR, COV, NFI and Suspended are out this week, everywhere.** Chance of playing 0, never in the lineup pool, skipped as the expected starting QB, out for the defense card, and out for his teammates' roles. `model.UNAVAILABLE` already says this for NA, DNR and COV; the projection and the QB context did not follow it.
- **Doubtful is expected out, not ruled out.** He played under 1% of the time over 2020–25, so he is never started and counts as out for his teammates. His chance of playing still comes from the learned table.
- **Out is this week only.** A reserve list (IR, PUP, NFI, suspended, COV) and a player who isn't with the team (NA, DNR, practice squad) are long term: 0 in every coming week until news gives a return.
- **A string nobody has listed is questionable.** The learned table has always given an unknown listing 0.6. `known()` lets a caller warn. No such string is in the data today.
- **Letter case and a reason in brackets don't matter.** "OUT", "out" and "Out (Coach's Decision)" are Out. So `"IR (off report)"` is IR: expected out and long term. Its chance of playing is the learned chance of being back that the row already carries.
- **Both Sleeper fields, the longer absence.** `player_category` takes the more serious of `injury_status` and the roster `status`. When both rule him out, the one that also rules out the coming weeks counts: Out on an Injured Reserve or Inactive roster status is long term.
- **The IR slot follows the league's settings**, with IR, PUP and NFI always allowed. This last part needs confirming in the Sleeper app (open question 1).

### 4.4 Rule 3's `out_now`: three definitions, one (BM-12)

| Where | Who is out | Questionable, no practice (45% play) | Suspended, NFI, NA, DNR, COV | Traded or released | Absent, off the report |
|---|---|---|---|---|---|
| Board: `model.out_now_from_statuses` (`:283`) | Sleeper status Out, IR, PUP, Sus, Doubtful | no | no | **yes** (live only) | no |
| Rows: `matrix.week_rows` (`:503`) | chance of playing under 0.5 | **yes** | no (0.6) | no | **yes** |
| `own_model` (`:852, 879, 918`) | chance of playing under 0.5, among core teammates | **yes** | no (0.6) | no | follows the rows |

The learned table behind the 0.5 line, 2020–25: Questionable with no practice 0.451, limited 0.60, full 0.64; Doubtful 0.00; Out 0.00.

**The one definition** is `out_now(entries, gone)` in `status.py`. A player is expected out when:
1. his status rules him out (`is_out_now`), whatever chance of playing came with it; or
2. his chance of playing is under `OUT_NOW_P` (0.5), where one is known; or
3. no chance is known and his status is `expected_out` (Doubtful).

`gone` adds players no longer with the team. That is the rule the rule-3 change was tested on (`reports/own_model_exp2.json`), with the status set made consistent.

Step 1 is there so the order the callers are switched in doesn't matter. A caller still on the old chance-of-playing table gives NA, DNR, COV and NFI the unknown listing's 0.6; without step 1 such a teammate would not be out until S1 and S4 had landed.

The traded-or-released part exists only on the board and was never tested. It stays as the `gone` argument, so it can be tested rolling-origin from the nflverse weekly rosters before it is kept (open question 2).

## 5. Migration map

### 5.0 How to paste these rows

**One import convention, in every caller:**

```python
import lineup as LU
import status as AV
```

Never `import lineup` or `import status` bare. `lineup` and `status` are local variables or parameters in the very functions these rows edit, and there the bare module name is the local list or string. Review, 30 Nov: the first version of this map called the table by its bare module name. Pasted at `def_components.py:457`, where the player's status is a local called `status`, that raised `AttributeError: 'NoneType' object has no attribute 'expected_out'` in 11 tests; at `returns.py:144` it raised `UnboundLocalError`.

- `status` is a parameter or local in `features.PlayProbability.p` (`:149`), `waivers.lineup_entry` (`:440`), `returns.absence` (`:151`), `def_absences.py:250`, `def_components.py:454`, `build_board.main` (`:268`) and, until job 2a, `trades.py:591, 628`.
- `lineup` is a parameter or local in `model._swap_plan` (`:1616`), `future.best_lineup` (`:82`), `suggestions._week_parts` (`:142`) and every `suggestions.week_*` rule.
- `ST` (the tests' first choice) is `stats` in eight scripts, so the table is `AV`, for availability.
- `tests/test_status.py` and `tests/test_lineup.py` check that nothing in `scripts/` binds `AV` or `LU` to anything else, and that this section calls the two modules only by those names and only with functions that exist.

**Line numbers** are as of commit `ecf9c8c`. Job 2a (`224f703`, another worktree, not merged here) moves lines in `model.py`, `trades.py` and `waivers.py`; a row gives the new line as [2a: n]. 5.3 covers the sites job 2a rewrote or added. Job 2a was still being worked on when this was written, so before starting, list what is left to switch:

```
grep -nE "SOFT_OUT|UNAVAILABLE|OUT_STATUSES|LONG_OUT|SEASON_OUT|LIVE_IR|SLEEPER_OUT|WEEK_OUT|SLOT_ELIGIBLE|\bELIG\b|FLEX_SLOTS|DEFAULT_SLOTS|LINEUP_MIN" scripts/*.py
```

Every hit outside `lineup.py` and `status.py` is a row below or a reader added since.

**The trial run.** Every row marked ✔ was pasted as written into a scratch copy of this worktree, with the two imports added to each file, and the offline gate run there:

| Copy | Rows applied | Gate + the two new modules | Fixture board (`tests.test_offline.board()`) |
|---|---|---|---|
| This worktree (`ecf9c8c` + this job) | every ✔ row | 786 tests, 1 failure: `tests/test_team_news.py:169`, predicted by S4 | identical, byte for byte |
| The same on job 2a (`224f703`) | every ✔ row, 5.3's in place of the rows it replaces | 845 tests, 2 failures: that one, and `tests/test_trades.py:505`, predicted by S19 | identical, byte for byte |

The gate takes the same time with the rows applied (58 to 60 s, against 60 s before). The rows without a ✔ are the page (L19, S34), a refit (L22), a wording change to agree first (L23), and the two left alone on purpose (S30, S35).

"Unchanged" means the same output on any league whose slots are nested, which includes this one.

### 5.1 Lineups

| # | Caller | Replace with | Output |
|---|---|---|---|
| L1 ✔ | `model.py:37` `SLOT_ELIGIBLE` | `SLOT_ELIGIBLE = LU.SLOT_ELIGIBLE` (kept while `wrap.py:26` and `backtest.py:32` import it from `model`; delete it after L10 and L11) | Unchanged. The values are tuples, not sets; every reader only asks `in` |
| L2 ✔ | `model.py:992` [2a: 1157], `waivers.py:1117` [2a: 1165], `wrap.py:535`, `backtest.py:187`, `league_sim.py:554`, `trades.py:817` [2a: 823], `league_backtest.py:121`, `bid_value_eval.py:100, 244` | `slots = LU.starting_slots(<the same roster_positions expression>)`. `grade_ledger.py:293`: `starting = LU.starting_slots(slots)` | Unchanged. A league with taxi spots no longer gets an unfillable `TAXI` slot in the first four |
| L3 ✔ | `trades.py:733` [2a: 739] | `slots = LU.starting_slots(inp.league["roster_positions"], skip=("K", "DEF"))` | Unchanged |
| L4 ✔ | `model.py:1591` `_fill`, the body | `pool = [p for p in players if _available(p)]`; `ids = LU.best_lineup(slots, pool, lambda p: _score(p, current), fixed=fixed, exclude=exclude)`; `return list(zip(slots, ids))`. Job 2a's version is in 5.3 | Unchanged (checked with locks) |
| L5 ✔ | `model.py:1647-1648` [2a: 1819] | `if LU.can_start(q["pos"], sl) and LU.can_start(b["pos"], sl):` in place of the `el = ...` line and the test under it | Unchanged |
| L6 ✔ | `bid_value.py:105` `best_lineup`, the body; then delete the table at `:41` | `good = [p for p in players if (pts.get(p["id"]) or 0) > 0]`; `total, picks = LU.pick_total(slots, [p["pos"] for p in good], [pts[p["id"]] for p in good])`; `return total, {j: good[i]["id"] if i >= 0 else None for j, i in enumerate(picks)}`. `bid_value_eval.py:167, 263`: `el = LU.eligible(slots[i] if i < len(slots) else "FLEX")` | Unchanged, the same float. The hot loop: don't use the friendly form here (section 3). `lineup.py` imports nothing, so the reason for the copy ("imports nothing heavy") is gone |
| L7 ✔ | `future.py:70` `best_lineup`, the body; then delete `ELIG` at `:26` | `ids = LU.best_lineup(slots, pool, lambda q: q["proj"], above=0)`; `by = {q["id"]: q for q in pool}`; `lineup = [{"slot": s, **(by[i] if i is not None else {"id": None, "name": None, "pos": None, "proj": 0.0})} for s, i in zip(slots, ids)]`; `bench = sorted(LU.bench(pool, ids), key=lambda q: -q["proj"])`; `return lineup, bench`. Line 111: `ok = LU.eligible(l["slot"])`. Line 140: `LU.can_start(q["pos"], l["slot"])` | Unchanged |
| L8 ✔ | `future.py:29, 164`, `coming.py:17, 41` | `slots = LU.starting_slots((board.get("league") or {}).get("roster_positions")) or [l.get("slot") for l in board.get("lineup") or [] if l.get("slot")]`; `if not slots: return None`; delete `DEFAULT_SLOTS` | Unchanged on a real board (`board["league"]["roster_positions"]` is set at `model.py:1365` [2a: 1520]). A board with neither gets no block instead of this league's lineup. No test fixture needed changing |
| L9 ✔ | `league_sim.py:86-95`, from `cand.sort(...)` to `return out`; then delete the table at `:37` | `picks = LU.pick(slots, [c[0]["pos"] for c in cand], [c[1] for c in cand])`; `return [cand[picks[j]] for j in LU.fill_order(slots) if picks[j] >= 0]` | Unchanged: the same players in the same order, so `team_dist` sums in the same order |
| L10 ✔ | `wrap.py:207` `best_lineup`, the body | `return LU.best_lineup(slots, pool, value, pos=pos)`. Lines 225-227: drop the `el = ...` line and test `LU.can_start(pos.get(b), slots[i])` | Unchanged |
| L11 ✔ | `backtest.py:151` `lineup_points`, the body | `ids = LU.best_lineup(slots, pool, value, pos=pos)`; `return sum(value.get(p, 0) for p in ids if p is not None), ids` | Same lineup. The total is summed in slot order, so its last bits can differ (a research script) |
| L12 ✔ | `grade_ledger.py:248` `_feasible`, the body; then delete the table at `:45` | `return LU.feasible([pos for _, pos in players], slots)` | Unchanged |
| L13 ✔ | `grade_ledger.py:266` `best_lineup`, the body | `ids = LU.best_lineup(slots, list(pool), {k: v[1] for k, v in pool.items()}, pos={k: v[0] for k, v in pool.items()})`; `return [i for i in ids if i is not None]` | Same players and total. `lineup_grade`'s `best.ids` (`:313`) is then in slot order, not best first |
| L14 ✔ | `trades.py:132` `lineup_points`, the body; then delete the table at `:59` | Add a last parameter `floors=None`. Body: `good = [c for c in cands if c[1] is not None and c[1] > 0]`; `return LU.best_total(slots, [c[0] for c in good], [c[1] for c in good], repl, floors)`. In `League.__init__` after `self.repl` (`:178`): `self.floors = LU.slot_floors(self.slots, self.repl)`. In `lineup_value` (`:197`) pass `self.floors` | Unchanged, the same float. With `floors` kept on the league it is quicker than today (section 3) |
| L15 ✔ | `trade_tools.py:115` `lineup_assign`, the body | `good = sorted((c for c in cands if c[2] is not None and c[2] > 0), key=lambda c: c[0])`; `total, rows = LU.lineup_points(slots, good, lambda c: c[2], pos=lambda c: c[1], key=lambda c: c[0], replacement=repl)`; `return total, [rows[j] for j in LU.fill_order(slots)]` | Unchanged, the same float (ties by id kept by sorting first) |
| L16 ✔ | `suggestions.py:235` | `pool = [(sl, s) for sl, s in starters if LU.can_start(p.get("pos"), sl)]` | Unchanged |
| L17 ✔ | `suggestions.py:189, 347`; then delete `ELIG` at `:36` | Line 189: `LU.share_slot(x.get("pos"), p.get("pos"), [sl for sl, _ in lineup])` in place of the `ELIG ... & ELIG ...` test. Line 347: `if not LU.share_slot(p.get("pos"), pos, [l.get("slot") for l in b.get("lineup") or []]):` | **Changes.** A QB is no longer paired with, or covered by, an RB, WR or TE. A lone QB's bye now reads "No bench player can fill his slot that week: look on waivers". No test covers it today: add one |
| L18 ✔ | `coming.py:43`; then delete `FLEX_SLOTS` at `:14` | `flex = [LU.eligible(s) for s in slots if s in LU.FLEX_SLOTS and set(LU.eligible(s)) <= set(BASE)]` | Unchanged. The `<= set(BASE)` part keeps an `IDP_FLEX` slot out, as today; without it `spare[p]` at `:65` raises `KeyError`. For an exact count on any slot mix, count the slots `LU.pick(slots, <positions of the available players>, [1.0] * n)` fills |
| L19 | `index.html:521, 1834-1888` | Stay: the page can't import Python. Keep `lineupPoints` and `lineupAssign` on the same rule as L14 and L15 | Unchanged. If a league's slots aren't nested, the JavaScript greedy would disagree with Python: send `LU.is_nested(slots)` in the engine payload and hide the analyser when it is false |
| L20 ✔ | `waivers.py:28` `LINEUP_MIN` and `can_drop` (`:1047-1052`) [2a: 1092-1097] | Above `can_drop`: `skill_slots = [s for s in LU.starting_slots(inp.league["roster_positions"]) if set(LU.eligible(s)) <= set(SKILL)]`; `lineup_min = {pos: skill_slots.count(pos) for pos in SKILL}`. Its last line: `return all(cnt[k] >= v for k, v in lineup_min.items()) and len(left) >= len(skill_slots) - 1`. Delete `LINEUP_MIN` | Unchanged here: RB 1, WR 2, TE 1 and 6 − 1 = 5. Another league gets its own minimums |
| L21 ✔ | `trades.py:1065` [2a: 1071] `need = {QB 1, RB 2, WR 3, TE 1}` | `need = starter_counts(L)`, a new function beside it: for each roster, `ps` = its `TRADE_POS` players and `vals` = each one's mean weekly value; count the position of every index `LU.pick(L.slots, [p["pos"] for p in ps], vals)` returns; the answer is `{pos: max(1, round(count / len(L.R)))}`, kept on `L` | Unchanged on the saved board of 30 Nov (Week 12): the count is QB 1.0, RB 2.0, WR 3.0, TE 1.0 a roster. It follows the league's slots and can move by one when rosters do |
| L22 | `keepers_fit.py:155` (offline fit) | `slots = LU.starting_slots(league["roster_positions"])`, `n = number of teams`; `need = {pos: n * slots.count(pos) for pos in K.POSITIONS}`; the flex pool is `n * len(flex slots)` of the best left at the positions `LU.eligible` gives for them | Unchanged for this league's shape. It is a fit: refit and check `data/keepers_params.json` is identical before committing |
| L23 | `coming.py:74` the words `RB/WR/TE` | `"/".join(...)` of the positions in `flex`, in `BASE` order | Unchanged here. Wording for another league |

L21's function, as it was run:

```python
def starter_counts(L: League) -> dict:
    """How many of each position a best lineup starts in this league: the average over the
    rosters, each by its players' mean weekly value (at least 1)."""
    if "starter_counts" not in L.__dict__:
        n = {pos: 0 for pos in TRADE_POS}
        for r in L.R.values():
            ps = [L.P[p] for p in r["players"] if L.P[p]["pos"] in TRADE_POS]
            vals = [statistics.mean([v for v in p["weekly"].values() if v is not None] or [0.0]) for p in ps]
            for i in LU.pick(L.slots, [p["pos"] for p in ps], vals):
                if i >= 0:
                    n[ps[i]["pos"]] += 1
        L.starter_counts = {pos: max(1, round(k / max(1, len(L.R)))) for pos, k in n.items()}
    return L.starter_counts
```

Order suggested: L1–L3 (tables and slot lists), then L4–L5 (this week), L6–L8 (waivers, future, coming), L9 (league odds), L10–L13 (wrap, ledger), L14–L15 (trades, with the page's parity tests), L16–L18 (suggestions; the only one that changes text), L20–L23 (the hard-coded shapes). Delete each `TodaysCopies` check with its copy.

### 5.2 Statuses

Every status list a row empties is deleted with it; `tests/test_status.py`'s legacy check skips a list once it is gone.

| # | Caller | Replace with | Output |
|---|---|---|---|
| S1 ✔ | `features.py:150` `PlayProbability.p` | `if AV.is_out_now(status):` in place of `if status in ("Out", "IR", "PUP", "Sus", "Suspended"):`. Keep the rest, and keep `key` on the raw status | **Changes, live only:** NFI, NA, DNR, COV go from 0.6 to 0 (MX-3). The learned table is identical: the reports hold only Questionable, Doubtful, Out and Note, so no training row moves |
| S2 ✔ | `features.py:145-147` `key`, `news.py:59-60` `_prac`, `qb_avail.py:44-45` `practice_group` | `features`: `return f"{status or 'none'}|{AV.practice(practice)}"`. The other two: `return AV.practice(p)` | Unchanged on every string in the data. The short forms "DNP" and "Out" (Sleeper's `practice_participation`, read nowhere today) read as "dnp" in the table and as "none" in the three copies |
| S3 ✔ | `features.py:30` `SOFT` | delete (unused) | Unchanged |
| S4 ✔ | `matrix.py:408-421` `merge_live_report`, the loop | `for sid, sp in sleeper_players.items():` `g = id_map.get(sid)`; `if not g: continue`; `old, prac = report.get(g, (None, None))`; `new = AV.merge(old, sp.get("injury_status"))`; `if AV.severity(new) > AV.severity(old): report[g] = (new, prac)`. Drop the `from qb_context import ...` line | **Changes:** NA, DNR, COV and NFI are stored as "Out" (was the raw string, and only when the report didn't list him). An unknown string becomes "Questionable". `tests/test_team_news.py:169` asserts `("NA", None)` and must become `("Out", None)` |
| S5 ✔ | `matrix.py:270` | `if AV.expected_out(st) and d.last_team.get(g) == team` | Unchanged after S4's merge; gains the four statuses through it |
| S6 ✔ | `matrix.py:505-514`, both loops | `def chance_(g_, last_):` `st_, pr_ = report.get(g_, (None, None))`; `p_ = pplay.p(st_, pr_)`; `back_ = absent(g_, last_["team"]) if st_ is None and p_ >= AV.OUT_NOW_P else None`; `return g_, st_, p_ if back_ is None else min(p_, back_)`. Then `d.out_now = AV.out_now(chance_(g_, last_) for g_, last_ in recent_players.items())` | Unchanged (same 0.5 line; the off-report absence goes in as his chance of being back). Before S4 it also counts a teammate whose raw status is NA, DNR, COV or NFI, which is where S4 takes it anyway |
| S7 ✔ | `qb_context.py:398-406, 420-422` | In `apply_live_status`: `new = AV.norm(st)`; `old = ctx.status.get((season, week, g))`; `if AV.severity(new) > AV.severity(old):`. Delete `SEVERITY` and `sleeper_status` (only `matrix.py:408` imports them: S4) | **Changes:** a QB Sleeper lists NA, DNR, COV or NFI gets that status, so he is skipped as the expected starter (QB-9). Stored strings for the others are as today. An unknown string is stored as written and counts as questionable (was ignored); none in the data |
| S8 ✔ | `qb_context.py:55, 267, 273, 277, 282`, `qb_avail.py:40, 64` | `AV.expected_out(self.status.get((s, w, g)))` for `... in SOFT_OUT`, and `not AV.expected_out(...)` for `... not in SOFT_OUT` (`qb_avail`: `self.ctx.status.get(...)`) | Unchanged for report statuses; follows S7 live |
| S9 ✔ | `qb_avail.py:74`, `qb_proj.py:518` | `AV.is_questionable(st)` in place of `st == "Questionable"` | Unchanged for every string in the data. An unknown string moves from "other" / "listed" to questionable; there is none today |
| S10 ✔ | `model.py:960-961` `_available` [2a: 1078] | `and not AV.expected_out(p["injury"]["status"])` in place of the two status lines. Delete `UNAVAILABLE` (`:35`) once S11, S12 and S20 are done | **Changes:** an NFI player leaves the lineup pool |
| S11 ✔ | `model.py:1289, 1296` [2a: 1444, 1451] | `lvl = "high" if AV.expected_out(st) else "medium"`; `... and not AV.is_out_now(st):` | **Changes:** NFI is flagged high and loses the re-aggravation note |
| S12 ✔ | `model.py:1568-1571` `_unavailable_names` [2a: 1723-1726] | `if nflverse_team(sp.get("team")) == team and AV.player_out_now(sp):`; `... and AV.is_out_now(r["report_status"]):` | **Changes:** adds NFI and the roster statuses Physically Unable to Perform, Non Football Injury and Practice Squad |
| S13 ✔ | `model.py:280-313` `out_now_from_statuses` | Live branch: start `entries, moved = [], set()`; per player `entries.append((g, sp.get("injury_status"), None))` and `if g in last and (nflverse_team(sp.get("team")) if sp.get("team") else None) != last[g][1]: moved.add(g)`; `return AV.out_now(entries, gone=moved)`. Replay: `return AV.out_now((r.get("gsis_id"), r.get("report_status"), None) for r in inp.injuries or [] if int(r.get("week") or 0) == inp.week)`. Delete `OUT_STATUSES` | **Changes, live only:** adds Suspended, NFI, NA, DNR, COV. The replay is unchanged. See 5.4 for the full fix |
| S14 ✔ | `model.py:1642, 1676` [2a: 1814, 1848] | `AV.is_questionable(b["injury"]["status"])`, `AV.is_questionable(q["injury"]["status"])` | Unchanged for every string in the data. An unknown string now counts as questionable; there is none today |
| S15 ✔ | `sim.py:55, 558, 566, 632, 644`, `league_sim.py:152` | `AV.is_out_now(<the status expression>)` in place of `<it> in UNAVAILABLE` | **Changes:** adds NFI |
| S16 ✔ | `league_sim.py:42, 72` | `return 0.5 if AV.expected_out(p.get("status")) or p.get("p_play", 1.0) < 0.3 else 1.0` | **Changes:** adds NFI. `"IR (off report)"` is now halved by its status as well as by its chance of playing; the same number, since all 1,678 cached rows are under 0.3. A reserve list still counts half here and 0 in `waivers.absent_share` (open question 3) |
| S17 ✔ | `trades.py:62, 592, 657, 709` | `AV.expected_out(status)` / `AV.expected_out(sp.get("injury_status"))` in place of `... in LONG_OUT`. **Job 2a removed three of the four sites: use 5.3** | **Changes:** adds NFI |
| S18 ✔ | `trades.py:615-617, 698` [2a: 649-651, 700] | Delete `ir_ok_status`; `"ir_ok": AV.ir_slot_ok(sp.get("injury_status"), st)` (`st` is the league's settings there) | **Changes:** PUP and NFI become IR-slot eligible; "Suspended" reads `reserve_allow_sus`. Confirm first (open question 1) |
| S19 ✔ | `waivers.py:425, 441-442, 456` `lineup_entry` | `and not AV.expected_out(status)` in place of the `UNAVAILABLE` / `"Doubtful"` line; `elif AV.expected_out(status):` for `elif status in LONG_OUT:`. **Job 2a rewrote the second: use 5.3** | **Changes:** adds NFI |
| S20 ✔ | `waivers.py:1080-1081` [2a: 1128-1129] | `ruled_out = AV.is_out_now(sp.get("injury_status"))`; `injured = ruled_out or sp.get("status") != "Active"`; `if injured and (ret is None or not ruled_out):`. Keep the name `injured` (line 1092 reads it) and the roster-status test as written: a missing roster status counts as hurt there today, and as healthy in the table. Then drop `UNAVAILABLE` from the import at `:18` | **Changes:** adds NFI |
| S21 ✔ | `waivers.py:1217` [2a: 1265] | `if AV.ir_slot_ok(sp.get("injury_status"), inp.league.get("settings"))` | **Changes:** the stash note follows the league's settings (here Out, Doubtful and COV also qualify) |
| S22 ✔ | `waivers.py:286` | `and AV.is_out_now(r["report_status"])}`. Leave `waivers.py:1284` [2a: 1332] and `backtest.py:137` (`sp.get("status") != "Active"`, a kicker's roster status) as written | Unchanged |
| S23 ✔ | `future.py:30, 55-56` | `if AV.is_long_term(st) or p.get("slot") == "IR" or p.get("on_ir"):` `return 0.0, AV.reason(st) if AV.is_long_term(st) else "IR"` | **Changes:** NA, DNR and COV are 0 in every coming week (were full value), with the words "not on the active roster", "did not report", "COVID list". The same words as today for IR, PUP, NFI and suspended, and for a player in the IR slot with any other status ("IR") |
| S24 ✔ | `coming.py:18-19, 27-30` | The same two lines, returning the words alone; then `if week == now and AV.expected_out(st): return AV.reason(st)` | **Changes:** NA, DNR and COV count as unavailable |
| S25 ✔ | `spikes.py:35, 205, 215` | Line 205: `or not AV.expected_out(sp.get("injury_status")):`. Line 215: `"status": _is_words(m["status"])`, with, in place of `OUT_STATUSES`: `def _is_words(st):` `r = AV.reason(st)`; `if AV.category(st) == AV.NOT_WITH_TEAM: return "away from the team"`; `return f"on {r}" if r in ("IR", "PUP", "NFI") else "on the COVID list" if r == "COVID list" else r` | **Changes:** NFI, NA, DNR and COV teammates count as out. "is on Sus" becomes "is suspended"; "out", "doubtful", "on IR" and "on PUP" read as today |
| S26 ✔ | `def_absences.py:48, 223, 257` | Line 223: `if AV.expected_out(x["status"]):`. Line 257: `if AV.expected_out(status):`. Delete `OUT_STATUSES`. Keep `SLEEPER_OUT` (`:49`): it is now only the words the card shows ("Sus" as "Suspended"; NA, COV and DNR as "Out") | **Changes, live only:** adds NFI |
| S27 ✔ | `def_components.py:43-44, 457, 460`, `def_components_eval.py:552` | `p = 1.0 if AV.expected_out(status) else 0.0` on both lines. In the eval: `if AV.expected_out(p["status"])` | **Changes, live only:** adds Suspended and NFI |
| S28 ✔ | `returns.py:43, 144, 154-157` | Line 144: `or not AV.is_healthy(live_status))`. Line 154: `confirmed = AV.is_long_term(live_status)`. Lines 156-157: `elif not AV.is_healthy(live_status) and status != "IR":` `status = AV.report_status(live_status)`. Delete `LIVE_IR` | Unchanged for every string in the data (the same eight long-term strings, and Out, Doubtful, Questionable). An unknown string now counts as injury evidence at line 144 and as Questionable at 157 (was ignored); there is none today |
| S29 ✔ | `news.py:80-82, 144-146` | Lines 80-82: `st = AV.report_status(r.get("report_status"))`. Lines 144-146: `st = "Out" if AV.is_out_now(cur[0]) else AV.norm(cur[0])` | Unchanged: every field reads only "any status" and "Questionable or Doubtful", and those are the same for every string, known or not. "Note" on this week's row stays a listing there (4.2, disagreement 8); don't use `AV.report_status` on line 144 without the full check |
| S30 | `news.py:42` `RESERVE = {"RES"}` | **Leave.** `AV.category(x) == AV.LONG_TERM` would add SUS, RSN and PUP roster codes to an adopted input | No change without a full check |
| S31 ✔ | `suggestions.py:181` | `if AV.expected_out((q.get("injury") or {}).get("status"))]` | **Changes wording:** "is out" also for PUP, suspended, NFI, NA, DNR, COV |
| S32 ✔ | `own_model.py:852, 855, 879, 918` | `AV.OUT_NOW_P` in place of the literal `0.5` | Unchanged. It reads the row's chance of playing, so it follows S1 and S4 live |
| S33 ✔ | `wrap.py:196-204` `practice_words`, the body | `return {"dnp": " and missed practice", "limited": " and was limited in practice", "full": " and practised fully"}.get(AV.practice(practice), "")` | Unchanged |
| S34 | `index.html:847` | add `NFI|NA|DNR|COV` to the red-chip test | **Changes:** those chips turn red |
| S35 | `features.py:149` `PlayProbability.p` and `:138` (the learned table) | `if AV.is_healthy(status): status = None` at the top of `p`, and the same before `key` when the table is learned | **Leave until measured.** "Note" stops being a listing: the two rows of 2024 go from 0.93 and 0.60 to 1.0, and 6 report rows leave the learned table. Training rows move, so it needs the full check |

The longer rows, as they were run:

```python
# S4, matrix.merge_live_report
    for sid, sp in sleeper_players.items():
        g = id_map.get(sid)
        if not g:
            continue
        old, prac = report.get(g, (None, None))
        new = AV.merge(old, sp.get("injury_status"))
        if AV.severity(new) > AV.severity(old):
            report[g] = (new, prac)
    return report

# S6, matrix.week_rows
    def chance_(g_, last_):
        st_, pr_ = report.get(g_, (None, None))
        p_ = pplay.p(st_, pr_)
        back_ = absent(g_, last_["team"]) if st_ is None and p_ >= AV.OUT_NOW_P else None
        return g_, st_, p_ if back_ is None else min(p_, back_)
    d.out_now = AV.out_now(chance_(g_, last_) for g_, last_ in recent_players.items())

# S13, model.out_now_from_statuses (the `last` loop above it stays)
    if getattr(inp, "injury_source", None) == "sleeper":
        entries, moved = [], set()
        ...
        for sid, sp in (inp.sleeper_players or {}).items():
            g = idm.get(sid) or sp.get("gsis_id")
            if not g:
                continue
            entries.append((g, sp.get("injury_status"), None))
            if g in last and (nflverse_team(sp.get("team")) if sp.get("team") else None) != last[g][1]:
                moved.add(g)
        return AV.out_now(entries, gone=moved)
    return AV.out_now((r.get("gsis_id"), r.get("report_status"), None) for r in inp.injuries or []
                      if int(r.get("week") or 0) == inp.week)

# S25, spikes.py, in place of OUT_STATUSES
def _is_words(st) -> str:
    """After "is": out, doubtful, on IR, suspended, away from the team."""
    r = AV.reason(st)
    if AV.category(st) == AV.NOT_WITH_TEAM:
        return "away from the team"
    return f"on {r}" if r in ("IR", "PUP", "NFI") else "on the COVID list" if r == "COVID list" else r
```

**Not statuses, left alone:** the roster slot "IR" (`model.py:1021`, `grade_ledger.py:128, 296`, `suggestions.py:144, 233`); "NA" as a missing value in CSV readers (`sources.py`, `calibrate.py`, `own_model.py:760-764` and others); the returns model's own state "IR" (`returns.py:161, 170, 273`, `matrix.py:341`); `matrix.py:551, 590`, which writes and reads the app's own `"IR (off report)"` label.

**Readers that only ask "is there any listing" or pass the string on, left alone:** `model.py:900-912` (the card's injury block), `def_absences.py:193, 260, 577`, `def_components.py:282, 855`, `features.py:200`, `qb_context.py:156, 437`, `league_sim.py:572`, `trades.py:832`, `suggestions.py:265`, `waivers.py:386-389`.

**Research and fit scripts, switch when next touched:** `research_later_weeks.py:128` and `qb_rush_eval.py:109, 137` (`report_status in ("Out", "Doubtful")` is `AV.expected_out`); `keepers_fit.py:625` and `prospect_breakout.py:247` (roster codes CUT and RET: leave, they feed fits).

### 5.3 The sites job 2a rewrote or added (`224f703`)

Job 2a (one rest-of-season path) replaced `trades.LONG_OUT` and `trades._p_later` with one rule in `waivers.py`:

```python
SEASON_OUT = {"IR", "PUP", "NFI", "Sus", "Suspended"}             # later weeks count 0
LONG_OUT = SEASON_OUT | {"Out", "Doubtful", "NA", "DNR", "COV"}   # the rest: later weeks count half
def absent_share(status): return 0.0 if status in SEASON_OUT else 0.5 if status in LONG_OUT else 1.0
```

**`status.py` should absorb both sets.** They are two of the table's questions under other names: `SEASON_OUT` is `is_long_term`, and `LONG_OUT` is `expected_out`. `absent_share` stays where it is (the 0 and the half are job 2a's valuation); only what it asks changes. The table and the two sets differ on three strings: NA, DNR and COV are long term in the table (0 in later weeks, as S23 makes them in Future lineups) and half in `absent_share`.

| # | Caller at `224f703` | Replace with | Output |
|---|---|---|---|
| S19a ✔ | `waivers.py:429-437` `SEASON_OUT`, `LONG_OUT`, `absent_share` | `return 0.0 if AV.is_long_term(status) else 0.5 if AV.expected_out(status) else 1.0`; delete both sets | **Changes:** NA, DNR and COV count 0 in later weeks (were half), for trades (`trades.ros_weekly`, `:620`), bids (`lineup_entry`, `:493`) and drops (`as_drop`, `:450`). `tests/test_trades.py:505` asserts COV 0.5 and must become 0.0. No other string that reaches it changes: it is asked about Sleeper's `injury_status` and the card's status, never the row's `"IR (off report)"` label |
| S19b ✔ | `waivers.py:488` `lineup_entry` | `and not AV.expected_out(status)` in place of `and status not in UNAVAILABLE and status != "Doubtful"` | **Changes:** an NFI player no longer counts this week (he was 10 this week and 0 after: 4.2) |
| S17a ✔ | `trades.py:711` | `or AV.expected_out(sp.get("injury_status")):` in place of `or sp.get("injury_status") in waivers.LONG_OUT:` | Unchanged (`waivers.LONG_OUT` already holds NFI) |
| S8a ✔ | `model.py:890, 900` `qb_out_starter` | `if not AV.expected_out(qc.status.get(key)):`; `if AV.expected_out(qc.status.get((s, w, gsis))):` | Unchanged for report statuses; follows S7 live (a QB listed NA, DNR, COV or NFI is then an out starter too) |
| S8b ✔ | `model.py:909-914` `_qb_backup_row` | `or AV.expected_out(v.get("status")))` in place of the `split(" (")[0] in QC.SOFT_OUT` test; drop the `import qb_context as QC` line | Unchanged ("IR (off report)" is expected out in both) |
| L4a ✔ | `model.py:1762` `_fill`, from `keep = ...` to the end | Keep the two lines that build `pool` (without the fixed and excluded players: `_keep_qbs` needs it that way) and `keep = _keep_qbs(pool, current)`; then `ids = LU.best_lineup(slots, pool, lambda p: _score(p, current, keep), fixed=fixed)`; `return list(zip(slots, ids))` | Unchanged (checked with locks and with QBs our model has no value for) |

`tests/test_status.py` checks both ways once job 2a is merged: `SEASON_OUT` against `is_long_term` (the legacy lists), and `absent_share` against the table for every string (0 only for a long-term status, less than all only for an expected-out one). Both pass on a scratch merge.

### 5.4 What to measure when the statuses switch

- **No training row moves** in S1, S4, S5 or S6: the nflverse reports hold none of NFI, NA, DNR, COV. The matrix and own_model fits are untouched, so no rolling-origin run is needed for those. Confirm with the no-change control (must score exactly 0). S35 is the one row that does move training rows.
- **The order doesn't matter** for rule 3 (4.4, step 1). The end state is the same whichever of S1, S4, S6 and S13 lands first.
- **Live effect today:** 15 fantasy-position players on NFL teams in the cached Sleeper file (13 with roster status Inactive and no injury status, 1 Inactive and Questionable, 1 NA on a practice squad). None is rostered in the league, so no board changes. The 14 Inactive players change only where a caller starts reading the roster status (S12, S20).
- **BM-12, the full fix.** S13 makes the board's status list consistent, but the board still decides by status while the rows decide by chance of playing. To make the role shown equal the role the model used, `build_board` should take `d.out_now` from the matrix rows of the same build: at `model.py:989`, `AV.out_now((gsis, row status, row p_play) for every row of this week, gone=moved)` in place of the status-only entries. That adds Questionable players who missed practice (45%) to the board's list. Compare a saved board before and after: `weighted_share`, `exp_targets`, `vol_pts` and the volume-risk rank for teammates of such players.
- **Traded or released teammates** (the `gone` argument): test rolling-origin from the nflverse weekly rosters before keeping it. A teammate counts as gone when his team changed, or his roster status became `not_with_team`, since his last game.
- **S19a** (NA, DNR, COV from half to 0 in later weeks): compare trade values and bids on a saved board. Today's file has 1 such fantasy-position player on an NFL team, and he isn't rostered.

## 6. Proposed CLAUDE.md wording

For the chief of staff to add when the callers are switched (this job doesn't edit CLAUDE.md):

> - **One lineup rule** (`scripts/lineup.py`, imported as `LU`): slots come from the league's `roster_positions`; the best lineup fills as many slots as it can, then maximises points, ties to the player listed first. Every view (this week, late swaps, waivers, trades, future weeks, league odds, wrap, ledger) calls it; no module keeps its own slot table, fill or lineup shape. Hot loops use the index forms (`pick`, `pick_total`, `best_total`).
> - **One status table** (`scripts/status.py`, imported as `AV`): every Sleeper and nflverse status maps to healthy, questionable, doubtful, out this week, long term or not with the team. Ruled out (chance of playing 0): Out, IR, PUP, NFI, suspended, COV, NA, DNR. Expected out (not started, out for teammates' roles): those and Doubtful. A string not in the table counts as questionable.
> - **Rule 3's "out this week"** is one definition (`out_now` in `status.py`): a status that rules him out, else a chance of playing under 0.5, else Doubtful; plus teammates no longer with the team.

## 7. How this was checked

- `tests/test_lineup.py` (41) and `tests/test_status.py` (30): 71 tests, 70 pass and 1 skips (the check on `waivers.absent_share`, which isn't in this worktree; it runs and passes on a scratch merge with job 2a). The same with numpy hidden.
- The offline gate from `board.yml`: 715 tests pass (1 skipped), as before; this job adds files only. With the two new modules: 786, 2 skipped.
- **The migration map was run** (5.0): every ✔ row pasted into a scratch copy of this worktree and of job 2a's, the gate run on each, and the fixture board compared byte for byte.
- **Deliberate breaks.** 13 in the first build (6 in `lineup.py`, 7 in `status.py`) and 21 for this round, each failing a test: a player listed twice (two ways), text keys in `fixed`, a non-index key, the order totals are added in (two ways), a floor left out of the total, the tie order, the nested test, letter case, the first-listed spelling, the reason in brackets, the longer absence in `player_category`, a ruled-out status against a known chance of playing, the 0.5 line, NFI's category, Doubtful's severity, a bare module name in section 5 (both modules), a function in section 5 that doesn't exist, and `LU` bound to something else in `scripts/`.
- Every number in sections 2.4, 3, 4.1, 4.2 and 4.4 comes from running the code in this worktree against the shared cache (read-only). No network calls and no board build.

## 8. Open questions

1. **Which statuses does Sleeper always allow in the IR slot?** `trades.py:615` says IR only; `waivers.py:1217` says IR and PUP. `ir_slot_ok` in `status.py` allows IR, PUP and NFI always and the rest by the league's `reserve_allow_*` settings. Confirm in the Sleeper app before S18 and S21.
2. **Traded or released teammates in rule 3** were never tested (BM-12). `out_now` takes them as `gone`; a rolling-origin test from the nflverse weekly rosters decides whether they stay.
3. **Later weeks for an absent player are still three rules.** Trades, bids and drops: a reserve list 0, Out and Doubtful half (`waivers.absent_share`, job 2a). League odds: everything half (`league_sim.week_play_prob`, S16). Future lineups: a reserve list 0, Out and Doubtful in full (S23). The table gives each of them the same two sets; job 2a's owner decides whether league odds and Future lineups call `absent_share`.
4. **NA, DNR and COV in later weeks:** 0 by the table, half by `absent_share` (S19a). The table's reading is that a player who isn't with the team has no return date; say so or keep them at half before S19a.
5. **The page's trade analyser** (`index.html:1834-1888`) is a JavaScript copy of the greedy fill. It matches Python on nested slots only (L19).
6. **Sleeper's roster status** ("Inactive", "Practice Squad") is read by two callers today. The map keeps it to those two (S12, S20). 13 fantasy-position players on NFL teams are "Inactive" with no injury status; reading the field everywhere would rule them out, so that needs a look at who they are first.
7. **The card's status is Sleeper's alone on a live board** (`model.py:903-904`), while the matrix row behind the same card uses the more serious of Sleeper and the nflverse report (S4). `AV.more_serious(sp.get("injury_status"), (rep or {}).get("report_status"))` would make them one; not measured here.
8. **"Note"** (S35) and **`news.RESERVE`** (S30) are left as they are until a full check.
