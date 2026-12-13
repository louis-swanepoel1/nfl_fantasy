# One method per quantity, second wave: waivers, trades, returns (Python)

Branch `claude/helpers-wave2`, from `origin/main` at `a34fdd9`. This is a refactor and changes no model. CLAUDE.md's "One method per quantity" rule now covers
`scripts/waivers.py`, `scripts/trades.py` and `scripts/returns.py`. The page's JavaScript copies are a later phase.

## 0. Where the second wave already stood

Most rows of `reports/lineup_status_inventory.md` section 5 for these three files had already landed on `main`. That covers L2, L3, L14, L20, L21,
S17, S18, S19, S19a/b, S20, S21, S22 and S28's predicates. `model.UNAVAILABLE` and `model.SLOT_ELIGIBLE` are already **gone**: nothing in
`scripts/` or `tests/` imports them. `tests/test_switch_board.py` (`test_the_aliases_are_gone`) asserts they stay gone, so there was no alias
left to keep and no importer to list. The only legacy-named alias left in `scripts/` is `qb_context.SOFT_OUT`, which is built from the table for
`model.py` and is out of scope here. This wave moved what was left.

## 1. Sites migrated

Line numbers are on the branch head.

### Week-keyed dicts → `weekkeys.wk_get` / `wk_items`

| Site | Old | New |
|---|---|---|
| `waivers.py:530-533` `returns_adjust` | `for w, v in ros["weekly"].items()`, `int(w)`, `adj["weekly"].get(int(w), adj["weekly"].get(w))` | `for w, v in wk_items(...)`, `wk_get(adj["weekly"], w)` |
| `waivers.py:682` `absent_ros` | `{int(w): v for w, v in ros["weekly"].items()}` | `dict(wk_items(ros["weekly"]))` |
| `waivers.py:727` `unhooked_week` | `{int(w): x ...}.get(wk)` | `wk_get(ros.get("weekly"), wk)` |
| `waivers.py:915, 923` `absence_ros` | two `{int(w): v ...}` | `dict(wk_items(...))` |
| `waivers.py:1031` `lineup_entry` | `{int(w): v for w, v in sim_weeks(ros).items()}` | `dict(wk_items(sim_weeks(ros)))` |
| `waivers.py:1139` `cand_entry` | `weekly.get(w, weekly.get(str(w)))` | `wk_get(weekly, w)` |
| `waivers.py:1313, 1330` `DropCost.loss/weekly_loss` | `{int(w): v ... if v is not None}` | `{w: v for w, v in wk_items(add[1]) if v is not None}` |
| `waivers.py:2070` `qb_margin_weeks` | the same | the same |
| `waivers.py:2367` `kdef_ros_live` | `{int(w): v ...}` | `dict(wk_items(weekly))` |
| `waivers.py:2407-2410` `spare_kdef` | `{int(w): v ...}`, then a loop with `w = int(w)` | `dict(wk_items(...))`, `for w, v in wk_items(...)` |
| `waivers.py:2693` `build.weighted` | `wts.get(int(w), 0.0) * v for w, v in g.items()` | `... for w, v in wk_items(g)` |
| `waivers.py:2760` `build.from_week` | `{int(w): v ... if int(w) >= first}` | `{w: v for w, v in wk_items(wkly) if w >= first}` |
| `waivers.py` (4 functions: `qb_target`, `DropCost.__init__`, `weekly_floors`, `price_stashes`) | a private `import weekkeys as WKK` inside each function | the module's own `from weekkeys import wk_get, wk_items` |
| `trades.py:160` `League.__init__` | `{int(w): v for w, v in x["weekly"].items()}` | `dict(wk_items(x["weekly"]))` |
| `trades.py:626` `ros_weekly` | `{int(w): v ...}` | `dict(wk_items(ros["weekly"]))` |
| `trades.py:973` `score_history` | `... .items() if int(w) >= wk` | `wk_items(...) if w >= wk` |
| `trades.py:1004` `team_context` | `x["weekly"].get(w)` | `wk_get(x["weekly"], w)` |

`trades.py:185` (`lineup_value`'s hot loop) keeps a plain `.get(w)`. Its dict was normalized to int weeks at `League.__init__`, and that loop
runs for every offer.

### Statuses → `status.py` (`AV`)

| Site | Old | New |
|---|---|---|
| `waivers.py:595-600` `status_class` | `AV.norm`, then `status not in ("Out", "Doubtful")` | `AV.category(status) in (AV.OUT, AV.DOUBTFUL)`, named by `AV.report_status` |
| `waivers.py:1665` `questionable_line` heading | `AV.norm(st) == "Questionable"` | `AV.is_questionable(st)` |
| `returns.py:105` new `returns.listing(status)` | – | A status as an absence state reads it, from the table: Out / Doubtful / Questionable in the report's terms, "IR" for a reserve list or not with the team, None for no listing. An unknown string is None (section 3) |
| `returns.py:296` `absence` (games missed) | `latest[0]` kept only if in `("Out", "Doubtful", "Questionable", "IR")`, else `"None"` | `listing(latest[0]) or "None"` |
| `returns.py:300-301` `absence` | `live_status in ("Out", "Doubtful", "Questionable")` | `listing(live_status)` |
| `returns.py:343, 350, 356, 359, 366` `ruled_out_state` | raw `listed` and `live_status` against `RULED_OUT` and the literal tuple | the same tests on `listing(...)`. The HURT test's "the report hasn't ruled" keeps the raw report string (`not (now and now[0])`), so a "Note" listing still counts as a ruling, as before |

### Slots → `lineup.py` (`LU`)

There was nothing left to move. Every slot and fill in the three files already goes through `LU`: `starting_slots` (from the league's live
`roster_positions`), `eligible`, `pick_total`, `best_total` and `slot_floors`. This wave adds tests that prove it (section 5).

## 2. Board before and after

**The plain `--replay 14` is not deterministic on a game day.** It fetches Sleeper live (league, rosters, transactions, projections). Two runs of
the *unchanged* code 15 minutes apart differed in 64 places: rest-of-season weeks and Future lineups changed for a few players, and so did the
order of the Coming weeks suggestions. A plain before/after diff would therefore mix live-data drift into the result.

**The deterministic route** (`rec_build.py` in the scratchpad, not committed) runs `build_board.py --replay 14` with every
`urllib.request.urlopen` recorded once (18 URLs) and then replayed from that tape:

| Comparison | Differences |
|---|---|
| New code, recorded vs replayed (determinism check) | 1: `sources.Sleeper.fetched_at` |
| **Old code (`a34fdd9`) vs new code, both replayed** | **1: `sources.Sleeper.fetched_at`** (the build clock). Every number, row, suggestion and key order is identical |
| Fixture boards (`test_offline.board()` and `fixtures.league_inputs()`), old vs new | identical, byte for byte |

No waiver bid, trade value or return curve moved.

## 3. Disagreements: what changes, and what was stopped

The shared rule wins wherever the change is a no-op on the data:

- **`INA`** (nflverse's game-day inactive, filed as out this week by the table) now reads as Out. That applies in `status_class` (Out curve)
  and in absence states (`returns.listing`). Only Sleeper's `injury_status` and nflverse *report* strings reach these sites, and neither uses
  INA, so nothing moves today.
- **Letter case in a report status** (`"OUT"`) now reads as Out in a games-missed state; before, it fell to `"None"`. The reports hold only
  Questionable, Doubtful, Out and Note.
- **A reserve-list string on the report** (PUP and the like) would now be "IR" instead of "None". No report row has one.
- **An unknown string in the waivers heading** ("Day-To-Day") now gets "Questionable:" instead of "In doubt:". This is a wording change only,
  and it follows CLAUDE.md's rule that an unknown string counts as questionable.

**Stopped: an unknown status string in returns' absence states.** Under the shared rule, an unknown live string (say `"Day-To-Day"`) would count
as questionable. At `returns.py:300` that string would then replace a report's Out with Questionable for a player who has missed games. The
state would move from the `Out|1` cell to `Questionable|1`, and **his return curve would move**. In `ruled_out_state`, the same reading would
also create states in the research variant that counts Questionable as an absence (`returns_fit` uses `ruled_out=RULED_OUT + ("Questionable",)`).

Returns also already reads an unknown string as *no injury evidence* (`returns.py:289`, tested by `test_a_non_injury_live_status_is_not_evidence`:
"Personal"). So `returns.listing` keeps unknown strings at None, and nothing moves. This is a deliberate exception to the one rule, written in
`listing`'s docstring and pinned by `test_an_unknown_live_string_never_moves_a_state`. **Owner's call:** should an unknown Sleeper string ever
override a report status in an absence state? No such string appears in the data (inventory 4.1).

## 4. Copies that remain, and why

| Where | What | Why it stays |
|---|---|---|
| `waivers.py:1105` (`qb_target`), `:2585` (target loop), `:2802` (kicker) | `sp.get("status") != "Active"` | Sleeper's roster status, kept as written (inventory S20/S22). A *missing* roster status counts as hurt there, but as healthy in the table (`AV.player_out_now`). Switching would admit free agents with no roster status |
| `waivers.py:579-581, 683, 714` | `"Out"`, `"Doubtful"`, `"IR"` as keys and `in ("Out", "Doubtful")` | Curve classes (`status_class`'s output and the fitted table's keys), not statuses |
| `returns.py:100` `RULED_OUT`, `:980` `STATUS_WORDS`, the `"IR"` state | the returns model's own state vocabulary | The model's definition of an absence (`returns_fit` varies it), not a status list |
| `returns.py:289` `AV.known(...)` guard | unknown string = no injury evidence | Section 3 |
| `trades.py:160-171` `int(k)` | roster ids, pick rounds, contention, pick values | Not week keys |
| `trades.py:1242` `hunts["rounds"].get(str(q["round"]))` | draft rounds | Not week keys (the JSON-built `pick_hunt` map) |
| `trades.py:1003, 1020` `pos in ("RB", "WR", "TE")` | skill positions | A position group, not slot eligibility |
| `waivers.py:51` `int(k)`, `:2223` `ko_of.get(str(id))` | seasons, player ids | Not week keys |
| Outside this job's files | `bid_value.py:92`, `delivery.py:127`, `trade_tools.py:66` (`{int(w): ...}`); `blitz.py:189, 229`, `bracket.py:141` (`.get(str(week))`) | Week-key copies in files outside the brief: switch them when they are next touched |
| `index.html` | the JavaScript lineup and status copies | A later phase (inventory L19, S34) |

## 5. Tests added

All are in suites the deploy gate runs (`OFFLINE_TESTS`). Each was checked against a deliberate break.

- `tests/test_waiver_rules.py`
  - `WaveTwoWeekKeys`: `cand_entry`, `unhooked_week` and `DropCost.loss/weekly_loss` give the same answers with str weeks as with int weeks.
    A guard also fails on any `int(w)`, `str(w|wk|week)` or private `import weekkeys as` in the three files. Break: `cand_entry` back to
    `weekly.get(w)` fails.
  - `WaveTwoStatuses`:
    - No legacy status list or slot table, and the `AV`/`LU` import convention, in the three files; `model.UNAVAILABLE` and `model.SLOT_ELIGIBLE`
      stay absent.
    - `status_class` against every string in the table, in any case and with a reason in brackets. An unknown string gets no curve. Break: the
      old literal tuple fails on INA.
    - The "Questionable:" heading reads the table. Break: the old `== "Questionable"` fails.
  - `WaveTwoSlots`: `DropCost` with two TE slots, and with a SUPER_FLEX that starts a second QB (a plain FLEX doesn't).
- `tests/test_trades.py` `WaveTwo`:
  - A JSON round-trip universe (str weeks, rosters and rounds) values every roster and player as the in-memory one does.
  - `score_history` reads str weeks.
  - `lineup_points` follows the slots given: SUPER_FLEX, and two TE slots.
- `tests/test_returns.py` `TestStatusTable`:
  - `returns.listing` against every string in the table.
  - INA gives the Out state, with and without a game missed.
  - A report "OUT" reads as Out.
  - An unknown live string never moves a state.
  - Break: the old returns code fails the INA and letter-case tests.

**One test updated**: `tests/test_switch_board.py` `test_status_class_is_the_tables_long_term` encoded the old literal tuple (INA → no curve). It now reads the table's category (INA → Out), which is the shared rule.

## 6. Pre-existing test-order dependence (fixed in review)

`python -m unittest tests.test_returns tests.test_cards_absence` (in that order) failed
`test_cards_absence.EveryCardIsPricedOnce.test_no_return_state_gets_the_status_curve_once` (3.96 against 4.0), on `a34fdd9` too. The shared
state was `waivers.status_curves`, an `lru_cache` over `returns.load_params()`: `test_returns.TestWaiversWiring.board` patches
`returns.load_params` with synthetic parameters (or None), and the first `absent_share` call under the patch cached those curves for every
later suite. Review fix (test only): `TestWaiversWiring.board` clears the cache before the patch and on cleanup. The pair now passes in
that order.
