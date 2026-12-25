"""Key-teammate cuts, ROUND 2 (constants inventory row 25a: spikes.KEY_SHARE, spikes.MATE_SHARE): the second
pre-registration, written by the project manager before the round-2 rows were built or scored. Research only;
standard library. Round 1's registrations and results (ideas key_share_cut, mate_share_cut) stay in the registry
untouched; round 2 has its own ideas, key_share_cut_r2 and mate_share_cut_r2, one primary each.

    python3 scripts/dev/keyshare/reg2.py       # appends to reports/registry/key_share.jsonl (once; a re-run raises)

Why a second round (chief of staff review of 838412b6): round 1's summed objective rewarded volume, its absence rule
missed reserve-list players with a clean matrix row (450 of 910 did-not-play absences at share 0.10+), and its
free-agent stand-in (below the team's top 2) never counted the second back.

Round-2 definitions (binding; where silent, reg.py's docstring holds). All point in time: only what was known
before the week's kickoff.
  seasons   as round 1: events 2020-26, scored 2021-26 (protocol.ADOPT_SEASONS), 2020 warm-up; weeks T.weeks(s).
  share     as round 1: spikes.team_shares over the team's last four games (targets WR/TE, carries RB).
  groups    RB (carries; KEY_SHARE["RB"], MATE_SHARE["RB"]); REC = WR and TE together (targets; the WR/TE value).
  absent    a same-team, same-group player with prior share >= 0.05 who did not play the week AND was known out:
            (a) round 1's rule (matrix row status is status.expected_out, or no row on this team), OR
            (b) his nflverse weekly-roster status for that season, week and team is RES (reserve lists: IR, PUP,
                NFI, suspended; .cache/roster_weekly_{s}.csv, REG rows), OR
            (c) the injury report's game status for that season, week and team (.cache/injuries_{s}.csv,
                report_status) is status.expected_out (Out, Doubtful),
            whatever his matrix row says. Class names: out_row, no_row (round 1), res_roster, out_report (new; a
            player in (a) keeps his round-1 class). NOT absences: weekly-roster INA (a gameday inactive, known 90
            minutes before kickoff at best), DEV, CUT, ACT with a clean row. "Any did-not-play" (s_any) stays a
            diagnostic only: it is not point in time.
  event     (season, week, team, group) with at least one absent teammate; s = the largest absent share.
  present   the group's matrix rows on the team that week that are not absent (round-2 rule).
  eligible  (the free-agent stand-in, both groups) a present player who played, has our number, is NOT the team's
            top-1 by prior share among those present (ties: our number, then gsis, as rows.seat_order), and whose
            prior share is under CAP(group): the 75th percentile of the prior share (same measure) of that group's
            weekly starters (matrix rows with actual >= the week's bar: top-24 RB, top-24 WR, top-12 TE; REC pools
            WR and TE starters) over the TRAINING seasons. Nested: for scored season Y the cap is read on seasons
            < Y and filters both Y's rows and the training rows used to pick Y's cut; in-sample readings (pooled
            optimum, cell tables) use the 2020-26 cap. Starters with no prior share (first games) count as 0.
  surfaced  KEY_SHARE: per event the top spikes.KEY_PER_MATE (3) eligible players by our number.
            MATE_SHARE: every eligible player row (the sign is per candidate, not a top-3 list).
  our number, lift, hit: as round 1 (.cache/bakeoff/champ.json.gz column "champ"; lift = actual - our number;
            hit = actual >= the week's 24th RB / 24th WR / 12th TE score).
  no sign   the same surfaced rows (same eligibility, same top 3 or all) in team-week-groups with NO absent
            teammate (s < 0.05, the grid floor). b(pos), h(pos) = their mean lift and hit rate by position, read on
            the training seasons when nested, on 2020-26 for in-sample readings.
  objective m(c) = MEAN over surfaced rows of events with s >= c of (lift - b(pos)): mean net lift per surfaced
            row. Eligibility of a cut: n(c) >= 100 surfaced rows (REC) or >= 60 (RB) in the season-pooled training
            window; a cut under that n cannot be picked. There is no edge rule: 0.05 or 0.50 can be the answer.
  grid      c = 0.05, 0.075, ... 0.50 (19 points) per group, for both constants.
  nested    season Y's cut = argmax of m over the eligible cuts on seasons < Y (ties: median of the tied values,
            lower of two middles). A training window with no eligible cut serves today's cut for Y (gain exactly 0,
            said in the report). Proposed value = the pick on 2020-25 (the one 2026 is scored at); the 2020-26
            pick is printed beside it.
  compare   derived (the nested cut per season) against today's cut (control, exactly 0), per season Y:
            gain = mean net lift of Y's surfaced rows at the derived cut - the same at today's cut (b from seasons
            < Y); SE by bootstrap of team-games (season, week, team) within the season, 1,000 resamples, seed
            20261224; n = rows in either set. A season where either set is empty has no comparison (n 0, named).
            Pooled: protocol.pooled(per_season). Targeted rows = rows in one set and not the other: gain = their
            mean net lift if the derived cut adds them, minus it if it drops them (added rows must beat no sign,
            dropped rows must not), SE clustered by team-game.
  adopt     per group: the derived cut replaces today's only if it differs, the pooled gain is > 0 and
            protocol.verdict(per_season, subset=targeted, sound=SOUND, registry_entry=...) adopts with
            protocol.season_check (pooled and targeted z >= -1; any season, 2026 included, blocks only below
            z -2). Otherwise today's cut stands, reported "measured, stands" with the nested pick, the pooled
            optimum with its bootstrap interval (team-seasons, 1,000) and the plateau centre (median of eligible
            grid values within 1 SE of the best mean).
  report    lead, for the derived cut, today's cut and no sign, pooled and every season 2021-26 (2026 one season
            among six): n, mean lift, mean net lift, would-start hit rate, pick-right on close pairs
            (score.pick_right's pairing: each surfaced row against each non-surfaced same-position eligible row of
            the same team-week, pairwise.hit_rate close = 3; no sign = the same pairing in no-sign team-weeks).
            Rows per cut (n at each grid value, by group and season) are printed from counts before any score.
            Cells under 30 rows merge with neighbours. Not judged on MAE: display triggers, no projection reads
            them (derivation_protocol.md s4).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import protocol as P  # noqa: E402

REG = P.REGISTRY_DIR / "key_share.jsonl"
KEY, MATE = "key_share_cut_r2", "mate_share_cut_r2"
MIN_N = {"REC": 100, "RB": 60}
GRID = [round(0.05 + 0.025 * i, 3) for i in range(19)]
SOUND = ("A teammate's absence is a sign for the players behind him only from the share at which those players in "
         "fact beat our number for them by more than the same kind of player does with nobody out; the cut is that "
         "share, read from 2021-26 on known-before-kickoff absences, not a judgment value.")
D = "Definitions: scripts/dev/keyshare/reg2.py docstring. "

VARIANTS = [
    (KEY, "nested_mean_net_lift", True,
     "PRIMARY. Per group (RB carries; REC = WR+TE targets) the cut c on 0.05..0.50 step 0.025 maximising the MEAN "
     "net lift per surfaced row (lift - no-sign baseline by position; surfaced = top 3 eligible by our number in "
     "events whose largest known-out share >= c; known out includes weekly-roster RES and report Out/Doubtful; "
     "eligible = not the top-1 present by prior share and prior share under the 75th percentile of weekly starters "
     "in the training seasons), among cuts with >= 100 (REC) / 60 (RB) surfaced rows in the training window, "
     "nested walk-forward (season Y from seasons < Y, 2020 warm-up), scored 2021-26 against today's cut (RB 0.40, "
     "REC 0.20): per-season difference of means, team-game bootstrap SE, protocol.pooled, protocol.verdict + "
     "protocol.season_check; targeted rows = those in one set only. No edge rule. " + D),
    (KEY, "today", False, "Control: KEY_SHARE as it is (RB 0.40, WR/TE 0.20). Scores exactly 0. " + D),
    (KEY, "no_sign", False,
     "Reading, not a cut: the no-sign rows' n, lift, hit rate and pick-right, pooled and per season, for the "
     "report's lead table. " + D),
    (KEY, "pooled_optimum", False,
     "In-sample 2021-26 argmax of the mean net lift among cuts with the minimum n (2020-26 cap and baseline), "
     "bootstrap interval over team-seasons (1,000), plateau centre. A reading, never adopted. " + D),
    (KEY, "wr_te_split", False,
     "REC split by the surfaced player's position, each its own nested pick (minimum n 100 each); a separate value "
     "only if the pooled optima differ by more than 2 SE of the difference (bootstrap). " + D),
    (KEY, "r1_absence", False,
     "The primary with round 1's absence rule (matrix row status or no row only): what the reserve-list fix "
     "changes. " + D),
    (KEY, "absent_any_dnp", False,
     "The primary with absence = any did-not-play of share >= 0.05. Not point in time: diagnostic only. " + D),
    (KEY, "sum_objective", False,
     "Round 1's objective (the SUM of net lift over surfaced rows, no minimum n) on the round-2 rows: what the "
     "change of objective changes. " + D),
    (KEY, "min_n_half_double", False,
     "The primary's nested pick with the minimum n halved (50 / 30) and doubled (200 / 120): how much the pick "
     "leans on the floor. " + D),
    (MATE, "nested_mean_net_lift", True,
     "PRIMARY. spikes.MATE_SHARE (RB 0.30, WR/TE 0.15): the share at which an out teammate gives a candidate the "
     "'teammate out' sign. Unit: EVERY eligible row (not the top 3) whose largest known-out same-group teammate "
     "share is s. Grid, mean-net-lift objective, minimum n (100 REC / 60 RB), nested walk-forward, no-sign "
     "baseline, comparison, targeted rows and verdict exactly as key_share_cut_r2 / nested_mean_net_lift, against "
     "today's cut. " + D),
    (MATE, "today", False, "Control: MATE_SHARE as it is (RB 0.30, WR/TE 0.15). Scores exactly 0. " + D),
    (MATE, "no_sign", False, "Reading: the no-sign rows (every eligible row), as key_share_cut_r2 / no_sign. " + D),
    (MATE, "pooled_optimum", False, "In-sample argmax with the minimum n, bootstrap interval, plateau centre. " + D),
    (MATE, "sum_objective", False, "Round 1's summed objective on the round-2 rows. " + D),
]


def main():
    r = P.Registry(REG)
    for idea, variant, primary, spec in VARIANTS:
        r.register(idea, variant, spec, primary=primary)
    print(f"registered {len(VARIANTS)} variants in {REG}")
    print("primary:", r.primary(KEY), "/", r.primary(MATE))


if __name__ == "__main__":
    main()
