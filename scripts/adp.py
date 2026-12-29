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
    wait = CRAWL_DELAY - (clock() - _last_request[0])
    if wait > 0:
        sleep(wait)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with (opener or urllib.request.urlopen)(req, timeout=60) as r:
        body = r.read().decode("utf-8", "replace")
    _last_request[0] = clock()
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
