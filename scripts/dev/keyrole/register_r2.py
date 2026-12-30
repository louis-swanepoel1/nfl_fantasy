#!/usr/bin/env python3
"""Key role, round 2 (the switch-on of the two returns gates): the pre-registration, written before any re-score.

    python3 scripts/dev/keyrole/register_r2.py     # appends to reports/registry/key_role_20261228.jsonl (once)

One idea, one primary; two diagnostics that can never adopt. Standard library.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol  # noqa: E402

REG = ROOT / "reports" / "registry" / "key_role_20261228.jsonl"
IDEA = "key_role.switch_on_returns"

PRIMARY = (
    "PRIMARY (round 2, the switch-on check; one variant). WHAT IS SWITCHED: scripts/derived_keyrole.py with ON set "
    "and every other DERIVED name in HELD, so derived_keyrole.get serves only returns.LEAD (RB 0.10, WR 0.10, TE "
    "0.04) and returns.INFLATED (RB 0.0125, WR 0.00625, TE 0.0125); the scorer asserts that no other name differs "
    "from today's value. NUMBER: the served fill-in later-weeks number exactly as round 1 defined it "
    "(scripts/dev/keyrole/a_returns.py, written in families_A.json before any score): the fill-in's league points "
    "per game over the 4 team games after the first choice returns = his points per game in his last 4 games during "
    "the absence x min(1, share after / share during) when gated, unchanged when not; returns.WINDOW stays 4. ROWS: "
    "the same universe, 2,685 (return, teammate) rows 2021-26 (RB 494, WR 1,729, TE 462), identical rows in both "
    "arms. ARM: both gates at the FINAL 2027 values above in every test season (not each season's nested pick: this "
    "is what will be served), lam from returns_fit.fit_lam on the gated events of seasons before the test season "
    "only (walk-forward; the same function that writes data/returns_params.json 'lam'). CONTROL: today's gates "
    "(LEAD RB 0.30, WR 0.15, TE 0.12; INFLATED RB 0.10, WR 0.05, TE 0.05) with lam fitted the same way; it scores "
    "exactly 0 against itself (asserted). SCORE: miss size = MAE against actual league fantasy points, paired "
    "differences, SE clustered by team-game (season+team+week); close-pair pick-right as round 1 (pairs within 3 "
    "points, SE across the 6 seasons, which is coarse). Lead with miss size and close-pair pick-right, pooled and "
    "for every season 2021-26, 2026 one season among them, for ALL and for RB, WR, TE. PASS (the ALL cell decides): "
    "protocol.verdict with protocol.season_check on 2021-26, seasons equal (2-SE and small-win need two thirds of "
    "seasons won or tied; sound path pooled and targeted z >= -1; a single season blocks only below z -2, and one "
    "such season passes with a season-guard entry named), targeted rows = rows whose number moves 0.05+ points, AND "
    "pooled close-pair pick-right change z >= -1. The RB, WR and TE cells are reported with the same rule; a "
    "position cell that fails it is named for the owner but does not change this verdict (the switch is by name, "
    "not by position). SEEDS: 0 refit arms (no trees or boosted models are refitted; lam is a closed-form ratio), so "
    "the result is deterministic and 1 run is the whole evidence; the 3-seed rule does not apply. OUTCOME: passes "
    "-> ON stays set with the refitted lam and the guard entries the season check names (RB 2021 for returns.LEAD "
    "is already known, z -2.12). Fails -> ON goes back to False, data/returns_params.json is restored from "
    "origin/main, nothing is served, and the failure is reported to the chief of staff. Every variant run is "
    "recorded."
)
DIAG_SHIPPED = (
    "DIAGNOSTIC, never adoptable: the same rows, gates and score with the one lam table actually written to "
    "data/returns_params.json by the refit (fitted on every season, so in-sample for 2021-26), against today's gates "
    "with origin/main's lam table. Shows the number as the page will serve it; no verdict reads it."
)
DIAG_R1 = (
    "DIAGNOSTIC, never adoptable (harness check): round 1's key_role.joint_A returns block re-run unchanged (each "
    "season at its nested picks); it must reproduce +4.01% (z 6.54) pooled and pick-right 0.5769 -> 0.5927, else the "
    "scorer or the row pack has drifted and no round 2 number is reported until that is explained."
)


def main() -> int:
    reg = protocol.Registry(REG)
    if reg.primary(IDEA):
        print("already registered:", IDEA, "->", reg.primary(IDEA))
        return 0
    reg.register(IDEA, "final_gates_walk_lam", PRIMARY, primary=True)
    reg.register(IDEA, "final_gates_shipped_lam", DIAG_SHIPPED, primary=False)
    reg.register(IDEA, "r1_joint_reproduced", DIAG_R1, primary=False)
    print("registered", IDEA, "->", REG)
    return 0


if __name__ == "__main__":
    sys.exit(main())
