# Rule 1's share split by games played, derived (23 Dec 2026)

Owner, 23 Dec 2026: "Our thumb sucking value can't be what we use. It must be derived from data. I think the test groups are too massive and should be done better." This job follows `reports/derivation_protocol.md` (on `claude/derive-constants`) and continues `reports/research_share_split.md`, which found the 75/25 split right from a player's 4th game and too season-heavy in games 1-3.

Code: `scripts/dev/recency/split_games.py` (offline, numpy). Registry: `reports/registry/share_games_20261223.jsonl` (four registrations, each committed before its scores: 821b17d the forms and grids, then the Hill extension, the pooled-positions gate and the gate's points grid). Switch: `model.SHARE_SPLIT_TUNED` (off), `SHARE_SPLIT_POS`, `SEASON_SHARE_BY_GAMES`, `SEASON_CARRY_BY_GAMES`. Test: `tests/test_share_split.py` (in the gate, numpy hidden).

## Verdict

**The season share earns its weight only once the season holds games the window does not already hold.** In a player's first two games "the season" is one or two games the 4-game window already counts at its heaviest weights (with last season's games filling the rest), so adding it at 75% only throws last season away. From his third or fourth game the data picks a season weight of 0.75 to 0.8, at WR, TE and RB alike. So the derived form is a step, not a slope:

| Share | Today | Derived (season weight, from which healthy game this season) | Three readings | On the next game's share, 2022-26 | 2026 | Base MAE (one refit, 2021-26) | Pick-right all / close |
|---|---|---|---|---|---|---|---|
| WR targets | 0.75 from game 1 | **window alone, then 0.75 from his 3rd game** | nested 0.75 from 3 (pooled rows; WR alone 0.70 from 3); pooled optimum 0.75 from 3, b [0.70, 0.80], m [3, 4]; plateau centre 0.75 from 4 | +1.15% (z 6.3), 5/5 | +2.10% (z 4.3) | +0.00% (z 0.6); games 1-3 +0.04% (z 2.5) | +0.02 / +0.09 |
| TE targets | 0.75 from game 1 | **the same: 0.75 from his 3rd game** | TE alone: nested 0.75 from 3, optimum 0.75 from 5, b [0.60, 0.85], m [3, 5]; not 2 SE from the pooled value | +0.75% (z 3.6), 5/5 | +1.39% (z 2.5) | +0.02% (z 1.2); games 1-3 +0.03% (z 0.6) | +0.07 / +0.13 |
| RB targets | window alone (0) | **window alone, then 0.75 from his 4th game** | RB alone: nested 0.8 from 4, optimum 0.8 from 4, b [0.75, 0.95], m [3, 5]; b not 2 SE from the pooled 0.75; from the 3rd game fails RB's games-1-3 bar (z -1.1) | +2.79% (z 6.4), 5/5 | +2.84% (z 2.8) | -0.01% (z -0.4); games 1-3 -0.01% (z -0.6) | -0.04 / +0.01 |
| RB carries | window alone (0) | **window alone, then 0.35 from his 6th game** | nested 0.35 from 6; optimum 0.35 from 6, b [0.30, 0.45], m [5, 8]; plateau centre 0.375 from 7 | +0.80% (z 3.4), 5/5 | +0.36% (z 0.7) | -0.00% (z -0.2); games 1-3 -0.01% (z -1.1, rows the form does not move) | +0.03 / +0.06 |

All four together, one refit: WR +0.00% (z 0.6), TE +0.02% (z 1.2), RB -0.01% (z -0.5); 2026 z +0.7, +1.7, +0.2; games 1-3 z +2.5, +0.6, -0.9.

Every form the brief named, per position (share: % of the next-game share error gained against today's, 2022-26, nested where the form has a free value; Base: % of points MAE, 2021-26 for a fixed form; pick-right: points of a per cent in a week's top 36 WR / 12 TE / 24 RB, all pairs / close pairs):

| Position | Form | Value picked for 2026 (earlier seasons' picks) | Share MAE | z | 2026 | Base MAE | z | Pick-right |
|---|---|---|---|---|---|---|---|---|
| WR targets | (a) today, 0.75 from game 1 | - | 0 | - | 0 | 0 | - | 0 / 0 |
| | (b) 14 Dec gate, 0.75 from 4 | fixed | +1.09% | 5.7 | +1.99% | +0.00% | 0.5 | -0.00 / +0.02 |
| | (c) smooth n/(n+k), the registered primary | smax 1, k 4 (6, 4, 4, 4) | +0.84% | 5.7 | +1.55% | +0.00% | 0.5 | +0.03 / +0.09 |
| | (d) cells 1-3 / 4-7 / 8+ | 0 / 0.8 / 0.7 (on points 0 / 1 / 0) | +1.05% | 5.5 | +1.96% | +0.01% (its own nested pick) | 1.2 | not scored |
| | one weight (the last job's form) | 0.55 | +0.20% | 2.1 | +0.56% | +0.01% (0.5: z 1.0) | | +0.03 / +0.07 |
| | **derived: 0.75 from 3** | pooled nested | **+1.15%** | 6.3 | +2.10% | +0.00% | 0.6 | +0.02 / +0.09 |
| TE targets | (b) 0.75 from 4 | fixed | +0.74% | 3.4 | +1.54% | +0.01% | 0.7 | +0.03 / +0.04 |
| | (c) smooth | smax 1, k 4 (3, 3, 4, 4) | +0.75% | 4.6 | +1.53% | +0.01% | 0.6 | +0.02 / -0.02 |
| | (d) cells | 0 / 0.55 / 0.8 (on points 0.6 / 1 / 1) | +0.85% | 3.5 | +1.93% | -0.04% (its own nested pick) | -1.9 | not scored |
| | Hill (the extension's pick at TE) | smax 1, k 5, p 2 | +0.78% | 3.6 | +1.80% | not refitted | | |
| | **derived: 0.75 from 3** | pooled nested | **+0.75%** | 3.6 | +1.39% | +0.02% | 1.2 | +0.07 / +0.13 |
| RB targets | (b) 0.75 from 4 = **derived** | fixed; RB's own nested pick 0.8 from 4 | **+2.79%** | 6.4 | +2.84% | -0.01% | -0.4 | -0.04 / +0.01 |
| | (c) smooth | smax 1, k 4 (every season) | +2.23% | 5.5 | +1.93% | -0.01% | -0.4 | -0.02 / +0.03 |
| | (d) cells | 0 / 0.85 / 0.8 (on points 1 / 0 / 0.25) | +2.72% | 5.4 | +2.90% | +0.01% (its own nested pick) | 0.5 | not scored |
| | the pooled pick, 0.75 from 3 | fixed | +2.70% | 6.1 | +2.62% | -0.01% | -0.5 | -0.03 / -0.01 |
| RB carries | (b) 0.75 from 4 | fixed | -0.61% | -1.2 | -0.34% | -0.01% | -0.9 | +0.08 / +0.15 |
| | (c) smooth | smax 1, k 24 (24, 16, 16; 0.9 k 16) | +0.72% | 3.2 | +0.49% | level (1 k 8: z -0.6) | | +0.04 / +0.08 |
| | (d) cells | 0.1 / 0.1 / 0.4 (on points 1 / 0 / 1) | +0.76% | 3.2 | +0.69% | -0.01% (its own nested pick) | -0.9 | not scored |
| | **derived: 0.35 from 6** | nested | **+0.80%** | 3.4 | +0.36% | -0.00% | -0.2 | +0.03 / +0.06 |

Reading it:

- **On the share (rule 1's own quantity) the step wins clearly and the registered smooth form loses to it.** The smooth form's best `smax` sat on its bound of 1 at every target share, and the best single weight by game count jumps from 0 at games 1-2 to 0.65-0.9 from game 3-4 (WR: 0, 0, 0.8, 0.65, 0.9; RB: 0, 0, 0, 0.8, 1.0). Following the protocol ("a grid edge is never the answer"), the family was extended to s(n) = smax x n^p / (n^p + k^p), registered before its scores with a fixed rule: a pick with p of 6 or more is a step, and the derived form is then the gate. WR and RB picked p 20 (the grid's steepest) in every season; pooled over the three positions p's interval is 6 to 20. The smooth form also fails the sound path at RB (games 1-3 -1.06%, z -4.7).
- **One target form for three positions.** Pooled, the nested pick and the pooled optimum are both 0.75 from the 3rd game (b 0.70 to 0.80, m 3 to 4; plateau centre 0.75 from 4). No position's own optimum is 2 SE away (WR z 0.0 / 0.0; TE b 0.0, m +1.8; RB b +0.7, m +1.5), so by the protocol's interaction rule they share it. The one exception is RB's start: scored fixed, "from the 3rd game" is -0.22% (z -1.1) on a back's games 1-3, under the registered band bar, and RB's own pick is the 4th game. So RB starts at 4.
- **0.75 is now a derived number, not an inherited one.** With the gate in place the data's own pick for the weight after it is 0.75 (pooled optimum; interval 0.70 to 0.80). The one weight the last job measured (0.55 to 0.60) was an average of "0 early" and "0.75 later".
- **RB carries are a different quantity with a different answer:** a short memory (0.35 season, and only from game 6). The 14 Dec gate applied to carries loses (-0.61%; games 4-7 -2.2%, z -2.4).
- **Starters against the rest:** the derived target form gains more in a week's starters than in the rest at WR (+1.39% v +1.01%) and RB (+3.84% v +1.75%); at TE the top 12 is thin and level (+0.47%, z 1.0) and the gain is in the rest (+0.84%, z 3.6).
- **On points the split cannot be derived at all, in either direction.** Every one of 126 grid refits (252 position results) is within 0.03% of today's error; for the smooth grid the plateau (cells within 1 SE of the best) is the whole grid at RB and 20 of 24 cells at TE, the bootstrap interval of the best weight is 0 to 1, and the per-band picks on points are noise (WR 0 / 1 / 0, TE 0.6 / 1 / 1, RB 1 / 0 / 0.25, each within 0.04% of today's). WR leans to the window alone by +0.03% (z 2.1 as a fixed cell; nested +0.02%, z 1.6), all of it in games 1-3 (+0.07%, z 2.6), the same direction as the gate. Pick-right moves by 0.2 points of a per cent at most. So the value is derived on the quantity it computes, and points and pick-right only confirm it does no harm.
- **Sound path, by the registered bars.** Share: pooled, 2026 and every games band z >= -1 at each position with the form scored fixed: passes at all four (lowest: RB carries 2026 z +0.7, games 4-7 z +0.3). Base refit: pooled, 2026 and games 1-3 z >= -1: WR and TE pass; RB passes by a hair (games 1-3 z -0.9; top 24 -0.03%, z -1.4, outside the registered bar but worth knowing). Two refit-only wobbles on rows whose shares do not change: WR games 8+ -0.02% (z -2.3, 0.001 points, the same wobble the 14 Dec study saw), RB carries games 1-3 (z -1.1).
- **Served (Blend) MAE was not run.** It needs the feature stores rebuilt under the new shares and every member refitted (hours, and files that belong on `blend-train`); no subset estimate is honest because the trees move by seed more than this change moves them. The evidence on record is 14 Dec's refit of nearly the same form (`research_recency_weight.md` on `origin/claude/recency-weight`, section 6): the gate from game 4 at WR -0.01% (z -0.3), TE +0.02% (z 0.6), both passing the sound path; with RB's target share added, RB -0.05% (z -1.6; 2026 z -2.1), a failure the report put down to one tree seed (the seed yardstick alone moved RB by 0.09% in a season). **So WR and TE are ready for the owner's word; RB needs the Blend check on three seeds first.** `SHARE_SPLIT_POS` lets the switch go on at WR and TE alone.

**Nothing live changes.** `model.SHARE_SPLIT_TUNED = False`. Turning it on changes `vol`, `share`, `carry_share` and `exp_targets` on RB, WR and TE rows in a player's early games (and a back's all season), which the Base model and the Blend's stores read: **`FIELDS_VERSION` 18 -> 19, training rows and Blend stores rebuilt, merge, then the stores pushed to `blend-train`; the owner approves.** `tests/test_share_split.py` refuses the switch on at version 18. Expected gain on points: none measurable. What changes is what the page shows as expected targets and shares in September and after a long absence: about 3% closer to the next game in a receiver's games 1-3 (WR +3.06%, TE +2.30% on those rows), and 3 to 6% closer for a back's target share from game 4.

## 1. Method, against the protocol

- **Rows.** Rolling origin 2021-26; the share rows are every week a player was healthy in his next game (9,257 WR, 5,841 TE, 4,785 RB rows with at least one season game behind them; rows with none read the window under every form). Paired differences, SEs clustered by team-game, seasons pooled equally. "Games" is his healthy games this season before the week, the count `model.role`'s season share is built on.
- **Three readings of every value** (protocol 1): the nested walk-forward pick (2021-25's pick is 2026's), the pooled optimum with a bootstrap 5-95% interval (300 draws, team-games resampled inside each season), and the plateau centre (median of the grid values within 1 SE of the best). Today's value is only the control.
- **Segments** (protocol 2): position; games bands 1-3 / 4-7 / 8+ (1,467 to 3,274 rows each, none thin) with an interaction test of each band's optimum against the all-rows one; nine game-count cells for the curve (each 300+ rows); a week's starters (top 24 RB / 36 WR / 12 TE by the served Base number) against the rest; QB change, teammate out and new team on points. Week bands were not cut separately: games played is the week band for a healthy player, and it is the variable under test.
- **Grids** (protocol 3): one weight 0 to 1 in steps of 0.05 (21 points); gate weight 0.05 to 1 in 0.05 x start game 2, 3, 4, 5, 6, 7, 8, 10 (refined from 0.1 steps after the first tables); smooth smax 0.1 to 1 x k 0 to 32 (143 cells); Hill smax x k x p 1 to 20 (756 cells). Edges: smax 1 and a weight of 0 are the quantity's bounds; the smooth form's edge led to the Hill extension; p 20 is a step for every k on the grid, so a steeper p is the same form.
- **Objectives** (protocol 4): the next healthy game's share (what the constant computes); Base MAE with `vol` recomputed exactly and the Base refitted every week (126 grid refits and 4 confirm refits; control 0.000001 points, float32 rounding); pick-right (`scripts/pairwise.py`) on every refit. Served MAE: not run (above).
- **Registered before scoring:** (1) flat, 14 Dec gate, smooth (primary), cells; (2) after the smooth form hit its bound, the Hill extension and its rule; (3) the pooled-positions gate and its rule; (4) the gate's cross grid on points. Each was committed before its scores; every variant run is in the registry and in the tables below.
- **Deviations, stated:** the registered primary (smooth) is not the derived form: it lost to the registered extension and fails the sound path at RB. The points grid for the gate is a cross through the share pick (12 refits a quantity), not a full grid. The first share table ran before the starters mask existed and was re-run unchanged with it.

## 2. Why a step and not a slope

`model.role`'s window is the last 4 healthy games weighted 4-3-2-1, with last season's games (at half weight) filling it while this season has fewer than 4. In games 1-2 the season share is those same one or two games at equal weight and nothing else, so 75% on it mostly removes last season's games, which still predict a receiver's share (window alone: WR +2.9%, TE +2.2% on games 1-3). From the 3rd or 4th game the season share starts to hold information the window weights down or drops, and its weight goes straight to about 0.75. A back's carry share is the opposite: the role itself moves within a season, so the window stays nearly alone until mid-season and the season never gets more than about 0.4.

## 3. The next game's share (rule 1's own quantity)

How to read each block: the first table is one weight, on all rows and inside each games band, with the three readings; "Interaction" is each band's optimum against the all-rows one in bootstrap SEs; "Best one weight by games played" is the curve; the second table scores every form against today's on 2022-26 (a nested form is scored each season at the value picked on the seasons before it; "fixed" forms are scored as written), with the games bands and a week's starters against the rest; then each family's pooled optimum, interval and plateau, and the season weight it implies at 1 to 12 games. Positive is better than today's.

### WR targets: next-game share: 9257 rows, today flat 0.75, error 0.0632

| Rows | n | nested picks 2022..26 | nested v today 2022-26 | pooled optimum [5%, 95%] v today | plateau centre (range) |
|---|---|---|---|---|---|
| all games (one weight) | 9257 | 0.5, 0.6, 0.65, 0.55, 0.55 | +0.20% (z +2.1); 26 +0.56% (z +2.4) | 0.55 [0.45, 0.6] +0.27% (z +2.9) | 0.5 (0.45-0.55) |
| games 1-3 | 3101 | 0, 0, 0, 0, 0 | +2.89% (z +5.6); 26 +3.77% (z +3.9) | 0 [0, 0] (grid edge) +2.85% (z +6.1) | 0 (0-0) |
| games 4-7 | 3227 | 0.65, 0.75, 0.8, 0.8, 0.8 | -0.01% (z -0.3); 26 -0.02% (z -0.2) | 0.8 [0.65, 0.95] +0.01% (z +0.2) | 0.775 (0.6-0.95) |
| games 8+ | 2929 | 0.65, 0.75, 0.75, 0.7, 0.7 | -0.13% (z -1.7); 26 -0.22% (z -0.9) | 0.75 [0.6, 0.8525] +0.00% (z +0.0) | 0.725 (0.6-0.85) |

Interaction (a band keeps its own weight only if its optimum is 2+ SE from the all-rows one): games 1-3 0 v 0.55, z -12.5; games 4-7 0.8 v 0.55, z +2.3; games 8+ 0.75 v 0.55, z +2.3
Best one weight by games played [5%, 95%]: 1: 0 [0, 0]; 2: 0 [0, 0]; 3: 0.8 [0.2975, 1]; 4: 0.65 [0.4, 1]; 5: 0.9 [0.6475, 1]; 6-7: 0.8 [0.6, 0.95]; 8-9: 0.7 [0.55, 0.95]; 10-11: 0.5 [0.45, 1]; 12+: 0.9 [0.7, 1]

| Form | value for 2026 (nested picks 2022..25 before it) | 2022-26 v today | won | 2026 | games 1-3 | games 4-7 | games 8+ | a week's starters (top 24 RB / 36 WR / 12 TE) | the rest |
|---|---|---|---|---|---|---|---|---|---|
| flat (nested) | **flat 0.55** (0.5, 0.6, 0.65, 0.55) | +0.20% (z +2.1) | 5/5 | +0.56% (z +2.4) | +1.04% (z +7.6) | -0.21% (z -1.5) | -0.51% (z -1.8) | -0.02% (z -0.1) | +0.34% (z +3.0) |
| gate (nested) | **gate 0.7 from 3** (0.65 from 3, 0.75 from 3, 0.8 from 3, 0.7 from 3) | +1.08% (z +5.8) | 5/5 | +2.08% (z +4.2) | +3.04% (z +6.1) | -0.03% (z -0.7) | -0.21% (z -2.5) | +1.30% (z +4.5) | +0.94% (z +4.2) |
| smooth (nested, PRIMARY) | **smooth 1 k 4** (1 k 6, 1 k 4, 1 k 4, 1 k 4) | +0.84% (z +5.7) | 5/5 | +1.55% (z +4.0) | +2.42% (z +6.4) | -0.18% (z -1.2) | -0.07% (z -0.7) | +0.84% (z +3.6) | +0.85% (z +4.7) |
| hill (nested, extension's primary) | **hill 0.7 k 2.5 p 20** (0.6 k 2.5 p 20, 0.75 k 2.5 p 20, 0.8 k 2.5 p 20, 0.7 k 2.5 p 20) | +1.05% (z +5.7) | 5/5 | +2.07% (z +4.2) | +3.02% (z +6.0) | -0.04% (z -0.7) | -0.26% (z -2.6) | +1.27% (z +4.4) | +0.93% (z +4.0) |
| cells 1-3/4-7/8+ (nested) | **0/0.8/0.7** (0/0.65/0.65, 0/0.75/0.75, 0/0.8/0.75, 0/0.8/0.7) | +1.05% (z +5.5) | 5/5 | +1.96% (z +3.7) | +2.89% (z +5.6) | -0.01% (z -0.3) | -0.13% (z -1.7) | +1.29% (z +4.3) | +0.91% (z +3.9) |
| gate 0.75 from 4 (fixed) | fixed | +1.09% (z +5.7) | 5/5 | +1.99% (z +3.8) | +2.89% (z +5.6) | +0.00% (z +0.0) | +0.00% (z +0.0) | +1.34% (z +4.5) | +0.94% (z +4.0) |
| gate 0.7 from 3 (fixed) | fixed | +1.14% (z +6.2) | 5/5 | +2.08% (z +4.2) | +3.05% (z +6.1) | -0.03% (z -0.8) | -0.05% (z -0.7) | +1.31% (z +4.6) | +1.03% (z +4.6) |
| gate 0.75 from 3 (fixed) | fixed | +1.15% (z +6.3) | 5/5 | +2.10% (z +4.3) | +3.06% (z +6.1) | +0.00% (z +0.0) | +0.00% (z +0.0) | +1.39% (z +4.9) | +1.01% (z +4.5) |
| gate 0.8 from 4 (fixed) | fixed | +1.09% (z +5.7) | 5/5 | +2.00% (z +3.8) | +2.89% (z +5.6) | +0.01% (z +0.4) | +0.00% (z +0.1) | +1.39% (z +4.7) | +0.90% (z +3.8) |
| hill 1 k 5 p 2 (fixed) | fixed | +1.02% (z +5.5) | 5/5 | +1.84% (z +3.8) | +2.82% (z +5.9) | -0.19% (z -1.2) | +0.06% (z +0.7) | +1.12% (z +3.9) | +0.96% (z +4.3) |

smooth: pooled optimum smooth 1 k 4 (+0.86% (z +6.8) v today, 2021-26); [5%, 95%] smax (1.0, 1.0), k (4.0, 6.0); plateau 3 of 143 cells, centre smax 1, k 4; on the grid's edge: smax.
  season weight by games played, optimum [5%, 95%] (plateau range): 1: 0.20 [0.14, 0.20] (0.14-0.20); 2: 0.33 [0.25, 0.33] (0.25-0.33); 3: 0.43 [0.33, 0.43] (0.33-0.43); 4: 0.50 [0.40, 0.50] (0.40-0.50); 6: 0.60 [0.50, 0.60] (0.50-0.60); 8: 0.67 [0.57, 0.67] (0.57-0.67); 12: 0.75 [0.67, 0.75] (0.67-0.75)

gate: pooled optimum gate 0.75 from 3 (+1.11% (z +6.9) v today, 2021-26); [5%, 95%] b (0.65, 0.8), m (3.0, 4.0); plateau 4 of 160 cells, centre b 0.725, m 3.
  season weight by games played, optimum [5%, 95%] (plateau range): 1: 0.00 [0.00, 0.00] (0.00-0.00); 2: 0.00 [0.00, 0.00] (0.00-0.00); 3: 0.75 [0.00, 0.80] (0.65-0.80); 4: 0.75 [0.65, 0.80] (0.65-0.80); 6: 0.75 [0.65, 0.80] (0.65-0.80); 8: 0.75 [0.65, 0.80] (0.65-0.80); 12: 0.75 [0.65, 0.80] (0.65-0.80)

hill: pooled optimum hill 0.75 k 2.5 p 20 (+1.11% (z +6.9) v today, 2021-26); [5%, 95%] smax (0.7, 0.8), k (2.5, 4.0), p (10.0, 20.0); plateau 8 of 756 cells, centre smax 0.725, k 2.75, p 20; on the grid's edge: p.
  season weight by games played, optimum [5%, 95%] (plateau range): 1: 0.00 [0.00, 0.00] (0.00-0.00); 2: 0.01 [0.00, 0.01] (0.00-0.07); 3: 0.73 [0.13, 0.78] (0.35-0.78); 4: 0.75 [0.45, 0.80] (0.66-0.80); 6: 0.75 [0.60, 0.80] (0.70-0.80); 8: 0.75 [0.66, 0.80] (0.70-0.80); 12: 0.75 [0.70, 0.80] (0.70-0.80)

### TE targets: next-game share: 5841 rows, today flat 0.75, error 0.0468

| Rows | n | nested picks 2022..26 | nested v today 2022-26 | pooled optimum [5%, 95%] v today | plateau centre (range) |
|---|---|---|---|---|---|
| all games (one weight) | 5841 | 0.65, 0.65, 0.6, 0.6, 0.6 | +0.25% (z +2.8); 26 +0.66% (z +2.7) | 0.55 [0.45, 0.6] +0.26% (z +2.1) | 0.525 (0.45-0.6) |
| games 1-3 | 1760 | 0, 0.05, 0, 0, 0 | +2.21% (z +3.3); 26 +3.45% (z +2.7) | 0 [0, 0.15] (grid edge) +2.29% (z +3.7) | 0.1 (0-0.2) |
| games 4-7 | 2047 | 0.65, 0.6, 0.5, 0.55, 0.55 | +0.35% (z +1.8); 26 +0.87% (z +1.6) | 0.5 [0.35, 0.6] +0.33% (z +1.5) | 0.525 (0.4-0.65) |
| games 8+ | 2034 | 1, 0.95, 0.85, 0.85, 0.8 | -0.03% (z -0.1); 26 +0.18% (z +0.6) | 0.85 [0.7, 0.95] +0.08% (z +0.5) | 0.825 (0.7-0.95) |

Interaction (a band keeps its own weight only if its optimum is 2+ SE from the all-rows one): games 1-3 0 v 0.55, z -7.4; games 4-7 0.5 v 0.55, z -0.6; games 8+ 0.85 v 0.55, z +3.3
Best one weight by games played [5%, 95%]: 1: 0.1 [0, 0.2]; 2: 0 [0, 0]; 3: 0.45 [0, 1]; 4: 0.3 [0, 0.5]; 5: 0.75 [0.5, 1]; 6-7: 0.5 [0.35, 0.6]; 8-9: 0.75 [0.5475, 0.9]; 10-11: 0.8 [0.2975, 1]; 12+: 0.8 [0.5475, 1]

| Form | value for 2026 (nested picks 2022..25 before it) | 2022-26 v today | won | 2026 | games 1-3 | games 4-7 | games 8+ | a week's starters (top 24 RB / 36 WR / 12 TE) | the rest |
|---|---|---|---|---|---|---|---|---|---|
| flat (nested) | **flat 0.6** (0.65, 0.65, 0.6, 0.6) | +0.25% (z +2.8) | 5/5 | +0.66% (z +2.7) | +0.62% (z +5.0) | +0.29% (z +2.1) | -0.28% (z -1.2) | +0.06% (z +0.3) | +0.31% (z +3.3) |
| gate (nested) | **gate 0.75 from 3** (0.8 from 4, 0.85 from 3, 0.75 from 3, 0.75 from 3) | +0.69% (z +3.3) | 5/5 | +1.39% (z +2.5) | +2.19% (z +3.3) | -0.08% (z -1.6) | -0.01% (z -0.2) | +0.30% (z +0.6) | +0.82% (z +3.4) |
| smooth (nested, PRIMARY) | **smooth 1 k 4** (1 k 3, 1 k 3, 1 k 4, 1 k 4) | +0.75% (z +4.6) | 5/5 | +1.53% (z +3.3) | +1.92% (z +4.1) | +0.29% (z +1.9) | -0.03% (z -0.3) | +0.38% (z +1.0) | +0.87% (z +4.8) |
| hill (nested, extension's primary) | **hill 1 k 5 p 2** (1 k 5 p 4, 0.9 k 3.5 p 3, 0.75 k 2.5 p 20, 0.8 k 4 p 4) | +0.78% (z +3.6) | 5/5 | +1.80% (z +3.2) | +2.13% (z +3.3) | +0.15% (z +1.0) | +0.03% (z +0.2) | +0.15% (z +0.3) | +0.98% (z +4.0) |
| cells 1-3/4-7/8+ (nested) | **0/0.55/0.8** (0/0.65/1, 0.05/0.6/0.95, 0/0.5/0.85, 0/0.55/0.85) | +0.85% (z +3.5) | 5/5 | +1.93% (z +3.1) | +2.21% (z +3.3) | +0.35% (z +1.8) | -0.03% (z -0.1) | +0.55% (z +1.0) | +0.94% (z +3.5) |
| gate 0.75 from 4 (fixed) | fixed | +0.74% (z +3.4) | 5/5 | +1.54% (z +2.7) | +2.23% (z +3.3) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.39% (z +0.8) | +0.86% (z +3.5) |
| gate 0.7 from 3 (fixed) | fixed | +0.78% (z +3.7) | 5/5 | +1.47% (z +2.7) | +2.30% (z +3.5) | +0.12% (z +2.3) | -0.09% (z -1.0) | +0.45% (z +0.9) | +0.88% (z +3.8) |
| gate 0.75 from 3 (fixed) | fixed | +0.75% (z +3.6) | 5/5 | +1.39% (z +2.5) | +2.30% (z +3.5) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.47% (z +1.0) | +0.84% (z +3.6) |
| gate 0.8 from 4 (fixed) | fixed | +0.71% (z +3.2) | 5/5 | +1.45% (z +2.5) | +2.23% (z +3.3) | -0.12% (z -2.4) | +0.05% (z +0.6) | +0.38% (z +0.8) | +0.81% (z +3.3) |
| hill 1 k 5 p 2 (fixed) | fixed | +0.87% (z +4.0) | 5/5 | +1.80% (z +3.2) | +2.20% (z +3.5) | +0.32% (z +1.6) | +0.06% (z +0.5) | +0.37% (z +0.7) | +1.02% (z +4.3) |

smooth: pooled optimum smooth 1 k 4 (+0.75% (z +4.9) v today, 2021-26); [5%, 95%] smax (1.0, 1.0), k (3.950000000000001, 6.0); plateau 5 of 143 cells, centre smax 1, k 6; on the grid's edge: smax.
  season weight by games played, optimum [5%, 95%] (plateau range): 1: 0.20 [0.14, 0.20] (0.11-0.20); 2: 0.33 [0.25, 0.33] (0.20-0.33); 3: 0.43 [0.33, 0.43] (0.27-0.43); 4: 0.50 [0.40, 0.50] (0.33-0.50); 6: 0.60 [0.50, 0.60] (0.43-0.60); 8: 0.67 [0.57, 0.67] (0.50-0.67); 12: 0.75 [0.67, 0.75] (0.60-0.75)

gate: pooled optimum gate 0.75 from 5 (+0.81% (z +3.9) v today, 2021-26); [5%, 95%] b (0.6, 0.85), m (3.0, 5.0); plateau 16 of 160 cells, centre b 0.7, m 4.
  season weight by games played, optimum [5%, 95%] (plateau range): 1: 0.00 [0.00, 0.00] (0.00-0.00); 2: 0.00 [0.00, 0.00] (0.00-0.00); 3: 0.00 [0.00, 0.75] (0.00-0.80); 4: 0.00 [0.00, 0.75] (0.00-0.80); 6: 0.75 [0.60, 0.85] (0.55-0.85); 8: 0.75 [0.60, 0.85] (0.55-0.85); 12: 0.75 [0.60, 0.85] (0.55-0.85)

hill: pooled optimum hill 0.9 k 5 p 3 (+0.87% (z +4.2) v today, 2021-26); [5%, 95%] smax (0.6, 1.0), k (2.5, 6.0), p (2.0, 20.0); plateau 35 of 756 cells, centre smax 0.8, k 4, p 4.
  season weight by games played, optimum [5%, 95%] (plateau range): 1: 0.01 [0.00, 0.04] (0.00-0.04); 2: 0.05 [0.00, 0.14] (0.00-0.14); 3: 0.16 [0.00, 0.58] (0.00-0.28); 4: 0.30 [0.16, 0.60] (0.15-0.52); 6: 0.57 [0.45, 0.80] (0.45-0.80); 8: 0.72 [0.60, 0.85] (0.60-0.80); 12: 0.84 [0.60, 0.94] (0.60-0.94)

### RB targets: next-game share: 4785 rows, today flat 0, error 0.0488

| Rows | n | nested picks 2022..26 | nested v today 2022-26 | pooled optimum [5%, 95%] v today | plateau centre (range) |
|---|---|---|---|---|---|
| all games (one weight) | 4785 | 0.6, 0.55, 0.55, 0.6, 0.55 | +1.41% (z +3.6); 26 +0.91% (z +0.9) | 0.55 [0.4, 0.65] +1.42% (z +4.1) | 0.525 (0.4-0.65) |
| games 1-3 | 1663 | 0, 0, 0, 0, 0 | +0.00% (z +0.0); 26 +0.00% (z +0.0) | 0 [0, 0] (grid edge) +0.00% (z +0.0) | 0 (0-0) |
| games 4-7 | 1655 | 0.8, 0.7, 0.8, 0.85, 0.85 | +3.53% (z +4.4); 26 +4.79% (z +2.3) | 0.9 [0.7, 1] +3.41% (z +4.3) | 0.85 (0.7-1) |
| games 8+ | 1467 | 1, 0.95, 0.95, 0.9, 0.8 | +5.57% (z +3.3); 26 +8.55% (z +1.4) | 0.75 [0.65, 0.95] +5.96% (z +4.5) | 0.85 (0.7-1) |

Interaction (a band keeps its own weight only if its optimum is 2+ SE from the all-rows one): games 1-3 0 v 0.55, z -7.3; games 4-7 0.9 v 0.55, z +3.0; games 8+ 0.75 v 0.55, z +1.7
Best one weight by games played [5%, 95%]: 1: 0 [0, 0]; 2: 0 [0, 0]; 3: 0 [0, 0.6]; 4: 0.8 [0.35, 1]; 5: 1 [0.7975, 1]; 6-7: 0.8 [0.6, 1]; 8-9: 0.9 [0.65, 1]; 10-11: 0.75 [0.35, 1]; 12+: 0.7 [0.55, 0.85]

| Form | value for 2026 (nested picks 2022..25 before it) | 2022-26 v today | won | 2026 | games 1-3 | games 4-7 | games 8+ | a week's starters (top 24 RB / 36 WR / 12 TE) | the rest |
|---|---|---|---|---|---|---|---|---|---|
| flat (nested) | **flat 0.55** (0.6, 0.55, 0.55, 0.6) | +1.41% (z +3.6) | 5/5 | +0.91% (z +0.9) | -3.04% (z -5.9) | +3.09% (z +5.4) | +5.20% (z +4.5) | +2.11% (z +3.4) | +0.72% (z +1.6) |
| gate (nested) | **gate 0.8 from 4** (0.95 from 5, 0.9 from 5, 0.85 from 4, 0.85 from 4) | +2.73% (z +5.5) | 5/5 | +2.86% (z +2.7) | +0.00% (z +0.0) | +3.39% (z +4.0) | +5.71% (z +3.4) | +3.78% (z +4.7) | +1.69% (z +3.0) |
| smooth (nested, PRIMARY) | **smooth 1 k 4** (1 k 4, 1 k 4, 1 k 4, 1 k 4) | +2.23% (z +5.5) | 5/5 | +1.93% (z +2.1) | -1.06% (z -4.7) | +3.12% (z +5.3) | +5.65% (z +3.9) | +3.07% (z +4.7) | +1.40% (z +3.1) |
| hill (nested, extension's primary) | **hill 0.8 k 3.5 p 20** (1 k 4 p 20, 0.9 k 4 p 10, 0.9 k 4 p 20, 0.9 k 3.5 p 20) | +2.68% (z +5.3) | 5/5 | +2.85% (z +2.7) | -0.00% (z -0.1) | +3.35% (z +3.9) | +5.61% (z +3.3) | +3.75% (z +4.6) | +1.62% (z +2.8) |
| cells 1-3/4-7/8+ (nested) | **0/0.85/0.8** (0/0.8/1, 0/0.7/0.95, 0/0.8/0.95, 0/0.85/0.9) | +2.72% (z +5.4) | 5/5 | +2.90% (z +2.7) | +0.00% (z +0.0) | +3.53% (z +4.4) | +5.57% (z +3.3) | +3.80% (z +4.6) | +1.67% (z +2.9) |
| gate 0.75 from 4 (fixed) | fixed | +2.79% (z +6.4) | 5/5 | +2.84% (z +2.8) | +0.00% (z +0.0) | +3.51% (z +4.7) | +5.79% (z +3.8) | +3.84% (z +5.5) | +1.75% (z +3.5) |
| gate 0.7 from 3 (fixed) | fixed | +2.67% (z +6.5) | 5/5 | +2.57% (z +2.6) | -0.20% (z -1.1) | +3.42% (z +4.9) | +5.72% (z +4.0) | +3.63% (z +5.4) | +1.73% (z +3.7) |
| gate 0.75 from 3 (fixed) | fixed | +2.70% (z +6.1) | 5/5 | +2.62% (z +2.5) | -0.22% (z -1.1) | +3.51% (z +4.7) | +5.79% (z +3.8) | +3.69% (z +5.2) | +1.72% (z +3.4) |
| gate 0.8 from 4 (fixed) | fixed | +2.80% (z +6.1) | 5/5 | +2.86% (z +2.7) | +0.00% (z +0.0) | +3.56% (z +4.5) | +5.75% (z +3.6) | +3.89% (z +5.2) | +1.72% (z +3.3) |
| hill 1 k 5 p 2 (fixed) | fixed | +2.45% (z +5.8) | 5/5 | +2.31% (z +2.7) | -0.27% (z -3.0) | +2.99% (z +5.3) | +5.60% (z +3.6) | +3.39% (z +4.9) | +1.53% (z +3.3) |

smooth: pooled optimum smooth 1 k 4 (+2.28% (z +6.2) v today, 2021-26); [5%, 95%] smax (1.0, 1.0), k (3.0, 6.0); plateau 2 of 143 cells, centre smax 1, k 5; on the grid's edge: smax.
  season weight by games played, optimum [5%, 95%] (plateau range): 1: 0.20 [0.14, 0.25] (0.14-0.20); 2: 0.33 [0.25, 0.40] (0.25-0.33); 3: 0.43 [0.33, 0.50] (0.33-0.43); 4: 0.50 [0.40, 0.57] (0.40-0.50); 6: 0.60 [0.50, 0.67] (0.50-0.60); 8: 0.67 [0.57, 0.73] (0.57-0.67); 12: 0.75 [0.67, 0.80] (0.67-0.75)

gate: pooled optimum gate 0.8 from 4 (+2.84% (z +6.9) v today, 2021-26); [5%, 95%] b (0.7475, 0.95), m (3.0, 5.0); plateau 5 of 160 cells, centre b 0.85, m 4.
  season weight by games played, optimum [5%, 95%] (plateau range): 1: 0.00 [0.00, 0.00] (0.00-0.00); 2: 0.00 [0.00, 0.00] (0.00-0.00); 3: 0.00 [0.00, 0.80] (0.00-0.00); 4: 0.80 [0.00, 0.90] (0.75-0.95); 6: 0.80 [0.75, 0.95] (0.75-0.95); 8: 0.80 [0.75, 0.95] (0.75-0.95); 12: 0.80 [0.75, 0.95] (0.75-0.95)

hill: pooled optimum hill 0.8 k 3.5 p 20 (+2.84% (z +6.9) v today, 2021-26); [5%, 95%] smax (0.75, 1.0), k (3.0, 4.0), p (10.0, 20.0); plateau 12 of 756 cells, centre smax 0.85, k 3.5, p 20; on the grid's edge: p.
  season weight by games played, optimum [5%, 95%] (plateau range): 1: 0.00 [0.00, 0.00] (0.00-0.00); 2: 0.00 [0.00, 0.00] (0.00-0.02); 3: 0.04 [0.00, 0.45] (0.00-0.45); 4: 0.75 [0.38, 0.90] (0.38-0.90); 6: 0.80 [0.75, 0.92] (0.75-0.90); 8: 0.80 [0.75, 0.99] (0.75-0.90); 12: 0.80 [0.75, 1.00] (0.75-0.90)

### RB carries: next-game share: 4785 rows, today flat 0, error 0.1118

| Rows | n | nested picks 2022..26 | nested v today 2022-26 | pooled optimum [5%, 95%] v today | plateau centre (range) |
|---|---|---|---|---|---|
| all games (one weight) | 4785 | 0.2, 0.25, 0.3, 0.25, 0.25 | +0.62% (z +2.9); 26 +0.69% (z +1.4) | 0.25 [0.2, 0.35] +0.61% (z +3.2) | 0.275 (0.2-0.35) |
| games 1-3 | 1663 | 0, 0, 0.2, 0.1, 0.1 | -0.04% (z -0.3); 26 +0.28% (z +1.1) | 0.15 [0, 0.3] +0.08% (z +0.5) | 0.15 (0-0.3) |
| games 4-7 | 1655 | 0.15, 0.15, 0.15, 0.1, 0.1 | +0.00% (z +0.0); 26 -0.02% (z -0.1) | 0.1 [0, 0.2] +0.04% (z +0.4) | 0.1 (0-0.2) |
| games 8+ | 1467 | 0.4, 0.45, 0.4, 0.4, 0.4 | +3.24% (z +3.0); 26 +6.07% (z +1.3) | 0.4 [0.35, 0.5] +3.07% (z +3.2) | 0.4 (0.3-0.5) |

Interaction (a band keeps its own weight only if its optimum is 2+ SE from the all-rows one): games 1-3 0.15 v 0.25, z -0.9; games 4-7 0.1 v 0.25, z -1.6; games 8+ 0.4 v 0.25, z +1.8
Best one weight by games played [5%, 95%]: 1: 0.2 [0.05, 0.35]; 2: 0 [0, 0.35]; 3: 0 [0, 0.35]; 4: 0 [0, 0.005]; 5: 0 [0, 0.25]; 6-7: 0.2 [0, 0.4]; 8-9: 0.4 [0.3, 0.55]; 10-11: 0.4 [0.15, 1]; 12+: 0.45 [0.35, 0.65]

| Form | value for 2026 (nested picks 2022..25 before it) | 2022-26 v today | won | 2026 | games 1-3 | games 4-7 | games 8+ | a week's starters (top 24 RB / 36 WR / 12 TE) | the rest |
|---|---|---|---|---|---|---|---|---|---|
| flat (nested) | **flat 0.25** (0.2, 0.25, 0.3, 0.25) | +0.62% (z +2.9) | 5/5 | +0.69% (z +1.4) | +0.04% (z +0.1) | -0.18% (z -0.6) | +2.67% (z +3.8) | +0.88% (z +2.8) | +0.38% (z +1.4) |
| gate (nested) | **gate 0.35 from 6** (0.4 from 8, 0.45 from 8, 0.35 from 5, 0.4 from 8) | +0.65% (z +2.7) | 5/5 | +0.36% (z +0.7) | +0.00% (z +0.0) | -0.28% (z -1.1) | +3.20% (z +3.2) | +1.06% (z +2.8) | +0.29% (z +1.0) |
| smooth (nested, PRIMARY) | **smooth 1 k 24** (1 k 24, 1 k 16, 1 k 16, 0.9 k 16) | +0.72% (z +3.2) | 5/5 | +0.49% (z +1.3) | +0.03% (z +0.5) | -0.08% (z -0.2) | +2.96% (z +3.6) | +1.15% (z +3.3) | +0.33% (z +1.2) |
| hill (nested, extension's primary) | **hill 0.4 k 6 p 10** (1 k 12 p 3, 0.7 k 8 p 4, 0.6 k 8 p 3, 0.4 k 6 p 10) | +0.74% (z +3.0) | 5/5 | +0.45% (z +0.9) | -0.00% (z -0.5) | +0.11% (z +0.4) | +3.06% (z +2.8) | +1.27% (z +3.3) | +0.27% (z +0.9) |
| cells 1-3/4-7/8+ (nested) | **0.1/0.1/0.4** (0/0.15/0.4, 0/0.15/0.45, 0.2/0.15/0.4, 0.1/0.1/0.4) | +0.76% (z +3.2) | 5/5 | +0.69% (z +1.5) | -0.04% (z -0.3) | +0.00% (z +0.0) | +3.24% (z +3.0) | +1.20% (z +3.2) | +0.38% (z +1.3) |
| gate 0.75 from 4 (fixed) | fixed | -0.61% (z -1.2) | 4/5 | -0.34% (z -0.3) | +0.00% (z +0.0) | -2.21% (z -2.4) | +1.11% (z +0.6) | -0.23% (z -0.3) | -0.94% (z -1.4) |
| gate 0.35 from 6 (fixed) | fixed | +0.80% (z +3.4) | 5/5 | +0.36% (z +0.7) | +0.00% (z +0.0) | +0.12% (z +0.3) | +3.21% (z +3.3) | +1.25% (z +3.4) | +0.40% (z +1.4) |
| gate 0.4 from 8 (fixed) | fixed | +0.77% (z +3.5) | 5/5 | +0.56% (z +1.3) | +0.00% (z +0.0) | +0.00% (z +0.0) | +3.25% (z +3.0) | +1.26% (z +3.5) | +0.33% (z +1.3) |
| smooth 1 k 24 (fixed) | fixed | +0.73% (z +3.8) | 5/5 | +0.49% (z +1.3) | +0.03% (z +0.6) | +0.00% (z +0.0) | +2.94% (z +3.8) | +1.14% (z +3.7) | +0.37% (z +1.6) |

smooth: pooled optimum smooth 0.9 k 16 (+0.72% (z +3.5) v today, 2021-26); [5%, 95%] smax (0.3, 1.0), k (0.0, 32.0); plateau 18 of 143 cells, centre smax 0.775, k 16.
  season weight by games played, optimum [5%, 95%] (plateau range): 1: 0.05 [0.03, 0.30] (0.03-0.08); 2: 0.10 [0.06, 0.30] (0.06-0.14); 3: 0.14 [0.09, 0.30] (0.08-0.19); 4: 0.18 [0.11, 0.30] (0.11-0.23); 6: 0.25 [0.16, 0.33] (0.15-0.30); 8: 0.30 [0.20, 0.38] (0.19-0.36); 12: 0.39 [0.27, 0.45] (0.25-0.45)

gate: pooled optimum gate 0.35 from 6 (+0.76% (z +3.5) v today, 2021-26); [5%, 95%] b (0.3, 0.45), m (5.0, 8.0); plateau 16 of 160 cells, centre b 0.375, m 7.
  season weight by games played, optimum [5%, 95%] (plateau range): 1: 0.00 [0.00, 0.00] (0.00-0.00); 2: 0.00 [0.00, 0.00] (0.00-0.00); 3: 0.00 [0.00, 0.00] (0.00-0.00); 4: 0.00 [0.00, 0.00] (0.00-0.00); 6: 0.35 [0.00, 0.40] (0.00-0.45); 8: 0.35 [0.30, 0.45] (0.25-0.55); 12: 0.35 [0.30, 0.45] (0.25-0.55)

hill: pooled optimum hill 0.4 k 6 p 10 (+0.78% (z +3.5) v today, 2021-26); [5%, 95%] smax (0.3, 0.8), k (1.5, 12.0), p (1.0, 20.0); plateau 46 of 756 cells, centre smax 0.55, k 8, p 4.
  season weight by games played, optimum [5%, 95%] (plateau range): 1: 0.00 [0.00, 0.13] (0.00-0.05); 2: 0.00 [0.00, 0.20] (0.00-0.10); 3: 0.00 [0.00, 0.24] (0.00-0.14); 4: 0.01 [0.00, 0.27] (0.00-0.18); 6: 0.20 [0.00, 0.39] (0.00-0.29); 8: 0.38 [0.20, 0.40] (0.12-0.40); 12: 0.40 [0.30, 0.50] (0.28-0.59)

### All targets (WR + TE + RB pooled): next-game share: 19883 rows, today 0.75 / 0.75 / 0, error 0.0549

| Rows | n | nested picks 2022..26 | nested v today 2022-26 | pooled optimum [5%, 95%] v today | plateau centre (range) |
|---|---|---|---|---|---|
| all games (one weight) | 19883 | 0.55, 0.6, 0.6, 0.55, 0.55 | +0.51% (z +5.1); 26 +0.70% (z +2.8) | 0.55 [0.5, 0.6] +0.52% (z +5.6) | 0.525 (0.5-0.55) |
| games 1-3 | 6524 | 0, 0, 0, 0, 0 | +2.10% (z +6.5); 26 +2.91% (z +4.6) | 0 [0, 0] (grid edge) +2.09% (z +7.2) | 0 (0-0) |
| games 4-7 | 6929 | 0.65, 0.65, 0.7, 0.75, 0.75 | +0.72% (z +4.7); 26 +1.01% (z +2.5) | 0.7 [0.6, 0.85] +0.70% (z +5.2) | 0.75 (0.65-0.85) |
| games 8+ | 6430 | 0.75, 0.85, 0.8, 0.75, 0.75 | +1.17% (z +3.6); 26 +1.86% (z +1.5) | 0.75 [0.7, 0.85] +1.24% (z +4.5) | 0.825 (0.75-0.9) |

Interaction (a band keeps its own weight only if its optimum is 2+ SE from the all-rows one): games 1-3 0 v 0.55, z -16.9; games 4-7 0.7 v 0.55, z +1.9; games 8+ 0.75 v 0.55, z +3.2

| Form | value for 2026 (nested picks 2022..25 before it) | 2022-26 v today | won | 2026 | games 1-3 | games 4-7 | games 8+ | a week's starters (top 24 RB / 36 WR / 12 TE) | the rest | WR | TE | RB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| flat (nested) | **flat 0.55** (0.55, 0.6, 0.6, 0.55) | +0.51% (z +5.1) | 5/5 | +0.70% (z +2.8) | +0.11% (z +0.8) | +0.64% (z +4.3) | +0.75% (z +2.7) | +0.62% (z +3.1) | +0.44% (z +4.2) | +0.24% (z +2.5) | +0.28% (z +2.3) | +1.44% (z +3.6) |
| gate (nested) | **gate 0.75 from 3** (0.7 from 3, 0.8 from 3, 0.8 from 3, 0.75 from 3) | +1.35% (z +9.4) | 5/5 | +2.02% (z +5.6) | +2.15% (z +6.9) | +0.73% (z +4.6) | +1.14% (z +3.6) | +1.89% (z +7.0) | +1.03% (z +6.5) | +1.12% (z +6.1) | +0.72% (z +3.4) | +2.72% (z +6.1) |
| smooth (nested, PRIMARY) | **smooth 1 k 4** (1 k 4, 1 k 4, 1 k 4, 1 k 4) | +1.13% (z +9.5) | 5/5 | +1.62% (z +5.6) | +1.54% (z +6.6) | +0.66% (z +4.5) | +1.18% (z +4.0) | +1.42% (z +6.2) | +0.96% (z +7.4) | +0.87% (z +6.1) | +0.77% (z +4.6) | +2.23% (z +5.5) |
| hill (nested, extension's primary) | **hill 0.75 k 3 p 20** (0.7 k 3 p 20, 0.8 k 2.5 p 20, 0.8 k 2.5 p 20, 0.75 k 2.5 p 20) | +1.35% (z +9.4) | 5/5 | +2.05% (z +5.7) | +2.14% (z +6.8) | +0.73% (z +4.6) | +1.14% (z +3.6) | +1.90% (z +7.0) | +1.02% (z +6.4) | +1.09% (z +5.9) | +0.72% (z +3.4) | +2.76% (z +6.2) |
| cells 1-3/4-7/8+ (nested) | **0/0.75/0.75** (0/0.65/0.75, 0/0.65/0.85, 0/0.7/0.8, 0/0.75/0.75) | +1.34% (z +9.1) | 5/5 | +2.05% (z +5.5) | +2.10% (z +6.5) | +0.72% (z +4.7) | +1.17% (z +3.6) | +1.86% (z +6.7) | +1.03% (z +6.3) | +1.06% (z +5.5) | +0.75% (z +3.4) | +2.78% (z +6.3) |
| gate 0.75 from 4 (fixed) | fixed | +1.36% (z +9.3) | 5/5 | +2.05% (z +5.5) | +2.10% (z +6.5) | +0.73% (z +4.6) | +1.21% (z +3.8) | +1.89% (z +7.0) | +1.05% (z +6.4) | +1.09% (z +5.7) | +0.74% (z +3.4) | +2.79% (z +6.4) |
| gate 0.7 from 3 (fixed) | fixed | +1.37% (z +9.8) | 5/5 | +2.02% (z +5.7) | +2.16% (z +6.9) | +0.73% (z +4.9) | +1.15% (z +3.9) | +1.82% (z +7.0) | +1.10% (z +7.1) | +1.14% (z +6.2) | +0.78% (z +3.7) | +2.67% (z +6.5) |
| gate 0.75 from 3 (fixed) | fixed | +1.38% (z +9.7) | 5/5 | +2.02% (z +5.6) | +2.16% (z +6.9) | +0.73% (z +4.6) | +1.21% (z +3.8) | +1.89% (z +7.1) | +1.07% (z +6.8) | +1.15% (z +6.3) | +0.75% (z +3.6) | +2.70% (z +6.1) |
| gate 0.8 from 4 (fixed) | fixed | +1.35% (z +9.0) | 5/5 | +2.04% (z +5.3) | +2.10% (z +6.5) | +0.72% (z +4.2) | +1.22% (z +3.6) | +1.93% (z +6.9) | +1.00% (z +6.0) | +1.09% (z +5.7) | +0.71% (z +3.2) | +2.80% (z +6.1) |
| gate 0.75 from 5 (fixed) | fixed | +1.28% (z +8.5) | 5/5 | +1.91% (z +4.9) | +2.10% (z +6.5) | +0.51% (z +2.7) | +1.21% (z +3.8) | +1.65% (z +6.0) | +1.07% (z +6.2) | +0.97% (z +4.8) | +0.83% (z +3.6) | +2.61% (z +6.2) |

smooth: pooled optimum smooth 1 k 4 (+1.13% (z +10.5) v today, 2021-26); [5%, 95%] smax (1.0, 1.0), k (4.0, 6.0); plateau 2 of 143 cells, centre smax 1, k 5; on the grid's edge: smax.
  season weight by games played, optimum [5%, 95%] (plateau range): 1: 0.20 [0.14, 0.20] (0.14-0.20); 2: 0.33 [0.25, 0.33] (0.25-0.33); 3: 0.43 [0.33, 0.43] (0.33-0.43); 4: 0.50 [0.40, 0.50] (0.40-0.50); 6: 0.60 [0.50, 0.60] (0.50-0.60); 8: 0.67 [0.57, 0.67] (0.57-0.67); 12: 0.75 [0.67, 0.75] (0.67-0.75)

gate: pooled optimum gate 0.75 from 3 (+1.37% (z +10.7) v today, 2021-26); [5%, 95%] b (0.7, 0.8), m (3.0, 4.0); plateau 5 of 160 cells, centre b 0.75, m 4.
  season weight by games played, optimum [5%, 95%] (plateau range): 1: 0.00 [0.00, 0.00] (0.00-0.00); 2: 0.00 [0.00, 0.00] (0.00-0.00); 3: 0.75 [0.00, 0.80] (0.00-0.75); 4: 0.75 [0.70, 0.80] (0.70-0.80); 6: 0.75 [0.70, 0.80] (0.70-0.80); 8: 0.75 [0.70, 0.80] (0.70-0.80); 12: 0.75 [0.70, 0.80] (0.70-0.80)

hill: pooled optimum hill 0.75 k 3 p 20 (+1.37% (z +10.7) v today, 2021-26); [5%, 95%] smax (0.7, 0.8), k (2.5, 4.0), p (6.0, 20.0); plateau 18 of 756 cells, centre smax 0.75, k 3.25, p 15; on the grid's edge: p.
  season weight by games played, optimum [5%, 95%] (plateau range): 1: 0.00 [0.00, 0.00] (0.00-0.00); 2: 0.00 [0.00, 0.01] (0.00-0.03); 3: 0.38 [0.00, 0.78] (0.00-0.78); 4: 0.75 [0.38, 0.80] (0.38-0.80); 6: 0.75 [0.70, 0.80] (0.70-0.80); 8: 0.75 [0.70, 0.80] (0.70-0.80); 12: 0.75 [0.70, 0.80] (0.70-0.80)

Interaction, gate (b, m): each position's pooled optimum against the all-positions one, in bootstrap SEs: WR targets b 0.75 v 0.75 (z +0.0), m 3 v 3 (z +0.0); TE targets b 0.75 v 0.75 (z +0.0), m 5 v 3 (z +1.8); RB targets b 0.8 v 0.75 (z +0.7), m 4 v 3 (z +1.5)

## 4. Points and pick-right: the Base model refitted under each cell

One refit per cell (the volume model's points recomputed exactly, the Base refitted every week, league points). A "T" cell moves the target share (WR, TE and RB are separate models, so each stands alone), a "C" cell an RB's carry share. Cells: one weight 0 to 1 (9 points), each games band's own weight (9 points a band), the registered smooth grid (smax 0.5, 0.75, 1 x k 0.5 to 8, with one weight as k 0), and the gate on a cross through the share level's pick. The last table is the derived forms as single refits, 2021-26.

control WR targets: max |today's form refitted - Base as served| = 0.000001 points

### WR targets: Base MAE (points): 11238 rows, today flat 0.75, error 4.7133

| Rows | n | nested picks 2022..26 | nested v today 2022-26 | pooled optimum [5%, 95%] v today | plateau centre (range) |
|---|---|---|---|---|---|
| all games (one weight) | 11238 | 0, 0, 0, 0, 0 | +0.02% (z +1.6); 26 +0.05% (z +1.8) | 0 [0, 0] (grid edge) +0.03% (z +2.1) | 0 (0-0) |
| games 1-3 | 3758 | 0, 0, 0, 0, 0 | +0.04% (z +2.1); 26 +0.01% (z +0.2) | 0 [0, 0] (grid edge) +0.05% (z +2.7) | 0 (0-0) |
| games 4-7 | 3638 | 0, 0, 0.25, 1, 1 | -0.02% (z -1.0); 26 -0.03% (z -2.6) | 0 [0, 1] (grid edge) +0.01% (z +0.7) | 0.5 (0-1) |
| games 8+ | 3221 | 0, 0, 0, 0, 0 | +0.02% (z +1.1); 26 +0.05% (z +0.8) | 0 [0, 1] (grid edge) +0.03% (z +1.2) | 0.05 (0-0.1) |

Interaction (a band keeps its own weight only if its optimum is 2+ SE from the all-rows one): games 1-3 0 v 0, z +0.0; games 4-7 0 v 0, z +0.0; games 8+ 0 v 0, z +0.0

| Form | value for 2026 (nested picks 2022..25 before it) | 2022-26 v today | won | 2026 | games 1-3 | games 4-7 | games 8+ | top 36 | the rest | QB change | teammate out | new team |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| flat (nested) | **flat 0** (0, 0, 0, 0) | +0.02% (z +1.6) | 5/5 | +0.05% (z +1.8) | +0.07% (z +2.6) | +0.00% (z +0.2) | -0.00% (z -0.0) | +0.03% (z +1.3) | +0.01% (z +0.9) | -0.04% (z -0.8) | +0.04% (z +1.6) | +0.06% (z +0.7) |
| gate (nested) | **gate 0.25 from 3** (0.25 from 3, 0.25 from 3, 0.25 from 3, 0.25 from 3) | +0.01% (z +1.2) | 5/5 | +0.04% (z +1.7) | +0.05% (z +2.5) | -0.00% (z -0.0) | -0.01% (z -0.5) | +0.01% (z +0.8) | +0.01% (z +0.9) | -0.02% (z -0.6) | +0.03% (z +1.4) | +0.04% (z +0.6) |
| smooth (nested, PRIMARY) | **smooth 0 k 0** (0 k 0, 0 k 0, 0 k 0, 0 k 0) | +0.02% (z +1.6) | 5/5 | +0.05% (z +1.8) | +0.07% (z +2.6) | +0.00% (z +0.2) | -0.00% (z -0.0) | +0.03% (z +1.3) | +0.01% (z +0.9) | -0.04% (z -0.8) | +0.04% (z +1.6) | +0.06% (z +0.7) |
| cells 1-3/4-7/8+ (nested) | **0/1/0** (0/0/0, 0/0/0, 0/0.25/0, 0/1/0) | +0.01% (z +1.2) | 5/5 | +0.00% (z +0.0) | +0.04% (z +2.1) | -0.02% (z -1.0) | +0.02% (z +1.1) | +0.03% (z +1.7) | +0.00% (z +0.1) | -0.01% (z -0.4) | +0.03% (z +1.7) | +0.03% (z +0.5) |
| gate 0.75 from 4 (fixed) | fixed | +0.00% (z +0.0) | 5/5 | +0.00% (z +0.1) | +0.04% (z +2.1) | -0.01% (z -0.5) | -0.03% (z -2.8) | -0.01% (z -0.8) | +0.01% (z +0.9) | +0.02% (z +0.6) | +0.01% (z +0.9) | +0.01% (z +0.2) |

smooth: pooled optimum smooth 0 k 0 (+0.03% (z +2.1) v today, 2021-26); [5%, 95%] smax (0.0, 0.0), k (0.0, 0.0); plateau 1 of 24 cells, centre smax 0, k 0; on the grid's edge: smax, k.
  season weight by games played, optimum [5%, 95%] (plateau range): 1: 0.00 [0.00, 0.00] (0.00-0.00); 2: 0.00 [0.00, 0.00] (0.00-0.00); 3: 0.00 [0.00, 0.00] (0.00-0.00); 4: 0.00 [0.00, 0.00] (0.00-0.00); 6: 0.00 [0.00, 0.00] (0.00-0.00); 8: 0.00 [0.00, 0.00] (0.00-0.00); 12: 0.00 [0.00, 0.00] (0.00-0.00)

gate: pooled optimum gate 0.25 from 3 (+0.02% (z +1.7) v today, 2021-26); [5%, 95%] b (0.25, 0.75), m (3.0, 8.0); plateau 1 of 12 cells, centre b 0.25, m 3; on the grid's edge: b.
  season weight by games played, optimum [5%, 95%] (plateau range): 1: 0.00 [0.00, 0.00] (0.00-0.00); 2: 0.00 [0.00, 0.00] (0.00-0.00); 3: 0.25 [0.00, 0.25] (0.25-0.25); 4: 0.25 [0.00, 0.25] (0.25-0.25); 6: 0.25 [0.00, 0.75] (0.25-0.25); 8: 0.25 [0.25, 0.75] (0.25-0.25); 12: 0.25 [0.25, 0.75] (0.25-0.25)

pick-right, a week's top 36 WR (57330 pairs, 33147 close): today 58.89% / close 54.06%; change in points of a per cent, all / close:
- flat: 0 +0.07/+0.16; 0.1 +0.06/+0.12; 0.25 +0.04/+0.11; 0.4 +0.03/+0.10; 0.5 +0.03/+0.07; 0.6 +0.02/+0.06; 0.9 +0.01/+0.00; 1 -0.00/-0.02
- games 1-3: 0 -0.00/+0.02; 0.1 -0.00/+0.03; 0.25 +0.02/+0.07; 0.4 +0.02/+0.06; 0.5 +0.01/+0.05; 0.6 +0.01/+0.04; 0.9 +0.01/-0.00; 1 +0.01/-0.00
- games 4-7: 0 +0.06/+0.07; 0.1 +0.05/+0.05; 0.25 +0.03/+0.03; 0.4 +0.01/+0.00; 0.5 +0.01/+0.01; 0.6 +0.02/+0.05; 0.9 +0.01/+0.00; 1 -0.03/-0.06
- games 8+: 0 +0.06/+0.11; 0.1 +0.04/+0.06; 0.25 +0.01/+0.02; 0.4 -0.00/+0.01; 0.5 -0.02/-0.03; 0.6 -0.02/-0.02; 0.9 +0.01/-0.00; 1 -0.01/-0.02
- smooth: 0.5 k 0.5 +0.02/+0.06; 0.5 k 1 +0.02/+0.08; 0.5 k 2 +0.03/+0.09; 0.5 k 4 +0.04/+0.10; 0.5 k 8 +0.05/+0.12; 0.75 k 0.5 +0.01/+0.04; 0.75 k 1 +0.02/+0.06; 0.75 k 2 +0.03/+0.08; 0.75 k 4 +0.03/+0.10; 0.75 k 8 +0.03/+0.09; 1 k 0.5 +0.00/+0.00; 1 k 1 +0.04/+0.07; 1 k 2 +0.03/+0.05; 1 k 4 +0.03/+0.09; 1 k 8 +0.02/+0.09
- gate: 0.25 from 3 +0.05/+0.13; 0.4 from 3 +0.03/+0.10; 0.5 from 3 +0.01/+0.07; 0.6 from 3 +0.03/+0.10; 0.75 from 3 +0.02/+0.09; 0.9 from 3 +0.02/+0.05; 1 from 3 +0.04/+0.10; 0.75 from 2 +0.05/+0.10; 0.75 from 4 -0.00/+0.02; 0.75 from 5 +0.01/+0.02; 0.75 from 6 +0.01/-0.00; 0.75 from 8 +0.06/+0.12

control TE targets: max |today's form refitted - Base as served| = 0.000001 points

### TE targets: Base MAE (points): 5114 rows, today flat 0.75, error 3.7081

| Rows | n | nested picks 2022..26 | nested v today 2022-26 | pooled optimum [5%, 95%] v today | plateau centre (range) |
|---|---|---|---|---|---|
| all games (one weight) | 5114 | 0, 0, 0.5, 1, 1 | -0.04% (z -1.5); 26 +0.00% (z +0.4) | 1 [0, 1] (grid edge) +0.00% (z +0.1) | 0.5 (0-1) |
| games 1-3 | 1531 | 0.25, 0.1, 0.25, 0.4, 0.6 | -0.01% (z -0.3); 26 +0.01% (z +1.1) | 0.25 [0, 1] +0.01% (z +0.1) | 0.5 (0-1) |
| games 4-7 | 1674 | 0, 0.75, 0.75, 1, 1 | -0.01% (z -1.0); 26 +0.02% (z +1.4) | 1 [0.1, 1] (grid edge) +0.01% (z +0.8) | 0.75 (0.5-1) |
| games 8+ | 1805 | 0, 0, 1, 1, 1 | -0.10% (z -1.9); 26 -0.04% (z -1.1) | 0.75 [0, 1] +0.00% (z +0.0) | 0.5 (0-1) |

Interaction (a band keeps its own weight only if its optimum is 2+ SE from the all-rows one): games 1-3 0.25 v 1, z -1.4; games 4-7 1 v 1, z +0.0; games 8+ 0.75 v 1, z -0.5

| Form | value for 2026 (nested picks 2022..25 before it) | 2022-26 v today | won | 2026 | games 1-3 | games 4-7 | games 8+ | top 12 | the rest | QB change | teammate out | new team |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| flat (nested) | **flat 1** (0, 0, 0.5, 1) | -0.04% (z -1.5) | 3/5 | +0.00% (z +0.4) | -0.00% (z -0.1) | -0.05% (z -1.4) | -0.07% (z -1.4) | -0.04% (z -0.7) | -0.05% (z -1.5) | +0.09% (z +0.8) | -0.11% (z -2.2) | -0.21% (z -1.2) |
| gate (nested) | **gate 0.75 from 3** (0.25 from 3, 0.5 from 3, 0.75 from 3, 0.75 from 3) | +0.00% (z +0.0) | 5/5 | +0.05% (z +1.7) | -0.00% (z -0.1) | -0.03% (z -1.1) | +0.00% (z +0.1) | -0.02% (z -0.6) | +0.01% (z +0.4) | +0.17% (z +1.8) | -0.02% (z -0.4) | -0.05% (z -0.2) |
| smooth (nested, PRIMARY) | **smooth 1 k 2** (0 k 0, 0.75 k 8, 1 k 4, 1 k 2) | -0.02% (z -0.9) | 4/5 | +0.03% (z +1.3) | -0.01% (z -0.3) | -0.06% (z -1.9) | -0.01% (z -0.4) | -0.05% (z -1.2) | -0.01% (z -0.3) | +0.16% (z +1.6) | -0.05% (z -1.2) | -0.07% (z -0.4) |
| cells 1-3/4-7/8+ (nested) | **0.6/1/1** (0.25/0/0, 0.1/0.75/0, 0.25/0.75/1, 0.4/1/1) | -0.04% (z -1.9) | 4/5 | +0.01% (z +0.5) | -0.01% (z -0.3) | -0.01% (z -1.0) | -0.10% (z -1.9) | -0.06% (z -1.3) | -0.03% (z -1.4) | -0.09% (z -1.0) | -0.14% (z -3.2) | -0.18% (z -1.2) |
| gate 0.75 from 4 (fixed) | fixed | +0.01% (z +0.4) | 4/5 | +0.03% (z +1.1) | -0.01% (z -0.3) | -0.01% (z -0.6) | +0.02% (z +0.8) | +0.00% (z +0.1) | +0.01% (z +0.5) | +0.05% (z +0.6) | +0.03% (z +1.1) | -0.06% (z -0.3) |

smooth: pooled optimum smooth 1 k 2 (+0.01% (z +1.0) v today, 2021-26); [5%, 95%] smax (0.5, 1.0), k (0.0, 8.0); plateau 20 of 24 cells, centre smax 0.75, k 1; on the grid's edge: smax.
  season weight by games played, optimum [5%, 95%] (plateau range): 1: 0.33 [0.06, 1.00] (0.06-1.00); 2: 0.50 [0.10, 1.00] (0.10-1.00); 3: 0.60 [0.14, 1.00] (0.14-1.00); 4: 0.67 [0.17, 1.00] (0.17-1.00); 6: 0.75 [0.21, 1.00] (0.21-1.00); 8: 0.80 [0.25, 1.00] (0.25-1.00); 12: 0.86 [0.30, 1.00] (0.30-1.00)

gate: pooled optimum gate 1 from 3 (+0.02% (z +1.0) v today, 2021-26); [5%, 95%] b (0.25, 1.0), m (2.0, 5.0); plateau 10 of 12 cells, centre b 0.75, m 3; on the grid's edge: b.
  season weight by games played, optimum [5%, 95%] (plateau range): 1: 0.00 [0.00, 0.00] (0.00-0.00); 2: 0.00 [0.00, 0.75] (0.00-0.75); 3: 1.00 [0.00, 1.00] (0.00-1.00); 4: 1.00 [0.00, 1.00] (0.00-1.00); 6: 1.00 [0.25, 1.00] (0.25-1.00); 8: 1.00 [0.25, 1.00] (0.25-1.00); 12: 1.00 [0.25, 1.00] (0.25-1.00)

pick-right, a week's top 12 TE (6006 pairs, 4147 close): today 58.98% / close 55.78%; change in points of a per cent, all / close:
- flat: 0 +0.03/+0.08; 0.1 +0.05/+0.01; 0.25 +0.03/-0.05; 0.4 +0.00/-0.14; 0.5 +0.05/-0.01; 0.6 +0.00/-0.00; 0.9 -0.12/-0.06; 1 -0.22/-0.08
- games 1-3: 0 +0.03/+0.04; 0.1 +0.05/+0.03; 0.25 +0.05/+0.02; 0.4 +0.03/+0.02; 0.5 +0.02/+0.04; 0.6 +0.02/+0.07; 0.9 +0.02/+0.06; 1 +0.02/+0.07
- games 4-7: 0 +0.05/+0.01; 0.1 +0.02/-0.04; 0.25 -0.02/-0.08; 0.4 -0.02/-0.09; 0.5 -0.02/-0.09; 0.6 +0.00/-0.05; 0.9 -0.02/+0.01; 1 -0.07/-0.04
- games 8+: 0 +0.10/+0.12; 0.1 +0.13/+0.18; 0.25 +0.12/+0.18; 0.4 +0.12/+0.11; 0.5 +0.12/+0.12; 0.6 +0.05/+0.11; 0.9 -0.05/-0.06; 1 -0.08/-0.06
- smooth: 0.5 k 0.5 +0.05/-0.03; 0.5 k 1 +0.02/-0.08; 0.5 k 2 -0.02/-0.13; 0.5 k 4 +0.00/-0.09; 0.5 k 8 +0.05/-0.03; 0.75 k 0.5 +0.05/+0.02; 0.75 k 1 +0.10/+0.09; 0.75 k 2 +0.15/+0.17; 0.75 k 4 +0.03/-0.03; 0.75 k 8 -0.02/-0.09; 1 k 0.5 -0.05/-0.02; 1 k 1 -0.07/-0.11; 1 k 2 -0.02/-0.04; 1 k 4 +0.02/-0.02; 1 k 8 +0.00/-0.09
- gate: 0.25 from 3 +0.00/-0.16; 0.4 from 3 +0.03/-0.06; 0.5 from 3 +0.05/-0.06; 0.6 from 3 +0.17/+0.22; 0.75 from 3 +0.07/+0.13; 0.9 from 3 +0.02/-0.01; 1 from 3 -0.22/-0.29; 0.75 from 2 +0.00/+0.02; 0.75 from 4 +0.03/+0.04; 0.75 from 5 -0.08/-0.18; 0.75 from 6 -0.12/-0.23; 0.75 from 8 -0.15/-0.38

control RB targets: max |today's form refitted - Base as served| = 0.000001 points

### RB targets: Base MAE (points): 6887 rows, today flat 0, error 4.6971

| Rows | n | nested picks 2022..26 | nested v today 2022-26 | pooled optimum [5%, 95%] v today | plateau centre (range) |
|---|---|---|---|---|---|
| all games (one weight) | 6887 | 0, 0, 0, 0, 0 | +0.00% (z +0.0); 26 +0.00% (z +0.0) | 0 [0, 1] (grid edge) +0.00% (z +0.0) | 0.5 (0-1) |
| games 1-3 | 2569 | 1, 1, 1, 1, 1 | +0.02% (z +0.5); 26 +0.04% (z +0.6) | 1 [0, 1] (grid edge) +0.04% (z +0.9) | 0.5 (0-1) |
| games 4-7 | 1967 | 0, 0, 0, 0, 0 | +0.00% (z +0.0); 26 +0.00% (z +0.0) | 0 [0, 1] (grid edge) +0.00% (z +0.0) | 0.5 (0-1) |
| games 8+ | 1642 | 0, 0.5, 0.5, 0.25, 0.25 | -0.00% (z -0.3); 26 -0.01% (z -0.8) | 0 [0, 1] (grid edge) +0.00% (z +0.0) | 0.5 (0-1) |

Interaction (a band keeps its own weight only if its optimum is 2+ SE from the all-rows one): games 1-3 1 v 0, z +1.8; games 4-7 0 v 0, z +0.0; games 8+ 0 v 0, z +0.0

| Form | value for 2026 (nested picks 2022..25 before it) | 2022-26 v today | won | 2026 | games 1-3 | games 4-7 | games 8+ | top 24 | the rest | QB change | teammate out | new team |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| flat (nested) | **flat 0** (0, 0, 0, 0) | +0.00% (z +0.0) | 5/5 | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) |
| gate (nested) | **gate 0.75 from 8** (0.75 from 8, 0.75 from 8, 0.75 from 8, 0.75 from 6) | -0.01% (z -0.5) | 4/5 | +0.00% (z +0.0) | -0.01% (z -0.5) | -0.00% (z -0.0) | +0.00% (z +0.1) | -0.02% (z -1.0) | +0.01% (z +0.5) | -0.01% (z -0.3) | -0.03% (z -1.4) | +0.09% (z +1.8) |
| smooth (nested, PRIMARY) | **smooth 0 k 0** (0 k 0, 0.5 k 8, 0 k 0, 0.5 k 8) | -0.00% (z -0.5) | 5/5 | +0.00% (z +0.0) | -0.00% (z -0.8) | +0.00% (z +0.2) | +0.00% (z +0.3) | -0.00% (z -0.7) | +0.00% (z +0.0) | -0.01% (z -0.9) | -0.01% (z -1.1) | +0.01% (z +1.0) |
| cells 1-3/4-7/8+ (nested) | **1/0/0.25** (1/0/0, 1/0/0.5, 1/0/0.5, 1/0/0.25) | +0.01% (z +0.5) | 5/5 | +0.01% (z +0.5) | +0.02% (z +0.5) | +0.00% (z +0.0) | -0.00% (z -0.3) | -0.01% (z -0.5) | +0.02% (z +1.0) | +0.04% (z +0.8) | -0.02% (z -0.9) | +0.14% (z +1.5) |
| gate 0.75 from 4 (fixed) | fixed | +0.00% (z +0.0) | 5/5 | +0.00% (z +0.2) | -0.00% (z -0.2) | +0.01% (z +0.4) | -0.00% (z -0.0) | -0.02% (z -0.9) | +0.02% (z +1.0) | +0.01% (z +0.3) | -0.02% (z -1.0) | +0.07% (z +1.4) |

smooth: pooled optimum smooth 0 k 0 (+0.00% (z +0.0) v today, 2021-26); [5%, 95%] smax (0.0, 1.0), k (0.0, 8.0); plateau 24 of 24 cells, centre smax 0.75, k 0.75; on the grid's edge: smax, k.
  season weight by games played, optimum [5%, 95%] (plateau range): 1: 0.00 [0.00, 1.00] (0.00-1.00); 2: 0.00 [0.00, 1.00] (0.00-1.00); 3: 0.00 [0.00, 1.00] (0.00-1.00); 4: 0.00 [0.00, 1.00] (0.00-1.00); 6: 0.00 [0.00, 1.00] (0.00-1.00); 8: 0.00 [0.00, 1.00] (0.00-1.00); 12: 0.00 [0.00, 1.00] (0.00-1.00)

gate: pooled optimum gate 0.75 from 8 (+0.00% (z +0.1) v today, 2021-26); [5%, 95%] b (0.25, 1.0), m (3.0, 8.0); plateau 11 of 12 cells, centre b 0.75, m 3; on the grid's edge: m.
  season weight by games played, optimum [5%, 95%] (plateau range): 1: 0.00 [0.00, 0.00] (0.00-0.00); 2: 0.00 [0.00, 0.00] (0.00-0.00); 3: 0.00 [0.00, 1.00] (0.00-1.00); 4: 0.00 [0.00, 1.00] (0.00-1.00); 6: 0.00 [0.00, 1.00] (0.00-1.00); 8: 0.75 [0.25, 1.00] (0.25-1.00); 12: 0.75 [0.25, 1.00] (0.25-1.00)

pick-right, a week's top 24 RB (25116 pairs, 13075 close): today 59.40% / close 53.95%; change in points of a per cent, all / close:
- flat: 0.1 -0.02/+0.03; 0.25 -0.05/-0.03; 0.4 -0.02/+0.06; 0.5 +0.04/+0.17; 0.6 +0.03/+0.10; 0.75 +0.04/+0.10; 0.9 +0.01/+0.07; 1 +0.04/+0.11
- games 1-3: 0.1 +0.01/+0.02; 0.25 -0.00/+0.00; 0.4 -0.00/+0.00; 0.5 -0.02/-0.02; 0.6 +0.01/+0.05; 0.75 +0.04/+0.11; 0.9 +0.03/+0.09; 1 +0.04/+0.09
- games 4-7: 0.1 -0.01/+0.02; 0.25 +0.00/+0.05; 0.4 +0.01/+0.10; 0.5 +0.02/+0.13; 0.6 +0.02/+0.16; 0.75 +0.02/+0.18; 0.9 +0.02/+0.18; 1 +0.04/+0.24
- games 8+: 0.1 +0.00/+0.03; 0.25 +0.01/+0.05; 0.4 -0.02/+0.00; 0.5 -0.00/+0.04; 0.6 +0.01/+0.06; 0.75 +0.02/+0.10; 0.9 +0.04/+0.15; 1 +0.05/+0.16
- smooth: 0.5 k 0.5 -0.02/+0.03; 0.5 k 1 -0.03/+0.01; 0.5 k 2 -0.03/+0.04; 0.5 k 4 -0.02/+0.06; 0.5 k 8 +0.01/+0.08; 0.75 k 0.5 +0.02/+0.03; 0.75 k 1 +0.03/+0.09; 0.75 k 2 -0.01/+0.04; 0.75 k 4 -0.01/+0.09; 0.75 k 8 -0.03/+0.04; 1 k 0.5 +0.04/+0.11; 1 k 1 +0.00/+0.05; 1 k 2 +0.01/+0.06; 1 k 4 -0.02/+0.03; 1 k 8 -0.02/+0.08
- gate: 0.25 from 3 +0.01/+0.11; 0.4 from 3 -0.03/+0.07; 0.5 from 3 -0.02/+0.06; 0.6 from 3 -0.02/+0.04; 0.75 from 3 -0.03/-0.01; 0.9 from 3 -0.02/-0.02; 1 from 3 +0.01/+0.04; 0.75 from 2 +0.02/+0.11; 0.75 from 4 -0.04/+0.01; 0.75 from 5 -0.06/-0.04; 0.75 from 6 -0.04/+0.02; 0.75 from 8 +0.02/+0.10

control RB carries: max |today's form refitted - Base as served| = 0.000001 points

### RB carries: Base MAE (points): 6887 rows, today flat 0, error 4.6971

| Rows | n | nested picks 2022..26 | nested v today 2022-26 | pooled optimum [5%, 95%] v today | plateau centre (range) |
|---|---|---|---|---|---|
| all games (one weight) | 6887 | 0.6, 0.6, 0.4, 0, 0 | -0.01% (z -0.9); 26 +0.00% (z +0.0) | 0 [0, 1] (grid edge) +0.00% (z +0.0) | 0.5 (0-1) |
| games 1-3 | 2569 | 1, 1, 1, 1, 1 | -0.01% (z -0.4); 26 -0.02% (z -0.3) | 0 [0, 1] (grid edge) +0.00% (z +0.0) | 0.5 (0-1) |
| games 4-7 | 1967 | 1, 0, 0, 0, 0 | -0.02% (z -1.6); 26 +0.00% (z +0.0) | 0 [0, 0.7575] (grid edge) +0.00% (z +0.0) | 0 (0-0) |
| games 8+ | 1642 | 0.5, 1, 0.1, 0, 1 | +0.01% (z +0.5); 26 +0.04% (z +1.7) | 1 [0, 1] (grid edge) +0.01% (z +0.5) | 0.5 (0-1) |

Interaction (a band keeps its own weight only if its optimum is 2+ SE from the all-rows one): games 1-3 0 v 0, z +0.0; games 4-7 0 v 0, z +0.0; games 8+ 1 v 0, z +1.6

| Form | value for 2026 (nested picks 2022..25 before it) | 2022-26 v today | won | 2026 | games 1-3 | games 4-7 | games 8+ | top 24 | the rest | QB change | teammate out | new team |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| flat (nested) | **flat 0** (0.6, 0.6, 0.4, 0) | -0.01% (z -0.9) | 5/5 | +0.00% (z +0.0) | -0.01% (z -0.9) | -0.01% (z -0.6) | -0.00% (z -0.4) | -0.00% (z -0.4) | -0.01% (z -0.8) | +0.02% (z +0.5) | -0.01% (z -1.0) | +0.05% (z +1.3) |
| gate (nested) | **gate 0.35 from 10** (0.35 from 10, 0.35 from 10, 0.35 from 10, 0.35 from 10) | +0.00% (z +0.7) | 5/5 | -0.00% (z -0.4) | -0.01% (z -1.6) | +0.00% (z +0.6) | +0.01% (z +0.7) | -0.00% (z -0.5) | +0.01% (z +1.8) | +0.01% (z +0.8) | +0.00% (z +0.2) | +0.02% (z +1.1) |
| smooth (nested, PRIMARY) | **smooth 0 k 0** (0.6 k 0, 0.6 k 0, 0.4 k 0, 0 k 0) | -0.01% (z -0.9) | 5/5 | +0.00% (z +0.0) | -0.01% (z -0.9) | -0.01% (z -0.6) | -0.00% (z -0.4) | -0.00% (z -0.4) | -0.01% (z -0.8) | +0.02% (z +0.5) | -0.01% (z -1.0) | +0.05% (z +1.3) |
| cells 1-3/4-7/8+ (nested) | **1/0/1** (1/1/0.5, 1/0/1, 1/0/0.1, 1/0/0) | -0.01% (z -0.9) | 4/5 | -0.00% (z -0.0) | -0.01% (z -0.4) | -0.02% (z -1.6) | +0.01% (z +0.5) | -0.00% (z -0.3) | -0.01% (z -1.0) | -0.00% (z -0.1) | -0.04% (z -2.0) | +0.08% (z +1.2) |
| gate 0.75 from 4 (fixed) | fixed | -0.01% (z -0.9) | 4/5 | +0.00% (z +0.0) | -0.02% (z -1.4) | -0.03% (z -1.4) | -0.00% (z -0.2) | -0.02% (z -1.6) | +0.00% (z +0.4) | -0.01% (z -0.2) | -0.02% (z -0.9) | +0.10% (z +2.3) |

smooth: pooled optimum smooth 0 k 0 (+0.00% (z +0.0) v today, 2021-26); [5%, 95%] smax (0.0, 1.0), k (0.0, 8.0); plateau 24 of 24 cells, centre smax 0.75, k 0.75; on the grid's edge: smax, k.
  season weight by games played, optimum [5%, 95%] (plateau range): 1: 0.00 [0.00, 1.00] (0.00-1.00); 2: 0.00 [0.00, 1.00] (0.00-1.00); 3: 0.00 [0.00, 1.00] (0.00-1.00); 4: 0.00 [0.00, 1.00] (0.00-1.00); 6: 0.00 [0.00, 1.00] (0.00-1.00); 8: 0.00 [0.00, 1.00] (0.00-1.00); 12: 0.00 [0.00, 1.00] (0.00-1.00)

gate: pooled optimum gate 0.35 from 10 (+0.00% (z +1.1) v today, 2021-26); [5%, 95%] b (0.1, 1.0), m (6.0, 10.0); plateau 6 of 12 cells, centre b 0.575, m 6; on the grid's edge: m.
  season weight by games played, optimum [5%, 95%] (plateau range): 1: 0.00 [0.00, 0.00] (0.00-0.00); 2: 0.00 [0.00, 0.00] (0.00-0.00); 3: 0.00 [0.00, 0.00] (0.00-0.00); 4: 0.00 [0.00, 0.00] (0.00-0.00); 6: 0.00 [0.00, 1.00] (0.00-1.00); 8: 0.00 [0.00, 1.00] (0.00-1.00); 12: 0.35 [0.10, 1.00] (0.35-1.00)

pick-right, a week's top 24 RB (25116 pairs, 13075 close): today 59.40% / close 53.95%; change in points of a per cent, all / close:
- flat: 0.1 +0.03/+0.05; 0.25 +0.04/+0.08; 0.4 +0.04/+0.04; 0.5 +0.08/+0.16; 0.6 +0.10/+0.18; 0.75 +0.11/+0.22; 0.9 +0.10/+0.19; 1 +0.11/+0.20
- games 1-3: 0.1 +0.01/+0.03; 0.25 +0.02/+0.05; 0.4 +0.06/+0.10; 0.5 +0.05/+0.10; 0.6 +0.05/+0.09; 0.75 +0.04/+0.09; 0.9 +0.05/+0.11; 1 +0.07/+0.15
- games 4-7: 0.1 -0.00/+0.03; 0.25 +0.02/+0.11; 0.4 +0.04/+0.16; 0.5 +0.06/+0.20; 0.6 +0.09/+0.27; 0.75 +0.12/+0.32; 0.9 +0.10/+0.28; 1 +0.14/+0.34
- games 8+: 0.1 +0.02/+0.04; 0.25 +0.02/+0.02; 0.4 +0.04/+0.08; 0.5 +0.06/+0.09; 0.6 +0.04/+0.11; 0.75 +0.04/+0.10; 0.9 +0.02/+0.08; 1 +0.00/+0.03
- smooth: 0.5 k 0.5 +0.04/+0.06; 0.5 k 1 +0.04/+0.06; 0.5 k 2 +0.05/+0.08; 0.5 k 4 +0.01/-0.00; 0.5 k 8 +0.00/+0.01; 0.75 k 0.5 +0.10/+0.20; 0.75 k 1 +0.10/+0.17; 0.75 k 2 +0.08/+0.16; 0.75 k 4 +0.06/+0.11; 0.75 k 8 +0.04/+0.06; 1 k 0.5 +0.12/+0.21; 1 k 1 +0.09/+0.16; 1 k 2 +0.11/+0.20; 1 k 4 +0.11/+0.21; 1 k 8 +0.04/+0.08
- gate: 0.1 from 6 +0.03/+0.06; 0.2 from 6 +0.02/+0.07; 0.35 from 6 +0.03/+0.06; 0.5 from 6 +0.05/+0.09; 0.65 from 6 +0.04/+0.06; 0.8 from 6 +0.06/+0.11; 1 from 6 +0.05/+0.13; 0.35 from 2 +0.03/+0.08; 0.35 from 4 +0.03/+0.06; 0.35 from 8 +0.02/+0.05; 0.35 from 10 +0.02/+0.03; 0.75 from 4 +0.08/+0.15

### The derived forms, each one refit (all positions' targets, and RB carries where named)
| Form | Position | Base MAE 2021-26 | won | 2026 | games 1-3 | games 4-7 | games 8+ | top K | QB change | pick-right all / close |
|---|---|---|---|---|---|---|---|---|---|---|
| derived (targets 0.75 from 3, RB from 4; RB carries 0.35 from 6) | RB | -0.01% (z -0.5) | 5/6 | +0.00% (z +0.2) | -0.02% (z -0.9) | -0.01% (z -0.3) | -0.00% (z -0.1) | -0.03% (z -1.4) | -0.03% (z -0.6) | +0.03 / +0.13 |
| derived (targets 0.75 from 3, RB from 4; RB carries 0.35 from 6) | WR | +0.00% (z +0.6) | 6/6 | +0.01% (z +0.7) | +0.04% (z +2.5) | -0.01% (z -0.6) | -0.02% (z -2.3) | -0.00% (z -0.1) | +0.02% (z +0.8) | +0.02 / +0.09 |
| derived (targets 0.75 from 3, RB from 4; RB carries 0.35 from 6) | TE | +0.02% (z +1.2) | 6/6 | +0.05% (z +1.7) | +0.03% (z +0.6) | +0.00% (z +0.2) | +0.01% (z +0.5) | +0.00% (z +0.1) | +0.10% (z +1.0) | +0.07 / +0.13 |
| RB targets only, 0.75 from 4 | RB | -0.01% (z -0.4) | 6/6 | +0.00% (z +0.2) | -0.01% (z -0.6) | -0.01% (z -0.3) | +0.00% (z +0.0) | -0.02% (z -1.1) | -0.03% (z -0.6) | -0.04 / +0.01 |
| RB carries only, 0.35 from 6 | RB | -0.00% (z -0.2) | 5/6 | -0.00% (z -0.1) | -0.01% (z -1.1) | -0.00% (z -0.0) | +0.00% (z +0.1) | -0.01% (z -1.0) | -0.01% (z -0.6) | +0.03 / +0.06 |
| RB targets 0.75 from 3 (the pooled pick) | RB | -0.01% (z -0.5) | 6/6 | +0.00% (z +0.1) | -0.01% (z -0.5) | -0.01% (z -0.5) | -0.00% (z -0.2) | -0.02% (z -1.2) | -0.01% (z -0.3) | -0.03 / -0.01 |

## 5. The switch, and what adopting needs

- `model.SHARE_SPLIT_TUNED = False` (unchanged name). `model.season_share_blend(pos, games=None, kind="targets")` is the one reader: off, it returns today's 0.75 for a WR/TE target share at any game count and 0 elsewhere, so `model.role` is today's arithmetic. On, it reads `SEASON_SHARE_BY_GAMES = {"WR": (0.75, 3), "TE": (0.75, 3), "RB": (0.75, 4)}` and `SEASON_CARRY_BY_GAMES = {"RB": (0.35, 6)}` as (season weight, from which healthy game this season), the window alone before; `games` is the count of the season games the season share is built on. `SHARE_SPLIT_POS = ("WR", "TE", "RB")` names the positions the switch covers, so it can go on at WR and TE while RB waits. The last job's flat 60/40 table (`SEASON_SHARE_DERIVED`) is gone: one weight was the wrong form.
- `tests/test_share_split.py` (in `OFFLINE_TESTS`, passes with numpy hidden; the whole offline gate passes, 3,505 tests): off serves 75/25 at two and at four games and leaves a back alone; on, a receiver with two games reads the window alone and 75/25 from his third, a back from his fourth with his carries waiting for six; a position outside `SHARE_SPLIT_POS` keeps today's; **on at `FIELDS_VERSION` 18 fails.** Six deliberate breaks (switch on, a start game moved, the gate dropped, the carry path cut, the game count not passed, `SHARE_SPLIT_POS` ignored) each fail a test.
- **To adopt (the owner's word):** `FIELDS_VERSION` 18 -> 19; training rows and the Blend's stores rebuilt (`backfill.py --replace`, `train_blend.py current`), merged first, then the stores pushed to `blend-train`; a full check of served RB, WR and TE on three tree seeds before RB goes on. This job pushed nothing and touched no store.

## 6. Not done

- Served (Blend) MAE under the derived form (reason and the evidence on record are in the verdict).
- `SHARE_WEIGHTS` 4-3-2-1, `PREV_SEASON_FACTOR` 0.5 and the window length were held. The last job found a 6-game window better on the share in games 1-3 for the same reason the gate is (more of last season); with the gate in place that should be re-read, as its own job.
- The fully-healthy-games path (`healthy_share.py`, off) counts its own games; the gate there was not walked.
- A WR/TE carry share stays the window alone (too few carries to derive anything).
