# The keeper carryover's games handling, re-derived

23 Dec 2026. Owner, 23 Dec: "Our thumb sucking value can't be what we use. It must be derived from data."
Method: `reports/derivation_protocol.md`. Follow-up 1 of `reports/research_keeper_proj_bias.md` (section 7).
Nothing live changes: the derived form is wired behind a switch that is off.

- Code: `scripts/dev/carrygames/carry_score.py` (reads the keeper-bias replay, `scripts/dev/kproj/kproj_prep.py`).
- Registry: `reports/registry/keeper_carry_games.jsonl`. Three registrations, each before its scores: the share,
  penalty, floor, shared and product forms; then the missed-games share; then the decision-week split.
- Switch: `keepers.DERIVED_CARRY`, off when this was written, **on since 23 Dec 2026** (owner: "Re-check cut, then on"; `reports/research_keeper_cut_recheck.md`), params `data/keepers_carry_params.json` (today's
  `data/keepers_params.json` is untouched), `keepers.carry_derived`, `CARRY_EARLY_GAMES = 8`.
  Test: `tests/test_carry_games.py`, in `OFFLINE_TESTS`.

## Summary

| Question | Answer |
|---|---|
| What is wrong today? | Two things. The games term reads a raw count (`min(games, 17) / 17`), so 7 of 7 in October reads like 7 of 17. And its ridge penalty (0.5) shrinks a full season to 2–10 points; unpenalised it is 38–128. |
| Derived games term | Games as a share of his team's games so far, per position. Penalty 0 once his team has played 9+ games (68% 0–0.008); 0.25 before that, where the term adds nothing (plateau 0.06 and up). |
| One penalty for all weeks (the registered primary) | 0.015 (68% 0.004–0.03, walk-forward 0.06 / 0.03 / 0.03). Passes the sound path. The split beats it paired (MAE z +1.9; +3.3 with the correction on). |
| Floor (`CARRY_MIN_GAMES`) | 4. The walk-forward pick in every origin and the pooled optimum on today's fit (68% 4–4, 95% 2–4). On the derived fit 1–4 are level and 5+ loses. |
| Games term by position | Kept per position: QB's is 2.1 SE above a shared one. A shared term gains nothing (paired z +0.1). |
| Sound path, derived form | Passes, correction off and on: MAE z +2.7 / +1.5 / +1.8 (pooled / 2025 origin / played under 80%); on: +2.1 / +1.5 / +3.0. Brier z +0.9 (on +0.7). |
| Best two | +2.0 points a team-season (z 0.8); with the correction on +4.8 (z 2.0). |
| Does the correction's +12.5 shrink? | Not measurably. On the derived form its optimum is 12.5 again (68% 8.75–16.25; change 0 ± 1.25). The bias it fixes falls from 9.4 to 6.8 points, so they overlap in part. Keep 12.5. |

## 1. Data and method

- The keeper-bias replay, unchanged: origins 2022–25 (outcomes 2023–26), decisions before Weeks 5, 8, 11, 14 and
  at the season's end, strict refits. 4,156 rows on 1,025 player-seasons; 3,553 are carryover rows (the others are
  prospect-model rows and never move). Held-out scores are origins 2023–25: 3,078 rows, 658 of them "targeted"
  (played under 80% of his team's games). Today's MAE there is 53.9 points.
- Every form refits `keepers_fit.fit_carryover`'s regression on the pairs before the origin and serves its own
  residual SD. The control (today's form) reproduces the replay's projections exactly and, fitted as the live
  params were, reproduces `data/keepers_params.json` to the last digit.
- The value is picked on next-season points MAE (a model input). Brier of "worth keeping" (rounds 2–13) and the
  league's best-two choice (36 team-seasons) are reported beside it. Each is scored with the projection correction
  (`keepers.kproj`, +12.5 under replacement) off and on.
- "Held out": each origin is scored at the value picked on the origins before it. SEs: bootstrap over
  player-seasons, and over team-seasons for the best two. Positive z is better than today.
- Team games behind each decision: 4 (Week 5), 6–7 (Week 8), 9–10 (Week 11), 12–13 (Week 14), 17 (end).

## 2. Every form, held out against today

Correction off:

| Form | Derived value | MAE, points (z pooled / 2025 / under 80%) | Brier z (pooled / 2025 / under 80%) | Best two, points a team-season (z; 2025 z) |
|---|---|---|---|---|
| (a) Today | count / 17, penalty 0.5, floor 4 | 0 | 0 | 0 |
| (b) Share of team games, one penalty (primary) | penalty 0.015 | −0.53 (+2.2 / +1.2 / +1.4) | +1.0 / +1.2 / −0.1 | +2.0 ± 1.6 (+1.2; +1.3) |
| (b) Raw count, penalty refitted | penalty 0.25 | +0.06 (−0.6 / +0.6 / +1.5) | −1.2 / −1.2 / −0.8 | +2.0 ± 1.1 (+1.8; +0.5) |
| **(b) Share, penalty by season stage** | **0.25 up to 8 team games, 0 after** | **−0.73 (+2.7 / +1.5 / +1.8)** | **+0.9 / +1.0 / −0.1** | **+2.0 ± 2.4 (+0.8; +0.5)** |
| (b) Missed-games share (1 − missed / 17) | penalty 0.015 | −0.38 (+1.7 / +0.6 / +0.6) | +1.2 / +1.2 / +0.7 | +2.0 ± 1.6 (+1.3; +1.3) |
| (c) Floor, grid 1–12, today's fit | 4 | 0 | 0 | 0 |
| (c) Floor as a share of team games | 0.6 | −0.29 (+0.9 / 0.0 / 0.0) | +1.7 / +1.2 / +1.1 | −0.1 ± 1.7 (−0.1; +0.4) |
| (b) × (c) jointly | penalty 0.008, floor 3 (picks: floor 4 every origin) | as (b) primary | as (b) primary | as (b) primary |
| (d) One games term for all positions | penalty 0.008 | −0.54 (+2.0 / +1.4 / +0.6) | +0.9 / +1.0 / −0.5 | +2.5 ± 2.0 (+1.2; +1.1) |
| Points a game × share added | terms shrunk away (penalty 16) | +0.12 (−0.4 / −1.2 / −0.1) | −1.7 / +0.9 / −0.7 | −2.7 ± 1.8 (−1.6; +0.1) |

Correction on (both sides corrected at 12.5):

| Form | MAE, points (z pooled / 2025 / under 80%) | Brier z (pooled / 2025 / under 80%) | Best two (z; 2025 z) |
|---|---|---|---|
| (b) Share, one penalty (primary) | −0.22 (+1.0 / +0.9 / +2.6) | +0.7 / +1.4 / +0.8 | +3.4 ± 1.7 (+2.0; +2.1) |
| (b) Raw count, penalty refitted | −0.15 (+1.6 / +1.9 / +2.6) | −0.2 / −0.8 / −0.2 | +1.5 ± 1.0 (+1.5; +1.0) |
| **(b) Share, penalty by season stage** | **−0.56 (+2.1 / +1.5 / +3.0)** | **+0.7 / +1.4 / +0.7** | **+4.8 ± 2.4 (+2.0; +1.5)** |
| (b) Missed-games share | 0.00 (0.0 / −0.1 / +0.8) | +0.8 / +1.3 / +1.5 | +3.2 ± 1.7 (+1.9; +2.1) |
| (c) Floor as a share of team games | +0.02 (−0.1 / −0.4 / −0.3) | +1.5 / +1.1 / +1.1 | +0.4 ± 1.8 (+0.2; +0.6) |
| (d) One games term for all positions | −0.16 (+0.6 / +1.0 / +1.9) | +0.5 / +1.2 / +0.4 | +4.2 ± 2.1 (+2.0; +1.5) |
| Points a game × share added | +0.39 (−1.4 / −2.4 / +0.3) | −2.0 / +0.4 / −0.4 | −1.4 ± 1.7 (−0.8; +1.0) |

## 3. The readings

### 3.1 (b) The games term: a share, and its penalty

The fit is a ridge regression; today the games coefficient carries a penalty of 0.5 × the weights' sum. Grid: 0,
0.004, 0.008, 0.015, 0.03, 0.06, 0.125, 0.25, 0.5 (today), 1, 2, 4, 16 and no games term. 0 is plain least squares,
so the grid cannot go below it.

| Reading | Share of team games | Raw count (today's input) |
|---|---|---|
| Pooled optimum | 0.015 | 0.25 |
| Bootstrap of the optimum | 68% 0.004–0.03, 95% 0–0.06 | 68% 0.125–0.5, 95% 0.125–2 |
| Plateau | 0–0.03 (6 of 14), centre 0.012 | 0.125–1 (4 of 14) |
| Walk-forward picks | 0.06 (2023), 0.03, 0.03, 0.015 (for 2026) | 0.125, 0.125, 0.25, 0.25 |

- **The share matters more than the penalty.** With the raw count, lowering the penalty makes things worse fast
  (penalty 0: MAE +2.8, z −5.0), because in season a full-time player reads 4 / 17. That is why the fit shrank it.
  With the share the curve turns: no games term −1.6 z, penalty 0.5 +0.6, 0.06 +2.0, 0.015 +1.6, 0 +1.0
  (in-sample z against today).
- Share against raw count, each at its walk-forward pick, paired: MAE z +2.1, Brier z +1.2.
- Today's coefficient for a full season, by origin: QB 7–12, RB 0.4–4.6, WR 4.8–5.9, TE 1.2–4.3 points.

### 3.2 The cell test: the penalty differs by decision week

Penalty optimum by cell on the share form, against the pooled 0.015 (bootstrap of the difference, log scale):

| Cell | Rows | Optimum | Less pooled, z |
|---|---|---|---|
| Before Week 5 | 724 | no games term | +3.0 |
| Before Week 8 | 811 | 0.125 | +0.8 |
| Before Week 11 | 842 | 0.004 | −1.2 |
| Before Week 14 | 866 | 0 | −2.3 |
| Season's end | 913 | 0 | −2.4 |
| QB / RB / WR / TE | 666 / 1,102 / 1,735 / 653 | 0.015 / 0 / 0.03 / 0.5 | 0.0 / −1.7 / +0.4 / +0.4 |
| Played under half / 50–80% / 80%+ | 228 (thin) / 708 / 3,220 | 0 / 0.015 / 0.03 | −1.8 / 0.0 / +0.3 |
| Projected starter / the rest | 757 / 3,399 | 0.06 / 0.015 | +0.2 / 0.0 |

Three cells are over 2 SE from pooled, all by decision week. Position, played share and starters are not.

Two forms were registered from this, after the first scores (so neither is the primary):
- **Missed-games share** (1 − games missed so far / 17, so 3 of 4 reads 16 of 17): loses to the plain share
  paired (MAE z −1.7; −2.5 with the correction on), and the week cells still differ (z +2.6, −2.1). Not kept.
- **The split, as the cell rule says:** one penalty for decisions before Weeks 5 and 8 (4–7 team games), one for
  the rest (9+ team games). Registered rule: keep it only if it beats the single penalty paired, pooled MAE z ≥ 1.
  It does: z +1.9 (2025 origin +1.2); with the correction on +3.3 (+2.2). Brier level (z +0.2). Kept.

| Reading | Early (4–7 team games, 1,535 rows) | Late (9+ team games, 2,621 rows) |
|---|---|---|
| Pooled optimum | 0.25 | 0 |
| Bootstrap of the optimum | 68% 0.06 to no term, 95% 0.03 to no term | 68% 0–0.008, 95% 0–0.015 |
| Plateau | 0.06 and up (9 of 14): over half the grid, so the pooled optimum | 0–0.015 (4 of 14) |
| Walk-forward picks | no term (2023), 1.0, 0.5, 0.25 (for 2026) | 0.008, 0.008, 0.004, 0 |
| In-sample MAE against today | −0.02 (z +0.2): nothing | −1.02 (z +2.6) |

- **Early in the season the games term adds nothing at any penalty from 0.06 up.** Four to seven team games say
  little about durability. Below 0.06 it hurts (penalty 0: +0.75, z −1.5).
- **Late, the term should not be shrunk at all.** Fitted on the pairs today's params read, a full season against
  none is worth QB 128, RB 38, WR 71, TE 48 points (today 10, 2, 4, 2). The curve falls steadily from 0 to today's
  0.5 (z +2.6 → +1.3) and is worse than today above it. 0 is the bound, not a grid edge to extend.
- The boundary between the two (`CARRY_EARLY_GAMES` 8) is the midpoint between the team games replayed (7 and 9).
  A finer boundary needs decision weeks 9 and 10 replayed.

### 3.3 (c) The floor

`carry_ppg` reads season points / max(games, floor). Grid 1–12 (extended past 8 until the curve was far down).

| Fit | Pooled optimum | Bootstrap | Walk-forward picks | Curve, MAE less floor 4 (z) |
|---|---|---|---|---|
| Today's | 4 | 68% 4–4, 95% 2–4 | 4, 4, 4, 4 | 1 +0.30 (−1.5); 3 +0.22 (−1.5); 5 +0.56 (−2.6); 6 +1.62 (−4.9); 8 +4.2 (−7.7); 12 +8.7 (−9.5) |
| Share form, joint with the penalty | 3 | 68% 1–4, 95% 1–5 | 4, 4, 4, 3 | 1 −0.01 (+0.1); 3 −0.02 (+0.2); 5 +0.19 (−1.0); 6 +1.12 (−3.4) |
| Missed-games form, joint | 4 | 68% 4–5, 95% 2–5 | 5, 5, 4, 4 | 1 +0.28 (−1.6); 3 +0.21 (−1.6); 5 +0.12 (−0.6) |

- **The derived floor is 4.** It is the pooled optimum and every walk-forward pick on today's fit, and the curve
  falls on both sides. On the share form floors 1–4 are level (3 is better by 0.02 points, z +0.2; with the
  correction on 3 is worse, z −1.0) and the walk-forward pick was 4 in all three scored origins.
- **A floor that scales with his team's games** (points / max(games, f × team games); optimum f = 0.6, 68%
  0.4–0.7) is the best form on the Brier (z +1.7) but not on the points error (z +0.9; 2025 origin 0.0) and does
  nothing for the best two (−0.1). It over-corrects: at the season's end the under-half rows go from 15 points too
  high to 11 too low, and rows at 50–80% get worse (MAE z −1.8). Against the share form paired: MAE z −0.9,
  Brier z +1.1. Not kept; the games term does the same job more cleanly.

### 3.4 (d) The games term by position

Unpenalised coefficient for a full season, pairs with a target before 2026 (bootstrap of the pairs):

| | Coefficient ± SE | Pairs | Less the shared one, z |
|---|---|---|---|
| Shared (one for all four) | 77 ± 17 | 1,165 | |
| QB | 128 ± 33 | 191 | **+2.1** |
| RB | 38 ± 37 | 306 | −1.3 |
| WR | 71 ± 16 | 492 | −0.3 |
| TE | 48 ± 27 | 176 | −1.1 |

QB is over 2 SE from the shared value, so each position keeps its own (the fit already works that way). The shared
form against the per-position one, paired and held out: MAE z +0.1, Brier z +0.4. No gain from pooling. RB's own
term is not separable from 0; it stays as fitted.

Points a game × share (a missed game costing in proportion to his level) picks a penalty that removes both terms
and fails (MAE z −0.4, Brier z −1.7, best two −2.7).

## 4. Sound path for the derived form (share of team games, penalty by season stage)

| Test | Correction off | Correction on |
|---|---|---|
| MAE, pooled (3,078 rows) | z +2.7 (−0.73 points, 1.4%) | z +2.1 (−0.56) |
| MAE, 2025 origin (2026 outcomes) | +1.5 | +1.5 |
| MAE, targeted: played under 80% (658 rows) | +1.8 (−1.30) | +3.0 (−2.15) |
| MAE by origin 2023 / 2024 / 2025 | +1.4 / +1.9 / +1.5 | +1.0 / +1.2 / +1.5 |
| Brier, pooled | +0.9 | +0.7 |
| Brier, 2025 origin / targeted | +1.0 / −0.1 | +1.4 / +0.7 |
| Best two, points a team-season | +2.0 ± 2.4 (z +0.8) | +4.8 ± 2.4 (z +2.0) |
| MAE by cell: QB / RB / WR / TE | +1.8 / +2.8 / +1.2 / −0.8 | +1.7 / +2.3 / +0.8 / −1.3 |
| MAE by cell: Week 5 / 8 / 11 / 14 / end | +0.1 / +0.8 / +2.3 / +2.3 / +2.9 | −1.1 / −1.3 / +1.6 / +2.1 / +2.8 |
| MAE by cell: under half / 50–80% / 80%+ | +2.3 / −0.1 / +2.1 | +3.0 / +1.4 / +0.5 |
| MAE by cell: projected starters / the rest | +0.5 / +2.8 | +0.6 / +2.1 |

**Passes** every registered leg (MAE pooled, latest and targeted ≥ −1; Brier pooled ≥ −1), off and on. The single
penalty (the primary) passes too: section 2.

Bias (scored less projected), held out, today → derived:

| Cell | Rows | Today | Derived (split) | Single penalty |
|---|---|---|---|---|
| All | 3,078 | +9.5 | +6.9 | +6.0 |
| Season's end, played under half | 70 (thin) | −15.1 | +9.1 | −1.4 |
| Season's end, 50–80% | 138 | +0.9 | +6.6 | +4.0 |
| Season's end, 80%+ | 466 | +14.6 | +9.0 | +11.5 |
| Projected starters | 585 | −4.9 | −6.6 | −7.2 |
| The rest | 2,493 | +12.9 | +10.1 | +9.1 |

What a switch-on would do, late in the season (the late fit): a 27-year-old WR at 12 points a game reads 110.3
today after 16 of 16 games and 108.3 after 8 of 16. Derived: 120.3 and 85.0.

## 5. The projection correction once the games term is right

The correction's level under replacement, re-derived on each form (pooled Brier optimum, grid 0–30 by 1.25):

| Projection | Optimum | 68% (95%) | Walk-forward picks | Less today's ± SE | Bias under replacement / starters |
|---|---|---|---|---|---|
| Today's carryover | 12.5 | 8.75–17.5 (6.25–21.25) | 6.25, 10, 11.25, 12.5 | | +9.4 / −3.3 |
| Share, one penalty | 11.25 | 8.75–16.25 (5–20) | 2.5, 8.75, 8.75, 11.25 | −1.25 ± 1.15 | +5.5 / −7.6 |
| **Derived (split)** | **12.5** | 8.75–16.25 (5–20) | 2.5, 8.75, 10, 12.5 | 0 ± 1.25 | +6.8 / −7.0 |

- **The level does not shrink measurably.** The optimum is 12.5 on the derived form and one grid step lower on
  the single penalty (−1.25 ± 1.15). The walk-forward picks are 1 to 4 points lower in the earlier origins.
- **They overlap in part.** The games term removes about a quarter of the bias the correction was fitted to
  (+9.4 → +6.8 under replacement). The rest is still there, so the correction is still needed; the two together
  beat either alone on the best two (+4.8 against +2.0 for the games term and +0.8 for the correction).
- `KPROJ_REST_B` stays 12.5. Re-derive both together when 2027's outcomes are in.

## 6. The switch

- `keepers.DERIVED_CARRY` (on since 23 Dec 2026). On, `keepers.player_value` (the board's only call) passes his team's games
  (`keepers.carry_team_games`, from `set_prospect_inputs`; no team reads the most any team has played) and
  `keepers.project(..., served=True)` returns `carry_derived`: the late fit, or the early fit while his team has
  played 8 or fewer games; games as a share of his team's games; the floor unchanged. So `proj_pts`, `par`,
  `value`, `margin`, `option`, `p_worth`, `keeper_loss`, stash odds, trade values and the Draft board all follow.
- QB/RB/WR/TE only. K and DEF, prospect-model rows, and any caller that passes its own fit (`keepers_fit`,
  research scripts) are untouched. With the params file missing, today's projection serves.
- `data/keepers_carry_params.json` is fitted on the pairs today's params read (targets before 2026). The next
  `keepers_fit.py` run does not refresh it: `python scripts/dev/carrygames/carry_score.py params <scratch> 0 0.25`
  does, after `kproj_prep.py`. Moving that fit into `keepers_fit.main` is the follow-up if the switch goes on.
- After the season the build reads 16 team games, so 16 of 16 is a full share.

## 7. What this can't see

- **The split was not the first registration.** It is the cell rule's own test and it was registered before its
  scores, but after two rounds of scores on the same rows. The primary (one penalty, 0.015) passes on its own and
  is the fallback: `carry_score.py params <scratch> 0.015 0.015` writes it.
- Four origins; the 2022 origin's fit has one season pair (38 QBs). Seasons move together, so the SEs flatter.
- Early weeks with the correction on are a little worse than today (Week 5 z −1.1, Week 8 z −1.3), and TE is
  (z −1.3). None is a registered leg; all are small in points. Watch them at the 2027 re-run.
- Projected starters read 5 points too high today and 7 with the derived form (SE about 6). The under-half cell at
  the season's end is 70 rows.
- Not tested here: R3's in-season spread on, and the possible-keeper cut (now 0.35) on the derived projection.
  The cut should be re-read on it before a switch-on, as it was for the correction.
- One league for the best two: 36 team-seasons, 33 of 180 choices changed.

## 8. Reproduce
```
python scripts/dev/kproj/kproj_prep.py <kproj scratch>                               # the replay; shared cache only
python scripts/dev/carrygames/carry_score.py register
python scripts/dev/carrygames/carry_score.py score <kproj scratch> <scratch>         # -> <scratch>/carry.json, about 2 minutes
python scripts/dev/carrygames/carry_score.py params <kproj scratch> 0 0.25           # -> data/keepers_carry_params.json
```
Every variant run is in the registry: `b_team_share` (primary), `b_raw_count`, `c_floor`, `c_floor_share`,
`bc_joint`, `d_shared`, `bx_product`, `b_missed`, `bm_joint`, `b_split`; and `rest_b_after` for the correction.
