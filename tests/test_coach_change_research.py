"""Research helpers for play-caller changes (scripts/dev/coach_change/cc_common.py): the point-in-time regime state
and the event list, on a synthetic list. Standard library only; no cache, no network."""
import csv
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "coach_change"))
import cc_common as CC  # noqa: E402


def regimes(seq, played_to, team="AAA", season=2025):
    """seq: {week: (caller, head coach)}; games up to week `played_to` are played."""
    d = tempfile.mkdtemp()
    p = Path(d) / "list.csv"
    with p.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["season", "week", "team", "game_id", "off_play_caller", "def_play_caller", "head_coach"])
        for wk, (opc, hc) in sorted(seq.items()):
            w.writerow([season, wk, team, f"{season}_{wk:02d}_{team}_BBB", opc, "D", hc])
    played = {(season, wk, team): {"side": "home"} for wk in seq if wk <= played_to}
    return CC.Regimes(p, played)


class TestRegimes(unittest.TestCase):
    def test_no_change(self):
        R = regimes({w: ("Old", "HC") for w in range(1, 10)}, 9)
        st = R.state("AAA", 2025, 6)
        self.assertIsNone(st["c"])
        self.assertEqual(st["n_post"], 5)
        self.assertEqual(R.events("opc"), [])

    def test_change_is_on_only_after_a_game_under_the_new_caller(self):
        seq = {w: ("Old", "HC") for w in range(1, 6)}
        seq.update({w: ("New", "HC") for w in range(6, 10)})
        R = regimes(seq, 9)
        self.assertIsNone(R.state("AAA", 2025, 6)["c"])          # the row of the first game: nothing played yet
        self.assertTrue(R.first("AAA", 2025, 6))                  # the list knows (not point-in-time)
        st = R.state("AAA", 2025, 7)
        self.assertEqual((st["c"], st["n_post"], st["n_pre"]), (6, 1, 5))
        self.assertEqual(R.state("AAA", 2025, 9)["n_post"], 3)
        ev = R.events("opc")
        self.assertEqual(len(ev), 1)
        self.assertFalse(ev[0]["reverted"] or ev[0]["back"] or ev[0]["with_hc"])

    def test_state_never_reads_an_unplayed_or_later_game(self):
        seq = {w: ("Old", "HC") for w in range(1, 6)}
        seq.update({w: ("New", "HC") for w in range(6, 10)})
        R = regimes(seq, 5)                                       # the list is back-filled, weeks 6+ unplayed
        for wk in (6, 7, 9):
            self.assertIsNone(R.state("AAA", 2025, wk)["c"])
        self.assertEqual(R.events("opc"), [])

    def test_fill_in_ends_when_the_old_caller_is_back(self):
        seq = {w: ("Old", "HC") for w in range(1, 10)}
        seq[5] = ("Sub", "HC")
        R = regimes(seq, 9)
        self.assertEqual(R.state("AAA", 2025, 6)["c"], 5)        # while he fills in, it looks like a change
        self.assertIsNone(R.state("AAA", 2025, 7)["c"])          # the old caller called week 6: no change on
        ev = R.events("opc")
        self.assertEqual([(e["reverted"], e["back"]) for e in ev], [(True, False), (False, True)])

    def test_head_coach_and_either(self):
        seq = {w: ("Old", "Alpha") for w in range(1, 5)}
        seq.update({w: ("Old", "Beta") for w in range(5, 9)})
        R = regimes(seq, 8)
        self.assertIsNone(R.state("AAA", 2025, 7, "opc")["c"])
        self.assertEqual(R.state("AAA", 2025, 7, "hc")["c"], 5)
        self.assertEqual(R.state("AAA", 2025, 7, "any")["c"], 5)
        self.assertFalse(R.events("hc")[0]["with_opc"])

    def test_names_are_normalised(self):
        self.assertEqual(CC.norm("Shane  Day"), CC.norm("shane day"))


if __name__ == "__main__":
    unittest.main()
