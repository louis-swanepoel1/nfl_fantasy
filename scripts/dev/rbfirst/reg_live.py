"""RB first game, round 2: the registered shift scored on the rows the WIRED LIVE RULE would pick. The
pre-registration, written by the project manager before any live-rule row was built or scored. Research only;
standard library. The round-1 primary (rb_first_game_shift / net_median_k20) stays exactly as it was.

    python3 scripts/dev/rbfirst/reg_live.py   # appends to reports/registry/rb_first_game.jsonl (once; a re-run raises)

Why: round 1 scored the pack's definition of the event. The wired rule (model.rb_first_inputs -> model.rb_first_team,
derived_rbfirst.applies) is a third definition; the pack's and the matrix's agree on 58 of 97 rows. The switch-on
cannot be judged until the recipe is scored on the rows the live rule itself picks (chief of staff, round 2).
Read before this file was written: round 1's report and registry, the live rule's code, the column names and status
vocabularies of .cache/roster_weekly_2024.csv and .cache/injuries_2024.csv. No live-rule row, count or residual.

Definitions (binding; where silent, reg.py's docstring holds, then mategap/reg.py's).
  universe  every regular-season team-week (season 2021-26, week w, team) with a game that week and an earlier game
            that season (the live rule skips a team with no previous game).
  d         model.Data(s, w, ...) from research_teammate_doubt.universe().inputs(s, w), as keyshare/rows.py _week2.
  shares    spikes.team_shares(d, team, w): carry share over the team's last four games before w (the live call).
  played    gsis with a stat line in the team's previous game that season: d.by_team_week[(team, prev)] (the live read).
  roster    the rows of .cache/roster_weekly_{s}.csv for (week w, team), REG: stands in for Sleeper's team and status.
  back      a gsis whose roster row has position == "RB"; a gsis with a carry share and no row on this team's week-w
            roster is a back when his stat lines say RB.
  out       a back with an entry in `shares` who is any of (what a build before kickoff reads; never a result):
              report   his game status on the week's injury report for this team (.cache/injuries_{s}.csv
                       report_status) is expected out by the one status rule, status.expected_out (Out, Doubtful);
                       Questionable, "Note" and blank are not out. Hurt-pending does not exist at the last build
                       before kickoff (the report has ruled).
              reserve  his roster status is RES (Sleeper shows IR, PUP, NFI or suspended: ruled out by the one rule);
              gone     he has no row on this team's week-w roster, or his row's status is CUT, RET, TRD or TRC
                       (traded or released: spikes.mates_out's live `gone`).
            Never read: INA (game-day inactives; a regular build does not know them), snaps, this week's stat lines.
            Any other roster status (ACT, INA, DEV, EXE, unknown) is present.
  present   the backs on the roster who are not out (practice squad included, as Sleeper's team is).
  pick      model.rb_first_team(present, out, carry shares, played) called as the live build calls it (gsis as the id),
            then derived_rbfirst.applies("RB", top1, new): the present back with the largest prior carry share
            (above 0, a tie names nobody) when the largest-share back out holds 40%+ and played the previous game.
            At most one pick a team-week. The function is imported, never re-written.
  T_live    the picks with a row in the RB served frame (cuts_RB.npz, joined on season, week, gsis; the frame row's
            team must be the pick's team). `sat`: a pick with no stat line for his team that week (actual 0, no
            snaps). `unserved`: a pick who played with no frame row. Both counted by season; neither is in T_live.
  B         round 1's baseline rows (reg.py: top-1 RB of no-sign team-weeks, served) less any row in T_live.
  shift     d_Y = n/(n+20) x [median(actual - served on T_live, seasons < Y) - median(actual - served on B,
            seasons < Y)], n = T_live rows in seasons < Y; 2021 d = 0; served' = max(served + d_Y, 0) on T_live,
            every other row exactly as served. K 20 fixed, not tuned (reg.py's recipe, the row set alone changed).
  judged    exactly as round 1 (reg.py `judged`): (1) MAE on ALL RB frame rows (7,967) and on T_live, paired, SE
            clustered by team-game, per season 2021-26 at equal weight, 2026 one season among six; (2) pick-right on
            close pairs (|served gap| < 1.0 on the before number), all pairs and pairs holding a T_live row, bootstrap
            of weeks, 1,000, seed 20261225; by season.
  verdict   protocol.verdict(per_season = (1) on all RB rows, subset = T_live pooled, sound = reg.SOUND,
            registry_entry = this primary's entry), protocol.season_check inside it. The control scores exactly 0.
  reading   stated before the result: if the verdict does not adopt, or the pooled all-RB MAE z is under 1, the
            report says plainly that the live rule has no measurable gain. Either way the switch stays OFF and the
            wiring stays (no deletion); a pass leaves the switch-on to the owner.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol as P  # noqa: E402

PATH = P.REGISTRY_DIR / "rb_first_game.jsonl"
LIVE, LIVE_MEASURE = "rb_first_game_live", "rb_first_game_live_measure"
K, SEED, CLOSE = 20, 20261225, 1.0
GONE_STATUS = ("CUT", "RET", "TRD", "TRC")
RESERVE_STATUS = ("RES",)
PRIMARY = (LIVE, "live_net_median_k20", "PRIMARY (round 2): round 1's recipe on the rows the wired live rule picks. "
           "T_live = model.rb_first_team + derived_rbfirst.applies applied point in time to every 2021-26 team-week "
           "(out = injury-report game status expected out, reserve list, or traded/released; carry shares "
           "spikes.team_shares over the last four games; played = the previous team game's stat lines; top-1 "
           "present), picks with a served frame row. served' = max(served + d_Y, 0) on T_live, every other row "
           "untouched; d_Y = n/(n+20) x [median(actual - served on T_live) - median(actual - served on B)] over "
           "seasons before Y (2021 unchanged). Judged on MAE over all RB rows and over T_live, and pick-right on "
           "close pairs (|served gap| < 1.0), paired, clustered by team-game, by season; protocol.verdict with T_live "
           "as the subset, protocol.season_check. Definitions: scripts/dev/rbfirst/reg_live.py docstring.")
DIAG = (
    (LIVE_MEASURE, "rows", "No fitting, no residual: picks per season 2021-26 (T_live, sat, unserved), by out source "
     "(report, reserve, gone), and the overlap with round 1's 97 pack rows both ways (live picks also in the pack's "
     "T; pack T rows the live rule picks; each side's misses by reason)."),
    (LIVE, "control", "d = 0 on T_live: must score exactly 0."),
    (LIVE, "report_only", "Diagnostic: the literal reading: out = the injury report's game status or gone only (no "
     "reserve list); same recipe on that row set."),
    (LIVE, "pack_d_on_live_rows", "Diagnostic: what is wired: round 1's d_Y (estimated on the pack's T: 0, 0.984, "
     "1.24, 1.0868, 1.4805, 1.52) applied to T_live."),
    (LIVE, "wired_shift_fixed", "Diagnostic, in sample: derived_rbfirst.SHIFT (1.5888) on T_live every season, 2021 "
     "included. Cannot adopt."),
    (LIVE, "split_overlap", "Diagnostic: the primary's result (same d_Y) on T_live rows also in the pack's T against "
     "T_live rows that are not; and round 1's pack T rows the live rule does not pick (bias before, n; no shift "
     "is applied to them live)."),
    (LIVE, "with_sat", "Diagnostic: the primary with the sat picks added as rows (actual 0; before = the served number "
     "where one exists, else the loss is |d_Y| exactly): count by season, the loss on them, and the all-rows and "
     "targeted MAE gain with them in. Cannot adopt."),
)


def main():
    reg = P.Registry(PATH)
    reg.register(*PRIMARY, primary=True)
    for idea, variant, spec in DIAG:
        reg.register(idea, variant, spec, primary=False)
    print(P.registry_table(PATH)[-1500:])


if __name__ == "__main__":
    main()
