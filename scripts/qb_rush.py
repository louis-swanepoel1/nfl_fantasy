"""QB rushing, projected from its parts (no Sleeper input). Standard library only.

A QB's rushing line is split into what drives it, each part shrunk toward the
rate of QBs with little history and refitted (actual = a + b * raw) on the
expected starters of the seasons before, as qb_proj does:

  designed runs   per game, kneel-downs left out (his last QB_GAMES games;
                  last season at half weight, two back at a quarter)
  scrambles       per dropback, x the dropbacks the caller projects (qb_proj's
                  volume) or his own recent dropbacks
  kneel-downs     per game, from the spread (favourites kneel more), about -1 yard each
  yards           per designed run and per scramble, shrunk by 20 carries
  touchdowns      goal-line opportunity, not past TDs (TDs are lumpy):
                    his share of the team's rushes inside the 5 (shrunk) x the
                    team's goal-line rushes a game (shrunk, x implied points) x
                    the QB goal-line TD rate, plus TDs from outside the 5 per carry
  40+ runs        per carry, shrunk

    rush_points(U, season, week, gsis, team, dropbacks=None) -> {"pts", "stats", "parts", ...}

Only games before the week count. Play-by-play is aggregated once per season to
.cache/qbrush_pbp_{season}.json (also used by qb_avail for who took the snaps).
See reports/qb_rushing.md.
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import statistics
import time
from collections import defaultdict

import derived_qbstat as _DQ
from sources import NFLVERSE, _get, num

QB_GAMES = 16
SEASON_WEIGHT = (1.0, 0.5, 0.25)
K_RUN_GAMES = 4        # designed runs a game: shrink strength (games)
K_SCR_DB = 150         # scrambles per dropback: shrink strength (dropbacks)
K_YPC = 20             # yards per carry: shrink strength (carries)
K_GL_SHARE = 6         # QB share of the team's goal-line rushes: shrink strength (team goal-line rushes)
K_TEAM_GL = 6          # team goal-line rushes a game: shrink strength (games)
K_40 = 60              # 40+ runs per carry: shrink strength (carries)
GL_TD_SOURCE = "share"  # "share": goal-line share x team rushes x TD rate; "own": his TDs a game (old way)
SCRIPT = True          # designed runs and scrambles calibrated with the spread and total
CAL_SEASONS = 3
PRIOR_DB = 60          # "little history": fewer prior dropbacks than this
TEAM_GAMES = 8

# Per QB-game vector
V = ("db", "scr", "scr_yds", "scr_td", "run", "run_yds", "run_td", "kneel", "kneel_yds",
     "gl", "gl_td", "rz", "short", "r40", "rtd40", "rtd50", "lead_run", "trail_run", "plays",
     "first_s", "last_s")
# Per team-game vector (every rusher)
T = ("rush", "gl_rush", "gl_td", "rz_rush", "plays", "qb_gl")
IV = {k: i for i, k in enumerate(V)}
IT = {k: i for i, k in enumerate(T)}


# ---------------------------------------------------------------------------
# Play-by-play
# ---------------------------------------------------------------------------
def pbp_games(f, season: int, current: int, local_dir=None) -> dict:
    """Aggregate one season (cached). local_dir: a folder with play_by_play_{season}.csv.gz
    (offline evaluation); otherwise downloaded from nflverse."""
    cache = f.cache_dir / f"qbrush_pbp_{season}.json"
    age = 3 * 3600 if season >= current else 60 * 86400
    if cache.exists() and time.time() - cache.stat().st_mtime < age:
        return json.loads(cache.read_text())
    local = None if local_dir is None else local_dir / f"play_by_play_{season}.csv.gz"
    if local is not None and local.exists():
        body = local.read_bytes()
    else:
        body, _ = _get(f"{NFLVERSE}/pbp/play_by_play_{season}.csv.gz")
    out = aggregate(io.StringIO(gzip.decompress(body).decode("utf-8")))
    cache.write_text(json.dumps(out, separators=(",", ":")))
    return out


def aggregate(fh) -> dict:
    """{"qb": {"wk|team": {gsis: V-vector}}, "team": {"wk|team": T-vector}}. QBs are players
    with a dropback that season; REG season only; two-point tries and no-plays left out."""
    reader = csv.reader(fh)
    head = next(reader)
    col = {k: i for i, k in enumerate(head)}

    def g(row, k):
        i = col.get(k)
        return row[i] if i is not None and i < len(row) else ""

    qb = defaultdict(dict)
    team = defaultdict(lambda: [0.0] * len(T))
    rushers = defaultdict(dict)   # non-dropback rushes by anyone, filtered to QBs at the end
    for row in reader:
        if g(row, "season_type") != "REG" or g(row, "two_point_attempt") == "1" or g(row, "play_type") == "no_play":
            continue
        pos, wk = g(row, "posteam"), g(row, "week")
        if not pos:
            continue
        key = f"{wk}|{pos}"
        yl = num(g(row, "yardline_100"), 50)
        yards = num(g(row, "yards_gained"))
        secs = num(g(row, "game_seconds_remaining"), 0)
        diff = num(g(row, "score_differential"), 0)
        tv = team[key]
        drop = g(row, "qb_dropback") == "1" and g(row, "qb_spike") != "1"
        rush = g(row, "rush_attempt") == "1"
        if drop or rush or g(row, "pass_attempt") == "1":
            tv[IT["plays"]] += 1
        if rush:
            tv[IT["rush"]] += 1
            tv[IT["rz_rush"]] += yl <= 20
            if yl <= 5:
                tv[IT["gl_rush"]] += 1
                tv[IT["gl_td"]] += g(row, "rush_touchdown") == "1"
        if drop:
            who = next((v for v in (g(row, "passer_id"), g(row, "passer_player_id"), g(row, "rusher_player_id"))
                        if v and v != "NA"), None)
            if not who:
                continue
            v = qb[key].setdefault(who, [0.0] * len(V))
            _touch(v, secs)
            v[IV["db"]] += 1
            if g(row, "qb_scramble") == "1" and g(row, "sack") != "1":
                v[IV["scr"]] += 1
                v[IV["scr_yds"]] += yards
                td = g(row, "rush_touchdown") == "1"
                v[IV["scr_td"]] += td
                v[IV["r40"]] += yards >= 40
                v[IV["rtd40"]] += td and yards >= 40
                v[IV["rtd50"]] += td and yards >= 50
                v[IV["rz"]] += yl <= 20
                if yl <= 5:
                    v[IV["gl"]] += 1; v[IV["gl_td"]] += td; tv[IT["qb_gl"]] += 1
        elif rush:
            who = g(row, "rusher_player_id")
            if not who or who == "NA":
                continue
            v = rushers[key].setdefault(who, [0.0] * len(V))
            _touch(v, secs)
            if g(row, "qb_kneel") == "1":
                v[IV["kneel"]] += 1
                v[IV["kneel_yds"]] += yards
                continue
            td = g(row, "rush_touchdown") == "1"
            v[IV["run"]] += 1
            v[IV["run_yds"]] += yards
            v[IV["run_td"]] += td
            v[IV["r40"]] += yards >= 40
            v[IV["rtd40"]] += td and yards >= 40
            v[IV["rtd50"]] += td and yards >= 50
            v[IV["rz"]] += yl <= 20
            v[IV["short"]] += num(g(row, "ydstogo"), 10) <= 2
            v[IV["lead_run"]] += diff >= 8
            v[IV["trail_run"]] += diff <= -8
            if yl <= 5:
                v[IV["gl"]] += 1; v[IV["gl_td"]] += td
    qbs = {q for m in qb.values() for q in m}
    for key, m in rushers.items():
        for q, rv in m.items():
            if q not in qbs:
                continue
            v = qb[key].setdefault(q, [0.0] * len(V))
            if v[IV["plays"]] == 0:
                v[IV["first_s"]], v[IV["last_s"]] = rv[IV["first_s"]], rv[IV["last_s"]]
            else:
                v[IV["first_s"]] = max(v[IV["first_s"]], rv[IV["first_s"]])
                v[IV["last_s"]] = min(v[IV["last_s"]], rv[IV["last_s"]])
            for i, k in enumerate(V):
                if k not in ("db", "first_s", "last_s"):
                    v[i] += rv[i]
            team[key][IT["qb_gl"]] += rv[IV["gl"]]
    return {"qb": {k: dict(m) for k, m in qb.items()}, "team": dict(team)}


def _touch(v, secs):
    """Plays he took part in and the first / last game second (3600 = kickoff) he was on the field."""
    if v[IV["plays"]] == 0:
        v[IV["first_s"]] = v[IV["last_s"]] = secs
    else:
        v[IV["first_s"]] = max(v[IV["first_s"]], secs)
        v[IV["last_s"]] = min(v[IV["last_s"]], secs)
    v[IV["plays"]] += 1


# ---------------------------------------------------------------------------
# The model
# ---------------------------------------------------------------------------
def _w(gs: int, s: int) -> float:
    back = s - gs
    return SEASON_WEIGHT[back] if 0 <= back < len(SEASON_WEIGHT) else 0.0


RUSH_KEYS = ("rush_yd", "rush_td", "rush_40p", "rush_td_40p", "rush_td_50p")


class RushModel:
    """pbp: {season: aggregate()}; schedule: nflverse games; starter(team, s, w) -> gsis."""

    def __init__(self, pbp: dict, schedule: list[dict], scoring: dict, starter=None):
        self.sc, self.starter = scoring, starter
        self.qb = defaultdict(list)       # gsis -> [(s, w, team, V)] sorted
        self.team = defaultdict(list)     # team -> [(s, w, T)] sorted
        for s, agg in pbp.items():
            for key, m in agg["qb"].items():
                wk, t = key.split("|")
                for q, v in m.items():
                    self.qb[q].append((s, int(wk), t, v))
            for key, v in agg["team"].items():
                wk, t = key.split("|")
                self.team[t].append((s, int(wk), v))
        for v in self.qb.values():
            v.sort(key=lambda x: (x[0], x[1]))
        for v in self.team.values():
            v.sort(key=lambda x: (x[0], x[1]))
        self.games = {}
        for g in schedule:
            s, w = int(g["season"]), int(g["week"])
            sp, tot = num(g.get("spread_line"), None), num(g.get("total_line"), None)
            self.games[(s, w, g["home_team"])] = (g["away_team"], sp, tot)
            self.games[(s, w, g["away_team"])] = (g["home_team"], None if sp is None else -sp, tot)
        self._prior, self._cal = {}, {}

    @staticmethod
    def _before(x, s, w):
        return (x[0] < s or x[0] == s and x[1] < w) and x[0] >= s - 2

    def history(self, q, s, w):
        """His games before (s, w) where he played QB (10+ dropbacks or 3+ designed runs)."""
        return [x for x in self.qb.get(q, []) if self._before(x, s, w)
                and (x[3][IV["db"]] >= 10 or x[3][IV["run"]] >= 3)][::-1][:QB_GAMES]

    def priors(self, s, w):
        key = (s, w)
        if key in self._prior:
            return self._prior[key]
        lg, lo = [0.0] * len(V), [0.0] * len(V)
        lg_n = lo_n = 0.0
        for q, games in self.qb.items():
            run = 0.0
            for gs, gw, _, v in games:
                if gs < s - 2 or gs > s or gs == s and gw >= w:
                    run += v[IV["db"]]
                    continue
                if v[IV["db"]] >= 10 and gs >= s - 1:
                    lg = [a + b for a, b in zip(lg, v)]; lg_n += 1
                    if run < PRIOR_DB:
                        lo = [a + b for a, b in zip(lo, v)]; lo_n += 1
                run += v[IV["db"]]
        if lo_n < 20:
            lo, lo_n = lg, lg_n
        tm, tm_n = [0.0] * len(T), 0.0
        for t, games in self.team.items():
            for gs, gw, v in games:
                if gs == s - 1 or gs == s and gw < w:
                    tm = [a + b for a, b in zip(tm, v)]; tm_n += 1
        imp = [((tot or 44) / 2 + (sp or 0) / 2) for (gs, gw, _), (_, sp, tot) in self.games.items()
               if gs == s - 1 or gs == s and gw < w]
        out = {"lg": lg, "lg_n": max(lg_n, 1), "lo": lo, "lo_n": max(lo_n, 1), "tm": tm, "tm_n": max(tm_n, 1),
               "implied": statistics.mean(imp) if imp else 22.0,
               "kneel": self._kneel_fit(s, w)}
        self._prior[key] = out
        return out

    def _kneel_fit(self, s, w):
        """Kneel-downs a game by his team's spread: least squares on [1, max(spread, 0)],
        team-games of last season and this season's earlier weeks."""
        xs = []
        for t, games in self.team.items():
            for gs, gw, _ in games:
                if not (gs == s - 1 or gs == s and gw < w):
                    continue
                sp = self.games.get((gs, gw, t), (None, None, None))[1]
                kn = sum(v[IV["kneel"]] for q, v in self._qb_at(gs, gw, t))
                xs.append((max(sp or 0.0, 0.0), kn))
        if len(xs) < 50:
            return (1.0, 0.05)
        n = len(xs); mx = sum(x for x, _ in xs) / n; my = sum(y for _, y in xs) / n
        vx = sum((x - mx) ** 2 for x, _ in xs)
        b = sum((x - mx) * (y - my) for x, y in xs) / vx if vx else 0.0
        return (my - b * mx, b)

    def _qb_at(self, s, w, t):
        if not hasattr(self, "_by_game"):
            self._by_game = defaultdict(list)
            for q, games in self.qb.items():
                for gs, gw, tt, v in games:
                    self._by_game[(gs, gw, tt)].append((q, v))
        return self._by_game.get((s, w, t), [])

    def team_gl(self, t, s, w, pr):
        """Team rushes inside the 5 a game (last TEAM_GAMES games, shrunk to league)."""
        xs = [x for x in self.team.get(t, []) if (x[0] < s or x[0] == s and x[1] < w) and x[0] >= s - 1][::-1][:TEAM_GAMES]
        k = sum(_w(gs, s) for gs, _, _ in xs)
        tot = sum(_w(gs, s) * v[IT["gl_rush"]] for gs, _, v in xs)
        lg = pr["tm"][IT["gl_rush"]] / pr["tm_n"]
        return (tot + K_TEAM_GL * lg) / (k + K_TEAM_GL)

    def project(self, q: str, team: str, s: int, w: int, dropbacks: float | None = None, raw: bool = False) -> dict | None:
        if (s, w, team) not in self.games:
            return None
        opp, sp, tot = self.games[(s, w, team)]
        pr = self.priors(s, w)
        lo, lo_n, lg = pr["lo"], pr["lo_n"], pr["lg"]
        games = self.history(q, s, w)
        h, n = [0.0] * len(V), 0.0
        for gs, _, _, v in games:
            k = _w(gs, s)
            h = [a + k * b for a, b in zip(h, v)]
            n += k
        # designed runs a game
        runs = (h[IV["run"]] + K_RUN_GAMES * lo[IV["run"]] / lo_n) / (n + K_RUN_GAMES)
        # scrambles per dropback
        ks = _DQ.get("qb_rush.K_SCR_DB", K_SCR_DB)
        scr_rate = (h[IV["scr"]] + ks * lo[IV["scr"]] / max(lo[IV["db"]], 1)) / (h[IV["db"]] + ks)
        if dropbacks is None:
            dropbacks = (h[IV["db"]] + 3 * lo[IV["db"]] / lo_n) / (n + 3)
        scr = dropbacks * scr_rate
        run_ypc = (h[IV["run_yds"]] + K_YPC * lo[IV["run_yds"]] / max(lo[IV["run"]], 1)) / (h[IV["run"]] + K_YPC)
        scr_ypc = (h[IV["scr_yds"]] + K_YPC * lo[IV["scr_yds"]] / max(lo[IV["scr"]], 1)) / (h[IV["scr"]] + K_YPC)
        ka, kb = pr["kneel"]
        kneels = max(ka + kb * max(sp or 0.0, 0.0), 0.0)
        kneel_ypc = lg[IV["kneel_yds"]] / lg[IV["kneel"]] if lg[IV["kneel"]] else -1.0
        implied = (tot or 44) / 2 + (sp or 0) / 2
        env = implied / pr["implied"] if pr["implied"] else 1.0
        carries = h[IV["run"]] + h[IV["scr"]]
        # goal-line share of team rushes inside the 5 (games he played)
        tgl = 0.0
        for gs, gw, t, _ in games:
            tv = next((v for ys, yw, v in self.team.get(t, []) if ys == gs and yw == gw), None)
            if tv:
                tgl += _w(gs, s) * tv[IT["gl_rush"]]
        lo_share = (lo[IV["gl"]] / lo_n) / max(pr["tm"][IT["gl_rush"]] / pr["tm_n"], 1e-6)
        share = (h[IV["gl"]] + K_GL_SHARE * lo_share) / (tgl + K_GL_SHARE)
        gl_rate = lg[IV["gl_td"]] / lg[IV["gl"]] if lg[IV["gl"]] else 0.4
        gl_runs = share * self.team_gl(team, s, w, pr) * env
        lo_car = max(lo[IV["run"]] + lo[IV["scr"]] - lo[IV["gl"]], 1)
        out_td_rate = ((h[IV["run_td"]] + h[IV["scr_td"]] - h[IV["gl_td"]])
                       + 50 * (lo[IV["run_td"]] + lo[IV["scr_td"]] - lo[IV["gl_td"]]) / lo_car) / \
                      (max(carries - h[IV["gl"]], 0) + 50)
        if GL_TD_SOURCE == "share":
            tds = gl_runs * gl_rate + max(runs + scr - gl_runs, 0.0) * out_td_rate * env
        else:
            tds = (h[IV["run_td"]] + h[IV["scr_td"]] + 6 * (lo[IV["run_td"]] + lo[IV["scr_td"]]) / lo_n) / (n + 6) * env
        r40 = (h[IV["r40"]] + K_40 * lo[IV["r40"]] / max(lo[IV["run"]] + lo[IV["scr"]], 1)) / (carries + K_40)
        lg_td = lg[IV["run_td"]] + lg[IV["scr_td"]]
        stat = {"designed": runs, "scrambles": scr, "kneels": kneels,
                "run_yd": runs * run_ypc, "scr_yd": scr * scr_ypc, "kneel_yd": kneels * kneel_ypc,
                "rush_td": tds, "rush_40p": (runs + scr) * r40}
        stat["rush_td_40p"] = tds * (lg[IV["rtd40"]] / lg_td if lg_td else 0.0)
        stat["rush_td_50p"] = tds * (lg[IV["rtd50"]] / lg_td if lg_td else 0.0)
        if not raw:
            cal = self.calibration(s)
            for k in ("run_yd", "scr_yd", "rush_td", "rush_40p"):
                if k in cal:
                    stat[k] = max(_apply(cal[k], stat[k], sp, tot), 0.0)
        stat["rush_yd"] = stat["run_yd"] + stat["scr_yd"] + stat["kneel_yd"]
        parts = {k: round(stat[k] * self.sc.get(k, 0.0), 3) for k in RUSH_KEYS if self.sc.get(k)}
        return {"pts": round(sum(parts.values()), 3), "stats": {k: round(v, 3) for k, v in stat.items()},
                "parts": parts, "gl_share": round(share, 3), "games": len(games)}

    # ---- calibration on earlier seasons' expected starters -------------------
    def actual(self, q, s, w, team):
        v = next((x[3] for x in self.qb.get(q, []) if x[0] == s and x[1] == w and x[2] == team), None)
        if v is None:
            return None
        return {"run_yd": v[IV["run_yds"]], "scr_yd": v[IV["scr_yds"]], "rush_td": v[IV["run_td"]] + v[IV["scr_td"]],
                "rush_40p": v[IV["r40"]], "designed": v[IV["run"]], "scrambles": v[IV["scr"]],
                "kneel_yd": v[IV["kneel_yds"]], "rush_yd": v[IV["run_yds"]] + v[IV["scr_yds"]] + v[IV["kneel_yds"]],
                "db": v[IV["db"]]}

    def calibration(self, s: int) -> dict:
        if s in self._cal:
            return self._cal[s]
        pairs = defaultdict(list)
        for gs in range(s - CAL_SEASONS, s):
            wt = SEASON_WEIGHT[min(s - gs - 1, len(SEASON_WEIGHT) - 1)]
            for (ys, yw, team) in [k for k in self.games if k[0] == gs and k[1] >= 2]:
                q = self.starter(team, ys, yw) if self.starter else None
                act = self.actual(q, ys, yw, team) if q else None
                if not act or act["db"] < 10:
                    continue
                pj = self.project(q, team, ys, yw, dropbacks=act["db"], raw=True)
                if not pj:
                    continue
                _, gsp, gtot = self.games[(ys, yw, team)]
                for k in ("run_yd", "scr_yd", "rush_td", "rush_40p"):
                    pairs[k].append((pj["stats"][k], act[k], wt, gsp or 0.0, (gtot or 44.0) - 44.0))
        from model import wls
        cal = {}
        for k, xs in pairs.items():
            if len(xs) < 100:
                continue
            if SCRIPT and k in ("run_yd", "scr_yd"):
                beta = wls([[1.0, x, sp, tt] for x, _, _, sp, tt in xs], [y for _, y, _, _, _ in xs],
                           [w for _, _, w, _, _ in xs])
                if beta and 0.0 <= beta[1] <= 2.0:
                    cal[k] = tuple(beta)
                    continue
            beta = wls([[1.0, x] for x, _, _, _, _ in xs], [y for _, y, _, _, _ in xs], [w for _, _, w, _, _ in xs])
            if beta:
                cal[k] = (beta[0], min(max(beta[1], 0.0), 2.0))
        self._cal[s] = cal
        return cal


def _apply(c, v, sp, tot):
    if len(c) > 2:
        return c[0] + c[1] * v + c[2] * (sp or 0.0) + c[3] * ((tot or 44.0) - 44.0)
    return c[0] + c[1] * v


# ---------------------------------------------------------------------------
# From the Universe (matrix.Universe)
# ---------------------------------------------------------------------------
_CACHE: dict = {}


def model_for(U) -> RushModel:
    import obj_cache   # keyed by U's identity, dropped when U is freed (a reused id never reads it)

    def make():
        import qb_context
        pbp = {}
        for s in U.raw:
            try:
                pbp[s] = pbp_games(U.f, s, U.current)
            except Exception:  # noqa: BLE001 - a missing season just has no history
                continue
        ctx = qb_context.context_for(U)
        return RushModel(pbp, U.schedule, U.scoring, starter=lambda t, s, w: ctx.expected_starter(t, s, w)[0])
    return obj_cache.get(_CACHE, U, make)


def rush_points(U, season: int, week: int, gsis: str, team: str, dropbacks: float | None = None) -> dict | None:
    """Projected rushing for one QB as his team's starter: {"pts", "stats", "parts", "gl_share", "games"}.
    stats has qb_proj's keys (rush_yd, rush_td, rush_40p, rush_td_40p, rush_td_50p) plus the parts
    (designed, scrambles, kneels and their yards). Pass qb_proj's projected dropbacks when known."""
    return model_for(U).project(gsis, team, season, week, dropbacks=dropbacks)
