"""Records the full check's one result (idea line_estimate_on, primary full_check_nested_pick_into_live_readers,
reports/registry/line_estimate_on.jsonl). Offline; standard library. Scores nothing itself: it reads
.cache/lineest/score.json, written by scripts/dev/lineest/score.py (unchanged) on the frame rebuilt from raw, applies
the registered HOLDS rule per reader and appends one result line. Changes nothing live.

    python scripts/dev/lineest/score.py          # first: the score on the rebuilt frame
    python scripts/dev/lineest/record_on.py      # print the per-reader hold; --record appends the result line
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol as P  # noqa: E402

IDEA, PRIMARY = "line_estimate_on", "full_check_nested_pick_into_live_readers"
REG = ROOT / "reports" / "registry" / "line_estimate_on.jsonl"
RULE = "season-guard-r3-2026-12-25"
GUARDS = {"K": [], "DEF": [], "SKILL": [2024]}      # the registered guard set per reader
THIN = 300


def holds(name: str, r: dict) -> dict:
    v, ln = r["rule"]["verdict"], r["line"]
    guard = [] if not v.get("guard") else [int(v["guard"]["season"])]
    why = []
    if not v["adopt"]:
        why.append("protocol.verdict does not adopt")
    if ln["close_z"] < -1:
        why.append(f"close pairs pooled z {ln['close_z']} < -1")
    if guard != GUARDS[name]:
        why.append(f"guard set {guard}, expected {GUARDS[name]}")
    if name == "SKILL" and r["changed_served"] < THIN:
        why.append(f"thin: {r['changed_served']} changed player-weeks")
    if r.get("control_zero") is not True:
        why.append("control does not score exactly 0")
    if v.get("rule") != RULE:
        why.append(f"protocol rule {v.get('rule')}")
    return {"holds": not why, "why_not": why, "path": v["path"], "guard": v.get("guard"),
            "rows": r["rows"], "changed_served": r["changed_served"],
            "mae_pct": ln["mae_pct"], "mae_z": ln["mae_z"], "season_z": ln["season_z"],
            "startable_n": ln["startable_n"], "startable_pct": ln["startable_pct"], "startable_z": ln["startable_z"],
            "close_pairs": ln["close_pairs"], "close_gain_pts": ln["close_gain_pts"], "close_z": ln["close_z"],
            "close_seasons": {s: (c and {"gain_pts": c["gain_pts"], "z": c["z"], "pairs": c["pairs"]})
                              for s, c in r["pick_right"]["seasons"].items()},
            "mae_seasons": {s: (c and {"pct": c["pct"], "z": c["z"], "n": c["n"]}) for s, c in r["mae"]["seasons"].items()},
            "expected_realised_pct": v["expected_realised_pct"], "wins_or_ties": v["wins_or_ties"]}


def main() -> None:
    assert P.RULE == RULE, P.RULE
    res = json.loads((ROOT / ".cache" / "lineest" / "score.json").read_text())
    assert res["meta"]["protocol_rule_branch"] == RULE, res["meta"]
    rd = {k: holds(k, res["readers"][k]) for k in ("K", "DEF", "SKILL")}
    ok = all(x["holds"] for x in rd.values())
    summ = ("FULL CHECK: " + ("HOLDS" if ok else "VERDICT CHANGED") + ". "
            + "; ".join(f"{k} {'holds' if x['holds'] else 'DOES NOT HOLD (' + '; '.join(x['why_not']) + ')'} ({x['path']}"
                        + (f", guard {x['guard']['season']} z {x['guard']['z']}" if x["guard"] else "")
                        + f") MAE {x['mae_pct']:+.2f}% z {x['mae_z']}, startable z {x['startable_z']}, close pairs "
                          f"{x['close_gain_pts']:+.2f} pts z {x['close_z']}, expected realised {x['expected_realised_pct']}%"
                        for k, x in rd.items()))
    print(summ)
    if "--record" in sys.argv:
        P.Registry(REG).record(IDEA, PRIMARY, {"summary": summ, "holds": ok, "readers": rd, "protocol_rule": P.RULE,
                                               "frame": "rebuilt from raw (lines.py run; frame.py rows, run 2021..2026, summary)",
                                               "script": "scripts/dev/lineest/score.py (unchanged) + record_on.py"})
        print("recorded", REG)


if __name__ == "__main__":
    main()
