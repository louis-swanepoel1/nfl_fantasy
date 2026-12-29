# The small decision bars: derivation job 8 (29 Dec 2026)

Nothing live changes. The one value that derived differently and passed, `waivers.NEIGHBOURS` 36, is wired behind
`scripts/derived_bars.py`, switched off (`ON = False`, the owner's word only); test `tests/test_derived_bars.py`
(in the deploy gate's offline list). Registration: `reports/registry/derive_small_bars_20261229.jsonl` (commit
e2d517c8, before any score). Method: `reports/derivation_protocol.md`. No arm refits trees or boosted models: model
seed count 0 (sim_budget: 3 simulation seeds). Scripts: `scripts/dev/smallbars/`. Verdicts:
`reports/runs/derive-small-bars/r1-verdicts.json`.

## 0. Summary

Gains are points a team-season over this league's 48 team-seasons (2023-26), seasons counted equally, today's value
the control at exactly 0. Pick-right on close pairs does not apply to any value here: none ranks two candidates (pair
count 0 for both arms).

| Value | Today | Derived | Evidence | Verdict |
|---|---|---|---|---|
| `waivers.NEIGHBOURS` | 12 | 36 (nested pick; pooled optimum "all", bootstrap 95% 36 to all; plateau centre "all") | +2.31 +/- 0.47 (z 4.91); seasons 2023 +0.23 (z 0.48), 2024 +6.18 (z 5.51), 2025 +2.34 (z 2.20), 2026 +0.49 (z 0.51); targeted 316 claims z 4.05; expected realised 0.69 x 2.31 = 1.59; protocol.verdict adopt, 2-SE path, no season below z -2 | derived, wired off |
| `stakes.MIN_HELP` | 0.005 | primary: "never" (nested 0.3, optimum 0.2); live drop rule: 0.03 | primary +1.48 (z 3.96) on a frozen-roster drop cost, would switch every stream off; live drop rule "never" -1.16 (z -2.57), 0.03 +0.18 (z 2.24) on 20 moves in 17 team-seasons | owner card (keep 0.005; log mid-week boards) |
| the 3-point swing (`stakes.decided`) | 3.0 | p90 of the best move's gain 5.9 | 0 of 622 team-weeks decided before the week at any swing 1-8 | the data can't derive it: log mid-week boards |
| `stakes.LATER_MIN`, `LATER_ROS_MIN` | 0.5, 0.05 | nested 1.0 (optimum 0.25, plateau centre 1.0) | 1.0 vs 0.5 +1.19 +/- 1.18 (z 1.01); 3 decisions in 3 team-seasons change; primary as written not computable as a policy | the data can't derive it: log plan steps |
| `waivers.STREAM_CHAIN` | 3 | 1-2 (diagnostic) | 1st claim +2.62 (z 7.7), 2nd +0.02 (z 0.27), 3rd -0.28 (z -8.2) | owner card |
| `waivers.CONTEST_FALLBACK` | 0.25 | none | no cost side: second choice gains K +1.85 (z 2.88), DEF +0.82 (z 1.90) at any rate | owner card |
| `bid_value.MIN_START_GAIN`, `SOON_P`, `SOON_GAIN` | 0.3, 0.5, 1.0 | as today | measured in R2 (`reports/redo_r2_bars_rungs.md`) | stands as the derived value |
| `stakes.HOT_ADDS`, the 0.6 branch | 100,000, 0.6 | none | no idea registered; needs dated adds | the data can't derive it: log league adds per run |
| `trades.SELL_KEEP_MAX`, `trade_tools.PLAYOFF_NOTE`, `KEEPER_NOTE`, row-30 fairness bars | 0.5, 3.0, 3.0, chosen | none | 31 league trades in 33 team-seasons, but the bars act on our offers and none is logged (0 team-seasons) | the data can't derive it: log offers |
| `trades.MIN_CAL_TRADES` | 10 | not placed (optimum 20, nested 20/6/6/20) | optimum +0.0029 imbalance (z 1.37, 9 trades); nested -0.001 (z -0.63); bootstrap 3 to never | the data can't derive it (30 trades); today's 10 stays the control |
| `spikes.RATE` as a gate | table | 5 of 6 cells pass 2 SE | snap TE fails (+0.032 +/- 0.019, z 1.66); table rates 0.02-0.12 above realised | proposal to the chief of staff (re-measure RATE, TE snap sign behind a switch) |
| `spikes.DOUBT_RATE` | 0.17 / 0.14 | not above base 0.18 | z -0.51, -1.09; already unscored | stands (adds nothing) |
| `spikes` 3 x `TREND_MIN`, trend bonus 0.05 | 3,000, 0.05 | none | 12 team-seasons of dated trending adds | the data can't derive it: log trending snapshots a season |
| `spikes` mate_out / new_qb rates | table | none | not in the row pack | not done |
| `waivers.IMPORTANCE_ROWS`, `QUICK_SIMS`, `QUICK_ROWS` | 20, 50, 60 | none: no budget flips a decision | 36 team-weeks, 0 flips at every arm, seed noise 0; cheapest arm a grid corner | not derived (nothing moves; below-grid not done) |
| `waivers.STASH_MIN_PLAYOFF`, `RISING`, `block_value.MIN_NET` | 0.3, 1.15, 0.5 | none | needs free agents' weekly status and a walk-forward returns curve | not done |
| `model.AUTO_SUB_SEARCH`, `bid_value.PTS_PER_START` | 20,000, 6.0 | none | no idea registered (a compute budget; a unit measured as FAAB_POINT) | not done |

### Proof that nothing live changed (switch off)

- The one reader edited is `waivers.BidModel.comparables` (`[:derived_bars.get("waivers.NEIGHBOURS", NEIGHBOURS)]`).
  On 200 random claim pools (187 of them cut at 12), `comparables` and `suggest` (likely bid, range, p90) are
  byte-identical before and after the edit.
- 427 offline tests of the waiver, bid, stakes and add-bar modules (numpy hidden) give identical per-test outcomes
  before and after. A saved-state board build was not run: the snapshot copy needs about 23 GB of scratch disk and
  the machine had 16 GB free.

### Switch-on list for the owner

- `waivers.NEIGHBOURS` 12 -> 36 (`scripts/derived_bars.py`, `ON = True`): bids read the 36 nearest past league
  claims, not 12. +2.31 points a team-season (z 4.91), expected realised 1.59; no season clearly worse, so no
  season-guard entry. Moves the likely winning bid, its range and p90, so suggested bids; no Blend input.

### Proposed logging jobs

1. Mid-week boards: each build's `matchup.win_prob`, `beat_median_prob`, `plan.steps`, `plan.not_needed` once games
   are under way (MIN_HELP, the 3-point swing).
2. Every board's plan steps with `gain_ros` and weekly gains, each build (LATER_MIN, LATER_ROS_MIN).
3. League adds per waiver run and dated trending snapshots for a full season, with the adds' later points
   (HOT_ADDS, the 0.6 branch, the spikes trend gates).
4. Trade offers: every offer shown as fair and every league trade with our value on both sides, plus each build's
   calibration (`reports/redo_r6_sweep.md` section 9, Trades row) (SELL_KEEP_MAX, PLAYOFF_NOTE, KEEPER_NOTE, row-30
   bars, MIN_CAL_TRADES).

### Not done

- `stash_shape` (STASH_MIN_PLAYOFF, RISING, MIN_NET), spikes mate_out / new_qb, sim_budget below the grid corner
  (IR 5, QS 5, QR 15), AUTO_SUB_SEARCH and PTS_PER_START: budget.
- Out of this job's file scope, for the chief of staff: `go_for_it.MIN_LEFT` / `WORKLOAD_SNAP`, `blend_model`
  `TRIG_*`.

### PM review (29 Dec 2026)

- **Inputs, named and hashed.** `scripts/dev/smallbars/inputs.py manifest` writes
  `reports/runs/derive-small-bars/inputs_manifest.json`: sha256 of all 73 files the registered scorers read (Stage 6's
  three frames, 67 league matchup files of 2023-26, R2's wide seats, Stage 5's K/DEF rows, job 5's spikes row pack),
  each input with its rebuild command. `inputs.py fetch` rebuilds the matchups from the Sleeper API (config league id
  and its `previous_league_id` chain); a pad built from that fetch passes `inputs.py check` (the 2023-25 files are
  byte-identical; the 2026 files equal as parsed JSON, since the shared cache re-serialises them). The Stage 6 frames
  (7.2 MB) are not committed: `scripts/dev/stage6/cuts.py frame` rebuilds them from the blend-train matrices, which
  this container no longer holds, so they are checkable against the manifest only where those matrices are present.
- **Primaries recorded as adopt but not used** now carry a registry disposition line each
  (`<variant>:disposition`, kind `disposition`, appended after the results; `Registry.entry()` still returns each
  result unchanged): `prune_week / min_help_nested` (the drop-cost reason above, judged post hoc from diagnostics
  registered after the primary's score), `later_value / later_min_nested` (not computable as a policy) and
  `later_value_v2 / later_min_plan_step` (3 decisions in 3 team-seasons, under 30).
- **pr_ready's docs line** fails against origin/main only because main moved ahead (13 build-status lines in
  `.claude/rules/page.md`, merged to main after this branch's base 55a97130); against the merge-base it reports 0
  missing, and the branch touches no docs file. It clears at integration.

## 1. Audit: every module-level threshold in the decision files

Classes: DERIVED / MEASURED / OWNER (skipped, source named), DISPLAY (owner, 27 Dec 2026: "Display gates: Keep as
shown (Recommended)"), BUDGET (compute budget), STRUCT (a league fact, a label or a mechanical setting, not a bar),
CHOSEN (a chosen decision bar: in scope). Source of the class: `reports/constants_status.md` (row number in brackets)
unless said. Line numbers as on this branch.

| Constant | File:line | Today | Class | Covered by / why skipped |
|---|---|---|---|---|
| `MIN_HELP` | stakes.py:351 | 0.005 | CHOSEN [18] | idea `prune_week` (primary) |
| the 3-point swing | stakes.py:369 (`decided`) | 3.0 | CHOSEN [18] | idea `prune_week` (diagnostic `decided_swing`) |
| `LATER_MIN`, `LATER_ROS_MIN` | stakes.py:393-394 | 0.5, 0.05 | CHOSEN [7, 18] | idea `later_value` |
| `HOT_ADDS` | stakes.py:43, bid_value.py:76 | 100,000 | CHOSEN [18] | **uncovered**: needs dated trending adds (ledger, 2026 only: about 2 weeks); not derivable before a season of runs (2027) |
| the 0.6 branch (claim risk) | stakes.py | 0.6 | CHOSEN [18] | **uncovered**: same logging as `HOT_ADDS` (league adds per run) |
| `GOALS` | stakes.py:103 | 1 / 1 / 0.5 | OWNER | `config.json` goals (the owner's weights) |
| `Z90`, `MEDIAN_SD_FACTOR` | stakes.py:42, 80 | 1.2816, √(1+π/22) | STRUCT | mathematics |
| `MIN_GAIN`, `MIN_GAIN_ALT`, `LIST_BAR` | waivers.py:30, 36, 51 | 0.5, 1.0, 1.0 | OWNER | 23 Dec: "List 1.0+, claim from 0.5 (Recommended)" |
| `STREAM_GAIN`, `FA_EDGE` | waivers.py:84, 1957 | 1.5 → 1.875, landing rule | DERIVED-ON | R2; owner 23 Dec "Switch all six on (Recommended)" |
| `PIVOT_GAIN` | waivers.py:85 | 0.75 | MEASURED [5] | `reports/redo_r2_bars_rungs.md` (K 0.75 same; DEF 0.375 fails) |
| `PIVOT_SHARE_CAP` | waivers.py:1960 | 0.4 | OWNER [5] | "Own rule, may lose" |
| `NEIGHBOURS` | waivers.py:86 | 12 | CHOSEN [23] | idea `claim_shape` (primary) |
| `STREAM_CHAIN` | waivers.py:1956 | 3 | CHOSEN [23] | idea `claim_shape` (diagnostic) |
| `CONTEST_FALLBACK` | waivers.py:1969 | 0.25 | CHOSEN [R6] | idea `claim_shape` (diagnostic) |
| `STASH_MIN_PLAYOFF`, `RISING` | waivers.py:87, 1055 | 0.3, 1.15 | CHOSEN [23] | idea `stash_shape` (task 2) |
| `IMPORTANCE_ROWS`, `QUICK_SIMS`, `QUICK_ROWS` | waivers.py:1057-1059 | 20, 50, 60 | BUDGET | idea `sim_budget` (task 2) |
| `TARGET_ROWS`, `SECOND_LOOK`, `STASH_MAX`, `FLOOR_LOG_TOP` | waivers.py:1056, 1060, 2464, 1518 | 10, 12, 3, 5 | DISPLAY | list lengths (owner, 27 Dec) |
| `KEEPERS`, `STASH_POS`, `PRICED_KEYS`, `DEFAULT_STATUS_CURVES` | waivers.py:1061, 2465, 805, 636 | 2, ... | STRUCT | league rule / fitted fallback table |
| `REPL_RANK` | waivers.py:1062 | 4 | DERIVED | R6 (brief: not this job) |
| `CONTEST_RATE`, `PLAYOFF_CONTEST_RATE`, `CONTEST_WIN`, `CONTEST_PAID` | waivers.py:1964-1968 | tables | MEASURED | counts in the code comments (`reports/research_rival_demand.md`) |
| `FAAB_POINT` | waivers.py:1984 | 0.39 | MEASURED [1b] | `reports/stage10_bid_ladder.md` |
| `QB_BEAT_MARGIN` | waivers.py:2403 | 2.0 | OWNER | 12 Dec 2026 |
| `STASH_GAIN_1`, `STASH_GAIN_2` | waivers.py:2462-2463 | 3.0, 6.0 | OWNER | 23 Dec: "Build with 3.0 / 6.0 (Recommended)" |
| `MIN_START_GAIN`, `SOON_P`, `SOON_GAIN` | bid_value.py:71-73 | 0.3, 0.5, 1.0 | MEASURED [10] | R2 (`reports/redo_r2_bars_rungs.md`; `SOON_*` thin: 2-6 bids change): idea `bid_class` recorded skipped |
| `FUTURE_CAP`, `FUTURE_DISCOUNT` | bid_value.py:74-75 | 0.25, 0.5 | NEEDS-LOGGING [10] | keeper claims start in 2027 (15 kept claims) |
| `LADDER_Q`, `NEED_Q`, `NO_RUSH`, `GO_BID_Q` | bid_value.py:79-104 | rungs | DERIVED-ON | Stage 10, R2; owner 23 Dec |
| `N_SIMS`, `SEED` | bid_value.py:66-67 | 300, 11 | BUDGET [21] | Job 7 (`N_SIMS`); a seed is not a bar |
| `PTS_PER_START` | bid_value.py:70 | 6.0 | CHOSEN (scale) | **uncovered**: the $-per-point scale of a bid; `FAAB_POINT` 0.39 (measured, Stage 10: 0.42 bought) is the same quantity measured, so it is a unit, not a bar. Reported to the chief of staff, no idea registered |
| `DRIFT`, `HAZARD` | bid_value.py:50, 60 | tables | MEASURED | fitted tables (`scripts/delivery.py`, `bid_value_eval.py`) |
| `PLAYOFF_WEEKS`, `LAST_WEEK`, `CLASSES`, `LABELS` | bid_value.py, trades.py, model.py | ... | STRUCT | league facts, labels |
| `TOL_MIN`, `TOL_PCT`, `CHART_MIN`, `CHART_PCT`, `EVEN_MIN`, `EVEN_PCT`, `SIZE_PENALTY`, `PICK_FAIR` | trades.py:67-77, 1534 | 3, 0.05, 5, 0.25, 3, 0.15, 0.5, 0.95 | CHOSEN [30] | idea `trade_bars` (count gate; task 2) |
| `MIN_CAL_TRADES`, `DEFAULT_DELTA` | trades.py:803, 909 | 10, 0.25 | CHOSEN [30] | idea `trade_bars` (from counts; task 2) |
| `SELL_KEEP_MAX` | trades.py:1333 | 0.5 | CHOSEN [30] | idea `trade_bars` (task 2) |
| `SELL_ODDS`, `SELL_WEIGHT`, `SELL_LAST` | trades.py:1323-1330 | 0.10, tables | OWNER / MEASURED | 23 Dec: "Yes, under 10% (Recommended)"; the weights are the research's break-even table |
| `MAX_PLAYERS`, `BALANCE_TOP`, `SIM_N`, `FAAB_STEP`, `MAX_SIDE`, `BOOST`, `MARKET_PICKS` | trades.py:75-81, 1604 | 5, 30, 3000, 5, 3, 10, 2 | BUDGET | search and simulation sizes (`BOOST` is a finite-difference step) |
| `SELL_N`, `SELL_TARGETS` | trades.py:1331-1332 | 3, 8 | DISPLAY | list lengths |
| `ACCEPT_MIN`, `COUNTER_MIN`, `COUNTER_PCT`, `FAAB_MAX_ASK` | trade_tools.py:39-42 | 1.0, 8.0, 0.25, 100 | CHOSEN [30] | idea `trade_bars` (count gate; task 2) |
| `PLAYOFF_NOTE`, `KEEPER_NOTE` | trade_tools.py:49-50 | 3.0, 3.0 | DISPLAY (a tag on a row) | idea `trade_bars` says so (owner, 27 Dec) |
| `RIDE_ALONG`, `EVAL_CAP`, `BAL_TOP`, `TOP_SEARCH`, `TIME_BUDGET` | trade_tools.py:43-51 | 4, 36, 2, 3, 25 s | BUDGET | search sizes |
| `SUGGEST_N`, `PER_TEAM` | trade_tools.py:47-48 | 3, 2 | OWNER / DISPLAY | owner, Nov 2026: "only 3, concise" |
| `CLOSE` | suggestions.py:58 | 0.9 | MEASURED [7] | R2: 0.905 |
| `MAX_ITEMS`, `MAX_WORDS`, `TABS`, `SUFFIX` | suggestions.py:55-60 | 3, 12 | DISPLAY | page rules |
| `KDEF_KEEP`, `SWAP_CLOSE` | model.py:2783-2784 | 0.5 → 0, 0.85 → 0.9 | DERIVED-ON | R2; owner 23 Dec |
| `SWAP_MAX_COST` (`SWAP_COST_DERIVED` 2.0) | model.py:2846, 2853 | 1.0 | OWNER | 22 Dec: "Keep 1 point (Recommended)" |
| `SLOT_SWITCH_MIN` | model.py:3529 | 0.5 | OWNER | 22 Dec: "Keep 0.5 (Recommended)" |
| `SLOT_SAID_MIN`, `SAY_MAX`, `TEAMMATES_OUT_SHOWN`, `RESHAPE_LOG_ROWS` | model.py:3591, 3091, 2676, 3611 | 0.05, 140, 3, 8 | DISPLAY | owner, 27 Dec |
| `AUTO_SUB_SEARCH` | model.py:3283 | 20,000 nodes | BUDGET | **uncovered**: a search cut-off (the first leaf is the greedy plan); no registered idea. Derivable as `sim_budget` is (plan flips against an uncut search); proposed for task 2 or a follow-up |
| the model's other constants (`HEALTHY_*`, `SHARE_*`, `MATCHUP_CAP`, `NOISE_WEIGHT`, `QB_WEEK_CLIP`, ...) | model.py:31-430, 1141 | ... | out of this audit | model inputs (jobs 1-7), not lineup / close-call / auto-sub / late-swap bars |
| `SNAP_STEP`, `SHARE_STEP`, `MATE_SHARE`, `KEY_SHARE`, `TREND_MIN` | spikes.py:47-50, 76 | ... | DERIVED / skipped [25] | job 5 (`reports/research_key_role.md`) |
| the 3 × `TREND_MIN` row gate, the 0.05 trend bonus, `RATE`, `DOUBT_RATE`, `DOUBT_BASE` | spikes.py:52-65, 185, 247 | ... | CHOSEN / MEASURED tables | idea `spikes_gates` (task 2) |
| `MAX_ROWS`, `KEY_PER_MATE`, `MAX_KEY_ROWS` | spikes.py:69, 77-78 | 6, 3, 12 | DISPLAY | list lengths |

Out of this job's file scope, for the chief of staff: `go_for_it.MIN_LEFT` 3 / `WORKLOAD_SNAP` [29], `blend_model`
`TRIG_*` [17], `block_value.MIN_NET` 0.5 [32] (a diagnostic of `stash_shape`), `with_without.MIN_GAP` (display).

Uncovered CHOSEN bars: `HOT_ADDS` and the 0.6 branch (not derivable: need a season of dated trending adds and
league adds per run, which the ledger has logged since December 2026), `PTS_PER_START` (a unit, measured as
`FAAB_POINT`), `AUTO_SUB_SEARCH` (a compute budget with no idea registered).

## 2. The replay inputs

`scripts/dev/smallbars/pad.sh` builds the pad; `scripts/dev/smallbars/stakes_claims.py world` checks it: **48
team-seasons** (2023-26, 12 teams), 744 team-weeks, 716 with a matchup, Stage 6's served frames, R2's wide seats
rebuilt over all four seasons (1,374 seats, 1,463 claim rows), Stage 5's K/DEF rows (6,153).

- **The shared `.cache` holds only the 2026 league's matchups.** The 2023-25 files are in the keeper-bars scratch
  (`keeperbars/lg`); the pad links both into one cache directory. Without them the add-bar world loads 12
  team-seasons, not 48, and says nothing. For the chief of staff: the earlier seasons' matchups belong in the
  shared cache.
- A team-week's projected total = its skill lineup's projection (Stage 6) + the team's own non-skill points so far
  that season, shrunk to the earlier seasons' mean (3 weeks of prior; a replay device). Margin SD 35.2 to 40.0 points
  and team SD 26.5 to 27.6, each fitted on the seasons before (2023 on the other three, leave one season out).
- Pick-right on close pairs does not apply in this task: every value scored here keeps or skips one move, or sizes
  one bid; none changes which of two candidates ranks first. Pair count 0 for both arms in every idea.
- Seed count 0 everywhere (nothing is refitted; the replay is deterministic).

## 3. `prune_week`: `stakes.MIN_HELP` 0.005 and the 3-point swing

**Verdict: owner card; not wired. The registered test says "make no this-week-only move at all" (+1.48 win
points a team-season, z 3.96), but only because it prices the drop on a frozen roster; under the live drop rule the
same test says the opposite (dropping them all loses 1.16, z −2.57). Today's 0.005 never acts before a week
starts. Recommended: keep 0.005 and log mid-week boards.**

Frame: 357 regular-season team-weeks with at least one this-week-only move (393 moves: 323 DEF streams, 22 K
streams at the live 1.875 bar, 48 skill adds with under 0.5 later points), all 48 team-seasons. Outcome: win
points (matchup + median game) from the scored gain, less the move's cost in points × that season's earlier-weeks
win points a point (mean 0.0228). Control 0.005 scores exactly 0.

| | Primary as registered (drop's later points, frozen roster) | Diagnostic: drop over the 4th-best free agent | Diagnostic: bid only |
|---|---|---|---|
| Nested picks 2023 / 24 / 25 / 26 | 0.2 / 0.2 / 0.2 / 0.3 | 0.03 / 0.015 / 0.03 / 0.03 | 0.03 / 0.15 / 0.03 / 0.03 |
| Nested walk-forward, win points a team-season | +1.483 (z 4.05) | +0.124 (z 1.70) | −0.188 (z −1.52) |
| Pooled optimum (bootstrap 95%) | 0.2 (0.1 to 0.2) | 0.03 (0.03 to 0.05) | 0.03 (0.03 to 0.05) |
| Plateau centre (range) | 0.2 (0.1 to "never": open at the top) | 0.03 | 0.03 (0.03 to 0.05) |
| Proposed value against 0.005, pooled | 0.3: +1.483 ± 0.375, z 3.96 | 0.03: +0.181 ± 0.081, z 2.24 | 0.03: +0.078 ± 0.033, z 2.38 |
| 2023 / 2024 / 2025 / 2026 (z) | +1.77 (2.03) / +1.58 (2.15) / +1.69 (2.07) / +0.88 (1.68) | +0.21 (0.82) / +0.23 (1.83) / +0.12 (1.32) / +0.17 (1.26) | +0.10 (1.07) / +0.13 (1.40) / +0.03 (2.30) / +0.06 (2.69) |
| Targeted rows | 357 team-weeks, 48 team-seasons, z 4.05 | 20 team-weeks, 17 team-seasons, z 2.53 | 20 team-weeks, 17 team-seasons, z 2.70 |
| "Never" (no this-week-only move) against 0.005 | +1.483 (z 4.05) | −1.163 (z −2.57) | −0.543 (z −2.85) |
| `protocol.verdict` | adopt, 2-SE path; no season below z −2; no guard; expected realised 0.69 × 1.48 = 1.02 | not adopted (a diagnostic can't adopt); would be a small win | not adopted (diagnostic) |
| Mean cost of a move, points (K / DEF / skill) | 10.5 / 12.6 / 9.0 | −0.2 / −3.8 / 9.0 | 0.4 / 0.8 / 4.6 |

Curve of the primary (win points a team-season against 0.005; moves kept of 393): 0 to 0.01: 0 (393 kept, the same
decisions as today's); 0.015: +0.015 (389); 0.02: +0.013 (386); 0.03: +0.181 (373); 0.05: +0.299 (320); 0.075: +0.865
(201); 0.1: +1.303 (107); 0.15: +1.439 (23); 0.2, 0.3, never: +1.483 (0 kept). The grid was extended to the end of
the range; the plateau is open at the top because nothing is left to prune.

Why the primary is not put forward, although `protocol.verdict` adopts it:
- **Its answer is the end of the range: no stream, ever.** That would undo, once switched on, a switched-on owner
  decision (23 Dec 2026: "Switch all six on (Recommended)", `STREAM_GAIN` 1.875), which R2 derived with the bid as the
  stream's cost. (PM review: that decision binds the live values, and an entry behind an off switch would not breach
  it; the reason the value is not wired is the next point.)
- **The gain is the cost convention, not the bar.** A move costs about 12 points in the primary because the dropped
  bench player's later lineup points are counted on a roster that is never refilled. The live rule floors a drop at
  the 4th-best free agent (`waivers.DropCost`); on that rule the cheapest drop is worth less than his replacement
  (DEF moves: −3.8 points) and dropping every stream loses. The two diagnostics were registered after the primary's
  score and before their own (`min_help_repl_drop`, `min_help_bid_only`); neither can adopt.
- **Before a week starts, today's bar decides nothing.** The smallest slope of 622 team-weeks is 0.0101 win points a
  point (10th percentile 0.0197, median 0.0233), so 0.005 prunes only gains under 0.49 points, which the claim bar
  (0.5) already removes: 0 to 0.01 make the same 393 decisions. The bar acts only once games are under way
  (owner, 28 Nov: "I'm 100% likely to win: why claim the Patriots?"), a state this replay does not hold.
- The interior reading both diagnostics agree on, **0.03**, rests on 20 pruned moves in 17 team-seasons: under 30,
  so the data can't derive it yet.

Calibration (scored flips per projected help): 40.0 flips scored against 32.5 projected over the 393 moves (ratio
1.23; 0.83 ± 0.20 scored against 0.68 projected a team-season): the slope is not overstated. By decile of projected
help the scored flips are noisy (0.08, 0.13, 0.08, 0.15, 0.08, 0.10, 0.03, −0.03, 0.28, 0.13 against 0.03 to 0.16
projected); projected gain 3.69 points a move, scored 3.60.

**The 3-point swing (`stakes.decided`), diagnostic: the data can't derive it.** At today's 0.005 no team-week of 622
is "decided" before it starts at any swing from 1 to 8 points (a 3-point swing moves the result by at least 0.03);
at the primary's value every week is, and 14.3% of them had a best move that flipped the matchup or the median
(the base rate). The registered reading, the 90th percentile of the best available move's projected gain: 5.9
points pooled (walk-forward 6.0, 5.3, 5.3, 5.9; median 3.0, 99th percentile 8.5), so 3 points is the typical best
move, not a large one. Logging that would derive both: each build's `matchup.win_prob`, `beat_median_prob`,
`plan.steps` and `plan.not_needed` once games are under way (the ledger's full board holds them; a season of
mid-week builds, with the week's final result).

## 4. `later_value`: `stakes.LATER_MIN` 0.5, `LATER_ROS_MIN` 0.05

**Verdict: the data can't derive it. Three decisions in three team-seasons change between 0.5 and the walk-forward
pick 1.0; any bar from 0.25 to 6 scores within 1 SE. What the data does say: a later-value move is worth keeping
(never keeping one loses 26.9 points a team-season, z −2.56).**

- **The primary as registered was scored and is not used** (`later_value / later_min_nested`): it counts every
  candidate row of a team-week as its own move (22,104 moves over 48 team-seasons; a team makes one RB/WR/TE step a
  week), so its sum (+3,284 points a team-season for "12", z 2.56) is no policy's result. Recorded "not computable as
  a policy". Per row it shows rows under 6 projected later points lose 5 to 15 points net of the add-bar world's bid.
- **`later_value_v2 / later_min_plan_step`** (registered before its score, after the row table above was seen): the
  plan's one step, the add-bar world's top row, in the frame when this week does not keep it. 547 team-weeks, 149
  such steps in 47 team-seasons; only 16 have under 2.0 projected later points. Control 0.5 scores exactly 0.

| | `LATER_MIN` (twin `LATER_ROS_MIN` at a tenth) |
|---|---|
| Today | 0.5 (0.05) |
| Nested picks 2023 / 24 / 25 / 26 | 1.5 / 1.5 / 0.5 / 1.0; walk-forward −0.49 ± 0.54 points a team-season (z −0.90) |
| Pooled optimum (bootstrap 95%) | 0.25 (0.25 to 6.0) |
| Plateau centre (range) | 1.0 (0.25 to 6.0) |
| Proposed 1.0 against 0.5, pooled | +1.19 ± 1.18 points a team-season, z 1.01 |
| 2023 / 2024 / 2025 / 2026 | +0.03 (z 1.0) / 0 / +4.71 (z 1.0) / 0 |
| Targeted rows | 3 steps in 3 team-seasons, z 1.01 |
| `protocol.verdict` as scored | adopt, sound path (expected realised 0.16 × 1.19 = 0.19 points); **not used: under 30 team-seasons with a changed decision** |
| With a $1 bid (diagnostic `later_min_plan_step_bid1`) | pick 0.75, +0.008 (z 1.0), 2 steps change; never: −24.5 (z −2.36) |

Curve (points a team-season against 0.5; steps kept of 149): 0: +0.74 (149); 0.25: +1.25 (147); 0.75: +0.01 (143);
1.0: +1.19 (142); 1.5: +0.70 (137); 2: +0.10 (133); 3: −1.81 (125); 4: −2.30 (120); 6: +0.35 (112); 8: −3.02 (98);
12: −14.3 (50); 16: −20.2 (33); 24: −21.0 (27); never: −26.9 (2). Logging that would derive it: every board's plan
steps with `gain_ros`, the weekly gains and `this_week_only` each build (all 12 boards), a season of them, or the
same replay on leagues beyond this one.

## 5. `claim_shape`: `waivers.NEIGHBOURS` 12, `STREAM_CHAIN` 3, `CONTEST_FALLBACK` 0.25

**`NEIGHBOURS`, verdict: adopt, wired off: 36. Reading a bid from more past claims wins the same seats for less:
+2.31 points a team-season (about $6 of FAAB), z 4.91, ahead in each of four seasons; the bid's error falls from
$8.50 to $8.33.**

Frame: this league's 1,048 won waiver claims 2023-26 in date order (48 team-seasons), each bid read from the
earlier claims exactly as `BidModel.comparables` does (closeness × season share; value = Stage 6's projection of
that week, 0 at K, DEF and QB). The bid is the live starts-now rung ($1 over the 35th percentile of the comparables'
share of FAAB left); it wins when it beats the best losing bid on that player in that run. A seat is valued at what
its winner paid for it; net = 0.39 × (that − our bid) when won. Control 12 scores exactly 0.

| | `NEIGHBOURS` |
|---|---|
| Today | 12 |
| Nested picks 2023 / 24 / 25 / 26 | 36 / 50 / 75 / 36; walk-forward +2.15 ± 0.62 points a team-season (z 3.50) |
| Pooled optimum (bootstrap 95%) | all past claims at the position (36 to all); 12 is outside the interval |
| Plateau centre | all (the end of the range: the pool itself) |
| Proposed 36 against 12, pooled | +2.31 ± 0.47 points a team-season, z 4.91 |
| 2023 / 2024 / 2025 / 2026 | +0.23 (z 0.48) / +6.18 (z 5.51) / +2.34 (z 2.20) / +0.49 (z 0.51) |
| Targeted rows (the bid differs) | 316 claims in 47 team-seasons, z 4.05 |
| `protocol.verdict` | adopt, 2-SE path; no season below z −2; no guard; expected realised 0.69 × 2.31 = 1.59 points a team-season |
| Seats won / FAAB over the least winning bid / error of the likely bid | 12: 840, $2,795, $8.50; 36: 838, $2,481, $8.33; all: 836, $2,410, $8.24 |

Curve (points a team-season against 12): 1: −29.6; 2: −6.4; 3: −13.3; 5: −1.0; 8: −0.5; 16: +1.5 (z 4.2); 24: +1.9;
36: +2.3; 50: +2.5; 75: +2.5; 100: +2.7; all: +2.8 (z 4.4). The curve still rises at the end of the range and the
walk-forward pick grew with the pool (36, 50, 75), so "every past claim, weighted" is the pooled reading; 36 is
the value the seasons before 2026 pick, and the one tested. Limits: the seat's value is the winner's own bid, and
the replay's value is Stage 6's projection, not the live `volume_value`.

**`STREAM_CHAIN`, diagnostic: owner's call; the data reads 1 to 2.** The k-th stacked claim's marginal points
(chance the claims above all lost × chance it lands × its scored gain over the incumbent, less a dollar held back
from the second claim on), 48 team-seasons: 1st +2.62 a claim (z 7.7, 345 claims); 2nd +0.02 (z 0.27, 248); 3rd
−0.28 (z −8.2, 204); 4th to 6th −0.33 to −0.39. The loss from the third on is the held-back dollar (0.39 points):
a third claim is reached about 7% of the time at DEF and gains 2.3 points when it lands. Where the dollar is not
needed elsewhere, a longer chain costs nothing.

**`CONTEST_FALLBACK`, diagnostic: owner's call; points can't set it.** Naming a second choice costs nothing in the
replay, so it gains at every contest rate where the second choice beats the incumbent: K +1.85 points (z 2.88, 108
second choices over the switch bar, 37 team-seasons), DEF +0.82 (z 1.90, 345, 48). At a 25% contest rate that is
0.34 points (K) and 0.18 (DEF) a claim; at 10%, 0.14 and 0.07. With no cost side there is no rate from which it
starts to pay; 0 would name one always.

## 6. `bid_class`: `MIN_START_GAIN` 0.3, `SOON_P` 0.5, `SOON_GAIN` 1.0

**Skipped as registered: measured in R2** (`reports/redo_r2_bars_rungs.md`; `reports/constants_status.md` row 10,
MEASURED-STANDS; `SOON_*` thin, 2 to 6 bids change). Nothing scored; recorded in the registry.

## 7. `trade_bars`: `trades.SELL_KEEP_MAX` 0.5, `MIN_CAL_TRADES` 10, `trade_tools.PLAYOFF_NOTE` 3.0, `KEEPER_NOTE` 3.0

**Verdict: not derivable (every outcome bar); `MIN_CAL_TRADES` scored as registered and not derived (today's 10
stays as the control).** Script `scripts/dev/smallbars/trade_bars.py`; registry `trade_bars / trade_count_gate`.

- **The count first.** Complete league trades 2023-26 (`sleeper_league_*_transactions_*`, type `trade`): 31
  (2023 7, 2024 6, 2025 10, 2026 8); team-seasons that made one: 33 of 48 (6 / 9 / 9 / 9). The 30-team-season gate
  is passed in name only: every bar here acts on **our offers** (which offers show as fair, which are picked, which
  of my players a sell offer may give), and no offer we made is logged, so 0 team-seasons carry the decision.
- **The note bars are not display.** `trade_tools.tags` (lines 427-435) turns `PLAYOFF_NOTE` / `KEEPER_NOTE` into
  the `playoffs` / `keeper` categories, and `trade_tools.suggest` (lines 565-570) takes the best offer of each
  category first, so the bars choose which trades show. Not skipped under the owner's 27 Dec display decision;
  not derivable for the same reason as the rest (no logged offers, no outcome).
- **`MIN_CAL_TRADES`, as registered** (30 valued trades from `reports/trades.json`, time order; the implied rate
  refitted on the trades before each one, scored on that trade's imbalance |ros + d x next| / gross against
  `DEFAULT_DELTA` 0.25). Control (n = 10) scores exactly 0. At no n does the walk-forward implied rate beat the
  default: implied vs default over the 29 trades with history, imbalance worse by 0.015 (z -1.37; 27 with a
  next-season side, z -1.37). Readings: nested picks 20 / 6 / 6 / 20 (2023-26), walk-forward -0.001 (z -0.63);
  pooled optimum 20 (+0.0029 imbalance, z 1.37, 9 trades change); bootstrap 95% 3 to never; plateau 3 to never,
  centre 22. Per season, optimum vs today: 2023 0 (n 7), 2024 +0.003 (z 0.73), 2025 +0.007 (z 1.17), 2026 0 (n 7).
  30 trades cannot place it. No protocol.verdict run (no derived value differs from the control with a stable
  reading). Seeds 0; no pick-right (no value ranks two candidates; pair count 0 for both arms).
- **Logging that would derive them (proposed job):** `reports/redo_r6_sweep.md` section 9, Trades row: every offer
  shown as fair with our value on both sides and its tags, every league trade with our value on both sides, and
  each build's calibration (`usable`, `implied_delta`, the simulation rate it falls back to). A season of it.

## 8. `spikes_gates`: the RATE / DOUBT_RATE tables as gates, the 3 x `TREND_MIN` row gate, the 0.05 trend bonus

**Verdict: 5 of 6 replayable sign cells pass; `snap` at TE fails the registered 2-SE gate; the trending gates need
logging.** Script `scripts/dev/smallbars/spikes_gates.py`; registry `spikes_gates / trend_gate_audit`. Skipped as job
5's (`scripts/derived_keyrole.py`, `reports/research_key_role.md`): `SNAP_STEP`, `SHARE_STEP`, `TREND_MIN`,
`KEY_SHARE`, `MATE_SHARE`. List lengths are display (owner, 27 Dec: "Keep as shown").

Rows: job 5's pack (`.cache/research/keyrole/a_spike_rows.json.gz`, 27,092 RB/WR/TE player-weeks, the signs by
`spikes.triggers`' own formulas at today's cuts). Hit = beat his prior level over his next 4 graded games (the
table's own definition). Lift = the sign's hit rate minus the no-sign base (same position and season, neither sign
fires), seasons 2021-26 equal, SE clustered by team-game. The control (the table against itself) scores exactly 0.
No pick-right (the gate does not rank two candidates of one team-week); seeds 0.

| Sign | Table rate | Realised 2021-26 | Lift over base | z | n | Seasons z (21 22 23 24 25 26) | Gate |
|---|---|---|---|---|---|---|---|
| snap RB | 0.70 | 0.613 | +0.135 +/- 0.016 | 8.18 | 1,062 | +3.5 +3.9 +5.4 +2.1 +6.0 +0.2 | passes |
| snap WR | 0.55 | 0.495 | +0.056 +/- 0.013 | 4.50 | 1,916 | +3.5 +3.1 +3.1 +0.4 +0.3 +1.0 | passes |
| snap TE | 0.59 | 0.472 | +0.032 +/- 0.019 | 1.66 | 790 | +0.7 +0.2 +1.5 +0.7 +2.4 -0.9 | **fails** |
| usage RB | 0.65 | 0.594 | +0.114 +/- 0.015 | 7.70 | 1,339 | +2.2 +5.1 +5.2 +2.2 +4.3 +0.5 | passes |
| usage WR | 0.58 | 0.560 | +0.121 +/- 0.014 | 8.71 | 1,451 | +4.3 +3.7 +4.8 +4.1 +2.7 +2.2 | passes |
| usage TE | 0.64 | 0.532 | +0.092 +/- 0.024 | 3.88 | 474 | +0.0 +2.5 +3.6 +2.3 +2.3 -0.7 | passes |

- No season is below z -2 in any cell (protocol.season_check empty everywhere).
- **The shown rates are high.** Every table rate sits above what the sign realised 2021-26 (by 0.02 to 0.12; TE
  most). The page's "hit N%" should read the realised rate (walk-forward per season, in the result); job 5 already
  noted the rates must be re-measured with its cuts. Proposed for the chief of staff: re-measure `RATE` from this
  pack and drop the TE snap sign (or keep it shown at its measured 0.47 with no step-up claim), wired off behind
  a switch; spikes is a display list, so no decision number moves.
- **In-doubt sign:** `DOUBT_RATE` usable 0.17 (n 381) and 0.14 (n 110) against `DOUBT_BASE` 0.18 (z -0.51,
  -1.09): not above the base, as `reports/q_backup.md` says; it is already `UNSCORED` (adds nothing to `score`)
  and surfaces by the key-teammate rule, so no gate to move.
- **`mate_out`, `new_qb`:** not in the pack; NOT DONE (budget).
- **Trending (`3 x TREND_MIN` row gate, 0.05 bonus): needs logging.** Dated adds exist only in the ledger
  (`2026/signals_week_12..17.json`, 6 weeks of one season, 12 team-seasons, under 30). Logging: a full season of
  trending snapshots (already written each build) joined to the adds' next-4-week points.

## 9. `stash_shape`: `waivers.STASH_MIN_PLAYOFF` 0.3 (RISING 1.15, `block_value.MIN_NET` 0.5 diagnostics)

**NOT DONE (budget); recorded as such in the registry (`stash_shape / stash_min_playoff_nested`).** Not "not
derivable": the data exist, but none of the replay inputs this job holds carries a free agent's report status.
The registered replay needs, per league team-week 2023-26, the Out/IR RB/WR/TE free agents with that week's status
and a walk-forward chance back by Week 15 (returns curve fitted on earlier seasons). The add-bar World and Stage 7's
replay hold rosters, numbers and points, not statuses; `scripts/dev/stash_bar` is the next-week stash. The job:
join nflverse weekly reports to the league's free agents, refit `returns_fit`'s Out curve per season, then score the
registered grid (P 0.1 to 0.8). Diagnostics not run: `RISING` (`.cache/research_later_weeks_rows.json.gz` holds
week-varying later numbers, so it is replayable), `MIN_NET` (R6's 389 drops, `scripts/dev/r6/world.py`).

## 10. `sim_budget`: `waivers.IMPORTANCE_ROWS` 20, `QUICK_SIMS` 50, `QUICK_ROWS` 60

**Verdict: no budget flips a decision; not derived (the cheapest arm is the grid corner).** Script
`scripts/dev/smallbars/sim_budget.py` (constants patched in-process; `waivers.py` never edited); registry
`sim_budget / decision_flips`, 3 simulation seeds (`bid_value.SEED` 11, 12, 13), 0 model seeds.

- **Units: 36 team-weeks** (2026 Weeks 11, 12, 13, each a pre-kickoff `build_board.gather(replay=N)`, all 12
  boards; not thin). Rosters, free agents and FAAB are today's in every replayed week (the replay moves the week and
  its numbers, not who is on a team). Week 16 was tried first: in the playoffs few rows exist, so it was set aside.
- **Reference against itself: 0 flips.** Noise floor between the 3 seeds: 0 on every flip (plan's claim, the 10
  shown, bid class, bid over $1); bar = floor + 1 SE = 0.
- **Every arm flips 0 of 36:** IMPORTANCE_ROWS 10/15/20/30/40/60, QUICK_SIMS 10/25/50/100/150, QUICK_ROWS
  30/60/90/120, and the corner (10, 10, 30). Rows swapped 0 everywhere.
- **The cuts rarely bind.** Rows a team-week: median 38 (25 to 175); over 60 in 5 of 36. Cost: 11,092
  simulation draws a team-week with every row on the full simulation, 10,967 at today's budget (-1%), 10,432 at
  the corner (-6%); build seconds 5.68 against 5.97 (inside timing noise).
- **Readings.** The cheapest budget within the bar is the grid corner (10, 10, 30): a grid edge, so not a derived
  value; extending below it (IR 5, QS 5, QR 15) is NOT DONE (budget). Today's (20, 50, 60) is not derived either;
  the measured fact is that on these states any registered budget gives the same decisions, and the full-sim
  top-up of shown and claimed rows (waivers.py 3974-3986) is what guarantees it. No season verdict (one season of
  states, as registered); nothing to wire.
