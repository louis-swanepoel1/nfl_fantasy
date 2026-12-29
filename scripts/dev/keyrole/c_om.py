"""Key role, group C, the own_model constants (research only; numpy; scripts/own_model.py is not edited).

    python3 scripts/dev/keyrole/c_om.py walk [UHL PPO TOP BRK]     # 3 at a time

USAGE_HL (F1): own_model with USAGE_HL changed in memory, every om_* field re-made, Base refitted each week
(Stage 11's machinery; RB and TE at the same grid index, judged per position).
LEVEL_PPO_PRIOR, LEVEL_TOP, BRK_K (F4: no served model reads om_ppo, om_top, b_brk or b_yaco): the field re-made
under the value and ADDED to the Base inputs; today's value is the control. Writes .cache/research/keyrole/s11/.
"""
from __future__ import annotations

import json
import multiprocessing as mp
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / "stage11"))
import a_common as A  # noqa: E402

os.environ["STAGE11_OUT"] = str(A.OUT / "s11")
import numpy as np  # noqa: E402
import own_model as OM  # noqa: E402
import run as S  # noqa: E402

G = json.loads((HERE.parent / "grid_C.json").read_text())
POS3 = ("RB", "WR", "TE")
UHL = G["own_model.USAGE_HL"]["grid"]["RB"]
assert UHL == G["own_model.USAGE_HL"]["grid"]["TE"]
for _v in UHL:
    S.VARIANTS[f"UHL={_v:g}"] = ("UHL", {"USAGE_HL": {"RB": _v, "TE": _v}})
F4 = {"PPO": ("own_model.LEVEL_PPO_PRIOR", "LEVEL_PPO_PRIOR", ["om_ppo"], POS3),
      "TOP": ("own_model.LEVEL_TOP", "LEVEL_TOP", ["om_top"], POS3),
      "BRK": ("own_model.BRK_K", "BRK_K", ["kr_brk", "kr_yaco"], ("RB",))}


def f4_grid(kind):
    g = G[F4[kind][0]]
    return g.get("grid_scale") or g["grid"]


def brk_cols(R, K):
    """b_brk and b_yaco under BRK_K = K, caught where own_model.trend_fields drops them (own_model.py not edited)."""
    hist, ids = S.E.history_from_cache(), S.E.sleeper_to_gsis()
    k0, tf0 = OM.BRK_K, OM.trend_fields

    def tf(f, r, pos):
        r["kr_brk"], r["kr_yaco"] = f.get("b_brk"), f.get("b_yaco")
        return tf0(f, r, pos)
    OM.BRK_K, OM.trend_fields = K, tf
    try:
        rows, by = [dict(r) for r in R.rows], {}
        for r in rows:
            by.setdefault((r["season"], r["week"]), []).append(r)
        for rs in by.values():
            OM.add_fields(rs, hist, lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or ""))
    finally:
        OM.BRK_K, OM.trend_fields = k0, tf0
    seen = sum(1 for r in rows if r.get("kr_brk") is not None)
    return {"kr_brk": np.array([r.get("kr_brk") if r.get("kr_brk") is not None else 0.075 for r in rows], float),
            "kr_yaco": np.array([r.get("kr_yaco") if r.get("kr_yaco") is not None else 1.6 for r in rows], float)}, seen


def f4_one(arg):
    kind, i = arg
    R = S._R
    idea, attr, fields, pos = F4[kind]
    v = f4_grid(kind)[i]
    info = {}
    if kind == "BRK":
        extra, seen = brk_cols(R, v)
        info["rows_with_field"] = seen
    else:
        ov = S.refields(R, {attr: S.scale(getattr(OM, attr), v)})
        extra = {f: ov[f] for f in fields}
    m = np.isin(R.D.pos, pos)
    info["sd"] = {f: float(np.nanstd(extra[f][m])) for f in fields}
    cols = S.E.Cols.__new__(S.E.Cols)
    cols.D, cols.clean, cols.cache = R.cols.D, R.cols.clean, dict(R.cols.cache)
    cols.cache.update({f: np.nan_to_num(extra[f], nan=0.0) for f in fields})
    got = S.E.walk(R.D, cols, lambda p: OM.FEATURES[p] + fields, positions=pos)
    np.save(S.OUT / f"pred_{kind}_{i}.npy", got)
    np.savez(S.OUT / f"col_{kind}_{i}.npz", **extra)
    (S.OUT / f"info_{kind}_{i}.json").write_text(json.dumps(info))
    print(f"{kind} {i} ({v}): walked {info}", flush=True)
    return arg


def walk(fams):
    S._R = S.Ctx()
    names = [f"UHL={v:g}" for v in UHL if not (S.OUT / f"pred_{S.fname(f'UHL={v:g}')}.npy").exists()] if "UHL" in fams else []
    f4 = [(k, i) for k in F4 if k in fams for i in range(len(f4_grid(k))) if not (S.OUT / f"pred_{k}_{i}.npy").exists()]
    print("walks:", names, f4, flush=True)
    with mp.get_context("fork").Pool(int(os.environ.get("PROCS", "3"))) as pool:
        for _ in pool.imap_unordered(S.one, names):
            pass
        for _ in pool.imap_unordered(f4_one, f4):
            pass


if __name__ == "__main__":
    walk(sys.argv[2:] or ["UHL", "PPO", "TOP", "BRK"])
