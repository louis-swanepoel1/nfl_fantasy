# Why our own projection trails Sleeper's (RB/WR/TE), and what closes the gap

Built by `scripts/own_gap.py` (offline; numpy). The numbers are in `reports/own_gap.json`.

- **Comparison:** design "own" (every factor except Sleeper's), fitted walk-forward on everything before each week, against Sleeper's projection as is.
- **Rows:** identical for both. The player played, both projections exist, and someone projected him for 3+.
- **Gap per row:** |own − actual| − |Sleeper − actual|. Positive means we are worse.
- **Standard errors:** clustered by team-game.
- **"Excess":** a slice's contribution to the mean gap beyond its share of rows.

## Headline
| Window | Rows | Our error | Sleeper's error | Gap (pts) |
|---|---|---|---|---|
| 2025 (Weeks 2–18) | 4,166 | 4.96 | 4.85 | +0.118 ± 0.041 (+2.4%) |
| 2026 (Weeks 2–10) | 2,174 | 5.09 | 4.93 | +0.157 ± 0.056 (+3.2%) |

By position, pooled: RB +5.8% (+0.30 ± 0.06), TE +5.2% (+0.22 ± 0.05), WR −0.3% (−0.01 ± 0.05). WR is already at parity. The gap is RB and TE.

## Where the gap is concentrated (pooled 2025 + 2026)
| Slice | Share of rows | Share of gap | Excess (pts/row, ± SE) | Bias: ours / Sleeper's (actual − projected) |
|---|---|---|---|---|
| Sleeper projects under 6 (fringe players) | 42% | 100% | +0.077 ± 0.021 (z 3.7) | −0.34 / **+1.34** |
| Returning from an absence | 7.6% | 48% | +0.053 ± 0.011 (z 5.0) | **−1.35** / −0.02 |
| RB | 30% | 68% | +0.051 ± 0.019 (z 2.6) | +0.26 / +0.56 |
| Fewer than 4 games this season (not a rookie) | 29% | 65% | +0.046 ± 0.018 (z 2.6) | +0.08 / +0.50 |
| Role grew this week (known only afterwards) | 8.3% | 32% | +0.031 ± 0.011 (z 2.8) | +7.6 / +6.3 |
| Game total 47+ | 32% | 59% | +0.034 ± 0.018 (z 1.9) | |
| Weeks 2–4 | 24% | 36% | +0.016 ± 0.015 | |

These slices don't matter (|excess| < 1.5 SE):
- home or away;
- teammate out (vacated targets);
- depth-chart moves;
- rookies;
- role trend known before kickoff;
- big favourites or underdogs.

We are relatively *better* on projections of 6–15 points: excess −0.04 ± 0.014.

Changed team could not be sliced, because a matrix row's team is the player's latest team.

## The top three gap sources, and what Sleeper knows that we don't
1. **Fringe players: the right target for MAE, plus expected snaps.**
   - On players it projects under 6, Sleeper runs 1.3 points *low*, yet its MAE is lower. Fringe players' points are skewed: many near-zero games and a few big ones. MAE rewards the median, while our least-squares fit predicts the mean.
   - Sleeper also projects expected playing time.
   - **Fixes:**
     - Move "own" to the median by projection bin, from training rows only: +0.68% in 2025 (z 1.6), +1.71% in 2026 (z 3.3).
     - Add last-4 offensive snap share and snap share × implied points (nflverse snap counts): +0.45% (z 1.2) / +0.75% (z 1.6).
2. **Players returning from an absence: their pre-injury role.**
   - We under-project them by 1.35 points; Sleeper is unbiased. Sleeper knows their healthy role and practice reports, while our `recent`/`xfp` windows still carry the game they got hurt in and the low-snap return.
   - **Fixes:**
     - A returning flag, games missed, and returning × volume: +0.41–0.47% in 2025 (z 2.6–2.8), but −0.16% in 2026. Not confirmed.
     - The real fix belongs in `matrix.py`: apply v1's "game he left hurt" exclusion to `recent` and `xfp`, not only to volume.
3. **Early season and players with few games: offseason priors.**
   - Sleeper knows ADP, depth charts and last season's role.
   - **Fixes:**
     - Last season's points per game, and the same for players with under 4 games: +0.11% in 2025 (z 0.5), +0.71% in 2026 (z 2.2). Not selected on 2025.
     - Team volume as share × implied points: +1.03% in 2025 (z 3.4), +0.65% in 2026 (z 2.0). This is the strongest single feature.

## Combined prototype (selection on 2025 only, 2026 untouched)
Every candidate with a positive 2025 gain went in:
- median calibration;
- share × implied;
- returning, and returning × volume;
- snap share, and snap share × implied.

| | Gain vs "own" | Gap to Sleeper after |
|---|---|---|
| 2025 (selection; not an accuracy claim) | +3.33% ± 0.53 (z 6.3) | −0.057 ± 0.041 |
| **2026 Weeks 2–10 (untouched)** | **+2.72% ± 0.69 (z 3.9)** | **−0.025 ± 0.056** |

With these, our own projection reaches **parity with Sleeper** in 2026, with a gap of −0.025 ± 0.056. It is not yet *better* by any measurable margin.

**Caveat:** the slice diagnosis that suggested these candidates looked at 2026 too, so the 2026 confirmation is not perfectly blind.

The full list of features tried, including the ones that didn't help (team change, role trend, the rookie/draft-capital flags), is in `reports/own_gap.json`.

## Next steps (runtime changes need `matrix.py`)
1. Add `share4 × implied`, `snap4` and `snap4 × implied` to the skill factor list. Compute them point-in-time, as `own_gap.History` does.
2. Add a median-by-bin calibration step to designs "own"/"own_split", using training rows only.
3. Exclude the injury-shortened game from `recent`/`xfp`. A returning flag alone did not confirm.
4. Re-run `select_factors.py` and `select_design.py`, choosing on 2025 and confirming on 2026.
