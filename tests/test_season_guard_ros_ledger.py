"""The rest-of-season guard's live path (later_delivery on rule.measure "ros_sum"; owner, 29 Dec 2026: "Rest-of-season
totals (Recommended)"; reports/season_guard.md "Rest-of-season totals (29 Dec 2026)", "Live path").

(a) ledger.update logs ros_weekly, ros_if_plays and ros_delivery only for a card with ros.delivery, never in "first";
(b) season_guard.ledger_ros_pairs forms off from delivery.TABLE_TODAY and on from ros_weekly (hand-checked), skips
undelivered weeks and cards, counts unread actuals, clusters by team-season and ignores ungraded weeks; (c) a
synthetic ledger season reading like 2023 (the served totals too high) makes write_ledger_state flag later_delivery
after the 6th graded week, one reading like 2026 does not; (d) grade_ledger passes the ros fields and an actual per
(player, week); (e) ledger -> entry_row -> pairs end to end. Standard library only.
"""
from __future__ import annotations

import json
import random
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import delivery as DL  # noqa: E402
import grade_ledger as GL  # noqa: E402
import ledger  # noqa: E402
import season_guard as SG  # noqa: E402

SEASON = 2027
ENTRY = next(e for e in json.loads((ROOT / "data" / "season_guard.json").read_text())["changes"]
             if e["id"] == "later_delivery")


def at(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def board(ros_a, ros_b=None):
    return {"season": 2026, "week": 12, "generated_at": "2026-11-26T10:00:00Z",
            "first_lock_utc": "2026-11-27T01:00:00Z",
            "players": [
                {"id": "a", "name": "Early", "pos": "WR", "team": "KC", "kickoff_utc": "2026-11-27T01:00:00Z",
                 "exp_pts": 10.0, "ros": ros_a},
                {"id": "b", "name": "Late", "pos": "DEF", "team": "BUF", "kickoff_utc": "2026-11-30T18:00:00Z",
                 "exp_pts": 8.0, "ros": ros_b}],
            "lineup": [], "late_swap": [], "waivers": None}


DELIVERED = {"weekly": {"12": 10.0, "13": 9.4, "14": 8.96}, "weekly_if_plays": {"12": 10.0, "13": 10.0, "14": 9.85},
             "delivery": {"13": 0.94, "14": 0.91}, "value": 18.36}


def origin(pid, w0, team, ip, on, fac, pos="WR", season=SEASON):
    return {"season": season, "week": w0, "id": pid, "pos": pos, "team": team,
            "ros_if_plays": {str(k): v for k, v in ip.items()}, "ros_weekly": {str(k): v for k, v in on.items()},
            "ros_delivery": {str(k): v for k, v in fac.items()}}


class LedgerLogging(unittest.TestCase):
    def test_three_keys_only_with_delivery_and_never_first(self):
        with tempfile.TemporaryDirectory() as d:
            rec = ledger.update(board(DELIVERED, {"weekly": {"12": 8.0, "13": 8.0}}), Path(d),
                                now=at("2026-11-26T10:00:00Z"))
        a, b = rec["players"]["a"], rec["players"]["b"]
        self.assertEqual(a["ros_weekly"], {"13": 9.4, "14": 8.96})
        self.assertEqual(a["ros_if_plays"], {"13": 10.0, "14": 9.85})
        self.assertEqual(a["ros_delivery"], {"13": 0.94, "14": 0.91})
        for k in ledger.ROS_KEYS:
            self.assertNotIn(k, b)                       # a DEF: no delivery factors, nothing logged
            self.assertNotIn(k, a["first"])
            self.assertNotIn(k, ledger.FIRST_KEYS)

    def test_int_keys_and_absence_priced_card(self):
        ros = {"weekly": {12: 10.0, 13: 9.4}, "weekly_if_plays": {12: 10.0, 13: 10.0}, "delivery": {13: 0.94}}
        self.assertEqual(ledger.ros_fields(ros)["ros_weekly"], {"13": 9.4})
        self.assertEqual(ledger.ros_fields({"weekly": {13: 4.0}, "p_back": {13: 0.4}}), {})
        self.assertEqual(ledger.ros_fields(None), {})

    def test_public_board_is_not_the_ledger(self):
        # the ledger record is private (its own repo); the published board gains nothing from this change
        import display
        pub = json.dumps(display.public_board(board(DELIVERED)))
        for k in ledger.ROS_KEYS:
            self.assertNotIn(k, pub)
        self.assertIn("data/ledger_board.json", (ROOT / ".gitignore").read_text())


class Builder(unittest.TestCase):
    def setUp(self):
        self.rows = [
            origin("p1", 3, "KC", {4: 10.0, 5: 12.0, 6: 8.0}, {4: 9.4, 5: 10.92, 6: 7.06}, {4: 0.94, 5: 0.91, 6: 0.883}),
            origin("p1", 4, "KC", {5: 11.0, 6: 9.0, 11: 10.0, 12: 10.0}, {5: 10.34, 6: 8.19, 11: 8.5, 12: 8.0},
                   {5: 0.94, 6: 0.91, 11: 0.85, 12: 0.8}),
            {"season": SEASON, "week": 3, "id": "d1", "pos": "DEF", "team": "BUF", "ros_weekly": None,
             "ros_if_plays": None, "ros_delivery": None},                       # undelivered card: skipped
            origin("p3", 3, "NYJ", {4: None}, {4: None}, {4: 0.94}, pos="RB"),    # no number that week: skipped
        ]
        self.actual = {("p1", 4): 12.0, ("p1", 6): 0.0, ("p1", 11): 5.5}      # week 5: unread
        self.graded = {3, 4, 5, 6, 11}                                       # week 12 not graded yet

    def actual_of(self, pid, week, pos=None):
        return self.actual.get((pid, week))

    def test_hand_checked_off_on(self):
        pairs, missing = SG.ledger_ros_pairs(ENTRY, self.rows, self.actual_of, self.graded)
        got = sorted((p["origin"], p["week"], p["off"], p["on"], p["actual"]) for p in pairs)
        # off = if-plays x TABLE_TODAY pooled (0.919, 0.896, 0.875 ... 0.847 from five weeks out), 2 dp
        self.assertEqual(got, [(3, 4, 9.19, 9.4, 12.0), (3, 6, 7.0, 7.06, 0.0),
                               (4, 6, 8.06, 8.19, 0.0), (4, 11, 8.47, 8.5, 5.5)])
        self.assertEqual(missing, {5: 2})                                    # both origins' week 5, left out
        self.assertEqual({p["cluster"] for p in pairs}, {SG.team_season(SEASON, "KC")})
        self.assertEqual({p["key"] for p in pairs}, {"p1"})

    def test_other_kinds_refused(self):
        with self.assertRaises(ValueError):
            SG.ledger_ros_pairs(dict(ENTRY, rule={"kind": "monitor"}), self.rows, self.actual_of)


def season(truth, noise, teams=32, per_team=3, seed=11, graded=range(1, 18)):
    """A synthetic ledger season: per team and slot, one player per origin week 1..16 (each (player, origin) group is
    what the guard scores), delivered weeks to 17; ros_if_plays = his level, on = level x the served (refit) pooled
    factor; actual = level x truth(h weeks out) + noise, 0 floor."""
    rng = random.Random(seed)
    refit = DL.TABLE_REFIT["pooled"]
    rows, actual = [], {}
    for t in range(teams):
        for k in range(per_team):
            for w0 in range(1, 17):
                pid, level = f"T{t}p{k}o{w0}", rng.uniform(8, 20)
                fac = {w: refit[min(w - w0, max(refit))] for w in range(w0 + 1, 18)}
                for w in fac:
                    actual[(pid, w)] = max(0.0, level * truth(w - w0) + rng.gauss(0, noise))
                rows.append(origin(pid, w0, f"T{t:02d}", {w: level for w in fac},
                                   {w: round(level * f, 2) for w, f in fac.items()}, fac))
    return rows, (lambda pid, w, pos=None: actual.get((pid, w))), set(graded)


def today(h):
    return DL.TABLE_TODAY["pooled"][min(h, max(DL.TABLE_TODAY["pooled"]))]


def refit(h):
    return DL.TABLE_REFIT["pooled"][min(h, max(DL.TABLE_REFIT["pooled"]))]


class LiveSeason(unittest.TestCase):
    def run_season(self, rows, actual_of, graded):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "ledger_state.json"
            ok, notes = SG.write_ledger_state(SEASON, rows, path=path, actual_of=actual_of, graded_weeks=graded)
            self.assertTrue(ok, notes)
            self.assertFalse([n for n in notes if "failed" in n or "not written" in n], notes)
            doc = json.loads(path.read_text())
            merged, warns = SG.load_merged(ledger=path)
            self.assertEqual(warns, [])
        e = next(c for c in doc["changes"] if c["id"] == "later_delivery")
        m = next(c for c in merged["changes"] if c["id"] == "later_delivery")
        self.assertEqual(m["seasons"][str(SEASON)]["state"], e["seasons"][str(SEASON)]["state"])
        return e["seasons"][str(SEASON)]

    def test_like_2023_flags_after_sixth_graded_week(self):
        # the served totals off: what players scored follows today's table (the served one too high near, too low far)
        st = self.run_season(*season(today, noise=3.0))
        self.assertEqual(st["state"], "flag", st["path"][-1])
        weeks = [r["week"] for r in st["path"]]
        self.assertGreaterEqual(weeks.index(st["flag_after_week"]) + 1, SG.GUARD_MIN_WEEKS)
        self.assertEqual(st["missing_weeks"], [])

    def test_like_2026_does_not_flag(self):
        # a tiny difference: actuals between the two tables, noisy, twelve graded weeks
        st = self.run_season(*season(lambda h: (today(h) + refit(h)) / 2, noise=3.0, graded=range(1, 13)))
        self.assertEqual(st["state"], "watch", st["path"][-1])
        self.assertEqual(max(r["week"] for r in st["path"]), 12)          # ungraded weeks never read

    def test_no_actuals_keeps_entry_unevaluated(self):
        with tempfile.TemporaryDirectory() as d:
            ok, notes = SG.write_ledger_state(SEASON, [], path=Path(d) / "s.json")
        self.assertTrue(ok, notes)
        self.assertTrue(any("later_delivery" in n and "not evaluated" in n for n in notes), notes)


class GradeLedger(unittest.TestCase):
    def test_actual_lookup_and_graded_weeks(self):
        scoring = {"rec": 1.0, "rec_yd": 0.1}
        look = GL.actual_lookup({4: {"p1": {"gp": 1, "rec": 5, "rec_yd": 60}}, 5: {}}, scoring)
        self.assertEqual(look("p1", 4, "WR"), 11.0)
        self.assertEqual(look("zz", 4, "WR"), 0.0)                           # not in the file: did not play
        self.assertIsNone(look("p1", 5, "WR"))                               # an empty file: unread
        self.assertIsNone(look("p1", 6, "WR"))                               # a week not loaded
        rows = [{"week": 4}, {"week": 5}, {"week": 6}]
        pend = [{"week": 6, "why": "game not final"}, {"week": 5, "why": "published after kickoff"}]
        self.assertEqual(GL.graded_weeks(rows, pend), {4, 5})

    def test_ledger_to_pairs_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            rec = ledger.update(board(DELIVERED), Path(d), now=at("2026-11-26T10:00:00Z"))
        e = rec["players"]["a"]
        kind, row = GL.entry_row(2026, 12, "a", e, {}, {}, at("2026-12-20T10:00:00Z"))
        self.assertEqual(kind, "row")
        self.assertEqual(row["ros_delivery"], {"13": 0.94, "14": 0.91})
        stats = {13: {"a": {"gp": 1, "rec": 8}}, 14: {"x": {"gp": 1}}}
        pairs, missing = SG.ledger_ros_pairs(ENTRY, [row], GL.actual_lookup(stats, {"rec": 1.0}), {12, 13, 14})
        self.assertEqual(sorted((p["week"], p["off"], p["on"], p["actual"]) for p in pairs),
                         [(13, 9.19, 9.4, 8.0), (14, 8.83, 8.96, 0.0)])       # 9.85 x 0.896 = 8.8256
        self.assertEqual(missing, {})
        self.assertEqual(pairs[0]["cluster"], "2026:KC")


if __name__ == "__main__":
    unittest.main()
