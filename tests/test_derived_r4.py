"""Redo R4 (reports/redo_r4_base_priors.md; owner, 23 Dec 2026: "It must be derived from data"): the Base priors'
derived values sit behind own_model.DERIVED_R4, ON since FIELDS_VERSION 19 (owner, 23 Dec 2026: "Fold into current
rebuild"; reports/share_split_r4_rebuild.md; every other test here patches it off first), and the WR starter weight's derived value behind
blend_model.STARTER_W_POS, OFF. Off, every field is today's key for key; on, only the listed positions move, each by
its own constant. Standard library, no network."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import blend_model as BM  # noqa: E402
import own_model as OM  # noqa: E402

# TE's two derived values (SHRINK_K 2, PREV_W 0.625) were measured and dropped: the served TE number lost with them
# (owner, 23 Dec 2026: "Drop TE's two values"; reports/share_split_r4_rebuild.md).
DERIVED = {"SHRINK_K": {}, "PREV_W": {"RB": 0.3125}, "PPC_PPT": {"RB": 0.75},
           "COND_K": {"WR": 0.75}, "COND_CORE": {"WR": 1.25}, "PART_N": {"WR": 12}}
SCALES = ("PRIOR_PPG", "PPC_PPT", "COND_CORE")


def _stat(pid, pos, season, week, tgt, car=0):
    return {"player_id": pid, "position": pos, "season": str(season), "week": str(week), "season_type": "REG",
            "team": "T0", "carries": str(car), "rushing_yards": str(4 * car), "rushing_tds": "0", "targets": str(tgt),
            "receptions": str(int(tgt * 0.6)), "receiving_yards": str(8 * tgt), "receiving_tds": "0",
            "fantasy_points_ppr": str(round(tgt * 1.4 + car * 0.5, 1)), "passing_tds": "0"}


def _hist():
    pw = []
    for w in range(1, 18):             # last season: the TE and the RB did more than they do now
        pw += [_stat("wr1", "WR", 2025, w, 10), _stat("wr2", "WR", 2025, w, 6), _stat("te", "TE", 2025, w, 8),
               _stat("rb", "RB", 2025, w, 4, 18)]
    for w in range(1, 8):
        pw += [_stat("wr1", "WR", 2026, w, 10), _stat("wr2", "WR", 2026, w, 6), _stat("te", "TE", 2026, w, 4),
               _stat("rb", "RB", 2026, w, 2, 10)]
    for w in range(8, 12):             # WR1 out
        pw += [_stat("wr2", "WR", 2026, w, 9), _stat("te", "TE", 2026, w, 6), _stat("rb", "RB", 2026, w, 3, 10)]
    sched = [{"season": str(s), "week": str(w), "game_type": "REG", "home_team": "T0", "away_team": "T1"}
             for s in (2025, 2026) for w in range(1, 18)]
    return OM.History({2025: [r for r in pw if r["season"] == "2025"], 2026: [r for r in pw if r["season"] == "2026"]},
                      sched)


def _fields(p_wr1=0.0):
    rows = [{"season": 2026, "week": 12, "pos": p, "team": "T0", "gsis": g, "p_play": pp}
            for g, p, pp in (("wr1", "WR", p_wr1), ("wr2", "WR", 1.0), ("te", "TE", 1.0), ("rb", "RB", 1.0))]
    return {r["gsis"]: r for r in OM.add_fields(rows, _hist())}


LIVE = OM.DERIVED_R4      # the shipped switch, read before any test patches it


class TheSwitch(unittest.TestCase):
    def setUp(self):          # each test starts from the switch off and turns it on itself
        p = mock.patch.object(OM, "DERIVED_R4", False)
        p.start()
        self.addCleanup(p.stop)

    def test_on_and_the_values_are_the_derived_ones(self):
        self.assertIs(LIVE, True)
        self.assertGreaterEqual(OM.FIELDS_VERSION, 19)      # the fields changed: stores of version 18 are refused
        self.assertEqual(OM.R4_VALUES, DERIVED)
        self.assertEqual(BM.STARTER_W_POS, ())
        self.assertEqual(BM.STARTER_W, 5.0)
        self.assertIsNone(BM.starter_w("WR"))

    def test_off_every_position_reads_todays_constant(self):
        for name in DERIVED:
            for pos in ("QB", "RB", "WR", "TE", "K", "DEF", None):
                self.assertEqual(OM.r4(name, pos), 1.0 if name in SCALES else getattr(OM, name), (name, pos))

    def test_on_only_the_listed_positions_move(self):
        for name, by in DERIVED.items():
            for pos in ("QB", "RB", "WR", "TE", "K", "DEF"):
                want = by.get(pos, 1.0 if name in SCALES else getattr(OM, name))
                self.assertEqual(OM.r4(name, pos, on=True), want, (name, pos))
        self.assertEqual(OM.r4("PREV_W", "K", on=True), OM.PREV_W)       # the kicker's edge was not derived

    def test_off_the_fields_are_todays_whatever_the_table_holds(self):
        base = _fields()
        with mock.patch.object(OM, "R4_VALUES", {"SHRINK_K": {"TE": 9.0}, "PREV_W": {"RB": 1.5, "WR": 0.1}}):
            self.assertEqual(_fields(), base)

    def test_on_a_position_moves_by_its_own_constant_only(self):
        base = _fields()
        with mock.patch.object(OM, "DERIVED_R4", True), mock.patch.object(OM, "R4_VALUES", {"SHRINK_K": {"TE": 2.0}}):
            on = _fields()
        self.assertNotEqual(on["te"]["om_shr"], base["te"]["om_shr"])
        for g in ("wr1", "wr2", "rb"):
            self.assertEqual(on[g], base[g])
        with mock.patch.object(OM, "DERIVED_R4", True), mock.patch.object(OM, "R4_VALUES", {"PREV_W": {"RB": 0.3125}}):
            on = _fields()
        self.assertLess(on["rb"]["om_shr"], base["rb"]["om_shr"])        # last season's bigger games count less
        for g in ("wr1", "wr2", "te"):
            self.assertEqual(on[g], base[g])

    def test_on_equals_the_constant_changed_for_everyone_at_that_position(self):
        """The research walked each value with the module constant changed; the switch must give that position the
        same fields."""
        for name, pos, v in (("SHRINK_K", "TE", 2.0), ("PREV_W", "RB", 0.3125), ("COND_K", "WR", 0.75),
                             ("PART_N", "WR", 12)):
            with mock.patch.object(OM, name, v):
                everyone = _fields()
            with mock.patch.object(OM, "DERIVED_R4", True), mock.patch.object(OM, "R4_VALUES", {name: {pos: v}}):
                on = _fields()
            for g, r in on.items():
                if r["pos"] == pos:
                    self.assertEqual(r, everyone[g], (name, g))

    def test_cond_k_on_shrinks_the_conditional_share_less(self):
        base = _fields()["wr2"]
        with mock.patch.object(OM, "DERIVED_R4", True):
            on = _fields()["wr2"]
        self.assertEqual(base["om_cond_n"], 4.0)
        k = DERIVED["COND_K"]["WR"]
        self.assertGreater(abs(on["om_tsh_c"] - on["om_tsh"]), abs(base["om_tsh_c"] - base["om_tsh"]))
        self.assertLess(k, OM.COND_K)

    def test_the_shipped_switch_moves_the_fields_and_the_stores_level(self):
        with mock.patch.object(OM, "DERIVED_R4", LIVE):
            live = _fields()
            self.assertEqual((OM.r4("SHRINK_K", "TE"), OM.r4("PREV_W", "RB"), OM.r4("PREV_W", "TE"), OM.r4("PREV_W", "WR")),
                             (3.0, 0.3125, 0.5, 0.5))
        off = _fields()
        for g in ("rb", "wr2"):
            self.assertNotEqual(live[g], off[g], g)
        self.assertEqual(live["te"], off["te"])              # TE is outside the switch: its fields are today's
        self.assertFalse(any("TE" in by for by in OM.R4_VALUES.values()))
        src = (ROOT / "scripts" / "fsg" / "player.py").read_text()
        body = src[src.index("def _level_form"):src.index("def ", src.index("def _level_form") + 10)]
        self.assertIn('OM.r4("PREV_W", pos)', body)         # the store's p_lvl_* and p_form_* read the same values
        self.assertIn('OM.r4("SHRINK_K", pos)', body)
        self.assertNotIn("OM.PREV_W", body)
        self.assertNotIn("OM.SHRINK_K", body)

    def test_the_priors_themselves_did_not_move(self):
        self.assertEqual((OM.SHRINK_K, OM.PREV_W, OM.COND_K, OM.PART_N), (3.0, 0.5, 3.0, 4))

    def test_the_report_is_on_file(self):
        text = (ROOT / "reports" / "redo_r4_base_priors.md").read_text()
        for name in list(DERIVED) + ["DERIVED_R4", "STARTER_W", "LEVEL_K", "FORM_HL"]:
            self.assertIn(name, text)


# Bridge (derive-input-shapes PM review, 2 Jan 2027): tests/test_derived_shapes.py is not yet in board.yml's
# OFFLINE_TESTS (the job could not edit workflows), so the deploy gate would never check that own_model.DERIVED_SHAPES
# stays off and its off fixture still matches. Until the module is listed, its cases run here, under this listed
# module. When tests.test_derived_shapes joins OFFLINE_TESTS, delete this block.
sys.path.insert(0, str(ROOT / "tests"))
from test_derived_shapes import (  # noqa: E402,F401
    EachConstant as ShapesEachConstant, TheRegistry as ShapesTheRegistry, TheSwitch as ShapesTheSwitch)


if __name__ == "__main__":
    unittest.main()
