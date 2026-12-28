"""Defensive absences: who is missing from the defense a QB faces, and what that is worth.

For every defense and week, point-in-time (only reports and games before kickoff):

  key players    over the defense's last DEF_GAMES games (this season, last season
                 at half weight, as qb_proj): each player's share of the team's
                 pressures (PFR: hurries + QB hits + sacks), sacks, and of the
                 defensive-back snaps (coverage). Snap counts give defense_pct.
  who is out     that week's nflverse injury report (Out / Doubtful), or, before the
                 report is out for the live week, Sleeper's statuses: anyone expected
                 out by the one status table (status.py: ruled out or Doubtful, so IR,
                 PUP, NFI, suspended, NA, DNR and COV too). A player who missed the
                 team's last game while off the report (injured reserve, suspension,
                 release) counts as out
                 with the chance learned from earlier seasons that such a player
                 misses the next game too.
  gone           a defender who has since played for another team (snap counts, after
                 his last game for this one and before the week) or, for the live week
                 only, whom Sleeper's player file lists on another team or as a free
                 agent: absent with certainty ("now with BUF" / "released", source
                 "roster"), and left out of the off-report chance's learning counts.
  rush_out       share of the window's pressures by players out now, minus what
                 players back from an absence add (their rate when they played,
                 for the games they missed). cov_out: the same for coverage snaps.

Effects (2020 on, seasons before the one projected, weighted by the data policy
50/20/12/8/5/3/2 with the current season left out): fit_effects_fe, within each
defense-season, regresses each game's sack, pressure, scramble, yards / attempt,
TD / attempt, INT / attempt rates and points allowed (each relative to the
offense's quality) on the shares of the season's pressures and defensive-back
snaps that were actually missing that game. b is relative (x(1 + b share)),
shrunk by its standard error (positive-part James-Stein), SEs clustered by
defense-season. fit_effects (window expectation, every game) is the
alternative estimate kept for the report.

    Absences(data, schedule).state(team, season, week)  -> who is out and the shares
    effects_for(season)                                  -> fitted b's (reports/qb_defense.json)
    multipliers(state, effects)                          -> {"sack": x0.93, "yds": ..., ...}
    qb_matchup(U, season, week, gsis, team)              -> the board's QB-vs-defense block
    add_factors(U, rows)                                 -> challenger factors on matrix rows

Standard library only.
"""
from __future__ import annotations

import json
import math
from collections import defaultdict

import derived_kdef as DK
import status as AV
from sources import NFLVERSE, ROOT, norm_name, num

DEF_GAMES = 8                 # the defense's games looked back on (qb_proj.DEF_GAMES)
SEASON_WEIGHT = (1.0, 0.5)    # this season, last season (qb_proj's opponent window)
DATA_POLICY = (0.50, 0.20, 0.12, 0.08, 0.05, 0.03, 0.02)   # fitted models: current, last, ...
# The card's words for a live Sleeper status (any other string is shown as written). Who counts
# as out is status.py's question (AV.expected_out), not this table's.
LIVE_WORDS = {"Sus": "Suspended", "NA": "Out", "COV": "Out", "DNR": "Out"}
DEF_POS = {"DE", "DT", "NT", "DL", "LB", "OLB", "ILB", "MLB", "EDGE", "CB", "DB", "S", "SAF", "FS", "SS"}
COVER_POS = {"CB", "DB", "S", "SAF", "FS", "SS"}
KEY_RUSH, KEY_COV = 0.10, 0.15  # shares that make a player "key" for the display
MIN_BACK_GAMES = 2            # a returning player's rate needs this many games played in the window
P_OFF_DEFAULT = 0.85          # off-report missed-last-game: chance he misses this one (before it's learned)
OUTCOMES = ("sack", "prs", "yds", "td", "int", "scr", "pts")
# Traded / released defenders (and linemen, def_components) in the model inputs: on. They count
# as certainly gone in d_rush / d_cov / ol_out (their measured shares leave the defense or line)
# and are left out of the off-report chance's learning. Adopted on the owner's rule (5 Dec 2026:
# facts are modelled even when the score is level or worse; it was pooled z -1.8 on the DEF
# component model, reports/research_def_gone.md). Off = the display alone names them as gone.
# Train / live difference: training rows see gone players from snap counts only (he has played
# for another team); the live week also reads Sleeper's player file, so a player moved after
# playing the team's last game counts as gone there (and in the card's "missing" share) only live.
GONE_IN_MODEL = True
MAX_GONE_SHOWN = 2            # gone players listed on a card (injured ones come first, in their own list)
REPORT = ROOT / "reports" / "qb_defense.json"


def _policy(target: int, s: int) -> float:
    """Data-policy share of season s when projecting `target` (current 50%, last 20%, ...);
    the effects are fitted on earlier seasons only, so the shares are renormalised."""
    back = target - s
    return DATA_POLICY[back] if 0 < back < len(DATA_POLICY) else 0.0


def _w(gs: int, s: int) -> float:
    back = s - gs
    return SEASON_WEIGHT[back] if 0 <= back < len(SEASON_WEIGHT) else 0.0


# ---------------------------------------------------------------------------
# Loading (nflverse files; the snap and injury files are the ones Fetcher caches,
# read here with the defensive columns and positions it leaves out)
# ---------------------------------------------------------------------------
SNAP_KEEP = ("game_type", "week", "player", "pfr_player_id", "team", "position", "defense_pct", "defense_snaps")
PFR_KEEP = ("game_type", "week", "team", "opponent", "pfr_player_id", "pfr_player_name", "def_pressures", "def_sacks",
            "def_times_hitqb", "def_times_hurried", "def_ints", "def_targets", "def_yards_allowed")
INJ_KEEP = ("week", "team", "gsis_id", "full_name", "position", "report_status", "practice_status",
            "report_primary_injury")
INJ_POS = DEF_POS | {"S"}


def load_season(f, season: int, current: int) -> dict:
    """{"snaps": [...], "pfr": [...], "inj": [...]} for one season (defense only)."""
    age = 3 * 3600 if season >= current else 7 * 86400
    out = {}
    out["snaps"] = f._csv(None, f"{NFLVERSE}/snap_counts/snap_counts_{season}.csv", max_age=age, keep=SNAP_KEEP,
                          where=lambda r: r.get("game_type", "REG") == "REG" and num(r.get("defense_snaps")) > 0)
    try:
        out["pfr"] = f._csv(None, f"{NFLVERSE}/pfr_advstats/advstats_week_def_{season}.csv", max_age=age,
                            keep=PFR_KEEP, where=lambda r: r.get("game_type", "REG") == "REG")
    except Exception:  # noqa: BLE001  (pressures are optional: sacks fall back to zero)
        out["pfr"] = []
    out["inj"] = f._csv(None, f"{NFLVERSE}/injuries/injuries_{season}.csv", max_age=age, keep=INJ_KEEP,
                        where=lambda r: r.get("position") in INJ_POS)
    return out


# ---------------------------------------------------------------------------
# Who is on the field, who is out
# ---------------------------------------------------------------------------
def moved_since(career, team: str, s: int, w: int) -> str | None:
    """career: sorted [(s, w, team)] games one id (or name) played. The team he has played for
    since his last game for `team` and before (s, w), else None. A week in which the id played
    for `team` and another team is two namesakes, not a move: such entries are skipped."""
    here = {(gs, gw) for gs, gw, t in career if t == team}
    for gs, gw, t in reversed(career):
        if (gs, gw) >= (s, w):
            continue
        if t == team:
            return None
        if (gs, gw) in here:
            continue
        return t
    return None


class Absences:
    """data: {season: load_season()}; schedule: nflverse games (any seasons)."""

    def __init__(self, data: dict, schedule: list[dict]):
        self.games = defaultdict(list)       # team -> [(s, w)] team-games that were played (snaps exist)
        self.players = {}                    # (s, w, team) -> {pid: dict}
        self.report = defaultdict(dict)      # (s, w, team) -> {norm name: dict}
        self.reported = set()                # (s, w) with any report rows
        self.names = {}                      # pid -> display name
        self.career = defaultdict(list)      # pid -> [(s, w, team)] games he played, sorted
        for s, d in data.items():
            s = int(s)
            for r in d.get("snaps", []):
                key = (s, int(r["week"]), r["team"])
                m = self.players.setdefault(key, {})
                pid = r.get("pfr_player_id") or norm_name(r["player"])
                m[pid] = {"name": r["player"], "pos": r.get("position") or "", "pct": num(r.get("defense_pct")),
                          "prs": 0.0, "sk": 0.0, "hit": 0.0, "int": 0.0}
                self.names[pid] = r["player"]
            for r in d.get("pfr", []):
                key = (s, int(r["week"]), r["team"])
                m = self.players.setdefault(key, {})
                pid = r.get("pfr_player_id") or norm_name(r.get("pfr_player_name", ""))
                v = m.setdefault(pid, {"name": r.get("pfr_player_name", pid), "pos": "", "pct": 0.0,
                                       "prs": 0.0, "sk": 0.0, "hit": 0.0, "int": 0.0})
                v["prs"] = num(r.get("def_pressures")) or (num(r.get("def_sacks")) + num(r.get("def_times_hitqb"))
                                                           + num(r.get("def_times_hurried")))
                v["sk"], v["hit"], v["int"] = num(r.get("def_sacks")), num(r.get("def_times_hitqb")), num(r.get("def_ints"))
                self.names.setdefault(pid, v["name"])
            for r in d.get("inj", []):
                w = int(r["week"])
                self.reported.add((s, w))
                self.report[(s, w, r["team"])][norm_name(r["full_name"])] = {
                    "status": r.get("report_status") or None, "pos": r.get("position") or "",
                    "name": r["full_name"], "injury": r.get("report_primary_injury") or "",
                    "practice": r.get("practice_status") or ""}
        for (s, w, t), m in self.players.items():
            if any(v["pct"] > 0 for v in m.values()):
                self.games[t].append((s, w))
            for pid, v in m.items():
                if v["pct"] > 0 or v["prs"] > 0:
                    self.career[pid].append((s, w, t))
        for v in self.games.values():
            v.sort()
        for v in self.career.values():
            v.sort()
        self.schedule = {}
        for g in schedule:
            if g.get("game_type", "REG") != "REG":
                continue
            s, w = int(g["season"]), int(g["week"])
            self.schedule[(s, w, g["home_team"])] = g["away_team"]
            self.schedule[(s, w, g["away_team"])] = g["home_team"]
        self._off = {}
        self._state = {}

    # ---- windows ---------------------------------------------------------
    def window(self, team: str, s: int, w: int) -> list[tuple[int, int]]:
        """The defense's last DEF_GAMES played games before (s, w), newest first."""
        return [g for g in self.games.get(team, []) if (g[0] < s or g[0] == s and g[1] < w) and g[0] >= s - 1][::-1][:DEF_GAMES]

    def last_week_played(self, s: int) -> int:
        return max((w for t, gs in self.games.items() for (ss, w) in gs if ss == s), default=0)

    # ---- gone: traded or released ----------------------------------------------
    def moved_to(self, pid: str, team: str, s: int, w: int) -> str | None:
        """The team he has played for since his last game for `team`, before (s, w)
        (point-in-time: snap counts of games before the week), newest; else None."""
        return moved_since(self.career.get(pid, ()), team, s, w)

    def _gone(self, pid: str, nm: str, team: str, s: int, w: int, last: dict, live_roster: dict | None):
        """The team he is gone to ("" = released / free agent), or None while he is on `team`.
        Sleeper's live roster (live week only) decides when it knows the name; else snap counts."""
        teams = (live_roster or {}).get(nm)
        if teams:
            return None if team in teams else next((t for t in teams if t), "")
        return None if pid in last else self.moved_to(pid, team, s, w)

    # ---- off-report absences ----------------------------------------------
    def off_report_table(self, s: int) -> dict:
        """P(he misses this game | he missed the team's last game while off that week's
        report, and he is off this week's report), learned on seasons before s; split by
        whether he was listed on last week's report ("listed") or not ("unlisted")."""
        if s in self._off:
            return self._off[s]
        cnt = defaultdict(lambda: [0.0, 0.0])
        for team, gs in self.games.items():
            for i in range(2, len(gs)):
                ys, yw = gs[i]
                if ys >= s:
                    break
                prev = gs[i - 1]
                if prev[0] != ys:
                    continue
                win = [g for g in gs[max(0, i - 1 - DEF_GAMES):i - 1] if g[0] >= ys - 1]
                seen = defaultdict(int)
                for g in win:
                    for pid, v in self.players.get((g[0], g[1], team), {}).items():
                        if v["pct"] >= 0.3 or v["prs"] > 0:
                            seen[pid] += 1
                last = self.players.get((prev[0], prev[1], team), {})
                now = self.players.get((ys, yw, team), {})
                rep_now = self.report.get((ys, yw, team), {})
                rep_prev = self.report.get((prev[0], prev[1], team), {})
                for pid, n in seen.items():
                    if n < 2 or pid in last or (GONE_IN_MODEL and self.moved_to(pid, team, ys, yw)):
                        continue   # played, or gone (traded / released): not the missed-a-game population
                    nm = norm_name(self.names.get(pid, pid))
                    if nm in rep_now:
                        continue
                    grp = "listed" if (rep_prev.get(nm) or {}).get("status") else "unlisted"
                    c = cnt[grp]
                    c[0] += pid not in now
                    c[1] += 1
        out = {g: (c[0] + 10 * P_OFF_DEFAULT) / (c[1] + 10) for g, c in cnt.items()}
        out.setdefault("listed", P_OFF_DEFAULT)
        out.setdefault("unlisted", P_OFF_DEFAULT)
        out["_n"] = {g: c[1] for g, c in cnt.items()}
        self._off[s] = out
        return out

    # ---- state ---------------------------------------------------------------
    def state(self, team: str, s: int, w: int, live_status: dict | None = None,
              live_roster: dict | None = None) -> dict | None:
        """Who is out from `team`'s defense for (s, w), and the shares they took.

        live_status: {norm name: Sleeper injury status} for this team, used only when
        the nflverse report for (s, w) is not out yet. live_roster: {norm name: [nflverse
        team or None, ...]} for every defender in Sleeper's player file, passed only for
        the live week (_live_roster): a name with no entry on `team` is gone. Returns None
        without a window."""
        key = (team, s, w, bool(live_status), bool(live_roster))
        if key in self._state:
            return self._state[key]
        win = self.window(team, s, w)
        if not win:
            return None
        G = sum(_w(gs, s) for gs, _ in win)
        agg = {}
        listed_out = defaultdict(float)   # pid -> weight of window games he missed while listed Out/Doubtful
        for gs, gw in win:
            k = _w(gs, s)
            here = self.players.get((gs, gw, team), {})
            for nm, x in self.report.get((gs, gw, team), {}).items():
                if AV.expected_out(x["status"]):
                    listed_out[nm] += k
            for pid, v in here.items():
                a = agg.setdefault(pid, {"g": 0.0, "n": 0, "prs": 0.0, "sk": 0.0, "cov": 0.0, "pct": 0.0,
                                         "name": v["name"], "pos": v["pos"]})
                if v["pct"] > 0 or v["prs"] > 0:
                    a["g"] += k; a["n"] += 1
                a["prs"] += k * v["prs"]; a["sk"] += k * v["sk"]; a["pct"] += k * v["pct"]
                if v["pos"] in COVER_POS:
                    a["cov"] += k * v["pct"]
                if v["pos"] and not a["pos"]:
                    a["pos"] = v["pos"]
        tot_prs = sum(a["prs"] for a in agg.values())
        tot_sk = sum(a["sk"] for a in agg.values())
        tot_cov = sum(a["cov"] for a in agg.values())
        rep = self.report.get((s, w, team), {})
        have_report = (s, w) in self.reported
        use_live = live_status is not None and not have_report
        last = self.players.get((win[0][0], win[0][1], team), {})
        rep_last = self.report.get((win[0][0], win[0][1], team), {})
        off = self.off_report_table(s)
        rush_out = rush_back = cov_out = cov_back = sack_out = 0.0
        out_list = []
        for pid, a in agg.items():
            if a["g"] <= 0:
                continue
            nm = norm_name(a["name"])
            status, source = None, None
            if use_live:
                st = (live_status or {}).get(nm)
                if st:
                    status, source = LIVE_WORDS.get(st, st), "Sleeper"
            elif nm in rep:
                status, source = rep[nm]["status"], "injury report"
            if AV.expected_out(status):
                p_out = 1.0
            elif status is None and pid not in last and not use_live:
                grp = "listed" if (rep_last.get(nm) or {}).get("status") else "unlisted"
                p_out = off[grp]
                status, source = "missed last game, off the report", "snap counts"
            else:
                p_out = 0.0
            p_model = p_out     # what the shares (d_rush, d_cov: model inputs) count
            gone = self._gone(pid, nm, team, s, w, last, live_roster)
            if gone is not None:   # traded or released: he really is not on this defense
                status, source, p_out = (f"now with {gone}" if gone else "released"), "roster", 1.0
                if GONE_IN_MODEL:
                    p_model = 1.0
            rs = a["prs"] / tot_prs if tot_prs else 0.0
            cs = a["cov"] / tot_cov if tot_cov else 0.0
            ss = a["sk"] / tot_sk if tot_sk else 0.0
            if p_out > 0 and (rs >= KEY_RUSH or cs >= KEY_COV or ss >= KEY_RUSH):
                out_list.append({"pid": pid, "name": a["name"], "pos": a["pos"], "status": status,
                                 "source": source, "p_out": round(p_out, 2), "rush_share": round(rs, 3),
                                 "cov_share": round(cs, 3), "sack_share": round(ss, 3),
                                 "sacks": round(a["sk"], 1), "pressures": round(a["prs"], 1),
                                 "games": a["n"], "gone": gone is not None})
            if p_model > 0:
                rush_out += p_model * rs; cov_out += p_model * cs; sack_out += p_model * ss
            elif a["n"] >= MIN_BACK_GAMES and listed_out.get(nm) and pid in last:
                # Back from an absence: his rate when he played, for the games he missed hurt.
                miss = min(listed_out[nm], G - a["g"]) / a["g"]
                rush_back += min(rs * miss, 0.25); cov_back += min(cs * miss, 0.25)
        ranked = sorted(((a["prs"], pid) for pid, a in agg.items()), reverse=True)
        top = ranked[0][1] if ranked and ranked[0][0] > 0 else None
        out_list.sort(key=lambda x: -(x["rush_share"] + x["cov_share"]))
        for x in out_list:
            x["top_rusher"] = x["pid"] == top
        gone_list = [x for x in out_list if x["gone"]]
        out_list = [x for x in out_list if not x["gone"]]
        st = {"team": team, "season": s, "week": w, "games": len(win), "report": "nflverse" if have_report else
              ("Sleeper" if use_live else "none"),
              "rush_out": round(rush_out, 4), "rush_back": round(rush_back, 4), "cov_out": round(cov_out, 4),
              "cov_back": round(cov_back, 4), "sack_out": round(sack_out, 4),
              "d_rush": round(rush_out - rush_back, 4), "d_cov": round(cov_out - cov_back, 4),
              "pressures_pg": round(tot_prs / G, 2) if G else 0.0, "sacks_pg": round(tot_sk / G, 2) if G else 0.0,
              "out": out_list, "gone": gone_list}
        self._state[key] = st
        return st


# ---------------------------------------------------------------------------
# Effects: what an absence does to the defense's rates
# ---------------------------------------------------------------------------
def team_outcomes(pbp: dict, absn: Absences, schedule: list[dict]) -> dict:
    """{(s, w, defense): {"opp", "db", "att", "yds", "td", "int", "sack", "scr", "prs", "pts", "imp"}} for
    every defense game, from qb_proj's play-by-play aggregates (D vectors), PFR pressures and the schedule."""
    import qb_proj as QP
    di = {k: i for i, k in enumerate(QP.D)}
    lines = {}
    for g in schedule:
        if g.get("game_type", "REG") != "REG" or g.get("home_score") in (None, "", "NA"):
            continue
        s, w = int(g["season"]), int(g["week"])
        sp, tot = num(g.get("spread_line"), None), num(g.get("total_line"), None)
        h, a = g["home_team"], g["away_team"]
        # offense implied: home = total/2 + spread/2 (nflverse spread_line: + = home favoured)
        lines[(s, w, h)] = (a, num(g["away_score"]), None if tot is None else tot / 2 - (sp or 0) / 2)
        lines[(s, w, a)] = (h, num(g["home_score"]), None if tot is None else tot / 2 + (sp or 0) / 2)
    out = {}
    for s, agg in pbp.items():
        for key, v in agg["def"].items():
            wk, team = key.split("|")
            k = (int(s), int(wk), team)
            if k not in lines:
                continue
            opp, pts, imp = lines[k]
            prs = sum(p["prs"] for p in absn.players.get(k, {}).values())
            out[k] = {"opp": opp, **{n: v[di[n]] for n in ("db", "att", "yds", "td", "int", "sack", "scr")},
                      "prs": prs, "pts": pts, "imp": imp}
    return out


RATE = {"sack": ("sack", "db"), "prs": ("prs", "db"), "scr": ("scr", "db"), "yds": ("yds", "att"),
        "td": ("td", "att"), "int": ("int", "att")}
K_SHRINK = {"db": 400.0, "att": 340.0}


def _window_rate(outc: dict, idx: dict, team: str, s: int, w: int, side: str, num_k: str, den_k: str, lg: float):
    """Shrunk rate over the team's last DEF_GAMES games before (s, w): side "def" (allowed)
    or "off" (its offense, from the opponent's defensive line)."""
    gs = idx[side].get(team, [])
    sel = [g for g in gs if (g[0] < s or g[0] == s and g[1] < w) and g[0] >= s - 1][-DEF_GAMES:]
    n = d = 0.0
    for g in sel:
        o = outc[g[2]]
        k = _w(g[0], s)
        n += k * o[num_k]; d += k * o[den_k]
    kk = DK.get("def_absences.K_SHRINK", K_SHRINK).get(den_k, 400.0)
    return (n + kk * lg) / (d + kk)


def fit_effects(absn: Absences, outc: dict, target: int, first: int = 2020) -> dict:
    """b_rush, b_cov per outcome, fitted on seasons [first, target) (data-policy weights,
    target-1 counting most), with game-clustered SEs and positive-part shrinkage."""
    idx = {"def": defaultdict(list), "off": defaultdict(list)}
    for k in sorted(outc):
        s, w, d = k
        idx["def"][d].append((s, w, k))
        idx["off"][outc[k]["opp"]].append((s, w, k))
    seasons = [s for s in range(first, target)]
    lg = {}
    for s in range(first, target + 1):
        rows = [o for (ys, _, _), o in outc.items() if ys in (s - 1, s)]
        lg[s] = {n: (sum(o[a] for o in rows) / max(sum(o[b] for o in rows), 1.0)) for n, (a, b) in RATE.items()}
    res = {}
    data = defaultdict(list)       # outcome -> [(y - E, E*d_rush, E*d_cov, weight, cluster)]
    cnt = defaultdict(int)
    for (s, w, team), o in outc.items():
        if s not in seasons or w < 2:
            continue
        st = absn.state(team, s, w)
        if not st or st["games"] < 3:
            continue
        cnt[s] += 1
        cl = f"{s}-{w}-{'-'.join(sorted((team, o['opp'])))}"
        for name, (a, b) in RATE.items():
            if not o[b]:
                continue
            L = lg[s][name]
            if not L:
                continue
            rd = _window_rate(outc, idx, team, s, w, "def", a, b, L)
            ro = _window_rate(outc, idx, o["opp"], s, w, "off", a, b, L)
            E = o[b] * rd * ro / L
            data[name].append((o[a] - E, E * st["d_rush"], E * st["d_cov"], s, cl))
        if o["imp"] is not None:
            data["pts"].append((o["pts"] - o["imp"], o["imp"] * st["d_rush"], o["imp"] * st["d_cov"], s, cl))
    for name, xs in data.items():
        wt = [_policy(target, s) / cnt[s] if cnt[s] else 0.0 for _, _, _, s, _ in xs]
        res[name] = _wls2(xs, wt)
    return {"target": target, "seasons": seasons, "games": dict(cnt), "effects": res}


def _wls2(xs, wt) -> dict:
    """y = b1 x1 + b2 x2 (no intercept), weighted; CR1 SEs by cluster; shrunk."""
    a11 = sum(w * x1 * x1 for (_, x1, _, _, _), w in zip(xs, wt))
    a12 = sum(w * x1 * x2 for (_, x1, x2, _, _), w in zip(xs, wt))
    a22 = sum(w * x2 * x2 for (_, _, x2, _, _), w in zip(xs, wt))
    c1 = sum(w * x1 * y for (y, x1, _, _, _), w in zip(xs, wt))
    c2 = sum(w * x2 * y for (y, _, x2, _, _), w in zip(xs, wt))
    det = a11 * a22 - a12 * a12
    if det <= 1e-12 * max(a11 * a22, 1e-12) and (a11 > 1e-12) != (a22 > 1e-12):
        # one regressor never varies: fit the other alone
        one = 0 if a11 > 1e-12 else 1
        aa, cc = (a11, c1) if one == 0 else (a22, c2)
        b = cc / aa
        meat = defaultdict(float)
        for (y, x1, x2, _, cl), w in zip(xs, wt):
            x = x1 if one == 0 else x2
            meat[cl] += w * x * (y - b * x)
        G = len(meat)
        se = math.sqrt(max((G / (G - 1) if G > 1 else 1.0) * sum(m * m for m in meat.values()), 0.0)) / aa
        sb = b * max(0.0, 1 - (se * se) / (b * b)) if b else 0.0
        k1, k2 = ("rush", "cov") if one == 0 else ("cov", "rush")
        return {k1: round(sb, 4), k2: 0.0, f"{k1}_raw": round(b, 4), f"{k2}_raw": 0.0, f"{k1}_se": round(se, 4),
                f"{k2}_se": None, "n": len(xs)}
    if det <= 1e-12:
        return {"rush": 0.0, "cov": 0.0, "rush_raw": 0.0, "cov_raw": 0.0, "rush_se": None, "cov_se": None, "n": len(xs)}
    i11, i12, i22 = a22 / det, -a12 / det, a11 / det
    b1 = i11 * c1 + i12 * c2
    b2 = i12 * c1 + i22 * c2
    meat = defaultdict(lambda: [0.0, 0.0])
    for (y, x1, x2, _, cl), w in zip(xs, wt):
        e = y - b1 * x1 - b2 * x2
        m = meat[cl]
        m[0] += w * x1 * e; m[1] += w * x2 * e
    s11 = sum(m[0] * m[0] for m in meat.values()); s12 = sum(m[0] * m[1] for m in meat.values())
    s22 = sum(m[1] * m[1] for m in meat.values())
    G = len(meat)
    adj = G / (G - 1) if G > 1 else 1.0
    v11 = adj * (i11 * i11 * s11 + 2 * i11 * i12 * s12 + i12 * i12 * s22)
    v22 = adj * (i12 * i12 * s11 + 2 * i12 * i22 * s12 + i22 * i22 * s22)
    se1, se2 = math.sqrt(max(v11, 0.0)), math.sqrt(max(v22, 0.0))

    def shrink(b, se):
        return b * max(0.0, 1 - (se * se) / (b * b)) if b else 0.0
    return {"rush": round(shrink(b1, se1), 4), "cov": round(shrink(b2, se2), 4), "rush_raw": round(b1, 4),
            "cov_raw": round(b2, 4), "rush_se": round(se1, 4), "cov_se": round(se2, 4), "n": len(xs)}


def fit_effects_fe(absn: Absences, outc: dict, target: int, first: int = 2020) -> dict:
    """Within-team estimate (the one used): for every defense-season before `target`,
    each game's actual absences (players who played 3+ games for it that season and not
    this one, between his first game and the season's end) as shares of its season
    pressures (rush) and defensive-back snaps (cov). Each game's rate is divided by the
    offense's season rate vs league (its quality), then demeaned within the defense-season
    and regressed on the demeaned shares (weighted by dropbacks / attempts and the data
    policy). b is relative: x(1 + b share). SEs clustered by defense-season; shrunk.
    The live adjustment applies b to d_rush / d_cov (who is out now vs the window)."""
    by_ds = defaultdict(list)
    for k in sorted(outc):
        if first <= k[0] < target and k[1] >= 1:
            by_ds[(k[0], k[2])].append(k)
    off_tot = defaultdict(lambda: defaultdict(float))     # (s, offense) -> sums
    lg = defaultdict(lambda: defaultdict(float))
    for (s, w, d), o in outc.items():
        for n in ("db", "att", "yds", "td", "int", "sack", "scr", "prs"):
            off_tot[(s, o["opp"])][n] += o[n]
            lg[s][n] += o[n]
    rows = defaultdict(list)    # outcome -> [(y, x1, x2, weight, cluster)]
    for (s, team), keys in by_ds.items():
        seen = defaultdict(list)
        prs_tot = cov_tot = 0.0
        tot = defaultdict(lambda: [0.0, 0.0])
        for k in keys:
            for pid, v in absn.players.get(k, {}).items():
                if v["pct"] > 0 or v["prs"] > 0:
                    seen[pid].append(k[1])
                    tot[pid][0] += v["prs"]
                    if v["pos"] in COVER_POS:
                        tot[pid][1] += v["pct"]
        prs_tot = sum(t[0] for t in tot.values()) or 1.0
        cov_tot = sum(t[1] for t in tot.values()) or 1.0
        regular = {pid: (tot[pid][0] / prs_tot, tot[pid][1] / cov_tot, min(ws)) for pid, ws in seen.items() if len(ws) >= 3}
        for k in keys:
            o = outc[k]
            here = absn.players.get(k, {})
            x1 = sum(r for pid, (r, c, f0) in regular.items() if k[1] > f0 and pid not in here)
            x2 = sum(c for pid, (r, c, f0) in regular.items() if k[1] > f0 and pid not in here)
            ot = off_tot[(s, o["opp"])]
            for name, (a, b) in RATE.items():
                if not o[b]:
                    continue
                L = lg[s][a] / lg[s][b] if lg[s][b] else 0.0
                # the offense's rate in its other games, vs league (its quality)
                oo = (ot[a] - o[a] + 200 * L) / (ot[b] - o[b] + 200) if L else 0.0
                if not L or not oo:
                    continue
                rows[name].append((o[a] / o[b] / (oo / L) / L, x1, x2, o[b], (s, team)))
            if o["imp"]:
                rows["pts"].append((o["pts"] / o["imp"], x1, x2, 1.0, (s, team)))
    res = {}
    for name, xs in rows.items():
        cnt = defaultdict(float)
        for x in xs:
            cnt[x[4][0]] += x[3]
        wt = [x[3] * (_policy(target, x[4][0]) / cnt[x[4][0]]) for x in xs]
        # demean within defense-season (weighted)
        grp = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])
        for (y, x1, x2, _, cl), w in zip(xs, wt):
            g = grp[cl]
            g[0] += w * y; g[1] += w * x1; g[2] += w * x2; g[3] += w
        dm = []
        for (y, x1, x2, _, cl), w in zip(xs, wt):
            g = grp[cl]
            if g[3] <= 0:
                continue
            dm.append(((y - g[0] / g[3]), x1 - g[1] / g[3], x2 - g[2] / g[3], w, cl))
        r = _wls2([(y, a, b, None, cl) for y, a, b, _, cl in dm], [w for *_, w, _ in dm])
        r["n"] = len(xs)
        r["games_with_rush_out_0.15"] = sum(1 for x in xs if x[1] >= 0.15)
        res[name] = r
    return {"target": target, "seasons": list(range(first, target)), "method": "within defense-season",
            "effects": res}


def load_effects(season: int) -> dict | None:
    """Fitted effects for projecting `season` (fitted on earlier seasons only)."""
    try:
        rep = json.loads(REPORT.read_text())
    except (OSError, ValueError):
        return None
    eff = rep.get("effects", {})
    for s in range(season, season - 4, -1):   # the latest fit at or before this season
        if str(s) in eff:
            return eff[str(s)]
    return None


CLIP = (0.75, 1.25)


def multipliers(state: dict | None, effects: dict | None) -> dict:
    """{outcome: x} for the defense in `state`: 1 + b_rush d_rush + b_cov d_cov, clipped."""
    out = {k: 1.0 for k in OUTCOMES}
    if not state or not effects:
        return out
    for k in OUTCOMES:
        e = (effects.get("effects") or effects).get(k)
        if not e:
            continue
        m = 1 + e["rush"] * state["d_rush"] + e["cov"] * state["d_cov"]
        lo, hi = DK.get("def_absences.CLIP", CLIP)
        out[k] = round(min(max(m, lo), hi), 4)
    return out


# ---------------------------------------------------------------------------
# From the Universe (matrix.Universe): the runtime entry points
# ---------------------------------------------------------------------------
_CACHE: dict = {}


def absences_for(U) -> Absences | None:
    import obj_cache   # keyed by U's identity, dropped when U is freed (a reused id never reads it)
    if id(U) in _CACHE:
        return _CACHE[id(U)]
    try:
        data = {}
        for s in sorted(U.raw):
            try:
                data[s] = load_season(U.f, s, U.current)
            except Exception:  # noqa: BLE001  (a missing season only shortens the history)
                continue
        a = Absences(data, U.schedule) if data else None
    except Exception:  # noqa: BLE001
        a = None
    return obj_cache.remember(_CACHE, U, a)


def _live_status(U, absn: Absences, team: str, s: int, w: int) -> dict | None:
    """Sleeper statuses for `team`'s defenders, only for the live week (not yet played,
    no nflverse report yet): a replay must never see today's statuses."""
    if s != U.current or (s, w) in absn.reported or w != absn.last_week_played(s) + 1:
        return None
    try:
        sp = getattr(U, "sleeper_players", None) or U.f.sleeper_players()
    except Exception:  # noqa: BLE001
        return None
    from sources import nflverse_team
    out = {}
    for v in sp.values():
        if nflverse_team(v.get("team")) == team and v.get("injury_status") and \
                set(v.get("fantasy_positions") or [v.get("position")]) & {"DL", "LB", "DB", "DE", "DT", "CB", "S"}:
            out[norm_name(v.get("full_name") or f"{v.get('first_name', '')} {v.get('last_name', '')}")] = v["injury_status"]
    return out


SLEEPER_DEF = {"DL", "LB", "DB", "DE", "DT", "CB", "S", "EDGE", "OLB", "ILB", "NT", "FS", "SS"}


def _live_roster(U, absn: Absences, s: int, w: int) -> dict | None:
    """{norm name: [nflverse team, or None for a free agent]} for every defender in Sleeper's
    player file, only for the live week (the current season's next unplayed week, report out
    or not): a replay of an earlier week must never see today's rosters. Retired / inactive
    entries without a team are skipped, so an old namesake can't make a player look released."""
    if s != U.current or w != absn.last_week_played(s) + 1:
        return None
    if "_def_live_roster" in getattr(U, "__dict__", {}):
        return U._def_live_roster
    out = None
    try:
        sp = getattr(U, "sleeper_players", None) or U.f.sleeper_players()
        from sources import nflverse_team
        out = defaultdict(list)
        for v in (sp or {}).values():
            if not (set(v.get("fantasy_positions") or []) | {v.get("position")}) & SLEEPER_DEF:
                continue
            t = nflverse_team(v.get("team")) if v.get("team") else None
            if t is None and not v.get("active"):
                continue
            nm = norm_name(v.get("full_name") or f"{v.get('first_name', '')} {v.get('last_name', '')}")
            out[nm].append(t)
        out = dict(out) or None
    except Exception:  # noqa: BLE001  (no player file: snap counts alone decide who is gone)
        out = None
    try:
        U._def_live_roster = out   # once per build (the player file is large)
    except AttributeError:
        pass
    return out


def defense_state(U, season: int, week: int, team: str) -> dict | None:
    absn = absences_for(U)
    if absn is None:
        return None
    return absn.state(team, season, week, _live_status(U, absn, team, season, week),
                      _live_roster(U, absn, season, week))


def _qb_rates(pj, gsis, s, w) -> dict | None:
    """His sack and scramble rates per dropback (the history qb_proj uses) and the league's."""
    import qb_proj as QP
    try:
        ix = {k: i for i, k in enumerate(QP.P)}
        pv, _, _ = pj._sums(pj.history(gsis, s, w), s)
        lg = pj.priors(s, w)["lg_p"]
        if not pv[ix["db"]] or not lg[ix["db"]]:
            return None
        return {"sack": pv[ix["sack"]] / pv[ix["db"]], "scr": pv[ix["scr"]] / pv[ix["db"]],
                "lg_sack": lg[ix["sack"]] / lg[ix["db"]], "lg_scr": lg[ix["scr"]] / lg[ix["db"]]}
    except Exception:  # noqa: BLE001
        return None


def _fmt_x(m: float) -> str:
    return f"x{m:.2f}"


def qb_matchup(U, season: int, week: int, gsis: str, team: str) -> dict | None:
    """The board's QB-vs-defense block. Never raises: None on missing data.

    {"opp", "own_pts", "sleeper_pts": None, "dropbacks", "sacks", "rush_yds",
     "opp_factor": {"yds", "td", "int", "sack"}, "def_out": [{"name", "pos", "status", "note"}],
     "notes": [plain sentences]}"""
    try:
        return _qb_matchup(U, season, week, gsis, team)
    except Exception:  # noqa: BLE001  (display only: a failure leaves the block out)
        return None


def _qb_matchup(U, season, week, gsis, team):
    import qb_proj as QP
    pj = QP.projector_for(U)
    p = pj.project(gsis, team, season, week)
    if not p:
        return None
    opp = p["opp"]
    st = defense_state(U, season, week, opp)
    eff = load_effects(season)
    mult = multipliers(st, eff)
    applied = QP.ABS_EXP > 0 and pj.def_adjust is not None
    _, sp, tot = pj.games[(season, week, team)]
    stats = p["stats"]
    of = dict(p["opp_factor"])
    if not applied:   # display the absence-adjusted opponent factor even when the projection doesn't use it
        of = {k: round(v * mult.get(k, 1.0), 3) for k, v in of.items()}
    out = {"opp": opp, "own_pts": round(p["pts"], 1), "sleeper_pts": None, "dropbacks": round(p["dropbacks"], 1),
           "sacks": round(stats.get("pass_sack", 0.0), 1), "rush_yds": round(stats.get("rush_yd", 0.0), 1),
           "pass_yds": round(stats.get("pass_yd", 0.0), 0), "pass_tds": round(stats.get("pass_td", 0.0), 1),
           "opp_factor": {k: round(float(of.get(k, 1.0)), 2) for k in ("yds", "td", "int", "sack")},
           "def_out": [], "def_gone": [], "notes": []}

    def share_bits(x):
        bits = []
        if x["top_rusher"]:
            bits.append(f"led {opp} in pressures ({x['pressures']:.0f} in {x['games']} of its last {st['games']} games)")
        elif x["rush_share"] >= KEY_RUSH:
            bits.append(f"{x['rush_share']:.0%} of {opp}'s pressures")
        elif x["sack_share"] >= KEY_RUSH:
            bits.append(f"{x['sack_share']:.0%} of {opp}'s sacks")
        if x["cov_share"] >= KEY_COV:
            bits.append(f"{x['cov_share']:.0%} of its defensive-back snaps")
        return bits
    # Injured / absent players ("out") and players no longer on the team ("gone": traded or
    # released) are separate lists: the page's "Defenders out" reads def_out only.
    for x in (st or {}).get("out", [])[:4]:
        bits = share_bits(x)
        if x["p_out"] < 1:
            bits.append(f"missed the last game while off the report ({x['p_out']:.0%} of such players miss the next)")
        if mult.get("sack", 1.0) != 1.0 and x["rush_share"] >= KEY_RUSH:
            bits.append(f"{opp} sack rate with its missing rushers historically {_fmt_x(mult['sack'])}")
        out["def_out"].append({"name": x["name"], "pos": x["pos"], "status": x["status"], "note": "; ".join(bits)})
    for x in (st or {}).get("gone", [])[:MAX_GONE_SHOWN]:
        out["def_gone"].append({"name": x["name"], "pos": x["pos"], "status": x["status"],
                                "note": "; ".join(share_bits(x))})
    notes = out["notes"]
    beta = pj.volume_model(season, week)
    if sp is not None:
        eff = beta[3] * sp if len(beta) > 3 else 0.0
        side = f"Favoured by {sp:g}" if sp > 0 else (f"Underdog by {-sp:g}" if sp < 0 else "Pick'em")
        notes.append(f"{side}: the spread moves his dropbacks by {eff:+.1f} once the total and team volume are in "
                     f"({p['dropbacks']:.1f} projected); history shows no extra script effect on QB sacks or runs.")
    if tot is not None:
        imp = tot / 2 + (sp or 0) / 2
        if tot >= 50:
            notes.append(f"Shootout (total {tot:g}, {team} implied {imp:.1f}): TD rate scales up with implied points.")
        elif tot <= 41:
            notes.append(f"Total {tot:g}, {team} implied {imp:.1f}: TD rate scales down.")  # no "Low total" (owner, 4 Dec)
        else:
            notes.append(f"Total {tot:g} ({team} implied {imp:.1f}).")
    rates = _qb_rates(pj, gsis, season, week)
    if rates:
        notes.append(f"Sacked on {rates['sack']:.1%} of dropbacks (league {rates['lg_sack']:.1%}); {opp} allows "
                     f"x{out['opp_factor']['sack']:.2f}: {out['sacks']:.1f} sacks. Scrambles on {rates['scr']:.1%} "
                     f"(league {rates['lg_scr']:.1%}): {out['rush_yds']:.0f} rushing yards.")
    if st and (st["out"] or st["gone"]):
        inj = [x["name"] for x in st["out"][:3]]
        left = [x for x in st["gone"][:MAX_GONE_SHOWN]]
        gone = (f"{' and '.join(x['name'] for x in left)} {'is' if len(left) == 1 else 'are'} no longer on {opp} ("
                + ", ".join(x["status"] for x in left) + ")" if left else "")
        who = "; ".join(([f"{opp} without {', '.join(inj)}"] if inj else []) + ([gone] if gone else []))
        parts = []
        if st["d_rush"] >= 0.05:
            parts.append(f"{round(100 * st['d_rush'])}% of its recent pressures")
        if st["d_cov"] >= 0.05:
            parts.append(f"{round(100 * st['d_cov'])}% of its defensive-back snaps")
        notes.append(who + (f": {' and '.join(parts)} missing" if parts else "")
                     + f". Defenses missing that much have allowed sacks {_fmt_x(mult['sack'])}, pressure "
                     f"{_fmt_x(mult['prs'])}, yards/att {_fmt_x(mult['yds'])}, TDs {_fmt_x(mult['td'])}, INTs "
                     f"{_fmt_x(mult['int'])} (2020 on, shrunk)"
                     + ("." if applied else "; shown for context, not in the projection: it didn't measurably "
                        "improve QB projections (reports/qb_defense.md)."))
    elif st:
        notes.append(f"{opp}'s defense: no key pass rusher or defensive back out"
                     + (" (Sleeper statuses; the injury report isn't out yet)." if st["report"] == "Sleeper" else "."))
    return out


# ---------------------------------------------------------------------------
# Challenger hook: the opponent defense's absences as matrix factors
# ---------------------------------------------------------------------------
FACTORS = ("opp_rush_out", "opp_cov_out")


def add_factors(U, rows: list[dict]) -> list[dict]:
    """Set opp_rush_out / opp_cov_out (the opposing defense's d_rush / d_cov for that
    week, point-in-time) on matrix rows in place, keyed by (season, week, team).
    Neutral 0.0 when unknown. Returns rows."""
    absn = absences_for(U)
    cache = {}
    for r in rows:
        key = (r.get("season"), r.get("week"), r.get("team"))
        if key not in cache:
            val = (0.0, 0.0)
            try:
                opp = absn.schedule.get(key) if absn else None
                st = defense_state(U, key[0], key[1], opp) if opp else None
                if st:
                    val = (st["d_rush"], st["d_cov"])
            except Exception:  # noqa: BLE001
                pass
            cache[key] = val
        r["opp_rush_out"], r["opp_cov_out"] = cache[key]
    return rows
