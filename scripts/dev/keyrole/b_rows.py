"""Key role, group B: the matrix rows under a constant's value (research only; offline; nothing live changes).

    python3 scripts/dev/keyrole/b_rows.py build TAG [FAM ...]     # every week 2020-26, 3 seasons at a time
    python3 scripts/dev/keyrole/b_rows.py ext TAG FAM=value ...      # a logged grid extension
    python3 scripts/dev/keyrole/b_rows.py joint TAG '{"2022": {"model.TEAM_WINDOW": 6, ...}, ...}'

For every (season, week) of the training rows, matrix.week_rows is run once as it is (the reference) and once per
variant with the constant set in memory (model.py and matrix.py are not edited); what is kept is, per RB/WR/TE row,
every numeric field that moved: the difference, or ["=", value] where a field appears or goes. A variant column is
later the stored value + that difference (b_score.py), so the control (today's value run through the same path) is
exactly the stored rows. The reference is re-run after the variants and must equal the first run (no state leaks
from a variant). Offline: the clock inside the project's modules is frozen at 0 (every cached file reads as fresh)
and any network call raises. Writes .cache/research/keyrole/b_side_<TAG>_<season>.json.gz.
"""
from __future__ import annotations

import contextlib
import gzip
import json
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import calibrate as C  # noqa: E402
import matrix as M  # noqa: E402
import model  # noqa: E402
import own_model_eval  # noqa: E402,F401
import sources  # noqa: E402

OUT = ROOT / ".cache" / "research" / "keyrole"
GRID = json.loads((HERE.parent / "grid_B.json").read_text())
POS3 = ("RB", "WR", "TE")
_T = time


class _Frozen:
    time = staticmethod(lambda: 0.0)
    sleep = staticmethod(lambda _s: None)


def _no_net(url, *a, **k):
    raise RuntimeError(f"offline: {url}")


def freeze():
    for m in list(sys.modules.values()):
        if not str(getattr(m, "__file__", "") or "").startswith(str(ROOT / "scripts")) or m.__name__ == "__main__":
            continue
        if getattr(m, "time", None) is _T:
            m.time = _Frozen
        if hasattr(m, "_get"):
            m._get = _no_net


def cap_factor(c):
    """model.Matchups.factor with the cap as a number (c = 0.10 is the code as it stands: 1 - 0.1 == 0.9)."""
    import statistics

    def factor(self, opp, pos):
        if pos not in self._avg:
            vals = [self.allowed[(t, pos)][w] for t in self.played for w in self.played[t]]
            self._avg[pos] = statistics.mean(vals) if vals else 0.0
        avg = self._avg[pos]
        weeks = sorted(self.played.get(opp, []), reverse=True)[:model.TEAM_WINDOW]
        if not weeks or not avg:
            return 1.0
        ratio = statistics.mean([self.allowed[(opp, pos)][w] for w in weeks]) / avg
        return max(1 - c, min(1 + c, 1 + 0.5 * (ratio - 1)))
    return factor


_OPP = M.opp_allowed
FAMS = {"LEN": "model.SHARE_WEIGHTS.length", "SHAPE": "model.SHARE_WEIGHTS.shape", "FLOOR": "model.HEALTHY_FLOOR",
        "REL": "model.HEALTHY_REL", "PREV": "model.PREV_SEASON_FACTOR", "TEAMW": "model.TEAM_WINDOW",
        "ALLW": "matrix.ALLOWED_WINDOW", "ALLK": "matrix.ALLOWED_K", "CAP": "rule1.MATCHUP_CAP"}
KEY = {v: k for k, v in FAMS.items()}


def patches(setting: dict):
    """{constant name: value} -> the in-memory patches (one context manager)."""
    st = contextlib.ExitStack()
    for name, v in setting.items():
        fam = KEY[name]
        if fam == "LEN":
            st.enter_context(mock.patch.object(model, "SHARE_WINDOW", int(v)))
            if "model.SHARE_WEIGHTS.shape" not in setting:
                st.enter_context(mock.patch.object(model, "SHARE_WEIGHTS", list(range(int(v), 0, -1))))
        elif fam == "SHAPE":
            n = int(setting.get("model.SHARE_WEIGHTS.length", 4))
            w = [4, 3, 2, 1] if (v == 0.657 and n == 4) else [v ** i for i in range(n)]
            st.enter_context(mock.patch.object(model, "SHARE_WEIGHTS", w))
        elif fam == "FLOOR":
            st.enter_context(mock.patch.object(model, "HEALTHY_FLOOR", v))
        elif fam == "REL":
            st.enter_context(mock.patch.object(model, "HEALTHY_REL", v))
        elif fam == "PREV":
            st.enter_context(mock.patch.object(model, "PREV_SEASON_FACTOR", v))
        elif fam == "TEAMW":
            st.enter_context(mock.patch.object(model, "TEAM_WINDOW", int(v)))
        elif fam == "ALLW":
            st.enter_context(mock.patch.object(M, "ALLOWED_WINDOW", int(v)))
        elif fam == "ALLK":
            st.enter_context(mock.patch.object(M, "opp_allowed", lambda d, sc, w, k=v: _OPP(d, sc, w, k)))
        elif fam == "CAP":
            st.enter_context(mock.patch.object(model.Matchups, "factor", cap_factor(v)))
    return st


def vname(fam, v):
    return f"{fam}={v:g}"


def variants(fams):
    return {vname(f, v): {FAMS[f]: v} for f in fams for v in GRID[FAMS[f]]["grid"]}


def universe():
    cfg = json.loads((ROOT / "config.json").read_text())
    league = json.loads((ROOT / ".cache" / f"sleeper_league_{cfg['league_id']}.json").read_text())
    U = M.Universe(sources.Fetcher(), 2026, league)
    M.use_numpy()
    return U


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def take(U, s, w):
    return {r["gsis"]: r for r in M.week_rows(U, s, w) if r.get("gsis") and r.get("pos") in POS3}


def diff(ref, var):
    out, gone = {}, 0
    for g, a in ref.items():
        b = var.get(g)
        if b is None:
            gone += 1
            continue
        d = {}
        for k in set(a) | set(b):
            x, y = a.get(k), b.get(k)
            if _num(x) and _num(y):
                if abs(y - x) > 1e-9:
                    d[k] = y - x
            elif (_num(x) and y is None) or (x is None and _num(y)):
                d[k] = ["=", y]
        if d:
            out[g] = {"meta": [a.get("sleeper_id"), a.get("name"), a.get("team"), a["pos"]], "d": d}
    return out, gone


_U, _V, _WEEKS, _TAG = None, None, None, None


def season_job(s):
    t0 = _T.time()
    out = {n: {} for n in _V}
    stats = {n: {"rows_moved": 0, "rows_gone": 0} for n in _V}
    for w in _WEEKS[s]:
        ref = take(_U, s, w)
        for n, setting in _V.items():
            with patches(setting):
                var = take(_U, s, w)
            d, gone = diff(ref, var)
            for g, e in d.items():
                out[n][f"{s}|{w}|{g}"] = e
            stats[n]["rows_moved"] += len(d)
            stats[n]["rows_gone"] += gone
        again, _ = diff(ref, take(_U, s, w))
        assert not again, f"state leaked from a variant into the reference at {s} W{w}: {list(again)[:3]}"
        print(f"{_TAG} {s} W{w}: {len(ref)} rows ({_T.time() - t0:.0f}s)", flush=True)
    (OUT / f"b_side_{_TAG}_{s}.json.gz").write_bytes(gzip.compress(json.dumps({"variants": out, "stats": stats}).encode(), 3))
    return s


def build(tag, V):
    global _U, _V, _WEEKS, _TAG
    freeze()
    OUT.mkdir(parents=True, exist_ok=True)
    weeks = {}
    for r in C.load_rows():
        if r["pos"] in POS3:
            weeks.setdefault(r["season"], set()).add(r["week"])
    _U, _V, _TAG, _WEEKS = universe(), V, tag, {s: sorted(w) for s, w in weeks.items()}
    todo = [s for s in sorted(_WEEKS, reverse=True) if not (OUT / f"b_side_{tag}_{s}.json.gz").exists()]
    (OUT / f"b_side_{tag}_variants.json").write_text(json.dumps(V, indent=1))
    with mp.get_context("fork").Pool(int(os.environ.get("PROCS", "3"))) as pool:
        for s in pool.imap_unordered(season_job, todo):
            print("season done", s, flush=True)


if __name__ == "__main__":
    cmd, tag = sys.argv[1], sys.argv[2]
    if cmd == "build":
        build(tag, variants(sys.argv[3:] or list(FAMS)))
    elif cmd == "ext":       # named values only (a grid extension): FAM=value ...
        V = {}
        for a in sys.argv[3:]:
            f, v = a.split("=")
            v = float(v)
            assert v in GRID[FAMS[f]]["grid"], a
            V[vname(f, v)] = {FAMS[f]: v}
        build(tag, V)
    elif cmd == "joint":
        cfg = json.loads(sys.argv[3])
        build(tag, {f"JOINT_{y}": st for y, st in cfg.items()})
