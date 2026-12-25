#!/usr/bin/env python3
"""score.py: step 3 of the RB check-downs research: the pre-registered primary "newqb4_xtgt_served" and its
diagnostics (reg.py, commit f67c5b2f), scored only because the registered gate passed (measure.py, on G2 alone).

  python3 scripts/dev/rbcheck/score.py [--record]     # the scores; --record appends each result to the registry
  python3 scripts/dev/rbcheck/score.py check          # the point-in-time proof of the slope (one mid-2024 week)

Every correction is walk-forward: the slope (or offset) of target week q is fitted on graded flagged rows of weeks
strictly before q. Control = the number it corrects (served, or Base for newqb4_xtgt_base) and scores exactly 0.
Research only: nothing here is read by a build. Writes reports/rb_checkdowns.json (key "score")."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "dev" / "rainx"), str(HERE)]
import flags as FL  # noqa: E402
import pairwise as PW  # noqa: E402
import protocol as P  # noqa: E402
import rainx as RX  # noqa: E402
import reg as R  # noqa: E402

WF = FL.SCRATCH / "splitrebuild/res/HRB/wf"
OUT = ROOT / "reports" / "rb_checkdowns.json"
SERVED_BANDS = ((0, 6), (6, 10), (10, 14), (14, 99))
TOPN = 24
ORDER = [R.PRIMARY, "newqb4_xtgt_firstcareer", "newqb4_xtgt_veteran", "newqb1_xtgt_matonly", "newqb4_flat_passback",
         "newqb4_xtgt_base", "placebo_shift4"]


def wmedian(r, w):
    """The weighted median: the b minimising sum w|r - b| (lowest such b)."""
    o = np.argsort(r, kind="stable")
    c = np.cumsum(w[o])
    return float(r[o][np.searchsorted(c, 0.5 * c[-1])])


def slope_path(y, num, xt, flag, ok, sw, min_rows):
    """{q: (b_q, rows)}: least-absolute-error slope through the origin of (y - num) on xt over ok & flag rows of weeks
    strictly before q; 0 while fewer than min_rows."""
    fit = ok & flag & (xt > 0) & ~np.isnan(num) & ~np.isnan(y)
    out = {}
    for q in np.unique(sw[ok]):
        m = fit & (sw < q)
        n = int(m.sum())
        out[int(q)] = (wmedian((y[m] - num[m]) / xt[m], xt[m]) if n >= min_rows else 0.0, n)
    return out


def flat_path(y, num, flag, ok, sw, min_rows):
    fit = ok & flag & ~np.isnan(num) & ~np.isnan(y)
    out = {}
    for q in np.unique(sw[ok]):
        m = fit & (sw < q)
        n = int(m.sum())
        out[int(q)] = (float(np.median(y[m] - num[m])) if n >= min_rows else 0.0, n)
    return out


def apply(num, path, flag, mult, sw):
    b = np.array([path.get(int(q), (0.0, 0))[0] for q in sw])
    add = np.where(flag, b * np.nan_to_num(mult, nan=0.0), 0.0)
    return np.where(flag, np.maximum(num + add, 0.0), num)


def top_pairs(F, a, b):
    ra, rb = [], []
    for q in np.unique(F["sw"][F["ok"]]):
        m = np.where(F["ok"] & (F["sw"] == q) & ~np.isnan(a) & ~np.isnan(b))[0]
        for i in m[np.argsort(-a[m], kind="stable")][:TOPN]:
            ra.append((int(q), float(a[i]), float(F["y"][i])))
            rb.append((int(q), float(b[i]), float(F["y"][i])))
    return PW.hit_rate(ra), PW.hit_rate(rb)


def changed_pairs(F, a, b, flag):
    """Close pairs (rainx's pool, control numbers within CLOSE) holding a flagged row: how many the candidate orders
    differently, and of those with different scores, won minus lost."""
    ch = won = lost = 0
    for q in np.unique(F["sw"][F["ok"]]):
        m = np.where(F["ok"] & (F["sw"] == q) & F["pool"] & ~np.isnan(a) & ~np.isnan(b))[0]
        if len(m) < 2:
            continue
        i, j = np.triu_indices(len(m), 1)
        i, j = m[i], m[j]
        c = (np.abs(F["served"][i] - F["served"][j]) <= RX.CLOSE) & (flag[i] | flag[j])
        i, j = i[c], j[c]
        sa, sb, sy = np.sign(a[i] - a[j]), np.sign(b[i] - b[j]), np.sign(F["y"][i] - F["y"][j])
        f = sa != sb
        ch += int(f.sum())
        won += int((f & (sy != 0) & (sb == sy)).sum())
        lost += int((f & (sy != 0) & (sa == sy)).sum())
    return {"changed": ch, "won": won, "lost": lost, "net": won - lost}


def pc3(c):
    return None if c is None else [c["pct"], c["z"], c["n"], c["mae_a"], c["mae_b"]]


def floor(y, a, b, flag, ok, pc):
    out = {}
    for tag, c in (("all", np.ones(len(y), bool)), ("pass-catching", pc)):
        for lo, hi in SERVED_BANDS + ((0, 99),):
            m = ok & flag & c & (a >= lo) & (a < hi)
            if m.sum() == 0:
                continue
            out[f"{tag} served {lo}-{hi if hi < 99 else '+'}"] = {
                "n": int(m.sum()), "actual_under5": float((y[m] < 5).mean()), "control_under5": float((a[m] < 5).mean()),
                "candidate_under5": float((b[m] < 5).mean()), "mean_control": float(a[m].mean()),
                "mean_candidate": float(b[m].mean()), "median_actual": float(np.median(y[m])),
                "mean_actual": float(y[m].mean())}
    return out


def run(F, name, a, b, flag, path, cells, pc, entry, kind):
    y, season, cl, ok = F["y"], F["season"], F["cl"], F["ok"] & ~np.isnan(a)
    G = dict(F, ok=ok)
    zero = RX.paired(y, a, a, season, cl, ok)
    assert zero["gain"] == 0.0 and all(v["gain"] == 0.0 for v in zero["per"].values()), "control v control is not 0"
    c = RX.paired(y, a, b, season, cl, ok)
    t = RX.paired(y, a, b, season, cl, ok & flag)
    sub = None if t is None else {"gain": t["gain"], "se": t["se"], "z": t["z"], "n": t["n"]}
    vd = P.verdict(c["per"], subset=sub, sound=None, registry_entry=entry)     # G1 failed: the sound path is closed
    rule = P.verdict(c["per"], subset=sub, sound=None)
    p0, n0 = RX.pick_right(G, a)
    p1, _ = RX.pick_right(G, b)
    d0, nd = RX.pick_right(G, a, flag)
    d1, _ = RX.pick_right(G, b, flag)
    ha, hb = top_pairs(G, a, b)
    chg = changed_pairs(G, a, b, flag)
    mv = np.abs(b - a)[ok & flag]
    ps = [v for q, v in sorted(path.items())]
    by_season = {str(s): [path[q][0] for q in sorted(path) if q // 100 == s] for s in RX.TARGETS}
    out = {
        "variant": name, "kind": kind, "rows": int(ok.sum()), "flagged": int((ok & flag).sum()),
        "control_scores_zero": True, "pooled": pc3(c), "won": c["won"],
        "seasons": {str(s): [x["pct"], x["z"], x["n"], x["mae_a"], x["mae_b"]] for s, x in c["per"].items()},
        "targeted": pc3(t),
        "targeted_seasons": None if t is None else {str(s): [x["pct"], x["z"], x["n"], x["mae_a"], x["mae_b"]] for s, x in t["per"].items()},
        "cells": {k: pc3(RX.paired(y, a, b, season, cl, ok & m)) for k, m in cells.items()},
        "pick_right_close": {"all": [p0, p1, n0], "holding_flagged": [d0, d1, nd], "flagged_pairs_changed": chg,
                             "top24_all": [ha["hit"], hb["hit"], ha["pairs"], hb["pairs"]],
                             "top24_close": [ha["close_hit"], hb["close_hit"], ha["close_pairs"], hb["close_pairs"]]},
        "floor": floor(y, a, b, flag, ok, pc),
        "moves": {"mean_abs": float(mv.mean()) if len(mv) else 0.0, "max_abs": float(mv.max()) if len(mv) else 0.0,
                  "rows_moved_half_point": int((mv >= 0.5).sum())},
        "coef": {"first_nonzero_week": next((q for q in sorted(path) if path[q][0] != 0.0), None),
                 "last": ps[-1][0], "fit_rows_last": ps[-1][1], "min": min(p[0] for p in ps), "max": max(p[0] for p in ps),
                 "season_first_last": {s: ([v[0], v[-1]] if v else None) for s, v in by_season.items()},
                 "path": {str(q): [round(v[0], 6), v[1]] for q, v in sorted(path.items())}},
        "path": vd["path"], "path_rule_alone": rule["path"], "registry": vd.get("registry"), "watch": rule["watch"],
        "two_se": rule["two_se"], "small_win": rule["small_win"], "sound": "closed: gate G1 failed (no measured target-share lift)",
        "season_block": P.season_check(c["per"]), "wins_or_ties": rule["wins_or_ties"], "seasons_needed": rule["seasons_needed"],
        "expected_realised": rule["expected_realised"], "realised_factor": rule["realised_factor"]}
    zs = " ".join(f"{s} {100 * x['pct']:+.3f}% z {x['z']:+.2f}" for s, x in c["per"].items())
    out["summary"] = (
        f"{kind}; rows {out['rows']}, flagged {out['flagged']}; MAE {c['mae_a']:.4f} -> {c['mae_b']:.4f} "
        f"{100 * c['pct']:+.3f}% z {c['z']:+.2f}; seasons {zs}; flagged rows {RX.cell(t)}; close pairs "
        f"{p0:.2f}% -> {p1:.2f}% ({n0}), holding a flagged row {d0:.2f}% -> {d1:.2f}% ({nd}; changed {chg['changed']}, "
        f"net {chg['net']:+d}); top-24 close {100 * (ha['close_hit'] or 0):.2f}% -> {100 * (hb['close_hit'] or 0):.2f}%; "
        f"slope {out['coef']['min']:+.3f}..{out['coef']['max']:+.3f}, last {out['coef']['last']:+.3f}; "
        f"path {vd['path']} (rule alone {rule['path']}; {vd.get('registry') or 'registered primary'}); never adoptable"
        if kind != "primary" else
        f"primary; rows {out['rows']}, D {out['flagged']}; MAE {c['mae_a']:.4f} -> {c['mae_b']:.4f} "
        f"{100 * c['pct']:+.3f}% z {c['z']:+.2f}; seasons {zs}; D rows {RX.cell(t)}; close pairs {p0:.2f}% -> {p1:.2f}% "
        f"({n0}), holding a D row {d0:.2f}% -> {d1:.2f}% ({nd}; changed {chg['changed']}, net {chg['net']:+d}); top-24 "
        f"close {100 * (ha['close_hit'] or 0):.2f}% -> {100 * (hb['close_hit'] or 0):.2f}%; slope "
        f"{out['coef']['min']:+.3f}..{out['coef']['max']:+.3f}, last {out['coef']['last']:+.3f}; path {vd['path']} "
        f"(2-SE: {'; '.join(rule['two_se']) or 'pass'}; small win: {'; '.join(rule['small_win']) or 'pass'}; sound closed, G1 failed)")
    print(f"\n### {name}\n{out['summary']}")
    print("  slope by season (first, last):", {s: (None if v is None else [round(x, 4) for x in v]) for s, v in out["coef"]["season_first_last"].items()})
    print("  cells:", {k: (None if v is None else f"{100 * v[0]:+.3f}% z {v[1]:+.2f} n {v[2]}") for k, v in out["cells"].items()})
    for k, v in out["floor"].items():
        print(f"  floor {k:28s} n {v['n']:4d} actual<5 {100 * v['actual_under5']:5.1f}%  number<5 control {100 * v['control_under5']:5.1f}% candidate {100 * v['candidate_under5']:5.1f}%")
    return out


def load():
    z = np.load(FL.OUT, allow_pickle=True)
    F = RX.frame("RB", FL.MAT, WF)
    assert list(F["key"]) == list(z["key"]), "flags.npz does not match the frame's rows: rebuild flags"
    return F, z


def main(record=False):
    reg = P.Registry(R.REG)
    gate = reg.entry(R.IDEA, "gate_measure")
    assert gate and gate["result"] is not None, "run measure.py --record first"
    if not gate["result"]["gate"]:
        for v in ORDER:
            if record:
                reg.record(R.IDEA, v, {"not_run": "gate", "summary": "not run: gate"})
        print("gate failed: nothing scored")
        return
    F, z = load()
    M = F["M"]
    y, sv, ok, sw = F["y"], F["served"], F["ok"], F["sw"]
    xt, tsh = RX.x_of(M, "om_xtgt_cq"), RX.x_of(M, "om_tsh_c")
    D, first, pb, nq = z["D"], z["first_career"] & z["D"], z["placebo"], z["om_newqb"] == 1
    vet = D & ~first
    pc = np.nan_to_num(tsh, nan=0.0) >= R.PASS_BACK_TSH
    lead = RX.x_of(M, "om_lead") == 1
    ch = M.champ.astype(float)
    half = R.MIN_FIT_ROWS // 2
    cells = {"top 24": F["top"], "D pass-catching": D & pc, "D other backs": D & ~pc, "D first-career QB": first,
             "D veteran QB": vet, "D lead back": D & lead, "D start 1-2": D & (z["k"] <= 1), "D start 3-4": D & (z["k"] >= 2),
             "non-D": ~D}
    res = {}

    def go(name, a, b, flag, path, kind="diagnostic"):
        res[name] = run(F, name, a, b, flag, path, cells, pc, reg.entry(R.IDEA, name), kind)

    p = slope_path(y, sv, xt, D, ok, sw, R.MIN_FIT_ROWS)
    go(R.PRIMARY, sv, apply(sv, p, D, xt, sw), D, p, "primary")
    p = slope_path(y, sv, xt, first, ok, sw, half)
    go("newqb4_xtgt_firstcareer", sv, apply(sv, p, first, xt, sw), first, p)
    p = slope_path(y, sv, xt, vet, ok, sw, half)
    go("newqb4_xtgt_veteran", sv, apply(sv, p, vet, xt, sw), vet, p)
    p = slope_path(y, sv, xt, nq, ok, sw, R.MIN_FIT_ROWS)
    go("newqb1_xtgt_matonly", sv, apply(sv, p, nq, xt, sw), nq, p)
    p = flat_path(y, sv, D & pc, ok, sw, half)
    go("newqb4_flat_passback", sv, apply(sv, p, D & pc, np.ones(M.n), sw), D & pc, p)
    p = slope_path(y, ch, xt, D, ok & ~np.isnan(ch), sw, R.MIN_FIT_ROWS)
    go("newqb4_xtgt_base", ch, apply(ch, p, D, xt, sw), D, p)
    p = slope_path(y, sv, xt, pb, ok, sw, R.MIN_FIT_ROWS)
    go("placebo_shift4", sv, apply(sv, p, pb, xt, sw), pb, p)
    res["note"] = {"served": "rainx.frame('RB') on scratch arm HRB (mat + wf), FIELDS_VERSION 20", "rows": int(ok.sum()),
                   "fit": "rows of weeks strictly before the target week only (score.py check)",
                   "realised": dict(P.REALISED), "rule": P.RULE, "close": RX.CLOSE, "pairwise_close": PW.CLOSE}
    doc = json.loads(OUT.read_text()) if OUT.exists() else {}
    doc["score"] = res
    OUT.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
    if record:
        for v in ORDER:
            reg.record(R.IDEA, v, {k: x for k, x in res[v].items() if k not in ("coef",)} | {
                "coef": {k: x for k, x in res[v]["coef"].items() if k != "path"}})


def check(q=202409):
    """Point-in-time proof: the slope of week q recomputed by brute force from rows before q only, and unchanged when
    every row of week q or later is scrambled."""
    F, z = load()
    y, sv, ok, sw = F["y"], F["served"], F["ok"], F["sw"]
    xt, D = RX.x_of(F["M"], "om_xtgt_cq"), z["D"]
    b, n = slope_path(y, sv, xt, D, ok, sw, R.MIN_FIT_ROWS)[q]
    m = ok & D & (xt > 0) & (sw < q)
    r, w = (y[m] - sv[m]) / xt[m], xt[m]
    loss = lambda t: float(np.sum(np.abs((y[m] - sv[m]) - t * xt[m])))    # noqa: E731
    best = min(sorted(set(r.tolist())), key=loss)            # an L1 line through the origin has its optimum at a ratio
    grid = min(np.linspace(-2, 2, 40001), key=loss)
    y2 = y.copy()
    y2[sw >= q] = 999.0
    b2, _ = slope_path(y2, sv, xt, D, ok, sw, R.MIN_FIT_ROWS)[q]
    print(f"week {q}: slope {b:+.6f} from {n} rows (latest fitted week {int(sw[m].max())}, rows of week {q}+ used: {int((m & (sw >= q)).sum())})")
    print(f"  brute force over every ratio: {best:+.6f} (loss {loss(best):.4f} v {loss(b):.4f}); grid of 0.0001: {grid:+.4f}")
    print(f"  with every score of week {q} and later replaced by 999: {b2:+.6f} (same: {b2 == b})")
    assert int(m.sum()) == n and abs(loss(best) - loss(b)) < 1e-9 and b2 == b and int(sw[m].max()) < q


if __name__ == "__main__":
    if sys.argv[1:2] == ["check"]:
        check()
    else:
        main(record="--record" in sys.argv)
