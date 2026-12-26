#!/usr/bin/env python3
"""on_checks.py: the two registered checks of the WR carry-over switch-on (reports/wr_carry_on.md; registry
reports/registry/wr_carry_on_20261226.jsonl, idea `wr_carry_on`). Offline, numpy. Nothing is scored against points.

    on_checks.py stage2 NEW_ON STAGE2_ON OFF_PUB OFF_REBUILT [--record]   # on_close_to_stage2_arm
        each DIR: <dir>/mat/mat_WR.npz and <dir>/wf/WR.json.gz. NEW_ON: the rebuilt ON arm, seed 1; STAGE2_ON: stage
        2's (built on 119ce02f); OFF_PUB: OFF with blend-train head's published file; OFF_REBUILT: OFF's seed-1 file
        rebuilt here from scratch on the same matrices (what the published file's last week differs by).
    on_checks.py wf HEAD_WF_DIR ARM_WF_DIR                                # TE, RB files: head against the arm's
"""
import gzip
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
for p in (SCRIPTS, SCRIPTS / "dev" / "rainx", SCRIPTS / "dev" / "bakeoff"):
    sys.path.insert(0, str(p))
import protocol as P  # noqa: E402
import rainx as R  # noqa: E402

REG = SCRIPTS.parent / "reports" / "registry" / "wr_carry_on_20261226.jsonl"
IDEA = "wr_carry_on"


def served_diff(a_dir, b_dir):
    """The served WR number of two folders on identical keys: rows above 1e-6 apart, by week."""
    A = R.frame("WR", Path(a_dir) / "mat", Path(a_dir) / "wf")
    B = R.frame("WR", Path(b_dir) / "mat", Path(b_dir) / "wf")
    same_keys = list(A["key"]) == list(B["key"])
    ok = A["ok"] & B["ok"]
    d = np.abs(np.nan_to_num(A["served"] - B["served"], nan=0.0))
    big = ok & (d > 1e-6)
    weeks = {}
    for q in np.unique(A["sw"][big]):
        m = big & (A["sw"] == q)
        weeks[f"{int(q) // 100} W{int(q) % 100}"] = {"rows": int(m.sum()), "largest": float(d[m].max()), "mean": float(d[m].mean())}
    last = int(A["sw"][ok].max())
    return {"identical_keys": bool(same_keys), "rows": int(ok.sum()), "ok_masks_equal": bool(np.array_equal(A["ok"], B["ok"])),
            "rows_apart_1e-6": int(big.sum()), "largest": float(d[ok].max()), "by_week": weeks,
            "last_week": f"{last // 100} W{last % 100}", "last_week_rows": int((ok & (A["sw"] == last)).sum())}


def wf_diff(a_file, b_file):
    """Two walk-forward files, series by series: entries above 1e-6 apart, by week; the tags."""
    a, b = (json.loads(gzip.decompress(Path(f).read_bytes())) for f in (a_file, b_file))
    out = {"params_equal": a["params"] == b["params"], "fields": [a["inputs"].get("fields"), b["inputs"].get("fields")],
           "tag_equal_but_fields": {k: v for k, v in a["inputs"].items() if k != "fields"} == {k: v for k, v in b["inputs"].items() if k != "fields"},
           "series": {}}
    for s in sorted(set(a["series"]) | set(b["series"])):
        x, y = a["series"].get(s, {}), b["series"].get(s, {})
        both = set(x) & set(y)
        apart = [k for k in both if abs(x[k] - y[k]) > 1e-6]
        wk = {}
        for k in apart:
            w = "|".join(k.split("|")[:2])
            wk[w] = wk.get(w, 0) + 1
        out["series"][s] = {"entries": [len(x), len(y)], "only_a": len(set(x) - both), "only_b": len(set(y) - both),
                            "apart_1e-6": len(apart), "largest": max((abs(x[k] - y[k]) for k in both), default=0.0),
                            "weeks_apart": wk}
    return out


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if x != "--record"]
    if a[0] == "stage2":
        new_on, st2_on, off_pub, off_reb = a[1:5]
        out = {"new_on_v_stage2_on": served_diff(new_on, st2_on),
               "new_on_wf_v_stage2_on_wf": wf_diff(Path(new_on) / "wf" / "WR.json.gz", Path(st2_on) / "wf" / "WR.json.gz"),
               "off_published_v_off_rebuilt": served_diff(off_pub, off_reb),
               "off_published_wf_v_off_rebuilt_wf": wf_diff(Path(off_pub) / "wf" / "WR.json.gz", Path(off_reb) / "wf" / "WR.json.gz")}
        print(json.dumps(out, indent=1))
        if "--record" in sys.argv:
            P.Registry(REG).record(IDEA, "on_close_to_stage2_arm", out)
    elif a[0] == "wf":
        print(json.dumps({p: wf_diff(Path(a[1]) / f"{p}.json.gz", Path(a[2]) / f"{p}.json.gz") for p in ("TE", "RB")}, indent=1))
