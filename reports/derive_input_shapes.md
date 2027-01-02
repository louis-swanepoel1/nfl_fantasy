# Derive input shapes: the list, the scores, what is wired (derivation job 9)

## What the owner decides (2 Jan 2027, 3 tasks done)

- **Nothing changes live.** 8 window and cap values are wired behind `own_model.DERIVED_SHAPES`, which is **off**.
  None is a measured gain: each moves the Base model's miss size by −0.04% to +0.01% (no z above +0.4) and close-pair
  pick-right by −0.06 to +0.00 points. They pass only the "not harmful" bar.
- **Wired, off (today → derived):** `NTD_WINDOW` RB 6 → 4, WR 6 → 16, TE 6 → 18; `TD_WINDOW` TE 8 → 10;
  `TREND_L3_WINDOW` WR 3 → 4 (season guard 2026, z −2.24); `MISS_CAP` WR 8 → 9, TE 8 → 3 (season guard 2025,
  z −2.33); `YRS_CAP` RB 12 → 9.
- **Switching any on needs three things:** a `FIELDS_VERSION` bump (22 → 23), the Blend's stores rebuilt on
  `blend-train`, and your word (23 Dec 2026: "Fold into current rebuild (Recommended)"). The served (Blend) gain is
  unmeasured until that rebuild. My recommendation: **leave it off** unless a rebuild is happening anyway; five of
  these values moved when grid points were added, so they are noise-level choices.
- **Passed, not wired:** `USAGE_WINDOW` (RB 3, WR 8, TE 7). One window sets the whole team's usage denominator; per
  position values would mix windows no walk measured.
- **Changed nothing (today's value is the data's):** `L2_WINDOW` 2 (RB, WR, TE), `LONG_WINDOW` 16 (TE),
  `HIST_CAPS:miss` 8 (RB). Eight more readings did not pass and keep today's value.
- **Not run, needs a rebuild per value:** the 9 Blend-side ideas (`FORM_HL`, `VET_YEARS`, the feature-store windows,
  scheme and flags, level shapes, weather cuts), about 2.5 to 3 CPU-hours a grid value; `MATRIX_TEAM4` (needs a
  matrix-row rebuild step). `HOT_WINDOW` is moot (nothing reads `om_hot`).


## PM review (2 Jan 2027)

**Verdict: inconclusive.** The Base half is complete and checks out; the Blend half (9 primaries) and `MATRIX_TEAM4`
were never scored, and 31 listed rows were never registered.

- **Miss size and pick-right (the pre-registered primary, `protocol.verdict` sound path with `protocol.season_check`):**
  24 Base readings; the nested path against today's value moves Base MAE by −0.07% to +0.01% and close-pair
  pick-right by −0.18 to +0.05 points. 11 pass (8 wired, `USAGE_WINDOW`'s 3 recorded only), 5 derive today's value,
  8 do not pass. No reading is a measured gain. Every variant is in T2 and T4; the registry holds a result for all 27.
- **Checked against the files:** all 8 values in `own_model.SHAPES_VALUES` equal the `derived` value and a passing
  primary in `scripts/dev/inshapes/results/`; the two guards (WR 2026 z −2.24, TE 2025 z −2.33) match. The wired value
  held fixed for every season (not the nested path) is also not harmful: pooled z −0.55 to +1.74, no season below −2
  beyond the two guards. The fresh checker re-walked `NTD_WINDOW` from committed code and matched it exactly.
- **Switches:** `own_model.DERIVED_SHAPES` is `False` (new; no owner decision sets it on). `DERIVED_R4` `True`,
  `FIELDS_VERSION` 22, `data/own_switch.json` and `data/blend_switch.json` are as on main.
- **Checker gap 1, closed (commit `767a89c1`):** `tests.test_derived_shapes` is not in `board.yml`'s `OFFLINE_TESTS`
  and this job may not edit workflows. Its cases now also run under the listed `tests.test_derived_r4` (10 → 21 tests,
  with numpy and with numpy hidden); flipping the switch on fails 3 of them. When the module is listed, delete that
  bridge block.
- **Checker gap 2, rebutted:** the docs line fails only because main moved (77d7c8d4 → aff95206). On the merged tree
  (`git merge-tree --write-tree origin/main HEAD`, checked out in scratch, on no branch) `docs_check.py --base
  origin/main` reads `missing lines and tokens: 0`, and the shapes tests pass there (32 tests, numpy hidden). The
  branch's own pr_ready line stays red until main is merged in at integration.
- **pr_ready** (`--only tests.test_derived_r4 tests.test_derived_shapes tests.test_dev_tools tests.test_protocol
  tests.test_own_model`; the full gate ran in task 3 and in the checker's run, 4862 tests, both modes):
  - `gate: PASS | numpy: Ran 269 tests in 32.229s OK | no numpy: Ran 269 tests in 39.080s OK (skipped=11)`
  - `docs: FAIL | missing lines and tokens: 101`
  - `merge: PASS | no conflicts with origin/main`
- **Open:** the 9 Blend primaries (3 seeds registered, 0 run) and `MATRIX_TEAM4` are NOT RUN; the store proxies
  have no rebuild step; 31 UNDERIVED rows are unregistered; five derived values moved when grid points were added.
- **Steps that ran on Opus:** none.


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
- **Task 2 (scores, below "Task 2: the scores"):** 164 walks, every one reported. 8 Base parts scored at RB, WR and
  TE (24 readings): 11 pass the registered sound-path rule, 5 derive today's value, 8 do not pass.
  - **No passer is a measured gain.** The nested path moves Base error by −0.04% to +0.01% (z −0.6 to +0.4) and
    close-pair pick-right by −0.06 to +0.00 points (z −0.9 to +0.3). They pass because the rule asks "not harmful".
  - **The derived values are not stable.** Five changed when grid points were added (for example `NTD_WINDOW` WR
    5 → 16 and TE 6 → 18; `TREND_L3_WINDOW` RB 4 → 10). Every Base curve is inside ±0.13% of the error.
  - 9 Blend primaries, `MATRIX_TEAM4`, 4 store proxies and the rain cut are NOT RUN, each with its reason.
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

# Task 2: the scores

2 January 2027, walks run 14:30 to 16:15 SAST. Research only: nothing live changed, no switch, no export, no
`FIELDS_VERSION` change, no `blend-train` push. Code: `scripts/dev/inshapes/score.py`. Every number:
`scripts/dev/inshapes/results/<part>.json`. Registry: 26 result lines added, none changed; all 27 registered
variants now hold a result or a NOT RUN with its reason.

The task brief numbers these sections 2 to 4. Task 1 already used those numbers above, so they are T2, T3 and T4 here.

## T1. What the numbers say

- **Miss size (Base MAE, nested path against today's value, 2021-26, seasons equal):** all 24 readings sit between
  −0.07% and +0.01% of the error. The best that is not an edge is +0.01% (z +0.3, `NTD_WINDOW` TE). The largest loss
  is −0.07% (z −1.7, `L2_WINDOW` TE). The lowest z is −2.4 (`HIST_CAPS:miss` RB, a loss under 0.005%). No reading
  reaches z +1.5.
- **Pick-right (close pairs from the control, band 3.0, `protocol.pick_right`):** today's hit rate is 59.16% RB
  (82,205 pairs), 58.15% WR (244,900), 59.92% TE (61,486). The nested path moves it by −0.18 to +0.05 points;
  the 11 passers by −0.06 to +0.00 points (z −0.9 to +0.3).
- **11 readings pass** the registered rule (sound path: pooled z ≥ −1, BOUND cell z ≥ −1, no second season below
  z −2, derived value off the grid edge and different from today's). List in T4.
- **What a pass means here:** the value is not harmful by the rule. It is not a measured improvement. On these
  numbers I would not spend a `FIELDS_VERSION` bump and a Blend rebuild on any of them alone.
- **The derived values move with the grid.** The rule reads the optimum or the plateau centre of a curve whose
  whole range is inside ±0.13%. After the registered extension (past an edge, then half steps):
  - `NTD_WINDOW` WR read 5 on the first grid and 16 on the extended one; TE read 6 (today's) and then 18.
  - `TREND_L3_WINDOW` RB read 4 and passed, then read 10 and does not pass.
  - `LONG_WINDOW` RB read 20 and passed, then read 18 and does not pass.
  - `USAGE_WINDOW` TE read 8, then 7.
  The final tables use the extended grids, as registered. The first-grid readings are listed here so nobody takes
  a final value as sharper than it is.
- **Season by season** (T2 table): 2026 is one column among six. One passer is remembered with a 2026 guard
  (`TREND_L3_WINDOW` WR, z −2.24) and one with a 2025 guard (`HIST_CAPS:miss` TE, z −2.33). No passer has two
  seasons below z −2.
- **The control scores exactly 0** in every table: today's value in every curve, and 2021 in every nested path
  (2021 is scored at today's value, as registered). The code asserts it.
- **Control MAE in these tables** weights the six seasons equally: RB 4.695, WR 4.695, TE 3.711. Task 1's table
  weighted rows: RB 4.677, WR 4.692, TE 3.700. Same rows, same predictions.

### How each thing was done

- **Walks.** 164 in all: the registered grids (53 Base, 56 proxy, the proxies walking today's value too), then
  41 Base and 14 proxy values added by the registered extension rule. About 85 seconds a walk alone.
- **Nested pick.** For each season 2022-26 the registered rule (plateau centre if half the grid or more is within
  1 SE of the best, else the optimum) is applied to the seasons before it. 2021 is scored at today's value.
- **Optimum and interval.** Pooled 2021-26, seasons equal. The interval is the 2.5th to 97.5th percentile of the
  optimum over 400 team-game bootstrap draws.
- **Primary.** `protocol.verdict(per_season, subset=BOUND cell, sound=..., registry_entry=Registry.entry(...))`.
  Every "passes" and "does not pass" below is that call's answer plus the two registered conditions (not an
  edge, differs from today's).
- **Pick-right.** One `protocol.pick_right` call per idea part and position, arms "nested" and "derived", pairs
  set once from the control's numbers.
- **Cells.** Games 1-4 means fewer than 4 games played this season before the row. Starters are the top 24 RB,
  36 WR, 12 TE of the week on the control's number.
- **Edges.** A window cannot go below 1, the missed-games cap is not read past 17, a years cap of 0 removes the
  input, and "no decay" is the end of the half-life scale. An optimum there cannot be extended; it is recorded
  "does not pass (grid edge)" with the words "natural bound".
- **Seeds.** No arm in this task refits trees or boosted models (ridge and median fits only), so every run is one
  deterministic run. The Blend primaries are registered with 3 seeds (`protocol.DEFAULT_SEEDS`); 0 were run.

## T2. Per idea and position

### Base ideas (the primary: Base MAE, nested path)

| Idea | Pos | Rows | Today | Nested picks 22→26 | Optimum [95%] | Plateau (within 1 SE) | Flat | Derived | Control MAE (seasons equal) | Nested path: MAE gain pooled (z) | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | BOUND cell (z, rows) | Pick-right close pairs: today → nested / derived (gain z) | Verdict (path) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L2_WINDOW | RB | 6,888 | 2 | 4, 2, 2, 2, 2 | 2 [1, 8] | 2–8 (2/7) | no | **2** | 4.695 | -0.05% (-1.7) | +0.00% (+0.0) | -0.31% (-1.7) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | -0.6, 2,887 | 59.16% → 59.16% (z -0.07) / 59.16% (z 0.0); 82,205 pairs | derived: today's value |
| L2_WINDOW | WR | 11,307 | 2 | 2, 2, 2, 2, 1 | 2 [1, 4] | 1–4 (3/7) | no | **2** | 4.695 | -0.01% (-0.5) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | -0.05% (-0.5) | +0.4, 4,806 | 58.15% → 58.13% (z -0.63) / 58.15% (z 0.0); 244,900 pairs | derived: today's value |
| L2_WINDOW | TE | 5,106 | 2 | 5, 2, 5, 4, 2 | 2 [1, 6] | 2–6 (3/7) | no | **2** | 3.711 | -0.07% (-1.7) | +0.00% (+0.0) | -0.16% (-0.7) | +0.00% (+0.0) | -0.04% (-0.3) | -0.24% (-2.7) | +0.00% (+0.0) | -0.5, 1,638 | 59.92% → 59.89% (z -0.36) / 59.92% (z 0.0); 61,486 pairs | derived: today's value |
| NTD_WINDOW | RB | 6,888 | 6 | 2, 4, 4, 4, 4 | 4 [2, 8] | 2–8 (4/15) | no | **4** | 4.695 | -0.04% (-0.6) | +0.00% (+0.0) | -0.18% (-0.8) | -0.02% (-0.1) | -0.16% (-1.0) | +0.11% (+1.0) | +0.01% (+0.0) | +0.1, 2,031 | 59.16% → 59.15% (z -0.04) / 59.17% (z 0.04); 82,205 pairs | passes (sound) |
| NTD_WINDOW | WR | 11,307 | 6 | 3, 16, 16, 12, 16 | 16 [2, 16] | 2–16 (5/15) | no | **16** | 4.695 | +0.00% (+0.1) | +0.00% (+0.0) | -0.02% (-0.5) | -0.00% (-0.0) | -0.01% (-0.1) | +0.01% (+0.2) | +0.03% (+0.4) | +0.2, 3,336 | 58.15% → 58.13% (z -0.39) / 58.11% (z -0.58); 244,900 pairs | passes (sound) |
| NTD_WINDOW | TE | 5,106 | 6 | 18, 8, 6, 16, 32 | 18 [2, 32] | 18–32 (5/15) | no | **18** | 3.711 | +0.01% (+0.3) | +0.00% (+0.0) | -0.08% (-0.4) | -0.00% (-0.0) | +0.00% (+0.0) | +0.07% (+0.7) | +0.09% (+0.7) | -0.5, 1,590 | 59.92% → 59.86% (z -0.79) / 59.94% (z 0.21); 61,486 pairs | passes (sound) |
| TD_WINDOW | RB | 6,888 | 8 | 11, 10, 10, 14, 14 | 14 [2, 24] | 2–24 (10/15) | yes | **10** | 4.695 | -0.07% (-1.2) | +0.00% (+0.0) | -0.09% (-0.7) | -0.04% (-0.5) | +0.01% (+0.1) | -0.05% (-0.3) | -0.26% (-1.0) | +0.2, 1,414 | 59.16% → 58.98% (z -1.33) / 59.03% (z -1.15); 82,205 pairs | does not pass |
| TD_WINDOW | WR | 11,307 | 8 | 16, 4, 24, 12, 12 | 2 [2, 48] | 2–48 (11/15) | yes | **12** | 4.695 | -0.02% (-1.1) | +0.00% (+0.0) | -0.04% (-0.8) | -0.05% (-0.4) | -0.06% (-1.0) | +0.02% (+1.4) | -0.01% (-0.5) | -1.1, 3,270 | 58.15% → 58.13% (z -0.41) / 58.14% (z -0.28); 244,900 pairs | does not pass |
| TD_WINDOW | TE | 5,106 | 8 | 2, 12, 11, 11, 10 | 2 [2, 48] | 2–48 (14/15) | yes | **10** | 3.711 | +0.01% (+0.2) | +0.00% (+0.0) | -0.05% (-0.3) | +0.04% (+0.8) | -0.01% (-0.2) | +0.10% (+1.5) | -0.05% (-0.7) | +1.4, 1,209 | 59.92% → 59.91% (z -0.11) / 59.89% (z -0.44); 61,486 pairs | passes (sound) |
| USAGE_WINDOW | RB | 6,888 | 6 | 2, 6, 3, 3, 3 | 2 [1, 9] | 1–9 (6/12) | yes | **3** | 4.695 | +0.00% (+0.0) | +0.00% (+0.0) | -0.03% (-0.7) | +0.00% (+0.0) | +0.01% (+0.5) | +0.02% (+0.6) | +0.00% (+0.0) | +1.0, 2,804 | 59.16% → 59.16% (z -0.1) / 59.16% (z 0.1); 82,205 pairs | passes (sound) |
| USAGE_WINDOW | WR | 11,307 | 6 | 5, 8, 8, 8, 8 | 10 [1, 16] | 2–12 (7/12) | yes | **8** | 4.695 | -0.01% (-0.4) | +0.00% (+0.0) | -0.04% (-0.8) | -0.04% (-0.6) | -0.03% (-0.3) | +0.09% (+1.3) | -0.04% (-0.7) | -0.6, 4,420 | 58.15% → 58.14% (z -0.29) / 58.12% (z -0.54); 244,900 pairs | passes (sound) |
| USAGE_WINDOW | TE | 5,106 | 6 | 1, 6, 6, 6, 7 | 12 [2, 16] | 2–12 (9/12) | yes | **7** | 3.711 | -0.01% (-0.5) | +0.00% (+0.0) | -0.05% (-0.5) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.2) | +0.4, 1,944 | 59.92% → 59.89% (z -0.85) / 59.91% (z -0.48); 61,486 pairs | passes (sound) |
| LONG_WINDOW | RB | 6,888 | 16 | 4, 18, 18, 18, 16 | 18 [4, 48] | 5–24 (7/16) | no | **18** | 4.695 | -0.06% (-1.6) | +0.00% (+0.0) | -0.40% (-1.8) | +0.08% (+1.0) | -0.07% (-1.0) | +0.00% (+0.0) | +0.00% (+0.0) | -1.8, 2,031 | 59.16% → 59.12% (z -0.52) / 59.17% (z 0.16); 82,205 pairs | does not pass |
| LONG_WINDOW | WR | 11,307 | 16 | 2, 12, 12, 12, 4 | 2 [2, 48] | 2–16 (10/16) | yes | **6** | 4.695 | -0.01% (-0.3) | +0.00% (+0.0) | -0.11% (-1.2) | +0.04% (+1.3) | +0.01% (+0.6) | +0.01% (+0.4) | +0.01% (+0.1) | -1.5, 3,336 | 58.15% → 58.16% (z 0.15) / 58.13% (z -0.56); 244,900 pairs | does not pass |
| LONG_WINDOW | TE | 5,106 | 16 | 10, 12, 12, 14, 24 | 24 [2, 48] | 4–48 (13/16) | yes | **16** | 3.711 | +0.00% (+0.0) | +0.00% (+0.0) | +0.04% (+0.5) | -0.07% (-0.8) | +0.02% (+0.3) | +0.03% (+0.6) | -0.02% (-0.3) | -0.6, 1,590 | 59.92% → 59.93% (z 0.17) / 59.92% (z 0.0); 61,486 pairs | derived: today's value |
| TREND_L3_WINDOW | RB | 6,888 | 3 | 9, 4, 4, 10, 10 | 10 [1, 10] | 1–10 (5/12) | no | **10** | 4.695 | -0.06% (-1.0) | +0.00% (+0.0) | -0.23% (-1.3) | +0.19% (+1.0) | -0.25% (-2.3) | -0.04% (-0.2) | -0.05% (-0.3) | -1.2, 5,279 | 59.16% → 59.13% (z -0.19) / 59.23% (z 0.47); 82,205 pairs | does not pass |
| TREND_L3_WINDOW | WR | 11,307 | 3 | 3, 1, 1, 1, 4 | 1 [1, 16] | 1–16 (7/12) | yes | **4** | 4.695 | -0.04% (-0.6) | +0.00% (+0.0) | +0.00% (+0.0) | -0.01% (-0.1) | +0.04% (+0.2) | -0.03% (-0.2) | -0.22% (-2.2) | -0.6, 8,704 | 58.15% → 58.13% (z -0.27) / 58.15% (z -0.02); 244,900 pairs | passes (sound); guard 2026 |
| TREND_L3_WINDOW | TE | 5,106 | 3 | 5, 1, 1, 1, 1 | 1 [1, 10] | 1–1 (1/12) | no | **1** (edge) | 3.711 | +0.01% (+0.5) | +0.00% (+0.0) | -0.02% (-0.4) | -0.03% (-0.4) | +0.12% (+1.4) | -0.01% (-0.1) | +0.02% (+0.2) | +0.5, 3,873 | 59.92% → 59.97% (z 0.55) / 60.02% (z 0.86); 61,486 pairs | does not pass (grid edge) |
| HIST_CAPS:miss | RB | 6,888 | 8 | 10, 8, 8, 10, 10 | 8 [2, 17] | 8–17 (4/10) | no | **8** | 4.695 | -0.00% (-2.4) | +0.00% (+0.0) | -0.01% (-2.3) | +0.00% (+0.0) | +0.00% (+0.0) | -0.00% (-1.5) | -0.00% (-0.4) | +0.7, 371 | 59.16% → 59.15% (z -0.52) / 59.16% (z 0.0); 82,205 pairs | derived: today's value |
| HIST_CAPS:miss | WR | 11,307 | 8 | 9, 8, 9, 9, 9 | 9 [2, 17] | 2–9 (3/10) | no | **9** | 4.695 | +0.00% (+0.3) | +0.00% (+0.0) | -0.00% (-0.7) | +0.00% (+0.0) | +0.00% (+1.3) | -0.00% (-0.1) | -0.00% (-1.1) | +0.7, 525 | 58.15% → 58.15% (z 0.34) / 58.15% (z 0.5); 244,900 pairs | passes (sound) |
| HIST_CAPS:miss | TE | 5,106 | 8 | 3, 3, 3, 3, 3 | 3 [2, 9] | 3–3 (1/10) | no | **3** | 3.711 | +0.00% (+0.3) | +0.00% (+0.0) | +0.02% (+0.9) | +0.00% (+0.0) | +0.01% (+0.7) | -0.01% (-2.3) | -0.00% (-0.6) | +2.3, 310 | 59.92% → 59.92% (z 0.18) / 59.94% (z 0.57); 61,486 pairs | passes (sound); guard 2025 |
| HIST_CAPS:yrs | RB | 6,888 | 12 | 4, 4, 8, 8, 6 | 6 [0, 14] | 3–20 (12/15) | yes | **9** | 4.695 | +0.00% (+0.1) | +0.00% (+0.0) | +0.08% (+0.8) | -0.07% (-1.2) | +0.01% (+0.9) | +0.00% (+0.6) | -0.02% (-1.2) | -0.5, 1,977 | 59.16% → 59.16% (z -0.06) / 59.13% (z -0.98); 82,205 pairs | passes (sound) |
| HIST_CAPS:yrs | WR | 11,307 | 12 | 0, 0, 0, 0, 0 | 0 [0, 6] | 0–4 (3/15) | no | **0** (edge) | 4.695 | +0.01% (+1.4) | +0.00% (+0.0) | +0.01% (+0.7) | +0.01% (+0.5) | +0.02% (+0.8) | +0.02% (+0.8) | +0.02% (+0.5) | +0.1, 3,792 | 58.15% → 58.17% (z 0.66) / 58.18% (z 0.66); 244,900 pairs | does not pass (grid edge) |
| HIST_CAPS:yrs | TE | 5,106 | 12 | 8, 8, 8, 8, 8 | 4 [0, 14] | 0–20 (15/15) | yes | **8** | 3.711 | -0.00% (-0.4) | +0.00% (+0.0) | -0.01% (-0.9) | +0.00% (+0.0) | -0.00% (-0.2) | +0.00% (+0.5) | +0.00% (+0.4) | -1.4, 1,925 | 59.92% → 59.91% (z -0.53) / 59.91% (z -0.25); 61,486 pairs | does not pass |

### Proxy diagnostics (Base + the columns; never adopts)

| Idea | Pos | Rows | Today | Nested picks 22→26 | Optimum [95%] | Plateau (within 1 SE) | Flat | Derived | Control MAE (seasons equal) | Nested path: MAE gain pooled (z) | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | BOUND cell (z, rows) | Pick-right close pairs: today → nested / derived (gain z) | Verdict (path) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FORM_HL | RB | 6,888 | 1 | 4, 1.5, 3, 3, 4 | no decay [0.125, no decay] | 0.125–no decay (11/12) | yes | **2** | 4.701 | -0.01% (-0.2) | +0.00% (+0.0) | +0.02% (+0.1) | +0.07% (+1.8) | -0.08% (-1.1) | +0.04% (+0.5) | -0.10% (-0.8) | -0.5, 2,031 | 58.91% → 59.01% (z 0.99) / 58.95% (z 0.38); 81,697 pairs | proxy (never adopts) |
| FORM_HL | WR | 11,307 | 1 | 4, 3, 2, 1.5, 1.5 | 0.25 [0.125, 8] | 0.125–8 (11/12) | yes | **1.5** | 4.693 | +0.01% (+0.5) | +0.00% (+0.0) | +0.15% (+1.2) | -0.04% (-0.6) | -0.02% (-0.4) | -0.02% (-0.5) | +0.01% (+0.2) | +0.5, 3,336 | 58.18% → 58.16% (z -0.36) / 58.17% (z -0.13); 244,856 pairs | proxy (never adopts) |
| FORM_HL | TE | 5,106 | 1 | no decay, no decay, no decay, no decay, no decay | no decay [0.125, no decay] | no decay–no decay (1/12) | no | **no decay** (edge) | 3.719 | +0.12% (+1.8) | +0.00% (+0.0) | +0.21% (+0.8) | +0.20% (+1.0) | -0.05% (-0.6) | +0.36% (+2.2) | -0.00% (-0.0) | +0.9, 1,590 | 59.83% → 59.85% (z 0.17) / 59.85% (z 0.18); 60,865 pairs | proxy (never adopts) |
| VET_YEARS | WR | 11,307 | 6 | 7, 6, 8, 8, 8 | 5 [4, 8] | 4–8 (4/9) | no | **5** | 4.694 | -0.02% (-0.7) | +0.00% (+0.0) | -0.07% (-0.7) | +0.00% (+0.0) | +0.11% (+0.9) | -0.12% (-1.2) | -0.07% (-0.7) | -0.8, 3,792 | 58.16% → 58.16% (z -0.07) / 58.22% (z 0.88); 245,541 pairs | proxy (never adopts) |
| FSG_FORM_WINDOWS:l2 | RB | 6,888 | 2 | 12, 10, 10, 10, 10 | 8 [2, 32] | 4–32 (7/12) | yes | **12** | 4.697 | -0.03% (-1.0) | +0.00% (+0.0) | -0.16% (-1.1) | -0.02% (-0.2) | -0.02% (-0.2) | -0.00% (-0.1) | -0.01% (-0.1) | -1.3, 2,887 | 58.99% → 59.11% (z 1.33) / 59.01% (z 0.18); 82,136 pairs | proxy (never adopts) |
| FSG_FORM_WINDOWS:l2 | WR | 11,307 | 2 | 4, 3, 3, 6, 6 | 3 [1, 8] | 1–8 (6/12) | yes | **4** | 4.693 | -0.04% (-1.0) | +0.00% (+0.0) | +0.05% (+0.4) | -0.02% (-0.2) | -0.09% (-1.6) | +0.06% (+0.6) | -0.21% (-2.1) | +0.7, 4,806 | 58.12% → 58.08% (z -0.61) / 58.17% (z 0.69); 245,263 pairs | proxy (never adopts) |
| FSG_FORM_WINDOWS:l2 | TE | 5,106 | 2 | 16, 24, 32, 32, 32 | 32 [4, 32] | 16–32 (3/12) | no | **32** (edge) | 3.711 | +0.03% (+0.7) | +0.00% (+0.0) | -0.06% (-0.7) | -0.02% (-0.1) | +0.05% (+0.4) | +0.10% (+0.9) | +0.12% (+0.8) | -0.2, 1,638 | 59.83% → 59.90% (z 0.69) / 59.95% (z 1.02); 61,605 pairs | proxy (never adopts) |
| FSG_FORM_WINDOWS:hot | RB | 6,888 | 3 | 5, 5, 3, 5, 5 | 5 [1, 12] | 1–10 (8/9) | yes | **5** | 4.695 | -0.01% (-0.6) | +0.00% (+0.0) | -0.07% (-0.8) | -0.05% (-0.9) | +0.00% (+0.0) | +0.06% (+1.3) | -0.01% (-0.5) | +0.6, 1,907 | 59.01% → 59.06% (z 0.78) / 59.06% (z 0.68); 82,227 pairs | proxy (never adopts) |
| FSG_FORM_WINDOWS:hot | WR | 11,307 | 3 | 5, 4, 5, 5, 5 | 12 [1, 12] | 1–12 (9/9) | yes | **5** | 4.696 | +0.01% (+0.9) | +0.00% (+0.0) | +0.01% (+0.2) | -0.01% (-0.2) | +0.02% (+0.5) | +0.02% (+1.1) | +0.02% (+0.6) | +0.5, 2,933 | 58.09% → 58.15% (z 1.52) / 58.12% (z 0.58); 245,010 pairs | proxy (never adopts) |
| FSG_FORM_WINDOWS:hot | TE | 5,106 | 3 | 2, 2, 2, 8, 2 | 2 [2, 12] | 2–12 (5/9) | yes | **6** | 3.711 | -0.04% (-1.9) | +0.00% (+0.0) | -0.09% (-1.8) | -0.01% (-0.3) | +0.03% (+0.7) | -0.07% (-1.2) | -0.09% (-1.4) | -0.6, 1,093 | 59.92% → 59.85% (z -1.02) / 59.90% (z -0.25); 61,352 pairs | proxy (never adopts) |
| LEVEL_SHAPES:l4 | RB | 6,888 | 4 | 5, 5, 6, 6, 5 | 12 [2, 12] | 2–12 (6/9) | yes | **6** | 4.698 | -0.03% (-1.2) | +0.00% (+0.0) | -0.10% (-0.8) | -0.03% (-0.6) | +0.01% (+0.2) | -0.01% (-0.2) | -0.07% (-1.8) | +1.6, 2,031 | 59.05% → 59.04% (z -0.08) / 59.04% (z -0.09); 82,180 pairs | proxy (never adopts) |
| LEVEL_SHAPES:l4 | WR | 11,307 | 4 | 8, 8, 6, 5, 5 | 16 [2, 16] | 2–16 (7/9) | yes | **5** | 4.695 | -0.01% (-0.4) | +0.00% (+0.0) | -0.06% (-0.9) | -0.00% (-0.1) | -0.03% (-0.7) | +0.02% (+0.5) | +0.03% (+0.9) | -0.9, 3,336 | 58.10% → 58.09% (z -0.34) / 58.08% (z -0.32); 244,728 pairs | proxy (never adopts) |
| LEVEL_SHAPES:l4 | TE | 5,106 | 4 | 16, 8, 3, 3, 8 | 8 [3, 16] | 3–16 (5/9) | yes | **8** | 3.713 | +0.02% (+0.4) | +0.00% (+0.0) | -0.18% (-1.5) | +0.05% (+0.6) | -0.02% (-0.2) | +0.01% (+0.1) | +0.22% (+1.4) | -0.2, 1,590 | 60.03% → 59.97% (z -0.56) / 59.97% (z -0.5); 61,523 pairs | proxy (never adopts) |
| LEVEL_SHAPES:r40 | RB | 6,888 | 40 | 40, 32, 16, 8, 32 | 8 [8, 64] | 8–96 (7/9) | yes | **40** | 4.696 | -0.01% (-0.2) | +0.00% (+0.0) | +0.00% (+0.0) | +0.01% (+0.3) | +0.02% (+0.2) | -0.09% (-0.7) | +0.03% (+0.9) | -0.2, 3,804 | 59.02% → 59.04% (z 0.27) / 59.02% (z 0.0); 82,065 pairs | proxy (never adopts) |
| LEVEL_SHAPES:r40 | WR | 11,307 | 40 | 32, 48, 32, 40, 32 | 16 [8, 96] | 12–96 (7/9) | yes | **40** | 4.696 | -0.00% (-0.7) | +0.00% (+0.0) | -0.02% (-0.7) | -0.00% (-0.3) | -0.00% (-0.0) | +0.00% (+0.0) | -0.00% (-0.2) | -1.1, 6,450 | 58.14% → 58.14% (z 0.16) / 58.14% (z 0.0); 244,983 pairs | proxy (never adopts) |
| LEVEL_SHAPES:r40 | TE | 5,106 | 40 | 32, 32, 32, 32, 32 | 32 [8, 48] | 8–48 (6/9) | yes | **32** | 3.710 | +0.01% (+0.8) | +0.00% (+0.0) | +0.01% (+0.6) | -0.02% (-0.2) | +0.00% (+0.0) | +0.06% (+1.5) | +0.02% (+0.5) | +0.8, 3,313 | 59.92% → 59.88% (z -0.85) / 59.88% (z -0.85); 61,453 pairs | proxy (never adopts) |
| BLEND_WEATHER_CUTS:w15 | RB | 6,888 | 15 | 8, 12, 15, 15, 12 | 8 [6, 25] | 5–25 (10/10) | yes | **12** | 4.694 | -0.01% (-0.4) | +0.00% (+0.0) | -0.03% (-0.3) | -0.02% (-0.3) | +0.00% (+0.0) | +0.00% (+0.0) | -0.00% (-0.2) | –, 397 | 59.16% → 59.11% (z -0.93) / 59.09% (z -0.91); 82,249 pairs | proxy (never adopts) |
| BLEND_WEATHER_CUTS:w15 | WR | 11,307 | 15 | 8, 12, 12, 12, 12 | 12 [5, 22] | 6–15 (4/10) | no | **12** | 4.694 | -0.01% (-0.1) | +0.00% (+0.0) | -0.14% (-0.6) | +0.00% (+0.0) | +0.06% (+1.1) | +0.06% (+0.5) | -0.00% (-0.0) | –, 637 | 58.15% → 58.09% (z -1.16) / 58.09% (z -1.01); 244,729 pairs | proxy (never adopts) |
| BLEND_WEATHER_CUTS:w15 | TE | 5,106 | 15 | 12, 12, 12, 12, 12 | 18 [6, 22] | 5–22 (9/10) | yes | **12** | 3.710 | -0.04% (-0.6) | +0.00% (+0.0) | +0.15% (+0.8) | +0.00% (+0.0) | -0.15% (-0.8) | -0.23% (-1.8) | +0.00% (+0.0) | –, 285 | 59.91% → 59.84% (z -0.64) / 59.86% (z -0.4); 61,329 pairs | proxy (never adopts) |

### Curves (every grid value run; pooled 2021-26 against today's value, + = better; today's is exactly 0)

- `L2_WINDOW` RB: 1: -0.07% (z -1.2); 2: +0.00% (z +0.0); 3: -0.07% (z -1.3); 4: -0.06% (z -1.0); 5: -0.08% (z -1.2); 6: -0.09% (z -1.5); 8: -0.05% (z -0.8)
- `L2_WINDOW` WR: 1: -0.00% (z -0.0); 2: +0.00% (z +0.0); 3: -0.05% (z -1.2); 4: -0.03% (z -0.7); 5: -0.05% (z -1.1); 6: -0.06% (z -1.3); 8: -0.07% (z -1.4)
- `L2_WINDOW` TE: 1: -0.07% (z -1.3); 2: +0.00% (z +0.0); 3: -0.07% (z -1.7); 4: -0.08% (z -1.5); 5: -0.03% (z -0.6); 6: -0.05% (z -0.8); 8: -0.12% (z -1.6)
- `NTD_WINDOW` RB: 2: -0.04% (z -0.5); 3: -0.11% (z -1.5); 4: +0.03% (z +0.4); 5: -0.05% (z -0.9); 6: +0.00% (z +0.0); 8: -0.01% (z -0.2); 10: -0.10% (z -1.3); 12: -0.13% (z -1.7); 14: -0.12% (z -1.5); 16: -0.12% (z -1.6); 18: -0.12% (z -1.6); 20: -0.14% (z -1.8); 22: -0.14% (z -1.8); 24: -0.14% (z -1.8); 32: -0.14% (z -1.6)
- `NTD_WINDOW` WR: 2: +0.02% (z +0.7); 3: +0.00% (z +0.1); 4: +0.02% (z +1.4); 5: +0.02% (z +1.3); 6: +0.00% (z +0.0); 8: +0.00% (z +0.0); 10: -0.01% (z -0.5); 12: -0.00% (z -0.1); 14: -0.00% (z -0.1); 16: +0.03% (z +1.0); 18: +0.01% (z +0.3); 20: -0.00% (z -0.0); 22: -0.01% (z -0.4); 24: -0.01% (z -0.5); 32: -0.01% (z -0.4)
- `NTD_WINDOW` TE: 2: +0.01% (z +0.3); 3: +0.00% (z +0.1); 4: -0.03% (z -1.0); 5: -0.01% (z -0.3); 6: +0.00% (z +0.0); 8: -0.03% (z -1.2); 10: -0.02% (z -0.5); 12: -0.01% (z -0.3); 14: -0.02% (z -0.4); 16: +0.03% (z +0.4); 18: +0.10% (z +1.5); 20: +0.08% (z +1.4); 22: +0.08% (z +1.3); 24: +0.07% (z +1.3); 32: +0.07% (z +1.3)
- `TD_WINDOW` RB: 1: -0.13% (z -1.7); 2: -0.06% (z -0.8); 3: -0.06% (z -0.7); 4: -0.09% (z -1.2); 6: -0.03% (z -0.4); 8: +0.00% (z +0.0); 9: -0.04% (z -1.0); 10: -0.05% (z -0.9); 11: -0.06% (z -1.0); 12: -0.03% (z -0.5); 14: +0.00% (z +0.0); 16: -0.03% (z -0.4); 24: -0.06% (z -0.7); 32: -0.11% (z -1.5); 48: -0.11% (z -1.5)
- `TD_WINDOW` WR: 1: -0.00% (z -0.2); 2: +0.04% (z +1.1); 3: +0.02% (z +0.6); 4: +0.02% (z +0.7); 6: +0.02% (z +0.8); 8: +0.00% (z +0.0); 9: -0.01% (z -0.7); 10: -0.00% (z -0.2); 11: +0.00% (z +0.3); 12: +0.00% (z +0.1); 14: +0.01% (z +0.5); 16: +0.01% (z +0.5); 24: +0.02% (z +0.7); 32: +0.02% (z +0.8); 48: +0.02% (z +0.9)
- `TD_WINDOW` TE: 1: -0.04% (z -0.9); 2: +0.04% (z +0.7); 3: -0.01% (z -0.1); 4: -0.01% (z -0.2); 6: +0.03% (z +0.8); 8: +0.00% (z +0.0); 9: -0.01% (z -0.8); 10: -0.01% (z -0.2); 11: +0.01% (z +0.3); 12: +0.01% (z +0.2); 14: +0.02% (z +0.4); 16: +0.01% (z +0.2); 24: +0.03% (z +0.6); 32: +0.01% (z +0.3); 48: +0.01% (z +0.2)
- `USAGE_WINDOW` RB: 1: +0.02% (z +0.6); 2: +0.02% (z +1.2); 3: +0.02% (z +1.4); 4: +0.01% (z +1.0); 5: +0.01% (z +1.1); 6: +0.00% (z +0.0); 7: +0.00% (z +0.1); 8: +0.00% (z +0.3); 9: +0.01% (z +1.0); 10: +0.00% (z +0.4); 12: +0.00% (z +0.1); 16: +0.00% (z +0.2)
- `USAGE_WINDOW` WR: 1: -0.07% (z -1.0); 2: -0.03% (z -0.6); 3: -0.06% (z -1.3); 4: -0.01% (z -0.3); 5: -0.02% (z -0.6); 6: +0.00% (z +0.0); 7: -0.02% (z -0.7); 8: +0.02% (z +0.7); 9: +0.02% (z +0.5); 10: +0.02% (z +0.7); 12: +0.01% (z +0.4); 16: +0.01% (z +0.2)
- `USAGE_WINDOW` TE: 1: -0.05% (z -1.4); 2: -0.02% (z -0.7); 3: -0.03% (z -1.1); 4: -0.01% (z -0.8); 5: -0.01% (z -0.8); 6: +0.00% (z +0.0); 7: -0.00% (z -0.6); 8: -0.00% (z -0.1); 9: +0.00% (z +0.4); 10: +0.00% (z +0.3); 12: +0.01% (z +0.5); 16: +0.00% (z +0.3)
- `LONG_WINDOW` RB: 2: -0.23% (z -1.8); 3: -0.17% (z -1.4); 4: -0.09% (z -0.9); 5: -0.02% (z -0.2); 6: -0.03% (z -0.3); 8: -0.05% (z -0.8); 10: -0.06% (z -0.9); 12: -0.00% (z -0.1); 14: -0.00% (z -0.0); 16: +0.00% (z +0.0); 18: +0.05% (z +1.5); 20: +0.04% (z +1.1); 22: +0.03% (z +0.7); 24: +0.03% (z +0.6); 32: -0.04% (z -0.6); 48: -0.01% (z -0.2)
- `LONG_WINDOW` WR: 2: +0.03% (z +1.0); 3: +0.03% (z +0.9); 4: +0.03% (z +1.1); 5: +0.01% (z +0.4); 6: +0.01% (z +0.3); 8: +0.01% (z +0.6); 10: +0.01% (z +0.3); 12: -0.00% (z -0.0); 14: +0.00% (z +0.0); 16: +0.00% (z +0.0); 18: -0.00% (z -0.2); 20: -0.00% (z -0.3); 22: -0.01% (z -0.4); 24: -0.01% (z -0.5); 32: -0.00% (z -0.3); 48: +0.00% (z +0.0)
- `LONG_WINDOW` TE: 2: -0.14% (z -1.2); 3: -0.09% (z -1.0); 4: -0.07% (z -0.9); 5: -0.08% (z -1.1); 6: -0.04% (z -0.7); 8: -0.01% (z -0.2); 10: -0.02% (z -0.4); 12: -0.01% (z -0.3); 14: +0.01% (z +0.5); 16: +0.00% (z +0.0); 18: -0.01% (z -0.4); 20: -0.01% (z -0.4); 22: +0.00% (z +0.1); 24: +0.01% (z +0.3); 32: -0.00% (z -0.0); 48: +0.00% (z +0.0)
- `FORM_HL` RB: 0.125: +0.04% (z +0.5); 0.25: +0.01% (z +0.1); 0.5: +0.01% (z +0.2); 0.75: +0.01% (z +0.5); 1: +0.00% (z +0.0); 1.5: +0.01% (z +0.4); 2: +0.03% (z +0.7); 3: +0.04% (z +0.8); 4: +0.05% (z +1.0); 6: +0.07% (z +1.1); 8: +0.07% (z +1.1); no decay: +0.08% (z +1.0)
- `FORM_HL` WR: 0.125: +0.01% (z +0.2); 0.25: +0.01% (z +0.4); 0.5: +0.00% (z +0.0); 0.75: -0.01% (z -0.5); 1: +0.00% (z +0.0); 1.5: +0.01% (z +0.5); 2: +0.01% (z +0.2); 3: -0.00% (z -0.0); 4: -0.01% (z -0.2); 6: -0.01% (z -0.3); 8: -0.02% (z -0.4); no decay: -0.05% (z -0.9)
- `FORM_HL` TE: 0.125: +0.04% (z +0.5); 0.25: -0.02% (z -0.3); 0.5: -0.04% (z -1.1); 0.75: -0.02% (z -0.9); 1: +0.00% (z +0.0); 1.5: +0.02% (z +0.5); 2: +0.02% (z +0.4); 3: +0.04% (z +0.6); 4: +0.08% (z +1.0); 6: +0.12% (z +1.3); 8: +0.14% (z +1.5); no decay: +0.21% (z +2.1)
- `VET_YEARS` WR: 3: -0.05% (z -1.0); 4: +0.02% (z +0.3); 5: +0.03% (z +0.7); 6: +0.00% (z +0.0); 7: -0.03% (z -0.7); 8: +0.02% (z +0.3); 9: -0.05% (z -0.8); 10: -0.05% (z -0.8); 12: -0.08% (z -1.3)
- `TREND_L3_WINDOW` RB: 1: +0.01% (z +0.2); 2: -0.02% (z -0.5); 3: +0.00% (z +0.0); 4: +0.02% (z +0.3); 5: -0.12% (z -2.4); 6: -0.03% (z -0.5); 8: -0.06% (z -0.8); 9: +0.02% (z +0.3); 10: +0.06% (z +0.8); 11: -0.02% (z -0.3); 12: -0.06% (z -1.0); 16: -0.01% (z -0.3)
- `TREND_L3_WINDOW` WR: 1: +0.03% (z +0.4); 2: -0.01% (z -0.2); 3: +0.00% (z +0.0); 4: -0.03% (z -0.6); 5: -0.05% (z -0.6); 6: -0.05% (z -0.6); 8: +0.00% (z +0.0); 9: -0.04% (z -0.4); 10: -0.07% (z -0.8); 11: -0.07% (z -0.8); 12: -0.08% (z -1.0); 16: +0.01% (z +0.2)
- `TREND_L3_WINDOW` TE: 1: +0.09% (z +2.0); 2: +0.01% (z +0.3); 3: +0.00% (z +0.0); 4: +0.01% (z +0.3); 5: -0.02% (z -0.8); 6: +0.02% (z +0.5); 8: -0.02% (z -0.5); 9: -0.01% (z -0.3); 10: +0.00% (z +0.0); 11: -0.02% (z -0.5); 12: -0.02% (z -0.5); 16: -0.00% (z -0.1)
- `HIST_CAPS:miss` RB: 2: -0.01% (z -1.5); 3: -0.01% (z -1.2); 4: -0.00% (z -1.0); 6: -0.01% (z -2.3); 8: +0.00% (z +0.0); 9: -0.00% (z -0.7); 10: -0.00% (z -1.0); 11: -0.00% (z -1.0); 12: -0.00% (z -1.0); 17: -0.00% (z -0.8)
- `HIST_CAPS:miss` WR: 2: -0.00% (z -0.8); 3: -0.01% (z -1.4); 4: -0.01% (z -1.9); 6: -0.00% (z -1.5); 8: +0.00% (z +0.0); 9: +0.00% (z +0.5); 10: -0.00% (z -0.9); 11: -0.00% (z -0.8); 12: -0.00% (z -0.7); 17: -0.00% (z -0.8)
- `HIST_CAPS:miss` TE: 2: +0.00% (z +0.6); 3: +0.01% (z +1.7); 4: +0.01% (z +1.4); 6: +0.00% (z +0.9); 8: +0.00% (z +0.0); 9: -0.00% (z -1.0); 10: -0.00% (z -1.3); 11: -0.00% (z -1.0); 12: -0.00% (z -1.0); 17: -0.00% (z -0.9)
- `HIST_CAPS:yrs` RB: 0: -0.02% (z -0.9); 1: -0.02% (z -0.9); 2: -0.04% (z -1.2); 3: -0.01% (z -0.2); 4: +0.01% (z +0.3); 6: +0.01% (z +0.6); 7: +0.01% (z +0.7); 8: +0.00% (z +0.4); 9: -0.00% (z -0.0); 10: -0.00% (z -0.2); 11: +0.00% (z +0.4); 12: +0.00% (z +0.0); 14: -0.00% (z -0.9); 16: -0.00% (z -1.0); 20: -0.00% (z -1.0)
- `HIST_CAPS:yrs` WR: 0: +0.03% (z +1.9); 1: +0.03% (z +1.9); 2: +0.01% (z +0.9); 3: +0.01% (z +0.8); 4: +0.01% (z +1.0); 6: +0.01% (z +1.1); 7: +0.01% (z +1.0); 8: +0.00% (z +0.8); 9: +0.00% (z +0.6); 10: +0.00% (z +0.6); 11: +0.00% (z +0.3); 12: +0.00% (z +0.0); 14: -0.00% (z -0.5); 16: -0.00% (z -0.4); 20: -0.00% (z -0.4)
- `HIST_CAPS:yrs` TE: 0: +0.01% (z +0.2); 1: +0.01% (z +0.2); 2: +0.00% (z +0.0); 3: +0.01% (z +0.2); 4: +0.02% (z +0.5); 6: +0.01% (z +0.2); 7: +0.00% (z +0.2); 8: +0.00% (z +0.4); 9: +0.00% (z +0.4); 10: +0.00% (z +0.4); 11: +0.00% (z +0.6); 12: +0.00% (z +0.0); 14: -0.00% (z -1.2); 16: -0.01% (z -0.9); 20: -0.01% (z -0.8)
- `FSG_FORM_WINDOWS:l2` RB: 1: -0.05% (z -0.9); 2: +0.00% (z +0.0); 3: -0.06% (z -1.2); 4: +0.02% (z +0.3); 5: -0.02% (z -0.3); 6: -0.02% (z -0.4); 8: +0.07% (z +1.1); 10: +0.04% (z +0.6); 12: +0.01% (z +0.1); 16: +0.02% (z +0.4); 24: +0.02% (z +0.4); 32: +0.02% (z +0.3)
- `FSG_FORM_WINDOWS:l2` WR: 1: -0.01% (z -0.2); 2: +0.00% (z +0.0); 3: +0.04% (z +1.0); 4: +0.02% (z +0.4); 5: -0.00% (z -0.1); 6: +0.03% (z +0.5); 8: -0.02% (z -0.3); 10: -0.05% (z -0.9); 12: -0.06% (z -1.1); 16: -0.02% (z -0.4); 24: -0.06% (z -1.6); 32: -0.06% (z -1.6)
- `FSG_FORM_WINDOWS:l2` TE: 1: -0.11% (z -1.7); 2: +0.00% (z +0.0); 3: -0.01% (z -0.2); 4: +0.03% (z +0.6); 5: +0.00% (z +0.0); 6: +0.00% (z +0.1); 8: -0.15% (z -1.8); 10: -0.01% (z -0.2); 12: -0.10% (z -1.2); 16: +0.08% (z +1.4); 24: +0.09% (z +1.5); 32: +0.11% (z +1.7)
- `FSG_FORM_WINDOWS:hot` RB: 1: -0.02% (z -0.5); 2: -0.01% (z -0.6); 3: +0.00% (z +0.0); 4: -0.01% (z -0.5); 5: +0.00% (z +0.1); 6: -0.01% (z -0.4); 8: -0.01% (z -0.2); 10: -0.02% (z -0.7); 12: -0.03% (z -0.8)
- `FSG_FORM_WINDOWS:hot` WR: 1: +0.01% (z +0.4); 2: -0.00% (z -0.2); 3: +0.00% (z +0.0); 4: +0.01% (z +0.5); 5: +0.00% (z +0.2); 6: +0.01% (z +0.7); 8: +0.01% (z +0.6); 10: +0.02% (z +0.6); 12: +0.02% (z +0.9)
- `FSG_FORM_WINDOWS:hot` TE: 1: -0.04% (z -1.1); 2: +0.01% (z +0.5); 3: +0.00% (z +0.0); 4: -0.01% (z -0.7); 5: -0.03% (z -1.3); 6: +0.00% (z +0.1); 8: +0.01% (z +0.3); 10: -0.02% (z -0.6); 12: -0.02% (z -0.5)
- `LEVEL_SHAPES:l4` RB: 2: +0.00% (z +0.1); 3: -0.04% (z -1.2); 4: +0.00% (z +0.0); 5: -0.01% (z -0.4); 6: -0.00% (z -0.1); 8: -0.02% (z -0.5); 10: +0.02% (z +0.5); 12: +0.03% (z +0.6); 16: -0.08% (z -1.4)
- `LEVEL_SHAPES:l4` WR: 2: -0.01% (z -0.2); 3: +0.00% (z +0.2); 4: +0.00% (z +0.0); 5: -0.01% (z -0.4); 6: -0.00% (z -0.2); 8: -0.00% (z -0.1); 10: -0.01% (z -0.5); 12: -0.02% (z -0.7); 16: +0.01% (z +0.2)
- `LEVEL_SHAPES:l4` TE: 2: +0.01% (z +0.1); 3: +0.07% (z +1.4); 4: +0.00% (z +0.0); 5: +0.06% (z +1.5); 6: +0.05% (z +1.1); 8: +0.12% (z +2.1); 10: +0.11% (z +1.8); 12: +0.06% (z +1.0); 16: +0.08% (z +1.4)
- `LEVEL_SHAPES:r40` RB: 8: +0.05% (z +0.8); 12: -0.02% (z -0.4); 16: +0.00% (z +0.0); 24: +0.02% (z +0.6); 32: -0.00% (z -0.0); 40: +0.00% (z +0.0); 48: +0.00% (z +0.1); 64: +0.00% (z +0.3); 96: +0.00% (z +0.0)
- `LEVEL_SHAPES:r40` WR: 8: -0.00% (z -0.1); 12: +0.01% (z +0.2); 16: +0.03% (z +1.0); 24: +0.00% (z +0.1); 32: +0.00% (z +0.1); 40: +0.00% (z +0.0); 48: -0.00% (z -0.2); 64: -0.00% (z -0.1); 96: +0.00% (z +0.1)
- `LEVEL_SHAPES:r40` TE: 8: -0.04% (z -0.7); 12: -0.05% (z -1.0); 16: -0.01% (z -0.3); 24: -0.01% (z -0.2); 32: +0.01% (z +0.8); 40: +0.00% (z +0.0); 48: -0.01% (z -0.6); 64: -0.02% (z -1.6); 96: -0.02% (z -1.6)
- `BLEND_WEATHER_CUTS:w15` RB: 5: -0.02% (z -0.6); 6: -0.02% (z -0.5); 8: +0.00% (z +0.0); 10: -0.02% (z -0.4); 12: +0.00% (z +0.0); 15: +0.00% (z +0.0); 18: -0.02% (z -0.6); 20: -0.02% (z -0.5); 22: -0.01% (z -0.2); 25: -0.01% (z -0.2)
- `BLEND_WEATHER_CUTS:w15` WR: 5: -0.04% (z -0.7); 6: -0.04% (z -0.6); 8: -0.04% (z -0.5); 10: -0.02% (z -0.5); 12: +0.02% (z +0.6); 15: +0.00% (z +0.0); 18: -0.04% (z -1.4); 20: -0.04% (z -1.5); 22: -0.04% (z -1.2); 25: -0.04% (z -1.1)
- `BLEND_WEATHER_CUTS:w15` TE: 5: -0.05% (z -0.5); 6: -0.03% (z -0.3); 8: -0.00% (z -0.0); 10: -0.06% (z -0.7); 12: -0.01% (z -0.1); 15: +0.00% (z +0.0); 18: +0.03% (z +0.5); 20: +0.01% (z +0.2); 22: +0.00% (z +0.0); 25: -0.05% (z -0.6)

### Pick-right by season (close pairs from the control, band 3.0; hit rate today → nested path, gain z)

| Idea | Pos | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| L2_WINDOW | RB | 58.59% → 58.59% (z 0.0) | 60.04% → 60.02% (z -0.1) | 59.68% → 59.68% (z 0.0) | 59.02% → 59.02% (z 0.0) | 59.19% → 59.19% (z 0.0) | 57.70% → 57.70% (z 0.0) |
| L2_WINDOW | WR | 57.37% → 57.37% (z 0.0) | 58.20% → 58.20% (z 0.0) | 58.72% → 58.72% (z 0.0) | 58.82% → 58.82% (z 0.0) | 57.62% → 57.62% (z 0.0) | 58.14% → 58.02% (z -0.6) |
| L2_WINDOW | TE | 59.56% → 59.56% (z 0.0) | 60.15% → 60.22% (z 0.2) | 60.17% → 60.17% (z 0.0) | 60.64% → 60.61% (z -0.1) | 59.61% → 59.38% (z -1.1) | 59.18% → 59.18% (z 0.0) |
| NTD_WINDOW | RB | 58.59% → 58.59% (z 0.0) | 60.04% → 59.80% (z -0.6) | 59.68% → 59.74% (z 0.1) | 59.02% → 59.04% (z 0.1) | 59.19% → 59.18% (z -0.0) | 57.70% → 57.84% (z 0.3) |
| NTD_WINDOW | WR | 57.37% → 57.37% (z 0.0) | 58.20% → 58.25% (z 0.6) | 58.72% → 58.66% (z -0.4) | 58.82% → 58.69% (z -0.9) | 57.62% → 57.59% (z -0.3) | 58.14% → 58.20% (z 0.4) |
| NTD_WINDOW | TE | 59.56% → 59.56% (z 0.0) | 60.15% → 59.96% (z -0.8) | 60.17% → 60.21% (z 0.3) | 60.64% → 60.64% (z 0.0) | 59.61% → 59.36% (z -0.9) | 59.18% → 59.18% (z 0.0) |
| TD_WINDOW | RB | 58.59% → 58.59% (z 0.0) | 60.04% → 59.59% (z -1.5) | 59.68% → 59.59% (z -0.5) | 59.02% → 59.14% (z 0.5) | 59.19% → 59.24% (z 0.1) | 57.70% → 57.01% (z -1.3) |
| TD_WINDOW | WR | 57.37% → 57.37% (z 0.0) | 58.20% → 58.14% (z -0.4) | 58.72% → 58.77% (z 0.3) | 58.82% → 58.67% (z -1.0) | 57.62% → 57.61% (z -0.3) | 58.14% → 58.21% (z 0.7) |
| TD_WINDOW | TE | 59.56% → 59.56% (z 0.0) | 60.15% → 60.01% (z -0.4) | 60.17% → 60.23% (z 0.3) | 60.64% → 60.63% (z -0.1) | 59.61% → 59.66% (z 0.2) | 59.18% → 59.16% (z -0.1) |
| USAGE_WINDOW | RB | 58.59% → 58.59% (z 0.0) | 60.04% → 59.85% (z -1.4) | 59.68% → 59.68% (z 0.0) | 59.02% → 59.12% (z 0.8) | 59.19% → 59.19% (z 0.0) | 57.70% → 57.77% (z 0.6) |
| USAGE_WINDOW | WR | 57.37% → 57.37% (z 0.0) | 58.20% → 58.17% (z -0.3) | 58.72% → 58.70% (z -0.3) | 58.82% → 58.87% (z 0.3) | 57.62% → 57.58% (z -0.4) | 58.14% → 58.12% (z -0.1) |
| USAGE_WINDOW | TE | 59.56% → 59.56% (z 0.0) | 60.15% → 59.96% (z -1.0) | 60.17% → 60.17% (z 0.0) | 60.64% → 60.64% (z 0.0) | 59.61% → 59.61% (z 0.0) | 59.18% → 59.19% (z 0.2) |
| LONG_WINDOW | RB | 58.59% → 58.59% (z 0.0) | 60.04% → 59.56% (z -1.2) | 59.68% → 59.82% (z 0.7) | 59.02% → 59.01% (z -0.0) | 59.19% → 59.28% (z 0.6) | 57.70% → 57.70% (z 0.0) |
| LONG_WINDOW | WR | 57.37% → 57.37% (z 0.0) | 58.20% → 58.15% (z -0.3) | 58.72% → 58.71% (z -0.2) | 58.82% → 58.85% (z 0.4) | 57.62% → 57.55% (z -1.1) | 58.14% → 58.28% (z 1.0) |
| LONG_WINDOW | TE | 59.56% → 59.56% (z 0.0) | 60.15% → 60.24% (z 0.6) | 60.17% → 60.18% (z 0.1) | 60.64% → 60.57% (z -0.3) | 59.61% → 59.53% (z -0.5) | 59.18% → 59.29% (z 0.7) |
| FORM_HL | RB | 58.12% → 58.12% (z 0.0) | 59.54% → 59.64% (z 0.3) | 59.59% → 59.83% (z 1.6) | 58.80% → 58.75% (z -0.2) | 58.96% → 59.22% (z 1.1) | 57.95% → 58.00% (z 0.1) |
| FORM_HL | WR | 57.28% → 57.28% (z 0.0) | 58.37% → 58.32% (z -0.2) | 58.71% → 58.66% (z -0.4) | 58.78% → 58.77% (z -0.1) | 57.80% → 57.77% (z -0.3) | 58.16% → 58.18% (z 0.2) |
| FORM_HL | TE | 59.45% → 59.45% (z 0.0) | 60.25% → 60.48% (z 0.8) | 59.88% → 60.22% (z 1.2) | 60.54% → 60.33% (z -0.9) | 59.28% → 59.45% (z 0.6) | 59.52% → 59.10% (z -1.1) |
| VET_YEARS | WR | 57.62% → 57.62% (z 0.0) | 58.31% → 58.18% (z -0.7) | 58.59% → 58.59% (z 0.0) | 58.75% → 58.74% (z -0.0) | 57.49% → 57.61% (z 0.8) | 58.27% → 58.26% (z -0.1) |
| TREND_L3_WINDOW | RB | 58.59% → 58.59% (z 0.0) | 60.04% → 59.69% (z -0.9) | 59.68% → 59.91% (z 0.7) | 59.02% → 58.79% (z -0.7) | 59.19% → 59.21% (z 0.0) | 57.70% → 57.87% (z 0.4) |
| TREND_L3_WINDOW | WR | 57.37% → 57.37% (z 0.0) | 58.20% → 58.20% (z 0.0) | 58.72% → 58.65% (z -0.3) | 58.82% → 58.92% (z 0.4) | 57.62% → 57.56% (z -0.3) | 58.14% → 58.07% (z -0.5) |
| TREND_L3_WINDOW | TE | 59.56% → 59.56% (z 0.0) | 60.15% → 60.27% (z 0.7) | 60.17% → 60.02% (z -0.5) | 60.64% → 60.77% (z 0.5) | 59.61% → 59.59% (z -0.1) | 59.18% → 59.40% (z 0.8) |
| HIST_CAPS:miss | RB | 58.59% → 58.59% (z 0.0) | 60.04% → 60.05% (z 0.1) | 59.68% → 59.68% (z 0.0) | 59.02% → 59.02% (z 0.0) | 59.19% → 59.18% (z -0.8) | 57.70% → 57.67% (z -0.7) |
| HIST_CAPS:miss | WR | 57.37% → 57.37% (z 0.0) | 58.20% → 58.20% (z 0.0) | 58.72% → 58.72% (z 0.0) | 58.82% → 58.83% (z 0.2) | 57.62% → 57.62% (z 0.0) | 58.14% → 58.14% (z 0.4) |
| HIST_CAPS:miss | TE | 59.56% → 59.56% (z 0.0) | 60.15% → 60.20% (z 0.6) | 60.17% → 60.15% (z -0.2) | 60.64% → 60.65% (z 0.2) | 59.61% → 59.55% (z -1.3) | 59.18% → 59.20% (z 0.7) |
| HIST_CAPS:yrs | RB | 58.59% → 58.59% (z 0.0) | 60.04% → 60.05% (z 0.0) | 59.68% → 59.61% (z -0.4) | 59.02% → 59.03% (z 0.1) | 59.19% → 59.20% (z 0.2) | 57.70% → 57.72% (z 0.2) |
| HIST_CAPS:yrs | WR | 57.37% → 57.37% (z 0.0) | 58.20% → 58.20% (z -0.0) | 58.72% → 58.70% (z -0.4) | 58.82% → 58.86% (z 0.5) | 57.62% → 57.59% (z -0.4) | 58.14% → 58.29% (z 1.5) |
| HIST_CAPS:yrs | TE | 59.56% → 59.56% (z 0.0) | 60.15% → 60.11% (z -0.4) | 60.17% → 60.17% (z 0.0) | 60.64% → 60.62% (z -0.3) | 59.61% → 59.60% (z -0.3) | 59.18% → 59.16% (z -0.2) |
| FSG_FORM_WINDOWS:l2 | RB | 58.39% → 58.39% (z 0.0) | 59.68% → 59.95% (z 1.0) | 59.63% → 59.85% (z 1.1) | 58.85% → 58.92% (z 0.3) | 59.10% → 59.14% (z 0.2) | 57.67% → 57.76% (z 0.4) |
| FSG_FORM_WINDOWS:l2 | WR | 57.24% → 57.24% (z 0.0) | 58.26% → 58.14% (z -0.5) | 58.63% → 58.67% (z 0.2) | 58.82% → 58.67% (z -1.1) | 57.55% → 57.74% (z 1.1) | 58.30% → 58.07% (z -1.3) |
| FSG_FORM_WINDOWS:l2 | TE | 59.43% → 59.43% (z 0.0) | 60.15% → 60.25% (z 0.6) | 60.41% → 60.36% (z -0.1) | 60.44% → 60.49% (z 0.2) | 59.30% → 59.50% (z 0.7) | 59.05% → 59.18% (z 0.4) |
| FSG_FORM_WINDOWS:hot | RB | 58.56% → 58.56% (z 0.0) | 59.59% → 59.69% (z 0.5) | 59.68% → 59.82% (z 0.7) | 58.89% → 58.89% (z 0.0) | 59.05% → 59.12% (z 0.4) | 57.67% → 57.64% (z -0.3) |
| FSG_FORM_WINDOWS:hot | WR | 57.41% → 57.41% (z 0.0) | 58.12% → 58.07% (z -0.5) | 58.57% → 58.66% (z 1.1) | 58.75% → 58.89% (z 1.2) | 57.53% → 57.66% (z 1.6) | 58.23% → 58.27% (z 0.3) |
| FSG_FORM_WINDOWS:hot | TE | 59.53% → 59.53% (z 0.0) | 60.21% → 60.06% (z -1.0) | 60.36% → 60.05% (z -1.6) | 60.61% → 60.69% (z 0.5) | 59.45% → 59.48% (z 0.1) | 59.13% → 59.07% (z -0.3) |
| LEVEL_SHAPES:l4 | RB | 58.68% → 58.68% (z 0.0) | 59.64% → 59.61% (z -0.1) | 59.71% → 59.57% (z -0.7) | 58.86% → 59.04% (z 0.8) | 59.17% → 59.05% (z -0.7) | 57.52% → 57.60% (z 0.4) |
| LEVEL_SHAPES:l4 | WR | 57.28% → 57.28% (z 0.0) | 58.05% → 58.13% (z 0.6) | 58.74% → 58.63% (z -1.1) | 58.86% → 58.73% (z -1.2) | 57.55% → 57.59% (z 0.4) | 58.15% → 58.19% (z 0.4) |
| LEVEL_SHAPES:l4 | TE | 59.47% → 59.47% (z 0.0) | 60.28% → 60.37% (z 0.4) | 60.40% → 60.13% (z -1.2) | 60.84% → 60.72% (z -0.5) | 59.61% → 59.52% (z -0.3) | 59.42% → 59.48% (z 0.2) |
| LEVEL_SHAPES:r40 | RB | 58.44% → 58.44% (z 0.0) | 59.81% → 59.81% (z 0.0) | 59.61% → 59.72% (z 0.8) | 59.03% → 58.99% (z -0.2) | 59.04% → 59.09% (z 0.2) | 57.45% → 57.45% (z 0.0) |
| LEVEL_SHAPES:r40 | WR | 57.34% → 57.34% (z 0.0) | 58.22% → 58.22% (z -0.0) | 58.70% → 58.70% (z 0.0) | 58.84% → 58.88% (z 0.5) | 57.55% → 57.55% (z 0.0) | 58.19% → 58.18% (z -0.2) |
| LEVEL_SHAPES:r40 | TE | 59.42% → 59.42% (z 0.0) | 60.21% → 60.24% (z 0.5) | 60.30% → 60.10% (z -1.0) | 60.63% → 60.54% (z -0.8) | 59.60% → 59.60% (z 0.1) | 59.16% → 59.15% (z -0.1) |
| BLEND_WEATHER_CUTS:w15 | RB | 58.55% → 58.55% (z 0.0) | 59.91% → 59.84% (z -0.3) | 59.76% → 59.63% (z -0.8) | 59.12% → 59.12% (z 0.0) | 59.21% → 59.21% (z 0.0) | 57.74% → 57.65% (z -0.7) |
| BLEND_WEATHER_CUTS:w15 | WR | 57.37% → 57.37% (z 0.0) | 58.16% → 58.01% (z -0.7) | 58.70% → 58.74% (z 0.6) | 58.83% → 58.79% (z -0.4) | 57.65% → 57.45% (z -1.4) | 58.22% → 58.18% (z -0.3) |
| BLEND_WEATHER_CUTS:w15 | TE | 59.64% → 59.64% (z 0.0) | 60.08% → 60.25% (z 0.6) | 60.43% → 60.13% (z -1.1) | 60.49% → 60.37% (z -0.4) | 59.34% → 59.34% (z 0.0) | 59.37% → 59.21% (z -0.5) |

## T3. Cells

A cell is flagged only when its own optimum differs from the position's by more than 2 SE of the difference (joint
team-game bootstrap, log2 of the value). The table shows every flagged cell and every BOUND cell.

- **Flagged:** 18 of 192 Base cell readings and 15 of 151 proxy ones. With curves this flat the optimum jumps
  between far-apart values, so a flag is weak evidence.
- **No cell gets its own value from this task.** On its own rows one of the 18 flagged Base cells beats the
  position's optimum by 2 SE (`TREND_L3_WINDOW` WR, weeks 7-12: +0.19%, z +2.1), in-sample. No per-cell primary was
  registered, so none could adopt. Task 3 should wire one value per position.
- **Worth a later look, not a value:** `NTD_WINDOW` WR and `USAGE_WINDOW` WR both want a short window (2 and 1) in
  a player's first four games and weeks 1-6, against 16 and 10 for the position.

### Cells (2021-26; own value only if the cell's optimum is over 2 SE of the difference from the position's, joint team-game bootstrap, log2 scale)

| Idea | Pos | Cell | Rows | Position optimum | Cell optimum [95%] | Cell plateau | log2 difference | SE | Own value | Cell optimum v position's, on the cell | Nested path on the cell |
|---|---|---|---|---|---|---|---|---|---|---|---|
| L2_WINDOW | RB | BOUND | 2,887 | 2 | 8 [2, 8] | 2–8 | +2.00 | 0.88 | YES | +0.03% (z +0.3) | -0.03% (z -0.6) |
| L2_WINDOW | WR | BOUND | 4,806 | 2 | 1 [1, 5] | 1–2 | -1.00 | 0.68 | no | +0.04% (z +0.5) | +0.01% (z +0.4) |
| L2_WINDOW | TE | BOUND | 1,638 | 2 | 2 [1, 6] | 2–6 | +0.00 | 0.72 | no | +0.00% (z +0.0) | -0.05% (z -0.5) |
| NTD_WINDOW | RB | BOUND | 2,031 | 4 | 18 [2, 32] | 2–32 | +2.17 | 1.37 | no | +0.00% (z +0.0) | +0.01% (z +0.1) |
| NTD_WINDOW | WR | games_1_4 | 3,336 | 16 | 2 [2, 22] | 2–20 | -3.00 | 1.50 | YES | +0.04% (z +0.6) | +0.01% (z +0.2) |
| NTD_WINDOW | WR | wk1_6 | 3,716 | 16 | 2 [2, 22] | 2–18 | -3.00 | 1.42 | YES | +0.04% (z +0.7) | -0.02% (z -0.7) |
| NTD_WINDOW | WR | BOUND | 3,336 | 16 | 2 [2, 22] | 2–20 | -3.00 | 1.50 | YES | +0.04% (z +0.6) | +0.01% (z +0.2) |
| NTD_WINDOW | TE | BOUND | 1,590 | 18 | 22 [2, 32] | 2–32 | +0.29 | 1.53 | no | +0.12% (z +2.2) | -0.06% (z -0.5) |
| TD_WINDOW | RB | starter | 2,184 | 14 | 2 [2, 16] | 2–16 | -2.81 | 1.23 | YES | +0.12% (z +0.9) | -0.07% (z -0.7) |
| TD_WINDOW | RB | BOUND | 1,414 | 14 | 2 [1, 16] | 1–16 | -2.81 | 1.26 | YES | +0.09% (z +0.5) | +0.03% (z +0.2) |
| TD_WINDOW | WR | starter | 3,276 | 2 | 32 [2, 48] | 2–48 | +4.00 | 1.93 | YES | +0.03% (z +0.5) | -0.04% (z -1.1) |
| TD_WINDOW | WR | BOUND | 3,270 | 2 | 2 [2, 48] | 2–48 | +0.00 | 1.63 | no | +0.00% (z +0.0) | -0.04% (z -1.1) |
| TD_WINDOW | TE | rest | 4,014 | 2 | 24 [2, 48] | 2–48 | +3.58 | 1.49 | YES | +0.01% (z +0.1) | +0.01% (z +0.2) |
| TD_WINDOW | TE | BOUND | 1,209 | 2 | 2 [1, 11] | 2–6 | +0.00 | 1.70 | no | +0.00% (z +0.0) | +0.10% (z +1.4) |
| USAGE_WINDOW | RB | BOUND | 2,804 | 2 | 1 [1, 4] | 1–4 | -1.00 | 0.98 | no | +0.02% (z +0.5) | +0.02% (z +1.0) |
| USAGE_WINDOW | WR | games_1_4 | 3,336 | 10 | 1 [1, 9] | 1–8 | -3.32 | 1.28 | YES | +0.15% (z +1.2) | -0.02% (z -0.9) |
| USAGE_WINDOW | WR | wk1_6 | 3,716 | 10 | 1 [1, 10] | 1–16 | -3.32 | 1.37 | YES | +0.08% (z +0.7) | -0.01% (z -0.8) |
| USAGE_WINDOW | WR | BOUND | 4,420 | 10 | 2 [1, 12] | 1–16 | -2.32 | 1.29 | no | +0.08% (z +0.8) | -0.03% (z -0.6) |
| USAGE_WINDOW | TE | BOUND | 1,944 | 12 | 12 [1, 12] | 1–12 | +0.00 | 1.40 | no | +0.00% (z +0.0) | +0.01% (z +0.4) |
| LONG_WINDOW | RB | BOUND | 2,031 | 18 | 12 [2, 24] | 4–24 | -0.58 | 1.17 | no | +0.03% (z +0.3) | -0.15% (z -1.8) |
| LONG_WINDOW | WR | BOUND | 3,336 | 2 | 3 [2, 18] | 2–16 | +0.58 | 1.23 | no | +0.00% (z +0.0) | -0.05% (z -1.5) |
| LONG_WINDOW | TE | wk1_6 | 1,687 | 24 | 3 [2, 16] | 2–3 | -3.00 | 1.37 | YES | +0.16% (z +1.3) | -0.02% (z -0.4) |
| LONG_WINDOW | TE | BOUND | 1,590 | 24 | 16 [2, 24] | 3–24 | -0.58 | 1.41 | no | +0.04% (z +0.7) | -0.03% (z -0.6) |
| FORM_HL | RB | wk1_6 | 2,182 | no decay | 0.125 [0.125, no decay] | 0.125–no decay | -9.00 | 3.95 | YES | +0.04% (z +0.2) | -0.06% (z -0.9) |
| FORM_HL | RB | starter | 2,184 | no decay | 0.125 [0.125, no decay] | 0.125–no decay | -9.00 | 3.71 | YES | +0.00% (z +0.0) | -0.03% (z -0.4) |
| FORM_HL | RB | BOUND | 2,031 | no decay | no decay [0.125, no decay] | 0.125–no decay | +0.00 | 4.26 | no | +0.00% (z +0.0) | -0.04% (z -0.5) |
| FORM_HL | WR | BOUND | 3,336 | 0.25 | 0.25 [0.125, no decay] | 0.125–0.25 | +0.00 | 2.40 | no | +0.00% (z +0.0) | +0.03% (z +0.5) |
| FORM_HL | TE | BOUND | 1,590 | no decay | no decay [0.125, no decay] | 0.125–no decay | +0.00 | 4.64 | no | +0.00% (z +0.0) | +0.10% (z +0.9) |
| VET_YEARS | WR | BOUND | 3,792 | 5 | 5 [4, 8] | 4–8 | +0.00 | 0.35 | no | +0.00% (z +0.0) | -0.09% (z -0.8) |
| TREND_L3_WINDOW | RB | wk1_6 | 2,182 | 10 | 1 [1, 12] | 1–12 | -3.32 | 1.50 | YES | +0.09% (z +0.8) | -0.01% (z -0.1) |
| TREND_L3_WINDOW | RB | BOUND | 5,279 | 10 | 10 [1, 10] | 1–10 | +0.00 | 0.76 | no | +0.00% (z +0.0) | -0.09% (z -1.2) |
| TREND_L3_WINDOW | WR | wk7_12 | 4,340 | 1 | 12 [2, 16] | 3–16 | +3.58 | 1.65 | YES | +0.19% (z +2.1) | -0.12% (z -1.2) |
| TREND_L3_WINDOW | WR | BOUND | 8,704 | 1 | 3 [1, 16] | 1–16 | +1.58 | 1.31 | no | +0.02% (z +0.2) | -0.04% (z -0.6) |
| TREND_L3_WINDOW | TE | BOUND | 3,873 | 1 | 1 [1, 10] | 1–1 | +0.00 | 0.82 | no | +0.00% (z +0.0) | +0.02% (z +0.5) |
| HIST_CAPS:miss | RB | starter | 2,184 | 8 | 2 [2, 8] | 2–8 | -2.00 | 0.90 | YES | +0.01% (z +0.9) | -0.00% (z -2.2) |
| HIST_CAPS:miss | RB | BOUND | 371 | 8 | 17 [2, 17] | 2–17 | +1.09 | 1.30 | no | +0.03% (z +1.3) | +0.01% (z +0.7) |
| HIST_CAPS:miss | WR | games_5plus | 7,971 | 9 | 2 [2, 6] | 2–3 | -2.17 | 0.96 | YES | +0.01% (z +1.3) | +0.00% (z +0.7) |
| HIST_CAPS:miss | WR | BOUND | 525 | 9 | 9 [2, 17] | 2–17 | +0.00 | 0.90 | no | +0.00% (z +0.0) | +0.00% (z +0.7) |
| HIST_CAPS:miss | TE | BOUND | 310 | 3 | 3 [2, 4] | 3–3 | +0.00 | 0.48 | no | +0.00% (z +0.0) | +0.19% (z +2.3) |
| HIST_CAPS:yrs | RB | BOUND | 1,977 | 6 | 0 [0, 16] | 0–20 | -32.48 | 15.39 | YES | +0.01% (z +0.2) | -0.02% (z -0.5) |
| HIST_CAPS:yrs | WR | starter | 3,276 | 0 | 3 [2, 14] | 2–20 | +31.48 | 14.91 | YES | +0.02% (z +1.2) | -0.02% (z -1.4) |
| HIST_CAPS:yrs | WR | BOUND | 3,792 | 0 | 1 [0, 11] | 0–7 | +29.90 | 18.67 | no | +0.00% (z +0.3) | +0.00% (z +0.1) |
| HIST_CAPS:yrs | TE | rest | 4,014 | 4 | 0 [0, 20] | 0–20 | -31.90 | 14.46 | YES | +0.02% (z +0.4) | -0.00% (z -1.0) |
| HIST_CAPS:yrs | TE | BOUND | 1,925 | 4 | 12 [1, 20] | 0–20 | +1.58 | 14.64 | no | +0.03% (z +0.5) | -0.01% (z -1.4) |
| FSG_FORM_WINDOWS:l2 | RB | BOUND | 2,887 | 8 | 12 [2, 32] | 2–32 | +0.58 | 1.40 | no | +0.09% (z +1.0) | -0.07% (z -1.3) |
| FSG_FORM_WINDOWS:l2 | WR | starter | 3,276 | 3 | 16 [1, 16] | 3–16 | +2.42 | 1.18 | YES | +0.05% (z +0.7) | +0.01% (z +0.2) |
| FSG_FORM_WINDOWS:l2 | WR | BOUND | 4,806 | 3 | 3 [1, 16] | 1–16 | +0.00 | 1.18 | no | +0.00% (z +0.0) | +0.04% (z +0.7) |
| FSG_FORM_WINDOWS:l2 | TE | wk13_17 | 1,435 | 32 | 3 [1, 10] | 1–5 | -3.42 | 1.36 | YES | +0.14% (z +1.5) | -0.14% (z -1.7) |
| FSG_FORM_WINDOWS:l2 | TE | BOUND | 1,638 | 32 | 32 [2, 32] | 2–32 | +0.00 | 1.52 | no | +0.00% (z +0.0) | -0.01% (z -0.2) |
| FSG_FORM_WINDOWS:hot | RB | BOUND | 1,907 | 5 | 5 [1, 12] | 1–12 | +0.00 | 1.23 | no | +0.00% (z +0.0) | +0.03% (z +0.6) |
| FSG_FORM_WINDOWS:hot | WR | games_1_4 | 3,336 | 12 | 1 [1, 12] | 1–12 | -3.58 | 1.77 | YES | +0.03% (z +0.4) | -0.01% (z -0.4) |
| FSG_FORM_WINDOWS:hot | WR | wk1_6 | 3,716 | 12 | 1 [1, 12] | 1–12 | -3.58 | 1.59 | YES | +0.07% (z +1.0) | +0.01% (z +0.4) |
| FSG_FORM_WINDOWS:hot | WR | rest | 8,031 | 12 | 1 [1, 12] | 1–12 | -3.58 | 1.62 | YES | +0.03% (z +0.7) | +0.03% (z +1.8) |
| FSG_FORM_WINDOWS:hot | WR | BOUND | 2,933 | 12 | 1 [1, 12] | 1–12 | -3.58 | 1.83 | no | +0.00% (z +0.0) | +0.01% (z +0.5) |
| FSG_FORM_WINDOWS:hot | TE | BOUND | 1,093 | 2 | 6 [1, 12] | 1–12 | +1.58 | 1.15 | no | +0.01% (z +0.2) | -0.03% (z -0.6) |
| LEVEL_SHAPES:l4 | RB | games_1_4 | 2,031 | 12 | 2 [2, 12] | 2–2 | -2.58 | 1.13 | YES | +0.18% (z +1.3) | +0.07% (z +1.6) |
| LEVEL_SHAPES:l4 | RB | wk1_6 | 2,182 | 12 | 2 [2, 12] | 2–12 | -2.58 | 1.26 | YES | +0.03% (z +0.3) | +0.02% (z +0.5) |
| LEVEL_SHAPES:l4 | RB | BOUND | 2,031 | 12 | 2 [2, 12] | 2–2 | -2.58 | 1.13 | YES | +0.18% (z +1.3) | +0.07% (z +1.6) |
| LEVEL_SHAPES:l4 | WR | starter | 3,276 | 16 | 3 [2, 12] | 2–16 | -2.42 | 1.16 | YES | +0.03% (z +0.7) | -0.00% (z -0.1) |
| LEVEL_SHAPES:l4 | WR | BOUND | 3,336 | 16 | 4 [2, 16] | 2–16 | -2.00 | 1.06 | no | +0.05% (z +0.8) | -0.03% (z -0.9) |
| LEVEL_SHAPES:l4 | TE | BOUND | 1,590 | 8 | 10 [2, 16] | 3–10 | +0.32 | 0.79 | no | +0.04% (z +0.6) | -0.02% (z -0.2) |
| LEVEL_SHAPES:r40 | RB | starter | 2,184 | 8 | 64 [8, 96] | 8–64 | +3.00 | 1.29 | YES | +0.07% (z +0.9) | -0.04% (z -0.9) |
| LEVEL_SHAPES:r40 | RB | BOUND | 3,804 | 8 | 24 [8, 96] | 8–96 | +1.58 | 1.18 | no | +0.02% (z +0.4) | -0.01% (z -0.2) |
| LEVEL_SHAPES:r40 | WR | BOUND | 6,450 | 16 | 16 [8, 96] | 8–96 | +0.00 | 0.69 | no | +0.00% (z +0.0) | -0.01% (z -1.1) |
| LEVEL_SHAPES:r40 | TE | rest | 4,014 | 32 | 8 [8, 64] | 8–96 | -2.00 | 1.00 | YES | +0.01% (z +0.1) | +0.01% (z +0.5) |
| LEVEL_SHAPES:r40 | TE | BOUND | 3,313 | 32 | 32 [8, 48] | 8–48 | +0.00 | 0.76 | no | +0.00% (z +0.0) | +0.02% (z +0.8) |
| BLEND_WEATHER_CUTS:w15 | RB | starter | 2,184 | 8 | 22 [8, 22] | 8–22 | +1.46 | 0.70 | YES | +0.01% (z +0.3) | -0.01% (z -0.5) |
| BLEND_WEATHER_CUTS:w15 | RB | BOUND | 397 | 8 | 15 [8, 22] | 15–15 | +0.91 | 0.57 | no | +0.46% (z +1.5) | -0.40% (z –) |
| BLEND_WEATHER_CUTS:w15 | WR | BOUND | 637 | 12 | 15 [6, 20] | 15–15 | +0.32 | 0.52 | no | +0.47% (z +1.9) | -0.54% (z –) |
| BLEND_WEATHER_CUTS:w15 | TE | games_1_4 | 1,590 | 18 | 6 [6, 22] | 6–22 | -1.58 | 0.79 | YES | +0.25% (z +1.9) | +0.14% (z +1.2) |

Thin cells (under 300 rows, borrow the position's value): BLEND_WEATHER_CUTS:w15 TE BOUND (285)

## T4. The list

**passes**

- `NTD_WINDOW`, RB, 6 → 4: nested path -0.04% (z -0.6), BOUND z +0.1
- `NTD_WINDOW`, WR, 6 → 16: nested path +0.00% (z +0.1), BOUND z +0.2
- `NTD_WINDOW`, TE, 6 → 18: nested path +0.01% (z +0.3), BOUND z -0.5
- `TD_WINDOW`, TE, 8 → 10: nested path +0.01% (z +0.2), BOUND z +1.4
- `USAGE_WINDOW`, RB, 6 → 3: nested path +0.00% (z +0.0), BOUND z +1.0
- `USAGE_WINDOW`, WR, 6 → 8: nested path -0.01% (z -0.4), BOUND z -0.6
- `USAGE_WINDOW`, TE, 6 → 7: nested path -0.01% (z -0.5), BOUND z +0.4
- `TREND_L3_WINDOW`, WR, 3 → 4: nested path -0.04% (z -0.6), BOUND z -0.6 (season guard 2026, z -2.24)
- `HIST_CAPS:miss`, WR, 8 → 9: nested path +0.00% (z +0.3), BOUND z +0.7
- `HIST_CAPS:miss`, TE, 8 → 3: nested path +0.00% (z +0.3), BOUND z +2.3 (season guard 2025, z -2.33)
- `HIST_CAPS:yrs`, RB, 12 → 9: nested path +0.00% (z +0.1), BOUND z -0.5

**derived: today's value**

- `L2_WINDOW`, RB, 2 → 2: nested path -0.05% (z -1.7), BOUND z -0.6
- `L2_WINDOW`, WR, 2 → 2: nested path -0.01% (z -0.5), BOUND z +0.4
- `L2_WINDOW`, TE, 2 → 2: nested path -0.07% (z -1.7), BOUND z -0.5
- `LONG_WINDOW`, TE, 16 → 16: nested path +0.00% (z +0.0), BOUND z -0.6
- `HIST_CAPS:miss`, RB, 8 → 8: nested path -0.00% (z -2.4), BOUND z +0.7

**does not pass**

- `TD_WINDOW`, RB, 8 → 10: nested path -0.07% (z -1.2), BOUND z +0.2. Why: pooled worse beyond noise (z -1.17)
- `TD_WINDOW`, WR, 8 → 12: nested path -0.02% (z -1.1), BOUND z -1.1. Why: pooled worse beyond noise (z -1.07); worse on the rows it targets (z -1.05, n 3270)
- `LONG_WINDOW`, RB, 16 → 18: nested path -0.06% (z -1.6), BOUND z -1.8. Why: pooled worse beyond noise (z -1.56); worse on the rows it targets (z -1.76, n 2031)
- `LONG_WINDOW`, WR, 16 → 6: nested path -0.01% (z -0.3), BOUND z -1.5. Why: worse on the rows it targets (z -1.5, n 3336)
- `TREND_L3_WINDOW`, RB, 3 → 10: nested path -0.06% (z -1.0), BOUND z -1.2. Why: pooled worse beyond noise (z -1.03); worse on the rows it targets (z -1.24, n 5279)
- `TREND_L3_WINDOW`, TE, 3 → 1: nested path +0.01% (z +0.5), BOUND z +0.5. Why: a grid edge at the constant's natural bound
- `HIST_CAPS:yrs`, WR, 12 → 0: nested path +0.01% (z +1.4), BOUND z +0.1. Why: a grid edge at the constant's natural bound
- `HIST_CAPS:yrs`, TE, 12 → 8: nested path -0.00% (z -0.4), BOUND z -1.4. Why: worse on the rows it targets (z -1.43, n 1925)

**proxy diagnostics (direction only; today → the proxy reading)**

- `FORM_HL`, RB, 1 → 2: nested path -0.01% (z -0.2), BOUND z -0.5
- `FORM_HL`, WR, 1 → 1.5: nested path +0.01% (z +0.5), BOUND z +0.5
- `FORM_HL`, TE, 1 → no decay: nested path +0.12% (z +1.8), BOUND z +0.9
- `VET_YEARS`, WR, 6 → 5: nested path -0.02% (z -0.7), BOUND z -0.8
- `FSG_FORM_WINDOWS:l2`, RB, 2 → 12: nested path -0.03% (z -1.0), BOUND z -1.3
- `FSG_FORM_WINDOWS:l2`, WR, 2 → 4: nested path -0.04% (z -1.0), BOUND z +0.7
- `FSG_FORM_WINDOWS:l2`, TE, 2 → 32: nested path +0.03% (z +0.7), BOUND z -0.2
- `FSG_FORM_WINDOWS:hot`, RB, 3 → 5: nested path -0.01% (z -0.6), BOUND z +0.6
- `FSG_FORM_WINDOWS:hot`, WR, 3 → 5: nested path +0.01% (z +0.9), BOUND z +0.5
- `FSG_FORM_WINDOWS:hot`, TE, 3 → 6: nested path -0.04% (z -1.9), BOUND z -0.6
- `LEVEL_SHAPES:l4`, RB, 4 → 6: nested path -0.03% (z -1.2), BOUND z +1.6
- `LEVEL_SHAPES:l4`, WR, 4 → 5: nested path -0.01% (z -0.4), BOUND z -0.9
- `LEVEL_SHAPES:l4`, TE, 4 → 8: nested path +0.02% (z +0.4), BOUND z -0.2
- `LEVEL_SHAPES:r40`, RB, 40 → 40: nested path -0.01% (z -0.2), BOUND z -0.2
- `LEVEL_SHAPES:r40`, WR, 40 → 40: nested path -0.00% (z -0.7), BOUND z -1.1
- `LEVEL_SHAPES:r40`, TE, 40 → 32: nested path +0.01% (z +0.8), BOUND z +0.8
- `BLEND_WEATHER_CUTS:w15`, RB, 15 → 12: nested path -0.01% (z -0.4), BOUND z –
- `BLEND_WEATHER_CUTS:w15`, WR, 15 → 12: nested path -0.01% (z -0.1), BOUND z –
- `BLEND_WEATHER_CUTS:w15`, TE, 15 → 12: nested path -0.04% (z -0.6), BOUND z –

**NOT RUN** (never "stands", never "no change needed")

- **Blend primaries, 9 ideas:** `FORM_HL`, `VET_YEARS`, `FSG_HALF_LIFE`, `FSG_LAST_CAREER`, `FSG_SCHEME`, `FSG_FLAGS`,
  `FSG_FORM_WINDOWS`, `LEVEL_SHAPES`, `BLEND_WEATHER_CUTS`. The served Blend number needs a scratch rebuild for every
  grid value: about 2.5 to 3 CPU-hours a value, about 300 CPU-hours for the grids (section 5; figures from earlier
  reports, not measured here). Seeds registered 3, run 0.
- **`MATRIX_TEAM4` (a Base idea):** its inputs are saved in the training rows, so each value needs every week's rows
  rebuilt from raw under a patched `matrix.py`. That step is not built. Not timed.
- **Store proxies, 4 ideas and one half:** `FSG_HALF_LIFE`, `FSG_LAST_CAREER`, `FSG_SCHEME`, `FSG_FLAGS` and the rain
  half of `BLEND_WEATHER_CUTS`. Their columns live only in the feature store or the rain archive; the harness has no
  store-group rebuild step.
- **MOOT:** `HOT_WINDOW` (task 1: `om_hot` has no reader).

**Notes for task 3**

- **One literal, three positions.** Each window is one inline literal in `own_model.py` read by every position.
  The passers differ by position (`NTD_WINDOW` 4, 16, 18), so wiring them needs a per-position value behind a
  switch, OFF.
- **Every passer changes fields the Blend store reads** (`om_ntd`, `om_td`, the shares and expected-volume fields,
  `om_b_step` and `om_t_form_hot`, `om_miss` with `nw_r_inj`, `om_yrs`). Switching any on needs a `FIELDS_VERSION`
  bump and a `blend-train` rebuild, which the owner approves (owner, 23 Dec 2026: "Fold into current rebuild
  (Recommended)"). The served gain is not measured until then.
- **Season guards, if wired:** `TREND_L3_WINDOW` WR, 2026, z −2.24; `HIST_CAPS:miss` TE, 2025, z −2.33.
- **The proxies say nothing is being missed.** The largest proxy reading is `FORM_HL` TE at "no decay", +0.12%
  (z +1.8), a natural-bound edge. The wind cut's BOUND z is not computable (the pooled SE is undefined on the
  wind rows; the TE cell is thin, 285 rows).
- **`HIST_CAPS:yrs` WR reads 0**, which removes the input at WR (+0.01%, z +1.4). That is a question about the
  input, not about the cap, and it is outside this project's scope.

## Task 2 files

- `scripts/dev/inshapes/score.py` (readings, cells, verdicts, pick-right, registry results, these tables)
- `scripts/dev/inshapes/results/*.json` (15 files, one per idea part, every number)
- `reports/registry/derive_input_shapes_20270102.jsonl` (26 result lines appended)

## Task 2 checks

`python3 scripts/dev/pr_ready.py --only tests.test_dev_tools tests.test_protocol` (a narrow branch: dev scripts, one
report, result files, the registry):

```
gate: PASS | numpy: Ran 113 tests in 4.430s OK | no numpy: Ran 113 tests in 3.316s OK (skipped=4)
docs: FAIL | missing lines and tokens: 101
merge: PASS | no conflicts with origin/main
```

- **The docs line fails because `origin/main` moved, as in task 1** (17 then, 101 now). This branch touches no docs.
  Against its own base the check reads "missing lines and tokens: 0"
  (`python3 scripts/dev/docs_check.py --base 77d7c8d4`). It clears when the chief of staff merges main into the
  branch; this task may not merge.
- **Acceptance:** the control scores exactly 0 in every curve and in 2021 of every nested path (asserted in
  `score.py`); all 27 registered variants hold a result (7 SCORED, 5 DIAGNOSTIC, 14 NOT RUN, 1 MOOT); no passer's
  derived value is a grid edge; every verdict is `protocol.verdict`'s and every pick-right figure
  `protocol.pick_right`'s; seeds: 3 registered on each Blend primary, 0 run (all NOT RUN); seasons are reported one
  by one.
- **Edges left, none a passer:** `TREND_L3_WINDOW` TE (1) and `HIST_CAPS:yrs` WR (0) sit at a natural bound. Two
  proxies end on an edge: `FORM_HL` TE ("no decay", a natural bound) and `FSG_FORM_WINDOWS:l2` TE (32, still
  rising after two extensions to 16 and 32; a diagnostic, not extended further).
- **One run was stopped by its time limit** (my 10-minute setting on the second extension batch); the 9 walks it had
  not finished were re-run and completed.
- **Scratch:** the 164 saved walks and the per-variant caches are deleted. Kept for task 3 (about 55 MB): the scratch
  copy of `scripts/`, `control_rows.json.gz`, `base_src.npy`, `fields_src.npz`.

# Task 3: wired, off

Build only. `own_model.DERIVED_SHAPES = False`; nothing live changed; no `FIELDS_VERSION` bump, no store or export
rebuild, no `blend-train` work. Every time is SAST.

## W1. What is wired

Each inline literal became a named module constant holding today's value, read through one reader,
`own_model.shape(name, pos)` (the `r4` pattern): on, a row of a listed position reads `SHAPES_VALUES[name][pos]`;
every other position, and every position while off, reads today's constant. Only the values whose registered primary
passed (`protocol.verdict`, sound path, recorded in the registry) are listed; no diagnostic or proxy reading is.

Miss size = the nested walk-forward path against today's value, Base MAE against actual fantasy points, pooled
2021-26 and season by season (z; 2021 is the control by construction). Pick-right = `protocol.pick_right`, close
pairs from the control (band 3.0), the same pairs for every arm.

| Constant (site) | Pos | Today → derived | MAE pooled | MAE z by season 21 / 22 / 23 / 24 / 25 / 26 | Pick-right today → nested (z) |
|---|---|---|---|---|---|
| `NTD_WINDOW` (`om_ntd`) | RB | 6 → 4 | −0.04%, z −0.56 | 0 / −0.8 / −0.1 / −1.0 / +1.0 / 0.0 | 59.16%, −0.01 pt (z −0.04) |
| `NTD_WINDOW` | WR | 6 → 16 | +0.00%, z +0.05 | 0 / −0.5 / 0.0 / −0.1 / +0.2 / +0.4 | 58.15%, −0.02 pt (z −0.39) |
| `NTD_WINDOW` | TE | 6 → 18 | +0.01%, z +0.35 | 0 / −0.4 / 0.0 / 0.0 / +0.7 / +0.7 | 59.92%, −0.06 pt (z −0.79) |
| `TD_WINDOW` (`om_td`) | TE | 8 → 10 | +0.01%, z +0.18 | 0 / −0.3 / +0.8 / −0.2 / +1.5 / −0.7 | 59.92%, −0.01 pt (z −0.11) |
| `TREND_L3_WINDOW` (trend's b_*) | WR | 3 → 4 | −0.04%, z −0.64 | 0 / 0 / −0.1 / +0.2 / −0.2 / −2.2 | 58.15%, −0.02 pt (z −0.27) |
| `MISS_CAP` (`om_miss`) | WR | 8 → 9 | +0.00%, z +0.33 | 0 / −0.7 / 0 / +1.3 / −0.1 / −1.1 | 58.15%, +0.00 pt (z +0.34) |
| `MISS_CAP` | TE | 8 → 3 | +0.00%, z +0.28 | 0 / +0.9 / 0 / +0.7 / −2.3 / −0.6 | 59.92%, +0.00 pt (z +0.18) |
| `YRS_CAP` (`om_yrs`) | RB | 12 → 9 | +0.00%, z +0.07 | 0 / +0.8 / −1.2 / +0.9 / +0.6 / −1.2 | 59.16%, −0.00 pt (z −0.06) |

- **Season guards, if switched on:** `TREND_L3_WINDOW` WR 2026 (z −2.24) and `MISS_CAP` TE 2025 (z −2.33), each one
  clearly worse season remembered by a `data/season_guard.json` entry (owner, 25 Dec 2026: "Adopt as written
  (Recommended)"), not written while off.
- **Every value changes fields the Blend's stores read** (`om_ntd`, `om_td`, `om_b_step` and the other trend fields,
  `om_miss` with `nw_r_inj`, `om_yrs`): switching on needs a `FIELDS_VERSION` bump, the stores rebuilt on
  `blend-train` and the owner's word (owner, 23 Dec 2026: "Fold into current rebuild (Recommended)"). The served
  gain is unmeasured until then. The test refuses ON at `FIELDS_VERSION` 22.

## W2. Recorded only, and why

- **`USAGE_WINDOW` passes (RB 6 → 3, WR 6 → 8, TE 6 → 7) but is not wired.** The window builds each player's
  per-game usage, and the team's usage denominator sums every teammate's. Each walk moved the window for every
  position at once and was scored on one position's rows; a per-position switch would give a WR row RB and TE
  teammates at their own windows, a mix no walk measured. Wiring it needs one shared value measured as such (a new
  registered idea).
- **Derived today's value (5):** `L2_WINDOW` RB, WR, TE (2); `LONG_WINDOW` TE (16); `HIST_CAPS:miss` RB (8).
- **Does not pass (8):** `TD_WINDOW` RB, WR; `LONG_WINDOW` RB, WR; `TREND_L3_WINDOW` RB, TE (edge); `HIST_CAPS:yrs`
  WR (edge: removes the input), TE. Today's value kept (T4).
- **NOT RUN:** the 9 Blend primaries (no served 3-seed reading, so no `blend_model.DERIVED_SHAPES`), `MATRIX_TEAM4`,
  the store proxies; `HOT_WINDOW` MOOT. Proxy diagnostics are never wired.

## W3. Tests

`tests/test_derived_shapes.py` (offline, standard library; passes with numpy and with numpy hidden):
- off, every key of every row (104 on a WR row) and a Base number on a synthetic two-season
  history equal the pre-change code's key for key, with the healthy-games block off and on
  (`tests/fixtures/derived_shapes_off.json`, frozen from `origin/main`'s `own_model.py` at `FIELDS_VERSION` 22
  before any edit; the file was byte-identical to `origin/main`'s);
- off, the fields ignore whatever `SHAPES_VALUES` holds; a position not listed (QB, K, DEF, None) reads today's;
- on, each wired value moves the field it builds, only on rows of its position (other positions' rows identical key
  for key), and equals today's literal set to that value at that position;
- the switch is False on this branch and refused ON at `FIELDS_VERSION` 22; every value in `SHAPES_VALUES` is a
  registry primary result with state "passes", `protocol.verdict` "adopt" (or "adopt with guard" for the two
  guarded values), sound path, not an edge, today's value matching.

The module must join the deploy gate's `OFFLINE_TESTS` list in `.github/workflows/board.yml` (not edited here).

## W4. Checks

`python3 scripts/dev/pr_ready.py` (the full offline gate; `tests.test_derived_shapes` is not yet in `OFFLINE_TESTS`):

```
gate: PASS | numpy: Ran 4862 tests in 533.165s OK (skipped=3) | no numpy: Ran 4862 tests in 501.316s OK (skipped=104)
docs: FAIL | missing lines and tokens: 101
merge: PASS | no conflicts with origin/main
```

`python3 scripts/dev/pr_ready.py --only tests.test_derived_shapes tests.test_derived_r4 tests.test_share_split tests.test_dev_tools tests.test_protocol`:

```
gate: PASS | numpy: Ran 139 tests in 5.409s OK | no numpy: Ran 139 tests in 3.493s OK (skipped=4)
docs: FAIL | missing lines and tokens: 101
merge: PASS | no conflicts with origin/main
```

- **The docs line fails because `origin/main` moved after the branch base, as in tasks 1 and 2** (the missing tokens
  are `.claude/rules` lines main added, such as the keeper ADP rules). Against the branch base it reads "missing lines
  and tokens: 0" (`python3 scripts/dev/docs_check.py --base 77d7c8d4`). It clears when main is merged into the
  branch, which this task may not do.
- **Mutation run** (`scripts/dev/mutate.py`, 11 mutations on `own_model.py`, `tests.test_derived_shapes`): 11 of 11
  caught. They were: switch on; one value changed; the reader dropped at each of the four sites (`om_td`, `om_miss`,
  `om_yrs`, trend); the reader ignoring the position; the reader reading the table while off; today's constant
  changed; a value that did not pass added; the NTD site reading TD's constant.
- **For the chief of staff:** add `tests.test_derived_shapes` to `OFFLINE_TESTS` in `.github/workflows/board.yml`
  (after `tests.test_derived_r4` on line 242). The workflow was not edited here.
- No board was built. Scratch (`/tmp/claude-0/s/411218860976/scratchpad/inshapes`) deleted.
