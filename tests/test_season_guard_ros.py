"""The season guard's rest-of-season-totals measure (rule.measure "ros_sum"; owner, 29 Dec 2026: "Rest-of-season totals
(Recommended)" for later_delivery; reports/season_guard.md "Rest-of-season totals (29 Dec 2026)").

(a) a season whose totals read like 2023 (the change's sums too high, many team-seasons) fires by Week 17 and never
before the 6th graded week; (b) one reading like 2026 (a tiny difference) does not fire; (c) weekly entries evaluate
exactly as before; (d) data/season_guard.json later_delivery watches ros_sum and remembers 2023 and 2024; (e) ros_sum
with another kind, or an unknown measure, is 'not evaluated'; (f) the lines say "rest-of-season totals" within 140
characters. Standard library only.
"""
from __future__ import annotations

import copy
import json
import math
import random
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import protocol as P  # noqa: E402
import season_guard as SG  # noqa: E402
import stats as ST  # noqa: E402

WEEKLY = {"kind": "monitor", "min_weeks": 6, "z": "protocol.SEASON_BLOCK_Z", "rows": "all"}
ROS = dict(WEEKLY, measure="ros_sum")
SEASON = 2027


def ros_rows(scale_on, teams=32, per_team=3, seed=7):
    """A synthetic season of ros_sum rows: each player's points per target week (the same for every origin), off =
    his level, on = off x scale_on(player index); origins Week 2 .. 16, target weeks to 17."""
    rng = random.Random(seed)
    rows, j = [], 0
    for t in range(teams):
        team = f"T{t:02d}"
        for _ in range(per_team):
            level = rng.uniform(4, 20)
            pts = {w: max(0.0, rng.gauss(level, 6)) for w in range(3, 18)}
            k = scale_on(j)
            for w0 in range(2, 17):
                for w in range(w0 + 1, 18):
                    rows.append({"week": w, "origin": w0, "key": f"p{j}", "cluster": SG.team_season(SEASON, team),
                                 "off": level, "on": level * k, "actual": pts[w]})
            j += 1
    return rows


def weekly_rows(seed=3):
    rng = random.Random(seed)
    out = []
    for w in range(1, 18):
        for g in range(16):
            for _ in range(6):
                y = max(0.0, rng.gauss(10, 6))
                off = 10 + rng.gauss(0, 1)
                out.append((w, f"{SEASON}:{w}:{g}", off, off + rng.gauss(0.3 if w > 8 else -0.05, 1.5), y))
    return out


def old_weekly_walk(rows, min_weeks=6):
    """The weekly walk as it stood before the measure key (25 Dec 2026), written out: the reference for (c)."""
    rows = sorted(rows, key=lambda t: t[0])
    weeks = sorted({t[0] for t in rows})
    path, flag = [], None
    for i, w in enumerate(weeks):
        sub = [t for t in rows if t[0] <= w]
        d = ST.paired_diff([t[2] - t[4] for t in sub], [t[3] - t[4] for t in sub], [t[1] for t in sub])
        pts = math.fsum(abs(t[2] - t[4]) - abs(t[3] - t[4]) for t in sub)
        path.append({"week": w, "rows": len(sub), "points": pts, "z": d["z"]})
        if flag is None and i + 1 >= min_weeks and P.clearly_worse(d["z"]):
            flag = w
    return {"state": "flag" if flag is not None else "watch", "flag_after_week": flag, "weeks_graded": len(weeks),
            "path": path}


def entry(rule=ROS, seasons=None, label="Later-week delivery settings"):
    return {"id": "later_delivery", "label": label, "pos": "all", "rule": dict(rule),
            "switch": {"kind": "derived_later_value", "remove": ["delivery.NOPE"]}, "seasons": seasons or {}}


class RosSumWalk(unittest.TestCase):

    def test_a_like_2023_fires_by_week_17_not_before_the_6th_graded_week(self):
        st = SG.evaluate(ros_rows(lambda j: 1.25), ROS)
        weeks = [r["week"] for r in st["path"]]
        self.assertEqual(weeks, list(range(3, 18)))
        self.assertEqual(st["state"], "flag")
        self.assertIsNotNone(st["flag_after_week"])
        self.assertLessEqual(st["flag_after_week"], 17)
        i = weeks.index(st["flag_after_week"])
        self.assertGreaterEqual(i + 1, SG.GUARD_MIN_WEEKS)        # never before the 6th graded week
        # the walk was already clearly worse before then: only min_weeks held it back
        self.assertTrue(any(P.clearly_worse(r["z"]) for r in st["path"][:SG.GUARD_MIN_WEEKS - 1]))
        self.assertEqual(st["flag_after_week"], weeks[SG.GUARD_MIN_WEEKS - 1])
        self.assertTrue(P.clearly_worse(st["path"][-1]["z"]))
        self.assertIsNone(SG._season_problem(st, SG.GUARD_MIN_WEEKS))   # a ros_sum season reads back

    def test_b_like_2026_tiny_difference_does_not_fire(self):
        st = SG.evaluate(ros_rows(lambda j: 1.003 if j % 2 else 0.997), ROS)
        self.assertEqual((st["state"], st["flag_after_week"]), ("watch", None))
        self.assertFalse(any(P.clearly_worse(r["z"]) for r in st["path"]))

    def test_rows_are_groups_and_the_z_is_the_totals_paired_diff(self):
        rows = ros_rows(lambda j: 1.1, teams=12)
        st = SG.evaluate(rows, ROS)
        last = st["path"][-1]
        groups = {}
        for r in rows:
            g = groups.setdefault((r["key"], r["origin"]), [0.0, 0.0, 0.0, r["cluster"]])
            g[0] += r["off"]
            g[1] += r["on"]
            g[2] += r["actual"]
        self.assertEqual(last["rows"], len(groups))
        d = ST.paired_diff([g[0] - g[2] for g in groups.values()], [g[1] - g[2] for g in groups.values()],
                           [g[3] for g in groups.values()])
        self.assertAlmostEqual(last["z"], d["z"], places=9)
        # Week 5 counts only the target weeks graded so far: origins 2, 3 and 4 have one by then (36 players x 3)
        w5 = next(r for r in st["path"] if r["week"] == 5)
        self.assertEqual(w5["rows"], 36 * 3)
        self.assertEqual(SG.team_season(2023, "KC"), "2023:KC")

    def test_tuples_read_as_dicts(self):
        rows = ros_rows(lambda j: 1.2, teams=10)
        tup = [(r["week"], r["origin"], r["key"], r["cluster"], r["off"], r["on"], r["actual"]) for r in rows]
        self.assertEqual(SG.evaluate(rows, ROS), SG.evaluate(tup, ROS))


class WeeklyUnchanged(unittest.TestCase):
    """(c) every weekly-only entry evaluates exactly as before the measure key."""

    def test_c_weekly_entries_as_before(self):
        rows = weekly_rows()
        ref = old_weekly_walk(rows)
        self.assertEqual(ref["state"], "flag")                    # the fixed row set is a real fire
        doc, warns = SG.load(SG.DEFAULT)
        self.assertEqual(warns, [])
        monitors = [e for e in doc["changes"] if e["rule"]["kind"] == "monitor"
                    and e["rule"].get("measure", "weekly") == "weekly"]
        self.assertGreaterEqual(len(monitors), 5)
        for e in monitors:
            self.assertNotIn("measure", e["rule"], e["id"])         # weekly entries carry no measure key
            got = SG.evaluate(rows, e["rule"])
            self.assertEqual({k: got[k] for k in ref}, ref, e["id"])
        self.assertEqual(SG.evaluate(rows, dict(WEEKLY, measure="weekly")), SG.evaluate(rows, WEEKLY))
        self.assertEqual(SG._rule_read(WEEKLY), SG._rule_read(dict(WEEKLY, measure="weekly")))
        self.assertNotIn("measure", SG._rule_read(WEEKLY))


class LaterDeliveryEntry(unittest.TestCase):
    """(d) later_delivery watches rest-of-season totals (owner, 29 Dec 2026)."""

    def test_d_entry(self):
        doc, warns = SG.load(SG.DEFAULT)
        self.assertEqual(warns, [])
        e = next(x for x in doc["changes"] if x["id"] == "later_delivery")
        self.assertNotIn("state", e)
        self.assertEqual(e["rule"].get("measure"), "ros_sum")
        self.assertEqual(e["rule"], {"kind": "monitor", "measure": "ros_sum", "min_weeks": 6,
                                     "z": "protocol.SEASON_BLOCK_Z", "rows": "all"})
        self.assertTrue(SG.is_ros_sum(e))
        self.assertEqual(SG._rule_read(e["rule"])["measure"], "ros_sum")
        self.assertEqual(e["remembers"], {"measure": "ros_sum", "seasons": [{"season": 2023, "z": -3.35},
                                                                            {"season": 2024, "z": -2.31}]})
        self.assertIn("Rest-of-season totals (Recommended) (option chosen, 29 Dec 2026)", e["owner"])
        self.assertIn("Switch on anyway (option chosen, 29 Dec 2026)", e["owner"])
        self.assertEqual((e["id"], e["label"], e["switch"]["kind"]),
                         ("later_delivery", "Later-week delivery settings", "derived_later_value"))

    def test_d_remembered_z_ties_the_back_test(self):
        rep = json.loads((ROOT / "reports" / "delivery_guard_ros.json").read_text())["ros_sum_monitor_N6"]["seasons"]
        doc, _ = SG.load(SG.DEFAULT)
        e = next(x for x in doc["changes"] if x["id"] == "later_delivery")
        for s in e["remembers"]["seasons"]:
            self.assertAlmostEqual(rep[str(s["season"])]["final_z"], s["z"], delta=0.01)
            self.assertIsNotNone(rep[str(s["season"])]["fire_week"])


class NotEvaluated(unittest.TestCase):
    """(e) ros_sum is for kind monitor only; an unknown measure is refused."""

    def test_e_refused(self):
        for rule in (dict(ROS, kind="monitor_cases", min_cases=6), dict(ROS, kind="tally"),
                     dict(WEEKLY, measure="season_sum"), dict(WEEKLY, measure=None)):
            with self.assertRaises(ValueError):
                SG._rule_read(rule)
            doc, warns = SG._check({"version": 1, "changes": [entry(rule)]}, "x.json")
            self.assertEqual(doc["changes"][0]["state"], SG.NOT_EVALUATED, rule)
            self.assertEqual(len(warns), 1)
            self.assertIn("not evaluated", SG.wrap_line(doc["changes"][0], SEASON))
        with self.assertRaises(ValueError):
            SG.walk([], measure="season_sum")
        doc, warns = SG._check({"version": 1, "changes": [entry(ROS)]}, "x.json")
        self.assertEqual(warns, [])


class Lines(unittest.TestCase):
    """(f) the Wrap and page lines of a ros_sum entry say what is watched, within 140 characters, two sentences."""

    def season(self, fire=None, z=-1.2, last=12):
        path = [{"week": w, "rows": 300 * w, "points": -1.0 * w, "z": z} for w in range(3, last + 1)]
        if fire:
            next(r for r in path if r["week"] == fire)["z"] = -2.4
        return {"state": "flag" if fire else "watch", "flag_after_week": fire, "weeks_graded": len(path),
                "path": path, "told": {"page": None, "wrap": None, "scorecard": None}, "owner": None}

    def check(self, line):
        self.assertIsNotNone(line)
        self.assertLessEqual(len(line), 140, line)
        self.assertLessEqual(len(re.findall(r"[.?!](\s|$)", line)), 2, line)
        self.assertNotIn("slot", line.lower())

    def test_f_lines(self):
        cases = {"watch": self.season(), "fire": self.season(fire=9), "fire_now": self.season(fire=9, z=-2.6),
                 "few": dict(self.season(), path=[{"week": 3, "rows": 50, "points": -1.0, "z": None}])}
        for label in ("Later-week delivery settings", "A much longer label for a guarded change that runs on"):
            for name, st in cases.items():
                e = entry(seasons={str(SEASON): st}, label=label)
                w = SG.wrap_line(e, SEASON)
                self.check(w)
                self.assertIn("rest-of-season totals", w, (name, w))
                if name.startswith("fire"):
                    p = SG.page_line(e, SEASON)
                    self.check(p)
                    self.assertIn("rest-of-season totals", p, p)
            for word in ("keep", "off"):
                st = copy.deepcopy(cases["fire"])
                st["owner"] = {"word": word, "at": "2027-11-10T10:00:00Z"}
                e = entry(seasons={str(SEASON): st}, label=label)
                w = SG.wrap_line(e, SEASON)
                self.check(w)
                self.assertIn("rest-of-season totals", w, w)
        e = entry(seasons={str(SEASON): cases["watch"]})
        self.assertEqual(SG.wrap_line(e, SEASON),
                         "Later-week delivery settings, rest-of-season totals: season so far z -1.2 after Week 12; "
                         "watching.")
        e = entry(seasons={str(SEASON): cases["fire"]})
        self.assertEqual(SG.page_line(e, SEASON),
                         "Later-week delivery settings: rest-of-season totals have missed by more this season "
                         "(z -2.4 after Week 9): see the Wrap.")
        # a weekly entry's words are unchanged
        w = entry(rule=WEEKLY, seasons={str(SEASON): cases["watch"]})
        self.assertEqual(SG.wrap_line(w, SEASON), "Later-week delivery settings: season so far z -1.2 after Week 12; "
                                                  "watching.")


if __name__ == "__main__":
    unittest.main()
