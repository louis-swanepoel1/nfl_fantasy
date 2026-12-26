"""derived_mategap: the Stage 2 vacated-usage lean sits behind a switch that is off (offline, standard library)."""
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import derived_mategap as D  # noqa: E402


class DerivedMategapTest(unittest.TestCase):
    def test_committed_file_is_off(self):
        self.assertEqual(D.ON, frozenset())
        src = (ROOT / "scripts" / "derived_mategap.py").read_text()
        self.assertRegex(src, re.compile(r"^ON = frozenset\(\)$", re.M))

    def test_off_returns_served_exactly(self):
        for served, v in ((7.3, 20.0), (0.0, 5.0), (12.25, 0.0)):
            for pos in ("WR", "TE", "RB"):
                for seat in ("standin", "top1"):
                    for since in (None, 1, 2, 5):
                        self.assertEqual(D.lean(served, v, pos, seat, since), served)

    def test_derived_values(self):
        self.assertEqual(D.W, 0.1)
        self.assertEqual(D.CELLS, frozenset({("standin", "WR", 1), ("standin", "TE", 1)}))

    def test_on_matches_formula_on_open_cells_only(self):
        with mock.patch.object(D, "ON", frozenset({"MATE_GAP"})):
            v = D.v_number(0.08, 0.04, 32.0, 1.75)
            self.assertAlmostEqual(v, 0.12 * 32.0 * 1.75)
            for pos in ("WR", "TE"):
                self.assertAlmostEqual(D.lean(4.0, v, pos, "standin", 1), 0.9 * 4.0 + 0.1 * v)
                self.assertEqual(D.lean(4.0, v, pos, "standin", 2), 4.0)      # 2nd game: closed cell
                self.assertEqual(D.lean(4.0, v, pos, "top1", 1), 4.0)         # promoted starter: closed cell
                self.assertEqual(D.lean(4.0, v, pos, "standin", None), 4.0)   # no key man out
            self.assertEqual(D.lean(4.0, v, "RB", "standin", 1), 4.0)
            self.assertEqual(D.lean(0.5, -40.0, "WR", "standin", 1), 0.0)     # floored at 0
            self.assertEqual(D.lean(4.0, None, "WR", "standin", 1), 4.0)

    def test_breaking_the_rule_fails(self):
        """A lean that ignored the switch, or the cell, would move a number this test pins."""
        with mock.patch.object(D, "ON", frozenset()):
            self.assertEqual(D.lean(4.0, 10.0, "WR", "standin", 1), 4.0)
        with mock.patch.object(D, "ON", frozenset({"MATE_GAP"})), mock.patch.object(D, "W", 0.5):
            self.assertAlmostEqual(D.lean(4.0, 10.0, "WR", "standin", 1), 7.0)


if __name__ == "__main__":
    unittest.main()
