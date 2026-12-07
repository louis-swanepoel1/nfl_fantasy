# League-scoring points history (BACKLOG plan row 3, §6 M2)

Research phase 1 of 2, 7 Dec 2026. Branch `claude/league-points`. Research code: `scripts/dev/lpts/`. Nothing live was
changed; phase 2 does the build.

## Verdict

**Build it in the Base model at RB and WR; leave TE; the Blend model needs no input swap of its own.**

| Model × position | Build | Evidence (rolling origin 2021–26, paired, clustered by team-game) |
|---|---|---|
| Base RB | **Swap**: points history on league scoring (variant A) | +1.01% of MAE (z 6.3), 6/6 seasons, 2026 +1.67% (z 3.1); returners +3.7% (z 3.5). Passes the 2-SE path. Adding the returns input on top (A+B) is no better (+0.98%). |
| Base WR | **Swap + `om_ret`** (A + B) | +1.68% (z 9.1), 6/6, 2026 +2.31% (z 3.5); returners +8.0% (z 7.5). Passes the 2-SE path. A alone +1.29% (z 9.0), B alone +1.60% (z 8.7). |
| Base TE | **No change** | A +0.00% (z 0.0) but 2026 z −1.09 (fails the sound path); A+B −0.03%. TEs don't return kicks (0.08% of TE points). |
| Base QB, K, DEF | Nothing to do | Their inputs don't read `_game`'s points (QB uses the matrix's league-scored `recent` and `qb_proj`). |
| Blend RB/WR/TE | **No separate input swap**; take the Base change through (rebuilt `om_*` columns and the champion) | The `p_fantasy_points_ppr_*` swap is a linear mix of columns the matrix already has, so the members barely move: WR ±0.0–0.2% with M1 noise, RB +0.00%, TE level. Carrying the Base change through the rebuilt `om_*` columns and the champion lean: RB +0.05% (z 2.0, 6/6), WR +0.11% (z 2.2, 6/6, on main's current K3 penalties); sound path, not 2-SE (table B2). |

The whole gap is in the **Base model**: `own_model._game` scores history on nflverse PPR while the target is league
points, so every level input under-rates returners. In the Blend the target is already league points and its 28
return columns sit beside the PPR columns, so a linear member can (and does) rebuild league points itself.

What the Blend still misses on returners (median actual − served, 40+ return yards a game: RB +1.46, WR +0.64) closes
only a little through the Base change (RB → +1.32, WR → +0.40). That is a Blend calibration question (the median member
shrinks a rare input), not a scoring one; it is noted for the research queue below.

## 1. Inputs built on standard PPR (file:line, main at 683bc5f)

**Base model (`scripts/own_model.py`)**
- `own_model.py:261–271` `_game`: `pts = fantasy_points_ppr`; `ntd = pts − 6·TDs − 4·pass TDs`; `rush`/`rec` are hard-coded
  0.1/yd, 6/TD, 1/rec (match the league today, but not read from it).
- Readers of `pts`: `features` 592–609 (`om_ppg`, `om_ppg_prev`, `om_shr`, `om_l2`, `om_ntd`), 619–631 (form fields,
  `om_hot`; not inputs), `level_fields` 671–683 (not inputs), `trend` 771–800 (`om_b_l3_ppr`, `om_b_form`, `om_b_eff`,
  `om_b_kal*`; RB inputs `om_b_kal`, `om_b_eff`; WR `om_t_form_hot(_x)` via `om_shr`), `nw_r_inj_shr` (= news flag ×
  `om_shr`). Inputs touched: RB 7, WR 7, TE 5 of `FEATURES`.
- `own_model.py:869` `history_for(U)` (live) and `own_model_eval.py:52–72` `history_from_cache` (offline; its `keep`
  list lacks the return/bonus columns), `fsg/champ.py:118–121, 238` (the store's champion history, same `keep` list).
- Constants fitted on PPR scale: `PRIOR_PPG`, `LEVEL_TOP`, `HIUE`, `OBS_VAR` (small level shifts; not refitted here).

**Blend feature store (`scripts/fsg/`)**
- `fsg/player.py:172` `_MISC` → `p_fantasy_points_ppr_{l1,l4,s,ps,c,h2,h4}`; `:264` `p_pts_per_opp_*`, `:266`
  `p_pts_per_snap_*`; `:655–687` (decision 8, docstring `:100`) `p_lvl_*`, `p_form_*` from `own_model.History`'s PPR
  `pts`.
- `fsg/team.py:292` `pts_<pos>` → `t_mix_pts_<pos>_sh_*`; `:622` `pa_<pos>` → `o_pa_pts_*` (allowed, docstring `:76`);
  `:645` position totals.
- `fsg/avail.py:434–438` `pre_pts` → `a_ret_gpts` (`:465`); `:497` → `a_hurt_d_pts` (`:501`).
- `fsg/champ.py` writes the Base `om_*` fields into the matrix (both members read them; 37 of them at WR/RB).
- `blend_model.py:112` `WR_LONG_VIEW` names `p_fantasy_points_ppr_ps/_c` (L2 at λ/100 since the gap-wr round).

**Already on league scoring (no change):** `matrix.py:253–258` (opponent allowance), `:388–395` (`recent`),
`model.py:711`, `qb_context.py:405–411`, `returns_fit.py:358`, `role_eval.py:126` (all `model.total_points`), keepers
carryover (`keepers.season_points`, `keepers_fit.season_table`: Sleeper stat lines × `actuals.score`), `later_weeks`
(reads the Base/Blend values). The grading target (`actual`, the Blend's `y`) is league points on Sleeper's lines.

Research-only readers of `fantasy_points_ppr` (no change needed): `own_model_study.py:63,213`, `qb_change_eval.py:87`,
`qb_quality_eval.py:412`.

## 2. League points per game: one function

`model.total_points(row, scoring, pos)` (`model.py:628`, with `rec_points`, `rush_points`, `return_points`,
`bonus_points`) already scores an nflverse weekly row on the league's `scoring_settings` and is what the matrix uses;
no new function. Research reads a dated copy of the settings (`scripts/dev/lpts/scoring_2026.json`, league
1313900125680054272, fetched 7 Dec 2026); live code reads `U.scoring`. Every season's history is scored on today's
settings, as the target is (the Blend's `y − PPR` rises 0.97–0.98 per return point in every season).

Non-zero offensive keys this season and where they come from:

| Key | Weight | In nflverse weekly? | In `total_points`? |
|---|---|---|---|
| rec, rec_yd, rec_td, rush_yd, rush_td, rec_2pt, rush_2pt, fum_lost | PPR | yes | yes |
| kr_yd, pr_yd | 1/15 | yes | yes |
| st_td | 6 | yes (`special_teams_tds`; also in nflverse PPR) | yes |
| rec_40p, rush_40p | 1 | yes (`receiving_40`, `rushing_40`) | yes |
| bonus_rec_yd_200, bonus_rush_yd_200, bonus_rush_rec_yd_200 | 3 / 5 / 5 | derived from yards | yes |
| rec_td_40p, rec_td_50p, rush_td_40p, rush_td_50p | 1 each | no (play-by-play) | no |
| st_ff, st_fum_rec | 1 | no | no |

League − PPR, 2021–26 regular season (all player-weeks): WR +9.0% of league points (returns 8.0, 40+ plays 1.1, 200-yd
0.12), RB +7.8% (6.9 / 0.6 / 0.3), TE +0.4% (0.1 / 0.4 / 0). The TD-length bonuses are the remaining gap (they need
play-by-play; `total_points` documents them as left out).

## 3. Tests

Rows, schedule and harnesses:
- **Base**: `scripts/dev/lpts/base_exp.py`, `own_model_exp.Runner` (each week fitted on earlier weeks; seasons pooled
  equally). Variants re-run `add_fields` on copies of the rows with a History whose `_game` carries league points.
  The rebuilt control (`LC_refields`, same code path, PPR) scores **exactly 0.00% (z 0.0)** at every position and on
  every targeted subset.
- **Blend**: `scripts/dev/lpts/refit.py` + `evaluate.py`, blendfix2's block refits (weeks 2, 6, 10, 14, the season's
  frozen λ / tree grid), L2 and M1 (three seeds) refitted, carried onto main's served number by the recipe's member
  weights and the lean. Controls (2026 blocks, seed 1) equal blendfix2's base refits: **max |diff| 0** for L2 and M1
  at RB, WR and TE; WR on main's current penalties (K3): see W2's note.
- Targeted rows: **returners** (20+ kick/punt return yards a game this season before the row) and **bonus-heavy**
  (0.25+ 40-yard plays a game this season or last).

### Base model

| Variant | Pos | Pooled (z) | W/T | 2026 (z) | Returners (n, z) | Bonus-heavy (n, z) | Path |
|---|---|---|---|---|---|---|---|
| A swap | RB | +1.01% (6.26) | 6/6 | +1.67% (3.12) | +3.68% (978, 3.49) | +0.56% (719, 1.73) | 2-SE |
| A swap | WR | +1.29% (8.96) | 6/6 | +2.09% (4.01) | +6.51% (1540, 9.62) | +0.28% (2649, 1.07) | 2-SE |
| A swap | TE | +0.00% (0.04) | 5/6 | −0.03% (−1.09) | – | −0.09% (156, −0.55) | fails sound |
| B `om_ret` beside | RB | +0.95% (5.88) | 6/6 | +1.67% (2.91) | +3.43% (978, 3.40) | +0.52% (1.63) | 2-SE |
| B `om_ret` beside | WR | +1.60% (8.73) | 6/6 | +2.22% (3.35) | +7.50% (1540, 7.25) | +0.39% (1.42) | 2-SE |
| B | TE | −0.02% (−0.74) | 5/6 | −0.00% (−0.87) | – | +0.04% | sound, no gain |
| A + B (diagnostic) | RB | +0.98% (5.73) | 6/6 | +1.68% (2.76) | +3.97% (3.69) | +0.43% (1.41) | 2-SE |
| A + B (diagnostic) | WR | **+1.68% (9.07)** | 6/6 | +2.31% (3.54) | **+7.98% (7.54)** | +0.42% (1.47) | 2-SE |
| A + B (diagnostic) | TE | −0.03% (−0.84) | 4/6 | −0.03% (−1.46) | – | −0.02% | fails sound |

MAE: RB 4.830 → 4.781 (A); WR 4.869 → 4.787 (A+B). A and B were registered first; A+B was registered after both were
scored, so at WR it is chosen on the same rows: A alone already passes, and A+B's extra +0.39% of MAE over A should
be read as a likely, not a proven, gain (the phase-2 full check confirms it). A plausible reason it helps: the swap
mixes return points into `om_shr`, whose prior and shrinkage blur a returner's level; a separate returns input lets
the fit weigh them on their own. `om_ret` = return points a game (kick/punt return yards and return TDs, league weights), this season and last
at `PREV_W`, one game of 0 as prior.

### Blend model

(B1) The `p_fantasy_points_ppr_*` swap and a returns column beside, alone:

| Variant | Pos | Pooled (z) | W/T | 2026 | Returners | Bonus-heavy | Sound |
|---|---|---|---|---|---|---|---|
| A swap, L2 only | RB | +0.00% (5.3) | 6/6 | +0.00% | +0.00% | +0.00% | pass |
| A swap, L2 + M1 | RB | +0.00% (0.1) | 4/6 | +0.02% | +0.09% (1.5) | +0.00% | pass |
| B beside, L2 + M1 | RB | +0.01% (1.3) | 5/6 | +0.08% (2.7) | +0.09% (2.6) | −0.01% | pass |
| A swap, L2 only | WR | +0.00% (3.5) | 5/6 | +0.01% | +0.02% (3.4) | +0.00% | pass |
| A swap, L2 + M1 | WR | −0.01% (−0.4) | 5/6 | −0.19% (−1.3) | +0.26% (1.6) | −0.12% (−2.1) | fail |
| B beside, L2 + M1 | WR | +0.02% (0.6) | 6/6 | −0.07% (−0.8) | +0.31% (2.7) | +0.03% | pass |
| A swap, L2 + M1 | TE | +0.00% (0.2) | 5/6 | +0.01% | – | −0.07% (−1.1) | fail |
| B beside, L2 + M1 | TE | −0.02% (−1.7) | 3/6 | +0.01% | – | −0.16% (−1.9) | fail |

RB's L2 carries little weight in the context stack, so its changes are tiny; WR's M1 (trees, weight 0.5) moves rows
by noise (202 rows > 0.5 points) without a gain.

(B2) The Base change carried into the Blend: the matrix's `om_*` columns rebuilt on league points (`dump_om.py`;
the rebuild of the PPR fields matches the store to 1e-6), the `p_` swap, and the champion's change through the lean.

| Form | Pos | Pooled (z) | W/T | 2021 .. 2026 % | 2026 (z) | Returners (z) | Bonus-heavy (z) | Top 24 / Top 12 | Sound |
|---|---|---|---|---|---|---|---|---|---|
| Champion lean only (Base A) | RB | +0.03% (1.9) | 6/6 | +0.02 −0.01 +0.01 +0.00 +0.10 +0.07 | +0.07% (1.1) | +0.11% (1.0) | −0.01% (−0.3) | Top 12 −0.03% (−1.3) | pass |
| `om_*` rebuilt + `p_` swap + lean, L2 + M1 | RB | **+0.05% (2.0)** | 6/6 | −0.01 −0.02 +0.02 −0.02 +0.20 +0.10 | +0.10% (1.1) | +0.24% (1.8) | −0.03% (−0.7) | Top 12 −0.04% (−1.7) | pass |
| Champion lean only (Base A+B) | WR | +0.05% (2.5) | 5/6 | +0.07 +0.02 +0.02 −0.03 +0.10 +0.10 | +0.10% (1.4) | +0.25% (2.3) | −0.01% (−0.3) | Top 12 −0.02% (−0.4) | pass |
| `om_*` rebuilt + `p_` swap + lean, L2 + M1 | WR | +0.09% (1.9) | 6/6 | +0.06 +0.20 −0.03 +0.05 +0.17 +0.08 | +0.08% (0.4) | +0.63% (2.9) | −0.03% (−0.5) | +0.07% (1.2) / +0.03% | pass |
| the same on main's L2 penalties (K3), L2 + M1 | WR | **+0.11% (2.2)** | 6/6 | +0.11 +0.20 −0.05 +0.06 +0.21 +0.12 | +0.12% (0.6) | +0.65% (2.8) | −0.02% (−0.3) | +0.09% (1.4) / +0.03% | pass* |
| K3, L2 only | WR | +0.07% (3.0) | 5/6 | +0.11 −0.00 +0.02 −0.03 +0.13 +0.18 | +0.18% (2.1) | +0.31% (2.4) | +0.00% | +0.02% (0.6) | pass* |
| K3 + `om_ret` in L2, L2 only | WR | +0.07% (3.2) | 5/6 | +0.11 +0.00 +0.02 −0.03 +0.15 +0.20 | +0.20% (2.2) | +0.34% (2.5) | +0.00% | +0.03% (0.6) | pass* |
| K3 + `om_ret` in L2 and M1, L2 + M1 | WR | +0.12% (2.5) | 6/6 | +0.18 +0.22 −0.06 −0.05 +0.26 +0.17 | +0.17% (0.8) | +0.67% (2.8) | +0.00% | +0.11% (1.5) / +0.04% | pass* |

Each passes the sound path on pooled, 2026 and the targeted rows; none reaches 0.5% (2-SE path), which is expected
for an input the Blend half-had already. The K3 rows (main's current WR design) are measured against main moved
onto K3 on the same refits; the K3 control (2026 blocks) equals wrwhy's `K3_talfree` refit exactly.
\* One flag: **returners who start** (top 24 by either number) are 75 rows over six seasons; their raw MAE improves
(6.22 → 6.07) but the season-pooled gain is −1.2% (z −1.6), driven by one thin season. CLAUDE.md's sound path names
"targeted rows" z ≥ −1; the returners as a whole are +0.65% (z 2.8). Event subsets: `om_back` returners (after an
absence, a different group) −0.35% (z −1.9) at WR L2 + M1, and a new team (n 30) moves ±1% with M1 noise; everything
else z ≥ −1. RB: returner starters n 13, +0.9%.

## 4. Returners (targeted rows)

- Base model: returners gain +3.7% (RB) and +8.0% (WR, A+B) of MAE, z 3.7 and 7.5; bonus-heavy players +0.4–0.6%
  (z 1.4–1.7, positive everywhere but TE).
- Blend served number, median actual − served by return yards a game this season:

| Return yd/g this season | RB main | RB after (L2 + M1 + lean) | WR main | WR after (K3, L2 + M1 + lean) |
|---|---|---|---|---|
| none | −0.06 (5494) | −0.06 | −0.05 (9404) | −0.06 |
| under 20 | +0.40 (1139) | +0.40 | +0.03 (1903) | +0.10 |
| 20–40 | +0.71 (649) | +0.71 | +0.51 (767) | +0.53 |
| 40+ | +1.46 (430) | +1.32 | +0.61 (979) | +0.40 |

The Base model itself (served at RB/WR only when a Blend switch is off, and as the champion) closes most of its own
returner bias (returners +3.7% / +8.0% of MAE).

- Example check only (not tuned on): Shaheed 2026, 8 graded rows, 11.4 a game (5.9 from returns) against 9.7 served.

## 5. What a build changes (phase 2)

Base model (serves QB/K/DEF; RB/WR when a Blend switch is off; the Blend's champion member and its `om_*` inputs):
1. `own_model._game(r, scoring=None)`: `pts = model.total_points(r, scoring, pos)` when the History has the league's
   scoring, else nflverse PPR (old rows, tests); `ntd` from the same `pts`; also `ret = model.return_points(r, scoring)`.
   Per position behind one switch, `own_model.LEAGUE_PTS = {"RB": True, "WR": True, "TE": False}` (TE: no measured
   gain, 2026 z −1.1). `History(…, scoring=…)` must receive the scoring at construction (today `k_scoring` is set after
   `__init__`, too late for `_game`).
2. `features`: new field `om_ret` (definition above) in `NEW_FIELDS`, `LABELS`, and `FEATURES["WR"]` only.
3. Callers that build a History pass the scoring: `own_model.history_for` (`U.scoring`), `own_model_eval.history_from_cache`
   (add the return/bonus/2-pt/turnover columns to `keep`; scoring from a dated stored copy for offline runs), `fsg/champ.py`
   (`HIST_KEEP`, line 118, and line 238). `sources.PLAYER_COLS` already fetches every column needed.
4. Bump `own_model.FIELDS_VERSION` (offline caches key on it); rebuild `.cache/own_model_rows.json.gz`; the walk-forward /
   player-effect packs made under the old model (`data/training/player_effect.json.gz`, off) go stale.
5. Full check (CLAUDE.md: inputs change): rows rebuilt from raw data, every view (`own_views`), live replay; then
   `own_model.switch_verdict` per position; QB/K/DEF must be untouched (their rows are not built from `_game`'s points).

Blend model (RB/WR/TE):
6. No change to `fsg/player.py`'s `p_fantasy_points_ppr_*` is needed for accuracy (B1). For the "never hard-code
   scoring" rule, phase 2 may add `p_league_pts_*` from the same function; measured here it is level, so it is
   optional, and swapping it in place changes WR's long-view column names (`blend_model.WR_LONG_VIEW`, the
   walk-forward tag and export checks) for no gain. Recommended: leave the `p_` columns as they are.
7. The champion (`fsg/champ.py`) writes the new `om_*` values into the matrix, so the Blend changes through its
   inputs and the champion: rebuild the feature store's champ group, the matrices (`.cache/blend/mat`, all
   positions), the walk-forward files (`train_blend` `extend` from week 2 of 2021 on the `blend-train` stores,
   `wf/<POS>.json.gz`), the exports (`data/models/blend_<pos>/` via `blend-train`), and the labels if their
   signature includes the champion columns. The walk-forward tag should record the History's scoring (or a
   `FIELDS_VERSION`) so old and new files can't mix. Per CLAUDE.md, training files go to `blend-train` only after the
   code is on main.
8. `om_ret` is a Base input at WR; in the Blend it would be a new matrix column (champ group). Measured as an L2 + M1
   input: +0.12% (z 2.5) against +0.11% without it, and returner starters −1.8% (z −2.6). Not worth a new
   matrix column: keep `om_ret` a Base input only (the Blend gets it through the champion).
9. Not changed by this work: `fsg/team.py` (`t_mix_pts_*`, `o_pa_pts_*`), `fsg/avail.py` (`a_ret_gpts`,
   `a_hurt_d_pts`), `p_lvl_*`/`p_form_*`, `p_pts_per_opp/snap`: all are PPR-based Blend columns; B1 says the linear
   members don't need them re-scored. They can follow the same function later for the rule's sake, each a
   store-schema change; none was measured here.

Tests a build adds (offline, standard library, numpy hidden):
- `total_points` on a synthetic returner row: league − PPR = return yards/15 + 40+ plays + 200-yard bonuses, read
  from a scoring dict (change a weight → the points change; no constant in `_game`).
- `_game` with `LEAGUE_PTS[pos]` off reproduces `fantasy_points_ppr` exactly (the control); on, it equals
  `total_points`; TE stays PPR while its switch is off.
- `om_ret` point-in-time: a return game in week w never reaches the row of week w.
- History without scoring (old callers) falls back to PPR and the board warns once (`inp.warnings`).
- Deliberately hard-coding PPR in `_game` with the switch on must fail a test.

## 6. Tried here and not recommended
- Blend `p_fantasy_points_ppr_*` swap in place (A) and a returns-points column beside it (B): level (B1).
- TE in the Base model (A, B, A+B): level, 2026 z −0.9 to −1.5.

## 7. For the research queue (BACKLOG §3)
- The Blend still under-projects 40+ return-yard rows (RB median miss +1.3, WR +0.5 after the change): the median
  member shrinks rare inputs; a returner-share input at a light L2 penalty (as WR's long view) is the next test.
- TD-length bonuses (rec/rush TD 40+/50+, 1 point each) need play-by-play; the size is unmeasured.

## Files
`scripts/dev/lpts/`: `scoring_2026.json` (dated settings), `lpts_common.py` (league points and the window columns),
`base_exp.py` (Base test), `refit.py` / `evaluate.py` (Blend refits and scoring), `lean_channel.py` (Base change
through the champion lean), `dump_om.py` (rebuilt `om_*` fields). Result tables as printed: `reports/research_league_points/` (`base_exp.json`, `eval_*.md`, `lean_*.md`). Caches: `.cache/lpts/`.
