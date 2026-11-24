# QB context: new starter, QB quality and QB form

**Question (user):** does the quarterback situation (a new starter, a bad starter, a starter in bad form) explain what our projections miss? Examples given: Jack Bech (LV), DeVonta Smith (PHI, "12 targets but still a low total"), Daniel Jones and Tyler Warren (IND, "Jones horrible the last couple, Warren should have been benched").

**Short answer:** the QB situation is real in the raw numbers. Receivers score about 6% under Sleeper's projection when the expected starter is 10%+ worse than the QB behind their recent numbers. But that is already priced into Sleeper's projection and our matrix, apart from an effect too small to measure. No QB-context factor cleared the bar (more than 2 SE and at least 0.5% of error, on the 2025 selection season and again on 2026). Short-term QB form is noise. **Recommendation:** add no weight now. Show the QB context on the board as a display-only flag, and register two candidate designs for the 2027 re-selection.

Code: `scripts/qb_context.py` (runtime, stdlib), `scripts/qb_context_eval.py` (offline, numpy), `tests/test_qb_context.py`. Full numbers: `reports/qb_context.json`. To rerun: `python scripts/qb_context_eval.py` (~2 minutes on cached data).

## Method

All of this is point-in-time. For each (season, week, team), `qb_context(U, season, week)` uses only:

- **Expected starter.** The depth chart as it stood before kickoff: the dated snapshots in 2025–26 (the latest one before kickoff), or the weekly charts in 2020–24 (that week's chart or an earlier one). It is then corrected by that week's pre-game injury report: if QB1 is Out, Doubtful, IR or suspended, the next QB on the chart starts. Pre-2025 weekly charts lag, so when the chart's QB1 is not the healthy man who started the team's last game this season, the last-game starter is used instead. In those disputed cases he started 73 times to the chart's 42. Without a depth chart, the starter is the QB with the most dropbacks in the team's last game.
  - Accuracy (the expected starter took the most dropbacks): **90.9%** of 3,330 team-games. By season: 88–91% in 2020–24, 94.5% in 2025 and 96.9% in 2026. By source: dated or weekly chart 93.1%, injury-report next man 80.2%, last-game override 60.3% (in those weeks the chart itself was right about a third of the time).
- **new_qb.** Set to 1 when the starter is not the QB with the most dropbacks in the team's previous game, or when he has started 2 or fewer of the team's last 6 games (this season and last). `starts_last6` is reported too.
- **qb_quality.** League-scoring passing points per dropback over his last 10 games with 10+ dropbacks, any team. Earlier seasons count at half weight. The rate is shrunk with 150 dropbacks toward 85% of league average, because QBs with under 60 prior dropbacks scored 0.77× league per dropback in 2020–25. 1.0 means league average. The prior and the window were chosen on 2021–25 QB games. `qb_epa` is the same calculation for EPA per dropback, relative to league.
- **quality_delta.** The starter's quality minus the dropback-weighted quality of the QBs in the team's last 4 games: "same targets, different QB". `player_delta(U, season, week, team, window)` makes the same comparison against the QBs in one player's own role window. This catches a receiver returning from injury to a worse QB, like Smith.
- **qb_form / qb_form_pts.** His last 3 games against the 10 before them. `qb_form` uses passing points per dropback, shrunk by 100 dropbacks toward his baseline. `qb_form_pts` uses fantasy points per start, shrunk by 3 starts. 1.0 means his normal.
- **Data sources.**
  - nflverse play-by-play gives dropbacks and qb_epa per QB per team-game, cached as `.cache/qbctx_pbp_{season}.json`.
  - Weekly stats give league-scoring points.
  - Depth charts and injury reports come from nflverse.
  - The tests check that a later depth-chart snapshot, a later weekly chart or a later game never changes an earlier week.

**Evaluation.** Every player-week from 2020–2026 in the matrix's cached rows (played, projection ≥ 3). SEs are clustered by team-game with `stats.paired_diff` / `stats.game_cluster`.

1. *Effect sizes and holdout.* The baseline is `actual = a + b·pred`. The factor model is `actual = a + b·pred + c·pred·z`, so c is the fractional change in points per unit of z. pred is our volume model (`vol`; `recent` for QBs) or Sleeper's projection. The holdout fits on all earlier seasons and scores the next one (2021–25). Then it fits on 2020–25 and scores 2026 Weeks 2–10, untouched.
2. *The decision matrix, walk-forward* (each week fitted on everything before it, as `matrix.evaluate`). The baseline is each position's chosen design in `reports/design_selection.json`: QB raw Sleeper, WR "all", TE raw Sleeper, RB recalibrated Sleeper. It is compared with the same design plus one QB factor (ridge, numpy copy of `matrix.fit`), and with Sleeper × (1 + c·z). Selection is on 2025 Weeks 2–18; confirmation is on 2026 Weeks 2–10.

## Effect sizes (2020–2025, c ± clustered SE)

| factor (z) | vs | QB | WR | TE | RB |
|---|---|---|---|---|---|
| new_qb (0/1) | Sleeper | **−8.2% ± 3.2%** | −3.4% ± 1.9% | −2.5% ± 3.2% | −2.9% ± 2.4% |
| new_qb | our vol / recent | **−12.5% ± 3.5%** | −2.6% ± 1.9% | −2.1% ± 3.3% | −2.9% ± 2.1% |
| quality − 1 | Sleeper | **+0.27 ± 0.06** | **+0.12 ± 0.04** | +0.09 ± 0.06 | **+0.15 ± 0.05** |
| qb_epa | Sleeper | **+1.03 ± 0.17** | **+0.33 ± 0.10** | +0.31 ± 0.16 | **+0.31 ± 0.13** |
| quality_delta | Sleeper | +0.20 ± 0.17 | **+0.25 ± 0.10** | +0.08 ± 0.20 | **+0.44 ± 0.15** |
| qb_form − 1 | Sleeper | **+0.12 ± 0.05** | +0.01 ± 0.03 | −0.01 ± 0.06 | +0.02 ± 0.04 |
| qb_form, on top of quality | Sleeper | +0.05 ± 0.05 | −0.04 ± 0.04 | −0.05 ± 0.06 | −0.04 ± 0.05 |
| qb_form, on top of quality | our vol | −0.11 ± 0.05 | **−0.14 ± 0.04** | **−0.19 ± 0.07** | −0.03 ± 0.04 |

How to read the table:

- A QB 20% below average costs WRs about 2.5% against Sleeper.
- A new starting QB scores about 8% under Sleeper's projection.
- QB form adds nothing beyond quality against Sleeper. Against our volume model the sign is *negative*: a hot QB stretch is already in the receivers' recent numbers and then regresses.

Actual ÷ projected (summed, 2020–25):

| situation | WR+TE vs Sleeper | QB vs Sleeper |
|---|---|---|
| all | 0.961 (n 14,141) | 0.938 (n 2,876) |
| same QB | 0.966 | 0.950 |
| new QB | 0.939 (n 2,790) | **0.881** (n 553) |
| starter 10%+ worse than team's recent QB | **0.905** (n 812) | **0.804** (n 146) |
| starter 10%+ worse than the QBs in the player's own window | 0.906 (n 956) | 0.746 (n 85) |
| QB in cold form (< 0.85) | 0.960 (n 2,908) | 0.883 (n 580) |

## Out of sample

**Linear recalibration, MAE gain ± SE (% of error).** Positive means the factor helps.

- Receivers (WR, TE, WR+TE, RB): no factor gains more than 0.15% in any of the following:
  - the pooled 2021–25 holdout, against either baseline;
  - 2025 alone;
  - the 2026 confirmation.

  Most results are within 1 SE of zero, and several are slightly negative.
- QB, against Sleeper, `qb_epa`: +0.070 ± 0.018 pooled 2021–25 (+0.85%, 3.9 SE); +0.046 ± 0.049 in 2025 (+0.53%, 0.9 SE); +0.104 ± 0.052 in 2026 (+1.22%, 2.0 SE). It is consistent, but the selection season alone is not significant.
- QB, against Sleeper, `qb_quality`: +0.39% pooled (1.9 SE), −0.44% in 2025, +0.93% in 2026.
- QB, against our `recent`: `new_qb`, `starts`, `quality` and `epa` each pass on 2026 (+0.7% to +1.35%) but not on 2025. Our `recent` is a weaker baseline than Sleeper.

**Decision matrix, walk-forward (MAE gain ± SE, % of error)**

| position (chosen design) | best on 2025 selection | the same on 2026 confirmation |
|---|---|---|
| WR (all) | + qb_form: +0.004 ± 0.003 (+0.08%) | −0.001 ± 0.002 (−0.02%) |
| RB (Sleeper recalibrated) | + qb_epa: +0.003 ± 0.003 (+0.06%) | +0.001 ± 0.005 (+0.01%) |
| TE (raw Sleeper) | **Sleeper × (1 + c·new_qb), c ≈ −0.04: +0.023 ± 0.008 (+0.56%, 2.85 SE), clears the bar** | +0.019 ± 0.016 (+0.41%, 1.2 SE): not confirmed |
| QB (raw Sleeper) | Sleeper × (1 + c·backup): +0.018 ± 0.032 (+0.23%) | −0.028 ± 0.018 (−0.34%) |
| QB | Sleeper × (1 + c·qb_epa), c ≈ 0.5: +0.011 ± 0.027 (+0.14%) | +0.091 ± 0.038 (**+1.11%, 2.4 SE**) |
| QB | Sleeper × (1 + c·qb_quality): −0.011 ± 0.013 | +0.079 ± 0.035 (+0.97%, 2.3 SE) |

- Every additive QB factor in the WR "all" and RB designs changes MAE by 0.08% or less in both seasons.
- Where it should matter most, it helps. On WR rows whose QB is 10%+ worse, `all + qb_down` gained +0.18 ± 0.06 points a row in 2025 (n 98) and +0.02 ± 0.04 in 2026 (n 38). These rows are too few to move overall accuracy.
- QB form helps nowhere. It is ±0.1% everywhere, and the fitted TE coefficient is *negative*: cold form slightly raised TE output.
- **Verdict.** One variant cleared the bar on the selection season: TE new-QB. It was not confirmed on 2026, although the direction held. No variant clears it in both seasons.

## Case studies (2026, what the factors said before kickoff)

**Las Vegas: Jack Bech and Brock Bowers.**

- Kirk Cousins started Weeks 1–9 (quality 1.17–1.27, well above average). Fernando Mendoza, the rookie, had 8 relief attempts in Week 5 and was the depth-chart starter from Week 10.
- Week 10 flags: `new_qb` 1, 0 starts, quality 0.85 (the prior), delta −0.38.
- Week 11 flags: quality 0.67, delta −0.42.
- Bech: 2 targets with Cousins in Week 9 (6% share). Then 7 in Week 10 (25%) with Mendoza, while Bowers was on the field but saw only 2. Bowers was questionable (ankle) for Week 11 and didn't play; Bech had 9 targets and 22.8 points against a Sleeper projection of 5.7.
- The QB factors pointed the wrong way for Bech: his player delta was −0.40. His jump came from a new target tree under a new QB plus Bowers' absence, not from QB efficiency. That is a role change, which the matrix's `vacated` factor and rule 3 handle, not a QB-quality one.
- For Week 12: Mendoza is still the starter (2 starts, quality 0.78). Sleeper has Bowers at 17.3 (back) and Bech at 3.5. Bech as WR2 behind Bowers is plausible from the Week 10–11 shares, but nothing here can measure it.

**Philadelphia: DeVonta Smith.**

- Starters: Jalen Hurts in Weeks 1–5, then Tanner McKee in Weeks 6–8 (Hurts out, calf). Joe Milton III started Weeks 9 and 11 (bye in Week 10).
- Milton's quality was 0.68 before Week 11 and 0.64 before Week 12, the worst in this set.
- The team-level delta was about 0, because PHI was already on backups. But Smith's own window (Weeks 1, 2, 3 and 6, mostly Hurts) gives a **player delta of −0.19**.
- Week 11: Sleeper projected 14.1. He had 12 targets (a 57% share) and 9.1 points (5 catches for 41 yards).
- The best measured adjustment (about 0.4 × player downgrade) would have cut about 7%, to roughly 13. That is the right direction but nowhere near the 5-point miss.
- **Bug found:** Smith had *no* decision-matrix row for Week 11. `matrix.week_rows` keeps only players with a game in the last four weeks (`k >= w - 4`), and Smith was out with his hamstring from Week 7 to Week 9. A starter back from a 4+ week absence drops out of the matrix. Worth fixing separately.

**Indianapolis: Daniel Jones and Tyler Warren (QB form).**

- Jones' quality slid all season: 0.99 before Week 2, 0.77 before Week 6, 0.61 before Week 10 and 0.58 before Week 11, with EPA −0.19. "Horrible" is right, and `qb_quality` captures it.
- `qb_form` was 0.62–0.87 in Weeks 8–11. It is shrunk, and it is measured against a baseline that was itself already bad.
- Warren:

  | week | Sleeper projection | actual | targets |
  |---|---|---|---|
  | 8 | 11.2 | 5.8 | 10 |
  | 9 | 13.9 | 8.4 | 7 |
  | 10 | 13.3 | 2.4 | 3 |
  | 11 | 11.3 | 3.2 | 5 |

- **Would the factors have said bench Warren? No.**
  - The TE quality adjustment (c ≈ 0.06–0.16) cuts 3–7%, to about 10.5–12.9.
  - The form coefficient for TEs is slightly negative, so cold form *raises* him a touch.
  - He fell short by about 8 points a game, far more than any QB signal predicts.
- Week 12: the depth chart before kickoff lists Anthony Richardson as the starter. Flags: `new_qb` 1, quality 0.78 against Jones' 0.58 (delta +0.22). The TE new-QB variant would trim Warren about 4–7%, from 10.85 to about 10.2.

## Recommendation (for the chief of staff)

1. **Add nothing to `matrix.FACTORS` now.** No QB-context factor clears more than 2 SE and at least 0.5% of error on 2025 and again on 2026. This matches CLAUDE.md's finding that Sleeper's projection already prices in coach, depth and role signals. QB form is noise and should not be weighted or shown as a signal.
2. **Register two candidate designs for the 2027 re-selection.** Wiring them in now would tune on the reported weeks.
   - TE: raw Sleeper × (1 + c·`new_qb`). 2025: +0.56%, 2.85 SE. 2026: +0.41%, 1.2 SE.
   - QB: raw Sleeper × (1 + c·`qb_epa`). Pooled 2021–25: +0.85%, 3.9 SE. 2026: +1.11%, 2.4 SE. 2025: +0.14%, not significant.

   To make that possible, add `qb_new`, `qb_quality`, `qb_epa`, `quality_delta` and the player delta to the matrix rows and `PACK_KEYS`.
3. **Display only (like trending adds).** On the board, show each team's expected starter and its source. Add a "new QB" flag, quality and the delta. On receivers, add the player-level delta, with a note when it is −0.10 or lower: "QB 10%+ worse than behind his recent numbers: receivers in this spot scored about 6% under Sleeper's projection (2020–25, n 812)". The note is descriptive and is not applied to the ranking.
4. **Fix `matrix.week_rows`** so it keeps players who return after 4+ weeks out (Smith, Week 11).

## Tried and dropped

These were all measured in `reports/qb_context.json` and none helped:

- additive `qb_quality`, `qb_epa`, `qb_delta`, `qb_down` (downgrades only), `qb_backup` (delta below −0.1), `qb_pdown` / `qb_pdelta` (player window), `qb_starts`, `qb_form` and `qb_form_pts` in the WR "all" and RB designs;
- recalibrated Sleeper plus a QB factor for TE and QB, which loses 1–2.6% to raw Sleeper because the recalibration itself costs accuracy;
- Sleeper × (1 + c·z) for WR and RB, which loses about 2% to the matrix;
- quality + form together.
