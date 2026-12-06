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
- **Why it is flat** (section 3): the lines are 38 of 1,732 columns under one heavy LAD-ridge penalty (λ = 3,000). Their information is shared with correlated team columns (QB rating r = 0.56, team scoring r = 0.36), which describe the team's season rather than this game. Neither member rescales a player's usage by the game the way own_model's `om_xpts_imp_cq` (usage × implied / 22) does. [REFIT-Q3]
- **The pair is mostly not about the lines.** The blend's main reason is usage:
  - Douglas is MIA's lead target: 27% conditional target share, 8.97 expected targets, 6.75 targets a game.
  - McConkey is not LAC's lead: 17% share, 4.03 expected targets, 4.75 a game, diluted by his hurt games.
  - The champion's own usage core says the same (`om_xpts_cq` 14.1 vs 7.9). Only its line scaling makes them equal (`om_xpts_imp_cq` 6.40 vs 6.39) and puts McConkey ahead.
  - With the blend's own slope, moving Douglas's game from implied 10 to McConkey's 17.75 adds about 0.5 points; the champion's slope would add about 2.2.

**Which fix.** [FIX]

**QB quality (owner's second point).** [QB]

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
[WHY]

## 4. Candidate fixes (Q4)
[CANDS]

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

## What could not be tested
- **A monotone constraint on implied total in M1.** LightGBM refuses monotone constraints with the l1 objective, which is why the bake-off's M3 used scikit-learn's histogram boosting. Not rerun here.
- **Midweek builds** (as in `foundation_champion_check.md` 8c). They need the live replay harness with Wednesday statuses; not run. Lines are known midweek, so the line-sensitivity findings should not depend on the build day. The QB inputs depend on statuses (`q_swap`, the expected starter).
- **The candidates' live numbers through the real scorer.** The live pair is scored with this job's refits, fitted as of 2026 Week 13 the way `train_blend` fits them (L2 weekly; M1 at its 4-week refit week). It is checked against the saved live members in section 4, not through `blend_model`/`blend_live`.
- **L2 is refitted on 4-week blocks for the refit candidates and the partial dependence**, not weekly as shipped. Variants are compared with the base refitted on the same schedule; the base refit is 0.2% worse than the shipped weekly series.
- **Recomputing the members' 934 usage columns without partial games** (Q8 i). The cleaned target share already predicts worse than the all-games one (section 8).
- **TE's played-hurt correction:** the TE matrix has no `om_xtgt_cq` (not a TE input), so only the target-share test ran.
- **The rank member is in RB/TE's shipped series without the 3-day freshness gate.**
