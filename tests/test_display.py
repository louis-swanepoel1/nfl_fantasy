"""Display rules (owner, 4 Dec 2026): a defence shows its nickname, and the Rams read LAR."""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import display  # noqa: E402
import keepers  # noqa: E402
import league_boards as LB  # noqa: E402
from model import player_name  # noqa: E402

TB = {"player_id": "TB", "position": "DEF", "first_name": "Tampa Bay", "last_name": "Buccaneers", "team": "TB"}


sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/assets_skip.py
from assets_skip import needs_assets  # noqa: E402  (private assets: skip with the reason when absent)


def bare_la(obj, path=""):
    """Every place a board shows bare "LA" as a team code (keys, values, "@LA", "vs LA", "LA's")."""
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str) and re.search(r"(?<![A-Za-z0-9])LA(?![A-Za-z0-9])", k):
                out.append(f"{path}/{{{k}}}")
            out += bare_la(v, f"{path}/{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            out += bare_la(v, f"{path}[{i}]")
    elif isinstance(obj, str) and re.search(r"(?<![A-Za-z0-9])LA(?![A-Za-z0-9])", obj):
        out.append(f"{path}={obj}")
    return out


class DefName(unittest.TestCase):
    def test_nickname_only(self):
        self.assertEqual(player_name("TB", TB), "Buccaneers")
        self.assertEqual(display.def_name({"first_name": "Los Angeles", "last_name": "Rams"}), "Rams")

    def test_fallbacks(self):
        self.assertEqual(player_name("TB", {"position": "DEF"}), "TB")
        self.assertEqual(display.def_name({"first_name": "Tampa Bay"}, "TB"), "Tampa Bay")

    def test_other_positions_keep_full_name(self):
        sp = {"position": "WR", "full_name": "Mike Evans", "first_name": "Mike", "last_name": "Evans"}
        self.assertEqual(player_name("2133", sp), "Mike Evans")

    @needs_assets("data/keepers_params.json")
    def test_keepers_row_uses_nickname(self):
        params = json.loads((Path(__file__).resolve().parent.parent / "data" / "keepers_params.json").read_text())
        row = keepers.player_row("TB", 11, TB, [], [], {}, 2026, 12, params)
        self.assertIsNotNone(row)
        self.assertEqual(row["name"], "Buccaneers")


class RamsCode(unittest.TestCase):
    def test_codes_and_text(self):
        b = {"sched": {"games": {"LA": {"14": ["SEA"]}, "SEA": {"14": ["LA"]}}},
             "players": [{"team": "LA", "opp": "@LA", "note": "vs LA", "why": "LA's line allows pressure"}],
             "keep": ["LAC", "LAR", "PLAY", "Lamar", "ALA", "LV", 3, None, {1: "x"}]}
        out = display.page_board(b)
        self.assertEqual(bare_la(out), [])
        self.assertEqual(out["sched"]["games"]["LAR"], {"14": ["SEA"]})
        self.assertEqual(out["sched"]["games"]["SEA"]["14"], ["LAR"])
        self.assertEqual(out["players"][0], {"team": "LAR", "opp": "@LAR", "note": "vs LAR",
                                             "why": "LAR's line allows pressure"})
        self.assertEqual(out["keep"], ["LAC", "LAR", "PLAY", "Lamar", "ALA", "LV", 3, None, {1: "x"}])
        self.assertEqual(b["players"][0]["team"], "LA", "the in-memory board keeps nflverse's code")

    def test_written_boards_show_lar(self):
        b = {"players": [{"team": "LA", "opp": "@LA"}], "sched": {"games": {"LA": {}}}}
        with tempfile.TemporaryDirectory() as d:
            LB.write_board(b, 4, Path(d), None)
            self.assertEqual(bare_la(json.loads((Path(d) / "4.json").read_text())), [])

    def test_build_board_writes_through_page_board(self):
        src = (Path(__file__).resolve().parent.parent / "scripts" / "build_board.py").read_text()
        self.assertIn("json.dumps(page_board(board)", src)


if __name__ == "__main__":
    unittest.main()
