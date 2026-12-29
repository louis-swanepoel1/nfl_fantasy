#!/usr/bin/env python3
"""Key role, round 3 (the switch-on build of the two returns gates): the pre-registration, written before the
shipped table is scored.

    python3 scripts/dev/keyrole/register_r3.py     # appends to reports/registry/key_role_20261228.jsonl (once)

Nothing here can adopt: the adoption evidence is round 2's primary (key_role.switch_on_returns /
final_gates_walk_lam, accepted). This round's one primary is a gate on the build as shipped; it can only stop the
switch-on. Standard library.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol  # noqa: E402

REG = ROOT / "reports" / "registry" / "key_role_20261228.jsonl"
IDEA = "key_role.switch_on_returns_r3"

PRIMARY = (
    "PRIMARY (round 3, the shipped-state gate; one variant; it can only BLOCK the switch-on, never adopt: the "
    "adoption evidence is key_role.switch_on_returns / final_gates_walk_lam, +4.64% miss size, z 6.89, pick-right "
    "57.69% -> 59.36%, accepted by the chief of staff on 29 Dec 2026). WHAT SHIPS: derived_keyrole.ON = True serving "
    "only derived_keyrole.SERVED (returns.LEAD RB 0.10, WR 0.10, TE 0.04; returns.INFLATED RB 0.0125, WR 0.00625, "
    "TE 0.0125), every other derived name HELD at today's value; data/returns_params.json 'lam' replaced by "
    "returns_fit.fit_lam on the return events gated at those values, fitted on all the data we have (the file's own "
    "current 2026 and before 12), every other key of the file byte for byte as on origin/main. The events are a "
    "committed pack in scripts/dev/keyrole/ and the table is written by a committed script there, so the lam is "
    "reproducible from committed inputs. Expected table (round 2 task 1's rebuild): RB|carry_share 0.147, RB|share "
    "0.058, WR|share 0.257, TE|share 0.137; a table further than 0.005 from any of these is still written (the "
    "data-derived value is the fit on the data we have) and the difference and its cause are reported. PASS, all "
    "three: (1) REPRODUCIBLE: the committed script run on the committed pack gives a 'lam' equal to the file's, "
    "exactly, on two runs, and the file differs from origin/main's in 'lam' only. (2) AS SERVED: the registered "
    "diagnostic key_role.switch_on_returns / final_gates_shipped_lam (scripts/dev/keyrole/r2_score.py --record: the "
    "same 2,685 rows 2021-26, both gates at the final values with the file's lam table in every season, against "
    "today's gates with origin/main's table; miss size = MAE against actual league fantasy points, paired, SE "
    "clustered by team-game; close-pair pick-right on pairs within 3 points) has, in the ALL cell, pooled miss size "
    "z >= -1, pooled close-pair pick-right z >= -1, and no season 2021-26 below z -2 (2026 one season among them). "
    "The table is in-sample for 2021-26, so a good number here proves nothing and is not quoted as a gain; only a "
    "bad one counts. RB, WR and TE cells are reported pooled and season by season with the same three bars; a "
    "position season below z -2 is named for the chief of staff (it would need a season-guard entry under the 24-25 "
    "Dec rule) but does not change this verdict, as in round 2 (the switch is by name, not by position). (3) ONLY "
    "THE TWO: with ON True, derived_keyrole.get returns today's object for every HELD name and the derived value "
    "for the two SERVED names (tests.test_derived_keyrole), and the harness check r1_joint_reproduced still gives "
    "+4.01% (z 6.54). SEEDS: 0 refit arms (no trees or boosted models; lam is a closed-form ratio): deterministic, 1 "
    "run is the whole evidence, the 3-seed rule does not apply. OUTCOME: passes -> ON stays True with this table "
    "and no season-guard entry (the adopted test, final_gates_walk_lam, has no season below z -2 in any cell: RB "
    "2021 z -1.31; round 1's z -2.12 was returns.LEAD alone, which is not what is served). Fails -> ON back to "
    "False, data/returns_params.json restored from origin/main, the failure reported to the chief of staff. Every "
    "variant run is recorded."
)
DIAG_REPLAY = (
    "DIAGNOSTIC, never adoptable: all 12 boards built offline from one cache snapshot at one clock, HEAD (ON True, "
    "refitted lam) against origin/main (scripts/dev/boards.py build and diff). Every number and suggestion that "
    "moves is listed. Expected to move: later-weeks numbers of counted fill-ins and what reads them (ros.weekly, "
    "value, playoff_avg, waiver rows, drops, bids, trades, future lineups, their suggestions). Must NOT move: any "
    "this-week projection, chance or range; anything a HELD name feeds (gamble-list signs, the volume-risk flag); "
    "any number of a kicked-off player for the week under way. Two traces are owed with numbers: Week 16 "
    "ros.weekly moving for 4 rostered players while Week 16 is under way, and team 10's waiver targets 5 -> 0. Each "
    "is either a bug (fixed generally, with a synthetic test that fails without the fix) or a correct consequence "
    "explained with the numbers. No verdict reads the replay; an unexplained move outside the expected list stops "
    "the PR."
)


def main() -> int:
    reg = protocol.Registry(REG)
    if reg.primary(IDEA):
        print("already registered:", IDEA, "->", reg.primary(IDEA))
        return 0
    reg.register(IDEA, "shipped_state_gate", PRIMARY, primary=True)
    reg.register(IDEA, "board_replay_12", DIAG_REPLAY, primary=False)
    print("registered", IDEA, "->", REG)
    return 0


if __name__ == "__main__":
    sys.exit(main())
