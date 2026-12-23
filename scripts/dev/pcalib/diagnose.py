"""Play-chance recalibration, step 1: where the low reading comes from. Research only.

    python scripts/dev/pcalib/diagnose.py <.cache> <out folder>     (frame.json from frame.py)
"""
from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import status as AV  # noqa: E402

SKILL = ("RB", "WR", "TE")


def rate(rows):
    n = len(rows)
    if not n:
        return "n 0"
    p = sum(r["p"] for r in rows) / n
    y = sum(r["y"] for r in rows) / n
    cl = defaultdict(float)
    for r in rows:
        cl[(r["s"], r["w"], r["team"])] += r["y"] - r["p"]
    d = list(cl.values())
    m = sum(d) / len(d)
    var = sum((x - m) ** 2 for x in d) / max(len(d) - 1, 1)
    se = (var * len(d)) ** 0.5 / n
    z = (y - p) / se if se > 0 else 0.0
    brier = sum((r["p"] - r["y"]) ** 2 for r in rows) / n
    return f"n {n:5d}  served {100 * p:5.1f}  played {100 * y:5.1f}  z {z:+6.1f}  brier {brier:.4f}"


def level(r):
    return "starter" if r.get("st") else "active" if r["act"] else "inactive"


def population(cache: Path):
    """The fitting population (features.PlayProbability via matrix.Universe.pplay): every QB/RB/WR/TE/K... report
    line, 'played' = a stat line or an offensive snap by name. Rate of each cell, and the same with 'any snap'
    (offense, defense or special teams) as the label: how much of the miss is a man who dressed and never touched
    the ball on offense."""
    from sources import PLAYER_POSITIONS
    out = defaultdict(lambda: [0, 0, 0, 0])
    for s in range(2020, 2027):
        try:
            inj = list(csv.DictReader((cache / f"injuries_{s}.csv").open()))
            snaps = list(csv.DictReader((cache / f"snap_counts_{s}.csv").open()))
            st = list(csv.DictReader((cache / f"stats_player_week_{s}.csv").open()))
        except OSError:
            continue
        off = {(r["player"], r["team"], int(r["week"])) for r in snaps if float(r["offense_pct"] or 0) > 0}
        anys = {(r["player"], r["team"], int(r["week"])) for r in snaps
                if float(r["offense_snaps"] or 0) + float(r["defense_snaps"] or 0) + float(r["st_snaps"] or 0) > 0}
        line = {(r["player_id"], int(r["week"])) for r in st if r["position"] in PLAYER_POSITIONS}
        seen = set()
        for r in inj:
            if r["position"] not in PLAYER_POSITIONS or r.get("game_type", "REG") != "REG":
                continue
            k = (r["gsis_id"], r["week"])
            if k in seen or not r["report_status"] and not r["practice_status"]:
                continue
            seen.add(k)
            w = int(r["week"])
            y = (r["gsis_id"], w) in line or (r["full_name"], r["team"], w) in off
            ya = y or (r["full_name"], r["team"], w) in anys
            grp = "skill" if r["position"] in SKILL else r["position"]
            for g in (grp, "all"):
                c = out[(f"{r['report_status'] or 'none'}|{AV.practice(r['practice_status'])}", g)]
                c[0] += 1
                c[1] += y
                c[2] += ya
    return out


def main():
    cache, outp = Path(sys.argv[1]), Path(sys.argv[2])
    ALL = [r for r in json.loads((outp / "frame.json").read_text()) if r["pos"] in SKILL]
    A = [r for r in ALL if not r.get("res")]            # the amendment: reserve-list rows are ruled out, not rows
    res = [r for r in ALL if r.get("res")]
    print(f"== reserve fix: {len(res)} RB/WR/TE rows ruled out (played {sum(r['y'] for r in res)}); of them no line at all "
          f"{sum(1 for r in res if not r['status'] and r['prac'] == 'none')}, a report line "
          f"{sum(1 for r in res if r['status'] != 'IR (off report)' and (r['status'] or r['prac'] != 'none'))}, "
          f"starter-level no-line {sum(1 for r in res if not r['status'] and r['prac'] == 'none' and r.get('st'))}")
    print("== fitting population (injury-report lines 2020-26, the table's own label) ==")
    pop = population(cache)
    for (cell, g), (n, y, ya, _) in sorted(pop.items()):
        if n >= 100 and g in ("skill", "all"):
            print(f"  {cell:22s} {g:6s} n {n:6d}  played(stat line or offensive snap) {100 * y / n:5.1f}  "
                  f"any snap {100 * ya / n:5.1f}")
    print("== frame rows RB/WR/TE 2021-26 by cell x level (served = packed p_play, walk-forward) ==")
    cells = defaultdict(list)
    for r in A:
        if r["status"] == "IR (off report)":
            c = "IR(off report)"
        else:
            c = f"{r['status'] or 'none'}|{r['prac']}"
        cells[(c, level(r))].append(r)
        cells[(c, "ALL")].append(r)
    for k in sorted(cells):
        if len(cells[k]) >= 20:
            print(f"  {k[0]:22s} {k[1]:9s} {rate(cells[k])}")
    print("== unlisted with a practice line, by last-4 snap share ==")
    for lo, hi in ((0, .2), (.2, .4), (.4, .6), (.6, 1.01)):
        rs = [r for r in A if not r["status"] and r["prac"] != "none" and r["snap4"] is not None and lo <= r["snap4"] < hi]
        print(f"  snap4 [{lo},{hi})  {rate(rs)}")
    rs = [r for r in A if not r["status"] and r["prac"] != "none" and r["snap4"] is None]
    print(f"  snap4 none      {rate(rs)}")
    print("== no line at all (served 1), by level; and how the sitters look ==")
    for lv in ("starter", "active", "inactive"):
        rs = [r for r in A if not r["status"] and r["prac"] == "none" and r["p"] >= 1 and level(r) == lv]
        print(f"  {lv:9s} {rate(rs)}")
    sit = [r for r in A if not r["status"] and r["prac"] == "none" and r["p"] >= 1 and r.get("st") and not r["y"]]
    by = defaultdict(int)
    for r in sit:
        by[r["s"]] += 1
    print("  starter-level no-line sitters by season:", dict(sorted(by.items())))
    print("  Sleeper's stored projection of them (post-game read): 0 or none",
          sum(1 for r in sit if not r["sleeper"]), "of", len(sit))
    # did they play the NEXT week (a one-week scratch) or vanish (reserve list, cut: live, Sleeper's status says so)
    played = {(r["s"], r["w"], r["id"]) for r in A if r["y"]}
    nxt = sum(1 for r in sit if (r["s"], r["w"] + 1, r["id"]) in played)
    nx3 = sum(1 for r in sit if any((r["s"], r["w"] + j, r["id"]) in played for j in (1, 2, 3)))
    print(f"  played next week {nxt}, within 3 weeks {nx3}, of {len(sit)}")
    print("== by season: unlisted practice-line starter-level; Questionable starter-level ==")
    for s in range(2021, 2027):
        a = [r for r in A if r["s"] == s and not r["status"] and r["prac"] != "none" and r.get("st")]
        b = [r for r in A if r["s"] == s and r["status"] == "Questionable" and r.get("st")]
        print(f"  {s}  unl {rate(a)} | Q {rate(b)}")


if __name__ == "__main__":
    main()
