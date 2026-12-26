"""The QB in-doubt cut: the scores, exactly as registered in reg.py (which ran first). Research only (numpy).

    python3 scripts/dev/qbdoubt/inputs.py          # first: rebuilds and checks the inputs
    python3 scripts/dev/qbdoubt/run.py [<out folder>] [--frame FILE] [--record] [--cache DIR] [--league-dir DIR ...]

Inputs default to the durable places (reports/qb_in_doubt_cut/, then .cache/research/qbdoubt/, then .cache):
the frame is --frame, else <out folder>/frame.json when it exists (the round-1 form), else the committed round-1 frame
reports/qb_in_doubt_cut/frame.json.gz, else .cache/research/qbdoubt/frame.json (scripts/dev/qbkcalib/frame.py).
League files of the auto-sub replay: reports/qb_in_doubt_cut/league_inputs.json.gz (packed: roster_positions and
matchup roster_id/players), then the cache; --league-dir replaces the pack by folders searched after the cache
(sim_matchups_<season>_<week>.json, sleeper_league_<id>_matchups_<week>.json, league files with roster_positions).
RB/WR/TE/K rows: data/training/rows_<y>.json.gz and the cache's matrix_rows_2026_<ww>.json (weeks and sha256 in
scores.json `inputs`). <out folder> (default .cache/research/qbdoubt/) receives scores.json. Paths in any output are
repo-relative. --record appends to the registry (round 1 only; never on a reproduction).
A flag cut only: no chance of playing and no projection is changed by any variant (asserted).
"""
from __future__ import annotations

import gzip
import importlib.util
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(HERE))

import lineup as LU  # noqa: E402
import pairwise  # noqa: E402
import protocol  # noqa: E402
import sim_fit as SF  # noqa: E402
import status as AV  # noqa: E402
import inputs as IN  # noqa: E402
from reg import BAR, GRID, IDEA, PRIMARY, REG, VARIANTS  # noqa: E402

SEED = 20261224
NB = 1000
RNG = np.random.default_rng(SEED)
FULL = [round(0.01 * i, 2) for i in range(1, 100)]          # 0.01 .. 0.99; GRID is FULL[49:]
LO0 = FULL.index(GRID[0])
CTRL = 0.95
WALK = (2022, 2023, 2024, 2025, 2026)
SOUND = "the flag should say a QB is over 5% to sit; a healthy expected starter served 93-96% sits 1-2%"
MIN_CELL = 300
MIN_TS = 30
SLIGHT = AV.SLIGHT_MISS
SL_GRID = [0.0, 0.02, 0.04, 0.05, 0.06, 0.07, 0.08, 0.10, 0.12, 0.15, 0.20, 0.25, 0.30, 0.40, 9.0]


def load(name, path, first=None):
    if first:
        sys.path.insert(0, str(first))
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    if first:
        sys.path.remove(str(first))
        sys.modules.pop("frame", None)
    return m


def scored(r) -> bool:
    return (r["pos"] == "QB" and not r["listed"] and 0 < r["p"] < 1 and r["status"] != "IR (off report)" and bool(r["act"]))


KEY = lambda r: (r["s"], r["w"], r["team"])  # noqa: E731


# ---------------------------------------------------------------------------------------------------------------
# J on the grid, per team-game
# ---------------------------------------------------------------------------------------------------------------
class Curve:
    """comp[cluster, 2, FULL]: flagged sat count and flagged row count at each cut (a QB is flagged when p < c)."""

    def __init__(self, rows):
        self.rows = rows
        ids = {}
        self.ix = np.array([ids.setdefault(KEY(r), len(ids)) for r in rows], dtype=int)
        self.n = len(ids)
        self.seas = np.zeros(self.n, int)
        for r, i in zip(rows, self.ix):
            self.seas[i] = r["s"]
        p = np.array([r["p"] for r in rows])
        sat = np.array([1.0 - r["y"] for r in rows])
        fl = (p[:, None] < np.array(FULL)[None, :]).astype(float)
        self.comp = np.zeros((self.n, 2, len(FULL)))
        np.add.at(self.comp[:, 0, :], self.ix, fl * sat[:, None])
        np.add.at(self.comp[:, 1, :], self.ix, fl)
        self.nflag = self.comp[:, 1, :].sum(0)            # the run structure: equal count = the same rows flagged

    def sums(self, mask=None, w=None):
        c = self.comp if mask is None else self.comp[mask]
        return c.sum(0) if w is None else np.tensordot(w, c, axes=(0, 0))

    def J(self, mask=None, w=None, bar=BAR):
        s = self.sums(mask, w)
        return s[0] - bar * s[1]

    def pick(self, mask=None, w=None, bar=BAR) -> dict:
        """The registered pick: argmax of J on GRID; a run of cuts flagging the same rows is one value, its
        midpoint rounded down; the lowest among distinct maxima; the grid extended by 0.05 while the best run
        touches the low edge (0.99 is the top)."""
        s = self.sums(mask, w)
        J, nf = s[0] - bar * s[1], np.round(s[1], 9)
        lo = LO0
        while True:
            best = J[lo:].max()
            i = lo + int(np.argmax(J[lo:] >= best - 1e-9))        # lowest cut at the maximum
            a = b = i
            while a > lo and nf[a - 1] == nf[i]:
                a -= 1
            while b < len(FULL) - 1 and nf[b + 1] == nf[i]:
                b += 1
            if a > lo or lo == 0:
                break
            lo = max(0, lo - 5)
        mid = math.floor((FULL[a] + FULL[b]) / 2 * 100 + 1e-9) / 100
        return {"cut": round(mid, 2), "run": [FULL[a], FULL[b]], "J": float(best), "grid_from": FULL[lo],
                "touches_top": b == len(FULL) - 1, "flagged_none": bool(nf[b] == 0), "idx": FULL.index(round(mid, 2))}

    def boot_picks(self, mask=None, bar=BAR, also=None):
        c_mask = np.ones(self.n, bool) if mask is None else mask
        idx = np.flatnonzero(c_mask)
        out, other = [], []
        for _ in range(NB):
            w = np.zeros(self.n)
            np.add.at(w, RNG.choice(idx, len(idx)), 1.0)
            out.append(self.pick(w=w, bar=bar)["cut"])
            if also is not None:
                other.append(also(w))
        return np.array(out), other

    def readings(self, mask=None, bar=BAR) -> dict:
        """Pooled optimum with its bootstrap interval, and the plateau centre (median of grid values within 1 SE)."""
        pk = self.pick(mask, bar=bar)
        J = self.J(mask, bar=bar)
        lo = FULL.index(pk["grid_from"])
        c_mask = np.ones(self.n, bool) if mask is None else mask
        idx = np.flatnonzero(c_mask)
        bt = np.empty((NB, len(FULL)))
        picks = []
        for k in range(NB):
            w = np.zeros(self.n)
            np.add.at(w, RNG.choice(idx, len(idx)), 1.0)
            bt[k] = self.J(w=w, bar=bar)
            picks.append(self.pick(w=w, bar=bar)["cut"])
        b = pk["idx"]
        se = (bt - bt[:, [b]]).std(0)
        plat = [FULL[i] for i in range(lo, len(FULL)) if J[b] - J[i] <= se[i] + 1e-12 or i == b]
        ci = FULL.index(CTRL)
        dd = bt[:, b] - bt[:, ci]
        picks = np.array(picks)
        return {"optimum": pk["cut"], "run": pk["run"], "J_optimum": round(pk["J"], 3), "J_control": round(float(J[ci]), 3),
                "interval_95": [float(np.percentile(picks, 2.5)), float(np.percentile(picks, 97.5))],
                "interval_68": [float(np.percentile(picks, 16)), float(np.percentile(picks, 84))],
                "boot_pick_sd": round(float(picks.std()), 4), "share_boot_pick_at_or_over_0.95": float((picks >= CTRL).mean()),
                "plateau": [plat[0], plat[-1]], "plateau_n": len(plat),
                "plateau_centre": math.floor(float(np.median(plat)) * 100 + 1e-9) / 100,
                "z_optimum_vs_control": round(float((J[b] - J[ci]) / dd.std()), 2) if dd.std() > 0 else 0.0,
                "control_in_plateau": CTRL in plat, "grid_from": pk["grid_from"], "touches_top": pk["touches_top"],
                "curve": {f"{c:.2f}": round(float(J[i]), 3) for i, c in enumerate(FULL) if i >= lo},
                "flagged_at": {f"{c:.2f}": int(self.sums(mask)[1][i]) for i, c in enumerate(FULL) if i >= lo}}


def boot_sd_sum(v):
    v = np.asarray(v, float)
    if len(v) < 5:
        return None
    return float(v[RNG.integers(0, len(v), (NB, len(v)))].sum(1).std())


def leg(vals, n_rows=None) -> dict:
    """Per-cluster differences -> {gain (mean per team-game), se, z, n, total}."""
    v = np.asarray(vals, float)
    n = len(v)
    if not n:
        return {"gain": 0.0, "se": None, "z": None, "n": 0, "total": 0.0}
    sd = boot_sd_sum(v)
    tot = float(v.sum())
    se = None if sd is None else sd / n
    z = None if se is None else (0.0 if tot == 0 and se == 0 else (tot / n / se if se > 0 else None))
    return {"gain": round(tot / n, 6), "se": None if se is None else round(se, 6), "z": None if z is None else round(z, 2),
            "n": n if n_rows is None else n_rows, "clusters": n, "total": round(tot, 3)}


# ---------------------------------------------------------------------------------------------------------------
# Flags, how often flagged rows sat, the J difference and the verdict legs: one function for every variant
# ---------------------------------------------------------------------------------------------------------------
def flag_table(rows, fl) -> dict:
    def tab(m):
        f = [r for r, x, k in zip(rows, fl, m) if k and x]
        u = [r for r, x, k in zip(rows, fl, m) if k and not x]
        sf, su = sum(1 - r["y"] for r in f), sum(1 - r["y"] for r in u)
        return {"rows": len(f) + len(u), "flagged": len(f), "flagged_pct": round(100 * len(f) / max(1, len(f) + len(u)), 1),
                "flagged_sat": int(sf), "flagged_sat_pct": round(100 * sf / len(f), 1) if f else None,
                "unflagged_sat": int(su), "unflagged_sat_pct": round(100 * su / len(u), 1) if u else None,
                "flags_per_sit_caught": round(len(f) / sf, 1) if sf else None,
                "sits_caught_pct": round(100 * sf / (sf + su), 1) if sf + su else None}
    out = {}
    for lv, f in (("all", lambda r: True), ("starter_level", lambda r: r["st"])):
        d = {"pooled": tab([f(r) for r in rows]), "2022-26": tab([f(r) and r["s"] >= 2022 for r in rows])}
        for s in sorted({r["s"] for r in rows}):
            d[str(s)] = tab([f(r) and r["s"] == s for r in rows])
        out[lv] = d
    return out


def j_legs(rows, fl, ctrl, bar=BAR) -> dict:
    """Per-cluster J(variant) - J(control), per season, pooled 2022-26, 2026, targeted (starter-level)."""
    d = np.array([((1 - r["y"]) - bar) * (float(a) - float(b)) for r, a, b in zip(rows, fl, ctrl)])
    jv = np.array([((1 - r["y"]) - bar) * float(a) for r, a in zip(rows, fl)])
    jc = np.array([((1 - r["y"]) - bar) * float(b) for r, b in zip(rows, ctrl)])

    def by_cluster(mask, x=d):
        acc = defaultdict(float)
        for r, v, k in zip(rows, x, mask):
            if k:
                acc[KEY(r)] += v
        return acc

    per = {}
    for s in WALK:
        m = [r["s"] == s for r in rows]
        c = by_cluster(m)
        e = leg(list(c.values()))
        n = max(1, len(c))
        e["mae_a"] = round(-float(sum(by_cluster(m, jc).values())) / n, 6)     # protocol reads an error: -J per team-game
        e["mae_b"] = round(-float(sum(by_cluster(m, jv).values())) / n, 6)
        e["rows_changed"] = int(sum(1 for r, a, b in zip(rows, fl, ctrl) if r["s"] == s and a != b))
        per[s] = e
    mw = [r["s"] in WALK for r in rows]
    mt = [r["s"] in WALK and r["st"] for r in rows]
    out = {"per_season": per, "pooled_bootstrap": leg(list(by_cluster(mw).values())),
           "targeted": leg(list(by_cluster(mt).values()), n_rows=int(sum(mt))),
           "targeted_2026": leg(list(by_cluster([k and r["s"] == 2026 for r, k in zip(rows, mt)]).values())),
           "J_variant_2022_26": round(float(sum(v for v, k in zip(jv, mw) if k)), 3),
           "J_control_2022_26": round(float(sum(v for v, k in zip(jc, mw) if k)), 3),
           "J_2021": round(float(sum(v for v, r in zip(d, rows) if r["s"] == 2021)), 3)}
    return out


def stability(rows, fl) -> dict:
    """Starter-level scored rows: the share whose flag differs from the same QB's previous scored week (same
    season); the share flagged per season and its range."""
    f = {(r["s"], r["w"], r["id"]): bool(x) for r, x in zip(rows, fl)}
    by = defaultdict(list)
    for r in rows:
        by[(r["s"], r["id"])].append(r["w"])
    n = flips = 0
    per = defaultdict(lambda: [0, 0, 0, 0])
    for r in rows:
        if not r["st"]:
            continue
        per[r["s"]][2] += 1
        per[r["s"]][3] += f[(r["s"], r["w"], r["id"])]
        prev = [w for w in by[(r["s"], r["id"])] if w < r["w"]]
        if not prev:
            continue
        n += 1
        per[r["s"]][0] += 1
        x = f[(r["s"], r["w"], r["id"])] != f[(r["s"], max(prev), r["id"])]
        flips += x
        per[r["s"]][1] += x
    share = {str(s): round(100 * v[3] / max(1, v[2]), 1) for s, v in sorted(per.items())}
    wf = [v for s, v in per.items() if s in WALK]
    sw = [x for s, x in share.items() if int(s) in WALK]
    return {"pairs": n, "flips": int(flips), "flip_pct": round(100 * flips / max(1, n), 2),
            "flip_pct_2022_26": round(100 * sum(v[1] for v in wf) / max(1, sum(v[0] for v in wf)), 2),
            "flagged_pct_range_2022_26": round(max(sw) - min(sw), 1),
            "flip_pct_by_season": {str(s): round(100 * v[1] / max(1, v[0]), 1) for s, v in sorted(per.items())},
            "flagged_by_season": {str(s): f"{v[3]}/{v[2]}" for s, v in sorted(per.items())},
            "flagged_pct_by_season": share, "flagged_pct_range": round(max(share.values()) - min(share.values()), 1)}


def counterfactual(rows, fl, qb13) -> dict:
    """Thin-leg replacement: sum over flagged starter-level rows of sat x the 13th QB's `recent` that week."""
    tot = caught = flagged = sat_all = 0.0
    missed = 0.0
    for r, x in zip(rows, fl):
        if not r["st"]:
            continue
        sat = 1 - r["y"]
        sat_all += sat
        v13 = qb13.get((r["s"], r["w"]), 0.0)
        if x:
            flagged += 1
            caught += sat
            tot += sat * v13
        else:
            missed += sat * v13
    return {"points": round(tot, 2), "points_left_unflagged": round(missed, 2), "flags": int(flagged), "sits_caught": int(caught),
            "sits_all": int(sat_all), "flags_per_sit_caught": round(flagged / caught, 1) if caught else None}


# ---------------------------------------------------------------------------------------------------------------
# Decision leg 1: the auto-sub replay (availcuts frame_b / subs_plan with a QB-specific flag)
# ---------------------------------------------------------------------------------------------------------------
class Packed:
    """reports/qb_in_doubt_cut/league_inputs.json.gz read as a league folder: find() returns a member key."""

    def __init__(self, path: Path):
        self.path = path
        d = IN.read_json(path)
        self.files = {f"league_{lid}.json": {"roster_positions": lg["roster_positions"]} for lid, lg in d["leagues"].items()}
        for season, weeks in d["matchups"].items():
            for wk, ms in weeks.items():
                self.files[f"sim_matchups_{season}_{wk}.json"] = ms

    def __truediv__(self, name):
        return (self, name)


def find(dirs, *names):
    for d in dirs:
        for n in names:
            if isinstance(d, Packed):
                if n in d.files:
                    return d / n
            elif (d / n).exists():
                return d / n
    return None


def read(f):
    return f[0].files[f[1]] if isinstance(f, tuple) else json.loads(f.read_text())


def where(f) -> str:
    return f"{IN.rel(f[0].path)}:{f[1]}" if isinstance(f, tuple) else IN.rel(f)


MATRIX_2026: dict = {}


def frame_all(cache: Path, QB) -> list[dict]:
    """availcuts frame_a without its sim_proj.json row filter (the file is gone from the shared cache; it was only a
    row filter), for RB/WR/TE/K; QB rows come from the qbkcalib frame (the registration: 'QB rows added')."""
    import sim
    raw = []
    for y in range(2021, 2026):
        raw.extend(json.loads(gzip.decompress((ROOT / "data" / "training" / f"rows_{y}.json.gz").read_bytes())))
    w = 2
    h = IN.hashlib.sha256()
    while (cache / f"matrix_rows_2026_{w:02d}.json").exists():
        b = (cache / f"matrix_rows_2026_{w:02d}.json").read_bytes()
        h.update(b)
        raw.extend(json.loads(b))
        w += 1
    MATRIX_2026.update({"weeks": list(range(2, w)), "sha256": h.hexdigest()})
    kicked = {(r["season"], r["week"], r["team"]) for r in raw if r["pos"] == "K" and r.get("played")}
    out = []
    for r in raw:
        v = r.get("recent")
        if v is None or r["pos"] not in sim.POSITIONS or r["pos"] in ("DEF", "QB") or not r.get("sleeper_id") or r["season"] < 2021:
            continue
        if r["pos"] == "K" and not r.get("played") and (r["season"], r["week"], r["team"]) in kicked:
            continue
        p = r.get("p_play")
        p = 1.0 if p is None else float(p)
        cat = AV.category(r.get("status"))
        out.append({"s": r["season"], "w": r["week"], "pos": r["pos"], "team": r["team"], "id": str(r["sleeper_id"]),
                    "v": float(v), "p": p, "listed": cat != AV.HEALTHY, "y": 1 if r.get("played") else 0,
                    "a": float(r.get("actual") or 0.0) if r.get("played") else 0.0})
    played = {(r["s"], r["w"], r["id"]) for r in out if r["y"]}
    for r in out:
        r["act"] = (r["s"], r["w"] - 1, r["id"]) in played or (r["s"], r["w"] - 2, r["id"]) in played
    out.extend(r for r in QB if r["v"] is not None)
    return out


def frame_b(dirs, A) -> tuple[list[dict], dict]:
    """availcuts frame_b (starters = best lineup on p x v, active players only), league files found in `dirs`."""
    by = {(r["s"], r["w"], r["id"]): r for r in A}
    cfg = json.loads((ROOT / "config.json").read_text())
    out, src = [], {}
    for season in (2023, 2024, 2025, 2026):
        lid = SF.LEAGUES.get(season) or cfg["league_id"]
        lf = find(dirs, f"sim_league_{lid}.json", f"sleeper_league_{lid}.json", f"league_{lid}.json")
        if lf is None:
            src[season] = "no league file"
            continue
        slots = [s for s in LU.starting_slots(read(lf)["roster_positions"]) if s != "DEF"]
        weeks = []
        for wk in range(2, 18):
            f = find(dirs, f"sleeper_league_{lid}_matchups_{wk}.json", f"sim_matchups_{season}_{wk}.json") if season == 2026 \
                else find(dirs, f"sim_matchups_{season}_{wk}.json")
            if f is None:
                continue
            got = 0
            for m in read(f):
                ps = [by[(season, wk, str(x))] for x in (m.get("players") or []) if (season, wk, str(x)) in by]
                ps = [r for r in ps if r["act"]]
                if len(ps) < 5:
                    continue
                left = sorted([r for r in ps if r["p"] > 0], key=lambda r: (-r["p"] * r["v"], r["id"]))
                starters = []
                for i in sorted(range(len(slots)), key=lambda i: (len(LU.eligible(slots[i])), i)):
                    for r in left:
                        if LU.can_start(r["pos"], slots[i]):
                            starters.append((slots[i], r))
                            left.remove(r)
                            break
                ids = {r["id"] for _, r in starters}
                out.append({"s": season, "w": wk, "rid": m["roster_id"], "starters": starters,
                            "bench": [r for r in ps if r["id"] not in ids]})
                got += 1
            if got:
                weeks.append(wk)
        src[season] = {"league_file": where(lf), "weeks": weeks}
    return out, src


def subs_plan(tw, qb_flag, in_bar=0.95, slight=SLIGHT, sound=0.5, max_subs=2):
    """availcuts subs_plan with one change: an unlisted QB is in doubt when qb_flag(r), not when p < in_bar.
    Returns (points won back, flags, unlisted flags, points won back through a QB sub)."""
    cand = []
    flags = unl = 0
    for slot, r in tw["starters"]:
        listed = r["listed"]
        if not (listed or (qb_flag(r) if r["pos"] == "QB" else r["p"] < in_bar)):
            continue
        flags += 1
        unl += (not listed)
        sl = (not listed) and (1 - r["p"]) < slight
        for b in tw["bench"]:
            if (not b["listed"]) and b["p"] >= sound and b["p"] > 0 and LU.can_start(b["pos"], slot):
                cand.append((sl, -(1 - r["p"]) * b["p"] * b["v"], r["id"], b["id"], r, b))
    cand.sort(key=lambda c: c[:4])
    used_s, used_b, won, qwon = set(), set(), 0.0, 0.0
    for sl, _, sid, bid, r, b in cand:
        if len(used_s) >= max_subs:
            break
        if sid in used_s or bid in used_b:
            continue
        used_s.add(sid)
        used_b.add(bid)
        if not r["y"]:
            won += b["a"]
            qwon += b["a"] if r["pos"] == "QB" else 0.0
    return won, flags, unl, qwon


def replay(B, flagsets, AC) -> dict:
    """flagsets: {variant: {(s, w, id): flagged}} for scored rows; any other QB keeps today's p < 0.95."""
    n_ts = len({(t["s"], t["rid"]) for t in B})
    seas = np.array([t["s"] for t in B])
    ctrl_fn = lambda r: r["p"] < CTRL  # noqa: E731
    same = all(abs(subs_plan(t, ctrl_fn)[0] - AC.subs_plan(t)[0]) < 1e-12 and subs_plan(t, ctrl_fn)[1:3] == AC.subs_plan(t)[1:]
               for t in B)
    assert same, "the QB-aware subs_plan must equal availcuts.subs_plan at the control"
    sound_qb = lambda t: [b for b in t["bench"] if b["pos"] == "QB" and not b["listed"] and b["p"] >= 0.5]  # noqa: E731
    ev = {"team_weeks": len(B), "team_seasons": n_ts, "same_as_availcuts_at_control": True}
    qs = [(t, r) for t in B for slot, r in t["starters"] if slot == "QB"]
    ev["starting_qbs"] = len(qs)
    ev["starting_qb_sat"] = sum(1 for t, r in qs if not r["y"])
    ev["starting_qb_with_a_fitting_bench_qb"] = sum(1 for t, r in qs if sound_qb(t))
    ev["starting_qb_sat_with_a_fitting_bench_qb"] = sum(1 for t, r in qs if not r["y"] and sound_qb(t))
    ev["team_seasons_starting_qb_sat"] = len({(t["s"], t["rid"]) for t, r in qs if not r["y"]})
    ev["team_seasons_sat_with_a_fitting_bench_qb"] = len({(t["s"], t["rid"]) for t, r in qs if not r["y"] and sound_qb(t)})
    ev["team_seasons_with_a_fitting_bench_qb"] = len({(t["s"], t["rid"]) for t, r in qs if sound_qb(t)})
    ev["unlisted_starting_qb_p_under_1"] = sum(1 for t, r in qs if not r["listed"] and r["p"] < 1)
    base = np.array([subs_plan(t, ctrl_fn) for t in B])
    out = {"events": ev, "variants": {}}
    for name, fs in flagsets.items():
        fn = lambda r, fs=fs: fs.get((r["s"], r["w"], r["id"]), r["p"] < CTRL)  # noqa: E731
        x = np.array([subs_plan(t, fn) for t in B])
        d = x[:, 0] - base[:, 0]
        sd, sd26 = boot_sd_sum(d), boot_sd_sum(d[seas == 2026])
        qf = sum(1 for t, r in qs if not r["listed"] and fn(r))
        qfb = sum(1 for t, r in qs if not r["listed"] and fn(r) and sound_qb(t))
        tse = len({(t["s"], t["rid"]) for t, r in qs if not r["listed"] and fn(r) and sound_qb(t)})
        out["variants"][name] = {
            "points_won_back_per_team_season": round(float(x[:, 0].sum()) / n_ts, 3),
            "of_which_through_a_qb_sub": round(float(x[:, 3].sum()) / n_ts, 3),
            "gain_vs_control_per_team_season": round(float(d.sum()) / n_ts, 4),
            "z": None if sd is None else (0.0 if d.sum() == 0 and sd == 0 else round(float(d.sum() / sd), 2) if sd > 0 else None),
            "z_2026": None if sd26 is None else (0.0 if d[seas == 2026].sum() == 0 and sd26 == 0 else round(float(d[seas == 2026].sum() / sd26), 2) if sd26 > 0 else None),
            "team_weeks_changed": int((d != 0).sum()), "flags_per_team_week": round(float(x[:, 1].sum()) / len(B), 3),
            "unlisted_flags_per_team_week": round(float(x[:, 2].sum()) / len(B), 3),
            "unlisted_starting_qbs_flagged": qf, "of_which_with_a_fitting_bench_qb": qfb,
            "team_seasons_flagged_qb_with_a_fitting_bench_qb": tse,
            "by_season_gain": {str(s): round(float(d[seas == s].sum()), 2) for s in sorted(set(seas.tolist()))}}
    thin = ev["team_seasons_sat_with_a_fitting_bench_qb"] < MIN_TS
    out["thin"] = bool(thin)
    out["thin_rule"] = (f"thin when under {MIN_TS} team-seasons hold the paying event (a starting QB who sat with a sound bench QB "
                        f"who fits): {ev['team_seasons_sat_with_a_fitting_bench_qb']} of {n_ts}")
    return out


# ---------------------------------------------------------------------------------------------------------------
def nested(C: Curve, bar_of=None) -> dict:
    """Season S flagged at the cut that maximises J on all earlier seasons (2021 keeps 0.95)."""
    picks = {2021: {"cut": CTRL, "note": "no earlier season: keeps the control"}}
    for s in list(WALK) + [2027]:
        m = C.seas < s
        bar = BAR if bar_of is None else bar_of(s)
        pk = C.pick(m, bar=bar)
        pk["bar"] = round(float(bar), 4)
        pk["train_clusters"] = int(m.sum())
        picks[s] = pk
    return picks


def main():
    args = sys.argv[1:]
    takes = {"--cache", "--league-dir", "--frame"}
    pos = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] not in takes)]
    outp = Path(pos[0]) if pos else IN.BIG
    cache = Path(args[args.index("--cache") + 1]) if "--cache" in args else ROOT / ".cache"
    league_dirs = [Path(args[i + 1]) for i, a in enumerate(args) if a == "--league-dir"]
    dirs = [cache] + league_dirs if league_dirs else [Packed(IN.LEAGUE), cache]
    fpath = IN.frame_path(args[args.index("--frame") + 1] if "--frame" in args
                          else (outp / "frame.json") if pos and (outp / "frame.json").exists() else None)
    reg = protocol.Registry(REG)
    assert reg.primary(IDEA) == PRIMARY and all(reg.entry(IDEA, v) is not None for v in VARIANTS), "register first (reg.py)"
    assert GRID == FULL[LO0:] and CTRL in GRID

    A = IN.read_json(fpath)
    QB = sorted([r for r in A if r["pos"] == "QB"], key=lambda r: (r["s"], r["w"], r["team"], r["id"]))
    snap = [(r["p"], r["v"], None if r["v"] is None else r["p"] * r["v"]) for r in QB]       # the served numbers, before
    rows = [r for r in QB if scored(r)]
    C = Curve(rows)
    res = {"idea": IDEA, "primary": PRIMARY, "bar": BAR, "seed": SEED, "draws": NB, "cache": IN.rel(cache),
           "frame": {"qb_rows": len(QB), "scored_rows": len(rows), "team_games": C.n,
                     "scored_by_season": {str(s): sum(1 for r in rows if r["s"] == s) for s in sorted({r["s"] for r in rows})},
                     "starter_level_scored": sum(1 for r in rows if r["st"]),
                     "weeks_2026": sorted({r["w"] for r in QB if r["s"] == 2026}),
                     "sat_pct_scored": round(100 * sum(1 - r["y"] for r in rows) / len(rows), 2),
                     "sat_pct_starter_level": round(100 * sum(1 - r["y"] for r in rows if r["st"]) / max(1, sum(1 for r in rows if r["st"])), 2),
                     "served_quantiles": {q: round(float(np.percentile([r["p"] for r in rows], q)), 4) for q in (1, 5, 10, 25, 50, 75, 90, 99)}}}

    # ---- the control scores exactly 0
    ctrl = [r["p"] < CTRL for r in rows]
    c0 = j_legs(rows, ctrl, ctrl)
    assert c0["pooled_bootstrap"]["total"] == 0 and all(e["total"] == 0 and e["gain"] == 0 for e in c0["per_season"].values())
    assert abs(C.J()[FULL.index(CTRL)] - sum(((1 - r["y"]) - BAR) for r, f in zip(rows, ctrl) if f)) < 1e-9

    # ---- the cuts each variant uses (per season)
    def cut_flags(cut_of):
        return [r["p"] < cut_of(r["s"]) for r in rows]

    def at(picks):
        return lambda s: picks[s]["cut"]

    P = nested(C)
    proposed = P[2026]["cut"]
    last = lambda r: bool(r["last"])  # noqa: E731

    def base_rate(s):
        x = [1 - r["y"] for r in rows if r["s"] < s and r["st"] and last(r)]
        return sum(x) / len(x)

    Ph = nested(C, base_rate)
    Pb = {b: nested(C, lambda s, b=b: b) for b in (0.03, 0.10)}

    # mapped_calib: walk-forward Platt q (qbkcalib run.walk, platt_level), flag q < 0.95; p and points untouched
    QK = load("qbk_run", ROOT / "scripts" / "dev" / "qbkcalib" / "run.py")
    scope = [r for r in QB if QK.in_scope(r)]
    q, _, full_coef = QK.walk(scope, "platt_level")
    qof = {(r["s"], r["w"], r["id"]): float(x) for r, x in zip(scope, q)}
    nsv = json.loads((ROOT / "data" / "play_calib_qbk.json").read_text())["not_served"]["QB"]
    lg = lambda x: math.log(x / (1 - x))  # noqa: E731
    imp = {k: round(1 / (1 + math.exp(-(lg(0.95) - nsv["b0"] - nsv["active"] - nsv["unlisted"] - (nsv["starter"] if st else 0.0)) / nsv["b1"])), 4)
           for k, st in (("starter_level", True), ("active_not_top_12", False))}

    V = {PRIMARY: cut_flags(at(P)), "keep_095": ctrl,
         "mapped_calib": [qof[(r["s"], r["w"], r["id"])] < 0.95 for r in rows],
         "served_045": [r["p"] < 0.45 for r in rows],
         "healthy_base": cut_flags(at(Ph)),
         "bar_sensitivity@0.03": cut_flags(at(Pb[0.03])), "bar_sensitivity@0.10": cut_flags(at(Pb[0.10])),
         "qb_nested@proposed_all_seasons": [r["p"] < proposed for r in rows]}
    V["mapped_calib@implied_cuts"] = [r["p"] < (imp["starter_level"] if r["st"] else imp["active_not_top_12"]) for r in rows]

    # ---- readings
    rd = C.readings()
    res["readings"] = {"nested_walk_forward": {str(s): P[s] for s in P if s != 2027},
                       "proposed_2021_25_pick": proposed, "pick_on_2021_26": P[2027],
                       "pooled_2021_26": {k: v for k, v in rd.items() if k not in ("curve", "flagged_at")},
                       "plateau_centre": rd["plateau_centre"], "curve_J": rd["curve"], "flagged_at": rd["flagged_at"]}

    # ---- every variant: J legs, flags, stability, counterfactual
    by13 = defaultdict(list)
    for r in QB:
        if r["act"] and r["v"] is not None:
            by13[(r["s"], r["w"])].append(r["v"])
    qb13 = {k: sorted(v, reverse=True)[12] for k, v in by13.items() if len(v) > 12}
    out = {}
    for name, fl in V.items():
        jl = j_legs(rows, fl, ctrl)
        out[name] = {"J": jl, "flags": flag_table(rows, fl), "stability": stability(rows, fl),
                     "counterfactual_sat_x_13th_qb": counterfactual(rows, fl, qb13),
                     "counterfactual_2022_26": counterfactual([r for r in rows if r["s"] >= 2022], [f for r, f in zip(rows, fl) if r["s"] >= 2022], qb13)}
    out["keep_095"]["cut"] = CTRL
    out[PRIMARY]["cuts_by_season"] = {str(s): P[s]["cut"] for s in P if s != 2027}
    out["served_045"]["cut"] = 0.45
    out["healthy_base"].update(cuts_by_season={str(s): Ph[s]["cut"] for s in Ph if s != 2027}, pick_2021_25=Ph[2026]["cut"],
                               bar_by_season={str(s): Ph[s]["bar"] for s in WALK}, picks=Ph[2026],
                               base_rows_2021_25=sum(1 for r in rows if r["s"] < 2026 and r["st"] and last(r)))
    for b in (0.03, 0.10):
        out[f"bar_sensitivity@{b:.2f}"].update(cuts_by_season={str(s): Pb[b][s]["cut"] for s in Pb[b] if s != 2027},
                                               pick_2021_25=Pb[b][2026]["cut"], pooled_2021_26=Pb[b][2027]["cut"], run=Pb[b][2026]["run"])
    out["mapped_calib"].update(implied_served_cuts=imp, coef_all_rows=[round(float(x), 4) for x in full_coef],
                               coef_file=nsv, rows_q_differs=int(sum(1 for r in rows if qof[(r["s"], r["w"], r["id"])] != r["p"])))
    out["mapped_calib@implied_cuts"]["cuts"] = imp

    # ---- the verdict for the primary (and the same call for each other variant: the registry refuses them)
    for name in list(V):
        jl = out[name]["J"]
        base = name.split("@")[0]
        out[name]["verdict"] = protocol.verdict(jl["per_season"], subset=jl["targeted"], sound=SOUND, current=2026, seasons=WALK,
                                                registry_entry=reg.entry(IDEA, base) if "@" not in name else None)
        z = {"pooled": out[name]["verdict"]["pooled"]["z"], "2026": jl["per_season"][2026]["z"], "targeted": jl["targeted"]["z"]}
        out[name]["sound_path_z"] = z
        out[name]["sound_path_ok"] = all(v is not None and v >= protocol.SOUND_Z for v in z.values())

    # ---- slight_read: flagged at the primary's proposed cut, by served miss band, against Questionable QBs
    quest = [r for r in QB if r["act"] and r["cat"] == AV.QUESTIONABLE and r["p"] > 0]
    rq = sum(1 - r["y"] for r in quest) / max(1, len(quest))
    fl_rows = [r for r in rows if r["p"] < proposed]
    sr = {"cut": proposed, "flagged": len(fl_rows), "bands": {}, "questionable": {"n": len(quest), "sat_pct": round(100 * rq, 1)},
          "questionable_starter_level": {"n": sum(1 for r in quest if r["st"]),
                                         "sat_pct": round(100 * sum(1 - r["y"] for r in quest if r["st"]) / max(1, sum(1 for r in quest if r["st"])), 1)}}
    for nm, lo, hi in (("under 0.10", 0.0, 0.10), ("0.10-0.30", 0.10, 0.30), ("0.30+", 0.30, 1.01)):
        for src_nm, src in (("flagged_at_cut", fl_rows), ("all_scored", rows)):
            x = [r for r in src if lo <= 1 - r["p"] < hi]
            sr["bands"].setdefault(nm, {})[src_nm] = {"n": len(x), "sat_pct": round(100 * sum(1 - r["y"] for r in x) / len(x), 1) if x else None,
                                                      "starter_level_n": sum(1 for r in x if r["st"])}
    # the availcuts slight-miss rule: among flagged rows, not slight when miss >= K; K maximises sum (sat - Questionable's rate)
    sl = {f"{k:.2f}" if k < 9 else "never": round(float(sum((1 - r["y"]) - rq for r in fl_rows if 1 - r["p"] >= k - 1e-9)), 3) for k in SL_GRID}
    sr["availcuts_rule_curve"] = sl
    sr["availcuts_rule_pick"] = max(sl, key=lambda k: (sl[k], k != "never" and -float(k)))
    sr["slight_at_0.10"] = sum(1 for r in fl_rows if 1 - r["p"] < SLIGHT)
    sr["disagrees_with_0.10"] = bool(sr["slight_at_0.10"] > 0 and sr["availcuts_rule_pick"] not in ("0.10",)
                                     and sl[sr["availcuts_rule_pick"]] > sl["0.10"])
    out["slight_read"] = sr

    # ---- cells: pooled optimum of J within cells, with the interaction test
    cdef = {"starter-level": lambda r: r["st"], "active not top 12": lambda r: not r["st"],
            "weeks 1-6": lambda r: r["w"] <= 6, "weeks 7-12": lambda r: 7 <= r["w"] <= 12, "weeks 13-17": lambda r: r["w"] >= 13,
            "no practice line": lambda r: r["prac"] == "none", "full practice": lambda r: r["prac"] == "full"}
    pooled_cut = rd["optimum"]
    cells = {"pooled_optimum": pooled_cut, "min_rows": MIN_CELL, "cells": {}}
    for nm, f in cdef.items():
        sub = [r for r in rows if f(r)]
        if not sub:
            continue
        Cs = Curve([dict(r, p=r["p"]) if f(r) else dict(r, p=2.0) for r in rows])      # same clusters; other rows never flagged
        pk = Cs.pick()
        diff = []
        for _ in range(NB):
            w = np.bincount(RNG.integers(0, C.n, C.n), minlength=C.n).astype(float)
            diff.append(Cs.pick(w=w)["cut"] - C.pick(w=w)["cut"])
        sd = float(np.std(diff))
        Jc = Cs.J()
        cells["cells"][nm] = {"n": len(sub), "thin": len(sub) < MIN_CELL, "sat_pct": round(100 * sum(1 - r["y"] for r in sub) / len(sub), 2),
                              "optimum": pk["cut"], "run": pk["run"], "grid_from": pk["grid_from"],
                              "J_optimum": round(pk["J"], 3), "J_at_pooled_optimum": round(float(Jc[FULL.index(pooled_cut)]), 3),
                              "J_at_0.95": round(float(Jc[FULL.index(CTRL)]), 3),
                              "se_diff": round(sd, 4), "interaction_z": round((pk["cut"] - pooled_cut) / sd, 2) if sd > 0 else 0.0,
                              "differs_over_2se": bool(sd > 0 and abs(pk["cut"] - pooled_cut) > 2 * sd)}
    cells["separate_value_needed"] = [k for k, v in cells["cells"].items() if v["differs_over_2se"] and not v["thin"]]
    out["cells"] = cells

    # ---- decision leg 1: the auto-sub replay
    AC = load("availcuts_run", ROOT / "scripts" / "dev" / "availcuts" / "run.py", first=ROOT / "scripts" / "dev" / "availcuts")
    Aall = frame_all(cache, QB)
    B, src = frame_b(dirs, Aall)
    flagsets = {name: {(r["s"], r["w"], r["id"]): bool(f) for r, f in zip(rows, fl)} for name, fl in V.items()}
    res["auto_sub_leg"] = {"sources": src, **replay(B, flagsets, AC)}
    res["inputs"] = {"frame": IN.rel(fpath), "frame_sha256": IN.frame_sha(fpath),
                     "league": [where((d, "")).rstrip(":") if isinstance(d, Packed) else IN.rel(d) for d in dirs],
                     "league_pack_sha256": IN.sha(IN.LEAGUE.read_bytes()) if not league_dirs else None,
                     "matrix_rows_2026": dict(MATRIX_2026), "recorded": json.loads(IN.INPUTS.read_text())["sha256"]}

    # ---- points unchanged: the same p and p x v on every row under every variant
    after = [(r["p"], r["v"], None if r["v"] is None else r["p"] * r["v"]) for r in QB]
    assert after == snap, "a variant changed a served number"
    pr_rows = [((r["s"], r["w"]), r["p"] * r["v"], r["a"]) for r in QB if r["v"] is not None and r["p"] > 0]
    mae = float(np.mean([abs(n - a) for _, n, a in pr_rows]))
    hr = pairwise.hit_rate(pr_rows)
    res["points_unchanged"] = {"asserted_identical_p_and_pxv_on_every_qb_row_under_every_variant": True, "variants": len(V),
                               "qb_rows": len(QB), "mae_before": round(mae, 4), "mae_after": round(mae, 4), "mae_change": 0.0,
                               "pick_right_close_before": hr["close_hit"], "pick_right_close_after": hr["close_hit"],
                               "pick_right_change": 0.0, "close_pairs": hr["close_pairs"], "pick_right_all": hr["hit"],
                               "note": "p x recent against scored, QB rows with a chance above 0; every variant sets flags only"}

    # ---- adoption: the sound path and both decision legs
    pv = out[PRIMARY]
    l1 = res["auto_sub_leg"]
    cf_v, cf_c = pv["counterfactual_2022_26"], out["keep_095"]["counterfactual_2022_26"]
    a1 = l1["variants"][PRIMARY]
    leg1_ok = a1["z"] is not None and a1["z"] >= protocol.SOUND_Z
    st_v, st_c = pv["stability"], out["keep_095"]["stability"]
    leg2_ok = st_v["flip_pct"] <= st_c["flip_pct"]
    res["adoption"] = {
        "verdict_adopt": pv["verdict"]["adopt"], "verdict_path": pv["verdict"]["path"], "sound_path_z": pv["sound_path_z"],
        "sound_path_ok": pv["sound_path_ok"],
        "leg1_auto_sub": {"thin": l1["thin"], "thin_rule": l1["thin_rule"], "gain_per_team_season": a1["gain_vs_control_per_team_season"],
                          "z": a1["z"], "z_2026": a1["z_2026"], "ok_z_ge_-1": bool(leg1_ok),
                          "counterfactual_variant": cf_v, "counterfactual_control": cf_c,
                          "counterfactual_points_lost": round(cf_c["points"] - cf_v["points"], 2),
                          "counterfactual_flags_saved": cf_c["flags"] - cf_v["flags"]},
        "leg2_stability": {"flip_pct_variant": st_v["flip_pct"], "flip_pct_control": st_c["flip_pct"], "ok": bool(leg2_ok),
                           "flip_pct_2022_26_variant": st_v["flip_pct_2022_26"], "flip_pct_2022_26_control": st_c["flip_pct_2022_26"],
                           "flagged_pct_range_variant": st_v["flagged_pct_range"], "flagged_pct_range_control": st_c["flagged_pct_range"],
                           "flagged_pct_range_2022_26_variant": st_v["flagged_pct_range_2022_26"],
                           "flagged_pct_range_2022_26_control": st_c["flagged_pct_range_2022_26"]},
        "points_unchanged": True}
    res["adoption"]["adopt"] = bool(pv["verdict"]["adopt"] and pv["sound_path_ok"] and leg1_ok and leg2_ok)
    res["variants"] = out
    outp.mkdir(parents=True, exist_ok=True)
    (outp / "scores.json").write_text(json.dumps(res, indent=1, default=str))

    # ---- one compact table
    print(f"frame: QB rows {len(QB)}, scored {len(rows)} in {C.n} team-games, 2026 weeks {res['frame']['weeks_2026'][0]}-{res['frame']['weeks_2026'][-1]}")
    print("points unchanged:", res["points_unchanged"])
    print("nested picks:", {s: (P[s]["cut"], P[s].get("run")) for s in P}, "| proposed", proposed)
    print("pooled 2021-26:", {k: v for k, v in rd.items() if k not in ("curve", "flagged_at")})
    print("curve J:", {k: v for k, v in rd["curve"].items() if float(k) * 100 % 5 < 1e-6 or 0.89 < float(k)})
    print(f"{'variant':34} {'flag':>5} {'sat%':>5} {'unfl sat%':>9} {'st flag':>7} {'st sat%':>7} {'fl/sit':>6} {'dJ':>8} {'z pool':>6} {'z 26':>6} {'z targ':>6} {'flip%':>6} {'range':>6} {'subs/ts':>8} {'z':>5}")
    for name in V:
        o = out[name]
        f, s = o["flags"]["all"]["2022-26"], o["flags"]["starter_level"]["2022-26"]
        a = res["auto_sub_leg"]["variants"][name]
        z = o["sound_path_z"]
        print(f"{name:34} {f['flagged']:5d} {str(f['flagged_sat_pct']):>5} {str(f['unflagged_sat_pct']):>9} {s['flagged']:7d} {str(s['flagged_sat_pct']):>7} "
              f"{str(f['flags_per_sit_caught']):>6} {o['J']['pooled_bootstrap']['total']:8.2f} {str(z['pooled']):>6} {str(z['2026']):>6} {str(z['targeted']):>6} "
              f"{o['stability']['flip_pct']:6.2f} {o['stability']['flagged_pct_range']:6.1f} {a['gain_vs_control_per_team_season']:8.4f} {str(a['z']):>5}")
    print("verdict:", {k: pv["verdict"][k] for k in ("adopt", "path", "reasons", "two_se", "small_win", "registry", "wins_or_ties")}, pv["verdict"]["pooled"])
    print("adoption:", json.dumps(res["adoption"], indent=1))
    print("auto-sub events:", l1["events"], l1["sources"])
    print("slight_read:", json.dumps(sr))
    print("cells:", json.dumps(cells))
    print("mapped_calib implied cuts:", imp, "| healthy_base", out["healthy_base"]["cuts_by_season"], out["healthy_base"]["bar_by_season"],
          "| bar 0.03", out["bar_sensitivity@0.03"]["cuts_by_season"], "| bar 0.10", out["bar_sensitivity@0.10"]["cuts_by_season"])

    if "--record" in sys.argv:
        def slim(o):
            return json.loads(json.dumps(strip(o), default=str))
        asl = res["auto_sub_leg"]["variants"]
        common = {"frame": res["frame"], "points_unchanged": res["points_unchanged"]}
        reg.record(IDEA, PRIMARY, slim({**common, "readings": {k: v for k, v in res["readings"].items() if k not in ("curve_J", "flagged_at")},
                                        "scored": out[PRIMARY], "at_proposed_all_seasons": out["qb_nested@proposed_all_seasons"],
                                        "auto_sub": asl[PRIMARY], "auto_sub_events": l1["events"], "adoption": res["adoption"]}))
        reg.record(IDEA, "keep_095", slim({"scored": out["keep_095"], "auto_sub": asl["keep_095"]}))
        reg.record(IDEA, "mapped_calib", slim({"scored": out["mapped_calib"], "auto_sub": asl["mapped_calib"],
                                               "implied_cuts": out["mapped_calib@implied_cuts"], "auto_sub_implied": asl["mapped_calib@implied_cuts"]}))
        reg.record(IDEA, "served_045", slim({"scored": out["served_045"], "auto_sub": asl["served_045"]}))
        reg.record(IDEA, "healthy_base", slim({"scored": out["healthy_base"], "auto_sub": asl["healthy_base"]}))
        reg.record(IDEA, "bar_sensitivity", slim({b: {"scored": out[f"bar_sensitivity@{b}"], "auto_sub": asl[f"bar_sensitivity@{b}"]} for b in ("0.03", "0.10")}))
        reg.record(IDEA, "slight_read", slim(out["slight_read"]))
        reg.record(IDEA, "cells", slim(out["cells"]))
        (ROOT / "reports" / "registry" / "qb_in_doubt_cut.json").write_text(json.dumps(strip(res), indent=1, default=str) + "\n")
        print("recorded", len(VARIANTS), "variants")


def strip(d):
    if isinstance(d, dict):
        return {str(k): strip(v) for k, v in d.items()}
    if isinstance(d, (list, tuple)):
        return f"[{len(d)} values]" if len(d) > 200 else [strip(x) for x in d]
    if isinstance(d, (np.floating, np.integer, np.bool_)):
        return d.item()
    return d


if __name__ == "__main__":
    main()
