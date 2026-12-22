# Ceiling or floor on a Start/Sit close call (stakes research, job 3)

**Verdict: the higher number stays, measured. Nothing is wired; no live code changed.**
Owner, 23 Dec 2026: "Test first". The creators' claim (an underdog starts the higher ceiling, a favourite
the safer man) was tested as a hypothesis on this league's own close calls, 2023–26. Picking the man who
maximises our simulated chance to win instead of the higher number changed 1 close call in 8, and over
730 close calls it won **3 fewer matchups and 2 more median games** than the higher number: −0.0014 win
points a close call (SE 0.0066, z −0.2). 2026: −0.0043 (z −0.4), so "not worse in 2026" fails too. The
simulation's own promise is about 0.002 win points a changed call, some 0.004 a team-season. One source
said the gain is about nothing; here it is nothing we can see.

This agrees with `reports/win_lineup.md` (whole-lineup version, 2 Dec: dropped, z −1.7). This run asks the
narrower Start/Sit question, pair by pair, pre-registered.

## What was measured
`scripts/research_ceiling_floor.py` (register / run / report; reads `.cache`, writes only to `--out`);
registry `reports/registry/ceiling_floor_20261223.jsonl`, registered and committed (440f465) before any run.

- **Team-weeks:** all 12 teams, 2023–26 Weeks 2–14 (regular season: a matchup and a median game each):
  624 team-weeks. Playoff weeks are left out (the cached matchups hold bracket placeholders).
- **Close-call pair:** in the team's median lineup (`lineup.best_lineup` on chance × median, the number
  Start/Sit lights), a starter and a bench player who could take his place (`lineup.feasible`, so same
  position or FLEX), both QB/RB/WR/TE and 90%+ to play, the starter ahead by 0–1.5 points (730 pairs in
  357 team-weeks) or 0–3 (1,529 pairs in 471). About 15 close calls a team-season at 1.5.
- **Rule (a), today:** the higher number. **Rule (b):** whichever of the two gives the higher simulated
  P(beat opponent) + P(beat the league median), everything else fixed: my other starters, the opponent
  and the field as they actually set them; 5,000 simulated weeks with the simulator's same-game
  correlations (`win_lineup.player_draws`, `sim_fit.corr_fit`), re-read on 10,000 independent weeks.
- **Outcome:** real points (Sleeper's `players_points`): my total with either man against the opponent's
  real total and the real median. The difference is non-zero only where (b) disagrees with (a).
  SEs clustered by team-week (by week beside them).
- **Inputs: reconstructed, every season.** Walk-forward decision-matrix values and distributions fitted on
  earlier weeks only (`sim.fit`), as the matchup backtests use. The ledger holds served ranges for every
  team only from 2026 Week 15 (a playoff week), so no pick could be replayed on served ranges; they are
  used for the tail check below. 2026 Week 14 values were computed here by the same method.

## Results (win points: matchup + median game, 0–2 a week; b − a per close call)

Primary, gap ≤ 1.5 (pre-registered: adopt only at pooled z ≥ 2 and 2026 not worse):

| Rows | Pairs | (b) disagrees | b − a (SE team-week / week) | z | Matchups net | Median games net |
|---|---|---|---|---|---|---|
| **Pooled** | 730 | 91 (12.5%) | **−0.0014 (0.0066 / 0.0057)** | **−0.2** | −3 | +2 |
| 2023 | 124 | 17 | 0.0000 (0.0115) | 0.0 | 0 | 0 |
| 2024 | 146 | 23 | −0.0137 (0.0136) | −1.0 | −1 | −1 |
| 2025 | 227 | 22 | +0.0088 (0.0140) | +0.6 | 0 | +2 |
| **2026** | 233 | 29 | **−0.0043 (0.0115)** | −0.4 | −2 | +1 |
| Underdog (pre-game win < 40%) | 178 | 25 | +0.0112 (0.0112) | +1.0 | +1 | +1 |
| Even (40–60%) | 415 | 50 | +0.0024 (0.0080) | +0.3 | −2 | +3 |
| Favourite (> 60%) | 137 | 16 | −0.0292 (0.0207) | −1.4 | −2 | −2 |

Only 17 of the 91 disagreements changed any real result (matchup or median); the other 74 changed nothing.
Where (b) disagreed its man scored 0.4 points fewer than the higher number's on average.

Diagnostics (registered, never adoptable):

| Variant | Pairs | Disagrees | b − a (SE) | z | 2026 | Underdog | Favourite |
|---|---|---|---|---|---|---|---|
| Same rule, gap ≤ 3 | 1,529 | 93 (6.1%) | −0.0006 (0.0031) | −0.2 | −0.0021 | +0.0055 (z 1.0) | −0.0130 (z −1.4) |
| Matchup only, gap ≤ 1.5 (wins) | 730 | 110 (15.1%) | −0.0041 (0.0045) | −0.9 | −0.0043 | +0.0056 (z 1.0) | −0.0219 (z −1.7) |
| Matchup only, gap ≤ 3 | 1,529 | 112 (7.3%) | −0.0020 (0.0022) | −0.9 | −0.0021 | +0.0027 | −0.0098 (z −1.7) |
| Switch only at +0.01 simulated, gap ≤ 3 | 1,529 | 24 (1.6%) | −0.0026 (0.0016) | −1.6 | −0.0063 | −0.0027 | −0.0098 |
| **Creators' rule** as stated, gap ≤ 1.5 (wins) | 730 | 75 (10.3%) | 0.0000 (0.0039) | 0.0 | 0.0000 | +0.0112 (z 1.5; +2 wins in 178) | −0.0146 (z −0.8; −2 wins in 137) |
| Creators' rule, gap ≤ 3 | 1,529 | 99 (6.5%) | +0.0006 (0.0020) | +0.3 | 0.0000 | +0.0055 (z 1.5) | −0.0033 (z −0.4) |

Creators' rule: pre-game win chance under 40% → the higher p90 of the two; over 60% → the higher p10; else
the higher number. Pooled it won and lost the same number of matchups (gap ≤ 1.5) or one more (gap ≤ 3).

### What the numbers say
- **(b) almost never disagrees past the tie.** 91 of its 93 disagreements sit inside 1.5 points; their
  average gap is 0.4. Beyond that the higher number is also the better chance to win in our simulation.
- **Most of (b)'s disagreement is simulation noise.** On the 5,000 weeks it chose from, its picks gained
  +0.009 win points; on the independent 10,000 the same picks gain +0.002, positive in 46 of 91. That is
  about 0.004 win points a team-season, far under anything four seasons can show (the SE here is 0.0066 a
  call, 0.10 a team-season).
- **The underdog half leans the creators' way, the favourite half against, neither beyond noise.**
  Underdogs: +1 to +2 matchups in 178 close calls under either rule (z 1.0–1.5). Favourites taking the
  "safer" man lost 2–3 matchups in 137 (z −0.8 to −1.7). An underdog-only rule was not registered and
  z 1.5 on a diagnostic is not evidence; it is the only cell worth a look when the ledger holds a season.
- **The higher number is the better pick on points.** On close calls the starter outscored his bench rival
  54.7% of the time (gap ≤ 1.5; 56.4% at ≤ 3) and by 1.15 points on average (1.86).
- 34 of the 91 disagreements are across positions (a back for a receiver at FLEX), where the simulator
  reacts to each position's distribution shape more than to the player.

## Tail calibration (rule (b) reads the tails)
**Reconstructed distributions** (what the test used): every rostered QB/RB/WR/TE 90%+ to play in the 624
team-weeks, his real points against his own simulated weeks; 10% should fall under p10 and 10% over p90.
z is against 10% on independent rows (not clustered, so it overstates).

| Rows | n | Under p10 | Over p90 | Over p50 |
|---|---|---|---|---|
| All | 5,341 | 7.7% (z −5.6) | 11.1% (z +2.6) | 53.2% |
| Starters (median lineup) | 4,163 | 8.0% | 11.8% (z +3.8) | 53.2% |
| Bench | 1,178 | 6.6% (z −3.9) | 8.7% | 53.2% |
| QB | 753 | 5.4% | 12.0% | 53.4% |
| RB | 1,577 | 8.0% | 9.9% | 51.6% |
| WR | 2,247 | 7.2% | 10.6% | 53.7% |
| TE | 764 | 11.0% | 14.3% (z +3.9) | 54.8% |
| 2023 / 2024 / 2025 / 2026 | 1,249 / 1,252 / 1,430 / 1,410 | 6.8 / 6.8 / 9.3 / 7.7% | 12.2 / 10.9 / 9.8 / 11.6% | 55.4 / 54.2 / 49.5 / 54.2% |

The reconstructed ranges sit a little low: floors too low (7.7% under, not 10%), starters' ceilings a
little short (11.8% over), and 53% score above the median. The bias is about the same for starter and
bench (both 53% over the median), so it shifts both men of a pair together and cannot explain a null; but
a tail off by 2–3 points of probability is the same size as the edge (b) is trying to find.
The simulated win chance has the same lean: teams the simulation made underdogs (mean 31%) won 39%,
even 49% → 52%, favourites 69% → 73% (the known low team mean, `reports/odds_doubtful_cover.md`).

**Served ranges** (the ledger's `range`, as published before kickoff; QB/RB/WR/TE, 90%+ to play, frozen
rows): 2026 Weeks 12–14 the owner's roster and Week 14–15 league rows, 230 player-weeks (166 from Week 15):
7.8% under p10 (z −1.1), 10.0% over p90 (z 0.0), 56.1% over p50. By position the cells are 34–93 rows and
all inside noise (RB 4.6% over p90, WR 14.0%). The served tails look sound on what little there is, in line
with `reports/research_ranges.md` (2022–26: 8.9% under, 9.5% over). One graded league week cannot replay a
pick rule.

## Verdict against the pre-registered rule
- Pooled z ≥ 2: **no** (−0.2). 2026 not worse: **no** (−0.0043; −2 matchups, +1 median game).
- **Higher number stays.** Start/Sit keeps lighting the higher number; the range stays drawn and decides
  nothing. No sentence about ceiling or floor on a close call.
- Honest limits: (1) the test cannot tell +0.002 from 0; it can say that no gain of a size a manager would
  notice exists (the 95% interval for a close call is −0.014 to +0.012 win points). (2) Reconstructed
  inputs, not the Blend and not the served ranges. (3) A 90%+ man who then sat scores 0 for either rule
  (1.5% of rows). (4) Regular season only.
- **Re-run when** the wide ledger holds a full regular season of served numbers and ranges for all 12 teams
  (end of 2027): the same script on served inputs, with one registered primary, the underdog-only half of
  the creators' rule.

## Re-run
```
python3 scripts/research_ceiling_floor.py register
python3 scripts/research_ceiling_floor.py run 2023 --out DIR    # ~45 s a season; also 2024, 2025, 2026
python3 scripts/research_ceiling_floor.py report --out DIR      # tables as JSON; appends results to the registry
```
