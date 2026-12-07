"""wrwhy: the registered candidates scored against main's served WR number (offline; numpy).

    .cache/venv/bin/python scripts/dev/wrwhy/evaluate.py [K1_qbfree ...]     # default: every registered form

Base: main's served number on the rebuilt walk-forward history (blendfix2 final: wf2 + mat2_WR, served by
blendfix2 final_eval.served, i.e. blend_model.lean_weight_for). The control re-serves the unleaned number and must
equal .cache/blend/fix2/final_WR.npy (checked) and score exactly 0.
  In-model forms (K1-K6): unleaned + 0.5 x (variant L2 - K0 L2) on the same block refits, then served.
  K7 tal_lean, K8 qb_lean: leans on main's number (registry in the report).
Targeted rows: |served - own_model| >= 1.5. Starters: each week's top 24 by base or candidate (common2.evaluate).
"""
from __future__ import annotations

import sys

import numpy as np

import common as W
import common2 as C
from refit import VARIANTS

QB_LOW = -0.022
DIS = 1.5


def base():
    import train_blend as TB
    from final_eval import served
    I0, M0, S0 = C.load("WR")
    I = TB.Inputs("WR", root=C.OUT / "mat2_WR", wf_dir=C.OUT / "wf2")
    raw = np.asarray(TB.stored_numbers(I)["ship"], float)
    sv = served("WR", raw, S0["champ"], I.M, I)
    ref = np.load(C.OUT / "final_WR.npy")
    assert np.allclose(np.nan_to_num(sv, nan=-9), np.nan_to_num(ref, nan=-9), atol=1e-9), "control differs"
    return I.M, M0, S0, raw, sv


def lean_rows(sv, champ, mask, w):
    out = sv.copy()
    out[mask] = (1 - w) * sv[mask] + w * champ[mask]
    return np.maximum(out, 0)


def main(names):
    from final_eval import served
    import blend_model as BM
    M, M0, S0, raw, sv = base()
    ch = S0["champ"]
    k = C.base_mask(M0, S0) & ~np.isnan(sv)
    D = np.abs(sv - ch) >= DIS
    qg = C.col(M0, "qb_good")
    cp = C.col(M0, "p_fantasy_points_ppr_c")
    st = C.top_n(M0, sv, 24, k)
    extra = {"low-QB starters": k & st & (qg < QB_LOW),
             "career 2+ above season, starters": k & st & ((cp - C.col(M0, "om_ppg")) >= 2)}
    print(f"### WR: registered forms vs main's served number, rows {int(k.sum())}, disagreement rows "
          f"{int((k & D).sum())}\n")
    print(C.HEADER.replace("Affected", "Disagreement"))
    res = C.evaluate(M0, "WR", sv, sv, k, D)
    print(C.row("control (main vs main)", res))
    cands = {}
    k0 = W.SCRATCH / "refit_WR_K0_control.npz"
    if k0.exists():
        b0 = np.load(k0)["L2"]
        ref = np.load(C.OUT / "refit_WR_combo_WR.npz")["L2"]
        same = np.allclose(np.nan_to_num(b0, nan=-9), np.nan_to_num(ref, nan=-9), atol=1e-9)
        print(f"\n<!-- K0 control refit equals blendfix2 combo_WR: {same}; max diff "
              f"{np.nanmax(np.abs(b0 - ref)):.2e} -->\n")
        for n in [v for v in VARIANTS if v != "K0_control" and v in names]:
            f = W.SCRATCH / f"refit_WR_{n}.npz"
            if not f.exists():
                print(f"| {n} | not run yet |")
                continue
            d = np.nan_to_num(np.load(f)["L2"] - b0)
            cands[n] = served("WR", np.maximum(raw + 0.5 * d, 0.0), ch, M, None)
    if "K7_tal_lean" in names:
        side = np.sign(ch - sv) == np.sign(cp - sv)
        cands["K7_tal_lean"] = lean_rows(sv, ch, D & side & ~np.isnan(cp), 0.5)
    if "K8_qb_lean" in names:
        out = sv.copy()
        imp = S0["implied"]
        for i in np.where((qg < QB_LOW) & ~np.isnan(raw) & ~np.isnan(ch))[0]:
            w = max(BM.lean_weight(None if np.isnan(imp[i]) else float(imp[i]), "WR"), 0.5)
            out[i] = BM.lean(float(raw[i]), None, float(ch[i]), None, w)[0]
        cands["K8_qb_lean"] = out
    tabs = {}
    for n, c in cands.items():
        r = C.evaluate(M0, "WR", sv, c, k, D)
        tabs[n] = r
        print(C.row(n, r))
    print("\n| Form | " + " | ".join(extra) + " | mean move, disagreement rows | rows moved > 0.5 |\n|---|---|---|---|---|")
    for n, c in cands.items():
        cells = [C.fmt(C.cmp(M0, sv, c, m)) + f" (n {int(m.sum())})" for m in extra.values()]
        mv = np.abs(c - sv)
        print(f"| {n} | " + " | ".join(cells) + f" | {np.nanmean((c - sv)[k & D]):+.3f} | {int((k & (mv > 0.5)).sum())} |")
    for n, c in cands.items():
        np.save(W.SCRATCH / f"cand_WR_{n}.npy", c)


if __name__ == "__main__":
    main(sys.argv[1:] or [v for v in VARIANTS if v != "K0_control"] + ["K7_tal_lean", "K8_qb_lean"])
