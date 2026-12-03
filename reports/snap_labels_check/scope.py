import csv, collections, sys
sys.path.insert(0, "scripts")
KEEP = {"QB","RB","WR","TE","FB","K"}
allpos = collections.Counter(); hb = collections.Counter(); hbp = collections.defaultdict(set)
other = collections.defaultdict(lambda: collections.Counter())
for y in range(2020, 2027):
    # stats positions by (name, team, season)
    st = {}
    for r in csv.DictReader(open(f".cache/stats_player_week_{y}.csv")):
        if r["season_type"] == "REG" and r["position"] in KEEP:
            st[(r["player_display_name"], r["team"], int(r["week"]))] = r["position"]
    for r in csv.DictReader(open(f".cache/snap_counts_{y}.csv")):
        if r["game_type"] != "REG": continue
        p = r["position"]
        if float(r["offense_pct"] or 0) <= 0: continue
        allpos[p] += 1
        if p == "HB":
            hb[(y, r["team"])] += 1; hbp[(y, r["team"])].add(r["player"])
        elif p not in KEEP:
            sp = st.get((r["player"], r["team"], int(r["week"])))
            if sp: other[(p, sp)][(y, r["player"], r["team"])] += 1
print("labels with offence snaps:", dict(allpos.most_common()))
print("HB team-seasons:")
for k in sorted(hb): print(k, hb[k], sorted(hbp[k]))
print("total HB player-weeks", sum(hb.values()))
print("other dropped labels whose player has a stats row as QB/RB/WR/TE/FB/K that week:")
for k, c in sorted(other.items(), key=lambda x: -sum(x[1].values())):
    print(k, sum(c.values()), "player-weeks;", [(a, n) for a, n in c.most_common(8)])
