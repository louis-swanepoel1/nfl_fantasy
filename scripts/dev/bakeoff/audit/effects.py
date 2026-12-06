"""The audited effects: for each, the affected rows, the exposure used for the leftover test, and the move that
turns the effect off in both models' inputs (offline research; numpy).

A move returns {column: values over rows idx}; it is applied to the blend matrix (store columns) and to the
champion's legacy values alike, wherever the column exists. NaN means "as an unaffected row has it" (the store
leaves these columns empty off the event; L2 fills the fold mean, the trees take the missing branch).
Usage columns (om_*_c, om_xtgt_cq, p_* shares) are held: the audit asks how each model responds to the event's own
inputs on top of the usage it already sees, and the leftover test (rows.py) catches what is missing in total.

kind "flag": Delta = number(as is) - number(event off), on the affected rows.
kind "opp": every row's opponent inputs are set to the fold's training means (opp_allowed 1); Delta = as is -
            neutral, and the sensitivity is the slope of Delta on the exposure (opp_allowed - 1).
kind "game": the game moved +d / -d (spread with the total held, or the total with the spread held); the
             sensitivity is (number(+d) - number(-d)) / (2 d) points a point.
"""
from __future__ import annotations

import numpy as np

NAN = np.nan
REP = ["a_rep_qd", "a_rep_on", "a_rep_sev", "a_rep_prac", "a_rep_lim", "a_rep_full", "a_rep_noninj",
       "a_rep_body_ankle", "a_rep_body_concussion", "a_rep_body_foot", "a_rep_body_hamstring", "a_rep_body_illness",
       "a_rep_body_knee", "a_rep_body_other", "a_rep_body_soft", "a_rep_body_trunk", "a_rep_body_upper",
       "a_nw_r_q", "a_nw_r_lim"]
RET = ["a_nw_r_clean", "a_nw_r_conc", "a_nw_r_dfr", "a_nw_r_inj", "a_nw_r_ir", "a_nw_r_lim", "a_nw_r_long",
       "a_nw_r_noinj", "a_nw_r_prac", "a_nw_r_q", "a_nw_r_soft"]
OPP_PREFIX = ("q_cov_", "x_cov_", "x_q_cov", "x_sh_edge")


def _mate_off(F, i):
    pos_out = np.nan_to_num(F.get("a_mate_pos_out_sh")[i])
    act = F.store("a_room_act_sh")[i]
    best, best_act = F.store("a_room_best_sh")[i], F.store("a_room_best_act_sh")[i]
    out = {c: 0.0 for c in ("a_mate_out_n", "a_mate_out_tsh", "a_mate_out_csh", "a_mate_out_tsh_max",
                            "a_mate_out_new_tsh", "a_mate_out_new_csh", "a_mate_pos_out_sh", "a_mate_key_out",
                            "vacated")}
    out["a_room_act_sh"] = act + pos_out
    out["a_room_best_act_sh"] = np.fmax(best_act, best)
    return out


def _ret_off(F, i):
    out = {c: 0.0 for c in ("om_back", "a_back", "nw_r_inj", "nw_r_inj_shr", "x_a_r_inj_shr", "a_ret_back1",
                            "a_ret_on", "a_ret_served", "om_miss", "a_miss") + tuple(RET)}
    for c in ("a_ret_since", "a_ret_missed", "a_ret_gsnap", "a_ret_gsh", "a_ret_gsnap_d", "a_ret_gsh_d",
              "a_ret_gpts"):
        out[c] = NAN
    return out


def _new_team(F):
    nr = F.get("om_b_new_ramp")
    if not np.isnan(nr).all() and "om_b_new_ramp" in F.V:
        return nr > 0
    g, gc = F.store("p_gwt"), F.store("p_games_c_n")
    return (F.M.season >= 2021) & (g < 8) & (gc > g + 3)


def _rest_off(F, i, extra):
    opp_rest = F.store("t_g_opp_rest")[i]
    out = {"t_g_rest": 7.0, "t_g_rest_diff": 7.0 - opp_rest}
    out.update(extra)
    return out


def _qb_aff(F):
    d = np.nan_to_num(F.get("qb_good_delta"))
    a = (np.abs(d) >= 0.08) | (np.nan_to_num(F.store("q_swap")) == 1)
    if "om_newqb" in F.V:
        a |= np.nan_to_num(F.get("om_newqb")) == 1
    return a


def _role(F, up):
    dc = F.store("a_depth_chg")
    st = np.nan_to_num(F.get("om_b_snap_step"))
    jp = np.nan_to_num(F.get("om_b_snap_jump")) if "om_b_snap_jump" in F.V else np.zeros(F.M.n)
    if up:
        return (np.nan_to_num(dc) < 0) | (st > 0.15) | (jp > 0.15)
    return (np.nan_to_num(dc) > 0) | (st < -0.15) | (jp < -0.15)


def _flag(c):
    return lambda F: np.nan_to_num(F.get(c)) == 1


EFFECTS = [
    dict(name="mate_out", label="A key teammate out (20%+ targets / 40%+ carries)", kind="flag",
         aff=_flag("a_mate_key_out"), expo=lambda F: np.nan_to_num(F.get("a_mate_key_out")), move=_mate_off),
    dict(name="mate_ret", label="A core teammate returning", kind="flag",
         aff=_flag("a_mate_ret_core"), expo=lambda F: np.nan_to_num(F.get("a_mate_ret_core")),
         move=lambda F, i: {"a_mate_ret_sh": 0.0, "a_mate_ret_core": 0.0}),
    dict(name="qb_change", label="QB change (starter 0.08+ from recent QBs, last passer ruled out, new starter)",
         kind="flag", aff=_qb_aff, expo=lambda F: _qb_aff(F).astype(float),
         move=lambda F, i: {"qb_good_delta": 0.0, "q_swap": 0.0, "qb_up": 0.0, "om_qbdown": 0.0, "om_newqb": 0.0},
         rows_off={"qb_good_delta": 0.0}),
    dict(name="returner", label="He is back from an absence (om_back)", kind="flag",
         aff=_flag("om_back"), expo=lambda F: np.nan_to_num(F.get("om_back")), move=_ret_off),
    dict(name="listed_q", label="He is listed Questionable/Doubtful (and played)", kind="flag",
         aff=_flag("a_rep_qd"), expo=lambda F: np.nan_to_num(F.store("a_rep_qd")),
         move=lambda F, i: {c: 0.0 for c in REP}),
    dict(name="limited", label="Limited/DNP practice, no game status (played)", kind="flag",
         aff=lambda F: (np.nan_to_num(F.store("a_rep_lim")) == 1) & (np.nan_to_num(F.store("a_rep_qd")) == 0),
         expo=lambda F: ((np.nan_to_num(F.store("a_rep_lim")) == 1)
                         & (np.nan_to_num(F.store("a_rep_qd")) == 0)).astype(float),
         move=lambda F, i: {c: 0.0 for c in REP}),
    dict(name="wind", label="Wind 15+ mph", kind="flag", aff=lambda F: F.get("wind") >= 15,
         expo=lambda F: F.get("wind"), move=lambda F, i: {"wind": 5.0, "g_wx_windy": 0.0}),
    dict(name="cold", label="Freezing (under 32F)", kind="flag", aff=_flag("cold"),
         expo=lambda F: np.nan_to_num(F.get("cold")), move=lambda F, i: {"cold": 0.0, "g_wx_cold": 0.0}),
    dict(name="dome", label="Dome", kind="flag", aff=_flag("g_roof_dome"),
         expo=lambda F: np.nan_to_num(F.store("g_roof_dome")),
         move=lambda F, i: {"g_roof_dome": 0.0, "g_roof_out": 1.0, "g_roof_closed_prior": 0.0, "wind": 8.0}),
    dict(name="opp_def", label="Opponent defence vs the position (opp_allowed, 15%+ from average)", kind="opp",
         aff=lambda F: np.abs(F.get("opp_allowed") - 1.0) >= 0.15, expo=lambda F: F.get("opp_allowed") - 1.0),
    dict(name="home", label="Home game", kind="flag", aff=_flag("t_g_home"),
         expo=lambda F: np.nan_to_num(F.store("t_g_home")),
         move=lambda F, i: {"t_g_home": 0.0, "g_spread_home": -F.store("g_spread_home")[i],
                            "g_home_wp": 1.0 - F.store("g_home_wp")[i]}),
    dict(name="short_rest", label="Short week (rest under 6 days)", kind="flag", aff=_flag("short_rest"),
         expo=lambda F: np.nan_to_num(F.get("short_rest")),
         move=lambda F, i: _rest_off(F, i, {"short_rest": 0.0, "t_g_short_rest": 0.0, "g_thu": 0.0})),
    dict(name="off_bye", label="Coming off a bye", kind="flag", aff=_flag("t_g_bye_last"),
         expo=lambda F: np.nan_to_num(F.store("t_g_bye_last")),
         move=lambda F, i: _rest_off(F, i, {"t_g_bye_last": 0.0})),
    dict(name="new_team", label="New team (under 8 games with it, 3+ elsewhere)", kind="flag", aff=_new_team,
         expo=lambda F: _new_team(F).astype(float),
         move=lambda F, i: {"om_b_new_ramp": 0.0, "a_ros_team_chg": 0.0, "p_gwt": F.store("p_games_c_n")[i],
                            "p_gwt_s": F.store("p_games_s_n")[i]}),
    dict(name="role_up", label="Role up (depth promotion or snap step/jump +0.15)", kind="flag",
         aff=lambda F: _role(F, True), expo=lambda F: _role(F, True).astype(float),
         move=lambda F, i: {"a_depth_chg": 0.0, "a_depth_new": 0.0, "om_b_snap_step": 0.0, "om_b_snap_jump": 0.0}),
    dict(name="role_down", label="Role down (depth demotion or snap step/jump -0.15)", kind="flag",
         aff=lambda F: _role(F, False), expo=lambda F: _role(F, False).astype(float),
         move=lambda F, i: {"a_depth_chg": 0.0, "a_depth_new": 0.0, "om_b_snap_step": 0.0, "om_b_snap_jump": 0.0}),
    dict(name="spread", label="Spread, total held (|spread| 7+)", kind="game", d=(1.5, -1.5),
         aff=lambda F: np.abs(F.get("spread")) >= 7, expo=lambda F: F.get("spread")),
    dict(name="total", label="Game total, spread held (total <= 40 or 50+)", kind="game", d=(2.5, 2.5),
         aff=lambda F: (F.store("g_total") <= 40) | (F.store("g_total") >= 50), expo=lambda F: F.store("g_total")),
]
BY = {e["name"]: e for e in EFFECTS}


def opp_cols(M):
    return [c for c, g in zip(M.cols, M.groups) if g in ("team_def", "scheme_def") or c.startswith(OPP_PREFIX)]


def apply_X(X, ci, idx_local, vals):
    """vals {col: scalar or array over idx_local} written into X (a float64 copy) where the column exists."""
    for c, v in vals.items():
        if c in ci:
            X[idx_local, ci[c]] = v
    return X


def game_moved(X, ci, d_imp, d_opp):
    """X (float64 copy) with the team's implied total +d_imp and the opponent's +d_opp, every derived game column
    moved as in lines/pd.moved. Returns (X, mv) with mv's implied/spread/total/ratio for the legacy inputs."""
    from pd import WP_SLOPE
    g = lambda c: X[:, ci[c]]  # noqa: E731
    imp0, opp0, sp0 = g("t_g_implied").copy(), g("t_g_opp_implied").copy(), g("t_g_spread").copy()
    imp, opp = imp0 + d_imp, opp0 + d_opp
    tot, sp = imp + opp, imp - opp
    home = g("t_g_home") == 1

    def put(c, v):
        if c in ci:
            X[:, ci[c]] = v
    put("t_g_implied", imp); put("implied", imp); put("t_g_opp_implied", opp); put("g_total", tot)  # noqa: E702
    put("total", tot - 44.0); put("t_g_spread", sp); put("spread", sp)  # noqa: E702
    put("g_spread_home", np.where(home, sp, -sp)); put("g_spread_abs", np.abs(sp))  # noqa: E702
    put("t_g_dog7", (sp <= -7).astype(float)); put("t_g_fav7", (sp >= 7).astype(float))  # noqa: E702
    put("g_shootout", ((tot >= 50) & (np.abs(sp) <= 3.5)).astype(float))
    wp0 = np.clip(g("t_g_wp"), 1e-4, 1 - 1e-4)
    wp = 1.0 / (1.0 + np.exp(-(np.log(wp0 / (1 - wp0)) + WP_SLOPE * (sp - sp0))))
    put("t_g_wp", wp); put("g_home_wp", np.where(home, wp, 1 - wp))  # noqa: E702
    ratio = imp / np.maximum(imp0, 1.0)
    for c in ("li", "t_g_li"):
        if c in ci:
            X[:, ci[c]] = X[:, ci[c]] + np.log(ratio)
    for c in ("opp_x_imp", "om_opp_x_imp", "om_xpts_imp_cq", "om_xpts_imp_q"):
        if c in ci:
            X[:, ci[c]] = X[:, ci[c]] * ratio
    if "snap_x_imp" in ci and "snap4" in ci:
        X[:, ci["snap_x_imp"]] = X[:, ci["snap4"]] * imp
    return X, {"imp": imp, "sp": sp, "tot": tot, "ratio": ratio}


def legacy_game(V, idx, mv):
    out = {"implied": mv["imp"], "spread": mv["sp"], "total": mv["tot"] - 44.0}
    if "li" in V:
        out["li"] = V["li"][idx] + np.log(mv["ratio"])
    if "snap4" in V:
        out["snap_x_imp"] = V["snap4"][idx] * mv["imp"]
    for n in ("opp_x_imp", "om_xpts_imp_cq", "om_xpts_imp_q", "om_opp_x_imp"):
        if n in V:
            out[n] = V[n][idx] * mv["ratio"]
    return {n: v for n, v in out.items() if n in V}
