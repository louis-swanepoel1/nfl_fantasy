"""Game weather fill (scripts/game_wx.py, features.game_weather): the Open-Meteo archive fill for played outdoor
games the schedule left blank, domes, the flagged default and the point-in-time forecast log. Offline."""
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import features as F  # noqa: E402
import game_wx as WX  # noqa: E402
import matrix  # noqa: E402

FIX = ROOT / "tests" / "fixtures" / "game_wx" / "archive_buf.json"
NOW = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)


def game(gid, **kw):
    g = {"game_id": gid, "season": "2026", "week": "6", "game_type": "REG", "gameday": "2026-10-11",
         "gametime": "13:00", "roof": "outdoors", "stadium_id": "BUF00", "stadium": "Highmark Stadium",
         "home_score": "24", "away_score": "17", "wind": "", "temp": ""}
    g.update(kw)
    return g


class Isolated(unittest.TestCase):
    """Every test reads its own store and forecast log, never the repo's files."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.patches = [mock.patch.object(WX, "_STORE", {"games": {}, "calibration": None}),
                        mock.patch.object(WX, "_LOG", None),
                        mock.patch.object(WX, "FORECAST_LOG", self.dir / "wx_forecasts.json"),
                        mock.patch.object(WX, "CACHE_FILL", self.dir / "game_wx.json"),
                        mock.patch.object(WX, "FILL_PATH", self.dir / "committed.json")]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()


class Archive(Isolated):
    def test_the_kickoff_hour_is_read_from_the_fixture(self):
        hourly = json.loads(FIX.read_text())["hourly"]
        raw = WX.at_kickoff(hourly, F.kickoff_utc(game("a")))          # 13:00 ET = 17:00 UTC in October
        self.assertEqual((raw["hour"], raw["wind_raw"], raw["temp_f_raw"], raw["rain_mm"]),
                         ("2026-10-11T17:00", 18.4, 50.0, 0.6))

    def test_a_blank_or_absent_hour_is_no_value(self):
        hourly = json.loads(FIX.read_text())["hourly"]
        snf = game("b", gametime="20:20")                                # 00:20 UTC next day: a blank hour
        self.assertIsNone(WX.at_kickoff(hourly, F.kickoff_utc(snf)))
        self.assertIsNone(WX.at_kickoff(hourly, F.kickoff_utc(game("c", gameday="2026-10-20"))))

    def test_the_request_is_the_archive_in_mph_and_utc(self):
        url = WX.archive_url(1.0, 2.0, "2026-10-11", "2026-10-12")
        for part in ("archive-api.open-meteo.com", "wind_speed_10m", "wind_speed_unit=mph", "timezone=UTC",
                     "start_date=2026-10-11", "end_date=2026-10-12"):
            self.assertIn(part, url)

    def test_plan_one_request_per_venue_and_season_and_skips(self):
        gs = [game("a"), game("b", gameday="2026-10-25"), game("dome", roof="dome"), game("closed", roof="closed"),
              game("open", roof="open"), game("unknown", roof=""), game("unplayed", home_score=""),
              game("recent", gameday="2026-12-06"), game("nowhere", stadium_id="ZZZ00", stadium="Nowhere"),
              game("london", stadium_id="JAX00", stadium="Tottenham Hotspur Stadium")]
        reqs = WX.plan(gs, NOW, {})
        by_venue = {r["venue"]: sorted(g["game_id"] for g in r["games"]) for r in reqs}
        self.assertEqual(by_venue, {"BUF00": ["a", "b"], "LON02": ["london"]})   # abroad: the stadium name wins
        buf = next(r for r in reqs if r["venue"] == "BUF00")
        self.assertIn("start_date=2026-10-11", buf["url"])
        self.assertIn("end_date=2026-10-25", buf["url"])
        self.assertEqual(WX.plan(gs, NOW, {"a": {}, "b": {}, "london": {}}), [])

    def test_fill_and_a_quota_stop_keeps_what_was_filled(self):
        body = FIX.read_bytes()
        gs = [game("a"), game("sea", stadium_id="SEA00", stadium="Lumen Field")]
        calls = []

        def fetch(url):
            calls.append(url)
            if len(calls) == 2:
                return b'{"error": true, "reason": "Daily API request limit exceeded."}'
            return body
        store = {"games": {}}
        res = WX.fill(gs, fetch, store, now=NOW)
        self.assertEqual((res["requests"], res["filled"]), (1, 1))
        self.assertIn("limit", res["error"])
        self.assertEqual(store["games"]["a"]["wind_raw"], 18.4)
        self.assertNotIn("sea", store["games"])

    def test_calibration_is_a_line_on_games_with_both(self):
        gs, store = [], {"games": {}}
        for i in range(WX.MIN_CAL):
            x = float(i % 20)
            gs.append(game(f"g{i}", wind=str(1.0 + 1.2 * x), temp=str(2.0 + x)))
            store["games"][f"g{i}"] = {"wind_raw": x, "temp_f_raw": x}
        cal = WX.calibrate(store, gs)
        self.assertAlmostEqual(cal["wind"]["a"], 1.0, places=3)
        self.assertAlmostEqual(cal["wind"]["b"], 1.2, places=3)
        self.assertEqual(cal["wind"]["n"], WX.MIN_CAL)
        few = WX.calibrate({"games": dict(list(store["games"].items())[:5])}, gs)
        self.assertEqual((few["wind"]["a"], few["wind"]["b"]), (0.0, 1.0))     # too few pairs: identity
        self.assertEqual(WX.scaled({"wind_raw": 0.0}, {"wind": {"a": -2.0, "b": 1.0}})["wind"], 0.0)  # never < 0

    def test_refresh_fills_the_cache_file_only_for_missing_games(self):
        gs = [game("a"), game("has", wind="12", temp="40")]
        path = self.dir / "fill.json"
        res = WX.refresh(gs, 2026, fetch=lambda url: FIX.read_bytes(), path=path, now=NOW)
        self.assertEqual(res["filled"], 1)
        self.assertEqual(sorted(json.loads(path.read_text())["games"]), ["a"])


class GameWeather(Isolated):
    def test_history_uses_the_fill_and_the_schedule_wins(self):
        WX._STORE["games"]["a"] = {"wind_raw": 18.4, "temp_f_raw": 50.0, "rain_mm": 0.6, "hour": "x"}
        WX._STORE["calibration"] = {"wind": {"a": 1.0, "b": 1.0, "n": 60}, "temp": {"a": 0.0, "b": 1.0, "n": 60}}
        wx = F.game_weather(game("a"), live=False)
        self.assertEqual((wx["wind"], wx["temp_f"], wx["source"], wx["wind_missing"]),
                         (19.4, 50.0, "Open-Meteo archive", False))
        wx = F.game_weather(game("a", wind="9", temp="61"), live=False)
        self.assertEqual((wx["wind"], wx["source"]), (9.0, "schedule"))

    def test_an_uncalibrated_fill_is_never_served(self):
        # Under MIN_CAL pairs the archive is not on the schedule's scale: the row keeps the flagged default.
        WX._STORE["games"]["a"] = {"wind_raw": 18.4, "temp_f_raw": 50.0, "rain_mm": 0.6, "hour": "x"}
        WX._STORE["calibration"] = {"wind": {"a": 0.0, "b": 1.0, "n": WX.MIN_CAL - 1}}
        wx = F.game_weather(game("a"), live=False)
        self.assertEqual((wx["wind"], wx["source"], wx["wind_missing"]), (8.0, "default", True))
        self.assertEqual(WX.observed(game("a"), require_cal=False)["wind"], 18.4)   # status and check still see it

    def test_domes_and_closed_roofs_have_no_weather_and_are_not_missing(self):
        WX._STORE["games"]["d"] = {"wind_raw": 30.0, "temp_f_raw": 10.0}
        WX._STORE["calibration"] = {"wind": {"a": 0.0, "b": 1.0, "n": 99}}
        for roof in ("dome", "closed"):
            wx = F.game_weather(game("d", roof=roof), live=False)
            self.assertEqual((wx["wind"], wx["source"], wx["wind_missing"]), (0.0, "dome", False))

    def test_a_default_never_passes_as_a_value(self):
        wx = F.game_weather(game("none"), live=False)
        self.assertEqual((wx["wind"], wx["source"], wx["wind_missing"]), (8.0, "default", True))
        WX._STORE["games"]["blank"] = {"wind_raw": None, "temp_f_raw": 50.0}
        self.assertIsNone(WX.observed(game("blank")))
        self.assertTrue(F.game_weather(game("blank"), live=False)["wind_missing"])
        with mock.patch("features.forecast_weather", return_value=None):
            self.assertTrue(F.game_weather(game("x", gameday="2026-12-13"), live=True, now=NOW)["wind_missing"])
        self.assertIn("wind_src", matrix.PACK_KEYS)                    # rows keep where the wind came from

    def test_the_archive_is_never_read_live(self):
        WX._STORE["games"]["a"] = {"wind_raw": 18.4, "temp_f_raw": 50.0}
        WX._STORE["calibration"] = {"wind": {"a": 0.0, "b": 1.0, "n": 99}}
        with mock.patch("features.forecast_weather", return_value=None):
            wx = F.game_weather(game("a"), live=True, now=NOW)
        self.assertEqual(wx["source"], "default")


class PointInTime(Isolated):
    FC = {"wind": 21.0, "temp_f": 33.0, "rain_mm": 0.0, "wind_dir_deg": 270}

    def test_a_forecast_fetched_before_kickoff_is_logged_and_served_after_it(self):
        g = game("k", gameday="2026-12-13")
        ko = F.kickoff_utc(g)
        with mock.patch("features.forecast_weather", return_value=self.FC):
            wx = F.game_weather(g, live=True, now=ko - timedelta(hours=3))
        self.assertEqual(wx["source"], "Open-Meteo forecast")
        later = {**self.FC, "wind": 2.0}
        with mock.patch("features.forecast_weather", return_value=later) as fresh:
            wx = F.game_weather(g, live=True, now=ko + timedelta(hours=1))
        self.assertEqual((wx["wind"], wx["source"]), (21.0, "Open-Meteo forecast (before kickoff)"))
        fresh.assert_not_called()

    def test_a_forecast_fetched_after_kickoff_is_never_logged_or_served(self):
        g = game("k", gameday="2026-12-13")
        ko = F.kickoff_utc(g)
        self.assertFalse(WX.record_forecast(g, self.FC, now=ko + timedelta(minutes=1)))
        self.assertIsNone(WX.pregame_forecast(g))
        # A log record dated at or after kickoff (written by hand or an older build) is ignored.
        WX._log()[WX.forecast_key(g)] = {**self.FC, "fetched": ko.strftime("%Y-%m-%dT%H:%M:%SZ")}
        self.assertIsNone(WX.pregame_forecast(g))
        WX._log()[WX.forecast_key(g)]["fetched"] = (ko - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.assertEqual(WX.pregame_forecast(g)["wind"], 21.0)

    def test_a_late_fetch_without_a_log_is_labelled(self):
        g = game("late", gameday="2026-12-13")
        ko = F.kickoff_utc(g)
        with mock.patch("features.forecast_weather", return_value=self.FC):
            wx = F.game_weather(g, live=True, now=ko + timedelta(hours=1))
        self.assertEqual(wx["source"], "Open-Meteo forecast (after kickoff)")
        self.assertIsNone(WX.pregame_forecast(g))

    def test_one_write_per_forecast_not_per_row(self):
        g = game("k", gameday="2026-12-13")
        ko = F.kickoff_utc(g)
        WX.record_forecast(g, self.FC, now=ko - timedelta(hours=5))
        with mock.patch.object(Path, "write_text") as w:
            self.assertTrue(WX.record_forecast(g, dict(self.FC), now=ko - timedelta(hours=4)))
        w.assert_not_called()
        self.assertTrue(WX.record_forecast(g, {**self.FC, "wind": 9.0}, now=ko - timedelta(hours=3)))
        self.assertEqual(WX.pregame_forecast(g)["wind"], 9.0)

    def test_the_latest_pre_kickoff_forecast_wins(self):
        g = game("k", gameday="2026-12-13")
        ko = F.kickoff_utc(g)
        WX.record_forecast(g, self.FC, now=ko - timedelta(hours=30))
        WX.record_forecast(g, {**self.FC, "wind": 14.0}, now=ko - timedelta(hours=2))
        WX._LOG = None                                                  # read back from the file
        self.assertEqual(WX.pregame_forecast(g)["wind"], 14.0)


if __name__ == "__main__":
    unittest.main()
