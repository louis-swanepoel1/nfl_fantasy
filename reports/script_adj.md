# Game-script layer: does a multiplier on the projection help?

Built by `scripts/fit_script_adj.py` (offline; numpy). Runtime: `scripts/script_adj.py` (stdlib), table in
`data/script_adj.json`, every spec in `reports/script_adj_results.json`.

## Method
- **Layer:** projection × (1 + Σ elasticity × factor), bounded 0.80–1.25. The factors are `li` (log of team implied ÷ week average), spread ÷ 7, (total − 44) ÷ 7, opponent allowed to the position − 1. `script_x` adds three flags: favoured by 7+, a 7+ underdog, and a shootout (total 50+ with the spread within 3.5).
- **Fit:** weighted ridge of (actual ÷ base − 1). Rows are weighted by the base, so the fit minimises squared error ÷ base, and by the data policy's season shares. The intercept is fitted but not applied, so the layer is not a recalibration. Only players who played, projected 3+.
- **Bases:** walk-forward per week, 2020–2026. "chosen" is the design in `reports/design_selection.json` (QB/TE: Sleeper as is, RB: Sleeper recalibrated, WR: all factors, K/DEF: our model). "own" is every factor except Sleeper's.
- **Selection:** season-by-season holdout, fitting on the seasons before Y and scoring Y, for Y = 2021–2025. The pooled gain is paired and clustered by team-game. A spec passes at more than 2 SE and 0.5%+, and the highest z wins.
- **Confirmation:** fitted on 2020–2025 and scored untouched on 2026 weeks 2–10. A layer is applied only to the chosen design and only when both tests pass.

## Results (gain = % less mean absolute error; ± 1 SE)
| Pos | Base | Best spec | Holdout 2021–25 | 2026 W2–10 | Applied |
|---|---|---|---|---|---|
| QB | chosen (Sleeper) | li | +0.27% ± 0.29 (z 0.9) | +1.09% ± 0.76 (z 1.4) | no |
| QB | own | li | −0.01% ± 0.05 | −0.23% ± 0.16 | no |
| RB | chosen | li | +0.22% ± 0.07 (z 3.4, under 0.5%) | +0.58% ± 0.33 | no |
| WR | chosen (all factors) | – | every spec ≤ 0 (li −0.04%, z −2.2) | ≈ 0 | no |
| TE | chosen (Sleeper) | script_x | **+0.83% ± 0.25 (z 3.4)** | **+1.06% ± 0.48 (z 2.2)** | **yes** |
| TE | own | script_x | +0.28% ± 0.17 | +0.88% ± 0.23 | no (not the board's base) |
| K | chosen | script_x | +0.48% ± 0.25 (z 1.9) | −0.58% ± 0.71 | no |
| K | own | script_x | +0.56% ± 0.25 (z 2.2) | −0.75% ± 0.77 | no (fails confirmation) |
| DEF | both | – | all ≤ +0.07% | all < 0 | no |

- **TE (applied):**
  - Error falls from 4.51 to 4.47 on the holdout and from 4.89 to 4.84 on 2026.
  - Bias (actual − projected) improves from −0.33 ± 0.10 to −0.13 ± 0.10 on the holdout, and from −0.57 ± 0.34 to −0.37 ± 0.34 on 2026.
  - Production elasticities, fitted on 2020 to 2026 Week 11: li +0.86, spread −0.06 per 7, total −0.13 per 7, opponent +0.12, favoured by 7+ −5.6%, underdog by 7+ +3.6%.
  - li and total are collinear. Read them together: a high team total lifts a TE, while a high game total alone does not.
- **The user's interactions:**
  - Blowout or shootout flags add nothing for QBs: script_x −0.21% on the holdout.
  - For RBs, being favoured by 7+ points *down* (−3%), not up.
  - Only TEs gain from the flags.
- **QB hunch:**
  - A higher team implied total does lift QBs relative to Sleeper (elasticity +0.38 to +0.50).
  - The holdout gain is within noise, and the matrix's additive `li` showed the same.
  - It is not applied. Revisit when 2026 is complete, since it adds a season to the holdout.

## Week 12, 2026 (layer forced on; QB and WR are not applied)
- **Lines (nflverse):** CHI is a 2.5-point favourite at DET with a total of 55.5, so CHI's implied total is 29.0 and DET's is 26.5. WAS is a 7-point favourite at ARI with a total of 40.5, so WAS's implied total is 23.75.
- **Caleb Williams:** Sleeper 22.04 × 1.131 = 24.94.
- **Jayden Daniels:** Sleeper 23.71 × 1.032 = 24.46.
- **Rome Odunze:** base 13.39 × 1.060 = 14.19.
- The QB layer would flip the order by 0.5 points, but its holdout gain is +0.27% ± 0.29. That is not evidence, so the board keeps Daniels (23.7 vs 22.0).

## Wiring (not done here: needs `matrix.py`/`model.py`)
For TE only, multiply the healthy value by `script_adj.adjust(pos, v, r["li"], r["spread"], r["total"], r["opp_allowed"])[0]` in `matrix.live`. For QB, RB, WR, K and DEF, `adjust` returns 1.0 until a position passes both tests.
