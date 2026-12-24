"""Key-teammate cuts (constants inventory row 25a: spikes.KEY_SHARE, spikes.MATE_SHARE): the pre-registration,
written by the project manager before any row was built or scored. Research only; standard library.

    python3 scripts/dev/keyshare/reg.py        # appends to reports/registry/key_share.jsonl (once; a re-run raises)

Shared definitions (every variant unless it says otherwise). All point in time: only games before the week.
  seasons   events 2020-26; scored 2021-26 (protocol.ADOPT_SEASONS); 2020 only picks 2021's cut. Weeks:
            calibrate.proto_weeks (research_teammate_doubt.weeks), so 2026 runs to the last week the walk-forward
            numbers cover (Week 12 in .cache/bakeoff/champ.json.gz today).
  share     spikes.team_shares(d, team, week): target share (WR, TE) or carry share (RB) over the team's last four
            games before the week, d = model.Data from research_teammate_doubt.universe().inputs(season, week).
  groups    RB: backs, carry share, cut read as KEY_SHARE["RB"]. REC: WR and TE together, target share, cut read
            as KEY_SHARE["WR"] = KEY_SHARE["TE"] (spikes.mates_out's groups: receivers for WR/TE, backs for RB).
  absent    a same-team, same-group player with share >= 0.05 in that window who did not play the week AND was
            known out before kickoff: his .cache/matrix_rows_{s}_{ww}.json row's status is status.expected_out
            (Out, Doubtful, reserve lists ...), or he has no row that week at all (reserve, released, traded: the
            live rule counts those as out). A did-not-play with a clean or Questionable row is NOT an absence here
            (the live sign is the doubt sign or nothing); it is a diagnostic variant.
  event     (season, week, team, group) with at least one absent teammate; s = the LARGEST absent share in the
            group (the page names the biggest role out first).
  candidate a same-team, same-group player who played that week, has a walk-forward number, and is a free agent by
            proxy: below his team's top 2 of the group by that same prior share, counted among the players with a
            row that week who are not themselves absent (so the absent lead never fills a top-2 seat).
  surfaced  per event, the candidates the page would show: the top spikes.KEY_PER_MATE (3) by our pre-game number.
  our number  .cache/bakeoff/champ.json.gz, column "champ" (own_model walked rolling origin, key season|week|gsis):
            the number served for that row before kickoff. Outcome rows are played rows only, because that file
            holds a number for played rows only (stated limit; the baseline below is cut the same way).
  lift      actual (matrix row `actual`, league scoring) - our number.   hit: actual >= that week's 24th best
            RB / 24th best WR / 12th best TE score among all matrix rows of the week (a 12-team PPR start).
  baseline  b(pos), h(pos): mean lift and hit rate of the same free-agent-proxy candidates (top 3 by our number
            per team-week-group) in team-weeks with NO absent teammate of share >= 0.10, by candidate position.
            Nested: computed on the seasons before the scored one; pooled readings use all seasons.
  objective U(c) = sum over surfaced rows of events with s >= c of (lift - b(pos)): the surfaced players' realised
            lift over our number, net of what the same kind of player does with no sign. A cut lower than the
            optimum adds rows whose lift is under the baseline; a higher one drops rows over it. (Mean lift alone is
            maximised by the emptiest cell; the report still leads with mean lift, hit rate and n at each cut.)
  grid      c = 0.10, 0.125, ... 0.50 (17 points) per group. A grid edge is never the answer: if a nested or pooled
            pick is 0.10 extend down to 0.05; if 0.50 extend up in 0.05 steps to 0.80 (RB only can reach it).
  nested    season Y's cut = argmax of U on events of seasons < Y (ties: the median of the tied grid values, the
            lower of two middles); scored on Y. The cut 2020-25 picks is the one proposed for 2026 and after.
  compare   paired on identical surfaced-candidate rows against today's cut (control, scores exactly 0): per row
            d = (in at derived cut - in at today's cut) x (lift - b(pos)); SE clustered by team-game; per season
            {gain, se, z, n}; protocol.pooled; protocol.verdict(per_season, subset=the rows whose in/out differs,
            sound=..., registry_entry=...) with protocol.season_check (owner, 24 Dec 2026): a derived cut replaces
            today's only if it is better pooled AND no season, 2026 included, is below z -2. Otherwise today's cut
            stands and the report says "measured, stands" with the three readings of derivation_protocol.md s1.
  cells     report n per share cell (0.025 wide); neighbouring cells under 30 surfaced rows are merged before any
            mean is printed. A group under about 300 surfaced rows over all seasons is named thin.
  not judged on MAE: these cuts are display triggers, no projection reads them (derivation_protocol.md s4:
            the quantity the constant decides). Pick-right is reported as a diagnostic (pairwise.hit_rate).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import protocol as P  # noqa: E402

REG = P.REGISTRY_DIR / "key_share.jsonl"
KEY, MATE = "key_share_cut", "mate_share_cut"
SOUND = ("A teammate's absence is a sign for his backups only at the share where free agents on his team in fact "
         "beat our number for them; the cut should be that share, read from 2021-26, not a judgment value.")

VARIANTS = [
    # idea, variant, primary, spec
    (KEY, "nested_net_lift", True,
     "PRIMARY. Per group (RB carries; REC = WR+TE targets) the cut c on the grid 0.10..0.50 step 0.025 maximising "
     "U(c) = sum over surfaced rows (top 3 free-agent-proxy candidates by our number, events with largest known-out "
     "share >= c) of (lift - baseline lift by position), chosen nested walk-forward (season Y's cut from seasons "
     "< Y, 2020 as warm-up), scored 2021-26 paired against today's cut (RB 0.40, REC 0.20) on identical rows, SE "
     "clustered by team-game, protocol.verdict + protocol.season_check. Definitions: this file's docstring."),
    (KEY, "today", False, "Control: KEY_SHARE as it is (RB 0.40, WR/TE 0.20). Scores exactly 0."),
    (KEY, "nested_net_hit", False,
     "The same nested pick with the objective sum of (hit - baseline hit rate by position): would start in a "
     "12-team PPR lineup (top-24 RB/WR, top-12 TE that week)."),
    (KEY, "pooled_optimum", False,
     "Pooled 2021-26 argmax of U per group with a bootstrap interval (1,000 resamples of team-seasons) and the "
     "plateau centre (median of grid values within 1 SE of the best). In-sample: a reading, never adopted."),
    (KEY, "wr_te_split", False,
     "REC split by the candidate's position (WR, TE), each with its own nested pick; interaction test: a separate "
     "value only if the two pooled optima differ by more than 2 SE of the difference (bootstrap)."),
    (KEY, "absent_any_dnp", False,
     "Absence = any did-not-play with share >= 0.05, whatever the row's status (includes surprise scratches the "
     "page could not have known)."),
    (KEY, "fa_below_top3", False, "Free-agent proxy = below the team's top 3 of the group (not top 2)."),
    (KEY, "surfaced_top1", False, "Surfaced = only the best candidate by our number per event (not the top 3)."),
    (KEY, "first_game_only", False,
     "Events where the absent teammate played his team's previous game (the first game of an absence: the usage "
     "window still has him in it and our number has not yet seen the new roles)."),
    (KEY, "pick_right", False,
     "Pick-right on close pairs: pairwise.hit_rate (close = 3 points) of our number on surfaced rows vs the same "
     "team-week's non-surfaced same-position free-agent-proxy rows, at today's cut and at the primary's."),
    (MATE, "nested_net_lift", True,
     "PRIMARY (run only if the KEY_SHARE task finishes in budget). spikes.MATE_SHARE (RB 0.30, WR/TE 0.15): the "
     "share at which an out teammate gives a candidate the 'teammate out' sign. Unit: every free-agent-proxy "
     "candidate row (not only the top 3) whose largest known-out same-group teammate share is s. Grid 0.05..0.40 "
     "step 0.025 (edges extended as for KEY_SHARE). Objective, nested walk-forward, baseline, pairing, clustering "
     "and verdict exactly as key_share_cut / nested_net_lift, against today's cut."),
    (MATE, "today", False, "Control: MATE_SHARE as it is. Scores exactly 0."),
    (MATE, "nested_net_hit", False, "The same with the hit objective."),
    (MATE, "pooled_optimum", False, "Pooled argmax with a team-season bootstrap interval and the plateau centre."),
]


def main():
    r = P.Registry(REG)
    for idea, variant, primary, spec in VARIANTS:
        r.register(idea, variant, spec, primary=primary)
    print(f"registered {len(VARIANTS)} variants in {REG}")
    print("primary:", r.primary(KEY), "/", r.primary(MATE))


if __name__ == "__main__":
    main()
