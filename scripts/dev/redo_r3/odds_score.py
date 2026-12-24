"""Scorer for redo R3's league odds (see odds.py): three readings, cells, the weeks-left shape, NOW_AS_CARD."""
from __future__ import annotations

import json
import pickle
from pathlib import Path

import numpy as np

import odds as O

NAIVE = {"playoff": 6 / 12, "title": 1 / 12, "last": 1 / 12}
RNG = np.random.default_rng(3)


def r4(x):
    return None if x is None else round(float(x), 4)


def sums(V, mask, cl, ids):
    """V [K, R] -> per-cluster sums [K, C] over the masked rows."""
    pos = np.searchsorted(ids, cl[mask])
    M = np.zeros((len(ids), int(mask.sum())))
    M[pos, np.arange(int(mask.sum()))] = 1.0
    return V[..., mask] @ M.T


def weights(n, b=O.B):
    return np.stack([np.bincount(RNG.integers(0, n, n), minlength=n) for _ in range(b)]).T.astype(float)   # [C, B]


def zrow(d, se):
    return {"d": r4(d), "se": r4(se), "z": None if not se else round(float(d / se), 2)}


def score(src: Path, scratch: Path):
    D = pickle.load((scratch / "odds_grid.pkl").open("rb"))
    meta, P = D["meta"], D["P"]
    season = np.array([m[0] for m in meta]); week = np.array([m[1] for m in meta])
    team = np.array([m[2] for m in meta]); goal = np.array([m[3] for m in meta]); y = np.array([m[4] for m in meta])
    naive = np.array([(NAIVE.get(g, 0.5) - yy) ** 2 for g, yy in zip(goal, y)])
    gm = {g: goal == g for g in O.GOALS + ("h2h", "med")}
    games = gm["h2h"] | gm["med"]
    ts, sw = season * 100 + team, season * 100 + week
    full = np.isin(season, O.FULL)
    eps = 1.0 / (2 * O.N)
    CK = [("c", t, b, "all") for t in O.TAUS for b in O.BLENDS]
    tb = np.array([(k[1], k[2]) for k in CK])
    SQ = np.stack([(P[k] - y) ** 2 for k in CK])
    LL = np.stack([-(y * np.log(np.clip(P[k], eps, 1 - eps)) + (1 - y) * np.log(1 - np.clip(P[k], eps, 1 - eps))) for k in CK])
    ki = {k: i for i, k in enumerate(CK)}
    today = ki[("c", *O.TODAY, "all")]
    res = {"n": {"rows": len(y), "team_seasons_full": 36, "team_seasons_playoff": 48,
                 "h2h": int(gm["h2h"].sum()), "med": int(gm["med"].sum())}}

    class Obj:
        """Mean skill over goals on a row mask, by team-season cluster. V: [K, R] squared errors (or log loss)."""
        def __init__(self, V, mask, goals=O.GOALS, base=None):
            self.ids = np.unique(ts[mask])
            self.A = [sums(V, mask & gm[g], ts, self.ids) for g in goals]
            b = naive if base is None else base
            self.Nv = [sums(b[None, :], mask & gm[g], ts, self.ids)[0] for g in goals]
            self.seas = self.ids // 100

        def J(self, w=None):
            w = np.ones(len(self.ids)) if w is None else w
            return sum(1 - (A @ w) / (Nv @ w) for A, Nv in zip(self.A, self.Nv)) / len(self.A)

    def pick(J):
        order = sorted(range(len(CK)), key=lambda i: (-round(float(J[i]), 6), tb[i][0], abs(tb[i][1] - 0.5)))
        return order[0]

    def picks(JB, subset=None):
        idx = np.arange(JB.shape[0]) if subset is None else np.array(subset)
        return idx[np.argmax(np.round(JB[idx], 6), axis=0)]

    def pct(a):
        return [float(np.percentile(a, q)) for q in (2.5, 16, 50, 84, 97.5)]

    # ---- 1. the constant: three readings
    ob = Obj(SQ, full)
    J0 = ob.J()
    W = weights(len(ob.ids))
    JB = ob.J(W)                                   # [K, B]
    best = pick(J0)
    bp = picks(JB)
    se_vs_best = np.std(JB[best][None, :] - JB, axis=1)
    plateau = [i for i in range(len(CK)) if J0[best] - J0[i] <= se_vs_best[i] + 1e-12]
    pc = (float(np.median(tb[plateau, 0])), float(np.median(tb[plateau, 1])))
    snap = lambda v, g: min(g, key=lambda x: (abs(x - v), x))   # noqa: E731
    pc_grid = (snap(pc[0], O.TAUS), snap(pc[1], O.BLENDS))
    res["curve"] = {f"{t:g}/{b:g}": {"J": r4(J0[i]), **zrow(J0[i] - J0[today], np.std(JB[i] - JB[today])),
                                     "ll": r4(Obj(LL[[i]], full, base=np.ones(len(y))).J()[0] * -1 + 1)}
                    for i, (t, b) in enumerate(tb)}
    nested, wf_d = {}, None
    obp = Obj(SQ, season == 2026, goals=("playoff",))
    for s, train in ((2024, [2023]), (2025, [2023, 2024]), (2026, [2023, 2024, 2025])):
        k = pick(ob.J(np.isin(ob.seas, train).astype(float)))
        if s == 2026:
            Jp = obp.J(); Wp = weights(len(obp.ids)); JBp = obp.J(Wp)
            nested[str(s)] = {"pick": list(map(float, tb[k])), **zrow(Jp[k] - Jp[today], np.std(JBp[k] - JBp[today])),
                              "note": "playoff odds only"}
        else:
            w = (ob.seas == s).astype(float)
            Js = ob.J(w)
            cl = np.where(ob.seas == s)[0]
            Wb = np.zeros((len(ob.ids), O.B)); Wb[cl] = weights(len(cl))
            Jb = ob.J(Wb)
            nested[str(s)] = {"pick": list(map(float, tb[k])), **zrow(Js[k] - Js[today], np.std(Jb[k] - Jb[today]))}
    loso = {}
    for s in O.FULL:
        k = pick(ob.J((ob.seas != s).astype(float)))
        Js = ob.J((ob.seas == s).astype(float))
        loso[str(s)] = {"pick": list(map(float, tb[k])), "d": r4(Js[k] - Js[today])}
    fold_picks = {tuple(v["pick"]) for v in nested.values()} | {tuple(v["pick"]) for v in loso.values()}
    agree = fold_picks == {tuple(map(float, tb[best]))}
    registered = tuple(map(float, tb[best])) if agree else pc_grid
    # amendment (odds.amend): a plateau over half the grid reads nothing, so the pooled optimum is the value
    derived = tuple(map(float, tb[best])) if (agree or len(plateau) > len(CK) / 2) else pc_grid
    dk = ki[("c", *derived, "all")]
    res["constant"] = {
        "pooled_optimum": list(map(float, tb[best])), "J_best": r4(J0[best]), "J_today": r4(J0[today]),
        "boot_tau": pct(tb[bp, 0]), "boot_blend": pct(tb[bp, 1]),
        "today_tau_percentile": round(float((tb[bp, 0] < O.TODAY[0]).mean()), 3),
        "plateau_n": len(plateau), "plateau_tau_range": [float(tb[plateau, 0].min()), float(tb[plateau, 0].max())],
        "plateau_blend_range": [float(tb[plateau, 1].min()), float(tb[plateau, 1].max())],
        "plateau_centre": list(pc), "plateau_centre_grid": list(pc_grid),
        "nested": nested, "loso": loso, "folds_agree": bool(agree), "registered_rule": list(registered), "derived": list(derived)}
    rk = ki[("c", *registered, "all")]
    res["constant"]["registered_rule_vs_today"] = zrow(J0[rk] - J0[today], np.std(JB[rk] - JB[today]))

    # ---- 2. cells: week bands and goals
    cells = {}
    for name, (lo, hi) in O.BANDS.items():
        o = Obj(SQ, full & (week >= lo) & (week <= hi))
        Jc = o.J(); JBc = o.J(W)                  # same clusters (36 team-seasons), same draws: paired with pooled
        k = pick(Jc); kb = picks(JBc)
        cells[name] = {"optimum": list(map(float, tb[k])), "boot_tau": pct(tb[kb, 0]), "boot_blend": pct(tb[kb, 1]),
                       "tau_vs_pooled": zrow(tb[k, 0] - tb[best, 0], np.std(tb[kb, 0] - tb[bp, 0])),
                       "blend_vs_pooled": zrow(tb[k, 1] - tb[best, 1], np.std(tb[kb, 1] - tb[bp, 1])),
                       "derived_vs_today": zrow(Jc[dk] - Jc[today], np.std(JBc[dk] - JBc[today])),
                       "own_vs_derived": zrow(Jc[k] - Jc[dk], np.std(JBc[k] - JBc[dk])),
                       "J_today": r4(Jc[today]), "J_derived": r4(Jc[dk]), "J_own": r4(Jc[k])}
    for g in O.GOALS:
        o = Obj(SQ, full, goals=(g,))
        Jc = o.J(); JBc = o.J(W)
        k = pick(Jc); kb = picks(JBc)
        cells[g] = {"optimum": list(map(float, tb[k])), "boot_tau": pct(tb[kb, 0]), "boot_blend": pct(tb[kb, 1]),
                    "tau_vs_pooled": zrow(tb[k, 0] - tb[best, 0], np.std(tb[kb, 0] - tb[bp, 0])),
                    "blend_vs_pooled": zrow(tb[k, 1] - tb[best, 1], np.std(tb[kb, 1] - tb[bp, 1])),
                    "derived_vs_today": zrow(Jc[dk] - Jc[today], np.std(JBc[dk] - JBc[today])),
                    "skill_today": r4(Jc[today]), "skill_derived": r4(Jc[dk]), "skill_own": r4(Jc[k])}
    o4 = Obj(SQ, np.ones(len(y), bool), goals=("playoff",))
    J4 = o4.J(); W4 = weights(len(o4.ids)); JB4 = o4.J(W4)
    k4 = pick(J4); kb4 = picks(JB4)
    cells["playoff_2023_26"] = {"optimum": list(map(float, tb[k4])), "boot_tau": pct(tb[kb4, 0]), "boot_blend": pct(tb[kb4, 1]),
                                "derived_vs_today": zrow(J4[dk] - J4[today], np.std(JB4[dk] - JB4[today])),
                                "skill_today": r4(J4[today]), "skill_derived": r4(J4[dk])}
    res["cells"] = cells
    res["tau_curve"] = {f"{t:g}": {"J": r4(J0[ki[("c", t, derived[1], "all")]]),
                                   **{n: r4(Obj(SQ[[ki[("c", t, derived[1], "all")]]], full & (week >= lo) & (week <= hi)).J()[0])
                                      for n, (lo, hi) in O.BANDS.items()},
                                   **{g: r4(Obj(SQ[[ki[("c", t, derived[1], "all")]]], full, goals=(g,)).J()[0]) for g in O.GOALS}}
                        for t in O.TAUS}
    res["blend_curve"] = {f"{b:g}": {"J": r4(J0[ki[("c", derived[0], b, "all")]]),
                                     **{n: r4(Obj(SQ[[ki[("c", derived[0], b, "all")]]], full & (week >= lo) & (week <= hi)).J()[0])
                                        for n, (lo, hi) in O.BANDS.items()}} for b in O.BLENDS}

    # ---- 3. the weeks-left shape
    sub = [i for i, k in enumerate(CK) if k[2] in O.SHAPE_BLENDS]
    cb = picks(JB, sub)
    cbest = max(sub, key=lambda i: round(float(J0[i]), 6))
    res["shape"] = {}
    for a in O.SHAPES:
        SK = [(a, t, b, "all") for t in O.TAUS for b in O.SHAPE_BLENDS]
        o = Obj(np.stack([(P[k] - y) ** 2 for k in SK]), full)
        Js = o.J(); JBs = o.J(W)
        k = int(np.argmax(np.round(Js, 6)))
        Dre = JBs.max(axis=0) - JB[cb, np.arange(O.B)]
        res["shape"][f"{a:g}"] = {"best": [SK[k][1], SK[k][2]], "J": r4(Js[k]), "const_best": list(map(float, tb[cbest])),
                                  "J_const": r4(J0[cbest]),
                                  "repicked": zrow(Js[k] - J0[cbest], np.std(Dre)), "repicked_boot_mean": r4(Dre.mean()),
                                  "fixed_pick": zrow(Js[k] - J0[cbest], np.std(JBs[k] - JB[cbest])),
                                  "vs_derived": zrow(Js[k] - J0[dk], np.std(JBs[k] - JB[dk])),
                                  "tau_curve_at_best_blend": {f"{t:g}": r4(Js[SK.index((a, t, SK[k][2], "all"))]) for t in O.TAUS},
                                  "by_season": {str(s): r4(o.J((o.seas == s).astype(float))[k] - ob.J((ob.seas == s).astype(float))[cbest])
                                                for s in O.FULL}}

    # ---- games: this week's head to head and median
    sw_ids = np.unique(sw)
    Wg = weights(len(sw_ids))

    def game_d(pa, pb, mask, loss="brier", wsel=None):
        """mean loss(pa) - mean loss(pb) on mask, bootstrap over season-weeks (negative = pa better)."""
        if not mask.any():
            return {"n": 0}
        f = (lambda p: (p - y) ** 2) if loss == "brier" else \
            (lambda p: -(y * np.log(np.clip(p, eps, 1 - eps)) + (1 - y) * np.log(1 - np.clip(p, eps, 1 - eps))))
        d = sums((f(pa) - f(pb))[None, :], mask, sw, sw_ids)[0]
        n = sums(np.ones((1, len(y))), mask, sw, sw_ids)[0]
        Wm = Wg if wsel is None else Wg
        b = (d @ Wm) / np.maximum(n @ Wm, 1)
        return {"n": int(mask.sum()), "a": r4(f(pa)[mask].mean()), "b": r4(f(pb)[mask].mean()), **zrow(d.sum() / n.sum(), np.std(b))}

    pd_, pt_ = P[CK[dk]], P[CK[today]]
    res["sound_path_constant"] = {
        "pooled_J": zrow(J0[dk] - J0[today], np.std(JB[dk] - JB[today])),
        "by_season": {str(s): r4((ob.J((ob.seas == s).astype(float)))[dk] - (ob.J((ob.seas == s).astype(float)))[today]) for s in O.FULL},
        "playoff_2026": zrow(obp.J()[dk] - obp.J()[today], np.std(obp.J(weights(len(obp.ids)))[dk] - obp.J(weights(len(obp.ids)))[today])),
        "games_brier": game_d(pd_, pt_, games), "games_h2h": game_d(pd_, pt_, gm["h2h"]), "games_med": game_d(pd_, pt_, gm["med"]),
        "games_2026": game_d(pd_, pt_, games & (season == 2026)), "games_logloss": game_d(pd_, pt_, games, "ll"),
        "logloss_J": zrow(*(lambda o: ((o.J()[dk] - o.J()[today]), np.std(o.J(W)[dk] - o.J(W)[today])))(
            Obj(-LL, full, base=-np.ones(len(y)))))}
    obp_w = weights(len(obp.ids)); jb = obp.J(obp_w)
    res["sound_path_constant"]["playoff_2026"] = zrow(obp.J()[dk] - obp.J()[today], np.std(jb[dk] - jb[today]))

    # ---- 4. NOW_AS_CARD
    card = {}
    for name, (t, b) in (("today", O.TODAY), ("derived", derived)):
        pa, pb = P[("c", t, b, "card_now")], P[("c", t, b, "all")]
        diff = np.abs(pa - pb) >= 0.03
        oc = Obj(np.stack([(pa - y) ** 2, (pb - y) ** 2]), full)
        jc, jcb = oc.J(), oc.J(W)
        o26 = Obj(np.stack([(pa - y) ** 2, (pb - y) ** 2]), season == 2026, goals=("playoff",))
        j26, j26b = o26.J(), o26.J(obp_w)
        card[name] = {
            "at": [t, b],
            "games": game_d(pa, pb, games), "h2h": game_d(pa, pb, gm["h2h"]), "med": game_d(pa, pb, gm["med"]),
            "games_logloss": game_d(pa, pb, games, "ll"),
            "by_season": {str(s): game_d(pa, pb, games & (season == s)) for s in sorted(set(season))},
            "bands": {n: game_d(pa, pb, games & (week >= lo) & (week <= hi)) for n, (lo, hi) in O.BANDS.items()},
            "targeted_3pt": game_d(pa, pb, games & diff), "targeted_share": r4(diff[games].mean()),
            "season_odds_J": zrow(jc[0] - jc[1], np.std(jcb[0] - jcb[1])),
            "season_odds_goals": {g: r4((lambda o: o.J()[0] - o.J()[1])(Obj(np.stack([(pa - y) ** 2, (pb - y) ** 2]), full, goals=(g,))))
                                  for g in O.GOALS},
            "playoff_2026": zrow(j26[0] - j26[1], np.std(j26b[0] - j26b[1]))}
        fav = np.where(pa >= 0.5, pa, 1 - pa); won = np.where(pa >= 0.5, y, 1 - y)
        favb = np.where(pb >= 0.5, pb, 1 - pb); wonb = np.where(pb >= 0.5, y, 1 - y)
        card[name]["calibration"] = [
            {"band": f"{lo:.2f}-{hi:.2f}",
             "card_n": int((games & (fav >= lo) & (fav < hi)).sum()), "card_said": r4(fav[games & (fav >= lo) & (fav < hi)].mean()) if (games & (fav >= lo) & (fav < hi)).any() else None,
             "card_won": r4(won[games & (fav >= lo) & (fav < hi)].mean()) if (games & (fav >= lo) & (fav < hi)).any() else None,
             "today_n": int((games & (favb >= lo) & (favb < hi)).sum()), "today_said": r4(favb[games & (favb >= lo) & (favb < hi)].mean()) if (games & (favb >= lo) & (favb < hi)).any() else None,
             "today_won": r4(wonb[games & (favb >= lo) & (favb < hi)].mean()) if (games & (favb >= lo) & (favb < hi)).any() else None}
            for lo, hi in ((0.5, 0.55), (0.55, 0.6), (0.6, 0.7), (0.7, 0.8), (0.8, 1.01))]
    # cell test: the card's gain in weeks 1-12 less its gain in weeks 13-14 (same draws)
    for name, (t, b) in (("today", O.TODAY), ("derived", derived)):
        pa, pb = P[("c", t, b, "card_now")], P[("c", t, b, "all")]
        dd = (pa - y) ** 2 - (pb - y) ** 2
        parts = []
        for m in (games & (week <= 12), games & (week >= 13)):
            d = sums(dd[None, :], m, sw, sw_ids)[0]; n = sums(np.ones((1, len(y))), m, sw, sw_ids)[0]
            parts.append((d.sum() / n.sum(), (d @ Wg) / np.maximum(n @ Wg, 1e-9)))
        ok = (sums(np.ones((1, len(y))), games & (week >= 13), sw, sw_ids)[0] @ Wg) > 0
        card[name]["weeks_1_12"] = game_d(pa, pb, games & (week <= 12))
        card[name]["weeks_1_12_2026"] = game_d(pa, pb, games & (week <= 12) & (season == 2026))
        card[name]["weeks_1_12_targeted"] = game_d(pa, pb, games & (week <= 12) & (np.abs(pa - pb) >= 0.03))
        card[name]["interaction_1_12_less_13_14"] = zrow(parts[0][0] - parts[1][0], np.std((parts[0][1] - parts[1][1])[ok]))
        card[name]["weeks_13_14_by_season"] = {str(s): game_d(pa, pb, games & (week >= 13) & (season == s)) for s in sorted(set(season))}
    # derived constants and the card together against today's everything
    pa, pb = P[("c", *derived, "card_now")], pt_
    oc = Obj(np.stack([(pa - y) ** 2, (pb - y) ** 2]), full)
    card["derived_card_vs_today_all"] = {"games": game_d(pa, pb, games), "games_2026": game_d(pa, pb, games & (season == 2026)),
                                         "season_odds_J": zrow(oc.J()[0] - oc.J()[1], np.std(oc.J(W)[0] - oc.J(W)[1]))}
    res["now_as_card"] = card

    # ---- 5. playoff weeks
    pf = scratch / "po_rows.pkl"
    if pf.exists():
        rows = pickle.load(pf.open("rb"))
        by = {}
        for tau, blend, mode, s, w, t, g, p, yy in rows:
            by.setdefault((tau, blend, mode), []).append((s, w, t, g, p, yy))
        base = by[(48.0, 0.5, "all")]
        ps, pw, pt, pg = (np.array([r[i] for r in base]) for i in range(4))
        py = np.array([r[5] for r in base])
        PP = {k: np.array([r[4] for r in v]) for k, v in by.items()}
        cl = ps * 10000 + pw * 100 + pt
        # a team alive for the goal: skip rows today's and every value agree are 0 or 1
        live = {g: (pg == g) & ~np.all(np.stack([(v < 1e-9) | (v > 1 - 1e-9) for v in PP.values()]), axis=0) for g in ("title", "last")}
        live["game"] = pg == "game"
        cid = {g: np.unique((ps * 100 + pt)[m]) if g != "game" else np.unique(cl[m]) for g, m in live.items()}

        def pd(ka, kb, g, extra=None):
            m = live[g] if extra is None else live[g] & extra
            c = (ps * 100 + pt) if g != "game" else cl
            ids = np.unique(c[m])
            d = sums((((PP[ka] - py) ** 2) - ((PP[kb] - py) ** 2))[None, :], m, c, ids)[0]
            n = sums(np.ones((1, len(py))), m, c, ids)[0]
            Wp = weights(len(ids))
            return {"n": int(m.sum()), "clusters": len(ids), "a": r4(((PP[ka] - py) ** 2)[m].mean()),
                    "b": r4(((PP[kb] - py) ** 2)[m].mean()), **zrow(d.sum() / n.sum(), np.std((d @ Wp) / (n @ Wp)))}
        t0 = (48.0, 0.5, "all")
        po = {"n": {g: int(m.sum()) for g, m in live.items()}, "tau_at_blend_0.5": {}, "blend_at_tau_48": {}, "card": {}}
        for tau in O.PO_TAUS:
            po["tau_at_blend_0.5"][f"{tau:g}"] = {g: pd((tau, 0.5, "all"), t0, g) for g in live}
        for b in O.PO_BLENDS:
            po["blend_at_tau_48"][f"{b:g}"] = {g: pd((48.0, b, "all"), t0, g) for g in live}
        tot = {k: sum(((PP[k] - py) ** 2)[m].mean() for m in live.values()) / 3 for k in PP if k[2] == "all"}
        kbest = min(tot, key=lambda k: (round(tot[k], 6), k[0]))
        po["best_mean_brier"] = {"at": list(kbest[:2]), "mean_brier": r4(tot[kbest]), "today": r4(tot[t0]),
                                 **{g: pd(kbest, t0, g) for g in live}}
        dn = min(O.PO_TAUS, key=lambda x: abs(x - derived[0])), min(O.PO_BLENDS, key=lambda x: abs(x - derived[1]))
        po["derived_nearest"] = {"at": list(dn), **{g: pd((*dn, "all"), t0, g) for g in live}}
        for name, (t, b) in (("today", (48.0, 0.5)), ("derived_nearest", dn)):
            po["card"][name] = {g: pd((t, b, "card_now"), (t, b, "all"), g) for g in live}
            po["card"][name]["game_by_week"] = {str(w): pd((t, b, "card_now"), (t, b, "all"), "game", pw == w) for w in (15, 16, 17)}
        res["playoff_weeks"] = po
    (scratch / "odds.json").write_text(json.dumps(res, indent=1))
    reg = O.protocol.Registry(O.REG)
    reg.record("tau_blend_derived", "derived_constant", {"constant": res["constant"], "sound": res["sound_path_constant"],
                                                         "cells": {k: v["optimum"] for k, v in cells.items()}})
    reg.record("tau_blend_derived", "tau_weeks_left", {a: {k: v[k] for k in ("best", "J", "repicked", "vs_derived")}
                                                       for a, v in res["shape"].items()})
    reg.record("now_as_card", "card_now", {n: {k: card[n][k] for k in ("games", "h2h", "med", "targeted_3pt", "season_odds_J")}
                                           for n in ("today", "derived")})
    if "playoff_weeks" in res:
        reg.record("now_as_card", "playoff_week_path", {"card": res["playoff_weeks"]["card"], "best": res["playoff_weeks"]["best_mean_brier"]})
    print(json.dumps({k: res[k] for k in ("constant", "sound_path_constant")}, indent=1))
