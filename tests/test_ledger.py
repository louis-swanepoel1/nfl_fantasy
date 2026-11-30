"""Offline tests for the prediction ledger (scripts/ledger.py)."""
import math
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import ledger  # noqa: E402


def board(exp_a, exp_b, generated="2026-11-26T10:00:00Z"):
    return {"season": 2026, "week": 12, "generated_at": generated, "first_lock_utc": "2026-11-27T01:00:00Z",
            "players": [
                {"id": "a", "name": "Early", "pos": "WR", "kickoff_utc": "2026-11-27T01:00:00Z", "exp_pts": exp_a},
                {"id": "b", "name": "Late", "pos": "RB", "kickoff_utc": "2026-11-30T18:00:00Z", "exp_pts": exp_b}],
            "lineup": [{"slot": "WR", "player_id": "a"}], "late_swap": [], "waivers": None}


def at(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


class Ledger(unittest.TestCase):
    def test_updates_until_kickoff_then_freezes(self):
        with tempfile.TemporaryDirectory() as d:
            ledger.update(board(10.0, 12.0), Path(d), now=at("2026-11-26T10:00:00Z"))
            ledger.update(board(11.0, 12.5, "2026-11-26T20:00:00Z"), Path(d), now=at("2026-11-26T20:00:00Z"))
            # Early's game has started: a later build must not rewrite what we published.
            rec = ledger.update(board(99.0, 13.0, "2026-11-28T10:00:00Z"), Path(d), now=at("2026-11-28T10:00:00Z"))
            self.assertEqual(rec["players"]["a"]["exp_pts"], 11.0)
            self.assertTrue(rec["players"]["a"]["frozen"])
            self.assertEqual(rec["players"]["b"]["exp_pts"], 13.0)
            self.assertFalse(rec["players"]["b"]["frozen"])
            self.assertEqual(ledger.published(Path(d), 2026, 12), {"a": 11.0, "b": 13.0})

    def test_decisions_freeze_at_first_lock(self):
        with tempfile.TemporaryDirectory() as d:
            ledger.update(board(10.0, 12.0), Path(d), now=at("2026-11-26T10:00:00Z"))
            b2 = board(10.0, 12.0, "2026-11-28T10:00:00Z")
            b2["lineup"] = [{"slot": "WR", "player_id": "b"}]
            ledger.update(b2, Path(d), now=at("2026-11-28T10:00:00Z"))  # first lock passed: decisions froze
            rec = ledger.update(b2, Path(d), now=at("2026-11-29T10:00:00Z"))
            self.assertTrue(rec["decisions"]["frozen"])
            # The lineup published before the first lock stands; post-lock builds can't change it.
            self.assertEqual(rec["decisions"]["lineup"], [{"slot": "WR", "player_id": "a"}])

    def test_signals_record_each_scrape_once_with_when_we_saw_it(self):
        sig = {"season": 2026, "week": 13, "experts_date": "2026-11-27", "experts_fetched_at": "2026-11-27T09:00:00Z",
               "ecr": {"a": {"pos": "WR", "wk": 3.5, "ros": 6.0}, "DAL": {"pos": "DEF", "wk": 2.0}},
               "trending": {"a": 120}, "trending_fetched_at": "2026-11-27T09:01:00Z"}
        with tempfile.TemporaryDirectory() as d:
            ledger.update_signals(sig, Path(d), now=at("2026-11-27T09:10:00Z"))
            later = dict(sig, ecr={"a": {"pos": "WR", "wk": 99.0, "ros": 99.0}}, trending={"a": 300},
                         trending_fetched_at="2026-11-28T09:01:00Z")
            rec = ledger.update_signals(later, Path(d), now=at("2026-11-28T09:10:00Z"))
            ledger.update_signals(later, Path(d), now=at("2026-11-28T12:10:00Z"))   # same fetch: no new snapshot
            rec = ledger.load_signals(Path(d), 2026, 13)
            s = rec["ecr"]["2026-11-27"]
            self.assertEqual(s["first_seen"], "2026-11-27T09:10:00Z")    # the first copy stands
            self.assertEqual(s["ranks"]["a"], ["WR", 3.5, 6.0])
            self.assertEqual([t["adds"]["a"] for t in rec["trending"]], [120, 300])
            self.assertEqual(rec["updates"], 3)
            # Usable only for games after the scrape's date and after we first saw it.
            self.assertEqual(ledger.ecr_before(rec, "2026-11-30T18:00:00Z")["a"], ["WR", 3.5, 6.0])
            self.assertEqual(ledger.ecr_before(rec, "2026-11-27T01:00:00Z"), {})   # Thanksgiving: too early

    def test_news_recorded_on_change_with_first_seen(self):
        F = ledger.NEWS_FIELDS
        q = ["Questionable", "Hamstring", None, None, None, None, "RB", 1, 1000, "KC"]
        sig = {"season": 2026, "week": 13, "news": {"r1": q}, "news_fetched_at": "2026-12-02T16:10:00Z"}
        with tempfile.TemporaryDirectory() as d:
            ledger.update_signals(sig, Path(d))
            ledger.update_signals(dict(sig, news_fetched_at="2026-12-02T19:10:00Z"), Path(d))   # unchanged
            cleared = [None, None, None, None, None, None, "RB", 1, 2000, "KC"]
            ledger.update_signals(dict(sig, news={"r1": cleared}, news_fetched_at="2026-12-05T16:10:00Z"), Path(d))
            rec = ledger.load_signals(Path(d), 2026, 13)
            self.assertEqual([e[0] for e in rec["news"]["r1"]], ["2026-12-02T16:10:00Z", "2026-12-05T16:10:00Z"])
            got = ledger.news_before(rec, "r1", "2026-12-04T01:15:00Z")    # Thursday night: still Questionable
            self.assertEqual(got["injury_status"], "Questionable")
            self.assertEqual(set(got), set(F))
            self.assertIsNone(ledger.news_before(rec, "r1", "2026-12-02T16:00:00Z"))   # before we saw anything
            self.assertIsNone(ledger.news_before(rec, "r1", "2026-12-07T18:00:00Z")["injury_status"])   # cleared

    def test_live_news_picks_skill_players_and_prefers_the_fresh_copy(self):
        import features
        players = {"a": {"position": "RB", "team": "KC", "depth_chart_order": 1, "injury_status": None,
                         "news_updated": 1},
                   "b": {"position": "OT", "team": "KC", "depth_chart_order": 1},      # not a fantasy position
                   "c": {"position": "WR", "team": None, "injury_status": "IR"},       # no team
                   "d": {"position": "WR", "team": "DAL"}}                             # no slot, no status, not projected
        fresh = {"a": {"injury_status": "Questionable", "news_updated": 5, "first_name": "x"}}
        got = features.live_news(players, fresh)
        self.assertEqual(set(got), {"a"})
        row = dict(zip(ledger.NEWS_FIELDS, got["a"]))
        self.assertEqual((row["injury_status"], row["news_updated"], row["depth_chart_order"]), ("Questionable", 5, 1))

    def test_main_records_signals_next_to_the_board(self):
        import json
        with tempfile.TemporaryDirectory() as d:
            b = Path(d) / "board.json"
            b.write_text(json.dumps(board(10.0, 12.0)))
            (Path(d) / ledger.SIGNALS_FILE).write_text(json.dumps(
                {"season": 2026, "week": 12, "experts_date": "2026-11-20", "ecr": {"a": {"pos": "WR", "wk": 1.0}}}))
            argv = sys.argv
            sys.argv = ["ledger.py", "update", str(b), str(Path(d) / "led")]
            try:
                ledger.main()
            finally:
                sys.argv = argv
            self.assertIn("2026-11-20", ledger.load_signals(Path(d) / "led", 2026, 12)["ecr"])

    def test_provider_reads_recorded_scrapes(self):
        import ecr_hist
        with tempfile.TemporaryDirectory() as d:
            ledger.update_signals({"season": 2026, "week": 14, "experts_date": "2026-12-04",
                                   "ecr": {"x1": {"pos": "WR", "wk": 2.0}, "x2": {"pos": "WR", "wk": 1.0}}},
                                  Path(d), now=at("2026-12-04T09:00:00Z"))
            e = ecr_hist.provider(cache_dir=Path(d) / "nocache", ledger_dir=Path(d))
            if e is None:
                self.skipTest("no committed ECR history")
            f = e.features("x1", "WR", 2026, "2026-12-06")
            self.assertAlmostEqual(f["ecr_wk_l"], math.log(2))
            self.assertIn("ledger 2026-12-04", e.sources)

    def test_missing_week_is_none(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(ledger.load(Path(d), 2026, 3))
            self.assertEqual(ledger.published(Path(d), 2026, 3), {})


if __name__ == "__main__":
    unittest.main()
