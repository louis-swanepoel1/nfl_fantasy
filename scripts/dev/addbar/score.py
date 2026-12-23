"""The add bar: the scores (see register.py). numpy; research only.

    python scripts/dev/addbar/score.py --cache <.cache> --pad <scratchpad> --out <scratch dir> [--record]
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bid_value as bv  # noqa: E402
import protocol  # noqa: E402
import research_rival_demand as R  # noqa: E402
from sources import nflverse_team  # noqa: E402

import register as G  # noqa: E402

RNG = np.random.default_rng(23)
BOOT = 2000
SEASONS = [2023, 2024, 2025, 2026]
LAST_2026 = 15
PTS_PER_DOLLAR = 0.39
BANDS = [(0.0, 0.25), (0.25, 0.5), (0.5, 0.75), (0.75, 1.0), (1.0, 1.5), (1.5, 2.0), (2.0, 99.0)]
NEED = {"RB": 1, "WR": 2, "TE": 1}
MIN_START_GAIN = 0.3
NEIGH = 25


def last_week(s):
    return LAST_2026 if s == 2026 else 17


def wt(k):
    return 1.5 if k >= 15 else 1.0


# ------------------------------------------------------------------ data
def load(cache: Path, pad: Path):
    g2s = {}
    with open(cache / "db_playerids.csv") as fh:
        for r in csv.DictReader(fh):
            if r["sleeper_id"] not in ("", "NA") and r["gsis_id"] not in ("", "NA"):
                g2s[r["gsis_id"]] = r["sleeper_id"]
    skill = defaultdict(dict)                      # (s, w) -> {sleeper id: (v, a, pos, team)}
    for pos in ("RB", "WR", "TE"):
        z = np.load(pad / "stage6" / f"cuts_{pos}.npz", allow_pickle=True)
        for s, w, pid, v, a, t in zip(z["season"], z["week"], z["pid"], z["ref"], z["y"], z["team"]):
            if int(s) in SEASONS:
                skill[(int(s), int(w))][g2s.get(str(pid), "g:" + str(pid))] = (float(v), float(a), pos, nflverse_team(str(t)))
    plays = defaultdict(set)
    with open(cache / "games.csv") as fh:
        for gm in csv.DictReader(fh):
            if gm["game_type"] == "REG" and int(gm["season"]) in SEASONS:
                plays[(int(gm["season"]), int(gm["week"]))].update({nflverse_team(gm["home_team"]), nflverse_team(gm["away_team"])})
    c = R.Cache(cache)
    cfg = json.loads((ROOT / "config.json").read_text())
    H = R.history(c, str(cfg["league_id"]))
    rost = {}                                      # (s, w) -> {rid: set ids} as of week w's matchup
    for s, h in H.items():
        for w, mus in h["matchups"].items():
            rost[(int(s), int(w))] = {m["roster_id"]: {p for p in (m.get("players") or []) if p} for m in mus}
    seats = json.loads((pad / "stage10" / "seats.json").read_text())
    return skill, plays, rost, seats


def known_table(skill, plays):
    """(s, w) -> {id: (now, later, team, pos)}: what week w knows of a player's coming weeks."""
    out = {}
    for (s, w), pool in skill.items():
        k = {i: (v, v, t, p) for i, (v, a, p, t) in pool.items()}
        for b in (1, 2, 3):
            for i, (v, a, p, t) in skill.get((s, w - b), {}).items():
                if i not in k:
                    k[i] = (0.0, v * (0.5 if t in plays[(s, w)] else 1.0), t, p)
        out[(s, w)] = k
    return out


def lineup(ps):
    """ps: [(v, a, pos, id)] -> (V, A, ids, n filled) for RB, WR, WR, TE, FLEX, FLEX on v (v > 0 only)."""
    ps = sorted((p for p in ps if p[0] > 0), key=lambda p: (-p[0], p[3]))
    need = dict(NEED)
    got, rest = [], []
    for p in ps:
        if need[p[2]] > 0:
            need[p[2]] -= 1
            got.append(p)
        else:
            rest.append(p)
    got += rest[:2]
    return sum(p[0] for p in got), sum(p[1] for p in got), {p[3] for p in got}, len(got)


class World:
    def __init__(self, skill, plays, rost, seats):
        self.skill, self.plays, self.rost = skill, plays, rost
        self.known = known_table(skill, plays)
        self.price = {}                              # (s, w, pid) -> [(winner rid, paid, second)]
        for r in seats["claims"]:
            if r.get("winner") is not None:
                self.price.setdefault((r["season"], r["week"], r["pid"]), []).append((r["winner"], r["paid"] or 0, r.get("second")))
        self.kept = {int(k): set(v) for k, v in seats["kept"].items()}
        sk = [s for s in seats["seats"] if s["pos"] in NEED]
        for s in sk:
            s["_bid"] = tuned_ladder(s)
        self.bidpool = {
            "need": sorted((s["gain_now"], s["_bid"]) for s in sk if s["need"]),
            "now": sorted((s["gain_now"], s["_bid"]) for s in sk if not s["need"] and s["class"] == "starter now"),
            "later": sorted((s["pts_over"], s["_bid"]) for s in sk if not s["need"] and s["class"] != "starter now")}
        self.seats = sk
        self._ev = {}

    def proj(self, s, w, i, k):
        e = self.known[(s, w)].get(i)
        if e is None:
            return 0.0
        if k == w:
            return e[0]
        return e[1] if e[2] in self.plays[(s, k)] else 0.0

    def bid(self, cls, x):
        pool = self.bidpool[cls]
        near = sorted(pool, key=lambda p: (abs(p[0] - x), p[0], p[1]))[:NEIGH]
        return max(1, int(round(sum(b for _, b in near) / len(near))))

    def rival_price(self, s, w, pid, rid):
        best = None
        for win, paid, second in self.price.get((s, w, pid), []):
            p = second if win == rid else paid
            if p is not None:
                best = p if best is None else max(best, p)
        return best

    def actual(self, s, k, ids):
        pool = self.skill.get((s, k), {})
        return lineup([(pool[i][0], pool[i][1], pool[i][2], i) for i in ids if i in pool])

    def evaluate(self, s, w, roster, others, who=None):
        """(drop, [candidate rows]) for a roster (frozenset) and the ids other teams hold."""
        key = (s, w, roster, who)
        if key in self._ev:
            return self._ev[key]
        kn = self.known[(s, w)]
        weeks = list(range(w, last_week(s) + 1))
        mine = [i for i in roster if i in kn]
        P = {k: {i: (self.proj(s, w, i, k), 0.0, kn[i][3], i) for i in mine} for k in weeks}
        base = {k: lineup(list(P[k].values())) for k in weeks}
        best = None
        for i in sorted(mine):
            cost = sum(wt(k) * (base[k][0] - lineup([p for j, p in P[k].items() if j != i])[0])
                       for k in weeks if i in base[k][2])
            t = (round(cost, 6), kn[i][1], i)
            if best is None or t < best:
                best = t
        if best is None:
            self._ev[key] = (None, [])
            return self._ev[key]
        d = best[2]
        Rd = {k: [p for j, p in P[k].items() if j != d] for k in weeks}
        Ld = {k: lineup(Rd[k]) for k in weeks}
        floor = {}
        for k in weeks:
            st = [p for p in Rd[k] if p[3] in Ld[k][2]]
            floor[k] = min(p[0] for p in st) if Ld[k][3] == 6 else 0.0
        rows = []
        for c, (now, later, team, pos) in kn.items():
            if c in roster or c in others:
                continue
            first, pts, span, g_now, fills = None, 0.0, 0.0, 0.0, False
            for k in weeks:
                v = now if k == w else (later if team in self.plays[(s, k)] else 0.0)
                if v > floor[k]:
                    V1, _, ids1, n1 = lineup(Rd[k] + [(v, 0.0, pos, c)])
                    inl = c in ids1
                else:
                    V1, n1, inl = Ld[k][0], Ld[k][3], False
                if first is None and inl:
                    first = k
                if first is not None:
                    gk = V1 - base[k][0]
                    pts += wt(k) * gk
                    span += wt(k)
                    if k == w:
                        g_now = gk
                    if k <= w + 1 and inl and n1 > base[k][3]:
                        fills = True
            if first is None or pts <= 1e-9:
                continue
            rows.append({"id": c, "pos": pos, "g": pts / span, "pts": pts, "first": first, "g_now": g_now,
                         "cls": "need" if fills else ("now" if g_now >= MIN_START_GAIN else "later")})
        rows.sort(key=lambda r: (-r["pts"], r["id"]))
        self._ev[key] = (d, rows)
        return self._ev[key]


def tuned_ladder(s):
    """Stage 10's parameterised ladder (score.ladder) at today's rungs: the empty-spot rung on the 75th."""
    mk, left = s["mk"], s["left"]
    v = max(0.0, min(s["value"], left))
    likely, pq = mk["0.5"], mk["0.75"]
    if v < 1:
        return 0
    vd = min(bv.dollars(v), int(math.floor(left)))
    if vd < bv.dollars(likely):
        sug = 1
    else:
        if s["need"] or s["class"] == "starter now":
            target = max(pq, likely) + 1
        else:
            target = math.ceil(likely * 1.1 + 0.5)
        target = max(target, math.ceil(likely) + 1) if likely >= 1 else max(target, 1)
        sug = int(min(vd, target, left))
    if s["class"] == "bench" and sug > 1:
        sug = 1
    return min(sug, int(math.floor(max(0.0, left))))


# ------------------------------------------------------------------ statistics
def boot(x, cl):
    x = np.asarray(x, float)
    if len(x) < 2:
        return float("nan")
    ids, inv = np.unique(cl, return_inverse=True)
    sx = np.bincount(inv, x)
    pick = RNG.integers(0, len(ids), (BOOT, len(ids)))
    return float(sx[pick].sum(1).std() / len(x))


def mse(x, cl, nd=3):
    x = np.asarray(x, float)
    if not len(x):
        return {"n": 0}
    se = boot(x, cl)
    return {"n": int(len(x)), "mean": round(float(x.mean()), nd), "se": round(se, nd),
            "z": round(float(x.mean() / se), 2) if se and se > 0 else None}


def hit(x):
    x = np.asarray(x, float)
    return round(float(((x > 0) + 0.5 * (x == 0)).mean()), 3) if len(x) else None


# ------------------------------------------------------------------ per decision (real rosters)
def per_decision(W: World):
    rows, units = [], []
    for s in SEASONS:
        for w in range(2, last_week(s) + 1):
            ro = W.rost.get((s, w - 1))
            if not ro or (s, w) not in W.skill:
                continue
            held = set().union(*ro.values())
            for rid, ids in sorted(ro.items()):
                roster = frozenset(ids)
                if W.actual(s, w, roster)[3] < 6:
                    continue
                d, cands = W.evaluate(s, w, roster, held)
                units.append((s, w, rid))
                swapped = None
                for rank, c in enumerate(cands):
                    new = (roster - {d}) | {c["id"]}
                    real, holds = [], []
                    for k in range(w, last_week(s) + 1):
                        a1 = W.actual(s, k, new)
                        real.append(a1[1] - W.actual(s, k, roster)[1])
                        holds.append(c["id"] in a1[2])
                    cs = np.cumsum(real)
                    h = lambda n: float(cs[min(n, len(cs)) - 1])        # noqa: E731
                    bid = W.bid(c["cls"], c["pts"] if c["cls"] == "later" else c["g_now"])
                    rp = W.rival_price(s, w, c["id"], rid)
                    rows.append({"s": s, "w": w, "rid": rid, "rank": rank, "g": c["g"], "pts": c["pts"], "pos": c["pos"],
                                 "type": "now" if c["first"] == w else "later", "cls": c["cls"], "bid": bid,
                                 "won": rp is None or bid > rp, "r1": h(1), "r2": h(2), "r4": h(4), "ros": float(cs[-1]),
                                 "hold": [holds[j] if j < len(holds) else None for j in (1, 2, 4)],
                                 "left": len(real)})
    return rows, units


def band_table(rows, keyf=lambda r: True, bands=None):
    out = []
    for lo, hi in (bands or BANDS):
        rs = [r for r in rows if lo <= r["g"] < hi and keyf(r)]
        cl = np.array([r["s"] * 100 + r["w"] for r in rs])
        net4 = [r["won"] * (r["r4"] - r["bid"] * PTS_PER_DOLLAR) for r in rs]
        netr = [r["won"] * (r["ros"] - r["bid"] * PTS_PER_DOLLAR) for r in rs]
        out.append({"band": [lo, hi], "n": len(rs), "bid": round(float(np.mean([r["bid"] for r in rs])), 2) if rs else None,
                    "won": round(float(np.mean([r["won"] for r in rs])), 3) if rs else None,
                    "hit1": hit([r["r1"] for r in rs]), "hit4": hit([r["r4"] for r in rs]), "hit_ros": hit([r["ros"] for r in rs]),
                    "gross1": mse([r["r1"] for r in rs], cl), "gross4": mse([r["r4"] for r in rs], cl),
                    "net4": mse(net4, cl), "net_ros": mse(netr, cl),
                    "hold": [round(float(np.mean([r["hold"][j] for r in rs if r["hold"][j] is not None])), 3)
                             if any(r["hold"][j] is not None for r in rs) else None for j in range(3)]})
    return out


def bar_policy(rows, units, keyf=lambda r: True, dpp=PTS_PER_DOLLAR):
    """Per bar: rows shown, hit rates, the plan step's net against today's bar."""
    by = defaultdict(list)
    for r in rows:
        if keyf(r):
            by[(r["s"], r["w"], r["rid"])].append(r)
    cl = np.array([u[0] * 100 + u[1] for u in units]); season = np.array([u[0] for u in units])
    res, nets = {}, {}
    for b in G.BARS:
        n4, nr, faab, shown, has, top4, topr, hits4, hitsr, wonr = [], [], [], [], [], [], [], [], [], []
        for u in units:
            rs = [r for r in by.get(u, []) if r["g"] >= b]
            shown.append(len(rs)); has.append(bool(rs))
            hits4 += [r["r4"] for r in rs]; hitsr += [r["ros"] for r in rs]
            if not rs:
                n4.append(0.0); nr.append(0.0); faab.append(0.0); continue
            t = rs[0]                                    # rows are in plan order (most weighted points first)
            n4.append(t["won"] * (t["r4"] - t["bid"] * dpp)); nr.append(t["won"] * (t["ros"] - t["bid"] * dpp))
            faab.append(t["won"] * t["bid"]); top4.append(t["r4"]); topr.append(t["ros"]); wonr.append(t["won"])
        nets[b] = (np.array(n4), np.array(nr))
        res[b] = {"rows_tw": round(float(np.mean(shown)), 2), "rows_when_any": round(float(np.sum(shown) / max(1, np.sum(has))), 2),
                  "tw_with_row": round(float(np.mean(has)), 3), "hit4_rows": hit(hits4), "hit_ros_rows": hit(hitsr),
                  "top_right4": hit(top4), "top_right_ros": hit(topr), "claims_won": round(float(np.mean(wonr)), 3) if wonr else None,
                  "faab_season": round(float(np.mean(faab)) * 16, 1), "net4_abs": round(float(np.mean(n4)), 3),
                  "net_ros_abs": round(float(np.mean(nr)), 3)}
    for b in G.BARS:
        for j, nm in ((0, "net4_v_today"), (1, "net_ros_v_today")):
            res[b][nm] = mse(nets[b][j] - nets[G.TODAY][j], cl)
            res[b][nm + "_by_season"] = {int(s): round(float((nets[b][j] - nets[G.TODAY][j])[season == s].mean()), 3) for s in SEASONS}
    nest = {}
    for j, nm in ((0, "net4"), (1, "net_ros")):
        d = np.zeros(len(units)); picks = {}
        for s in SEASONS:
            pick = max(G.BARS, key=lambda b: (nets[b][j][season != s].sum(), -b))
            picks[s] = pick
            d += (nets[pick][j] - nets[G.TODAY][j]) * (season == s)
        wf = {s: max(G.BARS, key=lambda b: (nets[b][j][season < s].sum(), -b)) for s in SEASONS[1:]}
        nest[nm] = {"picks": picks, "walk_forward": wf, "v_today": mse(d, cl),
                    "by_season": {s: round(float(d[season == s].mean()), 3) for s in SEASONS},
                    "best_all": max(G.BARS, key=lambda b: (nets[b][j].sum(), -b))}
    return {"bars": res, "nested": nest}


# ------------------------------------------------------------------ the season replay (primary)
def season_replay(W: World, bid_mult=1.0):
    out = {}
    for b in G.BARS + [99.0]:
        for s in SEASONS:
            start = W.rost.get((s, 1))
            if not start:
                continue
            ever = set().union(*(set(W.skill[(s, w)]) for w in range(1, last_week(s) + 1) if (s, w) in W.skill))
            for rid in sorted(start):
                roster = frozenset(i for i in start[rid] if i in ever)
                faab, pts, moves, lost, shown, weeks_any, kept_drops, tops = 250, 0.0, 0, 0, 0, 0, 0, []
                for w in range(2, last_week(s) + 1):
                    ro = W.rost.get((s, w - 1))
                    if ro and (s, w) in W.skill:
                        key = (s, w, rid)
                        if key not in OTHERS:
                            OTHERS[key] = frozenset().union(*(v for r_, v in ro.items() if r_ != rid))
                        d, cands = W.evaluate(s, w, roster, OTHERS[key], rid)
                        rs = [c for c in cands if c["g"] >= b]
                        shown += len(rs); weeks_any += bool(rs)
                        if rs and faab >= 1:
                            c = rs[0]
                            bid = min(faab, max(1, int(round(bid_mult * W.bid(c["cls"], c["pts"] if c["cls"] == "later" else c["g_now"])))))
                            rp = W.rival_price(s, w, c["id"], rid)
                            if rp is None or bid > rp:
                                roster = (roster - {d}) | {c["id"]}
                                faab -= bid; moves += 1
                                kept_drops += d in W.kept.get(s + 1, set())
                            else:
                                lost += 1
                    pts += W.actual(s, w, roster)[1]
                out[(b, s, rid)] = {"pts": pts, "spent": 250 - faab, "moves": moves, "lost": lost, "shown": shown,
                                    "weeks_any": weeks_any, "weeks": last_week(s) - 1, "kept_drops": kept_drops}
    return out


OTHERS: dict = {}


def replay_table(out):
    units = sorted({(s, rid) for (b, s, rid) in out})
    season = np.array([u[0] for u in units]); cl = np.arange(len(units))
    arr = lambda b, f: np.array([out[(b, s, rid)][f] for s, rid in units], float)        # noqa: E731
    res = {}
    for b in G.BARS + [99.0]:
        dp = arr(b, "pts") - arr(G.TODAY, "pts")
        dl = dp + PTS_PER_DOLLAR * ((250 - arr(b, "spent")) - (250 - arr(G.TODAY, "spent")))
        res[b] = {"pts_season": round(float(arr(b, "pts").mean()), 1), "v_today": mse(dp, cl, 2),
                  "v_today_faab_left_valued": mse(dl, cl, 2),
                  "by_season": {s: round(float(dp[season == s].mean()), 2) for s in SEASONS},
                  "teams_better": int((dp > 0).sum()), "teams_worse": int((dp < 0).sum()),
                  "faab_spent": round(float(arr(b, "spent").mean()), 1), "moves": round(float(arr(b, "moves").mean()), 2),
                  "lost": round(float(arr(b, "lost").mean()), 2),
                  "rows_tw": round(float(arr(b, "shown").sum() / arr(b, "weeks").sum()), 2),
                  "tw_with_row": round(float(arr(b, "weeks_any").sum() / arr(b, "weeks").sum()), 3),
                  "kept_drops": int(arr(b, "kept_drops").sum())}
    d = np.zeros(len(units)); picks = {}
    for s in SEASONS:
        pick = max(G.BARS, key=lambda b: (arr(b, "pts")[season != s].sum(), -b))
        picks[s] = pick
        d += (arr(pick, "pts") - arr(G.TODAY, "pts")) * (season == s)
    wf = {s: max(G.BARS, key=lambda b: (arr(b, "pts")[season < s].sum(), -b)) for s in SEASONS[1:]}
    return {"bars": res, "units": len(units),
            "pairs": {f"{x}_v_{y}": mse(arr(x, "pts") - arr(y, "pts"), cl, 2) for x, y in ((1.0, 0.25), (1.0, 0.75), (0.75, 0.25), (1.5, 1.0))},
            "nested": {"picks": picks, "walk_forward": wf, "v_today": mse(d, cl, 2),
                       "by_season": {s: round(float(d[season == s].mean()), 2) for s in SEASONS},
                       "seasons_won": int(sum(d[season == s].mean() > 0 for s in SEASONS)),
                       "best_all": max(G.BARS, key=lambda b: (arr(b, "pts").sum(), -b))}}


def league_hold(W: World):
    out = []
    for lo, hi in BANDS:
        rs = [s for s in W.seats if s.get("won") and s.get("real") is not None and lo <= max(0.0, s["gain_now"]) < hi]
        row = {"band": [lo, hi], "n": len(rs)}
        for j in (1, 2, 4):
            el = [s for s in rs if s["week"] + j <= last_week(s["season"])]
            row[f"on_roster_{j}"] = round(float(np.mean([len(s["real"]) > j for s in el])), 3) if el else None
            row[f"started_{j}"] = round(float(np.mean([len(s["real"]) > j and bool(s["real"][j][1]) for s in el])), 3) if el else None
        row["started_ever"] = round(float(np.mean([any(x[1] for x in s["real"]) for s in rs])), 3) if rs else None
        out.append(row)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True); ap.add_argument("--pad", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args()
    W = World(*load(Path(a.cache), Path(a.pad)))
    rows, units = per_decision(W)
    res = {"n_rows": len(rows), "n_team_weeks": len(units),
           "bid_pool": {k: len(v) for k, v in W.bidpool.items()},
           "bands": band_table(rows), "policy": bar_policy(rows, units),
           "by_type": {t: {"bands": band_table(rows, lambda r, t=t: r["type"] == t),
                           "policy": bar_policy(rows, units, lambda r, t=t: r["type"] == t)} for t in ("now", "later")},
           "by_pos": {p: {"bands": band_table(rows, lambda r, p=p: r["pos"] == p),
                          "policy": bar_policy(rows, units, lambda r, p=p: r["pos"] == p)} for p in ("RB", "WR", "TE")},
           "dollar": {str(k): {str(b): v["net4_v_today"] for b, v in bar_policy(rows, units, dpp=k)["bars"].items()}
                      for k in (0.0, 0.2, 0.39, 0.6)},
           "top_bands": band_table([r for r in rows if r["rank"] == 0]),
           "league_hold": league_hold(W),
           "wide_bands": {"all": band_table(rows, bands=[(0.5, 1.0), (1.0, 99.0)]),
                          "not_top": band_table(rows, lambda r: r["rank"] > 0, bands=[(0.5, 1.0), (1.0, 99.0)]),
                          "top": band_table(rows, lambda r: r["rank"] == 0, bands=[(0.0, 0.5), (0.5, 1.0), (1.0, 99.0)])}}
    print("per decision done", len(rows), len(units), flush=True)
    res["replay"] = replay_table(season_replay(W))
    print("replay done", flush=True)
    res["replay_bids_doubled"] = replay_table(season_replay(W, 2.0))
    res = json.loads(json.dumps(res))                    # string keys
    Path(a.out).mkdir(parents=True, exist_ok=True)
    (Path(a.out) / "add_bar.json").write_text(json.dumps(res, indent=1))
    if a.record:
        r = protocol.Registry(G.REG)
        r.record("add_bar", "season_replay", {"replay": res["replay"]})
        r.record("add_bar", "per_decision", {"bands": res["bands"], "wide_bands": res["wide_bands"], "policy": res["policy"], "n_rows": res["n_rows"],
                                             "n_team_weeks": res["n_team_weeks"]})
        r.record("add_bar", "hold_rate", {"replay_hold_in_bands": [[b["band"], b["hold"]] for b in res["top_bands"]],
                                          "league": res["league_hold"]})
        r.record("add_bar", "by_type", {"by_type": res["by_type"], "by_pos": res["by_pos"]})
        r.record("add_bar", "dollar_sensitivity", {"dollar": res["dollar"], "replay_bids_doubled": res["replay_bids_doubled"]})
        (ROOT / "reports" / "registry" / "add_bar.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
