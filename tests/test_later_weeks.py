"""scripts/later_weeks.py: RB/WR/TE weeks after next (offline, synthetic; stdlib only)."""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import later_weeks as LW  # noqa: E402
import own_model as OM  # noqa: E402


def row(**kw):
    """A matrix factor row as matrix.week_rows writes it (total stored as total - 44, li as a log ratio)."""
    imp, week_avg = 27.0, 22.5
    r = {"pos": "WR", "season": 2026, "week": 12, "team": "LAC", "implied": imp, "opp_implied": 20.0,
         "spread": 7.0, "total": 3.0, "li": math.log(imp / week_avg), "opp_allowed": 1.12, "snap4": 0.85,
         "snap_x_imp": 0.85 * imp, "opp_x_imp": 0.2 * imp, "om_xpts_cq": 12.0, "om_xpts_imp_cq": 12.0 * imp / 22.0,
         "om_xpts_imp_q": 11.0 * imp / 22.0, "vol": 13.4, "wind": 12.0, "cold": 1.0, "short_rest": 1.0,
         "recent": 15.2, "sleeper": 14.0}
    r.update(kw)
    return r


class NeutralRow(unittest.TestCase):
    def test_game_inputs_neutral(self):
        r = row()
        n = LW.neutral_row(r)
        self.assertEqual((n["implied"], n["spread"], n["total"], n["opp_allowed"]), (22.0, 0.0, 0.0, 1.0))
        self.assertAlmostEqual(n["opp_implied"], 22.0)
        # li: log of 22 over the same week's average (recovered from the row's implied and li)
        self.assertAlmostEqual(n["li"], math.log(22.0 / 22.5), places=9)
        self.assertAlmostEqual(n["snap_x_imp"], 0.85 * 22.0)
        self.assertAlmostEqual(n["opp_x_imp"], 0.2 * 22.0)
        self.assertAlmostEqual(n["om_xpts_imp_cq"], 12.0)
        self.assertAlmostEqual(n["om_xpts_imp_q"], 11.0)

    def test_rest_of_row_kept_and_input_untouched(self):
        r = row()
        before = dict(r)
        n = LW.neutral_row(r)
        self.assertEqual(r, before)                      # a copy: the board's row is unchanged
        for k in ("vol", "wind", "cold", "short_rest", "recent", "snap4", "om_xpts_cq", "sleeper"):
            self.assertEqual(n[k], r[k], k)

    def test_missing_fields(self):
        n = LW.neutral_row({"pos": "RB", "vol": 9.0})
        self.assertEqual(n["implied"], 22.0)
        self.assertAlmostEqual(n["li"], 0.0)             # no week average known: 22
        self.assertNotIn("snap_x_imp", n)                 # own_model.value fills it from snap4 x implied
        self.assertAlmostEqual(OM.value(n, "snap_x_imp"), OM.value(n, "snap4") * 22.0)
        self.assertAlmostEqual(OM.value(LW.neutral_row({"snap4": 0.5}), "snap_x_imp"), 11.0)

    def test_neutral_through_own_model(self):
        """own_model reads the neutral inputs (and never Sleeper's projection)."""
        n = LW.neutral_row(row())
        names = OM.FEATURES["WR"]
        x = dict(zip(names, OM.vector(n, names)))
        self.assertEqual((x["implied"], x["spread"], x["total"], x["opp_allowed"]), (22.0, 0.0, 0.0, 1.0))
        self.assertEqual(x["vol"], 13.4)

    def test_neutral_lowers_a_good_game(self):
        """With a model that likes implied points, a big favourite's neutral value is lower."""
        names = ["implied", "vol"]
        m = {"pos": "WR", "names": names, "mu": [22.0, 10.0], "sd": [3.0, 4.0], "beta": [12.0, 1.5, 3.0],
             "offsets": {}}
        r = row()
        v, _ = OM.predict(m, r)
        vn, _ = OM.predict(m, LW.neutral_row(r))
        self.assertLess(vn, v)
        self.assertAlmostEqual(v - vn, 1.5 * (27.0 - 22.0) / 3.0, places=6)


class LaterValue(unittest.TestCase):
    def test_average(self):
        self.assertEqual(LW.NEXT_WEIGHT, 0.5)              # the tested weight
        self.assertAlmostEqual(LW.later_value(14.0, 10.0), 12.0)

    def test_fallbacks(self):
        self.assertAlmostEqual(LW.later_value(None, 10.0, 12.0), 11.0)   # next week a bye: this week's level
        self.assertAlmostEqual(LW.later_value(14.0, None, 12.0), 14.0)   # no neutral: next week held
        self.assertAlmostEqual(LW.later_value(None, None, 12.0), 12.0)
        self.assertAlmostEqual(LW.later_value(None, 9.0), 9.0)
        self.assertIsNone(LW.later_value(None, None, None))


class Weekly(unittest.TestCase):
    def test_later_weeks_replaced(self):
        cur = {12: 15.0, 13: 16.2, 14: None, 15: 21.0, 16: 5.0, 17: 30.0}
        out = LW.weekly(cur, 12, next_v=16.2, neutral_v=13.0, level_v=15.0)
        self.assertEqual(out[12], 15.0)                   # this week: as the board has it
        self.assertEqual(out[13], 16.2)                   # next week: our model on that game
        self.assertIsNone(out[14])                        # bye
        self.assertEqual([out[w] for w in (15, 16, 17)], [14.6, 14.6, 14.6])

    def test_volume_model_week_moves_ignored(self):
        """Breaking the rule (carrying the volume model's week-to-week moves) must fail: weeks after
        next don't depend on the board's old values, only on whether he has a game."""
        a = LW.weekly({12: 15.0, 13: 16.0, 14: 3.0, 15: 40.0}, 12, 16.0, 12.0)
        b = LW.weekly({12: 15.0, 13: 16.0, 14: 30.0, 15: 4.0}, 12, 16.0, 12.0)
        self.assertEqual((a[14], a[15]), (b[14], b[15]))
        self.assertEqual(a[14], 14.0)

    def test_string_keys_and_nothing_to_use(self):
        cur = {"12": 15.0, "13": 16.0, "14": 12.0}
        out = LW.weekly(cur, 12, 16.0, 12.0)
        self.assertEqual(out, {"12": 15.0, "13": 16.0, "14": 14.0})
        self.assertEqual(LW.weekly(cur, 12, None, None, None), cur)

    def test_last_week_of_season(self):
        self.assertEqual(LW.weekly({16: 10.0, 17: 11.0}, 16, 11.0, 9.0), {16: 10.0, 17: 11.0})
        self.assertEqual(LW.weekly({17: 10.0}, 17, None, 9.0, 10.0), {17: 10.0})


def _has_numpy() -> bool:
    try:
        import numpy  # noqa: F401
    except ImportError:
        return False
    return True


@unittest.skipUnless(_has_numpy(), "the research harness needs numpy")
class ResearchUsesTheShippedFunction(unittest.TestCase):
    def test_adopted_is_later_value(self):
        import research_later_weeks as R
        r = {"L": 12.0, "N": 16.0, "neutral": 10.0, "direct": 15.0, "Vw": 8.0, "V0": 10.0, "V1": 9.0}
        m = R.methods(r)
        self.assertAlmostEqual(m["adopted"], LW.later_value(16.0, 10.0, 12.0))
        self.assertAlmostEqual(m["live"], 8.0 * 1.2)      # skill_ros x matrix.scale, as the board had it
        self.assertAlmostEqual(R.methods({**r, "N": None})["adopted"], 11.0)


if __name__ == "__main__":
    unittest.main()
