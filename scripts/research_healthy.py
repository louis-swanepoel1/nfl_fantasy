#!/usr/bin/env python3
"""Played hurt vs healthy: segments, not cleaning (research, 7 Dec 2026; reports/research_healthy_segments.md).

Owner, 7 Dec 2026: "players do play differently when they're healthy and when not ... so that we can put them almost
into different segments, because when he is healthy, he's really good."

Part 1 (standard library; the offline test covers it): label every RB/WR/TE game 2020-26 as played hurt or healthy,
point-in-time. A game's label reads only injury reports dated before its kickoff: that week's final report (nflverse
publishes the final report, about 24 h before kickoff) and the reports of earlier weeks. Labels:
  pit        listed this week with an injury (not a rest/personal/coach line) and a game status
             (Questionable, Doubtful) or a limited / did-not-practise line          -> "hurt"
  pit_any    pit, or listed this week with an injury on a full-practice line            (any listing)
  pit_carry  pit, or a pit listing in either of his team's two previous game weeks     (a listing still active)
  expost     ex post (measurement only, never an input): his snap share in the game is under 0.6 x his median
             share in his other games of the season AND he is listed with an injury on the next week's report
             or misses his team's next game ("left early / hurt in the game")
Part 2 (numpy): the within-player dip in hurt games (usage share, snap share, efficiency), by position and body part,
and the recovery after a hurt spell.
Part 3 (standard library): candidate inputs on the Blend model's matrix rows (pid, season, week), each from games
before the row's week plus this week's final report (`candidates`).

    python3 scripts/research_healthy.py label      # writes .cache/healthy/games.json.gz
    .cache/venv/bin/python scripts/dev/healthy/dip.py          # the dip tables (markdown on stdout)
    python3 scripts/research_healthy.py cands POS  # writes .cache/healthy/cands_<POS>.json.gz for the matrix rows
Nothing here is imported by live code.
"""
from __future__ import annotations

import csv
import gzip
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))

import returns as RT  # noqa: E402  (body_group, is_injury: one definition)

CACHE = ROOT / ".cache"
OUT = CACHE / "healthy"
SEASONS = tuple(range(2020, 2027))
POSITIONS = ("RB", "WR", "TE")
HURT_STATUS = ("Questionable", "Doubtful")       # Out/IR do not play: they never label a played game
SNAP_LOW = 0.6                                   # ex post: share under 0.6 x his usual
SOFT = ("hamstring", "soft")                     # soft tissue (returns.BODY groups); "other" is everything else
CARRY_WEEKS = 2


# ------------------------------------------------------------------------------------------------ the report
def practice_level(text: str | None) -> str:
    t = (text or "").lower()
    if "did not" in t:
        return "dnp"
    if "limited" in t:
        return "limited"
    if "full" in t:
        return "full"
    return "none"


def listing(rec: dict) -> dict | None:
    """One report line -> {"level": "hurt" | "minor", "body": group, "status", "practice"}; None when the line is not
    an injury (rest, personal, coach's decision) or names nothing."""
    inj = (rec.get("report_primary_injury") or "").strip() or (rec.get("practice_primary_injury") or "").strip()
    if not inj or not RT.is_injury(inj):
        return None
    status = (rec.get("report_status") or "").strip()
    prac = practice_level(rec.get("practice_status"))
    hurt = status in HURT_STATUS or prac in ("limited", "dnp")
    return {"level": "hurt" if hurt else "minor", "body": RT.body_group(inj), "status": status, "practice": prac}


def load_reports(seasons=SEASONS, cache=CACHE) -> dict:
    """{(season, pid): {week: listing}} from nflverse's injury files (the final report of each week)."""
    out: dict = defaultdict(dict)
    for s in seasons:
        f = Path(cache) / f"injuries_{s}.csv"
        if not f.exists():
            continue
        with f.open(newline="") as fh:
            for r in csv.DictReader(fh):
                if (r.get("game_type") or r.get("season_type") or "REG") != "REG" or r.get("position") not in POSITIONS:
                    continue
                lst = listing(r)
                if lst and r.get("gsis_id"):
                    out[(int(r["season"]), r["gsis_id"])][int(r["week"])] = lst
    return dict(out)


def label(rep_weeks: dict, week: int, team_weeks: list[int], mode: str = "pit") -> bool:
    """Is the game of `week` played hurt, point-in-time? `rep_weeks` {week: listing} of this player-season;
    `team_weeks` his team's game weeks (sorted). Reads only weeks <= `week` (the week's own final report is published
    before its kickoff)."""
    cur = rep_weeks.get(week)
    if mode in ("pit", "pit_carry", "pit_any"):
        if cur and (cur["level"] == "hurt" or mode == "pit_any"):
            return True
        if mode == "pit_carry":
            prev = [w for w in team_weeks if w < week][-CARRY_WEEKS:]
            return any((rep_weeks.get(w) or {}).get("level") == "hurt" for w in prev)
        return False
    raise ValueError(mode)


# ------------------------------------------------------------------------------------------------ the games
def _f(x) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def _rows(path: Path):
    with path.open(newline="") as fh:
        yield from csv.DictReader(fh)


def pfr_map(cache=CACHE) -> dict:
    out = {}
    f = Path(cache) / "db_playerids.csv"
    if f.exists():
        for r in _rows(f):
            if r.get("pfr_id") and r.get("gsis_id"):
                out[r["pfr_id"]] = r["gsis_id"]
    return out


def load_games(seasons=SEASONS, cache=CACHE) -> list[dict]:
    """Every RB/WR/TE regular-season game line with his usage, his team's totals and his snap share."""
    cache = Path(cache)
    pm = pfr_map(cache)
    games = []
    for s in seasons:
        team = {}
        for r in _rows(cache / f"stats_team_week_{s}.csv"):
            if r.get("season_type", "REG") == "REG":
                team[(r["team"], int(r["week"]))] = (_f(r["targets"]), _f(r["carries"]), _f(r["attempts"]))
        snaps = {}
        f = cache / f"snap_counts_{s}.csv"
        if f.exists():
            for r in _rows(f):
                if r.get("game_type", "REG") == "REG" and r.get("pfr_player_id") in pm:
                    snaps[(pm[r["pfr_player_id"]], int(r["week"]))] = _f(r["offense_pct"])
        for r in _rows(cache / f"stats_player_week_{s}.csv"):
            if r.get("season_type") != "REG" or r.get("position") not in POSITIONS:
                continue
            w = int(r["week"])
            tt, tc, ta = team.get((r["team"], w), (0.0, 0.0, 0.0))
            g = {"season": s, "week": w, "pid": r["player_id"], "name": r["player_display_name"], "pos": r["position"],
                 "team": r["team"], "tgt": _f(r["targets"]), "car": _f(r["carries"]), "rec": _f(r["receptions"]),
                 "ryd": _f(r["receiving_yards"]), "ppr": _f(r["fantasy_points_ppr"]),
                 "ret": _f(r.get("kickoff_return_yards")) + _f(r.get("punt_return_yards")),
                 "team_tgt": tt, "team_car": tc, "snap": snaps.get((r["player_id"], w))}
            games.append(g)
    return games


def team_weeks(games: list[dict]) -> dict:
    tw = defaultdict(set)
    for g in games:
        tw[(g["season"], g["team"])].add(g["week"])
    return {k: sorted(v) for k, v in tw.items()}


def usage(g: dict) -> float | None:
    """The usage share the segments compare: WR/TE target share; RB opportunity share (carries + targets)."""
    if g["pos"] == "RB":
        d = g["team_car"] + g["team_tgt"]
        return (g["car"] + g["tgt"]) / d if d > 0 else None
    return g["tgt"] / g["team_tgt"] if g["team_tgt"] > 0 else None


def labelled(games: list[dict], reports: dict) -> list[dict]:
    """Adds each label (point-in-time and ex post) and the listing's body group to every game."""
    tw = team_weeks(games)
    by_ps = defaultdict(list)
    for g in games:
        by_ps[(g["season"], g["pid"])].append(g)
    for (s, pid), gs in by_ps.items():
        gs.sort(key=lambda g: g["week"])
        rep = reports.get((s, pid), {})
        for i, g in enumerate(gs):
            weeks = tw.get((s, g["team"]), [])
            for m in ("pit", "pit_any", "pit_carry"):
                g[m] = label(rep, g["week"], weeks, m)
            cur = rep.get(g["week"])
            g["body"] = cur["body"] if cur else None
            # ex post: low snaps for him, then a listing next week or a missed next team game
            others = [x["snap"] for x in gs if x is not g and x["snap"] is not None]
            usual = statistics.median(others) if len(others) >= 2 else None
            nxt = [w for w in weeks if w > g["week"]]
            nw = nxt[0] if nxt else None
            played_next = nw is not None and any(x["week"] == nw for x in gs)
            listed_next = nw is not None and (rep.get(nw) or {}).get("level") == "hurt"
            low = g["snap"] is not None and usual is not None and usual >= 0.3 and g["snap"] < SNAP_LOW * usual
            g["expost"] = bool(low and nw is not None and (listed_next or not played_next))
            g["usual_snap"] = usual
    return games


def save_games(games: list[dict], out=OUT) -> Path:
    Path(out).mkdir(parents=True, exist_ok=True)
    f = Path(out) / "games.json.gz"
    f.write_bytes(gzip.compress(json.dumps(games).encode()))
    return f


def read_games(out=OUT) -> list[dict]:
    return json.loads(gzip.decompress((Path(out) / "games.json.gz").read_bytes()))


# ------------------------------------------------------------------------------------------------ candidate inputs
MIN_HEALTHY, MIN_HURT = 2, 1
FULL_LOAD = 0.70        # H7: a past game at 70%+ of the snaps (known after that game, before the row's kickoff)
CLIP = (-0.5, 1.0)


def _share(gs: list[dict]) -> float | None:
    """Pooled usage share over games: sum of his usage / sum of the team's (the store's share rule)."""
    if not gs:
        return None
    num = den = 0.0
    for g in gs:
        if g["pos"] == "RB":
            num += g["car"] + g["tgt"]
            den += g["team_car"] + g["team_tgt"]
        else:
            num += g["tgt"]
            den += g["team_tgt"]
    return num / den if den > 0 else None


def _ratio(a, b):
    if a is None or b is None or b <= 0:
        return None
    return min(max(a / b - 1.0, CLIP[0]), CLIP[1])


def row_inputs(prior: list[dict], rep_this_week: dict | None, mode: str = "pit") -> dict:
    """The segment inputs for one row. `prior`: his labelled games of the season before the row's week (sorted);
    `rep_this_week`: this week's final-report listing (None if not on it). Nothing after the row's kickoff."""
    hurt = [g for g in prior if g[mode]]
    healthy = [g for g in prior if not g[mode]]
    sh_all, sh_h, sh_u = _share(prior), _share(healthy), _share(hurt)
    sh_h4 = _share(healthy[-4:])
    now_hurt = bool(rep_this_week and rep_this_week["level"] == "hurt")
    if mode == "pit_any":
        now_hurt = bool(rep_this_week)
    elif mode == "pit_carry" and not now_hurt and prior:
        now_hurt = any(g["pit"] for g in prior[-CARRY_WEEKS:])
    lh = 0.0 if now_hurt else 1.0
    ok_h = len(healthy) >= MIN_HEALTHY and len(hurt) >= MIN_HURT
    ok_u = len(hurt) >= 2 and len(healthy) >= MIN_HEALTHY
    last8 = prior[-8:]
    full = [g for g in prior if g["snap"] is not None and g["snap"] >= FULL_LOAD]
    part = [g for g in prior if g["snap"] is not None and g["snap"] < FULL_LOAD]
    ok_f = len(full) >= MIN_HEALTHY and len(part) >= 1
    return {"gap_full": (_ratio(_share(full), sh_all) or 0.0) if ok_f else 0.0,
            "lh": lh, "n_hurt8": float(sum(1 for g in last8 if g[mode])),
            "gap_h": (_ratio(sh_h, sh_all) or 0.0) if ok_h else 0.0,
            "gap_h4": (_ratio(sh_h4, sh_all) or 0.0) if ok_h else 0.0,
            "gap_u": (_ratio(sh_u, sh_all) or 0.0) if ok_u else 0.0,
            "sh_h": sh_h if ok_h else None, "sh_all": sh_all,
            "after_spell": 1.0 if (lh and prior and prior[-1][mode]) else 0.0}


def candidates(rows: list[tuple], games: list[dict], reports: dict, mode: str = "pit") -> list[dict]:
    """rows: [(season, week, pid)] (the matrix's order). Each row reads his games of that season before its week."""
    by_ps = defaultdict(list)
    for g in games:
        by_ps[(g["season"], g["pid"])].append(g)
    for v in by_ps.values():
        v.sort(key=lambda g: g["week"])
    out = []
    for s, w, pid in rows:
        prior = [g for g in by_ps.get((s, pid), []) if g["week"] < w]
        out.append(row_inputs(prior, reports.get((s, pid), {}).get(w), mode))
    return out


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "label"
    if cmd == "label":
        reps = load_reports()
        gs = labelled(load_games(), reps)
        f = save_games(gs)
        n = len(gs)
        print(f"{n} games -> {f}; pit {sum(g['pit'] for g in gs)}, pit_any {sum(g['pit_any'] for g in gs)}, "
              f"pit_carry {sum(g['pit_carry'] for g in gs)}, expost {sum(g['expost'] for g in gs)}")
    elif cmd == "cands":
        import numpy as np   # offline only
        pos = argv[2]
        mat = Path(argv[3]) if len(argv) > 3 else CACHE / "blend" / "fix2" / f"mat2_{pos}" / f"mat_{pos}.npz"
        if pos == "RB":
            mat = Path(argv[3]) if len(argv) > 3 else CACHE / "blend" / "mat" / "mat_RB.npz"
        z = np.load(mat)
        rows = list(zip(z["season"].tolist(), z["week"].tolist(), [str(p) for p in z["pid"]]))
        gs = read_games()
        reps = load_reports()
        res = {}
        for mode in ("pit", "pit_carry"):
            c = candidates(rows, gs, reps, mode)
            res[mode] = {k: [r[k] for r in c] for k in c[0]}
        OUT.mkdir(parents=True, exist_ok=True)
        f = OUT / f"cands_{pos}.json.gz"
        tmp = f.with_suffix(".tmp")
        tmp.write_bytes(gzip.compress(json.dumps({"rows": rows, "cands": res}).encode()))
        tmp.replace(f)
        print("wrote", f, len(rows))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
