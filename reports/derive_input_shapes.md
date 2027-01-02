# Derive input shapes: the list, the registration, the harness (task 1)

Research only. Nothing live changed: no switch, no export, no `blend-train` push. Every time is SAST.
Owner, 23 Dec 2026: "Our thumb sucking value can't be what we use. It must be derived from data."
Registry: `reports/registry/derive_input_shapes_20270102.jsonl`. Protocol: `reports/derivation_protocol.md`.
No score of any non-control value has been read in this task. One timing run was made; its number was not opened.

## Summary

- **The list:** 82 rows (a constant or one tight group) that build an input column.
  - DERIVED 20, MOOT 7, UNDERIVED 55.
  - Of the 55 UNDERIVED: 24 sit under a registered idea, 31 are "not registered: out of budget".
- **Registration:** 12 ideas were registered by the plan. 11 are confirmed with a served reader. 1 is MOOT
  (`HOT_WINDOW`: its field has no reader). 6 ideas were added before any score (commit `3c21fa67`).
- **Harness:** `scripts/dev/inshapes/run.py`. The unpatched scratch copy reproduces the in-tree control exactly
  (difference 0.000000 at every position, all 104 fields) and the control against itself scores exactly 0.
- **Mutation check:** 14 of 14 ideas pass. A grid value moves at least one field; today's value moves none.
- **Timing:** one variant takes 88 seconds alone. Task 2's about 110 walks need about 3 hours on 3 processes (section 4).
- **Blend primaries:** a full grid on the served Blend number is not feasible in scratch time. Disk is not the
  limit. Task 2 should run the registered proxies and record the Blend primaries NOT RUN (section 5).
- **Three things the plan had wrong** (section 6): the rain cut is served, not switched off; `om_hot` has no
  reader; the Blend reads two level columns that the status table calls moot.

## 1. The list

How to read it.
- **Where** is the file and line, checked by `scripts/dev/inshapes/inventory.py` (a moved line fails the script).
- **Base reader** is computed: the `own_model.FEATURES` lists that hold the field.
- **Blend reader** is computed from `data/models/blend_<pos>/` (read only): the served members with a non-zero
  weight (linear: L2, L3, H5) or a split (trees: M1) on the column, with the count of columns in brackets.
  `champ` is the Base model as a Blend member. At WR it is marked `_unserved`: WR's recipe holds L2, M1 and the rank
  member only, so the WR Base model reaches the served number through its fields (L2 and M1 columns) and as the
  fallback.
- **Status:** DERIVED (a report measured it; "stands" counts), MOOT (no served reader, or its switch is off),
  UNDERIVED.
- The same table as data: `scripts/dev/inshapes/inventory.json`.

| # | Where | Constant, today's value | Source | Base reader | Blend reader (served members) | Status | Citation or note | Idea |
|---|---|---|---|---|---|---|---|---|
| 1 | `own_model.py:263` | DEFAULTS om_yrs 3.0 (fill when the draft year is unknown) | no source found | RB (om_yrs); WR (om_yrs); TE (om_yrs) | RB: A4 (1), H5 (1), L2 (1), M1 (1), champ (1); WR: L2 (1), M1 (1), _unserved:champ (1); TE: L2 (1), M1 (1), champ (1) | UNDERIVED | not registered: out of budget (binds only on rows without a draft year) | – |
| 2 | `own_model.py:263` | DEFAULTS snap4 0.6 | matrix.SNAP_DEFAULT | RB (snap4); WR (snap4); TE (snap4) | RB: H5 (1), L2 (1), M1 (1), champ (1); WR: L2 (1), M1 (1), _unserved:champ (1); TE: L2 (1), M1 (1), champ (1) | DERIVED | reports/research_calib_season.md Part A (constants_status row 14: SNAP_DEFAULT measured, stands) | – |
| 3 | `own_model.py:264` | DEFAULTS om_k_ppa 2.97 | code comment: league mean points a try, 2021-26 | K (om_k_ppa) | none | DERIVED | a data mean by definition (comment); K priors in reports/research_kdef_priors.md (constants_status row 15) | – |
| 4 | `own_model.py:134` | W15_MPH 15.0 | reports/research_strong_wind.md | none | none | MOOT | switch own_model.WIND15_POS = () (off): om_w15 is in no FEATURES list | – |
| 5 | `own_model.py:333` | SHRINK_K 3.0 | code comment | RB (om_shr); WR (om_shr); TE (om_shr) | RB: H5 (1), L2 (1), M1 (1); WR: L2 (1), M1 (1); TE: L2 (1), M1 (1) | DERIVED | reports/redo_r4_base_priors.md (constants_status row 11) | – |
| 6 | `own_model.py:334` | PREV_W 0.5 (R4: RB 0.3125) | code comment | RB (om_shr); WR (om_shr, om_ret); TE (om_shr) | RB: H5 (13), L2 (13), M1 (7); WR: L2 (13), M1 (9); TE: L2 (13), M1 (5) | DERIVED | reports/redo_r4_base_priors.md (constants_status row 11) | – |
| 7 | `own_model.py:335` | PRIOR_PPG QB 10 / RB 5 / WR 5 / TE 4 | no source found | RB (om_shr, om_ntd); WR (om_shr, om_ntd); TE (om_shr, om_ntd) | RB: H5 (2), L2 (2), M1 (2); WR: L2 (2), M1 (2); TE: L2 (2), M1 (2) | DERIVED | reports/redo_r4_base_priors.md (constants_status row 11) | – |
| 8 | `own_model.py:336` | FORM_HL half-lives (1, 2, 3, 4) | code comment | none | RB: H5 (12), L2 (12), M1 (6); WR: L2 (12), M1 (8); TE: L2 (12), M1 (4) | UNDERIVED | R4's proxy read scale 3 at its grid edge (constants_status row 11): not derived | FORM_HL |
| 9 | `own_model.py:337` | PPC_PRIOR / PPT_PRIOR (points a carry / a target) | no source found | RB (om_xpts_cq); WR (om_xpts_cq); TE (om_xpts_q) | RB: L2 (2), L3 (1), M1 (2), champ (2); WR: L2 (2), M1 (2), _unserved:champ (2); TE: L2 (2), M1 (2), champ (2) | DERIVED | reports/redo_r4_base_priors.md (constants_status row 11) (as a scale: RB 0.75) | – |
| 10 | `own_model.py:373` | QB_MIN_ATT 10, QB_START_SHARE 0.8, QB_K 8, QB_K_CR 120, QB_K_POS, QB_DECAY 0.75, QB_MAX_STARTS 50, QB_PRIOR_STARTS 8 | code comments; own_model_exp2.json | RB (om_qvol, om_qcr, om_xpts_cq); WR (om_xpts_cq); TE (om_xpts_q) | RB: L2 (6), L3 (1), M1 (6), champ (6); WR: L2 (4), M1 (3), _unserved:champ (4); TE: L2 (4), M1 (3), champ (4) | DERIVED | reports/derive_qb_priors.md (constants_status row 12): QB_K 6 derived (off), the rest stand | – |
| 11 | `own_model.py:381` | QB_CAP vol (0.75, 1.30), cr (0.75, 1.25): clips on the QB volume and catch-rate indices | no source found | RB (om_qvol, om_qcr) | RB: L2 (2), M1 (2), champ (2); WR: L2 (1); TE: L2 (1) | UNDERIVED | not registered: out of budget (derive_qb_priors.md does not grid the caps) | – |
| 12 | `own_model.py:401` | USAGE_HL RB 6, TE 6 (WR none) | code comment (adopted 27 Nov 2026, sound path) | RB (om_csh_c, om_tsh_c, om_xtgt_cq, om_xcar_cq); WR (om_csh_c, om_tsh_c, om_xtgt_cq, om_xcar_cq) | RB: L2 (6), L3 (1), M1 (6), champ (6); WR: L2 (4), M1 (4), _unserved:champ (6); TE: L2 (4), M1 (3), champ (6) | DERIVED | reports/research_key_role.md group C: RB 1000 derived (off, not wired), TE 6 stands | – |
| 13 | `own_model.py:866` | last-2 window of om_l2 (and om_dev2 / om_odev2 at :904) | no source found | RB (om_l2); WR (om_l2); TE (om_l2) | RB: H5 (1), L2 (1), L3 (1), M1 (1), champ (1); WR: L2 (1), M1 (1), _unserved:champ (1); TE: L2 (1), champ (1) | UNDERIVED | om_dev2 and om_odev2 have no reader (Blend reads fsg/player.py's own p_form_dev2) | L2_WINDOW |
| 14 | `own_model.py:867` | last-6 window of om_ntd | no source found | RB (om_ntd); WR (om_ntd); TE (om_ntd) | RB: H5 (1), L2 (1), L3 (1), M1 (1), champ (1); WR: L2 (1), M1 (1), _unserved:champ (1); TE: L2 (1), M1 (1), champ (1) | UNDERIVED |  | NTD_WINDOW |
| 15 | `own_model.py:867` | last-8 window of om_td | no source found | RB (om_td); WR (om_td); TE (om_td) | RB: H5 (1), L2 (1), M1 (1), champ (1); WR: L2 (1), M1 (1), _unserved:champ (1); TE: L2 (1), champ (1) | UNDERIVED |  | TD_WINDOW |
| 16 | `own_model.py:880` | om_ntd prior: 2 games at 0.6 x PRIOR_PPG | no source found | RB (om_ntd); WR (om_ntd); TE (om_ntd) | RB: H5 (1), L2 (1), L3 (1), M1 (1), champ (1); WR: L2 (1), M1 (1), _unserved:champ (1); TE: L2 (1), M1 (1), champ (1) | UNDERIVED | not registered: out of budget (the registration holds it while NTD_WINDOW moves) | – |
| 17 | `own_model.py:881` | om_td prior: 2 games at 0.25 touchdowns | no source found | RB (om_td); WR (om_td); TE (om_td) | RB: H5 (1), L2 (1), M1 (1), champ (1); WR: L2 (1), M1 (1), _unserved:champ (1); TE: L2 (1), champ (1) | UNDERIVED | not registered: out of budget (held while TD_WINDOW moves) | – |
| 18 | `own_model.py:882` | om_miss cap 8 games missed in a row | no source found | RB (om_miss); WR (om_miss); TE (om_miss) | RB: H5 (1), L2 (1), champ (1); WR: L2 (1), M1 (1), _unserved:champ (1); TE: L2 (1), M1 (1), champ (1) | UNDERIVED | added by task 1 | HIST_CAPS |
| 19 | `own_model.py:885` | om_yrs cap 12 seasons | no source found | RB (om_yrs); WR (om_yrs); TE (om_yrs) | RB: A4 (1), H5 (1), L2 (1), M1 (1), champ (1); WR: L2 (2), M1 (1), _unserved:champ (1); TE: L2 (1), M1 (1), champ (1) | UNDERIVED | added by task 1 | HIST_CAPS |
| 20 | `own_model.py:891` | om_ret prior: one game of 0 return points | code comment | WR (om_ret) | WR: R3m (1), _unserved:champ (1) | UNDERIVED | not registered: out of budget (WR only; return points are a small share) | – |
| 21 | `own_model.py:895` | last-16 base of the form fields (om_ew*), and :914, :925, :933, :958, :1541, :1560 | no source found | RB (om_csh_c, om_tsh_c, om_xpts_cq, om_qcr); WR (om_csh_c, om_tsh_c, om_xpts_cq); TE (om_xpts_q) | RB: H5 (11), L2 (18), L3 (1), M1 (15), champ (7); WR: L2 (15), M1 (14), _unserved:champ (6); TE: L2 (15), M1 (10), champ (6) | UNDERIVED | one linked group; the Blend's p_form_* read fsg/player.py's own r16 (:667), not this line | LONG_WINDOW |
| 22 | `own_model.py:907` | last-3 window of om_hot | no source found | none | none | MOOT | as registered (own_model.py:907, Base MAE): om_hot is in no FEATURES list and no Blend column; the served reader is fsg/player.py:677's own literal (p_form_hot), registered as FSG_FORM_WINDOWS | HOT_WINDOW |
| 23 | `own_model.py:911` | last-6 window of per-game usage (no half-life: WR; fallbacks) and :925, :928 | no source found | RB (om_csh_c, om_tsh_c, om_xtgt_cq, om_xcar_cq, om_xpts_cq, om_lead); WR (om_csh_c, om_tsh_c, om_xtgt_cq, om_xcar_cq, om_xpts_cq, om_lead); TE (om_lead) | RB: H5 (1), L2 (7), L3 (1), M1 (6), champ (7); WR: L2 (5), M1 (4), _unserved:champ (7); TE: L2 (5), M1 (4), champ (7) | UNDERIVED |  | USAGE_WINDOW |
| 24 | `own_model.py:936` | weight of the per-carry / per-target prior: 20 carries, 15 targets (:937) | no source found | RB (om_xpts_cq); WR (om_xpts_cq); TE (om_xpts_q) | RB: L2 (2), L3 (1), M1 (2), champ (2); WR: L2 (2), M1 (2), _unserved:champ (2); TE: L2 (2), M1 (2), champ (2) | UNDERIVED | not registered: out of budget (R4 derived the prior's level as a scale, not its weight) | – |
| 25 | `own_model.py:943` | LEVEL_K 1.0 | code comment | none | RB: H5 (2), L2 (2), M1 (1); WR: L2 (2), M1 (2); TE: L2 (2), M1 (2) | DERIVED | reports/redo_r4_base_priors.md (constants_status row 11): proxy, inert (measured, stands); the Blend's answer needs a store rebuild | – |
| 26 | `own_model.py:944` | LEVEL_PPO_PRIOR RB 0.8 / WR 1.7 / TE 1.5, 10 opportunities (:966) | no source found | none | RB: H5 (1), L2 (1); WR: L2 (1), M1 (1); TE: L2 (1) | UNDERIVED | not registered: out of budget. constants_status 1b calls it MOOT (no served reader); the exports show p_lvl_ppo read by the Blend | – |
| 27 | `own_model.py:945` | HIUE usage P70 and efficiency P50 cuts, 4+ games | code comment (quantiles of the data) | none | RB: H5 (1), L2 (1); WR: L2 (1); TE: L2 (1) | UNDERIVED | not registered: out of budget (the quantile levels P70/P50 are chosen) | – |
| 28 | `own_model.py:946` | LEVEL_TOP RB 11.9 / WR 11.2 / TE 8.3 (P80 of om_shr) | code comment | none | RB: H5 (1), L2 (1), M1 (1); WR: L2 (1), M1 (1); TE: L2 (1) | UNDERIVED | not registered: out of budget. constants_status 1b calls it MOOT; the exports show p_lvl_top read by the Blend | – |
| 29 | `own_model.py:964` | last-4 window of the usage-stability term in om_rel | no source found | none | RB: H5 (2), L2 (2), M1 (1); WR: L2 (2), M1 (2); TE: L2 (2), M1 (1) | UNDERIVED | added by task 1 | LEVEL_SHAPES |
| 30 | `own_model.py:967` | last-40 window of the career level om_car (0.5 a season back, 2 games of prior) | no source found | none | RB: H5 (1), L2 (1), M1 (1); WR: L2 (1), M1 (1); TE: L2 (1), M1 (1) | UNDERIVED | added by task 1 (the window; the 0.5 and the 2 are left over) | LEVEL_SHAPES |
| 31 | `own_model.py:971` | reliability: effective games / (+ 4.0) | no source found | none | RB: H5 (2), L2 (2), M1 (1); WR: L2 (2), M1 (2); TE: L2 (2), M1 (1) | UNDERIVED | not registered: out of budget | – |
| 32 | `own_model.py:988` | TREND usage RB 0.15 / WR, TE 0.07; pass_rate 0.05; form 0.30 | reports/own_model_breakout.json | WR (om_t_form_hot, om_t_pass_rate) | WR: L2 (4), M1 (2), _unserved:champ (4) | DERIVED | reports/research_key_role.md section A (constants_status row 25): form 0.20 derived (off), pass_rate stands, usage MOOT | – |
| 33 | `own_model.py:989` | KAL_RATIOS (0.02, 0.05, 0.15), KAL_SEASON 4.0, OBS_VAR | no source found | RB (om_b_kal) | RB: H5 (6), L2 (9), L3 (1), M1 (9), champ (3); WR: L2 (8), M1 (7), _unserved:champ (2); TE: L2 (6), M1 (4) | DERIVED | reports/research_key_role.md section A: ratio 0.04 derived (off), KAL_SEASON stands, OBS_VAR MOOT | – |
| 34 | `own_model.py:992` | BRK_K 60 carries | code comment (tested, not an input) | none | none | MOOT | reports/research_key_role.md group C (constants_status 1b): no number moves | – |
| 35 | `own_model.py:1010` | adaptive Kalman: last 3 innovations one sign and over 1 SD triples the variance | no source found | RB (om_b_kalo_ad); WR (om_b_kalo_ad) | RB: H5 (2), L2 (3), M1 (3), champ (1); WR: L2 (3), M1 (3), _unserved:champ (1); TE: L2 (2), M1 (2) | UNDERIVED | not registered: out of budget | – |
| 36 | `own_model.py:1041` | last-3 window (and the 3-game gate, :1040) of b_step, b_snap_step, b_form | no source found | RB (om_b_step, om_b_snap_step); WR (om_b_snap_step, om_t_form_hot, om_t_form_hot_x); TE (om_b_snap_step) | RB: H5 (1), L2 (2), M1 (2), champ (2); WR: L2 (3), M1 (2), _unserved:champ (3); TE: L2 (1), champ (1) | UNDERIVED | added by task 1 | TREND_L3_WINDOW |
| 37 | `own_model.py:1068` | b_eff: last 4 against the 16 before, gates 6 games / 15 / 20 opportunities, prior 0.8 x 20 (:1064-1069) | no source found | RB (om_b_eff) | RB: L2 (1), M1 (1), champ (1) | UNDERIVED | not registered: out of budget (RB only) | – |
| 38 | `own_model.py:1088` | last-24 window of the Kalman fields; opportunity filter 5.0 / 16.0 / 16.0, ratio 0.10 | no source found | RB (om_b_kal, om_b_kalo, om_b_kalo_ad); WR (om_b_kalo, om_b_kalo_ad) | RB: H5 (6), L2 (9), L3 (1), M1 (9), champ (3); WR: L2 (8), M1 (7), _unserved:champ (2); TE: L2 (6), M1 (4) | UNDERIVED | not registered: out of budget (the filter's ratio, which sets its memory, is derived) | – |
| 39 | `own_model.py:1102` | b_snap_jump: last game against the (up to) 3 before it | reports/research_rb_2026_12.md | RB (om_b_snap_jump) | RB: L2 (1), L3 (1), M1 (1), champ (1) | UNDERIVED | not registered: out of budget (RB only) | – |
| 40 | `own_model.py:1117` | hot form gate: 3.0 points floor | no source found | WR (om_t_form_hot, om_t_form_hot_x) | WR: L2 (2), M1 (1), _unserved:champ (2) | UNDERIVED | not registered: out of budget (WR only; TREND.form beside it is derived) | – |
| 41 | `own_model.py:1120` | acclimation ramps: under 8 games with the team / in the league, 3+ elsewhere, log1p(8) | no source found | WR (om_b_new_ramp, om_b_rook_ramp) | WR: L2 (2), M1 (1), _unserved:champ (2) | UNDERIVED | not registered: out of budget (WR only) | – |
| 42 | `own_model.py:1185` | PART_N 4, COND_K 3.0, COND_CORE_TGT 0.10, COND_CORE_CAR 0.30 | code comments | RB (om_csh_c, om_tsh_c, om_xpts_cq); WR (om_csh_c, om_tsh_c, om_xpts_cq) | RB: L2 (6), L3 (1), M1 (6), champ (6); WR: L2 (4), M1 (4), _unserved:champ (6) | DERIVED | reports/redo_r4_base_priors.md (constants_status row 11) | – |
| 43 | `own_model.py:706` | new_qb: no start in the team's last 6 games (10+ attempts) | no source found | RB (om_newqb) | RB: L2 (1), champ (1); WR: L2 (1); TE: L2 (1) | UNDERIVED | not registered: out of budget (RB Base input; an event definition) | – |
| 44 | `own_model.py:730` | History.window: the team's last 4 games behind team_recent | no source found | RB (om_xcar_cq, om_xtgt_cq, om_xpts_cq); WR (om_xcar_cq, om_xtgt_cq, om_xpts_cq); TE (om_xpts_q) | RB: L2 (4), L3 (1), M1 (4), champ (4); WR: L2 (3), M1 (3), _unserved:champ (4); TE: L2 (3), M1 (3), champ (4) | DERIVED | reports/redo_r4_base_priors.md (constants_status row 11) (PART_N is this window's value) | – |
| 45 | `own_model.py:1315` | om_xpts_imp: implied total over 22.0 | no source found | RB (om_xpts_imp_cq); WR (om_xpts_imp_cq); TE (om_xpts_imp_q) | RB: L2 (1), L3 (1), M1 (1), champ (1); WR: L2 (1), M1 (1), _unserved:champ (1); TE: L2 (1), M1 (1), champ (1) | MOOT | a unit scale: every reader standardises or splits on the column, so no served number moves | – |
| 46 | `own_model.py:1481` | NQ_VET_STARTS 16 (served 1) | reports/research_2026_11_28.md | DEF (def_nq_late) | none | DERIVED | reports/research_kdef_priors.md (constants_status row 15): derived and ON (derived_kdef) | – |
| 47 | `own_model.py:1575` | K_SEASONS 3, K_DECAY 0.7, K_SKILL_K 20, K_LONG_PRIOR, K_TEAM_GAMES 16, K_TEAM_PRIOR 8, K_BUCKET_D | reports/research_k_2026_12.md | K (om_k_ppa) | none | DERIVED | reports/research_kdef_priors.md (constants_status row 15): K_DECAY 0.45 and K_TEAM_GAMES 6 derived and ON, the rest stand | – |
| 48 | `model.py:31` | HEALTHY_FLOOR 0.20, HEALTHY_REL 0.60, SHARE_WINDOW 4, SHARE_WEIGHTS 4-3-2-1, PREV_SEASON_FACTOR 0.5, TEAM_WINDOW 5, MATCHUP_CAP 0.10 | CLAUDE.md rule 1 | QB (recent, opp_allowed); RB (vol, recent, snap4, opp_allowed); WR (vol, recent, snap4, opp_allowed); TE (vol, recent, snap4, opp_allowed) | RB: H5 (4), L2 (4), L3 (1), M1 (4), champ (4); WR: L2 (4), M1 (4), _unserved:champ (4); TE: L2 (4), M1 (2), champ (4) | DERIVED | reports/research_key_role.md group B; research_share_split.md, research_share_games.md (constants_status row 13) | – |
| 49 | `model.py:350` | left-hurt game: snaps under 0.75 x his median | rule 4 (code comment) | QB (recent); RB (vol, recent, snap4); WR (vol, recent, snap4); TE (vol, recent, snap4) | RB: H5 (3), L2 (3), L3 (1), M1 (3), champ (3); WR: L2 (3), M1 (3), _unserved:champ (3); TE: L2 (3), M1 (2), champ (3) | UNDERIVED | not registered: out of budget (needs matrix rows rebuilt) | – |
| 50 | `model.py:359` | RB_CORE_SHARE 0.30, CORE_MIN_GAMES 3, NOISE_WEIGHT 0.5, SEASON_SHARE_BLEND 0.75 | CLAUDE.md rules 1 and 3 | QB (recent); RB (vol, recent); WR (vol, recent); TE (vol, recent) | RB: H5 (2), L2 (2), L3 (1), M1 (2), champ (2); WR: L2 (2), M1 (2), _unserved:champ (2); TE: L2 (2), M1 (1), champ (2) | DERIVED | reports/research_key_role.md group C; research_share_split.md (constants_status rows 13, 28) | – |
| 51 | `matrix.py:317` | ALLOWED_WINDOW 5, ALLOWED_K 3.0 | code comment (rule 1's window) | QB (opp_allowed); RB (opp_allowed); WR (opp_allowed); TE (opp_allowed) | RB: H5 (1), L2 (1), M1 (1), champ (1); WR: L2 (1), M1 (1), _unserved:champ (1); TE: L2 (1), champ (1) | DERIVED | reports/research_key_role.md group B (measured, stands) | – |
| 52 | `matrix.py:113` | SNAP_DEFAULT 0.6 | code comment | RB (snap4); WR (snap4); TE (snap4) | RB: H5 (1), L2 (1), M1 (1), champ (1); WR: L2 (1), M1 (1), _unserved:champ (1); TE: L2 (1), M1 (1), champ (1) | DERIVED | reports/research_calib_season.md Part A (constants_status row 14) | – |
| 53 | `matrix.py:382` | vacated: the team's last four games (and committee's, :452) | docstring | RB (vacated, committee); WR (vacated, committee); TE (vacated, committee) | RB: H5 (2), L2 (2), L3 (1), M1 (1), champ (2); WR: L2 (1), M1 (1), _unserved:champ (2); TE: L2 (1), M1 (1), champ (2) | UNDERIVED | added by task 1 (needs matrix rows rebuilt) | MATRIX_TEAM4 |
| 54 | `matrix.py:390` | vacated cap 0.6 of team targets / carries | no source found | RB (vacated); WR (vacated); TE (vacated) | RB: H5 (1), L2 (1), L3 (1), M1 (1), champ (1); WR: L2 (1), M1 (1), _unserved:champ (1); TE: L2 (1), M1 (1), champ (1) | UNDERIVED | not registered: out of budget | – |
| 55 | `matrix.py:458` | committee: top back under 55% of RB carries | docstring | RB (committee); WR (committee); TE (committee) | RB: H5 (1), L2 (1), champ (1); WR: _unserved:champ (1); TE: champ (1) | UNDERIVED | not registered: out of budget | – |
| 56 | `matrix.py:487` | form_ratio: last 2 over last 6, +2.0, clipped 0.5-2.0 | no source found | none | none | MOOT | form_ratio is in no FEATURES list and no Blend export | – |
| 57 | `blend_model.py:59` | wind cut 15.0 mph of w15_x (WR, TE) and rw15i_x (RB, :88) | reports/blendrb_round.md, wr_fix.md (the tested form, one cut) | none | RB: L2 (1); WR: L2 (1); TE: L2 (1) | UNDERIVED | added by task 1. Not own_model.W15_MPH (off): this Blend input is served | BLEND_WEATHER_CUTS |
| 58 | `blend_model.py:70` | VET_YEARS 6.0 | reports/wr_fix.md | none | WR: L2 (1) | UNDERIVED | constants_status row 26: not done | VET_YEARS |
| 59 | `blend_model.py:114` | RAIN_X_MM 1.0 mm | reports/research_rain_blend.md (one cut tested) | none | WR: L2 (2); TE: L2 (2) | UNDERIVED | added by task 1. The plan dropped it as switched off; RAIN_X_POS = (WR, TE) is ON (owner, 19 Dec 2026) and the exports carry both columns | BLEND_WEATHER_CUTS |
| 60 | `fsg/role.py:76` | role.HALF_LIFE 4.0 games (h4 columns) | no source found | none | RB: H5 (23), L2 (35), M1 (30); WR: L2 (23), M1 (22); TE: L2 (23), M1 (1) | UNDERIVED |  | FSG_HALF_LIFE |
| 61 | `fsg/role.py:260` | p_role_*_l6: last 6 games (this season when 4+, else from last season), 3+ for the spread | no source found | none | RB: L2 (7), M1 (3) | UNDERIVED | not registered: out of budget (RB only) | – |
| 62 | `fsg/player.py:148` | player.W_HALF h2 2.0, h4 4.0 games | no source found | none | RB: H5 (194), L2 (224), L3 (5), M1 (158); WR: L2 (212), M1 (160); TE: L2 (210), M1 (37) | UNDERIVED |  | FSG_HALF_LIFE |
| 63 | `fsg/player.py:150` | player.LAST l4 = 4 games (l1 is one game by definition) | no source found | none | RB: H5 (105), L2 (126), L3 (1), M1 (81); WR: L2 (114), M1 (76); TE: L2 (113), M1 (18) | UNDERIVED |  | FSG_LAST_CAREER |
| 64 | `fsg/player.py:153` | player.CAREER_SEASONS 3 | no source found | none | RB: H5 (96), L2 (105), L3 (2), M1 (83); WR: L2 (105), M1 (77); TE: L2 (104), M1 (24) | UNDERIVED |  | FSG_LAST_CAREER |
| 65 | `fsg/player.py:300` | SHRUNK: 15 targets, 20 carries / opportunities, 60 carries (the p_*_shr rates) | code comment (the champion's constants) | none | RB: H5 (43), L2 (43), M1 (38); WR: L2 (43), M1 (37); TE: L2 (43), M1 (6) | UNDERIVED | not registered: out of budget (43 columns) | – |
| 66 | `fsg/player.py:664` | p_lvl_shr_k1 / _k0: the level at 1 and 0 games of prior | no source found | none | RB: H5 (2), L2 (2), M1 (2); WR: L2 (2), M1 (2); TE: L2 (2), M1 (2) | MOOT | a family, not one value: the members weigh k = 0, 1 and SHRINK_K side by side | – |
| 67 | `fsg/player.py:674` | last-2 window of p_form_dev2 and p_form_odev2 (:676); the twin of own_model.py:866 | no source found | none | RB: H5 (2), L2 (2), M1 (2); WR: L2 (2), M1 (2); TE: L2 (2) | UNDERIVED | added by task 1 | FSG_FORM_WINDOWS |
| 68 | `fsg/player.py:677` | last-3 window of p_form_hot; the twin of own_model.py:907 | no source found | none | RB: H5 (1), L2 (1), M1 (1); WR: L2 (1), M1 (1); TE: L2 (1) | UNDERIVED | added by task 1 | FSG_FORM_WINDOWS |
| 69 | `fsg/player.py:680` | last-16 (:667) and last-24 bases of p_form_ew* and p_form_kal* | no source found | none | RB: H5 (18), L2 (18), M1 (12); WR: L2 (18), M1 (13); TE: L2 (18), M1 (8) | UNDERIVED | not registered: out of budget (moves with LONG_WINDOW's answer at a rebuild) | – |
| 70 | `fsg/scheme.py:101` | scheme.HL_CALLER 16 games, CALLER_K 200, PASS_K 300, EST_K 100 | code comments | none | RB: H5 (17), L2 (17), M1 (17); WR: L2 (17), M1 (16); TE: L2 (17), M1 (4) | UNDERIVED | the store's d_ columns reach a player row as the opponent's o_ columns | FSG_SCHEME |
| 71 | `fsg/scheme.py:104` | scheme.SPLIT_K 30, TPS_K 150, QB_K 100 | no source found | none | RB: H5 (11), L2 (11), M1 (5); WR: L2 (11), M1 (10); TE: L2 (11), M1 (3) | UNDERIVED | not registered: out of budget | – |
| 72 | `fsg/scheme.py:106` | scheme.EST_MIN_LAB 40, RIDGE 100, FTN_MIN_SEASONS 2 (the man/shell estimate's fit) | no source found | none | RB: H5 (4), L2 (4), M1 (4); WR: L2 (4), M1 (3); TE: L2 (4) | UNDERIVED | not registered: out of budget | – |
| 73 | `fsg/scheme.py:997` | scheme oracle windows l3, l6, h4 | no source found | none | none | MOOT | scheme_oracle columns are usable = false: in no export | – |
| 74 | `fsg/game.py:77` | game.COLD_F 40 F, WINDY_MPH 12 mph (climate flags) | no source found | none | RB: H5 (2), L2 (2); WR: L2 (2), M1 (1); TE: L2 (2) | UNDERIVED | not registered: out of budget | – |
| 75 | `fsg/game.py:78` | game.SHORT_REST 6 days | no source found | none | RB: H5 (1), L2 (1); WR: L2 (1); TE: L2 (1) | UNDERIVED |  | FSG_FLAGS |
| 76 | `fsg/game.py:263` | g_shootout: total 50+ and spread within 3.5 | no source found | none | RB: H5 (1), L2 (1); WR: L2 (1); TE: L2 (1) | UNDERIVED | not registered: out of budget | – |
| 77 | `fsg/game.py:306` | t_g_fav7 / t_g_dog7: spread 7+ | CLAUDE.md rule 2 (BIG_FAVOURITE) | none | RB: H5 (2), L2 (2); WR: L2 (2); TE: L2 (2) | UNDERIVED | not registered: out of budget (model.BIG_FAVOURITE's own cut is derived: reports/research_key_role.md group C) | – |
| 78 | `fsg/team.py:110` | team windows l1 / l4 / l8 (and DR_WIN n 4, 8, 17, :133) | no source found | none | RB: H5 (178), L2 (178), L3 (1), M1 (161); WR: L2 (178), M1 (169); TE: L2 (178), M1 (24) | UNDERIVED | not registered: out of budget (a window family the members weigh; a derivation adds or drops a window) | – |
| 79 | `fsg/team.py:382` | team.LATE_WEEK 13 | no source found | none | RB: H5 (1), L2 (1); WR: L2 (1); TE: L2 (1) | UNDERIVED |  | FSG_FLAGS |
| 80 | `fsg/avail.py:125` | avail.KEY_TSH 0.20, KEY_CSH 0.40 | CLAUDE.md (key teammate) | none | RB: H5 (2), L2 (2), M1 (1); WR: L2 (2), M1 (1); TE: L2 (2) | DERIVED | reports/research_key_share.md round 2 (constants_status row 25: measured, stands) | – |
| 81 | `fsg/avail.py:126` | avail.RAMP_PRE 4, RAMP_MAX 4 | research_return_ramp (code comment) | none | RB: H5 (10), L2 (10), M1 (6); WR: L2 (10), M1 (7); TE: L2 (10), M1 (3) | UNDERIVED | not registered: out of budget | – |
| 82 | `fsg/avail.py:127` | avail.HURT_RATIO 0.6, HURT_USUAL 0.2 | research_news.healthy (code comment) | none | RB: H5 (4), L2 (4); WR: L2 (4); TE: L2 (4) | UNDERIVED | not registered: out of budget | – |

### Not in scope (left alone)

- `own_model.RIDGE, CALIB_EDGES, CALIB_MIN, CALIB_MODE, LAD_EPS, LAD_ITERS, FIT_MODE`: fit and calibration choices (constants_status row 14, reports/research_calib_season.md).
- `own_model R4_VALUES, QB_VALUES and the fitted betas, mu, sd in every export`: fitted or already-derived values.
- `own_model.PE_K, PE_PAST_W, PLAYER_EFFECT`: a post-fit layer, switched off.
- `own_model.RANK_FRESH_DAYS 3, RANK_GATED_POS`: the owner's freshness rule (a gate, not a column).
- `own_model om_pick cap 260 and DEFAULTS om_pick log(260), opp_allowed 1.0`: domain constants: the draft's length; the neutral ratio.
- `own_model.K_PTS`: the league's scoring, read live.
- `own_model SWITCH_MAX_LOSS, SWITCH_Z, SOUND_Z; protocol bars`: decision bars.
- `blend_model STARTER_TOP, STACK_ROWS, STACK_MIN, SHIFT_MIN, L2_PENALTY, RAIN_X_PENALTY, tree learning_rate, leaves, min_leaf, lam`: in-fit choices (the registration drops them).
- `blend_model LEAN_*, HI_LINE_*, QB_LEAN_*`: post-fit leans, derived (reports/redo_r1_blend_leans.md, stage6_blend_cuts.md).
- `blend_model EVENT_BASE, EVENT_TEAM, DERIVED_QUANTITY and the drift guards' bands`: live guards, not inputs.
- `matrix.VAC_MIN_SHARE 0.10, display.TONE_PCT, list lengths`: display gates (owner, 27 Dec 2026: 'Keep as shown').
- `matrix.RZ_ZERO_FILL_POS, RZ10`: derived: reports/research_rz_window.md.
- `fsg/player.py UNPUB_SPARE 4, fsg/scheme.py FIRST_PART, FIRST_PRIOR_TARGET`: plumbing: how much history is kept or published, not a column's shape.
- `fsg/game.py TEAM_TZ, INTL, NEUTRAL_INTL`: facts (time zones, venues).
- `fsg/cross.py`: no numeric constant builds a column (names and a field map only).

## 2. The registration, checked

### The 12 registered ideas

| Idea | Lines in the spec | Served reader found | Result |
|---|---|---|---|
| `L2_WINDOW` | `own_model.py:866`, `:904` match | `om_l2`: Base RB, WR, TE; Blend L2, M1, H5, L3. `om_dev2`, `om_odev2`: none | Confirmed (on `om_l2` only) |
| `NTD_WINDOW` | `:867`, `:880` match | `om_ntd`: Base RB, WR, TE; Blend L2, M1, H5, L3 | Confirmed |
| `TD_WINDOW` | `:867`, `:881` match | `om_td`: Base RB, WR, TE; Blend L2, M1, H5 | Confirmed |
| `HOT_WINDOW` | `:907` matches | `om_hot`: in no `FEATURES` list and no export column | **MOOT**, recorded with `Registry.record`, not scored |
| `USAGE_WINDOW` | `:911`, `:925`, `:928` match | shares and expected volume: Base RB, WR, TE; Blend L2, M1, L3 | Confirmed |
| `LONG_WINDOW` | `:895`, `:914`, `:925`, `:933`, `:958`, `:1541`, `:1560` match | per-touch points and shares (Base), `om_qcr` (Base RB), `p_lvl_*` (Blend). `:895`'s form fields and `:1560`'s new-team flag have no reader | Confirmed (Base MAE sees the Base part) |
| `FORM_HL` | `own_model.py:336`, `:898`, `fsg/player.py:669` match | `p_form_ew*`: 12 columns in L2 at all three, H5 at RB, 4 to 8 in M1 | Confirmed (Blend only) |
| `VET_YEARS` | `blend_model.py:70` matches | `vet_x`: WR L2, one column | Confirmed (WR only) |
| `FSG_HALF_LIFE` | `fsg/role.py:76`, `fsg/player.py:148` match | `_h2`: 98 to 99 L2 columns a position; `_h4`: 121 to 134; M1 16 to 100 | Confirmed |
| `FSG_LAST_CAREER` | `fsg/player.py:150`, `:153` match | `p_*_l4`: 113 to 126 L2 columns; `p_*_c`: 104 to 105 | Confirmed |
| `FSG_SCHEME` | `fsg/scheme.py:101-105` match | the store's `d_` columns reach a player row as the opponent's `o_` columns: `o_dpc_*` (13), `o_man_est`, `o_sh1_est`, `_best` (4) in L2, H5 and M1 | Confirmed |
| `FSG_FLAGS` | `fsg/game.py:78`, `fsg/team.py:382` match | `t_g_short_rest`, `t_state_elim_late`: L2 at all three, H5 at RB; no tree split | Confirmed (linear members only) |

`HOT_WINDOW` in full: `own_model.py:907` builds `om_hot` and nothing else. No position's Base inputs hold `om_hot`,
and no export lists it. The registered Base MAE would be exactly 0 at every grid value. The column the Blend serves is
`p_form_hot`, which `fsg/player.py:677` builds with its own literal. That twin is registered as `FSG_FORM_WINDOWS`.

### The 6 ideas added (registered before any score)

Ranked by how many served numbers the constant reaches.

| # | Idea | Constant | Reach | Objective |
|---|---|---|---|---|
| 1 | `TREND_L3_WINDOW` | last-3 window of the step-up fields, `own_model.py:1040-1041` | Base inputs at RB, WR, TE; Blend L2, M1, H5 | Base MAE |
| 2 | `MATRIX_TEAM4` | last-four-team-games window of `vacated` and `committee`, `matrix.py:382`, `:452` | Base inputs at RB, WR, TE; Blend L2, M1, H5 | Base MAE after a matrix row rebuild |
| 3 | `FSG_FORM_WINDOWS` | the store's own last-2 and last-3 form windows, `fsg/player.py:672-677` | Blend L2, M1, H5 at all three | Blend MAE, 3 seeds; proxy registered |
| 4 | `LEVEL_SHAPES` | last-4 and last-40 windows in `level_fields`, `own_model.py:964`, `:967` | Blend `p_lvl_rel`, `p_lvl_pl_rel`, `p_lvl_car` at all three | Blend MAE, 3 seeds; proxy registered |
| 5 | `BLEND_WEATHER_CUTS` | wind 15 mph (`blend_model.py:59`, `:88`) and rain 1.0 mm (`:114`) | L2 at all three (wind), WR and TE (rain); weather rows only | Blend MAE, 3 seeds; proxy registered |
| 6 | `HIST_CAPS` | `om_miss` cap 8, `om_yrs` cap 12, `own_model.py:882`, `:885` | Base inputs at RB, WR, TE; Blend; rows at the cap only | Base MAE |

Each spec starts "CONSTANT: ..." with file and line, today's value, a grid of 7 or more points past both sides,
and its BOUND cell. The OBJECTIVE and RULE text is copied from the file's existing lines
(`scripts/dev/inshapes/register.py`). The Blend ideas carry `refits=True` (3 seeds) and a `primary=False` proxy line.

### Not registered: out of budget (31 rows)

These are UNDERIVED and were left because the cap is 6 ideas. None is called "stands".
- **Base inputs:** the 2-game priors of `om_ntd` and `om_td`; the 20-carry and 15-target weights of the per-touch
  prior; `QB_CAP`; the `om_yrs` fill 3.0; the `om_ret` prior; the efficiency step (`om_b_eff`); the Kalman window
  of 24 and the opportunity filter's settings; the adaptive Kalman rule; the snap-jump window; the hot-form 3-point
  floor; the acclimation ramps (8 games); the new-QB window of 6 games; the left-hurt cut (0.75 of his median
  snaps); the `vacated` cap 0.6; the committee cut 55%.
- **Blend columns:** `LEVEL_PPO_PRIOR`, `HIUE`, `LEVEL_TOP`, the reliability `+ 4.0`; the store's `SHRUNK` counts
  (43 columns); `SPLIT_K`, `TPS_K`, `QB_K` in the scheme group; the man/shell estimate's fit settings; the role
  group's last-6 window (RB); `COLD_F`, `WINDY_MPH`; the shootout cut; the 7-point favourite flags; the team
  windows l1, l4, l8; `RAMP_PRE`, `RAMP_MAX`; `HURT_RATIO`, `HURT_USUAL`; the store's own last-16 and last-24 form
  bases.

## 3. The harness

`scripts/dev/inshapes/run.py`. Offline, numpy. No build reads it. It writes only to scratch and `reports/registry/`.

- **Method.** Stage 11's walk (`scripts/dev/stage11/run.py`) with redo R4's proxy.
  - A variant is `own_model` with one text substitution. An inline literal cannot be set from outside, so the
    harness works on a copy of `scripts/` in scratch (`git archive HEAD scripts | tar -x`).
  - Each variant gets its own hard-linked copy with the substitution applied. Each substitution asserts that the
    original line is at its line number and occurs exactly once (`scripts/dev/inshapes/lines.json`, 40 lines).
  - Every `om_*` field is re-made under the patched code. The Base model is refitted each week on earlier weeks
    and scored against the control on identical rows.
  - The control's rows are saved once and read by every variant, so a patched copy never rebuilds them.
  - A proxy idea adds its columns to the Base inputs. Its control is the same widened model at today's value.
  - The worktree's `own_model.py`, `blend_model.py`, `model.py`, `matrix.py` and `scripts/fsg` are not edited.
- **Readings for task 2.** `run.fam(idea, pos)` hands the saved walks to `scripts/dev/r4/cells.py`'s `Fam` (curve,
  nested pick, plateau, team-game bootstrap). It is written but not exercised: exercising it reads scores.
  Task 2 still has to write the verdict table under this registry's rule (nested path, `protocol.verdict` on the
  sound path with `protocol.season_check`, `protocol.pick_right` on the control's close pairs).
- **A walk is refused** for an idea that is not in the registry (`run.registered`).

### The control (acceptance 2)

Both trees rebuilt their own rows from the packs, independently (69 s each), then walked (about 160 s each).

| Position | Tree v scratch copy, largest difference | Control v itself | Control MAE | Rows | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| QB | 0.000000 | gain 0.0, z 0.0 | 7.876 | 2,953 | 525 | 497 | 533 | 531 | 526 | 341 |
| RB | 0.000000 | gain 0.0, z 0.0 | 4.677 | 6,888 | 1,225 | 1,295 | 1,206 | 1,177 | 1,219 | 766 |
| WR | 0.000000 | gain 0.0, z 0.0 | 4.692 | 11,307 | 2,065 | 1,952 | 2,027 | 1,945 | 1,978 | 1,340 |
| TE | 0.000000 | gain 0.0, z 0.0 | 3.700 | 5,106 | 915 | 942 | 867 | 860 | 910 | 612 |
| K | 0.000000 | gain 0.0, z 0.0 | 3.692 | 2,594 | 457 | 462 | 472 | 458 | 456 | 289 |
| DEF | 0.000000 | gain 0.0, z 0.0 | 4.911 | 2,716 | 478 | 478 | 480 | 479 | 478 | 323 |

The 104 `om_*` fields also agree exactly between the two trees (largest difference 0.000000).
Pick-right needs two arms, so it has no control-only figure; task 2 reports it beside MAE for every arm.

### The mutation check (acceptance 3)

One non-today grid value must move at least one `om_*` field. Today's value, put through the same patch path, must
move none. Fields only; no walk, no score.

| Idea and value | Fields moved | Base inputs moved | Result |
|---|---|---|---|
| `L2_WINDOW=3` | `om_dev2`, `om_l2`, `om_odev2` | RB: 1; WR: 1; TE: 1 | pass |
| `L2_WINDOW=2` (today) | none | none | pass |
| `NTD_WINDOW=8` | `om_ntd` | RB: 1; WR: 1; TE: 1 | pass |
| `NTD_WINDOW=6` (today) | none | none | pass |
| `TD_WINDOW=10` | `om_td` | RB: 1; WR: 1; TE: 1 | pass |
| `TD_WINDOW=8` (today) | none | none | pass |
| `HOT_WINDOW=4` | `om_hot` | none | pass |
| `HOT_WINDOW=3` (today) | none | none | pass |
| `USAGE_WINDOW=8` | `om_cond_dx`, `om_cond_n`, `om_csh_c`, `om_lead` and 17 more | RB: 6; WR: 5; TE: 4 | pass |
| `USAGE_WINDOW=6` (today) | none | none | pass |
| `LONG_WINDOW=20` | `om_cond_dx`, `om_ewc1`, `om_ewc2`, `om_ewc3` and 27 more | RB: 3; WR: 2; TE: 2 | pass |
| `LONG_WINDOW=16` (today) | none | none | pass |
| `FORM_HL=1.5` | `om_ewc1`, `om_ewc2`, `om_ewc3`, `om_ewc4` and 8 more | none | pass |
| `FORM_HL=1` (today) | none | none | pass |
| `TREND_L3_WINDOW=4` | `om_b_form`, `om_b_snap_step`, `om_b_step`, `om_t_form_hot` and 1 more | RB: 2; WR: 3; TE: 1 | pass |
| `TREND_L3_WINDOW=3` (today) | none | none | pass |
| `HIST_CAPS:miss=10` | `nw_r_inj`, `nw_r_inj_shr`, `om_miss` | RB: 3; WR: 3; TE: 1 | pass |
| `HIST_CAPS:miss=8` (today) | none | none | pass |
| `HIST_CAPS:yrs=14` | `om_yrs` | RB: 1; WR: 1; TE: 1 | pass |
| `HIST_CAPS:yrs=12` (today) | none | none | pass |
| `FSG_FORM_WINDOWS:l2=3` | `om_dev2`, `om_odev2` | none | pass |
| `FSG_FORM_WINDOWS:l2=2` (today) | none | none | pass |
| `FSG_FORM_WINDOWS:hot=4` | `om_hot` | none | pass |
| `FSG_FORM_WINDOWS:hot=3` (today) | none | none | pass |
| `LEVEL_SHAPES:l4=5` | `om_pl_rel`, `om_rel` | none | pass |
| `LEVEL_SHAPES:l4=4` (today) | none | none | pass |
| `LEVEL_SHAPES:r40=48` | `om_car` | none | pass |
| `LEVEL_SHAPES:r40=40` (today) | none | none | pass |

All 14 pairs pass. `HOT_WINDOW` moves `om_hot` and no Base input, which is the MOOT finding again.
The `om_miss` cap also moves `nw_r_inj` and `nw_r_inj_shr`: the injury-news fields read `om_miss`, so that cap reaches them too.

### Timing (acceptance 4)

One variant, `L2_WINDOW=3`, run alone after the registry commit: patched copy, fields re-made, RB, WR and TE walked.
- **88 seconds** for the variant, 90 seconds wall with the copy.
- Sanity check, counts only: the number moved on 6,754 RB, 11,139 WR and 4,984 TE rows and on 0 QB, K and DEF rows.
- Its score was not opened. The walk is saved in scratch for task 2 (`pred_L2_WINDOW=3.npy`).
- With three variants at a time the fields step alone took 60 to 103 seconds each (the mutation runs), so allow about 3 minutes a variant, or about one a minute on 3 processes.

## 4. Run plan for task 2

Order: by reach, Base primaries first (they can adopt), then proxies (direction and size only).

| Step | Ideas | Walks | Estimate (3 processes) |
|---|---|---|---|
| 1 | `USAGE_WINDOW`, `LONG_WINDOW`, `TREND_L3_WINDOW` (shares and expected volume: the most inputs moved) | 19 | 20 minutes |
| 2 | `L2_WINDOW`, `NTD_WINDOW`, `TD_WINDOW` | 20 (one already saved) | 20 minutes |
| 3 | `HIST_CAPS` (miss, years) | 14 | 15 minutes |
| 4 | Proxies: `FORM_HL`, `FSG_FORM_WINDOWS`, `LEVEL_SHAPES`, `VET_YEARS`, the wind cut | 56 (each proxy walks today's value too) | 1 hour |
| 5 | Grid extensions where a reading sits at an edge, and half-step refinement | about 30 | 30 minutes |
| 6 | Readings, bootstrap, cells, verdicts, pick-right, the tables | none | 30 to 45 minutes |
| 7 | Record: `HOT_WINDOW` is already MOOT; every Blend primary NOT RUN; store proxies and `MATRIX_TEAM4` NOT RUN unless their rebuild step is built first | none | none |

- Total: about 110 walks plus extensions, about 3 hours on a machine this loaded (load 11 on 4 CPUs).
- Commands: `python scripts/dev/inshapes/run.py copy`, then `run.py base` from the scratch copy if scratch was
  cleared, then `INSHAPES_PROCS=3 python scripts/dev/inshapes/run.py grid IDEA ...`. Scratch use today: 157 MB.
- `HIST_CAPS:miss=...` and the other two-part ideas are run by their harness names (`IDEA:part`).
- Optional, if the chief of staff wants the store proxies: build a store-group step first (one cold store, 16
  minutes by the earlier report, then one group a value). About 50 values; estimate 6 to 9 hours. Not built.

## 5. Blend feasibility (no scoring done)

- **What is there.** `.cache/blend` holds no matrices and no walk-forward files (576K: rank scrapes only). There is
  no feature store under `.cache` and no `.cache/venv`; the system `python3` has numpy and lightgbm.
  `origin/blend-train` holds only the small stores (labels, benchmark rows, walk-forward files, about 13 MB); the
  feature-store groups themselves are rebuilt, not stored.
- **Disk is not the limit.** One arm is the feature store, three matrices (an earlier `mat_RB.npz` is 57 MB) and
  walk-forward files: about 0.3 GB if the raw cache is linked, not copied (`scripts/dev/splitr4/arm.sh` copies it:
  8.1 GB, which does not fit in the 5.6 GB free). Three arms at a time stay under 2 GB.
- **Time is the limit.** These are figures from earlier reports, not measured here.
  - A cold feature store, 2020-26: 16 minutes (`reports/share_split_r4_rebuild.md`).
  - One walk-forward rebuild: 15 to 20 minutes a seed a position (`reports/calib_season_on.md`).
  - So one grid value on the served number is about 2.5 to 3 CPU-hours: store, labels, champion walk, matrices,
    then 3 positions x 3 seeds.
  - The nine Blend ideas hold about 110 non-today grid values. That is about 300 CPU-hours, or about 100 hours on 3
    processes of a shared machine (load was 11 on 4 CPUs during this task).
- **So:** the registered Blend primaries (nested path over the whole grid) cannot be run in scratch within a task.
  Task 2 records each as NOT RUN, never "stands", and reports the registered proxy.
- **What could still be run on the served number:** one control arm plus one candidate value for one idea, about
  6 CPU-hours, as a check of a proxy's pick. It would be a diagnostic; the registered primary is the nested path.
- **Proxies this harness runs today:** `FORM_HL`, `VET_YEARS`, `FSG_FORM_WINDOWS`, `LEVEL_SHAPES` and the wind half of
  `BLEND_WEATHER_CUTS`. Their columns are `own_model` fields or can be computed from Base rows.
- **Proxies it cannot run yet:** `FSG_HALF_LIFE`, `FSG_LAST_CAREER`, `FSG_SCHEME`, `FSG_FLAGS` and the rain half of
  `BLEND_WEATHER_CUTS`. Their columns live only in the feature store (or the rain archive). Each needs one store
  group rebuilt in scratch per value and joined to the Base rows by season, week and player. That step is not built.
  `MATRIX_TEAM4` needs the matrix rows rebuilt (`reports/research_key_role.md` did this with `matrix.week_rows`).

## 6. Where the plan and the code disagree

- **The rain cut is served.** The plan dropped `RAIN_X_MM` because "their inputs are switched off". The code has
  `RAIN_X_POS = ("WR", "TE")` and both exports carry `rn1_x` and `rn1t_x` with non-zero weights. The owner's line
  (19 Dec 2026): "Build switch-on now (Recommended)", decision "rain x expected targets on at WR and TE". I followed
  the decision and registered the cut under `BLEND_WEATHER_CUTS`.
- **Two wind cuts exist.** `own_model.W15_MPH` is off (`WIND15_POS = ()`): MOOT, as the plan says. The Blend's own
  15 mph cut (`w15_x`, `rw15i_x`) is served at all three positions and was not registered. It now is.
- **`om_hot`, `om_dev2`, `om_odev2` and `om_ew*` have no reader.** The Blend reads `p_form_*`, which
  `fsg/player.py:661-677` builds with its own copies of the literals. A change to `own_model.py:866`, `:904` or
  `:907` alone would not move those Blend columns; a derived value has to be applied in both files.
- **`LEVEL_PPO_PRIOR` and `LEVEL_TOP`.** `reports/constants_status.md` (row 1b) calls them MOOT, "no served reader".
  The exports show `p_lvl_ppo` and `p_lvl_top` read by L2 at all three positions (H5 at RB, M1 at WR). They are listed
  UNDERIVED here. The status table is not edited by this task.

## 7. Not done in this task

- No grid value was scored. The readings code (`run.fam`) is untested against real walks.
- The store-column proxies and the matrix row rebuild are not built (section 5).
- Blend rebuild times are quoted from earlier reports, not measured.

## Files

- `reports/derive_input_shapes.md` (this report)
- `reports/registry/derive_input_shapes_20270102.jsonl` (10 lines added: 9 registrations, 1 result)
- `scripts/dev/inshapes/inventory.py`, `inventory.json`, `readers.py`, `register.py`, `run.py`, `lines.json`

## Checks

`python3 scripts/dev/pr_ready.py --only tests.test_dev_tools tests.test_protocol` (a narrow branch: dev scripts, one
report, the registry):

```
gate: PASS | numpy: Ran 113 tests in 4.068s OK | no numpy: Ran 113 tests in 3.573s OK (skipped=4)
docs: FAIL | missing lines and tokens: 17
merge: PASS | no conflicts with origin/main
```

- **The docs line fails because `origin/main` moved, not because of this branch.** PRs 181 and 182 merged after this
  branch was cut (base `77d7c8d4`) and added keeper-price lines to `CLAUDE.md`, `BACKLOG.md` and a rules file. This
  branch touches no docs. Against its own base the check reads "missing lines and tokens: 0". It clears when the
  chief of staff merges main into the branch; this task may not merge.
- `origin/main` also changed `scripts/model.py` since the base. The list's three `model.py` line numbers are the
  base's. `inventory.py` fails loudly if a line moved, so re-run it after the merge.
- `reports/owner_decisions.jsonl` on `origin/main` is identical to the worktree's copy (102 lines).
