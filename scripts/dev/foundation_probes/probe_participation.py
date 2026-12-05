"""Probe (foundation phase 1): which seasons of nflverse participation exist and how full the
coverage columns are. Prints one line a season. Standard library only; reads the network."""
import csv, io, sys, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from sources import _get

URL = "https://github.com/nflverse/nflverse-data/releases/download/pbp_participation/pbp_participation_{s}.csv"
COLS = ("defense_man_zone_type", "defense_coverage_type", "offense_formation", "offense_personnel",
        "defense_personnel", "defenders_in_box", "number_of_pass_rushers", "time_to_throw", "was_pressure",
        "route", "offense_players", "defense_players", "players_on_play")
for s in [int(a) for a in sys.argv[1:]] or range(2016, 2027):
    try:
        body, meta = _get(URL.format(s=s), tries=1)
    except Exception as e:  # noqa: BLE001
        print(s, "MISSING", str(e)[:80]); continue
    rd = csv.DictReader(io.StringIO(body.decode("utf-8")))
    n = 0; fill = collections.Counter(); vals = {c: collections.Counter() for c in COLS[:2]}; games = set()
    for r in rd:
        n += 1; games.add(r.get("nflverse_game_id"))
        for c in COLS:
            v = r.get(c)
            if v not in (None, "", "NA"):
                fill[c] += 1
                if c in vals: vals[c][v] += 1
    wk = sorted({int(g.split("_")[1]) for g in games if g})
    print(s, "rows", n, "games", len(games), "weeks", wk[0], "-", wk[-1], "bytes", len(body),
          "cols", [c for c in COLS if c not in (rd.fieldnames or [])] and "missing:" + ",".join(c for c in COLS if c not in rd.fieldnames) or "all",
          {c: round(fill[c] / max(n, 1), 2) for c in COLS})
    for c in vals: print("   ", c, dict(vals[c].most_common(12)))
    print("    last-modified", {k: v for k, v in (meta or {}).items() if k.lower() in ("last-modified", "date")})
