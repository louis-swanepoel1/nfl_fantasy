"""Indoor mean lift: does `mean_pts` at RB/WR/TE run low indoors? (offline; numpy). reports/research_indoor_mean.md.
Follow-up to reports/research_lead_backs.md ("Indoor is a gap in the mean only").

    PY scripts/research_indoor_mean.py register   # the gate, the one primary and every diagnostic, before any score
    PY scripts/research_indoor_mean.py measure    # task T1: the mean leftover by roof and role, the gate
    PY scripts/research_indoor_mean.py score      # task T2: the registered variants (protocol.Registry, protocol.verdict)

`register` is the project manager's pre-registration (26 Dec 2026), committed before anything was measured on the
served mean. `measure` and `score` are written by the workers against the constants below; the constants and specs
are frozen: a change to them after the registration commit is a new idea with a new name.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import protocol as P  # noqa: E402

REG = Path(__file__).resolve().parents[1] / "reports" / "registry" / "indoor_mean.jsonl"
IDEA = "indoor mean lift (RB/WR/TE mean_pts, this week)"
TARGETS = (2021, 2022, 2023, 2024, 2025, 2026)
POSITIONS = ("RB", "WR", "TE")
LEAD_COL, LEAD_MIN = "om_lead", 0.5
ROLES = ("lead", "other_rb", "wr", "te")           # lead = RB with om_lead >= 0.5; other_rb = every other RB
GROUPS = {"rb_all": ("lead", "other_rb"), "all": ROLES}
GATE_CELLS = ROLES + tuple(GROUPS)                # six gate cells, each: indoor against the same rows outdoors
INDOOR = ("dome", "closed")                        # nflverse `roof`; features.game_weather(game, live=False)["source"] == "dome"
OUTDOOR = ("outdoors", "open")                     # an open retractable roof plays outdoors
GATE_Z = 2.0
GATE_SEASONS = 4                                   # of 6: seasons whose own difference has the pooled sign
THIN_ROWS = 300                                    # reports/derivation_protocol.md: a cell under this is named thin, never open
K_GRID = (0, 150, 300, 600, 1200, 2400, 4800)      # shrink n / (n + k), n = earlier indoor target rows
K_FIXED = 600
MIN_IN, MIN_OUT = 300, 600                         # earlier indoor / outdoor target rows before any lift (else g = 0)
CLIP = 0.15                                        # |g| at most 15% of the mean
BRIER_Z = -1.0                                     # the win-odds companion: not harmful
SOUND = ("an indoor game has no wind, rain or cold and a fast surface; our RB/WR/TE mean has no roof input (own_model reads the "
         "roof only at K), so what the game line does not carry to the player is left in the leftover. The median is level "
         "indoors (reports/research_lead_backs.md: above-rate z +0.6), so the gap is in the upper tail, which only the mean "
         "carries; the mean feeds every sum (team totals, win odds, ranges, league odds).")

GATE = ("GATE (task T1; not adoptable). Frame: graded RB, WR and TE rows 2021-26 (2026 through its last graded week) on the "
        "own_model FIELDS_VERSION 21 matrices and the shipped walk-forward series, the served MEAN rebuilt as "
        "blend_model.from_members makes it: the served recipe's unshifted value v (rank recipe where it differs, else the "
        "rank-free one; no median shift) + (champion mean - champion median), floored at 0, leaned to the champion mean by "
        "blend_model.lean_weight_for; where the champion mean is missing the row is left out and counted. Sanity before any "
        "cell is read: the frame's served MEDIAN reproduces the lead-backs frame (RB MAE 4.40-4.50) and its indoor lead "
        "'mean leftover given the number' (+0.82, z +2.3) within rounding. Roof per row from the game's nflverse roof: "
        "indoor = dome or closed; outdoor = outdoors or open; blank = unknown, in neither. Six gate cells: lead (RB, om_lead "
        ">= 0.5), other_rb, wr, te, rb_all, all (RB+WR+TE). Statistic per cell: the coefficient d on the indoor flag in an "
        "OLS of points on [1, served mean, indoor flag] over the cell's rows with a known roof (role intercepts added in "
        "rb_all and all), SEs clustered by team-game, pooled; the same regression inside each season. A cell is OPEN when "
        "pooled |z| >= 2, it has 300+ indoor rows, and at least 4 of the 6 seasons carry the pooled sign. Reported beside "
        "it, never a gate: dome and closed as separate flags (and their difference with its z), the raw mean leftover "
        "(points - mean) and its z per roof class and role, the ratio sum(points)/sum(mean), squared error and MAE of the "
        "mean per cell, the above-rate of the served median, the same by season, and the count of cells expected open by "
        "chance (6 cells at |z| 2: about 0.3). TARGET SET, fixed by the gate: T = the union of the open role cells (lead, "
        "other_rb, wr, te); if no role cell is open and rb_all is, T = every RB; else if only `all` is open, T = RB+WR+TE. "
        "No cell open = stop: nothing is scored, nothing is wired.")

PRIMARY = ("PRIMARY: one indoor multiplier on the mean, k nested. For each row in the gate's target set T playing indoors "
           "(roof dome or closed), this week only: mean' = max(mean x (1 + g), 0); the median (healthy_pts, exp_pts) and "
           "every other row are untouched. g for week t = clip(n/(n+k) x [R_in / R_out - 1], -0.15, +0.15), R = sum(points) / "
           "sum(control served mean) over earlier graded T rows indoors (R_in) and outdoors (R_out); earlier = frame rows of "
           "weeks before t (2021 on); n = earlier indoor T rows; g = 0 until 300 earlier indoor and 600 earlier outdoor T "
           "rows. One g for all of T. k for target season S = the grid value (0, 150, 300, 600, 1200, 2400, 4800) with the "
           "lowest squared error of the mean on indoor T rows over the target seasons before S (ties: the larger k); 2021 "
           "uses 600. Scored paired against the control on every graded RB/WR/TE row with a known roof 2021-26: gain = "
           "(points - mean)^2 - (points - mean')^2 per row (the mean is the squared-error number; the median stays graded on "
           "MAE and does not move), per season {gain, se, z, n, pct of the control's squared error}, SEs clustered by "
           "team-game, protocol.verdict with the season check (2026 one season among six; a season blocks only below z -2; "
           "one is a guard entry, two block), subset = indoor T rows, sound = SOUND, registry_entry = this entry. COMPANION "
           "(must also hold for a pass): weekly matchup win-odds Brier through sim.py (sim_fit.brier's method) on every "
           "graded league week that can be replayed, the lifted means against the control on the same draws, paired by "
           "matchup: z >= -1. If no week can be replayed, say what is missing; the pass then needs the team-total check "
           "instead: over team-weeks with at least one indoor T player, mean(actual - sum of means) moves toward 0 and its "
           "squared error is not worse at z >= -1. Reported first (owner, 23 Dec): miss size (MAE and RMSE of the mean, mean "
           "leftover before and after, on indoor T rows and all rows) and pick-right on close pairs, which must be exactly "
           "unchanged because the ranking number does not move (count of changed picks = 0). Also reported: g and k by "
           "season, the three readings of derivation_protocol section 1 for g (nested pick, pooled optimum with a "
           "team-game bootstrap interval, plateau centre), own_views event subsets where the frame has them, and the "
           "card-range effect (p10-p90 cover on indoor T rows before and after, since sim.published_range reads the mean).")

DIAG = {
    "mean_gate": GATE,
    "k600": "the primary with k fixed at 600 (no nesting)",
    "k0": "the primary unshrunk (k = 0): the raw ratio",
    "per_role": "k600 with a separate g for each open role cell (kept separate only where two differ by 2 SE of the difference)",
    "all_skill": "k600 on every indoor RB, WR and TE row, g measured on all of them: is the lift general",
    "lead_only": "k600 on indoor lead backs only (om_lead >= 0.5), g measured on lead rows: the lead-backs report's cell",
    "dome_only": "k600 with indoor = fixed domes only (roof dome): a closed retractable roof is not certain before kickoff",
    "additive": "k600 in additive form: mean + a, a = the shrunk difference of mean leftovers (indoor minus outdoor), clipped +-1.5 points",
    "flat_all_weeks": "k600 with one g fitted on all earlier seasons only (refit once a season, not weekly): the form an exported constant would take",
    "control": "the served mean unchanged; must score exactly 0",
}


def register() -> None:
    reg = P.Registry(REG)
    reg.register(IDEA, "indoor_mean_mult", PRIMARY, primary=True)
    for name, spec in DIAG.items():
        reg.register(IDEA, name, spec if name == "mean_gate" else "Diagnostic, never adoptable: " + spec, primary=False)
    print(P.registry_table(REG))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "register":
        register()
    else:
        raise SystemExit("measure and score are written by tasks T1 and T2")
