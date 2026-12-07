"""League points history in the Blend model: the refits scored against main's served number (offline; numpy).
reports/research_league_points.md.

    .cache/venv/bin/python scripts/dev/lpts/evaluate.py POS [VARIANT ...]

Base = main's served number: WR/TE blendfix2's rebuilt walk-forward (mat2/wf2 through final_eval.served, equal to
final_<POS>.npy: checked), RB the stored series leaned (common2 lean_series), as healthy/evaluate.py. A candidate is
the unleaned number + the recipe's member weights x (variant - base) on the same block refits (eval2.weights: WR L2
0.5 / M1 0.5; TE 0.25 each with a weekly scrape, else 1/3; RB the context stack's per-row weights), then served.
Each variant is scored twice: L2 only (M1 as base) and L2 + M1 (M1's change averaged over the three seeds).
Targeted rows: returners (20+ return yards a game this season before the row), their starters (top 24 WR / 12 RB/TE
by base or candidate), bonus-heavy (0.25+ 40-yard plays a game this season or last).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "dev" / "blendfix2"))
sys.path.insert(0, str(HERE))

import common2 as C  # noqa: E402
import lpts_common as L  # noqa: E402
from refit import BASE, SCRATCH, SEEDS  # noqa: E402


def base(pos):
    import train_blend as TB
    I0, M0, S0 = C.load(pos)
    if pos == "RB":
        return I0, M0, S0, np.asarray(S0["ship"], float), np.asarray(S0["shipL"], float)
    from final_eval import served
    I = TB.Inputs(pos, root=C.OUT / f"mat2_{pos}", wf_dir=C.OUT / "wf2")
    raw = np.asarray(TB.stored_numbers(I)["ship"], float)
    sv = served(pos, raw, S0["champ"], I.M, I)
    ref = np.load(C.OUT / f"final_{pos}.npy")
    assert np.allclose(np.nan_to_num(sv, nan=-9), np.nan_to_num(ref, nan=-9), atol=1e-9), "control differs"
    return I0, M0, S0, raw, sv


def serve(pos, p, S0, M):
    if pos == "RB":
        return C.lean_series(pos, p, S0["champ"], S0["implied"])
    from final_eval import served
    return served(pos, p, S0["champ"], M, None)


def event_subsets(M):
    out = {"QB change": C.affected(M, "qb_change")}
    for name, col in (("a key teammate out", "a_mate_key_out"), ("returners (om_back)", "om_back"),
                      ("a new team", "a_ros_team_chg")):
        if col in M.ci:
            out[name] = np.nan_to_num(C.col(M, col)) > 0
    return out


def control_check_k3():
    f = SCRATCH / "refit_WR_K3_control_2026.npz"
    if not f.exists():
        return "K3 control not run"
    x = np.load(f)["L2"]
    kb = np.load(C.OUT.parent / "wrwhy" / "refit_WR_K3_talfree.npz")["L2"]
    m = ~np.isnan(x)
    return f"K3 control (2026 blocks, {int(m.sum())} rows): max |L2 diff| {float(np.max(np.abs(x[m] - kb[m]))):.2e}"


def control_check(pos):
    """LC_control (2026 blocks, seed 1) against blendfix2's base refits: identical rows and fits."""
    f = SCRATCH / f"refit_{pos}_LC_control_2026.npz"
    if not f.exists():
        return "control not run"
    x = np.load(f)
    b2 = np.load(C.OUT / f"refit_{pos}_{BASE[pos][0]}.npz")["L2"]
    b1 = np.load(C.OUT / f"refit_{pos}_base.npz")["M1_s1"]
    m = ~np.isnan(x["L2"])
    d2 = float(np.max(np.abs(x["L2"][m] - b2[m])))
    d1 = float(np.max(np.abs(x["M1_s1"][m] - b1[m])))
    return f"control (2026 blocks, {int(m.sum())} rows): max |L2 diff| {d2:.2e}, max |M1 seed-1 diff| {d1:.2e}"


def main(pos, names, champ=None):
    """champ: a Base variant (base_exp.py) whose change is also carried through the champion lean (lean_channel)."""
    import eval2
    I, M, S0, raw, sv = base(pos)
    k3 = any(n.startswith("K3_") for n in names)
    if k3:
        # WR on main's current L2 penalties: the base is main's served number moved by 0.5 x (K3 L2 - combo L2) on
        # the same refits (wrwhy K3_talfree), and every K3 variant is measured against that
        kb = np.load(C.OUT.parent / "wrwhy" / "refit_WR_K3_talfree.npz")["L2"]
        b2c = np.load(C.OUT / f"refit_{pos}_{BASE[pos][0]}.npz")["L2"]
        raw = np.maximum(raw + 0.5 * np.nan_to_num(kb - b2c), 0.0)
        sv = serve(pos, raw, S0, M)
    Sc = S0
    if champ:
        import lean_channel as LC
        d, _, _ = LC.base_delta(pos, champ, M)
        Sc = dict(S0, champ=np.asarray(S0["champ"], float) + d)
        print(f"<!-- champion lean: + Base {champ} -->")
    k = C.base_mask(M, S0) & ~np.isnan(sv)
    wl2, wm1 = eval2.weights(I, pos)
    b2 = np.load(C.OUT / f"refit_{pos}_{BASE[pos][0]}.npz")["L2"]
    if k3:
        b2 = kb
    bm = np.load(C.OUT / f"refit_{pos}_base.npz")
    ret = L.ret_yards_s(M) >= 20
    bonus = L.bonus_plays(M) >= 0.25
    print(f"### {pos}: league points history vs main's served number, rows {int(k.sum())}; returners "
          f"{int((k & ret).sum())}, bonus-heavy {int((k & bonus).sum())}\n\n<!-- {control_check(pos)}; {control_check_k3() if k3 else ''} -->\n")
    print("| Form | Pooled | W/T | 2021 .. 2026 % | 2026 | Returners 20+ yd/g | Returner starters | Bonus-heavy | "
          "Bonus-heavy starters | Top 12 | Top 24 | 2-SE | Sound |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    series = {}
    for n in names:
        f = SCRATCH / f"refit_{pos}_{n}.npz"
        if not f.exists():
            print(f"| {n} | not run yet |")
            continue
        v = dict(np.load(f))
        if n.startswith("K3_"):   # L2 only: M1 is unaffected by L2's penalties, so it comes from the non-K3 run
            m1f = SCRATCH / f"refit_{pos}_{n[3:]}.npz"
            if m1f.exists():
                v.update({kk: vv for kk, vv in np.load(m1f).items() if kk.startswith("M1_")})
            else:
                v.update({f"M1_s{sd}": bm[f"M1_s{sd}"] for sd in SEEDS})
        dl2 = np.nan_to_num(v["L2"] - b2)
        dm1 = np.mean([np.nan_to_num(v[f"M1_s{sd}"] - bm[f"M1_s{sd}"]) for sd in SEEDS], axis=0)
        tag = f" + champ {champ}" if champ else ""
        series[f"{n} (L2 only){tag}"] = serve(pos, np.maximum(raw + wl2 * dl2, 0.0), Sc, M)
        series[f"{n} (L2 + M1){tag}"] = serve(pos, np.maximum(raw + wl2 * dl2 + wm1 * dm1, 0.0), Sc, M)
    res = {}
    for n, cs in series.items():
        ra = C.evaluate(M, pos, sv, cs, k, ret)
        rb = C.evaluate(M, pos, sv, cs, k, bonus)
        f = ra["pooled"]
        s26 = f["seasons"].get(2026, {})
        seas = " ".join(f"{100 * d['pct']:+.2f}" for d in f["seasons"].values())
        z = lambda r: (r.get("z") or 0.0) if r.get("n") else 0.0  # noqa: E731
        sound = (f.get("z") is not None and f["z"] >= -1 and (s26.get("z") or 0) >= -1
                 and min(z(ra["targeted"]), z(rb["targeted"])) >= -1)
        res[n] = {"ret": ra, "bonus": rb, "sound": sound}
        print(f"| {n} | {C.fmt(f)} | {f['won_or_tied']}/6 | {seas} | {100 * s26.get('pct', 0):+.2f}% "
              f"(z {s26.get('z') or 0:+.1f}) | {C.fmt(ra['targeted'])} | {C.fmt(ra['targeted_st'])} | "
              f"{C.fmt(rb['targeted'])} | {C.fmt(rb['targeted_st'])} | {C.fmt(ra['top12'])} | {C.fmt(ra['top24'])} | "
              f"{'pass' if ra['two_se'] else 'fail'} | {'pass' if sound else 'fail'} |")
    ev = event_subsets(M)
    print("\n| Form | " + " | ".join(ev) + " | rows moved > 0.5 |\n|---|" + "---|" * (len(ev) + 1))
    for n, cs in series.items():
        cells = [C.fmt(C.cmp(M, sv, cs, k & m)) + f" (n {int((k & m).sum())})" for m in ev.values()]
        print(f"| {n} | " + " | ".join(cells) + f" | {int((k & (np.abs(cs - sv) > 0.5)).sum())} |")
    # bias on returners: median actual - served, by return yards a game (as returns_gap.py)
    r = L.ret_yards_s(M)
    print("\n| Form | " + " | ".join(f"median miss, return yd/g {lab}" for lab in ("none", "under 20", "20–40", "40+"))
          + " |\n|---|---|---|---|---|")
    for n, cs in {"main (served)": sv, **series}.items():
        cells = []
        for lo, hi in ((0, 0.01), (0.01, 20), (20, 40), (40, 1e9)):
            m = k & (r >= lo) & (r < hi)
            cells.append(f"{np.median(M.y[m] - cs[m]):+.2f} (n {int(m.sum())})" if m.any() else "–")
        print(f"| {n} | " + " | ".join(cells) + " |")
    for n, cs in series.items():
        np.save(SCRATCH / f"cand_{pos}_{n.split()[0]}_{'l2' if 'only' in n else 'both'}{'_ch' if champ else ''}.npy", cs)
    return res


if __name__ == "__main__":
    ch = next((a.split("=", 1)[1] for a in sys.argv[2:] if a.startswith("--champ=")), None)
    nm = [a for a in sys.argv[2:] if not a.startswith("--")]
    main(sys.argv[1], nm or ["LA_swap", "LB_add"], ch)
