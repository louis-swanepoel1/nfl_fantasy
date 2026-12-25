# Season re-score gaps: triggered recency, TE share window and the 41 passes with no season numbers

Owner, 25 Dec 2026: "Should I re-score WR triggered recency season by season to close that last gap? Yes. Also, TE share window." Research only: nothing live changed and no switch was touched. Registry: `reports/registry/season_rescore_gaps.jsonl`. This report supersedes the two worker notes, `reports/season_rescore_gaps_t1.md` and `reports/season_rescore_gaps_t2.md`, which are kept for their detail.

Every verdict is `protocol.verdict` under rule season-equal-r2-2026-12-24: every season counts the same, and a season blocks only below z -2. A = the change off (or the value it replaced), B = as named. Gain + = B better.

## The answers

1. **WR triggered recency: no season is below z -2, and it passes (sound path).** As main serves it the worst season is 2023 (z -1.72). Miss size is level (+0.008%, z +0.26) and pick-right on close pairs is level (53.24% to 53.21%). One caveat: in the form the 16 Dec decision recorded (a flat 0.10 on every moved row) 2023 is at z -2.46 and it would fail. Main has not served that form since 23 Dec, when a QB-change row got weight 0.5. RB and TE triggered recency also pass with no season below z -2.
2. **TE share window, 2 against 4: passes on the sound path, no season below z -2.** It is level (+0.006%, z +0.56; pick-right 53.75% to 53.81%). 2026 is z -0.88 and fails nothing. This is the Base model's TE number only; the served Blend number was not scored. It is not served today.
3. **Of the 41 passes, 22 are live, 1 partly live and 18 off.** Of the 22 live:
   - 12 are re-scored on rows (RB and WR triggered recency, five derived priors, five card-range spreads): **none has a season below z -2**. One fails for another reason: WR's share window of 12 is worse on the rows it targets (teammate out, z -1.54).
   - 7 are checked on the original run's own saved season table, not re-walked (red-zone zero-fill RB and TE, the teammate-in-doubt mix three ways, the QB in-doubt cut, concussion). **Two have a season below z -2: the teammate-in-doubt mix at RB (2022, z -2.08) and for RB, WR and TE together (2022, z -2.32).** Both fail the season rule on those numbers. The mix at WR passes.
   - 2 have nothing to score (the derived value is today's value) and 1 is not re-scored (NO_RUSH).
   - The partly live one (the hurt-family table) passes on its saved table.

## The table

"How scored" matters when reading a row. "Re-walked on today's rows" is a fresh rolling-origin score. "Saved 23 Dec rows" is a fresh score on rows another job saved. "Original run's saved table" is the season table the original run wrote, put through today's rule: the rows are that run's, and there is no pick-right because the run kept no per-row numbers. Targeted-rows z shows its row count in brackets.

| Item | How scored | Base miss size | Pooled gain | Pooled z | Pick-right, close pairs A -> B | z 2021 / 22 / 23 / 24 / 25 / 26 | Targeted-rows z | Verdict (season rule) | Live today | If it flipped |
|---|---|---|---|---|---|---|---|---|---|---|
| WR triggered recency, as served | re-walked on today's rows | 4.440 MAE | +0.0004 pts (+0.008%) | +0.26 | 53.24% -> 53.21% (119,688) | +0.88 / -0.16 / -1.72 / +0.46 / -0.12 / +0.81 | +0.31 (3,821) | adopt, sound path | on: `blend_model.TRIGGER_RECENT_POS` has WR (weight 0.10; 0.5 on a QB change) | take WR out of `TRIGGER_RECENT_POS` |
| WR triggered recency, flat 0.10 (the 16 Dec form; diagnostic) | re-walked on today's rows | 4.440 MAE | -0.0004 pts (-0.009%) | -0.49 | 53.24% -> 53.20% (119,688) | -0.22 / -1.22 / -2.46 / +1.59 / -1.08 / +1.90 | -0.18 (3,821) | FAILS: 2023 clearly worse (z -2.46, below -2) | not served in this form since 23 Dec | nothing: a diagnostic |
| WR triggered recency, flat 0.10 on the 16 Dec walk-forward (tie-back; diagnostic) | partial rebuild: 16 Dec series, today's rows | 4.443 MAE | -0.0003 pts (-0.008%) | -0.43 | 53.00% -> 52.98% (118,402) | -0.06 / -1.35 / -2.55 / +1.63 / -1.03 / +1.96 | -0.01 (3,759) | FAILS: 2023 clearly worse (z -2.55, below -2) | not served | nothing: a diagnostic (recorded 16 Dec: -0.01%, z -0.4, 2026 z +2.05, 3 of 6) |
| RB triggered recency (1 of the 41) | re-walked on today's rows | 4.447 MAE | +0.0008 pts (+0.018%) | +0.56 | 54.50% -> 54.49% (36,951) | +1.60 / -0.62 / +0.84 / +0.05 / -1.54 / +0.83 | +0.65 (2,366) | adopt, sound path | on: `blend_model.TRIGGER_RECENT_POS` has RB | take RB out of `TRIGGER_RECENT_POS` |
| TE triggered recency | re-walked on today's rows | 2.933 MAE | -0.0003 pts (-0.009%) | -0.40 | 56.16% -> 56.10% (81,415) | -0.54 / -0.48 / +1.13 / -0.21 / -0.08 / -1.39 | -0.46 (2,140) | adopt, sound path | on: `blend_model.TRIGGER_RECENT_POS` has TE | take TE out of `TRIGGER_RECENT_POS` |
| TE share window, PART_N 2 against 4 | re-walked on today's rows | 3.701 MAE | +0.0002 pts (+0.006%) | +0.56 | 53.75% -> 53.81% (24,010) | -0.33 / +1.55 / +2.90 / -1.62 / +0.08 / -0.88 | +1.31 (1,509) | adopt, sound path | not served: `own_model.R4_VALUES`["PART_N"] has no TE, TE reads 4 | add "TE": 2 to `R4_VALUES["PART_N"]` (a Blend input: FIELDS_VERSION bump and blend-train rebuild) |
| PREV_W RB 0.3125 | re-walked on today's rows | 4.678 MAE | +0.0003 pts (+0.007%) | +0.28 | 53.67% -> 53.67% (28,823) | +0.55 / -0.85 / +0.81 / +1.19 / +0.14 / -0.85 | +0.27 (2,031) | adopt, sound path | on: `own_model.R4_VALUES`["PREV_W"]["RB"] = 0.3125 | remove the entry (RB reads 0.5) (a Blend input: FIELDS_VERSION bump and blend-train rebuild) |
| COND_K WR 0.75 | re-walked on today's rows | 4.713 MAE | +0.0007 pts (+0.014%) | +0.72 | 52.83% -> 52.94% (84,168) | +1.98 / -0.62 / +0.57 / -1.47 / -1.07 / -0.68 | -0.31 (3,263) | adopt, sound path | on: `own_model.R4_VALUES`["COND_K"]["WR"] = 0.75 | remove the entry (WR reads 3) (a Blend input: FIELDS_VERSION bump and blend-train rebuild) |
| PART_N WR 12 | re-walked on today's rows | 4.712 MAE | +0.0002 pts (+0.004%) | +0.62 | 52.89% -> 52.96% (84,263) | +0.56 / -0.13 / +0.02 / +1.37 / +1.16 / -1.42 | -1.54 (3,263) | FAILS: worse on the rows it targets (z -1.54, n 3263) | on: `own_model.R4_VALUES`["PART_N"]["WR"] = 12 | remove the entry (WR reads 4) (a Blend input: FIELDS_VERSION bump and blend-train rebuild) |
| PPC_PPT RB x0.75 | re-walked on today's rows | 4.680 MAE | +0.0017 pts (+0.037%) | +1.64 | 53.48% -> 53.52% (28,773) | -0.12 / +2.07 / +0.10 / +1.28 / -0.57 / +2.01 | +0.44 (3,160) | adopt, sound path | on: `own_model.R4_VALUES`["PPC_PPT"]["RB"] = x0.75 | remove the entry (RB reads x1.0) (a Blend input: FIELDS_VERSION bump and blend-train rebuild) |
| COND_CORE WR x1.25 | re-walked on today's rows | 4.713 MAE | +0.0006 pts (+0.012%) | +0.65 | 52.92% -> 52.95% (84,199) | +0.92 / -0.38 / -0.30 / +0.59 / +1.30 / -0.19 | -0.42 (3,263) | adopt, sound path | on: `own_model.R4_VALUES`["COND_CORE"]["WR"] = x1.25 | remove the entry (WR reads x1.0) (a Blend input: FIELDS_VERSION bump and blend-train rebuild) |
| Card range spread QB (0.9 against 1.0) | re-scored on the saved 23 Dec rows | 3.740 loss | +0.0223 loss (+0.598%) | +2.15 | n/a (pinball loss of p10 and p90) | +1.20 / +3.13 / +0.55 / -0.23 / +0.65 / +0.42 | +1.17 (591) | adopt, 2-SE path | on: `data/range_spread.json` spread.QB, `data/range_spread_switch.json` | set QB lo and hi to 1.0 |
| Card range spread RB (0.975 against 1.0) | re-scored on the saved 23 Dec rows | 2.503 loss | +0.0012 loss (+0.047%) | +0.92 | n/a (pinball loss of p10 and p90) | +0.62 / +0.52 / +1.37 / +1.09 / -0.50 / -0.59 | +0.81 (1,154) | adopt, sound path | on: `data/range_spread.json` spread.RB, `data/range_spread_switch.json` | set RB lo and hi to 1.0 |
| Card range spread WR (0.975 against 1.0) | re-scored on the saved 23 Dec rows | 2.449 loss | +0.0010 loss (+0.040%) | +0.96 | n/a (pinball loss of p10 and p90) | +2.27 / +0.33 / +0.50 / +0.00 / +0.12 / -0.54 | +0.23 (1,790) | adopt, sound path | on: `data/range_spread.json` spread.WR, `data/range_spread_switch.json` | set WR lo and hi to 1.0 |
| Card range spread K (0.975 against 1.0) | re-scored on the saved 23 Dec rows | 1.658 loss | +0.0020 loss (+0.122%) | +1.61 | n/a (pinball loss of p10 and p90) | +1.95 / +2.42 / -0.66 / +0.01 / +0.59 / +0.18 | +1.53 (586) | adopt, sound path | on: `data/range_spread.json` spread.K, `data/range_spread_switch.json` | set K lo and hi to 1.0 |
| Card range spread DEF (0.975 against 1.0) | re-scored on the saved 23 Dec rows | 2.208 loss | +0.0011 loss (+0.048%) | +0.66 | n/a (pinball loss of p10 and p90) | -1.49 / +1.43 / +0.44 / +0.26 / -0.96 / +1.95 | +0.77 (595) | adopt, sound path | on: `data/range_spread.json` spread.DEF, `data/range_spread_switch.json` | set DEF lo and hi to 1.0 |
| Red-zone window zero-fill RB | original run's saved table | 4.700 MAE | +0.0030 pts (+0.060%) | +1.29 | not saved by the run | +1.38 / -0.27 / -0.81 / +1.86 / -1.54 / +1.01 | +0.94 (5,769) | adopt, sound path | on: `matrix.RZ_ZERO_FILL_POS` has RB | take RB out of `RZ_ZERO_FILL_POS` (rows change: rebuild) |
| Red-zone window zero-fill TE | original run's saved table | 3.708 MAE | -0.0011 pts (-0.030%) | -0.70 | not saved by the run | -0.83 / -0.07 / +0.19 / +0.51 / -0.08 / -0.58 | -0.56 (4,082) | adopt, sound path | on: `matrix.RZ_ZERO_FILL_POS` has TE | take TE out of `RZ_ZERO_FILL_POS` (rows change: rebuild) |
| Teammate-in-doubt mix, RB+WR+TE together | original run's saved table | 4.607 MAE | -0.0003 pts (-0.010%) | -0.36 | not saved by the run | -1.22 / -2.32 / +0.01 / +1.68 / -0.28 / +1.23 | -0.62 (3,093) | FAILS: 2022 clearly worse (z -2.32, below -2) | on: `with_without.MIX` True, `MIX_POS` RB, WR, TE | `with_without.MIX = False` |
| Teammate-in-doubt mix RB | original run's saved table | 4.820 MAE | -0.0002 pts (-0.000%) | -0.07 | not saved by the run | -1.16 / -2.08 / +0.50 / +0.62 / +0.13 / +2.05 | -0.50 (867) | FAILS: 2022 clearly worse (z -2.08, below -2) | on: `with_without.MIX_POS` has RB | take RB out of `MIX_POS` |
| Teammate-in-doubt mix WR | original run's saved table | 4.862 MAE | -0.0006 pts (-0.010%) | -0.60 | not saved by the run | -1.26 / -0.71 / -0.38 / +0.98 / -1.16 / +0.29 | -0.75 (1,502) | adopt, sound path | on: `with_without.MIX_POS` has WR | take WR out of `MIX_POS` |
| QB in-doubt cut 0.83 against 0.95 | original run's saved table | - | +0.0082 J a row | +3.31 | unchanged by design (J) | +0.00 / -0.52 / +1.50 / +1.03 / +14.80 / +0.00 | +10.71 (840) | adopt, small win path | on: `derived_r6.VALUES["QB_IN_DOUBT_P"]` 0.83, named in `ON` | take `QB_IN_DOUBT_P` out of `derived_r6.ON` |
| Hurt this week, concussion | original run's saved table | 0.462 Brier (all hurt rows) | +0.1562 Brier (+39.300%) | +4.19 | n/a (Brier) | +0.73 / -0.67 / +1.92 / +0.52 / +1.70 / +4.47 | +2.72 (125) | adopt, 2-SE path | on: `data/returns_params.json` hurt_served.week.body.concussion.served | refit with concussion not served (`returns_fit.py hurt-served`) |
| Hurt this week, the served table (PARTLY live) | original run's saved table | 0.462 Brier | +0.2172 Brier (+46.880%) | +14.99 | n/a (Brier) | +5.45 / +5.71 / +6.98 / +8.31 / +6.63 / +4.78 | +15.39 (1,069) | adopt, 2-SE path | partly: hurt_served.week serves RB, WR, TE; QB left on 24 Dec | refit with the family not served this week |
| card_range_spread_TE all | nothing to score: the derived spread is 1.0, the control | - | - | - | - | - | - | - | data/range_spread_switch.json "on": true; data/range_spread.json spread[pos]; scripts/sim.py:430 (served TE lo 1.0 hi 1.0) | nothing |
| r2_rungs MIN_START_GAIN | nothing to score: the derived 0.3 is today's 0.3 | - | - | - | - | - | - | - | scripts/bid_value.py:71 (derived 0.3 = today's 0.3) | nothing |
| r2_rungs NO_RUSH 1.0 | live, not re-scored (see below) | - | - | - | - | - | - | - | scripts/bid_value.py:103; scripts/bid_value.py:104 (NO_RUSH named on, 1.0 served through bid_value.ladder()) | take `NO_RUSH` out of the named-on set in `bid_value.py` |
| blitz_share / V1_position_blitz / WR | off: listed only | - | - | - | - | - | - | - | off: scripts/blitz.py:31 (BLITZ = False: no om_blitz input in own_model.FEATURES) | nothing: already off |
| next_weight_cells / cell_rule_nested / weekly | off: listed only | - | - | - | - | - | - | - | off: scripts/later_weeks.py:47 (NEXT_WEIGHT 0.5 served; the Blend re-check did not hold) | nothing: already off |
| QB_PRIOR_STARTS / QB_PRIOR_STARTS: derived, by cell / all | off: listed only | - | - | - | - | - | - | - | off: scripts/own_model.py:381; scripts/own_model.py:372 (8 served; QB_VALUES lists only QB_K) | nothing: already off |
| DERIVED_QB / DERIVED_QB joint / WR | off: listed only | - | - | - | - | - | - | - | off: scripts/own_model.py:381 | nothing: already off |
| keeper_last6 / l6_for_l4 / pooled | off: listed only | - | - | - | - | - | - | - | off: scripts/keepers.py:715 (the last 4 served; origin/claude/keeper-last6 holds a research report only, not merged; its registry file is not on main) | nothing: already off |
| later_base_share / b_by_position_nested / weekly | off: listed only | - | - | - | - | - | - | - | off: scripts/later_weeks.py:78 (BASE_SHARE not read; the Base share that is served is R1's flat 0.30 at RB/WR, a different registered idea: scripts/later_weeks.py:115) | nothing: already off |
| r2_rungs / ladder / LADDER_Q | off: listed only | - | - | - | - | - | - | - | off: scripts/bid_value.py:103; scripts/bid_value.py:104 (LADDER_Q is not in DERIVED_R2: the derived 0.10 is not served; 'starts now' bids LADDER_Q_HEDGE 0.35, a separate entry from reports/ladder_react.md) | nothing: already off |
| r2_rungs / ladder / SOON_GAIN | off: listed only | - | - | - | - | - | - | - | off: scripts/bid_value.py:73 (today's 1.0 served; reports/redo_r2_bars_rungs.md: 2 bids change, thin, not wired) | nothing: already off |
| r2_rungs / ladder / SOON_P | off: listed only | - | - | - | - | - | - | - | off: scripts/bid_value.py:72 (today's 0.5 served; reports/redo_r2_bars_rungs.md: 3 bids change, thin, not wired) | nothing: already off |
| r2_rungs / ladder / SOON_P_at_derived_q | off: listed only | - | - | - | - | - | - | - | off: scripts/bid_value.py:72; scripts/bid_value.py:103; scripts/bid_value.py:104 (read at LADDER_Q 0.10, which is not served) | nothing: already off |
| wr_starter_weight_cells / derived / all | off: listed only | - | - | - | - | - | - | - | off: scripts/blend_model.py:213 (no position weights its starters) | nothing: already off |
| SHRINK_K / SHRINK_K: derived per position, by cell / by_position.TE | off: listed only | - | - | - | - | - | - | - | off: scripts/own_model.py:338; scripts/own_model.py:343 (TE not listed: dropped on the owner's word 23 Dec, TE reads 3) | nothing: already off |
| PREV_W / PREV_W: derived per position, by cell / by_position.TE | off: listed only | - | - | - | - | - | - | - | off: scripts/own_model.py:338; scripts/own_model.py:344 (TE not listed: dropped on the owner's word 23 Dec, TE reads 0.5) | nothing: already off |
| PREV_W / PREV_W: derived per position, by cell / by_position.WR | off: listed only | - | - | - | - | - | - | - | off: scripts/own_model.py:338; scripts/own_model.py:344 (WR not listed: never wired; rookies and returners got worse, reports/redo_r4_base_priors.md line 62) | nothing: already off |
| PRIOR_PPG / PRIOR_PPG: derived per position, by cell / by_position.TE | off: listed only | - | - | - | - | - | - | - | off: scripts/own_model.py:338; scripts/own_model.py:339 (no PRIOR_PPG entry) (TE not listed: never wired; starters z -1.9, reports/redo_r4_base_priors.md line 64) | nothing: already off |
| COND_CORE / COND_CORE: derived per position, by cell / by_position.RB | off: listed only | - | - | - | - | - | - | - | off: scripts/own_model.py:338; scripts/own_model.py:347 (RB not listed: never wired; new-team backs z -2.2, reports/redo_r4_base_priors.md line 63) | nothing: already off |
| rz_weight_RB / rb_csh10 / all | off: listed only | - | - | - | - | - | - | - | off: scripts/own_model.py:153 (no position reads rz10) | nothing: already off |
| rz_weight_TE / te_tsh10 / all | off: listed only | - | - | - | - | - | - | - | off: scripts/own_model.py:153 (no position reads rz10) | nothing: already off |

Notes on the table:
- The card-range rows are pinball loss of the card's p10 and p90, not miss size, and a range has no pick-right.
- The QB cut's measure is J (flagged QBs who sat, less 0.05 a flag). Miss size and pick-right are unchanged by that cut by design; the original run asserted it. 2021 keeps 0.95 and scores 0; 2026 changed no row. The 2025 z of +14.80 is as saved (a very small SE).
- Concussion and the hurt table are Brier scores of the chance of playing, the stated adoption exception. The registered points measure (squared error of expected points) is saved beside them: no season is below z -2 on it either (concussion's worst is 2022, z -0.83). That run's absolute-error diagnostic, which its verdict did not read, does have seasons below z -2: concussion 2022 (z -3.29); the table 2021, 2022, 2023 and 2024 (z -3.97, -2.28, -2.02, -2.45).
- The 18 off rows are listed with their evidence from `reports/season_rescore_gaps_triage.json`; none was scored.

## Deviations from the registered specs

- **WR triggered recency:** the spec says both "as main serves it" and "weight 0.10", which no longer agree at WR. The primary is scored as main serves it; the flat 0.10 form was registered as a diagnostic before scoring.
- **One primary per idea,** not one for the whole file: each re-scored item is its own recorded decision. WR triggered recency is the project primary.
- **The five derived priors:** A and B both hold today's other derived values on, and A removes one entry. The original passes scored each value against the all-off control. The low-volume cell for PPC_PPT is read on A's number. Only the Base model's number is scored, not the served Blend number.
- **Card range:** the one live value is scored on every season 2021-26 on the rows saved on 23 Dec. The original verdict was nested (each season at the value earlier seasons derive, 2022-26), so here 2021-25 are the seasons the value was read on.
- **Eight lines are a season check on saved tables, not a re-score** (seven live, one partly live). The rule in the registry (`live_not_recheckable` / `per_item`) asked for a re-score of each. The saved tables answer the season question for the original run; they do not show what today's rows would give. Each line carries `source.from_saved_table`. Each season's base error on those lines is the pooled one, because the runs kept only a rounded percentage per season.
- **Bookkeeping:** the five priors' result lines were written after their registration commit (d380638d) and sit in the next commit (04cd1270) beside the following registrations. Every line's registered time is before its result time.

## Live, not re-scored on today's rows

| Item | Why | What a job needs |
|---|---|---|
| NO_RUSH 1.0 (`bid_value.py`) | The seats file is gone from scratch, and its measure is realised dollars on 69 "starts soon" seats in league claims 2023-26: four seasons, so six season entries cannot exist | `scripts/dev/r2/seats_wide.py` to rebuild the seats, then `bids.py` made to save the paired surplus per season; expect thin z |
| Teammate-in-doubt mix (ALL, RB, WR) | Its rows step rebuilds every week 2020-26 and each flipped team-week twice | `scripts/research_teammate_doubt.py rows` then `check` with scratch outputs, saving per-row numbers for pick-right; a job of its own |
| Red-zone zero-fill (RB, TE) | `.cache/rz_window_side.json` is gone; remaking it runs `matrix.week_rows` on every week 2020-26 | `scripts/dev/rz_window.py side` then `walk`, with the registry path pointed at the gaps file |
| QB in-doubt cut | Season numbers for 2022-26 were already in the original line | `scripts/dev/qbkcalib` frame rebuilt to add 2026 Week 15 |
| Concussion and the hurt table | The returns rows are not cached; Brier by season was saved | `returns_fit.py hurt-served` rows rebuilt; the table re-scored without QB, as it is served now |

## For the record

The RB share split by games played is off at RB and was one of the two reverse flips in `reports/season_rule_rescore.md`: 2025 is clearly worse (z by season -0.16 / -0.64 / -0.93 / +0.37 / -2.10 / +0.90). That is the case behind the owner's 25 Dec request for a trigger that recognises during a season that it looks like 2025, so the split can run in the other seasons. It is a separate project and is not scored here.

## Questions for the owner

1. **Re-walk the teammate-in-doubt mix on today's rows before anything changes? (yes / no; no = it stays on as it is)** On the 7 Dec run's own numbers 2022 is clearly worse at RB (z -2.08) and for the three positions together (z -2.32); pooled it is level (z -0.07 and -0.36). The numbers are 18 days old and have no pick-right.
2. **If the re-walk confirms 2022 at RB: take RB out of the mix? (yes / no)** One edit, `with_without.MIX_POS`. WR passes, and TE's original line won or tied all six seasons.
3. **Put WR's share window back to 4 at the next rebuild? (yes / no; no = keep 12)** With today's other derived values on, 12 is level overall (+0.004%, z +0.62, pick-right 52.89% to 52.96%) but worse on teammate-out rows (z -1.54, 3,263 rows), which fails the sound path. No season is below z -2. It changes a Blend input, so it needs a FIELDS_VERSION bump and a blend-train rebuild.

## Registry table

Every registration and result line (26 registrations, 29 results; 24 ideas, one primary each, three diagnostics) is in `reports/registry/season_rescore_gaps.jsonl`; print it with `python3 -c "import sys; sys.path.insert(0,'scripts'); import protocol; print(protocol.registry_table('reports/registry/season_rescore_gaps.jsonl'))"`. Every scored variant is a row of the table above.

## Review (project manager, 25 Dec)

- Every verdict in the table was recomputed from the registry's saved season numbers through `protocol.verdict`: all agree. Every result was registered before it was recorded; no idea has two primaries.
- The season gains and row counts for TE's share window and WR's share window were recomputed from the saved walks: exact match.
- The teammate-in-doubt season numbers match `reports/research_teammate_doubt.json` (7 Dec). They are the Base model's error on that day's rows, not today's served Blend number.
- Live states were read from the code on this branch: `TRIGGER_RECENT_POS` RB, WR, TE; `with_without.MIX` on for RB, WR, TE; `R4_VALUES` as listed; `data/range_spread.json` as listed. No switch, data file, `own_model.py` or `blend_model.py` was changed by this project.
- Tests with numpy hidden: `tests.test_protocol`, `test_trigger_recent`, `test_season_rescore`, `test_share_part`, `test_range_spread_switch`, 102 tests pass.
