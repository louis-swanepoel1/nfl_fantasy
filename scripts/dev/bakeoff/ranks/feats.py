"""Ranks test (offline research): dated expert-rank columns for the bake-off's RB and TE rows.

    .cache/venv/bin/python scripts/dev/bakeoff/ranks/feats.py build     # .cache/bakeoff_ranks/rk_{RB,TE}.npz
    .cache/venv/bin/python scripts/dev/bakeoff/ranks/feats.py coverage  # share of graded rows with a usable scrape

These columns never enter the feature store (its banned-input guard stays as it is); they live only in
.cache/bakeoff_ranks/ and are read only by this test.

Definitions are the removed live inputs (own_model before 5 Dec 2026: add_ecr, add_backfield), through
scripts/ecr_hist.py's ECR class:
  weekly, rest-of-season: log rank within position (capped), its square, exp(-log rank) = 1/rank, "not on the page";
  preseason: log rank, "not on the page", log rank faded by games this season (1 + games/4);
  RB backfield share (om_rb_esh): his 1/weekly rank over the sum for his team's backs that week (unranked count 0).
Point-in-time rule: a row reads the latest scrape dated strictly before its game's date (ET), within ecr_hist.MAX_AGE;
no usable scrape -> null values and a `_none` flag of 1, never a later scrape. `min_age` (days) forces the scrape to
be at least that old (the freshness check: min_age 3 = dated at least 3 days before the game).
The core (`before_date`, `row_features`, `backfield`) is standard library only, so the test runs without numpy.
"""
from __future__ import annotations

import csv
import math
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[2]
ROOT = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))
OUT = ROOT / ".cache" / "bakeoff_ranks"

WK = ["ecr_wk_l", "ecr_wk_l2", "ecr_wk_inv", "ecr_wk_na", "rk_wk_none"]
ROS = ["ecr_ros_l", "ecr_ros_l2", "ecr_ros_inv", "ecr_ros_na", "rk_ros_none"]
PRE = ["ecr_pre_l", "ecr_pre_na", "ecr_pre_fade", "rk_pre_none"]
ESH = ["om_rb_esh"]
# Days from the weekly scrape the row reads to its game's date (own_model.ECR_AGE's quantity): the freshness gate's
# input (own_model.rank_fresh), never a model column (not in GROUPS).
AGE = "rk_wk_age"
GROUPS = {"wk": WK, "ros": ROS, "pre": PRE, "esh": ESH}


def columns(pos):
    return WK + ROS + PRE + (ESH if pos == "RB" else []) + [AGE]


def before_date(gameday: str, min_age: int = 1) -> str:
    """The date a scrape must be strictly before. min_age 1 (default) = strictly before game day; min_age 3 = dated
    on or before game day - 3."""
    return (date.fromisoformat(gameday) - timedelta(days=max(int(min_age) - 1, 0))).isoformat()


def row_features(src, key, pos, season, gameday, games=0.0, min_age=1) -> dict:
    """One row's rank columns (None = no usable scrape) and the `_none` flags."""
    out = dict.fromkeys(WK + ROS + PRE)
    if src is not None and gameday:
        f = src.features(key, pos, int(season), before_date(gameday, min_age), float(games or 0.0))
        out.update({k: f.get(k) for k in out if not k.startswith("rk_")})
    out[AGE] = None
    if out["ecr_wk_l"] is not None:
        d = src.scrape("wk", pos, before_date(gameday, min_age))
        out[AGE] = float((date.fromisoformat(gameday) - date.fromisoformat(d)).days) if d else None
    out["rk_wk_none"] = 1.0 if out["ecr_wk_l"] is None else 0.0
    out["rk_ros_none"] = 1.0 if out["ecr_ros_l"] is None else 0.0
    out["rk_pre_none"] = 1.0 if out["ecr_pre_l"] is None else 0.0
    return out


def backfield(rows: list[dict], team_key) -> None:
    """om_rb_esh on RB rows (dicts with the weekly fields), grouped by team_key(row): as own_model.add_backfield."""
    teams = defaultdict(list)
    for r in rows:
        if r.get("ecr_wk_l") is None:
            r["om_rb_esh"] = None
        else:
            teams[team_key(r)].append(r)
    for mates in teams.values():
        inv = [(m.get("ecr_wk_inv") or 0.0) * (1.0 - (m.get("ecr_wk_na") or 0.0)) for m in mates]
        tot = sum(inv)
        for m, x in zip(mates, inv):
            m["om_rb_esh"] = x / tot if tot > 0 else 0.0


def source(ledger_dir=None, id_csv=None, packed=None):
    """ecr_hist's ECR keyed by gsis id (the store's player id): the committed history plus every scrape the
    prediction ledger recorded since (ecr_hist.add_ledger, the live build's own method: dated by the later of the
    scrape date and its first sighting, read strictly before the game's date), so training rows after the pack's
    last scrape carry the ranks live scoring served. ledger_dir: default $LEDGER_DIR (train_blend.yml sets it to a
    read-only copy of the ledger branch); none -> the history only."""
    import os
    import ecr_hist as H
    packed = packed if packed is not None else H.load(H.TRAINING)
    fp2g, sl2g = {}, {}
    with Path(id_csv or ROOT / ".cache" / "db_playerids.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            f, g, s = r.get("fantasypros_id"), r.get("gsis_id"), r.get("sleeper_id")
            if g in (None, "", "NA"):
                continue
            if f not in (None, "", "NA"):
                fp2g[f] = g
            if s not in (None, "", "NA"):
                sl2g[s] = g
    e = H.ECR(packed, fp2g, key_space="gsis")
    e.sources.append("history")
    if ledger_dir is None and os.environ.get("LEDGER_DIR"):
        ledger_dir = Path(os.environ["LEDGER_DIR"])
    H.add_ledger(e, ledger_dir, id_map=sl2g)
    return e


def gamedays():
    out = {}
    with (ROOT / ".cache" / "games.csv").open(newline="") as fh:
        for g in csv.DictReader(fh):
            out[g["game_id"]] = g["gameday"]
    return out


def build(pos, min_age=1, src=None):
    import numpy as np
    sys.path.insert(0, str(HERE.parent))
    import data as D
    M = D.Mat(pos)
    src = src or source()
    gd = gamedays()
    gi = M.ci["om_g"]
    rows = []
    for i in range(M.n):
        g = M.X[i, gi]
        r = row_features(src, str(M.pid[i]), pos, int(M.season[i]), gd.get(str(M.game[i])),
                         0.0 if math.isnan(g) else float(g), min_age)
        r["_k"] = (int(M.season[i]), int(M.week[i]), str(M.team[i]))
        rows.append(r)
    if pos == "RB":
        backfield(rows, lambda r: r["_k"])
    cols = columns(pos)
    R = np.array([[np.nan if r.get(c) is None else r[c] for c in cols] for r in rows], float)
    OUT.mkdir(parents=True, exist_ok=True)
    tag = "" if min_age == 1 else f"_age{min_age}"
    tmp = OUT / f"rk_{pos}{tag}.tmp.npz"
    np.savez_compressed(tmp, R=R, cols=np.array(cols), season=M.season, week=M.week, pid=M.pid)
    tmp.rename(OUT / f"rk_{pos}{tag}.npz")
    return R, cols


def load(pos, min_age=1):
    import numpy as np
    tag = "" if min_age == 1 else f"_age{min_age}"
    z = np.load(OUT / f"rk_{pos}{tag}.npz")
    return z["R"], [str(c) for c in z["cols"]]


def coverage(pos):
    import numpy as np
    sys.path.insert(0, str(HERE.parent))
    import data as D
    M = D.Mat(pos)
    R, cols = load(pos)
    out = {}
    for s in D.TARGETS:
        k = M.graded & (M.season == s)
        out[s] = {g: float((R[k, cols.index(f"rk_{g}_none")] == 0).mean()) for g in ("wk", "ros", "pre")}
        out[s]["rows"] = int(k.sum())
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    if cmd == "build":
        s = source()
        for p in ("RB", "TE"):
            for a in (1, 3):
                build(p, a, s)
                print("built", p, "min_age", a, flush=True)
    elif cmd == "coverage":
        import json
        for p in ("RB", "TE"):
            print(p, json.dumps(coverage(p)))
