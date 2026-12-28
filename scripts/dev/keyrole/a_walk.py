"""Key role, group A, the own_model constants (F1 on the Base number; F4 proxy for TREND.usage). Research only.

    python3 scripts/dev/keyrole/a_walk.py base            # control walk RB, WR, TE (once)
    python3 scripts/dev/keyrole/a_walk.py vars [FAM...]   # variants, 3 at a time (Stage 11's machinery, unchanged)
    python3 scripts/dev/keyrole/a_walk.py score [--record]

A variant is own_model with one module attribute changed in memory (scripts/dev/stage11/run.py refields): every om_*
field re-made, Base refitted each week on earlier weeks. own_model.py is not edited. Writes .cache/research/keyrole/.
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
import pairwise  # noqa: E402
import run as S  # noqa: E402

G = A.GRID
POS3 = ("RB", "WR", "TE")
TOPN = {"RB": 24, "WR": 36, "TE": 12}
_K0 = OM.kalman


def _kal(v):
    def k(vals, prior, var0, r, ratio, seasons=None, adaptive=False):
        return _K0(vals, prior, var0, r, v if ratio == 0.02 else ratio, seasons, adaptive)
    return k


FAMS = {   # family -> (idea, positions judged, {value: (variant name, settings)})
    "KALR": ("key_role.own_model.KAL_RATIOS", ("RB",), {v: (f"KALR={v:g}", {"kalman": _kal(v)}) for v in G["own_model.KAL_RATIOS"]["grid"]}),
    "KALS": ("key_role.own_model.KAL_SEASON", ("RB", "WR"), {v: (f"KALS={v:g}", {"KAL_SEASON": v}) for v in G["own_model.KAL_SEASON"]["grid"]}),
    "OBSV": ("key_role.own_model.OBS_VAR", POS3, {v: (f"OBSV x{v:g}", {"OBS_VAR": S.scale(OM.OBS_VAR, v)}) for v in G["own_model.OBS_VAR"]["grid_scale"]}),
    "TPASS": ("key_role.own_model.TREND.pass_rate", ("WR",), {v: (f"TPASS={v:g}", {"TREND": {**OM.TREND, "pass_rate": v}}) for v in G["own_model.TREND.pass_rate"]["grid"]}),
    "TFORM": ("key_role.own_model.TREND.form", ("WR",), {v: (f"TFORM={v:g}", {"TREND": {**OM.TREND, "form": v}}) for v in G["own_model.TREND.form"]["grid"]}),
}
TODAY = {"KALR": 0.02, "KALS": 4.0, "OBSV": 1.0, "TPASS": 0.05, "TFORM": 0.30}
for _f, (_i, _p, _vs) in FAMS.items():
    for _v, (_n, _st) in _vs.items():
        S.VARIANTS[_n] = (_f, _st)       # today's value is walked too: it must reproduce the control exactly
TU = G["own_model.TREND.usage"]


def tu_one(i):
    """TREND.usage proxy at grid index i (each position at its own grid's i-th value): Base + two added inputs."""
    R = S._R
    step, pos = R.cols.col("om_b_step"), R.D.pos
    cut = np.full(R.D.n, np.inf)
    for p in POS3:
        cut[pos == p] = TU["grid"][p][i]
    flag = (np.nan_to_num(step, nan=0.0) >= cut).astype(float)
    cols = S.E.Cols.__new__(S.E.Cols)
    cols.D, cols.clean, cols.cache = R.cols.D, R.cols.clean, dict(R.cols.cache)
    cols.cache.update({"kr_tu": flag, "kr_tu_x": flag * np.nan_to_num(step, nan=0.0)})
    got = S.E.walk(R.D, cols, lambda p: OM.FEATURES[p] + ["kr_tu", "kr_tu_x"], positions=POS3)
    np.save(S.OUT / f"pred_TU_{i}.npy", got)
    np.save(S.OUT / f"flag_TU_{i}.npy", flag)
    print(f"TU {i}: proxy walked", flush=True)
    return i


def vars_(fams):
    S._R = S.Ctx()
    names = [n for f in fams if f in FAMS for n, _ in FAMS[f][2].values() if not (S.OUT / f"pred_{S.fname(n)}.npy").exists()]
    tus = [i for i in range(len(TU["grid"]["RB"])) if not (S.OUT / f"pred_TU_{i}.npy").exists()] if "TU" in fams else []
    print("walks:", names, tus, flush=True)
    with mp.get_context("fork").Pool(int(os.environ.get("PROCS", "3"))) as pool:
        for _ in pool.imap_unordered(S.one, names):
            pass
        for _ in pool.imap_unordered(tu_one, tus):
            pass


def pick_right(D, base, pred, pos, picks_rows):
    """Close-pair pick-right change: the control's top N of the position each week, pairs with both control numbers
    within 3 points; hit by each number's own ordering (an equal pair = half); paired per pair, clustered by week."""
    out, d, cl = {}, [], []
    hc = hv = n = 0
    per = {}
    m = D.graded & (D.pos == pos) & ~np.isnan(base) & ~np.isnan(pred) & picks_rows
    for s in A.SEASONS:
        sc = sv = sn = 0
        for w in np.unique(D.week[m & (D.season == s)]):
            idx = np.where(m & (D.season == s) & (D.week == w))[0]
            idx = idx[np.argsort(-base[idx], kind="stable")][:TOPN[pos]]
            for a in range(len(idx)):
                for b in range(a + 1, len(idx)):
                    i, j = idx[a], idx[b]
                    if abs(base[i] - base[j]) > pairwise.CLOSE or base[i] == base[j]:
                        continue
                    h0 = pairwise.hit(base[i], base[j], D.actual[i], D.actual[j])
                    h1 = pairwise.hit(pred[i], pred[j], D.actual[i], D.actual[j])
                    h1 = 0.5 if h1 is None else h1
                    d.append(h1 - h0)
                    cl.append(s * 100 + int(w))
                    sc, sv, sn = sc + h0, sv + h1, sn + 1
        per[s] = {"pairs": sn, "control": round(sc / sn, 4) if sn else None, "path": round(sv / sn, 4) if sn else None}
        hc, hv, n = hc + sc, hv + sv, n + sn
    p = A.paired(np.zeros(len(d)), -np.array(d), np.array(cl)) if d else {"n": 0}
    return {"pairs": n, "control": round(hc / n, 4) if n else None, "path": round(hv / n, 4) if n else None,
            "change": p.get("gain"), "se": p.get("se"), "z": p.get("z"), "seasons": per}


def score(record=False):
    S._R = R = S.Ctx()
    D, base = R.D, np.load(S.OUT / "base.npy")
    res = {}
    for fam, (idea, positions, vs) in FAMS.items():
        today = TODAY[fam]
        preds = {v: np.load(S.OUT / f"pred_{S.fname(n)}.npy") for v, (n, _) in vs.items()}
        moved = {v: json.loads((S.OUT / f"moved_{S.fname(n)}.json").read_text()) for v, (n, _) in vs.items()}
        ctl_diff = float(np.nanmax(np.abs(preds[today] - base)))
        res[fam] = {"idea": idea, "control_max_abs_diff": ctl_diff,
                    "moved_inputs": {str(v): {p: moved[v][p]["inputs"] for p in POS3} for v in vs}}
        res[fam]["largest_number_move"] = float(max(np.nanmax(np.abs(preds[v] - base)) for v in vs))
        if res[fam]["largest_number_move"] < 1e-6:
            res[fam]["outcome"] = ("MOOT: no Base number moves at any grid value (largest move "
                                   f"{res[fam]['largest_number_move']:.1e} points; fields differ by rounding only)")
            res[fam]["fields_moved"] = {str(v): {p: moved[v][p]["fields"] for p in POS3} for v in vs}
            if record:
                A.record(idea, "nested_pick", res[fam])
            continue
        for pos in positions:
            m = D.graded & (D.pos == pos) & np.isin(D.season, A.SEASONS) & ~np.isnan(base)
            for v in vs:
                m &= ~np.isnan(preds[v])
            loss = {v: np.abs(preds[v][m] - D.actual[m]) for v in vs}
            mv = {v: np.abs(preds[v][m] - base[m]) >= 0.05 for v in vs}
            full = {}

            def extra(picks, path, pos=pos, m=m, preds=preds, full=full):
                pr = base.copy()
                for Y, v in picks.items():
                    k = D.season == Y
                    pr[k] = preds[v][k]
                full["pr"] = pick_right(D, base, pr, pos, m)
                return {"pick_right": full["pr"]}
            r = A.nested(loss, D.season[m], D.cluster[m], today, moved=mv, extra=extra,
                         sound="a measured setting of an input the Base model already reads")
            r["pick_right_ok"] = (r["pick_right"].get("z") is None) or r["pick_right"]["z"] >= -1.0
            r["passes"] = bool(r["adopt"] and r["pick_right_ok"])
            res[fam][pos] = r
        if record:
            A.record(idea, "nested_pick", {k: (_slim(v) if isinstance(v, dict) and "picks" in v else v) for k, v in res[fam].items()})
    # TREND.usage proxy (F4)
    if (S.OUT / "pred_TU_0.npy").exists():
        i0 = {p: TU["grid"][p].index(TU["today"][p]) for p in POS3}
        P_ = [np.load(S.OUT / f"pred_TU_{i}.npy") for i in range(len(TU["grid"]["RB"]))]
        F_ = [np.load(S.OUT / f"flag_TU_{i}.npy") for i in range(len(P_))]
        res["TU"] = {"idea": "key_role.own_model.TREND.usage", "family": "F4 proxy"}
        for pos in POS3:
            m = D.graded & (D.pos == pos) & np.isin(D.season, A.SEASONS)
            for p in P_:
                m &= ~np.isnan(p)
            g = TU["grid"][pos]
            loss = {g[i]: np.abs(P_[i][m] - D.actual[m]) for i in range(len(g))}
            mv = {g[i]: F_[i][m] != F_[i0[pos]][m] for i in range(len(g))}
            r = A.nested(loss, D.season[m], D.cluster[m], TU["today"][pos], moved=mv, sound="proxy")
            b = A.paired(np.abs(base[m] - D.actual[m]), loss[TU["today"][pos]], D.cluster[m])
            r["proxy_vs_base_at_today"] = b
            res["TU"][pos] = r
        if record:
            A.record("key_role.own_model.TREND.usage", "nested_pick", {k: (_slim(v) if isinstance(v, dict) and "picks" in v else v) for k, v in res["TU"].items()})
    A.save("a_walk_result.json", res)
    for fam, r in res.items():
        for pos in POS3:
            if pos in r:
                x = r[pos]
                pr = x.get("pick_right") or {}
                print(f"{fam} {pos}: picks {x['picks']} 2027 {x['value_2027']} | pooled {x['pooled'].get('pct')} z {x['pooled'].get('z')} "
                      f"| targeted n {x['targeted'].get('n')} z {x['targeted'].get('z')} | pick-right {pr.get('control')}->{pr.get('path')} z {pr.get('z')} "
                      f"| {x['verdict']} ({x['path']}) | opt {x['pooled_optimum']} {x['optimum_interval_90']} plateau {x['plateau_centre']}")
                print("   curve pct:", {v: c["pct"] for v, c in x["curve"].items()})
                print("   seasons:", {Y: (d.get("pct"), d.get("z")) for Y, d in x["per_season"].items()})
        if "outcome" in r:
            print(fam, r["outcome"], r.get("fields_moved"), "control diff", r["control_max_abs_diff"])
        elif "control_max_abs_diff" in r:
            print(fam, "control max abs diff", r["control_max_abs_diff"])


def _slim(x):
    return {k: v for k, v in x.items() if k != "curve_seasons"}


def joint(record=False):
    """key_role.joint_A, the Base block: the own_model constants whose own primary passed with a new value (KALR at
    RB, TFORM at WR), each at its season's nested pick, together. Base is one model per position and each constant
    moves one position's inputs only, so the joint walk is the two paths side by side (no refit needed)."""
    S._R = R = S.Ctx()
    D, base = R.D, np.load(S.OUT / "base.npy")
    res = json.loads((A.OUT / "a_walk_result.json").read_text())
    pred = base.copy()
    for fam, pos in (("KALR", "RB"), ("TFORM", "WR")):
        for Y, v in res[fam][pos]["picks"].items():
            k = (D.season == int(Y)) & (D.pos == pos)
            pred[k] = np.load(S.OUT / f"pred_{S.fname(FAMS[fam][2][float(v)][0])}.npy")[k]
    m = D.graded & np.isin(D.pos, ("RB", "WR")) & np.isin(D.season, A.SEASONS) & ~np.isnan(base) & ~np.isnan(pred)
    la, lb = np.abs(base - D.actual), np.abs(pred - D.actual)
    per = {Y: A.paired(la[m & (D.season == Y)], lb[m & (D.season == Y)], D.cluster[m & (D.season == Y)]) for Y in A.SEASONS}
    t = m & (np.abs(pred - base) >= 0.05)
    sub = A.paired(la[t], lb[t], D.cluster[t])
    v = A.P.verdict(per, subset=sub, sound="measured settings of inputs the Base model already reads")
    pr = {p: pick_right(D, base, pred, p, m) for p in ("RB", "WR")}
    ok = bool(v["adopt"] and all((pr[p].get("z") is None or pr[p]["z"] >= -1.0) for p in pr))
    out = {"block": "Base number (RB: KAL ratio; WR: TREND.form)", "per_season": per, "pooled": v.get("pooled"), "targeted": sub,
           "verdict": v.get("verdict"), "path": v.get("path"), "guard": v.get("guard"), "pick_right": pr, "passes": ok}
    A.save("a_joint_base.json", out)
    print("joint base:", v.get("pooled"), "targeted", sub.get("n"), sub.get("z"), v.get("verdict"), v.get("path"),
          {p: (pr[p]["control"], pr[p]["path"], pr[p]["z"]) for p in pr}, "passes", ok)
    print("  seasons", {Y: (d.get("pct"), d.get("z")) for Y, d in per.items()})
    if record:
        rj = json.loads((A.OUT / "a_joint_returns.json").read_text())
        A.record("key_role.joint_A", "joint_nested_served", {"base_block": out, "returns_block": rj,
                 "passes": bool(ok and rj["cells"]["ALL"]["passes"]),
                 "note": "two blocks on two numbers: returns.LEAD/INFLATED move only the later-weeks share factor, the own_model "
                         "constants only the Base number; no row is in both"})


if __name__ == "__main__":
    S.OUT.mkdir(parents=True, exist_ok=True)
    cmd = sys.argv[1]
    if cmd == "base":
        S._R = S.Ctx()
        np.save(S.OUT / "base.npy", S.E.walk(S._R.D, S._R.cols, lambda p: OM.FEATURES[p], positions=POS3))
        print("control walked")
    elif cmd == "vars":
        vars_(sys.argv[2:] or list(FAMS) + ["TU"])
    elif cmd == "joint":
        joint("--record" in sys.argv)
    else:
        score("--record" in sys.argv)
