"""Derive-input-shapes, task 1 step A: every number that BUILDS an input column, with its reader and status.

    python scripts/dev/inshapes/inventory.py            # writes inventory.json beside this file, prints the table

Each row is checked against the code: `find` must be on the named line (so a moved line fails here, not in a report).
Readers are computed, not typed: Base = the own_model.FEATURES lists holding the field; Blend = the served members of
data/models/blend_<pos>/ with a non-zero weight (linear) or a split (trees) on the column (readers.py, read only).
Standard library only; not read by any build."""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(HERE))
import own_model as OM  # noqa: E402
import readers as RD  # noqa: E402

O, B, M, MT = "scripts/own_model.py", "scripts/blend_model.py", "scripts/model.py", "scripts/matrix.py"
PL, RO, SC, GA, TE_, AV = (f"scripts/fsg/{n}.py" for n in ("player", "role", "scheme", "game", "team", "avail"))
R4 = "reports/redo_r4_base_priors.md (constants_status row 11)"
KR = "reports/research_key_role.md"
QB = "reports/derive_qb_priors.md (constants_status row 12)"
KD = "reports/research_kdef_priors.md (constants_status row 15)"
NS = "no source found"
D, U, MO = "DERIVED", "UNDERIVED", "MOOT"

# (file, line, text on that line, constant and today's value, source, Base fields, Blend column regex, status,
#  citation or note, registered idea or "")
ROWS = [
    # ---- own_model.py: module constants
    (O, 263, "DEFAULTS =", "DEFAULTS om_yrs 3.0 (fill when the draft year is unknown)", NS, ["om_yrs"], "om_yrs", U,
     "not registered: out of budget (binds only on rows without a draft year)", ""),
    (O, 263, "DEFAULTS =", "DEFAULTS snap4 0.6", "matrix.SNAP_DEFAULT", ["snap4"], "snap4", D,
     "reports/research_calib_season.md Part A (constants_status row 14: SNAP_DEFAULT measured, stands)", ""),
    (O, 264, "om_k_ppa", "DEFAULTS om_k_ppa 2.97", "code comment: league mean points a try, 2021-26", ["om_k_ppa"], None,
     D, "a data mean by definition (comment); K priors in " + KD, ""),
    (O, 134, "W15_MPH = 15.0", "W15_MPH 15.0", "reports/research_strong_wind.md", ["om_w15"], None, MO,
     "switch own_model.WIND15_POS = () (off): om_w15 is in no FEATURES list", ""),
    (O, 333, "SHRINK_K = 3.0", "SHRINK_K 3.0", "code comment", ["om_shr"], "p_lvl_shr", D, R4, ""),
    (O, 334, "PREV_W = 0.5", "PREV_W 0.5 (R4: RB 0.3125)", "code comment", ["om_shr", "om_ret"], "p_lvl_shr|p_form_ew.*", D,
     R4, ""),
    (O, 335, "PRIOR_PPG =", "PRIOR_PPG QB 10 / RB 5 / WR 5 / TE 4", NS, ["om_shr", "om_ntd"], "p_lvl_shr|p_lvl_pl", D, R4, ""),
    (O, 336, "FORM_HL = (1, 2, 3, 4)", "FORM_HL half-lives (1, 2, 3, 4)", "code comment", [f"om_ewp{h}" for h in (1, 2, 3, 4)],
     "p_form_ew.*", U, "R4's proxy read scale 3 at its grid edge (constants_status row 11): not derived", "FORM_HL"),
    (O, 337, "PPC_PRIOR, PPT_PRIOR =", "PPC_PRIOR / PPT_PRIOR (points a carry / a target)", NS,
     ["om_xpts", "om_xpts_cq", "om_xpts_q"], "om_xpts.*", D, R4 + " (as a scale: RB 0.75)", ""),
    (O, 373, "QB_K = 8.0", "QB_MIN_ATT 10, QB_START_SHARE 0.8, QB_K 8, QB_K_CR 120, QB_K_POS, QB_DECAY 0.75, QB_MAX_STARTS 50, "
     "QB_PRIOR_STARTS 8", "code comments; own_model_exp2.json", ["om_qvol", "om_qcr", "om_xpts_cq", "om_xpts_q"],
     "om_qvol|om_qcr|om_x.*_c?q", D, QB + ": QB_K 6 derived (off), the rest stand", ""),
    (O, 381, "QB_CAP =", "QB_CAP vol (0.75, 1.30), cr (0.75, 1.25): clips on the QB volume and catch-rate indices", NS,
     ["om_qvol", "om_qcr"], "om_qvol|om_qcr", U, "not registered: out of budget (derive_qb_priors.md does not grid the caps)", ""),
    (O, 401, "USAGE_HL =", "USAGE_HL RB 6, TE 6 (WR none)", "code comment (adopted 27 Nov 2026, sound path)",
     ["om_csh_c", "om_tsh_c", "om_xtgt_cq", "om_xcar_cq"], "om_(csh|tsh|xcar|xtgt|xpts).*", D,
     KR + " group C: RB 1000 derived (off, not wired), TE 6 stands", ""),
    # ---- own_model.py: History.features (inline literals)
    (O, 866, "l2 = last[-2:]", "last-2 window of om_l2 (and om_dev2 / om_odev2 at :904)", NS, ["om_l2", "om_dev2", "om_odev2"],
     "om_l2", U, "om_dev2 and om_odev2 have no reader (Blend reads fsg/player.py's own p_form_dev2)", "L2_WINDOW"),
    (O, 867, "l6, l8 = last[-6:], last[-8:]", "last-6 window of om_ntd", NS, ["om_ntd"], "om_ntd", U, "", "NTD_WINDOW"),
    (O, 867, "l6, l8 = last[-6:], last[-8:]", "last-8 window of om_td", NS, ["om_td"], "om_td", U, "", "TD_WINDOW"),
    (O, 880, "2 * 0.6 * prior", "om_ntd prior: 2 games at 0.6 x PRIOR_PPG", NS, ["om_ntd"], "om_ntd", U,
     "not registered: out of budget (the registration holds it while NTD_WINDOW moves)", ""),
    (O, 881, "2 * 0.25", "om_td prior: 2 games at 0.25 touchdowns", NS, ["om_td"], "om_td", U,
     "not registered: out of budget (held while TD_WINDOW moves)", ""),
    (O, 882, "min(miss, 8)", "om_miss cap 8 games missed in a row", NS, ["om_miss"], "om_miss", U,
     "added by task 1", "HIST_CAPS"),
    (O, 885, ", 0), 12))", "om_yrs cap 12 seasons", NS, ["om_yrs"], "om_yrs|vet_x", U, "added by task 1", "HIST_CAPS"),
    (O, 891, "+ 1.0))", "om_ret prior: one game of 0 return points", "code comment", ["om_ret"], "om_ret", U,
     "not registered: out of budget (WR only; return points are a small share)", ""),
    (O, 895, "r16 = past[-16:]", "last-16 base of the form fields (om_ew*), and :914, :925, :933, :958, :1541, :1560", NS,
     ["om_csh_c", "om_tsh_c", "om_xpts_cq", "om_xpts_q", "om_qcr"], "om_(csh|tsh|xcar|xtgt|xpts).*|om_qcr|p_lvl_.*", U,
     "one linked group; the Blend's p_form_* read fsg/player.py's own r16 (:667), not this line", "LONG_WINDOW"),
    (O, 907, "past[-3:]", "last-3 window of om_hot", NS, ["om_hot"], "om_hot", MO,
     "as registered (own_model.py:907, Base MAE): om_hot is in no FEATURES list and no Blend column; the served "
     "reader is fsg/player.py:677's own literal (p_form_hot), registered as FSG_FORM_WINDOWS", "HOT_WINDOW"),
    (O, 911, "[-6:] or", "last-6 window of per-game usage (no half-life: WR; fallbacks) and :925, :928", NS,
     ["om_csh_c", "om_tsh_c", "om_xtgt_cq", "om_xcar_cq", "om_xpts_cq", "om_lead"], "om_(csh|tsh|xcar|xtgt|xpts).*|om_lead", U,
     "", "USAGE_WINDOW"),
    (O, 936, "* 20) / (car + 20)", "weight of the per-carry / per-target prior: 20 carries, 15 targets (:937)", NS,
     ["om_xpts_cq", "om_xpts_q"], "om_xpts.*", U,
     "not registered: out of budget (R4 derived the prior's level as a scale, not its weight)", ""),
    # ---- own_model.py: level fields (computed, not Base inputs; the Blend's p_lvl_* call level_fields)
    (O, 943, "LEVEL_K = 1.0", "LEVEL_K 1.0", "code comment", ["om_pl", "om_pl_rel"], "p_lvl_(pl|pl_rel)", D,
     R4 + ": proxy, inert (measured, stands); the Blend's answer needs a store rebuild", ""),
    (O, 944, "LEVEL_PPO_PRIOR =", "LEVEL_PPO_PRIOR RB 0.8 / WR 1.7 / TE 1.5, 10 opportunities (:966)", NS, ["om_ppo"],
     "p_lvl_ppo", U, "not registered: out of budget. constants_status 1b calls it MOOT (no served reader); the exports "
     "show p_lvl_ppo read by the Blend", ""),
    (O, 945, "HIUE =", "HIUE usage P70 and efficiency P50 cuts, 4+ games", "code comment (quantiles of the data)", ["om_hiue"],
     "p_lvl_hiue", U, "not registered: out of budget (the quantile levels P70/P50 are chosen)", ""),
    (O, 946, "LEVEL_TOP =", "LEVEL_TOP RB 11.9 / WR 11.2 / TE 8.3 (P80 of om_shr)", "code comment", ["om_top"], "p_lvl_top", U,
     "not registered: out of budget. constants_status 1b calls it MOOT; the exports show p_lvl_top read by the Blend", ""),
    (O, 964, "l4 = past[-4:]", "last-4 window of the usage-stability term in om_rel", NS, ["om_rel", "om_pl_rel"],
     "p_lvl_rel|p_lvl_pl_rel", U, "added by task 1", "LEVEL_SHAPES"),
    (O, 967, "r40 = past[-40:]", "last-40 window of the career level om_car (0.5 a season back, 2 games of prior)", NS,
     ["om_car"], "p_lvl_car", U, "added by task 1 (the window; the 0.5 and the 2 are left over)", "LEVEL_SHAPES"),
    (O, 971, "ne / (ne + 4.0)", "reliability: effective games / (+ 4.0)", NS, ["om_rel", "om_pl_rel"], "p_lvl_rel|p_lvl_pl_rel",
     U, "not registered: out of budget", ""),
    # ---- own_model.py: trend and breakout fields
    (O, 988, "TREND =", "TREND usage RB 0.15 / WR, TE 0.07; pass_rate 0.05; form 0.30", "reports/own_model_breakout.json",
     ["om_t_form_hot", "om_t_pass_rate"], "om_t_.*", D,
     KR + " section A (constants_status row 25): form 0.20 derived (off), pass_rate stands, usage MOOT", ""),
    (O, 989, "KAL_RATIOS =", "KAL_RATIOS (0.02, 0.05, 0.15), KAL_SEASON 4.0, OBS_VAR", NS, ["om_b_kal"], "om_b_kal.*|p_form_kal.*",
     D, KR + " section A: ratio 0.04 derived (off), KAL_SEASON stands, OBS_VAR MOOT", ""),
    (O, 992, "BRK_K = 60.0", "BRK_K 60 carries", "code comment (tested, not an input)", [], None, MO,
     KR + " group C (constants_status 1b): no number moves", ""),
    (O, 1010, "P *= 3.0", "adaptive Kalman: last 3 innovations one sign and over 1 SD triples the variance", NS,
     ["om_b_kalo_ad"], "om_b_kalo_ad|p_form_kal.*_ad", U, "not registered: out of budget", ""),
    (O, 1041, "cur[-3:], cur[:-3]", "last-3 window (and the 3-game gate, :1040) of b_step, b_snap_step, b_form", NS,
     ["om_b_step", "om_b_snap_step", "om_t_form_hot", "om_t_form_hot_x"], "om_b_step|om_b_snap_step|om_t_form_hot.*", U,
     "added by task 1", "TREND_L3_WINDOW"),
    (O, 1068, "if o4 >= 15 and ob >= 20:", "b_eff: last 4 against the 16 before, gates 6 games / 15 / 20 opportunities, "
     "prior 0.8 x 20 (:1064-1069)", NS, ["om_b_eff"], "om_b_eff", U, "not registered: out of budget (RB only)", ""),
    (O, 1088, "r24 = past[-24:]", "last-24 window of the Kalman fields; opportunity filter 5.0 / 16.0 / 16.0, ratio 0.10", NS,
     ["om_b_kal", "om_b_kalo", "om_b_kalo_ad"], "om_b_kal.*|p_form_kal.*", U,
     "not registered: out of budget (the filter's ratio, which sets its memory, is derived)", ""),
    (O, 1102, "][-4:]", "b_snap_jump: last game against the (up to) 3 before it", "reports/research_rb_2026_12.md",
     ["om_b_snap_jump"], "om_b_snap_jump", U, "not registered: out of budget (RB only)", ""),
    (O, 1117, "max(3.0, TREND", "hot form gate: 3.0 points floor", NS, ["om_t_form_hot", "om_t_form_hot_x"], "om_t_form_hot.*",
     U, "not registered: out of budget (WR only; TREND.form beside it is derived)", ""),
    (O, 1120, "< 8 and", "acclimation ramps: under 8 games with the team / in the league, 3+ elsewhere, log1p(8)", NS,
     ["om_b_new_ramp", "om_b_rook_ramp"], "om_b_new_ramp|om_b_rook_ramp", U, "not registered: out of budget (WR only)", ""),
    # ---- own_model.py: team and QB context
    (O, 1185, "PART_N = 4", "PART_N 4, COND_K 3.0, COND_CORE_TGT 0.10, COND_CORE_CAR 0.30", "code comments",
     ["om_csh_c", "om_tsh_c", "om_xpts_cq"], "om_(csh|tsh)_c|om_x.*_cq", D, R4, ""),
    (O, 706, "n: int = 6, att: float = 10.0", "new_qb: no start in the team's last 6 games (10+ attempts)", NS, ["om_newqb"],
     "om_newqb", U, "not registered: out of budget (RB Base input; an event definition)", ""),
    (O, 730, "n: int = 4)", "History.window: the team's last 4 games behind team_recent", NS,
     ["om_xcar_cq", "om_xtgt_cq", "om_xpts_cq", "om_xpts_q"], "om_x.*", D, R4 + " (PART_N is this window's value)", ""),
    (O, 1315, "imp / 22.0", "om_xpts_imp: implied total over 22.0", NS, ["om_xpts_imp_cq", "om_xpts_imp_q"], "om_xpts_imp.*", MO,
     "a unit scale: every reader standardises or splits on the column, so no served number moves", ""),
    (O, 1481, "NQ_VET_STARTS = 16", "NQ_VET_STARTS 16 (served 1)", "reports/research_2026_11_28.md", ["def_nq_late"], None, D,
     KD + ": derived and ON (derived_kdef)", ""),
    (O, 1575, "K_SEASONS = 3", "K_SEASONS 3, K_DECAY 0.7, K_SKILL_K 20, K_LONG_PRIOR, K_TEAM_GAMES 16, K_TEAM_PRIOR 8, "
     "K_BUCKET_D", "reports/research_k_2026_12.md", ["om_k_ppa"], None, D,
     KD + ": K_DECAY 0.45 and K_TEAM_GAMES 6 derived and ON, the rest stand", ""),
    # ---- model.py and matrix.py: the input builders the Base reads
    (M, 31, "HEALTHY_FLOOR = 0.20", "HEALTHY_FLOOR 0.20, HEALTHY_REL 0.60, SHARE_WINDOW 4, SHARE_WEIGHTS 4-3-2-1, "
     "PREV_SEASON_FACTOR 0.5, TEAM_WINDOW 5, MATCHUP_CAP 0.10", "CLAUDE.md rule 1", ["vol", "recent", "snap4", "opp_allowed"],
     "vol|recent|snap4|opp_allowed", D, KR + " group B; research_share_split.md, research_share_games.md "
     "(constants_status row 13)", ""),
    (M, 350, "0.75 * statistics.median(snaps)", "left-hurt game: snaps under 0.75 x his median", "rule 4 (code comment)",
     ["vol", "recent", "snap4"], "vol|recent|snap4", U, "not registered: out of budget (needs matrix rows rebuilt)", ""),
    (M, 359, "RB_CORE_SHARE = 0.30", "RB_CORE_SHARE 0.30, CORE_MIN_GAMES 3, NOISE_WEIGHT 0.5, SEASON_SHARE_BLEND 0.75",
     "CLAUDE.md rules 1 and 3", ["vol", "recent"], "vol|recent", D, KR + " group C; research_share_split.md "
     "(constants_status rows 13, 28)", ""),
    (MT, 317, "ALLOWED_WINDOW = 5", "ALLOWED_WINDOW 5, ALLOWED_K 3.0", "code comment (rule 1's window)", ["opp_allowed"],
     "opp_allowed", D, KR + " group B (measured, stands)", ""),
    (MT, 113, "SNAP_DEFAULT = 0.6", "SNAP_DEFAULT 0.6", "code comment", ["snap4"], "snap4", D,
     "reports/research_calib_season.md Part A (constants_status row 14)", ""),
    (MT, 382, "][:4]", "vacated: the team's last four games (and committee's, :452)", "docstring",
     ["vacated", "committee"], "vacated|committee", U, "added by task 1 (needs matrix rows rebuilt)", "MATRIX_TEAM4"),
    (MT, 390, "min(0.6,", "vacated cap 0.6 of team targets / carries", NS, ["vacated"], "vacated", U,
     "not registered: out of budget", ""),
    (MT, 458, "< 0.55", "committee: top back under 55% of RB carries", "docstring", ["committee"], "committee", U,
     "not registered: out of budget", ""),
    (MT, 487, "max(0.5, min(2.0, (l2 + 2.0) / (l6 + 2.0)))", "form_ratio: last 2 over last 6, +2.0, clipped 0.5-2.0", NS,
     ["form_ratio"], "form_ratio", MO, "form_ratio is in no FEATURES list and no Blend export", ""),
    # ---- blend_model.py: derived inputs
    (B, 59, '"w15_x": ("wind", 15.0)', "wind cut 15.0 mph of w15_x (WR, TE) and rw15i_x (RB, :88)",
     "reports/blendrb_round.md, wr_fix.md (the tested form, one cut)", [], "w15_x|rw15i_x", U,
     "added by task 1. Not own_model.W15_MPH (off): this Blend input is served", "BLEND_WEATHER_CUTS"),
    (B, 70, "VET_YEARS = 6.0", "VET_YEARS 6.0", "reports/wr_fix.md", [], "vet_x", U, "constants_status row 26: not done",
     "VET_YEARS"),
    (B, 114, "RAIN_X_MM = 1.0", "RAIN_X_MM 1.0 mm", "reports/research_rain_blend.md (one cut tested)", [], "rn1_x|rn1t_x", U,
     "added by task 1. The plan dropped it as switched off; RAIN_X_POS = (WR, TE) is ON (owner, 19 Dec 2026) and the "
     "exports carry both columns", "BLEND_WEATHER_CUTS"),
    # ---- fsg: the feature store
    (RO, 76, "HALF_LIFE = 4.0", "role.HALF_LIFE 4.0 games (h4 columns)", NS, [], "(p_pbp|p_tgt|p_car|p_trail|t)_.*_h4", U, "",
     "FSG_HALF_LIFE"),
    (RO, 260, "[-6:]", "p_role_*_l6: last 6 games (this season when 4+, else from last season), 3+ for the spread", NS, [],
     "p_role_.*", U, "not registered: out of budget (RB only)", ""),
    (PL, 148, 'W_HALF = (("h2", 2.0), ("h4", 4.0))', "player.W_HALF h2 2.0, h4 4.0 games", NS, [], "p_.*_h[24]", U, "",
     "FSG_HALF_LIFE"),
    (PL, 150, 'LAST = (("l1", 1), ("l4", 4))', "player.LAST l4 = 4 games (l1 is one game by definition)", NS, [], "p_.*_l4", U,
     "", "FSG_LAST_CAREER"),
    (PL, 153, "CAREER_SEASONS = 3", "player.CAREER_SEASONS 3", NS, [], "p_.*_c", U, "", "FSG_LAST_CAREER"),
    (PL, 300, "SHRUNK =", "SHRUNK: 15 targets, 20 carries / opportunities, 60 carries (the p_*_shr rates)",
     "code comment (the champion's constants)", [], "p_.*_shr", U, "not registered: out of budget (43 columns)", ""),
    (PL, 664, '("p_lvl_shr_k1", 1.0), ("p_lvl_shr_k0", 0.0)', "p_lvl_shr_k1 / _k0: the level at 1 and 0 games of prior", NS, [],
     "p_lvl_shr_k[01]", MO, "a family, not one value: the members weigh k = 0, 1 and SHRINK_K side by side", ""),
    (PL, 674, 'out["p_form_dev2"]', "last-2 window of p_form_dev2 and p_form_odev2 (:676); the twin of own_model.py:866", NS,
     [], "p_form_o?dev2", U, "added by task 1", "FSG_FORM_WINDOWS"),
    (PL, 677, "past[-3:]", "last-3 window of p_form_hot; the twin of own_model.py:907", NS, [], "p_form_hot", U,
     "added by task 1", "FSG_FORM_WINDOWS"),
    (PL, 680, "r24 = past[-24:]", "last-16 (:667) and last-24 bases of p_form_ew* and p_form_kal*", NS, [],
     "p_form_ew.*|p_form_kal.*", U, "not registered: out of budget (moves with LONG_WINDOW's answer at a rebuild)", ""),
    (SC, 101, "HL_CALLER = 16.0", "scheme.HL_CALLER 16 games, CALLER_K 200, PASS_K 300, EST_K 100", "code comments", [],
     "o_dpc_(man|sh1|blitz|cov_.*|pass_allowed_.*)|o_(man|sh1)_(est|best)", U,
     "the store's d_ columns reach a player row as the opponent's o_ columns", "FSG_SCHEME"),
    (SC, 104, "SPLIT_K, TPS_K, QB_K = 30.0, 150.0, 100.0", "scheme.SPLIT_K 30, TPS_K 150, QB_K 100", NS, [],
     "p_(ppt|cov|qbcov).*|p_tprr.*|p_rsh.*", U, "not registered: out of budget", ""),
    (SC, 106, "EST_MIN_LAB = 40", "scheme.EST_MIN_LAB 40, RIDGE 100, FTN_MIN_SEASONS 2 (the man/shell estimate's fit)", NS,
     [], "o_(man|sh1)_(est|best)", U, "not registered: out of budget", ""),
    (SC, 997, "/ 4.0)", "scheme oracle windows l3, l6, h4", NS, [], "o_oo_.*|d_oo_.*", MO,
     "scheme_oracle columns are usable = false: in no export", ""),
    (GA, 77, "COLD_F, WINDY_MPH = 40.0, 12.0", "game.COLD_F 40 F, WINDY_MPH 12 mph (climate flags)", NS, [],
     "g_wx_cold|g_wx_windy", U, "not registered: out of budget", ""),
    (GA, 78, "SHORT_REST = 6", "game.SHORT_REST 6 days", NS, [], "t_g_short_rest", U, "", "FSG_FLAGS"),
    (GA, 263, "tot >= 50 and abs(sp) <= 3.5", "g_shootout: total 50+ and spread within 3.5", NS, [], "g_shootout", U,
     "not registered: out of budget", ""),
    (GA, 306, "tsp >= 7", "t_g_fav7 / t_g_dog7: spread 7+", "CLAUDE.md rule 2 (BIG_FAVOURITE)", [], "t_g_fav7|t_g_dog7", U,
     "not registered: out of budget (model.BIG_FAVOURITE's own cut is derived: " + KR + " group C)", ""),
    (TE_, 110, 'ALL_W = ("l1", "l4", "l8", "s", "ps")', "team windows l1 / l4 / l8 (and DR_WIN n 4, 8, 17, :133)", NS, [],
     "[to]_.*_l[148]", U, "not registered: out of budget (a window family the members weigh; a derivation adds or "
     "drops a window)", ""),
    (TE_, 382, "LATE_WEEK = 13", "team.LATE_WEEK 13", NS, [], "t_state_elim_late", U, "", "FSG_FLAGS"),
    (AV, 125, "KEY_TSH, KEY_CSH = 0.20, 0.40", "avail.KEY_TSH 0.20, KEY_CSH 0.40", "CLAUDE.md (key teammate)", [],
     "a_mate_key_out|a_mate_qcore_sh", D, "reports/research_key_share.md round 2 (constants_status row 25: measured, "
     "stands)", ""),
    (AV, 126, "RAMP_PRE, RAMP_MAX = 4, 4", "avail.RAMP_PRE 4, RAMP_MAX 4", "research_return_ramp (code comment)", [],
     "a_ret_.*", U, "not registered: out of budget", ""),
    (AV, 127, "HURT_RATIO, HURT_USUAL = 0.6, 0.2", "avail.HURT_RATIO 0.6, HURT_USUAL 0.2", "research_news.healthy (code "
     "comment)", [], "a_hurt_.*", U, "not registered: out of budget", ""),
]

# Not input construction (one line each, left alone).
NOT_IN_SCOPE = [
    ("own_model.RIDGE, CALIB_EDGES, CALIB_MIN, CALIB_MODE, LAD_EPS, LAD_ITERS, FIT_MODE", "fit and calibration choices "
     "(constants_status row 14, reports/research_calib_season.md)"),
    ("own_model R4_VALUES, QB_VALUES and the fitted betas, mu, sd in every export", "fitted or already-derived values"),
    ("own_model.PE_K, PE_PAST_W, PLAYER_EFFECT", "a post-fit layer, switched off"),
    ("own_model.RANK_FRESH_DAYS 3, RANK_GATED_POS", "the owner's freshness rule (a gate, not a column)"),
    ("own_model om_pick cap 260 and DEFAULTS om_pick log(260), opp_allowed 1.0", "domain constants: the draft's length; "
     "the neutral ratio"),
    ("own_model.K_PTS", "the league's scoring, read live"),
    ("own_model SWITCH_MAX_LOSS, SWITCH_Z, SOUND_Z; protocol bars", "decision bars"),
    ("blend_model STARTER_TOP, STACK_ROWS, STACK_MIN, SHIFT_MIN, L2_PENALTY, RAIN_X_PENALTY, tree learning_rate, leaves, "
     "min_leaf, lam", "in-fit choices (the registration drops them)"),
    ("blend_model LEAN_*, HI_LINE_*, QB_LEAN_*", "post-fit leans, derived (reports/redo_r1_blend_leans.md, "
     "stage6_blend_cuts.md)"),
    ("blend_model EVENT_BASE, EVENT_TEAM, DERIVED_QUANTITY and the drift guards' bands", "live guards, not inputs"),
    ("matrix.VAC_MIN_SHARE 0.10, display.TONE_PCT, list lengths", "display gates (owner, 27 Dec 2026: 'Keep as shown')"),
    ("matrix.RZ_ZERO_FILL_POS, RZ10", "derived: reports/research_rz_window.md"),
    ("fsg/player.py UNPUB_SPARE 4, fsg/scheme.py FIRST_PART, FIRST_PRIOR_TARGET", "plumbing: how much history is kept "
     "or published, not a column's shape"),
    ("fsg/game.py TEAM_TZ, INTL, NEUTRAL_INTL", "facts (time zones, venues)"),
    ("fsg/cross.py", "no numeric constant builds a column (names and a field map only)"),
]


def base_readers(fields) -> str:
    out = []
    for p in OM.POSITIONS:
        hit = [f for f in fields if f in OM.FEATURES.get(p, [])]
        if hit:
            out.append(f"{p} ({', '.join(hit)})")
    return "; ".join(out) or "none"


def build():
    rows = []
    for i, (f, ln, find, const, src, fields, pat, status, note, idea) in enumerate(ROWS, 1):
        text = (ROOT / f).read_text().split("\n")[ln - 1]
        assert find in text, f"{f}:{ln} does not hold {find!r}: {text!r}"
        rows.append({"n": i, "where": f"{f}:{ln}", "constant": const, "source": src,
                     "reader_base": base_readers(fields), "reader_blend": RD.short(pat) if pat else "none",
                     "status": status, "citation": note, "idea": idea})
    return rows


def main():
    rows = build()
    counts = {s: sum(1 for r in rows if r["status"] == s) for s in (D, U, MO)}
    reg = sum(1 for r in rows if r["status"] == U and r["idea"])
    out = {"rows": rows, "counts": counts, "underived_registered": reg, "underived_left_over": counts[U] - reg,
           "not_in_scope": [{"what": a, "why": b} for a, b in NOT_IN_SCOPE]}
    (HERE / "inventory.json").write_text(json.dumps(out, indent=1) + "\n")
    print("| # | Where | Constant, today's value | Source | Base reader | Blend reader (served members) | Status | "
          "Citation or note | Idea |\n|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        print(f"| {r['n']} | `{r['where'].replace('scripts/', '')}` | {r['constant']} | {r['source']} | {r['reader_base']} | "
              f"{r['reader_blend']} | {r['status']} | {r['citation']} | {r['idea'] or '–'} |")
    print(f"\ncounts: {counts}; UNDERIVED registered {reg}, left over {counts[U] - reg}", file=sys.stderr)


if __name__ == "__main__":
    main()
