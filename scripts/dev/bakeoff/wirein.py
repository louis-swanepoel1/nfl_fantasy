"""Phase 5 job 1 (offline; numpy): the shipped recipes scored from stored predictions, the RB E3 live replay, and
later weeks through the standard-library scorer.

    .cache/venv/bin/python scripts/dev/bakeoff/wirein.py recipes     # -> .cache/blend/recipes.json (deliverable 4)
    .cache/venv/bin/python scripts/dev/bakeoff/wirein.py midweek     # ranks as a Wednesday build sees them (4)
    .cache/venv/bin/python scripts/dev/bakeoff/wirein.py replay      # RB live replay, 2026 W8-11 (deliverable 5)
    .cache/venv/bin/python scripts/dev/bakeoff/wirein.py later       # next week / later weeks, 2026 (deliverable 6)

Shipped recipes (owner, 6 Dec 2026):
  TE  ranked rows (a usable weekly scrape): R3 = (champion + L2 + M1 + R3m) / 4 + the expanding median shift of R3;
      other rows: E6 + E6's own shift.
  RB  ranked rows: R3 = E3's context stacks with R3m as a sixth member + R3's shift; other rows: E3 + E3's shift.
The shift is Phase 4's (champcheck.shift: every earlier graded row, unweighted median, over 300 rows, floored at 0),
not the ranks test's R3s (ramp-weighted median): both are reported.
Gains are against the champion and against the rank-free recipe (TE E6+s, RB E3+s), seasons at equal weight, SE
clustered by team-game.
"""
from __future__ import annotations

import csv
import datetime as dt
import gzip
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "ranks"))
sys.path.insert(0, str(ROOT / "scripts"))
import champcheck as C  # noqa: E402
import data as D  # noqa: E402

T = D.TARGETS
OUT = ROOT / ".cache" / "blend"
RANKS = ROOT / ".cache" / "bakeoff_ranks"


def ranks_preds(name, pos, M):
    out = np.full(M.n, np.nan)
    for s in T:
        z = np.load(RANKS / name / f"{pos}_{s}.npz")
        out[z["idx"]] = z["pred"]
    return out


def has_rank(pos, M):
    import feats as F
    R, cols = F.load(pos)
    return ~np.isnan(R[:, cols.index("ecr_wk_l")])


def gamedays():
    out = {}
    with (ROOT / ".cache" / "games.csv").open(newline="") as fh:
        for g in csv.DictReader(fh):
            out[g["game_id"]] = g["gameday"]
    return out


def weekday(M):
    gd = gamedays()
    return np.array([dt.date.fromisoformat(gd[g]).weekday() if gd.get(g) else -1 for g in M.game])


def _cmp(M, a, b, mask=None):
    import score as S
    c = S.compare(M, a, b, mask)
    if not c.get("n"):
        return {"n": 0}
    return {"n": c["n"], "pct": 100 * c["pct"], "z": c["z"], "won_or_tied": c["won_or_tied"],
            "positive": sum(1 for d in c["seasons"].values() if d["gain"] > 0),
            "seasons": {int(s): [100 * d["pct"], d["z"]] for s, d in c["seasons"].items()}}


def shipped(pos, M):
    """{name: numbers}: the shipped recipe, its pieces and references."""
    if pos == "WR":   # E4+s everywhere, no rank member
        e4 = (C.unit_preds("L2", pos, M, C.STORED) + C.unit_preds("M1", pos, M, C.STORED)) / 2.0   # as champcheck
        out = {"champ": M.champ, "E4": e4, "E4+s": C.shift(M, e4)}
        out["ship"] = out["E4+s"]
        out["ship_unshifted"] = e4
        return out, np.ones(M.n, dtype=bool)
    st = {n: C.unit_preds(n, pos, M, C.STORED) for n in (("E6",) if pos == "TE" else ("E3", "E6"))}
    r3 = ranks_preds("R3", pos, M)
    r3s_ranks = ranks_preds("R3s", pos, M)
    has = has_rank(pos, M)
    free = "E6" if pos == "TE" else "E3"
    out = {"champ": M.champ, free: st[free], free + "+s": C.shift(M, st[free]), "R3": r3, "R3+s": C.shift(M, r3),
           "R3s (ranks test)": r3s_ranks}
    out["ship"] = np.where(has, out["R3+s"], out[free + "+s"])
    out["ship_unshifted"] = np.where(has, r3, st[free])
    if pos == "RB":
        out["E6+s"] = C.shift(M, st["E6"])
    return out, has


def recipes(positions=("TE", "RB", "WR")):
    f = OUT / "recipes.json"
    res = json.loads(f.read_text()) if f.exists() else {}
    for pos in positions:
        M = C.team_game(D.Mat(pos))
        P, has = shipped(pos, M)
        free = {"TE": "E6+s", "RB": "E3+s", "WR": "E4"}[pos]   # WR: the shift's own gain over E4
        wd = weekday(M)
        k = M.graded & np.isin(M.season, T)
        r = {"rows": int(k.sum()), "ranked_share": float(has[k].mean()),
             "mae": {n: float(np.nanmean(np.abs(p[k] - M.y[k]))) for n, p in P.items()}}
        for name in (("ship", "E4") if pos == "WR" else ("ship", "R3+s", "R3s (ranks test)", "R3", free)):
            r[f"{name} vs champion"] = _cmp(M, M.champ, P[name])
        r[f"ship vs {free}"] = _cmp(M, P[free], P["ship"])
        if pos != "WR":
            r["ship vs R3+s (ranked rows only differ)"] = _cmp(M, P["R3+s"], P["ship"])
        for n in (12, 24):
            m = C.decision_rows(M, [M.champ, P["ship"]], {pos: n})
            r[f"top{n}: ship vs champion"] = _cmp(M, M.champ, P["ship"], m)
            m2 = C.decision_rows(M, [P[free], P["ship"]], {pos: n})
            r[f"top{n}: ship vs {free}"] = _cmp(M, P[free], P["ship"], m2)
        thu = wd == 3
        r["Thursday: ship vs champion"] = _cmp(M, M.champ, P["ship"], thu)
        r[f"Thursday: ship vs {free}"] = _cmp(M, P[free], P["ship"], thu)
        r[f"not Thursday: ship vs {free}"] = _cmp(M, P[free], P["ship"], ~thu)
        if pos != "WR":
            r[f"no weekly scrape: ship vs {free}"] = _cmp(M, P[free], P["ship"], ~has)
        if pos == "RB":
            r["ship vs E6+s"] = _cmp(M, P["E6+s"], P["ship"])
        kk = k & ~np.isnan(P["ship"])
        r["under the number"] = {"all": float((M.y[kk] < P["ship"][kk]).mean()),
                                 "2026": float((M.y[kk & (M.season == 2026)] < P["ship"][kk & (M.season == 2026)]).mean())}
        cm = np.load(C.CC / f"champ_mean_{pos}.npy")
        mean_ship = np.maximum(P["ship_unshifted"] + (cm - M.champ), 0.0)
        r["mean (sq. error gain vs champion's mean)"] = _sq(M, cm, mean_ship)
        res[pos] = r
        print(pos, json.dumps({k2: (round(v["pct"], 3), round(v["z"], 2)) for k2, v in r.items()
                               if isinstance(v, dict) and "pct" in v}), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "recipes.json").write_text(json.dumps(res, indent=1))
    return res


def _sq(M, a, b):
    import score as S
    k = M.graded & np.isin(M.season, T) & ~np.isnan(a) & ~np.isnan(b)
    per = {}
    for s in T:
        ks = k & (M.season == s)
        ea, eb = (a[ks] - M.y[ks]) ** 2, (b[ks] - M.y[ks]) ** 2
        g, se = S.cluster_mean(ea - eb, M.cluster[ks])
        per[s] = (g, se, ea.mean(), float((b[ks] - M.y[ks]).mean()))
    g = np.mean([v[0] for v in per.values()])
    se = np.sqrt(sum(v[1] ** 2 for v in per.values())) / len(per)
    return {"pct": float(100 * g / np.mean([v[2] for v in per.values()])), "z": float(g / se),
            "bias": float(np.mean([v[3] for v in per.values()])), "positive": sum(v[0] > 0 for v in per.values())}


# ----------------------------------------------------------------------------------------------- midweek ranks
def wednesday_before(M):
    """Per row, the Wednesday before the week's first Sunday (the 16:10 UTC build after the waiver run)."""
    gd = gamedays()
    days = np.array([gd.get(g) or "" for g in M.game])
    out = np.empty(M.n, dtype=object)
    for s in np.unique(M.season):
        for w in np.unique(M.week[M.season == s]):
            k = (M.season == s) & (M.week == w)
            ds = sorted(dt.date.fromisoformat(d) for d in days[k] if d)
            if not ds:
                continue
            sun = next((d for d in ds if d.weekday() == 6), ds[0])
            out[k] = (sun - dt.timedelta(days=4)).isoformat()
    return out, days


def midweek_ranks(pos, M):
    """The weekly rank columns as a Wednesday build reads them: the latest scrape dated strictly before
    min(game date, that Wednesday). Cached in .cache/blend/rk_mid_<pos>.npz."""
    f = OUT / f"rk_mid_{pos}.npz"
    if f.exists():
        z = np.load(f)
        return z["R"], [str(c) for c in z["cols"]]
    import feats as F
    src = F.source()
    wed, days = wednesday_before(M)
    gi = M.ci["om_g"]
    rows = []
    for i in range(M.n):
        g = M.X[i, gi]
        before = min(days[i], wed[i]) if days[i] and wed[i] else None
        r = F.row_features(src, str(M.pid[i]), pos, int(M.season[i]), before, 0.0 if np.isnan(g) else float(g))
        r["_k"] = (int(M.season[i]), int(M.week[i]), str(M.team[i]))
        rows.append(r)
    if pos == "RB":
        F.backfield(rows, lambda r: r["_k"])
    cols = F.columns(pos)
    R = np.array([[np.nan if r.get(c) is None else r[c] for c in cols] for r in rows], float)
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(f, R=R, cols=np.array(cols))
    return R, cols


def r3m_scored(pos, M, Rfit, cols, Rscore, lam=3.0):
    """R3m refitted weekly on the fresh rank columns (as stored), applied to another set of rank inputs."""
    import engines as E
    import harness as H
    Xf = H.r3_basis(Rfit, cols, pos, pos == "RB")
    Xs = H.r3_basis(Rscore, cols, pos, pos == "RB")
    hf, hs = ~np.isnan(Xf[:, 0]), ~np.isnan(Xs[:, 0])
    out = np.full(M.n, np.nan)
    chk = []
    for s in T:
        for w in sorted(set(M.week[M.graded & (M.season == s)].tolist())):
            te = M.test(s, w)
            tr = M.before(s, w) & hf
            wt = E.norm_w(D.ramp_weights(M.season[tr], M.week[tr], s))
            Pp = E.Prep(Xf[tr], wt)
            m = E.lad(Pp.Z, M.y[tr], wt, [lam], E.ridge(Pp.Z, M.y[tr], wt, [4.0 * lam]))[0]
            ks = te & hs
            if ks.any():
                out[ks] = np.maximum(E.lin(m, Pp.apply(Xs[ks])), 0.0)
            kf = te & hf
            if kf.any():
                chk.append(np.maximum(E.lin(m, Pp.apply(Xf[kf])), 0.0) - ranks_preds("R3m", pos, M)[kf])
    return out, float(np.max(np.abs(np.concatenate(chk))))


def stack_weights_by_week(M, cols, splits):
    """post.stack's weights for every (season, week): {(s, w): [[w_true, w_false] per split]}."""
    import post as PO
    out = {}
    k = M.graded & np.isin(M.season, T)
    A_all = np.column_stack(cols)
    for (s, w), _rows in PO.by_week(M):
        past = PO.order(M, k & M.before(s, w))[-6000:]
        ws = []
        for sp in splits:
            side = sp[past]
            pair = []
            for val in (True, False):
                kp = side == val
                pair.append(PO.lad_simplex(A_all[past][kp], M.y[past][kp]) if kp.sum() >= 300
                            else np.full(A_all.shape[1], 1.0 / A_all.shape[1]))
            ws.append(pair)
        out[(s, w)] = ws
    return out


def apply_stack(M, weights, cols, splits):
    A = np.column_stack(cols)
    out = np.full(M.n, np.nan)
    for (s, w), ws in weights.items():
        rows = np.where(M.test(s, w))[0]
        parts = []
        for sp, (wt, wf) in zip(splits, ws):
            parts.append(np.where(sp[rows], A[rows] @ wt, A[rows] @ wf))
        out[rows] = np.mean(parts, 0)
    return out


def midweek():
    """Ranks as a Wednesday build reads them (no refit: the week's member and weights, staler rank inputs)."""
    import train_blend as TB
    res = {}
    for pos in ("TE", "RB"):
        M = C.team_game(D.Mat(pos))
        P, has = shipped(pos, M)
        import feats as F
        Rf, cols = F.load(pos)
        Rm, _ = midweek_ranks(pos, M)
        rm_mid, chk = r3m_scored(pos, M, Rf, cols, Rm)
        has_mid = ~np.isnan(rm_mid)
        free = "E6" if pos == "TE" else "E3"
        if pos == "TE":
            L2, M1 = C.unit_preds("L2", pos, M, C.STORED), C.unit_preds("M1", pos, M, C.STORED)
            r3_mid = (M.champ + L2 + M1 + rm_mid) / 4.0
            ctrl = (M.champ + L2 + M1 + ranks_preds("R3m", pos, M)) / 4.0
        else:
            I = TB.Inputs(pos)
            fam = {s: TB.picks(pos, s) for s in T}
            sp = [I.split(n) for n in TB.SPLITS]
            filled = I.r3_filled()
            r3_mid = np.full(M.n, np.nan)
            ctrl = np.full(M.n, np.nan)
            for s in T:
                k = M.season == s
                cols_fit = [M.champ] + [I.wf(n) for n in fam[s]] + [filled]
                wfile = OUT / f"stackw_RB_{s}.json"
                if wfile.exists():
                    W = {tuple(map(int, kk.split("|"))): [[np.array(a), np.array(b)] for a, b in v]
                         for kk, v in json.loads(wfile.read_text()).items()}
                else:
                    Wall = stack_weights_by_week(M, cols_fit, sp)
                    W = {kk: v for kk, v in Wall.items() if kk[0] == s}
                    wfile.write_text(json.dumps({f"{a}|{b}": [[list(map(float, x)), list(map(float, y))] for x, y in v]
                                                 for (a, b), v in W.items()}))
                mid_fill = np.where(has_mid, rm_mid, filled)
                cols_mid = [M.champ] + [I.wf(n) for n in fam[s]] + [mid_fill]
                r3_mid[k] = apply_stack(M, W, cols_mid, sp)[k]
                ctrl[k] = apply_stack(M, W, cols_fit, sp)[k]
                print("RB stack weights", s, flush=True)
        kk = M.graded & np.isin(M.season, T)
        ctrl_diff = float(np.nanmax(np.abs(ctrl[kk] - P["R3"][kk])))
        _, const = C.shift(M, P["R3"], return_const=True)
        _, const_free = C.shift(M, P[free], return_const=True)
        ship_mid = np.where(has_mid, np.maximum(r3_mid + const, 0.0), np.maximum(P[free] + const_free, 0.0))
        r = {"control: member refit vs stored R3m (max)": chk, "control: R3 rebuilt vs stored (max)": ctrl_diff,
             "ranked share, Wednesday": float(has_mid[kk].mean()), "ranked share, fresh": float(has[kk].mean()),
             "Wednesday ship vs champion": _cmp(M, M.champ, ship_mid),
             f"Wednesday ship vs {free}+s": _cmp(M, P[free + "+s"], ship_mid),
             "Wednesday ship vs fresh ship": _cmp(M, P["ship"], ship_mid)}
        for n in (12, 24):
            m = C.decision_rows(M, [P[free + "+s"], ship_mid], {pos: n})
            r[f"Wednesday top{n}: ship vs {free}+s"] = _cmp(M, P[free + "+s"], ship_mid, m)
        res[pos] = r
        print(pos, json.dumps({k2: (round(v["pct"], 3), round(v["z"], 2)) if isinstance(v, dict) else v
                               for k2, v in r.items()}), flush=True)
    (OUT / "midweek.json").write_text(json.dumps(res, indent=1))
    return res


def offline(season=2026, w0=2, w1=11):
    """The stored (offline) numbers of every graded row of the weeks, for the standard-library replay:
    .cache/blend/offline_<pos>_<season>.json {week: {pid: {...}}}."""
    for pos in ("RB", "WR", "TE"):
        M = D.Mat(pos)
        out = {}
        if pos == "WR":
            e4 = (C.unit_preds("L2", pos, M, C.STORED) + C.unit_preds("M1", pos, M, C.STORED)) / 2.0   # as champcheck
            P = {"champ": M.champ, "ship": C.shift(M, e4), "E4+s": C.shift(M, e4)}
        else:
            P, _ = shipped(pos, M)
            e6 = C.unit_preds("E6", pos, M, C.STORED)
            P["E6+s"] = C.shift(M, e6)
        cm = np.load(C.CC / f"champ_mean_{pos}.npy")
        for w in range(w0, w1 + 1):
            idx = np.where(M.test(season, w))[0]
            out[w] = {str(M.pid[i]): {"y": float(M.y[i]), "team": str(M.team[i]), "champ_mean": float(cm[i]),
                                      **{n: (None if np.isnan(p[i]) else float(p[i])) for n, p in P.items()}}
                      for i in idx}
        (OUT / f"offline_{pos}_{season}.json").write_text(json.dumps(out))
        print(pos, "offline", sum(len(v) for v in out.values()), flush=True)


def later(season=2026, w0=2, w1=10):
    """Next week and later weeks from each build week w through blend_model (recipe "later": WR E4+s, TE and RB
    E6+s; a future week has no weekly rank). Rows as review.py later builds them (week w + 1's store columns from
    next_week_rows on live_replay.next_facts; the champion's legacy columns from week w with w + 1's game; neutral =
    fs_live.neutral on week w's row). Checked against Phase 4's rolling-origin records for the same rows."""
    import blend_model as BM
    import fs_live as L
    import review as RV
    import score as S
    reg = L.registry()
    res = {}
    for pos in ("RB", "WR", "TE"):
        M = D.Mat(pos)
        RV.LEGACY = tuple(M.legacy)
        names = list(M.cols)
        lgi = {c: j for j, c in enumerate(M.legacy)}
        key = {(int(s), int(w), str(p)): i for i, (s, w, p) in enumerate(zip(M.season, M.week, M.pid))}
        cand = RV.LATER_CANDS[pos] + "+s"
        old = {}
        f_old = RV.LATER / f"recs_{pos}.json"
        if f_old.exists():
            for r in json.loads(f_old.read_text()):
                if r["s"] == season:
                    old[(r["w"], r["h"], r["pid"])] = r
        recs = []
        for w in range(w0, w1 + 1):
            fe = OUT / "exports" / f"blend_{pos}_{season}_{w}.json.gz"
            fn = RV.LATER / f"next_{season}_{w}.json.gz"
            if not (fe.exists() and fn.exists()):
                print("skip", pos, w, fe.exists(), fn.exists(), flush=True)
                continue
            model = BM.load(fe, build=(season, w))
            N = json.loads(gzip.decompress(fn.read_bytes()))
            wk = np.where((M.season == season) & (M.week == w))[0]
            wrow = {}
            for i in wk:
                d = RV._row(M, i, names)
                d.update({k: (None if np.isnan(M.L[i, j]) else float(M.L[i, j])) for k, j in lgi.items()})
                d.update(pos=pos, team=str(M.team[i]), opp=str(M.opp[i]))
                wrow[str(M.pid[i])] = d
            oa = {}
            for d in wrow.values():
                if d.get("opp_allowed") is not None:
                    oa.setdefault(d["opp"], d["opp_allowed"])
            nxt = {r["pid"]: r for r in N["rows"][pos]}
            pids = [p for p in nxt if p in wrow]
            rg = [dict(RV.regame(nxt[p], wrow[p], oa.get(nxt[p].get("opp"))), pid=p) for p in pids]
            ne = [dict(L.neutral(wrow[p], N["league"], reg), pid=p) for p in pids]
            s1 = model.score(rg, recipe="later", series=False)
            s0 = model.score(ne, recipe="later", series=False)
            for p in pids:
                team1 = nxt[p].get("team")
                n1, n0 = s1[p], s0[p]
                for h in (1, 2, 3, 4, 5):
                    i = key.get((season, w + h, p))
                    if i is None or w + h > 17 or not M.graded[i] or str(M.team[i]) != team1:
                        continue
                    rec = {"w": w, "h": h, "pid": p, "y": float(M.y[i]), "cl": f"{season}-{w + h}-{M.team[i]}"}
                    for k, a, b in (("champ", n1["members"]["champ"], n0["members"]["champ"]),
                                    ("cand", n1["median"], n0["median"]), ("mean", n1["mean"], n0["mean"])):
                        rec[k] = a if h == 1 else 0.5 * (a + b)
                    o = old.get((w, h, p))
                    if o:
                        rec["old_champ"], rec["old_cand"] = o["champ"], o[cand]
                    recs.append(rec)
        (OUT / f"later_recs_{pos}_{season}.json").write_text(json.dumps(recs))
        r = {"rows": len(recs)}
        both = [x for x in recs if "old_cand" in x]
        r["same as Phase 4's records"] = {
            "rows": len(both), "max_abs_cand": max((abs(x["cand"] - x["old_cand"]) for x in both), default=None),
            "max_abs_champ": max((abs(x["champ"] - x["old_champ"]) for x in both), default=None)}
        for label, hs in (("next week", (1,)), ("weeks w+2..w+5", (2, 3, 4, 5))):
            rs = [x for x in recs if x["h"] in hs]
            if not rs:
                continue
            y = np.array([x["y"] for x in rs])
            ea = np.abs(np.array([x["champ"] for x in rs]) - y)
            eb = np.abs(np.array([x["cand"] for x in rs]) - y)
            g, se = S.cluster_mean(ea - eb, np.array([x["cl"] for x in rs]))
            r[label] = {"n": len(rs), "mae_champ": float(ea.mean()), "mae_cand": float(eb.mean()),
                        "pct": float(100 * g / ea.mean()), "z": float(g / se) if se else None,
                        "bias_cand": float(np.mean(np.array([x["cand"] for x in rs]) - y))}
        res[pos] = r
        print(pos, json.dumps(r), flush=True)
    (OUT / f"later_{season}.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    {"recipes": recipes, "midweek": midweek, "offline": offline, "later": later}[sys.argv[1]]()
