"""QB context: who is expected to start at quarterback, is he new, and how good is he.

Everything here is point-in-time: for (season, week) it reads only the depth
chart as it stood before that week's kickoff, that week's pre-game injury
report and games played in earlier weeks (or earlier seasons).

    qb_context(U, season, week) -> {team: {...}}

Per team:
  starter / starter_gsis  expected starting QB
  source                  "depth chart" | "injury report" (QB1 expected out: ruled out or Doubtful
                          (status.py), next man up) | "last game"
  new_qb                  1 when the expected starter is not the QB who took most dropbacks in the
                          team's previous game, or has started 2 or fewer of the team's last 6 games
  starts_last6            his starts (most dropbacks) in the team's last 6 games
  qb_quality              his passing fantasy points per dropback (league scoring) over his last 10
                          games with 10+ dropbacks, any team, earlier seasons at half weight, shrunk
                          toward a backup-level prior (85% of average); 1.0 = league average
  qb_epa                  the same for EPA per dropback (league average = 0)
  quality_delta           qb_quality minus the dropback-weighted quality of the QBs who played the
                          team's last 4 games: "same targets, different QB"
  qb_form / qb_form_pts   short-term form: his last 3 games' passing points per dropback (and his
                          fantasy points per start) over the 10 before them, shrunk; 1.0 = his normal
  skipped                 the QBs he was chosen over because they are expected out this week
                          ([{"gsis", "name", "status"}]): who the QB-change alert names as out
  listed                  the team's QBs with a listing this week (its depth chart, its last game's
                          QBs, its report; same shape): is last game's starter out, is Sleeper's QB1

    player_delta(U, season, week, team, window)
                          the same against the QBs in one player's own role window (his last
                          healthy games), for a receiver back from injury to a different QB

Play-by-play is aggregated once per season to `.cache/qbctx_pbp_{season}.json`
(QB dropbacks and EPA per team-game). Standard library only.
"""
from __future__ import annotations

import csv
import io
import json
import time
from collections import defaultdict
from datetime import datetime

import status as AV
from sources import NFLVERSE, _get, kickoff_utc, num

WINDOW = 6            # team games looked back on for starts and new_qb
QUALITY_GAMES = 10    # a QB's own games behind his efficiency (10 beat 6 on 2021-2025 QB games)
MIN_DROPBACKS = 10    # a game counts toward a QB's efficiency from this many dropbacks
PREV_SEASON_WEIGHT = 0.5
SHRINK_DB = 150       # prior strength in dropbacks (about four starts)
PRIOR = 0.85          # unknown QBs are shrunk toward 85% of league average: QBs with little
                      # history scored 0.76x league per dropback (2020-2025); 0.85 fitted best
EPA_PRIOR = -0.08     # same idea for EPA per dropback (league average ~0)
RECENT_TEAM_GAMES = 4  # the team's recent QB play behind receivers' current numbers
FORM_GAMES = 3        # "form": his last 3 games with 10+ dropbacks ...
FORM_BASE = 10        # ... against the 10 before them (his own baseline)
FORM_SHRINK_DB = 100  # recent efficiency shrunk toward his baseline by ~3 games' worth of dropbacks
FORM_SHRINK_GAMES = 3  # recent points per start shrunk toward his baseline by 3 starts
# Derived priors (owner, 22-23 Dec 2026: "It must be derived from data"; reports/derive_qb_priors.md): ON.
# Each value read on every started game 2021-26 against what the QB then did (his passing points and EPA per
# dropback against the league's; his fantasy points that start), 2026 held out, by cell. The prior is not one
# number: a QB with under NEW_QB_STARTS earlier starts (10+ dropbacks) plays below the league, a veteran who keeps
# his job above it, so PRIOR and EPA_PRIOR each have a value per group. Off, every reader returns the constants
# above, value for value. None of these is a model input: they shape players[].qb (the ledger board's quality,
# stripped from the page by display.STRIP_QB), quality_delta and qb_form. The owner switches it on.
DERIVED = True      # owner, 23 Dec 2026 (option card: "Test the rating as an input"): the split rating is the one tested and shown
NEW_QB_STARTS = 8     # the brief's cell; cuts of 4 to 24 starts score within noise of each other
DERIVED_VALUES: dict = {
    "SHRINK_DB": 250,                             # dropbacks of prior behind the quality ratio (today 150)
    "SHRINK_DB_EPA": 200,                         # ... behind EPA per dropback (today the same 150)
    "PRIOR": {"new": 0.70, "vet": 1.05},          # x league passing points per dropback (today 0.85 for all)
    "EPA_PRIOR": {"new": -0.12, "vet": 0.0},      # EPA per dropback against the league (today -0.08 for all)
    "FORM_GAMES": 6,                              # games that count as "recent" (today 3)
    "FORM_SHRINK_DB": 300,                        # dropbacks of his baseline in the recent rate (today 100)
    "FORM_SHRINK_GAMES": 5,                       # starts of his baseline in recent points per start (today 3)
}


def prior(name: str, new: bool | None = None, on: bool | None = None):
    """The prior `name`: its derived value when the switch is on (PRIOR and EPA_PRIOR by `new`: under
    NEW_QB_STARTS earlier starts), else today's constant (SHRINK_DB_EPA: SHRINK_DB)."""
    if DERIVED if on is None else on:
        v = DERIVED_VALUES.get(name)
        if isinstance(v, dict):
            v = v.get("new" if new else "vet")
        if v is not None:
            return v
    return globals()["SHRINK_DB" if name == "SHRINK_DB_EPA" else name]


# Alias for scripts/model.py (qb_out_starter, _qb_backup_row) until it asks AV.expected_out itself.
SOFT_OUT = tuple(s for s in AV.STATUS if AV.expected_out(s))


# ---------------------------------------------------------------------------
# Play-by-play: dropbacks and EPA per QB per team-game
# ---------------------------------------------------------------------------
def pbp_qb_games(f, season: int, current: int) -> dict:
    """{"week|team": {gsis: [name, dropbacks, qb_epa_sum]}} for one season (REG)."""
    cache = f.cache_dir / f"qbctx_pbp_{season}.json"
    age = 3 * 3600 if season >= current else 60 * 86400
    if cache.exists() and time.time() - cache.stat().st_mtime < age:
        return json.loads(cache.read_text())
    body, _ = _get(f"{NFLVERSE}/pbp/play_by_play_{season}.csv")
    out = aggregate_pbp(io.StringIO(body.decode("utf-8")))
    cache.write_text(json.dumps(out, separators=(",", ":")))
    return out


def aggregate_pbp(fh) -> dict:
    reader = csv.reader(fh)
    head = next(reader)
    col = {k: head.index(k) for k in head}

    def get(row, k):
        i = col.get(k)
        return row[i] if i is not None and i < len(row) else ""

    out: dict = defaultdict(dict)
    for row in reader:
        if get(row, "season_type") != "REG" or get(row, "qb_dropback") != "1":
            continue
        if get(row, "two_point_attempt") == "1" or get(row, "qb_spike") == "1":
            continue
        team = get(row, "posteam")
        qb = next((v for v in (get(row, "passer_id"), get(row, "passer_player_id"),
                               get(row, "rusher_player_id")) if v and v != "NA"), None)
        if not team or not qb:
            continue
        name = next((v for v in (get(row, "passer"), get(row, "passer_player_name"),
                                 get(row, "rusher_player_name")) if v and v != "NA"), "")
        epa = num(get(row, "qb_epa"), None)
        if epa is None:
            epa = num(get(row, "epa"))
        g = out[f"{get(row, 'week')}|{team}"].setdefault(qb, [name, 0, 0.0])
        g[1] += 1
        g[2] = round(g[2] + epa, 4)
    return dict(out)


def passing_points(r: dict, s: dict) -> float:
    """League passing points for one player-week row (no rushing: the receivers care
    about what the QB does with the ball)."""
    return (s.get("pass_yd", 0) * num(r.get("passing_yards")) + s.get("pass_td", 0) * num(r.get("passing_tds"))
            + s.get("pass_int", 0) * num(r.get("passing_interceptions"))
            + s.get("pass_2pt", 0) * num(r.get("passing_2pt_conversions"))
            + s.get("pass_sack", 0) * num(r.get("sacks_suffered"))
            + s.get("pass_cmp_40p", 0) * num(r.get("passing_40")))


def _when_key(when) -> str:
    return str(when).zfill(3) if isinstance(when, int) else when


# ---------------------------------------------------------------------------
# The model: plain data in, so tests can build it from synthetic records
# ---------------------------------------------------------------------------
class QBContext:
    """games:    {(season, week, team): {gsis: {"name", "db", "epa", "pts"}}} - played games only
       depth:    {season: [(when, team, gsis, name, rank)]}  when = ISO time (dated snapshot) or week (int)
       injuries: {season: [{"week", "team", "gsis_id", "report_status"}]}
       kickoffs: {(season, week, team): datetime}"""

    def __init__(self, games: dict, depth: dict, injuries: dict, kickoffs: dict, names: dict | None = None):
        self.games = games
        self.kickoffs = kickoffs
        self.team_games = defaultdict(list)    # team -> [(season, week)] sorted
        self.qb_games = defaultdict(list)      # gsis -> [(season, week, team, db, epa, pts)] sorted
        self.names = {}
        for (s, w, team), qbs in games.items():
            self.team_games[team].append((s, w))
            for g, v in qbs.items():
                self.qb_games[g].append((s, w, team, v["db"], v["epa"], v.get("pts", 0.0), v.get("fpts", 0.0)))
                if v.get("name"):
                    self.names[g] = v["name"]
        for v in self.team_games.values():
            v.sort()
        for v in self.qb_games.values():
            v.sort()
        self.depth = defaultdict(lambda: defaultdict(list))   # season -> team -> [(when, gsis, rank)]
        for s, rows in depth.items():
            for when, team, g, name, rank in rows:
                self.depth[s][team].append((when, g, rank))
                if name:
                    self.names[g] = name
        for by_team in self.depth.values():
            for v in by_team.values():
                v.sort(key=lambda x: (_when_key(x[0]), x[2]))
        self.status = {}
        self.reported = defaultdict(list)   # (season, week, team) -> the QBs on its report (the listed view only)
        for s, rows in injuries.items():
            for r in rows:
                if r.get("report_status"):
                    self.status[(s, int(r["week"]), r["gsis_id"])] = r["report_status"]
                    if r.get("team"):
                        self.reported[(s, int(r["week"]), r["team"])].append(r["gsis_id"])
        self.names.update(names or {})
        self._league = {}
        self._q, self._starter = {}, {}

    # ---- history before a week ------------------------------------------
    def _before(self, s: int, w: int):
        return lambda sw: sw[0] < s or sw[0] == s and sw[1] < w

    def team_history(self, team: str, s: int, w: int, n: int) -> list[tuple[int, int]]:
        """The team's last n games before (s, w), most recent first (this and last season)."""
        prior = [sw for sw in self.team_games.get(team, []) if (sw[0] < s or sw[0] == s and sw[1] < w) and sw[0] >= s - 1]
        return prior[::-1][:n]

    def game_starter(self, s: int, w: int, team: str) -> str | None:
        qbs = self.games.get((s, w, team)) or {}
        return max(qbs, key=lambda g: qbs[g]["db"]) if qbs else None

    def league_rate(self, s: int, w: int) -> tuple[float, float]:
        """League passing points and EPA per dropback, from last season and this season's earlier weeks."""
        key = (s, w)
        if key not in self._league:
            pts = epa = db = 0.0
            for (gs, gw, _), qbs in self.games.items():
                if gs == s - 1 or gs == s and gw < w:
                    for v in qbs.values():
                        pts += v.get("pts", 0.0); epa += v["epa"]; db += v["db"]
            self._league[key] = (pts / db, epa / db) if db else (0.38, 0.0)
        return self._league[key]

    def _own_games(self, g: str | None, s: int, w: int) -> list[tuple]:
        """His games with 10+ dropbacks before (s, w), most recent first (last two seasons too)."""
        return [x for x in self.qb_games.get(g or "", []) if (x[0] < s or x[0] == s and x[1] < w)
                and x[3] >= MIN_DROPBACKS and x[0] >= s - 2][::-1]

    def is_new(self, g: str | None, s: int, w: int) -> bool:
        """Under NEW_QB_STARTS games with MIN_DROPBACKS+ dropbacks before (s, w), any season on record."""
        n = 0
        for x in self.qb_games.get(g or "", []):
            if (x[0] < s or x[0] == s and x[1] < w) and x[3] >= MIN_DROPBACKS:
                n += 1
                if n >= NEW_QB_STARTS:
                    return False
        return True

    def form(self, g: str | None, s: int, w: int) -> dict:
        """Short-term form: his last 3 games against the 10 before them.
        qb_form      passing points per dropback, recent / baseline (1.0 = his normal), the recent
                     rate shrunk toward his baseline by FORM_SHRINK_DB dropbacks
        qb_form_pts  his league fantasy points per start (rushing included), recent / baseline,
                     shrunk by FORM_SHRINK_GAMES starts"""
        lp, _ = self.league_rate(s, w)
        games = self._own_games(g, s, w)
        fg = prior("FORM_GAMES")
        recent, base = games[:fg], games[fg:fg + FORM_BASE]
        if not recent or not lp:
            return {"qb_form": 1.0, "qb_form_pts": 1.0, "form_games": 0}
        bp = sum(x[5] for x in base); bd = sum(x[3] for x in base)
        k, k_form, k_games = prior("SHRINK_DB"), prior("FORM_SHRINK_DB"), prior("FORM_SHRINK_GAMES")
        b = (bp + k * prior("PRIOR", self.is_new(g, s, w) if DERIVED else None) * lp) / (bd + k)
        rp = sum(x[5] for x in recent); rd = sum(x[3] for x in recent)
        r = (rp + k_form * b) / (rd + k_form)
        fb = [x[6] for x in base]
        bf = sum(fb) / len(fb) if fb else None
        if bf and bf > 0:
            rf = (sum(x[6] for x in recent) + k_games * bf) / (len(recent) + k_games)
            fpts = rf / bf
        else:
            fpts = 1.0
        return {"qb_form": round(r / b, 3), "qb_form_pts": round(fpts, 3), "form_games": len(recent)}

    def quality(self, g: str | None, s: int, w: int) -> tuple[float, float, float]:
        """(quality ratio, EPA/dropback, dropbacks behind it) for QB g before (s, w)."""
        key = (g, s, w)
        if key not in self._q:
            self._q[key] = self._quality(g, s, w)
        return self._q[key]

    def _quality(self, g: str | None, s: int, w: int) -> tuple[float, float, float]:
        lp, le = self.league_rate(s, w)
        games = self._own_games(g, s, w)[:QUALITY_GAMES]
        pts = epa = db = 0.0
        for gs, _, _, d, e, p, _ in games:
            k = 1.0 if gs == s else PREV_SEASON_WEIGHT
            pts += k * p; epa += k * e; db += k * d
        new = self.is_new(g, s, w) if DERIVED else None
        k, ke = prior("SHRINK_DB"), prior("SHRINK_DB_EPA")
        ratio = (pts + k * prior("PRIOR", new) * lp) / (db + k) / lp if lp else 1.0
        e_db = (epa + ke * (le + prior("EPA_PRIOR", new))) / (db + ke) - le
        return ratio, e_db, db

    # ---- expected starter -------------------------------------------------
    def depth_order(self, team: str, s: int, w: int) -> tuple[list[str], bool]:
        """QBs on the depth chart as it stood before kickoff, best rank first, and
        whether that chart is a dated snapshot (2025+) rather than a weekly chart."""
        snaps = self.depth.get(s, {}).get(team, [])
        if not snaps:
            return [], False
        ko = self.kickoffs.get((s, w, team))
        cut = ko.strftime("%Y-%m-%dT%H:%M:%SZ") if isinstance(ko, datetime) else None
        # A weekly chart counts from its own week; a dated snapshot only if taken before kickoff.
        known = [when for when, _, _ in snaps
                 if (when <= w if isinstance(when, int) else cut is not None and when < cut)]
        latest = max(known, key=_when_key) if known else None
        if latest is None:
            return [], False
        chart = sorted((rank, g) for when, g, rank in snaps if when == latest)
        out = []
        for _, g in chart:
            if g not in out:
                out.append(g)
        return out, not isinstance(latest, int)

    def expected_starter(self, team: str, s: int, w: int) -> tuple[str | None, str]:
        key = (team, s, w)
        if key not in self._starter:
            self._starter[key] = self._expected_starter(team, s, w)
        return self._starter[key]

    def _expected_starter(self, team: str, s: int, w: int) -> tuple[str | None, str]:
        order, dated = self.depth_order(team, s, w)
        hist = self.team_history(team, s, w, 1)
        last = self.game_starter(hist[0][0], hist[0][1], team) if hist else None
        if order:
            for i, g in enumerate(order):
                if AV.expected_out(self.status.get((s, w, g))):
                    continue
                # Weekly charts (before 2025) lag: when QB1 there isn't the man who started the
                # team's last game this season and that man isn't ruled out, he usually starts
                # again (2020-2024: right 73 times to the chart's 42).
                if (i == 0 and not dated and last and last != g and hist[0][0] == s
                        and not AV.expected_out(self.status.get((s, w, last)))):
                    return last, "last game"
                return g, "depth chart" if i == 0 else "injury report"
        if hist:
            if last and not AV.expected_out(self.status.get((s, w, last))):
                return last, "last game"
            # last game's starter ruled out: next most dropbacks there
            qbs = self.games.get((hist[0][0], hist[0][1], team)) or {}
            for g2 in sorted(qbs, key=lambda x: -qbs[x]["db"]):
                if not AV.expected_out(self.status.get((s, w, g2))):
                    return g2, "injury report"
        return None, "none"

    def skipped(self, team: str, s: int, w: int) -> list[dict]:
        """Who the expected starter was chosen over, and on what basis: the QBs ahead of him who
        are expected out this week ([{"gsis", "name", "status"}], the order they were passed in).
        A read-only view of expected_starter for the QB-change alert (scripts/qb_changes.py): it
        never changes who starts. Empty when nobody was ruled out (he is the chart's QB1, or a
        weekly chart was overruled by last game's starter)."""
        g, source = self.expected_starter(team, s, w)
        order, _ = self.depth_order(team, s, w)

        def status(c):
            return self.status.get((s, w, c))
        if g in order and source != "last game":
            passed = order[:order.index(g)]              # the chart, down to him
        elif all(AV.expected_out(status(c)) for c in order):
            # No chart, or nobody left on it: the last game's QBs, most dropbacks first.
            hist = self.team_history(team, s, w, 1)
            qbs = (self.games.get((hist[0][0], hist[0][1], team)) or {}) if hist else {}
            by_db = sorted(qbs, key=lambda x: -qbs[x]["db"])
            passed = order + [c for c in (by_db[:by_db.index(g)] if g in by_db else by_db) if c not in order]
        else:
            passed = []
        return [{"gsis": c, "name": self.names.get(c, c), "status": status(c)}
                for c in passed if AV.expected_out(status(c))]

    def listed(self, team: str, s: int, w: int) -> list[dict]:
        """The team's QBs who carry a listing this week, whoever starts: its depth chart in order,
        then its last game's QBs, then anyone else on its report ([{"gsis", "name", "status"}]; the
        report's status, or Sleeper's once apply_live has merged a more serious one). Read-only,
        like skipped: the QB-change alert names last game's starter as out only when he is listed
        so (review, 2 Dec 2026), and reads whether Sleeper's QB1 is ruled out."""
        order, _ = self.depth_order(team, s, w)
        hist = self.team_history(team, s, w, 1)
        qbs = (self.games.get((hist[0][0], hist[0][1], team)) or {}) if hist else {}
        seen = order + [c for c in sorted(qbs, key=lambda x: -qbs[x]["db"]) if c not in order]
        seen += [c for c in self.reported.get((s, w, team), []) if c not in seen]
        return [{"gsis": c, "name": self.names.get(c, c), "status": self.status[(s, w, c)]}
                for c in seen if self.status.get((s, w, c))]

    # ---- the whole team-week -----------------------------------------------
    def team_week(self, team: str, s: int, w: int) -> dict:
        g, source = self.expected_starter(team, s, w)
        hist = self.team_history(team, s, w, WINDOW)
        starters = [self.game_starter(hs, hw, team) for hs, hw in hist]
        starts = sum(1 for x in starters if x and x == g)
        prev = starters[0] if starters else None
        new = 1 if g is not None and (prev != g or starts <= 2) else 0
        q, e, db = self.quality(g, s, w)
        # The QB play behind receivers' recent numbers: the team's last 4 games.
        recent = self.mix([(hs, hw, team) for hs, hw in hist[:RECENT_TEAM_GAMES]], s, w)
        recent_q, recent_e = recent or (q, e)
        return {"starter": self.names.get(g or "", g), "starter_gsis": g, "source": source,
                "new_qb": new, "starts_last6": starts, "prev_starter": self.names.get(prev or "", prev),
                "qb_quality": round(q, 3), "qb_epa": round(e, 3), "qb_dropbacks": round(db, 1),
                "quality_delta": round(q - recent_q, 3), "epa_delta": round(e - recent_e, 3),
                **self.form(g, s, w), "skipped": self.skipped(team, s, w), "listed": self.listed(team, s, w)}

    def mix(self, games: list[tuple[int, int, str]], s: int, w: int) -> tuple[float, float] | None:
        """Dropback-weighted (quality, EPA) of the QBs who played in these team games,
        each QB rated as known before (s, w)."""
        tot = qd = ed = 0.0
        for gs, gw, team in games:
            for qb, v in (self.games.get((gs, gw, team)) or {}).items():
                qq, ee, _ = self.quality(qb, s, w)
                tot += v["db"]; qd += v["db"] * qq; ed += v["db"] * ee
        return (qd / tot, ed / tot) if tot else None

    def player_delta(self, team: str, s: int, w: int, window: list[tuple[int, int, str]]) -> float | None:
        """Expected starter's quality minus the quality of the QBs in this player's own
        role window ([(season, week, team)] of his recent healthy games). Catches a
        receiver whose numbers came with a better QB than the one starting now, even when
        the team's last few games (which he missed) were already with the new QB."""
        g, _ = self.expected_starter(team, s, w)
        if g is None:
            return None
        then = self.mix(window, s, w)
        return None if then is None else round(self.quality(g, s, w)[0] - then[0], 3)


# ---------------------------------------------------------------------------
# Building it from the Universe (matrix.Universe)
# ---------------------------------------------------------------------------
def _depth_rows(f, season: int, current: int) -> list[tuple]:
    try:
        rows = f._csv(None, f"{NFLVERSE}/depth_charts/depth_charts_{season}.csv",
                      max_age=3 * 3600 if season >= current else 30 * 86400)
    except Exception:  # noqa: BLE001 - optional source: falls back to last game
        return []
    out = []
    for r in rows:
        if r.get("dt"):
            if r.get("pos_abb") == "QB":
                out.append((r["dt"], r["team"], r["gsis_id"], r.get("player_name", ""), int(num(r["pos_rank"], 9))))
        elif r.get("week") and r.get("position") == "QB" and r.get("formation") == "Offense" \
                and r.get("game_type") == "REG":
            out.append((int(r["week"]), r["club_code"], r["gsis_id"], r.get("full_name", ""),
                        int(num(r["depth_team"], 9))))
    return out


def build(f, raw: dict, schedule: list[dict], scoring: dict, current: int, seasons=None) -> QBContext:
    """raw: {season: {"player_weeks", "injuries"}} as in matrix.Universe.raw."""
    seasons = sorted(seasons or raw)
    games, depth, injuries, kickoffs, names = {}, {}, {}, {}, {}
    for g in schedule:
        s = int(g["season"])
        if s in seasons:
            ko = kickoff_utc(g)
            kickoffs[(s, int(g["week"]), g["home_team"])] = ko
            kickoffs[(s, int(g["week"]), g["away_team"])] = ko
    from model import total_points
    for s in seasons:
        pts, fpts = {}, {}
        for r in raw[s]["player_weeks"]:
            if r.get("season_type", "REG") == "REG" and r["position"] == "QB":
                pts[(int(r["week"]), r["player_id"])] = passing_points(r, scoring)
                fpts[(int(r["week"]), r["player_id"])] = total_points(r, scoring, "QB")
                names[r["player_id"]] = r["player_display_name"]
        try:
            pbp = pbp_qb_games(f, s, current)
        except Exception:  # noqa: BLE001
            pbp = None
        if pbp is not None:
            for key, qbs in pbp.items():
                wk, team = key.split("|")
                games[(s, int(wk), team)] = {g: {"name": v[0], "db": v[1], "epa": v[2], "pts": pts.get((int(wk), g), 0.0),
                                                 "fpts": fpts.get((int(wk), g), 0.0)}
                                             for g, v in qbs.items()}
        else:  # no play-by-play: dropbacks from weekly stats, no EPA
            for r in raw[s]["player_weeks"]:
                if r.get("season_type", "REG") == "REG" and r["position"] == "QB":
                    db = num(r["attempts"]) + num(r["sacks_suffered"])
                    if db:
                        games.setdefault((s, int(r["week"]), r["team"]), {})[r["player_id"]] = {
                            "name": r["player_display_name"], "db": db, "epa": 0.0, "pts": pts[(int(r["week"]), r["player_id"])],
                            "fpts": fpts[(int(r["week"]), r["player_id"])]}
        depth[s] = _depth_rows(f, s, current)
        injuries[s] = [r for r in raw[s]["injuries"] if r.get("position") == "QB"]
    return QBContext(games, depth, injuries, kickoffs, names)


_CACHE: dict = {}


def context_for(U) -> QBContext:
    import obj_cache   # keyed by U's identity, dropped when U is freed (a reused id never reads it)
    return obj_cache.get(_CACHE, U, lambda: build(U.f, U.raw, U.schedule, U.scoring, U.current))


def apply_live_status(ctx: QBContext, season: int, week: int, statuses: dict[str, str | None]) -> list[dict]:
    """Live boards: Sleeper's current QB statuses ({gsis: status}) merged into the week's
    report statuses. The nflverse report lags (out Wednesday to Friday) and game-day news and
    inactives reach Sleeper first, so the more serious of the two counts (status.py: a QB Sleeper
    lists NA, DNR, COV or NFI is ruled out like one on IR, so he is skipped). The expected starter,
    and everything built on it (his receivers' QB volume and catch rate in own_model, the
    QB-downgrade layer, qb_avail's chance of playing), follows on the same build.
    Returns [{"gsis", "report", "sleeper"}] for statuses Sleeper made more serious."""
    changed = []
    for g, st in statuses.items():
        new = AV.norm(st)
        old = ctx.status.get((season, week, g))
        if AV.severity(new) > AV.severity(old):
            ctx.status[(season, week, g)] = new
            changed.append({"gsis": g, "report": old, "sleeper": new})
    if changed:
        for k in [k for k in ctx._starter if k[1] == season and k[2] == week]:
            del ctx._starter[k]
    return changed


def apply_live(U, season: int, week: int, sleeper_players: dict) -> list[dict]:
    """apply_live_status from Sleeper's player table (QBs only, mapped to gsis ids)."""
    from sources import nflverse_team
    sts, meta = {}, {}
    for sid, sp in (sleeper_players or {}).items():
        if sp.get("position") == "QB" and sp.get("team"):
            g = U.id_map.get(sid)
            if g:
                sts[g] = sp.get("injury_status")
                meta[g] = {"team": nflverse_team(sp["team"]), "name": sp.get("full_name") or g}
    out = [{**c, **meta.get(c["gsis"], {})} for c in apply_live_status(context_for(U), season, week, sts)]
    seen = getattr(U, "qb_live_changes", {})
    seen[(season, week)] = seen.get((season, week), []) + out   # applying twice adds nothing
    U.qb_live_changes = seen
    return out


def out_starter(qc, season: int, wk: int, gsis: str, team: str) -> bool:
    """True for a QB who is ruled out or doubtful this week (status.expected_out: the report, or
    Sleeper's live status) but is his team's starter when healthy. Either:
      (a) with his own status left out he is this week's expected starter (the depth chart's first
          man who isn't ruled out, else the last game's starter), and not only because a man ahead
          of him is ruled out too (source "injury report": with the starter and his backup both
          out, the backup passed this test and got a starter's level), or
      (b) he was the expected starter, and not as an injury fill-in, for the team's last game he
          wasn't ruled out for (the last WINDOW team games): a dated depth chart can drop an
          injured starter down the order while he is out.
    A backup who is out is neither: the man ahead of him is (a)'s answer, and a fill-in's starts came
    from the injury report (b). A read-only question: his status is put back, nothing is cached,
    and nobody's expected starter changes. One rule for his later weeks (model.qb_out_starter,
    qb_ros) and for this week's value when he was hurt in the game just played (matrix.hurt_this_week)."""
    key = (season, wk, gsis)
    if not AV.expected_out(qc.status.get(key)):
        return False
    held = qc.status.pop(key)
    try:   # the same rule as everyone's expected starter, asked as if he were healthy (uncached)
        healthy, source = qc._expected_starter(team, season, wk)
    finally:
        qc.status[key] = held
    if healthy == gsis and source != "injury report":
        return True
    for s, w in qc.team_history(team, season, wk, WINDOW):
        if AV.expected_out(qc.status.get((s, w, gsis))):
            continue
        g, source = qc.expected_starter(team, s, w)
        return g == gsis and source != "injury report"
    return False


def qb_context(U, season: int, week: int) -> dict[str, dict]:
    """Expected QB situation for every team playing in (season, week), keyed by nflverse team."""
    ctx = context_for(U)
    teams = [k[2] for k in ctx.kickoffs if k[0] == season and k[1] == week]
    return {t: ctx.team_week(t, season, week) for t in sorted(teams)}


def player_delta(U, season: int, week: int, team: str, window: list[tuple[int, int, str]]) -> float | None:
    """Expected starter's quality minus that of the QBs behind one player's role window,
    window = [(season, week, team)] of the games his current role was measured on."""
    return context_for(U).player_delta(team, season, week, window)
