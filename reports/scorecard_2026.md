# Scorecard 2026: what the site published, graded

Built 2026-12-29T10:06:50Z by `scripts/grade_ledger.py` from the prediction ledger (git origin/ledger). Actual points: league scoring on Sleeper's weekly stat lines. Bias = actual − published (positive: we ran low). Under = share of those who played who scored under the projection (median target 50% at QB/RB/WR/TE). Coverage = share inside the published 10–90% range (target 80%). SEs are clustered by team-game and withheld with fewer than 5 games.

## How much evidence there is

- The ledger covers week(s) 12, 13, 14, 15, 16, 17 of 2026: it started recording in Week 12, so earlier weeks have no published record.
- The sections up to Findings hold only the owner's board: 71 graded player-weeks (24 published by our own model, 39 by the blend), 13 not graded.
- With one week the warnings' bar (2+ SE over 3+ graded weeks) cannot be reached; no SE exists below 5 team-games in a group. Read every number below as a description, not a test.

## Accuracy by position

| Position | n | MAE | bias ± SE | under | 10–90% coverage | MAE ours / Sleeper (paired n) | ours vs Sleeper |
|---|---|---|---|---|---|---|---|
| QB | 9 | 8.4 | -1.0 ± 3.6 | 56% | 89% | 8.4 / 9.9 (9) | +1.57 pts (+15.8%), z 2.0 |
| RB | 13 | 5.9 | +1.7 ± 2.1 | 42% | 77% | 5.9 / 5.1 (13) | -0.76 pts (-14.8%), z -1.5 |
| WR | 28 | 9.7 | +5.3 ± 1.8 | 39% | 72% | 9.7 / 8.9 (28) | -0.80 pts (-9.0%), z -1.8 |
| TE | 9 | 3.9 | +0.1 ± 1.7 | 50% | 100% | 4.3 / 5.1 (8) | +0.82 pts (+16.1%), z 0.8 |
| K | 5 | 2.0 | -0.6 ± 1.3 | 40% | 100% | 2.0 / 2.2 (5) | +0.23 pts (+10.7%), z 1.5 |
| DEF | 7 | 4.9 | +1.0 ± 2.1 | 43% | 86% | 4.9 / 4.8 (7) | -0.13 pts (-2.7%), z -0.2 |

Overall:

|  | n | MAE | bias ± SE | under | 10–90% coverage | MAE ours / Sleeper (paired n) | ours vs Sleeper |
|---|---|---|---|---|---|---|---|
| All | 71 | 7.1 | +2.4 ± 1.1 | 44% | 82% | 7.2 / 7.0 (70) | -0.16 pts (-2.3%), z -0.6 |
| QB/RB/WR/TE | 59 | 7.8 | +2.8 ± 1.3 | 44% | 80% | 7.9 / 7.7 (58) | -0.20 pts (-2.6%), z -0.6 |

Chance of playing: Brier 0.006 against 0.028 for "everyone plays".

## By week

| Week | n | MAE | bias ± SE | under | 10–90% coverage | MAE ours / Sleeper (paired n) | ours vs Sleeper |
|---|---|---|---|---|---|---|---|
| 12 | 16 | 7.9 | +1.7 ± 2.6 | 50% | 69% | 8.4 / 8.8 (15) | +0.44 pts (+5.0%), z 0.8 |
| 13 | 13 | 7.7 | +2.0 ± 3.3 | 42% | 85% | 7.7 / 7.2 (13) | -0.50 pts (-6.9%), z -0.5 |
| 14 | 13 | 5.3 | +1.8 ± 2.1 | 38% | 92% | 5.3 / 5.4 (13) | +0.08 pts (+1.4%), z 0.1 |
| 15 | 14 | 5.9 | +2.5 ± 1.6 | 36% | 93% | 5.9 / 5.7 (14) | -0.15 pts (-2.6%), z -0.3 |
| 16 | 15 | 8.2 | +3.7 ± 2.7 | 50% | 73% | 8.2 / 7.5 (15) | -0.69 pts (-9.2%), z -1.6 |

## Before and after the switch to our own model

Rows split by which model published the frozen number (the switch reached main: QB 11-26 11:59 UTC, RB 11-30 01:50 UTC, WR 11-29 06:37 UTC, TE 11-26 12:22 UTC, K 11-30 01:50 UTC, DEF 11-26 11:59 UTC).

| Position · model | n | MAE | bias ± SE | under | 10–90% coverage | MAE ours / Sleeper (paired n) | ours vs Sleeper |
|---|---|---|---|---|---|---|---|
| QB · own_model | 9 | 8.4 | -1.0 ± 3.6 | 56% | 89% | 8.4 / 9.9 (9) | +1.57 pts (+15.8%), z 2.0 |
| QB · own_model (mean_shift) | 7 | 8.4 | -0.3 ± 4.2 | 57% | 86% | 8.4 / 9.5 (7) | +1.17 pts (+12.3%), z 1.4 |
| RB · matrix | 2 | 5.2 | -4.2 (SE n/a) | 50% | 50% | 5.2 / 5.9 (2) | +0.72 pts (+12.3%) |
| RB · blend | 11 | 6.0 | +2.8 ± 2.2 | 40% | 82% | 6.0 / 5.0 (11) | -1.03 pts (-20.7%), z -2.1 |
| WR · matrix | 4 | 18.2 | +11.9 (SE n/a) | 50% | 25% | 18.2 / 17.1 (4) | -1.05 pts (-6.1%) |
| WR · own_model | 1 | 4.8 | -4.8 (SE n/a) | 100% | 100% | 4.8 / 6.6 (1) | +1.80 pts (+27.3%) |
| WR · blend | 23 | 8.4 | +4.7 ± 1.9 | 35% | 78% | 8.4 / 7.6 (23) | -0.87 pts (-11.4%), z -1.6 |
| TE · own_model | 4 | 2.2 | -0.4 (SE n/a) | 33% | 100% | 2.7 / 4.6 (3) | +1.91 pts (+41.5%) |
| TE · blend | 5 | 5.2 | +0.5 ± 3.0 | 60% | 100% | 5.2 / 5.4 (5) | +0.16 pts (+3.0%), z 0.2 |
| K · matrix | 1 | 0.4 | +0.4 (SE n/a) | 0% | 100% | 0.4 / 0.6 (1) | +0.17 pts (+29.8%) |
| K · own_model | 4 | 2.4 | -0.8 (SE n/a) | 50% | 100% | 2.4 / 2.6 (4) | +0.25 pts (+9.6%) |
| K · own_model (mean_shift) | 4 | 2.4 | -0.8 (SE n/a) | 50% | 100% | 2.4 / 2.6 (4) | +0.25 pts (+9.6%) |
| DEF · matrix | 1 | 7.2 | +7.2 (SE n/a) | 0% | 100% | 7.2 / 5.9 (1) | -1.30 pts (-22.0%) |
| DEF · own_model | 6 | 4.5 | -0.0 ± 2.2 | 50% | 83% | 4.5 / 4.6 (6) | +0.06 pts (+1.4%), z 0.1 |
| DEF · own_model (mean_shift) | 4 | 4.5 | +2.3 (SE n/a) | 25% | 100% | 4.5 / 3.9 (4) | -0.58 pts (-14.7%) |

### The blend against our own model (same rows)

Value if he plays, on rows the blend published that played: the blend's number against own_model's recorded beside it. Difference = own_model's error − the blend's (+ = the blend more accurate); SE clustered by team-game.

| Position | rows | games | blend MAE | own MAE | difference | SE | z |
|---|---|---|---|---|---|---|---|
| RB | 10 | 9 | 6.57 | 6.44 | -0.13 | 0.09 | -1.4 |
| WR | 23 | 20 | 8.26 | 8.43 | +0.17 | 0.27 | 0.6 |
| TE | 5 | 5 | 5.36 | 5.58 | +0.22 | 0.54 | 0.4 |
| all | 38 | 33 | 7.43 | 7.53 | +0.10 | 0.17 | 0.6 |

### The line lean on its own (same rows)

Blend rows that played with a lean weight over 0: the published value if he plays against the blend's median before the lean. Difference = the unleaned error − the leaned (+ = the lean helped); SE clustered by team-game.

| Position | rows | games | leaned MAE | unleaned MAE | difference | SE | z |
|---|---|---|---|---|---|---|---|
| RB | 4 | 4 | 8.03 | 7.54 | -0.48 | – | – |
| WR | 13 | 10 | 8.03 | 7.99 | -0.04 | 0.14 | -0.3 |

### Season guard

Each guarded change's season so far against the same rows without it (z clustered by team-game; negative = it misses by more). It flags below z -2 after 6 graded weeks and only tells: no number changes until the owner says the word. State read from `data/season_guard.json`.

- RB share rule: no graded week of 2026 yet; watching.
- QB hurt-game chance: no graded week of 2026 yet; watching.
- QB own model: no graded week of 2026 yet; watching.
- Teammate-in-doubt mix: season so far z +1.0 after Week 16; watching.
- Later-week line estimate (RB/WR/TE): no graded week of 2026 yet; watching.
- QB scramble-rate prior (qb_rush): no graded week of 2026 yet; watching.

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
| 12 | Tampa Bay Buccaneers | DEF | own | 7.8 | 0.7–19.3 | 1.00 | 0.0 | 9.7 |
| 13 | Caleb Williams | QB | own | 16.2 | 3.1–31.1 | 0.97 | 30.2 | 16.5 |
| 13 | Jayden Daniels | QB | own | 17.1 | 3.9–32.2 | 0.97 | -0.6 | 19.4 |
| 13 | Chase Brown | RB | blend | 12.3 | 3.8–25.0 | 1.00 | 10.3 | 12.3 |
| 13 | Travis Etienne Jr. | RB | blend | 8.5 | 0.9–19.7 | 0.92 | 13.4 | 11.2 |
| 13 | Caleb Douglas | WR | blend | 9.1 | 2.6–20.6 | 1.00 | 11.0 | 8.6 |
| 13 | DeVonta Smith | WR | blend | 8.5 | 0.0–23.1 | 0.63 | 16.0 | 15.8 |
| 13 | George Pickens | WR | blend | 13.4 | 5.2–30.9 | 1.00 | 5.3 | 13.9 |
| 13 | Ladd McConkey | WR | blend | 7.6 | 1.4–18.6 | 1.00 | 17.2 | 12.4 |
| 13 | Rome Odunze | WR | blend | 11.6 | 3.8–23.9 | 1.00 | 33.9 | 12.6 |
| 13 | Brenton Strange | TE | own | 3.3 (dropped before kickoff) | 0.0–13.0 | 0.45 | 0.0 (DNP) | 8.9 |
| 13 | Chig Okonkwo | TE | blend | 7.8 | 0.0–18.8 | 0.92 | 3.2 | 10.4 |
| 13 | Jake Bates | K | own | 8.3 | 1.7–15.2 | 0.96 | 7.0 | 8.5 |
| 13 | Buccaneers | DEF | own | 8.8 | 2.0–19.4 | 1.00 | 12.0 | 10.9 |
| 14 | Caleb Williams | QB | own | 17.9 | 4.3–33.6 | 0.95 | 22.9 | 20.4 |
| 14 | Jayden Daniels | QB | own | 14.4 | 0.9–29.3 | 0.96 | 13.7 | 17.7 |
| 14 | Chase Brown | RB | blend | 11.9 | 3.5–24.5 | 1.00 | 21.0 | 10.3 |
| 14 | Travis Etienne Jr. | RB | blend | 10.3 | 3.2–21.9 | 1.00 | 14.9 | 10.9 |
| 14 | Caleb Douglas | WR | blend | 8.9 | 1.6–18.9 | 1.00 | 12.4 | 9.2 |
| 14 | DeVonta Smith | WR | blend | 13.2 | 0.9–27.9 | 0.92 | 0.0 | 15.3 |
| 14 | Ladd McConkey | WR | blend | 10.7 | 3.3–22.7 | 1.00 | 18.0 | 14.0 |
| 14 | Pat Bryant | WR | blend | 7.7 | 1.6–18.9 | 1.00 | 17.9 | 10.3 |
| 14 | Rome Odunze | WR | blend | 12.0 | 3.4–22.9 | 1.00 | 10.3 | 13.9 |
| 14 | Chig Okonkwo | TE | blend | 8.2 (dropped before kickoff) | 1.6–18.4 | 1.00 | 4.2 | 9.6 |
| 14 | Tyler Warren | TE | blend | 9.5 | 2.6–21.4 | 1.00 | 6.4 | 10.8 |
| 14 | Jake Bates | K | own | 8.7 | 1.4–15.5 | 0.96 | 9.0 | 9.0 |
| 14 | Buccaneers | DEF | own | 6.3 | 0.2–15.3 | 1.00 | 13.0 | 7.3 |
| 15 | Caleb Williams | QB | own | 20.4 | 4.8–36.0 | 0.95 | 29.5 | 18.7 |
| 15 | Jayden Daniels | QB | own | 15.8 (dropped before kickoff) | 2.0–31.2 | 0.95 | 15.8 | 19.6 |
| 15 | Chase Brown | RB | blend | 18.3 | 8.2–31.8 | 1.00 | 11.1 | 17.4 |
| 15 | Josh Williams | RB | blend | 4.8 | 0.2–13.1 | 1.00 | 16.1 | 9.2 |
| 15 | Travis Etienne Jr. | RB | blend | 10.2 | 3.1–21.3 | 1.00 | 14.4 | 11.5 |
| 15 | Caleb Douglas | WR | blend | 8.1 | 0.0–18.7 | 0.92 | 3.6 | 11.1 |
| 15 | DeVonta Smith | WR | blend | 10.8 | 0.0–22.9 | 0.92 | 22.9 | 13.0 |
| 15 | George Pickens | WR | blend | 13.3 | 4.7–28.6 | 1.00 | 15.0 | 14.3 |
| 15 | Ladd McConkey | WR | blend | 11.8 | 3.4–22.9 | 1.00 | 4.3 | 14.3 |
| 15 | Pat Bryant | WR | blend | 9.9 | 2.9–21.4 | 1.00 | 21.4 | 12.0 |
| 15 | Rome Odunze | WR | blend | 12.6 | 3.9–24.6 | 1.00 | 15.2 | 14.2 |
| 15 | Tyler Warren | TE | blend | 9.4 | 2.5–21.2 | 1.00 | 12.5 | 11.8 |
| 15 | Jake Bates | K | own | 8.2 | 1.7–15.1 | 0.96 | 11.0 | 7.7 |
| 15 | Buccaneers | DEF | own | 8.4 | 1.9–18.5 | 1.00 | 4.0 | 10.7 |
| 16 | Caleb Williams | QB | own | 18.4 | 5.0–32.5 | 0.95 | 6.4 | 18.3 |
| 16 | Chase Brown | RB | blend | 0.0 | 0.0–0.0 | 0.00 | 0.0 (DNP) | 0.0 |
| 16 | Jacory Croskey-Merritt | RB | blend | 6.8 | 1.9–17.4 | 1.00 | 21.2 | 8.8 |
| 16 | Josh Williams | RB | blend | 6.5 (dropped before kickoff) | 1.6–16.2 | 1.00 | 4.2 | 2.9 |
| 16 | Travis Etienne Jr. | RB | blend | 13.0 | 5.1–26.0 | 1.00 | 6.7 | 13.0 |
| 16 | Caleb Douglas | WR | blend | 8.2 | 1.0–17.3 | 1.00 | 27.0 | 12.6 |
| 16 | DeVonta Smith | WR | blend | 12.2 | 4.0–23.8 | 0.99 | 7.4 | 12.9 |
| 16 | George Pickens | WR | blend | 13.9 | 5.7–27.8 | 1.00 | 31.3 | 15.5 |
| 16 | Ladd McConkey | WR | blend | 11.5 | 3.4–22.5 | 1.00 | 10.2 | 15.4 |
| 16 | Pat Bryant | WR | blend | 10.1 | 2.8–20.9 | 1.00 | 27.1 | 14.7 |
| 16 | Quentin Johnston | WR | blend | 8.5 (dropped before kickoff) | 2.2–19.7 | 1.00 | 15.4 | 9.0 |
| 16 | Rome Odunze | WR | blend | 11.9 | 3.8–23.4 | 1.00 | 9.6 | 14.2 |
| 16 | Tyler Warren | TE | blend | 10.0 | 2.8–21.9 | 1.00 | 21.3 | 12.1 |
| 16 | Jake Bates | K | own | 9.0 | 2.2–15.5 | 0.99 | 4.0 | 9.6 |
| 16 | Buccaneers | DEF | own | 8.4 | 2.0–18.4 | 1.00 | 12.0 | 9.9 |

*Sleeper: Sleeper's projection file as fetched after the games, not point-in-time (Sleeper edits it after kickoff: a player later ruled out loses his projection and is left out of the comparison). The ledger records Sleeper's published number from 1 Dec 2026.

Not graded: Jake Bates (week 17, game not final); Caleb Williams (week 17, game not final); Rome Odunze (week 17, game not final); Ladd McConkey (week 17, game not final); Pat Bryant (week 17, game not final); Tyler Warren (week 17, game not final); Jacory Croskey-Merritt (week 17, game not final); Caleb Douglas (week 17, game not final); DeVonta Smith (week 17, game not final); Travis Etienne Jr. (week 17, game not final); George Pickens (week 17, game not final); Chase Brown (week 17, game not final); Buccaneers (week 17, game not final)

## Decisions

### Week 12

- **Lineup:** owner started 149.3 (Sleeper: 149.30); the board followed at every lock 159.4; the board's lineup at the first lock (2026-11-25T17:16:17Z) 157.3; best possible 167.7.
  - Travis Etienne Jr.: board start, owner bench, scored 11.9
  - Brenton Strange: board start, owner bench, scored 10.8
  - Ladd McConkey: board bench, owner start, scored 5.8
  - Chig Okonkwo: board bench, owner start, scored 6.8
- **Late swaps:** 0 published.
- **Waiver targets:** none published at the first lock.
- **K advice (hold):** kept scored 9.0; 8 of 20 free agents scored more (median 8.0, best Brandon McManus 17.0).
- **DEF advice (hold):** kept scored 8.0; 6 of 15 free agents scored more (median 6.0, best WAS 21.0).
- **Matchup:** published win chance 49%, my mean 122.7 vs 123.7; result win 149.30–115.22.

### Week 13

- **Lineup:** owner started 107.4 (Sleeper: 107.40); the board followed at every lock 98.1; the board's lineup at the first lock (2026-12-03T21:46:28Z) 104.3; best possible 143.9.
  - Ladd McConkey: board bench, owner start, scored 17.2
  - Travis Etienne Jr.: board bench, owner start, scored 13.4
  - Chase Brown: board start, owner bench, scored 10.3
  - Caleb Douglas: board start, owner bench, scored 11.0
- **Late swaps:** 1 published. Auto-sub Etienne (7.7) for Smith by Sun 20:00. Smith 45% to play, 12.0 healthy; with Etienne 9.6.
- **Waiver targets:** Justice Hill (RB) scored –
- **K advice (hold):** kept scored 7.0; 13 of 18 free agents scored more (median 9.0, best Trey Smack 18.0).
- **DEF advice (hold):** kept scored 12.0; 4 of 15 free agents scored more (median 6.0, best CHI 17.0).
- **Matchup:** published win chance 32%, my mean 112.7 vs 130.1; result win 107.40–63.74.

### Week 14

- **Lineup:** owner started 106.9 (Sleeper: 106.88); the board followed at every lock 115.5; the board's lineup at the first lock (2026-12-10T19:35:30Z) 115.5; best possible 135.5.
  - Caleb Douglas: board bench, owner start, scored 12.4
  - Chase Brown: board start, owner bench, scored 21.0
- **Late swaps:** 1 published. Auto-sub Douglas for Smith by Sun 20:00.
- **Waiver targets:** Rashid Shaheed (WR) scored – vs 8.9 projected
- **K advice (hold):** kept scored 9.0; 10 of 20 free agents scored more (median 10.0, best Jason Sanders 18.0).
- **DEF advice (stream, pivot):** kept scored 13.0; 3 of 16 free agents scored more (median 5.0, best IND 19.0).
- **Matchup:** published win chance 31%, my mean 104.5 vs 123.3; result loss 106.88–111.16.

### Week 15

- **Lineup:** owner started 124.0 (Sleeper: 124.04); the board followed at every lock 124.9; the board's lineup at the first lock (2026-12-18T00:08:55Z) 125.5; best possible 147.7.
  - DeVonta Smith: board start, owner bench, scored 22.9
  - Travis Etienne Jr.: board start, owner bench, scored 14.4
  - Pat Bryant: board bench, owner start, scored 21.4
  - George Pickens: board bench, owner start, scored 15.0
- **Late swaps:** 0 published.
- **Waiver targets:** none published at the first lock.
- **K advice (hold):** kept scored 11.0; 2 of 21 free agents scored more (median 7.0, best Matt Gay 14.0).
- **DEF advice (hold):** kept scored 4.0; 12 of 19 free agents scored more (median 6.0, best DET 17.0).
- **Matchup:** published win chance 47%, my mean 125.3 vs 127.7; result win 124.04–103.54.

### Week 16

- **Lineup:** owner started 128.6 (Sleeper: 128.60); the board followed at every lock 108.9; the board's lineup at the first lock (2026-12-25T00:08:25Z) 98.7; best possible 160.5.
  - DeVonta Smith: board start, owner bench, scored 7.4
  - Pat Bryant: board bench, owner start, scored 27.1
- **Late swaps:** 1 published. Auto-sub Bryant for Brown by Fri 23:30.
- **Waiver targets:** none published at the first lock.
- **K advice (hold):** kept scored 4.0; 13 of 20 free agents scored more (median 8.0, best Tyler Loop 14.0).
- **DEF advice (hold):** kept scored 12.0; 5 of 17 free agents scored more (median 7.0, best CAR 19.0).
- **Matchup:** published win chance 58%, my mean 120.3 vs 113.6; result win 128.60–98.54.

### Week 17

- **Lineup:** owner started 0.0 (Sleeper: 0.00); the board followed at every lock 0.0; the board's lineup at the first lock (2026-12-29T08:45:51Z) 0.0; best possible 0.0. Pending: Buccaneers, Caleb Douglas, Caleb Williams, Chase Brown, DeVonta Smith, George Pickens, Jacory Croskey-Merritt, Jake Bates, Ladd McConkey, Pat Bryant, Rome Odunze, Travis Etienne Jr., Tyler Warren.
  - Ladd McConkey: board bench, owner start, scored 0.0 (pending)
  - DeVonta Smith: board start, owner bench, scored 0.0 (pending)
- **Late swaps:** 0 published.
- **Waiver targets:** none published at the first lock.

## Findings

- Overall bias +2.4 ± 1.1 over 71 player-weeks; 44% of those who played scored under our number.
- WR: bias +5.3 ± 1.8, past the 2 SE bar over 3+ weeks: investigate.
- QB/RB/WR/TE (median projections): 44% of 59 scored under (target 50%); 10–90% coverage 80% (target 80%).
- Against Sleeper on the same 70 rows: MAE 7.2 vs 7.0 (-2.3%, z -0.6; Sleeper's file was fetched after the games).
- Rows published by our own model, per position: QB 9, RB 0, WR 1, TE 4, K 4, DEF 6. Too few to judge the switch on outcomes.
- Level shift at the switch (same player): QB -3%, -13%; WR +8%; TE -8%, +30%; DEF +0%, +0%.
- Week 12 lineup: following the board at each lock would have scored +10.1 vs the owner's lineup; best possible was +18.4.
- Week 13 lineup: following the board at each lock would have scored -9.3 vs the owner's lineup; best possible was +36.5.
- Week 14 lineup: following the board at each lock would have scored +8.6 vs the owner's lineup; best possible was +28.6.
- Week 15 lineup: following the board at each lock would have scored +0.9 vs the owner's lineup; best possible was +23.6.
- Week 16 lineup: following the board at each lock would have scored -19.7 vs the owner's lineup; best possible was +31.9.
- Week 17 lineup: following the board at each lock would have scored +0.0 vs the owner's lineup; best possible was +0.0.

## Every player the boards showed

All 607 graded player-weeks the ledger holds (weeks 12, 13, 14, 15, 16): the owner's board, every other roster, and the free agents any board showed. The tables above are the owner's board only. 205 not graded.

| Roster | n | MAE | bias ± SE | under | 10–90% coverage | MAE ours / Sleeper (paired n) | ours vs Sleeper |
|---|---|---|---|---|---|---|---|
| Owner's roster | 68 | 7.2 | +2.4 ± 1.1 | 42% | 81% | 7.3 / 7.1 (67) | -0.20 pts (-2.8%), z -0.7 |
| Other rosters | 338 | 5.5 | +1.2 ± 0.5 | 44% | 86% | 5.5 / 5.5 (338) | +0.02 pts (+0.4%), z 0.2 |
| Free agents shown | 201 | 3.7 | +0.5 ± 0.3 | 48% | 84% | 3.7 / 3.8 (201) | +0.04 pts (+0.9%), z 0.2 |
| All | 607 | 5.1 | +1.1 ± 0.3 | 45% | 85% | 5.1 / 5.1 (606) | +0.00 pts (+0.0%), z 0.0 |
| QB/RB/WR/TE | 482 | 5.3 | +1.1 ± 0.4 | 47% | 85% | 5.3 / 5.4 (481) | +0.03 pts (+0.5%), z 0.2 |

| Position | n | MAE | bias ± SE | under | 10–90% coverage | MAE ours / Sleeper (paired n) | ours vs Sleeper |
|---|---|---|---|---|---|---|---|
| QB | 58 | 7.9 | +0.3 ± 1.5 | 49% | 83% | 7.9 / 8.3 (58) | +0.41 pts (+5.0%), z 1.7 |
| RB | 144 | 4.4 | +0.6 ± 0.4 | 48% | 88% | 4.4 / 4.3 (144) | -0.08 pts (-1.9%), z -0.3 |
| WR | 201 | 5.9 | +2.1 ± 0.5 | 44% | 83% | 5.9 / 5.7 (201) | -0.18 pts (-3.2%), z -1.0 |
| TE | 79 | 3.7 | +0.1 ± 0.4 | 50% | 89% | 3.7 / 4.2 (78) | +0.47 pts (+11.2%), z 1.9 |
| K | 54 | 3.3 | +0.1 ± 0.6 | 42% | 93% | 3.3 / 3.4 (54) | +0.08 pts (+2.5%), z 0.8 |
| DEF | 71 | 5.0 | +2.0 ± 0.6 | 39% | 80% | 5.0 / 4.8 (71) | -0.23 pts (-4.7%), z -1.1 |
