"""Our own QB projection, built from components (no Sleeper input).

For the expected starter of every team in (season, week), each part of a QB's
fantasy line is projected from free, point-in-time data and scored with the
league's scoring_settings:

  dropbacks      team-volume regression fitted on every earlier team-game: the
                 team's recent dropbacks, the opponent's dropbacks allowed, the
                 spread and the total (game script: favourites throw less)
  sacks, scrambles, attempts          his rates per dropback x opponent allowed
  completions 40+, yards, TDs, INTs   his rates per attempt x opponent allowed;
                 TDs also scale with the team's implied points
  TD length      share of passing TDs of 40+ / 50+ yards (league rate)
  pick-sixes     share of interceptions returned for a TD (league rate)
  rushing        designed runs a game, scramble rate, yards per carry, rushing
                 TDs and 40+ runs a game (TDs scale with implied points)
  fumbles, 2-pt  per game
  400-yard bonus P(passing yards >= 400), normal around the projection
  backups        anyone but the expected starter: the weighted median share of a
                 full-game projection that backups who got in scored, by the starter's
                 status (most only kneel; reports/qb_passing.md)

Every rate is his own (last QB_GAMES games with 10+ dropbacks; last season at
half weight, two back at a quarter) shrunk toward the rate of QBs with little
history, and every opponent rate (last DEF_GAMES games) shrunk toward league
average. Only games before the week count.

    qb_projection(U, season, week) -> {gsis: {"pts", "team", "name", "parts": {...}}}

Play-by-play is aggregated once per season to .cache/qbproj_pbp_{season}.json.
Standard library only.
"""
from __future__ import annotations

import csv
import io
import json
import math
import statistics
import time
from collections import defaultdict

import derived_qbstat as _DQ
import status as AV
from sources import NFLVERSE, _get, num

# Tunable (selected on 2025 by scripts/qb_proj_eval.py; see reports/qb_proj.md)
QB_GAMES = 16          # his own games looked back on
DEF_GAMES = 8          # opponent games looked back on
K_ATT = 300            # shrink strength for per-attempt / per-dropback rates (attempts)
K_GAMES = 6            # shrink strength for per-game rushing rates (games)
K_DEF = 400            # shrink strength for opponent rates (dropbacks faced)
DEF_EXP = 0.5          # weight on the opponent adjustment (1 = full ratio, 0 = none)
TD_IMPLIED_EXP = 1.0   # TD rate x (implied points / league implied) ^ this
TEAM_GAMES = 6         # team / opponent games behind the volume regression
PRIOR_DB = 60          # "little history": fewer prior dropbacks than this
SEASON_WEIGHT = (1.0, 0.5, 0.25)
CAL_SEASONS = 3        # seasons behind the per-stat calibration
# QB-vs-defense options (scripts/qb_defense_eval.py tests each on 2025, confirms on 2026;
# reports/qb_defense.md). The defaults are the settings that earned their place.
ABS_EXP = 0.0          # weight on the defensive-absence multipliers (def_absences.py); 0 = off
SACK_EXP = None        # exponent on the opponent's sack factor (None = DEF_EXP)
SACK_SOURCE = "sack"   # "sack": opponent sack rate allowed; "pressure": its pressure rate (PFR)
SACK_INTER = 0.0       # extra interaction: x (1 + c log(his sack rate / lg) log(opp factor))
FAV_TERM = False       # volume regression adds max(spread - 3, 0): big favourites' extra drop-off
CAL_SCRIPT = ()        # stats whose calibration adds the spread and total (game-script rushing/passing)
CAL_SCRIPT_MULT = False  # script terms as x(1 + c spread + d (total - 44)) on the calibrated stat
# Passing options (scripts/qb_pass_eval.py tests each on 2025, confirms on 2026;
# reports/qb_passing.md). The defaults are the settings that earned their place.
YDS_IMPLIED_EXP = 0.0  # yards per attempt x (implied points / league implied) ^ this
K_RATE: dict = {}      # per-stat shrink strengths (attempts) overriding K_ATT, e.g. {"td": 600, "int": 900}
HALF_LIFE = None       # games: recency decay within his history (None = equal weight in the window)
B400_SD = (0.3, 25.0)  # sd of passing yards = a x projected yards + b, for the 400-yard bonus
EPA_EFF = 0.0          # yards and TDs per attempt x exp(EPA_EFF x (his shrunk EPA/dropback - league))
DRIFT_K = 0.0          # games: this season's level correction per stat, shrunk by this many games (0 = off)
DRIFT_STATS = ("pass_att", "pass_yd", "pass_td", "pass_int", "pass_sack")
BACKUP_STAT = "median"  # backup share of a full game: "median" (weighted median ratio; MAE) or "mean" (sum ratio)

# Per-QB game vector layout (pass side, from dropbacks)
P = ("db", "att", "cmp", "yds", "td", "td40", "td50", "int", "pick6", "sack", "scr", "scr_yds", "scr_td",
     "cmp40", "epa")
# Rushing vector (designed runs and kneels; scrambles are on the pass side)
R = ("run", "run_yds", "run_td", "r40", "rtd40", "rtd50")
D = ("db", "att", "yds", "td", "int", "sack", "scr", "epa")   # defense, per game faced


# ---------------------------------------------------------------------------
# Play-by-play aggregation
# ---------------------------------------------------------------------------
def pbp_games(f, season: int, current: int) -> dict:
    cache = f.cache_dir / f"qbproj_pbp_{season}.json"
    age = 3 * 3600 if season >= current else 60 * 86400
    if cache.exists() and time.time() - cache.stat().st_mtime < age:
        return json.loads(cache.read_text())
    body, _ = _get(f"{NFLVERSE}/pbp/play_by_play_{season}.csv")
    out = aggregate(io.StringIO(body.decode("utf-8")))
    cache.write_text(json.dumps(out, separators=(",", ":")))
    return out


def aggregate(fh) -> dict:
    """{"qb": {"wk|team": {gsis: P-vector}}, "run": {"wk|team": {gsis: R-vector}},
        "def": {"wk|defteam": D-vector}}"""
    reader = csv.reader(fh)
    head = next(reader)
    col = {k: i for i, k in enumerate(head)}

    def g(row, k):
        i = col.get(k)
        return row[i] if i is not None and i < len(row) else ""

    qb = defaultdict(dict)
    run = defaultdict(dict)
    de = defaultdict(lambda: [0.0] * len(D))
    pi = {k: i for i, k in enumerate(P)}
    ri = {k: i for i, k in enumerate(R)}
    di = {k: i for i, k in enumerate(D)}
    for row in reader:
        if g(row, "season_type") != "REG" or g(row, "two_point_attempt") == "1" or g(row, "play_type") == "no_play":
            continue   # plays wiped out by a penalty count for nothing in the box score
        team, opp, wk = g(row, "posteam"), g(row, "defteam"), g(row, "week")
        if not team:
            continue
        key, dkey = f"{wk}|{team}", f"{wk}|{opp}"
        yards = num(g(row, "yards_gained"))
        if g(row, "qb_dropback") == "1" and g(row, "qb_spike") != "1":
            who = next((v for v in (g(row, "passer_id"), g(row, "passer_player_id"), g(row, "rusher_player_id"))
                        if v and v != "NA"), None)
            if not who:
                continue
            v = qb[key].setdefault(who, [0.0] * len(P))
            d = de[dkey]
            epa = num(g(row, "qb_epa"), None)
            epa = num(g(row, "epa")) if epa is None else epa
            v[pi["db"]] += 1; d[di["db"]] += 1
            v[pi["epa"]] += epa; d[di["epa"]] += epa
            if g(row, "sack") == "1":
                v[pi["sack"]] += 1; d[di["sack"]] += 1
            elif g(row, "qb_scramble") == "1":
                v[pi["scr"]] += 1; d[di["scr"]] += 1
                v[pi["scr_yds"]] += yards
                v[pi["scr_td"]] += g(row, "rush_touchdown") == "1"
            elif g(row, "pass_attempt") == "1":
                v[pi["att"]] += 1; d[di["att"]] += 1
                if g(row, "complete_pass") == "1":
                    v[pi["cmp"]] += 1
                    v[pi["yds"]] += yards; d[di["yds"]] += yards
                    v[pi["cmp40"]] += yards >= 40
                if g(row, "pass_touchdown") == "1":
                    v[pi["td"]] += 1; d[di["td"]] += 1
                    v[pi["td40"]] += yards >= 40
                    v[pi["td50"]] += yards >= 50
                if g(row, "interception") == "1":
                    v[pi["int"]] += 1; d[di["int"]] += 1
                    v[pi["pick6"]] += g(row, "return_touchdown") == "1"
        elif g(row, "rush_attempt") == "1":   # kneels included: they are in his rushing line
            who = g(row, "rusher_player_id")
            if not who or who == "NA":
                continue
            v = run[key].setdefault(who, [0.0] * len(R))
            v[ri["run"]] += 1
            v[ri["run_yds"]] += yards
            if g(row, "rush_touchdown") == "1":
                v[ri["run_td"]] += 1
                v[ri["rtd40"]] += yards >= 40
                v[ri["rtd50"]] += yards >= 50
            v[ri["r40"]] += yards >= 40
    # Keep only quarterbacks' runs (players with a dropback that season).
    qbs = {q for m in qb.values() for q in m}
    run = {k: {q: v for q, v in m.items() if q in qbs} for k, m in run.items()}
    return {"qb": dict(qb), "run": {k: v for k, v in run.items() if v}, "def": dict(de)}


# ---------------------------------------------------------------------------
# The model
# ---------------------------------------------------------------------------
def _wmedian(pairs) -> float:
    """Weighted median of [(value, weight)]."""
    pairs = sorted(pairs)
    half, run = sum(w for _, w in pairs) / 2, 0.0
    for v, w in pairs:
        run += w
        if run >= half:
            return v
    return pairs[-1][0] if pairs else 0.0


def _w(gs: int, s: int) -> float:
    back = s - gs
    sw = _DQ.get("qb_proj.SEASON_WEIGHT", SEASON_WEIGHT)
    return sw[back] if 0 <= back < len(sw) else 0.0


class QBProjector:
    """pbp: {season: aggregate()}; stats: {season: [player_weeks rows]}; schedule: nflverse
    games; starter(team, s, w) -> gsis (qb_context.QBContext.expected_starter);
    status(gsis, s, w) -> pre-game injury report status."""

    def __init__(self, pbp: dict, stats: dict, schedule: list[dict], scoring: dict, starter=None,
                 names: dict | None = None, status=None):
        self.sc = scoring
        self.starter = starter
        self.status = status            # (gsis, s, w) -> that week's report status or None
        self.names = names or {}
        self.def_adjust = None          # (opp, s, w) -> {"sack", "scr", "yds", "td", "int": x} (def_absences)
        self.def_prs = {}               # (s, w, defense) -> pressures (PFR), for SACK_SOURCE "pressure"
        self.qb = defaultdict(list)     # gsis -> [(s, w, team, P, R)]
        self.team_db = {}               # (s, w, team) -> total dropbacks
        self.defense = defaultdict(list)  # team -> [(s, w, D)]
        for s, agg in pbp.items():
            for key, m in agg["qb"].items():
                wk, team = key.split("|")
                runs = agg["run"].get(key, {})
                self.team_db[(s, int(wk), team)] = sum(v[0] for v in m.values())
                for q, v in m.items():
                    self.qb[q].append((s, int(wk), team, v, runs.get(q, [0.0] * len(R))))
            for key, m in agg["run"].items():   # QBs who only ran or knelt in a game
                wk, team = key.split("|")
                for q, rv in m.items():
                    if q not in agg["qb"].get(key, {}):
                        self.qb[q].append((s, int(wk), team, [0.0] * len(P), rv))
            for key, v in agg["def"].items():
                wk, team = key.split("|")
                self.defense[team].append((s, int(wk), v))
        for v in self.qb.values():
            v.sort(key=lambda x: (x[0], x[1]))
        self.team_list = defaultdict(list)   # team -> [(s, w, dropbacks)] sorted
        for (gs, gw, t), v in self.team_db.items():
            self.team_list[t].append((gs, gw, v))
        for v in self.team_list.values():
            v.sort()
        for v in self.defense.values():
            v.sort(key=lambda x: (x[0], x[1]))
        self.extra = {}                 # (s, w, gsis) -> (fumbles lost, 2-pt passes, 2-pt runs)
        for s, rows in stats.items():
            for r in rows:
                if r.get("season_type", "REG") == "REG" and r["position"] == "QB":
                    self.extra[(s, int(r["week"]), r["player_id"])] = (
                        num(r.get("fumbles_lost_total")), num(r.get("passing_2pt_conversions")),
                        num(r.get("rushing_2pt_conversions")))
                    self.names.setdefault(r["player_id"], r["player_display_name"])
        self.games = {}                 # (s, w, team) -> (opp, team spread, total)
        for g in schedule:
            s, w = int(g["season"]), int(g["week"])
            sp, tot = num(g.get("spread_line"), None), num(g.get("total_line"), None)
            self.games[(s, w, g["home_team"])] = (g["away_team"], sp, tot)
            self.games[(s, w, g["away_team"])] = (g["home_team"], None if sp is None else -sp, tot)
        self._prior, self._vol, self._cal = {}, {}, {}

    # ---- history ---------------------------------------------------------
    @staticmethod
    def _before(x, s, w):
        return (x[0] < s or x[0] == s and x[1] < w) and x[0] >= s - 2

    def history(self, q: str, s: int, w: int) -> list[tuple]:
        return [x for x in self.qb.get(q, []) if self._before(x, s, w) and x[3][0] >= 10][::-1][:QB_GAMES]

    @staticmethod
    def _sums(games, s):
        """Season-weighted sums of his games (newest first), optionally decayed by recency."""
        p, r, n = [0.0] * len(P), [0.0] * len(R), 0.0
        for i, (gs, _, _, pv, rv) in enumerate(games):
            k = _w(gs, s) * (0.5 ** (i / HALF_LIFE) if HALF_LIFE else 1.0)
            p = [a + k * b for a, b in zip(p, pv)]
            r = [a + k * b for a, b in zip(r, rv)]
            n += k
        return p, r, n

    def priors(self, s: int, w: int) -> dict:
        """League and little-history QB rates, from last season and this season's earlier weeks."""
        key = (s, w)
        if key in self._prior:
            return self._prior[key]
        lg_p, lg_r, lg_n = [0.0] * len(P), [0.0] * len(R), 0.0
        lo_p, lo_r, lo_n = [0.0] * len(P), [0.0] * len(R), 0.0
        ex_lg, ex_n = [0.0, 0.0, 0.0], 0.0
        for q, games in self.qb.items():
            run = 0.0
            for gs, gw, team, pv, rv in games:
                if gs < s - 2 or gs > s or gs == s and gw >= w:
                    run += pv[0]
                    continue
                if pv[0] >= 10 and gs >= s - 1:
                    lg_p = [a + b for a, b in zip(lg_p, pv)]; lg_r = [a + b for a, b in zip(lg_r, rv)]; lg_n += 1
                    if run < PRIOR_DB:
                        lo_p = [a + b for a, b in zip(lo_p, pv)]; lo_r = [a + b for a, b in zip(lo_r, rv)]; lo_n += 1
                    e = self.extra.get((gs, gw, q))
                    if e:
                        ex_lg = [a + b for a, b in zip(ex_lg, e)]; ex_n += 1
                run += pv[0]
        de_lg, de_n = [0.0] * len(D), 0.0
        for team, games in self.defense.items():
            for gs, gw, v in games:
                if gs == s - 1 or gs == s and gw < w:
                    de_lg = [a + b for a, b in zip(de_lg, v)]; de_n += 1
        imp = [((tot or 44) / 2 + (sp or 0) / 2) for (gs, gw, _), (_, sp, tot) in self.games.items()
               if gs == s - 1 or gs == s and gw < w]
        if lo_n < 20:   # too few little-history games to learn a prior from: league average
            lo_p, lo_r, lo_n = lg_p, lg_r, lg_n
        out = {"lg_p": lg_p, "lg_r": lg_r, "lg_n": max(lg_n, 1), "lo_p": lo_p, "lo_r": lo_r, "lo_n": max(lo_n, 1),
               "ex": [x / max(ex_n, 1) for x in ex_lg], "de": de_lg, "de_n": max(de_n, 1),
               "implied": statistics.mean(imp) if imp else 22.0}
        self._prior[key] = out
        return out

    # ---- team volume ---------------------------------------------------------
    def _vol_features(self, team, s, w, lg_db, q=None):
        opp, sp, tot = self.games.get((s, w, team), (None, None, None))
        own = [x for x in self.team_list.get(team, []) if (x[0] < s or x[0] == s and x[1] < w)
               and x[0] >= s - 1][::-1][:TEAM_GAMES]
        allowed = sorted(((gs, gw, v[0]) for gs, gw, v in self.defense.get(opp, [])
                          if (gs < s or gs == s and gw < w) and gs >= s - 1), reverse=True)[:TEAM_GAMES]

        def shrunk(xs):
            k = sum(_w(gs, s) for gs, _, _ in xs)
            return (sum(_w(gs, s) * v for gs, _, v in xs) + 3 * lg_db) / (k + 3)
        mine = [(gs, gw, pv[0]) for gs, gw, _, pv, _ in self.history(q, s, w)] if q else []
        x = [1.0, shrunk(own), shrunk(allowed), sp if sp is not None else 0.0, tot if tot is not None else 44.0,
             shrunk(mine)]
        if FAV_TERM:
            x.append(max((sp or 0.0) - 3.0, 0.0))
        return x

    def volume_model(self, s: int, w: int) -> list[float]:
        """Starter dropbacks = b . [1, team recent, opponent allowed, spread, total, his own recent], fitted on
        every earlier team-game (two seasons back on), in games the starter played."""
        key = (s, w)
        if key in self._vol:
            return self._vol[key]
        from model import wls
        X, y, wt = [], [], []
        lg = self.priors(s, w)
        lg_db = lg["lg_p"][0] / lg["lg_n"]
        for (gs, gw, team), tdb in self.team_db.items():
            if not (gs >= s - 2 and (gs < s or gs == s and gw < w)) or gw < 2:
                continue
            top = max((x for x in self.qb_at(gs, gw, team)), key=lambda x: x[1], default=None)
            if not top or top[1] < 10:
                continue
            X.append(self._vol_features(team, gs, gw, lg_db, top[0])); y.append(top[1]); wt.append(_w(gs, s))
        beta = wls(X, y, wt) if len(X) > 50 else None
        self._vol[key] = beta or [lg_db] + [0.0] * (len(X[0]) - 1 if X else 5 + bool(FAV_TERM))
        return self._vol[key]

    def qb_at(self, s, w, team):
        if not hasattr(self, "_by_game"):
            self._by_game = defaultdict(list)
            for q, games in self.qb.items():
                for gs, gw, t, pv, _ in games:
                    self._by_game[(gs, gw, t)].append((q, pv[0]))
        return self._by_game.get((s, w, team), [])

    # ---- one QB ---------------------------------------------------------------
    def project(self, q: str, team: str, s: int, w: int, raw: bool = False, _nodrift: bool = False,
                as_starter: bool = False) -> dict | None:
        """as_starter: project him as his team's starter (a full game, no backup share), e.g.
        for qb_avail's start-probability mix or a QB who has just moved team."""
        if (s, w, team) not in self.games:
            return None
        opp, sp, tot = self.games[(s, w, team)]
        pr = self.priors(s, w)
        ix = {k: i for i, k in enumerate(P)}
        rx = {k: i for i, k in enumerate(R)}
        lo_p, lo_r, lo_n = pr["lo_p"], pr["lo_r"], pr["lo_n"]
        lg_p, lg_n = pr["lg_p"], pr["lg_n"]
        games = self.history(q, s, w)
        p, r, n = self._sums(games, s)

        def rate(num_k, den_k, k=K_ATT):
            """His rate num/den shrunk toward the little-history prior, k units of den."""
            k = K_RATE.get(num_k, k)
            prior = lo_p[ix[num_k]] / lo_p[ix[den_k]] if lo_p[ix[den_k]] else 0.0
            return (p[ix[num_k]] + k * prior) / (p[ix[den_k]] + k)

        def per_game(vec, prior_vec, i):
            prior = prior_vec[i] / lo_n
            kg = _DQ.get("qb_proj.K_GAMES", K_GAMES)
            return (vec[i] + kg * prior) / (n + kg)

        # Opponent: rates allowed over his last DEF_GAMES games, shrunk toward league.
        dg = sorted(((gs, gw, v) for gs, gw, v in self.defense.get(opp, [])
                     if (gs < s or gs == s and gw < w) and gs >= s - 1), reverse=True)[:DEF_GAMES]
        dv = [0.0] * len(D)
        for gs, _, v in dg:
            k = _w(gs, s)
            dv = [a + k * b for a, b in zip(dv, v)]
        de = pr["de"]
        di = {k: i for i, k in enumerate(D)}

        adj = self.def_adjust(opp, s, w) if (self.def_adjust is not None and ABS_EXP) else None

        def opp_factor(num_k, den_k, exp=None):
            lg_rate = de[di[num_k]] / de[di[den_k]] if de[di[den_k]] else 0.0
            if not lg_rate:
                return 1.0
            k = _DQ.get("qb_proj.K_DEF", K_DEF) * (de[di[den_k]] / de[di["db"]])   # same strength in this denominator's units
            mine = (dv[di[num_k]] + k * lg_rate) / (dv[di[den_k]] + k)
            f = (mine / lg_rate) ** (DEF_EXP if exp is None else exp)
            if adj:   # who is out of this defense now, against its recent games
                f *= adj.get(num_k, 1.0) ** ABS_EXP
            return f

        def sack_factor():
            e = DEF_EXP if SACK_EXP is None else SACK_EXP
            if SACK_SOURCE == "pressure" and self.def_prs:
                return self._pressure_factor(opp, s, w, e) * ((adj or {}).get("sack", 1.0) ** ABS_EXP if adj else 1.0)
            return opp_factor("sack", "db", e)

        beta = self.volume_model(s, w)
        lg_db = lg_p[0] / lg_n
        dbs = max(sum(b * x for b, x in zip(beta, self._vol_features(team, s, w, lg_db, q))), 15.0)
        implied = (tot or 44) / 2 + (sp or 0) / 2
        td_env = (implied / pr["implied"]) ** TD_IMPLIED_EXP if pr["implied"] else 1.0

        sf = sack_factor()
        sack_r = rate("sack", "db") * sf
        if SACK_INTER:
            lg_sack = lg_p[ix["sack"]] / lg_p[ix["db"]] if lg_p[ix["db"]] else 0.0
            if lg_sack > 0 and rate("sack", "db") > 0 and sf > 0:
                sack_r *= max(1 + SACK_INTER * math.log(rate("sack", "db") / lg_sack) * math.log(sf), 0.5)
        scr_r = rate("scr", "db") * opp_factor("scr", "db")
        sacks, scr = dbs * sack_r, dbs * scr_r
        att = max(dbs - sacks - scr, 0.0)
        eff = 1.0
        if EPA_EFF and lg_p[ix["db"]]:
            lg_epa = lg_p[ix["epa"]] / lg_p[ix["db"]]
            mine = (p[ix["epa"]] + K_ATT * lg_epa) / (p[ix["db"]] + K_ATT)   # EPA/dropback, shrunk to league
            eff = math.exp(EPA_EFF * (mine - lg_epa))
        yds_env = (implied / pr["implied"]) ** YDS_IMPLIED_EXP if pr["implied"] and YDS_IMPLIED_EXP else 1.0
        ypa = rate("yds", "att") * opp_factor("yds", "att") * yds_env * eff
        tdpa = rate("td", "att") * opp_factor("td", "att") * td_env * eff
        intpa = rate("int", "att") * opp_factor("int", "att")
        c40 = rate("cmp40", "att")
        yds, tds, ints = att * ypa, att * tdpa, att * intpa
        lg_td = lg_p[ix["td"]] or 1.0
        td40, td50 = tds * lg_p[ix["td40"]] / lg_td, tds * lg_p[ix["td50"]] / lg_td
        pick6 = ints * (lg_p[ix["pick6"]] / lg_p[ix["int"]] if lg_p[ix["int"]] else 0.0)
        scr_ypc = (p[ix["scr_yds"]] + 20 * (lo_p[ix["scr_yds"]] / max(lo_p[ix["scr"]], 1))) / (p[ix["scr"]] + 20)
        scr_td = scr * (p[ix["scr_td"]] + 50 * lo_p[ix["scr_td"]] / max(lo_p[ix["scr"]], 1)) / (p[ix["scr"]] + 50)
        runs = per_game(r, lo_r, rx["run"])
        run_ypc = (r[rx["run_yds"]] + 20 * (lo_r[rx["run_yds"]] / max(lo_r[rx["run"]], 1))) / (r[rx["run"]] + 20)
        run_td = per_game(r, lo_r, rx["run_td"]) * td_env
        r40 = per_game(r, lo_r, rx["r40"])
        rtd40 = run_td * (lo_r[rx["rtd40"]] / lo_r[rx["run_td"]] if lo_r[rx["run_td"]] else 0.0)
        rtd50 = run_td * (lo_r[rx["rtd50"]] / lo_r[rx["run_td"]] if lo_r[rx["run_td"]] else 0.0)
        # fumbles and two-point plays: per game, shrunk toward league
        fl = p2 = r2 = 0.0
        kk = 0.0
        for gs, gw, _, _, _ in games:
            e = self.extra.get((gs, gw, q))
            if e:
                k = _w(gs, s)
                fl += k * e[0]; p2 += k * e[1]; r2 += k * e[2]; kk += k
        ex = pr["ex"]
        kg = _DQ.get("qb_proj.K_GAMES", K_GAMES)
        fum = (fl + kg * ex[0]) / (kk + kg)
        pass2 = (p2 + 2 * kg * ex[1]) / (kk + 2 * kg)
        rush2 = (r2 + 2 * kg * ex[2]) / (kk + 2 * kg)
        rush_yds = scr * scr_ypc + runs * run_ypc
        stat = {"pass_att": att, "pass_yd": yds, "pass_td": tds, "pass_int": ints, "pass_int_td": pick6,
                "pass_sack": sacks, "pass_cmp_40p": att * c40, "pass_td_40p": td40, "pass_td_50p": td50,
                "pass_2pt": pass2, "rush_yd": rush_yds, "rush_td": run_td + scr_td,
                "rush_40p": r40, "rush_td_40p": rtd40, "rush_td_50p": rtd50, "rush_2pt": rush2, "fum_lost": fum}
        if not raw:
            cal = self.calibration(s)
            stat = {k: max(self._cal_apply(cal[k], v, sp, tot), 0.0) if k in cal else v for k, v in stat.items()}
            if DRIFT_K and not _nodrift:
                dr = self.drift(s, w)
                stat = {k: v * dr.get(k, 1.0) for k, v in stat.items()}
            if self.starter and self.starter(team, s, w) not in (None, q) and not as_starter:
                # Not the expected starter: what backups who get in have scored, as a share.
                shares = cal["_backup_share"]
                share = shares.get(self._status_group(self.starter(team, s, w), s, w), shares.get("all", 0.4))
                stat = {k: v * share for k, v in stat.items()}
        # 400-yard passing bonus: normal with sd ~ 0.3 x mean (+ 25)
        sd = B400_SD[0] * stat["pass_yd"] + B400_SD[1]
        stat["bonus_pass_yd_400"] = 0.5 * math.erfc((400 - stat["pass_yd"]) / (sd * math.sqrt(2)))
        parts = {k: round(v * self.sc.get(k, 0.0), 3) for k, v in stat.items() if self.sc.get(k)}
        role = "starter" if as_starter or not self.starter or self.starter(team, s, w) in (None, q) else "backup"
        return {"pts": round(sum(parts.values()), 2), "team": team, "opp": opp, "name": self.names.get(q, q),
                "role": role,
                "dropbacks": round(dbs, 1), "games": len(games), "stats": {k: round(v, 3) for k, v in stat.items()},
                "parts": parts, "opp_factor": {**{k: round(opp_factor(a, b), 3) for k, a, b in
                                                  (("yds", "yds", "att"), ("td", "td", "att"), ("int", "int", "att"))},
                                               "sack": round(sf, 3)}}

    @staticmethod
    def _cal_apply(c, v, sp, tot):
        a, b = c[0], c[1]
        if len(c) > 4:   # script terms, multiplicative
            return (a + b * v) * max(1 + c[2] * (sp or 0.0) + c[3] * ((tot or 44.0) - 44.0), 0.5)
        if len(c) > 2:   # script terms: + c spread + d (total - 44)
            return a + b * v + c[2] * (sp or 0.0) + c[3] * ((tot or 44.0) - 44.0)
        return a + b * v

    def _pressure_factor(self, opp, s, w, e):
        """Opponent's pressure rate per dropback (last DEF_GAMES games, shrunk) vs league, ^e."""
        di = {k: i for i, k in enumerate(D)}
        dg = sorted(((gs, gw, v) for gs, gw, v in self.defense.get(opp, [])
                     if (gs < s or gs == s and gw < w) and gs >= s - 1), reverse=True)[:DEF_GAMES]
        n = d = 0.0
        for gs, gw, v in dg:
            p = self.def_prs.get((gs, gw, opp))
            if p is None:
                continue
            k = _w(gs, s)
            n += k * p; d += k * v[di["db"]]
        key = ("prs_lg", s, w)
        if key not in self._prior:
            dbs = {(gs, gw, t): v[di["db"]] for t, xs in self.defense.items() for gs, gw, v in xs
                   if gs == s - 1 or gs == s and gw < w}
            ln = sum(p for k, p in self.def_prs.items() if k in dbs)
            ld = sum(v for k, v in dbs.items() if k in self.def_prs)
            self._prior[key] = ln / ld if ld else 0.0
        lg = self._prior[key]
        if not lg:
            return 1.0
        kd = _DQ.get("qb_proj.K_DEF", K_DEF)
        return (((n + kd * lg) / (d + kd)) / lg) ** e

    def _status_group(self, q, s, w) -> str:
        st = self.status(q, s, w) if self.status and q else None
        return "questionable" if AV.is_questionable(st) else "listed" if st else "none"

    # ---- calibration ---------------------------------------------------------
    def actual_line(self, q: str, s: int, w: int, team: str) -> dict | None:
        """His box-score line for one played game, from play-by-play (and weekly stats)."""
        g = next((x for x in self.qb.get(q, []) if x[0] == s and x[1] == w and x[2] == team), None)
        if not g:
            return None
        pv, rv = dict(zip(P, g[3])), dict(zip(R, g[4]))
        fl, p2, r2 = self.extra.get((s, w, q), (0.0, 0.0, 0.0))
        return {"pass_att": pv["att"], "pass_yd": pv["yds"], "pass_td": pv["td"], "pass_int": pv["int"],
                "pass_int_td": pv["pick6"], "pass_sack": pv["sack"], "pass_cmp_40p": pv["cmp40"],
                "pass_td_40p": pv["td40"], "pass_td_50p": pv["td50"], "pass_2pt": p2,
                "rush_yd": pv["scr_yds"] + rv["run_yds"], "rush_td": pv["scr_td"] + rv["run_td"],
                "rush_40p": rv["r40"], "rush_td_40p": rv["rtd40"], "rush_td_50p": rv["rtd50"], "rush_2pt": r2,
                "fum_lost": fl}

    def calibration(self, s: int) -> dict:
        """Per stat, actual = a + b * raw projection, fitted on the expected starters' games
        (he played) of the CAL_SEASONS seasons before s, recent seasons weighted more.
        Fixes the biases of the raw component model (e.g. shrinking starters toward a
        backup-level prior) without touching this season."""
        if s in self._cal:
            return self._cal[s]
        cs = _DQ.get("qb_proj.CAL_SEASONS", CAL_SEASONS)
        sw = _DQ.get("qb_proj.SEASON_WEIGHT", SEASON_WEIGHT)
        pairs = defaultdict(list)
        for gs in range(s - cs, s):
            wt = sw[min(s - gs - 1, len(sw) - 1)]
            for (ys, yw, team) in [k for k in self.games if k[0] == gs and k[1] >= 2]:
                q = self.starter(team, ys, yw) if self.starter else None
                act = self.actual_line(q, ys, yw, team) if q else None
                if not act:
                    continue
                pj = self.project(q, team, ys, yw, raw=True)
                if not pj:
                    continue
                _, gsp, gtot = self.games[(ys, yw, team)]
                for k, v in pj["stats"].items():
                    if k in act:
                        pairs[k].append((v, act[k], wt, gsp or 0.0, (gtot or 44.0) - 44.0))
        # Backups who got into the game: what share of a full-game projection they scored,
        # by the expected starter's injury status (a questionable starter sits more often).
        num_, den, ratios = defaultdict(float), defaultdict(float), defaultdict(list)
        for gs in range(s - cs, s):
            wt = sw[min(s - gs - 1, len(sw) - 1)]
            for (ys, yw, team) in [k for k in self.games if k[0] == gs and k[1] >= 2]:
                st = self.starter(team, ys, yw) if self.starter else None
                for q, db in self.qb_at(ys, yw, team):
                    if q == st:   # every backup who got on the field, kneel-downs included
                        continue
                    pj, act = self.project(q, team, ys, yw, raw=True), self.actual_line(q, ys, yw, team)
                    if pj and act and pj["pts"] > 0:
                        for grp in ("all", self._status_group(st, ys, yw)):
                            num_[grp] += wt * sum(v * self.sc.get(k, 0.0) for k, v in act.items())
                            ratios[grp].append((sum(v * self.sc.get(k, 0.0) for k, v in act.items()) / pj["pts"],
                                                wt * pj["pts"]))
                            den[grp] += wt * pj["pts"]
        overall = num_["all"] / den["all"] if den["all"] else 0.4
        cal = {"_backup_share": {g: (num_[g] + 30 * overall) / (den[g] + 30) for g in den}}
        if BACKUP_STAT == "median":   # the share that minimises absolute error (weighted median ratio)
            med = {g: _wmedian(v) for g, v in ratios.items() if len(v) >= 30}
            cal["_backup_share"] = {g: med.get(g, med.get("all", overall)) for g in den}
        for k, xs in pairs.items():
            sw = sum(x[2] for x in xs)
            if len(xs) < 100 or not sw:
                continue
            mx = sum(w * x for x, _, w, _, _ in xs) / sw
            my = sum(w * y for _, y, w, _, _ in xs) / sw
            vx = sum(w * (x - mx) ** 2 for x, _, w, _, _ in xs)
            b = sum(w * (x - mx) * (y - my) for x, y, w, _, _ in xs) / vx if vx > 1e-9 else 0.0
            b = min(max(b, 0.0), 2.0)
            cal[k] = (my - b * mx, b)
            if k in CAL_SCRIPT:
                from model import wls
                if CAL_SCRIPT_MULT:
                    # actual / (a + b raw) = 1 + c spread + d (total - 44), weighted by the fitted value
                    a0, b0 = cal[k]
                    fit = [(max(a0 + b0 * x, 1e-6), y, w, sp, tt) for x, y, w, sp, tt in xs]
                    beta = wls([[sp, tt] for _, _, _, sp, tt in fit], [y / f - 1.0 for f, y, _, _, _ in fit],
                               [w * f for f, _, w, _, _ in fit])
                    if beta:
                        cal[k] = (a0, b0, beta[0], beta[1], "mult")
                else:
                    beta = wls([[1.0, x, sp, tt] for x, _, _, sp, tt in xs], [y for _, y, _, _, _ in xs],
                               [w for _, _, w, _, _ in xs])
                    if beta and 0.0 <= beta[1] <= 2.0:
                        cal[k] = tuple(beta)
        self._cal[s] = cal
        return cal

    def drift(self, s: int, w: int) -> dict:
        """This season's level: per stat, (actual + K x mean) / (projected + K x mean) over the
        expected starters' earlier games this season (calibrated projections), K = DRIFT_K games.
        Catches a league-wide shift (e.g. more passing yards) the previous seasons' calibration
        can't see. Only weeks before w."""
        key = ("drift", s, w, DRIFT_K)
        if key in self._prior:
            return self._prior[key]
        cache = self.__dict__.setdefault("_calproj", {})
        act_s, proj_s, n = defaultdict(float), defaultdict(float), 0
        for (gs, gw, team) in self.games:
            if gs != s or gw >= w or gw < 2 or not self.starter:
                continue
            q = self.starter(team, gs, gw)
            act = self.actual_line(q, gs, gw, team) if q else None
            if not act:
                continue
            ck = (gs, gw, team, q)
            if ck not in cache:
                pj = self.project(q, team, gs, gw, _nodrift=True)
                cache[ck] = pj["stats"] if pj else None
            st = cache[ck]
            if not st:
                continue
            n += 1
            for k in DRIFT_STATS:
                act_s[k] += act.get(k, 0.0); proj_s[k] += st.get(k, 0.0)
        out = {}
        for k in DRIFT_STATS:
            if n and proj_s[k] > 0:
                m = proj_s[k] / n
                out[k] = (act_s[k] + DRIFT_K * m) / (proj_s[k] + DRIFT_K * m)
        self._prior[key] = out
        return out

    def as_of(self, s: int, w0: int, lines_ahead: int = 1) -> "QBProjector":
        """A copy that knows only games before (s, w0), for projecting later weeks as the board did at
        w0 (model.qb_ros; tested rolling origin in scripts/research_qbros.py). Lines are kept for weeks
        up to w0 + lines_ahead of season s (books post a week ahead); later weeks get neutral lines, as
        the live schedule has. The league priors and the volume fit for any later week of s are w0's
        (no data after w0 exists). Calibration uses only earlier seasons, so it is shared."""
        import copy

        def before(gs, gw):
            return gs < s or (gs == s and gw < w0)
        v = copy.copy(self)
        v.qb = defaultdict(list, {q: [x for x in xs if before(x[0], x[1])] for q, xs in self.qb.items()})
        v.team_db = {k: x for k, x in self.team_db.items() if before(k[0], k[1])}
        v.defense = defaultdict(list, {t: [x for x in xs if before(x[0], x[1])] for t, xs in self.defense.items()})
        v.team_list = defaultdict(list, {t: [x for x in xs if before(x[0], x[1])] for t, xs in self.team_list.items()})
        v.games = {k: (g if (k[0] != s or k[1] <= w0 + lines_ahead) else (g[0], None, None))
                   for k, g in self.games.items()}
        v._prior, v._vol = {}, {}
        v.__dict__.pop("_by_game", None)
        v.__dict__.pop("_calproj", None)
        v._cal = self._cal
        pr0, vol0 = v.priors(s, w0), v.volume_model(s, w0)
        for w in range(w0 + 1, 23):
            v._prior[(s, w)] = pr0
            v._vol[(s, w)] = vol0
        return v

    def week(self, s: int, w: int) -> dict[str, dict]:
        out = {}
        for (gs, gw, team) in self.games:
            if gs != s or gw != w or self.starter is None:
                continue
            q = self.starter(team, s, w)
            if q:
                pj = self.project(q, team, s, w)
                if pj:
                    out[q] = pj
        return out


# ---------------------------------------------------------------------------
# From the Universe (matrix.Universe)
# ---------------------------------------------------------------------------
def build(U) -> QBProjector:
    import qb_context
    pbp = {}
    for s in U.raw:
        try:
            pbp[s] = pbp_games(U.f, s, U.current)
        except Exception:  # noqa: BLE001 - a missing season just has no history
            continue
    ctx = qb_context.context_for(U)
    return QBProjector(pbp, {s: U.raw[s]["player_weeks"] for s in U.raw}, U.schedule, U.scoring,
                       starter=lambda t, s, w: ctx.expected_starter(t, s, w)[0], names=dict(ctx.names),
                       status=lambda q, s, w: ctx.status.get((s, w, q)))


# Components of the projection in league points: candidate separate factors for a QB design
COMPONENTS = ("qb_pass_yd_pts", "qb_pass_td_pts", "qb_turnover_pts", "qb_rush_pts")
_COMP_KEYS = {"qb_pass_yd_pts": ("pass_yd", "pass_cmp_40p", "bonus_pass_yd_400"),
              "qb_pass_td_pts": ("pass_td", "pass_td_40p", "pass_td_50p", "pass_2pt"),
              "qb_turnover_pts": ("pass_int", "pass_int_td", "pass_sack", "fum_lost"),
              "qb_rush_pts": ("rush_yd", "rush_td", "rush_40p", "rush_td_40p", "rush_td_50p", "rush_2pt")}


def component_points(pj: dict | None, recent: float | None = None) -> dict:
    """{component: league points} from a projection's parts; without one, the whole of
    `recent` goes to passing yards (so the components still add up to the fallback)."""
    if not pj:
        return {c: (recent or 0.0) if c == "qb_pass_yd_pts" else 0.0 for c in COMPONENTS}
    parts = pj.get("parts") or {}
    return {c: round(sum(parts.get(k, 0.0) for k in ks), 3) for c, ks in _COMP_KEYS.items()}


def own_value(row: dict, design_value: float | None) -> float | None:
    """Hook for the matrix's QB designs on our own projection ("own", "own_split"): the
    expected starter (qb_start = 1) keeps the design's value; anyone else gets qb_own as is
    (his backup share of a full game), because the ridge, fitted mostly on starters, can't
    take a backup's line down to the near-zero game most backups who get in actually have.
    scripts/qb_pass_eval.py: +1.4% of error pooled over 2021-2026 (4.3 SE, every season)."""
    if row.get("pos") != "QB" or row.get("qb_start", 1.0) != 0.0 or row.get("qb_own") is None:
        return design_value
    return max(float(row["qb_own"]), 0.0)


_CACHE: dict = {}


def projector_for(U) -> QBProjector:
    import obj_cache   # keyed by U's identity, dropped when U is freed (a reused id never reads it)
    return obj_cache.get(_CACHE, U, lambda: build(U))


def qb_value(U, season: int, week: int, gsis: str, team: str, as_starter: bool = False) -> dict | None:
    """Our projection for any QB on a team (a backup gets the share of a full game that
    backups who got into games have scored): the decision matrix's "qb_own" factor.
    as_starter: a full game as his team's starter (qb_avail's "qb_av" mix)."""
    return projector_for(U).project(gsis, team, season, week, as_starter=as_starter)


def qb_projection(U, season: int, week: int) -> dict[str, dict]:
    """Our own projection for every expected starting QB in (season, week), keyed by gsis."""
    return projector_for(U).week(season, week)
