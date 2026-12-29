# Pick-right re-check: verdicts that leaned on close pairs (first draft)

**23 adopted or switched-on changes since 1 Dec 2026 carry a pick-right figure; 10 were scored on per-arm close sets (class A, none class B), and 5 of those can be re-scored now on identical pairs.** The other 5 class A figures need a training-store rebuild or a model refit and are skipped; pick-right only supported each of them, so their outcome follows from the existing miss-size verdict. The other 13 already score both versions on one pair set (class C), or don't compare two versions on a close band (class D). Only one change was decided on pick-right (`SWAP_CLOSE` 0.9, class D, unaffected). Inventory: `scripts/dev/pickright/inventory.json`. Nothing live changes.

## Why

Job 7 found that its "close calls right" score let each version pick its own close pairs: the later-weeks delivery table showed +0.25 points on 2,124,639 close pairs under today's numbers against 2,234,670 under the arm's, while on all 4,557,609 pairs the hit rate fell (62.380% to 62.348%). The owner answered on 29 Dec 2026: "One version + re-check (Recommended)": one shared pick-right (close pairs set once, both versions scored on the same pairs, `protocol.pick_right`), and a re-check of past verdicts that leaned on it, with any flip brought back to him. The re-check's primary is pre-registered in `reports/registry/pick_right_recheck_20261229.jsonl` (`identical_pairs_control_close`). Classes: A = close set from each arm's own numbers; B = one set from the arm's numbers; C = one set from the control's numbers (correct); D = no arm comparison on a close band.

## Inventory

| Change | Date | Role | Scorer | Class | Inputs present | Re-score |
|---|---|---|---|---|---|---|
| `delivery_table_job7`: Later weeks counted at what players deliver: re-derived delivery table (job 7) | 2026-12-29 | supporting | `job7:scripts/research_derived_later.py:251` | A | yes | yes |
| `derived_calib_ridge`: Base shrinkage own_model.RIDGE: QB 1 -> 1000, DEF 1 -> 100, WR 1 -> 3 (derived_calib), re-checked on 28 Dec (calib_season_on: QB and DEF stay on) | 2026-12-27 | supporting | `scripts/dev/calibseason/base_calib.py:347` | A | yes | yes |
| `kdef_priors_job3`: K and DEF priors re-derived (job 3), on minus team_state.SIGMA and kdef.RECENT_WEEKS | 2026-12-28 | supporting | `scripts/dev/kdefpriors/kd_walk.py:354` | A | yes | yes |
| `qb_statline_job4`: QB stat-line priors (derived_qbstat: K_GAMES 3, K_DEF 12800, CAL_SEASONS 8, SEASON_WEIGHT (1,3,9), qb_rush K_SCR_DB 12) | 2026-12-28 | supporting | `scripts/dev/qbstat/walk.py:345` | A | yes | yes |
| `longer_history_window`: Adoption window from 2013 at QB, K and DEF (pooled only before 2021) | 2026-12-26 | supporting | `scripts/dev/longhist/rescore_run.py:96` | A | yes | yes |
| `wr_carry_over`: WR carry-over share (last season's games at 0.4 fading by game 25), shipped with the refitted RB H5 member | 2026-12-26 | supporting | `scripts/dev/wrcarry/score.py:108` | A | no | no (skip) |
| `share_split_wr_te`: Share split step on at WR/TE (FIELDS_VERSION 19), rebuilt with R4 | 2026-12-23 | supporting | `scripts/dev/splitr4/score.py:66` | A | no | no (skip) |
| `rb_split`: RB share split (re-scored 24-25 Dec on 3 seeds; RB files pushed to blend-train) | 2026-12-25 | supporting | `scripts/dev/splitr4/score.py:66` | A | no | no (skip) |
| `derived_r4_base`: Seven Base values (DERIVED_R4) at FIELDS_VERSION 19; TE leaves out two of them | 2026-12-23 | supporting | `scripts/dev/r4/cells.py:153` | A | no | no (skip) |
| `qb_context_rating`: qb_context rating (split prior, EPA split, form 6 games) | 2026-12-23 | supporting | `scripts/dev/qbpriors/cells.py:154` | A | no | no (skip) |
| `rain_x_targets`: Rain x expected targets at WR and TE (FIELDS_VERSION 18) | 2026-12-19 | supporting | `scripts/dev/rainx/rainx.py:227` | C | n/a | no (unaffected) |
| `derived_r1_blend_leans`: Blend leans DERIVED_R1 (RB/WR flat Base share 0.30, line max 0.10, high-line clip 0.05, WR QB-change recency 0.5) | 2026-12-23 | supporting | `scripts/dev/stage3/lean.py:268` | C | n/a | no (unaffected) |
| `later_ros_stack`: Season-average ROS stack (DERIVED_STACK) on Blend values | 2026-12-23 | supporting | `scripts/dev/rosstack/derive3.py:120-126` | C | n/a | no (unaffected) |
| `later_next_te`: Later-weeks TE cell 0.10 (DERIVED_NEXT) re-checked on Blend values | 2026-12-23 | supporting | `scripts/dev/nextw/derive.py:183` | C | n/a | no (unaffected) |
| `later_r1_flat`: Later weeks flat 0.30 Base share at RB and WR (R1_FLAT_POS), and the 26 Dec 'today's method + lean' | 2026-12-24 | supporting | `scripts/dev/blendrecheck/recheck_run.py:77-89` | C | n/a | no (unaffected) |
| `later_median_basis`: Later weeks: the lean applies to the median basis too | 2026-12-25 | supporting | `scripts/dev/latermedian/score.py:115-128` | C | n/a | no (unaffected) |
| `next_week_wr`: Next week's WR number from this week's model (version 21) | 2026-12-26 | supporting | `scripts/dev/futuremodel/score.py:250-267` | C | n/a | no (unaffected) |
| `line_estimate`: Later-week line estimate on for K, DEF and RB/WR/TE team volume | 2026-12-26 | supporting | `scripts/dev/lineest/score.py:198-212` | C | n/a | no (unaffected) |
| `key_role_returns_job5`: returns.LEAD and returns.INFLATED on with lam refit (RB 2021 guard) | 2026-12-29 | supporting | `scripts/dev/keyrole/a_returns.py:161-171` | C | n/a | no (unaffected) |
| `swap_close_r2`: Late-swap close-call ratio SWAP_CLOSE 0.9 (DERIVED_R2 small bars) | 2026-12-23 | decisive | `scripts/dev/r2/pairs.py:96` | D | n/a | no (unaffected) |
| `kicker_chance`: Kicker chance of playing | 2026-12-24 | supporting | `scripts/dev/qbkcalib/reg.py` | D | n/a | no (unaffected) |
| `qb_in_doubt_cut`: QB in-doubt cut 0.83 | 2026-12-24 | supporting | `scripts/dev/qbdoubt/run.py:686` | D | n/a | no (unaffected) |
| `key_mate_out_list`: key_mate_out as a folded WR/TE-first 'beats his number' list | 2026-12-24 | supporting | `scripts/dev/mategap/measure.py:174-186` | D | n/a | no (unaffected) |

Skipped class A entries and why:

- `wr_carry_over`: refit arm (blend walk-forward per seed): the paired off/on matrix and walk-forward dirs for every seed are not on disk; re-scoring needs a blend training-store rebuild (not allowed in this job). Pick-right was only supporting, so the outcome follows from the existing miss-size verdict (HOLDS if it passes protocol.verdict).
- `share_split_wr_te`: refit arm (blend walk-forward per seed): the paired off/on matrix and walk-forward dirs for every seed are not on disk; re-scoring needs a blend training-store rebuild (not allowed in this job). Pick-right was only supporting, so the outcome follows from the existing miss-size verdict (HOLDS if it passes protocol.verdict).
- `rb_split`: refit arm (blend walk-forward per seed): the paired off/on matrix and walk-forward dirs for every seed are not on disk; re-scoring needs a blend training-store rebuild (not allowed in this job). Pick-right was only supporting, so the outcome follows from the existing miss-size verdict (HOLDS if it passes protocol.verdict).
- `derived_r4_base`: inputs gone (/tmp/r4/s11); re-creating them is a Base model refit per constant, not allowed here. Pick-right was supporting, so the miss-size verdict decides.
- `qb_context_rating`: inputs gone (/tmp/qbpriors); a refit is not allowed here. Pick-right was rates only and supporting.

Verdicts that held a value off on pick-right (outside the registered primary, which covers adoptions; listed so the owner can see them):

- `reports/research_kdef_priors.md:12-18`: `K_SEASONS`, `K_LONG_PRIOR`, `K_BUCKET_D` stand because "close-pair pick-right clearly worse" (z -1.10, -1.39, -1.94); scorer `scripts/dev/kdefpriors/kd_walk.py:354`, class A.
- `reports/research_calib_season.md:20`: `own_model.CALIB_EDGES` QB stands on close-pair pick-right z -2.08 (miss size +0.34%, small win); scorer `scripts/dev/calibseason/base_calib.py:347`, class A.
- `reports/research_key_role.md:72`: `returns.WINDOW` (pick-right z -1.84) and `own_model.TREND.pass_rate` (pick-right z -1.67, 2026 z -3.4) stand; scorer `scripts/dev/keyrole/b_score.py:184`, not classified in this pass.

## Coverage: every owner decision line

Every line of `reports/owner_decisions.jsonl` (the worktree's and origin/main's copies are identical, 99 lines), with where it went. The job 7 delivery-table answer ("Switch on anyway", 29 Dec) is not a line yet; it is `delivery_table_job7`.

| Line | Date | Decision | Re-check |
|---|---|---|---|
| 1 | 2026-12-05 | Fable for work that needs it (research, model design); Opus for the rest; checkpoints f... | not a switch-on or adoption (process, rule, display or stays off) |
| 2 | 2026-12-08 | Blend training and model-training work run on Fable, not Opus | not a switch-on or adoption (process, rule, display or stays off) |
| 3 | 2026-12-08 | the 8 Dec model split stands (chores on the cheaper model, model research and its revie... | not a switch-on or adoption (process, rule, display or stays off) |
| 4 | 2026-12-16 | DEF eliminated-team late-season input on; re-score once 2026 Weeks 13-17 are graded | no pick-right figure in its case |
| 5 | 2026-12-16 | strong wind (15+) for QB and DEF stays off | not a switch-on or adoption (process, rule, display or stays off) |
| 6 | 2026-12-16 | WR median shift by level on (PR 104); full check after 4 graded weeks | no pick-right figure in its case |
| 7 | 2026-12-16 | high-line lift for RB/TE on teams implied for 25+ built (weekly training changed, full ... | no pick-right figure in its case |
| 8 | 2026-12-16 | rain: RB layer wired off; rain becomes a Blend input | not a switch-on or adoption (process, rule, display or stays off) |
| 9 | 2026-12-17 | no rival-demand pricing; the K/DEF step states its real contest odds; ledger records pl... | not a switch-on or adoption (process, rule, display or stays off) |
| 10 | 2026-12-17 | a K/DEF switch bids its row's own bid rule (capped at 40% of FAAB), never just over riv... | not a switch-on or adoption (process, rule, display or stays off) |
| 11 | 2026-12-17 | block moves count this week's opponent only | not a switch-on or adoption (process, rule, display or stays off) |
| 12 | 2026-12-18 | RB key-mate-out lift stays OFF; the first-games gap goes into the red-zone weight job | not a switch-on or adoption (process, rule, display or stays off) |
| 13 | 2026-12-19 | rain x expected targets on at WR and TE (FIELDS_VERSION 18) | inventory: rain_x_targets |
| 14 | 2026-12-21 | keeper last-6 share stays off; decide at the off-season refit | not a switch-on or adoption (process, rule, display or stays off) |
| 15 | 2026-12-22 | the WR starter weight is graded on top-36 WRs' error and pick-right, and may not make a... | not a switch-on or adoption (process, rule, display or stays off); stage 2 derived weight 1 (no change), the 5x weight stays off |
| 16 | 2026-12-22 | derivation stages run in order; the owner is asked only for adopt, an owner's rule, or ... | not a switch-on or adoption (process, rule, display or stays off) |
| 17 | 2026-12-22 | WR level shift switched off after its full check | a switch-off (WR level shift), outside the re-check's scope |
| 18 | 2026-12-22 | late-swap cost stays 1 point | not a switch-on or adoption (process, rule, display or stays off) |
| 19 | 2026-12-22 | reshape bar stays 0.5 | not a switch-on or adoption (process, rule, display or stays off) |
| 20 | 2026-12-23 | empty-spot bid rung at the 75th | no pick-right figure in its case |
| 21 | 2026-12-23 | playoff weight becomes a per-team weight (off-season build); TUNED stays off meanwhile | not a switch-on or adoption (process, rule, display or stays off) |
| 22 | 2026-12-23 | team weight flat for regular weeks, playoff weeks keep bracket shares, ledger logs per-... | no pick-right figure in its case |
| 23 | 2026-12-23 | Waivers lists rows worth 1.0+ a week plus the plan's own claim from 0.5 | no pick-right figure in its case |
| 24 | 2026-12-23 | Blend leans on: RB/WR flat Base share 0.30 with line max 0.10; high-line clip 0.05; WR ... | inventory: derived_r1_blend_leans |
| 25 | 2026-12-23 | small bars on: STREAM_GAIN 1.875, KDEF_KEEP 0, SWAP_CLOSE 0.9, FA_EDGE landing rule, NO... | inventory: swap_close_r2 (SWAP_CLOSE only; the other five bars: no pick-right figure in its case) |
| 26 | 2026-12-23 | bid level: the 75th stays until a replay with reacting rivals | not a switch-on or adoption (process, rule, display or stays off) |
| 27 | 2026-12-23 | ladder hedge 0.35 on; ledger logs bids; re-read after 4 graded weeks of next season | no pick-right figure in its case |
| 28 | 2026-12-23 | league odds derived settings on: TAU 30, BLEND 0.125, card draw through Week 12 | no pick-right figure in its case |
| 29 | 2026-12-23 | keeper in-season spread on (chance only); POSSIBLE_P stays 0.25 at that point | no pick-right figure in its case |
| 30 | 2026-12-23 | keeper projection correction on (+12.5 under replacement, capped); possible-keeper cut ... | no pick-right figure in its case |
| 31 | 2026-12-23 | keeper carry-over games term goes on if POSSIBLE_P 0.35 holds on the re-check | no pick-right figure in its case |
| 32 | 2026-12-23 | share split step on at WR/TE (FIELDS_VERSION 19); RB checked on 3 seeds | inventory: share_split_wr_te |
| 33 | 2026-12-23 | seven Base values added at FIELDS_VERSION 19; WR starter weight 5x stays off | inventory: derived_r4_base |
| 34 | 2026-12-23 | TE leaves out R4's two values that cost accuracy | inventory: derived_r4_base |
| 35 | 2026-12-23 | drop floor REPL_RANK 4 -> 1 goes on (K/DEF too) if a season replay of adds/drops holds | no pick-right figure in its case |
| 36 | 2026-12-23 | block moves FULL_GAIN 112 for skill players; QB keeps 2 | no pick-right figure in its case |
| 37 | 2026-12-23 | good-stash INHERIT on (RB 0.99, WR 0.64, TE 0.33; display only) | no pick-right figure in its case |
| 38 | 2026-12-23 | availability cuts stay off; the chance of playing is refitted first, then the cuts re-d... | not a switch-on or adoption (process, rule, display or stays off) |
| 39 | 2026-12-23 | recalibrated chance plus a plays-hurt discount, judged together, back as one switch | not a switch-on or adoption (process, rule, display or stays off) |
| 40 | 2026-12-23 | play-chance pair on after an independent Opus review (PR 128) | no pick-right figure in its case |
| 41 | 2026-12-23 | no spare auto-sub fold | not a switch-on or adoption (process, rule, display or stays off) |
| 42 | 2026-12-23 | sim settings re-derived on the pair on (spread per position, lineup_dnp_factor 0.23, co... | no pick-right figure in its case |
| 43 | 2026-12-23 | qb_context rating switched on (split prior, EPA split, form 6 games) | inventory: qb_context_rating |
| 44 | 2026-12-23 | later-weeks TE cell (0.10) re-checked on Blend values; on if it holds | inventory: later_next_te |
| 45 | 2026-12-23 | season-average ROS stack re-checked on Blend values with the TE weight; both on in one ... | inventory: later_ros_stack |
| 46 | 2026-12-23 | stash for next week built with bars 3.0 / 6.0 | no pick-right figure in its case |
| 47 | 2026-12-23 | sell advice when out of the race, under 10% (regular season only) | not a switch-on or adoption (process, rule, display or stays off) |
| 48 | 2026-12-23 | the chief of staff merges PRs once CI is green | not a switch-on or adoption (process, rule, display or stays off) |
| 49 | 2026-12-23 | while waiting on the owner (until 31 Dec 2026), start the next Fable research job | not a switch-on or adoption (process, rule, display or stays off) |
| 50 | 2026-12-24 | projects run as PM plan, fresh workers, PM review (pm-round.js) | not a switch-on or adoption (process, rule, display or stays off) |
| 51 | 2026-12-24 | chief of staff reviews each PM report and re-runs the project with feedback, at most 3 ... | not a switch-on or adoption (process, rule, display or stays off) |
| 52 | 2026-12-24 | card ranges on at all five positions | no pick-right figure in its case |
| 53 | 2026-12-24 | kicker chance of playing on | inventory: kicker_chance |
| 54 | 2026-12-24 | QB in-doubt cut on at 0.83; full check after 4 graded weeks | inventory: qb_in_doubt_cut |
| 55 | 2026-12-24 | later weeks flat 0.30 Base share on at WR | inventory: later_r1_flat |
| 56 | 2026-12-24 | later weeks flat Base share on at RB and WR | inventory: later_r1_flat |
| 57 | 2026-12-24 | 2026 is one season among the others; any one season blocks only when clearly worse | not a switch-on or adoption (process, rule, display or stays off) |
| 58 | 2026-12-24 | re-score every past verdict that failed only on 2026; each switch-on comes back to the ... | not a switch-on or adoption (process, rule, display or stays off) |
| 59 | 2026-12-24 | QB leaves the hurt-family served positions at the refit | no pick-right figure in its case |
| 60 | 2026-12-24 | QBs read the standard Out curve this week and next; kickers unchanged | no pick-right figure in its case |
| 61 | 2026-12-24 | key_mate_out becomes a folded, WR/TE-first list worded as likely to beat his number, ne... | inventory: key_mate_out_list |
| 62 | 2026-12-25 | one season clearly worse is remembered with a guard, not a veto | not a switch-on or adoption (process, rule, display or stays off) |
| 63 | 2026-12-25 | QB hurt-family chance back on with a case-count guard (min 6 cases) | no pick-right figure in its case |
| 64 | 2026-12-25 | later weeks: the lean applies to the median basis too | inventory: later_median_basis |
| 65 | 2026-12-25 | season guard: a change whose season so far is clearly worse (z below -2 after 6 graded ... | not a switch-on or adoption (process, rule, display or stays off) |
| 66 | 2026-12-25 | WR recent-targets input stays off; more recent weight tested | not a switch-on or adoption (process, rule, display or stays off) |
| 67 | 2026-12-25 | seasons count equally in adoption scoring | not a switch-on or adoption (process, rule, display or stays off) |
| 68 | 2026-12-25 | seasons before 2021 add precision but can never block alone | not a switch-on or adoption (process, rule, display or stays off) |
| 69 | 2026-12-25 | the six-season cut is lifted behind a switch so 2020 fades at 0.7 | no pick-right figure in its case |
| 70 | 2026-12-25 | RB push: the 26 files go to blend-train once PR 138 merges, then one forced train_blend... | inventory: rb_split |
| 71 | 2026-12-25 | guard push: the 23 one-off files go to blend-train once the guard PR merges | not a switch-on or adoption (process, rule, display or stays off) |
| 72 | 2026-12-26 | future weeks keep today's method with the 30% lean, plus two registered tests | inventory: later_r1_flat |
| 73 | 2026-12-26 | wider adoption window (from 2013) at QB, K and DEF only; the 25 Dec answer turns ramp_c... | inventory: longer_history_window |
| 74 | 2026-12-26 | WR carry-over share on; the blend-train push for this WR rebuild is approved once its P... | inventory: wr_carry_over |
| 75 | 2026-12-26 | a kicked-off player is never an auto-sub | not a switch-on or adoption (process, rule, display or stays off) |
| 76 | 2026-12-26 | build the decisions file, the fresh checker before the PM review and resume-not-replan ... | not a switch-on or adoption (process, rule, display or stays off) |
| 77 | 2026-12-26 | when the Fable limit is hit, Fable steps carry on on Opus instead of stopping | not a switch-on or adoption (process, rule, display or stays off) |
| 78 | 2026-12-26 | CLAUDE.md is split so each agent loads only the parts its job needs; rules unchanged | not a switch-on or adoption (process, rule, display or stays off) |
| 79 | 2026-12-26 | arxiv.org, cdn.openai.com, google.github.io allowed for research | not a switch-on or adoption (process, rule, display or stays off) |
| 80 | 2026-12-26 | WR carry-over switch-on ships with the refitted RB H5 member (RB moves up to 0.05 points) | inventory: wr_carry_over |
| 81 | 2026-12-26 | next week's WR number from this week's model: re-run on top of version 21 after the WR ... | inventory: next_week_wr |
| 82 | 2026-12-26 | build a frame for the live readers of the later-week line estimate (K and DEF later wee... | not a switch-on or adoption (process, rule, display or stays off) |
| 83 | 2026-12-26 | the planner and the matchup odds assume no auto-sub was set in Sleeper earlier: a bench... | not a switch-on or adoption (process, rule, display or stays off) |
| 84 | 2026-12-26 | switch the later-week line estimate on for K, DEF and RB/WR/TE team volume (data/line_e... | inventory: line_estimate |
| 85 | 2026-12-26 | RB return points in the RB rank member stay off (top-24 floor missed, z -1.08); re-test... | not a switch-on or adoption (process, rule, display or stays off) |
| 86 | 2026-12-26 | rules files keep narrow paths: lists; CLAUDE.md pointers and every brief name the rules... | not a switch-on or adoption (process, rule, display or stays off) |
| 87 | 2026-12-27 | Status asked; derivation stages continue one at a time from reports/constants_status.md... | not a switch-on or adoption (process, rule, display or stays off) |
| 88 | 2026-12-27 | derived_calib on: sim.fit season weights d 0.9 (with refit), own_model.RIDGE QB 1000 an... | inventory: derived_calib_ridge |
| 89 | 2026-12-27 | Three seeds by default for retrained arms; PR-ready check (gate both modes, docs_check,... | not a switch-on or adoption (process, rule, display or stays off) |
| 90 | 2026-12-27 | Display gates (effect chips 3%, named teammate 10%, list lengths) are the owner's call;... | not a switch-on or adoption (process, rule, display or stays off) |
| 91 | 2026-12-28 | Range season weights (0.9 a season) on for the card range only; win and league odds kee... | inventory: derived_calib_ridge (QB/DEF stay-on re-check); the card-range season weights: no pick-right figure in its case |
| 92 | 2026-12-28 | Switch on job 3's derived K/DEF priors except team_state.SIGMA 10 and kdef.RECENT_WEEKS... | inventory: kdef_priors_job3 |
| 93 | 2026-12-28 | Switch on scripts/derived_qbstat.py: qb_proj K_GAMES 3, K_DEF 12800, CAL_SEASONS 8, SEA... | inventory: qb_statline_job4 |
| 94 | 2026-12-28 | Every number shown in more than one place reads one field computed once per build; team... | not a switch-on or adoption (process, rule, display or stays off) |
| 95 | 2026-12-28 | Team totals = scored + unplayed starters' projections, one value shown everywhere | not a switch-on or adoption (process, rule, display or stays off) |
| 96 | 2026-12-28 | Main-page 'may have failed' warning removed; How this works opens with a build status: ... | not a switch-on or adoption (process, rule, display or stays off) |
| 97 | 2026-12-29 | Build status: a late regular build counts as behind | not a switch-on or adoption (process, rule, display or stays off) |
| 98 | 2026-12-29 | Merge PR 164, push its 30 version-22 files to blend-train, run train_blend.yml once | not a switch-on or adoption (process, rule, display or stays off) |
| 99 | 2026-12-29 | Job 5: returns.LEAD and returns.INFLATED on with lam refit and an RB 2021 season guard;... | inventory: key_role_returns_job5 |

## Re-scored on identical pairs

(Task 3: each re-scorable entry with `protocol.pick_right`, control close band 3.0 points unless the original registered another, team-game clustered SE, seasons 2021-26 at equal weight; outcome HOLDS / SUPPORT LOST / FLIP; flips go to the owner, no switch changes.)

