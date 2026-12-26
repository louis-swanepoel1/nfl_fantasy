"""Future weeks on this week's model: the scores (offline research; numpy). Nothing live reads this.

Idea future_same_model (reports/registry/future_same_model.jsonl, registered in commit 8c1222af BEFORE any score).
Reads the values scripts/dev/futuremodel/frame.py made (.cache/futuremodel/fm_<POS>_<season>.json) and the old
frame's graded rows (BLEND_TREE/.cache/tridirect/frame/research_later_weeks_rows.json.gz: weeks w0+1..w0+5 he
played for the same team, league-scoring points, the target team-game), the source
scripts/dev/basecheap/base_cheap.py reads.

    BLEND_TREE=/home/user/nfl_fantasy/.claude/worktrees/basecheap python scripts/dev/futuremodel/score.py run
    ... score.py run --no-record      # the numbers only, the registry untouched

Writes reports/future_same_model.json and one result line per registered variant.

CONTROL (scores exactly 0), per the registration: h = 1 the Blend on next week's game (old N); h >= 2 median
0.5 x N + 0.5 x neutral; h >= 2 mean the same on the means, then at RB/WR 0.70 x it + 0.30 x own_model's own later
value (0.5 x own N + 0.5 x own neutral, means); N missing (his bye) -> the level; no own number -> today's value.
Losses: (1) weekly MAE, median basis, clustered by target team-game; (2) pick-right on close pairs (same origin,
position and target week, control within 10%), clustered by target week; (3) the five-week sum on the mean basis,
one row per player-origin, clustered by team-season.
"""
from __future__ import annotations

import gzip
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve()
SCRIPTS = HERE.parents[2]
ROOT = SCRIPTS.parent
sys.path[:0] = [str(SCRIPTS)]
import protocol as P  # noqa: E402

TREE = Path(os.environ.get("BLEND_TREE", ROOT)).resolve()
FM = ROOT / ".cache" / "futuremodel"
ROWS = TREE / ".cache" / "tridirect" / "frame" / "research_later_weeks_rows.json.gz"
OUT = ROOT / "reports" / "future_same_model.json"
REG = P.REGISTRY_DIR / "future_same_model.jsonl"
IDEA, PRIMARY = "future_same_model", "same_model_own_game"
SOUND = ("the owner's rule of 25 Dec 2026, 'Future weeks should use the same model that is used for this week': one "
         "model for one quantity; every input of the future row is a real point-in-time number or a named stand-in "
         "the live build can make, and nothing is fitted on the scored rows")
POS = ("RB", "WR", "TE")
SEASONS = tuple(P.ADOPT_SEASONS)
HS = (1, 2, 3, 4, 5)
SHARE = {"RB": 0.30, "WR": 0.30, "TE": 0.0}        # later_weeks.DERIVED_R1_FLAT
TOP = 24                                            # starters: top 24 at the position on the control at the origin
CLOSE = 0.10
HBAND = {1: "h1", 2: "h2-3", 3: "h2-3", 4: "h4-5", 5: "h4-5"}
VARS = ("control", "primary", "flat", "recipe_only", "lean_held", "hold", "closing")


def wband(w0):
    return "w3-6" if w0 <= 6 else ("w7-12" if w0 <= 12 else "w13-15")


def _gz(path):
    return json.loads(gzip.decompress(Path(path).read_bytes()))


def _mix(n, neu, lvl, i):
    """0.5 x next + 0.5 x neutral on basis i (0 median, 1 mean); next missing -> the level."""
    a = n[i] if n and n[i] is not None else lvl[i]
    return 0.5 * a + 0.5 * neu[i]


def values(v, pos, h):
    """{variant: (median, mean)} for one player-origin entry `v` at horizon h; None where a variant has no number."""
    o = v["old"]
    N, neu, L = o.get("N"), o["neu"], o["L"]
    own = v.get("own")
    sh = SHARE[pos]
    out = {}

    def base(i):                      # own_model's own later value on basis i
        if not own:
            return None
        x = own["med"] if i == 0 else own["mean"]
        if x[2] is None or (x[1] is None and x[0] is None):
            return None
        return 0.5 * (x[1] if x[1] is not None else x[0]) + 0.5 * x[2]

    def served(n_, neu_, lvl, med_share=False):
        if h == 1:
            return (n_[0], n_[1]) if n_ and n_[0] is not None else (lvl[0], lvl[1])
        c0, c1 = _mix(n_, neu_, lvl, 0), _mix(n_, neu_, lvl, 1)
        b1, b0 = base(1), base(0)
        if sh and b1 is not None:
            c1 = (1 - sh) * c1 + sh * b1
        if med_share and sh and b0 is not None:
            c0 = (1 - sh) * c0 + sh * b0
        return (c0, c1)

    out["control"] = served(N, neu, L)
    out["lean_held"] = served(N, neu, L, med_share=True)
    ro = v.get("RO") or {}
    out["recipe_only"] = served(ro.get("N"), ro["neu"], L) if ro.get("neu") else None
    p = v["P"].get(str(h))
    out["primary"] = (p[0], p[1]) if p else None
    if h == 1:
        out["closing"] = out["primary"]
    else:
        c = (v.get("PC") or {}).get(str(h))
        out["closing"] = (c[0], c[1]) if c else None
    p1, nt, t0 = v["P"].get("1"), v.get("NT"), v.get("this0")
    if h == 1:
        out["flat"] = out["primary"]
    elif nt:
        a = p1 or t0                   # next week missing (his bye) -> this week's served number, the level
        out["flat"] = (0.5 * a[0] + 0.5 * nt[0], 0.5 * a[1] + 0.5 * nt[1]) if a else None
    else:
        out["flat"] = None
    lt = v.get("L_this")
    out["hold"] = (lt[0], lt[1]) if lt and lt[0] is not None else None
    pn = (v.get("PN") or {}).get(str(h))
    out["nested"] = (pn[0], pn[1]) if pn else None
    return out


def load():
    vals = {}
    for f in sorted(FM.glob("fm_*_*.json")):
        pos = f.name.split("_")[1]
        for k, v in json.loads(f.read_text())["vals"].items():
            vals[(pos, k)] = v
    # starters: top 24 at the position on the control's later-week number (median) at the origin, among every
    # player the frame has at that origin
    by = defaultdict(list)
    for (pos, k), v in vals.items():
        s, w0, pid = k.split("|")
        o = v["old"]
        by[(pos, s, w0)].append((-_mix(o.get("N"), o["neu"], o["L"], 0), pid))
    start = set()
    for (pos, s, w0), xs in by.items():
        for _, pid in sorted(xs)[:TOP]:
            start.add((pos, f"{s}|{w0}|{pid}"))
    rs = [r for r in _gz(ROWS) if r["s"] in SEASONS and r["h"] in HS and r["pos"] in POS]
    drop = defaultdict(int)
    keep = []
    for r in rs:
        k = (r["pos"], f"{r['s']}|{r['w0']}|{r['key']}")
        v = vals.get(k)
        if v is None:
            drop["no value entry"] += 1
            continue
        x = values(v, r["pos"], r["h"])
        if x["primary"] is None:
            drop[f"no primary number h{r['h']}"] += 1
            continue
        miss = [nm for nm in VARS if x[nm] is None or x[nm][0] is None or x[nm][1] is None]
        if miss:
            drop["no " + "+".join(miss)] += 1
            continue
        keep.append((r, x, k, v))
    n = len(keep)
    F = {"s": np.array([r["s"] for r, *_ in keep]), "w0": np.array([r["w0"] for r, *_ in keep]),
         "h": np.array([r["h"] for r, *_ in keep]), "pos": np.array([r["pos"] for r, *_ in keep]),
         "y": np.array([r["actual"] for r, *_ in keep], float), "cl": np.array([r["cluster"] for r, *_ in keep]),
         "start": np.array([k in start for _, _, k, _ in keep]),
         "po": np.array([k[0] + "|" + k[1] for _, _, k, _ in keep]),
         "team": np.array([str(v.get("team0")) for *_, v in keep])}
    F["hb"] = np.array([HBAND[h] for h in F["h"]])
    F["wb"] = np.array([wband(w) for w in F["w0"]])
    V = {nm: (np.array([x[nm][0] for _, x, *_ in keep], float), np.array([x[nm][1] for _, x, *_ in keep], float)) for nm in VARS}
    nest = np.array([x["nested"] is not None for _, x, *_ in keep])
    V["nested"] = (np.array([x["nested"][0] if x["nested"] else np.nan for _, x, *_ in keep], float),
                   np.array([x["nested"][1] if x["nested"] else np.nan for _, x, *_ in keep], float))
    F["nested"] = nest
    return F, V, {"rows_in_source": len(rs), "kept": n, "dropped": dict(drop)}


# ------------------------------------------------------------------------------------------------ comparisons
def cmp(y, a, b, cl, mask=None):
    """Paired |a - y| - |b - y| (+ = b better), cluster-robust SE as stats.cluster_mean."""
    if mask is not None:
        y, a, b, cl = y[mask], a[mask], b[mask], cl[mask]
    n = len(y)
    if n == 0:
        return None
    la, lb = np.abs(a - y), np.abs(b - y)
    d = la - lb
    mean = float(d.mean())
    g = np.unique(cl, return_inverse=True)[1]
    G = int(g.max()) + 1
    if not d.any():
        se, z = 0.0, 0.0
    elif G < 2:
        se = z = None
    else:
        sums = np.bincount(g, weights=d - mean, minlength=G)
        se = float(np.sqrt(G / (G - 1) * (sums ** 2).sum()) / n)
        z = None if se == 0 else mean / se
    ma = float(la.mean())
    return {"gain": mean, "se": se, "z": None if z is None else round(z, 2), "n": n, "mae_a": ma, "mae_b": float(lb.mean()),
            "pct": mean / ma if ma else None}


def short(c):
    return None if c is None else {"pct": round(100 * (c["pct"] or 0), 3), "z": c["z"], "n": c["n"],
                                   "gain": round(c["gain"], 4), "mae": round(c["mae_a"], 4)}


def cells(y, a, b, cl, F, mask=None, horizon=True):
    m0 = np.ones(len(y), bool) if mask is None else mask
    out = {"pooled": cmp(y, a, b, cl, m0), "seasons": {int(s): cmp(y, a, b, cl, m0 & (F["s"] == s)) for s in SEASONS},
           "starters": cmp(y, a, b, cl, m0 & F["start"]), "rest": cmp(y, a, b, cl, m0 & ~F["start"]),
           "pos": {p: cmp(y, a, b, cl, m0 & (F["pos"] == p)) for p in POS},
           "starters_pos": {p: cmp(y, a, b, cl, m0 & F["start"] & (F["pos"] == p)) for p in POS},
           "band": {w: cmp(y, a, b, cl, m0 & (F["wb"] == w)) for w in ("w3-6", "w7-12", "w13-15")}}
    out["seasons"] = {s: c for s, c in out["seasons"].items() if c}
    if horizon:
        out["horizon"] = {h: cmp(y, a, b, cl, m0 & (F["hb"] == h)) for h in ("h1", "h2-3", "h4-5")}
        out["horizon_each"] = {f"h{h}": cmp(y, a, b, cl, m0 & (F["h"] == h)) for h in HS}
    return out


def tidy(c):
    def t(x):
        if x is None:
            return None
        if "gain" in x and "n" in x:
            return short(x)
        return {str(k): t(v) for k, v in x.items()}
    return t(c)


def sum_frame(F):
    """One row per player-origin: his graded weeks summed. Cluster = team-season."""
    codes, g = np.unique(F["po"], return_inverse=True)
    k = len(codes)
    first = np.zeros(k, int)
    first[g[::-1]] = np.arange(len(g))[::-1]
    R = {x: F[x][first] for x in ("s", "w0", "pos", "start", "wb", "team")}
    R["y"] = np.bincount(g, weights=F["y"], minlength=k)
    R["n"] = np.bincount(g, minlength=k)
    R["cl"] = np.char.add(np.char.add(R["s"].astype(str), "|"), R["team"])
    R["g"], R["k"] = g, k
    return R


def pairs(F, base):
    """Close pairs: same origin, position and target week, control (median) values within 10% of the higher."""
    grp = defaultdict(list)
    for i in range(len(F["y"])):
        grp[(int(F["s"][i]), int(F["w0"][i]), str(F["pos"][i]), int(F["h"][i]))].append(i)
    pa, pb = [], []
    for key, ii in sorted(grp.items()):
        ii = np.array(ii)
        cv = base[ii]
        a, b = np.triu_indices(len(ii), 1)
        hi = np.maximum(cv[a], cv[b])
        ok = (hi > 0) & (np.abs(cv[a] - cv[b]) <= CLOSE * hi)
        pa.append(ii[a[ok]]); pb.append(ii[b[ok]])
    pa, pb = np.concatenate(pa), np.concatenate(pb)
    return {"a": pa, "b": pb, "sy": np.sign(F["y"][pa] - F["y"][pb]),
            "cl": F["s"][pa] * 100 + F["w0"][pa] + F["h"][pa],             # the target week
            "s": F["s"][pa], "pos": F["pos"][pa], "hb": F["hb"][pa], "wb": F["wb"][pa],
            "start": F["start"][pa] & F["start"][pb]}


def pick(Pr, v, base, mask=None):
    def hits(x):
        sv = np.sign(x[Pr["a"]] - x[Pr["b"]])
        return np.where((sv == 0) | (Pr["sy"] == 0), 0.5, (sv == Pr["sy"]).astype(float))
    hv, hb = hits(v), hits(base)
    flip = np.sign(v[Pr["a"]] - v[Pr["b"]]) != np.sign(base[Pr["a"]] - base[Pr["b"]])
    m0 = np.ones(len(hv), bool) if mask is None else mask

    def one(m):
        m = m & m0
        if not m.any():
            return None
        d = (hv - hb)[m]
        mean = float(d.mean())
        g = np.unique(Pr["cl"][m], return_inverse=True)[1]
        G = int(g.max()) + 1
        sums = np.bincount(g, weights=d - mean, minlength=G)
        se = float(np.sqrt(G / (G - 1) * (sums ** 2).sum()) / len(d)) if G > 1 else None
        z = 0.0 if not d.any() else (None if not se else round(mean / se, 2))
        return {"pairs": int(m.sum()), "rate_control": round(100 * float(hb[m].mean()), 2), "rate": round(100 * float(hv[m].mean()), 2),
                "gain_pts": round(100 * mean, 3), "z": z, "flipped_pct": round(100 * float(flip[m].mean()), 1)}
    al = np.ones(len(hv), bool)
    return {"pooled": one(al), "seasons": {int(s): one(Pr["s"] == s) for s in SEASONS}, "starters": one(Pr["start"]),
            "pos": {p: one(Pr["pos"] == p) for p in POS}, "horizon": {h: one(Pr["hb"] == h) for h in ("h1", "h2-3", "h4-5")},
            "band": {w: one(Pr["wb"] == w) for w in ("w3-6", "w7-12", "w13-15")}}


def zf(x):
    return -99.0 if x is None else x


def run(record=True):
    F, V, counts = load()
    y, cl = F["y"], F["cl"]
    R = sum_frame(F)
    Pr = pairs(F, V["control"][0])

    def rsum(v, mask=None):
        w = v if mask is None else np.where(mask, v, 0.0)
        return np.bincount(R["g"], weights=w, minlength=R["k"])

    out = {"frame": {**counts, "by_pos": {p: int((F["pos"] == p).sum()) for p in POS},
                     "by_season": {int(s): int((F["s"] == s).sum()) for s in SEASONS},
                     "by_h": {int(h): int((F["h"] == h).sum()) for h in HS}, "starters": int(F["start"].sum()),
                     "player_origins": int(R["k"]), "close_pairs": int(len(Pr["a"])),
                     "team_games": int(len(set(cl.tolist()))),
                     "mae_control_median": round(float(np.abs(V["control"][0] - y).mean()), 4),
                     "sum_mae_control_mean": round(float(np.abs(rsum(V["control"][1]) - R["y"]).mean()), 3),
                     "starters_rule": "top 24 at the position on the control's later-week median (0.5 x next + 0.5 x neutral) at the origin",
                     "bias": {nm: {p: {"median": round(float((V[nm][0] - y)[F["pos"] == p].mean()), 3),
                                       "mean": round(float((V[nm][1] - y)[F["pos"] == p].mean()), 3)} for p in POS}
                              for nm in ("control", "primary", "flat")}}}

    def evaluate(nm, ctrl="control", mask=None, entry=None, by_pos=True):
        a, b = V[ctrl], V[nm]
        m0 = np.ones(len(y), bool) if mask is None else mask
        rm = np.bincount(R["g"], weights=m0.astype(float), minlength=R["k"]) > 0

        def three(m, rmask, pm):
            wk = cells(y, a[0], b[0], cl, F, m)
            sm = cells(R["y"] if mask is None else rsum(y, m0), rsum(a[1], m0), rsum(b[1], m0), R["cl"], R, rmask, horizon=False)
            v = P.verdict(wk["seasons"], wk["starters"], SOUND)        # the rule on the numbers
            v["registry"] = P.verdict(wk["seasons"], wk["starters"], SOUND, registry_entry=entry)["registry"] if entry is not None else None
            sc = P.season_check(wk["seasons"])
            pk = pick(Pr, b[0], a[0], pm)
            return wk, sm, v, sc, pk
        pm0 = m0[Pr["a"]]
        wk, sm, v, sc, pk = three(m0, rm, pm0)
        res = {"weekly": tidy(wk), "five_week_sum": tidy(sm), "pick_right": pk,
               "verdict": {"adopt": v["adopt"], "path": v["path"], "pooled_pct": None if v["pooled"].get("pct") is None else round(100 * v["pooled"]["pct"], 3),
                           "pooled_z": v["pooled"].get("z"), "wins_or_ties": v["wins_or_ties"], "two_se": v["two_se"], "small_win": v["small_win"],
                           "reasons": v["reasons"], "registry": v["registry"], "watch": v["watch"],
                           "expected_realised_pct": None if v["expected_realised"] is None else round(100 * v["expected_realised"], 4)},
               "season_check": sc}

        def decision(wk_, sm_, v_, sc_, pk_):
            checks = {"a_verdict_adopts": bool(v_["adopt"]), "a_path": v_["path"],
                      "b_seasons_clearly_worse": [b_["season"] for b_ in sc_],
                      "c_pick_right_z": (pk_["pooled"] or {}).get("z"),
                      "d_sum_pooled_z": (sm_["pooled"] or {}).get("z"), "d_sum_starters_z": (sm_["starters"] or {}).get("z")}
            # (a) with the season check set aside (it is (b)): does a path pass but for a single bad season?
            base_ok = zf(checks["c_pick_right_z"]) >= -1 and zf(checks["d_sum_pooled_z"]) >= -1 and zf(checks["d_sum_starters_z"]) >= -1
            if len(sc_) == 0:
                checks["result"] = "PASS" if (v_["adopt"] and base_ok) else "FAIL"
            elif len(sc_) == 1:
                rest_ok = [r for r in (v_["reasons"] or []) if "clearly worse" not in r] == [] and v_["path"] is None
                checks["result"] = ("PASS only under adopt-and-guard (a season guard on %s)" % sc_[0]["season"]) if (rest_ok and base_ok) else "FAIL"
            else:
                checks["result"] = "FAIL"
            checks["horizon_flags"] = [h for h, c in (wk_.get("horizon") or {}).items() if c and c["z"] is not None and c["z"] < -2]
            return checks
        res["decision"] = decision(wk, sm, v, sc, pk)
        paired = ctrl != "control"            # a paired comparison of two variants: numbers only, no rule
        if by_pos:
            res["by_position"] = {}
            for p in POS:
                mp = m0 & (F["pos"] == p)
                wk_, sm_, v_, sc_, pk_ = three(mp, rm & (R["pos"] == p), pm0 & (Pr["pos"] == p))
                res["by_position"][p] = {"weekly": tidy({k: wk_[k] for k in ("pooled", "seasons", "starters", "horizon", "band")}),
                                         "five_week_sum": tidy({k: sm_[k] for k in ("pooled", "seasons", "starters", "band")}),
                                         "pick_right": {k: pk_[k] for k in ("pooled", "seasons", "starters", "horizon")},
                                         "verdict": {"adopt": v_["adopt"], "path": v_["path"], "wins_or_ties": v_["wins_or_ties"], "reasons": v_["reasons"],
                                                     "pooled_z": v_["pooled"].get("z"),
                                                     "pooled_pct": None if v_["pooled"].get("pct") is None else round(100 * v_["pooled"]["pct"], 3)},
                                         "season_check": sc_, "decision": decision(wk_, sm_, v_, sc_, pk_)}
                if paired:
                    res["by_position"][p]["decision"] = {"result": "paired comparison, no rule"}
        if paired:
            res["decision"] = {"result": "paired comparison, no rule"}
        return res

    reg = P.Registry(REG)
    res = {}
    # the control against itself and the no-change control
    c0 = cmp(y, V["control"][0], V["control"][0], cl)
    c1 = cmp(R["y"], rsum(V["control"][1]), rsum(V["control"][1]), R["cl"])
    out["control_check"] = {"weekly": [c0["gain"], c0["z"]], "sum": [c1["gain"], c1["z"]],
                            "pick_right": pick(Pr, V["control"][0], V["control"][0])["pooled"]["gain_pts"]}
    assert c0["gain"] == 0 and c1["gain"] == 0 and out["control_check"]["pick_right"] == 0

    res["same_model_own_game"] = evaluate("primary", entry=reg.entry(IDEA, PRIMARY))
    res["same_model_flat"] = evaluate("flat", entry=reg.entry(IDEA, "same_model_flat"))
    res["recipe_only"] = evaluate("recipe_only", entry=reg.entry(IDEA, "recipe_only"))
    res["lean_only_held"] = evaluate("lean_held", entry=reg.entry(IDEA, "lean_only_held"))
    res["hold_this_week"] = evaluate("hold", entry=reg.entry(IDEA, "hold_this_week"))
    res["own_game_closing_lines"] = evaluate("closing", entry=reg.entry(IDEA, "own_game_closing_lines"))
    nm_ = F["nested"]
    res["rb_nested_family"] = evaluate("nested", mask=nm_, entry=reg.entry(IDEA, "rb_nested_family"), by_pos=False) if nm_.any() else None
    out["nested_rows"] = {"n": int(nm_.sum()), "seasons": sorted(set(F["s"][nm_].tolist())), "pos": sorted(set(F["pos"][nm_].tolist()))}
    # the paired comparisons the registration names (+ = the first is better)
    res["primary_vs_flat"] = evaluate("primary", ctrl="flat")
    res["primary_vs_lean_only_held"] = evaluate("primary", ctrl="lean_held")
    res["closing_vs_primary"] = evaluate("closing", ctrl="primary")
    res["flat_vs_lean_only_held"] = evaluate("flat", ctrl="lean_held")
    if nm_.any():
        res["nested_vs_primary"] = evaluate("nested", ctrl="primary", mask=nm_, by_pos=False)
        res["primary_on_nested_rows"] = evaluate("primary", mask=nm_, by_pos=False)
    wre = [float(np.abs(V["recipe_only"][i] - V["control"][i])[F["pos"] != "RB"].max()) for i in (0, 1)]
    out["recipe_only_wr_te_max_abs_diff"] = wre
    out["variants"] = res

    # ---- what would move (the board-change stand-in): the primary against today's number -----------------------------
    mv = {}
    for p in POS:
        mv[p] = {}
        for hb in ("h1", "h2-3", "h4-5"):
            for lab, m in (("all", (F["pos"] == p) & (F["hb"] == hb)), ("starters", (F["pos"] == p) & (F["hb"] == hb) & F["start"])):
                d = (V["primary"][0] - V["control"][0])[m]
                mv[p][f"{hb} {lab}"] = {"n": int(m.sum()), "median_abs": round(float(np.median(np.abs(d))), 2),
                                        "p90_abs": round(float(np.quantile(np.abs(d), .9)), 2), "mean": round(float(d.mean()), 2),
                                        "share_0.5+": round(100 * float((np.abs(d) >= 0.5).mean()), 1),
                                        "share_2+": round(100 * float((np.abs(d) >= 2).mean()), 1)}
        rs_ = (R["pos"] == p) & R["start"]
        ds = (rsum(V["primary"][1]) - rsum(V["control"][1]))[rs_]
        mv[p]["five_week_sum starters (mean basis)"] = {"n": int(rs_.sum()), "median_abs": round(float(np.median(np.abs(ds))), 2),
                                                        "p90_abs": round(float(np.quantile(np.abs(ds), .9)), 2), "mean": round(float(ds.mean()), 2)}
        # the same for the flat build
        d = (V["flat"][0] - V["control"][0])[(F["pos"] == p) & F["start"] & (F["h"] >= 2)]
        mv[p]["flat h2-5 starters"] = {"median_abs": round(float(np.median(np.abs(d))), 2), "p90_abs": round(float(np.quantile(np.abs(d), .9)), 2),
                                       "mean": round(float(d.mean()), 2)}
    out["moves"] = mv

    # ---- post hoc, descriptive only (NOT registered, decides nothing): where the five-week sum is lost ---------------
    ph = {"note": "post hoc, not registered, decides nothing"}
    for nm in ("primary", "flat", "closing"):
        ph[nm] = {"sum_by_horizon": {}, "bias_mean_basis": {}, "weekly_mean_basis": {}}
        for lab, m in (("h1", F["h"] == 1), ("h2-5", F["h"] >= 2)):
            rm = np.bincount(R["g"], weights=m.astype(float), minlength=R["k"]) > 0
            ph[nm]["sum_by_horizon"][lab] = {"all": short(cmp(rsum(y, m), rsum(V["control"][1], m), rsum(V[nm][1], m), R["cl"], rm))}
            for p in POS:
                ph[nm]["sum_by_horizon"][lab][p] = short(cmp(rsum(y, m), rsum(V["control"][1], m), rsum(V[nm][1], m), R["cl"], rm & (R["pos"] == p)))
        for p in POS:
            for lab, m in (("all", F["pos"] == p), ("starters", (F["pos"] == p) & F["start"]), ("h2-5", (F["pos"] == p) & (F["h"] >= 2))):
                ph[nm]["bias_mean_basis"][f"{p} {lab}"] = [round(float((V["control"][1] - y)[m].mean()), 3), round(float((V[nm][1] - y)[m].mean()), 3)]
            ph[nm]["weekly_mean_basis"][p] = short(cmp(y, V["control"][1], V[nm][1], cl, F["pos"] == p))
        # the same sum with each side's level error taken out per position and season (is it level, or week-to-week error?)
        adj_c, adj_v = V["control"][1].copy(), V[nm][1].copy()
        for p in POS:
            for s_ in SEASONS:
                m = (F["pos"] == p) & (F["s"] == s_)
                if m.any():
                    adj_c[m] -= (V["control"][1] - y)[m].mean()
                    adj_v[m] -= (V[nm][1] - y)[m].mean()
        ph[nm]["sum_level_removed_in_sample"] = {"all": short(cmp(R["y"], rsum(adj_c), rsum(adj_v), R["cl"])),
                                                 **{p: short(cmp(R["y"], rsum(adj_c), rsum(adj_v), R["cl"], R["pos"] == p)) for p in POS}}
    out["post_hoc"] = ph

    def line(e):
        w, pk, sm, d = e["weekly"], e["pick_right"]["pooled"], e["five_week_sum"], e["decision"]
        sea = ", ".join(f"{s} {c['pct']:+.2f}% z {c['z']}" for s, c in w["seasons"].items())
        return (f"weekly MAE {w['pooled']['pct']:+.3f}% z {w['pooled']['z']} (n {w['pooled']['n']}); seasons: {sea}; starters "
                f"{w['starters']['pct']:+.3f}% z {w['starters']['z']}; pick-right {pk['gain_pts']:+.2f} pts z {pk['z']} ({pk['pairs']} pairs); "
                f"five-week sum {sm['pooled']['pct']:+.3f}% z {sm['pooled']['z']}, starters {sm['starters']['pct']:+.3f}% z {sm['starters']['z']}; "
                f"loss-1 path {e['verdict']['path'] or 'none'}; the four checks: {d['result']}"
                + ("" if not e["verdict"]["registry"] else " (diagnostic, never adoptable)"))
    summ = {}
    pr = res["same_model_own_game"]
    summ[PRIMARY] = line(pr) + " || per position: " + "; ".join(
        f"{p} weekly {b['weekly']['pooled']['pct']:+.3f}% z {b['weekly']['pooled']['z']}, pick-right {b['pick_right']['pooled']['gain_pts']:+.2f} z "
        f"{b['pick_right']['pooled']['z']}, sum {b['five_week_sum']['pooled']['pct']:+.3f}% z {b['five_week_sum']['pooled']['z']} -> {b['decision']['result']}"
        for p, b in pr["by_position"].items())
    pf = res["primary_vs_flat"]
    summ["same_model_flat"] = (line(res["same_model_flat"]) + f" || primary against it: weekly {pf['weekly']['pooled']['pct']:+.3f}% z {pf['weekly']['pooled']['z']}, "
                               f"pick-right {pf['pick_right']['pooled']['gain_pts']:+.2f} z {pf['pick_right']['pooled']['z']}, sum "
                               f"{pf['five_week_sum']['pooled']['pct']:+.3f}% z {pf['five_week_sum']['pooled']['z']}")
    summ["recipe_only"] = line(res["recipe_only"]) + f" || WR/TE max abs difference from the control {max(wre):.2g} (scores 0 there)"
    pl = res["primary_vs_lean_only_held"]
    summ["lean_only_held"] = (line(res["lean_only_held"]) + f" || primary against it: weekly {pl['weekly']['pooled']['pct']:+.3f}% z {pl['weekly']['pooled']['z']}, "
                              f"pick-right {pl['pick_right']['pooled']['gain_pts']:+.2f} z {pl['pick_right']['pooled']['z']}, sum "
                              f"{pl['five_week_sum']['pooled']['pct']:+.3f}% z {pl['five_week_sum']['pooled']['z']}")
    summ["hold_this_week"] = line(res["hold_this_week"])
    cp = res["closing_vs_primary"]
    summ["own_game_closing_lines"] = (line(res["own_game_closing_lines"]) + f" || against the primary (the most a perfect line could add): weekly "
                                      f"{cp['weekly']['pooled']['pct']:+.3f}% z {cp['weekly']['pooled']['z']}; NOT point-in-time")
    if res["rb_nested_family"]:
        e, ep, en = res["rb_nested_family"], res["primary_on_nested_rows"], res["nested_vs_primary"]
        summ["rb_nested_family"] = (f"RB {out['nested_rows']['seasons']} only ({out['nested_rows']['n']} rows; 2026's stored family is today's, 2021-24 cannot be "
                                    f"fitted): weekly {e['weekly']['pooled']['pct']:+.3f}% z {e['weekly']['pooled']['z']} against the control; the primary on "
                                    f"the same rows {ep['weekly']['pooled']['pct']:+.3f}% z {ep['weekly']['pooled']['z']}; nested against the primary "
                                    f"{en['weekly']['pooled']['pct']:+.3f}% z {en['weekly']['pooled']['z']}")
    else:
        summ["rb_nested_family"] = {"not_run": "no nested-family values in the frame"}
    summ["qb_k_def_same"] = {"not_run": "not built inside the budget (Task 1, departure 7): QB/K/DEF are covered by the inventory only; "
                                         "its own idea if wanted"}
    out["summaries"] = summ
    if record:
        for nm, s in summ.items():
            if reg.entry(IDEA, nm)["result"] is None:
                reg.record(IDEA, nm, s if isinstance(s, dict) else {"summary": s})
    OUT.write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out["frame"], indent=1, default=str))
    print("control", out["control_check"], "recipe_only WR/TE", wre)
    for nm, s in summ.items():
        print("\n" + nm, "::", s)
    print("\npost hoc", json.dumps(ph))
    print("\nmoves", json.dumps(mv))
    for nm in ("lean_only_held", "primary_vs_lean_only_held", "flat_vs_lean_only_held", "closing_vs_primary", "primary_vs_flat", "own_game_closing_lines", "hold_this_week", "recipe_only"):
        e = res[nm]
        print("\n" + nm, {p: [b["weekly"]["pooled"]["pct"], b["weekly"]["pooled"]["z"], b["pick_right"]["pooled"]["gain_pts"], b["pick_right"]["pooled"]["z"],
                              b["five_week_sum"]["pooled"]["pct"], b["five_week_sum"]["pooled"]["z"], b["decision"]["result"]] for p, b in e["by_position"].items()},
              "horizon", {h: [c["pct"], c["z"]] for h, c in e["weekly"]["horizon"].items()}, "starters", e["weekly"]["starters"])
    for nm in ("same_model_own_game", "same_model_flat"):
        e = res[nm]
        print("\n" + nm, "horizon", e["weekly"]["horizon"], "\n band", e["weekly"]["band"], "\n pos", e["weekly"]["pos"],
              "\n starters_pos", e["weekly"]["starters_pos"], "\n pick", {k: e["pick_right"][k] for k in ("pos", "horizon", "starters")},
              "\n sum pos", e["five_week_sum"]["pos"], "\n sum seasons", e["five_week_sum"]["seasons"], "\n decision", e["decision"])
        for p in POS:
            print("  ", p, e["by_position"][p]["decision"], e["by_position"][p]["verdict"], "\n     seasons", e["by_position"][p]["weekly"]["seasons"])


if __name__ == "__main__":
    {"run": lambda: run("--no-record" not in sys.argv)}[sys.argv[1]]()
