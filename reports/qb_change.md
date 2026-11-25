# Receivers across a QB change, QB quality on receiver efficiency, mid-season starters

Built by `scripts/qb_change_eval.py` (offline; numpy). The numbers are in `reports/qb_change.json`. To rerun: `python scripts/qb_change_eval.py` (about 15 minutes), or add `prog` to rerun the progression part only.

**Protocol: rolling origin over 2021–2026.**
- Every game is predicted from earlier games only, and any setting is chosen on earlier seasons.
- SEs are paired and clustered by team-game.
- **Adoption rule:**
  - the pooled gain is above 2 SE and at least 0.5% of error;
  - it wins, or ties within 1 SE, in 4 of the 6 seasons;
  - it is not worse on 2026.

**Rows.**
- WR and TE games (snap share 20%+) with 2+ healthy earlier games for the team this season: 15,511 rows.
- 4,142 of them are QB-change rows: the last-4 window, or the game's expected starter (`qb_context`, before kickoff), spans two or more QBs.

**Two ways of scoring.**
1. **Standalone:** expected targets = share × the team's last-5 targets, and points = targets × his points per target.
2. **The decision matrix:** the matrix's `vol` is scaled by variant share ÷ current share. RB/WR/TE are refitted walk-forward with the chosen designs (`calibrate.walk`), and separately with the "own" design.

## 1. Is target share a receiver trait that survives a QB change? Yes.

Standalone expected targets (and points), against the current window (last 4 healthy games weighted 4/3/2/1, 45+ pass games ×0.5):

| Window | QB-change rows: targets | QB-change rows: points | All rows: targets | All rows: points |
|---|---|---|---|---|
| Season to date (target-weighted) | +3.3% (z 4.7) | +2.9% | +2.9% | +2.4% |
| **Blend: 0.25 × current + 0.75 × season to date** | **+3.2% (z 6.3)** | **+2.4%** | **+2.8% (z 12)** | **+2.0%** |
| Pre-change games only | +0.2% | +1.3% | +1.6% | +1.6% |
| Same QB only, shrunk to season (k = 4) | +2.7% | +1.8% | +2.4% | +1.6% |
| Equal weights, last 4 | +0.3% | +0.6% | +0.7% | +0.6% |
| Last 8, weights 8..1 | +2.8% | +1.9% | +2.4% | +1.5% |

- **Pre-change share predicts a post-change game as well as the current window does** (+0.2% on targets). So share is mostly the receiver's own.
- **The best predictor is his whole season, QB change or not.** The gain from the season-to-date share is the same on same-QB rows (+2.8% targets) as on QB-change rows (+3.3%). The last-4 window weighted to the latest game is simply noisy.
- **Rolling choice:** every season from 2021 chose blend 0.25 for targets and season to date for points.

Per season, blend 0.25 on all rows (expected targets):

| 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | pooled |
|---|---|---|---|---|---|---|
| +3.0% | +3.6% | +2.8% | +2.4% | +2.8% | +2.1% | +0.059 ± 0.005 targets (+2.8%) |

Points, all rows: 2.5, 2.1, 1.6, 2.0, 1.8 and 2.0% for 2021–2026; pooled +2.0%. On QB-change rows in 2026 alone the targets gain is only +0.2% (318 rows).

**In the decision matrix: no measurable effect.**
- With the chosen designs, every window is within ±0.03% (largest z 1.0).
- With the own design (no Sleeper):
  - blend 0.5 is +0.06% (z 1.5), and +0.13% on QB-change rows;
  - season to date is −0.11%;
  - pre-change only is −0.25%.
- Sleeper's projection, `recent`, `xfp` and `snap4` already carry what the season-to-date share adds.
- **Verdict:** no `model.role` change passes on the matrix.

**The change if you want it anyway.** It passes for the board's displayed expected targets and target share (rule 1 display) and for the no-matrix fallback. It applies to WR/TE target share; RB carries were not tested. It conflicts with CLAUDE.md rule 1 as written ("last four healthy games, weighted to recent"), so it is the owner's call.

In `model.role`, after `share` is computed, add:

```python
season_games = [g for g in healthy if g["season"] == d.season]
sw = [NOISE_WEIGHT if g["noise"] else 1.0 for g in season_games]
season_share = sum(w * g["share"] for w, g in zip(sw, season_games)) / (sum(sw) or 1)
if season_games:
    share = ROLE_BLEND * share + (1 - ROLE_BLEND) * season_share   # ROLE_BLEND = 0.25
```

## 2. QB quality on receiver efficiency (separated from share): not worth a weight
- **Points per target × (the starter's quality ÷ quality behind his targets)^e.** Quality is `qb_context`'s passing points per dropback.
  - Standalone, e = 0.5: +0.65% (z 2.2) on QB-change rows, and +0.14% (z 1.7) on all rows.
  - In the matrix: +0.04% on QB-change rows and +0.01% on all rows.
- **Volume × the expected starter's projected dropbacks ÷ the previous starter's (same game, `qb_proj`):** +0.01% in the matrix.
  - The standalone "volume × projected dropbacks ÷ team recent" is +2.0%. That gain comes from `qb_proj`'s spread and total volume model, which the matrix already has, not from the QB.
- **Verdict:** the QB effect is real but small, and Sleeper and the lines price it in. This matches `reports/qb_context.md`.

## 3. Do mid-season starters improve over their first starts? No, beyond noise
Residuals are actual minus `qb_proj`'s projection made as if he were the starter; the efficiency residuals are against his own shrunk prior.

| Group | Starts 1–2 | Starts 3–4 | Starts 5–6 | Starts 7–8 | Slope per log(start) |
|---|---|---|---|---|---|
| Takeovers, planned (expected starter before kickoff; n 479), points | −0.6 ± 0.7 | +1.4 ± 0.8 | +0.2 ± 1.0 | −0.1 ± 1.1 | +0.71 ± 0.60 |
| Same, EPA/dropback | +0.050 | +0.058 | +0.007 | +0.098 | +0.002 ± 0.017 |
| Same, yards per attempt | +0.50 | +0.46 | +0.10 | +0.50 | −0.05 ± 0.12 |
| Week 1 starters (control), points | +0.9 | +0.8 | +0.7 | +1.7 | +0.08 ± 0.29 |

- **Same-QB panel** (6+ starts; starts 4–6 minus 1–3): takeovers' EPA is −0.014 ± 0.031, YPA −0.08 ± 0.18, points +0.25 ± 1.07. Against Week 1 starters the differences are EPA −0.019 ± 0.035 and points +0.5 ± 1.2.
- **Sacks and completion rate:** flat.
- The apparent early dip in all takeovers (−1.5 points in starts 1–2) comes from unplanned relief appearances (−2.4). Those are not projectable before kickoff.
- **A shrunk ramp in `qb_proj`** (points + c·(log k − mean), c from earlier seasons, planned takeovers) is −0.32% ± 0.85% pooled. Rejected; `qb_proj` is unchanged.

## DeVonta Smith (PHI)
- **Week 11 (Milton, 21 attempts):**
  - share predicted 0.329 by every window (all of them pre-Milton), against an actual 0.571 (12 targets);
  - Milton's quality 0.68 against 0.86 behind Smith's targets, so efficiency × ratio^0.5 = 0.89.
- **Week 12, expected starter Milton.** His window is W11 0.571 (Milton), W6 0.318 (McKee), and W3 0.320, W2 0.382, W1 0.273 (Hurts). With the team averaging 32.6 targets over its last 5:

| Window | Share | Expected targets |
|---|---|---|
| Current `model.role` | 0.445 | 14.5 |
| Blend 0.25 | 0.396 | 12.9 |
| Season to date | 0.379 | 12.4 |
| Season to date, target-weighted | 0.363 | 11.8 |
| Pre-change | 0.324 | 10.6 |
| Same QB, k = 4 | 0.418 | 13.6 |
| Last 8 | 0.400 | 13.0 |

- The board's Week 12 matrix row (vol 18.5, Sleeper 14.45) was built before Week 11's stats.
- **Conclusion:** judge Smith as a receiver, at a share of about 0.36–0.40, rather than on one Milton game. That is what the data supports. In the matrix it barely matters, because Sleeper and `recent` dominate.
