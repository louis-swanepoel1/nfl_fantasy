#!/usr/bin/env python3
"""research_rz_weight_score.py: measure, register and score for research_rz_weight.py (offline, numpy).
Run through `python scripts/research_rz_weight.py measure | register | score`."""
from __future__ import annotations

import json
import pickle
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import research_rz_weight as R  # noqa: E402
from sources import ROOT  # noqa: E402

T = list(range(2021, 2027))
POS3 = R.POS3
CANDS = ["rz", "gl", "rzw_c20", "rzw_c10", "rzw_c5", "rzw_t20", "rzw_t10", "rzw_t5", "rzw_ez", "rzw_sh20",
         "rzw_sh10", "rzw_sh5", "rzw_csh10", "rzw_csh5", "rzw_tsh10", "rzw_ezsh", "rzw_x10", "rzw_xc10", "rzw_xt10"]
RB_ONLY = ["rzw_v10", "rzw_v10k", "rzw_v10f"]
SERVED_W = 0.6      # the RB stack's rough weight on the Base member (0.48 lead backs to 0.82), for the served view
RB_FRAME = Path(R.os.environ.get("RZW_RB_FRAME") or ROOT / ".claude/worktrees/rbmate/.cache/rbmate/frame.pkl")
if not RB_FRAME.exists():
    RB_FRAME = ROOT.parent / "rbmate/.cache/rbmate/frame.pkl"


def col(rows, name):
    return np.array([float(r.get(name) or 0.0) for r in rows])


def slope(x, e, cl):
    """OLS slope of e on x (both centred), cluster-robust SE."""
    xc, ec = x - x.mean(), e - e.mean()
    sxx = float((xc * xc).sum())
    if sxx <= 0:
        return 0.0, None
    b = float((xc * ec).sum() / sxx)
    u = xc * (ec - b * xc)
    _, inv = np.unique(cl, return_inverse=True)
    g = np.bincount(inv, weights=u)
    se = float(np.sqrt((g * g).sum()) / sxx)
    return b, (b / se if se else None)


def resid(y, X):
    Z = np.column_stack([np.ones(len(y))] + list(X))
    return y - Z @ np.linalg.lstsq(Z, y, rcond=None)[0]


def paired(ea, eb, cl):
    """Gain of b over a in absolute error (+ = b better), clustered."""
    d = np.abs(ea) - np.abs(eb)
    if not len(d):
        return {"n": 0}
    _, inv = np.unique(cl, return_inverse=True)
    g, n = np.bincount(inv, weights=d), len(d)
    se = float(np.sqrt(((g - d.mean() * np.bincount(inv)) ** 2).sum()) / n) if len(g) > 1 else None
    return {"n": int(n), "gain": round(float(d.mean()), 4), "se": se and round(se, 4),
            "z": round(float(d.mean() / se), 2) if se else None,
            "pct": round(float(d.mean() / np.abs(ea).mean()), 4), "mae_a": round(float(np.abs(ea).mean()), 4)}


def rb_served(rows):
    """The served RB number of the mate-out frame (walk-forward Blend with every layer), joined on the rows."""
    A = pickle.loads(RB_FRAME.read_bytes())
    key = {(int(s), int(w), str(p)): float(v) for s, w, p, v, k in
           zip(A["season"], A["week"], A["pid"], A["served"], A["k"]) if k and np.isfinite(v)}
    return np.array([key.get((r["season"], r["week"], str(r.get("gsis"))), np.nan) if r["pos"] == "RB" else np.nan
                     for r in rows])


def setup(log=print):
    import calibrate as C
    rows, st = R.load_rows(log)
    D = C.Data(rows, C.opponents())
    base = np.load(R.OUT / "base.npy")
    return rows, D, base, st


def measure(log=print) -> None:
    rows, D, base, st = setup(log)
    served = rb_served(rows)
    td = np.array([r["rzw_td"] if r.get("rzw_td") is not None else np.nan for r in rows], float)
    out = {"stats": st}
    for pos in POS3:
        m = D.graded & np.isin(D.season, T) & (D.pos == pos) & ~np.isnan(base)
        cl = D.cluster[m]
        e = D.actual[m] - base[m]
        tdm = td[m]
        ok = ~np.isnan(tdm)
        rz, gl = col(rows, "rz")[m], col(rows, "gl")[m]
        omtd = col(rows, "om_td")[m]
        sv = served[m]
        okv = ~np.isnan(sv)
        log(f"\n## {pos}: {int(m.sum())} graded rows 2021-26; mean TDs {np.nanmean(tdm):.3f}; Base MAE {np.abs(e).mean():.3f}"
            + (f"; served rows {int(okv.sum())}, served MAE {np.abs(D.actual[m][okv] - sv[okv]).mean():.3f}" if pos == "RB" else ""))
        log("| Column | mean | corr with next-game TDs | TDs per SD beyond Base+rz+gl+TD history (z) | points per SD beyond the Base number (z) "
            "| walk-forward gain on the Base number" + (" | points per SD beyond the served number (z) |" if pos == "RB" else " |"))
        log("|---|---|---|---|---|---|" + ("---|" if pos == "RB" else ""))
        tr = resid(tdm[ok], [base[m][ok], rz[ok], gl[ok], omtd[ok]])
        out[pos] = {}
        for c in CANDS + (RB_ONLY if pos == "RB" else []):
            x = col(rows, c)[m]
            sd = x.std() or 1.0
            z = (x - x.mean()) / sd
            r_td = float(np.corrcoef(x[ok], tdm[ok])[0, 1]) if x.std() else 0.0
            b_td, z_td = slope(z[ok], tr, cl[ok])
            b_e, z_e = slope(z, e, cl)
            # walk-forward: the residual's slope on earlier seasons, applied to the next (2022-26)
            ea, eb, cc = [], [], []
            ss = D.season[m]
            for Y in T[1:]:
                a, t = ss < Y, ss == Y
                bb, _ = slope(x[a], e[a], cl[a])
                adj = bb * (x[t] - x[a].mean()) + e[a].mean() * 0
                ea.append(e[t]); eb.append(e[t] - adj); cc.append(cl[t])
            g = paired(np.concatenate(ea), np.concatenate(eb), np.concatenate(cc))
            line = (f"| {c} | {x.mean():.3f} | {r_td:+.3f} | {b_td:+.4f} ({z_td:+.1f}) | {b_e:+.3f} ({z_e:+.1f}) "
                    f"| {100 * g['pct']:+.2f}% (z {g['z']}) |")
            rec = {"mean": float(x.mean()), "sd": float(sd), "corr_td": r_td, "td_sd": b_td, "td_z": z_td,
                   "pts_sd": b_e, "pts_z": z_e, "wf": g}
            if pos == "RB":
                zz = z[okv]
                b_s, z_s = slope(zz, D.actual[m][okv] - sv[okv], cl[okv])
                line += f" {b_s:+.3f} ({z_s:+.1f}) |"
                rec.update(served_sd=b_s, served_z=z_s)
            out[pos][c] = rec
            log(line)
    (R.OUT / "measure.json").write_text(json.dumps(out, indent=1, default=float))


# ---------------------------------------------------------------------------
# The registered forms (step 3). One idea per position and one for the vacated work; one primary each.
# adds: inputs added to own_model.FEATURES[pos]; drops: inputs removed.
# ---------------------------------------------------------------------------
SOUND = ("Touchdowns are scored from inside the 10, and who gets the ball there is a role a team keeps from week to "
         "week; a player's share of that work is a measured fact about his role that carries and targets alone do "
         "not show.")
SOUND_V = ("When a lead back is out, the carries inside the 10 he had go to the backs who play; the backup's own "
           "history holds none of them in his first games in the role.")


def _v(pos, adds, drops, spec, primary=False):
    return {"pos": pos, "adds": list(adds), "drops": list(drops), "spec": spec, "primary": primary}


def _usage(pos, p):
    """The usage idea's variants at one position (p: the lower-case prefix)."""
    main = "rzw_csh10" if pos == "RB" else "rzw_tsh10"
    what = "inside-10 carries" if pos == "RB" else "inside-10 targets"
    tail = f"; {pos} Base model (own_model.FEATURES), same ridge as every input, rz and gl kept"
    vs = {
        f"{p}_{main[4:]}": _v(pos, [main], [], f"add {main}: his share of his team's {what} over his last "
                              f"{R.SH_WINDOW} played games (this season and last, a played game without one counts 0)"
                              + tail, primary=True),
        f"{p}_sh20": _v(pos, ["rzw_sh20"], [], "add rzw_sh20: his share of his team's red-zone opportunities "
                        "(carries and targets inside the 20), last 8 played games" + tail),
        f"{p}_split10": _v(pos, ["rzw_c10", "rzw_t10"] if pos == "RB" else ["rzw_t10", "rzw_ez"], ["rz", "gl"],
                           "replace rz and gl with " + ("carries and targets inside the 10 a game, separately"
                                                        if pos == "RB" else
                                                        "targets inside the 10 and end-zone targets a game")
                           + f" (last {R.PG_WINDOW} played games); {pos} Base model"),
        f"{p}_x10": _v(pos, ["rzw_xc10" if pos == "RB" else "rzw_xt10"], [],
                       f"add expected {what} a game: his share x his team's a game, last 8" + tail),
        f"{p}_drop": _v(pos, [], ["rz", "gl"], f"drop rz and gl: what today's two inputs add (sign reversed: + = "
                        f"the model is better without them); {pos} Base model"),
    }
    return vs


VARIANTS: dict = {
    "rz_weight_RB": _usage("RB", "rb"), "rz_weight_WR": _usage("WR", "wr"), "rz_weight_TE": _usage("TE", "te"),
    "rz_vacated_RB": {
        "rb_v10f": _v("RB", ["rzw_v10f"], [], "add rzw_v10f: the inside-10 carries a game a back inherits when a "
                      f"teammate back with {int(100 * R.KEY_CSH)}%+ of the carries is expected out (p_play_roles under "
                      "status.OUT_NOW_P), = the out backs' share of the team's inside-10 carries (last 8) x his "
                      "conditional carry share among the backs expected to play x the team's inside-10 carries a "
                      f"game; only in his first games in the role (om_cond_n <= {R.FIRST_GAMES}), else 0; every team; "
                      "RB Base model, same ridge", primary=True),
        "rb_v10k": _v("RB", ["rzw_v10k"], [], "the same without the first-games gate (any om_cond_n)"),
        "rb_v10": _v("RB", ["rzw_v10"], [], "the same for any back out (no 40% bar, no first-games gate)"),
        "rb_keyf": _v("RB", ["rzw_keyf"], [], "control: a plain flag for the same rows as the primary (a 40%+ back "
                      "out, first games), no red-zone sizing: does the size matter or only the event?"),
    },
}
TARGET = {"rz_vacated_RB": "first games after a lead back out (rzw_v10f > 0)"}


def forms() -> dict:
    return VARIANTS


def register(log=print) -> None:
    import protocol as P
    reg = P.Registry(REG_PATH())
    for idea, vs in forms().items():
        for name, v in sorted(vs.items(), key=lambda kv: not kv[1]["primary"]):
            if reg.entry(idea, name) is None:
                reg.register(idea, name, v["spec"], primary=v["primary"])
    log(P.registry_table(reg.path))


def REG_PATH():
    return R.REG


def top_mask(D, base, pos, n):
    m = np.zeros(D.n, bool)
    ok = D.graded & (D.pos == pos) & ~np.isnan(base)
    for s in T:
        for w in np.unique(D.week[ok & (D.season == s)]):
            ix = np.where(ok & (D.season == s) & (D.week == w))[0]
            m[ix[np.argsort(-base[ix])[:n]]] = True
    return m


def score(log=print) -> None:
    import calibrate as C  # noqa: F401
    import own_model as OM
    import own_model_eval as E
    import protocol as P
    rows, D, base, st = setup(log)
    cols = E.Cols(D)
    served = rb_served(rows)
    reg = P.Registry(REG_PATH())
    lvl = np.fmax(np.nan_to_num(D.base), np.nan_to_num(D.recent))
    res = {"stats": st, "variants": {}, "weights": {}}
    ctl = E.walk(D, cols, lambda p: list(OM.FEATURES[p]), positions=POS3)
    cm = ~np.isnan(base)
    res["control_max_abs_diff"] = float(np.nanmax(np.abs(ctl[cm] - base[cm])))
    log(f"control (the same inputs walked again): max |difference| {res['control_max_abs_diff']:.2e}")
    lines = []
    for idea, vs in forms().items():
        for name, v in vs.items():
            pos = v["pos"]
            if reg.entry(idea, name) is None:
                raise SystemExit(f"{idea}/{name} is not registered: run `register` (and commit) before scoring")
            names = [n for n in OM.FEATURES[pos] if n not in v["drops"]] + v["adds"]
            t = time.time()
            pred = E.walk(D, cols, lambda p, names=names, pos=pos: names if p == pos else None, positions=(pos,))
            tab = E.by_pos_season(D, base, pred, positions=(pos,))[pos]
            gm = D.graded & np.isin(D.season, T) & (D.pos == pos) & ~np.isnan(base) & ~np.isnan(pred)
            ea, eb = base - D.actual, pred - D.actual
            if idea == "rz_vacated_RB":
                targ = col(rows, "rzw_v10f") > 0
                tname = TARGET[idea]
            else:
                targ = col(rows, "rzw_sh10") >= R.HEAVY[pos]
                tname = f"heavy red-zone users (rzw_sh10 >= {R.HEAVY[pos]:g})"
            changed = np.abs(np.nan_to_num(pred) - np.nan_to_num(base)) > 0.05
            views = {}
            for label, m in (("targeted", targ), ("top 24", top_mask(D, base, pos, 24)),
                             ("top 12", top_mask(D, base, pos, 12)), ("starters (level 10+)", lvl >= 10),
                             ("moved 0.05+", changed), ("key back out (any game)", col(rows, "rzw_keyout") > 0),
                             ("first games after a lead back out", col(rows, "rzw_v10f") > 0),
                             ("top 24 and targeted", targ & top_mask(D, base, pos, 24))):
                k = gm & m
                d = paired(ea[k], eb[k], D.cluster[k])
                if d["n"]:
                    d["above_before"] = round(float((D.actual[k] > base[k]).mean()), 4)
                    d["above_after"] = round(float((D.actual[k] > pred[k]).mean()), 4)
                    d["mean_move"] = round(float((pred[k] - base[k]).mean()), 3)
                views[label] = d
            sub = views["targeted"]
            vd = P.verdict(tab["seasons"], subset=sub if sub.get("n") else None,
                           sound=SOUND_V if idea == "rz_vacated_RB" else SOUND, registry_entry=reg.entry(idea, name))
            out = {"idea": idea, "pos": pos, "primary": v["primary"], "adds": v["adds"], "drops": v["drops"],
                   "pooled": tab["pooled"], "seasons": {int(k): d for k, d in tab["seasons"].items()},
                   "views": views, "target": tname,
                   "verdict": {k: vd.get(k) for k in ("adopt", "path", "two_se", "small_win", "reasons", "watch",
                                                      "expected_realised", "wins_or_ties", "registry")},
                   "above_all": [round(float((D.actual[gm] > base[gm]).mean()), 4),
                                 round(float((D.actual[gm] > pred[gm]).mean()), 4)]}
            if pos == "RB":     # the served view: the Blend's number moved by the Base member's change x its weight
                k = gm & ~np.isnan(served)
                sv2 = served + SERVED_W * (pred - base)
                out["served_all"] = paired(served[k] - D.actual[k], sv2[k] - D.actual[k], D.cluster[k])
                kt = k & targ
                d = paired(served[kt] - D.actual[kt], sv2[kt] - D.actual[kt], D.cluster[kt])
                if d["n"]:
                    d["above_before"] = round(float((D.actual[kt] > served[kt]).mean()), 4)
                    d["above_after"] = round(float((D.actual[kt] > sv2[kt]).mean()), 4)
                out["served_targeted"] = d
            # the weight: the model fit on every row to date (rank-free inputs), points per unit of the input
            free = [n for n in names if n not in OM.NEEDS]
            m = E.fit_np(D, cols, np.ones(D.n, bool), pos, P.CURRENT, free)
            wt = {}
            k26 = D.graded & (D.season == P.CURRENT) & (D.pos == pos)
            for n in v["adds"] + [x for x in ("rz", "gl") if x in free]:
                j = free.index(n)
                c = float(m["beta"][1 + j] / m["sd"][j])
                x = cols.col(n)
                contrib = c * (x - m["mu"][j])
                nz = k26 & (x != 0)
                wt[n] = {"pts_per_unit": round(c, 3), "std_beta": round(float(m["beta"][1 + j]), 3),
                         "rank": int(1 + sum(abs(b) > abs(m["beta"][1 + j]) for b in m["beta"][1:])), "of": len(free),
                         "mean_abs_pts_2026": round(float(np.abs(contrib[k26]).mean()), 3),
                         "mean_abs_pts_starters": round(float(np.abs(contrib[k26 & (lvl >= 10)]).mean()), 3),
                         "mean_pts_where_nonzero": round(float((c * x[nz]).mean()), 3) if nz.any() else None,
                         "max_abs_pts": round(float(np.abs(contrib[k26]).max()), 3)}
            out["weights"] = wt
            res["variants"][name] = out
            p_ = tab["pooled"]
            ss = " ".join(f"{100 * (tab['seasons'].get(y, {}).get('pct') or 0):+.2f}" for y in T)
            z26 = P._z(tab["seasons"].get(2026))
            line = (f"| {name}{' (primary)' if v['primary'] else ''} | {pos} | {100 * p_['pct']:+.3f}% (z {P._z(p_)}) "
                    f"| {vd['wins_or_ties']}/6 | {ss} | z {z26} | {100 * (sub.get('pct') or 0):+.2f}% (z {sub.get('z')}, n {sub.get('n')}) "
                    f"| {100 * sub.get('above_before', 0):.1f}% -> {100 * sub.get('above_after', 0):.1f}% "
                    f"| {100 * (views['top 24'].get('pct') or 0):+.2f}% (z {views['top 24'].get('z')}) "
                    f"| {'; '.join(f'{n} {w_['pts_per_unit']:+.2f}' for n, w_ in wt.items())} "
                    f"| {vd['path'] or 'fail'} |")
            lines.append(line)
            log(line + f"  ({time.time() - t:.0f}s)")
            if reg.entry(idea, name).get("result") is None:
                reg.record(idea, name, {"pooled_pct": p_.get("pct"), "z": P._z(p_), "adopt": vd["adopt"], "path": vd["path"]})
    head = ("| Variant | Pos | Pooled | W/T | 2021 .. 2026 % | 2026 | Targeted rows | Above our number, targeted "
            "| Top 24 | Weight (points per unit) | Verdict |\n|---|---|---|---|---|---|---|---|---|---|---|")
    (R.OUT / "score.md").write_text(head + "\n" + "\n".join(lines) + "\n")
    R.REPORT_JSON.write_text(json.dumps(E._clean(res), indent=1, default=str))
    log(P.registry_table(reg.path))
