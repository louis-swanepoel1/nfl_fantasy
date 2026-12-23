# The rest-of-season stack: does a player's season average belong in his later weeks?

23 Dec 2026. Protocol: `reports/derivation_protocol.md`. Background: `reports/derive_next_weight.md` (the diagnostic
that prompted this). Scripts: `scripts/dev/rosstack/` (`register.py`, `derive.py`, `derive2.py`, `mean_frame.py`,
`derive3.py`, `live_source.py`). Numbers: `reports/derive_ros_stack.json`, `derive_ros_stack_level.json`,
`derive_ros_stack_mean.json`. Registry: `reports/registry/derive_ros_stack.jsonl`.

Today a later week (after next) for an RB, WR or TE = 0.5 × next week's value + 0.5 × a neutral game's value. The
stack adds a third member: later week = a × next week + b × neutral game + c × his season average.

## Verdict

- **It passes, but it is a small gain, not the +0.9% the earlier diagnostic showed.** On the mean basis, which is
  what the board's rest-of-season sums run on, the registered stack scores **+0.21% of the ROS-sum error (z 1.4)**,
  won or tied in 6 of 6 seasons, 2026 level (z 0.0), starters −0.16% (z −0.5). That is the sound path. Expected
  realised gain: about **+0.03%**. It also picks the right player of a close pair more often: +0.7 points of hit
  rate (z 2.6).
- **The +0.91% (z 4.1) was mostly level, not information.** The frame serves our median. A sum of several weeks is
  graded nearer the mean, and the season average is a mean, so adding it lifted every value toward the sum. Raising
  the level alone, with no knowledge of the player, takes that gain; with the level right, the season average's
  weight falls from 0.235 to 0.15.
- **Wired behind `later_weeks.DERIVED_STACK`, OFF,** with weights 0.335 / 0.515 / 0.15 (next week / neutral /
  season average), on the mean basis only. The season average is available live from data the build already
  holds. Before switching on, repeat the test on the Blend's values (below).

## What was registered, and in what order

| Round | Idea | Registered | Why |
|---|---|---|---|
| 1 | `ros_stack` (primary `stack3_nested`) and `ros_stack_cells` (primary `nonstarters_only`) | Before any score | The brief |
| 2 | `ros_stack_level` (diagnostics only) | After round 1 | Round 1's why-tests pointed at level |
| 3 | `ros_stack_mean` (primary `stack3_mean_nested`) | After rounds 1 and 2 | The board's sums are on the mean, so the test belongs there |

- Round 3's primary is data-suggested: the walk-forward protects its estimate, not the choice to run it. Its
  registration says it, and not round 1's primary, decides the wiring.
- **Round 3's first run was void and is recorded.** My first mean extract removed "the median offsets", but the
  frame's models are direct median fits and have none, so it returned the served values and repeated round 1
  exactly. The registry holds that result and the rerun (mean = the ridge fit on the same rows and inputs, which is
  what `own_model.mean_of` serves live). The void run showed nothing new about the mean basis.

### The definitions (round 1, unchanged after)

- **Season average, point-in-time:** the mean of his league-scoring points over the games of weeks 1 to w − 1 of
  this season in which he played, any team. The origin week's own game is never in it.
- **Byes and missed games** are left out: neither a zero nor a game. A game he played and scored 0 in counts.
- **Under 2 games** this week's level stands in (4,962 of 21,752 player-origins, 23%).
- **Objective:** ROS-sum MAE. One row per player-origin: the sum of his graded weeks (w + 2 to w + 5, played for the
  same team) against graded weeks × value. Paired SEs clustered by team-season (192).
- **Weights:** sum to 1; a and c from −0.20 to 1.20 in steps of 0.025 (2,037 points, 861 legal). Rule: the mean of
  all grid points within 1 SE of the best, negatives set to 0. Each season is scored at the value the seasons
  before it chose; 2021 at the control.
- **Cells:** position; starters (top 24 RB/WR, top 12 TE by level at the origin: 4,615 player-origins) and the rest
  (17,137).
- **Also reported:** weekly MAE (60,517 graded weeks, clustered by team-game) and pick-right on same-position,
  same-origin pairs whose control values are within 10%.

## Round 1: the frame's served (median) values

| Variant | Role | ROS sum | Seasons | 2026 z | Starters | Weekly MAE | Pick-right | Verdict |
|---|---|---|---|---|---|---|---|---|
| `stack3_nested` | **primary** | **+0.91% (z 4.1)** | 6 of 6 | +0.9 | +0.19% (z 0.4) | +0.09% (z 1.0); starters −0.19% (z −1.3) | +0.70 pts (z 2.2) | Passes, 2-SE path |
| `argmin_nested` | diagnostic | +0.91% (z 4.0) | 6 of 6 | +0.9 | +0.16% (z 0.3) | +0.08% (z 0.9) | +0.68 (z 2.1) | Same as the plateau rule |
| `weekly_objective` | diagnostic | +0.90% (z 5.5) | 6 of 6 | +1.5 | +0.38% (z 1.1) | +0.17% (z 2.7) | +0.82 (z 2.7) | Weights fitted on weekly MAE: c 0.17–0.21 |
| `by_position` | diagnostic | +0.93% (z 4.0) | 6 of 6 | +0.4 | +0.14% (z 0.3) | +0.07% (z 0.8) | +0.69 (z 2.2) | No better than one triple |
| `by_starter` | diagnostic | +0.96% (z 4.2) | 6 of 6 | +0.2 | +0.45% (z 1.6) | +0.02% (z 0.2); 2026 z −2.0 | +0.68 (z 2.2) | No better; weaker on 2026 |
| `live_source` | diagnostic | +1.30% (z 5.0) | 6 of 6 | +1.4 | +0.30% (z 0.6) | +0.07% (z 0.7) | +1.02 (z 2.8) | The live source works at least as well |
| `shrink_pos_mean` | why-test | +0.16% (z 0.9) | 6 of 6 | +1.3 | **−1.43% (z −3.2)** | −0.07% (z −0.9) | 0.00 | A pure shrink is not it |
| `scaled_control` | why-test | **+0.75% (z 4.8)** | 6 of 6 | +2.5 | +0.24% (z 0.6) | −0.14% (z −2.2) | 0 (order unchanged) | **Level alone takes most of the gain** |
| `in_sample_2021_26` | in sample | +1.15% (z 5.1) | 6 of 6 | +1.0 | +0.16% (z 0.3) | +0.19% (z 2.1) | +1.35 (z 3.6) | Not a test |
| `nonstarters_only` | **primary** (cells) | +0.81% (z 4.0) | 6 of 6 | −0.9 | 0 (unchanged) | +0.02% (z 0.2); 2026 z −2.7 | +0.55 (z 1.9) | Passes sound, but not proposed |
| `rb_te_only` | diagnostic (cells) | +0.66% (z 3.9) | 6 of 6 | +0.3 | −0.02% (z −0.0) | +0.09% (z 1.4) | +0.28 (z 1.9) | Leaves WR's gain behind |

- Round 1's weights settle at 0.40–0.57 / 0.18–0.36 / 0.24–0.26; in sample 0.405 / 0.36 / 0.235.
- **The cell rule against the primary, paired:** −0.05% (z −0.3). By the registered precedence the primary stands,
  and leaving starters out gains nothing.
- By cell (primary, ROS sum): RB +1.28% (z 3.6), WR +0.51% (z 1.7), TE +1.35% (z 3.2); rest +1.21% (z 5.6).

## Why starters don't gain

**It is not a shrink toward the mean.** Replacing the season average with his position's mean level (a shrink that
knows nothing about him) gains nothing overall, changes no pair's order and costs starters 1.4% (z −3.2).

**It is mostly level.** Points per graded week:

| | Actual | Served control (median) | Mean-basis control | Season average |
|---|---|---|---|---|
| Starters | 14.53 | 13.71 | 14.73 | 15.27 |
| Rest | 6.38 | 4.71 | 6.00 | 5.99 |

- The served control sits under what players score in the weeks they play: by 0.8 points a week for starters and
  by 1.7 for the rest (35% of their value). The frame grades only weeks played, and a median sits under a skewed
  mean, most for low-volume players.
- The season average is a mean over games played, so it sits higher. Putting weight on it lifts the rest a long
  way toward their sum and starters only a little. Hence the rest gained and starters did not.
- **Level alone, no player information:** multiplying the control by one number (1.03–1.07, fitted walk-forward)
  gives +0.75% (z 4.8) of the primary's +0.91%. A shift per position and value bin gives +2.09% (z 6.7).
- The same picture in the weights: on served values the rest want c = 0.32 and starters 0.12 (interaction z −3.9).

**A real difference remains once the level is right** (mean basis, in sample):

| Cell | Player-origins | Best (a / b / c) | Plateau value | c's plateau | c against pooled (SE) | Interaction z | Gain at best |
|---|---|---|---|---|---|---|---|
| All | 21,752 | 0.325 / 0.50 / 0.175 | 0.334 / 0.518 / 0.149 | 0.10–0.20 | | | +0.39% (z 2.5) |
| RB | 6,293 | 0.25 / 0.55 / 0.20 | 0.288 / 0.527 / 0.185 | 0.10–0.275 | +0.025 (0.048) | 0.5 | +0.55% (z 1.9) |
| WR | 10,468 | 0.525 / 0.325 / 0.15 | 0.567 / 0.261 / 0.172 | 0.075–0.25 | −0.025 (0.035) | −0.7 | +0.39% (z 2.0) |
| TE | 4,991 | 0.10 / 0.775 / 0.125 | 0.099 / 0.76 / 0.141 | 0.00–0.275 | −0.05 (0.061) | −0.8 | +0.44% (z 1.7) |
| **Starters** | 4,615 | 0.475 / 0.45 / 0.075 | 0.461 / 0.462 / 0.078 | 0.00–0.15 | −0.10 (0.037) | **−2.7** | +0.13% (z 0.9) |
| **Rest** | 17,137 | 0.25 / 0.525 / 0.225 | 0.263 / 0.544 / 0.194 | 0.125–0.25 | +0.05 (0.024) | **+2.1** | +0.60% (z 2.8) |

- For starters the season average adds almost nothing (best +0.13%, z 0.9; the plateau includes c = 0). Two reasons
  fit the data. Their model values already carry their season (points a game this season is an own_model input, and
  a starter has more games behind it). And starters are picked on a high level, so their season average overshoots
  (15.27 against 14.53 scored), while for the rest it does not.
- **By the protocol's 2-SE rule starters qualify for their own weight, but it does not hold up walk-forward.** The
  stack for non-starters only scores +0.20% (z 1.4) with 2026 at −0.59% (z −1.8): it fails the 2026 bar where the
  single triple does not (2026 z 0.0). So one triple is kept, at a weight (0.15) that costs starters nothing
  measurable: −0.16% (z −0.5) walk-forward, 0.00% in sample.
- No position differs from the pooled weight on the season average. TE still wants little of next week's game
  (a = 0.10), as `derive_next_weight.md` found.

## Round 2: level stand-in (diagnostics, registered after round 1)

Control + d, with d a walk-forward shift per position and value bin, standing in for a mean basis.

| Variant | Against | ROS sum | 2026 z | Starters | Weekly MAE | Pick-right |
|---|---|---|---|---|---|---|
| `level_only` | served control | +2.09% (z 6.7), 6 of 6 | +3.7 | +0.23% (z 0.6) | −0.58% (z −5.0) | −0.22 pts (z −2.3) |
| `stack_on_level` | control + d | +0.20% (z 1.1), 6 of 6 | −0.8 | −0.02% (z −0.1) | +0.13% (z 1.9) | +0.96 (z 3.0) |
| `fixed_weights_on_level` (0.405 / 0.36 / 0.235) | control + d | +0.35% (z 1.6), 5 of 6 | **−1.2** | −0.22% (z −0.5) | +0.17% (z 2.0) | +1.48 (z 3.9) |

- Round 1's weights fail the 2026 bar once the level is right: 0.235 on the season average is too much.
- On level-corrected members the plateau value is 0.417 / 0.43 / 0.153, and starters no longer differ by 2 SE
  (z −0.8).

## Round 3: the mean basis (the board's sums)

Members: the same origin models' mean (the ridge fit beside each median fit). The mean control itself beats the
served control on the ROS sum by +1.81% (z 3.4) and closes the bias from −4.10 to −0.69 points per player-origin.
It is worse per week (−1.94%, z −9.6), as a mean must be against a median target. All rows below are against the
mean control.

| Variant | Role | ROS sum | Seasons | 2026 | Starters | Weekly MAE | Pick-right (93,164 pairs) | Rule |
|---|---|---|---|---|---|---|---|---|
| `stack3_mean_nested` | **primary** | **+0.21% (z 1.4)** | 6 of 6 | −0.00% (z 0.0) | −0.16% (z −0.5) | +0.15% (z 2.7); starters −0.04% (z −0.4) | **+0.68 pts (z 2.6)**; starter pairs +0.24 (z 0.6) | **Adopt, sound path** |
| `live_source_mean` | diagnostic | +0.32% (z 1.7) | 6 of 6 | +0.21% (z 0.3) | +0.13% (z 0.4) | +0.14% (z 1.9); starters +0.14% (z 1.1) | +1.03 (z 3.2) | Would pass sound |
| `round1_weights_on_mean` | diagnostic | +0.26% (z 1.3) | 6 of 6 | −0.16% (z −0.3) | −0.33% (z −0.8) | +0.21% (z 2.7) | +1.16 (z 3.6) | Would pass sound |
| `nonstarters_only_mean` | diagnostic | +0.20% (z 1.4) | 5 of 6 | −0.59% (z −1.8) | 0 (unchanged) | +0.14% (z 2.7) | +0.64 (z 2.4) | Fails 2026 |
| `in_sample_mean` | in sample | +0.36% (z 2.8) | 6 of 6 | +0.03% (z 0.1) | −0.00% (z −0.0) | +0.24% (z 5.1) | +1.18 (z 4.1) | Not a test |

- Primary by season: 2022 +0.47%, 2023 +0.25%, 2024 +0.24%, 2025 +0.32%, 2026 −0.00%.
- Primary by cell (ROS sum): RB +0.45% (z 1.7), WR +0.13% (z 0.6), TE +0.10% (z 0.3); rest +0.39% (z 2.5); RB
  starters −0.05%, WR starters −0.20%, TE starters −0.33% (all within 0.6 SE).
- **Expected realised gain:** +0.21% × 0.16 (sound path) ≈ **+0.03%** of a ROS-sum error of 9.54 points.

**Three readings of the weights (next week / neutral / season average):**

| Reading | Value |
|---|---|
| Nested walk-forward pick (2021–25 chooses for 2026) | 0.312 / 0.525 / 0.164 |
| Pooled optimum | 0.325 / 0.50 / 0.175; season average 68% 0.125–0.20, 95% 0.10–0.225 (400 team-season draws) |
| Plateau value (51 points within 1 SE) | **0.334 / 0.518 / 0.149**; plateau 0.175–0.475 / 0.375–0.675 / 0.10–0.20 |
| Today (control) | 0.5 / 0.5 / 0 |

Earlier seasons picked 0.214, 0.216, 0.198, 0.170, then 0.164 for the season average. Today's 0 is outside the 95%
interval. Wired: the plateau value rounded to 0.005, **0.335 / 0.515 / 0.15**.

**The curve along the season average's weight** (best a and b at each c; gain against the control, % of ROS-sum MAE):

| c | −0.10 | −0.05 | 0 | 0.05 | 0.10 | 0.15 | 0.20 | 0.25 | 0.30 | 0.40 | 0.50 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| All | −0.63 | −0.27 | +0.01 | +0.21 | +0.33 | **+0.39** | +0.37 | +0.29 | +0.14 | −0.39 | −1.19 |
| z | −6.7 | −5.6 | 0.5 | 4.6 | 3.8 | 2.9 | 2.1 | 1.4 | 0.5 | −1.2 | −2.9 |
| Starters | −0.54 | −0.22 | −0.02 | +0.09 | +0.10 | +0.00 | −0.18 | −0.41 | −0.74 | −1.64 | −2.82 |
| Rest | −0.66 | −0.29 | +0.02 | +0.26 | +0.43 | +0.54 | **+0.60** | +0.58 | +0.50 | +0.13 | −0.51 |

Both edges fall. With no season average the best split is 0.45 / 0.55: today's 0.5 / 0.5.

## What moves on a board (switch on)

Mean-basis later-week values, plateau weights against 0.5 / 0.5:

| Position | Mean move, a starter's later week | 95th percentile | Largest | Mean signed move | 2026 origins where the top-3 order changes | Top-12 order |
|---|---|---|---|---|---|---|
| RB | 0.40 pts | 1.11 | 2.51 | +0.03 | 3 of 9 | 9 of 9 |
| WR | 0.33 pts | 0.99 | 4.14 | +0.07 | 3 of 9 | 8 of 9 |
| TE | 0.29 pts | 0.80 | 1.69 | +0.03 | 6 of 9 | 9 of 9 |

- Over three later weeks a starter's rest of season moves about 1.2 points (RB), 1.0 (WR) and 0.9 (TE) on average,
  up to about 12 for the most extreme WR. Non-starters move 0.2 a week.
- The level barely moves (+0.03 to +0.07 a week): a player scoring above his model's value this season goes up, one
  scoring below goes down.
- It reorders close drop, waiver and trade comparisons: the top three change at a third of origins for RB and WR
  and two thirds for TE; the top twelve nearly always.
- This week and next week never move. QB, K and DEF never move. The per-week numbers shown on the median basis
  (Future lineups' rows) never move.

## Wiring

- **The season average is available live.** `model.Ctx.cur.rows` holds this season's nflverse stat lines before the
  board's week (regular season only), and `total_points` scores them on the league's settings. New
  `model.Ctx.season_points(prof, before)` returns one number per game played; a bye or a missed game has no line.
- **Live source against the frame's.** The frame's average uses Sleeper stat lines; live uses nflverse's. The
  nearest stand-in the frame has is own_model's `om_ppg` (nflverse lines; correlation 0.969 with the frame's, mean
  gap 1.0 point; it has 2+ games for 2,125 more player-origins). With it the stack scores slightly better
  (+0.32%, z 1.7; starters +0.13%), so the live source is not the weaker one. `om_ppg` is PPR at TE; the wired
  function uses league scoring at every position.
- `scripts/later_weeks.py`: `DERIVED_STACK = False`, `STACK_WEIGHTS`, `STACK_MIN_GAMES`, `stack_member(points,
  level)`; `later_value` and `weekly` take an optional `season_avg`.
- `scripts/model.py` `skill_ros_live`: passes the season average for basis "mean" only. **The median basis never
  stacks:** the season average is a mean, and on served medians weekly MAE for starters fell (round 1, z −1.3).
- With both switches on, a stacked week uses the stack's own next : neutral split, not `DERIVED_NEXT`'s weights.
- `tests/test_derived_stack.py` (in `OFFLINE_TESTS`; numpy hidden; 15 tests): off = today's numbers for every
  position and both bases, whatever he has scored; on = the stack; a missed game is not a zero; under 2 games the
  level stands in; only weeks after next move; the median basis is unchanged. Six deliberate breaks each fail it.
- `tests/test_derived_next.py`: its source check follows the call's new last argument.
- No Blend input changes: no `FIELDS_VERSION` bump.

## Before switching on

1. **Repeat round 3 on the Blend's next and neutral values.** The frame is own_model's; the board serves the
   Blend's at RB, WR and TE. The Blend may already carry more of his season, which would lower the weight.
2. The gain is small: +0.21% (z 1.4) on the sum, about +0.03% expected to hold. The case for it is the order of
   close pairs (+0.7 points of hit rate, z 2.6), which is what drop, waiver and trade comparisons use.
3. Round 3 was registered after rounds 1 and 2, and its first run was void.
4. 2026 has nine origins in the frame (target weeks to 12); re-run at season end.
5. The frame's own spot check of its level against `own_model_eval.walk` prints a largest difference of 5.6 points
   on 1,559 rows. I did not look into it. The frame here is the earlier job's exactly (0 of 78,421 rows differ).

## Not done

- No starter-specific weight: it qualifies in sample (z −2.7) but fails 2026 walk-forward.
- No level correction of the median basis: `level_only` shows the size of the gap, but the board's sums already use
  the mean.
- The Blend frame (item 1).

## Re-check on the Blend (23 Dec 2026)

Owner: "Re-check on Blend with the TE weight". Done in `reports/later_weeks_blend_recheck.md`, on the Blend's point-in-time next-week and neutral
numbers (v19). **It does not hold:** the stack scores +0.13% on the ROS sum (z 1.0) but starters lose 0.46% (z −1.7), re-fitted or not, with or
without the TE weight. On the Blend's mean, starters and TEs want no season average at all. The switch stays OFF and its values are unchanged.

## Registry

| Idea | Variant | Role | Spec | Registered | Result |
|---|---|---|---|---|---|
| ros_stack | stack3_nested | primary | PRIMARY. One weight triple for every position and horizon. Scored nested walk-forward: each season at the plateau value of the seasons before it (2021 at the control). OBJECTIVE AND VERDICT: ROS-sum MAE, protocol.verdict sound path (pooled, 2026 and targeted rows z all >= -1), targeted rows = starters' player-origins. Proposed live weights = the rule on 2021-26. Also reported, not deciding: weekly MAE h2-5 (clustered by team-game), and pick-right on same-position, same-origin pairs whose control values are within 10% (hit = the higher value had more points per graded week; SE by origin week), all pairs and starter pairs. | 2026-12-23T18:26:23 | ROS sum +0.910% z 4.1, 6 of 6, 2026 z 0.9290073264636112, targeted z 0.3904371453082916; starters +0.189% z 0.39; weekly +0.090% z 1.01; pick-right +0.69 pts z 2.16; adopt True (2-SE) |
| ros_stack | argmin_nested | diagnostic | The same, at the lowest-loss legal grid point of the seasons before instead of the plateau value. | 2026-12-23T18:26:23 | ROS sum +0.910% z 4.02, 6 of 6, 2026 z 0.9161868910433963, targeted z 0.31615621330183147; starters +0.155% z 0.32; weekly +0.080% z 0.91; pick-right +0.68 pts z 2.11; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| ros_stack | weekly_objective | diagnostic | The same rule with the weights chosen on weekly MAE (clustered by team-game) instead of the ROS sum. | 2026-12-23T18:26:23 | ROS sum +0.900% z 5.5, 6 of 6, 2026 z 1.5242149761969153, targeted z 1.0659749953881383; starters +0.379% z 1.07; weekly +0.170% z 2.65; pick-right +0.82 pts z 2.66; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| ros_stack | by_position | diagnostic | A triple per position (RB, WR, TE), each the nested plateau value of its own rows. | 2026-12-23T18:26:23 | ROS sum +0.930% z 3.95, 6 of 6, 2026 z 0.4122405040729395, targeted z 0.27467135934278314; starters +0.137% z 0.27; weekly +0.070% z 0.77; pick-right +0.69 pts z 2.15; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| ros_stack | by_starter | diagnostic | A triple for starters and one for the rest, each the nested plateau value of its own rows. | 2026-12-23T18:26:23 | ROS sum +0.960% z 4.18, 6 of 6, 2026 z 0.15432545781342238, targeted z 1.5753167677715163; starters +0.445% z 1.58; weekly +0.020% z 0.16; pick-right +0.68 pts z 2.2; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| ros_stack | shrink_pos_mean | diagnostic | WHY-TEST (is S only a shrink toward the mean?). The same rule with S replaced by the mean of L over the frame's players of his position at that origin: a pure shrink, no information about him. | 2026-12-23T18:26:23 | ROS sum +0.160% z 0.9, 6 of 6, 2026 z 1.256672203780182, targeted z -3.2465089388230295; starters -1.434% z -3.25; weekly -0.070% z -0.89; pick-right +0.00 pts z 0.0; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| ros_stack | scaled_control | diagnostic | WHY-TEST (is the gain a level correction, the served median against a sum?). k x control, k on a grid 0.80..1.30 step 0.01, nested plateau centre (median of the k within 1 SE of the best) on the ROS sum. | 2026-12-23T18:26:23 | ROS sum +0.750% z 4.77, 6 of 6, 2026 z 2.510963421632636, targeted z 0.5888726319950274; starters +0.236% z 0.59; weekly -0.140% z -2.18; pick-right +0.00 pts z None; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| ros_stack | live_source | diagnostic | The primary's rule with S read from what a live build holds: own_model's om_ppg on the origin row (nflverse stat lines, league scoring at RB/WR and PPR at TE, games before the origin) when om_g >= 2, else L. Shows whether the live source gives the frame's gain. | 2026-12-23T18:26:23 | ROS sum +1.300% z 4.99, 6 of 6, 2026 z 1.356796313318909, targeted z 0.5949998376757327; starters +0.300% z 0.59; weekly +0.070% z 0.68; pick-right +1.02 pts z 2.79; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| ros_stack | in_sample_2021_26 | diagnostic | The plateau value on 2021-26 scored on 2021-26; reported, never adoptable (in-sample). | 2026-12-23T18:26:23 | ROS sum +1.150% z 5.13, 6 of 6, 2026 z 1.0422680975235372, targeted z 0.33452270060974176; starters +0.164% z 0.33; weekly +0.190% z 2.11; pick-right +1.35 pts z 3.57; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| ros_stack_cells | nonstarters_only | primary | SECOND IDEA, registered before any score because the earlier diagnostic (derive_next_weight.md) was level-to-worse for starters. PRIMARY of this idea. The stack for non-starters only: non-starters take the nested plateau value fitted on non-starters' rows of the seasons before, starters stay at the control. Same objective and verdict as ros_stack/stack3_nested; targeted rows = non-starters (starters score exactly 0). ORDER OF PRECEDENCE: if ros_stack/stack3_nested passes it is the proposal; this one is proposed only if that fails on the starters bar, or if it beats it on the ROS sum by more than 2 SE of the paired difference. | 2026-12-23T18:26:23 | ROS sum +0.810% z 4.01, 6 of 6, 2026 z -0.8500797146869303, targeted z 4.24063607305093; starters +0.000% z 0.0; weekly +0.020% z 0.19; pick-right +0.55 pts z 1.94; adopt True (sound) |
| ros_stack_cells | rb_te_only | diagnostic | The stack for RB and TE only (the positions the earlier diagnostic gained at), WR at the control; one triple fitted on RB and TE rows of the seasons before. | 2026-12-23T18:26:23 | ROS sum +0.660% z 3.85, 6 of 6, 2026 z 0.2953366193456292, targeted z -0.044157877043822; starters -0.017% z -0.04; weekly +0.090% z 1.36; pick-right +0.28 pts z 1.94; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| ros_stack_level | level_only | diagnostic | LEVEL STAND-IN for the board's mean basis: control + d, d a per-week shift for his position x control-value bin (edges 2, 4, 6, 9, 12, 16 points), each d the nested plateau centre (median of the grid -1.00..4.00 step 0.05 within 1 SE of the best) on the ROS-sum loss of the seasons before (2021: d = 0; a bin under 300 player-origins borrows its position's d). ROUND 2, registered after round 1 was seen; diagnostic. control + d against the control: the share of the gain that is level alone (no information about the player beyond his value bin). | 2026-12-23T18:31:45 | ROS sum +2.090% z 6.66, 6 of 6, 2026 z 3.7191415067688633, starters +0.233% z 0.5680755694143451; weekly -0.580% z -5.0; pick-right -0.22 pts z -2.26; diagnostic, rule alone: 2-SE |
| ros_stack_level | stack_on_level | diagnostic | LEVEL STAND-IN for the board's mean basis: control + d, d a per-week shift for his position x control-value bin (edges 2, 4, 6, 9, 12, 16 points), each d the nested plateau centre (median of the grid -1.00..4.00 step 0.05 within 1 SE of the best) on the ROS-sum loss of the seasons before (2021: d = 0; a bin under 300 player-origins borrows its position's d). ROUND 2, diagnostic. The primary's rule on level-corrected members (N + d, neutral + d, S unchanged), scored AGAINST control + d: what the season average adds once the level is right. Same objective, cells and pick-right (hits against control + d's order) as ros_stack/stack3_nested. | 2026-12-23T18:31:45 | ROS sum +0.200% z 1.1, 6 of 6, 2026 z -0.8271895481066338, starters -0.022% z -0.05729206173093665; weekly +0.130% z 1.94; pick-right +0.96 pts z 2.97; diagnostic, rule alone: sound |
| ros_stack_level | fixed_weights_on_level | diagnostic | LEVEL STAND-IN for the board's mean basis: control + d, d a per-week shift for his position x control-value bin (edges 2, 4, 6, 9, 12, 16 points), each d the nested plateau centre (median of the grid -1.00..4.00 step 0.05 within 1 SE of the best) on the ROS-sum loss of the seasons before (2021: d = 0; a bin under 300 player-origins borrows its position's d). ROUND 2, diagnostic. Round 1's proposed weights (the primary's rule on 2021-26, in sample) applied to the level-corrected members, against control + d: what the wired stack would add on a mean-like basis. | 2026-12-23T18:31:45 | ROS sum +0.350% z 1.63, 5 of 6, 2026 z -1.1621686254869734, starters -0.218% z -0.47700942595648343; weekly +0.170% z 2.02; pick-right +1.48 pts z 3.85; diagnostic, rule alone: 2026 worse beyond noise (z -1.1621686254869734); pooled gain not above 2 SE (z 1.63); worse on 2026 (-0.0571) |
| ros_stack_mean | stack3_mean_nested | primary | MEAN BASIS (round 3, registered after rounds 1 and 2 were seen): N and neutral are the same origin models' predictions before the median offsets (own_model's mean fit; scripts/dev/rosstack/mean_frame.py), the scale of the board's rest-of-season sums; on his bye next week the mean level stands in for N; S and its stand-in rule are unchanged (under 2 games: the mean level). The control is 0.5 N + 0.5 neutral on the mean scale and scores 0. Starters as before (by the served level). Pick-right pairs: the mean control's values within 10%. PRIMARY of this idea. One triple, nested walk-forward plateau value (2021 at the control). Objective and verdict: ROS-sum MAE, protocol.verdict sound path (pooled, 2026, starters z >= -1). Proposed live weights = the rule on 2021-26. PRECEDENCE: the board's sums are on the mean, so this result, not ros_stack/stack3_nested's, decides whether the stack is wired and with which weights. | 2026-12-23T18:35:31 | RERUN, replaces the first result: that run was void (mean_frame.py returned the served values, a median fit has no offsets to remove, so it repeated round 1 exactly and showed nothing new). Mean = the ridge fit. ROS sum +0.210% z 1.42, 6 of 6, 2026 z -0.0019575905459055486, targeted z -0.5332724290376585; starters -0.162% z -0.53; weekly +0.150% z 2.72; pick-right +0.68 pts z 2.55; adopt True (sound) |
| ros_stack_mean | mean_control_vs_served | diagnostic | MEAN BASIS (round 3, registered after rounds 1 and 2 were seen): N and neutral are the same origin models' predictions before the median offsets (own_model's mean fit; scripts/dev/rosstack/mean_frame.py), the scale of the board's rest-of-season sums; on his bye next week the mean level stands in for N; S and its stand-in rule are unchanged (under 2 games: the mean level). The control is 0.5 N + 0.5 neutral on the mean scale and scores 0. Starters as before (by the served level). Pick-right pairs: the mean control's values within 10%. The mean-scale control scored against the frame's served (median) control: how much of round 1's level gap the mean basis already closes. | 2026-12-23T18:35:31 | RERUN, replaces the first result: that run was void (mean_frame.py returned the served values, a median fit has no offsets to remove, so it repeated round 1 exactly and showed nothing new). Mean = the ridge fit. ROS sum +1.810% z 3.44, 6 of 6, 2026 z 2.363592180934206, targeted z -0.7928235343599404; starters -0.635% z -0.79; weekly -1.940% z -9.62; pick-right -0.87 pts z -2.84; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| ros_stack_mean | round1_weights_on_mean | diagnostic | MEAN BASIS (round 3, registered after rounds 1 and 2 were seen): N and neutral are the same origin models' predictions before the median offsets (own_model's mean fit; scripts/dev/rosstack/mean_frame.py), the scale of the board's rest-of-season sums; on his bye next week the mean level stands in for N; S and its stand-in rule are unchanged (under 2 games: the mean level). The control is 0.5 N + 0.5 neutral on the mean scale and scores 0. Starters as before (by the served level). Pick-right pairs: the mean control's values within 10%. Round 1's proposed weights (its rule on 2021-26, in sample) on the mean-scale members. | 2026-12-23T18:35:31 | RERUN, replaces the first result: that run was void (mean_frame.py returned the served values, a median fit has no offsets to remove, so it repeated round 1 exactly and showed nothing new). Mean = the ridge fit. ROS sum +0.260% z 1.29, 6 of 6, 2026 z -0.3230586120177079, targeted z -0.7883937949575461; starters -0.329% z -0.79; weekly +0.210% z 2.71; pick-right +1.16 pts z 3.6; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| ros_stack_mean | nonstarters_only_mean | diagnostic | MEAN BASIS (round 3, registered after rounds 1 and 2 were seen): N and neutral are the same origin models' predictions before the median offsets (own_model's mean fit; scripts/dev/rosstack/mean_frame.py), the scale of the board's rest-of-season sums; on his bye next week the mean level stands in for N; S and its stand-in rule are unchanged (under 2 games: the mean level). The control is 0.5 N + 0.5 neutral on the mean scale and scores 0. Starters as before (by the served level). Pick-right pairs: the mean control's values within 10%. The stack for non-starters only (fitted on their rows), starters at the control. | 2026-12-23T18:35:31 | RERUN, replaces the first result: that run was void (mean_frame.py returned the served values, a median fit has no offsets to remove, so it repeated round 1 exactly and showed nothing new). Mean = the ridge fit. ROS sum +0.200% z 1.44, 5 of 6, 2026 z -1.7511516198233237, targeted z 1.7884169717556102; starters +0.000% z 0.0; weekly +0.140% z 2.67; pick-right +0.64 pts z 2.44; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| ros_stack_mean | live_source_mean | diagnostic | MEAN BASIS (round 3, registered after rounds 1 and 2 were seen): N and neutral are the same origin models' predictions before the median offsets (own_model's mean fit; scripts/dev/rosstack/mean_frame.py), the scale of the board's rest-of-season sums; on his bye next week the mean level stands in for N; S and its stand-in rule are unchanged (under 2 games: the mean level). The control is 0.5 N + 0.5 neutral on the mean scale and scores 0. Starters as before (by the served level). Pick-right pairs: the mean control's values within 10%. The primary's rule with S from own_model's om_ppg (om_g >= 2, else the mean level). | 2026-12-23T18:35:31 | RERUN, replaces the first result: that run was void (mean_frame.py returned the served values, a median fit has no offsets to remove, so it repeated round 1 exactly and showed nothing new). Mean = the ridge fit. ROS sum +0.320% z 1.66, 6 of 6, 2026 z 0.3190157427748204, targeted z 0.4137516640434792; starters +0.134% z 0.41; weekly +0.140% z 1.9; pick-right +1.03 pts z 3.23; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| ros_stack_mean | in_sample_mean | diagnostic | MEAN BASIS (round 3, registered after rounds 1 and 2 were seen): N and neutral are the same origin models' predictions before the median offsets (own_model's mean fit; scripts/dev/rosstack/mean_frame.py), the scale of the board's rest-of-season sums; on his bye next week the mean level stands in for N; S and its stand-in rule are unchanged (under 2 games: the mean level). The control is 0.5 N + 0.5 neutral on the mean scale and scores 0. Starters as before (by the served level). Pick-right pairs: the mean control's values within 10%. The plateau value on 2021-26 scored on 2021-26; in sample, never adoptable. | 2026-12-23T18:35:31 | RERUN, replaces the first result: that run was void (mean_frame.py returned the served values, a median fit has no offsets to remove, so it repeated round 1 exactly and showed nothing new). Mean = the ridge fit. ROS sum +0.360% z 2.77, 6 of 6, 2026 z 0.09165490351211728, targeted z -0.00024371328130094014; starters -0.000% z -0.0; weekly +0.240% z 5.08; pick-right +1.18 pts z 4.05; adopt False (not the pre-registered primary variant (diagnostic variant)) |

Every spec starts with the same frame and grid sentences (omitted above; in full in `scripts/dev/rosstack/register.py` and the registry file). `ros_stack_mean` shows its rerun; the void first results are in the registry file.
