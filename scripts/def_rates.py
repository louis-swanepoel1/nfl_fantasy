"""What each defense allows, and what each offense gives up, from nflverse play-by-play (stdlib).

Research 30 Nov 2026 (reports/research_2026_11_30.md): the owner saw Tennessee give up far more
to QBs than Jacksonville while our QB projection barely moved with the opponent. This module is
the missing defensive data, point-in-time:

  aggregate(fh, positions)  one pass over a season's play-by-play CSV -> per game, per side:
                            {"wk|offense|defense": [GF vector]}
  DefRates(aggs, sched)     rates over a team's recent games before a week, shrunk toward the
                            league, as log ratios (or differences for EPA):
      .defense(team, s, w)  what the defense allowed (EPA per dropback, success rate, yards per
                            attempt, explosive pass rate, pass TD rate, INT rate, sack and hit
                            rates, QB rushing, RB rushing (yards a carry, success, TDs), targets,
                            yards and TDs by receiver position, red-zone TD rate, field goals)
      .offense(team, s, w)  the same from the offense's side (for DEF and K rows)

Windows: the team's last `n` games before the week (last season's at half weight while this
season has fewer), each rate (num + k x league rate x den_per_game) / (den + k x den_per_game):
k games of league-average evidence. League rates come from last season and this season's
earlier weeks. Only games before the week count.

Cache: .cache/defrates_pbp_{season}.json (one aggregate per season).
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import math
from collections import defaultdict
from pathlib import Path

from sources import num

GF = ("plays", "db", "att", "cmp", "pyds", "ptd", "int", "sack", "hit", "epa_db", "succ_db", "expl_p",
      "qb_ratt", "qb_ryds", "qb_rtd", "rb_att", "rb_yds", "rb_td", "rb_succ", "rb_expl", "rb_epa",
      "t_RB", "y_RB", "c_RB", "td_RB", "t_WR", "y_WR", "c_WR", "td_WR", "t_TE", "y_TE", "c_TE", "td_TE",
      "dr", "rz_dr", "rz_td", "fga", "fgm", "fum_lost", "epa_play", "games")
GI = {k: i for i, k in enumerate(GF)}
RECV = ("RB", "WR", "TE")

# feature name -> (numerator, denominator, kind); kind "ratio" = log(rate / league), "diff" = rate - league
RATES = {
    "epa_db": ("epa_db", "db", "diff"), "succ_db": ("succ_db", "db", "ratio"), "ypa": ("pyds", "att", "ratio"),
    "expl": ("expl_p", "att", "ratio"), "ptd": ("ptd", "att", "ratio"), "int": ("int", "att", "ratio"),
    "sack": ("sack", "db", "ratio"), "hit": ("hit", "db", "ratio"), "db_g": ("db", "games", "ratio"),
    "qb_ryds": ("qb_ryds", "games", "ratio"), "qb_rtd": ("qb_rtd", "games", "ratio"),
    "rb_ypc": ("rb_yds", "rb_att", "ratio"), "rb_succ": ("rb_succ", "rb_att", "ratio"),
    "rb_td": ("rb_td", "games", "ratio"), "rb_att_g": ("rb_att", "games", "ratio"),
    "rb_epa": ("rb_epa", "rb_att", "diff"), "rb_expl": ("rb_expl", "rb_att", "ratio"),
    "rz_td": ("rz_td", "rz_dr", "ratio"), "rz_g": ("rz_dr", "games", "ratio"), "fga_g": ("fga", "games", "ratio"),
    "fum": ("fum_lost", "plays", "ratio"), "epa_play": ("epa_play", "plays", "diff"),
    **{f"t_{p}": (f"t_{p}", "games", "ratio") for p in RECV},
    **{f"ypt_{p}": (f"y_{p}", f"t_{p}", "ratio") for p in RECV},
    **{f"tdpt_{p}": (f"td_{p}", f"t_{p}", "ratio") for p in RECV},
    **{f"cr_{p}": (f"c_{p}", f"t_{p}", "ratio") for p in RECV},
}
SEASON_WEIGHT = (1.0, 0.5)


def aggregate(fh, positions: dict) -> dict:
    """positions: {gsis: position}. Returns {"g": {"wk|off|def": GF vector}}."""
    reader = csv.reader(fh)
    head = next(reader)
    col = {k: i for i, k in enumerate(head)}

    def g(row, k):
        i = col.get(k)
        return row[i] if i is not None and i < len(row) else ""

    out = defaultdict(lambda: [0.0] * len(GF))
    drives = {}   # (game, off, drive) -> [key, reached rz, result]
    for row in reader:
        if g(row, "season_type") != "REG":
            continue
        off, de, wk = g(row, "posteam"), g(row, "defteam"), g(row, "week")
        if not off or not de:
            continue
        key = f"{wk}|{off}|{de}"
        v = out[key]
        dkey = (g(row, "game_id"), off, g(row, "fixed_drive"))
        if dkey[2]:
            d = drives.setdefault(dkey, [key, False, g(row, "fixed_drive_result")])
            yl = num(g(row, "yardline_100"), None)
            if yl is not None and yl <= 20 and g(row, "play_type") != "no_play":
                d[1] = True
        if g(row, "field_goal_attempt") == "1":
            v[GI["fga"]] += 1
            v[GI["fgm"]] += g(row, "field_goal_result") == "made"
        if g(row, "two_point_attempt") == "1" or g(row, "play_type") in ("no_play", "") or g(row, "aborted_play") == "1":
            continue
        pt = g(row, "play_type")
        if pt not in ("pass", "run", "qb_kneel", "qb_spike"):
            continue
        if pt in ("qb_kneel", "qb_spike"):
            continue
        yards = num(g(row, "yards_gained"))
        epa = num(g(row, "epa"))
        v[GI["plays"]] += 1
        v[GI["epa_play"]] += epa
        v[GI["fum_lost"]] += g(row, "fumble_lost") == "1"
        if g(row, "qb_dropback") == "1":
            qepa = num(g(row, "qb_epa"), None)
            qepa = epa if qepa is None else qepa
            v[GI["db"]] += 1
            v[GI["epa_db"]] += qepa
            v[GI["succ_db"]] += qepa > 0
            v[GI["hit"]] += g(row, "qb_hit") == "1"
            if g(row, "sack") == "1":
                v[GI["sack"]] += 1
            elif g(row, "qb_scramble") == "1":
                v[GI["qb_ratt"]] += 1
                v[GI["qb_ryds"]] += yards
                v[GI["qb_rtd"]] += g(row, "rush_touchdown") == "1"
            elif g(row, "pass_attempt") == "1":
                v[GI["att"]] += 1
                rid = g(row, "receiver_player_id")
                rp = positions.get(rid)
                if rp == "FB":
                    rp = "RB"
                if g(row, "complete_pass") == "1":
                    v[GI["cmp"]] += 1
                    v[GI["pyds"]] += yards
                    v[GI["expl_p"]] += yards >= 20
                if g(row, "pass_touchdown") == "1":
                    v[GI["ptd"]] += 1
                if g(row, "interception") == "1":
                    v[GI["int"]] += 1
                if rp in RECV:
                    v[GI[f"t_{rp}"]] += 1
                    if g(row, "complete_pass") == "1":
                        v[GI[f"c_{rp}"]] += 1
                        v[GI[f"y_{rp}"]] += yards
                    v[GI[f"td_{rp}"]] += g(row, "pass_touchdown") == "1"
        elif g(row, "rush_attempt") == "1":
            rid = g(row, "rusher_player_id")
            rp = positions.get(rid)
            td = g(row, "rush_touchdown") == "1"
            if rp == "QB":
                v[GI["qb_ratt"]] += 1
                v[GI["qb_ryds"]] += yards
                v[GI["qb_rtd"]] += td
            elif rp in ("RB", "FB"):
                v[GI["rb_att"]] += 1
                v[GI["rb_yds"]] += yards
                v[GI["rb_td"]] += td
                v[GI["rb_succ"]] += epa > 0
                v[GI["rb_expl"]] += yards >= 10
                v[GI["rb_epa"]] += epa
    for (_, _, _), (key, rz, res) in drives.items():
        v = out[key]
        v[GI["dr"]] += 1
        if rz:
            v[GI["rz_dr"]] += 1
            v[GI["rz_td"]] += res == "Touchdown"
    for v in out.values():
        v[GI["games"]] = 1.0
    return {"g": dict(out)}


def positions_from_stats(path: Path) -> dict:
    out = {}
    with Path(path).open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("player_id") and r.get("position"):
                out[r["player_id"]] = r["position"]
    return out


def season_agg(cache_dir: Path, season: int, pbp_path: Path | None = None, positions: dict | None = None,
               refresh: bool = False) -> dict | None:
    """The aggregate for one season, cached at cache_dir/defrates_pbp_{season}.json. pbp_path: a
    play_by_play CSV (.csv or .csv.gz); without it and without a cache, None."""
    cache = Path(cache_dir) / f"defrates_pbp_{season}.json"
    if cache.exists() and not refresh:
        return json.loads(cache.read_text())
    if pbp_path is None or not Path(pbp_path).exists():
        return None
    if positions is None:
        positions = positions_from_stats(Path(cache_dir) / f"stats_player_week_{season}.csv")
    opener = gzip.open if str(pbp_path).endswith(".gz") else open
    with opener(pbp_path, "rt", newline="") as fh:
        agg = aggregate(fh, positions)
    cache.write_text(json.dumps(agg, separators=(",", ":")))
    return agg


class DefRates:
    """aggs: {season: aggregate()}. Point-in-time windows over each team's games."""

    def __init__(self, aggs: dict):
        self.by_def = defaultdict(list)   # team -> [(s, w, vec)]
        self.by_off = defaultdict(list)
        for s, agg in aggs.items():
            for key, v in agg["g"].items():
                wk, off, de = key.split("|")
                self.by_def[de].append((int(s), int(wk), v))
                self.by_off[off].append((int(s), int(wk), v))
        for d in (self.by_def, self.by_off):
            for v in d.values():
                v.sort(key=lambda x: (x[0], x[1]))
        self._lg = {}
        self._memo = {}

    def league(self, s: int, w: int) -> list[float]:
        """League totals per game over last season and this season before week w."""
        key = (s, w)
        if key not in self._lg:
            tot, n = [0.0] * len(GF), 0
            for xs in self.by_def.values():
                for gs, gw, v in xs:
                    if gs == s - 1 or (gs == s and gw < w):
                        tot = [a + b for a, b in zip(tot, v)]
                        n += 1
            self._lg[key] = [x / max(n, 1) for x in tot]
        return self._lg[key]

    def window(self, team: str, s: int, w: int, n: int, side: str = "def", prev_w: float = 0.5,
               season_only: bool = False) -> tuple[list[float], float]:
        """Weighted sums over the team's last n games before (s, w): this season's first, then last
        season's at prev_w. Returns (sums, weighted games)."""
        xs = (self.by_def if side == "def" else self.by_off).get(team, [])
        got = [x for x in xs if (x[0] == s and x[1] < w) or (x[0] == s - 1 and not season_only)]
        got = sorted(got, key=lambda x: (x[0], x[1]), reverse=True)[:n]
        tot, k = [0.0] * len(GF), 0.0
        for gs, _, v in got:
            wt = 1.0 if gs == s else prev_w
            tot = [a + wt * b for a, b in zip(tot, v)]
            k += wt
        return tot, k

    def features(self, team: str | None, s: int, w: int, n: int = 8, k: float = 3.0, side: str = "def",
                 names=None, season_only: bool = False) -> dict:
        """{rate name: log(shrunk rate / league) or (shrunk rate - league)} for the team's window."""
        if not team:
            return {}
        key = (team, s, w, n, k, side, season_only)
        if key in self._memo:
            out = self._memo[key]
        else:
            lg = self.league(s, w)
            tot, _ = self.window(team, s, w, n, side, season_only=season_only)
            out = {}
            for name, (a, b, kind) in RATES.items():
                la, lb = lg[GI[a]], lg[GI[b]]
                if lb <= 0:
                    continue
                lr = la / lb
                r = (tot[GI[a]] + k * la) / (tot[GI[b]] + k * lb)
                if kind == "diff":
                    out[name] = r - lr
                elif lr > 0 and r > 0:
                    out[name] = math.log(r / lr)
            self._memo[key] = out
        if names:
            return {x: out.get(x, 0.0) for x in names}
        return dict(out)


def load(cache_dir: Path, seasons, pbp_dir: Path | None = None) -> DefRates:
    aggs = {}
    for s in seasons:
        p = None
        if pbp_dir is not None:
            p = Path(pbp_dir) / f"play_by_play_{s}.csv.gz"
        a = season_agg(cache_dir, s, p)
        if a:
            aggs[s] = a
    return DefRates(aggs)


def from_text(text: str, positions: dict) -> dict:
    """aggregate() of a CSV held in memory (tests)."""
    return aggregate(io.StringIO(text), positions)
