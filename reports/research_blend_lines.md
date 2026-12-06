# Does the blend ignore the game lines? (research, 6 Dec 2026)

**Trigger (owner, 6 Dec 2026):** "Mcckonkey should not be benched for douglas this. Find the error", then "ladd has a way better qb throwing to him and is wr1" and "Ladd was also injured and not put as an out or ir in games this year".
Week 13 live: Caleb Douglas (MIA, team implied 10.0, a 16.5-point underdog, total 36.5) is 9.10 on the shipped WR blend (E4+s) against 6.49 on own_model (the champion); Ladd McConkey (LAC, implied 17.75, a 6-point underdog, total 41.5) is 7.55 against 9.44.

Measured on the walk-forward rows (rolling origin 2021–26, the bake-off harness, `.cache/blend/mat` + `.cache/blend/wf`), paired on identical rows, SE clustered by team-game, seasons weighted equally. The no-change control scores exactly 0 in every table. Scripts: `scripts/dev/bakeoff/lines/`. Nothing is wired.

## Summary

**What is wrong.**
- **The WR blend is nearly blind to a single game's lines, and the champion is not.** Re-scoring history with the team's implied total moved from 10 to 30, holding everything else:
  - The champion moves **0.28 points per point** of implied total for a starter (top 24 a week): 10.2 → 15.9.
  - E4 (the shipped mean of L2 and M1) moves **0.06**: 12.8 → 14.0. L2 alone moves 0.04, M1 0.09.
  - On all rows: champion 0.12, E4 0.035.
- **The data sides with the champion on the slope.** Given the usage core (`om_xpts_cq`) and the team's season scoring, a starter's actual points rise **0.26 a point** of implied total. The champion's numbers rise 0.21, the blend's 0.11. What the blend leaves is measurable: for starters, actual − ship still rises 0.11 a point of implied (z 2.0); L2's leftover is 0.15 (z 2.7); the champion's 0.055 (z 1.0).
- **It costs little in history.** The ship still beats the champion in every line band with enough rows (all rows: +1.8% to +3.3% by implied band). On extreme-line rows it gains +2.03% (z 4.7). On starters in extreme-line games it is level: +0.42% (z 0.5).
  - The flatness shows as a drift in bias: on starters the ship sits 0.4 points under the champion at implied ≤ 19 and 1.1 under at 27+ (fav 10+: −2.39 against −1.29).
  - Douglas's game is almost outside the data. Implied ≤ 13: 68 WR rows in six seasons, one of them a starter. Dog 10+: 55 starter rows.
  - At the median the ship is calibrated in every implied band (48–50% of results above it). The leftover line signal lives in the mean, among starters.
- **Why it is flat** (section 3): the lines are 38 of 1,732 columns under one heavy LAD-ridge penalty (λ = 3,000). Their information is shared with correlated team columns (QB rating r = 0.56, team scoring r = 0.36), which describe the team's season rather than this game. Neither member rescales a player's usage by the game the way own_model's `om_xpts_imp_cq` (usage × implied / 22) does.
  - With L2's line penalty cut to 1/100, its starter slope quadruples (0.04 → 0.15), so the penalty, not the data, flattens it.
  - The trees spend 5% of their gain on line columns.
  - The clip is not involved.
- **The pair is mostly not about the lines.** The blend's main reason is usage:
  - Douglas is MIA's lead target: 27% conditional target share, 8.97 expected targets, 6.75 targets a game.
  - McConkey is not LAC's lead: 17% share, 4.03 expected targets, 4.75 a game, diluted by his hurt games.
  - The champion's own usage core says the same (`om_xpts_cq` 14.1 vs 7.9). Only its line scaling makes them equal (`om_xpts_imp_cq` 6.40 vs 6.39) and puts McConkey ahead.
  - With the blend's own slope, moving Douglas's game from implied 10 to McConkey's 17.75 adds about 0.5 points; the champion's slope would add about 2.2.

**Which fix.**
- **Nothing passes the 2-SE path.**
- **Recommended, on the sound-and-not-harmful path: c_imp.** Lean the shipped number toward the champion as the team's implied total gets extreme: weight 0 within 3 points of 22, rising to 0.5 at 12 points or more away. The weight forms were registered before scoring.
  - WR vs the ship: +0.04% (z 1.2), level or better in all six seasons, 2026 +0.06%, extreme-line rows +0.10%, top 12 +0.14%, top 24 +0.07%.
  - Also sound at RB (+0.05%, 6/6) and TE (−0.02%, top 12 +0.15%).
  - It costs nothing measurable elsewhere.
  - It narrows but does not flip the pair: McConkey 7.69, Douglas 7.79.
- **To flip the pair as well, add the expected starter's quality inputs to the WR members** (`qb` variant), which is the owner's second point. qb + c_imp: McConkey 8.15, Douglas 7.57. Sound path: +0.02% pooled, 6/6, extreme +0.06%; costs 2026 −0.08% (z −0.5) and top 24 −0.04%.
- **Rejected:**
  - (a) E6+s: fails the sound path, pooled −0.12% (z −1.3), and leaves Douglas ahead (8.31 vs 8.27).
  - (b) the additive line correction: the median regression finds nothing to add.
  - A blanket 1/3 champion weight.

**QB quality (owner's second point).**
- **The WR blend has no input for the expected starter's own quality level.** It sees only:
  - the starter relative to the QBs behind the player's recent numbers (`qb_good_delta`, LAC +0.03 vs MIA −0.04);
  - team-season QB aggregates (`t_qbr_*`).
- The level (`qb_good`: LAC −0.03, MIA −0.19) is in the store on RB rows only.
- **WR starters with a low-tercile expected starter are the one cell where the ship clearly loses to the champion:** −2.59% (z −2.4).
- Adding the level (and its interactions with target share) is level in history (−0.00%). Live it moves the pair by about 1 point (gap −1.54 → −0.59), mostly through the trees.

**Played hurt (owner's third point).** Cleaning a player's season usage of games he played hurt does **not** predict better: it loses on target share (−0.20 points of share MAE, z −4.9), because a player who played hurt usually plays hurt again. A correction input built on it loses or ties at every check (section 8). It only helps when we already know he played a full game, which is hindsight. McConkey's diluted share is a real risk the model is right to carry until he shows a healthy run.

## 1. Bands: shipped recipe against the champion (Q1)

**Script:** `bands.py WR E4 E6+s`.
- Gain is the fall in MAE against the champion, as % (z). Bias is mean number − actual (negative because these are medians of a right-skewed outcome; compare columns, not levels).
- "Starters" are each week's top 24 WR by the champion.
- "(small)" marks n < 150. A gain without a z means one season had a single cluster. The full tables, game total included, are in Appendix A.

**WR, team implied total**

| Band | n all | ship gain, all | champ / ship bias, all | n starters | ship gain, starters | champ / ship bias, starters |
|---|---|---|---|---|---|---|
| ≤13 | 68 (small) | −0.89% | −0.40 / −0.51 | 1 (small) | n/a | n/a |
| 13–16 | 656 | +3.26% (z 2.8) | −1.24 / −1.25 | 39 (small) | −4.37% (z −1.4) | −2.25 / −2.00 |
| 16–19 | 2,136 | +2.61% (z 4.1) | −1.27 / −1.35 | 177 | +1.59% (z 0.9) | +0.25 / −0.16 |
| 19–23 | 4,657 | +2.56% (z 6.2) | −1.50 / −1.58 | 741 | −0.20% (z −0.3) | −1.55 / −1.94 |
| 23–27 | 3,992 | +2.29% (z 5.1) | −1.26 / −1.49 | 936 | +0.76% (z 1.0) | −1.28 / −2.03 |
| 27+ | 1,409 | +1.81% (z 2.4) | −1.13 / −1.57 | 386 | +0.91% (z 0.7) | −0.97 / −2.08 |

**WR, spread** (+ = favourite)

| Band | n all | ship gain, all | n starters | ship gain, starters | champ / ship bias, starters |
|---|---|---|---|---|---|
| dog 10+ | 842 | +2.88% (z 2.8) | 55 (small) | +0.01% (z 0.0) | −1.61 / −1.84 |
| dog 7–10 | 1,020 | +2.37% (z 2.9) | 99 (small) | +1.13% (z 0.5) | +0.34 / −0.00 |
| dog 3–7 | 3,121 | +2.69% (z 5.5) | 436 | +0.49% (z 0.6) | −2.02 / −2.30 |
| ±3 | 2,972 | +2.44% (z 4.7) | 553 | −0.47% (z −0.5) | −1.23 / −1.75 |
| fav 3–7 | 3,118 | +2.69% (z 5.0) | 691 | +0.98% (z 1.1) | −1.13 / −1.90 |
| fav 7–10 | 1,009 | +2.05% (z 2.2) | 237 | +0.16% (z 0.1) | −0.38 / −1.50 |
| fav 10+ | 836 | +0.33% (z 0.3) | 209 | −0.67% (z −0.4) | −1.29 / −2.39 |

**Totals over the extreme-line rows** (implied ≤ 16 or > 27, or |spread| ≥ 7):
- All rows: 4,317, ship +2.03% (z 4.7).
- Starters: 741, ship +0.42% (z 0.5).
- Game total ≤ 37: 556 rows, ship +3.60%; starters 40 (small), −4.2%.

**Reading.**
- **The ship is not worse than the champion in any band with enough rows.** Its gain narrows toward the favourite / high-total end (fav 10+ all rows +0.33%; starters level).
- **On starters the bias drifts with the lines.** The ship is about 0.4 under the champion's bias in the middle and 1.1 under at implied 27+ and fav 10+. That is the flat slope of section 2 seen in the data.
- **The champion's MAE edge is not significant in any starter cell.**
- **Douglas's cell barely exists.** Implied ≤ 13 has 68 rows, one of them a starter. Dog 10+ starters: 55. No historical test can tell how either model does on a WR the models rank as a starter in a 10-point team total.

## 2. Line sensitivity (Q2)

**Partial dependence** (`pd.py WR`, `pd_report.py WR`).
- **Refits.** Each season's 4-week blocks are refitted point-in-time with the frozen grid points: L2, M1, and the champion (`champ_fs_fit`). M1's block refit is its shipped schedule, and it reproduces the stored M1 exactly. L2 and the champion refit weekly in the bake-off; their block refits are within 0.017 MAE of the stored series (L2 4.534 vs 4.517).
- **The move.** Each graded row is re-scored with the team implied total set to 10 / 14 / 18 / 22 / 26 / 30. The opponent's implied total is held, so the game total and the spread move with it.
- **Moved with it:**
  - `t_g_implied`, `implied`, `t_g_opp_implied`, `g_total`, `total`, `t_g_spread`, `spread`;
  - `g_spread_home`, `g_spread_abs`, `t_g_dog7`, `t_g_fav7`, `g_shootout` (total ≥ 50 and |spread| ≤ 3.5, the store's rule, reproduced exactly);
  - `t_g_wp` and `g_home_wp` (logit + 0.138 a point of spread, the data's own slope);
  - `li` and `t_g_li` (+ the log ratio);
  - `snap_x_imp` (snap4 × implied);
  - `opp_x_imp`, `om_opp_x_imp`, `om_xpts_imp_cq` (× new/old implied).
  - The champion gets the same moves through its legacy inputs.
- **Held:** every usage and volume column, including `om_xtgt_cq` and `om_xpts_cq` (own_model's team volume comes from team history, not the lines; `later_weeks.neutral_row` holds them too), and team pace, scoring and QB history.

**Mean number at each implied total**

| Model | 10 | 14 | 18 | 22 | 26 | 30 | slope / point | % of number / point |
|---|---|---|---|---|---|---|---|---|
| **All rows (12,918)** | | | | | | | | |
| L2 | 6.06 | 6.20 | 6.32 | 6.44 | 6.53 | 6.60 | +0.027 | 0.69 |
| M1 | 5.93 | 6.10 | 6.25 | 6.50 | 6.67 | 6.78 | +0.042 | 0.60 |
| E4 (ship's members) | 6.00 | 6.15 | 6.29 | 6.47 | 6.60 | 6.69 | +0.035 | 0.63 |
| champion | 4.88 | 5.42 | 5.91 | 6.36 | 6.79 | 7.20 | **+0.116** | 0.83 |
| E6 | 5.63 | 5.91 | 6.16 | 6.43 | 6.66 | 6.86 | +0.062 | 0.69 |
| **Starters (2,280)** | | | | | | | | |
| L2 | 13.21 | 13.39 | 13.57 | 13.72 | 13.85 | 13.96 | +0.037 | 0.28 |
| M1 | 12.35 | 12.71 | 13.03 | 13.67 | 14.00 | 14.11 | +0.088 | 0.66 |
| E4 | 12.78 | 13.05 | 13.30 | 13.69 | 13.92 | 14.04 | +0.063 | 0.47 |
| champion | 10.23 | 11.45 | 12.61 | 13.72 | 14.80 | 15.87 | **+0.282** | 2.06 |
| E6 | 11.93 | 12.52 | 13.07 | 13.70 | 14.22 | 14.65 | +0.136 | 1.00 |

**What the data says the slope should be** (`assoc.py WR`). These are least-squares slopes on the implied total, in points per point of implied, given the usage core `om_xpts_cq` and the team's season scoring (`t_pace_pts_both_g_s`):

| Rows | actual points | champion | ship | L2 | M1 |
|---|---|---|---|---|---|
| all | +0.093 | +0.093 | +0.064 | +0.066 | +0.064 |
| starters | **+0.259** | +0.205 | +0.109 | +0.083 | +0.142 |

**Residual signal** (`resid.py WR`, `pd_report.py`):
- Least squares of actual on (number, implied); the implied coefficient is the line signal the number leaves.
  - All rows: champion −0.008 (z −0.5), ship +0.015 (z 1.0), E6+s +0.002.
  - Starters: champion +0.055 (z 1.0), **ship +0.111 (z 2.0)**, E6+s +0.075 (z 1.3), L2 +0.149 (z 2.7), M1 +0.083 (z 1.5).
- **At the median** (what MAE grades), the ship is calibrated by line band: 48.0–49.5% of results above it in every implied band with 150+ rows, and its median residual is 0.00 in each.
- The exact median regression of the residual on the implied total (LP, `QuantileRegressor`) gives slope 0.000 for the ship, the champion and L2. About 2% of residuals are exactly 0 and sit at the median.
- So the leftover line signal is in the mean and in the starters' tail, not in the median of all rows. That is why it barely moves MAE.

**Answer to Q2.**
- The blend's members move about a quarter as much as the champion on the lines (starters: E4 0.06 vs 0.28 points a point).
- The data's slope for starters (0.26) is close to the champion's and well above the blend's.
- There is residual line signal the ship leaves for starters (+0.11 a point, z 2.0), and none at the median of all rows.
- For Douglas (implied 10, against McConkey's 17.75) the blend's slope is worth about 0.5 points; the champion's about 2.2.

## 3. Why (Q3)

**Evidence** is from the members fitted as of 2026 Week 13 (`cand_refit.py`, `_q3` in `live_WR_<variant>.json`; they reproduce the saved live members exactly: Douglas L2 9.3266, M1 9.1119), and from the history refits.

- **Ridge shrinkage across 1,732 columns: the main cause for L2.**
  - At λ = 3,000 (the frozen choice since 2022), L2's coefficients on standardized columns sum to 28.2 in absolute value. The largest single coefficient is 0.14 points a SD (`a_room_act_sh`). Correlated noise columns, such as four kickoff-return-yards windows at 0.085 each, take as much as anything.
  - The 38 line columns together hold 0.86. `t_g_implied` itself is not in the top. The line effect L2 has comes through own_model's interaction columns: `om_opp_x_imp` 0.071, `om_xpts_imp_cq` 0.057, `snap_x_imp` 0.055.
  - **Test:** the line columns' penalty cut to λ/100 (`lines_free`).
    - L2's line coefficients rise to 4.5 in total (`om_opp_x_imp` 0.88).
    - L2's partial-dependence slope rises from 0.037 to 0.151 for starters (all rows 0.027 → 0.064), and E4's from 0.063 to 0.120.
    - So the penalty, not the data, keeps L2 flat. But MAE barely moves: −0.01% (z −0.2), section 4.
- **The trees: depth and regularisation limit an interaction.**
  - The line effect on a receiver is multiplicative: his usage × the team's scoring. M1 (7–15 leaves, 50–150 rows a leaf, 200–400 trees at rate 0.03, column share 0.5) spends 5% of its gain on line columns. Almost all of that goes through the pre-multiplied `om_xpts_imp_cq` and `om_opp_x_imp`. The raw lines barely appear (`g_home_wp` 0.2% of gain).
  - Its top split is `p_target_share_h2` (21% of gain).
  - It reproduces about a third of the champion's starter slope (0.088 vs 0.282). No tree variant was tried: monotone constraints are refused with the l1 objective.
- **The clip is not it.** Standardized line columns run from −3.3 to +3.2 SD (`li` to −5.1), and the clip is ±6. Under 0.04% of rows reach the clip on any line or `om_*_imp` column.
- **Collinearity: line information also arrives through team-season columns,** which a single game cannot move.
  - `t_g_implied` correlates +0.56 with `t_qbr_s`, +0.53 with `t_qbr_l4`, +0.36 with team scoring (`t_pace_pts_both_g_s`) and +0.43 with `snap_x_imp`.
  - The raw cross-sectional slope of each number on implied is similar: champion 0.23, ship 0.20.
  - Given usage and team scoring it splits: champion 0.093, ship 0.064 (all rows); champion 0.21, ship 0.11 (starters).
  - So much of what the lines say about good offences, the blend learns from team history. What it misses is the game-specific part: this week's line against the team's usual level. That is exactly Douglas's case: MIA at 10 points is far below its own season scoring.
- **Do the lines truly add little once usage is known? At the median, yes.**
  - The ship is median-calibrated in every line band, and the exact median regression of its residual on the lines is 0.
  - Freeing the lines doubles the slope and does not change MAE (section 4).
  - The signal is real in the mean and for starters (0.26 a point in the data, z 2.0 left by the ship). Low-implied starter rows are rare: 2% of WR starter rows are at implied ≤ 16 (40 of 2,280), against 17% at 27+. MAE over all rows cannot see it, and the starter-only cells are too noisy to pass a bar.

## 4. Candidate fixes (Q4)

**Rules applied** (CLAUDE.md "How a change is adopted"):
- 2-SE path: pooled z > 2, gain ≥ 0.5%, 4 of 6 seasons won or tied (z ≥ −1), 2026 ≥ 0.
- Sound path: pooled, 2026 and targeted-rows z all ≥ −1. The targeted rows are the extreme-line rows (implied ≤ 16 or > 27, or |spread| ≥ 7).
- Top N a week is each week's top N by the base ∪ the candidate.
- Every table has a no-change control scoring exactly 0.

**Live Week 13 pair.** Each candidate's numbers use the saved live members and champion, or this job's refits as of 2026 Week 13, plus the live shift (−0.125, the ship − E4 of the saved numbers). Midweek builds were not replayed (see "What could not be tested").

### (a) WR = E6+s (champion as a third member), `cand_a.py`

| Candidate vs ship | Pooled | Seasons | 2026 | Extreme-line rows | Top 12 | Top 24 | 2-SE / sound |
|---|---|---|---|---|---|---|---|
| E6+s | −0.12% (z −1.3) | 5/6 | −0.09% (z −0.3) | +0.04% (z 0.3) | +0.08% (z 0.4) | +0.07% (z 0.4) | fail / **fail** (pooled z < −1) |
| E6 (no shift) | −0.20% (z −2.0) | 4/6 | +0.01% | −0.06% | +0.22% (z 0.9) | +0.19% (z 1.1) | fail / fail |

- Against the champion, E6+s is +2.26% (z 12.8), 6/6; the ship is +2.37% (z 9.4).
- **Live pair:** E6 McConkey (8.40 + 6.96 + 9.44) / 3 = 8.27; Douglas (9.33 + 9.11 + 6.49) / 3 = 8.31. **It does not fix the pair**, and it fails the sound path on pooled error. Rejected.

### (b) Walk-forward line correction on the ship's residual, `cand_bc.py`

Median regression (exact LP), refitted at each 4-week block on every earlier graded row:

| Candidate vs ship | Pooled | Seasons | 2026 | Extreme | Top 12 | Top 24 | Paths | Live McConkey / Douglas |
|---|---|---|---|---|---|---|---|---|
| b_add (knots at 16, 27, and spread) | −0.10% (z −2.5) | 4/6 | 0.00% | −0.13% (z −1.7) | −0.06% | −0.03% | fail / fail | 7.55 / 8.94 |
| b_mult (ship × (a·(imp − 22) + d·spread)) | −0.05% (z −0.9) | 5/6 | +0.11% (z 0.7) | −0.11% (z −0.9) | −0.05% | +0.09% | fail / pass | 7.34 / 8.37 |

- The additive fit is degenerate at the median: the coefficients are almost all 0, because the ship is median-calibrated by band.
- The proportional form finds +1.3% a point of implied per point of number (−0.47% a point of spread). That is the right size for starters, but it does not gain on MAE.
- At TE, b_mult is +0.07% (z 0.8, 6/6), with extreme +0.31% (z 1.6) and top 12 +0.43% (z 1.8): sound, not 2-SE. At RB: +0.01%.

### (c) Lean to the champion as the line gets extreme, `cand_bc.py`

p = (1 − w) ship + w champion. The weights were registered before scoring:

| Candidate vs ship | w | Pooled | Seasons | 2026 | Extreme | Top 12 | Top 24 | Paths | Live McConkey / Douglas |
|---|---|---|---|---|---|---|---|---|---|
| **c_imp** | 0.5 × clip((\|imp − 22\| − 3)/9, 0, 1) | **+0.04% (z 1.2)** | **6/6** | +0.06% (z 0.7) | +0.10% (z 1.2) | +0.14% (z 1.4) | +0.07% (z 1.1) | fail / **pass** | 7.69 / 7.79 |
| c_sp | 0.5 × clip((\|spread\| − 3)/11, 0, 1) | +0.05% (z 1.0) | 5/6 | +0.18% (z 1.5) | +0.12% (z 0.9) | +0.18% (z 1.3) | +0.12% (z 1.2) | fail / pass | 7.81 / 7.79 |
| c_both | max of the two | +0.03% (z 0.7) | 5/6 | +0.14% | +0.09% | +0.17% | +0.09% | fail / pass | 7.81 / 7.79 |
| c_third | 1/3 everywhere | −0.12% (z −1.4) | 5/6 | +0.03% | +0.02% | +0.15% | +0.15% | fail / fail | 8.18 / 8.23 |

- **RB** (on the shipped E3+R3+s): c_imp +0.05% (z 1.2), 6/6, 2026 +0.07%, top 12 +0.15% (z 1.8). Sound.
- **TE:** c_imp −0.02% (z −0.6), top 12 +0.15% (z 1.7). Sound. c_sp and c_both lose pooled at TE (z −1.8).

### (d) Refit the members, `cand_refit.py` + `cand_eval.py`

Every variant and its base are refitted on the same 4-week blocks with the frozen grid points. The base refit is −0.25% (z −4.0) against the shipped weekly series, so variants are compared with the base refit.

| Variant vs base refit | E4 slope / point (all / starters) | Pooled | Seasons | 2026 | Extreme | Top 12 | Top 24 | Paths | Live McConkey / Douglas |
|---|---|---|---|---|---|---|---|---|---|
| base | 0.035 / 0.063 | 0 (control) | | | | | | | 7.55 / 9.09 |
| lines_free (line columns at λ/100 in L2) | 0.053 / 0.120 | −0.01% (z −0.2) | 5/6 | −0.10% (z −0.9) | +0.06% (z 0.7) | +0.10% (z 0.7) | +0.09% (z 0.9) | fail / pass | 7.39 / 8.60 |
| qb (starter-quality inputs, both members; section 6) | 0.033 / 0.060 | −0.00% (z −0.1) | 6/6 | −0.09% (z −0.7) | −0.03% | −0.04% | −0.07% | fail / pass | 8.05 / 8.64 |
| lines_qb (both) | 0.050 / 0.115 | −0.04% (z −0.6) | 4/6 | −0.20% (z −1.2) | +0.01% | +0.05% | −0.01% | fail / **fail** (2026) | 7.87 / 8.18 |

**Carried onto the ship** (ship + (variant − base), `cand_combo.py`), alone and with (c):

| Candidate vs ship | Pooled | Seasons | 2026 | Extreme | Top 12 | Top 24 | Paths | Live McConkey / Douglas |
|---|---|---|---|---|---|---|---|---|
| ship + qb | −0.01% (z −0.3) | 5/6 | −0.11% | −0.04% | −0.05% | −0.12% (z −1.4) | fail / pass | 8.05 / 8.64 |
| ship + qb + c_imp | +0.02% (z 0.4) | 6/6 | −0.08% | +0.06% | +0.09% | −0.04% | fail / pass | **8.15 / 7.57** |
| ship + qb + c_sp | +0.03% (z 0.5) | 6/6 | +0.06% | +0.08% | +0.12% | +0.05% | fail / pass | **8.24 / 7.57** |
| ship + lines_free + c_imp | −0.00% (z 0.0) | 5/6 | −0.03% | +0.13% (z 1.1) | +0.17% | +0.15% (z 1.3) | fail / pass | 7.53 / 7.55 |
| ship + lines_free + c_sp | +0.02% (z 0.2) | 4/6 | +0.12% | +0.17% | +0.20% | +0.20% (z 1.4) | fail / pass | 7.67 / 7.55 |

**Reading.**
- **Nothing passes the 2-SE path.** Every gain is under 0.2% and under z 1.5. The line blindness is real in the slope but small in error, because extreme-line starter rows are rare and noisy.
- **Several candidates pass the sound-and-not-harmful path** (owner's rule, 27 Nov: real and measured, pooled, 2026 and targeted z ≥ −1).
  - The best-behaved is **c_imp**: positive in all six seasons, gains on extreme rows, top 12 and top 24. It passes at all three positions (WR +0.04%, RB +0.05%, TE −0.02%).
  - It models the measured gap directly: the blend's line slope is a quarter of the data's for starters, and the champion's matches the data.
  - Alone it does **not** flip the pair (McConkey 7.69, Douglas 7.79: level).
- **The starter-quality inputs move the pair the most** (the trees use them: M1 McConkey 6.96 → 7.97, Douglas 9.11 → 8.36), and are level in history (−0.00% to −0.01%).
- **qb + c_imp flips the pair** (McConkey 8.15 vs Douglas 7.57) and passes the sound path: +0.02% pooled, 6/6, extreme +0.06%. Its costs are 2026 −0.08% (z −0.5) and top 24 −0.04%. That choice belongs to the owner.

## 5. RB and TE (Q5)

**Recipes.** Ship = the shipped this-week recipe: TE E6 + rank member + shift; RB E3 + rank member + shift where the weekly scrape exists (rank-free E3+s otherwise). The rank member is as `train_blend.stored_numbers` builds it; the 3-day freshness gate is not applied in history. Full tables are in Appendix A.

| | RB | TE |
|---|---|---|
| Overall | +2.10% (z 6.8) | +1.85% (z 7.0) |
| Extreme-line rows | +2.10% (z 4.1), n 2,610 | +1.66% (z 3.4), n 2,583 |
| Starters on extreme-line rows | −0.06% (z −0.1), n 411 | **−1.43% (z −1.4)**, n 420 |
| Starters, implied 27+ | −0.29% (z −0.2), n 221; bias champ −1.57 / ship −2.76 | **−1.83% (z −1.2)**, n 219; bias −1.16 / −2.10 |
| Starters, fav 10+ | +1.98%, n 123 (small); bias −0.72 / −2.09 | −2.08% (z −1.0), n 127 (small); bias −1.01 / −1.99 |
| Starters, implied 16–19 | +0.78% (z 0.3), n 88 (small) | −0.63% (z −0.3), n 93 (small) |
| Residual LS slope on implied, starters (actual − number) | champion +0.29 (z 2.3), ship +0.37 (z 2.9), E6+s +0.37 (z 3.0) | champion −0.02, ship +0.12 (z 1.2), E6+s +0.11 (z 1.2) |
| Median calibration by implied band, all rows | ship 48–50% above in every band | ship 43.6–44.4% above, flat across bands |

**Reading.**
- **Same pattern, despite the champion's weight.** Both include the champion at about a third, or through the stack, and both show the bias drift on starters as the lines get favourable.
- **TE is the clearest.** On starters in extreme-line games the ship is −1.4% (z −1.4), and −1.8% at implied 27+. Not significant, but in the direction of the hypothesis. TE starters are 12 a week, so the cells are small.
- **RB starters carry line signal that even the champion leaves** (+0.29 a point, z 2.3; the ship +0.37, z 2.9). There, the lines are under-priced by everyone.
- **TE partial dependence** (`pd.py TE`; same moves; TE has no `om_xpts_imp_cq`). On starters, an implied point is worth: champion 0.129 (1.31% of the number), E6 0.077, E4 0.051 (L2 0.034, M1 0.068).
  - The ship leaves +0.095 a point (z 1.6) for starters; the champion leaves −0.011.
  - Even with the champion at a third, the TE blend has 60% of the champion's slope.
- **TE's median sits under the result in every band** (about 44% above, the known TE shift issue), flat across the lines.

## 6. QB situations (Q6, Q7)

**Q7: does any blend column identify tonight's starter's quality?**
- **Partly, and only as a ratio.** The WR rows carry:
  - `qb_good_delta`: the expected starter's quality index minus that of the QBs behind the player's recent numbers;
  - `q_swap`: the report rules out the last game's passer;
  - `om_xtgt_cq` and `om_xpts_cq`: own_model's expected targets and points, which include the expected starter's team-volume index and catch-rate ratio (`om_qvol`, `om_qcr`) relative to recent QBs.
- **No WR or TE column gives the starter's own level.**
  - `qb_good` (his quality index), `om_qvol` and `om_newqb` are in the store but filled on RB rows only.
  - `t_qbr_*` are team-season and last-4 aggregates, which mix games another QB started.
- **Live Week 13.** LAC `qb_good_delta` +0.028 (the expected starter is slightly better than the QBs behind McConkey's numbers); MIA −0.035. Taken from the team's RB rows: LAC `qb_good` −0.025, MIA −0.189.
- So McConkey's QB edge reaches the blend only as a +0.03 ratio and through `om_xpts_cq`. The level gap (−0.03 vs −0.19) is not an input.

**Q6: bands.** The team-level QB columns come from the store's RB rows of the same team-week (`qbctx.py`). Gain against the champion, % (z):

| WR subset | n all | ship, all | n starters | ship, starters | champ / ship bias, starters |
|---|---|---|---|---|---|
| QB-change event (`om_newqb` or \|delta\| ≥ 0.08) | 1,104 | +2.28% (2.1) | 83 (small) | +1.13% (0.3) | +0.91 / +0.56 |
| new starter (`om_newqb`) | 134 (small) | +3.67% (1.4) | 19 (small) | +1.40% | −0.32 / −0.46 |
| upgrade (delta ≥ +0.08) | 450 | +2.55% (1.3) | 25 (small) | +13.99% (2.3) | +1.42 / +0.18 |
| downgrade (delta ≤ −0.08) | 586 | +1.18% (0.8) | 47 (small) | −4.63% (−0.9) | +0.20 / +0.33 |
| starter differs from recent QBs (delta ≠ 0) | 8,854 | +2.40% (7.6) | 1,422 | +0.06% (0.1) | −1.23 / −1.89 |
| same QB (delta = 0) | 4,064 | +2.38% (5.7) | 858 | +0.50% (0.7) | −1.18 / −1.80 |
| `q_swap` | 318 | +3.04% (1.7) | 34 (small) | +0.80% (0.1) | +0.07 / −0.10 |
| **starter quality, low tercile** (`qb_good` < −0.026) | 4,026 | +1.96% (4.1) | 440 | **−2.59% (z −2.4)** | −1.15 / −1.70 |
| starter quality, mid | 4,373 | +2.66% (6.2) | 778 | +1.61% (2.1) | −1.03 / −1.59 |
| starter quality, high (≥ +0.033) | 4,519 | +2.45% (6.0) | 1,062 | +0.42% (0.6) | −1.36 / −2.12 |

- **WR starters with a poor expected starter (low tercile) are the one cell where the ship clearly loses to the champion:** −2.59% (z −2.4); E6+s −1.50% (z −2.0). That is Douglas's case (MIA `qb_good` −0.189, deep in the low tercile).
- **There the ship sits further under the result than the champion** (bias −1.70 vs −1.15), and in the high tercile too (−2.12 vs −1.36). So the loss is not over-projection of poor-QB receivers; it is the ship's spread of errors.
- **TE and RB** (Appendix A):
  - TE starters, high tercile: −0.67% (z −0.9). TE QB-change event: +0.96%. TE new starter: −4.1% (z −1.4, n 100).
  - RB starters, low tercile: level (−0.01%). RB QB-change event: +4.43% (z 3.5).
- No QB cell other than WR low-tercile starters reaches |z| 2.

## 8. Played hurt / left early (Q8)

**Definition** (`hurt.py`, point-in-time: built only from his games before the row's week).
- A **partial game** is a game where his snap share was under 60% of his healthy level, and he was listed (`a_rep_on`) on that week's report or the next week's.
- His **healthy level** is the median snap share of his earlier games this season with no listing; it needs at least 2 such games.
- The next week's report is out before the next game, so a Friday build has it. The `--strict` variant uses only that week's own report, for a midweek build.

**Usage levels compared** (season to date):
- `tsh_all`: targets over team targets.
- `tsh_clean`: the same with partial games dropped.
- `tsh_half`: partial games at half weight, as rule 3 treats inflated games.
- `d_hurt` = `tsh_clean` − `tsh_all`.

**WR results** (12.2% of graded rows have 1+ partial games this season: 1,600 rows):

| Rows | n | Target-share MAE ×100: all-games level | clean | half | clean gain | half gain |
|---|---|---|---|---|---|---|
| 1+ partial games | 1,600 | 5.622 | 5.818 | 5.669 | −0.196 (z −4.9) | −0.047 (z −2.7) |
| … not on this week's report (point-in-time gate) | 1,203 | 5.430 | 5.558 | 5.451 | −0.129 (z −3.1) | −0.021 (z −1.1) |
| … on this week's report | 396 | 6.200 | 6.604 | 6.329 | −0.404 (z −4.2) | −0.129 (z −3.0) |
| … snap share 50%+ in the game being predicted (**hindsight**, diagnostic) | 766 | 6.951 | 6.838 | 6.847 | +0.113 (z 1.6) | +0.104 (z 3.3) |
| no partial games (control) | 10,202 | 6.161 | 6.161 | 6.161 | 0 | 0 |

- **The cleaned level predicts worse, even for players not on this week's report.** Partial games are informative: a player who played hurt tends to play hurt, or play less, again. The cleaned level wins only when we already know he played a full game, which is hindsight.
- **Points on those rows:** the ship beats the champion by +3.84% (z 4.7). Both sit about 48% above. Neither is biased there in a way the cleaned level would fix.
- **As a correction input** (a walk-forward median regression of the residual on `d_hurt` × projected team targets, in 4-week blocks; plain, and gated on not being listed this week):

| Candidate | Pooled | Seasons | 2026 | Rows with partial games | Top 24 | Paths |
|---|---|---|---|---|---|---|
| ship + correction | −0.06% (z −2.0) | 4/6 | −0.01% | −0.17% (z −1.0) | −0.11% (z −2.4) | fail / fail |
| ship + gated correction | −0.05% (z −2.0) | 4/6 | 0.00% | −0.13% (z −1.0) | −0.08% (z −1.8) | fail / fail |
| champion + correction | −0.02% (z −0.3) | 4/6 | −0.09% | −0.40% (z −1.0) | −0.14% (z −1.5) | fail / fail |
| champion + gated correction | −0.00% (z −0.1) | 5/6 | −0.02% | −0.21% (z −0.6) | −0.12% (z −1.4) | fail / sound |

- The fitted coefficient on the ship goes to 0 (the median regression finds nothing to add). On the champion it is negative (−0.2 to −0.3 points per cleaned target), the opposite sign to the hypothesis.
- **Against the earlier test.** `reports/research_2026_12_01.md` tested "left his last game hurt" as an injury-news input for returners: a flag, and level gaps without that one game, all −0.15% to 0.00%, dropped. This test is different in three ways:
  - it cleans the whole season's usage level, not just the last game;
  - it uses snap share against his own healthy level to find partial games, not an in-game exit;
  - it asks whether the cleaned level predicts usage, not points for returners.
- The earlier result does not formally cover it, but both point the same way.
- The store already carries the last-game version (`a_hurt_last`, `a_hurt_d_snap`, … in the `avail` group, which both members read).
- **Not tested:** recomputing all of the trees' and L2's usage columns (934 `p_*` columns) without partial games. Given that the cleaned share predicts worse than the all-games share, that would not help either.
- **McConkey:** his eight 2026 games include partial ones (12–49% of snaps with Questionable listings). The data says to keep the diluted share until his healthy run is longer, not to drop those games.

## Wiring (not done)
- **c_imp:** after the blend's this-week number and before the mean recipe, p = (1 − w) blend + w champion, with w = 0.5 × clip((|implied − 22| − 3)/9, 0, 1).
  - Where: `scripts/blend_live.py` (`_entry_blend`/`merged`, which already holds the champion's number per row as `champ`) or the recipe in `scripts/blend_model.py`.
  - The implied total is a live row column (`implied`).
  - Decide whether next week takes it too: next week's lines exist. Later weeks run on a neutral game (implied 22), so w = 0 there.
  - It also touches `data/blend_switch.json`'s note and `CLAUDE.md`'s blend line, plus a test in the blend suites.
- **Starter-quality inputs** (if adopted):
  - add `qb_good`, `om_qvol`, `om_newqb` to the WR/TE rows in the store (`scripts/fsg/` legacy group, today RB-only), and the two interactions;
  - re-freeze and refit (`scripts/train_blend.py freeze/extend`), re-export `data/models/blend_WR/`, and pass the parity check.

## What could not be tested
- **A monotone constraint on implied total in M1.** LightGBM refuses monotone constraints with the l1 objective, which is why the bake-off's M3 used scikit-learn's histogram boosting. Not rerun here.
- **Midweek builds** (as in `foundation_champion_check.md` 8c). They need the live replay harness with Wednesday statuses; not run. Lines are known midweek, so the line-sensitivity findings should not depend on the build day. The QB inputs depend on statuses (`q_swap`, the expected starter).
- **The candidates' live numbers through the real scorer.** The live pair is scored with this job's refits, fitted as of 2026 Week 13 the way `train_blend` fits them (L2 weekly; M1 at its 4-week refit week). It is checked against the saved live members in section 4, not through `blend_model`/`blend_live`.
- **L2 is refitted on 4-week blocks for the refit candidates and the partial dependence**, not weekly as shipped. Variants are compared with the base refitted on the same schedule; the base refit is 0.2% worse than the shipped weekly series.
- **Recomputing the members' 934 usage columns without partial games** (Q8 i). The cleaned target share already predicts worse than the all-games one (section 8).
- **TE's played-hurt correction:** the TE matrix has no `om_xtgt_cq` (not a TE input), so only the target-share test ran.
- **The rank member is in RB/TE's shipped series without the 3-day freshness gate.**


## Appendix A: generated tables

Verbatim output of the scripts (kept for the record; the sections above quote them).

### A1. WR bands

#### WR: shipped recipe vs champion by line bands

All graded rows 2021-26: 12918; overall ship gain +2.37% (z +9.4); extreme-line rows (implied <=16 or >27, or |spread| >= 7): 4317, ship gain +2.03% (z +4.7); starters on extreme rows 741, +0.42% (z +0.5)

##### WR Team implied total, all rows

| Band | n | Champion MAE | ship gain | E4 gain | E6+s gain | Champion bias | ship bias | E4 bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|---|---|
| <=13 | 68 (small) | 3.566 | -0.89% | -1.82% | +2.15% | -0.40 | -0.51 | -0.33 | -0.57 | 4.59 |
| 13-16 | 656 | 4.068 | +3.26% (z +2.8) | +3.14% (z +2.6) | +2.91% (z +3.7) | -1.24 | -1.25 | -1.04 | -1.35 | 6.12 |
| 16-19 | 2136 | 4.233 | +2.61% (z +4.1) | +2.41% (z +3.8) | +2.68% (z +6.0) | -1.27 | -1.35 | -1.14 | -1.43 | 6.62 |
| 19-23 | 4657 | 4.579 | +2.56% (z +6.2) | +2.52% (z +6.2) | +2.34% (z +8.2) | -1.50 | -1.58 | -1.37 | -1.65 | 7.61 |
| 23-27 | 3992 | 4.789 | +2.29% (z +5.1) | +2.22% (z +5.0) | +2.15% (z +6.9) | -1.26 | -1.49 | -1.28 | -1.52 | 8.32 |
| 27+ | 1409 | 5.053 | +1.81% (z +2.4) | +1.74% (z +2.4) | +1.75% (z +3.3) | -1.13 | -1.57 | -1.34 | -1.52 | 9.01 | 

##### WR Team implied total, starters (top 24 a week by champion)

| Band | n | Champion MAE | ship gain | E4 gain | E6+s gain | Champion bias | ship bias | E4 bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|---|---|
| <=13 | 1 (small) | 10.673 | +10.17% | +7.91% | +8.03% | +10.67 | +9.59 | +9.83 | +9.82 | 1.70 |
| 13-16 | 39 (small) | 7.193 | -4.37% (z -1.4) | -4.26% (z -1.4) | -3.08% (z -1.5) | -2.25 | -2.00 | -1.77 | -2.19 | 14.63 |
| 16-19 | 177 | 5.921 | +1.59% (z +0.9) | +1.30% (z +0.8) | +1.39% (z +1.1) | +0.25 | -0.16 | +0.06 | -0.13 | 12.67 |
| 19-23 | 741 | 7.110 | -0.20% (z -0.3) | -0.07% (z -0.1) | +0.19% (z +0.3) | -1.55 | -1.94 | -1.74 | -1.91 | 15.01 |
| 23-27 | 936 | 7.137 | +0.76% (z +1.0) | +0.98% (z +1.4) | +0.67% (z +1.3) | -1.28 | -2.03 | -1.80 | -1.88 | 15.78 |
| 27+ | 386 | 7.553 | +0.91% (z +0.7) | +1.13% (z +1.0) | +0.80% (z +0.9) | -0.97 | -2.08 | -1.84 | -1.81 | 16.65 | 

##### WR Spread (team's side; + = favourite), all rows

| Band | n | Champion MAE | ship gain | E4 gain | E6+s gain | Champion bias | ship bias | E4 bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|---|---|
| dog 10+ | 842 | 4.053 | +2.88% (z +2.8) | +2.50% (z +2.4) | +2.99% (z +4.3) | -1.21 | -1.27 | -1.04 | -1.36 | 6.27 |
| dog 7-10 | 1020 | 4.439 | +2.37% (z +2.9) | +2.44% (z +3.0) | +2.32% (z +4.0) | -1.40 | -1.47 | -1.26 | -1.55 | 6.91 |
| dog 3-7 | 3121 | 4.646 | +2.69% (z +5.5) | +2.58% (z +5.4) | +2.43% (z +7.2) | -1.59 | -1.64 | -1.43 | -1.72 | 7.59 |
| +-3 | 2972 | 4.622 | +2.44% (z +4.7) | +2.31% (z +4.5) | +2.22% (z +6.1) | -1.37 | -1.47 | -1.25 | -1.54 | 7.79 |
| fav 3-7 | 3118 | 4.681 | +2.69% (z +5.0) | +2.64% (z +5.0) | +2.52% (z +6.6) | -1.16 | -1.42 | -1.21 | -1.43 | 8.07 |
| fav 7-10 | 1009 | 4.715 | +2.05% (z +2.2) | +1.88% (z +2.0) | +2.11% (z +3.2) | -1.17 | -1.50 | -1.28 | -1.49 | 8.37 |
| fav 10+ | 836 | 4.772 | +0.33% (z +0.3) | +0.30% (z +0.3) | +0.73% (z +1.0) | -1.09 | -1.49 | -1.27 | -1.46 | 8.49 | 

##### WR Spread (team's side; + = favourite), starters (top 24 a week by champion)

| Band | n | Champion MAE | ship gain | E4 gain | E6+s gain | Champion bias | ship bias | E4 bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|---|---|
| dog 10+ | 55 (small) | 6.663 | +0.01% (z +0.0) | +0.10% (z +0.0) | -0.08% (z -0.0) | -1.61 | -1.84 | -1.62 | -1.87 | 14.17 |
| dog 7-10 | 99 (small) | 6.813 | +1.13% (z +0.5) | +0.36% (z +0.2) | +1.23% (z +0.8) | +0.34 | -0.00 | +0.22 | +0.01 | 12.71 |
| dog 3-7 | 436 | 7.237 | +0.49% (z +0.6) | +0.69% (z +0.8) | +0.58% (z +0.9) | -2.02 | -2.30 | -2.09 | -2.31 | 15.65 |
| +-3 | 553 | 6.864 | -0.47% (z -0.5) | -0.29% (z -0.3) | -0.12% (z -0.2) | -1.23 | -1.75 | -1.53 | -1.68 | 15.08 |
| fav 3-7 | 691 | 7.258 | +0.98% (z +1.1) | +1.20% (z +1.4) | +0.86% (z +1.4) | -1.13 | -1.90 | -1.68 | -1.74 | 15.67 |
| fav 7-10 | 237 | 7.070 | +0.16% (z +0.1) | +0.06% (z +0.0) | +0.38% (z +0.3) | -0.38 | -1.50 | -1.27 | -1.23 | 15.54 |
| fav 10+ | 209 | 7.275 | -0.67% (z -0.4) | -0.40% (z -0.2) | -0.35% (z -0.3) | -1.29 | -2.39 | -2.14 | -2.13 | 16.40 | 

##### WR Game total, all rows

| Band | n | Champion MAE | ship gain | E4 gain | E6+s gain | Champion bias | ship bias | E4 bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|---|---|
| <=37 | 556 | 3.689 | +3.60% | +2.81% | +3.55% | -0.50 | -0.70 | -0.51 | -0.74 | 5.61 |
| 37-41 | 2189 | 4.270 | +2.15% (z +2.7) | +2.03% (z +2.7) | +2.11% (z +3.9) | -1.29 | -1.43 | -1.22 | -1.49 | 7.01 |
| 41-45 | 4638 | 4.552 | +2.03% (z +4.8) | +1.96% (z +4.7) | +2.07% (z +7.1) | -1.42 | -1.48 | -1.28 | -1.56 | 7.61 |
| 45-49 | 3715 | 4.775 | +2.30% (z +5.0) | +2.31% (z +5.1) | +2.17% (z +6.7) | -1.39 | -1.64 | -1.41 | -1.66 | 8.13 |
| 49+ | 1820 | 5.091 | +2.65% (z +3.5) | +2.41% (z +3.3) | +2.36% (z +4.4) | -1.27 | -1.52 | -1.29 | -1.53 | 8.75 | 

##### WR Game total, starters (top 24 a week by champion)

| Band | n | Champion MAE | ship gain | E4 gain | E6+s gain | Champion bias | ship bias | E4 bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|---|---|
| <=37 | 40 (small) | 5.978 | -4.21% | -3.88% | -2.96% | -0.13 | -0.53 | -0.33 | -0.51 | 13.01 |
| 37-41 | 283 | 6.878 | -0.24% (z -0.2) | -0.40% (z -0.3) | +0.01% (z +0.0) | -0.82 | -1.40 | -1.18 | -1.31 | 14.24 |
| 41-45 | 753 | 6.722 | +0.20% (z +0.2) | +0.35% (z +0.4) | +0.40% (z +0.7) | -1.02 | -1.62 | -1.41 | -1.52 | 14.94 |
| 45-49 | 749 | 7.134 | +0.09% (z +0.1) | +0.44% (z +0.5) | +0.22% (z +0.4) | -1.46 | -2.16 | -1.94 | -2.03 | 15.80 |
| 49+ | 455 | 7.941 | +0.98% (z +0.9) | +1.00% (z +0.9) | +0.94% (z +1.2) | -1.45 | -2.16 | -1.93 | -2.02 | 16.49 |

### A2. RB bands

#### RB: shipped recipe vs champion by line bands

All graded rows 2021-26: 7717; overall ship gain +2.10% (z +6.8); extreme-line rows (implied <=16 or >27, or |spread| >= 7): 2610, ship gain +2.10% (z +4.1); starters on extreme rows 411, -0.06% (z -0.1)

##### RB Team implied total, all rows

| Band | n | Champion MAE | ship gain | E3+s gain | E6+s gain | Champion bias | ship bias | E3+s bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|---|---|
| <=13 | 34 (small) | 5.108 | +1.57% | -7.97% | -8.93% | -2.73 | -2.98 | -2.86 | -2.97 | 8.00 |
| 13-16 | 393 | 4.119 | +3.08% (z +2.1) | +2.48% (z +2.1) | +2.25% (z +1.8) | -1.19 | -1.22 | -1.12 | -1.16 | 7.13 |
| 16-19 | 1260 | 4.251 | +2.92% (z +3.9) | +1.85% (z +2.9) | +1.93% (z +3.0) | -1.38 | -1.29 | -1.28 | -1.33 | 7.62 |
| 19-23 | 2727 | 4.589 | +2.16% (z +4.0) | +2.04% (z +4.8) | +1.78% (z +4.1) | -1.41 | -1.48 | -1.41 | -1.50 | 8.46 |
| 23-27 | 2424 | 4.719 | +2.04% (z +3.7) | +1.18% (z +2.9) | +1.10% (z +2.6) | -1.43 | -1.65 | -1.55 | -1.69 | 8.89 |
| 27+ | 879 | 5.033 | +1.15% (z +1.3) | -0.06% (z -0.1) | -0.63% (z -0.7) | -1.34 | -1.88 | -1.60 | -1.82 | 9.76 | 

##### RB Team implied total, starters (top 12 a week by champion)

| Band | n | Champion MAE | ship gain | E3+s gain | E6+s gain | Champion bias | ship bias | E3+s bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|---|---|
| <=13 | 1 (small) | 15.967 | -7.01% | +0.15% | -1.82% | -15.97 | -17.09 | -15.94 | -16.26 | 32.00 |
| 13-16 | 22 (small) | 6.117 | -13.33% | -17.03% | -16.91% | -0.81 | -1.31 | -0.98 | -1.32 | 15.87 |
| 16-19 | 88 (small) | 6.447 | +0.78% (z +0.3) | -0.16% (z -0.1) | +0.17% (z +0.1) | -0.04 | -0.29 | -0.14 | -0.41 | 15.00 |
| 19-23 | 354 | 6.901 | +1.12% (z +1.1) | +1.24% (z +1.4) | +0.63% (z +0.6) | -0.89 | -1.11 | -1.16 | -1.46 | 16.41 |
| 23-27 | 466 | 7.419 | -0.12% (z -0.1) | +0.62% (z +0.9) | -0.29% (z -0.4) | -1.62 | -2.00 | -1.92 | -2.35 | 17.86 |
| 27+ | 221 | 7.893 | -0.29% (z -0.2) | -0.06% (z -0.0) | -1.16% (z -0.7) | -1.57 | -2.76 | -2.37 | -2.98 | 18.94 | 

##### RB Spread (team's side; + = favourite), all rows

| Band | n | Champion MAE | ship gain | E3+s gain | E6+s gain | Champion bias | ship bias | E3+s bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|---|---|
| dog 10+ | 470 | 4.283 | +1.94% (z +1.6) | +2.99% (z +2.9) | +3.13% (z +3.0) | -1.60 | -1.55 | -1.51 | -1.58 | 7.58 |
| dog 7-10 | 607 | 4.387 | +3.60% (z +3.3) | +1.85% (z +2.1) | +1.57% (z +1.8) | -1.37 | -1.30 | -1.24 | -1.30 | 7.58 |
| dog 3-7 | 1818 | 4.407 | +2.03% (z +3.2) | +1.87% (z +3.5) | +1.78% (z +3.3) | -1.29 | -1.27 | -1.24 | -1.32 | 8.11 |
| +-3 | 1813 | 4.601 | +2.25% (z +3.4) | +1.84% (z +3.8) | +1.59% (z +3.2) | -1.37 | -1.51 | -1.42 | -1.53 | 8.51 |
| fav 3-7 | 1844 | 4.765 | +1.77% (z +2.7) | +0.98% (z +2.0) | +0.79% (z +1.5) | -1.52 | -1.74 | -1.66 | -1.79 | 9.06 |
| fav 7-10 | 641 | 4.810 | +1.75% (z +1.7) | -0.02% (z -0.0) | -0.21% (z -0.2) | -1.36 | -1.65 | -1.45 | -1.61 | 9.10 |
| fav 10+ | 524 | 5.010 | +1.37% (z +1.1) | +0.46% (z +0.5) | +0.40% (z +0.3) | -1.32 | -1.98 | -1.65 | -1.85 | 9.57 | 

##### RB Spread (team's side; + = favourite), starters (top 12 a week by champion)

| Band | n | Champion MAE | ship gain | E3+s gain | E6+s gain | Champion bias | ship bias | E3+s bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|---|---|
| dog 10+ | 19 (small) | 5.264 | +2.92% | +1.29% | +6.21% | +1.02 | +0.88 | +0.96 | +0.66 | 14.16 |
| dog 7-10 | 52 (small) | 8.113 | -1.09% | -1.40% | -2.12% | -3.17 | -3.86 | -3.71 | -4.02 | 18.32 |
| dog 3-7 | 206 | 6.898 | +0.10% (z +0.1) | -0.10% (z -0.1) | -0.29% (z -0.2) | -0.52 | -0.54 | -0.56 | -0.84 | 16.06 |
| +-3 | 262 | 7.313 | +0.54% (z +0.5) | +1.17% (z +1.2) | +0.87% (z +0.7) | -1.20 | -1.51 | -1.49 | -1.91 | 17.08 |
| fav 3-7 | 346 | 7.231 | -0.05% (z -0.0) | +0.98% (z +1.1) | -0.46% (z -0.4) | -1.85 | -2.38 | -2.27 | -2.68 | 18.08 |
| fav 7-10 | 144 (small) | 7.557 | -1.87% (z -1.0) | -1.58% (z -1.3) | -2.62% (z -1.6) | -1.11 | -1.63 | -1.42 | -1.94 | 17.81 |
| fav 10+ | 123 (small) | 7.427 | +1.98% (z +0.8) | +0.84% (z +0.5) | +0.04% (z +0.0) | -0.72 | -2.09 | -1.68 | -2.24 | 17.81 | 

##### RB Game total, all rows

| Band | n | Champion MAE | ship gain | E3+s gain | E6+s gain | Champion bias | ship bias | E3+s bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|---|---|
| <=37 | 344 | 4.391 | +2.51% (z +1.1) | +1.70% (z +1.0) | +2.67% (z +1.5) | -1.47 | -1.61 | -1.51 | -1.57 | 8.11 |
| 37-41 | 1310 | 4.441 | +2.26% (z +2.6) | +1.36% (z +2.0) | +1.21% (z +1.7) | -1.32 | -1.43 | -1.35 | -1.43 | 7.91 |
| 41-45 | 2750 | 4.584 | +1.68% (z +3.1) | +1.20% (z +3.1) | +1.25% (z +3.1) | -1.44 | -1.52 | -1.45 | -1.55 | 8.46 |
| 45-49 | 2217 | 4.619 | +2.50% (z +4.6) | +1.83% (z +4.3) | +1.40% (z +3.0) | -1.41 | -1.60 | -1.48 | -1.61 | 8.75 |
| 49+ | 1096 | 4.882 | +1.39% (z +1.6) | +1.26% (z +1.9) | +1.00% (z +1.3) | -1.33 | -1.56 | -1.45 | -1.61 | 9.20 | 

##### RB Game total, starters (top 12 a week by champion)

| Band | n | Champion MAE | ship gain | E3+s gain | E6+s gain | Champion bias | ship bias | E3+s bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|---|---|
| <=37 | 33 (small) | 5.656 | +5.79% | +4.49% | +1.94% | -1.68 | -1.87 | -1.77 | -2.08 | 16.28 |
| 37-41 | 142 (small) | 7.123 | +4.25% (z +1.7) | +3.20% (z +1.7) | +3.04% (z +1.3) | +0.92 | +0.55 | +0.65 | +0.32 | 14.48 |
| 41-45 | 376 | 6.894 | -0.64% (z -0.6) | -0.56% (z -0.6) | -0.66% (z -0.6) | -0.98 | -1.29 | -1.28 | -1.64 | 16.90 |
| 45-49 | 380 | 7.470 | -0.44% (z -0.4) | +0.32% (z +0.4) | -1.24% (z -1.3) | -2.30 | -2.89 | -2.70 | -3.15 | 18.51 |
| 49+ | 221 | 7.845 | -0.62% (z -0.4) | +0.92% (z +0.8) | +0.29% (z +0.2) | -1.31 | -2.00 | -1.83 | -2.33 | 18.26 |

### A3. TE bands

#### TE: shipped recipe vs champion by line bands

All graded rows 2021-26: 7801; overall ship gain +1.85% (z +7.0); extreme-line rows (implied <=16 or >27, or |spread| >= 7): 2583, ship gain +1.66% (z +3.4); starters on extreme rows 420, -1.43% (z -1.4)

##### TE Team implied total, all rows

| Band | n | Champion MAE | ship gain | E6+s gain | Champion bias | ship bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|
| <=13 | 39 (small) | 2.714 | -1.30% | +0.55% | -1.37 | -1.12 | -1.12 | 4.09 |
| 13-16 | 390 | 2.638 | +2.11% (z +1.6) | +1.52% (z +1.3) | -0.89 | -0.87 | -0.78 | 3.78 |
| 16-19 | 1293 | 2.828 | +2.65% (z +3.6) | +1.48% (z +2.2) | -1.11 | -1.07 | -0.99 | 4.11 |
| 19-23 | 2845 | 2.952 | +1.73% (z +4.1) | +0.80% (z +2.3) | -0.94 | -1.07 | -1.00 | 4.33 |
| 23-27 | 2405 | 3.156 | +1.67% (z +3.9) | +1.03% (z +2.9) | -0.91 | -1.19 | -1.10 | 4.86 |
| 27+ | 829 | 3.267 | +1.42% (z +1.6) | +0.06% (z +0.1) | -0.74 | -1.26 | -1.14 | 5.47 | 

##### TE Team implied total, starters (top 12 a week by champion)

| Band | n | Champion MAE | ship gain | E6+s gain | Champion bias | ship bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|
| <=13 | 3 (small) | 3.395 | +29.30% | +18.64% | -2.73 | -0.98 | -1.47 | 12.63 |
| 13-16 | 17 (small) | 6.922 | -3.63% | -3.56% | -3.72 | -2.91 | -2.92 | 13.60 |
| 16-19 | 93 (small) | 6.771 | -0.63% (z -0.3) | -0.61% (z -0.3) | -2.70 | -2.15 | -2.19 | 12.16 |
| 19-23 | 344 | 5.002 | +1.91% (z +1.9) | +0.93% (z +1.1) | -0.68 | -0.58 | -0.59 | 10.21 |
| 23-27 | 476 | 5.674 | -0.40% (z -0.6) | -0.18% (z -0.3) | -1.23 | -1.50 | -1.55 | 11.42 |
| 27+ | 219 | 5.542 | -1.83% (z -1.2) | -2.05% (z -1.4) | -1.16 | -2.10 | -2.09 | 12.62 | 

##### TE Spread (team's side; + = favourite), all rows

| Band | n | Champion MAE | ship gain | E6+s gain | Champion bias | ship bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|
| dog 10+ | 496 | 2.588 | +2.52% (z +2.0) | +1.81% (z +1.7) | -0.85 | -0.85 | -0.76 | 3.77 |
| dog 7-10 | 619 | 2.772 | +2.67% (z +2.6) | +1.11% (z +1.2) | -0.80 | -0.85 | -0.78 | 4.10 |
| dog 3-7 | 1871 | 2.886 | +2.51% (z +4.7) | +1.69% (z +3.7) | -0.99 | -1.09 | -1.01 | 4.30 |
| +-3 | 1832 | 3.104 | +1.03% (z +2.0) | +0.37% (z +0.9) | -0.98 | -1.12 | -1.06 | 4.54 |
| fav 3-7 | 1876 | 3.165 | +1.83% (z +3.5) | +0.98% (z +2.2) | -0.98 | -1.25 | -1.15 | 4.83 |
| fav 7-10 | 620 | 3.128 | +1.16% (z +1.3) | +0.35% (z +0.4) | -0.94 | -1.26 | -1.15 | 5.06 |
| fav 10+ | 487 | 3.133 | +0.89% (z +0.8) | -0.15% (z -0.1) | -0.64 | -1.15 | -1.03 | 5.21 | 

##### TE Spread (team's side; + = favourite), starters (top 12 a week by champion)

| Band | n | Champion MAE | ship gain | E6+s gain | Champion bias | ship bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|
| dog 10+ | 27 (small) | 5.400 | +0.49% (z +0.1) | +2.24% (z +0.5) | -1.88 | -0.86 | -0.88 | 11.76 |
| dog 7-10 | 65 (small) | 5.863 | -0.06% (z -0.0) | -1.00% (z -0.4) | -1.53 | -1.45 | -1.43 | 11.96 |
| dog 3-7 | 187 | 5.265 | +1.08% (z +0.8) | +0.57% (z +0.5) | -1.11 | -0.96 | -0.99 | 10.83 |
| +-3 | 276 | 5.404 | +0.70% (z +0.7) | +0.14% (z +0.2) | -0.78 | -0.82 | -0.90 | 10.50 |
| fav 3-7 | 341 | 5.889 | -0.12% (z -0.1) | +0.00% (z +0.0) | -1.54 | -1.85 | -1.87 | 11.84 |
| fav 7-10 | 129 (small) | 5.361 | -1.78% (z -1.1) | -1.26% (z -0.8) | -1.29 | -1.69 | -1.70 | 11.68 |
| fav 10+ | 127 (small) | 5.432 | -2.08% (z -1.0) | -2.20% (z -1.1) | -1.01 | -1.99 | -1.96 | 12.18 | 

##### TE Game total, all rows

| Band | n | Champion MAE | ship gain | E6+s gain | Champion bias | ship bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|
| <=37 | 341 | 2.639 | -0.74% (z -0.4) | -0.73% (z -0.5) | -0.81 | -0.78 | -0.72 | 3.81 |
| 37-41 | 1306 | 2.931 | +1.07% (z +1.6) | +0.53% (z +0.9) | -1.12 | -1.19 | -1.12 | 4.35 |
| 41-45 | 2864 | 3.001 | +2.19% (z +5.0) | +1.22% (z +3.3) | -1.03 | -1.17 | -1.09 | 4.45 |
| 45-49 | 2208 | 3.024 | +2.43% (z +4.9) | +1.30% (z +3.1) | -0.74 | -0.99 | -0.90 | 4.58 |
| 49+ | 1082 | 3.224 | +1.26% (z +1.7) | +0.47% (z +0.7) | -0.90 | -1.24 | -1.16 | 5.23 | 

##### TE Game total, starters (top 12 a week by champion)

| Band | n | Champion MAE | ship gain | E6+s gain | Champion bias | ship bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|
| <=37 | 27 (small) | 5.734 | +4.43% (z +1.0) | +4.94% (z +1.4) | -0.91 | -0.41 | -0.56 | 9.75 |
| 37-41 | 139 (small) | 5.431 | -1.10% (z -0.6) | -1.19% (z -0.7) | -1.60 | -1.39 | -1.44 | 10.81 |
| 41-45 | 372 | 5.451 | +1.16% (z +1.2) | +0.90% (z +1.0) | -1.11 | -1.20 | -1.20 | 11.03 |
| 45-49 | 376 | 5.916 | +0.33% (z +0.4) | -0.07% (z -0.1) | -1.35 | -1.66 | -1.69 | 11.78 |
| 49+ | 238 | 5.171 | -1.67% (z -1.5) | -1.65% (z -1.4) | -0.94 | -1.48 | -1.50 | 11.82 |

### A4. WR residual calibration

#### WR: is there line signal left in the residual?

##### all rows, n 12918

Least-squares slope of (actual - number) on implied total (centred) and spread, points per point (z):

| Series | implied | spread | implied alone |
|---|---|---|---|
| champ | +0.035 (+1.3) | -0.033 (-2.0) | -0.010 (-0.7) |
| ship | +0.059 (+2.2) | -0.028 (-1.7) | +0.021 (+1.5) |
| E6+s | +0.050 (+1.9) | -0.029 (-1.8) | +0.010 (+0.7) |
| L2 | +0.056 (+2.1) | -0.027 (-1.7) | +0.019 (+1.3) |
| M1 | +0.050 (+1.8) | -0.022 (-1.4) | +0.020 (+1.4) |

Team implied total: share of results above the number, % (median residual)

| Band | n | champ | ship | E6+s | L2 | M1 |
|---|---|---|---|---|---|---|
| <=13 | 68 (small) | 45.6 (-0.27) | 44.1 (-0.35) | 50.0 (+0.06) | 48.5 (+0.00) | 41.2 (-0.45) |
| 13-16 | 656 | 48.2 (-0.01) | 48.0 (+0.00) | 47.7 (-0.05) | 48.2 (+0.00) | 46.2 (-0.21) |
| 16-19 | 2136 | 47.6 (-0.06) | 48.1 (+0.00) | 48.5 (+0.00) | 47.1 (-0.00) | 45.7 (-0.19) |
| 19-23 | 4657 | 49.7 (+0.00) | 49.5 (+0.00) | 50.5 (+0.08) | 48.3 (+0.00) | 48.1 (-0.06) |
| 23-27 | 3992 | 48.4 (+0.00) | 49.3 (+0.00) | 49.5 (+0.00) | 47.4 (-0.03) | 48.2 (-0.06) |
| 27+ | 1409 | 47.3 (-0.12) | 48.5 (+0.00) | 48.3 (-0.04) | 47.2 (-0.03) | 46.6 (-0.25) |

Spread (team's side; + = favourite): share of results above the number, % (median residual)

| Band | n | champ | ship | E6+s | L2 | M1 |
|---|---|---|---|---|---|---|
| dog 10+ | 842 | 46.4 (-0.17) | 46.2 (-0.09) | 46.9 (-0.11) | 46.9 (+0.00) | 44.2 (-0.34) |
| dog 7-10 | 1020 | 49.6 (+0.00) | 49.7 (+0.00) | 50.1 (+0.02) | 48.7 (+0.00) | 47.7 (-0.09) |
| dog 3-7 | 3121 | 49.1 (+0.00) | 49.7 (+0.00) | 50.1 (+0.02) | 48.2 (+0.00) | 48.1 (-0.06) |
| +-3 | 2972 | 49.8 (+0.00) | 49.0 (+0.00) | 49.8 (+0.00) | 48.3 (+0.00) | 47.5 (-0.12) |
| fav 3-7 | 3118 | 47.8 (-0.06) | 49.1 (+0.00) | 49.4 (+0.00) | 46.6 (-0.07) | 47.7 (-0.06) |
| fav 7-10 | 1009 | 48.7 (-0.01) | 49.2 (+0.00) | 50.0 (+0.00) | 47.9 (+0.00) | 47.8 (-0.05) |
| fav 10+ | 836 | 46.7 (-0.18) | 48.1 (-0.02) | 48.1 (-0.04) | 47.2 (+0.00) | 46.2 (-0.26) |

##### starters (top 24 by champion), n 2280

Least-squares slope of (actual - number) on implied total (centred) and spread, points per point (z):

| Series | implied | spread | implied alone |
|---|---|---|---|
| champ | +0.140 (+1.4) | -0.091 (-1.5) | +0.020 (+0.4) |
| ship | +0.181 (+1.8) | -0.061 (-1.0) | +0.101 (+1.9) |
| E6+s | +0.166 (+1.7) | -0.070 (-1.2) | +0.074 (+1.4) |
| L2 | +0.197 (+2.0) | -0.058 (-0.9) | +0.120 (+2.2) |
| M1 | +0.159 (+1.6) | -0.063 (-1.0) | +0.076 (+1.4) |

Team implied total: share of results above the number, % (median residual)

| Band | n | champ | ship | E6+s | L2 | M1 |
|---|---|---|---|---|---|---|
| <=13 | 1 (small) | 0.0 (-10.67) | 0.0 (-9.59) | 0.0 (-9.82) | 0.0 (-10.17) | 0.0 (-9.49) |
| 13-16 | 39 (small) | 53.8 (+2.11) | 56.4 (+2.62) | 56.4 (+2.68) | 53.8 (+2.28) | 56.4 (+2.57) |
| 16-19 | 177 | 41.8 (-1.80) | 45.8 (-1.11) | 44.6 (-1.40) | 40.7 (-1.15) | 45.2 (-0.99) |
| 19-23 | 741 | 50.9 (+0.20) | 51.7 (+0.59) | 51.7 (+0.46) | 50.6 (+0.18) | 52.1 (+0.43) |
| 23-27 | 936 | 52.2 (+0.41) | 54.8 (+1.17) | 54.3 (+1.11) | 54.4 (+0.94) | 53.6 (+0.70) |
| 27+ | 386 | 48.7 (-0.25) | 51.6 (+0.28) | 50.5 (+0.14) | 50.3 (+0.02) | 50.8 (+0.16) |

Spread (team's side; + = favourite): share of results above the number, % (median residual)

| Band | n | champ | ship | E6+s | L2 | M1 |
|---|---|---|---|---|---|---|
| dog 10+ | 55 (small) | 52.7 (+0.36) | 52.7 (+1.22) | 54.5 (+0.94) | 52.7 (+0.32) | 52.7 (+0.26) |
| dog 7-10 | 99 (small) | 39.4 (-2.39) | 41.4 (-1.97) | 39.4 (-2.03) | 37.4 (-2.45) | 40.4 (-1.92) |
| dog 3-7 | 436 | 52.5 (+0.76) | 54.1 (+1.10) | 54.4 (+1.13) | 52.8 (+0.58) | 54.8 (+1.10) |
| +-3 | 553 | 51.7 (+0.31) | 53.7 (+0.82) | 52.8 (+0.72) | 52.8 (+0.56) | 52.3 (+0.71) |
| fav 3-7 | 691 | 50.4 (+0.06) | 52.8 (+0.77) | 52.4 (+0.59) | 52.0 (+0.49) | 52.1 (+0.50) |
| fav 7-10 | 237 | 46.0 (-0.71) | 48.9 (-0.21) | 48.9 (-0.33) | 47.3 (-0.15) | 48.5 (-0.32) |
| fav 10+ | 209 | 52.2 (+0.53) | 54.5 (+1.44) | 53.1 (+1.63) | 53.6 (+1.69) | 54.5 (+1.01) |

### A5. RB residual calibration

#### RB: is there line signal left in the residual?

##### all rows, n 7717

Least-squares slope of (actual - number) on implied total (centred) and spread, points per point (z):

| Series | implied | spread | implied alone |
|---|---|---|---|
| champ | +0.012 (+0.4) | -0.008 (-0.4) | +0.001 (+0.1) |
| ship | +0.034 (+1.1) | +0.008 (+0.4) | +0.045 (+2.4) |
| E6+s | +0.041 (+1.3) | +0.001 (+0.0) | +0.042 (+2.2) |
| L2 | +0.079 (+2.4) | -0.008 (-0.4) | +0.068 (+3.5) |
| M1 | +0.040 (+1.2) | +0.014 (+0.7) | +0.059 (+3.0) |

Team implied total: share of results above the number, % (median residual)

| Band | n | champ | ship | E6+s | L2 | M1 |
|---|---|---|---|---|---|---|
| <=13 | 34 (small) | 47.1 (-0.30) | 50.0 (+0.03) | 50.0 (+0.06) | 50.0 (+0.19) | 50.0 (+0.20) |
| 13-16 | 393 | 46.8 (-0.13) | 48.9 (+0.00) | 47.8 (-0.11) | 46.1 (-0.07) | 44.8 (-0.37) |
| 16-19 | 1260 | 50.1 (+0.02) | 48.3 (-0.00) | 49.5 (+0.00) | 47.0 (+0.00) | 45.6 (-0.18) |
| 19-23 | 2727 | 49.3 (+0.00) | 49.7 (+0.00) | 49.5 (+0.00) | 48.0 (+0.00) | 47.5 (-0.10) |
| 23-27 | 2424 | 47.3 (+0.00) | 49.5 (+0.00) | 48.6 (+0.00) | 47.8 (+0.00) | 46.8 (-0.06) |
| 27+ | 879 | 47.7 (+0.00) | 50.5 (+0.04) | 49.3 (+0.00) | 48.5 (+0.00) | 48.9 (+0.00) |

Spread (team's side; + = favourite): share of results above the number, % (median residual)

| Band | n | champ | ship | E6+s | L2 | M1 |
|---|---|---|---|---|---|---|
| dog 10+ | 470 | 50.4 (+0.06) | 49.8 (+0.00) | 50.2 (+0.03) | 48.5 (+0.00) | 47.2 (-0.15) |
| dog 7-10 | 607 | 49.1 (+0.00) | 47.9 (-0.00) | 47.9 (+0.00) | 46.0 (-0.07) | 45.3 (-0.32) |
| dog 3-7 | 1818 | 48.1 (+0.00) | 47.6 (-0.03) | 48.6 (+0.00) | 47.3 (+0.00) | 45.2 (-0.21) |
| +-3 | 1813 | 48.6 (+0.00) | 49.5 (+0.00) | 48.9 (+0.00) | 47.3 (+0.00) | 46.7 (-0.12) |
| fav 3-7 | 1844 | 49.0 (+0.00) | 50.6 (+0.04) | 49.8 (+0.00) | 48.4 (+0.00) | 48.4 (-0.01) |
| fav 7-10 | 641 | 46.8 (+0.00) | 50.5 (+0.04) | 49.1 (+0.00) | 48.5 (+0.00) | 47.9 (-0.03) |
| fav 10+ | 524 | 46.9 (+0.00) | 51.7 (+0.12) | 49.8 (+0.00) | 48.7 (+0.00) | 50.4 (+0.05) |

##### starters (top 12 by champion), n 1152

Least-squares slope of (actual - number) on implied total (centred) and spread, points per point (z):

| Series | implied | spread | implied alone |
|---|---|---|---|
| champ | +0.286 (+2.3) | -0.142 (-1.8) | +0.102 (+1.3) |
| ship | +0.365 (+2.9) | -0.132 (-1.7) | +0.194 (+2.4) |
| E6+s | +0.373 (+3.0) | -0.136 (-1.7) | +0.196 (+2.4) |
| L2 | +0.463 (+3.7) | -0.144 (-1.8) | +0.276 (+3.4) |
| M1 | +0.388 (+3.0) | -0.130 (-1.6) | +0.220 (+2.7) |

Team implied total: share of results above the number, % (median residual)

| Band | n | champ | ship | E6+s | L2 | M1 |
|---|---|---|---|---|---|---|
| <=13 | 1 (small) | 100.0 (+15.97) | 100.0 (+17.09) | 100.0 (+16.26) | 100.0 (+14.39) | 100.0 (+17.79) |
| 13-16 | 22 (small) | 50.0 (-0.08) | 59.1 (+1.05) | 54.5 (+0.52) | 50.0 (+0.17) | 54.5 (+0.73) |
| 16-19 | 88 (small) | 46.6 (-0.60) | 47.7 (-0.68) | 47.7 (-0.33) | 48.9 (-0.22) | 50.0 (+0.11) |
| 19-23 | 354 | 48.6 (-0.29) | 49.4 (-0.23) | 51.4 (+0.23) | 47.7 (-0.26) | 51.4 (+0.18) |
| 23-27 | 466 | 50.9 (+0.30) | 52.8 (+0.48) | 55.4 (+0.85) | 54.1 (+1.11) | 54.5 (+1.11) |
| 27+ | 221 | 52.5 (+0.84) | 56.6 (+1.98) | 57.9 (+1.89) | 59.3 (+2.39) | 58.8 (+2.53) |

Spread (team's side; + = favourite): share of results above the number, % (median residual)

| Band | n | champ | ship | E6+s | L2 | M1 |
|---|---|---|---|---|---|---|
| dog 10+ | 19 (small) | 36.8 (-1.62) | 36.8 (-1.33) | 36.8 (-0.48) | 36.8 (-1.18) | 42.1 (-0.53) |
| dog 7-10 | 52 (small) | 57.7 (+1.79) | 59.6 (+1.58) | 61.5 (+1.85) | 55.8 (+1.33) | 61.5 (+2.89) |
| dog 3-7 | 206 | 48.1 (-0.24) | 48.1 (-0.42) | 50.5 (+0.15) | 48.1 (-0.38) | 49.5 (-0.06) |
| +-3 | 262 | 46.9 (-0.59) | 48.1 (-0.39) | 50.8 (+0.09) | 49.6 (-0.04) | 51.1 (+0.32) |
| fav 3-7 | 346 | 54.0 (+0.97) | 56.4 (+1.13) | 56.9 (+1.51) | 54.9 (+1.85) | 56.4 (+1.94) |
| fav 7-10 | 144 (small) | 50.0 (+0.05) | 53.5 (+1.04) | 57.6 (+1.22) | 56.2 (+0.83) | 56.9 (+1.35) |
| fav 10+ | 123 (small) | 48.8 (-0.63) | 54.5 (+0.76) | 54.5 (+1.31) | 57.7 (+1.53) | 56.9 (+2.37) |

### A6. TE residual calibration

#### TE: is there line signal left in the residual?

##### all rows, n 7801

Least-squares slope of (actual - number) on implied total (centred) and spread, points per point (z):

| Series | implied | spread | implied alone |
|---|---|---|---|
| champ | -0.038 (-1.6) | +0.012 (+0.9) | -0.021 (-1.5) |
| ship | +0.012 (+0.5) | +0.008 (+0.6) | +0.023 (+1.7) |
| E6+s | +0.009 (+0.4) | +0.008 (+0.6) | +0.020 (+1.4) |
| L2 | +0.037 (+1.5) | +0.004 (+0.3) | +0.043 (+3.1) |
| M1 | +0.033 (+1.4) | +0.005 (+0.3) | +0.039 (+2.9) |

Team implied total: share of results above the number, % (median residual)

| Band | n | champ | ship | E6+s | L2 | M1 |
|---|---|---|---|---|---|---|
| <=13 | 39 (small) | 51.3 (+0.08) | 48.7 (-0.02) | 48.7 (-0.01) | 41.0 (-0.13) | 46.2 (-0.00) |
| 13-16 | 390 | 42.3 (-0.03) | 43.6 (+0.00) | 42.6 (-0.00) | 40.5 (+0.00) | 41.5 (-0.07) |
| 16-19 | 1293 | 44.3 (+0.00) | 43.7 (+0.00) | 42.6 (+0.00) | 41.5 (+0.00) | 40.4 (-0.08) |
| 19-23 | 2845 | 43.3 (+0.00) | 44.3 (+0.00) | 43.6 (+0.00) | 42.7 (+0.00) | 42.9 (-0.04) |
| 23-27 | 2405 | 42.5 (+0.00) | 44.4 (+0.00) | 43.5 (-0.01) | 43.5 (+0.00) | 42.9 (-0.06) |
| 27+ | 829 | 40.3 (-0.04) | 43.8 (+0.00) | 42.9 (-0.00) | 44.0 (+0.00) | 42.9 (-0.04) |

Spread (team's side; + = favourite): share of results above the number, % (median residual)

| Band | n | champ | ship | E6+s | L2 | M1 |
|---|---|---|---|---|---|---|
| dog 10+ | 496 | 41.9 (-0.03) | 42.5 (-0.01) | 41.5 (-0.02) | 39.5 (-0.07) | 40.1 (-0.10) |
| dog 7-10 | 619 | 42.0 (-0.01) | 41.8 (+0.00) | 40.7 (-0.03) | 39.4 (-0.01) | 39.1 (-0.08) |
| dog 3-7 | 1871 | 44.6 (+0.00) | 45.1 (+0.00) | 44.0 (+0.00) | 43.2 (+0.00) | 43.0 (-0.05) |
| +-3 | 1832 | 43.3 (+0.00) | 44.5 (+0.00) | 44.2 (+0.00) | 43.5 (+0.00) | 43.0 (-0.05) |
| fav 3-7 | 1876 | 42.2 (+0.00) | 43.8 (+0.00) | 43.0 (+0.00) | 42.9 (-0.01) | 42.6 (-0.05) |
| fav 7-10 | 620 | 42.6 (+0.00) | 45.6 (+0.00) | 44.7 (-0.01) | 44.2 (+0.00) | 44.2 (-0.05) |
| fav 10+ | 487 | 39.6 (-0.01) | 43.5 (+0.00) | 42.1 (+0.00) | 43.5 (+0.00) | 42.3 (-0.04) |

##### starters (top 12 by champion), n 1152

Least-squares slope of (actual - number) on implied total (centred) and spread, points per point (z):

| Series | implied | spread | implied alone |
|---|---|---|---|
| champ | -0.019 (-0.2) | -0.015 (-0.3) | -0.038 (-0.6) |
| ship | +0.117 (+1.2) | -0.018 (-0.3) | +0.093 (+1.5) |
| E6+s | +0.113 (+1.2) | -0.019 (-0.4) | +0.088 (+1.5) |
| L2 | +0.190 (+2.0) | -0.017 (-0.3) | +0.167 (+2.7) |
| M1 | +0.172 (+1.8) | -0.027 (-0.5) | +0.137 (+2.3) |

Team implied total: share of results above the number, % (median residual)

| Band | n | champ | ship | E6+s | L2 | M1 |
|---|---|---|---|---|---|---|
| <=13 | 3 (small) | 66.7 (+4.39) | 66.7 (+2.10) | 66.7 (+2.89) | 66.7 (+0.84) | 66.7 (+3.14) |
| 13-16 | 17 (small) | 64.7 (+1.18) | 52.9 (+0.71) | 52.9 (+0.84) | 47.1 (-0.25) | 52.9 (+0.39) |
| 16-19 | 93 (small) | 57.0 (+1.02) | 50.5 (+0.09) | 52.7 (+0.30) | 50.5 (+0.08) | 50.5 (+0.17) |
| 19-23 | 344 | 51.7 (+0.11) | 49.4 (-0.09) | 49.7 (-0.03) | 47.7 (-0.21) | 47.7 (-0.47) |
| 23-27 | 476 | 50.6 (+0.14) | 51.7 (+0.49) | 52.5 (+0.45) | 52.3 (+0.65) | 53.4 (+0.35) |
| 27+ | 219 | 53.9 (+0.44) | 60.3 (+1.40) | 59.4 (+1.39) | 62.6 (+2.13) | 61.2 (+1.79) |

Spread (team's side; + = favourite): share of results above the number, % (median residual)

| Band | n | champ | ship | E6+s | L2 | M1 |
|---|---|---|---|---|---|---|
| dog 10+ | 27 (small) | 51.9 (+0.66) | 44.4 (-1.01) | 48.1 (-0.96) | 40.7 (-2.13) | 40.7 (-1.10) |
| dog 7-10 | 65 (small) | 56.9 (+0.82) | 52.3 (+0.71) | 52.3 (+0.85) | 50.8 (+0.03) | 50.8 (+0.91) |
| dog 3-7 | 187 | 54.5 (+0.69) | 51.9 (+0.38) | 51.9 (+0.25) | 50.3 (+0.00) | 51.3 (+0.27) |
| +-3 | 276 | 50.0 (-0.01) | 49.6 (-0.04) | 50.4 (+0.07) | 48.9 (-0.10) | 49.3 (-0.12) |
| fav 3-7 | 341 | 51.0 (+0.11) | 51.9 (+0.45) | 53.1 (+0.46) | 53.4 (+0.68) | 54.0 (+0.35) |
| fav 7-10 | 129 (small) | 55.0 (+0.55) | 57.4 (+1.32) | 57.4 (+1.15) | 57.4 (+1.37) | 56.6 (+1.00) |
| fav 10+ | 127 (small) | 52.8 (+0.42) | 59.1 (+1.25) | 57.5 (+1.39) | 61.4 (+2.13) | 60.6 (+1.60) |

### A7. WR partial dependence

#### WR: partial dependence on the team implied total (scenario 'opp')

Block refits against the stored walk-forward series (graded rows):

| Member | stored series | MAE block refit | MAE stored | mean abs diff |
|---|---|---|---|---|
| L2 | L2 | 4.5344 | 4.5172 | 0.3610 |
| M1 | M1 | 4.5340 | 4.5340 | 0.0000 |
| champ | champ | 4.6230 | 4.6072 | 0.2325 |
| E4 | E4 | 4.5125 | 4.5023 | 0.1805 |

##### all rows, n 12918

| Model | implied 10 | implied 14 | implied 18 | implied 22 | implied 26 | implied 30 | slope / point (10 to 30) | slope 14 to 22 | slope 22 to 30 |
|---|---|---|---|---|---|---|---|---|---|
| L2 | 6.06 | 6.20 | 6.32 | 6.44 | 6.53 | 6.60 | +0.027 | +0.030 | +0.020 |
| M1 | 5.93 | 6.10 | 6.25 | 6.50 | 6.67 | 6.78 | +0.042 | +0.050 | +0.035 |
| E4 | 6.00 | 6.15 | 6.29 | 6.47 | 6.60 | 6.69 | +0.035 | +0.040 | +0.028 |
| champ | 4.88 | 5.42 | 5.91 | 6.36 | 6.79 | 7.20 | +0.116 | +0.118 | +0.105 |
| E6 | 5.63 | 5.91 | 6.16 | 6.43 | 6.66 | 6.86 | +0.062 | +0.066 | +0.054 |

Slope as a share of the row's base number (mean of (p30 - p10) / 20 / p22), %/point: L2 0.69, M1 0.60, E4 0.63, champ 0.83, E6 0.69

Empirical: least squares actual = a + b x number + c x implied (clustered by team-game); c is the line signal the number leaves; b x (number's own slope) + c is what the data says the slope should be:

| Number | b | c (z) |
|---|---|---|
| champ | 0.990 | -0.008 (-0.5) |
| ship | 1.031 | +0.015 (+1.0) |
| E6+s | 1.038 | +0.002 (+0.2) |
| L2 | 1.009 | +0.017 (+1.2) |
| M1 | 1.020 | +0.016 (+1.1) |

##### starters (top 24 a week by champion), n 2280

| Model | implied 10 | implied 14 | implied 18 | implied 22 | implied 26 | implied 30 | slope / point (10 to 30) | slope 14 to 22 | slope 22 to 30 |
|---|---|---|---|---|---|---|---|---|---|
| L2 | 13.21 | 13.39 | 13.57 | 13.72 | 13.85 | 13.96 | +0.037 | +0.040 | +0.030 |
| M1 | 12.35 | 12.71 | 13.03 | 13.67 | 14.00 | 14.11 | +0.088 | +0.120 | +0.056 |
| E4 | 12.78 | 13.05 | 13.30 | 13.69 | 13.92 | 14.04 | +0.063 | +0.080 | +0.043 |
| champ | 10.23 | 11.45 | 12.61 | 13.72 | 14.80 | 15.87 | +0.282 | +0.283 | +0.269 |
| E6 | 11.93 | 12.52 | 13.07 | 13.70 | 14.22 | 14.65 | +0.136 | +0.148 | +0.118 |

Slope as a share of the row's base number (mean of (p30 - p10) / 20 / p22), %/point: L2 0.28, M1 0.66, E4 0.47, champ 2.06, E6 1.00

Empirical: least squares actual = a + b x number + c x implied (clustered by team-game); c is the line signal the number leaves; b x (number's own slope) + c is what the data says the slope should be:

| Number | b | c (z) |
|---|---|---|
| champ | 0.859 | +0.055 (+1.0) |
| ship | 0.940 | +0.111 (+2.0) |
| E6+s | 0.995 | +0.075 (+1.3) |
| L2 | 0.810 | +0.149 (+2.7) |
| M1 | 0.961 | +0.083 (+1.5) |

### A8. TE partial dependence

#### TE: partial dependence on the team implied total (scenario 'opp')

Block refits against the stored walk-forward series (graded rows):

| Member | stored series | MAE block refit | MAE stored | mean abs diff |
|---|---|---|---|---|
| L2 | L2 | 3.0297 | 3.0213 | 0.2567 |
| M1 | M1 | 3.0125 | 3.0125 | 0.0000 |
| champ | champ | 3.0151 | 3.0111 | 0.1518 |
| E4 | E4 | 3.0096 | nan | nan |

##### all rows, n 7801

| Model | implied 10 | implied 14 | implied 18 | implied 22 | implied 26 | implied 30 | slope / point (10 to 30) | slope 14 to 22 | slope 22 to 30 |
|---|---|---|---|---|---|---|---|---|---|
| L2 | 3.33 | 3.44 | 3.55 | 3.65 | 3.75 | 3.82 | +0.025 | +0.026 | +0.021 |
| M1 | 3.33 | 3.40 | 3.50 | 3.62 | 3.74 | 3.83 | +0.025 | +0.027 | +0.026 |
| E4 | 3.33 | 3.42 | 3.53 | 3.64 | 3.74 | 3.83 | +0.025 | +0.027 | +0.024 |
| champ | 3.16 | 3.27 | 3.42 | 3.61 | 3.80 | 4.01 | +0.043 | +0.042 | +0.051 |
| E6 | 3.27 | 3.37 | 3.49 | 3.63 | 3.76 | 3.89 | +0.031 | +0.032 | +0.033 |

Slope as a share of the row's base number (mean of (p30 - p10) / 20 / p22), %/point: L2 1.36, M1 0.53, E4 0.96, champ 0.46, E6 0.80

Empirical: least squares actual = a + b x number + c x implied (clustered by team-game); c is the line signal the number leaves; b x (number's own slope) + c is what the data says the slope should be:

| Number | b | c (z) |
|---|---|---|
| champ | 1.038 | -0.027 (-2.0) |
| ship | 1.048 | +0.018 (+1.3) |
| E6+s | 1.055 | +0.014 (+1.0) |
| L2 | 1.022 | +0.041 (+3.0) |
| M1 | 1.027 | +0.037 (+2.7) |

##### starters (top 12 a week by champion), n 1152

| Model | implied 10 | implied 14 | implied 18 | implied 22 | implied 26 | implied 30 | slope / point (10 to 30) | slope 14 to 22 | slope 22 to 30 |
|---|---|---|---|---|---|---|---|---|---|
| L2 | 9.48 | 9.64 | 9.79 | 9.93 | 10.06 | 10.17 | +0.034 | +0.036 | +0.030 |
| M1 | 8.92 | 9.20 | 9.51 | 9.88 | 10.16 | 10.28 | +0.068 | +0.085 | +0.050 |
| E4 | 9.20 | 9.42 | 9.65 | 9.91 | 10.11 | 10.22 | +0.051 | +0.061 | +0.040 |
| champ | 8.43 | 8.88 | 9.38 | 9.91 | 10.45 | 11.00 | +0.129 | +0.128 | +0.136 |
| E6 | 8.94 | 9.24 | 9.56 | 9.91 | 10.22 | 10.48 | +0.077 | +0.083 | +0.072 |

Slope as a share of the row's base number (mean of (p30 - p10) / 20 / p22), %/point: L2 0.36, M1 0.72, E4 0.54, champ 1.31, E6 0.80

Empirical: least squares actual = a + b x number + c x implied (clustered by team-game); c is the line signal the number leaves; b x (number's own slope) + c is what the data says the slope should be:

| Number | b | c (z) |
|---|---|---|
| champ | 0.852 | -0.011 (-0.2) |
| ship | 0.951 | +0.095 (+1.6) |
| E6+s | 0.929 | +0.092 (+1.5) |
| L2 | 0.725 | +0.161 (+2.6) |
| M1 | 0.909 | +0.138 (+2.3) |

### A9. WR raw association

#### WR: raw association with the implied total (points of number per point of implied)

| Rows | Series | raw slope | given om_xpts_cq | given om_xpts_cq and team scoring (season) | actual: same |
|---|---|---|---|---|---|
| all | champ | +0.229 | +0.080 | +0.093 | +0.093 |
| all | ship | +0.198 | +0.053 | +0.064 | +0.093 |
| all | L2 | +0.200 | +0.054 | +0.066 | +0.093 |
| all | M1 | +0.199 | +0.055 | +0.064 | +0.093 |
| starters | champ | +0.251 | +0.188 | +0.205 | +0.259 |
| starters | ship | +0.170 | +0.108 | +0.109 | +0.259 |
| starters | L2 | +0.151 | +0.078 | +0.083 | +0.259 |
| starters | M1 | +0.196 | +0.145 | +0.142 | +0.259 |

Correlation of t_g_implied with selected columns (all graded rows):

- om_xpts_cq: +0.14
- om_xtgt_cq: +0.08
- t_pace_pts_both_g_s: +0.36
- t_pace_pts_both_g_l4: +0.34
- t_vol_plays_g_s: +0.15
- t_qbr_s: +0.56
- t_qbr_l4: +0.53
- o_qbr_s: +0.11
- om_xpts_imp_cq: +0.33
- snap_x_imp: +0.43

### A10. WR QB situations

#### WR: shipped recipe vs champion by QB situation

##### WR QB situation, all rows

| Band | n | Champion MAE | ship gain | E6+s gain | Champion bias | ship bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|
| QB-change event | 1104 | 3.639 | +2.28% (z +2.1) | +2.48% (z +3.4) | -1.14 | -1.11 | -1.22 | 5.36 |
| new starter (om_newqb) | 134 (small) | 4.149 | +3.67% (z +1.4) | +3.17% (z +2.0) | -1.01 | -0.99 | -1.09 | 6.62 |
| upgrade (delta >= +0.08) | 450 | 3.379 | +2.55% (z +1.3) | +2.78% (z +2.1) | -1.04 | -1.22 | -1.25 | 4.82 |
| downgrade (delta <= -0.08) | 586 | 3.777 | +1.18% (z +0.8) | +1.69% (z +1.7) | -1.30 | -1.07 | -1.25 | 5.68 |
| starter differs from recent QBs (delta != 0) | 8854 | 4.471 | +2.40% (z +7.6) | +2.33% (z +10.6) | -1.32 | -1.44 | -1.50 | 7.43 |
| same QB (delta == 0) | 4064 | 4.904 | +2.38% (z +5.7) | +2.17% (z +7.3) | -1.36 | -1.59 | -1.62 | 8.39 |
| q_swap (report rules out last passer) | 318 | 4.148 | +3.04% (z +1.7) | +3.08% (z +2.3) | -1.23 | -1.30 | -1.38 | 6.57 | 

##### WR QB situation, starters (top 24 a week by champion)

| Band | n | Champion MAE | ship gain | E6+s gain | Champion bias | ship bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|
| QB-change event | 83 (small) | 5.281 | +1.13% (z +0.3) | +1.32% (z +0.5) | +0.91 | +0.56 | +0.57 | 12.45 |
| new starter (om_newqb) | 19 (small) | 5.057 | +1.40% | +1.11% | -0.32 | -0.46 | -0.51 | 14.21 |
| upgrade (delta >= +0.08) | 25 (small) | 5.742 | +13.99% (z +2.3) | +9.67% (z +2.3) | +1.42 | +0.18 | +0.49 | 11.63 |
| downgrade (delta <= -0.08) | 47 (small) | 5.003 | -4.63% (z -0.9) | -2.40% (z -0.7) | +0.20 | +0.33 | +0.17 | 13.14 |
| starter differs from recent QBs (delta != 0) | 1422 | 6.995 | +0.06% (z +0.1) | +0.23% (z +0.5) | -1.23 | -1.89 | -1.78 | 15.39 |
| same QB (delta == 0) | 858 | 7.293 | +0.50% (z +0.7) | +0.58% (z +1.1) | -1.18 | -1.80 | -1.69 | 15.45 |
| q_swap (report rules out last passer) | 34 (small) | 4.953 | +0.80% (z +0.1) | +2.23% (z +0.3) | +0.07 | -0.10 | -0.14 | 13.57 | 

##### WR Expected starter's quality (qb_good terciles), all rows

| Band | n | Champion MAE | ship gain | E6+s gain | Champion bias | ship bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|
| low (< -0.026) | 4026 | 4.241 | +1.96% (z +4.1) | +2.13% (z +6.4) | -1.25 | -1.35 | -1.42 | 6.88 |
| mid | 4373 | 4.662 | +2.66% (z +6.2) | +2.44% (z +8.1) | -1.34 | -1.47 | -1.53 | 7.76 |
| high (>= +0.033) | 4519 | 4.880 | +2.45% (z +6.0) | +2.22% (z +7.7) | -1.39 | -1.63 | -1.65 | 8.46 | 

##### WR Expected starter's quality (qb_good terciles), starters (top 24 a week by champion)

| Band | n | Champion MAE | ship gain | E6+s gain | Champion bias | ship bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|
| low (< -0.026) | 440 | 6.384 | -2.59% (z -2.4) | -1.50% (z -2.0) | -1.15 | -1.70 | -1.62 | 14.47 |
| mid | 778 | 7.103 | +1.61% (z +2.1) | +1.40% (z +2.7) | -1.03 | -1.59 | -1.50 | 14.73 |
| high (>= +0.033) | 1062 | 7.409 | +0.42% (z +0.6) | +0.44% (z +0.9) | -1.36 | -2.12 | -1.97 | 16.30 |

### A11. TE QB situations

#### TE: shipped recipe vs champion by QB situation

##### TE QB situation, all rows

| Band | n | Champion MAE | ship gain | E6+s gain | Champion bias | ship bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|
| QB-change event | 595 | 2.307 | +0.96% (z +0.7) | +0.03% (z +0.0) | -0.81 | -0.81 | -0.72 | 3.21 |
| new starter (om_newqb) | 100 (small) | 2.693 | -4.12% (z -1.4) | -3.89% (z -1.5) | -0.63 | -0.61 | -0.51 | 3.71 |
| upgrade (delta >= +0.08) | 208 | 2.103 | +5.91% (z +3.2) | +4.20% (z +2.9) | -0.58 | -0.89 | -0.77 | 2.83 |
| downgrade (delta <= -0.08) | 336 | 2.357 | -0.28% (z -0.1) | -1.03% (z -0.6) | -0.95 | -0.71 | -0.67 | 3.33 |
| starter differs from recent QBs (delta != 0) | 5234 | 2.982 | +1.76% (z +5.4) | +0.80% (z +2.9) | -0.97 | -1.12 | -1.04 | 4.47 |
| same QB (delta == 0) | 2567 | 3.071 | +2.02% (z +4.4) | +1.22% (z +3.1) | -0.87 | -1.10 | -1.02 | 4.71 |
| q_swap (report rules out last passer) | 197 | 2.587 | -0.24% (z -0.1) | -0.32% (z -0.1) | -0.96 | -0.87 | -0.83 | 3.75 | 

##### TE QB situation, starters (top 12 a week by champion)

| Band | n | Champion MAE | ship gain | E6+s gain | Champion bias | ship bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|
| QB-change event | 31 (small) | 6.197 | +0.49% (z +0.1) | +1.00% (z +0.3) | -2.37 | -2.31 | -2.23 | 12.15 |
| new starter (om_newqb) | 9 (small) | 5.969 | -2.97% | -4.14% | +0.51 | +1.19 | +1.30 | 9.33 |
| upgrade (delta >= +0.08) | 12 (small) | 7.239 | +0.63% | +2.22% | -6.36 | -6.59 | -6.56 | 16.38 |
| downgrade (delta <= -0.08) | 15 (small) | 5.401 | -3.45% | -3.94% | +0.99 | +1.31 | +1.47 | 8.67 |
| starter differs from recent QBs (delta != 0) | 711 | 5.636 | +0.43% (z +0.6) | +0.16% (z +0.3) | -1.29 | -1.47 | -1.50 | 11.44 |
| same QB (delta == 0) | 441 | 5.409 | -0.27% (z -0.3) | -0.54% (z -0.6) | -1.08 | -1.31 | -1.34 | 11.28 |
| q_swap (report rules out last passer) | 13 (small) | 3.894 | -6.22% | -2.93% | +1.17 | +1.25 | +1.41 | 8.67 | 

##### TE Expected starter's quality (qb_good terciles), all rows

| Band | n | Champion MAE | ship gain | E6+s gain | Champion bias | ship bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|
| low (< -0.026) | 2457 | 2.916 | +1.41% (z +2.8) | +0.72% (z +1.7) | -1.11 | -1.17 | -1.07 | 4.28 |
| mid | 2671 | 3.056 | +2.10% (z +4.8) | +1.24% (z +3.4) | -0.94 | -1.12 | -1.04 | 4.52 |
| high (>= +0.032) | 2673 | 3.054 | +1.85% (z +4.3) | +0.71% (z +1.9) | -0.77 | -1.06 | -0.99 | 4.83 | 

##### TE Expected starter's quality (qb_good terciles), starters (top 12 a week by champion)

| Band | n | Champion MAE | ship gain | E6+s gain | Champion bias | ship bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|
| low (< -0.026) | 225 | 5.585 | +0.66% (z +0.5) | +0.37% (z +0.3) | -1.43 | -1.35 | -1.33 | 10.92 |
| mid | 371 | 5.419 | +0.87% (z +1.0) | +0.55% (z +0.7) | -1.28 | -1.30 | -1.34 | 11.19 |
| high (>= +0.032) | 556 | 5.621 | -0.67% (z -0.9) | -0.84% (z -1.1) | -1.07 | -1.51 | -1.54 | 11.70 |

### A12. RB QB situations

#### RB: shipped recipe vs champion by QB situation

##### RB QB situation, all rows

| Band | n | Champion MAE | ship gain | E6+s gain | Champion bias | ship bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|
| QB-change event | 742 | 4.100 | +4.43% (z +3.5) | +3.34% (z +3.4) | -1.73 | -1.72 | -1.59 | 6.39 |
| new starter (om_newqb) | 87 (small) | 5.203 | +5.44% (z +1.0) | +3.30% (z +0.8) | -1.21 | -2.01 | -1.76 | 9.13 |
| upgrade (delta >= +0.08) | 303 | 4.063 | +4.12% (z +2.4) | +4.06% (z +3.4) | -1.90 | -2.24 | -1.99 | 6.01 |
| downgrade (delta <= -0.08) | 394 | 4.067 | +4.18% (z +2.3) | +2.53% (z +1.6) | -1.66 | -1.30 | -1.27 | 6.29 |
| starter differs from recent QBs (delta != 0) | 5314 | 4.463 | +2.30% (z +6.0) | +1.43% (z +4.7) | -1.38 | -1.52 | -1.51 | 8.05 |
| same QB (delta == 0) | 2403 | 4.913 | +1.70% (z +3.5) | +1.01% (z +2.5) | -1.44 | -1.58 | -1.66 | 9.61 |
| q_swap (report rules out last passer) | 184 | 4.971 | +5.06% (z +2.0) | +2.41% (z +1.0) | -1.47 | -1.57 | -1.57 | 8.14 | 

##### RB QB situation, starters (top 12 a week by champion)

| Band | n | Champion MAE | ship gain | E6+s gain | Champion bias | ship bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|
| QB-change event | 45 (small) | 7.162 | +5.84% (z +1.4) | +1.50% (z +0.4) | -3.41 | -3.78 | -3.94 | 19.59 |
| new starter (om_newqb) | 15 (small) | 5.961 | +5.44% (z +0.5) | +0.35% (z +0.0) | -2.21 | -3.87 | -3.71 | 18.74 |
| upgrade (delta >= +0.08) | 18 (small) | 8.204 | -0.99% | -2.89% | -4.82 | -5.39 | -5.75 | 21.67 |
| downgrade (delta <= -0.08) | 18 (small) | 6.347 | +18.91% | +14.37% | -1.95 | -1.34 | -1.31 | 17.19 |
| starter differs from recent QBs (delta != 0) | 676 | 7.512 | -0.35% (z -0.4) | -0.80% (z -1.1) | -1.50 | -2.02 | -2.31 | 17.76 |
| same QB (delta == 0) | 476 | 6.900 | +0.79% (z +0.9) | +0.35% (z +0.4) | -0.93 | -1.35 | -1.66 | 16.82 |
| q_swap (report rules out last passer) | 19 (small) | 7.356 | +7.11% | +6.38% | -2.53 | -3.32 | -3.51 | 18.41 | 

##### RB Expected starter's quality (qb_good terciles), all rows

| Band | n | Champion MAE | ship gain | E6+s gain | Champion bias | ship bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|
| low (< -0.025) | 2392 | 4.451 | +2.39% (z +4.3) | +1.62% (z +3.3) | -1.43 | -1.43 | -1.46 | 8.08 |
| mid | 2550 | 4.630 | +3.33% (z +6.6) | +2.18% (z +5.5) | -1.29 | -1.39 | -1.44 | 8.50 |
| high (>= +0.034) | 2775 | 4.710 | +0.83% (z +1.5) | +0.31% (z +0.7) | -1.47 | -1.77 | -1.75 | 8.97 | 

##### RB Expected starter's quality (qb_good terciles), starters (top 12 a week by champion)

| Band | n | Champion MAE | ship gain | E6+s gain | Champion bias | ship bias | E6+s bias | Mean actual |
|---|---|---|---|---|---|---|---|---|
| low (< -0.025) | 233 | 6.889 | -0.01% (z -0.0) | -1.15% (z -0.9) | -1.32 | -1.81 | -2.10 | 16.91 |
| mid | 389 | 7.487 | +1.51% (z +1.6) | +1.22% (z +1.4) | -1.11 | -1.29 | -1.62 | 16.89 |
| high (>= +0.034) | 530 | 7.255 | -0.30% (z -0.3) | -0.85% (z -0.9) | -1.35 | -2.05 | -2.33 | 17.94 |

### A13. WR candidates (b), (c)

b_add: live coefficients a +0.000, b [0.0, -0.0268, 0.0, 0.0]; last block ((2026, 10), (0.0, [0.0, 0.0, 0.0, 0.0]))
   McConkey: ship 7.55 -> 7.55
   Douglas: ship 9.10 -> 8.94
b_mult: live coefficients a +0.000, b [0.0131, -0.0047]; last block ((2026, 10), (0.0, [0.012453767570618628, -0.004409494151812855]))
   McConkey: ship 7.55 -> 7.34
   Douglas: ship 9.10 -> 8.37
   c_imp McConkey: w 0.07 -> 7.68
   c_imp Douglas: w 0.50 -> 7.79
   c_sp McConkey: w 0.14 -> 7.81
   c_sp Douglas: w 0.50 -> 7.79
   c_both McConkey: w 0.14 -> 7.81
   c_both Douglas: w 0.50 -> 7.79
   c_third McConkey: w 0.33 -> 8.18
   c_third Douglas: w 0.33 -> 8.23

##### Candidates (b) and (c) at WR against the shipped recipe (rows 13068)

| Candidate | Pooled | Seasons | 2021..2026 % | 2026 | Extreme-line rows | Top 12 a week | Top 24 a week | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|---|
| control | +0.00% (z +0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | fail | pass |
| b_add | -0.10% (z -2.5) | 4/6 | -0.53 -0.06 -0.00 -0.01 -0.00 +0.00 | +0.00% (z +0.0) | -0.13% (z -1.7) | -0.06% (z -0.8) | -0.03% (z -0.5) | fail | fail |
| b_mult | -0.05% (z -0.9) | 5/6 | -0.50 -0.06 +0.15 -0.04 +0.06 +0.11 | +0.11% (z +0.7) | -0.11% (z -0.9) | -0.05% (z -0.2) | +0.09% (z +0.6) | fail | pass |
| c_imp | +0.04% (z +1.2) | 6/6 | +0.08 +0.03 +0.03 +0.04 -0.02 +0.06 | +0.06% (z +0.7) | +0.10% (z +1.2) | +0.14% (z +1.4) | +0.07% (z +1.1) | fail | pass |
| c_sp | +0.05% (z +1.0) | 5/6 | +0.07 +0.12 +0.06 -0.02 -0.14 +0.18 | +0.18% (z +1.5) | +0.12% (z +0.9) | +0.18% (z +1.3) | +0.12% (z +1.2) | fail | pass |
| c_both | +0.03% (z +0.7) | 5/6 | +0.04 +0.10 +0.06 -0.01 -0.15 +0.14 | +0.14% (z +1.1) | +0.09% (z +0.6) | +0.17% (z +1.2) | +0.09% (z +0.9) | fail | pass |
| c_third | -0.12% (z -1.4) | 5/6 | -0.07 -0.02 +0.11 -0.10 -0.70 +0.03 | +0.03% (z +0.1) | +0.02% (z +0.1) | +0.15% (z +0.7) | +0.15% (z +1.0) | fail | fail |

Against the champion:

| Candidate | Pooled | Seasons | 2021..2026 % | 2026 | Extreme-line rows | Top 12 a week | Top 24 a week | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|---|
| b_add | +2.23% (z +8.8) | 6/6 | +2.36 +1.76 +1.64 +1.64 +3.72 +2.26 | +2.26% (z +3.4) | +1.87% (z +4.3) | +0.39% (z +0.6) | +0.63% (z +1.4) | pass | pass |
| b_mult | +2.28% (z +9.0) | 6/6 | +2.40 +1.76 +1.78 +1.61 +3.78 +2.37 | +2.37% (z +3.5) | +1.89% (z +4.4) | +0.57% (z +0.9) | +0.67% (z +1.5) | pass | pass |
| c_imp | +2.36% (z +10.0) | 6/6 | +2.95 +1.85 +1.67 +1.69 +3.70 +2.31 | +2.31% (z +3.7) | +2.09% (z +5.7) | +0.64% (z +1.1) | +0.74% (z +1.8) | pass | pass |
| c_sp | +2.37% (z +10.5) | 6/6 | +2.94 +1.94 +1.70 +1.63 +3.58 +2.43 | +2.43% (z +4.0) | +2.11% (z +6.5) | +0.62% (z +1.1) | +0.60% (z +1.5) | pass | pass |
| c_both | +2.36% (z +10.6) | 6/6 | +2.92 +1.92 +1.69 +1.64 +3.58 +2.40 | +2.40% (z +4.0) | +2.08% (z +6.7) | +0.61% (z +1.1) | +0.54% (z +1.4) | pass | pass |
| c_third | +2.21% (z +13.0) | 6/6 | +2.81 +1.80 +1.74 +1.56 +3.05 +2.29 | +2.29% (z +5.0) | +2.01% (z +7.0) | +0.62% (z +1.5) | +0.50% (z +1.7) | pass | pass |

### A14. TE candidates (b), (c)

#### Candidates (b) and (c) at TE against the shipped recipe (rows 7801)

| Candidate | Pooled | Seasons | 2021..2026 % | 2026 | Extreme-line rows | Top 6 a week | Top 12 a week | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|---|
| control | +0.00% (z +0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | fail | pass |
| b_add | +0.02% (z +1.4) | 5/6 | +0.10 +0.00 +0.01 -0.00 -0.00 +0.00 | +0.00% (z +0.0) | +0.04% (z +1.6) | -0.02% (z -0.7) | -0.02% (z -1.1) | fail | pass |
| b_mult | +0.07% (z +0.8) | 6/6 | +0.22 +0.04 -0.15 +0.06 +0.15 +0.08 | +0.08% (z +0.3) | +0.31% (z +1.6) | +0.48% (z +1.4) | +0.43% (z +1.8) | fail | pass |
| c_imp | -0.02% (z -0.6) | 5/6 | -0.14 +0.01 -0.03 -0.05 +0.10 +0.00 | +0.00% (z +0.0) | -0.02% (z -0.2) | +0.08% (z +0.6) | +0.15% (z +1.7) | fail | pass |
| c_sp | -0.10% (z -1.8) | 4/6 | -0.47 -0.02 -0.04 -0.11 +0.06 +0.00 | +0.00% (z +0.0) | -0.19% (z -1.2) | +0.07% (z +0.4) | +0.21% (z +1.8) | fail | fail |
| c_both | -0.10% (z -1.8) | 4/6 | -0.46 -0.04 -0.04 -0.13 +0.08 -0.00 | -0.00% (z -0.0) | -0.18% (z -1.1) | +0.12% (z +0.6) | +0.25% (z +2.0) | fail | fail |
| c_third | -0.32% (z -3.4) | 3/6 | -0.61 -0.12 -0.16 -0.26 -0.06 -0.66 | -0.66% (z -2.8) | -0.17% (z -1.0) | +0.19% (z +0.8) | +0.31% (z +1.7) | fail | fail |

Against the champion:

### A15. RB candidates (b), (c)

#### Candidates (b) and (c) at RB against the shipped recipe (rows 7717)

| Candidate | Pooled | Seasons | 2021..2026 % | 2026 | Extreme-line rows | Top 12 a week | Top 24 a week | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|---|
| control | +0.00% (z +0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | fail | pass |
| b_add | -0.10% (z -2.3) | 2/6 | -0.30 -0.12 -0.11 -0.01 -0.00 -0.05 | -0.05% (z -1.2) | -0.19% (z -2.4) | +0.05% (z +0.8) | +0.02% (z +0.4) | fail | fail |
| b_mult | +0.01% (z +0.1) | 6/6 | -0.14 -0.10 -0.07 +0.16 -0.00 +0.18 | +0.18% (z +0.7) | +0.01% (z +0.0) | -0.03% (z -0.1) | +0.15% (z +0.8) | fail | pass |
| c_imp | +0.05% (z +1.2) | 6/6 | +0.07 -0.04 +0.03 +0.13 +0.02 +0.07 | +0.07% (z +0.7) | +0.11% (z +1.0) | +0.15% (z +1.8) | +0.10% (z +1.7) | fail | pass |
| c_sp | +0.01% (z +0.2) | 6/6 | +0.05 -0.14 +0.16 +0.06 -0.09 +0.04 | +0.04% (z +0.3) | +0.00% (z +0.0) | +0.10% (z +0.8) | +0.02% (z +0.3) | fail | pass |
| c_both | +0.03% (z +0.4) | 6/6 | +0.10 -0.15 +0.12 +0.13 -0.09 +0.06 | +0.06% (z +0.4) | +0.03% (z +0.2) | +0.16% (z +1.1) | +0.08% (z +0.9) | fail | pass |
| c_third | -0.12% (z -1.1) | 5/6 | +0.07 -0.04 -0.17 +0.03 -0.51 -0.10 | -0.10% (z -0.4) | -0.09% (z -0.5) | +0.11% (z +0.5) | +0.19% (z +1.3) | fail | fail |

Against the champion:

### A16. WR refit candidates (d), qb

#### Refit candidates at WR (4-week block refits, rows 13068)

Base refit (4-week L2) against the shipped E4+s (weekly L2): -0.25% (z -4.0)

Each variant's E4+s against the base refit's E4+s (paired, identical fits schedule):

| Candidate | Pooled | Seasons | 2021..2026 % | 2026 | Extreme-line rows | Top 12 a week | Top 24 a week | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|---|
| base | +0.00% (z +0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | fail | pass |
| lines_free | -0.01% (z -0.2) | 5/6 | +0.05 -0.29 +0.24 +0.06 -0.01 -0.10 | -0.10% (z -0.9) | +0.06% (z +0.7) | +0.10% (z +0.7) | +0.09% (z +0.9) | fail | pass |
| qb | -0.00% (z -0.1) | 6/6 | +0.02 -0.11 -0.01 +0.12 +0.06 -0.09 | -0.09% (z -0.7) | -0.03% (z -0.3) | -0.04% (z -0.3) | -0.07% (z -0.9) | fail | pass |
| lines_qb | -0.04% (z -0.6) | 4/6 | +0.03 -0.41 +0.19 +0.15 +0.04 -0.20 | -0.20% (z -1.2) | +0.01% (z +0.1) | +0.05% (z +0.3) | -0.01% (z -0.1) | fail | fail |

Against the champion:

| Candidate | Pooled | Seasons | 2021..2026 % | 2026 | Extreme-line rows | Top 12 a week | Top 24 a week | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|---|
| base | +2.09% (z +7.9) | 6/6 | +1.97 +1.51 +1.67 +1.64 +3.49 +2.24 | +2.24% (z +3.3) | +1.68% (z +3.8) | +0.36% (z +0.5) | +0.55% (z +1.2) | pass | pass |
| lines_free | +2.07% (z +8.0) | 6/6 | +2.02 +1.22 +1.90 +1.69 +3.48 +2.15 | +2.15% (z +3.2) | +1.75% (z +4.1) | +0.41% (z +0.7) | +0.57% (z +1.3) | pass | pass |
| qb | +2.08% (z +8.0) | 6/6 | +1.99 +1.40 +1.65 +1.76 +3.55 +2.15 | +2.15% (z +3.2) | +1.66% (z +3.8) | +0.44% (z +0.7) | +0.49% (z +1.1) | pass | pass |
| lines_qb | +2.05% (z +8.0) | 6/6 | +2.00 +1.10 +1.85 +1.78 +3.53 +2.04 | +2.04% (z +3.0) | +1.69% (z +4.0) | +0.54% (z +0.9) | +0.57% (z +1.3) | pass | pass |

Partial dependence, implied 10 -> 30, points per point (all rows / starters):

| Variant | L2 | M1 | E4 |
|---|---|---|---|
| base | +0.027 / +0.037 | +0.042 / +0.088 | +0.035 / +0.063 |
| lines_free | +0.064 / +0.151 | +0.042 / +0.088 | +0.053 / +0.120 |
| qb | +0.024 / +0.033 | +0.042 / +0.087 | +0.033 / +0.060 |
| lines_qb | +0.058 / +0.144 | +0.042 / +0.087 | +0.050 / +0.115 |

Live Week 13 (fitted as of 2026 Week 13; E4 + the live shift):

| Variant | McConkey L2 / M1 / E4+s (L2 line part) | Douglas L2 / M1 / E4+s (L2 line part) | gap (McConkey - Douglas) |
|---|---|---|---|
| base | 8.40 / 6.96 / 7.55 (+0.01) | 9.33 / 9.11 / 9.09 (-0.43) | -1.54 |
| lines_free | 8.06 / 6.96 / 7.39 (+0.36) | 8.35 / 9.11 / 8.60 (-0.57) | -1.22 |
| qb | 8.39 / 7.97 / 8.05 (+0.02) | 9.18 / 8.36 / 8.64 (-0.35) | -0.59 |
| lines_qb | 8.03 / 7.97 / 7.87 (+0.36) | 8.25 / 8.36 / 8.18 (-0.51) | -0.30 |

### A17. WR combinations

#### Combinations at WR against the shipped recipe (rows 13068)

| Candidate | Pooled | Seasons | 2021..2026 % | 2026 | Extreme-line rows | Top 12 a week | Top 24 a week | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|---|
| ship + c_imp | +0.04% (z +1.2) | 6/6 | +0.08 +0.03 +0.03 +0.04 -0.02 +0.06 | +0.06% (z +0.7) | +0.10% (z +1.2) | +0.14% (z +1.4) | +0.07% (z +1.1) | fail | pass |
| ship + c_sp | +0.05% (z +1.0) | 5/6 | +0.07 +0.12 +0.06 -0.02 -0.14 +0.18 | +0.18% (z +1.5) | +0.12% (z +0.9) | +0.18% (z +1.3) | +0.12% (z +1.2) | fail | pass |
| ship+qb | -0.01% (z -0.3) | 5/6 | -0.00 -0.14 -0.01 +0.12 +0.06 -0.11 | -0.11% (z -0.8) | -0.04% (z -0.4) | -0.05% (z -0.5) | -0.12% (z -1.4) | fail | pass |
| ship+qb + c_imp | +0.02% (z +0.4) | 6/6 | +0.07 -0.11 +0.03 +0.16 +0.04 -0.08 | -0.08% (z -0.5) | +0.06% (z +0.5) | +0.09% (z +0.6) | -0.04% (z -0.4) | fail | pass |
| ship+qb + c_sp | +0.03% (z +0.5) | 6/6 | +0.08 -0.01 +0.07 +0.07 -0.09 +0.06 | +0.06% (z +0.3) | +0.08% (z +0.5) | +0.12% (z +0.7) | +0.05% (z +0.4) | fail | pass |
| ship+lines_free | -0.02% (z -0.4) | 5/6 | +0.02 -0.34 +0.24 +0.06 -0.00 -0.09 | -0.09% (z -0.8) | +0.07% (z +0.8) | +0.10% (z +0.7) | +0.10% (z +1.1) | fail | pass |
| ship+lines_free + c_imp | -0.00% (z -0.0) | 5/6 | -0.01 -0.29 +0.26 +0.09 -0.03 -0.03 | -0.03% (z -0.2) | +0.13% (z +1.1) | +0.17% (z +0.9) | +0.15% (z +1.3) | fail | pass |
| ship+lines_free + c_sp | +0.02% (z +0.2) | 4/6 | -0.02 -0.17 +0.30 +0.02 -0.15 +0.12 | +0.12% (z +0.8) | +0.17% (z +1.1) | +0.20% (z +1.0) | +0.20% (z +1.4) | fail | pass |
| ship+lines_qb | -0.05% (z -0.8) | 4/6 | -0.02 -0.46 +0.18 +0.16 +0.06 -0.20 | -0.20% (z -1.2) | +0.01% (z +0.1) | +0.01% (z +0.1) | +0.01% (z +0.0) | fail | fail |
| ship+lines_qb + c_imp | -0.04% (z -0.5) | 5/6 | -0.05 -0.42 +0.20 +0.19 +0.03 -0.17 | -0.17% (z -0.9) | +0.06% (z +0.4) | +0.13% (z +0.6) | +0.05% (z +0.4) | fail | pass |
| ship+lines_qb + c_sp | -0.01% (z -0.2) | 5/6 | -0.04 -0.29 +0.24 +0.11 -0.09 -0.01 | -0.01% (z -0.0) | +0.10% (z +0.6) | +0.15% (z +0.6) | +0.12% (z +0.8) | fail | pass |

Live Week 13 pair:

| Candidate | McConkey | Douglas | gap |
|---|---|---|---|
| ship | 7.55 | 9.09 | -1.54 |
| ship + c_imp | 7.69 | 7.79 | -0.11 |
| ship + c_sp | 7.81 | 7.79 | +0.02 |
| ship+lines_free | 7.39 | 8.60 | -1.22 |
| ship+lines_free + c_imp | 7.53 | 7.55 | -0.02 |
| ship+lines_free + c_sp | 7.67 | 7.55 | +0.12 |
| ship+lines_qb | 7.87 | 8.18 | -0.30 |
| ship+lines_qb + c_imp | 7.98 | 7.33 | +0.65 |
| ship+lines_qb + c_sp | 8.09 | 7.33 | +0.75 |
| ship+qb | 8.05 | 8.64 | -0.59 |
| ship+qb + c_imp | 8.15 | 7.57 | +0.58 |
| ship+qb + c_sp | 8.24 | 7.57 | +0.68 |

### A18. WR played hurt

#### WR: partial games (this or next week report)

Graded rows with a level: 11802; with 1+ partial game this season: 1600 (12.2%)

(1) Predicting the row's actual target share (MAE x 100; gain of the level over tsh_all, z):

| Rows | n | tsh_all | tsh_clean | tsh_half | clean gain | half gain |
|---|---|---|---|---|---|---|
| 1+ partial games | 1600 | 5.622 | 5.818 | 5.669 | -0.196 (z -4.9) | -0.047 (z -2.7) |
| 1+ partial, not on this week's report (point-in-time gate) | 1203 | 5.430 | 5.558 | 5.451 | -0.129 (z -3.1) | -0.021 (z -1.1) |
| 1+ partial, on this week's report | 396 | 6.200 | 6.604 | 6.329 | -0.404 (z -4.2) | -0.129 (z -3.0) |
| 1+ partial, snap share 50%+ this game (hindsight; diagnostic) | 766 | 6.951 | 6.838 | 6.847 | +0.113 (z +1.6) | +0.104 (z +3.3) |
| no partial games (control: levels equal) | 10202 | 6.161 | 6.161 | 6.161 | +0.000 | +0.000 |

(2) Points on rows with 1+ partial games: ship vs champion, and each one's bias (mean number - actual) and share of results above the number:

| Rows | n | Champion MAE | ship gain | Champion bias | ship bias | above champ % | above ship % |
|---|---|---|---|---|---|---|---|
| 1+ partial | 1600 | 4.238 | +3.84% (z +4.7) | -1.29 | -1.56 | 47.9 | 48.4 |
| 1+ partial, d_hurt >= 0.02 | 282 | 5.640 | +4.04% (z +2.6) | -1.46 | -1.93 | 47.5 | 49.6 |
| 1+ partial, starters | 215 | 6.648 | +0.85% (z +0.5) | -1.18 | -2.11 | 52.6 | 52.6 |
| no partial | 10202 | 4.648 | +2.03% (z +7.2) | -1.29 | -1.47 | 48.6 | 49.3 |

(3) Walk-forward correction on d_hurt x projected team targets (targets the cleaned level adds), adoption table against the uncorrected number; targeted rows = 1+ partial games:

| Candidate | Pooled | Seasons | 2021..2026 % | 2026 | Extreme-line rows | Top 12 a week | Top 24 a week | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|---|
| ship + correction (targeted rows -0.17% (z -1.0); last coef +0.000 pts/target) | -0.06% (z -2.0) | 4/6 | -0.12 -0.19 -0.00 -0.00 -0.00 -0.01 | -0.01% (z -1.2) | -0.07% (z -1.7) | -0.12% (z -1.9) | -0.11% (z -2.4) | fail | fail |
| ship + correction gated (not on this week's report) (targeted rows -0.13% (z -1.0); last coef +0.000 pts/target) | -0.05% (z -2.0) | 4/6 | -0.15 -0.15 -0.00 -0.00 +0.00 +0.00 | +0.00% (z +0.0) | -0.06% (z -1.6) | -0.10% (z -1.7) | -0.08% (z -1.8) | fail | fail |
| champ + correction (targeted rows -0.40% (z -1.0); last coef -0.273 pts/target) | -0.02% (z -0.3) | 4/6 | +0.25 -0.24 -0.03 -0.02 +0.01 -0.09 | -0.09% (z -1.4) | -0.06% (z -0.7) | -0.21% (z -1.5) | -0.14% (z -1.5) | fail | fail |
| champ + correction gated (not on this week's report) (targeted rows -0.21% (z -0.6); last coef -0.203 pts/target) | -0.00% (z -0.1) | 5/6 | +0.26 -0.17 -0.03 -0.04 -0.02 -0.02 | -0.02% (z -0.7) | -0.01% (z -0.1) | -0.17% (z -1.3) | -0.12% (z -1.4) | fail | pass |

### A19. RB played hurt

#### RB: partial games (this or next week report)

Graded rows with a level: 6957; with 1+ partial game this season: 903 (11.7%)

(1) Predicting the row's actual target share (MAE x 100; gain of the level over tsh_all, z):

| Rows | n | tsh_all | tsh_clean | tsh_half | clean gain | half gain |
|---|---|---|---|---|---|---|
| 1+ partial games | 903 | 4.427 | 4.544 | 4.462 | -0.117 (z -3.4) | -0.035 (z -2.5) |
| 1+ partial, not on this week's report (point-in-time gate) | 655 | 4.297 | 4.407 | 4.327 | -0.110 (z -2.8) | -0.030 (z -2.0) |
| 1+ partial, on this week's report | 247 | 4.750 | 4.874 | 4.795 | -0.124 (z -1.9) | -0.045 (z -1.6) |
| 1+ partial, snap share 50%+ this game (hindsight; diagnostic) | 268 | 6.277 | 6.130 | 6.207 | +0.147 (z +2.5) | +0.070 (z +2.7) |
| no partial games (control: levels equal) | 6054 | 4.291 | 4.291 | 4.291 | +0.000 | +0.000 |

(2) Points on rows with 1+ partial games: ship vs champion, and each one's bias (mean number - actual) and share of results above the number:

| Rows | n | Champion MAE | ship gain | Champion bias | ship bias | above champ % | above ship % |
|---|---|---|---|---|---|---|---|
| 1+ partial | 903 | 4.667 | +1.43% (z +1.3) | -1.58 | -1.78 | 49.5 | 51.4 |
| 1+ partial, d_hurt >= 0.02 | 35 | 4.973 | +13.11% (z +1.4) | +0.26 | -0.19 | 34.3 | 42.9 |
| 1+ partial, starters | 88 | 6.835 | +2.29% (z +0.8) | -0.95 | -1.50 | 51.1 | 50.0 |
| no partial | 6054 | 4.665 | +2.05% (z +6.0) | -1.44 | -1.55 | 48.8 | 49.4 |

(3) Walk-forward correction on d_hurt x projected team targets (targets the cleaned level adds), adoption table against the uncorrected number; targeted rows = 1+ partial games:

| Candidate | Pooled | Seasons | 2021..2026 % | 2026 | Extreme-line rows | Top 12 a week | Top 24 a week | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|---|
| ship + correction (targeted rows -0.29% (z -0.8); last coef +0.710 pts/target) | -0.05% (z -1.2) | 3/6 | -0.22 +0.18 -0.14 -0.02 -0.14 +0.03 | +0.03% (z +1.0) | -0.12% (z -1.7) | -0.13% (z -1.0) | -0.07% (z -0.9) | fail | fail |
| ship + correction gated (not on this week's report) (targeted rows -0.30% (z -0.8); last coef +1.529 pts/target) | -0.05% (z -1.2) | 3/6 | -0.14 +0.09 -0.13 +0.04 -0.19 +0.03 | +0.03% (z +0.7) | -0.12% (z -1.8) | -0.18% (z -1.5) | -0.08% (z -1.1) | fail | fail |
| champ + correction (targeted rows -0.44% (z -1.6); last coef -0.660 pts/target) | -0.03% (z -0.6) | 4/6 | -0.18 +0.15 -0.03 -0.04 +0.00 -0.04 | -0.04% (z -1.5) | -0.04% (z -0.6) | +0.04% (z +0.4) | -0.02% (z -0.4) | fail | fail |
| champ + correction gated (not on this week's report) (targeted rows -0.35% (z -1.4); last coef -0.086 pts/target) | -0.01% (z -0.3) | 4/6 | -0.07 +0.11 +0.03 -0.02 -0.07 -0.03 | -0.03% (z -1.7) | -0.06% (z -1.0) | -0.03% (z -0.3) | -0.07% (z -1.1) | fail | fail |

### A20. TE played hurt (target share only)

#### TE: partial games (this or next week report)

Graded rows with a level: 7089; with 1+ partial game this season: 772 (9.9%)

(1) Predicting the row's actual target share (MAE x 100; gain of the level over tsh_all, z):

| Rows | n | tsh_all | tsh_clean | tsh_half | clean gain | half gain |
|---|---|---|---|---|---|---|
| 1+ partial games | 772 | 4.201 | 4.229 | 4.206 | -0.028 (z -0.8) | -0.005 (z -0.3) |
| 1+ partial, not on this week's report (point-in-time gate) | 600 | 4.175 | 4.170 | 4.164 | +0.005 (z +0.1) | +0.011 (z +0.6) |
| 1+ partial, on this week's report | 172 | 4.291 | 4.434 | 4.353 | -0.143 (z -1.7) | -0.062 (z -1.7) |
| 1+ partial, snap share 50%+ this game (hindsight; diagnostic) | 304 | 5.890 | 5.723 | 5.805 | +0.167 (z +2.3) | +0.084 (z +2.6) |
| no partial games (control: levels equal) | 6317 | 4.490 | 4.490 | 4.490 | +0.000 | +0.000 |

(2) Points on rows with 1+ partial games: ship vs champion, and each one's bias (mean number - actual) and share of results above the number:

| Rows | n | Champion MAE | ship gain | Champion bias | ship bias | above champ % | above ship % |
|---|---|---|---|---|---|---|---|
| 1+ partial | 772 | 2.640 | +2.54% (z +2.2) | -0.73 | -0.98 | 39.6 | 42.1 |
| 1+ partial, d_hurt >= 0.02 | 56 | 4.574 | +2.87% (z +0.7) | -2.40 | -2.79 | 60.7 | 64.3 |
| 1+ partial, starters | 74 | 4.874 | +6.59% (z +2.0) | +0.42 | -0.13 | 39.2 | 43.2 |
| no partial | 6317 | 3.102 | +1.55% (z +5.5) | -1.00 | -1.17 | 44.0 | 45.1 |

### A21. WR candidate (a)

#### Candidate (a) at WR: rows 12918

Against the shipped recipe (ship):

| Candidate | Pooled | Seasons | 2021..2026 % | 2026 | Extreme-line rows | Top 12 a week | Top 24 a week | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|---|
| control (ship vs itself) | +0.00% (z +0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | fail | pass |
| E6+s | -0.12% (z -1.3) | 5/6 | -0.03 +0.12 +0.09 -0.13 -0.68 -0.09 | -0.09% (z -0.3) | +0.04% (z +0.3) | +0.08% (z +0.4) | +0.07% (z +0.4) | fail | fail |
| E6 | -0.20% (z -2.0) | 4/6 | -0.21 -0.24 +0.08 -0.08 -0.76 +0.01 | +0.01% (z +0.0) | -0.06% (z -0.4) | +0.22% (z +0.9) | +0.19% (z +1.1) | fail | fail |
| E4 | -0.08% (z -1.7) | 4/6 | -0.05 -0.35 -0.04 +0.04 -0.13 +0.04 | +0.04% (z +0.5) | -0.08% (z -1.0) | +0.15% (z +1.5) | +0.06% (z +0.8) | fail | fail |

Against the champion:

| Candidate | Pooled | Seasons | 2021..2026 % | 2026 | Extreme-line rows | Top 12 a week | Top 24 a week | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|---|
| ship | +2.37% (z +9.4) | 6/6 | +2.88 +1.82 +1.64 +1.65 +3.72 +2.51 | +2.51% (z +3.6) | +2.03% (z +4.7) | +0.54% (z +0.9) | +0.77% (z +1.7) | pass | pass |
| E6+s | +2.26% (z +12.8) | 6/6 | +2.85 +1.94 +1.72 +1.52 +3.07 +2.43 | +2.43% (z +5.1) | +2.08% (z +6.9) | +0.56% (z +1.3) | +0.49% (z +1.6) | pass | pass |
| E6 | +2.18% (z +12.8) | 6/6 | +2.68 +1.58 +1.71 +1.57 +2.99 +2.52 | +2.52% (z +5.1) | +1.97% (z +6.7) | +0.65% (z +1.6) | +0.59% (z +2.0) | pass | pass |
| E4 | +2.29% (z +9.2) | 6/6 | +2.83 +1.48 +1.60 +1.69 +3.59 +2.55 | +2.55% (z +3.6) | +1.96% (z +4.6) | +0.66% (z +1.1) | +0.86% (z +1.9) | pass | pass |
