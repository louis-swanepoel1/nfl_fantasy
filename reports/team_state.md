# Team situation: playoff odds, motivation, form

*Built 24 November 2026, before Week 12. Code: `scripts/team_state.py` (runtime, stdlib only),
`scripts/team_state_eval.py` (tuning and calibration), `scripts/team_state_effects.py` (effect tests, numpy).
Raw results: `reports/team_state_calibration.json`, `reports/team_state_effects.json`.*

## Recommendation in one paragraph

**Add none of these factors to `matrix.FACTORS`.** Across 29 team-situation candidates × 4 position groups ×
2 baselines (232 paired tests), **none** improves out-of-sample error enough to count (z > 2 *and* ≥ 0.5% of
MAE). This holds on leave-one-season-out 2020–2025 and on the untouched 2026 Weeks 2–10. The largest
gains are about 0.01% of MAE. Sleeper's projections, plus the spread, total and implied points already in
the matrix, price in playoff stakes, tanking and team form. The playoff odds themselves are well calibrated
and worth **showing** on the board (byes and playoffs view, waiver context). A few biases are large enough to
show as **display-only flags**, or to hand to the agents who own those models (see "Leads"), but none of them
has earned a weight.

## 1. What `team_state(U, season, week)` returns

Each value covers one team and uses only what was known before `week` kicked off: games already played,
that week's posted spreads, and that week's scheduled head coach (a firing is announced before the next
game). Results are cached in `.cache/team_state_{season}_{week}.json` and keyed by the settings.

| Key | Meaning |
|---|---|
| `wins`, `losses`, `pd`, `rating` | Record, point differential, and a ridge power rating (points vs an average team, neutral field) |
| `playoff_prob`, `division_prob`, `bye_prob`, `seed_probs` | From 2,000 simulations of the remaining schedule |
| `eliminated`, `clinched` | Simulated odds below 0.5% / above 99.5%, or a sure-thing math check (`elim_math`, `clinch_math`, `div_clinch_math`) |
| `seed_locked` | Clinched and 95%+ likely to finish at one seed (the "rest starters" risk) |
| `draft_slot_proj`, `top5_pick_prob`, `top10_pick_prob` | Projected draft slot: non-playoff teams 1–18 by record, then playoff teams |
| `tank_signal` | 0–1: top-five-pick probability × how far below 10% the playoff odds are; half weight before Week 8 |
| `form` | Last-3-games point differential a game minus the season's (0 until 4 games) |
| `form_adj` | Last 3 games' margin over what the current rating expected |
| `form_epa`, `epa_pg` | Same as `form`, for net EPA a play (offense minus defense) from nflverse play-by-play (`.cache/team_pbp_{season}.json`) |
| `coach`, `coach_change`, `qb_starters`, `qb_change`, `qb_change_recent`, `last_ot` | Coach and starting-QB changes; overtime last week |
| `bother` | "World of bother": `form_adj` ≤ −7 after 4+ games, or under 10% playoff odds with a coach or QB change (Week 6+) |

### Method

- **Rating.** Ridge least squares on this season's games. Each game's target is 0.7 × the pre-game spread
  + 0.3 × the final margin (capped at ±21), so one fluke result moves a team less. Home field is 2.0
  points. The prior is last season's final rating × 0.7, with 1.5 games of weight. Settings were chosen on
  2021–2023 future-game margins over a grid of 448 combinations: RMSE 13.24 vs 14.15 for "all teams equal".
  On the untouched 2024–2025 seasons the RMSE is **13.75 vs 14.50**.
- **Simulation.** Each remaining game is normal(home field + rating gap, 13 points). This week's games
  (and a Monday-night game still to finish) use the posted spread. Each simulation also draws a rating
  shock per team, with sd 4.0 before any games and 3.5 from mid-season, chosen on 2021–2023 Brier. NFL
  format: seven teams per conference, and the four division winners take seeds 1–4.
- **Simplified tiebreakers:** head-to-head, then division record (same-division ties only), then
  conference record, then point differential, then a coin flip. Strength of victory, strength of schedule
  and the multi-team restart rules are not modelled.
- **Not measurable in free data:** trades (nflverse `trades.csv` lists 3 for 2026, so it is incomplete),
  hot-seat talk, and front-office intent. Coach firings are visible only once they happen. Injuries piling
  up are already in the matrix as `vacated`/`rec_out`.

## 2. Are the playoff odds calibrated? (2020–2025, every team, Weeks 2–18)

3,232 team-weeks. The outcome is whether the team made the real postseason (from nflverse's playoff games).
The Brier score is lower-is-better. "Record only" simulates every remaining game as a coin flip.

| | Brier | Gain vs naive 7/16 (± SE, clustered by team-season) |
|---|---:|---:|
| **Model** | **0.1257** | 0.120 ± 0.011 (z 10.9) |
| Model, no rating shock | 0.1269 | 0.119 ± 0.012 |
| Record only (coin flips) | 0.1301 | 0.116 ± 0.009 |
| Naive (every team 7/16) | 0.2461 | — |

By phase (model / record only): Weeks 2–5 **0.179 / 0.194**, Weeks 6–10 **0.136 / 0.142**, Weeks 11–14
0.116 / 0.114, Weeks 15–18 0.066 / 0.065. The rating earns its keep early in the season. Late in the season
the standings say almost everything and the model ties the coin-flip baseline. Over all weeks the model beats
record-only by 0.0045 ± 0.0046 (z 1.0), which is not significant.
Division-title Brier: 0.108 for the model, 0.116 for record only, 0.188 for the naive 1/4.

Reliability (predicted → actual): 0.1% → 0.0% (n 424) · 2.9% → 0.4% (227) · 9.8% → 13.0% (345) ·
22% → 25% (401) · 40% → 37% (446) · 60% → 61% (464) · 77% → 74% (310) · 90% → 90% (235) ·
97% → 99% (136) · 99.9% → 100% (244).
The **"eliminated" flag was never wrong**: 379 team-weeks under 0.5%, and none made the playoffs.
The **"clinched" flag was never wrong either**: 221 team-weeks, and none missed.

## 3. Do team situations move player scoring?

### Protocol

Every matrix row from 2020 to 2026 was joined to its team's state and its opponent's state: 49,433 rows from
packed history plus cached 2026 Weeks 2–11. Each candidate got three tests:

1. **Accuracy (the gate).** A ridge model on the matrix's factors was fitted with and without the candidate,
   using two baselines: the full factor set, and the projection the chosen design leans on (Sleeper's for
   RB/WR/TE/QB, our own for K/DEF). The tests were leave-one-season-out on 2020–2025, then walk-forward on
   2026 Weeks 2–10. Each compares paired |error| with SEs clustered by team-game (`stats.paired_diff`). A
   candidate passes only if z > 2 and the gain is ≥ 0.5% of MAE, in both.
2. **Bias.** The flagged rows' actual minus projection (Sleeper's, and our volume model's), compared with all
   other rows, on played rows only, with game-clustered SE.
3. **No-shows and rest.** For each of Weeks 17 and 18: players on seed-locked teams against everyone else.
   Non-appearances count as 0 points.

**Candidates:**
- **Own team:** playoff odds, eliminated, eliminated in Week 13+, clinched in Week 17+, seed locked in
  Week 17+, stakes (4p(1−p), Week 12+), tank signal, top-five-pick odds (late), form, form vs rating, EPA
  form, rating, coach change, QB change (recent / any), "bother".
- **Opponent:** rating, form vs rating, eliminated late, tank signal, rest risk.
- **Player:** rookie in Week 10+, rookie on a team under 10% playoff odds.
- **"More":** overtime last week, overtime + short week, west-coast team at a 1 pm ET kickoff, time zones
  crossed, divisional rematch, freezing in Week 14+.

### Accuracy: nothing passes

**0 of 232** candidate tests pass. **0** pass even the leave-one-season-out half alone.

| Candidate (group, baseline) | LOSO 2020–25 gain in MAE (z) | 2026 Wk 2–10 gain (z) |
|---|---:|---:|
| skill · opponent eliminated late (full) | +0.0005 pts (2.9), 0.01% | −0.0013 (−5.1)* |
| K · tank signal (own model) | +0.0125 (2.3), 0.34% | −0.021 (−1.9) |
| skill · playoff odds (full) | −0.0005 (−3.0) | +0.0004 (0.3) |
| skill · form / form vs rating / EPA form (full) | −0.0004 / −0.0009 / −0.0004 | −0.0001 / −0.0007 / −0.0003 |
| skill · tank signal (full) | −0.0004 (−1.3) | +0.0025 (2.4) |
| skill · "bother" (full) | −0.0003 (−1.0) | +0.0010 (1.0) |
| QB · playoff odds (Sleeper) | +0.0074 (0.4) | +0.016 (0.4) |
| DEF · own team eliminated late (own model) | +0.0076 (1.1) | −0.010 (−2.3)* |

MAE is about 4.84 for skill players, 8.2 for QBs, 3.7 for K and 5.0 for DEF, so 0.5% means 0.02–0.04 points.

\* **Late-season flags cannot be confirmed on 2026 yet.** No team was eliminated, clinched or seed-locked
before Week 11. In 2026 those columns are all zero, and the "difference" is only ridge noise; the huge z
values come from tiny, deterministic shifts. These must be re-tested on 2026 Weeks 13–17 once they're played.

### Bias: real but small, or not confirmed

There are about 280 bias tests, so roughly 14 should reach |z| ≥ 2 by chance. Only effects at |z| ≥ 3, or
ones that repeat in 2026, are worth reading. Figures are actual minus projection, in points per game, ±
clustered SE.

| Effect | 2020–2025 | 2026 Wk 2–10 | Read |
|---|---|---|---|
| **QB on a better team** (playoff odds, per SD) vs Sleeper | **+0.65 ± 0.19 (z 3.5)** | +1.18 ± 0.55 (z 2.2) | Real and repeated. Sleeper slightly underrates QBs of contenders, but the accuracy gain is 0.1% of MAE. Hand to `qb_context.py`. |
| **K in freezing Week 14+ games** vs Sleeper / our K model | **−1.87 ± 0.38 (z −4.9)** / −1.37 ± 0.41 (z −3.3), n 86 | none yet | Large, about −20%. Any freezing game: −1.58 / −1.10. Our K model under-discounts cold. Hand to `kdef.py`. |
| **DEF of a team eliminated in Week 13+** vs our model / Sleeper | **−1.28 ± 0.35 (z −3.7)** / −0.83 ± 0.35, n 309 | none yet | Defenses of dead teams fade late, by −19%. Relevant to streaming. Hand to `kdef.py`, and re-test on 2026 Weeks 13–17. |
| **WR rookies, Week 10+** vs Sleeper / our volume model | **+0.59 ± 0.20 (z 3.0)** / +0.71 ± 0.21, n 1,136 | 20 rows | Late-season rookie WRs beat projections by ~9%. On lost teams: +0.66 ± 0.30. Rookies' rising usage is real for WRs, not RBs (−0.43 ± 0.38) or TEs. No accuracy gain. |
| **RB facing a tanking or eliminated opponent** vs Sleeper | +0.22/SD ± 0.07 (z 3.0); eliminated late +0.64 ± 0.25 | −0.21 ± 0.19 | Not confirmed in 2026, which had no eliminated opponents. Watch. |
| Players on eliminated teams, Week 13+ (RB/WR/TE) vs Sleeper | −0.00 ± 0.23 / +0.12 ± 0.18 / +0.08 ± 0.18 | — | **Null.** Skill players on dead teams don't score less than projected. |
| Players on "bother" teams (WR / TE) vs Sleeper | +0.11 ± 0.15 / −0.06 ± 0.13 | **−1.95 ± 0.56 (z −3.5)** / −0.57 ± 0.94 | 2026-only for WRs, with no history behind it. Likely one of the ~14 expected flukes. Watch, don't weight. |
| Team form (RB) vs Sleeper, per SD | −0.11 ± 0.07 | −0.71 ± 0.23 | A hot team's RB *under*-performs, if anything. Not an edge. |
| Coach fired mid-season (WR) vs Sleeper | +0.67 ± 0.34 (z 2.0), n 374 | none | Noise-level. |
| QB change last game (WR) vs Sleeper | −0.37 ± 0.18 (z −2.0) | −0.58 ± 0.59 | Noise-level and small. Sleeper adjusts quickly. |
| West-coast team, 1 pm ET (RB / TE vs our volume model) | −0.65 ± 0.38 / −0.70 ± 0.33 | small n | Weak, and Sleeper's projection absorbs it. |
| Overtime + short week, divisional rematch, time zones | all within ±2 SE, or n < 50 | — | Null. |

### Resting starters (Weeks 17–18, seed-locked teams, 2020–2025)

- **Week 18** (15 team-seasons, 114 player rows with Sleeper ≥ 3): 91% appeared, against 99.6% of other
  players, and they scored **83.5%** of Sleeper's projection against 95%. The gap is −0.91 ± 0.80 pts
  (z −1.1); for WRs it is −1.96 ± 0.87 (z −2.1). Sleeper already projects these players lower (7.6 vs 8.5),
  so it prices in part of the resting.
- **Week 17:** in six seasons only **2 team-seasons** were seed-locked before Week 17.
- **For this league that's nearly moot:** the fantasy playoffs end in Week 17, and a locked seed before Week
  17 is rare. A display flag ("seed locked: may rest") is enough.

### No-shows

Among players Sleeper projected for 8+ points with no injury designation, only 20 of 15,978 rows did not play.
Healthy benching is effectively invisible in this data because Sleeper's projection drops first. "Tank
benching" of veterans can't be measured as no-shows.

## 4. Case studies

### Indianapolis 2026, and Tyler Warren in Week 11

| Before week | Record | Rating | Playoffs | Form | Form vs rating | EPA form | Bother |
|---|---|---:|---:|---:|---:|---:|---|
| 5 | 2-2 | +0.1 | 44% | +5.8 | +6.2 | +0.10 | |
| 8 | 2-5 | −1.3 | 11% | −4.3 | −7.0 | −0.01 | yes |
| 9 | 2-6 | −2.0 | 3.6% | −8.0 | −13.1 | −0.06 | yes |
| 11 | 3-7 | −2.4 | 2.6% | −6.0 | −10.5 | −0.15 | yes |
| 12 | 3-8 | −3.0 | 0.5% | −0.5 | −6.7 | −0.07 | (season baseline now bad) |

- **The collapse is real and visible from Week 8:** a 35-point loss at JAX, then −4, +2 and −23 at HOU. The
  board would have flagged the Colts "in a world of bother" from Week 8 onward.
- **The passing game shrank.** Daniel Jones threw 22 and 27 times in Weeks 10–11 (31–44 in most earlier games), with 3
  interceptions and 252 yards. Warren's target share held at 14–19%, but on a smaller pie: 3 and 5 targets.
- **Before Week 11:** Sleeper had Warren at 11.3, our volume model at **8.8**, and he scored 3.2.
- **Could team state have benched him?** Historically, TEs on "bother" teams score −0.06 ± 0.13 vs Sleeper,
  and TEs on eliminated teams +0.08 ± 0.18. Team state **would not have** justified benching him. The
  signals that pointed down were our own volume model (2.5 points under Sleeper, already on the board) and
  QB form, which `qb_context.py` owns. As a 12.5-point underdog the script said "pass more", and it didn't
  happen: a QB problem, not a motivation problem.

### Miami 2026: an early tank?

- **The case for:** 0-5 to start and 1-9 now. The rating was −4.4 before Week 2 and −6.0 by Week 4.
  Top-five-pick odds were 60% before Week 3 and 79% by Week 6, and the tank signal was 0.15 by Week 3, 0.38 by
  Week 6 and 0.91 now. They're eliminated.
- **The case against a deliberate tank, in measurable data:**
  - The head coach is the same throughout (Jeff Hafley).
  - Malik Willis started Weeks 1–9 and the switch to Kyle McCord came only in Week 10.
  - Rookies' share of offensive skill and QB snaps stayed flat at 31–40% every week, with no rise.
  - Against the spread, Miami lost by about 3.9 points a game more than the market expected in Weeks 1–5,
    then beat it by about 1.4 in Weeks 7–11. A 5-game ATS average has an SE of about 6, so that's noise.
- **Verdict:** a bad team losing roughly as expected, not one whose usage or effort changed in the data. If
  front-office intent was to tank, it showed in the roster built before Week 1, which the preseason rating
  (−4.4) already captured.

### Playoff odds for all 32 teams, before Week 12 (2,000 simulations; Monday night's Week 11 game simulated from its spread)

| Conf | Team | W-L | Rating | Playoffs | Division | Bye (#1) | Proj. draft slot | Top-5 pick | Form (pts/g) | Form vs rating | Form EPA/play | Flags |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| AFC | BUF | 9-1 | +6.1 | 99.9% | 97.7% | 43.9% | 29.6 | 0% | +7.2 | +9.5 | +0.19 | clinched (practically) |
| AFC | DEN | 8-2 | +3.7 | 98.4% | 53.7% | 19.4% | 27.7 | 0% | +5.1 | +3.5 | +0.04 |  |
| AFC | CIN | 7-2 | +4.2 | 98.2% | 85.1% | 15.3% | 27.5 | 0% | +5.2 | +6.8 | +0.06 |  |
| AFC | KC | 8-2 | +4.9 | 97.9% | 46.3% | 14.5% | 26.8 | 0% | +13.2 | +14.8 | +0.21 |  |
| AFC | JAX | 7-3 | +5.0 | 97.5% | 90.1% | 6.7% | 25.7 | 0% | -0.3 | +5.0 | -0.01 |  |
| AFC | PIT | 6-4 | +0.5 | 61.3% | 6.8% | 0.2% | 19.9 | 0% | -2.0 | -1.5 | -0.01 |  |
| AFC | CLE | 6-4 | -4.0 | 51.7% | 7.8% | 0.0% | 18.2 | 0% | -3.1 | -1.7 | -0.07 | qb change recent |
| AFC | NE | 5-5 | +1.4 | 49.9% | 2.4% | 0.0% | 17.4 | 0% | -10.6 | -13.9 | -0.15 | bother |
| AFC | HOU | 4-6 | +3.2 | 30.9% | 9.8% | 0.0% | 15.8 | 2% | +10.3 | +8.3 | +0.16 |  |
| AFC | BAL | 4-7 | -0.5 | 8.1% | 0.3% | 0.0% | 11.1 | 9% | -4.6 | -9.1 | -0.07 | qb change recent, bother |
| AFC | LV | 4-7 | -3.3 | 5.0% | 0.0% | 0.0% | 10.7 | 11% | -9.6 | -6.2 | -0.18 |  |
| AFC | NYJ | 3-8 | -4.1 | 0.7% | 0.0% | 0.0% | 7.0 | 39% | -7.8 | -5.4 | -0.18 |  |
| AFC | IND | 3-8 | -3.0 | 0.5% | <0.1% | 0.0% | 7.3 | 35% | -0.5 | -6.7 | -0.07 |  |
| AFC | LAC | 1-9 | -2.6 | 0.1% | 0.0% | 0.0% | 3.9 | 77% | +2.5 | -5.8 | +0.03 | eliminated |
| AFC | TEN | 1-9 | -7.4 | 0.0% | 0.0% | 0.0% | 2.5 | 92% | -5.7 | -3.6 | -0.06 | eliminated |
| AFC | MIA | 1-9 | -5.9 | 0.0% | 0.0% | 0.0% | 2.6 | 91% | -0.4 | -1.0 | +0.05 | eliminated |
| NFC | SF | 9-1 | +4.9 | 99.4% | 88.4% | 61.5% | 29.6 | 0% | +6.3 | +11.6 | +0.12 |  |
| NFC | DET | 8-2 | +3.1 | 90.3% | 42.9% | 17.2% | 26.4 | 0% | +8.2 | +9.5 | +0.16 |  |
| NFC | CHI | 8-2 | +2.6 | 87.6% | 30.0% | 12.5% | 25.7 | 0% | +2.8 | +6.1 | +0.01 |  |
| NFC | MIN | 7-3 | +1.9 | 84.2% | 24.4% | 5.2% | 24.4 | 0% | -9.8 | -4.5 | -0.20 |  |
| NFC | NYG | 6.5-3.5 | -2.9 | 67.9% | 66.9% | 0.5% | 19.9 | 0% | +2.1 | +5.2 | +0.04 |  |
| NFC | CAR | 5-5 | -1.2 | 54.3% | 54.1% | <0.1% | 16.5 | 1% | +1.5 | +0.4 | +0.05 |  |
| NFC | SEA | 6-4 | +4.2 | 48.6% | 7.0% | 1.2% | 20.4 | 0% | -3.1 | -5.0 | +0.01 | qb change recent |
| NFC | LA | 6-4 | +4.4 | 47.9% | 4.7% | 1.5% | 20.0 | 0% | +10.6 | +9.5 | +0.21 |  |
| NFC | GB | 6-4 | +1.0 | 37.9% | 2.6% | 0.3% | 19.1 | 0% | +1.5 | +1.0 | +0.05 |  |
| NFC | TB | 3-7 | -0.6 | 28.5% | 28.5% | 0.0% | 11.9 | 14% | -0.4 | +3.4 | +0.02 |  |
| NFC | DAL | 5-6 | +0.8 | 24.8% | 22.9% | 0.0% | 15.2 | 1% | +4.1 | +3.0 | +0.08 |  |
| NFC | ATL | 3-7 | -2.1 | 11.3% | 11.1% | 0.0% | 9.7 | 21% | -12.6 | -14.1 | -0.22 | bother |
| NFC | WAS | 3.5-5.5 | -3.0 | 9.3% | 8.7% | 0.0% | 11.1 | 14% | +7.3 | +6.2 | +0.05 |  |
| NFC | NO | 3-7 | -3.6 | 6.2% | 6.2% | 0.0% | 8.5 | 30% | +0.9 | -1.3 | +0.03 |  |
| NFC | PHI | 3-7 | -3.0 | 1.5% | 1.5% | 0.0% | 8.0 | 32% | -0.3 | -6.8 | +0.04 |  |
| NFC | ARI | 3-8 | -4.7 | <0.1% | 0.0% | 0.0% | 8.1 | 30% | -11.0 | -13.1 | -0.25 | eliminated, qb change recent, bother |

"Clinched" and "eliminated" are practical (simulated above 99.5% or below 0.5%). No team has clinched or
been eliminated mathematically yet. The NYG–WAS tie counts half a win each. Teams in a world of bother right
now: **NE** (−13.9 vs rating over the last three games), **ATL** (−14.1), **ARI** (−13.1, with a QB change),
**BAL** (−9.1, with a QB change). **MIN** (−9.8 points a game in form, −0.20 EPA) is close.

## 5. Recommendation

1. **`matrix.FACTORS`: add nothing.** No team-state factor passes the gate for any position. Recorded as
   tried and dropped (this file, and `reports/team_state_effects.json`).
2. **Show, without weight** (live-only context, like expert ranks):
   - Playoff, division and bye odds and projected draft slot, on the Byes and playoffs view.
   - "Eliminated", "seed locked: may rest (Week 17+)", "in a world of bother" and "QB/coach change" badges
     beside each player's team.
   - Use `playoff_prob` and `seed_locked` in the waiver rationale for Weeks 15–17, as context only.
3. **Leads for the model owners** (bias is significant, but the accuracy gate is not met at matrix level):
   - **`kdef.py`, kicker:** freezing games cost about 1.1–1.4 points more than our K model allows (z −2.6 to
     −3.3). Worth a K-specific test of a stronger `cold` term.
   - **`kdef.py`, defense:** the defense of a team eliminated in Week 13+ scores −1.28 ± 0.35 vs our model.
     Re-test on 2026 Weeks 13–17. If it holds, it matters for DEF streaming (the threshold is +1.5).
   - **`qb_context.py`:** QBs on contenders beat Sleeper by +0.65 points per SD of playoff odds, and again in
     2026. It's small, and the 2026 confirmation is weak (z 2.2).
   - **Rookie WRs late in the season:** +0.59 ± 0.20 vs Sleeper. Re-test once 2026 Weeks 10–17 are in.
4. **Re-run before the 2027 season**, and on 2026 Weeks 13–17 when they're played:
   `python scripts/team_state_effects.py`. The late-season flags have no 2026 rows yet.

## Reproduce

```
ln -s <main checkout>/.cache .cache
python scripts/team_state_eval.py tune         # rating grid (2021-2023) and 2024-2025 holdout RMSE
python scripts/team_state_eval.py calibrate    # Brier and reliability 2020-2025 -> reports/team_state_calibration.json
python scripts/team_state_eval.py build        # cache team_state for every week 2020-2026 (about 7 min)
python scripts/team_state_effects.py           # bias, rest and accuracy tests -> reports/team_state_effects.json
python scripts/team_state.py                   # today's 32-team table
python -m unittest tests.test_team_state       # 15 offline tests
```
