# Scorecard 2026: what the site published, graded

Built 2026-11-30T11:22:10Z by `scripts/grade_ledger.py` from the prediction ledger (git origin/ledger). Actual points: league scoring on Sleeper's weekly stat lines. Bias = actual − published (positive: we ran low). Under = share of those who played who scored under the projection (median target 50% at QB/RB/WR/TE). Coverage = share inside the published 10–90% range (target 80%). SEs are clustered by team-game and withheld with fewer than 5 games.

## How much evidence there is

- The ledger covers week(s) 12 of 2026: it started recording in Week 12, so earlier weeks have no published record.
- It holds only the rostered players on the board: 15 graded player-weeks (7 published by our own model), 1 not graded.
- With one week the warnings' bar (2+ SE over 3+ graded weeks) cannot be reached; no SE exists below 5 team-games in a group. Read every number below as a description, not a test.

## Accuracy by position

| Position | n | MAE | bias ± SE | under | 10–90% coverage | MAE ours / Sleeper (paired n) | ours vs Sleeper |
|---|---|---|---|---|---|---|---|
| QB | 2 | 8.3 | -3.5 (SE n/a) | 50% | 100% | 8.3 / 11.3 (2) | +2.95 pts (+26.1%) |
| RB | 2 | 5.2 | -4.2 (SE n/a) | 50% | 50% | 5.2 / 5.9 (2) | +0.72 pts (+12.3%) |
| WR | 5 | 15.5 | +8.5 (SE n/a) | 60% | 40% | 15.5 / 15.0 (5) | -0.48 pts (-3.2%) |
| TE | 3 | 1.9 | +0.5 (SE n/a) | 33% | 100% | 2.4 / 2.5 (2) | +0.07 pts (+2.8%) |
| K | 1 | 0.4 | +0.4 (SE n/a) | 0% | 100% | 0.4 / 0.6 (1) | +0.17 pts (+29.8%) |
| DEF | 2 | 4.3 | +2.9 (SE n/a) | 50% | 100% | 4.3 / 4.0 (2) | -0.26 pts (-6.3%) |

Overall:

|  | n | MAE | bias ± SE | under | 10–90% coverage | MAE ours / Sleeper (paired n) | ours vs Sleeper |
|---|---|---|---|---|---|---|---|
| All | 15 | 7.9 | +2.4 ± 2.6 | 47% | 73% | 8.4 / 8.8 (14) | +0.34 pts (+3.9%), z 0.6 |
| QB/RB/WR/TE | 12 | 9.2 | +2.4 ± 3.4 | 50% | 67% | 9.9 / 10.4 (11) | +0.46 pts (+4.5%), z 0.6 |

Chance of playing: Brier 0.001 against 0.000 for "everyone plays".

## By week

| Week | n | MAE | bias ± SE | under | 10–90% coverage | MAE ours / Sleeper (paired n) | ours vs Sleeper |
|---|---|---|---|---|---|---|---|
| 12 | 15 | 7.9 | +2.4 ± 2.6 | 47% | 73% | 8.4 / 8.8 (14) | +0.34 pts (+3.9%), z 0.6 |

## Before and after the switch to our own model

Rows split by which model published the frozen number (the switch reached main: QB 11-26 11:59 UTC, RB 11-30 01:50 UTC, WR 11-29 06:37 UTC, TE 11-26 12:22 UTC, K 11-30 01:50 UTC, DEF 11-26 11:59 UTC).

| Position · model | n | MAE | bias ± SE | under | 10–90% coverage | MAE ours / Sleeper (paired n) | ours vs Sleeper |
|---|---|---|---|---|---|---|---|
| QB · own_model | 2 | 8.3 | -3.5 (SE n/a) | 50% | 100% | 8.3 / 11.3 (2) | +2.95 pts (+26.1%) |
| RB · matrix | 2 | 5.2 | -4.2 (SE n/a) | 50% | 50% | 5.2 / 5.9 (2) | +0.72 pts (+12.3%) |
| WR · matrix | 4 | 18.2 | +11.9 (SE n/a) | 50% | 25% | 18.2 / 17.1 (4) | -1.05 pts (-6.1%) |
| WR · own_model | 1 | 4.8 | -4.8 (SE n/a) | 100% | 100% | 4.8 / 6.6 (1) | +1.80 pts (+27.3%) |
| TE · own_model | 3 | 1.9 | +0.5 (SE n/a) | 33% | 100% | 2.4 / 2.5 (2) | +0.07 pts (+2.8%) |
| K · matrix | 1 | 0.4 | +0.4 (SE n/a) | 0% | 100% | 0.4 / 0.6 (1) | +0.17 pts (+29.8%) |
| DEF · matrix | 1 | 7.2 | +7.2 (SE n/a) | 0% | 100% | 7.2 / 5.9 (1) | -1.30 pts (-22.0%) |
| DEF · own_model | 1 | 1.4 | -1.4 (SE n/a) | 100% | 100% | 1.4 / 2.2 (1) | +0.79 pts (+36.1%) |

### The switch's own level shift (same player, same week)

Last number published before the switch reached main against the first after it, both before his kickoff (value if he plays). Other inputs moved too in between (news, lines), so this is an upper bound on what the switch alone did.

| Player | Pos | before | after | change | hours apart |
|---|---|---|---|---|---|
| Caleb Williams | QB | 23.9 | 23.1 | -3% | 0.9 |
| Jayden Daniels | QB | 20.9 | 18.1 | -13% | 0.9 |
| Ladd McConkey | WR | 9.7 | 10.5 | +8% | 0.3 |
| Chig Okonkwo | TE | 9.0 | 8.3 | -8% | 0.4 |
| Tyler Warren | TE | 7.1 | 9.2 | +30% | 0.4 |
| Cleveland Browns | DEF | 8.8 | 8.8 | +0% | 0.9 |
| Tampa Bay Buccaneers | DEF | 7.8 | 7.8 | +0% | 0.9 |

## Players

| Week | Player | Pos | model | published | range | p(play) | actual | Sleeper* |
|---|---|---|---|---|---|---|---|---|
| 12 | Caleb Williams | QB | own | 22.4 | 5.6–38.8 | 0.95 | 27.3 | 21.7 |
| 12 | Jayden Daniels | QB | own | 17.9 | 3.3–32.9 | 0.97 | 6.1 | 23.1 |
| 12 | Chase Brown | RB | matrix | 13.3 | 5.3–26.0 | 1.00 | 4.0 | 14.3 |
| 12 | Travis Etienne Jr. | RB | matrix | 10.9 | 4.0–22.9 | 1.00 | 11.9 | 13.3 |
| 12 | DeVonta Smith | WR | matrix | 12.2 | 0.9–26.1 | 0.92 | 56.0 | 14.6 |
| 12 | George Pickens | WR | matrix | 13.9 | 5.0–28.2 | 1.00 | 11.7 | 15.2 |
| 12 | Ladd McConkey | WR | own | 10.6 | 3.2–23.0 | 1.00 | 5.8 | 12.4 |
| 12 | Rome Odunze | WR | matrix | 12.4 | 4.0–25.2 | 1.00 | 28.7 | 13.3 |
| 12 | Ryan Flournoy | WR | matrix | 10.4 (dropped before kickoff) | 2.5–20.1 | 1.00 | 0.0 | 8.2 |
| 12 | Brenton Strange | TE | own | 10.0 | 3.2–20.1 | 1.00 | 10.8 | – |
| 12 | Chig Okonkwo | TE | own | 8.8 | 2.5–18.5 | 1.00 | 6.8 | 10.4 |
| 12 | Tyler Warren | TE | own | 9.5 | 2.9–19.4 | 1.00 | 12.3 | 10.9 |
| 12 | Jake Bates | K | matrix | 8.6 | 1.5–15.2 | 0.96 | 9.0 | 8.4 |
| 12 | Cleveland Browns | DEF | own | 9.4 (dropped before kickoff) | 1.3–22.9 | 1.00 | 8.0 | 10.2 |
| 12 | Kansas City Chiefs | DEF | matrix | 4.8 (dropped before kickoff) | -1.9–14.3 | 1.00 | 12.0 | 6.1 |

*Sleeper: Sleeper's projection file as fetched after the games, not point-in-time (Sleeper edits it after kickoff: a player later ruled out loses his projection and is left out of the comparison). The ledger records Sleeper's published number from 1 Dec 2026.

Not graded: Tampa Bay Buccaneers (week 12, game not final)

## Decisions

### Week 12

- **Lineup:** owner started 149.3 (Sleeper: 149.30); the board followed at every lock 159.4; the board's lineup at the first lock (2026-11-25T17:16:17Z) 157.3; best possible 167.7. Pending: Tampa Bay Buccaneers.
  - Travis Etienne Jr.: board start, owner bench, scored 11.9
  - Brenton Strange: board start, owner bench, scored 10.8
  - Ladd McConkey: board bench, owner start, scored 5.8
  - Chig Okonkwo: board bench, owner start, scored 6.8
- **Late swaps:** 0 published.
- **Waiver targets:** none published at the first lock.
- **K advice (hold):** kept scored 9.0; 7 of 19 free agents scored more (median 7.0, best Brandon McManus 17.0).
- **DEF advice (hold):** kept scored 8.0; 7 of 17 free agents scored more (median 6.0, best WAS 21.0).
- **Matchup:** published win chance 49%, my mean 122.7 vs 123.7; result win 149.30–115.22 (my side has games pending).

## Findings

- Overall bias +2.4 ± 2.6 over 15 player-weeks; 47% of those who played scored under our number.
- QB/RB/WR/TE (median projections): 50% of 12 scored under (target 50%); 10–90% coverage 67% (target 80%).
- Against Sleeper on the same 14 rows: MAE 8.4 vs 8.8 (+3.9%, z 0.6; Sleeper's file was fetched after the games).
- Rows published by our own model, per position: QB 2, RB 0, WR 1, TE 3, K 0, DEF 1. Too few to judge the switch on outcomes.
- Level shift at the switch (same player): QB -3%, -13%; WR +8%; TE -8%, +30%; DEF +0%, +0%.
- Week 12 lineup: following the board at each lock would have scored +10.1 vs the owner's lineup; best possible was +18.4.
