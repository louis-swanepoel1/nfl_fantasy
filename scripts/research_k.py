"""Research, Dec 2026: closing own_model's kicker gap to the matrix (offline; numpy).
Writes reports/research_k_2026_12.json; the write-up is reports/research_k_2026_12.md.

    python scripts/research_k.py [--only decomp drive mix weather acc xp opp new xpts combo wired full fit]

K runs on our own model by the owner's rule but trailed the matrix's live K design (our kicker
model + Sleeper's projection) by -0.35% pooled 2021-26. League kicker scoring is distance-weighted
(3 to 39 yards, 4 for 40-49, 5 for 50+, a miss -1), so points = field-goal tries x the distance mix x
how often he makes them + extra points.

Every test is own_model (no Sleeper input) walked rolling origin 2021-26 (each week fitted only on
earlier weeks) against own_model as is, on identical graded rows, paired and clustered by team-game,
seasons pooled at equal weight; the verdict is own_model.adopt_verdict (the 2-SE path, or the
sound-and-not-harmful path). The no-change control must score exactly 0 +- 0.

Inputs (scripts/k_pbp.py, nflverse play-by-play, point-in-time: only games before the week):
  team drive model  the offense's drives reaching the 40 a game, the share that end in a field-goal
                    try (stalls) or a TD, with what the opponent's defense allowed: expected tries
  distance mix      the team's share of 50+ tries, the kicker's (leg), 4th-down go rates in range
  accuracy          the kicker's make skill over the league's make curve by distance, shrunk
  expected points   tries x (distance mix x make chance x 3/4/5 - misses) + expected XPs
  weather/dome      wind, cold and dome x the long-try share
  new kicker        games kicked, new to the team
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import calibrate as C  # noqa: E402
import k_pbp as KP  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import protocol as P  # noqa: E402
import research_matchup as RM  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

OUT = ROOT / "reports" / "research_k_2026_12.json"
KPOS = ("K",)
BUCKET_D = (32.0, 44.5, 53.0)   # a typical try's distance in each bucket (2020-25 league)


def log(*a):
    print(*a, flush=True)


def scoring() -> dict:
    """The league's kicker scoring from the cached Sleeper league (falls back to the stated rules)."""
    try:
        cfg = json.loads((ROOT / "config.json").read_text())
        p = CACHE / f"sleeper_league_{cfg['league_id']}.json"
        if p.exists():
            s = json.loads(p.read_text()).get("scoring_settings") or {}
            return {"b0": s.get("fgm_30_39", 3.0), "b1": s.get("fgm_40_49", 4.0), "b2": s.get("fgm_50p", 5.0),
                    "miss": s.get("fgmiss", -1.0), "xp": s.get("xpm", 1.0), "xpmiss": s.get("xpmiss", -1.0)}
    except Exception:  # noqa: BLE001
        pass
    return {"b0": 3.0, "b1": 4.0, "b2": 5.0, "miss": -1.0, "xp": 1.0, "xpmiss": -1.0}


# ---------------------------------------------------------------------------
# Columns
# ---------------------------------------------------------------------------
_IDS = None


def kicker_id(r: dict) -> str:
    """The row's gsis id (packed rows carry only the Sleeper id: DynastyProcess's map)."""
    global _IDS
    if r.get("gsis"):
        return r["gsis"]
    if _IDS is None:
        _IDS = E.sleeper_to_gsis()
    return _IDS.get(r.get("sleeper_id") or "") or ""


def k_columns(ctx, kr: KP.KRates, sc: dict, n=16, k=4.0, k_att=20.0) -> dict:
    """{name: column} for K rows (zeros elsewhere)."""
    D = ctx.D
    names = ["k_r40", "k_stall", "k_tdr", "k_or40", "k_ostall", "k_otdr", "k_xr40", "k_xstall", "k_xfga",
             "k_xfga_t", "k_sh50", "k_sh40", "k_ksh50", "k_go", "k_gol", "k_fgl", "k_skill", "k_skill_n",
             "k_ppa", "k_xfgpts", "k_xfgpts_t", "k_xp", "k_xxp", "k_xpts", "k_xpts_t", "k_two",
             "k_games", "k_new", "k_fga_g", "k_ofga_g", "k_dist", "k_ppa_noskill", "k_xpts_imp"]
    out = {x: np.zeros(D.n) for x in names}
    for i in np.where(D.pos == "K")[0]:
        r = D.rows[i]
        s, w, team, opp = r["season"], r["week"], r["team"], ctx.opp[i]
        to = kr.team(team, s, w, n=n, k=k, side="off")
        od = kr.team(opp, s, w, n=n, k=k, side="def") if opp else None
        lg = kr.team("__league__", s, w, n=n, k=k, side="off")   # no games: the league's rates
        kk = kr.kicker(kicker_id(r), s, w, k_att=k_att)
        a, b = kr.curve(s)
        xr40 = to["r40_g"] * (od["r40_g"] / lg["r40_g"] if od else 1.0)
        xstall = to["r40_fg"] * (od["r40_fg"] / lg["r40_fg"] if od else 1.0)
        xtdr = to["r40_td"] * (od["r40_td"] / lg["r40_td"] if od else 1.0)
        sh2, sh1 = to["sh2"], to["sh1"]
        # his leg: blend the team's long share with his own (coach trust follows the kicker)
        sh2k = 0.5 * sh2 + 0.5 * kk["sh50"]
        shares = (max(1.0 - sh1 - sh2k, 0.0), sh1, sh2k)
        pts = (sc["b0"], sc["b1"], sc["b2"])

        def ppa(skill):
            return sum(sh * (p_ * pt + (1 - p_) * sc["miss"])
                       for sh, pt, p_ in ((sh_, pt_, KP.p_make(a, b, d, skill)) for sh_, pt_, d in
                                          zip(shares, pts, BUCKET_D)))
        p_skill, p_none = ppa(kk["skill"]), ppa(0.0)
        xfga = xr40 * xstall
        xtd = xr40 * xtdr + max(to["td_g"] - to["r40_g"] * to["r40_td"], 0.0)   # TDs from outside the 40 too
        xp_pts = xtd * (1 - to["two_r"]) * (kk["xp"] * sc["xp"] + (1 - kk["xp"]) * sc["xpmiss"])
        imp = r.get("implied") or 22.0
        vals = {"k_r40": to["r40_g"], "k_stall": to["r40_fg"], "k_tdr": to["r40_td"],
                "k_or40": od["r40_g"] if od else lg["r40_g"], "k_ostall": od["r40_fg"] if od else lg["r40_fg"],
                "k_otdr": od["r40_td"] if od else lg["r40_td"], "k_xr40": xr40, "k_xstall": xstall,
                "k_xfga": xfga, "k_xfga_t": to["r40_g"] * to["r40_fg"], "k_sh50": sh2, "k_sh40": sh1,
                "k_ksh50": kk["sh50"], "k_go": to["f4_go"], "k_gol": to["f4l_go"], "k_fgl": to["f4l_fg"],
                "k_skill": kk["skill"], "k_skill_n": kk["n_fg"], "k_ppa": p_skill, "k_ppa_noskill": p_none,
                "k_xfgpts": xfga * p_skill, "k_xfgpts_t": to["r40_g"] * to["r40_fg"] * p_skill,
                "k_xp": kk["xp"], "k_xxp": xp_pts, "k_xpts": xfga * p_skill + xp_pts,
                "k_xpts_t": to["r40_g"] * to["r40_fg"] * p_skill + to["td_g"] * (1 - to["two_r"]) * kk["xp"],
                "k_two": to["two_r"], "k_games": min(kk["games"], 40), "k_new": 1.0 if kk["games"] == 0 else 0.0,
                "k_fga_g": to["fga_g"], "k_ofga_g": od["fga_g"] if od else lg["fga_g"], "k_dist": to["dist"],
                "k_xpts_imp": (xfga * p_skill + xp_pts) * imp / 22.0}
        for x, v in vals.items():
            out[x][i] = v
    # weather x distance
    wind, cold, dome = (ctx.cols.col(x) for x in ("wind", "cold", "dome"))
    out["k_wind_sh50"] = wind * out["k_sh50"]
    out["k_wind_ksh50"] = wind * out["k_ksh50"]
    out["k_cold_sh50"] = cold * out["k_sh50"]
    out["k_dome_sh50"] = dome * out["k_sh50"]
    out["k_wind_ppa"] = wind * out["k_ppa"]
    out["k_wind2"] = np.maximum(wind - 10.0, 0.0)
    out["k_imp2"] = ctx.cols.col("implied") ** 2
    return out


def team_first(ctx) -> np.ndarray:
    """1 on a kicker's first row for his team (his earlier rows were for another team, or none)."""
    D = ctx.D
    seen = {}
    out = np.zeros(D.n)
    order = sorted(np.where(D.pos == "K")[0], key=lambda i: (D.season[i], D.week[i]))
    for i in order:
        r = D.rows[i]
        g = kicker_id(r) or r.get("name")
        if seen.get(g) != r["team"]:
            out[i] = 1.0
        seen[g] = r["team"]
    return out


# ---------------------------------------------------------------------------
# Decomposition of own vs live
# ---------------------------------------------------------------------------
def terciles(x, m):
    q = np.quantile(x[m], [1 / 3, 2 / 3])
    return [("low", x <= q[0]), ("mid", (x > q[0]) & (x <= q[1])), ("high", x > q[1])], q


def decomp(ctx, live, kc) -> dict:
    D, own = ctx.D, ctx.a
    m = ctx.scored & (D.pos == "K") & ~np.isnan(live)
    tot = C.compare(D, live, own, m)
    d_all = (np.abs(live - D.actual) - np.abs(own - D.actual))   # + = own better
    tot_sum = d_all[m].sum()
    log(f"K own vs live (rows pooled, unweighted): {tot}")
    cols = ctx.cols
    spread = cols.col("spread")
    slices = {}

    def add(group, name, mask):
        mm = m & mask
        if not mm.any():
            return
        c = C.compare(D, live, own, mm)
        c["share_of_gap"] = round(float(d_all[mm].sum() / tot_sum), 3) if tot_sum else None
        c["bias_own"] = round(float(np.mean(own[mm] - D.actual[mm])), 3)
        c["bias_live"] = round(float(np.mean(live[mm] - D.actual[mm])), 3)
        slices.setdefault(group, {})[name] = c

    for nm, x in (("implied", cols.col("implied")), ("total", cols.col("total")),
                  ("kicker skill", kc["k_skill"]), ("kicker 50+ share (leg)", kc["k_ksh50"]),
                  ("team 50+ share", kc["k_sh50"]), ("team stall rate (FG/drive in range)", kc["k_stall"]),
                  ("team TD rate in range", kc["k_tdr"]), ("team drives in range/g", kc["k_r40"]),
                  ("opp stall rate allowed", kc["k_ostall"]), ("opp drives in range allowed/g", kc["k_or40"]),
                  ("own projection", own), ("live - own", live - own)):
        tt, q = terciles(x, m)
        for lab, mk in tt:
            add(nm, f"{lab} (cut {q[0]:.2f}/{q[1]:.2f})" if lab == "low" else lab, mk)
    add("dome", "dome", cols.col("dome") > 0.5)
    add("dome", "outdoor", cols.col("dome") < 0.5)
    w = cols.col("wind")
    add("weather", "wind 15+", (w >= 15))
    add("weather", "wind 10-14", (w >= 10) & (w < 15))
    add("weather", "wind < 10", w < 10)
    add("weather", "freezing", cols.col("cold") > 0.5)
    add("script", "favoured by 7+", spread >= 7)   # row spread: + = favoured
    add("script", "favoured by 0.5-6.5", (spread > 0) & (spread < 7))
    add("script", "underdog or pick", spread <= 0)
    first = team_first(ctx)
    add("kicker", "first game for his team", first > 0)
    add("kicker", "< 8 games kicked (3 seasons)", kc["k_games"] < 8)
    add("kicker", "8+ games kicked", kc["k_games"] >= 8)
    for a_, b_ in ((2, 4), (5, 9), (10, 14), (15, 18)):
        add("week", f"weeks {a_}-{b_}", (D.week >= a_) & (D.week <= b_))
    for Y in E.TARGETS:
        add("season", str(Y), D.season == Y)
    # Which inputs does Sleeper's information (live - own) load on, and which explain own's residual?
    names = ["implied", "total", "spread", "dome", "wind", "cold"]
    assoc = {}
    gap = live - own
    res = D.actual - own
    for nm in names + sorted(kc):
        x = cols.col(nm) if nm in names else kc[nm]
        xm = x[m]
        if np.std(xm) == 0:
            continue
        assoc[nm] = {"r_gap": round(float(np.corrcoef(xm, gap[m])[0, 1]), 3),
                     "r_resid_own": round(float(np.corrcoef(xm, res[m])[0, 1]), 3),
                     "r_resid_live": round(float(np.corrcoef(xm, (D.actual - live)[m])[0, 1]), 3)}
    # Level: how far apart, and who is closer when they disagree by a point or more
    big = m & (np.abs(gap) >= 1.0)
    level = {"mean_gap": round(float(np.mean(gap[m])), 3), "sd_gap": round(float(np.std(gap[m])), 3),
             "rows_1pt_apart": int(big.sum()),
             "live_closer_when_apart": round(float(np.mean(np.abs(live[big] - D.actual[big]) < np.abs(own[big] - D.actual[big]))), 3),
             "mae_own": round(float(np.mean(np.abs(res[m]))), 4), "mae_live": round(float(np.mean(np.abs((D.actual - live)[m]))), 4),
             "under_own": round(float(np.mean(D.actual[m] < own[m])), 3),
             "under_live": round(float(np.mean(D.actual[m] < live[m])), 3)}
    return {"total": tot, "slices": slices, "assoc": assoc, "level": level}


def print_decomp(dd):
    log(f"level: {dd['level']}")
    for g, sl in dd["slices"].items():
        log(f"-- {g}")
        for nm, c in sl.items():
            log(f"   {nm:34s} n {c['n']:5d}  own vs live {100 * (c.get('pct') or 0):+6.2f}% z {c.get('z')}  "
                f"share {c.get('share_of_gap')}  bias own {c['bias_own']:+.2f} live {c['bias_live']:+.2f}")
    log("-- association (r): with live-own, with own's residual, with live's residual")
    for nm, a in sorted(dd["assoc"].items(), key=lambda t: -abs(t[1]["r_gap"])):
        log(f"   {nm:16s} gap {a['r_gap']:+.3f}  resid own {a['r_resid_own']:+.3f}  resid live {a['r_resid_live']:+.3f}")


# ---------------------------------------------------------------------------
# Candidates
# ---------------------------------------------------------------------------
def add_k(names):
    return lambda p: OM.FEATURES[p] + ([n for n in names if n not in OM.FEATURES[p]] if p == "K" else [])


def repl_k(names):
    return lambda p: list(names) if p == "K" else OM.FEATURES[p]


SOUND = {
    "drive": "a kicker's tries are drives that stall in range: his offense's drives reaching the 40 x the share "
             "ending in a field-goal try, with what the opponent's defense allows (2020-26 play-by-play)",
    "mix": "league scoring pays 3/4/5 by distance: the share of 50+ tries (team and kicker leg, coach 4th-down "
           "choices) moves points a try",
    "weather": "wind and cold shorten range and lower long-try make rates; a dome removes both",
    "acc": "make rates differ by kicker beyond the league curve by distance",
    "xp": "extra points are about a third of kicker points: expected TDs x his XP rate x (1 - two-point tries)",
    "opp": "the opponent's red-zone defense decides whether a drive in range ends in a TD or a field goal",
    "new": "a kicker new to his team or with few games has little history behind his residual",
    "xpts": "expected kicker points built from components: tries x points a try + expected XPs",
}


def judge_vs_live(ctx, live, pred, name):
    D = ctx.D
    tab = E.by_pos_season(D, live, pred, positions=KPOS)
    pl = tab["K"]["pooled"]
    return {"pct": pl["pct"], "z": pl["z"],
            "season_pct": {int(Y): d.get("pct") for Y, d in tab["K"]["seasons"].items()},
            "switch": OM.switch_verdict(tab["K"]["seasons"])["switch"]}


def family_runs(ctx, live, kc) -> dict:
    first = team_first(ctx)
    ov = dict(kc)
    ov["k_first"] = first
    runs = {
        "drive": [("team drives in range + stall", ["k_r40", "k_stall"]),
                  ("team expected tries (drives x stall)", ["k_xfga_t"]),
                  ("expected tries, team x opponent", ["k_xfga"]),
                  ("expected tries + TD rate", ["k_xfga", "k_tdr"]),
                  ("drives, stall, TD rate (team + opp)", ["k_r40", "k_stall", "k_tdr", "k_or40", "k_ostall"]),
                  ("field-goal tries a game (16, k4)", ["k_fga_g"])],
        "mix": [("team 50+ share", ["k_sh50"]), ("team 40-49 + 50+ shares", ["k_sh40", "k_sh50"]),
                ("kicker 50+ share (leg)", ["k_ksh50"]), ("4th-down go rate in range", ["k_go", "k_gol"]),
                ("long-zone FG rate (coach)", ["k_fgl"]), ("mean try distance", ["k_dist"]),
                ("points a try (mix x accuracy)", ["k_ppa"])],
        "weather": [("wind x team 50+ share", ["k_wind_sh50"]), ("wind x kicker 50+ share", ["k_wind_ksh50"]),
                    ("cold x 50+ share", ["k_cold_sh50"]), ("dome x 50+ share", ["k_dome_sh50"]),
                    ("wind over 10 (hinge)", ["k_wind2"]), ("wind x points a try", ["k_wind_ppa"])],
        "acc": [("kicker skill (k 20 attempts)", ["k_skill"]), ("skill + attempts", ["k_skill", "k_skill_n"])],
        "xp": [("expected XP points", ["k_xxp"]), ("kicker XP rate", ["k_xp"]), ("two-point rate", ["k_two"]),
               ("implied squared", ["k_imp2"])],
        "opp": [("opp drives in range allowed + stall allowed", ["k_or40", "k_ostall"]),
                ("opp stall allowed", ["k_ostall"]), ("opp TD rate allowed in range", ["k_otdr"]),
                ("opp FG tries allowed a game", ["k_ofga_g"])],
        "new": [("games kicked", ["k_games"]), ("new to the league", ["k_new"]), ("first game for team", ["k_first"])],
        "xpts": [("expected FG points", ["k_xfgpts"]), ("expected kicker points", ["k_xpts"]),
                 ("expected kicker points (team only)", ["k_xpts_t"]), ("expected FG points + XP", ["k_xfgpts", "k_xxp"]),
                 ("expected kicker points x implied", ["k_xpts_imp"])],
    }
    for ka in (10.0, 40.0, 80.0):
        for x, v in k_skill_cols(ctx, ka).items():
            ov[f"{x}_a{ka:g}"] = v
    imp = ctx.cols.col("implied")
    ov["k_imp_hi"] = np.maximum(imp - 24.0, 0.0)
    ov["k_imp_lo"] = np.maximum(20.0 - imp, 0.0)
    runs["combo"] = [("implied squared + skill", ["k_imp2", "k_skill"]),
                     ("implied squared + points a try", ["k_imp2", "k_ppa"]),
                     ("implied squared + skill + points a try", ["k_imp2", "k_skill", "k_ppa"]),
                     ("log implied vs week (li)", ["li"]), ("li + skill", ["li", "k_skill"]),
                     ("implied hinges 20/24", ["k_imp_hi", "k_imp_lo"]),
                     ("implied hinge 24+", ["k_imp_hi"]),
                     ("skill, k 10", ["k_skill_a10"]), ("skill, k 40", ["k_skill_a40"]), ("skill, k 80", ["k_skill_a80"]),
                     ("implied squared + skill k 40", ["k_imp2", "k_skill_a40"]),
                     ("implied squared + skill + expected tries", ["k_imp2", "k_skill", "k_xfga"]),
                     ("implied squared + skill + 50+ share", ["k_imp2", "k_skill", "k_sh50"])]
    return runs, ov


_KR = None


def wired_cols(ctx) -> dict:
    """om_k_* columns from own_model.add_k on copies of the rows (History from the cached weekly stats)."""
    hist = E.history_from_cache()
    ids = E.sleeper_to_gsis()
    rows = [dict(r) for r in ctx.D.rows]
    by = {}
    for r in rows:
        by.setdefault((r["season"], r["week"]), []).append(r)
    for rs in by.values():
        OM.add_k(rs, hist, lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or ""))
    return {n: np.array([OM.value(r, n) for r in rows], float) for n in OM._K_IN}


OLD_K = ["model", "implied", "dome", "wind", "cold"]   # own_model's K inputs before Dec 2026


def full_check(ctx, live) -> dict:
    """own_model as wired (ctx.a, rows rebuilt with own_model.add_k) against the K inputs before;
    both against the matrix's live design; the wired model's weights; 2026 week by week."""
    D = ctx.D
    if "om_k_ppa" not in OM.FEATURES["K"]:
        raise SystemExit("own_model.FEATURES['K'] isn't wired yet")
    old = ctx.walk(repl_k(OLD_K), KPOS)
    tab = E.by_pos_season(D, old, ctx.a, positions=KPOS)
    v = OM.adopt_verdict(tab["K"]["seasons"], None, SOUND["mix"] + "; " + SOUND["xp"])
    out = {"before_to_wired": {"pooled": tab["K"]["pooled"], "adopt": v["adopt"], "path": v["path"],
                               "two_se": v["two_se"], "wins_or_ties": v["wins_or_ties"],
                               "seasons": {int(Y): {"pct": d.get("pct"), "z": P._z(d)} for Y, d in tab["K"]["seasons"].items()}},
           "before_vs_live": judge_vs_live(ctx, live, old, ""), "wired_vs_live": judge_vs_live(ctx, live, ctx.a, "")}
    sw = OM.switch_verdict(E.by_pos_season(D, live, ctx.a, positions=KPOS)["K"]["seasons"])
    out["switch_verdict"] = {"switch": sw["switch"], "reasons": sw["reasons"], "wins_or_ties": sw["wins_or_ties"]}
    log(E.fmt(tab, "K inputs before -> wired"))
    log(E.fmt(E.by_pos_season(D, live, ctx.a, positions=KPOS), "live -> wired"))
    log(f"verdict {v['path']} {v['reasons'] or v['two_se']}; switch {sw['switch']} {sw['reasons']}")
    wk = {}
    m = ctx.scored & (D.pos == "K") & (D.season == P.CURRENT)
    for w in sorted(set(D.week[m].tolist())):
        c = C.compare(D, old, ctx.a, m & (D.week == w))
        wk[int(w)] = {"n": c["n"], "gain": c["gain"], "pct": c["pct"]}
    out["weeks_current"] = wk
    mfit = OM.fit(D.rows, "K", P.CURRENT)
    out["weights"] = {n: round(float(b), 3) for n, b in zip(mfit["names"], mfit["beta"][1:])} if mfit else {}
    out["weights_sd"] = {n: round(float(x), 3) for n, x in zip(mfit["names"], mfit["sd"])} if mfit else {}
    kk = ctx.scored & (D.pos == "K")
    out["under_share"] = round(float(np.mean(D.actual[kk] < ctx.a[kk])), 3)
    out["ppa_mean"] = round(float(np.nanmean(ctx.cols.col("om_k_ppa")[kk])), 3)
    out["ppa_sd"] = round(float(np.nanstd(ctx.cols.col("om_k_ppa")[kk])), 3)
    log(f"weights (pts per SD): {out['weights']}; sd {out['weights_sd']}; share under: {out['under_share']}; "
        f"ppa mean {out['ppa_mean']} sd {out['ppa_sd']}")
    return out


def wired_slices(ctx, pred, kc) -> dict:
    """Where the wired change moves own_model (gain + = wired better), pooled rows 2021-26."""
    D = ctx.D
    m = ctx.scored & (D.pos == "K")
    out = {}
    for nm, x in (("kicker skill", kc["k_skill"]), ("implied", ctx.cols.col("implied"))):
        tt, q = terciles(x, m)
        for lab, mk in tt:
            out[f"{nm}: {lab}"] = C.compare(D, ctx.a, pred, m & mk)
    return out


def k_skill_cols(ctx, k_att: float) -> dict:
    """k_skill and k_ppa recomputed with another shrinkage (attempts of league evidence)."""
    kc = k_columns(ctx, _KR, scoring(), k_att=k_att)
    return {"k_skill": kc["k_skill"], "k_ppa": kc["k_ppa"]}


def target_mask(ctx, kc, fam):
    if fam == "weather":
        return (ctx.cols.col("wind") >= 12) | (ctx.cols.col("cold") > 0.5)
    if fam == "new":
        return kc["k_games"] < 8
    return None


# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=None)
    a = ap.parse_args()
    t = time.time()
    ctx = RM.Ctx()
    c = ctx.judge("control", ctx.a.copy(), KPOS, store=False, quiet=True)
    assert all(not (d["pooled"]["pct"] or 0) and not (d["pooled"]["z"] or 0) for d in c["positions"].values()), \
        "control must be 0 +- 0"
    base = E.baselines(ctx.D, log)
    live = base["preds"]["live"]
    global _KR
    kr = _KR = KP.load(CACHE, range(2020, P.CURRENT + 1), CACHE / "pbp_raw")
    sc = scoring()
    log(f"scoring {sc}")
    kc = k_columns(ctx, kr, sc)
    log(f"context + columns ({time.time() - t:.0f}s)")
    res = json.loads(OUT.read_text()) if OUT.exists() else {}
    res["control"] = {"K": {"pct": 0.0, "z": 0.0}}
    okey = "own_vs_live" + ("_after" if "om_k_ppa" in OM.FEATURES["K"] else "")
    res[okey] = judge_vs_live(ctx, live, ctx.a, "own")
    log(f"own vs live: {res[okey]}")
    want = lambda f: a.only is None or f in a.only  # noqa: E731
    if want("decomp"):
        dd = decomp(ctx, live, kc)
        print_decomp(dd)
        res["decomp" if "om_k_ppa" not in OM.FEATURES["K"] else "decomp_after"] = dd
    runs, ov = family_runs(ctx, live, kc)
    tests = res.setdefault("tests", {})
    for fam, lst in runs.items():
        if not want(fam):
            continue
        for label, names in lst:
            pred = ctx.walk(add_k(names), KPOS, override=ov)
            key = ("on wired: " if "om_k_ppa" in OM.FEATURES["K"] else "") + f"{fam}: {label}"
            v = ctx.judge(key, pred, KPOS, sound=SOUND.get(fam), target=target_mask(ctx, kc, fam))
            v["vs_live"] = judge_vs_live(ctx, live, pred, label)
            v["inputs"] = names
            tests[key] = v
            log(f"      vs live {100 * (v['vs_live']['pct'] or 0):+.2f}% z {v['vs_live']['z']}")
    if want("wired"):   # the inputs as own_model computes them (weekly stats, own_model.add_k)
        wc = wired_cols(ctx)
        for label, names in (("om_k_imp2 + om_k_ppa (own_model.add_k)", ["om_k_imp2", "om_k_ppa"]),
                             ("om_k_ppa", ["om_k_ppa"]), ("om_k_imp2", ["om_k_imp2"])):
            pred = ctx.walk(add_k(names), KPOS, override=wc)
            v = ctx.judge(f"wired: {label}", pred, KPOS, sound=SOUND["mix"] + "; " + SOUND["xp"])
            v["vs_live"] = judge_vs_live(ctx, live, pred, label)
            v["inputs"] = names
            tests[f"wired: {label}"] = v
            log(f"      vs live {100 * (v['vs_live']['pct'] or 0):+.2f}% z {v['vs_live']['z']}")
            if label.startswith("om_k_imp2 + "):
                res["wired_vs_live_table"] = E.fmt(E.by_pos_season(ctx.D, live, pred, positions=KPOS), "live -> wired")
                log(res["wired_vs_live_table"])
                res["wired_slices"] = wired_slices(ctx, pred, kc)
    if want("full"):   # rows rebuilt from raw at today's FIELDS_VERSION; the wired model vs the one before
        res["full"] = full_check(ctx, live)
    if want("fit"):
        for rm in (0.25, 3.0, 10.0):
            pred = ctx.walk(lambda p: OM.FEATURES[p], KPOS, opts={"ridge_mult": rm})
            v = ctx.judge(f"fit: ridge x{rm:g}", pred, KPOS)
            v["vs_live"] = judge_vs_live(ctx, live, pred, "")
            tests[f"fit: ridge x{rm:g}"] = v
        for drop in ("dome", "wind", "cold", "implied"):
            names = [n for n in OM.FEATURES["K"] if n != drop]
            pred = ctx.walk(repl_k(names), KPOS)
            v = ctx.judge(f"fit: without {drop}", pred, KPOS)
            v["vs_live"] = judge_vs_live(ctx, live, pred, "")
            tests[f"fit: without {drop}"] = v
    res["_doc"] = __doc__.strip().splitlines()[0]
    OUT.write_text(json.dumps(E._clean(res), indent=1, default=str))
    log(f"wrote {OUT} ({time.time() - t:.0f}s)")
    return ctx, live, kc, ov


if __name__ == "__main__":
    main()
