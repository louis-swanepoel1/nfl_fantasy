"""Registered diagnostic adopt_and_guard_build / qb_concussion_next_week_family (no bar, thin cell).

A concussed player's later weeks on the hurt family's curve against today's Out curve, later-weeks points
(absolute error vs actual fantasy points), on concussion rows of returns_fit's points records
(.cache/ret_hurt_ros.json, written by `returns_fit.py hurt`), by position, pooled and season by season
2021-2026 (2026 one season among them), SE clustered by team-game (returns_fit._pts_vs, the later-weeks rule's
own scorer). The points records hold RB/WR/TE only (hurt_ros is fitted on skill positions), so QB has no points
rows; beside it, the QB concussion cases of the hurt family's survival rows (.cache/ret_hurt_rows.json): how many,
and how often he played the next game (game 1).
Writes reports/adopt_and_guard_qb_concussion.json and records the result with protocol.Registry.

    python scripts/dev/adoptguard/qb_concussion.py [--record]
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import returns_fit as RF  # noqa: E402
import protocol as P  # noqa: E402

REG = ROOT / "reports" / "registry" / "adopt_and_guard_20261225.jsonl"
OUT = ROOT / "reports" / "adopt_and_guard_qb_concussion.json"


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    recs = json.loads((RF.OWN / "ret_hurt_ros.json").read_text())
    conc = [x for x in recs if x["body"] == "concussion"]
    res = {"source": "ret_hurt_ros.json (returns_fit.py hurt), later-weeks points, family ('hurt') vs Out curve ('today')",
           "by_pos": {}}
    for pos in ("QB", "RB", "WR", "TE", "all"):
        sub = [x for x in conc if pos == "all" or x["pos"] == pos]
        b = RF._pts_vs(sub, "hurt", "today")
        row = {"n": b.get("n", 0)}
        if b.get("n", 0) >= 2:
            row.update({"mae_out_curve": b["mae_base"], "mae_family": b["mae_new"], "pct": b["pct"], "z": b["z"],
                        "z_seasons": {str(k): v for k, v in RF.season_zs(b).items()}})
        res["by_pos"][pos] = row
    rows = json.loads((RF.OWN / "ret_hurt_rows.json").read_text())
    q = [r for r in rows if r["pos"] == "QB" and r["body"] == "concussion" and r["season"] >= 2021]
    res["qb_cases"] = {"n": len(q), "played_game_1": sum(1 for r in q if r["g"] is not None and r["g"] <= 1),
                       "by_season": {str(s): sum(1 for r in q if r["season"] == s) for s in range(2021, 2027)}}
    res["note"] = ("No bar (registered as a diagnostic). QB has no points rows: the points records are RB/WR/TE; "
                   "the reading is set by the owner's decision (both weeks follow the family once QB week is served).")
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))
    if "--record" in argv:
        P.Registry(REG).record("adopt_and_guard_build", "qb_concussion_next_week_family",
                               {"file": str(OUT.relative_to(ROOT)), **res})
    return 0


if __name__ == "__main__":
    sys.exit(main())
