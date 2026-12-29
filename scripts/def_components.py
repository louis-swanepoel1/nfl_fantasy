"""Component defense (DEF) projection: sacks, interceptions, fumbles, TDs and the
points-allowed tier, each from its own pre-kickoff inputs, scored with the league's
own scoring_settings (standard library only).

For a defense D facing offense O in (season, week), using only games before that week:

  sacks     Poisson, log link:  log E = b0 + b1 log(O dropbacks / league)
                + b2 log(opp QB's shrunk sack rate / league)     (follows the QB across teams)
                + b3 log(O's shrunk pressure rate allowed / league)   (the line, with this QB)
                + b4 log(D's shrunk sack rate / league) + b5 log(D's pressure rate / league)
                + b6 OL starters out + b7 D's pass rush out (def_absences) + b8 D's spread
  INT       log E = c0 + c1 log(O attempts / league) + c2 log(opp QB's shrunk INT rate / league)
                + c3 log(his bad-throw rate / league) + c4 log(D's INT rate / league) + c5 spread
  fumbles   recoveries and forced fumbles from O's fumbles lost and D's forced-fumble rate
  TDs       defensive TDs in proportion to the takeaways expected; return TDs, blocked
            kicks and safeties at their league rate
  PA, YA    the chance of each points-allowed (and yards-allowed) tier given the opponent's
            implied points, from every earlier game with a similar implied total

Rates are shrunk toward the league (pseudo-dropbacks / attempts), the QB's over his last
three seasons (each 0.5 of the next), the teams' over their last eight games (last
season at half weight). Coefficients are fitted on 2020 on with the data policy's season
weights (current 50%, last 20%, 12, 8, 5, 3, 2). Expected counts are scored with the
league's settings: E[points] = sum over stats of setting x expected count, and sum over
tiers of setting x chance.

    hist = History(pbp, team_weeks, schedule, extra, pfr_map)   # data, point-in-time views
    dc = DefComponents(hist, scoring, season, week)             # fitted on games before (season, week)
    dc.project(team, season, week, starter=gsis)                -> {"total", "counts", "points", ...}
    card(dc, team, season, week, starter=..., def_state=..., live_ol=...) -> board display block

reports/def_components.md has the findings and the rolling-origin evaluation.
"""
from __future__ import annotations

import bisect
import math
from collections import defaultdict

import def_absences as DA
import derived_kdef as DK
import status as AV
from sources import NFLVERSE, norm_name, num

OL_POS = {"T", "G", "C", "OL", "OT", "OG", "LT", "LG", "RT", "RG"}
TEAM_GAMES = 8                  # a team's games looked back on
TEAM_SEASON_W = (1.0, 0.5)      # this season, last season (team windows)
QB_SEASON_W = (1.0, 0.5, 0.25)  # this season and the two before (the QB's own rates)
OL_WINDOW = 4                   # games that define the offensive line's starters
OL_STARTERS = 5
OL_MIN_PCT = 0.5                # a starter played at least half the snaps ...
OL_MIN_GAMES = 2                # ... in at least two of the window's games
P_OFF_DEFAULT = 0.8             # missed the last game, not on this week's report: chance he misses this one
# Pseudo-counts of league-average evidence added to each rate.
K = {"qb_sack": 300.0, "qb_prs": 300.0, "qb_p2s": 120.0, "qb_int": 700.0, "qb_bad": 300.0,
     "off_sack": 300.0, "off_prs": 300.0, "off_int": 500.0, "off_fum": 6.0, "off_db": 3.0, "off_att": 3.0,
     "def_sack": 300.0, "def_prs": 300.0, "def_int": 500.0, "def_ff": 6.0, "def_fr": 6.0}


def _k(name: str) -> float:
    """A rate's pseudo-count (the derived table when scripts/derived_kdef.py is on)."""
    return DK.get("def_components.K", K)[name]


CALIBRATE = True                # final a + b x components, fitted on the same earlier games
RIDGE = 2.0                     # ridge (in pseudo-games) on every non-intercept coefficient
PA_BANDWIDTH = 2.5              # points of implied total: the kernel for the PA-tier chances
DATA_POLICY = (0.50, 0.20, 0.12, 0.08, 0.05, 0.03, 0.02)

# League setting keys that make up each component (Sleeper DEF stat lines use these keys).
PTS_TIERS = [(0, 0, "pts_allow_0"), (1, 6, "pts_allow_1_6"), (7, 13, "pts_allow_7_13"),
             (14, 20, "pts_allow_14_20"), (21, 27, "pts_allow_21_27"), (28, 34, "pts_allow_28_34"),
             (35, 999, "pts_allow_35p")]
YDS_TIERS = [(0, 99, "yds_allow_0_100"), (100, 199, "yds_allow_100_199"), (200, 299, "yds_allow_200_299"),
             (300, 349, "yds_allow_300_349"), (350, 399, "yds_allow_350_399"), (400, 449, "yds_allow_400_449"),
             (450, 499, "yds_allow_450_499"), (500, 549, "yds_allow_500_549"), (550, 9999, "yds_allow_550p")]
COMP_KEYS = {
    "sack": ("sack",),
    "int": ("int",),
    "fum_rec": ("fum_rec",),
    "ff": ("ff",),
    "def_td": ("def_td", "fum_rec_td"),
    "st": ("def_st_td", "st_td", "blk_kick", "def_st_ff", "def_st_fum_rec", "st_ff", "st_fum_rec"),
    "safe": ("safe", "def_2pt"),
    "pa": tuple(k for _, _, k in PTS_TIERS) + ("pts_allow",),
    "ya": tuple(k for _, _, k in YDS_TIERS) + ("yds_allow",),
}
COMPONENTS = tuple(COMP_KEYS)
COMP_LABELS = {"sack": "Sacks", "int": "Interceptions", "fum_rec": "Fumble recoveries", "ff": "Forced fumbles",
               "def_td": "Defensive TDs", "st": "Return TDs and blocked kicks", "safe": "Safeties",
               "pa": "Points-allowed tier", "ya": "Yards-allowed tier"}

# The fitted count models: name -> (exposure feature or None, features)
SACK_X = ("db", "qb_sack", "off_prs", "def_sack", "def_prs", "ol_out", "d_rush", "spread")
INT_X = ("att", "qb_int", "qb_bad", "def_int", "spread")
FR_X = ("off_fum", "def_fr", "def_ff", "spread")
FF_X = ("def_ff", "off_fum", "spread")


def component_points(stats: dict, scoring: dict) -> dict:
    """League points of a Sleeper DEF stat line, by component (plus "other")."""
    out = {c: 0.0 for c in COMPONENTS}
    seen = set()
    for c, keys in COMP_KEYS.items():
        for k in keys:
            if k in stats and k in scoring and isinstance(stats[k], (int, float)):
                out[c] += stats[k] * scoring[k]
                seen.add(k)
    out["other"] = sum(v * scoring[k] for k, v in stats.items()
                       if k in scoring and k not in seen and isinstance(v, (int, float)))
    return out


def _tier_key(value: float, tiers) -> str | None:
    for lo, hi, key in tiers:
        if lo <= value <= hi:
            return key
    return None


def _policy(season: int, target: int) -> float:
    back = target - season
    return DATA_POLICY[back] if 0 <= back < len(DATA_POLICY) else 0.0


def _lr(rate: float, lg: float) -> float:
    """log(rate / league), guarded."""
    return math.log(max(rate, 1e-6) / max(lg, 1e-6))


# ---------------------------------------------------------------------------
# Loading (the nflverse files Fetcher caches, read with the columns it leaves out)
# ---------------------------------------------------------------------------
OL_SNAP_KEEP = ("game_type", "week", "player", "pfr_player_id", "team", "position", "offense_pct")
OL_INJ_KEEP = ("week", "team", "gsis_id", "full_name", "position", "report_status", "practice_status",
               "report_primary_injury")
PASS_KEEP = ("game_type", "week", "team", "opponent", "pfr_player_id", "pfr_player_name", "times_sacked",
             "times_pressured", "passing_bad_throws")
DEFP_KEEP = ("game_type", "week", "team", "def_pressures", "def_sacks", "def_times_hitqb", "def_times_hurried")


def load_extra(f, season: int, current: int) -> dict:
    """{"ol_snaps", "ol_inj", "pfr_pass", "pfr_def"} for one season. Missing files give []."""
    age = 3 * 3600 if season >= current else 7 * 86400
    out = {}

    def get(key, url, keep, where):
        try:
            out[key] = f._csv(None, url, max_age=age, keep=keep, where=where)
        except Exception:  # noqa: BLE001  (each part is optional; the model falls back to league rates)
            out[key] = []
    get("ol_snaps", f"{NFLVERSE}/snap_counts/snap_counts_{season}.csv", OL_SNAP_KEEP,
        lambda r: r.get("game_type", "REG") == "REG" and r.get("position") in OL_POS)
    get("ol_inj", f"{NFLVERSE}/injuries/injuries_{season}.csv", OL_INJ_KEEP,
        lambda r: r.get("position") in OL_POS or r.get("position") == "QB")
    get("pfr_pass", f"{NFLVERSE}/pfr_advstats/advstats_week_pass_{season}.csv", PASS_KEEP,
        lambda r: r.get("game_type", "REG") == "REG")
    get("pfr_def", f"{NFLVERSE}/pfr_advstats/advstats_week_def_{season}.csv", DEFP_KEEP,
        lambda r: r.get("game_type", "REG") == "REG")
    return out


# ---------------------------------------------------------------------------
# History: every team-game, QB-game and offensive line, with point-in-time windows
# ---------------------------------------------------------------------------
class History:
    """pbp: {season: qb_proj.aggregate()}; team_weeks: {season: nflverse team rows};
    schedule: nflverse games; extra: {season: load_extra()}; pfr_map: PFR id -> gsis."""

    def __init__(self, pbp: dict, team_weeks: dict, schedule: list[dict], extra: dict | None = None,
                 pfr_map: dict | None = None):
        extra = extra or {}
        pfr_map = pfr_map or {}
        self.games = {}                    # (s, w, team) -> team's view of the game
        self.score = {}
        for g in schedule:
            if g.get("game_type", "REG") != "REG":
                continue
            s, w = int(g["season"]), int(g["week"])
            sp, tot = num(g.get("spread_line"), None), num(g.get("total_line"), None)
            hs, as_ = num(g.get("home_score"), None), num(g.get("away_score"), None)
            dome = g.get("roof") in ("dome", "closed")
            for team, opp, home in ((g["home_team"], g["away_team"], True), (g["away_team"], g["home_team"], False)):
                tsp = None if sp is None else (sp if home else -sp)
                self.games[(s, w, team)] = {"opp": opp, "home": home, "spread": tsp, "total": tot, "dome": dome,
                                            "wind": num(g.get("wind"), None), "game_id": g.get("game_id")}
                if hs is not None and as_ is not None:
                    self.score[(s, w, team)] = (hs, as_) if home else (as_, hs)
        rows = {}
        for s, tw in team_weeks.items():
            for r in tw:
                if r.get("season_type", "REG") == "REG":
                    rows[(int(s), int(r["week"]), r["team"])] = r
        # Defense outcomes and offense totals per team-game.
        self.dg, self.og = {}, {}
        for s, agg in pbp.items():
            s = int(s)
            for key, m in agg.get("qb", {}).items():
                wk, team = key.split("|")
                o = self.og.setdefault((s, int(wk), team), {"db": 0.0, "att": 0.0, "sack": 0.0, "int": 0.0,
                                                            "prs": 0.0, "prs_db": 0.0, "fum": 0.0, "bad": 0.0})
                for v in m.values():
                    o["db"] += v[0]; o["att"] += v[1]; o["int"] += v[7]; o["sack"] += v[9]
        for (s, w, team), r in rows.items():
            g = self.games.get((s, w, team))
            sc = self.score.get((s, w, team))
            if g is None or sc is None:
                continue
            opp_row = rows.get((s, w, g["opp"]))
            o = self.og.get((s, w, g["opp"]), {})
            pa = sc[1]
            if opp_row is not None:   # Sleeper's points allowed leave out the opponent's defensive/return scores
                pa -= 6 * (num(opp_row.get("def_tds")) + num(opp_row.get("special_teams_tds")))
                pa -= 2 * num(opp_row.get("def_safeties"))
            ya = (num(opp_row.get("passing_yards")) + num(opp_row.get("rushing_yards"))) if opp_row else None
            self.dg[(s, w, team)] = {
                "opp": g["opp"], "sack": num(r.get("def_sacks")), "int": num(r.get("def_interceptions")),
                "fum_rec": num(r.get("fumble_recovery_opp")), "ff": num(r.get("def_fumbles_forced")),
                "def_td": num(r.get("def_tds")), "st_td": num(r.get("special_teams_tds")),
                "safe": num(r.get("def_safeties")),
                "blk": num(r.get("def_punt_blocks")) + num(r.get("def_fg_blocks")),
                "pa": max(pa, 0.0), "ya": ya, "db": o.get("db", 0.0), "att": o.get("att", 0.0),
                "prs": 0.0, "prs_db": 0.0}
            og = self.og.setdefault((s, w, g["opp"]), {"db": 0.0, "att": 0.0, "sack": 0.0, "int": 0.0,
                                                       "prs": 0.0, "prs_db": 0.0, "fum": 0.0, "bad": 0.0})
            og["fum"] = num(r.get("fumble_recovery_opp"))   # the offense's fumbles lost = our recoveries
        # QB games (play-by-play dropbacks, sacks, attempts, INTs) + PFR pressures and bad throws.
        pfr_q = {}
        for s, ex in extra.items():
            s = int(s)
            for r in ex.get("pfr_pass", []):
                q = pfr_map.get(r.get("pfr_player_id"))
                key = (s, int(r["week"]), r["team"])
                prs, bad = num(r.get("times_pressured")), num(r.get("passing_bad_throws"))
                if q:
                    pfr_q[(key, q)] = (prs, bad)
                o = self.og.get(key)
                if o is not None:
                    o["prs"] += prs; o["bad"] += bad
            for r in ex.get("pfr_def", []):
                key = (s, int(r["week"]), r["team"])
                d = self.dg.get(key)
                if d is not None:
                    d["prs"] += num(r.get("def_pressures")) or (num(r.get("def_sacks")) + num(r.get("def_times_hitqb"))
                                                               + num(r.get("def_times_hurried")))
        for (s, w, team), o in self.og.items():
            if o["prs"] > 0:
                o["prs_db"] = o["db"]
        for (s, w, team), d in self.dg.items():
            if d["prs"] > 0:
                d["prs_db"] = d["db"]
        self.qb = defaultdict(list)        # gsis -> [(s, w, team, db, att, sack, int, prs, bad, has_pfr)]
        for s, agg in pbp.items():
            s = int(s)
            for key, m in agg.get("qb", {}).items():
                wk, team = key.split("|")
                for q, v in m.items():
                    p = pfr_q.get(((s, int(wk), team), q))
                    self.qb[q].append((s, int(wk), team, v[0], v[1], v[9], v[7],
                                       p[0] if p else 0.0, p[1] if p else 0.0, p is not None))
        self.game_qb = {}                  # (s, w, team) -> the QB with the most dropbacks
        for q, v in self.qb.items():
            v.sort()
            for x in v:
                k = (x[0], x[1], x[2])
                if k not in self.game_qb or x[3] > self.game_qb[k][1]:
                    self.game_qb[k] = (q, x[3])
        self.game_qb = {k: q for k, (q, _) in self.game_qb.items()}
        self.team_games = defaultdict(list)   # team -> sorted [(s, w)] with an outcome row
        for (s, w, team) in self.dg:
            self.team_games[team].append((s, w))
        for v in self.team_games.values():
            v.sort()
        # Offensive line: snaps and injury report (T/G/C), and QB statuses.
        self.ol_snaps = defaultdict(dict)    # (s, w, team) -> {norm name: offense pct}
        self.ol_names = {}
        self.ol_career = defaultdict(list)   # norm name -> [(s, w, team)] games he played, sorted
        self.report = defaultdict(dict)      # (s, w, team) -> {norm name: status}
        self.reported = set()                # (s, w) with a published report
        for s, ex in extra.items():
            s = int(s)
            for r in ex.get("ol_snaps", []):
                pct = num(r.get("offense_pct"))
                if pct > 0:
                    nm = norm_name(r["player"])
                    self.ol_snaps[(s, int(r["week"]), r["team"])][nm] = pct
                    self.ol_names[nm] = r["player"]
                    self.ol_career[nm].append((s, int(r["week"]), r["team"]))
            for r in ex.get("ol_inj", []):
                w = int(r["week"])
                self.reported.add((s, w))
                if r.get("report_status"):
                    self.report[(s, w, r["team"])][norm_name(r["full_name"])] = r["report_status"]
        for v in self.ol_career.values():
            v.sort()
        self._lg, self._off = {}, {}

    # ---- windows ---------------------------------------------------------------
    def team_window(self, team: str, s: int, w: int, n: int | None = None) -> list[tuple[int, int, float]]:
        """(season, week, weight) of the team's last n games (TEAM_GAMES unless given) before (s, w), newest first."""
        n = DK.get("def_components.TEAM_GAMES", TEAM_GAMES) if n is None else n
        gs = self.team_games.get(team, [])
        i = bisect.bisect_left(gs, (s, w))
        out = []
        for gs_, gw in reversed(gs[:i]):
            back = s - gs_
            if back >= len(TEAM_SEASON_W):
                break
            out.append((gs_, gw, TEAM_SEASON_W[back]))
            if len(out) == n:
                break
        return out

    def league(self, s: int, w: int) -> dict:
        """League rates over last season and this season before week w."""
        key = (s, w)
        if key not in self._lg:
            t = defaultdict(float)
            n = 0
            for (gs, gw, team), d in self.dg.items():
                if gs == s - 1 or (gs == s and gw < w):
                    n += 1
                    for k in ("sack", "int", "fum_rec", "ff", "def_td", "st_td", "safe", "blk", "db", "att", "prs", "prs_db"):
                        t[k] += d[k]
                    t["bad"] += self.og.get((gs, gw, d["opp"]), {}).get("bad", 0.0)
                    t["bad_att"] += d["att"] if self.og.get((gs, gw, d["opp"]), {}).get("prs", 0) > 0 else 0.0
            n = max(n, 1)
            lg = {"sack": t["sack"] / max(t["db"], 1) or 0.065, "int": t["int"] / max(t["att"], 1) or 0.023,
                  "prs": t["prs"] / max(t["prs_db"], 1) or 0.33, "db": t["db"] / n or 38.0,
                  "att": t["att"] / n or 34.0, "fum": t["fum_rec"] / n or 0.6, "ff": t["ff"] / n or 0.75,
                  "def_td": t["def_td"] / n or 0.15, "st_td": t["st_td"] / n or 0.04, "safe": t["safe"] / n or 0.03,
                  "blk": t["blk"] / n or 0.04, "bad": t["bad"] / max(t["bad_att"], 1) or 0.16, "games": n}
            lg["p2s"] = t["sack"] / max(t["prs"], 1) if t["prs"] else 0.2
            if not t["prs"]:
                lg["prs"] = 0.33
            if not t["bad"]:
                lg["bad"] = 0.16
            self._lg[key] = lg
        return self._lg[key]

    def offense(self, team: str, s: int, w: int, lg: dict) -> dict:
        """The offense's shrunk rates over its last games: dropbacks and attempts a game,
        sack, pressure and INT rates allowed, fumbles lost a game."""
        win = self.team_window(team, s, w)
        a = defaultdict(float)
        for gs, gw, k in win:
            o = self.og.get((gs, gw, team))
            if not o:
                continue
            a["g"] += k
            for f in ("db", "att", "sack", "int", "prs", "prs_db", "fum"):
                a[f] += k * o[f]
        return {"games": len(win),
                "db": (a["db"] + _k("off_db") * lg["db"]) / (a["g"] + _k("off_db")),
                "att": (a["att"] + _k("off_att") * lg["att"]) / (a["g"] + _k("off_att")),
                "sack": (a["sack"] + _k("off_sack") * lg["sack"]) / (a["db"] + _k("off_sack")),
                "prs": (a["prs"] + _k("off_prs") * lg["prs"]) / (a["prs_db"] + _k("off_prs")),
                "int": (a["int"] + _k("off_int") * lg["int"]) / (a["att"] + _k("off_int")),
                "fum": (a["fum"] + _k("off_fum") * lg["fum"]) / (a["g"] + _k("off_fum"))}

    def defense(self, team: str, s: int, w: int, lg: dict) -> dict:
        win = self.team_window(team, s, w)
        a = defaultdict(float)
        for gs, gw, k in win:
            d = self.dg.get((gs, gw, team))
            if not d:
                continue
            a["g"] += k
            for f in ("db", "att", "sack", "int", "prs", "prs_db", "ff", "fum_rec"):
                a[f] += k * d[f]
        return {"games": len(win),
                "sack": (a["sack"] + _k("def_sack") * lg["sack"]) / (a["db"] + _k("def_sack")),
                "prs": (a["prs"] + _k("def_prs") * lg["prs"]) / (a["prs_db"] + _k("def_prs")),
                "int": (a["int"] + _k("def_int") * lg["int"]) / (a["att"] + _k("def_int")),
                "ff": (a["ff"] + _k("def_ff") * lg["ff"]) / (a["g"] + _k("def_ff")),
                "fr": (a["fum_rec"] + _k("def_fr") * lg["fum"]) / (a["g"] + _k("def_fr")),
                "raw_sack_pg": a["sack"] / a["g"] if a["g"] else None,
                "raw_prs_rate": a["prs"] / a["prs_db"] if a["prs_db"] else None}

    def qb_rates(self, q: str | None, s: int, w: int, lg: dict) -> dict:
        """The QB's own shrunk rates over this season and the two before (each 0.5 of the
        next), whichever teams he played for."""
        a = defaultdict(float)
        for (gs, gw, team, db, att, sk, it, prs, bad, has) in self.qb.get(q or "", []):
            if not (gs < s or gs == s and gw < w):
                continue
            back = s - gs
            if back >= len(QB_SEASON_W):
                continue
            k = QB_SEASON_W[back]
            a["db"] += k * db; a["att"] += k * att; a["sack"] += k * sk; a["int"] += k * it
            if has:
                a["prs"] += k * prs; a["bad"] += k * bad; a["prs_db"] += k * db; a["bad_att"] += k * att
                a["sack_p"] += k * sk
        return {"db": a["db"], "att": a["att"],
                "sack": (a["sack"] + _k("qb_sack") * lg["sack"]) / (a["db"] + _k("qb_sack")),
                "prs": (a["prs"] + _k("qb_prs") * lg["prs"]) / (a["prs_db"] + _k("qb_prs")),
                "p2s": (a["sack_p"] + _k("qb_p2s") * lg["p2s"]) / (a["prs"] + _k("qb_p2s")),
                "int": (a["int"] + _k("qb_int") * lg["int"]) / (a["att"] + _k("qb_int")),
                "bad": (a["bad"] + _k("qb_bad") * lg["bad"]) / (a["bad_att"] + _k("qb_bad")),
                "raw_sack": a["sack"] / a["db"] if a["db"] else None,
                "raw_int": a["int"] / a["att"] if a["att"] else None}

    def last_starter(self, team: str, s: int, w: int) -> str | None:
        """The QB with the most dropbacks in the team's latest game before (s, w)."""
        win = self.team_window(team, s, w, 1)
        if not win:
            return None
        gs, gw, _ = win[0]
        return self.game_qb.get((gs, gw, team))

    # ---- offensive line ---------------------------------------------------------
    def ol_starters(self, team: str, s: int, w: int) -> list[tuple[str, float]]:
        """(norm name, average offense share) of the line's starters over the team's last
        OL_WINDOW games this season (last season's when it has none yet)."""
        win = [g for g in self.team_window(team, s, w, DK.get("def_components.OL_WINDOW", OL_WINDOW))]
        cur = [g for g in win if g[0] == s] or win
        if not cur:
            return []
        tot, cnt = defaultdict(float), defaultdict(int)
        for gs, gw, _ in cur:
            for nm, pct in self.ol_snaps.get((gs, gw, team), {}).items():
                tot[nm] += pct
                if pct >= DK.get("def_components.OL_MIN_PCT", OL_MIN_PCT):
                    cnt[nm] += 1
        need = min(OL_MIN_GAMES, len(cur))
        ranked = sorted((n for n in tot if cnt[n] >= need), key=lambda n: -tot[n])[:OL_STARTERS]
        return [(n, tot[n] / len(cur)) for n in ranked]

    def ol_moved_to(self, nm: str, team: str, s: int, w: int) -> str | None:
        """The team a lineman has played for since his last game for `team`, before (s, w)
        (traded or released and signed: snap counts, point-in-time); else None."""
        return DA.moved_since(self.ol_career.get(nm, ()), team, s, w)

    def off_report_rate(self, s: int) -> float:
        """P(an OL starter misses the game | he missed the team's last game and is not on
        this week's report), learned on seasons before s."""
        if s in self._off:
            return self._off[s]
        k = n = 0
        for team, gs in self.team_games.items():
            for i in range(1, len(gs)):
                ys, yw = gs[i]
                if ys >= s or gs[i - 1][0] != ys or (ys, yw) not in self.reported:
                    continue
                st = self.ol_starters(team, ys, yw)
                last = self.ol_snaps.get((ys, gs[i - 1][1], team), {})
                now = self.ol_snaps.get((ys, yw, team), {})
                rep = self.report.get((ys, yw, team), {})
                if not last or not now:
                    continue
                for nm, _ in st:
                    if nm not in last and nm not in rep and not (DA.GONE_IN_MODEL and self.ol_moved_to(nm, team, ys, yw)):
                        n += 1
                        k += nm not in now
        self._off[s] = (k + 10 * P_OFF_DEFAULT) / (n + 10)
        return self._off[s]

    def ol_out(self, team: str, s: int, w: int, live_status: dict | None = None) -> dict:
        """Starters out for (s, w): expected out (status.py: ruled out or Doubtful) on that week's
        report (or, for the live week before the report is out, on Sleeper), or missed the
        team's last game while off the report (with the learned chance he misses again).
        Point-in-time: only that week's pre-game report and earlier games.
        A starter who has since played for another team (snap counts) or, in the live week, whom
        Sleeper lists elsewhere or as a free agent (live_status.roster, LiveOL) is gone: listed in
        "gone", not "players", and counted in "out" per DA.GONE_IN_MODEL."""
        st = self.ol_starters(team, s, w)
        roster = getattr(live_status, "roster", None)
        rep = self.report.get((s, w, team), {})
        have_report = (s, w) in self.reported and bool(rep or live_status is None)
        win = self.team_window(team, s, w, 1)
        last = self.ol_snaps.get((win[0][0], win[0][1], team), {}) if win and win[0][0] == s else None
        p_off = None
        out, gone_list, n = [], [], 0.0
        for nm, share in st:
            status, p = None, 0.0
            if live_status is not None and not have_report:
                status = live_status.get(nm)
                p = 1.0 if AV.expected_out(status) else 0.0
            else:
                status = rep.get(nm)
                p = 1.0 if AV.expected_out(status) else 0.0
            if p == 0.0 and status is None and last is not None and last and nm not in last:
                if p_off is None:
                    p_off = self.off_report_rate(s)
                p, status = p_off, "missed last game"
            p_model = p   # what the starters-out count (a model input) uses
            teams = (roster or {}).get(nm)
            if teams:   # live week: Sleeper's player file decides for a name it knows
                gone = None if team in teams else next((t for t in teams if t), "")
            else:
                gone = self.ol_moved_to(nm, team, s, w) if last and nm not in last else None
            if gone is not None:   # traded or released: certainly not on this line
                gone_list.append({"name": self.ol_names.get(nm, nm), "status": f"now with {gone}" if gone else "released",
                                  "p_out": 1.0, "snap_share": round(share, 2)})
                if DA.GONE_IN_MODEL:
                    p_model = 1.0
            elif p > 0 or status:
                out.append({"name": self.ol_names.get(nm, nm), "status": status, "p_out": round(p, 2),
                            "snap_share": round(share, 2)})
            n += p_model
        return {"starters": len(st), "out": round(n, 3), "players": out, "gone": gone_list}


# ---------------------------------------------------------------------------
# Small solvers (no numpy)
# ---------------------------------------------------------------------------
def _solve(a: list[list[float]], b: list[float]) -> list[float] | None:
    n = len(b)
    a = [row[:] for row in a]
    b = b[:]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(a[r][c]))
        if abs(a[p][c]) < 1e-12:
            return None
        a[c], a[p], b[c], b[p] = a[p], a[c], b[p], b[c]
        for r in range(n):
            if r != c and a[r][c]:
                f = a[r][c] / a[c][c]
                a[r] = [x - f * y for x, y in zip(a[r], a[c])]
                b[r] -= f * b[c]
    return [b[i] / a[i][i] for i in range(n)]


def poisson_fit(X: list[list[float]], y: list[float], w: list[float], ridge: float = RIDGE,
                iters: int = 25) -> list[float] | None:
    """Weighted Poisson regression, log link (first column the intercept, unpenalised;
    the others ridge-penalised by `ridge` x the mean row weight). IRLS."""
    if not X:
        return None
    k = len(X[0])
    ybar = sum(wi * yi for wi, yi in zip(w, y)) / max(sum(w), 1e-12)
    beta = [math.log(max(ybar, 1e-3))] + [0.0] * (k - 1)
    lam = ridge * sum(w) / len(w)
    for _ in range(iters):
        A = [[0.0] * k for _ in range(k)]
        g = [0.0] * k
        for x, yi, wi in zip(X, y, w):
            eta = sum(b * v for b, v in zip(beta, x))
            mu = math.exp(min(eta, 30.0))
            r = wi * (yi - mu)
            wm = wi * mu
            for i in range(k):
                xi = x[i]
                if not xi:
                    continue
                g[i] += r * xi
                wx = wm * xi
                row = A[i]
                for j in range(i, k):
                    row[j] += wx * x[j]
        for i in range(k):
            for j in range(i):
                A[i][j] = A[j][i]
        for i in range(1, k):
            A[i][i] += lam
            g[i] -= lam * beta[i]
        step = _solve(A, g)
        if step is None:
            return None
        beta = [b + s for b, s in zip(beta, step)]
        if max(abs(s) for s in step) < 1e-7:
            break
    return beta


# ---------------------------------------------------------------------------
# Feature rows
# ---------------------------------------------------------------------------
def features(hist: History, team: str, s: int, w: int, starter: str | None = None,
             def_state: dict | None = None, live_ol: dict | None = None) -> dict | None:
    """Every input for (team's defense, season, week), known before kickoff. None when
    the team has no game that week."""
    g = hist.games.get((s, w, team))
    if g is None:
        return None
    opp = g["opp"]
    lg = hist.league(s, w)
    off = hist.offense(opp, s, w, lg)
    de = hist.defense(team, s, w, lg)
    q = starter or hist.last_starter(opp, s, w)
    qr = hist.qb_rates(q, s, w, lg)
    ol = hist.ol_out(opp, s, w, live_ol)
    spread = g["spread"] if g["spread"] is not None else 0.0
    total = g["total"] if g["total"] is not None else 2 * 22.0
    return {
        "team": team, "opp": opp, "season": s, "week": w, "starter": q, "lg": lg, "off": off, "def": de, "qb": qr,
        "ol": ol, "spread": spread, "total": total, "opp_implied": total / 2 - spread / 2,
        "d_rush": (def_state or {}).get("d_rush", 0.0) or 0.0,
        "x": {"db": _lr(off["db"], lg["db"]), "att": _lr(off["att"], lg["att"]),
              "qb_sack": _lr(qr["sack"], lg["sack"]), "qb_prs": _lr(qr["prs"], lg["prs"]),
              "qb_p2s": _lr(qr["p2s"], lg["p2s"]), "qb_int": _lr(qr["int"], lg["int"]),
              "qb_bad": _lr(qr["bad"], lg["bad"]), "off_sack": _lr(off["sack"], lg["sack"]),
              "off_prs": _lr(off["prs"], lg["prs"]), "off_int": _lr(off["int"], lg["int"]),
              "off_fum": _lr(off["fum"], lg["fum"]), "def_sack": _lr(de["sack"], lg["sack"]),
              "def_prs": _lr(de["prs"], lg["prs"]), "def_int": _lr(de["int"], lg["int"]),
              "def_ff": _lr(de["ff"], lg["ff"]), "def_fr": _lr(de["fr"], lg["fum"]),
              "ol_out": ol["out"], "d_rush": (def_state or {}).get("d_rush", 0.0) or 0.0,
              "spread": spread / 7.0},
    }


def outcome(hist: History, team: str, s: int, w: int) -> dict | None:
    return hist.dg.get((s, w, team))


def outcome_points(o: dict, s: dict) -> float:
    """League points of a team-game outcome (nflverse counts) with the league's settings."""
    pts = (o["sack"] * s.get("sack", 0.0) + o["int"] * s.get("int", 0.0) + o["fum_rec"] * s.get("fum_rec", 0.0)
           + o["ff"] * s.get("ff", 0.0) + o["def_td"] * s.get("def_td", 0.0)
           + o["st_td"] * s.get("def_st_td", s.get("st_td", 0.0)) + o["blk"] * s.get("blk_kick", 0.0)
           + o["safe"] * s.get("safe", 0.0))
    pts += s.get(_tier_key(o["pa"], PTS_TIERS) or "", 0.0)
    if o.get("ya") is not None:
        pts += s.get(_tier_key(o["ya"], YDS_TIERS) or "", 0.0)
    return pts


# ---------------------------------------------------------------------------
# The model
# ---------------------------------------------------------------------------
class DefComponents:
    """Fitted on every team-game before (season, week) from `rows` [(features, outcome)]
    (see training_rows), weighted by the data policy. `spec` maps each count to its
    feature names (default SACK_X / INT_X / FR_X / FF_X); pass a smaller spec to test."""

    def __init__(self, rows: list[tuple[dict, dict]], scoring: dict, season: int, week: int,
                 spec: dict | None = None, calibrate: bool = CALIBRATE):
        self.sc = scoring
        self._tier_memo = {}
        self.season, self.week = season, week
        self.spec = {"sack": SACK_X, "int": INT_X, "fum_rec": FR_X, "ff": FF_X, **(spec or {})}
        train = [(f, o) for f, o in rows if f["season"] < season or (f["season"] == season and f["week"] < week)]
        cnt = defaultdict(int)
        for f, _ in train:
            cnt[f["season"]] += 1
        wts = [_policy(f["season"], season) / cnt[f["season"]] for f, _ in train]
        keep = [(fo, wt) for fo, wt in zip(train, wts) if wt > 0]
        train, wts = [fo for fo, _ in keep], [wt for _, wt in keep]
        mw = sum(wts) / len(wts) if wts else 1.0
        wts = [x / mw for x in wts]   # mean weight 1: the ridge is in pseudo-games
        self.n = len(train)
        self.coef = {}
        for comp, names in self.spec.items():
            X = [[1.0] + [f["x"][n] for n in names] for f, _ in train]
            y = [o[comp] for _, o in train]
            self.coef[comp] = poisson_fit(X, y, wts, DK.get("def_components.RIDGE", RIDGE)) if train else None
        # TDs per expected takeaway; return TDs, blocks and safeties a game.
        take = tdn = 0.0
        rate = defaultdict(float)
        tw = sum(wts) or 1.0
        for (f, o), wt in zip(train, wts):
            take += wt * (self._count("int", f) + self._count("fum_rec", f))
            tdn += wt * o["def_td"]
            for k in ("st_td", "blk", "safe"):
                rate[k] += wt * o[k]
        self.td_per_take = tdn / take if take else 0.09
        self.rates = {k: (v / tw if train else d) for k, d, v in
                      (("st_td", 0.04, rate["st_td"]), ("blk", 0.04, rate["blk"]), ("safe", 0.03, rate["safe"]))}
        # Points- and yards-allowed tiers by the opponent's implied points (kernel).
        self.pa_rows = sorted((f["opp_implied"], o["pa"], o["ya"], wt) for (f, o), wt in zip(train, wts))
        self._imp = [r[0] for r in self.pa_rows]
        # Calibration: actual league points = a + b x the summed components (in sample,
        # weighted). Fitted separately the components are too compressed: each misses what
        # the matchup says about the others (b ~ 1.3 out of sample).
        self.cal = (0.0, 1.0)
        if calibrate and len(train) >= 50:
            from model import wls
            X = [[1.0, self._raw(f)["total"]] for f, _ in train]
            y = [outcome_points(o, scoring) for _, o in train]
            self.cal = tuple(wls(X, y, wts) or (0.0, 1.0))

    def _count(self, comp: str, f: dict) -> float:
        b = self.coef.get(comp)
        lg = f["lg"]
        base = {"sack": lg["sack"] * lg["db"], "int": lg["int"] * lg["att"], "fum_rec": lg["fum"], "ff": lg["ff"]}[comp]
        if not b:
            return base
        eta = b[0] + sum(c * f["x"][n] for c, n in zip(b[1:], self.spec[comp]))
        return math.exp(min(eta, 5.0))

    def tiers(self, implied: float) -> tuple[dict, dict]:
        """(P(points-allowed tier), P(yards-allowed tier)) for an opponent implied total
        (memoised on a quarter-point grid)."""
        key = round(implied * 4)
        if key not in self._tier_memo:
            self._tier_memo[key] = self._tiers(key / 4)
        return self._tier_memo[key]

    def _tiers(self, implied: float) -> tuple[dict, dict]:
        lo = bisect.bisect_left(self._imp, implied - 3 * PA_BANDWIDTH)
        hi = bisect.bisect_right(self._imp, implied + 3 * PA_BANDWIDTH)
        pa, ya = defaultdict(float), defaultdict(float)
        tot = ytot = 0.0
        for imp, p, y, wt in self.pa_rows[lo:hi]:
            k = wt * math.exp(-0.5 * ((imp - implied) / PA_BANDWIDTH) ** 2)
            pa[_tier_key(p, PTS_TIERS)] += k
            tot += k
            if y is not None:
                ya[_tier_key(y, YDS_TIERS)] += k
                ytot += k
        if not tot:   # no history near this total: a flat 21-27 tier
            return {"pts_allow_21_27": 1.0}, {"yds_allow_300_349": 1.0}
        return ({k: v / tot for k, v in pa.items()}, {k: v / ytot for k, v in ya.items()} if ytot else {})

    def project_features(self, f: dict) -> dict:
        out = self._raw(f)
        a, b = self.cal
        out["raw_total"] = out["total"]
        out["total"] = a + b * out["total"]
        out["calibration"] = out["total"] - out["raw_total"]
        return out

    def _raw(self, f: dict) -> dict:
        s = self.sc
        counts = {c: self._count(c, f) for c in ("sack", "int", "fum_rec", "ff")}
        counts["def_td"] = self.td_per_take * (counts["int"] + counts["fum_rec"])
        counts.update({k: v for k, v in self.rates.items()})
        pa, ya = self.tiers(f["opp_implied"])
        pts = {"sack": counts["sack"] * s.get("sack", 0.0), "int": counts["int"] * s.get("int", 0.0),
               "fum_rec": counts["fum_rec"] * s.get("fum_rec", 0.0), "ff": counts["ff"] * s.get("ff", 0.0),
               "def_td": counts["def_td"] * s.get("def_td", 0.0),
               "st": counts["st_td"] * s.get("def_st_td", s.get("st_td", 0.0)) + counts["blk"] * s.get("blk_kick", 0.0),
               "safe": counts["safe"] * s.get("safe", 0.0),
               "pa": sum(p * s.get(k, 0.0) for k, p in pa.items()),
               "ya": sum(p * s.get(k, 0.0) for k, p in ya.items())}
        return {"total": sum(pts.values()), "points": pts, "counts": counts, "pa_tiers": pa, "ya_tiers": ya}

    def project(self, hist: History, team: str, s: int, w: int, **kw) -> dict | None:
        f = features(hist, team, s, w, **kw)
        if f is None:
            return None
        out = self.project_features(f)
        out["features"] = f
        return out

    def summary(self) -> dict:
        return {"games": self.n, "coef": {c: (None if b is None else [round(x, 3) for x in b]) for c, b in self.coef.items()},
                "terms": {c: ["intercept", *names] for c, names in self.spec.items()},
                "calibration": [round(x, 3) for x in self.cal],
                "td_per_takeaway": round(self.td_per_take, 3), "rates": {k: round(v, 3) for k, v in self.rates.items()}}


def training_rows(hist: History, seasons, weeks=range(1, 19), starter=None, def_state=None) -> list[tuple[dict, dict]]:
    """[(features, outcome)] for every played team-game in `seasons` x `weeks` with a
    window to go on. starter(team, s, w) / def_state(team, s, w) are optional callables."""
    out = []
    for (s, w, team), o in sorted(hist.dg.items()):
        if s not in seasons or w not in weeks:
            continue
        g = hist.games.get((s, w, team))
        if g is None or not hist.team_window(team, s, w, 1):
            continue
        f = features(hist, team, s, w, starter=starter(g["opp"], s, w) if starter else None,
                     def_state=def_state(team, s, w) if def_state else None)
        if f is not None:
            out.append((f, o))
    return out


# ---------------------------------------------------------------------------
# Board display block (always shown; not a weight unless adopted)
# ---------------------------------------------------------------------------
def _ord(n) -> str:
    if n is None:
        return "?"
    suf = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suf}"


def _pct_rank(v: float, pool: list[float]) -> int | None:
    if not pool:
        return None
    return round(100 * sum(1 for x in pool if x < v) / len(pool))


def qb_pool(hist: History, s: int, w: int, lg: dict, n_weeks: int = 4) -> dict:
    """Shrunk sack and INT rates of every QB who started a game in the last n weeks:
    the pool a QB's percentile is read against."""
    starters = set()
    for team in list(hist.team_games):
        for gs, gw, _ in hist.team_window(team, s, w, n_weeks):
            if gs != s:
                continue
            q = hist.game_qb.get((gs, gw, team))
            if q:
                starters.add(q)
    rates = [hist.qb_rates(q, s, w, lg) for q in starters]
    return {"sack": [r["sack"] for r in rates], "int": [r["int"] for r in rates], "p2s": [r["p2s"] for r in rates],
            "prs": [r["prs"] for r in rates]}


def card(dc: DefComponents, hist: History, team: str, s: int, w: int, starter: str | None = None,
         starter_name: str | None = None, def_state: dict | None = None, live_ol: dict | None = None,
         pool: dict | None = None) -> dict | None:
    """The DEF card block: the component projection and what drives it. Never raises."""
    try:
        return _card(dc, hist, team, s, w, starter, starter_name, def_state, live_ol, pool)
    except Exception:  # noqa: BLE001 (display only)
        return None


def _card(dc, hist, team, s, w, starter, starter_name, def_state, live_ol, pool):
    p = dc.project(hist, team, s, w, starter=starter, def_state=def_state, live_ol=live_ol)
    if p is None:
        return None
    f = p["features"]
    lg, qr, off, de = f["lg"], f["qb"], f["off"], f["def"]
    pool = pool if pool is not None else qb_pool(hist, s, w, lg)
    c, pts = p["counts"], p["points"]
    out = {
        "team": team, "opp": f["opp"], "total": round(p["total"], 1),
        "components": {"sacks": round(c["sack"], 2), "int": round(c["int"], 2), "fum_rec": round(c["fum_rec"], 2),
                       "ff": round(c["ff"], 2), "def_td": round(c["def_td"], 3), "st_td": round(c["st_td"], 3),
                       "blk": round(c["blk"], 3), "safe": round(c["safe"], 3)},
        "points": {**{k: round(v, 2) for k, v in pts.items()}, "calibration": round(p.get("calibration", 0.0), 2)},
        "raw_total": round(p.get("raw_total", p["total"]), 1),
        "pa_tiers": {k: round(v, 3) for k, v in sorted(p["pa_tiers"].items(), key=lambda kv: -kv[1])},
        "opp_implied": round(f["opp_implied"], 1),
        "opp_qb": {"gsis": f["starter"], "name": starter_name or f["starter"],
                   "dropbacks": round(qr["db"]),
                   "sack_rate": round(qr["sack"], 4), "sack_pct": _pct_rank(qr["sack"], pool.get("sack")),
                   "int_rate": round(qr["int"], 4), "int_pct": _pct_rank(qr["int"], pool.get("int")),
                   "p2s": round(qr["p2s"], 3), "p2s_pct": _pct_rank(qr["p2s"], pool.get("p2s")),
                   "pressure_rate": round(qr["prs"], 3), "lg_sack": round(lg["sack"], 4), "lg_int": round(lg["int"], 4)},
        "opp_line": {"pressure_rate_allowed": round(off["prs"], 3), "lg_pressure": round(lg["prs"], 3),
                     "starters_out": f["ol"]["out"], "out": f["ol"]["players"], "ol_gone": f["ol"].get("gone", [])},
        "defense": {"pressure_rate": round(de["prs"], 3), "sack_rate": round(de["sack"], 4),
                    "int_rate": round(de["int"], 4), "key_out": [
                        {"name": x["name"], "pos": x["pos"], "status": x["status"]}
                        for x in (def_state or {}).get("out", [])[:4]],
                    "def_gone": [{"name": x["name"], "pos": x["pos"], "status": x["status"]}
                                 for x in (def_state or {}).get("gone", [])[:DA.MAX_GONE_SHOWN]],
                    "rush_out": round(f["d_rush"], 3)},
        "notes": [],
    }
    n = out["notes"]
    nm = out["opp_qb"]["name"]
    if qr["db"] < 100:
        raw = f" (raw sack rate {qr['raw_sack']:.1%})" if qr.get("raw_sack") is not None else ""
        n.append(f"{nm}: only {qr['db']:.0f} dropbacks to go on, so his rates are pulled toward the league's{raw}.")
    n.append(f"{nm} is sacked on {qr['sack']:.1%} of dropbacks (league {lg['sack']:.1%}; "
             f"{_ord(out['opp_qb']['sack_pct'])} percentile of starters) and throws an INT on {qr['int']:.1%} of "
             f"attempts (league {lg['int']:.1%}; {_ord(out['opp_qb']['int_pct'])}).")
    n.append(f"{f['opp']}'s line allows pressure on {off['prs']:.0%} of dropbacks (league {lg['prs']:.0%}); "
             f"{team} pressures on {de['prs']:.0%}.")
    if f["ol"]["players"]:
        names = ", ".join(f"{x['name']} ({x['status']})" for x in f["ol"]["players"] if x["p_out"] > 0)
        if names:
            n.append(f"{f['opp']} line starters out: {names}.")
    if f["ol"].get("gone"):
        left = ", ".join(f"{x['name']} ({x['status']})" for x in f["ol"]["gone"][:DA.MAX_GONE_SHOWN])
        n.append(f"No longer on {f['opp']}'s line: {left}.")
    n.append(f"Expected: {c['sack']:.1f} sacks, {c['int']:.2f} INTs, {c['fum_rec']:.2f} fumble recoveries; "
             f"points-allowed tier {pts['pa']:+.1f} (opponent implied {f['opp_implied']:.1f}).")
    return out


# ---------------------------------------------------------------------------
# From the Universe (matrix.Universe): the runtime entry points
# ---------------------------------------------------------------------------
_CACHE: dict = {}


def history_for(U) -> History | None:
    import obj_cache   # keyed by U's identity, dropped when U is freed (a reused id never reads it)
    if id(U) in _CACHE:
        return _CACHE[id(U)]
    try:
        import qb_proj as QP
        pbp, extra = {}, {}
        for s in sorted(U.raw):
            try:
                pbp[s] = QP.pbp_games(U.f, s, U.current)
            except Exception:  # noqa: BLE001
                continue
            extra[s] = load_extra(U.f, s, U.current)
        try:
            pfr_map = U.f.pfr_map()
        except Exception:  # noqa: BLE001
            pfr_map = {}
        h = History(pbp, {s: U.raw[s]["team_weeks"] for s in U.raw}, U.schedule, extra, pfr_map)
    except Exception:  # noqa: BLE001
        h = None
    return obj_cache.remember(_CACHE, U, h)


class LiveOL(dict):
    """{norm name: Sleeper injury status} for a team's linemen, with .roster: {norm name:
    [nflverse team, or None for a free agent]} for every lineman in Sleeper's player file
    (live week only: ol_out reads it to find starters who are gone)."""
    roster: dict | None = None


def live_ol_status(sleeper_players: dict, team: str) -> dict:
    """{norm name: Sleeper injury status} for a team's offensive linemen (live week only), as a
    LiveOL carrying the league's lineman roster. Inactive entries without a team are skipped, so
    an old namesake can't make a starter look released."""
    from sources import nflverse_team
    out = LiveOL()
    roster = defaultdict(list)
    for v in (sleeper_players or {}).values():
        if not (v.get("position") in OL_POS or set(v.get("fantasy_positions") or []) & OL_POS):
            continue
        nm = norm_name(v.get("full_name") or f"{v.get('first_name', '')} {v.get('last_name', '')}")
        t = nflverse_team(v.get("team")) if v.get("team") else None
        if t is not None or v.get("active"):
            roster[nm].append(t)
        if t == team and v.get("injury_status"):
            out[nm] = v["injury_status"]
    out.roster = dict(roster)
    return out


_MODELS: dict = {}


def board_cards(U, season: int, week: int, teams, sleeper_players: dict | None = None) -> dict:
    """{team: card} for the board's DEF rows (roster and waivers): display only, never raises.
    The model is fitted once per build on every team-game before (season, week), with the
    opponent's expected starter (qb_context) and the defense's absences (def_absences).
    Sleeper's statuses for opposing linemen are used only for the live week, before that
    week's nflverse report lists the team (a replay never sees today's statuses)."""
    out = {}
    try:
        hist = history_for(U)
        if hist is None:
            return out
        import def_absences
        import qb_context
        qctx = qb_context.context_for(U)
        starter = lambda t, s, w: qctx.expected_starter(t, s, w)[0]  # noqa: E731
        absn = def_absences.absences_for(U)
        dstate = (lambda t, s, w: absn.state(t, s, w)) if absn else None
        import obj_cache   # tied to U's life: a reused id never reads a freed U's models

        def make():
            rows = training_rows(hist, set(range(season - len(DATA_POLICY) + 1, season + 1)), starter=starter,
                                 def_state=dstate)
            return (DefComponents(rows, U.scoring, season, week),
                    qb_pool(hist, season, week, hist.league(season, week)))
        m, pool = obj_cache.get(_MODELS, U, make, key=(id(U), season, week))
        live = season == U.current and week == max((w for (s, w, _) in hist.dg if s == season), default=0) + 1
        for team in teams:
            g = hist.games.get((season, week, team))
            if g is None or team in out:
                continue
            opp = g["opp"]
            q = starter(opp, season, week)
            st = None
            try:
                st = def_absences.defense_state(U, season, week, team)
            except Exception:  # noqa: BLE001
                st = None
            lo = live_ol_status(sleeper_players, opp) if live and sleeper_players else None
            c = card(m, hist, team, season, week, starter=q, starter_name=qctx.names.get(q or "", q),
                     def_state=st, live_ol=lo, pool=pool)
            if c:
                out[team] = c
    except Exception:  # noqa: BLE001 (display only)
        return out
    return out
