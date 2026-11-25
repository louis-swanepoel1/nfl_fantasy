# QB passing: where our own QB projection loses to Sleeper's, and what closes it

Built by `scripts/qb_pass_eval.py` (offline; numpy). The numbers are in `reports/qb_passing.json`.

- **Rows:** every QB row of the decision matrix that played with a projection of 3+ (`qb_proj_eval.graded`): 2021–2025 Weeks 2–18 and 2026 Weeks 2–10. That is 3,069 rows, 277 of them in 2026.
- **Models compared:**
  - "own" is the live QB design: matrix ridge plus median offsets, refitted every week on all earlier weeks.
  - "raw" is `qb_proj`'s `qb_own` as is.
  - "Sleeper" is Sleeper's projection.
- **Protocol (rolling origin):** each season Y from 2021 to 2026 is predicted walk-forward. The calibration uses earlier seasons only. Grids are chosen per season on the seasons before Y.
- **Gains:** `stats.paired_diff`, clustered by team-game. Positive means the change is more accurate.
- **Adoption rule:**
  - the pooled gain is above 2 SE and at least 0.5% of error;
  - it wins, or ties within 1 SE, in at least 4 of the 6 seasons;
  - it is not worse on 2026.
- **Expected starter** is `qb_context`'s pre-kickoff pick. "Non-starters" are every other QB row that played.

## 1. Where the gap is (before this study)

| Season | Rows | Sleeper MAE | Own MAE | Own vs Sleeper | Expected starters only |
|---|---|---|---|---|---|
| 2021 | 564 | 8.767 | 8.475 | +0.29 ± 0.29 (+3.3%) | +0.94 ± 0.27 (+9.8%) |
| 2022 | 530 | 7.750 | 7.453 | +0.30 ± 0.19 (+3.8%) | +0.32 ± 0.19 (+4.0%) |
| 2023 | 569 | 7.492 | 7.907 | −0.41 ± 0.16 (−5.5%) | −0.05 ± 0.13 (−0.6%) |
| 2024 | 565 | 7.904 | 8.180 | −0.28 ± 0.16 (−3.5%) | +0.02 ± 0.11 (+0.2%) |
| 2025 | 564 | 7.945 | 8.082 | −0.14 ± 0.13 (−1.7%) | +0.12 ± 0.13 (+1.4%) |
| 2026 | 277 | 8.032 | 8.390 | −0.36 ± 0.15 (−4.5%) | −0.07 ± 0.14 (−0.8%) |
| **pooled** | 3,069 | 7.979 | 8.059 | −0.08 ± 0.08 (−1.0%) | **+0.23 ± 0.07 (+2.7%, z 3.2)** |

- **On expected starters we already beat Sleeper.** Pooled over 2021–2026 we are 2.7% better, ahead in 4 of the 6 seasons, and level in 2026.
- **The gap is in the non-starter rows.** These are backups who got in, and surprise starts.
  - In 2026 they are 22 of 277 rows, yet they cost 0.29 of the 0.36 points a row (82%).
  - From 2023 to 2025 they cost 0.24–0.38 points a row: all of the gap or more.
  - The worst 2026 rows are backups who only knelt, where the own design said 7–9 and Sleeper said 0: Keenum, Mac Jones, Huntley, Fields and Jalon Daniels.
  - Then come surprise starts that Sleeper knew about and we didn't: Cousins for Mendoza (we said 2.9, Sleeper 14.6, actual 16.4), Shedeur Sanders, Brissett, and McCarthy over Winston.
- **By stat component.** Each component is scored in league points. "Swap" puts Sleeper's component into our total (pooled 2021–25; on expected starters).
  - Passing yards: Sleeper's version is +0.7% on starters. Over all rows it is +3.8%, almost all from knowing who plays.
  - Passing TDs: ours are better. Sleeper with our TDs gains +3.6% on starters (z 6). Sleeper over-projects TDs, at 9.4 against 8.9 actual.
  - Sacks: ours correlate 0.19 with the actual result, Sleeper's 0.07.
  - INTs: level.
  - The 400-yard bonus is over-projected ×2 (0.16 against 0.09 points), but that is noise-sized.
  - Rushing: level.
- **By slice (expected starters, pooled).** We lead in every major slice:
  - pocket QBs +3.7%;
  - mobile QBs −0.9% (n.s., agent B);
  - new team +2.2%;
  - rookies +4.5%;
  - favourites by 7+ +6.2%;
  - underdogs by 7+ +4.5%.

  Fewer than 8 prior games is level (−0.5%).
- **Calibration.** Both models over-project the top: own 25+ is −2.6, Sleeper 25+ is −2.6. Sleeper runs 0.4 points high on starters overall; the own design runs 0.3 low.

## 2. Research (free, point-in-time for us)
- **Volume first** (team plays × pass rate, then the split). DraftSharks: [anatomy of a projection](https://draftsharks.com/article/the-anatomy-of-a-projection), [PROE](https://www.draftsharks.com/article/pass-rate-over-expected?mm-view=app).
  - We have this as the dropback regression on the team, the opponent, the spread, the total and his own recent games.
  - Coach PROE is already a matrix factor and earns little once spread and total are in.
- **Vegas implied totals as the TD anchor.** [Gretch](https://bengretch.substack.com/p/full-2024-projections-for-all-32). We already use TD rate × (implied ÷ league)^1.
- **Efficiency stability.**
  - CPOE is among the stickier QB numbers (year-on-year r about 0.45–0.5; [Sumer](https://sumersports.com/the-zone/cutting-through-noise-to-increase-cpoe-stability/), [nfelo](https://www.nfeloapp.com/analysis/over-expected-explained-what-are-cpoe-ryoe-and-yacoe/)).
  - TD and INT rates are noisy and regress hard ([SI](https://www.si.com/nfl/2018/07/31/fantasy-football-2018-most-predictable-quarterback-stats), [RotoWire](https://www.rotowire.com/football/showArticle.htm?id=16506)).
  - Sack rate is a QB trait and very sticky ([WalterFootball](https://walterfootball.com/whichqbstats.php), [Action Network](https://www.actionnetwork.com/nfl/are-nfl-quarterbacks-responsible-for-sack-quality)). This fits our edge on sacks.
  - Bayesian shrinkage beats career averages ([PFF](https://www.pff.com/news/nfl-pff-quantitative-insights-predicting-passing-offenses-ahead-of-the-playoffs)).
- **What is free for us:** nflverse play-by-play (EPA, CPOE, dropbacks, sacks, scrambles), schedule lines, PFR pressure data (already tested in `reports/qb_defense.md`), and ffopportunity expected points.
- **What isn't:** news on who starts. That is the gap.

## 3. Changes tested (rolling origin, 2021–2026)

Every passing option is scored against the previous settings on identical rows. The grids are chosen per season on earlier seasons only.

| Change | Raw qb_own, pooled (% of error, z) | Own design, pooled (% of error, z) | Seasons ok (own) | Verdict |
|---|---|---|---|---|
| Yards per attempt × implied^0.5 / ^1 (grid) | +0.35% (z 2.5, 6/6) | −0.09% (z −1.2) | 5/6 | no: the own design already has implied, spread and total |
| TD rate × implied^1.5 / ^0.75 (grid) | +0.13% (z 2.8) | +0.06% (z 0.6) | 6/6 | no |
| More shrinkage of TD/INT rates (600, 1,200 attempts) | 0 / −0.52% | −0.20% | 5/6 | no |
| Less shrinkage of yards and sacks (150) | +0.07% | −0.14% | 4/6 | no |
| All-rate shrinkage 150 / 600 (grid) | 0.00% | −0.06% | 5/6 | no (300 stays) |
| Recency half-life of 8 / 16 games | 0.00% | −0.08% | 4/6 | no |
| EPA per dropback as an efficiency multiplier (1, 2) | −0.07% | +0.01% | 4/6 | no (adds nothing beyond YPA and TD rate) |
| 400-yard bonus spread narrower | −0.04% | +0.04% | 5/6 | no |
| This season's league-level drift (16, 48 or 96 games; yards only) | −0.21% | −0.35% (z −2.3) | 3/6 | no: chases noise, worst in 2023 |
| Opponent window 5/12 games, opponent shrinkage 200/800 | 0.00% | −0.11% | 5/6 | no |
| Opponent exponent 0.25 / 0.75 | 0.00% | −0.11% | 5/6 | no (0.5 stays) |
| Team-volume window 4 / 10 games | +0.05% | +0.05% | 6/6 | no |
| Big-favourite drop-off term in volume | −0.01% | +0.11% | 6/6 | no |
| His games 8 / 24 (16 stays) | −0.11% | −0.10% | 5/6 | no |
| Passing combo (yards × implied^1, TD^1.5, team window 10, favourite term) | +0.50% (z 2.4, 6/6) | +0.07% (z 0.3) | 5/6 | raw only; not adopted, since the live design doesn't gain (−0.15% on top of the winner below) |
| **Backup share = weighted median, not mean** | **+1.63% (z 4.9, 5/6, 2026 +1.5%)** | +0.36% (z 1.8) | 6/6 | **passes on qb_own: made the default** |
| Backups on qb_own, own design for starters (mean share) | n/a | −0.45% | 4/6 | no |
| **Median share + backups on qb_own (hook)** | n/a | **+1.36% (z 4.3)** | **6/6** | **passes** |

Design variants:
- **Against the live own design:**
  - lean (qb_own + qb_start) is +0.08%;
  - lean plus li, spread and total is +0.50% (z 1.4);
  - components as separate factors are −0.49%;
  - components + qb_start is +0.25%;
  - own fitted on expected starters only is +0.10% on top of the winner.
- **Verdict:** none clears the bar.

### Per-season result: median backup share + hook, against the live own design

| Season | Before | After | Gain | After vs Sleeper |
|---|---|---|---|---|
| 2021 | 8.475 | 8.283 | +0.193 ± 0.083 (+2.3%) | +0.48 ± 0.29 (+5.5%) |
| 2022 | 7.453 | 7.460 | −0.008 ± 0.047 (−0.1%) | +0.29 ± 0.19 (+3.7%) |
| 2023 | 7.907 | 7.826 | +0.081 ± 0.068 (+1.0%) | −0.33 ± 0.15 (−4.5%) |
| 2024 | 8.180 | 8.142 | +0.039 ± 0.046 (+0.5%) | −0.24 ± 0.16 (−3.0%) |
| 2025 | 8.082 | 7.866 | +0.216 ± 0.053 (+2.7%) | +0.08 ± 0.13 (+1.0%) |
| 2026 | 8.390 | 8.235 | +0.155 ± 0.059 (+1.8%) | −0.20 ± 0.14 (−2.5%) |
| **pooled** | 8.059 | 7.949 | **+0.110 ± 0.026 (+1.36%, z 4.3)** | **+0.03 ± 0.08 (+0.4%)**; expected starters +0.25 ± 0.07 (+2.9%) |

**Honest caveat:** the idea came from a diagnosis that included 2026. Even so, the rule was fixed in advance rather than tuned: MAE is minimised by the median, so the median share was chosen without trying other values. Its weight comes from earlier seasons only.

**Backup shares:**
- Expected starter with no injury status: 0.41 (mean) against **0.09 (median)**.
- Expected starter Questionable: 0.85 against 0.68.
- Most backups who get in only kneel.

## 4. What changed in code
- **`scripts/qb_proj.py`:**
  - `BACKUP_STAT = "median"` is the default: the backup share is the weighted median of actual ÷ projection.
  - New options, all off by default:
    - `YDS_IMPLIED_EXP`;
    - `K_RATE`;
    - `HALF_LIFE`;
    - `B400_SD`;
    - `EPA_EFF`;
    - `DRIFT_K` and `DRIFT_STATS`, with `drift()` (point-in-time).
  - `COMPONENTS` and `component_points()`.
  - The `own_value(row, design_value)` hook.
- **Tests:** `tests/test_qb_proj.py` (class `Passing`):
  - weighted median;
  - median against mean share;
  - the hook;
  - components add up;
  - yards × implied only when on;
  - drift doesn't leak later weeks;
  - recency decay.
- **To rerun:** `python scripts/qb_pass_eval.py [diagnose|improve|designs|extra|extra2]`. Each run takes about 1–10 minutes on cached data.

## 5. Hooks for the chief of staff
1. **`matrix.Models.predict`.** For designs "own" and "own_split", after the median offset, add:
   ```python
   if r["pos"] == "QB": val = qb_proj.own_value(r, val)
   ```
   - The contributions should show `{"factor": "qb_own", "label": "Our QB projection (backup share)"}` alone for those rows.
   - The same hook belongs in `wrap.py`, `challengers.py` and `backtest.py`, wherever "own" is scored.
2. **Re-pack the QB rows.** `qb_own` changed for non-starters, so rebuild them before trusting fits: `python scripts/matrix.py build 2020-2026` and `pack 2020-2025`, or at least refresh `qb_own` for QB rows.
   - Until then, the training rows in `data/training/` and `.cache/matrix_rows_*` carry the old mean-share `qb_own` for backups.
   - With the hook this matters little, because backups bypass the ridge.
3. Keep QB on "own". Make no factor or design additions: none cleared the bar.

## 6. For agent B (availability)
- After this change, the remaining 2026 gap (−2.5%) is about 0.17 of 0.20 points a row from 22 non-starter rows, all of them starter certainty:
  - Cousins for Mendoza (Week 10);
  - Shedeur Sanders (Week 9);
  - Brissett for Beck (Week 10);
  - McCarthy over Winston (Week 6);
  - Bagent and Keenum (Chicago, Weeks 4–5).
- On expected starters we are level in 2026 and +2.9% pooled.
- The backup share now lives in `qb_proj.calibration` (`_backup_share`, the median by starter status). `own_value` routes every non-expected-starter to `qb_own`.
- Any better chance-of-starting should feed `qb_context.expected_starter` or the share, and be scored with the same harness.
- Mobile starters are the one slice where we trail on starters (−0.9%, n.s.): rushing is yours.
