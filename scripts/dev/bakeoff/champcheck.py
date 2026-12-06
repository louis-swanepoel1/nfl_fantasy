"""Phase 4, the champion check (offline; numpy). Candidates: RB E3/E6, WR E4/E3, TE E6/E1, each also with the
walk-forward median shift (`shift`).

    .cache/venv/bin/python scripts/dev/bakeoff/champcheck.py store 2026      # fresh store parts vs .cache/fstore
    .cache/venv/bin/python scripts/dev/bakeoff/champcheck.py mat [POS ...]   # mat_<pos>.npz rebuilt from the store
    .cache/venv/bin/python scripts/dev/bakeoff/champcheck.py refit POS V ... # members refitted (tune + final)
    .cache/venv/bin/python scripts/dev/bakeoff/champcheck.py post POS        # A3/A4/H3 + the blends, frozen members
    .cache/venv/bin/python scripts/dev/bakeoff/champcheck.py same            # refit vs stored, every member/blend

The refit directory is .cache/champcheck/refit (a second bake-off root: run.py's unit layout). Restartable: units on
disk are skipped. The blends are rebuilt from the member lists frozen in the stored E1/E3 units' meta, not re-picked
(re-picking would see only the members refitted here).
"""
from __future__ import annotations

import gzip
import json
import os
import shutil
import sys
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import data as D  # noqa: E402

ROOT = HERE.parents[2]
STORED = ROOT / ".cache" / "bakeoff"
CC = ROOT / ".cache" / "champcheck"
REFIT = CC / "refit"
T = D.TARGETS

# position -> {candidate: recipe}
CANDIDATES = {"RB": ("E3", "E6"), "WR": ("E4", "E3"), "TE": ("E6", "E1")}
# every member a candidate reads, by position (from the frozen member lists + the plain averages)
MEMBERS = {"RB": ["L2", "L3", "L5", "M1", "H1", "H5", "A3", "A4", "H3"],
           "WR": ["L2", "L5", "M1", "M2", "H1", "A3", "A4", "H3"],
           "TE": ["L2", "L3", "M1", "H1", "H5", "A3", "H3"]}
SHIFT_MIN_ROWS = 300


def use_root(root: Path):
    """Point the harness at another bake-off root (before run/post/variants are imported)."""
    D.OUT = Path(root)
    import run as R
    R.OUT = Path(root)
    return R


# ----------------------------------------------------------------------------------------------- predictions
def unit_preds(name, pos, M, root):
    out = np.full(M.n, np.nan)
    for s in T:
        z = np.load(Path(root) / name / f"{pos}_{s}_final.npz")
        out[z["idx"]] = z["preds"][0]
    return out


def frozen_members(pos, root=STORED):
    """{season: [members]} as the stored E3 (= E1's) meta froze them."""
    z = np.load(Path(root) / "E3" / f"{pos}_2026_final.npz")
    return {int(k): v for k, v in json.loads(str(z["meta"]))["members"].items()}


def blends(pos, M, root, members=None):
    """The candidates' numbers from member units under `root` (E1, E3 rebuilt with the frozen members)."""
    import post as P
    mem = members or frozen_members(pos)
    names = sorted({n for v in mem.values() for n in v} | {"L2", "M1"})
    Pm = {n: unit_preds(n, pos, M, root) for n in names}
    out = {}
    e1 = np.full(M.n, np.nan)
    for s in T:
        k = M.season == s
        e1[k] = np.mean([M.champ[k]] + [Pm[n][k] for n in mem[s]], 0)
    out["E1"] = e1
    V, _ = __import__("engines").legacy_values(M, M.legacy)
    lead = V["om_lead"] >= 0.5
    early = V["om_g"] < 4
    low = np.nan_to_num(M.champ, nan=0.0) < 6.0
    out["E3"] = np.mean([P.stack(M, mem, Pm, sp)[0] for sp in (lead, early, low)], 0)
    out["E4"] = (Pm["L2"] + Pm["M1"]) / 2.0
    out["E6"] = (M.champ + Pm["L2"] + Pm["M1"]) / 3.0
    return out, Pm


def shift(M, p, min_rows=SHIFT_MIN_ROWS, return_const=False):
    """Walk-forward median shift: each week, + the median residual (y - p) of every earlier graded target-season
    row (0 until there are `min_rows`), clipped at 0."""
    k = M.graded & np.isin(M.season, T) & ~np.isnan(p)
    res = M.y - p
    out = p.copy()
    const = np.zeros(M.n)
    weeks = sorted(set(zip(M.season[k].tolist(), M.week[k].tolist())))
    for s, w in weeks:
        rows = (M.season == s) & (M.week == w) & ~np.isnan(p)
        past = k & ((M.season < s) | ((M.season == s) & (M.week < w)))
        if past.sum() > min_rows:
            c = float(np.median(res[past]))
            out[rows] = np.maximum(p[rows] + c, 0.0)
            const[rows] = c
    return (out, const) if return_const else out


def candidates(pos, M, root=STORED):
    """{name: numbers}: each candidate and its shifted twin."""
    if pos == "QB":
        return {}
    b, _ = blends(pos, M, root) if root != STORED else (
        {n: unit_preds(n, pos, M, root) for n in CANDIDATES[pos]}, None)
    out = {}
    for c in CANDIDATES[pos]:
        out[c] = b[c]
        out[c + "+s"] = shift(M, b[c])
    return out


# ----------------------------------------------------------------------------------------------- step 1
def store_compare(season):
    """Every part of a fresh build (CC/fstore) against .cache/fstore: header hash, keys, every column value."""
    import features_store as FS
    fresh = CC / "fstore"
    res = {}
    for p in sorted(fresh.glob(f"*_{season}*.jsonl.gz")):
        old = FS.STORE / p.name
        if not old.exists():
            res[p.name] = {"missing_in_store": True}
            continue
        ha, ka, ca = FS.read_part(p)
        hb, kb, cb = FS.read_part(old)
        r = {"same_hash": ha.get("registry_hash") == hb.get("registry_hash"), "same_keys": ka == kb,
             "rows": len(next(iter(ka.values()))) if ka else 0, "columns": len(ca),
             "only_fresh": sorted(set(ca) - set(cb))[:5], "only_store": sorted(set(cb) - set(ca))[:5]}
        diff, worst, cells = {}, 0.0, 0
        if ka == kb:
            for c in set(ca) & set(cb):
                for va, vb in zip(ca[c], cb[c]):
                    if va == vb:
                        continue
                    if isinstance(va, (int, float)) and isinstance(vb, (int, float)):
                        if abs(va - vb) <= 1e-9:
                            continue
                        worst = max(worst, abs(va - vb))
                    cells += 1
                    diff[c] = diff.get(c, 0) + 1
        r.update(cells_differ=cells, columns_differ=len(diff), worst_numeric=worst,
                 top=sorted(diff.items(), key=lambda t: -t[1])[:8])
        res[p.name] = r
    (CC / f"store_compare_{season}.json").write_text(json.dumps(res, indent=1))
    return res


def mat_rebuild(positions):
    """mat_<pos>.npz rebuilt from the store into REFIT; compared array by array with the stored one."""
    REFIT.mkdir(parents=True, exist_ok=True)
    if not (REFIT / "champ.json.gz").exists():
        shutil.copy(STORED / "champ.json.gz", REFIT / "champ.json.gz")
    D.OUT = REFIT
    out = {}
    for pos in positions:
        if not (REFIT / f"mat_{pos}.npz").exists():
            D.build(pos)
        a, b = np.load(STORED / f"mat_{pos}.npz"), np.load(REFIT / f"mat_{pos}.npz")
        r = {}
        for k in a.files:
            x, y = a[k], b[k]
            if x.shape != y.shape:
                r[k] = f"shape {x.shape} vs {y.shape}"
            elif x.dtype.kind in "fc":
                r[k] = "equal" if np.array_equal(x, y, equal_nan=True) else f"max diff {np.nanmax(np.abs(x - y)):.3g}"
            else:
                r[k] = "equal" if np.array_equal(x, y) else "differ"
        out[pos] = r
        print(pos, json.dumps(r), flush=True)
    (CC / "mat_compare.json").write_text(json.dumps(out, indent=1))
    return out


def refit(pos, names):
    R = use_root(REFIT)
    import variants as VS
    for v in names:
        if v == "H5":
            if all((REFIT / "H5" / f"{p}_{s}_final.npz").exists() for p in VS.POOL for s in T):
                continue
            VS.pool_run()
        elif v in ("A3", "A4", "H3"):
            if not all((REFIT / v / f"{pos}_{s}_final.npz").exists() for s in T):
                VS.POST[v](pos)
        else:
            R.run_variant(VS.VARIANTS[v], pos)
        print("refit", pos, v, "done", flush=True)


def post_blends(pos):
    use_root(REFIT)
    import variants as VS
    M = VS.mat(pos)
    b, _ = blends(pos, M, REFIT)
    np.savez_compressed(CC / f"blends_refit_{pos}.npz", **b)
    return b


def same():
    """Max |refit - stored| for each member and blend, on graded target rows; chosen grid points compared."""
    res = {}
    for pos in CANDIDATES:
        Ms, Mr = D.Mat(pos, STORED), D.Mat(pos, REFIT)
        k = Ms.graded & np.isin(Ms.season, T)
        r = {}
        for n in MEMBERS[pos]:
            try:
                a, b = unit_preds(n, pos, Ms, STORED), unit_preds(n, pos, Mr, REFIT)
            except FileNotFoundError:
                r[n] = "not refitted"
                continue
            ps = [json.loads(str(np.load(STORED / n / f"{pos}_{s}_final.npz")["meta"])).get("params") for s in T]
            pr = [json.loads(str(np.load(REFIT / n / f"{pos}_{s}_final.npz")["meta"])).get("params") for s in T]
            d = np.abs(a[k] - b[k])
            r[n] = {"max_abs": float(np.nanmax(d)), "rows_over_1e-9": int((d > 1e-9).sum()),
                    "nan_mismatch": int((np.isnan(a[k]) != np.isnan(b[k])).sum()), "same_grid_points": ps == pr}
        f = CC / f"blends_refit_{pos}.npz"
        if f.exists():
            z = np.load(f)
            for c in z.files:
                a = unit_preds(c, pos, Ms, STORED)
                d = np.abs(a[k] - z[c][k])
                r[c] = {"max_abs": float(np.nanmax(d)), "rows_over_1e-9": int((d > 1e-9).sum())}
        res[pos] = r
        print(pos, json.dumps(r), flush=True)
    (CC / "refit_compare.json").write_text(json.dumps(res, indent=1))
    return res


def main():
    cmd = sys.argv[1]
    if cmd == "store":
        sys.path.insert(0, str(ROOT / "scripts"))
        r = store_compare(int(sys.argv[2]))
        for k, v in r.items():
            print(k, json.dumps(v))
    elif cmd == "mat":
        mat_rebuild(sys.argv[2:] or list(CANDIDATES))
    elif cmd == "refit":
        refit(sys.argv[2], sys.argv[3:] or MEMBERS[sys.argv[2]])
    elif cmd == "post":
        post_blends(sys.argv[2])
    elif cmd == "same":
        same()
    elif cmd == "analyse":
        analyse()
    else:
        raise SystemExit(__doc__)



# ----------------------------------------------------------------------------------------------- steps 2-4
def team_game(M):
    """Clusters by team-game (CLAUDE.md): season-week-team."""
    M.cluster = np.array([f"{s}-{w}-{t}" for s, w, t in zip(M.season, M.week, M.team)])
    return M


def decision_rows(M, preds, n_by_pos={"RB": 36, "WR": 48, "TE": 18}):
    """Rows a lineup decision turns on: each week's top N by any of `preds` (union), graded."""
    n = n_by_pos[M.pos]
    keep = np.zeros(M.n, bool)
    key = M.season * 100 + M.week
    k = M.graded & np.isin(M.season, T)
    for g in np.unique(key[k]):
        i = np.where(k & (key == g))[0]
        for p in preds:
            v = np.nan_to_num(p[i], nan=-1.0)
            keep[i[np.argsort(-v)[:n]]] = True
    return keep


def verdict(c, targeted):
    s26 = c["seasons"].get(2026, {})
    two_se = bool(c["z"] is not None and c["z"] > 2 and c["pct"] >= 0.005 and c["won_or_tied"] >= 4
                  and s26.get("gain", -1) >= 0)
    sound = bool(c["z"] is not None and c["z"] >= -1 and (s26.get("z") or 0) >= -1
                 and targeted.get("z") is not None and targeted["z"] >= -1)
    return {"two_se": two_se, "sound": sound}


def cell(c):
    if not c.get("n"):
        return "n 0"
    z = c.get("z")
    return f"{100 * c['pct']:+.2f}% (z {z:+.1f})" if z is not None else f"{100 * c['pct']:+.2f}%"


def paths(pos):
    import score as S
    M = team_game(D.Mat(pos))
    P = candidates(pos, M)
    ctrl = S.compare(M, M.champ, M.champ.copy())
    dec = decision_rows(M, [M.champ] + list(P.values()))
    out = {"control": {"gain": ctrl["gain"], "z": ctrl["z"]}, "cands": {}}
    for n, p in P.items():
        c = S.compare(M, M.champ, p)
        t = S.compare(M, M.champ, p, dec)
        sl = S.compare(M, M.sleeper, p, ~np.isnan(M.sleeper))
        mx = S.compare(M, M.matrix, p, ~np.isnan(M.matrix))
        out["cands"][n] = {"pct": c["pct"], "z": c["z"], "won": c["won_or_tied"], "seasons":
                           {s: [d["pct"], d["z"]] for s, d in c["seasons"].items()}, "decision_rows": [t["pct"], t["z"], t["n"]],
                           "vs_sleeper": [sl["pct"], sl["z"]], "vs_matrix": [mx["pct"], mx["z"], mx["won_or_tied"]],
                           **verdict(c, t)}
    names = list(P)
    out["pairs"] = {f"{b} over {a}": [S.compare(M, P[a], P[b])["pct"], S.compare(M, P[a], P[b])["z"]]
                    for a in names for b in names if a < b}
    return out


def bands_of(M, ref):
    return {"number <6": ref < 6, "6-10": (ref >= 6) & (ref < 10), "10-15": (ref >= 10) & (ref < 15), "15+": ref >= 15}


def views(pos):
    import score as S
    import views as VW
    M = team_game(D.Mat(pos))
    P = candidates(pos, M)
    mk = VW.masks(M)
    V, _ = __import__("engines").legacy_values(M, ["om_lead"])
    mk = {e: mk[e] for e in ("qb_change", "teammate_out", "returner", "new_team", "weeks_2_4", "rookies") if e in mk}
    mk.update({f"champion {k}": v for k, v in bands_of(M, np.nan_to_num(M.champ, nan=0.0)).items()})
    if pos == "RB":
        mk["starters (lead back)"] = V["om_lead"] >= 0.5
        mk["backups (not the lead)"] = V["om_lead"] < 0.5
    mk[f"decision rows (top {dict(RB=36, WR=48, TE=18)[pos]} a week)"] = decision_rows(M, [M.champ] + list(P.values()))
    k = M.graded & np.isin(M.season, T)
    res = {n: {v: S.compare(M, M.champ, P[n], m) for v, m in mk.items()} for n in P}
    ps = {n: VW.player_season(M, M.champ, P[n], k) for n in P if not n.endswith("+s")}
    rc = {n: VW.rank_corr(M, P[n], k) for n in P}
    rc["champ"] = VW.rank_corr(M, M.champ, k)
    return {"views": {n: {v: {"pct": c.get("pct"), "z": c.get("z"), "n": c.get("n")} for v, c in r.items()}
                      for n, r in res.items()}, "player_season": ps, "rank_corr": rc}


def calib(pos):
    M = D.Mat(pos)
    P = candidates(pos, M)
    P = {"champ": M.champ, **P}
    k = M.graded & np.isin(M.season, T)
    out = {}
    for n, p in P.items():
        r = {"all": float((M.y[k] < p[k]).mean())}
        for b, m in bands_of(M, np.nan_to_num(p, nan=0.0)).items():
            kk = k & m
            r[b] = float((M.y[kk] < p[kk]).mean()) if kk.any() else None
        r["2026"] = float((M.y[k & (M.season == 2026)] < p[k & (M.season == 2026)]).mean())
        out[n] = r
    return out


def champ_mean(pos):
    """The champion's mean (mean_pts: its ridge fit, QB layer kept), walk-forward weekly, from the store's legacy
    columns (as champ_fs, without the median passes)."""
    import engines as E
    import own_model as OM
    import run as R
    f = CC / f"champ_mean_{pos}.npy"
    if f.exists():
        return np.load(f)
    M = D.Mat(pos)
    V, rows = E.legacy_values(M, sorted(set(OM.FEATURES[pos]) | {"qb_own"}))
    out = np.full(M.n, np.nan)
    mode = OM.FIT_MODE[pos]
    OM.FIT_MODE[pos] = "mean_shift"
    cp = OM.CALIB_POS
    OM.CALIB_POS = ()                        # the ridge fit alone: no median offset
    try:
        for s in T:
            for fw, _ in R.blocks(M, s, "weekly"):
                tr, te = M.before(s, fw), M.test(s, fw)
                m = E.champ_fs_fit(M, V, tr, s)
                if m is not None and te.any():
                    out[te] = E.champ_fs_predict(M, V, rows, m, te)
    finally:
        OM.FIT_MODE[pos] = mode
        OM.CALIB_POS = cp
    np.save(f, out)
    return out


def mean_check(pos):
    """How a candidate's mean could be made, scored on squared error and mean error against the champion's mean."""
    M = team_game(D.Mat(pos))
    cm = champ_mean(pos)
    k = M.graded & np.isin(M.season, T) & ~np.isnan(cm)
    P = candidates(pos, M)
    out = {}

    def wf_mean_shift(p):
        res = M.y - p
        o = p.copy()
        kk = k & ~np.isnan(p)
        for s, w in sorted(set(zip(M.season[kk].tolist(), M.week[kk].tolist()))):
            rows = (M.season == s) & (M.week == w)
            past = kk & ((M.season < s) | ((M.season == s) & (M.week < w)))
            if past.sum() > SHIFT_MIN_ROWS:
                o[rows] = np.maximum(p[rows] + float(res[past].mean()), 0.0)
        return o

    def score(a, b):
        """Squared-error gain of b over a (+ = b better): pooled over seasons, SE by team-game; mean errors."""
        import score as S
        per = {}
        for s in T:
            ks = k & (M.season == s) & ~np.isnan(b)
            ea, eb = (a[ks] - M.y[ks]) ** 2, (b[ks] - M.y[ks]) ** 2
            g, se = S.cluster_mean(ea - eb, M.cluster[ks])
            per[s] = (g, se, ea.mean(), float((b[ks] - M.y[ks]).mean()))
        g = np.mean([v[0] for v in per.values()])
        se = np.sqrt(sum(v[1] ** 2 for v in per.values())) / len(per)
        return {"mse_gain_pct": float(100 * g / np.mean([v[2] for v in per.values()])), "z": float(g / se),
                "mean_error": float(np.mean([v[3] for v in per.values()])),
                "mean_error_2026": per[2026][3], "seasons_better": sum(v[0] > 0 for v in per.values())}
    base = {"champ mean": cm, "champ median": M.champ}
    out["champ mean (reference)"] = score(cm, cm)
    out["champ median as a mean"] = score(cm, M.champ)
    for c in CANDIDATES[pos]:
        p = P[c]
        gap = cm - M.champ
        ratio = np.where(M.champ > 0.5, cm / np.maximum(M.champ, 0.5), 1.0)
        out[f"{c} as a mean"] = score(cm, p)
        out[f"{c} + champion's mean-median gap"] = score(cm, np.maximum(p + gap, 0.0))
        out[f"{c} x champion's mean/median ratio"] = score(cm, p * ratio)
        out[f"{c} + walk-forward mean shift"] = score(cm, wf_mean_shift(p))
    del base
    return out


def analyse():
    out = {}
    for pos in CANDIDATES:
        out[pos] = {"paths": paths(pos), "calib": calib(pos), "mean": mean_check(pos)}
        print(pos, "paths/calib/mean done", flush=True)
        (CC / "analysis.json").write_text(json.dumps(out, indent=1, default=float))
    for pos in CANDIDATES:
        out[pos]["views"] = views(pos)
        print(pos, "views done", flush=True)
        (CC / "analysis.json").write_text(json.dumps(out, indent=1, default=float))
    return out


if __name__ == "__main__":
    main()
