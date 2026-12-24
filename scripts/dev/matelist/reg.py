"""Teammate-out list: how often does a surfaced stand-in beat our served number? The pre-registration, written by
the project manager before any beat rate was computed (only row counts were looked at). Display constants only:
nothing is fitted, no number on the board moves, no switch. Standard library.

    python3 scripts/dev/matelist/reg.py      # appends to reports/registry/mate_out_list.jsonl (once; a re-run raises)

Owner, 24 Dec 2026 (option card): the Waivers key_mate_out list becomes "folded, WR/TE first, worded as likely to
beat his number, never 'start'". Evidence: reports/research_key_share.md round 2, reports/research_mate_gap.md.

Definitions (binding; where silent, scripts/dev/mategap/reg.py's docstring holds).
  rows      the mate-gap join (scripts/dev/mategap/measure.py join: reports/research_key_share/rows_r2.json.gz
            joined to the walk-forward served numbers), seasons 2021-26, seat = stand-in, served number present.
            Rows without a served number are left out and counted.
  event     a team-week with a known-out teammate at today's cuts: s >= spikes.KEY_SHARE (0.20 of targets for
            the WR/TE group, 0.40 of carries for RB), exactly measure.py's cls == "event".
  surfaced  per event (season, week, team, group), the spikes.KEY_PER_MATE (3) stand-ins with the highest SERVED
            number (ties: higher prior share, then gsis). This is what spikes.rank does live (best this_week first).
  beat      actual fantasy points > served number, strictly. Rate = beats / rows.
  cells     group (REC = WR+TE together, RB) x since (1st game without him; 2nd+ = the join's 2nd and 3rd+
            buckets together): 4 cells. Pooled 2021-26 over rows, and each season with its n.
  SE        bootstrap of team-games (season, week, team), 1,000 resamples, seed 20261224; z = (rate - 0.5) / SE.
  constant  each cell's pooled rate, rounded to a whole percent, with n. A cell under 40 rows takes its group's
            all-games rate (said in the data and the report); a group under 40 rows in all has no rate and its
            line names no percentage.
  wording   decided per GROUP on the group's all-games pooled rate, before looking: "likely to beat" may be said
            of a group only when that rate is above 50% with z >= 2 and no season is below 50% at z < -2.
            Otherwise nothing on the board or page says "likely" for that group; its line states the measured
            rate plainly ("beats our number N% of the time"), whatever N is, under 50% included.
            Never "start", never "if he plays".
  also      reported for every cell, never a constant: mean and median of (actual - served); the same rate for
            no-sign stand-ins (cls == "nosign") of the group, surfaced the same way, and the difference with its
            bootstrap z. A mean above 0 with a rate at or under 50% is a skew result and is said so.
  judged    this is a measured display rate, not a model change: protocol.verdict does not apply and nothing is
            adopted on it. Miss size (MAE of the served number on the surfaced rows against no-sign rows) and
            pick-right on close pairs are quoted from reports/research_mate_gap.md, unchanged by this job.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol as P  # noqa: E402

PATH = P.REGISTRY_DIR / "mate_out_list.jsonl"
IDEA = "mate_out_beat_rate"
PRIMARY = (IDEA, "served_top3", "PRIMARY: share of surfaced stand-ins (top 3 by served number per key-teammate-out "
           "event, s >= 0.20 REC / 0.40 RB) whose actual points beat the served number, by group (REC, RB) x since "
           "(1st, 2nd+), pooled 2021-26 and by season with n; team-game bootstrap SE; the constants and the "
           "'likely' wording rule as scripts/dev/matelist/reg.py's docstring states them.")
DIAG = (
    (IDEA, "own_top3", "Diagnostic: the same rate on the pack's own top-3 rows (ranked by own_model's number, the "
     "join's top3 flag), against the served number."),
    (IDEA, "all_standins", "Diagnostic: the same rate on every eligible stand-in of the event, not only the top 3."),
    (IDEA, "by_position", "Diagnostic: the primary's rows split WR and TE (REC group), same cells."),
    (IDEA, "since_3", "Diagnostic: the primary with since as 1st, 2nd, 3rd+ (the join's buckets, unmerged)."),
    (IDEA, "nosign", "Diagnostic: the beat rate of no-sign stand-ins surfaced the same way (top 3 by served number "
     "per no-sign team-week), by group and season, and event minus no-sign with its bootstrap z."),
    (IDEA, "margin", "Diagnostic: mean and median of actual - served on the primary's rows, each cell."),
    (IDEA, "loso", "Diagnostic: each cell's rate with one season left out in turn (range of the six)."),
)


def main():
    reg = P.Registry(PATH)
    reg.register(*PRIMARY, primary=True)
    for idea, variant, spec in DIAG:
        reg.register(idea, variant, spec, primary=False)
    print(P.registry_table(PATH))


if __name__ == "__main__":
    main()
