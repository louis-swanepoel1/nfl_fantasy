# Backtest 2026: what the board would have said, and what happened

Each week was rebuilt with only what was known before kickoff: earlier games, that week's injury report, the betting lines, and the rosters and FAAB as they stood. Actual points are Sleeper's own stat lines scored with this league's settings (exact to the decimal).

## Lineup decisions (my team)

| Lineup | Points, 10 weeks |
|---|---|
| Board's suggested lineup | 1109.3 |
| What you started | 1122.3 |
| Lineup from Sleeper's projections | 1124.3 |
| Best possible (hindsight) | 1168.5 |

Before the decision matrix the board's lineups scored **953.6** over the same weeks.

The board beat your lineup in 2 weeks, trailed it in 4 weeks and matched it in 4 weeks.

## Projection accuracy (players who played)

Mean absolute error in points (lower is better) and rank correlation (higher is better).

| Pos | Players | Board (matrix) | Old model | Sleeper | Board rank r | Sleeper rank r |
|---|---|---|---|---|---|---|
| DEF | 291 | 4.58 | 4.55 | 4.71 | 0.304 | 0.282 |
| K | 266 | 3.82 | 3.83 | 3.79 | 0.104 | 0.103 |
| QB | 267 | 8.44 | 9.25 | 8.44 | 0.356 | 0.356 |
| RB | 604 | 5.4 | 5.82 | 5.44 | 0.541 | 0.549 |
| TE | 445 | 4.61 | 5.04 | 4.77 | 0.47 | 0.45 |
| WR | 1002 | 5.22 | 5.61 | 5.33 | 0.499 | 0.486 |

### How the matrix was chosen

Designs were compared on 2025 only, then checked untouched on 2026 Weeks 2-10:

| Pos | Design | Matrix MAE | Sleeper MAE | Old model MAE |
|---|---|---|---|---|
| QB | raw_sleeper | 8.032 | 8.09 | 9.351 |
| RB | helped | 5.131 | 5.212 | 5.736 |
| WR | all | 4.959 | 5.058 | 5.384 |
| TE | split | 4.407 | 4.529 | 4.77 |
| K | all | 3.855 | 3.81 | 3.866 |
| DEF | own | 4.642 | 4.748 | 4.609 |

## Why projections missed

| Reason | Players | Total points missed | What could have helped |
|---|---|---|---|
| efficiency / yards | 1215 | 5071.2 | Yards after contact, broken tackles, drops (PFR) and weather were tested; the rest is game-to-game variance |
| touchdowns | 385 | 2877.6 | Mostly luck week to week; red-zone and goal-line share were tested and added little beyond Sleeper's projection |
| role change (target share) | 374 | 2214.2 | Depth-chart moves and teammates returning or leaving (vacated targets): not yet modelled |
| no box score | 77 | 381.4 | Played but got no touches: a role collapse the box score can't show in advance |
| did not play | 45 | 181.0 | Injury report and practice status (now priced in as chance of playing); late news (rule 7: check before lock) |

## Waivers

- Top-5 targets averaged **7.84** points a week over the next three weeks; Sleeper's five highest-projected free agents averaged **8.05**.
- Targets outscored their paired drop 49 of 50 times (the drop was often an injured player, so this flatters us).
- Likely-winning-bid error against the real winning bid: $13.9 on the 20 claims for players we targeted; $7.47 across all 193 winning claims this season, but $23.82 on the 28 bidding wars of $20+ (injury replacements the model can't see coming).
- Kicker/defense streams beat the one on my roster 5 of 6 times.

## Week by week

### Week 2

Lineup: board **78.62**, you started 80.12, best possible 86.12.
The board would have started Jadarian Price (5.0) instead of Ladd McConkey (6.5).
Waiver targets: Jacory Croskey-Merritt (bid $29, likely $26, won for $6, next 3 weeks 6.03/wk); Matthew Golden (bid $19, likely $16, next 3 weeks 14.5/wk); Hunter Henry (bid $10, likely $9, next 3 weeks 6.57/wk).
Biggest misses: Davante Adams 13.51 → 40.5 (role change (target share)); Jaxon Smith-Njigba 18.68 → 45.5 (touchdowns); Josh Allen 22.66 → 46.82 (-); Carolina Panthers 7.45 → 27.0 (-); Matthew Stafford 16.05 → 34.98 (-).

### Week 3

Lineup: board **75.14**, you started 71.94, best possible 75.84.
The board would have started Pat Freiermuth (5.1) instead of Terrance Ferguson (1.9).
Waiver targets: Malik Washington (bid $12, likely $10, won for $15, next 3 weeks 14.58/wk); Tony Pollard (bid $2, likely $1, won for $4, next 3 weeks 10.6/wk); Khalil Shakir (bid $10, likely $8, won for $9, next 3 weeks 9.27/wk).
Biggest misses: Bijan Robinson 19.67 → 41.3 (touchdowns); Brock Purdy 23.13 → 42.28 (-); Jahmyr Gibbs 22.99 → 41.4 (touchdowns); Drake Maye 18.16 → 0.76 (-); Drake London 13.05 → 30.4 (role change (target share)).

### Week 4

Lineup: board **132.16**, you started 132.16, best possible 132.16.
Waiver targets: Kalif Raymond (bid $10, likely $8, next 3 weeks 5.02/wk); Braelon Allen (bid $30, likely $26, won for $32, next 3 weeks 13.23/wk); Jakobi Meyers (bid $12, likely $10, next 3 weeks 8.43/wk).
Defense stream: Baltimore Ravens 8.0 vs yours (Cincinnati Bengals) 5.0.
Biggest misses: Tetairoa McMillan 15.43 → 45.2 (role change (target share)); CeeDee Lamb 17.05 → 41.3 (role change (target share)); Kyren Williams 13.79 → 36.7 (touchdowns); Dohnte Meyers 4.93 → 26.53 (efficiency / yards); Brian Robinson Jr. 5.51 → 25.7 (touchdowns).

### Week 5

Lineup: board **138.36**, you started 140.66, best possible 140.66.
The board would have started Kenyon Sadiq (0.3) instead of Alvin Kamara (2.6).
Waiver targets: Keon Coleman (bid $11, likely $9, next 3 weeks 7.87/wk); Ryan Flournoy (bid $9, likely $8, next 3 weeks 13.67/wk); Tre' Harris (bid $21, likely $18, won for $2, next 3 weeks 1.2/wk).
Biggest misses: Drake Maye 19.26 → 47.46 (-); Jaylen Warren 18.54 → 42.8 (efficiency / yards); Christian Watson 15.5 → 37.3 (touchdowns); Isaiah Likely 10.86 → 32.4 (touchdowns); Kyle Williams 3.84 → 23.83 (efficiency / yards).

### Week 6

Lineup: board **112.0**, you started 128.5, best possible 135.0.
The board would have started Jayden Daniels (21.0), Ladd McConkey (2.7) instead of Caleb Williams (14.5), Germie Bernard (25.7).
Waiver targets: MarShawn Lloyd (bid $6, likely $4, won for $46, next 3 weeks 3.03/wk); Tyler Allgeier (bid $5, likely $3, won for $25, next 3 weeks 17.93/wk); Rachaad White (bid $11, likely $9, next 3 weeks 9.9/wk).
Kicker stream: Dominic Zvada 8.0 vs yours (Jake Bates) 0.0.
Defense stream: Kansas City Chiefs 17.0 vs yours (Philadelphia Eagles) 3.0.
Biggest misses: Tennessee Titans 4.71 → 24.0 (-); Jaylin Noel 7.51 → 26.17 (efficiency / yards); Tre Tucker 10.25 → 28.7 (touchdowns); Trevor Lawrence 18.32 → 35.34 (-); Bijan Robinson 24.3 → 7.3 (efficiency / yards).

### Week 7

Lineup: board **119.32**, you started 119.32, best possible 119.32.
Waiver targets: Keon Coleman (bid $9, likely $7, next 3 weeks 2.03/wk); J.K. Dobbins (bid $16, likely $13, next 3 weeks 4.27/wk); Makai Lemon (bid $6, likely $4, won for $20, next 3 weeks 14.5/wk).
Defense stream: Cleveland Browns 6.0 vs yours (Kansas City Chiefs) 4.0.
Biggest misses: Tampa Bay Buccaneers 5.44 → 30.0 (-); Tony Pollard 13.51 → 36.5 (touchdowns); Mason Taylor 5.59 → 25.2 (touchdowns); Joe Burrow 20.72 → 37.88 (-); Malik Willis 14.34 → 31.02 (-).

### Week 8

Lineup: board **98.68**, you started 98.68, best possible 101.65.
Waiver targets: Brenton Strange (bid $7, likely $6, next 3 weeks 7.2/wk); Deebo Samuel Sr. (bid $3, likely $2, won for $2, next 3 weeks 10.54/wk); Jonah Coleman (bid $10, likely $8, won for $52, next 3 weeks 13.4/wk).
Defense stream: Cincinnati Bengals 7.0 vs yours (Kansas City Chiefs) 0.0.
Biggest misses: Tyler Allgeier 8.57 → 40.1 (efficiency / yards); Joe Burrow 23.44 → 51.48 (-); Emmett Johnson 4.89 → 31.23 (efficiency / yards); Chimere Dike 5.9 → 29.3 (role change (target share)); Adonai Mitchell 5.96 → 28.2 (role change (target share)).

### Week 9

Lineup: board **123.36**, you started 124.56, best possible 126.16.
The board would have started Dallas Goedert (10.0) instead of Seth McGowan (11.2).
Waiver targets: Alvin Kamara (bid $17, likely $14, won for $5, next 3 weeks 10.5/wk); Devin Singletary (bid $1, likely $1, won for $0, next 3 weeks 3.22/wk); Ryan Flournoy (bid $4, likely $3, won for $4, next 3 weeks 9.83/wk).
Biggest misses: C.J. Stroud 16.48 → 50.36 (-); Kayshon Boutte 4.61 → 31.5 (efficiency / yards); Jordan Love 17.18 → 42.18 (-); Matthew Golden 14.46 → 34.4 (efficiency / yards); Tank Dell 3.98 → 23.57 (role change (target share)).

### Week 10

Lineup: board **134.86**, you started 134.86, best possible 134.86.
Waiver targets: Rico Dowdle (bid $8, likely $7, next 3 weeks 6.4/wk); Jordan Mason (bid $8, likely $7, next 3 weeks 5.3/wk); Ryan Flournoy (bid $6, likely $5, won for $22, next 3 weeks 10.6/wk).
Defense stream: Indianapolis Colts 14.0 vs yours (Kansas City Chiefs) 14.0.
Biggest misses: Christian McCaffrey 21.71 → 57.3 (touchdowns); George Pickens 14.1 → 43.5 (touchdowns); Patrick Mahomes 20.95 → 47.42 (-); Jahmyr Gibbs 23.88 → 50.2 (efficiency / yards); Dak Prescott 18.68 → 43.42 (-).

### Week 11

Lineup: board **96.76**, you started 91.46, best possible 116.74.
The board would have started Rome Odunze (8.5) instead of Tyler Warren (3.2).
Waiver targets: Xavier Hutchinson (bid $5, likely $4, won for $0, next 3 weeks 3.3/wk); Zonovan Knight (bid $14, likely $12, next 3 weeks 5.5/wk); Dalton Schultz (bid $5, likely $4, next 3 weeks 2.1/wk).
Biggest misses: Dak Prescott 21.0 → 43.9 (-); Ashton Jeanty 12.09 → 31.9 (efficiency / yards); Jonah Coleman 16.69 → 34.9 (touchdowns); Jack Bech 5.2 → 22.8 (role change (target share)); Kirk Cousins 17.09 → 2.4 (-).
