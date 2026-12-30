"""The later-week line estimate behind its switch (scripts/line_estimate.py; data/line_estimate_switch.json, K, DEF
and volume ON by the owner's word, 26 Dec 2026: "Def, k and volume on"; reports/line_estimate_live.md). Standard library only, no network: the synthetic league of
tests/fixtures.py (Week 5 build, lines posted through Week 5, none after) and the exported 2026 fixture.

Covers: the repo's switch is all on, and the shipped switch moves only weeks after next with no posted line (this
week, next week and posted lines never), falls back to today's line with a page warning on stale or missing
parameters, and flipping any reader to false restores today's number exactly; off, missing or unreadable = the board byte for byte as Data.lines makes it;
a hook that uses the estimate with the switch off fails that check; one reader on moves only its positions' weeks
after next (ros.weekly from build week + 2, and sums on them), never this week, next week or another position; any
doubt (params missing, another season, a solve that fails, a team under 2 games) gives today's line with a page
warning; the standard-library estimate reproduces lines.py's numpy nested pick on 2026 origins (to 0.1).
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import fixtures  # noqa: E402
import kdef  # noqa: E402
import line_estimate as LE  # noqa: E402
import model  # noqa: E402

OFF = {"K": False, "DEF": False, "volume": False}
ON = {"K": True, "DEF": True, "volume": True}
POSITIONS = {"K": ("K",), "DEF": ("DEF",), "volume": ("RB", "WR", "TE")}
FIXTURE = ROOT / "tests" / "data" / "line_estimate_2026.json"
SKILL = ("RB", "WR", "TE")
# Synthetic settings for the four-team league (the real export's priors are NFL teams).
TEST_PARAMS = {"season": fixtures.SEASON, "picked": "R_mix",
               "ratings": {k: {"lam": 2.0, "carry": 0.5, "shrink": 0.98, "prior": {}, "base": [0, 0, 0, 0]}
                           for k in ("R_pts", "R_mkt")}}


sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/assets_skip.py
from assets_skip import needs_assets  # noqa: E402  (private assets: skip with the reason when absent)


def todays(d, team, week, reader, ctx=None):
    """The hook as it was: Data.lines for every reader."""
    return d.lines(team, week)


_BASE: dict = {}


def dump(board: dict) -> str:
    return json.dumps(board, sort_keys=True, default=str)


class Builds(unittest.TestCase):
    """Boards built on the fixture with a switch file and params of the test's choosing."""

    def build(self, readers=None, params=TEST_PARAMS, switch_text=None, hook=None, shipped=False):
        """shipped: the repo's own data/line_estimate_switch.json (SWITCH not patched)."""
        with tempfile.TemporaryDirectory() as tmp:
            sw = Path(tmp) / "switch.json"
            if switch_text is not None:
                sw.write_text(switch_text)
            elif readers is not None:
                sw.write_text(json.dumps({"note": "test", "readers": readers}))
            pp = Path(tmp) / "params.json"
            if params is not None:
                pp.write_text(json.dumps(params))
            patches = [mock.patch.object(LE, "PARAMS", pp)]
            if not shipped:
                patches.append(mock.patch.object(LE, "SWITCH", sw))
            if hook is not None:
                patches.append(mock.patch.object(LE, "lines", hook))
            for p in patches:
                p.start()
            try:
                return model.build_board(fixtures.inputs())
            finally:
                for p in reversed(patches):
                    p.stop()

    def baseline(self) -> dict:
        """The board with the hook as it was (Data.lines for every reader), built once."""
        if "board" not in _BASE:
            _BASE["board"] = self.build(readers=OFF, hook=todays)
        return _BASE["board"]


class SwitchFile(unittest.TestCase):
    def test_repo_file_has_every_reader_on(self):
        self.assertEqual(LE.load_switch(), ON)
        doc = json.loads(LE.SWITCH.read_text())
        self.assertIn("reports/line_estimate_live.md", doc["note"])
        self.assertIn('"Def, k and volume on"', doc["note"])               # the owner's word
        self.assertIn("season guard", doc["note"])
        self.assertEqual(set(doc["readers"]), set(LE.READERS))
        self.assertTrue(all(v is True for v in doc["readers"].values()))

    def test_missing_or_unreadable_is_off(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(LE.load_switch(Path(d) / "nope.json"), OFF)
            bad = Path(d) / "bad.json"
            bad.write_text("{not json")
            self.assertEqual(LE.load_switch(bad), OFF)
            bad.write_text(json.dumps({"readers": {"K": "yes", "DEF": 1, "volume": None}}))
            self.assertEqual(LE.load_switch(bad), OFF)            # only a literal true switches on
            bad.write_text(json.dumps({"readers": ["K"]}))
            self.assertEqual(LE.load_switch(bad), OFF)

    @needs_assets("data/line_estimate_params.json")
    def test_repo_params_are_this_season_and_complete(self):
        p = LE.load_params()
        self.assertIsNotNone(p)
        self.assertIn(p["picked"], ("E0", "R_pts", "R_mkt", "R_mix"))
        for k in ("R_pts", "R_mkt"):
            r = p["ratings"][k]
            self.assertEqual(len(r["base"]), 4)
            self.assertEqual(len(r["prior"]), 32)


class Off(Builds):
    def test_off_missing_and_unreadable_leave_the_board_identical(self):
        ref = dump(self.baseline())
        self.assertEqual(dump(self.build(readers=OFF)), ref)
        self.assertEqual(dump(self.build(readers=None)), ref)                 # no switch file
        self.assertEqual(dump(self.build(switch_text="{broken")), ref)
        self.assertEqual(dump(self.build(readers=OFF, params=None)), ref)     # off: params never read

    def test_a_hook_that_ignores_the_switch_fails_the_identity_check(self):
        """The check above must catch a broken hook: the estimate served with every switch off."""
        real = LE.lines

        def broken(d, team, week, reader, ctx=None):
            st = LE._state(d)
            st["switch"] = {r: True for r in LE.READERS}
            return real(d, team, week, reader, ctx)
        self.assertNotEqual(dump(self.build(readers=OFF, hook=broken)), dump(self.baseline()))

    def test_readers_call_the_one_hook(self):
        import inspect
        self.assertIn('LE.lines(d, team, week, "K"', inspect.getsource(kdef.KickerModel.project))
        self.assertIn('LE.lines(d, team, week, "DEF"', inspect.getsource(kdef.DefenseModel.project))
        self.assertIn('LE.lines(d, team, week, "volume"', inspect.getsource(model.TeamModel.project))


class On(Builds):
    """One reader on: only that reader's positions move, only in weeks after next."""

    WEEK = fixtures.WEEK

    def weekly(self, board):
        return {(p["id"], p["pos"]): (p.get("ros") or {}).get("weekly") or {} for p in board["players"]}

    def check_only(self, reader, positions):
        off, on = self.baseline(), self.build(readers=dict(OFF, **{reader: True}))
        a, b = self.weekly(off), self.weekly(on)
        moved = 0
        for key, wa in a.items():
            wb = b[key]
            for w in (self.WEEK, self.WEEK + 1):                 # this week and next never move
                self.assertEqual(wa.get(w), wb.get(w), (reader, key, w))
            if key[1] not in positions:
                self.assertEqual(wa, wb, (reader, key))          # another position: untouched
            else:
                moved += any(wa.get(w) != wb.get(w) for w in wa if int(w) >= self.WEEK + 2)
        self.assertGreater(moved, 0, f"{reader} on moved nothing")
        for p0, p1 in zip(off["players"], on["players"]):        # this week's number and next week's
            self.assertEqual(p0.get("exp_pts"), p1.get("exp_pts"))
            self.assertEqual(p0.get("healthy_pts"), p1.get("healthy_pts"))
            self.assertEqual(p0.get("range"), p1.get("range"))
        self.assertEqual(on["warnings"], off["warnings"])
        return off, on

    def test_k_only(self):
        self.check_only("K", ("K",))

    def test_def_only(self):
        self.check_only("DEF", ("DEF",))

    def test_volume_only(self):
        self.check_only("volume", SKILL)


class Shipped(Builds):
    """The repo's switch as shipped (all on): weeks after next with no posted line read the estimate."""

    WEEK = fixtures.WEEK
    weekly = On.weekly

    def test_shipped_switch_moves_only_unposted_weeks_after_next(self):
        off, on = self.baseline(), self.build(shipped=True)
        a, b = self.weekly(off), self.weekly(on)
        moved = {r: 0 for r in POSITIONS}
        for key, wa in a.items():
            wb = b[key]
            for w in (self.WEEK, self.WEEK + 1):                 # this week and next never move
                self.assertEqual(wa.get(w), wb.get(w), (key, w))
            for r, pos in POSITIONS.items():
                if key[1] in pos:
                    moved[r] += any(wa.get(w) != wb.get(w) for w in wa if int(w) >= self.WEEK + 2)
            if not any(key[1] in pos for pos in POSITIONS.values()):
                self.assertEqual(wa, wb, key)                    # QB: reads no estimated line
        self.assertTrue(all(moved.values()), moved)
        for p0, p1 in zip(off["players"], on["players"]):
            self.assertEqual(p0.get("exp_pts"), p1.get("exp_pts"))
            self.assertEqual(p0.get("healthy_pts"), p1.get("healthy_pts"))
            self.assertEqual(p0.get("range"), p1.get("range"))
        self.assertEqual(on["warnings"], off["warnings"])        # no page warning when the estimate serves

    def test_shipped_switch_falls_back_on_stale_or_missing_params(self):
        for params, words in ((dict(TEST_PARAMS, season=fixtures.SEASON - 1), f"are for {fixtures.SEASON - 1}"),
                              (None, "parameters are missing")):
            board = self.build(shipped=True, params=params)
            self.assertEqual(self.weekly(board), self.weekly(self.baseline()), words)
            self.assertTrue(any(words in w and "today's estimate" in w for w in board["warnings"]),
                            board["warnings"])

    def test_flipping_a_reader_off_restores_todays_number(self):
        ref = self.weekly(self.baseline())
        for r, pos in POSITIONS.items():
            got = self.weekly(self.build(readers=dict(ON, **{r: False})))
            for key, wa in ref.items():
                if key[1] in pos:
                    self.assertEqual(got[key], wa, (r, key))
        self.assertEqual(dump(self.build(readers=OFF)), dump(self.baseline()))


class Doubt(Builds):
    """Any doubt keeps today's line, with a plain page warning when a switch is on."""

    ALL = {"K": True, "DEF": True, "volume": True}

    def assert_todays_with(self, board, words):
        self.assertEqual(self.weekly(board), self.weekly(self.baseline()))
        self.assertTrue(any(words in w for w in board["warnings"]), board["warnings"])

    weekly = On.weekly

    def test_params_missing(self):
        self.assert_todays_with(self.build(readers=self.ALL, params=None), "parameters are missing")

    def test_params_for_another_season(self):
        self.assert_todays_with(self.build(readers=self.ALL, params=dict(TEST_PARAMS, season=2025)),
                                "parameters are for 2025")

    def test_solve_fails(self):
        with mock.patch.object(LE, "solve", side_effect=ValueError("singular")):
            self.assert_todays_with(self.build(readers=self.ALL), "line estimate failed")

    def test_under_two_games(self):
        games = [{"week": 1, "home": "A", "away": "B", "hs": 20, "as": 10, "spread": 3, "total": 40},
                 {"week": 2, "home": "A", "away": "C", "hs": 24, "as": 17, "spread": 3, "total": 41},
                 {"week": 2, "home": "B", "away": "D", "hs": 24, "as": 17, "spread": 3, "total": 41},
                 {"week": 6, "home": "A", "away": "C", "hs": None, "as": None, "spread": None, "total": None},
                 {"week": 6, "home": "B", "away": "D", "hs": None, "as": None, "spread": None, "total": None}]
        est = LE.Estimate(games, 3, TEST_PARAMS)
        self.assertIsNone(est.line("A", "C", 6))         # A 2 games, C 1: not enough
        self.assertIsNotNone(est.line("B", "A", 6))      # 2 and 2
        self.assertIsNone(est.line("C", "D", 6))         # 1 and 1


class Reproduces(unittest.TestCase):
    """The pure-Python estimate equals lines.py's numpy nested pick (the exported feed) on 2026 origins."""

    @needs_assets("data/line_estimate_params.json")
    def test_matches_the_exported_fixture(self):
        fix = json.loads(FIXTURE.read_text())
        params = LE.load_params()
        self.assertEqual(fix["season"], params["season"])
        n = 0
        worst = 0.0
        for w0, hs in fix["pick"].items():
            est = LE.Estimate(fix["games"], int(w0), params)
            for h, teams in hs.items():
                wk = int(w0) + int(h)
                for g in fix["games"]:
                    if g["week"] != wk or g["home"] not in teams:
                        continue
                    sp, tot = est.line(g["home"], g["away"], wk)
                    for t, sign in ((g["home"], 1.0), (g["away"], -1.0)):
                        worst = max(worst, abs(sign * sp - teams[t][0]), abs(tot - teams[t][1]))
                        n += 1
        self.assertGreater(n, 1000)
        self.assertLessEqual(worst, 0.1 + 1e-9)

    def test_solver(self):
        A = [[4.0, 1.0, 0.0], [1.0, 3.0, 1.0], [0.0, 1.0, 2.0]]
        x = LE.solve(A, [1.0, 2.0, 3.0])
        for row, b in zip(A, [1.0, 2.0, 3.0]):
            self.assertAlmostEqual(sum(a * xi for a, xi in zip(row, x)), b)
        with self.assertRaises(ValueError):
            LE.solve([[0.0, 0.0], [0.0, 0.0]], [1.0, 1.0])


class Hook(unittest.TestCase):
    """The hook itself on a stand-in Data: posted lines, this week and next week are Data.lines'."""

    def data(self):
        class D:
            season, week = 2026, 5
            games = {("A", w): {"opp": "B", "home": True, "spread": 3.0 if w <= 6 else None,
                                "total": 44.0 if w <= 6 else None} for w in range(1, 10)}
            games.update({("B", w): {"opp": "A", "home": False, "spread": -3.0 if w <= 6 else None,
                                     "total": 44.0 if w <= 6 else None} for w in range(1, 10)})
            score = {(t, w): ((27, 20) if t == "A" else (20, 27)) for t in "AB" for w in range(1, 5)}

            def lines(self, team, week):
                g = self.games[(team, week)]
                if g["spread"] is not None:
                    return g["spread"], g["total"], False
                return 0.0, 44.0, True
        return D()

    def test_only_unposted_weeks_after_next(self):
        with tempfile.TemporaryDirectory() as tmp:
            sw, pp = Path(tmp) / "s.json", Path(tmp) / "p.json"
            sw.write_text(json.dumps({"readers": {"K": True}}))
            pp.write_text(json.dumps(TEST_PARAMS))
            with mock.patch.object(LE, "SWITCH", sw), mock.patch.object(LE, "PARAMS", pp):
                d = self.data()
                self.assertEqual(LE.lines(d, "A", 5, "K"), (3.0, 44.0, False))     # this week
                self.assertEqual(LE.lines(d, "A", 6, "K"), (3.0, 44.0, False))     # next week, posted
                d.games[("A", 6)]["spread"] = None
                self.assertEqual(LE.lines(d, "A", 6, "K"), (0.0, 44.0, True))      # next week, unposted: today's
                sp, tot, px = LE.lines(d, "A", 8, "K")
                self.assertTrue(px)
                self.assertGreater(sp, 0)                                           # A has won every game
                sp_b, tot_b, _ = LE.lines(d, "B", 8, "K")
                self.assertEqual((sp_b, tot_b), (-sp, tot))
                self.assertEqual(LE.lines(d, "A", 8, "DEF"), (0.0, 44.0, True))    # DEF off: today's


class FrameControl(Hook):
    """The research frame (scripts/dev/lineest/frame.py) and the season guard's pairs (guard_pairs.py) need the
    control arm to be today's estimate with the shipped switch on: frame.py forces every reader off for its own
    process (control.force_off), and guard_pairs refuses a season whose arms never differ."""

    DEV = ROOT / "scripts" / "dev" / "lineest"

    def setUp(self):
        sys.path.insert(0, str(self.DEV))
        self.addCleanup(sys.path.remove, str(self.DEV))

    def test_force_off_makes_the_live_hook_read_todays_line(self):
        import control
        with tempfile.TemporaryDirectory() as tmp:
            sw, pp = Path(tmp) / "s.json", Path(tmp) / "p.json"
            sw.write_text(json.dumps({"readers": ON}))
            pp.write_text(json.dumps(TEST_PARAMS))
            with mock.patch.object(LE, "SWITCH", sw), mock.patch.object(LE, "PARAMS", pp):
                self.assertNotEqual(LE.lines(self.data(), "A", 8, "volume"), (0.0, 44.0, True))   # on: the estimate
                self.assertFalse(control.is_forced_off())
                with mock.patch.object(LE, "load_switch", LE.load_switch):      # restores the real one after
                    control.force_off()
                    self.assertTrue(control.is_forced_off())
                    self.assertEqual(LE.load_switch(), OFF)
                    for reader in ON:
                        self.assertEqual(LE.lines(self.data(), "A", 8, reader), (0.0, 44.0, True), reader)
                self.assertFalse(control.is_forced_off())
                self.assertEqual(LE.load_switch(), ON)

    def test_frame_forces_off_before_any_model_code_and_checks_it(self):
        import ast
        src = (self.DEV / "frame.py").read_text()
        body = ast.parse(src).body
        names = [(i, n.names[0].name) for i, n in enumerate(body) if isinstance(n, ast.Import)]
        forced = [i for i, n in enumerate(body) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
                  and ast.unparse(n.value.func) == "control.force_off"]
        self.assertEqual(len(forced), 1)
        first_model = min(i for i, name in names if name in ("kdef", "model", "matrix", "own_model"))
        self.assertLess(forced[0], first_model)
        self.assertIn("assert control.is_forced_off()", src)                    # LineSwap: no swap with a reader on

    def test_guard_pairs_refuse_a_season_whose_arms_never_differ(self):
        import guard_pairs as GP
        import season_guard as SG
        doc, _ = SG.load(SG.DEFAULT)
        e = next(x for x in doc["changes"] if x["id"] == GP.GUARD_ID)

        def row(i, e0, pick):
            return {"group": "C", "reads_line": True, "pos": "WR", "w": 9 + i, "cluster": f"g{i}", "id": f"p{i}",
                    "actual": 7.0, "vol": {"e0": e0, "pick": pick}}
        good = GP.pairs_doc(e, 2027, [row(0, 8.0, 8.0), row(1, 8.0, 8.4)])
        self.assertEqual([r[2:4] for r in good["rows"]], [[8.0, 8.0], [8.0, 8.4]])
        with self.assertRaises(SystemExit) as cm:
            GP.pairs_doc(e, 2027, [row(0, 8.4, 8.4), row(1, 9.1, 9.1)])           # a frame built with the reader on
        self.assertIn("off equals on", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
