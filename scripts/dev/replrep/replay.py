"""The drop-cost floor's season replay: the scores (see reg.py). numpy; research only.

    python scripts/dev/replrep/replay.py --cache <.cache> --pad <scratchpad> --out <scratch dir> [--record]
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

import protocol  # noqa: E402
import score as AB  # noqa: E402  (the add bar's replay: loader, World, lineup, ladder, bootstrap)

import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("replrep_register", Path(__file__).resolve().parent / "reg.py")
G = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(G)

SEASONS = AB.SEASONS
NEED = AB.NEED
DPP = G.PTS_PER_DOLLAR
ALL = [0] + G.RANKS                                   # 0: no floor (the add bar's replay), a reference
wt, last_week, lineup, mse = AB.wt, AB.last_week, AB.lineup, AB.mse


def kth(vals, k):
    vals = sorted((v for v in vals if v > 0), reverse=True)
    return vals[min(k, len(vals)) - 1] if vals else 0.0


class World(AB.World):
    def __init__(self, *a):
        super().__init__(*a)
        self._evf = {}

    def evaluate_f(self, s, w, roster, others, rank, guard=True, excl=False):
        """(drop, rows at the bar) under the floor at `rank` (0: none). excl (a diagnostic registered after the
        first scores): a candidate is left out of his own floor, so each row carries its own drop."""
        key = (s, w, roster, others if isinstance(others, frozenset) else frozenset(others), rank, guard, excl)
        if key in self._evf:
            return self._evf[key]
        kn = self.known[(s, w)]
        weeks = list(range(w, last_week(s) + 1))
        mine = [i for i in roster if i in kn]
        free = [(c, e) for c, e in kn.items() if c not in roster and c not in others]

        def val(e, k):
            return e[0] if k == w else (e[1] if e[2] in self.plays[(s, k)] else 0.0)
        P = {k: {i: (val(kn[i], k), 0.0, kn[i][3], i) for i in mine} for k in weeks}
        baseU = {k: lineup(list(P[k].values())) for k in weeks[:2]}
        kept = self.kept.get(s + 1, set()) if guard else set()
        pool = {pos: {k: sorted(((val(e, k), c) for c, e in free if e[3] == pos and val(e, k) > 0), reverse=True)[:rank + 1]
                      for k in weeks} for pos in NEED} if rank else {}

        def setup(skip=None):
            ph = {}
            for k in weeks:
                ph[k] = []
                for pos in (NEED if rank else ()):
                    vs = [v for v, c in pool[pos][k] if c != skip]
                    if vs:
                        f = vs[min(rank, len(vs)) - 1]
                        ph[k] += [(f, 0.0, pos, f"~{pos}{j}") for j in range(NEED[pos] + 2)]
            baseF = {k: lineup(list(P[k].values()) + ph[k]) for k in weeks}
            best = None
            for i in sorted(mine):
                if i in kept:
                    continue
                cost = sum(wt(k) * (baseF[k][0] - lineup([p for j, p in P[k].items() if j != i] + ph[k])[0])
                           for k in weeks if i in baseF[k][2])
                t = (round(cost, 6), kn[i][1], i)
                if best is None or t < best:
                    best = t
            if best is None:
                return None
            d = best[2]
            Rd = {k: [p for j, p in P[k].items() if j != d] for k in weeks}
            Ld, thr = {}, {}
            for k in weeks:
                pl = Rd[k] + (ph[k] if k > w else [])       # this week: the planner's lineup, unfloored
                Ld[k] = lineup(pl)
                thr[k] = min(p[0] for p in pl if p[3] in Ld[k][2]) if Ld[k][3] == 6 else 0.0
            return ph, baseF, d, Rd, Ld, thr
        base = setup()
        if base is None:
            self._evf[key] = (None, [])
            return self._evf[key]
        special = {c for pos in pool for k in weeks for _, c in pool[pos][k][:rank]} if (excl and rank) else set()
        rows = []
        for c, e in free:
            ph, baseF, d, Rd, Ld, thr = setup(c) if c in special else base
            pos = e[3]
            first, pts, span, g_now, fills = None, 0.0, 0.0, 0.0, False
            for k in weeks:
                v = val(e, k)
                b0 = baseU[k][0] if k == w else baseF[k][0]
                if v > thr[k]:
                    V1, _, ids1, n1 = lineup(Rd[k] + (ph[k] if k > w else []) + [(v, 0.0, pos, c)])
                    inl = c in ids1
                else:
                    V1, n1, inl = Ld[k][0], Ld[k][3], False
                if first is None and inl:
                    first = k
                if first is not None:
                    gk = V1 - b0
                    pts += wt(k) * gk
                    span += wt(k)
                    if k == w:
                        g_now = gk
                        fills = fills or (inl and n1 > baseU[k][3])
                    elif k == w + 1 and inl:
                        fills = fills or lineup(Rd[k] + [(v, 0.0, pos, c)])[3] > baseU[k][3]
            if first is None or pts <= 1e-9 or pts / span < G.BAR:
                continue
            rows.append({"id": c, "pos": pos, "g": pts / span, "pts": pts, "first": first, "g_now": g_now, "drop": d,
                         "cls": "need" if fills else ("now" if g_now >= AB.MIN_START_GAIN else "later")})
        rows.sort(key=lambda r: (-r["pts"], r["id"]))
        self._evf[key] = (base[2], rows)
        return self._evf[key]


# ------------------------------------------------------------------ skill: the season replay
def season_replay(W, rank, guard=True, excl=False):
    out = {}
    for s in SEASONS:
        start = W.rost.get((s, 1))
        if not start:
            continue
        ever = set().union(*(set(W.skill[(s, w)]) for w in range(1, last_week(s) + 1) if (s, w) in W.skill))
        for rid in sorted(start):
            roster = frozenset(i for i in start[rid] if i in ever)
            faab, pts, lost, kept_drops, path, dropped = 250, 0.0, 0, 0, [], {}
            bypos = defaultdict(int)
            for w in range(2, last_week(s) + 1):
                ro = W.rost.get((s, w - 1))
                if ro and (s, w) in W.skill:
                    others = frozenset().union(*(v for r_, v in ro.items() if r_ != rid))
                    d, rows = W.evaluate_f(s, w, roster, others, rank, guard, excl)
                    if rows and faab >= 1:
                        c = rows[0]
                        d = c["drop"]
                        bid = min(faab, max(1, W.bid(c["cls"], c["pts"] if c["cls"] == "later" else c["g_now"])))
                        rp = W.rival_price(s, w, c["id"], rid)
                        if rp is None or bid > rp:
                            roster = (roster - {d}) | {c["id"]}
                            faab -= bid
                            path.append((w, c["id"], d))
                            bypos[c["pos"]] += 1
                            dropped.pop(c["id"], None)
                            dropped[d] = [w, False, 0.0]
                            kept_drops += d in W.kept.get(s + 1, set())
                        else:
                            lost += 1
                a0 = W.actual(s, w, roster)
                pts += a0[1]
                for d_, rec in dropped.items():
                    if rec[0] < w and d_ in W.skill.get((s, w), {}):
                        a1 = W.actual(s, w, roster | {d_})
                        if d_ in a1[2]:
                            rec[1] = True
                            rec[2] += a1[1] - a0[1]
            out[(s, rid)] = {"pts": pts, "spent": 250 - faab, "net": pts + DPP * faab, "moves": len(path), "lost": lost,
                             "kept_drops": kept_drops, "path": tuple(path),
                             "later_started": sum(1 for r in dropped.values() if r[1]),
                             "later_pts": sum(r[2] for r in dropped.values()), **{"adds_" + p: bypos[p] for p in NEED}}
    return out


def table(outs, extra=()):
    units = sorted(outs[G.TODAY])
    season = np.array([u[0] for u in units]); cl = np.arange(len(units))
    arr = lambda r, f: np.array([outs[r][u][f] for u in units], float)        # noqa: E731
    res = {}
    for r in outs:
        dn = arr(r, "net") - arr(G.TODAY, "net")
        ch = np.array([outs[r][u]["path"] != outs[G.TODAY][u]["path"] for u in units])
        row = {"pts_season": round(float(arr(r, "pts").mean()), 1), "net_season": round(float(arr(r, "net").mean()), 1),
               "net_v_today": mse(dn, cl, 2), "pts_v_today": mse(arr(r, "pts") - arr(G.TODAY, "pts"), cl, 2),
               "by_season": {s: mse(dn[season == s], cl[season == s], 2) for s in SEASONS},
               "seasons_won_or_tied": int(sum(dn[season == s].mean() >= 0 for s in SEASONS)),
               "teams_better": int((dn > 0).sum()), "teams_worse": int((dn < 0).sum()),
               "changed_team_seasons": mse(dn[ch], cl[ch], 2),
               "faab_spent": round(float(arr(r, "spent").mean()), 1), "adds": round(float(arr(r, "moves").mean()), 2),
               "claims_lost": round(float(arr(r, "lost").mean()), 2)}
        for f in ("later_started", "later_pts", "kept_drops") + tuple(extra):
            row[f] = round(float(arr(r, f).mean()), 2)
        row["kept_drops_total"] = int(arr(r, "kept_drops").sum())
        res[r] = row
    d = np.zeros(len(units)); picks = {}
    for s in SEASONS:
        pick = max(G.RANKS, key=lambda r: (arr(r, "net")[season != s].sum(), r))
        picks[s] = pick
        d += (arr(pick, "net") - arr(G.TODAY, "net")) * (season == s)
    return {"ranks": res, "units": len(units),
            "nested": {"picks": picks, "v_today": mse(d, cl, 2), "by_season": {s: round(float(d[season == s].mean()), 2) for s in SEASONS},
                       "best_all": max(G.RANKS, key=lambda r: (arr(r, "net").sum(), r))}}


# ------------------------------------------------------------------ skill: changed decisions on real rosters
def per_decision(W, excl=False):
    recs = {r: [] for r in ALL}
    units = []
    for s in SEASONS:
        for w in range(2, last_week(s) + 1):
            ro = W.rost.get((s, w - 1))
            if not ro or (s, w) not in W.skill:
                continue
            for rid, ids in sorted(ro.items()):
                roster = frozenset(ids)
                if W.actual(s, w, roster)[3] < 6:
                    continue
                others = frozenset().union(*(v for r_, v in ro.items() if r_ != rid))
                units.append((s, w, rid))
                for r in ALL:
                    d, rows = W.evaluate_f(s, w, roster, others, r, True, excl and r != G.TODAY)
                    if not rows:
                        recs[r].append((None, 0.0, 0.0, None)); continue
                    c = rows[0]
                    d = c["drop"]
                    bid = W.bid(c["cls"], c["pts"] if c["cls"] == "later" else c["g_now"])
                    rp = W.rival_price(s, w, c["id"], rid)
                    won = rp is None or bid > rp
                    new = (roster - {d}) | {c["id"]}
                    ros = sum(W.actual(s, k, new)[1] - W.actual(s, k, roster)[1] for k in range(w, last_week(s) + 1))
                    recs[r].append(((c["id"], d), won * (ros - bid * DPP), won * ros, c["pos"]))
    cl = np.array([u[0] * 100 + u[1] for u in units]); season = np.array([u[0] for u in units])
    out = {"n_team_weeks": len(units)}
    for r in ALL:
        x = np.array([a[1] - b[1] for a, b in zip(recs[r], recs[G.TODAY])])
        ch = np.array([a[0] != b[0] for a, b in zip(recs[r], recs[G.TODAY])])
        row = {"step_rate": round(float(np.mean([a[0] is not None for a in recs[r]])), 3), "changed": mse(x[ch], cl[ch], 2),
               "all": mse(x, cl, 3), "changed_2026": mse(x[ch & (season == 2026)], cl[ch & (season == 2026)], 2),
               "changed_by_season": {s: mse(x[ch & (season == s)], cl[ch & (season == s)], 2) for s in SEASONS},
               "added_steps": int(sum(a[0] is not None and b[0] is None for a, b in zip(recs[r], recs[G.TODAY]))),
               "removed_steps": int(sum(a[0] is None and b[0] is not None for a, b in zip(recs[r], recs[G.TODAY]))),
               "other_step": int(sum(a[0] is not None and b[0] is not None and a[0] != b[0] for a, b in zip(recs[r], recs[G.TODAY])))}
        for p in NEED:
            m = ch & np.array([(a[3] or b[3]) == p for a, b in zip(recs[r], recs[G.TODAY])])
            row["changed_" + p] = mse(x[m], cl[m], 2)
        out[r] = row
    return out


# ------------------------------------------------------------------ K and DEF
class KD:
    def __init__(self, pad, plays, rost, price):
        kd = defaultdict(dict)
        for r in json.loads((pad / "stage5" / "kdef_rows.json").read_text()):
            if r["s"] in SEASONS and r.get("pred") is not None and r.get("actual") is not None:
                kd[(r["s"], r["w"])][str(r["id"])] = (float(r["pred"]), float(r["actual"]), r["pos"], AB.nflverse_team(r["team"]))
        self.kd, self.plays, self.rost, self.price = kd, plays, rost, price
        self.known = AB.known_table(kd, plays)

    def val(self, s, w, i, k):
        e = self.known.get((s, w), {}).get(i)
        if e is None:
            return 0.0
        return e[0] if k == w else (e[1] if e[2] in self.plays[(s, k)] else 0.0)

    def act(self, s, k, i):
        e = self.kd.get((s, k), {}).get(i)
        return e[1] if e else 0.0

    def rival(self, s, w, pid, rid):
        best = None
        for win, paid, second in self.price.get((s, w, pid), []):
            p = second if win == rid else paid
            if p is not None:
                best = p if best is None else max(best, p)
        return best

    def decide(self, s, w, rid, pos, hold, rank, faab):
        """(new holding, paid): the week's best switch under the floor at `rank`, if it clears the bar and wins."""
        ro = self.rost.get((s, w - 1))
        kn = self.known.get((s, w))
        if not ro or not kn or faab < 1:
            return hold, 0
        others = set().union(*(v for r_, v in ro.items() if r_ != rid))
        free = [c for c, e in kn.items() if e[3] == pos and c not in others and c != hold]
        weeks = list(range(w, last_week(s) + 1))
        fl = {k: (kth([self.val(s, w, c, k) for c in free], rank) if rank else 0.0) for k in weeks}
        mine = {k: self.val(s, w, hold, k) if hold else 0.0 for k in weeks}
        best = None
        for c in sorted(free):
            v = sum(wt(k) * ((self.val(s, w, c, k) - mine[k]) if k == w else
                             (max(self.val(s, w, c, k), fl[k]) - max(mine[k], fl[k]))) for k in weeks)
            if best is None or v > best[0]:
                best = (v, c)
        if best is None or best[0] < G.KDEF_BAR:
            return hold, 0
        rp = self.rival(s, w, best[1], rid)
        return (best[1], 1) if (rp is None or 1 > rp) else (hold, 0)

    def start(self, s, rid, pos):
        mine = [(e[0], i) for i in self.rost[(s, 1)][rid] if (e := self.kd.get((s, 1), {}).get(i)) and e[2] == pos]
        if mine:
            return max(mine)[1]
        held = set().union(*self.rost[(s, 1)].values())
        fa = [(e[0], i) for i, e in self.kd.get((s, 1), {}).items() if e[2] == pos and i not in held]
        return max(fa)[1] if fa else None

    def replay(self, rank, states=None):
        out = {}
        for s in SEASONS:
            if (s, 1) not in self.rost:
                continue
            for rid in sorted(self.rost[(s, 1)]):
                for pos in ("K", "DEF"):
                    hold, faab, pts, path, regret = self.start(s, rid, pos), 250, 0.0, [], 0
                    for w in range(2, last_week(s) + 1):
                        if states is not None:
                            states.append((s, w, rid, pos, hold, faab))
                        new, paid = self.decide(s, w, rid, pos, hold, rank, faab)
                        if new != hold:
                            regret += sum(self.act(s, k, hold) - self.act(s, k, new) for k in range(w, last_week(s) + 1)) > 0
                            path.append((w, new, hold))
                            hold, faab = new, faab - paid
                        pts += self.act(s, w, hold)
                    out[(s, rid, pos)] = {"pts": pts, "spent": 250 - faab, "net": pts - DPP * (250 - faab), "moves": len(path),
                                          "path": tuple(path), "lost": 0, "kept_drops": 0, "later_started": regret, "later_pts": 0.0}
        return out

    def changed(self, states):
        res = {}
        dec = {r: [self.decide(s, w, rid, pos, hold, r, faab) for s, w, rid, pos, hold, faab in states] for r in ALL}
        real = lambda st, d: sum(self.act(st[0], k, d[0]) for k in range(st[1], last_week(st[0]) + 1)) - DPP * d[1]   # noqa: E731
        cl = np.array([st[0] * 100 + st[1] for st in states]); season = np.array([st[0] for st in states])
        pos = np.array([st[3] for st in states])
        for r in ALL:
            x = np.array([real(st, a) - real(st, b) for st, a, b in zip(states, dec[r], dec[G.TODAY])])
            ch = np.array([a != b for a, b in zip(dec[r], dec[G.TODAY])])
            res[r] = {"changed": mse(x[ch], cl[ch], 2), "changed_2026": mse(x[ch & (season == 2026)], cl[ch & (season == 2026)], 2),
                      **{"changed_" + p: mse(x[ch & (pos == p)], cl[ch & (pos == p)], 2) for p in ("K", "DEF")}}
        return res


def merge(out, keep=("K", "DEF")):
    m = {}
    for (s, rid, pos), v in out.items():
        if pos not in keep:
            continue
        a = m.setdefault((s, rid), {"pts": 0.0, "spent": 0, "net": 0.0, "moves": 0, "path": (), "lost": 0, "kept_drops": 0,
                                    "later_started": 0, "later_pts": 0.0})
        for f in a:
            a[f] = a[f] + v[f]
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True); ap.add_argument("--pad", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args()
    skill, plays, rost, seats = AB.load(Path(a.cache), Path(a.pad))
    W = World(skill, plays, rost, seats)
    res = {}
    outs = {r: season_replay(W, r) for r in ALL}
    res["skill"] = {"replay": table(outs, tuple("adds_" + p for p in NEED))}
    print("skill replay done", flush=True)
    res["skill"]["decisions"] = per_decision(W)
    print("skill decisions done", flush=True)
    ung = {r: season_replay(W, r, guard=False) for r in ALL}
    res["unguarded"] = {r: {"kept_drops_total": int(sum(v["kept_drops"] for v in ung[r].values())),
                            "net_season": round(float(np.mean([v["net"] for v in ung[r].values()])), 1)} for r in ALL}
    # Registered after the first scores (never adoptable): a candidate left out of his own floor, against today's rank 4.
    ex = {r: season_replay(W, r, excl=(r != G.TODAY)) for r in G.RANKS}
    ex[40] = season_replay(W, 4, excl=True)
    res["excl_self"] = {"replay": table(ex, tuple("adds_" + p for p in NEED))["ranks"], "decisions": per_decision(W, True)}
    K = KD(Path(a.pad), plays, rost, W.price)
    states = []
    kouts = {r: K.replay(r, states if r == G.TODAY else None) for r in ALL}
    res["kdef"] = {"replay": table({r: merge(kouts[r]) for r in ALL}), "decisions": K.changed(states),
                   "K": table({r: merge(kouts[r], ("K",)) for r in ALL})["ranks"],
                   "DEF": table({r: merge(kouts[r], ("DEF",)) for r in ALL})["ranks"]}
    res = json.loads(json.dumps(res))
    Path(a.out).mkdir(parents=True, exist_ok=True)
    (Path(a.out) / "repl_rank_replay.json").write_text(json.dumps(res, indent=1))
    if a.record:
        r = protocol.Registry(G.REG)
        r.record("repl_rank_replay", "skill", res["skill"])
        r.record("repl_rank_replay_kdef", "kdef", res["kdef"])
        r.record("repl_rank_replay", "unguarded", res["unguarded"])
        r.record("repl_rank_replay", "excl_self", res["excl_self"])
        (ROOT / "reports" / "registry" / "repl_rank_replay.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
