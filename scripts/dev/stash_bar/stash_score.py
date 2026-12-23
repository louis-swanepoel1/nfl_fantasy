"""Scorer for the stash-for-next-week bar (see stash_bar.py and its registration)."""
from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

import bars_score as B        # Stage 7's replay: load, lineup, rows_of, boot, bar_table
import stash_bar as S

ROOT = S.ROOT
CAND = {"RB": "E6+s", "WR": "E4+s", "TE": "E6+s"}
CLAIM = B.CLAIM["skill"]      # $1 = 0.39 points
RNG = np.random.default_rng(11)
NB = 2000
FIELDS = ("s t rid h g net nocost dropcost tgain started played taken bye nowadd pos wait nodrop src byenow "
          "takennext wait2").split()


def load(scratch: Path, later: Path):
    skill, _, prev, cur, _ = B.load(scratch)
    g2s = {}
    with open(ROOT / ".cache" / "db_playerids.csv") as fh:
        for r in csv.DictReader(fh):
            if r["sleeper_id"] not in ("", "NA") and r["gsis_id"] not in ("", "NA"):
                g2s[r["gsis_id"]] = r["sleeper_id"]
    sid = lambda p: g2s.get(str(p), "g:" + str(p))            # noqa: E731
    team, playing = defaultdict(dict), defaultdict(set)
    for pos in CAND:
        z = np.load(scratch.parent / "stage6" / f"cuts_{pos}.npz", allow_pickle=True)
        for s, w, p, tm in zip(z["season"], z["week"], z["pid"], z["team"]):
            team[(int(s), int(w))][sid(p)] = str(tm)
            playing[(int(s), int(w))].add(str(tm))
    proj = defaultdict(dict)                                  # (s, t) -> {sid: {1: v, 2: v}}
    for pos, c in CAND.items():
        tmp = defaultdict(dict)
        for r in json.loads((later / f"recs_{pos}.json").read_text()):
            d = tmp[(r["s"], r["w"], r["pid"])]
            d["n1"] = r[c + "|flat"]
            if r["h"] > 1:
                d["n0"] = 2 * r[c] - r[c + "|flat"]
        for (s, w, p), d in tmp.items():
            n1 = d["n1"]
            proj[(s, w)][sid(p)] = {1: max(n1, 0.0), 2: max(0.5 * (n1 + d["n0"]), 0.0) if "n0" in d else max(n1, 0.0)}
    return skill, prev, cur, team, playing, proj


def number(i, s, t, h, skill, team, playing, proj, incumbent):
    """(value known at t for week t + h, source) or None."""
    pt = skill.get((s, t), {})
    if i in pt:
        if team[(s, t)].get(i) not in playing[(s, t + h)]:
            return None                                       # his team has no game that week: a bye, known at t
        if i in proj.get((s, t), {}):
            return proj[(s, t)][i][h], "rec"
        return pt[i][0], "level"
    if incumbent and i in skill.get((s, t + h), {}):
        return skill[(s, t + h)][i][0], "late"
    return None


def replay(skill, prev, cur, team, playing, proj):
    rows, units = [], []
    for s in B.K.LEAGUE_SEASONS:
        tmax = max((w for (ss, w) in proj if ss == s), default=0)
        for t in range(2, tmax + 1):
            ro, pt = prev.get((s, t)), skill.get((s, t))
            if not ro or not pt:
                continue
            held = set().union(*ro.values())
            nowroster = cur.get((s, t)) or {}
            posof = lambda i, h: (pt.get(i) or skill[(s, t + h)][i])[2]              # noqa: E731
            free_t = [i for i in pt if i not in held]
            for rid, ids in sorted(ro.items()):
                mine_t = B.rows_of(ids, pt)
                V0, _, st0, n0 = B.lineup(mine_t)
                fmin = min((p[0] for p in mine_t if p[3] in st0), default=0.0)
                gt = {}
                for i in free_t:
                    if n0 == 6 and pt[i][0] <= fmin:
                        gt[i] = 0.0
                    else:
                        gt[i] = B.lineup(mine_t + [(pt[i][0], pt[i][1], pt[i][2], i)])[0] - V0
                nowadd = int(any(v >= 0.5 for v in gt.values()))
                taken_by = set().union(*[ps for r2, (ps, _) in nowroster.items() if r2 != rid]) if nowroster else set()
                nxr = cur.get((s, t + 1)) or {}
                next_by = set().union(*[ps for r2, (ps, _) in nxr.items() if r2 != rid]) if nxr else set()
                p1 = {}
                for i in ids:
                    x = number(i, s, t, 1, skill, team, playing, proj, True) if (s, t + 1) in skill else None
                    if x:
                        p1[i] = x[0]
                for h in (1, 2):
                    if t + h > B.last_week(s) or (s, t + h) not in skill:
                        continue
                    projR = []
                    for i in ids:
                        x = number(i, s, t, h, skill, team, playing, proj, True)
                        if x:
                            projR.append((x[0], 0.0, posof(i, h), i))
                    Vp0, _, stp0, np0 = B.lineup(projR)
                    pmin = min((p[0] for p in projR if p[3] in stp0), default=0.0)
                    bye = int(any(team[(s, t)].get(i) not in playing[(s, t + h)] for i in st0))
                    cands = [(i, 0) for i in free_t if gt[i] <= 1e-9]
                    if h == 1:                                # diagnostic: free agents on bye this week
                        ptn = skill[(s, t + 1)]
                        cands += [(i, 1) for i in ptn if i not in pt and i not in held
                                  and team[(s, t + 1)].get(i) not in playing[(s, t)]]
                    n_c = 0
                    for i, byenow in cands:
                        if byenow:
                            x = (skill[(s, t + 1)][i][0], "late")
                        else:
                            x = number(i, s, t, h, skill, team, playing, proj, False)
                        if not x or (np0 == 6 and x[0] <= pmin):
                            continue
                        pos = posof(i, h)
                        Vp1, _, stp1, _ = B.lineup(projR + [(x[0], 0.0, pos, i)])
                        g = Vp1 - Vp0
                        if g <= 1e-9:
                            continue
                        dc = sorted((v, j) for j, v in p1.items() if j not in st0 and j not in stp1)
                        drop = dc[0][1] if dc else None
                        net = nocost = dropcost = tgain = wait = wait2 = 0.0
                        started = played = 0
                        for k in range(t, t + h + 1):
                            pk = skill.get((s, k), {})
                            base = B.rows_of(ids, pk)
                            Ab = B.lineup(base)[1]
                            crow = B.rows_of([i], pk)
                            _, Ac, stc, _ = B.lineup(base + crow)
                            Aw = B.lineup([p for p in base if p[3] != drop] + crow)[1]
                            Ad = B.lineup([p for p in base if p[3] != drop])[1]
                            net += Aw - Ab; nocost += Ac - Ab; dropcost += Ab - Ad
                            if k == t + h:
                                tgain, started, played = Ac - Ab, int(i in stc), int(bool(crow))
                            if k == t + 1 and h == 1 and i not in taken_by and crow:
                                V1b = B.lineup(base)[0]
                                if B.lineup(base + crow)[0] - V1b >= 0.5:
                                    wait = Aw - Ab - CLAIM
                                    wait2 = wait if i not in next_by else 0.0
                        rows.append((s, t, rid, h, g, net - CLAIM, nocost, dropcost, tgain, started, played,
                                     int(i in taken_by), bye, nowadd, "RWT".index(pos[0]), wait, int(drop is None),
                                     ("rec", "level", "late").index(x[1]), byenow, int(i in next_by), wait2))
                        n_c += 1 - byenow
                    units.append((s, t, rid, h, nowadd, bye))
    return np.array(rows, float), np.array(units, float)


# ------------------------------------------------------------------ statistics
def cl_of(a):
    return (a[:, 0] * 100 + a[:, 1]).astype(int)


def hit(a):
    tg, st = a[:, FIELDS.index("tgain")], a[:, FIELDS.index("started")]
    return np.where(st > 0, (tg > 0) + 0.5 * (tg == 0), 0.0)


def curve(a, col="net"):
    g, y, cl = a[:, FIELDS.index("g")], a[:, FIELDS.index(col)] if isinstance(col, str) else col, cl_of(a)
    out = []
    for lo, hi in S.GBINS:
        k = (g >= lo) & (g < hi)
        d = B.ms(y[k], cl[k]); d["bin"] = [lo, hi]
        if k.sum():
            d["hit"] = round(float(hit(a[k]).mean()), 3)
            d["started"] = round(float(a[k][:, FIELDS.index("started")].mean()), 3)
            d["played"] = round(float(a[k][:, FIELDS.index("played")].mean()), 3)
            d["taken"] = round(float(a[k][:, FIELDS.index("taken")].mean()), 3)
            d["proj"] = round(float(g[k].mean()), 2)
        out.append(d)
    return out


def crossing(a, y=None, nb=NB):
    """Line net = a + b g (g clipped at 8); g* = -a / b with bootstrap intervals over season-weeks."""
    if len(a) < 40:
        return None
    g = np.minimum(a[:, FIELDS.index("g")], 8.0)
    y = a[:, FIELDS.index("net")] if y is None else y
    cl = cl_of(a)
    ids, inv = np.unique(cl, return_inverse=True)
    # sufficient statistics per cluster make the bootstrap cheap
    St = np.stack([np.bincount(inv, x, len(ids)) for x in (np.ones(len(g)), g, g * g, y, g * y)], 1)

    def fit(T):
        n, sg, sgg, sy, sgy = T
        den = n * sgg - sg * sg
        b = (n * sgy - sg * sy) / den if den else float("nan")
        return (sy - b * sg) / n, b
    a0, b0 = fit(St.sum(0))
    draws = np.array([fit(St[RNG.integers(0, len(ids), len(ids))].sum(0)) for _ in range(nb)])
    gs = -draws[:, 0] / draws[:, 1]
    gs = np.where(draws[:, 1] > 0, gs, np.inf)               # no upward slope: no crossing
    q = lambda p: float(np.quantile(gs, p))                    # noqa: E731
    star = -a0 / b0 if b0 > 0 else float("inf")
    r = lambda v: None if not math.isfinite(v) else round(v, 2)   # noqa: E731
    bar = None if not math.isfinite(star) else max(0.5, math.ceil(max(star, 0) * 2 - 1e-9) / 2)
    return {"n": int(len(g)), "a": round(float(a0), 3), "a_se": round(float(draws[:, 0].std()), 3),
            "b": round(float(b0), 3), "b_se": round(float(draws[:, 1].std()), 3), "g_star": r(star),
            "ci68": [r(q(0.16)), r(q(0.84))], "ci95": [r(q(0.025)), r(q(0.975))],
            "slope_up": round(float((draws[:, 1] > 0).mean()), 3), "bar": bar}


def best_rows(a):
    """The team-week's best candidate (highest g) for a lead."""
    order = np.lexsort((-a[:, FIELDS.index("g")], a[:, 2], a[:, 1], a[:, 0]))
    a = a[order]
    key = a[:, 0] * 1e6 + a[:, 1] * 1e3 + a[:, 2]
    return a[np.r_[True, key[1:] != key[:-1]]]


def policy(a, units, bars=S.BARS):
    """Best candidate a team-week stashed at g >= bar: net points a team-week against never stashing."""
    b = best_rows(a)
    g, net, cl = b[:, FIELDS.index("g")], b[:, FIELDS.index("net")], cl_of(b)
    out = []
    for bar in bars:
        x = np.where(g >= bar, net, 0.0)
        out.append({"bar": bar, "net": round(float(x.sum() / units), 4), "se": round(B.boot(x, cl) * len(x) / units, 4),
                    "stashes": round(float((g >= bar).sum() / units), 3)})
    return out


def loso(a, units_by_season):
    out, tot, n = {}, [], 0
    for s in sorted(set(a[:, 0].astype(int).tolist())):
        c = crossing(a[a[:, 0] != s], nb=200)
        own = crossing(a[a[:, 0] == s], nb=200)
        bar = c["bar"] if c else None
        b = best_rows(a[a[:, 0] == s])
        if bar is None:
            out[str(s)] = {"bar": None}; continue
        x = np.where(b[:, FIELDS.index("g")] >= bar, b[:, FIELDS.index("net")], 0.0)
        u = units_by_season[s]
        se = B.boot(x, cl_of(b)) * len(x) / u
        out[str(s)] = {"bar_others": bar, "own_g_star": own and own["g_star"], "own_bar": own and own["bar"],
                  "net": round(float(x.sum() / u), 4), "se": round(se, 4), "z": round(float(x.sum() / u / se), 2) if se else 0.0,
                  "stashes": int((b[:, FIELDS.index("g")] >= bar).sum()), "units": int(u)}
        tot.append((x, cl_of(b))); n += u
    if tot:
        x = np.concatenate([t[0] for t in tot]); cl = np.concatenate([t[1] for t in tot])
        se = B.boot(x, cl) * len(x) / n
        out["pooled"] = {"net": round(float(x.sum() / n), 4), "se": round(se, 4), "z": round(float(x.sum() / n / se), 2)}
    return out


def volume(a, units, bars=(0.5, 1, 1.5, 2, 3, 4, 5, 6)):
    out = []
    ukey = lambda u: u[:, 0] * 1e6 + u[:, 1] * 1e3 + u[:, 2]   # noqa: E731
    for bar in bars:
        k = a[a[:, FIELDS.index("g")] >= bar]
        d = {"bar": bar, "n": int(len(k))}
        for name, mask_u, mask_k in (("all", np.ones(len(units), bool), np.ones(len(k), bool)),
                                     ("no_add_now", units[:, 4] == 0, k[:, FIELDS.index("nowadd")] == 0),
                                     ("add_now", units[:, 4] == 1, k[:, FIELDS.index("nowadd")] == 1)):
            nu = int(mask_u.sum())
            kk = k[mask_k]
            cnt = defaultdict(int)
            for v in ukey(kk):
                cnt[v] += 1
            d[name] = {"units": nu, "per_unit": round(len(kk) / max(nu, 1), 3),
                       "with1": round(len(cnt) / max(nu, 1), 3),
                       "with3": round(sum(1 for v in cnt.values() if v >= 3) / max(nu, 1), 3),
                       "with_over3": round(sum(1 for v in cnt.values() if v > 3) / max(nu, 1), 3),
                       "hit": round(float(hit(kk).mean()), 3) if len(kk) else None,
                       "net": B.ms(kk[:, FIELDS.index("net")], cl_of(kk)) if len(kk) else None}
        d["started"] = round(float(k[:, FIELDS.index("started")].mean()), 3) if len(k) else None
        d["played"] = round(float(k[:, FIELDS.index("played")].mean()), 3) if len(k) else None
        d["taken"] = round(float(k[:, FIELDS.index("taken")].mean()), 3) if len(k) else None
        bk = best_rows(k) if len(k) else k
        d["best_hit"] = round(float(hit(bk).mean()), 3) if len(bk) else None
        d["best_net"] = B.ms(bk[:, FIELDS.index("net")], cl_of(bk)) if len(bk) else None
        out.append(d)
    return out


def score(scratch: Path, later: Path):
    data = load(scratch, later)
    rows, units = replay(*data)
    np.save(scratch / "stash_rows.npy", rows); np.save(scratch / "stash_units.npy", units)
    F = FIELDS.index
    main = rows[rows[:, F("byenow")] == 0]
    res = {"fields": FIELDS, "claim": round(CLAIM, 3), "n_rows": int(len(rows))}
    reg = protocol_registry()
    for h in (1, 2):
        a = main[main[:, F("h")] == h]
        u = units[units[:, 3] == h]
        U = len(u)
        ubs = {int(s): int((u[:, 0] == s).sum()) for s in sorted(set(u[:, 0].tolist()))}
        r = {"units": U, "units_by_season": ubs, "candidates": int(len(a)),
             "sources": {n: int((a[:, F("src")] == j).sum()) for j, n in enumerate(("rec", "level"))},
             "nodrop": round(float(a[:, F("nodrop")].mean()), 3),
             "dropcost_mean": B.ms(a[:, F("dropcost")], cl_of(a)),
             "curve": curve(a), "line": crossing(a), "policy": policy(a, U), "loso": loso(a, ubs),
             "per_season": {str(int(s)): crossing(a[a[:, 0] == s], nb=400) for s in sorted(set(a[:, 0].tolist()))},
             "best_curve": curve(best_rows(a)), "best_line": crossing(best_rows(a)),
             "by_reason": {n: {"n": int(k.sum()), "curve": curve(a[k]), "line": crossing(a[k])}
                           for n, k in (("bye", a[:, F("bye")] == 1), ("beats_starter", a[:, F("bye")] == 0))},
             "by_pos": {p: {"curve": curve(a[a[:, F("pos")] == j]), "line": crossing(a[a[:, F("pos")] == j])}
                        for j, p in enumerate(("RB", "WR", "TE"))},
             "rec_only": {"line": crossing(a[a[:, F("src")] == 0]), "curve": curve(a[a[:, F("src")] == 0])},
             "volume": volume(a, u)}
        r["posthoc"] = {"best_by_reason": {n: {"n": int(k.sum()), "curve": curve(best_rows(a)[k]),
                                               "line": crossing(best_rows(a)[k])}
                                           for n, k in (("bye", best_rows(a)[:, F("bye")] == 1),
                                                        ("beats_starter", best_rows(a)[:, F("bye")] == 0))},
                        "best_volume": [{"bar": b, "share": round(float((best_rows(a)[:, F("g")] >= b).sum() / U), 3),
                                         "hit": round(float(hit(best_rows(a)[best_rows(a)[:, F("g")] >= b]).mean()), 3)}
                                        for b in (0.5, 1, 1.5, 2, 3, 4, 6)],
                        "units_no_add_now": int((u[:, 4] == 0).sum()),
                        "units_bye": int((u[:, 5] == 1).sum())}
        # costs
        r["costs"] = {"no_cost": {"line": crossing(a, a[:, F("nocost")]), "curve": curve(a, "nocost")},
                      "claim5": {"line": crossing(a, a[:, F("net")] - 4 * CLAIM)},
                      "drop_only": {"line": crossing(a, a[:, F("net")] + CLAIM)}}
        # a taken candidate = a lost claim
        lost = np.where(a[:, F("taken")] == 1, 0.0, a[:, F("net")])
        r["contested"] = {"taken": round(float(a[:, F("taken")].mean()), 3), "line": crossing(a, lost),
                          "curve": curve(a, lost)}
        if h == 1:
            d = a[:, F("net")] - a[:, F("wait")]
            r["vs_wait"] = {"curve_stash_minus_wait": curve(a, d), "curve_wait": curve(a, "wait"),
                            "line": crossing(a, d), "all": B.ms(d, cl_of(a)),
                            "taken_rows": B.ms(d[a[:, F("taken")] == 1], cl_of(a)[a[:, F("taken")] == 1]),
                            "free_rows": B.ms(d[a[:, F("taken")] == 0], cl_of(a)[a[:, F("taken")] == 0])}
            d2 = a[:, F("net")] - a[:, F("wait2")]
            r["vs_wait"]["posthoc_rival_wins_next_week"] = {
                "taken_by_next_matchup": round(float(a[:, F("takennext")].mean()), 3),
                "curve": curve(a, d2), "all": B.ms(d2, cl_of(a)), "line": crossing(a, d2)}
            bb = best_rows(a)
            r["vs_wait"]["posthoc_best"] = {"curve": curve(bb, bb[:, F("net")] - bb[:, F("wait")]),
                                            "curve_rival": curve(bb, bb[:, F("net")] - bb[:, F("wait2")])}
            bn = rows[(rows[:, F("byenow")] == 1)]
            r["bye_this_week"] = {"n": int(len(bn)), "curve": curve(bn), "line": crossing(bn)}
        res[f"lead{h}"] = r
        reg.record("stash_bar", "line_crossing" if h == 1 else "policy_best",
                   {"lead": h, "line": r["line"], "loso": r["loso"]} if h == 1 else
                   {"lead1": res["lead1"]["policy"], "lead2": r["policy"], "lead2_line": r["line"], "lead2_loso": r["loso"]})
    for v in ("by_reason", "costs", "volume_hit"):
        key = "volume" if v == "volume_hit" else v
        reg.record("stash_bar", v, {f"lead{h}": res[f"lead{h}"][key] for h in (1, 2)})
    reg.record("stash_bar", "claim_lost_when_contested", {f"lead{h}": res[f"lead{h}"]["contested"] for h in (1, 2)})
    reg.record("stash_bar", "vs_wait", res["lead1"]["vs_wait"])
    reg.record("stash_bar", "bye_this_week", res["lead1"]["bye_this_week"])
    bs = main[main[:, F("bye")] == 0]
    res["posthoc_beats_starter_both_leads"] = {"n": int(len(bs)), "curve": curve(bs), "line": crossing(bs),
                                               "from1_5": B.ms(bs[bs[:, F("g")] >= 1.5][:, F("net")], cl_of(bs[bs[:, F("g")] >= 1.5])),
                                               "under1_5": B.ms(bs[bs[:, F("g")] < 1.5][:, F("net")], cl_of(bs[bs[:, F("g")] < 1.5]))}
    (scratch / "stash_bar.json").write_text(json.dumps(res, indent=1))
    print("rows", len(rows), "units", len(units))


class _Dry:
    def record(self, *a, **k):
        pass


def protocol_registry():
    """Results are written to the registry only on `score <scratch> <later> record` (a dry run writes none)."""
    import sys
    return S.protocol.Registry(S.REG) if sys.argv[-1] == "record" else _Dry()
