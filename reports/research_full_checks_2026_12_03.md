# Full checks, 3 Dec 2026: four small-win candidates and eleven weak groups

Script `scripts/research_full_checks.py` (offline, numpy; about 2 minutes), results `reports/research_full_checks_2026_12_03.json`. Research only: nothing was wired, removed or promoted, and `scripts/own_model.py` is unchanged.

## Verdict

1. **No new candidate passes.** TE YAC over expected is +0.25% (z 1.8): watch list, not an adoption. TE return flag + games since is +0.10% (z 1.29). RB third-down share is +0.01% (z 0.28).
2. **The TE interp median shift is re-confirmed:** +0.23% over the step offsets (z 2.03, 5 of 6 seasons, 2026 +0.42%). Booked at +0.03% a season on the small-win share.
3. **Three of the eleven weak groups are removal candidates:** QB matchup (harmful: keep z −1.31, worse every season), WR rest-of-season ranks and RB preseason ranks (2-SE adoptions whose keep z is now −0.2). The other eight stay.
4. Removing all three is worth about +0.15 points of position-% in total, before the usual discount. None of the removals reaches z 2 as a change.

## Part A: the candidates

Each is the one variant named in `reports/research_small_wins.md`, added to today's champion at its position. Verdict: `protocol.verdict` with no sound-path reason, so only the 2-SE and small-win paths can adopt. Expected realised gain is the measured gain × `protocol.REALISED` (0.15 for a small win or a fail).

| Candidate | Pos | Quick check | Full check pooled | z | Wins or ties | 2026 (z) | Verdict | Expected realised |
|---|---|---|---|---|---|---|---|---|
| te_yacoe (ngs_yacoe) | TE | +0.32% (2.18) | +0.25% | 1.8 | 6 of 6 | +0.64% (1.48) | fails: pooled gain not above 2 SE (z 1.8) (watch list) | +0.04% |
| te_return (rr_on, rr_since) | TE | +0.17% (2.04) | +0.10% | 1.29 | 5 of 6 | +0.15% (0.54) | fails: pooled gain not above 2 SE (z 1.29) | +0.01% |
| rb_3d (rb_3d) | RB | +0.06% (2.36) | +0.01% | 0.28 | 5 of 6 | +0.05% (1.06) | fails: pooled gain not above 2 SE (z 0.28) | +0.00% |
| te_interp (CALIB_MODE interp (champion) vs step) | TE | +0.23% (2.10) | +0.23% | 2.03 | 5 of 6 | +0.42% (0.82) | passes: small win | +0.03% |

| Candidate | 2021 / 22 / 23 / 24 / 25 / 26, % (z) | Event subsets, % (z, n) | Late residual gain, big seasons | Rows changed |
|---|---|---|---|---|
| te_yacoe | -0.10 (-0.27) / +0.04 (0.15) / +0.51 (1.9) / +0.63 (1.82) / -0.26 (-0.91) / +0.64 (1.48) | qb change -0.10 (-0.19, n 380); teammate out +0.30 (1.31, n 1488); returner +0.25 (0.71, n 729); new team +0.54 (0.86, n 237) | over +0.06 (z 0.88), under -0.05 (z -1.12) | 4933 of 5051 |
| te_return | +0.55 (2.77) / +0.20 (0.98) / -0.40 (-2.26) / +0.04 (0.4) / +0.03 (0.29) / +0.15 (0.54) | qb change -0.02 (-0.07, n 380); teammate out +0.21 (1.67, n 1488); returner +0.01 (0.05, n 729); new team +0.13 (0.36, n 237) | over +0.00 (z 0.16), under -0.03 (z -1.11) | 4934 of 5051 |
| rb_3d | +0.04 (0.65) / +0.03 (0.79) / -0.05 (-1.22) / -0.03 (-0.88) / -0.03 (-0.68) / +0.05 (1.06) | qb change +0.09 (1.46, n 697); teammate out +0.00 (0.1, n 1930); returner -0.02 (-0.17, n 696); new team +0.01 (0.11, n 360) | over -0.00 (z -0.03), under +0.01 (z 0.96) | 6688 of 6812 |
| te_interp | +0.16 (0.92) / +0.22 (1.07) / +0.45 (2.72) / +0.38 (2.55) / -0.25 (-1.17) / +0.42 (0.82) | qb change +0.22 (0.53, n 380); teammate out +0.25 (1.69, n 1488); returner +0.36 (1.52, n 729); new team +0.51 (1.06, n 237) | over +0.01 (z 0.43), under +0.06 (z 1.55) | 4431 of 5051 |

Gains are % of the position's error; + means the candidate (for te_interp, the adopted shift) is better.

- **te_yacoe:** `ngs.NGS.features(...)["ngs_yacoe"]`, his YAC over expected a catch over his last 16 listed games before the week, weighted by targets and shrunk to the league mean. It wins or ties every season and is up on 2026, but the pooled z is 1.8. It meets `protocol`'s watch-list conditions (z 1.5 to 2 with the seasons conditions).
- **te_return:** `research_return_ramp.columns` `rr_on` (return games 2 to 5) and `rr_since` (games played since he came back). 2021 carries it (z 2.8) and 2023 reverses it (z −2.3).
- **rb_3d:** third- and fourth-down touches over all touches in his last 6 games (play by play, the per-season aggregates rebuilt from the raw files). The quick +0.06% (z 2.36) was measured before the backfield inputs went in; on top of them it is level, as `research_rb`'s "r2: + third down" (z 0.19) already showed.
- **te_interp:** the champion (`CALIB_MODE = "interp"`) against the same model with the step offsets at TE. Same result as `reports/research_offsets.md` (+0.23%, z 2.10 there).
- **Stacking:** no candidate passed, so nothing was stacked and no "on top" run was needed.

## Part B: the champion without each weak group

"Keep" gain: the champion against the champion without the group, so + means the group helps. "Was" is the keep z in `reports/challenger_evidence.json` (2 Dec; the removal challenger's z with the sign flipped), where the eleven z values in the brief come from.

| Group | Inputs | Adopted on | Was (keep z) | Keep: pooled | z | Wins or ties | 2026 (z) |
|---|---|---|---|---|---|---|---|
| QB matchup | 1: `opp_allowed` | original design (matrix QB inputs; never tested alone) | -1.31 | -0.12% | -1.31 | 4 of 6 | -0.04% (-0.18) |
| WR matchup | 1: `opp_allowed` | original design (_SKILL_BASE) | -0.6 | -0.01% | -0.53 | 4 of 6 | +0.02% (0.64) |
| DEF new_qb_opponent | 1: `def_nq_late` | sound | -0.2 | -0.02% | -0.2 | 5 of 6 | -0.19% (-0.47) |
| WR expert_ros | 4: `ecr_ros_l, ecr_ros_l2, ecr_ros_inv…` | 2-SE (the set of three, chosen rolling origin) | -0.16 | -0.01% | -0.22 | 6 of 6 | -0.02% (-0.19) |
| TE breakouts | 1: `om_b_snap_step` | sound | -0.01 | -0.00% | -0.01 | 6 of 6 | -0.22% (-0.62) |
| RB expert_preseason | 3: `ecr_pre_l, ecr_pre_na, ecr_pre_fade` | 2-SE (the set of three, chosen rolling origin) | 0.02 | -0.02% | -0.2 | 5 of 6 | -0.14% (-0.68) |
| RB qb_volume | 2: `om_qvol, om_qcr` | sound | 0.1 | +0.00% | 0.06 | 6 of 6 | +0.07% (0.45) |
| RB breakouts | 6: `om_b_snap_step, om_b_step, om_b_kal…` | sound | 0.37 | +0.07% | 0.71 | 6 of 6 | -0.19% (-0.83) |
| TE matchup | 1: `opp_allowed` | original design (_SKILL_BASE) | 0.37 | +0.05% | 0.39 | 3 of 6 | +0.14% (0.41) |
| WR breakouts | 9: `om_b_snap_step, om_b_kalo, om_b_kalo_ad…` | sound | 0.88 | +0.08% | 0.87 | 6 of 6 | +0.43% (1.61) |
| RB matchup | 1: `opp_allowed` | original design (_SKILL_BASE) | 0.94 | +0.10% | 1.08 | 5 of 6 | -0.21% (-1.11) |

| Group | 2021 / 22 / 23 / 24 / 25 / 26, % (z) | Event subsets, % (z, n) | Late residual gain, big seasons |
|---|---|---|---|
| QB matchup | -0.04 (-0.13) / -0.15 (-0.52) / -0.07 (-0.39) / -0.24 (-1.73) / -0.20 (-1.56) / -0.04 (-0.18) | returner -0.18 (-1.43, n 316) | over +0.03 (z 0.73), under -0.06 (z -1.32) |
| WR matchup | -0.02 (-0.82) / -0.06 (-2.5) / +0.03 (0.3) / +0.01 (0.12) / -0.07 (-2.18) / +0.02 (0.64) | qb change +0.04 (0.53, n 1020); teammate out -0.02 (-0.27, n 3222); returner +0.07 (0.92, n 1188); new team +0.18 (2.17, n 636) | over +0.00 (z 0.24), under +0.00 (z 0.83) |
| DEF new_qb_opponent | +0.25 (1.12) / -0.22 (-1.12) / -0.01 (-0.08) / +0.01 (0.24) / +0.01 (0.06) / -0.19 (-0.47) | none flagged at this position | over -0.00 (z -0.24), under +0.01 (z 1.78) |
| WR expert_ros | +0.01 (0.05) / -0.14 (-0.94) / -0.02 (-0.08) / +0.07 (0.42) / +0.01 (0.11) / -0.02 (-0.19) | qb change -0.31 (-1.37, n 1020); teammate out +0.07 (0.51, n 3222); returner +0.22 (0.81, n 1188); new team +0.16 (0.62, n 636) | over +0.01 (z 0.19), under -0.01 (z -0.22) |
| TE breakouts | -0.10 (-0.27) / +0.34 (1.24) / +0.20 (0.88) / -0.14 (-0.68) / -0.04 (-0.18) / -0.22 (-0.62) | qb change -0.01 (-0.01, n 380); teammate out +0.07 (0.34, n 1488); returner +0.18 (0.46, n 729); new team -0.09 (-0.18, n 237) | over +0.02 (z 0.66), under +0.01 (z 0.36) |
| RB expert_preseason | -0.23 (-0.97) / +0.32 (1.42) / -0.16 (-0.52) / -0.24 (-1.22) / +0.33 (2.05) / -0.14 (-0.68) | qb change +0.21 (0.7, n 697); teammate out +0.08 (0.48, n 1930); returner -0.25 (-0.7, n 696); new team -0.16 (-0.36, n 360) | over -0.00 (z -0.02), under -0.16 (z -2.68) |
| RB qb_volume | -0.11 (-0.81) / +0.01 (0.09) / +0.09 (1.26) / +0.04 (0.35) / -0.07 (-0.68) / +0.07 (0.45) | qb change -0.11 (-0.43, n 697); teammate out -0.12 (-1.25, n 1930); returner -0.05 (-0.25, n 696); new team -0.29 (-0.84, n 360) | over -0.02 (z -1.35), under +0.01 (z 0.95) |
| RB breakouts | -0.24 (-0.82) / +0.40 (1.6) / +0.18 (0.67) / +0.36 (1.45) / -0.01 (-0.04) / -0.19 (-0.83) | qb change -0.15 (-0.44, n 697); teammate out +0.00 (0.02, n 1930); returner +0.00 (-0.0, n 696); new team -0.25 (-0.43, n 360) | over +0.02 (z 0.45), under +0.00 (z 0.01) |
| TE matchup | +0.08 (0.2) / +0.80 (1.89) / -0.24 (-1.25) / -0.21 (-1.25) / -0.26 (-1.72) / +0.14 (0.41) | qb change -0.04 (-0.08, n 380); teammate out +0.03 (0.15, n 1488); returner +0.08 (0.2, n 729); new team +0.08 (0.11, n 237) | over -0.01 (z -0.6), under +0.10 (z 3.03) |
| WR breakouts | +0.24 (0.91) / -0.20 (-0.74) / +0.05 (0.23) / -0.19 (-0.91) / +0.17 (1.08) / +0.43 (1.61) | qb change +0.03 (0.1, n 1020); teammate out -0.07 (-0.42, n 3222); returner +0.46 (1.35, n 1188); new team -0.27 (-0.61, n 636) | over -0.00 (z -0.08), under +0.06 (z 2.16) |
| RB matchup | +0.28 (0.88) / +0.07 (0.43) / -0.05 (-0.17) / +0.25 (1.25) / +0.24 (1.24) / -0.21 (-1.11) | qb change +0.08 (0.24, n 697); teammate out +0.07 (0.43, n 1930); returner -0.21 (-0.5, n 696); new team +0.25 (0.51, n 360) | over -0.01 (z -0.5), under +0.04 (z 1.57) |
{"QB": 2918, "RB": 6812, "WR": 11099, "TE": 5051, "K": 2565, "DEF": 2685} {"QB": 7.9128, "RB": 4.7379, "WR": 4.797, "TE": 3.7455, "K": 3.7072, "DEF": 4.9051}
{"order": [], "stack": {}, "held": {}}


Rule applied: a group adopted on the sound path stays unless keeping it is harmful (keep z under −1). A group adopted on the 2-SE path whose keep z is under 1 is a removal candidate (`protocol.still_holds`, `HOLD_Z`).

| Group | Recommendation |
|---|---|
| QB matchup | **Removal candidate.** Harmful by the rule (keep z under −1): worse in all six seasons. Removing it gains +0.12% (z 1.31), which is not an adoption by itself (z under 2). |
| WR matchup | Keep. Not harmful; the effect is nil (−0.01%). It never earned its place on a test. |
| DEF new_qb_opponent | Keep (sound path, not harmful). It fires on few rows; level over six seasons. |
| WR expert_ros | **Removal candidate** (2-SE path, keep z under 1). The cost of keeping is nil (−0.01%). |
| TE breakouts | Keep (sound path, not harmful). Exactly level. |
| RB expert_preseason | **Removal candidate** (2-SE path, keep z under 1). The cost of keeping is nil (−0.02%); under-performers' late residual is worse with it (z −2.7). |
| RB qb_volume | Keep (sound path, not harmful). Level. |
| RB breakouts | Keep (sound path, not harmful). |
| TE matchup | Keep. Not harmful, but wins or ties only 3 of 6 seasons; one season (2022) carries it. |
| WR breakouts | Keep (sound path, not harmful). |
| RB matchup | Keep. Its keep z is now 1.08, so it holds. |

- **Matchup (`opp_allowed`) came in with the original design.** It is in the first input lists (`_SKILL_BASE`, the matrix's QB inputs) and was never adopted on either path. I applied the sound-path rule to it (stays unless harmful). Under the 2-SE rule QB, WR and TE matchup would all be removal candidates; RB holds.
- **QB matchup agrees with the 30 Nov finding** (`reports/research_2026_11_30.md`): on top of the lines, opponent inputs gain 0.00% at QB.
- **The expert-rank sets were adopted as a set per position,** chosen rolling origin (`reports/research_2026_11_29.md`). The weekly rank carries them. On today's champion the WR rest-of-season ranks and the RB preseason ranks add nothing on top of the other two.
- Removing a group is a model change. Each removal would need its own full check with the rows the group no longer feeds, and the QB one is the only one with a measurable gain.

## Method

- **Rows:** `calibrate.load_rows()` (packed seasons 2020–25 and the cached 2026 matrix rows, Weeks 2–13), then `own_model.add_fields` re-run on every week from the raw nflverse files in the cache (stats, schedule, snaps, injury reports, rosters, expert-rank history, kicks). Written to a private file; the shared row cache is not read by the walk. The matrix rows themselves (the volume model's fields) were not rebuilt.
- **Champion:** `own_model.FEATURES` as committed, `CALIB_MODE` interp, `FIELDS_VERSION` 12, rows without a dated scrape on the model without the `NEEDS` inputs (`own_model_eval.walk`).
- **Comparison:** rolling origin 2021–26, each week fitted only on earlier weeks; identical graded rows; paired SEs clustered by team-game (`calibrate.compare`); seasons pooled with equal weights (`protocol.pooled`). Graded rows: QB 2,918, RB 6,812, WR 11,099, TE 5,051, K 2,565, DEF 2,685. 2026 is Weeks 2–13.
- **Control:** the champion against itself is exactly 0 at every position, and a second walk of the champion is identical to the first, value for value.
- **Views:** the four event subsets and the player-season view (`scripts/own_views.py`) for every run, at the position tested. QB and DEF rows carry no QB-change, teammate-out or new-team flags, so those cells are empty.
- **Runs:** 4 in Part A and 11 in Part B. Every run is in the tables; there were no other variants.
- **NGS data** was downloaded today from nflverse's `nextgen_stats` release and packed with `ngs.py pack`. The cache had no copy.

## Surprises and doubts

- **The rebuilt rows equal the cached quick-check rows exactly** (0 of the om_/ecr_/nw_ fields differ on 54,369 rows). So the full and quick checks differ here only by the champion (today's, with interp, the backfield and the kicker inputs), not by the rows. The three candidates fell from their quick numbers because the champion moved, and because a z just over 2 regresses.
- **RB differs slightly from the challenger evidence:** champion MAE 4.7379 on 6,812 rows here against 4.7354 on 6,816 in `challenger_evidence.json`. The other five positions match to four decimals. The evidence comes from `challengers.py`'s own engine and weekly records; I did not trace the four rows. The eleven keep z values moved by at most 0.34 (RB breakouts 0.37 → 0.71).
- **NGS is not dated.** The file is nflverse's current version; if NGS revises old weeks, the history we fit on is not what was known then. te_yacoe would need that settled before any adoption, and a live fetch.
- **te_yacoe has now been looked at three times** (29 Nov alone, on the adopted model, today). Its z fell each time: 2.25, 2.18, 1.8.
- **Multiple looks in Part B:** eleven groups were chosen because their z was low. Two or three under −0.2 among eleven is what noise gives, so only QB matchup (negative in six seasons of six, and backed by a separate finding) is more than a tidy-up.
- **Not done:** a live replay (nothing changed in the model), and the joint removal of the three candidates fitted together.
