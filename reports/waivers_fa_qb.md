# Free-agent QBs on Waivers (BACKLOG M4, plan row 9)

Branch `claude/waivers-fa-qb`, 11 Dec 2026. Rule 8: "A target is any free agent who raises my
lineup's expected points" — no position limit. Before this change `waivers.build` ranked RB/WR/TE
only; QBs were never ranked, paired or bid on.

## What changed

- **`waivers.TARGET_POS = SKILL + ("QB",)`**: the targets loop takes free-agent QBs.
- **`waivers.qb_target`**: a free-agent QB valued as every QB card is: `ros_priced` (Ctx.ros_live
  → `model.qb_ros`, then the absence rule), this week from `Ctx.live_values`/`matrix_values` as the
  RB/WR/TE rows read theirs. None (no target) for a QB our model can't value (no rest of season:
  `model._keep_qbs`' "an unvalued QB never outranks a valued one"), with no team, ruled out or off
  the active list. No usage model at QB (usage = rest of season), no QB stash.
- **Drops** — `DropCost.best_drop` with the pickup in place, as for RB/WR/TE. **My QBs (`qb_drops`)
  are drop candidates for a QB add only** (not on IR, never a possible keeper). An RB/WR/TE add, a
  K/DEF stream and the drop list still read `drops` as before.
- **QB waiver floor**: DropCost's floors now include QB (the 4th-best free-agent QB a week,
  `weekly_floors`), so the QB spot is floored the same way as the other positions. In a one-QB
  league this does not change any RB/WR/TE drop cost: the QB spot is the same with or without the
  drop.
- **Replacement level for the simulation**: the QB level (`repl_qb`) goes to **QB rows only**,
  in the same way that K/DEF rows get `repl_pos`. `repl_levels` (RB/WR/TE rows, `board.waivers.bid_value`)
  is unchanged.
- **Bid, stakes, week planner, keeper rows**: no change in code; a QB row goes through
  `bid_value.importance` (`pickup_player` → `model.week_planner` for this week), `bids.suggest`
  (the QB market from past QB claims; role value 0 as for K/DEF), `pos_market["QB"]`,
  `keeper_facts`/`mark_keepers` (already allowed QB), `plan_top`/`build_plan`, `stakes`.
- **A QB row stays only when he raises my lineup** (`waivers.qb_raises_lineup`): importance class
  "starter now", "auto-sub" or "starter soon", and `pts_over_lineup` ≥ `MIN_GAIN`. A QB who'd only sit
  behind mine as injury depth ("bench") or whose only worth is keeper value ("future") is not listed.
  This filter is needed. Without it, a free-agent QB of 18 behind my healthy 20 was a listed "bench"
  row worth 6.8 lineup points. That number is all simulation noise: the cover he'd give over the
  waiver QB, plus the free agents' drift.
- **Wording** (`suggestions.py`): "No RB, WR or TE worth claiming" → "No QB, RB, WR or TE worth
  claiming"; the fallback reason "No free agent beats your weakest RB/WR/TE by 0.5+ points a week" →
  "No free agent adds 0.5+ points a week to your lineup".
- **Page** (`index.html` `addsCard`): a QB row has no "Target share L4" tile (it would read "–").
  Everything else renders as is: position and team in the meta line (no position badge on waiver
  rows), schedule strips from `sched_sum` (`sched_view.POSITIONS` already has QB), drop lines, bid box.

## Every hard-coded position set found, and the decision

| Place | Set | Decision |
|---|---|---|
| `waivers.build` targets loop | `SKILL` | **QB added** (`TARGET_POS`) |
| `repl_levels` loop | `SKILL` | **QB computed**, given to QB rows only (`repl_qb`); RB/WR/TE unchanged |
| `floors` (DropCost) | `SKILL` (+K, DEF) | **QB added** |
| `pos_market` | `SKILL + K, DEF` | **QB added** (contested p75 for QB rows) |
| DropCost keeper dict | `drops` | **+ `qb_drops`** |
| `my_skill`, `can_drop`, `lineup_min`, `skill_slots`, `held_rows`, `kept_ids` | `SKILL` | Kept: they govern RB/WR/TE drops. QB drops have their own list (`qb_drops`) |
| second look (usage model) | was implicit | **QB excluded** (no usage model at QB; `prof["role"]` is None) |
| spikes (`prof["pos"] not in SKILL`) | `SKILL` | Kept: role-change spikes are about receivers and backs |
| `volume_value` / `replacement()` / `BidModel` | `SKILL` | Kept: a QB's role value is 0, as for K/DEF; the market reads past QB claims |
| `importance_for` keeper facts, `mark_keepers` | `SKILL + QB` | Already QB |
| `plan_top`, `plan_target`, `depth_target`, `build_plan` | docstrings "RB/WR/TE" | Code was position-free; docstrings now say QB/RB/WR/TE |
| `build_plan` K/DEF moves (`stream_drops` from `drop_all`) | drops list | Kept: my QBs are never a stream's drop |
| `drop_candidates` (page drop list) | `drops` | Kept: QBs not listed (they're a QB add's drop only) |
| `fa_pool` (`stream_caps`, popped by model) | targets | Now carries QBs; `stream_caps` reads by drop position, drops have no QB, so no effect |
| `keeper_stash` `fa_weekly` | targets | Now carries QB weeks; a QB stash's drop cost nets his own weeks (the method it already uses for RB/WR/TE) |
| `suggestions.py` `SKILL` constant | unused | Left |
| `suggestions.py` "No RB, WR or TE worth claiming", "weakest RB/WR/TE" | wording | **Reworded** (above) |
| `stakes.claim_risk` pool by `pos` | position-free | No change (QB claim rates from `claim_rates`) |
| `bid_value.replacement_players` | two per RB/WR/TE, one otherwise | Kept (one QB) |
| `index.html` Best adds tiles | "Target share L4" for every non-K/DEF | **Hidden for QB** |

## Tests

`tests/test_waivers_qb.py` (added to the offline list in `board.yml`). The fixture board has no decision
matrix, so the tests give my QB and four free-agent QBs (18, 9, 8, 7 a week) their numbers through
`Ctx.ros_live` and the cards `waivers.build` and the planner read:
- my QB on IR: the free-agent QB is the top Best adds row and the plan's step, class "starter now",
  worth $1+ with no skip verdict, `plan_target` true; his drop is my IR QB;
- my QB healthy at 20: no QB row at all (the 18 isn't a target, and neither are the 9/8/7);
- RB/WR/TE rows (drop, gain, bid, $ value), the drop list and `bid_value` are identical to a build
  with `TARGET_POS = SKILL` (the code before), and no QB is in the drop list;
- an unvalued free-agent QB (no rest of season) is never a target, even with my QB out;
- a backup QB of mine: the QB add's drop is one of my QBs; DropCost unit: the QB floor makes a
  backup no better than the waiver QB free to drop, and a better QB add nets him;
- DropCost receives the QB floor (the 4th-best waiver QB, delivered);
- `qb_raises_lineup`'s class and points rule.
`tests/test_page.py`: `test_a_free_agent_qb_renders_in_best_adds_and_your_moves` renders that board
through the smoke rules (44px, ≤ 140 characters, no "slot", schedule tags, no JS error).

**Mutations** (`scripts/dev/mutate.py`), 7 of 7 caught:

| id | broken rule | caught by |
|---|---|---|
| Q1 | QB filter removed | healthy: no QB target |
| Q2 | class rule removed (bench depth counts) | healthy: no QB target |
| Q3 | my QBs not offered as a QB add's drop | drop is my out QB |
| Q4 | QB replacement level fed to RB/WR/TE rows | RB/WR/TE rows unchanged |
| Q5 | an unvalued QB given a value | unvalued QB never a target |
| Q6 | QBs left out of targets | drop is my out QB |
| Q7 | no QB floor in DropCost | DropCost gets the QB floor |

Gate (`scripts/dev/gate.py --no-numpy`): 94 modules, 2,700 tests, OK (68 skipped). Page suite with
Node + Playwright (`NODE_PATH=/opt/node22/lib/node_modules`): 73 tests, OK (2 skipped: dev-only checks).

## Before/after board text

Not run: this checkout has no saved board (`data/board.json`) and no cache snapshot for
`scripts/dev/boards.py build`. The equivalent offline check is the test that compares the
RB/WR/TE rows, the drop list and `bid_value` with a pre-change build (identical). What will
change on a live board: a QB row appears in Best adds and Your moves (the plan's step) only where a
free-agent QB would start for me (my QB on bye, ruled out, or worse than the free agent), and the
"nothing worth claiming" title beside a K/DEF move now reads "No QB, RB, WR or TE worth claiming".

## Open questions

1. **Bench-depth rows at RB/WR/TE.** QBs that only add injury depth are not listed, but RB/WR/TE
   "bench" rows still are (ranked last, $1 depth step). Rule 8 read literally would drop them too;
   left alone because the brief says RB/WR/TE stays as it is.
2. **My spare QB as a drop for an RB/WR/TE add.** Today only a QB add can drop one of my QBs. A
   backup QB who adds nothing over the waiver QB (DropCost loss 0) is arguably the cheapest drop
   for any add. Allowing it would change RB/WR/TE drops on boards with two QBs; owner's call.
3. **QB stash.** An injured free-agent QB on a return curve is skipped (no stash); RB/WR/TE stashes
   go through returns.py. Worth adding if a starting QB is ever dropped while hurt.
4. **The "or drop X" lines** under a QB row list the RB/WR/TE drop candidates (as for any row),
   priced by ROS difference. They are true alternatives but cost the lineup more than the chosen drop.
5. **Docs**: CLAUDE.md rule 8 ("The plan's RB/WR/TE step") and `rules_detail.md` Rules › Waivers
   should say QB/RB/WR/TE, plus the QB-only filter and drops (chief of staff).

## Review fixes (11 Dec 2026)

- **B1, an unvalued starting QB is not an empty spot.** While a QB the board's lineup starts has no
  value from our model (no rest of season, no matrix value: Sleeper's starter, kept by
  `model._keep_qbs`), no free-agent QB is a target (`waivers.build`: `qb_blind`, checked first in
  `qb_job_ok`). Before, the simulation read him as 0, and every valued free-agent QB showed "Starts now · +9.0
  over empty QB" with a need-tier bid. A roster with no QB at all is a real empty spot and keeps its
  QB targets. Tests: `UnvaluedStarter` (both cases).
- **S3, QBs filtered before the cut.** `qb_job_ok` is a cheap pre-screen before a free-agent QB becomes
  a row or an importance job. It uses the weekly comparison `bid_value.classify` relies on: this week a QB of mine in
  doubt (an auto-sub); in any week from his first, his if-plays points within
  max(`QB_SCREEN_SLACK` 2.0, `QB_SCREEN_SHARE` 15%) of the QB I'd start (n-th best of mine for n QB
  slots; 0 on a bye, an absence or no QB). Off with a QB slot that takes other positions (superflex).
  A QB who passes is still judged by `qb_raises_lineup`, which is unchanged. That filter now also runs in the cut's ranking
  (failing QBs go last) and before `order[:TARGET_ROWS]`/`plan_top` in the full-simulation loop.
  On the fixture, free-agent QBs at 12 to 22 against my 20 give the same listed rows with the screen on and off.
  Tests: `QBJobsBeforeTheCut`: 25 waiver QBs and 14 RB/WR/TE free agents with the cut
  binding (QUICK_ROWS 8, IMPORTANCE_ROWS 4). The RB/WR/TE rows, their `quick` flags and the plan
  match a build without QB targets. Only the 3 close QBs are simulated. A QB who starts only in later
  weeks passes the screen ("starter soon").
- **N-page.** `smoke.mjs` now fails when a QB Best adds row shows a "Target share L4" tile, and with
  `expect.qbRows` it fails if fewer QB rows were checked. `test_page` passes `{"qbRows": 1}`. It caught the
  tile when it was put back in `index.html`.
- **N-autosub.** `AutoSubQB`: AutoSubs on (max_subs 2), my QB 80% to play, a free agent at 14 is
  an "auto-sub" row with a positive gain this week.
- **Mutations** (`scripts/dev/mutate.py`): B1 caught; no pre-screen caught; pre-screen this week only
  caught. Not caught: dropping the filter from the cut's ranking or from order/plan_top. The fixture's
  simulated-but-bench QBs are worth too little to displace a row, so the pre-screen is the tested guard.
