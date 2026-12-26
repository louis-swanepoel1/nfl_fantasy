#!/usr/bin/env python3
"""min_cases.py: derive the case-count guard's minimum N (season_guard.GUARD_MIN_CASES), as pre-registered in
reports/registry/adopt_and_guard_20261225.jsonl, idea hurt_case_guard_min_cases (primary nested_min_cases;
diagnostics fixed_n_grid, cross_season_30_new_cases, tally_no_z, min_weeks_6_as_built).

Cases: hurt-family week cases (game 0) for QB, RB, WR, TE, 2021-2026, the family's chance point-in-time (fitted on
the seasons before the case's season, as returns_fit.hurt_predictions serves it). Per case d = (0 - played)^2 -
(chance - played)^2, SE clustered by team-game. The guard is read through season_guard.evaluate itself (the
monitor_cases rule), so the derivation and the live guard are one method.

    python3 scripts/dev/adoptguard/min_cases.py        # writes reports/adopt_and_guard_min_cases.json
Offline research; standard library (the guard) plus returns_fit's loaders.
"""
from __future__ import annotations

import json
import random
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import protocol as P  # noqa: E402
import returns as R  # noqa: E402
import returns_fit as RF  # noqa: E402
import season_guard as SG  # noqa: E402
import stats as ST  # noqa: E402

GRID = (6, 8, 10, 12, 15, 20, 25, 30)
EXTEND = (35, 40, 50)
SEASONS = tuple(range(2021, 2027))
HELD_OUT = (2023, 2024, 2025, 2026)
POS = ("QB", "RB", "WR", "TE")
FALSE_RATE = 0.10
BOOT = 400
REG = ROOT / "reports" / "registry" / "adopt_and_guard_20261225.jsonl"
OUT = ROOT / "reports" / "adopt_and_guard_min_cases.json"
IDEA = "hurt_case_guard_min_cases"


def cases() -> list[dict]:
    """One record per game-0 hurt case: as returns_fit.hurt_predictions (hurt rows fitted, main rows for the Out
    family), with the week kept for the weekly read."""
    rows, _ = RF.all_rows()
    hrows = RF.hurt_all_rows()
    fit_rows = RF.hurt_select(hrows, RF.HURT_DEF)
    out = []
    for s in RF.ZERO_SEASONS:
        hm = RF.season_model(fit_rows, s)
        for r in fit_rows:
            if r["season"] != s or r["pos"] not in POS:
                continue
            lab = R.labels(r) if s < RF.CURRENT else R.labels(r, RF.last_week(s) + 1)
            if lab[0] is None:
                continue
            p = hm.curve(RF.hurt_state(r))[0]
            out.append({"season": s, "week": int(r["week"]), "pos": r["pos"], "body": r["body"],
                        "cluster": ST.game_cluster(s, r["week"], r["team"], r.get("opp")),
                        "y": int(lab[0]), "p": float(p)})
    return out


def pairs(sub):
    """season_guard rows: off = chance 0, on = the family's chance, actual = played (1/0)."""
    return [{"week": x["week"], "cluster": x["cluster"], "off": 0.0, "on": x["p"], "actual": x["y"]} for x in sub]


def full_z(sub):
    if not sub:
        return None
    return ST.paired_diff([0.0 - x["y"] for x in sub], [x["p"] - x["y"] for x in sub],
                          [x["cluster"] for x in sub], squared=True)["z"]


def read(sub, n):
    """(fired, first fire row or None) under the monitor_cases rule with min_cases n."""
    st = SG.evaluate(pairs(sub), {"kind": "monitor_cases", "min_cases": n, "z": "protocol.SEASON_BLOCK_Z"})
    row = next((r for r in st["path"] if r["week"] == st["flag_after_week"]), None)
    return st["state"] == "flag", row


def units(cs):
    return {(p, s): [x for x in cs if x["pos"] == p and x["season"] == s] for p in POS for s in SEASONS}


def false_rate(us, keys, n):
    """(false fires, eligible units) over keys: eligible = full-season z >= -1 (None counts: no evidence)."""
    elig = [k for k in keys if (full_z(us[k]) is None or full_z(us[k]) >= -1) and us[k]]
    ff = sum(1 for k in elig if read(us[k], n)[0])
    return ff, len(elig)


def pick(us, keys, grid):
    for n in grid:
        ff, e = false_rate(us, keys, n)
        if e and ff / e <= FALSE_RATE:
            return n
    return None


def nested(us, grid):
    rows, total_ff = [], 0
    for y in HELD_OUT:
        earlier = [k for k in us if k[1] < y]
        n = pick(us, earlier, grid)
        held = [k for k in us if k[1] == y]
        per = []
        for k in held:
            z = full_z(us[k])
            f, row = read(us[k], n) if n is not None else (False, None)
            eligible = z is None or z >= -1
            per.append({"pos": k[0], "season": y, "cases": len(us[k]), "full_z": z, "fired": f,
                        "false_fire": bool(f and eligible), "fire_week": row and row["week"],
                        "fire_cases": row and row["rows"], "fire_z": row and row["z"]})
            total_ff += int(f and eligible)
        rows.append({"held_out": y, "N": n, "units": per})
    return rows, total_ff


def curve(us, grid, boot=BOOT, seed=1):
    keys = list(us)
    pt = {n: false_rate(us, keys, n) for n in grid}
    rng = random.Random(seed)
    by_unit_cl = {k: {} for k in keys}
    for k in keys:
        for x in us[k]:
            by_unit_cl[k].setdefault(x["cluster"], []).append(x)
    draws = {n: [] for n in grid}
    for _ in range(boot):
        bu = {}
        for k in keys:
            cls = list(by_unit_cl[k])
            sub = []
            for i, c in enumerate(rng.choice(cls) for _ in cls) if cls else []:
                sub += [dict(x, cluster=(x["cluster"], i)) for x in by_unit_cl[k][c]]
            bu[k] = sub
        for n in grid:
            ff, e = false_rate(bu, keys, n)
            draws[n].append(ff / e if e else 0.0)
    out = {}
    for n in grid:
        d = sorted(draws[n])
        ff, e = pt[n]
        out[n] = {"false_fires": ff, "eligible": e, "rate": ff / e if e else None,
                  "boot_se": statistics.pstdev(d), "lo90": d[int(0.05 * len(d))], "hi90": d[int(0.95 * len(d)) - 1]}
    return out


def main() -> int:
    reg = P.Registry(REG)
    assert reg.primary(IDEA) == "nested_min_cases", reg.primary(IDEA)
    cs = cases()
    us = units(cs)
    grid = GRID
    full_pick = pick(us, list(us), grid)
    if full_pick == grid[-1]:
        grid = GRID + EXTEND
        full_pick = pick(us, list(us), grid)
    nest, total_ff = nested(us, grid)
    bar_ok = total_ff <= 1 and all(r["N"] is not None for r in nest)
    live_n = full_pick if bar_ok else None
    # Pooled curve and plateau centre (derivation_protocol section 1): the best point is the smallest false-fire
    # rate; the plateau is every N within 1 bootstrap SE of it (its median).
    cv = curve(us, grid)
    best = min(cv[n]["rate"] for n in grid)
    best_se = min(cv[n]["boot_se"] for n in grid if cv[n]["rate"] == best)
    plateau = [n for n in grid if cv[n]["rate"] <= best + best_se]
    centre = statistics.median_low(plateau)
    first_ok = next((n for n in grid if cv[n]["rate"] is not None and cv[n]["rate"] <= FALSE_RATE), None)
    own = {p: pick({k: v for k, v in us.items() if k[0] == p}, [k for k in us if k[0] == p], grid) for p in POS}
    qb25 = us[("QB", 2025)]
    qb25_read = {"cases": len(qb25), "played": sum(x["y"] for x in qb25),
                 "said": round(statistics.mean(x["p"] for x in qb25), 3) if qb25 else None,
                 "full_z": full_z(qb25),
                 "by_N": {n: dict(zip(("fired", "row"), read(qb25, n))) for n in grid}}
    unit_tab = [{"pos": k[0], "season": k[1], "cases": len(v), "played": sum(x["y"] for x in v),
                 "said": round(statistics.mean(x["p"] for x in v), 3) if v else None,
                 "clusters": len({x["cluster"] for x in v}), "full_z": full_z(v)} for k, v in sorted(us.items())]
    primary = {"summary": (f"nested walk-forward N by held-out season {[(r['held_out'], r['N']) for r in nest]}; "
                           f"false fires in held-out eligible units {total_ff} (bar <= 1): "
                           f"{'PASS' if bar_ok else 'FAIL'}; live N (all six seasons) "
                           f"{live_n if bar_ok else 'not derivable -> tally form'}"),
               "bar_pass": bar_ok, "held_out_false_fires": total_ff, "nested": nest, "live_N": live_n,
               "pick_all_six": full_pick, "pooled_first_N_at_or_under_10pct": first_ok,
               "plateau": plateau, "plateau_centre": centre, "own_pick_by_pos": own, "qb_2025": qb25_read}
    reg.record(IDEA, "nested_min_cases", primary)
    # Diagnostics
    fixed = {}
    for n in grid:
        rows = []
        for k, v in sorted(us.items()):
            z = full_z(v)
            f, row = read(v, n)
            rows.append({"pos": k[0], "season": k[1], "fired": f, "false": bool(f and (z is None or z >= -1)),
                         "true": bool(f and z is not None and z < -2), "week": row and row["week"]})
        fixed[n] = {"false_fires": sum(r["false"] for r in rows), "true_fires": sum(r["true"] for r in rows),
                    "fires": [(r["pos"], r["season"], r["week"]) for r in rows if r["fired"]]}
    reg.record(IDEA, "fixed_n_grid", {"summary": {n: [fixed[n]["false_fires"], fixed[n]["true_fires"]] for n in grid},
                                      "by_N": fixed})
    cross = {}
    for p in POS:
        for s0 in range(2021, 2026):
            sub = sorted([x for x in cs if x["pos"] == p and x["season"] >= s0], key=lambda x: (x["season"], x["week"]))
            fire = None
            for i in range(30, len(sub) + 1):
                z = full_z(sub[:i])
                if P.clearly_worse(z):
                    fire = {"case": i, "season": sub[i - 1]["season"], "week": sub[i - 1]["week"], "z": z}
                    break
            cross[f"{p}|{s0}"] = {"cases": len(sub), "fire": fire}
    reg.record(IDEA, "cross_season_30_new_cases",
               {"summary": [k for k, v in cross.items() if v["fire"]], "by_start": cross})
    tally = {f"{u['pos']}|{u['season']}": f"{u['played']} of {u['cases']} played, said {round(100 * u['said']) if u['said'] is not None else 'n/a'}%"
             for u in unit_tab}
    reg.record(IDEA, "tally_no_z", {"summary": tally})
    mw6 = {}
    for k, v in sorted(us.items()):
        st = SG.walk(pairs(v), min_weeks=6, min_cases=1, squared=True)   # the RB rule as built, on the case d
        p6 = st["path"][5]["rows"] if len(st["path"]) >= 6 else None
        z = full_z(v)
        mw6[f"{k[0]}|{k[1]}"] = {"fired": st["state"] == "flag", "false": st["state"] == "flag" and (z is None or z >= -1),
                                 "cases_at_week6": p6, "week": st["flag_after_week"]}
    reg.record(IDEA, "min_weeks_6_as_built",
               {"summary": {"false_fires": sum(v["false"] for v in mw6.values()),
                            "fires": [k for k, v in mw6.items() if v["fired"]]}, "by_unit": mw6})
    OUT.write_text(json.dumps({"registry": str(REG.relative_to(ROOT)), "idea": IDEA, "grid": list(grid),
                               "cases": len(cs), "units": unit_tab, "primary": primary,
                               "pooled_curve": {str(n): v for n, v in cv.items()},
                               "fixed_n_grid": {str(n): v for n, v in fixed.items()},
                               "cross_season_30_new_cases": cross, "tally_no_z": tally,
                               "min_weeks_6_as_built": mw6}, indent=1, default=str) + "\n")
    print(primary["summary"])
    print("own pick", own, "plateau", plateau, centre, "first<=10%", first_ok)
    print("QB 2025", {k: v for k, v in qb25_read.items() if k != "by_N"})
    for n in grid:
        print(n, cv[n], fixed[n]["false_fires"], fixed[n]["true_fires"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
