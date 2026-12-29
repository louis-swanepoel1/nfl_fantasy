"""QB stat-line constants, task 2 part B (the scoring half of quality.py; see its docstring and t2.py's specs)."""
from __future__ import annotations

import gzip
import json
import pickle
import sys
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import walk as W  # noqa: E402
import t2 as T  # noqa: E402
import quality as QL  # noqa: E402

INDEX = ("qb_quality.SEASON_DECAY", "qb_quality.OPP_SHRINK", "qb_quality.MIN_DB")
OWN = ("qb_quality.PPT_EFFECT", "qb_quality.TEAM_TGT_SLOPE")
FI = {k: i for i, k in enumerate(QL.FIELDS)}
_G = {}


def games():
    if not _G:
        _G.update(pickle.loads((QL.CAP / "games.pkl").read_bytes()))
    return _G


def qq_for(over: dict):
    """(QBQuality under the override, saved module values). SEASON_DECAY is the constructor's decay (its default is
    bound at import); OPP_SHRINK and MIN_DB are read from the module at call time: restore after use."""
    import qb_quality as Q
    dec = over.get("qb_quality.SEASON_DECAY")
    saved = W.apply({k: v for k, v in over.items() if not k.endswith("SEASON_DECAY")})
    g = games()
    return (Q.QBQuality(g["games"], g["draft"]) if dec is None else Q.QBQuality(g["games"], g["draft"], decay=dec)), saved


def fields_path(over):
    return W.OUT / "qq_fields" / f"{W.tag(over)}.json.gz"


def remake(consts):
    import qb_quality as Q
    cap, st = QL.load_capture()
    (W.OUT / "qq_fields").mkdir(parents=True, exist_ok=True)
    overs = [{}] + [{c: v} for c in consts for v in T.grid(c) if v != T.TODAY[c]]
    for over in overs:
        p = fields_path(over)
        if p.exists():
            continue
        qq, saved = qq_for(over)
        try:
            out, bad = {}, 0
            for r in cap:
                e = st.get(f"{r['s']}|{r['w']}|{r['team']}")
                behind = Q.behind_qbs(qq, [tuple(x) for x in r["window"]], r["targets"]) if r["window"] else None
                f = Q.row_factors(qq, r["s"], r["w"], {"pos": r["pos"], "team": r["team"], "exp_targets": r["exp_targets"],
                                                      "share": r["share"]}, e[0] if e else None, behind, r["ppt"])
                out[f"{r['s']}|{r['w']}|{r['gsis']}|{r['team']}"] = [f[k] for k in QL.FIELDS]
                if not over and any(f[k] != r["out"][k] for k in QL.FIELDS):
                    bad += 1
        finally:
            W.restore(saved)
        p.write_bytes(gzip.compress(json.dumps(out).encode(), 5))
        W.log("fields", W.tag(over), len(out), "differs from the captured call" if bad else "", bad or "")


def load_fields(over):
    return json.loads(gzip.decompress(fields_path(over).read_bytes()))


class Frame:
    """Stored RB/WR/TE rows 2020-26 (own_model_eval.augmented_rows), Base walked per position on position-only Data
    (own_model fits one model a position), the QB-downgrade layer applied after (own_model_eval.predict_np's order)."""

    def __init__(self):
        import numpy as np
        import calibrate as C
        import own_model as OM
        import own_model_eval as E
        self.C, self.E, self.OM, self.np = C, E, OM, np
        self.rows = [r for r in E.augmented_rows(log=lambda *a: None) if r["pos"] in QL.POS]
        self.keys = [W.key(r) for r in self.rows]
        self.opp = C.opponents()
        self.D0 = C.Data(self.rows, self.opp)
        self.seasons = [s for s in sorted(set(self.D0.season.tolist())) if s >= 2021]
        self.scored = self.D0.graded & (self.D0.season >= 2021)
        self.pos = np.array([r["pos"] for r in self.rows])
        self.today = load_fields({})
        ok = np.zeros(len(self.rows), bool)
        for i, r in enumerate(self.rows):
            t = self.today.get(self.keys[i])
            ok[i] = bool(t and r.get("qb_good") is not None and r.get("qb_good_delta") is not None
                         and abs(t[0] - r["qb_good"]) <= 0.0011 and abs(t[1] - r["qb_good_delta"]) <= 0.0011)
        self.ok = ok

    def arm_rows(self, over):
        """Every row with a re-made value takes the fields re-made under the override ({}: today's constants), at the
        packs' three decimals; om_qbdown as own_model.add_fields makes it. So today's arm is today's code on every
        row, and an arm differs from it by the constant alone (spec_amendment in the registry: the 2020-25 packs'
        qb_good is not reproduced by today's qb_quality, see control())."""
        new = self.today if not over else load_fields(over)
        out = []
        for i, r in enumerate(self.rows):
            a = new.get(self.keys[i])
            if a is None:
                out.append(r)
                continue
            d = {k: round(a[FI[k]], 3) for k in QL.FIELDS}
            d["om_qbdown"] = max(-d["qb_good_delta"], 0.0)
            out.append({**r, **d})
        return out

    def pre(self, rows, positions, seasons=None):
        """Base before the layer, rolling origin, on a Data of these positions' rows only; NaN elsewhere."""
        np, E = self.np, self.E
        ix = np.where(np.isin(self.pos, positions))[0]
        D = self.C.Data([rows[i] for i in ix], self.opp)
        old, E.LAYER = E.LAYER, False
        try:
            kw = {} if seasons is None else {"seasons": seasons}
            v = E.walk(D, E.Cols(D), lambda p: self.OM.FEATURES[p], positions=tuple(positions), **kw)
        finally:
            E.LAYER = old
        out = np.full(len(rows), np.nan)
        out[ix] = v
        return out

    def layer(self, pre, rows):
        import qb_quality as Q
        np = self.np
        prm = self.OM.layer_params()
        out = pre.copy()
        for i in np.where(~np.isnan(pre))[0]:
            out[i] = pre[i] * Q.qb_upgrade_adj(rows[i]["pos"], float(pre[i]), rows[i], prm)[0]
        return out

    def base_pre(self):
        np = self.np
        p = W.OUT / "qq_pre_today.npy"
        if p.exists():
            v = np.load(p)
            if len(v) == len(self.rows):
                return v
        v = self.pre(self.rows, ("RB",))
        w = self.pre(self.rows, ("WR", "TE"))
        v = np.where(np.isnan(v), w, v)
        np.save(p, v)
        return v

    def served(self, over, pre0):
        """RB refitted on the arm's rows (its Base features move); WR and TE keep today's fit (no feature moves)."""
        np = self.np
        p = W.OUT / "qq_pred" / f"{W.tag(over)}.npy"
        if p.exists():
            return np.load(p)
        rows = self.arm_rows(over)
        pre = pre0.copy()
        rb = self.pos == "RB"
        pre[rb] = self.pre(rows, ("RB",))[rb]
        out = self.layer(pre, rows)
        p.parent.mkdir(parents=True, exist_ok=True)
        np.save(p, out)
        return out


READERS = {
    "reaches": "QBQuality.index (SEASON_DECAY also def_allowed's last-season weight; OPP_SHRINK the defense-allowed "
               "shrink; MIN_DB which of his games count)",
    "stored_row_fields": ["qb_good", "qb_good_delta", "qb_good_pts", "qb_vol_pts", "qb_up", "qb_up_pts"],
    "own_model_base": "RB only: qb_good, qb_good_delta, qb_up and om_qbdown (own_model._QB_IN; om_qbdown = "
                      "max(-qb_good_delta, 0)); WR and TE have no Base feature that moves",
    "layer": "qb_quality.qb_upgrade_adj reads qb_good_delta at RB, WR and TE (the down side is applied at all three, "
             "threshold 0.08): the Base and Blend numbers of rows near or past the threshold move",
    "blend": "qb_good, qbq_x_tsh, qbq_x_xtgt (_QB_EXTRA), qbd_x (qb_good_delta), rqbdc_x, rqbdt_x, the QB-lean "
             "columns (QB_LEAN_COLS) and the layer inside blend_model: a changed value needs a FIELDS_VERSION bump "
             "and a blend-train rebuild",
    "not_reached": "QB rows' Base (FEATURES['QB'] = qb_own, qb_start); K and DEF",
    "display": "players[].qb (qb_quality.describe: quality, good_pct, pts_effect, stripped by display.STRIP_QB)",
}


def pick_right3(F, a, b, mask, close=None):
    """walk.pick_right with the registered group (season, week, position); bootstrap over season-weeks."""
    import numpy as np
    import pairwise as PW
    close = PW.CLOSE if close is None else close
    D = F.D0
    m = mask & ~np.isnan(a) & ~np.isnan(b)
    groups = defaultdict(list)
    for i in np.where(m)[0]:
        groups[(int(D.season[i]), int(D.week[i]))].append(i)
    gk = sorted(groups)
    cnt = np.zeros((len(gk), 4))
    for j, g in enumerate(gk):
        for arm, v in ((0, a), (1, b)):
            h = PW.hit_rate([((g, D.rows[i]["pos"]), float(v[i]), float(D.actual[i])) for i in groups[g]], close=close)
            cnt[j, 2 * arm] = h["close_pairs"]
            cnt[j, 2 * arm + 1] = (h["close_hit"] or 0.0) * h["close_pairs"]
    t = cnt.sum(axis=0)
    ra, rb = (t[1] / t[0] if t[0] else np.nan), (t[3] / t[2] if t[2] else np.nan)
    rng = np.random.default_rng(W.SEED)
    idx = rng.integers(0, len(gk), size=(W.BOOT, len(gk)))
    tt = cnt[idx].sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        dd = tt[:, 3] / tt[:, 2] - tt[:, 1] / tt[:, 0]
    se = float(np.nanstd(dd, ddof=1)) if len(gk) > 1 else 0.0
    diff = float(rb - ra)
    return {"today": float(ra), "arm": float(rb), "diff": diff, "se": se, "z": (diff / se if se > 0 else None),
            "close_pairs_today": int(cnt[:, 0].sum()), "close_pairs_arm": int(cnt[:, 2].sum()), "close": close}


def team_flags():
    """{season|week|team: (QB change, new starter)}: the expected starter is not the last game's starter; he has
    under 8 career starts (most dropbacks, 10+) before the week, 2012-19 starts from task 1's starts_wide.json."""
    _, st = QL.load_capture()
    g = games()["games"]
    early = json.loads((W.OUT / "starts_wide.json").read_text())
    starts = defaultdict(list)
    for (s, w, t), e in g.items():
        if s >= 2020 and e["qbs"]:
            q = max(sorted(e["qbs"]), key=lambda k: e["qbs"][k].get("db", 0))
            if e["qbs"][q].get("db", 0) >= 10:
                starts[q].append((s, w))
    out = {}
    for k, (e, chg) in st.items():
        s, w, _ = k.split("|")
        n = early.get(e, 0) + sum(1 for x in starts.get(e, ()) if x < (int(s), int(w))) if e else 99
        out[k] = (bool(chg), n < 8)
    return out


def cell_masks3(F, base):
    import numpy as np
    D = F.D0
    fl = team_flags()
    tf = [fl.get(f"{r['season']}|{r['week']}|{r['team']}", (False, False)) for r in D.rows]
    d = np.array([abs(r.get("qb_good_delta") or 0.0) for r in D.rows])
    return {"RB": F.pos == "RB", "WR": F.pos == "WR", "TE": F.pos == "TE", "qb_change": np.array([x[0] for x in tf]),
            "new_starter": np.array([x[1] for x in tf]), "weeks_1_6": D.week <= 6,
            "weeks_7_12": (D.week >= 7) & (D.week <= 12), "weeks_13_17": D.week >= 13, "layer_rows": d >= 0.08}


def control():
    """Today's fields reproduce the stored qb_good / qb_good_delta (all rows and a 200-row sample); the position-only
    walk + layer equals own_model_eval.walk on the full Data with its layer on (2022, the three positions)."""
    import random
    import numpy as np
    F = Frame()
    ix = [i for i, r in enumerate(F.rows) if r.get("qb_good") is not None]
    samp = random.Random(20261228).sample(ix, 200)
    E = F.E
    full = E.walk(F.D0, E.Cols(F.D0), lambda p: F.OM.FEATURES[p], seasons=(2022,), positions=QL.POS)
    mine = F.layer(np.where(np.isnan(F.pre(F.rows, ("RB",), (2022,))), F.pre(F.rows, ("WR", "TE"), (2022,)),
                            F.pre(F.rows, ("RB",), (2022,))), F.rows)
    m = ~np.isnan(full)
    out = {"skill_rows": len(F.rows), "rows_with_qb_good": len(ix), "reproduced": int(F.ok.sum()),
           "kept_stored": int(len(ix) - F.ok[ix].sum()), "sample_200_reproduced": int(F.ok[samp].sum()),
           "kept_by_season": {int(s): int(((F.D0.season == s) & ~F.ok & np.isin(np.arange(len(F.rows)), ix)).sum())
                              for s in sorted(set(F.D0.season.tolist()))},
           "walk_check_2022": {"n": int(m.sum()), "max_abs_diff": float(np.nanmax(np.abs(full[m] - mine[m])))},
           "scored_rows": int(F.scored.sum())}
    W.log("control", out)
    ex_p = W.OUT / "t2_extra.json"
    ex = json.loads(ex_p.read_text()) if ex_p.exists() else {}
    ex["quality_control"] = out
    ex_p.write_text(json.dumps(ex, indent=1))


def serve(consts):
    F = Frame()
    pre0 = F.base_pre()
    for c in consts:
        for v in T.grid(c):
            if v != T.TODAY[c]:
                F.served({}, pre0)
                F.served({c: v}, pre0)
                W.log("served", c, v)


def score(consts):
    import numpy as np
    import protocol as P
    import grid as G
    F = Frame()
    pre0 = F.base_pre()
    W.pick_right, W.cell_masks = pick_right3, cell_masks3
    base = F.served({}, pre0)                     # today's constants, every row re-made by today's code
    stored = F.layer(pre0, F.rows)                # the stored rows as they are (what Base reads today)
    drift = W.score(F, stored, base, cells=True)
    ex_p = W.OUT / "t2_extra.json"
    ex = json.loads(ex_p.read_text()) if ex_p.exists() else {}
    ex["pack_drift"] = T.clean({"what": "Base RB/WR/TE on the stored rows against the same rows with the qb_quality fields "
                                "re-made by today's code at today's constants (gain + = re-made better)",
                                "pooled": drift["pooled"], "seasons": drift["seasons"], "pick_right": drift["pick_right"],
                                "targeted": drift["targeted"], "cells": drift["cells"]})
    ex_p.write_text(json.dumps(ex, indent=1))
    W.log("pack drift", drift["pooled"], drift["pick_right"]["diff"], drift["pick_right"]["z"])
    reg = P.Registry(W.REG)
    G.DIAG = T.DIAG
    for c in consts:
        G.GRIDS[c], W.TODAY[c], G.ORIGIN[c] = T.grid(c), T.TODAY[c], T.ORIGIN[c]
        G.score_one(F, base, c, reg, serve=lambda c_, v: F.served({c_: v}, pre0),
                    component="own_model Base MAE of RB, WR and TE rows, 2021-26 (objective (c))")
        res = json.loads((W.OUT / f"res_{c}.json").read_text())
        res["served"] = "Base only; the Blend serves RB, WR and TE and was not rebuilt: served verdict open"
        res["blend_flag"] = ("moves the Blend fields qb_good, qb_good_delta, qbq_x_tsh, qbq_x_xtgt, qbd_x, rqbdc_x, "
                             "rqbdt_x and the QB-lean columns: needs a FIELDS_VERSION bump and a blend-train rebuild, "
                             "the owner approves; served verdict open")
        io_p = W.OUT / "t2_index_own.json"
        res["diagnostics"]["own_outcome"] = (json.loads(io_p.read_text()).get(c) if io_p.exists() else None) or {"not_run": True}
        res["diagnostics"]["reader_map"] = READERS
        for d in T.EXTRA["qb_quality"]:
            reg.record(T.idea(c), d, res["diagnostics"][d])
        (W.OUT / f"res_t2_{c}.json").write_text(json.dumps(res, indent=1))


# ---------------------------------------------------------------------------
# own outcomes: the index's error on receivers' points per target; PPT_EFFECT; TEAM_TGT_SLOPE
# ---------------------------------------------------------------------------
def light(c, preds, actual, season, week, cl, cells, reg, extra, move=W.MOVE, objective=""):
    """Nested arm on absolute error (W.nested), per season and pooled, targeted rows, cells, verdict; recorded."""
    import numpy as np
    import protocol as P
    today, g = T.TODAY[c], T.grid(c)
    n = len(actual)
    D = SimpleNamespace(n=n, season=season, cluster=cl, actual=actual)
    F = SimpleNamespace(D0=D, seasons=sorted(set(season.tolist())), scored=np.ones(n, bool))
    N = W.nested(F, g, preds, today)
    arm, base = N.pop("pred"), preds[today]
    ea, eb = np.abs(base - actual), np.abs(arm - actual)

    def per(m, e2=eb):
        return {int(s): W.paired(ea[m & (season == s)], e2[m & (season == s)], cl[m & (season == s)])
                for s in F.seasons if (m & (season == s)).any()}
    allm = np.ones(n, bool)
    ps = per(allm)
    moved = np.abs(arm - base) >= move
    sub = W.paired(ea[moved], eb[moved], cl[moved]) if moved.any() else None
    ss = tuple(sorted(ps))
    vd = P.verdict(ps, subset=sub, sound=T.SOUND, seasons=ss, pooled_only=P.pooled_only_seasons(ss),
                   registry_entry=reg.entry(T.idea(c), "nested_wf"))
    curve = {}
    for v in g:
        pp = P.pooled(per(allm, np.abs(preds[v] - actual)))
        curve[v] = {"gain": pp.get("gain"), "se": pp.get("se"), "z": pp.get("z"), "pct": pp.get("pct")}
    opt, pick = N["pooled_opt"], N["pick_2027"]
    cd = {k: {"n": int(m.sum()), "thin": int(m.sum()) < W.THIN, "pooled": (P.pooled(per(m)) if m.any() else {"n": 0})}
          for k, m in cells.items()}
    na = {"not_applicable": "no served or stored number a model reads: no qb_own, no fit, no pairs to pick"}
    diag = {"pooled_opt": {"value": opt, **curve[opt]}, "cells": cd, "six_season_only": {"pooled": P.pooled(ps)},
            "pick_right_close1": na, "raw_qb_own": na, "predict_only": na, **extra}
    out, why = T.outcome(pick, today, N["edge"], bool(np.abs(arm - base).max() > 0), vd)
    res = {"constant": c, "today": today, "origin": T.ORIGIN[c], "objective": objective, "grid": g, "picks": N["picks"],
           "pick_2027": pick, "pooled_opt": opt, "opt_interval": N["opt_interval"],
           "opt_boot_share_today": N["opt_boot_share_today"], "plateau": N["plateau"],
           "plateau_centre": N["plateau_centre"], "edge": N["edge"], "pooled_mae": N["pooled_mae"],
           "curve_vs_today": curve, "n": n,
           "primary": {"seasons": ps, "pooled": P.pooled(ps), "targeted": {"n": int(moved.sum()), "all_rows": sub},
                       "pick_right": {"not_applicable": "moves no projection", "diff": 0.0, "z": None}},
           "verdict": {"adopt": bool(vd["adopt"]), "path": vd.get("path"), "verdict": vd.get("verdict"),
                       "guard": vd.get("guard"), "season_block": vd.get("season_block"), "reasons": vd.get("reasons")},
           "outcome": out, "why": why, "derived": pick if out == "DERIVED-OFF" else today,
           "served": False, "moves_projection": False, "diagnostics": diag}
    T.record(reg, c, res)
    p = res["primary"]["pooled"]
    W.log(c, "n", n, "pick27", pick, "opt", opt, N["opt_interval"], "plateau", N["plateau_centre"], "gain", p.get("gain"),
          "pct", p.get("pct"), "z", p.get("z"), out, vd.get("reasons"))
    W.log("  curve", {v: (round(curve[v]["gain"], 4), None if curve[v]["z"] is None else round(curve[v]["z"], 2)) for v in g})
    W.log("  picks", N["picks"], "seasons z", {s: None if d.get("z") is None else round(d["z"], 2) for s, d in ps.items()})


def wslope(x, y, w):
    import numpy as np
    return float((w * x * y).sum() / max((w * x * x).sum(), 1e-12))


def own(which):
    import numpy as np
    import protocol as P
    import qb_quality as Q
    import qb_quality_eval as QE
    reg = P.Registry(W.REG)
    g = games()["games"]
    qq, _ = qq_for({})
    reader = {"qb_vol_pts_or_qb_up_pts_read_by": "matrix.CHALLENGER_GROUPS 'qb_quality' and 'qb_up' only (challengers, "
              "never served); no own_model.FEATURES entry, no Blend field, not the layer",
              "pts_effect_read_by": "qb_quality.describe -> players[].qb.pts_effect, removed by display.STRIP_QB"}
    if "ppt" in which:
        c = "qb_quality.PPT_EFFECT"
        rg = [x for x in QE.receiver_games(g) if x["clean"] and x["pos"] in ("WR", "TE") and x["tgt"] > 0 and x["s"] >= 2021]
        for x in rg:
            x["idx"] = qq.index(x["qb"], x["s"], 1)
        grp = defaultdict(list)
        for i, x in enumerate(rg):
            grp[(x["gsis"], x["s"], x["team"])].append(i)
        n = len(rg)
        tg = np.array([x["tgt"] for x in rg], float)
        rp = np.array([x["rpts"] for x in rg], float)
        idx = np.array([x["idx"] for x in rg])
        mp, mi, chg = np.zeros(n), np.ones(n), np.zeros(n, bool)
        for k, ix in grp.items():
            ix = np.array(ix)
            mp[ix] = rp[ix].sum() / tg[ix].sum()
            mi[ix] = (tg[ix] * idx[ix]).sum() / tg[ix].sum()
            by = defaultdict(int)
            for i in ix:
                by[rg[i]["qb"]] += 1
            chg[ix] = sum(1 for v in by.values() if v >= 2) >= 2
        season = np.array([x["s"] for x in rg]); week = np.array([x["w"] for x in rg]); cl = np.array([x["cl"] for x in rg])
        preds = {v: tg * mp * (1 + v * (idx / mi - 1)) for v in T.grid(c)}
        pos = np.array([x["pos"] for x in rg])
        # the slope re-estimated on earlier seasons (effects' estimator: points per target on index, within
        # receiver-season, target-weighted, QB-change receiver-seasons; over the mean points per target)
        est = {}
        for y in list(range(2022, 2027)) + [2027]:
            m = chg & (season < y)
            est[y] = {"slope_over_mean": round(wslope((idx - mi)[m], (rp / tg - mp)[m], tg[m]) / float(np.average(rp[m] / tg[m], weights=tg[m])), 3),
                      "all_receiver_seasons": round(wslope((idx - mi)[season < y], (rp / tg - mp)[season < y], tg[season < y])
                                                    / float(np.average((rp / tg)[season < y], weights=tg[season < y])), 3),
                      "n": int(m.sum())}
        light(c, preds, rp, season, week, cl, {"WR": pos == "WR", "TE": pos == "TE", "qb_change_receiver_seasons": chg,
                                               "weeks_1_6": week <= 6, "weeks_7_12": (week >= 7) & (week <= 12), "weeks_13_18": week >= 13},
              reg, {"own_outcome": {"slope_re_estimated_on_seasons_before": est}, "reader_map": reader},
              objective="absolute receiving points of WR/TE receiver-games, the game's QB index against the receiver-season's")
    if "tgt" in which:
        c = "qb_quality.TEAM_TGT_SLOPE"
        tr = []
        for (s, w, team), e in sorted(g.items()):
            q, db = QE.starter_of(g, s, w, team)
            tdb = sum(v["db"] for v in e["qbs"].values()) or 1
            if not q or db < QE.MIN_START_DB or db / tdb < Q.START_SHARE or s < 2021:
                continue
            tr.append({"s": s, "w": w, "grp": (team, s), "q": q, "idx": qq.index(q, s, 1), "tgt": e["team"]["tgt"],
                       "cl": QE.stats.game_cluster(s, w, team, e["opp"])})
        n = len(tr)
        idx = np.array([r["idx"] for r in tr]); tg = np.array([r["tgt"] for r in tr], float)
        grp = defaultdict(list)
        for i, r in enumerate(tr):
            grp[r["grp"]].append(i)
        mt, mi, two = np.zeros(n), np.zeros(n), np.zeros(n, bool)
        for k, ix in grp.items():
            ix = np.array(ix)
            mt[ix], mi[ix] = tg[ix].mean(), idx[ix].mean()
            two[ix] = len({tr[i]["q"] for i in ix}) >= 2
        season = np.array([r["s"] for r in tr]); week = np.array([r["w"] for r in tr]); cl = np.array([r["cl"] for r in tr])
        preds = {v: mt + v * (idx - mi) for v in T.grid(c)}
        one = np.ones(n)
        est = {y: {"slope": round(wslope((idx - mi)[season < y], (tg - mt)[season < y], one[season < y]), 2),
                   "n": int((two & (season < y)).sum())} for y in list(range(2022, 2027)) + [2027]}
        light(c, preds, tg, season, week, cl, {"two_starter_team_seasons": two, "weeks_1_6": week <= 6,
                                               "weeks_7_12": (week >= 7) & (week <= 12), "weeks_13_18": week >= 13},
              reg, {"own_outcome": {"slope_re_estimated_on_seasons_before": est}, "reader_map": reader},
              objective="absolute team targets of team-games, the game's QB index against the team-season's")
    if "index" in which:
        # curve only: the starter's index against his receivers' PPR points per target over league in the game
        rows = [r for r in QE.qb_game_rows(g) if r["s"] >= 2021 and r["tgt"] > 0]
        out = {}
        for c in INDEX:
            cur = {}
            for v in T.grid(c):
                q2, saved = qq_for({} if v == T.TODAY[c] else {c: v})
                try:
                    e = defaultdict(lambda: [0.0, 0.0])
                    for r in rows:
                        y = r["rec_pts"] / r["tgt"] / q2.league(r["s"], r["w"])["ppt"]
                        e[r["s"]][0] += r["tgt"] * abs(y - q2.index(r["g"], r["s"], r["w"]))
                        e[r["s"]][1] += r["tgt"]
                finally:
                    W.restore(saved)
                cur[v] = float(np.mean([a / b for a, b in e.values()]))
            best = min(cur, key=cur.get)
            out[c] = {"curve": cur, "best": best, "today": cur[T.TODAY[c]], "gain_at_best_pct": 100 * (cur[T.TODAY[c]] - cur[best]) / cur[T.TODAY[c]],
                      "n_qb_games": len(rows)}
            W.log("own outcome", c, "best", best, {k: round(x, 5) for k, x in cur.items()})
        (W.OUT / "t2_index_own.json").write_text(json.dumps(T.clean(out), indent=1))


def main(cmd, args):
    if cmd == "remake":
        remake(args or INDEX)
    elif cmd == "control":
        control()
    elif cmd == "serve":
        serve(args or INDEX)
    elif cmd == "score":
        score(args or INDEX)
    elif cmd == "own":
        own(args or ("ppt", "tgt", "index"))
