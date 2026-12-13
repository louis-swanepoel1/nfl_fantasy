# 2026 season review: what we published, graded, and what to fix for 2027

Built 13 Dec 2026 from the prediction ledger (`origin/ledger`). Only entries frozen before each kickoff are graded; nothing is re-run. Actual points are league scoring on Sleeper's weekly stat lines (the cache). Script: `scripts/dev/season_review/review.py --out <json>` prints every table below. It reuses `grade_ledger.player_rows`. Re-run it after Week 17 to cover the rest of the season.

**Read this first: there is very little evidence.** The ledger began recording in Week 12, and it holds only the owner's rostered players (15–17 a week). Week 14's games had not been played when this was built. That leaves **29 graded player-weeks in 19 team-games**: QB 4, RB 4, WR 10, TE 5, K 2, DEF 4.
- `mean_pts` and Sleeper's published line (`sleeper_pts`) were recorded only from 1 Dec, so bias and the point-in-time Sleeper benchmark exist on 14 rows (Week 13 plus one Week 12 DEF).
- No SE is quoted below 5 team-games, and every slice under 10 team-games is marked "noise?".
- Nothing in this report clears 2 SE. Read the tables as a description, not a test.
- Section 5 sizes the 2027 gaps from the published rows where they say anything. Otherwise it uses the rolling-origin research figures in `CLAUDE.md` and `reports/`, labelled **(backtest)**, because they are not published results.

Definitions:
- **MAE ours:** |actual − published median|. The published median is `exp_pts`, the number on the page, priced by the chance of playing.
- **Bias:** mean of actual − `mean_pts`. Positive means we ran low.
- **Sleeper:** the ledger's `sleeper_pts`, else the line Sleeper served before his kickoff (the pregame store, which held none of these players). The after-kickoff file is used only in the one sensitivity table, which is labelled.
- **"Ours better by":** Sleeper's MAE minus ours on the same rows, with a paired SE clustered by team-game.

## 1. Where we missed

### By position (point-in-time Sleeper only)

| Slice | rows (team-games) | MAE ours | bias = actual − mean ± SE | MAE ours / Sleeper (paired n) | ours better by (pts, %) |
|---|---|---|---|---|---|
| QB | 4 (4 g) noise? | 12.1 | -2.8 (SE n/a) (n 2) | 15.8 / 16.8 (2) | +1.00 (+6%), SE n/a |
| RB | 4 (3 g) noise? | 4.3 | -0.5 (SE n/a) (n 2) | 3.5 / 2.1 (2) | -1.35 (-64%), SE n/a |
| WR | 10 (8 g) noise? | 12.7 | +3.7 ± 5.2 (n 5) | 9.9 / 7.5 (5) | -2.42 (-32%), SE 1.56, z -1.6 |
| TE | 5 (5 g) noise? | 2.7 | -7.9 (SE n/a) (n 2) | 3.9 / 8.1 (2) | +4.10 (+51%), SE n/a |
| K | 2 (2 g) noise? | 0.9 | -1.6 (SE n/a) (n 1) | 1.3 / 1.5 (1) | +0.20 (+13%), SE n/a |
| DEF | 4 (4 g) noise? | 4.9 | -3.5 (SE n/a) (n 2) | 5.5 / 5.4 (2) | -0.10 (-2%), SE n/a |
| QB/RB/WR/TE | 23 (15 g) | 9.0 | -0.4 ± 3.7 (n 11) | 8.7 / 8.3 (11) | -0.42 (-5%), SE 1.14, z -0.4 |
| All | 29 (19 g) | 7.8 | -0.9 ± 3.0 (n 14) | 7.7 / 7.4 (14) | -0.33 (-4%), SE 0.95, z -0.3 |

### Sensitivity: Week 12 Sleeper from its cached file (fetched 30 Nov, after the games; NOT point-in-time)

| Slice | rows | MAE ours / Sleeper (paired n) | ours better by |
|---|---|---|---|
| QB | 4 | 12.1 / 14.1 (4) | +1.97 (+14%), SE n/a |
| RB | 4 | 4.3 / 4.0 (4) | -0.31 (-8%), SE n/a |
| WR | 10 (8 g) | 12.7 / 11.2 (10) | -1.45 (-13%), SE 0.86, z -1.7 |
| TE | 5 | 3.2 / 5.3 (4) | +2.09 (+40%), SE n/a |
| K | 2 | 0.9 / 1.0 (2) | +0.18 (+18%), SE n/a |
| DEF | 4 | 4.9 / 4.7 (4) | -0.18 (-4%), SE n/a |
| QB/RB/WR/TE | 23 (15 g) | 9.3 / 9.3 (22) | +0.02 (+0%), SE 0.65, z 0.0 |

**What this shows:**
- Overall we are level with Sleeper (−4% to 0%, z −0.3 to 0.0).
- **WR is the only position with an SE, and it trails Sleeper by 13–32% (z −1.6 / −1.7).** That is short of 2 SE, so it may be noise.
  - About 1.5 of the 2.4 points come from one row, DeVonta Smith in Week 13. Our 8.5 was priced at 63% to play; he played and scored 16.0, while Sleeper's 15.8 is not priced for the chance of playing.
  - On value if he plays (`healthy_pts`), WR is 8.9 against Sleeper's 7.5 on the same 5 rows.
- TE's lead is mostly Brenton Strange in Week 13 (Questionable after a concussion; we had 45% to play and 3.3, and he sat). QB's lead is Jayden Daniels in Week 12, where Sleeper had 23.1 and he scored 6.1.

### By role (weekly expert rank within position at publish: top 12; starter range = 13–36 RB/WR, 13–24 QB/TE; backup beyond)

| Slice | rows (team-games) | MAE ours | bias ± SE | MAE ours / Sleeper (n) | ours better by |
|---|---|---|---|---|---|
| top 12 | 7 (5 g) noise? | 9.6 | -2.8 (SE n/a) (n 4) | 10.9 / 10.3 (4) | -0.68 (-7%), SE n/a |
| starter range | 10 (9 g) noise? | 6.0 | +1.2 ± 3.3 (n 6) | 8.4 / 8.0 (6) | -0.40 (-5%), SE 1.38, z -0.3 |
| backup | 1 (1 g) noise? | 1.9 | +0.1 (n 1) | 1.9 / 2.4 (1) | +0.50 |
| role unknown | 5 (2 g) noise? | 15.5 | – | – | – |
| K/DEF | 6 (6 g) noise? | 3.6 | -2.9 (SE n/a) (n 3) | 4.1 / 4.1 (3) | -0.00 |

"Role unknown" covers Week 12's Thanksgiving games. The ledger's signals begin with the 27 Nov scrape, which is dated on the game day, so the rank those builds used can't be seen. **The owner's roster has almost no backups**, so the RB-backup gap (the largest open gap in the backtests) can't be checked here at all.

### By week

| Week | rows (team-games) | MAE ours | bias ± SE | MAE ours / Sleeper (n) | ours better by |
|---|---|---|---|---|---|
| 12 | 16 (10 g) | 7.9 | -8.8 (n 1) | 7.8 / 9.7 (1) | +1.90 (one DEF row) |
| 13 | 13 (9 g) noise? | 7.7 | -0.3 ± 3.2 (n 13) | 7.7 / 7.2 (13) | -0.50 (-7%), SE 1.02, z -0.5 |
| 14 | pending | – | – | – | – |

### By event

| Slice | rows (team-games) | MAE ours | bias ± SE | MAE ours / Sleeper (n) | ours better by |
|---|---|---|---|---|---|
| QB change known before kickoff (team's last main passer ≠ the one before) | 1 (1 g) noise? | 9.6 | +7.9 (n 1) | 9.6 / 4.8 (1) | -4.80 |
| QB change in or for this game (this game's main passer ≠ last game's) | 6 (5 g) noise? | 7.4 | -3.8 (SE n/a) (n 4) | 9.2 / 8.6 (4) | -0.65 (-8%), SE n/a |
| A teammate out or in doubt (`Injuries around him` / `mate_doubt`) | 16 (13 g) | 9.1 | -1.7 ± 3.3 (n 10) | 8.2 / 7.8 (10) | -0.43 (-6%), SE 1.25, z -0.3 |
| Returner (missed his team's last game) | 0 | – | – | – | – |
| New team this season | 0 | – | – | – | – |
| Questionable/Doubtful listed | 2 (2 g) noise? | 5.4 | -3.7 (n 2) | 5.4 / 4.5 (2) | -0.85 (-19%), SE n/a |
| Hurt in the last game (listed after playing it) | 2 (2 g) noise? | 5.4 | -3.7 (n 2) | 5.4 / 4.5 (2) | -0.85 (-19%), SE n/a |
| No event | 12 (10 g) | 6.6 | +1.1 (n 4) | 6.6 / 6.5 (4) | -0.08 (-1%), SE n/a |

The two Questionable rows are Smith (played) and Strange (sat): one each way. The six "in or for this game" QB-change rows are the Chargers in Weeks 12–13 (backup, then the starter back), Washington in Week 13 (Daniels left after 9 snaps), Indianapolis in Week 12 and New Orleans in Week 13. Returners and new teams aren't in the sample.

### By game script (team implied total, from the factor or the game-script line; DEF uses the opponent's total)

| Slice | rows (team-games) | MAE ours | bias ± SE | MAE ours / Sleeper (n) | ours better by |
|---|---|---|---|---|---|
| implied < 21 | 8 (7 g) noise? | 9.8 | +0.7 (n 5) | 5.5 / 4.0 (5) | -1.44 (-36%), SE n/a |
| 21–24.9 | 9 (6 g) noise? | 10.1 | -1.8 ± 5.4 (n 8) | 9.9 / 10.2 (8) | +0.30 (+3%), SE 1.31, z 0.2 |
| 25+ | 6 (4 g) noise? | 6.0 | -1.6 (n 1) | 1.3 / 1.5 (1) | +0.20 |
| underdog by 3+ | 8 (8 g) noise? | 9.9 | -1.9 ± 3.6 (n 5) | 5.6 / 5.4 (5) | -0.18 (-3%), SE 1.76, z -0.1 |
| within 3 | 2 (1 g) noise? | 10.6 | – | – | – |
| favoured by 3+ | 10 (7 g) noise? | 9.3 | +1.0 (n 6) | 11.3 / 10.7 (6) | -0.62 (-6%), SE n/a |

There is no pattern by script. The largest misses (section 2) sit in every bucket.

### By build timing (same player-week, both versions published before kickoff, from the ledger's git history)

| Comparison | rows (team-games) | MAE earlier | MAE final | final better by | SE | z |
|---|---|---|---|---|---|---|
| latest version 48h+ before kickoff (midweek) vs final | 22 (16 g) | 6.85 | 6.75 | +0.10 | 0.33 | 0.3 |
| RB/WR/TE with a weekly expert rank at publish vs none | 15 vs 4 rows | 5.7 vs 18.2 | – | – | – | (no-rank rows are Week 12 Thanksgiving: Smith 56, Odunze 28.7) |

The median player-week went through 36 published versions (up to 60). On these rows the final number beat the midweek one by 0.10 points (z 0.3), which is no measurable gain from the late builds.

### By model (the ledger's `own_model` field: `blend`, own base, matrix before each switch)

| Slice | rows (team-games) | MAE ours | bias ± SE | MAE ours / Sleeper (n) | ours better by |
|---|---|---|---|---|---|
| QB · own (base) | 4 (4 g) noise? | 12.1 | -2.8 (n 2) | 15.8 / 16.8 (2) | +1.00 (+6%) |
| RB · matrix | 2 (1 g) noise? | 5.2 | – | – | – |
| RB · blend | 2 (2 g) noise? | 3.5 | -0.5 (n 2) | 3.5 / 2.1 (2) | -1.35 |
| WR · matrix | 4 (2 g) noise? | 18.2 | – | – | – |
| WR · own (base) | 1 (1 g) noise? | 4.8 | – | – | – |
| WR · blend | 5 (5 g) noise? | 9.9 | +3.7 ± 5.2 (n 5) | 9.9 / 7.5 (5) | -2.42 (-32%), SE 1.56, z -1.6 |
| TE · own (base) | 4 (4 g) noise? | 2.2 | -8.9 (n 1) | 3.3 / 8.9 (1) | +5.60 |
| TE · blend | 1 (1 g) noise? | 4.6 | -7.0 (n 1) | 4.6 / 7.2 (1) | +2.60 |
| K · matrix / own | 1 / 1 | 0.4 / 1.3 | – | 1.3 / 1.5 (1) | +0.20 |
| DEF · matrix / own (base) | 1 / 3 | 7.2 / 4.1 | -3.5 (n 2) | 5.5 / 5.4 (2) | -0.10 |

**Blend against own base on the same rows** (value if he plays, 8 rows that played, from `grade_ledger`): blend MAE 7.00, own 7.07, difference +0.07 (SE 0.61), which is level.
- The blend moved single rows a lot. McConkey in Week 13 went 9.5 → 7.6, and he scored 17.2. Odunze in Week 13 went 9.6 → 11.6, and he scored 33.9.

## 2. Every skill-position miss, with what we knew before kickoff

There are fewer than 20 graded rows at every position, so every row is listed, largest miss first. "Line" is the stat line; "knew" is the ledger entry: p(play), status, expert rank, adjustments.

| Pos | Wk | Player | pub | Sleeper | actual | Line | What we knew | Likely reason |
|---|---|---|---|---|---|---|---|---|
| QB | 13 | Jayden Daniels | 17.1 | 19.4 | −0.6 | 9 of 53 snaps, 4 att | healthy, p 0.97, weekly rank 3 | **In-game injury** (left early). Not knowable. |
| QB | 13 | Caleb Williams | 16.2 | 16.5 | 30.2 | 34 att, 234 yds, 3 TD | healthy, rank 6 | Noise: TD rate. Sleeper level with us. |
| QB | 12 | Jayden Daniels | 17.9 | (23.1 file) | 6.1 | 30 att, 160 yds, 1 INT | favoured by 6.5, total 42.5 | Noise: a poor game. We were 5 points nearer than Sleeper. |
| QB | 12 | Caleb Williams | 22.4 | (21.7) | 27.3 | 44 att, 345 yds, 2 TD | shootout total 56.5 (+2.8 script) | Script read right; residual noise. |
| RB | 12 | Chase Brown | 13.3 | (14.3) | 4.0 | 12 car 27 yds, 2 tgt, 59% snaps | healthy, rank 11 | Noise: efficiency and no TD. `research_running_miss.md` finds no lasting miss. |
| RB | 13 | Travis Etienne Jr. | 8.5 | 11.2 | 13.4 | 17 car 118 yds, 40% snaps | p 0.92, rank 26, teammate out (+0.6) | Efficiency on low snaps; the p(play) discount took 0.7. |
| RB | 13 | Chase Brown | 12.3 | 12.3 | 10.3 | 4 car, 5 tgt | rank 19 | Small: committee usage. |
| RB | 12 | Travis Etienne Jr. | 10.9 | (13.3) | 11.9 | 15 car, 5 rec | rank 29 | Small. |
| WR | 12 | DeVonta Smith | 12.2 | (14.6) | 56.0 | 14 tgt, 11 rec, 200 yds, 2 TD | p 0.92, underdog by 8.5, total 49.5 (script +0.1) | Spike. A pass-heavy underdog script was priced at only +0.1, but one game is noise. |
| WR | 13 | Rome Odunze | 11.6 | 12.6 | 33.9 | 7 tgt, 129 yds, 2 TD | rank 24, Loveland out (+0.7) | Noise: TDs and big plays. |
| WR | 12 | Rome Odunze | 12.4 | (13.3) | 28.7 | 9 tgt, 87 yds, 2 TD | shootout total 56.5 | Noise: TDs. |
| WR | 12 | Ryan Flournoy | 10.4 | (8.2) | 0.0 | 55 of 77 snaps, 0 catches | depth WR on a team favoured by 8.5 | We were 2.2 over Sleeper on a depth receiver; he was dropped before kickoff. **Role/backup level.** |
| WR | 13 | Ladd McConkey | 7.6 | 12.4 | 17.2 | 9 tgt, 112 yds | rank 28; the Chargers' starting QB back after a backup start; blend took 1.9 off own base | **QB return under-priced**: recent form came from the backup-QB game. Sleeper 4.8 nearer. |
| WR | 13 | George Pickens | 13.4 | 13.9 | 5.3 | 5 tgt, 23 yds | rank 13, shootout total 51.5, underdog by 6 | Noise: volume didn't come. Our mean (16.7) was 2.8 over Sleeper. |
| WR | 13 | DeVonta Smith | 8.5 | 15.8 | 16.0 | 8 tgt, 60 yds, 1 TD | Questionable (back, listed after Week 12), p 0.63 | **Chance-of-playing discount on a player who played**: value if he plays was 13.4. |
| WR | 12 | Ladd McConkey | 10.6 | (12.4) | 5.8 | 6 tgt, 2 rec | Chargers on a backup QB | Backup-QB game. We were nearer than Sleeper. |
| WR | 12 | George Pickens | 13.9 | (15.2) | 11.7 | 9 tgt, 67 yds | favoured by 8.5 | Small. |
| WR | 13 | Caleb Douglas | 9.1 | 8.6 | 11.0 | 6 tgt, 70 yds | rank 36 | Small. |
| TE | 13 | Chig Okonkwo | 7.8 | 10.4 | 3.2 | 6 tgt, 2 rec, 12 yds | rank 8 | **His QB left after 9 snaps** (Daniels). Not knowable. |
| TE | 13 | Brenton Strange | 3.3 | 8.9 | 0.0 (sat) | – | Questionable after a Week 12 concussion, p 0.45 | Correct direction: the hurt rule worked. |
| TE | 12 | Tyler Warren | 9.5 | (10.9) | 12.3 | 9 tgt, 63 yds | rank 15 | Small. |
| TE | 12 | Chig Okonkwo | 8.8 | (10.4) | 6.8 | 7 tgt, 28 yds | rank 9 | Small. |
| TE | 12 | Brenton Strange | 10.0 | – | 10.8 | 5 tgt, 58 yds | teammate out (+1.3) | Small. |

**Tally of the 10 largest skill misses:**
- 5 noise (TD and efficiency spikes or duds).
- 2 in-game QB injury (one game, both Washington rows).
- 1 chance of playing (Smith priced at 63% who played).
- 1 QB return (McConkey).
- 1 depth-receiver level (Flournoy).
- No miss traces to game script or matchup.

## 3. Decisions for the owner's team (roster 11)

| Week | Owner started | Board followed at each lock | Board at first lock | Best possible | H2H | Median game | Did the board's advice change a result? |
|---|---|---|---|---|---|---|---|
| 12 | 149.3 | 159.4 (+10.1) | 157.3 | 167.7 | won 149.3–115.2 | won (2nd of 12; 6th-best other 128.8) | No: won both games either way. |
| 13 | 107.4 | 98.1 (−9.3) | 104.3 | 143.9 | won 107.4–63.7 | **lost by 1.06** (7th; 6th-best other 108.46) | **Yes, one win point.** The board's QB call (shared with the owner) lost the median game; the owner's own overrides were +9.3 better than the board's. |
| 14 | pending | | | | | | |

**The calls, worst first:**
1. **Week 13, QB: start Daniels (17.6) over Williams (16.7).** The board and Sleeper (19.4 v 16.5) agreed, and it was published as a close call. Daniels left after 9 snaps (−0.6); Williams scored 30.2. That is a 30.8-point swing, **and it cost the median-game win point** (short by 1.06). Ex ante it was a coin flip between two healthy starters, so the cause is an in-game injury, not a model error. Lesson for the page: a close call between two healthy QBs is a coin flip, and the copy should say so rather than name one firmly (section 5, item 8).
2. **Week 13, FLEX/WR: board benched McConkey (7.6, scored 17.2) and Etienne (8.5, scored 13.4) for Brown (10.3) and Douglas (11.0).** The owner overrode and gained 9.3. Both benched players were priced under Sleeper by 4.8 and 2.7: McConkey by the blend's −1.9 and the QB return (section 2), Etienne by the 92% chance of playing.
3. **Week 12, TE/FLEX: board started Strange and Etienne over Okonkwo and McConkey.** The board was right by 10.1; the owner didn't follow. No result changed.
4. **Week 12, DEF: board said keep Cleveland** (scored 8). The owner started Tampa Bay, which scored 0 (an 8-point cost, no result changed). The ledger shows Tampa Bay's entry as unfrozen ("dropped before kickoff") because no build ran between 17:40 UTC and the Monday-night kickoff. That label is a grading artefact (section 5, item 6).
5. **Waivers:**
   - Week 13's only target was Justice Hill ($0, drop Douglas, +0.5 a week rest of season). Sleeper holds no Baltimore stat lines for Week 13 (a bye or unpublished; Hill scored 0), and Douglas scored 11.0. It wasn't followed and was too small to matter.
   - Week 14: Shaheed for Pat Bryant, pending.
   - K/DEF "hold" advice: in Week 12, 8 of 20 free-agent kickers and 8 of 17 defenses outscored ours. In Week 13, 13 of 18 kickers and 4 of 16 defenses did. That is two weeks of one-week K/DEF variance, too few to grade.
6. **Late swaps:** Week 13's one auto-sub plan (Etienne for Smith) wasn't needed (Smith played).

Over two graded weeks, following the board at every lock would have scored +0.8 points in total against the owner's lineups (+10.1, −9.3). No head-to-head result would have changed. The one result that turned on a call (Week 13's median game) turned on a QB injury after kickoff.

## 4. Calibration

| Range | rows | inside | below | above | target |
|---|---|---|---|---|---|
| QB/RB/WR/TE 10–90% | 22 | 73% | 14% | 14% | 80 / 10 / 10 |
| QB/RB/WR/TE 25–75% | 10 | 30% | 30% | 40% | 50 / 25 / 25 |
| K/DEF 10–90% | 6 | 83% | 17% | 0% | 80 / 10 / 10 |
| All 10–90% | 28 | 75% | 14% | 11% | 80 / 10 / 10 |

- **Under the published median:** 45% of 22 skill players who played (target 50%; SE about 11 points).
- **10–90% coverage:** 73% (SE about 9 points). Consistent with 80%. The misses are on both sides.
- **25–75%:** 30% of only 10 rows (the quartiles were recorded from Week 13). Noise?

**Chance of playing:**

| p(play) | rows | mean p | played | Brier | "everyone plays" |
|---|---|---|---|---|---|
| p = 1 | 18 | 1.00 | 18 | 0.000 | 0.000 |
| 0.9 ≤ p < 1 | 9 | 0.95 | 9 | 0.003 | 0.000 |
| p < 0.9 | 2 | 0.54 | 1 | 0.169 | 0.500 |
| All | 29 | 0.95 | 28 | 0.013 | 0.034 |

The two in-doubt rows went one each way (Smith 0.63 played; Strange 0.45 sat). Brier is 0.013 against 0.034 for "everyone plays". One sat and 28 played, so this says almost nothing.

**Win probability (owner's matchups, first-lock publish):**

| Week | win % | beat-median % | means (mine / theirs) | result | points (mine / theirs) | league median |
|---|---|---|---|---|---|---|
| 12 | 49% | 53% | 122.7 / 123.7 | win, beat median | 149.3 / 115.2 | 130.4 |
| 13 | 32% | 45% | 112.7 / 130.1 | win, missed median by 1.06 | 107.4 / 63.7 | 107.9 |
| 14 | 31% | 37% | 104.5 / 123.3 | pending | | |

Two outcomes can't test calibration. The Week 13 opponent scored 63.7 against a projected 130.1 (a 66-point miss on one team). The ledger records only the owner's matchup, so the other 5 matchups a week, which the league-odds simulation also projects, go ungraded.

## 5. What to work on for 2027, ranked

The ranking weighs the size of the gap against how well the data supports it. **R** = model research, tested by the adoption rules (rolling origin, 2-SE or sound path). **D** = display, rule or infrastructure fix.

| # | Item | Type | Gap it targets | Evidence | New data? |
|---|---|---|---|---|---|
| 1 | **Widen the ledger from Week 1: every rostered player on all 12 boards, plus the free agents shown on Waivers, with `mean_pts`, `sleeper_pts`, p10/p25/p75/p90, role inputs and every team's matchup odds.** Grade it weekly with this script. | D | The whole review rests on 29 rows. A full season of all 12 boards is about 12 × 15 × 17 ≈ 3,000 rows a season (about 100×), enough for 2-SE splits by position, role and event. | This report: no question in the brief clears 2 SE, and backups, returners and new teams have 0–1 rows. | No (the boards already compute it; ledger size only) |
| 2 | **WR published rows trail Sleeper.** Check on the widened ledger first. If it holds, research the information gap where Sleeper is 3+ above us (role news, depth changes). | R | −1.45 to −2.42 pts a row (−13% to −32%, z −1.6/−1.7, 5–10 rows; noise?). (Backtest:) only 36–41% score under our median where Sleeper is 3+ above, at WR, RB and TE alike (`te_totals.md`). | Published: section 1. Backtest: `CLAUDE.md` (the gap is information we lack). | Partly: `news_text` signals are recorded from 1 Dec. The first test is about 24 recorded weeks out (end of 2027). |
| 3 | **The chance-of-playing discount on the published median.** Test whether the page and the ledger should grade and show a Questionable player's value if he plays beside the priced median, and whether p(play) for Questionable-after-a-game players is too low. | R (the p(play) fit); D (showing both numbers, rule 4 already asks for it) | Smith in Week 13 alone cost 7.5 points (the WR gap above is 1.5 of 2.4). (Backtest:) the hurt-pending chance was adopted on calibration but is −21.8% on absolute error at QB (`BACKLOG.md` §3). | Section 2; backlog line on the hurt round. | No (ledger statuses from 1 Dec) |
| 4 | **Receivers when the starting QB returns** (form built in backup-QB games). A point-in-time trigger: his team's expected starter differs from the passer in his last N games. Test on all eligible player-weeks. | R | McConkey in Week 13: −9.6 points, 4.8 worse than Sleeper. One row only; size unknown until tested. | Section 2. The earlier Herbert → McConkey case in `CLAUDE.md` concerned the QB-change mechanism the other way. | No |
| 5 | **Weekly expert rank age** on early-week and Thursday games, and on Monday boards: the "weekly" rank is last week's until the new scrape. Add rank age as an input, or drop the stale weekly rank. | R | (Backtest:) weekly ranks gave RB +1.5%, WR +1.3%, TE +0.9%, and the week's-first-kickoff version is "much weaker" (`research_2026_11_29.md`). A just-hurt player's Monday level is 7.57 against 5.44 scored (`BACKLOG.md` §3). | Section 1, "role unknown" rows. Backlog item "rank input that knows its age". | No |
| 6 | **Grading fixes:** (a) a player started after the last pre-kickoff build is marked "dropped before kickoff" (Tampa Bay, Week 12). Freeze from the last build before kickoff, not only at it. (b) Keep Sleeper's pregame line for every ledger player: Week 12's store held none, and only an after-kickoff file was left. | D | 15 of 29 rows have no point-in-time Sleeper line. One DEF start is mislabelled. | Section 3 item 4; section 1 definitions. | No |
| 7 | **RB backups and role news** (the open RB gap). The owner's ledger can't see it (1 backup row). Keep the research line and grade it on the widened ledger. | R | (Backtest:) RB −0.63% against the matrix pooled; the backup-gap target is 2.8% at 2 SE (`CLAUDE.md`, `research_rb_2026_12.md`). | Backtest only. | Partly (news_text, recorded) |
| 8 | **Close calls between two healthy starters:** say "coin flip" when the gap is inside the noise, show both ranges, and grade every published start/sit call league-wide (the widened ledger). | D | Week 13: a 0.9-point QB call decided the median-game win point (−30.8 swing on an in-game injury). | Section 3 item 1. | No |
| 9 | **Build cadence.** Midweek and final numbers were level (+0.10, SE 0.33, 22 rows). Measure the team-news builds' gain on the widened ledger before spending more Actions minutes on them. Keep them for inactives, which this sample can't test. | D (ops) | On these rows there is no measurable accuracy gain from 36 versions a player-week. | Section 1, build timing. | No |
| 10 | **Upside tails / TD spikes** (Smith 56, Odunze 33.9 and 28.7): above-p90 is 14% against 10%. | R | (Backtest:) the big-season over-performers' late residual is 5.5, mostly unexplained (`CLAUDE.md`). Published: 3 of 22 rows above p90 (noise?). | Section 4. | Probably (route data is dormant until nflverse publishes 2026 participation) |
| 11 | **Matchup win probability:** grade it on all 6 matchups a week (league odds), not one. | D | Two outcomes this season. | Section 4. | No |

Not on the list, because nothing here points to it:
- Game script and matchup (no miss traced to them; consistent with the 30 Nov finding that the lines already price the opponent).
- K and DEF level (4 and 2 point-in-time rows, level with Sleeper).
- The blend against own base (level, +0.07, SE 0.61).

## Notes

- **Rows graded:** QB/RB/WR/TE/K/DEF players on the owner's roster in Weeks 12–13. That includes a player dropped before kickoff (Flournoy, Week 12 DEFs) whose last published number stands. IR rows with no chance of playing are left out, as in `grade_ledger`.
- **Event definitions** (point-in-time where marked):
  - QB change before kickoff: the team's main passer (most attempts) in its last game differs from the game before. Point-in-time.
  - "In or for this game": this game's main passer differs from last game's. Not point-in-time; it includes in-game injuries.
  - Teammate out: the published "Injuries around him" adjustment or `mate_doubt` factor.
  - Returner: no stat line in his team's last game.
  - Q/D: Sleeper's status recorded before publish, or the week's nflverse report.
  - Hurt in the last game: played his team's last game, absent from that week's report, now listed.
- **Role** comes from the weekly FantasyPros rank in the ledger's signals: the latest scrape first seen before publish and dated before the game.
