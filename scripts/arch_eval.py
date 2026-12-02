"""Can the matrix learn faster, and is ridge the right model? (offline; numpy; not in CI)

    python scripts/arch_eval.py walk     # 0. walk-forward predictions of the champion, every challenger and Sleeper (cached)
    python scripts/arch_eval.py soft     # a. soft challenger weights that grow with evidence (online.py)
    python scripts/arch_eval.py split    # b. within-season Bayesian update of the weights, a prior strength per factor group
    python scripts/arch_eval.py trees    # c. model class: boosted residual trees (and a median-calibration control)
    python scripts/arch_eval.py all      # everything, then reports/architecture.json

Protocol (scripts/protocol.py): every season 2021-2026 is predicted week by week;
every setting (prior strength, forgetting, learning rate) used for season Y is
chosen only on seasons before Y (protocol.selection_seasons, equal weights).
Every loss is against the points actually scored (MAE); Sleeper's projection is
an input factor and a benchmark line, never a target. Comparisons are paired on
identical rows and clustered by team-game (stats.paired_diff); a change is
judged by protocol.adopt (pooled > 2 SE and >= 0.5%, wins or ties in 4 of 6
seasons, not worse on 2026).

The champion per position is the matrix's live design (reports/design_selection.json),
with each season's own "helped" factors (select_factors, rolling), as
select_design.challenger_evidence scores it; its challengers are the matrix designs from
challengers.matrix_registry (benchmark research: the weekly loop's champion is own_model).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import calibrate as C  # noqa: E402
import challengers as CH  # noqa: E402
import matrix as M  # noqa: E402
import online as O  # noqa: E402
import protocol as P  # noqa: E402
import select_factors as SF  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

OUT = ROOT / "reports" / "architecture.json"
POSITIONS = ("QB", "RB", "WR", "TE", "K", "DEF")
SEASONS = list(range(P.FIRST_SEASON, P.CURRENT + 1))
TARGETS = list(range(P.FIRST_SCORED, P.CURRENT + 1))


def log(*a):
    print(*a, flush=True)


# ---------------------------------------------------------------------------
# 0. Walk-forward predictions
# ---------------------------------------------------------------------------
def setup():
    t = time.time()
    D = C.Data(C.load_rows(), C.opponents())
    fsel = SF.load()
    roll = {int(k): v for k, v in fsel["rolling"].items()}
    choice, _ = M.load_selection()
    choice = {p: choice.get(p, "all") for p in POSITIONS}
    reg = design_registry(choice)
    log(f"{D.n} rows ({time.time() - t:.0f}s); champion {choice}")
    return D, roll, choice, reg


def design_registry(choice: dict) -> dict:
    """The matrix designs' challengers (challengers.matrix_registry: each has a "design"). Not
    challengers.registry, which is own_model's weekly loop (switch dict in, no designs)."""
    return CH.matrix_registry(choice)


def designs_of(reg: dict, choice: dict) -> list[str]:
    return sorted({c["design"] for r in reg.values() for c in r["challengers"]} | set(choice.values()) | {"raw_sleeper"})


MEDIAN_ALL = False   # --median: every fitted design gets the median offsets (section "median")


def _forced(design: str, helped: dict):
    fn = C.design_fn(design, helped)
    if not MEDIAN_ALL:
        return fn

    def g(pos):
        sp = fn(pos)
        return sp if sp[0] == "raw" else (sp[0], sp[1], sp[2], True)
    return g


def walk_all(D, roll, choice, reg) -> dict[str, np.ndarray]:
    designs = designs_of(reg, choice)
    h = hashlib.sha1(json.dumps([designs, sorted(roll.items(), key=str), D.n, MEDIAN_ALL], default=str).encode())
    for f in ("matrix.py", "calibrate.py"):
        h.update((ROOT / "scripts" / f).read_bytes())
    path = CACHE / f"arch_preds_{h.hexdigest()[:10]}.npz"
    if path.exists():
        z = np.load(path)
        return {k: z[k] for k in z.files}
    t = time.time()
    preds = C.walk_seasons(D, lambda s: {d: _forced(d, roll.get(s, {})) for d in designs}, SEASONS)
    np.savez_compressed(path, **preds)
    log(f"walked {len(designs)} designs over {SEASONS[0]}-{SEASONS[-1]} ({time.time() - t:.0f}s)")
    return preds


def champion(D, preds, choice) -> np.ndarray:
    out = np.full(D.n, np.nan)
    for p in POSITIONS:
        k = D.pos == p
        out[k] = preds[choice[p]][k]
    return out


# ---------------------------------------------------------------------------
# Scoring helpers
# ---------------------------------------------------------------------------
def per_season_mae(D, pred, mask) -> dict:
    out = {}
    for s in SEASONS:
        m = mask & (D.season == s) & ~np.isnan(pred)
        if m.any():
            out[s] = float(np.abs(pred[m] - D.actual[m]).mean())
    return out


def pick_setting(maes: dict, Y: int, default):
    """maes[setting][season] -> the setting with the lowest equal-weight mean over
    the seasons before Y (protocol.selection_seasons); `default` when none has data."""
    sel = P.selection_seasons(Y)
    best, val = default, None
    for k, m in maes.items():
        if not all(s in m for s in sel) or not sel:
            continue
        v = sum(m[s] for s in sel) / len(sel)
        if val is None or v < val - 1e-12:
            best, val = k, v
    return best


def verdict(D, champ, new, mask) -> dict:
    """protocol.adopt of `new` over the champion, plus per-season gains in % and bias."""
    m = mask & ~np.isnan(champ) & ~np.isnan(new)
    per = C.by_season(D, champ, new, m, TARGETS)
    v = P.adopt({Y: d for Y, d in per.items() if d.get("n")})
    e_c, e_n = D.actual[m & np.isin(D.season, TARGETS)] - champ[m & np.isin(D.season, TARGETS)], \
        D.actual[m & np.isin(D.season, TARGETS)] - new[m & np.isin(D.season, TARGETS)]
    v["bias_champion"] = round(float(e_c.mean()), 3) if len(e_c) else None
    v["bias_new"] = round(float(e_n.mean()), 3) if len(e_n) else None
    return v


def pct_row(v: dict) -> str:
    s = " ".join(f"{Y}:{100 * (d['pct'] or 0):+.2f}" for Y, d in v["seasons"].items())
    p = v["pooled"]
    return (f"{s} | pooled {100 * (p['pct'] or 0):+.2f}% z {p['z']} ({v['wins_or_ties']}/6) "
            f"{'ADOPT' if v['adopt'] else 'no'}")


def sleeper_line(D, champ, preds, mask) -> dict:
    """Benchmark line only: the champion's gain over Sleeper's projection as is."""
    sl = preds["raw_sleeper"]
    m = mask & ~np.isnan(sl) & ~np.isnan(champ)
    per = C.by_season(D, sl, champ, m, TARGETS)
    return P.pooled({Y: d for Y, d in per.items() if d.get("n")})


# ---------------------------------------------------------------------------
# a. Soft challenger weights
# ---------------------------------------------------------------------------
N0S = [30, 100, 300, 1000, 3000, 10000]
RHOS = [1.0, 0.98, 0.95, 0.9, 0.8]
CARRY = [True, False]
ETAS = [0.003, 0.01, 0.03, 0.1, 0.3]
DEFAULT_SOFT = (1000, 1.0, True)


def week_keys(D, mask):
    keys = sorted({(int(s), int(w)) for s, w in zip(D.season[mask], D.week[mask])})
    return keys


def soft_stats(D, champ, chal_list, mask):
    """Per graded week: A (k x k), b (k), n, and Hedge grid losses per challenger. numpy
    mirror of online.week_stats (parity: tests/test_online.py)."""
    keys = week_keys(D, mask)
    k = len(chal_list)
    A = np.zeros((len(keys), k, k)); b = np.zeros((len(keys), k)); n = np.zeros(len(keys))
    L = np.zeros((len(keys), k, len(O.GRID)))
    grid = np.array(O.GRID)
    for i, (s, w) in enumerate(keys):
        m = mask & (D.season == s) & (D.week == w)
        r = D.actual[m] - champ[m]
        d = np.column_stack([c[m] - champ[m] for c in chal_list])
        A[i] = d.T @ d; b[i] = d.T @ r; n[i] = m.sum()
        L[i] = np.abs(r[None, :, None] - d.T[:, :, None] * grid[None, None, :]).sum(1)
    return keys, A, b, n, L


def _weights(keys, target, rho, carry):
    t = O.ordinal(*target)
    w = np.array([(rho ** (t - O.ordinal(*k) - 1)) if (k < target and (carry or k[0] == target[0])) else 0.0
                  for k in keys])
    return w


def joint_alpha_np(A, b, n, w, n0):
    """online.joint_alphas on discounted sums (same active-set rule)."""
    Aw = np.tensordot(w, A, 1); bw = w @ b; nw = w @ n
    k = len(bw)
    if nw <= 0:
        return np.zeros(k)
    active = [i for i in range(k) if Aw[i, i] > 1e-12]
    alpha = np.zeros(k)
    while active:
        sub = Aw[np.ix_(active, active)] + np.diag(n0 * np.diag(Aw)[active] / nw)
        try:
            sol = np.linalg.solve(sub, bw[active])
        except np.linalg.LinAlgError:
            break
        if (sol >= 0).all():
            alpha[active] = sol
            break
        active = [i for i, x in zip(active, sol) if x > 0]
    alpha = np.clip(alpha, 0, O.ALPHA_MAX)
    if alpha.sum() > 1:
        alpha = alpha / alpha.sum()
    return alpha


def hedge_alpha_np(L, n, w, eta, prior0=0.5):
    Lw = np.tensordot(w, L, 1)[0]
    if w @ n <= 0:
        return 0.0
    prior = np.array([prior0] + [(1 - prior0) / (len(O.GRID) - 1)] * (len(O.GRID) - 1))
    q = prior * np.exp(-eta * (Lw - Lw.min()))
    return float((np.array(O.GRID) * q).sum() / q.sum())


def soft_run(D, champ, chal_list, mask, method, setting, stats=None):
    """Blended predictions over every graded week in `mask`, and the alpha path."""
    keys, A, b, n, L = stats or soft_stats(D, champ, chal_list, mask)
    out = np.full(D.n, np.nan)
    path = {}
    for target in keys:
        if method == "hedge":
            eta, rho, carry = setting
            al = np.array([hedge_alpha_np(L[:, i:i + 1], n, _weights(keys, target, rho, carry), eta)
                           for i in range(len(chal_list))])
        else:
            n0, rho, carry = setting
            al = joint_alpha_np(A, b, n, _weights(keys, target, rho, carry), n0)
        m = mask & (D.season == target[0]) & (D.week == target[1])
        v = champ[m] + sum(a * (c[m] - champ[m]) for a, c in zip(al, chal_list))
        out[m] = np.maximum(v, 0.0)
        path[target] = al.tolist()
    return out, path


def soft_tuned(D, champ, chal_list, mask, method):
    """Rolling origin: season Y uses the setting with the lowest MAE on the seasons before it."""
    stats = soft_stats(D, champ, chal_list, mask)
    grid = ([(e, r, c) for e in ETAS for r in RHOS for c in CARRY] if method == "hedge"
            else [(n0, r, c) for n0 in N0S for r in RHOS for c in CARRY])
    runs, maes = {}, {}
    for g in grid:
        runs[g] = soft_run(D, champ, chal_list, mask, method, g, stats)
        maes[g] = per_season_mae(D, runs[g][0], mask)
    out = np.full(D.n, np.nan)
    path, chosen = {}, {}
    default = (0.03, 1.0, True) if method == "hedge" else DEFAULT_SOFT
    for Y in TARGETS:
        g = pick_setting(maes, Y, default)
        chosen[Y] = g
        k = D.season == Y
        out[k] = runs[g][0][k]
        path.update({key: a for key, a in runs[g][1].items() if key[0] == Y})
    return out, path, chosen


def soft(D, preds, choice, reg, champ=None, chal_preds=None, singles=True) -> dict:
    champ = champion(D, preds, choice) if champ is None else champ
    chal_preds = chal_preds or {p: preds for p in POSITIONS}
    res = {"method": ("value = champion + sum alpha_c (challenger_c - champion); alpha = posterior mean of "
                      "the champion's out-of-sample residual (actual - champion) regressed on the challengers' "
                      "differences, prior centred on 0 worth N0 player-weeks, evidence fading by RHO a week; "
                      "N0/RHO/CARRY chosen per position on seasons before each target"),
           "grid": {"n0": N0S, "rho": RHOS, "carry": CARRY, "eta": ETAS}, "positions": {}}
    blended_all = champ.copy()
    for p in POSITIONS:
        cids = [c["design"] for c in reg[p]["challengers"]]
        preds = chal_preds[p]
        mask = D.graded & (D.pos == p) & ~np.isnan(champ)
        for c in cids:
            mask &= ~np.isnan(preds[c])
        t = time.time()
        pr = {"rows": int((mask & np.isin(D.season, TARGETS)).sum()), "challengers": cids,
              "sleeper_benchmark": sleeper_line(D, champ, preds, mask), "single": {}, "hedge": {}}
        # joint blend of every challenger
        jb, jpath, jch = soft_tuned(D, champ, [preds[c] for c in cids], mask, "bayes")
        pr["joint"] = verdict(D, champ, jb, mask)
        pr["joint"]["chosen"] = {Y: list(g) for Y, g in jch.items()}
        pr["joint"]["path"] = {f"{s}-{w:02d}": [round(a, 3) for a in al] for (s, w), al in sorted(jpath.items())
                               if s >= 2025}
        blended_all[mask] = np.where(np.isnan(jb[mask]), champ[mask], jb[mask])
        log(f"{p} joint ({len(cids)}): {pct_row(pr['joint'])} chosen {jch}")
        for c in (cids if singles else []):
            sb, spath, sch = soft_tuned(D, champ, [preds[c]], mask, "bayes")
            v = verdict(D, champ, sb, mask)
            v["chosen"] = {Y: list(g) for Y, g in sch.items()}
            v["path"] = {f"{s}-{w:02d}": round(al[0], 3) for (s, w), al in sorted(spath.items()) if s >= 2025}
            hard = verdict(D, champ, preds[c], mask)
            v["hard_switch"] = {"pooled": hard["pooled"], "adopt": hard["adopt"], "wins_or_ties": hard["wins_or_ties"]}
            pr["single"][c] = v
            log(f"  {p} soft {c}: {pct_row(v)}  [switch outright: {100 * (hard['pooled']['pct'] or 0):+.2f}%]")
        for c in ([c for c in cids if "+" in c and not c.startswith("own")][:4] if singles else []):
            hb, hpath, hch = soft_tuned(D, champ, [preds[c]], mask, "hedge")
            v = verdict(D, champ, hb, mask)
            v["chosen"] = {Y: list(g) for Y, g in hch.items()}
            v["path"] = {f"{s}-{w:02d}": round(al[0], 3) for (s, w), al in sorted(hpath.items()) if s >= 2025}
            pr["hedge"][c] = v
            log(f"  {p} hedge {c}: {pct_row(v)}")
        res["positions"][p] = pr
        log(f"  ({time.time() - t:.0f}s)")
    mask = D.graded & ~np.isnan(champ) & ~np.isnan(blended_all)
    res["all_joint"] = verdict(D, champ, blended_all, mask)
    log(f"ALL joint: {pct_row(res['all_joint'])}")
    res["_pred"] = blended_all
    # Live settings: chosen on 2021-2026 (what the weekly loop would use from now on).
    res["live_settings"] = {}
    return res


# ---------------------------------------------------------------------------
# b. Within-season Bayesian update, a prior strength per factor group
# ---------------------------------------------------------------------------
FGROUPS = {
    "anchor": {"sleeper", "model", "qb_own"},
    "usage": {"vol", "recent", "xfp", "rz", "gl", "snap4", "snap_x_imp", "opp_x_imp", "depth1", "depth3p",
              "committee", "vacated", "rec_out", "qb_start"},
}
LAMS = [100.0, 300.0, 1000.0, 3000.0, 10000.0, 1e9]
FORGET = [1.0, 0.85]


def fgroup(name: str) -> str:
    for g, s in FGROUPS.items():
        if name in s:
            return g
    return "env"


def split_combos():
    return [(li, la, lu, le, rho) for li in LAMS for la in LAMS for lu in LAMS for le in LAMS for rho in FORGET]


def split_walk(D, roll, choice, season, combos, mask_eval):
    """For each combo: predictions over `season`'s graded rows (n_combos x rows), and
    the row index. Prior = the champion's fit on seasons before `season`; each week the
    current season's earlier rows update it: (Z'WZ + L) b = Z'Wy + L b_prior, L = diag
    of each coefficient's prior strength in player-weeks."""
    combos_arr = np.array(combos)
    out_idx, out_pred = [], []
    for p in POSITIONS:
        d = choice[p]
        sp = M.spec(d, p, roll.get(season, {}))
        if sp[0] == "raw":
            continue
        positions, names = sp[1], list(sp[2])
        prior = C.fit_np(D, D.season < season, positions, season, names)
        if prior is None:
            continue
        own = d.split("+")[0] in ("own", "own_split") and M.CALIBRATE_OWN
        groups = ["int"] + [fgroup(n) for n in names]
        gidx = {"int": 0, "anchor": 1, "usage": 2, "env": 3}
        lam = combos_arr[:, [gidx[g] for g in groups]]           # (C, d+1)
        rho = combos_arr[:, 4]
        weeks = C.proto_weeks(season)
        cur_rows = D.trainable & (D.season == season) & np.isin(D.pos, positions)
        sel = np.where(cur_rows | (mask_eval & (D.season == season) & (D.pos == p)))[0]
        Zs = np.hstack([np.ones((len(sel), 1)), (D.X(names, sel) - prior["mu"]) / prior["sd"]])
        pos_in = {i: j for j, i in enumerate(sel)}
        wk_stats = {}
        for w in range(1, 19):
            r = [pos_in[i] for i in np.where(cur_rows & (D.week == w))[0]]
            if r:
                Z = Zs[r]; y = D.actual[sel[r]]
                wk_stats[w] = (Z.T @ Z, Z.T @ y)
        b0 = prior["beta"]
        for w in weeks:
            test = np.where(mask_eval & (D.season == season) & (D.week == w) & (D.pos == p))[0]
            if not len(test):
                continue
            ws = [x for x in wk_stats if x < w]
            Ad = len(b0)
            if ws:
                fr = rho[:, None] ** np.array([w - 1 - x for x in ws])[None, :]      # (C, k)
                AA = np.stack([wk_stats[x][0] for x in ws]); bb = np.stack([wk_stats[x][1] for x in ws])
                A = np.tensordot(fr, AA, 1)                                          # (C, d, d)
                bv = fr @ bb                                                          # (C, d)
            else:
                A = np.zeros((len(combos), Ad, Ad)); bv = np.zeros((len(combos), Ad))
            Lm = lam[:, :, None] * np.eye(Ad)[None]
            beta = np.linalg.solve(A + Lm, (bv + lam * b0[None, :])[..., None])[..., 0]   # (C, d)
            Zt = Zs[[pos_in[i] for i in test]]
            pred = np.maximum(beta @ Zt.T, 0.0)                                       # (C, n)
            if own:
                train = (D.season < season) | ((D.season == season) & (D.week < w))
                for ci in range(len(combos)):
                    m = {"names": names, "mu": prior["mu"], "sd": prior["sd"], "beta": beta[ci]}
                    offs = C.median_offsets(D, train, m, positions, season)
                    pred[ci] = C.apply_offsets(D, pred[ci], test, offs)
            out_idx.append(test); out_pred.append(pred)
    if not out_idx:
        return np.array([], int), np.zeros((len(combos), 0))
    return np.concatenate(out_idx), np.concatenate(out_pred, axis=1)


def split(D, preds, roll, choice) -> dict:
    champ = champion(D, preds, choice)
    combos = split_combos()
    mask = D.graded & ~np.isnan(champ)
    t = time.time()
    by_season = {}
    for s in SEASONS:
        by_season[s] = split_walk(D, roll, choice, s, combos, mask)
        log(f"split {s}: {by_season[s][1].shape} ({time.time() - t:.0f}s)")
    # MAE per combo per season per position
    maes = {p: {} for p in POSITIONS}
    for s, (idx, pr) in by_season.items():
        if not len(idx):
            continue
        err = np.abs(pr - D.actual[idx][None, :])
        for p in POSITIONS:
            k = D.pos[idx] == p
            if k.any():
                mm = err[:, k].mean(1)
                for ci, c in enumerate(combos):
                    maes[p].setdefault(c, {})[s] = float(mm[ci])
    variants = {
        "split (a prior strength per group + forgetting)": lambda c: True,
        "equal (one prior strength for all)": lambda c: c[0] == c[1] == c[2] == c[3] and c[4] == 1.0,
        "level only (intercept adapts)": lambda c: c[1] == c[2] == c[3] == 1e9 and c[4] == 1.0,
        "usage fast (usage + intercept adapt)": lambda c: c[1] == c[3] == 1e9 and c[4] == 1.0,
    }
    default = (1000.0, 1000.0, 1000.0, 1000.0, 1.0)
    res = {"method": ("prior = the champion fitted on earlier seasons; each week the current season's earlier rows "
                      "update its weights: (Z'Z + L) b = Z'y + L b_prior, L = prior strength in player-weeks per "
                      "group (intercept, anchor = Sleeper/our model, usage, environment), optional forgetting of "
                      "older current-season weeks; strengths chosen per position on seasons before each target "
                      "(2021: a pre-declared 1000 for all, no earlier season has a prior)"),
           "lams": LAMS, "forget": FORGET, "groups": {k: sorted(v) for k, v in FGROUPS.items()}, "variants": {}}
    for vname, keep in variants.items():
        new = np.full(D.n, np.nan)
        chosen = {}
        for p in POSITIONS:
            sub = {c: m for c, m in maes[p].items() if keep(c)}
            if not sub:
                continue
            for Y in TARGETS:
                c = pick_setting(sub, Y, default if keep(default) else next(iter(sub)))
                chosen.setdefault(p, {})[Y] = list(c)
                ci = combos.index(c)
                idx, pr = by_season[Y]
                k = D.pos[idx] == p
                new[idx[k]] = pr[ci, k]
        # raw designs (none today) keep the champion
        new = np.where(np.isnan(new) & mask, champ, new)
        out = {"chosen": chosen, "positions": {}}
        for p in POSITIONS + ("ALL",):
            m = mask & ((D.pos == p) if p != "ALL" else True) & np.isin(D.season, TARGETS)
            out["positions"][p] = verdict(D, champ, new, m)
            log(f"{vname} {p}: {pct_row(out['positions'][p])}")
        res["variants"][vname] = out
    return res


# ---------------------------------------------------------------------------
# c. Model class: boosted residual trees on the champion (stdlib-evaluable)
# ---------------------------------------------------------------------------
TREE = {"n_trees": 60, "depth": 2, "lr": 0.1, "min_leaf": 200, "bins": 32}


def _bins(X, edges):
    return np.stack([np.searchsorted(edges[j], X[:, j], side="left") for j in range(X.shape[1])], 1)


def fit_gbm(X, r, w, cfg=TREE):
    """LAD gradient boosting (Friedman's LAD-TreeBoost): trees fitted to sign(residual),
    leaves = weighted median of the residual. Histogram splits on quantile bins."""
    nb = cfg["bins"]
    edges = [np.unique(np.quantile(X[:, j], np.linspace(0, 1, nb + 1)[1:-1])) for j in range(X.shape[1])]
    B = _bins(X, edges)
    F = X.shape[1]
    off = np.arange(F) * (nb + 1)
    init = wmedian(r, w)
    f = np.full(len(r), init)
    trees = []
    for _ in range(cfg["n_trees"]):
        g = np.sign(r - f)
        nodes = []
        leaf_of = np.zeros(len(r), int)

        def grow(idx, depth):
            me = len(nodes)
            nodes.append(None)
            if depth < cfg["depth"] and len(idx) >= 2 * cfg["min_leaf"]:
                gi, wi = g[idx], w[idx]
                flat = (B[idx] + off).ravel()
                sg = np.bincount(flat, weights=np.repeat(gi * wi, F), minlength=F * (nb + 1)).reshape(F, nb + 1)
                sw = np.bincount(flat, weights=np.repeat(wi, F), minlength=F * (nb + 1)).reshape(F, nb + 1)
                sc = np.bincount(flat, minlength=F * (nb + 1)).reshape(F, nb + 1)
                cg, cw, cc = sg.cumsum(1), sw.cumsum(1), sc.cumsum(1)
                tg, tw, tc = cg[:, -1:], cw[:, -1:], cc[:, -1:]
                ok = (cc >= cfg["min_leaf"]) & (tc - cc >= cfg["min_leaf"]) & (cw > 0) & (tw - cw > 0)
                gain = np.where(ok, cg ** 2 / np.where(cw > 0, cw, 1) + (tg - cg) ** 2 / np.where(tw - cw > 0, tw - cw, 1)
                                - tg ** 2 / tw, -np.inf)
                j, b = np.unravel_index(np.argmax(gain), gain.shape)
                if np.isfinite(gain[j, b]) and gain[j, b] > 1e-9:
                    left = idx[B[idx, j] <= b]
                    right = idx[B[idx, j] > b]
                    thr = float(edges[j][b]) if b < len(edges[j]) else float("inf")
                    li = grow(left, depth + 1)
                    ri = grow(right, depth + 1)
                    nodes[me] = {"f": int(j), "t": thr, "l": li, "r": ri}
                    return me
            v = wmedian(r[idx] - f[idx], w[idx])
            nodes[me] = {"v": float(v)}
            leaf_of[idx] = me
            return me
        grow(np.arange(len(r)), 0)
        f += cfg["lr"] * np.array([nodes[i]["v"] for i in leaf_of])
        trees.append(nodes)
    return {"init": float(init), "lr": cfg["lr"], "trees": trees}


def wmedian(v, w):
    if len(v) == 0:
        return 0.0
    o = np.argsort(v)
    cw = np.cumsum(w[o])
    return float(v[o][np.searchsorted(cw, cw[-1] / 2)])


def gbm_predict(model, X):
    out = np.full(len(X), model["init"])
    for tree in model["trees"]:
        node = np.zeros(len(X), int)
        for _ in range(8):
            isleaf = np.array(["v" in tree[i] for i in node])
            if isleaf.all():
                break
            for i in np.unique(node[~isleaf]):
                k = (node == i)
                nd = tree[i]
                node[k] = np.where(X[k, nd["f"]] <= nd["t"], nd["l"], nd["r"])
        out += model["lr"] * np.array([tree[i]["v"] for i in node])
    return out


def tree_features(group: str) -> list[str]:
    extra = [f for g in M.CHALLENGER_GROUPS.values() for f in g["factors"]
             if any(M.group_of(p) == group for p in g["positions"])]
    return list(dict.fromkeys(M.FACTORS[group] + extra))


def trees(D, preds, choice, refit_every: int = 1, champ=None, groups=("skill", "QB", "K", "DEF"),
          verbose=True) -> dict:
    champ = champion(D, preds, choice) if champ is None else champ
    mask = D.graded & ~np.isnan(champ)
    gbm = np.full(D.n, np.nan)
    cal = np.full(D.n, np.nan)
    posc = {p: i for i, p in enumerate(POSITIONS)}
    t = time.time()
    last_model = {}
    for group in groups:
        gpos = C.GROUP_POS[group]
        feats = tree_features(group)
        Xg = np.column_stack([D.col(f) for f in feats] + [champ, np.array([posc[p] for p in D.pos], float)])
        r_all = D.actual - champ
        gm = mask & np.isin(D.pos, gpos)
        for Y in TARGETS:
            model = None
            for w in C.proto_weeks(Y):
                test = gm & (D.season == Y) & (D.week == w)
                if not test.any():
                    continue
                train = gm & ((D.season < Y) | ((D.season == Y) & (D.week < w)))
                # median calibration control: offset per (position, champion bin), this season and last
                cm = train & (D.season >= Y - 1)
                b_tr = np.searchsorted(C.CALIB_EDGES, champ[cm], side="right")
                b_te = np.searchsorted(C.CALIB_EDGES, champ[test], side="right")
                offs = {}
                for p in gpos:
                    for k in range(len(C.CALIB_EDGES) + 1):
                        s = (D.pos[cm] == p) & (b_tr == k)
                        if s.sum() >= 30:
                            offs[(p, k)] = float(np.median(r_all[cm][s]))
                cal[test] = np.maximum(champ[test] + np.array([offs.get((p, k), 0.0) for p, k in
                                                               zip(D.pos[test], b_te)]), 0)
                if model is None or (w - 2) % refit_every == 0:
                    sh = C.DEFAULT.share(Y - D.season[train], len(set(D.week[train & (D.season == Y)].tolist())))
                    cnt = {s: (D.season[train] == s).sum() for s in np.unique(D.season[train])}
                    wts = sh / np.array([cnt[s] for s in D.season[train]])
                    wts = wts / wts.mean()
                    cfg = dict(TREE, min_leaf=TREE["min_leaf"] if group == "skill" else 60)
                    model = fit_gbm(Xg[train], r_all[train], wts, cfg)
                gbm[test] = np.maximum(champ[test] + gbm_predict(model, Xg[test]), 0)
            log(f"trees {group} {Y} ({time.time() - t:.0f}s)")
        last_model[group] = {"features": feats + ["champion", "pos_code"], **(model or {})}
    res = {"config": TREE, "features": {g: tree_features(g) + ["champion", "pos_code"] for g in ("skill", "QB", "K", "DEF")},
           "method": ("LAD boosted trees (depth 2, 60 trees, rate 0.1) fitted each week on the champion's walk-forward "
                      "(out-of-sample) residuals of every earlier week, rows weighted by the data policy; factors = "
                      "the group's factors + every challenger factor + the champion's value + position"),
           "gbm": {}, "median_calibration": {}}
    gbm = np.where(np.isnan(gbm), champ, gbm)
    cal = np.where(np.isnan(cal), champ, cal)
    res["_pred"] = gbm
    for p in POSITIONS + ("ALL",):
        if not verbose:
            break
        m = mask & ((D.pos == p) if p != "ALL" else True)
        res["gbm"][p] = verdict(D, champ, gbm, m)
        res["median_calibration"][p] = verdict(D, champ, cal, m)
        log(f"gbm {p}: {pct_row(res['gbm'][p])}")
        log(f"median-cal {p}: {pct_row(res['median_calibration'][p])}")
    return res, last_model


# ---------------------------------------------------------------------------
# c'. Target: the median, not the mean (matrix's "own" calibration on every design)
# ---------------------------------------------------------------------------
def calibrated_fn(choice: dict, roll_s: dict):
    """The champion design per position with matrix.Models' median offsets (CALIBRATE_OWN)
    applied as for "own": offset per (position, projection bin), training rows only."""
    def fn(pos):
        sp = C.design_fn(choice[pos], roll_s)(pos)
        if sp[0] == "raw":
            return sp
        return (sp[0], sp[1], sp[2], True)
    return fn


def median(D, preds, roll, choice) -> dict:
    champ = champion(D, preds, choice)
    mask = D.graded & ~np.isnan(champ)
    res = {"method": ("every champion design gets matrix.Models' median offsets (median of actual - prediction per "
                      "position and projection bin, this season and last, training rows only), as 'own' already "
                      "does; MAE is minimised by the median and fantasy points are skewed"), "variants": {}}
    out = {}
    for label, hook in (("median offsets", False), ("median offsets + QB backup hook", True)):
        old = C.QB_BACKUP_HOOK
        C.QB_BACKUP_HOOK = hook
        try:
            got = C.walk_seasons(D, lambda s: {"cal": calibrated_fn(choice, roll.get(s, {}))}, SEASONS)["cal"]
        finally:
            C.QB_BACKUP_HOOK = old
        out[label] = got
        res["variants"][label] = {}
        for p in POSITIONS + ("ALL",):
            m = mask & ((D.pos == p) if p != "ALL" else True)
            v = verdict(D, champ, got, m)
            v["vs_sleeper"] = sleeper_line(D, got, preds, m)
            res["variants"][label][p] = v
            log(f"{label} {p}: {pct_row(v)} | bias {v['bias_champion']} -> {v['bias_new']}")
    return res, out


# ---------------------------------------------------------------------------
# The recommended stack, step by step
# ---------------------------------------------------------------------------
def rank_metrics(D, pred, mask) -> dict:
    """Decisions, not just level: Spearman per position-week (pooled), and across RB/WR/TE
    together per week (the flex call), against actual points."""
    out = {}
    for p in POSITIONS:
        out[p] = C.summary(D, pred, mask & (D.pos == p)).get("rank_corr")
    rc = ws = 0
    sk = mask & np.isin(D.pos, ("RB", "WR", "TE")) & ~np.isnan(pred)
    for s in np.unique(D.season[sk]):
        for w in np.unique(D.week[sk & (D.season == s)]):
            k = sk & (D.season == s) & (D.week == w)
            r = C.spearman(pred[k], D.actual[k])
            if r is not None:
                rc += r * k.sum(); ws += int(k.sum())
    out["FLEX"] = round(rc / ws, 4) if ws else None
    return out


MEDIAN_POS = ("QB", "RB", "WR", "TE")   # where the median offsets passed protocol.adopt (section "median")


def final(D, roll, choice, reg) -> dict:
    global MEDIAN_ALL
    MEDIAN_ALL = False
    raw = walk_all(D, roll, choice, reg)
    MEDIAN_ALL = True
    med = walk_all(D, roll, choice, reg)
    MEDIAN_ALL = False
    champ0 = champion(D, raw, choice)
    stage1 = champ0.copy()
    old = C.QB_BACKUP_HOOK
    C.QB_BACKUP_HOOK = False        # the backup hook stays on the own designs only (it loses on "all")
    try:
        cal = C.walk_seasons(D, lambda s: {"cal": calibrated_fn(choice, roll.get(s, {}))}, SEASONS)["cal"]
    finally:
        C.QB_BACKUP_HOOK = old
    for p in MEDIAN_POS:
        k = D.pos == p
        stage1[k] = cal[k]
    chal = {p: (med if p in MEDIAN_POS else raw) for p in POSITIONS}
    s2 = soft(D, raw, choice, reg, champ=stage1, chal_preds=chal, singles=False)
    stage2 = s2.pop("_pred")
    soft_pos = [p for p in POSITIONS if s2["positions"][p]["joint"]["adopt"]]
    stage2b = stage1.copy()
    for p in soft_pos:
        k = D.pos == p
        stage2b[k] = stage2[k]
    tr, models = trees(D, raw, choice, champ=stage2b, groups=("skill", "QB"), verbose=False)
    stage3 = tr.pop("_pred")
    mask = D.graded & ~np.isnan(champ0) & np.isin(D.season, TARGETS)
    steps = {"0 champion (live)": champ0, "1 + median offsets (QB/RB/WR/TE)": stage1,
             f"2 + soft challenger blend ({'/'.join(soft_pos) or 'none'})": stage2b,
             "3 + LAD boosted residual trees (RB/WR/TE/QB)": stage3}
    out = {"soft_positions": soft_pos, "steps": {}, "soft_joint": {p: s2["positions"][p]["joint"] for p in POSITIONS}}
    prev = None
    for name, pr in steps.items():
        e = {"vs_champion": {}, "vs_previous": {}, "vs_sleeper": {}, "rank": rank_metrics(D, pr, mask), "bias": {},
             "mae": {}}
        for p in POSITIONS + ("ALL",):
            m = mask & ((D.pos == p) if p != "ALL" else True)
            e["vs_champion"][p] = verdict(D, champ0, pr, m)
            if prev is not None:
                e["vs_previous"][p] = verdict(D, prev, pr, m)
            e["vs_sleeper"][p] = sleeper_line(D, pr, raw, m)
            mm = m & ~np.isnan(pr)
            e["bias"][p] = round(float((D.actual[mm] - pr[mm]).mean()), 3)
            e["mae"][p] = round(float(np.abs(D.actual[mm] - pr[mm]).mean()), 4)
        out["steps"][name] = e
        log(f"{name}: vs champion {pct_row(e['vs_champion']['ALL'])}")
        if prev is not None:
            for p in POSITIONS + ("ALL",):
                log(f"   vs previous {p}: {pct_row(e['vs_previous'][p])}")
        log(f"   vs Sleeper (benchmark): {e['vs_sleeper']['ALL']['pct']} | bias {e['bias']} | rank {e['rank']}")
        prev = pr
    # The trees of the latest fit (2026, last graded week), stdlib-evaluable (online.eval_trees)
    out["tree_models"] = models
    return out


# ---------------------------------------------------------------------------
def save(section: str, data) -> None:
    out = json.loads(OUT.read_text()) if OUT.exists() else {}
    out[section] = data
    OUT.write_text(json.dumps(out, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))


def _jsonable(o):
    if isinstance(o, dict):
        return {(str(k) if not isinstance(k, str) else k): _jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(v) for v in o]
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    return o


def online_section() -> dict:
    """The weekly loop's settings (online.settings): per position the soft-weight setting chosen
    for 2026 on 2021-2025 (median-calibrated baseline), and the positions where the soft blend
    passed protocol.adopt ("enabled"; empty = alpha shown, never applied)."""
    arch = json.loads(OUT.read_text()) if OUT.exists() else {}
    sec = arch.get("soft_median") or arch.get("soft") or {}
    out = {"basis": "soft_median" if "soft_median" in arch else "soft", "settings": {}, "enabled": []}
    for p, pr in (sec.get("positions") or {}).items():
        g = (pr.get("joint", {}).get("chosen") or {}).get(str(P.CURRENT))
        if g:
            out["settings"][p] = {"n0": g[0], "rho": g[1], "carry": bool(g[2])}
        if pr.get("joint", {}).get("adopt"):
            out["enabled"].append(p)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["walk", "soft", "split", "trees", "median", "final", "all"])
    ap.add_argument("--median", action="store_true", help="champion and challengers all median-calibrated")
    a = ap.parse_args()
    global MEDIAN_ALL
    MEDIAN_ALL = a.median
    sfx = "_median" if a.median else ""
    D, roll, choice, reg = setup()
    preds = walk_all(D, roll, choice, reg)
    if a.cmd in ("soft", "all"):
        r = soft(D, preds, choice, reg)
        r.pop("_pred", None)
        save("soft" + sfx, _jsonable(r))
    if a.cmd in ("split", "all"):
        save("split" + sfx, _jsonable(split(D, preds, roll, choice)))
    if a.cmd in ("median", "all"):
        save("median", _jsonable(median(D, preds, roll, choice)[0]))
    if a.cmd in ("trees", "all"):
        res, _ = trees(D, preds, choice)
        res.pop("_pred", None)
        save("trees" + sfx, _jsonable(res))
    if a.cmd in ("final", "all"):
        r = final(D, roll, choice, reg)
        models = r.pop("tree_models")
        save("final", _jsonable(r))
        (ROOT / "reports" / "architecture_trees.json").write_text(json.dumps(_jsonable(models)))
    if a.cmd in ("soft", "final", "all"):
        save("online", online_section())


if __name__ == "__main__":
    main()
