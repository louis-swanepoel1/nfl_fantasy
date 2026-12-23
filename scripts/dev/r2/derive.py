"""The derivation protocol's three readings (reports/derivation_protocol.md), once, for every round-2 constant.

M is a units x grid matrix of the objective (higher is better) for each grid value; cl a cluster id per unit;
season the unit's season. Research only (numpy).
"""
from __future__ import annotations

import numpy as np

BOOT = 2000


def csum(M, cl):
    ids, inv = np.unique(np.asarray(cl), return_inverse=True)
    out = np.zeros((len(ids), M.shape[1]))
    np.add.at(out, inv, M)
    return out


def tot_se(d, cl):
    """Total of d over units, its clustered SE and z."""
    d = np.asarray(d, float)
    if len(d) == 0:
        return 0.0, None, None
    x = csum(d.reshape(-1, 1), cl)[:, 0]
    n = len(x)
    t = float(x.sum())
    if n < 2:
        return t, None, None
    se = float(np.sqrt(n / (n - 1) * ((x - x.mean()) ** 2).sum()))
    return t, se, (t / se if se > 0 else 0.0)


def plateau(CS, grid):
    """(centre index, argmax index, indices within 1 SE of the best) from cluster sums."""
    tot = CS.sum(0)
    b = int(np.argmax(tot))
    d = CS[:, [b]] - CS
    n = len(CS)
    se = np.sqrt(n / (n - 1) * ((d - d.mean(0)) ** 2).sum(0)) if n > 1 else np.zeros(len(grid))
    ok = np.where((tot[b] - tot) <= se + 1e-9)[0]
    centre = int(ok[len(ok) // 2]) if len(ok) % 2 else int(ok[len(ok) // 2 - 1])      # median (lower middle)
    ties = np.where(tot >= tot[b] - 1e-9)[0]
    opt = int(ties[np.argmin(np.abs(ties - centre))])
    return centre, opt, ok


def boot_argmax(CS, grid, centre, rng):
    pick = rng.integers(0, len(CS), (BOOT, len(CS)))
    tot = CS[pick].sum(1) - 1e-7 * np.abs(np.arange(len(grid)) - centre)[None, :]
    return np.asarray(grid)[np.argmax(tot, 1)]


def readings(M, cl, season, grid, today, rng=None, min_train=1):
    """All three readings and the sound-path z's of the proposed value against today's."""
    rng = rng or np.random.default_rng(22)
    grid = np.asarray(grid, float)
    M = np.asarray(M, float)
    cl = np.asarray(cl)
    season = np.asarray(season)
    ti = int(np.argmin(np.abs(grid - today)))
    CS = csum(M, cl)
    centre, opt, ok = plateau(CS, grid)
    bs = boot_argmax(CS, grid, centre, rng)
    seasons = sorted(set(season.tolist()))
    picks, d_all, mask = {}, np.zeros(len(M)), np.zeros(len(M), bool)
    for S in seasons[min_train:]:
        tr, te = season < S, season == S
        if tr.sum() == 0:
            continue
        c, _, _ = plateau(csum(M[tr], cl[tr]), grid)
        picks[int(S)] = float(grid[c])
        d_all[te] = M[te, c] - M[te, ti]
        mask |= te
    last = seasons[-1]
    prop = picks.get(int(last), float(grid[centre]))
    pi = int(np.argmin(np.abs(grid - prop)))
    d = M[:, pi] - M[:, ti]

    def z3(k):
        t, se, z = tot_se(d[k], cl[k])
        return {"n": int(k.sum()), "d": round(t, 2), "se": None if se is None else round(se, 2),
                "z": None if z is None else round(z, 2)}
    nt, nse, nz = tot_se(d_all[mask], cl[mask])
    curve = []
    for i, g in enumerate(grid):
        t, se, z = tot_se(M[:, i] - M[:, ti], cl)
        curve.append({"g": round(float(g), 3), "d": round(t, 2), "se": None if se is None else round(se, 2),
                      "z": None if z is None else round(z, 2)})
    changed = np.abs(d) > 1e-12
    out = {"n": int(len(M)), "clusters": int(len(CS)), "today": float(grid[ti]),
           "plateau_centre": float(grid[centre]), "plateau": [float(grid[ok[0]]), float(grid[ok[-1]])],
           "plateau_n": int(len(ok)), "open_lo": bool(ok[0] == 0), "open_hi": bool(ok[-1] == len(grid) - 1),
           "pooled_opt": float(grid[opt]),
           "ci68": [float(np.percentile(bs, 16)), float(np.percentile(bs, 84))],
           "ci95": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
           "nested_picks": picks, "nested": {"d": round(nt, 2), "se": None if nse is None else round(nse, 2),
                                             "z": None if nz is None else round(nz, 2),
                                             "by_season": {int(S): round(float(d_all[season == S].sum()), 2)
                                                           for S in seasons[min_train:]}},
           "proposed": prop, "pooled": z3(np.ones(len(M), bool)), "latest": z3(season == last),
           "targeted": z3(changed), "curve": curve}
    zs = [out["pooled"]["z"], out["latest"]["z"], out["targeted"]["z"]]
    out["sound"] = bool(all(z is None or z >= -1 for z in zs))
    out["same_as_today"] = bool(pi == ti)
    return out


def interaction(M, cl, cell, grid, rng=None):
    """A cell's optimum against the pooled one: difference of plateau centres, SE by joint bootstrap of the argmax."""
    rng = rng or np.random.default_rng(23)
    grid = np.asarray(grid, float)
    cell = np.asarray(cell, bool)
    ids, inv = np.unique(np.asarray(cl), return_inverse=True)
    A = np.zeros((len(ids), M.shape[1])); np.add.at(A, inv, M)
    C = np.zeros((len(ids), M.shape[1])); np.add.at(C, inv[cell], M[cell])
    ca, _, _ = plateau(A, grid)
    keep = np.abs(C).sum(1) > 0
    cc, _, okc = plateau(C[keep] if keep.sum() > 1 else C, grid)
    pick = rng.integers(0, len(ids), (BOOT, len(ids)))
    idx = np.arange(len(grid))
    a = np.argmax(A[pick].sum(1) - 1e-7 * np.abs(idx - ca)[None, :], 1)
    c = np.argmax(C[pick].sum(1) - 1e-7 * np.abs(idx - cc)[None, :], 1)
    se = float(np.std(grid[c] - grid[a]))
    diff = float(grid[cc] - grid[ca])
    return {"n": int(cell.sum()), "cell_centre": float(grid[cc]), "cell_plateau": [float(grid[okc[0]]), float(grid[okc[-1]])],
            "pooled_centre": float(grid[ca]), "diff": round(diff, 3), "se": round(se, 3),
            "z": round(diff / se, 2) if se > 1e-6 else None}


def brief(r):
    """One line of a readings() result."""
    return (f"n {r['n']} today {r['today']} | centre {r['plateau_centre']} plateau {r['plateau']}"
            f"{' open-lo' if r['open_lo'] else ''}{' open-hi' if r['open_hi'] else ''} | opt {r['pooled_opt']} "
            f"ci68 {r['ci68']} ci95 {r['ci95']} | picks {r['nested_picks']} nested z {r['nested']['z']} "
            f"| proposed {r['proposed']} pooled z {r['pooled']['z']} latest z {r['latest']['z']} "
            f"targeted z {r['targeted']['z']} (n {r['targeted']['n']}) sound {r['sound']}")
