"""Render index.html in a real browser with several boards (tests/smoke.mjs).

Skips when Node or Playwright is missing, unless REQUIRE_BROWSER=1 (CI sets it,
so a missing browser fails the deploy instead of passing quietly).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import fixtures  # noqa: E402
from model import build_board  # noqa: E402


def _browser_ready() -> bool:
    if not shutil.which("node"):
        return False
    probe = subprocess.run(["node", "-e", "require('playwright')"], cwd=ROOT, capture_output=True)
    return probe.returncode == 0


class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not _browser_ready():
            if os.environ.get("REQUIRE_BROWSER") == "1":
                raise RuntimeError("Node + Playwright are required for the page smoke test")
            raise unittest.SkipTest("Node + Playwright not installed")

    def render(self, board: dict, label: str) -> None:
        with tempfile.TemporaryDirectory() as site:
            shutil.copy(ROOT / "index.html", site)
            (Path(site) / "data").mkdir()
            (Path(site) / "data" / "board.json").write_text(json.dumps(board))
            out = subprocess.run(["node", str(ROOT / "tests" / "smoke.mjs"), site, label],
                                 cwd=ROOT, capture_output=True, text=True, timeout=120)
            self.assertEqual(out.returncode, 0, out.stderr or out.stdout)

    def test_full_board(self):
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.render(b, "full")

    def test_matrix_board(self):
        """A board built with the decision matrix: factor tables, chance of
        playing and the "How players are ranked" card."""
        fake = {pid: {"healthy": 12.0, "p_play": 0.6 if pid == "6" else 1.0, "value": 12.0 * (0.6 if pid == "6" else 1.0),
                      "base": 10.0, "intercept": 9.0, "design": "every factor",
                      "factors": [{"factor": "sleeper", "label": "Sleeper projection", "value": 11.2, "points": 2.4},
                                  {"factor": "wind", "label": "Wind (mph)", "value": 14, "points": -0.6}]}
                for pid in fixtures.MY_ROSTER}
        summary = {"rows": 50000, "choice": {"WR": "all", "QB": "raw_sleeper"},
                   "importance": {"WR": {"design": "every factor; RB/WR/TE share one model",
                                         "factors": [{"factor": "sleeper", "label": "Sleeper projection", "points_per_sd": 3.1}]},
                                  "QB": {"design": "Sleeper's projection as is", "factors": []}}}
        inp = fixtures.inputs()
        inp.matrix = object()
        inp.signals = {"experts": {"1": {"weekly": "WR12", "ros": "WR15", "dynasty": "WR20"}}, "trending": {"20": 4100}}
        inp.wrap = json.loads((ROOT / "tests" / "data" / "wrap_week10.json").read_text())
        with mock.patch("matrix.live", return_value=(fake, summary)):
            b = build_board(inp)
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.render(b, "matrix + wrap")

    def test_waivers_failed_board(self):
        with mock.patch("waivers.build", side_effect=RuntimeError("boom")):
            b = build_board(fixtures.inputs())
        self.render(b, "no-waivers")

    def test_stale_board(self):
        b = build_board(fixtures.inputs())
        b["generated_at"] = (datetime.now(timezone.utc) - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.render(b, "stale")

    def test_live_board_if_built(self):
        live = ROOT / "data" / "board.json"
        if not live.exists():
            self.skipTest("no data/board.json built")
        self.render(json.loads(live.read_text()), "live")


if __name__ == "__main__":
    unittest.main()
