"""nflverse inventory and connection check (research only; nothing live reads this).

What nflverse publishes, column by column, marked with what our code reads today, and proof the
connection works. Written for the 'nflverse unused data' review (owner, 29 Dec 2026).

    python3 scripts/dev/nflverse_unused/inventory.py probe   # HEAD requests: seasons, sizes, formats
    python3 scripts/dev/nflverse_unused/inventory.py fetch   # current-season files we read (each under 50 MB)
    python3 scripts/dev/nflverse_unused/inventory.py write   # reports/nflverse_unused_inventory.json
    python3 scripts/dev/nflverse_unused/inventory.py table   # the same, plus the report's two tables as Markdown

Method, and its limits:
  * Pages read (curl, saved in <SCRATCH>/pages): nflreadr reference index and articles, R/load_*.R,
    data-raw/dictionary_*.csv, the update-schedule article, nflverse.com/dictionary (29 tables, all of them
    served by an nflreadr function).
  * Datasets: every load_* function on nflreadr's reference index; release tag and file pattern from the
    function's R source (nflverse/nflreadr, R/load_*.R).
  * Seasons, sizes, formats: HEAD requests only (content-length of the .csv). Nothing is guessed.
  * Columns: the header of the newest published file (a range request or the fetched current file), joined to
    nflreadr's dictionary where one exists.
  * "Read": the column name is a string (or a word in a space-separated field list) in a file of ours that
    reads that dataset. read_live = such a file is imported, directly or not, by a board build or the weekly
    Blend training (LIVE_ROOTS); research_only = only files outside that set; unused = no reader names it.
    The feature store (fs_facts.py) keeps every column of the files it loads, so for those datasets the
    readers are the feature generators (scripts/fsg/*.py): a column is read when a generator names it.
    A name shared by two datasets in the same reader file counts for both (errs towards "read").
  * Scratch: <SCRATCH>/dl holds downloaded data only; <SCRATCH>/downloads.log has every download's bytes.
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import re
import subprocess
import sys
import time
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = ROOT / "scripts"
SCRATCH = Path("/tmp/claude-0/s/411218860976/scratchpad/nflverse_unused")
DL, PAGES = SCRATCH / "dl", SCRATCH / "pages"
LOG = SCRATCH / "downloads.log"
UA = "Mozilla/5.0 (compatible; data-inventory/1.0)"
REL = "https://github.com/nflverse/nflverse-data/releases/download"
RAW = "https://raw.githubusercontent.com"
FFO = "https://github.com/ffverse/ffopportunity/releases/download/latest-data"
DP = RAW + "/dynastyprocess/data/master/files"
SEASONS = [1999] + list(range(2016, 2027))
CUR = 2026
MAX_BYTES = 50 * 1024 * 1024
FORMATS = ("csv", "csv.gz", "parquet", "rds", "qs")
LIVE_ROOTS = ("build_board.py", "league_boards.py", "blend_live.py", "ci_gate.py", "dev/train_weekly.py")
STORE_READERS = ("fs_facts.py", "features_store.py", "fsg/*.py")

SCHED = "nflreadr 'nflverse Data Update and Availability Schedule' article"
# loader, dataset, tag, pattern ({s} season, {f} format), dictionary csv, stems that mark a reader file of ours,
# cadence, before_kickoff (yes/no/unknown + why), feature-store source (True when fs_facts.py loads it whole)
D = [
 ("load_pbp", "play by play", "pbp", REL + "/pbp/play_by_play_{s}.{f}", "pbp", ["play_by_play_"],
  "after each game window in season; cleanest Thursday (" + SCHED + ")", "no: a week's plays exist only after its games", False),
 ("load_participation", "play-by-play participation", "pbp_participation", REL + "/pbp_participation/pbp_participation_{s}.{f}",
  "participation", ["pbp_participation"], "2023 on: once, after the post-season (" + SCHED + ")",
  "no: published after the season ends (2026 not out)", False),
 ("load_player_stats", "player stats (week)", "stats_player", REL + "/stats_player/stats_player_week_{s}.{f}", "playerstats",
  ["stats_player_week", "player_weeks("], "with play by play, after each game window (" + SCHED + ")", "no: after the games", True),
 ("load_player_stats", "player stats (reg/post/regpost season totals)", "stats_player", REL + "/stats_player/stats_player_reg_{s}.{f}",
  "playerstats_reg", ["stats_player_reg", "stats_player_post"], "with play by play", "no: after the games", False),
 ("load_team_stats", "team stats (week)", "stats_team", REL + "/stats_team/stats_team_week_{s}.{f}", "teamstats",
  ["stats_team_week", "team_weeks("], "with play by play, after each game window (" + SCHED + ")", "no: after the games", True),
 ("load_team_stats", "team stats (reg/post/regpost season totals)", "stats_team", REL + "/stats_team/stats_team_reg_{s}.{f}",
  "teamstats_reg", ["stats_team_reg", "stats_team_post"], "with play by play", "no: after the games", False),
 ("load_snap_counts", "snap counts (PFR)", "snap_counts", REL + "/snap_counts/snap_counts_{s}.{f}", "snap_counts", ["snap_counts"],
  "several times a day in season, when PFR posts (" + SCHED + ")", "no: after the games", True),
 ("load_injuries", "injury reports", "injuries", REL + "/injuries/injuries_{s}.{f}", "injuries", ["injuries/injuries", "injuries_"],
  "daily in season (" + SCHED + ")", "yes: the week's practice and game-status lines are posted Wed-Fri before the games "
  "(we read it live; it can lag the report by hours)", True),
 ("load_rosters", "rosters (season)", "rosters", REL + "/rosters/roster_{s}.{f}", "rosters", ["download/rosters/roster_", "}/rosters/roster_"],
  "daily, all year (" + SCHED + ")", "yes: not keyed by week (latest roster); no history of when a row changed", False),
 ("load_rosters_weekly", "rosters (weekly)", "weekly_rosters", REL + "/weekly_rosters/roster_weekly_{s}.{f}", "rosters",
  ["roster_weekly"], "daily, all year (" + SCHED + ")", "unknown: a week's rows carry no timestamp; we read earlier weeks only", True),
 ("load_depth_charts", "depth charts", "depth_charts", REL + "/depth_charts/depth_charts_{s}.{f}", "depth_charts", ["depth_charts"],
  "daily, all year; from 2025 each update is appended with a timestamp (" + SCHED + ")",
  "yes from 2025 (timestamped snapshots); to 2024 a week's chart has no timestamp", True),
 ("load_nextgen_stats", "Next Gen Stats (passing, receiving, rushing)", "nextgen_stats", REL + "/nextgen_stats/ngs_{k}.{f}",
  "nextgenstats", ["ngs_"], "nightly in season, when NGS posts (" + SCHED + ")", "no: after the games", True),
 ("load_pfr_advstats", "PFR advanced stats (week: pass, rush, rec, def)", "pfr_advstats", REL + "/pfr_advstats/advstats_week_{k}_{s}.{f}",
  "pfr_passing", ["advstats_week"], "several times a day in season, when PFR posts (" + SCHED + ")", "no: after the games", True),
 ("load_pfr_advstats", "PFR advanced stats (season: pass, rush, rec, def)", "pfr_advstats", REL + "/pfr_advstats/advstats_season_{k}.{f}",
  "pfr_passing", ["advstats_season"], "with the weekly files", "no: after the games", False),
 ("load_espn_qbr", "ESPN QBR (week level)", "espn_data", REL + "/espn_data/qbr_week_level.{f}", "espn_qbr", ["qbr_week_level"],
  "unknown (not in the schedule article); see last-modified", "no: after the games", True),
 ("load_espn_qbr", "ESPN QBR (season level)", "espn_data", REL + "/espn_data/qbr_season_level.{f}", "espn_qbr", ["qbr_season_level"],
  "unknown (not in the schedule article); see last-modified", "no: after the games", False),
 ("load_ftn_charting", "FTN charting", "ftn_charting", REL + "/ftn_charting/ftn_charting_{s}.{f}", "ftn_charting", ["ftn_charting"],
  "several times a day in season, when FTN posts (" + SCHED + ")", "no: after the games", False),
 ("load_schedules", "schedules, results and lines", "schedules", REL + "/schedules/games.{f}", "schedules",
  ["SCHEDULE_URL", "schedule_all(", "games.csv"], "whenever the games file changes; every few minutes on game days (" + SCHED + ")",
  "yes for kickoff, rest, lines, roof, surface, coaches, stadium; no for scores, overtime, as-played temp and wind", False),
 ("load_draft_picks", "draft picks (PFR)", "draft_picks", REL + "/draft_picks/draft_picks.{f}", "draft_picks", ["draft_picks.csv", "DRAFT_URL"],
  "yearly (after the draft); career totals refresh", "yes for the pick itself; career totals (games, AV, stats) are as of the file's date", True),
 ("load_combine", "combine (PFR)", "combine", REL + "/combine/combine.{f}", "combine", ["combine.csv", "combine/combine"],
  "yearly (March)", "yes: known before the season", True),
 ("load_contracts", "contracts (OverTheCap)", "contracts", REL + "/contracts/historical_contracts.{f}", "contracts", ["historical_contracts"],
  "unknown (not in the schedule article); see last-modified", "unknown: latest state only, no date a contract row was first published", False),
 ("load_officials", "officials", "officials", REL + "/officials/officials.{f}", "officials", ["officials/officials"],
  "irregular (scripts/fsg/game.py:48)", "unknown: no date per assignment (scripts/fsg/game.py:48)", False),
 ("load_players", "players (ids and bio)", "players", REL + "/players/players.{f}", "players", ["players/players", "players.csv"],
  "daily (with rosters)", "yes: bio and ids, not keyed by week", False),
 ("load_teams", "teams (names, colours, logos)", "teams", REL + "/teams/teams_colors_logos.{f}", None, ["teams_colors_logos"],
  "rarely", "yes: static", False),
 ("load_trades", "NFL trades", "trades", REL + "/trades/trades.{f}", "trades", ["trades/trades", "trades.csv"],
  "unknown (not in the schedule article); see last-modified", "yes: each trade has its date", False),
 ("load_transactions", "transactions", "transactions", REL + "/transactions/transactions_{s}.{f}", "transactions", ["transactions/transactions"],
  "daily, with rosters (" + SCHED + ")", "yes: each transaction has its date", False),
 ("load_ff_opportunity", "ffopportunity expected points (weekly)", "ffverse/ffopportunity latest-data", FFO + "/ep_weekly_{s}.{f}",
  "ff_opportunity_weekly", ["ep_weekly"], "unknown; see last-modified", "no: after the games", True),
 ("load_ff_opportunity", "ffopportunity expected points (per pass play, per rush play)", "ffverse/ffopportunity latest-data",
  FFO + "/ep_pbp_{k}_{s}.{f}", "ff_opportunity_pbp", ["ep_pbp_"], "unknown; see last-modified", "no: after the games", False),
 ("load_ff_playerids", "player id map (DynastyProcess)", "dynastyprocess/data", DP + "/db_playerids.{f}", "ff_playerids",
  ["db_playerids", "ID_MAP_URL", "pfr_map("], "unknown; see last-modified", "yes: ids, not keyed by week", False),
 ("load_ff_rankings", "FantasyPros expert ranks (DynastyProcess: draft, week, all)", "dynastyprocess/data", DP + "/db_fpecr_latest.{f}",
  "ff_rankings", ["db_fpecr", "fp_latest_weekly"], "weekly scrape", "yes, dated by scrape; policy: expert ranks are the Blend's RB/TE weekly "
  "member only (CLAUDE.md 'Expert ranks: one use only')", False),
 ("load_from_url", "(helper: loads any URL; no dataset)", None, None, None, [], "n/a", "n/a", False),
]
KINDS = {"load_nextgen_stats": ("passing", "receiving", "rushing"), "load_pfr_advstats": ("pass", "rush", "rec", "def"),
         "load_ff_opportunity": ("pass", "rush")}
# The URL exactly as our code builds it for the current season: (dataset, url, file:line of the reader)
CONNECTION = [
 ("player stats (week)", REL + f"/stats_player/stats_player_week_{CUR}.csv", "scripts/sources.py:155"),
 ("team stats (week)", REL + f"/stats_team/stats_team_week_{CUR}.csv", "scripts/sources.py:160"),
 ("snap counts (PFR)", REL + f"/snap_counts/snap_counts_{CUR}.csv", "scripts/sources.py:164"),
 ("injury reports", REL + f"/injuries/injuries_{CUR}.csv", "scripts/sources.py:169"),
 ("rosters (weekly)", REL + f"/weekly_rosters/roster_weekly_{CUR}.csv", "scripts/sources.py:176"),
 ("schedules, results and lines (nfldata games.csv)", RAW + "/nflverse/nfldata/master/data/games.csv", "scripts/sources.py:22"),
 ("depth charts", REL + f"/depth_charts/depth_charts_{CUR}.csv", "scripts/qb_context.py:425"),
 ("play by play (.csv)", REL + f"/pbp/play_by_play_{CUR}.csv", "scripts/qb_context.py:106"),
 ("play by play (.csv.gz)", REL + f"/pbp/play_by_play_{CUR}.csv.gz", "scripts/fs_facts_pbp.py:90"),
 ("play-by-play participation", REL + f"/pbp_participation/pbp_participation_{CUR}.csv", "scripts/fs_facts_scheme.py:96"),
 ("FTN charting", REL + f"/ftn_charting/ftn_charting_{CUR}.csv", "scripts/fs_facts_scheme.py:97"),
 ("PFR advanced stats week pass", REL + f"/pfr_advstats/advstats_week_pass_{CUR}.csv", "scripts/def_components.py:156"),
 ("PFR advanced stats week rush", REL + f"/pfr_advstats/advstats_week_rush_{CUR}.csv", "scripts/features.py:249"),
 ("PFR advanced stats week rec", REL + f"/pfr_advstats/advstats_week_rec_{CUR}.csv", "scripts/features.py:249"),
 ("PFR advanced stats week def", REL + f"/pfr_advstats/advstats_week_def_{CUR}.csv", "scripts/def_absences.py:110"),
 ("Next Gen Stats passing", REL + "/nextgen_stats/ngs_passing.csv.gz", "scripts/fs_facts.py:109"),
 ("Next Gen Stats receiving", REL + "/nextgen_stats/ngs_receiving.csv.gz", "scripts/ngs.py:32"),
 ("Next Gen Stats rushing", REL + "/nextgen_stats/ngs_rushing.csv.gz", "scripts/ngs.py:32"),
 ("ESPN QBR (week level)", REL + "/espn_data/qbr_week_level.csv", "scripts/fs_facts_game.py:63"),
 ("draft picks (PFR)", REL + "/draft_picks/draft_picks.csv", "scripts/calibrate.py:47"),
 ("combine (PFR)", REL + "/combine/combine.csv", "scripts/fs_facts.py:764"),
 ("ffopportunity expected points (weekly)", FFO + f"/ep_weekly_{CUR}.csv", "scripts/features.py:29"),
 ("player id map (DynastyProcess)", DP + "/db_playerids.csv", "scripts/sources.py:24"),
]
_last = [0.0]


def _curl(args, out=None):
    wait = 0.27 - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    cmd = ["curl", "-sS", "-L", "--max-time", "120", "-A", UA] + args
    r = subprocess.run(cmd, capture_output=True, stdout=None if out is None else None)
    _last[0] = time.time()
    return r


def head(url):
    """{status, bytes, last_modified} of the final response of a HEAD request (redirects followed)."""
    r = _curl(["-I", url])
    blocks = [b for b in re.split(r"\r?\n\r?\n", r.stdout.decode("latin-1")) if b.strip().startswith("HTTP")]
    if not blocks:
        return {"status": 0, "bytes": None, "last_modified": None, "error": r.stderr.decode()[:120]}
    b = blocks[-1]
    st = int(b.split()[1])
    h = {k.strip().lower(): v.strip() for k, v in (ln.split(":", 1) for ln in b.splitlines()[1:] if ":" in ln)}
    return {"status": st, "bytes": int(h["content-length"]) if st == 200 and h.get("content-length") else None,
            "last_modified": h.get("last-modified")}


def download(url, name, byte_range=None):
    """Fetch into dl/ (data only); logs the bytes. Returns the path or None."""
    DL.mkdir(parents=True, exist_ok=True)
    p = DL / name
    if not p.exists():
        r = _curl((["-r", byte_range] if byte_range else []) + ["-f", "-o", str(p), url])
        if r.returncode != 0 or not p.exists():
            p.unlink(missing_ok=True)
            return None
        with LOG.open("a") as fh:
            fh.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\t{p.stat().st_size}\t{byte_range or 'whole'}\t{url}\n")
    return p


def _expand(pattern, loader):
    return [pattern.replace("{k}", k) for k in KINDS.get(loader, ("",))] if "{k}" in pattern else [pattern]


def probe():
    out = json.loads((SCRATCH / "probe.json").read_text()) if (SCRATCH / "probe.json").exists() else {}

    def h(url):
        if url not in out:
            out[url] = head(url)
        return out[url]
    for loader, name, tag, pattern, *_ in D:
        if not pattern:
            continue
        for pat in _expand(pattern, loader):
            if "{s}" in pat:
                have = {s: h(pat.format(s=s, f="csv"))["status"] == 200 for s in SEASONS}
                if not have[1999] and have[2016]:          # first season: bisect 2000-2016 (assumes no gaps)
                    lo, hi = 1999, 2016
                    while hi - lo > 1:
                        mid = (lo + hi) // 2
                        lo, hi = (lo, mid) if h(pat.format(s=mid, f="csv"))["status"] == 200 else (mid, hi)
                sample = max((s for s in have if have[s]), default=None)
                for f in FORMATS[1:]:
                    if sample:
                        h(pat.format(s=sample, f=f))
            else:
                for f in FORMATS:
                    h(pat.format(f=f))
        (SCRATCH / "probe.json").write_text(json.dumps(out, indent=1))
        print(name, "probed", flush=True)
    for _n, url, _w in CONNECTION:
        out[url] = head(url)                               # always fresh for the connection table
    for extra in (RAW + "/nflverse/nfldata/master/data/draft_values.csv", RAW + "/nflverse/nfldata/master/data/standings.csv",
                  DP + "/fp_latest_weekly.csv", DP + "/db_fpecr.csv.gz", REL + "/stats_player/stats_player_post_2025.csv",
                  REL + "/stats_player/stats_player_regpost_2025.csv"):
        h(extra)
    (SCRATCH / "probe.json").write_text(json.dumps(out, indent=1))


def fetch():
    pr = json.loads((SCRATCH / "probe.json").read_text())
    for name, url, _w in CONNECTION:
        p = pr.get(url, {})
        if p.get("status") == 200 and (p.get("bytes") or MAX_BYTES + 1) <= MAX_BYTES and not url.endswith(f"play_by_play_{CUR}.csv"):
            print(name, bool(download(url, url.rsplit("/", 1)[-1])), p["bytes"], flush=True)
    # headers of files we do not fetch whole: the first 256 KB
    for loader, name, tag, pattern, *_ in D:
        for pat in _expand(pattern, loader) if pattern else []:
            seasons = sorted({int(m.group(1)) for u, v in pr.items() if v["status"] == 200 and "{s}" in pat
                              for m in [re.fullmatch(re.escape(pat).replace(r"\{s\}", r"(\d{4})").replace(r"\{f\}", "csv"), u)] if m})
            url = pat.format(s=seasons[-1] if seasons else CUR, f="csv")
            fn = url.rsplit("/", 1)[-1]
            if pr.get(url, {}).get("status") == 200 and not (DL / fn).exists():
                print("header", fn, bool(download(url, "head_" + fn, "0-262143")), flush=True)
    # a file we read that is over the size cap: its last 256 KB, for the newest row
    for name, url, _w in CONNECTION:
        fn, p = url.rsplit("/", 1)[-1], pr.get(url, {})
        if p.get("status") == 200 and not (DL / fn).exists() and p.get("bytes"):
            print("tail", fn, bool(download(url, "tail_" + fn, f"{p['bytes'] - 262144}-{p['bytes'] - 1}")), flush=True)


# ------------------------------------------------------------------------------------------------ columns
def header_of(url):
    fn = url.rsplit("/", 1)[-1]
    for p in (DL / fn, DL / ("head_" + fn)):
        if p.exists():
            op = gzip.open if fn.endswith(".gz") and p.name == fn else open
            with op(p, "rt", newline="", encoding="utf-8", errors="replace") as fh:
                return next(csv.reader(fh))
    return None


COM = {"playerstats": ["player_stats_week"], "playerstats_reg": ["player_stats_reg"], "teamstats": ["team_stats_week"],
       "teamstats_reg": ["team_stats_reg"], "nextgenstats": ["ngs_passing", "ngs_receiving", "ngs_rushing"],
       "ff_opportunity_weekly": ["ff_opportunity_weekly"], "ff_opportunity_pbp": ["ff_opportunity_pbp_pass", "ff_opportunity_pbp_rush"]}


def com_tables():
    """{table: [columns]} from the data embedded in https://nflverse.com/dictionary/ (saved in PAGES)."""
    f = PAGES / "https___nflverse_com_dictionary_.html"
    if not f.exists():
        return {}
    m = re.search(r"<script[^>]*application/json[^>]*>(.*?)</script>", f.read_text(errors="replace"), flags=re.S)
    return {x["name"]: [c["name"] for c in x["columns"]] for x in json.loads(m.group(1))["tables"]} if m else {}


def dictionary(name):
    """Columns of a dataset's data dictionary: nflverse.com/dictionary first (it is built from the data), else
    nflreadr's data-raw/dictionary_<name>.csv."""
    com = com_tables()
    names = COM.get(name, [name])
    if name and all(n in com for n in names):
        out = []
        for n in names:
            out += [c for c in com[n] if c not in out]
        return out
    p = PAGES / "dict" / f"{name}.csv"
    if not name or not p.exists() or p.stat().st_size < 50:
        return None
    txt = p.read_text(encoding="utf-8-sig")
    rows = list(csv.reader(io.StringIO(txt), delimiter=";" if txt.splitlines()[0].count(";") > txt.splitlines()[0].count(",") else ","))
    return [r[0].strip() for r in rows[1:] if r and r[0].strip()]


def _strings(path):
    """Every string literal of a file that is one identifier or a space-separated list of them (field lists),
    with its line: {word: first line}. Docstrings and prose never match (they hold punctuation or capitals)."""
    out = {}
    try:
        toks = list(tokenize.generate_tokens(io.StringIO(path.read_text()).readline))
    except (tokenize.TokenError, SyntaxError):
        return out
    for t in toks:
        if t.type == tokenize.STRING:
            body = re.sub(r"^[rbuRBU]*('''|\"\"\"|'|\")|('''|\"\"\"|'|\")$", "", t.string)
        elif tokenize.tok_name[t.type] == "FSTRING_MIDDLE":
            body = t.string
        else:
            continue
        if re.fullmatch(r"\s*[a-z0-9_]+(\s+[a-z0-9_]+)*\s*", body):
            for w in body.split():
                out.setdefault(w, t.start[0])
    return out


def live_files():
    """Files reachable by import from a board build or the weekly Blend training."""
    seen, todo = set(), [SCRIPTS / r for r in LIVE_ROOTS]
    while todo:
        p = todo.pop()
        if p in seen or not p.exists():
            continue
        seen.add(p)
        txt = p.read_text()
        mods = set(re.findall(r"^\s*(?:import|from)\s+([A-Za-z_][\w.]*)", txt, flags=re.M))
        mods |= {m.strip().split(" as ")[0] for grp in re.findall(r"^\s*import\s+([\w., ]+)$", txt, flags=re.M) for m in grp.split(",")}
        for m in mods:
            parts = m.split(".")
            for cand in (SCRIPTS / (parts[0] + ".py"), SCRIPTS / "/".join(parts[:2]) if len(parts) > 1 else None,
                         SCRIPTS / ("/".join(parts) + ".py")):
                if cand and cand.suffix == ".py" and cand.exists():
                    todo.append(cand)
            if parts[0] in ("fsg", "features_store"):
                todo += list((SCRIPTS / "fsg").glob("*.py"))
    return seen


def all_files():
    return [p for p in SCRIPTS.rglob("*.py") if "dev" not in p.relative_to(SCRIPTS).parts]


RESEARCH_REPORTS = {"ngs.py": "reports/rules_detail.md 'Data' (NGS tested, not an own_model input)",
                    "route_share.py": "CLAUDE.md 'Adopted inputs' (route share dormant)", "coverage.py": "reports/audit_coverage_model_2026_12_04.md",
                    "blitz.py": "reports/research_blitz_share.md", "research_blitz_share.py": "reports/research_blitz_share.md",
                    "research_prospect_profile.py": "reports/research_prospect_profile.md", "prospect_eval.py": "reports/keepers_prospect.md"}


def usage(stems, cols, store, texts, strings, live):
    """{col: (status, where)}"""
    readers = [p for p in texts if any(s in texts[p] for s in stems)]
    if store:
        readers += [p for pat in STORE_READERS for p in SCRIPTS.glob(pat) if p not in readers]
    out = {}
    for c in cols:
        hits = sorted(((p in live, p) for p in readers if c in strings[p]), key=lambda x: (not x[0], str(x[1])))
        if not hits:
            out[c] = ("unused", "")
            continue
        is_live, p = hits[0]
        where = f"{p.relative_to(ROOT)}:{strings[p][c]}"
        fit = next((q for lv, q in hits if q.name.endswith("_fit.py")), None)
        if not is_live and fit:                 # an offline fit whose saved parameters a build reads
            is_live, where = True, f"{fit.relative_to(ROOT)}:{strings[fit][c]} (offline fit; its saved parameters are live)"
        if not is_live:
            rep = RESEARCH_REPORTS.get(p.name)
            where += f" ({rep})" if rep else " (research script, not imported by a build)"
        out[c] = ("read_live" if is_live else "research_only", where)
    return out, sorted(str(p.relative_to(ROOT)) for p in readers)


PBP_FAMILIES = [   # first match wins; every dictionary column lands in exactly one
 ("expected pass / pass over expected", r"xpass|pass_oe"),
 ("completion probability", r"cp|cpoe"),
 ("expected YAC", r"xyac_.*"),
 ("win probability", r".*wp.*"),
 ("expected points and EPA", r"ep|epa|.*_epa|.*_prob"),
 ("drive and series", r"drive|drive_.*|fixed_drive.*|series.*|ydsnet"),
 ("penalties and replay", r"penalty.*|replay_or_challenge.*|first_down_penalty"),
 ("laterals", r"lateral_.*"),
 ("fumbles", r"fumble.*|forced_fumble.*|fumbled_.*"),
 ("pressure, sacks and hits", r"qb_hit.*|sack.*|half_sack.*|tackled_for_loss|tackle_for_loss.*"),
 ("tackles and pass defence", r"solo_tackle.*|assist_tackle.*|tackle_with_assist.*|pass_defense.*|interception_player.*"),
 ("special teams: punts, kickoffs, returns", r"punt.*|kickoff.*|touchback|own_kickoff.*|return_.*|special_teams_play|st_play_type|"
  r"home_opening_kickoff|special|blocked_player.*"),
 ("kicks and conversions", r"field_goal.*|kick_distance|extra_point.*|two_point.*|defensive_two_point.*|defensive_extra_point.*|kicker_.*"),
 ("air yards and pass detail", r"air_yards|yards_after_catch|pass_length|pass_location|incomplete_pass|complete_pass|interception|"
  r"pass_attempt|pass_touchdown|passing_yards|receiving_yards|qb_dropback|qb_scramble|qb_spike|qb_kneel|pass"),
 ("run detail", r"run_location|run_gap|rush_attempt|rush_touchdown|rushing_yards|rush"),
 ("down conversions", r"first_down.*|third_down.*|fourth_down.*|success"),
 ("scoring plays", r"touchdown|td_.*|safety.*|return_touchdown|sp"),
 ("timeouts", r".*timeout.*"),
 ("score state", r".*_score|.*_score_post|score_differential.*|total_home_score|total_away_score"),
 ("personnel and formation", r"shotgun|no_huddle"),
 ("passer, rusher, receiver ids", r"passer.*|rusher.*|receiver.*|name|id|jersey_number|fantasy.*"),
 ("weather and venue", r"weather|roof|surface|temp|wind|stadium.*|game_stadium|location"),
 ("lines, result and coaches", r"result|total|spread_line|total_line|div_game|home_coach|away_coach"),
 ("clock, down and field position", r"quarter_.*|half_seconds.*|game_seconds.*|game_half|qtr|down|goal_to_go|time|yrdln|ydstogo|"
  r"yardline_100|side_of_field|play_clock|end_clock_time|end_yard_line|order_sequence|time_of_day|start_time|out_of_bounds"),
 ("play description and type", r"desc|play_type.*|yards_gained|play|aborted_play|play_deleted"),
 ("game and team ids", r"play_id|game_id|old_game_id|nfl_api_id|home_team|away_team|season_type|season|week|posteam.*|defteam|game_date"),
]
STATS_FAMILIES = [
 ("ids, team and game", r"player_id|player_name|player_display_name|position|position_group|headshot_url|season|week|season_type|team|"
  r"opponent_team|game_id|recent_team|games"),
 ("fantasy points", r"fantasy_points.*"),
 ("passing efficiency (EPA, CPOE, air yards, first downs)", r"passing_epa|passing_cpoe|pacr|passing_air_yards|passing_yards_after_catch|"
  r"passing_first_downs|dakota"),
 ("sacks and fumbles", r"sack.*|.*fumble.*"),
 ("passing volume", r"completions|attempts|passing_.*"),
 ("rushing efficiency (EPA, first downs)", r"rushing_epa|rushing_first_downs"),
 ("rushing volume", r"carries|rushing_.*"),
 ("receiving shares and air yards (target share, air-yards share, WOPR, RACR, EPA)", r"target_share|air_yards_share|wopr|racr|"
  r"receiving_air_yards|receiving_yards_after_catch|receiving_epa|receiving_first_downs"),
 ("receiving volume", r"targets|receptions|receiving_.*"),
 ("kicking", r"fg_.*|pat_.*|gwfg_.*"),
 ("defence (tackles, sacks, interceptions, pass defence)", r"def_.*"),
 ("returns, penalties and other", r"punt_return.*|kickoff_return.*|special_teams_tds|misc_yards|penalt.*|.*"),
]


LEGACY = "in the nflreadr dictionary but not in the file (old names)"


def families(rules, cols, use, gone=()):
    out = {}
    for c in cols:
        fam = LEGACY if c in gone else next((f for f, rx in rules if re.fullmatch(rx, c)), "other")
        out.setdefault((fam, "unused" if c in gone else use[c][0]), []).append(c)
    order = [f for f, _ in rules] + ["other", LEGACY]
    return [{"family": f, "columns": cs, "status": st,
             "where": "; ".join(sorted({use[c][1] for c in cs if use[c][1]})[:3])}
            for (f, st), cs in sorted(out.items(), key=lambda kv: (order.index(kv[0][0]), kv[0][1]))]


def seasons_in(url):
    """(first, last) season in a fetched one-file dataset, or None."""
    p = DL / url.rsplit("/", 1)[-1]
    if not p.exists():
        return None
    op = gzip.open if p.name.endswith(".gz") else open
    with op(p, "rt", newline="", encoding="utf-8", errors="replace") as fh:
        rd = csv.DictReader(fh)
        k = next((c for c in ("season", "draft_year") if c in (rd.fieldnames or [])), None)
        ss = {int(r[k]) for r in rd if (r.get(k) or "").isdigit()} if k else set()
    return (min(ss), max(ss)) if ss else None


def weeks_in(url):
    """Sorted weeks of the current season in a fetched file, or None."""
    p = DL / url.rsplit("/", 1)[-1]
    if not p.exists():
        return None
    op = gzip.open if p.name.endswith(".gz") else open
    with op(p, "rt", newline="", encoding="utf-8", errors="replace") as fh:
        rd = csv.DictReader(fh)
        f = rd.fieldnames or []
        wk = "game_week" if "game_week" in f else "week" if "week" in f else None
        if not wk or p.name in ("games.csv", "draft_picks.csv", "combine.csv"):
            return None
        return sorted({int(r[wk]) for r in rd if (r.get(wk) or "").isdigit() and int(r[wk]) > 0
                       and r.get("season", str(CUR)) == str(CUR)})


def sast(lm):
    if not lm:
        return "not sent"
    from datetime import timedelta
    from email.utils import parsedate_to_datetime
    return (parsedate_to_datetime(lm) + timedelta(hours=2)).strftime("%a %d %b %Y %H:%M")


def _mb(b):
    return None if b is None else round(b / 1e6, 2)


def newest(url):
    """Newest (season, week) in a fetched file, as words."""
    fn = url.rsplit("/", 1)[-1]
    p = DL / fn
    if not p.exists() and (DL / ("tail_" + fn)).exists() and (DL / ("head_" + fn)).exists():
        hdr = header_of(url)
        last = list(csv.reader((DL / ("tail_" + fn)).read_text(encoding="utf-8", errors="replace").splitlines()[1:]))
        first_rows = list(csv.reader((DL / ("head_" + fn)).read_text(encoding="utf-8", errors="replace").splitlines()[1:-1]))
        rows = [dict(zip(hdr, r)) for r in first_rows + last if len(r) == len(hdr)]
        if not rows:
            return "not fetched whole (over 50 MB); tail unreadable"
        r = rows[-1]
        key = ("snapshot " + max(x["dt"] for x in rows) if "dt" in r else None) or \
            f"{r.get('season', r.get('game_id', '')[:4])} Week {max(int(x['week']) for x in rows if x.get('week', '').isdigit())}"
        return f"{key} (first and last 256 KB of the file; over 50 MB, not fetched whole)"
    if not p.exists():
        return "not fetched"
    op = gzip.open if fn.endswith(".gz") else open
    with op(p, "rt", newline="", encoding="utf-8", errors="replace") as fh:
        rd = csv.DictReader(fh)
        f = rd.fieldnames or []
        best, n = None, 0
        for r in rd:
            n += 1
            try:
                if fn == "games.csv":
                    if r.get("result") in ("", "NA", None):
                        continue
                    k = (int(r["season"]), int(r["week"]))
                elif "dt" in f and "week" not in f:
                    k = (r["dt"],)
                elif "game_week" in f:
                    k = (int(r["season"]), int(r["game_week"]))
                elif "season" in f and "week" in f:
                    k = (int(r["season"]), int(r["week"]))
                elif "week" in f:
                    k = (CUR, int(r["week"]))
                elif "season" in f:
                    k = (int(r["season"]),)
                else:
                    continue
            except (ValueError, TypeError):
                continue
            best = k if best is None or k > best else best
    if best is None:
        return f"{n} rows (no season or week column)"
    if isinstance(best[0], str):
        return f"snapshot {best[0]}"
    return f"{best[0]} Week {best[1]}" + (" (latest game with a result)" if fn == "games.csv" else "") if len(best) == 2 else f"season {best[0]}"


def write():
    pr = json.loads((SCRATCH / "probe.json").read_text())
    files = all_files()
    texts = {p: p.read_text() for p in files}
    strings = {p: _strings(p) for p in files}
    live = live_files()
    inv = []
    for loader, name, tag, pattern, dic, stems, cadence, before, store in D:
        if not pattern:
            inv.append({"loader": loader, "dataset": name, "tag": None, "file_pattern": None, "formats": [], "first_season": None,
                        "last_season": None, "mb_per_season": None, "mb_2021_26": None, "cadence": cadence, "before_kickoff": before,
                        "status": "not a dataset", "columns_total": 0, "families": []})
            continue
        pats = _expand(pattern, loader)
        seasonal = "{s}" in pattern
        first = last = None
        per, tot, fmts, hdr, lastmod, basis_alt = {}, 0.0, set(), [], None, None
        for pat in pats:
            if seasonal:
                rx = re.compile(re.escape(pat).replace(r"\{s\}", r"(\d{4})").replace(r"\{f\}", "csv"))
                ok = {int(m.group(1)): v for u, v in pr.items() for m in [rx.fullmatch(u)] if m and v["status"] == 200}
                if not ok:
                    continue
                first = min(ok) if first is None else min(first, min(ok))
                last = max(ok) if last is None else max(last, max(ok))
                for s, v in ok.items():
                    if 2021 <= s <= 2026 and v["bytes"]:
                        per[s] = per.get(s, 0) + v["bytes"]
                sample = max(ok)
                lm = ok[sample]["last_modified"]
            else:
                sample = None
                v = pr.get(pat.format(f="csv"), {})
                if v.get("status") != 200:
                    alt = next((f for f in FORMATS if pr.get(pat.format(f=f), {}).get("status") == 200), None)
                    v = pr.get(pat.format(f=alt), {}) if alt else {}
                    basis_alt = alt
                tot += (v.get("bytes") or 0)
                lm = v.get("last_modified")
                lo_hi = seasons_in(pat.format(f="csv")) or seasons_in(pat.format(f="csv.gz"))
                if lo_hi:
                    first = lo_hi[0] if first is None else min(first, lo_hi[0])
                    last = lo_hi[1] if last is None else max(last, lo_hi[1])
            lastmod = lm or lastmod
            for f in FORMATS:
                if pr.get(pat.format(s=sample, f=f), {}).get("status") == 200:
                    fmts.add(f)
            h = header_of(pat.format(s=sample, f="csv")) or (header_of(pat.format(s=sample, f="csv.gz")) if not seasonal else None) or []
            hdr += [c for c in h if c not in hdr]
        dcols = dictionary(dic) or []
        cols = list(dcols) + [c for c in hdr if c not in dcols] if name.startswith(("play by play", "player stats")) and dcols else \
            (hdr or dcols)
        use, readers = usage(stems, cols, store, texts, strings, live)
        rules = PBP_FAMILIES if loader == "load_pbp" else STATS_FAMILIES if loader in ("load_player_stats", "load_team_stats") else \
            [("all columns", r".*")]
        gone = [c for c in dcols if hdr and c not in hdr and c in cols]
        for c in gone:
            use[c] = ("unused", "")
        fam = families(rules, cols, use, gone)
        sts = {u[0] for u in use.values()}
        status = "read_live" if "read_live" in sts else "research_only" if "research_only" in sts else "unused"
        if not readers:
            status = "unused"
        n = {s: sum(1 for u in use.values() if u[0] == s) for s in ("read_live", "research_only", "unused")}
        inv.append({
            "loader": loader, "dataset": name, "tag": tag, "file_pattern": pattern.replace(REL + "/", "").replace("{f}", "<format>"),
            "formats": [f for f in FORMATS if f in fmts],
            "first_season": first if first else "unknown (one file, not fetched whole)",
            "last_season": last if last else "unknown (one file, not fetched whole)", "one_file_all_seasons": not seasonal,
            "first_season_note": "" if not seasonal or first in (1999, None) or first > 2016 else "found by bisecting 2000-2016, assuming no gaps",
            "mb_per_season": {str(s): _mb(b) for s, b in sorted(per.items())} if seasonal else None,
            "mb_2021_26": _mb(sum(per.values())) if seasonal else _mb(tot) if tot else None,
            "size_basis": f"content-length of the .{basis_alt or 'csv'} from HEAD" + ("" if seasonal else " (the one file, every season)"),
            "last_modified": lastmod, "cadence": cadence, "before_kickoff": before, "status": status,
            "readers": readers if status != "unused" else [],
            "columns_total": len(cols), "columns_dictionary": len(dcols) or None,
            "dictionary_source": ("nflverse.com/dictionary" if dcols and all(n in com_tables() for n in COM.get(dic, [dic])) else
                                  f"nflreadr data-raw/dictionary_{dic}.csv" if dcols else "none found; columns are the file's header"), "columns_in_file": len(hdr) or None,
            "columns_in_file_not_in_dictionary": [c for c in hdr if dcols and c not in dcols],
            "columns_in_dictionary_not_in_file": [c for c in dcols if hdr and c not in hdr],
            "columns_read_live": n["read_live"], "columns_research_only": n["research_only"], "columns_unused": n["unused"],
            "families": fam})
    conn = []
    for name, url, where in CONNECTION:
        v = pr.get(url, {})
        conn.append({"dataset": name, "url": url, "built_at": where, "http_status": v.get("status"), "mb": _mb(v.get("bytes")),
                     "last_modified": v.get("last_modified"),
                     "last_modified_sast": sast(v.get("last_modified")), "weeks_2026": weeks_in(url),
                     "newest": newest(url) if v.get("status") == 200 else "no file"})
    loaders = sorted({d[0] for d in D})
    index = sorted(set(re.findall(r'href="(load_[a-z_0-9]+)\.html"', (PAGES / "index.html").read_text())))
    missing = sorted(set(index) - set(loaders))
    for d, row in zip(inv, D):
        pats = [re.compile(re.escape(x).replace(r"\{s\}", r"\d{4}").replace(r"\{f\}", r"csv(\.gz)?") + "$")
                for x in (_expand(row[3], row[0]) if row[3] else [])]
        d["connection"] = [c for c in conn if any(rx.match(c["url"]) for rx in pats)
                           or (row[0] == "load_schedules" and "nfldata" in c["url"])]
    assert sum(len(d["connection"]) for d in inv) == len(conn), "a connection row has no dataset"
    (ROOT / "reports" / "nflverse_unused_inventory.json").write_text(json.dumps(inv, indent=1) + "\n")
    print(f"loaders {len(loaders)} of {len(index)}; missing {missing}")
    for d in inv:
        if d["tag"]:
            print(f"{d['dataset'][:44]:44} {d['status']:13} cols {d['columns_total']:4} live {d['columns_read_live']:4} res "
                  f"{d['columns_research_only']:3} unused {d['columns_unused']:4} {d['first_season']}-{d['last_season']} "
                  f"MB21-26 {d['mb_2021_26']} {','.join(d['formats'])}")
    return inv, conn, index, missing


def _cite(d):
    w = sorted({f["where"].split(";")[0].split(" (")[0] for f in d["families"] if f["status"] == "read_live" and f["where"]})
    r = sorted({f["where"].split(";")[0].split(" (")[0] for f in d["families"] if f["status"] == "research_only" and f["where"]})
    return (w or r or [""])[0]


def table():
    """The two tables of reports/nflverse_unused.md, as Markdown (pasted into the report)."""
    inv, conn, index, missing = write()
    out = ["| Dataset | Our code builds it at | HTTP | Size MB | Last changed (SAST) | Newest rows | 2026 weeks in the file |", "|---|---|---|---|---|---|---|"]
    for c in conn:
        wk = c["weeks_2026"]
        wks = "" if not wk else (f"{wk[0]}-{wk[-1]}" + ("" if wk == list(range(wk[0], wk[-1] + 1)) else f" (missing {sorted(set(range(wk[0], wk[-1] + 1)) - set(wk))})"))
        out.append(f"| {c['dataset']} | `{c['built_at']}` | {c['http_status']} | {c['mb'] if c['mb'] is not None else ''} | "
                   f"{c['last_modified_sast']} | {c['newest']} | {wks} |")
    out += ["", "| Dataset (nflreadr function) | Status | Columns | Read live | Research only | Unused | Seasons | MB 2021-26 | Formats | "
            "A week's rows before its kickoffs? | First citation |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for d in inv:
        if not d["tag"]:
            out.append(f"| {d['dataset']} (`{d['loader']}`) | not a dataset | | | | | | | | | |")
            continue
        seas = f"{d['first_season']}-{d['last_season']}" if isinstance(d["first_season"], int) else "unknown"
        size = f"{d['mb_2021_26']}" + (" (one file, all seasons)" if d["one_file_all_seasons"] else "")
        out.append(f"| {d['dataset']} (`{d['loader']}`) | {d['status']} | {d['columns_total']} | {d['columns_read_live']} | "
                   f"{d['columns_research_only']} | {d['columns_unused']} | {seas} | {size} | {', '.join(d['formats'])} | "
                   f"{d['before_kickoff'].split(':')[0].split(' (')[0]} | {'`' + _cite(d) + '`' if _cite(d) else ''} |")
    (SCRATCH / "tables.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    {"probe": probe, "fetch": fetch, "write": write, "table": table}[sys.argv[1]]()
