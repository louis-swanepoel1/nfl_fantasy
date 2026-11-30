"""Research 1 Dec 2026: dated injury and role news for own_model (offline; numpy).
Writes reports/research_2026_12_01.json.

    python scripts/research_news.py [--only slices ret rep healthy mate ina] [--quick]

The owner approved (30 Nov) a search for free, dated sources of injury and role news: what
own_model lacks is the expected workload from news. At RB the gap to the matrix is returners
(-8.7%, 45% of it) and backs not listed RB1. Sources that are reachable and dated
(reports/research_2026_12_01.md): nflverse injury reports (final practice level and status, by
week) and nflverse weekly rosters (reserve, designated-to-return and game-day inactive status, by
week). scripts/news.py turns them into point-in-time fields.

Every test is own_model walked rolling origin 2021-26 against own_model as is, on identical
graded rows, paired and clustered by team-game, seasons pooled at equal weight; the verdict is
own_model.adopt_verdict (the 2-SE path, or the sound-and-not-harmful path), with the subset each
change targets. The no-change control must score exactly 0 +- 0.

Families:
  slices   where own_model and the live designs miss on returners, by news type (no fitting)
  ret      returner news: an injury absence vs. an absence with no injury listing, reserve list,
           designated to return, practised during the absence, this week's status/practice,
           soft tissue, concussion, 4+ games; and each x his pre-absence role
  rep      this week's report for every player (listed, Questionable, limited, full)
  healthy  the game he left hurt: his levels with that game left out (points, opportunities, snaps)
  mate     backup workload: a teammate at his position returning from injury, a core teammate
           listed Questionable or limited this week
  ina      game-day inactives (weekly roster INA, 90 minutes before kickoff) for teammates: an
           upper bound of what knowing who's active is worth (live boards can't have it at the
           first lock; reported, never adopted)
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import calibrate as C  # noqa: E402
import news as NW  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import protocol as P  # noqa: E402
import research_matchup as RM  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

OUT = ROOT / "reports" / "research_2026_12_01.json"
SKILL = ("RB", "WR", "TE")
COMP = {"RB": "om_xpts_cq", "WR": "om_xpts_cq", "TE": "om_xpts_q"}
log = RM.log

SOUND_RET = ("a back from an injury absence gets his role back (the report and the reserve list say it was an "
             "injury); an absence with no injury listing is a healthy scratch or a depth player, whose role doesn't")
SOUND_REP = "the week's final practice and status describe how healthy he is, so how much he plays"
SOUND_HEALTHY = "the game he left hurt is not his role; leaving it out of his levels is what rule 3 and v1's healthy game do"
SOUND_MATE = "a teammate back from injury takes back his work; a core teammate listed Questionable may play less"


class NCtx(RM.Ctx):
    def __init__(self):
        super().__init__()
        t = time.time()
        self.news = NW.News.from_cache(CACHE, range(2020, P.CURRENT + 1))
        self.hist = E.history_from_cache()
        self.live = None
        self.cols_news = news_columns(self)
        log(f"news columns ({time.time() - t:.0f}s): {len(self.news.rep)} report lines, {len(self.news.ros)} roster lines")

    def live_pred(self):
        if self.live is None:
            self.live = E.baselines(self.D, lambda *a: None)["preds"]["live"]
        return self.live


def news_columns(ctx) -> dict:
    """Every news column for every row (0 where it doesn't apply)."""
    D, cols, nw, hist = ctx.D, ctx.cols, ctx.news, ctx.hist
    back, miss = cols.col("om_back"), cols.col("om_miss")
    out = {k: np.zeros(D.n) for k in NW.FIELDS}
    extra = ("nw_r_inj", "nw_hurt", "nw_h_pts", "nw_h_opp", "nw_h_snap", "nw_r_h_pts", "nw_r_h_opp", "nw_r_h_snap")
    for k in extra:
        out[k] = np.zeros(D.n)
    for i, r in enumerate(D.rows):
        if r["pos"] not in SKILL:
            continue
        g = ctx.lab.key[i]
        s, w = int(r["season"]), int(r["week"])
        f = nw.features(g, s, w, miss[i], back[i] == 1)
        for k, v in f.items():
            out[k][i] = v
        if back[i] == 1 and not f["nw_r_noinj"]:
            out["nw_r_inj"][i] = 1.0
        h = healthy(hist, nw, g, s, w)
        if h:
            out["nw_hurt"][i] = h["hurt"]
            out["nw_h_pts"][i], out["nw_h_opp"][i], out["nw_h_snap"][i] = h["d_pts"], h["d_opp"], h["d_snap"]
            if back[i] == 1:
                out["nw_r_h_pts"][i], out["nw_r_h_opp"][i], out["nw_r_h_snap"][i] = h["d_pts"], h["d_opp"], h["d_snap"]
    # interactions with his pre-absence role
    for p, comp in COMP.items():
        m = D.pos == p
        x = cols.col(comp)
        for k in ("nw_r_inj", "nw_r_noinj", "nw_r_clean", "nw_r_ir", "nw_r_long", "nw_r_q", "nw_r_prac"):
            out.setdefault(k + "_x", np.zeros(D.n))
            out[k + "_x"][m] = (out[k] * x)[m]
        sh = cols.col("om_shr")
        out.setdefault("nw_r_inj_shr", np.zeros(D.n))
        out["nw_r_inj_shr"][m] = (out["nw_r_inj"] * sh)[m]
    out.update(mate_columns(ctx, out))
    return out


def healthy(hist, nw, g, s, w, n=4):
    """His last game before (s, w), if he left it hurt (snap share under 60% of his usual over the
    4 games before it, and an injury listing or a missed game right after): the difference between
    his last-n levels with and without it (points, opportunities, snap share). None if no games."""
    if not g:
        return None
    past = [(k, x) for k, x in hist.before(g, s, w) if k[0] >= s - 1]
    if len(past) < 3:
        return None
    (ls, lw), last = past[-1]
    snaps = [hist.extra.get((g, k[0], k[1]), {}).get("snap") for k, _ in past]
    s_last = snaps[-1]
    usual = [x for x in snaps[-5:-1] if x is not None]
    if s_last is None or not usual:
        return {"hurt": 0.0, "d_pts": 0.0, "d_opp": 0.0, "d_snap": 0.0}
    u = statistics.mean(usual)
    listed = nw.report(ls, lw + 1, g) or nw.report(s, w, g)
    missed_next = past[-1][0] != (s, w - 1) and (ls, lw) < (s, w - 1)
    hurt = s_last < 0.6 * u and u >= 0.2 and (bool(listed) or missed_next)
    if not hurt:
        return {"hurt": 0.0, "d_pts": 0.0, "d_opp": 0.0, "d_snap": 0.0}
    raw = past[-n:]
    clean = past[-n - 1:-1]
    def m(xs, f):
        return statistics.mean(f(x) for _, x in xs)
    d_pts = m(clean, lambda x: x["pts"]) - m(raw, lambda x: x["pts"])
    d_opp = m(clean, lambda x: x["car"] + x["tgt"]) - m(raw, lambda x: x["car"] + x["tgt"])
    sn_raw = [x for x in snaps[-n:] if x is not None]
    sn_cl = [x for x in snaps[-n - 1:-1] if x is not None]
    d_snap = (statistics.mean(sn_cl) - statistics.mean(sn_raw)) if sn_raw and sn_cl else 0.0
    return {"hurt": 1.0, "d_pts": d_pts, "d_opp": d_opp, "d_snap": d_snap}


def mate_columns(ctx, nwc) -> dict:
    """Backup workload, per row: among teammates at his position (this week's rows),
    nw_m_ret: the usage share of teammates returning from an injury absence (expected to play);
    nw_m_q: the usage share of core teammates listed Questionable/Doubtful or limited this week;
    nw_m_ret_core: a returning teammate with more usage than him (a core back or receiver)."""
    D, cols = ctx.D, ctx.cols
    out = {k: np.zeros(D.n) for k in ("nw_m_ret", "nw_m_q", "nw_m_ret_core")}
    use = np.where(D.pos == "RB", cols.col("om_csh"), cols.col("om_tsh"))
    pp = np.array([r.get("p_play") if r.get("p_play") is not None else 1.0 for r in D.rows], float)
    groups = defaultdict(list)
    for i, r in enumerate(D.rows):
        if r["pos"] in SKILL:
            groups[(int(r["season"]), int(r["week"]), ctx.team[i], r["pos"] if r["pos"] == "RB" else "REC")].append(i)
    for idx in groups.values():
        for i in idx:
            for j in idx:
                if j == i:
                    continue
                if nwc["nw_r_inj"][j] == 1 and pp[j] >= 0.5:
                    out["nw_m_ret"][i] += use[j]
                    if use[j] > use[i]:
                        out["nw_m_ret_core"][i] = 1.0
                if (nwc["nw_q"][j] == 1 or nwc["nw_lim"][j] == 1) and pp[j] >= 0.5 and use[j] > use[i]:
                    out["nw_m_q"][i] += use[j]
    return out


def ina_columns(ctx) -> dict:
    """Surprise game-day inactives: teammates at his position the report expected to play
    (p_play >= 0.5) whom the week's roster lists INA (announced 90 minutes before kickoff). nw_ina:
    the usage share of those who had more than him. An upper bound on what knowing who's active
    is worth: live boards can't have it at the first lock (reported, never adopted)."""
    D, cols, nw = ctx.D, ctx.cols, ctx.news
    use = np.where(D.pos == "RB", cols.col("om_csh"), cols.col("om_tsh"))
    pp = np.array([r.get("p_play") if r.get("p_play") is not None else 1.0 for r in D.rows], float)
    out = np.zeros(D.n)
    groups = defaultdict(list)
    for i, r in enumerate(D.rows):
        if r["pos"] in SKILL:
            groups[(int(r["season"]), int(r["week"]), ctx.team[i], r["pos"] if r["pos"] == "RB" else "REC")].append(i)
    n_ina = 0
    for (s, w, _t, _grp), idx in groups.items():
        gone = [j for j in idx if not D.rows[j].get("played") and pp[j] >= 0.5
                and (nw.ros.get((s, w, ctx.lab.key[j])) or ("", ""))[0] == "INA"]
        n_ina += len(gone)
        for i in idx:
            out[i] = sum(use[j] for j in gone if j != i and use[j] > use[i])
    log(f"ina: {n_ina} surprise inactives (expected to play, INA on game day)")
    return {"nw_ina": out}


# ---------------------------------------------------------------------------
def add_fn(extra: dict):
    return RM.add_fn(extra)


def judge(ctx, name, pred, positions, sound=None, target=None):
    res = ctx.judge(name, pred, positions, sound=sound, target=target)
    # week-by-week on 2026 and the RB/WR/TE subsets
    return res


def subsets(ctx) -> dict:
    D, cols, nc = ctx.D, ctx.cols, ctx.cols_news
    d1 = cols.col("depth1")
    big = np.zeros(D.n, bool)
    # big seasons: player-seasons in the top decile of points a game (ex post; reported only)
    tot = defaultdict(list)
    for i in np.where(D.graded & np.isin(D.pos, SKILL))[0]:
        tot[(ctx.lab.key[i], int(D.season[i]))].append(D.actual[i])
    ppg = {k: np.mean(v) for k, v in tot.items() if len(v) >= 6}
    for p in SKILL:
        vals = [v for (k, s), v in ppg.items()]
    cut = {}
    for p in SKILL:
        xs = [ppg[(ctx.lab.key[i], int(D.season[i]))] for i in np.where(D.graded & (D.pos == p))[0]
              if (ctx.lab.key[i], int(D.season[i])) in ppg]
        cut[p] = np.quantile(xs, 0.9) if xs else 1e9
    for i in np.where(D.graded & np.isin(D.pos, SKILL))[0]:
        v = ppg.get((ctx.lab.key[i], int(D.season[i])))
        big[i] = v is not None and v >= cut[D.pos[i]]
    return {"returner": cols.col("om_back") == 1, "injury returner": nc["nw_r_inj"] == 1,
            "returner, listed starter": (cols.col("om_back") == 1) & (d1 == 1),
            "not listed starter": d1 == 0, "teammate out": ctx.lab.ev["teammate_out"],
            "teammate returning": nc["nw_m_ret"] > 0, "big seasons": big, "left last game hurt": nc["nw_hurt"] == 1}


def report_subsets(ctx, name, pred, positions=SKILL):
    """The variant against the control on every subset (reported, not the verdict)."""
    D = ctx.D
    out = {}
    for sname, mask in subsets(ctx).items():
        out[sname] = {}
        for p in positions:
            mm = ctx.scored & mask & (D.pos == p)
            if mm.sum() < 30:
                continue
            c = C.compare(D, ctx.a, pred, mm)
            out[sname][p] = {"n": int(mm.sum()), "pct": c.get("pct"), "z": P._z(c)}
    ctx.results.setdefault("_subsets", {})[name] = out
    log("    subsets: " + "; ".join(f"{s} " + " ".join(f"{p} {100 * (d['pct'] or 0):+.1f}% (z {d['z']})" for p, d in v.items())
                                     for s, v in out.items() if v))
    return out


def week_by_week(ctx, name, pred, positions=SKILL, season=P.CURRENT):
    D = ctx.D
    out = {}
    for p in positions:
        out[p] = {}
        for w in sorted(set(D.week[ctx.scored & (D.season == season)].tolist())):
            mm = ctx.scored & (D.season == season) & (D.week == w) & (D.pos == p)
            if mm.sum() < 10:
                continue
            c = C.compare(D, ctx.a, pred, mm)
            out[p][int(w)] = round(c.get("gain") or 0.0, 4)
    ctx.results.setdefault("_weeks", {})[name] = out
    return out


def run(ctx, name, extra: dict, positions, sound, target_key=None, override=None):
    ov = dict(ctx.cols_news)
    if override:
        ov.update(override)
    pred = ctx.walk(add_fn(extra), positions, override=ov)
    tgt = subsets(ctx).get(target_key) if target_key else None
    res = ctx.judge(name, pred, positions, sound=sound, target=tgt)
    report_subsets(ctx, name, pred, positions)
    week_by_week(ctx, name, pred, positions)
    return pred, res


# ---------------------------------------------------------------------------
def fam_slices(ctx, quick=False):
    """Where own_model and the live designs miss on returners, by news type (no fitting)."""
    D, nc = ctx.D, ctx.cols_news
    live = ctx.live_pred()
    d1 = ctx.cols.col("depth1")
    back = ctx.cols.col("om_back") == 1
    out = {}
    for p in SKILL:
        m0 = ctx.scored & (D.pos == p) & ~np.isnan(live)
        defs = {"all": np.ones(D.n, bool), "returner": back, "returner, listed starter": back & (d1 == 1),
                "injury absence": nc["nw_r_inj"] == 1, "injury absence, listed starter": (nc["nw_r_inj"] == 1) & (d1 == 1),
                "no injury listing": nc["nw_r_noinj"] == 1, "from a reserve list": nc["nw_r_ir"] == 1,
                "practised while out": nc["nw_r_prac"] == 1, "Questionable on return": nc["nw_r_q"] == 1,
                "limited on return": nc["nw_r_lim"] == 1, "clean on return": nc["nw_r_clean"] == 1,
                "missed 4+": nc["nw_r_long"] == 1, "soft tissue": nc["nw_r_soft"] == 1,
                "left last game hurt (played on)": (nc["nw_hurt"] == 1) & ~back,
                "teammate returning": nc["nw_m_ret"] > 0, "core teammate Q/limited": nc["nw_m_q"] > 0}
        out[p] = {}
        for k, msk in defs.items():
            mm = m0 & msk
            if mm.sum() < 15:
                continue
            act, a, lv = D.actual[mm], ctx.a[mm], live[mm]
            per = C.by_season(D, live, ctx.a, mm, E.TARGETS)
            pl = P.pooled({Y: d for Y, d in per.items() if d.get("n")})
            out[p][k] = {"n": int(mm.sum()), "actual": round(float(act.mean()), 2), "own": round(float(a.mean()), 2),
                         "live": round(float(lv.mean()), 2), "under_own": round(float(np.mean(act < a)), 3),
                         "under_live": round(float(np.mean(act < lv)), 3), "own_vs_live_pct": pl["pct"], "z": pl["z"]}
            log(f"  {p} {k:34s} n {mm.sum():5d} act {act.mean():5.2f} own {a.mean():5.2f} live {lv.mean():5.2f} "
                f"under own {np.mean(act < a):.2f} live {np.mean(act < lv):.2f} own vs live {100 * (pl['pct'] or 0):+.1f}% z {pl['z']}")
    ctx.results["slices"] = out


def fam_ret(ctx, quick=False):
    sets = {
        "ret: injury vs none": ["nw_r_inj"],
        "ret: no-injury absence": ["nw_r_noinj"],
        "ret: type (inj, ir, long)": ["nw_r_inj", "nw_r_ir", "nw_r_long"],
        "ret: practice path": ["nw_r_inj", "nw_r_prac", "nw_r_dfr"],
        "ret: return-week report": ["nw_r_inj", "nw_r_q", "nw_r_lim"],
        "ret: injury kind": ["nw_r_inj", "nw_r_soft", "nw_r_conc"],
        "ret: all": ["nw_r_inj", "nw_r_ir", "nw_r_long", "nw_r_prac", "nw_r_dfr", "nw_r_q", "nw_r_lim",
                     "nw_r_soft", "nw_r_conc"],
        "ret: inj x role": ["nw_r_inj", "nw_r_inj_x"],
        "ret: inj x role, noinj x role": ["nw_r_inj", "nw_r_inj_x", "nw_r_noinj_x"],
        "ret: inj x level": ["nw_r_inj", "nw_r_inj_shr"],
        "ret: role x (clean, ir, long, q)": ["nw_r_inj", "nw_r_inj_x", "nw_r_clean_x", "nw_r_ir_x", "nw_r_long_x", "nw_r_q_x"],
    }
    if quick:
        sets = dict(list(sets.items())[:3])
    for name, names in sets.items():
        run(ctx, name, {p: names for p in SKILL}, SKILL, SOUND_RET, "returner")


def fam_rep(ctx, quick=False):
    sets = {"rep: listed, Q, limited": ["nw_onrep", "nw_q", "nw_lim"],
            "rep: Q, limited, full": ["nw_q", "nw_lim", "nw_full"]}
    for name, names in sets.items():
        run(ctx, name, {p: names for p in SKILL}, SKILL, SOUND_REP)


def fam_healthy(ctx, quick=False):
    sets = {"healthy: hurt flag": ["nw_hurt"],
            "healthy: hurt + gaps": ["nw_hurt", "nw_h_pts", "nw_h_opp", "nw_h_snap"],
            "healthy: returner gaps": ["nw_r_h_pts", "nw_r_h_opp", "nw_r_h_snap"],
            "healthy: gaps + returner gaps": ["nw_hurt", "nw_h_pts", "nw_h_opp", "nw_h_snap", "nw_r_h_pts", "nw_r_h_opp",
                                              "nw_r_h_snap"]}
    for name, names in sets.items():
        run(ctx, name, {p: names for p in SKILL}, SKILL, SOUND_HEALTHY, "left last game hurt")


def fam_mate(ctx, quick=False):
    sets = {"mate: teammate returning": ["nw_m_ret"], "mate: core teammate returning": ["nw_m_ret_core"],
            "mate: core teammate Q/limited": ["nw_m_q"], "mate: all": ["nw_m_ret", "nw_m_ret_core", "nw_m_q"]}
    for name, names in sets.items():
        run(ctx, name, {p: names for p in SKILL}, SKILL, SOUND_MATE, "teammate returning")


def fam_ina(ctx, quick=False):
    ov = ina_columns(ctx)
    n = int(((ov["nw_ina"] > 0) & ctx.scored).sum())
    log(f"ina: {n} graded rows with a teammate inactive on game day who was expected to play")
    run(ctx, "ina: teammates inactive (upper bound)", {p: ["nw_ina"] for p in SKILL}, SKILL, None, override=ov)


# --- the pre-absence role ---------------------------------------------------------------
SHARES = {"RB": ("om_csh_c", "om_tsh_c"), "WR": ("om_csh_c", "om_tsh_c"), "TE": ("om_csh", "om_tsh")}
COMPS = {"RB": ("om_xcar_cq", "om_xtgt_cq", "om_xpts_cq", "om_xpts_imp_cq"),
         "WR": ("om_xcar_cq", "om_xtgt_cq", "om_xpts_cq", "om_xpts_imp_cq"),
         "TE": ("om_xcar_q", "om_xtgt_q", "om_xpts_q", "om_xpts_imp_q")}
ROLE_FLAT = ("om_lead", "committee", "snap4", "depth1", "depth3p", "om_b_snap_step", "om_b_step")
FORM = ("recent", "xfp", "om_l2", "rz", "gl")
ECR_IN = ("ecr_wk_l", "ecr_wk_l2", "ecr_wk_inv", "ecr_wk_na", "ecr_ros_l", "ecr_ros_l2", "ecr_ros_inv", "ecr_ros_na")
SOUND_PRE = ("a player back from an injury absence returns to the role he had before it: the games he missed, "
             "the game he got hurt in and his stand-ins' usage while he was out aren't his role, and the expert "
             "ranks of the week he was hurt price the chance he wouldn't play, which p_play already counts")


def prev_rows(ctx) -> np.ndarray:
    """For each row, the same player's latest earlier row in which he played (same or last season), or -1."""
    D = ctx.D
    out = np.full(D.n, -1)
    last = {}
    for i in sorted(range(D.n), key=lambda i: (D.season[i], D.week[i])):
        if D.pos[i] not in SKILL:
            continue
        k = ctx.lab.key[i]
        j = last.get(k)
        if j is not None and D.season[j] >= D.season[i] - 1:
            out[i] = j
        if D.rows[i].get("played"):
            last[k] = i
    return out


def pre_override(ctx, target, parts=("share",), prev=None) -> dict:
    """Columns where the target rows take their role inputs from their last pre-absence row:
    share (shares, lead, committee, snaps, depth, step-ups; components scaled by the share ratio, so
    this week's team volume stays), form (last-4, xFP, last two, red zone and goal line), ecr (the
    expert ranks of his last game before the absence)."""
    D, cols = ctx.D, ctx.cols
    prev = prev_rows(ctx) if prev is None else prev
    tgt = np.where(target & (prev >= 0))[0]
    j = prev[tgt]
    ov = {}

    def put(name, idx, vals):
        c = ov.get(name)
        if c is None:
            c = cols.col(name).copy()
            ov[name] = c
        c[idx] = vals

    imp = cols.col("implied")
    for p in SKILL:
        k = D.pos[tgt] == p
        ii, jj = tgt[k], j[k]
        if not len(ii):
            continue
        if "share" in parts:
            csh, tsh = SHARES[p]
            for n in (csh, tsh) + ROLE_FLAT:
                put(n, ii, cols.col(n)[jj])
            rc = np.where(cols.col(csh)[ii] > 0, cols.col(csh)[jj] / np.maximum(cols.col(csh)[ii], 1e-6), 1.0)
            rt = np.where(cols.col(tsh)[ii] > 0, cols.col(tsh)[jj] / np.maximum(cols.col(tsh)[ii], 1e-6), 1.0)
            rc, rt = np.clip(rc, 0.0, 4.0), np.clip(rt, 0.0, 4.0)
            xc, xt, xp, xpi = COMPS[p]
            ppc = cols.col(xp)[jj]   # his pre-absence component points, rescaled to this week's volume
            car_now, tgt_now = cols.col(xc)[ii], cols.col(xt)[ii]
            put(xc, ii, car_now * rc)
            put(xt, ii, tgt_now * rt)
            # component points: his pre-absence points per opportunity on this week's opportunities
            opp_pre = cols.col(xc)[jj] + cols.col(xt)[jj]
            opp_new = car_now * rc + tgt_now * rt
            new_xp = np.where(opp_pre > 0, ppc * opp_new / np.maximum(opp_pre, 1e-6), cols.col(xp)[ii])
            put(xp, ii, new_xp)
            put(xpi, ii, new_xp * imp[ii] / 22.0)
            put("snap_x_imp", ii, cols.col("snap4")[jj] * imp[ii])
            put("opp_x_imp", ii, cols.col("opp_x_imp")[jj] * imp[ii] / np.maximum(imp[jj], 1.0))
        if "form" in parts:
            for n in FORM:
                put(n, ii, cols.col(n)[jj])
        if "ecr" in parts:
            have = cols.present(list(ECR_IN[:4]))[jj] & cols.present(list(ECR_IN[:4]))[ii]
            for n in ECR_IN:
                put(n, ii[have], cols.col(n)[jj[have]])
    return ov


def fam_pre(ctx, quick=False):
    nc, back = ctx.cols_news, ctx.cols.col("om_back") == 1
    prev = prev_rows(ctx)
    inj = nc["nw_r_inj"] == 1
    sets = [("pre: shares (injury returners)", inj, ("share",)),
            ("pre: ecr (injury returners)", inj, ("ecr",)),
            ("pre: shares + ecr (injury returners)", inj, ("share", "ecr")),
            ("pre: shares + form + ecr (injury returners)", inj, ("share", "form", "ecr")),
            ("pre: shares + ecr (every returner)", back, ("share", "ecr"))]
    if quick:
        sets = sets[2:3]
    for name, target, parts in sets:
        ov = pre_override(ctx, target, parts, prev)
        n = int((target & (prev >= 0) & ctx.scored).sum())
        log(f"{name}: {n} graded rows changed")
        run(ctx, name, {}, SKILL, SOUND_PRE, "injury returner", override=ov)


def fam_combo(ctx, quick=False):
    """Round 2: the best of round 1 together, and the expert ranks of a player listed this week."""
    nc, back = ctx.cols_news, ctx.cols.col("om_back") == 1
    prev = prev_rows(ctx)
    inj = nc["nw_r_inj"] == 1
    q = (nc["nw_q"] == 1) | (nc["nw_lim"] == 1)
    ecr_inj = pre_override(ctx, inj, ("ecr",), prev)
    ecr_q = pre_override(ctx, inj | q, ("ecr",), prev)
    lvl = {p: ["nw_r_inj", "nw_r_inj_shr"] for p in SKILL}
    run(ctx, "combo: ecr (listed this week or injury returner)", {}, SKILL, SOUND_PRE, "injury returner", override=ecr_q)
    run(ctx, "combo: inj x level + pre ecr", lvl, SKILL, SOUND_PRE, "injury returner", override=ecr_inj)
    run(ctx, "combo: inj x level + pre ecr (listed too)", lvl, SKILL, SOUND_PRE, "injury returner", override=ecr_q)
    run(ctx, "combo: inj, noinj x role + pre ecr", {p: ["nw_r_inj", "nw_r_inj_shr", "nw_r_noinj_x"] for p in SKILL},
        SKILL, SOUND_PRE, "injury returner", override=ecr_inj)
    run(ctx, "combo: inj x level + shares + ecr", lvl, SKILL, SOUND_PRE, "injury returner",
        override=pre_override(ctx, inj, ("share", "ecr"), prev))


FAMILIES = {"slices": fam_slices, "pre": fam_pre, "combo": fam_combo, "ret": fam_ret, "rep": fam_rep, "healthy": fam_healthy, "mate": fam_mate,
            "ina": fam_ina}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    ctx = NCtx()
    c = ctx.judge("control", ctx.a.copy(), SKILL, store=False, quiet=True)
    assert all(not (d["pooled"]["pct"] or 0) and not (d["pooled"]["z"] or 0) for d in c["positions"].values()), \
        "control must be 0 +- 0"
    ctx.results["control"] = "0 +- 0 at RB, WR, TE"
    for name, fn in FAMILIES.items():
        if a.only and name not in a.only:
            continue
        t = time.time()
        fn(ctx, quick=a.quick)
        log(f"-- {name} done ({time.time() - t:.0f}s)")
        old = json.loads(OUT.read_text()) if OUT.exists() else {}
        for k, v in E._clean(ctx.results).items():
            if k.startswith("_") and isinstance(v, dict):
                old.setdefault(k, {}).update(v)
            else:
                old[k] = v
        OUT.write_text(json.dumps(old, indent=1, default=str))
    log(f"wrote {OUT}")


if __name__ == "__main__":
    main()
