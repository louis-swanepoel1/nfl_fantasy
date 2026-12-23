"""The wide prediction ledger: every rostered player on all the league's boards, plus the free agents any
board shows, frozen before kickoff (season review 2026, items 1 and 6: 29 graded player-weeks were too few).

The build writes data/ledger_wide.json beside the owner's ledger_board.json (never deployed), and
`ledger.update` records its rows in the week's ledger under "league" (the owner's board players stay in
"players", whose meaning is unchanged). Each row carries what the boards publish for him this week:

  exp_pts (value x chance of playing), healthy_pts (value if he plays), own_pts (our median), mean_pts (the
  mean, for sums), p_play, range (p10/p25/p50/p75/p90), sleeper_pts (Sleeper's line as served before his
  kickoff), own_model / own_fit / recipe (which model published it), the factor table through
  own_model.rank_safe (no rank input's value; factor keys and points, no display labels), the situational
  adjustments, and roster (a roster id, or "fa").

Point-in-time or nothing: a player whose game has kicked off gets no row from this build (the ledger keeps
his last pre-kickoff entry). The values are the ones the owner's board just used (ctx.matrix_values after
the owner's board), so no network call and no model run is added; on a fast team-news build the same
values exist, so the rows cost well under a second.

Who is written: every player on any roster (Sleeper /rosters: players, reserve, taxi), every free agent a
board shows (waiver targets, second look, players to gamble on, the plan's claims, K/DEF stream and switch
rows, the FLEX check's rows), and every player already in this week's ledger (so a free agent shown on
Tuesday keeps his last pre-kickoff version). Standard library only.

plan_n (owner, 17 Dec 2026: "Close it, honest K/DEF words"; reports/research_rival_demand.md, proposal 4): each
free agent's row counts the league boards whose waiver plan claims him this build (any step that adds him, a
board once), so real board counts can be tested against the league's claims next season. Ledger only: the
published boards never carry it (display.public_board strips it).
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import own_model as OM

LEDGER_WIDE = "ledger_wide.json"
FA = "fa"
RANGE_KEYS = ("p10", "p25", "p50", "p75", "p90")
# The free agents a board shows: waivers lists that carry a player id
FA_LISTS = ("targets", "second_look", "spikes", "returns_demoted")
# Role and status inputs the matrix row carries (matrix.live): status, final practice, depth-chart rank, committee
ROLE_KEYS = ("status", "practice", "depth_rank", "committee")


def _ts(s):
    if isinstance(s, datetime):
        return s
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def _iso(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if dt else None


def rostered(rosters) -> dict[str, int]:
    """{player id: roster id} for every player on any roster (players, reserve, taxi)."""
    out = {}
    for r in rosters or []:
        for k in ("players", "reserve", "taxi"):
            for pid in r.get(k) or []:
                if pid and pid != "0":
                    out.setdefault(str(pid), r["roster_id"])
    return out


def plan_adds(board: dict) -> set[str]:
    """The player ids a board's waiver plan adds (any step: a claim, a fallback, a free add)."""
    steps = (((board or {}).get("waivers") or {}).get("plan") or {}).get("steps") or []
    return {str((st.get("add") or {}).get("id")) for st in steps if (st.get("add") or {}).get("id") is not None}


def shown_free_agents(board: dict, by_name: dict | None = None) -> dict[str, list[str]]:
    """{player id: [where the board shows him]} for the free agents a board lists. by_name: {(name, pos):
    player id} for rows that carry no id (the FLEX check). Rostered players are filtered by the caller."""
    wv = (board or {}).get("waivers") or {}
    out: dict[str, list[str]] = {}

    def add(pid, where):
        if pid is None:
            return
        pid = str(pid)
        if pid and pid != "None" and where not in out.setdefault(pid, []):
            out[pid].append(where)

    for key in FA_LISTS:
        for r in wv.get(key) or []:
            add((r or {}).get("player_id"), key)
    for st in (wv.get("plan") or {}).get("steps") or []:
        add((st.get("add") or {}).get("id"), "plan")
    for key in ("kicker", "defense"):
        blk = wv.get(key) or {}
        for sub in ("stream", "pivot"):
            rows = blk.get(sub)
            for r in (rows if isinstance(rows, list) else [rows] if isinstance(rows, dict) else []):
                add((r or {}).get("player_id"), f"{key}_{sub}")
    for r in wv.get("fa_check") or []:
        add((by_name or {}).get((r.get("name"), r.get("pos"))), "fa_check")
    return out


def sleeper_store_line(store: dict | None, pid: str, kickoff, scoring: dict | None) -> float | None:
    """Sleeper's line from the pregame cache (actuals.PREGAME_FILE), only if served before his kickoff."""
    e = (store or {}).get(pid)
    ko = _ts(kickoff)
    if not e or not scoring or ko is None or not e.get("as_of") or _ts(e["as_of"]) >= ko:
        return None
    st = e.get("stats") or {}
    if not any(k in st for k in ("pts_ppr", "pts_std", "pts_half_ppr")):
        return None
    return round(sum(v * scoring[k] for k, v in st.items() if k in scoring and isinstance(v, (int, float))), 1)


def table(factors):
    """The factor table as the ledger keeps it for a wide row: own_model.rank_safe (no rank input's value),
    without the display labels (the factor key names each row; a third of the file's size)."""
    safe = OM.rank_safe(factors)
    return None if safe is None else [{k: v for k, v in c.items() if k != "label"} if isinstance(c, dict) else c
                                      for c in safe]


def value_entry(m: dict, *, name, pos, team, opp, kickoff_utc, roster, range_fn=None, adjust_fn=None,
                switch: dict | None = None, sleeper_fallback: float | None = None) -> dict | None:
    """One ledger row from a player's matrix value (ctx.matrix_values[pid]), as model.build_board turns it into
    a board row: the factor table through own_model.rank_safe."""
    if not m or m.get("healthy") is None:
        return None
    healthy = round(m["healthy"], 1)
    mean = round(m.get("mean", m["healthy"]), 1)
    exp = round(m["value"], 1) if m.get("value") is not None else round(m["healthy"] * m.get("p_play", 1.0), 1)
    e = {"name": name, "pos": pos, "team": team, "opp": opp, "kickoff_utc": kickoff_utc, "roster": roster,
         "exp_pts": exp, "healthy_pts": healthy, "mean_pts": mean, "p_play": m.get("p_play"),
         "own_pts": None if m.get("own") is None else round(m["own"], 1),
         "sleeper_pts": None if m.get("sleeper") is None else round(m["sleeper"], 1),
         "matrix": {"intercept": m.get("intercept"), "factors": table(m.get("factors"))},
         "own_fit": m.get("fit")}
    if e["sleeper_pts"] is None and sleeper_fallback is not None:
        e["sleeper_pts"], e["sleeper_src"] = sleeper_fallback, "pregame_cache"
    e["own_model"] = (switch or {}).get(pos) if switch else None
    if m.get("recipe"):
        e["own_model"], e["recipe"] = "blend", m["recipe"]
        if m.get("lean") is not None:
            e["lean"], e["median_raw"] = m["lean"], m.get("median_raw")
        if m.get("trig") is not None:
            e["trig"] = m["trig"]
        if m.get("hi_line"):
            e["hi_line"] = m["hi_line"]
    if m.get("p_basis"):
        e["p_basis"] = m["p_basis"]
    for k in ROLE_KEYS:                       # role and status inputs as the row saw them (before kickoff)
        if m.get(k) is not None:
            e[k] = m[k]
    if range_fn is not None:
        try:
            r = range_fn(pos, mean, m.get("p_play", 1.0), exp, healthy)
            if r:
                e["range"] = {k: r.get(k) for k in RANGE_KEYS if k in r}
        except Exception:  # noqa: BLE001  (no range rather than no row)
            pass
    if adjust_fn is not None:
        try:
            e["adjustments"] = adjust_fn(m)
        except Exception:  # noqa: BLE001
            pass
    return e


class Collector:
    """The rows one build records, made from the owner's board's values (snapshot) and extended with the free
    agents each other team's board shows. Every method fails softly: the board never depends on it."""

    def __init__(self, ctx, inp, board: dict, now: datetime | None = None, prior_ids=(), store=None):
        import model
        import sim
        from sources import iso, nflverse_team
        self.now = now or inp.now or datetime.now(timezone.utc)
        self.season, self.week = inp.season, inp.week
        self.generated_at = board.get("generated_at") or iso(self.now)
        self.owner_rid = (board.get("team") or {}).get("roster_id", inp.roster_id)
        self.values = dict(getattr(ctx, "matrix_values", None) or {})     # this week's numbers, as published
        self.sps = inp.sleeper_players or {}
        self.games = {t: g for (t, w), g in ctx.cur.games.items() if w == inp.week}
        self.switch = ((board.get("model") or {}).get("matrix") or {}).get("own_switch") or {}
        self.scoring = (inp.league or {}).get("scoring_settings") or {}
        self.store = store
        self.roster = rostered(list(inp.rosters or (inp.waiver or {}).get("rosters") or []))
        self.shown: dict[str, list[str]] = {}
        self.plan_n: dict[str, int] = {}          # player id -> boards whose plan claims him (plan_adds)
        self.boards_n = 0
        self.rows: dict[str, dict] = {}
        self._nflverse_team, self._name = nflverse_team, model.player_name
        self._range = lambda pos, mean, pp, shown, healthy: sim.published_range(pos, mean, pp, shown=shown,
                                                                                healthy=healthy)
        self._adjust = lambda m: model.adjustments(m["factors"], m["healthy"], m)
        self._by_name = None
        self.add_board(board)
        for pid in list(self.roster) + [str(p) for p in prior_ids]:
            self._row(pid)

    def by_name(self) -> dict:
        if self._by_name is None:
            self._by_name = {}
            for pid in self.values:
                sp = self.sps.get(pid) or {}
                pos = sp.get("position") or ("DEF" if str(pid).isalpha() else None)
                self._by_name.setdefault((self._name(pid, sp), pos), pid)
        return self._by_name

    def add_board(self, board: dict) -> None:
        """The free agents one team's board shows (any team's), with their rows, and that team's start/sit call
        and slot for each of its players (graded league-wide: season review item 8)."""
        rid = (board.get("team") or {}).get("roster_id")
        self.boards_n += 1
        for pid in plan_adds(board):
            self.plan_n[pid] = self.plan_n.get(pid, 0) + 1
        for p in board.get("players") or []:
            pid = str(p.get("id"))
            self._row(pid)
            if pid in self.rows and p.get("suggested") is not None and self.roster.get(pid) == rid:
                self.rows[pid].update(suggested=p["suggested"], slot=p.get("slot"))
        for pid, where in shown_free_agents(board, self.by_name()).items():
            if pid in self.roster:
                continue
            seen = self.shown.setdefault(pid, [])
            seen += [w for w in where if w not in seen]
            self._row(pid)
        board_weights(self.__dict__.setdefault("weights", {}), board)

    def _row(self, pid: str) -> None:
        if pid in self.rows:
            return
        m = self.values.get(pid)
        if not m:
            return
        sp = self.sps.get(pid) or {}
        pos = sp.get("position") or ("DEF" if str(pid).isalpha() else None)
        team = self._nflverse_team(sp.get("team") or (pid if pos == "DEF" else None))
        g = self.games.get(team)
        if not g or not g.get("kickoff"):
            return                                  # on bye or no game: nothing to grade
        ko = _ts(g["kickoff"])
        if ko <= self.now:
            return                                  # kicked off: point-in-time or nothing
        e = value_entry(m, name=self._name(pid, sp), pos=pos, team=team, opp=g.get("opp"),
                        kickoff_utc=_iso(ko), roster=self.roster.get(pid, FA), range_fn=self._range,
                        adjust_fn=self._adjust, switch=self.switch,
                        sleeper_fallback=(sleeper_store_line(self.store, pid, ko, self.scoring)
                                          if m.get("sleeper") is None else None))
        if e:
            self.rows[pid] = e

    def doc(self) -> dict:
        rows = {pid: (dict(r, plan_n=self.plan_n.get(pid, 0), plan_boards=self.boards_n) if r.get("roster") == FA
                      else r) for pid, r in self.rows.items()}
        return {"season": self.season, "week": self.week, "generated_at": self.generated_at,
                "owner_roster_id": self.owner_rid, "rows": rows,
                "shown": {pid: w for pid, w in self.shown.items() if pid in self.rows}}

    def write(self, path: Path) -> None:
        doc = self.doc()
        if getattr(self, "weights", None):
            doc["weights"] = self.weights           # team_weight's per-team tables (board_weights)
        Path(path).write_text(json.dumps(doc, separators=(",", ":")))


def board_weights(book: dict, board: dict) -> None:
    """Per-team weight logging (owner, 23 Dec 2026: "Flat now, log per-team"; reports/redo_r5_team_weight.md section 4):
    book[roster id] = team_weight.ledger_entry(board): the "team" table (week_table) and the top add and drop under
    "today", "flat" and "team" (plan_alt), so 2027 grades the per-team weight on the real planner. Ledger only (the
    wide doc's "weights"); a failure logs nothing and never costs the rows."""
    rid = (board.get("team") or {}).get("roster_id")
    if rid is None:
        return
    try:
        import team_weight
        e = team_weight.ledger_entry(board)
    except Exception as ex:  # noqa: BLE001
        print(f"team weight logging skipped for {rid}: {type(ex).__name__}: {ex}")
        return
    if e:
        book[str(rid)] = e


def prior_ids(ledger_dir, season: int, week: int) -> list[str]:
    """Players this week's ledger already holds in its wide section (they keep their last pre-kickoff version)."""
    if not ledger_dir:
        return []
    import ledger
    try:
        rec = ledger.load(Path(ledger_dir), season, week) or {}
    except (OSError, ValueError):
        return []
    return list((rec.get("league") or {}).keys())


def pregame_store(season: int, week: int) -> dict:
    """The cache of Sleeper's lines as served before each kickoff (actuals.PREGAME_FILE), or {}."""
    try:
        import actuals
        from sources import CACHE
        p = CACHE / actuals.PREGAME_FILE.format(season=season, week=week)
        return json.loads(p.read_text()) if p.exists() else {}
    except Exception:  # noqa: BLE001
        return {}
