"""Stage 8 scorer (see keeper_cut.py): replayed p_worth, the keeper value held and the bench spot's worth."""
from __future__ import annotations

import csv
import json
import math
import pickle
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "stage7"))

import keepers as K  # noqa: E402
import keepers_fit as KF  # noqa: E402
import sim_fit as SF  # noqa: E402
import research_rival_demand as R  # noqa: E402

import keeper_cut as C  # noqa: E402

RNG = np.random.default_rng(8)
BOOT = 2000
END = 99
POS = ("QB", "RB", "WR", "TE")
BINS = [(0, .05), (.05, .10), (.10, .15), (.15, .20), (.20, .25), (.25, .30), (.30, .40), (.40, .50), (.50, .60),
        (.60, .80), (.80, 1.01)]
LAST = {2020: 17, 2021: 18, 2022: 18, 2023: 18, 2024: 18, 2025: 18, 2026: 15}


def _offline():
    """Shared cache only: no network, nothing written."""
    def cached(path, name, max_age=0):
        return json.loads((SF.CACHE / f"sim_{name}.json").read_text())

    def no_net(*a, **k):
        raise RuntimeError("offline: " + str(getattr(a[0], "full_url", a[0])))
    SF.sleeper_json = cached
    urllib.request.urlopen = no_net


# ------------------------------------------------------------------ prep: replayed projections
def prep(scratch: Path):
    _offline()
    scoring, players = SF.sim_scoring(), SF.sleeper_players()
    seasons = list(range(2020, 2027))
    KF.SEASONS[:] = seasons
    full = {s: KF.season_table(s, LAST[s], scoring, players) for s in seasons}
    repl = {s: KF.replacement(full[s]) for s in seasons}
    crows = KF.pairs(full, players)
    from own_model import load_draft
    import own_model_eval as E
    ids = {}
    with (KF.CACHE / "db_playerids.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("sleeper_id") not in (None, "", "NA"):
                ids[r["sleeper_id"]] = r.get("gsis_id")
    dg = load_draft(KF.CACHE / "db_playerids.csv")
    draft = {sid: dg[g] for sid, g in ids.items() if g in dg}
    young = KF.young_tables(seasons, scoring, players, LAST)
    hist = E.history_from_cache()
    tppg = KF.team_ppg(KF.CACHE / "games.csv")
    usage = lambda pid, s: K.opportunity_share(hist, ids.get(pid), s)   # noqa: E731
    extra = KF.prospect_extra_inputs(hist, ids)
    prows = KF.prospect_rows(young, players, draft, tppg, usage, extra)
    adopted = [p for p in (K.load_params().get("prospect") or {}) if p in K.PROSPECT_POS]
    from sources import nflverse_team
    cfg = json.loads((ROOT / "config.json").read_text())
    H = R.history(R.Cache(ROOT / ".cache"), str(cfg["league_id"]))
    rostered = defaultdict(set)
    for s, h in H.items():
        for w, mus in h["matchups"].items():
            for m in mus:
                rostered[s] |= {p for p in (m.get("players") or []) if p}
    out = {"proj": {}, "repl": repl, "repl_pred": {}, "fits": {}, "y": {}, "kept": {}}
    for s in C.ORIGINS + [2026]:
        cm, pm = KF.fit_carryover(crows, s), KF.fit_prospect(prows, s)
        out["fits"][s] = {"carry_n": {p: m["n"] for p, m in cm.items()}, "carry_sd": {p: m["sd"] for p, m in cm.items()},
                          "prospect": {p: (m.get("sd") if isinstance(m, dict) else None) for p, m in pm.items()}}
        out["repl_pred"][s] = {p: float(np.mean([repl[x][p] for x in (s - 3, s - 2, s - 1) if x in repl])) for p in POS}
        lg = tppg.get(s) or {}
        avg = sum(lg.values()) / len(lg) if lg else 22.0
        for W in C.DECISION_WEEKS + [END]:
            thru = LAST[s] if W == END else W - 1
            if thru > LAST[s]:
                continue
            tab = KF.season_table(s, thru, scoring, players)
            yt = KF.young_tables([s], scoring, players, {s: thru})[s]
            tg = K.team_games(KF.CACHE / "games.csv", s, thru)
            rows = {}
            for pid in set(tab) | rostered.get(s, set()):
                sp = players.get(pid) or {}
                pos = sp.get("position")
                if pos not in POS:
                    continue
                x = tab.get(pid) or {"ppg": 0.0, "games": 0}
                p, sd = K.project(pos, x["ppg"], x["games"], KF.age_at(players, pid, s + 1), {"carryover": cm})
                model = "carryover"
                yr, ovr = draft.get(pid, (None, None))
                if pos in adopted and pos in pm and yr is not None and s - yr in (0, 1):
                    yx = yt.get(pid) or {}
                    team = nflverse_team(yx.get("team") or sp.get("team"))
                    ex = dict(extra(pid, s, pos))
                    ex.update({"vac": None, "comp": None, "moved": None})     # off-season inputs: the fill, as live
                    f = K.prospect_features(x["ppg"], x["games"], yx.get("last4"), ovr, s == yr,
                                            (lg.get(team, avg) - avg) if team else 0.0, usage(pid, s), ex,
                                            team_games=tg.get(team))
                    pp = K.prospect_project(pos, f, {"prospect": pm})
                    if pp is not None:
                        (p, sd), model = pp, "prospect"
                rows[pid] = (pos, float(p), float(sd), model, x["ppg"], x["games"])
            out["proj"][(s, W)] = rows
        if s + 1 in full:
            out["y"][s] = {pid: x.get("pts14", 0.0) for pid, x in full[s + 1].items()}
    dr = KF.drafts()
    out["picks"] = {s: d["picks"] for s, d in dr.items()}
    out["names"] = {pid: (sp.get("full_name") or pid) for pid, sp in players.items() if pid in set().union(*rostered.values())}
    pickle.dump(out, open(scratch / "prep.pkl", "wb"))
    print("fits", json.dumps(out["fits"], default=str))
    print({k: len(v) for k, v in out["proj"].items()})


# ------------------------------------------------------------------ statistics
def boot_mean(x, cl):
    x = np.asarray(x, float)
    if len(x) < 2:
        return float("nan")
    ids, inv = np.unique(np.asarray(cl), return_inverse=True)
    sx, n = np.bincount(inv, x), np.bincount(inv)
    pick = RNG.integers(0, len(ids), (BOOT, len(ids)))
    return float(np.std(sx[pick].sum(1) / np.maximum(n[pick].sum(1), 1)))


def boot_ratio(num, den, cl, q=(2.5, 97.5)):
    """Ratio of sums with a percentile interval, bootstrap over clusters."""
    ids, inv = np.unique(np.asarray(cl), return_inverse=True)
    a, b = np.bincount(inv, np.asarray(num, float)), np.bincount(inv, np.asarray(den, float))
    pick = RNG.integers(0, len(ids), (BOOT, len(ids)))
    r = a[pick].sum(1) / np.where(np.abs(b[pick].sum(1)) < 1e-9, np.nan, b[pick].sum(1))
    return float(a.sum() / b.sum()) if b.sum() else float("nan"), [float(np.nanpercentile(r, v)) for v in q]


def rnd(x, n=3):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(float(x), n)


def pick_val(rd, params):
    return K.pick_value((rd - 1) * 12 + 6.5, params)[0]


def calib(rows):
    """rows: [(p, worth 0/1, cluster)] -> bins and the slope of worth on p."""
    out = []
    p = np.array([r[0] for r in rows]); w = np.array([r[1] for r in rows], float); cl = np.array([r[2] for r in rows])
    for lo, hi in BINS:
        m = (p >= lo) & (p < hi)
        if m.sum():
            out.append({"bin": f"{int(lo * 100)}-{min(int(hi * 100), 100)}%", "n": int(m.sum()), "clusters": int(len(set(cl[m]))),
                        "mean_p": rnd(p[m].mean()), "worth": rnd(w[m].mean()), "se": rnd(boot_mean(w[m], cl[m]))})
    ids, inv = np.unique(cl, return_inverse=True)
    def slope(ix):
        pp, ww = p[ix], w[ix]
        return float(np.cov(pp, ww)[0, 1] / np.var(pp, ddof=1))
    by = [np.where(inv == i)[0] for i in range(len(ids))]
    bs = []
    for _ in range(300):
        ix = np.concatenate([by[i] for i in RNG.integers(0, len(ids), len(ids))])
        bs.append(slope(ix))
    return {"bins": out, "slope": rnd(slope(np.arange(len(p)))), "slope_se": rnd(np.std(bs)), "n": len(rows),
            "clusters": len(ids), "base": rnd(w.mean()), "mean_p": rnd(p.mean())}


# ------------------------------------------------------------------ the bench spot's worth
def spot_table(skill, prev, cur, s, W, rid, bench_ids, protected, posof):
    """Per bench id, over the weeks W..last he was still on the roster (each week's own roster, so a spot the
    team had already turned over counts 0): realised (A) and projected (V) lineup with him replaced by the
    week's best free RB/WR/TE (a move at MIN_GAIN+, less a claim) less the roster as it was [first]; the one
    free agent chosen at W held instead [H]; and the same less dropping Y, the week's weakest unprotected
    bench RB/WR/TE [next]."""
    import bars_score as B
    last = min(17, LAST[s])
    res = {r: {"A": 0.0, "V": 0.0, "H": 0.0, "nA": 0.0, "nV": 0.0, "moves": 0, "weeks": 0} for r in bench_ids}
    hold = {}
    for w in range(W, last + 1):
        pool, ro = skill.get((s, w)), prev.get((s, w))
        if not pool or not ro or rid not in ro:
            continue
        roster = ro[rid]
        started = (cur.get((s, w)) or {}).get(rid, (set(), set()))[1]
        held = set().union(*ro.values())
        free = [(v, a, p, i) for i, (v, a, p) in pool.items() if i not in held]
        mine = B.rows_of(roster, pool)
        V_b, A_b, _, _ = B.lineup(mine)
        memo = {}

        def stream(r):
            if r not in memo:
                mr = [p for p in mine if p[3] != r]
                V0, A0, st, n = B.lineup(mr)
                fmin = min((p[0] for p in mr if p[3] in st), default=-1.0) if n >= 6 else -1.0
                best = None
                for c in free:
                    if c[0] <= fmin:
                        continue
                    V1, A1, _, _ = B.lineup(mr + [c])
                    if best is None or (V1, c[3]) > (best[0], best[2][3]):
                        best = (V1, A1, c)
                memo[r] = ((best[0] - C.CLAIM, best[1] - C.CLAIM, best[2][3], mr) if best and best[0] - V0 >= C.MIN_GAIN
                           else (V0, A0, None, mr))
            return memo[r]
        for r in bench_ids:
            if r not in roster:
                continue
            x = res[r]
            V1, A1, c, mr = stream(r)
            x["weeks"] += 1; x["A"] += A1 - A_b; x["V"] += V1 - V_b; x["moves"] += c is not None
            if w == W and c is not None:
                hold[r] = c
                x["H"] -= C.CLAIM
            h = hold.get(r)
            x["H"] += (B.lineup(mr + ([(pool[h][0], pool[h][1], pool[h][2], h)] if h in pool else []))[1] if h else B.lineup(mr)[1]) - A_b
            ys = sorted((pool[i][0] if i in pool else 0.0, i) for i in roster if i != r and i not in started
                        and i not in protected and posof.get(i) in ("RB", "WR", "TE"))
            Vy, Ay = stream(ys[0][1])[:2] if ys else (V_b, A_b)
            x["nA"] += A1 - Ay; x["nV"] += V1 - Vy
    return res


def league_rows(scratch: Path):
    import bars_score as B
    P = pickle.load(open(scratch / "prep.pkl", "rb"))
    params = K.load_params()
    skill, _, prev, cur, _ = B.load(scratch)
    cfg = json.loads((ROOT / "config.json").read_text())
    H = R.history(R.Cache(ROOT / ".cache"), str(cfg["league_id"]))
    kept = K.kept_by_season(P["picks"])
    posof = defaultdict(dict)
    for (s, W), d in P["proj"].items():
        for pid, v in d.items():
            posof[s][pid] = v[0]
    rows = []
    for s in C.LEAGUE_ORIGINS + [2026]:
        tx_all = [t for w in H[s]["tx"].values() for t in w]
        for W in C.DECISION_WEEKS:
            if (s, W) not in prev or (s, W) not in P["proj"]:
                continue
            pj = P["proj"][(s, W)]
            tx = [t for t in tx_all if (t.get("leg") or 0) < W]
            for rid, ids in sorted(prev[(s, W)].items()):
                starters = {m["roster_id"]: set(m.get("starters") or []) for m in H[s]["matchups"][W - 1]}[rid]
                team = []
                for pid in sorted(ids):
                    if pid not in pj:
                        continue
                    pos, proj, sd, model, ppg, games = pj[pid]
                    st = K.keep_status(pid, rid, P["picks"][s], tx, s, kept={k: v for k, v in kept.items() if k <= s}, pos=pos)
                    if st.get("round") is None or not st.get("keepable"):
                        team.append({"pid": pid, "pos": pos, "bench": pid not in starters, "keepable": False})
                        continue
                    pv = pick_val(st["round"], params)
                    margin = proj - P["repl_pred"][s][pos] - pv
                    x = {"pid": pid, "pos": pos, "bench": pid not in starters, "keepable": True, "round": st["round"],
                         "p": K.p_worth(margin, sd), "option": K.option_value(margin, sd), "model": model}
                    if s in P["y"]:
                        x["S"] = max(P["y"][s].get(pid, 0.0) - P["repl"][s + 1][pos], 0.0) - pv
                        x["kept"] = pid in kept.get(s + 1, set())
                    team.append(x)
                bench = [x["pid"] for x in team if x["bench"]]
                protected = {x["pid"] for x in team if x["keepable"] and x["p"] >= 0.10}
                tab = spot_table(skill, prev, cur, s, W, rid, bench, protected, posof[s])
                if s in P["y"]:
                    pos_s = sorted((max(x["S"], 0.0), x["pid"]) for x in team if x["keepable"])[::-1]
                    def best2(skip):
                        return sum(v for v, i in [t for t in pos_s if t[1] != skip][:2])
                for x in team:
                    if not x["bench"]:
                        continue
                    t = tab[x["pid"]]
                    row = {"s": s, "W": W, "rid": rid, **x, "weeks": t["weeks"], "c_first": t["A"], "c_hold": t["H"],
                           "moves": t["moves"], "name": P["names"].get(x["pid"]), "proj_edge": t["nV"]}
                    row["binds"] = bool(t["nV"] > x.get("option", 0.0))
                    row["c_next"] = t["nA"] if row["binds"] else 0.0
                    row["c_next_raw"] = t["nA"]
                    if x["keepable"] and "S" in x:
                        row["v_pf"] = best2(None) - best2(x["pid"])
                        row["v_act"] = x["S"] if x["kept"] else 0.0
                    rows.append(row)
    pickle.dump(rows, open(scratch / "league_rows.pkl", "wb"))
    print(len(rows), "bench rows;", sum(1 for r in rows if r["keepable"]), "keepable")


# ------------------------------------------------------------------ score
def general_rows(P, params, weeks):
    """(p, worth, S, cluster, season, W, round, model) for every relevant player at rounds 2-13."""
    out = []
    for (s, W), d in P["proj"].items():
        if W not in weeks or s not in P["y"]:
            continue
        for pid, (pos, proj, sd, model, ppg, games) in d.items():
            if games < 1 or K.carry_ppg(ppg, games) < K.RELEVANT_PPG[pos]:
                continue
            par = max(P["y"][s].get(pid, 0.0) - P["repl"][s + 1][pos], 0.0)
            for rd in range(2, 14):
                pv = pick_val(rd, params)
                out.append((K.p_worth(proj - P["repl_pred"][s][pos] - pv, sd), float(par - pv > 0), par - pv,
                            f"{s}:{pid}", s, W, rd, model))
    return out


def ms(x, cl):
    x = np.asarray(x, float)
    return {"n": int(len(x)), "mean": rnd(x.mean()) if len(x) else None, "se": rnd(boot_mean(x, cl)) if len(x) > 4 else None}


def grid_table(L, vkey, ckey):
    """Net points a team-season against 0.25, policy: hold a bench row iff p >= c, else free the spot."""
    ts = sorted({(r["s"], r["rid"]) for r in L})
    ix = {k: i for i, k in enumerate(ts)}
    nW = len(C.DECISION_WEEKS)
    val = {}
    for c in C.GRID + [1.01]:
        v = np.zeros(len(ts))
        for r in L:
            if ckey == "next":                       # not protected: dropped only where the cut binds
                free = (r["c_next_raw"] if r["binds"] else r[vkey])
            else:
                free = r[ckey]
            v[ix[(r["s"], r["rid"])]] += (r[vkey] if r["p"] >= c else free) / nW
        val[c] = v
    seas = np.array([k[0] for k in ts])
    out = {"cuts": {}}
    for c in C.GRID + [1.01]:
        d = val[c] - val[C.TODAY]
        pick = RNG.integers(0, len(ts), (BOOT, len(ts)))
        out["cuts"]["none" if c > 1 else str(c)] = {
            "net": rnd(d.mean()), "se": rnd(float(np.std(d[pick].mean(1)))),
            **{str(s): rnd(d[seas == s].mean()) for s in sorted(set(seas))}}
    best = lambda m: max(C.GRID, key=lambda c: (val[c][m].sum(), -abs(c - C.TODAY)))   # noqa: E731
    out["pick_all"] = best(np.ones(len(ts), bool))
    out["pick_by_season"] = {str(s): best(seas == s) for s in sorted(set(seas))}
    loo = np.zeros(len(ts)); picks = {}
    for s in sorted(set(seas)):
        c = best(seas != s); picks[str(s)] = c
        loo[seas == s] = (val[c] - val[C.TODAY])[seas == s]
    pick = RNG.integers(0, len(ts), (BOOT, len(ts)))
    out["nested"] = {"picks": picks, "net": rnd(loo.mean()), "se": rnd(float(np.std(loo[pick].mean(1)))),
                     **{str(s): rnd(loo[seas == s].mean()) for s in sorted(set(seas))}}
    c = best(seas < 2025)
    d = (val[c] - val[C.TODAY])[seas == 2025]
    out["walk_forward_2025"] = {"pick": c, "net": rnd(d.mean()), "se": rnd(float(d.std(ddof=1) / math.sqrt(len(d))))}
    return out


def score(scratch: Path):
    P = pickle.load(open(scratch / "prep.pkl", "rb"))
    rows = pickle.load(open(scratch / "league_rows.pkl", "rb"))
    params = K.load_params()
    out = {"fits": P["fits"]}
    # 1. calibration
    G = general_rows(P, params, set(C.DECISION_WEEKS))
    out["calibration"] = {"general_midseason": calib([(g[0], g[1], g[3]) for g in G])}
    for W in C.DECISION_WEEKS:
        out["calibration"][f"general_W{W}"] = calib([(g[0], g[1], g[3]) for g in G if g[5] == W])
    for s in C.ORIGINS:
        c = calib([(g[0], g[1], g[3]) for g in G if g[4] == s])
        out["calibration"][f"general_{s}"] = {k: c[k] for k in ("slope", "slope_se", "base", "mean_p", "n")}
    for m in ("carryover", "prospect"):
        out["calibration"][f"general_{m}"] = calib([(g[0], g[1], g[3]) for g in G if g[7] == m])
    out["calibration"]["general_rounds_7_13"] = calib([(g[0], g[1], g[3]) for g in G if g[6] >= 7])
    GE = general_rows(P, params, {END})
    out["calibration"]["general_end_of_season"] = calib([(g[0], g[1], g[3]) for g in GE])
    L = [r for r in rows if r["keepable"] and r["s"] in C.LEAGUE_ORIGINS]
    out["calibration"]["league_bench"] = calib([(r["p"], float(r["S"] > 0), f"{r['s']}:{r['pid']}") for r in L])
    out["calibration"]["league_bench_kept"] = calib([(r["p"], float(r["kept"]), f"{r['s']}:{r['pid']}") for r in L])
    # 2. the two costs
    mid = lambda r: 0.10 <= r["p"] < 0.50   # noqa: E731
    Lm = [r for r in L if mid(r)]
    out["n"] = {"league_bench_rows": len(L), "league_bench_player_seasons": len({(r["s"], r["pid"]) for r in L}),
                "mid_rows": len(Lm), "mid_player_seasons": len({(r["s"], r["pid"]) for r in Lm}),
                "team_seasons": len({(r["s"], r["rid"]) for r in L})}
    Gm = [g for g in G if 0.10 <= g[0] < 0.50 and g[1] > 0]
    out["G"] = {"general": ms([g[2] for g in Gm], [g[3] for g in Gm]),
                "general_r7_13": ms([g[2] for g in Gm if g[6] >= 7], [g[3] for g in Gm if g[6] >= 7]),
                "league_mid": ms([r["S"] for r in Lm if r["S"] > 0], [f"{r['s']}:{r['pid']}" for r in Lm if r["S"] > 0]),
                "league_rounds": {str(k): v for k, v in sorted(defaultdict(int, {}).items())}}
    rc = defaultdict(int)
    for r in Lm:
        rc[r["round"]] += 1
    out["G"]["league_rounds"] = {str(k): rc[k] for k in sorted(rc)}
    W_ = [r for r in L if r["S"] > 0]
    tcl = lambda rs: [f"{r['s']}:{r['rid']}" for r in rs]   # noqa: E731
    out["m"] = {"all_worth": boot_ratio([r["v_pf"] for r in W_], [max(r["S"], 0) for r in W_], tcl(W_)),
                "mid_worth": boot_ratio([r["v_pf"] for r in Lm if r["S"] > 0], [r["S"] for r in Lm if r["S"] > 0],
                                        tcl([r for r in Lm if r["S"] > 0]))}
    out["k_act"] = {"mid": boot_ratio([r["v_act"] for r in Lm], [r["v_pf"] for r in Lm], tcl(Lm)),
                    "all": boot_ratio([r["v_act"] for r in L], [r["v_pf"] for r in L], tcl(L))}
    bands = [(0, .10), (.10, .15), (.15, .20), (.20, .25), (.25, .30), (.30, .40), (.40, .50), (.50, 1.01)]
    out["league_by_p"] = []
    for lo, hi in bands:
        m = [r for r in L if lo <= r["p"] < hi]
        if m:
            cl = tcl(m)
            out["league_by_p"].append({"p": f"{int(lo*100)}-{min(int(hi*100),100)}%", "rows": len(m),
                                       "player_seasons": len({(r['s'], r['pid']) for r in m}),
                                       "worth": rnd(np.mean([r["S"] > 0 for r in m])), "kept": rnd(np.mean([r["kept"] for r in m])),
                                       **{k: ms([r[k] for r in m], cl) for k in ("v_pf", "v_act", "c_first", "c_hold", "c_next", "option")},
                                       "binds": rnd(np.mean([r["binds"] for r in m]))})
    spot = {}
    for name, rs in (("mid_2023_25", Lm), ("all_bench_2023_25", [r for r in rows if r["s"] in C.LEAGUE_ORIGINS]),
                     ("all_bench_2026", [r for r in rows if r["s"] == 2026]),
                     ("mid_2026", [r for r in rows if r["s"] == 2026 and r["keepable"] and mid(r)])):
        spot[name] = {"pooled": {k: ms([r[k] for r in rs], tcl(rs)) for k in ("c_first", "c_hold", "c_next", "weeks")},
                      **{f"W{W}": {k: ms([r[k] for r in rs if r["W"] == W], tcl([r for r in rs if r["W"] == W]))
                                   for k in ("c_first", "c_hold", "c_next")} for W in C.DECISION_WEEKS}}
    out["spot"] = spot
    # 3. cut* = C_spot / C_keeper
    gs = np.array([g[2] for g in Gm]); gid, ginv = np.unique([g[3] for g in Gm], return_inverse=True)
    gsum, gn = np.bincount(ginv, gs), np.bincount(ginv)
    worth = [r for r in Lm if r["S"] > 0]
    def cut_star(rs, ckey, bound):
        tids = sorted({(r["s"], r["rid"]) for r in L}); ti = {k: i for i, k in enumerate(tids)}
        def agg(rr, f):
            a = np.zeros(len(tids)); n = np.zeros(len(tids))
            for r in rr:
                a[ti[(r["s"], r["rid"])]] += f(r); n[ti[(r["s"], r["rid"])]] += 1
            return a, n
        ca, cn = agg(rs, lambda r: r[ckey])
        ma, _ = agg(worth, lambda r: r["v_pf"]); md, _ = agg(worth, lambda r: r["S"])
        ka, _ = agg(Lm, lambda r: r["v_act"]); kd, _ = agg(Lm, lambda r: r["v_pf"])
        def one(ti_, gi_):
            cs = ca[ti_].sum() / max(cn[ti_].sum(), 1)
            ck = gsum[gi_].sum() / gn[gi_].sum() * ma[ti_].sum() / max(md[ti_].sum(), 1e-9)
            if bound == "act":
                ck *= ka[ti_].sum() / max(kd[ti_].sum(), 1e-9)
            return cs, ck, (min(max(cs / ck, 0.0), 1.0) if ck > 0 else 1.0)
        cs, ck, c0 = one(np.arange(len(tids)), np.arange(len(gid)))
        bs = [one(RNG.integers(0, len(tids), len(tids)), RNG.integers(0, len(gid), len(gid)))[2] for _ in range(BOOT)]
        return {"c_spot": rnd(cs), "c_keeper": rnd(ck), "cut": rnd(c0), "lo": rnd(np.percentile(bs, 2.5)),
                "hi": rnd(np.percentile(bs, 97.5)), "lo68": rnd(np.percentile(bs, 16)), "hi68": rnd(np.percentile(bs, 84))}
    out["cut_star"] = {}
    for ckey in ("c_first", "c_hold", "c_next"):
        for bound in ("pf", "act"):
            out["cut_star"][f"{ckey}|{bound}|pooled"] = cut_star(Lm, ckey, bound)
            for W in C.DECISION_WEEKS:
                out["cut_star"][f"{ckey}|{bound}|W{W}"] = cut_star([r for r in Lm if r["W"] == W], ckey, bound)
    # 4. the grid on league bench rows
    out["grid"] = {f"{v}|{c}": grid_table(L, v, c) for v in ("v_pf", "v_act") for c in ("c_first", "c_hold", "next")}
    # 5. diagnostics: redundancy, actual drops
    hi = [r for r in rows if r["keepable"] and r["p"] >= C.TODAY]
    cf = float(np.mean([r["c_first"] for r in hi])) if hi else 0.0
    out["redundancy"] = {"rows_at_cut": len(hi), "binds": rnd(np.mean([r["binds"] for r in hi])),
                         "option_under_mean_c_first": rnd(np.mean([r["option"] < cf for r in hi])), "mean_c_first": rnd(cf),
                         "option_under_own_c_first": rnd(np.mean([r["option"] < r["c_first"] for r in hi])),
                         "binding_rows": [(r["s"], r["W"], r["name"], rnd(r["p"], 2), rnd(r["option"], 1), rnd(r["proj_edge"], 1),
                                           rnd(r.get("S"), 1) if r.get("S") is not None else None) for r in hi if r["binds"]]}
    cfg = json.loads((ROOT / "config.json").read_text())
    H = R.history(R.Cache(ROOT / ".cache"), str(cfg["league_id"]))
    kept = K.kept_by_season(P["picks"])
    drops, seen = [], set()
    for s in C.LEAGUE_ORIGINS:
        tx_all = sorted((t for w in H[s]["tx"].values() for t in w if t.get("status") == "complete"),
                        key=lambda t: (t.get("leg") or 0, t.get("status_updated") or 0))
        for t in tx_all:
            if t.get("type") not in ("waiver", "free_agent"):
                continue
            for pid, rid in (t.get("drops") or {}).items():
                leg = t.get("leg") or 1
                W = max([w for w in C.DECISION_WEEKS if w <= leg] or [C.DECISION_WEEKS[0]])
                pj = P["proj"][(s, W)].get(pid)
                if not pj or (s, pid) in seen:
                    continue
                st = K.keep_status(pid, rid, P["picks"][s], [x for x in tx_all if (x.get("leg") or 0) < leg or x is t and False],
                                   s, kept={k: v for k, v in kept.items() if k <= s}, pos=pj[0])
                if st.get("round") is None or not st.get("keepable"):
                    continue
                seen.add((s, pid))
                pv = pick_val(st["round"], params)
                drops.append({"s": s, "leg": leg, "name": P["names"].get(pid, pid), "pos": pj[0], "round": st["round"],
                              "p": K.p_worth(pj[1] - P["repl_pred"][s][pj[0]] - pv, pj[2]),
                              "S": max(P["y"][s].get(pid, 0.0) - P["repl"][s + 1][pj[0]], 0.0) - pv,
                              "kept": pid in kept.get(s + 1, set())})
    out["drops"] = {"n": len(drops), "by_cut": {}}
    for c in [0.0] + C.GRID:
        d = [x for x in drops if x["p"] >= c]
        out["drops"]["by_cut"][str(c)] = {"n": len(d), "worth": sum(x["S"] > 0 for x in d), "kept": sum(x["kept"] for x in d),
                                          "value_lost": rnd(sum(max(x["S"], 0) for x in d), 1)}
    out["drops"]["at_10_plus"] = [(x["s"], x["leg"], x["name"], x["pos"], x["round"], rnd(x["p"], 2), rnd(x["S"], 1), x["kept"])
                                  for x in sorted(drops, key=lambda x: -x["p"]) if x["p"] >= 0.10]
    (scratch / "stage8.json").write_text(json.dumps(out, indent=1, default=str))
    # compact print
    for k in ("general_midseason", "general_end_of_season", "league_bench"):
        c = out["calibration"][k]
        print(k, "n", c["n"], "clusters", c["clusters"], "slope", c["slope"], "+/-", c["slope_se"], "base", c["base"], "mean p", c["mean_p"])
        for b in c["bins"]:
            print("  ", b["bin"], b["n"], b["clusters"], b["mean_p"], b["worth"], b["se"])
    for k, c in out["calibration"].items():
        if k not in ("general_midseason", "general_end_of_season", "league_bench"):
            print(k, c["slope"], c["slope_se"], c["base"], c["mean_p"], [(b["bin"], b["worth"], b["se"]) for b in c.get("bins", []) if b["bin"] in ("10-15%", "15-20%", "20-25%", "25-30%", "30-40%", "40-50%")])
    for k in ("n", "G", "m", "k_act", "spot"):
        print(k, json.dumps(out[k]))
    for b in out["league_by_p"]:
        print(json.dumps(b))
    for k, v in out["cut_star"].items():
        print(k, v)
    for k, v in out["grid"].items():
        print(k, json.dumps(v))
    print(json.dumps(out["redundancy"])); print(json.dumps(out["drops"]))




def record(scratch: Path):
    import protocol
    o = json.loads((scratch / "stage8.json").read_text())
    r = protocol.Registry(C.REG)
    cal = o["calibration"]
    r.record("possible_p", "cost_ratio_cut", {
        "verdict": "confirmed: 0.25 inside the interval of cut* under both keeper bounds on the stream reading; grid level",
        "calibration_midseason": {k: cal["general_midseason"][k] for k in ("slope", "slope_se", "n", "clusters", "bins")},
        "calibration_league_bench": {k: cal["league_bench"][k] for k in ("slope", "slope_se", "n", "clusters")},
        "n": o["n"], "G": o["G"], "m": o["m"], "k_act": o["k_act"], "spot_mid": o["spot"]["mid_2023_25"],
        "spot_mid_2026": o["spot"]["mid_2026"]["pooled"], "cut_star": o["cut_star"], "grid": o["grid"]})
    r.record("possible_p", "actual_drops", o["drops"])
    r.record("possible_p", "redundancy", o["redundancy"])
    r.record("possible_p", "end_of_season_calibration", cal["general_end_of_season"])
    r.record("possible_p", "next_drop", {"spot": {k: v["c_next"] for k, v in o["spot"]["mid_2023_25"].items()},
                                         "cut_star": {k: v for k, v in o["cut_star"].items() if k.startswith("c_next")},
                                         "grid": {k: v for k, v in o["grid"].items() if k.endswith("next")}})
    print("recorded", C.REG)


if __name__ == "__main__":
    getattr(sys.modules[__name__], sys.argv[1])(Path(sys.argv[2]))
