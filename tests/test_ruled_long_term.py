"""Ruled long-term by the words (owner, 3 Dec 2026: a receiver Out with "Knee - Meniscus" and the
note "Surgery" after playing his team's last game was read as hurt in that game and given about 1
in 2 to play). status.ruled_long_term reads Sleeper's injury_status, injury_body_part and
injury_notes (and the report's text): a surgery, a reserve list, the season or weeks make the Out a
ruling, so he is never "hurt in the game just played" (returns.ruled_out_state, Returns.hurt_curve,
matrix.hurt_this_week, model.hurt_pending). A body part alone stays a knock.
Offline, synthetic (the hurt fixtures of test_hurt_last_game and test_hurt_this_week).
"""
from __future__ import annotations

import inspect
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import matrix as M  # noqa: E402
import model  # noqa: E402
import returns as R  # noqa: E402
import status as AV  # noqa: E402
import suggestions as SG  # noqa: E402
from test_hurt_last_game import EARLY, KNEE, _ctx, _params  # noqa: E402
from test_returns import TEAM  # noqa: E402

SURGERY = {"A": {"status": "Out", "body": "Knee - Meniscus", "notes": "Surgery"}}


class TestWords(unittest.TestCase):
    def test_long_term_phrasings(self):
        out, res = AV.OUT, AV.LONG_TERM
        cases = [
            (("Out", "Knee - Meniscus", "Surgery"), out),
            (("Out", "Knee - Meniscus Surgery"), out),
            (("Out", "Hamstring", "Expected to miss multiple weeks"), out),
            (("Out", "Ankle", "Out 2-4 weeks"), out),
            (("Out", "Ankle", "Placed on IR"), res),
            (("Out", "Ankle", "Moved to injured reserve"), res),
            (("Out", "Knee", "Designated to return"), res),
            (("Out", "ACL", "Season-ending"), res),
            (("Doubtful", "Knee", "Out for the season"), res),
            (("IR", "Knee"), res),
        ]
        for texts, want in cases:
            self.assertEqual(AV.ruled_long_term(*texts), want, texts)

    def test_a_knock_stays_a_knock(self):
        for texts in [("Out", "Knee"), ("Out", "Knee - Meniscus"), ("Out", "Concussion", ""), ("Doubtful", None, None),
                      ("Out", "Knee", "Avoided surgery"), ("Out", "Knee", "No surgery needed"),
                      ("Out", "Irritation"), ("Out", "Hip", "Week-to-week"), ("Out", "Knee", "Season-high 9 targets")]:
            self.assertIsNone(AV.ruled_long_term(*texts), texts)


class TestState(unittest.TestCase):
    def state(self, live):
        return R.Returns(_ctx((), EARLY), _params(), live).state("A", TEAM)

    def test_surgery_after_playing_is_out_not_hurt(self):
        st = self.state(SURGERY)
        self.assertEqual((st["status"], st["missed"], R.cell_root(st)), ("Out", 0, R.ROOT_NONE_MISSED))
        # The same knee with no word of surgery: hurt in the game, as before.
        self.assertEqual(self.state(KNEE)["status"], R.HURT)
        self.assertEqual(self.state({"A": {"status": "Out", "body": "Knee - Meniscus", "notes": None}})["status"], R.HURT)

    def test_weeks_is_out_and_reserve_words_are_a_reserve_list(self):
        self.assertEqual(self.state({"A": {"status": "Out", "body": "Hamstring", "notes": "Multiple weeks"}})["status"], "Out")
        for note in ("Placed on IR", "Season-ending", "Designated to return"):
            st = self.state({"A": {"status": "Out", "body": "Knee", "notes": note}})
            self.assertEqual((st["status"], st["ir_served"], st["ir_confirmed"]), ("IR", 0, True), note)
            self.assertEqual(R.served_curve(R.ReturnModel(_params()), st)[:4], [0.0] * 4)

    def test_the_fallback_curve_and_this_weeks_chance(self):
        ret = R.Returns(_ctx((), EARLY), _params(), {})
        self.assertIsNotNone(ret.hurt_curve("A", TEAM, "QB", "Knee", status="Out"))
        self.assertIsNone(ret.hurt_curve("A", TEAM, "QB", "Knee", status="Out", notes="Surgery"))
        self.assertIsNone(ret.hurt_curve("A", TEAM, "QB", "Knee - Meniscus Surgery", status="Out"))
        self.assertIsNone(ret.this_week_hurt("A", TEAM, "QB", "Out", "Knee", "Surgery"))

    def test_live_statuses_carry_the_notes(self):
        ctx = SimpleNamespace(cur=SimpleNamespace(gsis_for=lambda sp: sp["gsis_id"]))
        live = R.live_statuses(ctx, {"s1": {"position": "WR", "team": "WAS", "gsis_id": "A", "injury_status": "Out",
                                            "injury_body_part": "Knee - Meniscus", "injury_notes": "Surgery"}})
        self.assertEqual(live["A"]["notes"], "Surgery")


class TestMatrixAndLineup(unittest.TestCase):
    def rows(self):
        return [{"gsis": "A", "team": TEAM, "pos": "WR", "sleeper_id": "s1", "status": "Out", "p_play": 0.0},
                {"gsis": "X", "team": TEAM, "pos": "WR", "sleeper_id": "s2", "status": None, "p_play": 1.0}]

    def players(self, notes):
        return {"s1": {"player_id": "s1", "gsis_id": "A", "full_name": "A", "position": "WR", "team": TEAM,
                       "injury_status": "Out", "injury_body_part": "Knee - Meniscus", "injury_notes": notes},
                "s2": {"player_id": "s2", "gsis_id": "X", "full_name": "X", "position": "WR", "team": TEAM}}

    def hook(self, rows, players):
        with mock.patch.object(R, "load_params", return_value=_params()):
            return M.hurt_this_week(_ctx(), rows, players)

    def test_surgery_stays_out_this_week(self):
        rows = self.rows()
        self.assertEqual(self.hook(rows, self.players("Surgery")), 0)
        self.assertEqual((rows[0]["p_play"], rows[0].get("p_basis")), (0.0, None))
        card = {"p_play": rows[0]["p_play"], "p_basis": rows[0].get("p_basis"),
                "injury": {"status": "Out"}, "bye": False, "on_ir": False}
        self.assertFalse(model.hurt_pending(card))
        self.assertFalse(model._available(card))
        # Without the note he is hurt in the game: in doubt, available to the lineup.
        rows = self.rows()
        self.assertEqual(self.hook(rows, self.players(None)), 1)
        self.assertEqual(rows[0]["p_basis"], "hurt")
        self.assertGreater(rows[0]["p_play"], 0)

    def test_teammates_read_him_as_out_like_any_teammate_ruled_out(self):
        """own_model's teammate shares (pro-rata and conditional) read the rows' p_play before the hook
        moves anyone (week_rows), and the board's rule 3 out_now reads Sleeper's status: he is out for
        his teammates in both, the same as any teammate ruled out (Out on the report or on Sleeper)."""
        src = inspect.getsource(M.week_rows)
        self.assertLess(src.index("merge_live_report("), src.index("rows_out_now("))
        self.assertLess(src.index("own_model.add_fields(rows"), src.index("hurt_this_week("))
        sp = {"s1": {"team": "T0", "injury_status": "Out", "injury_body_part": "Knee - Meniscus", "injury_notes": "Surgery"},
              "s2": {"team": "T0", "injury_status": "Out", "injury_body_part": "Ankle"}}
        inp = SimpleNamespace(injury_source="sleeper", sleeper_players=sp, id_map={"s1": "A", "s2": "B"}, week=13)
        d = SimpleNamespace(by_team_week={("T0", 12): [{"player_id": "A"}, {"player_id": "B"}]})
        self.assertEqual(model.out_now_from_statuses(inp, d), {"A", "B"})
        # The merged status (report not out yet, Sleeper Out) is what rows_out_now reads.
        rep = M.merge_live_report({}, {"s1": sp["s1"]}, {"s1": "A"})
        self.assertEqual(rep["A"][0], "Out")

    def test_one_hurt_pending_rule(self):
        self.assertIs(inspect.getsource(SG.hurt_pending).count("from model import hurt_pending"), 1)
        for card in ({"p_basis": "hurt", "p_play": 0.4}, {"p_basis": "hurt", "p_play": 0}, {"p_play": 0.4}):
            self.assertEqual(SG.hurt_pending(card), model.hurt_pending(card))


if __name__ == "__main__":
    unittest.main()
