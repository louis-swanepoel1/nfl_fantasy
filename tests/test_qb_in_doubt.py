"""The QB in-doubt cut (reports/registry/qb_in_doubt_cut.json; derived_r6 QB_IN_DOUBT_P, ON by the owner's word, 24 Dec
2026: "Switch on (Recommended)"): named on, as shipped, an unlisted QB is in doubt under the derived cut (0.83) instead
of the shared 0.95. A flag cut only: no chance of playing, projection or range moves, and no other position's flag.
Off (the name taken out of ON, and `ON = True`, which never reaches a named switch) every flag is exactly the old one.
Standard library, no network."""
from __future__ import annotations

import ast
import copy
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import derived_r6 as R6  # noqa: E402
import model as M  # noqa: E402
import status as AV  # noqa: E402
import suggestions as S  # noqa: E402
import waivers as W  # noqa: E402

CUT = 0.83
SHIPPED = R6.ON
OFF = frozenset(R6.ON) - {"QB_IN_DOUBT_P"}      # as shipped with the QB cut taken out: the off case
POSITIONS = ("QB", "RB", "WR", "TE", "K", "DEF")
CHANCES = (0.0, 0.05, 0.3, 0.5, 0.82, 0.829, 0.83, 0.85, 0.9, 0.92, 0.94, 0.949, 0.95, 0.97, 1.0, None)
STATUSES = (None, "Questionable", "Doubtful", "Out", "IR", "Sus", "Weird")


def with_on(*extra, base=OFF):
    """derived_r6.ON as shipped without the QB cut, plus `extra` (the other shipped switches stay: the QB cut must not
    depend on them)."""
    return mock.patch.object(R6, "ON", frozenset(base) | frozenset(extra))


def flags(pos):
    """Every status-level answer for one position over a grid of statuses, chances and hurt."""
    out = []
    for st in STATUSES:
        for pp in CHANCES:
            for hurt in (False, True):
                for cal in (False, True):
                    out.append((AV.in_doubt(st, pp, hurt, pos), AV.slight_doubt(st, pp, hurt, cal, pos)))
    return out, AV.in_doubt_p(pos)


def player(pid, pos, pp, st=None, basis=None, h=12.0, slot="QB"):
    return {"id": pid, "name": f"Player {pid}", "pos": pos, "slot": slot, "p_play": pp, "p_basis": basis,
            "injury": {"status": st}, "healthy_pts": h, "exp_pts": round(h * (pp or 0), 1), "mean_pts": h,
            "range": {"p10": 2.0, "p50": h, "p90": h + 9, "plays": {"p10": 4.0, "p50": h, "p90": h + 9}},
            "flags": []}


def roster():
    return [player("q1", "QB", 0.86), player("q2", "QB", 0.80), player("q3", "QB", 0.94, "Questionable"),
            player("q4", "QB", 0.40, "Out", basis="hurt"), player("q5", "QB", 0.0, "Out"),
            player("q6", "QB", 0.97), player("r1", "RB", 0.90, slot="RB"), player("w1", "WR", 0.88, slot="WR"),
            player("t1", "TE", 0.86, slot="TE"), player("k1", "K", 0.91, slot="K"),
            player("d1", "DEF", 0.90, slot="DEF")]


def with_off():
    """The off case: derived_r6.ON as shipped with QB_IN_DOUBT_P taken out."""
    return mock.patch.object(R6, "ON", OFF)


class Shipped(unittest.TestCase):
    """Pinned on (owner, 24 Dec 2026): taking QB_IN_DOUBT_P out of derived_r6.ON fails here."""

    def test_in_the_switch(self):
        self.assertIn("QB_IN_DOUBT_P", R6.ON)
        self.assertTrue(R6.named_on("QB_IN_DOUBT_P"))
        self.assertEqual(R6.VALUES["QB_IN_DOUBT_P"], CUT)

    def test_shipped_cuts(self):
        self.assertEqual(AV.in_doubt_p("QB"), CUT)
        self.assertEqual(AV.in_doubt_p(), 0.95)
        for pos in POSITIONS[1:] + (None,):
            self.assertEqual(AV.in_doubt_p(pos), 0.95, pos)
        self.assertEqual(AV.in_doubt_cuts(), {"default": 0.95, "QB": CUT})

    def test_the_shipped_board_flags(self):
        ps = roster()
        M.stamp_in_doubt(ps)
        self.assertEqual([p["id"] for p in ps if p["in_doubt"]], ["q2", "q3", "q4", "r1", "w1", "t1", "k1", "d1"])


class Off(unittest.TestCase):
    """The off case (the name taken out of ON) reads the old flags; `ON = True` never reaches the named switch."""

    def test_off_and_all_on_read_the_old_flags(self):
        with with_off():
            today = {pos: flags(pos) for pos in POSITIONS}
            self.assertEqual(today["QB"], flags(None))          # a QB reads exactly what a call without pos reads
            self.assertEqual(AV.in_doubt_p("QB"), AV.in_doubt_p())
            self.assertFalse(R6.named_on("QB_IN_DOUBT_P"))
        with mock.patch.object(R6, "ON", True):                 # every derived constant: not this named switch
            for pos in POSITIONS:
                self.assertEqual(flags(pos)[0], flags(None)[0], pos)
            self.assertEqual(AV.in_doubt_p("QB"), AV.in_doubt_p())
        with mock.patch.object(R6, "ON", frozenset()):          # the control, nothing on
            self.assertEqual(flags("QB"), flags(None))

    def test_the_board_flags_off_are_the_old_ones(self):
        ps = roster()
        with with_off():
            M.stamp_in_doubt(ps)
        self.assertEqual([p["id"] for p in ps if p["in_doubt"]], ["q1", "q2", "q3", "q4", "r1", "w1", "t1", "k1", "d1"])


class On(unittest.TestCase):
    def test_the_qb_cut(self):
        with with_on("QB_IN_DOUBT_P"):
            self.assertEqual(AV.in_doubt_p("QB"), CUT)
            self.assertEqual(AV.in_doubt_p(), 0.95)
            self.assertFalse(AV.in_doubt(None, 0.86, False, "QB"))        # between the cut and 0.95: not in doubt
            self.assertFalse(AV.in_doubt(None, CUT, False, "QB"))
            self.assertTrue(AV.in_doubt(None, 0.82, False, "QB"))         # under the cut: in doubt
            self.assertTrue(AV.in_doubt("Questionable", 0.94, False, "QB"))   # listed: unchanged
            self.assertTrue(AV.in_doubt("Out", 0.40, True, "QB"))         # hurt-pending: unchanged
            self.assertFalse(AV.in_doubt("Out", 0.0, False, "QB"))        # ruled out: unchanged
            self.assertFalse(AV.in_doubt("IR", 0.6, False, "QB"))
            self.assertTrue(AV.in_doubt(None, 0.90, False, "RB"))         # other positions keep 0.95

    def test_listed_hurt_and_ruled_out_qbs_are_unchanged(self):
        def listed_rows():
            return [(st, pp, hurt, AV.in_doubt(st, pp, hurt, "QB"), AV.slight_doubt(st, pp, hurt, False, "QB"))
                    for st in STATUSES[1:] for pp in CHANCES for hurt in (False, True)] + \
                   [(None, pp, True, AV.in_doubt(None, pp, True, "QB"), AV.slight_doubt(None, pp, True, False, "QB"))
                    for pp in CHANCES] + [(None, pp, False, AV.in_doubt(None, pp, False, "QB"), None)
                                          for pp in (0.0, None, 0.95, 1.0)]
        with with_off():
            off = listed_rows()
        with with_on("QB_IN_DOUBT_P"):
            self.assertEqual(listed_rows(), off)

    def test_only_qbs_move(self):
        with with_off():
            off = {pos: flags(pos) for pos in POSITIONS[1:]}
        with with_on("QB_IN_DOUBT_P"):
            self.assertEqual({pos: flags(pos) for pos in POSITIONS[1:]}, off)
            self.assertEqual(flags(None), flags("RB"))
            self.assertNotEqual(flags("QB"), flags(None))

    def test_independent_of_play_calib(self):
        """QBs are never recalibrated: the cut reads the same with the play-chance pair off, and wins over the
        served-scale IN_DOUBT_P (0.45) for a QB when both are named."""
        for base in (SHIPPED, frozenset()):
            with with_on("QB_IN_DOUBT_P", base=base):
                self.assertEqual(AV.in_doubt_p("QB"), CUT)
        with with_on("QB_IN_DOUBT_P", "IN_DOUBT_P", base=frozenset()):
            self.assertEqual((AV.in_doubt_p("QB"), AV.in_doubt_p("RB")), (CUT, 0.45))

    def test_slight_miss_stays_for_qbs(self):
        with with_on("QB_IN_DOUBT_P"):
            self.assertEqual(AV.slight_miss(False), AV.SLIGHT_MISS)
            # an unlisted QB in doubt is now under 0.83, so over 17% to miss: never slight
            self.assertFalse(any(AV.slight_doubt(None, p / 1000, False, False, "QB") for p in range(1, 1000)))


class PointsNeverMove(unittest.TestCase):
    """Only in_doubt and what reads it differs; chance, expected and healthy points and the range are identical."""

    KEYS = ("p_play", "exp_pts", "healthy_pts", "mean_pts", "range", "injury", "p_basis")

    def board(self):
        ps = roster()
        lineup = [{"slot": p["slot"], "player_id": p["id"]} for p in ps if p["id"] in ("q1", "r1", "w1", "t1", "k1")]
        return {"players": ps, "lineup": lineup}

    def run_readers(self):
        b = self.board()
        M.stamp_in_doubt(b["players"])
        ids = {l["player_id"] for l in b["lineup"]}
        plays = W.doubt_plays(copy.deepcopy(b["players"]), ids)
        risks = S.week_risks(b)
        return b, plays, risks

    def test_on_and_off(self):
        with with_off():
            b0, plays0, risks0 = self.run_readers()
        with with_on("QB_IN_DOUBT_P"):
            b1, plays1, risks1 = self.run_readers()
        for p0, p1 in zip(b0["players"], b1["players"]):
            self.assertEqual({k: p0.get(k) for k in self.KEYS}, {k: p1.get(k) for k in self.KEYS}, p0["id"])
            if p0["pos"] != "QB":
                self.assertEqual(p0["in_doubt"], p1["in_doubt"], p0["id"])
        moved = [p0["id"] for p0, p1 in zip(b0["players"], b1["players"]) if p0["in_doubt"] != p1["in_doubt"]]
        self.assertEqual(moved, ["q1"])                     # unlisted QB at 86%: the only flag that moves
        # waivers.doubt_plays: off, the 86% QB starter counts as playing at his healthy number; on, he is not in doubt
        q0 = next(p for p in plays0 if p["id"] == "q1")
        q1 = next(p for p in plays1 if p["id"] == "q1")
        self.assertEqual((q0["p_play"], q0["exp_pts"]), (1.0, 12.0))
        self.assertEqual((q1["p_play"], q1["exp_pts"]), (0.86, 10.3))
        self.assertEqual([p for p in plays0 if p["pos"] != "QB"], [p for p in plays1 if p["pos"] != "QB"])
        # suggestions.week_risks ("check news"): off it names the QB (first in the lineup), on the next one in doubt
        self.assertEqual([r["players"] for r in risks0], [["q1"]])
        self.assertEqual([r["players"] for r in risks1], [["w1"]])


def page_fallback(cuts, pos, p_play, listed=False):
    """index.html inDoubt's fallback for a row without in_doubt (doubtCut): his position's cut from board.in_doubt_p,
    else its default, else 0.95 (a board from before the key); in doubt when 0 < chance < cut, or listed."""
    c = cuts or {}
    cut = c.get(pos) if isinstance(c.get(pos), float) else c.get("default") if isinstance(c.get("default"), float) else 0.95
    return p_play > 0 and (p_play < cut or listed)


class TheBoardCarriesTheCut(unittest.TestCase):
    """Chief of staff, round 2: the board carries the in-doubt cut by position (board.in_doubt_p, status.in_doubt_cuts),
    so the page's fallback for a row without players[].in_doubt reads the build's cut and never re-decides."""

    GRID = [round(0.50 + 0.01 * i, 2) for i in range(50)]          # 0.50 .. 0.99
    PAGE_POS = ("QB", "RB", "WR", "TE", "K")

    def check(self, cuts):
        for pos in self.PAGE_POS:
            for pp in self.GRID:
                self.assertEqual(page_fallback(cuts, pos, pp), AV.in_doubt(None, pp, False, pos), (pos, pp))

    def test_the_page_rule_on_the_board_key_is_status_in_doubt(self):
        with with_off():
            off = AV.in_doubt_cuts()
            self.assertEqual(off, {"default": 0.95, "QB": 0.95})    # off: 0.95 for every position, nothing moves
            self.check(off)
            self.check(None)                                        # an old board reads the old rule while off
        with with_on("QB_IN_DOUBT_P"):
            on = AV.in_doubt_cuts()
            self.assertEqual(on, {"default": 0.95, "QB": CUT})
            self.check(on)
            # The page's own 0.95 disagrees with status.in_doubt for a QB between the cuts: why the board carries it.
            self.assertTrue(page_fallback(None, "QB", 0.90))
            self.assertFalse(AV.in_doubt(None, 0.90, False, "QB"))

    def test_the_page_reads_it(self):
        html = (ROOT / "index.html").read_text()
        self.assertIn('DOUBT_P = b.in_doubt_p && typeof b.in_doubt_p === "object" ? b.in_doubt_p : null;', html)
        self.assertIn("c > 0 && (c < doubtCut(p.pos) || !!st)", html)
        self.assertNotIn("c < 0.95", html)                          # no cut of the page's own in the fallback
        self.assertIn("inDoubt({ pos: x.pos, injury:", html)       # the waiver row passes his position
        # How this works states the rule from the same cuts (doubtRule reads doubtCut), never a number of its own.
        self.assertIn('const doubtRule = () => { const d = doubtCut("default"), q = doubtCut("QB");', html)
        self.assertIn('in doubt (" + doubtRule() + "):', html)
        self.assertNotIn("under 95% to play", html)
        self.assertNotIn("83%", html)

    def test_the_build_writes_it_and_public_board_keeps_it(self):
        import display
        sys.path.insert(0, str(ROOT / "tests"))
        import fixtures
        b = M.build_board(fixtures.inputs())                        # as shipped: on
        self.assertEqual(b["in_doubt_p"], {"default": 0.95, "QB": CUT})
        with with_off():
            self.assertEqual(M.build_board(fixtures.inputs())["in_doubt_p"], {"default": 0.95, "QB": 0.95})
        pub = display.public_board(b)
        self.assertEqual(pub["in_doubt_p"], b["in_doubt_p"])
        # public_board still strips what it stripped: factor tables, coefficients and a player's model internals.
        probe = display.public_board({"in_doubt_p": {"default": 0.95, "QB": CUT},
                                      "players": [{"id": "1", "pos": "QB", "p_play": 0.9, "in_doubt": False, "factors": [1],
                                                   "matrix": {"a": 1}, "own_pts": 3.0, "coef": 2}],
                                      "model": {"coefficients": [1], "kicker": {}, "defense": {}}})
        self.assertEqual(probe["in_doubt_p"], {"default": 0.95, "QB": CUT})
        self.assertEqual(probe["players"], [{"id": "1", "pos": "QB", "p_play": 0.9, "in_doubt": False}])
        self.assertEqual(probe["model"], {})


class EveryReaderPassesThePosition(unittest.TestCase):
    """One rule everywhere: every live call of status.in_doubt, in_doubt_p and slight_doubt that a QB can reach passes
    his position (the asterisk, auto-subs, late swaps, 'check news' and the waiver rows read the same answer)."""

    FILES = ("model.py", "start_sit.py", "suggestions.py", "waivers.py")
    POS_AT = {"in_doubt": 3, "in_doubt_p": 0, "slight_doubt": 4}

    def test_calls(self):
        seen = 0
        for name in self.FILES:
            tree = ast.parse((ROOT / "scripts" / name).read_text())
            for node in ast.walk(tree):
                if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                        and isinstance(node.func.value, ast.Name) and node.func.value.id == "AV"
                        and node.func.attr in self.POS_AT):
                    seen += 1
                    has = len(node.args) > self.POS_AT[node.func.attr] or any(k.arg == "pos" for k in node.keywords)
                    self.assertTrue(has, f"{name}:{node.lineno} AV.{node.func.attr} without the position")
        self.assertGreaterEqual(seen, 8)


if __name__ == "__main__":
    unittest.main()
