#!/usr/bin/env python3
"""reg.py: the pre-registration of the RB check-downs research (BACKLOG.md plan row 11; owner, 2 Dec 2026: "Lot of
check downs for new qb's right? Higher floor maybe?"). Run once, before any score: python scripts/dev/rbcheck/reg.py
Report: reports/rb_checkdowns.md. Research only: nothing here is read by a build."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol as P  # noqa: E402

REG = ROOT / "reports" / "registry" / "rb_checkdowns.jsonl"
IDEA = "rb_checkdowns"
PRIMARY = "newqb4_xtgt_served"
# Fixed before any score; none of these is searched.
NEW_QB_MAX_PRIOR = 3      # D = 1 while the expected starter has at most 3 earlier games of 10+ passes for this team
NEW_QB_WINDOW = 16        # ... among the team's last 16 played games before the week
QB_ATT = 10.0             # a game counts for a QB at 10+ pass attempts (own_model.History.new_qb's bar)
FIRST_CAREER_MAX = 8      # "first career starts": under 8 career games of 10+ passes (any team) before the week
PASS_BACK_TSH = 0.10      # pass-catching back: Base expected target share (om_tsh_c) of 10%+ (a judgment cut)
MIN_FIT_ROWS = 200        # the slope stays 0 until 200 earlier graded D rows exist
D_DEF = (f"D (new-QB start, point-in-time): the team's expected starter as own_model reads him for that week (the "
         f"`starter` add_fields uses for om_newqb / _team_qb) has at most {NEW_QB_MAX_PRIOR} earlier games of "
         f"{QB_ATT:g}+ pass attempts for this team among the team's last {NEW_QB_WINDOW} played games before the week "
         f"(History.team_qbs, games before the week only): his starts 1-4. Check: D's start-1 rows against the stored "
         f"om_newqb column (a 6-game window, so not identical; the overlap is reported)")
SPECS = [
    ("gate_measure", False,
     "Steps 1-2, descriptive, run FIRST; they decide whether the primary is scored. " + D_DEF + ". "
     "G1: per new-QB spell, the RB group's share of team targets in the D games minus the same team's RB share in its 6 "
     "played games before start 1 (mean over spells, SE clustered by team-season). G2: mean (actual - served) on graded "
     f"RB D rows with om_tsh_c >= {PASS_BACK_TSH} (SE clustered by team-game), served = rainx.frame('RB') on arm HRB. "
     "GATE: the primary and the scored diagnostics run only if G1 > 0 with z >= 2 or G2 > 0 with z >= 2; otherwise "
     "they are recorded 'not run: gate' and the report says there is nothing there. Also reported, no gate: player "
     "target share and receiving points v his Base expected share, by start number 1..4, QB experience (first career: "
     f"under {FIRST_CAREER_MAX} career games of {QB_ATT:g}+ passes; veteran: the rest), role (om_lead; pass-catching "
     f"om_tsh_c >= {PASS_BACK_TSH}), the Base number's residual (champ), season by season, cells under 300 rows named thin"),
    (PRIMARY, True,
     "PRIMARY. A new-QB-start x expected-targets term on RB's served number, fitted walk-forward: candidate = "
     "max(served + b_t x D x om_xtgt_cq, 0); served unchanged where D = 0. " + D_DEF + ". b_t for target week t = the "
     "least-absolute-error slope of (actual - served) on om_xtgt_cq through the origin over graded RB D rows of weeks "
     f"strictly before t in 2021-26 (the weighted median of resid/xtgt, weights xtgt, xtgt > 0); b_t = 0 until "
     f"{MIN_FIT_ROWS} such rows exist; no clip, no other tuning (one slope for every QB and every back). Served = the "
     "Blend as served (dev/rainx/rainx.frame, mat and wf of scratch arm HRB, FIELDS_VERSION 20), control = served "
     "(scores exactly 0). Scored on identical graded rows 2021-26, paired, SE clustered by team-game (rainx.paired), "
     "protocol.verdict with season_check (2026 one season of six; a season blocks only below z -2); targeted rows = D "
     "rows. Led by pick-right on close pairs (rainx.pick_right: all close pairs and pairs holding a D row; "
     "pairwise.hit_rate on the top 24) and miss size (MAE); plus the floor: share of D rows scoring under 5 points, "
     "actual v share of numbers under 5, control v candidate. The sound path is open only if gate G1 passed (a "
     "measured target-share lift). Passing is a research finding: wiring it as a Base/Blend input is a separate, "
     "owner-approved job (FIELDS_VERSION bump, blend-train rebuild)"),
    ("newqb4_xtgt_firstcareer", False,
     f"The primary with D limited to first-career-start QBs (under {FIRST_CAREER_MAX} career games of {QB_ATT:g}+ passes); "
     f"slope fitted on those rows only, 0 until {MIN_FIT_ROWS // 2} rows"),
    ("newqb4_xtgt_veteran", False,
     f"The primary with D limited to veteran new starters ({FIRST_CAREER_MAX}+ career games); slope on those rows only, "
     f"0 until {MIN_FIT_ROWS // 2} rows"),
    ("newqb1_xtgt_matonly", False,
     "The primary with D = the stored om_newqb column alone (first start, 6-game window): a check that the result does "
     "not hang on rebuilding the starts 2-4 flag"),
    ("newqb4_flat_passback", False,
     f"A flat walk-forward offset in place of the slope: + median(actual - served) of earlier D rows with om_tsh_c >= "
     f"{PASS_BACK_TSH}, applied to D rows with om_tsh_c >= {PASS_BACK_TSH} only; 0 until {MIN_FIT_ROWS // 2} rows"),
    ("newqb4_xtgt_base", False,
     "The primary's term fitted on and added to the Base member alone (own_model's number, the frame's champ): does "
     "Base under-project there, and does the Blend already absorb it. Not a served number"),
    ("placebo_shift4", False,
     "Placebo: D moved to the same team's games 5-8 after start 1 (same season, no new spell); the same slope fit. "
     "A gain here of the primary's size means the primary is a general RB shift, not a new-QB effect"),
]


def main():
    R = P.Registry(REG)
    for v, primary, spec in SPECS:
        if R.entry(IDEA, v) is None:
            R.register(IDEA, v, spec, primary=primary)
    print(P.registry_table(REG))


if __name__ == "__main__":
    main()
