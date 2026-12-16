"""Triggered recency: the report's tables from .cache/trigrec/score.json (names from .cache/db_playerids.csv).

    PY scripts/dev/trigrec/tables.py [GSIS_ID ...]     # extra ids: every 2026 row of that player (base -> new)
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "trigrec"))
WORK = ROOT / ".cache" / "trigrec"


def names():
    with (ROOT / ".cache" / "db_playerids.csv").open(newline="") as fh:
        return {r["gsis_id"]: r["name"] for r in csv.DictReader(fh) if r.get("gsis_id")}


def f(d):
    return f"{100 * (d.get('pct') or 0):+.2f}% (z {d.get('z') or 0:+.1f})"


def main():
    res = json.loads((WORK / "score.json").read_text())
    nm = names()
    print("| Pos | w | Pooled 2021-26 | 2021-25 (the pick) | Seasons won/tied | 2021 .. 2026 % | Moved rows | Moved starters | Top 12 | Top 24 |\n|---|---|---|---|---|---|---|---|---|---|")
    for pos in ("RB", "WR", "TE"):
        for w, g in res[pos]["grid"].items():
            seas = " ".join(f"{100 * v[0]:+.2f}" for v in g["seasons"].values())
            mark = " **(picked)**" if float(w) == res[pos]["pick"]["w"] else ""
            print(f"| {pos} | {w}{mark} | {f(g['pooled'])} | {f(g['pre'])} | {g['won_or_tied']}/6 | {seas} | {f(g['moved'])} (n {g['moved']['n']}) | "
                  f"{f(g['moved_st'])} (n {g['moved_st']['n']}) | {f(g['top12'])} | {f(g['top24'])} |")
    print("\n| Pos | Rows | Triggered | Moved | return | qb | mate | team | caller | jump |\n|---|---|---|---|---|---|---|---|---|---|")
    for pos in ("RB", "WR", "TE"):
        r = res[pos]
        print(f"| {pos} | {r['rows']} | {r['triggered']} | {r['moved']} | " + " | ".join(str(r["fired"][t]) for t in ("return", "qb", "mate", "team", "caller", "jump")) + " |")
    print("\n| Pos | w | Pooled | 2026 | Moved rows | protocol.verdict | Clearly harmful | Switch |\n|---|---|---|---|---|---|---|---|")
    for pos in ("RB", "WR", "TE"):
        p = res[pos]["pick"]
        why = p["path"] or ("no path: " + "; ".join(str(x) for x in p["reasons"]))
        print(f"| {pos} | {p['w']} | {f(p['pooled'])} | {f(p['y2026'])} | {f(p['moved'])} | {why} | {'yes' if p['clearly_harmful'] else 'no'} | {'ON' if p['on'] else 'off'} |")
    print("\n| Rows (picked w) | RB | WR | TE |\n|---|---|---|---|")
    keys = list(res["RB"]["by_trigger"]) + list(res["RB"]["views"])
    for kx in keys:
        cells = []
        for pos in ("RB", "WR", "TE"):
            d = res[pos]["by_trigger"].get(kx) or res[pos]["views"].get(kx) or {}
            cells.append(f"{f(d)} (n {d.get('n') or 0})" if d.get("n") else "none")
        print(f"| {kx} | " + " | ".join(cells) + " |")
    for kx, lab in (("all", "every row with a ratio, trigger or not"), ("untriggered_only", "untriggered rows only")):
        print(f"| flat reference: {lab} | " + " | ".join(f(res[pos]["flat"][kx]) for pos in ("RB", "WR", "TE")) + " |")
    print("\n| Pos | Player | Team | Week | Before | After | Scored | Last-4 / season | Triggers |\n|---|---|---|---|---|---|---|---|---|")
    for pos in ("RB", "WR", "TE"):
        for t in res[pos]["top2026"]:
            print(f"| {pos} | {nm.get(t['pid'], t['pid'])} | {t['team']} | {t['week']} | {t['base']} | {t['new']} | {t['scored']} | {t['ratio']} | {', '.join(t['triggers'])} |")
    if sys.argv[1:]:
        sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "dev"), str(ROOT / "scripts" / "dev" / "bakeoff")]
        import data as D
        for pos in ("RB", "WR", "TE"):
            M = D.Mat(pos, root=ROOT / ".cache" / "blend" / "mat") if hasattr(D, "Mat") else None
            if M is None:
                break
            z = np.load(WORK / f"served_{pos}.npz")
            w = res[pos]["pick"]["w"]
            for i in np.where(np.isin(M.pid, sys.argv[1:]) & (M.season == 2026))[0]:
                trig = [t for t in ("return", "qb", "mate", "team", "caller", "jump") if z[f"t_{t}"][i]]
                print(pos, nm.get(str(M.pid[i])), int(M.week[i]), "base", round(float(z["base"][i]), 2), "new",
                      round(float(z["base"][i] * (1 + w * z["d_trig"][i])), 2), "scored", float(M.y[i]), "ratio",
                      round(1 + float(z["d_trig"][i]), 3), trig)


if __name__ == "__main__":
    main()
