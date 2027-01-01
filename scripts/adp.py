"""FantasyPros consensus PPR redraft ADP: fetcher, parser, Sleeper-id mapping and a dated history pack.

Research input for the keeper ADP test (owner, 29 Dec 2026: "For our keepers, I want them compared to the pro's
adp projection"; cards "Show it, and test it" and "Redraft PPR ADP"; registration
reports/registry/keeper_adp_20261229.jsonl). Nothing live reads it yet. Standard library only.

Rules for reading the site (reports/runs/keeper-adp/t1_source_notes.json has the quotes):
- only the public year pages (`URL`), never a path robots.txt disallows (`DISALLOWED`), at least `CRAWL_DELAY`
  seconds apart, a generic User-Agent, every response cached so nothing is fetched twice;
- the terms allow "a single copy made for personal use only" and bar republishing or distributing the site's
  information, so a filled pack belongs in a private store, not this public repository (the committed pack
  carries the page probes and counts only).

Page shape (29 Dec 2026): the HTML holds `window.FP.reportConfig = {...};` whose `table.rows` are
{"rank", "player": {"id" (FantasyPros id), "name", "team": "SF (8)"}, "pos": "RB3", "src_<n>"..., "avg"}, and an
`id="experts"` table naming each ADP source with its date (MM/DD). The static page carries only the top 5 rows;
the rest load in the browser from a script this machine cannot reach (see the notes file).
"""
from __future__ import annotations

import csv
import gzip
import html as htmllib
import json
import math
import re
import sys
import time
import unicodedata
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ecr_hist import fp_to_sleeper  # noqa: E402  (the house fantasypros_id -> sleeper_id map)

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache" / "adp"
PACK = ROOT / "data" / "training" / "adp" / "adp_hist.json.gz"
SOURCE = "FantasyPros consensus ADP, PPR leagues (www.fantasypros.com/nfl/adp/ppr-overall.php)"
URL = "https://www.fantasypros.com/nfl/adp/ppr-overall.php?year={season}"
DISALLOWED = ("/ajax/", "/nfl/ranker/", "/mlb/ranker/", "/nba/ranker/", "/api/", "/json/", "/xml/")  # robots.txt
CRAWL_DELAY = 5.0
USER_AGENT = "Mozilla/5.0 (compatible; research-client)"
TEAMS, CAP = 12, 17
TOP = 200
MIN_ROWS = TOP          # a season page with fewer rows than this is not usable for the test
# FantasyPros / older codes -> Sleeper's team codes (Sleeper's Rams are LAR, unlike nflverse's LA)
TEAM_SLEEPER = {"JAC": "JAX", "LA": "LAR", "LVR": "LV", "OAK": "LV", "WSH": "WAS", "SFO": "SF", "KCC": "KC",
                "NEP": "NE", "NOS": "NO", "TBB": "TB", "GBP": "GB", "SD": "LAC", "STL": "LAR"}
POS = {"QB": "QB", "RB": "RB", "WR": "WR", "TE": "TE", "K": "K", "DST": "DEF", "DEF": "DEF"}
SUFFIXES = {"jr", "sr", "ii", "iii", "iv", "v"}

_last_request = [0.0]


def allowed(url: str) -> bool:
    """A FantasyPros path robots.txt does not disallow."""
    path = urlparse(url).path or "/"
    return not any(path.startswith(p) for p in DISALLOWED)


def _get(url: str, opener=None, sleep=time.sleep, clock=time.monotonic) -> str:
    """One polite request: never a robots-disallowed path, at least CRAWL_DELAY seconds after the last one."""
    if not allowed(url) or urlparse(url).hostname != "www.fantasypros.com":
        raise ValueError(f"not a permitted page: {url}")
    wait = CRAWL_DELAY - (clock() - _last_request[0])
    if wait > 0:
        sleep(wait)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with (opener or urllib.request.urlopen)(req, timeout=60) as r:
            return r.read().decode("utf-8", "replace")
    finally:
        _last_request[0] = clock()


def fetch(season: int, cache_dir: Path = CACHE, opener=None, sleep=time.sleep, clock=time.monotonic) -> dict:
    """The season's page, cached: {'url', 'fetched' (UTC ISO), 'html'}. A cached copy is never fetched again."""
    url = URL.format(season=int(season))
    if not allowed(url):
        raise ValueError(f"robots.txt disallows {url}")
    cache_dir = Path(cache_dir)
    path = cache_dir / f"ppr_overall_{int(season)}.json.gz"
    if path.exists():
        with gzip.open(path, "rt", encoding="utf-8") as f:
            return json.load(f)
    body = _get(url, opener, sleep, clock)
    rec = {"url": url, "fetched": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "html": body}
    cache_dir.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump(rec, f)
    return rec


def _config(page: str) -> dict | None:
    i = page.find("window.FP.reportConfig")
    if i < 0:
        return None
    i = page.find("{", i)
    try:
        cfg, _ = json.JSONDecoder().raw_decode(page[i:])
    except ValueError:
        return None
    return cfg if isinstance(cfg, dict) else None


def _num(x) -> float | None:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) and v > 0 else None


def _team(raw) -> str | None:
    t = re.sub(r"\(.*?\)", "", str(raw or "")).strip().upper()
    if not t or t in ("FA", "NA"):
        return None
    return TEAM_SLEEPER.get(t, t)


def parse(page: str) -> list[dict]:
    """Player rows of an ADP page: {fp_id, name, team, pos, pos_rank, adp, overall_rank}; rows without an ADP
    or a known position are left out."""
    cfg = _config(page) or {}
    out = []
    for r in (cfg.get("table") or {}).get("rows") or []:
        pl = r.get("player") or {}
        m = re.match(r"([A-Z]+)(\d+)$", str(r.get("pos") or "").strip().upper())
        pos = POS.get(m.group(1)) if m else None
        adp = _num(r.get("avg"))
        if not pos or adp is None:
            continue
        fp_id = pl.get("id", r.get("id"))
        out.append({"fp_id": str(fp_id) if fp_id not in (None, "") else None,
                    "name": htmllib.unescape(str(pl.get("name") or "")).strip(),
                    "team": _team(pl.get("team")), "pos": pos, "pos_rank": int(m.group(2)), "adp": adp,
                    "overall_rank": int(r["rank"]) if str(r.get("rank") or "").isdigit() else None})
    return out


def page_meta(page: str, season: int) -> dict:
    """The page's own stamp: subtitle, each ADP source with its date, and the snapshot = the latest source date
    (YYYY-MM-DD, in `season`), the day the closed draft-season ADP stood. None when the page names no source."""
    cfg = _config(page) or {}
    i = page.find('id="experts"')
    table = page[i:page.find("</table>", i)] if i >= 0 else ""
    sources = []
    for row in re.findall(r"(?s)<tr[^>]*>(.*?)</tr>", table):
        cells = [re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", c))).strip()
                 for c in re.findall(r"(?s)<td[^>]*>(.*?)</td>", row)]
        cells = [c for c in cells if c]
        if len(cells) >= 2 and re.fullmatch(r"\d{1,2}/\d{1,2}", cells[-1]):
            mo, dy = (int(x) for x in cells[-1].split("/"))
            sources.append({"site": cells[-2], "date": f"{int(season):04d}-{mo:02d}-{dy:02d}"})
    return {"subtitle": cfg.get("subtitle"), "sources": sources,
            "snapshot": max((s["date"] for s in sources), default=None),
            "rows_on_page": len((cfg.get("table") or {}).get("rows") or [])}


def norm_name(name: str) -> str:
    """Lowercase ASCII letters and spaces, punctuation and suffixes (Jr., III) dropped."""
    s = unicodedata.normalize("NFKD", str(name or "")).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[.'’`\-]", "", s)
    words = [w for w in re.sub(r"[^a-z ]", " ", s).split() if w not in SUFFIXES]
    return " ".join(words)


def _sleeper_index(sleeper_players: dict):
    by_team, by_pos = {}, {}
    for sid, p in (sleeper_players or {}).items():
        pos = p.get("position")
        if pos not in ("QB", "RB", "WR", "TE", "K"):
            continue
        nm = norm_name(p.get("full_name") or f"{p.get('first_name', '')} {p.get('last_name', '')}")
        if not nm:
            continue
        by_team.setdefault((nm, pos, _team(p.get("team"))), set()).add(str(sid))
        by_pos.setdefault((nm, pos), set()).add(str(sid))
    return by_team, by_pos


def to_sleeper(rows: list[dict], id_rows, sleeper_players: dict) -> list[dict]:
    """Each row with `sleeper_id` and `match`: the FantasyPros id through DynastyProcess's id table; else the
    normalised name + position + team, then name + position, each only when exactly one Sleeper player fits.
    A defense is its Sleeper team code. Ambiguous or unknown names stay None (never guessed)."""
    fp2sl = fp_to_sleeper(id_rows or [])
    by_team, by_pos = _sleeper_index(sleeper_players)
    out = []
    for r in rows:
        sid, how = None, None
        if r["pos"] == "DEF":
            if r.get("team"):
                sid, how = r["team"], "team"
        elif r.get("fp_id") and r["fp_id"] in fp2sl:
            sid, how = str(fp2sl[r["fp_id"]]), "fp_id"
        else:
            nm = norm_name(r.get("name"))
            hit = by_team.get((nm, r["pos"], r.get("team")), set())
            if len(hit) == 1:
                sid, how = next(iter(hit)), "name_team"
            elif not hit:
                hit = by_pos.get((nm, r["pos"]), set())
                if len(hit) == 1:
                    sid, how = next(iter(hit)), "name_pos"
        out.append({**r, "sleeper_id": sid, "match": how})
    return out


def adp_round(adp, teams: int = TEAMS, cap: int = CAP) -> int | None:
    """The draft round an ADP falls in: min(ceil(adp / teams), cap); None without an ADP."""
    v = _num(adp)
    if v is None:
        return None
    return min(int(math.ceil(v / teams - 1e-9)), cap)


def coverage(rows: list[dict], top: int = TOP) -> dict:
    """Players listed, share mapped overall and among the top `top` by ADP, and the unmapped top names."""
    ranked = sorted(rows, key=lambda r: r["adp"])
    head = ranked[:top]
    mapped = lambda rs: round(sum(1 for r in rs if r.get("sleeper_id")) / len(rs), 4) if rs else 0.0
    return {"listed": len(rows), "mapped": mapped(rows), "top": len(head), "top_mapped": mapped(head),
            "unmapped_top": [f"{r['name']} ({r['pos']}, {r.get('team') or 'FA'})" for r in head
                             if not r.get("sleeper_id")]}


def season_record(season: int, page_rec: dict, id_rows, sleeper_players: dict) -> dict:
    """One season of the pack from a fetched page: url, snapshot, fetched, coverage and the mapped rows."""
    meta = page_meta(page_rec["html"], season)
    rows = to_sleeper(parse(page_rec["html"]), id_rows, sleeper_players)
    snap = meta["snapshot"] or f"final draft-season ADP, fetched {page_rec['fetched'][:10]}"
    keep = ("sleeper_id", "name", "pos", "pos_rank", "adp", "overall_rank")
    return {"url": page_rec["url"], "snapshot": snap, "fetched": page_rec["fetched"], "sources": meta["sources"],
            "usable": len(rows) >= MIN_ROWS, "coverage": coverage(rows),
            "rows": [{k: r.get(k) for k in keep} for r in sorted(rows, key=lambda r: r["adp"])]}


def pack(seasons: dict, dest: Path = PACK, terms_checked: str = "", extra: dict | None = None) -> dict:
    """Write the history pack: {'source', 'terms_checked', 'seasons': {season: record}, **extra}."""
    data = {"source": SOURCE, "terms_checked": terms_checked,
            "seasons": {str(s): rec for s, rec in sorted(seasons.items())}, **(extra or {})}
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with gzip.GzipFile(dest, "wb", mtime=0) as f:          # mtime 0: the same data gives the same bytes
        f.write(json.dumps(data, indent=1, sort_keys=True).encode("utf-8"))
    return data


class AdpHist:
    """Point-in-time lookups in the pack."""

    def __init__(self, data: dict):
        self.data = data
        self.by = {}
        for s, rec in (data.get("seasons") or {}).items():
            snap = rec.get("snapshot")
            self.by[int(s)] = (snap, {r["sleeper_id"]: {**r, "url": rec.get("url"), "snapshot": snap}
                                      for r in rec.get("rows") or [] if r.get("sleeper_id")})

    def seasons(self) -> list[int]:
        return sorted(self.by)

    def lookup(self, season: int, sleeper_id, before: str | None = None) -> dict | None:
        """His row in season's snapshot, or None: not listed, no such season, or (with `before`, YYYY-MM-DD) a
        snapshot not dated strictly before it (an undated snapshot never passes a `before`)."""
        snap, rows = self.by.get(int(season), (None, {}))
        if before is not None and not (snap and re.fullmatch(r"\d{4}-\d{2}-\d{2}", snap) and snap < before):
            return None
        return rows.get(str(sleeper_id))


def load(path: Path = PACK) -> AdpHist | None:
    path = Path(path)
    if not path.exists():
        return None
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return AdpHist(json.load(f))


# ---------------------------------------------------------------------------------------------------------------
# Round 2: the experts' price beside the cost on every keeper row (owner, 29 Dec 2026: "For our keepers, I want
# them compared to the pro's adp projection"; card "Show it, and test it"; 1 Jan 2027: "For the suggested keepers,
# how do they compare to the expert adp?"). Display only: the keeper verdict, p_worth, option, keeper_loss, drops,
# bids and trade values never read it (the experts' rank joins the verdict only if reports/registry/
# keeper_ecr_2027_20270101.jsonl passes on 2027). FantasyPros' terms bar republishing their numbers, so the public
# boards carry only the round we derive and the line (display.public_board drops `adp.adp`); the private ledger
# keeps each fetch (ledger.update_signals "adp").
# ---------------------------------------------------------------------------------------------------------------
SAST = ZoneInfo("Africa/Johannesburg")
NOTE_NOT_YET = "Experts' prices from February."
NOTE_FAILED = "Experts' prices couldn't be read today."
WARNING = "Experts' keeper prices couldn't be read today; {fallback}"
NO_PRICE = ("K", "DEF")
_SOURCES = re.compile(r"Consensus of (\d+) Sources?", re.I)


def price_round(adp, teams: int, rounds: int | None = None) -> int | None:
    """The round the experts' ADP falls in, ceil(adp / teams); None when unlisted or past the draft's last round
    (the league's own `rounds` when known, else CAP): "undrafted"."""
    v = _num(adp)
    if v is None or not teams:
        return None
    r = int(math.ceil(v / int(teams) - 1e-9))
    return r if r <= int(rounds or CAP) else None


def _day(iso_date: str) -> str:
    """'14 Feb' from YYYY-MM-DD."""
    d = datetime.strptime(str(iso_date)[:10], "%Y-%m-%d")
    return f"{d.day} {d.strftime('%b')}"


def price_line(price: int | None, cost: int | None, status: str = "ok", stale_as_of: str | None = None) -> str:
    """The keeper row's one line (built once here; the page prints it). price: the experts' round (None =
    undrafted); cost: his keeper round; status: "ok", "needs" (his round's pick is traded away) or "cant" (a rule
    bars him); stale_as_of: the cached list's date when today's read failed. A fact, no judging word."""
    from keepers import article, ordinal
    head = f"Experts {_day(stale_as_of)}:" if stale_as_of else "Experts:"
    what = f"{ordinal(price)}-round price" if price else "undrafted"
    if status == "cant":
        tail = "can't be kept"
    elif cost:
        o = ordinal(cost)
        tail = f"costs {article(o)} {o}" + (" you'd need back" if status == "needs" else "")
    else:
        return f"{head} {what}"
    return f"{head} {what} · {tail}"


def classify(page: str, season: int, id_rows, sleeper_players: dict) -> dict:
    """A fetched next-season page read against the published rule: {state, sources, as_of, rows, warning}.
    Published ("ok") only when the page is for `season`, its subtitle reads "Consensus of N Sources" with N >= 1
    and it lists MIN_ROWS players or more; 0 sources, "not available at the moment" or another season's page:
    "not_yet" (expected before February, no warning); an unreadable page or too few rows: "failed"."""
    out = {"state": "failed", "sources": None, "as_of": None, "rows": {}, "warning": None}
    cfg = _config(page or "")
    sub = str((cfg or {}).get("subtitle") or "")
    m = _SOURCES.search(sub)
    title = re.search(r"(?is)<title>(.*?)</title>", page or "")
    if cfg is None or m is None:
        if "not available at the moment" in (page or ""):
            return {**out, "state": "not_yet"}
        return {**out, "warning": WARNING.format(fallback="the page couldn't be read")}
    out["sources"] = int(m.group(1))
    if (str(season) not in sub and not (title and str(season) in title.group(1))) or out["sources"] < 1 \
            or "not available at the moment" in page:
        return {**out, "state": "not_yet"}
    listed = parse(page)
    if len(listed) < MIN_ROWS:
        return {**out, "warning": WARNING.format(fallback=f"the page lists {len(listed)} players")}
    rows = {r["sleeper_id"]: r["adp"] for r in sorted(to_sleeper(listed, id_rows, sleeper_players),
                                                       key=lambda r: r["adp"], reverse=True) if r.get("sleeper_id")}
    meta = page_meta(page, season)
    return {**out, "state": "ok", "as_of": meta["snapshot"], "rows": rows}


def _read(path: Path) -> dict | None:
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None


def _write(path: Path, rec: dict) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(rec, separators=(",", ":"), sort_keys=True))
    except OSError:
        pass


def _with_fallback(rec: dict, ok: dict | None) -> dict:
    """A failed read carries the last published list (its rows and its as_of) when one is cached."""
    if rec["state"] != "failed" or not ok or not ok.get("rows"):
        return rec
    return {**rec, "rows": ok["rows"], "as_of": ok.get("as_of"), "sources": ok.get("sources"),
            "warning": WARNING.format(fallback=f"keeper rows show the {_day(ok['as_of'])} list")
            if ok.get("as_of") and rec.get("warning") else rec.get("warning"), "fetched_rows": {}}


def live(season: int, now: datetime | None = None, cache_dir: Path = CACHE, opener=None, sleep=time.sleep,
         clock=time.monotonic, fast: bool = False, id_rows=None, players: dict | None = None) -> dict:
    """Next season's consensus PPR ADP for the keeper rows: {state ("ok" | "not_yet" | "failed"), season, as_of,
    fetched_at, source, sources, rows {sleeper id: adp}, warning, fetched_now}. season: the keeper season
    (keepers_block's "season", the board's season + 1). One network attempt per SAST calendar day whatever its
    outcome (.cache/adp/live_<season>.json; the last published list kept in live_<season>_ok.json); any other
    build that day, and every fast build, reads the cache. Never raises."""
    now = now or datetime.now(timezone.utc)
    cache_dir = Path(cache_dir)
    path, ok_path = cache_dir / f"live_{int(season)}.json", cache_dir / f"live_{int(season)}_ok.json"
    base = {"season": int(season), "source": SOURCE, "state": "failed", "as_of": None, "fetched_at": None,
            "sources": None, "rows": {}, "warning": None, "fetched_now": False}
    try:
        cached, ok = _read(path), _read(ok_path)
        today = now.astimezone(SAST).date().isoformat()
        if cached and cached.get("fetched_at"):
            seen = datetime.fromisoformat(cached["fetched_at"].replace("Z", "+00:00")).astimezone(SAST)
            if fast or seen.date().isoformat() == today:
                return {**base, **_with_fallback(cached, ok), "fetched_now": False}
        if fast:
            return {**base, **_with_fallback(base, ok)}        # no read today and none allowed: cache only
        stamp = now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        try:
            if id_rows is None:
                id_rows = _id_rows()
            if players is None:
                players = json.loads((ROOT / ".cache" / "sleeper_players.json").read_text())
            page = _get(URL.format(season=int(season)), opener, sleep, clock)
            got = classify(page, int(season), id_rows, players)
        except Exception as e:  # noqa: BLE001  (network, robots, a parse failure: a failed read, never a failed build)
            got = {"state": "failed", "rows": {}, "as_of": None, "sources": None,
                   "warning": WARNING.format(fallback=f"the read failed ({type(e).__name__})")}
        rec = {**base, **got, "fetched_at": stamp}
        if rec["state"] == "ok":
            ok = rec
            _write(ok_path, rec)
        _write(path, rec)
        out = {**_with_fallback(rec, ok), "fetched_now": True}
        out.setdefault("fetched_rows", rec["rows"])
        return out
    except Exception as e:  # noqa: BLE001
        return {**base, "warning": WARNING.format(fallback=f"the cache couldn't be read ({type(e).__name__})")}


def signal(res: dict | None) -> dict | None:
    """The ledger's record of a fetch this build made (build_board.write_signals "adp"); None when it read the
    cache. rows: what this fetch read (a failed read records none, whatever list the board fell back on)."""
    if not res or not res.get("fetched_now"):
        return None
    rows = res.get("fetched_rows", res.get("rows")) or {}
    return {"season": res.get("season"), "state": res.get("state"), "fetched_at": res.get("fetched_at"),
            "as_of": res.get("as_of") if rows else None, "sources": res.get("sources") if rows else None,
            "n_rows": len(rows), "rows": rows}


def _cost(row: dict, kdict: dict | None = None) -> tuple[int | None, str]:
    """(his keeper round, "ok" | "needs" | "cant") from any keeper row shape on the board: keepers.player_row
    (keep_round, cost_round, keepable, needs_pick), keepers.pickup's waiver dict (round, keepable, needs_pick),
    and the briefs (cost_round or round: keepable by construction)."""
    x = kdict if kdict is not None else row
    rnd = x.get("cost_round") or x.get("keep_round") or x.get("round")
    if "keepable" not in x or x.get("keepable"):
        return rnd, "ok"
    if x.get("needs_pick"):
        return x.get("keep_round") or x.get("round") or x.get("needs_pick"), "needs"
    return rnd, "cant"


def _field(pid, cost: int | None, status: str, live: dict, teams: int, rounds: int | None) -> dict:
    state = (live or {}).get("state") or "failed"
    rows = (live or {}).get("rows") or {}
    as_of = (live or {}).get("as_of") if rows else None
    if not rows:
        return {"adp": None, "round": None, "cost_round": cost, "gap": None, "as_of": None, "state": state,
                "line": None}
    a = rows.get(str(pid))
    rnd = price_round(a, teams, rounds)
    return {"adp": a, "round": rnd, "cost_round": cost if status != "cant" else None,
            "gap": cost - rnd if (rnd and cost and status != "cant") else None, "as_of": as_of, "state": state,
            "line": price_line(rnd, cost, status, as_of if state != "ok" else None)}


def keeper_rows(board: dict):
    """Every keeper row on a board as (row, the dict that takes `adp`, player id, pos): Keepers (mine, gamble,
    every team's best and surplus, the sellers), and on Waivers any row with a `keeper` dict (keepers.pickup,
    option_facts) and the keeper stash rows."""
    k = board.get("keepers") or {}
    for key in ("mine", "gamble"):
        for x in k.get(key) or []:
            yield x, x, x.get("id"), x.get("pos")
    for t in k.get("league") or []:
        for key in ("best", "surplus"):
            for x in t.get(key) or []:
                yield x, x, x.get("id"), x.get("pos")
    for t in k.get("surplus") or []:
        for x in t.get("players") or []:
            yield x, x, x.get("id"), x.get("pos")
    w = board.get("waivers") or {}
    for x in (w.get("keeper_stash") or {}).get("rows") or []:
        yield x, x, x.get("id"), x.get("pos")

    def walk(o):
        if isinstance(o, dict):
            kd = o.get("keeper")
            if isinstance(kd, dict) and "round" in kd:
                yield o, kd, o.get("player_id") or o.get("id"), o.get("pos")
            for key, v in o.items():
                if key != "keeper_stash":
                    yield from walk(v)
        elif isinstance(o, list):
            for v in o:
                yield from walk(v)
    yield from walk(w)


def attach(board: dict, live: dict | None, teams: int, rounds: int | None = None) -> dict:
    """Adds `adp: {adp, round, cost_round, gap, as_of, state, line}` to every keeper row but K and DEF, and
    board["keepers"]["adp_note"] (one section sentence or None). gap = cost round - experts' round (+: he costs
    less than the experts' price). Changes nothing else."""
    seen = set()
    mine = {x.get("id"): x for x in (board.get("keepers") or {}).get("mine") or []}
    for row, target, pid, pos in keeper_rows(board):
        if pos in NO_PRICE or pid is None or id(target) in seen:
            continue
        seen.add(id(target))
        if "keepable" not in target and target is not row and pid in mine:
            cost, status = _cost(mine[pid])         # a drop row's option_facts: his own keeper row says it
        else:
            cost, status = _cost(row, target if target is not row else None)
        target["adp"] = _field(pid, cost, status, live, teams, rounds)
    if board.get("keepers") is not None:
        state = (live or {}).get("state") or "failed"
        board["keepers"]["adp_note"] = None if (live or {}).get("rows") else (
            NOTE_NOT_YET if state == "not_yet" else NOTE_FAILED)
    return board


def attach_inputs(board: dict, inp) -> dict:
    """model.py's hook: the build's read (inp.keeper_inputs["adp"], set by build_board on every non-replay build)
    on this board, with the league's live team count and next season's draft rounds. A replay has no read: no
    field."""
    ki = getattr(inp, "keeper_inputs", None) or {}
    if "adp" not in ki:
        return board
    league = getattr(inp, "league", None) or {}
    teams = (league.get("settings") or {}).get("num_teams") or len(getattr(inp, "rosters", None) or []) or TEAMS
    rounds = ((getattr(inp, "trade_inputs", None) or {}).get("rounds")
              or (league.get("settings") or {}).get("draft_rounds"))
    return attach(board, ki["adp"], int(teams), int(rounds) if rounds else None)


def _id_rows(path: Path = ROOT / ".cache" / "db_playerids.csv") -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main(argv=None):
    """python scripts/adp.py pack 2022 2023 ...: fetch (cached), map, write the pack; `check`: coverage."""
    args = list(sys.argv[1:] if argv is None else argv)
    cmd = args.pop(0) if args else "check"
    if cmd == "check":
        h = load()
        for s in (h.seasons() if h else []):
            print(s, json.dumps(h.data["seasons"][str(s)]["coverage"]))
        return
    if cmd == "pack":
        ids = _id_rows()
        players = json.loads((ROOT / ".cache" / "sleeper_players.json").read_text())
        recs = {int(s): season_record(int(s), fetch(int(s)), ids, players) for s in args}
        pack({s: r for s, r in recs.items() if r["usable"]}, terms_checked=datetime.now(timezone.utc).date().isoformat())
        for s, r in recs.items():
            print(s, r["snapshot"], "usable" if r["usable"] else "NOT usable", json.dumps(r["coverage"])[:300])


if __name__ == "__main__":
    main()
