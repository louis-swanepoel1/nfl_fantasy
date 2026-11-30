# Research, Dec 2026: kickers on our own model

**The task:** K runs on our own model (`scripts/own_model.py`, no Sleeper input) by the owner's rule. It trailed the matrix's live K design (our kicker model plus Sleeper's projection) by −0.35% pooled over 2021–26 (z −1.5). This work set out to close that gap.

League kicker scoring, read from the league's `scoring_settings`: 3 points to 39 yards, 4 for 40–49, 5 for 50+, −1 a miss, +1 an extra point, −1 a missed one.

**Protocol:**
- Every test is own_model walked rolling origin 2021–26, each week fitted only on earlier weeks.
- Each variant is compared with own_model as is, on identical graded rows, paired and clustered by team-game, seasons pooled at equal weight.
- The verdict is `own_model.adopt_verdict`: the 2-SE path, or the sound-and-not-harmful path.
- The no-change control scored exactly 0 ± 0.
- Script: `scripts/research_k.py`. Numbers: `reports/research_k_2026_12.json`.

## Result

| | before | after |
|---|---|---|
| own_model K vs the matrix (pooled, z) | −0.35% (−1.5) | **+0.10% (+0.35)** |
| by season, 2021–26 | +0.5 −1.7 −0.5 +0.5 −0.1 −0.9 | +0.6 −1.1 −0.1 +0.4 +0.4 +0.2 |
| `switch_verdict` vs the matrix | no (3 of 6) | **yes** (6 of 6 within 1 SE) |
| vs Sleeper's projection | +0.23% (z 0.4) | +0.68% (z 1.2) |
| MAE | 3.724 | 3.707 (the matrix: 3.711) |
| share scoring under the projection | 52.7% | 51.9% |

**Adopted inputs, on the sound path** (own_model.FEATURES["K"]: `model`, `implied`, `dome`, `wind`, `cold` + these two):
- `om_k_ppa`: expected points a field-goal try.
  - The distance mix comes from the team's last 16 games (shares under 40, 40–49 and 50+, shrunk toward the league's mix by 8 tries). The 50+ share is half the team's and half the kicker's own, because the coach decides the long try by the leg he trusts.
  - The make chance at each distance is the league's logistic make curve (fitted on the three seasons before) plus the kicker's skill in log-odds. Skill is his makes over that curve across the last three seasons and this season's earlier weeks, a season back weighted 0.7, shrunk by 20 tries.
  - Each try is scored with the league's points.
  - Source: nflverse weekly stats' distance lists (`fg_made_list`, `fg_missed_list`, `fg_blocked_list`). It's stdlib and point-in-time.
- `om_k_imp2`: implied team points, squared.
  - The fitted weights are +2.73 a SD on implied and −2.29 a SD on its square: concave.
  - Kicker points rise with the team's total but flatten at the top, as touchdowns replace field goals. The weight on `model` (the kicker model's line plus residual) falls to 0.09, because `om_k_ppa` carries the kicker.
  - Weights in points per SD: implied +2.73, implied² −2.29, points a try +0.46, cold −0.23, wind −0.15, dome +0.12, model +0.09.

**Gain over own_model before** (full check: rows rebuilt from raw at FIELDS_VERSION 11):

| Seasons (pct, z) | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Pooled |
|---|---|---|---|---|---|---|---|
| + `om_k_ppa` + `om_k_imp2` | +0.15 (0.3) | +0.54 (1.2) | +0.46 (1.6) | −0.05 (−0.1) | +0.50 (1.1) | +1.05 (2.0) | **+0.44% (z 2.53)** |

- **2-SE path:** missed only on the 0.5% floor (0.44%). It wins or ties every season and isn't worse on 2026.
- **Sound path: adopted.** It models how league kicker points are made: tries × points a try (distance-weighted, kicker-specific), plus XPs that flatten with team scoring. Pooled z +2.5 and 2026 z +2.0 are well above −1.
- **2026 week by week:** better in 9 of 10 graded weeks (Week 8 −1.2%).
- **Each input alone:** implied² +0.27% (z 2.4); points a try +0.14% (z 1.1). The pair is additive.
- **Robustness:**
  - The play-by-play twin (`k_pbp.py`: tries and distances from play-by-play, not the stats lists) gave the same gain: +0.44%, z 2.54.
  - Kicker skill in place of points a try, with implied², gave +0.44% (z 2.5).
  - Skill shrinkage of 10, 20, 40 or 80 tries moves skill alone only from +0.16% to +0.18%.
- **Selection:** about 55 variants were tried before this one. Implied² and kicker accuracy were both hypotheses in the brief and both win alone, but the exact pair was chosen on the same 2021–26 seasons it's scored on. Expect some shrinkage.

## 1. Decomposition: where own_model lost to the matrix (before the change)

Rows pooled 2021–26 (n 2,565): own MAE 3.712, matrix 3.700 (−0.31%, z −1.3).

**It isn't level, and it isn't big disagreements:**
- The mean gap (matrix − own) is +0.03 points, with an SD of 0.48.
- Only 71 rows differ by a point or more, and the matrix was closer on 51% of them.

| Slice (own vs the matrix, pooled rows) | n | own vs matrix | Share of gap | Bias own / matrix |
|---|---|---|---|---|
| **kicker skill, lowest third** | 855 | **−0.96% (z −1.9)** | **99%** | +0.17 / +0.11 |
| kicker skill, middle third | 855 | −0.13% | 14% | −0.03 / −0.02 |
| kicker skill, top third | 855 | +0.12% | −13% | **−0.48** / −0.34 |
| kicker leg (own 50+ share), lowest third | 855 | −0.65% | 68% | |
| team stall rate (tries ÷ drives reaching the 40), lowest third | 855 | **−1.03% (z −2.1)** | 109% | |
| game total, top third | 788 | −0.98% (z −1.9) | 94% | +0.23 / +0.26 |
| implied, top third | 848 | −0.53% | 54% | |
| opponent drives in range allowed, top third | 855 | −0.81% (z −1.7) | 85% | |
| wind under 10 mph | 2,101 | −0.56% (z −2.2) | 146% | |
| wind 15+ mph | 140 | +1.78% | −29% | |
| freezing | 76 | −1.46% | 12% | +0.60 / +0.82 |
| dome / outdoor | 798 / 1,767 | −0.28% / −0.33% | 29% / 71% | |
| underdog by 0.5–6.5 | 920 | −0.75% (z −2.0) | 85% | |
| underdog by 7+ | 357 | +0.59% | −28% | |
| a kicker's first game for his team | 105 | −2.37% | 30% | −0.09 / −0.39 |
| under 8 games kicked (3 seasons) | 205 | −0.49% | 12% | +0.38 / +0.16 |
| weeks 2–4 / 5–9 / 10–14 / 15–18 | | −0.44 / −0.24 / −0.34 / −0.25% | 30 / 25 / 31 / 14% | |
| season 2022 | 462 | −1.65% (z −2.3) | 91% | |

**What the matrix knew that we didn't.** Sleeper's information, measured as matrix − own, correlated with:
- kicker skill: r 0.22;
- points a try: 0.20;
- the team's expected field-goal points and tries: 0.13 to 0.23;
- tries a game: 0.15;
- the kicker's XP rate: 0.15.

Our residual correlated with skill (+0.06), points a try (+0.05) and the total (−0.05). So we over-projected weak kickers and under-projected good ones (bias −0.48 in the top third), and ran a little high at the top of the scoring range.

**So the gap was accuracy and scoring shape, not volume.** The kicker model's shrunk residual (in `model`) carries some accuracy, but in total points, mixed with his team's volume, and shrunk by 6 games. The explicit make skill by distance, scored with 3/4/5, does it better.

## 2. Each candidate (own_model before + the inputs; pooled %, z; seasons' z; vs the matrix after)

| Family | Variant | Pooled (z) | Seasons' z 2021–26 | Then vs the matrix |
|---|---|---|---|---|
| **Team drive model** (play-by-play: drives reaching the 40, the share ending in a try or a TD, `k_pbp.py`) | drives in range + stall rate | +0.02% (0.2) | −0.2 −0.4 −0.1 −0.3 −1.2 +1.7 | −0.33% |
| | expected tries (drives × stall), team | −0.04% (−0.6) | | −0.39% |
| | expected tries, team × opponent allowed | −0.07% (−0.7) | | −0.42% |
| | + TD rate in range | −0.16% (−1.3) | | −0.51% |
| | drives, stall, TD rate, team + opponent | −0.28% (−1.3) | | −0.63% |
| | tries a game (16 games, k 4) | −0.06% (−1.1) | | −0.41% |
| **Distance mix** | team 50+ share | +0.01% (0.1) | | −0.34% |
| | team 40–49 + 50+ shares | −0.06% (−0.6) | | −0.41% |
| | kicker 50+ share (leg) | +0.03% (0.4) | | −0.32% |
| | 4th-down go rate in range (to the 33; the 33–40) | −0.03% (−0.3) | | −0.38% |
| | long-zone try rate (coach) | +0.00% (0.1) | | −0.35% |
| | mean try distance | −0.05% (−0.8) | | −0.40% |
| | **points a try (mix × accuracy × 3/4/5)** | **+0.14% (1.1)** | −1.0 +1.4 +1.3 +0.1 +0.3 +1.0 | −0.21% |
| **Weather × distance** | wind × team 50+ share | −0.04% (−0.5) | | −0.39% |
| | wind × kicker 50+ share | −0.01% (−0.3) | | −0.36% |
| | cold × 50+ share | −0.06% (−0.9) | | −0.41% |
| | dome × 50+ share | −0.03% (−0.4) | | −0.38% |
| | wind over 10 mph (hinge) | −0.09% (−1.9) | | −0.44% |
| | wind × points a try | +0.01% (0.2) | | −0.34% |
| **Kicker accuracy** | skill (shrunk by 20 tries) | +0.17% (1.4) | −2.5 +1.0 +0.9 +0.4 +0.5 +1.9 | −0.18% |
| | skill, by 10 / 40 / 80 tries | +0.16 / +0.17 / +0.18% | | |
| | skill + tries behind it | +0.06% (0.4) | | −0.29% |
| **XP volume** | expected XP points (expected TDs × XP rate × (1 − two-point rate)) | −0.05% (−0.5) | | −0.40% |
| | kicker XP rate | +0.00% (0.0) | | −0.35% |
| | team two-point rate | −0.07% (−1.1) | | −0.42% |
| | **implied squared** | **+0.27% (2.4)** | +1.4 +0.5 +1.1 −1.1 +1.2 +1.5 | −0.08% |
| | implied hinges at 20 / 24; 24+ only | +0.23% (1.7) / +0.21% (1.9) | | |
| | log implied vs the week (li) | +0.02% (0.2) | | −0.33% |
| **Opponent red zone as a stall model** | drives in range allowed + stall rate allowed | −0.19% (−1.3) | | −0.54% |
| | stall rate allowed | −0.10% (−0.9) | | −0.45% |
| | TD rate allowed in range | −0.01% (−0.1) | | −0.37% |
| | tries allowed a game | −0.10% (−0.8) | | −0.45% |
| **Composite expected points** | expected FG points (tries × points a try) | −0.06% (−0.5) | | −0.41% |
| | expected kicker points (+ XPs) | −0.09% (−0.8) | | −0.44% |
| | the same, team only | −0.02% (−0.3) | | −0.37% |
| | × implied | −0.09% (−1.0) | | −0.45% |
| **New or replaced kickers** | games kicked (3 seasons) | −0.19% (−1.4) | | −0.54% |
| | new to the league | +0.00% (−0.9) | | −0.35% |
| | first game for his team | **−0.12% (−2.3)** | −1.6 −2.6 −1.9 −0.5 +0.3 −1.0 | −0.47% |
| **Fit** | ridge × 0.25 / × 3 / × 10 | 0.00% | | −0.35% |
| | without dome / wind / cold / implied | +0.02 / −0.02 / −0.06 / −0.17% | | |
| **Pairs** | **implied² + points a try** | **+0.44% (2.5)** | +0.4 +1.2 +1.6 −0.2 +1.1 +2.0 | **+0.09%** |
| | implied² + skill | +0.44% (2.5) | −0.3 +0.8 +1.2 +0.2 +1.1 +2.5 | +0.09% |
| | implied² + skill + points a try | +0.46% (2.4) | | +0.11% |
| | implied² + skill + 50+ share | +0.42% (2.3) | | +0.07% |
| | implied² + skill + expected tries | +0.30% (1.4) | | −0.05% |
| | li + skill | +0.20% (1.2) | | −0.15% |

Many level variants pass the sound path mechanically (pooled and 2026 z ≥ −1). As on 30 Nov, a level input that gains nothing isn't added. The only change adopted is the pair, which gains +0.44%.

**The pair chosen.** Points a try over skill alone, for three reasons:
- It is the league's own scoring applied to the kicker's distance mix and accuracy, so the Model card can explain it.
- Its seasons are steadier (2021 z +0.4 against −0.3).
- Adding skill on top gains nothing (+0.01%).

**On top of the wired model** (`on wired:` in the JSON), every family above is level or worse:
- the drive and stall models: −0.03% to −0.33%;
- opponent stall: −0.12% to −0.18%;
- weather × distance: −0.08% to +0.01%;
- XP volume: −0.09%;
- skill: +0.01%;
- first game for his team: −0.09% (z −1.7).

Volume beyond the lines adds nothing. The implied total and spread already price how many drives stall in range, as the 30 Nov red-zone test found.

## 3. K against the matrix, after

| Slice (pooled rows) | n | own vs the matrix | Bias own / matrix |
|---|---|---|---|
| all | 2,565 | +0.08% (z 0.3) | |
| kicker skill, lowest / top third | 855 / 855 | −0.35% / **+0.57%** | −0.06 / +0.11; −0.31 / −0.34 |
| kicker leg, top third | 855 | **+0.81% (z 2.2)** | |
| implied, lowest / top third | 876 / 848 | +0.42% / −0.27% | −0.18 / −0.05; −0.20 / −0.08 |
| total, top third | 788 | −0.70% (z −1.3) | +0.20 / +0.26 |
| wind 15+ | 140 | +2.39% | |
| freezing | 76 | −2.43% | +0.55 / +0.82 |
| a kicker's first game for his team | 105 | −3.04% (z −1.3) | −0.25 / −0.39 |
| season 2022 | 462 | −1.10% (z −1.5) | |
| season 2026 | 260 | +0.22% | −0.14 / −0.32 |

**What got worse or is still behind:**
- 2024 against own_model before: −0.05% (z −0.1).
- Against the matrix, 2022 is still −1.1% and 2023 −0.1%.
- High-total games: −0.7%.
- Freezing games: n 76.
- A kicker's first game for a new team: −3.0%, n 105. The matrix leans on Sleeper's news there: Sleeper knows who was signed and why. No dated free source of signings was found, and our games-kicked and new-team inputs tested worse.

**Week 12 of 2026, replayed** (`OwnModels` on rows before Week 12; before → after, actual):
- Fairbairn 9.8 → 10.0 (17);
- Reichard 9.2 → 9.8 (4);
- Elliott 7.6 → 8.3 (12);
- Bates 9.1 → 9.1 (9);
- Moody 7.6 → 6.8 (2);
- Gay 7.3 → 6.5 (13).

Most kickers move under half a point.

## Files
- **New:**
  - `scripts/k_pbp.py` (stdlib, research): kicker inputs from play-by-play (drives reaching the 40 and how they end, 4th-down choices in range, tries by distance, each kicker's tries), cached as `.cache/kpbp_{season}.json`, plus point-in-time windows (`KRates`);
  - `scripts/research_k.py` (numpy): the decomposition and every family above (`--only decomp drive mix weather acc xp opp new xpts combo wired full fit`);
  - this report and its JSON.
- **Changed:**
  - `scripts/own_model.py` (K-only code):
    - `KickIndex`, `k_logit`, `k_make`, `k_fields`, `add_k` and the `K_*` settings;
    - `History.kicks` and `History.k_scoring`, set in `history_for` from the league's `scoring_settings`;
    - `add_k` called at the end of `add_fields`, and in `ensure_fields` for packed rows without the inputs;
    - `FEATURES["K"]` gains `om_k_imp2` and `om_k_ppa`;
    - `_K_IN` is added to `NEW_FIELDS`;
    - `DEFAULTS["om_k_ppa"]` is 2.97 (the league mean), and `value()` derives `om_k_imp2` from implied;
    - labels for both inputs;
    - **FIELDS_VERSION 10 → 11**.
  - `scripts/sources.py`: `PLAYER_COLS` keeps `fg_made_list`, `fg_missed_list` and `fg_blocked_list`, which the live board needs for `KickIndex`.
  - `scripts/own_model_eval.py`: `history_from_cache` keeps the same three columns.
  - `tests/test_own_model.py`: class `KickerInputs` (7 tests). They cover:
    - the inputs are wired;
    - accuracy and the distance mix move points a try;
    - the make curve falls with distance (and the logistic fit recovers a known slope);
    - the league's scoring is read;
    - point-in-time;
    - no distance lists falls back to the defaults, and training rows are refilled;
    - `k_pbp.aggregate` on a synthetic play-by-play.
  - `reports/own_model.json` (re-run; K switch yes), `reports/own_model.md`, `CLAUDE.md`, `BACKLOG.md` §2 (full check) and §3, and the doc in `data/experiments.json`.
