"""QB and K chance of playing, recalibrated (follow-up to PR 128's play_calib, which serves RB/WR/TE only): what is
registered before any recalibration is scored. Research only.

    python scripts/dev/qbkcalib/reg.py                     # before any score
    python scripts/dev/qbkcalib/run.py <out folder> [--record]
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import protocol  # noqa: E402

REG = ROOT / "reports" / "registry" / "play_calib_qb_k.jsonl"

FRAME = ("Frame (scripts/dev/qbkcalib/frame.py): every QB and K matrix row 2021-26 with a Sleeper id (2026 to the "
         "last week with results, Week 15); served chance p = the packed p_play (QB: qb_avail's chance he takes a "
         "snap; K: KickerModel.p_active; both fitted on earlier weeks); y = played. Differences from PR 128's "
         "frame, fixed before any score: no sim_proj.json row filter (the file is gone); a kicker who did not kick "
         "while a teammate did is kept (dropping him selects on the outcome); a row whose weekly roster status is "
         "not ACT or INA, or who has no roster row at all in a week the roster file covers, is ruled out (p = 0), "
         "as Sleeper's status or free-agent listing does live. IN SCOPE: 0 < p < 1 and status not 'IR (off "
         "report)'. A QB or K needs no report line to be in scope: unlike RB/WR/TE his chance is a learned one "
         "without a line (nobody is served 100%). DEF has no chance (always 100%, always plays): not in scope. "
         "Level, point in time: active = he played one of his last two weeks; QB starter = active and top 12 QBs "
         "that week on points a game before it (`recent`). K rows carry no `recent` and no report line in the "
         "history, so K has no starter and no unlisted term. Seen before registering: the diagnosis only (served "
         "against played by line, level and served band; scripts/dev/qbkcalib/diagnose.py, and the same by "
         "season); no recalibration was scored. Walk-forward, nested: each (season, week) is served by a fit on "
         "that position's in-scope rows of every earlier (season, week), 300+ rows or the served chance is kept. "
         "Scores: Brier of the recalibrated chance minus Brier of p on in-scope rows (paired, clustered by "
         "team-game, 1,000 bootstrap draws), per position: pooled 2021-26, each season, 2026, and targeted rows "
         "(QB: starter-level; K: kicked his team's last game); calibration slope and intercept; reliability by "
         "band. Adoption, per position, on the sound path with Brier as the primary objective (the chance of "
         "playing is adopted on calibration, CLAUDE.md's stated exception): Brier gain pooled over 2 SE, 2026 and "
         "targeted z >= -1, 4 of the scored seasons won or tied; AND not harmful on points: absolute error of "
         "chance x v against points scored (0 if he sat), z >= -1 pooled, 2026 and targeted, with v on the "
         "median scale PR 128 found to be the sound measure: v = (QB: `recent`; K: the row's `model`, our kicker "
         "projection) x f, f = the median of scored / v over that position's earlier rows that played (100+ rows, "
         "else 1). Also reported, not a bar: the leg on v unscaled (PR 128's registered leg, shown there to reward "
         "any cut), and pick-right = the share of rows where [chance >= 0.5] matches played. ")

IDEAS = {
    "play_calib_qb_k": {
        "platt_level": (True,
            "PRIMARY. PR 128's form, one fit per position: logit(q) = b0 + b1 * logit(clip(p, 0.01, 0.99)) + "
            "b2 * active + b3 * starter + b4 * unlisted (no game status). QB: all five. K: b0, b1, b2 (the other "
            "two terms do not exist for a kicker). Unpenalised maximum likelihood (IRLS). Serves q in place of p "
            "for the player's OWN chance only (a QB's p_play_roles, which his receivers read, is unchanged)."),
        "platt_only": (False, "Diagnostic: b0 and b1 only, per position: what the level terms add."),
        "platt_pooled": (False, "Diagnostic: one fit on QB and K rows together (five terms + a K dummy)."),
    },
    "amendment_qb_k": {
        "points_level_median": (False,
            "AMENDMENT, a diagnostic registered AFTER the first scores (never adoptable on its own; the registered "
            "points leg stands as the bar). The registered v for a starter-level QB sits above his median: the "
            "level is picked on a high `recent`, so only 42.7% of unlisted starter-level QBs who played scored "
            "above it against 49.7% of all (regression to the mean), and any rise in a starter's chance loses "
            "absolute error whatever the truth; for a backup under 50% the median outcome is 0 and any rise loses "
            "too. Diagnostic: f fitted by position AND level (top level / the rest), walk-forward as before, and "
            "the same legs on that v."),
    },
    "plays_hurt_qb": {
        "measure": (True,
            "PRIMARY (a measurement first). Do QBs listed Questionable or Doubtful who play score under our number? "
            "Rows that played, v as above (median scale): the share scoring above v, listed against unlisted "
            "starters-level and all (team-game bootstrap z of the difference), and the factor c minimising "
            "|c x v - scored|. A discount is fitted and the pair judged on points (as PR 128) only if listed "
            "rows that played number 100+ AND the share above is lower than the unlisted share by 2 SE; otherwise "
            "no discount at QB. K has no listed rows in the history: not measurable, no discount."),
    },
    "cuts_on_recalibrated_qb_k": {
        "read": (True,
            "PRIMARY (a reading, no new constant unless it disagrees). On the recalibrated chance q, QB and K rows "
            "of players active in their last two weeks: (a) IN_DOUBT_P 0.95: unlisted rows flagged (q < 0.95) and "
            "how often they sat, against the unflagged; today on p beside it; (b) SLIGHT_MISS: PR 128's re-derived "
            "0.70 on the recalibrated scale reads as 'an unlisted player under it sits less often than the mildest "
            "listed class': the sit rate of unlisted QB/K rows by recalibrated miss band against Questionable QBs. "
            "The 0.95 and 0.70 cuts are kept for QB and K if (a) flagged unlisted rows sit clearly more than "
            "unflagged ones and (b) no unlisted band under 0.70 sits as often as Questionable QBs; a disagreement "
            "is reported for the owner, never switched."),
    },
}


def register():
    r = protocol.Registry(REG)
    for idea, vs in IDEAS.items():
        for variant, (primary, spec) in vs.items():
            if r.entry(idea, variant) is None:
                r.register(idea, variant, primary=primary, spec=FRAME + spec)
    return r


if __name__ == "__main__":
    register()
    print("registered", REG)
