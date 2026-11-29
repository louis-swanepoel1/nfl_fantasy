"""FantasyPros expert consensus ranks (ECR), dated, as point-in-time features (stdlib only).

Source: DynastyProcess's free archive of FantasyPros scrapes (`db_fpecr.csv.gz`, 104 MB, every
page with its scrape date, to Aug 2025) and the live file (`db_fpecr_latest.csv`, one scrape,
refreshed weekly). Three kinds of page, each a rank within the position:
  wk   weekly PPR ranks (qb, ppr-rb, ppr-wr, ppr-te, k, dst): 15-19 Friday scrapes a season,
       2020-2024 (2025 in-season and 2026 are missing from the archive);
  ros  rest-of-season ranks (ros-qb, ros-ppr-*, ros-k, ros-dst), the same dates;
  pre  the preseason PPR cheatsheet (overall; ranked within each position here): its last
       scrape before the season's first kickoff, 2020-2025.

Point-in-time: a row (player, game) reads the latest scrape dated strictly before his game's
date (ET), at most MAX_AGE days old; `first_kickoff` mode uses the week's first kickoff
instead (stricter: a Friday scrape then serves the next week). Live, the latest file's
scrape_date must be before kickoff the same way.

    python scripts/ecr_hist.py pack <db_fpecr.csv.gz> [<batch> <commits>]   # writes .cache/ecr_hist.json.gz
    python scripts/ecr_hist.py check                    # coverage per season and kind
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import math
import sys
from bisect import bisect_left
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache"
PACKED = CACHE / "ecr_hist.json.gz"
ARCHIVE_URL = "https://raw.githubusercontent.com/dynastyprocess/data/master/files/db_fpecr.csv.gz"

POSITIONS = ("QB", "RB", "WR", "TE", "K", "DEF")
WEEK_PAGES = {"qb": "QB", "ppr-rb": "RB", "ppr-wr": "WR", "ppr-te": "TE", "k": "K", "dst": "DEF"}
ROS_PAGES = {"ros-qb": "QB", "ros-ppr-rb": "RB", "ros-ppr-wr": "WR", "ros-ppr-te": "TE", "ros-k": "K",
             "ros-dst": "DEF"}
PRE_PAGE = "ppr-cheatsheets"
FP_POS = {"QB": "QB", "RB": "RB", "WR": "WR", "TE": "TE", "K": "K", "DST": "DEF", "DEF": "DEF"}
# Ranks beyond these count as "deep" (log rank capped); an unranked player gets the cap.
CAP = {"QB": 40, "RB": 90, "WR": 130, "TE": 50, "K": 32, "DEF": 32}
MAX_AGE = {"wk": 10, "ros": 14}          # days a scrape stays usable
TEAM_FIX = {"JAC": "JAX", "LAR": "LA", "LVR": "LV", "OAK": "LV", "WSH": "WAS", "SFO": "SF", "KCC": "KC",
            "NEP": "NE", "NOS": "NO", "TBB": "TB", "GBP": "GB"}
FIELDS = ("ecr_wk_l", "ecr_wk_na", "ecr_ros_l", "ecr_ros_na", "ecr_pre_l", "ecr_pre_na", "ecr_pre_fade")


def page_key(fp_page: str) -> str:
    return fp_page.replace("/nfl/rankings/", "").replace(".php", "").strip("/")


def _f(x) -> float | None:
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def _key(r: dict, pos: str) -> str | None:
    """A player's FantasyPros id; a defense's team (nflverse abbreviation)."""
    if pos == "DEF":
        t = (r.get("team") or r.get("tm") or "").upper()
        return "T:" + TEAM_FIX.get(t, t) if t else None
    return r.get("id") or None


def kind_of(page: str):
    if page in WEEK_PAGES:
        return "wk", WEEK_PAGES[page]
    if page in ROS_PAGES:
        return "ros", ROS_PAGES[page]
    if page == PRE_PAGE:
        return "pre", None
    return None, None


def pack_rows(rows, first_kickoff: dict[int, str]) -> dict:
    """rows: dicts of the archive (or the latest file). first_kickoff: {season: 'YYYY-MM-DD'}.
    Returns {"wk": {date: {pos: {key: ecr}}}, "ros": {...}, "pre": {season: {"date", pos: {key: ecr}}}}."""
    out = {"wk": {}, "ros": {}, "pre": {}}
    pre_all: dict[str, dict] = {}
    for r in rows:
        kind, pos = kind_of(page_key(r.get("fp_page", "")))
        if not kind:
            continue
        d = r.get("scrape_date")
        e = _f(r.get("ecr"))
        if not d or e is None:
            continue
        if kind == "pre":
            pos = FP_POS.get((r.get("pos") or "").rstrip("0123456789"))
            if not pos:
                continue
            k = _key(r, pos)
            if k:
                pre_all.setdefault(d, {}).setdefault(pos, {})[k] = e
            continue
        k = _key(r, pos)
        if k:
            out[kind].setdefault(d, {}).setdefault(pos, {})[k] = e
    # Preseason: the last cheatsheet scrape strictly before each season's first kickoff (and
    # after 1 July, so it is that season's draft board).
    dates = sorted(pre_all)
    for s, ko in first_kickoff.items():
        ok = [d for d in dates if f"{s}-07-01" <= d < ko]
        if ok:
            out["pre"][str(s)] = {"date": ok[-1], **pre_all[ok[-1]]}
    return out


def first_kickoffs(games: list[dict]) -> dict[int, str]:
    out: dict[int, str] = {}
    for g in games:
        if g.get("game_type") != "REG" or not g.get("gameday"):
            continue
        s = int(g["season"])
        out[s] = min(out.get(s, "9999"), g["gameday"])
    return out


def version_rows(batch: Path, commits: Path):
    """Rows of every committed version of db_fpecr_latest.csv (DynastyProcess's git history):
    `git cat-file --batch` output for the shas listed in `commits` ("<sha> <commit time>" lines,
    in the same order). Each row's date becomes the later of its scrape date and the commit's UTC
    date: a scrape counts only from when it was published."""
    order = [ln.split() for ln in Path(commits).read_text().splitlines() if ln.strip()]
    with Path(batch).open("rb") as fh:
        for sha, when in order:
            head = fh.readline().split()
            if len(head) < 3 or head[1] != b"blob":
                continue
            body = fh.read(int(head[2]))
            fh.read(1)
            for r in csv.DictReader(io.StringIO(body.decode("utf-8", "replace"))):
                r["scrape_date"] = max(r.get("scrape_date") or "", when[:10])
                yield r


def pack(src: Path, games_csv: Path | None = None, dest: Path = PACKED, versions: tuple | None = None) -> dict:
    """src: the archive (db_fpecr.csv.gz); versions: (batch, commits) of the latest file's history,
    which adds 2025-26 in-season, the 2025-26 preseason and the 2024 weeks the archive lacks."""
    games_csv = games_csv or CACHE / "games.csv"
    with Path(games_csv).open(newline="") as fh:
        fk = first_kickoffs(list(csv.DictReader(fh)))
    opener = gzip.open if str(src).endswith(".gz") else open

    def rows():
        with opener(src, "rt", newline="") as fh:
            yield from csv.DictReader(fh)
        if versions:
            yield from version_rows(*versions)
    packed = pack_rows(rows(), fk)
    dest.write_bytes(gzip.compress(json.dumps(packed, separators=(",", ":")).encode(), 9))
    return packed


def load(path: Path = PACKED) -> dict | None:
    return json.loads(gzip.decompress(Path(path).read_bytes())) if Path(path).exists() else None


def merge(a: dict, b: dict) -> dict:
    """b's scrapes added to a's (the live file on top of the archive)."""
    out = {"wk": dict(a.get("wk", {})), "ros": dict(a.get("ros", {})), "pre": dict(a.get("pre", {}))}
    for k in ("wk", "ros", "pre"):
        out[k].update(b.get(k, {}))
    return out


def ordinal(d: dict) -> dict:
    """{key: ecr} -> {key: 1-based rank by ecr} (ties keep the archive's order)."""
    return {k: i + 1 for i, (k, _) in enumerate(sorted(d.items(), key=lambda kv: kv[1]))}


def fp_to_sleeper(id_rows) -> dict:
    return {r["fantasypros_id"]: r["sleeper_id"] for r in id_rows
            if r.get("fantasypros_id") not in (None, "", "NA") and r.get("sleeper_id") not in (None, "", "NA")}


class ECR:
    """Point-in-time lookups: rank within position from the latest scrape before a date."""

    def __init__(self, packed: dict, fp2sl: dict):
        self.ranks = {"wk": {}, "ros": {}}
        for kind in ("wk", "ros"):
            for d, by_pos in (packed.get(kind) or {}).items():
                for pos, ecr in by_pos.items():
                    self.ranks[kind].setdefault(pos, {})[d] = self._ids(ordinal(ecr), pos, fp2sl)
        self.dates = {kind: {pos: sorted(v) for pos, v in by.items()} for kind, by in self.ranks.items()}
        self.pre = {}
        for s, rec in (packed.get("pre") or {}).items():
            self.pre[int(s)] = {"date": rec["date"],
                                **{pos: self._ids(ordinal(v), pos, fp2sl) for pos, v in rec.items() if pos != "date"}}

    @staticmethod
    def _ids(rk: dict, pos: str, fp2sl: dict) -> dict:
        if pos == "DEF":   # Sleeper's defense id is the team abbreviation (nflverse's, mostly)
            return {k[2:]: v for k, v in rk.items()}
        return {fp2sl[k]: v for k, v in rk.items() if k in fp2sl}

    def scrape(self, kind: str, pos: str, before: str) -> str | None:
        """The latest scrape date strictly before `before` (YYYY-MM-DD), within MAX_AGE days."""
        ds = self.dates.get(kind, {}).get(pos) or []
        i = bisect_left(ds, before)
        if not i:
            return None
        d = ds[i - 1]
        if (date.fromisoformat(before) - date.fromisoformat(d)) > timedelta(days=MAX_AGE[kind]):
            return None
        return d

    def rank(self, kind: str, pos: str, key: str, before: str) -> tuple[int | None, str | None]:
        d = self.scrape(kind, pos, before)
        if not d:
            return None, None
        return self.ranks[kind][pos][d].get(key), d

    def features(self, key: str | None, pos: str, season: int, before: str, games: float = 0.0) -> dict:
        """Fields for one row. None = no scrape at all (season not covered): the factor is missing,
        not "unranked". games: his games this season (the preseason rank fades with them)."""
        cap = CAP.get(pos, 60)
        out = dict.fromkeys(FIELDS)
        for kind in ("wk", "ros"):
            r, d = self.rank(kind, pos, key, before) if key else (None, self.scrape(kind, pos, before))
            if d:
                out[f"ecr_{kind}_l"] = math.log(min(r or cap, cap))
                out[f"ecr_{kind}_na"] = 0.0 if r else 1.0
        pre = self.pre.get(season)
        if pre and pre["date"] < before and pos in pre:
            r = pre[pos].get(key) if key else None
            out["ecr_pre_l"] = math.log(min(r or cap, cap))
            out["ecr_pre_na"] = 0.0 if r else 1.0
            out["ecr_pre_fade"] = out["ecr_pre_l"] / (1.0 + games / 4.0)
        return out


def live_rows(path: Path) -> list[dict]:
    with Path(path).open(newline="") as fh:
        return list(csv.DictReader(fh))


def check(packed: dict) -> dict:
    out = {}
    for kind in ("wk", "ros"):
        for d, by in packed[kind].items():
            s = int(d[:4]) if d[5:7] >= "08" else int(d[:4]) - 1
            c = out.setdefault(f"{kind}|{s}", {"scrapes": 0, "players": 0})
            c["scrapes"] += 1
            c["players"] += sum(len(v) for v in by.values())
    for s, rec in packed["pre"].items():
        out[f"pre|{s}"] = {"date": rec["date"], "players": sum(len(v) for k, v in rec.items() if k != "date")}
    return dict(sorted(out.items()))


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "pack":
        vers = (Path(sys.argv[3]), Path(sys.argv[4])) if len(sys.argv) >= 5 else None
        p = pack(Path(sys.argv[2]), versions=vers)
        print(json.dumps(check(p), indent=1))
        print(f"wrote {PACKED} ({PACKED.stat().st_size / 1e6:.1f} MB)")
    elif len(sys.argv) >= 2 and sys.argv[1] == "check":
        print(json.dumps(check(load()), indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
