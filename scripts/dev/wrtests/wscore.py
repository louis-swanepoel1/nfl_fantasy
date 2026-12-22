#!/usr/bin/env python3
"""wscore.py FRAME_DIR L2.npz BASE.npz [--record]: the registered WR fit tests scored (reports/research_wr_fit_tests.md).
Offline, numpy. + = the change is better. Rolling origin 2021-26, identical rows, SEs clustered by team-game;
protocol.verdict with the registry entry; pick-right from scripts/pairwise.py, its SE clustered by week."""
import math
import sys
from pathlib import Path

import numpy as np

import common as C
import pairwise as PW  # noqa: E402
import protocol as P  # noqa: E402
import importlib.util  # noqa: E402
_sp = importlib.util.spec_from_file_location("wrfix_score", C.SCRIPTS / "dev" / "wrfix" / "score.py")
WS = importlib.util.module_from_spec(_sp)      # scripts/dev/wrfix/score.py: compare, cell
_sp.loader.exec_module(WS)
import diag as G  # noqa: E402

SEASONS = WS.SEASONS
SOUND_W = "lineup decisions are made on starters, whose rows score above our number"
SOUND_RZ = "rz takes the wrong sign at WR; the red-zone role is already read through expected points and TD history"


def pick(A, before, after, pool, close=None):
    """Pick-right on the pairs of each week's pool (rows the BEFORE number ranks in the top `pool`; None = all):
    (pairs, hit before, hit after, z of the difference clustered by week). close: only pairs within `close` points
    on the before number."""
    sw = A["season"] * 100 + A["week"]
    rk = G.rank_in_week(A, before)
    d, tot = [], [0, 0.0, 0.0]
    for k in np.unique(sw):
        ix = np.where((sw == k) & ((rk <= pool) if pool else True) & ~np.isnan(after))[0]
        ix = ix[np.argsort(A["key"][ix], kind="stable")]
        hb = ha = n = 0.0
        for i in range(len(ix)):
            for j in range(i + 1, len(ix)):
                a, b = ix[i], ix[j]
                if close is not None and abs(before[a] - before[b]) > close:
                    continue
                x, z = PW.hit(before[a], before[b], A["y"][a], A["y"][b]), PW.hit(after[a], after[b], A["y"][a], A["y"][b])
                n += 1
                hb += 0.5 if x is None else x       # equal numbers: a coin
                ha += 0.5 if z is None else z
        tot[0] += n; tot[1] += hb; tot[2] += ha
        d.append(ha - hb)
    d = np.array(d)
    se = math.sqrt(float((d ** 2).sum()))
    return int(tot[0]), tot[1] / max(tot[0], 1), tot[2] / max(tot[0], 1), (float(d.sum()) / se if se else 0.0)


def pick_cells(A, before, after, season=None):
    if season is not None:
        k = A["season"] == season
        A, before, after = {n: v[k] for n, v in A.items()}, before[k], after[k]
    out = []
    for pool, close in ((24, None), (36, None), (36, 3.0), (None, 3.0)):
        n, hb, ha, z = pick(A, before, after, pool, close)
        out.append(f"{100 * hb:.2f}% -> {100 * ha:.2f}% (z {z:+.1f}, {n})")
    return out


def line(name, A, a, b, cl, target, idea, variant, sound, record, res):
    c = WS.compare(A["y"], a, b, A["season"], cl)
    t = WS.compare(A["y"], a, b, A["season"], cl, target)
    top = G.rank_in_week(A, np.where(np.isnan(a), -1.0, a)) <= 24
    t24 = WS.compare(A["y"], a, b, A["season"], cl, top)
    reg = P.Registry(C.REG)
    v = P.verdict(c["per"], subset={"gain": t["pct"] * t["mae_a"], "se": None, "z": t["z"], "n": t["n"]}, sound=sound,
                  registry_entry=reg.entry(idea, variant))
    s26, seas = c["seasons"][2026], " ".join(f"{100 * c['seasons'][s][0]:+.2f}" for s in SEASONS)
    t26 = t24["seasons"][2026]
    ok = ~np.isnan(a) & ~np.isnan(b)
    d = (A["y"] - b)[ok & top]
    d0 = (A["y"] - a)[ok & top]
    coin = lambda x: 100 * float(((x > 0) + 0.5 * (x == 0)).mean())  # noqa: E731
    path = v["path"] or ("none: " + "; ".join(v["reasons"] or [str(v.get("registry"))]))
    print(f"| {name} | {WS.cell(c)} | {c['won']}/{c['of']} | {seas} | {100 * s26[0]:+.2f}% (z {s26[1]:+.1f}) | {WS.cell(t)} | "
          f"{WS.cell(t24)} | {100 * t26[0]:+.2f}% (z {t26[1]:+.1f}) | {coin(d0):.1f}% -> {coin(d):.1f}% | "
          f"{c['mae_a']:.4f} -> {c['mae_b']:.4f} | {path} | {100 * (v.get('expected_realised') or 0):+.3f}% |")
    res.append((name, a, b))
    if record:
        reg.record(idea, variant, {"view": name, "pooled_pct": c["pct"], "z": c["z"], "won": c["won"],
                                   "seasons": {str(k): list(x) for k, x in c["seasons"].items()},
                                   "targeted": {"pct": t["pct"], "z": t["z"], "n": t["n"]},
                                   "top24": {"pct": t24["pct"], "z": t24["z"], "n": t24["n"]}, "path": v["path"],
                                   "summary": f"{name}: {WS.cell(c)}, {c['won']}/{c['of']}, 2026 z {s26[1]:+.1f}, top 24 {WS.cell(t24)}, path {v['path'] or 'none'}"})
    return v


HEAD = ("| Change | Pooled | Won/tied | 2021 .. 2026 (%) | 2026 | Targeted | Top 24 | Top 24, 2026 | Top 24 above the number | MAE | Path | Expected realised |\n"
        "|---|---|---|---|---|---|---|---|---|---|---|---|")

if __name__ == "__main__":
    args = [x for x in sys.argv[1:] if x != "--record"]
    rec = "--record" in sys.argv
    A = dict(np.load(Path(args[0]) / "frame.npz", allow_pickle=True))
    cl = np.array([f"{s}-{w}-{t}" for s, w, t in zip(A["season"], A["week"], A["team"])])

    def on_frame(z, names):
        ix = {k: i for i, k in enumerate(z["key"])}
        j = np.array([ix.get(k, -1) for k in A["key"]])
        return {n: np.where(j >= 0, z[n][j], np.nan) for n in names}

    zl, zb = np.load(args[1], allow_pickle=True), np.load(args[2], allow_pickle=True)
    L = on_frame(zl, [n for n in zl.files if n not in ("key", "top")])
    B = on_frame(zb, [n for n in zb.files if n not in ("key", "y", "season", "week", "cluster", "heavy", "base_top")])
    heavy = np.nan_to_num(on_frame({"key": zb["key"], "heavy": zb["heavy"].astype(float)}, ["heavy"])["heavy"]) > 0
    print(f"frame rows {len(A['y'])}; L2 control on {int((~np.isnan(L['control'])).sum())}, Base control on {int((~np.isnan(B['control'])).sum())}; "
          f"Base control walked twice, max |difference| {float(np.nanmax(np.abs(zb['control'] - zb['control2']))):.1e}; heavy red-zone users {int(heavy.sum())}")
    print(f"Base control MAE on the frame {np.nanmean(np.abs(B['control'] - A['y'])):.4f} (the walk-forward file's champion {np.abs(A['champ'] - A['y']).mean():.4f}); "
          f"L2 control {np.nanmean(np.abs(L['control'] - A['y'])):.4f} (weekly member {np.abs(A['l2'] - A['y']).mean():.4f})")
    served = A["served"]
    top = G.rank_in_week(A, served) <= 24
    wt = np.where(A["rank_served"], 0.425, 0.5) * (1 - A["lw"])      # L2's weight in the served number
    lw = np.where(np.isnan(A["champ"]), 0.0, A["lw"])                 # the Base number's weight (the leans)
    print(f"mean weight in the served number: L2 {wt.mean():.3f}, Base {lw.mean():.3f} (rows with any lean {int((lw > 0).sum())})")
    res = []

    def sv(dl=None, db=None):
        ok = np.ones(len(served), bool)
        new = served.copy()
        if dl is not None:
            ok &= ~np.isnan(dl); new = new + wt * np.nan_to_num(dl)
        if db is not None:
            ok &= ~np.isnan(db); new = new + lw * np.nan_to_num(db)
        return np.where(ok, served, np.nan), np.where(ok, np.maximum(new, 0.0), np.nan)

    print("\n## Test 1: starters weighted in the fit\n\n" + HEAD)
    for n in ("w2", "w1.5", "w3"):
        a, b = sv(dl=L["l2_" + n] - L["control"])
        line(f"l2_{n}: served", A, a, b, cl, top, C.W_IDEA, "l2_" + n, SOUND_W, rec, res)
        line(f"  l2_{n}: the member alone", A, L["control"], L["l2_" + n], cl, top, C.W_IDEA, "l2_" + n, SOUND_W, False, res)
    for n in ("w2", "w1.5", "w3"):
        line(f"base_{n}: Base number", A, B["control"], B["base_" + n], cl, top, C.W_IDEA, "base_" + n, SOUND_W, rec, res)
        a, b = sv(db=B["base_" + n] - B["control"])
        line(f"  base_{n}: served", A, a, b, cl, top, C.W_IDEA, "base_" + n, SOUND_W, False, res)
    a, b = sv(dl=L["l2_w2"] - L["control"], db=B["base_w2"] - B["control"])
    line("both_w2: served", A, a, b, cl, top, C.W_IDEA, "both_w2", SOUND_W, rec, res)

    print("\n## Test 2: the Base WR model without rz and gl (targeted = heavy red-zone users)\n\n" + HEAD)
    for n in ("drop_rz_gl", "drop_rz", "drop_gl"):
        line(f"{n}: Base number", A, B["control"], B[n], cl, heavy, C.RZ_IDEA, n, SOUND_RZ, rec, res)
        a, b = sv(db=B[n] - B["control"])
        line(f"  {n}: served", A, a, b, cl, heavy, C.RZ_IDEA, n, SOUND_RZ, False, res)
        line(f"  {n}: served, rows with a lean", A, np.where(lw > 0, a, np.nan), np.where(lw > 0, b, np.nan), cl, heavy, C.RZ_IDEA, n, SOUND_RZ, False, res)

    print("\n## Pick-right (higher number scored more; before -> after, z clustered by week, pairs)\n\n"
          "| Change | Top 24, every pair | Top 36, every pair | Top 36, within 3 points | All WRs, within 3 points | 2026: top 24 | 2026: top 36 within 3 |\n|---|---|---|---|---|---|---|")
    for name, a, b in res:
        if "rows with a lean" in name:
            continue
        ok = ~np.isnan(a) & ~np.isnan(b)
        Ak = {n: v[ok] for n, v in A.items()}
        p = pick_cells(Ak, a[ok], b[ok])
        q = pick_cells(Ak, a[ok], b[ok], 2026)
        print(f"| {name} | {p[0]} | {p[1]} | {p[2]} | {p[3]} | {q[0]} | {q[2]} |", flush=True)
