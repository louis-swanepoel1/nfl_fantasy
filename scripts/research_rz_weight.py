#!/usr/bin/env python3
"""research_rz_weight.py: how much red-zone and goal-line usage should count (reports/research_rz_weight.md).

Owner, 15 Dec 2026: "Goal line/red zone work/targets need to be in the model, but likely as a small-ish input. The
weight should be investigated/determined." 18 Dec 2026: the RB mate-out lead is folded in (the red-zone work an
absent lead back leaves behind). Offline research (numpy); nothing here runs in a build.

    python scripts/research_rz_weight.py pbp        # per player-week and team-week: carries and targets inside the
                                                    # 20 / 10 / 5 and end-zone targets, from raw play-by-play
    python scripts/research_rz_weight.py frame      # point-in-time columns on the Base model's graded rows
    python scripts/research_rz_weight.py base       # the Base model's rolling-origin number (the control's base)
    python scripts/research_rz_weight.py measure    # step 2: what each column adds beyond our number
    python scripts/research_rz_weight.py register   # the forms, before scoring
    python scripts/research_rz_weight.py score      # rolling origin 2021-26, protocol.verdict, the weights

Point-in-time: a row for (season, week) reads only games before that week. A game counts when he has a stat line
(he played) and his team's play-by-play is published; a played game with no red-zone touch is a 0. Windows: the last
4 played games for per-game counts, the last 8 for shares (his sum / his team's sum over those games), reaching into
the previous season. The same plays as features.pbp_aggregates (pass or rush, regular season, no two-point tries).
"""
from __future__ import annotations

import csv
import gzip
import json
import os
import pickle
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sources import CACHE, ROOT  # noqa: E402

OUT = Path(os.environ.get("RZW_OUT") or CACHE / "rzw")
REG = ROOT / "reports" / "registry" / "research_rz_weight.jsonl"
REPORT_JSON = ROOT / "reports" / "research_rz_weight.json"
SEASONS = list(range(2019, 2027))
POS3 = ("RB", "WR", "TE")
KEYS = ("c20", "c10", "c5", "t20", "t10", "t5", "ez")          # per player-week and per team-week
PG_WINDOW, SH_WINDOW = 4, 8
KEY_CSH = 0.40          # a key back: 40%+ of the carries (spikes.KEY_SHARE's carry bar)
FIRST_GAMES = 2         # "first games without him": at most this many games of his own with them out (om_cond_n)
HEAVY = {"RB": 0.30, "WR": 0.20, "TE": 0.20}    # heavy red-zone user: share of the team's inside-10 work (rzw_sh10)


def _pbp_path(season: int) -> Path | None:
    for p in (CACHE / f"play_by_play_{season}.csv.gz", CACHE / "pbp_raw" / f"play_by_play_{season}.csv.gz"):
        if p.exists():
            return p
    return None


def pbp(log=print) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    out = {}
    for s in SEASONS:
        cands = [p for p in (CACHE / f"play_by_play_{s}.csv.gz", CACHE / "pbp_raw" / f"play_by_play_{s}.csv.gz")
                 if p.exists()]
        if not cands:
            log(f"{s}: no play-by-play")
            continue
        path = max(cands, key=lambda p: p.stat().st_size)      # the fuller file (2026: the later download)
        t = time.time()
        P, T = defaultdict(lambda: [0] * len(KEYS)), defaultdict(lambda: [0] * len(KEYS))
        with gzip.open(path, "rt", newline="") as fh:
            rd = csv.reader(fh)
            head = next(rd)
            ix = {k: head.index(k) for k in ("season_type", "week", "posteam", "yardline_100", "air_yards", "pass",
                                             "rush", "two_point_attempt", "receiver_player_id", "rusher_player_id")}
            for row in rd:
                if row[ix["season_type"]] != "REG" or not row[ix["posteam"]]:
                    continue
                is_pass, is_rush = row[ix["pass"]] == "1", row[ix["rush"]] == "1"
                if not (is_pass or is_rush) or row[ix["two_point_attempt"]] == "1":
                    continue
                try:
                    yl = float(row[ix["yardline_100"]])
                except ValueError:
                    continue
                rec, rus = row[ix["receiver_player_id"]], row[ix["rusher_player_id"]]
                rec, rus = (rec if rec not in ("", "NA") else None), (rus if rus not in ("", "NA") else None)
                tk = f"{row[ix['posteam']]}|{row[ix['week']]}"
                T[tk]                                        # a published team-week, even with no red-zone play
                add = []
                if rec:
                    if yl <= 20:
                        add.append(3)
                    if yl <= 10:
                        add.append(4)
                    if yl <= 5:
                        add.append(5)
                    try:
                        if float(row[ix["air_yards"]]) >= yl:
                            add.append(6)
                    except ValueError:
                        pass
                elif rus:
                    if yl <= 20:
                        add.append(0)
                    if yl <= 10:
                        add.append(1)
                    if yl <= 5:
                        add.append(2)
                who = rec or rus
                for j in add:
                    T[tk][j] += 1
                    P[f"{who}|{row[ix['week']]}"][j] += 1
        out[s] = {"p": dict(P), "t": dict(T)}
        log(f"{s}: {len(P)} player-weeks, {len(T)} team-weeks ({path.name}, {time.time() - t:.0f}s)")
    played = {}
    for s in SEASONS:
        p = CACHE / f"stats_player_week_{s}.csv"
        if not p.exists():
            continue
        d = {}
        with p.open(newline="") as fh:
            for r in csv.DictReader(fh):
                if r.get("season_type") == "REG" and r.get("position") in POS3:
                    d[f"{r['player_id']}|{r['week']}"] = [r["team"], int(float(r.get("rushing_tds") or 0))
                                                          + int(float(r.get("receiving_tds") or 0)),
                                                          int(float(r.get("carries") or 0)),
                                                          int(float(r.get("targets") or 0))]
        played[s] = d
    (OUT / "pw.json").write_text(json.dumps({"pbp": out, "played": played}))


# ---------------------------------------------------------------------------
# Point-in-time columns
# ---------------------------------------------------------------------------
class Usage:
    """His red-zone usage before a week, from the per-week aggregates (`pbp`)."""

    def __init__(self, pw: dict):
        self.pbp = {int(s): v for s, v in pw["pbp"].items()}
        self.games = defaultdict(list)          # gsis -> [(season, week, team)], oldest first
        for s, d in sorted((int(s), d) for s, d in pw["played"].items()):
            for k, v in d.items():
                g, w = k.split("|")
                self.games[g].append((s, int(w), v[0]))
        for g in self.games:
            self.games[g].sort()
        self.tds = {(int(s), k): v[1] for s, d in pw["played"].items() for k, v in d.items()}

    def window(self, gsis, season, week, n):
        """His last n played games before (season, week) with published play-by-play, this season and last."""
        out = []
        for s, w, team in reversed(self.games.get(gsis, ())):
            if (s, w) >= (season, week):
                continue
            if s < season - 1 or len(out) >= n:
                break
            if f"{team}|{w}" in (self.pbp.get(s) or {}).get("t", {}):
                out.append((s, w, team))
        return out

    def sums(self, gsis, games):
        me, tm = [0] * len(KEYS), [0] * len(KEYS)
        for s, w, team in games:
            p = self.pbp[s]["p"].get(f"{gsis}|{w}")
            t = self.pbp[s]["t"][f"{team}|{w}"]
            for j in range(len(KEYS)):
                me[j] += p[j] if p else 0
                tm[j] += t[j]
        return me, tm

    def columns(self, gsis, season, week) -> dict | None:
        g4, g8 = self.window(gsis, season, week, PG_WINDOW), self.window(gsis, season, week, SH_WINDOW)
        if not g4:
            return None
        me4, _ = self.sums(gsis, g4)
        me, tm = self.sums(gsis, g8)
        c = {f"rzw_{k}": me4[j] / len(g4) for j, k in enumerate(KEYS)}
        sh = lambda a, b: (a / b) if b else 0.0  # noqa: E731
        c.update(rzw_sh20=sh(me[0] + me[3], tm[0] + tm[3]), rzw_sh10=sh(me[1] + me[4], tm[1] + tm[4]),
                 rzw_sh5=sh(me[2] + me[5], tm[2] + tm[5]), rzw_csh20=sh(me[0], tm[0]), rzw_csh10=sh(me[1], tm[1]),
                 rzw_csh5=sh(me[2], tm[2]), rzw_tsh20=sh(me[3], tm[3]), rzw_tsh10=sh(me[4], tm[4]),
                 rzw_ezsh=sh(me[6], tm[6]), rzw_tm10=(tm[1] + tm[4]) / len(g8), rzw_tmc10=tm[1] / len(g8),
                 rzw_n=float(len(g8)))
        # expected inside-10 work a game: his share x his team's inside-10 plays a game
        c["rzw_x10"] = c["rzw_sh10"] * c["rzw_tm10"]
        c["rzw_xc10"] = c["rzw_csh10"] * c["rzw_tmc10"]
        c["rzw_xt10"] = c["rzw_tsh10"] * (tm[4] / len(g8))
        return c


def vacated(rows: list[dict]) -> None:
    """RB rows of one team-week, columns set in place. The backs expected out (p_play_roles under status.OUT_NOW_P,
    the roles' reading) leave their share of the team's inside-10 carries; each back expected to play inherits it
    pro rata to his conditional carry share (om_csh_c), times the team's inside-10 carries a game.
    rzw_v10: inherited inside-10 carries a game, any back out. rzw_v10k: only when an out back had 40%+ of the
    carries. rzw_v10f: rzw_v10k in his first games without them (om_cond_n <= FIRST_GAMES), else 0."""
    import status as ST
    out = [r for r in rows if (r.get("p_play_roles") if r.get("p_play_roles") is not None else 1.0) < ST.OUT_NOW_P]
    act = [r for r in rows if r not in out]
    left = sum(float(r.get("rzw_csh10") or 0.0) for r in out)
    key = any(float(r.get("om_csh") or 0.0) >= KEY_CSH for r in out)
    tot = sum(max(float(r.get("om_csh_c") or 0.0), 0.0) for r in act)
    tmc = max([float(r.get("rzw_tmc10") or 0.0) for r in rows] or [0.0])
    for r in rows:
        v = 0.0
        if r in act and tot > 0 and left > 0:
            v = left * max(float(r.get("om_csh_c") or 0.0), 0.0) / tot * tmc
        first = float(r.get("om_cond_n") or 0.0) <= FIRST_GAMES
        r["rzw_v10"], r["rzw_v10k"] = v, (v if key else 0.0)
        r["rzw_v10f"] = v if (key and first) else 0.0
        r["rzw_keyout"] = 1.0 if (key and r in act) else 0.0
        r["rzw_keyf"] = 1.0 if (key and first and r in act) else 0.0        # the control: the event, unsized


NEW = ["rzw_" + k for k in KEYS] + ["rzw_sh20", "rzw_sh10", "rzw_sh5", "rzw_csh20", "rzw_csh10", "rzw_csh5",
                                      "rzw_tsh20", "rzw_tsh10", "rzw_ezsh", "rzw_tm10", "rzw_tmc10", "rzw_n",
                                      "rzw_x10", "rzw_xc10", "rzw_xt10"]
VAC = ["rzw_v10", "rzw_v10k", "rzw_v10f", "rzw_keyout", "rzw_keyf"]


def add_columns(rows: list[dict], U: Usage) -> dict:
    stats = defaultdict(int)
    teams = defaultdict(list)
    for r in rows:
        if r["pos"] not in POS3:
            continue
        stats["rows"] += 1
        c = U.columns(r.get("gsis"), r["season"], r["week"]) if r.get("gsis") else None
        if c:
            stats["with_history"] += 1
        for k in NEW:
            r[k] = round(c[k], 4) if c else 0.0
        r["rzw_has"] = 1.0 if c else 0.0
        r["rzw_td"] = U.tds.get((r["season"], f"{r.get('gsis')}|{r['week']}"))
        if r["pos"] == "RB" and r.get("team"):
            teams[(r["season"], r["week"], r["team"])].append(r)
    for rs in teams.values():
        vacated(rs)
    for r in rows:
        for k in VAC:
            r.setdefault(k, 0.0) if r["pos"] in POS3 else None
    stats["rb_inherit_rows"] = sum(1 for r in rows if r["pos"] == "RB" and r.get("rzw_v10", 0) > 0)
    stats["rb_first_rows"] = sum(1 for r in rows if r["pos"] == "RB" and r.get("rzw_v10f", 0) > 0)
    return dict(stats)


def load_rows(log=print):
    import own_model_eval as E
    rows = E.augmented_rows(log=log)
    ids = E.sleeper_to_gsis()
    for r in rows:
        if not r.get("gsis") and r.get("sleeper_id"):
            r["gsis"] = ids.get(str(r["sleeper_id"]))
    U = Usage(json.loads((OUT / "pw.json").read_text()))
    st = add_columns(rows, U)
    log(st)
    return rows, st


def frame(log=print) -> None:
    rows, st = load_rows(log)
    (OUT / "frame_stats.json").write_text(json.dumps(st))


def base(log=print) -> None:
    import numpy as np
    import calibrate as C
    import own_model as OM
    import own_model_eval as E
    rows, _ = load_rows(log)
    D = C.Data(rows, C.opponents())
    t = time.time()
    a = E.walk(D, E.Cols(D), lambda p: OM.FEATURES[p], positions=POS3)
    np.save(OUT / "base.npy", a)
    log(f"base walked ({time.time() - t:.0f}s)")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd in ("pbp", "frame", "base"):
        globals()[cmd]()
    else:
        import research_rz_weight_score as S
        getattr(S, cmd)()
