"""Triggered recency (owner, 16 Dec 2026: "Last 4 weeks should count more if a change or trigger occurs";
reports/research_triggered_recency.md): on this week's row of a player whose situation changed inside his last 4
games, served x (1 + w x (r - 1)), r = last-4 / season expected points a game. Each trigger fires on a synthetic row
and not otherwise; an untriggered row and the switch off are exactly as before. Standard library, no network."""
from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import blend_live as BL  # noqa: E402
import blend_model as BM  # noqa: E402

RATIO = {BM.TRIG_RECENT: 12.0, BM.TRIG_SEASON: 8.0, "p_games_s_n": 9.0, "p_games_l4_n": 4.0}     # r = 1.5
QUIET = dict(RATIO, a_ret_missed=None, a_ret_since=None, qb_good_delta=0.0, q_swap=0.0, om_newqb=0.0,
             a_mate_key_out=0.0, a_mate_out_tsh=0.0, a_mate_out_new_tsh=0.0, a_mate_out_csh=0.0,
             a_mate_out_new_csh=0.0, om_b_new_ramp=0.0, t_opc_games=40.0, week=10.0, p_target_share_l4=0.15,
             p_target_share_s=0.15, p_carries_l4=10.0, p_targets_l4=2.0, p_carries_s=10.0, p_targets_s=2.0)


def fired(pos="WR", **kw):
    return BM.recent_triggers(dict(QUIET, **kw), pos)


class Registered(unittest.TestCase):
    def test_constants_are_the_registered_ones(self):
        """Registered before any score (reports/registry/triggered_recency_20261216.jsonl): a change needs a new
        registration and a new test."""
        self.assertEqual(BM.TRIG_GRID, (0.10, 0.25, 0.50, 0.75))
        self.assertEqual((BM.TRIG_RATIO, BM.TRIG_MIN_SEASON, BM.TRIG_MIN_WINDOW, BM.TRIG_MIN_XFP, BM.TRIG_JUMP),
                         ((0.5, 2.0), 4, 3, 1.0, 1.25))
        self.assertEqual((BM.TRIG_RECENT, BM.TRIG_SEASON),
                         ("p_ep_total_fantasy_points_exp_l4", "p_ep_total_fantasy_points_exp_s"))
        self.assertAlmostEqual(BM.TRIG_NEW_TEAM_RAMP, math.log(9.0 / 5.0))

    def test_switch_and_weights_as_adopted(self):
        """On at all three (owner's rule: on unless clearly harmful); every weight is the grid's pick and on it."""
        self.assertEqual(BM.TRIGGER_RECENT_POS, ("RB", "WR", "TE"))
        self.assertEqual(BM.TRIGGER_RECENT_W, {"RB": 0.10, "WR": 0.10, "TE": 0.10})
        for w in BM.TRIGGER_RECENT_W.values():
            self.assertIn(w, BM.TRIG_GRID)

    def test_key_shares_are_the_page_rule(self):
        import spikes
        self.assertEqual((BM.TRIG_KEY_TSH, BM.TRIG_KEY_CSH), (spikes.KEY_SHARE["WR"], spikes.KEY_SHARE["RB"]))

    def test_the_fast_build_copy_keeps_every_column(self):
        for c in BM.TRIGGER_RECENT_COLS + tuple(BM.QB_LEAN_COLS):
            self.assertIn(c, BL.ROW_KEEP, c)
        self.assertEqual(BL.TRIG_KINDS, ("this",))
        self.assertIn("trig", BL.KEEP)


class Triggers(unittest.TestCase):
    def test_quiet_row_fires_nothing(self):
        for pos in ("RB", "WR", "TE"):
            self.assertEqual(fired(pos), ())
        self.assertEqual(BM.recent_triggers({}, "WR"), ())
        self.assertEqual(BM.recent_triggers(None, "WR"), ())

    def test_return(self):
        self.assertEqual(fired(a_ret_missed=2.0, a_ret_since=1.0), ("return",))
        self.assertEqual(fired(a_ret_missed=6.0, a_ret_since=4.0), ("return",))
        self.assertEqual(fired(a_ret_missed=1.0, a_ret_since=2.0), ())          # one missed game is not a trigger
        self.assertEqual(fired(a_ret_missed=4.0, a_ret_since=0.0), ())          # first game back: no game in the window
        self.assertEqual(fired(a_ret_missed=4.0, a_ret_since=5.0), ())          # the return has left the window
        self.assertEqual(fired(a_ret_missed=4.0, a_ret_since=None), ())

    def test_qb(self):
        self.assertEqual(fired(qb_good_delta=0.08), ("qb",))
        self.assertEqual(fired(qb_good_delta=-0.2), ("qb",))
        self.assertEqual(fired(q_swap=1.0), ("qb",))
        self.assertEqual(fired(om_newqb=1.0), ("qb",))
        self.assertEqual(fired(qb_good_delta=0.05), ())

    def test_mate(self):
        self.assertEqual(fired(a_mate_key_out=1.0, a_mate_out_tsh=0.25), ("mate",))
        self.assertEqual(fired(a_mate_key_out=1.0, a_mate_out_csh=0.45), ("mate",))
        # the key man played the team's last game (newly out): the window holds no game without him yet
        self.assertEqual(fired(a_mate_key_out=1.0, a_mate_out_tsh=0.25, a_mate_out_new_tsh=0.25), ())
        self.assertEqual(fired(a_mate_key_out=1.0, a_mate_out_csh=0.45, a_mate_out_new_csh=0.2), ())
        self.assertEqual(fired(a_mate_key_out=0.0, a_mate_out_tsh=0.5), ())      # many small roles out, no key one
        self.assertEqual(fired(a_mate_key_out=1.0, a_mate_out_tsh=0.19, a_mate_out_csh=0.39), ())

    def test_team(self):
        for g in (1, 2, 3, 4):
            self.assertEqual(fired(om_b_new_ramp=math.log1p(8.0) - math.log1p(g)), ("team",), g)
        for g in (0, 5, 6, 7):
            self.assertEqual(fired(om_b_new_ramp=math.log1p(8.0) - math.log1p(g)), (), g)
        self.assertEqual(fired(om_b_new_ramp=None), ())

    def test_caller(self):
        self.assertEqual(fired(t_opc_games=1.0, week=6.0), ("caller",))
        self.assertEqual(fired(t_opc_games=4.0, week=7.0), ("caller",))
        self.assertEqual(fired(t_opc_games=4.0, week=6.0), ())       # a new hire after a bye: no change in season
        self.assertEqual(fired(t_opc_games=3.0, week=4.0), ())       # the season's first caller
        self.assertEqual(fired(t_opc_games=0.0, week=8.0), ())       # his first game: none in the window yet
        self.assertEqual(fired(t_opc_games=5.0, week=12.0), ())
        self.assertEqual(fired(t_opc_games=2.0, week=None), ())

    def test_jump(self):
        self.assertEqual(fired(p_target_share_l4=0.209, p_target_share_s=0.156), ("jump",))
        self.assertEqual(fired("TE", p_target_share_l4=0.25, p_target_share_s=0.20), ("jump",))
        self.assertEqual(fired(p_target_share_l4=0.19, p_target_share_s=0.156), ())
        self.assertEqual(fired(p_target_share_l4=0.2, p_target_share_s=0.0), ())
        self.assertEqual(fired("RB", p_carries_l4=14.0, p_targets_l4=3.0), ("jump",))       # 17 against 12 a game
        self.assertEqual(fired("RB", p_carries_l4=12.0, p_targets_l4=2.0), ())
        self.assertEqual(fired("RB", p_target_share_l4=0.3), ())     # a back's jump reads carries + targets
        self.assertEqual(fired("QB", p_target_share_l4=0.3), ())

    def test_several_fire_in_a_fixed_order(self):
        self.assertEqual(fired(a_ret_missed=4.0, a_ret_since=3.0, q_swap=1.0, p_target_share_l4=0.3),
                         ("return", "qb", "jump"))


class Ratio(unittest.TestCase):
    def test_ratio_and_its_limits(self):
        self.assertAlmostEqual(BM.recent_ratio(RATIO), 1.5)
        self.assertEqual(BM.recent_ratio(dict(RATIO, **{BM.TRIG_RECENT: 40.0})), 2.0)
        self.assertEqual(BM.recent_ratio(dict(RATIO, **{BM.TRIG_RECENT: 1.0})), 0.5)
        self.assertIsNone(BM.recent_ratio(dict(RATIO, p_games_s_n=3.0)))        # the window reaches into last season
        self.assertIsNone(BM.recent_ratio(dict(RATIO, p_games_l4_n=2.0)))
        self.assertIsNone(BM.recent_ratio(dict(RATIO, **{BM.TRIG_SEASON: 0.9})))
        for c in RATIO:
            self.assertIsNone(BM.recent_ratio(dict(RATIO, **{c: None})), c)
        self.assertIsNone(BM.recent_ratio(None))

    def test_factor(self):
        row = dict(QUIET, q_swap=1.0)
        f, t = BM.trigger_recent(row, "WR")
        self.assertAlmostEqual(f, 1.0 + 0.10 * 0.5)
        self.assertEqual(t, ("qb",))
        self.assertEqual(BM.trigger_recent(QUIET, "WR"), (None, ()))                     # no trigger: nothing
        self.assertEqual(BM.trigger_recent(dict(row, p_games_s_n=2.0), "WR"), (None, ("qb",)))   # trigger, no ratio
        self.assertEqual(BM.trigger_recent(row, "QB"), (None, ()))
        self.assertEqual(BM.trigger_recent(row, "WR", on=()), (None, ()))
        self.assertAlmostEqual(BM.trigger_recent(row, "WR", w=0.5)[0], 1.25)
        down = dict(row, **{BM.TRIG_RECENT: 6.0})
        self.assertAlmostEqual(BM.trigger_recent(down, "RB")[0], 1.0 - 0.10 * 0.25)      # it leans down as well

    def test_apply(self):
        self.assertEqual(BM.apply_trigger(8.0, 9.0, None), (8.0, 9.0))
        m, e = BM.apply_trigger(8.0, 9.0, 1.05)
        self.assertAlmostEqual(m, 8.4)
        self.assertAlmostEqual(e, 9.45)
        self.assertEqual(BM.apply_trigger(None, None, 1.05), (None, None))


def wr_model():
    import test_blend_live as T
    return BM.load(T.wr_export(), build=None)


class Served(unittest.TestCase):
    def setUp(self):
        self.m = wr_model()
        self.mem = {"L2": 9.0, "M1": 11.0, "champ": 6.0}
        self.base = {"om_g": 6.0, "om_lead": 1.0, "implied": 22.0}

    def test_untriggered_row_is_exactly_as_before(self):
        raw = BL.finish(self.m, dict(self.mem), 7.0, dict(self.base), "this")
        o = BL.finish(self.m, dict(self.mem), 7.0, dict(QUIET, **self.base), "this")
        self.assertIsNone(o["trig"])
        for k in ("median", "mean", "median_raw", "lean", "recipe"):
            self.assertEqual(o[k], raw[k], k)

    def test_triggered_row_scales_median_and_mean_after_the_leans(self):
        x = dict(QUIET, **self.base, a_ret_missed=4.0, a_ret_since=3.0)
        raw = BL.finish(self.m, dict(self.mem), 7.0, dict(self.base), "this")
        o = BL.finish(self.m, dict(self.mem), 7.0, x, "this")
        self.assertAlmostEqual(o["trig"], 1.05)
        self.assertAlmostEqual(o["median"], raw["median"] * 1.05)
        self.assertAlmostEqual(o["mean"], raw["mean"] * 1.05)
        self.assertEqual(o["median_raw"], raw["median_raw"])        # the output guard's basis: before every lean
        # with the line lean: the lean first, then the factor
        x2 = dict(x, implied=10.0)
        leaned = BL.finish(self.m, dict(self.mem), 7.0, dict(self.base, implied=10.0), "this")
        o2 = BL.finish(self.m, dict(self.mem), 7.0, x2, "this")
        self.assertEqual(o2["lean"], 0.5)
        self.assertAlmostEqual(o2["median"], leaned["median"] * 1.05)

    def test_next_week_and_the_neutral_game_never_trigger(self):
        x = dict(QUIET, **self.base, a_ret_missed=4.0, a_ret_since=3.0)
        for kind in ("next", "neutral"):
            raw = BL.finish(self.m, dict(self.mem), 7.0, dict(self.base), kind)
            o = BL.finish(self.m, dict(self.mem), 7.0, x, kind)
            self.assertIsNone(o["trig"], kind)
            self.assertEqual((o["median"], o["mean"]), (raw["median"], raw["mean"]), kind)

    def test_switch_off_is_today_exactly(self):
        x = dict(QUIET, **self.base, a_ret_missed=4.0, a_ret_since=3.0, q_swap=0.0)
        raw = BL.finish(self.m, dict(self.mem), 7.0, dict(self.base), "this")
        with mock.patch.object(BM, "TRIGGER_RECENT_POS", ()):
            o = BL.finish(self.m, dict(self.mem), 7.0, x, "this")
        self.assertIsNone(o["trig"])
        self.assertEqual((o["median"], o["mean"], o["median_raw"]), (raw["median"], raw["mean"], raw["median_raw"]))

    def test_score_is_untriggered_by_default(self):
        """The walk-forward series and parity read Blend.score without leans or triggers."""
        r = dict(QUIET, pid="x", a=1.0, b=0.0, c=4.0, om_g=6.0, om_lead=1.0, implied=22.0, a_ret_missed=4.0,
                 a_ret_since=3.0)
        plain = self.m.score([r], champ={"x": (3.0, 4.0)})["x"]
        live = self.m.score([r], champ={"x": (3.0, 4.0)}, lean=True)["x"]
        self.assertIsNone(plain["trig"])
        self.assertAlmostEqual(live["trig"], 1.05)
        self.assertAlmostEqual(live["median"], plain["median"] * 1.05)

    def test_the_ledger_copy_carries_the_factor_only_when_there_is_one(self):
        e = {"p_play": 1.0}
        b = {"median": 8.4, "mean": 9.0, "recipe": "E4+s", "median_raw": 8.0, "lean": 0.0, "trig": 1.05}
        self.assertEqual(BL.merged(e, b, None)["trig"], 1.05)
        self.assertNotIn("trig", BL.merged(e, dict(b, trig=None), None))
        old = {k: v for k, v in b.items() if k != "trig"}          # a ledger entry frozen before the field existed
        self.assertNotIn("trig", BL.merged(e, old, None))
        self.assertEqual(BL.KEEP_OPTIONAL, ("trig", "hi_line"))   # both added after ledger entries were frozen
        for k in BL.KEEP:
            if k not in BL.KEEP_OPTIONAL:
                self.assertIn(k, old)


_SWITCH_OFF = []


def setUpModule():
    """These tests pin today's mechanics with blend_model.DERIVED_R1 off; its ON state (owner, 23 Dec 2026) is tested in tests/test_redo_r1.py."""
    from unittest import mock as _m
    p = _m.patch("blend_model.DERIVED_R1", False)
    p.start()
    _SWITCH_OFF.append(p)


def tearDownModule():
    while _SWITCH_OFF:
        _SWITCH_OFF.pop().stop()


if __name__ == "__main__":
    unittest.main()
