"""The return lean (blend_model.RET_LEAN_*, reports/research_return_points.md): this week's row of a kick or punt
returner leans toward the Base model as his return history (om_ret) grows. Wired, switched OFF. Standard library
(the research helpers' tests skip without numpy)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "dev"), str(ROOT / "scripts" / "dev" / "returnpts")]

import blend_live as BL  # noqa: E402
import blend_model as BM  # noqa: E402

try:
    import numpy as np
except ImportError:      # CI has no numpy
    np = None


def _model(pos="WR"):
    spec = {"kind": "mean", "members": ["champ", "L2"], "series": "E4", "shift": 0.0}
    return BM.Blend({"pos": pos, "members": {}, "recipes": {"this_week": spec, "later": spec}})


def on(*pos):
    return mock.patch.object(BM, "RET_LEAN_POS", tuple(pos))


class Off(unittest.TestCase):
    def test_the_switch_is_on_at_wr_only(self):
        self.assertEqual(BM.RET_LEAN_POS, ("WR",))

    def test_off_changes_nothing(self):
        with on():
            self._off_changes_nothing()

    def _off_changes_nothing(self):
        big = {"om_ret": 9.0}
        for pos in ("WR", "RB", "TE"):
            self.assertEqual(BM.ret_lean_weight(big, pos), 0.0)
            for imp in (None, 22.0, 10.0, 31.0):
                self.assertEqual(BM.lean_weight_for(imp, pos, big), BM.lean_weight_for(imp, pos, {}))
        mem = {"champ": 12.0, "L2": 8.0}
        x = {"implied": 22.0, "om_ret": 9.0}
        o = BL.finish(_model(), mem, 12.5, x, "this")
        self.assertEqual(o["lean"], 0.0)
        self.assertAlmostEqual(o["median"], o["median_raw"])


class On(unittest.TestCase):
    def test_registered(self):
        self.assertEqual((BM.RET_LEAN_COL, BM.RET_LEAN_W), ("om_ret", BM.LEAN_MAX))
        self.assertAlmostEqual(BM.RET_LEAN_FULL, 40.0 / 15.0)
        self.assertIn(BM.RET_LEAN_COL, BL.ROW_KEEP)          # a fast build re-leans from the private copy

    def test_weight(self):
        full = BM.RET_LEAN_FULL
        with on("WR"):
            for v, want in ((0.0, 0.0), (full / 2, 0.25), (full, 0.5), (3 * full, 0.5), (None, 0.0),
                            (float("nan"), 0.0), (-1.0, 0.0), ("x", 0.0)):
                self.assertAlmostEqual(BM.ret_lean_weight({"om_ret": v}, "WR"), want, msg=repr(v))
            self.assertEqual(BM.ret_lean_weight({}, "WR"), 0.0)
            self.assertEqual(BM.ret_lean_weight(None, "WR"), 0.0)
            self.assertEqual(BM.ret_lean_weight({"om_ret": full}, "RB"), 0.0)      # only the listed positions
            self.assertEqual(BM.lean_weight_for(22.0, "RB", {"om_ret": full}), 0.0)

    def test_the_larger_weight_wins(self):
        full = BM.RET_LEAN_FULL
        with on("WR"):
            self.assertAlmostEqual(BM.lean_weight_for(22.0, "WR", {"om_ret": full / 2}), 0.25)
            line = BM.lean_weight(28.0, "WR")                                          # (6 - 3) / 9 x 0.5
            self.assertAlmostEqual(line, 1.0 / 6.0)
            self.assertAlmostEqual(BM.lean_weight_for(28.0, "WR", {"om_ret": full / 10}), line)
            self.assertAlmostEqual(BM.lean_weight_for(28.0, "WR", {"om_ret": full}), 0.5)
            self.assertAlmostEqual(BM.lean_weight_for(22.0, "WR", {"om_ret": 0.1, "q_swap": 1.0}), 0.5)   # QB change
            self.assertAlmostEqual(BM.lean_weight_for(34.0, "WR", {"om_ret": full}), 0.5)       # never over the maximum
            self.assertEqual(BM.lean_weight_for(22.0, "WR", None), 0.0)                # no row: the line lean only

    def test_this_week_only_and_the_guard_basis(self):
        mem = {"champ": 12.0, "L2": 8.0}
        x = {"implied": 22.0, "om_ret": BM.RET_LEAN_FULL}
        with on("WR"):
            o = BL.finish(_model(), mem, 12.5, x, "this")
            self.assertEqual(o["lean"], 0.5)
            self.assertAlmostEqual(o["median_raw"], 10.0)            # the output guard's basis stays unleaned
            self.assertAlmostEqual(o["median"], 11.0)                # half way to the Base model's 12
            self.assertEqual(BL.finish(_model(), mem, 12.5, x, "next")["lean"], 0.0)
            self.assertEqual(BL.finish(_model(), mem, 12.5, x, "neutral")["lean"], 0.0)
            self.assertEqual(BL.finish(_model("RB"), mem, 12.5, x, "this")["lean"], 0.0)

    def test_fast_equals_full(self):
        m = _model()
        row = {"implied": 22.0, "om_ret": 2.0, "qb_good_delta": 0.0, "q_swap": 0, "om_newqb": 0.0, "om_lead": None,
               "om_g": 9}
        x = {c: row.get(c) for c in BL.ROW_KEEP}
        mem = {"champ": 12.0, "L2": 8.0}
        with on("WR"):
            full = m.from_members(mem, 12.5, row, "this_week", implied=row["implied"], qb_row=row)
            fast = BL.finish(m, mem, 12.5, x, "this")
        self.assertAlmostEqual(full["lean"], 0.5 * 2.0 / BM.RET_LEAN_FULL)
        self.assertAlmostEqual(fast["median"], full["median"])
        self.assertAlmostEqual(fast["mean"], full["mean"])


def _rank_member(extra=False):
    """A rank member as train_blend.fit_r3m exports it: one hinge, the not-ranked flag, (om_ret)."""
    cols = [["ecr_wk_l", 3.0, 3.0, 1.0, -2.0], ["ecr_wk_l>2", 1.0, 1.0, 1.0, -0.5], ["ecr_wk_na", 0.0, 0.0, 1.0, 0.0]]
    m = {"kind": "rank", "b": 8.0, "clip": 5.0, "knots": [2.0], "esh": False, "cols": cols}
    if extra:
        m["cols"] = cols + [["om_ret", 0.4, 0.4, 1.0, 1.2]]
        m["extra"] = ["om_ret"]
    return m


def _ranked_model(extra):
    plain = {"kind": "mean", "members": ["champ", "L2"], "series": "E4", "shift": 0.0}
    ranked = {"kind": "weighted", "members": ["champ", "L2", "R3m"], "weights": [0.25, 0.25, 0.5], "series": "R3",
              "shift": 0.0}
    return BM.Blend({"pos": "WR", "members": {"R3m": _rank_member(extra)},
                     "recipes": {"this_week": {"ranked": ranked, "unranked": plain}, "later": plain}})


class RankMemberReadsReturns(unittest.TestCase):
    """The lasting fix (reports/research_return_blend.md): om_ret as an input of the rank member, behind
    blend_model.RANK_RET_POS, on at WR (owner, 16 Dec 2026). The scorer follows the export; a member that reads the
    returns retires the lean. Switched off (()), nothing changes."""

    ROW = {"ecr_wk_l": 3.5, "ecr_wk_na": 0.0, "om_ret": 3.0}

    def test_on_at_wr_only(self):
        self.assertEqual(BM.RANK_RET_POS, ("WR",))
        self.assertEqual(BM.RANK_RET_COL, BM.RET_LEAN_COL)
        self.assertEqual(BM.rank_extra("WR"), ("om_ret",))
        self.assertEqual(BM.input_tag("WR")["rank_extra"], ["om_ret"])
        for pos in ("RB", "TE"):
            self.assertEqual(BM.rank_extra(pos), ())
            self.assertNotIn("rank_extra", BM.input_tag(pos))

    def test_off_changes_nothing(self):
        with mock.patch.object(BM, "RANK_RET_POS", ()):
            for pos in ("WR", "RB", "TE"):
                self.assertEqual(BM.rank_extra(pos), ())
                self.assertNotIn("rank_extra", BM.input_tag(pos))   # the walk-forward tag is exactly the earlier one
        with mock.patch.object(BM, "RANK_RET_POS", ("WR",)):
            self.assertEqual(BM.rank_extra("WR"), ("om_ret",))
            self.assertEqual(BM.rank_extra("RB"), ())
            self.assertEqual(BM.input_tag("WR")["rank_extra"], ["om_ret"])
            self.assertNotIn("rank_extra", BM.input_tag("TE"))

    def test_an_export_without_the_input_scores_as_before(self):
        m = _rank_member()
        want = 8.0 - 2.0 * 0.5 - 0.5 * 0.5
        for switch in ((), ("WR",)):                                 # the scorer follows the export, not the switch
            with mock.patch.object(BM, "RANK_RET_POS", switch):
                self.assertEqual(BM.rank_basis(m, self.ROW), [3.5, 1.5, 0.0])
                self.assertAlmostEqual(BM.score_rank(m, self.ROW), want)
                self.assertAlmostEqual(BM.score_rank(m, dict(self.ROW, om_ret=0.0)), want)

    def test_a_member_with_the_input_reads_the_returns(self):
        m = _rank_member(extra=True)
        base = 8.0 - 2.0 * 0.5 - 0.5 * 0.5
        self.assertEqual(BM.rank_basis(m, self.ROW), [3.5, 1.5, 0.0, 3.0])
        self.assertAlmostEqual(BM.score_rank(m, self.ROW), base + 1.2 * (3.0 - 0.4))
        self.assertAlmostEqual(BM.score_rank(m, dict(self.ROW, om_ret=0.0)), base - 1.2 * 0.4)
        self.assertAlmostEqual(BM.score_rank(m, {"ecr_wk_l": 3.5, "ecr_wk_na": 0.0}), base)     # missing: the fill
        self.assertIsNone(BM.score_rank(m, {"om_ret": 3.0}))                                     # no scrape, no number

    def test_the_lean_retires_only_when_the_member_reads_the_returns(self):
        mem = {"champ": 12.0, "L2": 8.0, "R3m": 6.0}
        x = {"implied": 22.0, "om_ret": BM.RET_LEAN_FULL}
        old, new = _ranked_model(False), _ranked_model(True)
        self.assertFalse(old.rank_reads_returns())
        self.assertTrue(new.rank_reads_returns())
        self.assertFalse(_model().rank_reads_returns())              # no rank member at all
        with on("WR"):
            self.assertEqual(BL.finish(old, mem, 12.5, x, "this")["lean"], 0.5)
            o = BL.finish(new, mem, 12.5, x, "this")
            self.assertEqual(o["lean"], 0.0)
            self.assertAlmostEqual(o["median"], o["median_raw"])
            line = BM.lean_weight(28.0, "WR")                        # the line and QB-change leans stay
            self.assertAlmostEqual(BL.finish(new, mem, 12.5, dict(x, implied=28.0), "this")["lean"], line)
            self.assertEqual(BL.finish(new, mem, 12.5, dict(x, q_swap=1.0), "this")["lean"], BM.QB_LEAN_W)
            self.assertEqual(BM.lean_weight_for(22.0, "WR", x, ret=False), 0.0)
            self.assertEqual(BM.lean_weight_for(22.0, "WR", x), 0.5)

    def test_a_walk_forward_file_of_the_other_design_is_refused(self):
        def st(tag, weeks):
            return {"inputs": tag, "weeks": {f"2026|{w}": {"inputs": t} for w, t in weeks.items()}}
        with mock.patch.object(BM, "RANK_RET_POS", ()):
            off = BM.input_tag("WR")
            self.assertIsNone(BM.wf_input_problem(st(off, {11: off, 12: off}), "WR"))
        with mock.patch.object(BM, "RANK_RET_POS", ("WR",)):
            new = BM.input_tag("WR")
            self.assertIsNone(BM.wf_input_problem(st(new, {11: new, 12: new}), "WR"))
            self.assertIn("rank member", BM.wf_input_problem(st(off, {11: off}), "WR") or "")
            self.assertIn("was fitted with the extra inputs []", BM.wf_input_problem(st(off, {}), "WR") or "")
            self.assertIn("was fitted with the extra inputs []", BM.wf_input_problem(st(off, {11: new}), "WR") or "")
            self.assertIn("2026|12", BM.wf_input_problem(st(new, {11: new, 12: off}), "WR") or "")
        with mock.patch.object(BM, "RANK_RET_POS", ()):
            self.assertIn("rank member", BM.wf_input_problem(st(new, {11: new}), "WR") or "")   # switched back off
            self.assertIn("2026|11", BM.wf_input_problem(st(off, {11: new, 12: off}), "WR") or "")
        self.assertIsNone(BM.wf_input_problem(st(new, {11: new, 12: new}), "WR"))            # as shipped: on


@unittest.skipIf(np is None, "numpy not installed (the training job)")
class RankMemberFit(unittest.TestCase):
    """train_blend.fit_r3m on a small synthetic matrix: off = the member on the rank alone; on = om_ret added from
    the legacy block, recorded as "extra", and the scorer reproduces the fit's own numbers."""

    def _inputs(self):
        sys.path[:0] = [str(ROOT / "scripts" / "dev" / "bakeoff"), str(ROOT / "scripts" / "dev" / "bakeoff" / "ranks")]
        import types
        rng = np.random.default_rng(3)
        n = 600
        season = np.repeat([2024, 2025], n // 2)
        week = np.tile(np.repeat(np.arange(1, 16), n // 30), 2)
        lr = rng.uniform(0.0, 4.5, n)
        ret = np.where(rng.uniform(size=n) < 0.3, rng.uniform(0.5, 4.0, n), 0.0)
        y = np.maximum(16.0 - 3.0 * lr + 1.0 * ret + rng.normal(0, 2.0, n), 0.0)
        lr[::17] = np.nan                                            # rows with no weekly scrape
        M = types.SimpleNamespace(pos="WR", n=n, season=season, week=week, y=y, legacy=["om_g", "om_ret"],
                                  L=np.column_stack([np.ones(n), ret]),
                                  before=lambda s, w: (season < s) | ((season == s) & (week < w)))
        R = np.column_stack([lr, np.zeros(n)])
        R[:, 1] = rng.uniform(size=n) < 0.1
        return types.SimpleNamespace(M=M, pos="WR", ranks=lambda: (R, ["ecr_wk_l", "ecr_wk_na"])), lr, ret

    def test_off_is_the_rank_alone_and_on_adds_the_returns(self):
        import train_blend as TB
        I, lr, ret = self._inputs()
        with mock.patch.object(BM, "RANK_RET_POS", ()):
            off = TB.fit_r3m(I, 2025, 10)
        self.assertEqual(TB.fit_r3m(I, 2025, 10)["extra"], ["om_ret"])   # as shipped: on at WR
        self.assertNotIn("extra", off)
        self.assertNotIn("om_ret", [c[0] for c in off["cols"]])
        with mock.patch.object(BM, "RANK_RET_POS", ("WR",)):
            on_ = TB.fit_r3m(I, 2025, 10)
            self.assertEqual(TB.fit_r3m(I, 2025, 10), on_)           # the same answer every run
        with mock.patch.object(BM, "RANK_RET_POS", ("RB",)):         # another position's switch changes nothing here
            self.assertEqual(TB.fit_r3m(I, 2025, 10), off)
        self.assertEqual(on_["extra"], ["om_ret"])
        self.assertEqual([c[0] for c in on_["cols"]], [c[0] for c in off["cols"]] + ["om_ret"])
        self.assertEqual(on_["fit"]["rows"], off["fit"]["rows"])
        name, _fill, _mu, sd, beta = on_["cols"][-1]
        self.assertGreater(beta / sd, 0.5)                           # about 1 point per return point a game
        self.assertLess(beta / sd, 1.5)
        row = {"ecr_wk_l": 2.0, "ecr_wk_na": 0.0}
        self.assertAlmostEqual(BM.score_rank(on_, dict(row, om_ret=3.0)) - BM.score_rank(on_, dict(row, om_ret=0.0)),
                               3.0 * beta / sd)
        self.assertAlmostEqual(BM.score_rank(off, dict(row, om_ret=3.0)), BM.score_rank(off, dict(row, om_ret=0.0)))
        self.assertFalse(np.isnan(lr).all())


class RankReturnsGuard(unittest.TestCase):
    """Review of the return-blend round: om_ret, once an input of the rank member, is in the export's per-column
    guard, so a live week that loses it (every row scored at the fill) falls back instead of serving silently."""

    PROFILE = [0.45, 0.03, 0.0, 6.0, 0.45, 1.1, 0.0]      # train_blend.column_profile's fields for om_ret

    def _model(self):
        import types
        return types.SimpleNamespace(pos="WR", exp={"guards": {"columns": {"cols": {"om_ret": self.PROFILE}}}})

    def _rows(self, n=60, ret=True):
        return [{"pid": str(i), "ecr_wk_l": 2.0, "ecr_wk_na": 0.0,
                 "om_ret": ((3.0 if i % 10 == 0 else 1.0 if i % 4 == 0 else 0.0) if ret else None)} for i in range(n)]

    def test_live_week_with_and_without_the_column(self):
        ok, det = BL.column_guard(self._model(), self._rows(), 12)
        self.assertTrue(ok, det)
        self.assertEqual(det["checked"], 1)
        ok, det = BL.column_guard(self._model(), self._rows(ret=False), 12)
        self.assertFalse(ok)
        self.assertEqual(det["tripped"][0][0], "om_ret")
        self.assertIn("null share", det["tripped"][0][1])
        stuck = [dict(r, om_ret=0.0) for r in self._rows()]             # the column stuck at 0: no returner at all
        self.assertFalse(BL.column_guard(self._model(), stuck, 12)[0])

    @unittest.skipIf(np is None, "numpy not installed (the training job)")
    def test_the_export_profiles_and_scans_it(self):
        import train_blend as TB
        from tests.test_blend_model import TestInfluence
        toy = TestInfluence("toy")
        T, _, inp, exp = toy.toy()
        rng = np.random.default_rng(5)
        ret = np.where(rng.uniform(size=inp.M.n) < 0.4, rng.uniform(0.5, 4.0, inp.M.n), 0.0)
        inp.M.legacy, inp.M.L = ["om_ret"], ret[:, None]
        plain = T.influence(inp, 2026, 5, exp)
        self.assertNotIn("om_ret", plain["this_week"])                  # a member on the rank alone: no influence
        self.assertNotIn("om_ret", T.influential(inp, 2026, 5, exp, top=3, floor=0.0)["cols"])
        self.assertEqual(TB.rank_member_extra(exp["members"]), [])
        rank = [n for n, m in exp["members"].items() if m["kind"] == "rank"]
        self.assertEqual(len(rank), 1)
        m = exp["members"][rank[0]]
        m["cols"] = list(m["cols"]) + [["om_ret", 0.5, 0.5, 1.0, 1.2]]
        m["extra"] = ["om_ret"]
        self.assertEqual(TB.rank_member_extra(exp["members"]), ["om_ret"])
        got = T.influence(inp, 2026, 5, exp)
        want = max(toy.brute(T, np, inp, exp, "this_week", "om_ret", f) for f in T.INFLUENCE_FACTORS)
        self.assertGreater(want, 0.0)
        self.assertAlmostEqual(got["this_week"].get("om_ret", 0.0), want, places=9)
        self.assertNotIn("om_ret", got["later"])                        # the rank member is this week's only
        with mock.patch.object(BM, "RANK_RET_POS", (inp.pos,)):
            self.assertTrue(np.array_equal(T.col_values(inp, "om_ret"), ret))
            g = T.influential(inp, 2026, 5, exp, top=1, floor=10.0)     # under any floor, outside any top: profiled
            self.assertEqual(g["top"]["this_week"], [])
            self.assertEqual(list(g["cols"]), ["om_ret"])
            self.assertEqual(g["cols"]["om_ret"][6], 0.0)               # the null share
            self.assertAlmostEqual(g["cols"]["om_ret"][3], float(np.quantile(ret, 0.995)), places=3)
            g = T.influential(inp, 2026, 5, exp, top=1, floor=0.0)
            self.assertIn("om_ret", [c for c, _ in g["top"]["this_week"]])   # listed wherever influential
        self.assertIsNone(T.col_values(inp, "om_ret"))                  # off: the store's columns only, as before


@unittest.skipIf(np is None, "numpy not installed (research helpers)")
class Research(unittest.TestCase):
    """scripts/dev/returnpts/persistence.py: every history is games strictly before the game it predicts."""

    def setUp(self):
        import persistence as P
        self.P = P

    def _G(self, last_ret):
        # (week, return points, scrimmage points, return yards, pos, returns)
        g = [(w, 2.0, 5.0, 30.0, "WR", 2.0) for w in range(1, 9)]
        g.append((9, last_ret, 5.0, last_ret * 15.0, "WR", 1.0 if last_ret else 0.0))
        return {("a", 2025): g, ("b", 2025): [(w, 4.0 + w % 2, 7.0, 60.0, "WR", 3.0) for w in range(1, 10)]}

    def test_history_is_point_in_time(self):
        a = self.P.predict_slopes(self._G(2.0), lo_ret=1.0)
        b = self.P.predict_slopes(self._G(50.0), lo_ret=1.0)
        self.assertEqual(a["n"], b["n"])                    # the last game's own points never pick or move its row
        ra = self.P.turnover(self._G(0.0), 20.0)
        rb = self.P.turnover(self._G(2.0), 20.0)
        self.assertEqual(ra["k1"]["n"], rb["k1"]["n"])
        self.assertLess(ra["k1"]["any_return"], rb["k1"]["any_return"])      # the lost role shows in the outcome

    def test_lag_and_split_half(self):
        steady = [np.array([3.0, 3.1, 2.9, 3.0, 3.2, 2.8, 3.0, 3.1]), np.array([0.0, 0.1, 0.0, 0.2, 0.0, 0.1, 0.0, 0.1]),
                  np.array([6.0, 6.2, 5.9, 6.1, 6.0, 5.8, 6.1, 6.0])]
        raw, _, n = self.P.lag1(steady)
        self.assertEqual(n, 21)
        self.assertGreater(raw, 0.9)
        r, sb = self.P.split_half(steady)
        self.assertGreater(r, 0.99)
        self.assertGreaterEqual(sb, r)
        c = self.P.components(steady)
        self.assertGreater(c["true_sd"], c["game_sd"])       # players differ far more than their games do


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
