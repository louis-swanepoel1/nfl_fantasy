"""Bias, error and leftover signal of the shipped blend vs the champion on each effect's rows (offline; numpy).

    .cache/venv/bin/python scripts/dev/bakeoff/audit/rows.py WR      # prints markdown; writes rows_<pos>.json

Rows: the walk-forward graded rows 2021-26 where both the ship and the champion have a number (the lines harness).
Starters: each week's top N (WR 24, RB 12, TE 12) by the mean of the ship and the champion.
Per effect:
  gain        ship over champion, % of the champion's MAE (z), paired, SE clustered by team-game, seasons equal;
  bias        mean number - actual (medians of a right-skewed outcome sit under the mean: compare columns);
  above       share of results above the number on the affected starters (50% = median-calibrated);
  leftover    slope of actual on the exposure given the number (the number's coefficient free), all rows and
              starters, clustered: the points per event the number leaves (flag effects: the event flag;
              opp_def per 0.1 of opp_allowed; spread and total per point, from one regression with both);
  cost        max(0, -gain in points) x affected starter rows a week: points of starter MAE a week the blend loses
              to the champion on those rows (`cost_rel` uses the gap to the ship's edge on unaffected starters).
"""
from __future__ import annotations

import json
import math
import sys

import numpy as np

import acommon as A
import effects as EF


def wr_ranks(I):
    """The weekly-rank columns (ranks/feats.py) for this position's matrix rows, cached under .cache/blend/audit."""
    f = A.OUT / "ranks" / f"rk_{I.pos}.npz"
    if f.exists():
        z = np.load(f)
        if np.array_equal(z["pid"], I.M.pid) and np.array_equal(z["week"], I.M.week):
            return z["R"], [str(c) for c in z["cols"]]
    import feats as Fe
    import data as D
    keep = Fe.OUT, D.OUT
    Fe.OUT, D.OUT = A.OUT / "ranks", I.root
    try:
        return Fe.build(I.pos)
    finally:
        Fe.OUT, D.OUT = keep


def exposure(e, F):
    if e["kind"] == "flag":
        return e["aff"](F).astype(float)
    if e["kind"] == "opp":
        return (F.get("opp_allowed") - 1.0) * 10.0          # per 0.1 of opp_allowed
    return e["expo"](F)


def game_leftover(M, F, number, mask):
    """Joint slope of actual on spread and total given the number: {spread: (b, z), total: (b, z)}."""
    sp, tot = F.get("spread"), F.store("g_total")
    m = mask & ~np.isnan(number) & ~np.isnan(sp) & ~np.isnan(tot)
    X = np.column_stack([np.ones(m.sum()), number[m], sp[m], tot[m]])
    b, s = A.ols_cl(X, M.y[m], M.cluster[m])
    return {"spread": (float(b[2]), float(b[2] / s[2])), "total": (float(b[3]), float(b[3] / s[3]))}


def summarise(pos):
    I, M, S = A.load(pos)
    V, _ = I.legacy()
    F = A.Frame(M, V)
    k = A.base_mask(M, S, ["champ", "ship"])
    st = A.starters(M, S, pos, k)
    nwk = A.weeks(M, st)
    edge_st = A.cmp(M, S["champ"], S["ship"], st)
    res = {"pos": pos, "rows": int(k.sum()), "starters": int(st.sum()), "weeks": nwk,
           "edge_all": A.cmp(M, S["champ"], S["ship"], k), "edge_st": edge_st, "effects": {}}
    gl = {"all": {n: game_leftover(M, F, S[n], k) for n in ("ship", "champ")},
          "st": {n: game_leftover(M, F, S[n], st) for n in ("ship", "champ")}}
    for e in EF.EFFECTS:
        aff = e["aff"](F) & k
        ast = aff & st
        ex = exposure(e, F)
        d = {"label": e["label"], "kind": e["kind"], "n_all": int(aff.sum()), "n_st": int(ast.sum()),
             "per_week_st": ast.sum() / nwk}
        d["gain_all"] = A.cmp(M, S["champ"], S["ship"], aff)
        d["gain_st"] = A.cmp(M, S["champ"], S["ship"], ast)
        d["gain_unaff_st"] = A.cmp(M, S["champ"], S["ship"], st & ~aff)
        for n in ("ship", "champ"):
            d[f"bias_all_{n}"] = A.bias(M, S[n], aff)
            d[f"bias_st_{n}"] = A.bias(M, S[n], ast)
            d[f"above_st_{n}"] = A.above(M, S[n], ast)
            d[f"above_unaff_st_{n}"] = A.above(M, S[n], st & ~aff)
            if e["kind"] == "game":
                d[f"left_all_{n}"] = gl["all"][n][e["name"]]
                d[f"left_st_{n}"] = gl["st"][n][e["name"]]
            else:
                d[f"left_all_{n}"] = A.leftover_given(M, S[n], ex, k)
                d[f"left_st_{n}"] = A.leftover_given(M, S[n], ex, st)
        gst = d["gain_st"].get("gain", 0.0) if d["gain_st"].get("n") else 0.0
        gun = d["gain_unaff_st"].get("gain", 0.0) if d["gain_unaff_st"].get("n") else 0.0
        d["cost"] = max(0.0, -gst) * d["per_week_st"]
        d["cost_rel"] = max(0.0, gun - gst) * d["per_week_st"]
        res["effects"][e["name"]] = d
    # weekly expert rank: is there rank information the number leaves? (WR has no rank member; RB/TE for reference)
    try:
        R, rc = wr_ranks(I)
        lr = R[:, rc.index("ecr_wk_l")]
        ranked = k & ~np.isnan(lr)
        d = {"label": "Weekly expert rank (log rank; ranked rows)", "kind": "rank", "n_all": int(ranked.sum()),
             "n_st": int((ranked & st).sum()), "per_week_st": (ranked & st).sum() / nwk}
        for n in ("ship", "champ"):
            d[f"left_all_{n}"] = A.leftover_given(M, S[n], np.where(ranked, lr, np.nan), k)
            d[f"left_st_{n}"] = A.leftover_given(M, S[n], np.where(ranked, lr, np.nan), st)
        # a doubling of the rank number (one log2 step) in points
        d["note"] = "leftover per 1.0 of log rank (a rank 2.7x worse)"
        res["effects"]["rank"] = d
    except Exception as ex:  # noqa: BLE001
        res["rank_error"] = repr(ex)
    A.OUT.mkdir(parents=True, exist_ok=True)
    (A.OUT / f"rows_{pos}.json").write_text(json.dumps(res, default=float, indent=1))
    return res


def fmt_lo(t):
    b, z = t
    return "n/a" if b is None or (isinstance(b, float) and math.isnan(b)) else f"{b:+.2f} (z {z:+.1f})"


def table(res):
    pos = res["pos"]
    out = [f"### {pos}: ship vs champion on each effect's rows",
           f"Rows {res['rows']}, starters {res['starters']} over {res['weeks']} weeks; ship edge all "
           f"{A.fmt_c(res['edge_all'])}, starters {A.fmt_c(res['edge_st'])}.", "",
           "| Effect | n all | n starters (a week) | gain all | gain starters | bias st champ / ship | above st champ / ship "
           "| leftover st champ | leftover st ship | leftover all ship | cost (pts a week) |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for nm, d in res["effects"].items():
        if d["kind"] == "rank":
            out.append(f"| {d['label']} | {d['n_all']} | {d['n_st']} ({d['per_week_st']:.1f}) | | | | | "
                       f"{fmt_lo(d['left_st_champ'])} | {fmt_lo(d['left_st_ship'])} | {fmt_lo(d['left_all_ship'])} | |")
            continue
        out.append(f"| {d['label']} | {d['n_all']} | {d['n_st']} ({d['per_week_st']:.1f}) | {A.fmt_c(d['gain_all'])} | "
                   f"{A.fmt_c(d['gain_st'])} | {d['bias_st_champ']:+.2f} / {d['bias_st_ship']:+.2f} | "
                   f"{100 * d['above_st_champ']:.0f}% / {100 * d['above_st_ship']:.0f}% | {fmt_lo(d['left_st_champ'])} | "
                   f"{fmt_lo(d['left_st_ship'])} | {fmt_lo(d['left_all_ship'])} | {d['cost']:.3f} |")
    return "\n".join(out)


if __name__ == "__main__":
    r = summarise(sys.argv[1])
    print(table(r))
