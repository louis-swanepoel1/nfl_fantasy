"""wrwhy full check of K3 (WR long-view columns at lambda/100 in L2), offline; numpy.
reports/research_mcconkey_douglas.md, "Full check".

    .cache/venv/bin/python scripts/dev/wrwhy/full_check.py [CAND_WF_DIR] [CONTROL_WF_DIR]

Rows rebuilt from scratch: the WR walk-forward file rebuilt by scripts/dev/blendfix/rebuild_wf.py on blendfix2's
matrix (mat2_WR) with the K3 penalties (default .cache/blend/wrwhy/wf_k3), every week's export fitted as the weekly
job does (L2 weekly, M1 at its refit weeks), served as the live build serves it (blendfix2 final_eval.served:
blend_model.lean_weight_for). Base: main's served number (the bt store's wf/WR.json.gz at 868ff03, which is
.cache/blend/fix2/wf2; re-served it equals final_WR.npy, checked). Control: main's design rebuilt the same way
(rebuild_control.py, default .cache/blend/wrwhy/wf_k0) must equal the base exactly. Identical rows, paired, SE by
team-game (score.compare). Also: event subsets (own_views list), the player-season view, against the champion.
"""
from __future__ import annotations

import sys

import numpy as np

import common as W
import common2 as C

DIS = 1.5
QB_LOW = -0.022


def served_from(wf, M0, S0):
    import train_blend as TB
    from final_eval import served
    I = TB.Inputs("WR", root=C.OUT / "mat2_WR", wf_dir=wf)
    S = TB.stored_numbers(I)
    raw = np.asarray(S["ship"], float)
    return raw, served("WR", raw, S0["champ"], I.M, I), {k: np.asarray(v, float) for k, v in S.items()}


def main(cand_wf=None, ctrl_wf=None):
    import blend_model as BM
    cand_wf = cand_wf or W.SCRATCH / "wf_k3"
    ctrl_wf = ctrl_wf or W.SCRATCH / "wf_k0"
    I0, M0, S0 = C.load("WR")
    # the base: main's file, read under main's penalty design (its tag predates the penalty tag)
    keep = dict(BM.L2_PENALTY["WR"])
    BM.L2_PENALTY["WR"] = dict(BM.L2_PENALTY_UNTAGGED["WR"])
    try:
        raw0, sv, S_b = served_from(C.OUT / "wf2", M0, S0)
        _, ctl, S_c = served_from(ctrl_wf, M0, S0)
    finally:
        BM.L2_PENALTY["WR"] = keep
    ref = np.load(C.OUT / "final_WR.npy")
    nan = lambda a: np.nan_to_num(a, nan=-9)  # noqa: E731
    assert np.allclose(nan(sv), nan(ref), atol=1e-9), "base re-serve differs from final_WR.npy"
    raw, new, S_k = served_from(cand_wf, M0, S0)
    ch = S0["champ"]
    k = C.base_mask(M0, S0) & ~np.isnan(sv) & ~np.isnan(new) & ~np.isnan(ctl)
    D = np.abs(sv - ch) >= DIS
    out = [f"### WR full check: K3 rebuilt from scratch vs main's served number, rows {int(k.sum())}, "
           f"disagreement rows {int((k & D).sum())}\n"]
    out.append(f"Control rebuild vs main: max |served difference| {np.nanmax(np.abs(ctl - sv)[k]):.2e}; "
               f"rows differing {int((np.abs(ctl - sv) > 1e-9)[k].sum())}. M1 series, K3 vs control: max diff "
               f"{np.nanmax(np.abs(S_k['M1'] - S_c['M1'])):.2e}.\n")
    out.append(C.HEADER.replace("Affected", "Disagreement"))
    out.append(C.row("control (main's design rebuilt) vs main", C.evaluate(M0, "WR", sv, ctl, k, D)))
    rk = C.evaluate(M0, "WR", sv, new, k, D)
    out.append(C.row("**K3 rebuilt** vs main", rk))
    out.append(C.row("K3 rebuilt vs control rebuild", C.evaluate(M0, "WR", ctl, new, k, D)))
    out.append(C.row("K3 unleaned vs main unleaned (members' change)", C.evaluate(M0, "WR", raw0, raw, k, D)))
    bq = C.evaluate(M0, "WR", ch, sv, k, D)["pooled"]
    nq = C.evaluate(M0, "WR", ch, new, k, D)["pooled"]
    out.append(f"\nAgainst the champion (own_model): main {C.fmt(bq)}, K3 {C.fmt(nq)}.")
    mv = new - sv
    out.append(f"Served move: mean {np.nanmean(mv[k]):+.3f}, SD {np.nanstd(mv[k]):.3f}, largest "
               f"{np.nanmax(np.abs(mv[k])):.2f}; rows moved > 0.5: {int((np.abs(mv) > 0.5)[k].sum())}.\n")
    # event subsets (own_views list) and the research's own subsets
    f = lambda c: np.nan_to_num(C.col(M0, c)) == 1 if c in M0.ci else np.zeros(M0.n, bool)  # noqa: E731
    st = C.top_n(M0, sv, 24, k) | C.top_n(M0, new, 24, k)
    qg = C.col(M0, "qb_good")
    cp = C.col(M0, "p_fantasy_points_ppr_c")
    subs = {"QB change": C.affected(M0, "qb_change"), "a key teammate out": f("a_mate_key_out"),
            "returners": f("om_back"), "a new team": f("a_ros_team_chg"),
            "rookies": f("om_rookie"),
            "low-QB starters": st & (qg < QB_LOW),
            "starters with career PPR 2+ above this season": st & ((cp - C.col(M0, "om_ppg")) >= 2)}
    # player-season view: main's mean residual per player-season (4+ rows), top and bottom 10%
    res = M0.y - sv
    key = np.array([f"{s}|{p}" for s, p in zip(M0.season, M0.pid)])
    ps = {}
    for i in np.where(k)[0]:
        ps.setdefault(key[i], []).append(i)
    mr = {q: np.mean(res[v]) for q, v in ps.items() if len(v) >= 4}
    vals = np.array(list(mr.values()))
    hi, lo = np.percentile(vals, 90), np.percentile(vals, 10)
    top, bot, late_t, late_b = (np.zeros(M0.n, bool) for _ in range(4))
    for q, v in ps.items():
        if q not in mr or lo < mr[q] < hi:
            continue
        v = sorted(v, key=lambda i: M0.week[i])
        (top if mr[q] >= hi else bot)[v] = True
        (late_t if mr[q] >= hi else late_b)[v[len(v) // 2:]] = True
    subs["top 10% of player-seasons (under-projected)"] = top
    subs["... their second half (catch-up)"] = late_t
    subs["bottom 10% (over-projected)"] = bot
    subs["... their second half (catch-up)  "] = late_b
    out.append("| Subset | Rows | K3 vs main | mean residual main -> K3 |\n|---|---|---|---|")
    for n, a in subs.items():
        m = k & a
        out.append(f"| {n.strip()} | {int(m.sum())} | {C.fmt(C.cmp(M0, sv, new, m))} | "
                   f"{np.mean(M0.y[m] - sv[m]):+.2f} -> {np.mean(M0.y[m] - new[m]):+.2f} |")
    print("\n".join(out))
    np.save(W.SCRATCH / "full_WR_K3.npy", new)
    np.save(W.SCRATCH / "full_WR_K0.npy", ctl)
    return rk


if __name__ == "__main__":
    main(*sys.argv[1:3])
