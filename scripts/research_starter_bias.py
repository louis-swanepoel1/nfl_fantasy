"""Starter bias, task 1: do starters still score above our number on today's served numbers? (offline; numpy)
reports/research_starter_bias.md. Registry reports/registry/starter_bias_20261226.jsonl, idea `starter_bias`
(scripts/dev/starterbias/register.py: one primary, `wr_tden_cap_served_seedmean`, never scored here).

    PY scripts/research_starter_bias.py frame     # served numbers (version 21) + row facts -> SB_WORK/out/frame.pkl
    PY scripts/research_starter_bias.py bias      # gate_starters_remeasure, mean_vs_median, close pairs
    PY scripts/research_starter_bias.py diag      # diag_denominator, diag_rank_member, diag_recency, diag_return_points
    PY scripts/research_starter_bias.py record    # registry results + reports/runs/starter-bias/t1-gate.json

Control only: nothing here changes a number, and nothing is read by a build. The frame is research_starters_over's
(imported, not edited) on research_strong_wind's measure, both pointed at SB_WORK:
    SB_WORK/bt/wf/<POS>.json.gz        git show origin/blend-train:wf/<POS>.json.gz      (the served series)
    SB_WORK/bt/bakeoff/champ.json.gz   git show origin/blend-train:bakeoff/champ.json.gz
    SB_WORK/sw/measure.pkl             SW_OUT=SB_WORK/sw SW_WF=SB_WORK/bt research_strong_wind.py measure
Row facts: .cache/own_model_rows.json.gz (read only). SB_MAT: a version-21 Blend matrix folder (mat_WR.npz) for the
acceptance check against the WR carry-over report's frame; without it that check is skipped and said so.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import math
import os
import pickle
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
WORK = Path(os.environ.get("SB_WORK") or HERE.parent / ".starterbias")
os.environ.setdefault("SO_OUT", str(WORK / "out"))
os.environ.setdefault("SO_WF", str(WORK / "bt" / "wf"))
os.environ.setdefault("SO_MEASURE", str(WORK / "sw" / "measure.pkl"))

import blend_model as BM  # noqa: E402
import own_model as OM  # noqa: E402
import pairwise as PW  # noqa: E402
import protocol as P  # noqa: E402
import research_starters_over as SO  # noqa: E402

ROOT = HERE.parent
OUT = SO.OUT
REG = ROOT / "reports" / "registry" / "starter_bias_20261226.jsonl"
GATE = ROOT / "reports" / "runs" / "starter-bias" / "t1-gate.json"
IDEA, PRIMARY = "starter_bias", "wr_tden_cap_served_seedmean"
T = SO.T
POS4 = ("QB", "RB", "WR", "TE")
CELLS = {"QB": (12, 24), "RB": (12, 24, 36), "WR": (12, 24, 36), "TE": (12, 24)}      # as registered
START = {"QB": 12, "RB": 24, "WR": 36, "TE": 12}                                      # the lineup's starters
WR_BAR, OTHER_BAR, DIAG_BAR = 2.0, 2.6, 1.5                                           # as registered
LAG_HI, LAG_LO, LAG_N, SERVED_MIN = 0.10, 0.0, 4, 5.0                                 # diag_denominator, as registered
RECENCY_GAP, CLOSE, BOOT = 0.06, 3.0, 500
XTGT = {"WR": "om_xtgt_cq", "RB": "om_xtgt_cq", "TE": "om_xtgt_q"}
EXTRA = ("om_ret", "om_xtgt_q")


# ----------------------------------------------------------------------------------------------- small pieces
def top_n(season, week, number, pool, n, lo=0):
    """Each week's rows ranked lo+1..n by `number` among `pool` (the players who played); ties keep row order."""
    season, week, number = np.asarray(season), np.asarray(week), np.asarray(number, float)
    pool = np.asarray(pool, bool) & ~np.isnan(number)
    out = np.zeros(len(number), bool)
    order = season * 100 + week
    for o in np.unique(order[pool]):
        i = np.where(pool & (order == o))[0]
        out[i[np.argsort(-number[i], kind="stable")[lo:n]]] = True
    return out


def above_z(miss, cluster):
    """(share of rows scoring above the number, z against 50% with SEs clustered by team-game)."""
    miss = np.asarray(miss, float)
    ab = (miss > 0).astype(float)
    se = SO.cse(ab, np.asarray(cluster))
    return float(ab.mean()), float((ab.mean() - 0.5) / se) if se > 0 else float("nan")


def diff_z(v, g, cluster):
    """Mean of v where g minus where not g, with a clustered z (a cluster may hold rows of both groups)."""
    v, g = np.asarray(v, float), np.asarray(g, bool)
    n1, n0 = int(g.sum()), int((~g).sum())
    if n1 < 30 or n0 < 30:
        return None
    m1, m0 = v[g].mean(), v[~g].mean()
    infl = np.where(g, (v - m1) / n1, -(v - m0) / n0)
    u, inv = np.unique(np.asarray(cluster), return_inverse=True)
    sums = np.bincount(inv, weights=infl)
    se = math.sqrt(float((sums ** 2).sum())) * math.sqrt(len(u) / max(len(u) - 1, 1))
    return dict(a=float(m1), b=float(m0), diff=float(m1 - m0), se=se, z=float((m1 - m0) / se) if se > 0 else float("nan"),
                n_a=n1, n_b=n0)


def team_weeks(season, week, team, drawn, expected, ok):
    """{(season, team): {week: [targets drawn, Base expected targets]}} summed over the team's rows who played."""
    tw = defaultdict(dict)
    for s, w, t, d, e, k in zip(season, week, team, drawn, expected, ok):
        if not k or d != d or e != e:
            continue
        c = tw[(int(s), str(t))].setdefault(int(w), [0.0, 0.0])
        c[0] += float(d)
        c[1] += float(e)
    return tw


def lag4(tw, season, team, week, n=LAG_N, _leak=False):
    """Drawn / expected - 1 over the team's last `n` graded weeks STRICTLY before `week`, this season (None: no
    earlier week, or nothing expected). _leak=True (tests only) lets the row's own week in: the mistake the test
    must catch."""
    weeks = sorted(w for w in tw.get((int(season), str(team)), {}) if (w <= week if _leak else w < week))[-n:]
    if not weeks:
        return None
    d = sum(tw[(int(season), str(team))][w][0] for w in weeks)
    e = sum(tw[(int(season), str(team))][w][1] for w in weeks)
    return (d / e - 1.0) if e > 0 else None


def lag4_rows(tw, season, week, team, n=LAG_N, _leak=False):
    v = [lag4(tw, s, t, int(w), n, _leak) for s, t, w in zip(season, team, week)]
    return np.array([np.nan if x is None else x for x in v], float)


def last4_share(season, week, gsis, lines):
    """(his targets / his team's targets over his last 4 games this season before the week, games counted).
    lines: {gsis: [(season, week, targets, team targets)] sorted}."""
    sh, n = np.full(len(week), np.nan), np.zeros(len(week))
    for i, (s, w, g) in enumerate(zip(season, week, gsis)):
        q = [x for x in lines.get(g, ()) if x[0] == s and x[1] < w][-4:]
        n[i] = len(q)
        if q:
            sh[i] = sum(x[2] for x in q) / max(sum(x[3] for x in q), 1.0)
    return sh, n


def target_lines():
    """{gsis: [(season, week, targets, his team's targets that game)]} from the nflverse weekly stats."""
    rows, team = [], defaultdict(float)
    for s in T:
        with (SO.CACHE / f"stats_player_week_{s}.csv").open(newline="") as fh:
            for r in csv.DictReader(fh):
                if r["season_type"] != "REG":
                    continue
                t = float(r.get("targets") or 0)
                team[(s, int(r["week"]), r["team"])] += t
                rows.append((r["player_id"], s, int(r["week"]), t, r["team"]))
    out = defaultdict(list)
    for g, s, w, t, tm in rows:
        out[g].append((s, w, t, team[(s, w, tm)]))
    for v in out.values():
        v.sort()
    return out


def seq_z(per):
    """Seasons equal: the mean of the seasons' rates, its z against 50%."""
    per = [p for p in per if p is not None and p.get("se")]
    if not per:
        return None
    m = sum(p["above"] for p in per) / len(per)
    se = math.sqrt(sum(p["se"] ** 2 for p in per)) / len(per)
    return dict(above=m, z=(m - 0.5) / se)


def stat(A, m, col="served"):
    m = m & ~np.isnan(A[col])
    n = int(m.sum())
    if n < 30:
        return None
    d = (A["actual"] - A[col])[m]
    ab, za = above_z(d, A["cluster"][m])
    mu = float(d.mean())
    return dict(n=n, lvl=float(A[col][m].mean()), mae=float(np.abs(d).mean()), med=float(np.median(d)), mean=mu,
                zm=float(mu / max(SO.cse(d, A["cluster"][m]), 1e-12)), above=ab, za=za,
                se=float((ab - 0.5) / za) if za else None)


def full(A, m, col="served"):
    """Pooled (rows) + each season + the seasons-equal reading."""
    b = stat(A, m, col)
    if b is None:
        return None
    b["seasons"] = {s: stat(A, m & (A["season"] == s), col) for s in T}
    b["seq"] = seq_z(list(b["seasons"].values()))
    return b


def fmt(b, mean=False):
    if b is None:
        return "n/a"
    if mean:
        return f"{b['n']} | {b['mae']:.3f} | {b['mean']:+.2f} (z {b['zm']:+.1f}) | {100 * b['above']:.1f}%"
    return f"{b['n']} | {b['mae']:.3f} | {b['med']:+.2f} | {b['mean']:+.2f} | {100 * b['above']:.1f}% (z {b['za']:+.1f})"


def short(b):
    return "n/a" if b is None else f"{b['n']}; {b['mae']:.2f}; {b['med']:+.2f}; {b['mean']:+.2f}; {100 * b['above']:.1f}% (z {b['za']:+.1f})"


def slim(b):
    if b is None:
        return None
    o = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in b.items() if k not in ("seasons", "seq", "se", "lvl", "v_rest")}
    if b.get("v_rest"):
        o["top_minus_rest"] = {k: round(float(v), 4) for k, v in b["v_rest"].items()}
    if b.get("seasons"):
        o["seasons"] = {str(s): (None if q is None else [q["n"], round(q["mae"], 3), round(q["med"], 2),
                                                          round(100 * q["above"], 1), round(q["za"], 2)])
                        for s, q in b["seasons"].items()}
        o["seasons_fields"] = "n, MAE, median miss, above %, z"
    if b.get("seq"):
        o["seasons_equal"] = {k: round(v, 4) for k, v in b["seq"].items()}
    return o


def load():
    return pickle.loads((OUT / "frame.pkl").read_bytes())


def save(name, obj):
    p = OUT / "results.json"
    d = json.loads(p.read_text()) if p.exists() else {}
    d[name] = obj
    p.write_text(json.dumps(d, indent=1, default=float))


def pool_of(A, pos):
    return A["k"] & (A["pos"] == pos)


def top(A, pos, n, col="served", lo=0):
    return top_n(A["season"], A["week"], A[col], pool_of(A, pos), n, lo)


# ------------------------------------------------------------------------------------------------------ frame
def rows_sig():
    """The rows file's own signature against this checkout's own_model (FIELDS_VERSION and source hash)."""
    got = json.loads(gzip.decompress((SO.CACHE / "own_model_rows.json.gz").read_bytes()))["sig"]
    src = hashlib.sha256(b"".join((HERE / f).read_bytes() for f in ("own_model.py", "news.py", "status.py"))).hexdigest()[:16]
    return dict(fields_version=OM.FIELDS_VERSION, rows_fields=got.split("|")[-2], rows_src=got.split("|")[-1], src=src,
                ok=got.endswith(f"|{OM.FIELDS_VERSION}|{src}"))


def frame(log=print):
    assert BM.LEVEL_SHIFT_POS == (), "the WR level shift is off (owner, 22 Dec): this frame reads the constant shift"
    sig = rows_sig()
    assert sig["ok"], f"own_model_rows.json.gz was not made by this own_model: {sig}"
    wfv = {p: json.loads(gzip.decompress((SO.WF / f"{p}.json.gz").read_bytes()))["inputs"].get("fields") for p in SO.POS}
    log(f"rows file: FIELDS_VERSION {sig['rows_fields']}, source {sig['rows_src']} = this checkout's own_model; "
        f"walk-forward files' fields {wfv}; DERIVED_R1 {BM.DERIVED_R1}")
    A = SO.frame(log)
    S = pickle.loads(SO.MEASURE.read_bytes())
    rows = json.load(gzip.open(SO.CACHE / "own_model_rows.json.gz"))["rows"]
    for c in EXTRA:
        A[c] = np.array([r[c] if r.get(c) is not None else np.nan for r in rows], float)
    y, order = A["actual"], A["season"] * 100 + A["week"]
    check = {"fields": wfv, "rows_sig": sig}
    for pos in ("RB", "TE"):
        m = (A["pos"] == pos) & ~np.isnan(A["served"]) & ~np.isnan(S["served"])
        check[f"{pos}_gap_to_measure"] = float(np.abs(A["served"] - S["served"])[m].max())
        assert check[f"{pos}_gap_to_measure"] < 1e-9, (pos, check)
    # QB: own_model's rolling-origin number (the measure's Base walk on these rows)
    q = A["pos"] == "QB"
    A["served"][q] = S["served"][q]
    A["u"][q] = S["served"][q]
    kq = A["graded"] & np.isin(A["season"], T) & q & ~np.isnan(A["served"])
    mc = np.zeros(len(y))
    for o in sorted(set(order[kq].tolist())):
        past = kq & (order < o)
        if past.sum() > SO.MIN_ROWS:
            mc[(order == o) & q] = float(np.mean((y - A["served"])[past]))
    A["mean_c"][q] = np.maximum(A["served"] + mc, 0.0)[q]
    A["k"] = A["graded"] & np.isin(A["season"], T) & np.isin(A["pos"], POS4) & ~np.isnan(A["served"])
    gs = np.array([k.split("|")[2] for k in A["key"]])
    A["l4_share"], A["l4_n"] = last4_share(A["season"], A["week"], gs, target_lines())
    for pos in POS4:
        k = pool_of(A, pos)
        per = [float(np.abs(y - A["served"])[k & (A["season"] == s)].mean()) for s in T]
        check[f"{pos}_rows"] = int(k.sum())
        check[f"{pos}_mae_rows"] = float(np.abs(y - A["served"])[k].mean())
        check[f"{pos}_mae_seasons_equal"] = float(np.mean(per))
        check[f"{pos}_last"] = int(order[k].max())
        log(f"{pos}: graded rows {int(k.sum())} to {int(order[k].max())}, MAE {check[f'{pos}_mae_rows']:.4f} "
            f"(seasons equal {check[f'{pos}_mae_seasons_equal']:.4f})")
    check["wr_reference"] = wr_reference(A, log)
    (OUT / "frame.pkl").write_bytes(pickle.dumps(A))
    save("frame", check)
    return A


def wr_reference(A, log):
    """The acceptance check: the WR carry-over report's frame (scripts/dev/rainx.frame on the Blend's own matrix,
    seed 1 shipped files) rebuilt on the same walk-forward file, then compared row by row with this frame."""
    mat = os.environ.get("SB_MAT")
    if not mat or not (Path(mat) / "mat_WR.npz").exists():
        log("WR reference: SB_MAT not given, check skipped")
        return None
    for p in (HERE / "dev" / "rainx", HERE / "dev" / "bakeoff"):
        sys.path.insert(0, str(p))
    import rainx as R  # noqa: E402
    F = R.frame("WR", Path(mat), SO.WF)
    keep = BM.RET_LEAN_POS
    BM.RET_LEAN_POS = ()            # the same frame without the retired return lean (today's export does not serve it)
    try:
        F0 = R.frame("WR", Path(mat), SO.WF)
    finally:
        BM.RET_LEAN_POS = keep
    ok, y = F["ok"], F["y"]
    eq = lambda e, k: float(np.mean([e[k & (F["season"] == s)].mean() for s in T]))     # noqa: E731
    e, e0 = np.abs(F["served"] - y), np.abs(F0["served"] - y)
    idx = {k: i for i, k in enumerate(A["key"]) if A["k"][i] and A["pos"][i] == "WR"}
    j = np.array([idx.get(k, -1) for k in F["key"]])
    both = ok & (j >= 0)
    mine = np.full(len(y), np.nan)
    mine[both] = A["served"][j[both]]
    em = np.abs(mine - y)
    d = np.abs(mine - F0["served"])[both]
    out = dict(ref_rows=int(ok.sum()), ref_last=int(F["sw"][ok].max()), ref_mae=eq(e, ok), ref_mae_no_ret_lean=eq(e0, ok),
               common_rows=int(both.sum()), common_last=int(F["sw"][both].max()),
               ref_only_rows=int((ok & (j < 0)).sum()), mine_only_rows=int(len(idx) - both.sum()),
               common_ref_mae=eq(e, both), common_ref_mae_no_ret_lean=eq(e0, both), common_mine_mae=eq(em, both),
               row_diff_max=float(d.max()), row_diff_mean=float(d.mean()), rows_differ_001=int((d > 0.01).sum()),
               y_diff_max=float(np.abs(y[both] - A["actual"][j[both]]).max()),
               ret_lean_rows=int((np.abs(F["served"] - F0["served"])[ok] > 1e-9).sum()))
    out["pass_ref"] = abs(out["ref_mae"] - 4.4587) <= 0.002
    out["pass_common"] = abs(out["common_mine_mae"] - out["common_ref_mae"]) <= 0.002
    log("WR reference (wr_carry_on seed 1, 4.4587 on 13,479 rows): " + json.dumps(out))
    return out


# ------------------------------------------------------------------------------------------------------- bias
def pairs(A, m, seed=20261226):
    """Pick-right on the rows of `m`, pairs inside a week: all and close (numbers within 3), SE by a bootstrap over
    weeks; pooled and by season."""
    order = A["season"] * 100 + A["week"]
    wk = np.unique(order[m])
    tab = []
    for o in wk:
        i = np.where(m & (order == o))[0]
        h = PW.hit_rate([((0,), float(A["served"][x]), float(A["actual"][x])) for x in i], close=CLOSE)
        tab.append((o // 100, h["pairs"], (h["hit"] or 0) * h["pairs"], h["close_pairs"], (h["close_hit"] or 0) * h["close_pairs"]))
    X = np.array(tab, float)
    rng = np.random.default_rng(seed)

    def one(X):
        if not len(X) or X[:, 3].sum() == 0:
            return None
        dr = rng.integers(0, len(X), size=(BOOT, len(X)))
        r = lambda Z, c: Z[:, c + 1].sum() / max(Z[:, c].sum(), 1)       # noqa: E731
        return dict(pairs=int(X[:, 1].sum()), hit=float(r(X, 1)), hit_se=float(np.std([r(X[q], 1) for q in dr])),
                    close_pairs=int(X[:, 3].sum()), close_hit=float(r(X, 3)), close_se=float(np.std([r(X[q], 3) for q in dr])))
    out = one(X)
    out["seasons"] = {str(s): one(X[X[:, 0] == s]) for s in T}
    return out


def bias(log=print):
    A = load()
    y = A["actual"]
    res, mv, pr = {}, {}, {}
    log("\n### 1. gate_starters_remeasure: scored minus served, pooled 2021-26\n")
    log("| Position | Rows | n | MAE | Median miss | Mean miss | Above the number (z v 50%) | Seasons equal: above (z) | Bar | Over the bar | Above-rate, top N minus the rest (z) |\n|---|---|---|---|---|---|---|---|---|---|---|")
    for p in POS4:
        base = pool_of(A, p)
        for n in CELLS[p]:
            m = top(A, p, n)
            b, r = full(A, m), full(A, base & ~m)
            bar = WR_BAR if (p == "WR" and n in (24, 36)) else OTHER_BAR
            b["bar"], b["over"] = bar, bool(b["za"] >= bar)
            v = (y - A["served"] > 0).astype(float)
            b["v_rest"] = diff_z(v[base], m[base], A["cluster"][base])      # reported beside the rule, not part of it
            res[f"{p} top {n}"], res[f"{p} rest of top {n}"] = b, r
            for nm, q in ((f"top {n}", b), (f"the rest (below top {n})", r)):
                log(f"| {p} | {nm} | {fmt(q)} | {100 * q['seq']['above']:.1f}% (z {q['seq']['z']:+.1f}) | "
                    + (f"z {bar:+.1f} | {'YES' if q['over'] else 'no'} | {100 * b['v_rest']['diff']:+.1f} (z {b['v_rest']['z']:+.1f}) |" if q is b else "| | |"))
        res[f"{p} all"] = full(A, base)
        log(f"| {p} | all | {fmt(res[f'{p} all'])} | {100 * res[f'{p} all']['seq']['above']:.1f}% (z {res[f'{p} all']['seq']['z']:+.1f}) | | | |")
    log("\n### 1b. The same cells by season (n; MAE; median miss; mean miss; above, z v 50%)\n")
    log("| Cell | " + " | ".join(str(s) for s in T) + " |\n|---|" + "---|" * len(T))
    for nm, b in res.items():
        log(f"| {nm} | " + " | ".join(short(b["seasons"][s]) for s in T) + " |")
    over = [nm for nm, b in res.items() if b.get("over")]
    log(f"\nRegistered rule: a gap remains if WR top 24 or top 36 is at z >= {WR_BAR:+.1f}, or any other listed cell at "
        f"z >= {OTHER_BAR:+.1f}. Cells over their bar: {over or 'none'}.")
    save("gate_starters_remeasure", dict(cells={k: slim(v) for k, v in res.items()}, over=over, gap_remains=bool(over)))

    log("\n### 2. mean_vs_median: the same cells against a walk-forward mean\n")
    log("| Position | Rows | n | MAE v the mean | Mean miss v the mean (z) | Above the mean | Median-number mean miss (z) |\n|---|---|---|---|---|---|---|")
    for p in POS4:
        base = pool_of(A, p)
        for n in CELLS[p]:
            m = top(A, p, n)
            for nm, q in ((f"top {n}", m), (f"the rest (below top {n})", base & ~m)):
                bm, b = full(A, q, "mean_c"), stat(A, q)
                mv[f"{p} {nm}"] = bm
                log(f"| {p} | {nm} | {fmt(bm, True)} | {b['mean']:+.2f} (z {b['zm']:+.1f}) |")
    log("\n### 2b. Starters' mean miss v the walk-forward mean, by season (z)\n")
    log("| Cell | " + " | ".join(str(s) for s in T) + " |\n|---|" + "---|" * len(T))
    for p in POS4:
        k = f"{p} top {START[p]}"
        log(f"| {k} | " + " | ".join((lambda q: "n/a" if q is None else f"{q['mean']:+.2f} (z {q['zm']:+.1f})")(mv[k]["seasons"][s]) for s in T) + " |")
    log("\n### 2c. Slope of scored on served (median regression; 1 = no shrinkage)\n")
    log("| Position | Starters | All rows | Starters by season |\n|---|---|---|---|")
    sl = {}
    for p in POS4:
        base, m = pool_of(A, p), top(A, p, START[p])
        per = {s: SO.qslope(A["served"][m & (A["season"] == s)], y[m & (A["season"] == s)]) for s in T}
        sl[p] = dict(starters=SO.qslope(A["served"][m], y[m]), all=SO.qslope(A["served"][base], y[base]), seasons=per)
        log(f"| {p} (top {START[p]}) | {sl[p]['starters']:.3f} | {sl[p]['all']:.3f} | " + " ".join(f"{s}: {v:.2f}" for s, v in per.items()) + " |")
    save("mean_vs_median", dict(cells={k: slim(v) for k, v in mv.items()}, slope=sl))

    log("\n### 7. Close pairs on the control: pick-right among each position's starters (pairs inside a week)\n")
    log("| Position | All pairs | Picked right | Close pairs (within 3) | Picked right (SE) | " + " | ".join(str(s) for s in T) + " |\n|---|---|---|---|---|" + "---|" * len(T))
    for p in POS4:
        h = pairs(A, top(A, p, START[p]))
        pr[p] = h
        log(f"| {p} top {START[p]} | {h['pairs']} | {100 * h['hit']:.2f}% | {h['close_pairs']} | {100 * h['close_hit']:.2f}% ({100 * h['close_se']:.2f}) | "
            + " | ".join((lambda q: "n/a" if q is None else f"{100 * q['close_hit']:.1f}% ({q['close_pairs']})")(h["seasons"][str(s)]) for s in T) + " |")
    save("close_pairs_by_season", pr)

    # the hi-line layer (RB, TE; live since 16 Dec) is not in the registered frame: the same gate cells with it applied
    log("\n### 1c. gate_with_hi_line (registered as a diagnostic before it was run): RB and TE cells with the implied-25+ layer\n")
    log("| Position | Rows | n | MAE | Median miss | Mean miss | Above the number (z v 50%) |\n|---|---|---|---|---|---|---|")
    hl = {}
    for p in ("RB", "TE"):
        if p not in BM.HI_LINE_POS:
            continue
        A["_hl"], _ = SO.hi_line(A, p)
        for n in CELLS[p]:
            hl[f"{p} top {n}"] = full(A, top(A, p, n), "_hl")       # the control's top N rows, the lifted number
            log(f"| {p} | top {n} | {fmt(hl[f'{p} top {n}'])} |")
    save("gate_with_hi_line", {k: slim(v) for k, v in hl.items()})
    return res


# ------------------------------------------------------------------------------------------------------- diag
def split(A, m, g, log, name_a, name_b, label):
    """Two groups of the rows `m`: stats for each and the above-rate difference (clustered z)."""
    a, b = stat(A, m & g), stat(A, m & ~g)
    v = ((A["actual"] - A["served"]) > 0).astype(float)
    d = diff_z(v[m], g[m], A["cluster"][m])
    per = {}
    for s in T:
        q = m & (A["season"] == s)
        per[str(s)] = diff_z(v[q], g[q], A["cluster"][q])
    for nm, q in ((name_a, a), (name_b, b)):
        log(f"| {label} | {nm} | {fmt(q)} |")
    dz = "n/a" if d is None else f"{100 * d['diff']:+.1f} points (z {d['z']:+.2f})"
    log(f"| {label} | difference in above-rate | | | | | {dz}; seasons z "
        + " ".join("n/a" if x is None else f"{x['z']:+.1f}" for x in per.values()) + " |")
    return dict(a=slim(a), b=slim(b), diff=d, seasons={k: (None if x is None else [round(100 * x["diff"], 2), round(x["z"], 2), x["n_a"], x["n_b"]]) for k, x in per.items()})


HEAD = "| Rows | Group | n | MAE | Median miss | Mean miss | Above the number (z v 50%) |\n|---|---|---|---|---|---|---|"


def diag(log=print):
    A = load()
    y = A["actual"]
    skill = np.isin(A["pos"], SO.POS)
    exp = np.where(A["pos"] == "TE", A["om_xtgt_q"], A["om_xtgt_cq"])
    played = A["graded"] & np.isin(A["season"], T) & skill
    tw = team_weeks(A["season"], A["week"], A["team"], A["a_tgt"], exp, played)
    out = {}
    for n, key in ((LAG_N, "lag4"),):
        A[key] = lag4_rows(tw, A["season"], A["week"], A["team"], n)
    wr = pool_of(A, "WR") & (A["served"] >= SERVED_MIN) & ~np.isnan(A["lag4"])
    hi, lo = A["lag4"] >= LAG_HI, A["lag4"] <= LAG_LO
    log("\n### 3. diag_denominator: WR rows served 5+, by the team's trailing-4-week drawn / expected targets\n")
    log(HEAD)
    bands = [("lag4 <= 0 (expected at or above drawn)", lo), ("0 to +10%", ~lo & ~hi), ("lag4 >= +10% (drew more than expected)", hi)]
    bs = {}
    for nm, g in bands:
        bs[nm] = full(A, wr & g)
        log(f"| WR served 5+ | {nm} ({100 * (wr & g).sum() / wr.sum():.0f}% of rows) | {fmt(bs[nm])} |")
    v = (y - A["served"] > 0).astype(float)
    sel = wr & (hi | lo)
    d = diff_z(v[sel], hi[sel], A["cluster"][sel])
    per = {s: diff_z(v[sel & (A["season"] == s)], hi[sel & (A["season"] == s)], A["cluster"][sel & (A["season"] == s)]) for s in T}
    ok = [x for x in per.values() if x]
    seq = dict(diff=float(np.mean([x["diff"] for x in ok])), se=math.sqrt(sum(x["se"] ** 2 for x in ok)) / len(ok))
    seq["z"] = seq["diff"] / seq["se"]
    mae = diff_z(np.abs(y - A["served"])[sel], hi[sel], A["cluster"][sel])
    med = float(np.median((y - A["served"])[wr & hi]) - np.median((y - A["served"])[wr & lo]))
    passed = bool(d["z"] >= DIAG_BAR)
    log(f"\n**Above-rate, lag4 >= +10% minus lag4 <= 0: {100 * d['diff']:+.2f} points, z {d['z']:+.2f}** (bar z >= {DIAG_BAR:+.1f}: "
        f"{'PASS' if passed else 'FAIL'}); seasons equal {100 * seq['diff']:+.2f}, z {seq['z']:+.2f}; median miss difference {med:+.2f}; "
        f"MAE difference {mae['diff']:+.3f} (z {mae['z']:+.1f}).")
    log("\n| Season | WR rows served 5+ | lag4 <= 0 | 0 to +10% | >= +10% | Mean lag4 (rows) | Mean lag4 (team-weeks) | Above: hi minus lo (z) |\n|---|---|---|---|---|---|---|---|")
    tws = {}
    for (s, t), wk in tw.items():
        for w in wk:
            x = lag4(tw, s, t, w)
            if x is not None:
                tws.setdefault(s, []).append(x)
    for s in T:
        q = wr & (A["season"] == s)
        log(f"| {s} | {int(q.sum())} | {100 * (q & lo).sum() / q.sum():.0f}% | {100 * (q & ~lo & ~hi).sum() / q.sum():.0f}% | "
            f"{100 * (q & hi).sum() / q.sum():.0f}% | {100 * A['lag4'][q].mean():+.1f}% | {100 * np.mean(tws[s]):+.1f}% | "
            + ("n/a" if per[s] is None else f"{100 * per[s]['diff']:+.1f} (z {per[s]['z']:+.1f})") + " |")
    allw = [x for v_ in tws.values() for x in v_]
    # robustness, not the gate: a full four earlier weeks only; WR starters only; lag4 as a slope
    A["lag4_full"] = np.where(np.array([len([w for w in tw.get((int(s), str(t)), {}) if w < wk]) >= LAG_N
                                         for s, t, wk in zip(A["season"], A["team"], A["week"])]), A["lag4"], np.nan)
    rob = {}
    for nm, m in (("four full earlier weeks only", wr & ~np.isnan(A["lag4_full"])), ("WR top 36 only", wr & top(A, "WR", 36)),
                  ("every WR row (no served floor)", pool_of(A, "WR") & ~np.isnan(A["lag4"]))):
        q = m & (hi | lo)
        rob[nm] = diff_z(v[q], hi[q], A["cluster"][q])
        log(f"\nRobustness ({nm}): {100 * rob[nm]['diff']:+.2f} points, z {rob[nm]['z']:+.2f} (n {rob[nm]['n_a']} v {rob[nm]['n_b']}).")
    out["diag_denominator"] = dict(z=d["z"], diff=d["diff"], n_hi=d["n_a"], n_lo=d["n_b"], above_hi=d["a"], above_lo=d["b"],
                                   passed=passed, bar=DIAG_BAR, seasons_equal=seq, median_miss_diff=med, mae_diff=mae,
                                   seasons={str(s): (None if x is None else [round(100 * x["diff"], 2), round(x["z"], 2), x["n_a"], x["n_b"]]) for s, x in per.items()},
                                   bands={k: slim(b) for k, b in bs.items()},
                                   share={k: float((wr & g).sum() / wr.sum()) for k, g in bands},
                                   mean_lag4_rows={str(s): float(A["lag4"][wr & (A["season"] == s)].mean()) for s in T},
                                   mean_lag4_team_weeks={str(s): float(np.mean(tws[s])) for s in T},
                                   mean_lag4_all_team_weeks=float(np.mean(allw)), robustness=rob)

    log("\n### 4. diag_rank_member: starters where the rank member is served v the rank-free recipe\n")
    log(HEAD)
    rk = {}
    for p in SO.POS:
        m = top(A, p, START[p])
        rk[p] = split(A, m, A["rank"], log, "rank member served", "rank-free recipe served", f"{p} top {START[p]}")
        gap = A["r3"] - A["alt"]
        has = m & ~np.isnan(gap)
        qs = np.nanquantile(gap[has], [1 / 3, 2 / 3])
        ter = [(f"rank member minus rank-free, low third (under {qs[0]:+.2f})", has & (gap < qs[0])),
               (f"middle third", has & (gap >= qs[0]) & (gap < qs[1])), (f"high third ({qs[1]:+.2f}+)", has & (gap >= qs[1]))]
        for nm, g in ter:
            log(f"| {p} top {START[p]} | {nm} | {fmt(stat(A, g))} |")
        hiT, loT = ter[2][1], ter[0][1]
        q = hiT | loT
        rk[p]["tercile_hi_minus_lo"] = diff_z(v[q], hiT[q], A["cluster"][q])
        rk[p]["terciles"] = [slim(stat(A, g)) for _, g in ter]
        log(f"| {p} top {START[p]} | high third minus low third, above-rate | | | | | {100 * rk[p]['tercile_hi_minus_lo']['diff']:+.1f} points (z {rk[p]['tercile_hi_minus_lo']['z']:+.2f}) |")
    out["diag_rank_member"] = rk

    log("\n### 5. diag_recency: WR starters whose last-4 target share is 6+ points above the share input\n")
    log(HEAD)
    m = top(A, "WR", START["WR"])
    g = (A["l4_n"] >= 4) & ((A["l4_share"] - A["om_tsh_c"]) >= RECENCY_GAP)
    out["diag_recency"] = split(A, m, g, log, "last-4 share 6+ points above the input (4 games this season)", "the rest", "WR top 36")
    out["diag_recency"]["top24"] = split(A, top(A, "WR", 24), g, log, "last-4 share 6+ points above the input", "the rest", "WR top 24")

    log("\n### 6. diag_return_points: starters with return points in the Base input (om_ret > 0) v without\n")
    log(HEAD)
    out["diag_return_points"] = {p: split(A, top(A, p, START[p]), np.nan_to_num(A["om_ret"]) > 0, log, "om_ret > 0", "no return points",
                                          f"{p} top {START[p]}") for p in ("WR", "RB")}
    for k, val in out.items():
        save(k, val)
    return out


# ----------------------------------------------------------------------------------------------------- record
def headline(R):
    """One contrast per diagnostic (the above-rate difference's z), to name the strongest."""
    h = {"diag_denominator": R["diag_denominator"]["z"]}
    rk = R["diag_rank_member"]
    cand = [(abs(x["z"]), x["z"]) for p in rk for x in ((rk[p].get("diff")), rk[p].get("tercile_hi_minus_lo")) if x]
    h["diag_rank_member"] = max(cand)[1] if cand else None
    h["diag_recency"] = (R["diag_recency"].get("diff") or {}).get("z")
    rp = [(abs(x["diff"]["z"]), x["diff"]["z"]) for x in R["diag_return_points"].values() if x.get("diff")]
    h["diag_return_points"] = max(rp)[1] if rp else None
    return h


def record(log=print):
    R = json.loads((OUT / "results.json").read_text())
    reg = P.Registry(REG)
    g = R["gate_starters_remeasure"]
    dd = R["diag_denominator"]
    h = headline(R)
    strongest = max((k for k in h if h[k] is not None), key=lambda k: abs(h[k]))
    cells = {k: dict(n=c["n"], mae=c["mae"], median_miss=c["med"], mean_miss=c["mean"], above=c["above"], z=c["za"],
                     bar=c["bar"], over=c["over"]) for k, c in g["cells"].items() if "bar" in c}
    gate = dict(gap_remains=g["gap_remains"], cells=cells, diag_denominator=dict(z=round(dd["z"], 3), **{"pass": dd["passed"]}),
                diagnostic_z=h, strongest_diagnostic=strongest, primary_goes_ahead=bool(dd["passed"]),
                primary="scored in a later task" if dd["passed"] else "not run (gate)",
                # beside the rule, not part of it: above-rate of the top N minus the rest of the position
                top_minus_rest={k: [c["top_minus_rest"]["diff"], c["top_minus_rest"]["z"]] for k, c in g["cells"].items()
                                if "top_minus_rest" in c},
                frame=dict(rows={p: R["frame"][f"{p}_rows"] for p in POS4}, last={p: R["frame"][f"{p}_last"] for p in POS4},
                           fields=R["frame"]["fields"]))
    for name in ("gate_starters_remeasure", "mean_vs_median", "diag_denominator", "diag_rank_member", "diag_recency",
                 "diag_return_points", "close_pairs_by_season", "gate_with_hi_line"):
        res = R[name]
        if name == "gate_starters_remeasure":
            res = dict(gap_remains=g["gap_remains"], over=g["over"], cells=cells,
                       seasons={k: g["cells"][k]["seasons"] for k in cells})
        reg.record(IDEA, name, res)
    if not dd["passed"]:
        reg.record(IDEA, PRIMARY, {"summary": "not run (gate)", "why": f"diag_denominator z {dd['z']:+.2f} under the registered "
                                   f"bar {DIAG_BAR:+.1f}; gap_remains {g['gap_remains']}; nothing adopted this round"})
    GATE.parent.mkdir(parents=True, exist_ok=True)
    GATE.write_text(json.dumps(gate, indent=1, default=float) + "\n")
    log(json.dumps({k: v for k, v in gate.items() if k != "cells"}, default=float))
    return gate


class Tee:
    def __init__(self, path):
        self.f = open(path, "w")

    def __call__(self, s=""):
        print(s, flush=True)
        self.f.write(str(s) + "\n")
        self.f.flush()


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "bias"
    OUT.mkdir(parents=True, exist_ok=True)
    {"frame": frame, "bias": bias, "diag": diag, "record": record}[cmd](Tee(OUT / f"{cmd}.md"))
