# This week's chance for a player hurt in the game just played: graded on expected points (4 Dec 2026)

**Question.** A player hurt in his team's last game, whose Out or Doubtful is left over from that game and not a ruling (`returns.report_pending`), was counted at chance 0 this week. The variant: his chance is the hurt family's chance that he plays the next game (game 0). Value = chance × value if he plays, and sums use the chance, so the chance should be the calibrated one. It was already adopted on calibration alone on 1 Dec (`reports/returns.md`, "This week's chance", every injury and position the fit's table serves). This run adds the points measure that the sums use.

**Pre-registered** before any run, in `reports/registry/hurt_this_week.jsonl` (`protocol.Registry`). Two primaries, one for each idea:
- **concussion**: the cases `returns.HURT_SERVED` names;
- **table**: what is live, every group and position that `data/returns_params.json` `hurt_served.week` serves.

Measures:
- the chance: Brier score and log loss;
- **expected points** (chance × value if he plays) against the points he scored: squared error, because it is the mean the sums use;
- also reported: absolute error of the same, and the absolute error of the shown median (value if he plays when the chance is 0.5 or more, else 0).

The test:
- Rolling origin 2021–26. Each family is fitted on the seasons before (`returns_fit.season_model`).
- Rows: the family's stand-in, game 0 (`hurt_predictions`, `hurt_ros`). Points are for RB/WR/TE only. The value if he plays is the volume model's point-in-time `exp_pts`, not `own_model`'s mean.
- Paired errors, SE clustered by team-game. The control scores exactly 0.

Adoption on the sound path needs a better Brier score and an expected-points z of at least −1 on all three of: pooled, 2026 and the targeted rows.

Code: `scripts/research_hurt_this_week.py`. Numbers: `reports/research_hurt_this_week.json`.

## Result

| Variant | Rows (points / chance) | Brier: 0 → family (z) | Expected points, squared error (gain, z): pooled / 2026 / targeted | Absolute error, expected points | Absolute error, shown median | Verdict |
|---|---|---|---|---|---|---|
| Concussion | 94 / 125 | 0.328 → 0.231 (+2.7) | +2.2% z +1.66 / +8.9% z +1.89 / +31.6% z +1.67 | −41.7% (z −2.6) | 0.0% (the family says under 0.5) | **pass** |
| Table (live) | 860 / 1,069 | 0.462 → 0.246 (+15.4) | +31.7% z +6.19 / +35.1% z +2.75 / +31.7% z +6.19 | −22.0% (z −4.8) | −12.8% (z −3.9) | **pass** |

By season, on the targeted rows:

| Season | Concussion: rows | Concussion: squared-error gain | z | Brier z | Table: rows | Table: squared-error gain | z | Brier z |
|---|---|---|---|---|---|---|---|---|
| 2021 | 14 | +28.8% | +0.53 | +0.73 | 149 | +12.4% | +0.75 | +5.45 |
| 2022 | 23 | −98.1% | −0.83 | −0.67 | 162 | +31.5% | +3.32 | +5.71 |
| 2023 | 20 | +32.2% | +0.98 | +1.92 | 147 | +31.7% | +2.46 | +6.98 |
| 2024 | 17 | −29.6% | −0.36 | +0.52 | 146 | +32.2% | +2.70 | +8.31 |
| 2025 | 13 | +54.9% | +1.37 | +1.70 | 161 | +42.0% | +3.31 | +6.63 |
| 2026 | 7 | +57.9% | +2.51 | +4.47 | 95 | +35.1% | +2.75 | +4.78 |

By position (table variant, squared error):
- RB: +38.2%, z +4.5
- WR: +29.4%, z +4.2
- TE: +11.2%, z +0.8. Under absolute error TE is −68% (z −5.0).

## Verdict and reading

- **Both variants pass the pre-registered rule.** The chance is better calibrated, and the expected points the sums use are closer to what was scored. The concussion set passes with two seasons behind (2022 and 2024, both z ≥ −1). The live table passes in every season.
- **Under absolute error 0 still wins**, as the 1 Dec report said. That is the median rule: for anyone under a half, 0 is the median. The shown median is not what the change moves. The page shows his value if he plays and his chance; this change moves the chance and the sums.
- **Nothing to wire.** The rule is live since 1 Dec, in one hook: `matrix.hurt_this_week` → `returns.Returns.this_week_hurt`, `p_basis` "hurt". It covers every injury and position in the table, a wider set than `HURT_SERVED`.
  - This week's chance, the Starters total, auto-subs (`model.hurt_pending`), the matchup odds and the league odds read that one `p_play`.
  - The card reads, for example, "Hurt in Week 12 (concussion): 33% to play Week 13".
  - The words "counts as Out until the report rules" remain only for a player the hook doesn't price: no matrix row, or a pregame value.
- **Stale text.** CLAUDE.md ("This week still counts him as Out until the report rules… Open") and BACKLOG.md line 92 still describe the rule before 1 Dec, and both should be closed.
- **Limits.**
  - Points cover RB/WR/TE only. QBs are graded on the chance alone: Brier 0.267 → 0.216, and the family runs high, 40% said against 27% played.
  - The value if he plays comes from the volume model, not `own_model`.
  - The stand-in is history's proxy for Sleeper's Monday status. Refit on the ledger's recorded statuses after a season.
