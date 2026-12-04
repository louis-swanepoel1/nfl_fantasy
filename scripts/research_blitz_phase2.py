"""Phase 2 of the blitz research (4 Dec 2026): the pre-registered quick check
(reports/registry/blitz_share_20261204.json) on own_model_exp's Runner. Offline; numpy.

    python scripts/research_blitz_phase2.py   # control, V1_position_blitz, V1_lag2, V3 oracle

Writes reports/research_blitz_share_phase2.json and the registry's JSON-lines results
(reports/registry/blitz_share_20261204_results.jsonl).
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import own_model_eval as E  # noqa: E402
import own_model_exp as X  # noqa: E402
import protocol as P  # noqa: E402
from sources import ROOT  # noqa: E402

OUT = ROOT / "reports" / "research_blitz_share_phase2.json"
REG = P.REGISTRY_DIR / "blitz_share_20261204_results.jsonl"


def table(R, name):
    pred = R.blitz[name]["pred"]
    tab = E.by_pos_season(R.D, R.base, pred, positions=X.SKILL)
    out = {}
    for p in X.SKILL:
        v = R.blitz[name]["verdicts"][p]
        out[p] = {"pooled": {k: tab[p]["pooled"].get(k) for k in ("pct", "z", "gain", "se")},
                  "seasons": {str(s): {"pct": d.get("pct"), "z": P._z(d), "n": d.get("n")}
                              for s, d in tab[p]["seasons"].items()},
                  "targeted": {k: R.blitz[name]["targeted"][p].get(k) for k in ("n", "pct", "z")},
                  "adopt": v["adopt"], "path": v["path"], "two_se": v["two_se"], "small_win": v["small_win"],
                  "sound": v["reasons"], "wins_or_ties": v["wins_or_ties"]}
    return out


def main():
    if REG.exists():
        REG.unlink()
    reg = P.Registry(REG)
    t = time.time()
    R = X.Runner(registry=reg, primaries={"blitz_share": "V1_position_blitz"})
    R.idea = "control"
    X.fam_control(R)
    ctl = R.results["control (own_model as is)"]
    R.idea = "blitz_share"
    X.fam_blitz_share(R)
    out = {"control": {p: {"pct": d["pooled"]["pct"], "z": d["pooled"]["z"]} for p, d in ctl.items()},
           "variants": {n: {"coverage": R.blitz[n]["coverage"], "positions": table(R, n)} for n in R.blitz},
           "seconds": round(time.time() - t)}
    OUT.write_text(json.dumps(E._clean(out), indent=1))
    np.savez_compressed(ROOT / ".cache_blitz" / "phase2_preds.npz", base=R.base,
                        **{n.replace(" ", "_"): R.blitz[n]["pred"] for n in R.blitz})
    print(P.registry_table(reg.path))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
