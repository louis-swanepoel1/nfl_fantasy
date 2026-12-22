"""Stage 5 scorer (see bars.py): curves of realised against projected K/DEF edge, the bars, the cap's history."""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import research_rival_demand as R  # noqa: E402
from sources import nflverse_team  # noqa: E402

import bars as K  # noqa: E402

RNG = np.random.default_rng(5)
BOOT = 2000


def load(scratch: Path):
    rows = json.loads((scratch / "kdef_rows.json").read_text())
    by = defaultdict(dict)                       # (s, w, pos) -> {entity: row}
    for r in rows:
        ent = r["team"] if r["pos"] == "DEF" else r["id"]
        if ent:
            by[(r["s"], r["w"], r["pos"])][ent] = r
    return by


def last_week(s):
    return K.LAST_2026 if s == 2026 else 17


def ros_tables(by):
    """Stand-ins for a rest-of-season number, and the points a week actually scored over the weeks left."""
    pit, upper, real = {}, {}, {}
    played_teams = {(s, w): {t for t, r in d.items() if r["played"]} for (s, w, p), d in by.items() if p == "DEF"}
    for pos in K.POS:
        for s in K.SEASONS:
            ents = {e for w in range(1, 19) for e in by.get((s, w, pos), {})}
            for e in ents:
                team = None
                for w in range(1, last_week(s) + 1):
                    r = by.get((s, w, pos), {}).get(e)
                    if r:
                        team = r["team"]
                    past = [by[(s, v, pos)][e]["pred"] for v in range(max(1, w - 3), w + 1)
                            if e in by.get((s, v, pos), {}) and by[(s, v, pos)][e]["pred"] is not None]
                    fut_p, fut_a = [], []
                    for v in range(w + 1, last_week(s) + 1):
                        q = by.get((s, v, pos), {}).get(e)
                        if q and q["pred"] is not None:
                            fut_p.append(q["pred"])
                        if q and q["played"] and q["actual"] is not None:
                            fut_a.append(q["actual"])
                        elif team in played_teams.get((s, v), ()):
                            fut_a.append(0.0)            # his team played and he did not
                    key = (s, w, pos, e)
                    if past:
                        pit[key] = float(np.mean(past))
                    if fut_p:
                        upper[key] = float(np.mean(fut_p))
                    if len(fut_a) >= 2:
                        real[key] = (float(np.mean(fut_a)), len(fut_a))
    return pit, upper, real


def league_rosters():
    """{(season, week): {roster_id: set of entities}} from the week before's matchup (K by id, DEF by nflverse team)."""
    c = R.Cache(ROOT / ".cache")
    cfg = json.loads((ROOT / "config.json").read_text())
    H = R.history(c, str(cfg["league_id"]))
    out = {}
    for s, h in H.items():
        for w, mus in h["matchups"].items():
            out[(s, w + 1)] = {m["roster_id"]: {(nflverse_team(p) if p.isalpha() else p) for p in (m.get("players") or [])}
                               for m in mus}
    return out, H


def synthetic_rosters(by):
    """No league needed: the 12 with the most points a game to date count as rostered, one a 'team'."""
    out = {}
    for pos in K.POS:
        for s in K.SEASONS:
            tot = defaultdict(list)
            for w in range(1, last_week(s) + 1):
                if w >= 2:
                    top = sorted(tot, key=lambda e: (-np.mean(tot[e]), e))[:12]
                    out[(s, w, pos)] = {i + 1: {e} for i, e in enumerate(top)}
                for e, r in by.get((s, w, pos), {}).items():
                    if r["played"] and r["actual"] is not None:
                        tot[e].append(r["actual"])
    return out


def moves(by, rosters, value, realised, pos, seasons, synthetic=False):
    """One row per team-week: (season, week, edge, realised) for the best free candidate against the incumbent."""
    out = []
    for s in seasons:
        for w in range(2, last_week(s) + 1):
            ro = rosters.get((s, w, pos) if synthetic else (s, w))
            pool = by.get((s, w, pos), {})
            if not ro or not pool:
                continue
            held = set().union(*ro.values())
            v = {e: value(s, w, pos, e) for e in pool}
            a = {e: realised(s, w, pos, e) for e in pool}
            free = [e for e in pool if e not in held and v[e] is not None and a[e] is not None]
            if not free:
                continue
            cand = max(free, key=lambda e: (v[e], e))
            for rid, ents in sorted(ro.items()):
                mine = [e for e in ents if e in pool and v[e] is not None and a[e] is not None]
                if not mine:
                    continue                       # a hole (bye, no kicker): a need, not a bar question
                inc = max(mine, key=lambda e: (v[e], e))
                out.append((s, w, v[cand] - v[inc], a[cand] - a[inc], realised.weeks(s, w, pos, cand)))
    return np.array(out, float).reshape(-1, 5)


def boot_mean(x, cl):
    ids = np.unique(cl)
    idx = [np.where(cl == i)[0] for i in ids]
    sums = np.array([x[i].sum() for i in idx]); ns = np.array([len(i) for i in idx])
    pick = RNG.integers(0, len(ids), (BOOT, len(ids)))
    return float(np.std(sums[pick].sum(1) / np.maximum(ns[pick].sum(1), 1)))


def curve(m):
    cl = m[:, 0] * 100 + m[:, 1]
    bins = []
    for lo, hi in K.BINS:
        k = (m[:, 2] >= lo) & (m[:, 2] < hi)
        if k.sum() < 5:
            bins.append({"bin": [lo, hi], "n": int(k.sum())})
            continue
        bins.append({"bin": [lo, hi], "n": int(k.sum()), "edge": round(float(m[k, 2].mean()), 2),
                     "realised": round(float(m[k, 3].mean()), 2), "se": round(boot_mean(m[k, 3], cl[k]), 2),
                     "won": round(float((m[k, 3] > 0).mean()), 3), "tied": round(float((m[k, 3] == 0).mean()), 3)})
    k = m[:, 2] >= 0
    line = None
    if k.sum() >= 30:
        x, y, c = m[k, 2], m[k, 3], cl[k]
        b, a = np.polyfit(x, y, 1)
        ids = np.unique(c); idx = [np.where(c == i)[0] for i in ids]
        bs = []
        for _ in range(500):
            j = np.concatenate([idx[i] for i in RNG.integers(0, len(ids), len(ids))])
            bs.append(np.polyfit(x[j], y[j], 1))
        bs = np.array(bs)
        line = {"a": round(float(a), 2), "b": round(float(b), 2), "a_se": round(float(bs[:, 1].std()), 2),
                "b_se": round(float(bs[:, 0].std()), 2), "n": int(k.sum())}
    return {"n": len(m), "share_edge_pos": round(float((m[:, 2] > 0).mean()), 3), "bins": bins, "line": line}


def net(m, bar, cost, per_week):
    """Net points a team-week from making every move at or over the bar. per_week: the edge is a week's, the
    move lasts the weeks left, the claim's cost is paid once."""
    k = m[:, 2] >= bar
    g = (m[:, 3] * m[:, 4] - cost) if per_week else (m[:, 3] - cost)
    return np.where(k, g, 0.0)


def best_bar(m, cost, per_week):
    tot = [net(m, b, cost, per_week).sum() for b in K.BARS]
    return K.BARS[int(np.argmax(tot))]             # ties: the smaller bar


def bars(m, seasons, today, costs, per_week):
    cl = m[:, 0] * 100 + m[:, 1]
    out = {}
    for name, cost in costs.items():
        t = net(m, today, cost, per_week)
        grid = []
        for b in K.BARS:
            d = net(m, b, cost, per_week) - t
            grid.append({"bar": b, "moves": round(float((m[:, 2] >= b).mean()), 3),
                         "net": round(float(net(m, b, cost, per_week).mean()), 3),
                         "vs_today": round(float(d.mean()), 3), "se": round(boot_mean(d, cl), 3)})
        full = best_bar(m, cost, per_week)
        loso, wf, d_all = {}, {}, np.zeros(len(m))
        for S in seasons:
            te = m[:, 0] == S
            if not te.any() or te.all():
                continue
            pick = best_bar(m[~te], cost, per_week)
            d = net(m[te], pick, cost, per_week) - t[te]
            d_all[te] = d
            se = boot_mean(d, cl[te])
            loso[S] = {"pick": pick, "vs_today": round(float(d.mean()), 3), "se": round(se, 3),
                       "z": round(float(d.mean() / se), 1) if se > 0 else 0.0}
            if (m[:, 0] < S).any():
                wf[S] = best_bar(m[m[:, 0] < S], cost, per_week)
        se = boot_mean(d_all, cl)
        out[name] = {"cost": round(cost, 2), "best_full": full, "grid": grid, "loso": loso, "walk_forward_picks": wf,
                     "nested_vs_today": round(float(d_all.mean()), 3), "nested_se": round(se, 3),
                     "nested_z": round(float(d_all.mean() / se), 1) if se > 0 else 0.0,
                     "by_season_best": {S: best_bar(m[m[:, 0] == S], cost, per_week) for S in seasons
                                        if (m[:, 0] == S).any()}}
    return out


def cap_history(H):
    sps = json.loads((ROOT / ".cache" / "sleeper_players.json").read_text())
    rows, left_at = [], []
    for s, h in sorted(H.items()):
        budget = (h["league"].get("settings") or {}).get("waiver_budget") or 250
        spent = defaultdict(float)
        tx = sorted((t for w in h["tx"].values() for t in w), key=lambda t: t.get("status_updated") or 0)
        for t in tx:
            if t.get("type") == "waiver" and t.get("adds"):
                pid = next(iter(t["adds"]))
                pos = R.pos_of(pid, sps)
                rid = t["roster_ids"][0]
                bid = (t.get("settings") or {}).get("waiver_bid") or 0
                left = budget - spent[rid]
                left_at.append((s, t.get("leg"), left))
                if pos in K.POS and left > 0:
                    rows.append({"s": s, "pos": pos, "bid": bid, "left": left, "share": bid / left,
                                 "won": t.get("status") == "complete"})
            R._spend(t, spent)
    out = {}
    for pos in K.POS + ("ALL",):
        r = [x for x in rows if pos == "ALL" or x["pos"] == pos]
        sh = np.array([x["share"] for x in r])
        out[pos] = {"claims": len(r), "won": sum(x["won"] for x in r),
                    "median_bid": float(np.median([x["bid"] for x in r])), "max_bid": max(x["bid"] for x in r),
                    "share_p50": round(float(np.median(sh)), 3), "share_p90": round(float(np.quantile(sh, .9)), 3),
                    "share_p99": round(float(np.quantile(sh, .99)), 3), "share_max": round(float(sh.max()), 3),
                    **{f"at_{int(c * 100)}": int((sh >= c).sum()) for c in (0.1, 0.2, 0.3, 0.4, 0.5)},
                    "over_40": [x for x in r if x["share"] >= 0.4][:12]}
    left = np.array([x[2] for x in left_at])
    out["faab_left_at_any_claim"] = {"n": len(left), "under_25": round(float((left < 25).mean()), 3),
                                     "under_13": round(float((left < 12.5).mean()), 3),
                                     "median": float(np.median(left))}
    return out


def score(scratch: Path):
    by = load(scratch)
    pit, upper, real = ros_tables(by)
    ro_l, H = league_rosters()
    ro_s = synthetic_rosters(by)

    def v_week(s, w, pos, e):
        return by[(s, w, pos)][e]["pred"]

    def a_week(s, w, pos, e):
        r = by[(s, w, pos)][e]
        return r["actual"] if r["played"] else None
    a_week.weeks = lambda s, w, pos, e: 1.0

    def a_ros(s, w, pos, e):
        x = real.get((s, w, pos, e))
        return x[0] if x else None
    a_ros.weeks = lambda s, w, pos, e: real[(s, w, pos, e)][1]

    def v_pit(s, w, pos, e):
        return pit.get((s, w, pos, e))

    def v_up(s, w, pos, e):
        return upper.get((s, w, pos, e))

    res = {"dollars_per_point": round(K.DOLLARS_PER_POINT, 2), "stream": {}, "pivot": {}}
    for pos in K.POS:
        faab = K.CLAIM_DOLLARS[pos] / K.DOLLARS_PER_POINT
        costs = {"none": 0.0, "move_bar": K.MOVE_MIN, "faab": faab}
        for name, ro, seasons, syn in (("league", ro_l, K.LEAGUE_SEASONS, False), ("synthetic", ro_s, K.SEASONS, True)):
            m = moves(by, ro, v_week, a_week, pos, seasons, syn)
            res["stream"][f"{pos}_{name}"] = {
                "curve": curve(m), "bars": bars(m, seasons, K.TODAY["stream"], costs, False),
                "slope_by_season": {S: curve(m[m[:, 0] == S])["line"] for S in seasons if (m[:, 0] == S).sum() > 60}}
            for tag, val in (("pit", v_pit), ("upper", v_up)):
                m = moves(by, ro, val, a_ros, pos, seasons, syn)
                res["pivot"][f"{pos}_{name}_{tag}"] = {
                    "curve": curve(m), "bars": bars(m, seasons, K.TODAY["pivot"], costs, True),
                    "weeks_left_mean": round(float(m[:, 4].mean()), 1)}
    res["cap"] = cap_history(H)
    (scratch / "stage5.json").write_text(json.dumps(res, indent=1, default=str))
    show(res)


def show(res):
    for kind in ("stream", "pivot"):
        for key, d in res[kind].items():
            c = d["curve"]
            print(f"\n== {kind} {key}: n {c['n']}, edge>0 {c['share_edge_pos']}, line {c['line']}")
            for b in c["bins"]:
                print("  ", b)
            for name, x in d["bars"].items():
                g = " ".join(f"{r['bar']}:{r['vs_today']:+.2f}±{r['se']:.2f}" for r in x["grid"] if r["bar"] in (0, .5, .75, 1, 1.5, 2, 2.5, 3, 4))
                print(f"  cost {name} {x['cost']}: best {x['best_full']} by season {x['by_season_best']} loso "
                      f"{ {S: (v['pick'], v['vs_today'], v['z']) for S, v in x['loso'].items()} } wf {x['walk_forward_picks']} "
                      f"nested {x['nested_vs_today']}±{x['nested_se']} z {x['nested_z']}\n     {g}")
            if "slope_by_season" in d:
                print("  slopes", {S: (l or {}).get("b") for S, l in d["slope_by_season"].items()})
    print(json.dumps(res["cap"], indent=1, default=str))


def extras(scratch: Path):
    """Plain summaries for the report: what moves at or over today's bars delivered, and the line's crossing."""
    by = load(scratch)
    ro_l, _ = league_rosters()
    ro_s = synthetic_rosters(by)

    def v(s, w, pos, e):
        return by[(s, w, pos)][e]["pred"]

    def a(s, w, pos, e):
        r = by[(s, w, pos)][e]
        return r["actual"] if r["played"] else None
    a.weeks = lambda *k: 1.0
    out = {}
    for pos in K.POS:
        for name, ro, seasons, syn in (("league", ro_l, K.LEAGUE_SEASONS, False), ("synthetic", ro_s, K.SEASONS, True)):
            m = moves(by, ro, v, a, pos, seasons, syn)
            cl = m[:, 0] * 100 + m[:, 1]
            d = {}
            for lab, k in (("under_1", (m[:, 2] >= 0) & (m[:, 2] < 1)), ("1_to_1.5", (m[:, 2] >= 1) & (m[:, 2] < 1.5)),
                           ("1.5_up", m[:, 2] >= 1.5), ("1.5_to_2.5", (m[:, 2] >= 1.5) & (m[:, 2] < 2.5)),
                           ("2.5_up", m[:, 2] >= 2.5)):
                d[lab] = {"n": int(k.sum()), "share": round(float(k.mean()), 3),
                          "realised": round(float(m[k, 3].mean()), 2), "se": round(boot_mean(m[k, 3], cl[k]), 2),
                          "won": round(float((m[k, 3] > 0).mean()), 3)}
            d["by_season_1.5_up"] = {int(S): [int(((m[:, 0] == S) & (m[:, 2] >= 1.5)).sum()),
                                              round(float(m[(m[:, 0] == S) & (m[:, 2] >= 1.5), 3].mean()), 2)]
                                     for S in seasons if ((m[:, 0] == S) & (m[:, 2] >= 1.5)).sum()}
            out[f"{pos}_{name}"] = d
    (scratch / "extras.json").write_text(json.dumps(out, indent=1))
    for k, d in out.items():
        print(k, json.dumps(d))


def record(scratch: Path):
    import protocol
    res = json.loads((scratch / "stage5.json").read_text())
    r = protocol.Registry(K.REG)

    def nest(d):
        x = d["bars"]["move_bar"]
        return {"best_full": x["best_full"], "loso_picks": {S: v["pick"] for S, v in x["loso"].items()},
                "nested_vs_today": x["nested_vs_today"], "se": x["nested_se"], "z": x["nested_z"],
                "line": d["curve"]["line"]}
    r.record(K.IDEA, "stream_bar", {k: nest(d) for k, d in res["stream"].items()})
    r.record(K.IDEA + "_switch", "pivot_bar", {k: nest(d) for k, d in res["pivot"].items()})
    r.record(K.IDEA, "share_cap", {k: {a: b for a, b in v.items() if a != "over_40"} for k, v in res["cap"].items()})
    r.record(K.IDEA, "curve", {k: {n: [[g["bar"], g["vs_today"], g["se"]] for g in x["grid"]]
                                   for n, x in d["bars"].items()} for k, d in res["stream"].items()})
    r.record(K.IDEA, "slope_by_season", {k: {S: (l or {}).get("b") for S, l in d["slope_by_season"].items()}
                                         for k, d in res["stream"].items()})
    print("recorded")
