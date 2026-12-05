"""Probe (foundation phase 1): does a defense's man-coverage rate persist, and does it follow the
defensive play caller? Reads nflverse participation 2018-2025 and the play-caller list (network).
Prints league man rate by season, within-season and season-to-season correlations (rates
standardised within season), split by same / new play caller, and for callers who changed team.
Standard library only. Descriptive, all seasons at once: not a model test."""
import csv, io, sys, collections, statistics as st
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from sources import _get

PART = "https://github.com/nflverse/nflverse-data/releases/download/pbp_participation/pbp_participation_{s}.csv"
CALL = "https://raw.githubusercontent.com/samhoppen/NFL_public/main/data/all_playcallers.csv"
FIX = {"OAK": "LV", "SD": "LAC", "STL": "LA", "LAR": "LA"}


def corr(a, b):
    if len(a) < 5: return float("nan")
    ma, mb = st.mean(a), st.mean(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    den = (sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) ** 0.5
    return num / den if den else float("nan")


cnt = collections.defaultdict(lambda: [0, 0, 0])   # (season, defense, half) -> man, zone, single-high
for s in range(2018, 2026):
    body, _ = _get(PART.format(s=s))
    for r in csv.DictReader(io.StringIO(body.decode("utf-8"))):
        mz = r.get("defense_man_zone_type") or ""
        if not (mz.startswith("MAN") or mz.startswith("ZONE")): continue
        g = r["nflverse_game_id"].split("_")
        wk = int(g[1])
        if wk > 18: continue
        off = FIX.get(r["possession_team"], r["possession_team"])
        a, h = FIX.get(g[2], g[2]), FIX.get(g[3], g[3])
        d = h if off == a else a
        c = cnt[(s, d, 0 if wk <= 9 else 1)]
        c[0 if mz.startswith("MAN") else 1] += 1
        if (r.get("defense_coverage_type") or "") in ("COVER_1", "COVER_3", "COVER_0"): c[2] += 1
    del body

def rate(s, d, half=None, k=0):
    hs = (0, 1) if half is None else (half,)
    m = sum(cnt[(s, d, h)][k if k != 2 else 2] for h in hs) if k else sum(cnt[(s, d, h)][0] for h in hs)
    n = sum(cnt[(s, d, h)][0] + cnt[(s, d, h)][1] for h in hs)
    return m / n if n >= 100 else None

teams = sorted({d for (_, d, _) in cnt})
z = {}; z1 = {}
for s in range(2018, 2026):
    for key, store in ((0, z), (2, z1)):
        v = {d: rate(s, d, None, key) for d in teams}; v = {d: x for d, x in v.items() if x is not None}
        mu, sd = st.mean(v.values()), st.pstdev(v.values())
        for d, x in v.items(): store[(s, d)] = (x - mu) / sd
        if key == 0: print(s, "league man rate %.3f  sd across defenses %.3f  n defenses %d" % (mu, sd, len(v)))
h = [(rate(s, d, 0), rate(s, d, 1)) for s in range(2018, 2026) for d in teams]
h = [(a, b) for a, b in h if a is not None and b is not None]
print("within season, weeks 1-9 vs 10-18: r = %.2f (n %d)" % (corr(*zip(*h)), len(h)))

rows = list(csv.DictReader(io.StringIO(_get(CALL)[0].decode("utf-8"))))
dc = {}
for s in range(2017, 2026):
    c = collections.defaultdict(collections.Counter)
    for r in rows:
        if int(r["season"]) == s and int(r["week"]) <= 18: c[FIX.get(r["team"], r["team"])][r["def_play_caller"]] += 1
    for t, k in c.items(): dc[(s, t)] = k.most_common(1)[0][0]
same, new, moved_caller, moved_team = [], [], [], []
for s in range(2019, 2026):
    for d in teams:
        if (s, d) not in z or (s - 1, d) not in z: continue
        pair = (z[(s - 1, d)], z[(s, d)])
        if dc.get((s, d)) == dc.get((s - 1, d)): same.append(pair)
        else:
            new.append(pair)
            prev = [t for t in teams if dc.get((s - 1, t)) == dc.get((s, d)) and t != d and (s - 1, t) in z]
            if prev: moved_caller.append((z[(s - 1, prev[0])], z[(s, d)])); moved_team.append(pair)
for name, p in (("same caller, season to season", same), ("new caller: team's own last season", new),
                ("caller moved: HIS last team's rate", moved_caller), ("caller moved: NEW team's last season", moved_team)):
    print("%-40s r = %.2f (n %d)" % (name, corr(*zip(*p)) if p else float("nan"), len(p)))
p1 = [(z1[(s - 1, d)], z1[(s, d)]) for s in range(2019, 2026) for d in teams if (s, d) in z1 and (s - 1, d) in z1 and dc.get((s, d)) == dc.get((s - 1, d))]
print("single-high (cover 0/1/3) rate, same caller, season to season: r = %.2f (n %d)" % (corr(*zip(*p1)), len(p1)))
