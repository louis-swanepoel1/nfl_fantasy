"""The rain layer (blend_model.RAIN_LAYER_POS, reports/research_rain.md): this week's served number of a back in a
rain game, scaled by a fitted factor. Wired, switched OFF: off is today's numbers exactly. Standard library."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts")]

import blend_live as BL  # noqa: E402
import blend_model as BM  # noqa: E402
import research_rain as R  # noqa: E402


def _model(pos="RB"):
    spec = {"kind": "mean", "members": ["champ", "L2"], "series": "E4", "shift": 0.0}
    return BM.Blend({"pos": pos, "members": {}, "recipes": {"this_week": spec, "later": spec}})


def on(*pos):
    return mock.patch.object(BM, "RAIN_LAYER_POS", tuple(pos))


MEM = {"champ": 10.0, "L2": 14.0}
WET = {"implied": 22.0, "rain_mm": 1.4, "cold": 0.0}


class Off(unittest.TestCase):
    def test_the_switch_is_off(self):
        self.assertEqual(BM.RAIN_LAYER_POS, ())                    # a switch changes on the owner's word

    def test_off_is_todays_numbers(self):
        dry = {k: v for k, v in WET.items() if k != "rain_mm"}
        for pos in ("RB", "WR", "TE"):
            for kind in ("this", "next", "neutral"):
                a = BL.finish(_model(pos), dict(MEM), 10.0, dict(WET), kind)
                b = BL.finish(_model(pos), dict(MEM), 10.0, dict(dry), kind)
                self.assertEqual(a, b, (pos, kind))
                self.assertNotIn("rain_layer", a)
            self.assertEqual(BM.rain_factor(WET, pos), 1.0)
        self.assertEqual(BM.rain_layer(9.0, 10.0, WET, "RB"), (9.0, 10.0, 1.0))


class On(unittest.TestCase):
    def test_factor(self):
        g = BM.RAIN_G["RB"]
        self.assertLess(g, 0.0)
        with on("RB"):
            self.assertAlmostEqual(BM.rain_factor(WET, "RB"), 1.0 + g)
            self.assertEqual(BM.RAIN_MM, 0.1)
            self.assertAlmostEqual(BM.rain_factor({"rain_mm": 0.1}, "RB"), 1.0 + g)              # the cut counts
            for row in ({"rain_mm": 0.09}, {"rain_mm": 0.0}, {}, None, {"rain_mm": None},
                        {"rain_mm": float("nan")}, {"rain_mm": "wet"},
                        {"rain_mm": 3.0, "cold": 1.0}):                                          # snow: measured apart
                self.assertEqual(BM.rain_factor(row, "RB"), 1.0, repr(row))
            for pos in ("WR", "TE", "QB", "K", "DEF"):                                           # only where named
                self.assertEqual(BM.rain_factor(WET, pos), 1.0)
        with on("RB"), mock.patch.dict(BM.RAIN_G, {"RB": -0.9}):
            self.assertAlmostEqual(BM.rain_factor(WET, "RB"), 1.0 - BM.RAIN_CLIP)                # never past the clip

    def test_this_weeks_number_only(self):
        off = BL.finish(_model(), dict(MEM), 10.0, dict(WET), "this")
        with on("RB"):
            got = BL.finish(_model(), dict(MEM), 10.0, dict(WET), "this")
            f = 1.0 + BM.RAIN_G["RB"]
            self.assertAlmostEqual(got["median"], off["median"] * f)
            self.assertAlmostEqual(got["mean"], off["mean"] * f)
            self.assertEqual(got["median_raw"], off["median_raw"])          # the output guard's number is unlayered
            self.assertEqual(got["rain_layer"], round(f, 4))
            for kind in ("next", "neutral"):                                 # a forecast for this week's game only
                self.assertEqual(BL.finish(_model(), dict(MEM), 10.0, dict(WET), kind),
                                 BL.finish(_model(), dict(MEM), 10.0, {"implied": 22.0, "cold": 0.0}, kind))
            dry = BL.finish(_model(), dict(MEM), 10.0, {"implied": 22.0, "cold": 0.0}, "this")
            self.assertEqual(dry, BL.finish(_model(), dict(MEM), 10.0, dict(WET, rain_mm=0.0), "this"))
            self.assertNotIn("rain_layer", dry)                              # a row without rain is never scaled
            self.assertEqual(BL.finish(_model("WR"), dict(MEM), 10.0, dict(WET), "this"),
                             BL.finish(_model("WR"), dict(MEM), 10.0, {"implied": 22.0, "cold": 0.0}, "this"))


class Bands(unittest.TestCase):
    """The research's reading of the archive (standard library): the hours of a game and its band."""
    HOURLY = {"time": [f"2024-11-10T{h:02d}:00" for h in range(16, 24)],
              "precipitation": [0.0, 0.0, 1.2, 2.0, 0.4, 0.6, 0.0, 0.0],
              "snowfall": [0.0] * 8, "temperature_2m": [9.0] * 8}

    def test_game_hours_and_band(self):
        from datetime import datetime, timezone
        raw = R.game_hours(self.HOURLY, datetime(2024, 11, 10, 18, 25, tzinfo=timezone.utc))
        self.assertEqual(raw["hour"], "2024-11-10T18:00")
        self.assertEqual(raw["precip"], [1.2, 2.0, 0.4, 0.6])
        self.assertEqual(R.rate(raw), 1.2)                                   # the hour ending at the kickoff hour
        self.assertAlmostEqual(R.game_rate(raw), 1.0)
        g = {"game_id": "g1", "roof": "outdoors"}
        self.assertEqual(R.band_of_game(g, {"g1": raw}), "moderate")
        self.assertEqual(R.band_of_game(g, {"g1": dict(raw, precip=[0.05, 0, 0, 0])}), "none")
        self.assertEqual(R.band_of_game(g, {"g1": dict(raw, precip=[0.3, 0, 0, 0])}), "light")
        self.assertEqual(R.band_of_game(g, {"g1": dict(raw, precip=[2.5, 0, 0, 0])}), "heavy")
        self.assertEqual(R.band_of_game(g, {"g1": dict(raw, temp_c=[-1.0, None, None, None])}), "snow")
        self.assertEqual(R.band_of_game(g, {}), "unread")                   # never a default
        self.assertEqual(R.band_of_game({"game_id": "g1", "roof": "dome"}, {}), "indoor")
        self.assertEqual(R.band_of_game({"game_id": "g1", "roof": "open"}, {"g1": raw}), "unread")
        self.assertIsNone(R.game_hours(self.HOURLY, datetime(2024, 11, 10, 22, 0, tzinfo=timezone.utc)))

    def test_weather_text(self):
        self.assertTrue(R.text_wet("Light Rain Temp: 50 F, Wind: 5 mph"))
        self.assertFalse(R.text_wet("Sunny Temp: 70 F"))
        self.assertIsNone(R.text_wet("Temp: 70 F, Humidity: 40%"))
        self.assertIsNone(R.text_wet("Cloudy, 40% chance of rain Temp: 60 F"))


if __name__ == "__main__":
    unittest.main()
