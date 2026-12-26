"""cmp.py OFF.json ON.json: next week's WR top 36 (by the OFF number), and equality checks elsewhere."""
import json, sys
a, b = (json.load(open(p)) for p in sys.argv[1:3])
pos, name = a["pos"], a["name"]
out = {"warnings_off": a["warnings"], "warnings_on": b["warnings"],
       "next_recipe_off": a["next_week_recipe"], "next_recipe_on": b["next_week_recipe"],
       "public_has_recipe": [a["public_has_recipe"], b["public_has_recipe"]],
       "summary_on_next_recipe": (b["blend_summary"] or {}).get("next_recipe"),
       "positions_on": (b["blend_summary"] or {}).get("positions"),
       "fallback_on": (b["blend_summary"] or {}).get("fallback"),
       "guards_tripped_on": [g for g in b["guards"] if not g["ok"]][:6]}
def diff(x, y, keys):
    n = 0
    for k in set(x) | set(y):
        ex, ey = x.get(k) or {}, y.get(k) or {}
        if any(ex.get(f) != ey.get(f) for f in keys):
            n += 1
    return n
F = ("healthy", "mean", "value", "p_play", "neutral", "neutral_med")
out["this_week_entries_differ"] = diff(a["mv"], b["mv"], F)
for p in ("RB", "TE"):
    out[f"next_{p}_entries_differ"] = diff({k: v for k, v in a["nv"].items() if pos.get(k) == p},
                                          {k: v for k, v in b["nv"].items() if pos.get(k) == p}, F)
wr = [k for k in a["nv"] if pos.get(k) == "WR" and a["nv"][k].get("healthy") is not None and k in b["nv"]]
va = {k: a["nv"][k]["healthy"] for k in wr}; vb = {k: b["nv"][k]["healthy"] for k in wr}
top = sorted(wr, key=lambda k: -va[k])[:36]
rows = [(name.get(k), va[k], vb[k], round(vb[k] - va[k], 2)) for k in top]
out["wr_rows"] = len(wr)
out["wr_all_mean_abs_move"] = round(sum(abs(vb[k] - va[k]) for k in wr) / max(1, len(wr)), 3)
out["wr_all_moved_0.5+"] = sum(abs(vb[k] - va[k]) >= 0.5 for k in wr)
out["wr_top36_moved_0.5+"] = sum(abs(r[3]) >= 0.5 for r in rows)
out["wr_top36_mean_abs_move"] = round(sum(abs(r[3]) for r in rows) / len(rows), 3)
topb = sorted(wr, key=lambda k: -vb[k])[:36]
out["wr_enter"] = [(name.get(k), va[k], vb[k]) for k in topb if k not in top]
out["wr_leave"] = [(name.get(k), va[k], vb[k]) for k in top if k not in topb]
out["wr_later_kept"] = sum(1 for k in wr if b["nv"][k].get("later_healthy") == va[k])
out["wr_with_next_recipe"] = sum(1 for k in wr if b["nv"][k].get("next_recipe") == "this_week")
# rest of season: week+1 may move at WR; weeks after next must not; RB/TE identical
wk = a["week"]; later_diff = {"WR": 0, "RB": 0, "TE": 0}; nxt_diff = {"WR": 0, "RB": 0, "TE": 0}; n = {"WR": 0, "RB": 0, "TE": 0}
for k, r in a["ros"].items():
    p = pos.get(k); rb = b["ros"].get(k)
    if p not in n or not rb:
        continue
    n[p] += 1
    for basis in ("mean", "median"):
        wa, wb = r.get(basis) or {}, rb.get(basis) or {}
        if any(wa.get(w) != wb.get(w) for w in set(wa) | set(wb) if int(w) > wk + 1):
            later_diff[p] += 1
        if wa.get(str(wk + 1)) != wb.get(str(wk + 1)):
            nxt_diff[p] += 1
out["ros_players"] = n; out["ros_week_after_next_differ"] = later_diff; out["ros_next_week_differ"] = nxt_diff
json.dump(out, sys.stdout, indent=1, default=str); print()
print("| # | Player | Before | After | Move |\n|---|---|---|---|---|")
for i, r in enumerate(rows, 1):
    print(f"| {i} | {r[0]} | {r[1]:.2f} | {r[2]:.2f} | {r[3]:+.2f} |")
