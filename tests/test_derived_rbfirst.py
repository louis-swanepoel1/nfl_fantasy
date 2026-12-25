"""derived_rbfirst: the RB first-game shift sits behind a switch that is off, and moves only the registered rows when
on (offline, synthetic, standard library)."""
import re
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import derived_rbfirst as D  # noqa: E402
import model  # noqa: E402

ON = frozenset({"RB_FIRST_GAME"})


class FakeData:
    """The few History fields rb_first_inputs and spikes read: team totals, rows by team-week, the gsis map."""

    def __init__(self, rows, weeks=(1, 2, 3, 4), team="DET"):
        self.team = {(team, w): {"tgt": 30.0, "car": 25.0} for w in weeks}
        self.by_team_week = {}
        for w, gsis, car in rows:
            self.by_team_week.setdefault((team, w), []).append({"player_id": gsis, "targets": 0, "carries": car})
        self.out_now = ()

    @staticmethod
    def gsis_for(sp):
        return sp.get("gsis")


def league(a_status="Out", a_share=13.0, a_played_prev=True, b_pos="RB"):
    """DET, Week 5: back A (the key back, a_share of 25 carries a game), B (8 a game, top-1 present once A is out),
    C (4 a game, a stand-in). A played Week 4 unless a_played_prev is False."""
    rows = []
    for w in (1, 2, 3, 4):
        if w < 4 or a_played_prev:
            rows.append((w, "gA", a_share))
        rows += [(w, "gB", 8.0), (w, "gC", 4.0)]
    d = FakeData(rows)
    sp = {"a": {"position": "RB", "team": "DET", "gsis": "gA", "full_name": "A Back", "injury_status": a_status},
          "b": {"position": b_pos, "team": "DET", "gsis": "gB", "full_name": "B Back", "injury_status": None},
          "c": {"position": "RB", "team": "DET", "gsis": "gC", "full_name": "C Back", "injury_status": None}}
    vals = {k: {"healthy": 10.0, "value": 9.0, "p_play": 0.9, "mean": 11.0, "recipe": "E3+s"} for k in sp}
    ctx = SimpleNamespace(cur=d, matrix_values=vals)
    inp = SimpleNamespace(sleeper_players=sp, injury_source="nflverse", injuries=None)
    return ctx, inp, vals


def run(ctx, inp, vals, on=True):
    with mock.patch.object(D, "ON", ON if on else frozenset()):
        mv, pv = model.rb_first_game(ctx, inp, 5, vals, vals, [])
    return mv


class DerivedRbfirstTest(unittest.TestCase):
    def test_committed_file_is_off(self):
        self.assertEqual(D.ON, frozenset())
        src = (ROOT / "scripts" / "derived_rbfirst.py").read_text()
        self.assertRegex(src, re.compile(r"^ON = frozenset\(\)$", re.M))

    def test_values(self):
        self.assertEqual(D.SHIFT, 1.5888)        # reports/research_rb_first_game.json variants.net_median_k20.d_2027

    def test_bar_is_spikes_key_share(self):
        import blend_model as BM
        import spikes
        self.assertEqual(D.KEY_SHARE, spikes.KEY_SHARE["RB"])
        self.assertEqual(D.KEY_SHARE, BM.TRIG_KEY_CSH)

    def test_off_returns_served_exactly(self):
        for served in (7.3, 0.0, 12.25):
            for pos in ("RB", "WR", "TE"):
                for top1 in (True, False):
                    for new in (None, 0.0, 0.39, 0.40, 0.9):
                        self.assertIs(D.shift(served, pos, top1, new), served)

    def test_on_moves_registered_rows_only(self):
        with mock.patch.object(D, "ON", ON):
            self.assertAlmostEqual(D.shift(4.0, "RB", True, 0.40), 4.0 + D.SHIFT)
            self.assertAlmostEqual(D.shift(4.0, "RB", True, 0.75), 4.0 + D.SHIFT)
            self.assertEqual(D.shift(4.0, "RB", False, 0.75), 4.0)   # stand-in
            self.assertEqual(D.shift(4.0, "RB", True, 0.0), 4.0)     # second game: share not new
            self.assertEqual(D.shift(4.0, "RB", True, None), 4.0)
            self.assertEqual(D.shift(4.0, "RB", True, 0.39), 4.0)    # a 39% back
            self.assertEqual(D.shift(4.0, "WR", True, 0.75), 4.0)
            self.assertEqual(D.shift(4.0, "TE", True, 0.75), 4.0)
            with mock.patch.object(D, "SHIFT", -6.0):
                self.assertEqual(D.shift(4.0, "RB", True, 0.5), 0.0)   # floored at 0

    def test_team_definition(self):
        sh = {"gA": 0.52, "gB": 0.32, "gC": 0.16}
        got = model.rb_first_team({"b": "gB", "c": "gC"}, {"a": "gA"}, sh, {"gA", "gB", "gC"})
        self.assertEqual(got, {"b": (True, 0.52), "c": (False, 0.52)})
        got = model.rb_first_team({"b": "gB", "c": "gC"}, {"a": "gA"}, sh, {"gB", "gC"})    # A missed last game
        self.assertEqual(got, {"b": (True, 0.0), "c": (False, 0.0)})
        got = model.rb_first_team({"b": "gB", "c": "gC"}, {}, sh, {"gA", "gB"})             # nobody out
        self.assertEqual(got["b"], (True, 0.0))
        tie = model.rb_first_team({"b": "gB", "c": "gC"}, {"a": "gA"}, {"gA": 0.5, "gB": 0.25, "gC": 0.25}, {"gA"})
        self.assertEqual([k for k, v in tie.items() if v[0]], [])                           # a tie: no top-1

    def test_off_wiring_returns_same_objects(self):
        ctx, inp, vals = league()
        pv = dict(vals)
        mv2, pv2 = model.rb_first_game(ctx, inp, 5, vals, pv, [])
        self.assertIs(mv2, vals)
        self.assertIs(pv2, pv)

    def test_on_wiring_moves_the_promoted_back(self):
        ctx, inp, vals = league()
        mv = run(ctx, inp, vals)
        self.assertAlmostEqual(mv["b"]["healthy"], round(10.0 + D.SHIFT, 2))
        self.assertAlmostEqual(mv["b"]["value"], round((10.0 + D.SHIFT) * 0.9, 2))
        self.assertEqual(mv["b"]["mean"], 11.0)                      # the median is shifted, not the mean
        self.assertEqual(mv["b"][D.MARK], round(D.SHIFT, 4))
        self.assertEqual(mv["c"], vals["c"])                         # the stand-in
        self.assertEqual(mv["a"], vals["a"])                         # the back who is out
        self.assertEqual(vals["b"]["healthy"], 10.0)                 # the input is not changed

    def test_on_doubtful_counts_as_out(self):
        ctx, inp, vals = league(a_status="Doubtful")
        self.assertIn(D.MARK, run(ctx, inp, vals)["b"])

    def test_on_nothing_moves_off_the_event(self):
        for kw in ({"a_status": "Questionable"},     # a teammate only in doubt
                   {"a_status": None},               # healthy
                   {"a_played_prev": False},         # second game without him: not new
                   {"a_share": 7.0},                 # under 40% of the carries
                   {"b_pos": "WR"}):                 # B is a receiver: C becomes the top-1 back
            ctx, inp, vals = league(**kw)
            mv = run(ctx, inp, vals)
            moved = sorted(k for k in mv if D.MARK in mv[k])
            if kw.get("b_pos") == "WR":
                self.assertEqual(moved, ["c"], kw)   # the top-1 back present is C; the receiver never moves
            else:
                self.assertEqual(moved, [], kw)

    def test_on_hurt_pending_is_in_doubt(self):
        ctx, inp, vals = league()
        vals["a"]["p_basis"] = "hurt"
        vals["a"]["p_play"] = 0.4
        with mock.patch.object(model, "hurt_pending", lambda e: e.get("p_basis") == "hurt"):
            mv = run(ctx, inp, vals)
        self.assertNotIn(D.MARK, mv["b"])

    def test_on_skips_unserved_and_frozen(self):
        ctx, inp, vals = league()
        vals["b"] = dict(vals["b"], recipe=None)
        self.assertNotIn(D.MARK, run(ctx, inp, vals)["b"])
        ctx, inp, vals = league()
        vals["b"] = dict(vals["b"], pregame_frozen=True)
        self.assertNotIn(D.MARK, run(ctx, inp, vals)["b"])

    def test_failure_keeps_values_and_warns(self):
        ctx, inp, vals = league()
        warnings = []
        with mock.patch.object(D, "ON", ON), mock.patch.object(model, "rb_first_inputs", side_effect=KeyError("x")):
            mv, pv = model.rb_first_game(ctx, inp, 5, vals, vals, warnings)
        self.assertIs(mv, vals)
        self.assertTrue(warnings and warnings[0].startswith("RB first-game shift not applied"))

    def test_blend_values_calls_it_on_this_week_only(self):
        src = (ROOT / "scripts" / "model.py").read_text()
        body = src[src.index("def blend_values("):src.index("NO_NEUTRAL_MEDIAN = (")]
        self.assertIn("mv, pv = rb_first_game(ctx, inp, wk, mv, pv, warnings)", body)
        self.assertEqual(src.count("= rb_first_game("), 1)


if __name__ == "__main__":
    unittest.main()
