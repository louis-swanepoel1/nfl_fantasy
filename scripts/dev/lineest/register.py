"""Pre-registration for the live readers of the later-week line estimate (owner, 26 Dec 2026: "Test K/DEF/volume
(Recommended)"). One idea, one primary, in reports/registry/line_estimate_live.jsonl. Run once, BEFORE any scoring:
    python scripts/dev/lineest/register.py
Nothing here scores anything; the scorer records its results against these names (protocol.Registry.record)."""
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SCRIPTS))
import protocol as P  # noqa: E402

REG = P.REGISTRY_DIR / "line_estimate_live.jsonl"
IDEA, PRIMARY = "line_estimate_live", "nested_pick_into_live_readers"

SPEC = (
    "QUESTION. Does the nested-picked point-in-time line estimate of reports/future_next_week.md test B "
    "(scripts/dev/futurenext/lines.py; feed .cache/futurenext/lines_b.json.gz) make the board's own later-week "
    "numbers closer to the fantasy points scored, when it replaces today's estimate (model.Data.lines, "
    "scripts/model.py:226: each side's points scored and allowed over its last 8 games; (0, 44) under 2 games) for "
    "games with no posted line? "
    "FRAME. Rolling origin, seasons 2021-26, build weeks w0 = 3..15, target weeks w0+h, h = 2..5, to Week 17; every "
    "value made from facts before week w0's kickoff only; the line estimate of season Y uses the candidate and "
    "settings picked on line error in seasons before Y only (2016..Y-1), exactly as lines.py's nested pick stores "
    "them; no fantasy-point row chooses anything and no constant is tuned here. Week w0 and w0+1 are untouched "
    "(their lines are posted). Every variant on identical rows; actual = league-scoring fantasy points (the "
    "league's scoring_settings as the repo's offline harnesses read them). Six seasons weighted equally, 2026 one "
    "season among them. "
    "READERS, each scored and decided on its own. "
    "K: kdef.KickerModel.project (scripts/kdef.py:255, weeks from kdef.py:261) for the team's kicker as known at w0 "
    "(kdef.team_kickers); a row is graded when that kicker kicked for the same team in week w0+h. "
    "DEF: kdef.DefenseModel.project (scripts/kdef.py:335, weeks from kdef.py:344) for every team defence with a "
    "game in week w0+h. For K and DEF the matrix scale k of waivers.kdef_ros_live (scripts/waivers.py:2809) is the "
    "same on both sides; it is applied if the frame can make it point-in-time, else the model's own number is "
    "scored and the report says so. "
    "SKILL (RB, WR, TE): the later-week number today's method serves (model.Ctx.skill_ros_live, later_weeks.weekly, "
    "with the R1 lean as it is on main), re-made with team volume (model.TeamVolume.project, scripts/model.py:661, "
    "read by Ctx.skill_week at model.py:834) on the candidate line. Only rows whose served number reads the "
    "estimated line can change; the reader map (task 1) names them and the report gives their share of all served "
    "RB/WR/TE later-week rows. If fewer than 300 player-weeks change (derivation_protocol section 2), SKILL is "
    "reported as thin: no verdict and no wiring. "
    "CONTROL (scores exactly 0): each reader on today's estimate. CANDIDATE (the primary): the same reader, same "
    "code, with the nested pick in the estimate's place and nothing else changed. "
    "LOSSES, reported in this order: (1) miss size: MAE against actual points, weeks +2..+5, paired, clustered by "
    "team-game; (2) pick-right on close pairs (scripts/pairwise.py: same origin, position and target week, control "
    "values within 10%). Each pooled, season by season (2021..2026), by position (K, DEF, RB, WR, TE), by weeks "
    "ahead (2-3, 4-5), by build-week band (3-6, 7-12, 13-15) and for the startable subset (top 12 at K and DEF, top "
    "24 at RB/WR/TE, ranked on the control at the origin). "
    "RULE, per reader (K, DEF, SKILL) and reported for all together: a reader passes only if (a) protocol.verdict on "
    "loss 1 (per-season paired gains, subset = the startable rows, the sound statement below, protocol.py's defaults "
    "and season handling exactly as the file stands at this commit: protocol.season_check, a season counts against "
    "the change only below z -2, 2026 like any other; the project brief's wording is 'one season below z -2 is "
    "adopted with a guard; two block', and where protocol.verdict's output differs from that wording the report "
    "quotes both and protocol.verdict decides) adopts by some path, and (b) close pairs pooled z >= -1. The path, "
    "the expected realised gain and any season guard are reported. A reader that passes may be wired behind "
    "data/line_estimate_switch.json, OFF for every reader; no switch is turned on by this test. A reader that fails "
    "or is thin keeps today's estimate. "
    "SOUND: a team rating solved from results and posted lines known before the build is a real point-in-time "
    "estimate of an unposted game's line; it missed the closing line by 1.98 implied points against today's 2.60 on "
    "seasons its settings never saw.")

DIAG = {
    "closing_line_ceiling": "each reader on the real closing line of week w0+h (not point-in-time): the most a "
                            "perfect line estimate could be worth to that reader.",
    "neutral_line": "each reader on no line at all (spread 0, total 44): whether today's estimate helps the reader "
                    "in the first place.",
    "r_pts_only": "the ridge rating from scores alone, at its own nested settings.",
    "r_mkt_only": "the ridge rating from posted lines alone, at its own nested settings.",
    "r_mix_only": "the average of the two ratings in every season (no per-season pick of the candidate).",
    "qb_later_weeks": "QB later weeks (model.qb_ros through qb_proj's implied-points term, scripts/qb_proj.py:409) "
                      "on the nested pick: a live reader the owner's decision does not name; reported only, never "
                      "wired by this project. May be reported as not run if it does not fit the budget.",
    "skill_volume_number": "RB/WR/TE: the volume model's own later-week number (Ctx.skill_ros weeks x k) on the "
                           "nested pick, on every row, whether or not the board serves it: what team volume from "
                           "a better line is worth before today's method averages it away.",
    "kdef_unscaled": "K and DEF without the matrix scale k (the model's own number), if the primary is scored "
                     "with k; the other way round if it is scored without.",
}

if __name__ == "__main__":
    reg = P.Registry(REG)
    if reg.primary(IDEA):
        sys.exit(f"already registered: {REG}")
    reg.register(IDEA, PRIMARY, SPEC, primary=True)
    for v, s in DIAG.items():
        reg.register(IDEA, v, "DIAGNOSTIC, never adoptable. " + s, primary=False)
    print(P.registry_table(REG)[:400])
