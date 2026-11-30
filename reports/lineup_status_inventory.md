# One lineup module and one status table: inventory and migration map

30 Nov 2026. Code review Phase 2, job 2c (findings QB-9, MX-3, BM-12 and the verifier's note on the copies of `best_lineup`).

This round adds two modules and their tests and changes no caller:

- `scripts/lineup.py`: who may start where, and the best lineup (`tests/test_lineup.py`, 34 tests).
- `scripts/status.py`: every availability status string in one table (`tests/test_status.py`, 20 tests).

The next round switches the callers one group at a time. Section 5 is its brief: the exact replacement for each caller and whether its output changes.

## 1. What was found

- **Lineups.** Slot eligibility is written out 8 times in `scripts/` and twice more in `index.html`. The best-lineup fill exists 9 times in Python and twice in JavaScript.
  - Eight of the Python fills are the same greedy rule. On this league's slots they are optimal and seat the same players.
  - They are wrong for a league with `WRRB_FLEX` beside `REC_FLEX` (a 19-point lineup scored as 11). Only `grade_ledger.best_lineup` is right there.
  - They disagree on three smaller things: whether a player worth 0 starts, what an unlisted slot code takes, and which player wins a tie.
  - `suggestions.ELIG` isn't limited to the league's slots. It says a QB and an RB share a slot (`SUPER_FLEX`) in a league without one, so a bench RB is offered as cover for a QB's bye.
- **Statuses.** 19 lists in 14 modules say which strings mean "out". No two groups agree on NA, DNR, COV, NFI and Suspended.
  - NFI is the widest gap: only Future lineups, Coming weeks and the returns model treat it as out. An NFI player can be started and is ranked at 60% of his healthy value.
  - NA, DNR and COV are out for the lineup, waivers and the defense card, but get a 60% chance of playing in the projection, stay the expected starting QB, and count as healthy in Future lineups and Coming weeks.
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
| `future.py:164`, `coming.py:41` | read the board's lineup rows | Fall back to a hard-coded `DEFAULT_SLOTS` (this league's lineup), against "never hard-code them" |

### 2.3 Best-lineup fills

"Greedy" means: slots sorted by how few positions they take, each taking the best eligible player left.

| Where | Algorithm | Input | Output | A player worth 0 or less | Ties |
|---|---|---|---|---|---|
| `model.py:1591` `_fill` | greedy | board players, slots, `fixed`, `exclude`; value is `_score` | `[(slot, id or None)]` | starts | roster order |
| `bid_value.py:105` `best_lineup` | greedy | `[{"id","pos"}]`, slots, `{id: pts}` | `(total, {slot index: id})` | doesn't start | list order |
| `future.py:70` `best_lineup` | greedy | slots, `[{"id","pos","proj"}]` | `(lineup rows, bench)` | doesn't start | list order |
| `league_sim.py:75` `best_lineup` | greedy | roster, slots, week, byes, params | `[(player, mean, variance)]` in seating order | doesn't start | roster order |
| `trades.py:132` `lineup_points` | greedy, replacement level per slot | `[(pos, pts)]`, slots, `{pos: replacement}` | total | doesn't start | list order |
| `trade_tools.py:115` `lineup_assign` | the same, named | `[(id, pos, pts)]` | `(total, [(slot, id, pts)])` in seating order | doesn't start | **by id** |
| `wrap.py:207` `best_lineup` | greedy | slots, ids, `{id: value}`, `{id: pos}` | `[id or None]` per slot | starts | list order |
| `backtest.py:151` `lineup_points` | greedy (research script) | as `wrap` | `(total, ids)` | starts | list order |
| `grade_ledger.py:266` `best_lineup` | **optimal** (best first, kept while everyone chosen can still be seated) | `{id: (pos, pts)}`, slots | ids, best first | starts | dict order |
| `index.html:1849` `lineupPoints`, `:1868` `lineupAssign` | greedy (JavaScript copies of the two trade fills) | engine payload | as Python | doesn't start | by id |

Not a fill, but the same question answered by counting: `coming.py:42-69` (have against need at each position, then one pooled flex count) and `bid_value.holes` (142, slots the best lineup leaves empty).

### 2.4 Where the copies disagree

Each case was run against the code as it stands.

**1. Slots that aren't nested.** Slots `WRRB_FLEX`, `REC_FLEX`; roster WR 10.0, RB 9.0, TE 1.0.

| Copy | Lineup | Points |
|---|---|---|
| `model._fill`, `bid_value`, `future`, `wrap`, `league_sim`, `trades`, `trade_tools` | WR in WRRB_FLEX, TE in REC_FLEX | 11.0 |
| `grade_ledger.best_lineup` | WR and RB | 19.0 |
| `lineup.best_lineup` | RB in WRRB_FLEX, WR in REC_FLEX | 19.0 |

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

`lineup.share_slot("QB", "RB", slots)` is False for this league's slots.

**6. `coming.py`'s flex count pools every flex position.** Slots `TE`, `WRRB_FLEX`, `REC_FLEX`; three TEs available. Coming weeks reports FLEX need 2, have 2: "Covered, no spare at FLEX". Only 2 of the 3 slots can be filled, because `WRRB_FLEX` can't take a TE (`lineup.pick` fills 2). The count is exact for this league, where both flex slots take RB, WR and TE.

## 3. The one lineup module

`scripts/lineup.py`, standard library only, imports nothing from the app.

```python
slots = lineup.starting_slots(league["roster_positions"])            # never a hard-coded lineup
ids = lineup.best_lineup(slots, players, value, fixed=None, exclude=None, *, pos=None, key=None, above=None)
total, rows = lineup.lineup_points(slots, players, value, ..., replacement={"RB": 6.1})
picks = lineup.pick(slots, positions, values, replacement=None, floors=None)   # the fast core: indices
total = lineup.best_total(slots, positions, values, replacement=None, floors=None)
lineup.eligible(slot)  lineup.can_start(pos, slot)  lineup.slots_for(pos, slots)
lineup.share_slot(pos_a, pos_b, slots)  lineup.fill_order(slots)  lineup.is_nested(slots)
lineup.feasible(positions, slots)  lineup.bench(players, ids)  lineup.slot_floors(slots, replacement)
```

**The rule.**
1. As many slots filled as the players allow.
2. Among those, the highest total value.
3. Ties go to the player listed first.

The starters are then seated the way a manager reads a lineup: the most restrictive slot first, equal slots in league order, each taking the best starter who can sit there. `above=0` starts only players worth more than 0. `replacement` lets any slot take a waiver pickup at replacement level instead (trade values).

**How.** On nested slots the greedy fill is optimal, and that is the fast path. Otherwise the starters are chosen best first, keeping a player when he and everyone chosen before him can still all be seated. That is exact for any slot mix. They are then seated in the same order as the fast path.

**An unlisted slot code** takes its own position (as `future` and `grade_ledger` do today).

**Checks** (`tests/test_lineup.py`):
- equal to an exhaustive search on 400 random rosters and slot mixes (156 of them not nested), on 300 more with ties and `above=0`, on 300 with a fixed slot and excluded players, and on 300 with replacement levels;
- the fast and the general path give the same players in the same slots on nested slots (ties included, with and without replacement levels);
- a wider run outside the suite: 20,000 random cases, 23,606 nested comparisons identical, 16,394 non-nested runs, none short of the exhaustive optimum;
- `fixed`, `exclude`, empty slots, an empty roster and tie order each have their own test;
- 13 deliberate breaks of a rule (6 in `lineup.py`, 7 in `status.py`) each fail a test.

**Today's copies.** While a copy still exists, `tests/test_lineup.TodaysCopies` checks that the one module gives the same lineup on this league's slots, on 150 random rosters each: `model._fill` (with locks), `bid_value`, `future`, `wrap`, `grade_ledger` (same set of starters), `trades.lineup_points`, `trade_tools.lineup_assign` and `league_sim.best_lineup`. All eight agree. Each check skips once its copy is gone; the class is deleted with the last one.

**Speed.** A 14-player roster on this league's 9 slots, 200 rosters, best of 5 runs:

| What | Microseconds a lineup |
|---|---|
| `league_sim.best_lineup`, the whole call (player moments + selection) | 138.5 |
| `league_sim`'s selection alone (moments already known) | 5.7 |
| `lineup.pick`, fast path, as `league_sim` would call it | 4.1 |
| `lineup.best_lineup` (the friendly form, with reader functions) | 8.0 |
| `lineup.pick`, general path (`WRRB_FLEX` + `REC_FLEX`) | 41.7 |

The selection is 4% of `league_sim.best_lineup`'s time; the rest is `player_moments`. The fast path is a little quicker than the copy it replaces. The general path is about 10 times slower and runs only in a league whose slots aren't nested.

## 4. Statuses

### 4.1 Every status string, by source

Counts are from the cached files (the Sleeper player file of 29 Nov 2026; nflverse injury reports and weekly rosters, 2020–26).

| Source | Values |
|---|---|
| Sleeper `injury_status` | none 11,364; IR 296; Questionable 244; Out 208; NA 92; PUP 20; Sus 3; COV 2. In the code but not in the file: Doubtful, Suspended, NFI, DNR |
| Sleeper roster `status` | Active 8,302; Inactive 3,650; Injured Reserve 227; Physically Unable to Perform 3; Practice Squad 1; Non Football Injury 1 |
| nflverse `report_status` | blank 20,774; Questionable 9,711; Out 7,157; Doubtful 998; Note 6 |
| nflverse `practice_status` | Full Participation in Practice 18,097; Did Not Participate In Practice 10,789; Limited Participation in Practice 9,539; blank 220; Note 1 |
| nflverse weekly roster `status` (QB, RB, WR, TE, K) | ACT, DEV, RES, INA, CUT, RET, NWT, UFA, RSR, EXE, TRC, RSN, SUS, TRD, E14, PUP, RFA, E01, TRT |
| Sleeper `practice_participation` | "Out" once; recorded in the ledger, read nowhere |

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
| Future lineups, 10 points next week (`future.py:55`) | 10 | 10 | 10 | 10 | 0 | 0 | 0 | 0 | 0 | **10** | **10** | **10** |
| Coming weeks this/next (`coming.py:27`) | – | – | doubtful/– | out/– | IR/IR | PUP/PUP | susp./susp. | susp./susp. | NFI/NFI | **–/–** | **–/–** | **–/–** |
| Confirmed off the report (`returns.py:43`) | – | – | – | – | IR | IR | IR | IR | IR | IR | IR | IR |
| "is out" in the lineup line (`suggestions.py:181`) | – | – | out | out | out | – | – | – | – | – | – | – |
| Status chip on the page (`index.html:847`) | – | amber | red | red | red | red | red | red | **amber** | **amber** | **amber** | **amber** |

Other lists with the same strings: `qb_avail.py:40` `SOFT_OUT` (a copy of `qb_context`'s), `waivers.py:425` `LONG_OUT` (a copy of `trades`' and `league_sim`'s), `coming.py:18` (a copy of `future`'s), `features.py:30` `SOFT` (unused).

**Disagreements** (bold above):

1. **NA, DNR, COV** (QB-9, MX-3). Out for the lineup pool, waivers, the matchup simulation and both defense lists. But the projection gives them a 60% chance of playing (`merge_live_report` stores the raw string and `PlayProbability.p` doesn't know it), a QB with one stays the expected starter, his teammates get no rule-3 or vacated adjustment, and Future lineups and Coming weeks count him as healthy.
2. **NFI.** Out only in `future`, `coming` and `returns`. Elsewhere he is in the lineup pool with a 60% chance of playing.
3. **Suspended** (spelled out). Missing from `model.OUT_STATUSES` and `def_components.SLEEPER_OUT`; present as "Sus" in both.
4. **Out and Doubtful in later weeks.** Half value in trades, waivers and league odds; full value in Future lineups (unless a return timeline has already discounted the weeks). This is job 2a's ground (one rest-of-season function); the status table only supplies the set.
5. **The IR slot.** `trades.py:615` reads the league's `reserve_allow_*` settings and always allows IR only. `waivers.py:1217` says "he can go in the IR slot" for IR and PUP, whatever the settings.
6. **The roster status.** `model._unavailable_names` (`:1568`) reads "Inactive" and "Injured Reserve". `waivers.py:1080` treats anything but "Active" as hurt. Nothing else reads the field.
7. **Practice.** The same three-word reader is written out three times (`features.py:144`, `news.py:58`, `qb_avail.py:43`) and a fourth time as text (`wrap.py:196`). They agree.

### 4.3 The one table and the rule chosen

`scripts/status.py` maps every string in 4.1 to one of six categories. The questions the app asks are predicates on the category.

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
- **A string nobody has listed is questionable.** The learned table has always given an unknown listing 0.6. `known()` lets a caller warn.
- **The IR slot follows the league's settings**, with IR, PUP and NFI always allowed. This last part needs confirming in the Sleeper app (open question 1).

### 4.4 Rule 3's `out_now`: three definitions, one (BM-12)

| Where | Who is out | Questionable, no practice (45% play) | Suspended, NFI, NA, DNR, COV | Traded or released | Absent, off the report |
|---|---|---|---|---|---|
| Board: `model.out_now_from_statuses` (`:283`) | Sleeper status Out, IR, PUP, Sus, Doubtful | no | no | **yes** (live only) | no |
| Rows: `matrix.week_rows` (`:503`) | chance of playing under 0.5 | **yes** | no (0.6) | no | **yes** |
| `own_model` (`:852, 879, 918`) | chance of playing under 0.5, among core teammates | **yes** | no (0.6) | no | follows the rows |

The learned table behind the 0.5 line, 2020–25: Questionable with no practice 0.451, limited 0.60, full 0.64; Doubtful 0.00; Out 0.00.

**The one definition** is `status.out_now(entries, gone)`: a player is expected out when his chance of playing is under `OUT_NOW_P` (0.5) where one is known, else when his status is `expected_out`; `gone` adds players no longer with the team. That is the rule the rule-3 change was tested on (`reports/own_model_exp2.json`), with the status set made consistent.

The traded-or-released part exists only on the board and was never tested. It stays as the `gone` argument, so it can be tested rolling-origin from the nflverse weekly rosters before it is kept (open question 2).

## 5. Migration map

"Unchanged" means the same output on any league whose slots are nested, which includes this one. Line numbers are as of commit `ecf9c8c`.

### 5.1 Lineups

| # | Caller | Replace with | Output |
|---|---|---|---|
| L1 | `model.py:37` `SLOT_ELIGIBLE` | `from lineup import SLOT_ELIGIBLE` (re-exported while `wrap.py:26` and `backtest.py:32` import it from `model`) | Unchanged |
| L2 | `model.py:992`, `waivers.py:1117`, `wrap.py:535`, `backtest.py:187`, `grade_ledger.py:293`, `league_sim.py:554`, `trades.py:817`, `league_backtest.py:121`, `bid_value_eval.py:100, 244` | `slots = lineup.starting_slots(league["roster_positions"])` | Unchanged. A league with taxi spots no longer gets an unfillable `TAXI` slot in the first five |
| L3 | `trades.py:733` | `lineup.starting_slots(inp.league["roster_positions"], skip=("K", "DEF"))` | Unchanged |
| L4 | `model.py:1591` `_fill` body | `pool = [p for p in players if _available(p)]`; `ids = lineup.best_lineup(slots, pool, lambda p: _score(p, current), fixed=fixed, exclude=exclude)`; `return list(zip(slots, ids))` | Unchanged (checked with locks) |
| L5 | `model.py:1647` | `if lineup.can_start(q["pos"], sl) and lineup.can_start(b["pos"], sl):` | Unchanged |
| L6 | `bid_value.py:41, 105` | delete the table; `ids = lineup.best_lineup(slots, players, pts, above=0)`; `return sum(pts[i] for i in ids if i), dict(enumerate(ids))`. `bid_value_eval.py:167, 263`: `lineup.eligible(...)` | Unchanged. `lineup` imports nothing, so the reason for the copy ("imports nothing heavy") is gone |
| L7 | `future.py:26, 70` | `ids = lineup.best_lineup(slots, pool, lambda q: q["proj"], above=0)`; rows from `{q["id"]: q for q in pool}`; `bench = sorted(lineup.bench(pool, ids), key=lambda q: -q["proj"])`. Lines 111, 140: `lineup.eligible(l["slot"])` | Unchanged |
| L8 | `future.py:29, 164`, `coming.py:17, 41` | `slots = lineup.starting_slots((board.get("league") or {}).get("roster_positions")) or [l["slot"] for l in board.get("lineup") or [] if l.get("slot")]`; delete `DEFAULT_SLOTS`; return no block when both are empty | Unchanged on a real board (`board["league"]["roster_positions"]` is set at `model.py:1365`). A test fixture with neither needs `league.roster_positions` |
| L9 | `league_sim.py:37, 86-95` | after `cand` is built (no sort needed): `picks = lineup.pick(slots, [c[0]["pos"] for c in cand], [c[1] for c in cand])`; `return [cand[picks[j]] for j in lineup.fill_order(slots) if picks[j] >= 0]` | Unchanged: the same players in the same order, so `team_dist` sums in the same order |
| L10 | `wrap.py:207` | `return lineup.best_lineup(slots, pool, value, pos=pos)`. Line 225: `lineup.eligible(slots[i])` | Unchanged |
| L11 | `backtest.py:151` | `ids = lineup.best_lineup(slots, pool, value, pos=pos)`; `return sum(value.get(p, 0) for p in ids if p), ids` | Unchanged |
| L12 | `grade_ledger.py:45, 248` `_feasible` | `lineup.feasible([pos for _, pos in players], slots)` | Unchanged |
| L13 | `grade_ledger.py:266` `best_lineup` | `ids = lineup.best_lineup(slots, list(pool), {k: v[1] for k, v in pool.items()}, pos={k: v[0] for k, v in pool.items()})`; `return [i for i in ids if i]` | Same players and total. `lineup_grade`'s `best.ids` (`:313`) is then in slot order, not best first |
| L14 | `trades.py:59, 132` `lineup_points` | `good = [c for c in cands if c[1] is not None and c[1] > 0]`; `return lineup.best_total(slots, [c[0] for c in good], [c[1] for c in good], repl)`. In `League.__init__` keep `self.floors = lineup.slot_floors(self.slots, self.repl)` and pass `floors=self.floors` from `lineup_value` (197) | Unchanged to 9 decimals. The sum runs in slot order instead of seating order, so the last bits can differ; the parity tests (`tests/test_trade_tools.py:273, 347`) compare to 9 places |
| L15 | `trade_tools.py:115` `lineup_assign` | `good = sorted((c for c in cands if c[2] is not None and c[2] > 0), key=lambda c: c[0])`; `total, rows = lineup.lineup_points(slots, good, lambda c: c[2], pos=lambda c: c[1], key=lambda c: c[0], replacement=repl)`; `return total, [rows[j] for j in lineup.fill_order(slots)]` | Unchanged (ties by id kept by sorting first) |
| L16 | `suggestions.py:36, 235` | `lineup.can_start(p.get("pos"), sl)` | Unchanged |
| L17 | `suggestions.py:189, 347` | `lineup.share_slot(a_pos, b_pos, slots)` with `slots = [l["slot"] for l in b["lineup"]]` | **Changes.** A QB is no longer paired with, or covered by, an RB, WR or TE. A lone QB's bye now reads "No bench player can fill his slot that week: look on waivers" |
| L18 | `coming.py:14, 43` | `flex = [lineup.eligible(s) for s in slots if s in lineup.FLEX_SLOTS]` | Unchanged. For an exact count on any slot mix, count `lineup.pick(slots, positions of the available players, [1.0] * n)` |
| L19 | `index.html:521, 1834-1888` | Stay: the page can't import Python. Keep `lineupPoints` and `lineupAssign` on the same rule as L14 and L15 | Unchanged. If a league's slots aren't nested, the JavaScript greedy would disagree with Python: send `lineup.is_nested(slots)` in the engine payload and hide the analyser when it is false |

Order suggested: L1–L3 (tables and slot lists), then L4–L5 (this week), L6–L8 (waivers, future, coming), L9 (league odds), L10–L13 (wrap, ledger), L14–L15 (trades, with the page's parity tests), L16–L18 (suggestions; the only one that changes text). Delete each `TodaysCopies` check with its copy.

### 5.2 Statuses

| # | Caller | Replace with | Output |
|---|---|---|---|
| S1 | `features.py:149-154` `PlayProbability.p` | `if status.is_out_now(st): return 0.0`; keep the rest and keep `key` on the raw status | **Changes, live only:** NFI, NA, DNR, COV go from 0.6 to 0 (MX-3). The learned table is identical: the reports hold only Questionable, Doubtful, Out and Note, so no training row moves |
| S2 | `features.py:144-146`, `news.py:58`, `qb_avail.py:43` | `status.practice(text)` | Unchanged (checked against both copies) |
| S3 | `features.py:30` `SOFT` | delete (unused) | Unchanged |
| S4 | `matrix.py:408-421` `merge_live_report` | per player: `old, prac = report.get(g, (None, None))`; `new = status.merge(old, sp.get("injury_status"))`; `if status.severity(new) > status.severity(old): report[g] = (new, prac)` | **Changes:** NA, DNR, COV and NFI are stored as "Out" (was the raw string, and only when the report didn't list him). An unknown string becomes "Questionable". `tests/test_team_news.py:169` asserts `("NA", None)` and must become `("Out", None)` |
| S5 | `matrix.py:270` | `status.expected_out(st)` | Unchanged after S4's merge; gains the four statuses through it |
| S6 | `matrix.py:503-514` | `d.out_now = status.out_now(((g, report.get(g, (None, None))[0], pplay.p(*report.get(g, (None, None)))) for g in recent_players), gone=off_report)`, with `off_report` the ids the second loop adds today | Unchanged (same 0.5 line) |
| S7 | `qb_context.py:398-406, 420` | `new = status.norm(st) if status.severity(st) else None`; compare with `status.severity(new) > status.severity(old)`; delete `SEVERITY` and `sleeper_status` (`matrix.py:408` imports both: switch with S4) | **Changes:** a QB Sleeper lists NA, DNR, COV or NFI gets that status, so he is skipped as the expected starter (QB-9). Stored strings for the others are as today |
| S8 | `qb_context.py:55, 267-282`, `qb_avail.py:40, 64` | `status.expected_out(self.status.get(...))` | Unchanged for report statuses; follows S7 live |
| S9 | `qb_avail.py:74`, `qb_proj.py:518` | `status.is_questionable(st)` | Unchanged |
| S10 | `model.py:35, 958-961` `_available` | `... and not status.expected_out(p["injury"]["status"])`; delete `UNAVAILABLE` once `waivers.py:18` no longer imports it | **Changes:** an NFI player leaves the lineup pool |
| S11 | `model.py:1289, 1296` | `"high" if status.expected_out(st) else "medium"`; `not status.is_out_now(st)` | **Changes:** NFI is flagged high and loses the re-aggravation note |
| S12 | `model.py:1568-1571` `_unavailable_names` | `status.player_out_now(sp)`; `status.is_out_now(r["report_status"])` | **Changes:** adds NFI and the roster statuses Physically Unable to Perform, Non Football Injury and Practice Squad |
| S13 | `model.py:280-313` `out_now_from_statuses` | live: `status.out_now(((g, sp.get("injury_status"), None) for ...), gone=moved)`, with `moved` the traded-or-released ids it finds today; replay: `status.out_now((r["gsis_id"], r["report_status"], None) for r in this week's report rows)` | **Changes:** adds Suspended, NFI, NA, DNR, COV. See 5.3 for the full fix |
| S14 | `model.py:1642, 1676` | `status.is_questionable(...)` | Unchanged for listed strings; an unknown string now counts as questionable |
| S15 | `sim.py:55, 558, 566, 632, 644`, `league_sim.py:152` | `status.is_out_now(...)` | **Changes:** adds NFI |
| S16 | `league_sim.py:42, 72` | `0.5 if status.expected_out(p.get("status")) or p.get("p_play", 1.0) < 0.3 else 1.0` | **Changes:** adds NFI. (Job 2a owns how later weeks are valued) |
| S17 | `trades.py:62, 592, 657, 709` | `status.expected_out(...)` | **Changes:** adds NFI |
| S18 | `trades.py:615-617, 698` | `"ir_ok": status.ir_slot_ok(sp.get("injury_status"), st)` | **Changes:** PUP and NFI become IR-slot eligible; "Suspended" reads `reserve_allow_sus`. Confirm first (open question 1) |
| S19 | `waivers.py:425, 441-442, 456` `lineup_entry` | `avail = ... and not status.expected_out(st)`; `elif status.expected_out(st): v *= 0.5` | **Changes:** adds NFI |
| S20 | `waivers.py:1080-1081` | `injured = status.is_out_now(inj) or sp.get("status") != "Active"`; `if injured and (ret is None or not status.is_out_now(inj)): continue`. Keep the roster-status test as written: a missing roster status counts as hurt there today, and as healthy in the table | **Changes:** adds NFI |
| S21 | `waivers.py:1217` | `status.ir_slot_ok(sp.get("injury_status"), inp.league.get("settings"))` | **Changes:** the stash note follows the league's settings (here Out, Doubtful and COV also qualify) |
| S22 | `waivers.py:286` | `status.is_out_now(r["report_status"])`. Leave `waivers.py:1284` (`sp.get("status") != "Active"`) as written | Unchanged |
| S23 | `future.py:30, 55-56` | `if status.is_long_term(st) or p.get("slot") == "IR" or p.get("on_ir"): return 0.0, status.reason(st) or "IR"` | **Changes:** NA, DNR and COV are 0 in every coming week (were full value). Same words for IR, PUP, NFI and suspended |
| S24 | `coming.py:18-19, 27-29` | the same test, then `if week == now and status.expected_out(st): return status.reason(st)` | **Changes:** NA, DNR and COV count as unavailable |
| S25 | `spikes.py:35, 205, 215` | `status.expected_out(sp.get("injury_status"))`; text from `status.reason(...)` ("out", "doubtful", else "on IR" / "suspended") | **Changes:** NFI, NA, DNR and COV teammates count as out; "on Sus" becomes "suspended" |
| S26 | `def_absences.py:48-50, 223, 254-257` | `p_out = 1.0 if status.expected_out(st)` for both the report and the live status; keep the shown string | **Changes, live only:** adds NFI |
| S27 | `def_components.py:43-44, 457-460` | `p = 1.0 if status.expected_out(status) else 0.0` | **Changes, live only:** adds Suspended and NFI |
| S28 | `returns.py:43, 144, 152-157` | `status.is_long_term(live_status)` for `LIVE_IR`; `status.category(live_status) in (OUT, DOUBTFUL, QUESTIONABLE)` | Unchanged (the same eight strings) |
| S29 | `news.py:81, 145-146` | `st = status.report_status(st)` | Unchanged for the adopted inputs (`nw_r_inj` reads only Questionable, Doubtful and "listed"). Run `tests.test_news` |
| S30 | `news.py:42` `RESERVE = {"RES"}` | **Leave.** `status.category(x) == LONG_TERM` would add SUS, RSN and PUP roster codes to an adopted input | No change without a full check |
| S31 | `suggestions.py:181` | `status.expected_out(...)` | **Changes wording:** "is out" also for PUP, suspended, NFI, NA, DNR, COV |
| S32 | `own_model.py:852, 855, 879, 918` | `status.OUT_NOW_P` in place of the literal 0.5 (or `status.likely_out(p_play=...)`) | Unchanged |
| S33 | `wrap.py:196` | key the three phrases on `status.practice(practice)` | Unchanged |
| S34 | `index.html:847` | add `NFI|NA|DNR|COV` to the red-chip test | **Changes:** those chips turn red |

Not statuses, left alone: the roster slot "IR" (`model.py:1021`, `grade_ledger.py:128`, `suggestions.py:233`), and "NA" as a missing value in CSV readers.

### 5.3 What to measure when the statuses switch

- **No training row moves** in S1, S4, S5 or S6: the nflverse reports hold none of NFI, NA, DNR, COV. The matrix and own_model fits are untouched, so no rolling-origin run is needed for those. Confirm with the no-change control (must score exactly 0).
- **Live effect today:** 15 fantasy-position players on NFL teams in the cached Sleeper file (13 with roster status Inactive and no injury status, 1 Inactive and Questionable, 1 NA on a practice squad). None is rostered in the league, so no board changes. The 14 Inactive players change only where a caller starts reading the roster status (S12, S20).
- **BM-12, the full fix.** S13 makes the board's status list consistent, but the board still decides by status while the rows decide by chance of playing. To make the role shown equal the role the model used, `build_board` should take `d.out_now` from the matrix rows of the same build (pass each player's `p_play` as the third entry). That adds Questionable players who missed practice (45%) to the board's list. Compare a saved board before and after: `weighted_share`, `exp_targets`, `vol_pts` and the volume-risk rank for teammates of such players.
- **Traded or released teammates** (the `gone` argument): test rolling-origin from the nflverse weekly rosters before keeping it. A teammate counts as gone when his team changed, or his roster status became `not_with_team`, since his last game.

## 6. Proposed CLAUDE.md wording

For the chief of staff to add when the callers are switched (this job doesn't edit CLAUDE.md):

> - **One lineup rule** (`scripts/lineup.py`): slots come from the league's `roster_positions`; the best lineup fills as many slots as it can, then maximises points, ties to the player listed first. Every view (this week, late swaps, waivers, trades, future weeks, league odds, wrap, ledger) calls it; no module keeps its own slot table or fill.
> - **One status table** (`scripts/status.py`): every Sleeper and nflverse status maps to healthy, questionable, doubtful, out this week, long term or not with the team. Ruled out (chance of playing 0): Out, IR, PUP, NFI, suspended, COV, NA, DNR. Expected out (not started, out for teammates' roles): those and Doubtful. A string not in the table counts as questionable.
> - **Rule 3's "out this week"** is one definition (`status.out_now`): chance of playing under 0.5, else the status; plus teammates no longer with the team.

## 7. How this was checked

- `tests/test_lineup.py` (34) and `tests/test_status.py` (20): 54 pass, also with numpy hidden, none skipped.
- The offline gate from `board.yml`: 715 tests pass (1 skipped), as before; this job adds files only.
- 13 deliberate breaks of a rule (6 in `lineup.py`, 7 in `status.py`): each fails a test.
- Every number in sections 2.4, 3, 4.1, 4.2 and 4.4 comes from running the code in this worktree against the shared cache (read-only). No network calls and no board build.

## 8. Open questions

1. **Which statuses does Sleeper always allow in the IR slot?** `trades.py:615` says IR only; `waivers.py:1217` says IR and PUP. `status.ir_slot_ok` allows IR, PUP and NFI always and the rest by the league's `reserve_allow_*` settings. Confirm in the Sleeper app before S18 and S21.
2. **Traded or released teammates in rule 3** were never tested (BM-12). `status.out_now` takes them as `gone`; a rolling-origin test from the nflverse weekly rosters decides whether they stay.
3. **Later weeks for a player who is Out or Doubtful now:** half value in trades, waivers and league odds, full value in Future lineups. The table gives one set (`expected_out`); job 2a (one rest-of-season function) decides the value.
4. **The page's trade analyser** (`index.html:1834-1888`) is a JavaScript copy of the greedy fill. It matches Python on nested slots only (L19).
5. **Sleeper's roster status** ("Inactive", "Practice Squad") is read by two callers today. The map keeps it to those two (S12, S20). 13 fantasy-position players on NFL teams are "Inactive" with no injury status; reading the field everywhere would rule them out, so that needs a look at who they are first.
