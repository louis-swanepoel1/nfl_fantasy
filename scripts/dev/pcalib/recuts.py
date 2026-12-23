"""Play-chance recalibration, step 3: IN_DOUBT_P, SLIGHT_MISS and SUB_SOUND_P re-derived on the recalibrated chance
with availability cuts' own objectives, grids (as extended) and readings (scripts/dev/availcuts/run.py). Research
only (numpy).

    python scripts/dev/pcalib/recuts.py <out folder> [--record]      (frame_q.json from run.py)
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

os.environ["AVAIL_EXT"] = "1"
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "availcuts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import importlib.util  # noqa: E402

spec = importlib.util.spec_from_file_location("availrun", ROOT / "scripts" / "dev" / "availcuts" / "run.py")
AR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(AR)
import status as AV  # noqa: E402


def derive(A):
    out = {}
    d = AR.in_doubt(A)
    G = d["_G"]
    out["IN_DOUBT_P"] = {"curve": d["curve_J"], "pooled": d["pooled"], "walk": d["walk"], "r0": d["r0"], "cells": d.get("cells")}
    for x in ("0.92", "0.95", "0.96", "0.97", "0.98", "0.99"):
        i = AR.IN_LAB.index(x)
        out["IN_DOUBT_P"][f"z_{x}_vs_today"] = G.z_on(None, i)
    d = AR.slight_miss(A)
    out["SLIGHT_MISS"] = {"curve": d["curve_K"], "pooled": d["pooled"], "walk": d["walk"], "rQ": d["rQ"]}
    rows = [r for r in A if 0 < r["p"] < 1 and r["cat"] != AV.LONG_TERM and r["pos"] != "QB"]
    d = AR.cut_report(rows, {"unlisted": lambda r: not r["listed"], "listed": lambda r: r["listed"]})
    out["SUB_SOUND_P"] = {"neg_mae": d["neg_mae"], "pick_right": d["pick_right"],
                          "cells": d["cells"], "n": d["n"],
                          "n_between_0.45_0.62": sum(1 for r in rows if 0.45 <= r["p"] < 0.62)}
    return out


def main():
    outp = Path(sys.argv[1])
    # availability cuts' rows: he played one of his last two weeks (its main filters the same way)
    A = [r for r in json.loads((outp / "frame_q.json").read_text()) if r["act"]]
    res = {}
    for name in ("served", "recalibrated"):
        B = [dict(r) for r in A]
        if name == "recalibrated":
            for r in B:
                r["p"] = r["q"]
        res[name] = derive(B)
        print("=====", name)
        for k, x in res[name].items():
            c = x.get("curve") or x["neg_mae"]["curve"]
            pl = x.get("pooled") or x["neg_mae"]["pooled"]
            wk = x.get("walk") or x["neg_mae"]["walk"]
            print(k, "curve", c)
            print("   pooled", {a: pl.get(a) for a in ("best", "interval", "plateau", "plateau_centre", "z_vs_control", "share_boot_pick_control")},
                  "walk", wk, {a: b for a, b in x.items() if a.startswith("z_") or a in ("r0", "rQ", "n_between_0.45_0.62")})
            if k == "SUB_SOUND_P":
                print("   pick-right", x["pick_right"]["curve"], x["pick_right"]["pooled"].get("best"), x["cells"])
    # how many unlisted rows each bar flags, and how often they sat
    for name, key in (("served", "p"), ("recalibrated", "q")):
        un = [r for r in A if r["pos"] != "QB" and not r["listed"] and 0 < r[key] < 1]
        print(name, "unlisted flaggable", len(un), {b: (sum(1 for r in un if r[key] < b), round(100 * sum(1 - r["y"] for r in un if r[key] < b) / max(1, sum(1 for r in un if r[key] < b)), 1))
                                                    for b in (0.45, 0.6, 0.8, 0.9, 0.95, 0.96, 0.97, 0.98, 0.99)})
        st = [r for r in un if r.get("st")]
        print("   starter-level", len(st), {b: (sum(1 for r in st if r[key] < b), round(100 * sum(1 - r["y"] for r in st if r[key] < b) / max(1, sum(1 for r in st if r[key] < b)), 1))
                                            for b in (0.45, 0.6, 0.8, 0.9, 0.95, 0.96, 0.97, 0.98, 0.99)})
    (outp / "recuts.json").write_text(json.dumps(res, indent=1, default=str))
    if "--record" in sys.argv:
        import protocol
        REG = ROOT / "reports" / "registry" / "play_chance_calib.jsonl"
        protocol.Registry(REG).record("cuts_on_recalibrated", "derive", json.loads(json.dumps(res, default=str)))
        print("recorded")


if __name__ == "__main__":
    main()
