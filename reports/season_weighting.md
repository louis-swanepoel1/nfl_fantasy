# Season weighting: how much should older seasons count?

Owner, 25 Dec 2026: "Yes, older seasons should count less. Research how much. Remember the Nfl is old, we've been
looking only at a small portion". Earlier that day: "I don't want a season that old to make a input get rejected. I
believe recent targets matter."

Research only. Nothing live changed: `scripts/protocol.py` still pools the six seasons equally.
Pre-registered before any score: `reports/registry/season_weighting.jsonl` (commit 0721cc5a).
Numbers: `reports/season_weighting_q1.json`. Rerun: `python3 scripts/dev/seasonwt/forward.py` (about 15 seconds).

## Question 1: the weight in the adoption score

**Short answer.** On our own record of tests, the data does not show that older seasons should count less when
we decide whether to adopt a change. The measured weight is **1.05 a season: a season one year
back counts about the same as the latest** (105%, so if anything a touch more). It cannot be told apart from
equal weights. A discount as steep as 0.7 a season is outside the 90% interval and inside the 95% one, and on
every measure here it does slightly worse than equal, never better. So no change to the pooling is proposed from
this pool. This is "not separable from equal on this pool", not "no change needed": the interval is wide.

Two things to keep in mind. First, this pool only holds 2021 to 2026, so "old" here means at most four years.
It says nothing about 2012 to 2019; that is question 2. Second, the pool measures miss size only. It holds no
pick-right on close pairs.

### 1. The derived weight

How it was measured: 873 recorded changes (167 ideas), each with
its gain in every season 2021 to 2026. Standing at the end of each season from 2022 to 2025, we scored each change
on the seasons seen so far with weight d per year of age, adopted what cleared the small-win bar, and counted the
gain those adoptions made in the next season. The best d is the one whose adoptions gained most next season.

| Reading | d | What it means |
|---|---|---|
| Nested walk-forward, for 2026 (picked on targets 2023-25) | 1.05 | each season picked only on earlier targets: 2024 1.4, 2025 1, 2026 1.05 |
| Nested walk-forward, for 2027 (picked on 2023-26) | 1.05 | the value this method would hand to 2027 |
| Pooled optimum, four targets | 1.05 | 90% interval 0.75 to 1.45; 95% interval 0.6 to 1.5 |
| Plateau centre | 1.05 | the curve is flat only right at the top; see the table below |

- **Equal weights (1.0): inside** both intervals. In the bootstrap the best d was above 1 in
  80% of resamples, exactly 1 in 11%, below 1 in 10%.
- **0.7 a season (the "policy" option already in protocol.py): outside the 90% interval, inside the 95% one.**
- **One line:** at the derived value a season 1, 2, 3, 4 years back counts 105%, 110%, 116%, 122% of the latest. At
  0.7 it would count 70%, 49%, 34%, 24%.
- **The registered test for proposing a change fails.** The nested pick against equal weights over targets
  2024-26: z -0.17 (it needed +2). By target: 2024 z -0.85, 2025 identical to equal,
  2026 z +1.02. No target season clearly worse. **Not separable from equal on this pool.**
- The gap between 1.05 and 1.0 is a handful of adoptions out of 167 (1 SE). Read 1.05 as "equal", not as "older
  counts more".

What each weight would have adopted (small-win bar; "captured" is next-season gain per idea and season, in
thousandths of a percent of the error, against equal weights):

| d | Adoptions | Their next-season gain | Share that gained | Clearly worse next season | Captured vs equal | SE |
|---|---|---|---|---|---|---|
| 0 | 90 | +0.435% | 67% | 3 | -12.49 | 7.49 |
| 0.3 | 111 | +0.507% | 74% | 3 | -7.68 | 4.93 |
| 0.5 | 132 | +0.537% | 76% | 4 | -3.28 | 2.05 |
| 0.7 | 150 | +0.537% | 79% | 5 | -2.47 | 1.83 |
| 0.8 | 155 | +0.532% | 81% | 5 | -2.56 | 1.72 |
| 0.9 | 159 | +0.529% | 82% | 5 | -2.44 | 1.66 |
| 0.95 | 161 | +0.536% | 83% | 4 | -1.74 | 1.56 |
| 1 | 165 | +0.541% | 83% | 4 | +0.00 | 0.00 |
| 1.05 | 167 | +0.537% | 83% | 4 | +0.10 | 0.10 |
| 1.1 | 169 | +0.522% | 82% | 4 | -0.37 | 0.31 |
| 1.2 | 170 | +0.518% | 83% | 4 | -0.47 | 0.37 |
| 1.3 | 174 | +0.502% | 81% | 4 | -0.62 | 0.50 |

In plain terms: at 0.7 the rule adopts 150 changes instead of 165. The ones it adds or keeps gain the same per
change next season (+0.537% against +0.541%), so it simply holds 90% of the total gain. Reading only the latest
season (d = 0) adopts 90 and each gains less (+0.435%): one season alone is mostly noise.

Why the answer is not "discount": how well one season's result for a change predicts another season's does not
fade with distance in this pool. Seasons 1, 2, 3, 4, 5 apart correlate 0.36, 0.37, 0.42, 0.41, 0.34 (SE about 0.10).
A season four years back tells us as much about next season as last season does, so dropping it only loses data.

### 2. What a different weight would have changed on the recorded verdicts

Every recorded verdict with per-season numbers was re-scored through `protocol.verdict` with 2026 at full weight
and each earlier season at d per year. Only the pooled score is weighted; the season count and the "clearly worse"
block are not (as registered). "In" = adopted with the weight, not with equal weights. "Out" = the reverse.

**The WR recent-targets input (last-4 target share x the team's expected targets) stays off at every weight
tested.** The reason is the 2022 block (z -2.4 recorded, -3.0 on the re-read), which no pooling weight touches.
What the weight does change is its overall score:

| Pooled z of the WR recent-targets input | Equal | 1.05 (derived) | 0.9 | 0.7 | 0.5 |
|---|---|---|---|---|---|
| Recorded 16 Dec, real SEs (gain and z saved in wr_fix_20261216.json) | -1.00 | -1.11 | -0.73 | -0.16 | +0.12 |
| Re-read 24 Dec (z +0.8, -3.0, -0.5, +0.6, +0.5, -0.7; SEs not saved, equal SE assumed) | -0.94 | -0.98 | -0.84 | -0.58 | -0.45 |

- 2022 holds 17% of the score with equal weights, 8% at 0.7.
- Under tonight's one-bad-season rule (passes everything else, exactly one clearly worse season, adopt with a
  guard) the "everything else" is an overall z of -1 or better. On the recorded numbers the overall z with
  equal weights is -1.0002, exactly on the line (`protocol.pooled` rounds it to -1.00, which passes; unrounded it
  misses), and it is clearly met at 0.9 and below. So **a discount of 0.9 or steeper would let it in under
  that rule with room to spare; at the weight the data derives (about equal) it sits on the line or below it.** The re-read's own SEs were not saved (its
  overall z with real SEs was -1.30 to -1.44); a firm answer for the re-read needs that run saved by season.
- Honest size of it: no season is clearly better either, and the input moves a top-36 WR by about 0.01 points.

The other verdicts (counts of flips against equal weights):

| Source | Scored | Adopted at equal | At 1.05 | At 0.7 | At 0.75 (90% low) | At 0.6 (95% low) | At 1.45 (90% high) | At 1.5 (95% high) |
|---|---|---|---|---|---|---|---|---|
| The 873 recorded changes, 2-SE and small-win paths | 873 | 61 | 0 in, 1 out | 7 in, 16 out | 7 in, 13 out | 7 in, 23 out | 5 in, 20 out | 6 in, 21 out |
| Registry rows with a decision and per-season numbers | 24 | 15 | 0 | 1 in, 0 out | 0 | 2 in, 0 out | 0 | 0 |
| One-season-blocks inventory (z only, equal SE assumed) | 10 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |

- **At the derived 1.05: one flip.** Out: WR ret: inj x role (z 2.11).
- **At 0.7, in (7):** RB -injury_news (z 1.89); RB -qb_quality_inputs (z 1.47); WR -expert_preseason (z 1.22); WR ret: inj x role, noinj x role (z 1.99); K combo: li + skill (z 1.13); K combo: implied hinges 20/24 (z 1.69); K combo: implied squared + skill + expected tries (z 1.44).
- **At 0.7, out (16):** RB rb_esh (z 2.11); TE ecr_ros (z 2.31); TE ecr_wk_ros (z 2.69); TE ngs_yacoe (z 2.25); TE on_adopted ngs_yacoe (z 2.18); RB passdown: third-down share (z 2.36); RB ecr: expert share of backfield (z 2.2); RB ecr: weekly + ROS share (z 2.1); RB ecr: share + RB1 drop (z 2.06); RB spikes2: jumps, not returners (z 2.33); RB spikes2: jumps + last snaps, not returners (z 2.19); RB spikes2: jumps (not returners) + third down (z 2.14); RB combo: share + jumps + third down (z 2.77); RB combo: share + gap + jumps (z 2.33); TE ramp: flag + games since (z 2.04); TE offsets interp (z 2.1).
- **At 0.7, registry rows:** in: qb_lean_delta / nested_wr_te (sound path; overall z -1.42 to -0.95). Three keep
  their verdict but drop from "small win" to the sound path: wr_base_no_rz / drop_rz_gl (z 2.04 to 1.35),
  later_r1_flat_rbwr (3.54 to 1.48), wr_level_shift_table_off (2.16 to 1.03).
- At 0.6 a second registry row comes in; at 1.45 and 1.5 the flips are mostly small wins going out. The full list
  at every weight, by name, is in `recorded_verdict_flips.pool_flips` of the JSON (55 changes flip at some weight).
- A leading "-" in a name is a removal test recorded with its sign flipped (the input being worth keeping).
- Not scored, per-season numbers not saved: 10 of the 20 inventory items
  (te_share_window_part_n2, triggered_recency_te, wr_weekly_rank_member, later_weeks_rb_1dec, te_conditional_shares, trigger_recent_w_derived, wr_player_effect_pe30_lt8, replay_nine_latest_season, te_own_model_switch_nov, def_gone_linemen) and the two qb_in_doubt_cut rows (no 2026 evidence).
- On the mechanical sound bar (overall z -1 or better, no judgement replayed) 0.7 moves 49 of the 873 in and
  19 out. Counts only: that bar adopts most of the pool, so the names say little.

### 3. The other shapes and bars

Other ways of counting older seasons less, same events, small-win bar (captured in thousandths of a percent):

| Shape | Adoptions | Their next-season gain | Captured vs equal | SE | z |
|---|---|---|---|---|---|
| Equal weights (today, the control) | 165 | +0.541% | 0 | 0 | |
| Geometric 1.05 (the pooled optimum) | 167 | +0.537% | +0.10 | 0.10 | +1.0 |
| Geometric 0.7 (the policy option) | 150 | +0.537% | -2.47 | 1.83 | -1.3 |
| Geometric 0.5 | 132 | +0.537% | -3.28 | 2.05 | -1.6 |
| Latest three seasons equal, older 0 | 142 | +0.564% | -1.14 | 0.92 | -1.2 |
| Latest two seasons equal, older 0 | 119 | +0.492% | -7.92 | 5.00 | -1.6 |
| Linear fade | 140 | +0.555% | -2.68 | 1.90 | -1.4 |
| Latest season only | 90 | +0.435% | -12.49 | 7.49 | -1.7 |

Every discounting shape is below equal, by 1.2 to 1.7 SE. None is clearly worse; none is better.

The same search on the other bars and measures:

| Bar or measure | Best d | 90% interval | 95% interval | Plateau | Nested for 2026 / 2027 | Nested z vs equal | 0.7 vs equal (SE) |
|---|---|---|---|---|---|---|---|
| Small-win bar (the primary) | 1.05 | 0.75 to 1.45 | 0.6 to 1.5 | 1.05 | 1.05 / 1.05 | -0.17 | -2.47 (1.83) |
| 2-SE bar | 1 | 0.85 to 1.4 | 0.4 to 1.4 | 1.15 | 1 / 1 | -0.41 | -2.23 (1.60) |
| Mechanical sound bar | 0.95 | 0.4 to 1.35 | 0.4 to 1.45 | 0.8 | 0.8 / 0.95 | -0.64 | -0.97 (1.27) |

- **Rank correlation** between the weighted score and next season's result: best at d 0.9 (90% interval
  0.4 to 1.3); 0.200 at equal, 0.198 at 0.7, 0.147 latest season only. On events with a score of 1 SE or
  more: best at 0.7 (90% 0.7 to 1.3); 0.343 at 0.7 against 0.335 at equal (difference 0.4 SE).
- **Sign agreement** (score and next season point the same way): 55.9% at equal, 53.9% at 0.7, 52.6% latest season
  only. Among scores of 2 SE or more: 79.1%, 77.3%, 67.3%.
- **Prediction error** (how far the weighted gain was from next season's gain): the registered form cannot be read.
  One idea (an RB NGS input whose 2021 season is recorded as -484%) is 99.99% of the sum. A capped form was
  registered after seeing that (post hoc, never deciding). It gives best d 0.85 over all changes (95% interval
  0.7 to 1; equal on the edge), and over the 43 ideas with a real six-season effect best d 0 (95% interval 0 to
  0.6; 0.7 beats equal by 2.6 SE). **This is the one result that leans the owner's way:** for changes that are
  real, the SIZE of the effect next season is forecast better from recent seasons. It is post hoc, and those ideas
  were picked on all six seasons, the targets included, so it is a lead to test, not a finding. It bears on how
  much gain to book for an adopted change, not on whether to adopt it.

By position (small-win bar; a cell keeps its own d only if 2 SE from the pooled value; under 30 ideas is thin):

| Cell | Ideas | Best d | 95% interval | Captured vs equal at best (SE) | Difference from pooled d (SE) | Reads |
|---|---|---|---|---|---|---|
| QB | 12 | 1.05 and up | 1.5 to 2 | +1.33 (1.33) | +0.95 (0.22) | borrows the pooled value (thin: under 30 ideas) |
| RB | 38 | 1.5 | 0 to 2.25 | +0.87 (0.94) | +0.45 (0.57) | the pooled value (not 2 SE apart) |
| WR | 41 | 0.75 | 0.35 to 0.95 | +2.45 (2.33) | -0.30 (0.24) | the pooled value (not 2 SE apart) |
| TE | 40 | 1 | 0.3 to 1.35 | +0.00 (0.00) | -0.05 (0.22) | the pooled value (not 2 SE apart) |
| K | 15 | flat | 1.5 to 1.65 | +0.00 (0.00) | +0.60 (0.17) | flat: no weight changes what is adopted; borrows the pooled value (thin: under 30 ideas) |
| DEF | 21 | flat | 1.5 to 1.5 | +0.00 (0.00) | +0.45 (0.16) | flat: no weight changes what is adopted; borrows the pooled value (thin: under 30 ideas) |
| skill RB/WR/TE | 119 | 1.05 | 0.5 to 1.35 | +0.01 (0.01) | +0.00 (0.10) | the pooled value (not 2 SE apart) |
| rest QB/K/DEF | 48 | 1.05 and up | 1.5 to 2 | +0.33 (0.33) | +0.95 (0.20) | its own d |

- Where the best d reads "and up" or "flat", many weights tie and the interval shown is the middle of that tie,
  not information.
- **WR is the one position that leans to a discount: 0.75, with equal outside its interval.** But its gain over
  equal is 1 SE, its nested z is +0.9, and it is 1.2 SE from the pooled value, so by the registered test it reads
  the pooled value. Worth re-testing when the pool has another season.
- QB, K and DEF together lean the other way (older seasons count more) and pass the registered 2-SE difference
  test, but on a gain of 1 SE from QB alone (12 ideas); K and DEF are flat. Nothing is proposed from that.

### 4. Rule-change breaks

Did the 2023 clock change or the 2024 kickoff rule make earlier seasons a different game for our tests? For each
group, the correlation of a change's per-season result across the boundary / inside the seasons before / inside the
seasons after. A break needs "across" more than 2 SE below both sides.

| Group | Ideas | 2022/23 (clock): across / before / after | 2023/24 (kickoff): across / before / after | Break |
|---|---|---|---|---|
| all | 167 | 0.39 / 0.37 / 0.36 | 0.39 / 0.38 / 0.35 | no |
| QB | 12 | 0.11 / -0.69 / 0.09 | 0.18 / -0.22 / -0.08 | no |
| RB | 38 | 0.52 / 0.54 / 0.43 | 0.48 / 0.53 / 0.44 | no |
| WR | 41 | 0.52 / 0.48 / 0.48 | 0.50 / 0.53 / 0.46 | no |
| TE | 40 | 0.32 / 0.54 / 0.33 | 0.34 / 0.30 / 0.36 | no |
| K | 15 | 0.19 / -0.30 / 0.22 | 0.25 / 0.04 / 0.09 | no |
| DEF | 21 | 0.06 / -0.40 / 0.29 | 0.19 / -0.15 / 0.21 | no |
| skill RB/WR/TE | 119 | 0.45 / 0.51 / 0.41 | 0.44 / 0.46 / 0.41 | no |
| K+DEF (2024 kickoff rule) | 36 | 0.12 / -0.39 / 0.20 | 0.17 / -0.07 / 0.13 | no |
| named kick/return inputs | 25 | 0.48 / 0.42 / 0.48 | 0.50 / 0.40 / 0.48 | no |

- **No break at either rule change in any group,** K, DEF and the 80 changes named for kicks or returns included.
  K, DEF and QB are thin (under 30 ideas) and their 2021 and 2022 results disagree with each other, which is noise
  inside the "before" side, not a break.
- Using only seasons since 2023 (targets 2025-26): 51 adoptions against 81, captured -3.82 (z -1.2).
  Only since 2024 (target 2026): 29 against 42, captured -11.94 (z -1.0). Cutting the old seasons off is
  not better than keeping them.

### 5. Limits

- **Miss size only.** The pool holds MAE gains, no pick-right on close pairs. Pick-right is judged in question 2.
- **Mostly null changes.** Most of the 873 do nothing, so most of the signal is "average more seasons to beat the
  noise". For the minority that are real, drift may still matter (the capped prediction-error lead above).
- **Four targets, 167 ideas.** The interval for d runs from 0.6 to 1.5. The 2023 target sees only two seasons, so
  weights barely matter there; the 2026 target sees five.
- **Ages 0 to 4 only.** Nothing here measures how a season 7 or 14 years back should count.
- **The registry's own rows could not be pooled:** 26 rows with per-season numbers from 19 ideas, in mixed
  units. They are re-scored one by one in section 2. Saving per-season gain and SE on every registry result
  would make this pool grow by itself.
- **Choices fixed in the script before any score** (the registration left them open): ties go to the middle of the
  tied values; the nested z redoes the pick inside each resample; intervals are read outward on the 0.05 grid.

### Registry, idea `season_weight_adoption`

Full specs and results: `python3 -c "import sys; sys.path.insert(0,'scripts'); import protocol as P; print(P.registry_table('reports/registry/season_weighting.jsonl'))"`.

| Variant | Role | Registered | Result |
|---|---|---|---|
| decay_captured_gain | primary | 2026-12-25T21:25 | d = 1.05 (nested for 2026 1.05, for 2027 1.05; plateau 1.05); 90% 0.75 to 1.45, 95% 0.6 to 1.5; nested z -0.17: not separable from equal, nothing proposed |
| control_equal | diagnostic | 2026-12-25T21:25 | exactly 0; 118 adoptions / +0.718 and 165 / +0.540 reproduced, same events |
| rank_correlation | diagnostic | 2026-12-25T21:25 | best d 0.9 (90% 0.4 to 1.3); strong events 0.7 |
| sign_agreement | diagnostic | 2026-12-25T21:25 | 55.9% at equal, 53.9% at 0.7, 52.6% latest season only |
| prediction_error | diagnostic | 2026-12-25T21:25 | not usable: one idea with a broken 2021 season is 99.99% of the sum |
| bar_2se | diagnostic | 2026-12-25T21:25 | d = 1; 95% 0.4 to 1.4; nested z -0.41 |
| bar_sound | diagnostic | 2026-12-25T21:25 | d = 0.95, plateau 0.8; 95% 0.4 to 1.45; nested z -0.64 |
| shape_last3_equal | diagnostic | 2026-12-25T21:25 | z -1.2 against equal |
| shape_last2_equal | diagnostic | 2026-12-25T21:25 | z -1.6 against equal |
| shape_linear | diagnostic | 2026-12-25T21:25 | z -1.4 against equal |
| by_position | diagnostic | 2026-12-25T21:25 | WR 0.75, TE 1.0, RB 1.5, QB 1.05 and up; K and DEF flat; no position keeps its own d (QB, K, DEF thin) |
| registry_pool | diagnostic | 2026-12-25T21:25 | not scored: 26 rows with per-season numbers from 19 ideas, mixed units |
| rule_change_breaks | diagnostic | 2026-12-25T21:25 | no break at 2022/23 or 2023/24 in any group; since-2023 z -1.2, since-2024 z -1.0 against all seasons |
| recorded_verdict_flips | diagnostic | 2026-12-25T21:25 | at 1.05: 1 out; at 0.7: 7 in, 16 out of 873, 1 registry row in; WR recent targets stays off at every weight (2022 blocks) |
| prediction_error_capped | diagnostic | 2026-12-25T21:34 | post hoc. All changes: best d 0.85 (95% 0.7 to 1); real effects: 0 (95% 0 to 0.6) |

<!-- Q2 follows -->
