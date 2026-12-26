#!/usr/bin/env python3
"""register.py: the starter-bias round's pre-registration (project manager, 26 Dec 2026), written before any score.
Registry: reports/registry/starter_bias_20261226.jsonl. Run once; a second run raises (protocol.Registry)."""
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SCRIPTS))
import protocol as P  # noqa: E402

REG = SCRIPTS.parent / "reports" / "registry" / "starter_bias_20261226.jsonl"
IDEA = "starter_bias"
PRIMARY = "wr_tden_cap_served_seedmean"
FRAME = ("Frame: rolling origin 2021-26, graded rows, today's served number (FIELDS_VERSION 21: the Blend's "
         "walk-forward series for RB/WR/TE with the recipe, the rank member where served, the walk-forward median "
         "shift and today's leans; own_model for QB). Starters = each week's top N by the served number among "
         "players who played. z clustered by team-game; seasons equal; 2026 is one season.")
SPECS = [
    (PRIMARY, True,
     "THE ONE PRIMARY. WR target-share denominator capped at what the team throws: in own_model's role shares, "
     "for WR rows only, tden_eff = min(tden, T), where tden is today's participation-weighted denominator (he "
     "counted fully) and T is his team's actual targets per game over its last PART_N(WR) played games this "
     "season strictly before the week (History.team_week; no cap with fewer than 3 such games). Everything "
     "derived from the share follows (om_tsh, om_xtgt and their _c/_q/_cq forms); RB and TE inputs untouched. "
     "Scored on the served WR number: each row's absolute error averaged over tree seeds 1 and 2 within an arm, "
     "ON minus OFF (OFF = today's version-21 arms), identical graded WR rows 2021-26, paired SEs clustered by "
     "team-game, protocol.verdict with protocol.season_check; subset = rows whose expected volume moved 0.05+ "
     "(scripts/dev/wrcarry/score.py's rule). Sound statement: per-game usage summed over a roster adds to more "
     "than the team throws, so each share reads low; an arithmetic fact about the input. No tuned constant, so "
     "no nested walk. GATE, fixed now: the primary is built and scored only if diagnostic diag_denominator "
     "passes (z >= +1.5); otherwise it is recorded 'not run (gate)' and nothing is adopted this round. Adopt "
     "rule: protocol.verdict returns a path, seed 1 alone and seed 2 alone both z >= -1, served_te_rb_untouched "
     "passes; pick-right on close pairs is reported beside it and a fall of 2+ SE pooled blocks. " + FRAME),
    ("gate_starters_remeasure", False,
     "Control only. Do starters still score above the served number? Above-rate (z v 50%), median miss, mean "
     "miss and MAE for QB top 12/24, RB top 12/24/36, WR top 12/24/36, TE top 12/24, pooled then by season. "
     "'A gap remains' = pooled above-rate z >= +2.0 in WR top 24 or WR top 36 (the cell that read z 2.6), or in "
     "any other listed cell at z >= +2.6 (ten cells). " + FRAME),
    ("mean_vs_median", False,
     "Control only. The same cells against a walk-forward mean (the unshifted number plus the mean miss of "
     "earlier rows, leaned alike): is the tilt in the median or the mean; slope of scored on served."),
    ("diag_denominator", False,
     "Control only, point-in-time. Per team-week, lag4 = (targets actually drawn by the team's rows who played) "
     "/ (their Base expected targets, om_xtgt_cq, RB om_xtgt_cq, TE om_xtgt_q) - 1, summed over the team's "
     "previous 4 graded weeks strictly before the row's week. Among graded WR rows served 5+ points: above-rate "
     "where lag4 >= +10% minus where lag4 <= 0. PASS = that difference at z >= +1.5 pooled. Also reported: the "
     "share of WR rows in each band, the mean lag4 by season, median miss and MAE per band."),
    ("diag_rank_member", False,
     "Control only. WR, RB, TE starters: above-rate, median miss and MAE where the rank member is served v "
     "where the rank-free recipe is; and by tercile of (rank member - rank-free recipe)."),
    ("diag_recency", False,
     "Control only. WR starters whose last-4 target share is 6+ points above the share input (om_tsh_c) v the "
     "rest: above-rate, median miss, MAE (the 16 Dec 'input lags' group, then z +1.1)."),
    ("diag_return_points", False,
     "Control only. WR starters with return points in the Base input (om_ret > 0) v without: above-rate, median "
     "miss, MAE; the same for RB."),
    ("base_only_wr_tden_cap", False,
     "The cap scored on the Base model alone (own_model's WR number, rolling origin, the same rows): a screen "
     "before the Blend arms; never adoptable."),
    ("served_seed1", False, "The primary's comparison on tree seed 1 alone."),
    ("served_seed2", False, "The primary's comparison on tree seed 2 alone."),
    ("served_noise_s1_s2", False, "OFF seed 1 v OFF seed 2, no change: the seed noise for scale."),
    ("served_changed_rows", False, "The primary's subset (expected volume moved 0.05+), per seed and seed mean."),
    ("served_te_rb_untouched", False, "TE and RB Blend inputs identical in both arms (check)."),
    ("top_rows", False, "The primary on the control's top 12/24/36 WR a week: MAE change, above-rate, median miss."),
    ("close_pairs_by_season", False,
     "Pick-right (scripts/pairwise.py): pairs within 3 points among the control's top 36 WR a week, and all "
     "pairs, OFF -> ON, pooled and by season, SE by a bootstrap over weeks."),
]


def main():
    reg = P.Registry(REG)
    for name, primary, spec in SPECS:
        reg.register(IDEA, name, spec, primary=primary)
    print(P.registry_table(REG))


if __name__ == "__main__":
    main()
