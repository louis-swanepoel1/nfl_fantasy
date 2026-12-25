"""derived_keyshare: the round-2 key-teammate cuts sit behind a switch that is off (offline, standard library)."""
import json
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import derived_keyshare as D  # noqa: E402
import spikes  # noqa: E402

POS = ("WR", "TE", "RB")


class DerivedKeyshareTest(unittest.TestCase):
    def test_today_values(self):
        self.assertEqual(spikes.KEY_SHARE, {"WR": 0.20, "TE": 0.20, "RB": 0.40})
        self.assertEqual(spikes.MATE_SHARE, {"WR": 0.15, "TE": 0.15, "RB": 0.30})

    def test_off_returns_spikes_own(self):
        self.assertEqual(D.ON, frozenset())
        for p in POS:
            self.assertEqual(D.key_share(p), spikes.KEY_SHARE[p])
            self.assertEqual(D.mate_share(p), spikes.MATE_SHARE[p])

    def test_committed_file_is_off(self):
        src = (ROOT / "scripts" / "derived_keyshare.py").read_text()
        self.assertRegex(src, re.compile(r"^ON = frozenset\(\)$", re.M))

    def test_on_key_only(self):
        with mock.patch.object(D, "ON", frozenset({"KEY_SHARE"})):
            self.assertEqual(D.key_share("RB"), D.VALUES["KEY_SHARE"]["RB"])
            self.assertEqual(D.key_share("WR"), spikes.KEY_SHARE["WR"])
            self.assertEqual(D.key_share("TE"), spikes.KEY_SHARE["TE"])
            for p in POS:                                   # MATE_SHARE stays off
                self.assertEqual(D.mate_share(p), spikes.MATE_SHARE[p])

    def test_on_mate(self):
        with mock.patch.object(D, "ON", frozenset({"MATE_SHARE"})):
            self.assertEqual(D.mate_share("RB"), D.VALUES["MATE_SHARE"]["RB"])
            self.assertEqual(D.mate_share("WR"), spikes.MATE_SHARE["WR"])

    def test_unknown_name_or_position(self):
        with mock.patch.object(D, "ON", frozenset({"KEY_SHARE", "NOPE"})):
            self.assertEqual(D.value("NOPE", 0.33, "RB"), 0.33)
            self.assertEqual(D.value("KEY_SHARE", 0.33, "QB"), 0.33)

    def test_values_match_report(self):
        r2 = json.loads((ROOT / "reports" / "research_key_share.json").read_text())["round2"]["ideas"]
        want = {}
        for idea, name in (("key_share_cut_r2", "KEY_SHARE"), ("mate_share_cut_r2", "MATE_SHARE")):
            want[name] = {}
            for g, v in r2[idea]["variants"]["nested_mean_net_lift"].items():
                if v["adopt"]:
                    for p in (("RB",) if g == "RB" else ("WR", "TE")):
                        want[name][p] = v["proposed"]
        self.assertEqual(D.VALUES, want)


if __name__ == "__main__":
    unittest.main()
