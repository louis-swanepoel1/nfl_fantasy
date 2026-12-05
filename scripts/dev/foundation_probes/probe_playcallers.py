"""Probe (foundation phase 1): coverage of the free play-caller list (offensive and defensive
play caller and head coach by team-game). Prints seasons, 2020+ rows, blanks, mid-season changes
and coordinators who changed teams. Standard library only; reads the network."""
import csv, io, sys, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from sources import _get

URL = "https://raw.githubusercontent.com/samhoppen/NFL_public/main/data/all_playcallers.csv"
rows = list(csv.DictReader(io.StringIO(_get(URL)[0].decode("utf-8"))))
by = collections.defaultdict(list)
for r in rows: by[int(r["season"])].append(r)
for s in sorted(by):
    if s < 2019: continue
    rs = by[s]; wk = sorted({int(r["week"]) for r in rs})
    blank = sum(1 for r in rs if not r["def_play_caller"] or r["def_play_caller"] == "NA")
    blank_o = sum(1 for r in rs if not r["off_play_caller"] or r["off_play_caller"] == "NA")
    teams = {r["team"] for r in rs}
    dc = collections.defaultdict(list)
    for r in sorted(rs, key=lambda r: int(r["week"])):
        if not dc[r["team"]] or dc[r["team"]][-1] != r["def_play_caller"]: dc[r["team"]].append(r["def_play_caller"])
    print(s, "rows", len(rs), "teams", len(teams), "weeks", wk[0], "-", wk[-1], "blank def", blank, "blank off", blank_o,
          "mid-season def changes", sum(1 for v in dc.values() if len(v) > 1))
first = {}
moves = collections.Counter()
last = {}
for s in sorted(by):
    for r in by[s]:
        if int(r["week"]) != min(int(x["week"]) for x in by[s] if x["team"] == r["team"]): continue
        d = r["def_play_caller"]
        if d in last and last[d][1] != r["team"] and s >= 2020: moves[s] += 1
        last[d] = (s, r["team"])
print("def play callers starting a season with a new team, by season:", dict(moves))
print("2026 sample:", [(r["team"], r["week"], r["def_play_caller"], r["head_coach"]) for r in by[max(by)][-3:]])
