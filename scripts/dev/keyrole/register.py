#!/usr/bin/env python3
"""Key-role constants (job 5 of 'every number derived'): the pre-registration, written before any row is scored.

    python3 scripts/dev/keyrole/register.py        # appends to reports/registry/key_role_20261228.jsonl (once)

One idea per constant (primary variant `nested_pick`), one joint idea per group and one for the whole switch.
Workers add diagnostics with primary=False only; they never register a second primary. Standard library.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol  # noqa: E402

REG = ROOT / "reports" / "registry" / "key_role_20261228.jsonl"

RULE = (
    "PRIMARY (one per constant; research only, nothing live changes). VALUE: the nested walk-forward pick. A grid of "
    "at least 7 values that contains today's value is written to scripts/dev/keyrole/grid_<group>.json and committed "
    "before the first score; an edge pick extends the grid by the same step until the curve falls, then a half-step "
    "refine (reports/derivation_protocol.md s3), each extension logged. Each test season Y in 2021-26 is scored at the "
    "grid value with the best pooled objective on protocol.selection_seasons(Y) (seasons equal; ties to the value "
    "nearer today's); the value proposed for 2027 is the pick on 2021-26. A per-position constant is walked per "
    "position on that position's rows and judged per position. Today's value is the control and scores exactly 0. "
    "OBJECTIVE, fixed by what the constant decides (the worker commits a family note per constant, rows and counts "
    "only, before scoring): F1 a served-number input: miss size = MAE of the number against actual league fantasy "
    "points on identical graded rows at the positions it touches, paired differences, SE clustered by team-game; the "
    "number is the Base model's (own_model refitted each week on earlier weeks, rolling origin) because no Blend store "
    "is rebuilt here, and a value that moves a Blend input is flagged 'needs a Blend rebuild'. Beside it, pick-right "
    "(scripts/pairwise.py) on the control's top 24 RB / 36 WR / 12 TE of each week, close pairs = both numbers within "
    "3 points. F2 a display trigger (spikes, go_for_it, rule 2's flag): excess hits per candidate row, flag x (hit - "
    "the position's base hit rate on earlier seasons), hit as the module's own published hit rate defines it, paired "
    "against today's cut on the same candidate rows, SE clustered by team-game; hit rate, lift and flagged count "
    "reported per season; under 300 flagged rows 2021-26 is thin and gets no value. F3 a chance: Brier score (and log "
    "loss) on the events it prices. F4 a field no served model reads: scored as an added Base input (the r4run proxy) "
    "and reported, but it can only end MOOT or MEASURED-STANDS, never in the switch. PASS: protocol.verdict with "
    "protocol.season_check on 2021-26, seasons equal, 2026 one season among them (2-SE and small-win need two thirds "
    "of seasons won or tied; sound path pooled and targeted-row z >= -1; one season below z -2 passes with a season "
    "guard named, two block), targeted rows = rows whose number moves 0.05+ points (F1) or whose flag changes (F2), "
    "AND for F1 the pooled close-pair pick-right change z >= -1. Lead every result with close-pair pick-right and "
    "miss size, pooled and season by season. WINDOW: the adoption seasons are protocol.seasons_for(pos, wide=True), "
    "which is 2021-26 at RB, WR and TE (owner, 26 Dec 2026: 'QB, K, DEF only (Recommended)'); rows from 2013-2020 "
    "where inputs exist are a registered diagnostic, pooled gain and SE only, never in the verdict. SEEDS: these arms "
    "refit no trees or boosted models (deterministic); any arm that does is registered refits=True, 3 seeds "
    "(protocol.DEFAULT_SEEDS), merged with protocol.seed_merge, a season blocking only below z -2 on every seed. "
    "OUTCOME: passes and differs from today's -> the 2027 pick goes in scripts/derived_keyrole.py DERIVED (ON=False); "
    "the pick equals today's, or fails -> MEASURED-STANDS with the curve as evidence; the decision cannot be replayed "
    "-> NEEDS-LOGGING with the logging named. Every variant run is recorded."
)

CONSTANTS = {   # group -> [(idea suffix, what is walked)]
    "A": [
        ("spikes.SNAP_STEP", "today 0.15: the snap-share step that raises the 'snap' reason (F2)"),
        ("spikes.SHARE_STEP", "today WR/TE 0.07, RB 0.12: the usage step behind the 'usage' reason, per position (F2)"),
        ("spikes.TREND_MIN", "today 1000 Sleeper adds in 24 hours (F2; trending adds are dated only in the ledger's "
                             "signals files, so expect NEEDS-LOGGING unless enough dated weeks exist)"),
        ("returns.LEAD", "today RB 0.30, WR 0.15, TE 0.12: the absent player's share that makes him a lead, per position"),
        ("returns.INFLATED", "today RB 0.10, WR 0.05, TE 0.05: the fill-in's share gain that counts as inflated, per position"),
        ("returns.WINDOW", "today 4 games before, with and during the absence"),
        ("own_model.KAL_RATIOS", "today (0.02, 0.05, 0.15): walked as the one ratio behind om_b_kal (b_kal0.02); the "
                                 "other two ratios are F4 unless something served reads them"),
        ("own_model.KAL_SEASON", "today 4.0 games of process variance added by an off-season"),
        ("own_model.OBS_VAR", "today RB 45, WR 45, TE 25, per position"),
        ("own_model.TREND.usage", "today RB 0.15, WR 0.07, TE 0.07, per position"),
        ("own_model.TREND.pass_rate", "today 0.05: the pass-rate shift behind om_t_pass_rate"),
        ("own_model.TREND.form", "today 0.30 x his usual points (floor 3.0) behind om_t_form_hot"),
    ],
    "B": [
        ("model.SHARE_WEIGHTS.length", "today 4 games (4-3-2-1): the window length n with linear weights n..1"),
        ("model.SHARE_WEIGHTS.shape", "today 4-3-2-1: at the chosen length's control (4), geometric weights "
                                      "(1, r, r^2, r^3), r from 0.4 to 1.0, today's linear weights the control"),
        ("model.HEALTHY_FLOOR", "today 0.20 snap share for a healthy game"),
        ("model.HEALTHY_REL", "today 0.60 of his usual share for a healthy game"),
        ("model.PREV_SEASON_FACTOR", "today 0.5: weight of last season's games filling a thin window"),
        ("model.TEAM_WINDOW", "today 5 games of team and matchup context"),
        ("matrix.ALLOWED_WINDOW", "today 5: each defence's last five games behind 'opponent allowed'"),
        ("matrix.ALLOWED_K", "today 3.0 games of league-average evidence the ratio is shrunk with"),
        ("rule1.MATCHUP_CAP", "today +-10%: the cap on rule 1's matchup nudge, wherever the code applies it (if no "
                              "code applies a cap, MOOT with the grep as evidence)"),
    ],
    "C": [
        ("model.NOISE_WEIGHT", "today 0.5: a noisy game's weight in the role window"),
        ("model.BIG_PASS_GAME", "today 45 pass attempts"),
        ("model.RB_CORE_SHARE", "today 0.30: a back whose absence can inflate another's carries"),
        ("model.RANK_RATIO", "today 0.9: the absent teammate's usual share against the player's"),
        ("model.RB_INFLATED_JUMP", "today 0.10 carry share over his usual"),
        ("model.CORE_MIN_GAMES", "today 3 games with the team"),
        ("model.BIG_FAVOURITE", "today 7.0 points: rule 2's flag on a third WR or second TE (F2 unless a number reads it)"),
        ("own_model.USAGE_HL", "today RB 6, TE 6 games, per position"),
        ("own_model.LEVEL_PPO_PRIOR", "today RB 0.8, WR 1.7, TE 1.5 points per opportunity, per position"),
        ("own_model.LEVEL_TOP", "today RB 11.9, WR 11.2, TE 8.3 (P80 of om_shr), per position"),
        ("own_model.BRK_K", "today 60 carries of the league rate (comment says tested, not an input: expect F4)"),
    ],
}

JOINT = (
    "PRIMARY, group {g}. The F1 constants of group {g} whose own primary passed with a value different from today's, "
    "switched together, each at its own nested pick for each test season, scored on the Base rows exactly as the "
    "per-constant rule (miss size and close-pair pick-right first, protocol.verdict + season_check 2021-26, "
    "targeted rows = rows any of them moves 0.05+ points, pick-right z >= -1). Passes -> that set goes in "
    "scripts/derived_keyrole.py DERIVED. Fails -> only the one constant of the set with the highest own pooled z "
    "goes in (it passed its own primary); the others are reported as 'passed alone, not together'. Leave-one-out "
    "runs are diagnostics. An empty or one-member set needs no joint run: record 'not run' with the reason."
)
ALL = (
    "PRIMARY, the whole switch. Every value in scripts/derived_keyrole.py DERIVED that moves a served number (after "
    "the three group joints), switched on together, scored on the Base rows as the per-constant rule. Run once by the "
    "last task. Passes -> the switch is proposable to the owner as one. Fails -> the switch still ships OFF and the "
    "report says the set did not pass together and names the group to leave out (leave-one-group-out diagnostics)."
)


def main() -> int:
    reg = protocol.Registry(REG)
    if reg.entries():
        print("already registered:", len(reg.entries()), "entries")
        return 0
    for g, rows in CONSTANTS.items():
        for name, what in rows:
            reg.register(f"key_role.{name}", "nested_pick", f"Group {g}. {name}: {what}. {RULE}", primary=True)
            reg.register(f"key_role.{name}", "pooled_with_2013_20",
                         "DIAGNOSTIC, never adoptable: the same paired score with 2013-2020 rows added where inputs "
                         "exist, pooled gain and SE only.", primary=False)
        reg.register(f"key_role.joint_{g}", "joint_nested_served", JOINT.format(g=g), primary=True)
    reg.register("key_role.joint_all", "all_groups_served", ALL, primary=True)
    print("registered", len(reg.entries()), "entries ->", REG)
    return 0


if __name__ == "__main__":
    sys.exit(main())
