"""Availability cuts: the scores (registered in reg.py before this ran). Research only (numpy).

    python scripts/dev/availcuts/run.py --cache <.cache> --out <scratch> [--record]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import lineup as LU  # noqa: E402
import sim_fit as SF  # noqa: E402
import status as AV  # noqa: E402
from frame import band, frame_a, week_band  # noqa: E402

RNG = np.random.default_rng(20261223)
NB = 1000
SKILLQ = ("QB", "RB", "WR", "TE")


# ---------------------------------------------------------------------------------------------------------------
# One scorer for every grid: per-cluster component sums, an objective built from the summed components.
# ---------------------------------------------------------------------------------------------------------------
class Grid:
    """comp[cluster, k, grid]: additive components; obj(sums[k, grid]) -> the objective per grid point (higher is
    better). seasons[cluster]. control = the grid index of today's value."""

    def __init__(self, grid, comp, seasons, obj, control, labels=None):
        self.grid, self.comp, self.seasons, self.obj, self.control = list(grid), comp, np.asarray(seasons), obj, control
        self.labels = labels or [str(g) for g in grid]

    def score(self, mask=None, w=None):
        c = self.comp if mask is None else self.comp[mask]
        s = c.sum(0) if w is None else np.tensordot(w, c, axes=(0, 0))
        return self.obj(s)

    def boot(self, mask=None):
        c = self.comp if mask is None else self.comp[mask]
        n = len(c)
        if n < 5:
            return None
        out = np.empty((NB, len(self.grid)))
        for i in range(NB):
            out[i] = self.obj(np.tensordot(np.bincount(RNG.integers(0, n, n), minlength=n).astype(float), c, axes=(0, 0)))
        return out

    def read(self, mask=None, derived=None) -> dict:
        """Pooled optimum, bootstrap interval of the optimum, plateau centre, the control's place; z of the
        derived value (default: the pooled optimum) against the control."""
        sc = self.score(mask)
        bt = self.boot(mask)
        b = int(np.nanargmax(sc))
        res = {"best": self.labels[b], "score_best_minus_control": float(sc[b] - sc[self.control])}
        if bt is None:
            return {**res, "thin": True}
        picks = np.nanargmax(bt, axis=1)
        lo, hi = np.percentile(picks, [2.5, 97.5]).astype(int)
        d = bt - bt[:, [b]]
        se = d.std(0)
        plateau = [i for i in range(len(self.grid)) if (sc[b] - sc[i]) <= se[i] or i == b]
        dv = b if derived is None else derived
        dd = bt[:, dv] - bt[:, self.control]
        res.update({"interval": [self.labels[lo], self.labels[hi]],
                    "plateau": [self.labels[plateau[0]], self.labels[plateau[-1]]],
                    "plateau_centre": self.labels[plateau[len(plateau) // 2]],
                    "share_boot_pick_control": float((picks == self.control).mean()),
                    "z_vs_control": float((sc[dv] - sc[self.control]) / dd.std()) if dd.std() > 0 else 0.0,
                    "se_diff": float(dd.std()), "pick_idx": b, "boot_pick_sd_idx": float(picks.std())})
        return res

    def walk(self, first=None) -> dict:
        """Each season at the value the seasons before it pick; the gain over the control on that season."""
        ss = sorted(set(self.seasons.tolist()))
        picks, gain = {}, 0.0
        for t in ss[1:]:
            b = int(np.nanargmax(self.score(self.seasons < t)))
            st = self.score(self.seasons == t)
            picks[int(t)] = self.labels[b]
            gain += float(st[b] - st[self.control])
        nxt = self.labels[int(np.nanargmax(self.score(self.seasons < ss[-1])))]
        return {"picks": picks, "gain_vs_control": gain, "pick_for_latest": nxt,
                "pick_all": self.labels[int(np.nanargmax(self.score()))]}

    def z_on(self, mask, derived) -> float | None:
        bt = self.boot(mask)
        if bt is None:
            return None
        sc = self.score(mask)
        dd = bt[:, derived] - bt[:, self.control]
        return float((sc[derived] - sc[self.control]) / dd.std()) if dd.std() > 0 else 0.0

    def curve(self, mask=None):
        sc = self.score(mask)
        return {l: round(float(x), 4) for l, x in zip(self.labels, sc)}


def clusters(rows, key):
    ids = {}
    idx = np.array([ids.setdefault(key(r), len(ids)) for r in rows], dtype=int)
    seas = np.zeros(len(ids), int)
    for r, i in zip(rows, idx):
        seas[i] = r["s"]
    return idx, seas, len(ids)


def comp_of(rows, key, cols):
    """cols: list of per-row arrays [n_rows, grid] -> comp[cluster, k, grid]."""
    idx, seas, n = clusters(rows, key)
    comp = np.zeros((n, len(cols), cols[0].shape[1]))
    for k, c in enumerate(cols):
        np.add.at(comp[:, k, :], idx, c)
    return comp, seas, idx


def interaction(G: Grid, cellmask_rows_builder, cells: dict) -> dict:
    return {}


# ---------------------------------------------------------------------------------------------------------------
def calibration(A) -> dict:
    def tab(rows):
        by = defaultdict(list)
        for r in rows:
            by[band(r["p"])].append(r)
        out = {}
        for b, rs in by.items():
            cl = defaultdict(float)
            for r in rs:
                cl[(r["s"], r["w"], r["team"])] += r["y"] - r["p"]
            n = len(rs)
            d = np.array(list(cl.values()))
            se = float(np.sqrt((d ** 2).sum()) / n)
            mp, rate = sum(r["p"] for r in rs) / n, sum(r["y"] for r in rs) / n
            out[b] = {"n": n, "mean_p": round(mp, 3), "played": round(rate, 3), "se": round(se, 4),
                      "z": round((rate - mp) / se, 2) if se else None}
        return dict(sorted(out.items(), key=lambda kv: (kv[1]["mean_p"])))
    nq = [r for r in A if r["pos"] != "QB" and r["cat"] != AV.LONG_TERM]
    res = {"all_nonQB": tab(nq), "unlisted": tab([r for r in nq if not r["listed"]]),
           "listed": tab([r for r in nq if r["listed"]]),
           "unlisted_starter_level": tab([r for r in nq if not r["listed"] and r["st"]]),
           "QB": tab([r for r in A if r["pos"] == "QB" and r["cat"] != AV.LONG_TERM])}
    for pos in ("RB", "WR", "TE", "K"):
        res[f"unlisted_{pos}"] = tab([r for r in nq if not r["listed"] and r["pos"] == pos])
    for wb in ("1-6", "7-12", "13-17"):
        res[f"unlisted_wk{wb}"] = tab([r for r in nq if not r["listed"] and week_band(r["w"]) == wb])
    for s in range(2021, 2027):
        res[f"unlisted_{s}"] = tab([r for r in nq if not r["listed"] and r["s"] == s])
    # status x practice cells: served p by season (does the cell cross 0.95?) and realised
    cells = defaultdict(lambda: defaultdict(list))
    for r in nq:
        if 0 < r["p"] < 1:
            cells[f"{r['cat']}|{r['prac']}"][r["s"]].append(r)
    res["cells"] = {}
    for c, bys in cells.items():
        allr = [r for rs in bys.values() for r in rs]
        if len(allr) < 100:
            continue
        res["cells"][c] = {"n": len(allr), "played": round(sum(r["y"] for r in allr) / len(allr), 3),
                           "mean_p": round(sum(r["p"] for r in allr) / len(allr), 3),
                           "by_season": {s: {"n": len(rs), "served_median": round(float(np.median([r["p"] for r in rs])), 3),
                                             "played": round(sum(r["y"] for r in rs) / len(rs), 3)}
                                         for s, rs in sorted(bys.items())}}
    return res


# ---------------------------------------------------------------------------------------------------------------
IN_GRID = [0.80, 0.85, 0.88, 0.90, 0.92, 0.93, 0.94, 0.95, 0.96, 0.97, 0.98, 0.99, 1.00, 1.01]
IN_LAB = [f"{x:.2f}" for x in IN_GRID[:-1]] + ["all"]
SL_GRID = [0.0, 0.02, 0.04, 0.05, 0.06, 0.07, 0.08, 0.10, 0.12, 0.15, 0.20, 0.25, 0.30, 0.40, 9.0]
SL_LAB = [f"{x:.2f}" for x in SL_GRID[:-1]] + ["never"]
if os.environ.get("AVAIL_EXT"):      # protocol 3: the registered grids' best sat on an edge, so both are extended
    IN_GRID = [0.20, 0.30, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75] + IN_GRID
    IN_LAB = [f"{x:.2f}" for x in IN_GRID[:-1]] + ["all"]
    SL_GRID = SL_GRID[:-1] + [0.45, 0.50, 0.55, 0.60, 0.70, 0.80, 9.0]
    SL_LAB = [f"{x:.2f}" for x in SL_GRID[:-1]] + ["never"]
B_GRID = [round(0.05 * i, 2) for i in range(1, 20)]
KEY_A = lambda r: (r["s"], r["w"], r["team"])  # noqa: E731


def in_doubt(A) -> dict:
    rows = [r for r in A if r["pos"] != "QB" and not r["listed"] and r["p"] > 0]
    g = np.array(IN_GRID)

    def build(rows):
        p = np.array([r["p"] for r in rows])
        miss = np.array([1.0 - r["y"] for r in rows])
        st = np.array([r["st"] for r in rows])
        flag = (p[:, None] < g[None, :]).astype(float)
        one = (p >= 1.0).astype(float)
        cols = []
        for c in (True, False):                       # starter-level cell, the rest
            m = (st == c).astype(float)
            cols += [flag * (miss * m)[:, None], flag * m[:, None], np.repeat((one * miss * m)[:, None], len(g), 1),
                     np.repeat((one * m)[:, None], len(g), 1)]
        return comp_of(rows, KEY_A, cols)

    def obj(s):
        out = np.zeros(s.shape[1])
        for o in (0, 4):
            r0 = s[o + 2] / np.maximum(s[o + 3], 1.0)
            out += s[o] - s[o + 1] * r0
        return out

    comp, seas, idx = build(rows)
    G = Grid(IN_GRID, comp, seas, obj, IN_GRID.index(0.95), IN_LAB)
    res = {"n_rows": len(rows), "n_flaggable": int(sum(1 for r in rows if r["p"] < 1)),
           "r0": {"starter": float(comp[:, 2, 0].sum() / comp[:, 3, 0].sum()), "rest": float(comp[:, 6, 0].sum() / comp[:, 7, 0].sum()),
                  "n1_starter": int(comp[:, 3, 0].sum()), "n1_rest": int(comp[:, 7, 0].sum())},
           "curve_J": G.curve(), "pooled": G.read(), "walk": G.walk()}
    # miss rate by served band (the marginal reading)
    marg = {}
    edges = [0.0] + IN_GRID[:-1]
    for lo, hi in zip(edges, edges[1:]):
        rs = [r for r in rows if lo <= r["p"] < hi]
        if rs:
            for nm, sub in (("all", rs), ("starter", [r for r in rs if r["st"]])):
                if sub:
                    m = sum(1 - r["y"] for r in sub) / len(sub)
                    marg[f"[{lo:.2f},{hi:.2f}) {nm}"] = {"n": len(sub), "miss": round(m, 4), "se": round(float(np.sqrt(m * (1 - m) / len(sub))), 4),
                                                         "served_miss": round(1 - sum(r["p"] for r in sub) / len(sub), 4)}
    res["marginal_bands"] = marg
    res["cells"] = {}
    cellsdef = {**{f"pos {p}": (lambda r, p=p: r["pos"] == p) for p in ("RB", "WR", "TE", "K")},
                **{f"weeks {b}": (lambda r, b=b: week_band(r["w"]) == b) for b in ("1-6", "7-12", "13-17")},
                "starter-level": lambda r: r["st"], "rest": lambda r: not r["st"],
                **{f"prac {q}": (lambda r, q=q: r["prac"] == q or r["p"] >= 1) for q in ("full", "limited", "dnp")}}
    for name, f in cellsdef.items():
        sub = [r for r in rows if f(r)]
        nfl = sum(1 for r in sub if r["p"] < 1)
        if not nfl:
            continue
        c2, s2, _ = build(sub)
        Gc = Grid(IN_GRID, c2, s2, obj, IN_GRID.index(0.95), IN_LAB)
        rd = Gc.read()
        res["cells"][name] = {"n_flaggable": nfl, "thin": nfl < 300, **{k: rd.get(k) for k in ("best", "interval", "plateau", "plateau_centre", "pick_idx", "boot_pick_sd_idx")}}
    res["_G"] = G
    return res


def slight_miss(A) -> dict:
    base = [r for r in A if r["pos"] != "QB" and r["p"] > 0 and r["cat"] != AV.LONG_TERM]
    g = np.array(SL_GRID)

    def build(rows):
        p = np.array([r["p"] for r in rows])
        miss = np.array([1.0 - r["y"] for r in rows])
        st = np.array([r["st"] for r in rows])
        unl = np.array([(not r["listed"]) and r["p"] < 1 for r in rows])
        qf = np.array([r["cat"] == AV.QUESTIONABLE and r["prac"] == "full" for r in rows]).astype(float)
        flag = ((1 - p)[:, None] >= g[None, :] - 1e-9) * unl[:, None]
        cols = []
        for c in (True, False):
            m = (st == c).astype(float)
            cols += [flag * (miss * m)[:, None], flag * m[:, None], np.repeat((qf * miss * m)[:, None], len(g), 1),
                     np.repeat((qf * m)[:, None], len(g), 1)]
        return comp_of(rows, KEY_A, cols)

    def obj(s):
        out = np.zeros(s.shape[1])
        for o in (0, 4):
            out += s[o] - s[o + 1] * (s[o + 2] / np.maximum(s[o + 3], 1.0))
        return out

    comp, seas, _ = build(base)
    G = Grid(SL_GRID, comp, seas, obj, SL_GRID.index(0.10), SL_LAB)
    res = {"rQ": {"starter": float(comp[:, 2, 0].sum() / comp[:, 3, 0].sum()), "rest": float(comp[:, 6, 0].sum() / comp[:, 7, 0].sum()),
                  "n_starter": int(comp[:, 3, 0].sum()), "n_rest": int(comp[:, 7, 0].sum())},
           "curve_K": G.curve(), "pooled": G.read(), "walk": G.walk(), "cells": {}}
    # realised miss by served miss band among unlisted (the marginal reading), and by listing class
    marg = {}
    for lo, hi in zip(SL_GRID[:-1], SL_GRID[1:-1] + [1.0]):
        for nm, f in (("all", lambda r: True), ("starter", lambda r: r["st"])):
            rs = [r for r in base if not r["listed"] and r["p"] < 1 and lo - 1e-9 <= 1 - r["p"] < hi - 1e-9 and f(r)]
            if rs:
                m = sum(1 - r["y"] for r in rs) / len(rs)
                marg[f"[{lo:.2f},{hi:.2f}) {nm}"] = {"n": len(rs), "miss": round(m, 4), "se": round(float(np.sqrt(m * (1 - m) / len(rs))), 4)}
    res["marginal_bands"] = marg
    lst = {}
    for r in base:
        if r["listed"]:
            for k in (f"{r['cat']}|{r['prac']}", f"{r['cat']}|{r['prac']}|starter" if r["st"] else None):
                if k:
                    lst.setdefault(k, []).append(1 - r["y"])
    res["listed_classes"] = {k: {"n": len(v), "miss": round(sum(v) / len(v), 3), "se": round(float(np.sqrt(np.mean(v) * (1 - np.mean(v)) / len(v))), 3)} for k, v in sorted(lst.items()) if len(v) >= 20}
    cellsdef = {**{f"pos {p}": (lambda r, p=p: r["pos"] == p) for p in ("RB", "WR", "TE", "K")},
                **{f"weeks {b}": (lambda r, b=b: week_band(r["w"]) == b) for b in ("1-6", "7-12", "13-17")},
                "starter-level": lambda r: r["st"], "rest": lambda r: not r["st"]}
    for name, f in cellsdef.items():
        sub = [r for r in base if f(r)]
        nfl = sum(1 for r in sub if not r["listed"] and r["p"] < 1)
        if not nfl:
            continue
        c2, s2, _ = build(sub)
        rd = Grid(SL_GRID, c2, s2, obj, SL_GRID.index(0.10), SL_LAB).read()
        res["cells"][name] = {"n_unlisted": nfl, "thin": nfl < 300, **{k: rd.get(k) for k in ("best", "interval", "plateau", "plateau_centre", "pick_idx", "boot_pick_sd_idx")}}
    res["_G"] = G
    return res


def plays_cut(rows, pkey="p", clkey=KEY_A, with_points=True):
    """'He plays iff p >= b': -absolute error of v x [p >= b] (points) and pick-right."""
    g = np.array(B_GRID)
    p = np.array([r[pkey] for r in rows])
    y = np.array([float(r["y"]) for r in rows])
    say = (p[:, None] >= g[None, :] - 1e-9).astype(float)
    right = (say == y[:, None]).astype(float)
    one = np.ones_like(say)
    cols = [right, one]
    if with_points:
        v = np.array([r["v"] for r in rows])
        a = np.array([r["a"] for r in rows])
        cols.append(-np.abs(a[:, None] - v[:, None] * say))
    comp, seas, _ = comp_of(rows, clkey, cols)
    ctl = B_GRID.index(0.5)
    Gp = Grid(B_GRID, comp, seas, lambda s: s[0] / np.maximum(s[1], 1), ctl)
    Gm = Grid(B_GRID, comp, seas, (lambda s: s[2] / np.maximum(s[1], 1)), ctl) if with_points else None
    return Gp, Gm


def cut_report(rows, cells: dict, pkey="p", clkey=KEY_A, with_points=True, min_n=300) -> dict:
    Gp, Gm = plays_cut(rows, pkey, clkey, with_points)
    main = Gm or Gp
    res = {"n": len(rows), "pick_right": {"curve": Gp.curve(), "pooled": Gp.read(), "walk": Gp.walk()}}
    if Gm:
        res["neg_mae"] = {"curve": Gm.curve(), "pooled": Gm.read(), "walk": Gm.walk()}
    res["cells"] = {}
    pooled_idx, pooled_sd = main.read()["pick_idx"], main.read()["boot_pick_sd_idx"]
    for name, f in cells.items():
        sub = [r for r in rows if f(r)]
        if len(sub) < 30:
            continue
        gp, gm = plays_cut(sub, pkey, clkey, with_points)
        rd = (gm or gp).read()
        rp = gp.read()
        sd = rd.get("boot_pick_sd_idx")
        zint = None if sd is None else (rd["pick_idx"] - pooled_idx) / max(1e-9, float(np.hypot(sd, pooled_sd)))
        res["cells"][name] = {"n": len(sub), "thin": len(sub) < min_n, "best": rd["best"], "interval": rd.get("interval"),
                              "plateau": rd.get("plateau"), "plateau_centre": rd.get("plateau_centre"),
                              "pick_right_best": rp["best"], "interaction_z": None if zint is None else round(zint, 2),
                              "z_best_vs_control": rd.get("z_vs_control")}
    res["_G"] = main
    res["_Gp"] = Gp
    return res


def reliability(rows, pkey="p") -> dict:
    out = {}
    for lo in [i / 10 for i in range(10)]:
        rs = [r for r in rows if lo <= r[pkey] < lo + 0.1 + (1e-9 if lo >= 0.9 else 0)]
        if rs:
            n = len(rs)
            rate = sum(r["y"] for r in rs) / n
            out[f"{lo:.1f}-{lo + 0.1:.1f}"] = {"n": n, "pred": round(sum(r[pkey] for r in rs) / n, 3), "obs": round(rate, 3),
                                             "se": round(float(np.sqrt(max(rate * (1 - rate), 1e-9) / n)), 3)}
    return out


# ---------------------------------------------------------------------------------------------------------------
def frame_c(cache: Path):
    import returns as R
    import returns_fit as RF
    x = json.loads((cache / "ret_rows.json").read_text())
    rows = x["rows"]
    last26 = max(r["week"] for r in rows if r["season"] == 2026)
    out = []
    for s in range(2021, 2027):
        model = RF.season_model(rows, s)
        for r in rows:
            if r["season"] != s:
                continue
            st = RF.row_state(r)
            lab = R.labels(r) if s < 2026 else R.labels(r, last26)
            cv = model.curve(st)
            for j in range(1, R.HORIZON + 1):
                if lab[j] is None:
                    continue
                out.append({"s": s, "j": j, "y": lab[j], "p": float(cv[j]), "spell": RF.spell_key(r), "status": r["status"],
                            "pos": r["pos"], "missed": r["missed"]})
    return out


# ---------------------------------------------------------------------------------------------------------------
def frame_b(cache: Path, A, active_only=True) -> list[dict]:
    """League team-weeks: starters (best lineup on p x v) and bench, from frame A's rows."""
    by = {(r["s"], r["w"], r["id"]): r for r in A}
    cfg = json.loads((ROOT / "config.json").read_text())
    out = []
    for season in (2023, 2024, 2025, 2026):
        lid = SF.LEAGUES.get(season) or cfg["league_id"]
        lf = cache / f"sim_league_{lid}.json"
        if not lf.exists():
            lf = cache / f"sleeper_league_{lid}.json"
        league = json.loads(lf.read_text())
        slots = [s for s in LU.starting_slots(league["roster_positions"]) if s != "DEF"]
        for wk in range(2, 18):
            f = (cache / f"sleeper_league_{lid}_matchups_{wk}.json") if season == 2026 else (cache / f"sim_matchups_{season}_{wk}.json")
            if not f.exists():
                continue
            for m in json.loads(f.read_text()):
                ps = [by[(season, wk, str(x))] for x in (m.get("players") or []) if (season, wk, str(x)) in by]
                if active_only:             # a no-line player long off the field is out on a live board (Sleeper's status)
                    ps = [r for r in ps if r["act"]]
                if len(ps) < 5:
                    continue
                left = sorted([r for r in ps if r["p"] > 0], key=lambda r: (-r["p"] * r["v"], r["id"]))
                starters = []
                order = sorted(range(len(slots)), key=lambda i: (len(LU.eligible(slots[i])), i))
                for i in order:
                    for r in left:
                        if LU.can_start(r["pos"], slots[i]):
                            starters.append((slots[i], r))
                            left.remove(r)
                            break
                ids = {r["id"] for _, r in starters}
                out.append({"s": season, "w": wk, "rid": m["roster_id"], "starters": starters,
                            "bench": [r for r in ps if r["id"] not in ids]})
    return out


def subs_plan(tw, in_bar=0.95, slight=0.10, sound=0.5, max_subs=2, everyone=False):
    """Rule 5's allocation, simplified: flagged starters, sound subs who fit, one each, order by (not slight,
    (1 - p) x the sub's expected points). Returns (points won back, flags, unlisted flags)."""
    cand = []
    flags = unl = 0
    for slot, r in tw["starters"]:
        listed = r["listed"]
        if not (listed or r["p"] < in_bar or everyone):
            continue
        flags += 1
        unl += (not listed)
        sl = (not listed) and (1 - r["p"]) < slight
        for b in tw["bench"]:
            if (not b["listed"]) and b["p"] >= sound and b["p"] > 0 and LU.can_start(b["pos"], slot):
                cand.append((sl, -(1 - r["p"]) * b["p"] * b["v"], r["id"], b["id"], r, b))
    cand.sort(key=lambda c: c[:4])
    used_s, used_b, won = set(), set(), 0.0
    for sl, _, sid, bid, r, b in cand:
        if len(used_s) >= max_subs:
            break
        if sid in used_s or bid in used_b:
            continue
        used_s.add(sid)
        used_b.add(bid)
        if not r["y"]:
            won += b["a"]
    return won, flags, unl


def replay(B) -> dict:
    n_ts = len({(t["s"], t["rid"]) for t in B})
    seas = np.array([t["s"] for t in B])
    res = {"team_weeks": len(B), "team_seasons": n_ts}

    def grid_of(fn, grid, labels, control):
        comp = np.zeros((len(B), 3, len(grid)))
        for i, t in enumerate(B):
            for k, x in enumerate(grid):
                comp[i, :, k] = fn(t, x)
        G = Grid(grid, comp, seas, lambda s: s[0] / n_ts, control, labels)
        rd = G.read()
        dz = {}
        for lab in ("0.45", "0.55", "0.60", "0.40", "all"):
            if lab in labels and labels.index(lab) != control:
                i = labels.index(lab)
                sc = G.score()
                dz[lab] = {"gain_vs_control": round(float(sc[i] - sc[control]), 3), "z": G.z_on(None, i), "z_2026": G.z_on(seas == 2026, i)}
        return {"derived_vs_control": dz, "points_per_team_season": G.curve(), "flags_per_team_week": {l: round(float(v) / len(B), 3) for l, v in zip(labels, comp[:, 1, :].sum(0))},
                "unlisted_flags_per_team_week": {l: round(float(v) / len(B), 3) for l, v in zip(labels, comp[:, 2, :].sum(0))},
                "pooled": rd, "walk": G.walk(), "se_vs_best": None}

    res["in_doubt"] = grid_of(lambda t, x: subs_plan(t, in_bar=x, everyone=x > 1), IN_GRID, IN_LAB, IN_GRID.index(0.95))
    res["slight"] = grid_of(lambda t, s: subs_plan(t, slight=s), SL_GRID, SL_LAB, SL_GRID.index(0.10))
    res["no_limit_in_doubt"] = grid_of(lambda t, x: subs_plan(t, in_bar=x, everyone=x > 1, max_subs=99), IN_GRID, IN_LAB, IN_GRID.index(0.95))
    SG = [0.0] + B_GRID
    SLAB = [f"{x:.2f}" for x in SG]
    res["sub_sound_cover"] = grid_of(lambda t, b: subs_plan(t, sound=b), SG, SLAB, SG.index(0.5))

    # the sub chosen for every starter spot at bar b: his points (a) per spot, (b) when the starter sat
    comp = np.zeros((len(B), 3, len(SG)))
    low = 0
    for i, t in enumerate(B):
        for slot, r in t["starters"]:
            fit = [b for b in t["bench"] if not b["listed"] and b["p"] > 0 and LU.can_start(b["pos"], slot)]
            low += any(b["p"] < 0.5 for b in fit)
            for k, x in enumerate(SG):
                c = [b for b in fit if b["p"] >= x]
                if c:
                    b = max(c, key=lambda b: (b["p"] * b["v"], b["id"]))
                    comp[i, 0, k] += b["a"]
                    comp[i, 2, k] += b["a"] * (1 - r["y"])
            comp[i, 1, :] += 1
    G1 = Grid(SG, comp, seas, lambda s: s[0] / n_ts, SG.index(0.5), SLAB)
    G2 = Grid(SG, comp, seas, lambda s: s[2] / n_ts, SG.index(0.5), SLAB)
    res["sub_choice_every_spot"] = {"points_per_team_season": G1.curve(), "pooled": G1.read(), "walk": G1.walk(),
                                    "spots": int(comp[:, 1, 0].sum()), "spots_with_a_sub_under_0.5": int(low)}
    res["sub_choice_when_starter_sat"] = {"points_per_team_season": G2.curve(), "pooled": G2.read(), "walk": G2.walk()}
    return res


def strip(d):
    if isinstance(d, dict):
        return {str(k): strip(v) for k, v in d.items() if not str(k).startswith("_")}
    if isinstance(d, (list, tuple)):
        return [strip(x) for x in d]
    if isinstance(d, (np.floating, np.integer)):
        return d.item()
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    cache, out = Path(a.cache), Path(a.out)
    fa = out / "frame_a.json"
    A = json.loads(fa.read_text()) if fa.exists() else frame_a(cache)
    ALL = A
    A = [r for r in A if r["act"]]          # played one of his last two weeks (frame.py); ALL only for the replay
    res = {}
    want = lambda k: not a.only or k in a.only.split(",")  # noqa: E731
    if want("calibration"):
        res["calibration"] = calibration(A)
        res["calibration"]["not_active_lately"] = calibration([r for r in ALL if not r["act"]])["all_nonQB"]
    if want("in_doubt_p"):
        res["in_doubt_p"] = in_doubt(A)
    if want("in_doubt_p"):
        qb = [r for r in A if r["pos"] == "QB" and r["p"] > 0 and r["cat"] != AV.LONG_TERM]
        t = {}
        for nm, f in (("starter-level unlisted", lambda r: r["st"] and not r["listed"]), ("rest unlisted", lambda r: not r["st"] and not r["listed"])):
            for lo, hi in ((0, .5), (.5, .8), (.8, .9), (.9, .93), (.93, .94), (.94, .95), (.95, .96), (.96, .98), (.98, 1.01)):
                rs = [r for r in qb if f(r) and lo <= r["p"] < hi]
                if rs:
                    m = sum(1 - r["y"] for r in rs) / len(rs)
                    t[f"{nm} [{lo},{hi})"] = {"n": len(rs), "miss": round(m, 3), "se": round(float(np.sqrt(m * (1 - m) / len(rs))), 3)}
        res["in_doubt_p"]["QB_bands"] = t
    if want("slight_miss"):
        res["slight_miss"] = slight_miss(A)
    if want("sub_sound_p"):
        rows = [r for r in A if 0 < r["p"] < 1 and r["cat"] != AV.LONG_TERM and r["pos"] != "QB"]
        cells = {"unlisted": lambda r: not r["listed"], "listed": lambda r: r["listed"],
                 **{f"pos {p}": (lambda r, p=p: r["pos"] == p) for p in ("RB", "WR", "TE", "K")},
                 **{f"weeks {b}": (lambda r, b=b: week_band(r["w"]) == b) for b in ("1-6", "7-12", "13-17")},
                 "starter-level": lambda r: r["st"], "rest": lambda r: not r["st"],
                 "listed starter-level": lambda r: r["listed"] and r["st"], "unlisted rest": lambda r: not r["listed"] and not r["st"],
                 "p in [0.25,0.75]": lambda r: 0.25 <= r["p"] <= 0.75}
        res["sub_sound_p"] = cut_report(rows, cells)
        res["sub_sound_p"]["reliability"] = reliability(rows)
        res["sub_sound_p"]["reliability_listed"] = reliability([r for r in rows if r["listed"]])
        res["sub_sound_p"]["reliability_unlisted"] = reliability([r for r in rows if not r["listed"]])
        qb = [r for r in A if 0 < r["p"] < 1 and r["cat"] != AV.LONG_TERM and r["pos"] == "QB"]
        res["sub_sound_p"]["QB"] = strip(cut_report(qb, {}))
        res["sub_sound_p"]["QB"]["reliability"] = reliability(qb)
    if want("p_back_available"):
        C = frame_c(cache)
        cells = {**{f"status {s}": (lambda r, s=s: r["status"] == s) for s in ("Out", "Doubtful", "IR")},
                 **{f"pos {p}": (lambda r, p=p: r["pos"] == p) for p in ("QB", "RB", "WR", "TE")},
                 "j 1": lambda r: r["j"] == 1, "j 2-3": lambda r: r["j"] in (2, 3), "j 4+": lambda r: r["j"] >= 4,
                 "no game missed": lambda r: r["missed"] == 0, "1+ missed": lambda r: r["missed"] > 0,
                 "p in [0.25,0.75]": lambda r: 0.25 <= r["p"] <= 0.75}
        ck = lambda r: r["spell"]  # noqa: E731
        res["p_back_available"] = cut_report(C, cells, clkey=ck, with_points=False)
        res["p_back_available"]["reliability"] = reliability(C)
        res["p_back_available"]["rows_by_season"] = {s: sum(1 for r in C if r["s"] == s) for s in range(2021, 2027)}
    if want("replay"):
        B = frame_b(cache, ALL)
        res["replay"] = replay(B)
        res["replay_every_rostered_row"] = {"in_doubt": replay(frame_b(cache, ALL, active_only=False))["in_doubt"]["points_per_team_season"]}
    Gs = {k: v for k, v in res.items() if isinstance(v, dict) and "_G" in v}
    DER = {"in_doubt_p": "0.45", "slight_miss": "0.55", "sub_sound_p": 0.6, "p_back_available": 0.5}
    for k, v in Gs.items():
        G = v["_G"]
        lab = DER[k]
        i = G.labels.index(lab) if lab in G.labels else (G.grid.index(lab) if lab in G.grid else None)
        if i is not None:
            sc = G.score()
            v["derived_check"] = {"derived": lab, "pooled_z": G.z_on(None, i), "z_2026": G.z_on(G.seasons == 2026, i),
                                  "gain_vs_control": float(sc[i] - sc[G.control]),
                                  "by_season_gain": {int(t): float(G.score(G.seasons == t)[i] - G.score(G.seasons == t)[G.control]) for t in sorted(set(G.seasons.tolist()))}}
            if k == "sub_sound_p":
                Gp = v["_Gp"]
                j = Gp.grid.index(0.4)
                v["derived_check"]["pick_right_0.40"] = {"pooled_z": Gp.z_on(None, j), "z_2026": Gp.z_on(Gp.seasons == 2026, j)}
    import pickle
    (out / "grids.pkl").write_bytes(pickle.dumps({k: (v["_G"].grid, v["_G"].comp, v["_G"].seasons, v["_G"].control, v["_G"].labels) for k, v in Gs.items()}))
    res = strip(res)
    name = ("ext_" if os.environ.get("AVAIL_EXT") else "") + ("results.json" if not a.only else f"results_{a.only.replace(',', '_')}.json")
    (out / name).write_text(json.dumps(res, indent=1))
    if a.record:
        import reg
        r = reg.register()
        for idea in reg.IDEAS:
            if idea in res:
                extra = {"replay": res.get("replay")} if idea != "calibration" and "replay" in res else {}
                r.record(idea, "derive", {**res[idea], **extra, "grid_extended_past_the_registered_edge": bool(os.environ.get("AVAIL_EXT")),
                                          "frame_notes": "if-plays number = the row's `recent` (sim_proj.json leaks the outcome); rows of players who played one of their last two weeks; K has no `recent` and is left out"})
    print("wrote", out / name)


if __name__ == "__main__":
    main()
