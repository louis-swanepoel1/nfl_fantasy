"""Redo R6, the league-replay derivations: REPL_RANK, block FULL_GAIN, SLOT_SWITCH_MIN (see reg_r6.py).
numpy; research only.

    python scripts/dev/r6/world.py --cache <.cache> --pad <scratchpad> --out <scratch dir> [--record]
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "addbar"))

import score as AB  # noqa: E402  (the add bar's loader: frames, schedule, rosters)
import research_rival_demand as R  # noqa: E402
import protocol  # noqa: E402

RNG = np.random.default_rng(6)
BOOT = 1000
SEASONS = [2023, 2024, 2025, 2026]
POS = ("RB", "WR", "TE")


def band(w):
    return "1-6" if w <= 6 else ("7-12" if w <= 12 else "13-17")


def boot_idx(n):
    return RNG.integers(0, n, size=(BOOT, n))


def pct(x, q):
    return float(np.percentile(x, q))


def plateau(grid, score, se_best_diff):
    """Grid values within 1 SE of the best (lower score is better); centre = their median."""
    best = int(np.argmin(score))
    ok = [g for g, s, e in zip(grid, score, se_best_diff) if s - score[best] <= e]
    return {"range": [min(ok), max(ok)], "centre": float(np.median(ok))}


# ------------------------------------------------------------------ 1. REPL_RANK
def repl(skill, plays, rost, POS=POS):
    KS = list(range(1, 13))
    rows = []                                            # (s, w, pos, h, floors[12], tL, tU)
    for (s, w), pool in sorted(skill.items()):
        if (s, w) not in rost:
            continue
        held = set().union(*rost[(s, w)].values())
        for h in (1, 2, 3):
            if (s, w + h) not in rost or (s, w + h) not in skill:
                continue
            held_h = set().union(*rost[(s, w + h)].values())
            held_b = set().union(*rost[(s, w + h - 1)].values())
            for pos in POS:
                fa = sorted((v for i, (v, a, p, t) in pool.items()
                             if p == pos and i not in held and v > 0 and t in plays[(s, w + h)]), reverse=True)
                if len(fa) < 12:
                    continue
                nxt = [(v, i, a) for i, (v, a, p, t) in skill[(s, w + h)].items() if p == pos and v > 0]
                L = max(((v, i, a) for v, i, a in nxt if i not in held_h), default=None)
                U = max(((v, i, a) for v, i, a in nxt if i not in held_b), default=None)
                if L is None or U is None:
                    continue
                rows.append((s, w, pos, h, fa[:12], L[2], U[2], L[0], U[0]))
    S = np.array([r[0] for r in rows]); W = np.array([r[1] for r in rows])
    P = np.array([r[2] for r in rows]); Hh = np.array([r[3] for r in rows])
    F = np.array([r[4] for r in rows]); TL = np.array([r[5] for r in rows]); TU = np.array([r[6] for r in rows])
    VL = np.array([r[7] for r in rows]); VU = np.array([r[8] for r in rows])
    cl = S * 100 + W
    ucl, inv = np.unique(cl, return_inverse=True)

    def study(mask, T, want_boot=True, power=2):
        f, t, iv = F[mask], T[mask], inv[mask]
        se2 = np.abs(f - t[:, None]) ** power                                   # rows x k
        mse = se2.mean(0)
        bias = (f - t[:, None]).mean(0)
        best = int(np.argmin(mse))
        d = se2 - se2[:, [3]]                                         # vs k = 4
        # cluster sums
        nc = len(ucl)
        csum = np.zeros((nc, 12)); cn = np.zeros(nc); cse = np.zeros((nc, 12)); cb = np.zeros((nc, 12))
        np.add.at(csum, iv, d); np.add.at(cn, iv, 1.0); np.add.at(cse, iv, se2); np.add.at(cb, iv, f - t[:, None])
        out = {"n": int(mask.sum()), "mse": [round(float(x), 3) for x in mse], "bias": [round(float(x), 3) for x in bias],
               "optimum": KS[best], "bias_zero_k": KS[int(np.argmin(np.abs(bias)))]}
        if want_boot:
            ix = boot_idx(nc)
            bn = cn[ix].sum(1)
            bmse = cse[ix].sum(1) / bn[:, None]
            bopt = np.argmin(bmse, 1) + 1
            bbias = cb[ix].sum(1) / bn[:, None]
            bbz = np.argmin(np.abs(bbias), 1) + 1
            dd = csum[ix].sum(1) / bn[:, None]
            se = dd.std(0)
            dbest = bmse - bmse[:, [best]]
            out.update({"interval95": [pct(bopt, 2.5), pct(bopt, 97.5)], "interval68": [pct(bopt, 16), pct(bopt, 84)],
                        "bias_zero_interval95": [pct(bbz, 2.5), pct(bbz, 97.5)],
                        "vs_today": [round(float(x), 3) for x in d.mean(0)], "se": [round(float(x), 3) for x in se],
                        "z": [round(float(-m / e), 2) if e > 0 else 0.0 for m, e in zip(d.mean(0), se)],
                        "plateau": plateau(KS, list(mse), list(dbest.std(0))), "_bopt": bopt})
        return out

    allm = np.ones(len(rows), bool)
    res = {"rows": len(rows), "clusters": int(len(ucl)), "grid": KS}
    for name, T, pw in (("still_free", TL, 2), ("before_runs", TU, 2), ("still_free_number", VL, 2), ("still_free_abs", TL, 1)):
        st = study(allm, T, True, pw)
        bo = st.pop("_bopt")
        # nested walk-forward picks
        picks, nest = {}, []
        for s in SEASONS[1:]:
            tr = S < s
            k = study(tr, T, False, pw)["optimum"]
            picks[s] = k
            te = S == s
            d = np.abs(F[te, k - 1] - T[te]) ** pw - np.abs(F[te, 3] - T[te]) ** pw
            nest.append((te, k, d))
        dn = np.concatenate([x[2] for x in nest]); ivn = np.concatenate([inv[x[0]] for x in nest])
        cs = np.zeros(len(ucl)); cnn = np.zeros(len(ucl)); np.add.at(cs, ivn, dn); np.add.at(cnn, ivn, 1.0)
        keep = cnn > 0; ix = RNG.integers(0, keep.sum(), size=(BOOT, keep.sum()))
        bd = cs[keep][ix].sum(1) / cnn[keep][ix].sum(1)
        st["walk_forward"] = {"picks": picks, "diff_mse": round(float(dn.mean()), 3), "se": round(float(bd.std()), 3),
                              "z": round(float(-dn.mean() / bd.std()), 2) if bd.std() > 0 else 0.0}
        k26 = picks[2026]
        for label, m in (("y2026", S == 2026), ("targeted", np.abs(F[:, k26 - 1] - F[:, 3]) >= 0.5)):
            d = np.abs(F[m, k26 - 1] - T[m]) ** pw - np.abs(F[m, 3] - T[m]) ** pw
            cs = np.zeros(len(ucl)); cnn = np.zeros(len(ucl)); np.add.at(cs, inv[m], d); np.add.at(cnn, inv[m], 1.0)
            keep = cnn > 0; ix = RNG.integers(0, keep.sum(), size=(BOOT, keep.sum()))
            bd = cs[keep][ix].sum(1) / cnn[keep][ix].sum(1)
            st[label] = {"k": k26, "n": int(m.sum()), "diff_mse": round(float(d.mean()), 3) if m.any() else 0.0,
                         "z": round(float(-d.mean() / bd.std()), 2) if m.any() and bd.std() > 0 else 0.0}
        cells = {}
        for cname, m in ([(p, P == p) for p in POS] + [(f"h{h}", Hh == h) for h in (1, 2, 3)]
                         + [(b, np.array([band(w) == b for w in W])) for b in ("1-6", "7-12", "13-17")]
                         + [(f"{p} h1", (P == p) & (Hh == 1)) for p in POS]):
            c = study(m, T, True, pw)
            cb_ = c.pop("_bopt")
            r_ = study(~m, T, True, pw); rb_ = r_.pop("_bopt")
            diff = c["optimum"] - r_["optimum"]
            sd = float(np.sqrt(cb_.std() ** 2 + rb_.std() ** 2))
            cells[cname] = {"n": c["n"], "optimum": c["optimum"], "interval95": c["interval95"],
                            "plateau": c["plateau"], "bias_zero_k": c["bias_zero_k"],
                            "vs_rest": diff, "z_vs_rest": round(diff / sd, 2) if sd > 0 else 0.0,
                            "today_bias": c["bias"][3]}
        st["cells"] = cells
        res[name] = st
    res["facts"] = {"mean_floor_k": [round(float(x), 2) for x in F.mean(0)],
                    "mean_target_still_free": round(float(TL.mean()), 2), "mean_target_before_runs": round(float(TU.mean()), 2),
                    "mean_v_still_free": round(float(VL.mean()), 2), "mean_v_before_runs": round(float(VU.mean()), 2)}
    return res


# ------------------------------------------------------------------ 2. block FULL_GAIN
def block(skill, rost, H):
    GS = [0.5, 1, 1.5, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64, 80, 96, 112, 128, 160, 192, 256, 1e9]
    rows = []                                            # (s, w, pid, pos, gain, added, opp)
    for (s, w), ro in sorted(rost.items()):
        if (s, w - 1) not in rost or (s, w) not in skill:
            continue
        prev, pool = rost[(s, w - 1)], skill[(s, w)]
        traded = set()
        for ww in (w - 1, w):
            for t in (H[s]["tx"].get(ww) or []):
                if t.get("type") == "trade":
                    traded.update((t.get("adds") or {}).keys())
        opp = {}
        by_m = defaultdict(list)
        for m in H[s]["matchups"][w]:
            if m.get("matchup_id") is not None:
                by_m[m["matchup_id"]].append(m["roster_id"])
        for pair in by_m.values():
            if len(pair) == 2:
                opp[pair[0]], opp[pair[1]] = pair[1], pair[0]
        base = {}
        for r, ids in prev.items():
            ps = [(pool[i][0], pool[i][1], pool[i][2], i) for i in ids if i in pool]
            base[r] = (ps, AB.lineup(ps)[0])
        for a_rid, ids in prev.items():
            for i in ids:
                if i in traded or i not in pool or i in ro.get(a_rid, set()) or pool[i][0] <= 0:
                    continue
                v, a, p, t = pool[i]
                for r in prev:
                    if r == a_rid:
                        continue
                    ps, V0 = base[r]
                    gain = AB.lineup(ps + [(v, a, p, i)])[0] - V0
                    rows.append((s, w, i, p, gain, i in ro.get(r, set()), opp.get(a_rid) == r))
    S = np.array([r[0] for r in rows]); W = np.array([r[1] for r in rows]); P = np.array([r[3] for r in rows])
    G = np.array([r[4] for r in rows]); A = np.array([r[5] for r in rows], float); O = np.array([r[6] for r in rows])
    key = np.array([f"{r[0]}|{r[1]}|{r[2]}" for r in rows])
    ucl, inv = np.unique(key, return_inverse=True)
    Pm = np.minimum(1.0, G[:, None] / np.array(GS)[None, :])                 # rows x G
    br = (Pm - A[:, None]) ** 2
    pc = np.clip(Pm, 1e-3, 1 - 1e-3)
    ll = -(A[:, None] * np.log(pc) + (1 - A[:, None]) * np.log(1 - pc))
    TODAY = GS.index(2)

    def study(m, loss=br):
        l, iv = loss[m], inv[m]
        mean = l.mean(0); best = int(np.argmin(mean))
        nc = len(ucl); cs = np.zeros((nc, len(GS))); cn = np.zeros(nc)
        np.add.at(cs, iv, l); np.add.at(cn, iv, 1.0)
        keep = cn > 0; cs, cn2 = cs[keep], cn[keep]
        ix = RNG.integers(0, len(cn2), size=(BOOT, len(cn2)))
        bm = cs[ix].sum(1) / cn2[ix].sum(1)[:, None]
        bopt = np.array(GS)[np.argmin(bm, 1)]
        d = bm - bm[:, [TODAY]]
        dbest = bm - bm[:, [best]]
        return {"n": int(m.sum()), "events": int(keep.sum()), "added": int(A[m].sum()), "optimum": GS[best],
                "loss": [round(float(x), 5) for x in mean],
                "interval95": [pct(bopt, 2.5), pct(bopt, 97.5)], "interval68": [pct(bopt, 16), pct(bopt, 84)],
                "vs_today": round(float(mean[best] - mean[TODAY]), 5), "se": round(float(d[:, best].std()), 5),
                "z": round(float(-(mean[best] - mean[TODAY]) / d[:, best].std()), 2) if d[:, best].std() > 0 else 0.0,
                "plateau": plateau(GS, list(mean), list(dbest.std(0))),
                "handed_ratio_today": round(float((Pm[m, TODAY] * G[m]).sum() / max(1e-9, (A[m] * G[m]).sum())), 2),
                "handed_ratio_opt": round(float((Pm[m, best] * G[m]).sum() / max(1e-9, (A[m] * G[m]).sum())), 2),
                "_bopt": bopt}

    allm = np.ones(len(rows), bool)
    res = {"rows": len(rows), "grid": GS}
    st = study(allm); st.pop("_bopt"); res["pooled"] = st
    st = study(allm, ll); st.pop("_bopt"); res["pooled_logloss"] = st
    bands = [(-1, 0.0), (0.0, 0.5), (0.5, 1), (1, 2), (2, 3), (3, 5), (5, 8), (8, 99)]
    res["rate_by_gain"] = [{"band": [lo, hi], "n": int(((G > lo) & (G <= hi)).sum()),
                            "added": round(float(A[(G > lo) & (G <= hi)].mean()), 4) if ((G > lo) & (G <= hi)).any() else None,
                            "opp_n": int(((G > lo) & (G <= hi) & O).sum()),
                            "opp_added": round(float(A[(G > lo) & (G <= hi) & O].mean()), 4) if ((G > lo) & (G <= hi) & O).any() else None}
                           for lo, hi in bands]
    picks = {}
    wf = []
    for s in SEASONS[1:]:
        tr = S < s
        k = int(np.argmin(br[tr].mean(0))); picks[s] = GS[k]
        te = S == s
        wf.append((te, br[te, k] - br[te, TODAY]))
    dn = np.concatenate([x[1] for x in wf]); ivn = np.concatenate([inv[x[0]] for x in wf])

    def zc(d, iv):
        cs = np.zeros(len(ucl)); cn = np.zeros(len(ucl)); np.add.at(cs, iv, d); np.add.at(cn, iv, 1.0)
        keep = cn > 0; ix = RNG.integers(0, keep.sum(), size=(BOOT, keep.sum()))
        bd = cs[keep][ix].sum(1) / cn[keep][ix].sum(1)
        return {"n": int(len(d)), "diff": round(float(d.mean()), 5), "se": round(float(bd.std()), 5),
                "z": round(float(-d.mean() / bd.std()), 2) if bd.std() > 0 else 0.0}
    res["walk_forward"] = {"picks": picks, **zc(dn, ivn)}
    k26 = GS.index(picks[2026])
    for label, m in (("y2026", S == 2026), ("targeted_gain_0.5+", G >= 0.5), ("opponent", O), ("opponent_gain_0.5+", O & (G >= 0.5))):
        res[label] = {"G": GS[k26], **zc(br[m, k26] - br[m, TODAY], inv[m])}
    cells = {}
    pooled_b = study(allm)["_bopt"]
    for cname, m in ([("opponent", O), ("gain 0.5+", G >= 0.5), ("opponent, gain 0.5+", O & (G >= 0.5))] + [(p, P == p) for p in POS]
                     + [(b, np.array([band(w) == b for w in W])) for b in ("1-6", "7-12", "13-17")]):
        c = study(m); cb_ = c.pop("_bopt")
        ld = np.log2(np.minimum(cb_, 256)); lp = np.log2(np.minimum(pooled_b, 256))
        sd = float(np.sqrt(ld.std() ** 2 + lp.std() ** 2))
        diff = float(np.log2(min(c["optimum"], 256)) - np.log2(min(res["pooled"]["optimum"], 256)))
        c["log2_vs_pooled"] = round(diff, 2); c["z_vs_pooled"] = round(diff / sd, 2) if sd > 0 else 0.0
        c.pop("loss")
        cells[cname] = c
    res["cells"] = cells
    return res


# ------------------------------------------------------------------ 3. SLOT_SWITCH_MIN (stand-in)
def slot_league(skill, rost):
    rows = []                                            # (s, w, rid, pos, gap, edge, starter v)
    for (s, w), ro in sorted(rost.items()):
        pool = skill.get((s, w))
        if not pool:
            continue
        for rid, ids in ro.items():
            ps = sorted(((pool[i][0], pool[i][1], pool[i][2], i) for i in ids if i in pool and pool[i][0] > 0),
                        key=lambda p: (-p[0], p[3]))
            need = dict(AB.NEED); got, rest = [], []
            for p in ps:
                if need[p[2]] > 0:
                    need[p[2]] -= 1; got.append(p)
                else:
                    rest.append(p)
            flex, bench = rest[:2], rest[2:]
            for b in bench:
                cand = [g for g in got if g[2] == b[2]] + flex
                if not cand:
                    continue
                st = min(cand, key=lambda p: (p[0], p[3]))
                gap = st[0] - b[0]
                if gap <= 3.0:
                    rows.append((s, w, rid, b[2], gap, st[1] - b[1], st[0]))
    return slot_study(rows, len({(r[0], r[2]) for r in rows}))


def slot_generic(pad):
    """Every same-position pair of neighbours (within 6 ranks on v, both 5+, gap under 3), 2021-26."""
    rows = []
    for pos in POS:
        z = np.load(pad / "stage6" / f"cuts_{pos}.npz", allow_pickle=True)
        by = defaultdict(list)
        for s_, w_, v, a in zip(z["season"], z["week"], z["ref"], z["y"]):
            if v >= 5:
                by[(int(s_), int(w_))].append((float(v), float(a)))
        for (s_, w_), ps in by.items():
            ps.sort(reverse=True)
            for i, (v, a) in enumerate(ps):
                for v2, a2 in ps[i + 1:i + 7]:
                    if v - v2 <= 3.0:
                        rows.append((s_, w_, 0, pos, v - v2, a - a2, v))
    return slot_study(rows, len(rows) / 1000.0, seasons=[2021, 2022, 2023, 2024, 2025, 2026])


def slot_study(rows, teams, seasons=SEASONS):
    BARS = [round(0.125 * i, 3) for i in range(0, 17)]
    S = np.array([r[0] for r in rows]); W = np.array([r[1] for r in rows]); P = np.array([r[3] for r in rows])
    G = np.array([r[4] for r in rows]); E = np.array([r[5] for r in rows]); V = np.array([r[6] for r in rows])
    key = S * 100000 + W * 100 + np.array([r[2] for r in rows])
    ucl, inv = np.unique(key, return_inverse=True)
    M = (G[:, None] >= np.array(BARS)[None, :]).astype(float) * E[:, None]      # value at each bar
    TODAY = BARS.index(0.5)

    def study(m):
        l, iv = M[m], inv[m]
        tot = l.sum(0); best = int(np.argmax(tot))
        nc = len(ucl); cs = np.zeros((nc, len(BARS))); np.add.at(cs, iv, l)
        ix = RNG.integers(0, nc, size=(BOOT, nc))
        bt = cs[ix].sum(1)
        bopt = np.array(BARS)[np.argmax(bt, 1)]
        d = bt - bt[:, [TODAY]]; dbest = bt[:, [best]] - bt
        ok = [b for b, t, e in zip(BARS, tot, dbest.std(0)) if tot[best] - t <= e]
        return {"n": int(m.sum()), "optimum": BARS[best],
                "value_vs_today_per_team_season": [round(float(x) / teams, 2) for x in (tot - tot[TODAY])],
                "se": [round(float(x) / teams, 2) for x in d.std(0)],
                "interval95": [pct(bopt, 2.5), pct(bopt, 97.5)], "interval68": [pct(bopt, 16), pct(bopt, 84)],
                "plateau": {"range": [min(ok), max(ok)], "centre": float(np.median(ok))}, "_bopt": bopt}

    def zc(m, k):
        d = M[m, k] - M[m, TODAY]
        cs = np.zeros(len(ucl)); np.add.at(cs, inv[m], d)
        ix = RNG.integers(0, len(ucl), size=(BOOT, len(ucl)))
        bd = cs[ix].sum(1)
        return {"n": int(m.sum()), "changed": int((d != 0).sum()), "points": round(float(d.sum()), 1), "se": round(float(bd.std()), 1),
                "z": round(float(d.sum() / bd.std()), 2) if bd.std() > 0 else 0.0}

    allm = np.ones(len(rows), bool)
    res = {"pairs": len(rows), "team_seasons": teams, "grid": BARS}
    st = study(allm); pb = st.pop("_bopt"); res["pooled"] = st
    res["edge_by_gap"] = []
    for lo, hi in ((0, .125), (.125, .25), (.25, .375), (.375, .5), (.5, .75), (.75, 1), (1, 1.5), (1.5, 2), (2, 3)):
        m = (G >= lo) & (G < hi)
        res["edge_by_gap"].append({"band": [lo, hi], "n": int(m.sum()), "edge": round(float(E[m].mean()), 3),
                                   "se": round(float(E[m].std() / np.sqrt(m.sum())), 3), "right": round(float((E[m] > 0).mean()), 3)})
    picks = {}
    parts = []
    for s in seasons[1:]:
        k = int(np.argmax(M[S < s].sum(0))); picks[s] = BARS[k]
        parts.append((S == s, k))
    d = np.zeros(len(rows))
    for m, k in parts:
        d[m] = M[m, k] - M[m, TODAY]
    cs = np.zeros(len(ucl)); np.add.at(cs, inv, d); ix = RNG.integers(0, len(ucl), size=(BOOT, len(ucl)))
    res["walk_forward"] = {"picks": picks, "points": round(float(d.sum()), 1), "se": round(float(cs[ix].sum(1).std()), 1),
                           "z": round(float(d.sum() / cs[ix].sum(1).std()), 2)}
    k26 = BARS.index(picks[2026])
    res["y2026"] = {"bar": BARS[k26], **zc(S == 2026, k26)}
    res["targeted_changed"] = {"bar": BARS[k26], **zc((G >= min(0.5, BARS[k26])) & (G < max(0.5, BARS[k26])), k26)}
    cells = {}
    for cname, m in ([(p, P == p) for p in POS] + [(b, np.array([band(w) == b for w in W])) for b in ("1-6", "7-12", "13-17")]
                     + [("starter 10+", V >= 10), ("starter under 10", V < 10)]):
        c = study(m); cb_ = c.pop("_bopt")
        sd = float(np.sqrt(cb_.std() ** 2 + pb.std() ** 2))
        c["z_vs_pooled"] = round((c["optimum"] - res["pooled"]["optimum"]) / sd, 2) if sd > 0 else 0.0
        c.pop("value_vs_today_per_team_season"); c.pop("se")
        cells[cname] = c
    res["cells"] = cells
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--pad", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args()
    skill, plays, rost, _seats = AB.load(a.cache, a.pad)
    c = R.Cache(a.cache)
    cfg = json.loads((ROOT / "config.json").read_text())
    H = R.history(c, str(cfg["league_id"]))
    kd = defaultdict(dict)                       # K and DEF: Stage 5's model rows (our number, points scored)
    for r in json.loads((a.pad / "stage5" / "kdef_rows.json").read_text()):
        if r["s"] in SEASONS and r.get("pred") is not None and r.get("actual") is not None:
            kd[(r["s"], r["w"])][str(r["id"])] = (float(r["pred"]), float(r["actual"]), r["pos"], AB.nflverse_team(r["team"]))
    out = {"repl_rank": repl(skill, plays, rost), "repl_rank_kdef": repl(kd, plays, rost, ("K", "DEF")), "block_full_gain": block(skill, rost, H), "slot_switch": {"league": slot_league(skill, rost), "generic": slot_generic(a.pad)}}
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "world.json").write_text(json.dumps(out, indent=1, default=float))
    if a.record:
        reg = protocol.Registry(ROOT / "reports" / "registry" / "redo_r6.jsonl")
        for k, v in out.items():
            reg.record("repl_rank" if k == "repl_rank_kdef" else k, "kdef" if k == "repl_rank_kdef" else "derive", v)
    print(json.dumps(out, default=float)[:200])


if __name__ == "__main__":
    main()
