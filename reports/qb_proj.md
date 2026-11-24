# Our own QB projection (component model)

**Goal:** an own QB projection, with no Sleeper input, that closes the gap to Sleeper. The current "own" design (recent average plus factors) is about 6–10% behind Sleeper on 2026.

**Result:**
- **Against the current "own" design:** the component projection is 6.8% more accurate on the 2025 selection season (4.2 SE). On the untouched 2026 confirmation it is 4.5% more accurate (1.9 SE): the same direction and a similar size, but just short of the 2 SE bar.
- **Against Sleeper:** it is still 3.7% behind on 2025 and 4.8% behind on 2026, over all QB rows. On the expected starters only, it is level with Sleeper (+1.0% on 2025, −1.2% on 2026, both under 1 SE).
- **What remains:** almost all of the remaining gap is backups and surprise starts (e.g. Brissett for a questionable Murray). Sleeper knows about those from news that this app doesn't read (rule 7).
- **Beside Sleeper:** it adds no measurable information.

Code: `scripts/qb_proj.py` (runtime, stdlib) and `scripts/qb_proj_eval.py` (offline, numpy). Tests: `tests/test_qb_proj.py`. Numbers: `reports/qb_proj.json`. To rerun: `python scripts/qb_proj_eval.py` (about 35 seconds on cached data).

## Method (all point-in-time)

`qb_projection(U, season, week)` projects each expected starter, using `qb_context`'s depth chart before kickoff and the injury report. `qb_value(U, season, week, gsis, team)` projects any QB on a team: a backup gets the share of a full game that backups who got into games have actually scored. Each part of the line is projected separately and scored with the league's `scoring_settings` (6-point passing TDs, −1 per sack, −4 per pick-six, 40+ and 50+ TD bonuses, 40+ completions and runs, 400-yard bonus).

- **Dropbacks.** A regression refitted every week on all earlier team-games (two seasons back, season-weighted). Its inputs are:
  - the team's recent dropbacks;
  - the opponent's dropbacks allowed;
  - the spread;
  - the total;
  - the QB's own recent dropbacks.
- **Per-dropback and per-attempt rates:** sacks, scrambles, yards, TDs, INTs and 40+ completions.
  - Each rate starts from the QB's own last 16 games with 10+ dropbacks. Last season counts at half weight and two seasons back at a quarter.
  - It is shrunk by 300 attempts toward the rate of QBs with little history.
  - It is then multiplied by the opponent's allowed rate from its last 8 games, shrunk toward league average, with an exponent of 0.5.
  - TDs (passing and rushing) also scale with team implied points ÷ league implied.
- **TD length and pick-sixes.** League shares of TDs that are 40+ or 50+ yards, and of INTs returned for a TD.
- **Rushing.** Designed runs per game (kneels included, as in the box score), plus scrambles from the dropback rate. Each has its own yards per carry, and rushing TDs are counted per game.
- **Fumbles and 2-point plays.** Per game, shrunk.
- **Calibration.** Each stat is refitted as actual = a + b·raw on the expected starters' games of the three previous seasons. This removed biases in the raw model, for example yards 5% low, TDs 16% low and sacks 16% high, which came from shrinking starters toward a backup-level prior. The calibration never uses the season being projected.
- **Backups.** The backup share is learned by the expected starter's status: about 0.43 when the starter has no status and about 0.88 when he is Questionable. This share was the biggest single gain: the "own" design projected backups as if they would start.
- **Settings.** Four settings were chosen on 2025 only from a 54-combination grid: shrink 300 attempts, opponent exponent 0.5, TD × implied^1.0, and 16 games. The grid is flat, from 8.39 to 8.59 MAE.
- **Play-by-play.** Aggregated once per season to `.cache/qbproj_pbp_{season}.json`. The totals match nflverse weekly stats exactly (2025 attempts, yards, TDs, INTs and sacks).

## Results

The evaluation is walk-forward: each week is fitted on everything before it. It covers every QB row of the decision matrix that played with a projection of at least 3: 537 rows in 2025 and 277 in 2026. Gains are in MAE, with SE from `stats.paired_diff` clustered by team-game. Positive means better than the reference.

| design | 2025 MAE | vs current own (2025) | 2026 MAE | vs current own (2026) | vs raw Sleeper (2026) |
|---|---|---|---|---|---|
| raw Sleeper (chosen QB design) | 8.086 | n/a | 8.032 | n/a | n/a |
| current "own" design | 9.002 | n/a | 8.813 | n/a | −0.78 ± 0.28 (−9.7%) |
| **raw qb_own** (component projection as is) | **8.386** | **+0.62 ± 0.15 (+6.8%, passes)** | **8.421** | +0.39 ± 0.21 (+4.5%, 1.9 SE) | −0.39 ± 0.15 (−4.8%) |
| qb_own recalibrated (a + b·qb_own) | 8.422 | +6.5%, passes | 8.410 | +4.6% (1.9 SE) | −4.7% |
| own design + qb_own | 8.468 | +5.9%, passes | 8.492 | +3.6% (1.8 SE) | −5.7% |
| own design + qb_own + qb_start (expected-starter flag) | 8.392 | +6.8%, passes | 8.406 | +4.6% (1.98 SE) | −4.7% |
| Sleeper + qb_own (ridge) | 8.182 | n/a | 8.145 | n/a | −1.4% |
| helped (current QB factors with Sleeper) | 8.183 | n/a | 8.107 | n/a | −0.9% |
| helped + qb_own | 8.175 (+0.1% vs helped) | n/a | 8.153 (−0.6% vs helped) | n/a | −1.5% |
| helped + qb_start | 8.147 (+0.4%) | n/a | 8.104 (+0.04%) | n/a | −0.9% |

**Expected starters only** (484 rows in 2025, about 260 in 2026):

- raw qb_own against Sleeper: +0.09 ± 0.10 (+1.0%) on 2025 and −0.10 ± 0.12 (−1.2%) on 2026;
- raw qb_own against the current own design: −0.3% and −1.1%;
- the current own design against Sleeper: +1.3% on 2025 and −0.2% on 2026.

So on starters, every own model is level with Sleeper. The whole difference is in backups: our MAE of about 7 on the 53 non-starter rows in 2025, against Sleeper's 3. The largest misses were surprise starts (Brissett for a questionable Murray, Flacco for Gabriel, Shedeur Sanders for a questionable Watson) and backups who only knelt.

**Components against Sleeper's stat projections** (2025 expected starters, correlation with the actual stat):

| stat | ours | Sleeper's |
|---|---|---|
| attempts | 0.31 | 0.34 |
| passing yards | 0.29 | 0.35 |
| passing TDs | 0.17 | 0.15 |
| INTs | 0.11 | 0.15 |
| sacks | 0.19 | 0.04 |
| rushing yards | 0.50 | 0.49 |
| rushing TDs | 0.29 | 0.28 |

Sleeper's edge is in pass volume and yards. Ours is in sacks and TDs.

## Week 12 (2026)

| QB | ours | Sleeper | parts (league points) |
|---|---|---|---|
| Caleb Williams (CHI v DET) | **19.4** | 22.0 | 38.7 dropbacks: 33.3 attempts, 234 yards (9.3), 1.8 TD (10.8), 0.7 INT (−1.4), 2.5 sacks (−2.5), 19 rushing yards (1.9), 0.1 rushing TD (0.8) |
| Jayden Daniels (WAS v ARI) | **17.2** | 23.7 | 34.7 dropbacks: 28.1 attempts, 204 yards (8.2), 1.4 TD (8.6), 0.6 INT (−1.2), 2.5 sacks (−2.5), 27 rushing yards (2.7), 0.2 rushing TD (1.0) |

Daniels' 2026 rushing has been uneven: 10–103 rushing yards a game this season, about 30 in a typical game. His last 16 games carry that drop. Sleeper's 23.7 leans on his reputation more than his recent games.

## Recommendation (for the chief of staff)

1. **Add `qb_own` and `qb_start` to `matrix.FACTORS["QB"]`.** Fill them from `qb_proj.qb_value(U, s, w, gsis, team)["pts"]` and `qb_context`'s expected starter (1 when the row's QB is the expected starter), and add both to `PACK_KEYS`.
   - The "own" design then becomes own + qb_own + qb_start: +6.8% on 2025 (passes) and +4.6% on 2026 (1.98 SE).
   - As an alternative, add a design `raw_own` that uses `qb_own` as is: +6.8% / +4.5%.
   - Either way, register it as the QB own challenger. On 2026 it does not quite clear 2 SE, so it is not proven yet.
2. **Keep `raw_sleeper` as the QB champion.** Sleeper is still 4.7–4.8% better over all rows, and `qb_own` adds nothing beside it (helped + qb_own is −0.6% on 2026).
3. **Next steps toward beating Sleeper at QB:**
   - Starter certainty is the remaining gap. Use a better chance-of-starting from status × practice (the `PlayProbability` table) for the starter and his backup, and the news check before lock (rule 7).
   - Pass volume and yards per attempt: try team pass rate over expected (coach lean) and receivers out (`rec_out`) as volume inputs.

## Tried and dropped

- Shrinking starters toward the backup prior without calibration, which biased TDs and yards low.
- A spread-only volume model: the spread coefficient is about 0 once the total and team volume are in.
- QB recent dropbacks left out of volume: corr 0.30 → 0.31 for attempts when added.
- A backup share without the starter's status.
- Excluding kneels, which made rushing yards too high.
