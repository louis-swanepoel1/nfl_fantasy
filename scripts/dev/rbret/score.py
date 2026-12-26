#!/usr/bin/env python3
"""score.py: the registered variants of the RB return-points test, scored on frame.py's frame
(reports/rb_return_points.md; idea rb_return_points, reports/registry/rb_return_points_20261226.jsonl). Offline, numpy.
Changes nothing live: blend_model.RANK_RET_POS is patched in this process only, and nothing is written outside
RBRET_OUT (scratch) and, with --record, the registry's result lines.

    python scripts/dev/rbret/score.py walk base|ret|shuf|zero [UNTIL_S UNTIL_W]   # one walk-forward pass -> walk_<mode>.npz
    python scripts/dev/rbret/score.py report [--record]                           # every variant, verdicts, tables

A walk, week by week in order: the rank member R3m refitted as of the week by train_blend.fit_r3m itself (base: as
it is on main; ret: with RB in blend_model.RANK_RET_POS and om_ret appended to the matrix's legacy block, where
fit_r3m reads its extras), scored by blend_model.score_rank on train_blend.hist_rows; then the week's recipes
refitted on the rebuilt history by train_blend.recipes (stack weights, both shifts) and E3/R3 recomputed with
blend_model.apply_spec, as dev/blendrb/rebuild_rb.py does. No other member is refitted.
  base  no extra input: must reproduce the published R3m, R3 and E3 series (the report prints the largest gap)
  ret   the primary's member (om_ret one more input)
  shuf  the placebo: om_ret shuffled across the RB rows of each season-week (numpy seed 0), fit and scoring
  zero  the deliberate break: the primary's fit, om_ret zeroed on every row when the member is scored
"""
import gzip
import json
import math
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import frame as FR  # noqa: E402  (sets the private tree's paths)

import numpy as np  # noqa: E402

REPO = HERE.parents[2]
REG = REPO / "reports" / "registry" / "rb_return_points_20261226.jsonl"
IDEA, PRIMARY = "rb_return_points", "r3m_ret_rb"
VARIANTS = ("r3m_ret_rb", "r3m_ret_w0_rb", "r3m_shuf_rb", "served_add_rb", "served_add_ls_rb", "l2_ret_rb", "r3m_ret_plus_add_rb")
L2_NOT_RUN = ("call budget: needs a 4-weekly L2 control walk and an L2+om_ret walk (24 fits each on the full RB matrix), "
              "A4 and the recipes refitted on both; the primary and five diagnostics took the budget")
POS, T = FR.POS, FR.T
ADD_MIN = 400
OUT = FR.OUT
MODES = ("base", "ret", "shuf", "zero")


# ------------------------------------------------------------------------------------------------ inputs
def inputs():
    FR.private()
    import train_blend as TB
    mat, wf = FR.TREE / ".cache" / "blend" / "mat", FR.TREE / ".cache" / "blend" / "wf"
    I = TB.Inputs(POS, root=mat, wf_dir=wf)
    M = I.M
    d = json.loads(gzip.decompress(FR.ROWS_FILE.read_bytes()))
    R = d["rows"]
    key = [TB.wf_key(s, w, p) for s, w, p in zip(M.season, M.week, M.pid)]
    num = lambda v: float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else np.nan  # noqa: E731
    om_ret = np.array([num((R.get(k) or {}).get("om_ret")) for k in key])
    return I, om_ret, R, key


def shuffled(M, r):
    out, rng = r.copy(), np.random.default_rng(0)
    for s, w in sorted(set(zip(M.season.tolist(), M.week.tolist()))):
        i = np.where((M.season == s) & (M.week == w))[0]
        out[i] = r[rng.permutation(i)]
    return out


def frame_weeks():
    Z = np.load(FR.FRAME, allow_pickle=True)
    return sorted(set(zip(Z["season"].tolist(), Z["week"].tolist())))


def members_at(I, spec, fam, i, r3m):
    import_names = [n for n in spec["members"] if n != "R3m"]
    mem = {n: (None if np.isnan(I.wf(n)[i]) else float(I.wf(n)[i])) for n in import_names}
    if "R3m" in spec["members"]:
        v = r3m[i]
        if np.isnan(v):          # the ranks test's fill, as extend and rebuild_rb
            v = sum(float(I.wf(n)[i]) for n in ["champ"] + fam) / (1 + len(fam))
        mem["R3m"] = float(v)
    return mem


def apply_week(I, spec, s, idx, rows, r3m):
    import blend_model as BM
    import train_blend as TB
    fam = TB.picks(POS, s)
    out = np.full(len(idx), np.nan)
    for j, (i, row) in enumerate(zip(idx, rows)):
        v = BM.apply_spec(spec, members_at(I, spec, fam, i, r3m), row)
        if v is not None:
            out[j] = v
    return out


# ------------------------------------------------------------------------------------------------ walk
def walk(mode, until=None):
    import blend_model as BM
    import train_blend as TB
    I, om_ret, _, _ = inputs()
    M = I.M
    published = {n: I.wf(n).copy() for n in ("R3m", "R3", "E3")}
    if mode != "base":
        col = shuffled(M, om_ret) if mode == "shuf" else om_ret
        assert BM.RANK_RET_COL not in list(M.legacy)
        BM.RANK_RET_POS = tuple(BM.RANK_RET_POS) + (POS,)        # this process only
        M.legacy = list(M.legacy) + [BM.RANK_RET_COL]
        M.L = np.column_stack([np.asarray(M.L, np.float64), col])
        assert BM.rank_extra(POS) == (BM.RANK_RET_COL,)
    else:
        assert BM.rank_extra(POS) == ()
    orig, memo = TB.stack_weights, {}

    def stack_weights(I_, mem, s, w, r3=False):       # the rank-free stack reads no R3m: fitted once a week
        if r3:
            return orig(I_, mem, s, w, r3=True)
        k = (tuple(mem), s, w)
        if k not in memo:
            memo[k] = orig(I_, mem, s, w)
        return memo[k]
    TB.stack_weights = stack_weights
    r3m, r3, e3 = (np.full(M.n, np.nan) for _ in range(3))
    I.wf("R3m"), I.wf("R3")
    I._wf["R3m"], I._wf["R3"] = r3m, r3
    coef, specs, fits = {}, {}, {}
    weeks = frame_weeks()
    if until:
        weeks = [x for x in weeks if x <= tuple(until)]
    import time
    t0 = time.time()
    for s, w in weeks:
        idx = np.where(M.test(s, w))[0]
        rows = TB.hist_rows(I, idx)
        m = TB.fit_r3m(I, s, w)
        if mode == "zero":
            rows_s = [dict(r, **{BM.RANK_RET_COL: 0.0}) for r in rows]
        else:
            rows_s = rows
        for i, row in zip(idx, rows_s):
            v = BM.score_rank(m, row)
            if v is not None:
                r3m[i] = v
        if m.get("extra"):
            c = m["cols"][-1]
            assert c[0] == BM.RANK_RET_COL, c
            coef[f"{s}|{w}"] = float(c[4] / c[3])          # points per return point a game
        rec = TB.recipes(I, s, w)["this_week"]
        r3[idx] = apply_week(I, rec["ranked"], s, idx, rows, r3m)
        e3[idx] = apply_week(I, rec["unranked"], s, idx, rows, r3m)
        specs[f"{s}|{w}"] = rec
        fits[f"{s}|{w}"] = m
        if w == weeks[-1][1] or w % 6 == 0:
            print(mode, s, w, f"{time.time() - t0:.0f}s", flush=True)
    out = {"mode": mode, "coef": coef, "specs": specs, "weeks": [list(x) for x in weeks]}
    if mode == "ret" and not until:
        # the as-of-latest-week export pieces for Task 3: trained on every graded week of the frame
        s, w = weeks[-1]
        nxt = (s, w + 1)
        out["latest"] = {"as_of": list(weeks[-1]), "for_week": list(nxt), "R3m": TB.fit_r3m(I, *nxt),
                         "recipes": TB.recipes(I, *nxt), "last_scored_fit": fits[f"{s}|{w}"]}
    tag = "" if not until else f"_until_{until[0]}_{until[1]}"
    np.savez_compressed(OUT / f"walk_{mode}{tag}.npz", r3m=r3m, r3=r3, e3=e3, meta=json.dumps(out))
    k = ~np.isnan(r3)
    for n, a in (("R3m", r3m), ("R3", r3), ("E3", e3)):
        kk = k & ~np.isnan(a) & ~np.isnan(published[n])
        print(f"{mode}: {n} rebuilt v published: rows {int(kk.sum())}, max |diff| {float(np.max(np.abs(a - published[n])[kk])):.3g}, "
              f"one side only {int((k & (np.isnan(a) != np.isnan(published[n]))).sum())}", flush=True)


# ------------------------------------------------------------------------------------------------ scoring
def cluster_se(d, cl):
    u, inv = np.unique(cl, return_inverse=True)
    if len(u) < 2:
        return None
    sums = np.bincount(inv, weights=d - d.mean())
    return math.sqrt(float((sums ** 2).sum())) / len(d) * math.sqrt(len(u) / (len(u) - 1))


def cmp(F, a, b, mask=None):
    """Paired MAE, a = control, b = variant (gain + = b better): {season: {...}}, SE clustered by team-game."""
    per = {}
    for s in T:
        k = F["season"] == s
        if mask is not None:
            k = k & mask
        n = int(k.sum())
        if not n:
            continue
        ea, eb = np.abs(a[k] - F["y"][k]), np.abs(b[k] - F["y"][k])
        d = ea - eb
        se = cluster_se(d, F["cluster"][k])
        g = float(d.mean())
        per[s] = {"gain": g, "se": se, "n": n, "mae_a": float(ea.mean()), "mae_b": float(eb.mean()),
                  "pct": g / float(ea.mean()) if ea.mean() else None,
                  "z": (0.0 if g == 0 else None) if not se else g / se}
    return per


def pick(F, num, pool):
    """Pick-right on close pairs (control numbers within CLOSE), paired against the control: {season: {gain = the
    variant's rate minus the control's, se by season-week, n pairs, mae_a = control rate, mae_b = variant rate}}."""
    base, y, sw = F["control"], F["y"], F["sw"]
    per_sw = {}
    for q in np.unique(sw):
        m = np.where((sw == q) & pool)[0]
        if len(m) < 2:
            continue
        i, j = np.triu_indices(len(m), 1)
        i, j = m[i], m[j]
        c = np.abs(base[i] - base[j]) <= FR.CLOSE
        i, j = i[c], j[c]
        if not len(i):
            continue
        dy = y[i] - y[j]
        hit = lambda p: np.where(((p[i] - p[j]) == 0) | (dy == 0), 0.5, (np.sign(p[i] - p[j]) == np.sign(dy)).astype(float))  # noqa: E731
        hc, hv = hit(base), hit(num)
        per_sw[int(q)] = (float((hv - hc).sum()), len(i), float(hc.sum()), float(hv.sum()))
    per = {}
    for s in T:
        qs = [v for q, v in per_sw.items() if q // 100 == s]
        if not qs:
            continue
        D, N = sum(v[0] for v in qs), sum(v[1] for v in qs)
        g = D / N
        G = len(qs)
        se = math.sqrt(sum((v[0] - v[1] * g) ** 2 for v in qs)) / N * math.sqrt(G / (G - 1)) if G > 1 else None
        per[s] = {"gain": g, "se": se, "n": N, "mae_a": sum(v[2] for v in qs) / N, "mae_b": sum(v[3] for v in qs) / N,
                  "z": (0.0 if g == 0 else None) if not se else g / se}
    return per


def fitted_add(F, p, r):
    """rb_measure.fitted_add on the frame's rows: p + b x r, b the walk-forward LAD slope through the origin of
    (y - p) on r over earlier rows with r > 0 (0 under ADD_MIN such rows)."""
    out, bs = p.copy(), {}
    k = r > 0
    for q in np.unique(F["sw"]):
        past = k & (F["sw"] < q)
        if past.sum() < ADD_MIN:
            continue
        qq, wt = ((F["y"] - p)[past] / r[past]), r[past]
        o = np.argsort(qq, kind="stable")
        cw = np.cumsum(wt[o])
        b = float(qq[o][np.searchsorted(cw, cw[-1] / 2.0)])
        bs[int(q)] = b
        rows = F["sw"] == q
        out[rows] = np.maximum(p[rows] + b * r[rows], 0.0)
    return out, bs


def ls_add(F, r):
    """research_gap_hunt's rb_return_add: served + g x om_ret, g the least-squares slope of the miss on om_ret over
    earlier rows (200+), clipped to [0, 1]."""
    sv = F["control"]
    d = F["y"] - sv
    out, gs = sv.copy(), {}
    for q in np.unique(F["sw"]):
        past = F["sw"] < q
        g = 0.0
        if past.sum() >= 200:
            x = r[past] - r[past].mean()
            g = float(np.clip((x * (d[past] - d[past].mean())).sum() / max((x * x).sum(), 1e-9), 0.0, 1.0))
        gs[int(q)] = g
        rows = F["sw"] == q
        out[rows] = np.maximum(sv[rows] + g * r[rows], 0.0)
    return out, gs


def pz(P, per):
    p = P.pooled(per)
    return p


def fm(p, pct=True):
    if not p or not p.get("n"):
        return "-"
    z = p.get("z")
    zs = "n/a" if z is None else f"{z:+.1f}"
    if pct:
        return f"{100 * (p.get('pct') or 0):+.2f}% (z {zs})"
    return f"{100 * p['gain']:+.2f} pts (z {zs})"


def report(record=False):
    FR.private()
    import protocol as P
    import own_views as OV
    import train_blend as TB
    I, om_full, R, key = inputs()
    M = I.M
    Z = np.load(FR.FRAME, allow_pickle=True)
    F = {k: Z[k] for k in Z.files}
    row = F["row"]
    n = len(row)
    r = np.nan_to_num(F["om_ret"])
    assert np.allclose(np.nan_to_num(om_full[row]), r)
    W = {}
    for m in MODES:
        f = OUT / f"walk_{m}.npz"
        if f.exists():
            z = np.load(f, allow_pickle=True)
            W[m] = {"r3m": z["r3m"], "r3": z["r3"], "e3": z["e3"], "meta": json.loads(str(z["meta"]))}
    lw, champ, fresh, e3s = F["lean_w"], F["champ"], F["fresh"], F["e3s"]

    def lean(raw):
        return np.maximum((1.0 - lw) * raw + lw * champ, 0.0)

    def serve(r3_full):
        sr = FR.shifts(M, r3_full, np)
        raw = np.where(fresh, np.maximum(r3_full + sr, 0.0)[row], e3s)
        return lean(raw), raw

    # ---- parity: the no-input rebuild against the published series, and the control against itself
    control = F["control"]
    b = W["base"]
    par = {}
    for nm, a, pub in (("R3m", b["r3m"][row], F["r3m"]), ("R3", b["r3"][row], F["r3"]), ("E3", b["e3"][row], F["e3"])):
        k = ~np.isnan(a) & ~np.isnan(pub)
        dd = np.abs(a - pub)[k]
        par[nm] = {"rows": int(k.sum()), "max_diff": float(dd.max()), "mean_abs_diff": float(dd.mean()),
                   "rows_over_1e-6": int((dd > 1e-6).sum()), "one_side_only": int((np.isnan(a) != np.isnan(pub)).sum()),
                   "weeks_over_1e-6": sorted({f"{s}|{w}" for s, w in zip(F["season"][k][dd > 1e-6].tolist(), F["week"][k][dd > 1e-6].tolist())})[:40]}
    base_served, base_raw = serve(b["r3"])
    par["served_rebuilt_v_control"] = {"max_diff": float(np.max(np.abs(base_served - control))),
                                       "rows_over_1e-6": int((np.abs(base_served - control) > 1e-6).sum()),
                                       "mae_rebuilt": float(np.mean(np.abs(base_served - F["y"]))),
                                       "mae_control": float(np.mean(np.abs(control - F["y"])))}
    pub_served, pub_raw = serve(I.wf("R3"))
    par["served_from_published_r3_v_control"] = float(np.max(np.abs(pub_served - control)))
    assert par["served_from_published_r3_v_control"] == 0.0, par
    print(json.dumps(par, indent=1), flush=True)

    # ---- variants
    V, RAW, extra = {"control": control}, {"control": F["raw"]}, {}
    V["rebuilt_no_input"], RAW["rebuilt_no_input"] = base_served, base_raw       # the machinery's own noise floor
    if "ret" in W:
        V[PRIMARY], RAW[PRIMARY] = serve(W["ret"]["r3"])
        # today's stack weights and shifts (the base walk's specs reproduce the published R3) on the new member
        specs = b["meta"]["specs"]
        r3w0 = np.full(M.n, np.nan)
        for s, w in frame_weeks():
            idx = np.where(M.test(s, w))[0]
            r3w0[idx] = apply_week(I, specs[f"{s}|{w}"]["ranked"], s, idx, TB.hist_rows(I, idx), W["ret"]["r3m"])
        chk = np.full(M.n, np.nan)
        for s, w in frame_weeks()[::12]:         # the same helper on the base member: must give the base R3
            idx = np.where(M.test(s, w))[0]
            chk[idx] = apply_week(I, specs[f"{s}|{w}"]["ranked"], s, idx, TB.hist_rows(I, idx), b["r3m"])
        kk = ~np.isnan(chk)
        par["w0_helper_on_base_member"] = float(np.max(np.abs(chk - b["r3"])[kk]))
        RAW["r3m_ret_w0_rb"] = np.where(fresh, np.maximum(r3w0[row] + F["shift_r3"], 0.0), e3s)
        V["r3m_ret_w0_rb"] = lean(RAW["r3m_ret_w0_rb"])
        ra, bs1 = fitted_add(F, RAW[PRIMARY], r)
        RAW["r3m_ret_plus_add_rb"], V["r3m_ret_plus_add_rb"] = ra, lean(ra)
        extra["r3m_ret_plus_add_rb"] = {"b_first": next(iter(bs1.values()), None), "b_last": bs1[max(bs1)], "b_min": min(bs1.values()), "b_max": max(bs1.values())}
    if "shuf" in W:
        V["r3m_shuf_rb"], RAW["r3m_shuf_rb"] = serve(W["shuf"]["r3"])
    if "zero" in W:
        V["break_om_ret_zeroed"], RAW["break_om_ret_zeroed"] = serve(W["zero"]["r3"])
    ra, bs = fitted_add(F, F["raw"], r)
    RAW["served_add_rb"], V["served_add_rb"] = ra, lean(ra)
    extra["served_add_rb"] = {"b_last": bs[max(bs)], "b_min": min(bs.values()), "b_max": max(bs.values())}
    V["served_add_ls_rb"], gs = ls_add(F, r)
    extra["served_add_ls_rb"] = {"g_last": gs[max(gs)], "g_min": min(gs.values()), "g_max": max(gs.values())}

    # ---- views
    ret = r >= FR.RETURNER
    lead, top = F["lead"], F["top24"]
    ev = {}
    for e in ("qb_change", "teammate_out", "returner", "new_team"):
        ev[e] = np.array([bool(OV.events(R.get(k) or {}).get(e)) for k in F["key"]])
    views = [("All RB rows", np.ones(n, bool)), ("Returners (om_ret >= 0.5), the targeted rows", ret),
             ("No return points (om_ret 0)", r <= 0), ("om_ret 0 to 0.5", (r > 0) & (r < 0.5)),
             ("om_ret 0.5 to 1.33", (r >= 0.5) & (r < 4 / 3)), ("om_ret 1.33 to 2.67", (r >= 4 / 3) & (r < 8 / 3)),
             ("om_ret 2.67+ (40+ return yards a game)", r >= 8 / 3),
             ("Lead back", lead), ("Backup", ~lead), ("Returners, lead back", ret & lead), ("Returners, backup", ret & ~lead),
             ("Top 24", top), ("Top 24, returners", top & ret), ("Outside the top 24", ~top),
             ("Fresh rank", fresh), ("No fresh rank", ~fresh), ("Fresh rank, returners", fresh & ret),
             ("Event: QB change", ev["qb_change"]), ("Event: teammate out", ev["teammate_out"]),
             ("Event: back from an absence", ev["returner"]), ("Event: new team", ev["new_team"])]
    reg = P.Registry(REG)
    sound = reg.entry(IDEA, PRIMARY)["spec"].split("SOUND: ")[1].split(" FRAME ")[0].strip()
    res = {}
    for name, p in V.items():
        per = cmp(F, control, p)
        pool = P.pooled(per)
        perr = cmp(F, control, p, ret)
        sub = dict(P.pooled(perr))
        pk_all, pk_top = pick(F, p, np.ones(n, bool)), pick(F, p, top)
        per24 = cmp(F, control, p, top)
        entry = reg.entry(IDEA, name) if name in VARIANTS else None
        v = P.verdict(per, subset=sub, sound=sound, registry_entry=entry) if name in VARIANTS else P.verdict(per, subset=sub, sound=sound)
        rule = P.verdict(per, subset=sub, sound=sound)       # the rule alone, before the registry's primary-only gate
        d = p - control
        share = lambda k, q=p: float((F["y"][k] > q[k]).mean()) if k.any() else None  # noqa: E731
        res[name] = {
            "n": n, "mae_control": float(np.mean(np.abs(control - F["y"]))), "mae": float(np.mean(np.abs(p - F["y"]))),
            "pooled": pool, "seasons": per, "won_or_tied": sum(1 for s in per if P.wins_or_ties(per[s])),
            "returners": sub, "returners_seasons": perr,
            "pick_right_all": {"pooled": P.pooled(pk_all), "seasons": pk_all},
            "pick_right_top24": {"pooled": P.pooled(pk_top), "seasons": pk_top},
            "top24": {"pooled": P.pooled(per24), "seasons": per24},
            "views": {lab: (lambda c: dict(P.pooled(c)))(cmp(F, control, p, m)) for lab, m in views},
            "share_above": {lab: {"control": share(m, control), "variant": share(m), "n": int(m.sum())} for lab, m in views[:13]},
            "share_above_returners_seasons": {s: {"control": share(ret & (F["season"] == s), control), "variant": share(ret & (F["season"] == s))} for s in T},
            "moved_0.5": int((np.abs(d) >= 0.5).sum()), "moved_1": int((np.abs(d) >= 1.0).sum()),
            "largest_up": float(d.max()), "largest_down": float(d.min()), "mean_move": float(d.mean()),
            "mean_move_returners": float(d[ret].mean()), "extra": extra.get(name),
            "verdict": {k: v.get(k) for k in ("verdict", "adopt", "path", "guard", "season_guard", "season_block", "two_se", "small_win",
                                              "reasons", "watch", "expected_realised", "realised_factor", "registry", "rule", "wins_or_ties", "seasons_needed")},
            "rule_alone": {k: rule.get(k) for k in ("verdict", "adopt", "path", "guard", "expected_realised")}}
    for nm in ("control",):
        assert res[nm]["pooled"]["gain"] == 0.0 and all(x["gain"] == 0.0 for x in res[nm]["seasons"].values()), "control is not 0"
        assert all(x["gain"] == 0.0 for x in res[nm]["pick_right_all"]["seasons"].values())
    # the fitted om_ret coefficient, by season
    coefs = {}
    for m in ("ret", "shuf"):
        if m in W:
            c = W[m]["meta"]["coef"]
            coefs[m] = {str(s): float(np.mean([v for k, v in c.items() if k.startswith(f"{s}|")])) for s in T}
            coefs[m]["first"], coefs[m]["last"] = c[next(iter(c))], c[list(c)[-1]]
            coefs[m]["min"], coefs[m]["max"] = min(c.values()), max(c.values())
    # rank member's stack weight, by season (mean of the six split-side weights' last entry)
    wts = {}
    for m in ("base", "ret", "shuf"):
        if m in W:
            sp = W[m]["meta"]["specs"]
            wts[m] = {str(s): float(np.mean([np.mean([side[-1] for split in v["ranked"]["weights"] for side in split])
                                              for k, v in sp.items() if k.startswith(f"{s}|")])) for s in T}
    # member alone on the returners: the share above
    mem = {}
    for m in ("base", "ret", "shuf"):
        if m in W:
            a = W[m]["r3m"][row]
            k = ret & ~np.isnan(a)
            mem[m] = {"returners_share_above": float((F["y"][k] > a[k]).mean()), "returners_mae": float(np.abs(a - F["y"])[k].mean()),
                      "all_mae": float(np.nanmean(np.abs(a - F["y"]))), "n": int(k.sum())}

    # ---- the primary's bars
    bars = None
    if PRIMARY in res:
        pr = res[PRIMARY]
        a_ok = bool(pr["verdict"]["adopt"])
        zb = [pr["pick_right_all"]["pooled"]["z"], pr["pick_right_top24"]["pooled"]["z"]]
        b_ok = all(z is not None and z >= -1 for z in zb)
        zc = pr["top24"]["pooled"]["z"]
        c_ok = zc is not None and zc >= -1
        lab = views[1][0]
        sh = pr["share_above"][lab]
        if pr["verdict"]["path"] == "sound" or (not a_ok and pr["rule_alone"]["path"] in (None, "sound")):
            plc = res.get("r3m_shuf_rb", {}).get("returners", {}).get("gain")
            d_parts = {"returners_gain": pr["returners"]["gain"], "placebo_returners_gain": plc,
                       "share_control": sh["control"], "share_variant": sh["variant"]}
            d_ok = plc is not None and pr["returners"]["gain"] > plc and abs(sh["variant"] - 0.5) < abs(sh["control"] - 0.5)
            d_applies = pr["verdict"]["path"] == "sound"
        else:
            d_parts, d_ok, d_applies = {"share_control": sh["control"], "share_variant": sh["variant"]}, True, False
        bars = {"a_protocol_verdict": {"ok": a_ok, "verdict": pr["verdict"]["verdict"], "path": pr["verdict"]["path"], "guard": pr["verdict"]["guard"]},
                "b_pick_right": {"ok": b_ok, "z_all": zb[0], "z_top24": zb[1]},
                "c_top24_mae": {"ok": c_ok, "z": zc},
                "d_sound_only": {"ok": bool(d_ok), "applies": d_applies, **d_parts}}
        bars["pass"] = bool(a_ok and b_ok and c_ok and (d_ok or not d_applies))
    out = {"head": "origin/blend-train ca55a27d5e0a", "fields_version": 21, "n": n, "returners_n": int(ret.sum()), "parity": par,
           "variants": res, "coef": coefs, "rank_stack_weight": wts, "member_alone": mem, "bars": bars, "sound": sound,
           "break_changes_primary": (None if "break_om_ret_zeroed" not in res or PRIMARY not in res else
                                     {"primary_pooled_gain": res[PRIMARY]["pooled"]["gain"], "break_pooled_gain": res["break_om_ret_zeroed"]["pooled"]["gain"],
                                      "primary_returners_gain": res[PRIMARY]["returners"]["gain"], "break_returners_gain": res["break_om_ret_zeroed"]["returners"]["gain"],
                                      "rows_differ": int((np.abs(V[PRIMARY] - V["break_om_ret_zeroed"]) > 1e-9).sum())})}
    (OUT / "score.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    if PRIMARY in V:
        np.savez_compressed(OUT / "primary_rows.npz", key=F["key"], season=F["season"], week=F["week"], pid=F["pid"], y=F["y"],
                            control=control, primary=V[PRIMARY], primary_raw=RAW[PRIMARY], r3m_new=W["ret"]["r3m"][row],
                            r3_new=W["ret"]["r3"][row], r3m_published=F["r3m"], r3_published=F["r3"], om_ret=F["om_ret"],
                            lean_w=lw, fresh=fresh, top24=top, lead=lead)
        (OUT / "primary_latest_fit.json").write_text(json.dumps(W["ret"]["meta"].get("latest"), indent=1) + "\n")
    md = tables(out, views, P)
    (OUT / "score.md").write_text(md)
    print(md)
    if record:
        for name in VARIANTS:
            if name == "l2_ret_rb":
                reg.record(IDEA, name, {"not_run": L2_NOT_RUN, "summary": "not run: " + L2_NOT_RUN})
                continue
            x = res[name]
            pk, pt = x["pick_right_all"]["pooled"], x["pick_right_top24"]["pooled"]
            summ = (f"n {n}; served MAE {x['mae_control']:.4f} -> {x['mae']:.4f}; pooled {fm(x['pooled'])}, won/tied {x['won_or_tied']}/6; "
                    f"seasons % {', '.join(f'{100 * (x['seasons'][s]['pct'] or 0):+.2f}' for s in T)}; returners {fm(x['returners'])} n {x['returners']['n']}; "
                    f"pick-right all {fm(pk, False)} pairs {pk['n']}, top 24 {fm(pt, False)} pairs {pt['n']}; top-24 MAE {fm(x['top24']['pooled'])}; "
                    f"rule alone: {x['rule_alone']['verdict']} ({x['rule_alone']['path']}); verdict: {x['verdict']['verdict']}"
                    + (f"; bars a/b/c/d {bars['a_protocol_verdict']['ok']}/{bars['b_pick_right']['ok']}/{bars['c_top24_mae']['ok']}/{bars['d_sound_only']['ok']}"
                       f" -> {'PASS (wired OFF)' if bars['pass'] else 'NOT ADOPTED'}" if name == PRIMARY else ""))
            reg.record(IDEA, name, {"summary": summ, "n": n, "pooled": x["pooled"], "won_or_tied": x["won_or_tied"],
                                    "seasons": {str(s): {k: x["seasons"][s][k] for k in ("gain", "se", "z", "pct", "n")} for s in x["seasons"]},
                                    "returners": x["returners"], "pick_right_all": pk, "pick_right_top24": pt, "top24_mae": x["top24"]["pooled"],
                                    "verdict": x["verdict"], "rule_alone": x["rule_alone"], "bars": bars if name == PRIMARY else None,
                                    "rule": P.RULE})
        print("recorded", len(VARIANTS), "result lines in", REG)


def tables(o, views, P):
    res, L = o["variants"], []
    names = [k for k in res if k != "control"]
    L.append("| Variant | Role | Served MAE | Miss size: pooled, seasons equal (z) | Won/tied | Pick-right, all RB close pairs (z) | Pick-right, top 24 (z) | Top-24 MAE (z) | Returners (z) | Rows moved 0.5+ | Largest move | Rule alone | Verdict |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    role = lambda k: "PRIMARY" if k == PRIMARY else ("diagnostic" if k in VARIANTS else "check, not registered")  # noqa: E731
    for k in ["control"] + names:
        x = res[k]
        L.append(f"| {k} | {'control' if k == 'control' else role(k)} | {x['mae']:.4f} | {fm(x['pooled'])} | {x['won_or_tied']}/6 | {fm(x['pick_right_all']['pooled'], False)} | "
                 f"{fm(x['pick_right_top24']['pooled'], False)} | {fm(x['top24']['pooled'])} | {fm(x['returners'])} | {x['moved_0.5']} | "
                 f"{x['largest_up']:+.2f} / {x['largest_down']:+.2f} | {x['rule_alone']['verdict']} ({x['rule_alone']['path']}) | {x['verdict']['verdict']} |")
    L.append("| l2_ret_rb | diagnostic | not run | | | | | | | | | | not run |")
    for title, get, pct in (("Miss size (served MAE gain, % of the control's error; z)", lambda x: x["seasons"], True),
                            ("Returners (om_ret >= 0.5): MAE gain (%; z)", lambda x: x["returners_seasons"], True),
                            ("Top 24: MAE gain (%; z)", lambda x: x["top24"]["seasons"], True),
                            ("Pick-right, all RB close pairs: points of rate against the control (z)", lambda x: x["pick_right_all"]["seasons"], False),
                            ("Pick-right, top-24 close pairs: points of rate against the control (z)", lambda x: x["pick_right_top24"]["seasons"], False)):
        L += ["", f"**{title}, season by season**", "", "| Variant | " + " | ".join(str(s) for s in T) + " | Pooled, seasons equal |", "|---|" + "---|" * (len(T) + 1)]
        for k in names:
            per = get(res[k])
            per = {int(s): v for s, v in per.items()}
            L.append(f"| {k} | " + " | ".join(fm(per.get(s), pct) for s in T) + f" | {fm(P.pooled(per), pct)} |")
    c = res["control"]
    L += ["", "**Control rates and rows**", "", "| | " + " | ".join(str(s) for s in T) + " |", "|---|" + "---|" * len(T)]
    L.append("| Rows | " + " | ".join(str(c["seasons"][s]["n"]) for s in T) + " |")
    L.append("| Control MAE | " + " | ".join(f"{c['seasons'][s]['mae_a']:.3f}" for s in T) + " |")
    L.append("| Close pairs, all RB (control pick-right) | " + " | ".join(f"{c['pick_right_all']['seasons'][s]['n']} ({100 * c['pick_right_all']['seasons'][s]['mae_a']:.1f}%)" for s in T) + " |")
    L.append("| Close pairs, top 24 (control pick-right) | " + " | ".join(f"{c['pick_right_top24']['seasons'][s]['n']} ({100 * c['pick_right_top24']['seasons'][s]['mae_a']:.1f}%)" for s in T) + " |")
    L += ["", "**Views: MAE gain against the number served today, pooled with the seasons equal (z)**", "", "| Rows | n | " + " | ".join(names) + " |", "|---|---|" + "---|" * len(names)]
    for lab, _ in views:
        L.append(f"| {lab} | {res['control']['views'][lab]['n']} | " + " | ".join(fm(res[k]["views"][lab]) for k in names) + " |")
    L += ["", "**Share of rows scoring above the number**", "", "| Rows | n | control | " + " | ".join(names) + " |", "|---|---|---|" + "---|" * len(names)]
    for lab, _ in views[:13]:
        sc = res["control"]["share_above"][lab]
        L.append(f"| {lab} | {sc['n']} | {100 * sc['control']:.1f}% | " + " | ".join(f"{100 * res[k]['share_above'][lab]['variant']:.1f}%" for k in names) + " |")
    L += ["", "**Returners' share above the number, season by season**", "", "| Variant | " + " | ".join(str(s) for s in T) + " |", "|---|" + "---|" * len(T)]
    L.append("| control | " + " | ".join(f"{100 * res['control']['share_above_returners_seasons'][s]['control']:.1f}%" for s in T) + " |")
    for k in names:
        L.append(f"| {k} | " + " | ".join(f"{100 * res[k]['share_above_returners_seasons'][s]['variant']:.1f}%" for s in T) + " |")
    L += ["", "**The fitted om_ret coefficient in the rank member (points per return point a game; mean of the weekly fits) and the rank member's stack weight**", "",
          "| | " + " | ".join(str(s) for s in T) + " | first fit | latest fit |", "|---|" + "---|" * (len(T) + 2)]
    for m, lab in (("ret", "om_ret coefficient, primary"), ("shuf", "om_ret coefficient, placebo")):
        if m in o["coef"]:
            L.append(f"| {lab} | " + " | ".join(f"{o['coef'][m][str(s)]:+.3f}" for s in T) + f" | {o['coef'][m]['first']:+.3f} | {o['coef'][m]['last']:+.3f} |")
    for m, lab in (("base", "rank member's mean stack weight, today"), ("ret", "... with om_ret in the member"), ("shuf", "... placebo")):
        if m in o["rank_stack_weight"]:
            L.append(f"| {lab} | " + " | ".join(f"{o['rank_stack_weight'][m][str(s)]:.3f}" for s in T) + " | | |")
    L += ["", "Rank member alone on the returners: " + "; ".join(f"{m}: {100 * v['returners_share_above']:.1f}% above, MAE {v['returners_mae']:.3f} (all ranked rows {v['all_mae']:.3f})" for m, v in o["member_alone"].items())]
    L += ["", "Bars: `" + json.dumps(o["bars"], default=str) + "`", "", "Break (om_ret zeroed at scoring): `" + json.dumps(o["break_changes_primary"]) + "`",
          "", "Parity: `" + json.dumps(o["parity"]) + "`"]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "walk":
        walk(a[1], (int(a[2]), int(a[3])) if len(a) > 3 else None)
    else:
        report(record="--record" in a)
