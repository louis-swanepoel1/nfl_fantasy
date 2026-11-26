# Defense projections by component: sacks, interceptions, and what drives them

**Question.** Do sacks and interceptions decide defense (DEF) points more than points allowed? Does the opposing QB or his offensive line decide sacks? Should a defense's projection go up when an opposing lineman is hurt? And does a projection built stat by stat beat our current defense model?

**Answer.**
- On average, sacks and INTs are about half of a defense's score. But the gap between one matchup and another comes mostly from the points-allowed tier, which the opponent's implied points already predict.
- Sacks follow the quarterback more than the line. INT rates hardly carry from one season to the next.
- An opposing lineman being out barely moves sacks.
- The component model is **not adopted**. It doesn't beat the current DefenseModel or the board's DEF design by the bar. It is shown on the DEF card as display only.

`python scripts/def_components_eval.py` writes `reports/def_components.json`. The data runs 2020–2026 Week 11, every number below is point-in-time, and the evaluation is walk-forward with rolling origin.

## 1. Where DEF points come from (league scoring, Sleeper stat lines, 3,462 team-games)

| component | mean points | SD | predictable SD (out of sample) | error it removes from the total (MSE / MAE) |
|---|---|---|---|---|
| Sacks | 2.38 (31%) | 1.74 | 0.50 | 0.63 / 0.035 |
| Interceptions | 1.51 (20%) | 1.77 | 0.25 | 0.19 / 0.010 |
| Fumble recoveries | 0.90 (12%) | 1.33 | 0.15 | 0.00 / −0.001 |
| Forced fumbles | 0.71 (9%) | 0.84 | 0.10 | 0.02 / 0.001 |
| Defensive TDs | 0.58 (7%) | 1.88 | 0.09 | 0.02 / 0.001 |
| Return TDs, blocks | 0.54 (7%) | 1.53 | 0.07 | 0 |
| Points-allowed tier | 1.02 (13%) | 3.31 | 0.92 | **1.88 / 0.109** |
| Yards-allowed tier, safeties | 0.09 | | ~0 | 0 |
| **Total** | 7.72 | 6.64 | 1.58 | MAE from 5.21 to 4.99 |

- **The owner is right about the average.** Sacks and INTs give 3.9 of the 7.7 points a game.
- **For start/sit, what counts is how matchups differ.** About 70% of the error that pre-kickoff information removes comes from the points-allowed tier, 23% from sacks, 7% from INTs, and about none from fumbles, TDs or returns.
- Most of a defense's week is noise. Only about 9% of the variance is predictable.

## 2. Sacks: the QB, the line, or the defense?

Season to season, for QB-team-seasons with 150+ dropbacks (2020–26):

| rate | same QB, same team | QB moved: his old rate | same team, new QB: the old QB's rate | movers: his old rate / new team's old rate |
|---|---|---|---|---|
| Sack rate | r 0.47 (n 140) | **r 0.43** (n 39) | r 0.23 (n 71) | **0.43 ± 0.16** / −0.05 ± 0.16 |
| Pressure rate | 0.47 | 0.41 | 0.16 | 0.38 ± 0.14 / 0.20 ± 0.14 |
| Pressure-to-sack | 0.30 | 0.45 | 0.01 | 0.47 ± 0.16 / −0.07 ± 0.17 |
| INT rate | **0.03** | −0.07 | 0.15 | −0.05 ± 0.21 / 0.42 ± 0.25 |
| Bad-throw rate | 0.31 | 0.55 | −0.01 | 0.56 ± 0.13 / 0.19 ± 0.12 |

- **Backups behind the same line:**
  - A backup's sack rate looks like his own rate elsewhere (r 0.45) more than the starter's on the same line (r 0.26).
  - Regression: his own rate elsewhere 0.59 ± 0.18, the line 0.24 ± 0.11.
  - Pressure rate is the same story: the line gives r 0.05 and himself r 0.42.
- **What it means:**
  - A QB's sack rate travels with him to a new team. A new team's old sack rate tells you nothing about him.
  - Pressure-to-sack is a QB trait.
  - Even pressure rate is more QB (how long he holds the ball) than line.
- **The game-level model agrees.** In a Poisson fit of sacks, 2020–26, with data-policy weights and SEs clustered by team-game:
  - the opposing QB's shrunk multi-team sack rate: **+16% per SD (z 6.4)**;
  - the spread: favourites get +7% per SD (z 3.5);
  - the defense's own sack rate: +5% (z 1.9);
  - the line's pressure rate allowed: +2.6% (z 1.2);
  - OL starters out: +4% each (z 1.1);
  - the defense's pressure rate, and its own rushers out (def_absences): about 0.
- **INTs are mostly noise.** A QB's INT rate doesn't repeat (r 0.03). His bad-throw rate repeats but doesn't predict INTs (z −0.2). The defense's INT rate predicts a little: +11% per SD, z 2.9.

## 3. Opposing offensive linemen out

A starter is one of the five linemen with the most snaps over the last four games. He counts as out when he is listed Out or Doubtful on that week's report, or when he missed the last game while off the report (weighted by the learned chance he misses again). On the live week, before the report is out, Sleeper's IR/Out/PUP/Doubtful is used.

- **Raw sack rate:** 6.2% with none out, 6.7% with one, 6.8% with two.
- **Within the offense's season, against its opponent:** +0.9% ± 2.4% per starter out for sacks, and −0.6% ± 1.5% for pressure. The raw gap is mostly that bad lines get hurt more.
- **DEF points left over by the current model:** +0.16 ± 0.23 a starter (0.33 / 0.38 / 0.69 for 0 / 1 / 2 out; only 126 games had two out).
- **As a term:**
  - the current model + OL out is −0.13% (5 of 6 seasons win or tie);
  - the board + OL out is −0.09%;
  - counting only listed players is −0.12%.
- **Not adopted.** The direction is right, but the effect is too small to measure. It's shown on the card.

## 4. Rolling origin 2021–2026 (MAE; each season walk-forward on earlier data only)

| season | rows | current model | board (own design) | Sleeper | components (calibrated) | board with model = components |
|---|---|---|---|---|---|---|
| 2021 | 512 | 5.171 | 5.132 | 5.329 | 5.218 | 5.127 |
| 2022 | 510 | 4.694 | 4.687 | 4.877 | 4.718 | 4.684 |
| 2023 | 512 | 5.210 | 5.173 | 5.255 | 5.227 | 5.171 |
| 2024 | 512 | 4.874 | 4.882 | 4.906 | 4.848 | 4.821 |
| 2025 | 512 | 5.052 | 5.004 | 5.124 | 5.065 | 5.021 |
| 2026 | 294 | 4.556 | 4.582 | 4.712 | 4.621 | 4.573 |

Adoption tests (protocol.adopt: pooled > 2 SE and ≥ 0.5%, win or tie in 4 of 6 seasons, not worse on 2026):

| change | against | pooled | z | win/tie | verdict |
|---|---|---|---|---|---|
| Components (calibrated) | current model | −0.47% | −1.6 | 4/6 | worse |
| Components (raw sum) | current model | −0.77% | −2.6 | 4/6 | worse |
| Board with model = components | board | +0.22% | 1.4 | 6/6 | no: under 2 SE and 0.5%, and 2026 is +0.2% |
| Board + components as a factor | board | +0.22% | 1.3 | 6/6 | no |
| Current model + opposing QB sack rate | current model | +0.02% | 0.1 | 4/6 | no (2026 +0.8%, z 1.4) |
| + opposing QB INT rate | current model | −0.10% | −1.2 | 5/6 | no |
| + OL starters out | current model | −0.13% | −1.3 | 5/6 | no |
| + pressure-to-sack | current model | −0.25% | −1.6 | 4/6 | no |
| + bad-throw rate | current model | −0.07% | −0.6 | 3/6 | no |
| + defense's rushers out | current model | −0.12% | −0.7 | 5/6 | no |
| Board + QB sack / QB INT / OL out | board | +0.01% / −0.03% / −0.09% | | | no |

- **Against Sleeper,** pooled 2021–26:
  - the current model is +2.1% (z 4.5);
  - the board is +2.5% (z 4.2);
  - the components are +1.7% (z 3.7);
  - the board with components is +2.7% (z 4.6).
- **Why the component model doesn't win:**
  - Its total correlates with the outcome as well as the current model does (r 0.306 vs 0.305), so it carries the same information.
  - Fitted one by one, the components are too compressed: the out-of-sample slope is 1.3, because each part misses what the matchup says about the others.
  - A final a + b × total calibration fixes most of that. The board's ridge does the rest.
- **Tried after the main run (not used to choose):** a lean set of terms (−0.21%) and a stronger ridge (−0.21%). Neither beats the current model.

**Stream decisions** (rule 8, 1.5-point margin, this league's rosters 2023–26, 689 roster-weeks), points gained per roster-week:

| model | points per roster-week | streams |
|---|---|---|
| current model | +0.73 | 164 |
| board | +1.02 | 198 |
| components | +1.19 | 222 |
| board with components | +1.24 | 204 |
| board + components as a factor | +1.27 | 206 |
| Sleeper | +0.63 | 196 |

The board + components factor gains +0.25 ± 0.37 over the board. That's within noise.

## 5. This week: CLE vs LV (Mendoza) and TB vs CAR (Young), 2026 Week 12

| | CLE vs LV | TB vs CAR |
|---|---|---|
| Opposing QB | Fernando Mendoza: 92 dropbacks, raw sack rate 12.0% (11 sacks in his last two starts), shrunk to 7.8%, 88th percentile of starters | Bryce Young: 787 dropbacks, sack rate 6.6%, 47th percentile; pressure-to-sack 14th (he avoids sacks under pressure) |
| QB INT rate | 2.1% (37th) | 2.1% (49th) |
| Line pressure allowed | 26% (league 24%) | 25% |
| OL starters out | none (Pickett is on IR but wasn't a starter) | none (Moton IR, Ekwonu PUP, Christensen IR: none were among the recent starters) |
| Defense | pressure 24%, INT rate 2.2%; Hickman (S) missed the last game | pressure 23%, **INT rate 3.4%** (top) |
| Spread / opponent implied | CLE −4.5 / LV 17.5 | TB −3 / CAR 20.2 |
| **Expected sacks** | **3.23** | 2.59 |
| **Expected INTs** | 0.76 (1.52 pts) | **1.03** (2.06 pts) |
| Fumble recoveries / forced | 0.50 / 0.82 (1.00 + 0.82 pts) | 0.52 / 0.83 (1.05 + 0.83) |
| Defensive TDs / returns and blocks | 0.30 / 0.30 pts | 0.36 / 0.30 pts |
| **Points-allowed tier** | **+2.31** (21–27: 28%, 14–20: 26%, 7–13: 24%) | +1.53 (21–27: 30%, 14–20: 26%, 28–34: 14%) |
| Components summed / calibrated | 9.5 / **10.3** | 8.8 / **9.3** |
| Current model / board design (replay) / board with components | 9.4 / 8.6 / 9.3 | 8.4 / 7.8 / 8.3 |
| Sleeper | 10.2 (2.6 sacks, 0.72 INT, PA 18.25) | 10.0 (2.77 sacks, 0.74 INT, PA 20.25) |

- **Start CLE.** Every model of ours has CLE ahead by about 0.8–1.0 points; Sleeper has them level.
- **What drives the gap:**
  - LV's lower implied total: 0.8 points more from the points-allowed tier.
  - Mendoza's sack rate: +0.6 sacks.
  - TB gets some of it back on INTs (+0.5 points), from its own defense's INT rate, not from Young.
- **The owner's read on Young doesn't hold up.** Young is a league-average sack and INT QB, and he takes fewer sacks than most under pressure. Mendoza is the one who gets sacked, though that rests on 92 dropbacks, so it's heavily shrunk.
- **The board showed 8.9 / 7.8 at build time.** Our replay of the board's design gives 8.6 / 7.8. Lines and inputs have been refreshed since.

## Files

- `scripts/def_components.py` (stdlib): History, features, the Poisson component fits, the PA/YA tier kernel, calibration, `card`, `board_cards`, `live_ol_status`.
- `scripts/def_components_eval.py` (numpy, offline): sections 1–5 above.
- `scripts/kdef.py`: `DefenseModel(ctx, components=None)`. Off by default, so the default behaviour is identical. With a callable (team, week) → points, `project` uses it, and None falls back to the fitted line.
- `tests/test_def_components.py`: 20 offline tests. They cover scoring from settings, the PA tier, point-in-time features and fit, OL starters out, missed-last-game, live statuses only without a report, QB rates following the QB across teams, the Poisson solver, the card, the kdef hook, and a run with numpy hidden.
