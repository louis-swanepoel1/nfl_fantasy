#!/usr/bin/env python3
"""rainx.py: rain as an input to WR's and TE's median-regression member (L2). reports/research_rain_blend.md.
Offline, numpy. Owner, 19 Dec 2026 (option card): "Rain history + WR/TE input".

    rainx.py register                       # the idea, its one primary and the diagnostics, before any scoring
    rainx.py measure MAT WF                 # step 2: catching, targets, yards, TDs, points v served, by rain band
    rainx.py walk POS MAT WF OUT.npz V...   # L2 walked forward 2021-26 under each variant (and "control")
    rainx.py score MAT WF DIR [--record]    # paired verdicts on the served number, pick-right on close calls

MAT, WF: a matrices folder (mat_<POS>.npz, dev/bakeoff/data.py) and a walk-forward folder (<POS>.json.gz) built by
the training job's own code. The member walk is scripts/dev/wrfix/l2walk.py's: refits at Weeks 2, 6, 10, 14 of each
target season on the graded rows before it, the season's frozen penalty, blend_model.L2_PENALTY's multipliers, the
training ramp weights; the control is fitted the same way, so it scores exactly 0 against itself. A variant reaches
the served number at the member's weight in the recipe, x (1 - lean weight): served + wt x (variant - control)."""
import gzip
import json
import math
import sys
from pathlib import Path

import numpy as np

SCRIPTS = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(SCRIPTS), str(SCRIPTS / "dev" / "bakeoff"), str(Path(__file__).parent)]
import blend_model as BM  # noqa: E402
import data as D  # noqa: E402
import engines as E  # noqa: E402
import hist as H  # noqa: E402
import protocol as P  # noqa: E402

REG = SCRIPTS.parent / "reports" / "registry" / "research_rain_blend.jsonl"
TARGETS = (2021, 2022, 2023, 2024, 2025, 2026)
REFIT = (2, 6, 10, 14)
LIGHT_PEN = 0.01
ALT = {"WR": "E4", "TE": "E6", "RB": "E3"}
LV = {"WR": "om_xpts_cq", "TE": "om_xpts_q", "RB": "om_xpts_cq"}
XT = {"WR": "om_xtgt_cq", "TE": "om_xtgt_q", "RB": "om_xtgt_cq"}
TOP = {"WR": 24, "TE": 12, "RB": 24}
POOL = {"WR": 48, "TE": 24, "RB": 36}      # close calls: both among the week's top POOL by our number, within CLOSE
CLOSE = 2.0
IDEA = "WR and TE rain input (median-regression member)"
SOUND = ("rain of 1+ mm an hour cuts WR and TE catch rates by 4-5 points (z -3.2, -2.6; reports/research_rain.md); "
         "the kickoff hour's rain is forecast before the game")
SPECS = {
    "rain1_xtgt_lvl": (True, "PRIMARY, WR and TE together: two derived inputs in L2, [rain_mm >= 1.0] x the Base model's expected "
                             "targets (WR om_xtgt_cq, TE om_xtgt_q) and [rain_mm >= 1.0] x his level (blend_model._LV), each at the light "
                             "penalty (lambda/100); rain_mm = precipitation in the hour ending at the kickoff hour (Open-Meteo archive; "
                             "0 under a dome or closed roof; missing = the training fill); this week only. Judged per position on the "
                             "served number (served + member weight x (variant - control)); targeted rows = 1+ mm rows; adopted at a "
                             "position only on that position's protocol.verdict"),
    "rain1_catch": (False, "[rain_mm >= 1.0] x expected targets x his career catch rate (p_catch_rate_c): expected catches lost"),
    "heavy_xtgt_lvl": (False, "the primary's two inputs with the flag at 2.5+ mm (heavy only)"),
    "rain2band_lvl": (False, "two bands x level: [0.1 <= rain_mm < 1] x level and [rain_mm >= 1] x level"),
    "game3_xtgt_lvl": (False, "the primary's two inputs with the flag on the game's three hours (mean hour >= 1.0 mm) in place of "
                              "the kickoff hour: as-played, not forecastable to the hour; a ceiling"),
    "rb_rain_imp": (False, "RB, member only: [rain_mm >= 0.1] x the team's implied total in RB's L2 at the light penalty"),
}


def x_of(M, name):
    j = M.ci.get(name)
    return M.X[:, j].astype(np.float64) if j is not None else M.L[:, M.legacy.index(name)].astype(np.float64)


def rain_of(M):
    """(kickoff-hour mm, game mean mm an hour, snow flag, indoor flag) per row; NaN where the game is unread."""
    h = H.load()
    ind = set(h["indoor"])
    k, g, sn, indoor = (np.full(M.n, np.nan) for _ in range(4))
    for i, gid in enumerate(M.game):
        gid = str(gid)
        if gid in ind:
            k[i], g[i], sn[i], indoor[i] = 0.0, 0.0, 0.0, 1.0
        elif gid in h["games"]:
            r = h["games"][gid]
            k[i], g[i], indoor[i] = r[0], r[1] / 3.0, 0.0
            sn[i] = float(H.band(r) == "snow")
    return k, g, sn, indoor


def flag(v, lo, hi=None):
    f = (v >= lo) if hi is None else ((v >= lo) & (v < hi))
    return np.where(np.isnan(v), np.nan, f.astype(float))


def extras(M, pos, name):
    k, g, _sn, _ind = rain_of(M)
    lv, xt = x_of(M, LV[pos]), x_of(M, XT[pos])
    if name == "control":
        return {}
    if name == "rain1_xtgt_lvl":
        return {"rn1t_x": flag(k, 1.0) * xt, "rn1_x": flag(k, 1.0) * lv}
    if name == "rain1_catch":
        return {"rn1c_x": flag(k, 1.0) * xt * x_of(M, "p_catch_rate_c")}
    if name == "heavy_xtgt_lvl":
        return {"rnht_x": flag(k, 2.5) * xt, "rnh_x": flag(k, 2.5) * lv}
    if name == "rain2band_lvl":
        return {"rnl_x": flag(k, 0.1, 1.0) * lv, "rn1_x": flag(k, 1.0) * lv}
    if name == "game3_xtgt_lvl":
        return {"rg1t_x": flag(g, 1.0) * xt, "rg1_x": flag(g, 1.0) * lv}
    if name == "rb_rain_imp":
        return {"rri_x": flag(k, 0.1) * x_of(M, "implied")}
    raise KeyError(name)


def wf_of(wf, pos):
    return json.load(gzip.open(Path(wf) / f"{pos}.json.gz"))


def walk(M, pos, lam, extra):
    X, cols = M.X, list(M.cols)
    if extra:
        X = np.column_stack([X] + [v.astype(np.float32) for v in extra.values()])
        cols += list(extra)
    pm = dict(BM.L2_PENALTY.get(pos) or {}, **{c: LIGHT_PEN for c in extra})
    pv = np.array([float(pm.get(c, 1.0)) for c in cols])
    out = np.full(M.n, np.nan)
    coef = {}
    for s in TARGETS:
        for i, w0 in enumerate(REFIT):
            w1 = REFIT[i + 1] if i + 1 < len(REFIT) else 99
            tr = M.before(s, w0)
            te = (M.season == s) & (M.week >= w0) & (M.week < w1)
            if not te.any() or tr.sum() < 500:
                continue
            w = E.norm_w(D.ramp_weights(M.season[tr], M.week[tr], s))
            Pp = E.Prep(X[tr], w)
            pen = lam[s] * pv[Pp.keep]
            m = E.lad(Pp.Z, M.y[tr], w, [pen], E.ridge(Pp.Z, M.y[tr], w, [4.0 * pen]))[0]
            out[te] = np.maximum(E.lin(m, Pp.apply(X[te])), 0.0)
            if extra:      # the fitted effect of each new input, in points per unit of the raw column
                kept = [c for c, kp in zip(cols, Pp.keep) if kp]
                b = np.asarray(m[1]).ravel()
                for c in extra:
                    if c in kept:
                        j = kept.index(c)
                        coef[f"{s}|{w0}|{c}"] = float(b[j] / Pp.sd[Pp.keep][j])
        print(pos, s, "done", flush=True)
    return out, coef


def do_walk(pos, mat, wf, dest, names):
    M = D.Mat(pos, root=mat)
    lam = {int(s): json.loads(v)["lam"] for s, v in wf_of(wf, pos)["params"]["L2"].items()}
    res = {"key": np.array([f"{s}|{w}|{p}" for s, w, p in zip(M.season, M.week, M.pid)])}
    coefs = {}
    for v in names:
        res[v], coefs[v] = walk(M, pos, lam, extras(M, pos, v))
        np.savez(dest, **res)
    Path(str(dest) + ".coef.json").write_text(json.dumps(coefs, indent=0, sort_keys=True))


def frame(pos, mat, wf):
    """The graded rows with the served number rebuilt as research_strong_wind.measure and dev/mccgap/gap.py do:
    the rank recipe (R3) where it differs from the rank-free one, else the rank-free one, each plus its walk-forward
    median shift, leaned toward the Base model by blend_model.lean_weight_for."""
    M = D.Mat(pos, root=mat)
    S = wf_of(wf, pos)["series"]
    key = np.array([f"{s}|{w}|{p}" for s, w, p in zip(M.season, M.week, M.pid)])
    get = lambda n: np.array([S[n].get(k, np.nan) for k in key], float)  # noqa: E731
    alt, r3, l2 = get(ALT[pos]), get("R3"), get("L2")
    ch = get("champ") if "champ" in S else M.champ.copy()
    ch = np.where(np.isnan(ch), M.champ, ch)
    ok = M.graded & np.isin(M.season, TARGETS) & ~np.isnan(alt)
    use = ~np.isnan(r3) & (np.abs(r3 - alt) > 1e-12)
    sw = M.season * 100 + M.week
    raw = np.full(M.n, np.nan)
    r3f = np.where(np.isnan(r3), alt, r3)
    for q in np.unique(sw[ok]):
        te, tr = ok & (sw == q), ok & (sw < q)
        sa = float(np.median((M.y - alt)[tr])) if tr.sum() > 300 else 0.0
        sr = float(np.median((M.y - r3f)[tr])) if tr.sum() > 300 else 0.0
        raw[te] = np.where(use[te], np.maximum(r3[te] + sr, 0.0), np.maximum(alt[te] + sa, 0.0))
    names = [c for c in ("qb_good_delta", "q_swap", "om_newqb", "om_ret") if c in M.ci or c in M.legacy]
    cols = {c: x_of(M, c) for c in names}
    imp = x_of(M, "implied")
    lw = np.zeros(M.n)
    for i in np.where(ok)[0]:
        row = {c: (None if np.isnan(v[i]) else float(v[i])) for c, v in cols.items()}
        lw[i] = BM.lean_weight_for(None if np.isnan(imp[i]) else float(imp[i]), pos, row)
    served = np.where(np.isnan(ch), raw, np.maximum((1 - lw) * raw + lw * ch, 0.0))
    wt = {"WR": np.where(use, 0.425, 0.5), "TE": np.where(use, 0.25, 1.0 / 3.0), "RB": np.zeros(M.n)}[pos] * (1 - lw)
    k, g, sn, ind = rain_of(M)
    top = np.zeros(M.n, bool)
    pool = np.zeros(M.n, bool)
    for q in np.unique(sw[ok]):
        m = np.where(ok & (sw == q))[0]
        o = m[np.argsort(-served[m], kind="stable")]
        top[o[:TOP[pos]]] = True
        pool[o[:POOL[pos]]] = True
    return dict(M=M, key=key, ok=ok, y=M.y, served=served, l2=l2, wt=wt, k=k, g=g, snow=sn, indoor=ind, top=top,
                pool=pool, sw=sw, season=M.season, cl=M.cluster)


def paired(y, a, b, season, cl, mask):
    ok = mask & ~np.isnan(a) & ~np.isnan(b) & ~np.isnan(y)
    per = {}
    for s in TARGETS:
        kk = ok & (season == s)
        n = int(kk.sum())
        if n < 20:
            continue
        ea, eb = np.abs(a[kk] - y[kk]), np.abs(b[kk] - y[kk])
        d = ea - eb
        u, inv = np.unique(cl[kk], return_inverse=True)
        sums = np.bincount(inv, weights=d - d.mean())
        se = math.sqrt(float((sums ** 2).sum())) / n * math.sqrt(len(u) / max(len(u) - 1, 1))
        per[s] = {"gain": float(d.mean()), "se": se, "n": n, "mae_a": float(ea.mean()), "mae_b": float(eb.mean()),
                  "pct": float(d.mean() / ea.mean()), "z": (float(d.mean() / se) if se else 0.0)}
    if not per:
        return None
    # pooled: every row, clustered
    ea, eb = np.abs(a[ok] - y[ok]), np.abs(b[ok] - y[ok])
    d = ea - eb
    u, inv = np.unique(cl[ok], return_inverse=True)
    sums = np.bincount(inv, weights=d - d.mean())
    se = math.sqrt(float((sums ** 2).sum())) / len(d) * math.sqrt(len(u) / max(len(u) - 1, 1))
    return {"per": per, "pct": float(d.mean() / ea.mean()), "z": float(d.mean() / se) if se else 0.0, "n": int(ok.sum()),
            "mae_a": float(ea.mean()), "mae_b": float(eb.mean()), "gain": float(d.mean()), "se": se,
            "won": sum(1 for v in per.values() if v["gain"] >= 0)}


def cell(c):
    return "n/a" if c is None else f"{100 * c['pct']:+.2f}% (z {c['z']:+.1f}, n {c['n']})"


def pick_right(F, num, mask_row=None):
    """Close calls: pairs of the same week, both in the pool, whose numbers before the change are within CLOSE
    points; right = the one `num` ranks higher scored more (a tie in either counts half). (rate %, pairs)."""
    hit = tot = 0.0
    base = F["served"]
    for q in np.unique(F["sw"][F["ok"]]):
        m = np.where(F["ok"] & (F["sw"] == q) & F["pool"] & ~np.isnan(num))[0]
        if len(m) < 2:
            continue
        i, j = np.triu_indices(len(m), 1)
        i, j = m[i], m[j]
        c = np.abs(base[i] - base[j]) <= CLOSE
        if mask_row is not None:
            c &= mask_row[i] | mask_row[j]
        i, j = i[c], j[c]
        dn, dy = num[i] - num[j], F["y"][i] - F["y"][j]
        r = np.where((dn == 0) | (dy == 0), 0.5, (np.sign(dn) == np.sign(dy)).astype(float))
        hit += float(r.sum())
        tot += len(r)
    return (100 * hit / tot if tot else float("nan")), int(tot)


def score(mat, wf, d, record):
    reg = P.Registry(REG)
    d = Path(d)
    for pos in ("WR", "TE"):
        F = frame(pos, mat, wf)
        z = np.load(d / f"l2_{pos}.npz", allow_pickle=True)
        ix = {k: i for i, k in enumerate(z["key"])}
        j = np.array([ix[k] for k in F["key"]])
        c0 = z["control"][j]
        ok, y, sv = F["ok"], F["y"], F["served"]
        wet = ok & (F["k"] >= 1.0)
        print(f"\n### {pos}: rows {int(ok.sum())}, 1+ mm rows {int(wet.sum())}; served MAE {np.abs(sv - y)[ok].mean():.4f}; "
              f"control L2 (4-weekly) MAE {np.nanmean(np.abs(c0 - y)[ok]):.4f}, the job's weekly L2 {np.nanmean(np.abs(F['l2'] - y)[ok]):.4f}\n")
        print("| Variant | Role | Served: pooled | Won/tied | 2021 .. 2026 (%) | 2026 | 1+ mm rows | Top rows | Top rows in 1+ mm | Member alone | Pick-right, close calls | Pick-right, a 1+ mm player | Verdict |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for v in [n for n in z.files if n not in ("key", "control")]:
            new = np.maximum(sv + F["wt"] * (z[v][j] - c0), 0.0)
            c = paired(y, sv, new, F["season"], F["cl"], ok)
            t = paired(y, sv, new, F["season"], F["cl"], wet)
            tp = paired(y, sv, new, F["season"], F["cl"], ok & F["top"])
            tw = paired(y, sv, new, F["season"], F["cl"], wet & F["top"])
            mem = paired(y, c0, z[v][j], F["season"], F["cl"], ok)
            sub = None if t is None else {"gain": t["gain"], "se": t["se"], "z": t["z"], "n": t["n"]}
            vd = P.verdict(c["per"], subset=sub, sound=SOUND, registry_entry=reg.entry(IDEA, v))
            p0, n0 = pick_right(F, sv)
            p1, _ = pick_right(F, new)
            q0, m0 = pick_right(F, sv, wet)
            q1, _ = pick_right(F, new, wet)
            s26 = c["per"].get(2026, {"pct": 0.0, "z": 0.0})
            seas = " ".join(f"{100 * c['per'][s]['pct']:+.2f}" for s in TARGETS if s in c["per"])
            why = vd["path"] or ("no path: " + ("; ".join(vd["reasons"]) or str(vd.get("registry"))))
            print(f"| {v} | {'primary' if SPECS[v][0] else 'diagnostic'} | {100 * c['pct']:+.3f}% (z {c['z']:+.1f}); MAE {c['mae_a']:.4f} -> {c['mae_b']:.4f} | "
                  f"{c['won']}/{len(c['per'])} | {seas} | {100 * s26['pct']:+.2f}% (z {s26['z']:+.1f}) | {cell(t)} | {cell(tp)} | {cell(tw)} | "
                  f"{100 * mem['pct']:+.3f}% (z {mem['z']:+.1f}) | {p0:.2f}% -> {p1:.2f}% ({n0} pairs) | {q0:.2f}% -> {q1:.2f}% ({m0} pairs) | {why} |")
            dlt = (new - sv)[wet]
            print(f"|   moves on 1+ mm rows: mean {dlt.mean():+.3f}, top rows {(new - sv)[wet & F['top']].mean():+.3f} points; share of 1+ mm rows above the number "
                  f"{100 * (y > sv)[wet].mean():.1f}% -> {100 * (y > new)[wet].mean():.1f}% | | | | | | | | | | | | |")
            if record:
                reg.record(IDEA, v, {"pos": pos, "pooled_pct": c["pct"], "z": c["z"], "won": c["won"], "seasons": {str(s): [x["pct"], x["z"], x["n"]] for s, x in c["per"].items()},
                                     "targeted": None if t is None else {"pct": t["pct"], "z": t["z"], "n": t["n"]}, "pick_right": [p0, p1, n0],
                                     "pick_right_wet": [q0, q1, m0], "path": vd["path"]})
    f = d / "l2_RB.npz"
    if f.exists():
        M = D.Mat("RB", root=mat)
        z = np.load(f, allow_pickle=True)
        ok = M.graded & np.isin(M.season, TARGETS)
        k = rain_of(M)[0]
        for v in [n for n in z.files if n not in ("key", "control")]:
            c = paired(M.y, z["control"], z[v], M.season, M.cluster, ok)
            t = paired(M.y, z["control"], z[v], M.season, M.cluster, ok & (k >= 0.1))
            print(f"\nRB {v} (the member alone; it carries about 4% of RB's stack): {cell(c)}; rain rows {cell(t)}; seasons "
                  + " ".join(f"{100 * c['per'][s]['pct']:+.2f}" for s in TARGETS if s in c["per"]))
            if record:
                reg.record(IDEA, v, {"pos": "RB", "member_pct": c["pct"], "z": c["z"], "rain_rows": {"pct": t["pct"], "z": t["z"], "n": t["n"]}})


def measure(mat, wf):
    names = ("indoor", "none", "light", "moderate", "heavy", "snow", "1+ mm", "game 1+ mm")
    for pos in ("WR", "TE", "RB"):
        F = frame(pos, mat, wf)
        M, ok, y, sv = F["M"], F["ok"], F["y"], F["served"]
        k, g = F["k"], F["g"]
        sn = F["snow"] == 1
        B = {"indoor": F["indoor"] == 1, "none": (F["indoor"] == 0) & (k < 0.1) & ~sn, "light": (k >= 0.1) & (k < 1) & ~sn,
             "moderate": (k >= 1) & (k < 2.5) & ~sn, "heavy": (k >= 2.5) & ~sn, "snow": sn, "1+ mm": (k >= 1) & ~sn,
             "game 1+ mm": (g >= 1) & ~sn}
        tg, rc, yd, td = M.part("y_tgt"), M.part("y_rec"), M.part("y_rec_yd"), M.part("y_rec_td") + M.part("y_rush_td")
        xt, cr = x_of(M, XT[pos]), x_of(M, "p_catch_rate_c")
        read = ok & ~np.isnan(k)
        dry = read & B["none"]

        def diff(v, m, w=None):
            """mean of v on m minus on dry rows, z clustered by team-game (weights w: target-weighted)."""
            w = np.ones(M.n) if w is None else w
            if not (dry & ~m).any():
                return 0.0, 0.0
            kk = (m | dry) & ~np.isnan(v) & (w > 0)
            x = m[kk].astype(float)
            vv, ww, cl = v[kk], w[kk], F["cl"][kk]
            m1, m0 = np.average(vv[x == 1], weights=ww[x == 1]), np.average(vv[x == 0], weights=ww[x == 0])
            infl = np.where(x == 1, ww * (vv - m1) / ww[x == 1].sum(), -ww * (vv - m0) / ww[x == 0].sum())
            u, inv = np.unique(cl, return_inverse=True)
            se = math.sqrt(float((np.bincount(inv, weights=infl) ** 2).sum()))
            return m1 - m0, (m1 - m0) / se if se else 0.0
        print(f"\n### {pos} ({int(read.sum())} graded rows with the weather read, 2021-26)\n\n| Band | Rows | Share | Top rows | Catch rate | v his own rate, against dry | Targets v expected | against dry | Yards a target | against dry | TDs a game | against dry | Points - number | against dry | Above the number |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for n in names:
            m = read & B[n]
            if m.sum() < 5:
                continue
            tgm = m & (tg > 0)
            crd = diff(np.where(tg > 0, rc / np.where(tg > 0, tg, 1) - cr, np.nan), m, np.where(np.isnan(tg), 0, tg))
            txd, ypd, tdd, ptd = diff(tg - xt, m), diff(np.where(tg > 0, yd / np.where(tg > 0, tg, 1), np.nan), m, np.where(np.isnan(tg), 0, tg)), diff(td, m), diff(y - sv, m)
            f = (lambda t: "" if n == "none" else f"{t[0]:+.2f} (z {t[1]:+.1f})")
            fp = (lambda t: "" if n == "none" else f"{100 * t[0]:+.1f} pts (z {t[1]:+.1f})")
            print(f"| {n} | {int(m.sum())} | {100 * m.sum() / read.sum():.1f}% | {int((m & F['top']).sum())} | {100 * rc[tgm].sum() / tg[tgm].sum():.1f}% | {fp(crd)} | "
                  f"{np.nanmean((tg - xt)[m]):+.2f} | {f(txd)} | {yd[tgm].sum() / tg[tgm].sum():.2f} | {f(ypd)} | {np.nanmean(td[m]):.3f} | {f(tdd)} | "
                  f"{np.nanmean((y - sv)[m]):+.2f} | {f(ptd)} | {100 * (y > sv)[m].mean():.1f}% |")
        for nm, mm in (("top rows", F["top"]), ("2026", F["season"] == 2026)):
            w1 = read & B["1+ mm"] & mm
            if w1.sum() >= 5:
                kk = dry & mm
                print(f"| 1+ mm, {nm} | {int(w1.sum())} | | | | | | | | | | | {np.nanmean((y - sv)[w1]):+.2f} (dry {np.nanmean((y - sv)[kk]):+.2f}) | | {100 * (y > sv)[w1].mean():.1f}% (dry {100 * (y > sv)[kk].mean():.1f}%) |")


def register():
    reg = P.Registry(REG)
    for v, (prim, spec) in SPECS.items():
        reg.register(IDEA, v, spec, primary=prim)
    print("registered", len(SPECS), "->", REG)


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if x != "--record"]
    if a[0] == "register":
        register()
    elif a[0] == "walk":
        do_walk(a[1], a[2], a[3], a[4], a[5:])
    elif a[0] == "score":
        score(a[1], a[2], a[3], "--record" in sys.argv)
    elif a[0] == "measure":
        measure(a[1], a[2])
