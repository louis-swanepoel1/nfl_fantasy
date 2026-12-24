"""The re-check's runs (see recheck.py): frame, next, stack. Offline, numpy."""
from __future__ import annotations

import gzip
import importlib.util
import json
import shutil
import sys
from collections import Counter, defaultdict

import numpy as np

import protocol as P
from recheck import CACHE, HERE, NEXT_W, REG, REPORTS, SCRIPTS, SRC, STACK_W, VALS

POS = ("RB", "WR", "TE")
ROWS = "research_later_weeks_rows.json.gz"
MEAN = "research_ros_stack_mean.json.gz"
PPG = "research_ros_stack_ppg.json.gz"


def _gz(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def frame():
    """The own_model frame with the Blend's level, next-week and neutral numbers (the same file names the original
    scripts read, in this worktree's .cache)."""
    rs = _gz(SRC / ROWS)
    vals, info = {}, {}
    for f in sorted(VALS.glob("vals_*.json")):
        d = json.loads(f.read_text())
        vals.update(d["vals"])
        info[f.stem] = d["info"]
    out, mean, why = [], {}, Counter()
    kept, n_own, n_blend, cmp = Counter(), 0, 0, defaultdict(list)
    for r in rs:
        v = vals.get(f"{r['s']}|{r['w0']}|{r['key']}")
        if v is None:
            why["origin week 2 (no export: the Blend has no graded week before it)" if r["w0"] == 2 else "no Blend row"] += 1
            continue
        if not v["L"] or v["L"][0] is None or v["neu"][0] is None:
            why["no level or neutral number"] += 1
            continue
        q = dict(r, L=v["L"][0], neutral=v["neu"][0], N=v["N"][0] if v["N"] else None, own=[r["L"], r["N"], r["neutral"]])
        out.append(q)
        kept[(r["pos"], r["s"])] += 1
        if str(r["i0"]) not in mean:
            mean[str(r["i0"])] = [v["L"][1], v["N"][1] if v["N"] else None, v["neu"][1], v["L"][0]]
            n_own += r["N"] is None
            n_blend += q["N"] is None
            cmp[r["pos"]].append((r["L"], q["L"], r["neutral"], q["neutral"], r["N"] if r["N"] is not None else r["L"],
                                  q["N"] if q["N"] is not None else q["L"], v["L"][1], v["neu"][1]))
    CACHE.mkdir(exist_ok=True)
    (CACHE / ROWS).write_bytes(gzip.compress(json.dumps(out).encode()))
    (CACHE / MEAN).write_bytes(gzip.compress(json.dumps(mean).encode()))
    shutil.copyfile(SRC / PPG, CACHE / PPG)
    st = {"rows_own_frame": len(rs), "rows_kept": len(out), "player_origins": len(mean), "dropped": dict(why),
          "graded_h2_5": sum(1 for r in out if r["h"] in (2, 3, 4, 5)),
          "next_is_level": {"own": int(n_own), "blend": int(n_blend)},
          "by_pos_season": {f"{p}|{s}": n for (p, s), n in sorted(kept.items())}, "members": {}}
    for p, xs in cmp.items():
        a = np.array(xs)
        st["members"][p] = {"origins": len(xs), "corr_level": round(float(np.corrcoef(a[:, 0], a[:, 1])[0, 1]), 4),
                            "corr_neutral": round(float(np.corrcoef(a[:, 2], a[:, 3])[0, 1]), 4),
                            "corr_next": round(float(np.corrcoef(a[:, 4], a[:, 5])[0, 1]), 4),
                            "corr_next_minus_neutral": round(float(np.corrcoef(a[:, 4] - a[:, 2], a[:, 5] - a[:, 3])[0, 1]), 4),
                            "sd_next_minus_neutral": {"own": round(float((a[:, 4] - a[:, 2]).std()), 3), "blend": round(float((a[:, 5] - a[:, 3]).std()), 3)},
                            "mean": {"own_L": round(float(a[:, 0].mean()), 3), "blend_L": round(float(a[:, 1].mean()), 3),
                                     "blend_neutral": round(float(a[:, 3].mean()), 3), "blend_L_mean": round(float(a[:, 6].mean()), 3),
                                     "blend_neutral_mean": round(float(a[:, 7].mean()), 3)}}
    st["fit_info"] = {k: {w: {x: i.get(x) for x in ("rows", "next", "neutral", "no_next_row", "skip", "warnings")} for w, i in v.items()} for k, v in info.items()}
    (REPORTS / "later_weeks_blend_frame.json").write_text(json.dumps(st, indent=1))
    print(json.dumps({k: v for k, v in st.items() if k != "fit_info"}, indent=1))


def _pick(R, v, base):
    """Pick-right on same-origin, same-position pairs whose base values are within 10% (derive3's)."""
    og = defaultdict(list)
    for i in range(len(R["y"])):
        og[(int(R["s"][i]), int(R["w0"][i]), str(R["pos"][i]))].append(i)
    pa, pb, pw = [], [], []
    for (s, w0, _), ii in sorted(og.items()):
        ii = np.array(ii)
        cv = base[ii]
        a, b = np.triu_indices(len(ii), 1)
        hi = np.maximum(cv[a], cv[b])
        ok = (hi > 0) & (np.abs(cv[a] - cv[b]) <= 0.10 * hi)
        pa.append(ii[a[ok]]); pb.append(ii[b[ok]]); pw.append(np.full(int(ok.sum()), s * 100 + w0))
    pa, pb = np.concatenate(pa), np.concatenate(pb)
    pw = np.unique(np.concatenate(pw), return_inverse=True)[1]
    sy = np.sign(R["ybar"][pa] - R["ybar"][pb])

    def hits(x):
        sv = np.sign(x[pa] - x[pb])
        return np.where((sv == 0) | (sy == 0), 0.5, (sv == sy).astype(float))
    out = {}
    for nm, m in [("all", np.ones(len(pa), bool)), ("starter_pairs", R["start"][pa] & R["start"][pb])] + [(p, R["pos"][pa] == p) for p in POS]:
        dd = (hits(v) - hits(base))[m]
        per = np.bincount(pw[m], weights=dd, minlength=pw.max() + 1)
        nw = int((np.bincount(pw[m], minlength=pw.max() + 1) > 0).sum())
        se = float(np.sqrt((per ** 2).sum() * nw / max(nw - 1, 1)) / max(m.sum(), 1))
        out[nm] = {"pairs": int(m.sum()), "rate_base": round(float(hits(base)[m].mean()), 4), "gain_pts": round(100 * float(dd.mean()), 3),
                   "z": None if se == 0 else round(float(dd.mean() / se), 2)}
    return out


def _moves(R, v, base):
    out = {}
    for p in POS:
        m = (R["pos"] == p) & R["start"]
        d = np.abs(v - base)[m]
        t3 = t12 = no = 0
        for w0 in sorted(set(R["w0"][R["s"] == P.CURRENT].tolist())):
            ii = np.where((R["s"] == P.CURRENT) & (R["w0"] == w0) & (R["pos"] == p))[0]
            o, q = ii[np.argsort(-base[ii], kind="stable")], ii[np.argsort(-v[ii], kind="stable")]
            no += 1
            t3 += int(list(o[:3]) != list(q[:3]))
            t12 += int(list(o[:12]) != list(q[:12]))
        out[p] = {"starter_mean_abs": round(float(d.mean()), 3), "p95": round(float(np.quantile(d, .95)), 3), "max": round(float(d.max()), 3),
                  "starter_mean_signed": round(float((v - base)[m].mean()), 3),
                  "rest_mean_abs": round(float(np.abs(v - base)[(R["pos"] == p) & ~R["start"]].mean()), 3),
                  "origins_2026": no, "top3_changed": t3, "top12_changed": t12}
    return out


def _score(NW, RS, F, R, v, base, sound, entry, objective):
    """One fixed variant: v and base are per player-origin values (held flat over his graded weeks)."""
    g, n, y = R["g"], R["n"], R["y"]
    e0, e1 = base * n - y, v * n - y
    per_r = {s: RS.cmp_rows(e0, e1, R["cl"], R["s"] == s) for s in RS.SEASONS}
    ver_r = P.verdict(per_r, RS.cmp_rows(e0, e1, R["cl"], R["start"]), sound, registry_entry=entry if objective == "ros" else P._ABSENT)
    per_w = NW.per_season(F, base[g], v[g])
    ver_w = P.verdict(per_w, NW.pooled_cmp(F, base[g], v[g], F["start"]), sound, registry_entry=entry if objective == "weekly" else P._ABSENT)
    cells = {"RB": R["pos"] == "RB", "WR": R["pos"] == "WR", "TE": R["pos"] == "TE", "starters": R["start"], "rest": ~R["start"],
             **{f"{p} starters": (R["pos"] == p) & R["start"] for p in POS}}
    return {"weekly": NW.summ(ver_w), "ros": NW.summ(ver_r),
            "weekly_cells": {c: RS.short(NW.pooled_cmp(F, base[g], v[g], m[g])) for c, m in cells.items()},
            "ros_cells": {c: RS.short(RS.cmp_rows(e0, e1, R["cl"], m)) for c, m in cells.items()},
            "pick_right": _pick(R, v, base), "moves": _moves(R, v, base),
            "mae": {"weekly_base": round(float(np.abs(base[g] - F["y"]).mean()), 4), "ros_base": round(float(np.abs(e0).mean()), 3)}}


def _line(r, obj):
    a = r[obj]
    return (f"{obj} {a['pct']:+.3f}% z {a['z']}, {a['wins_or_ties']} of 6, 2026 z {a['seasons'][P.CURRENT][1]}, starters z {a['starters'][1]}; "
            f"TE {r[obj + '_cells']['TE'][0]:+.3f}% z {r[obj + '_cells']['TE'][1]}; other objective "
            f"{r['ros' if obj == 'weekly' else 'weekly']['pct']:+.3f}% z {r['ros' if obj == 'weekly' else 'weekly']['z']}; pick-right "
            f"{r['pick_right']['all']['gain_pts']:+.2f} pts z {r['pick_right']['all']['z']}; adopt {a['adopt']} "
            f"({a['path'] or a['registry'] or '; '.join(a['reasons'])})")


def _rosstack():
    spec = importlib.util.spec_from_file_location("rosstack_derive", SCRIPTS / "dev" / "rosstack" / "derive.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def next():       # noqa: A001
    import derive as D
    import derive2 as D2
    D.REG = D2.REG = REG
    D.CACHE = CACHE
    D.OUT = REPORTS / "later_weeks_blend_next.json"
    D2.OUT = REPORTS / "later_weeks_blend_next_cells.json"
    D.main()
    D2.main()
    RS = _rosstack()
    reg = P.Registry(REG)
    F = D.load()
    R = D.ros_frame(F)
    ctrl = 0.5 * R["N"] + 0.5 * R["neu"]
    out = {}
    for nm, wm in (("derived_fixed", NEXT_W), ("te_only_fixed", dict(NEXT_W, RB=0.5, WR=0.5)), ("rbwr_only_fixed", dict(NEXT_W, TE=0.5))):
        a = np.array([wm[p] for p in R["pos"]])
        out[nm] = _score(D, RS, F, R, a * R["N"] + (1 - a) * R["neu"], ctrl, D.SOUND, reg.entry("next_blend_fixed", nm), "weekly")
        if reg.entry("next_blend_fixed", nm)["result"] is None:
            reg.record("next_blend_fixed", nm, {"summary": _line(out[nm], "weekly")})
        print(nm, _line(out[nm], "weekly"))
    (REPORTS / "later_weeks_blend_next_fixed.json").write_text(json.dumps(out, indent=1, default=float))


def stack():
    spec = importlib.util.spec_from_file_location("rosstack_derive3", SCRIPTS / "dev" / "rosstack" / "derive3.py")
    D3 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(D3)
    D, NW = D3.D, D3.D.NW
    D.REG = REG
    D.CACHE = NW.CACHE = CACHE
    D3.OUT = REPORTS / "later_weeks_blend_stack.json"
    D3.main()
    reg = P.Registry(REG)
    F = NW.load()
    R = NW.ros_frame(F)
    rs = _gz(CACHE / ROWS)
    i0 = {(r["s"], r["w0"], r["key"]): (r["i0"], r["n_prior"]) for r in rs}
    mf = _gz(CACHE / MEAN)
    keys = [i0[(int(a), int(b), str(c))] for a, b, c in zip(R["s"], R["w0"], R["key"])]
    M = [mf[str(i)] for i, _ in keys]
    Lm = np.array([m[0] for m in M])
    Nm = np.array([m[1] if m[1] is not None else m[0] for m in M])
    neum = np.array([m[2] for m in M])
    S = np.where(np.array([q for _, q in keys]) >= 2, R["savg"], Lm)
    X = np.stack([Nm, neum, S], axis=1)
    ctrl = 0.5 * Nm + 0.5 * neum
    wp = np.array([NEXT_W[p] for p in R["pos"]])
    nxt = wp * Nm + (1 - wp) * neum
    fixed = X @ np.array(STACK_W)
    c = STACK_W[2]
    out = {}
    for nm, v, base in (("stack_fixed", fixed, ctrl), ("stack_fixed_vs_next_on", fixed, nxt),
                        ("stack_on_next_split", (1 - c) * nxt + c * S, ctrl)):
        out[nm] = _score(NW, D, F, R, v, base, D.SOUND, reg.entry("stack_blend_fixed", nm), "ros")
    out["stack_on_next_split"]["vs_stack_fixed"] = _score(NW, D, F, R, (1 - c) * nxt + c * S, fixed, D.SOUND, P._ABSENT, "ros")
    out["next_on_mean_basis_vs_control"] = _score(NW, D, F, R, nxt, ctrl, D.SOUND, P._ABSENT, "ros")
    E = D.loss(X, R["n"], R["y"])
    rc = NW.codes(R["cl"])
    vpos, picks = D.nested(E, rc, R["s"], X, ctrl, cell=R["pos"])
    out["by_position_nested"] = dict(_score(NW, D, F, R, vpos, ctrl, D.SOUND, reg.entry("stack_blend_fixed", "by_position_nested"), "ros"), picks=picks)
    for nm in ("stack_fixed", "stack_fixed_vs_next_on", "stack_on_next_split", "by_position_nested"):
        if reg.entry("stack_blend_fixed", nm)["result"] is None:
            reg.record("stack_blend_fixed", nm, {"summary": _line(out[nm], "ros")})
        print(nm, _line(out[nm], "ros"))
    print("split vs fixed", _line(out["stack_on_next_split"]["vs_stack_fixed"], "ros"))
    print("next on, mean basis", _line(out["next_on_mean_basis_vs_control"], "ros"))
    (REPORTS / "later_weeks_blend_stack_fixed.json").write_text(json.dumps(out, indent=1, default=float))
