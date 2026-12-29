"""How good is a quarterback, for the players he throws to? (standard library only)

Everything is point-in-time: a QB's goodness for (season, week) uses only games
played before that week (this season and earlier ones).

Candidate measures, each a rate shrunk toward a prior (`METRICS`):
  epa     EPA per dropback                     succ   success rate per dropback
  cpoe    completion % over expected           anya   adjusted net yards per attempt
  fd      first downs (and TDs) per dropback   sack   sacks per dropback (lower is better)
  to      turnovers per dropback (lower)       air    completed air yards per attempt (deep accuracy)
  deep    completion rate on 20+ air-yard throws
  ppt     receivers' PPR points per target when he threw: what pass catchers score with him
  pdb     his passing fantasy points per dropback (league scoring)
  ptsd    team points per drive in his starts  ser    series (first-down) conversion in his starts
  plays   team offensive plays per game in his starts (drive extension)

Shrinkage: rate = (sum of weighted numerators + k x prior) / (sum of weighted
denominators + k), with earlier seasons down-weighted (SEASON_DECAY per season).
The prior is the league rate plus an offset for QBs with little history, by
draft round (PRIOR_DEV, learned in qb_quality_eval.py): an unknown QB is
assumed to be a backup, not an average starter.

Opponent adjustment (ADJUST_OPP): each game's numerator is corrected by what
that defense allowed on its other games known before the cutoff (shrunk).

"good" (`index`) is the combined index: the receivers' expected PPR points per
target with this QB relative to the league (league = 1.0; this week's starters
average about 1.01-1.02 because backups pull the league down), predicted from
his shrunk ppt and EPA per dropback with weights fitted on earlier seasons only
(COMBO; qb_quality_eval.py). Of the 14 measures, those two predicted receivers'
next-game points per target best; drive-extension measures (plays, series
conversion, points per drive) predicted less. `vol_index` is the same for team
targets per game (display only: too weak to use).

    QBQuality(games, draft) -> .measures(g, s, w), .index(g, s, w), .percentile(...)
    quality_for(U), receiver_qb(U, s, w, team, ...) -> the board's players[].qb dict
    row_factors(...) / factors(U, s, w, row, window) -> qb_good, qb_good_delta, qb_good_pts, qb_vol_pts

Play-by-play is aggregated once per season to `.cache/qbq_pbp_{season}.json`.
"""
from __future__ import annotations

import csv
import io
import json
import time
from collections import defaultdict

import derived_qbstat as _DQ
from sources import NFLVERSE, _get, num

# Per QB per team-game (from dropbacks he made)
QF = ("db", "att", "cmp", "yds", "td", "int", "sack", "sack_yds", "epa", "succ", "fd", "cpoe", "cpoe_n",
      "air_cmp", "deep_att", "deep_cmp", "to", "rec_pts", "tgt", "pdb_pts")
# Per team-game (the whole offense)
TF = ("plays", "drives", "rz_drives", "pts", "series", "series_succ", "db", "rec_pts", "tgt")

# metric: (numerator, denominator, source "qb" | "team", higher_is_better)
# "plays" is per game: numerator plays, denominator games (1 per start).
METRICS = {
    "epa": ("epa", "db", "qb", True),
    "succ": ("succ", "db", "qb", True),
    "cpoe": ("cpoe", "cpoe_n", "qb", True),
    "anya": ("anya_num", "anya_den", "qb", True),
    "fd": ("fd", "db", "qb", True),
    "sack": ("sack", "db", "qb", False),
    "to": ("to", "db", "qb", False),
    "air": ("air_cmp", "att", "qb", True),
    "deep": ("deep_cmp", "deep_att", "qb", True),
    "ppt": ("rec_pts", "tgt", "qb", True),
    "pdb": ("pdb_pts", "db", "qb", True),
    "ptsd": ("pts", "drives", "team", True),
    "ser": ("series_succ", "series", "team", True),
    "plays": ("plays", "games", "team", True),
}
# Prior strength (in denominator units) per metric: chosen in qb_quality_eval.py on
# 2020-2025 as the k that best predicts the next game (reports/qb_quality.md).
SHRINK = {"epa": 100, "succ": 100, "cpoe": 100, "anya": 100, "fd": 100, "sack": 100, "to": 200,
          "air": 100, "deep": 25, "ppt": 100, "pdb": 100, "ptsd": 15, "ser": 30, "plays": 8}
SEASON_DECAY = 0.3        # a season back counts 0.3, two back 0.09 (0.3 beat 0.6 and 0.9 on 2021-2025)
MAX_GAMES = 40            # his last 40 games with MIN_DB+ dropbacks at most
MIN_DB = 5
START_SHARE = 0.8         # team-level measures use only games where he took 80%+ of the dropbacks
ADJUST_OPP = True
OPP_SHRINK = 400          # defense-allowed rates shrunk by this many dropbacks (team units scaled)
# Offset of the prior from the league rate, as a fraction of the league rate (ratio
# metrics) or in metric units (cpoe, epa, succ...), by draft group. Twice what QBs with
# under 150 earlier dropbacks did in 2020-2025 (qb_quality_eval.prior_table): x2 predicted
# best on 2021-2025 (x1, 1.5, 2, 3 tried), because the QBs who get few dropbacks and
# then keep playing are a selected group.
PRIOR_DEV = {
    "r1": {"ppt": -0.14, "epa": -0.08, "pdb": -0.32, "sack": 0.16},
    "r23": {"ppt": -0.10, "epa": -0.12, "pdb": -0.28, "sack": 0.20},
    "late": {"ppt": -0.16, "epa": -0.20, "pdb": -0.44, "sack": 0.18},
}
ADDITIVE = {"epa", "cpoe", "succ"}   # offsets are in metric units for these, fractions otherwise
# Combined index: receivers' points per target with him / league = intercept + sum(coef x
# (his shrunk rate - league rate)). ppt in PPR points per target, epa in EPA per dropback.
# Fitted (target-weighted ridge) on 2020-2025 starters' games (qb_quality_eval.metric_study);
# the eval refits it rolling-origin for every season it scores. Of 14 measures and 13
# combinations, ppt + epa predicted receivers' next-game points per target best.
COMBO = {"intercept": 1.0273, "ppt": 0.2860, "epa": 0.2992}
# Team targets per game with him / league: sacks (a sack is a pass that never got thrown),
# his passing points per dropback and team plays in his starts. Weak: +2.8% of squared
# error, two of six seasons worse; display only.
VOL_COMBO = {"intercept": 1.0095, "sack": -2.247, "pdb": 0.0551, "plays": 0.0164}


# ---------------------------------------------------------------------------
# Play-by-play aggregation
# ---------------------------------------------------------------------------
def _f(x) -> float:
    try:
        return float(x) if x not in ("", "NA") else 0.0
    except ValueError:
        return 0.0


def aggregate_pbp(fh, scoring: dict | None = None) -> dict:
    """{"week|team": {"opp": str, "team": [TF...], "qbs": {gsis: [name, *QF]}}} (REG only)."""
    sc = scoring or {}
    p_yd, p_td, p_int, p_sack = sc.get("pass_yd", 0.04), sc.get("pass_td", 6.0), sc.get("pass_int", -2.0), sc.get("pass_sack", -1.0)
    reader = csv.reader(fh)
    head = next(reader)
    col = {k: i for i, k in enumerate(head)}

    def g(row, k):
        i = col.get(k)
        return row[i] if i is not None and i < len(row) else ""

    out: dict = {}
    drives: dict = defaultdict(lambda: {"rz": False, "res": ""})   # (key, drive) -> ...
    series: dict = {}
    qi = {k: i + 1 for i, k in enumerate(QF)}
    for row in reader:
        if g(row, "season_type") != "REG":
            continue
        team = g(row, "posteam")
        if not team or team == "NA":
            continue
        key = f"{g(row, 'week')}|{team}"
        e = out.get(key)
        if e is None:
            e = out[key] = {"opp": g(row, "defteam"), "team": [0.0] * len(TF), "qbs": {}}
        t = e["team"]
        ptype = g(row, "play_type")
        drv = g(row, "fixed_drive")
        if drv and drv != "NA":
            d = drives[(key, drv)]
            d["res"] = g(row, "fixed_drive_result") or d["res"]
            yl = _f(g(row, "yardline_100"))
            if 0 < yl <= 20:
                d["rz"] = True
        ser = g(row, "series")
        if ser and ser != "NA" and ptype in ("pass", "run"):
            series[(key, ser)] = g(row, "series_success") == "1"
        if g(row, "two_point_attempt") == "1":
            continue
        if ptype in ("pass", "run") and g(row, "aborted_play") != "1":
            t[0] += 1
        if g(row, "qb_dropback") != "1" or g(row, "qb_spike") == "1":
            continue
        qb = next((v for v in (g(row, "passer_id"), g(row, "passer_player_id"), g(row, "rusher_player_id"))
                   if v and v != "NA"), None)
        if not qb:
            continue
        name = next((v for v in (g(row, "passer_player_name"), g(row, "rusher_player_name")) if v and v != "NA"), "")
        q = e["qbs"].get(qb)
        if q is None:
            q = e["qbs"][qb] = [name] + [0.0] * len(QF)
        sack = g(row, "sack") == "1"
        att = g(row, "pass_attempt") == "1" and not sack
        cmp_ = g(row, "complete_pass") == "1"
        yds = _f(g(row, "passing_yards")) if cmp_ else 0.0
        td = g(row, "pass_touchdown") == "1"
        intc = g(row, "interception") == "1"
        epa = g(row, "qb_epa")
        epa = _f(epa) if epa not in ("", "NA") else _f(g(row, "epa"))
        q[qi["db"]] += 1
        q[qi["epa"]] += epa
        q[qi["succ"]] += 1 if g(row, "success") == "1" else 0
        if g(row, "first_down") == "1" or g(row, "touchdown") == "1" and g(row, "fumble_lost") != "1":
            q[qi["fd"]] += 1
        if sack:
            q[qi["sack"]] += 1
            q[qi["sack_yds"]] += -_f(g(row, "yards_gained"))
        if g(row, "fumble_lost") == "1" or intc:
            q[qi["to"]] += 1
        pts = 0.0
        if att:
            q[qi["att"]] += 1
            air = _f(g(row, "air_yards"))
            if air >= 20:
                q[qi["deep_att"]] += 1
            cp = g(row, "cpoe")
            if cp not in ("", "NA"):
                q[qi["cpoe"]] += _f(cp)
                q[qi["cpoe_n"]] += 1
            rec = g(row, "receiver_player_id")
            if rec and rec != "NA":
                q[qi["tgt"]] += 1
                t[TF.index("tgt")] += 1
            if cmp_:
                q[qi["cmp"]] += 1
                q[qi["yds"]] += yds
                q[qi["air_cmp"]] += air
                if air >= 20:
                    q[qi["deep_cmp"]] += 1
                rp = 1.0 + yds / 10.0 + (6.0 if td else 0.0) + (1.0 if yds >= 40 else 0.0)
                q[qi["rec_pts"]] += rp
                t[TF.index("rec_pts")] += rp
                pts += p_yd * yds + (1.0 if yds >= 40 else 0.0)
            if td:
                q[qi["td"]] += 1
                pts += p_td
            if intc:
                q[qi["int"]] += 1
                pts += p_int
        if sack:
            pts += p_sack
        q[qi["pdb_pts"]] += pts
        t[TF.index("db")] += 1
    for (key, _), d in drives.items():
        t = out[key]["team"]
        t[TF.index("drives")] += 1
        t[TF.index("rz_drives")] += 1 if d["rz"] else 0
        t[TF.index("pts")] += 7.0 if d["res"] == "Touchdown" else 3.0 if d["res"] == "Field goal" else 0.0
    for (key, _), ok in series.items():
        t = out[key]["team"]
        t[TF.index("series")] += 1
        t[TF.index("series_succ")] += 1 if ok else 0
    for e in out.values():
        e["team"] = [round(x, 3) for x in e["team"]]
        for qb, v in e["qbs"].items():
            e["qbs"][qb] = [v[0]] + [round(x, 3) for x in v[1:]]
    return out


def pbp_games(f, season: int, current: int, scoring: dict | None = None) -> dict:
    cache = f.cache_dir / f"qbq_pbp_{season}.json"
    age = 3 * 3600 if season >= current else 60 * 86400
    if cache.exists() and time.time() - cache.stat().st_mtime < age:
        return json.loads(cache.read_text())
    body, _ = _get(f"{NFLVERSE}/pbp/play_by_play_{season}.csv")
    out = aggregate_pbp(io.StringIO(body.decode("utf-8")), scoring)
    cache.write_text(json.dumps(out, separators=(",", ":")))
    return out


def games_from_pbp(pbp_by_season: dict) -> dict:
    """{season: aggregate_pbp output} -> {(s, w, team): {"opp", "team": {..}, "qbs": {g: {..}}}}"""
    games = {}
    for s, agg in pbp_by_season.items():
        for key, e in agg.items():
            wk, team = key.split("|")
            games[(int(s), int(wk), team)] = {
                "opp": e["opp"], "team": dict(zip(TF, e["team"])),
                "qbs": {g: {"name": v[0], **dict(zip(QF, v[1:]))} for g, v in e["qbs"].items()}}
    return games


def _derive(q: dict) -> dict:
    """Derived numerators/denominators (ANY/A)."""
    q = dict(q)
    q["anya_num"] = q.get("yds", 0) + 20 * q.get("td", 0) - 45 * q.get("int", 0) - q.get("sack_yds", 0)
    q["anya_den"] = q.get("att", 0) + q.get("sack", 0)
    return q


# ---------------------------------------------------------------------------
# The model (plain data in, so tests can build it from synthetic games)
# ---------------------------------------------------------------------------
class QBQuality:
    """games: {(season, week, team): {"opp": str, "team": {TF..}, "qbs": {gsis: {QF..}}}} (played games)
    draft: {gsis: (year, round)} (optional; the prior's group)."""

    def __init__(self, games: dict, draft: dict | None = None, shrink: dict | None = None,
                 decay: float = SEASON_DECAY, adjust_opp: bool = ADJUST_OPP, prior_dev: dict | None = None,
                 combo: dict | None = None, vol_combo: dict | None = None):
        self.games = games
        self.draft = draft or {}
        self.shrink = dict(SHRINK, **(shrink or {}))
        self.decay = decay
        self.adjust_opp = adjust_opp
        self.prior_dev = PRIOR_DEV if prior_dev is None else prior_dev
        self.combo = COMBO if combo is None else combo
        self.vol_combo = VOL_COMBO if vol_combo is None else vol_combo
        self.names: dict = {}
        self.qb_games = defaultdict(list)     # g -> [(s, w, team, opp, qbdict, teamdict, share)]
        self.def_games = defaultdict(list)    # defense -> [(s, w, offense team, totals of all its QBs, teamdict)]
        for (s, w, team), e in sorted(games.items()):
            tdb = sum(v.get("db", 0) for v in e["qbs"].values()) or 1.0
            tot = defaultdict(float)
            for g, v in e["qbs"].items():
                if v.get("name"):
                    self.names[g] = v["name"]
                d = _derive(v)
                for k, x in d.items():
                    if k != "name":
                        tot[k] += x
                self.qb_games[g].append((s, w, team, e.get("opp"), d, e["team"], v.get("db", 0) / tdb))
            self.def_games[e.get("opp")].append((s, w, team, dict(tot), e["team"]))
        self._league: dict = {}
        self._defadj: dict = {}
        self._memo: dict = {}

    # -- league and defense rates, point-in-time -------------------------------
    @staticmethod
    def _before(s, w):
        return lambda x: x[0] < s or x[0] == s and x[1] < w

    def league(self, s: int, w: int) -> dict:
        """League rate of every metric over this season's earlier games and last season's."""
        key = (s, w)
        if key in self._league:
            return self._league[key]
        num_, den = defaultdict(float), defaultdict(float)
        for (gs, gw), (wn, wd) in self._week_tot().items():
            if gs == s and gw < w or gs == s - 1:
                for m in METRICS:
                    num_[m] += wn[m]
                    den[m] += wd[m]
        out = {m: (num_[m] / den[m] if den[m] else None) for m in METRICS}
        # Fallbacks with no data at all (synthetic tests): neutral constants
        defaults = {"epa": 0.0, "succ": 0.45, "cpoe": 0.0, "anya": 6.0, "fd": 0.33, "sack": 0.065, "to": 0.025,
                    "air": 5.0, "deep": 0.35, "ppt": 1.9, "pdb": 0.45, "ptsd": 2.0, "ser": 0.7, "plays": 63.0}
        out = {m: (v if v is not None else defaults[m]) for m, v in out.items()}
        self._league[key] = out
        return out

    def _week_tot(self) -> dict:
        """{(s, w): (numerators, denominators)} summed over every team-game of that week."""
        if getattr(self, "_wt", None) is None:
            wt = {}
            for (gs, gw, team), e in self.games.items():
                wn, wd = wt.setdefault((gs, gw), (defaultdict(float), defaultdict(float)))
                tdb = sum(v.get("db", 0) for v in e["qbs"].values())
                for m, (nk, dk, src, _) in METRICS.items():
                    if src == "qb":
                        for v in e["qbs"].values():
                            d = _derive(v)
                            wn[m] += d.get(nk, 0.0)
                            wd[m] += d.get(dk, 0.0)
                    elif tdb:
                        wn[m] += e["team"].get(nk, 0.0)
                        wd[m] += 1.0 if dk == "games" else e["team"].get(dk, 0.0)
            self._wt = wt
        return self._wt

    def def_allowed(self, s: int, w: int) -> dict:
        """{defense: {metric: allowed - league}} from its games before (s, w), this season and last
        (last at SEASON_DECAY), shrunk."""
        key = (s, w)
        if key in self._defadj:
            return self._defadj[key]
        lg = self.league(s, w)
        out = {}
        for dteam, gl in self.def_games.items():
            num_, den = defaultdict(float), defaultdict(float)
            for (gs, gw, _, tot, tm) in gl:
                if not (gs == s and gw < w or gs == s - 1):
                    continue
                wt = 1.0 if gs == s else self.decay
                for m, (nk, dk, src, _) in METRICS.items():
                    if src == "qb":
                        num_[m] += wt * tot.get(nk, 0.0)
                        den[m] += wt * tot.get(dk, 0.0)
                    else:
                        num_[m] += wt * tm.get(nk, 0.0)
                        den[m] += wt * (1.0 if dk == "games" else tm.get(dk, 0.0))
            adj = {}
            for m, (nk, dk, src, _) in METRICS.items():
                k = OPP_SHRINK * self.shrink[m] / max(SHRINK.get(m, 400), 1) if src == "qb" else 2 * self.shrink[m]
                adj[m] = (num_[m] + k * lg[m]) / (den[m] + k) - lg[m] if den[m] else 0.0
            out[dteam] = adj
        self._defadj[key] = out
        return out

    # -- one QB ------------------------------------------------------------------
    def group(self, g: str | None, s: int) -> str:
        d = self.draft.get(g or "")
        if not d:
            return "late"
        rnd = d[1] if isinstance(d, (tuple, list)) else d
        return "r1" if rnd == 1 else "r23" if rnd in (2, 3) else "late"

    def prior(self, g: str | None, s: int, w: int) -> dict:
        lg = self.league(s, w)
        dev = self.prior_dev.get(self.group(g, s), {})
        out = {}
        for m in METRICS:
            o = dev.get(m, 0.0)
            out[m] = lg[m] + o if m in ADDITIVE else lg[m] * (1 + o)
        return out

    def history(self, g: str | None, s: int, w: int) -> list[tuple]:
        if not g:
            return []
        b = self._before(s, w)
        return [x for x in self.qb_games.get(g, []) if b(x) and x[4].get("db", 0) >= MIN_DB][-MAX_GAMES:]

    def measures(self, g: str | None, s: int, w: int) -> dict:
        """{metric: shrunk rate} plus "db" (weighted dropbacks behind it) and "dev" (rate - league)."""
        key = (g, s, w)
        if key in self._memo:
            return self._memo[key]
        hist = self.history(g, s, w)
        pr = self.prior(g, s, w)
        lg = self.league(s, w)
        adj = self.def_allowed(s, w) if self.adjust_opp else {}
        num_, den = defaultdict(float), defaultdict(float)
        wdb = 0.0
        for (gs, gw, team, opp, q, tm, share) in hist:
            wt = self.decay ** (s - gs)
            a = adj.get(opp, {})
            wdb += wt * q.get("db", 0)
            for m, (nk, dk, src, _) in METRICS.items():
                if src == "qb":
                    d_ = q.get(dk, 0.0)
                    num_[m] += wt * (q.get(nk, 0.0) - a.get(m, 0.0) * d_)
                    den[m] += wt * d_
                elif share >= START_SHARE:
                    d_ = 1.0 if dk == "games" else tm.get(dk, 0.0)
                    num_[m] += wt * (tm.get(nk, 0.0) - a.get(m, 0.0) * d_)
                    den[m] += wt * d_
        out = {}
        for m in METRICS:
            k = self.shrink[m]
            out[m] = (num_[m] + k * pr[m]) / (den[m] + k)
        out["dev"] = {m: out[m] - lg[m] for m in METRICS}
        out["db"] = round(wdb, 1)
        self._memo[key] = out
        return out

    def _combine(self, g, s, w, combo) -> float:
        dev = self.measures(g, s, w)["dev"]
        return combo.get("intercept", 1.0) + sum(b * dev[k] for k, b in combo.items() if k != "intercept")

    def index(self, g: str | None, s: int, w: int) -> float:
        """Receivers' expected points per target with him, relative to league (1.0 = league;
        starters average about 1.02 because backups pull the league down): COMBO."""
        return self._combine(g, s, w, self.combo)

    def vol_index(self, g: str | None, s: int, w: int) -> float:
        """Team targets per game with him, relative to league (sacks avoided, plays): VOL_COMBO."""
        return self._combine(g, s, w, self.vol_combo)

    def mix(self, qbs: dict, s: int, w: int) -> float | None:
        """Weighted index of several QBs ({gsis: weight}), e.g. the QBs behind a receiver's
        recent targets, each rated as of now."""
        tot = sum(qbs.values())
        if not tot:
            return None
        return sum(v * self.index(g, s, w) for g, v in qbs.items()) / tot

    def percentile(self, g: str | None, s: int, w: int, starters: list[str]) -> int:
        """His index's percentile (0-100) among this week's expected starters."""
        mine = self.index(g, s, w)
        vals = [self.index(x, s, w) for x in starters if x]
        if not vals:
            return 50
        below = sum(1 for v in vals if v < mine) + 0.5 * sum(1 for v in vals if v == mine)
        return int(round(100 * below / len(vals)))


# ---------------------------------------------------------------------------
# Display: players[].qb
# ---------------------------------------------------------------------------
# A receiver gains this share of the QB's index gap in his own points per target. Within
# receiver-seasons with a QB change (2020-2026, each QB rated as he entered the season):
# 0.63 of full pass-through for WR+TE (slope 1.10 +/- 0.37 points per target per unit of
# index, mean 1.75); 0.89 over all receiver-seasons (reports/qb_quality.md). The lower one.
PPT_EFFECT = 0.63
# Team targets per game per unit of index (within team-season, 14.3 +/- 5.9).
TEAM_TGT_SLOPE = 14.0


def starter_average(qq: QBQuality, s: int, w: int, starters: list[str]) -> float:
    vals = [qq.index(x, s, w) for x in starters if x]
    return sum(vals) / len(vals) if vals else 1.0


def pts_effect(idx: float, avg: float, exp_targets: float, ppt: float, share: float | None = None) -> float:
    """Points a game vs an average starter: efficiency on his expected targets, plus the
    team-volume change shared out by his target share."""
    eff = exp_targets * ppt * (idx / avg - 1.0) * _DQ.get("qb_quality.PPT_EFFECT", PPT_EFFECT)
    vol = (share or 0.0) * TEAM_TGT_SLOPE * (idx - avg) * ppt
    return eff + vol


def describe(qq: QBQuality, starter: str | None, s: int, w: int, starters: list[str],
             exp_targets: float | None, ppt: float | None = None, behind: dict | None = None,
             share: float | None = None) -> dict:
    """The board's players[].qb: {"starter", "good_pct" (0-100 among this week's expected
    starters), "pts_effect" (points a game vs an average starter), "basis" (a plain sentence)}."""
    if not starter:
        return {"starter": None, "good_pct": 50, "pts_effect": 0.0,
                "basis": "No expected starting QB known, so he is treated as an average starter."}
    name = qq.names.get(starter, starter)
    idx = qq.index(starter, s, w)
    avg = starter_average(qq, s, w, starters)
    pct = max(0, min(100, qq.percentile(starter, s, w, starters)))
    lg = qq.league(s, w)
    base_ppt = ppt if ppt is not None else lg["ppt"]
    tg = exp_targets or 0.0
    eff = round(pts_effect(idx, avg, tg, base_ppt, share), 1)
    m = qq.measures(starter, s, w)
    rel = idx / avg - 1.0
    hist = ("little history, so mostly the prior for a backup" if m["db"] < 150
            else f"based on {int(m['db'])} weighted dropbacks")
    if abs(rel) < 0.005:
        how = "about the same per target as with an average starter"
    else:
        how = f"{abs(rel) * 100:.0f}% {'more' if rel > 0 else 'less'} per target than with an average starter"
    basis = (f"{name} ranks in the {_ordinal(pct)} percentile of this week's starters ({hist}). "
             f"From his receivers' points per target and his EPA per dropback, pass catchers are "
             f"expected to score {how}. On {tg:.1f} expected targets that is {eff:+.1f} pts a game.")
    if behind:
        then = qq.mix(behind, s, w)
        if then is not None and abs(idx - then) >= 0.03:
            basis += (f" His recent numbers came with a {'better' if then > idx else 'worse'} QB "
                      f"({then / avg:.2f}x average, against {idx / avg:.2f}x now).")
    return {"starter": name, "good_pct": pct, "pts_effect": eff, "basis": basis}


def _ordinal(n: int) -> str:
    suf = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suf}"


# ---------------------------------------------------------------------------
# Runtime hooks (Universe from matrix.py)
# ---------------------------------------------------------------------------
_CACHE: dict = {}


def _draft_table(f) -> dict:
    out = {}
    p = f.cache_dir / "calib_draft_picks.csv"
    if p.exists():
        with p.open(newline="") as fh:
            for r in csv.DictReader(fh):
                if r.get("position") == "QB" and r.get("gsis_id"):
                    out[r["gsis_id"]] = (int(num(r["season"])), int(num(r["round"])))
    return out


def quality_for(U) -> QBQuality:
    import obj_cache   # keyed by U's identity, dropped when U is freed (a reused id never reads it)

    def make():
        from sources import FIRST_SEASON
        pbp = {}
        for s in range(FIRST_SEASON, U.current + 1):
            try:
                pbp[s] = pbp_games(U.f, s, U.current, U.scoring)
            except Exception:  # noqa: BLE001 - a missing season just means less history
                continue
        return QBQuality(games_from_pbp(pbp), _draft_table(U.f))
    return obj_cache.get(_CACHE, U, make)


def _starters(U, s: int, w: int) -> dict:
    import qb_context
    ctx = qb_context.context_for(U)
    teams = {k[2] for k in ctx.kickoffs if k[0] == s and k[1] == w}
    return {t: ctx.expected_starter(t, s, w)[0] for t in teams}


def behind_qbs(qq: QBQuality, window: list[tuple], targets: list[float] | None = None) -> dict:
    """{gsis: weight} of the QBs in a receiver's window games [(season, week, team)]: each
    QB's share of that game's dropbacks x the receiver's targets in it (1 if unknown)."""
    out = defaultdict(float)
    for i, (s, w, t) in enumerate(window):
        e = qq.games.get((s, w, t))
        if not e:
            continue
        tdb = sum(v.get("db", 0) for v in e["qbs"].values()) or 1.0
        k = max(targets[i], 1.0) if targets else 1.0
        for g, v in e["qbs"].items():
            out[g] += k * v.get("db", 0) / tdb
    return dict(out)


def receiver_qb(U, s: int, w: int, team: str, exp_targets: float | None, ppt: float | None = None,
                window: list[tuple] | None = None, share: float | None = None) -> dict:
    """The board's players[].qb for a receiver (see describe)."""
    qq = quality_for(U)
    st = _starters(U, s, w)
    return describe(qq, st.get(team), s, w, list(st.values()), exp_targets, ppt,
                    behind_qbs(qq, window) if window else None, share)


def row_factors(qq: QBQuality, s: int, w: int, row: dict, starter: str | None, behind: dict | None,
                ppt: float | None = None) -> dict:
    """Matrix factors for one row, from plain inputs (testable):
    qb_good        the expected starter's index - 1 (a QB row: his own index - 1)
    qb_good_delta  the starter's index minus that of the QBs behind his recent numbers
    qb_good_pts    exp_targets x ppt x (now / then - 1): the usage model's efficiency change, in points
    qb_vol_pts     share x TEAM_TGT_SLOPE x delta x ppt: the team-volume change, in points
    qb_up, qb_up_pts  the same for upgrades only (a worse QB counts 0): Sleeper under-reacts to a
                   better QB but not to a worse one (reports/qb_quality.md)"""
    if row.get("pos") == "QB":
        return {"qb_good": round(qq.index(row.get("gsis"), s, w) - 1.0, 4)}
    now = qq.index(starter, s, w) if starter else 1.0
    then = qq.mix(behind, s, w) if behind else None
    then = now if then is None else then
    p = ppt if ppt is not None else qq.league(s, w)["ppt"]
    et = row.get("exp_targets") or 0.0
    eff = et * p * (now / max(then, 0.5) - 1.0)
    vol = (row.get("share") or 0.0) * TEAM_TGT_SLOPE * (now - then) * p
    top = max(behind, key=behind.get) if behind else None
    return {"qb_good": round(now - 1.0, 4), "qb_good_delta": round(now - then, 4),
            "qb_good_pts": round(eff, 3), "qb_vol_pts": round(vol, 3),
            "qb_up": round(max(now - then, 0.0), 4), "qb_up_pts": round(max(eff, 0.0) + max(vol, 0.0), 3),
            # names for the board's label (qb_upgrade_adj); not packed
            "qb_name": qq.names.get(starter, starter) if starter else None,
            "qb_behind_name": qq.names.get(top, top) if top else None}


# ---------------------------------------------------------------------------
# QB-change layer on the board's projection (like script_adj): reports/qb_upgrade.md
# ---------------------------------------------------------------------------
from pathlib import Path  # noqa: E402

UPGRADE_PARAMS = Path(__file__).resolve().parent.parent / "data" / "qb_upgrade_params.json"
_up_cache: dict | None = None


def _upgrade_params() -> dict:
    global _up_cache
    if _up_cache is None:
        try:
            _up_cache = json.loads(UPGRADE_PARAMS.read_text())
        except (OSError, ValueError):
            _up_cache = {}
    return _up_cache


def qb_upgrade_adj(pos: str, value: float | None, row: dict, params: dict | None = None,
                   force: bool = False) -> tuple[float, dict]:
    """(multiplier, detail) for the board's projection `value` of an RB/WR/TE whose expected
    starting QB differs from the QBs behind his recent numbers (row["qb_good_delta"], point-in-time).

    mult = 1 + b x delta when |delta| >= threshold, b per position and side (upgrade/downgrade),
    fitted against actual points on our own projection and shrunk toward 0 by its evidence
    (scripts/qb_upgrade_fit.py -> data/qb_upgrade_params.json), capped. A side is applied only
    where the rolling-origin test cut the bias on those rows without making all-rows MAE worse;
    force=True shows what an unapplied side would do. Returns (1.0, {}) otherwise."""
    p = params if params is not None else _upgrade_params()
    q_pos = (p.get("positions") or {}).get(pos)
    d = row.get("qb_good_delta")
    if not q_pos or value is None or d is None:
        return 1.0, {}
    t = p.get("threshold", 0.08)
    side = "up" if d >= t else "down" if d <= -t else None
    q = q_pos.get(side) if side else None
    if not q or not (q.get("apply") or force):
        return 1.0, {}
    lo, hi = p.get("cap", (0.85, 1.30))
    m = min(hi, max(lo, 1.0 + q["b"] * d))
    pct = round(100 * (m - 1.0), 1)
    who = ""
    if row.get("qb_name") and row.get("qb_behind_name") and row["qb_name"] != row["qb_behind_name"]:
        who = f": {row['qb_name']} in for {row['qb_behind_name']}"
    word = "upgrade" if side == "up" else "downgrade"
    pct_s = f"{pct:+.0f}%".replace("-", "−")
    label = f"QB {word} {pct_s}{who}" if abs(pct) >= 0.5 else f"QB {word}{who}"
    return m, {"side": side, "delta": round(d, 3), "pct": pct, "points": round(value * (m - 1.0), 2),
               "label": label, "b": q["b"], "n": q.get("n"), "z": q.get("z"), "applied": bool(q.get("apply"))}


def factors(U, s: int, w: int, row: dict, window: list[tuple] | None = None,
            targets: list[float] | None = None, ppt: float | None = None) -> dict:
    """matrix.week_rows hook: row_factors with the expected starter from qb_context and the
    QBs behind the player's role window (prof["role"]["window"] games)."""
    qq = quality_for(U)
    st = None if row.get("pos") == "QB" else _starters(U, s, w).get(row["team"])
    return row_factors(qq, s, w, row, st, behind_qbs(qq, window, targets) if window else None, ppt)
