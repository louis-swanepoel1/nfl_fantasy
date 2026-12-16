"""Return men inside the Blend's training: the measurement (offline; numpy). reports/research_return_blend.md.

    python3 scripts/dev/retblend/rb_measure.py register          # the registry, before any scoring
    RC_MAT=<mat folder> RC_WF=<wf folder> LEDGER_DIR=<ledger copy> python3 scripts/dev/retblend/rb_measure.py run WR|RB [--out FILE]

Run from a private tree (its own .cache; rc_common refuses a symlinked one). Nothing is written but the registry
(reports/registry/return_blend.jsonl), the rank file train_blend keeps under .cache/blend/ranks and --out.

The base is the number served today: the training branch's walk-forward members and recipe (WR: the rank member at
its learned weight behind the freshness gate), the median shift by level (blend_model.LEVEL_SHIFT_POS, on at WR
since 16 Dec 2026), then the line, QB-change and return leans. Every variant goes through the same code as the base;
the code's own rebuild of the stored rank member and recipe must match the stored series (printed), and the control
(base against itself) scores exactly 0 (asserted).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "retcheck"))

import rc_common as RC  # noqa: E402  (adds the training paths)
import numpy as np  # noqa: E402

T = RC.T
REG = ROOT / "reports" / "registry" / "return_blend.jsonl"
RET20 = 20.0 / 15.0
ADD_MIN = 400            # a fitted add stays 0 until this many earlier graded rows have a return history

REGISTRY = [
    # (idea, variant, primary, spec)
    ("wr_return_in_training", "r3m_ret", True,
     "WR. The rank member R3m gains one input, the Base model's om_ret (return points a game, earlier games only; the "
     "matrix's legacy block, already in the store), same LAD-ridge (lambda 3), same rows; the rank weight "
     "(train_blend.rank_weight) and both shifts refitted walk-forward on the new series; L2, M1 and the champion "
     "untouched. Served WITHOUT the return lean (RET_LEAN_POS = ()), against today's served number WITH it. Passes "
     "if a path of CLAUDE.md 'How a change is adopted' holds (targeted rows: returners, 20+ return yards a game)."),
    ("wr_return_in_training", "lean_off", False, "Today's recipe with the return lean off (what retiring it costs with no fix)."),
    ("wr_return_in_training", "r3m_ret_lean", False, "The primary's recipe with the return lean kept at 0.5."),
    ("wr_return_in_training", "r3m_ret_lean25", False, "The primary's recipe with the return lean at 0.25."),
    ("wr_return_in_training", "wt_ret", False,
     "No member change: the rank member's weight tapers with return history, w x (1 - clip(om_ret / 2.67, 0, 1)); "
     "shifts refitted; return lean off."),
    ("wr_return_in_training", "recipe_add", False,
     "No member change: today's unleaned number + b x om_ret, b the walk-forward LAD slope of its miss on om_ret "
     "(0 until 400 earlier rows with a return history); return lean off."),
    ("wr_return_in_training", "r3m_ret_add", False, "The primary plus recipe_add's fitted add on its own unleaned number."),
    ("wr_return_in_training", "r3m_ret_w0", False,
     "POST HOC (registered after the first run showed the rank weight rising from 0.15 to 0.43): the primary's member "
     "at today's rank weights, return lean off: the member change without the weight change."),
    ("wr_return_in_training", "r3m_shuf", False,
     "POST HOC placebo: the primary with om_ret shuffled across the rows of each week (seed 0) before the fit and the "
     "scoring; weight and shifts refitted; return lean off."),
    ("wr_return_in_training", "rank_free", False,
     "POST HOC reference: the rank-free recipe on every row (no rank member), return lean off; the rank member's own "
     "gain is each ranked variant against it."),
    ("rb_return_in_training", "rb_ret_add", True,
     "RB. This week's unleaned served number + b x return points a game (own_model's om_ret row field, earlier games "
     "only), b the walk-forward LAD slope of the number's miss on it (0 until 400 earlier rows with a return "
     "history), fitted in the training job as a recipe term; then the line lean as today. Against today's served "
     "number. Targeted rows: returners, 20+ return yards a game; new-team rows watched."),
    ("rb_return_in_training", "rb_ret_add_half", False, "The primary at half the fitted slope."),
    ("rb_return_in_training", "rb_ret_add_capped", False, "The primary with the add capped at 1 point a row."),
]


def registry():
    sys.path.insert(0, str(ROOT / "scripts"))
    import protocol as P
    return P.Registry(REG)


def register():
    reg = registry()
    for idea, var, prim, spec in REGISTRY:
        if (idea, var) not in reg._reg:
            reg.register(idea, var, spec, primary=prim)
    print(f"registered {len(REGISTRY)} variants in {REG}")


# ------------------------------------------------------------------------------------------------ walk-forward
def weeks_of(M):
    k = M.graded & np.isin(M.season, T)
    return sorted(set(zip(M.season[k].tolist(), M.week[k].tolist())))


def r3m_walk(I, extra=None, lam=3.0):
    """The rank member's walk-forward numbers (train_blend.fit_r3m's fit, ranks/harness.rank_member's scoring) on
    every row with a usable weekly scrape; `extra`: one more input column. Returns (numbers, {week: points per unit
    of the extra input})."""
    import data as D
    import engines as E
    import harness as H
    M = I.M
    Rr, cols = I.ranks()
    X = H.r3_basis(Rr, cols, M.pos, M.pos == "RB")
    if extra is not None:
        X = np.column_stack([X, extra])
    has = ~np.isnan(X[:, 0])
    out, slope = np.full(M.n, np.nan), {}
    for s, w in weeks_of(M):
        te, tr = M.test(s, w) & has, M.before(s, w) & has
        if not te.any() or not tr.any():
            continue
        wt = E.norm_w(D.ramp_weights(M.season[tr], M.week[tr], s))
        P = E.Prep(X[tr], wt)
        m = E.lad(P.Z, M.y[tr], wt, [lam], E.ridge(P.Z, M.y[tr], wt, [4.0 * lam]))[0]
        out[te] = np.maximum(E.lin(m, P.apply(X[te])), 0.0)
        if extra is not None and P.keep[-1]:
            slope[(s, w)] = float(m[1][-1] / P.sd[-1])
    return out, slope


def rank_weights(I, r3m):
    """train_blend.rank_weight week by week on a replaced R3m series: the weight of each row's own week."""
    import train_blend as TB
    M = I.M
    I.wf("R3m")
    keep = I._wf["R3m"]
    I._wf["R3m"] = r3m
    out, by = np.zeros(M.n), {}
    try:
        for s, w in weeks_of(M):
            by[(s, w)] = TB.rank_weight(I, s, w)["w"]
            out[(M.season == s) & (M.week == w)] = by[(s, w)]
    finally:
        I._wf["R3m"] = keep
    return out, by


def shifted(M, p, table=True):
    """The walk-forward median shift of a recipe series (train_blend.shift_const), by level where blend_model's
    table qualifies (train_blend.shift_table, blend_model.level_shift), floored at 0."""
    import blend_model as BM
    k = M.graded & np.isin(M.season, T) & ~np.isnan(p)
    out = p.copy()
    for s, w in weeks_of(M):
        rows = np.where((M.season == s) & (M.week == w) & ~np.isnan(p))[0]
        past = k & ((M.season < s) | ((M.season == s) & (M.week < w)))
        if past.sum() <= 300 or not len(rows):
            continue
        c = float(np.median((M.y - p)[past]))
        tab = BM.level_shift_table(p[past].tolist(), M.y[past].tolist()) if table else []
        sh = np.array([BM.level_shift(tab, float(v), c) for v in p[rows]]) if tab else c
        out[rows] = np.maximum(p[rows] + sh, 0.0)
    return out


def fitted_add(M, p, r, scale=1.0, cap=None):
    """p + b x r, b walk-forward: the LAD slope through the origin of (y - p) on r over earlier graded rows with
    r > 0 (the weighted median of miss / r, weights r); 0 under ADD_MIN such rows."""
    k = M.graded & np.isin(M.season, T) & ~np.isnan(p) & (np.nan_to_num(r) > 0)
    out, bs = p.copy(), {}
    for s, w in weeks_of(M):
        past = k & ((M.season < s) | ((M.season == s) & (M.week < w)))
        if past.sum() < ADD_MIN:
            continue
        q, wt = ((M.y - p) / np.where(past, r, 1.0))[past], r[past]
        o = np.argsort(q, kind="stable")
        cw = np.cumsum(wt[o])
        b = float(q[o][np.searchsorted(cw, cw[-1] / 2.0)]) * scale
        bs[(s, w)] = b
        rows = (M.season == s) & (M.week == w) & ~np.isnan(p)
        add = b * np.nan_to_num(r[rows])
        if cap is not None:
            add = np.clip(add, -cap, cap)
        out[rows] = np.maximum(p[rows] + add, 0.0)
    return out, bs


# ------------------------------------------------------------------------------------------------ reporting
def views(R, base, pos):
    M, r = R.M, np.nan_to_num(R.om_ret)
    n = RC.STARTERS[pos]
    top, top12 = R.top_n(base, n), R.top_n(base, 12)
    v = [("All rows", None), ("Returners, 20+ return yards a game", r >= RET20),
         ("Returners, 40+ yards (full lean weight)", r >= RC.RET_FULL), ("No return history", r <= 0),
         ("Top 12 by projection", top12), (f"Starters (top {n})", top), (f"Outside the top {n}", ~top),
         (f"Returner and a starter (top {n})", top & (r >= RET20)),
         ("Fresh weekly rank (Sat-Mon builds)", R.has), ("No fresh rank (midweek builds)", ~R.has),
         ("Fresh rank, returners", R.has & (r >= RET20)), ("No fresh rank, returners", ~R.has & (r >= RET20)),
         ("2025-26, fresh rank", R.has & (M.season >= 2025)), (f"2026 starters (top {n})", top & (M.season == 2026))]
    ev, missing = R.events()
    v += [(f"Event: {e}", m) for e, m in ev.items()]
    return v, missing


def over_share(R, p, lo, hi):
    M, r = R.M, np.nan_to_num(R.om_ret)
    k = R.k & ~np.isnan(p) & (r >= lo) & (r < hi) if hi > 0 else R.k & ~np.isnan(p) & (r <= 0)
    return f"{100 * float((M.y[k] > p[k]).mean()):.1f}%" if k.any() else "-"


def report(R, pos, base, variants, primary):
    vs, missing = views(R, base, pos)
    res = {}
    print(f"\n### {pos}: every variant against the number served today ({int(R.k.sum())} rows)\n")
    print("| Variant | Pooled (z) | W/T | 2021 .. 2026 % | 2026 (z) | Returners 20+ (z) | Rows moved 0.5+ | 2-SE | Sound |")
    print("|---|---|---|---|---|---|---|---|---|")
    for name, p in variants.items():
        full = RC.cmp(R, base, p)
        tg = RC.cmp(R, base, p, vs[1][1])
        s26 = full["seasons"].get(2026, {})
        two, sound = RC.verdicts(full, tg)
        moved = int((np.abs(p - base)[R.k & ~np.isnan(p)] > 0.5).sum())
        z26 = s26.get("z")
        print(f"| {name}{' (PRIMARY)' if name == primary else ''} | {RC.fmt(full)} | {full['won_or_tied']}/6 | "
              f"{RC.seasons(full)} | {100 * s26.get('pct', 0):+.2f}% ({(z26 or 0):+.1f}) | {RC.fmt(tg)} | {moved} | "
              f"{'pass' if two else 'fail'} | {'pass' if sound else 'fail'} |")
        res[name] = {"pooled_pct": full["pct"], "z": full["z"], "won_or_tied": full["won_or_tied"],
                     "seasons_pct": {str(s): v["pct"] for s, v in full["seasons"].items()},
                     "z_2026": z26, "returners_pct": tg.get("pct"), "returners_z": tg.get("z"),
                     "two_se": two, "sound": sound, "n": full["n"], "mae_base": full["mae_a"], "mae": full["mae_b"]}
        if name == "control":
            assert full["gain"] == 0.0 and all(v["gain"] == 0.0 for v in full["seasons"].values()), "control is not 0"
    names = [n for n in variants if n != "control"]
    print(f"\n### {pos}: views (gain against served today, z)\n")
    print("| Rows | n | " + " | ".join(names) + " |")
    print("|---|---|" + "---|" * len(names))
    for label, m in vs:
        c0 = RC.cmp(R, base, base, m)
        print(f"| {label} | {c0.get('n', 0)} | " + " | ".join(RC.fmt(RC.cmp(R, base, variants[n], m)) for n in names) + " |")
        res.setdefault("_views", {})[label] = {n: (lambda c: {"pct": c.get("pct"), "z": c.get("z"), "n": c.get("n")})(
            RC.cmp(R, base, variants[n], m)) for n in names}
    if missing:
        print(f"\nEvent fields missing from the rows: {missing}")
    print(f"\n### {pos}: share of rows scoring over the number, by return points a game\n")
    print("| Return points a game | " + " | ".join(variants) + " | Base model |")
    print("|---|" + "---|" * (len(variants) + 1))
    for label, lo, hi in (("0", 0, 0), ("0-1", 1e-9, 1.0), ("1-2.67", 1.0, RC.RET_FULL), ("2.67+", RC.RET_FULL, 1e9)):
        print(f"| {label} | " + " | ".join(over_share(R, p, lo, hi) for p in variants.values())
              + f" | {over_share(R, R.champ, lo, hi)} |")
    return res


def run_wr(table=True):
    R = RC.Rows("WR")
    I, M = R.I, R.M
    e4, fresh = I.wf("E4"), I.fresh()
    r = R.om_ret

    def recipe(r3m, w):
        ok = fresh & ~np.isnan(r3m)
        return np.where(ok, (1.0 - w) * e4 + w * np.nan_to_num(r3m), e4), ok

    def ship(r3m, w):
        p, ok = recipe(r3m, w)
        return np.where(ok, shifted(M, p, table), shifted(M, e4, table))

    # the stored design through this code: must reproduce the training branch's series
    m0, _ = r3m_walk(I)
    k = R.k & fresh & ~np.isnan(I.wf("R3m"))
    print(f"rank member rebuilt vs stored: {int(k.sum())} rows, max |difference| {float(np.nanmax(np.abs(m0 - I.wf('R3m'))[k])):.2e}; "
          f"rows with a stored number but none rebuilt {int((k & np.isnan(m0)).sum())}")
    w0, by0 = rank_weights(I, np.where(fresh, m0, np.nan))
    p0, ok0 = recipe(m0, w0)
    kk = R.k & ~np.isnan(I.wf("R3"))
    print(f"ranked recipe rebuilt vs stored: {int(kk.sum())} rows, max |difference| {float(np.nanmax(np.abs(p0 - I.wf('R3'))[kk])):.2e}")
    raw0 = ship(m0, w0)
    print(f"constant-shift number rebuilt vs train_blend.stored_numbers: max |difference| "
          f"{float(np.nanmax(np.abs(np.where(ok0, shifted(M, p0, False), shifted(M, e4, False)) - R.raw)[R.k])):.2e}")
    base, wl = R.served(True, raw0)
    chk, _ = R.live_served(True, raw0)
    print(f"numpy lean vs blend_model.lean on the base: max |difference| {float(np.nanmax(np.abs(chk - base)[R.k])):.2e}")

    m1, slope = r3m_walk(I, extra=r)
    w1, by1 = rank_weights(I, np.where(fresh, m1, np.nan))
    raw1 = ship(m1, w1)
    last = sorted(slope)[-1]
    print(f"om_ret in the rank member: {np.mean(list(slope.values())):+.3f} points per return point a game on average "
          f"(first {slope[sorted(slope)[0]]:+.3f}, as of {last}: {slope[last]:+.3f}); rank weight as of {last}: "
          f"{by0[last]:.3f} today, {by1[last]:.3f} with it; mean weight 2025-26 {np.mean([v for (s, _), v in by0.items() if s >= 2025]):.3f} "
          f"-> {np.mean([v for (s, _), v in by1.items() if s >= 2025]):.3f}")
    raw_w0 = ship(m1, w0)
    rs, rng = r.copy(), np.random.default_rng(0)
    for s_, w_ in weeks_of(M):
        i = np.where((M.season == s_) & (M.week == w_))[0]
        rs[i] = r[rng.permutation(i)]
    ms, sl_s = r3m_walk(I, extra=rs)
    ws, bys = rank_weights(I, np.where(fresh, ms, np.nan))
    raw_s = ship(ms, ws)
    print(f"placebo (om_ret shuffled within the week): slope {np.mean(list(sl_s.values())):+.3f}, rank weight as of {last}: {bys[last]:.3f}")
    raw_f = shifted(M, e4, table)
    taper = w0 * (1.0 - np.clip(np.nan_to_num(r) / RC.RET_FULL, 0.0, 1.0))
    raw_t = ship(m0, taper)
    raw_a, bs = fitted_add(M, raw0, np.nan_to_num(r))
    raw_1a, bs1 = fitted_add(M, raw1, np.nan_to_num(r))
    print(f"fitted add: b {min(bs.values()):.3f} to {max(bs.values()):.3f} on today's number; "
          f"{min(bs1.values()):.3f} to {max(bs1.values()):.3f} on the primary's")
    V = {"control": base,
         "lean_off": R.served(False, raw0)[0],
         "r3m_ret": R.served(False, raw1)[0],
         "r3m_ret_lean": R.served(True, raw1)[0],
         "r3m_ret_lean25": R.served(True, raw1, weight=0.25)[0],
         "wt_ret": R.served(False, raw_t)[0],
         "recipe_add": R.served(False, raw_a)[0],
         "r3m_ret_add": R.served(False, raw_1a)[0],
         "r3m_ret_w0": R.served(False, raw_w0)[0],
         "r3m_shuf": R.served(False, raw_s)[0],
         "rank_free": R.served(False, raw_f)[0]}
    res = report(R, "WR", base, V, "r3m_ret")
    print("\n### WR: the rank member's own gain (each ranked recipe against the rank-free recipe, return lean off)\n")
    print("| Rows | today's member, lean off | today's member, lean on both sides | r3m_ret |\n|---|---|---|---|")
    free_on = R.served(True, raw_f)[0]
    for label, m in [x for x in views(R, base, "WR")[0] if x[0] in ("All rows", "Top 12 by projection", "Starters (top 24)",
                     "2026 starters (top 24)", "2025-26, fresh rank", "Returners, 20+ return yards a game")] + [
                     ("2026", M.season == 2026), ("2026 top 12", R.top_n(base, 12) & (M.season == 2026)),
                     ("2025", M.season == 2025)]:
        print(f"| {label} | {RC.fmt(RC.cmp(R, V['rank_free'], V['lean_off'], m))} | {RC.fmt(RC.cmp(R, free_on, base, m))} | "
              f"{RC.fmt(RC.cmp(R, V['rank_free'], V['r3m_ret'], m))} |")
    print("\n### WR: rank weight by season (mean of the weekly weights)\n\n| Season | today | with om_ret in the member |\n|---|---|---|")
    for s_ in T:
        print(f"| {s_} | {np.mean([v for (a, _), v in by0.items() if a == s_]):.3f} | {np.mean([v for (a, _), v in by1.items() if a == s_]):.3f} |")
    d = (V["r3m_ret"] - base)[R.k]
    print(f"\nPrimary vs served today: {int((np.abs(d) > 0.5).sum())} rows by more than 0.5, {int((np.abs(d) > 1).sum())} by more than 1; "
          f"largest {d.max():+.2f} / {d.min():+.2f}; mean {d.mean():+.3f}")
    # the same recipes on the unleaned-return basis: what the member change does with the lean off on both sides
    off = V["lean_off"]
    print("\n### WR: the member change with the return lean off on both sides\n")
    print("| Rows | r3m_ret vs lean_off | wt_ret vs lean_off |\n|---|---|---|")
    for label, m in views(R, base, "WR")[0][:13]:
        print(f"| {label} | {RC.fmt(RC.cmp(R, off, V['r3m_ret'], m), True)} | {RC.fmt(RC.cmp(R, off, V['wt_ret'], m))} |")
    res["_meta"] = {"slope_mean": float(np.mean(list(slope.values()))), "slope_last": slope[last], "table_shift": table,
                    "rank_weight_last": [by0[last], by1[last]]}
    return res


def run_rb(table=False):
    R = RC.Rows("RB")
    M = R.M
    r = np.nan_to_num(R.om_ret)
    print(f"RB rows {int(R.k.sum())}; with a return history {int((R.k & (r > 0)).sum())}; returners 20+ {int((R.k & (r >= RET20)).sum())}")
    base, _ = R.served(False)
    raw_a, bs = fitted_add(M, R.raw, r)
    raw_h, _ = fitted_add(M, R.raw, r, scale=0.5)
    raw_c, _ = fitted_add(M, R.raw, r, cap=1.0)
    print(f"fitted add: b {min(bs.values()):.3f} to {max(bs.values()):.3f}; as of {sorted(bs)[-1]}: {bs[sorted(bs)[-1]]:.3f}")
    V = {"control": base, "rb_ret_add": R.served(False, raw_a)[0], "rb_ret_add_half": R.served(False, raw_h)[0],
         "rb_ret_add_capped": R.served(False, raw_c)[0]}
    res = report(R, "RB", base, V, "rb_ret_add")
    res["_meta"] = {"b_range": [min(bs.values()), max(bs.values())]}
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["register", "run"])
    ap.add_argument("pos", nargs="?", choices=["WR", "RB"])
    ap.add_argument("--const-shift", action="store_true", help="WR: the constant median shift (before 16 Dec 2026)")
    ap.add_argument("--out")
    ap.add_argument("--no-record", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "register":
        return register()
    reg = registry()
    idea = {"WR": "wr_return_in_training", "RB": "rb_return_in_training"}[a.pos]
    if reg.primary(idea) is None:
        raise SystemExit("register first")
    res = run_wr(table=not a.const_shift) if a.pos == "WR" else run_rb()
    if not a.no_record:
        for var in [v for i, v, _, _ in REGISTRY if i == idea]:
            reg.record(idea, var, {k: res[var][k] for k in ("pooled_pct", "z", "won_or_tied", "z_2026", "returners_pct",
                                                           "returners_z", "two_se", "sound", "n")})
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1, default=str) + "\n")


if __name__ == "__main__":
    main()
