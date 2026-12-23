"""Availability cuts (derivation protocol, reports/derivation_protocol.md; R6's rank-2 job): what is registered
before any score. Research only (numpy; never imported at runtime).

    python scripts/dev/availcuts/reg.py                                   # before any score
    python scripts/dev/availcuts/run.py --cache <.cache> --out <scratch> [--record]
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import protocol  # noqa: E402

REG = ROOT / "reports" / "registry" / "availability_cuts.jsonl"

FRAME = ("Frame A (NFL-wide, 2021-26): every QB/RB/WR/TE/K matrix row with a Sleeper id and a walk-forward board "
         "projection (sim_fit.attach on data/training/rows_*.json.gz and .cache/matrix_rows_2026_*.json): the served "
         "chance of playing p (features.PlayProbability fitted on the seasons before, final report; QB: qb_avail), "
         "status, practice line, played, points scored. Unlisted = no game status (status.category HEALTHY); listed "
         "= Questionable or Doubtful; p = 0 rows (ruled out) are out, never in doubt. Starter-level = top 12 QB/TE/K, "
         "24 RB, 36 WR that week on the projection. Frame B: this league's team-weeks 2023-26 (cached matchups: "
         "rosters; each roster's best lineup on p x projection with the season's roster_positions), today's two "
         "auto-subs a week for every season. Frame C: returns_fit's absence rows (.cache/ret_rows.json), the return "
         "curve fitted on the seasons before each test season (returns_fit.season_model), games j = 1..8 ahead. "
         "Today's value is the control (scores 0); differences are paired; SEs by bootstrap over team-games (A), "
         "team-weeks (B) or absence spells (C), 1,000 draws. Walk-forward: each season 2022-26 at the value the "
         "seasons before it pick (2021 seeds). Cells (300+ player-weeks, else thin and pooled): position, listed "
         "vs unlisted, weeks 1-6 / 7-12 / 13-17, starter-level vs the rest; a cell keeps its own value only when "
         "its optimum is over 2 SE of the difference from the pooled one. Sound path: pooled, 2026 and "
         "targeted-row z all >= -1 on the registered objective against today's value. ")

IDEAS = {
    "calibration": (
        "First measurement, no constant: served p against played, by band (0, (0,.25), [.25,.5), [.5,.75), "
        "[.75,.9), [.9,.925), [.925,.94), [.94,.95), [.95,.96), [.96,.98), [.98,1), 1) and by cell; z = (played "
        "rate - mean p) / SE clustered by team-game. Also how often a player's served p crosses 0.95 between "
        "seasons' tables for the same status x practice cell (the bar sits inside the unlisted full-practice mass)."),
    "in_doubt_p": (
        "status.IN_DOUBT_P (0.95): only an unlisted player is moved by it (any listing is in doubt already). The "
        "flag says 'he may sit: cover him'. It carries information only where the realised miss rate is above that "
        "of a player we serve as certain. PRIMARY (frame A, unlisted, 0 < p, non-QB; QB its own cell): r0 = the "
        "realised miss rate of rows served p = 1 (no line), same starter-level cell. Grid of bars x = 0.80, 0.85, "
        "0.88, 0.90, 0.92, 0.93, 0.94, 0.95, 0.96, 0.97, 0.98, 0.99, 1.00 and 'all' (p = 1 rows flagged too: past "
        "the edge). Objective J(x) = sum over flagged rows of (miss - r0): the misses a flag catches beyond what "
        "flagging a certain player at random would (each needless flag costs r0 misses' worth; a flagged band adds "
        "to J exactly when its miss rate is above r0). Derived = argmax J; bootstrap interval; walk-forward picks; "
        "plateau centre (bars within 1 SE of the best). Reported beside it, the decision objective (frame B): "
        "points won back a team-season by auto-subs when unlisted starters under x are eligible (listed always "
        "are), subs sound (unlisted, p >= 0.5), fit the starter's spot, one each, two a week, order by "
        "(1 - p) x the sub's expected points; and the flags a team-week. Targeted rows: unlisted rows whose flag "
        "differs between 0.95 and the derived bar."),
    "slight_miss": (
        "status.SLIGHT_MISS (0.10): an unlisted in-doubt starter whose served miss chance is under it gets the star "
        "only; at or over it the full treatment a listed starter gets (no-cover card, check-news line, first call "
        "on a sub). Reference rQ = the realised miss rate of the mildest listing that always gets that treatment: "
        "Questionable with a full final practice (frame A, same starter-level cell). PRIMARY: grid of cuts s on "
        "the served miss chance = 0.02, 0.04, 0.05, 0.06, 0.07, 0.08, 0.10, 0.12, 0.15, 0.20, 0.25, 0.30, 0.40 and "
        "'never' (no unlisted player gets the card: past the edge) and 0 (all do). Objective K(s) = sum over "
        "unlisted in-doubt rows with served miss >= s of (miss - rQ): the full treatment goes to an unlisted "
        "player exactly when he sits at least as often as the mildest listed one. Derived = argmax K; bootstrap; "
        "walk-forward; plateau centre. Decision objective (frame B) reported: points won back when slight-doubt "
        "starters are last in the order for a sub. Targeted rows: unlisted rows between 0.10 and the derived cut."),
    "sub_sound_p": (
        "status.SUB_SOUND_P (0.5) = waivers.PLAYS_P: 'our model says he plays'. Three readers, one cut: a sound "
        "sub (unlisted bench player), the Questionable line's best-add bar (a listed starter under it), DropCost's "
        "later weeks (his if-plays number at the cut or more, else a hole). All are the rule 'count him as playing "
        "iff p >= b'. PRIMARY (frame A, 0 < p < 1): absolute error of v x [p >= b] against the points scored (v = "
        "the board's if-plays projection), grid b = 0.10 to 0.90 by 0.10 plus 0.05 and 0.95, refined by 0.05 "
        "round the optimum; with pick-right (played == [p >= b]). Derived = argmin; bootstrap; walk-forward; "
        "plateau centre. Cells as the frame says (listed vs unlisted is the cell that matters: the sub rule reads "
        "unlisted, the line reads listed). Decision objective (frame B): for every skill and QB starter spot of "
        "every team-week, the sub chosen at bar b (best p x v among bench players who fit, are unlisted and have "
        "p >= b) and the points he scored, a team-season. Targeted rows: rows with p between 0.5 and the derived cut."),
    "p_back_available": (
        "coming.P_BACK_AVAILABLE (0.5): a later week whose chance he is back by it is under the cut names him in "
        "doubt and (start_sit) not started. The same rule on the return curve: 'available iff p_back >= b'. "
        "PRIMARY (frame C, every absence row and game j = 1..8 with a known outcome): pick-right of [p_back >= b] "
        "against back-by-game-j (the 0/1 absolute error), grid b = 0.10 to 0.90 by 0.10 plus 0.05, 0.95, refined "
        "by 0.05; Brier reliability by band beside it (is 50% 50%?). Derived = argmax; bootstrap over spells; "
        "walk-forward; plateau centre. Cells: status (Out, Doubtful, IR), position, j = 1, 2-3, 4+, no game "
        "missed vs 1+. No points in this frame (the rows carry no projection): pick-right is the objective, and "
        "the board's count of weeks that change is logging. Targeted rows: rows with p_back between 0.5 and the "
        "derived cut."),
}


def register():
    r = protocol.Registry(REG)
    for idea, spec in IDEAS.items():
        if r.primary(idea) is None:
            r.register(idea, "derive", primary=True, spec="PRIMARY. " + FRAME + spec)
    return r


if __name__ == "__main__":
    register()
    print("registered", REG)
