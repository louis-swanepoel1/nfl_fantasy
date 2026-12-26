"""Redo R6 of the derivation protocol (reports/redo_r6_sweep.md): the derived values sit behind derived_r6.ON.
Off (the default: an empty set), every rule reads today's value; on (all, or by name), the derived one.
Standard library, no network."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import block_value as BV  # noqa: E402
import derived_r6 as R6  # noqa: E402
import good_stash  # noqa: E402
import model  # noqa: E402
import waivers as W  # noqa: E402

FREE = [{14: v} for v in (9.0, 8.0, 7.0, 6.0, 5.0)]      # five free agents' Week 14 numbers


def on(*names):
    return mock.patch.object(R6, "ON", True if names == ("ALL",) else frozenset(names))


class Switch(unittest.TestCase):
    """On by the owner's word only (23 Dec 2026, option cards): block FULL_GAIN at RB/WR/TE ("Derived for RB/WR/TE,
    QB stays"), good-stash INHERIT ("Switch on") and the play-chance pair, PLAY_CALIB, PLAY_CALIB_CUTS and PLAYS_HURT
    ("Review, then on"); 24 Dec 2026, the kicker layer PLAY_CALIB_QBK ("Switch on for K") and the QB in-doubt cut QB_IN_DOUBT_P ("Switch on (Recommended)"). The reshape bar stays ("Keep 0.5"); REPL_RANK waits on a season replay; the served-scale
    cuts stay off. Switching any of those on, or any of the seven off, fails here."""

    def test_the_switch_holds_exactly_the_owners_seven(self):
        self.assertEqual(R6.ON, frozenset({"FULL_GAIN", "INHERIT", "PLAY_CALIB", "PLAY_CALIB_CUTS", "PLAYS_HURT",
                                           "PLAY_CALIB_QBK", "QB_IN_DOUBT_P"}))
        self.assertTrue(R6.is_on("FULL_GAIN") and R6.is_on("INHERIT"))
        self.assertTrue(all(R6.named_on(n) for n in ("PLAY_CALIB", "PLAY_CALIB_CUTS", "PLAYS_HURT", "PLAY_CALIB_QBK",
                                                     "QB_IN_DOUBT_P")))
        self.assertFalse(any(R6.is_on(n) for n in ("SLOT_SWITCH_MIN", "REPL_RANK", "REPL_RANK_KDEF")))
        self.assertFalse(any(R6.is_on(n) for n in R6.SERVED_SCALE))         # served-scale cuts stay off

    def test_the_cuts_live_read_the_recalibrated_scale(self):
        # the pair is on: SLIGHT_MISS reads 0.70; IN_DOUBT_P and SUB_SOUND_P keep today's 0.95 and 0.5
        self.assertEqual([R6.availability_cut(n, t) for n, t in (("IN_DOUBT_P", 0.95), ("SLIGHT_MISS", 0.10),
                                                                  ("SUB_SOUND_P", 0.5))], [0.95, 0.70, 0.5])

    def test_live_values(self):
        self.assertEqual([W.repl_rank(p) for p in ("QB", "RB", "WR", "TE", "K", "DEF", None)], [4] * 7)
        self.assertEqual(W.weekly_floors(FREE, [14], "RB"), {14: 6.0})
        self.assertEqual(W.weekly_floors(FREE, [14]), {14: 6.0})
        self.assertEqual(model.slot_switch_min(), 0.5)
        # block: QB (and an unknown position) keeps 2.0; RB/WR/TE read 112
        self.assertEqual(BV.p_add(1.0, "QB"), 0.5)
        self.assertEqual(BV.p_add(5.0, "QB"), 1.0)
        self.assertEqual(BV.p_add(1.0), 0.5)
        for p in ("RB", "WR", "TE"):
            self.assertAlmostEqual(BV.p_add(5.6, p), 0.05)
            self.assertEqual(BV.full_gain(p), 112.0)
        self.assertEqual(BV.full_gain("QB"), 2.0)
        self.assertEqual([R6.value("INHERIT", good_stash.INHERIT, p) for p in ("RB", "WR", "TE", "QB")],
                         [0.99, 0.64, 0.33, 0.7])

    def test_a_wr_block_is_priced_on_112_a_qb_on_2(self):
        slots = ["QB", "WR", "FLEX"]
        blk = BV.Block(slots, "T", [("QB", 18.0), ("WR", 10.0), ("RB", 8.0)], 1.0, 1.0, True,
                       {"q": ("QB", 19.0), "w": ("WR", 14.0)}.get)
        self.assertAlmostEqual(blk.value("q"), round(1.0 * 0.5, 2))             # gain 1 at QB: a 50% add
        self.assertAlmostEqual(blk.value("w"), round(6.0 * 6.0 / 112.0, 2))     # gain 6 at WR: 6/112

    def test_the_constants_are_untouched(self):
        self.assertEqual((W.REPL_RANK, BV.FULL_GAIN, model.SLOT_SWITCH_MIN, good_stash.INHERIT), (4, 2.0, 0.5, 0.7))


class Off(unittest.TestCase):
    """The control: with the switch empty every rule reads today's value."""

    def test_every_rule_reads_todays_value(self):
        with mock.patch.object(R6, "ON", frozenset()):
            self.assertEqual(BV.p_add(1.0, "WR"), 0.5)
            self.assertEqual(BV.p_add(5.0, "RB"), 1.0)
            self.assertEqual(R6.value("INHERIT", good_stash.INHERIT, "RB"), 0.7)


class Derived(unittest.TestCase):
    def test_the_values_are_the_reports(self):
        self.assertEqual(R6.VALUES, {"REPL_RANK": {"RB": 1, "WR": 1, "TE": 1}, "REPL_RANK_KDEF": {"K": 1, "DEF": 1},
                                     "FULL_GAIN": {"RB": 112.0, "WR": 112.0, "TE": 112.0},
                                     "SLOT_SWITCH_MIN": 0.0,
                                     "INHERIT": {"RB": 0.99, "WR": 0.64, "TE": 0.33},
                                     "IN_DOUBT_P": 0.45, "SLIGHT_MISS": 0.55, "SUB_SOUND_P": 0.60,
                                     "PLAY_CALIB": True,
                                     "PLAY_CALIB_CUTS": {"SLIGHT_MISS": 0.70},
                                     "PLAYS_HURT": True, "PLAY_CALIB_QBK": True,
                                     "QB_IN_DOUBT_P": 0.83})

    def test_repl_rank_by_position(self):
        with on("REPL_RANK"):
            self.assertEqual([W.repl_rank(p) for p in ("RB", "WR", "TE")], [1, 1, 1])
            self.assertEqual([W.repl_rank(p) for p in ("QB", "K", "DEF", None)], [4, 4, 4, 4])   # not replayed: today's
            self.assertEqual(W.weekly_floors(FREE, [14], "WR"), {14: 9.0})
            self.assertEqual(W.weekly_floors(FREE, [14], "QB"), {14: 6.0})
            self.assertEqual(W.weekly_floors(FREE, [14], "K"), {14: 6.0})

    def test_kdef_rank_has_its_own_name(self):
        with on("REPL_RANK_KDEF"):
            self.assertEqual([W.repl_rank(p) for p in ("K", "DEF")], [1, 1])
            self.assertEqual([W.repl_rank(p) for p in ("RB", "QB")], [4, 4])
            self.assertEqual(W.weekly_floors(FREE, [14], "DEF"), {14: 9.0})

    def test_a_short_pool_still_floors_at_its_last_man(self):
        with on("REPL_RANK"):
            self.assertEqual(W.weekly_floors(FREE[:1], [14], "RB"), {14: 9.0})
        self.assertEqual(W.weekly_floors(FREE[:2], [14], "RB"), {14: 8.0})

    def test_block_chance(self):
        with on("FULL_GAIN"):
            self.assertAlmostEqual(BV.p_add(1.0, "TE"), 1.0 / 112.0)
            self.assertAlmostEqual(BV.p_add(5.6, "RB"), 0.05)
            self.assertEqual(BV.p_add(0.0, "WR"), 0.0)
            self.assertEqual(BV.p_add(500.0, "WR"), 1.0)
            self.assertEqual(BV.p_add(1.0, "QB"), 0.5)

    def test_slot_switch_bar_never_reaches_zero(self):
        with on("SLOT_SWITCH_MIN"):
            self.assertEqual(model.slot_switch_min(), 1e-6)      # any real gain; a level reshape never churns

    def test_inherit_by_position(self):
        with on("INHERIT"):
            self.assertEqual([R6.value("INHERIT", good_stash.INHERIT, p) for p in ("RB", "WR", "TE")], [0.99, 0.64, 0.33])
            self.assertEqual(R6.value("INHERIT", good_stash.INHERIT, "QB"), 0.7)

    def test_one_name_switches_only_itself(self):
        with on("FULL_GAIN"):
            self.assertEqual(W.repl_rank("RB"), 4)
            self.assertEqual(model.slot_switch_min(), 0.5)
            self.assertEqual(R6.value("INHERIT", good_stash.INHERIT, "RB"), 0.7)

    def test_all_on(self):
        with on("ALL"):
            self.assertEqual((W.repl_rank("RB"), W.repl_rank("DEF"), model.slot_switch_min()), (1, 1, 1e-6))
            self.assertAlmostEqual(BV.p_add(11.2, "WR"), 0.1)

    def test_an_unknown_name_reads_today(self):
        with on("ALL"):
            self.assertEqual(R6.value("NOT_A_CONSTANT", 3.5), 3.5)


if __name__ == "__main__":
    unittest.main()
