"""Key-teammate cuts (constants inventory row 25a): the event rows, built before any score. Research only.

Definitions: scripts/dev/keyshare/reg.py's docstring (binding). This file builds rows and counts ONLY: no lift,
hit rate or mean of actual minus our number is computed or printed here (the pre-registration scores later).

    python3 scripts/dev/keyshare/rows.py build      # per-week cache, then the packs (deterministic)
    python3 scripts/dev/keyshare/rows.py counts     # counts-only tables from the pack
    python3 scripts/dev/keyshare/rows.py build2     # round 2 (reg2.py): wk2_ cache, then rows_r2 packs
    python3 scripts/dev/keyshare/rows.py counts2    # round 2 counts only

Packs: .cache/research/keyshare/rows.json.gz and reports/research_key_share/rows.json.gz (gzip -9, mtime 0,
sorted keys). {"rows": [one per (season, week, team, group, candidate)], "team_weeks": [one per team-week-group
with any player in the group, events or not: the baseline], "skipped": [[season, week, reason]]}.

Readings taken where the registration is silent (flagged in the report, definition unchanged):
  - "no row that week" is read per team: no matrix row on THIS team (a player traded away has a row elsewhere;
    he did not play for this team). A no-row player who has a stat line for this team that week played.
  - the top-2 seats rank the non-absent rows by prior share, ties (mostly 0 share) by our number, then gsis.
  - a did-not-play with a row whose status is not expected_out (clean, Questionable, unknown) is class
    "dnp_row": never a known-out absence, kept for s_any (absent_any_dnp) and still holding a top-2 seat.
"""
from __future__ import annotations

import gzip
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = ROOT / "scripts"
CACHE = ROOT / ".cache"
OUT_DIR = CACHE / "research" / "keyshare"
PACK = ROOT / "reports" / "research_key_share" / "rows.json.gz"
SEASONS = range(2020, 2027)
MIN_SHARE = 0.05            # an absent teammate's least share (registration)
TOP_N = 2                   # the free-agent proxy: below the team's top 2 of the group
HIT_N = {"RB": 24, "WR": 24, "TE": 12}
GROUPS = {"RB": ("RB",), "REC": ("WR", "TE")}
KNOWN = ("out_row", "no_row")   # known out before kickoff; "dnp_row" is the diagnostic class


def group_of(pos):
    return "RB" if pos == "RB" else "REC" if pos in ("WR", "TE") else None


def share_in(shares: dict, gsis, group: str) -> float:
    """His prior share in the group's measure: carries for RB, targets for REC (spikes.team_shares tuple)."""
    s = shares.get(gsis)
    return float(s[1] if group == "RB" else s[0]) if s else 0.0


def _expected_out(st) -> bool:
    import status as AV
    return AV.expected_out(st)


def absent_mates(team_rows: list[dict], shares: dict, group: str, pos_of: dict | None = None,
                 names: dict | None = None, played_ids=frozenset(), prev_ids=frozenset(),
                 expected_out=None) -> list[dict]:
    """Same-team, same-group players with prior share >= MIN_SHARE who did not play this week.
    team_rows: this team's matrix rows of the week. pos_of / names: {gsis: pos / name} for players with no
    row (from the stat lines). played_ids: gsis with a stat line for this team this week (a no-row player in
    it played). prev_ids: gsis who played the team's previous game (`first`).
    cls: "out_row" (row status expected_out), "no_row" (no row on this team), "dnp_row" (a row that is not
    expected_out: clean, Questionable or unknown; not known out). Sorted by share, largest first."""
    eo = expected_out or _expected_out
    pos_of, names = pos_of or {}, names or {}
    row = {r["gsis"]: r for r in team_rows if r.get("gsis")}
    out = []
    for g in shares:
        sh = share_in(shares, g, group)
        if sh < MIN_SHARE:
            continue
        r = row.get(g)
        if r is not None:
            if r.get("pos") not in GROUPS[group] or r.get("played"):
                continue
            cls = "out_row" if eo(r.get("status")) else "dnp_row"
            nm = r.get("name")
        else:
            if pos_of.get(g) not in GROUPS[group] or g in played_ids:
                continue
            cls, nm = "no_row", names.get(g)
        out.append({"gsis": g, "name": nm or g, "share": round(sh, 4), "cls": cls, "first": g in prev_ids})
    out.sort(key=lambda a: (-a["share"], a["gsis"]))
    return out


def seat_order(team_rows: list[dict], shares: dict, group: str, absent_ids, our: dict | None = None) -> list:
    """The group's rows that are not absent, by prior share (ties: our number, then gsis): the top-2 seats."""
    our = our or {}
    pool = [r for r in team_rows if r.get("gsis") and r.get("pos") in GROUPS[group] and r["gsis"] not in absent_ids]
    pool.sort(key=lambda r: (-share_in(shares, r["gsis"], group),
                             -(our.get(r["gsis"]) if our.get(r["gsis"]) is not None else -1e9), r["gsis"]))
    return [r["gsis"] for r in pool]


def candidates(team_rows: list[dict], shares: dict, group: str, absent: list[dict], our: dict | None = None,
               top_n: int = TOP_N) -> list[dict]:
    """The free-agent proxy: played, has our number, not absent, below the team's top `top_n` of the group by
    prior share among the non-absent rows (absent = the known-out list; the absent lead never takes a seat).
    Each carries share_rank (1 = biggest prior share) so a later cut (top 3) can re-filter, and rank_by_our
    (1 = best number among this team-week-group's candidates)."""
    our = our or {}
    known = {a["gsis"] for a in absent if a["cls"] in KNOWN}
    order = seat_order(team_rows, shares, group, known, our)
    rank = {g: i + 1 for i, g in enumerate(order)}
    row = {r["gsis"]: r for r in team_rows if r.get("gsis")}
    out = []
    for g in order:
        r = row[g]
        if rank[g] <= top_n or not r.get("played") or our.get(g) is None:
            continue
        out.append({"gsis": g, "name": r.get("name"), "pos": r.get("pos"), "our": our[g],
                    "actual": r.get("actual"), "prior_share": round(share_in(shares, g, group), 4),
                    "share_rank": rank[g]})
    out.sort(key=lambda c: (-c["our"], c["gsis"]))
    for i, c in enumerate(out):
        c["rank_by_our"] = i + 1
    return out


def hit_bars(week_rows: list[dict]) -> dict:
    """That week's 24th best RB, 24th best WR and 12th best TE actual among all matrix rows (None if fewer)."""
    by = defaultdict(list)
    for r in week_rows:
        if r.get("pos") in HIT_N and r.get("actual") is not None:
            by[r["pos"]].append(float(r["actual"]))
    out = {}
    for p, n in HIT_N.items():
        v = sorted(by[p], reverse=True)
        out[p] = v[n - 1] if len(v) >= n else None
    return out


def team_week(season, week, team, team_rows, shares, our, bars, pos_of=None, names=None, played_ids=frozenset(),
              prev_ids=frozenset(), expected_out=None, roster=None):
    """(team_week records, candidate records) for one team-week: both groups.
    roster: {gsis: nflverse weekly roster status} (ACT, INA, RES, CUT ...), annotation only: each absence carries
    it as `roster`; it never changes cls (the registration's known-out test reads the matrix row's status)."""
    tws, rows = [], []
    for group in ("RB", "REC"):
        if not any(r.get("pos") in GROUPS[group] for r in team_rows):
            continue
        ab = absent_mates(team_rows, shares, group, pos_of, names, played_ids, prev_ids, expected_out)
        for a in ab:
            a["roster"] = (roster or {}).get(a["gsis"])
        known = [a for a in ab if a["cls"] in KNOWN]
        s_known = known[0]["share"] if known else 0.0
        s_any = ab[0]["share"] if ab else 0.0
        anyset = {a["gsis"] for a in ab}
        rank_any = {g: i + 1 for i, g in enumerate(seat_order(team_rows, shares, group, anyset, our))}
        cs = candidates(team_rows, shares, group, ab, our)
        tws.append({"season": season, "week": week, "team": team, "group": group, "s_known": s_known,
                    "s_any": s_any, "n_absent": len(known), "n_dnp_row": len(ab) - len(known),
                    "n_cand": len(cs), "absent": ab})
        for c in cs:
            bar = bars.get(c["pos"])
            rows.append(dict(c, season=season, week=week, team=team, group=group,
                             hit=int(bar is not None and c["actual"] is not None and c["actual"] >= bar),
                             share_rank_any=rank_any.get(c["gsis"]), s_known=s_known, s_any=s_any,
                             absent=ab, n_absent=len(known)))
    return tws, rows


# ---------------------------------------------------------------------------
# Build (I/O)
# ---------------------------------------------------------------------------
def _champ():
    c = json.loads(gzip.decompress((CACHE / "bakeoff" / "champ.json.gz").read_bytes()))
    i = c["cols"].index("champ")
    by = defaultdict(dict)
    for k, v in c["preds"].items():
        s, w, g = k.split("|")
        if v[i] is not None:
            by[(int(s), int(w))][g] = float(v[i])
    return by


_ROSTER = {}


def _roster(s, w) -> dict:
    """{gsis: status} from .cache/roster_weekly_{s}.csv for week w (annotation only)."""
    import csv
    if s not in _ROSTER:
        by = defaultdict(dict)
        p = CACHE / f"roster_weekly_{s}.csv"
        if p.exists():
            with open(p, newline="") as f:
                for r in csv.DictReader(f):
                    if r.get("gsis_id") and r.get("game_type", "REG") == "REG":
                        by[int(r["week"])][r["gsis_id"]] = r.get("status") or None
        _ROSTER[s] = by
    return _ROSTER[s].get(w, {})


def _week(U, s, w, mrows, our):
    import model as M
    import spikes
    inp = U.inputs(s, w)
    d = M.Data(s, w, inp.player_weeks, inp.team_weeks, inp.snaps, inp.injuries, inp.schedule)
    pos_of, names, played = {}, {}, defaultdict(set)
    for r in inp.player_weeks:      # outcome check only (did a no-row player play); not a model input
        g = r.get("player_id")
        if not g:
            continue
        pos_of[g] = r.get("position") or pos_of.get(g)
        names[g] = r.get("player_display_name") or names.get(g)
        if str(r.get("season")) == str(s) and str(r.get("week")) == str(w) and r.get("season_type", "REG") == "REG":
            played[r.get("team")].add(g)
    bars = hit_bars(mrows)
    by_team = defaultdict(list)
    for r in mrows:
        if r.get("team") and r.get("gsis") and r.get("pos") in ("RB", "WR", "TE"):
            by_team[r["team"]].append(r)
    tws, rows = [], []
    for team in sorted(by_team):
        rs = by_team[team]
        if not any(r.get("played") for r in rs):
            continue
        shares = spikes.team_shares(d, team, w)
        prev = max((x for x in range(w - 1, 0, -1) if (team, x) in d.team), default=None)
        prev_ids = {x["player_id"] for x in d.by_team_week.get((team, prev), [])} if prev else set()
        a, b = team_week(s, w, team, rs, shares, our, bars, pos_of, names, played[team], prev_ids,
                         roster=_roster(s, w))
        tws += a
        rows += b
    return {"team_weeks": tws, "rows": rows, "bars": bars}


def _r4(x):
    if isinstance(x, float):
        return round(x, 4)
    if isinstance(x, dict):
        return {k: _r4(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_r4(v) for v in x]
    return x


def _dump(obj) -> bytes:
    raw = json.dumps(_r4(obj), sort_keys=True, separators=(",", ":")).encode()
    return gzip.compress(raw, 9, mtime=0)


def build(fresh: bool = False):
    sys.path.insert(0, str(SCRIPTS))
    import research_teammate_doubt as T
    champ = _champ()
    U = None
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    all_tw, all_rows, skipped = [], [], []
    for s in SEASONS:
        for w in T.weeks(s):
            mp = CACHE / f"matrix_rows_{s}_{w:02d}.json"
            if not mp.exists():
                skipped.append([s, w, "no matrix_rows"])
                continue
            our = champ.get((s, w))
            if not our:
                skipped.append([s, w, "no champ numbers"])
                continue
            wp = OUT_DIR / f"wk_{s}_{w:02d}.json.gz"
            if wp.exists() and not fresh:
                x = json.loads(gzip.decompress(wp.read_bytes()))
            else:
                t = time.time()
                if U is None:
                    U = T.universe()
                x = _r4(_week(U, s, w, json.loads(mp.read_text()), our))
                wp.write_bytes(_dump(x))
                print(f"{s} W{w}: {len(x['team_weeks'])} team-groups, {len(x['rows'])} candidates "
                      f"({time.time() - t:.0f}s)", flush=True)
            all_tw += x["team_weeks"]
            all_rows += x["rows"]
    key = lambda r: (r["season"], r["week"], r["team"], r["group"], r.get("rank_by_our", 0), r.get("gsis", ""))
    pack = {"rows": sorted(all_rows, key=key), "team_weeks": sorted(all_tw, key=key), "skipped": skipped}
    blob = _dump(pack)
    (OUT_DIR / "rows.json.gz").write_bytes(blob)
    PACK.parent.mkdir(parents=True, exist_ok=True)
    PACK.write_bytes(blob)
    import hashlib
    print(f"rows {len(all_rows)}, team-groups {len(all_tw)}, skipped {skipped}; sha256 {hashlib.sha256(blob).hexdigest()}")


def counts(path=PACK):
    """COUNTS ONLY (no outcome is read): team-weeks, events, surfaced rows at today's cut, rows per share cell."""
    pk = json.loads(gzip.decompress(Path(path).read_bytes()))
    today = {"RB": 0.40, "REC": 0.20}
    tw = Counter((t["season"], t["group"]) for t in pk["team_weeks"])
    ev = Counter((t["season"], t["group"]) for t in pk["team_weeks"] if t["s_known"] >= 0.10)
    surf = [r for r in pk["rows"] if r["rank_by_our"] <= 3]
    st = Counter((r["season"], r["group"]) for r in surf if r["s_known"] >= today[r["group"]])
    print("season group team_weeks events(s_known>=0.10) surfaced@today")
    for k in sorted(tw):
        print(*k, tw[k], ev[k], st[k])
    for g in ("RB", "REC"):
        print(f"{g} totals: team_weeks {sum(v for k, v in tw.items() if k[1] == g)}, events "
              f"{sum(v for k, v in ev.items() if k[1] == g)}, surfaced@today {sum(v for k, v in st.items() if k[1] == g)}")
    print("surfaced rows per 0.025 cell [lo, lo+0.025), pooled 2020-26 (and 2021-26):")
    for g in ("RB", "REC"):
        cells = []
        for i in range(16):
            lo = 0.10 + 0.025 * i
            n = sum(1 for r in surf if r["group"] == g and lo - 1e-9 <= r["s_known"] < lo + 0.025 - 1e-9)
            n21 = sum(1 for r in surf if r["group"] == g and r["season"] >= 2021
                      and lo - 1e-9 <= r["s_known"] < lo + 0.025 - 1e-9)
            cells.append(f"{lo:.3f}:{n}/{n21}")
        hi = sum(1 for r in surf if r["group"] == g and r["s_known"] >= 0.50 - 1e-9)
        base = sum(1 for r in surf if r["group"] == g and r["s_known"] < 0.10 - 1e-9)
        print(g, " ".join(cells), f">=0.50:{hi}", f"| baseline (s_known<0.10) {base}")
    cls = Counter(a["cls"] for t in pk["team_weeks"] for a in t["absent"])
    print("absences by class:", dict(cls), "| known with share>=0.10:",
          dict(Counter(a["cls"] for t in pk["team_weeks"] for a in t["absent"] if a["share"] >= 0.10)))
    print("absences (share>=0.10) by class x weekly roster status:",
          sorted(Counter((a["cls"], a.get("roster")) for t in pk["team_weeks"] for a in t["absent"]
                         if a["share"] >= 0.10).items(), key=lambda kv: -kv[1]))
    alt = Counter((t["season"], t["group"]) for t in pk["team_weeks"]
                  if any(a["share"] >= 0.10 and (a["cls"] in KNOWN or a.get("roster") in ("RES", "INA", "CUT"))
                         for a in t["absent"]))
    print("events if a dnp_row on RES/INA/CUT also counted (reading for the PM, not the definition):",
          {g: sum(v for k, v in alt.items() if k[1] == g) for g in ("RB", "REC")})
    print("skipped:", pk["skipped"])


# ---------------------------------------------------------------------------
# Round 2 (scripts/dev/keyshare/reg2.py's docstring, binding): reserve-list and report absences, every group row
# ---------------------------------------------------------------------------
PACK2 = ROOT / "reports" / "research_key_share" / "rows_r2.json.gz"
KNOWN2 = ("out_row", "no_row", "res_roster", "out_report")
GRID2 = [round(0.05 + 0.025 * i, 3) for i in range(19)]
MIN_SHARE2 = 0.05           # no-sign: team-week-groups with s_known < 0.05 (the grid floor)
KEY_PER = 3                 # spikes.KEY_PER_MATE


def known_out_r2(absent: list[dict], roster=None, report=None, expected_out=None) -> list[dict]:
    """Round-2 classes on absent_mates' list (in place, returned). roster / report: {gsis: status} for THIS
    season, week AND team (weekly-roster status; injury report game status). A dnp_row becomes res_roster when
    his roster status is RES, else out_report when the report status is expected_out (Out, Doubtful); round 1's
    out_row / no_row keep their class whatever else fires. Each absence carries `roster` and `report`."""
    eo = expected_out or _expected_out
    roster, report = roster or {}, report or {}
    for a in absent:
        a["roster"] = roster.get(a["gsis"])
        a["report"] = report.get(a["gsis"]) or None
        if a["cls"] == "dnp_row":
            if a["roster"] == "RES":
                a["cls"] = "res_roster"
            elif a["report"] and eo(a["report"]):
                a["cls"] = "out_report"
    return absent


def team_week_r2(season, week, team, team_rows, shares, our, bars, pos_of=None, names=None, played_ids=frozenset(),
                 prev_ids=frozenset(), expected_out=None, roster=None, report=None) -> list[dict]:
    """One record per group present on the team: absent list, s_known (round 2), s_known_r1, s_any, and EVERY
    group matrix row on the team as `players` with is_absent and three seat ranks among the non-absent rows
    (share_rank: round-2 absent set; share_rank_r1: out_row/no_row only; share_rank_any: every did-not-play
    absence). A rank is None for a player absent under that rule. Cap and top-3 are the scorer's."""
    our = our or {}
    out = []
    for group in ("RB", "REC"):
        if not any(r.get("pos") in GROUPS[group] for r in team_rows):
            continue
        ab = absent_mates(team_rows, shares, group, pos_of, names, played_ids, prev_ids, expected_out)
        known_out_r2(ab, roster, report, expected_out)
        k2 = [a for a in ab if a["cls"] in KNOWN2]
        k1 = [a for a in ab if a["cls"] in KNOWN]
        sets = {"share_rank": {a["gsis"] for a in k2}, "share_rank_r1": {a["gsis"] for a in k1},
                "share_rank_any": {a["gsis"] for a in ab}}
        ranks = {f: {g: i + 1 for i, g in enumerate(seat_order(team_rows, shares, group, ids, our))}
                 for f, ids in sets.items()}
        players = []
        for r in team_rows:
            g = r.get("gsis")
            if not g or r.get("pos") not in GROUPS[group]:
                continue
            bar, act = bars.get(r["pos"]), r.get("actual")
            p = {"gsis": g, "name": r.get("name"), "pos": r["pos"], "played": bool(r.get("played")),
                 "our": our.get(g), "actual": act, "prior_share": round(share_in(shares, g, group), 4),
                 "hit": int(bar is not None and act is not None and act >= bar), "is_absent": g in sets["share_rank"]}
            p.update({f: ranks[f].get(g) for f in ranks})
            players.append(p)
        players.sort(key=lambda p: (p["share_rank"] or 99, p["share_rank_any"] or 99, p["gsis"]))
        out.append({"season": season, "week": week, "team": team, "group": group,
                    "s_known": k2[0]["share"] if k2 else 0.0, "s_known_r1": k1[0]["share"] if k1 else 0.0,
                    "s_any": ab[0]["share"] if ab else 0.0, "n_absent": len(k2), "absent": ab, "players": players})
    return out


_ROSTER2, _REPORT2 = {}, {}


def _team_csv(path, field, store, s):
    """{(week, team): {gsis: value}} from an nflverse csv (REG rows only), cached per season."""
    import csv
    if s not in store:
        by = defaultdict(dict)
        if path.exists():
            with open(path, newline="") as f:
                for r in csv.DictReader(f):
                    if r.get("gsis_id") and r.get("game_type", "REG") == "REG" and r.get("week"):
                        by[(int(r["week"]), TEAM_MAP.get(r.get("team"), r.get("team")))][r["gsis_id"]] = \
                            r.get(field) or None
        store[s] = by
    return store[s]


TEAM_MAP: dict = {}         # csv team code -> matrix team code (filled if counts2's check finds a mismatch)


def roster_r2(s, w, team) -> dict:
    return _team_csv(CACHE / f"roster_weekly_{s}.csv", "status", _ROSTER2, s).get((w, team), {})


def report_r2(s, w, team) -> dict:
    return _team_csv(CACHE / f"injuries_{s}.csv", "report_status", _REPORT2, s).get((w, team), {})


def _week2(U, s, w, mrows, our):
    import model as M
    import spikes
    inp = U.inputs(s, w)
    d = M.Data(s, w, inp.player_weeks, inp.team_weeks, inp.snaps, inp.injuries, inp.schedule)
    pos_of, names, played = {}, {}, defaultdict(set)
    for r in inp.player_weeks:      # outcome check only (did a no-row player play); not a model input
        g = r.get("player_id")
        if not g:
            continue
        pos_of[g] = r.get("position") or pos_of.get(g)
        names[g] = r.get("player_display_name") or names.get(g)
        if str(r.get("season")) == str(s) and str(r.get("week")) == str(w) and r.get("season_type", "REG") == "REG":
            played[r.get("team")].add(g)
    bars = hit_bars(mrows)
    by_team = defaultdict(list)
    for r in mrows:
        if r.get("team") and r.get("gsis") and r.get("pos") in ("RB", "WR", "TE"):
            by_team[r["team"]].append(r)
    tws = []
    for team in sorted(by_team):
        rs = by_team[team]
        if not any(r.get("played") for r in rs):
            continue
        shares = spikes.team_shares(d, team, w)
        prev = max((x for x in range(w - 1, 0, -1) if (team, x) in d.team), default=None)
        prev_ids = {x["player_id"] for x in d.by_team_week.get((team, prev), [])} if prev else set()
        tws += team_week_r2(s, w, team, rs, shares, our, bars, pos_of, names, played[team], prev_ids,
                            roster=roster_r2(s, w, team), report=report_r2(s, w, team))
    return {"team_weeks": tws, "bars": bars}


def pack2(weeks: list[dict], skipped) -> bytes:
    key = lambda t: (t["season"], t["week"], t["team"], t["group"])
    tws = sorted((t for x in weeks for t in x["team_weeks"]), key=key)
    bars = sorted([[x["season"], x["week"], x["bars"]] for x in weeks])
    return _dump({"team_weeks": tws, "bars": bars, "skipped": skipped})


def build2(fresh: bool = False):
    import hashlib
    sys.path.insert(0, str(SCRIPTS))
    import research_teammate_doubt as T
    champ = _champ()
    U = None
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    weeks, skipped, t0 = [], [], time.time()
    for s in SEASONS:
        for w in T.weeks(s):
            mp = CACHE / f"matrix_rows_{s}_{w:02d}.json"
            if not mp.exists():
                skipped.append([s, w, "no matrix_rows"])
                continue
            our = champ.get((s, w))
            if not our:
                skipped.append([s, w, "no champ numbers"])
                continue
            wp = OUT_DIR / f"wk2_{s}_{w:02d}.json.gz"
            if wp.exists() and not fresh:
                x = json.loads(gzip.decompress(wp.read_bytes()))
            else:
                t = time.time()
                if U is None:
                    U = T.universe()
                x = _r4(_week2(U, s, w, json.loads(mp.read_text()), our))
                wp.write_bytes(_dump(x))
                print(f"{s} W{w}: {len(x['team_weeks'])} team-groups ({time.time() - t:.0f}s)", flush=True)
            x["season"], x["week"] = s, w
            weeks.append(x)
    blob = pack2(weeks, skipped)
    (OUT_DIR / "rows_r2.json.gz").write_bytes(blob)
    PACK2.parent.mkdir(parents=True, exist_ok=True)
    PACK2.write_bytes(blob)
    print(f"team-groups {sum(len(x['team_weeks']) for x in weeks)}, skipped {skipped}; "
          f"sha256 {hashlib.sha256(blob).hexdigest()} ({time.time() - t0:.0f}s)")


def cap75(values) -> float | None:
    """The 75th percentile (statistics.quantiles, method "inclusive": linear between order statistics)."""
    import statistics
    v = sorted(float(x) for x in values)
    if not v:
        return None
    return v[0] if len(v) == 1 else statistics.quantiles(v, n=4, method="inclusive")[2]


def starters_shares(team_weeks, group, seasons) -> list:
    """Prior shares of the group's weekly starters (hit = 1) in the given seasons, top-1 players included."""
    return [p["prior_share"] or 0.0 for t in team_weeks if t["group"] == group and t["season"] in seasons
            for p in t["players"] if p["hit"]]


def eligible2(t, cap, rank_field="share_rank") -> list[dict]:
    """Present, played, has our number, not the top-1 seat, prior share under the cap; by our number."""
    el = [p for p in t["players"] if p.get(rank_field) is not None and p[rank_field] > 1 and p["played"]
          and p["our"] is not None and cap is not None and p["prior_share"] < cap]
    return sorted(el, key=lambda p: (-p["our"], p["gsis"]))


def counts2(path=PACK2):
    """COUNTS ONLY (no outcome mean, hit rate or pick-right is read)."""
    import csv
    pk = json.loads(gzip.decompress(Path(path).read_bytes()))
    tws = pk["team_weeks"]
    mteams = {t["team"] for t in tws}
    for s in SEASONS:
        for nm, fn in (("roster", f"roster_weekly_{s}.csv"), ("injuries", f"injuries_{s}.csv")):
            p = CACHE / fn
            if p.exists():
                with open(p, newline="") as f:
                    codes = {r["team"] for r in csv.DictReader(f) if r.get("game_type", "REG") == "REG"}
                bad = sorted(c for c in codes if TEAM_MAP.get(c, c) not in mteams)
                if bad:
                    print(f"team codes never in the matrix: {s} {nm} {bad}")
    print("(i) absences by class, group: all | share>=0.10")
    for g in ("RB", "REC"):
        ab = [a for t in tws if t["group"] == g for a in t["absent"]]
        print(f"  {g}: all {dict(sorted(Counter(a['cls'] for a in ab).items()))} | >=0.10 "
              f"{dict(sorted(Counter(a['cls'] for a in ab if a['share'] >= 0.10).items()))}")
        print(f"  {g}: dnp_row left by roster status (>=0.10): "
              f"{dict(Counter(a.get('roster') for a in ab if a['cls'] == 'dnp_row' and a['share'] >= 0.10))}")
    for g in ("RB", "REC"):
        for lo in (0.05, 0.10):
            sel = [t for t in tws if t["group"] == g]
            e1 = sum(1 for t in sel if t["s_known_r1"] >= lo)
            e2 = sum(1 for t in sel if t["s_known"] >= lo)
            raised = sum(1 for t in sel if t["s_known"] > t["s_known_r1"] and t["s_known"] >= lo)
            print(f"  {g} events at s>={lo:.2f}: round-1 rule {e1}, round-2 rule {e2} (added {e2 - e1}); "
                  f"team-weeks whose s rose {raised}")
    print("(ii) events (s_known >= 0.05) by group and season; team-week-groups in brackets")
    for g in ("RB", "REC"):
        print(f"  {g}: " + " ".join(f"{s}:{sum(1 for t in tws if t['group'] == g and t['season'] == s and t['s_known'] >= 0.05)}"
                                    f"[{sum(1 for t in tws if t['group'] == g and t['season'] == s)}]" for s in SEASONS))
    caps = {g: cap75(starters_shares(tws, g, set(SEASONS))) for g in ("RB", "REC")}
    print(f"(iii) cap (75th pct of weekly starters' prior share, 2020-26): "
          + ", ".join(f"{g} {caps[g]:.4f} (n {len(starters_shares(tws, g, set(SEASONS)))})" for g in caps))
    for g in ("RB", "REC"):
        print(f"  nested cap {g}: " + " ".join(
            f"{y}:{cap75(starters_shares(tws, g, set(range(2020, y)))):.4f}" for y in range(2021, 2027)))
    el = {id(t): eligible2(t, caps[t["group"]]) for t in tws}
    for unit in ("KEY", "MATE"):
        for g in ("RB", "REC"):
            print(f"  {unit} {g} surfaced rows per cut: pooled 2020-26 | " + " ".join(str(s) for s in SEASONS))
            for c in GRID2:
                per = Counter()
                for t in tws:
                    if t["group"] == g and t["s_known"] >= c - 1e-9:
                        per[t["season"]] += min(KEY_PER, len(el[id(t)])) if unit == "KEY" else len(el[id(t)])
                print(f"    {c:.3f}: {sum(per.values()):5d} | " + " ".join(f"{per[s]:4d}" for s in SEASONS))
    print("(iv) no-sign rows (s_known < 0.05): team-week-groups, KEY rows, MATE rows")
    for g in ("RB", "REC"):
        ns = [t for t in tws if t["group"] == g and t["s_known"] < MIN_SHARE2 - 1e-9]
        print(f"  {g}: {len(ns)} team-week-groups, KEY {sum(min(KEY_PER, len(el[id(t)])) for t in ns)}, "
              f"MATE {sum(len(el[id(t)]) for t in ns)}")
    print("(v) skipped:", pk["skipped"])


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "counts"
    if cmd == "build":
        build(fresh="--fresh" in sys.argv)
    elif cmd == "build2":
        build2(fresh="--fresh" in sys.argv)
    elif cmd == "counts2":
        counts2()
    else:
        counts()
