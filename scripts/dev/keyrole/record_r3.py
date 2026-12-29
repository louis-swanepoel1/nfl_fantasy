"""Record key_role.switch_on_returns_r3 / shipped_state_gate (round 3's blocking gate; never an adoption test).

    python3 scripts/dev/keyrole/record_r3.py [--record]

Reads scripts/dev/keyrole/r2_result.json (run scripts/dev/keyrole/r2_score.py --record first) and checks the tree.
0 refit arms (lam is a closed-form ratio), 1 deterministic run.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(HERE))
import derived_keyrole as DK  # noqa: E402
import protocol as P  # noqa: E402
import write_lam  # noqa: E402

REG = ROOT / "reports" / "registry" / "key_role_20261228.jsonl"


def main(record: bool) -> int:
    # (1) reproducible: the committed script on the committed pack, two runs, equals the file; lam the only change
    text = (ROOT / "data" / "returns_params.json").read_text()
    here = json.loads(text)
    runs = [write_lam.fit(params=here), write_lam.fit(params=here)]
    main_ = json.loads(subprocess.check_output(["git", "show", "origin/main:data/returns_params.json"], cwd=ROOT))
    changed = [k for k in main_ if main_[k] != here.get(k)]
    p1 = {"two_runs_equal": runs[0] == runs[1], "file_equals_fit": here["lam"] == runs[0],
          "keys_changed_vs_origin_main": changed, "key_order_same": list(main_) == list(here),
          "lam_old": main_["lam"], "lam_new": here["lam"]}
    p1["pass"] = bool(p1["two_runs_equal"] and p1["file_equals_fit"] and changed == ["lam"] and p1["key_order_same"])
    # (2) as served: final_gates_shipped_lam
    r = json.loads((HERE / "r2_result.json").read_text())
    d = r["final_gates_shipped_lam"]
    assert d.get("lam_new_source") == "data/returns_params.json" and d["lam_new"] == here["lam"], "score the written file"
    cells = {}
    for c in ("ALL", "RB", "WR", "TE"):
        x = d[c]
        cells[c] = {"rows": x["rows"], "miss_pct": x["pooled"]["pct"], "miss_z": x["pooled"]["z"],
                    "pick_right": [x["pick_right"]["control"], x["pick_right"]["path"]], "pick_right_z": x["pick_right"]["z"],
                    "seasons_z": {Y: v["z"] for Y, v in x["per_season"].items()},
                    "seasons_pct": {Y: v["pct"] for Y, v in x["per_season"].items()}}
    a = cells["ALL"]
    below = {c: [Y for Y, z in v["seasons_z"].items() if z < -2] for c, v in cells.items()}
    p2 = {"cells": cells, "position_seasons_below_z_minus_2": {c: v for c, v in below.items() if c != "ALL" and v},
          "note": "in-sample (one lam table for every season): only a bad number counts; never quoted as a gain"}
    p2["pass"] = bool(a["miss_z"] >= -1 and a["pick_right_z"] >= -1 and not below["ALL"])
    # (3) only the two: with ON True, HELD names read today's object, SERVED the derived value; r1 reproduced
    assert DK.ON is True, "derived_keyrole.ON must be True in the tree"
    held_ok = all(DK.get(n, o) is o for n in DK.HELD for o in [object()])
    served_ok = all(DK.get(n, object()) == DK.DERIVED[n] for n in DK.SERVED)
    r1 = r["r1_joint_reproduced"]
    p3 = {"ON": DK.ON, "SERVED": list(DK.SERVED), "held_read_today": held_ok, "served_read_derived": served_ok,
          "r1_joint_reproduced": r1["got"], "r1_reproduced": r1["reproduced"]}
    p3["pass"] = bool(held_ok and served_ok and r1["reproduced"] and tuple(DK.SERVED) == ("returns.LEAD", "returns.INFLATED"))
    res = {"reproducible": p1, "as_served": p2, "only_the_two": p3, "pass": p1["pass"] and p2["pass"] and p3["pass"],
           "seeds": "none (0 refit arms, 1 deterministic run)"}
    print(json.dumps({k: (v["pass"] if isinstance(v, dict) else v) for k, v in res.items()}))
    if record:
        P.Registry(REG).record("key_role.switch_on_returns_r3", "shipped_state_gate", res)
    return 0 if res["pass"] else 1


if __name__ == "__main__":
    sys.exit(main("--record" in sys.argv))
