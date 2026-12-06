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

## 1. Bands: shipped recipe against the champion (Q1, Q5)
[BANDS]

## 2. Line sensitivity (Q2)
[PD]

## 3. Why (Q3)
[WHY]

## 4. Candidate fixes (Q4)
[CANDS]

## 5. RB and TE (Q5)
[RBTE]

## 6. QB situations (Q6, Q7)
[QBS]

## 8. Played hurt / left early (Q8)
[HURT]

## What could not be tested
[NOT]
