"""Print the add-bar tables from add_bar.json:  python scripts/dev/addbar/show.py <add_bar.json>"""
import json
import sys

d = json.load(open(sys.argv[1]))
f = lambda m: "n/a" if not m or m.get("mean") is None else f"{m['mean']:+.2f} ± {m['se']:.2f} (z {m['z']})"   # noqa: E731


def bands(bs, title):
    print(f"\n## {title}\nband | n | bid | won | hit1 | hit4 | hitROS | gross1 | gross4 | net4 | netROS | hold 1/2/4")
    for b in bs:
        if b["n"]:
            print(b["band"], b["n"], b["bid"], b["won"], b["hit1"], b["hit4"], b["hit_ros"], f(b["gross1"]), f(b["gross4"]), f(b["net4"]), f(b["net_ros"]), b["hold"], sep=" | ")


def policy(p, title):
    print(f"\n## {title}\nbar | rows/tw | rows when any | tw with row | hit4 rows | hitROS rows | top right4 | top rightROS | won | FAAB/season | net4 v today | netROS v today | by season (4wk)")
    for b, v in p["bars"].items():
        print(b, v["rows_tw"], v["rows_when_any"], v["tw_with_row"], v["hit4_rows"], v["hit_ros_rows"], v["top_right4"], v["top_right_ros"], v["claims_won"],
              v["faab_season"], f(v["net4_v_today"]), f(v["net_ros_v_today"]), v["net4_v_today_by_season"], sep=" | ")
    print("nested:", json.dumps(p["nested"]))


print(d["n_rows"], "rows", d["n_team_weeks"], "team-weeks", d["bid_pool"])
bands(d["bands"], "every candidate, by shown gain"); bands(d["top_bands"], "the top row (rank 0) by its shown gain")
policy(d["policy"], "per bar (real rosters)")
for k in ("now", "later"):
    bands(d["by_type"][k]["bands"], "type " + k); policy(d["by_type"][k]["policy"], "type " + k)
for k in ("RB", "WR", "TE"):
    bands(d["by_pos"][k]["bands"], k); policy(d["by_pos"][k]["policy"], k)
print("\n## dollar sensitivity (net 4 weeks v today)")
for k, v in d["dollar"].items():
    print(k, {b: f(m) for b, m in v.items()})
print("\n## league hold"); [print(r) for r in d["league_hold"]]
for nm in ("replay", "replay_bids_doubled"):
    r = d[nm]
    print(f"\n## {nm} ({r['units']} team-seasons)\nbar | pts/season | v today | v today, FAAB left at 0.39 | by season | better/worse | FAAB | moves | lost | rows/tw | tw with row | kept drops")
    for b, v in r["bars"].items():
        print(b, v["pts_season"], f(v["v_today"]), f(v["v_today_faab_left_valued"]), v["by_season"], f"{v['teams_better']}/{v['teams_worse']}", v["faab_spent"], v["moves"], v["lost"], v["rows_tw"], v["tw_with_row"], v["kept_drops"], sep=" | ")
    print("nested:", json.dumps(r["nested"]))
