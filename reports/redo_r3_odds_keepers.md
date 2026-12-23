# Redo R3: league odds and the possible-keeper cut, derived

23 Dec 2026. Owner, 23 Dec: "on all jobs where "no change was needed" for a metric - re-do the research. Our thumb
sucking value can't be what we use. It must be derived from data. I think the test groups are too massive."
Method: `reports/derivation_protocol.md`. Redoes Stage 4 (`reports/stage4_league_odds.md`) and Stage 8
(`reports/stage8_possible_keeper.md`). Nothing live changes: every derived value is wired behind a switch that is off.

- Code: `scripts/dev/redo_r3/odds.py`, `odds_score.py`, `keepers_r3.py`.
- Registry: `reports/registry/redo_r3_odds_keepers.jsonl` (registered before any score; one amendment, section 1.2).
- Tests: `tests/test_redo_r3.py`, in `OFFLINE_TESTS`.

## Summary

| Constant | Today | Derived | 68% interval (95%) | Sound path (pooled / latest / targeted z) | Switch (off) |
|---|---|---|---|---|---|
| `league_sim.TAU` | 48 | **30** | 18–54 (12–96) | +0.5 / +1.0 / +3.3: passes | `league_sim.DERIVED_R3` |
| `league_sim.BLEND` | 0.5 | **0.125** | 0–0.375 (0–0.75) | same test as TAU (one pair) | `league_sim.DERIVED_R3` |
| TAU by weeks left | constant | **constant** | sqrt form −0.7 points (z −1.4), linear −1.6 (z −0.9) | not kept | none |
| `league_sim.NOW_AS_CARD` | off | **on through Week 12, off from Week 13** | weeks 1–12 less 13–14: 2.3 SE | +1.8 / +0.2 / +1.6 on weeks 1–12: passes | `league_sim.DERIVED_R3` |
| keepers' in-season spread | none (c = 0) | **c = 2.0**: SD × sqrt(1 + 2 × share of season left), chance only | 1.75–2.5 (1.25–3.0) | +3.0 / +2.0 / +3.0: passes | `keepers.DERIVED_R3` |
| `keepers.POSSIBLE_P` | 0.25 | **0.23** on the calibrated chance | 0.13–0.35 (0.02–0.48) | +0.3 / **−1.6** / +0.3: fails on the 2025 origin | `keepers.DERIVED_R3_CUT` |
| Cut falling with weeks left | constant | **constant** | early less late 0.12 ± 0.12 (z 1.0) | not kept | none |

- "Latest" is 2026 for the odds and the 2025 origin (2026 outcomes) for keepers. A positive z is better than today.
- **Proposed for switch-on:** `league_sim.DERIVED_R3` and `keepers.DERIVED_R3`.
- **Not proposed:** `keepers.DERIVED_R3_CUT`. 0.23 is the derived value, but its policy test fails one leg. Section 2.3.

## 1. League odds

### 1.1 Data
- Stage 4's replay: this league 2023–26, as-of Weeks 1–14, 4,000 draws, the same draws for every value.
- 36 team-seasons with all three goals decided (2023–25); 48 for playoff odds. 336 head-to-head and 672 median games.
- Objective J: mean Brier skill against naive odds over playoff, title and last place, 2023–25. Log loss beside it.
- Grid: 15 TAU values (0 to 160, step 6 from 0 to 60) × 9 BLEND values (0 to 1, step 0.125) = 135. Stage 4 had 50.
- SEs: bootstrap over team-seasons (season odds) and season-weeks (games). Teams in a season are not independent,
  so these flatter the precision.

### 1.2 TAU and BLEND: three readings

| Reading | TAU | BLEND | Note |
|---|---|---|---|
| Pooled optimum, 2023–25 | 30 | 0.125 | J 12.19% against today's 11.48% |
| Bootstrap of the optimum | median 30, 68% 18–54, 95% 12–96 | median 0.125, 68% 0–0.375, 95% 0–0.75 | today's 48 sits at the 79th percentile |
| Walk-forward pick for 2026 (chosen on 2023–25) | 30 | 0.125 | 2026 playoff skill +1.8 ± 1.8 points (z 1.0) |
| Walk-forward, earlier folds | 42 (2024 and 2025) | 0.375 | 2024 −0.1 ± 0.8; 2025 +0.9 ± 0.8 |
| Leave one season out | 24, 18, 42 | 0.125, 0.125, 0.375 | 2023 −0.2; 2024 −3.7; 2025 +0.9 |
| Plateau centre | 42 | 0.5 | not a reading: see below |

- **The plateau is the whole grid.** 133 of 135 values are within 1 paired SE of the best, so its centre is the
  grid's own median and reads nothing from the data.
- **Amendment, recorded before the re-score.** The registered rule gave the plateau centre when the folds disagreed.
  Amended: when the plateau holds over half the grid, the derived value is the pooled optimum. It is also the pick of
  2023–25 for 2026 and the bootstrap median. The registered rule's (42, 0.5) is +0.2 ± 0.45 points (z 0.4).
- **Today's values are inside the 68% interval** (TAU) and just outside it (BLEND 0.5 against 0–0.375). They are the
  control, not the derived value.

Around the optimum (J, %; bold the optimum, italic today's):

| TAU \ BLEND | 0 | 0.125 | 0.25 | 0.375 | 0.5 | 0.625 | 0.75 |
|---|---|---|---|---|---|---|---|
| 18 | 11.63 | 11.67 | 11.50 | 11.09 | 10.59 | 9.86 | 8.99 |
| 24 | 12.07 | 12.17 | 12.01 | 11.77 | 11.35 | 10.85 | 10.27 |
| 30 | 12.08 | **12.19** | 12.14 | 11.97 | 11.70 | 11.36 | 10.90 |
| 36 | 11.85 | 11.94 | 12.03 | 11.95 | 11.81 | 11.54 | 11.22 |
| 42 | 11.63 | 11.73 | 11.81 | 11.80 | 11.68 | 11.54 | 11.26 |
| 48 | 11.40 | 11.49 | 11.50 | 11.53 | *11.48* | 11.39 | 11.19 |
| 54 | 11.17 | 11.26 | 11.30 | 11.35 | 11.32 | 11.27 | 11.15 |
| 60 | 10.97 | 11.06 | 11.11 | 11.12 | 11.13 | 11.10 | 11.01 |

### 1.3 Sound path: (30, 0.125) against (48, 0.5)

| Test | Derived | Today | Difference | z |
|---|---|---|---|---|
| Pooled J, 2023–25 | 12.19% | 11.48% | +0.71 ± 1.56 points | +0.5 |
| By season | | | 2023 +0.03; 2024 −0.79; 2025 +2.89 | |
| 2026 playoff skill | | | +1.8 ± 1.8 points | +1.0 |
| Targeted: this week's games, Brier | 0.2367 | 0.2408 | −0.0041 ± 0.0012 | +3.3 |
| Head to head / median game | 0.2361 / 0.2370 | 0.2400 / 0.2412 | −0.0039 / −0.0042 | +1.8 / +3.4 |
| 2026 games | 0.2327 | 0.2353 | −0.0025 ± 0.0023 | +1.1 |
| Log loss, season odds / games | | | +0.39 ± 0.40 points / −0.0088 ± 0.0026 | +1.0 / +3.5 |

All three legs are at or above −1: **passes**. The season odds are level; the gain is in this week's games.

### 1.4 Cells

| Cell | Optimum (TAU, BLEND) | 68% TAU | Optimum less pooled, TAU | Derived against today in the cell |
|---|---|---|---|---|
| As-of Weeks 1–6 | 18, 0.25 | 12–42 | −12 ± 17 (z −0.7) | +0.6 ± 1.2 points |
| Weeks 7–12 | 30, 0.125 | 24–48 | 0 | +1.1 ± 1.9 |
| Weeks 13–14 | 160, 0 (grid edge) | 30–160 | +130 ± 56 (z 2.3) | −0.2 ± 3.4 |
| Playoff odds | 24, 0.125 | 12–36 | −6 ± 24 | +1.3 ± 1.3 |
| Title odds | 0, 0.125 | 0–30 | −30 ± 36 | +1.7 ± 1.7 |
| Last-place odds | 72, 0.375 | 36–160 | +42 ± 43 | −0.9 ± 4.0 |
| Playoff odds, 2023–26 | 18, 0.375 | 12–24 (95% 6–36) | | +1.5 ± 1.1 (z 1.3) |

- **One value for every cell.** Only Weeks 13–14 differ by over 2 SE, and it was a grid edge. Extended to TAU 512
  (registered as `late_weeks_cell`), the curve keeps rising (+2.2 ± 6.7 points at 400 against 30, z 0.3), but only in
  2024 (+11.8). It loses in 2023 (−1.8), 2025 (−3.5) and on 2026's playoff odds (−9.9). The cell is 6 season-weeks:
  thin. It borrows the pooled value.
- **On playoff odds over four seasons, today's 48 is outside the 95% interval** (6–36). Title wants less TAU, last
  place more; neither differs from pooled by 1 SE.
- Last-place odds: derived against today −0.9 ± 4.0 points. Three last places cannot rank values.

### 1.5 TAU by weeks left
- Tested: TAU × (regular weeks left / 14)^a, a = 0.5 (the brief's form) and a = 1, same TAU grid, four BLENDs.
- Best sqrt form (TAU 42, BLEND 0.25): J 11.43% against the best constant's 12.14%. −0.70 ± 0.52 points with both
  re-picked in every bootstrap draw (z −1.4); worse in all three seasons.
- Best linear form (TAU 54, BLEND 0): 10.58%, −1.56 ± 1.66 (z −0.9); worse in all three seasons.
- **TAU does not shrink as weeks are played.** The cells say the same: the late weeks want more, not less.

### 1.6 `NOW_AS_CARD`, registered as a primary
The coming week drawn with no strength offset and no form blend. Brier on this week's 1,008 games, card less not:

| Where | n | At today's (48, 0.5) | z | At the derived (30, 0.125) | z |
|---|---|---|---|---|---|
| All weeks | 1,008 | −0.0053 ± 0.0029 | +1.8 | −0.0012 ± 0.0018 | +0.7 |
| 2026 | 252 | −0.0034 ± 0.0053 | +0.7 | −0.0009 ± 0.0034 | +0.3 |
| Targeted (chances differ by 3+ points) | 735 / 575 | −0.0070 ± 0.0039 | +1.8 | −0.0020 ± 0.0029 | +0.7 |
| Weeks 1–6 | 432 | −0.0049 ± 0.0043 | +1.2 | −0.0011 ± 0.0027 | +0.4 |
| Weeks 7–12 | 432 | −0.0110 ± 0.0039 | +2.8 | −0.0050 ± 0.0022 | +2.2 |
| Weeks 13–14 | 144 | +0.0110 ± 0.0092 | −1.2 | +0.0103 ± 0.0056 | −1.8 |
| **Weeks 1–12** | 864 | −0.0080 ± 0.0029 | +2.7 | **−0.0031 ± 0.0018** | **+1.8** |
| Weeks 1–12, 2026 | 216 | −0.0023 ± 0.0056 | +0.4 | −0.0007 ± 0.0037 | +0.2 |
| Weeks 1–12, targeted | 630 / 495 | −0.0104 ± 0.0040 | +2.6 | −0.0047 ± 0.0030 | +1.6 |
| Season odds J | 36 team-seasons | +0.18 ± 0.63 points | +0.3 | −0.05 ± 0.64 | −0.1 |

- **It passes the sound path on all weeks at both settings** (every leg at or above −1).
- **The weeks differ.** Weeks 1–12 less Weeks 13–14: −0.0133 ± 0.0059 at the derived constants (z 2.3; z 2.0 at
  today's). In Weeks 13–14 the card form was worse in 2023 (+0.032), 2024 (+0.004) and 2025 (+0.007), level in 2026.
  Over 2 SE, so by the protocol the cell keeps its own value: **on through Week 12, off from Week 13**.
- The derived constants take most of the card's gain (0.2408 → 0.2367 from the constants; → 0.2355 with the card on
  all weeks). Constants and card together against today's everything: games −0.0053 ± 0.0029 (z 1.8).
- Calibration (card on, all weeks): favourites said 52.5 / 57.4 / 64.6 / 73.9 / 85.8% won 49.0 / 56.5 / 61.5 / 69.1 /
  87.1%. A little over-confident in the middle; today's form never says over 75%.

### 1.7 Playoff weeks (`bracket_odds.simulate`)
- Seasons 2023–25, Weeks 15–17, brackets as they stood before each round, 3,000 draws. The shared cache has no 2026
  playoff matchups. 42 bracket games, 36 title rows and 36 last-place rows with a live chance: **thin**.
- TAU at BLEND 0.5, Brier (title / last / game): 0 → 0.1589 / 0.1957 / 0.2527; 24 → 0.1641 / 0.1842 / 0.2515;
  48 → 0.1677 / 0.1793 / 0.2505; 96 → 0.1690 / 0.1768 / 0.2493. Title wants less, last place more; games are level.
- The nearest grid value to the derived pair (24, 0) against today's: title −0.0149 ± 0.0061 (z +2.5), last
  −0.0004 ± 0.0033, games −0.0009 ± 0.0070. It does not contradict the regular season, so it borrows that value.
- The card form in playoff weeks: title −0.007 ± 0.005 (z +1.4), last +0.005 ± 0.004 (z −1.1), games +0.0035 ± 0.0039
  (z −0.9; Week 15 +0.014, z −1.5). Mixed and thin: it stays off there, as "off from Week 13" already says. A week
  under way is already drawn from what is scored (`live`).
- Seeds were read from Sleeper's own pairings (`odds.infer_rank`); our standings order differs from Sleeper's seeding
  in every season (division winners).

### 1.8 What the switch changes (`league_sim.DERIVED_R3`)
- `simulate` defaults: TAU 30, BLEND 0.125, and the first week as the card when the schedule starts in Weeks 1–12.
  `bracket_block` takes the two constants. Off: today's odds exactly (tested).
- Replayed on this season's league (owner's team, today → derived): before Week 5 playoff odds 38.1% → 37.3%, this
  week 42.7% → 35.5%; before Week 10 38.9% → 23.7%, this week 54.4% → 44.9%; before Week 13 34.5% → 30.1%. Mean
  move in a team's playoff odds 3 to 5 points, largest 15. The team missed the playoffs.
- Stakes, bids and the League page read these odds, so they move with it. No regular-season week is left in 2026.

## 2. Keepers

### 2.1 Data
- Stage 8's replay (`prep.pkl`, `league_rows.pkl`): origins 2022–25, decision weeks 5, 8, 11, 14 and the season's
  end, strict refits. General sample: 38,916 in-season rows on 961 player-seasons (rounds 2–13). League sample:
  523 keepable bench rows, 36 team-seasons (2023–25).
- Objective for the spread: Brier of "worth keeping" (log loss beside it), SEs by bootstrap over player-seasons.
- Objective for the cut: net points a team-season (keeper value held against the freed spot), over team-seasons.

### 2.2 The in-season spread
Form: the SD `p_worth` reads = `sd_proj` × sqrt(1 + c × (1 − share of the season played)). At the season's end
nothing moves.

| Reading | c | Note |
|---|---|---|
| Pooled optimum (Brier and log loss) | 2.0 | Brier 0.15907 → 0.15460 |
| Bootstrap of the optimum | median 2.0, 68% 1.75–2.5, 95% 1.25–3.0 | today's 0 is far outside |
| Plateau centre | 2.0 | plateau 1.5 to 3.0 |
| Walk-forward picks | 0.5 (2023), 1.5 (2024), 2.0 (2025) | pooled held out −0.0051 ± 0.0014 (z 3.6) |

Curve (Brier less today's, z): c 0.5 −0.0023 (4.6); 1.0 −0.0036 (4.0); 1.5 −0.0042 (3.4); **2.0 −0.0045 (3.0)**;
2.5 −0.0044 (2.5); 3.0 −0.0042 (2.1); 4.0 −0.0034 (1.4); 6.0 −0.0010 (0.3); 9.0 +0.0030 (−0.9). It falls on both sides.

Sound path, c = 2.0 against today:

| Test | Rows (player-seasons) | Brier after | Before | z |
|---|---|---|---|---|
| Pooled | 38,916 (961) | 0.1546 | 0.1591 | +3.0 |
| 2025 origin (2026 outcomes) | 10,380 (256) | 0.1607 | 0.1670 | +2.0 |
| Targeted: `p_worth` under 20% today | 24,674 (860) | 0.1137 | 0.1191 | +3.0 |
| Log loss, pooled | | 0.4749 | 0.5024 | +3.6 |
| By origin | | 2022 +0.0011 (z −0.4); 2023 −0.0061; 2024 −0.0069; 2025 −0.0063 | | |

**Passes**, and it also meets the 2-SE path's size bar (2.8% of the error, 3 of 4 origins).

Cells (one c for all: no cell is 2 SE from pooled):

| Cell | Rows (player-seasons) | Optimum c | 68% | Less pooled, z | c = 2.0 against today, z |
|---|---|---|---|---|---|
| Before Week 5 | 8,688 (724) | 2.0 | 1.75–3.0 | 0 | +3.1 |
| Week 8 | 9,732 (811) | 1.75 | 1.25–2.0 | −1.1 | +2.4 |
| Week 11 | 10,104 (842) | 2.0 | 1.5–2.5 | 0 | +2.3 |
| Week 14 | 10,392 (866) | 3.0 | 2.5–4.0 | +1.8 | +3.1 |
| QB / RB / WR / TE | 150 / 249 / 404 / 158 seasons | 3.0 / 2.5 / 1.5 / 3.0 | wide | +0.6 / +0.5 / −0.9 / +0.7 | +1.8 / +1.7 / +1.1 / +1.7 |
| Carryover / prospect model | 816 / 145 | 2.0 / 2.5 | | 0 / +0.3 | +2.7 / +1.2 |
| Rounds 2–6 / 7–13 | 961 / 961 | 2.0 / 2.0 | | 0 / 0 | +2.9 / +2.8 |
| `p_worth` under 20% / 20%+ | 860 / 440 | 2.0 / 2.5 | | 0 / +0.3 | +3.0 / +1.4 |

Calibration before and after (general sample, four in-season weeks pooled):

| `p_worth` said | Before: rows, worth keeping | After: rows, worth keeping |
|---|---|---|
| 0–5% | 11,301: 6.4% ± 1.0 | 3,273: 3.7% ± 1.5 |
| 5–10% | 6,283: 15.3% ± 1.8 | 5,761: 5.8% ± 1.1 |
| 10–15% | 4,032: 24.6% ± 2.6 | 5,680: 12.7% ± 1.6 |
| 15–20% | 3,058: 24.5% ± 2.6 | 4,756: 19.9% ± 2.2 |
| 20–25% | 2,256: 25.0% ± 2.9 | 3,624: 25.9% ± 2.6 |
| 25–30% | 1,788: 33.5% ± 3.3 | 3,058: 23.9% ± 2.6 |
| 30–40% | 3,294: 39.0% ± 3.5 | 4,663: 33.9% ± 3.0 |
| 40–50% | 1,943: 46.2% ± 4.1 | 3,140: 44.7% ± 3.6 |
| 50–60% | 1,423: 53.3% ± 4.6 | 1,841: 54.8% ± 4.3 |
| 60–80% | 2,092: 65.9% ± 4.6 | 2,365: 67.4% ± 4.7 |
| 80–100% | 1,446: 72.3% ± 6.3 | 755: 76.7% ± 8.1 |

- Slope of worth on `p_worth`: 0.81 ± 0.06 → **0.95 ± 0.06**. Mean said 21.3% → 25.8%; happened 25.6%.
- By week, before → after: Week 5 0.68 → 0.86; Week 8 0.81 → 0.98; Week 11 0.86 → 0.98; Week 14 0.90 → 0.99.
  Season's end 0.98, unchanged.
- Every bin after is inside 2 SE. Week 5 is still a little flat (0.86 ± 0.08).

Checks beside it:
- **A free scale per week** agrees with the form: 1.65, 1.45, 1.35, 1.35 against the form's 1.59, 1.48, 1.35, 1.21.
- **It is spread, not the mean.** A walk-forward mean shift by week gains −0.0013 ± 0.0008 (z 1.5); the spread on the
  same rows −0.0064 (z 3.6); both together add nothing to the spread (z 0.3).
- **The chance only, never the option.** On the wider SD the option overshoots: mean 16.2 said against 13.0 realised
  (today 10.6); before Week 5, 19.9 against 13.7. Squared error +15 ± 16 (z −0.9). So `option`, `keeper_loss` and
  stash odds keep `sd_proj`; only `p_worth` (and so `possible`) reads the spread.

### 2.3 The possible-keeper cut

Cost-ratio cut (hold when chance × keeper value beats the freed spot), stream reading, perfect foresight:

| | On today's `p_worth` | On the calibrated `p_worth` |
|---|---|---|
| Rows with a chance 0.10–0.50 (player-seasons) | 247 (168) | 354 (232) |
| C_keeper | 24.1 | 23.3 |
| C_spot, pooled | 5.6 ± 2.8 | 5.3 ± 2.6 |
| **cut\*, pooled** | 0.233 (68% 0.13–0.37; 95% 0.03–0.51) | **0.229 (68% 0.13–0.35; 95% 0.02–0.48)** |
| Before Week 5 / 8 / 11 / 14 | 0.45 / 0.30 / 0.22 / 0.06 | 0.38 / 0.22 / 0.25 / 0.09 |
| Early (5, 8) less late (11, 14) | 0.24 ± 0.15 (z 1.6) | 0.12 ± 0.12 (z 1.0) |
| Week 5 less Week 14 | 0.40 ± 0.20 (z 2.0) | 0.28 ± 0.15 (z 1.9) |
| Falling form, cut = s × weeks left | s 0.029 (68% 0.016–0.046) | s 0.028 (68% 0.015–0.042) |

- **The derived value is 0.23**, on either chance. Calibration did not move it: the spread changes who clears the
  cut, not where the cut is.
- **The cut does not fall through the season, on this data.** No pair of cells differs by 2 SE on the calibrated
  chance, so one value stands. Each week is 79 to 92 rows on 36 team-seasons: thin. The by-week cut is less steep
  once the chance is calibrated (0.38 to 0.09, was 0.45 to 0.06).

Policy grid on the league's bench rows, net points a team-season against today's rule (raw `p_worth` ≥ 0.25):

| Rule (on the calibrated chance) | Net | z | 2023 / 2024 / 2025 | 2025 origin z | Rows changed | Rows held (today 137) |
|---|---|---|---|---|---|---|
| 0.10 | −3.2 ± 4.9 | −0.7 | −9.2 / +17.7 / −18.2 | −2.6 | 256 | 393 |
| 0.15 | −2.7 ± 3.7 | −0.7 | −8.9 / +13.5 / −12.8 | −2.8 | 188 | 325 |
| 0.20 | −2.0 ± 2.7 | −0.7 | −6.8 / +9.7 / −8.7 | −2.8 | 125 | 262 |
| **0.23, the derived cut** | **+0.6 ± 2.2** | **+0.3** | −3.4 / +9.0 / −3.8 | **−1.6** | 86 | 223 |
| 0.25 (today's cut, spread on) | +0.5 ± 1.9 | +0.2 | −1.4 / +5.9 / −3.2 | −1.4 | 57 | 194 |
| 0.30 | −0.6 ± 0.9 | −0.6 | 0.0 / −0.1 / −1.6 | −0.9 | 10 | 145 |
| 0.35 | +0.1 ± 1.4 | 0.0 | −0.7 / −2.5 / +3.4 | +1.0 | 33 | 104 |
| 0.40 | +1.2 ± 2.3 | +0.5 | −1.3 / −2.1 / +7.1 | +1.2 | 61 | 76 |
| 0.50 | +0.2 ± 2.9 | +0.1 | −1.2 / −6.6 / +8.5 | +1.2 | 98 | 39 |
| Falling, s = 0.028 (derived slope) | −1.9 ± 2.5 | −0.8 | −2.3 / +7.9 / −11.3 | −3.5 | 99 | 232 |
| Falling, s = 0.04 (the grid's best) | +3.4 ± 2.0 | +1.7 | −0.5 / +8.5 / +2.2 | +0.5 | 84 | 151 |
| 0.23 on today's chance (no spread) | −0.4 ± 0.3 | −1.3 | −0.6 / −0.2 / −0.4 | −0.7 | 9 | 146 |

- **Sound path for the derived cut (0.23 on the calibrated chance): pooled +0.3, changed rows +0.3, 2025 origin
  −1.6. It fails one leg.** So 0.23 is reported as the derived value and wired off (`keepers.DERIVED_R3_CUT`), but
  not proposed for switch-on. On today's chance it is −0.4 ± 0.3 on 9 rows (z −1.3).
- **The grid cannot pick a cut.** Each season wants a different one (0.40, 0.60, 0.10). Leave-one-season-out picks
  lose 10.2 ± 3.2; the 2023–24 pick (0.10) loses 18.2 on 2025. The falling form's best slope (0.04) is a grid pick,
  not the cost ratio; its leave-one-out picks lose 3.1 ± 1.9.
- **The spread's side effect on this rule, to watch.** With the spread on and the cut left at 0.25, 57 bench rows
  change and 194 are held (137 today): +0.5 ± 1.9 points pooled, −3.2 ± 2.3 on the 2025 origin (z −1.4). The spread
  passes on its own objective (the chance is right); what the cut does with a right chance is noise by season.
  A cut of 0.30 on the calibrated chance holds about today's rows (145) and passes every leg, but it is not the
  cost-ratio value.
- This season's bench rows (no outcome yet), possible keepers today → spread on, cut 0.25 → spread on, cut 0.23:
  before Week 5, 3 → 12 → 13 of 51; Week 8, 12 → 19 → 19 of 56; Week 11, 9 → 13 → 14 of 54; Week 14, 12 → 15 → 16 of 53.

### 2.4 What the switches change
- `keepers.DERIVED_R3`: `option_fields` computes `p_worth` on `spread_sd(sd_proj)`; the share of the season played is
  the most games any team has played over 16 (`season_played`, from the build's team games). Unknown share or a
  finished season: no change. `option`, `keeper_loss`, the verdict and the stash odds are untouched.
- `keepers.DERIVED_R3_CUT`: `possible()` and the board's `possible_p` read 0.23.
- **Gap to close before switch-on:** `scripts/trades.py` (lines 371 and 378) computes its own option and `p_worth`
  from `sd_proj`. It was outside this job. With the spread on, Trades' keeper chance would stay on the old SD until
  it calls `keepers.spread_sd`.

## 3. What this can't see
- One league: 3 finished seasons (3 champions, 3 last places), 48 team-seasons of playoff odds. Bootstrap SEs treat
  teams in a season as independent.
- The season-odds gain of the derived constants is inside noise (z 0.5). The case rests on this week's games
  (z 3.3) and on four seasons of playoff odds, where 48 is outside the 95% interval.
- Playoff weeks: 42 games, no 2026.
- The keeper replay's known leaks and limits are Stage 8's (prospect inputs, today's cost rule, one drop stand-in).
- The spread was tested on `p_worth`. What `possible` then does to drops was tested only on the bench-row policy.

## 4. Follow-ups (to register)
- **Keeper projection reads 7 points low at every week** (mean of points − projection: +7.5, +7.0, +6.5, +7.3, +7.2)
  and a free scale at the season's end is 1.25 (68% 1.2–1.35), though its slope is 0.98. A level fix to `project`,
  its own job.
- **The option's shape.** The normal overstates the option on a wider SD; a skewed spread fitted to realised surplus
  would let the option and `keeper_loss` use the in-season spread too.
- **Odds late in the season.** Weeks 13–14 want more spread and no card form; 6 season-weeks cannot say. Re-run when
  2027 is in. Logging that would help: the ledger's `matchups` already freezes each game's chances; add the
  simulated playoff, title and last-place odds per team per build.
- **Trades:** read `keepers.spread_sd` (section 2.4).

## 5. Reproduce
```
python scripts/dev/redo_r3/odds.py register | amend
python scripts/dev/redo_r3/odds.py grid|po_prep|po_grid|late|score <stage4 scratch> <scratch>
python scripts/dev/redo_r3/keepers_r3.py register
python scripts/dev/redo_r3/keepers_r3.py score <stage8 scratch> <scratch>
```
Every variant run is in the registry: `derived_constant` (primary), `derived_amended`, `tau_weeks_left`,
`late_weeks_cell`, `card_now` (primary), `card_weeks_1_12`, `playoff_week_path`, `linear_variance` (primary),
`mean_shift`, `cut_on_calibrated_p` (primary).
