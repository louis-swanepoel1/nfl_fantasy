# RB/WR/TE later weeks, tested rolling origin (1 Dec 2026)

`players[].ros.weekly` beyond next week feeds Future lineups, rest-of-season values, trade values, waiver bids and league odds. For RB/WR/TE it came from `model.Ctx.skill_ros`: the volume model's week (share × projected team volume × points per touch, future lines estimated from each side's scoring) × k = `matrix.scale(base, mean)`, bounded 0.5–1.5. Next week (wk+1) already runs our own model on that game. Weeks after next had never been tested.

Script: `scripts/research_later_weeks.py` (numpy, offline; rows cached in `.cache/research_later_weeks_rows.json.gz`). Numbers: `reports/research_later_weeks.json`. Shipped: `scripts/later_weeks.py` (stdlib), `tests/test_later_weeks.py`.

## Test

- **Origins:** every week w0 of 2021–26 (2021–25 Weeks 2–15, 2026 Weeks 2–9). Every RB/WR/TE with a matrix row at w0 (2,334 player-seasons).
- **Point-in-time:**
  - own_model is fitted on rows before (s, w0), exactly as the walk-forward. Its w0 value matches `own_model_eval.walk` to 4e-15.
  - The volume model is `model.Ctx` cut at w0. Week w0+1 keeps its closing lines (books post a week ahead). Later weeks have their lines removed, so `Data.lines` estimates them from each side's scoring before w0, as on the live schedule. Its w0 value matches the matrix row's `vol` within 0.05 on 98.9% of rows.
  - "Own direct" runs the w0 model on the w0 row with week w's game swapped in:
    - the volume model's week;
    - the lines or their estimate, implied points and the products built on it;
    - the opponent's points allowed to the position as of w0;
    - short rest;
    - weather as the average outdoor week of earlier seasons (zero in a dome).
    That is what the board does for next week.
- **Graded:** weeks w0+2 … w0+5 he played for the same team, on league scoring of Sleeper's stat lines (graded rows as everywhere: played, level 3+): **59,606 rows**. Byes and missed games are handled the same way in every method: not graded.
  - The level is the median (MAE). The board's sums use the mean; the methods are linear, so the same weights apply.
- **Scoring:** paired, clustered by the target team-game, seasons at equal weight, `own_model.adopt_verdict`.

## Results (h = 2–5 pooled; % of MAE vs the live method, + = better)

L = own level at w0, N = own direct at w0+1 (the board's next week), V = volume model.

| Method | MAE | vs live | z | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|
| (a) **live**: V(w) × clip(L/V(w0), 0.5, 1.5) | 4.920 | | | | | | | | |
| (d) L × clip(V(w)/V(w0), 0.75, 1.30) (the QB method) | 4.907 | +0.14% | 1.3 | −0.17 | +0.87 | +1.07 | −0.10 | +0.30 | −1.01 |
| N × clip(V(w)/V(w0+1), 0.75, 1.30) | 4.903 | +0.25% | 2.0 | −0.15 | +0.95 | +1.11 | +0.22 | +0.20 | −0.72 |
| (c) L held flat | 4.895 | +0.45% | 3.3 | −0.13 | +1.02 | +1.10 | +0.30 | +0.68 | −0.21 |
| (b) N held flat | 4.887 | +0.62% | 4.3 | +0.12 | +1.29 | +1.21 | +0.57 | +0.55 | +0.03 |
| own direct on week w (estimated lines) | 4.885 | +0.63% | 4.0 | +0.06 | +1.12 | +1.29 | +0.41 | +1.14 | −0.17 |
| own on a neutral game, held | 4.879 | +0.76% | 4.9 | +0.19 | +1.10 | +1.51 | +0.55 | +1.15 | +0.12 |
| **(N + neutral) / 2, held (adopted)** | **4.872** | **+0.91%** | **6.3** | +0.50 | +1.42 | +1.55 | +0.73 | +1.01 | +0.29 |
| (N + direct + neutral) / 3 ("tri") | 4.869 | +0.96% | 6.8 | +0.60 | +1.47 | +1.59 | +0.75 | +1.16 | +0.28 |
| (e) N shrunk toward his season average (λ per horizon from earlier seasons, 0.25–0.6) | 4.871 | +0.91% | 5.9 | +0.12 | +1.65 | +1.33 | +1.15 | +1.16 | +0.11 |
| stack: weights on N, direct, neutral, season average per horizon, fitted on earlier seasons | 4.858 | +1.19% | 7.9 | +0.60 | +1.78 | +1.56 | +1.24 | +1.58 | +0.45 |
| rolling pick (each season the best method on the seasons before; tri in 2022, stack from 2023) | 4.866 | +1.04% | 7.6 | 0 | +1.47 | +1.56 | +1.24 | +1.58 | +0.45 |

Also tried: unclipped and square-root ratios (+0.14% / +0.46%); (L + N)/2 (+0.72%); week w's game effect at 25/50/75% (+0.87 / +0.88 / +0.80%); next-week weight 0.25 / 0.75 (+0.89 / +0.81%).

**By horizon (adopted vs live):**

| h | 2 | 3 | 4 | 5 |
|---|---|---|---|---|
| rows | 17,359 | 15,539 | 14,073 | 12,635 |
| vs live | +1.22% (z 6.2) | +0.66% (z 3.5) | +0.87% (z 4.2) | +0.82% (z 3.5) |

**By position (adopted vs live):**

| | Rows | vs live | z | Seasons | 2026 | Verdict alone |
|---|---|---|---|---|---|---|
| RB | 17,496 | +1.47% | 5.1 | 5 of 6 | −0.85% (z −1.03) | misses: 2026 worse (sound path needs z ≥ −1.0) |
| WR | 28,743 | +0.59% | 3.0 | 6 of 6 | +0.58% | 2-SE |
| TE | 13,367 | +0.70% | 2.3 | 6 of 6 | +1.40% | 2-SE |

## What it says

- **The volume model's week-to-week moves make later weeks worse.**
  - Holding our own level flat beats scaling it by the volume model's ratio (L flat +0.45% vs ratio +0.14%; −1.0% on 2026).
  - The live method was the worst of all methods that use our own level. Part of that is the level (k mixes the volume model's level in at 0.5–1.5×); part is the week-to-week ratio.
- **A later week's game adds little.**
  - Lines after next week are an estimate from scoring. Our model run on them (direct) is no better than next week's value held flat.
  - A neutral game is better than either: next week's real lines describe next week's game.
  - Averaging next week (real lines: team quality plus next week's matchup) with a neutral game keeps half of what the lines say about the team and drops half of one game's matchup.
- **What's left is small.**
  - The week-specific term (tri) adds +0.06% (z 1.8).
  - The stack's season-average term adds +0.29% (z 3.5, ahead in all six seasons).
  - Both are under the 0.5% floor.

## Verdict

- **Adopted: (N + neutral) / 2, held flat for every week after next; byes stay empty.**
  - 2-SE path pooled: +0.91%, z 6.3, better in all six seasons, 2026 +0.29%.
  - Against holding next week flat: +0.29% (z 6.1, all six seasons).
  - Against the alternatives:
    - tri: −0.06% (z −1.8);
    - stack: −0.29% (z −3.5);
    - next-week weight 0.25: +0.02% (z 0.8);
    - next-week weight 0.75: +0.09% (z 3.9).
  - It is chosen over tri and the stack because neither clears the 0.5% floor against it, and it is much simpler. It needs one extra own_model run per player (the neutral row) and no per-week game inputs or fitted weights.
- **RB is the one soft spot:** +1.47% pooled, but −0.85% on 2026 (z −1.03). On its own, RB would miss the sound path by 0.03 SE.
  - The stack is the only method level with live at RB in 2026 (−0.14%), and tri gets −0.61%.
  - Watch RB 2026 as the season grows.
- **Challengers:**
  - stack (+0.29% over the adopted, all six seasons, under the floor);
  - tri (+0.06%).
- **h = 1** (reference): the board's next week, our own model on that game, is +1.52% over the live method's next week (z 7.5). It stays as it is.
- **Bias:** on the median scale the adopted later weeks sit 1.51 points under the average outcome (48.5% score under), as the median level does. The board sums the mean.

## Hook for `model.py` (not edited here)

1. **`matrix.live`**, in the per-row loop after `om_v` (own_models and the row are there): our own model on a neutral game, on the mean scale.
   ```python
   neutral = None
   if own_models is not None and r["pos"] in later_weeks.POSITIONS:
       try:
           nv_, nc_ = own_models.predict(later_weeks.neutral_row(r))
           neutral = None if nv_ is None else own_model.mean_of(nv_, nc_)
       except Exception:  # noqa: BLE001
           neutral = None
   # out[r["sleeper_id"]]: add "neutral": None if neutral is None else round(neutral, 2)
   ```
2. **`model.build_board`**, in the `for p in players` loop after the `next_direct` block. This replaces the later weeks of `ctx.skill_ros(prof, wk, k)`; this week and next are unchanged, and byes come from the schedule as now.
   ```python
   if p["ros"] and p["pos"] in SKILL:
       import later_weeks as LW
       nv = ctx.next_values.get(p["id"])
       weekly = LW.weekly(p["ros"]["weekly"], wk,
                          next_v=nv.get("mean", nv["healthy"]) if nv else None,
                          neutral_v=m.get("neutral"), level_v=m.get("mean", m["healthy"]))
       p["ros"] = {**ctx.ros(weekly), **{k: v for k, v in p["ros"].items() if k not in ("value", "playoff_avg", "byes", "weekly")},
                   "weekly": weekly, "later": "own_neutral"}
   ```
   - N and the neutral value must come from the same model; the test used our own model for both.
   - If RB/WR/TE values are still the matrix design (switch off), use own_model's mean for next week too, not the matrix's.
   - Without a neutral value, later weeks hold next week's value (+0.62% vs live). Without next week (a bye, or `FAST_BUILD`), they use this week's level.
3. **Same rule elsewhere:** `scripts/waivers.py` (~line 1127) scales free agents' `skill_ros` weekly by k the same way. It should use `later_weeks.weekly` too. `future.py`, `trades.py`, `league_sim.py` and `bid_value.py` read `ros.weekly` and need no change.
4. **CLAUDE.md "How v1 applies the rules: Rest of season":** replace "the volume model's later weeks, scaled by how the matrix rates the player this week (bounded to 0.5–1.5×)" with "next week from our own model on that game; later weeks the average of next week's value and our own model on a neutral game (`scripts/later_weeks.py`, `reports/research_later_weeks.md`)".
