# Backtest 2026: what the board would have said, and what happened

Each week was rebuilt with only what was known before kickoff: earlier games, that week's injury report, the betting lines, and the rosters and FAAB as they stood. Actual points are Sleeper's own stat lines scored with this league's settings (exact to the decimal).

## Lineup decisions (my team)

| Lineup | Points, 9 weeks |
|---|---|
| Board's suggested lineup | 1012.5 |
| What you started | 1030.8 |
| Lineup from Sleeper's projections | 1016.3 |
| Best possible (hindsight) | 1051.8 |

Before the decision matrix the board's lineups scored **953.6** over the same weeks.

The board beat your lineup in 1 week, trailed it in 4 weeks and matched it in 4 weeks.

## Projection accuracy (players who played)

Mean absolute error in points (lower is better) and rank correlation (higher is better).

| Pos | Players | Board (matrix) | Old model | Sleeper | Board rank r | Sleeper rank r |
|---|---|---|---|---|---|---|
| DEF | 267 | 4.6 | 4.6 | 4.77 | 0.285 | 0.244 |
| K | 241 | 3.8 | 3.81 | 3.76 | 0.167 | 0.123 |
| QB | 243 | 8.51 | 9.27 | 8.51 | 0.362 | 0.362 |
| RB | 562 | 5.39 | 5.85 | 5.45 | 0.553 | 0.555 |
| TE | 395 | 4.89 | 5.18 | 4.89 | 0.427 | 0.427 |
| WR | 959 | 5.18 | 5.56 | 5.26 | 0.51 | 0.5 |

### How the matrix was chosen

Designs were compared on 2025 only, then checked untouched on 2026 Weeks 2-10:

| Pos | Design | Matrix MAE | Sleeper MAE | Old model MAE |
|---|---|---|---|---|
| QB | raw_sleeper | 8.14 | 8.187 | 9.36 |
| RB | helped | 5.149 | 5.227 | 5.756 |
| WR | all | 4.962 | 5.027 | 5.37 |
| TE | raw_sleeper | 4.353 | 4.425 | 4.619 |
| K | raw_model | 3.866 | 3.812 | 3.866 |
| DEF | raw_model | 4.609 | 4.747 | 4.609 |

## Why projections missed

| Reason | Players | Total points missed | What could have helped |
|---|---|---|---|
| efficiency / yards | 1140 | 4825.1 | Yards after contact, broken tackles, drops (PFR) and weather were tested; the rest is game-to-game variance |
| touchdowns | 354 | 2652.6 | Mostly luck week to week; red-zone and goal-line share were tested and added little beyond Sleeper's projection |
| role change (target share) | 346 | 2053.4 | Depth-chart moves and teammates returning or leaving (vacated targets): not yet modelled |
| no box score | 76 | 396.3 | Played but got no touches: a role collapse the box score can't show in advance |
| did not play | 91 | 346.0 | Injury report and practice status (now priced in as chance of playing); late news (rule 7: check before lock) |

## Waivers

- Top-5 targets averaged **8.48** points a week over the next three weeks; Sleeper's five highest-projected free agents averaged **8.65**.
- Targets outscored their paired drop 44 of 45 times (the drop was often an injured player, so this flatters us).
- Likely-winning-bid error against the real winning bid: $13.11 on the 19 claims for players we targeted; $7.47 across all 193 winning claims this season, but $23.82 on the 28 bidding wars of $20+ (injury replacements the model can't see coming).
- Kicker/defense streams beat the one on my roster 5 of 6 times.

## Week by week

### Week 2

Lineup: board **78.62**, you started 80.12, best possible 86.12.
The board would have started Jadarian Price (5.0) instead of Ladd McConkey (6.5).
Waiver targets: Matthew Golden (bid $19, likely $16, next 3 weeks 14.5/wk); Malik Washington (bid $20, likely $18, next 3 weeks 13.51/wk); Hunter Henry (bid $10, likely $9, next 3 weeks 6.57/wk).
Biggest misses: Davante Adams 13.72 → 40.5 (role change (target share)); Jaxon Smith-Njigba 19.43 → 45.5 (touchdowns); Josh Allen 22.66 → 46.82 (-); Carolina Panthers 8.06 → 27.0 (-); Matthew Stafford 16.05 → 34.98 (-).

### Week 3

Lineup: board **75.14**, you started 71.94, best possible 75.84.
The board would have started Pat Freiermuth (5.1) instead of Terrance Ferguson (1.9).
Waiver targets: Hunter Henry (bid $7, likely $6, next 3 weeks 8.7/wk); Khalil Shakir (bid $10, likely $8, won for $9, next 3 weeks 9.27/wk); Tony Pollard (bid $2, likely $1, won for $4, next 3 weeks 10.6/wk).
Biggest misses: Bijan Robinson 19.6 → 41.3 (touchdowns); Brock Purdy 23.13 → 42.28 (-); Jahmyr Gibbs 22.75 → 41.4 (touchdowns); Drake London 12.75 → 30.4 (role change (target share)); Drake Maye 18.16 → 0.76 (-).

### Week 4

Lineup: board **132.16**, you started 132.16, best possible 132.16.
Waiver targets: Kalif Raymond (bid $10, likely $8, next 3 weeks 5.02/wk); Braelon Allen (bid $30, likely $26, won for $32, next 3 weeks 13.23/wk); Antonio Williams (bid $17, likely $14, next 3 weeks 6.44/wk).
Defense stream: Baltimore Ravens 8.0 vs yours (Cincinnati Bengals) 5.0.
Biggest misses: Tetairoa McMillan 15.02 → 45.2 (role change (target share)); CeeDee Lamb 17.98 → 41.3 (role change (target share)); Kyren Williams 13.71 → 36.7 (touchdowns); Dohnte Meyers 5.68 → 26.53 (efficiency / yards); Brian Robinson Jr. 6.06 → 25.7 (touchdowns).

### Week 5

Lineup: board **138.36**, you started 140.66, best possible 140.66.
The board would have started Kenyon Sadiq (0.3) instead of Alvin Kamara (2.6).
Waiver targets: Keon Coleman (bid $11, likely $9, next 3 weeks 7.87/wk); Ryan Flournoy (bid $9, likely $8, next 3 weeks 13.67/wk); Brenton Strange (bid $6, likely $5, won for $20, next 3 weeks 7.73/wk).
Biggest misses: Drake Maye 19.26 → 47.46 (-); Jaylen Warren 18.24 → 42.8 (efficiency / yards); Christian Watson 16.27 → 37.3 (touchdowns); Isaiah Likely 11.83 → 32.4 (touchdowns); Parker Washington 14.18 → 34.13 (touchdowns).

### Week 6

Lineup: board **112.0**, you started 128.5, best possible 135.0.
The board would have started Jayden Daniels (21.0), Ladd McConkey (2.7) instead of Caleb Williams (14.5), Germie Bernard (25.7).
Waiver targets: MarShawn Lloyd (bid $6, likely $4, won for $46, next 3 weeks 3.03/wk); Tyler Allgeier (bid $5, likely $3, won for $25, next 3 weeks 17.93/wk); Brenton Strange (bid $10, likely $8, next 3 weeks 5.97/wk).
Kicker stream: Dominic Zvada 8.0 vs yours (Jake Bates) 0.0.
Defense stream: Kansas City Chiefs 17.0 vs yours (Philadelphia Eagles) 3.0.
Biggest misses: Tre Tucker 10.08 → 28.7 (touchdowns); Tennessee Titans 5.51 → 24.0 (-); Jaylin Noel 8.09 → 26.17 (efficiency / yards); Bijan Robinson 24.61 → 7.3 (efficiency / yards); Tommy Tremble 3.52 → 20.6 (touchdowns).

### Week 7

Lineup: board **119.32**, you started 119.32, best possible 119.32.
Waiver targets: Zonovan Knight (bid $12, likely $10, next 3 weeks 3.37/wk); Keon Coleman (bid $9, likely $7, next 3 weeks 2.03/wk); J.K. Dobbins (bid $16, likely $13, next 3 weeks 4.27/wk).
Defense stream: Cleveland Browns 6.0 vs yours (Kansas City Chiefs) 4.0.
Biggest misses: Tampa Bay Buccaneers 6.41 → 30.0 (-); Tony Pollard 13.45 → 36.5 (touchdowns); Mason Taylor 4.58 → 25.2 (touchdowns); Joe Burrow 20.72 → 37.88 (-); Malik Willis 14.34 → 31.02 (-).

### Week 8

Lineup: board **98.68**, you started 98.68, best possible 101.65.
Waiver targets: Brenton Strange (bid $7, likely $6, next 3 weeks 7.2/wk); Jonah Coleman (bid $10, likely $8, won for $52, next 3 weeks 13.4/wk); Hunter Henry (bid $6, likely $5, next 3 weeks 5.57/wk).
Defense stream: Cincinnati Bengals 7.0 vs yours (Kansas City Chiefs) 0.0.
Biggest misses: Tyler Allgeier 8.82 → 40.1 (efficiency / yards); Joe Burrow 23.44 → 51.48 (-); Emmett Johnson 5.27 → 31.23 (efficiency / yards); Chimere Dike 6.15 → 29.3 (role change (target share)); Adonai Mitchell 5.9 → 28.2 (role change (target share)).

### Week 9

Lineup: board **123.36**, you started 124.56, best possible 126.16.
The board would have started Dallas Goedert (10.0) instead of Seth McGowan (11.2).
Waiver targets: Alvin Kamara (bid $17, likely $14, won for $5, next 3 weeks 12.15/wk); Ryan Flournoy (bid $4, likely $3, won for $4, next 3 weeks 13.7/wk); Devin Singletary (bid $1, likely $1, won for $0, next 3 weeks 3.83/wk).
Biggest misses: C.J. Stroud 16.48 → 50.36 (-); Kayshon Boutte 4.9 → 31.5 (efficiency / yards); Jordan Love 17.18 → 42.18 (-); Corey Kiner 6.68 → 26.43 (efficiency / yards); Tank Dell 4.5 → 23.57 (role change (target share)).

### Week 10

Lineup: board **134.86**, you started 134.86, best possible 134.86.
Waiver targets: Makai Lemon (bid $5, likely $4, next 3 weeks 0/wk); Rico Dowdle (bid $8, likely $7, next 3 weeks 5.4/wk); Chimere Dike (bid $5, likely $4, won for $3, next 3 weeks 14.5/wk).
Defense stream: Indianapolis Colts 14.0 vs yours (Kansas City Chiefs) 14.0.
Biggest misses: Christian McCaffrey 21.52 → 57.3 (touchdowns); George Pickens 14.07 → 43.5 (touchdowns); Patrick Mahomes 20.95 → 47.42 (-); Jahmyr Gibbs 23.96 → 50.2 (efficiency / yards); Dak Prescott 18.68 → 43.42 (-).
