"""QB chance of playing: the amendment's second diagnostic (registered after the first scores, never adoptable):
the layer on expected starters only (served chance 0.90+), where the page's stars on healthy QBs come from.
Research only (numpy).

    python scripts/dev/qbkcalib/diag_qb.py <out folder> [--record]
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent


def _load(name):
    s = importlib.util.spec_from_file_location("qbk_" + name, HERE / f"{name}.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


RUN, REG = _load("run"), _load("reg")
SPEC = ("AMENDMENT, a diagnostic registered AFTER the first scores (never adoptable). The primary's QB loss on "
        "points sits mostly on backups (served about 21%, raised to about 30%: under absolute error a man who "
        "plays under half the time is best priced at 0). Diagnostic: the same form fitted and served on QB rows "
        "with a served chance of 0.90 or more only (expected starters); every other QB row keeps p. Same "
        "walk-forward, same legs (Brier; points on the registered v and on the level-median v).")


def main():
    outp = Path(sys.argv[1])
    A = [r for r in json.loads((outp / "frame.json").read_text()) if r["pos"] in RUN.POS]
    RUN.median_scale(A)
    RUN.median_scale(A, by_level=True, key="vl")
    rows = sorted([r for r in A if r["pos"] == "QB" and RUN.in_scope(r) and r["p"] >= 0.90], key=lambda r: (r["s"], r["w"], r["team"], r["id"]))
    r, q = RUN.score(rows, "platt_level")
    for rr, x in zip(rows, q):
        rr["q2"] = float(x)
    un = [x for x in rows if not x["listed"]]
    r["flags"] = {k: {"unlisted": len(s), "flagged_served": sum(x["p"] < 0.95 for x in s), "flagged_recal": sum(x["q2"] < 0.95 for x in s),
                      "sat_pct": round(100 * sum(1 - x["y"] for x in s) / max(1, len(s)), 1)}
                  for k, s in (("all", un), ("starter_level", [x for x in un if x["st"]]), ("2026", [x for x in un if x["s"] == 2026]))}
    slim = {a: x for a, x in r.items() if not a.startswith("reliability") and a != "cells"}
    print(f"n {r['n']} Brier {r['brier_before']:.4f} -> {r['brier_after']:.4f}; MAE {r['mae_before']:.3f} -> {r['mae_after']:.3f}")
    for what in ("brier_gain", "mae_gain", "mae_gain_level_median"):
        print("  " + what + ": " + "  ".join(f"{a} {1e4 * x['mean'] if what == 'brier_gain' else x['mean']:+.3f} (z {x['z']:+.1f}, n {x['n']})" if x.get("z") is not None else f"{a} thin" for a, x in r[what].items()))
    print("  coef", r["coef_full"], r["coef_by_season_end"], "\n  verdict", r["verdict"], "\n  flags", r["flags"])
    print("  after targeted", [(x["band"], x["n"], x["served"], x["played"]) for x in r["reliability_after_targeted"]])
    print("  after rest", [(x["band"], x["n"], x["served"], x["played"]) for x in r["reliability_after_rest"]])
    (outp / "diag_qb.json").write_text(json.dumps(r, indent=1))
    if "--record" in sys.argv:
        import protocol
        R = protocol.Registry(REG.REG)
        if R.entry("amendment_qb_k", "qb_expected_starters") is None:
            R.register("amendment_qb_k", "qb_expected_starters", primary=False, spec=REG.FRAME + SPEC)
        R.record("amendment_qb_k", "qb_expected_starters", slim)
        print("recorded")


if __name__ == "__main__":
    main()
