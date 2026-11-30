"""Research 30 Nov 2026: why the matchup signal is weak, and the defensive data we were missing
(offline; numpy). Writes reports/research_2026_11_30.json.

    python scripts/research_matchup.py [--only diag rates resid mult qbproj] [--quick]

The owner (30 Nov): "Titans give up much more than Jags; there is a set or sets of data we are
missing. This week you projected Daniels too high too." Every test here is own_model (no Sleeper
input) walked rolling origin 2021-26 (each week fitted only on earlier weeks) against own_model as
is, on identical graded rows, paired and clustered by team-game, seasons pooled at equal weight;
the verdict is own_model.adopt_verdict (the 2-SE path, or the sound-and-not-harmful path).

Families:
  diag     the true opponent effect per position: the share of the variance of (actual - our
           projection) that the opponent explains, ex post (a defense-season's other games) and
           ex ante (windows of 3/5/8/16 games, with and without shrinkage); additive vs
           multiplicative (does the effect scale with the player's level?).
  rates    the missing defensive data (scripts/def_rates.py, play-by-play): EPA per dropback,
           success rate, yards per attempt, explosive pass rate, pass TD and INT rates, sack
           and hit rates, QB rushing, RB rushing, targets/yards/TDs by receiver position,
           red-zone TD rate, field goals; for DEF rows, the opposing offense's.
  resid    what the defense allowed over OUR projection in its earlier games (walk-forward
           projections, so point-in-time), by window and shrinkage.
  mult     the opponent as a multiplier: pred x exp(b x), b fitted walk-forward on earlier rows;
           level x opponent interactions in the ridge; a log-points QB ridge.
  qbproj   the QB component model's opponent settings (DEF_GAMES, K_DEF, DEF_EXP) and the
           pbp rates inside it: qb_own recomputed for every expected starter's row.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import calibrate as C  # noqa: E402
import def_rates as DR  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import protocol as P  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

OUT = ROOT / "reports" / "research_2026_11_30.json"
ALLPOS = ("QB", "RB", "WR", "TE", "K", "DEF")
SKILL = ("RB", "WR", "TE")
LEVEL = {"QB": "qb_own", "RB": "om_shr", "WR": "om_shr", "TE": "om_shr", "K": "model", "DEF": "model"}


def log(*a):
    print(*a, flush=True)


# ---------------------------------------------------------------------------
# Context
# ---------------------------------------------------------------------------
class Ctx:
    def __init__(self):
        import own_model_exp2 as X2
        t = time.time()
        self.lab = X2.Lab(lambda *a: None)
        self.D, self.cols, self.a = self.lab.D, self.lab.cols, self.lab.R.base
        opp = C.opponents()
        D = self.D
        self.team = np.array([r["team"] for r in D.rows])
        self.opp = np.array([opp.get((r["season"], r["week"], r["team"]), "") for r in D.rows])
        self.rates = DR.load(CACHE, range(2020, P.CURRENT + 1))
        self.scored = D.graded & np.isin(D.season, E.TARGETS) & ~np.isnan(self.a)
        self.results = {}
        log(f"context ({time.time() - t:.0f}s)")

    # -- columns -------------------------------------------------------------
    def rate_cols(self, n=8, k=3.0, season_only=False) -> dict:
        """{f"dr_{name}": column}: the opponent defense's rates (DEF rows: the opposing offense's)."""
        D = self.D
        out = {f"dr_{x}": np.zeros(D.n) for x in DR.RATES}
        for i, r in enumerate(D.rows):
            o = self.opp[i]
            if not o:
                continue
            side = "off" if r["pos"] == "DEF" else "def"
            f = self.rates.features(o, r["season"], r["week"], n=n, k=k, side=side, season_only=season_only)
            for x, v in f.items():
                out[f"dr_{x}"][i] = v
        return out

    def team_table(self, pred=None, mask=None):
        """{(s, w, opp, pos): [sum actual, sum pred, n]} over rows (graded + pred by default)."""
        D = self.D
        pred = self.a if pred is None else pred
        m = (D.graded & ~np.isnan(pred)) if mask is None else mask
        tab = defaultdict(lambda: [0.0, 0.0, 0])
        for i in np.where(m)[0]:
            key = (int(D.season[i]), int(D.week[i]), self.opp[i], D.pos[i])
            t = tab[key]
            t[0] += D.actual[i]; t[1] += pred[i] if pred is not None else 0.0; t[2] += 1
        return tab

    def resid_cols(self, n=8, k=3.0, prev_w=0.5, season_only=False, tab=None) -> dict:
        """om_oppx: log((allowed + k pbar) / (projected + k pbar)) over the opponent's last n games
        (this season first, last season at prev_w), our walk-forward projections of the players it
        faced. Point-in-time: only weeks before."""
        D = self.D
        tab = tab or self.team_table()
        games = defaultdict(list)   # (opp, pos) -> [(s, w, A, P)]
        for (s, w, o, p), (A, Pp, _) in tab.items():
            games[(o, p)].append((s, w, A, Pp))
        for v in games.values():
            v.sort()
        col = np.zeros(D.n)
        memo = {}
        for i, r in enumerate(D.rows):
            o, p, s, w = self.opp[i], r["pos"], r["season"], r["week"]
            key = (o, p, s, w)
            if key not in memo:
                xs = [g for g in games.get((o, p), []) if (g[0] == s and g[1] < w) or (g[0] == s - 1 and not season_only)]
                xs = xs[::-1][:n]
                A = sum((1.0 if g[0] == s else prev_w) * g[2] for g in xs)
                Pp = sum((1.0 if g[0] == s else prev_w) * g[3] for g in xs)
                wsum = sum((1.0 if g[0] == s else prev_w) for g in xs)
                pbar = Pp / wsum if wsum else 0.0
                if not xs or Pp <= 0:
                    memo[key] = 0.0
                else:
                    memo[key] = math.log(max(A + k * pbar, 1e-6) / (Pp + k * pbar))
            col[i] = memo[key]
        return {"om_oppx": col}

    def fpa_cols(self, n=5, k=3.0, prev_w=0.5, season_only=True) -> dict:
        """Fantasy points allowed to the position (all trainable rows), relative to the league's
        per-game average over last season and this season before the week: log ratio."""
        D = self.D
        m = D.trainable
        tab = self.team_table(pred=np.zeros(D.n), mask=m)
        games = defaultdict(list)
        lg = defaultdict(lambda: [0.0, 0])   # (s, w, pos) -> totals of that week's team-games
        for (s, w, o, p), (A, _, _) in tab.items():
            games[(o, p)].append((s, w, A))
            lg[(s, w, p)][0] += A; lg[(s, w, p)][1] += 1
        for v in games.values():
            v.sort()
        col = np.zeros(D.n)
        memo, lgm = {}, {}
        for i, r in enumerate(D.rows):
            o, p, s, w = self.opp[i], r["pos"], r["season"], r["week"]
            key = (o, p, s, w)
            if key not in memo:
                if (s, w, p) not in lgm:
                    tot = [v for (ys, yw, yp), v in lg.items() if yp == p and (ys == s - 1 or (ys == s and yw < w))]
                    lgm[(s, w, p)] = sum(t[0] for t in tot) / max(sum(t[1] for t in tot), 1)
                avg = lgm[(s, w, p)]
                xs = [g for g in games.get((o, p), []) if (g[0] == s and g[1] < w) or (g[0] == s - 1 and not season_only)]
                xs = xs[::-1][:n]
                A = sum((1.0 if g[0] == s else prev_w) * g[2] for g in xs)
                wsum = sum((1.0 if g[0] == s else prev_w) for g in xs)
                memo[key] = math.log(max((A + k * avg) / ((wsum + k) * avg), 1e-6)) if avg > 0 else 0.0
            col[i] = memo[key]
        return {"om_fpa": col}

    # -- walking and judging ---------------------------------------------------
    def walk(self, names_fn, positions, override=None, opts=None):
        D = self.D
        cols = E.Cols.__new__(E.Cols)
        cols.D, cols.clean, cols.cache = self.cols.D, self.cols.clean, dict(self.cols.cache)
        if override:
            cols.cache.update(override)
        got = E.walk(D, cols, names_fn, positions=tuple(positions), opts=opts)
        pred = self.a.copy()
        k = np.isin(D.pos, positions) & ~np.isnan(got)
        pred[k] = got[k]
        return pred

    def judge(self, name, pred, positions, sound=None, target=None, store=True, quiet=False):
        """target: a boolean mask (rows the change should help, e.g. extreme matchups) or None."""
        D, a = self.D, self.a
        tab = E.by_pos_season(D, a, pred, positions=tuple(positions))
        out = {}
        for p in tuple(positions) + ("ALL",):
            sub = None
            if target is not None:
                mm = self.scored & target & ((D.pos == p) if p != "ALL" else np.isin(D.pos, positions))
                sub = C.compare(D, a, pred, mm)
                sub["z"] = P._z(sub)
            v = OM.adopt_verdict(tab[p]["seasons"], sub, sound)
            out[p] = {"adopt": bool(v["adopt"]) and p != "ALL", "path": v["path"] if p != "ALL" else None,
                      "reasons": v["reasons"] or v["two_se"], "wins_or_ties": v["wins_or_ties"],
                      "pooled": {kk: tab[p]["pooled"].get(kk) for kk in ("pct", "z", "gain", "se", "n")},
                      "seasons": {int(Y): {"pct": d.get("pct"), "z": P._z(d)} for Y, d in tab[p]["seasons"].items()},
                      "subset": sub}
        res = {"positions": out, "sound": sound}
        if store:
            self.results[name] = compact(res)
        if not quiet:
            log(line(name, res))
        return self.results.get(name, res) if store else res


def compact(res):
    """The stored form of a verdict: pooled % and z, each season's z, the targeted rows, the path."""
    out = {}
    for p, d in res["positions"].items():
        sub = d.get("subset") or {}
        out[p] = {"pct": d["pooled"].get("pct"), "z": d["pooled"].get("z"),
                  "season_z": {Y: x.get("z") for Y, x in d["seasons"].items()},
                  "season_pct": {Y: x.get("pct") for Y, x in d["seasons"].items()},
                  "wins_or_ties": d.get("wins_or_ties"), "adopt": d["adopt"], "path": d["path"],
                  "subset": {"n": sub.get("n"), "z": sub.get("z"), "gain": sub.get("gain")} if sub else None}
    return {**{k: v for k, v in res.items() if k != "positions"}, "positions": out}


def line(name, res):
    s = []
    for p, d in res["positions"].items():
        if p == "ALL" and len(res["positions"]) <= 2:
            continue
        pl = d["pooled"]
        zz = " ".join(f"{(x['z'] or 0):+.1f}" for x in d["seasons"].values())
        sub = d.get("subset") or {}
        s.append(f"{p} {100 * (pl['pct'] or 0):+.2f}% z {pl['z']} [{zz}]"
                 + (f" sub z {sub.get('z')}" if sub else "") + (f" ADOPT({d['path']})" if d["adopt"] else ""))
    return f"{name:34s} " + " | ".join(s)


def add_fn(extra: dict):
    """extra: {pos: [input names]} added to own_model.FEATURES[pos]."""
    return lambda p: OM.FEATURES[p] + [n for n in extra.get(p, []) if n not in OM.FEATURES[p]]


# ---------------------------------------------------------------------------
# 1. Diagnostics: how big is the true opponent effect?
# ---------------------------------------------------------------------------
def diag(ctx: Ctx) -> dict:
    D, a = ctx.D, ctx.a
    out = {}
    tab = ctx.team_table()
    for p in ALLPOS:
        m = ctx.scored & (D.pos == p)
        idx = np.where(m)[0]
        e = D.actual[idx] - a[idx]
        pr = a[idx]
        # ex post: the defense-season's OTHER games (leave the game out); additive (mean residual a row)
        # and multiplicative (sum residual / sum projection of the other games, x his projection)
        ds = defaultdict(lambda: [0.0, 0.0, 0])
        dsw = defaultdict(lambda: [0.0, 0.0, 0])
        for j, i in enumerate(idx):
            key = (int(D.season[i]), ctx.opp[i])
            t = ds[key]; t[0] += e[j]; t[1] += pr[j]; t[2] += 1
            kw = key + (int(D.week[i]),)
            t = dsw[kw]; t[0] += e[j]; t[1] += pr[j]; t[2] += 1
        add = np.zeros(len(idx)); mult = np.zeros(len(idx)); ok = np.zeros(len(idx), bool)
        for j, i in enumerate(idx):
            key = (int(D.season[i]), ctx.opp[i])
            kw = key + (int(D.week[i]),)
            se, sp, sn = ds[key]; we, wp, wn = dsw[kw]
            if sn - wn >= 3 and sp - wp > 0:
                add[j] = (se - we) / (sn - wn)
                mult[j] = pr[j] * (se - we) / (sp - wp)
                ok[j] = True
        ve = float(np.var(e))
        res = {"n": int(len(idx)), "sd_resid": round(float(np.sqrt(ve)), 3), "mean_proj": round(float(pr.mean()), 2)}
        # cov(e, LOO mean) estimates the variance of the true opponent effect (noise in other games is independent)
        for label, x in (("additive", add), ("multiplicative", mult)):
            c = float(np.cov(e[ok], x[ok])[0, 1])
            res[f"expost_{label}"] = {"true_var_share": round(c / ve, 4), "true_sd": round(math.sqrt(max(c, 0)), 3)}
        # by projection tercile: does the effect grow with the player's level?
        q = np.quantile(pr[ok], [1 / 3, 2 / 3])
        terc = []
        # cov(e, other games' mean residual) per tercile: constant if the effect is a fixed number of
        # points, proportional to the level if it is a share (multiplicative)
        for lo, hi, lab in ((-1e9, q[0], "low"), (q[0], q[1], "mid"), (q[1], 1e9, "high")):
            k = ok & (pr > lo) & (pr <= hi)
            cov_add = float(np.cov(e[k], add[k])[0, 1])
            terc.append({"tercile": lab, "n": int(k.sum()), "mean_proj": round(float(pr[k].mean()), 2),
                         "cov": round(cov_add, 4), "cov_per_proj_pt": round(cov_add / float(pr[k].mean()), 5),
                         "true_sd_pts": round(math.sqrt(max(cov_add, 0)), 3)})
        res["by_level"] = terc
        # ex ante windows: residual-allowed over our projection, and raw points allowed
        wins = {}
        for n in (3, 5, 8, 16):
            for k in (0.0, 3.0):
                for so in (True, False):
                    if n == 16 and so:
                        continue
                    x = ctx.resid_cols(n=n, k=k, season_only=so, tab=tab)["om_oppx"][idx]
                    xm = pr * x
                    wins[f"resid n{n} k{k:g}{' season' if so else ' +prev'}"] = _assoc(e, x, xm)
        for n in (3, 5, 8, 16):
            for k in (0.0, 3.0):
                x = ctx.fpa_cols(n=n, k=k, season_only=(n <= 8))["om_fpa"][idx]
                wins[f"fpa n{n} k{k:g}"] = _assoc(e, x, pr * x)
        x = np.log(np.maximum(ctx.cols.col("opp_allowed")[idx], 1e-3)) if p != "K" else np.zeros(len(idx))
        wins["opp_allowed (board, log)"] = _assoc(e, x, pr * x)
        res["exante"] = wins
        out[p] = res
        log(p, json.dumps({k: v for k, v in res.items() if k not in ("exante", "by_level")}))
        log("   by level", res["by_level"])
        best = sorted(wins.items(), key=lambda kv: -abs(kv[1]["r_mult"] or 0))[:4]
        for kk, v in best:
            log(f"   {kk:28s} {v}")
    ctx.results["diag"] = out
    return out


def _assoc(e, x, xm):
    """corr of the residual with x (additive) and with projection x x (multiplicative), and the OLS
    slope of the residual on projection x x (1 = the whole relative effect passes through)."""
    def corr(u, v):
        return None if np.std(v) == 0 else round(float(np.corrcoef(u, v)[0, 1]), 4)
    b = float(np.dot(xm - xm.mean(), e - e.mean()) / max(np.dot(xm - xm.mean(), xm - xm.mean()), 1e-9))
    return {"r_add": corr(e, x), "r_mult": corr(e, xm), "b_mult": round(b, 3)}


# ---------------------------------------------------------------------------
# 2. Missing defensive data as own_model inputs
# ---------------------------------------------------------------------------
RATE_SETS = {
    "QB": {"pass_eff": ["dr_epa_db", "dr_succ_db", "dr_ypa"], "pass_td": ["dr_ptd", "dr_int"],
           "explosive": ["dr_expl"], "pressure": ["dr_sack", "dr_hit"], "qb_rush": ["dr_qb_ryds", "dr_qb_rtd"],
           "rz": ["dr_rz_td", "dr_rz_g"], "volume": ["dr_db_g"],
           "all": ["dr_epa_db", "dr_succ_db", "dr_ypa", "dr_expl", "dr_ptd", "dr_int", "dr_sack", "dr_qb_ryds",
                   "dr_rz_td", "dr_db_g"]},
    "RB": {"run": ["dr_rb_ypc", "dr_rb_succ", "dr_rb_td"], "run_vol": ["dr_rb_att_g"], "rb_recv": ["dr_t_RB", "dr_ypt_RB"],
           "rz": ["dr_rz_td", "dr_rz_g"], "all": ["dr_rb_ypc", "dr_rb_succ", "dr_rb_td", "dr_rb_att_g", "dr_t_RB",
                                                  "dr_ypt_RB", "dr_rz_td"]},
    "WR": {"recv": ["dr_t_WR", "dr_ypt_WR", "dr_tdpt_WR"], "catch": ["dr_cr_WR"], "pass_eff": ["dr_epa_db", "dr_expl"],
           "all": ["dr_t_WR", "dr_ypt_WR", "dr_tdpt_WR", "dr_cr_WR", "dr_epa_db", "dr_expl", "dr_rz_td"]},
    "TE": {"recv": ["dr_t_TE", "dr_ypt_TE", "dr_tdpt_TE"], "catch": ["dr_cr_TE"], "pass_eff": ["dr_epa_db"],
           "all": ["dr_t_TE", "dr_ypt_TE", "dr_tdpt_TE", "dr_cr_TE", "dr_epa_db", "dr_rz_td"]},
    "K": {"rz": ["dr_rz_td", "dr_rz_g"], "fga": ["dr_fga_g"], "eff": ["dr_epa_play"],
          "all": ["dr_rz_td", "dr_rz_g", "dr_fga_g", "dr_epa_play"]},
    "DEF": {"sacks": ["dr_sack"], "turnovers": ["dr_int", "dr_fum"], "eff": ["dr_epa_play", "dr_epa_db"],
            "rz": ["dr_rz_td", "dr_rz_g"], "all": ["dr_sack", "dr_int", "dr_fum", "dr_epa_play", "dr_rz_g"]},
}
SOUND_RATES = ("what a defense allows per play carries from game to game (split-half reliability, diag), and the "
               "board's points-allowed input sees only 5 games of points, not the play-level rates behind them")


def extreme(ctx, col, q=0.2):
    """Rows in the top or bottom q of a column within their position (the rows a matchup input targets)."""
    D = ctx.D
    out = np.zeros(D.n, bool)
    for p in ALLPOS:
        k = D.pos == p
        lo, hi = np.quantile(col[k], [q, 1 - q])
        out |= k & ((col <= lo) | (col >= hi))
    return out


def fam_rates(ctx: Ctx, quick=False):
    t = time.time()
    variants = [(8, 3.0, False)] if quick else [(8, 3.0, False), (5, 3.0, True), (16, 6.0, False)]
    for n, k, so in variants:
        rc = ctx.rate_cols(n=n, k=k, season_only=so)
        tag = f"n{n}k{k:g}{'s' if so else ''}"
        log(f"rates {tag} built ({time.time() - t:.0f}s)")
        for p in ALLPOS:
            sets = RATE_SETS[p]
            for sname, names in sets.items():
                if quick and sname != "all":
                    continue
                if n != 8 and sname != "all":
                    continue
                pred = ctx.walk(add_fn({p: names}), (p,), override=rc)
                tgt = extreme(ctx, rc[names[0]])
                ctx.judge(f"rates {tag} {p} {sname}", pred, (p,), sound=SOUND_RATES, target=tgt)
            # multiplicative: level x each rate of the "all" set
            if n == 8:
                lv = ctx.cols.col(LEVEL[p])
                ov = dict(rc)
                mx = []
                for nm in sets["all"]:
                    ov[f"{nm}_x"] = rc[nm] * lv
                    mx.append(f"{nm}_x")
                pred = ctx.walk(add_fn({p: mx}), (p,), override=ov)
                ctx.judge(f"rates {tag} {p} all x level", pred, (p,), sound=SOUND_RATES,
                          target=extreme(ctx, rc[sets['all'][0]]))
    return


# ---------------------------------------------------------------------------
# 3. Allowed over our projection (residual-allowed) and raw points allowed
# ---------------------------------------------------------------------------
SOUND_RESID = ("a defense's points allowed over what the players it faced were projected to score is the opponent "
               "effect with the offenses' quality taken out")


def fam_resid(ctx: Ctx, quick=False):
    tab = ctx.team_table()
    grid = [(8, 3.0, False)] if quick else [(3, 3.0, True), (5, 3.0, True), (8, 3.0, False), (8, 0.0, False),
                                             (16, 3.0, False), (16, 6.0, False)]
    for n, k, so in grid:
        rc = ctx.resid_cols(n=n, k=k, season_only=so, tab=tab)
        tag = f"n{n}k{k:g}{'s' if so else ''}"
        for p in ALLPOS:
            lv = ctx.cols.col(LEVEL[p])
            ov = {"om_oppx": rc["om_oppx"], "om_oppx_x": rc["om_oppx"] * lv}
            tgt = extreme(ctx, rc["om_oppx"])
            pred = ctx.walk(add_fn({p: ["om_oppx"]}), (p,), override=ov)
            ctx.judge(f"resid {tag} {p} add", pred, (p,), sound=SOUND_RESID, target=tgt)
            pred = ctx.walk(add_fn({p: ["om_oppx", "om_oppx_x"]}), (p,), override=ov)
            ctx.judge(f"resid {tag} {p} add+x level", pred, (p,), sound=SOUND_RESID, target=tgt)
    if not quick:
        for n, k in ((3, 3.0), (8, 3.0), (16, 3.0)):
            fc = ctx.fpa_cols(n=n, k=k, season_only=(n <= 8))
            tag = f"n{n}k{k:g}"
            for p in ALLPOS:
                lv = ctx.cols.col(LEVEL[p])
                ov = {"om_fpa": fc["om_fpa"], "om_fpa_x": fc["om_fpa"] * lv}
                pred = ctx.walk(add_fn({p: ["om_fpa", "om_fpa_x"]}), (p,), override=ov)
                ctx.judge(f"fpa {tag} {p} add+x level", pred, (p,), sound=SOUND_RESID,
                          target=extreme(ctx, fc["om_fpa"]))


# ---------------------------------------------------------------------------
# 4. The opponent as a multiplier, fitted walk-forward
# ---------------------------------------------------------------------------
BGRID = np.round(np.arange(-1.0, 2.01, 0.05), 3)


def mult_layer(ctx: Ctx, pred, x, positions, min_rows=300, back=2):
    """pred x exp(b x) per position, b chosen on every graded row before the week (seasons s-back..s)
    by the lowest MAE of the control's walk-forward predictions times exp(b x). Returns (new, b by week)."""
    D = ctx.D
    out = pred.copy()
    bs = {}
    for p in positions:
        for s in E.TARGETS:
            for w in C.proto_weeks(s):
                test = ctx.scored & (D.pos == p) & (D.season == s) & (D.week == w)
                if not test.any():
                    continue
                tr = ctx.scored & (D.pos == p) & (D.season >= s - back) & ((D.season < s) | (D.week < w))
                if tr.sum() < min_rows:
                    b = 0.0
                else:
                    y, v, xx = D.actual[tr], pred[tr], x[tr]
                    errs = [np.abs(y - v * np.exp(bb * xx)).mean() for bb in BGRID]
                    b = float(BGRID[int(np.argmin(errs))])
                out[test] = pred[test] * np.exp(b * x[test])
                bs[(p, s, w)] = b
    return out, bs


def fam_mult(ctx: Ctx, quick=False):
    tab = ctx.team_table()
    feats = {"resid n8k3": ctx.resid_cols(n=8, k=3.0, tab=tab)["om_oppx"],
             "resid n16k3": ctx.resid_cols(n=16, k=3.0, tab=tab)["om_oppx"],
             "fpa n8k3": ctx.fpa_cols(n=8, k=3.0)["om_fpa"]}
    rc = ctx.rate_cols(n=8, k=3.0)
    feats["dr_epa_db"] = rc["dr_epa_db"]
    feats["opp_allowed (log)"] = np.log(np.maximum(ctx.cols.col("opp_allowed"), 1e-3))
    blog = {}
    for name, x in feats.items():
        for p in ALLPOS:
            if p == "K" and name.startswith("opp_allowed"):
                continue
            new, bs = mult_layer(ctx, ctx.a, x, (p,))
            res = ctx.judge(f"mult layer {name} {p}", new, (p,),
                            sound="fantasy points scale with the player: a soft defense adds a share, not a fixed amount",
                            target=extreme(ctx, x))
            last = [b for (pp, s, w), b in bs.items() if s == P.CURRENT]
            res["b_2026"] = {"mean": round(float(np.mean(last)), 3) if last else None,
                             "last": last[-1] if last else None}
            blog[f"{name} {p}"] = res["b_2026"]
    log("b (2026):", blog)
    # log-points QB ridge: fit on log(points + 3), back-transformed
    if not quick:
        D = ctx.D
        saved = D.actual.copy()
        try:
            D.actual = np.log(np.maximum(saved, -2.9) + 3.0)
            got = ctx.walk(lambda p: OM.FEATURES[p], ("QB",))
        finally:
            D.actual = saved
        pred = ctx.a.copy()
        k = (D.pos == "QB") & ~D.qb_backup
        pred[k] = np.exp(got[k]) - 3.0
        ctx.judge("QB log-points ridge", pred, ("QB",), sound="a QB's points are a product of volume and efficiency")


# ---------------------------------------------------------------------------
# 5. The QB component model's opponent settings
# ---------------------------------------------------------------------------
def qb_projector():
    import qb_context_eval as QE
    import qb_proj as QP
    import qb_proj_eval as QPE
    orig = QP.pbp_games

    def cached(f, season, current):   # never re-download the shared cache here
        p = f.cache_dir / f"qbproj_pbp_{season}.json"
        return json.loads(p.read_text()) if p.exists() else orig(f, season, current)
    QP.pbp_games = cached
    QPE.QP.pbp_games = cached
    f = QE.readonly_fetcher()
    cfg = json.loads((ROOT / "config.json").read_text())
    league = f.sleeper(f"/league/{cfg['league_id']}")
    ctx, pj = QPE.build(f, league)
    return pj


def qb_own_col(ctx: Ctx, pj, settings: dict, neutral_lines: bool = False) -> np.ndarray:
    """qb_own for every expected starter's row with qb_proj settings changed (and, with
    neutral_lines, every game's spread 0 and total 44: no game information at all)."""
    import qb_proj as QP
    D = ctx.D
    saved = {k: getattr(QP, k) for k in settings}
    for k, v in settings.items():
        setattr(QP, k, v)
    pj._cal = {}
    games = pj.games
    if neutral_lines:
        pj.games = {k: (g[0], None, None) for k, g in games.items()}
        pj._vol, pj._prior = {}, {}
    try:
        col = ctx.cols.col("qb_own").copy()
        for i in np.where((D.pos == "QB") & ~D.qb_backup)[0]:
            r = D.rows[i]
            g = r.get("gsis") or ctx.lab.ids.get(r.get("sleeper_id") or "")
            if not g or r.get("qb_start", 1.0) != 1.0:
                continue
            got = pj.project(g, r["team"], r["season"], r["week"], as_starter=True)
            if got:
                col[i] = got["pts"]
    finally:
        for k, v in saved.items():
            setattr(QP, k, v)
        pj._cal = {}
        if neutral_lines:
            pj.games = games
            pj._vol, pj._prior = {}, {}
    return col


# ---------------------------------------------------------------------------
# 1b. Decomposition: how much of the opponent effect do the inputs we have already carry?
# ---------------------------------------------------------------------------
GAME_INPUTS = {"implied", "li", "spread", "total", "opp_allowed", "opp_x_imp", "snap_x_imp", "om_xpts_imp",
               "om_xpts_imp_c", "om_xpts_imp_q", "om_xpts_imp_cq", "opp_implied"}
LINE_INPUTS = ("implied", "li", "spread", "total")


def expost_share(ctx: Ctx, pred, p):
    """True variance share of the opponent in (actual - pred), from a defense-season's other games."""
    D = ctx.D
    m = ctx.scored & (D.pos == p) & ~np.isnan(pred)
    idx = np.where(m)[0]
    e = D.actual[idx] - pred[idx]
    ds = defaultdict(lambda: [0.0, 0])
    dsw = defaultdict(lambda: [0.0, 0])
    for j, i in enumerate(idx):
        key = (int(D.season[i]), ctx.opp[i])
        ds[key][0] += e[j]; ds[key][1] += 1
        dsw[key + (int(D.week[i]),)][0] += e[j]; dsw[key + (int(D.week[i]),)][1] += 1
    x = np.zeros(len(idx)); ok = np.zeros(len(idx), bool)
    for j, i in enumerate(idx):
        key = (int(D.season[i]), ctx.opp[i])
        a, n = ds[key]; b, k = dsw[key + (int(D.week[i]),)]
        if n - k >= 3:
            x[j] = (a - b) / (n - k); ok[j] = True
    c = float(np.cov(e[ok], x[ok])[0, 1])
    # split-half: odd vs even weeks of each defense-season, mean residual allowed a row
    halves = defaultdict(lambda: [[0.0, 0], [0.0, 0]])
    for j, i in enumerate(idx):
        h = halves[(int(D.season[i]), ctx.opp[i])][int(D.week[i]) % 2]
        h[0] += e[j]; h[1] += 1
    hs = np.array([[v[0][0] / v[0][1], v[1][0] / v[1][1]] for v in halves.values() if v[0][1] >= 5 and v[1][1] >= 5])
    r = float(np.corrcoef(hs[:, 0], hs[:, 1])[0, 1]) if len(hs) > 10 else None
    mae = float(np.abs(e).mean())
    return {"n": int(len(idx)), "mae": round(mae, 4), "sd_resid": round(float(e.std()), 3),
            "true_var_share": round(c / float(e.var()), 4), "true_sd": round(math.sqrt(max(c, 0.0)), 3),
            "split_half_r": None if r is None else round(r, 3)}


def decomp(ctx: Ctx, quick=False):
    """own_model with no game information (no lines, no opponent), with the lines only, and as is:
    MAE, and how much opponent effect is left in each one's residual."""
    pj = qb_projector()
    nom = qb_own_col(ctx, pj, {"DEF_EXP": 0.0, "SACK_EXP": 0.0}, neutral_lines=True)
    lines = qb_own_col(ctx, pj, {"DEF_EXP": 0.0, "SACK_EXP": 0.0})
    asis = qb_own_col(ctx, pj, {})
    out = {}
    for p in ALLPOS:
        keep = lambda ns, extra=(): [n for n in ns if n not in GAME_INPUTS] + [n for n in extra if n in ns]  # noqa: E731
        v_nom = ctx.walk(lambda q: keep(OM.FEATURES[q]), (p,), override={"qb_own": nom})
        v_lin = ctx.walk(lambda q: keep(OM.FEATURES[q], LINE_INPUTS + ("opp_implied",)), (p,), override={"qb_own": lines})
        v_all = ctx.walk(lambda q: OM.FEATURES[q], (p,), override={"qb_own": asis})
        res = {"no game info": expost_share(ctx, v_nom, p), "lines only": expost_share(ctx, v_lin, p),
               "as is (lines + opponent)": expost_share(ctx, v_all, p), "control": expost_share(ctx, ctx.a, p)}
        # what the lines and the opponent are worth, paired
        res["lines vs none"] = _paired(ctx, v_nom, v_lin, p)
        res["opponent on top of lines"] = _paired(ctx, v_lin, v_all, p)
        out[p] = res
        log(p, json.dumps(res))
    ctx.results["decomp"] = out
    return out


def _paired(ctx, a, b, p):
    tab = E.by_pos_season(ctx.D, a, b, positions=(p,))
    pl = tab[p]["pooled"]
    return {"pct": pl.get("pct"), "z": pl.get("z"),
            "seasons": {int(Y): (None if d.get("pct") is None else round(100 * d["pct"], 2)) for Y, d in tab[p]["seasons"].items()}}


def fam_qbproj(ctx: Ctx, quick=False):
    t = time.time()
    pj = qb_projector()
    base = qb_own_col(ctx, pj, {})
    cur = ctx.cols.col("qb_own")
    k = (ctx.D.pos == "QB") & ~ctx.D.qb_backup & ~np.isnan(cur)
    log(f"qb_own recomputed ({time.time() - t:.0f}s): mean |diff| vs rows {np.nanmean(np.abs(base[k] - cur[k])):.3f}")
    # the control with the recomputed column (so differences are the settings only)
    ctrl = ctx.walk(lambda p: OM.FEATURES[p], ("QB",), override={"qb_own": base})
    ctx.judge("qbproj recomputed (as is)", ctrl, ("QB",))
    grid = [{"DEF_EXP": 1.0}, {"DEF_EXP": 0.75}, {"K_DEF": 200}, {"K_DEF": 100}, {"DEF_GAMES": 16},
            {"DEF_GAMES": 16, "K_DEF": 200, "DEF_EXP": 1.0}, {"DEF_GAMES": 5}, {"DEF_EXP": 1.0, "K_DEF": 200}]
    if quick:
        grid = grid[:2]
    if GRID2:   # robustness around the best single settings
        grid = [{"K_DEF": 50}, {"K_DEF": 100, "DEF_EXP": 0.75}, {"K_DEF": 100, "DEF_EXP": 1.0},
                {"K_DEF": 100, "DEF_GAMES": 12}, {"K_DEF": 150}, {"DEF_EXP": 1.25}]
    saved_a = ctx.a
    for st in grid:
        col = qb_own_col(ctx, pj, st)
        pred = ctx.walk(lambda p: OM.FEATURES[p], ("QB",), override={"qb_own": col})
        ctx.a = ctrl
        try:
            ctx.judge("qbproj " + " ".join(f"{a}={b}" for a, b in st.items()), pred, ("QB",),
                      sound="the opponent's allowed rates, less shrunk, are the matchup the owner sees")
        finally:
            ctx.a = saved_a
        log(f"  ({time.time() - t:.0f}s)")


# ---------------------------------------------------------------------------
# 6. RB and K: what closes the gap to the matrix?
# ---------------------------------------------------------------------------
def rb_columns(ctx: Ctx) -> dict:
    """Depth-chart moves (this week's chart, dated before kickoff, against his previous row's), the
    goal-line and red-zone shares among the team's backs expected to play, and an RB1 teammate back."""
    D = ctx.D
    cols = ctx.cols
    dr = np.array([r.get("depth_rank") if r.get("depth_rank") is not None else np.nan for r in D.rows], float)
    prev = np.full(D.n, np.nan)
    last = {}
    order = sorted(range(D.n), key=lambda i: (D.season[i], D.week[i]))
    for i in order:
        if D.pos[i] != "RB":
            continue
        k = (ctx.lab.key[i], int(D.season[i]))
        if k in last:
            prev[i] = dr[last[k]]
        last[k] = i
    pp = np.array([r.get("p_play") if r.get("p_play") is not None else 1.0 for r in D.rows], float)
    gl, rz, back, d1 = cols.col("gl"), cols.col("rz"), cols.col("om_back"), cols.col("depth1")
    team_gl, team_rz, team_back = defaultdict(float), defaultdict(float), defaultdict(float)
    for i in np.where(D.pos == "RB")[0]:
        t = (int(D.season[i]), int(D.week[i]), ctx.team[i])
        team_gl[t] += gl[i] * pp[i]; team_rz[t] += rz[i] * pp[i]
        if back[i] == 1 and d1[i] == 1:
            team_back[t] += pp[i]
    out = {k: np.zeros(D.n) for k in ("om_dup", "om_ddown", "om_drank", "om_glsh", "om_rzsh", "om_mate_back")}
    for i in np.where(D.pos == "RB")[0]:
        t = (int(D.season[i]), int(D.week[i]), ctx.team[i])
        cur = dr[i] if not np.isnan(dr[i]) else 2.0
        pv = prev[i]
        out["om_drank"][i] = min(cur, 4.0)
        if not np.isnan(pv):
            out["om_dup"][i] = float(cur == 1 and pv >= 2)
            out["om_ddown"][i] = float(pv == 1 and cur >= 2)
        out["om_glsh"][i] = gl[i] * pp[i] / team_gl[t] if team_gl[t] > 0 else 0.0
        out["om_rzsh"][i] = rz[i] * pp[i] / team_rz[t] if team_rz[t] > 0 else 0.0
        mine = pp[i] if (back[i] == 1 and d1[i] == 1) else 0.0
        out["om_mate_back"][i] = min(team_back[t] - mine, 1.0)
    return out


SOUND_RB = ("a back's role follows the depth chart and who is back: a promotion to RB1 or an RB1 returning moves "
            "carries and goal-line work at once")


def fam_rbgap(ctx: Ctx, quick=False):
    D = ctx.D
    rc = rb_columns(ctx)
    n_up, n_dn = int(((D.pos == "RB") & (rc["om_dup"] == 1)).sum()), int(((D.pos == "RB") & (rc["om_ddown"] == 1)).sum())
    log(f"RB depth moves: {n_up} promotions, {n_dn} demotions")
    sets = {"depth moves": ["om_dup", "om_ddown"], "depth rank": ["om_drank"], "gl/rz shares": ["om_glsh", "om_rzsh"],
            "RB1 teammate back": ["om_mate_back"],
            "all": ["om_dup", "om_ddown", "om_drank", "om_glsh", "om_rzsh", "om_mate_back"]}
    targets = {"depth moves": (rc["om_dup"] + rc["om_ddown"]) > 0, "RB1 teammate back": rc["om_mate_back"] > 0}
    for name, names in sets.items():
        pred = ctx.walk(add_fn({"RB": names}), ("RB",), override=rc)
        ctx.judge(f"rb {name}", pred, ("RB",), sound=SOUND_RB, target=targets.get(name))
    # where own_model loses to the matrix's live designs at RB
    base = E.baselines(D, lambda *a: None)
    live = base["preds"]["live"]
    m0 = ctx.scored & (D.pos == "RB") & ~np.isnan(live)
    sl = {}
    defs = {"all": np.ones(D.n, bool), "promoted to RB1": rc["om_dup"] == 1, "demoted from RB1": rc["om_ddown"] == 1,
            "RB1 teammate back": rc["om_mate_back"] > 0, "listed RB1": ctx.cols.col("depth1") == 1,
            "not listed RB1": ctx.cols.col("depth1") == 0, "committee": ctx.cols.col("committee") == 1,
            "returner": ctx.cols.col("om_back") == 1, "rookie": ctx.cols.col("om_rookie") == 1,
            "Weeks 2-4": D.week <= 4, "Weeks 5+": D.week >= 5, "proj < 6": ctx.a < 6, "proj 6-12": (ctx.a >= 6) & (ctx.a < 12),
            "proj 12+": ctx.a >= 12, "teammate out": ctx.lab.ev["teammate_out"], "new team": ctx.lab.ev["new_team"]}
    for name, k in defs.items():
        mm = m0 & k
        if mm.sum() < 50:
            continue
        per = C.by_season(D, live, ctx.a, mm, E.TARGETS)
        pl = P.pooled({Y: d for Y, d in per.items() if d.get("n")})
        sl[name] = {"n": int(mm.sum()), "pct": pl["pct"], "z": pl["z"], "gain": pl["gain"],
                    "share_of_gap": None}
    tot = sl["all"]["gain"] * sl["all"]["n"]
    for name, d in sl.items():
        d["share_of_gap"] = round(d["gain"] * d["n"] / tot, 3) if tot else None
    ctx.results["rb_gap_slices"] = sl
    for name, d in sl.items():
        log(f"  own vs live RB | {name:20s} n {d['n']:5d} {100 * (d['pct'] or 0):+.2f}% z {d['z']} share {d['share_of_gap']}")


def fam_rbret(ctx: Ctx, quick=False):
    """Returning backs: own_model trails the matrix most here (-8.7% of MAE on 696 RB returner rows, 45% of
    the RB gap). A returning RB1 scored 9.7 against our 7.5. Interactions of the return with his role."""
    D, cols = ctx.D, ctx.cols
    back, miss, d1 = cols.col("om_back"), cols.col("om_miss"), cols.col("depth1")
    ov = {"om_back_d1": back * d1, "om_back_shr": back * cols.col("om_shr"), "om_back_csh": back * cols.col("om_csh"),
          "om_back_miss": back * np.minimum(miss, 6.0), "om_back_xpts": back * cols.col("om_xpts_cq")}
    tgt = back == 1
    sets = {"back x depth1": ["om_back_d1"], "back x level": ["om_back_shr"], "back x carry share": ["om_back_csh"],
            "back x games missed": ["om_back_miss"], "back x components": ["om_back_xpts"],
            "back x depth1, level, share": ["om_back_d1", "om_back_shr", "om_back_csh"]}
    for name, names in sets.items():
        pred = ctx.walk(add_fn({"RB": names}), ("RB",), override=ov)
        ctx.judge(f"rb returner {name}", pred, ("RB",), target=tgt,
                  sound="a back returning as the listed RB1 gets his role back; our flag gives every returner the same step")


def with_usage(hist, gsis, team, s, w, with_set, n=16):
    """His games for `team` among his last n before (s, w) in which EVERY one of `with_set` played:
    weighted games, his carries, the team's RB carries (last season's at PREV_W)."""
    out = {"n": 0.0, "car": 0.0, "team_car": 0.0}
    for (gs, gw), g in hist.before(gsis, s, w)[-n:]:
        if g["team"] != team or gs < s - 1:
            continue
        if not with_set <= hist.team_players.get((team, gs, gw), set()):
            continue
        wt = 1.0 if gs == s else OM.PREV_W
        out["n"] += wt
        out["car"] += wt * g["car"]
        out["team_car"] += wt * hist.team_week.get((team, gs, gw), {}).get("rb_car", 0.0)
    return out


def rb_with_columns(ctx: Ctx, k_shr=3.0, core=0.30):
    """When a core back (30%+ of team RB carries in his games) returns this week: every other back's
    carry share from his games WITH the returner (shrunk k_shr games toward the pro-rata share), and the
    returner's share over those with-him carries. Returns override columns for the RB inputs that carry
    the share (om_csh_c, om_xcar_cq, om_xpts_cq, om_xpts_imp_cq) and the mask of changed rows."""
    D, cols = ctx.D, ctx.cols
    hist = E.history_from_cache()
    ids = ctx.lab.ids
    csh, xcar, xpts, ximp = (cols.col(n).copy() for n in ("om_csh_c", "om_xcar_cq", "om_xpts_cq", "om_xpts_imp_cq"))
    qcar = cols.col("om_qcar")
    back = cols.col("om_back")
    changed = np.zeros(D.n, bool)
    groups = defaultdict(list)
    for i in np.where(D.pos == "RB")[0]:
        groups[(int(D.season[i]), int(D.week[i]), ctx.team[i])].append(i)
    for (s, w, team), idx in groups.items():
        info = {}
        for i in idx:
            r = D.rows[i]
            g = r.get("gsis") or ids.get(r.get("sleeper_id") or "")
            pp = r.get("p_play") if r.get("p_play") is not None else 1.0
            f = hist.features(g, s, w, "RB", team) if g else None
            info[i] = (g, pp, f)
        tv = hist.team_recent(team, s, w)["rb_car"]
        rets = {i for i in idx if back[i] == 1 and info[i][1] >= 0.5 and info[i][0] and info[i][2]
                and info[i][2]["_car"] >= core * tv}
        if not rets:
            continue
        rset = {info[i][0] for i in rets}
        car_with = {}
        for i in idx:
            g, pp, f = info[i]
            if i in rets or not g or not f:
                continue
            cu = with_usage(hist, g, team, s, w, rset)
            # his carries a game with the returner(s) back, shrunk toward his recent rate
            car_with[i] = (cu["car"] + k_shr * f["_car"]) / (cu["n"] + k_shr) if cu["n"] else f["_car"]
        den = sum(info[i][2]["_car"] * info[i][1] for i in rets) + sum(car_with[i] * info[i][1] for i in car_with)
        for i in idx:
            g, pp, f = info[i]
            if not f:
                continue
            mine = f["_car"] if i in rets else car_with.get(i)
            if mine is None:
                continue
            d = den - mine * pp + mine
            new = mine / d if d > 0 else 0.0
            x = new * tv * (qcar[i] if not np.isnan(qcar[i]) else 1.0)
            dp = (x - xcar[i]) * f["_ppc"]
            imp = D.rows[i].get("implied") or 22.0
            csh[i], xcar[i] = new, x
            xpts[i] += dp
            ximp[i] += dp * imp / 22.0
            changed[i] = True
    return {"om_csh_c": csh, "om_xcar_cq": xcar, "om_xpts_cq": xpts, "om_xpts_imp_cq": ximp}, changed


def fam_rbwith(ctx: Ctx, quick=False):
    for k_shr, core in ((3.0, 0.30), (1.0, 0.30), (3.0, 0.20)):
        ov, changed = rb_with_columns(ctx, k_shr, core)
        log(f"rb with-returner shares k {k_shr} core {core}: {int((changed & ctx.scored).sum())} graded rows changed")
        pred = ctx.walk(lambda p: OM.FEATURES[p], ("RB",), override=ov)
        ctx.judge(f"rb shares with returner k{k_shr:g} core{core:g}", pred, ("RB",), target=changed,
                  sound="a core back returning takes back his carries: the others' shares come from their games "
                        "with him, not the games he missed")


def team_rate_cols(ctx: Ctx, n=8, k=3.0) -> dict:
    """The row's OWN team's offense rates (K rows): {f"ko_{name}": column}."""
    D = ctx.D
    out = {f"ko_{x}": np.zeros(D.n) for x in DR.RATES}
    for i in np.where(D.pos == "K")[0]:
        r = D.rows[i]
        f = ctx.rates.features(r["team"], r["season"], r["week"], n=n, k=k, side="off")
        for x, v in f.items():
            out[f"ko_{x}"][i] = v
    return out


def fam_kgap(ctx: Ctx, quick=False):
    kc = team_rate_cols(ctx)
    kc.update(ctx.rate_cols())
    sets = {"own offense rz": ["ko_rz_td", "ko_rz_g"], "own offense fga": ["ko_fga_g"],
            "own offense eff": ["ko_epa_play"], "own rz + opp rz": ["ko_rz_td", "ko_rz_g", "dr_rz_td"],
            "all": ["ko_rz_td", "ko_rz_g", "ko_fga_g", "ko_epa_play", "dr_rz_td", "dr_fga_g"]}
    for name, names in sets.items():
        pred = ctx.walk(add_fn({"K": names}), ("K",), override=kc)
        ctx.judge(f"k {name}", pred, ("K",),
                  sound="a kicker's points come from drives that stall in range: his offense's red-zone TD rate and "
                        "field-goal tries")


def fam_qbblend(ctx: Ctx, quick=False):
    """own_model and the QB component model disagree on gaps between starters (Week 12: Williams 28%
    over Daniels in own_model, 13% in the component). pred = a own + (1 - a) component (expected
    starters), a chosen walk-forward on earlier rows by MAE."""
    D = ctx.D
    comp = ctx.cols.col("qb_own")
    k = (D.pos == "QB") & ~D.qb_backup & ~np.isnan(comp)
    grid = np.round(np.arange(0.0, 1.01, 0.05), 2)
    out = ctx.a.copy()
    alist = []
    for s in E.TARGETS:
        for w in C.proto_weeks(s):
            test = k & (D.season == s) & (D.week == w) & ~np.isnan(ctx.a)
            if not test.any():
                continue
            tr = ctx.scored & k & (D.season >= s - 2) & ((D.season < s) | (D.week < w))
            if tr.sum() < 200:
                continue
            y, v, c = D.actual[tr], ctx.a[tr], comp[tr]
            errs = [np.abs(y - (g * v + (1 - g) * c)).mean() for g in grid]
            g = float(grid[int(np.argmin(errs))])
            out[test] = g * ctx.a[test] + (1 - g) * comp[test]
            if s == P.CURRENT:
                alist.append(g)
    res = ctx.judge("QB blend own x component (walk-forward weight)", out, ("QB",),
                    sound="two projections that disagree: the blend weight is learned on earlier weeks")
    res["a_2026"] = alist
    log("a (2026):", alist)


def fam_defabs(ctx: Ctx, quick=False):
    """Defensive absences (scripts/def_absences.py): the share of the opposing defense's pressures
    (d_rush) and defensive-back snaps (d_cov) missing this week, as own_model inputs. For DEF rows
    nothing (the absences are their own)."""
    import def_absences as DA
    import qb_context_eval as QE
    f = QE.readonly_fetcher()
    data = {}
    for s in range(2020, P.CURRENT + 1):
        try:
            data[s] = DA.load_season(f, s, P.CURRENT)
        except Exception as e:  # noqa: BLE001
            log(f"defabs: no {s} ({e})")
    absn = DA.Absences(data, f.schedule_all())
    D = ctx.D
    rush, cov = np.zeros(D.n), np.zeros(D.n)
    memo = {}
    for i, r in enumerate(D.rows):
        o = ctx.opp[i]
        if not o or r["pos"] in ("DEF", "K"):
            continue
        key = (o, r["season"], r["week"])
        if key not in memo:
            try:
                st = absn.state(o, r["season"], r["week"])
            except Exception:  # noqa: BLE001
                st = None
            memo[key] = (st["d_rush"], st["d_cov"]) if st else (0.0, 0.0)
        rush[i], cov[i] = memo[key]
    log(f"defabs: rows with a pass rusher out {int((rush > 0.1).sum())}, a DB out {int((cov > 0.1).sum())}")
    ov = {"opp_rush_out": rush, "opp_cov_out": cov}
    for p in ("QB", "RB", "WR", "TE"):
        tgt = (rush > 0.1) | (cov > 0.1)
        pred = ctx.walk(add_fn({p: ["opp_rush_out", "opp_cov_out"]}), (p,), override=ov)
        ctx.judge(f"defabs {p}", pred, (p,), target=tgt,
                  sound="defenses missing 30% of their pressure allowed sacks x0.95, pressure x0.89 (qb_defense.md)")


GRID2 = "--grid2" in sys.argv
FAMILIES = {"diag": diag, "decomp": decomp, "rbgap": fam_rbgap, "rbret": fam_rbret, "rbwith": fam_rbwith, "kgap": fam_kgap, "qbblend": fam_qbblend, "defabs": fam_defabs, "rates": fam_rates, "resid": fam_resid, "mult": fam_mult, "qbproj": fam_qbproj}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--grid2", action="store_true")
    a = ap.parse_args()
    ctx = Ctx()
    c = ctx.judge("control", ctx.a.copy(), ALLPOS, store=False)
    assert all(not (d["pooled"]["pct"] or 0) and not (d["pooled"]["z"] or 0) for d in c["positions"].values()), \
        "control must be 0 +- 0"
    for name, fn in FAMILIES.items():
        if a.only and name not in a.only:
            continue
        t = time.time()
        if name == "diag":
            fn(ctx)
        else:
            fn(ctx, quick=a.quick)
        log(f"-- {name} done ({time.time() - t:.0f}s)")
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    old.update(E._clean(ctx.results))
    OUT.write_text(json.dumps(old, indent=1, default=str))
    log(f"wrote {OUT}")


if __name__ == "__main__":
    main()
