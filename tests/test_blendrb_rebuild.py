"""RB's walk-forward rebuild tool (scripts/dev/blendrb/rebuild_rb.py, blend RB round; review N1, N3): every rebuilt
week is tagged with RB's inputs and records what was refitted and what was kept, and --control reports a series the
old file never wrote for a week instead of crashing. A tiny synthetic matrix; the fits are stood in (numpy)."""
from __future__ import annotations

import gzip
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "dev" / "bakeoff"), str(ROOT / "scripts" / "dev" / "blendrb")]

try:
    import numpy as np
    import blend_model as BM
    import rebuild_rb as RR
    import train_blend as TB
except ImportError:          # CI's deploy gate has no numpy; the numpy job runs this module
    RR = None


class _Mat:
    def __init__(self, weeks, per=3):
        self.season = np.array([s for s, w in weeks for _ in range(per)])
        self.week = np.array([w for s, w in weeks for _ in range(per)])
        self.graded = np.ones(len(self.season), bool)


class _Inputs:
    """The few parts of train_blend.Inputs the rebuild loop reads: the matrix's weeks and the keyed file."""

    def __init__(self, pos, root=None, wf_dir=None):
        self.pos, self.wf_dir = pos, Path(wf_dir)
        self.M = _Mat(WEEKS)
        self._store, self._wf = None, {}

    def wf_file(self):
        return self.wf_dir / f"{self.pos}.json.gz"

    def store(self):
        if self._store is None:
            self._store = json.loads(gzip.decompress(self.wf_file().read_bytes()))
        return self._store


WEEKS = [(2024, 5), (2024, 6), (2025, 3)]


def _numbers(I, s, w, cache):
    idx = np.where((I.M.season == s) & (I.M.week == w))[0]
    out = {n: {TB.wf_key(s, w, f"p{i}"): float(i) for i in idx} for n in RR.REFIT + ("E3",)}
    return out, idx, ["R3m", "champ"]          # M1 and H5 are refitted (REFIT)


@unittest.skipIf(RR is None, "numpy")
class Rebuild(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.old = self.tmp / "old.json.gz"
        old = {"format": TB.WF_FORMAT, "pos": "RB", "series": {"M1": {}}, "weeks": {"2024|5": {"source": "bakeoff"}}}
        self.old.write_bytes(TB._dump_store(old))

    def _run(self):
        with mock.patch.object(RR.TB, "Inputs", _Inputs), mock.patch.object(RR, "week_numbers", _numbers), \
                mock.patch.object(RR.TB, "TARGETS", (2024, 2025)), mock.patch.object(RR.TB, "picks", lambda p, s: ["L2", "M1"]), \
                mock.patch.object(RR.TB, "log", lambda *a: None):
            RR.main("unused", self.tmp / "new", self.old)
        return json.loads(gzip.decompress((self.tmp / "new" / "RB.json.gz").read_bytes()))

    def test_every_week_is_tagged_with_rb_inputs(self):
        st = self._run()
        want = BM.input_tag("RB")          # the extra inputs, L2's penalties and the champion's fields version
        self.assertTrue(want["extra"])
        self.assertEqual(st["inputs"], want)
        self.assertEqual(sorted(st["weeks"]), sorted(f"{s}|{w}" for s, w in WEEKS))
        for tag, wk in st["weeks"].items():
            with self.subTest(week=tag):
                self.assertTrue(wk["source"].startswith(RR.TAG))
                self.assertEqual(wk["inputs"], want)
                self.assertEqual(wk["refit"], list(RR.REFIT))
                self.assertEqual(wk["kept"], ["R3m", "champ"])
                self.assertEqual(wk["rows"], 3)
                self.assertIn("E3", wk["series"])
        self.assertEqual(len(st["series"]["L2"]), 9)

    def test_rerun_skips_rebuilt_weeks(self):
        self._run()
        with mock.patch.object(RR, "week_numbers", side_effect=AssertionError("refitted twice")):
            self._run()


@unittest.skipIf(RR is None, "numpy")
class Control(unittest.TestCase):
    def test_series_absent_from_the_old_file(self):
        """2026 W12: the old file has H1 for other weeks but none of this week's keys (review N1)."""
        out = {"L2": {"a": 1.0, "b": 2.0}, "H1": {"a": 3.0}, "L3": {"a": 1.0}}
        series = {"L2": {"a": 1.0, "b": 2.5}, "H1": {"z": 9.0}}
        self.assertEqual(RR.control_diffs(out, series),
                         {"H1": "absent in old (1 rows)", "L2": 0.5, "L3": "absent in old (1 rows)"})


if __name__ == "__main__":
    unittest.main()
