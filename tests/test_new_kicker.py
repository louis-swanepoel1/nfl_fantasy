"""A newly signed kicker is his team's kicker (owner, 15 Dec 2026: "If they switch kickers, it's done.
This new guy's playing. He's the kicker."). kdef.team_kickers, the K free-agent pool (waivers.kdef_pool)
and the matrix's K rows (matrix.week_rows). Offline, synthetic. reports/new_kicker_fix.md.
    python -m unittest tests.test_new_kicker -v
"""
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import fixtures  # noqa: E402
import kdef  # noqa: E402
from model import build_board  # noqa: E402


def sp(pid, team, status="Active", injury=None, depth=None):
    return {"player_id": pid, "full_name": f"Kicker {pid}", "position": "K", "team": team, "status": status,
            "injury_status": injury, "depth_chart_order": depth}


GSIS = {"old": "g-old", "new": "g-new", "c": "g-c", "d": "g-d", "e": "g-e", "f": "g-f"}


def counted(players, week=14, kicks=None):
    return kdef.team_kickers(players, week, kicks or {}, lambda p: GSIS.get(p["player_id"]))


class TeamKickers(unittest.TestCase):
    def test_new_kicker_replaces_a_ruled_out_one(self):
        players = {"old": sp("old", "KC", injury="Out"), "new": sp("new", "KC")}
        got = counted(players, kicks={"g-old": {11: "KC", 12: "KC", 13: "KC"}})
        self.assertEqual(got, {"new": "KC"})

    def test_new_kicker_replaces_one_on_a_reserve_list_or_released(self):
        for old in (sp("old", "KC", status="Injured Reserve"), sp("old", None)):
            got = counted({"old": old, "new": sp("new", "KC")}, kicks={"g-old": {13: "KC"}})
            self.assertEqual(got, {"new": "KC"})

    def test_backup_behind_a_healthy_kicking_starter_is_not(self):
        players = {"c": sp("c", "BUF"), "d": sp("d", "BUF")}
        got = counted(players, kicks={"g-c": {12: "BUF", 13: "BUF"}})
        self.assertEqual(got, {"c": "BUF"})

    def test_two_candidates_depth_chart_first_wins(self):
        players = {"old": sp("old", "KC", injury="Out"), "e": sp("e", "KC", depth=1), "f": sp("f", "KC")}
        got = counted(players, kicks={"g-old": {13: "KC"}, "g-f": {2: "KC"}})
        self.assertEqual(got, {"e": "KC"})

    def test_two_candidates_then_latest_kick_then_stable_id(self):
        players = {"e": sp("e", "KC"), "f": sp("f", "KC")}
        self.assertEqual(counted(players, kicks={"g-e": {2: "KC"}, "g-f": {5: "KC"}}), {"f": "KC"})
        self.assertEqual(counted(players), {"e": "KC"})                       # no kicks: the lower id
        self.assertEqual(counted(dict(reversed(list(players.items())))), {"e": "KC"})   # order-free

    def test_a_kick_for_another_team_is_not_recent_for_this_one(self):
        players = {"c": sp("c", "BUF"), "new": sp("new", "BUF")}
        got = counted(players, kicks={"g-c": {13: "BUF"}, "g-new": {13: "MIA"}})
        self.assertEqual(got, {"c": "BUF"})


class Newcomers(unittest.TestCase):
    """Only a team with no counted kicker who kicked for it recently reads a newcomer at the incumbent's
    rate: never two kickers of one team at that rate (review, 15 Dec 2026)."""

    def fresh(self, players, kicks, week=14):
        gs = lambda p: GSIS.get(p["player_id"])
        tk = kdef.team_kickers(players, week, kicks, gs)
        return tk, kdef.newcomers(tk, players, week, kicks, gs)

    def test_signed_after_a_ruled_out_kicker_is_a_newcomer(self):
        tk, fresh = self.fresh({"old": sp("old", "KC", injury="Out"), "new": sp("new", "KC")}, {"g-old": {13: "KC"}})
        self.assertEqual((tk, fresh), ({"new": "KC"}, {"new"}))

    def test_depth_first_beside_a_kicking_fill_in_is_not(self):
        # A starter back from a reserve list (depth 1, last kick week 6) while the fill-in who kicked
        # weeks 11-13 is still on the roster: both may count for the pool, but only one is incumbent.
        players = {"e": sp("e", "KC", depth=1), "f": sp("f", "KC")}
        tk, fresh = self.fresh(players, {"g-e": {6: "KC"}, "g-f": {11: "KC", 12: "KC", 13: "KC"}})
        self.assertEqual(tk, {"e": "KC", "f": "KC"})
        self.assertEqual(fresh, set())


class MatrixRows(unittest.TestCase):
    def test_newcomer_reads_the_incumbents_rate_not_displaced(self):
        from test_kdef import model_for, season_pw
        seasons = {y: season_pw(cut_week=4 + (y % 5)) for y in range(2020, 2026)}
        seasons[2026] = season_pw(cut_week=13)
        km = model_for(seasons, 2026, week=14)
        # A newly signed kicker never kicked T's latest game: "displaced" without the newcomer flag.
        self.assertLess(km.p_active("NEW", "T", 14), 0.3)
        self.assertEqual(km.p_active("NEW", "T", 14, newcomer=True), round(km.active["incumbent"]["rate"], 3))

    def test_week_rows_adds_newcomers_and_zeroes_a_ruled_out_kicker(self):
        """matrix.week_rows' K branch (live): team_kickers' newcomers get a row on their new team at the
        incumbent's rate; a kicker the merged report rules out is 0, so his team's game counts once."""
        import inspect
        import matrix as M
        src = inspect.getsource(M.week_rows)
        self.assertIn("kdef.team_kickers(sleeper_players, w, kw, km._gsis)", src)
        self.assertIn("km.p_active(gsis, team, w, newcomer=spid in fresh)", src)
        self.assertIn("kdef.newcomers(team_k, sleeper_players, w, kw, km._gsis)", src)
        self.assertIn("AV.is_out_now(report.get(gsis, (None, None))[0]) or (", src)
        self.assertIn("kdef.gone_from(sleeper_players.get(spid or \"\"), team)", src)
        self.assertIn("p_k = 0.0 if live and out_k else km.p_active(gsis, team, w)", src)

    def test_a_kicker_listed_elsewhere_or_released_is_gone(self):
        self.assertTrue(kdef.gone_from(sp("c", "MIA"), "BUF"))
        self.assertTrue(kdef.gone_from(sp("c", None), "BUF"))
        self.assertFalse(kdef.gone_from(sp("c", "BUF"), "BUF"))
        self.assertFalse(kdef.gone_from(sp("c", "LAR"), "LA"))       # Sleeper's abbreviation
        self.assertFalse(kdef.gone_from(None, "BUF"))                # unknown to Sleeper: no evidence


class FreeAgentPool(unittest.TestCase):
    """The fixture's team BBB: its kicker (22, a free agent) is ruled out; a newly signed kicker (40) with
    no kick for anyone is listed by Sleeper on BBB. A second unsigned-to-any-kick kicker (41) sits
    behind AAA's healthy, kicking starter (10, mine)."""

    @classmethod
    def setUpClass(cls):
        import blend_live
        import tempfile
        cls._d = tempfile.TemporaryDirectory()
        off = Path(cls._d.name) / "blend_switch.json"
        off.write_text('{"positions": {"RB": false, "WR": false, "TE": false}}')
        with mock.patch.object(blend_live, "SWITCH", off):
            inp = fixtures.inputs()
            sps = inp.sleeper_players
            sps["22"].update(injury_status="Out", injury_body_part="Groin")
            sps["40"] = {**sp("40", "BBB"), "full_name": "Newly Signed", "first_name": "Newly", "last_name": "Signed"}
            sps["41"] = {**sp("41", "AAA"), "full_name": "Spare Leg", "first_name": "Spare", "last_name": "Leg"}
            cls.k = build_board(inp)["waivers"]["kicker"]

    @classmethod
    def tearDownClass(cls):
        cls._d.cleanup()

    def rows(self):
        return {c["player_id"]: c for c in self.k["stream"] + self.k["pivot"]}

    def test_new_kicker_is_in_the_pool_with_a_value(self):
        r = self.rows().get("40")
        self.assertIsNotNone(r, self.k)
        self.assertGreater(r["ros"], 0)
        self.assertTrue(r["this_week"] is None or r["this_week"] > 0)

    def test_backup_behind_a_kicking_starter_is_not(self):
        self.assertNotIn("41", self.rows())


if __name__ == "__main__":
    unittest.main()
