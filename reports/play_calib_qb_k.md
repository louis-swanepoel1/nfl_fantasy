# The chance of playing at QB and K, recalibrated (23 Dec 2026)

Follow-up to PR 128 (`reports/play_chance_calib.md`, `reports/plays_hurt.md`), which serves RB/WR/TE only.
Registered before any score: `reports/registry/play_calib_qb_k.jsonl` (`scripts/dev/qbkcalib/reg.py`); the
diagnosis seen first is `reports/registry/play_calib_qb_k_diagnose.json`. Scripts: `scripts/dev/qbkcalib/`
(`frame.py`, `diagnose.py`, `run.py`, `diag_qb.py`, `board.py`). Nothing is switched on.

## 1. Short version

- **K: adoptable on the registered rule.** Brier pooled z 2.6, 5 of 6 seasons, 2026 z −0.6, kickers who kicked
  their team's last game z 4.9; points level (z −0.6 pooled, −0.7 in 2026, +1.1 targeted); pick-right 97.1% → 97.3%.
  Wired behind `PLAY_CALIB_QBK`, **off**.
- **QB: not adopted.** Brier just clears 2 SE (z 2.04) and loses both latest seasons (2025 z −0.9, 2026 z −0.8); the
  registered points leg fails (z −20), and so do both diagnostics (§4). No QB layer is in the live file.
- **The finding's flags are history, not today's page.** In the 2021-25 rows 70% of unlisted starter-level QBs and
  45% of settled kickers sit under the 0.95 in-doubt cut, because both chances are learned rates of 0.94-0.96 that
  sit on the cut. In 2026 the same tables read 0.955 (QB) and 0.962 (K): 5 of 143 starter-level QB rows and 0 of
  305 kicker rows were flagged all season, and **on the latest saved board (Week 16, built 23 Dec 23:22 SAST) no
  healthy QB or kicker has an asterisk**, so none goes. The risk that remains is the hair-trigger (§6).
- **No plays-hurt discount at QB or K** (74 listed QBs played in six seasons, gap z −1.4; no listed kicker rows).
- **The 0.70 slight-miss cut does not hold for QB or K**; they keep today's 0.10, which reads right on either scale.
- **DEF has no chance to calibrate:** served 100%, played 100% (2,974 rows).

## 2. Measure: served against played

Rows: every QB, K and DEF matrix row 2021-26 with a Sleeper id (2026 to Week 15). Differences from PR 128's frame,
all registered: no `sim_proj.json` row filter (the file is gone from the shared cache); a kicker who did not kick
while a teammate did is kept (dropping him selects on the outcome); a row whose weekly roster status is not ACT or
INA, or who has no roster row in a covered week, is ruled out, as Sleeper's status or free-agent listing does live
(659 rows; 46 of them played). The QB chance is `qb_avail`'s chance he takes a snap; the K chance is
`KickerModel.p_active`. Neither comes from a report line, and nobody is served 100%.
Level: *starter* = played one of his last two weeks and top 12 QBs that week on points a game before it.

| Pos | Line | Level | n | Served | Played |
|---|---|---|---|---|---|
| QB | No status, no practice line | starter | 813 | 90.0% | 96.2% |
| | | active, not top 12 | 1,734 | 75.3% | 78.8% |
| | | not active lately | 1,207 | 36.1% | 40.8% |
| | No status, full practice | starter | 182 | 94.0% | 97.8% |
| | | active | 299 | 85.1% | 92.3% |
| | | not active | 89 | 53.9% | 70.8% |
| | No status, limited | starter / active | 17 / 18 | 97.5% / 84.3% | 100% / 88.9% |
| | Questionable, limited | starter / active / not active | 28 / 61 / 37 | 49.9% / 52.3% / 25.9% | 60.7% / 39.3% / 29.7% |
| | Questionable, full | active | 10 | 58.4% | 80.0% |
| | Questionable, DNP | active | 12 | 47.6% | 33.3% |
| | Doubtful, DNP | active | 15 | 13.6% | 0% |
| K | No line (kickers have none in the history) | kicked his team's last game | 2,364 | 95.2% | 98.5% |
| | | kicked two weeks ago, not last week | 213 | 83.1% | 91.1% |
| | | neither | 276 | 86.2% | 93.5% |
| DEF | – | all | 2,974 | 100% | 100% |

By served band, starter-level QBs: 93.0-94.5% served → 98.4% played (496 rows); 94.5-95% → 100% (152); 95-96% →
100% (156); 96-98% → 98.6% (147); 10-25% (a top-12 name behind another starter) → 50% (56). Kickers who kicked last
game: 93-94.5% → 98.6% (703); 94.5-95% → 98.1% (312); 95-96% → 97.7% (391); 96-98% → 99.0% (909). Kickers served
10-25% (did not kick the team's latest game) played 58% (55 rows).

**Healthy starters flagged in doubt** (unlisted, not ruled out, chance under 0.95):

| | Unlisted rows | Flagged today | Flagged rows that sat | Unflagged that sat |
|---|---|---|---|---|
| QB, all rows | 4,382 | 3,505 (80%) | 33.1% | 2.2% |
| QB, starter-level | 1,018 | 708 (70%) | 4.7% | 0.6% |
| QB, starter-level, 2026 | 143 | 5 (3.5%) | 3 of 5 | 0% |
| K, all rows | 2,853 | 1,336 (47%) | 3.7% | 1.5% |
| K, kicked last game | 2,364 | 1,064 (45%) | 1.6% | 1.4% |
| K, kicked last game, 2026 | 305 | 0 | – | 0.7% |

Starter-level QB rows flagged by season: 140 of 178, 142 of 173, 143 of 172, 127 of 175, 151 of 177, then 5 of 143
in 2026. Kickers: 380 of 411, 372 of 402, 0 of 434, 28 of 399, 284 of 413, 0 of 305. The served rate moves a point
a season (K: 0.94, 0.93-0.94, 0.96-0.97, 0.95-0.96, 0.95, 0.96-0.97), so a whole position's flags switch on and
off around a cut it sits on. A flagged kicker who kicked last week sits no more often than an unflagged one
(1.6% against 1.4%): the flag carries no information there.

## 3. The recalibration and its Brier

**Registered primary (`platt_level`), PR 128's form, one fit per position:**
logit(q) = b0 + b1 × logit(p) + b2 × active + b3 × starter + b4 × unlisted. QB: all five. K: b0, b1, active (a
kicker has no listing and no points-a-game level in the rows). In scope: 0 < p < 1, not the return curve's rows
(QB 4,583, K 2,853). Nested walk-forward: each (season, week) served by a fit on that position's earlier rows, 300+.
Fit on every row: QB b0 −0.64, b1 0.87, active +0.24, starter +1.04, unlisted +0.92; K b0 +1.50, b1 0.86,
active +0.07.

| Cell | n | Served | Recalibrated | Played |
|---|---|---|---|---|
| QB, no line, starter | 813 | 90.0% | 95.7% | 96.2% |
| QB, no line, active | 1,734 | 75.3% | 79.3% | 78.8% |
| QB, no line, not active | 1,207 | 36.1% | 43.2% | 40.8% |
| QB, full practice, starter | 182 | 94.0% | 97.1% | 97.8% |
| QB, full practice, active | 299 | 85.1% | 86.8% | 92.3% |
| QB, Questionable limited, starter | 28 | 49.9% | 63.1% | 60.7% |
| QB, Questionable limited, active | 61 | 52.3% | 43.1% | 39.3% |
| K, kicked last game | 2,364 | 95.2% | 98.2% | 98.5% |
| K, kicked two weeks ago | 213 | 83.1% | 92.1% | 91.1% |
| K, neither | 276 | 86.2% | 92.7% | 93.5% |

**Brier** (gain = before − after, ×10⁴; z paired, clustered by team-game, 1,000 draws).

| Variant | Before → after | Pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Targeted | Rest |
|---|---|---|---|---|---|---|---|---|---|---|
| **K `platt_level` (primary)** | 0.0252 → 0.0222 | **+30 (z 2.6)** | +39 (1.3) | +51 (1.4) | +15 (0.9) | +40 (1.3) | +33 (0.9) | **−5 (−0.6)** | **+9 (4.9)** | +133 (1.9) |
| K `platt_only` | 0.0252 → 0.0220 | +32 (2.6) | +40 | +48 | +20 | +45 | +35 | −5 (−0.6) | +9 (5.1) | +141 (2.0) |
| **QB `platt_level` (primary)** | 0.1038 → 0.1010 | **+28 (z 2.04)** | +41 (1.1) | +32 (1.1) | +78 (2.5) | +53 (1.5) | **−26 (−0.9)** | **−22 (−0.8)** | +42 (1.3) | +24 (1.6) |
| QB `platt_only` | 0.1038 → 0.1020 | +17 (1.6) | +31 | +9 | +60 | +30 | −25 (−1.2) | −7 (−0.4) | +35 (3.0) | +12 (0.9) |
| `platt_pooled` (QB + K, one fit) | 0.0736 → 0.0704 | +32 (3.2) | +54 | +40 | +55 | +49 | −2 | −16 (−0.9) | +21 (2.0) | +42 (2.6) |

Targeted: QB starter-level (1,059 rows), K kicked his team's last game (2,364). Calibration slope / intercept
(1 and 0 are perfect): QB 0.95 / +0.46 → 1.10 / −0.04; K 0.87 / +1.54 → 0.85 / +0.58.

- **K passes the Brier rule:** pooled over 2 SE, 2026 z −0.6 (≥ −1), targeted z 4.9, 5 of 6 seasons. The level term
  adds nothing (`platt_only` is as good); the primary stays, as registered.
- **QB passes it by a hair** (z 2.04; 4 of 6; 2026 z −0.8; targeted z 1.3) and is worse in both latest seasons:
  the QB table already moved up by itself (2026 starters are served 95.5%), so the layer learned on 2021-24 now
  over-corrects.

## 4. Points and pick-right

Registered leg: absolute error of chance × v against points scored (0 if he sat), not harmful (z ≥ −1 pooled, 2026,
targeted); v on the median scale (QB points a game, K our kicker projection, × the walk-forward median of
scored / v).

| | MAE before → after | Pooled z | 2026 z | Targeted z | Pick-right (chance ≥ 50% matches played) |
|---|---|---|---|---|---|
| **K, registered v** | 3.789 → 3.794 | **−0.6** | **−0.7** | **+1.1** | 97.1% → 97.3% (z +0.8; 2026 z −1.0) |
| K, v unscaled (PR 128's flawed leg, shown only) | | −2.5 | −1.9 | −2.0 | |
| **QB, registered v** | 6.839 → 7.226 | **−20.5** | **−8.3** | **−7.0** | 86.2% → 86.2% (z −0.1; 2026 z −1.7) |
| QB, v unscaled | | −21.0 | −8.4 | −8.7 | |
| QB, diagnostic: v scaled by level (registered after the scores) | | −20.0 | −7.9 | −5.7 | |
| QB, diagnostic: layer on expected starters only, p ≥ 0.90 (registered after the scores) | 9.006 → 9.025 | −1.7 | −1.0 | −1.8 | Brier pooled z +0.1 |

- **K is level on points**: a settled kicker's chance moves 3 points of chance (95.2% → 98.2%); the points move
  under 0.01 a row. The weakest cell is the kickers who did not kick last game (z −1.2, 489 rows): their chance
  rises most.
- **QB fails, and the diagnostics do not rescue it.** Most of the loss is on backups (the rest: z −23): a QB served
  21% who plays 29% is raised to about 30%, and under absolute error a man who plays under half the time is best
  priced at 0. But starter-level rows lose too (z −7.0; −5.7 with the level's own median). The expected-starters-only
  layer is flat on Brier (z +0.1), fits degenerate coefficients (2 listed rows) and would have flagged 67 unlisted
  2026 rows against 1 today. Neither diagnostic was adoptable in any case.
- **QB plays hurt (registered measurement):** listed QBs who played scored above the number 41.9% of the time
  against 49.7% unlisted (74 rows; gap z −1.4); starter-level 26.1% against 42.7% (23 rows; z −1.8). Under the
  registered bar (100+ rows and 2 SE): **no discount fitted, no pair judged**. The sign matches RB/WR/TE; six seasons
  hold too few listed QBs who play to price it. K: no listed rows, not measurable.

## 5. The cuts on the recalibrated chance

Rows of players active in their last two weeks, unlisted.

| | Flagged (< 0.95) on p | They sat | Flagged on q | They sat | Unflagged on q sat |
|---|---|---|---|---|---|
| QB | 2,295 | 18.1% | 1,785 | 22.9% | 1.7% |
| K | 1,179 | 2.7% | 273 | 5.5% | 1.7% |

Starter-level QBs: flagged 708 → 107 (those 107 sat 23.4%, the unflagged 1.1%). Kickers who kicked last game:
1,064 → 221, and all 221 are 2021 Weeks 3-12, before the walk-forward has 300 rows; once served, none.

Sit rate of unlisted rows by recalibrated chance to miss:

| Miss chance | QB n | QB sat | K n | K sat |
|---|---|---|---|---|
| under 2% | 409 | 1.0% | 2,092 | 1.6% |
| 2-5% | 855 | 2.0% | 181 | 2.2% |
| 5-10% | 1,246 | 4.2% | 270 | 0.7% |
| 10-30% | 17 | 52.9% | 10 | 40.0% |
| 30-50% | 70 | 48.6% | 19 | 52.6% |
| 50-70% | 407 | 66.3% | 0 | – |
| 70%+ | 69 | 63.8% | 5 | 20.0% |

Questionable QBs sat 51.2% (121 rows; starter-level 39.5%, 38 rows).

- **`IN_DOUBT_P` 0.95 holds** on the recalibrated chance at both positions: flagged rows sit 3 to 13 times as often
  as unflagged ones.
- **`SLIGHT_MISS` 0.70 (PR 128's recalibrated cut) does not hold for QB or K.** An unlisted QB or kicker 10%+ to
  miss sits about half the time, as often as a Questionable QB: he is a backup or a replaced kicker, not a regular
  with a soft practice line. There is a cliff at 10%: under it they sit 1-4%. **So QB and K keep today's 0.10 on
  either scale**, and the layer marks its rows `p_play_served`, not `p_play_report`, so
  `model.chance_recalibrated` stays false for them (a test fails if the mark is changed). No new constant.

## 6. Verdict and what is wired

| | Brier (primary) | Points | Pick-right | Verdict |
|---|---|---|---|---|
| **K** | pass: z 2.6, 5 of 6, 2026 −0.6, targeted 4.9 | level: −0.6 / −0.7 / +1.1 | 97.1% → 97.3% | **Adoptable (sound path, Brier). Wired, off.** |
| **QB** | pass by a hair: z 2.04, 4 of 6, 2026 −0.8, targeted 1.3 | fail: −20 / −8 / −7 | level; 2026 z −1.7 | **Not adopted.** No layer in the live file. |
| **DEF** | nothing to calibrate | – | – | – |

**Wired (off):** `play_calib.apply_qbk` after `PC.apply` in `matrix.week_rows`, behind `derived_r6`'s
`PLAY_CALIB_QBK` (named, like the pair; read only while `PLAY_CALIB` is on). `data/play_calib_qbk.json` holds
coefficients only for a position whose registered verdict adopted (K, fitted through 2026 Week 15); QB's are kept
under `not_served` for the record. A QB's `p_play_roles` is never touched. The number before the layer is kept as
`p_play_served` (matrix → board player's private `matrix` → ledger). Tests: `tests/test_play_calib_qbk.py` (off is
identical, on is the formula, point in time, runs once, the slight-miss mark), in `OFFLINE_TESTS`.

**What would change on the page if the owner switches K on** (latest saved board, Week 16, the ledger's 19 kickers
and 20 QBs):

| | In doubt before | In doubt after | Names |
|---|---|---|---|
| K | 1 | 1 | Boswell (free agent; did not kick PIT's latest game): 14% → 50% to play, still starred |
| QB | 2 | 2 (no layer) | Lawrence 62%, Burrow 62%: unchanged; L. Jackson ruled out |

- **No asterisk goes: none is there.** The 18 settled kickers read 96.2% today, the 17 expected-starter QBs 95.5%,
  both above the cut.
- Settled kickers' chance 96.2% → 98.7%: each expected number rises about 2.6%, all alike, so no kicker order
  changes among them.
- A kicker who missed his team's latest game reads much higher (Boswell 14% → 50%, his expected points × 3.5). That
  matches the history (such kickers played 58%), and it is the cell where points were weakest (z −1.2).
- The layer also takes the hair-trigger away for kickers: in a season like 2025 (served 94-95%) it would have
  cleared 284 of 413 stars on settled kickers.

**Left open (for the backlog, not built here):**
1. **The QB hair-trigger is still there.** A healthy expected starter reads 95.5% against a 0.95 cut; when
   `qb_avail`'s learned rate dips under it again (2021-25: 94%), every healthy QB gets a star, an auto-sub
   suggestion and a "check news" line at once. The recalibration is not the fix (it fails on points). The candidate
   is a rule on the flag, not on the chance: an unlisted expected starter is in doubt only on a listing or a chance
   well under his position's settled rate. That is a separate registered test.
2. **QB plays-hurt**: the sign is there (z −1.4 to −1.8) on 74 rows; re-read when more seasons are in.
3. Full check for the K layer after 4 graded weeks once it is on (Brier on the ledger's `p_play_served` against
   `p_play`).

## 7. Registry

`reports/registry/play_calib_qb_k.jsonl`:

| Idea | Variant | Primary | Result |
|---|---|---|---|
| `play_calib_qb_k` | `platt_level` | yes | K adopt (all bars); QB not (points leg fails) |
| | `platt_only` | no | K as good as the primary; QB Brier z 1.6 |
| | `platt_pooled` | no | Brier z 3.2; points z −20 (QB rows) |
| `plays_hurt_qb` | `measure` | yes | 74 listed rows, gap z −1.4: no discount tested |
| `cuts_on_recalibrated_qb_k` | `read` | yes | 0.95 holds; 0.70 does not: QB/K keep 0.10 |
| `amendment_qb_k` | `points_level_median` | no (after the scores) | QB still fails: pooled z −20, starter-level −5.7 |
| | `qb_expected_starters` | no (after the scores) | Brier flat (z +0.1), points z −1.7, degenerate fit |

Deviations, all stated in the registration: the frame differences in §2. One unplanned: the amendment
`points_level_median` was written into `reg.py` after the first scores and registered at the moment its result was
recorded (its spec says so).
