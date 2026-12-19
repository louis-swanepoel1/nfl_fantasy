"""RB close calls: why our picks trail Sleeper's line there, and the registered refit (offline; numpy).
reports/research_rb_close_calls.md. Owner, 19 Dec 2026: "We want to be correct as frequently as possible";
option card: "RB close-call refit (Recommended), Also check routes run".

    PY scripts/research_rb_close_calls.py where      # pick-right, ours v Sleeper's line, per season and by tag
    PY scripts/research_rb_close_calls.py cause      # which layer and which row fact loses the picks
    PY scripts/research_rb_close_calls.py register   # one primary and its variants, before scoring
    PY scripts/research_rb_close_calls.py score      # protocol.verdict on the miss + pick-right before -> after
    PY scripts/research_rb_close_calls.py ceiling    # diagnostics: row cells v Sleeper; what re-weighting our facts could add

Rows: today's served RB numbers, rolling origin 2021-26 (research_rb_mate_out.py frame on origin/blend-train's
FIELDS_VERSION 17 walk-forward series: rank member behind the 3-day gate, weekly median shift, line lean, high-line
lift, triggered recency), RC_FRAME (default .cache/rbclose/frame.pkl). Sleeper's pregame line is a benchmark only.
Pairs: same week, both rosterable (top 48 by our number) with a Sleeper line; close = our two numbers within 3.
Pair z: pair differences clustered by week. Nothing here is read by a build.
"""
from __future__ import annotations

import json
import math
import os
import pickle
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sources import ROOT  # noqa: E402

OUT = Path(os.environ.get("RC_OUT") or ROOT / ".cache" / "rbclose")
FRAME = Path(os.environ.get("RC_FRAME") or OUT / "frame.pkl")
REG = ROOT / "reports" / "registry" / "research_rb_close_calls.jsonl"
T = list(range(2021, 2027))
CLOSE = 3.0
ROS, START = 48, 24


def cse(v, cl):
    u, inv = np.unique(cl, return_inverse=True)
    sums = np.bincount(inv, weights=v - v.mean())
    return math.sqrt(float((sums ** 2).sum())) / len(v) * math.sqrt(len(u) / max(len(u) - 1, 1))


def load():
    A = pickle.loads(FRAME.read_bytes())
    A["order"] = A["season"] * 100 + A["week"]
    A["has_sl"] = ~np.isnan(A["sleeper"]) & (A["sleeper"] > 0)
    A["base"] = A["k"] & (A["rank"] <= ROS) & A["has_sl"] & ~np.isnan(A["served"])
    nz = lambda c: np.nan_to_num(A[c])  # noqa: E731
    A["hi"] = nz("implied") >= 24
    A["hot"] = (A["recent"] - A["om_ppg"]) >= 4
    A["mate"] = nz("om_mate_out") > 0
    A["lead"] = nz("om_lead") >= 0.5
    return A


def pair_index(A, base):
    I, J = [], []
    for o in np.unique(A["order"][base]):
        idx = np.where(base & (A["order"] == o))[0]
        if len(idx) < 2:
            continue
        i, j = np.triu_indices(len(idx), 1)
        I.append(idx[i])
        J.append(idx[j])
    return np.concatenate(I), np.concatenate(J)


def hits(A, col, i, j):
    d = col[i] - col[j]
    r = A["actual"][i] - A["actual"][j]
    h = np.where(d * r > 0, 1.0, np.where(r == 0, 0.5, 0.0))
    return np.where((d == 0) | np.isnan(d), np.nan, h)


def rate(h, cl, other):
    ok = ~np.isnan(h) & ~np.isnan(other)
    if ok.sum() < 30:
        return None
    d = h[ok] - other[ok]
    return dict(n=int(ok.sum()), hit=float(h[ok].mean()), other=float(other[ok].mean()), diff=float(d.mean()),
                z=float(d.mean() / max(cse(d, cl[ok]), 1e-12)))


def fmt(r):
    return "n/a" if not r else f"{100 * r['hit']:.1f}% / {100 * r['other']:.1f}% ({100 * r['diff']:+.1f}, z {r['z']:+.1f})"


def where(log=print):
    A = load()
    i, j = pair_index(A, A["base"])
    ho, hs = hits(A, A["served"], i, j), hits(A, A["sleeper"], i, j)
    cl = A["order"][i]
    close = np.abs(A["served"][i] - A["served"][j]) <= CLOSE
    st = (A["rank"][i] <= START) & (A["rank"][j] <= START)
    res = {}
    log(f"RB rosterable rows with a Sleeper line: {int(A['base'].sum())}; pairs {len(i)}; close {int(close.sum())}")
    log("\n| Season | Close calls: ours / Sleeper (diff, z) | All pairs | Starter pairs (top 24) | Starter close calls |")
    log("|---|---|---|---|---|")
    for lab, sm in [("2021-26", np.ones(len(i), bool))] + [(str(s), A["season"][i] == s) for s in T]:
        r = [rate(ho[k], cl[k], hs[k]) for k in (sm & close, sm, sm & st, sm & st & close)]
        res[lab] = r
        log(f"| {lab} | " + " | ".join(fmt(x) for x in r) + " |")
    tags = ("hi", "hot", "mate")
    names = dict(hi="team implied 24+", hot="hot (last 3 games 4+ over his season)", mate="key teammate out")
    log("\n| Tag (either player) | Close pairs | Close calls: ours / Sleeper (diff, z) | 2026 | All pairs |")
    log("|---|---|---|---|---|")
    E = {t: A[t][i] | A[t][j] for t in tags}
    for t in tags:
        k = E[t]
        log(f"| {names[t]} | {int((k & close).sum())} | {fmt(rate(ho[k & close], cl[k & close], hs[k & close]))} | "
            f"{fmt(rate(ho[k & close & (A['season'][i] == 2026)], cl[k & close & (A['season'][i] == 2026)], hs[k & close & (A['season'][i] == 2026)]))} | {fmt(rate(ho[k], cl[k], hs[k]))} |")
        res["tag|" + t] = rate(ho[k & close], cl[k & close], hs[k & close])
    log("\nOverlaps removed: each close pair sits in exactly one cell (the tags either player carries).\n")
    log("| Cell | Close pairs | Close calls: ours / Sleeper (diff, z) |")
    log("|---|---|---|")
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                k = close & (E["hi"] == bool(a)) & (E["hot"] == bool(b)) & (E["mate"] == bool(c))
                nm = " + ".join(n for n, f in (("implied 24+", a), ("hot", b), ("mate out", c)) if f) or "none of the three"
                r = rate(ho[k], cl[k], hs[k])
                res["cell|" + nm] = r
                log(f"| {nm} | {int(k.sum())} | {fmt(r)} |")
    # the tag on one side only: do we pick the tagged player too rarely?
    log("\nOne player carries the tag, the other does not (close pairs): how often each line picks the tagged one, and"
        " how often he scores more.\n")
    log("| Tag | Pairs | We pick the tagged | Sleeper picks the tagged | The tagged scores more | Ours / Sleeper right (z) |")
    log("|---|---|---|---|---|---|")
    extra = dict(lead="lead back (v not)", **names)
    for t in ("hi", "hot", "mate", "lead"):
        ti, tj = A[t][i], A[t][j]
        k = close & (ti != tj) & ~np.isnan(ho) & ~np.isnan(hs)
        sgn = np.where(ti[k], 1.0, -1.0)
        dn = lambda c: ((c[i] - c[j])[k] * sgn > 0).mean()  # noqa: E731
        ra = (A["actual"][i] - A["actual"][j])[k] * sgn
        win = ((ra > 0) + 0.5 * (ra == 0)).mean()
        res["oneside|" + t] = dict(n=int(k.sum()), ours=float(dn(A["served"])), sleeper=float(dn(A["sleeper"])), wins=float(win))
        log(f"| {extra[t]} | {int(k.sum())} | {100 * dn(A['served']):.1f}% | {100 * dn(A['sleeper']):.1f}% | {100 * win:.1f}% | "
            f"{fmt(rate(ho[k], cl[k], hs[k]))} |")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "where.json").write_text(json.dumps(res, indent=1, default=float))


def logit(X, y, cl, iters=30):
    b = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-X @ b))
        W = p * (1 - p)
        H = X.T @ (X * W[:, None]) + 1e-8 * np.eye(X.shape[1])
        b = b + np.linalg.solve(H, X.T @ (y - p))
    p = 1 / (1 + np.exp(-X @ b))
    Hi = np.linalg.inv(X.T @ (X * (p * (1 - p))[:, None]))
    u, inv = np.unique(cl, return_inverse=True)
    S = np.zeros((len(u), X.shape[1]))
    np.add.at(S, inv, X * (y - p)[:, None])
    V = Hi @ (S.T @ S) @ Hi
    return b, np.sqrt(np.diag(V))


def cause(log=print):
    A = load()
    i, j = pair_index(A, A["base"])
    cl = A["order"][i]
    close = np.abs(A["served"][i] - A["served"][j]) <= CLOSE
    hs = hits(A, A["sleeper"], i, j)
    E = A["hi"][i] | A["hi"][j] | A["hot"][i] | A["hot"][j] | A["mate"][i] | A["mate"][j]
    log("Close pairs are fixed by today's served number; each row is another number calling the same pairs.\n")
    log("| Number calling the pair | Close calls right | v Sleeper (z) | Tagged close pairs (24+, hot or mate out) | v Sleeper (z) | Miss (MAE), rosterable |")
    log("|---|---|---|---|---|---|")
    names = [("u", "stack before the shift"), ("raw", "+ median shift"), ("leaned", "+ line lean to the Base model"),
             ("lifted", "+ high-line lift"), ("served", "+ triggered recency = served"), ("champ", "Base model alone"),
             ("E3", "context stack, rank-free"), ("R3", "context stack + fresh rank"), ("E6", "simple blend (Base, linear, trees)"),
             ("L2", "linear member"), ("L3", "linear member, RB forms"), ("M1", "trees member"), ("H5", "hierarchical member"),
             ("A4", "credibility member"), ("sleeper", "Sleeper's line")]
    res = {}
    for c, nm in names:
        h = hits(A, A[c], i, j)
        r, rt = rate(h[close], cl[close], hs[close]), rate(h[close & E], cl[close & E], hs[close & E])
        m = A["base"] & ~np.isnan(A[c])
        mae = float(np.abs(A["actual"] - A[c])[m].mean())
        res[c] = dict(close=r, tagged=rt, mae=mae)
        log(f"| {nm} | {100 * r['hit']:.2f}% | {100 * r['diff']:+.2f} ({r['z']:+.1f}) | {100 * rt['hit']:.2f}% | "
            f"{100 * rt['diff']:+.2f} ({rt['z']:+.1f}) | {mae:.3f} |")
    # what, beyond our own gap, says who wins a close pair
    log("\nLogit on close pairs: does the first player outscore the second? Our gap, then gaps in row facts (a positive "
        "weight = the fact deserves more than our number gives it). SEs clustered by week.\n")
    nz = lambda c: np.nan_to_num(A[c])  # noqa: E731
    feats = {"our gap (points)": A["served"], "implied total (per 3 points)": nz("implied") / 3.0,
             "implied over 24 (per 3)": np.maximum(nz("implied") - 24, 0) / 3.0,
             "hot: last 3 minus season (per 4 points)": np.nan_to_num(A["recent"] - A["om_ppg"]) / 4.0,
             "key teammate out": A["mate"].astype(float), "lead back": A["lead"].astype(float),
             "Base minus served": np.nan_to_num(A["champ"] - A["served"]),
             "expected points, last 4 minus season": np.nan_to_num(A["p_ep_total_fantasy_points_exp_l4"] - A["p_ep_total_fantasy_points_exp_s"]),
             "snap share, last 4 (per 10 points)": nz("snap4") * 10}
    k = close & (A["actual"][i] != A["actual"][j])
    y = (A["actual"][i] > A["actual"][j])[k].astype(float)
    for lab, keys in (("our facts", list(feats)), ("+ Sleeper minus served", list(feats) + ["sl"])):
        F = dict(feats, sl=np.nan_to_num(A["sleeper"] - A["served"]))
        X = np.column_stack([(F[f][i] - F[f][j])[k] for f in keys])
        b, se = logit(X, y, cl[k])
        log(f"\n{lab} ({int(k.sum())} pairs):\n")
        log("| Gap in | Weight | z |")
        log("|---|---|---|")
        for f, bb, ss in zip(keys, b, se):
            log(f"| {'Sleeper minus served' if f == 'sl' else f} | {bb:+.3f} | {bb / ss:+.1f} |")
        res["logit|" + lab] = {f: [float(bb), float(bb / ss)] for f, bb, ss in zip(keys, b, se)}
    # the lean weight and lift by implied band, and the miss direction there
    log("\n| Implied total | Rosterable rows | Mean lean weight | Mean lift | Above our number | Above Sleeper's | Our miss | Sleeper's miss |")
    log("|---|---|---|---|---|---|---|---|")
    for lo, hi in ((0, 19), (19, 22), (22, 24), (24, 25), (25, 27), (27, 99)):
        m = A["base"] & (nz("implied") >= lo) & (nz("implied") < hi)
        d, ds = (A["actual"] - A["served"])[m], (A["actual"] - A["sleeper"])[m]
        log(f"| {lo}-{hi} | {int(m.sum())} | {A['lw'][m].mean():.2f} | {A['hi_g'][m].mean():+.3f} | {100 * (d > 0).mean():.1f}% | "
            f"{100 * (ds > 0).mean():.1f}% | {np.abs(d).mean():.3f} | {np.abs(ds).mean():.3f} |")
    (OUT / "cause.json").write_text(json.dumps(res, indent=1, default=float))


# ------------------------------------------------------------------------------------------------- registered tests
IDEA = "RB close calls: the Base model's weight among startable backs"
SOUND = ("The RB stack's weights are fitted on every back, most of them deep bench rows. Among the backs a manager "
         "weighs (served 6+), the Base model alone misses by as little as the stack and reads different facts, and on "
         "close pairs its gap from the served number still says who scores more (logit z 2.8).")
GRID = [round(0.05 * x, 2) for x in range(13)]      # 0 .. 0.60
MIN_ROWS = 300
LEVEL = 6.0
FORM = ("RB, this week's row, after every other layer: served + w x (Base - served) on {rows}. w = the value in 0, "
        "0.05 .. 0.60 with {crit} on the rows before the week ({fit}; under 300 such rows w = 0; ties to the smaller "
        "w), refit each week. Judged on the miss (protocol.verdict; targeted rows = top 48 moved 0.25+ points) AND on "
        "the close-call pick-right rate before -> after on the same pairs (rosterable by today's number, within 3 "
        "points; pair differences clustered by week): worth wiring only if an adoption path passes and pick-right z "
        ">= -1, or pick-right z >= 2 with the miss z >= -1.")
VARIANTS = {    # name: (rows, criterion, fit rows, primary)
    "rb_mix_startable": ("rows served 6+", "the lowest absolute error", "served 6+", True),
    "rb_mix_all": ("every row", "the lowest served-weighted absolute error", "every row, weighted by its served number", False),
    "rb_mix_pairs": ("rows served 6+", "the highest close-call pick-right rate", "pairs of top-48 backs within 3 points, "
                     "20+ earlier weeks", False),
    "rb_mix_cell": ("rows served 6+ on a team implied 24+ with a key teammate out or a hot streak (last 3 games 4+ over "
                    "his season)", "the lowest absolute error", "the same rows", False),
}


def mix(A, name):
    """Walk-forward: (new number, {season*100+week: w})."""
    sv, ch, y, k, order = A["served"], A["champ"], A["actual"], A["k"], A["order"]
    ok = k & ~np.isnan(ch) & ~np.isnan(sv)
    lev = ok & (sv >= LEVEL)
    cell = lev & A["hi"] & (A["mate"] | A["hot"])
    rows = {"rb_mix_startable": lev, "rb_mix_all": ok, "rb_mix_pairs": lev, "rb_mix_cell": cell}[name]
    fit = {"rb_mix_startable": lev, "rb_mix_all": ok, "rb_mix_pairs": None, "rb_mix_cell": cell}[name]
    wt = sv if name == "rb_mix_all" else np.ones(len(sv))
    d = np.nan_to_num(ch - sv)
    out, par = sv.copy(), {}
    weeks = np.unique(order[k])
    if name == "rb_mix_pairs":       # per week and grid value: close pairs right, on pairs fixed by the served number
        base = k & (A["rank"] <= ROS) & ~np.isnan(ch)
        tally = {}
        for o in weeks:
            idx = np.where(base & (order == o))[0]
            i, j = np.triu_indices(len(idx), 1)
            i, j = idx[i], idx[j]
            cl = np.abs(sv[i] - sv[j]) <= CLOSE
            i, j = i[cl], j[cl]
            tally[o] = [float(np.nansum(hits(A, np.where(sv >= LEVEL, sv + w * d, sv), i, j))) for w in GRID]
    for o in weeks:
        w = 0.0
        if name == "rb_mix_pairs":
            past = [tally[p] for p in weeks if p < o]
            if len(past) >= 20:
                tot = np.sum(past, axis=0)
                w = GRID[int(np.argmax(tot))]          # argmax takes the first (smallest w) on a tie
        else:
            past = fit & (order < o)
            if past.sum() >= MIN_ROWS:
                loss = [float((wt[past] * np.abs(y[past] - sv[past] - g * d[past])).sum()) for g in GRID]
                w = GRID[int(np.argmin(loss))]
        now = rows & (order == o)
        out[now] = np.maximum(sv[now] + w * d[now], 0.0)
        par[int(o)] = w
    return out, par


def register():
    import protocol as P
    reg = P.Registry(REG)
    for name, (rows, crit, fit, primary) in VARIANTS.items():
        if reg.entry(IDEA, name) is None:
            reg.register(IDEA, name, FORM.format(rows=rows, crit=crit, fit=fit), primary=primary)
    print(P.registry_table(REG))


def pair_change(A, b):
    i, j = pair_index(A, A["base"])
    h0, h1, hs = hits(A, A["served"], i, j), hits(A, b, i, j), hits(A, A["sleeper"], i, j)
    cl = A["order"][i]
    close = np.abs(A["served"][i] - A["served"][j]) <= CLOSE
    st = (A["rank"][i] <= START) & (A["rank"][j] <= START)
    tag = (A["hi"][i] | A["hi"][j]) & (A["hot"][i] | A["hot"][j] | A["mate"][i] | A["mate"][j])
    out = {}
    for nm, km in (("close", close), ("all", np.ones(len(i), bool)), ("starters", st), ("starters close", st & close),
                   ("close 2026", close & (A["season"][i] == 2026)), ("close tagged", close & tag)):
        out[nm] = rate(h1[km], cl[km], h0[km])
        out[nm + " v sleeper"] = rate(h1[km], cl[km], hs[km])
    return out


def score(log=print):
    import calibrate as C
    import protocol as P
    A = load()
    reg = P.Registry(REG)
    D = SimpleNamespace(actual=A["actual"], cluster=A["cluster"])
    k, a = A["k"], A["served"]
    res, rows2 = {}, []
    log("| Variant | Rows moved | Pooled miss | W/T | 2021 .. 2026 % | 2026 | Targeted (top 48 moved 0.25+) | Top 24 | Top 48 | "
        "Latest w | Verdict on the miss |")
    log("|---|---|---|---|---|---|---|---|---|---|---|")
    for name, (_, _, _, primary) in VARIANTS.items():
        b, par = mix(A, name)
        moved = k & (np.abs(b - a) > 1e-9)
        tgt = k & (A["rank"] <= ROS) & (np.abs(b - a) >= 0.25)
        per = {s: C.compare(D, a, b, k & (A["season"] == s)) for s in T}
        per = {s: x for s, x in per.items() if x.get("n")}
        sub = C.compare(D, a, b, tgt)
        t24, t48 = C.compare(D, a, b, k & (A["rank"] <= START)), C.compare(D, a, b, k & (A["rank"] <= ROS))
        v = P.verdict(per, subset=sub, sound=SOUND)
        pc = pair_change(A, b)
        reg.record(IDEA, name, {"summary": f"RB {100 * (v['pooled']['pct'] or 0):+.3f}% z {v['pooled']['z']}; close calls "
                                           f"{100 * pc['close']['other']:.2f}% -> {100 * pc['close']['hit']:.2f}% z {pc['close']['z']:+.1f}"})
        v = P.verdict(per, subset=sub, sound=SOUND, registry_entry=reg.entry(IDEA, name))
        why = "" if v["adopt"] else " (not adopted: " + "; ".join(v["reasons"] or v["small_win"] or [str(v.get("registry"))]) + ")"
        f = lambda x: f"{100 * (x.get('pct') or 0):+.2f}% (z {x.get('z')}, n {x.get('n')})"  # noqa: E731
        log(f"| {name}{' (primary)' if primary else ''} | {int(moved.sum())} | {100 * (v['pooled']['pct'] or 0):+.3f}% "
            f"(z {v['pooled']['z']}) | {v['wins_or_ties']}/{len(per)} | "
            + " ".join(f"{100 * (x['pct'] or 0):+.2f}" for x in v["seasons"].values())
            + f" | z {v['seasons'][2026]['z']} | {f(sub)} | {f(t24)} | {f(t48)} | {par[max(par)]:.2f} | {v['path'] or 'fail'}{why} |")
        res[name] = dict(pooled=v["pooled"], seasons={s: [x["pct"], x["z"]] for s, x in v["seasons"].items()}, targeted=sub,
                         top24=t24, top48=t48, path=v["path"], adopt=v["adopt"], expected_realised=v["expected_realised"],
                         w_latest=par[max(par)], w_by_season={s: par[max(o for o in par if o // 100 == s)] for s in T},
                         pairs=pc, moved=int(moved.sum()))
        rows2.append((name, pc))
    log("\nPick-right on the same pairs (rosterable by today's number), before -> after (change, z by week); then the "
        "new number against Sleeper's line.\n")
    log("| Variant | Close calls | Close calls v Sleeper after | 2026 close calls | Tagged close calls (24+ with hot or mate out) "
        "| v Sleeper after | All pairs | Starter pairs | Starter close calls |")
    log("|---|---|---|---|---|---|---|---|---|")
    g = lambda r: "n/a" if not r else f"{100 * r['other']:.2f}% -> {100 * r['hit']:.2f}% ({100 * r['diff']:+.2f}, z {r['z']:+.1f})"  # noqa: E731
    for name, pc in rows2:
        log(f"| {name} | {g(pc['close'])} | {fmt(pc['close v sleeper'])} | {g(pc['close 2026'])} | {g(pc['close tagged'])} | "
            f"{fmt(pc['close tagged v sleeper'])} | {g(pc['all'])} | {g(pc['starters'])} | {g(pc['starters close'])} |")
    log("\nw by season end: " + "; ".join(f"{n} " + " ".join(f"{r['w_by_season'][s]:.2f}" for s in T) for n, r in res.items()))
    (OUT / "score.json").write_text(json.dumps(res, indent=1, default=float))


def ceiling(log=print):
    """Diagnostics, not registered forms: (1) row cells, ours v Sleeper's miss; (2) the most any re-weighting of the
    facts we hold could add to close calls (a pair logit fitted on earlier seasons only), and what Sleeper's line adds."""
    import calibrate as C
    A = load()
    D = SimpleNamespace(actual=A["actual"], cluster=A["cluster"])
    nz = lambda c: np.nan_to_num(A[c])  # noqa: E731
    b = A["base"]
    pool = float((A["sleeper"] - A["served"])[b].mean())
    cells = [("all rosterable", b), ("implied under 24", b & ~A["hi"]), ("implied 24+", b & A["hi"]),
             ("24+, no mate out, not hot", b & A["hi"] & ~A["mate"] & ~A["hot"]),
             ("24+ with mate out or hot", b & A["hi"] & (A["mate"] | A["hot"])),
             ("24+ with mate out or hot, lead back", b & A["hi"] & (A["mate"] | A["hot"]) & A["lead"]),
             ("24+ with mate out or hot, not the lead", b & A["hi"] & (A["mate"] | A["hot"]) & ~A["lead"]),
             ("24+ with a 40%+ carry back out", b & A["hi"] & (nz("a_mate_out_csh") >= 0.4)),
             ("24+ with a receiver out only", b & A["hi"] & A["mate"] & (nz("a_mate_out_csh") < 0.4)),
             ("under 24 with mate out or hot", b & ~A["hi"] & (A["mate"] | A["hot"]))]
    log("| Rosterable rows | n | Our miss | Sleeper's miss | Our edge (z) | 2026 edge (z) | Above our number | Sleeper minus ours, v the pool | |Sleeper - ours| |")
    log("|---|---|---|---|---|---|---|---|---|")
    res = {}
    for nm, m in cells:
        c, c26 = C.compare(D, A["sleeper"], A["served"], m), C.compare(D, A["sleeper"], A["served"], m & (A["season"] == 2026))
        d = (A["sleeper"] - A["served"])[m]
        res[nm] = dict(c=c, c26=c26)
        log(f"| {nm} | {c['n']} | {c['mae_b']:.3f} | {c['mae_a']:.3f} | {100 * c['pct']:+.1f}% ({c['z']}) | "
            f"{100 * (c26.get('pct') or 0):+.1f}% ({c26.get('z')}) | {100 * ((A['actual'] - A['served'])[m] > 0).mean():.1f}% | "
            f"{d.mean() - pool:+.2f} | {np.abs(d - pool).mean():.2f} |")
    # the pair logit, fitted on earlier seasons, calling each season's close pairs
    i, j = pair_index(A, b)
    cl = A["order"][i]
    close = np.abs(A["served"][i] - A["served"][j]) <= CLOSE
    F = {"served": A["served"], "champ": nz("champ"), "implied": nz("implied") / 3.0,
         "hot": np.nan_to_num(A["recent"] - A["om_ppg"]) / 4.0, "mate": A["mate"].astype(float),
         "lead": A["lead"].astype(float), "ep": np.nan_to_num(A["p_ep_total_fantasy_points_exp_l4"] - A["p_ep_total_fantasy_points_exp_s"]),
         "snap": nz("snap4") * 10, "csh": nz("om_csh_c") * 10, "tsh": nz("om_tsh_c") * 10, "xpts": nz("om_xpts_c"),
         "ppg": nz("om_ppg"), "L2": nz("L2"), "M1": nz("M1"), "H5": nz("H5"), "hi_mate": (A["hi"] & A["mate"]).astype(float),
         "hi_hot": (A["hi"] & A["hot"]).astype(float), "sl": nz("sleeper")}
    ours = [f for f in F if f != "sl"]
    k = close & (A["actual"][i] != A["actual"][j])
    y = (A["actual"][i] > A["actual"][j]).astype(float)
    sea = A["season"][i]
    h0, hs = hits(A, A["served"], i, j), hits(A, A["sleeper"], i, j)
    log("\nClose pairs of 2022-26, each season called by a pair logit fitted on the seasons before it.\n")
    log("| Caller | Close calls right | v our served number (z) | v Sleeper (z) |")
    log("|---|---|---|---|")
    test = k & (sea >= 2022)
    for lab, keys in (("our served number", None), ("every fact we hold, re-weighted for picks", ours),
                      ("the same + Sleeper's line (benchmark, never served)", ours + ["sl"]), ("Sleeper's line", "sl")):
        if keys is None:
            h = h0
        elif keys == "sl":
            h = hs
        else:
            X = np.column_stack([F[f][i] - F[f][j] for f in keys])
            sc = np.full(len(i), np.nan)
            for s in range(2022, 2027):
                tr = k & (sea < s)
                bb, _ = logit(X[tr], y[tr], cl[tr])
                sc[sea == s] = X[sea == s] @ bb
            h = np.where(sc == 0, np.nan, np.where((sc > 0) == (y > 0.5), 1.0, 0.0))
        r0, rs = rate(h[test], cl[test], h0[test]), rate(h[test], cl[test], hs[test])
        res["caller|" + lab] = dict(v_ours=r0, v_sleeper=rs)
        log(f"| {lab} | {100 * r0['hit']:.2f}% | {100 * r0['diff']:+.2f} ({r0['z']:+.1f}) | {100 * rs['diff']:+.2f} ({rs['z']:+.1f}) |")
    (OUT / "ceiling.json").write_text(json.dumps(res, indent=1, default=float))


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "where"
    lines = []

    def log(s=""):
        print(s)
        lines.append(s)
    {"where": where, "cause": cause, "register": lambda log: register(), "score": lambda log: score(log), "ceiling": ceiling}[cmd](log)
    if cmd in ("where", "cause", "score", "ceiling"):
        (OUT / f"{cmd}.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
