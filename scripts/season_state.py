"""Season rollover: off-season mode (backlog O1, D1/D2/D5/D6; reports/season_rollover_build.md).

Sleeper links a renewed league only backwards (`previous_league_id`), so a build on config.json's
league finds next season's league among the owner's leagues for season + 1
(`keepers.successor_league`). The season state comes from Sleeper alone:

- **in season**: config.json's league is not `complete`. Nothing here changes the board.
- **off-season**: the league is `complete`. The board still reads the finished season (its draft and
  keeps set every keeper's cost, unchanged rule), and once Sleeper has renewed the league it reads the
  renewed league's rosters and next season's traded picks and draft rounds. Keepers and Trades lead;
  This week, Waivers and Start/Sit say there are no games, with no lineup advice and no waiver bids.

config.json moves to the new league only once nflverse has next season's games (`config_switch_ready`);
until then the build stays on the finished league. Nothing here hard-codes a season or a setting.
"""
from __future__ import annotations

import math

HEADLINE = "Season over. Keepers are open."
OFF_VIEWS = ("keepers", "trades")          # the lead views, in order
REGULAR_LAST_WEEK = {2020: 17}             # NFL regular season length before the 18-game schedule


def regular_last_week(season: int) -> int:
    """The NFL regular season's last week (17 through 2020, 18 since)."""
    return REGULAR_LAST_WEEK.get(int(season), 17 if int(season) < 2021 else 18)


def detect(league: dict, successor: dict | None = None) -> dict | None:
    """The off-season state from Sleeper's league, or None in season (the board is untouched).
    successor: the renewed league (keepers.successor_league), or None while not renewed."""
    if str((league or {}).get("status")) != "complete":
        return None
    s = int(league["season"])
    nxt = successor if successor and str(successor.get("previous_league_id")) == str(league.get("league_id")) else None
    return {"mode": "offseason", "season": s, "next_season": s + 1, "headline": HEADLINE,
            "views": list(OFF_VIEWS), "renewed": nxt is not None,
            "next_league_id": (nxt or {}).get("league_id"), "next_status": (nxt or {}).get("status")}


def config_switch_ready(schedule: list[dict], next_season: int) -> bool:
    """True once nflverse has a scored game of next season: only then may config.json move to the
    renewed league (the build needs that season's stats)."""
    for g in schedule or []:
        if str(g.get("season")) == str(next_season) and str(g.get("home_score") or "").strip() not in ("", "NA", "None"):
            return True
    return False


def fit_window(league: dict, nfl_state: dict | None = None) -> tuple[int, int]:
    """(season, last graded week) for keepers_fit (D6): a complete league's season counts its whole
    regular season; one under way counts the weeks before Sleeper's current week."""
    s = int(league["season"])
    last = regular_last_week(s)
    if str(league.get("status")) == "complete":
        return s, last
    st = nfl_state or {}
    wk = 0
    if str(st.get("season")) == str(s):
        try:
            wk = int(st.get("week") or 0) - 1
        except (TypeError, ValueError):
            wk = 0
    wk = max(0, min(last, wk))
    # No graded week yet (just after the config switch): fit on the season before, complete (review, 22 Dec 2026).
    return (s, wk) if wk > 0 else (s - 1, regular_last_week(s - 1))


# ---------------------------------------------------------------------------
# Reading the renewed league
# ---------------------------------------------------------------------------
def renewed_inputs(f, state: dict) -> dict | None:
    """The renewed league's rosters, next season's traded picks and draft rounds (f: sources.Fetcher
    or anything with sleeper_cached). None before the renewal."""
    if not state or not state.get("renewed"):
        return None
    lid = state["next_league_id"]
    info = f.sleeper_cached(f"/league/{lid}", 3600) or {}
    did = info.get("draft_id")
    draft = f.sleeper_cached(f"/draft/{did}", 3600) if did else {}
    rounds = int(((draft or {}).get("settings") or {}).get("rounds") or 0) or None
    return {"rosters": f.sleeper_cached(f"/league/{lid}/rosters", 3600) or [],
            "traded_picks": f.sleeper_cached(f"/league/{lid}/traded_picks", 3600) or [],
            "rounds": rounds}


def roster_map(old: list[dict], new: list[dict]) -> dict:
    """{new roster_id: old roster_id}: the same owner, else the same roster id (Sleeper keeps both on
    a renewal). Sorted, so the same answer every run."""
    by_owner = {r.get("owner_id"): r["roster_id"] for r in sorted(old, key=lambda r: r["roster_id"]) if r.get("owner_id")}
    old_ids = {r["roster_id"] for r in old}
    out, used = {}, set()
    srt = sorted(new, key=lambda r: r["roster_id"])
    for r in srt:          # every owner match first, so an id fallback never takes a returning owner's team
        o = by_owner.get(r.get("owner_id")) if r.get("owner_id") else None
        if o is not None and o not in used:
            out[r["roster_id"]] = o
            used.add(o)
    for r in srt:
        if r["roster_id"] not in out and r["roster_id"] in old_ids and r["roster_id"] not in used:
            out[r["roster_id"]] = r["roster_id"]
            used.add(r["roster_id"])
    return out


def apply_renewal(inputs, renewed: dict | None) -> bool:
    """Puts the renewed league's rosters and next season's picks on the build's inputs, in the finished
    league's roster ids (every team-keyed input keeps working). Returns True when applied."""
    if not renewed or not renewed.get("rosters") or not getattr(inputs, "rosters", None):
        return False
    m = roster_map(inputs.rosters, renewed["rosters"])
    new_by_old = {m[r["roster_id"]]: r for r in renewed["rosters"] if r["roster_id"] in m}
    rosters = []
    for r in inputs.rosters:
        n = new_by_old.get(r["roster_id"])
        rosters.append({**r, "players": list((n or {}).get("players") or []),
                        "reserve": list((n or {}).get("reserve") or []), "starters": [],
                        "taxi": list((n or {}).get("taxi") or [])} if n else {**r, "players": [], "reserve": [], "starters": []})
    inputs.rosters = rosters
    mine = next((r for r in rosters if r["roster_id"] == inputs.roster_id), None)
    if mine is not None:
        inputs.roster_players = list(dict.fromkeys((mine.get("players") or []) + (mine.get("reserve") or [])))
        inputs.reserve = list(mine.get("reserve") or [])
        inputs.starters = []
    if isinstance(getattr(inputs, "waiver", None), dict):
        inputs.waiver = {**inputs.waiver, "rosters": rosters}
    tp = []
    for t in renewed.get("traded_picks") or []:
        o, h = m.get(t.get("roster_id")), m.get(t.get("owner_id"))
        if o is None or h is None:
            continue
        tp.append({**t, "roster_id": o, "owner_id": h, "previous_owner_id": m.get(t.get("previous_owner_id"))})
    ti = dict(getattr(inputs, "trade_inputs", None) or {})
    ti["traded_picks"] = sorted(tp, key=lambda t: (str(t.get("season")), int(t.get("round") or 0),
                                                   t["roster_id"], t["owner_id"]))
    if renewed.get("rounds"):
        ti["rounds"] = renewed["rounds"]
    inputs.trade_inputs = ti
    return True


# ---------------------------------------------------------------------------
# Off-season prospect context (D5)
# ---------------------------------------------------------------------------
def rookie_class_known(draft: dict, next_season: int) -> bool:
    """True once the draft inputs (keepers.draft_by_sleeper: {sleeper id: (year, overall)}) hold next
    season's rookies: the NFL draft is done, so free agency is too and next season's teams are set."""
    return any(v and v[0] == next_season for v in (draft or {}).values())


def next_teams(sleeper_players: dict, id_map: dict) -> dict:
    """{gsis: team} from Sleeper's player file (today's teams)."""
    out = {}
    for pid in sorted(sleeper_players or {}):
        g, t = (id_map or {}).get(pid), (sleeper_players[pid] or {}).get("team")
        if g and t:
            out[g] = t
    return out


def drafted_weights(draft: dict, sleeper_players: dict, next_season: int, max_pick: int, scale: float = 64.0) -> dict:
    """{(team, pos): weight}: next season's rookies drafted in the top max_pick, exp(-pick / scale) each
    (keepers.rookie_competition's rule on the build's inputs)."""
    out: dict = {}
    for pid in sorted(draft or {}):
        yr, ovr = draft[pid]
        sp = (sleeper_players or {}).get(pid) or {}
        if yr != next_season or ovr is None or ovr > max_pick or not sp.get("team"):
            continue
        k = (sp["team"], sp.get("position"))
        out[k] = out.get(k, 0.0) + math.exp(-ovr / scale)
    return out


def set_offseason_prospects(keepers_mod, hist, id_map: dict, season: int, sleeper_players: dict) -> bool:
    """Wires keepers.set_prospect_offseason (D5) once next season's rookie class is known; until then
    the prospect model keeps reading the fill. Returns True when set."""
    draft = (keepers_mod._PROSPECT.get("draft") or {})
    if not rookie_class_known(draft, season + 1):
        return False
    keepers_mod.set_prospect_offseason(hist, id_map, season, next_teams(sleeper_players, id_map),
                                       drafted_weights(draft, sleeper_players, season + 1, keepers_mod.ROOKIE_COMP_PICK))
    return True


# ---------------------------------------------------------------------------
# The board
# ---------------------------------------------------------------------------
def finish(board: dict, state: dict | None) -> dict:
    """Off-season: no lineup advice and no waiver bids; Keepers and Trades lead. In season: unchanged."""
    if not state:
        return board
    board["season_state"] = {k: state[k] for k in ("mode", "season", "next_season", "headline", "views", "renewed")}
    board["suggestions"] = []
    w = board.get("waivers")
    if isinstance(w, dict):
        board["waivers"] = {"season_over": HEADLINE}
    board.pop("start_sit", None)        # no games: no comparisons and no future lineups
    board.pop("future", None)
    return board
