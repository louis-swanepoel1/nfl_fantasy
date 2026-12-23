"""K/DEF drop cost with no floor: the replay (see reg.py for what was registered before any score).

    python scripts/dev/kdeffloor/replay.py --cache <.cache> --pad <scratchpad> --out <scratch> [--record]
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
for p in ("scripts", "scripts/dev/addbar", "scripts/dev/stage5", "scripts/dev/r2"):
    sys.path.insert(0, str(ROOT / p))

import protocol  # noqa: E402
import score as AB  # noqa: E402   (loader, bootstrap)
import bars_score as B5  # noqa: E402

_spec = importlib.util.spec_from_file_location("kdeffloor_reg", Path(__file__).resolve().parent / "reg.py")
G = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(G)
_s2 = importlib.util.spec_from_file_location("r2_kdef", ROOT / "scripts" / "dev" / "r2" / "kdef.py")
R2 = importlib.util.module_from_spec(_s2)      # scripts/dev/r2/kdef.py: read_games, ratings, x_of, betas
_s2.loader.exec_module(R2)

SEASONS = AB.SEASONS
DPP = G.PTS_PER_DOLLAR
POS = ("K", "DEF")
last_week, wt, mse = AB.last_week, AB.wt, AB.mse


def kth(vals, k):
    v = sorted((x for x in vals if x > 0), reverse=True)
    return v[min(k, len(v)) - 1] if v else 0.0


class KD:
    def __init__(self, pad, plays, rost, price, flat=False):
        self.kd = defaultdict(dict)
        for r in json.loads((pad / "stage5" / "kdef_rows.json").read_text()):
            if r["s"] in SEASONS and r.get("pred") is not None and r["w"] <= last_week(r["s"]):
                self.kd[(r["s"], r["w"])][str(r["id"])] = (float(r["pred"]), float(r["actual"] or 0.0), r["pos"], AB.nflverse_team(r["team"]))
        self.plays, self.rost, self.price, self.flat = plays, rost, price, flat
        self.games = R2.read_games()
        self.beta = R2.betas(B5.load(pad / "stage5"), self.games)
        self.tab = {}
        for s in SEASONS:
            for w in range(2, last_week(s) + 1):
                self.tab[(s, w)] = self._table(s, w)

    def _table(self, s, w):
        """{pos: {id: values for weeks w..last}}: this week his number (none: 0), later weeks the stand-in."""
        imp = None if self.flat else R2.ratings(self.games, s, w)
        weeks = range(w, last_week(s) + 1)
        out = {p: {} for p in POS}
        ids = {i for u in range(max(1, w - 3), w + 1) for i in self.kd.get((s, u), {})}
        for i in sorted(ids):
            u = next(u for u in range(w, max(0, w - 4), -1) if i in self.kd.get((s, u), {}))
            pred, _, pos, team = self.kd[(s, u)][i]
            xa = None if self.flat else R2.x_of(self.games, s, u, team, pos)
            v = []
            for k in weeks:
                if k == w:
                    v.append(pred if u == w else 0.0)
                elif team not in self.plays[(s, k)]:
                    v.append(0.0)
                else:
                    xv = None if (self.flat or xa is None) else R2.x_of(self.games, s, k, team, pos, imp)
                    v.append(pred if xv is None else pred + self.beta[(pos, s)] * (xv - xa))
            out[pos][i] = np.array(v)
        return out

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

    def decide(self, s, w, rid, pos, hold, arm, faab, stream=True, dollar=False, pivot=True):
        """(holding after, starter this week, paid, kind). kind: None, ("S", id, bid) or ("R", id)."""
        ro, tab = self.rost.get((s, w - 1)), self.tab[(s, w)][pos]
        if not ro or faab < 1:
            return hold, hold, 0, None
        others = set().union(*(v for r_, v in ro.items() if r_ != rid))
        free = sorted(c for c in tab if c not in others and c != hold)
        if not free:
            return hold, hold, 0, None
        n = last_week(s) - w + 1
        wts = np.array([wt(k) for k in range(w, w + n)])
        F = np.array([tab[c] for c in free])
        mine = tab.get(hold, np.zeros(n)) if hold else np.zeros(n)
        if arm:
            fl = np.array([kth(F[:, j], arm) for j in range(n)]); fl[0] = -1e9
            worth = ((np.maximum(F, fl) - np.maximum(mine, fl)) * wts).sum(1)
        else:
            worth = ((F - mine) * wts).sum(1)
        avg = ((F - mine) * wts).sum(1) / wts.sum()
        ok = ((avg >= G.PIVOT_GAIN) | (not pivot)) & (worth >= G.STEP_BAR)
        paid, kind, starter = 0, None, hold
        if ok.any():
            j = max(np.flatnonzero(ok), key=lambda j: (worth[j], free[j]))
            bid = 1 if dollar else int(max(1, min(math.floor(worth[j] / DPP + 1e-9), G.CONTEST_PAID[pos] + 1, math.floor(G.SHARE_CAP * faab), faab)))
            rp = self.rival(s, w, free[j], rid)
            if rp is None or bid > rp:
                return free[j], free[j], bid, ("S", free[j], bid)
        if stream:
            j = max(range(len(free)), key=lambda j: (F[j, 0], free[j]))
            if F[j, 0] - mine[0] >= G.STREAM_GAIN:
                rp = self.rival(s, w, free[j], rid)
                if rp is None or 1 > rp:
                    return hold, free[j], 1, ("R", free[j])
        return hold, starter, paid, kind

    def start(self, s, rid, pos):
        mine = [(e[0], i) for i in self.rost[(s, 1)][rid] if (e := self.kd.get((s, 1), {}).get(i)) and e[2] == pos]
        if mine:
            return max(mine)[1]
        held = set().union(*self.rost[(s, 1)].values())
        fa = [(e[0], i) for i, e in self.kd.get((s, 1), {}).items() if e[2] == pos and i not in held]
        return max(fa)[1] if fa else None

    def replay(self, arm, states=None, **kw):
        out = {}
        for s in SEASONS:
            if (s, 1) not in self.rost:
                continue
            for rid in sorted(self.rost[(s, 1)]):
                for pos in POS:
                    hold, faab, pts = self.start(s, rid, pos), 250, 0.0
                    sw, rent, loss, undone, path, since = 0, 0, 0, 0, [], {}
                    for w in range(2, last_week(s) + 1):
                        if states is not None:
                            states.append((s, w, rid, pos, hold, faab))
                        new, starter, paid, kind = self.decide(s, w, rid, pos, hold, arm, faab, **kw)
                        if kind and kind[0] == "S":
                            sw += 1
                            loss += self.act(s, w, hold) > self.act(s, w, new)
                            undone += w - since.get(hold, -99) <= 3
                            since[new] = w
                        rent += bool(kind and kind[0] == "R")
                        if kind:
                            path.append((w,) + kind)
                        hold, faab = new, faab - paid
                        pts += self.act(s, w, starter)
                    out[(s, rid, pos)] = {"pts": pts, "spent": 250 - faab, "net": pts - DPP * (250 - faab), "switches": sw,
                                          "rentals": rent, "first_week_loss": loss, "undone": undone, "path": tuple(path)}
        return out

    def changed(self, states, **kw):
        res = {}
        dec = {a: [self.decide(s, w, rid, pos, hold, a, faab, **kw) for s, w, rid, pos, hold, faab in states] for a in G.ARMS}
        real = lambda st, d: (self.act(st[0], st[1], d[1]) + sum(self.act(st[0], k, d[0]) for k in range(st[1] + 1, last_week(st[0]) + 1))   # noqa: E731
                              - DPP * d[2])
        cl = np.array([st[0] * 100 + st[1] for st in states]); season = np.array([st[0] for st in states])
        pos = np.array([st[3] for st in states])

        def kind(a, b):          # a: the arm, b: the control
            ka, kb = a[3], b[3]
            sa, sb = bool(ka and ka[0] == "S"), bool(kb and kb[0] == "S")
            if sa and not sb:
                return "switch_only_arm"
            if sb and not sa:
                return "switch_only_floor"
            if sa and sb:
                return "other_target" if ka[1] != kb[1] else "other_bid"
            return "rental"
        for a in G.ARMS:
            x = np.array([real(st, p) - real(st, q) for st, p, q in zip(states, dec[a], dec[G.TODAY])])
            ch = np.array([p != q for p, q in zip(dec[a], dec[G.TODAY])])
            kd_ = np.array([kind(p, q) if c else "" for p, q, c in zip(dec[a], dec[G.TODAY], ch)])
            row = {"changed": mse(x[ch], cl[ch], 2), "changed_2026": mse(x[ch & (season == 2026)], cl[ch & (season == 2026)], 2),
                   **{"changed_" + p: mse(x[ch & (pos == p)], cl[ch & (pos == p)], 2) for p in POS},
                   "kinds": {k: mse(x[kd_ == k], cl[kd_ == k], 2) for k in sorted(set(kd_)) if k},
                   "kinds_by_pos": {p: {k: mse(x[(kd_ == k) & (pos == p)], cl[(kd_ == k) & (pos == p)], 2) for k in sorted(set(kd_)) if k} for p in POS}}
            if a == G.PRIMARY:      # mechanism: this week's and the later weeks' share of each changed switch
                now = np.array([self.act(st[0], st[1], p[1]) - self.act(st[0], st[1], q[1]) for st, p, q in zip(states, dec[a], dec[G.TODAY])])
                paid = np.array([-DPP * (p[2] - q[2]) for p, q in zip(dec[a], dec[G.TODAY])])
                left = np.array([last_week(st[0]) - st[1] for st in states])
                row["split"] = {k: {"this_week": mse(now[kd_ == k], cl[kd_ == k], 2), "later": mse((x - now - paid)[kd_ == k], cl[kd_ == k], 2),
                                    "faab_pts": round(float(paid[kd_ == k].mean()), 2), "weeks_left": round(float(left[kd_ == k].mean()), 1)}
                                for k in sorted(set(kd_)) if k}
            res[a] = row
        return res


def merge(out, keep=POS):
    m = {}
    for (s, rid, pos), v in out.items():
        if pos in keep:
            a = m.setdefault((s, rid), {f: (() if f == "path" else 0) for f in v})
            for f in v:
                a[f] = a[f] + v[f]
    return m


def table(outs):
    units = sorted(outs[G.TODAY])
    season = np.array([u[0] for u in units]); cl = np.arange(len(units))
    arr = lambda a, f: np.array([outs[a][u][f] for u in units], float)        # noqa: E731
    res = {}
    for a in outs:
        dn = arr(a, "net") - arr(G.TODAY, "net")
        row = {"net_season": round(float(arr(a, "net").mean()), 1), "pts_season": round(float(arr(a, "pts").mean()), 1),
               "net_v_today": mse(dn, cl, 2), "pts_v_today": mse(arr(a, "pts") - arr(G.TODAY, "pts"), cl, 2),
               "by_season": {s: mse(dn[season == s], cl[season == s], 2) for s in SEASONS},
               "seasons_won_or_tied": int(sum(dn[season == s].mean() >= 0 for s in SEASONS)),
               "teams_better": int((dn > 0).sum()), "teams_worse": int((dn < 0).sum())}
        for f in ("spent", "switches", "rentals", "first_week_loss", "undone"):
            row[f] = round(float(arr(a, f).mean()), 2)
            row[f + "_by_season"] = {s: round(float(arr(a, f)[season == s].mean()), 2) for s in SEASONS}
        row["first_week_loss_rate"] = round(float(arr(a, "first_week_loss").sum() / max(1.0, arr(a, "switches").sum())), 3)
        row["undone_rate"] = round(float(arr(a, "undone").sum() / max(1.0, arr(a, "switches").sum())), 3)
        res[a] = row
    d = np.zeros(len(units)); picks = {}
    cand = [G.TODAY, G.SECONDARY, G.PRIMARY]
    for s in SEASONS:
        picks[s] = max(cand, key=lambda a: (arr(a, "net")[season != s].sum(), a))
        d += (arr(picks[s], "net") - arr(G.TODAY, "net")) * (season == s)
    return {"arms": res, "units": len(units), "nested": {"picks": picks, "v_today": mse(d, cl, 2),
                                                          "by_season": {s: round(float(d[season == s].mean()), 2) for s in SEASONS}}}


def run(K, **kw):
    states = []
    outs = {a: K.replay(a, states if a == G.TODAY else None, **kw) for a in G.ARMS}
    return {"both": table({a: merge(outs[a]) for a in G.ARMS}), "K": table({a: merge(outs[a], ("K",)) for a in G.ARMS}),
            "DEF": table({a: merge(outs[a], ("DEF",)) for a in G.ARMS}), "decisions": K.changed(states, **kw)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True); ap.add_argument("--pad", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args()
    _, plays, rost, seats = AB.load(Path(a.cache), Path(a.pad))
    price = AB.World({}, plays, rost, seats).price
    K = KD(Path(a.pad), plays, rost, price)
    res = {"main": run(K), "no_stream": run(K, stream=False), "dollar_bid": run(K, dollar=True)}
    KF = KD(Path(a.pad), plays, rost, price, flat=True)
    res["flat"] = run(KF)
    # Registered after the first scores (diagnostic, never adoptable): from the simplified replay to this one, a step at a time.
    res["ladder"] = {"1_simplified": run(KF, stream=False, dollar=True, pivot=False),
                     "2_plus_pivot_bar": run(KF, stream=False, dollar=True),
                     "3_plus_bid_rule": run(KF, stream=False),
                     "4_plus_standin_weeks": run(K, stream=False),
                     "5_plus_rentals": run(K)}
    res = json.loads(json.dumps(res, default=float))
    Path(a.out).mkdir(parents=True, exist_ok=True)
    (Path(a.out) / "kdef_no_floor.json").write_text(json.dumps(res, indent=1))
    for v in [x for x in res if x != "ladder"]:
        for g in ("both", "K", "DEF"):
            for arm, r in res[v][g]["arms"].items():
                print(v, g, "arm", arm, "net", r["net_season"], r["net_v_today"], "2026", r["by_season"]["2026"], "won", r["seasons_won_or_tied"],
                      "sw", r["switches"], "rent", r["rentals"], "spent", r["spent"], "fwl", r["first_week_loss_rate"], "undone", r["undone_rate"])
        for arm, r in res[v]["decisions"].items():
            print(v, "changed arm", arm, r["changed"], "2026", r["changed_2026"], "K", r["changed_K"], "DEF", r["changed_DEF"])
    for n, v in res["ladder"].items():
        for g in ("both", "K", "DEF"):
            r = v[g]["arms"]["0"]
            print("ladder", n, g, r["net_v_today"], "2026", r["by_season"]["2026"], "won", r["seasons_won_or_tied"], "sw", r["switches"], "v", v[g]["arms"]["4"]["switches"],
                  "spent", r["spent"], "v", v[g]["arms"]["4"]["spent"])
    if a.record:
        r = protocol.Registry(G.REG)
        pick = lambda v, arms: {g: {k: res[v][g]["arms"][k] for k in arms} for g in ("both", "K", "DEF")} | {       # noqa: E731
            "decisions": {k: res[v]["decisions"][k] for k in arms}, "nested": res[v]["both"]["nested"]}
        r.record(G.IDEA, "no_floor", pick("main", ["0", "4"]))
        r.record(G.IDEA, "rank3", pick("main", ["3"]))
        r.record(G.IDEA, "ranks_1_2", pick("main", ["1", "2"]))
        for v in ("no_stream", "flat", "dollar_bid"):
            r.record(G.IDEA, v, pick(v, ["0", "1", "2", "3", "4"]))
        r.record(G.IDEA, "ladder", {n: {g: v[g]["arms"]["0"] for g in ("both", "K", "DEF")} for n, v in res["ladder"].items()})
        (ROOT / "reports" / "registry" / "kdef_no_floor.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
