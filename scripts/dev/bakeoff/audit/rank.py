"""The ranked table: every effect x position by measured cost (offline; reads rows_<pos>.json and sens_<pos>.json).

    .cache/venv/bin/python scripts/dev/bakeoff/audit/rank.py > .cache/blend/audit/rank.md

cost = max(0, -(ship's MAE gain over the champion on the affected starters, points a row)) x affected starter rows a
week: points of starter error a week the blend gives back to the champion there. Pooled cost sums the positions.
Response columns are all-rows means from sens_report.py (flag: points; opp: per 0.1 opp_allowed; game: per point);
"data" is the champion's response + its leftover (rows.py), the response the data supports.
Flag `gap`: the ship loses on the affected starters at z <= -1, or leaves an all-rows leftover at |z| >= 2 that is
at least as large as the champion's.
"""
from __future__ import annotations

import json
import math

import acommon as A

POS = ("WR", "RB", "TE")


def main():
    R = {p: json.loads((A.OUT / f"rows_{p}.json").read_text()) for p in POS}
    S = {p: json.loads((A.OUT / f"sens_{p}.json").read_text()) for p in POS}
    lines = []
    pooled = {}
    for p in POS:
        for nm, d in R[p]["effects"].items():
            if d["kind"] == "rank":
                continue
            g = d["gain_st"]
            s = S[p]["effects"][nm]["all"]
            la, lc = d["left_all_ship"], d["left_all_champ"]
            gap = ((g.get("z") or 0) <= -1) or (abs(la[1]) >= 2 and abs(la[0]) >= abs(lc[0]))
            lines.append((d["cost"], p, nm, d, s, gap))
            pooled[nm] = pooled.get(nm, 0.0) + d["cost"]
    lines.sort(key=lambda t: -t[0])
    print("| # | Effect | Pos | Starter rows a week | Ship vs champion, affected starters | Cost (pts a week) | "
          "Response all rows: ship / champion / data | Leftover all rows, ship (champion) | Gap? |")
    print("|---|---|---|---|---|---|---|---|---|")
    for i, (c, p, nm, d, s, gap) in enumerate(lines, 1):
        g = d["gain_st"]
        pts = g.get("gain", 0.0) if g.get("n") else 0.0
        la, lc = d["left_all_ship"], d["left_all_champ"]
        print(f"| {i} | {nm} | {p} | {d['per_week_st']:.1f} | {A.fmt_c(g)} ({pts:+.3f} pts) | {c:.3f} | "
              f"{s['ship']:+.3f} / {s['champ']:+.3f} / {s['data_champ']:+.3f} | {la[0]:+.2f} (z {la[1]:+.1f}) "
              f"[{lc[0]:+.2f}] | {'yes' if gap else ''} |")
    print("\nPooled over positions (pts a week): "
          + ", ".join(f"{n} {v:.3f}" for n, v in sorted(pooled.items(), key=lambda t: -t[1])))
    for p in POS:
        d = R[p]["effects"].get("rank")
        if d:
            print(f"\nRank leftover {p}: starters ship {d['left_st_ship'][0]:+.2f} (z {d['left_st_ship'][1]:+.1f}), "
                  f"all rows ship {d['left_all_ship'][0]:+.2f} (z {d['left_all_ship'][1]:+.1f}); champion "
                  f"{d['left_all_champ'][0]:+.2f} (z {d['left_all_champ'][1]:+.1f})")


if __name__ == "__main__":
    main()
