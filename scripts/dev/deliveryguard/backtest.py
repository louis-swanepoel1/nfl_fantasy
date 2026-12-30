#!/usr/bin/env python3
"""The delivery switch-on's season guard on rest-of-season totals, back-tested on the frozen frame (offline; numpy).

    python scripts/dev/deliveryguard/backtest.py [--cache DIR] [--record]

Pre-registered in reports/registry/delivery_guard_ros_20261229.jsonl (committed 8fb603a3 before any score), idea
delivery_guard_ros. PRIMARY ros_sum_monitor_N6: data/season_guard.json later_delivery's rule as it stands (kind
monitor, measure ros_sum, min_weeks 6, cut protocol.SEASON_BLOCK_Z through clearly_worse), evaluated by the live
code (season_guard.evaluate) season by season 2021-26 on scripts/research_delivery_on.py's frame: off = today's
served factor, on = the served pooled factor with the six derived values, both fitted point-in-time per scored
season (2020 trains only); TODAY's population F.T, target weeks w0+1 .. 17, zeros for missed games included. One
guard row per scored later player-week {week: target week, origin: w0, key: player, cluster: team-season, off, on,
actual}; the guard sums them per (player, origin) over the target weeks graded so far.

Diagnostics (never adoptable): weekly_monitor_served (today's weekly guard, team-game clusters, on the same arms);
ros_sum_team_game_cluster (the primary with the origin team-game as the cluster). research_delivery_on.py is
imported as a library and never edited. 0 seeds: no arm refits trees or boosted models. Nothing live changes.
Writes reports/delivery_guard_ros.json; --record appends one result line per registered variant.
"""
from __future__ import annotations

import argparse
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import numpy as np  # noqa: E402

import protocol as P  # noqa: E402
import research_delivery_on as RDO  # noqa: E402
import season_guard as SG  # noqa: E402

REG = ROOT / "reports" / "registry" / "delivery_guard_ros_20261229.jsonl"
OUT = ROOT / "reports" / "delivery_guard_ros.json"
DLON = ROOT / "reports" / "delivery_on.json"
IDEA = "delivery_guard_ros"
PRIMARY = "ros_sum_monitor_N6"
SEASONS = [y for y in RDO.SEASONS if y >= P.FIRST_SCORED]
WEEKLY_RULE = {"kind": "monitor", "min_weeks": SG.GUARD_MIN_WEEKS, "z": "protocol.SEASON_BLOCK_Z", "rows": "all"}


def log(*a):
    print(*a, flush=True)


def live_rule() -> dict:
    doc, warns = SG.load(SG.DEFAULT)
    assert not warns, warns
    e = next(x for x in doc["changes"] if x["id"] == "later_delivery")
    assert e["rule"].get("measure") == "ros_sum", e["rule"]
    return e["rule"]


def guard_rows(F, rs, off, on, season: int, cluster: str) -> list[dict]:
    """The season's guard rows from the frame: TODAY's population, scored later weeks (F.T)."""
    out = []
    for i in np.flatnonzero(F.T & (F.s == season)):
        r = rs[F.rid[i]]
        if cluster == "team_season":
            c = SG.team_season(season, r["team"])
        elif cluster == "origin_team_game":
            c = f"{season}:{int(F.w0[i])}:{r['team']}"
        else:   # weekly: the target week's team-game, as the frame's weekly clusters
            c = f"{season}:{int(F.w[i])}:{r['team']}"
        out.append({"week": int(F.w[i]), "origin": int(F.w0[i]), "key": r["key"], "cluster": c,
                    "off": float(off[i]), "on": float(on[i]), "actual": float(F.act[i])})
    return out


def brief_state(st: dict) -> dict:
    path = [{"week": r["week"], "rows": r["rows"], "points": round(r["points"], 3),
             "z": None if r["z"] is None else round(r["z"], 4)} for r in st["path"]]
    return {"fire_week": st["flag_after_week"], "state": st["state"], "weeks_graded": st["weeks_graded"],
            "final_z": path[-1]["z"] if path else None, "path": path}


def mae_table(F, off, on) -> dict:
    """Sum MAE (one per origin row, his later weeks to Week 17) and weekly MAE (one per later player-week), off/on."""
    T = F.T
    rid = F.rid[T]
    out = {}
    for y in SEASONS + ["pooled"]:
        k = np.ones(T.sum(), bool) if y == "pooled" else (F.s[T] == y)
        row = {}
        for nm, f in (("off", off), ("on", on)):
            sv = np.bincount(rid[k], weights=f[T][k], minlength=F.n_rows)
            sa = np.bincount(rid[k], weights=F.act[T][k], minlength=F.n_rows)
            have = np.bincount(rid[k], minlength=F.n_rows) > 0
            row["sum_mae_" + nm] = round(float(np.abs(sv - sa)[have].mean()), 4)
            row["weekly_mae_" + nm] = round(float(np.abs(f[T][k] - F.act[T][k]).mean()), 4)
        row["sum_rows"] = int((np.bincount(rid[k], minlength=F.n_rows) > 0).sum())
        row["weekly_rows"] = int(k.sum())
        row["sum_pct"] = round(100 * (row["sum_mae_off"] - row["sum_mae_on"]) / row["sum_mae_off"], 3)
        row["weekly_pct"] = round(100 * (row["weekly_mae_off"] - row["weekly_mae_on"]) / row["weekly_mae_off"], 3)
        out[str(y)] = row
    eq = {}   # seasons count equally (owner, 25 Dec 2026: "Keep seasons equal (Recommended)"): the mean of the six
    for k in ("sum_mae_off", "sum_mae_on", "weekly_mae_off", "weekly_mae_on"):
        eq[k] = round(sum(out[str(y)][k] for y in SEASONS) / len(SEASONS), 4)
    eq["sum_pct"] = round(100 * (eq["sum_mae_off"] - eq["sum_mae_on"]) / eq["sum_mae_off"], 3)
    eq["weekly_pct"] = round(100 * (eq["weekly_mae_off"] - eq["weekly_mae_on"]) / eq["weekly_mae_off"], 3)
    out["pooled_seasons_equal"] = eq
    out["pooled"]["note"] = "rows pooled (every row counts once); pooled_seasons_equal is the protocol's pooling"
    return out


def record(args, variant: str, result) -> None:
    if not args.record:
        return
    reg = P.Registry(REG)
    if (reg.entry(IDEA, variant) or {}).get("result") is not None:
        log(f"{IDEA} / {variant} already has a result line: not recorded again")
        return
    reg.record(IDEA, variant, result)
    log(f"recorded {IDEA} / {variant}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=str(RDO.CACHE))
    ap.add_argument("--record", action="store_true")
    args = ap.parse_args()
    rule = live_rule()
    cache = Path(args.cache)
    F = RDO.frame(cache)
    rs = json.loads(gzip.decompress((cache / "research_delivery_rows.json.gz").read_bytes()))
    assert len(rs) == F.n_rows
    f0 = F.factors({y: dict(RDO.TODAY) for y in RDO.SEASONS}, "served")
    f1 = F.factors({y: dict(RDO.DERIVED) for y in RDO.SEASONS}, "served")
    off, on = F.pub * f0, F.pub * f1
    ref = json.loads(DLON.read_text())["served_switch_on_walkforward"]["served_switch_on_walkforward"]
    ref_sum, ref_weekly = ref["ros_sum"]["seasons"], ref["weekly"]["seasons"]
    mae = mae_table(F, off, on)
    log(f"frame: {F.n_rows} origin rows, {int(F.T.sum())} later player-weeks scored; rule {rule}")

    # ---- PRIMARY (scored and recorded before any diagnostic is read)
    prim, ties = {}, {}
    for y in SEASONS:
        st = SG.evaluate(guard_rows(F, rs, off, on, y, "team_season"), rule)
        b = brief_state(st)
        rz = ref_sum[str(y)]["z"]
        b["delivery_on_ros_sum_z"] = round(rz, 4)
        b["tie"] = abs(b["final_z"] - rz) <= 0.01
        b["final_rows"] = b["path"][-1]["rows"]
        b["delivery_on_rows"] = ref_sum[str(y)]["n"]
        prim[str(y)] = b
        ties[str(y)] = b["tie"]
        log(f"PRIMARY {y}: fire {b['fire_week']} final z {b['final_z']} (delivery_on {rz:.4f}) rows {b['final_rows']}"
            f" / {b['delivery_on_rows']}")
    fires = {y: b["fire_week"] for y, b in prim.items()}
    expected = {"fires": ["2023", "2024"], "no_fire": ["2021", "2025", "2026"], "reported": ["2022"]}
    met = all(fires[y] is not None for y in expected["fires"]) and all(fires[y] is None for y in expected["no_fire"])
    res = {"rule": rule, "seeds": 0, "fire_week": fires, "final_z": {y: b["final_z"] for y, b in prim.items()},
           "delivery_on_ros_sum_z": {y: b["delivery_on_ros_sum_z"] for y, b in prim.items()},
           "ties_within_0_01": ties, "expected_met": met, "expected": expected,
           "sum_mae": {y: {k: v for k, v in m.items() if k.startswith("sum")} for y, m in mae.items()},
           "weekly_mae": {y: {k: v for k, v in m.items() if k.startswith("weekly")} for y, m in mae.items()},
           "pick_right": "0 by construction (one pooled factor per position/origin/horizon rescales both players "
                         "of a pair; reports/delivery_on.json: 0.000 points pooled and every season)",
           "detail": "reports/delivery_guard_ros.json " + PRIMARY,
           "note": "expected, not a gate (owner 29 Dec 2026: 'Switch on anyway'; 'Rest-of-season totals "
                   "(Recommended)'); the guard tells, it never switches off"}
    record(args, PRIMARY, res)

    # ---- DIAGNOSTIC weekly_monitor_served
    wk = {}
    for y in SEASONS:
        b = brief_state(SG.evaluate(guard_rows(F, rs, off, on, y, "weekly"), WEEKLY_RULE))
        b["delivery_on_weekly_z"] = round(ref_weekly[str(y)]["z"], 4)
        wk[str(y)] = b
        log(f"DIAG weekly {y}: fire {b['fire_week']} final z {b['final_z']} (delivery_on {b['delivery_on_weekly_z']})")
    record(args, "weekly_monitor_served", {"rule": WEEKLY_RULE, "seeds": 0,
                                           "fire_week": {y: b["fire_week"] for y, b in wk.items()},
                                           "final_z": {y: b["final_z"] for y, b in wk.items()},
                                           "detail": "reports/delivery_guard_ros.json weekly_monitor_served"})

    # ---- DIAGNOSTIC ros_sum_team_game_cluster
    tg = {}
    for y in SEASONS:
        b = brief_state(SG.evaluate(guard_rows(F, rs, off, on, y, "origin_team_game"), rule))
        b["primary_final_z"] = prim[str(y)]["final_z"]
        b["primary_fire_week"] = prim[str(y)]["fire_week"]
        tg[str(y)] = b
        log(f"DIAG team-game {y}: fire {b['fire_week']} final z {b['final_z']} (primary {b['primary_final_z']})")
    same = all((tg[y]["fire_week"] is None) == (prim[y]["fire_week"] is None) for y in tg)
    record(args, "ros_sum_team_game_cluster", {"rule": rule, "cluster": "origin team-game", "seeds": 0,
                                               "fire_week": {y: b["fire_week"] for y, b in tg.items()},
                                               "final_z": {y: b["final_z"] for y, b in tg.items()},
                                               "same_seasons_fire_as_primary": same,
                                               "detail": "reports/delivery_guard_ros.json ros_sum_team_game_cluster"})

    out = {"about": "The delivery switch-on's season guard on rest-of-season totals (owner 29 Dec 2026: 'Rest-of-"
                    "season totals (Recommended)'), back-tested with the live season_guard.evaluate on "
                    "scripts/research_delivery_on.py's frame. scripts/dev/deliveryguard/backtest.py; registry "
                    "reports/registry/delivery_guard_ros_20261229.jsonl (primary " + PRIMARY + ", committed 8fb603a3 "
                    "before any score). 0 seeds (no arm refits trees or boosted models); no tuning (min_weeks 6 and "
                    "the cut fixed by protocol). Expected and reported, not a gate. Nothing live changed.",
           "frame": {"origin_rows": F.n_rows, "player_weeks_scored": int(F.T.sum()),
                     "arms": {"off": "today's served pooled factor (TODAY's values, flatten 5)",
                              "on": "the served pooled factor with the six derived values (flatten 15)"},
                     "population": "TODAY's (chance 0.5+, level 3+, not absence-priced), weeks w0+1 .. 17, zeros "
                                   "included, 2021-26 scored, 2020 trains only"},
           "miss_size": mae,
           "pick_right": res["pick_right"],
           PRIMARY: {"rule": rule, "cluster": "team-season", "seasons": prim, "expected": expected,
                     "expected_met": met},
           "weekly_monitor_served": {"rule": WEEKLY_RULE, "cluster": "target team-game", "seasons": wk},
           "ros_sum_team_game_cluster": {"rule": rule, "cluster": "origin team-game", "seasons": tg,
                                         "same_seasons_fire_as_primary": same}}
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    log(f"wrote {OUT}")


if __name__ == "__main__":
    main()
