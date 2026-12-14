"""Play-caller and head-coach changes: shared research helpers (offline). reports/research_coach_change.md.

Source: the hand-kept play-caller list (samhoppen/NFL_public `all_playcallers.csv`: offensive play caller, defensive
play caller and head coach for every team-game) and nflverse games.csv (which games are played). The list is
back-filled: a change overwrites the caller of every later game, so one copy can't say when a change became known.
Two dated copies are kept in .cache/coach_change/ (8 Dec and 14 Dec 2026) as the only evidence of that here.

A regime is a run of a team's games in one season under the same offensive play caller (kind "opc") or head coach
("hc"). An in-season change is a game whose caller differs from the team's previous game's that season.

Point-in-time state of a row (team, season, week), `state`: read only from the team's PLAYED games before `week`:
  c       the week the current run of the last game's caller began (None when it began the season: no change)
  n_post  played games in that run (>= 1)
  n_pre   played games this season before c
So a row carries a change only from the second game under the new caller, when the first is already played: no
question of when the change was announced. The first game after a change (`first`: the list's record for the row's
own game differs from the last game's) is reported apart and never used by a rolling-origin variant.
"""
from __future__ import annotations

import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

CACHE = ROOT / ".cache"
WORK = CACHE / "coach_change"
LIST = WORK / "all_playcallers_2026-12-14.csv"
LIST_OLD = WORK / "all_playcallers_2026-12-08.csv"
FIRST, LAST = 2020, 2026
KIND = {"opc": "off_play_caller", "hc": "head_coach"}


def norm(n):
    return re.sub(r"[^a-z]", "", (n or "").lower())


def played_games():
    """{(season, week, team): game row} for REG games with a score."""
    out = {}
    with (CACHE / "games.csv").open(newline="") as fh:
        for g in csv.DictReader(fh):
            if g["game_type"] != "REG" or not (FIRST - 1 <= int(g["season"]) <= LAST) or g["home_score"] in ("", "NA"):
                continue
            for side in ("home", "away"):
                out[(int(g["season"]), int(g["week"]), g[side + "_team"])] = dict(g, side=side)
    return out


def callers(path=LIST):
    """{(season, team): [(week, {"opc", "hc", names}) ...] sorted} for REG weeks 1-18 (every listed game)."""
    out = defaultdict(list)
    with Path(path).open(newline="") as fh:
        for r in csv.DictReader(fh):
            s, w = int(r["season"]), int(r["week"])
            if not (FIRST - 1 <= s <= LAST) or w > 18:
                continue
            out[(s, r["team"])].append((w, {"opc": norm(r["off_play_caller"]), "hc": norm(r["head_coach"]),
                                            "any": norm(r["off_play_caller"]) + "|" + norm(r["head_coach"]),
                                            "any_name": r["off_play_caller"] + " / " + r["head_coach"],
                                            "opc_name": r["off_play_caller"], "hc_name": r["head_coach"]}))
    for v in out.values():
        v.sort(key=lambda x: x[0])
    return out


class Regimes:
    def __init__(self, path=LIST, played=None):
        self.cal = callers(path)
        self.played = played if played is not None else played_games()
        self.seq = {}        # (season, team) -> [(week, rec)] of played games
        for (s, t), v in self.cal.items():
            self.seq[(s, t)] = [(w, r) for w, r in v if (s, w, t) in self.played]

    def events(self, kind="opc"):
        """In-season changes among played games: dicts with season, team, week (first game under the new one),
        idx (game number that season, 0-based), old, new, games_after, reverted (a fill-in: the old one is back
        within 2 games), back (the return from a fill-in), lasting = neither; with_hc (the head coach changed in the same game; kind opc)."""
        out = []
        for (s, t), v in sorted(self.seq.items()):
            if s < FIRST:
                continue
            for i in range(1, len(v)):
                a, b = v[i - 1][1], v[i][1]
                if a[kind] != b[kind]:
                    run = 1
                    while i + run < len(v) and v[i + run][1][kind] == b[kind]:
                        run += 1
                    rev = run <= 2 and i + run < len(v) and v[i + run][1][kind] == a[kind]
                    back = bool(out) and out[-1]["season"] == s and out[-1]["team"] == t and out[-1]["reverted"] \
                        and norm(out[-1]["old"]) == b[kind]
                    out.append({"season": s, "team": t, "week": v[i][0], "idx": i, "old": a[kind + "_name"],
                                "new": b[kind + "_name"], "games_after": run, "reverted": rev, "back": back,
                                "with_hc": a["hc"] != b["hc"], "with_opc": a["opc"] != b["opc"]})
        return out

    def offseason(self, kind="opc"):
        """Team-seasons whose first game's caller differs from the last game of the season before."""
        out = []
        for (s, t), v in sorted(self.seq.items()):
            p = self.seq.get((s - 1, t))
            if s >= FIRST and v and p and v[0][1][kind] != p[-1][1][kind]:
                out.append((s, t))
        return out

    def state(self, team, season, week, kind="opc"):
        """Point-in-time (played games before `week` only). The current regime is every game this season under the
        last game's caller; a change is on when the season's first game had another caller (so a one-game fill-in
        ends when the old caller is back). {"c": first week under the current caller or None, "n_post", "n_pre",
        "weeks_post", "weeks_pre"}."""
        v = [(w, r) for w, r in self.seq.get((season, team), []) if w < week]
        if not v:
            return {"c": None, "n_post": 0, "n_pre": 0, "weeks_post": [], "weeks_pre": []}
        cur = v[-1][1][kind]
        post = [w for w, r in v if r[kind] == cur]
        pre = [w for w, r in v if r[kind] != cur]
        if v[0][1][kind] == cur:
            return {"c": None, "n_post": len(v), "n_pre": 0, "weeks_post": [w for w, _ in v], "weeks_pre": []}
        return {"c": post[0], "n_post": len(post), "n_pre": len(pre), "weeks_post": post, "weeks_pre": pre}

    def first(self, team, season, week, kind="opc"):
        """The list's record for the row's own game differs from the team's last played game's (not point-in-time)."""
        v = [(w, r) for w, r in self.seq.get((season, team), []) if w < week]
        me = [r for w, r in self.cal.get((season, team), []) if w == week]
        return bool(v and me and me[0][kind] != v[-1][1][kind])


def player_weeks(seasons=range(FIRST, LAST + 1)):
    """nflverse weekly player rows (REG): {(season, week, team): [row]} with numbers parsed."""
    num = ("targets", "carries", "receptions", "attempts", "sacks_suffered", "fantasy_points_ppr", "receiving_yards",
           "rushing_yards", "passing_yards", "receiving_tds", "rushing_tds", "passing_tds")
    out = defaultdict(list)
    for s in seasons:
        with (CACHE / f"stats_player_week_{s}.csv").open(newline="") as fh:
            for r in csv.DictReader(fh):
                if r.get("season_type", "REG") != "REG":
                    continue
                d = {"pid": r["player_id"], "pos": r["position"], "name": r.get("player_display_name"), "team": r["team"]}
                for k in num:
                    try:
                        d[k] = float(r.get(k) or 0)
                    except ValueError:
                        d[k] = 0.0
                out[(s, int(r["week"]), r["team"])].append(d)
    return out
