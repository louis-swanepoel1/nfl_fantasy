# Expert rankings removed from the model (phase 1)

Owner, 5 Dec 2026: "We need to remove expert rankings from our model. This would mean a rework, but I am
serious about it."

Adopted on the owner's rule, whatever the score. The numbers below are the record of what it cost and the
starting point for phase 2. Our numbers now come only from data about players, teams and games.

## 1. Inventory: every expert-rank input and every consumer

| Where | What it was | Now |
|---|---|---|
| `own_model.py` `FEATURES` | RB and WR: weekly, rest-of-season and preseason FantasyPros rank within position (`ecr_wk_*`, `ecr_ros_*`, `ecr_pre_*`, 11 inputs); TE: weekly (4) | Removed. `RANK_FIELDS` lists the retired names. An assert at import and the tests check them against every model's inputs |
| `own_model.py` `om_rb_esh` (`add_backfield`) | RB: his share of his team's backs' 1/weekly expert rank | Removed with `add_backfield` |
| `own_model.py` `add_ecr`, `ecr_source`, `set_ecr_source` | Put ranks on every RB/WR/TE row, in `add_fields` and the `ensure_fields` refill | Deleted. No live path puts a rank on a row |
| `own_model.py` `NEEDS`, `OwnModels.model(without_needs)`, `model_for`, `uses_median`, `_train` | Two models per skill position: one with ranks, and one without them (mean fit + shift) for rows with no dated scrape and for next week's rows | `NEEDS` is empty. One model per position, the median fit at RB/WR/TE on every row, next week's included |
| `own_model_eval.walk`, `challengers.Variant`/`Engine` | The same two-model split in the walkers | One model (walk). The Engine keeps its generic pattern code, which now has one pattern |
| `challengers.drop_groups` | `expert_weekly`, `expert_ros`, `expert_preseason` drop challengers | Removed; a test checks no challenger names a rank |
| `own_model.FIELDS_VERSION` | 12 | 13 (the rank fields left the rows; cached median fits and player-effect residuals made before are never read) |
| `keepers.py` prospect WR | `dyn_l`, `dyn_na` (FantasyPros dynasty rank within position, `load_dynasty` from the live file, `dynasty_features`, `dynasty_ranks`, `DYN_*`), the basis text "dynasty WR5" | Removed. WR keeps the off-season context (`vac`, `comp`, `moved`) |
| `keepers.py` `keepers_block`/`player_rows` `dynasty=` | Dynasty rank text on keeper rows (page: "dynasty WR14") | Parameter removed |
| `keepers_fit.py` | `pack_dynasty`, `dynasty_history`, the `dynasty` command, dynasty inputs in `prospect_extra_inputs` | Removed; prospect model refitted (section 3) |
| `data/training/dyn_ranks.json.gz` | Season-end dynasty ranks, the fit's only reader | Deleted (in git history) |
| `features.live_signals` | `experts`: "WR12" weekly / ROS / dynasty text per player, shown on the page | Always empty. The numeric `ecr` record and its scrape date are still fetched for the ledger only |
| `model.build_board` | `p["experts"]` on every player row; keeper `dynasty=` from it | Lines removed (two places; nothing near `_auto_subs`, `_late_swaps`, `_say`, `slot_value`) |
| `waivers.py` | `"experts"` on each waiver target row | Line removed |
| `trades.py` → `trade_tools.tools_block` | FantasyPros ROS rank: "Buy low"/"Sell high" trade tags (`fp_rank`, `RANK_GAP`) and the search row's `fp` | Removed; the call passes no ranks; `CATS` drops `buy_low`, `sell_high` |
| `ledger.py` `update_signals`, `ecr_before`; `build_board.write_signals` | Records each build's scrapes in `signals_week_*.json` | Kept: display-free, no reader feeds a model |
| `scripts/ecr_hist.py`, `data/training/ecr_hist.json.gz` | The dated rank history the model read | No live reader. Kept as research only (it reproduces the cost table below) |
| `index.html` | Shows `p.experts` and `x.dynasty` when present | Not touched (another agent's file). The board no longer carries either, so nothing shows; the chips can be deleted there later |
| `data/own_switch.json` | RB on by the owner's rule | RB and WR on by the owner's rule (both now fail `switch_verdict`) |

Not affected: `matrix.py` (the benchmark reads no ranks), `sources.py` (the DynastyProcess ID map only),
QB, K and DEF (never had ranks).

## 2. The cost, rolling origin 2021–26

Each week predicted only from earlier weeks; identical graded rows; paired SEs clustered by team-game;
seasons pooled with equal weights. "With" is the model as it was (ranks, plus the no-ranks fallback for the
~0.4% of rows with no dated scrape). "Without" is today's single model. Negative = without is worse.

| Pos | Pooled | z | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 (z) | MAE with → without |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| RB | −1.95% | −5.8 | −3.0% | −2.6% | −1.0% | −1.4% | −1.8% | −1.9% (−2.1) | 4.704 → 4.797 |
| WR | −1.87% | −7.8 | −1.6% | −1.8% | −2.4% | −2.1% | −1.9% | −1.5% (−2.3) | 4.779 → 4.870 |
| TE | −1.52% | −4.8 | −1.7% | −0.3% | −2.0% | −2.0% | −1.0% | −2.2% (−2.3) | 3.703 → 3.757 |

Every season is worse at every position. The fit mode was checked too: without ranks, the median fit against
the mean fit + shift is RB −0.15% (z −0.7), WR +0.26% (z 1.9), TE −0.16% (z −0.5), so the median fit stays,
one model per position (the old no-ranks fallback was the mean fit + shift).

### Where the ranks helped most (with → without, pooled 2021–26)

| Rows | RB | WR | TE |
|---|---:|---:|---:|
| All | −1.95% (z −5.8) | −1.87% (z −7.8) | −1.52% (z −4.8) |
| Not the lead (backups) | −2.83% (z −6.1) | −2.32% (z −8.0) | −2.54% (z −4.7) |
| Lead | −1.13% (z −2.4) | −1.00% (z −2.3) | −0.99% (z −2.6) |
| Under 4 games this season | −2.48% (z −3.6) | −3.78% (z −7.4) | −2.45% (z −3.6) |
| Weeks 1–4 | −2.12% (z −2.6) | −3.22% (z −5.4) | −1.78% (z −2.2) |
| Returning from an absence | −3.63% (z −2.2) | −4.40% (z −3.8) | −3.48% (z −2.1) |
| New team | −4.64% (z −2.9) | −5.20% (z −3.8) | −10.26% (z −4.0) |
| A core teammate out | −2.35% (z −3.7) | −1.48% (z −3.2) | −0.85% (z −1.4) |
| Rookies | −0.33% (z −0.3) | −1.57% (z −2.3) | −1.09% (z −1.2) |
| Projected under 6 | −2.36% (z −4.4) | −2.80% (z −7.4) | −2.40% (z −5.0) |

The ranks carried what our data lacks: role and depth news (backups, returners, a teammate out), and
expectations before our own data exists (early weeks, few games, a new team). Rookies lost little: draft
capital already carries most of what the experts knew about them.

## 3. Own model against the matrix benchmark (`own_model.switch_verdict`)

| Pos | With ranks | Without ranks | Verdict now |
|---|---|---|---|
| RB | −0.16% (z −0.3), 5 of 6 seasons, passed | −2.11% (z −4.1), 1 of 6; 2026 −0.04% | Fails; on by the owner's rule |
| WR | +1.48% (z 4.8), 6 of 6, passed | −0.36% (z −1.2), 3 of 6; 2026 −0.31% | Fails (seasons); on by the owner's rule |
| TE | +2.54% (z 5.2), 6 of 6, passed | +1.05% (z 2.1), 6 of 6; 2026 −1.18% | Passes |
| QB, K, DEF | unchanged (never had ranks) | unchanged | as before |

(This walk's "with ranks" RB reads −0.16% where CLAUDE.md had −0.63%: same rows, a later champion with the
median fit; the table compares like with like.) `data/own_switch.json` records RB and WR as owner overrides.

Against Sleeper's projection (the How this works benchmark, `reports/own_model.json`, refreshed): RB −0.98%
(z −1.6), WR +2.16% (z 4.7), TE +3.53% (z 4.9), all positions +1.43% (z 5.1).

The player effect (a player's own residuals; OFF, under test) was re-walked on the no-ranks champion
(`reports/research_player_effect.json`, pack repacked): WR +0.46% (z 4.3), RB +0.38% (z 2.8), TE +0.24%
(z 1.5). It is our own data and now recovers part of the loss: a phase-2 candidate (the owner decides).

**Deploy note:** the first build after merge must be a full build. Cached median fits key on the inputs
(and `FIELDS_VERSION` 13), so none matches; a fast (team-news) build before a full one serves the mean fit +
shift with a warning.

## Live check (5 Dec 2026, Week 13, roster 11)

Two fast builds two minutes apart, the old code against the new (both on a cached median fit; QB, K, DEF
identical). The biggest moves:

| Player | Pos | With ranks | Without |
|---|---|---:|---:|
| Chase Brown | RB | 14.7 | 12.2 |
| Ladd McConkey | WR | 11.0 | 9.4 |
| Caleb Douglas | WR | 7.9 | 6.4 |
| George Pickens | WR | 11.4 | 10.0 |
| DeVonta Smith | WR | 7.6 | 8.7 |
| Travis Etienne Jr. | RB | 5.3 | 6.2 |
| Chig Okonkwo | TE | 9.2 | 8.4 |
| Rome Odunze | WR | 10.2 | 9.8 |

Matchup odds 33% → 30%. Keepers: the verdict is unchanged ("Keep DeVonta Smith only"); prospect WR
projections move (Stribling 28.8 → 17.4, Douglas 84.4 → 88.6 next-season points). The fast build after a
full build warns nothing; a fast build before any full build serves the mean fit + shift and says so (the
median-fit cache keys on the new inputs).

## 4. Keeper prospect WR without the dynasty rank

Held out 2023–25 (each target season from earlier ones), error in expected points above replacement, the
unit keeper value uses (`keepers_fit.py prospect`):

| WR | Pooled | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|
| Prospect with dynasty rank | 4.11 | 3.46 | 4.12 | 4.70 |
| Prospect without (now) | 4.29 | 3.77 | 4.14 | 4.91 |
| Carryover | 5.46 | 4.24 | 5.20 | 6.83 |

Without the dynasty rank the prospect model still beats the carryover in every season, so WR stays on it
(refitted, `data/keepers_params.json`; draft capital's weight rises back, −2.67 → −5.89). TE and RB are
unchanged (they never used the rank).

## 5. Phase 2 plan (not built)

Where the lost information came from, in the rows above:

1. **Role and depth news** (backups −2.3% to −2.8%, teammate out, returners): who starts this week, who is
   promoted or demoted. The experts read beat reports; we read last week's snaps.
2. **Expectations before our data** (Weeks 1–4, under 4 games, new team): the experts' preseason and weekly
   view of a role we haven't seen yet.
3. **Ordering within a backfield or a receiver room** (`om_rb_esh` was the RB-backup fix): how teammates
   rank against each other this week.

Our own point-in-time replacements, ranked by expected recovery per unit of work. Each is tested rolling
origin 2021–26 against today's champion on identical rows, on the sound path where it models something
real, and reported on the subsets above (backups, returners, new team, Weeks 1–4, teammate out):

| # | Input | Built from | Replaces | Test |
|---|---|---|---|---|
| 1 | **Depth-chart rank and its change this week** (position rank on the team's depth chart, moved up or down since last game; RB1/WR3/TE2 flags) | nflverse weekly depth charts (2020+, dated by week), Sleeper's live `depth_chart_order` | Role news; backfield order | Backups and teammate-out rows; the RB-backup gap (rank correlation 0.552 vs the matrix's 0.576) |
| 2 | **Our own backfield / room share**: his share of the team's expected touches (RB) or routes (WR/TE) among those expected to play, from snaps and touches with a short half-life, renormalised over who is active | snaps, carries, targets, statuses (all in `History`) | `om_rb_esh` | RB backups, as `research_rb.py`'s rank-correlation check |
| 3 | **Estimated route share and its jump** (BACKLOG §3 I1–I2) | snaps × dropbacks × routes-per-snap trait (participation 2021–25) | Role news at WR/TE | WR/TE pooled and teammate-out rows |
| 4 | **Preseason expectation from our data**: draft capital × years, last season's role (snap, target and carry shares, adjusted for a new team's vacated volume, `keepers.offseason_inputs`), the team's off-season changes | draft, last season's usage, Week-1 rosters | `ecr_pre_*` | Weeks 1–4, under 4 games, new team; fade by games played as `ecr_pre_fade` did |
| 5 | **Written-news signals** (`news_text`: lead, start, split, limited, promoted, demoted, no_start, return) | Sleeper news feed, recorded point-in-time since 1 Dec | Weekly role news | Needs ~24 recorded weeks (end of 2027), RB-backup gap at 2 SE |
| 6 | **Sleeper's live depth chart vs ours** as an indicator (not a projection) | Sleeper player objects (live; recorded in the ledger) | Role news | Record now; testable once a season is recorded |
| 7 | **Return context**: practice path and games missed, already partly in `nw_r_inj` | nflverse injury reports | Returner rows | Returners (ranks had +3.5% to +4.4% there) |

Expected: 1 and 2 aim at the largest, best-measured gap (backups); 4 at the early-season rows; 5 and 6 need
recorded history first, so start recording completeness checks now.

## 6. Tests

- `tests/test_own_model.py` `NoExpertRanks`: no model input is a rank (`RANK_FIELDS`, any `ecr_`/`dyn_`
  name); absurd rank values on every training and test row leave every coefficient, projection, mean and
  factor table identical; a row without ranks runs on the same model; the keeper prospect reads no dynasty
  rank (a poisoned one changes nothing, the shipped params carry none); live signals carry no display
  ranks; the numpy walker ignores poisoned ranks and agrees with `OwnModels`.
- `tests/test_keepers.py`: the WR extras are the off-season context only; a stray dynasty rank is ignored.
- `tests/test_challengers.py`: no challenger adds a rank back.
- `tests/test_page.py`: experts in the build's signals never reach the board.
- Deliberately putting `ecr_wk_l` back in `FEATURES["WR"]` fails at import (the assert) and in the tests.
