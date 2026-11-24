"""Step 1 of choosing the decision matrix: which factors earn their place.

Runs walk-forward on the selection season (last season, never the one we
report on): for each factor, refit the all-factor model without it and
measure the change in mean absolute error. A factor "helps" when removing it
makes things worse by at least TOL. Leave-one-out understates factors that
overlap (two that carry the same signal each look useless alone), so this
feeds the "helped" design; select_design.py then picks per position.

    python scripts/select_factors.py
Writes reports/factor_selection.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import matrix as M  # noqa: E402
from sources import ROOT, Fetcher  # noqa: E402

TOL = 0.002


def pooled(res: dict, group: str) -> float:
    pairs = [(v["mae"], v["n"]) for p, v in res["all"].items() if M.group_of(p) == group]
    n = sum(k for _, k in pairs)
    return sum(m * k for m, k in pairs) / n if n else 0.0


def main():
    M.use_numpy()  # offline: same normal equations, solved with numpy when installed
    cfg = json.loads((ROOT / "config.json").read_text())
    f = Fetcher()
    league = f.sleeper(f"/league/{cfg['league_id']}")
    U = M.Universe(f, int(league["season"]), league)
    season, weeks = U.current - 1, list(range(2, 18))
    base = M.evaluate(U, weeks, season=season, verbose=False)
    report = {"selection_season": season, "tolerance": TOL, "factors": {}}
    for g, names in M.FACTORS.items():
        b = pooled(base, g)
        for n in names:
            r = M.evaluate(U, weeks, drop={g: {n}}, season=season, verbose=False)
            gain = pooled(r, g) - b
            report["factors"][f"{g}.{n}"] = {"mae_with": round(b, 4), "mae_without": round(pooled(r, g), 4),
                                             "helps_by": round(gain, 4), "keep": gain >= TOL}
            print(f"{g}.{n}: helps by {gain:+.4f}", flush=True)
    (ROOT / "reports" / "factor_selection.json").write_text(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
