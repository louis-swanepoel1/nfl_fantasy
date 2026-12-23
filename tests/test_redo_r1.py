"""Redo R1's derived serve-time leans sit behind a switch, ON since the owner's word (23 Dec 2026, "All four on";
reports/redo_r1_blend_leans.md, reports/derivation_protocol.md): off = every lean exactly as before; on (the
default) = R1_DERIVED for the positions it names, this week's row only. Standard library, no network."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import blend_model as BM  # noqa: E402

LINES = (None, 3.0, 14.5, 19.0, 21.0, 22.0, 24.9, 25.0, 27.0, 29.5, 34.0, 45.0)
QUIET = {"qb_good_delta": 0.0, "q_swap": 0.0, "om_newqb": 0.0}
QB = {"qb_good_delta": 0.2, "q_swap": 0.0, "om_newqb": 0.0}


def line_term(v):
    return 0.0 if v is None else min(max((abs(v - 22.0) - 3.0) / 9.0, 0.0), 1.0)


def trig_row(**kw):
    """A row with 6 season games, 4 in the window, a last-4 level 1.5x the season's and no trigger."""
    r = {"p_games_s_n": 6.0, "p_games_l4_n": 4.0, BM.TRIG_RECENT: 12.0, BM.TRIG_SEASON: 8.0, "week": 9.0,
         "qb_good_delta": 0.0, "q_swap": 0.0, "om_newqb": 0.0}
    r.update(kw)
    return r


class Default(unittest.TestCase):
    def test_on_by_default(self):
        # the owner's word, 23 Dec 2026: "All four on"
        self.assertIs(BM.DERIVED_R1, True)
        self.assertAlmostEqual(BM.r1_lean_weight(22.0, "WR"), 0.30, places=12)
        self.assertAlmostEqual(BM.r1("trigger_w", "WR")["qb"], 0.5, places=12)
        self.assertAlmostEqual(BM.r1("hi_line_clip", "RB"), 0.05, places=12)


class Off(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(BM, "DERIVED_R1", False)
        p.start()
        self.addCleanup(p.stop)

    def test_off_reads_nothing_derived(self):
        for name in BM.R1_DERIVED:
            for pos in ("RB", "WR", "TE"):
                self.assertIsNone(BM.r1(name, pos))

    def test_off_is_todays_lean(self):
        for pos in ("RB", "WR", "TE"):
            self.assertIsNone(BM.r1_lean_weight(25.0, pos))
            for v in LINES:
                self.assertAlmostEqual(BM.lean_weight_for(v, pos, QUIET, ret=False), 0.5 * line_term(v), places=12)

    def test_off_is_todays_trigger_and_clip(self):
        f, t = BM.trigger_recent(trig_row(qb_good_delta=0.2), "WR")
        self.assertEqual(t, ("qb",))
        self.assertAlmostEqual(f, 1.0 + 0.10 * 0.5, places=12)
        self.assertAlmostEqual(BM.hi_line_lift({"hi_line": {"g": 0.2}}, "RB", 26.0), 0.2, places=12)


class On(unittest.TestCase):
    """The default state: no patch, so flipping the switch back fails here."""

    def test_the_wired_set_is_the_derived_one(self):
        self.assertEqual(BM.R1_DERIVED, {"lean": {"RB": {"base": 0.30, "max": 0.10}, "WR": {"base": 0.30, "max": 0.10}},
                                         "trigger_w": {"WR": {"qb": 0.5}}, "hi_line_clip": {"RB": 0.05, "TE": 0.05}})

    def test_base_share_on_this_weeks_row(self):
        for pos in ("RB", "WR"):
            for v in LINES:
                self.assertAlmostEqual(BM.lean_weight_for(v, pos, QUIET, ret=False), 0.30 + 0.10 * line_term(v), places=12,
                                       msg=(pos, v))
        self.assertAlmostEqual(BM.lean_weight_for(22.0, "WR", QUIET, ret=False), 0.30, places=12)
        self.assertAlmostEqual(BM.lean_weight_for(34.0, "RB", QUIET, ret=False), 0.40, places=12)

    def test_te_keeps_todays_lean(self):
        for v in LINES:
            self.assertAlmostEqual(BM.lean_weight_for(v, "TE", QUIET, ret=False), 0.5 * line_term(v), places=12)

    def test_next_week_and_neutral_rows_keep_todays_lean(self):
        # no row = next week's or a neutral game: nothing was derived for them
        for pos in ("RB", "WR", "TE"):
            for v in LINES:
                self.assertAlmostEqual(BM.lean_weight_for(v, pos, None, ret=False), 0.5 * line_term(v), places=12)
                self.assertAlmostEqual(BM.lean_weight(v, pos), 0.5 * line_term(v), places=12)

    def test_qb_change_lean_keeps_its_own_weight(self):
        self.assertAlmostEqual(BM.lean_weight_for(22.0, "WR", QB, ret=False), BM.QB_LEAN_W, places=12)
        self.assertAlmostEqual(BM.lean_weight_for(22.0, "TE", QB, ret=False), BM.QB_LEAN_W, places=12)
        self.assertAlmostEqual(BM.lean_weight_for(22.0, "RB", QB, ret=False), 0.30, places=12)     # RB has no QB lean

    def test_wr_qb_change_rows_take_the_derived_trigger_weight(self):
        f, t = BM.trigger_recent(trig_row(qb_good_delta=0.2), "WR")
        self.assertEqual(t, ("qb",))
        self.assertAlmostEqual(f, 1.0 + 0.5 * 0.5, places=12)
        # another trigger alone, and other positions, keep 0.10
        f, t = BM.trigger_recent(trig_row(a_ret_missed=3.0, a_ret_since=2.0), "WR")
        self.assertEqual(t, ("return",))
        self.assertAlmostEqual(f, 1.05, places=12)
        for pos in ("RB", "TE"):
            f, _ = BM.trigger_recent(trig_row(qb_good_delta=0.2), pos)
            self.assertAlmostEqual(f, 1.05, places=12)
        # a research override of the weight is never replaced
        f, _ = BM.trigger_recent(trig_row(qb_good_delta=0.2), "WR", w=0.25, on=("WR",))
        self.assertAlmostEqual(f, 1.125, places=12)

    def test_hi_line_clip(self):
        for pos in ("RB", "TE"):
            self.assertAlmostEqual(BM.hi_line_lift({"hi_line": {"g": 0.2}}, pos, 26.0), 0.05, places=12)
            self.assertAlmostEqual(BM.hi_line_lift({"hi_line": {"g": 0.03}}, pos, 26.0), 0.03, places=12)
            self.assertEqual(BM.hi_line_lift({"hi_line": {"g": 0.2}}, pos, 24.0), 0.0)
        self.assertEqual(BM.hi_line_lift({"hi_line": {"g": 0.2}}, "WR", 26.0), 0.0)

    def test_a_position_without_an_entry_is_untouched(self):
        with mock.patch.object(BM, "R1_DERIVED", {}):
            for pos in ("RB", "WR", "TE"):
                for v in LINES:
                    self.assertAlmostEqual(BM.lean_weight_for(v, pos, QUIET, ret=False), 0.5 * line_term(v), places=12)
            self.assertAlmostEqual(BM.hi_line_lift({"hi_line": {"g": 0.2}}, "RB", 26.0), 0.2, places=12)


if __name__ == "__main__":
    unittest.main()
