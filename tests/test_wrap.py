"""Offline tests for the weekly wrap (scripts/wrap.py). No network.
    python -m unittest tests.test_wrap -v
"""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import wrap  # noqa: E402


def box(**kw):
    base = {"targets": "6", "target_share": "0.2", "receiving_tds": "0", "rushing_tds": "0",
            "receiving_yards": "60", "carries": "0", "passing_tds": "0", "passing_yards": "0",
            "rushing_yards": "0", "passing_interceptions": "0"}
    base.update({k: str(v) for k, v in kw.items()})
    return base


class Lessons(unittest.TestCase):
    def row(self, **kw):
        r = {"pos": "WR", "played": True, "share": 0.20, "exp_targets": 6.0, "p_play": 1.0}
        r.update(kw)
        return r

    def test_close_call(self):
        self.assertEqual(wrap.lesson(self.row(), 10, 11.5, box(), None, None)["reason"], "close to projection")

    def test_inactive_reports_status_and_chance(self):
        les = wrap.lesson(self.row(played=False, status="Questionable", practice="Limited Participation in Practice",
                                   p_play=0.63), 12, 0, None, None, None)
        self.assertEqual(les["reason"], "inactive")
        self.assertIn("63%", les["text"])
        self.assertIn("questionable", les["text"])

    def test_touchdowns(self):
        les = wrap.lesson(self.row(), 10, 24, box(receiving_tds=2), None, None)
        self.assertEqual(les["reason"], "touchdowns")

    def test_role_change_up_and_down(self):
        up = wrap.lesson(self.row(share=0.18), 10, 25, box(target_share=0.34, targets=12), None, None)
        down = wrap.lesson(self.row(share=0.25), 12, 3, box(target_share=0.10, targets=3), None, None)
        self.assertEqual(up["reason"], "role change")
        self.assertIn("grew", up["watch"])
        self.assertIn("shrank", down["watch"])

    def test_game_script(self):
        les = wrap.lesson(self.row(), 10, 20, box(), {"attempts": "48"}, 34.0)
        self.assertEqual(les["reason"], "game script")
        self.assertIn("48", les["text"])

    def test_qb_lines(self):
        les = wrap.lesson(self.row(pos="QB"), 18, 35, box(passing_tds=4, passing_yards=320), None, None)
        self.assertEqual(les["reason"], "touchdowns")
        self.assertIn("320 passing yards", les["text"])

    def test_kicker_variance(self):
        self.assertEqual(wrap.lesson(self.row(pos="K"), 9, 2, None, None, None)["reason"], "variance")


class Scenarios(unittest.TestCase):
    def test_swaps_find_the_best_bench_option_per_starter(self):
        slots = ["WR", "FLEX"]
        pos = {"a": "WR", "b": "RB", "c": "WR", "d": "TE"}
        names = {k: k.upper() for k in pos}
        actual = {"a": 4, "b": 12, "c": 15, "d": 2}
        out = wrap.swaps(slots, ["a", "b"], ["c", "d"], actual, pos, names)
        self.assertEqual(out[0], {"start": "C", "instead_of": "A", "slot": "WR", "gain": 11.0})
        self.assertTrue(all(x["gain"] > 0 for x in out))

    def test_best_lineup_respects_slots(self):
        lu = wrap.best_lineup(["QB", "WR", "FLEX"], ["q", "w1", "w2", "r"], {"q": 20, "w1": 5, "w2": 9, "r": 8},
                              {"q": "QB", "w1": "WR", "w2": "WR", "r": "RB"})
        self.assertEqual(lu, ["q", "w2", "r"])

    def test_pct(self):
        self.assertEqual(wrap.pct(9.0, 10.0), 10.0)
        self.assertEqual(wrap.pct(11.0, 10.0), -10.0)


class Experiments(unittest.TestCase):
    def fake_eval(self, maes):
        """evaluate() stand-in: chosen MAE per call, in order."""
        calls = iter(maes)

        def ev(U, weeks, season=None, designs=None, choice=None, verbose=False, drop=None):
            m = next(calls)
            per = {p: {"mae": m, "n": 10} for p in wrap.POSITIONS}
            return {"chosen": per, **{d: per for d in (designs or [])}, "sleeper": per, "old": per}
        return ev

    def test_control_must_be_zero(self):
        # 4 baseline calls (2 windows x 2), then control and 4 experiments x 2 windows.
        maes = [5.0, 5.0, 5.0, 5.0] + [5.0, 5.0] + [4.5, 4.5] * 4
        with mock.patch("matrix.evaluate", self.fake_eval(maes)), mock.patch("matrix.load_selection", return_value=({}, {})):
            out = wrap.experiments(object(), 2026, 10)
        training = [x for x in out if x["kind"] == "training"]
        self.assertTrue(all(x["recommend"] for x in training))  # 10% better in both windows
        self.assertNotIn("control", [x["id"] for x in out])

    def test_broken_control_blocks_every_recommendation(self):
        maes = [5.0, 5.0, 5.0, 5.0] + [4.0, 4.0] + [4.5, 4.5] * 4  # control "improves": comparison broken
        with mock.patch("matrix.evaluate", self.fake_eval(maes)), mock.patch("matrix.load_selection", return_value=({}, {})):
            out = wrap.experiments(object(), 2026, 10)
        self.assertFalse(any(x["recommend"] for x in out))
        self.assertFalse(out[0]["valid"])


class Fixture(unittest.TestCase):
    def test_saved_week10_wrap_has_the_page_contract(self):
        w = json.loads((ROOT / "tests" / "data" / "wrap_week10.json").read_text())
        for key in ("week", "lineup", "players", "scenarios", "accuracy", "biggest_misses",
                    "error_by_reason_pct", "experiments", "ideas"):
            self.assertIn(key, w)
        for p in w["players"]:
            self.assertIn("text", p["lesson"])
        for e in w["experiments"]:
            self.assertEqual(set(e["gain_pct"]), {"last 4 weeks", "season so far"})


if __name__ == "__main__":
    unittest.main()
