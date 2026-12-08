"""Next season's draft board (owner, 7 Dec 2026; BACKLOG.md §3 "Next season's draft board in More").

board["draft"]: every player in Sleeper's next-season PPR ADP order, with the expert rank as the small
number, our own next-season value one tap away, each team's likely keepers marked, and my pick slots
as dividers from the draft order the current standings would give.

Display only. Nothing here feeds a value, a bid, a keeper verdict or a model input: the ADP and the
expert rank are market numbers, shown on this board alone (5 Dec rule: expert ranks stay out of the
model). Sleeper's ADP payload carries its projected points too; they are stripped on fetch and never
cached, recorded or shown.

Pieces (each a pure function, tested offline in tests/test_draft_board.py):
  parse_adp        Sleeper /projections/nfl/{season} records -> ADP fields only.
  fetch_adp        the six position files, stripped, cached (.cache/sleeper_adp_<season>.json).
  record_adp       a dated copy of each new ADP state (the ledger when LEDGER_DIR is set, else .cache).
  expert_ranks     FantasyPros via DynastyProcess (db_fpecr_latest.csv): the redraft preseason list
                   once it exists for next season, else dynasty overall; matched by the ID map.
  final_places     the order the league finishes in: standings, then bracket results as they come.
  draft_slots      the draft order that finish gives (reverse finish: last place picks first).
  pick_table       every pick of next season's draft, with traded picks applied.
  place_keepers    each team's likely keepers (keepers.team_keepers) on the pick they use.
  our_values       our next-season value for every listed player (keepers.player_row: the keeper fit).

The draft-order rule and its evidence: reports/draft_board_build.md.
"""
from __future__ import annotations

import csv
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import lineup as LU
from keepers import CARRY_MIN_GAMES

ROOT = Path(__file__).resolve().parent.parent
SLEEPER_ROOT = "https://api.sleeper.app"
LAST_POS = ("K", "DEF")                 # drafters take them last, whatever their points over replacement
ADP_POS = ("QB", "RB", "WR", "TE", "K", "DEF")
# Kept from Sleeper's payload: the ADP fields alone (every projected stat and points field is dropped).
ADP_FIELDS = ("adp_ppr", "adp_half_ppr", "adp_std", "adp_2qb", "adp_dynasty_ppr", "adp_rookie")
MAIN = "adp_ppr"          # the league is full PPR
NO_ADP = 999.0            # Sleeper's "not drafted" value
ADP_MAX_AGE = 12 * 3600   # seconds a cached ADP file is reused
ECR_URL = "https://raw.githubusercontent.com/dynastyprocess/data/master/files/db_fpecr_latest.csv"
ID_MAP_URL = "https://raw.githubusercontent.com/dynastyprocess/data/master/files/db_playerids.csv"
ECR_KEEP = ("fp_page", "page_type", "id", "pos", "team", "ecr", "scrape_date")
PRE_PAGE = "ppr-cheatsheets"      # FantasyPros redraft preseason (ecr_hist.PRE_PAGE)
DYN_PAGE = "dynasty-overall"
LIKELY_SHOWN = 3                  # players named as likely there at each of my picks
ORDER_RULE = ("Draft order is the reverse of the final finish: the toilet bowl's last-place team picks 1st, "
              "the champion 12th. Until the brackets are played, the finish is the standings (wins, then "
              "points for), so it moves after each finished week.")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _num(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v == v else None


# ---------------------------------------------------------------------------
# 1. ADP (Sleeper), stripped to the ADP fields on fetch
# ---------------------------------------------------------------------------
def parse_adp(records: list[dict]) -> dict:
    """{player id: {"pos", "team", "name", "adp": {field: value}, "updated": ms}} from Sleeper's season
    projection records. Only ADP_FIELDS under NO_ADP are kept; a player with no PPR ADP is left out.
    Every projected-points and stat field is dropped here, before anything is cached."""
    out = {}
    for r in records or []:
        pid = r.get("player_id")
        stats = r.get("stats") or {}
        adp = {k: float(stats[k]) for k in ADP_FIELDS if _num(stats.get(k)) is not None and float(stats[k]) < NO_ADP}
        if not pid or MAIN not in adp:
            continue
        p = r.get("player") or {}
        name = " ".join(x for x in (p.get("first_name"), p.get("last_name")) if x) or pid
        prev = out.get(pid)
        if prev and prev["adp"][MAIN] <= adp[MAIN]:
            continue
        out[pid] = {"pos": p.get("position") or ("DEF" if str(pid).isalpha() else None),
                    "team": r.get("team") or p.get("team"), "name": name, "adp": adp,
                    "updated": int(r.get("updated_at") or r.get("last_modified") or 0)}
    return out


def _download(url: str):
    from sources import _get
    body, _ = _get(url)
    return json.loads(body)


def fetch_adp(cache_dir: Path, season: int, now: datetime | None = None, get=None,
              max_age: float = ADP_MAX_AGE) -> dict:
    """{"season", "fetched_at", "updated", "players": parse_adp(...)} for `season`'s draft: the six
    position files of Sleeper's season projections, ordered by PPR ADP, stripped on fetch and cached
    (.cache/sleeper_adp_<season>.json, ADP fields only). A fresh cache is reused; a failed fetch falls
    back to any cached copy (its fetch time says how old)."""
    now = now or _now()
    get = get or _download
    path = Path(cache_dir) / f"sleeper_adp_{season}.json"
    cached = None
    if path.exists():
        try:
            cached = json.loads(path.read_text())
        except (OSError, ValueError):
            cached = None
    if cached and now.timestamp() - path.stat().st_mtime < max_age:
        return cached
    try:
        recs = []
        for pos in ADP_POS:
            recs += get(f"{SLEEPER_ROOT}/projections/nfl/{season}?season_type=regular"
                        f"&position%5B%5D={pos}&order_by={MAIN}") or []
        players = parse_adp(recs)
    except Exception:  # noqa: BLE001
        if cached:
            return cached
        raise
    upd = max((p["updated"] for p in players.values()), default=0)
    out = {"season": season, "fetched_at": _iso(now),
           "updated": _iso(datetime.fromtimestamp(upd / 1000, timezone.utc)) if upd else None,
           "players": players}
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(out, separators=(",", ":")))
    except OSError:
        pass
    return out


def record_adp(adp: dict, path: Path, now: datetime | None = None) -> bool:
    """A dated copy of the ADP for history (point-in-time later): {"season", "fields", "snapshots":
    [{"first_seen", "fetched_at", "updated", "adp": {player id: [ADP_FIELDS values]}}]}. A snapshot is
    added only when the ADP differs from the last one recorded (first sighting wins, as the ledger's
    rank scrapes). Returns True when one was added."""
    now = now or _now()
    path = Path(path)
    rec = {"season": adp.get("season"), "fields": list(ADP_FIELDS), "snapshots": []}
    if path.exists():
        try:
            rec = json.loads(path.read_text())
        except (OSError, ValueError):
            pass
    vals = {pid: [p["adp"].get(k) for k in ADP_FIELDS] for pid, p in sorted((adp.get("players") or {}).items())}
    if not vals or (rec["snapshots"] and rec["snapshots"][-1].get("adp") == vals):
        return False
    rec["snapshots"].append({"first_seen": _iso(now), "fetched_at": adp.get("fetched_at"),
                             "updated": adp.get("updated"), "adp": vals})
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec, separators=(",", ":"), sort_keys=True))
    return True


def history_path(cache_dir: Path, season: int, next_season: int, ledger_dir=None) -> Path:
    """Where record_adp writes: <ledger>/<season>/adp_<next>.json in CI (the ledger branch commits it),
    else .cache/sleeper_adp_hist_<next>.json."""
    if ledger_dir:
        return Path(ledger_dir) / str(season) / f"adp_{next_season}.json"
    return Path(cache_dir) / f"sleeper_adp_hist_{next_season}.json"


# ---------------------------------------------------------------------------
# 2. Expert rank (FantasyPros via DynastyProcess), matched by the ID map
# ---------------------------------------------------------------------------
def _page(r: dict) -> str:
    return (r.get("fp_page") or "").replace("/nfl/rankings/", "").replace(".php", "").strip("/")


def expert_ranks(rows: list[dict], fp2sl: dict, next_season: int) -> dict | None:
    """{"list", "label", "scrape_date", "ranks": {Sleeper id: {"rank", "pos_rank"}}} from the latest
    FantasyPros file. The redraft preseason list (ppr-cheatsheets) once it is scraped in next season's
    year; until then dynasty overall, the only next-season list. Players are matched through the
    DynastyProcess ID map (fp2sl: FantasyPros id -> Sleeper id), never by name; a defense by team."""
    from features import ecr_team
    by = {PRE_PAGE: [], DYN_PAGE: []}
    for r in rows or []:
        pg = _page(r)
        if pg in by and _num(r.get("ecr")) is not None:
            by[pg].append(r)
    pre = [r for r in by[PRE_PAGE] if str(r.get("scrape_date") or "")[:4] == str(next_season)]
    if pre:
        use, kind, label = pre, "redraft", f"FantasyPros {next_season} redraft PPR (preseason)"
    elif by[DYN_PAGE]:
        use, kind, label = by[DYN_PAGE], "dynasty", "FantasyPros dynasty overall (no redraft list yet)"
    else:
        return None
    date = max(str(r.get("scrape_date") or "") for r in use) or None
    use = sorted((r for r in use if str(r.get("scrape_date") or "") == date), key=lambda r: _num(r["ecr"]))
    ranks, pos_n = {}, {}
    for i, r in enumerate(use, 1):
        pos = "DEF" if r.get("pos") in ("DST", "DEF") else r.get("pos")
        pid = ecr_team(r.get("team")) if pos == "DEF" else fp2sl.get(str(r.get("id")))
        pos_n[pos] = pos_n.get(pos, 0) + 1
        if pid and pid not in ranks:
            ranks[pid] = {"rank": i, "pos_rank": f"{pos}{pos_n[pos]}"}
    return {"list": kind, "label": label, "scrape_date": date, "ranks": ranks}


def fp_to_sleeper(id_rows) -> dict:
    from ecr_hist import fp_to_sleeper as f2s
    return f2s(id_rows)


# ---------------------------------------------------------------------------
# 3. Draft order: standings, then bracket results; traded picks
# ---------------------------------------------------------------------------
def standings(rosters: list[dict]) -> list:
    """Roster ids, best first: wins (median wins included, as Sleeper counts them; a tie half),
    then points for. The league odds' rank_now uses the same order."""
    def key(r):
        s = r.get("settings") or {}
        w = (s.get("wins") or 0) + 0.5 * (s.get("ties") or 0)
        pf = (s.get("fpts") or 0) + (s.get("fpts_decimal") or 0) / 100.0
        return (-w, -pf, r["roster_id"])
    return [r["roster_id"] for r in sorted(rosters, key=key)]


def weeks_played(rosters: list[dict], median: bool) -> int:
    g = max(((r.get("settings") or {}).get("wins", 0) + (r.get("settings") or {}).get("losses", 0)
             + (r.get("settings") or {}).get("ties", 0) for r in rosters), default=0)
    return g // 2 if median else g


def _decided(bracket) -> dict:
    """{place game p: (w, l)} for the bracket's played place games (Sleeper's `p` 1, 3, 5)."""
    return {int(m["p"]): (m["w"], m["l"]) for m in bracket or [] if m.get("p") and m.get("w") and m.get("l")}


def final_places(order: list, n_playoff: int, winners: list | None = None, losers: list | None = None) -> tuple[dict, str]:
    """({roster id: projected final place, 1 = champion}, basis). The top n_playoff of the standings
    (`order`, best first) fill places 1..n_playoff, the rest the places below. A played place game
    fixes its two places: winners bracket p=k gives its w place k and its l place k+1; losers bracket
    (the toilet bowl, where Sleeper's `w` is the team that lost its way on) p=k gives its w last place
    less k-1 and its l the place above. Teams no played game has placed keep their standings order in
    the places left in their group. basis: "standings", "brackets" or "standings and brackets"."""
    n = len(order)
    in_wb = {t for m in winners or [] for t in (m.get("t1"), m.get("t2")) if isinstance(t, int)}
    if len(in_wb) == n_playoff:
        top = [t for t in order if t in in_wb]
    else:
        top = order[:n_playoff]
    bottom = [t for t in order if t not in top]
    place = {}
    for p, (w, l) in _decided(winners).items():
        place[w], place[l] = p, p + 1
    for p, (w, l) in _decided(losers).items():
        place[w], place[l] = n + 1 - p, n - p
    fixed = len(place)
    for group, places in ((top, range(1, n_playoff + 1)), (bottom, range(n_playoff + 1, n + 1))):
        free = [x for x in places if x not in place.values()]
        for t, x in zip([t for t in group if t not in place], free):
            place[t] = x
    basis = "standings" if not fixed else "brackets" if fixed == n else "standings and brackets"
    return place, basis


def draft_slots(place: dict) -> dict:
    """{slot: roster id}: last place picks first (ORDER_RULE)."""
    n = len(place)
    return {n + 1 - x: t for t, x in place.items()}


def pick_table(slots: dict, rounds: int, traded_picks: list | None, season: int,
               kind: str = "snake", reversal_round: int = 0) -> list[dict]:
    """Every pick of `season`'s draft: [{"overall", "round", "in_round", "label", "orig", "holder"}],
    in draft order. orig: the roster whose pick it is by the order; holder: who has it now
    (/league/{id}/traded_picks: roster_id = original owner, owner_id = holder). Snake by default;
    Sleeper's reversal_round flips the direction from that round on."""
    n = len(slots)
    holder = {}
    for t in traded_picks or []:
        if str(t.get("season")) == str(season):
            holder[(int(t["round"]), t.get("roster_id"))] = t.get("owner_id")
    out = []
    for rnd in range(1, rounds + 1):
        fwd = True
        if kind == "snake":
            fwd = (rnd % 2 == 1) != (bool(reversal_round) and rnd >= reversal_round)
        order = list(range(1, n + 1)) if fwd else list(range(n, 0, -1))
        for i, slot in enumerate(order, 1):
            orig = slots[slot]
            out.append({"overall": (rnd - 1) * n + i, "round": rnd, "in_round": i, "label": f"{rnd}.{i:02d}",
                        "orig": orig, "holder": holder.get((rnd, orig), orig)})
    return out


def place_keepers(picks: list[dict], keepers_by_team: dict) -> list[dict]:
    """Marks the pick each likely keeper uses (pick["keeper"] = player id): his team's pick in the round
    keepers.team_keepers gave him ("round": a second keeper on a one-pick round has already moved a
    round there), the latest one it holds in that round when it holds two. keepers_by_team: {roster id:
    [{"id", "round"}]}. Returns the keepers with no such pick left (none when the table checked picks)."""
    unplaced = []
    for rid, ks in keepers_by_team.items():
        for k in ks:
            cand = [p for p in picks if p["holder"] == rid and p["round"] == k["round"] and not p.get("keeper")]
            if not cand:
                unplaced.append({"roster_id": rid, **k})
                continue
            max(cand, key=lambda p: p["overall"])["keeper"] = k["id"]
    return unplaced


def my_picks(picks: list[dict], me, pool: list[str], names: dict | None = None) -> list[dict]:
    """My picks as dividers on the board: [{"overall", "round", "label", "via"?, "keeper"?, "after",
    "likely"}]. after: how many non-keeper players go before it (the picks before it that no keeper
    uses); likely: the next LIKELY_SHOWN of them. pool: non-keeper player ids in the board's order
    (board_order: expert rank, then ADP). A keeper pick has no likely list."""
    names = names or {}
    out, used = [], 0
    for p in picks:
        if p["holder"] == me:
            x = {"overall": p["overall"], "round": p["round"], "label": p["label"], "after": used}
            if p["orig"] != me:
                x["via"] = names.get(p["orig"], f"Roster {p['orig']}")
            if p.get("keeper"):
                x["keeper"] = p["keeper"]
            else:
                x["likely"] = pool[used:used + LIKELY_SHOWN]
            out.append(x)
        if not p.get("keeper"):
            used += 1
    return out


# ---------------------------------------------------------------------------
# 4. Our next-season value for every listed player (the keeper fit, free agents included)
# ---------------------------------------------------------------------------
NO_NUMBER = "No {season} games: no number until he plays"
NO_POS = "Not valued at his listed position"
FEW_GAMES = "Only {games} game{s} this season: no number from us yet"
# A row with fewer games than this gets no rank. It is keepers.CARRY_MIN_GAMES: the carryover is fitted
# on players with 4+ games, and below that the keeper model only shrinks points a game toward zero
# (reports/research_keeper_fewgames.md: 1-3 games error 6.5 even after the shrink; 4-6 games error 14.3
# against 17.5 at 7+, so 4+ is as good as any). A prospect-model row (`basis`) is fitted on any games
# and keeps its number.
MIN_GAMES = CARRY_MIN_GAMES


def replacement_levels(slots: list[str], teams: int, pool: dict) -> dict:
    """{pos: projected points of the best player left once every team has set its lineup}.
    pool: {id: (pos, proj_pts)}. Every team's starting slots (the league's, FLEX shared by value
    through lineup.pick) are filled from the pool; the replacement at a position is the best player
    nobody starts. A position with no one left, or no slot at all, reads 0 or the pool's best."""
    ids = sorted(pool, key=lambda i: (-pool[i][1], i))
    pos = [pool[i][0] for i in ids]
    pts = [pool[i][1] for i in ids]
    taken = {i for i in LU.pick(list(slots) * teams, pos, pts) if i >= 0}
    out: dict = {}
    for k, (ps, v) in enumerate(zip(pos, pts)):
        if k not in taken and ps not in out:
            out[ps] = v
    for ps in set(pos):
        if ps not in out:
            out[ps] = 0.0
        if not any(ps in LU.eligible(sl) for sl in slots):
            out[ps] = max(pts)          # nobody starts this position: no value over the best player
    return out


def our_values(ids: list[str], rostered_rows: dict, row_fn, slots: list[str], teams: int) -> dict:
    """{player id: {"rank", "pos_rank", "proj_pts", "vor", "par", "sd", "games", "basis"?, "keep_round"?} or {"none": why}}.
    rostered_rows: {player id: keepers row on his roster}; row_fn(pid) -> keepers.player_row for a free
    agent (roster None) or None. A player with no games this season and no prospect basis has no number,
    and one with under MIN_GAMES games none either (no rank, a reason).
    rank: a draft order, by vor = projected points - the replacement level at his position for THIS
    league's lineup (replacement_levels: slots = roster_positions' starting slots, teams); K and DEF
    after everyone else. par is the keeper fit's own number (floored, a keeper quantity) and no longer
    orders anything here. pos_rank by projected points."""
    slots = LU.starting_slots(slots)
    if not slots:
        raise ValueError("no roster_positions: no replacement level")
    vals = {}
    for pid in ids:
        row = rostered_rows.get(pid)
        if row is None:
            row = row_fn(pid)
        if row is None:
            vals[pid] = {"none": NO_POS}
            continue
        games = int(row.get("games") or 0)
        if not games and not row.get("basis"):
            vals[pid] = {"none": NO_NUMBER}
            continue
        if games < MIN_GAMES and not row.get("basis"):
            vals[pid] = {"none": FEW_GAMES.replace("{games}", str(games)).replace("{s}", "" if games == 1 else "s")}
            continue
        v = {"proj_pts": row["proj_pts"], "par": row["par"], "sd": row.get("sd_proj"), "pos": row["pos"],
             "games": games}
        if row.get("basis"):
            v["basis"] = row["basis"]
        if pid in rostered_rows and row.get("keep_round"):
            v["keep_round"] = row["keep_round"]
        vals[pid] = v
    valued = [p for p, v in vals.items() if "par" in v]
    repl = replacement_levels(slots, teams, {p: (vals[p]["pos"], vals[p]["proj_pts"]) for p in valued})
    for p in valued:
        vals[p]["vor"] = round(vals[p]["proj_pts"] - repl.get(vals[p]["pos"], 0.0), 1)
    ranked = sorted(valued, key=lambda p: (vals[p]["pos"] in LAST_POS, -vals[p]["vor"], -vals[p]["proj_pts"], p))
    for i, p in enumerate(ranked, 1):
        vals[p]["rank"] = i
    by_pos: dict = {}
    for p in sorted(ranked, key=lambda p: (-vals[p]["proj_pts"], p)):
        pos = vals[p].pop("pos")
        by_pos[pos] = by_pos.get(pos, 0) + 1
        vals[p]["pos_rank"] = f"{pos}{by_pos[pos]}"
    return vals


# ---------------------------------------------------------------------------
# The block
# ---------------------------------------------------------------------------
def league_part(inp, kc: dict, adp: dict, experts: dict | None, brackets: dict, draft_info: dict,
                row_fn=None) -> dict:
    """The league-wide part (one per build): the ADP list with expert ranks, our values, every team's
    likely keepers on their picks and the projected pick table. kc: keepers.league_context(...) plus
    "table" and "all_rows" (every roster's rows) from the shared keeper cache."""
    import keepers as K
    season, nxt = inp.season, inp.season + 1
    names = inp.team_names or {}
    st = inp.league.get("settings") or {}
    teams = len(inp.rosters)
    order = standings(inp.rosters)
    place, basis = final_places(order, int(st.get("playoff_teams") or 6),
                                brackets.get("winners"), brackets.get("losers"))
    slots = draft_slots(place)
    rounds = int((inp.trade_inputs or {}).get("rounds") or (kc["params"].get("rule") or {}).get("rounds") or 13)
    picks = pick_table(slots, rounds, (inp.trade_inputs or {}).get("traded_picks"), nxt,
                       draft_info.get("type") or "snake", int(draft_info.get("reversal_round") or 0))
    table = kc.get("table") or {}
    keepers_by_team = {rid: [{"id": b["id"], "round": b["round"]} for b in (t.get("best") or [])]
                       for rid, t in table.items()}
    unplaced = place_keepers(picks, keepers_by_team)
    kept = {}
    for rid, t in table.items():
        for b in t.get("best") or []:
            pk = next((p for p in picks if p.get("keeper") == b["id"]), None)
            kept[b["id"]] = {"roster_id": rid, "team": names.get(rid, f"Roster {rid}"), "round": b["round"],
                             "cost_round": b["cost_round"], **({"pick": pk["label"]} if pk else {})}
    plist = sorted(adp["players"].items(), key=lambda kv: (kv[1]["adp"][MAIN], kv[0]))
    rostered_rows = {x["id"]: x for rows in (kc.get("all_rows") or {}).values() for x in rows}
    if row_fn is None:
        def row_fn(pid):
            sp = inp.sleeper_players.get(pid) or {"position": adp["players"][pid]["pos"],
                                                  "team": adp["players"][pid]["team"]}
            return K.player_row(pid, None, sp, kc["picks"], kc["transactions"], kc["season_points"], season,
                                kc["teams"], kc["params"], kc["kept"], None)
    ours = our_values([pid for pid, _ in plist], rostered_rows, row_fn, inp.league.get("roster_positions"), teams)
    rows = []
    for i, (pid, p) in enumerate(plist, 1):
        sp = inp.sleeper_players.get(pid) or {}
        x = {"id": pid, "name": sp.get("full_name") or p["name"], "pos": p["pos"],
             "team": sp.get("team") or p["team"], "adp": p["adp"][MAIN], "adp_rank": i}
        e = ((experts or {}).get("ranks") or {}).get(pid)
        if e:
            x["xr"], x["xr_pos"] = e["rank"], e["pos_rank"]
        o = ours.get(pid)
        if o is not None:
            x["ours"] = {"none": o["none"].format(season=season)} if "none" in o else o
        if pid in kept:
            x["keeper"] = kept[pid]
        rows.append(x)
    return {"season": nxt, "rows": rows, "picks": picks, "slots": slots, "basis": basis,
            "after_week": weeks_played(inp.rosters, bool(st.get("league_average_match"))),
            "rounds": rounds, "type": draft_info.get("type") or "snake", "unplaced": unplaced,
            "keepers": {rid: [dict(b, pick=kept[b["id"]].get("pick")) for b in (t.get("best") or [])]
                        for rid, t in table.items()},
            "adp_meta": {"source": "Sleeper", "list": "PPR ADP", "updated": adp.get("updated"),
                         "fetched_at": adp.get("fetched_at"), "n": len(rows)},
            "experts_meta": ({k: experts[k] for k in ("list", "label", "scrape_date")} | {"source": "FantasyPros via DynastyProcess",
                                                                                         "matched": sum(1 for r in rows if "xr" in r)})
            if experts else None}


def board_order(x: dict):
    """The order the page lists players in: expert rank, ties by ADP rank; a player the experts don't rank
    follows, in ADP order. With no expert list this is ADP order. The "likely there" names at my picks use
    the same order, so the headline and the list never disagree."""
    xr = x.get("xr")
    return (0, xr, x.get("adp_rank") or 0) if isinstance(xr, (int, float)) and xr > 0 else (1, x.get("adp_rank") or 0, 0)


def team_view(part: dict, me, names: dict | None = None) -> dict:
    """One team's board["draft"] from the league part: its keepers labelled as its own and its picks."""
    names = names or {}
    rows = []
    for x in part["rows"]:
        x = dict(x)
        k = x.get("keeper")
        if k:
            mine = k["roster_id"] == me
            x["keeper"] = {**k, "me": mine,
                           "label": f"Your keeper · rd {k['round']}" if mine else f"Likely keeper · {k['team']} · rd {k['round']}"}
        rows.append(x)
    pool = [x["id"] for x in sorted((x for x in rows if not x.get("keeper")), key=board_order)]
    mp = my_picks(part["picks"], me, pool, names)
    held = {p["round"] for p in mp}
    my_slot = next((s for s, t in part["slots"].items() if t == me), None)
    week = part["after_week"]
    return {"season": part["season"], "adp": part["adp_meta"], "experts": part["experts_meta"],
            "order": {"basis": part["basis"], "after_week": week, "my_slot": my_slot, "rounds": part["rounds"],
                      "type": part["type"], "rule": ORDER_RULE, "illustrative": True,
                      "note": (f"Projected from the standings after Week {week}" if part["basis"] == "standings"
                               else "Projected from the final standings and the brackets played so far")
                              + "; Sleeper sets the real order later.",
                      "slots": [{"slot": s, "roster_id": t, "team": names.get(t, f"Roster {t}"), "me": t == me}
                                for s, t in sorted(part["slots"].items())]},
            "my_picks": mp, "no_pick_rounds": [r for r in range(1, part["rounds"] + 1) if r not in held],
            "keepers": [{"roster_id": rid, "team": names.get(rid, f"Roster {rid}"), "me": rid == me, "players": ks}
                        for rid, ks in sorted(part["keepers"].items()) if ks],
            "players": rows,
            **({"unplaced_keepers": part["unplaced"]} if part["unplaced"] else {})}


def _brackets(f, league_id: str) -> dict:
    out = {}
    for k, path in (("winners", "winners_bracket"), ("losers", "losers_bracket")):
        try:
            out[k] = f.sleeper_cached(f"/league/{league_id}/{path}", 3600) or []
        except Exception:  # noqa: BLE001  (standings alone)
            out[k] = []
    return out


def _draft_info(f, draft_id) -> dict:
    if not draft_id:
        return {}
    try:
        d = f.sleeper_cached(f"/draft/{draft_id}", 7 * 86400) or {}
        return {"type": d.get("type"), "reversal_round": (d.get("settings") or {}).get("reversal_round")}
    except Exception:  # noqa: BLE001
        return {}


def _experts(f, nxt: int) -> dict | None:
    rows = f._csv(None, ECR_URL, max_age=12 * 3600, keep=ECR_KEEP)
    ids = f._csv(None, ID_MAP_URL, max_age=24 * 3600, keep=("fantasypros_id", "sleeper_id"))
    return expert_ranks(rows, fp_to_sleeper(ids), nxt)


def _league(ctx, inp, f, now) -> dict:
    import keepers as K
    import model as MD
    cache = MD.shared(ctx, "keeper_rows", dict) if ctx is not None else {}
    kc = K.league_context(inp, cache)
    if kc is None:
        raise ValueError("no keeper inputs")
    kc["table"], kc["all_rows"] = cache.get("table") or {}, cache.get("rows") or {}
    nxt = inp.season + 1
    adp = fetch_adp(f.cache_dir, nxt, now)
    if not adp.get("players"):
        raise ValueError(f"no {nxt} ADP from Sleeper yet")
    replay = inp.injury_source == "nflverse"
    if inp.primary and not replay:
        try:
            record_adp(adp, history_path(f.cache_dir, inp.season, nxt, os.environ.get("LEDGER_DIR")), now)
        except Exception as e:  # noqa: BLE001
            inp.warnings.append(f"Draft board: ADP history not recorded ({type(e).__name__})")
    try:
        experts = _experts(f, nxt)
    except Exception as e:  # noqa: BLE001
        experts = None
        inp.warnings.append(f"Draft board: expert ranks unavailable ({type(e).__name__})")
    return league_part(inp, kc, adp, experts, _brackets(f, inp.league.get("league_id")),
                       _draft_info(f, inp.league.get("draft_id")))


def build(ctx, inp, fetcher=None, now: datetime | None = None) -> dict | None:
    """board["draft"] for inp's team, or None (with a line in inp.warnings) when it can't be built.
    League-wide work (ADP, expert ranks, our values, keepers, the pick table) runs once a build on the
    shared Ctx; each team adds its own picks and keeper labels. Never raises."""
    try:
        if not inp.rosters or not inp.keeper_inputs:
            return None
        import model as MD
        f = fetcher
        if f is None:
            from sources import Fetcher
            f = Fetcher()
        part = (MD.shared(ctx, "draft_board", lambda: _league(ctx, inp, f, now or _now())) if ctx is not None
                else _league(ctx, inp, f, now or _now()))
        return team_view(part, inp.roster_id, inp.team_names)
    except Exception as e:  # noqa: BLE001
        inp.warnings.append(f"Draft board unavailable ({type(e).__name__}: {e})")
        return None
