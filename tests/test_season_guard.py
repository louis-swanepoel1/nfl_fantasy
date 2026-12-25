"""Offline tests for scripts/season_guard.py: the in-season watch on an adopted change (owner, 25 Dec 2026, "Watch
and tell"). Synthetic rows only, no network, runs with numpy hidden.
    python -m unittest tests.test_season_guard -v
"""
import copy
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import protocol as P  # noqa: E402
import season_guard as SG  # noqa: E402
import stats as ST  # noqa: E402

RULE = {"kind": "monitor", "min_weeks": 6, "z": "protocol.SEASON_BLOCK_Z", "rows": "all"}
TEAMS = [f"T{i:02d}" for i in range(32)]


def rows(weeks, harm=lambda w: 0.0, seed=1, games=8, per=3, sd=4.0, level=False, mirror=False):
    """Graded rows (week, cluster, off, on, actual): `games` team-games a week, `per` rows each. on = off pushed
    away from the actual by harm(w) (+ a little noise), so harm > 0 = the change misses by more. level: on == off.
    mirror: every second game is the first one with off and on swapped (a noisy change that is exactly level)."""
    rng = random.Random(seed)
    out = []
    for w in weeks:
        for g in range(games):
            cl = ST.game_cluster(2027, w, TEAMS[2 * g], TEAMS[2 * g + 1])
            if mirror and g % 2:
                out += [(w, cl, on, off, y) for (_, _, off, on, y) in out[-per:]]
                continue
            for _ in range(per):
                y = 12.0
                off = y + rng.gauss(0, sd)
                if level:
                    on = off
                else:
                    on = off + (harm(w) * (1 if off >= y else -1)) + rng.gauss(0, 0.5)
                out.append((w, cl, off, on, y))
    return out


def zs(state):
    return [r["z"] for r in state["path"]]


class Evaluate(unittest.TestCase):
    def test_fires_first_week_from_the_sixth_graded_week_below_the_cut(self):
        st = SG.evaluate(rows(range(1, 19), harm=lambda w: 1.5 if w >= 9 else 0.0), RULE)
        path = st["path"]
        expect = next(r["week"] for i, r in enumerate(path) if i >= 5 and r["z"] is not None and r["z"] < -2.0)
        self.assertEqual(st["state"], "flag")
        self.assertEqual(st["flag_after_week"], expect)
        self.assertGreater(expect, 9 - 1)                      # nothing before the harm began
        before = [r["z"] for r in path[5:] if r["week"] < expect]
        self.assertTrue(before and all(z >= -2.0 for z in before))
        # the fire week's z is stats.paired_diff's, recomputed here on rows with week <= w
        sub = [r for r in rows(range(1, 19), harm=lambda w: 1.5 if w >= 9 else 0.0) if r[0] <= expect]
        d = ST.paired_diff([r[2] - r[4] for r in sub], [r[3] - r[4] for r in sub], [r[1] for r in sub])
        self.assertAlmostEqual(next(r["z"] for r in path if r["week"] == expect), d["z"], places=12)

    def test_harm_from_week_one_waits_for_the_sixth_graded_week(self):
        five = SG.evaluate(rows(range(1, 6), harm=lambda w: 3.0), RULE)
        self.assertTrue(all(z < -5 for z in zs(five)), zs(five))
        self.assertEqual(five["state"], "watch")
        self.assertIsNone(five["flag_after_week"])
        six = SG.evaluate(rows(range(1, 7), harm=lambda w: 3.0), RULE)
        self.assertEqual(six["flag_after_week"], 6)

    def test_graded_weeks_are_counted_not_week_numbers(self):
        self.assertEqual(SG.evaluate(rows(range(2, 8), harm=lambda w: 3.0), RULE)["flag_after_week"], 7)
        self.assertEqual(SG.evaluate(rows([1, 3, 5, 7, 9, 11], harm=lambda w: 3.0), RULE)["flag_after_week"], 11)
        self.assertEqual(SG.evaluate(rows([1, 3, 5, 7, 9], harm=lambda w: 3.0), RULE)["state"], "watch")

    def test_z_exactly_at_the_cut_does_not_fire(self):
        pairs = rows(range(1, 7), harm=lambda w: 3.0)
        z6 = SG.evaluate(pairs, RULE)["path"][-1]["z"]
        with mock.patch.object(P, "SEASON_BLOCK_Z", z6):
            self.assertEqual(SG.evaluate(pairs, RULE)["state"], "watch")
        with mock.patch.object(P, "SEASON_BLOCK_Z", z6 + 1e-9):
            self.assertEqual(SG.evaluate(pairs, RULE)["flag_after_week"], 6)

    def test_the_cut_is_protocols(self):
        pairs = rows(range(1, 19), harm=lambda w: 0.1, seed=3)
        at2 = SG.evaluate(pairs, RULE)["flag_after_week"]
        self.assertIsNotNone(at2)
        with mock.patch.object(P, "SEASON_BLOCK_Z", -4.0):
            at4 = SG.evaluate(pairs, RULE)["flag_after_week"]
        self.assertIsNotNone(at4)
        self.assertGreater(at4, at2)
        with mock.patch.object(P, "SEASON_BLOCK_Z", -1000.0):
            self.assertEqual(SG.evaluate(pairs, RULE)["state"], "watch")

    def test_level_change_scores_exactly_zero_and_never_fires(self):
        st = SG.evaluate(rows(range(1, 19), level=True), RULE)
        self.assertEqual(st["state"], "watch")
        self.assertTrue(all(r["z"] == 0.0 and r["points"] == 0.0 for r in st["path"]))

    def test_noisy_but_level_change_never_fires(self):
        st = SG.evaluate(rows(range(1, 19), harm=lambda w: 2.0, mirror=True, games=10), RULE)
        self.assertEqual(st["state"], "watch")
        self.assertTrue(all(abs(r["points"]) < 1e-9 for r in st["path"]))
        self.assertTrue(all(z is None or abs(z) < 1e-6 for z in zs(st)))

    def test_path_has_every_graded_week_and_continues_after_a_fire(self):
        st = SG.evaluate(rows(range(1, 19), harm=lambda w: 3.0), RULE)
        self.assertEqual([r["week"] for r in st["path"]], list(range(1, 19)))
        self.assertEqual(st["weeks_graded"], 18)
        self.assertEqual(st["flag_after_week"], 6)
        self.assertEqual(set(st["path"][0]), {"week", "rows", "points", "z"})
        self.assertEqual(st["path"][-1]["rows"], 18 * 8 * 3)
        self.assertLess(st["path"][-1]["points"], 0)          # more miss with the change
        quiet = SG.evaluate(rows(range(1, 19)), RULE)
        self.assertEqual(len(quiet["path"]), 18)

    def test_a_better_change_never_fires(self):
        st = SG.evaluate(rows(range(1, 19), harm=lambda w: -3.0), RULE)
        self.assertEqual(st["state"], "watch")
        self.assertTrue(all(z > 2 for z in zs(st)[5:]))

    def test_dict_rows_and_tuple_rows_agree(self):
        pairs = rows(range(1, 10), harm=lambda w: 1.0)
        dicts = [dict(zip(("week", "cluster", "off", "on", "actual"), r)) for r in pairs]
        self.assertEqual(SG.evaluate(pairs, RULE), SG.evaluate(dicts, RULE))

    def test_rule_checks(self):
        pairs = rows(range(1, 8), harm=lambda w: 3.0)
        with self.assertRaises(ValueError):
            SG.evaluate(pairs, dict(RULE, kind="signal"))
        with self.assertRaises(ValueError):
            SG.evaluate(pairs, dict(RULE, z=-1.5))
        self.assertEqual(SG.evaluate(pairs, {"kind": "monitor"})["flag_after_week"], 6)   # min_weeks defaults
        self.assertEqual(SG.evaluate(pairs, dict(RULE, min_weeks=7))["flag_after_week"], 7)

    def test_no_switch_in_this_module(self):
        self.assertFalse(hasattr(SG, "is_on"))
        st = SG.evaluate(rows(range(1, 8), harm=lambda w: 3.0), RULE)
        self.assertNotIn("switch", st)
        self.assertEqual(st["told"], {"page": None, "wrap": None, "scorecard": None})
        self.assertIsNone(st["owner"])
        self.assertEqual(SG.GUARD_MIN_WEEKS, 6)


def entry(label="RB share rule", pairs=None):
    e = {"id": "rb_share_split", "label": label, "pos": "RB", "rule": dict(RULE), "seasons": {}}
    return SG.update(e, 2027, pairs) if pairs is not None else e


class Helpers(unittest.TestCase):
    def test_fired_latest_and_told_are_pure(self):
        e = entry(pairs=rows(range(1, 10), harm=lambda w: 3.0))
        self.assertTrue(SG.fired(e, 2027))
        self.assertFalse(SG.fired(e, 2028))
        self.assertEqual(SG.latest(e, 2027)["week"], 9)
        self.assertIsNone(SG.latest(e, 2028))
        before = copy.deepcopy(e)
        e2 = SG.mark_told(e, 2027, "page", "2027-11-02T06:10:00+00:00")
        self.assertEqual(e, before)
        self.assertEqual(e2["seasons"]["2027"]["told"]["page"], "2027-11-02T06:10:00+00:00")
        with self.assertRaises(ValueError):
            SG.mark_told(e, 2027, "sms", 1)
        with self.assertRaises(ValueError):
            SG.mark_told(e, 2028, "wrap", 9)

    def test_fired_needs_the_flag_state_and_its_week(self):
        e = forced("RB share rule", -2.3, 8, -2.4, 9)
        self.assertTrue(SG.fired(e, 2027))
        watch = copy.deepcopy(e)
        watch["seasons"]["2027"]["state"] = "watch"            # a week left over without the flag: no fire
        self.assertFalse(SG.fired(watch, 2027))
        self.assertIsNone(SG.page_line(watch, 2027))
        no_week = copy.deepcopy(e)
        no_week["seasons"]["2027"]["flag_after_week"] = None
        self.assertFalse(SG.fired(no_week, 2027))
        self.assertFalse(SG.fired(dict(e, state=SG.NOT_EVALUATED), 2027))

    def test_update_keeps_told_and_owner(self):
        e = entry(pairs=rows(range(1, 9), harm=lambda w: 3.0))
        e = SG.mark_told(e, 2027, "wrap", 8)
        e["seasons"]["2027"]["owner"] = {"word": "off", "at": "2027-11-03T08:00:00+02:00"}
        e3 = SG.update(e, 2027, rows(range(1, 10), harm=lambda w: 3.0))
        self.assertEqual(e3["seasons"]["2027"]["told"]["wrap"], 8)
        self.assertEqual(e3["seasons"]["2027"]["owner"]["word"], "off")
        self.assertEqual(e3["seasons"]["2027"]["weeks_graded"], 9)


class Load(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, text):
        p = self.dir / "season_guard.json"
        p.write_text(text if isinstance(text, str) else json.dumps(text))
        return p

    def assert_doc_off(self, doc, warnings):
        self.assertEqual(doc["state"], SG.NOT_EVALUATED)
        self.assertEqual(doc["changes"], [])
        self.assertEqual(len(warnings), 1)
        self.assertLessEqual(len(warnings[0]), 140)

    def test_missing_invalid_and_a_list(self):
        self.assert_doc_off(*SG.load(self.dir / "nope.json"))
        self.assert_doc_off(*SG.load(self.write("{not json")))
        self.assert_doc_off(*SG.load(self.write([1, 2])))
        self.assert_doc_off(*SG.load(self.write({"version": 1})))

    def bad_entry_reads_not_evaluated(self, mutate):
        fired = entry(pairs=rows(range(1, 10), harm=lambda w: 3.0))
        self.assertTrue(SG.fired(fired, 2027))
        bad = mutate(copy.deepcopy(fired))
        doc, warnings = SG.load(self.write({"version": 1, "changes": [bad, entry()]}))
        e = doc["changes"][0]
        self.assertEqual(e["state"], SG.NOT_EVALUATED)
        self.assertEqual(len(warnings), 1)
        self.assertFalse(SG.fired(e, 2027))
        self.assertIsNone(SG.page_line(e, 2027))
        self.assertEqual(SG.wrap_line(e, 2027), "RB share rule: not evaluated this week.")
        self.assertNotIn("state", doc["changes"][1])            # the good entry is untouched

    def test_entry_without_rule(self):
        self.bad_entry_reads_not_evaluated(lambda e: {k: v for k, v in e.items() if k != "rule"})

    def test_entry_without_id(self):
        self.bad_entry_reads_not_evaluated(lambda e: dict(e, id=""))

    def test_unknown_rule_kind(self):
        self.bad_entry_reads_not_evaluated(lambda e: dict(e, rule=dict(RULE, kind="signal")))

    def test_malformed_path(self):
        def m(e):
            e["seasons"]["2027"]["path"] = "weeks"
            return e
        self.bad_entry_reads_not_evaluated(m)

    def test_flag_without_its_week_in_the_path(self):
        def m(e):
            e["seasons"]["2027"]["flag_after_week"] = 30
            return e
        self.bad_entry_reads_not_evaluated(m)

    def test_a_flag_the_path_does_not_bear_out_is_never_a_fire(self):
        """Review, 25 Dec 2026: a state that says 'flag' at a week whose z is not below the cut (level, better,
        exactly the cut, no z), or before the rule's graded week, is a bad file: not evaluated, no fire line."""
        for z in (1.5, 0.0, -1.9, P.SEASON_BLOCK_Z, None):
            def m(e, z=z):
                w = e["seasons"]["2027"]["flag_after_week"]
                next(r for r in e["seasons"]["2027"]["path"] if r["week"] == w)["z"] = z
                return e
            self.bad_entry_reads_not_evaluated(m)

        def early(e):                                   # the 5th graded week, z far below the cut
            st = e["seasons"]["2027"]
            st["flag_after_week"] = st["path"][4]["week"]
            return e
        self.bad_entry_reads_not_evaluated(early)
        e = entry(pairs=rows(range(1, 10), harm=lambda w: 3.0))
        e["rule"] = dict(e["rule"], min_weeks=7)        # the entry's own rule counts: its flag after 6 is too early
        doc, warnings = SG.load(self.write({"version": 1, "changes": [e]}))
        self.assertEqual(len(warnings), 1)
        self.assertFalse(SG.fired(doc["changes"][0], 2027))
        self.assertIsNone(SG.page_line(doc["changes"][0], 2027))

    def test_a_good_state_round_trips(self):
        e = entry(pairs=rows(range(1, 10), harm=lambda w: 3.0))
        doc, warnings = SG.load(self.write({"version": 1, "changes": [e]}))
        self.assertEqual(warnings, [])
        self.assertTrue(SG.fired(doc["changes"][0], 2027))

    def test_shipped_file_loads_clean(self):
        doc, warnings = SG.load()
        self.assertEqual(warnings, [])
        self.assertEqual(doc["version"], 1)
        e = next(c for c in doc["changes"] if c["id"] == "rb_share_split")
        self.assertEqual(e["pos"], "RB")
        self.assertEqual(e["label"], "RB share rule")
        self.assertEqual(e["rule"]["min_weeks"], 6)
        self.assertEqual(e["rule"]["z"], "protocol.SEASON_BLOCK_Z")
        self.assertEqual(e["remembers"]["season"], 2025)
        self.assertEqual(e["seasons"], {})
        self.assertEqual(e["switch"], {"kind": "share_split_pos", "remove": ["RB"]})   # what the weekly arm applies
        self.assertNotIn("answers", e)                                                    # no answer shipped
        self.assertIsNone(SG.wrap_line(e, 2027))
        self.assertIsNone(SG.page_line(e, 2027))


LONG = "WR and TE share split with the rookie, returner and new-team adjustments"


def forced(label, fire_z, fire_week, last_z, last_week):
    path = [{"week": w, "rows": 30 * w, "points": -1.0, "z": -0.5} for w in range(1, last_week + 1)]
    path[fire_week - 1]["z"] = fire_z
    path[-1]["z"] = last_z
    return {"id": "x", "label": label, "pos": "RB", "rule": dict(RULE), "seasons": {"2027": {
        "state": "flag", "flag_after_week": fire_week, "weeks_graded": last_week, "path": path,
        "told": {"page": None, "wrap": None, "scorecard": None}, "owner": None}}}


class Words(unittest.TestCase):
    def check(self, text):
        self.assertIsNotNone(text)
        self.assertLessEqual(len(text), 140, text)
        self.assertLessEqual(len(re.findall(r"[.!?](?:\s|$)", text)), 2, text)
        low = text.lower()
        for bad in ("slot", "if he plays", "if active", "paired", "cluster"):
            self.assertNotIn(bad, low, text)
        self.assertIsNone(re.search(r"\bse\b", low), text)

    def test_the_three_styles(self):
        e = forced("RB share rule", -2.3, 8, -2.31, 8)
        self.assertEqual(SG.wrap_line(e, 2027),
                         "RB share rule: season so far z -2.3 after Week 8, worse than without it. Switch it off?")
        self.assertEqual(SG.page_line(e, 2027),
                         "RB share rule has missed by more this season (z -2.3 after Week 8): see the Wrap.")
        w = entry(pairs=rows(range(1, 10), harm=lambda w: 0.0, seed=5))
        z = SG.latest(w, 2027)["z"]
        self.assertEqual(SG.wrap_line(w, 2027), f"RB share rule: season so far z {SG._fz(z)} after Week 9; watching.")
        self.assertIsNone(SG.page_line(w, 2027))

    def test_every_form_fits_with_the_longest_label(self):
        for lab in ("RB share rule", LONG, LONG + " and the weather"):
            for e in (forced(lab, -12.3, 18, -12.3, 18), forced(lab, -2.3, 8, -1.4, 18),
                      forced(lab, -12.3, 6, -12.3, 18)):
                self.check(SG.wrap_line(e, 2027))
                self.check(SG.page_line(e, 2027))
            quiet = forced(lab, -12.3, 18, -12.3, 18)
            quiet["seasons"]["2027"].update(state="watch", flag_after_week=None)
            self.check(SG.wrap_line(quiet, 2027))
            self.assertIsNone(SG.page_line(quiet, 2027))
            quiet["seasons"]["2027"]["path"][-1]["z"] = None
            self.check(SG.wrap_line(quiet, 2027))
            self.check(SG.wrap_line(dict(quiet, state=SG.NOT_EVALUATED), 2027))

    def test_a_z_just_past_the_cut_never_reads_as_the_cut(self):
        self.assertEqual(SG.page_line(forced("RB share rule", -2.03, 10, -2.1, 18), 2027),
                         "RB share rule has missed by more this season (z -2.03 after Week 10): see the Wrap.")
        self.assertEqual(SG._fz(-1.96), "-2.0")              # not worse, and the cut itself does not fire
        self.assertEqual(SG._fz(-0.04), "0.0")
        self.assertEqual(SG._fz(1.95), "+1.9")

    def test_recovered_after_a_fire_still_asks(self):
        line = SG.wrap_line(forced("RB share rule", -2.3, 8, -1.4, 12), 2027)
        self.assertEqual(line, "RB share rule: flagged after Week 8 (z -2.3), now z -1.4 after Week 12. Switch it off?")

    def test_applied_reads_the_live_constant(self):
        import model
        e = entry()
        e["switch"] = {"kind": "share_split_pos", "remove": ["RB"]}
        with mock.patch.object(model, "SHARE_SPLIT_POS", ("WR", "TE", "RB")):
            self.assertFalse(SG.applied(e))
        with mock.patch.object(model, "SHARE_SPLIT_POS", ("WR", "TE")):
            self.assertTrue(SG.applied(e))
            for sw in ({"kind": "unknown", "remove": ["RB"]}, {"kind": "share_split_pos", "remove": []}, None):
                self.assertFalse(SG.applied(dict(e, switch=sw)), sw)    # unknown or empty: never "switched off"
        self.assertFalse(SG.applied(None))

    def test_no_page_line_without_a_fire(self):
        self.assertIsNone(SG.page_line(entry(pairs=rows(range(1, 19), level=True)), 2027))
        self.assertIsNone(SG.page_line(entry(), 2027))


class StandardLibrary(unittest.TestCase):
    def test_source_imports_no_numpy(self):
        src = (ROOT / "scripts" / "season_guard.py").read_text()
        self.assertIsNone(re.search(r"^\s*(import|from)\s+numpy", src, re.M))
        self.assertNotIn("numpy", src.replace("numpy-free", ""))

    def test_runs_with_numpy_hidden(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "numpy.py").write_text("raise ImportError('numpy hidden for this test')\n")
            code = ("import sys; sys.path.insert(0, " + repr(str(ROOT / "scripts")) + "); import season_guard as S; "
                    "e = {'id': 'x', 'label': 'RB share rule', 'pos': 'RB', 'rule': {'kind': 'monitor'}}; "
                    "pairs = [(w, f'g{w}-{g}', 10.0 + g / 3, 11.0 + g / 2, 10.5) for w in range(1, 8) for g in range(8)]; "
                    "e = S.update(e, 2027, pairs); print(S.wrap_line(e, 2027)); S.load(); "
                    "print('numpy' in sys.modules)")
            env = dict(os.environ, PYTHONPATH=d)
            out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, timeout=60)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertTrue(out.stdout.strip().endswith("False"), out.stdout)


if __name__ == "__main__":
    unittest.main()
