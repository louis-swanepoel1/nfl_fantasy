# Defense projections: does the opposing QB help?

**Question:** our defense model (opponent implied points plus the defense's recent sacks and takeaways) is already our best model against Sleeper. Does it improve if it also knows the opposing quarterback, or whether the defense's own team has been eliminated late in the season?

**Answer: no, not by enough to adopt.** No term clears the bar (more than 2 SE and at least 0.5% of error, on 2025 and again on 2026). The bar is a parameter: `python scripts/kdef_eval.py --z 2 --pct 0.5`. The default `DefenseModel` is unchanged.

`DefenseModel(ctx, extra=..., extra_names=...)` now accepts optional challenger terms, so a term can be wired in once it clears the bar. The default behaviour is identical and covered by tests.

## Method

The evaluation joins every DEF row of the decision matrix (2020–2026) to the following, all known before kickoff:

- **The opposing QB.** From `qb_context` and `qb_proj`, for the opponent's expected starter:
  - his quality (`opp_q`) and EPA per dropback (`opp_epa`);
  - whether he is new (`opp_new`), or a backup at least 10% worse than the team's recent QB (`opp_backup`);
  - his projected sacks (`opp_sacks`), interceptions plus fumbles lost (`opp_to`) and fantasy points (`opp_qbpts`).
- **Elimination.** `elim_late`: the defense's own team is eliminated and it is Week 13 or later. This comes from the `team_state` finding of −1.28 ± 0.35 for those defenses.

Each variant is the current model plus Σ c·(z − mean). The c values are refitted every week, walk-forward, on the residuals of all earlier rows, with seasons weighted as in the matrix. Selection is on 2025 Weeks 2–18; confirmation is on 2026 Weeks 2–10, untouched. SEs come from `stats.paired_diff`, clustered by team-game.

## Accuracy (MAE gain over the current model; positive is better)

**Baseline: current model against Sleeper**

| season | rows | current model MAE | Sleeper MAE | current model's edge |
|---|---|---|---|---|
| 2025 | 512 | 5.05 | 5.12 | +1.4% (1.6 SE) |
| 2026 | 268 | 4.61 | 4.77 | +3.4% (2.3 SE) |

**Gain from each added term**

| term | 2025 | 2026 |
|---|---|---|
| opp_q | −0.05% | +0.10% |
| opp_epa (c ≈ −2.8, the expected direction) | −0.08% | −0.14% |
| opp_new | −0.09% | −0.70% |
| opp_backup | +0.04% | −0.36% |
| opp_sacks (c ≈ +0.8) | +0.14% | +0.17% |
| opp_to | −0.22% | −0.12% |
| opp_qbpts | −0.06% | −0.23% |
| opp_q + opp_sacks + opp_to | −0.18% | −0.15% |
| **elim_late** (c ≈ −1.1 points) | **+0.71% (1.4 SE)** | no Week 13+ rows yet |

**Elimination in Weeks 13–18 only:**

- 2025: +0.105 ± 0.069 (+2.2%, 1.5 SE, n 188).
- Pooled 2021–24 holdout: +0.54% (1.0 SE, n 736).

The direction is consistent, but the evidence is weaker than the in-sample −1.28 ± 0.35. It cannot be confirmed on 2026 until Weeks 13–17 are played.

**Why the opposing QB adds nothing:** the opponent's implied points already price him in. The lines move when a backup starts.

## Stream decisions

For every roster in the league each week, the model picks the top-projected free-agent defense. It streams when that defense projects at least 1.5 points more than the roster's started defense (rule 8). Points gained are the streamed defense's actual points minus those of the defense it replaced.

| | 2025: 190 roster-weeks | 2026: 108 roster-weeks |
|---|---|---|
| Current model | 37 streams, 76% beat the defense they replaced, **+0.71 pts per roster-week** | 26 streams, 42% hit, **−0.02 pts per roster-week** |
| Best variant against current | opp_sacks: +0.51 ± 0.48 | opp_epa + opp_new: +0.36 ± 0.20 |

These samples are tiny, and no variant is distinguishable from the current model. Streaming at the 1.5-point margin paid in 2025 and broke even in 2026.

## Recommendation

1. Keep `DefenseModel` as it is.
2. Re-test `elim_late` on 2026 Weeks 13–17 as a challenger. The hook is `DefenseModel(ctx, extra=lambda s, w, t: {"elim_late": ...}, extra_names=("elim_late",))`. Adopt it only if it then clears the bar.
3. Optional: show the opposing QB on defense streaming cards as context (starter, new or backup, quality), with no weight.

**Files:**
- `scripts/kdef.py`: `DefenseModel` only; the `extra` hook is off by default.
- `scripts/kdef_eval.py`: the evaluation.
- `tests/test_kdef.py`: three new tests (identical when off, learns a real term, point-in-time).
- `reports/kdef_qb.json`: the numbers.
