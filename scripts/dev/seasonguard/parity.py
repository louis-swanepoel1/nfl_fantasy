#!/usr/bin/env python3
"""parity.py: is the standard-library season_guard.evaluate the monitor that was back-tested (replay.replay)?
Offline, numpy (here only).

    parity.py run      # score the three registered variants and print the tables (no registry write)
    parity.py record   # the same, each result appended to the registry (Registry.record), primary first

Registry: reports/registry/season_guard_build_20261225.jsonl, idea 'season_guard_build' (registered before any
score, commit efc30d7b). PRIMARY parity_FG_seed1: off F, on G, tree seed 1. Passes only if (a) no fire in any of
2021-26; (b) every weekly season-to-date z within 1e-6 of replay's path where both are numbers, and no week at or
after the 6th graded week where exactly one side is None; (c) season-end z per season rounds to the published
-0.60, -1.16, -0.36, -0.43, -0.14, +1.95. Diagnostics: parity_AB_seed1 (off A, on B; expected fire 2025 after week
10, no other season), control_off_equals_on (on = off = F; z exactly 0 every week, never fires).
Rows: frames.py's cache (replay.load()); the cache is never rebuilt here."""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
ROOT = SCRIPTS.parent
sys.path[:0] = [str(SCRIPTS), str(HERE)]

import protocol as P  # noqa: E402
import season_guard as SG  # noqa: E402

REG = ROOT / "reports" / "registry" / "season_guard_build_20261225.jsonl"
IDEA = "season_guard_build"
TOL = 1e-6
PUBLISHED_FG = {2021: -0.60, 2022: -1.16, 2023: -0.36, 2024: -0.43, 2025: -0.14, 2026: 1.95}
EXPECT_AB_FIRE = {2025: 10}


def not_reproducible() -> str | None:
    import frames as FR
    missing = [str(p) for p in (FR.CACHE,) if not Path(p).exists()]
    if missing:
        return "not reproducible: missing " + ", ".join(missing)
    return None


def compare(C, off_key, on_key):
    import numpy as np
    import replay as RP
    y, season, week, cl = C["y"], C["season"], C["week"], C["cluster"]
    off, on = C[off_key], C[on_key]
    ref, _ = RP.replay(y, off, on, season, week, cl)
    per = {}
    for s in sorted(int(x) for x in np.unique(season)):
        m = season == s
        pairs = [(int(w), str(c), float(a), float(b), float(t))
                 for w, c, a, b, t in zip(week[m], cl[m], off[m], on[m], y[m])]
        st = SG.evaluate(pairs, {"kind": "monitor", "min_weeks": SG.GUARD_MIN_WEEKS,
                                 "z": "protocol.SEASON_BLOCK_Z", "rows": "all"})
        rp = ref[s]
        weeks = rp["weeks"]
        assert weeks == [r["week"] for r in st["path"]], f"{s}: graded weeks differ"
        diffs, one_none, zero_every = [], [], True
        for i, r in enumerate(st["path"]):
            a, b = r["z"], rp["path"][r["week"]]
            if a is not None and b is not None:
                diffs.append(abs(a - b))
            elif (a is None) != (b is None):
                one_none.append({"week": r["week"], "graded_week": i + 1, "guard": a, "replay": b})
            if a != 0.0:
                zero_every = False
        end = st["path"][-1]["z"]
        per[s] = {"weeks": len(weeks), "weeks_compared": len(diffs),
                  "max_abs_z_diff": max(diffs) if diffs else None,
                  "one_side_none": one_none,
                  "one_side_none_from_6th": [x for x in one_none if x["graded_week"] >= SG.GUARD_MIN_WEEKS],
                  "fire_week": st["flag_after_week"], "replay_fire_week": rp["fire"],
                  "season_end_z": end, "season_end_points": st["path"][-1]["points"],
                  "z_zero_every_week": zero_every}
    allc = [p for p in per.values()]
    pooled = {"weeks": sum(p["weeks"] for p in allc), "weeks_compared": sum(p["weeks_compared"] for p in allc),
              "max_abs_z_diff": max((p["max_abs_z_diff"] for p in allc if p["max_abs_z_diff"] is not None),
                                    default=None),
              "fires": {s: p["fire_week"] for s, p in per.items() if p["fire_week"] is not None},
              "fire_agrees_with_replay": all(p["fire_week"] == p["replay_fire_week"] for p in allc),
              "one_side_none_from_6th": sum(len(p["one_side_none_from_6th"]) for p in allc)}
    return per, pooled


def parity_ok(per, pooled):
    return (pooled["max_abs_z_diff"] is not None and pooled["max_abs_z_diff"] <= TOL
            and pooled["one_side_none_from_6th"] == 0 and pooled["fire_agrees_with_replay"])


def score(C):
    out = {}
    per, pooled = compare(C, "served_F", "served_G")
    a = not pooled["fires"]
    b = parity_ok(per, pooled)
    c = all(round(per[s]["season_end_z"], 2) == v for s, v in PUBLISHED_FG.items())
    out["parity_FG_seed1"] = {"per_season": per, "pooled": pooled, "a_no_fire": a, "b_path_within_1e-6": b,
                              "c_season_end_rounds_to_published": c, "pass": bool(a and b and c),
                              "note": "2026 is one season of six; served MAE and pick-right unchanged by "
                                      "construction (a fire only tells)"}
    per, pooled = compare(C, "served_A", "served_B")
    out["parity_AB_seed1"] = {"per_season": per, "pooled": pooled, "path_within_1e-6": parity_ok(per, pooled),
                              "fires_as_expected": pooled["fires"] == EXPECT_AB_FIRE}
    per, pooled = compare(C, "served_F", "served_F")
    out["control_off_equals_on"] = {"per_season": per, "pooled": pooled,
                                    "z_zero_every_week": all(p["z_zero_every_week"] for p in per.values()),
                                    "never_fires": not pooled["fires"]}
    return out


def fz(z):
    return "n/a" if z is None else f"{z:+.2f}"


def show(name, res):
    per, pooled = res["per_season"], res["pooled"]
    print(f"\n#### {name}\n")
    print("| | " + " | ".join(str(s) for s in per) + " | 2021-26 |")
    print("|---|" + "---|" * (len(per) + 1))
    print("| Weeks compared (of graded) | " + " | ".join(f"{p['weeks_compared']} of {p['weeks']}" for p in per.values())
          + f" | {pooled['weeks_compared']} of {pooled['weeks']} |")
    print("| Max abs z difference | " + " | ".join("n/a" if p["max_abs_z_diff"] is None else f"{p['max_abs_z_diff']:.1e}"
                                                   for p in per.values())
          + f" | {'n/a' if pooled['max_abs_z_diff'] is None else format(pooled['max_abs_z_diff'], '.1e')} |")
    print("| Weeks with z on one side only | " + " | ".join(
        ", ".join(f"wk {x['week']} (graded {x['graded_week']})" for x in p["one_side_none"]) or "none"
        for p in per.values()) + f" | {pooled['one_side_none_from_6th']} from the 6th graded week |")
    print("| Fire week (guard / replay) | " + " | ".join(
        f"{p['fire_week'] or 'none'} / {p['replay_fire_week'] or 'none'}" for p in per.values())
          + f" | {len(pooled['fires'])} of {len(per)} seasons |")
    print("| Season-end z (points) | " + " | ".join(f"{fz(p['season_end_z'])} ({p['season_end_points']:+.1f})"
                                                    for p in per.values()) + " | |")
    flags = {k: v for k, v in res.items() if k not in ("per_season", "pooled")}
    print("\n" + json.dumps(flags, default=str))


def main(argv):
    cmd = argv[0] if argv else "run"
    why = not_reproducible()
    if why:
        print(why)
        if cmd == "record":
            reg = P.Registry(REG)
            for v in ("parity_FG_seed1", "parity_AB_seed1", "control_off_equals_on"):
                reg.record(IDEA, v, {"pass": False, "summary": why})
        return 1
    import replay as RP
    C = RP.load()
    res = score(C)
    for k, v in res.items():
        show(k, v)
    if cmd == "record":
        reg = P.Registry(REG)
        for k in ("parity_FG_seed1", "parity_AB_seed1", "control_off_equals_on"):
            reg.record(IDEA, k, res[k])
        print(f"\nrecorded in {REG.relative_to(ROOT)}")
    return 0 if res["parity_FG_seed1"]["pass"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
