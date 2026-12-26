"""Lead backs by condition (offline; numpy). Backlog O7 and "Lead backs by week". reports/research_lead_backs.md.

    PY scripts/research_lead_backs.py register   # the gate, the one primary and every diagnostic, before any score
    PY scripts/research_lead_backs.py measure    # task T1: the gap by cell on today's served RB number, the gate
    PY scripts/research_lead_backs.py score      # task T2: the registered variants (protocol.Registry, protocol.verdict)

`register` is the project manager's pre-registration (26 Dec 2026), committed before anything was measured on the
version 21 served numbers. `measure` and `score` are written by the workers against the constants below; the
constants and SPECS are frozen: a change to them after the registration commit is a new idea with a new name.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import protocol as P  # noqa: E402

REG = Path(__file__).resolve().parents[1] / "reports" / "registry" / "lead_backs.jsonl"
IDEA = "lead backs by condition (RB served number, this week)"
TARGETS = (2021, 2022, 2023, 2024, 2025, 2026)
LEAD_COL, LEAD_MIN = "om_lead", 0.5          # the RB stack's own lead split (train_blend.SPLITS "lead")
WIND_MPH = 15.0                               # outdoor, as played in history (features.game_weather(game, live=False))
CELLS = ("wind15", "indoor", "wk5_12", "wk13")   # wind15/indoor against outdoor known wind under 15; a week band against the other bands
GATE_Z = 2.0
THIN_ROWS = 300                               # reports/derivation_protocol.md: a cell under this is named thin
K_GRID = (0, 100, 300, 600, 1200, 2400)       # shrink n / (n + k)
K_FIXED = 300
MIN_CELL, MIN_REF = 30, 100                   # earlier rows before any offset
CLIP = 3.0                                    # points
SOUND = ("a lead back's served number is the RB stack's lead split (about 0.63 own model, 0.17 pooled trees, 0.20 rank "
         "member; reports/blendrb_round.md), and the members that read wind and roof carry about 4% of it, so strong "
         "wind outdoors (less scoring, known from the forecast), a dome (no weather) and the week of the season (known) "
         "do not reach him; the offset is his group's own measured median leftover in that condition, walk-forward")

GATE = ("GATE (task T1; not adoptable). On the served RB number as it ships today (own_model FIELDS_VERSION 21 matrix, the "
        "shipped walk-forward series: rank recipe R3 where it differs else E3, each plus its walk-forward median shift, "
        "leaned to the Base as blend_model.lean_weight_for; scripts/dev/rainx/rainx.py frame), graded rows 2021-26, lead "
        "rows = om_lead >= 0.5. Four cells: wind15 (outdoor, as-played wind 15+ mph) and indoor (dome or closed roof), each "
        "against outdoor rows with known wind under 15 mph (an open retractable roof on the default and a game with no "
        "wind from the schedule or the archive fill are unknown: in no wind cell and not in the reference); wk5_12 and "
        "wk13 (Weeks 13+), each against lead rows in the other week bands. Statistic: the above-rate, share of rows "
        "scoring over the number, in the cell minus the reference (a regression of the over flag on the cell flags, SEs "
        "clustered by team-game), pooled over 2021-26. A cell is OPEN when |z| >= 2.0. Reported beside it and not read by "
        "the gate: median leftover in points, mean leftover given the number, MAE, rows, each season 2021-26 with 2026 as "
        "one season, the same for the week's top 24 and top 12 by the served number, the above-rate of all lead rows, and "
        "wind bands 0-10, 10-15, 15-20, 20+. A cell under 300 rows is named thin. No cell open: the project stops there "
        "and nothing below is scored. A gap only in the mean is reported as a mean_pts question, not a reason to score.")
PRIMARY = ("PRIMARY: lead-back cell offset, k nested. For each RB row with om_lead >= 0.5 in an OPEN cell, this week only: "
           "served' = max(served + sum of its open cells' offsets, 0), one offset per dimension (wind/roof, week band). "
           "Offset of cell c for week t = clip(n/(n+k) x [median(y - served) over earlier graded lead rows in c  minus  "
           "median(y - served) over earlier graded lead rows in c's reference], -3, +3); earlier = graded frame rows of "
           "weeks before t (2021 on); residuals always on the control served number; n = earlier rows in c; 0 until "
           "30 earlier rows in c and 100 in the reference. k for target season S = the grid value (0, 100, 300, 600, 1200, "
           "2400) with the lowest served MAE on lead rows in the open cells over target seasons before S (ties: the larger "
           "k); 2021 uses 300. History reads the as-played wind, live would read the forecast. Scored against the control "
           "on identical rows (every graded RB row 2021-26, the control scores exactly 0), paired, SEs clustered by "
           "team-game, per season, protocol.verdict with the season check (2026 one season among six; a season blocks "
           "only below z -2; one such season is a guard entry, two block), sound reason as SOUND. Targeted rows: lead rows "
           "in the open cells. Led by: served MAE and pick-right on close pairs (scripts/pairwise.py, the week's top 24 "
           "by the control number; all pairs, close pairs, pairs holding a moved row); then starters (top 24, top 12), "
           "the above-rate in each open cell before -> after (it should move toward the reference's, not past it), "
           "pooled and each season. Wire rule, fixed now: wired OFF behind a new switch only if protocol.verdict adopts "
           "the primary (any path, guard included); a switch-on is recommended only if, further, the targeted rows' gain "
           "is above 0 and close-pair pick-right is not lower.")
DIAG = {
    "k300": "the primary with k fixed at 300 (no nesting)",
    "k0": "the primary unshrunk (k = 0): the raw difference of medians",
    "all_rb": "k300 on every RB row in the open cells, offsets measured on all RB rows: does the lead restriction matter",
    "top24": "k300 with the lead group = the week's top 24 RB by the control served number, in place of om_lead",
    "prop": "k300 in proportional form: served x (1 + g), g = the shrunk difference of medians of y / served - 1 "
            "(rows with served >= 1), clipped +-0.3",
    "only_wind15": "k300 with the wind15 cell alone (run only if wind15 is open and another cell is too)",
    "only_indoor": "k300 with the indoor cell alone (run only if indoor is open and another cell is too)",
    "only_wk5_12": "k300 with the wk5_12 cell alone (run only if it is open and another cell is too)",
    "only_wk13": "k300 with the wk13 cell alone (run only if it is open and another cell is too)",
    "control": "the served number unchanged; must score exactly 0",
}


def register() -> None:
    reg = P.Registry(REG)
    reg.register(IDEA, "lead_cell_offset", PRIMARY, primary=True)
    reg.register(IDEA, "gap_gate", GATE, primary=False)
    for name, spec in DIAG.items():
        reg.register(IDEA, name, "Diagnostic, never adoptable: " + spec, primary=False)
    print(P.registry_table(REG))


if __name__ == "__main__":
    {"register": register}[sys.argv[1]]()
