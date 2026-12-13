"""Return timelines, first choices and roles after a return (scripts/returns.py).

Offline: synthetic seasons only, no network.
"""
from __future__ import annotations

import copy
import json
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import fixtures  # noqa: E402
import returns as R  # noqa: E402
import status as AV  # noqa: E402
from model import Ctx, Data, build_board, player_games  # noqa: E402

TEAM = "TTT"


def _season(usage: dict, injuries: list[dict], weeks=range(1, 11), bye=None):
    """usage: gsis -> {week: (targets, carries, snap)}; missing week = didn't play."""
    pw, tw, sn, sched = [], [], [], []
    for wk in weeks:
        sched.append({"season": "2026", "week": str(wk), "game_id": f"g{wk}", "home_team": TEAM, "away_team": "OPP",
                      "gameday": "2026-09-13", "gametime": "13:00", "weekday": "Sunday", "spread_line": "0",
                      "total_line": "44", "home_score": "20", "away_score": "17", "roof": "outdoors"})
        if wk == bye:
            sched.pop()
            continue
        tw.append({"season": "2026", "week": str(wk), "team": TEAM, "season_type": "REG", "attempts": "34",
                   "targets": "32", "carries": "25"})
        for gsis, u in usage.items():
            if wk not in u:
                sn.append({"game_type": "REG", "week": str(wk), "player": gsis, "team": TEAM, "position": "RB",
                           "offense_pct": "0"})
                continue
            t, c, s = u[wk]
            pw.append({"player_id": gsis, "player_display_name": gsis, "position": "RB", "season": "2026",
                       "week": str(wk), "season_type": "REG", "team": TEAM, "targets": str(t), "carries": str(c)})
            sn.append({"game_type": "REG", "week": str(wk), "player": gsis, "team": TEAM, "position": "RB",
                       "offense_pct": str(s)})
    return Data(2026, 99, pw, tw, sn, injuries, sched)


def _inj(gsis, week, status, body="Ankle"):
    return {"season": "2026", "week": str(week), "team": TEAM, "gsis_id": gsis, "full_name": gsis,
            "position": "RB", "report_primary_injury": body, "report_status": status, "practice_status": ""}


# Lead back A (60% of carries) is hurt in Week 5: Out on the Week 6 report, then
# off the report (reserve list) for Weeks 7-8, back in Week 9. X fills in.
USAGE = {
    "A": {w: (3, 15, .6) for w in (1, 2, 3, 4)} | {5: (1, 3, .1), 9: (3, 14, .6), 10: (3, 15, .6)},
    "X": {w: (1, 4, .25) for w in range(1, 6)} | {6: (3, 15, .6), 7: (3, 16, .6), 8: (3, 15, .6),
                                                  9: (1, 6, .3), 10: (1, 5, .3)},
}
INJ = [_inj("A", 6, "Out")]


class TestPieces(unittest.TestCase):
    def test_body_groups_and_buckets(self):
        self.assertEqual(R.body_group("Right Hamstring"), "hamstring")
        self.assertEqual(R.body_group("ACL"), "knee")
        self.assertEqual(R.body_group(""), "unknown")
        self.assertFalse(R.is_injury("Not injury related - personal matter"))
        self.assertFalse(R.is_injury("Coach's Decision"))
        self.assertEqual(R.missed_bucket(5), "4-5")
        self.assertEqual(R.served_bucket(2), "2")

    def test_by_week_skips_byes(self):
        curve = [0.1, 0.3, 0.5, 0.7, 0.9] + [0.95] * 4
        out = R.by_week(curve, [12, 13, 15, 16, 17], 12)
        self.assertEqual(out[12], 0.1)
        self.assertEqual(out[14], 0.3)   # bye: no game, still 0.3
        self.assertEqual(out[15], 0.5)

    def test_last_name_drops_suffix(self):
        self.assertEqual(R.last_name("Travis Etienne Jr."), "Etienne")


class TestAbsence(unittest.TestCase):
    def setUp(self):
        self.d = _season(USAGE, INJ)
        self.rep = R.Reports(INJ)

    def state(self, before, rep=None, live=None):
        games = player_games(self.d, "A", "A", TEAM, before)
        return R.absence(games, rep or self.rep, "A", "A", TEAM, before, "RB", live)

    def test_absent_player_state(self):
        st = self.state(8)   # missed Weeks 6 and 7; off the report in Week 7
        self.assertEqual(st["missed"], 2)
        self.assertEqual(st["status"], "IR")
        self.assertEqual(st["ir_served"], 1)
        self.assertEqual(st["body"], "ankle")
        self.assertEqual(st["spell_start"], 6)
        self.assertFalse(st["ir_confirmed"])
        st7 = self.state(7)  # going into Week 7: last report (Week 6) says Out
        self.assertEqual((st7["status"], st7["missed"]), ("Out", 1))

    def test_not_absent_when_he_played_last_and_is_not_ruled_out(self):
        self.assertIsNone(self.state(10))          # played Week 9, nothing on the Week 10 report
        self.assertIsNone(self.state(5))
        # Week 6: he played Week 5 and the Week 6 report rules him out. Before Dec 2026 that was
        # "not absent" too (no game missed); now it is the no-game-missed state (TestNoGameMissed).
        self.assertEqual(self.state(6)["missed"], 0)

    def test_later_report_does_not_leak(self):
        """Reports for the board's week or later must not change the state."""
        before = self.state(8)
        leaky = R.Reports(INJ + [_inj("A", 8, "Questionable", "Knee"), _inj("A", 9, "", "Knee"),
                                 _inj("A", 7, "Doubtful", "Knee") | {"week": "8"}])
        self.assertEqual(self.state(8, leaky), before)
        self.assertIsNone(leaky.get("A", "A", TEAM, 8, before=8))
        # Even handed games from later weeks (he played Week 9), only weeks before 8 count.
        later = player_games(self.d, "A", "A", TEAM, 11)
        self.assertEqual(R.absence(later, leaky, "A", "A", TEAM, 8, "RB"), before)

    def test_no_injury_evidence_is_not_an_absence(self):
        """A healthy scratch or a cut (no listing, not hurt in his last game)."""
        usage = copy.deepcopy(USAGE)
        usage["A"][5] = (3, 15, .6)
        d = _season(usage, [])
        games = player_games(d, "A", "A", TEAM, 8)
        self.assertIsNone(R.absence(games, R.Reports([]), "A", "A", TEAM, 8, "RB"))
        # Sleeper's "Out (Coach's Decision)" is not an injury either; "IR (Ankle)" is.
        self.assertIsNone(R.absence(games, R.Reports([]), "A", "A", TEAM, 8, "RB",
                                    {"status": "Out", "body": "Coach's Decision"}))
        st = R.absence(games, R.Reports([]), "A", "A", TEAM, 8, "RB", {"status": "IR", "body": "Ankle"})
        self.assertTrue(st["ir_confirmed"])
        self.assertEqual(st["body"], "ankle")

    def test_a_non_injury_live_status_is_not_evidence(self):
        """Missed games with no listing: only a status the table files as an injury listing makes
        it an absence. Inactive, Practice Squad and a string the table doesn't know ("Personal")
        are a healthy scratch or a non-injury absence; "Out" is an absence, in any letter case."""
        usage = copy.deepcopy(USAGE)
        usage["A"][5] = (3, 15, .6)
        games = player_games(_season(usage, []), "A", "A", TEAM, 8)
        self.assertGreaterEqual(sum(not g["played"] for g in games if g["week"] < 8), 1)
        for s in ("Inactive", "Personal", "Practice Squad"):
            self.assertIsNone(R.absence(games, R.Reports([]), "A", "A", TEAM, 8, "RB", {"status": s}), s)
        want = R.absence(games, R.Reports([]), "A", "A", TEAM, 8, "RB", {"status": "Out", "body": "Ankle"})
        self.assertIsNotNone(want)
        for s in ("OUT", "out"):
            self.assertEqual(R.absence(games, R.Reports([]), "A", "A", TEAM, 8, "RB", {"status": s, "body": "Ankle"}), want, s)

    def test_first_choice_and_inflated_fill_in(self):
        st = self.state(8)
        ga = player_games(self.d, "A", "A", TEAM, 8)
        gx = player_games(self.d, "X", "X", TEAM, 8)
        pre = R.pre_role(ga, st)
        self.assertAlmostEqual(pre["carry_share"], 0.6)
        a_played = {g["week"] for g in ga if g["played"]}
        split = R.split_shares(gx, a_played, set(st["missed_weeks"]), st["spell_start"], TEAM)
        self.assertAlmostEqual(split["with_carry_share"], 0.16)
        self.assertAlmostEqual(split["during_carry_share"], 0.62)
        self.assertTrue(R.is_first_choice("RB", pre, split))
        self.assertTrue(R.is_inflated("RB", split))
        # X is not the first choice for A: his role before was smaller.
        self.assertFalse(R.is_first_choice("RB", {"share": 0.1, "carry_share": 0.16, "games": 4},
                                           {"with_carry_share": 0.6}))
        params = {"lam": {"RB|carry_share": {"lam": 0.2, "ratio_no_with": 0.5}}}
        post = R.post_share(params, "RB", "carry_share", split)
        self.assertAlmostEqual(post, 0.16 + 0.2 * (0.62 - 0.16))
        self.assertAlmostEqual(R.post_share(params, "RB", "carry_share", {**split, "with_carry_share": None}), 0.31)


class TestFitAndCurve(unittest.TestCase):
    def rows(self):
        out = []
        for i in range(40):   # Out after one missed game: back next game half the time
            out.append({"season": 2025, "week": 5, "keys": R.cell_keys(
                {"status": "Out", "missed": 1, "ir_served": 0, "pos": "RB", "body": "ankle"}),
                "fweeks": [5, 6, 7, 8, 9, 10, 11, 12, 13], "g": 0 if i % 2 else 1})
        return out

    def test_labels_censor_unknown_outcomes(self):
        r = {"season": 2026, "week": 6, "fweeks": [6, 7, 8, 9], "g": 3}
        self.assertEqual(R.labels(r)[:5], [0, 0, 0, 1, 1])
        # Known only up to Week 8: the Week 9 return can't be seen yet.
        self.assertEqual(R.labels(r, cutoff=8)[:4], [0, 0, None, None])
        self.assertEqual(R.labels({"season": 2025, "week": 16, "fweeks": [16, 17], "g": None})[:3], [0, 0, None])

    def test_fit_is_point_in_time(self):
        rows = self.rows() + [{"season": 2026, "week": 7, "keys": ["Out"], "fweeks": [7, 8, 9], "g": 0}]
        early = R.fit(rows, 2026, before=7)    # the Week 7 row isn't known yet
        late = R.fit(rows, 2026, before=8)
        self.assertEqual(early["rows"], 40)
        self.assertEqual(late["rows"], 41)
        self.assertEqual(R.fit(rows, 2025, before=6)["rows"], 40)  # later seasons never count
        self.assertEqual(R.fit(rows, 2025, before=None)["rows"], 0)  # nor the current one without a cutoff

    def test_curve_shrinks_monotone_and_ir_floor(self):
        m = R.ReturnModel(R.fit(self.rows(), 2026, before=2))
        st = {"status": "Out", "missed": 1, "ir_served": 0, "pos": "RB", "body": "ankle"}
        c = m.curve(st)
        self.assertAlmostEqual(c[0], 0.5, places=2)
        self.assertEqual(c, sorted(c))
        self.assertEqual(c[-1], 1.0)
        ir = m.curve({"status": "IR", "missed": 3, "ir_served": 2, "pos": "RB", "body": "ankle",
                      "ir_confirmed": True})
        self.assertEqual(ir[:2], [0.0, 0.0])   # two more games of the 4-game minimum


def _zero_rows(n=40):
    """Training rows with no game missed. Out: back at his team's game 1, 2, 3 or 4, a quarter
    each. A reserve list with 0 served: back at game 4 or 5 a quarter each, half not at all."""
    out = []
    for i in range(n):
        for st, g in (({"status": "Out", "missed": 0, "ir_served": 0, "pos": "RB", "body": "ankle"}, 1 + i % 4),
                      ({"status": "IR", "missed": 0, "ir_served": 0, "pos": "RB", "body": "ankle"},
                       (4, 5, None, None)[i % 4])):
            out.append({"season": 2025, "week": 5, "keys": R.cell_keys(st), "root": R.cell_root(st),
                        "fweeks": [5, 6, 7, 8, 9, 10, 11, 12, 13], "g": g, "status": st["status"], "missed": 0,
                        "ir_served": 0, "pos": "RB", "body": "ankle"})
    return out


def _zero_model():
    return R.ReturnModel(R.fit(TestFitAndCurve().rows() + _zero_rows(), 2026, before=2))


class TestNoGameMissed(unittest.TestCase):
    """A player who played his team's last game and is ruled out for the next one (Dec 2026).
    Before, he had no state until he had missed a game, and counted on two unmeasured constants."""

    def setUp(self):
        self.d = _season(USAGE, INJ)

    def state(self, before, injuries=INJ, live=None, **kw):
        games = player_games(self.d, "A", "A", TEAM, before)
        return R.absence(games, R.Reports(injuries), "A", "A", TEAM, before, "RB", live, **kw)

    def test_out_on_this_weeks_report_after_playing_last_week(self):
        st = self.state(6)
        self.assertEqual((st["missed"], st["status"], st["body"]), (0, "Out", "ankle"))
        self.assertEqual((st["last_played"], st["spell_start"], st["missed_weeks"]), (5, 6, []))
        self.assertEqual((st["ir_served"], st["ir_confirmed"]), (0, False))
        curve = _zero_model().curve(st)
        self.assertEqual(curve, sorted(curve))                     # more likely back each game
        self.assertLess(curve[0], 0.01)                            # game 0 is the one he is ruled out of
        self.assertEqual([round(x, 2) for x in curve[1:5]], [0.25, 0.5, 0.75, 1.0])
        self.assertEqual(self.state(6, [_inj("A", 6, "Doubtful")])["status"], "Doubtful")

    def test_live_status_in_any_letter_case(self):
        """Sleeper's status reads the same in any case ("OUT", "out": Out; "ir": a reserve list)."""
        want = self.state(6, [], {"status": "Out", "body": "Ankle"})
        self.assertIsNotNone(want)
        for s in ("OUT", "out"):
            self.assertEqual(self.state(6, [], {"status": s, "body": "Ankle"}), want, s)
        self.assertTrue(self.state(6, [], {"status": "ir", "body": "Ankle"})["ir_confirmed"])

    def test_healthy_or_questionable_is_not_an_absence(self):
        self.assertIsNone(self.state(6, []))                       # nothing on the report
        self.assertIsNone(self.state(6, [_inj("A", 6, "Questionable")]))
        self.assertIsNone(self.state(6, [_inj("A", 6, "")]))       # on the practice report, no game status
        self.assertIsNone(self.state(6, [], {"status": "Questionable", "body": "Ankle"}))
        # Questionable can be asked for (the reference curve in the report), never by default.
        q = self.state(6, [_inj("A", 6, "Questionable")], ruled_out=("Out", "Doubtful", "Questionable"))
        self.assertEqual((q["missed"], q["status"]), (0, "Questionable"))
        self.assertEqual(R.RULED_OUT, ("Out", "Doubtful"))

    def test_a_coachs_decision_is_not_an_absence(self):
        for why in ("Not injury related - coach's decision", "Not Injury Related - Personal Matter", "Resting Player"):
            self.assertIsNone(self.state(6, [_inj("A", 6, "Out", why)]), why)
        self.assertIsNone(self.state(6, [], {"status": "Out", "body": "Coach's Decision"}))
        # ... and a coach's decision on Sleeper doesn't hide an injury on the report, or the reverse.
        self.assertEqual(self.state(6, INJ, {"status": "Out", "body": "Coach's Decision"})["status"], "Out")

    def test_live_status_and_the_more_serious_of_the_two(self):
        st = self.state(6, [], {"status": "Out", "body": "Knee"})  # Sleeper first with the news
        self.assertEqual((st["missed"], st["status"], st["body"]), (0, "Out", "knee"))
        self.assertEqual(self.state(6, [], {"status": "Doubtful", "body": None})["body"], "unknown")
        self.assertEqual(self.state(6, [_inj("A", 6, "Questionable")], {"status": "Out", "body": "Ankle"})["status"], "Out")
        self.assertEqual(self.state(6, [_inj("A", 6, "Out")], {"status": "Questionable", "body": "Ankle"})["status"], "Out")
        self.assertEqual(self.state(6, [_inj("A", 6, "Doubtful")], {"status": "Out", "body": "Ankle"})["status"], "Out")

    def test_body_part_from_last_weeks_report_when_nothing_else_names_it(self):
        """He was listed for the game he played (Week 5, Questionable, hamstring) and nothing now
        names a body part: a reserve list arrives as {"status": "IR"} with none (every reserve-list
        training row), or Sleeper says Out with none. The body-part cell is last
        week's; a body part this week, on the report or on Sleeper, wins over it."""
        wk5 = [_inj("A", 5, "Questionable", "Hamstring")]
        st = self.state(6, wk5, {"status": "IR", "body": None})
        self.assertEqual((st["status"], st["body"], st["body_text"]), ("IR", "hamstring", "Hamstring"))
        self.assertEqual(R.cell_keys(st)[-1], "IR|0|RB|hamstring")
        self.assertEqual(self.state(6, wk5, {"status": "Out", "body": None})["body"], "hamstring")
        self.assertEqual(self.state(6, wk5 + [_inj("A", 6, "Out", "Knee")])["body"], "knee")
        self.assertEqual(self.state(6, wk5, {"status": "Out", "body": "Ankle"})["body"], "ankle")
        # Only an injury: a non-injury listing last week doesn't name the body part.
        why = [_inj("A", 5, "Questionable", "Not injury related - personal matter")]
        self.assertEqual(self.state(6, why, {"status": "IR", "body": None})["body"], "unknown")
        # Without last week's listing the body part is unknown.
        self.assertEqual(self.state(6, [], {"status": "IR", "body": None})["body"], "unknown")

    def test_reserve_list_with_no_game_served(self):
        """Sleeper says IR right after he played. The measured curve (its own family of cells,
        "IR|0"): nothing before the 4-game minimum, then as real placements returned. It is fitted
        but not served: his later weeks count 0 (served_curve; worse than 0 on points)."""
        for status in ("IR", "PUP", "NFI", "Sus", "Suspended", "COV", "DNR", "NA"):
            st = self.state(6, [], {"status": status, "body": "Ankle"})
            self.assertEqual((st["missed"], st["status"], st["ir_served"], st["ir_confirmed"]), (0, "IR", 0, True), status)
        model = _zero_model()
        self.assertEqual(R.served_curve(model, st), [0.0] * (R.HORIZON + 1))
        self.assertEqual(R.status_curve(model, "IR"), [0.0] * (R.HORIZON + 1))
        # Every other state is served its measured curve: Out with no game missed, and a reserve
        # list once a game has been missed.
        out = self.state(6)
        self.assertEqual(R.served_curve(model, out), model.curve(out))
        self.assertGreater(R.served_curve(model, out)[2], 0.4)
        one = self.state(7, INJ, {"status": "IR", "body": "Ankle"})
        self.assertEqual((one["missed"], R.served_curve(model, one)), (1, model.curve(one)))
        self.assertGreater(R.served_curve(model, one)[5], 0.3)
        curve = model.curve(st)
        self.assertEqual(curve[:4], [0.0] * 4)
        self.assertEqual([round(x, 2) for x in curve[4:6]], [0.25, 0.5])
        self.assertEqual(curve, sorted(curve))
        self.assertLess(curve[-1], 0.6)                            # half never came back
        # The floor is the confirmed placement's: without it the cells alone would speak.
        self.assertEqual(R.cell_root(st), "IR|0")
        self.assertEqual(R.cell_keys(st), ["IR|0|RB", "IR|0|RB|ankle"])
        # Placed on a reserve list after a missed game he was listed for: 0 served, the same family.
        after_one = {**self.state(7, INJ, {"status": "IR", "body": "Ankle"})}
        self.assertEqual((after_one["missed"], after_one["ir_served"], R.cell_root(after_one)), (1, 0, "IR|0"))

    def test_this_weeks_report_is_read_only_for_this_weeks_state(self):
        """Point-in-time: the state going into Week 6 reads the Week 6 report (published before the
        game) and nothing later; a state after missed games never reads its own week's report."""
        base = self.state(6)
        later = INJ + [_inj("A", 7, "Doubtful", "Knee"), _inj("A", 8, "Questionable", "Back")]
        self.assertEqual(self.state(6, later), base)
        self.assertIsNone(self.state(6, [_inj("A", 7, "Out")]))    # next week's report is not this week's
        rep = R.Reports(later)
        self.assertEqual(rep.final("A", "A", TEAM, 7), ("Doubtful", "Knee"))
        self.assertIsNone(rep.get("A", "A", TEAM, 7, before=7))
        # Games from later weeks handed in by mistake don't count either.
        games = player_games(self.d, "A", "A", TEAM, 11)
        self.assertEqual(R.absence(games, R.Reports(INJ), "A", "A", TEAM, 6, "RB"), base)
        # 1+ games missed: the Week 8 report does not reach the state going into Week 8.
        self.assertEqual(self.state(8, INJ + [_inj("A", 8, "Questionable", "Knee")]), self.state(8))

    def test_not_for_another_team_or_a_player_who_never_played(self):
        games = player_games(self.d, "A", "A", TEAM, 6)
        self.assertIsNone(R.absence(games, R.Reports(INJ), "A", "A", "ZZZ", 6, "RB"))
        self.assertIsNone(R.absence([], R.Reports(INJ), "A", "A", TEAM, 6, "RB"))


class TestFamilies(unittest.TestCase):
    """The new states are fitted as families of their own, so the cells every state with 1+ games
    missed reads are exactly what they were."""

    def test_roots_and_keys(self):
        out = {"status": "Out", "missed": 0, "ir_served": 0, "pos": "TE", "body": "concussion"}
        self.assertEqual((R.cell_root(out), R.cell_keys(out)), ("*0", ["Out|0", "Out|0|TE", "Out|0|TE|concussion"]))
        one = {**out, "missed": 1}
        self.assertEqual((R.cell_root(one), R.cell_keys(one)), ("*", ["Out", "Out|1", "Out|1|TE", "Out|1|TE|concussion"]))
        ir = {"status": "IR", "missed": 3, "ir_served": 2, "pos": "TE", "body": "knee"}
        self.assertEqual((R.cell_root(ir), R.cell_keys(ir)[:2]), ("*", ["IR", "IR|2"]))
        self.assertEqual(R.missed_bucket(0), "0")
        self.assertEqual(R.missed_bucket(1), "1")

    def test_new_rows_leave_the_old_cells_identical(self):
        old_rows = TestFitAndCurve().rows() + [
            {"season": 2024, "week": 3, "keys": R.cell_keys({"status": "IR", "missed": 2, "ir_served": 2, "pos": "WR",
                                                             "body": "knee"}),
             "fweeks": [3, 4, 5, 6, 7], "g": 2}]
        before = R.fit(old_rows, 2026, before=2)["cells"]
        after = R.fit(old_rows + _zero_rows(), 2026, before=2)["cells"]
        self.assertEqual({k: after[k] for k in before}, before)    # identical, not just close
        added = set(after) - set(before)
        self.assertEqual(added, {"*0", "Out|0", "Out|0|RB", "Out|0|RB|ankle", "IR|0", "IR|0|RB", "IR|0|RB|ankle"})
        # The old pooled cell holds none of the new rows, and each new family pools only its own.
        self.assertEqual(after["*"]["p"][0], before["*"]["p"][0])
        self.assertEqual(after["*0"]["p"][1:5], [0.25, 0.5, 0.75, 1.0])
        self.assertEqual(after["IR|0"]["p"][3:6], [0.0, 0.25, 0.5])

    def test_curves_by_family_and_parameters_from_before(self):
        model = _zero_model()
        out = {"status": "Out", "missed": 0, "ir_served": 0, "pos": "RB", "body": "ankle"}
        self.assertEqual([round(x, 2) for x in model.curve(out)[:5]], [0.0, 0.25, 0.5, 0.75, 1.0])
        # One game missed reads the old family (back at once half the time), not the new one.
        self.assertAlmostEqual(model.curve({**out, "missed": 1})[0], 0.5, places=2)
        # A position or body part with no rows of its own falls back on the status level.
        self.assertEqual(model.curve({**out, "pos": "QB", "body": "knee"}), model.curve({**out, "pos": "?", "body": "?"}))
        self.assertEqual(R.status_curve(model, "Out"), model.curve({**out, "pos": "?", "body": "?"}))
        self.assertEqual(R.status_curve(model, "IR"), [0.0] * 9)   # a reserve list: served 0 (served_curve)
        # Parameters fitted before the families existed: the first ladder, never a crash.
        old = R.ReturnModel(R.fit(TestFitAndCurve().rows(), 2026, before=2))
        self.assertEqual(old.curve(out), old.curve({**out, "missed": 1, "pos": "?", "body": "?"}))
        self.assertEqual(old.curve({"status": "IR", "missed": 0, "ir_served": 0, "pos": "RB", "body": "ankle",
                                    "ir_confirmed": True})[:4], [0.0] * 4)


class FakeLoader:
    """What returns_fit.season_rows reads of its Loader, for one synthetic season."""

    def __init__(self, d, injuries, rosters=()):
        self.d, self.raw = d, {2026: {"injuries": list(injuries), "rosters": list(rosters)}}

    def data(self, s):
        return self.d


class TestTrainingRows(unittest.TestCase):
    """returns_fit.season_rows: the no-game-missed rows and what they may read."""

    @staticmethod
    def rows(injuries=INJ, usage=USAGE, rosters=()):
        import returns_fit as RF
        rows, events = RF.season_rows(FakeLoader(_season(usage, injuries), injuries, rosters), 2026)
        return {r["week"]: r for r in rows if r["gsis"] == "A"}, events

    def test_a_row_for_the_week_he_is_ruled_out_before_missing_a_game(self):
        rows, events = self.rows()
        self.assertEqual(sorted(rows), [6, 7, 8, 9])               # ruled out, then 1, 2 and 3 games missed
        r = rows[6]
        self.assertEqual((r["missed"], r["status"], r["root"]), (0, "Out", "*0"))
        self.assertEqual(r["keys"], ["Out|0", "Out|0|RB", "Out|0|RB|ankle"])
        self.assertEqual((r["fweeks"], r["g"]), ([6, 7, 8, 9, 10], 3))   # back in his team's third game after it
        self.assertEqual(R.labels(r)[:5], [0, 0, 0, 1, 1])
        # The rows after a missed game are what they were, in the first family.
        self.assertEqual([(rows[w]["missed"], rows[w]["status"], rows[w].get("root")) for w in (7, 8, 9)],
                         [(1, "Out", None), (2, "IR", None), (3, "IR", None)])
        # The return event (what share the fill-in keeps) still comes from the game he came back
        # in, once: the no-game-missed row adds none.
        self.assertEqual([(e["week"], e["first"], e["fill"]) for e in events], [(9, "A", "X")])

    def test_only_information_dated_before_the_game(self):
        base = self.rows()[0][6]
        # Later reports and what happened afterwards (in a longer or shorter absence) leave the
        # state alone; only the outcome differs.
        later = INJ + [_inj("A", 7, "Doubtful", "Knee"), _inj("A", 9, "Questionable", "Back")]
        self.assertEqual({k: v for k, v in self.rows(later)[0][6].items()}, base)
        quick = copy.deepcopy(USAGE)
        quick["A"][7] = (3, 14, .6)                                # back a game sooner
        r = self.rows(usage=quick)[0][6]
        self.assertEqual({k: r[k] for k in r if k != "g"}, {k: base[k] for k in base if k != "g"})
        self.assertEqual(r["g"], 1)
        # No row without the week's own report: next week's listing can't make one, nor can
        # Questionable, nor a coach's decision.
        for inj in ([], [_inj("A", 7, "Out")], [_inj("A", 6, "Questionable")],
                    [_inj("A", 6, "Out", "Not injury related - coach's decision")]):
            self.assertNotEqual((self.rows(inj)[0].get(6) or {}).get("missed"), 0, inj)

    def test_an_outcome_not_yet_known_is_censored(self):
        r = self.rows()[0][6]
        # Fitted before Week 8: he had not played in Weeks 6 and 7; Week 8 on is not known yet.
        self.assertEqual(R.labels(r, cutoff=8), [0, 0] + [None] * 7)
        self.assertEqual(R.labels(r, cutoff=9), [0, 0, 0] + [None] * 6)
        self.assertEqual(R.labels(r, cutoff=10), [0, 0, 0] + [1] * 6)   # back in Week 9: back by every later game
        fitted = R.fit([r], 2026, before=8)["cells"]["Out|0"]
        self.assertEqual((fitted["p"][:3], fitted["n"][:3]), ([0.0, 0.0, None], [1.0, 1.0, 0.0]))
        self.assertEqual(R.fit([r], 2026, before=6)["rows"], 0)    # the row itself isn't known before its week

    def test_a_reserve_placement_right_after_playing(self):
        """Weekly rosters: on injured reserve (RES, R01) for Week 6 after playing Week 5, with
        nothing on the injury report. Game-day inactives (INA) and other reserve codes are not it."""
        ros = lambda status, code, wk=6: {"season": "2026", "week": str(wk), "game_type": "REG", "gsis_id": "A",  # noqa: E731
                                          "status": status, "status_description_abbr": code}
        r = self.rows([], rosters=[ros("RES", "R01")])[0][6]
        self.assertEqual((r["missed"], r["status"], r["ir_served"], r["root"]), (0, "IR", 0, "IR|0"))
        self.assertEqual(r["keys"], ["IR|0|RB", "IR|0|RB|unknown"])
        self.assertEqual(r["g"], 3)
        for other in (ros("INA", "A01"), ros("RES", "R59"), ros("RES", "R04"), ros("RES", "R01", 7), ros("ACT", "A01")):
            self.assertNotEqual((self.rows([], rosters=[other])[0].get(6) or {}).get("missed"), 0, other)

    def test_listed_out_and_placed_on_reserve_the_same_week(self):
        """The report wins in the fit: he stays an Out (or Doubtful) row, marked "placed". The
        other way (the placement wins, as on a live board) was tested and not adopted: worse on
        rest-of-season points. placement_rows is that reading, for the test and the comparison."""
        import returns_fit as RF
        res = {"season": "2026", "week": "6", "game_type": "REG", "gsis_id": "A", "status": "RES",
               "status_description_abbr": "R01"}
        base, events = self.rows()
        self.assertNotIn("placed", base[6])
        for inj, status in ((INJ, "Out"), ([_inj("A", 6, "Doubtful")], "Doubtful")):
            rows, ev = self.rows(inj, rosters=[res])
            r = rows[6]
            self.assertEqual((r["missed"], r["status"], r["root"], r["placed"]), (0, status, "*0", True))
            self.assertEqual(r["keys"], [f"{status}|0", f"{status}|0|RB", f"{status}|0|RB|ankle"])
            self.assertEqual(ev, events)
        rows = self.rows(INJ, rosters=[res])[0]
        self.assertEqual({k: v for k, v in rows[6].items() if k != "placed"}, base[6])
        # The weeks after it (1+ games missed) are the first family's rows, untouched.
        self.assertEqual({w: rows[w] for w in (7, 8, 9)}, {w: base[w] for w in (7, 8, 9)})
        # As a live board reads him at game time: a reserve row, in the cells the live state reads.
        live = RF.placement_rows([rows[w] for w in (6, 7, 8, 9)])
        self.assertEqual((live[0]["status"], live[0]["root"], live[0]["listed"]), ("IR", "IR|0", "Out"))
        st = R.absence(player_games(_season(USAGE, INJ), "A", "A", TEAM, 6), R.Reports(INJ), "A", "A", TEAM, 6, "RB",
                       {"status": "IR", "body": "Ankle"})
        self.assertEqual((st["status"], R.cell_root(st), R.cell_keys(st)), ("IR", live[0]["root"], live[0]["keys"]))
        self.assertEqual((live[0]["fweeks"], live[0]["g"]), (base[6]["fweeks"], base[6]["g"]))
        self.assertEqual(live[1:], [base[w] for w in (7, 8, 9)])       # only the placed row is re-read
        self.assertEqual(RF.placement_rows(list(base.values())), list(base.values()))
        self.assertEqual(RF.test_rows(live, "report"), live)
        self.assertEqual(RF.test_rows([rows[6]], "game_time")[0]["status"], "IR")

    def test_no_reserve_row_once_he_has_missed_a_game(self):
        """A reserve-list row is built only right after he played. A player already missing games
        gets none: his weeks belong to the 1+ games missed family, built from the injury report
        alone, and reading the roster there would add rows to cells that must not move (code
        review, 1 Dec 2026: 1,391 rows on the real data)."""
        res = lambda *weeks: [{"season": "2026", "week": str(w), "game_type": "REG", "gsis_id": "A",  # noqa: E731
                               "status": "RES", "status_description_abbr": "R01"} for w in weeks]
        # Healthy in Week 5, then out of the side with no injury listing (a scratch: not an absence).
        scratch = copy.deepcopy(USAGE)
        scratch["A"][5] = (3, 15, .6)
        self.assertEqual(self.rows([], usage=scratch), ({}, []))
        # On injured reserve from Week 7, a game after he stopped playing: still no row, in either
        # family, and no return event.
        self.assertEqual(self.rows([], usage=scratch, rosters=res(7, 8)), ({}, []))
        # A real absence (Out on the Week 6 report): its rows and its return event are the same
        # whether or not the roster shows him on injured reserve in the weeks he then missed.
        base = self.rows()
        self.assertEqual(sorted(base[0]), [6, 7, 8, 9])
        self.assertEqual(self.rows(rosters=res(7, 8)), base)
        self.assertEqual(self.rows(rosters=res(7, 8, 9)), base)   # nor the week he came back in


class TestWriteParams(unittest.TestCase):
    """returns_fit.write_params: what `returns_fit.py params` puts in data/returns_params.json."""

    def setUp(self):
        import tempfile
        import returns_fit as RF
        self.RF = RF
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = Path(d.name) / "returns_params.json"
        self.old = [{**r, "season": 2025, "status": "Out", "missed": 1, "ir_served": 0, "pos": "RB", "body": "ankle"}
                    for r in TestFitAndCurve().rows()]

    def test_refuses_a_row_cache_from_before_the_no_game_missed_state(self):
        """Such a cache has no row with 0 games missed: writing from it would drop the
        no-game-missed and reserve cells from the file without a word."""
        with self.assertRaises(SystemExit) as e:
            self.RF.write_params(self.old, [], path=self.path)
        self.assertIn("returns_fit.py rows", str(e.exception))
        self.assertFalse(self.path.exists())                       # nothing written
        # A 2026 row from a week whose outcome isn't in the fit yet doesn't count as one either.
        late = [{**r, "season": 2026, "week": self.RF.LAST_DATA_WEEK[2026] + 1} for r in _zero_rows(2)]
        with self.assertRaises(SystemExit):
            self.RF.write_params(self.old + late, [], path=self.path)
        self.assertFalse(self.path.exists())
        p = self.RF.write_params(self.old + _zero_rows(), [], path=self.path)
        self.assertEqual(json.loads(self.path.read_text()), json.loads(json.dumps(p)))
        self.assertTrue({"*", "*0", "Out|0", "IR|0"} <= set(p["cells"]))
        self.assertEqual(p["fitted"]["no_game_missed_rows"], 80)
        self.assertEqual(p["fitted"]["absence_rows"], 40)

    @staticmethod
    def _events(keep: float, n: int = 4) -> list[dict]:
        """Return events in which the WR fill-in keeps `keep` of his gain once the starter is back
        (with 0.1, during 0.3, after 0.1 + keep x 0.2): fit_lam reads lam = keep."""
        return [{"season": 2024, "week": 5 + i, "team": "AAA", "pos": "WR", "first": f"A{i}", "fill": f"F{i}",
                 "pre": None, "last_after_week": 9 + i,
                 "split": {"during_share": 0.3, "with_share": 0.1},
                 "after_share": 0.1 + keep * 0.2, "after_carry_share": 0.0,
                 "a_after_share": None, "a_after_carry_share": None} for i in range(n)]

    def test_add_families_keeps_the_first_family_as_the_file_has_it(self):
        self.RF.write_params(self.old + _zero_rows(), self._events(0.2), path=self.path)
        before = json.loads(self.path.read_text())
        self.assertEqual(before["lam"]["WR|share"]["lam"], 0.2)
        # Newer rows and return events would move the first family, lam and every new cell.
        more = [{**r, "g": 2} for r in self.old[:10]]
        zero2 = [{**r, "g": 1 if r["status"] == "Out" else None} for r in _zero_rows()]
        events2 = self._events(0.2) + self._events(0.8, 6)
        full = self.RF.write_params(self.old + more + zero2, events2, path=Path(str(self.path) + ".full"))
        self.assertNotEqual(full["cells"]["Out|1"], before["cells"]["Out|1"])
        self.assertNotEqual(full["lam"], before["lam"])               # a refit would move lam
        self.assertNotEqual(full["lam"]["WR|share"]["lam"], 0.2)
        after = self.RF.write_params(self.old + more + zero2, events2, add_families=True, path=self.path)
        first = [k for k in before["cells"] if not self.RF.new_family(k)]
        self.assertTrue(first)
        self.assertEqual({k: after["cells"][k] for k in first}, {k: before["cells"][k] for k in first})
        self.assertEqual(after["lam"], before["lam"])
        self.assertEqual(after["cells"]["Out|0"]["p"][1], 1.0)     # the new families are refreshed
        self.assertNotEqual(after["cells"]["Out|0"], before["cells"]["Out|0"])
        self.assertEqual(self.RF.family_identity(before, after)["old_cells_changed"], [])
        self.assertEqual([self.RF.new_family(k) for k in ("*", "*0", "Out", "Out|0", "Out|1|RB", "IR|0|RB", "IR|1", "IR")],
                         [False, True, False, True, False, True, False, False])
        # With no file to keep, it says so.
        with self.assertRaises(SystemExit):
            self.RF.write_params(self.old + _zero_rows(), [], add_families=True, path=self.path.with_name("none.json"))


class FakeCtx:
    """Points = 30 x target share + 20 x carry share, every week a game."""

    def __init__(self, d, week, injuries):
        self.cur = d
        self.inp = type("I", (), {"week": week, "injuries": injuries})()

    def skill_week(self, prof, w):
        if (prof["team"], w) not in self.cur.games:
            return None
        r = prof["role"]
        return {"exp_pts": 30 * r["share"] + 20 * r["carry_share"]}

    def ros(self, weekly):
        return Ctx.ros(self, weekly)


class TestAdjust(unittest.TestCase):
    def setUp(self):
        usage = {k: {w: v for w, v in u.items() if w < 8} for k, u in USAGE.items()}
        sched_weeks = range(1, 18)
        self.d = _season(usage, INJ, weeks=sched_weeks)
        # Only games before Week 8 have been played.
        self.d.team = {k: v for k, v in self.d.team.items() if k[1] < 8}
        self.ctx = FakeCtx(self.d, 8, INJ)
        self.params = {"cells": R.fit(TestFitAndCurve().rows(), 2026, 2)["cells"],
                       "lam": {"RB|carry_share": {"lam": 0.2}, "RB|share": {"lam": 0.2}}}

    def prof(self, gsis, share, carry):
        return {"gsis": gsis, "team": TEAM, "pos": "RB", "role": {"share": share, "carry_share": carry}}

    def test_fill_in_share_falls_as_first_choice_returns(self):
        ret = R.Returns(self.ctx, self.params)
        adj = ret.adjust(self.prof("X", 0.09, 0.62))
        self.assertIsNotNone(adj)
        self.assertEqual([L["name"] for L in adj["leaders"]], ["A"])
        w = adj["weekly"]
        base = 30 * 0.09 + 20 * 0.62
        self.assertLess(w[17], w[8] + 1e-9)
        self.assertLess(adj["value"], base)
        self.assertGreater(adj["value"], 30 * 0.09 * 0.3 + 20 * 0.16)  # never below his old role
        txt = R.note("Xavier Fill", adj, "RB", 8)
        self.assertEqual(txt, "Role inflated: A on IR, 100% back by Week 15. Carry share 62% → ~25% when he returns.")

    def test_absent_player_counts_his_chance_of_being_back(self):
        ret = R.Returns(self.ctx, self.params)
        adj = ret.adjust(self.prof("A", 0.1, 0.6))
        base = 30 * 0.1 + 20 * 0.6
        self.assertTrue(adj["own"])
        for w, v in adj["weekly"].items():
            self.assertAlmostEqual(v, round(base * adj["own"]["p_back"][w], 1), places=1)
        self.assertIn("Absent:", R.note("A", adj, "RB", 8))

    def test_nothing_changes_without_an_absence(self):
        self.ctx.inp.week = 6
        ret = R.Returns(FakeCtx(_season(USAGE, INJ), 6, INJ), self.params)
        self.assertIsNone(ret.adjust(self.prof("X", 0.03, 0.16)))


class TestNoteWords(unittest.TestCase):
    """The card's absence notes (returns.note): two sentences within the cap, each number once, every
    chance in the page's one wording, and whose share falls kept (review, 2 Dec 2026: "~67% back by
    Week 15, 67% by Week 15, 85% by Week 17" had lost "...'s target share falls from 20% to ~11%")."""

    @staticmethod
    def leader(name, status, during, post, back, **state):
        return {"name": name, "state": {"status": status, "body": "upper", **state}, "p_back": back,
                "split": {"during_share": during, "during_carry_share": during}, "post": {"share": post, "carry_share": post}}

    def held(self, t):
        import model
        self.assertLessEqual(len(t), model.SAY_MAX, t)
        self.assertLessEqual(len(model._sentences(t)), 2, t)
        self.assertNotIn("Rest-of-season", t)
        weeks = re.findall(r"by Week (\d+)", t)
        self.assertEqual(len(weeks), len(set(weeks)), t)             # never the same week twice
        self.assertNotRegex(t, r"~\d+% back|\d in \d")

    def test_role_inflated_says_each_number_once_and_whose_share_falls(self):
        back = {w: 0.5 for w in range(13, 15)} | {15: 0.67, 16: 0.8, 17: 0.85}
        one = {"leaders": [self.leader("Parker Washington", "Out", 0.20, 0.11, back)]}
        t = R.note("Cam Little", one, "WR", 13)
        self.assertEqual(t, "Role inflated: Washington out, 67% back by Week 15. Target share 20% → ~11% when he returns.")
        self.held(t)
        self.assertEqual(R.note("Cam Little", one, "RB", 13),
                         "Role inflated: Washington out, 67% back by Week 15. Carry share 20% → ~11% when he returns.")
        # Two players of one surname: his card names the teammate in full.
        self.assertTrue(R.note("Malik Washington", one, "WR", 13).startswith("Role inflated: Parker Washington out, 67% back"))
        # Once the playoffs are near, the week quoted moves on (never this week's own).
        self.assertIn("out, 85% back by Week 17.", R.note("Cam Little", one, "WR", 15))
        # Two teammates out: the one whose return costs him more share, then the count.
        two = {"leaders": [self.leader("Puka Nacua", "IR", 0.13, 0.11, {15: 0.0, 17: 0.62}),
                           self.leader("Davante Adams", "IR", 0.13, 0.09, {15: 0.41, 17: 0.68})]}
        t = R.note("Konata Mumpfield", two, "WR", 13)
        self.assertEqual(t, "Role inflated: Adams on IR, 41% back by Week 15, and 1 more. Target share 13% → ~9% when he returns.")
        self.held(t)
        # A week he can't be back by (0%) says nothing: the last week instead.
        self.assertEqual(R.note("Konata Mumpfield", {"leaders": two["leaders"][:1]}, "WR", 13),
                         "Role inflated: Nacua on IR, 62% back by Week 17. Target share 13% → ~11% when he returns.")
        three = {"leaders": two["leaders"] + [self.leader("Al Bo", "Doubtful", 0.13, 0.12, {15: 0.9})]}
        self.assertIn("Adams on IR, 41% back by Week 15, and 2 more.", R.note("Konata Mumpfield", three, "WR", 13))
        # Back already: no chance to quote.
        back_now = {"leaders": [self.leader("Kenneth Walker III", "Out", 0.8, 0.19, {}, returned=True, start=12)]}
        self.assertEqual(R.note("Jo Fill", back_now, "RB", 13),
                         "Role inflated: Walker is back (played Week 12). Carry share 80% → ~19% with him.")
        # A long name keeps the share that falls.
        long = {"leaders": [self.leader("Maximilian Featherstonehaugh-Cholmondeley-Smythe", "Out", 0.2, 0.11, back),
                            self.leader("Al Bo", "Out", 0.2, 0.15, back)]}
        t = R.note("Cam Little", long, "WR", 13)
        self.held(t)
        self.assertIn("Target share 20% → ~11% when he returns.", t)
        self.assertIsNone(R.note("Cam Little", {"leaders": []}, "WR", 13))

    def test_absent_says_the_chances_as_they_are_and_nothing_about_value(self):
        own = {"status": "Out", "body": "soft", "missed": 3, "start": 10,
               "p_back": {13: 0.4, 14: 0.55, 15: 0.77, 16: 0.8, 17: 0.9}}
        t = R.note("A", {"own": own}, "RB", 13)
        self.assertEqual(t, "Absent: Out (soft tissue), missed 3 games. 55% back by Week 14, 77% by Week 15.")
        self.held(t)
        slow = {**own, "status": "IR", "missed": 1, "body": "ankle", "p_back": {13: 0.0, 14: 0.1, 15: 0.31, 16: 0.4, 17: 0.45}}
        self.assertEqual(R.note("A", {"own": slow}, "RB", 13), "Absent: IR (ankle), missed 1 game. 31% back by Week 15, 45% by Week 17.")
        late = {**slow, "p_back": {13: 0.0, 14: 0.1, 15: 0.31, 16: 0.52, 17: 0.6}}      # likelier back than not in Week 16
        self.assertEqual(R.note("A", {"own": late}, "RB", 13), "Absent: IR (ankle), missed 1 game. 31% back by Week 15, 52% by Week 16.")
        self.assertEqual(R.note("A", {"own": late}, "RB", 17), "Absent: IR (ankle), missed 1 game. 60% back by Week 17.")
        long = {**own, "body_text": "Right Hamstring - Grade Two Strain With Swelling Around The Knee And The Lower Leg As The Team Reported It"}
        t = R.note("A", {"own": long}, "RB", 13)
        self.held(t)
        self.assertEqual(t, "Absent: Out, missed 3 games. 55% back by Week 14, 77% by Week 15.")   # the injury gives way, never a number


class TestAdjustNoGameMissed(unittest.TestCase):
    """Going into Week 6: A (the lead back) played Week 5 and is Out on the Week 6 report."""

    def setUp(self):
        usage = {k: {w: v for w, v in u.items() if w < 6} for k, u in USAGE.items()}
        self.d = _season(usage, INJ, weeks=range(1, 18))
        self.d.team = {k: v for k, v in self.d.team.items() if k[1] < 6}
        self.params = {"cells": R.fit(TestFitAndCurve().rows() + _zero_rows(), 2026, 2)["cells"],
                       "lam": {"RB|carry_share": {"lam": 0.2}, "RB|share": {"lam": 0.2}}}
        self.ret = R.Returns(FakeCtx(self.d, 6, INJ), self.params)

    def prof(self, gsis, share, carry):
        return {"gsis": gsis, "team": TEAM, "pos": "RB", "role": {"share": share, "carry_share": carry}}

    def test_his_own_weeks_count_his_chance_of_being_back(self):
        adj = self.ret.adjust(self.prof("A", 0.1, 0.6))
        base = 30 * 0.1 + 20 * 0.6
        own = adj["own"]
        self.assertEqual((own["missed"], own["status"], own["start"]), (0, "Out", 6))
        back = own["p_back"]
        self.assertEqual([round(back[w], 2) for w in (6, 7, 8, 9, 10)], [0.0, 0.25, 0.5, 0.75, 1.0])
        for w, v in adj["weekly"].items():
            self.assertAlmostEqual(v, round(base * back[w], 1), places=1)
        self.assertAlmostEqual(adj["weekly"][7], 3.8, places=1)    # not half of 15, and not all of it
        txt = R.note("A", adj, "RB", 6)
        self.assertIn("Ruled out: Out (ankle), no game missed yet", txt)
        self.assertIn("no game missed yet. 50% back by Week 8, 100% by Week 15.", txt)
        # When the 50% week is the first playoff week, the second number is Week 17's, not the same week again.
        late = {**adj, "own": {**adj["own"], "p_back": {w: (0.6 if w >= 15 else 0.2) for w in range(6, 17)} | {17: 0.8}}}
        self.assertIn("yet. 60% back by Week 15, 80% by Week 17.", R.note("A", late, "RB", 6))

    def test_on_a_reserve_list_his_later_weeks_count_nothing(self):
        """Sleeper says IR right after he played Week 5: every week from the one he is ruled out
        of counts 0 (served_curve), the note says so, and his fill-in is still not marked inflated."""
        live = {"A": {"status": "IR", "body": "Ankle"}}
        ret = R.Returns(FakeCtx(self.d, 6, []), self.params, live)
        adj = ret.adjust(self.prof("A", 0.1, 0.6))
        own = adj["own"]
        self.assertEqual((own["missed"], own["status"], own["ir_confirmed"]), (0, "IR", True))
        self.assertEqual(set(own["p_back"].values()), {0.0})
        self.assertEqual(set(adj["weekly"].values()), {0.0})
        self.assertEqual(adj["value"], 0.0)
        self.assertEqual(R.note("A", adj, "RB", 6), "Ruled out: on a reserve list (ankle), no game missed yet; "
                                                    "four games out at least. His later weeks count 0.")
        self.assertIsNone(ret.adjust(self.prof("X", 0.09, 0.62)))
        # The measured curve is there (the fit has it), only not used for him.
        self.assertGreater(ret.model.curve(own)[5], 0.3)
        # The same player listed Out, not on a reserve list: his curve, as before.
        out = R.Returns(FakeCtx(self.d, 6, INJ), self.params, {"A": {"status": "Out", "body": "Ankle"}})
        self.assertGreater(out.adjust(self.prof("A", 0.1, 0.6))["weekly"][8], 5.0)

    def test_a_fill_in_is_not_inflated_by_a_teammate_who_has_missed_no_game(self):
        """No game has been played without A yet, so X's share holds nothing of A's: it is not
        marked inflated and not shrunk for A's return, whatever A's state says."""
        st = self.ret.state("A", TEAM)
        self.assertEqual((st["missed"], st["missed_weeks"]), (0, []))
        gx = self.ret.games("X", TEAM)
        a_played = {g["week"] for g in self.ret.games("A", TEAM) if g["played"]}
        split = R.split_shares(gx, a_played, set(st["missed_weeks"]), st["spell_start"], TEAM)
        self.assertEqual((split["during_games"], split["during_carry_share"], split["during_share"]), (0, None, None))
        self.assertEqual(split["with_games"], 4)
        self.assertFalse(R.is_inflated("RB", split))
        self.assertIsNone(R.post_share(self.params, "RB", "carry_share", split))
        self.assertEqual(self.ret.absent_leaders("X", TEAM, "RB"), [])
        for share, carry in ((0.03, 0.16), (0.09, 0.62)):          # even at a lead back's share
            self.assertIsNone(self.ret.adjust(self.prof("X", share, carry)))

    def test_live_he_played_this_weeks_game_and_is_then_ruled_out(self):
        """A live board in Week 5 after A's game (hurt in it, Sleeper says Out): the state is the
        one going into Week 6, and this week (already played) counts in full."""
        usage = {k: {w: v for w, v in u.items() if w < 6} for k, u in USAGE.items()}
        d = _season(usage, [], weeks=range(1, 18))
        d.team = {k: v for k, v in d.team.items() if k[1] < 5}     # the week-5 game is not in the season file yet
        d.rows = {g: {w: r for w, r in wr.items() if w < 5} for g, wr in d.rows.items()}
        ctx = FakeCtx(d, 5, [])
        ctx.locked_teams = {TEAM}
        ctx.inp.injury_source = "sleeper"
        ctx.inp.player_weeks = [{"player_id": "A", "team": TEAM, "week": "5", "season_type": "REG"}]
        ctx.inp.snaps = []
        live = {"A": {"status": "Out", "body": "Ankle"}}
        st = R.Returns(ctx, self.params, live).state("A", TEAM)
        self.assertEqual((st["missed"], st["status"], st["start"], st["last_played"]), (0, "Out", 6, 5))
        back = R.Returns(ctx, self.params, live).back_by_week(st, TEAM)
        self.assertEqual([round(back[w], 2) for w in (5, 6, 7, 8)], [1.0, 0.0, 0.25, 0.5])
        # Before his game (not locked), the same status is about this week's game.
        ctx.locked_teams = set()
        st = R.Returns(ctx, self.params, live).state("A", TEAM)
        self.assertEqual((st["missed"], st["start"], st["last_played"]), (0, 5, 4))
        # Not a live board (a replay on the nflverse report): never.
        ctx.locked_teams, ctx.inp.injury_source = {TEAM}, "nflverse"
        self.assertEqual(R.Returns(ctx, self.params, live).state("A", TEAM)["start"], 5)


class TestLeaderBackThisWeek(unittest.TestCase):
    """A live board in Week 9 after the team's game: A missed Weeks 6-8 and played Week 9. He is
    not absent any more, and X's recent share (all of it without A) falls as after any return,
    now for certain. Before Dec 2026 A still counted as absent on that board (his own weeks by a
    chance of being back), and with the played-this-week rule alone X's share would not fall at all."""

    def setUp(self):
        usage = {k: {w: v for w, v in u.items() if w < 9} for k, u in USAGE.items()}
        d = _season(usage, INJ, weeks=range(1, 18))
        d.team = {k: v for k, v in d.team.items() if k[1] < 9}
        self.ctx = FakeCtx(d, 9, INJ)
        self.ctx.locked_teams = {TEAM}
        self.ctx.inp.injury_source = "sleeper"
        self.ctx.inp.player_weeks = [{"player_id": g, "team": TEAM, "week": "9", "season_type": "REG"} for g in "AX"]
        self.ctx.inp.snaps = []
        self.params = {"cells": R.fit(TestFitAndCurve().rows() + _zero_rows(), 2026, 2)["cells"],
                       "lam": {"RB|carry_share": {"lam": 0.2}, "RB|share": {"lam": 0.2}}}

    def prof(self, gsis, share, carry):
        return {"gsis": gsis, "team": TEAM, "pos": "RB", "role": {"share": share, "carry_share": carry}}

    def test_he_is_not_absent_and_his_fill_ins_share_falls_for_certain(self):
        ret = R.Returns(self.ctx, self.params)
        self.assertIsNone(ret.state("A", TEAM))
        self.assertIsNone(ret.adjust(self.prof("A", 0.1, 0.6)))    # his own weeks in full
        back = ret.returned("A", TEAM)
        self.assertEqual((back["returned"], back["missed"], back["start"]), (True, 3, 9))
        self.assertIsNone(ret.returned("X", TEAM))
        adj = ret.adjust(self.prof("X", 0.09, 0.62))
        self.assertEqual([(L["name"], L["state"]["returned"]) for L in adj["leaders"]], [("A", True)])
        self.assertEqual(set(adj["leaders"][0]["p_back"].values()), {1.0})
        L = adj["leaders"][0]
        keep = {dim: min(1.0, L["post"][dim] / L["split"][f"during_{dim}"]) for dim in ("share", "carry_share")}
        self.assertAlmostEqual(L["post"]["carry_share"], 0.16 + 0.2 * (L["split"]["during_carry_share"] - 0.16))
        want = round(30 * 0.09 * keep["share"] + 20 * 0.62 * keep["carry_share"], 1)
        self.assertEqual(set(adj["weekly"].values()), {want})      # every week from this one: he is back
        self.assertLess(adj["value"], 30 * 0.09 + 20 * 0.62 - 5)   # well under his share without A
        txt = R.note("Xavier Fill", adj, "RB", 9)
        self.assertEqual(txt, "Role inflated: A is back (played Week 9). Carry share 61% → ~25% with him.")

    def test_only_on_a_live_board_after_his_game(self):
        self.ctx.locked_teams = set()                              # before kickoff: still absent, on his curve
        ret = R.Returns(self.ctx, self.params)
        self.assertEqual(ret.state("A", TEAM)["missed"], 3)
        self.assertIsNone(ret.returned("A", TEAM))
        p = ret.adjust(self.prof("X", 0.09, 0.62))["leaders"][0]["p_back"]
        self.assertLess(p[9], 1.0)

    def test_hurt_again_in_the_game_he_came_back_in(self):
        """Back in Week 9 and ruled out again after it: a new absence with no game missed; his
        own weeks are on that curve from Week 10."""
        ret = R.Returns(self.ctx, self.params, {"A": {"status": "Out", "body": "Ankle"}})
        st = ret.state("A", TEAM)
        self.assertEqual((st["missed"], st["status"], st["start"]), (0, "Out", 10))
        self.assertIsNone(ret.returned("A", TEAM))


class TestWaiversWiring(unittest.TestCase):
    """Quest (BBB WR1, mine) misses Week 4 hurt; free agent Lima's targets jump."""

    def board(self, params):
        usage = {"6": fixtures.USAGE["6"][:3] + [None],
                 "20": fixtures.USAGE["20"][:3] + [(14, 0, .9, 55)]}
        # waivers.status_curves is an lru_cache over returns.load_params: clear it around the patch,
        # or these synthetic parameters (or None) leak into later suites' curves (test_cards_absence).
        import waivers
        waivers.status_curves.cache_clear()
        self.addCleanup(waivers.status_curves.cache_clear)
        with mock.patch.dict(fixtures.USAGE, usage), mock.patch("returns.load_params", return_value=params):
            inp = fixtures.inputs()
            inp.injuries.append({"season": "2026", "week": "4", "team": "BBB", "gsis_id": fixtures.GSIS["6"],
                                 "full_name": "Quest Foxtrot", "position": "WR", "report_primary_injury": "Hamstring",
                                 "report_status": "Out", "practice_status": "Did Not Participate In Practice"})
            inp.sleeper_players["6"].update(injury_status="Out")
            return build_board(inp)

    def test_returns_adjust_targets_and_my_players(self):
        params = {"cells": TestFitAndCurve().rows() and R.fit(TestFitAndCurve().rows(), 2026, 2)["cells"],
                  "lam": {"WR|share": {"lam": 0.2}}}
        b = self.board(params)
        lima = next(t for t in b["waivers"]["targets"] + b["waivers"]["returns_demoted"] if t["name"] == "Free Lima")
        self.assertLess(lima["ros"], lima["ros_before_returns"])
        self.assertIn("Role inflated: Foxtrot out, 100% back by Week 15. Target share 42% → ~27% when he returns.", " ".join(lima.get("notes") or [lima.get("note", "")]))
        quest = next(p for p in b["players"] if p["name"] == "Quest Foxtrot")
        self.assertTrue(any(f["code"] == "returns" for f in quest["flags"]))
        self.assertLess(quest["ros"]["value"], quest["ros"]["before_returns"])
        # Without parameters the waivers view is unchanged.
        plain = self.board(None)
        lima0 = next(t for t in plain["waivers"]["targets"] if t["name"] == "Free Lima")
        self.assertIsNone(lima0["ros_before_returns"])
        self.assertAlmostEqual(lima0["ros"], lima["ros_before_returns"], places=1)


class TestStatusTable(unittest.TestCase):
    """Absence states read statuses through the one status table (returns.listing; second wave,
    reports/helpers_wave2.md), with one documented exception: a string the table doesn't know is
    no injury evidence here, so it never sets or moves a state (the shared rule, questionable,
    would move a return curve)."""

    def setUp(self):
        self.d = _season(USAGE, INJ)

    def state(self, before, injuries, live=None):
        games = player_games(self.d, "A", "A", TEAM, before)
        return R.absence(games, R.Reports(injuries), "A", "A", TEAM, before, "RB", live)

    def test_listing(self):
        want = {AV.OUT: "Out", AV.DOUBTFUL: "Doubtful", AV.QUESTIONABLE: "Questionable",
                AV.LONG_TERM: "IR", AV.NOT_WITH_TEAM: "IR", AV.HEALTHY: None}
        for s, cat in AV.STATUS.items():
            for form in (s, s.lower(), f"{s} (Knee)"):
                self.assertEqual(R.listing(form), want[cat], form)
        for s in ("Day-To-Day", "Personal", "", None):
            self.assertIsNone(R.listing(s), s)

    def test_a_game_day_inactive_reads_as_out(self):
        """The table files INA (nflverse's game-day inactive) as out this week: the same state as Out."""
        for before, inj in ((7, INJ), (6, [])):        # a game missed; no game missed yet
            want = self.state(before, inj, {"status": "Out", "body": "Ankle"})
            self.assertIsNotNone(want)
            self.assertEqual(self.state(before, inj, {"status": "INA", "body": "Ankle"}), want, before)

    def test_report_status_in_any_letter_case(self):
        want = self.state(7, INJ)
        self.assertEqual(want["status"], "Out")
        self.assertEqual(self.state(7, [_inj("A", 6, "OUT")]), want)

    def test_an_unknown_live_string_never_moves_a_state(self):
        for before, inj in ((7, INJ), (6, INJ[:0] + [_inj("A", 6, "Doubtful")])):
            want = self.state(before, inj)
            self.assertIsNotNone(want)
            self.assertEqual(self.state(before, inj, {"status": "Day-To-Day", "body": "Ankle"}), want, before)


if __name__ == "__main__":
    unittest.main()
