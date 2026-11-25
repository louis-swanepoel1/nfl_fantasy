"""Step 1 of choosing the decision matrix: which factors earn their place.

Rolling origin (scripts/protocol.py). Every season 2020-2025 is predicted
walk-forward (each week fitted only on earlier weeks) by the all-factor model
and, for each factor, the same model without it. A factor's "helps_by" in a
season is the rise in mean absolute error when it is left out. The factors
kept for season Y are chosen ONLY on seasons before Y (protocol.keep_factor:
helps by TOL+ pooled, each season equal weight, and leaving it out doesn't
help in a majority of them). The live set (for 2026) is chosen on 2021-2025.

Leave-one-out understates factors that overlap (two that carry the same signal
each look useless alone), so this feeds the "helped" design; select_design.py
then picks the design per position.

    python scripts/select_factors.py          # ~5-10 minutes, numpy
Writes reports/factor_selection.json.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import calibrate as C  # noqa: E402
import protocol as P  # noqa: E402
from sources import ROOT  # noqa: E402

OUT = ROOT / "reports" / "factor_selection.json"
SEASONS = list(range(P.FIRST_SEASON, P.CURRENT))      # LOO is only needed on seasons that select
TARGETS = list(range(P.FIRST_SCORED, P.CURRENT + 1))


def build(D, seasons=SEASONS, targets=TARGETS, log=print) -> dict:
    res = C.factor_stage(D, seasons, log)
    rolling = {Y: C.helped_for(res, Y) for Y in targets}
    rolling_policy = {Y: C.helped_for(res, Y, "policy") for Y in targets}
    old = {Y: C.helped_last_season(res, Y) for Y in targets}
    live_sel = P.selection_seasons(P.CURRENT, res)
    factors = {}
    for key, v in sorted(rolling[P.CURRENT].items()):
        w = P.season_weights(live_sel, P.CURRENT)
        rows = [res[s][key] for s in live_sel if key in res[s]]
        factors[key] = {"mae_with": round(sum(w[s] * res[s][key]["mae_with"] for s in live_sel if key in res[s]), 4),
                        "mae_without": round(sum(w[s] * res[s][key]["mae_without"] for s in live_sel if key in res[s]), 4),
                        "helps_by": v["helps_by"], "keep": v["keep"], "seasons_hurt": v["seasons_hurt"],
                        "by_season": {s: res[s][key]["helps_by"] for s in live_sel if key in res[s]}} if rows else v
    return {"protocol": "rolling origin: factors for season Y chosen on seasons before Y (scripts/protocol.py)",
            "selection_seasons": live_sel, "tolerance": P.TOL, "pooling": P.POOLING,
            "factors": factors,
            "by_season": {str(s): v for s, v in res.items()},
            "rolling": {str(Y): {k: v["keep"] for k, v in r.items()} for Y, r in rolling.items()},
            "rolling_policy": {str(Y): {k: v["keep"] for k, v in r.items()} for Y, r in rolling_policy.items()},
            "last_season_only": {str(Y): {k: v["keep"] for k, v in r.items()} for Y, r in old.items()}}


def load(path: Path = OUT) -> dict:
    """factor_selection.json with season keys as ints and the helped dicts
    select_design / matrix.spec expect ({"skill.vol": {"keep": bool}})."""
    raw = json.loads(path.read_text())
    out = dict(raw)
    for k in ("rolling", "rolling_policy", "last_season_only"):
        out[k] = {int(Y): {f: {"keep": v} for f, v in r.items()} for Y, r in raw.get(k, {}).items()}
    out["by_season"] = {int(s): v for s, v in raw.get("by_season", {}).items()}
    return out


def main():
    t = time.time()
    D = C.Data(C.load_rows(), C.opponents())
    print(f"{D.n} rows ({time.time() - t:.0f}s)", flush=True)
    out = build(D, log=lambda m: print(m, flush=True))
    OUT.write_text(json.dumps(out, indent=1))
    kept = [k for k, v in out["factors"].items() if v["keep"]]
    print(f"live set (chosen on {out['selection_seasons']}): {kept}")
    for Y in TARGETS:
        print(Y, [k for k, v in out["rolling"][str(Y)].items() if v])
    print(f"done ({time.time() - t:.0f}s)")


if __name__ == "__main__":
    main()
