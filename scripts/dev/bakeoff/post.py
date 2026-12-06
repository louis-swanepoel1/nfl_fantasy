"""Bake-off variants built on other variants' walk-forward numbers (offline): player effects (A3, A4), the filtered
form level (H3), ensembles (E1-E4), the nested procedure. Every number for week w uses rows before w only."""
from __future__ import annotations

import json
from collections import defaultdict

import numpy as np

import data as D
import run as R

PE_K, PE_PAST = 30.0, 0.7


def order(M, k):
    idx = np.where(k)[0]
    return idx[np.lexsort((M.week[idx], M.season[idx]))]


def save(name, pos, M, pred, meta=None):
    for s in D.TARGETS:
        k = M.graded & (M.season == s) & ~np.isnan(pred)
        R.save_unit(name, pos, s, "final", np.where(k)[0], {"{}": pred[k]}, meta or {})


def by_week(M):
    k = M.graded & np.isin(M.season, D.TARGETS)
    out = defaultdict(list)
    for i in order(M, k):
        out[(int(M.season[i]), int(M.week[i]))].append(i)
    return sorted(out.items())


def pe30(M, base):
    """own_model.Residuals.effect on the base's own residuals."""
    res = M.y - base
    out = base.copy()
    hist = defaultdict(list)          # pid -> [(season, week, resid)]
    allr = []
    for (s, w), rows in by_week(M):
        ps = [x * (1.0 if ss == s else PE_PAST) for ss, ww, x in allr if ss >= s - 1]
        pn = sum((1.0 if ss == s else PE_PAST) for ss, ww, x in allr if ss >= s - 1)
        pm = sum(ps) / pn if pn else 0.0
        for i in rows:
            sw = sn = 0.0
            for ss, ww, x in hist[M.pid[i]]:
                wt = 1.0 if ss == s else (PE_PAST if ss == s - 1 else 0.0)
                sw += wt * x; sn += wt
            if sn:
                out[i] = max(base[i] + sn / (sn + PE_K) * (sw / sn - pm), 0.0)
        for i in rows:
            if not np.isnan(res[i]):
                hist[M.pid[i]].append((s, w, float(res[i])))
                allr.append((s, w, float(res[i])))
        allr = [t for t in allr if t[0] >= s - 1]
    return out


def bands(M):
    if M.pos == "QB" or "om_yrs" not in M.ci:
        return np.zeros(M.n, int)
    y = np.nan_to_num(M.X[:, M.ci["om_yrs"]], nan=3.0)
    return np.where(y <= 1, 0, np.where(y <= 3, 1, 2))


def buhlmann_params(M, res, band, Y):
    """{band: k} and the carry-over, from residuals of seasons before Y."""
    k = M.graded & (M.season < Y) & ~np.isnan(res)
    ks = {}
    for b in np.unique(band):
        kb = k & (band == b)
        g = defaultdict(list)
        for i in np.where(kb)[0]:
            g[(M.pid[i], int(M.season[i]))].append(res[i])
        g = [np.array(v) for v in g.values() if len(v) >= 2]
        if len(g) < 20:
            ks[int(b)] = None
            continue
        n = np.array([len(v) for v in g], float)
        m = np.array([v.mean() for v in g])
        within = sum(((v - v.mean()) ** 2).sum() for v in g) / (n.sum() - len(g))
        mu = float(np.average(m, weights=n))
        # the n-weighted variance of the means carries within x groups / rows of sampling noise
        between = np.average((m - mu) ** 2, weights=n) - within * len(g) / n.sum()
        ks[int(b)] = (float(within / between), mu) if between > 1e-9 else None
    pm = defaultdict(list)
    for i in np.where(k)[0]:
        pm[(M.pid[i], int(M.season[i]))].append(res[i])
    a, b2 = [], []
    for (p, s), v in pm.items():
        if len(v) >= 4 and len(pm.get((p, s - 1), ())) >= 4:
            a.append(np.mean(pm[(p, s - 1)])); b2.append(np.mean(v))
    carry = float(np.clip(np.polyfit(a, b2, 1)[0], 0.0, 1.0)) if len(a) >= 30 else PE_PAST
    return ks, carry


def buhlmann(M, base):
    res = M.y - base
    band = bands(M)
    out = base.copy()
    hist = defaultdict(list)
    prm = {}
    for (s, w), rows in by_week(M):
        if s not in prm:
            prm[s] = buhlmann_params(M, res, band, s)
        ks, carry = prm[s]
        for i in rows:
            k = ks.get(int(band[i]))
            if k is None:
                continue
            sw = sn = 0.0
            for ss, ww, x in hist[M.pid[i]]:
                wt = 1.0 if ss == s else (carry if ss == s - 1 else 0.0)
                sw += wt * x; sn += wt
            if sn:
                out[i] = max(base[i] + sn / (sn + k[0]) * (sw / sn - k[1]), 0.0)   # against the band's mean residual
        for i in rows:
            if not np.isnan(res[i]):
                hist[M.pid[i]].append((s, w, float(res[i])))
    return out, {str(s): {"k": v[0], "carry": v[1]} for s, v in prm.items()}


KAL_GRID = [(q, qs, qt, p0) for q in (0, .005, .01, .02, .05, .1) for qs in (0, .05, .2, 1) for qt in (0, .2, 1)
            for p0 in (.02, .05, .1, .2)]


KAL_MIN_ROWS = 500


def kal_series(M, res, upto=None):
    """{pid: [(row, season, team, resid)]} in time order."""
    k = M.graded & ~np.isnan(res) & np.isin(M.season, D.TARGETS)
    if upto is not None:
        k &= M.season < upto
    out = defaultdict(list)
    for i in order(M, k):
        out[M.pid[i]].append((i, int(M.season[i]), M.team[i], float(res[i])))
    return out


def kal_loglik(series, q, qs, qt, p0):
    """Profile log-likelihood (r profiled out) of the local-level model with variances in units of r."""
    sv = sl = 0.0
    n = 0
    for obs in series.values():
        m, P, ls, lt = 0.0, p0, None, None
        for _, s, t, x in obs:
            if ls is not None:
                P += q + (qs if s != ls else 0.0) + (qt if t != lt else 0.0)
            f = P + 1.0
            v = x - m
            sv += v * v / f; sl += np.log(f); n += 1
            K = P / f
            m += K * v; P *= 1.0 - K
            ls, lt = s, t
    return -0.5 * n * np.log(sv / n) - 0.5 * sl if n else -np.inf


def centred(M, res):
    """Residuals less the position's mean residual over earlier rows of this season and last (as pe30's)."""
    out = res.copy()
    allr = []
    for (s, w), rows in by_week(M):
        allr = [t for t in allr if t[0] >= s - 1]
        pn = sum((1.0 if ss == s else PE_PAST) for ss, x in allr)
        pm = sum(x * (1.0 if ss == s else PE_PAST) for ss, x in allr) / pn if pn else 0.0
        for i in rows:
            out[i] = res[i] - pm
        allr.extend((s, float(res[i])) for i in rows if not np.isnan(res[i]))
    return out


def kalman(M, base, centre=False):
    res = M.y - base
    if centre:
        res = centred(M, res)
    out = base.copy()
    prm = {}
    state = {}                        # pid -> [m, P, last season, last team]
    for (s, w), rows in by_week(M):
        if s not in prm:
            ser = kal_series(M, res, upto=s)
            prm[s] = max(KAL_GRID, key=lambda g: kal_loglik(ser, *g)) if sum(map(len, ser.values())) >= KAL_MIN_ROWS else None
            state = {}
            if prm[s]:
                q, qs, qt, p0 = prm[s]
                for pid, obs in ser.items():
                    m, P, ls, lt = 0.0, p0, None, None
                    for _, ss, t, x in obs:
                        if ls is not None:
                            P += q + (qs if ss != ls else 0.0) + (qt if t != lt else 0.0)
                        K = P / (P + 1.0)
                        m += K * (x - m); P *= 1.0 - K
                        ls, lt = ss, t
                    state[pid] = [m, P, ls, lt]
        if not prm[s]:
            continue
        q, qs, qt, p0 = prm[s]
        for i in rows:
            st = state.get(M.pid[i])
            if st:
                out[i] = max(base[i] + st[0], 0.0)
        for i in rows:
            if np.isnan(res[i]):
                continue
            st = state.setdefault(M.pid[i], [0.0, p0, None, None])
            if st[2] is not None:
                st[1] += q + (qs if s != st[2] else 0.0) + (qt if M.team[i] != st[3] else 0.0)
            K = st[1] / (st[1] + 1.0)
            st[0] += K * (res[i] - st[0]); st[1] *= 1.0 - K
            st[2], st[3] = s, M.team[i]
    return out, {str(s): v for s, v in prm.items()}


# ------------------------------------------------------------------------------------------- ensembles
FAMILY_DEFAULT = {"L": "L2", "A": "A3", "H": "H3", "M": "M1"}


def family_members(pos):
    import score as S
    names = [n for n in S.variants_on_disk(pos) if n[0] in "LAHM" and n[1:].isdigit()]
    return {f: [n for n in names if n[0] == f] for f in "LAHM"}


def best_before(M, preds: dict, Y, default):
    """The name with the lowest MAE on the test seasons before Y (equal season weights); `default` for the first."""
    seas = [s for s in D.TARGETS if s < Y]
    if not seas or not preds:
        return default
    def mae(p):
        return np.mean([np.abs(p - M.y)[M.graded & (M.season == s) & ~np.isnan(p)].mean() for s in seas])
    return min(preds, key=lambda n: mae(preds[n]))


def members(pos, M):
    """{season: [champ + one member a family]} and the stacked member arrays per season."""
    fam = family_members(pos)
    P = {n: R.final_preds(n, pos, M) for f in fam.values() for n in f}
    out = {}
    for Y in D.TARGETS:
        pick = []
        for f in "LAHM":
            d = FAMILY_DEFAULT[f] if FAMILY_DEFAULT[f] in P else (fam[f][0] if fam[f] else None)
            if d:
                pick.append(best_before(M, {n: P[n] for n in fam[f]}, Y, d))
        out[Y] = pick
    return out, P


def lad_simplex(A, y):
    """Weights >= 0 summing to 1 that minimise sum |y - A w| (a linear programme)."""
    from scipy.optimize import linprog
    n, k = A.shape
    c = np.concatenate([np.zeros(k), np.ones(n)])
    I = np.eye(n)
    G = np.vstack([np.hstack([A, -I]), np.hstack([-A, -I])])
    h = np.concatenate([y, -y])
    r = linprog(c, A_ub=G, b_ub=h, A_eq=np.concatenate([np.ones(k), np.zeros(n)])[None], b_eq=[1.0],
                bounds=[(0, None)] * (k + n), method="highs")
    return r.x[:k] if r.success else np.full(k, 1.0 / k)


def stack(M, mem, P, split=None, max_rows=6000):
    """Walk-forward LAD stack. split: a boolean array; weights are fitted separately on each side."""
    out = np.full(M.n, np.nan)
    wts = {}
    seen = []
    for (s, w), rows in by_week(M):
        rows = np.array(rows)
        A_now = np.column_stack([M.champ[rows]] + [P[n][rows] for n in mem[s]])
        past = np.array(seen[-max_rows:], int)
        for side in ((None,) if split is None else (True, False)):
            kr = np.ones(len(rows), bool) if side is None else (split[rows] == side)
            kp = np.ones(len(past), bool) if side is None else (split[past] == side)
            if not kr.any():
                continue
            if kp.sum() >= 300:
                A = np.column_stack([M.champ[past[kp]]] + [P[n][past[kp]] for n in mem[s]])
                wt = lad_simplex(A, M.y[past[kp]])
            else:
                wt = np.full(A_now.shape[1], 1.0 / A_now.shape[1])
            out[rows[kr]] = A_now[kr] @ wt
            wts[f"{s}-{w}-{side}"] = [round(float(x), 3) for x in wt]
        seen.extend(rows.tolist())
    return out, wts


def ensembles(pos, log=print):
    import variants as VS
    import engines as E
    M = VS.mat(pos)
    mem, P = members(pos, M)
    log(pos, "members", json.dumps(mem))
    e1 = np.full(M.n, np.nan)
    for s in D.TARGETS:
        k = M.season == s
        e1[k] = np.mean([M.champ[k]] + [P[n][k] for n in mem[s]], 0)
    save("E1", pos, M, e1, {"members": mem})
    e2, w2 = stack(M, mem, P)
    save("E2", pos, M, e2, {"members": mem, "last_weights": {k: v for k, v in list(w2.items())[-3:]}})
    V, _ = E.legacy_values(M, M.legacy)
    lead = (V["qb_start"] >= 0.5) if pos == "QB" else (V["om_lead"] >= 0.5)
    early = (M.week <= 4) if pos == "QB" else (V["om_g"] < 4)
    low = np.nan_to_num(M.champ, nan=0.0) < 6.0
    e3 = np.mean([stack(M, mem, P, sp)[0] for sp in (lead, early, low)], 0)
    save("E3", pos, M, e3, {"members": mem})
    if "L2" in P and "M1" in P:
        save("E4", pos, M, (P["L2"] + P["M1"]) / 2.0)


def nested(pos, names=None):
    """4.5 (b): each season, the variant with the lowest MAE on the test seasons before it (2021: the champion)."""
    import score as S
    import variants as VS
    M = VS.mat(pos)
    names = names or [n for n in S.variants_on_disk(pos) if n != "champ_fs"]
    P = {n: R.final_preds(n, pos, M) for n in names}
    P["champ"] = M.champ
    out = np.full(M.n, np.nan)
    picks = {}
    for Y in D.TARGETS:
        picks[Y] = best_before(M, P, Y, "champ")
        out[M.season == Y] = P[picks[Y]][M.season == Y]
    save("NESTED", pos, M, out, {"picks": picks})
    return picks


def run_post(code, pos):
    import variants as VS
    M = VS.mat(pos)
    if code == "E":
        return ensembles(pos)
    if code == "E56":      # second wave: the cheapest blends, no fitted weights
        l2, m1 = R.final_preds("L2", pos, M), R.final_preds("M1", pos, M)
        save("E5", pos, M, (M.champ + l2) / 2.0)
        save("E6", pos, M, (M.champ + l2 + m1) / 3.0)
        return print("E5 E6", pos, "done", flush=True)
    if code == "NESTED":
        return print(pos, nested(pos))
    base = R.final_preds("L2", pos, M)
    if code == "A3":
        save("A3", pos, M, pe30(M, base))
    elif code == "A4":
        p, meta = buhlmann(M, base)
        save("A4", pos, M, p, meta)
    elif code in ("H3", "H3c"):
        p, meta = kalman(M, base, centre=code == "H3c")
        save(code, pos, M, p, meta)
    print(code, pos, "done", flush=True)
