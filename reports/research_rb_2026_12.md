# Research, Dec 2026: RB on our own model

BACKLOG §3, "RB on our own model". RB is the one position where our own model (`scripts/own_model.py`, no Sleeper input) trails the Sleeper-input matrix. After the 1 Dec news inputs it was −1.13% pooled 2021–26 (z −2.3). Backs not listed RB1 were −2.5%, more than the whole gap; listed RB1s were level.

**Protocol.**
- Every test is our own model walked rolling origin 2021–26, each week fitted only on earlier weeks.
- Each variant is compared with own_model as is, on identical graded RB rows, paired and clustered by team-game, with seasons pooled at equal weight.
- Verdicts use `own_model.adopt_verdict`: the 2-SE path, or the sound-and-not-harmful path. The targeted rows are the backs that aren't RB1.
- The no-change control scored exactly 0 ± 0.
- Script: `scripts/research_rb.py` (numpy, offline). Numbers are in `reports/research_rb_2026_12.json`: per test, pooled, seasons, 2026, subsets, 2026 week by week, and against the live designs.
- The adopted change was re-run in the config harness with rows rebuilt from raw data (`python scripts/own_model_exp.py full rb_backfield rb_esh rb_snap_jump`, logged in BACKLOG §2).

**Bottom line.**
- **The backup gap is a ranking problem, not a level problem.**
  - Our model is calibrated on backups in every role: the median error is about 0, and about 50% score under the projection.
  - An ex-post median offset per role closes 0% of the gap (MAE 3.855 → 3.854, against the matrix's 3.758).
  - What's missing is ordering the backups: rank correlation is 0.552 for ours against 0.576 for the matrix.
- **Adopted (sound path, near the 2-SE bar): two RB inputs.**
  - `om_rb_esh`: the experts' share of the backfield, his 1/weekly rank over the sum for his team's backs.
  - `om_b_snap_jump`: last game's snap share minus the 3 games before it, 0 for a returner.
  - Full check: **RB +0.48% (z 3.2)**, a win in all six seasons, 2026 +0.71% (z 1.5), backups +0.68% (z 3.2).
  - `FIELDS_VERSION` 10 → 11.
- **RB against the matrix:** −1.13% → **−0.63%** pooled (z −2.3 → −1.3); 2026 +1.58% → +2.24%.
  - Not listed RB1: −2.54% → −1.82%. Listed RB1: +0.2% → +0.5%.
- **RB's switch rule now fails on one count only:** the pooled loss is 0.63%, over the 0.5% limit. It wins or ties in 4 of 6 seasons, 2026 is +2.2% (z 1.7), and z −1.3 isn't significant. The switch stays with the owner.
- **Nothing else helped**, including role offsets, RB1 status, committee tendency, pass-down role, separate fits and a two-stage model.
- **K:** no quick win from this machinery (median offsets −0.03%, ridge ±0.00%). K stays −0.35% against the matrix.

## 1. Decomposition: where the backup error sits (no fitting)

Own and the live designs against actual points, RB rows 2021–26.
- "Bias" is the median of actual − projection.
- "Fix" is the MAE after adding the slice's own ex-post median residual: the most a level change could gain.
- ρ is the Spearman correlation within the slice.

Before the change:

| Slice | n | actual | own / live | bias own / live | MAE own / live (fix) | ρ own / live | own vs live | share of gap |
|---|---|---|---|---|---|---|---|---|
| all RB | 6,816 | 8.99 | 7.72 / 7.64 | −0.02 / −0.01 | 4.75 / 4.69 (same) | 0.668 / 0.681 | −1.1% (z −2.3) | 100% |
| listed RB1 | 2,636 | 13.66 | 12.41 / 12.47 | 0.00 / −0.15 | 6.17 / 6.18 | 0.449 / 0.442 | +0.2% | −10% |
| not RB1 (listed or top share) | 4,398 | 6.07 | 4.78 / 4.65 | 0.00 / 0.00 | 3.85 / 3.76 (3.85 / 3.76) | 0.552 / 0.576 | −2.1% (z −3.1) | 96% |
| role: handcuff (carry share < 15%, RB targets < 20%) | 906 | 3.24 | 2.05 / 1.96 | −0.03 / −0.04 | 2.72 / 2.68 | 0.358 / 0.375 | −1.1% | 8% |
| role: pass down (30%+ of touches are targets) | 1,175 | 6.45 | 4.94 / 4.92 | +0.06 / +0.08 | 4.07 / 3.99 | 0.523 / 0.538 | −1.6% | 20% |
| role: goal line (35%+ of goal-line touches) | 892 | 8.20 | 6.97 / 6.84 | −0.03 / +0.02 | 4.59 / 4.53 | 0.526 / 0.556 | −0.9% | 10% |
| role: split (35%+ of carries) | 436 | 8.33 | 7.17 / 6.97 | −0.09 / −0.20 | 4.61 / 4.46 | 0.539 / 0.579 | −3.6% | 19% |
| **role: change of pace (the rest)** | 989 | 5.31 | 4.07 / 3.80 | −0.07 / +0.11 | 3.65 / 3.46 | 0.442 / 0.506 | **−4.8% (z −3.5)** | **47%** |
| RB1 no listing | 3,543 | 5.69 | 4.48 / 4.34 | 0.00 / 0.00 | 3.67 / 3.60 | 0.539 / 0.559 | −1.7% (z −2.2) | 59% |
| RB1 Questionable or limited | 813 | 7.73 | 6.08 / 5.96 | −0.02 / +0.13 | 4.67 / 4.47 | 0.571 / 0.625 | −3.1% (z −1.8) | 31% |
| RB1 Q, then didn't play (ex post) | 355 | 10.21 | 7.36 / 7.81 | +0.62 / +0.58 | 5.70 / 5.43 | 0.547 / 0.627 | −3.5% | 19% |
| RB1 Q, then played (ex post) | 458 | 5.80 | 5.09 / 4.52 | −0.48 / −0.08 | 3.87 / 3.73 | 0.539 / 0.565 | −1.8% | 9% |
| favoured by 7+ | 641 | 6.67 | 5.41 / 5.12 | −0.07 / +0.08 | 4.04 / 4.01 | 0.579 / 0.599 | −0.1% | 1% |
| within 3 | 1,066 | 6.05 | 4.74 / 4.63 | 0.00 / +0.08 | 3.91 / 3.77 | 0.540 / 0.568 | −3.4% (z −2.7) | 38% |
| underdog 3+ | 1,657 | 5.75 | 4.50 / 4.43 | −0.05 / −0.09 | 3.70 / 3.59 | 0.550 / 0.578 | −2.6% (z −2.3) | 43% |
| won by 14+ (ex post) | 748 | 7.64 | 5.18 / 4.86 | +0.92 / +1.21 | 4.71 / 4.68 | 0.524 / 0.572 | +0.1% | −1% |
| last game snaps < 20% | 1,833 | 3.60 | 2.65 / 2.57 | −0.15 / −0.19 | 2.86 / 2.77 | 0.402 / 0.442 | −2.8% (z −2.4) | 40% |
| last game snaps 20–40% | 1,560 | 6.32 | 4.90 / 4.76 | +0.06 / +0.30 | 4.07 / 3.96 | 0.393 / 0.430 | −2.2% (z −2.0) | 38% |
| last game snaps 40%+ | 1,005 | 10.21 | 8.48 / 8.28 | +0.24 / +0.52 | 5.33 / 5.25 | 0.444 / 0.465 | −1.5% | 22% |
| snaps +15 points last game | 653 | 8.16 | 6.43 / 6.37 | +0.41 / +0.44 | 4.76 / 4.62 | 0.498 / 0.545 | −2.2% | 18% |
| head coach's RB1 share 70%+ | 1,569 | 5.57 | 4.37 / 4.17 | −0.06 / +0.01 | 3.69 / 3.54 | 0.522 / 0.544 | −4.3% (z −3.3) | 66% |
| head coach's RB1 share < 60% | 173 | 5.22 | 4.56 / 4.50 | −0.10 / −0.33 | 3.48 / 3.53 | 0.428 / 0.446 | +2.7% | −5% |
| team RB1 share 70%+ | 1,761 | 5.46 | 4.34 / 4.14 | −0.14 / −0.06 | 3.66 / 3.50 | 0.533 / 0.564 | −4.6% (z −3.9) | 78% |
| carry-share volatility 0.12+ | 1,917 | 6.74 | 5.62 / 5.50 | −0.20 / −0.14 | 4.12 / 3.96 | 0.556 / 0.594 | −3.8% (z −3.7) | 79% |
| returner | 610 | 3.24 | 2.41 / 2.60 | −0.01 / −0.33 | 2.58 / 2.48 | 0.480 / 0.550 | −4.9% | 21% |

Every row from "RB1 no listing" down is a back who isn't RB1.

- **Level vs ranking.** Bias is near zero in every role, and the level fix leaves every MAE the same: 3.855 → 3.854 with an ex-post offset per role, against the matrix's 3.758. The matrix is better at ordering backups within each slice (ρ +0.02 to +0.06).
- **Where the gap is concentrated:**
  - change-of-pace backs (47% of it);
  - backups behind a dominant RB1 (team RB1 share 70%+: 78%);
  - unstable carry shares;
  - an RB1 listed Questionable. The matrix separates "he'll sit" from "he'll play" better, with late news.
- Game script ex post moves the level for both models alike (won by 14+: both about 1 point low), so it isn't a gap.
- By our projection bin, backups are calibrated (47–54% score under); the matrix is a little high under 2 and low over 4.

## 2. Tests (RB, % of MAE pooled 2021–26, z; + = better than own_model as is)

The targeted rows are the backs that aren't RB1 (n 4,398), unless the test says otherwise. "vs live" is the variant against the matrix pooled (the control is −1.13%).

| Variant | pooled (z) | seasons z 2021–26 | 2026 (z) | targeted z | vs live | verdict |
|---|---|---|---|---|---|---|
| offsets: calibration tier non-RB1 | +0.02 (0.3) | +0.5 +0.4 −0.7 +0.1 +0.2 +0.1 | +0.01 | 0.5 | −1.11 | no (nothing to gain) |
| offsets: calibration tier, not listed | −0.06 (−0.8) | | 0.00 | −0.4 | −1.19 | no |
| offsets: out-of-sample offset by role | −0.12 (−1.9) | −1.3 −2.0 −0.9 +0.1 −1.8 +0.3 | +0.07 | −1.4 | −1.25 | no |
| offsets: role flags as inputs | −0.16 (−1.5) | | +0.12 | −1.7 | −1.30 | no |
| status: RB1 Questionable/limited (× share) | −0.02 / −0.08 | | 0.00 | −2.5 (RB1-Q rows) | −1.15 | no |
| status: RB1's chance of missing (× shares) | −0.01 to +0.01 | | 0.00 | −0.8 | −1.14 | no |
| spikes: last game's snaps | +0.16 (1.5) | +1.8 +1.0 +0.1 +1.8 −0.1 −0.7 | −0.19 | 2.3 (jump rows) | −0.96 | no, in the adopted one |
| spikes: snap jump | +0.18 (1.5) | +1.5 +0.7 −0.6 +1.5 +0.1 +0.8 | +0.27 | 2.3 | −0.95 | no, in the adopted one |
| spikes: snap + opportunity jump | +0.22 (1.8) | | +0.29 | 2.2 | −0.91 | returners −0.7% |
| **spikes2: jumps, not for returners** | +0.31 (2.3) | +1.9 +2.7 +0.1 +0.3 +0.1 +0.7 | +0.28 | 2.4 | −0.81 | a returner's last game is before his absence |
| spikes2: snap jump only, not for returners | +0.24 (1.8) | | +0.28 | 2.2 | −0.89 | in the adopted one |
| vol: carry-share volatility | −0.02 / 0.00 | | | | −1.15 | no |
| committee: team or coach RB1 share (2020+) | −0.02 to +0.01 | | | | −1.14 | no |
| committee: coach share × role | −0.14 (−1.9) | | | | −1.27 | no |
| passdown: targets per touch / RB-target share | +0.01 / −0.04 | | | | | no |
| passdown: third/fourth-down share (play by play) | +0.06 (2.3) | +0.6 +1.9 +0.5 +2.1 +0.9 +0.2 | +0.01 | 1.2 | −1.07 | too small (and nothing on top of the adopted one) |
| passdown: two-minute share; all | −0.01 / −0.07 | | | | | no |
| split: separate fits RB1 / not RB1 | **−1.18 (−3.6)** | | +0.37 | −0.5 | −2.32 | no: half the rows each fit |
| split: separate fits listed / not listed | −0.95 (−3.1) | | | | | no |
| split: core inputs × not RB1 | −0.34 (−1.5) | | | | | no |
| two-stage: P(5+ pts) × points given a role (mixture median) | **−2.46 (−7.3)** | | −2.79 | −7.2 | −3.62 | no |
| two-stage, blended 50/50 with own | −0.46 (−2.7) | | | | | no |
| **ecr: experts' share of the backfield** | +0.24 (2.2) | +1.1 +2.0 +0.2 +1.0 +0.5 +0.8 | +0.26 | 2.4 | −0.89 | in the adopted one |
| ecr: weekly + rest-of-season share | +0.23 (2.1) | | +0.29 | 2.4 | | no (rest of season adds nothing) |
| ecr: log-rank gap to the top teammate | +0.12 (1.3) | | +0.23 | 1.5 | | no |
| ecr: RB1's weekly vs rest-of-season rank | +0.01 (0.2) | | −0.09 | 0.4 | | no |
| ecr: experts' top back flag; all | +0.06 / +0.09 | | | | | no |
| combo: share + both jumps | +0.46 (2.9) | +1.7 +3.1 +0.2 +1.1 +0.2 +1.1 | +0.51 | 2.5 | −0.67 | ≈ adopted |
| combo: share + jumps + third down | +0.44 (2.8) | | +0.56 | 2.2 | −0.69 | no |
| combo: share + gap + jumps | +0.36 (2.3) | | +0.43 | 1.9 | −0.76 | no |
| **combo: share + snap jump (adopted)** | **+0.50 (3.3)** | +1.9 +2.7 +0.5 +1.5 +0.3 +1.4 | **+0.66 (1.5)** | **2.7** | **−0.63** | **adopted** |

The combo is the best of four; the other three are within 0.14% of it.

**Round 2: on top of the adopted pair** (the control is the pair):

| Added | pooled (z) | 2026 (z) | verdict |
|---|---|---|---|
| opportunity jump | −0.04 (−0.5) | −0.15 | no |
| third-down share | +0.01 (0.2) | +0.10 | no |
| rest-of-season share / gap to top / experts' top | −0.06 (−1.6) / −0.12 (−2.2) / −0.07 (−1.7) | | no |
| RB1's weekly vs rest-of-season rank | +0.01 (0.3) | −0.01 | no |
| RB1's chance of missing / RB1 Questionable | −0.09 (−1.2) / −0.13 (−1.5) | | no |
| head coach's RB1 share | −0.11 (−2.9) | −0.15 | no |
| targets per touch / last snaps / volatility | −0.04 / −0.02 / −0.06 | | no |
| calibration tier non-RB1 | −0.08 (−1.0) | +0.06 | no |

**Full check of the adopted change** (rows rebuilt from raw data, the wired fields; BACKLOG §2):

| | pooled % (z) | 2026 % (z) | backups % (z), n 4,180 | seasons % (z) |
|---|---|---|---|---|
| **rb_backfield** (both) | **+0.48 (3.2)** | **+0.71 (1.5)** | **+0.68 (3.2)** | +0.56 (1.9), +0.85 (2.6), +0.18 (0.4), +0.51 (1.3), +0.08 (0.3), +0.71 (1.5) |
| rb_esh alone | +0.23 (2.1) | +0.29 (0.9) | +0.36 (2.3) | wins or ties in 6 of 6 |
| rb_snap_jump alone | +0.22 (1.7) | +0.33 (0.9) | +0.35 (1.9) | wins or ties in 6 of 6 |

- **Path:** sound. The 2-SE path needs ≥ 0.5%; the research harness scored the pair +0.50% and the rebuilt rows +0.48%.
- **Events** (all RB rows):
  - returner +0.61% (z 1.4);
  - QB change +0.82% (z 1.6);
  - teammate out +0.27% (z 1.0);
  - **new team −1.10% (z −1.4)**: worse.
- **2026 week by week** (RB/WR/TE pooled, only RB changed): 7 of 10 weeks better. Weeks 6, 9 and 10 were worse (−0.26%, −0.18%, −0.56%).
- **Player-season view:** over-performers' late residual z −0.7; under-performers' z +0.1.
- **Paired subsets** (the research run): listed RB1 +0.29%, not listed +0.68% (z 3.2), pass down +0.90% (z 2.3), change of pace +0.91% (z 2.0). Split backs are worse, at −0.24% (z −0.4).
- **Sound because:**
  - the decomposition shows backups are ranked worse, not placed wrong;
  - the experts' weekly ranks carry the week's workload news (they were adopted 29 Nov at 2-SE), and the way they rank a back against his own teammates is that news for the backfield;
  - a back whose snaps jumped last game has a bigger role now. A returner's last game comes before his absence, so it is left out.

**What didn't work, and why:**
- Offsets and tiers: the level was already right.
- Separate fits: halving the rows costs more than the different slopes gain.
- The two-stage mixture: its median sits far from the outcomes; the mixture of "no role" and "role" is too wide.
- RB1-status inputs: the RB1's status and p_play already enter through `vacated` and the availability-adjusted shares. Questionable alone can't tell who will sit, which is what the matrix's late news knows.
- Committee tendency: a coach's RB1 share is in the shares already.
- Pass-down role: targets per touch are already in the component points.

## 3. After: RB against the matrix (`research_rb.py --after`)

| | before | after |
|---|---|---|
| RB pooled 2021–26 | −1.13% (z −2.3) | **−0.63% (z −1.3)** |
| RB 2026 | +1.58% | **+2.24% (z 1.7)** |
| not listed RB1 | −2.54% (z −3.7) | −1.82% (z −2.6) |
| listed RB1 | +0.2% | +0.5% |
| change of pace | −4.8% | −4.1% |
| switch rule (`own_model.switch_verdict`) | fails | fails on the pooled loss only (0.63% > 0.5%). Wins or ties in 4 of 6 seasons, and 2026 is a win. |

By season, own vs live is 2021 −2.5% (z −2.0), 2022 −0.7%, 2023 −2.0% (z −1.7), 2024 −1.1%, 2025 0.0% and 2026 +2.2%.

What's left is still ranking (ρ 0.554 vs 0.576 on backs who aren't RB1). It sits in change-of-pace backs, backups to a bell cow, and RB1-Questionable weeks. The matrix's news about who will actually sit is what we lack there.

## 4. K (−0.35% against the matrix)
- Median offsets for K: −0.03% (z −0.1).
- Ridge ×0.1 and ×10: ±0.00%.
- Nothing quick. The matrix's K edge is Sleeper's projection inside it, and our K inputs already carry the lines.

## 5. Wired in (live)
- **`scripts/own_model.py`:**
  - `om_b_snap_jump`: computed by `trend` as `b_snap_jump`, and set to 0 by `trend_fields` when `om_back` is 1.
  - `om_rb_esh`: `add_backfield`, which `add_ecr` calls. It is None without a dated scrape, and it is in `NEEDS`, as the ranks are.
  - `_RB_IN` added to `FEATURES["RB"]`.
  - `ensure_fields` refills `om_rb_esh` cheaply on rows packed without it.
  - `FIELDS_VERSION` 11. Runtime is stdlib only.
- **`scripts/own_experiments.py`:** a grading target `backup` (RB rows not listed first on the depth chart).
- **`data/experiments.json`:** `rb_backfield` (adopted), with `rb_esh` and `rb_snap_jump` as done.
- **Live check, Week 12 of 2026** (`matrix.Universe` + `week_rows` + `matrix.live`, live data):
  - all 123 RB rows carry `om_rb_esh`, and 76 have a non-zero snap jump;
  - RB runs on our model (switched), and the board's factor list shows both inputs;
  - lead backs gain from the share: Bijan Robinson 0.96 → +1.0 pt, James Cook +1.0;
  - backups lose: Ray Davis −0.55, Khalil Herbert −0.54;
  - a jump adds: Ty Johnson +0.15 snaps → +0.35 pts;
  - a drop costs: D'Andre Swift −0.32 → −0.81.

## Files
- **New:**
  - `scripts/research_rb.py`;
  - this report and its JSON.
- **Changed:**
  - `scripts/own_model.py`, `scripts/own_experiments.py`;
  - `data/experiments.json`;
  - `tests/test_own_model.py`: class Backfield, the `backup` target, and synth rows that carry the share;
  - `CLAUDE.md`, `BACKLOG.md` (§2 full-check log, §3).
- `.cache/rb_down_{season}.json`: third-down touches from play by play (research only).
