# Future weeks on this week's model

Owner, 25 Dec 2026: "Future weeks should use the same model that is used for 'this week'".

**Result: not scored yet.** (Task 2 writes this section. Nothing below compares a number with actual points.)

Registration: `reports/registry/future_same_model.jsonl` (commit 8c1222af, before any score): one primary,
`same_model_own_game`, and seven diagnostics. Frame script: `scripts/dev/futuremodel/frame.py`.
Line numbers are this branch's (main at 799760a0).

## Inventory: what makes each number today

"Blend" = `scripts/blend_live.py` `healthy` (:238) on the weekly export (`scripts/train_blend.py` `recipes` :920).
"Base" = own_model through `matrix.live` (`scripts/matrix.py:1520`). L2 = linear, M1 = boosted trees, champ = the Base as
a member, R3m = the weekly-rank member, family = RB's context members (today L3, A4, H5, M1).

### RB, WR, TE

| Horizon | RB | WR | TE |
|---|---|---|---|
| **This week** (`RECIPE["this"]`, `blend_live.py:58`) | Stack of champ + family + rank member (R3+s) when the weekly scrape is at most 3 days old (`own_model.rank_fresh` :1985), else the same stack without it (E3+s). | Weighted L2, M1 and rank member (R3+s) when fresh, else the plain average of L2 and M1 (E4+s). | Average of champ, L2, M1 and the rank member (R3+s) whenever a scrape exists, else champ, L2, M1 (E6+s). |
| This week's layers (`blend_model.from_members` :1294) | Base share 0.30 + up to 0.10 by the line (`R1_DERIVED` :882); high-line lift at 25+ implied, capped 0.05 (:1162); triggered recency 0.10 (:1060); statuses, weather and inactives in the row. | Base share 0.30 + up to 0.10; QB-change lean to 0.5 (:931); return lean (:957) unless the rank member reads returns; triggered recency 0.10, 0.5 on a QB change; rain as an input (:113). | Line lean, 0 to 0.5 by the line (:847); QB-change lean; high-line lift; triggered recency 0.10; rain as an input. |
| **Next week** (`RECIPE["next"]` = "later"; rows `fs_live.next_week_rows` :445) | Average of champ, L2, M1 (E6+s). **Differs:** no family stack. | Average of L2, M1 (E4+s): the same recipe as this week without a rank. | Champ, L2, M1 (E6+s): the same recipe as this week without a rank. |
| Next week's layers | Line lean only (0 to 0.5), high-line lift. **Differs:** no Base share, no triggered recency, no rank, no statuses, no rain. | Line lean only. **Differs:** no Base share, no QB-change lean, no return lean, no triggered recency, no rank, no statuses, no rain. | Line lean, high-line lift. **Differs:** no QB-change lean, no triggered recency, no rank, no statuses, no rain. |
| **Each week after next** (`later_weeks.later_value` :238, `weekly` :256; `model.skill_ros_live` :912) | Shown number (median): 0.5 x next week + 0.5 x the Blend on a neutral game (recipe "later", no layer at all). Held flat to Week 17; byes empty. Sums (mean): the same, then 0.70 x it + 0.30 x the Base's own later value (`DERIVED_R1_FLAT` :115). **Differs:** recipe, every layer, and the week's own game is not read. | As RB (the 0.30 share applies on the mean). **Differs:** every layer; the week's own game is not read. | 0.5 x next week + 0.5 x neutral on both bases; no Base share. **Differs:** every layer; the week's own game is not read. |
| **Rest of season** (`model.Ctx.ros_live` :968) | Sum of the mean weeks above; then the absence rule (`waivers.priced_ros` :884) and the delivery factors 0.919 to 0.847 (`scripts/delivery.py`, `waivers.delivered` :862). | same | same |
| **Weeks 15-17** (`playoff_avg`, `model.py:855`) | The same weekly numbers, averaged; counted 1.5x in waivers. No model of its own. | same | same |
| **Trade values** (`trades.ros_weekly` :606) | `Ctx.ros_live` + `priced_ros`: the same weeks as the card, plus keeper value. | same | same |
| **Keeper, next season** (`keepers.project` :516, `prospect_project` :718) | A different question (next season's points a game over replacement): carryover from this season's points, games and age; young players the prospect model. Not a weekly model. | same, WR adds off-season context | same |

### QB, K, DEF (no Blend; `data/blend_switch.json` has no entry for them)

| Horizon | QB | K | DEF |
|---|---|---|---|
| This week | Base (`matrix.live`, mean + shift, `own_model.FIT_MODE` :284) with the QB component model. | Base with `own_model.add_k`. | Base with the defence inputs. |
| Next week | The same model on next week's game (`model.next_week_values` :1420). **Same model**; no statuses, no weather. | same | same |
| Each week after next | `model.qb_weekly` :1007: next week's number x how the component projection (`qb_proj`) rates that week's opponent and line against next week's, clipped 0.75 to 1.30 (`model.qb_ros` :1055). **Differs:** a scaled level, not the model run on that game. | `waivers.kdef_ros_live` :2809: the K/DEF week model (`scripts/kdef.py`) x the Base's view of him this week (`matrix.scale` :1675). **Differs:** a second, simpler model, scaled. | same as K |
| Rest of season, Weeks 15-17, trades | Sums of those weeks; QB and K take the delivery factors, DEF counts in full. | | |
| Keeper | QB as RB/WR/TE; K and DEF are never kept. | | |

### Why a future week differs from this week, case by case

| Difference | Reason | Where it was decided |
|---|---|---|
| No weekly rank after this week | Missing input: a rank for a later week does not exist. | CLAUDE.md "Expert ranks: one use only"; `reports/foundation_rankgate.md` |
| No statuses, inactives or weather after this week | Missing input: the report, the forecast and inactives are this week's. Rain was tested a week ahead and found to be noise. | `reports/research_rain_blend.md` section 5 (`blend_live.no_rain` :1079) |
| Lines after next week | Missing input: books post about a week ahead. The Base estimates a later line from each side's scoring (`model.Data.lines`, `model.py:226`). | `reports/research_later_weeks.md` |
| RB recipe E6+s instead of the stack | An adopted test: the plain average beat the stack a week and more ahead. | `reports/foundation_champion_check.md` ("Later weeks and rest of season: E6+s", +1.8%, z 8.5) |
| Next + neutral, held flat, instead of each week's game | An adopted test on the Base: its week-to-week moves on estimated lines made later weeks less accurate than a flat level. | `reports/research_later_weeks.md` (+0.91%, z 6.3); re-checked on the Blend, `reports/later_weeks_blend_recheck.md` |
| No Base share on next week; none on the shown later weeks; 0.30 on the sums at RB/WR only | The share was derived on this week's rows only (no point-in-time later rows were on disk); the sums got it on 24 Dec; the shown weeks are held. | `reports/redo_r1_blend_leans.md`, `reports/later_weeks_r1_flat.md` |
| No QB-change lean, triggered recency, return lean after this week | Never tested on a future row (`QB_LEAN_KINDS`, `TRIG_KINDS`, `blend_live.py:60-61`). | `reports/blendfix2_round.md`, `reports/research_wr_qb_lean.md` |
| QB later weeks scaled, K/DEF from a second model | Cost and an adopted test: a Base pass per later week costs about as much as this week's pass. | `reports/research_2026_11_30.md` (QB anchor: +0.94%, z 2.55) |
| Delivery factors, absence rule on later weeks | Not a model difference: they price missed games on top of whatever the weekly number is. They stay as they are under any outcome here. | `reports/research_delivery.md`, `reports/returns.md` |

## Design: "this week's model" on a future week

**The number.** For an RB, WR or TE and any week w after this one: `blend_live.healthy(model, rows_w, "this")`,
the function that makes this week's number, on a row built for week w's own game, with no rank scrape. No next/neutral
mixing and no extra Base share on top (this week's recipe already carries its own).

| | RB | WR | TE |
|---|---|---|---|
| Recipe served on a future row | E3+s (stack without the rank member) | E4+s | E6+s |
| Layers that can fire | Base share 0.30 to 0.40, high-line lift, triggered recency | Base share 0.30 to 0.40, QB-change lean, return lean, triggered recency | line lean, QB-change lean, high-line lift, triggered recency |
| What changes against today | recipe, the Base share on the shown weeks, each week's own game | the Base share on the shown weeks, the leans, each week's own game | the leans, each week's own game. Next week on its own is unchanged unless a QB change or a trigger fires. |

**Stand-ins for what a future week does not have** (fixed in the registration, none tuned):

| Missing | Stand-in | Why |
|---|---|---|
| Weekly rank | none: the model's own rank-free recipe | That is what the model serves today when a scrape is stale. |
| Lines, week +1 | the posted line | Books post a week ahead; the frame's next-week rows already use it. |
| Lines, week +2 on | `model.Data.lines` (`scripts/model.py:226`, `_ppg` :222): team spread = mean(own points scored, opponent's allowed) - mean(opponent's scored, own allowed), total = their sum, last 8 games; 0 and 44 with under 2 games | The estimate the live build already makes for a week with no line (`matrix.live` for a later week, `model.base_later_values` :1464). Never the closing line. |
| Moneyline, odds | none (the win-probability columns take the training fill) | No book has posted them. |
| Weather | none: rain empty, wind and cold flags 0 | A forecast a week out was tested as noise. |
| Statuses | none in the row; the chance of playing is applied on top by the absence rule as today | The report is this week's. |
| Opponent strength | as known now | Point in time. |
| His own history | as known now: the champion's columns from this week's row, re-set to that week's opponent, line and rest | Point in time. |

**What the live build would run.**
- Full build: for each week from next week to Week 17, `fs_live.live_rows` for that week on the facts already loaded
  (one load, about a minute and 3 GB, shared with this week's rows), with the estimated line written into that week's
  schedule record, then `blend_live.healthy(kind "this")` and the existing merge into the values. Next week's rows are
  made today already; the new work is weeks +2 to 17. Byes stay empty.
- Fast (team-news) build: reads the full build's saved copy, as it does for next week today. Future rows carry no
  statuses, so nothing in them changes with team news.
- The champion member needs the Base on that week's game: a `matrix.live` pass per week (the pass
  `model.base_later_values` already knows how to run and keep). This is the larger cost.
- Consumers do not change: `Ctx.ros_live`, `week_value.card_weeks`, Future lineups, waivers and trades read the
  same weekly dict; `later_weeks.weekly` would be bypassed for a position whose switch is on. The switch is per
  position; a position that fails stays on today's rule.

**Cost, first estimate (measured offline on this machine, not on the Actions runner).**

| Step | Measured | Per full build at Week 9 (8 future weeks) |
|---|---|---|
| Store columns for one future week (`live_rows` without the champion pass) | 6 to 9 s | about 1 min |
| Champion rows for one future week (`matrix.week_rows` through `fs_live.champion_rows`) | 31 s on a cold call (one measurement) | up to 4 min |
| Scoring three positions on one week's rows | under 1 s | seconds |
| Memory | peak 4.4 GB with one season's facts and a week's rows in hand | no new peak expected: weeks are made one at a time |

So a full build grows by roughly 2 to 5 minutes mid-season and more in September (15 future weeks at Week 2). With
19 regular builds a week that is the main risk to the Actions budget (about 1,650 of 2,000 minutes used). The cheap
alternative, if the own-game rows do not earn their cost, is the registered diagnostic `same_model_flat` (this
week's recipe and layers on today's next-week and neutral rows: no new rows, no extra pass).

**Not covered here.** QB, K and DEF (diagnostic `qb_k_def_same`): the inventory shows where they differ; no values
were built for them in this task.

## The frame as built (Task 1)

`scripts/dev/futuremodel/frame.py`, run on the v19 tree `.claude/worktrees/basecheap` (own_model FIELDS_VERSION 19;
main is 20, as registered). Output: `.cache/futuremodel/rows/fut_<season>_<w0>.json.gz` (78 files, 955 MB: week
+2..+5 rows on the estimated and the closing line) and `.cache/futuremodel/fm_<POS>_<season>.json` (18 files: every
variant's [median, mean] per player-origin). Nothing was compared with actual points.

### Feasibility checks

| Check | Result |
|---|---|
| (i) Today's RB family can be fitted in every season | **Pass.** `train_blend.picks("RB", 2026)` = L3, A4, H5, M1, all in `train_blend.FITTERS`; fitted at all 78 RB origins. The stored families of 2021-24 cannot be (L5, A3, H3 have no fitter); 2025's (L3, A4, H1, M1) can. |
| (ii) WR and TE: is this week's rank-free recipe the "later" recipe? | **Yes** (`train_blend.recipes` :920: WR both E4, TE both E6). In the values, `recipe_only` equals the control on all 12,424 WR and 6,938 TE next-week numbers and all 13,586 / 7,578 neutral numbers (0 differ by more than 1e-9), so it must score exactly 0 there. RB differs (E3 against E6). |
| (iii) Cost of a future row | **Pass, no short cut by re-gaming.** Every week +2..+5 row was built by `fs_live.live_rows` itself. One week's store columns: 6 s players + 3 s teams; the whole step (both line versions, three positions, written) a median 19 s with four processes on 4 CPUs. All 78 origins: 73 minutes of wall time in two processes. |

### Checks that passed

- **The control reproduces.** Today's next-week and neutral numbers re-made here equal the existing frame's
  (`.cache/blend_recheck/vals_*.json` in the v19 tree) on every one of the 29,160 shared player-origins: largest
  difference 0.0, on the median and the mean. This holds at RB with today's family in place of the old
  substitution: the "later" recipe never reads the family. The old numbers are copied into each entry (`old`).
- **The two short cuts in the row build change nothing** (checked once a season, week 8, +2): against the plain
  `live_rows` call with the champion's own rows, 0 of 1,664 to 1,740 store columns differ at any position in any of
  the six seasons; computing the player table once for both line versions, 0 differ. (First try: one column, the
  player's age, differed because the id rows lacked the kickoff time; fixed before the walk.)
- **The line units are right.** Rebuilt from the schedule's closing line at +1, the champion's implied, spread,
  total and log-implied match its own next-week rows exactly (largest difference 0.0, 78 origins); short rest
  matches the store's on every row.
- **The estimate never fell back to its default** (0 and 44): 0 of 8,162 team-weeks.

### Rows

Player-origins: RB 7,996, WR 13,586, TE 7,578 (origin weeks 3..15, six seasons).

| Has a primary number at | RB | WR | TE |
|---|---|---|---|
| +1 | 7,299 | 12,424 | 6,938 |
| +2 | 7,078 | 12,055 | 6,714 |
| +3 | 6,397 | 10,924 | 6,085 |
| +4 | 5,830 | 9,942 | 5,534 |
| +5 | 5,267 | 8,966 | 4,985 |
| lacking one, +1..+5 summed | 8,109 | 13,619 | 7,634 |

A player-origin lacks a number for a week when that week is past Week 17, is his bye, he has no row in the store
that week, or (2026) the week is not in the store yet (Weeks 16 and 17: 2026 has 975 / 1,733 / 978 numbers at +2
against about 1,230 / 2,050 / 1,130 in other seasons). At +1 the primary exists exactly where today's next-week
number does. How many graded rows are lost is Task 2's count. The closing-line diagnostic has a number on exactly
the same rows. `rb_nested_family`: 2025 only (1,232 / 1,235 / 1,124 / 1,030 / 916); 2026's stored family is
today's, so the primary is its own nested run there; 2021-24 cannot be fitted. own_model's own numbers (for the
control's 0.30 share): 6,146 RB, 10,165 WR, 4,904 TE player-origins, those the earlier caches hold.

### What a future row can and cannot feed this week's layers

| Layer | On a future row |
|---|---|
| Recipe | Always the rank-free one: RB E3+s, WR E4+s, TE E6+s (every origin, every horizon). |
| Base share / line lean | RB and WR: on every row (0.30 to 0.40). TE: 48% of +1 rows, 41% of +2..+5 rows have a lean above 0. |
| High-line lift | Fires on 25% of RB rows at +1 and 22% at +2..+5; TE 24% and 20%. |
| QB-change lean | Its three inputs are never empty. The QB's quality change and "new starter" are week w0's values carried forward; "last passer ruled out" is computed for the future week. |
| Triggered recency | Fires on 16% of RB, 15% of WR and 13% of TE rows at +1; 15%, 13%, 11% at +2..+5. The "key teammate out" triggers cannot fire: their five inputs need a status report and are empty on every future row. The returner inputs are empty on about 60% of RB and WR rows and 45% of TE rows; the new-team ramp is empty at RB and TE (the store keeps it for WR only). |
| Other inputs | 43 or 44 of the export's columns are empty on a future row (the report, practice and news columns), as on next week's rows today. The two win-probability columns are empty on estimated-line rows (no moneyline). |

### Departures from the registration, said plainly

1. **Player rows for a future week** come from the store's own rows of that week, not from a champion pass on the
   full cache, and the champion's group is not computed (all 86 of its columns are then set from week w0's row).
   Shown above to give the same store columns. It also means no champion value from after w0 can enter a row.
2. **+1 rows, three kept columns.** The existing frame's next-week rows carry "new starter" (WR, TE) from a champion
   row made after week w0's game. For the primary these take the store's week-w0 value instead (the QB-change lean
   reads it). The control does not read them and is untouched.
3. **Weather at +1** is the existing frame's (the champion's wind and cold flags for that game), shared by control
   and primary; at +2 on wind and cold are 0 and rain is empty.
4. **Opponent strength for a team idle at w0** uses its value one or two weeks earlier (9% of rows), else 1.0.
5. **Only the target week's schedule record is added** to the facts cut at w0; rest days come from that record.
6. **Not built:** `qb_k_def_same` (reported as not run). `lean_only_held` and `hold_this_week` need no new pass:
   the values hold the old numbers, own_model's own numbers, and his own-row level (`L_this`, with the rank member
   where the row has a rank; `this0`, rank-free with layers).

### Cost seen offline (for the live estimate above)

Fitting plus scoring all variants: RB 47 minutes, WR 36, TE 14 of process time for 78 origins each (the fit
dominates; the live build does not fit). Row build: peak 5.0 GB with one season's facts loaded.
