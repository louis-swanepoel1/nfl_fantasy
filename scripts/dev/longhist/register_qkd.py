"""Pre-registration of idea `qkd_window` (owner, 26 Dec 2026: "QB, K, DEF only"): run once, before any score.

Appends to reports/registry/longer_history.jsonl (protocol.Registry). Standard library; reads no data, scores nothing.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol as P  # noqa: E402

IDEA = "qkd_window"
PRIMARY = (
    "PRIMARY, a FRAME change (it changes how changes are judged, no prediction). The adoption window per position: "
    "QB, K and DEF scored on 2013-2026 with every season before 2021 pooled only (in the pooled gain and SE; never "
    "in the season check, never in the wins-or-ties count, never a season guard or a guard trigger, whatever its z); "
    "RB, WR and TE scored on 2021-2026 exactly as today (ADOPT_FROM RB/WR/TE = 2021, so they have no pooled-only "
    "season). Seasons from 2021, 2026 included, keep today's rule (protocol.RULE, season_guard: one season below "
    "z -2 is a guard, two or more block; 2026 is one season among them). Passes when ALL hold: "
    "(1) the no-change control scores exactly 0 (gain 0, SE 0) in every scored season: QB, K, DEF 2013-26 and RB, "
    "WR, TE 2021-26; "
    "(2) at RB, WR and TE the patched protocol.seasons_for(pos, wide=True) equals protocol.ADOPT_SEASONS and "
    "pooled_only_seasons of it is empty, and every recorded RB/WR/TE verdict re-run through the patched "
    "protocol.verdict (the per-season comparisons saved by the longer-history re-score and the saved fixtures of "
    "tests/test_protocol.py, tests/test_season_rescore.py and tests/test_longhist_rescore.py) is identical to the "
    "unpatched verdict key for key, apart from the one new key pooled_only == []; "
    "(3) at every position a call without pooled_only returns today's verdict exactly (same apart from "
    "pooled_only == []), so nothing changes until a caller asks for the wide window; "
    "(4) composition with the one-season guard: a synthetic frame with one pre-2021 season at z < -2 gives no "
    "season_block entry, no guard and no fail; with one pre-2021 and one 2021+ season below -2 the result is exactly "
    "the guard on the 2021+ season alone (not a two-season block); the same bad season moved to 2021 or later does "
    "block or guard as today; a pooled-only season never raises or lowers seasons_needed; "
    "(5) own_model_eval.walk_window keeps the lifted six-season cut for pre-2021 fits whatever "
    "data/fit_seasons.json says, and restores the setting afterwards (a test that fails when lifted_cut is removed). "
    "Not a pass condition, already measured in idea longer_history and not re-tested here: pooled SE on 2013-26 "
    "over 2021-26 is 0.77 (QB own model), 0.45 (K) and 0.49 (DEF), inside the 0.80 bar. "
    "REPORTED with no bar, for every recorded QB, K and DEF decision that has per-season comparisons on both "
    "windows: miss size (pooled MAE gain and z, each season's z, 2026 as one season) and pick-right on close "
    "pairs (scripts/pairwise.py, all pairs and close pairs) on both windows, the path protocol.verdict returns on "
    "each, and a list of every verdict whose adopt, path, guard or watch differs. A changed QB/K/DEF verdict is "
    "listed for the owner; this job turns no switch on and off and changes no live number. Nothing is tuned, so "
    "there is no nested walk-forward pick."
)
DIAG = [
    ("six_season_control", "Control: today's window (every position 2021-26) through the patched protocol; must "
     "equal the unpatched verdicts exactly."),
    ("rb_wr_te_verdicts_unchanged", "Diagnostic for condition 2: count of recorded RB/WR/TE verdicts compared and "
     "the number that differ (must be 0); each named."),
    ("qkd_verdicts_both_windows", "Diagnostic, no bar: each recorded QB/K/DEF decision on 2021-26 and 2013-26: "
     "pooled gain, z, SE, per-season z, path, guard, watch, pick-right all and close pairs; the differences listed."),
    ("pre2021_in_check", "Rejected alternative, reported only: pre-2021 seasons at QB/K/DEF also enter the season "
     "check and can guard or block. Verdicts under it listed beside the primary's. Never adoptable."),
    ("pre2021_in_count", "Rejected alternative, reported only: pre-2021 seasons at QB/K/DEF also enter the "
     "wins-or-ties count (two thirds of 14). Verdicts under it listed beside the primary's. Never adoptable."),
]

if __name__ == "__main__":
    reg = P.Registry(ROOT / "reports" / "registry" / "longer_history.jsonl")
    reg.register(IDEA, "qkd_2013_rest_2021_pooled_only", PRIMARY, primary=True)
    for v, spec in DIAG:
        reg.register(IDEA, v, spec, primary=False)
    print(reg.primary(IDEA), len([e for e in reg.entries() if e["idea"] == IDEA]))
