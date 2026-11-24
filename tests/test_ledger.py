"""Offline tests for the prediction ledger (scripts/ledger.py)."""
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

    def test_missing_week_is_none(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(ledger.load(Path(d), 2026, 3))
            self.assertEqual(ledger.published(Path(d), 2026, 3), {})


if __name__ == "__main__":
    unittest.main()
