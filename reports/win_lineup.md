# Floor or ceiling by the matchup: the win-probability lineup (BACKLOG plan row 10)

**Verdict: dropped. Nothing is wired; the board keeps the median lineup everywhere.**
Choosing the lineup that maximises expected win points (head-to-head plus the median game) changes
the lineup in about 3% of team-weeks at the pre-named bar (+1 point of chance), adds a simulated
+0.015 win points on those weeks, and **lost** 0.20 actual win points a changed week
(z −1.7 clustered by team-week, −1.8 by week). That fails "not harmful" (z ≥ −1 on the sound path),
and even taken at face value the simulated gain is about 0.006 win points a team-season.

Owner's question (2 Dec 2026, Brown vs Etienne): "I feel the likelyhood/chance of a little points from
brown is high". Answer: the floor/ceiling trade-off is real in the simulation, but in this league's
lineups it almost never moves the chance to win by more than a point, and on the weeks it did, the
real results went the wrong way (within noise). Start the higher median.

## What was measured
`scripts/research_win_lineup.py`, chooser `scripts/win_lineup.py`.

- **Team-weeks:** every team of this league, 2023–25 Weeks 2–14 and 2026 Weeks 2–13: 51 weeks,
  612 team-weeks (each team decides; every other team keeps the starters it actually set).
- **Point-in-time inputs:** each rostered player's walk-forward decision-matrix value if he plays and
  the injury report's chance of playing (the inputs `league_backtest.py` and `sim_fit.py` use; the
  ledger holds only the owner's roster for Weeks 12–14, so it cannot replay every team). Player
  distributions fitted only on earlier weeks (`sim.fit`), same-game correlations only on earlier weeks
  (`sim_fit.corr_fit`), `lineup_dnp_factor` for the other managers' lineups.
- **Median lineup:** `lineup.best_lineup` on chance of playing × median if he plays (K/DEF the mean).
- **Win lineup:** the median lineup and every one- and two-player swap of sound players (chance of
  playing ≥ 0.9) within slot eligibility, within 5 median points; the one with the most
  P(beat opponent) + P(beat league median) on 5,000 simulated weeks (seed A, common random numbers).
- **Simulated gain** re-scored on an independent 10,000 weeks (seed B), so picking the best of many
  candidates is not credited.
- **Actual gain:** my hypothetical lineup's real points (Sleeper's `players_points`) against the
  opponent's real total, and against the other eleven real totals for the median game.

## Results
Bar = simulated gain (seed A) a pick needs; 0.01 was named first. Win points: 0–2 a week.

| Bar | Changed (of 612) | Sim gain, seed A | Sim gain, seed B (SE) | Actual win points a changed week (SE team-week / week) | z | Actual total | Points a changed week (SE) |
|---|---|---|---|---|---|---|---|
| any | 70 | +0.010 | +0.0025 (0.0017) | −0.043 (0.066 / 0.063) | −0.65 | −3 | +0.5 (1.5) |
| 0.005 | 43 | +0.014 | +0.0066 (0.0023) | −0.116 (0.089 / 0.076) | −1.30 | −5 | +0.2 (2.0) |
| **0.01** | **20** | +0.022 | **+0.0151 (0.0039)** | **−0.200 (0.117 / 0.109)** | **−1.71** | **−4** | +0.9 (3.2) |
| 0.02 | 9 | +0.033 | +0.0287 (0.0046) | −0.111 (0.111 / 0.102) | −1.00 | −1 | +4.2 (3.8) |
| 0.03 | 3 | +0.051 | +0.0434 (0.0053) | 0.000 | – | 0 | +4.8 (4.8) |

By season at the 0.01 bar (changed weeks, actual / simulated win points a week):
2023 3 weeks 0.00 / +0.026; 2024 4, 0.00 / +0.016; 2025 6, −0.17 / +0.018; 2026 7, −0.43 / +0.008.
2026 is the worst season.

What the picks were: 9 floor and 11 ceiling picks at the 0.01 bar, but only 3 of the 9 floor picks
were favourites (7 of the 11 ceiling picks were underdogs). Most changes swap positions (a back
for a receiver, a QB for a QB), so the simulation is mostly reacting to how each position's
distribution is shaped and to the median game, not to the favourite/underdog logic the question
had in mind. The simulated gain is real but small: +0.015 a changed week, 20 changed weeks in 612,
about 0.3 win points over four seasons of twelve teams.

## What was not touched
`model.py`, `lineup.py`, `sim.py`, the page, auto-subs, late swap, Future lineups and league odds are
unchanged; all keep the median lineup. `scripts/win_lineup.py` stays as the measurement tool with
offline tests (`tests/test_win_lineup.py`: a favourite takes the floor, an underdog the ceiling, a near
tie keeps the median lineup, slot rules, soundness; each rule broken by hand fails a test).

## Limits
- The inputs are the decision matrix's walk-forward values, not the Blend's; the simulator's
  distributions are fitted on the same values, so the test is consistent, but our served model has a
  different spread (`data/range_params.json` is not read by the simulator).
- 20 changed weeks is little data: an actual SE of 0.12 win points a week cannot see a true effect of
  +0.015. The decision rests on both facts: the possible gain is tiny, and the measured one is negative.
- Auto-subs and covers were left out of the replay for the deciding team (they apply only to
  players in doubt, whom the chooser never swaps).

## Re-run
```
python3 scripts/research_win_lineup.py run 2023   # ~30 s a season once projections are cached
python3 scripts/research_win_lineup.py run 2024
python3 scripts/research_win_lineup.py run 2025
python3 scripts/research_win_lineup.py run 2026   # computes 2026 W12-14 projections the first time
python3 scripts/research_win_lineup.py report
```
Needs `.cache` (sim_proj.json, matrix_rows_2026_*, the four seasons' Sleeper matchups and league files,
games.csv). Worth re-running at season end with Weeks 14–17, or once the ledger holds every team's
published cards for a season, to replay on our own model.
