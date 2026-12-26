# Season weighting: how much should older seasons count?

Owner, 25 Dec 2026: "Yes, older seasons should count less. Research how much. Remember the Nfl is old, we've been
looking only at a small portion". Earlier that day: "I don't want a season that old to make a input get rejected. I
believe recent targets matter."

Research only. Nothing live changed: `scripts/protocol.py` still pools the six seasons equally, and no model,
switch or data file was touched.

**The whole answer in five lines**
1. *When judging a change* (the adoption score): the measured weight is 1.05 a season, 90% interval 0.75 to 1.45.
   Older seasons should not count less there, as far as six seasons can tell. Nothing proposed.
2. *Inside the model's fit*: older seasons should count less, and the measured amount is about 0.75 a season at RB
   and WR (95% interval 0.5/0.6 to 0.9). Today's 0.7 is inside it. Equal weights are measurably worse at RB.
3. *History before 2020*: every Base input exists from 2018 (QB, K, DEF from 2012). Rows are built for 2012-2019.
4. *Training Base on 2018-19 as well*: passes the rules at all six positions and moves almost nothing (+0.00% to
   +0.11% miss size, close-pair pick-right level).
5. *Where old seasons would pay*: a wider adoption window. Scoring 14 seasons instead of 6 cuts the SE by a third,
   but only if they are pooled about equally, which is what line 1 found.

Pre-registered before any score: `reports/registry/season_weighting.jsonl` (commit 0721cc5a).
Numbers: `reports/season_weighting_q1.json` (section 1), `reports/season_weighting_inventory.json` (2),
`reports/season_weighting_base.json` (3, 4). Rerun: `python3 scripts/dev/seasonwt/forward.py` (about 15 seconds).

## 1. The weight in the adoption score (question 1)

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
  2024-26: z -0.17 (it needed +2; the pick is redone inside every resample). By target on the same reading:
  2024 z -0.36, 2025 identical to equal, 2026 z +0.49. With the pick held fixed: overall z -0.44, 2024 z -0.85,
  2026 z +1.02. No target season clearly worse on either reading. **Not separable from equal on this pool.**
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

## 2. The history that exists before 2020

The NFL's free data goes back a long way; ours started in 2020. This is what is there, and how far back a row with
today's inputs can honestly be built. Nothing in this section is a score.

**What exists** (checked 25 Dec 2026 by request, not from memory)

| Source | Starts | Base inputs it feeds |
|---|---|---|
| Weekly player and team stats, play-by-play, schedule with lines | 1999 | recent form, volume, red zone, lines, kicker and defence models |
| Depth charts | 2001 | starter flags, expected QB |
| Weekly rosters | 2002 | injury news |
| Expected fantasy points (ffopportunity) | 2006 | xfp |
| Injury reports | 2009 | chance of playing, teammates out, injury news |
| Snap counts | **2012** | snap share and its products, RB backup signals |
| Sleeper stat lines (the points we grade on) | 2012 downloaded; earlier not probed | the label |
| PFR advanced stats | **2018** | yards after contact, broken tackles, drops at RB/WR/TE |
| Expert ranks (our archive) | 2020 | none in Base as fitted without ranks |
| Next Gen Stats 2016, participation 2016, FTN charting 2022 | | Blend only |
| Open-Meteo weather archive | not verified (daily request limit used) | wind and cold where the schedule has no reading |

**First season F = 2018, not the 2012 target.** The registration says F is the earliest season every Base input
exists, and a missing input is never filled with a constant. Snap counts would allow 2012. Three RB/WR/TE inputs
(yards after contact, broken tackles, drops) exist only from 2018. QB, K and DEF read none of the three, so their
inputs all build from 2012. F was committed (35c1fc61) on availability alone, before any score. One slip in order:
the 2019 rows were built and counted before that commit; no fit or score had been read.

**Built: 2012 to 2019, 56,700 rows** (`.cache/seasonwt/rows_<Y>.json.gz`). 2018-2019 are the registered primary's
rows. 2012-2017 serve diagnostics only: at RB/WR/TE they lack the three PFR inputs.

| Season | Rows | QB rows / labelled | RB | WR | TE | K | RB rows without PFR inputs | RB rows without a Sleeper id |
|---|---|---|---|---|---|---|---|---|
| 2012 | 7198 | 757 / 86% | 1646 / 60% | 2540 / 62% | 1324 / 67% | 451 / 73% | 100% | 33% |
| 2013 | 6851 | 747 / 95% | 1511 / 75% | 2314 / 78% | 1360 / 77% | 439 / 85% | 100% | 14% |
| 2014 | 6744 | 719 / 94% | 1484 / 90% | 2225 / 92% | 1375 / 88% | 461 / 97% | 100% | 1% |
| 2015 | 6870 | 715 / 94% | 1600 / 86% | 2308 / 91% | 1301 / 90% | 466 / 95% | 100% | 0% |
| 2016 | 6949 | 725 / 92% | 1575 / 88% | 2297 / 92% | 1403 / 89% | 469 / 96% | 100% | 0% |
| 2017 | 7312 | 732 / 94% | 1575 / 88% | 2522 / 91% | 1509 / 90% | 492 / 91% | 100% | 0% |
| 2018 | 7454 | 748 / 95% | 1561 / 87% | 2664 / 85% | 1509 / 86% | 492 / 94% | 15% | 0% |
| 2019 | 7322 | 785 / 91% | 1565 / 90% | 2561 / 87% | 1448 / 89% | 483 / 95% | 0% | 0% |
| 2021 (today's file) | 8607 | 912 / 94% | 1833 / 90% | 3147 / 92% | 1648 / 94% | 555 / 95% | 1% | 0% |

- 2014-2019 look like 2021 in row counts, label share and every input except the PFR three before 2018.
- 2012 and 2013 are short of labels: the id map lacks many players of those years, and they are the ones who did
  not last, so those two seasons are not a fair sample. 2012 is also a warm-up (nobody has a last season).
- Who gets a row is the same rule as today and never came from Sleeper. No Sleeper projection is fetched or written.

**Checks before scoring**
- Parity (2021, Weeks 3, 9, 15): the same 1,499 rows; 90.1% of fields equal the committed training file and 98.6%
  equal the shared cache's build of 23 Dec. Every difference is the file or cache being older than the row code.
  One of them matters for the next section: **`coach` and the QB-quality inputs in the committed 2020-25 training
  files are older than what the row code gives today.** The pre-2020 rows are on today's code. Their spread is
  alike (WR `coach` SD 4.4-5.3 before 2020, 3.9-6.1 after), so this is noise in the test, not a level shift.
- Leakage (2019 W9, 2016 W5, 2013 W14, full files against files cut at the week): 99.87-99.95% of fields identical.
  Only a backup QB's learned chance of playing moves (4-18 QBs a week, by 0.003-0.009). No Base input moves. The same
  code builds today's rows, so it is an existing small leak, not one the old seasons add.

**What cannot go back**
- Before 2012: snap counts, so no RB/WR/TE row with today's inputs.
- Before 2018: yards after contact, broken tackles, drops.
- Before 2020: expert ranks (the Blend's rank member), Sleeper's projection (a benchmark, and part of today's
  "graded row" rule), and the prediction ledger (2026 only).
- Blend columns: of about 1,750 per position, roughly 108 are PFR (2018), 61 Next Gen Stats (2016), 46 FTN (2022),
  28 route and coverage (2016). No Blend rows were built.

## 3. The Base test: training from 2018 instead of 2020

**Short answer.** Adding 2018 and 2019 to the training rows passes the registered test at all six positions, and
changes almost nothing. Miss size moves by +0.00% to +0.11%. Pick-right on close pairs is level everywhere (within
1 SE). For the seasons a 2027 build would resemble (2025-26) the gain is -0.02% to +0.09%, none of it separable
from zero. The rules allow it; the data says it is worth very little.

**How it was run.** Base (own_model) walked week by week, 2021-26, each week fitted only on earlier weeks, exactly
as `own_model_exp`'s control. Same graded rows for both sides (QB 3,138, RB 7,309, WR 11,891, TE 5,406, K 2,749,
DEF 2,875), paired, SEs clustered by team-game, six seasons pooled equally. Only the training rows and their season
weights change. No pre-2020 row is ever scored. RB, WR and TE use the served median fit throughout; the grid below
also ran on the served fit, not a shortcut.

- **Control:** today's window and weights against itself scores exactly 0 ± 0 at every position, and its
  predictions equal `own_model_exp`'s control to the last bit (largest difference 0.0, same rows).
- **Weights:** the harness computes them itself, because `model.ramp_share` gives any season more than six back a
  weight of zero. For window 2020 and decay 0.7 it returns `model.ramp_share`'s numbers exactly (asserted for every
  season and week count).
- **Something found on the way.** `ramp_share` divides the past seasons' weight over six terms whether or not six
  past seasons exist. In 2021 there was one past season, so only 54% of the intended weight was handed out and the
  current season carried 56% of what was used at Week 10 instead of 30%. With 2018-19 added it carried 37%. So in
  2021-22 this test changes two things at once: older data, and less lean on the season in progress. By 2025 the
  two are the same again.

| Build season (Week 10) | Share of weight on 2018-19 | Current season's share, with them | Current season's share today |
|---|---|---|---|
| 2021 | 34.5% | 36.5% | 55.8% |
| 2023 | 14.5% | 31.3% | 36.5% |
| 2025 | 6.5% | 30.0% | 31.3% |
| 2026 | 4.5% | 30.0% | 30.0% |
| 2027 | 3.1% | 30.0% | 30.0% |

### The primary: window 2018 to now, 0.7 a season, seven-season cut lifted

Pick-right = when our numbers put A over B in the same week and position, how often A outscores B. Close pairs =
numbers within 3 points. Differences in percentage points, with a team-game bootstrap (1,000 resamples, seed
20261225). The fast count was checked against `scripts/pairwise.py` on the primary at every position.

| Pos | Close pairs | Pick-right today | With 2018-19 | Diff (pts) | z | MAE today | With 2018-19 | Gain | z | Path | Passes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| QB | 13,901 | 54.67% | 54.55% | -0.12 | -0.28 | 7.893 | 7.884 | +0.11% | 0.88 | sound | yes |
| RB | 82,203 | 59.17% | 59.15% | -0.02 | -0.36 | 4.6950 | 4.6949 | +0.00% | 0.05 | sound | yes |
| WR | 240,266 | 57.98% | 57.97% | -0.01 | -0.36 | 4.7148 | 4.7130 | +0.04% | 2.33 | small win | yes |
| TE | 61,484 | 59.91% | 59.91% | -0.00 | -0.12 | 3.7109 | 3.7107 | +0.01% | 1.06 | sound | yes |
| K | 35,284 | 55.08% | 55.18% | +0.10 | 0.57 | 3.7000 | 3.6982 | +0.05% | 0.69 | sound | yes |
| DEF | 27,596 | 56.90% | 56.77% | -0.14 | -0.70 | 4.9055 | 4.9008 | +0.09% | 0.94 | sound | yes |

All pairs, not only close ones (diff in points, z): QB +0.06 (0.6), RB -0.02 (-1.2), WR +0.01 (1.2), TE 0.00,
K +0.05 (0.3), DEF -0.03 (-0.3). RB's all-pairs reading is the one number below -1; the registered test is the
close pairs, where RB is -0.36.

Miss size by season, gain in % of MAE (z). + = better with 2018-19. No season is clearly worse (below z -2).

| Pos | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Seasons won or tied |
|---|---|---|---|---|---|---|---|
| QB | +0.07 (0.1) | +0.52 (1.4) | +0.12 (0.6) | -0.09 (-0.5) | +0.06 (0.5) | +0.02 (0.2) | 6 of 6 |
| RB | -0.04 (-0.3) | +0.07 (0.9) | -0.01 (-0.2) | +0.03 (0.9) | -0.03 (-1.5) | -0.00 (-0.1) | 5 of 6 |
| WR | +0.19 (2.4) | -0.01 (-0.2) | +0.02 (0.8) | +0.01 (0.8) | +0.01 (0.6) | +0.00 (0.1) | 6 of 6 |
| TE | 0.00 (0.0) | +0.02 (1.0) | +0.03 (1.0) | +0.01 (1.0) | +0.02 (1.3) | -0.02 (-1.4) | 5 of 6 |
| K | +0.03 (0.1) | -0.03 (-0.2) | +0.24 (2.7) | +0.09 (1.8) | -0.03 (-0.7) | -0.02 (-0.4) | 6 of 6 |
| DEF | -0.00 (-0.0) | +0.08 (0.4) | +0.09 (0.7) | +0.23 (1.3) | +0.29 (1.1) | -0.13 (-0.6) | 6 of 6 |

Close-pair pick-right by season, difference in points (z):

| Pos | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| QB | -0.22 (-0.1) | -1.26 (-1.1) | +0.32 (0.4) | -0.28 (-0.4) | +0.41 (0.6) | +0.34 (0.5) |
| RB | -0.16 (-0.8) | -0.08 (-0.7) | +0.04 (0.3) | +0.03 (0.4) | +0.08 (0.7) | -0.03 (-0.2) |
| WR | +0.01 (0.1) | -0.03 (-0.4) | +0.00 (0.1) | -0.03 (-0.5) | -0.02 (-0.3) | -0.01 (-0.1) |
| TE | 0.00 | +0.03 (0.8) | -0.02 (-0.5) | 0.00 (0.0) | -0.07 (-1.0) | +0.07 (0.9) |
| K | +0.41 (0.6) | -0.18 (-0.4) | -0.01 (-0.0) | +0.31 (1.2) | +0.10 (0.4) | -0.06 (-0.2) |
| DEF | -0.33 (-0.5) | +0.29 (0.7) | +0.08 (0.3) | -0.75 (-1.8) | +0.07 (0.2) | -0.08 (-0.2) |

**Where the gain sits.** Early = 2021-22, when we had one or two seasons of history. Late = 2025-26, the only part
that says what a 2027 build would feel.

| Pos | 2021-22 | 2023-24 | 2025-26 |
|---|---|---|---|
| QB | +0.29% (z 0.8) | +0.01% (0.1) | +0.04% (0.4) |
| RB | +0.01% (0.1) | +0.01% (0.3) | -0.02% (-0.9) |
| WR | +0.09% (2.0) | +0.02% (1.1) | +0.01% (0.6) |
| TE | +0.01% (1.0) | +0.02% (1.3) | -0.00% (-0.4) |
| K | 0.00% (0.0) | +0.16% (3.3) | -0.02% (-0.8) |
| DEF | +0.04% (0.2) | +0.15% (1.5) | +0.09% (0.5) |

WR's small win is a 2021 result. By 2026 the two added seasons hold 4.5% of the weight and move nothing.

**Verdict of the primary.** Passes at QB, RB, TE, K and DEF on the sound path (pooled z at least -1, no season
clearly worse) and at WR on the small-win path (z 2.33, 6 of 6 seasons won or tied), with close-pair pick-right not
worse (z at least -1) at every position. Expected realised gain on the rule's own discount: about +0.01% at WR,
nothing measurable elsewhere. The sound-path reason given: more seasons of real outcomes in the training rows, built
by the same point-in-time code. There are no "targeted rows" for this change: it touches every row.

**The two extra views on the primary** (`scripts/own_views.py`)
- Event rows (QB change, teammate out, returners, new team; RB, WR, TE): every cell within z -1.2 to +1.3. Largest:
  WR on a new team +0.19% (z 1.3, 648 rows).
- Player-seasons that ran far over or under our number, late-season miss (+ = closer with 2018-19): WR over-performers
  +0.018 points (z 3.0), K +0.02 to +0.03 (z 2.7 and 3.9), QB over-performers -0.14 points (z -2.9: with more old
  seasons the QB fit is slower to believe a breakout). RB, TE and DEF level.

### The decay the fit itself prefers

This is the direct reading of "how much less should an older season count" inside the model's fit. Past-season
decay d: a season counts d times the season after it. Grid 0.3 to 1.4 (0.5 to 1.0 registered, then extended at both
ends because intervals reached the edges; DEF further to 3.0). Three readings per position. Today's value is 0.7.

Window 2018 to now:

| Pos | Nested pick for 2026 | For 2027 | Pooled optimum | 90% interval | 95% interval | Plateau centre | Nested vs today (z) |
|---|---|---|---|---|---|---|---|
| QB | 0.9 | 0.9 | 0.9 | 0.3-1.2 | 0.3-1.4 | 0.95 | +0.19% (1.2) |
| RB | 0.7 | 0.75 | 0.75 | 0.6-0.8 | 0.5-0.9 | 0.7 | -0.02% (-0.5) |
| WR | 0.7 | 0.75 | 0.75 | 0.6-0.9 | 0.6-0.9 | 0.75 | 0.00% (0.0) |
| TE | 0.8 | 0.8 | 0.8 | 0.6-1.05 | 0.4-1.05 | 0.85 | +0.02% (1.4) |
| K | 0.7 | 0.75 | 0.75 | 0.3-0.9 | 0.3-1.0 | 0.65 | -0.03% (-0.4) |
| DEF | 0.8 | 0.8 | 0.8 | 0.3-1.0 | 0.3-1.2 | 0.8 | +0.15% (1.2) |

Today's window (2020 to now), same grid:

| Pos | Nested pick for 2026 | For 2027 | Pooled optimum | 90% interval | 95% interval | Plateau centre | Nested vs today (z) |
|---|---|---|---|---|---|---|---|
| QB | 0.3 | 0.9 | 0.9 | 0.3-1.0 | 0.3-1.2 | 0.65 | -0.14% (-1.2) |
| RB | 0.7 | 0.7 | 0.7 | 0.6-0.8 | 0.5-0.9 | 0.7 | -0.03% (-0.9) |
| WR | 0.7 | 0.7 | 0.7 | 0.6-0.9 | 0.6-1.0 | 0.8 | -0.05% (-1.8) |
| TE | 0.8 | 0.9 | 0.9 | 0.6-1.1 | 0.4-1.1 | 0.85 | +0.02% (1.4) |
| K | 0.6 | 0.7 | 0.7 | 0.3-0.9 | 0.3-0.9 | 0.6 | -0.06% (-1.1) |
| DEF | 1.4 | 1.4 | 1.4 (grid edge) | 0.4-1.4 | 0.3-1.4 | 0.95 | +0.13% (1.2) |

The curve at RB and WR, gain against today in % of MAE (z), window 2018:

| d | 0.3 | 0.5 | 0.6 | 0.7 | 0.75 | 0.8 | 0.9 | 1.0 | 1.2 | 1.4 |
|---|---|---|---|---|---|---|---|---|---|---|
| RB | -0.31 (-2.5) | -0.07 (-1.0) | -0.01 (-0.3) | +0.00 | +0.00 | -0.01 (-0.2) | -0.07 (-1.0) | -0.17 (-1.7) | -0.38 (-2.6) | -0.76 (-3.9) |
| WR | -0.24 (-3.3) | -0.04 (-1.1) | +0.01 (0.4) | +0.04 (2.3) | +0.04 (2.0) | +0.03 (1.2) | +0.01 (0.2) | -0.03 (-0.5) | -0.15 (-1.8) | -0.38 (-3.2) |

What this says, in plain words:
- **RB and WR: older seasons should count less, and the measured amount is about 0.75 a season** (RB 95% interval
  0.5 to 0.9; WR 0.6 to 0.9). A season one, two, three, five years back counts 75%, 56%, 42%, 24% of the latest
  past season. Equal weights (1.0) are outside the interval at RB on both windows and at WR on the longer one.
  Counting old seasons MORE is clearly worse (RB -0.76% at 1.4, z -3.9). Today's 0.7 is inside every interval and
  within 0.01% of the optimum, so 0.7 is now a derived value at RB and WR, not a guess.
- **TE: 0.8 to 0.85**, interval 0.4 to 1.05, today's 0.7 inside. Late seasons lean flatter (2025-26: +0.08% at 0.8,
  +0.16% at 1.0) and early ones steeper. A lead, 1.4 SE at best.
- **QB: 0.9**, interval 0.3 to 1.4, the whole grid. Not separable from today's 0.7 on six seasons of about 520 QB
  rows each. 2025-26 alone prefer flatter weights (+0.38% at 0.9). The nested pick on today's window jumps between
  0.3 and 0.9 from season to season, which is what noise looks like.
- **K: 0.65 to 0.75**, interval 0.3 to 1.0. Flat.
- **DEF: not derivable from six seasons.** 0.8 on the longer window; on today's window the optimum sat on the grid
  edge (1.4), so the grid was extended for DEF: +0.11% at 1.6, +0.13% at 1.8, +0.05% at 2.0, -0.03% at 2.5, -0.12%
  at 3.0, and nothing on that window above z 1.7. The curve is flat from 0.6 to 1.8. More seasons of scoring are what would settle it
  (section 4).
- Today's 0.7 is inside every position's 95% interval, so no position has a measured case for a decay of its own.
  DEF at 0.8 on the longer window is the one cell over z 2 on miss size (+0.23%, z 2.2), and it fails pick-right
  there (-0.25 points, z -1.3). No change is proposed; the derived values and intervals above are the record.

**Question 1's weight does not transfer to the fit.** The adoption score's derived weight was 1.05 (90% interval
0.75 to 1.45). Used as the fit's decay on window 2018: RB -0.22% (z -1.9, fails the sound path), WR -0.05% (-0.8),
QB +0.20% (1.1), TE -0.01%, K -0.03%, DEF +0.03%. At the low end, 0.75: the same as the primary within 0.06%
everywhere, all pass. The high end, 1.45, is outside the 0.3-1.0 range allowed for an end and was not scored as
such; the grid's 1.4 gives RB -0.76% (z -3.9) and WR -0.38% (z -3.2). They are two different questions. Which
seasons of evidence to trust when judging a change: all about equally. How much an old game should shape this
week's projection: about three quarters as much for each year back.

### The other two diagnostics

**From 2016 (four extra seasons; 2016-17 RB/WR/TE rows lack the three PFR inputs).** QB +0.18% (z 1.3), RB +0.02%
(0.4), WR +0.03% (1.9), TE +0.01% (1.5), K +0.04% (0.5), DEF +0.08% (0.8). Close-pair pick-right -0.28 to +0.05
points, lowest z -0.98 (DEF). All pass the sound path. No better than starting in 2018, as 0.7 a season leaves
2016-17 under 3% of the weight by 2026.

**Longer careers only** (training rows as today, but each player's game history reaching back to 2018, so a 2020
or 2021 row sees his earlier seasons; 73-93% of rows have at least one history field change).

| Pos | MAE gain (z) | Close pick-right diff, pts (z) | Reads |
|---|---|---|---|
| QB | 0.00% | 0.00 | no QB input moves |
| RB | +0.12% (1.7) | -0.18 (-1.3) | helps miss size in 2021 (+0.62%, z 1.8) and 2022, level after; pick-right fails the -1 line |
| WR | +0.04% (0.9) | -0.00 (-0.0) | level |
| TE | +0.01% (0.2) | -0.04 (-0.4) | level |
| K | -0.12% (-1.7) | -0.08 (-0.5) | worse; 2026 z -2.1, a clearly worse season |
| DEF | -0.02% (-0.7) | -0.04 (-0.5) | level |

So longer careers explain RB's early-season help and nothing after 2022, and at K they hurt. This is not a pass as
a package. It also means the pre-2020 rows in the primary are a little richer than today's 2020-21 rows (they carry
careers back to 2012), a small asymmetry in the primary's favour.

**Limits of this section**
- Two added seasons, at 0.7 a season: the test could never show much by 2026. That is the registered design.
- `coach` and QB-quality inputs in the 2020-25 files are on older code than the 2018-19 rows (section 2).
- 2018 leans on the PFR fallback on 10-15% of RB/WR/TE rows against 1-6% later.
- The pick-right bootstrap resamples team-games across all six seasons together.
- Base only. The served RB, WR and TE numbers come from the Blend, which was not retrained here.

## 4. A wider adoption window

Computed, not walked. Today a change is judged on six scored seasons (2021-26). The question: how much sharper
would the test be if scoring started earlier?

Method: each of the 873 recorded changes keeps its own six per-season SEs. For an earlier season its SE is scaled
by the row count of that season at its position. Pooled SE = sqrt(sum of w² × SE²) / sum of w. Effective seasons =
(sum w)² / sum w².

| Scoring starts | Scored seasons | Equal weights: SE against today | z = 2 then needs | At d = 1.05 (question 1): effective seasons, SE | At 0.7 a season: effective seasons, SE |
|---|---|---|---|---|---|
| 2021 (today) | 6 | 1.00 | 0.174% of MAE | 5.96, 1.01 | 4.47, 1.13 |
| 2019 | 8 | 0.87 | 0.150% | 7.9, 0.88 | 5.05, 1.06 |
| 2017 | 10 | 0.78 | 0.134% | 9.8, 0.79 | 5.36, 1.03 |
| 2015 | 12 | 0.71 | 0.121% | 11.7, 0.72 | 5.51, 1.02 |
| 2013 | 14 | 0.67 | 0.114% | 13.5, 0.69 | 5.59, 1.01 |

- **Fourteen seasons cut the SE by a third.** The typical change needs +0.114% to reach z 2 instead of +0.174%.
  The ratio is the same at every position (0.64 to 0.67).
- **A steep discount throws the wider window away.** At 0.7 a season, fourteen seasons are worth 5.6 effective
  seasons and the SE is no better than today's six at equal weights. Question 1's answer (about equal, 1.05) keeps
  nearly all of it. The two results fit together: the adoption score has no measured reason to discount, and
  not discounting is what makes old seasons useful.
- **It also answers the worry about one old season deciding.** With fourteen seasons one bad season is a
  fourteenth of the pooled score instead of a sixth. The z < -2 block is a separate rule; see the plan.

Cost
- Rows: 5.5 minutes on one core for all eight seasons 2012-19, 466 MB of downloads, once. About 0.7 MB a season
  packed. As a one-off Actions job about 10 minutes.
- Walks: one Base walk over six scored seasons took 55 to 190 seconds here (median 79, on a shared machine).
  Fourteen seasons is about 5 minutes a variant (estimate: 14/6 the weeks, about 1.6 times the rows per fit). A
  20-variant research run goes from about 0.45 to about 1.6 CPU hours.
- The repo is public, so GitHub Actions minutes are free; the limit is job time, not budget.

What cannot go back, and what it means for a wider window
- RB, WR and TE with every input: scoring from 2019 at the earliest (8 seasons, SE 0.87). From 2013 only on a model
  without yards after contact, broken tackles and drops, which is a different model from the one served.
- QB, K and DEF: all inputs from 2012, so scoring from 2013. 2012-13 labels are thin (13-33% of RB/WR/K rows have
  no id; QB 86-95% labelled).
- The "graded row" rule uses Sleeper's projection (someone projected 3+). Before 2020 it must use our own numbers
  only, so the scored population differs a little. The power table counts rows the same way on both sides.
- Rank scrapes, the Blend's rank member, the ledger: 2020 or later. A Blend change cannot be scored before 2020.
- The power figure assumes a change's effect is the same thing in 2014 as in 2024. Question 1 found no fading over
  five years; beyond that is not measured.

## 5. A staged plan (recommendations; the owner decides)

| Stage | What | Build | Actions minutes | Needs approved | The test that says it worked |
|---|---|---|---|---|---|
| 1 | **Leave the adoption score's pooling equal.** Record the derived weight 1.05 (90% 0.75-1.45) and the fit's derived decay (RB/WR 0.75, 95% 0.5/0.6-0.9; today's 0.7 inside) in `reports/constants_inventory.md`. | Hours (docs only) | 0 | Nothing | Already run: this report |
| 2 | **Lift the seven-season cut in `model.ramp_share`** so that in 2027 the 2020 season keeps its 0.7^6 share (about 4% of the past weight) instead of dropping to zero while its rows still count. No effect on any 2026 number. | Hours; offline test; behind a switch, off | 0 | Yes: it changes the live fit from 2027 | 2026 predictions identical with the switch on; replay 2027 after four graded weeks |
| 3 | **Score QB, K and DEF changes from 2013, and RB/WR/TE from 2019**, with the six-season rule kept beside it for a season. This is where old data pays: SE down 13% (8 seasons) to 33% (14). | Days: pack rows 2012-19, a graded-row rule without Sleeper, `protocol.ADOPT_SEASONS` per position, every research harness; walks about 4 times longer | About 10 once; free (public repo) | Yes: it changes the evidence every adoption is judged on. Also a rule choice: may a season before 2021 block a change on its own (z < -2), or only count in the pooled score? | Replay as `season_rule_replay`: do changes adopted on the wider window hold up next season at least as well as six-season ones, and does DEF's decay settle |
| 4 | **Add 2018-19 to the Base training rows.** Passes the rules at every position; measured gain +0.00% to +0.11%, about nothing for 2027. Cheap once stage 3 has packed the rows; not worth doing alone. First rebuild the 2020-25 training files on today's row code (`coach` and QB-quality inputs are stale), which deserves its own check whatever happens here. | A day; full check (rows from raw, live replay); switch off | About 10 once | Yes: a switch | Full check reproduces WR +0.04%; no position worse after four graded weeks of 2027 |
| 5 | **Blend retraining on longer history.** Not recommended now. Its feature store starts in 2019, about 240 of 1,750 columns cannot predate 2016-2022, the rank member starts in 2020, and Base gained nothing from two more seasons. | Days | A `blend-train` rebuild | Yes: `FIELDS_VERSION` bump and a `blend-train` rebuild | A Blend bake-off on the wider window, after stage 3 |

In one line each: (1) keep equal pooling, write the derived values down; (2) lift the seven-season cut before 2027;
(3) widen the adoption window, the one place the old NFL seasons buy something real; (4) 2018-19 training rows only
as a by-product of 3; (5) hold the Blend.

On the WR recent-targets input that started this: no weighting of the six seasons within the derived interval lets
it in (question 1, part 2), and more training history does not change that. The route that could is stage 3 only in part
(RB/WR/TE gain two seasons), plus the "more recent weight in the target share" test the owner already chose.

## 6. Tested and dropped, and the registry

Dropped or not proposed, with the number that decided it:
- A discount on older seasons in the adoption score: derived 1.05, 0.7 does slightly worse on every measure (z -1.3
  on captured gain). Not proposed.
- Other shapes for that weight (last 3 equal, last 2 equal, linear): z -1.2, -1.6, -1.4 against equal.
- A separate adoption weight per position: none passes the 2 SE difference test on a real gain.
- Rule-change breaks (2023 clock, 2024 kickoff): no break in any group.
- Question 1's 1.05 as the fit's decay: RB -0.22% (z -1.9). Dropped.
- Equal weights in the fit (1.0): RB -0.17% (z -1.7) on 2018, -0.19% (z -2.0) on 2020; outside RB's interval.
- Steeper than 0.5 in the fit: RB -0.31%, WR -0.24% at 0.3 (z -2.5, -3.3).
- A per-position decay in the fit: QB, TE, DEF optima (0.8-0.9) are within noise of 0.7. Not proposed.
- Starting in 2016 rather than 2018: no better.
- Longer careers only: RB pick-right fails, K clearly worse in 2026. Dropped.
- Not scored: the 1.45 end of question 1's interval as a fit decay (outside the allowed 0.3-1.0; 1.4 is in the grid);
  pick-right and bootstrap for DEF's grid extension beyond 1.4 (pooled MAE only); nothing on the Blend; QB/K/DEF
  rows before 2012; the Open-Meteo archive fill before 2020.

Files: `reports/season_weighting_base.json` (every number in sections 3 and 4), `scripts/dev/seasonwt/base_test.py`
(`walk <keys>`, `report`; a walk is about 80 seconds, the report about 4 minutes).
Full specs: `python3 -c "import sys; sys.path.insert(0,'scripts'); import protocol as P; print(P.registry_table('reports/registry/season_weighting.jsonl'))"`.
Times below are SAST.

### Registry, idea `season_weight_adoption`


| Variant | Role | Registered (SAST) | Result |
|---|---|---|---|
| decay_captured_gain | primary | 25 Dec 23:25 | d = 1.05 (nested for 2026 1.05, for 2027 1.05; plateau 1.05); 90% 0.75 to 1.45, 95% 0.6 to 1.5; nested z -0.17: not separable from equal, nothing proposed |
| control_equal | diagnostic | 25 Dec 23:25 | exactly 0; 118 adoptions / +0.718 and 165 / +0.540 reproduced, same events |
| rank_correlation | diagnostic | 25 Dec 23:25 | best d 0.9 (90% 0.4 to 1.3); strong events 0.7 |
| sign_agreement | diagnostic | 25 Dec 23:25 | 55.9% at equal, 53.9% at 0.7, 52.6% latest season only |
| prediction_error | diagnostic | 25 Dec 23:25 | not usable: one idea with a broken 2021 season is 99.99% of the sum |
| bar_2se | diagnostic | 25 Dec 23:25 | d = 1; 95% 0.4 to 1.4; nested z -0.41 |
| bar_sound | diagnostic | 25 Dec 23:25 | d = 0.95, plateau 0.8; 95% 0.4 to 1.45; nested z -0.64 |
| shape_last3_equal | diagnostic | 25 Dec 23:25 | z -1.2 against equal |
| shape_last2_equal | diagnostic | 25 Dec 23:25 | z -1.6 against equal |
| shape_linear | diagnostic | 25 Dec 23:25 | z -1.4 against equal |
| by_position | diagnostic | 25 Dec 23:25 | WR 0.75, TE 1.0, RB 1.5, QB 1.05 and up; K and DEF flat; no position keeps its own d (QB, K, DEF thin) |
| registry_pool | diagnostic | 25 Dec 23:25 | not scored: 26 rows with per-season numbers from 19 ideas, mixed units |
| rule_change_breaks | diagnostic | 25 Dec 23:25 | no break at 2022/23 or 2023/24 in any group; since-2023 z -1.2, since-2024 z -1.0 against all seasons |
| recorded_verdict_flips | diagnostic | 25 Dec 23:25 | at 1.05: 1 out; at 0.7: 7 in, 16 out of 873, 1 registry row in; WR recent targets stays off at every weight (2022 blocks) |
| prediction_error_capped | diagnostic | 25 Dec 23:34 | post hoc. All changes: best d 0.85 (95% 0.7 to 1); real effects: 0 (95% 0 to 0.6) |

### Registry, idea `pre2020_history`

| Variant | Role | Registered (SAST) | Result |
|---|---|---|---|
| fit_from_F_decay_070 | primary | 25 Dec 23:25 | window 2018-now. MAE: QB +0.11% (z 0.9), RB +0.00% (0.1), WR +0.04% (2.3), TE +0.01% (1.1), K +0.05% (0.7), DEF +0.09% (0.9). Close pick-right: -0.14 to +0.10 points, z -0.7 to +0.6. Passes at all six (sound; WR small win) |
| control_2020 | diagnostic | 25 Dec 23:25 | exactly 0; identical to own_model_exp's control (largest difference 0.0) |
| fit_from_F_decay_q1 | diagnostic | 25 Dec 23:25 | d 1.05: RB -0.22% (z -1.9) fails, others level; d 0.75: as the primary; d 1.45: not scored (outside 0.3-1.0) |
| fit_decay_grid | diagnostic | 25 Dec 23:25 | window 2018: QB 0.9 (95% 0.3-1.4), RB 0.75 (0.5-0.9), WR 0.75 (0.6-0.9), TE 0.8 (0.4-1.05), K 0.75 (0.3-1.0), DEF 0.8 (0.3-1.2). Window 2020: 0.9, 0.7, 0.7, 0.9, 0.7, DEF 1.4 at the edge (flat to 1.8, falls after) |
| fit_from_2016 | diagnostic | 25 Dec 23:25 | QB +0.18%, RB +0.02%, WR +0.03%, TE +0.01%, K +0.04%, DEF +0.08%; all pass sound; no better than 2018 |
| history_only | diagnostic | 25 Dec 23:25 | RB +0.12% (z 1.7) but pick-right z -1.3; K -0.12% (z -1.7), 2026 z -2.1; others level. Not a pass |
| adoption_window_power | diagnostic | 25 Dec 23:25 | 14 seasons at equal weights: SE x0.67, z 2 needs 0.114% (today 0.174%); at 0.7 a season 5.6 effective seasons, SE x1.01 |
