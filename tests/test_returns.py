"""Return timelines, first choices and roles after a return (scripts/returns.py).

Offline: synthetic seasons only, no network.
"""
from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import fixtures  # noqa: E402
import returns as R  # noqa: E402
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

    def test_not_absent_when_he_played_last(self):
        self.assertIsNone(self.state(6))
        self.assertIsNone(self.state(10))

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
        self.assertIn("Role inflated: A", txt)
        self.assertIn("Fill's carry share falls from 62%", txt)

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


class TestWaiversWiring(unittest.TestCase):
    """Quest (BBB WR1, mine) misses Week 4 hurt; free agent Lima's targets jump."""

    def board(self, params):
        usage = {"6": fixtures.USAGE["6"][:3] + [None],
                 "20": fixtures.USAGE["20"][:3] + [(14, 0, .9, 55)]}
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
        self.assertIn("Role inflated: Quest Foxtrot", " ".join(lima.get("notes") or [lima.get("note", "")]))
        quest = next(p for p in b["players"] if p["name"] == "Quest Foxtrot")
        self.assertTrue(any(f["code"] == "returns" for f in quest["flags"]))
        self.assertLess(quest["ros"]["value"], quest["ros"]["before_returns"])
        # Without parameters the waivers view is unchanged.
        plain = self.board(None)
        lima0 = next(t for t in plain["waivers"]["targets"] if t["name"] == "Free Lima")
        self.assertIsNone(lima0["ros_before_returns"])
        self.assertAlmostEqual(lima0["ros"], lima["ros_before_returns"], places=1)


if __name__ == "__main__":
    unittest.main()
