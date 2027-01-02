"""The Nerd report (scripts/nerd_report.py): Nerd score, Coin rate and Nudges on a synthetic ledger, and the rule
that none of them reaches the site (owner, 16 Dec 2026: "Nothing added to ui though"). Offline.
    python -m unittest tests.test_nerd_report -v
"""
import json
import re
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import display  # noqa: E402
import nerd_report as NR  # noqa: E402
from test_public_board import synthetic_board  # noqa: E402

NOW = datetime(2026, 12, 16, 10, tzinfo=timezone.utc)
SCORING = {"rec": 1.0, "rec_yd": 0.1, "rush_yd": 0.1}
NAMES = ("Nudges", "Coin rate", "Nerd score")


def entry(pos, team, healthy, implied=None, lean=None, recipe=None, trig=None, ko="2026-12-13T18:00:00Z"):
    e = {"pos": pos, "team": team, "opp": "OPP", "exp_pts": healthy, "healthy_pts": healthy, "p_play": 1.0,
         "kickoff_utc": ko, "published_at": ko[:11] + "12:00:00Z", "frozen": True, "name": f"{pos} {team}",
         "matrix": {"factors": [{"factor": "implied", "points": 0.1, "value": implied}] if implied is not None else []}}
    if lean is not None:
        e["lean"] = lean
    if recipe is not None:
        e["recipe"] = recipe
    if trig is not None:
        e["trig"] = trig
    return e


def line(pts):
    """A stat line worth `pts` (rec yards only) for a player who played."""
    return {"gp": 1, "rec_yd": pts * 10}


def ledger_week(week, ko):
    return {"season": 2026, "week": week, "owner_roster_id": 11, "players": {
        "1": entry("WR", "AAA", 10.0, implied=27.0, lean=0.111, recipe="r", trig=1.05, ko=ko),
        "2": entry("WR", "BBB", 10.0, implied=20.0, lean=0.45, recipe="r", ko=ko),    # raised: returner
        "3": entry("TE", "CCC", 6.0, implied=22.0, lean=0.5, recipe="r", ko=ko),      # raised: QB change
        "4": entry("RB", "DDD", 12.0, implied=30.0, lean=0.5, recipe="r", ko=ko),     # line lean at its maximum
    }}


class NerdReport(unittest.TestCase):
    def setUp(self):
        self.weeks = {13: ledger_week(13, "2026-12-06T18:00:00Z"), 14: ledger_week(14, "2026-12-13T18:00:00Z")}
        # Earlier games: player 1 averages 6, player 2 14, player 3 6, player 4 none (no naive row).
        self.stats = {w: {"1": line(6), "2": line(14), "3": line(6)} for w in range(5, 13)}
        self.stats[13] = {"1": line(12), "2": line(8), "3": line(5), "4": line(12)}
        self.stats[14] = {"1": line(11), "2": line(9), "3": line(6), "4": line(15)}
        self.exports = {14: {"WR": {"week": 14, "recipes": {"this_week": {"ranked": {
            "shift": -0.2, "shift_table": [[2.0, -0.1], [8.0, 0.2]]}}}},
            "RB": {"week": 14, "hi_line": {"g": 0.04}, "recipes": {"this_week": {"ranked": {"shift": -0.1}}}}}}
        self.res = NR.build(2026, self.weeks, 14, self.stats, SCORING, NOW, self.exports, None)

    def test_naive_average_uses_last_four_played(self):
        pts = {9: {"x": 1.0}, 10: {"x": None}, 11: {"x": 3.0}, 12: {"x": 5.0}, 13: {"x": 7.0}, 8: {"x": 100.0}}
        self.assertEqual(NR.naive_avg("x", 14, pts), (1 + 3 + 5 + 7) / 4)
        self.assertIsNone(NR.naive_avg("y", 14, pts))

    def test_coin_rate(self):
        c = self.res["current"]["coin"]
        # Week 14: 11 > 10 (above), 9 < 10, 6 == 6 (half), 15 > 12 (above): 2.5 / 4.
        self.assertEqual(c["All"]["n"], 4)
        self.assertAlmostEqual(c["All"]["rate"], 0.625)
        self.assertAlmostEqual(c["All"]["z"], round((0.625 - 0.5) / (0.25 / 4) ** 0.5, 2))
        self.assertEqual(c["Implied 25+"]["n"], 2)
        self.assertEqual(c["Triggered"]["n"], 1)
        self.assertEqual(c["WR"]["n"], 2)

    def test_nerd_score_against_naive(self):
        n = self.res["current"]["nerd"]["All"]
        # Rows with a naive average: 1 (ours |11-10|=1, naive |11-avg(12,6,6,6)=7.5|=3.5), 2 (|9-10|=1,
        # naive |9-avg(8,14,14,14)=12.5|=3.5), 3 (0, |6-avg(5,6,6,6)|=0.25). Player 4 has a naive from week 13.
        self.assertEqual(n["n"], 4)
        mo = (1 + 1 + 0 + 3) / 4
        mn = (3.5 + 3.5 + 0.25 + 3.0) / 4
        self.assertAlmostEqual(n["score"], round(100 * (1 - mo / mn), 1))
        self.assertGreater(n["score"], 0)

    def test_nudges(self):
        nu = self.res["current"]["nudges"]
        # DERIVED_R1 on (owner, 23 Dec 2026): row 1's recorded 0.111 is the old line weight, so it was served before
        # the switch and reads it; row 2 (implied 20) reads the R1 Base share 0.30, raised by the return lean.
        self.assertEqual(nu["WR"]["line_lean"]["n"], 2)
        self.assertAlmostEqual(nu["WR"]["line_lean"]["mean_w"], (0.5 * 2.0 / 9.0 + 0.30) / 2, places=3)
        self.assertAlmostEqual(nu["WR"]["line_lean"]["mean_served"], round((0.111 + 0.45) / 2, 3), places=3)
        self.assertEqual(nu["WR"]["trig"]["w_qb"], 0.5)
        self.assertEqual(nu["RB"]["hi_line"]["g_served"], 0.04)   # under the 0.05 cap
        self.assertEqual(nu["WR"]["ret_lean"], 1)
        self.assertEqual(nu["TE"]["qb_lean"], 1)
        self.assertEqual(nu["RB"]["qb_lean"], 0)                  # 0.5 is the line's own weight at 30
        self.assertEqual(nu["RB"]["hi_line"]["g"], 0.04)
        self.assertIsNone(nu["TE"]["hi_line"])                    # not live yet
        self.assertEqual(nu["WR"]["trig"]["n"], 1)
        self.assertIsNone(nu["RB"]["trig"])
        # The level shift is off (owner, 22 Dec 2026), so no table is reported; switched on, the export's table shows.
        import unittest.mock as um
        import blend_model as BM
        self.assertIsNone(nu["WR"]["shift_table"]) if "WR" not in BM.LEVEL_SHIFT_POS else None
        with um.patch.object(BM, "LEVEL_SHIFT_POS", ("WR",)):
            on = NR.build(2026, self.weeks, 14, self.stats, SCORING, NOW, self.exports, None)
        self.assertEqual(on["current"]["nudges"]["WR"]["shift_table"], [[2.0, -0.1], [8.0, 0.2]])
        self.assertIsNone(self.res["previous"]["nudges"]["WR"]["shift"])   # no export for week 13

    def test_nudges_with_r1_off(self):
        import unittest.mock as um
        import blend_model as BM
        with um.patch.object(BM, "DERIVED_R1", False):
            nu = NR.build(2026, self.weeks, 14, self.stats, SCORING, NOW, self.exports, None)["current"]["nudges"]
        self.assertEqual(nu["WR"]["line_lean"]["n"], 1)          # implied 27: a line weight; 20: none
        self.assertEqual(nu["WR"]["ret_lean"], 1)
        self.assertEqual(nu["TE"]["qb_lean"], 1)
        self.assertNotIn("w_qb", {k for k, v in (nu["WR"]["trig"] or {}).items() if v is not None})

    def test_nudges_report_the_served_r1_lean(self):
        ko = "2026-12-13T18:00:00Z"
        rb_w = 0.30 + 0.10 * (8.0 - 3.0) / 9.0                    # RB at implied 30 on the R1 lean
        week = {"season": 2026, "week": 14, "owner_roster_id": 11, "players": {
            "1": entry("RB", "AAA", 12.0, implied=30.0, lean=round(rb_w, 4), recipe="r", ko=ko),
            "2": entry("WR", "BBB", 10.0, implied=22.0, lean=0.5, recipe="r", ko=ko),    # QB change: 0.5 over 0.30
            "3": entry("WR", "CCC", 10.0, implied=None, lean=0.3, recipe="r", ko=ko),    # no line: the flat share
        }}
        ex = {14: {"RB": {"week": 14, "hi_line": {"g": 0.2}}}}
        res = NR.build(2026, {14: week}, 14, self.stats, SCORING, NOW, ex, None)
        nu = res["current"]["nudges"]
        self.assertEqual(nu["RB"]["line_lean"]["n"], 1)
        self.assertAlmostEqual(nu["RB"]["line_lean"]["mean_w"], round(rb_w, 3), places=3)
        self.assertEqual(nu["WR"]["line_lean"]["n"], 2)
        self.assertAlmostEqual(nu["WR"]["line_lean"]["mean_w"], 0.30, places=3)
        self.assertEqual(nu["WR"]["qb_lean"], 1)
        self.assertEqual(nu["WR"]["ret_lean"], 0)
        self.assertEqual(nu["RB"]["hi_line"]["g"], 0.2)           # the export's fit
        self.assertEqual(nu["RB"]["hi_line"]["g_served"], 0.05)   # what rows were served: the R1 cap
        self.assertIn("fit +0.200", NR._nudge_cells(nu["RB"])["High-line g"])

    def test_ungraded_week(self):
        weeks = {**self.weeks, 15: ledger_week(15, "2026-12-20T18:00:00Z")}
        res = NR.build(2026, weeks, 15, self.stats, SCORING, NOW, self.exports, None)
        self.assertFalse(res["current"]["graded"])
        self.assertIn("not graded yet", res["what_moved"][0])
        self.assertEqual(res["season_to_date"]["n"], 8)           # weeks 13 and 14 only
        self.assertIn("not graded yet", NR.render_html(res))

    def test_html_report(self):
        h = NR.render_html(self.res)
        for name in NAMES:
            self.assertIn(name, h)
        self.assertIn("prefers-color-scheme:dark", h)
        self.assertIn("<svg", h)
        self.assertIn("not live yet", h)
        self.assertIn("vs Sleeper (benchmark", h)
        for k in NR.DEFINITIONS:
            self.assertIn(k, h)
        json.dumps(self.res)                                     # the --json output serialises

    def test_never_on_the_site(self):
        pub = json.dumps(display.public_board(synthetic_board()))
        page = (ROOT / "index.html").read_text()
        for name in NAMES:
            self.assertNotIn(name.lower(), pub.lower())
            self.assertNotIn(name.lower(), page.lower())
        # No build or page script reads the report.
        for p in (ROOT / "scripts").glob("*.py"):
            if p.name != "nerd_report.py":
                self.assertIsNone(re.search(r"\bnerd_report\b", p.read_text()), p.name)


class ExportRef(unittest.TestCase):
    """The public blend-train branch was deleted (2 Jan 2027): exports come from the private repo's branch."""

    def test_reads_the_private_training_branch(self):
        self.assertEqual(NR.EXPORT_REF, "refs/private/blend-train")
        self.assertNotIn("origin/blend-train", NR.EXPORT_REF)


if __name__ == "__main__":
    unittest.main()
