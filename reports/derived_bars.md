# The small decision bars: derivation job 8 (29 Dec 2026)

Research only; nothing live changes. Registration: `reports/registry/derive_small_bars_20261229.jsonl` (commit
e2d517c8, before any score). Method: `reports/derivation_protocol.md`. No arm refits trees or boosted models: model
seed count 0. Scripts: `scripts/dev/smallbars/`.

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
