"""Recency research, the honest Blend test for a share weight: the volume model's points (`vol`) recomputed under
a season-vs-recent weight, then the Blend's members refitted on the changed matrix (offline; numpy, LightGBM).
reports/research_recency_weight.md.

    VENV/bin/python scripts/dev/recency/refit_vol.py POS VARIANT [VARIANT ...]     # .cache/recency/refit_<pos>.json

`vol` is the one matrix column the share weight moves (L2 and M1 read it among about 1,740 columns; the champion
member reads it as one of its inputs). For base and variant alike, as dev/blendfix2/refit2.py: L2 (LAD ridge, every
column, the season's penalty) and M1 (LightGBM, seed 1, the season's grid point) are fitted at each season's
4-week blocks (weeks 2, 6, 10, 14) on graded rows before the block and score the block. The champion member is
own_model walked weekly on the same changed `vol` (champ_grid.py's predictions, joined by season, week and
player). The number compared is the rank-free recipe with its walk-forward median shift (WR (L2 + M1) / 2; TE and
RB (champion + L2 + M1) / 3), base against variant on identical graded rows, paired, clustered by team-game.
Limits: block refits, not the weekly job; one tree seed; the rank member, RB's context stacks and the leans sit on
top of this number and are not refitted (they do not read `vol`).

Variants: VARIANTS below, registered before scoring (14 Dec 2026).
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")
import numpy as np  # noqa: E402

import rec_common as RC  # noqa: E402

ROOT = RC.ROOT
BAKE = ROOT / "scripts" / "dev" / "bakeoff"
for p in (ROOT / "scripts", ROOT / "scripts" / "dev", BAKE, BAKE / "ranks", BAKE / "lines", BAKE / "audit",
          ROOT / "scripts" / "dev" / "blendfix2"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import common2 as C2  # noqa: E402

MAT, WF = ROOT / ".cache" / "blend" / "mat", ROOT / ".cache" / "blend" / "wf"
# variant -> (spec by position, champ_grid family, champ_grid variant name or None when the champion is unchanged)
G = ("gate", 0.75, 4)
VARIANTS = {
    # the candidate (model.SEASON_SHARE_POS + RB, SEASON_SHARE_MIN_GAMES 4); registered before it was fitted
    "gate": ({"WR": G, "TE": G, "RB": G}, "gate", "gate 0.75 from 4, targets, RB+WR+TE"),
    "recent_only": ({"WR": ("blend", 0.0), "TE": ("blend", 0.0)}, "blend", "wrte blend 0"),
    "half": ({"WR": ("blend", 0.5), "TE": ("blend", 0.5)}, "blend", "wrte blend 0.5"),
    "season_only": ({"WR": ("blend", 1.0), "TE": ("blend", 1.0)}, "blend", "wrte blend 1"),
    "rb_tgt_half": ({"RB": ("blend", 0.5)}, "rb", "rb tgt blend 0.5"),
    "rb_hl8": ({"RB": ("hl_tc", 8)}, "rb", "rb tgt+car hl 8"),
}
# Noise yardstick, not a variant: the same matrix, nothing changed, M1 on tree seed 2 against seed 1. What it
# moves is what one seed alone can move; a variant inside it has not been shown to differ from no change.
SEED_CHECK = "seed2"


def om_rows():
    import own_model_eval as OE
    rows = OE.augmented_rows(lambda *a: None)
    ids = OE.sleeper_to_gsis()
    key = {}
    for i, r in enumerate(rows):
        g = r.get("gsis") or ids.get(r.get("sleeper_id") or "")
        if g:
            key[(r["season"], r["week"], g)] = i
    return rows, key


def fit_blocks(I, M, X, tag, seed=1):
    import lightgbm as lgb
    import data as D
    import engines as E
    import run as R
    import train_blend as TB
    keep = TB.m1_columns(I)
    out = {"L2": np.full(M.n, np.nan), "M1": np.full(M.n, np.nan)}
    for s in C2.T:
        lam = json.loads(TB.choose(I, "L2", s))["lam"]
        g = json.loads(TB.choose(I, "M1", s))
        for fw, tw in R.blocks(M, s, "4w"):
            t0 = time.time()
            tr = M.before(s, fw)
            te = M.graded & (M.season == s) & np.isin(M.week, tw)
            if not te.any():
                continue
            wt = E.norm_w(D.ramp_weights(M.season[tr], M.week[tr], s))
            P = E.Prep(X[tr], wt)
            pen = TB.l2_penalty(M, P, lam, I.pos)
            l2 = E.lad(P.Z, M.y[tr], wt, [pen], E.ridge(P.Z, M.y[tr], wt, [4.0 * pen]))[0]
            out["L2"][te] = np.maximum(E.lin(l2, P.apply(X[te])), 0)
            prm = {"objective": "regression_l1", "learning_rate": 0.03, "num_leaves": g["leaves"],
                   "min_data_in_leaf": g["min_leaf"], "feature_fraction": 0.5, "max_bin": 63, "verbose": -1,
                   "num_threads": 1, "seed": seed}
            b = lgb.train(prm, lgb.Dataset(X[tr][:, keep], label=M.y[tr], weight=wt), num_boost_round=g["trees"])
            out["M1"][te] = np.maximum(b.predict(X[te][:, keep]), 0)
            print(I.pos, tag, s, fw, f"{time.time() - t0:.0f}s", flush=True)
    return out


def main():
    import champcheck as CK
    import train_blend as TB
    pos, names = sys.argv[1], sys.argv[2:]
    I = TB.Inputs(pos, root=MAT, wf_dir=WF)
    M = I.M
    rows, key = om_rows()
    roles = RC.load_roles()
    idx = np.array([key.get((int(s), int(w), str(p)), -1) for s, w, p in zip(M.season, M.week, M.pid)])
    j = M.ci["vol"]
    f = RC.WORK / f"refit_{pos}_base.npz"
    if f.exists():
        base = dict(np.load(f))
    else:
        base = fit_blocks(I, M, M.X, "base")
        np.savez_compressed(f, **base)
    res_f = RC.WORK / f"refit_{pos}.json"
    res = json.loads(res_f.read_text()) if res_f.exists() else {}
    champ0 = np.asarray(I.wf("champ"), float)
    k = M.graded & np.isin(M.season, C2.T) & ~np.isnan(base["L2"]) & ~np.isnan(base["M1"]) & ~np.isnan(champ0)
    big = np.zeros(M.n, bool)

    def recipe(mem, champ):
        raw = (mem["L2"] + mem["M1"]) / 2 if pos == "WR" else (champ + mem["L2"] + mem["M1"]) / 3
        return CK.shift(M, raw)
    b0 = recipe(base, champ0)
    for nm in names:
        seed = 2 if nm == SEED_CHECK else 1
        spec, fam, cname = ({pos: None}, None, None) if nm == SEED_CHECK else VARIANTS[nm]
        if pos not in spec:
            continue
        X = M.X.copy()
        dv = np.zeros(M.n)
        for r in range(M.n):
            i = idx[r]
            if spec[pos] is not None and i >= 0 and i in roles:
                e = roles[i]
                dv[r] = RC.dvol(e, pos, *RC.shares(e, pos, spec[pos]))
        X[:, j] = (M.X[:, j].astype(float) + dv).astype(np.float32)
        vf = RC.WORK / f"refit_{pos}_{nm}.npz"
        if vf.exists():
            var = dict(np.load(vf))
        else:
            var = fit_blocks(I, M, X, nm, seed)
            np.savez_compressed(vf, **var)
        # the champion member under the variant: own_model's walk-forward change, added to the Blend's own series
        if fam is None:
            dch = np.zeros(M.n)
        else:
            z = np.load(RC.WORK / f"champ_{fam}_preds.npz")
            d = z[cname] - z["base"]
            dch = np.array([d[i] if i >= 0 and not np.isnan(d[i]) else 0.0 for i in idx])
        champ1 = np.maximum(champ0 + dch, 0.0)
        b1 = recipe(var, champ1)
        big = np.abs(dv) > np.quantile(np.abs(dv[k & (dv != 0)]), 0.8) if (k & (dv != 0)).any() else big
        out = {}
        print(f"\n### {pos} {nm}: vol moved on {int((k & (dv != 0)).sum())} of {int(k.sum())} graded rows, "
              f"mean |change| {np.abs(dv[k]).mean():.3f} points")
        print(C2.HEADER.replace("Affected rows", "Most-moved fifth").replace("Affected starters", "Most-moved starters"))
        parts = {"control": (b0, b0), "recipe + shift (members and champion refitted)": (b0, b1),
                 "L2 alone": (base["L2"], var["L2"]), "M1 alone": (base["M1"], var["M1"]),
                 "champion alone": (champ0, champ1)}
        for lab, (a, b) in parts.items():
            r = C2.evaluate(M, pos, a, b, k, big)
            print(C2.row(lab, r))
            fpool = r["pooled"]
            out[lab] = {"pct": fpool["pct"], "z": fpool.get("z"), "won_or_tied": fpool["won_or_tied"],
                        "seasons": {int(s): (v["pct"], v.get("z")) for s, v in fpool["seasons"].items()},
                        "moved": {x: r["targeted"].get(x) for x in ("n", "pct", "z")},
                        "moved_st": {x: r["targeted_st"].get(x) for x in ("n", "pct", "z")},
                        "top12": {x: r["top12"].get(x) for x in ("n", "pct", "z")},
                        "top24": {x: r["top24"].get(x) for x in ("n", "pct", "z")},
                        "two_se": r["two_se"], "sound": r["sound"]}
        res[nm] = out
        res_f.write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
