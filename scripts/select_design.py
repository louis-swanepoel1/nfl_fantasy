"""Step 2 of choosing the decision matrix: the design per position.

Every design in matrix.DESIGNS is scored walk-forward on the selection
season (last season). Each position takes the design with the lowest error
there; the choice is then scored, untouched, on the current season.

    python scripts/select_design.py
Writes reports/design_selection.json, which matrix.live() reads.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import matrix as M  # noqa: E402
from sources import ROOT, Fetcher  # noqa: E402

POSITIONS = ("QB", "RB", "WR", "TE", "K", "DEF")
# Every position runs on our own prediction: Sleeper's projection may be one factor
# among many, but a design that is only Sleeper's number (as is, or recalibrated)
# is never chosen. They're still scored, as the benchmark.
SLEEPER_ONLY = {"raw_sleeper", "sleeper"}
CANDIDATES = [d for d in M.DESIGNS if d not in SLEEPER_ONLY]


def main():
    M.use_numpy()  # offline: same normal equations, solved with numpy when installed
    cfg = json.loads((ROOT / "config.json").read_text())
    f = Fetcher()
    league = f.sleeper(f"/league/{cfg['league_id']}")
    U = M.Universe(f, int(league["season"]), league)
    helped = json.loads((ROOT / "reports" / "factor_selection.json").read_text())["factors"]
    sel, cur = U.current - 1, U.current
    # Make "helped" visible to evaluate() before any selection file exists.
    M.SELECTION.write_text(json.dumps({"choice": {}, "helped": helped}))
    s = M.evaluate(U, list(range(2, 18)), season=sel, designs=M.DESIGNS, verbose=False)
    choice = {pos: min(CANDIDATES, key=lambda d: s[d][pos]["mae"]) for pos in POSITIONS}
    for pos in POSITIONS:
        print(f"{pos} on {sel}: " + ", ".join(f"{d} {s[d][pos]['mae']}" for d in M.DESIGNS) + f" -> {choice[pos]}")
    c = M.evaluate(U, list(range(2, 11)), season=cur, designs=M.DESIGNS, choice=choice, verbose=False)
    print(f"\nConfirm on {cur}, weeks 2-10 (never used for selection):")
    for pos in POSITIONS:
        print(f"{pos}: {choice[pos]} {c['chosen'][pos]['mae']} | Sleeper {c['sleeper'][pos]['mae']} | "
              f"old model {c['old'][pos]['mae']} | n {c['chosen'][pos]['n']}")
    out = {"selection_season": sel, "confirm_season": cur, "confirm_weeks": "2-10", "choice": choice, "helped": helped,
           "rule": "Sleeper-only designs (raw_sleeper, sleeper) are scored as the benchmark but never chosen.",
           "selection": {d: s[d] for d in s}, "confirm": {d: c[d] for d in c}}
    M.SELECTION.write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
