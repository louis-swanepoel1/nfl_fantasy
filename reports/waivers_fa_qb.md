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
- (Superseded 11 Dec: see "Owner decisions, 11 Dec".) **Drops** — `DropCost.best_drop` with the pickup in place, as for RB/WR/TE. **My QBs (`qb_drops`)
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
- (Superseded 11 Dec: see "Owner decisions, 11 Dec".) **A QB row stays only when he raises my lineup** (`waivers.qb_raises_lineup`): importance class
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

## Owner decisions, 11 Dec

### D1 "Count start weeks" (free-agent QBs)

The question: when should a free-agent QB show up if he'd mostly sit behind my healthy, better QB?
The answer: count only the weeks he would start or cover for my QB.

- **The one number.** `waivers.qb_start_gain` gives `{week: lineup points the move adds}` for each week after this
  one from his first week. It reads DropCost's best lineup on the priced weekly values (the cards' and the
  pickup's `Ctx.ros_live` → absence rule → delivery weeks), with the QB spot floored at the 4th-best
  free-agent QB, net of the row's drop (`-DropCost.weekly_loss(drop, add)`). A week where he sits behind my QB
  and the drop isn't missed counts 0. This week comes from the planner (`model.week_planner` via
  `bid_value.lineup_impact`'s `this_week`), so a start or a better auto-sub this week is included.
- **`bid_value.importance(start_gain=…)`.** Given that dict, `lineup_impact` reads those gains
  for the later weeks. They are not simulated: no injury-depth or drift noise. The QB "starts" a week when its gain is ≥ `MIN_START_GAIN`.
  `pts_over_lineup` weights Weeks 15–17 at 1.5× (rule 8, as DropCost), not at 1.5 × playoff chance.
  The $ value (`value_dollars` = points × $/point + keeper $, capped at FAAB), the class, the bid and the "why" all
  follow from it.
- **Row, bid and plan read the same number.** A QB row's `gain` (shown "/wk") is `pts_over_lineup` per
  weighted week from his first week. `plan_top`/`plan_target`/`depth_target` gate a QB row with `gain_ok` →
  `qb_raises_lineup`, so a one-week start worth 5 points is a step, even though it averages under 0.5 a week.
- **`qb_raises_lineup`** is now just `pts_over_lineup ≥ MIN_GAIN`. There is no class gate and no cliff. A QB whose only worth
  is keeper value is still not listed.
- **`qb_blind` (B1)** is unchanged and still checked first in `qb_job_ok`.
- **`qb_job_ok` (S3)** never drops a QB the rule would list. A QB passes when this week a QB of mine is in doubt, or his
  this-week points are within max(2.0, 15%) of my starter's (the planner decides this week). He also passes when DropCost's
  lineup gains anything with him in a later week before any drop (`qb_start_gain(dcost, None, …)`). A drop
  can only lower that gain, so every listed QB passes.
- Results on the fixture: a one-week dip (my 20 → 10 in Week 9, free agent at 18) gives a row with gain in Week 9 only,
  5.4 points. My QB on bye in Week 16 gives 9.3 in Week 16 (18 over the 7-point waiver QB, delivered) → 14.0 points (× 1.5).
  My healthy 20 against an 18 gives no row. In the bye case the 9- and 8-point waiver QBs are listed as well (+2.5 and +1.3:
  each beats the floor that week). They rank below the 18 and are not the plan's step.

### D2 "Yes, any add" (my QB as a drop)

- `qb_drops` (not on IR, has a rest of season, never a possible keeper) are now part of `drops`. Every place
  that reads `drops` sees them: each target's drop, the drop list, the plan, the second look and streams.
- **Pricing.** `DropCost` is unchanged. A spare QB costs his weeks over the QB floor, usually 0. My only valued
  starter costs all his weeks over the floor, so `best_drop` takes him only when the add takes his place at
  QB (test: a 25-point free-agent QB over my 20 drops my QB; a WR add never does).
- **The ROS bar against a QB drop.** Rule 8's "rest of season over the drop" bar (`tv − drop ≥ 0.5`, and the row's
  `gain`) compares RB/WR/TE by rest of season. For a QB of mine against a non-QB add, `drop_worth` uses DropCost's
  lineup cost a weighted week (+ keeper), the drop list's `cost_wk`, not his own rest of season: a spare QB's
  points are points I never start. A QB against a QB add is still compared on rest of season.
- **Simulation.** A row with a QB add or a QB drop gets the waiver-QB replacement level (`repl_qb`), as DropCost
  floors the QB spot. Without it, dropping a spare QB read as losing every simulated injury week to an
  empty QB spot.
- **Streams (K/DEF), applied on purpose.** A stream drops a bench player whose cost is below its gain and who is worth no
  more than the best free agent at his position (`stream_drops`, `stream_caps`). Free-agent QBs are in
  `fa_pool`, so `caps["QB"]` exists. A spare QB with no start weeks, not a starter and not this week's auto-sub
  (`bench_drop`), whose `lineup_cost` + keeper loss is below the stream's gain, can now be a stream's drop. I
  added no extra QB rule: it is the CLAUDE.md rule as written. My starting QB is never a stream drop (he has start weeks).
- Tests: on a two-QB roster the spare QB (6 a week) is the WR add's drop and the plan's drop, and the drop list shows him (cost
  0, no start weeks, a bench drop). My only starter is not dropped for a WR add and is not in the drop list. A possible
  keeper QB is never a drop (rows, list, plan).

**Every RB/WR/TE output D2 can now change**
1. **Each RB/WR/TE target's drop** (`best_drop` may pick a spare QB). That moves the row's `gain` (ROS over the QB's
   lineup worth a week), its importance (simulated with the QB drop and `repl_qb`), `value_dollars`, bid,
   rank, Best adds order and the plan step's drop. On the fixture with a spare QB: WR "20" drops the QB, gain 9.4 → 13.3/wk.
2. **New RB/WR/TE rows.** A free agent who beats no RB/WR/TE drop by 0.5 a week but beats a spare QB worth ~0
   becomes a row (usually bench class, $0–1, ranked last). There are more rows, so the `QUICK_ROWS`/`IMPORTANCE_ROWS`
   cut binds more often (the same flood a 0-value Out drop already causes). The `quick` flags can change.
3. **Drop candidates list**: may show a QB (a bench spare: no start weeks).
4. **Plan**: the RB/WR/TE step's drop; the bench-depth step and its drop; a K/DEF stream's drop may be a spare QB
   (and `stream_off` reasons change when he is the only bench drop).
5. **Second look** (usage model): `drops[0]` can be a QB. Then `usage_gain` and its bid read his
   lineup worth a week, and the drop named is the QB.
6. **Demoted rows** ("would have been a target if nobody came back") compare with `drop_worth`.
7. **Keeper stash** reads the drop list, so its drop may be a spare QB.
8. **Stakes** (claim now or wait) of a step whose drop is a QB price that QB's weekly loss.
9. **`best_unclaimed`** in the plan (reads row gains).
Unchanged: `bid_value` (the page's value block keeps `repl_levels` without QB), the RB/WR/TE rows of a
one-QB roster whose only QB starts (test `test_the_rb_wr_te_rows_are_unchanged_by_the_qb` still passes).

### S3c/S3d test gap closed

`QBFilterInTheCut`: three waiver QBs close enough to be simulated (18.5–19.5 against my 20) but with no start
weeks, given keeper value (`keeper_facts` gain 400, so $ up to the 25% FAAB cap), which outranks most RB/WR/TE
rows. With 14 RB/WR/TE free agents and the cut binding, the RB/WR/TE rows, their `quick` flags and the plan must
match a build without QB targets.

### Mutations (11 Dec)
`scripts/dev/mutate.py`, `tests.test_waivers_qb`: **14 of 14 caught** in the end. The first run caught 9 of 14. D1d was
a poor mutation and D1g, D2c, D2d and S3c had no test. Tests were added (`test_the_drops_cost_is_netted`, the plan check in the dip
test, `test_a_qb_drops_worth_is_his_lineup_cost`, the uncapped keeper $ in `QBFilterInTheCut`) and the six re-ran: 6 of 6.

| id | broken rule | caught by |
|---|---|---|
| D1a | class gate put back | `QBRaisesLineup.test_rule` |
| D1b | start gains not passed (simulated again) | healthy, better QB of mine: no row |
| D1c | start gains at the playoff chance, not 1.5× | bye in Week 16: × 1.5 |
| D1d | start gain gross of the drop | `test_the_drops_cost_is_netted` |
| D1e | QB row gain left as ROS over the drop | one-week dip |
| D1f | pre-screen ignores later weeks | later-week starter screened in |
| D1g | plan gate on gain a week for QB rows | one-week dip (`plan_target`) |
| D2a | QBs not drops for RB/WR/TE adds | spare QB is the WR add's drop |
| D2b | possible keeper QB offered | possible keeper QB never dropped |
| D2c | QB drop's worth = his rest of season | `test_a_qb_drops_worth_is_his_lineup_cost` |
| D2d | QB drop's worth 0 (cost ignored) | same |
| S3c | QB filter off in the cut's ranking | `QBFilterInTheCut` |
| S3d | QB filter off before order/plan_top | `QBFilterInTheCut` |
| B1 | unvalued starter read as an empty spot | `UnvaluedStarter` |

Gate (`scripts/dev/gate.py --no-numpy`): 94 modules, 2,714 tests, OK (68 skipped). It ran before the last test-only
additions, which pass on their own (`tests.test_waivers_qb`: 25 tests OK). Page suite (`NODE_PATH=/opt/node22/lib/node_modules`):
73 tests, OK (2 skipped).

### Open questions (11 Dec)
1. **Playoff weight in $.** A QB row's points use rule 8's flat 1.5× for Weeks 15–17. RB/WR/TE importance still weights
   them at 1.5 × my playoff chance (`bid_value.week_weights`). $ a point is the same for both. Should RB/WR/TE
   move to the flat 1.5× too?
2. **Waiver QBs that only beat the floor in one week** are listed (e.g. the 9-point QB on my Week 16 bye, +2.5).
   That is the rule as decided, but several such rows can show for one bye. Collapse them to the best one?
3. **ROS tie-break.** `DropCost.key` breaks a cost tie on rest of season, so between a free spare QB and a free
   bench WR, the lower-ROS player (usually the WR) goes first. The spare QB is the drop only when he is strictly cheaper.
4. **Flood of bench rows** (output 2 above): with a ~0-worth spare QB, nearly every free agent with 0.5+ ROS a
   week becomes a row. They rank last and the cut bounds the cost, but the page's last Best adds rows may be $0 bench
   receivers.
5. CLAUDE.md rule 8 and `rules_detail.md` need the D1/D2 wording (chief of staff): "a QB target counts only
   the weeks he starts or covers"; "my QBs are drop candidates for any add".

## Owner's rule, 11 Dec: an add counts only if he plays

Owner, 11 Dec 2026: "Only one qb can play... why pick up another qb? One player that will start or could
break out and become a starter should be prioritised. Random adds make no sense. Moves only improve the team
if a player plays I.e. covers a bye week, a definitely injured player, becomes fantasy relevant as a possible
new rb1 or wr1." Built general, every position; no player is named in code.

### What changed
- **R1, one start-week gain, every position.** `waivers.qb_start_gain` is now `start_week_gain`: DropCost's
  best lineup on the priced weekly values (a bye is a None week, a certain absence a 0 week: ruled out,
  reserve list, the absence rule at chance 0), each spot floored at the 4th-best free agent, net of the
  drop, the weeks after this one. Every row passes it to `bid_value.importance(start_gain=…)`, so later
  weeks are never simulated: no injury depth, no drift. This week stays the planner's (a start or a better
  auto-sub, rule 5). **Listing gate** `plays_for_me` (was `qb_raises_lineup`): `pts_over_lineup` ≥ `MIN_GAIN`,
  any position; rows, plan steps and the cut all read it. A row's `gain` ("/wk") is `pts_over_lineup` per
  weighted week from his first week, every position. The ROS bar against the drop is gone (fix round,
  below): which drops a row may take, and its worth, are DropCost's and the start-week gain's alone.
- **The bench-depth $1 step is gone** (`depth_target`, `is_depth` and `build_plan`'s depth branch removed).
  Nothing replaces it as a separate step: a row in the plan now always plays for me, so `plan_top`'s row
  (any class, worth most in $, then start-week points) is the skill step and takes its drop before the K/DEF
  moves, as a starter's step always did. Bids still come from `bid_value.importance` (the class "bench" can
  still show for a row whose start weeks each add under `MIN_START_GAIN` but sum to 0.5+; its bid is then
  capped at $1 by the existing rule).
- **R2, one weighting.** `bid_value.py`'s flat 1.5× for `start_gain` rows is deleted: every row's points use
  `week_weights` (Weeks 15–17 at 1.5 × my playoff chance), as its $ a point; the row's "/wk" divides by the
  same weights (`waivers.weighted`, `span`).
- **R3, QB drop legality.** A QB of mine is a drop for a non-QB add (RB/WR/TE targets, the drop list, the
  K/DEF moves, the second look: `drops_any`, `drop_all`) only when the valued, non-IR QBs left still fill
  the QB-only slots (`qb_spare`). A QB add may still drop any of them.
- **R4, the listing rule in the cut.** `kept` (all positions) ranks first in the QUICK/IMPORTANCE cut, in
  `order` and `plan_top`; ranking is `value_dollars`, then `pts_over_lineup` (one quantity), never the
  mixed `gain` column.
- **R5.** A QB of mine is a "starter" in the drop rows (so never a K/DEF stream's bench drop) when
  DropCost's this-week lineup has him, or my lineup QB is in doubt and he is my best other QB this week.
- **R6.** Rows carry `gain_week` (this week's planner gain), `gain_ros` (later weeks a weighted week) and
  `this_week_only`; the plan step copies them, so `stakes.prune_plan` treats a this-week-only move (an
  auto-sub) as rule 8 requires.
- **R7, possible new starters lead Players to gamble on.** In `spikes.rank`, a free agent whose role opens
  (`key_mate_out`: the lead back with 40%+ of the carries, a receiver with 20%+ of the targets, out or gone)
  now ranks ahead of every other reason, ordered by the mate-out sign's hit rate × the role's share; his
  `why` and history lead with that reason. Before, such rows only had a reserved place after the first six
  (the order did not already do this). Others keep their order.
- **Pre-screen** `job_ok` (was `qb_job_ok`, QB only) runs for every position: this week, a starter of mine
  he could cover is in doubt, or DropCost's this-week lineup gains with him (QB: also the old slack
  window); later weeks, `start_week_gain` before any drop is above 0. B1's `qb_blind` stays.

### Listed rows on the fixtures, before → after (`tests/test_waivers_qb.board`)
| Case | Rows before | Rows after | What moved |
|---|---|---|---|
| healthy (my QB 20, FA QB 18) | 2 (WR 20 starter, RB 21 "starter soon" by simulation) | 1 (WR 20) | RB 21 gone; WR 20's gain 9.4 → 4.9/wk (his lineup gain, not ROS over the drop), $44.8 → $39.4 |
| my QB out | 7 | 5 | WR 23 (bench, $0.1) and RB 21 gone; WR 20's drop my out QB → WR 3 |
| my QB on bye Wk 16 | 5 | 4 | RB 21 gone; QB rows 9.1 → 4.6 $ (1.5 × p, not 1.5) |
| spare QB 6, WR 3 a keeper | 3 | 1 | RB 21 and WR 23 (bench) gone |
| 12 more RB/WR free agents | 10 | 8 | the bench WRs 404/410 gone; RB rows 4.3 → 0.1/wk (they start only in the Week 14 bye) |
| my QB 80% (auto-subs on) | 6 | 5 | RB 21 gone; the QB auto-sub rows stay (this week only) |
Plan steps: the same add and drop in every case.

**Every RB/WR/TE output that moves:** each row's `gain` (start-week, weighted), `importance` (weeks no
longer simulated: `pts_over_lineup`, `p_start` 0/1, class, `value_dollars`, `suggested`, why), rank and
Best adds order; which rows are listed (bench/depth rows gone); the plan's skill step (no depth step; a row
of any class that plays takes its drop before K/DEF); `gain_week`/`gain_ros`/`this_week_only` on rows and
the step (so prune_plan may now prune an RB/WR/TE this-week-only step); `best_unclaimed`/skipped text (fewer
rows); the cut's `quick` flags; drops for non-QB adds never an only QB; the K/DEF moves never drop a backup
QB who covers this week. Unchanged: the second look (still simulated on `drops_any[0]`), keeper stash,
`board.waivers.bid_value`.

### Tests
New `tests/test_waivers_plays.py`: healthy roster → no depth rows at any position, no QB row; a bye (Week 16)
→ a cover row worth that week × the weights; a certain absence (0 weeks) → a cover in those weeks only; a
Questionable QB → an auto-sub row, this week only (R6, `stakes.future_value` false); R2 weights on a WR row;
R3 weak only QB with every receiver protected; R5 backup QB a starter while mine is in doubt; R7 ordering
(a 55% back, then a 25% receiver, ahead of a stacked snap + usage + trending row; a 16% receiver is no
opening). Updated tests (old depth behaviour or old weights):
- `test_waivers_qb`: `test_rule` → `plays_for_me`; `CountStartWeeks` weights from the board (1.5 × p, the
  bye test asserts 1.5 × p, D1c rewritten); plan step `gain_ros`/`gain_week` = the row's (R6);
  `test_a_qb_drops_worth_is_his_lineup_cost` now uses WR 20 against a 15-point spare QB (WR 23 no longer
  plays, so is no row); the two cut tests use QUICK_ROWS 4 / IMPORTANCE_ROWS 2 (fewer rows reach the cut).
  `board()` gained `values`/`statuses`.
- `test_waiver_streams`: `ImportanceIsBounded` tests the cut's mechanism with the listing rule off and a
  token start gain (its pool is bench depth by design); `test_the_plans_claim…` gives "21" later start weeks;
  `test_k_and_def_moves_have_first_call_on_a_thin_bench` → `test_a_row_that_plays_is_the_step_and_keeps_its_drop`;
  `DepthClaimAndStreamOnOneDrop` expects the row to keep its drop at +0.6; the return-curve test checks the
  ROS bar, not `gain = ros − drop`.
- `test_drop_rank.SkippedBidIsNoClaim`: `depth_target` → `plan_target`.
- `test_offline.test_game_over_counts_from_next_week`: the CCC back is no longer a row; the from-week rule
  is still checked through `helps_this_week`.

### Fix round (11 Dec): gate green, the builder's open questions closed
**Gate failures, each cause confirmed.**
- `test_team_news…test_every_key_teammate_out_surfaces_its_beneficiaries`: R7 moved role openings ahead of
  the stacked rows. **Expectation changed (owner's rule):** the openings lead, by hit rate × share (the 55%
  back's b1, b2; the 28.5% receiver's a3, a1, a2; the 22% receiver's c0, c1, c2), then s0–s5 in their old order.
- `test_waiver_streams…test_a_ruled_out_free_agent_is_on_the_curve…` and `test_waiver_rules.InDoubtFlag`:
  the healthy free agent "21" beside "20" was a row only as injury depth, so no row (StopIteration). Fixture
  fix, rule unchanged: `TargetsUseTheDropsRule.rb21_starts_once()` gives him a real start week (my RB "5" on
  bye two weeks out, three 2-point waiver backs under him as DropCost's floor), as `test_waivers_plays` does.
- `test_cards_absence…locked_team_keeps_the_pre_kickoff_value`: every free agent was 13 later, so the 4th-best
  free agent floor equalled "20" and he never beat it. Fixture fix: the other free agents 3 later; the
  pre-kickoff this-week rule is checked as before.
- `test_sub_slot_value.WaiverCover.test_the_row_words_follow`: **expectation changed (owner's rule):** a
  "bench"-class row that plays for me is now a plan step (no class gate, no depth step); added: one under
  `MIN_GAIN` start-week points is none.

**Q1, the ROS bar goes (chief of staff).** `best_drop` now takes every legal drop (`drops` for a QB add,
`drops_any` otherwise: `can_drop`/`qb_spare`, possible keepers, IR and `recent_drops` stay as `drops` holds
them); no `tv − drop_worth ≥ MIN_GAIN` filter and no row gate on `ros_gain`. `ros_gain` is display only (it
names the second look and a return that cost a row; `returns_demoted` now drops a player who is listed).
Test: `test_waivers_plays.DropsByDropCostAlone.test_a_bye_cover_under_a_bench_players_ros_takes_that_drop`
("21" at 5 covers the Week 16 bye and drops "9", 6 a week, who never plays).
**Expectations changed by Q1:** `ImportanceIsBounded` (listing rule off by design) now has 12 rows, not 11, and
the fixture's "23" is a row there ("20", "21", "23"): "23" was under the ROS bar; its second-look test counts
"21"'s target row too (3 importance calls; 1 with `SECOND_LOOK` 0).
**Q2, the second look passes the listing gate.** Each candidate's usage-model weeks get a start-week gain over
`drops_any[0]` and `plays_for_me` must hold before the `SECOND_LOOK` cut; the row's own importance gets its
start-week gain too (no simulated depth). `importance_usage` is that gate's block (no longer `quick`).
Test: `ImportanceIsBounded.test_a_second_look_must_play_for_me` (no start week → not shown; a 5-point week → shown).
**Q3, a QB drop's DropCost cost.** `DropsByDropCostAlone.test_ignoring_a_qb_drops_cost_is_caught`: my QB on
bye in Week 16, the backup QB (8) covers it; WR "20" drops bench WR "9", never the QB.

**Mutations** (`scripts/dev/mutate.py`, suites test_waivers_plays, test_waivers_qb, test_team_news,
test_waiver_streams): see the table below.


| ID | Mutation | Result |
|---|---|---|
| R1a | no start gains for non-QB rows | caught (test_waivers_plays CoverRows bye) |
| R1b | listing gate QB only | caught (DropsUseTheNoTimelineRule) |
| R1c | bench class makes no plan step | caught (PlanTopRow) |
| R2 | flat 1.5× for start-gain rows | caught (CoverRows bye) |
| R2b | /wk on flat weights | caught (OneWeighting) |
| R3 | only QB a drop for a non-QB add | caught (OnlyQBIsNoDrop) |
| R4 | cut ranks unlisted rows with the rest | caught (QBFilterInTheCut) |
| R4b | order/plan_top see unlisted rows | **MISSED** (near-equivalent: `rank` already puts unlisted rows last; only extra full sims when fewer than TARGET_ROWS rows list) |
| R5 | backup QB not a starter while mine is in doubt | caught |
| R6 | gain_ros includes this week | caught |
| R7 | openings don't lead (old text fixed to `out.sort(`) | caught (NewStartersLead) |
| R7b | openings keep their old lead reason | **MISSED** |
| J1 | doubtful starter no longer screens covers in | **MISSED** |
| J2 | screen ignores later weeks | caught |
| D1 | ROS bar against the drop back (Q1) | caught (DropsByDropCostAlone) |
| D1b | rows gated on ROS over the drop (Q1) | caught (DropsByDropCostAlone) |
| S1 | second look skips the listing gate (Q2) | caught (test_a_second_look_must_play_for_me) |
| D2d | a QB drop's DropCost cost ignored (Q3) | caught (test_the_drop_for_a_qb_add_is_my_out_qb) |

15 of 18 caught. **Left:** tests for R4b, R7b, J1; `tests.test_page` fails 4 (fewer waiver rows on the
fixture board: `test_best_adds_after_his_game`, `test_waivers_after_kickoff`,
`test_waivers_after_kickoff_rule_is_load_bearing`, `test_a_waiver_row_shows_its_keeper_mark`), not yet fixed.
Gate (`scripts/dev/gate.py --no-numpy`): 2717 tests OK.

### Page fix round (11 Dec)
**Page suite, each cause confirmed.** The fixture board (`build_board(fixtures.inputs())`) now lists one waiver
row ("20"); "21" was a row only as injury depth. `test_best_adds_after_his_game` (unpacks two rows),
`test_waivers_after_kickoff` and `…_rule_is_load_bearing` (`targets[1]`, the "21" still-to-play row) and
`test_a_waiver_row_shows_its_keeper_mark` (needs 2 rows) all failed on that. **Fixture fix, no expectation
changed:** `fixtures.rb21_starts_once()` (moved from `test_waiver_streams`, which now calls it) gives "21" a
real start week (my RB "5" on bye two weeks out; three 2-point waiver backs as DropCost's floor), and those
three tests' boards are built inside it, so each checks its page rule on the same two rows ("20", "21") as
before. `tests/smoke.mjs` is unchanged.

**The three missed mutations now have tests** (`tests/test_waivers_plays.py`):
- R7b: `NewStartersLead.test_an_opening_leads_its_row_over_a_stronger_sign`: a back whose snap step-up (70%)
  led his row and whose 55% lead back is out leads with the opening's words, rate and history line.
- J1: `TheDoubtScreen.test_a_starter_in_doubt_screens_his_covers_in`: my QB 80% to play, the QB-only screen
  slack off; the waiver QBs beat no lineup week, so only the doubt screen admits them; they stay auto-sub rows.
- R4b: `FullSimsOnlyForListedRows.test_unlisted_rows_take_no_full_simulation_when_few_are_listed`: one row
  lists, the cut binds (QUICK_ROWS 4, IMPORTANCE_ROWS 2) and unlisted quick rows reach it (a listed starter
  counted at full chance screens every cover in); after the cut's best two, a full simulation goes only to a
  listed row. R4b is observable only as cost (extra full simulations), not on the board; the test counts them.
No change to `scripts/waivers.py` or `scripts/spikes.py`.
Gate (`scripts/dev/gate.py --no-numpy`): 2717 tests OK; `tests.test_waivers_plays` was in no CI suite list, so it
is added to `board.yml`'s offline suites (17 tests OK through the gate). Page suite
(`tests.test_page`): 73 tests OK (2 skipped). Mutations (full spec): **18 of 18 caught** (R4b by
FullSimsOnlyForListedRows, R7b by NewStartersLead, J1 by FullSimsOnlyForListedRows first, TheDoubtScreen too).

## Questionable one-liner (owner, 11 Dec)
Owner: "No. This is too wide. A player like Devonta smith was limited twice this week, but it's to manage his
workload and he wil play. You can have 5 of them in a week. We can rather have a one liner at the end of
waivers specifically speaking to questionable players. Our model should be able to judge whether or not a
player will play too."

### Q1: a starter of mine in doubt is no waiver need
One mechanism, `waivers.doubt_plays(players, lineup_ids, played)`: a copy of my roster where each starter in
doubt (`model.player_in_doubt`, i.e. `status.in_doubt`) still to play, not on bye, counts as playing at his
healthy number (chance 1, no listing, no slot worth). Ruled out (chance 0) and byes stay holes; later weeks
are untouched (the cards' priced weeks and the absence rule). Every place the in-doubt cover reached waivers:
- **Planner gain (WeekMoves):** built on `wplayers` (doubt_plays), and `WeekMoves.move` counts a pickup this
  week only when he is in the planner's lineup: a pickup on my bench (anyone's auto-sub) gains nothing. The
  `"cover"` record ("Better auto-sub for X than Y") is gone, with `COVER_MIN_GAIN`.
- **bid_value's this-week roster** (`my_lineup`): from `wplayers`, so the no-planner fallback agrees.
- **`covers`** (the `slot_value` auto-subs passed to `bid_value.importance`): removed; `importance` has no
  `covers` argument (`lineup_impact`/`covered_lineup` keep theirs as library functions, unused by waivers).
- **"auto-sub" importance class:** removed from `bid_value.CLASSES`, `LABELS`, `classify`, `suggest_bid`
  (the "helps this week as your auto-sub" bid), `cover_words` (deleted), the waiver order and the page's
  `IMP_LABEL` (an "auto-sub" class now fails the smoke test as unlabelled).
- **Pre-screen (J1, `job_ok`):** the doubt screen (`doubt_pos`) is gone; a free agent is asked only when
  DropCost's lineup gains with him in it, this week (on `wplayers`) or later.
- **DropCost's this week** (`this_vals`): from `wplayers`, so `start_week_gain`, `best_drop`, plan steps and
  bids no longer gain from beating a starter's chance-scaled number.
- **K/DEF streams:** `kdef_pool`'s `mine_all` reads `wplayers`, so my K/DEF in doubt counts at his healthy
  number this week and no stream covers him.
- **Second look and suggestions:** both read the rows' importance above (no own cover path), so nothing more.
- **Kept (rule 5, my own bench):** `auto_sub_for` on drop rows (my bench auto-sub is no stream drop) and R5
  (my backup QB is a starter while my QB is in doubt): these protect rule 5's own-bench auto-subs, not a
  waiver gain.

### Q2: the line
`waivers.questionable_line(doubts, free_agents, now, tm)` → `board.waivers.questionable_line`, rendered last in
the Waivers view (`#questionable`). My starters in doubt still to play (board lineup, not locked/kicked off,
not on bye), our chance (`model._chance`, the slot worth's), most at risk first, ties on the short name
(`suggestions.short_names`). For the most at risk under 50% (`status.SUB_SOUND_P`), the best free agent who
fits his spot (`lineup.eligible` of his slot), has a game, and is addable before both games
(`addable_before`), on our model's number this week (RB/WR/TE/QB rows and K/DEF candidates).
`model._say`: ≤ 2 sentences, ≤ 140 characters; the numbers go first (the list's %, then "35% to play" →
"in doubt"), then names ("+N more"). None with nobody in doubt. Plain string, so `display.public_board`
passes it as is; every member's board gets it (built in `waivers.build`).
Examples (fixtures): "Questionable: Foxtrot 90%, Delta 91%, Golf 92%, Bravo 94%, Echo 97% to play." (five
limited starters, no rows from them: the targets equal the healthy board's); "Kilo 35% to play: Papa is the
best add before his game." (my QB 35%, no QB row or step); 13 long names → ≤ 140 characters. Note: the
owner's example ("Smith 94%, Kelce 88%") reads least at risk first; the brief's rule (most at risk first) is
what is built.

### Tests changed, with reasons
- `test_sub_slot_value.WaiverCover`: `…better_auto_sub_is_a_target…` → `test_a_better_auto_sub_is_no_target` (gain 0,
  class bench, $0); `…does_not_start_over_a_slot…`, `…dropping_the_sub…`, `…qb_in_doubt…`, `…te_slot…`,
  `…locked_starter…`: same shapes, cover asserts become "no gain, no cover" (the starts/holes parts kept);
  `test_names_are_short_and_told_apart` (cover words, gone) → `test_doubt_plays_counts_my_starters_in_doubt_as_playing`;
  `test_the_row_words_follow` uses a starting pickup; `test_classes`: a cover is "bench", no "auto-sub" class.
- `test_sub_slot_value.OnTheBoard.test_waivers_get_the_covers` → `test_waivers_get_no_covers`.
- `test_waivers_plays`: `plays()` no longer accepts a cover; `CoverRows.…questionable_starter…auto_sub_row…` →
  `test_a_ruled_out_starter_gives_a_cover_row_for_this_week_only` (R6 kept: gain_week > 0, gain_ros 0; no line);
  `TheDoubtScreen` (J1) → `test_a_starter_in_doubt_screens_nothing_in` (no QB job asked);
  `FullSimsOnlyForListedRows`: unlisted rows now reach the cut as WRs/backs a hair over my weakest starter
  (under MIN_GAIN net of the drop) instead of covers for a Questionable WR; R4b's intent unchanged.
  New `QuestionableLine` (7 tests: five limited starters, 35% starter, kicked-off starter (and a bench player
  in doubt) left out, my kicker 45% gets no stream, no auto-subs (max_subs 0) and no QB job asked, an add
  past kickoff, the cap).
- `test_waivers_qb.AutoSubQB` → `test_a_free_agent_qb_is_no_auto_sub_row`; `QBRaisesLineup` drops the
  "auto-sub" class line.
- `test_page`: `test_every_importance_class_has_a_label` uses "starter soon" (and "auto-sub" must now fail);
  new `test_the_questionable_line_sits_last_in_waivers`.

### Results
Gate (`scripts/dev/gate.py --no-numpy`): 2738 tests OK (`tests.test_waivers_plays` in the CI list, run).
Page suite (`tests.test_page`, NODE_PATH=/opt/node22/lib/node_modules): 74 tests OK (2 skipped).
Mutations (spec `plays/mut.json`, 31): J1 removed (the code is gone; its return is Q1f). **31 of 31 caught.**

| ID | Mutation | Caught by |
|---|---|---|
| Q1a | WeekMoves on the raw roster | QuestionableLine five limited starters |
| Q1b | bid_value's this-week roster raw | QuestionableLine without auto-subs |
| Q1c | DropCost's this week raw | QuestionableLine without auto-subs |
| Q1d | a bench pickup (auto-sub) gains this week | WaiverCover.test_a_better_auto_sub_is_no_target |
| Q1e | doubt_plays a no-op | QuestionableLine five limited starters |
| Q1f | the doubt screen back in job_ok | TheDoubtScreen |
| Q1g | K/DEF streams read my K at his chance | QuestionableLine kicker |
| Q2a | least at risk first | five limited starters |
| Q2b | an add for anyone in doubt (no 50% bar) | kicked-off starter |
| Q2c | add not addable before the game | add past kickoff |
| Q2d | kicked-off starters named | kicked-off starter |
| Q2e | no 140 cap | the cap |
| Q2f | line not last in Waivers | test_page questionable line |
| Q2g | bench player named | kicked-off starter (bench "3") |
R1a-R7b, J2, D1, D1b, S1, D2d: all still caught (R6 now by the ruled-out this-week-only row).

## Review fixes 2 (11 Dec)
Owner's rules (11 Dec): an add counts only if he plays for me; a Questionable starter is no waiver need,
only the one line at the end of Waivers.
- **B1 (blocking): the line's add beats my own bench.** `questionable_line` names a free agent only when
  his this-week number beats `d["cover"]`, my best sound bench player who fits that starter's spot
  (`status.sub_sound` with `model.hurt_pending`, the board's own rule-5 sub `slot_value.sub_id` among
  them, on `model.known_pts`; not on bye, IR, or kicked off). Otherwise the line keeps the chance only.
  `board(my_qb=20, fa_qb=14, doubt=0.35, max_subs=2, my_backup=15)` → "Questionable: Kilo 35% to play.";
  with `my_backup=10` → "Kilo 35% to play: Papa is the best add before his game."
- **S1: DropCost's week weights are the rows'.** `DropCost(..., weights=)` takes the build's one
  `bid_value.week_weights(wk, p_po)` table (Weeks 15–17 at 1.5 × my playoff chance); `drop_worth` and
  `drop_candidates_by_cost(..., weights=)` (cost_wk) read the same table. A library call without it gets
  `week_weights(wk, 1.0)` (the old flat 1.5×). Test: A 3 a week in Weeks 15–17 vs B 4 in Week 14 at p=0.2
  → A (2.7 < 4); at p=1 → B.
- **S2: a later week is our model's call.** In DropCost's lineup (so `start_week_gain`, `best_drop`, the
  pre-screen and the drop list), a later week the absence rule chance-scaled (`ros.p_back`, 0 < p < 1)
  counts at his if-plays number (weekly / p_back) at `PLAYS_P` (= `status.SUB_SOUND_P`, 50%) or more,
  and as a hole under it. p_back 0, the reserve list and long absences stay holes. `PLAYS_P` is also the
  line's "best add" bar (one constant). Note: the fixture's scenario A sets the week to 12 without a
  `p_back`, so it is still read as 12 (no chance to judge on); the test gives it `p_back` 0.6 (no QB row)
  and 0.4 (a QB row for that week only). The S2 step is `waivers.later_if_plays`; two `test_waiver_streams` tests on an Out player's drop pricing patch it to the chance-scaled week (with S2 he starts once his p_back reaches 50%, so he is no listed drop; asserted there).
- **S3:** the line leaves out starters in `status.slight_doubt` (unlisted, just under 95%).
- **S4:** `my_qb_doubt` = `model.player_in_doubt` on a starting QB still to play (not kicked off, not on
  bye), doubt_plays' own test. Test: my QB 35% kicked off → my backup QB is no longer marked a starter.
- **N1:** each chance reads `model.to_play` ("Kelce 88% to play"); the heading is "Questionable:" only
  when every starter it names is listed Questionable, else "In doubt:". Full stops in names are dropped
  in this line ("St Brown", "DJ Moore"), so any full stop counted ends a sentence: ≤ 2 sentences.
- **N4:** a row's `this_week_only` is `not stakes.future_value(row, wk)`, whose thresholds are named
  (`stakes.LATER_MIN` 0.5 later points, `LATER_ROS_MIN` 0.05 a weighted week): one test for both.

Tests: `test_waivers_plays` (`QuestionableLineReview2` 6, `MyQbDoubt`, `LaterWeekChance`, `ThisWeekOnly`;
the five-starter and past-kickoff expectations now read "to play" per player and pass a status),
`test_drop_rank.ReviewFixes2` (S1, S2). Gate (`--no-numpy`): 2752 tests OK. Page suite: 74 OK (2 skipped). Mutations R2-B1, S1, S2, S2b, S3, S4, N1, N4: 8 of 8 caught (N4 after its test raised stakes' constants out of reach).

## QB margin bar (owner, 12 Dec)

The question: "What should the bar for listing an add be?" The owner's answer (12 Dec 2026): "Bigger bar
for QB". RB, WR and TE keep 0.5 a week. A QB must beat my starter by a clear margin (e.g. 2+ points in a
week), or cover a bye or a certain absence. What prompted it: PR #84's live test
(`tests/test_waivers.py` `test_bids_never_exceed_my_faab`, every target's `gain` ≥ `MIN_GAIN`) failed
on the real league. A free-agent QB was listed at +0.41 a week because our model had him barely
outscoring my starter in a few weeks. The gate was 0.5 start-week points *in total*; the row shows a
*per weighted week* gain.

### What changed (`scripts/waivers.py`)
- **One per-week bar, every row.** `importance_for` stores `gain_wk`: the block's `pts_over_lineup`
  divided by the weighted weeks from his first week (`span`, the one `bid_value.week_weights` table).
  The row's `gain` is `round(gain_wk, 2)`, and `plays_for_me` lists a row only at `gain_wk` ≥
  `MIN_GAIN`. That one gate runs in the importance cut (`kept`/`rank`), the full-sim top-up, the row
  filter, `plan_top`/`plan_target` (through `gain_ok`) and the second look (`importance_usage` carries
  `gain_wk`). So the row, its bid and the plan read the same number. A block without `gain_wk` (a
  library call) still reads `pts_over_lineup`.
- **QB: `qb_margin_weeks(dc, add, first)`, `QB_BEAT_MARGIN = 2.0`.** My starting QB is the QB of mine
  in DropCost's best lineup in the most weeks (ties: more points, then id). A week counts when he has
  no value there on DropCost's priced basis, or when the pickup's weekly number beats his by 2.0 or more
  on that same basis. "No value" covers a bye, a certain absence (chance 0, the reserve list, a long
  absence) and a later week our model puts under `PLAYS_P` (`later_if_plays`). With no QB of mine, every
  week counts. With a QB spot shared with other positions (superflex), the rule is off (None).
  - Later weeks: `start_week_gain` keeps a QB pickup's gain only in those weeks. Any other week counts
    `min(v, 0)`, so a drop's cost still shows.
  - This week: `importance_for` gives a QB whose this week doesn't qualify no this-week number and no
    planner, so he counts 0 there (less any loss from the drop).
  - He must also clear the per-week bar above.
- **`job_ok` agrees.** For a QB (not blind, not superflex), it asks for a job only when
  `qb_margin_weeks` returns some week. A qualifying this week is always screened in. A later week is
  screened in when `start_week_gain` (already QB-filtered) gains there. So it never drops a QB the rule
  would list, and it skips QBs that can't qualify. `QB_SCREEN_SLACK`/`QB_SCREEN_SHARE` and
  `my_qb_weeks` are gone.

### Numbers on the fixture (Week 5: 10 regular weeks + 3 × 0.75 = 12.25 weighted weeks)
| case | gain | listed |
|---|---|---|
| QB 1.0 better than my healthy QB every week | 0 | no (and not even a job) |
| QB 2.5 better in one week (DropCost unit) | that week only: 2.5 points, ~0.18/wk | counts, but under the bar |
| QB 1.0 better + my QB 8 in Week 10 | Week 10 only, 7.25 pts → 0.59/wk | yes |
| My QB's Week 16 bye, FA 1.0 better otherwise | Week 16 only, 9.32 × 0.75 → 0.57/wk | yes |
| My QB ruled out this week only | this week only | yes |
| RB bye cover, 6.66 pts in Week 16 | 0.41/wk | no |
| RB bye cover, 9.11 pts in Week 16 | 0.56/wk | yes |

### Existing expectations changed, with reasons
These bye or absence covers no longer clear the per-week bar:
- `test_waivers_plays.CoverRows.test_a_bye_week...`: "21" at 9 in Week 16 covered 4.62 points, 0.29/wk.
  The test now asserts that case gives no row. Raised to 16, he covers ~10.8 points (0.66/wk) and is
  listed.
- `test_a_ruled_out_starter...`: a 6.0-point cover this week was 0.49/wk. "21" is now 12 this week (9
  points, 0.73/wk).
- `DropsByDropCostAlone.test_a_bye_cover_under...`: 5 a week gave ~0.1/wk. Now 4 a week and 16 in
  Week 16, and his ROS is still under the drop's.
- `fixtures.rb21_starts_once`: "21" was at 0.47/wk. "7" is now on bye too at wk+2, which gives 0.96/wk.
  Used by `test_waiver_streams`, `test_waiver_rules` and `test_page`.
- `test_waiver_streams...test_a_second_look_must_play_for_me`: 5 points in one week was 0.41/wk, now no
  row (asserted). 7 points lists.
- The certain-absence cover (Weeks 10 and 11, 0.75/wk) is unchanged.

The QB rule changed these:
- `test_waivers_qb.CountStartWeeks.test_a_one_week_dip...`: a dip to 10 was 0.44/wk; it was a plan step
  under the 11 Dec total, but now gives no row (asserted). The dip is now to 6.
- `test_the_drops_cost_is_netted`: the netted row is 0.9 points (0.07/wk), now no row (asserted). The
  netting itself is read with `MIN_GAIN` patched to 0.05.
- `QBJobsBeforeTheCut.test_many_waiver_qbs...`: the three close QBs (18.5–19.5 vs my 20) are no longer
  simulated at all (they were simulated, then dropped).
- `TheDoubtScreen` and `test_without_auto_subs...`: the `QB_SCREEN_*` patches were removed, because the
  constants are gone and the screen is structural now.

### Tests and results
- New tests:
  - `test_waivers_qb.QBMarginBar` (7): the 2.5-week unit, holes (bye, chance 0, under `PLAYS_P`),
    superflex off, 1.0 better → no row and no job, the big-margin week alone, the this-week-only hole,
    the bye cover.
  - `QBRaisesLineup.test_the_bar_is_the_rows_own_per_week_gain`.
  - `test_waivers_plays.CoverRows.test_the_per_week_bar_every_position` (0.41 → no row, 9.1-point cover
    → 0.56/wk listed).
- Gate (`--no-numpy`): 2782 tests OK. Page suite: OK (2 skipped).
- Mutations: 10 of 10 caught:
  - P1: total bar instead of per-week.
  - P2: wrong span.
  - P3: row gain is not the gate's number.
  - Q1: margin 0.
  - Q2: holes don't count.
  - Q3: `start_week_gain` unfiltered.
  - Q4: this week unfiltered.
  - Q5: `job_ok` lets every QB in.
  - Q6: `job_ok` drops a this-week-only hole. This was first missed; the this-week-only test was added
    for it.
  - Q7: QB bar on every position.
- The live test is not run here (no network). It holds by construction: a listed row's `gain` is
  `round(gain_wk, 2)` and the gate is `gain_wk` ≥ 0.5.
