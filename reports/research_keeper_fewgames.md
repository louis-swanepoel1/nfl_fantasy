# Keepers: few-game carryover (Dec 2026)

## Verdict

**Adopted.** The carryover now reads points a game as season points / max(games, 4)
(`keepers.carry_ppg`, called inside `keepers.project`). Missing games below 4 count as zero-point
games. Players with 4+ games are unchanged, and so is the prospect model.

It passes the 2-SE path as well as the sound-and-not-harmful one. Rolling origin 2022–26, in keeper
units (error in expected points above replacement):

- **Pooled:** +1.7% (z 5.5).
- **Every season:** a win in all five, z 1.1 to 3.6.
- **2026:** +1.7% (z 2.7).
- **1–3-game rows:** +35.8% (z 6.3).

The no-change control scores exactly 0 on every row with 4+ games.

Why: the carryover is fitted only on players with 4+ games (`keepers_fit.pairs`). `project` still
applied β × points a game to anyone, so two hot games looked like a full starter's season. The
review (`reports/keeper_stash_review.md`, finding 3) found this.

Script: `python scripts/research_keeper_fewgames.py OUTDIR` (numpy, offline). Runtime:
`scripts/keepers.py` (`CARRY_MIN_GAMES`, `carry_ppg`, `project`). Tests:
`tests/test_keepers.py::FewGames`.

## The review's numbers, reproduced

Today's parameters. Rows: Weeks 1–13 of season s, fantasy-relevant RB/WR/TE (`RELEVANT_PPG`).
Target: Weeks 1–14 points in s+1, for 2020–24 → 2021–25. PAR means points above replacement.

| Games by Week 13 | n | Projected | With the rule | Actual | Predicted PAR | With the rule | Realised PAR | PAR error | With the rule |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1–3 | 28 | 103.7 | 47.2 | 47.0 | 17.2 | 5.6 | 0.9 | 17.1 | 6.5 |
| 4–6 | 72 | 89.4 | 89.4 | 75.5 | 11.1 | 11.1 | 14.1 | 14.3 | 14.3 |
| 7+ | 869 | 106.0 | 106.0 | 105.5 | 15.6 | 15.6 | 16.3 | 17.5 | 17.5 |
| 1–3, projected 150+ | 3 | 221.9 | 117.6 | 56.2 | 87.6 | 34.7 | 0.0 | 87.6 | 34.7 |

These match the review's figures exactly: bias +56.7 becomes +0.2, and the PAR error falls from
17.1 to 6.5.

## Held-out check (rolling origin)

How the rows were built:

- **Players:** QB/RB/WR/TE with 1+ games and fantasy-relevant points a game.
- **Snapshots:** each season was cut at Week 6, Week 9, Week 13 and full season. Keeper views run
  all season, so a few-game row can come from any week.
- **Seasons:** s = 2020–25, with the target Weeks 1–14 of s+1. The 2026 target is partial (Weeks
  1–13, the cache).
- **Fitting:** the carryover (`keepers_fit.fit_carryover`, 4+ games) was refitted for each target
  t, on pairs with target < t.
- **Errors:** absolute error per row, paired, with SEs clustered by player.

The adopted unit is error in expected points above replacement (`expected_par` against
max(y − replacement, 0)), the unit keeper value uses. Raw points are shown too.

### Keeper units (points above replacement)

| Rows | n | Error today | Error with rule | Gain | z | Bias today | Bias with rule |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Pooled** | 4,510 | 17.06 | 16.77 | +1.7% | 5.5 | −0.4 | −0.8 |
| **1–3 games** (targeted) | 283 | 12.69 | 8.15 | +35.8% | 6.3 | +1.2 | −5.7 |
| 4–5 games | 540 | 15.24 | 15.24 | 0 | — | +1.3 | +1.3 |
| 6+ games | 3,687 | 17.66 | 17.66 | 0 | — | −0.7 | −0.7 |
| Target 2022 | 972 | 17.31 | 17.08 | +1.3% | 3.2 | | |
| Target 2023 | 919 | 15.27 | 14.96 | +2.0% | 3.1 | | |
| Target 2024 | 807 | 19.48 | 19.30 | +0.9% | 1.1 | | |
| Target 2025 | 868 | 18.62 | 18.17 | +2.4% | 3.6 | | |
| **Target 2026** (partial) | 944 | 15.03 | 14.78 | +1.7% | 2.7 | | |
| Cut Week 6, 1–3 games | 122 | 15.54 | 11.37 | +26.8% | 3.7 | −0.8 | −8.9 |
| Cut Week 9, 1–3 games | 70 | 13.12 | 9.48 | +27.7% | 3.7 | −0.9 | −6.5 |
| Cut Week 13, 1–3 games | 42 | 10.26 | 4.42 | +57.0% | 4.5 | +4.5 | −1.8 |
| Full season, 1–3 games | 49 | 7.08 | 1.43 | +79.7% | 5.0 | +6.4 | +0.4 |
| QB, 1–3 games | 67 | 10.71 | 6.40 | +40.2% | 4.0 | | |
| RB, 1–3 games | 94 | 11.27 | 7.55 | +33.0% | 3.2 | | |
| WR, 1–3 games | 99 | 15.96 | 10.72 | +32.8% | 3.6 | | |
| TE, 1–3 games | 23 | 10.21 | 4.63 | +54.6% | 2.6 | | |

### Raw points (Weeks 1–14)

| Rows | n | Error today | Error with rule | Gain | z | Bias today | Bias with rule |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pooled | 4,510 | 53.02 | 51.93 | +2.0% | 3.7 | +0.3 | −3.2 |
| 1–3 games | 283 | 65.14 | 47.85 | +26.5% | 4.0 | +31.6 | −24.4 |
| Target 2024 | 807 | 53.96 | 53.94 | +0.0% | 0.0 | | |
| Target 2026 | 944 | 51.12 | 49.60 | +3.0% | 2.3 | | |
| Cut Week 6, 1–3 games | 122 | 60.22 | 59.61 | +1.0% | 0.1 | +14.2 | −38.3 |

At early cuts the rule shrinks raw points too far: at Week 6 the bias goes from +14 to −38. It
still wins in keeper units at every cut. Many of those players were hurt early and come back the
next season.

## Alternatives tried (rolling origin, keeper units)

| Rule | Pooled | z | 1–3 games | 4–5 games | 2026 | Note |
|---|---:|---:|---:|---:|---:|---|
| **points / max(games, 4)** (adopted) | +1.7% | 5.5 | +35.8% | 0 | +1.7% | Rows with 4+ games unchanged, inside the fit |
| points / max(games, 6) | +3.8% | 6.3 | +40.1% | +17.7% | +3.9% | Also changes 4–5-game rows. The fit already covers them with raw points a game, so this would need a refit on the same rule. Raw-points bias at 4–5 games is −20. Not adopted; a research-queue candidate |
| missing games below 4 at replacement points a game | +0.6% | 2.7 | +11.9% | 0 | +0.1% | Weaker. The review's shrink toward the mean, about 12, did nothing |

The simplest sound rule is adopted. It turns a row back into the kind of row the carryover was
fitted on, and it can't move anything inside the fit.

## The prospect model (young RB/WR/TE, `keepers_fit.py prospect`)

The prospect model doesn't go through `project`. It reads its own features
(`keepers.prospect_features`: raw points a game, share of games played, draft capital and the
rest). It is fitted on any number of games, so few-game rows are in sample for it. **It doesn't
move.**

Two things were checked. Both use `evaluate_prospect`, held out 2023–25, with errors in points above
replacement.

### Adoption still holds

The carryover is the baseline `evaluate_prospect` compares against, and it improves slightly with the
rule. The prospect model still wins at WR and TE and still loses at RB, so the adopted positions
don't change.

| Pos | n | Prospect | Carryover today | Carryover with rule |
|---|---:|---:|---:|---:|
| RB | 167 | 7.64 | 7.15 | 7.10 |
| WR | 242 | 4.29 | 5.46 | 5.45 |
| TE | 126 | 1.39 | 2.20 | 2.20 |

Young players with 1–3 games, in points above replacement:

| Pos | n | Prospect | Carryover today | Carryover with rule |
|---|---:|---:|---:|---:|
| RB | 31 | 0.03 | 0.52 | 0.27 |
| WR | 35 | 0.00 | 0.13 | 0.10 |
| TE | 14 | 0.00 | 0.10 | 0.05 |

The prospect model already handles few-game young players well.

### Feeding the rule to the prospect model too

This means refitting the prospect model on points / max(games, 4). It is level:

| Pos | Before | After |
|---|---:|---:|
| WR | 4.29 | 4.29 |
| TE | 1.39 | 1.39 |
| RB (not adopted) | 7.64 | 7.57 |

Not adopted. The params are unchanged.

## Where it applies

`keepers.project` has one caller at runtime, `keepers.player_value`. That function builds the row
`player_row` returns, and every keeper view reads that row:

- League keepers and the verdict;
- keeper marks and drop keeper loss on Waivers;
- the gamble list and keeper stashes;
- trades.

The row's displayed `ppg` stays his real points a game. Only the projection uses the shrunk one.

The stash suggestion's gate (`waivers.price_stashes`) is unchanged: a carryover row still needs 4+
games to be *suggested*. With the bias fixed, the gate is now only a caution and could be lifted.
That is left for the chief of staff to decide.

## Live check: the owner's board

Both boards were built offline from the same snapshot (`scripts/dev/boards.py build --teams 11`,
clock 2026-12-07 15:55 UTC, Week 13). "Before" is the base commit 546eccb and "after" is this
branch. Only team 11 differs, in its keepers, waivers and trades sections. The named players are
only a check: the rule has no player-specific code.

**Keeper stashes (Waivers, top 5)**

| # | Before | After |
|---:|---|---|
| 1 | Xavier Gipson WR: 2 games at 20.3 a game, projected 191, rd 7, 74% worth it, adds 37.7 | Drake Maye QB: 10 games, projected 201, rd 4, 28%, adds 14.5 (**suggested**) |
| 2 | Drake Maye QB: rd 4, 28%, adds 14.5 (**suggested**) | Drew Lock QB: 4 games, projected 171, rd 7, 22% |
| 3 | Drew Lock QB: rd 7, 22% | Tyler Shough QB: 11 games, projected 162, rd 7, 19% |
| 4 | Tyler Shough QB: rd 7, 19% | Dylan Sampson RB: 6 games, projected 99, rd 7, 20% |
| 5 | Jawhar Jordan RB: 1 game at 12.0, projected 103, rd 7, 21% | Woody Marks RB: 10 games, projected 89, rd 12, 17% |

114 qualified before and 102 after. Gipson now projects 100 points. That is about a 15% chance to
beat a 7th-round pick, with an option of 4.3, so he no longer qualifies. Jordan now projects 17
points.

The suggestion doesn't change: Maye was already suggested, because the stash gate kept Gipson out.

**League keeper verdict:** unchanged, "Keep DeVonta Smith and Caleb Williams." Every row on my
roster is identical, because each of my players has 4+ games or is on the prospect model
(Stribling).

**The gamble list (League)** loses Gipson ("about 74% to beat a 7th-round pick"), Jordan, Dameon
Pierce (3 games) and Jaxson Dart (2 games). Lock now leads at 22%.

**Trade chart:** two rows move.

- Josh Jacobs has 3 games in Weeks 1–12. His keeper value goes 5.5 → 1.6 and his chart value
  35.9 → 34.7.
- Alec Pierce has 2 games. His keeper value goes 0.4 → 0.1.
