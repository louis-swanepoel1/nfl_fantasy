"""RB first game: does a measured shift for the promoted starter's first game without a key back make the served
RB number better? The pre-registration, written by the project manager before any shift was estimated or scored.
Research only; standard library.

    python3 scripts/dev/rbfirst/reg.py        # appends to reports/registry/rb_first_game.jsonl (once; a re-run raises)

Lead: reports/research_mate_gap.md, diagnostic `rb`, cell "top-1 RB 1st": the Blend is under by a net +2.52 a row
(z +2.98, n 97, 2021-26); nothing from the 2nd game on (+0.14, n 27). That was a diagnostic outside its registration;
only its published table was read before this file was written (no per-season residual, no median, no shift).

Definitions (binding; where silent, scripts/dev/mategap/reg.py's docstring and measure.py hold).
  pack      reports/research_key_share/rows_r2.json.gz, unchanged.
  served    this week's Blend RB number per graded row, walk-forward: scripts/dev/stage6/cuts.py frame RB MAT WF OUT,
            its `ref` column (cuts.served at today's constants), store basecheap/.cache/blend/wf and mat; joined to
            the pack on (season, week, gsis) by scripts/dev/mategap/measure.py join. It is a median.
  all rows  every row of the RB frame (cuts_RB.npz; 7,967 rows, 2021 week 2 on), targeted or not.
  T         the targeted rows: RB group, seat top-1 (pack share_rank 1 by prior carry share, present, played, with
            own_model's number), event (largest known-out carry share s >= 0.40 = spikes.KEY_SHARE["RB"]), games
            since == 1 (mategap/lib.since_table: the largest-share known-out back was not listed known-out in the
            team's previous game that season), with a served number. Expected n 97. Known-out classes are the
            pack's before-kickoff ones (out_row, no_row, res_roster, out_report).
  B         the baseline rows: seat top-1 RB of no-sign team-weeks (s < 0.05), with a served number.
  r         actual - served.
  shift     for season Y, from seasons before Y only (2021 on; the frame has none earlier):
                d_Y = n / (n + K) x [ median(r on T, seasons < Y) - median(r on B, seasons < Y) ],   K = 20,
            n = the number of T rows in seasons < Y. The median because the served number is a median and the
            objective is MAE; net of B so the shift is the event's part, not the top-1 seat's. K is fixed here (about
            one season of T rows), never tuned. d is not clipped at 0. 2021 has no earlier season: d = 0, unchanged.
            The value 2021-26 gives is the one a wired switch would hold for 2027 (reported, not scored).
  served'   max(served + d_Y, 0) on the rows of T; every other row exactly as served.
  judged    (1) MAE against actual points on ALL RB rows and on T: identical rows, paired, SE clustered by team-game
            (season, week, team), per season 2021-26 at equal weight (mategap/lean.compare, pooled_subset); 2026 is
            one season among six. (2) pick-right on close pairs: pairs of RB rows within (season, week), close =
            |served gap| < 1.0 on the BEFORE number, both numbers ordering the pair (lean.pair_tally's `same`,
            close 1.0), before against after on the same pairs, all pairs and pairs holding a T row; bootstrap of
            weeks, 1,000, seed 20261225; by season.
  verdict   protocol.verdict(per_season = (1) on all RB rows, subset = T pooled, sound = SOUND, registry_entry = the
            primary's entry), protocol.season_check inside it (a single season blocks only below z -2). The control
            (d = 0) scores exactly 0 (asserted). Passing: wired behind a switch that stays OFF; the switch-on is the
            owner's call. Failing: nothing is wired.
  live      what a build knows before kickoff: the teammate's status (ruled out, not in doubt: spikes.key_mate_out's
            rule), his carry share over the team's last four games, whether he missed the team's previous game
            (the matrix's a_mate_out_csh / a_mate_out_new_csh), the board's top-1 back present. Task 1 reports how
            many T rows the matrix columns would also flag (a_mate_out_new_csh >= 0.40).
Not built: the first-game term as a Blend input (FIELDS_VERSION bump, training rebuild, owner's approval): scope only.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol as P  # noqa: E402

PATH = P.REGISTRY_DIR / "rb_first_game.jsonl"
MEASURE, SHIFT = "rb_first_game_measure", "rb_first_game_shift"
K = 20
SEED = 20261225
CLOSE = 1.0
SOUND = "a back promoted to lead when a 40%+ carry back goes out takes real carries his last four games have not shown"
PRIMARY = (SHIFT, "net_median_k20", "PRIMARY: served' = max(served + d_Y, 0) on T (RB, top-1 present by prior carry "
           "share, first game with a 40%+ carry back known out), every other row untouched; d_Y = n/(n+20) x "
           "[median(actual - served on T) - median(actual - served on no-sign top-1 RB rows)] over seasons before Y "
           "(2021 unchanged). Judged on MAE over all RB rows and over T, and pick-right on close pairs (|served gap| "
           "< 1.0), paired, clustered by team-game, by season; protocol.verdict with T as the subset. Definitions: "
           "scripts/dev/rbfirst/reg.py docstring.")
DIAG = (
    (MEASURE, "reproduce", "Task 1, no fitting: T rebuilt from the pack and the served frame: n per season, mean and "
     "median of actual - served on T and on B per season 2021-26, MAE on both, the published +2.52 net (z 2.98, n 97) "
     "reproduced; how many T rows the matrix's a_mate_out_new_csh >= 0.40 flags; T rows in a team's first game of a "
     "season."),
    (SHIFT, "control", "d = 0: must score exactly 0."),
    (SHIFT, "raw_median_k20", "Diagnostic: the primary without the baseline (d from T's median residual alone)."),
    (SHIFT, "net_mean_k20", "Diagnostic: the lead's own number: means in place of medians (net mean bias), K 20."),
    (SHIFT, "net_median_k0", "Diagnostic: the primary with no shrinkage (K 0)."),
    (SHIFT, "net_median_k50", "Diagnostic: the primary with K 50."),
    (SHIFT, "net_median_weeks", "Diagnostic: the primary's estimate from every earlier team-week (earlier weeks of "
     "the same season included; still point in time), K 20."),
    (SHIFT, "fixed_grid", "Diagnostic, in sample: one fixed shift every season, grid 0.5 to 4.0 by 0.5 (extended while "
     "the curve still rises, refined at 0.25 round the best): the pooled optimum with a team-game bootstrap "
     "interval and the plateau centre (derivation_protocol.md section 1). Cannot adopt."),
    (SHIFT, "placebo_standin_first", "Diagnostic: the primary's recipe on stand-in RB rows, first game (lead: net "
     "+0.47, z 0.7). Expect nothing."),
    (SHIFT, "placebo_top1_second", "Diagnostic: the primary's recipe on top-1 RB rows, second game or later (lead: "
     "+0.14). Expect nothing; thin."),
    (SHIFT, "wr_top1_first", "Diagnostic: the primary's recipe on WR top-1 rows, first game with a 20%+ target "
     "teammate known out, on the WR frame. Cannot adopt."),
    (SHIFT, "te_top1_first", "Diagnostic: the same on TE top-1 rows, on the TE frame. Cannot adopt."),
)


def main():
    reg = P.Registry(PATH)
    reg.register(*PRIMARY, primary=True)
    for idea, variant, spec in DIAG:
        reg.register(idea, variant, spec, primary=False)
    print(P.registry_table(PATH))


if __name__ == "__main__":
    main()
