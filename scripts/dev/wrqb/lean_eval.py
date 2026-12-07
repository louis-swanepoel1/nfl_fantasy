"""WR QB-change lean: on the Blend's served number after PR 76 (league points), does leaning a WR row whose team's
expected QB changed toward the champion (own_model) help? (offline; numpy). reports/research_wr_qb_lean.md.

    PY scripts/dev/wrqb/lean_eval.py [MAT_DIR WF_DIR]

Base: main's served WR number. The walk-forward file `origin/blend-train:wf/WR.json.gz` (4dc562e, FIELDS_VERSION 14)
on the matrix it was fitted on (the league-points build's `.cache/blend/mat/mat_WR.npz`), the shipped series
(train_blend.stored_numbers 'ship', E4+s) served through blendfix2 final_eval.served, i.e. blend_model.lean_weight_for
with the code's QB_LEAN_POS = ("TE",): the line lean only at WR.

Registered before scoring (the TE lean's form, blendfix2 round):
  PRIMARY  wr_q50: WR joins QB_LEAN_POS; a QB-change row (blend_model.qb_change: |qb_good_delta| >= 0.08, q_swap or
           om_newqb) takes max(line lean, QB_LEAN_W = 0.5) toward the champion. The decision rests on this one.
  References only (not selectable): weights 0.25, 0.75 and 1.0 on the same rows; and the primary split by which part
  of the rule fired (delta only, swap, new QB).
Rolling origin 2021-26 (the walk-forward numbers are point-in-time); identical graded rows, paired, SE clustered by
team-game, seasons pooled equally (score.compare). The control (base vs base) must be exactly 0.
Targeted rows: WR QB-change rows; their starters (top 24 of the week by base or candidate). Event subsets as
own_views: QB change, a key teammate out, returners (om_back), a new team.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
sys.path.insert(0, str(HERE.parents[0] / "blendfix2"))

import common2 as C  # noqa: E402

POS = "WR"
CACHE = ROOT / ".cache" / "wrqb"


def load(mat, wf):
    import train_blend as TB
    I = TB.Inputs(POS, root=mat, wf_dir=wf)
    S = TB.stored_numbers(I)
    return I.M, np.asarray(S["ship"], float), np.asarray(S["champ"], float)


def serve(M, raw, champ, wr_on, w=0.5):
    import blend_model as BM
    from final_eval import served
    pos0, w0 = BM.QB_LEAN_POS, BM.QB_LEAN_W
    try:
        BM.QB_LEAN_POS = tuple(x for x in pos0 if x != POS) + ((POS,) if wr_on else ())   # main before: ("TE",)
        BM.QB_LEAN_W = w
        return served(POS, raw, champ, M, None)
    finally:
        BM.QB_LEAN_POS, BM.QB_LEAN_W = pos0, w0


def subsets(M):
    out = {"QB change": C.affected(M, "qb_change")}
    for name, col in (("a key teammate out", "a_mate_key_out"), ("returners (om_back)", "om_back"),
                      ("a new team", "a_ros_team_chg")):
        if col in M.ci:
            out[name] = np.nan_to_num(C.col(M, col)) > 0
    return out


def parts(M):
    d = np.abs(np.nan_to_num(C.col(M, "qb_good_delta"))) >= 0.08
    sw = np.nan_to_num(C.col(M, "q_swap")) == 1
    nq = np.nan_to_num(C.col(M, "om_newqb")) == 1 if "om_newqb" in M.ci else np.zeros(M.n, bool)
    return {"quality delta only": d & ~sw & ~nq, "QB swapped (q_swap)": sw, "new QB (om_newqb)": nq}


def res_json(r):
    f, t, ts = r["pooled"], r["targeted"], r["targeted_st"]
    s26 = f["seasons"].get(2026, {})
    g = lambda c: {"n": c.get("n", 0), "pct": c.get("pct"), "z": c.get("z")}  # noqa: E731
    return {"pooled": g(f), "won_or_tied": f.get("won_or_tied"), "seasons": {int(s): d["pct"] for s, d in f["seasons"].items()},
            "2026": g(s26), "qb_rows": g(t), "qb_starters": g(ts), "top12": g(r["top12"]), "top24": g(r["top24"]),
            "two_se": r["two_se"], "sound": r["sound"]}


def main(mat=None, wf=None):
    mat = Path(mat or CACHE / "mat")
    wf = Path(wf or CACHE / "wf")
    M, raw, champ = load(mat, wf)
    base = serve(M, raw, champ, False)
    k = M.graded & np.isin(M.season, C.T) & ~np.isnan(base) & ~np.isnan(champ)
    qb = C.affected(M, "qb_change")
    out = {"rows": int(k.sum()), "qb_rows": int((k & qb).sum())}
    print(f"### WR QB-change lean vs main's served number: rows {out['rows']}, QB-change rows {out['qb_rows']}\n")
    print(C.HEADER)
    res = {"control": C.evaluate(M, POS, base, base, k, qb)}
    assert res["control"]["pooled"]["gain"] == 0.0, "control is not 0"
    cands = {}
    for name, w in (("wr_q50 (PRIMARY)", 0.5), ("ref w 0.25", 0.25), ("ref w 0.75", 0.75), ("ref w 1.0", 1.0)):
        cands[name] = serve(M, raw, champ, True, w)
        res[name] = C.evaluate(M, POS, base, cands[name], k, qb)
    for name, r in res.items():
        print(C.row(name, r))
    out["results"] = {n: res_json(r) for n, r in res.items()}
    p = cands["wr_q50 (PRIMARY)"]
    import blend_model as BM
    from final_eval import served
    if "WR" in BM.QB_LEAN_POS and BM.QB_LEAN_W == 0.5:      # the code as wired serves exactly the tested primary
        code = served(POS, raw, champ, M, None)
        assert np.array_equal(np.nan_to_num(code, nan=-9), np.nan_to_num(p, nan=-9)), "served code differs"
        print("\nThe code's served number (blend_model as wired) equals the primary on every row.")
    moved = np.abs(p - base)[k]
    out["moved"] = {"rows_changed": int((moved > 0).sum()), "over_0.5": int((moved > 0.5).sum()),
                    "over_1": int((moved > 1).sum()), "max": float(moved.max())}
    print(f"\nPrimary: rows changed {out['moved']['rows_changed']}, > 0.5 pts {out['moved']['over_0.5']}, "
          f"> 1 pt {out['moved']['over_1']}, max {out['moved']['max']:.2f}")

    print("\n#### Primary by part of the rule (targeted = that part's rows)\n")
    print(C.HEADER)
    out["parts"] = {}
    for name, a in parts(M).items():
        r = C.evaluate(M, POS, base, p, k, a)
        print(C.row(name, r))
        out["parts"][name] = res_json(r)

    print("\n#### Event subsets (own_views), primary vs base\n\n| Subset | n | Gain | Starters (top 24) |\n|---|---|---|---|")
    out["subsets"] = {}
    for name, a in subsets(M).items():
        r = C.evaluate(M, POS, base, p, k, a)
        print(f"| {name} | {r['targeted'].get('n', 0)} | {C.fmt(r['targeted'])} | {C.fmt(r['targeted_st'])} "
              f"(n {r['targeted_st'].get('n', 0)}) |")
        out["subsets"][name] = {"rows": res_json(r)["qb_rows"], "starters": res_json(r)["qb_starters"]}

    st_b = C.top_n(M, base, 24, k)
    print("\n#### Leftover on the QB-change flag (actual on number + flag; points, z by team-game)\n")
    print("| Rows | Base | Primary | Champion |\n|---|---|---|---|")
    out["leftover"] = {}
    flag = qb.astype(float)
    for name, m in (("all rows", k), ("starters (top 24 by base)", k & st_b)):
        vals = [C.leftover_given(M, x, flag, m) for x in (base, p, champ)]
        print(f"| {name} | " + " | ".join(f"{b:+.2f} (z {z:+.1f})" for b, z in vals) + " |")
        out["leftover"][name] = vals
    # bias on the QB-change starters: mean(number - actual)
    m = k & qb & st_b
    out["bias_qb_starters"] = {n: float(np.mean(x[m] - M.y[m])) for n, x in (("base", base), ("primary", p), ("champ", champ))}
    print(f"\nQB-change starters (n {int(m.sum())}), mean number - actual: " +
          ", ".join(f"{n} {v:+.2f}" for n, v in out["bias_qb_starters"].items()))
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / "lean_eval.json").write_text(json.dumps(out, indent=1, default=float))
    np.save(CACHE / "base_served.npy", base)
    np.save(CACHE / "cand_wr_q50.npy", p)


if __name__ == "__main__":
    main(*sys.argv[1:3])
