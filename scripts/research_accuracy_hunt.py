"""Accuracy hunt: where the error lives, and how often we pick the right player (offline; numpy).
reports/research_accuracy_hunt.md. Owner, 19 Dec 2026: "We want to be correct as frequently as possible."

    PY scripts/research_accuracy_hunt.py frame      # RB's served number of today laid over the frame -> AH_OUT
    PY scripts/research_accuracy_hunt.py where      # MAE per position, ours v Sleeper's line, and the blend ceiling
    PY scripts/research_accuracy_hunt.py usage      # the error split: volume, touchdowns, the rest
    PY scripts/research_accuracy_hunt.py pairs      # pairwise hit rate, ours v Sleeper's line, by segment
    PY scripts/research_accuracy_hunt.py ceiling    # what a forecast could reach; the worth of knowing volume
    PY scripts/research_accuracy_hunt.py bands      # hit rate by the gap between our two numbers
    PY scripts/research_accuracy_hunt.py register   # the primaries, before scoring
    PY scripts/research_accuracy_hunt.py score      # protocol.verdict + pairwise hit rate before -> after

Rows: the gap hunt's harness (research_gap_hunt.load: rolling origin 2021-26; QB, K, DEF the Base model's
walk-forward number; RB, WR, TE the Blend's walk-forward series as served, research_starters_over.py frame on
origin/blend-train's FIELDS_VERSION 17 stores). `frame` lays RB's number of today (research_rb_mate_out.py frame:
high-line lift, triggered recency) over it. Sleeper's line is a benchmark only. Nothing here is read by a build.

The two headline measures:
  MAE              mean |scored - served| in league points.
  pairwise hit     for two players in the same week, the share of pairs in which the one we number higher scores
                   more (a scored tie counts half; a pair we number equal is left out). 50% is a coin.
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

OUT = Path(os.environ.get("AH_OUT") or ROOT / ".cache" / "acchunt")
os.environ.setdefault("GH_FRAME", str(OUT / "frame_today.pkl"))
import research_gap_hunt as GH  # noqa: E402

RB_TODAY = Path(os.environ.get("AH_RB") or ROOT / ".cache" / "rbmate" / "frame.pkl")
REG = ROOT / "reports" / "registry" / "research_accuracy_hunt.jsonl"
T = GH.T
POS = GH.POS
SKILL = ("RB", "WR", "TE")
TOP = GH.TOP
CLOSE = 3.0
cse = GH.cse


def frame(log=print):
    F = pickle.loads((OUT / "frame.pkl").read_bytes())
    R = pickle.loads(RB_TODAY.read_bytes())
    new = {(int(s), int(w), str(p)): float(v) for s, w, p, v, k in
           zip(R["season"], R["week"], R["pid"], R["served"], R["k"]) if k and not math.isnan(v)}
    hit, served = 0, F["served"].copy()
    for i in np.where(F["pos"] == "RB")[0]:
        v = new.get((int(F["season"][i]), int(F["week"][i]), F["key"][i].split("|")[2]))
        if v is not None and not np.isnan(served[i]):
            served[i] = v
            hit += 1
    k = F["k"] & (F["pos"] == "RB")
    log(f"RB rows {int(k.sum())}, today's number laid over {hit}; MAE {np.abs(F['actual'] - F['served'])[k].mean():.4f}"
        f" -> {np.abs(F['actual'] - served)[k].mean():.4f}")
    F["served"] = served
    (OUT / "frame_today.pkl").write_bytes(pickle.dumps(F))


def load():
    A = GH.load()
    F = pickle.loads(GH.FRAME.read_bytes())
    for c in ("a_tgt", "a_car", "a_rec", "a_rectd", "a_rushtd", "om_xtgt_cq", "om_xcar_cq", "mean_c", "champ"):
        A[c] = F[c]
    A["order"] = A["season"] * 100 + A["week"]
    A["ros"] = np.array([r <= 2 * TOP[p] for r, p in zip(A["rank"], A["pos"])]) & A["k"]
    A["start"] = np.array([r <= TOP[p] for r, p in zip(A["rank"], A["pos"])]) & A["k"]
    A["has_sl"] = ~np.isnan(A["sleeper"]) & (A["sleeper"] > 0)
    return A


def pct(x):
    return f"{100 * x:+.2f}%"


# ------------------------------------------------------------------------------------------------------ where
def blend_ceiling(A, m):
    """Walk-forward by season: the weight on Sleeper's line that minimised earlier seasons' MAE. A benchmark for
    information we lack; never served (the standing rule: no Sleeper input)."""
    y, a, b = A["actual"], A["served"], A["sleeper"]
    out = a.copy()
    ws = {}
    grid = np.linspace(0, 1, 21)
    for s in T:
        past = m & (A["season"] < s)
        if past.sum() < 300:
            past = m & (A["season"] != s) & (A["season"] <= 2021)
        if past.sum() < 300:
            continue
        w = grid[int(np.argmin([np.abs(y - ((1 - g) * a + g * b))[past].mean() for g in grid]))]
        rows = m & (A["season"] == s)
        out[rows] = (1 - w) * a[rows] + w * b[rows]
        ws[s] = float(w)
    return out, ws


def where(log=print):
    A = load()
    y, a, sl = A["actual"], A["served"], A["sleeper"]
    res = {}
    log("| Position | Rows | MAE ours | MAE Sleeper | Our edge | z | 2026 edge (z) | Starters: ours / Sleeper | Edge (z) | "
        "Best mix with Sleeper's line | Weight on Sleeper |")
    log("|---|---|---|---|---|---|---|---|---|---|---|")
    for pos in POS:
        m = A["k"] & (A["pos"] == pos) & A["has_sl"]
        g = np.abs(y - sl) - np.abs(y - a)
        e = lambda mm: (float(g[mm].mean() / np.abs(y - a)[mm].mean()), float(g[mm].mean() / max(cse(g[mm], A["cluster"][mm]), 1e-12)))  # noqa: E731
        st = m & A["start"]
        mix, ws = blend_ceiling(A, m)
        gm = np.abs(y - a) - np.abs(y - mix)
        t = m & (A["season"] >= 2022)
        mz = float(gm[t].mean() / max(cse(gm[t], A["cluster"][t]), 1e-12))
        res[pos] = dict(n=int(m.sum()), mae=float(np.abs(y - a)[m].mean()), mae_sl=float(np.abs(y - sl)[m].mean()),
                        edge=e(m), edge26=e(m & (A["season"] == 2026)), mae_st=float(np.abs(y - a)[st].mean()),
                        mae_sl_st=float(np.abs(y - sl)[st].mean()), edge_st=e(st),
                        mix=float(gm[t].mean() / np.abs(y - a)[t].mean()), mix_z=mz, w=ws,
                        mix_st=float(gm[t & A["start"]].mean() / np.abs(y - a)[t & A["start"]].mean()),
                        all_n=int((A["k"] & (A["pos"] == pos)).sum()),
                        all_mae=float(np.abs(y - a)[A["k"] & (A["pos"] == pos)].mean()))
        r = res[pos]
        log(f"| {pos} | {r['n']} | {r['mae']:.3f} | {r['mae_sl']:.3f} | {pct(r['edge'][0])} | {r['edge'][1]:.1f} | "
            f"{pct(r['edge26'][0])} ({r['edge26'][1]:.1f}) | {r['mae_st']:.3f} / {r['mae_sl_st']:.3f} | "
            f"{pct(r['edge_st'][0])} ({r['edge_st'][1]:.1f}) | {pct(r['mix'])} (z {mz:.1f}); starters {pct(r['mix_st'])} | "
            + " ".join(f"{w:.2f}" for w in ws.values()) + " |")
    (OUT / "where.json").write_text(json.dumps(res, indent=1, default=float))
    return res


# ------------------------------------------------------------------------------------------------------ usage
def lad(X, y, iters=40):
    """Least absolute deviations by reweighted least squares."""
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    for _ in range(iters):
        w = 1.0 / np.maximum(np.abs(y - X @ b), 0.05)
        b = np.linalg.lstsq(X * w[:, None] ** 0.5, y * w ** 0.5, rcond=None)[0]
    return b


def oracle(A, m, cols):
    """The served number corrected with facts of the game itself (never servable): a ceiling. Fitted on the other
    seasons, least absolute deviations of the miss on the columns."""
    y, a = A["actual"], A["served"]
    X = np.column_stack([np.ones(len(y))] + cols)
    out = a.copy()
    coef = []
    for s in T:
        tr, te = m & (A["season"] != s), m & (A["season"] == s)
        b = lad(X[tr], (y - a)[tr])
        out[te] = a[te] + X[te] @ b
        coef.append(b)
    return out, np.mean(coef, axis=0)


def usage(log=print):
    A = load()
    y, a = A["actual"], A["served"]
    res = {}
    seg = GH.segments(A)
    log("| Position | Rows (rosterable, played) | MAE | With the game's real targets and carries | + its real touchdowns | "
        "Volume share | Touchdown share | Left (yards a touch, catch rate, bonuses) | A target / a carry miss is worth |")
    log("|---|---|---|---|---|---|---|---|---|")
    um = np.full(len(y), np.nan)
    for pos in SKILL:
        m = A["ros"] & (A["pos"] == pos) & ~np.isnan(A["a_tgt"])
        dt = np.nan_to_num(A["a_tgt"] - A["om_xtgt_cq"])
        dc = np.nan_to_num(A["a_car"] - A["om_xcar_cq"])
        td = np.nan_to_num(A["a_rectd"] + A["a_rushtd"])
        o1, b1 = oracle(A, m, [dt, dc])
        o2, _ = oracle(A, m, [dt, dc, td, a])
        e0, e1, e2 = (float(np.abs(y - x)[m].mean()) for x in (a, o1, o2))
        um[m] = (b1[1] * dt + b1[2] * dc)[m]
        st = m & A["start"]
        s0, s1, s2 = (float(np.abs(y - x)[st].mean()) for x in (a, o1, o2))
        res[pos] = dict(n=int(m.sum()), mae=e0, usage=e1, usage_td=e2, b_tgt=float(b1[1]), b_car=float(b1[2]),
                        starters=dict(n=int(st.sum()), mae=s0, usage=s1, usage_td=s2),
                        sd_tgt=float(np.std(dt[m])), sd_car=float(np.std(dc[m])),
                        mean_dt=float(dt[m].mean()), mean_dc=float(dc[m].mean()),
                        corr_sl=float(np.corrcoef((A["sleeper"] - a)[m & A["has_sl"]], um[m & A["has_sl"]])[0, 1]))
        log(f"| {pos} | {int(m.sum())} | {e0:.3f} | {e1:.3f} | {e2:.3f} | {100 * (e0 - e1) / e0:.0f}% | "
            f"{100 * (e1 - e2) / e0:.0f}% | {100 * e2 / e0:.0f}% | {b1[1]:.2f} / {b1[2]:.2f} |")
    log("")
    log("Starters only (same split): " + "; ".join(
        f"{p} {r['starters']['mae']:.2f} -> {r['starters']['usage']:.2f} -> {r['starters']['usage_td']:.2f}"
        for p, r in res.items()))
    log("Spread of the volume miss (targets / carries a game): " + "; ".join(
        f"{p} {r['sd_tgt']:.2f} / {r['sd_car']:.2f} (mean {r['mean_dt']:+.2f} / {r['mean_dc']:+.2f}); Sleeper-minus-ours "
        f"v the volume miss r {r['corr_sl']:+.2f}" for p, r in res.items()))
    # where the volume forecast itself leans: the mean volume miss in points, by segment known before kickoff
    log("")
    log("| Position | Segment | Rows | Volume miss, points (z) | Share of the position's volume error | Points miss |")
    log("|---|---|---|---|---|---|")
    tab = []
    for pos in SKILL:
        base = A["ros"] & (A["pos"] == pos) & ~np.isnan(um)
        tot = np.abs(um[base]).sum()
        for name, mm in seg:
            k = base & mm
            if k.sum() < GH.MIN_N or name == "all":
                continue
            v = um[k] - um[base].mean()
            z = float(v.mean() / max(cse(v, A["cluster"][k]), 1e-12))
            tab.append((pos, name, int(k.sum()), float(v.mean()), z, float(np.abs(um[k]).sum() / tot),
                        float((y - a)[k].mean() - (y - a)[base].mean())))
    tab.sort(key=lambda r: -abs(r[4]))
    for r in tab[:30]:
        log(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]:+.2f} ({r[4]:+.1f}) | {100 * r[5]:.0f}% | {r[6]:+.2f} |")
    res["segments"] = tab
    (OUT / "usage.json").write_text(json.dumps(res, indent=1, default=float))
    pickle.dump(um, open(OUT / "um.pkl", "wb"))
    return res


# ------------------------------------------------------------------------------------------------------ pairs
def pair_index(A, base, pools):
    """Every same-week pair (i < j) inside a pool. pools: {name: mask}."""
    out = {}
    for name, pm in pools.items():
        I, J = [], []
        m = base & pm
        for o in np.unique(A["order"][m]):
            idx = np.where(m & (A["order"] == o))[0]
            if len(idx) < 2:
                continue
            i, j = np.triu_indices(len(idx), 1)
            I.append(idx[i])
            J.append(idx[j])
        out[name] = (np.concatenate(I), np.concatenate(J)) if I else (np.array([], int), np.array([], int))
    return out


def hits(A, col, i, j):
    """1 the higher-numbered one scored more, 0.5 a scored tie, nan where the two numbers are equal."""
    d = col[i] - col[j]
    r = A["actual"][i] - A["actual"][j]
    h = np.where(d * r > 0, 1.0, np.where(r == 0, 0.5, 0.0))
    return np.where(d == 0, np.nan, h)


def rate(h, cl, other=None):
    ok = ~np.isnan(h) if other is None else ~np.isnan(h) & ~np.isnan(other)
    if ok.sum() < 30:
        return None
    v = h[ok]
    out = dict(n=int(ok.sum()), hit=float(v.mean()))
    if other is not None:
        d = v - other[ok]
        out.update(other=float(other[ok].mean()), diff=float(d.mean()), z=float(d.mean() / max(cse(d, cl[ok]), 1e-12)))
    else:
        out["z50"] = float((v.mean() - 0.5) / max(cse(v, cl[ok]), 1e-12))
    return out


def pools(A):
    P = {p: A["pos"] == p for p in POS}
    P["FLEX"] = np.isin(A["pos"], SKILL)
    return P


def flex_ok(A):
    """FLEX pairs: rosterable by position, both worth 6+ (a row a manager would weigh for a FLEX spot)."""
    return A["ros"] & (A["served"] >= 6)


def pairs(log=print, col="served", quiet=False):
    A = load()
    base = A["ros"] & A["has_sl"]
    PI = pair_index(A, base, pools(A))
    ours, sl = A[col], A["sleeper"]
    res = {}
    kinds = ("close", "all", "starters", "disagree", "close_sl")
    if not quiet:
        log(f"Pairs: same week, same pool, both rosterable (top {', '.join(f'{2 * v} {k}' for k, v in TOP.items())} by "
            f"our number) with a Sleeper line. close = our two numbers within {CLOSE:.0f} points; disagree = Sleeper "
            "orders the pair the other way; close_sl = Sleeper's two numbers within 3.")
        log("")
        log("| Pool | Pairs | Seasons | Ours | Sleeper | Ours - Sleeper (z) |")
        log("|---|---|---|---|---|---|")
    for name, (i, j) in PI.items():
        if name == "FLEX":
            ok = flex_ok(A)[i] & flex_ok(A)[j]
            i, j = i[ok], j[ok]
        ho, hs = hits(A, ours, i, j), hits(A, sl, i, j)
        cl = A["order"][i]
        K = dict(close=np.abs(ours[i] - ours[j]) <= CLOSE, all=np.ones(len(i), bool),
                 starters=A["start"][i] & A["start"][j],
                 disagree=(ours[i] - ours[j]) * (sl[i] - sl[j]) < 0,
                 close_sl=np.abs(sl[i] - sl[j]) <= CLOSE)
        res[name] = {}
        for kd in kinds:
            for lab, sm in (("2021-26", np.ones(len(i), bool)), ("2026", A["season"][i] == 2026)):
                k = K[kd] & sm
                r = rate(ho[k], cl[k], hs[k])
                res[name][f"{kd}|{lab}"] = r
                if r and not quiet:
                    log(f"| {name} {kd} | {r['n']} | {lab} | {100 * r['hit']:.1f}% | {100 * r['other']:.1f}% | "
                        f"{100 * r['diff']:+.1f} ({r['z']:+.1f}) |")
    if quiet:
        return res
    # the median we serve against a mean of the same series, as the number a pair is called on
    log("")
    log("| Pool | Close pairs: median (served) | Mean of the same series | Difference (z) |")
    log("|---|---|---|---|")
    for name in SKILL + ("FLEX",):
        i, j = PI[name]
        if name == "FLEX":
            ok = flex_ok(A)[i] & flex_ok(A)[j]
            i, j = i[ok], j[ok]
        k = np.abs(ours[i] - ours[j]) <= CLOSE
        r = rate(hits(A, ours, i, j)[k], A["order"][i][k], hits(A, A["mean_c"], i, j)[k])
        if r:
            res[name]["median_v_mean"] = r
            log(f"| {name} | {100 * r['hit']:.1f}% | {100 * r['other']:.1f}% | {100 * r['diff']:+.1f} ({r['z']:+.1f}) |")
    # segments: pairs in which either player carries the tag
    log("")
    log("| Pool | Segment (either player) | Pairs | Ours | Sleeper | Ours - Sleeper (z) | Close pairs: ours / Sleeper (z) |")
    log("|---|---|---|---|---|---|---|")
    seg = [(n, m) for n, m in GH.segments(A) if n not in ("all", "starters", "top half of starters", "the rest",
                                                          "next group (bench/streamers)")]
    tab = []
    for name, (i, j) in PI.items():
        if name == "FLEX":
            ok = flex_ok(A)[i] & flex_ok(A)[j]
            i, j = i[ok], j[ok]
        ho, hs = hits(A, ours, i, j), hits(A, sl, i, j)
        cl = A["order"][i]
        close = np.abs(ours[i] - ours[j]) <= CLOSE
        for sn, sm in seg:
            k = sm[i] | sm[j]
            if k.sum() < 400 or k.mean() > 0.97:
                continue
            r, rc = rate(ho[k], cl[k], hs[k]), rate(ho[k & close], cl[k & close], hs[k & close])
            if r:
                tab.append((name, sn, r, rc))
    tab.sort(key=lambda t: t[2]["z"])
    for name, sn, r, rc in tab[:28] + tab[-8:]:
        c = f"{100 * rc['hit']:.1f}% / {100 * rc['other']:.1f}% ({rc['z']:+.1f})" if rc else "n/a"
        log(f"| {name} | {sn} | {r['n']} | {100 * r['hit']:.1f}% | {100 * r['other']:.1f}% | "
            f"{100 * r['diff']:+.1f} ({r['z']:+.1f}) | {c} |")
    res["segments"] = [(n, s, r, rc) for n, s, r, rc in tab]
    (OUT / "pairs.json").write_text(json.dumps(res, indent=1, default=float))
    return res


# ------------------------------------------------------------------------------------------------- registered tests
VOL_FEATS = ("implied", "spread", "om_g", "om_back", "om_miss", "om_mate_out", "snap_slope", "tgt_slope", "snap4",
             "om_tsh", "om_csh", "vacated", "committee", "depth_rank", "p_play", "om_rookie", "om_yrs", "om_newteam",
             "om_newqb", "recent", "om_ppg", "om_xtgt_cq", "om_xcar_cq", "served", "week", "om_hot", "om_lead", "rz",
             "om_ret", "prev_dt", "prev_dc")
VOL_SPEC = ("{pos}: served + bt x T + bc x C. T and C are forecasts of the game's target miss and carry miss (real "
            "targets - om_xtgt_cq, real carries - om_xcar_cq), each a ridge regression (penalty 10, standardised "
            "columns, nulls at the mean) fitted every week on the position's earlier played rows (1,500+), on: "
            + ", ".join(VOL_FEATS) + " (prev_dt, prev_dc = his last played game's target and carry miss this season, "
            "0 if none). bt, bc = least absolute deviations of the points miss on the earlier rows' own forecasts "
            "(800+, no intercept), each clipped to [0, 2]. Targeted rows: rosterable rows moved 0.5+ points.")
SPREAD_SPEC = ("{pos}: c + b x served; (c, b) = least absolute deviations of the scored points on the served number, "
               "earlier graded rows of the position only (300+), b clipped to [0.7, 1.1]. Targeted rows: each week's "
               "starters by our number.")
MIX_SPEC = ("{pos}: (1 - w) x served + w x the Base model's number; w = the value in 0, 0.05 .. 0.5 with the lowest "
            "mean absolute error on earlier graded rows (500+). Targeted rows: each week's starters by our number.")
RES_SPEC = ("{pos}: served + b x R. R is a forecast of the points miss (scored - served): the volume forecast's ridge "
            "regression (penalty 10, standardised columns, nulls at the mean, the same columns) fitted every week on "
            "the position's earlier graded rows (1,500+). b = least absolute deviations of the miss on the earlier "
            "rows' own forecasts (800+, no intercept), clipped to [0, 2]. Targeted rows: rosterable rows moved 0.5+.")
RES_WHY = ("The row facts are read together, not one segment at a time: what the served number still leaves in the "
           "data we hold shows up here as a gain, and its absence says the rest is information we lack.")
VOL_WHY = ("A fifth of the error is volume (the game's real targets and carries against the ones expected), and "
           "volume is the part of a score that repeats; the correction is learned on volume, a far less noisy label "
           "than points.")
SPREAD_WHY = ("Among rosterable rows the scored points rise {b} for each served point: the numbers are spread wider "
              "than the scores they forecast.")
MIX_WHY = ("The Base model is an explainable fit on different inputs; at {pos} the Blend reads it only through the "
           "line and QB-change leans.")
IDEAS = {
    "RB volume forecast": ("rb_volume", VOL_SPEC.format(pos="RB"), VOL_WHY),
    "WR volume forecast": ("wr_volume", VOL_SPEC.format(pos="WR"), VOL_WHY),
    "TE volume forecast": ("te_volume", VOL_SPEC.format(pos="TE"), VOL_WHY),
    "RB second-stage model": ("rb_second_resid", RES_SPEC.format(pos="RB"), RES_WHY),
    "WR second-stage model": ("wr_second_resid", RES_SPEC.format(pos="WR"), RES_WHY),
    "TE second-stage model": ("te_second_resid", RES_SPEC.format(pos="TE"), RES_WHY),
    "QB spread": ("qb_spread", SPREAD_SPEC.format(pos="QB"), SPREAD_WHY.format(b="0.85")),
    "DEF spread": ("def_spread", SPREAD_SPEC.format(pos="DEF"), SPREAD_WHY.format(b="0.88")),
    "TE spread": ("te_spread", SPREAD_SPEC.format(pos="TE"), SPREAD_WHY.format(b="0.92")),
    "WR Base weight": ("wr_base_mix", MIX_SPEC.format(pos="WR"), MIX_WHY.format(pos="WR")),
    "TE Base weight": ("te_base_mix", MIX_SPEC.format(pos="TE"), MIX_WHY.format(pos="TE")),
}
POS_OF = {"rb": "RB", "wr": "WR", "te": "TE", "qb": "QB", "def": "DEF"}


def prev_volume(A, dt, dc):
    """His last played game's target and carry miss this season (0 if none): known before kickoff."""
    pt, pc = np.zeros(len(dt)), np.zeros(len(dt))
    last = {}
    for i in np.lexsort((A["week"], A["season"])):
        if A["pos"][i] not in SKILL or np.isnan(dt[i]):
            continue
        pid = (A["key"][i].split("|")[2], int(A["season"][i]))
        if pid in last:
            pt[i], pc[i] = dt[last[pid]], dc[last[pid]]
        last[pid] = i
    return pt, pc


def volume(A, pos, resid=False, keep=None):
    y, a = A["actual"], A["served"]
    dt, dc = A["a_tgt"] - A["om_xtgt_cq"], A["a_car"] - A["om_xcar_cq"]
    lab = (y - a, np.zeros(len(y))) if resid else (dt, dc)      # resid: the points miss itself is the label
    B = dict(A)
    B["prev_dt"], B["prev_dc"] = prev_volume(A, dt, dc)
    B["week"] = A["week"].astype(float)
    X = np.column_stack([np.asarray(B[c], float) for c in VOL_FEATS])
    m = A["pos"] == pos
    fit = m & A["graded"] & ~np.isnan(dt) & ~np.isnan(dc) & ~np.isnan(a)
    k = A["k"] & m
    if resid:
        fit = k
    th, ch = np.full(len(y), np.nan), np.full(len(y), np.nan)
    out, par = a.copy(), {}
    for o in np.unique(A["order"][k]):
        rows = np.where(k & (A["order"] == o))[0]
        past = fit & (A["order"] < o)
        if past.sum() < 1500:
            continue
        mu = np.nanmean(X[past], axis=0)
        sd = np.nanstd(X[past], axis=0)
        sd[sd == 0] = 1.0
        Z = lambda r: np.column_stack([np.ones(len(r)), np.nan_to_num((X[r] - mu) / sd)])  # noqa: E731
        Zp = Z(np.where(past)[0])
        pen = 10.0 * np.eye(Zp.shape[1])
        pen[0, 0] = 0.0
        G = np.linalg.solve(Zp.T @ Zp + pen, Zp.T @ np.column_stack([lab[0][past], lab[1][past]]))
        f = Z(rows) @ G
        th[rows], ch[rows] = f[:, 0], f[:, 1]
        have = k & (A["order"] < o) & ~np.isnan(th)
        if have.sum() < 800:
            continue
        b = np.clip(lad(np.column_stack([th[have], ch[have]]), (y - a)[have]), 0.0, 2.0)
        out[rows] = np.maximum(a[rows] + b[0] * th[rows] + b[1] * ch[rows], 0.0)
        par[int(o)] = [round(float(b[0]), 3), round(float(b[1]), 3)]
    if keep is not None:
        keep.update(th=th, ch=ch, dt=dt, dc=dc)
    return out, par, k & A["ros"] & (np.abs(out - a) >= 0.5)


def resid_model(A, pos):
    return volume(A, pos, resid=True)


def spread(A, pos):
    y, a = A["actual"], A["served"]
    k = A["k"] & (A["pos"] == pos)
    out, par = a.copy(), {}
    for o in np.unique(A["order"][k]):
        past = k & (A["order"] < o)
        if past.sum() < 300:
            continue
        c, b = lad(np.column_stack([np.ones(int(past.sum())), a[past]]), y[past])
        b2 = float(np.clip(b, 0.7, 1.1))
        c += (b - b2) * float(np.median(a[past]))
        rows = k & (A["order"] == o)
        out[rows] = np.maximum(c + b2 * a[rows], 0.0)
        par[int(o)] = [round(float(c), 3), round(b2, 3)]
    return out, par, k & A["start"]


def base_mix(A, pos):
    y, a, c = A["actual"], A["served"], A["champ"]
    k = A["k"] & (A["pos"] == pos) & ~np.isnan(c)
    out, par = a.copy(), {}
    grid = np.linspace(0, 0.5, 11)
    for o in np.unique(A["order"][k]):
        past = k & (A["order"] < o)
        if past.sum() < 500:
            continue
        w = float(grid[int(np.argmin([np.abs(y - ((1 - g) * a + g * c))[past].mean() for g in grid]))])
        rows = k & (A["order"] == o)
        out[rows] = (1 - w) * a[rows] + w * c[rows]
        par[int(o)] = [w]
    return out, par, A["k"] & (A["pos"] == pos) & A["start"]


def pair_change(A, pos, b):
    """Pairwise hit rate before -> after on the same pairs (rosterable by today's number): close pairs and all."""
    out = {}
    for name, pm in ((pos, A["pos"] == pos), ("FLEX", np.isin(A["pos"], SKILL) & flex_ok(A))):
        if name == "FLEX" and pos not in SKILL:
            continue
        i, j = pair_index(A, A["ros"], {name: pm})[name]
        if name == "FLEX":      # only pairs the change can reorder
            ok = (A["pos"][i] == pos) | (A["pos"][j] == pos)
            i, j = i[ok], j[ok]
        h0, h1 = hits(A, A["served"], i, j), hits(A, b, i, j)
        cl = A["order"][i]
        close = np.abs(A["served"][i] - A["served"][j]) <= CLOSE
        for kd, km in (("close", close), ("all", np.ones(len(i), bool))):
            for lab, sm in (("", np.ones(len(i), bool)), (" 2026", A["season"][i] == 2026)):
                out[f"{name} {kd}{lab}"] = rate(h1[km & sm], cl[km & sm], h0[km & sm])
    return out


def score(log=print):
    import calibrate as C
    import protocol as P
    A = load()
    reg = P.Registry(REG)
    D = SimpleNamespace(actual=A["actual"], cluster=A["cluster"])
    res = {}
    fns = {"volume": volume, "spread": spread, "mix": base_mix, "resid": resid_model}
    lines = []
    log("| Variant | Pooled | W/T | 2021 .. 2026 % | 2026 | Targeted rows | Latest fitted size | Close pairs before -> after (z) | "
        "All pairs | FLEX close pairs | Verdict |")
    log("|---|---|---|---|---|---|---|---|---|---|---|")
    only = sys.argv[2:]
    for idea, (name, _, sound) in IDEAS.items():
        if only and name not in only:
            continue
        pos = POS_OF[name.split("_")[0]]
        b, par, tgt = fns[name.split("_")[-1]](A, pos)
        a = A["served"]
        k = A["k"] & (A["pos"] == pos)
        per = {s: C.compare(D, a, b, k & (A["season"] == s)) for s in T}
        per = {s: x for s, x in per.items() if x.get("n")}
        sub = C.compare(D, a, b, k & tgt)
        v = P.verdict(per, subset=sub, sound=sound)
        reg.record(idea, name, {"summary": f"{pos} {100 * (v['pooled']['pct'] or 0):+.3f}% z {v['pooled']['z']}; targeted "
                                           f"{100 * (sub.get('pct') or 0):+.2f}% z {sub.get('z')}"})
        v = P.verdict(per, subset=sub, sound=sound, registry_entry=reg.entry(idea, name))
        pc = pair_change(A, pos, b)
        pr = lambda r: (f"{100 * r['other']:.2f}% -> {100 * r['hit']:.2f}% ({r['z']:+.1f})" if r else "same order")  # noqa: E731
        why = "" if v["adopt"] else " (not adopted: " + "; ".join(v["reasons"] or v["small_win"] or [str(v.get("registry"))]) + ")"
        log(f"| {name} | {100 * (v['pooled']['pct'] or 0):+.3f}% (z {v['pooled']['z']}) | {v['wins_or_ties']}/{len(per)} | "
            + " ".join(f"{100 * (x['pct'] or 0):+.2f}" for x in v["seasons"].values())
            + f" | z {v['seasons'][2026]['z']} | {100 * (sub.get('pct') or 0):+.2f}% (z {sub.get('z')}, n {sub.get('n')}) | "
            f"{par[max(par)] if par else None} | {pr(pc.get(pos + ' close'))} | {pr(pc.get(pos + ' all'))} | "
            f"{pr(pc.get('FLEX close'))} | {v['path'] or 'fail'}{why} |")
        res[name] = dict(pooled=v["pooled"], seasons={s: [x["pct"], x["z"]] for s, x in v["seasons"].items()},
                         targeted=sub, path=v["path"], adopt=v["adopt"], expected_realised=v["expected_realised"],
                         size=par[max(par)] if par else None, pairs=pc)
        lines.append(name)
    (OUT / "score.json").write_text(json.dumps(res, indent=1, default=float))
    return res


def ceiling(log=print):
    """What a forecast could reach: volume we could have known, and the hit rate a right number would have."""
    A = load()
    y, a = A["actual"], A["served"]
    rng = np.random.default_rng(7)
    res = {}
    log("| Position | Target miss forecast, share explained out of sample | Carry miss | Close pairs: ours | "
        "With the game's real targets and carries | + real touchdowns | If our numbers were exactly the medians |")
    log("|---|---|---|---|---|---|---|")
    for pos in POS:
        m = A["ros"] & (A["pos"] == pos)
        r2t = r2c = None
        o1 = o2 = None
        if pos in SKILL:
            K = {}
            volume(A, pos, keep=K)
            ok = m & ~np.isnan(K["th"]) & ~np.isnan(K["dt"])
            r2 = lambda f, t: float(1 - ((t - f)[ok] ** 2).sum() / ((t - t[ok].mean())[ok] ** 2).sum())  # noqa: E731
            r2t, r2c = r2(K["th"], K["dt"]), r2(K["ch"], K["dc"])
            mp = m & ~np.isnan(A["a_tgt"])
            dt, dc = np.nan_to_num(K["dt"]), np.nan_to_num(K["dc"])
            td = np.nan_to_num(A["a_rectd"] + A["a_rushtd"])
            o1, _ = oracle(A, mp, [dt, dc])
            o2, _ = oracle(A, mp, [dt, dc, td, a])
            # the surprise left once the part the row facts forecast is taken out (the served number holds that part)
            mu_ = mp & ~np.isnan(K["th"])
            o3, _ = oracle(A, mu_, [np.nan_to_num(K["dt"] - K["th"]), np.nan_to_num(K["dc"] - K["ch"])])
            e = lambda x: float(np.abs(y - x)[mu_].mean())  # noqa: E731
            log(f"{pos}: volume share of the error on rows with a forecast {100 * (e(a) - e(o1)) / e(a):.1f}%; "
                f"from the surprise the row facts do not forecast {100 * (e(a) - e(o3)) / e(a):.1f}% (n {int(mu_.sum())})")
            m = mp
        i, j = pair_index(A, m, {pos: A["pos"] == pos})[pos]
        close = np.abs(a[i] - a[j]) <= CLOSE
        h = lambda col: float(np.nanmean(hits(A, col, i, j)[close]))  # noqa: E731
        # a right number: each score = our number + a miss drawn from rows of the same level (fifths of the number)
        idx = np.where(m)[0]
        lv = np.searchsorted(np.quantile(a[idx], [0.2, 0.4, 0.6, 0.8]), a[idx])
        sim = np.full(len(y), np.nan)
        for q in range(5):
            rr = idx[lv == q]
            sim[rr] = a[rr] + rng.choice((y - a)[rr], len(rr))
        d = a[i] - a[j]
        hs = np.where(d * (sim[i] - sim[j]) > 0, 1.0, np.where(sim[i] == sim[j], 0.5, 0.0))
        cons = float(hs[close & (d != 0)].mean())
        res[pos] = dict(r2_tgt=r2t, r2_car=r2c, close=h(a), oracle_vol=h(o1) if o1 is not None else None,
                        oracle_td=h(o2) if o2 is not None else None, consistent=cons, pairs=int(close.sum()))
        if o1 is not None:
            # the exchange rate: a forecast that knew a share R2 of the volume surprise (its expectation given news
            # we do not hold), on rosterable played rows
            c = (o1 - a)[m] - float((o1 - a)[m].mean())
            res[pos]["rate"] = {}
            for r2 in (0.05, 0.10, 0.25, 0.50):
                fc = np.zeros(len(y))
                fc[m] = r2 * c + math.sqrt(r2 * (1 - r2)) * c.std() * rng.standard_normal(len(c))
                new = np.maximum(a + fc, 0)
                g = float((np.abs(y - a)[m].mean() - np.abs(y - new)[m].mean()) / np.abs(y - a)[m].mean())
                res[pos]["rate"][r2] = (g, h(new))
        f = lambda v, p=True: "n/a" if v is None else (f"{100 * v:.1f}%")  # noqa: E731
        log(f"| {pos} | {f(r2t)} | {f(r2c)} | {f(res[pos]['close'])} | {f(res[pos]['oracle_vol'])} | "
            f"{f(res[pos]['oracle_td'])} | {f(cons)} |")
    log("")
    log("| Position | Knowing 5% of the volume surprise | 10% | 25% | 50% |")
    log("|---|---|---|---|---|")
    for pos in SKILL:
        log(f"| {pos} | " + " | ".join(f"MAE {100 * g:+.1f}%, close pairs {100 * hh:.1f}%"
                                        for g, hh in res[pos]["rate"].values()) + " |")
    (OUT / "ceiling.json").write_text(json.dumps(res, indent=1, default=float))
    return res


def bands(log=print):
    """Hit rate by how far apart our two numbers are: what a gap on Start/Sit is worth."""
    A = load()
    PI = pair_index(A, A["ros"], pools(A))
    edges = [(0, 1), (1, 2), (2, 3), (3, 5), (5, 8), (8, 99)]
    log("| Pool | " + " | ".join(f"{lo}-{hi}" if hi < 99 else f"{lo}+" for lo, hi in edges) + " | All |")
    log("|---|" + "---|" * (len(edges) + 1))
    res = {}
    for name, (i, j) in PI.items():
        if name == "FLEX":
            ok = flex_ok(A)[i] & flex_ok(A)[j]
            i, j = i[ok], j[ok]
        h = hits(A, A["served"], i, j)
        d = np.abs(A["served"][i] - A["served"][j])
        res[name] = [(float(np.nanmean(h[(d > lo) & (d <= hi)])), int(((d > lo) & (d <= hi)).sum())) for lo, hi in edges]
        log(f"| {name} | " + " | ".join(f"{100 * r:.1f}% ({100 * n / len(d):.0f}% of pairs)" for r, n in res[name])
            + f" | {100 * float(np.nanmean(h)):.1f}% |")
    (OUT / "bands.json").write_text(json.dumps(res, indent=1, default=float))


def register():
    import protocol as P
    reg = P.Registry(REG)
    for idea, (name, spec, _) in IDEAS.items():
        if reg.primary(idea) is None:
            reg.register(idea, name, spec, primary=True)
    print(P.registry_table(REG))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    fn = {"frame": frame, "where": where, "usage": usage, "pairs": pairs, "register": register, "score": score, "ceiling": ceiling, "bands": bands}.get(cmd)
    if fn is None:
        sys.exit(__doc__)
    fn()
