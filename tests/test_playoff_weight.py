"""Stage 9 (reports/stage9_playoff_weight.md): the playoff weight has one home, scripts/playoff_weight.py, and its
measured values are wired OFF. Off: rule 8's 1.5 in all three readers. On (the owner's word only): the flat form
(model.ros, trades) reads 1.0 and the by-chance form (bid_value.week_weights) 1.9. Runs with numpy hidden."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import bid_value  # noqa: E402
import playoff_weight  # noqa: E402

CODE = """
import playoff_weight, team_weight
playoff_weight.TUNED = {tuned}
team_weight.MODE = "today"   # Stage 9 pins rule 8's readers; the flat mode (owner, 23 Dec 2026) is tests/test_team_weight.py
import bid_value, model, trades
m = model.Ctx.ros(None, {{13: 10.0, 14: 10.0, 15: 20.0, 16: 20.0, 17: 20.0}})["value"]
print(model.PLAYOFF_WEIGHT, trades.PLAYOFF_WEIGHT, trades.week_weight(16), trades.week_weight(14),
      bid_value.PLAYOFF_WEIGHT, bid_value.week_weights(13, 0.5)[15], bid_value.week_weights(13, 0.5)[14], m,
      bid_value.week_weights(15, {{15: 0.0, 16: 0.5, 17: 0.25}})[16])
"""


def run(tuned: bool) -> list[float]:
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "numpy.py").write_text("raise ImportError('numpy hidden')\n")
        env = dict(os.environ, PYTHONPATH=os.pathsep.join([d, str(ROOT / "scripts")]), PYTHONDONTWRITEBYTECODE="1")
        out = subprocess.run([sys.executable, "-c", CODE.format(tuned=tuned)], env=env, capture_output=True,
                             text=True, cwd=str(ROOT))
    assert out.returncode == 0, out.stderr
    return [float(x) for x in out.stdout.split()]


class PlayoffWeight(unittest.TestCase):
    def test_off_is_rule_8(self):
        self.assertFalse(playoff_weight.TUNED)          # the switch changes only on the owner's word
        self.assertEqual(playoff_weight.TODAY, 1.5)
        self.assertEqual((playoff_weight.flat(), playoff_weight.by_chance()), (1.5, 1.5))
        self.assertEqual(bid_value.PLAYOFF_WEIGHT, 1.5)
        mw, tw, t16, t14, bw, b15, b14, ros, po16 = run(False)
        self.assertEqual(po16, 0.75)
        self.assertEqual((mw, tw, t16, t14, bw, b15, b14), (1.5, 1.5, 1.5, 1.0, 1.5, 0.75, 1.0))
        self.assertAlmostEqual(ros, round((20 + 1.5 * 60) / (2 + 4.5), 2))

    def test_on_reads_the_measured_values(self):
        mw, tw, t16, t14, bw, b15, b14, ros, po16 = run(True)
        self.assertEqual(po16, 0.75)                                      # playoff weeks: bracket share x 1.5, unchanged
        self.assertEqual((mw, tw, t16, t14), (1.0, 1.0, 1.0, 1.0))       # flat form: model.ros and trades
        self.assertEqual(bw, 1.9)                                         # by-chance form: waivers, drops, bids
        self.assertAlmostEqual(b15, 0.95)
        self.assertEqual(b14, 1.0)                                        # a regular week is always 1
        self.assertAlmostEqual(ros, 16.0)

    def test_playoff_weeks_keep_the_bracket_shares(self):
        # In playoff weeks the weight multiplies the bracket's share (stakes.bracket_week_shares), a bye counts 0.
        w = bid_value.week_weights(15, {15: 0.0, 16: 0.5, 17: 0.25})
        self.assertEqual(w, {15: 0.0, 16: 0.75, 17: 0.375})

    def test_derived_values_are_the_report_s(self):
        self.assertEqual((playoff_weight.FLAT_DERIVED, playoff_weight.BY_CHANCE_DERIVED), (1.0, 1.9))


if __name__ == "__main__":
    unittest.main()
