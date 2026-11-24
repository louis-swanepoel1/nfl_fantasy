# QB vs defense: absences, sacks, game script

**Question (owner):** do our QB projections see the defense he faces, and the combination? Daniels (Commanders favoured by 7.5 at an average Cardinals defense) should keep the ball and take sacks; Caleb (Bears, total 55.5 at Detroit) has to force it and will rush more; is Detroit still good without Hutchinson?

**Short answer:** the projection already sees the defense (its sack, yards, TD and INT rates allowed over its last 8 games, half weight) and the game (spread and total drive dropbacks; implied points drive TDs). Nothing tested here improved it by the bar, so nothing changes in the projection. The Hutchinson effect is real but small: about +0.1 to +0.3 points for Caleb. It is shown on the board for context.

Code: `scripts/def_absences.py` (runtime, stdlib), `scripts/qb_defense_eval.py` (offline, numpy, about 2.5 minutes), and options in `scripts/qb_proj.py`. All of them are off by default. Tests: `tests/test_def_absences.py`. Numbers: `reports/qb_defense.json`.

## This week (2026 Week 12)

| | our projection | with the absence adjustment (x0.5 / x1) | Sleeper |
|---|---|---|---|
| Caleb Williams, CHI at DET (CHI favoured by 2.5, total 55.5) | 19.5 | 19.6 / 19.75 | 22.0 |
| Jayden Daniels, WAS at ARI (WAS favoured by 7.5, total 42.5) | 17.6 | 17.5 / 17.4 | 23.7 |

**Caleb Williams.**
- Line: 38.7 dropbacks, 2.5 sacks and 19 rushing yards.
- He is sacked on 4.9% of his dropbacks, against a league rate of 6.5%. Detroit's last-8 sack rate is x1.08 the league's.
- Hutchinson led Detroit with 21 pressures in 7 of its last 8 games, 28% of the team's total. Correction to the brief: he left Week 10 after 15% of the snaps and missed Week 11. He is on IR, so he is not on the nflverse report; Sleeper shows IR.
- Together with the defensive backs who are out (Rakestraw, Maddox and others), Detroit is missing 31% of its recent pressures and 20% of its defensive-back snaps.
- What defenses missing that much have allowed (2020–25, shrunk): pressure x0.89, sacks x0.95 (x0.90 before shrinking), INTs x0.93, TDs x1.05 and yards per attempt x1.01. Points allowed showed no measurable change.
- Net effect: Caleb +0.1 to +0.3 points.

**Jayden Daniels.**
- Line: 35.0 dropbacks, 2.5 sacks and 27 rushing yards.
- He is sacked on 7.1% of dropbacks against 6.5% for the league, and Arizona's sack rate is x1.00 the league's.
- No key Arizona rusher or defensive back is out.
- Being favoured by 7.5 costs him only 0.2 dropbacks, because the volume regression's spread coefficient is −0.03 a point once the total and team volume are in.
- Sleeper's 23.7 is far above our 17.6. The difference is Daniels' 2026 form, not the matchup.

**Rushing.** "Has to force it, so he rushes more" is not in the data. Calibrated on 2023–25 starters, QB rushing yards go +0.15 a point of spread (favourites run slightly more, and kneels are included) and −0.10 a point of total. A chasing QB doesn't run more. Adding these terms made rushing projections worse on 2026.

## Defensive absences (`def_absences.py`)

**Who is out, point-in-time:**
- The week's nflverse injury report: Out or Doubtful counts as out, Questionable counts as playing.
- Before that report is out, for the live week only: Sleeper's statuses (IR, Out, PUP, Sus, Doubtful). A replay never sees today's statuses.
- A player who missed the team's last game while off the report counts as out with a learned chance. Such players miss the next game 90% of the time, or 85% if they were listed the week before (2020–25, about 14,000 cases).

**Shares:**
- Each defender's share of the window's pressures (PFR: hurries, hits and sacks) and of its defensive-back snaps.
- `d_rush` is the share held by players out now, minus what players back from a listed absence add. `d_cov` is the same for coverage.
- In 2024–25, `d_rush` averaged 0.12 and was above 0.15 in 32% of team-games.

**Effects (`fit_effects_fe`, the estimate used):**
- Within each defense-season, each game's rates (relative to the offense's quality) are regressed on the shares actually missing that game.
- The fit uses seasons before the one projected, with data-policy weights and the current season left out. SEs are clustered by defense-season, and each coefficient is shrunk by its SE.
- Per unit of share, for projecting 2026 (fit on 2020–25):

| outcome | rushers out | defensive backs out |
|---|---|---|
| pressure rate | −0.42 ± 0.11 | +0.13 ± 0.11 |
| sack rate | −0.32 ± 0.22 | +0.06 ± 0.14 |
| yards per attempt | +0.07 ± 0.07 | +0.02 ± 0.05 |
| TDs per attempt | −0.02 ± 0.25 | +0.33 ± 0.17 |
| INTs per attempt | −0.49 ± 0.35 | −0.27 ± 0.27 |
| points allowed | +0.03 ± 0.10 | +0.05 ± 0.08 |

- For 2025 (fit on 2020–24), sacks were −0.69 ± 0.17 and pressure −0.64 ± 0.12. Adding 2025 weakened both.
- A direct within-team check agrees on direction and size: with a top rusher (18%+ of pressures) certainly out, sack rate fell 0.009 ± 0.008 a dropback (about −13%) and points allowed rose 1.7 ± 1.9.
- The alternative window-expectation fit (`fit_effects`, every game) gave the same signs, weaker and noisier.

## What was tested (walk-forward; selection 2025, confirmation 2026 Weeks 2–10, untouched)

Each variant is compared with the current `qb_proj` on identical rows: 564 QB rows in 2025 and 277 in 2026, every QB who played with a projection of 3 or more. The gain is the mean absolute error reduction, in points. SEs are paired and clustered by team-game (`stats.paired_diff`). The bar is more than 2 SE and at least 0.5% on 2025, and not worse on 2026.

| variant | 2025 | 2026 | verdict |
|---|---|---|---|
| defensive absences in the opponent rates, x0.5 | +0.006 ± 0.012 (+0.07%) | +0.018 ± 0.008 (+0.22%) | no |
| defensive absences, x1 | +0.004 ± 0.023 (+0.05%) | +0.032 ± 0.016 (+0.38%) | no (2026 at 2.0 SE, but under 0.5% and nothing on 2025) |
| absences x1 + sacks from the opponent's pressure rate | +0.013 ± 0.025 (+0.15%) | +0.049 ± 0.020 (+0.58%) | no (not on 2025) |
| (a) sack exponent 0.75 / 1.0 (opponent sack rate weighted more) | −0.02% / −0.05% | 0.00% / −0.03% | no |
| (a) opponent pressure rate in place of its sack rate, ^0.5 / ^1 | +0.05% / +0.07% | +0.11% / +0.22% | no |
| (a) QB sack tendency x opponent interaction, +0.5 / +1 | −0.01% / −0.02% | −0.01% / −0.02% | no |
| (b) rushing calibrated on spread and total, additive / multiplicative | −0.00% / +0.03% | −0.22% (−2.4 SE on starters) / −0.12% | no: worse |
| (c) big-favourite volume term, max(spread − 3, 0) | +0.03% | +0.04% | no |
| (c) passing calibrated on spread and total, additive | +0.08% (starters +1.0%, 1.6 SE) | +0.24% (starters +1.1%, 1.2 SE) | no |
| (c) passing, multiplicative | −0.10% | +1.24% (1.6 SE) | no (not on 2025) |
| (c) passing additive + favourite term | +0.08% | +0.26% | no |

**Components** (expected starters; gain in each stat's error):
- The absence adjustment improved sacks by +0.4% on 2025 and rushing yards by +0.8%, both noise-level.
- The script-passing calibration improved passing yards by 3.2% (3.4 SE) on 2025 and 2.4% (2.0 SE) on 2026. It did not carry through to fantasy points: it helps starters by about 1% and hurts backups.

**Matrix factors** (`opp_rush_out`, `opp_cov_out`: the opposing defense's `d_rush` and `d_cov`). These are ridge fits as in `matrix.fit` (ramp weights), walk-forward:

| design | 2025 | 2026 |
|---|---|---|
| QB: Sleeper recalibrated + factors, vs Sleeper recalibrated | +0.043 ± 0.024 (+0.54%, 1.8 SE) | +0.023 ± 0.048 (+0.29%) |
| QB: the same, vs raw Sleeper (the champion) | −1.22% | −1.14% |
| WR (all) + factors | +0.08% (2.0 SE) | −0.08% |
| TE (split) + factors | +0.01% | +0.24% |

The QB factor comes closest, just under 2 SE on 2025. Even so, a challenger built on it would be "Sleeper recalibrated + factors", and recalibrating Sleeper costs 1.8% against raw Sleeper. It cannot win promotion.

## Recommendation

- **No weight anywhere.** `qb_proj` keeps its settings: `ABS_EXP` 0, and the other new options stay at their defaults, so the projection is unchanged.
- **No challenger registered**, because nothing cleared the bar. If the chief of staff wants the absence factors watched anyway, the group would be `"def_absent": {"positions": ("QB",), "factors": ["opp_rush_out", "opp_cov_out"]}`, filled by `def_absences.add_factors(U, rows)`. Expect it to stay behind raw Sleeper.
- **Display only:** `def_absences.qb_matchup(U, season, week, gsis, team)` gives the board's QB-vs-defense block: who is out, the history multipliers, the script and sack-tendency notes. It never raises and returns None on missing data.

## Limits

- nflverse reports don't list IR players. In history, a fresh IR placement is only seen once he has missed a game (the off-report rule). For example, Hutchinson's absence in Week 11 was invisible to that week's replay. Live boards use Sleeper's IR status.
- Pressures come from PFR charting (2018+). Coverage is measured by defensive-back snap share, not quality, so losing a CB1 and losing a dime back count alike, weighted only by snaps.
- Effects are fitted once per season on earlier seasons. The current season's weeks are not used.
