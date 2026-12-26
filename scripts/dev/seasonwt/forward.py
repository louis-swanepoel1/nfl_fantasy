"""Question 1 of the season-weighting research: how much should older seasons count in the adoption
score? Forward validity on the recorded tests (idea `season_weight_adoption`, primary
`decay_captured_gain`, registered in reports/registry/season_weighting.jsonl BEFORE this was written).

    python3 scripts/dev/seasonwt/forward.py            # reports/season_weighting_q1.json, tables on stdout
    python3 scripts/dev/seasonwt/forward.py --record   # also append each variant's result to the registry

Offline; numpy; fits nothing; reads saved reports/*.json only (the pool through
scripts/research_small_wins.harvest, as scripts/dev/seasonrule/replay.py does) plus one `git show` of the
one-season-blocks inventory. Research only: protocol.py and every switch stay as they are.

Event = (change, target season S), S = 2023..2026. The seen seasons are 2021..S-1, age = (S-1) - season,
w(age) = d^age. Only the pooled score is weighted; the two-thirds season count and the z < -2 block stay
unweighted (replay.new_ok). Objective = idea-weighted mean over ALL events of 1[adopted] * g_S, as a
difference from d = 1.0 (equal weights, the control, exactly 0). Gains are % of the position's MAE; the
pool holds no pick-right on close pairs.

Choices the registration left open, fixed here before any score was read:
  ties       the objective is a step function of d (it moves only when an adoption set changes), so
             several d tie; the pick is the middle of the tied values (never "the one nearest today's").
  extension  an edge (1.3) that wins or ties is extended by 0.1 until the score falls, capped at 3.0.
  plateau    grid = every 0.05 step in the evaluated range; "within 1 SE" uses the bootstrap SE of the
             paired difference from the best.
  nested z   the whole pick is redone inside each bootstrap resample (selection noise included); the
             fixed-pick z is reported beside it.
"""
from __future__ import annotations

import contextlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "seasonrule"))
import protocol as P  # noqa: E402
import research_small_wins as R  # noqa: E402
import replay as RP  # noqa: E402

OUT = ROOT / "reports" / "season_weighting_q1.json"
REG = ROOT / "reports" / "registry" / "season_weighting.jsonl"
IDEA, PRIMARY = "season_weight_adoption", "decay_captured_gain"
SEED, NBOOT = 20261225, 2000
KS = (2, 3, 4, 5)                               # seasons seen; target = R.YEARS[k]
TARGETS = [R.YEARS[k] for k in KS]
STEP, DMAX = 0.05, 3.0
FINE = np.round(np.arange(0, DMAX + 1e-9, STEP), 2)            # d = 0.00 .. 3.00
COARSE = [int(round(x / STEP)) for x in np.round(np.arange(0, 1.3001, 0.1), 1)]   # the registered grid
EQ = int(round(1.0 / STEP))
POL = int(round(P.POLICY_DECAY / STEP))
SKILL = ("RB", "WR", "TE")
r4 = lambda x: None if x is None or (isinstance(x, float) and not np.isfinite(x)) else round(float(x), 5)


# ------------------------------------------------------------------------------- pool and weights
class Pool:
    def __init__(self):
        self.pool = R.harvest()
        self.G = np.array([p["g"] for p in self.pool], float)
        self.SE = np.array([p["se"] for p in self.pool], float)
        fams = sorted({p["fam2"] for p in self.pool})
        ix = {f: i for i, f in enumerate(fams)}
        self.fam = np.array([ix[p["fam2"]] for p in self.pool])
        self.F = len(fams)
        self.pos = np.array([p["pos"] for p in self.pool])
        self.ids = [p["id"] for p in self.pool]
        size = np.bincount(self.fam, minlength=self.F)
        self.M = np.zeros((self.F, len(self.pool)))             # idea mean: each idea counts once
        self.M[self.fam, np.arange(len(self.pool))] = 1.0 / size[self.fam]
        self.fam_pos = np.array([self.pos[np.where(self.fam == i)[0][0]] for i in range(self.F)])
        with np.errstate(divide="ignore", invalid="ignore"):
            self.Z = np.where(self.SE > 0, self.G / self.SE, np.where(self.G < 0, -99.0, 0.0))
        self.OK, self.BLK = {}, {}
        for k in KS:                                            # unweighted, as replay.new_ok
            z = self.Z[:, :k]
            self.BLK[k] = ~(z < P.SEASON_BLOCK_Z).any(1)
            self.OK[k] = ((z >= -P.TIE_SE).sum(1) >= P.seasons_needed(k)) & self.BLK[k]

    def pooled(self, k, w):
        w = np.asarray(w, float)
        gain = self.G[:, :k] @ w / w.sum()
        se = np.sqrt((self.SE[:, :k] ** 2) @ (w ** 2)) / w.sum()
        return gain, se, np.where(se > 0, gain / np.where(se > 0, se, 1), 0.0)


def weights(shape, k):
    age = (k - 1) - np.arange(k)
    kind = shape[0]
    if kind == "geo":
        return np.power(float(shape[1]), age)                  # 0^0 = 1: d = 0 is the latest seen season only
    if kind == "last":
        return (age < shape[1]).astype(float)
    if kind == "linear":
        return (k - age) / k
    if kind == "since":
        return (np.array(R.YEARS[:k]) >= shape[1]).astype(float)
    raise ValueError(shape)


BARS = {"small": lambda gain, z, ok, blk: (z > 2) & ok,
        "2se": lambda gain, z, ok, blk: (z > 2) & (gain >= 0.5) & ok,
        "sound": lambda gain, z, ok, blk: (z >= -1) & blk}


def adopted(D, bar, shape, k):
    w = weights(shape, k)
    if w.sum() <= 0:
        return np.zeros(len(D.pool), bool), np.zeros(len(D.pool)), np.zeros(len(D.pool))
    gain, se, z = D.pooled(k, w)
    return BARS[bar](gain, z, D.OK[k], D.BLK[k]), gain, z


def cube(D, bar, shapes):
    """C[s, idea, target] = the idea's mean of 1[adopted] * g_S."""
    C = np.zeros((len(shapes), D.F, len(KS)))
    for si, sh in enumerate(shapes):
        for ti, k in enumerate(KS):
            a, _, _ = adopted(D, bar, sh, k)
            C[si, :, ti] = D.M @ (a * D.G[:, k])
    return C


def boot_counts(F, n=NBOOT, seed=SEED):
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, F, (n, F))
    cnt = np.zeros((n, F))
    for b in range(n):
        cnt[b] = np.bincount(idx[b], minlength=F)
    return cnt


# --------------------------------------------------------------------------------- the three readings
def pick(s):
    """The registered search on one score curve over FINE: coarse grid, extend a winning edge, refine at
    0.05, middle of the ties. Returns (index, lo index, hi index of the tied best, last index evaluated)."""
    tol = 1e-12
    idx = list(COARSE)
    best = max(s[i] for i in idx)
    j = idx[-1]
    while s[idx[-1]] >= best - tol and j + 2 < len(s):          # the edge wins or ties: extend until it falls
        j += 2
        idx.append(j)
        best = max(best, s[j])
    top = [i for i in idx if s[i] >= best - tol]
    cand = sorted({i + o for i in top for o in (-1, 0, 1) if 0 <= i + o < len(s)})
    best = max(s[i] for i in cand)
    top = [i for i in cand if s[i] >= best - tol]
    return top[(len(top) - 1) // 2], top[0], top[-1], idx[-1]


def derive(C, cnt, sign=1.0):
    """Three readings for one cube C[fine d, idea, target] (score to maximise is sign * mean)."""
    C = sign * C
    F, T = C.shape[1], C.shape[2]
    tot = C.sum(2)                                              # [d, idea]
    s = tot.mean(1) / T
    opt, lo, hi, last = pick(s - s[EQ])
    sb = (cnt @ tot.T) / (cnt.sum(1, keepdims=True) * T)        # [boot, d]
    sb = sb - sb[:, [EQ]]
    picks = np.array([pick(row)[0] for row in sb])
    dpk = FINE[picks]
    # plateau: every 0.05 step in the evaluated range within 1 SE (paired, from the best)
    rng_ix = np.arange(0, last + 1)
    dsd = (sb[:, [opt]] - sb[:, rng_ix]).std(0)
    gap = (s[opt] - s[rng_ix])
    plat = rng_ix[gap <= dsd + 1e-12]
    # nested walk-forward: the d for target t is picked on the targets before it
    nd, nb = [EQ], np.zeros((len(cnt), T))
    cum = np.cumsum(C, axis=2)
    for t in range(1, T + 1):
        st = cum[:, :, t - 1].mean(1)
        nd.append(pick(st - st[EQ])[0])
    per_fixed = [float((C[nd[t], :, t] - C[EQ, :, t]).mean()) for t in range(T)]
    fixed_b = np.stack([(cnt @ (C[nd[t], :, t] - C[EQ, :, t])) / cnt.sum(1) for t in range(T)], 1)
    for t in range(1, T):
        cb = cnt @ cum[:, :, t - 1].T                           # [boot, d]
        cb = cb - cb[:, [EQ]]
        pk = np.array([pick(row)[0] for row in cb])
        diff = C[:, :, t] - C[EQ, :, t]                         # [d, idea]
        nb[:, t] = np.einsum("bf,bf->b", cnt, diff[pk]) / cnt.sum(1)
    est = float(np.mean(per_fixed[1:]))
    sd_re, sd_fx = float(nb[:, 1:].mean(1).std()), float(fixed_b[:, 1:].mean(1).std())
    zz = lambda e, sd: None if sd <= 0 else r4(e / sd)
    def ci(q):
        return [r4(np.quantile(dpk, q / 2, method="lower")), r4(np.quantile(dpk, 1 - q / 2, method="higher"))]   # on the grid, outward
    c90, c95 = ci(0.10), ci(0.05)
    inside = lambda v, c: bool(c[0] - 1e-9 <= v <= c[1] + 1e-9)
    return {
        "pooled_opt": r4(FINE[opt]), "tied_best": [r4(FINE[lo]), r4(FINE[hi])], "evaluated_to": r4(FINE[last]),
        "score_at_opt": r4(s[opt] - s[EQ]), "score_se_at_opt": r4(sb[:, opt].std()),
        "score_z_at_opt": zz(s[opt] - s[EQ], sb[:, opt].std()),
        "score_at_070": r4(s[POL] - s[EQ]), "score_se_at_070": r4(sb[:, POL].std()),
        "ci90": c90, "ci95": c95, "boot_d_median": r4(np.median(dpk)), "boot_d_sd": r4(dpk.std()),
        "boot_share_below_1": r4((dpk < 1 - 1e-9).mean()), "boot_share_at_1": r4((np.abs(dpk - 1) < 1e-9).mean()),
        "boot_share_above_1": r4((dpk > 1 + 1e-9).mean()),
        "plateau": r4(np.median(FINE[plat])), "plateau_range": [r4(FINE[plat].min()), r4(FINE[plat].max())],
        "plateau_n": int(len(plat)),
        "equal_inside": {"ci90": inside(1.0, c90), "ci95": inside(1.0, c95), "plateau": bool(EQ in plat)},
        "policy_070_inside": {"ci90": inside(0.7, c90), "ci95": inside(0.7, c95), "plateau": bool(POL in plat)},
        "nested": {"d_by_target": {str(y): r4(FINE[nd[t]]) for t, y in enumerate(TARGETS)},
                   "d_for_2026": r4(FINE[nd[3]]), "d_for_2027": r4(FINE[nd[4]]),
                   "gain_vs_equal_2024_26": r4(est), "se_repick": r4(sd_re), "z_repick": zz(est, sd_re),
                   "se_fixed": r4(sd_fx), "z_fixed": zz(est, sd_fx),
                   "by_target": {str(y): {"d": r4(FINE[nd[t]]), "gain_vs_equal": r4(per_fixed[t]),
                                          "z_fixed": zz(per_fixed[t], fixed_b[:, t].std()),
                                          "z_repick": zz(per_fixed[t], nb[:, t].std()) if t else None}
                                 for t, y in enumerate(TARGETS)}},
        "_picks": dpk, "_curve": s - s[EQ], "_curve_se": sb.std(0),
    }


def proposal(dv):
    n = dv["nested"]
    z = n["z_repick"]
    worse = [y for y, d in n["by_target"].items() if d["z_fixed"] is not None and d["z_fixed"] < -2]
    if z is None:
        text = "not separable from equal on this pool (the nested pick is equal weights itself: difference exactly 0)"
        prop = False
    elif z >= 2 and not worse:
        text, prop = f"PROPOSE d = {n['d_for_2027']} (nested beats equal, z {z})", True
    elif z >= 2:
        text, prop = f"not proposed: nested z {z} but target season(s) {worse} clearly worse", False
    elif z >= -1:
        text, prop = f"not separable from equal on this pool (nested z {z}; 95% interval for d {dv['ci95']})", False
    else:
        text, prop = f"the nested pick is worse than equal on this pool (z {z}); nothing proposed", False
    return {"propose": prop, "text": text, "nested_z": z, "clearly_worse_targets": worse}


def clean(d):
    return {k: v for k, v in d.items() if not k.startswith("_")}


def grid_table(D, bar, dv):
    rows = []
    last = int(round(dv["evaluated_to"] / STEP))
    show = sorted(set(COARSE) | set(range(COARSE[-1], last + 1, 2)) | {i for i in range(max(0, int(round(dv["pooled_opt"] / STEP)) - 2), int(round(dv["pooled_opt"] / STEP)) + 3)})
    for i in show:
        d = float(FINE[i])
        n = ideas = worse = 0
        meas, nxt, by = [], [], {}
        fams = set()
        for k in KS:
            a, gain, _ = adopted(D, bar, ("geo", d), k)
            g = D.G[a, k]
            n += int(a.sum())
            fams |= set(D.fam[a].tolist())
            meas += gain[a].tolist()
            nxt += g.tolist()
            worse += int((D.Z[a, k] < P.SEASON_BLOCK_Z).sum())
            by[str(R.YEARS[k])] = {"n": int(a.sum()), "next": r4(g.mean()) if a.any() else None}
        rows.append({"d": r4(d), "adoptions": n, "ideas": len(fams), "measured": r4(np.mean(meas)) if meas else None,
                     "next": r4(np.mean(nxt)) if nxt else None, "share_pos": r4(np.mean(np.array(nxt) > 0)) if nxt else None,
                     "next_clearly_worse": worse, "captured_vs_equal": r4(dv["_curve"][i]),
                     "captured_se": r4(dv["_curve_se"][i]), "by_target": by})
    return rows


def one_shape(D, bar, shape, cnt, base=("geo", 1.0)):
    C = cube(D, bar, [shape, base])
    diff = C[0] - C[1]                                          # [idea, target]
    est = float(diff.mean())
    sb = (cnt @ diff.sum(1)) / (cnt.sum(1) * diff.shape[1])
    n = sum(int(adopted(D, bar, shape, k)[0].sum()) for k in KS)
    nxt = np.concatenate([D.G[adopted(D, bar, shape, k)[0], k] for k in KS])
    return {"adoptions": n, "next": r4(nxt.mean()) if len(nxt) else None, "captured_vs_equal": r4(est), "se": r4(sb.std()),
            "z": None if sb.std() <= 0 else r4(est / sb.std()),
            "by_target": {str(y): r4(diff[:, t].mean()) for t, y in enumerate(TARGETS)}}


# ------------------------------------------------------------------------------------ diagnostics
def spearman(a, b):
    if len(a) < 3:
        return np.nan
    ra, rb = np.argsort(np.argsort(a)).astype(float), np.argsort(np.argsort(b)).astype(float)
    ra -= ra.mean(); rb -= rb.mean()
    den = np.sqrt((ra ** 2).sum() * (rb ** 2).sum())
    return float((ra * rb).sum() / den) if den > 0 else np.nan


def rank_corr(D, nboot=300):
    ds = [float(FINE[i]) for i in COARSE] + [1.5, 2.0]
    members = [np.where(D.fam == f)[0] for f in range(D.F)]
    rng = np.random.default_rng(SEED)

    def stat(rows, strong):
        out = []
        for d in ds:
            tot = wsum = 0.0
            for k in KS:
                _, _, z = D.pooled(k, weights(("geo", d), k))
                for pos in R.POS:
                    m = rows[D.pos[rows] == pos]
                    if strong:
                        m = m[np.abs(z[m]) >= 1]
                    if len(m) < 8:
                        continue
                    c = spearman(z[m] + 1e-9 * np.arange(len(m)), D.Z[m, k])
                    if np.isfinite(c):
                        w = len(set(D.fam[m].tolist()))
                        tot += w * c; wsum += w
            out.append(tot / wsum if wsum else np.nan)
        return np.array(out)

    allrows = np.arange(len(D.pool))
    res = {}
    for name, strong in (("all", False), ("abs_z_ge_1", True)):
        base = stat(allrows, strong)
        bs = np.array([stat(np.concatenate([members[f] for f in rng.integers(0, D.F, D.F)]), strong) for _ in range(nboot)])
        best = np.array(ds)[np.nanargmax(bs, 1)]
        eq = ds.index(1.0)
        res[name] = {"by_d": {str(d): {"rho": r4(v), "se": r4(s), "vs_equal": r4(v - base[eq]), "vs_equal_se": r4(sd)}
                              for d, v, s, sd in zip(ds, base, np.nanstd(bs, 0), np.nanstd(bs - bs[:, [eq]], 0))},
                     "best_d": r4(ds[int(np.nanargmax(base))]),
                     "best_d_ci90": [r4(np.quantile(best, .05)), r4(np.quantile(best, .95))],
                     "best_d_ci95": [r4(np.quantile(best, .025)), r4(np.quantile(best, .975))], "boot": nboot}
    return res


def sign_agree(D):
    w = D.M.sum(0) / D.F                                        # event weight: each idea once per target
    out = {}
    for i in COARSE + [30, 40]:
        d = float(FINE[i])
        acc = {c: [0.0, 0.0, 0] for c in ("all", "abs_z_ge_1", "abs_z_ge_2")}
        for k in KS:
            gain, _, z = D.pooled(k, weights(("geo", d), k))
            same = np.sign(gain) == np.sign(D.G[:, k])
            for c, m in (("all", np.ones(len(z), bool)), ("abs_z_ge_1", np.abs(z) >= 1), ("abs_z_ge_2", np.abs(z) >= 2)):
                acc[c][0] += float((w * same * m).sum()); acc[c][1] += float((w * m).sum()); acc[c][2] += int(m.sum())
        out[str(r4(d))] = {c: {"share": r4(a / b) if b else None, "events": n} for c, (a, b, n) in acc.items()}
    return out


def pred_error(D, cnt, cap=None):
    res = {}
    for name, mask in (("all", np.ones(len(D.pool), bool)),
                       ("real_abs_z6_ge_2", np.abs(np.array([R.pooled(p["g"], p["se"], 6)[2] for p in D.pool])) >= 2)):
        fams = np.unique(D.fam[mask])
        M = D.M[fams][:, mask]
        M = M / M.sum(1, keepdims=True)
        C = np.zeros((len(FINE), len(fams), len(KS)))
        for i, d in enumerate(FINE):
            for ti, k in enumerate(KS):
                gain, _, _ = D.pooled(k, weights(("geo", float(d)), k))
                term = (D.G[:, k] - gain) ** 2 / np.maximum(D.SE[:, k], R.SE_FLOOR) ** 2
                C[i, :, ti] = M @ ((term if cap is None else np.minimum(term, cap))[mask])   # SE floor: a
                # change that moved almost no rows in season S has an SE near 0 and would be the whole sum
        dv = derive(C, cnt[:, fams], sign=-1.0)
        s = C.mean((1, 2))
        res[name] = {"ideas": int(len(fams)), "changes": int(mask.sum()), "best_d": dv["pooled_opt"], "ci90": dv["ci90"], "ci95": dv["ci95"],
                     "plateau": dv["plateau"], "plateau_range": dv["plateau_range"], "nested_d_for_2027": dv["nested"]["d_for_2027"],
                     "nested_z_vs_equal": dv["nested"]["z_repick"], "equal_inside": dv["equal_inside"],
                     "policy_070_inside": dv["policy_070_inside"],
                     "error_by_d": {str(r4(FINE[i])): r4(s[i]) for i in sorted(set(COARSE + [30, 40, 60]))},
                     "vs_equal_at_best": dv["score_at_opt"], "vs_equal_se_at_best": dv["score_se_at_opt"],
                     "vs_equal_z_at_best": dv["score_z_at_opt"], "at_070_vs_equal": dv["score_at_070"], "at_070_se": dv["score_se_at_070"],
                     "tied_best": dv["tied_best"], "boot_share_below_1": dv["boot_share_below_1"], "cap": cap}
    return res


def by_position(D, C, cnt, pooled_picks, pooled_opt):
    out = {}
    cells = [(p, D.fam_pos == p) for p in R.POS] + [("skill RB/WR/TE", np.isin(D.fam_pos, SKILL)), ("rest QB/K/DEF", ~np.isin(D.fam_pos, SKILL))]
    for name, m in cells:
        n = int(m.sum())
        dv = derive(C[:, m, :], cnt[:, m])
        dd = dv["_picks"] - pooled_picks
        se = float(dd.std())
        diff = dv["pooled_opt"] - pooled_opt
        flat = bool(dv["tied_best"][0] <= 0.0 and dv["tied_best"][1] >= dv["evaluated_to"])     # no d changes what is adopted
        open_top = bool(not flat and dv["tied_best"][1] >= DMAX)                                # the best never falls up to the cap
        own = bool(n >= 30 and se > 0 and abs(diff) > 2 * se and not flat)
        out[name] = {"ideas": n, "changes": int(np.isin(D.fam, np.where(m)[0]).sum()), "thin": n < 30, "flat": flat, "open_ended_above": open_top,
                     "d_opt": None if flat else dv["pooled_opt"], "tied_best": dv["tied_best"], "ci90": dv["ci90"], "ci95": dv["ci95"], "plateau": dv["plateau"],
                     "nested_d_for_2027": dv["nested"]["d_for_2027"], "nested_z": dv["nested"]["z_repick"],
                     "captured_vs_equal_at_opt": dv["score_at_opt"], "se": dv["score_se_at_opt"],
                     "diff_from_pooled_d": r4(diff), "se_of_diff": r4(se), "keeps_own_d": own,
                     "reads": ("flat: no weight changes what is adopted; " if flat else "") + "borrows the pooled value (thin: under 30 ideas)" if n < 30 else
                              ("its own d" if own else "the pooled value (not 2 SE apart)")}
    return out


def registry_pool():
    """Registry primaries with per-season numbers, from the saved harvest (reports/season_rule_rescore.json,
    built by rescore.collect/rows_from over every ref). Counted; scored only if there are enough."""
    rows = json.loads((ROOT / "reports" / "season_rule_rescore.json").read_text())["rows"]
    have, seen = [], set()
    for e in rows:
        ss = (e.get("numbers") or {}).get("seasons")
        if not ss or not e.get("primary"):
            continue
        ok = {int(s): d for s, d in ss.items() if d.get("z") is not None and d.get("gain") is not None}
        key = (e["idea"], tuple(sorted((s, round(d["z"], 2)) for s, d in ok.items())))
        if len(ok) >= 3 and key not in seen:
            seen.add(key)
            have.append({"idea": e["idea"], "variant": e["variant"], "cell": e["cell"], "seasons": sorted(ok), "file": e["file"]})
    with_any = sum(1 for e in rows if (e.get("numbers") or {}).get("seasons"))
    ideas = sorted({h["idea"] for h in have})
    six = [h for h in have if len(h["seasons"]) == 6]
    return {"not_scored": f"too few rows: {len(rows)} registry rows on every ref, {with_any} kept per-season numbers, "
                          f"{len(have)} distinct primaries with 3+ seasons ({len(six)} with all six) from {len(ideas)} ideas; "
                          "gains are in mixed units (points, Brier, % of MAE), so they cannot be pooled with the 873; "
                          "a bootstrap over this few ideas has no power. The same rows are re-scored one by one in recorded_verdict_flips.",
            "registry_rows": len(rows), "rows_with_seasons": with_any, "primaries_3plus_seasons": len(have), "six_seasons": len(six),
            "ideas": ideas, "rows": have, "source": "reports/season_rule_rescore.json (70 files, every ref; the saved harvest)"}


def breaks(D, cnt, base_cube):
    Zi = D.M @ D.Z                                              # idea-mean z per season: each idea once
    rng = np.random.default_rng(SEED)
    kr = np.array([bool(__import__("re").search(r"kick|return|\bkr\b|\bpr\b|_ret", i, __import__("re").I)) for i in D.ids])
    groups = {"all": np.ones(D.F, bool), **{p: D.fam_pos == p for p in R.POS}, "skill RB/WR/TE": np.isin(D.fam_pos, SKILL),
              "K+DEF (2024 kickoff rule)": np.isin(D.fam_pos, ("K", "DEF"))}
    krf = np.unique(D.fam[kr])
    gk = np.zeros(D.F, bool); gk[krf] = True
    groups["named kick/return inputs"] = gk

    def stats(Zm):
        if len(Zm) < 5:
            return None
        C = np.corrcoef(Zm.T)
        pr = lambda A, B: float(np.mean([C[a, b] for a in A for b in B if a != b])) if (len(A) and len(B)) else np.nan
        wi = lambda A: float(np.mean([C[a, b] for a in A for b in A if a < b])) if len(A) > 1 else np.nan
        out = {}
        for nm, cut in (("2022/23 (clock)", 2), ("2023/24 (kickoff)", 3)):
            L, Rr = list(range(cut)), list(range(cut, 6))
            out[nm] = (pr(L, Rr), wi(L), wi(Rr))
        lag = [float(np.mean([C[a, a + l] for a in range(6 - l)])) for l in range(1, 6)]
        return C, out, lag

    res = {}
    for name, m in groups.items():
        Zm = Zi[m]
        st = stats(Zm)
        if st is None:
            res[name] = {"ideas": int(m.sum()), "not_scored": "under 5 ideas"}
            continue
        C, out, lag = st
        bs = {nm: [] for nm in out}
        lb = []
        for _ in range(500):
            s2 = stats(Zm[rng.integers(0, len(Zm), len(Zm))])
            for nm in out:
                bs[nm].append(s2[1][nm])
            lb.append(s2[2])
        cell = {"ideas": int(m.sum()), "thin": bool(m.sum() < 30), "corr": [[r4(x) for x in row] for row in C],
                "corr_by_lag": {str(l + 1): {"r": r4(lag[l]), "se": r4(np.nanstd(np.array(lb)[:, l]))} for l in range(5)}, "boundaries": {}}
        for nm, (ac, wl, wr) in out.items():
            b = np.array(bs[nm])
            sl, sr = float(np.nanstd(b[:, 1] - b[:, 0])), float(np.nanstd(b[:, 2] - b[:, 0]))
            brk = bool(wl - ac > 2 * sl and wr - ac > 2 * sr)
            cell["boundaries"][nm] = {"across": r4(ac), "within_before": r4(wl), "within_after": r4(wr),
                                      "before_minus_across": r4(wl - ac), "se_before": r4(sl),
                                      "after_minus_across": r4(wr - ac), "se_after": r4(sr), "break": brk}
        res[name] = cell
    # the primary with the seen seasons limited (equal weights inside the window), against all seen seasons equal
    lim = {}
    for y0 in (2023, 2024):
        ts = [t for t, k in enumerate(KS) if sum(1 for y in R.YEARS[:k] if y >= y0) >= 2]
        if not ts:
            lim[f"since_{y0}"] = {"not_scored": "no target season sees two seasons in the window"}
            continue
        C = cube(D, "small", [("since", y0)])[0]
        diff = (C - base_cube)[:, ts]
        sb = (cnt @ diff.sum(1)) / (cnt.sum(1) * len(ts))
        n = sum(int(adopted(D, "small", ("since", y0), KS[t])[0].sum()) for t in ts)
        n0 = sum(int(adopted(D, "small", ("geo", 1.0), KS[t])[0].sum()) for t in ts)
        lim[f"since_{y0}"] = {"targets": [TARGETS[t] for t in ts], "adoptions": n, "adoptions_all_seen_equal": n0,
                              "captured_vs_equal": r4(diff.mean()), "se": r4(sb.std()),
                              "z": None if sb.std() <= 0 else r4(diff.mean() / sb.std()),
                              "by_target": {str(TARGETS[t]): r4(diff[:, i].mean()) for i, t in enumerate(ts)}}
    return {"groups": res, "limited_windows": lim, "named_kick_return_changes": int(kr.sum()),
            "note": "seasons further apart also correlate less for ordinary reasons (see corr_by_lag), so a lower across-boundary "
                    "figure alone is not a break; the test asks for more than 2 SE below BOTH sides"}


@contextlib.contextmanager
def decay(d):
    """protocol.verdict(pooling='policy') pools with POLICY_DECAY^(2026 - season). Setting the module
    attribute in THIS process (protocol.py is not edited) runs the real verdict at any d."""
    old = P.POLICY_DECAY
    P.POLICY_DECAY = float(d)
    try:
        yield
    finally:
        P.POLICY_DECAY = old


def verdict_at(per, d, sound=None, subset=None):
    seasons = tuple(sorted(per))
    if abs(d - 1.0) < 1e-12:
        v = P.verdict(per, subset=subset, sound=sound, seasons=seasons, pooling="equal")
    else:
        with decay(d):
            v = P.verdict(per, subset=subset, sound=sound, seasons=seasons, pooling="policy")
    return {"adopt": bool(v["adopt"]), "path": v["path"], "z": v["pooled"]["z"], "gain": v["pooled"]["gain"], "watch": v["watch"],
            "blocks": [b["season"] for b in v["season_block"]], "count_ok": v["season_count_ok"]}


def per_from(gs, ses, years, mae=100.0):
    per = {}
    for y, g, s in zip(years, gs, ses):
        if g is None or s is None:
            continue
        z = (g / s) if s > 0 else (0.0 if g == 0 else None)
        per[int(y)] = {"gain": float(g), "se": float(s), "z": z, "n": 1, "mae_a": mae, "mae_b": mae - float(g), "pct": float(g) / mae}
    return per


def flips(D, ds):
    saved = json.loads(R.OUT.read_text())
    passing = {p["id"]: p for p in saved["pool_passing_on_six_seasons"]}
    today = {t["id"] for t in saved["today"]}
    out = {"d_values": ds, "pool": [], "registry_rows": [], "inventory": [], "counts": {}}

    def run(name, per, src, sound=None, subset=None, extra=None):
        base = verdict_at(per, 1.0, sound, subset)
        row = {"name": name, "source": src, "seasons": sorted(per), "equal": base, "at": {}, "flips": {}}
        row.update(extra or {})
        for lab, d in ds.items():
            v = verdict_at(per, d, sound, subset)
            row["at"][lab] = v
            if v["adopt"] != base["adopt"]:
                row["flips"][lab] = "in" if v["adopt"] else "out"
            elif v["path"] != base["path"]:
                row["flips"][lab] = f"path {base['path']} -> {v['path']}"
        return row

    # 1. the 873 recorded changes (2-SE and small-win paths; then the mechanical sound bar)
    for p in D.pool:
        per = per_from(p["g"], p["se"], R.YEARS)
        tid = "|".join(p["id"].split("|")[1:])
        tags = [t for t, c in (("six-season pass", p["id"] in passing), ("today list", tid in today)) if c]
        r = run(p["id"], per, "pool", extra={"tags": tags})
        rs = run(p["id"], per, "pool", sound="mechanical sound bar (no judgement replayed)")
        r["sound_equal"] = rs["equal"]["adopt"]
        r["sound_flips"] = {k: v for k, v in rs["flips"].items() if v in ("in", "out")}
        out["pool"].append(r)
    # 2. registry rows with a decision and per-season gain and z (se = gain / z)
    for e in json.loads((ROOT / "reports" / "season_rule_rescore.json").read_text())["rows"]:
        nm = e.get("numbers") or {}
        ss = nm.get("seasons")
        if not ss or e["new"]["status"] == "no_decision":
            continue
        ys, gs, ses, bad = [], [], [], False
        for s, d in sorted(ss.items()):
            g, z = d.get("gain"), d.get("z")
            if g is None or z is None:
                bad = True; break
            if z == 0 or g == 0:
                continue                                        # a season with no rows moved: no evidence, no SE
            ys.append(int(s)); gs.append(float(g)); ses.append(abs(g / z))
        name = f"{e['idea']} / {e['variant']} ({e['cell'] or 'all'})"
        if bad or len(ys) < 2 or 2026 not in ys:
            out["registry_rows"].append({"name": name, "not_scored": "per-season gain or z missing, or no 2026 evidence"})
            continue
        per = per_from(gs, ses, ys, mae=1e9)                    # MAE not saved: the size floor cannot be read, so "small win" at best
        sub = {"z": nm["targeted_z"], "n": 1, "gain": 0.0} if nm.get("targeted_z") is not None else None
        out["registry_rows"].append(run(name, per, e["file"], sound="recorded as a real, measured effect", subset=sub,
                                        extra={"recorded_pass": e.get("old_pass"), "primary": e.get("primary"),
                                               "status_under_rule": e["new"]["status"]}))
    # 3. the one-season-blocks inventory (z by season only: SEs not saved, so every season gets the same SE)
    try:
        inv = json.loads(subprocess.run(["git", "show", "claude/one-season-blocks:reports/one_season_blocks_inventory.json"],
                                        cwd=ROOT, capture_output=True, text=True, check=True).stdout)["items"]
    except Exception as ex:                                     # the branch is not in this clone
        inv, out["inventory_error"] = [], str(ex)
    for it in inv:
        zs = it.get("z_by_season") or {}
        if any(zs.get(str(y)) is None for y in R.YEARS):
            out["inventory"].append({"name": it["id"], "what": it["what"], "not_scored": "per-season z not saved"})
            continue
        per = per_from([zs[str(y)] for y in R.YEARS], [1.0] * 6, R.YEARS, mae=1e9)
        out["inventory"].append(run(it["id"], per, "one_season_blocks_inventory (z only, equal SE assumed)",
                                    sound="inventory item", extra={"what": it["what"], "recorded_pass": it.get("recorded_pass")}))
    for key in ("pool", "registry_rows", "inventory"):
        sc = [r for r in out[key] if "equal" in r]
        out["counts"][key] = {"scored": len(sc), "not_scored": len(out[key]) - len(sc),
                              "adopt_at_equal": sum(r["equal"]["adopt"] for r in sc),
                              **{lab: {"in": sum(r["flips"].get(lab) == "in" for r in sc), "out": sum(r["flips"].get(lab) == "out" for r in sc)} for lab in ds}}
    out["counts"]["pool_sound_bar"] = {lab: {"in": sum(r["sound_flips"].get(lab) == "in" for r in out["pool"]),
                                             "out": sum(r["sound_flips"].get(lab) == "out" for r in out["pool"])} for lab in ds}
    out["pool_flips"] = [{"name": r["name"], "tags": r["tags"], "equal": r["equal"]["path"], "equal_z": r["equal"]["z"],
                          "flips": r["flips"], "z_at": {lab: r["at"][lab]["z"] for lab in ds}} for r in out["pool"] if r["flips"]]
    out["pool"] = len(out["pool"])                              # the full 873 are not saved, only the flips
    return out


def recent_targets(ds):
    """The WR recent-targets input (wr_input_recent_targets / xtgt_l4), by name, whatever it does."""
    readings = {"re-read 24 Dec (z by season from the owner's question; SEs not saved, equal SE assumed)":
                    [0.8, -3.0, -0.5, 0.6, 0.5, -0.7],
                "recorded 16 Dec (one_season_blocks_inventory z_by_season; SEs not saved, equal SE assumed)":
                    [0.1084, -2.433, -0.03, -0.0839, 0.754, 0.0144]}
    out = {"id": "wr_recent_targets_xtgt_l4", "what": "WR input: last-4 target share x the team's expected targets",
           "se_source": "z values only: no per-season SE is saved in any registry file, so each season is given the same SE "
                        "(the saved pooled z, -1.44/-1.30/-1.35 on three seeds, used the real SEs and is lower than the equal-SE figure)",
           "readings": {}}
    pers = {name: per_from(zs, [1.0] * 6, R.YEARS, mae=1e9) for name, zs in readings.items()}
    for e in json.loads((ROOT / "reports" / "season_rule_rescore.json").read_text())["rows"]:
        ss = (e.get("numbers") or {}).get("seasons")
        if e["idea"] == "wr_input_recent_targets" and ss:
            ys = sorted(ss)
            nm = f"recorded 16 Dec, {e['variant']} ({e['file']}): per-season gain and z saved, so the real SEs (gain / z)"
            pers[nm] = per_from([ss[y]["gain"] for y in ys], [abs(ss[y]["gain"] / ss[y]["z"]) for y in ys], [int(y) for y in ys], mae=1e9)
            readings[nm] = [round(ss[y]["z"], 3) for y in ys]
            out["recorded_gain_se"] = {y: {"gain": ss[y]["gain"], "se": abs(ss[y]["gain"] / ss[y]["z"]), "z": ss[y]["z"]} for y in ys}
    for name, zs in readings.items():
        per = pers[name]
        row = {"z_by_season": dict(zip(map(str, R.YEARS), zs)), "equal": verdict_at(per, 1.0, sound="recent targets matter (owner)"), "at": {}}
        for lab, d in ds.items():
            v = verdict_at(per, d, sound="recent targets matter (owner)")
            # the one-season rule the owner adopted on 25 Dec: everything else passes and exactly ONE season is clearly worse
            v["one_bad_season_rule"] = bool(v["z"] is not None and v["z"] >= P.SOUND_Z and len(v["blocks"]) == 1)
            row["at"][lab] = v
        row["equal"]["one_bad_season_rule"] = bool(row["equal"]["z"] >= P.SOUND_Z and len(row["equal"]["blocks"]) == 1)
        w22 = {lab: r4(d ** 4 / sum(d ** a for a in range(6))) if d > 0 else 0.0 for lab, d in ds.items()}
        row["weight_of_2022"] = dict(w22, equal=r4(1 / 6))
        row["z_by_d"] = {str(d): verdict_at(per, d, sound="recent targets matter (owner)")["z"] for d in (0.3, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.05, 1.1)}
        out["readings"][name] = row
    return out


# ------------------------------------------------------------------------------------------ main
def control(D):
    saved = json.loads(RP.OUT.read_text())["summary"]
    ev = RP.events(D.pool)
    res = {}
    for bar, tag, name in (("2se", "2se_new", "2-SE (z>2, >=0.5%)"), ("small", "small_new", "small win (z>2)")):
        hit = [e for e in ev if RP.BARS[name](e["gg"], e["z"]) and e["new"]]
        mine_n = sum(int(adopted(D, bar, ("geo", 1.0), k)[0].sum()) for k in KS)
        mine_next = float(np.concatenate([D.G[adopted(D, bar, ("geo", 1.0), k)[0], k] for k in KS]).mean())
        same = all(set(np.where(adopted(D, bar, ("geo", 1.0), k)[0])[0].tolist()) == {e["i"] for e in hit if e["k"] == k} for k in KS)
        res[bar] = {"adoptions": mine_n, "next": r4(mine_next), "saved_adoptions": saved[tag]["n"], "saved_next": saved[tag]["next"],
                    "same_events_as_replay": bool(same),
                    "ok": bool(same and mine_n == saved[tag]["n"] and abs(mine_next - saved[tag]["next"]) < 6e-5)}
    return res


def main(argv):
    D = Pool()
    cnt = boot_counts(D.F)
    ctl = control(D)
    fine_shapes = [("geo", float(d)) for d in FINE]
    C = cube(D, "small", fine_shapes)
    zero = float((C[EQ] - C[EQ]).mean())
    ctl.update({"score_d_1_vs_itself": zero, "pool": len(D.pool), "ideas": D.F,
                "reproduces_season_rule_replay": bool(ctl["2se"]["ok"] and ctl["small"]["ok"] and zero == 0.0)})
    print("control", json.dumps(ctl))
    if not ctl["reproduces_season_rule_replay"]:
        print("CONTROL NOT REPRODUCED: stop")
        sys.exit(1)
    dv = derive(C, cnt)
    prop = proposal(dv)
    grid = grid_table(D, "small", dv)
    pct = lambda d: {str(n): r4(100 * d ** n) for n in (1, 2, 3, 4, 5)}
    derived = {"nested_2026": dv["nested"]["d_for_2026"], "nested_2027": dv["nested"]["d_for_2027"], "pooled_opt": dv["pooled_opt"],
               "ci90": dv["ci90"], "ci95": dv["ci95"], "plateau": dv["plateau"], "equal_inside": dv["equal_inside"],
               "policy_070_inside": dv["policy_070_inside"], "proposal": prop,
               "tied_best": dv["tied_best"], "plateau_range": dv["plateau_range"], "nested": dv["nested"],
               "score_at_opt": dv["score_at_opt"], "score_se_at_opt": dv["score_se_at_opt"], "score_z_at_opt": dv["score_z_at_opt"],
               "score_at_070": dv["score_at_070"], "score_se_at_070": dv["score_se_at_070"],
               "boot": {k: dv[k] for k in ("boot_d_median", "boot_d_sd", "boot_share_below_1", "boot_share_at_1", "boot_share_above_1")},
               "evaluated_to": dv["evaluated_to"],
               "a_season_n_back_counts_pct": {"pooled_opt": pct(dv["pooled_opt"]), "nested_2027": pct(dv["nested"]["d_for_2027"]),
                                              "plateau": pct(dv["plateau"]), "policy_0.7": pct(0.7)},
               "unit": "captured next-season gain, % of MAE per (idea, target season) event, as a difference from equal weights",
               "judged_on": "miss size (MAE) only: the pool holds no pick-right on close pairs"}
    print("derived", json.dumps({k: derived[k] for k in ("nested_2026", "nested_2027", "pooled_opt", "tied_best", "ci90", "ci95", "plateau", "plateau_range",
                                                         "equal_inside", "policy_070_inside", "proposal", "score_at_opt", "score_se_at_opt", "score_at_070", "score_se_at_070", "boot")}))
    print("nested", json.dumps(dv["nested"]))
    for g in grid:
        print(f"  d {g['d']:<5} adopt {g['adoptions']:4d} ideas {g['ideas']:3d} measured {g['measured']} next {g['next']} share+ {g['share_pos']} "
              f"worse {g['next_clearly_worse']} captured vs equal {g['captured_vs_equal']} (se {g['captured_se']}) | " +
              " ".join(f"{y}:{b['n']}/{b['next']}" for y, b in g["by_target"].items()))
    bars = {}
    for bar in ("2se", "sound"):
        Cb = cube(D, bar, fine_shapes)
        db = derive(Cb, cnt)
        bars[bar] = dict(clean(db), proposal=proposal(db), grid=grid_table(D, bar, db))
        print("bar", bar, json.dumps({k: bars[bar][k] for k in ("pooled_opt", "tied_best", "ci90", "ci95", "plateau", "score_at_opt", "score_se_at_opt", "score_at_070", "score_se_at_070")}),
              json.dumps(db["nested"]["d_by_target"]), db["nested"]["d_for_2027"], db["nested"]["z_repick"])
    shapes = {"shape_last3_equal": one_shape(D, "small", ("last", 3), cnt), "shape_last2_equal": one_shape(D, "small", ("last", 2), cnt),
              "shape_linear": one_shape(D, "small", ("linear",), cnt)}
    for lab, d in (("geo_0.7 (policy)", 0.7), (f"geo_{dv['pooled_opt']} (pooled optimum)", dv["pooled_opt"]), ("geo_0.0 (latest season only)", 0.0), ("geo_0.5", 0.5)):
        shapes[lab] = one_shape(D, "small", ("geo", d), cnt)
    for k, v in shapes.items():
        print("shape", k, json.dumps(v))
    pos = by_position(D, C, cnt, dv["_picks"], dv["pooled_opt"])
    for k, v in pos.items():
        print("pos", k, json.dumps(v))
    rc = rank_corr(D)
    print("rank", json.dumps({k: {"best_d": v["best_d"], "ci90": v["best_d_ci90"], "rho": {d: x["rho"] for d, x in v["by_d"].items()}} for k, v in rc.items()}))
    sa = sign_agree(D)
    print("sign", json.dumps({d: {c: x["share"] for c, x in v.items()} for d, v in sa.items()}))
    pe = pred_error(D, cnt)
    pec = pred_error(D, cnt, cap=25.0)
    print("pred", json.dumps(pe))
    print("predcap", json.dumps(pec))
    rp = registry_pool()
    print("registry_pool", rp["not_scored"])
    br = breaks(D, cnt, C[EQ])
    for g, v in br["groups"].items():
        print("break", g, v.get("ideas"), json.dumps(v.get("boundaries")), json.dumps(v.get("corr_by_lag")))
    print("limited", json.dumps(br["limited_windows"]))
    ds = {}
    for lab, d in ((f"pooled optimum {dv['pooled_opt']}", dv["pooled_opt"]), (f"nested for 2027 {dv['nested']['d_for_2027']}", dv["nested"]["d_for_2027"]),
                   (f"plateau centre {dv['plateau']}", dv["plateau"]), ("policy 0.7", 0.7),
                   (f"95% low {dv['ci95'][0]}", dv["ci95"][0]), (f"95% high {dv['ci95'][1]}", dv["ci95"][1]),
                   (f"90% low {dv['ci90'][0]}", dv["ci90"][0]), (f"90% high {dv['ci90'][1]}", dv["ci90"][1])):
        if not any(abs(v - d) < 1e-9 for v in ds.values()) and abs(d - 1.0) > 1e-9:
            ds[lab] = float(d)
    fl = flips(D, ds)
    print("flips", json.dumps(fl["counts"]))
    for r in fl["pool_flips"]:
        print("  pool flip", r["name"], r["tags"], r["equal"], r["equal_z"], json.dumps(r["flips"]))
    for key in ("registry_rows", "inventory"):
        for r in fl[key]:
            if "equal" in r:
                print("  ", key, r["name"], "equal", r["equal"]["adopt"], r["equal"]["path"], r["equal"]["z"], "flips", json.dumps(r["flips"]),
                      {lab: v["z"] for lab, v in r["at"].items()})
    rt = recent_targets(ds)
    for nm, r in rt["readings"].items():
        print("recent targets:", nm, "| equal z", r["equal"]["z"], r["equal"]["adopt"], r["equal"]["blocks"], r["equal"]["one_bad_season_rule"],
              "|", {lab: (v["z"], v["adopt"], v["one_bad_season_rule"]) for lab, v in r["at"].items()}, r["z_by_d"])
    fl["wr_recent_targets"] = rt
    out = {"derived": derived, "grid": grid, "control_equal": ctl, "bar_2se": bars["2se"], "bar_sound": bars["sound"],
           "shapes": shapes, "by_position": pos, "rank_correlation": rc, "sign_agreement": sa, "prediction_error": pe, "prediction_error_capped": pec,
           "registry_pool": rp, "rule_change_breaks": br, "recorded_verdict_flips": fl,
           "meta": {"idea": IDEA, "primary": PRIMARY, "registry": str(REG.relative_to(ROOT)), "seed": SEED, "boot": NBOOT,
                    "targets": TARGETS, "fine_step": STEP, "rule": P.RULE, "pooling_today": P.POOLING, "policy_decay": P.POLICY_DECAY,
                    "pool": "reports/research_small_wins.json through research_small_wins.harvest()"}}
    OUT.write_text(json.dumps(out, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
    print("wrote", OUT)
    if "--record" in argv:
        reg = P.Registry(REG)
        slim = lambda d, keys: {k: d[k] for k in keys if k in d}
        dkeys = ("pooled_opt", "tied_best", "ci90", "ci95", "plateau", "plateau_range", "equal_inside", "policy_070_inside", "score_at_opt", "score_se_at_opt", "score_at_070", "score_se_at_070")
        rec = {
            PRIMARY: dict(slim(derived, ("nested_2026", "nested_2027") + dkeys + ("proposal", "boot", "unit", "judged_on")),
                          nested=dv["nested"], file="reports/season_weighting_q1.json"),
            "control_equal": ctl,
            "rank_correlation": {k: {"best_d": v["best_d"], "ci90": v["best_d_ci90"], "ci95": v["best_d_ci95"],
                                     "rho": {d: x["rho"] for d, x in v["by_d"].items()},
                                     "vs_equal": {d: [x["vs_equal"], x["vs_equal_se"]] for d, x in v["by_d"].items()}} for k, v in rc.items()},
            "sign_agreement": sa, "prediction_error": pe, "prediction_error_capped": pec,
            "bar_2se": dict(slim(bars["2se"], dkeys), nested=bars["2se"]["nested"], proposal=bars["2se"]["proposal"]),
            "bar_sound": dict(slim(bars["sound"], dkeys), nested=bars["sound"]["nested"], proposal=bars["sound"]["proposal"]),
            "shape_last3_equal": shapes["shape_last3_equal"], "shape_last2_equal": shapes["shape_last2_equal"], "shape_linear": shapes["shape_linear"],
            "by_position": pos, "registry_pool": {k: v for k, v in rp.items() if k != "rows"},
            "rule_change_breaks": {"boundaries": {g: v.get("boundaries") for g, v in br["groups"].items()},
                                   "corr_by_lag_all": br["groups"]["all"]["corr_by_lag"], "limited_windows": br["limited_windows"]},
            "recorded_verdict_flips": {"d_values": ds, "counts": fl["counts"], "pool_flips": fl["pool_flips"],
                                       "registry_flips": [{"name": r["name"], "flips": r["flips"]} for r in fl["registry_rows"] if r.get("flips")],
                                       "inventory_flips": [{"name": r["name"], "flips": r["flips"]} for r in fl["inventory"] if r.get("flips")],
                                       "wr_recent_targets": {nm: {"equal": r["equal"], "at": r["at"], "weight_of_2022": r["weight_of_2022"], "z_by_d": r["z_by_d"]}
                                                             for nm, r in rt["readings"].items()}},
        }
        for variant, result in rec.items():
            reg.record(IDEA, variant, json.loads(json.dumps(result, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))))
        print("recorded", len(rec), "variants")


if __name__ == "__main__":
    main(sys.argv[1:])
