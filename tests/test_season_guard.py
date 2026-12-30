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


sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/assets_skip.py
from assets_skip import needs_assets  # noqa: E402  (private assets: skip with the reason when absent)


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


# ------------------------------------------------------------------ the line-estimate volume guard (26 Dec 2026)
class LineEstimateGuard(unittest.TestCase):
    """data/season_guard.json's line_estimate_volume (owner, 26 Dec 2026: "Def, k and volume on"; 2024 remembered):
    loads cleanly, applied() reads data/line_estimate_switch.json through line_estimate.load_switch, its pairs come
    from the line-estimate frame."""

    def setUp(self):
        self.d = Path(tempfile.mkdtemp())

    def live(self):
        doc, warns = SG.load(SG.DEFAULT)
        self.assertEqual(warns, [])
        return next(e for e in doc["changes"] if e["id"] == "line_estimate_volume")

    def test_live_entry(self):
        doc, warns = SG.load(SG.DEFAULT)
        self.assertEqual((len(doc["changes"]), warns), (8, []))   # 8: + qb_rush_k_scr_db (owner, 28 Dec 2026: "Switch on all six"), returns_lead_rb (29 Dec: "Just these two"), later_delivery (29 Dec: "Switch on anyway")
        e = self.live()
        self.assertNotIn("state", e)                        # evaluated, not refused
        self.assertEqual(e["pos"], "RB,WR,TE")
        self.assertEqual(e["remembers"], {"season": 2024, "pair": "last-8 estimate->nested pick", "z": -2.54})
        self.assertEqual(e["rule"], RULE)                   # the standard monitor, the one cut
        self.assertEqual(e["switch"], {"kind": "line_estimate_reader", "remove": ["volume"]})
        self.assertIn("line_estimate_reader", SG.APPLIED)
        self.assertIn("line_estimate_reader", SG.FRAME_KINDS)
        self.assertEqual(e["seasons"], {})
        self.assertIsNone(SG.page_line(e, 2027))
        self.assertIsNone(SG.wrap_line(e, 2027))            # no season graded yet: silent

    def switch(self, readers):
        f = self.d / "line_estimate_switch.json"
        f.write_text(json.dumps({"note": "test", "readers": readers}))
        return f

    def test_applied_false_while_on_true_once_off(self):
        import line_estimate as LE
        e = self.live()
        self.assertFalse(SG.applied(e))                     # the shipped switch: volume on
        cases = [({"K": True, "DEF": True, "volume": True}, False),
                 ({"K": False, "DEF": False, "volume": True}, False),
                 ({"K": True, "DEF": True, "volume": False}, True)]
        for readers, want in cases:
            with mock.patch.object(LE, "SWITCH", self.switch(readers)):
                self.assertEqual(SG.applied(e), want, readers)
        with mock.patch.object(LE, "SWITCH", self.switch({"K": True, "DEF": True, "volume": True})):
            self.assertFalse(SG.applied(dict(e, switch={"kind": "line_estimate_reader", "remove": ["SKILL"]})))
            self.assertFalse(SG.applied(dict(e, switch={"kind": "line_estimate_reader", "remove": []})))
        with mock.patch.object(LE, "SWITCH", self.switch({"volume": False})):
            self.assertFalse(SG.applied(dict(e, switch={"kind": "line_estimate_switch", "remove": ["volume"]})))
            self.assertTrue(SG.applied(e))

    def test_off_reads_switched_off(self):
        import line_estimate as LE
        e = dict(self.live(), seasons={"2027": SG.evaluate(rows(range(1, 10), level=True), RULE)})
        with mock.patch.object(LE, "SWITCH", self.switch({"K": True, "DEF": True, "volume": False})):
            self.assertIn("switched off", SG.wrap_line(e, 2027))
            self.assertIsNone(SG.page_line(e, 2027))

    def test_unknown_kind_is_refused(self):
        raw = json.loads(SG.DEFAULT.read_text())
        for ch in raw["changes"]:
            if ch["id"] == "line_estimate_volume":
                ch["rule"] = dict(ch["rule"], kind="auto_off")
        f = self.d / "sg.json"
        f.write_text(json.dumps(raw))
        doc, warns = SG.load(f)
        e = next(x for x in doc["changes"] if x["id"] == "line_estimate_volume")
        self.assertEqual(e["state"], SG.NOT_EVALUATED)
        self.assertEqual(len(warns), 1)
        self.assertIn("unknown guard rule kind", warns[0])

    def test_frame_pairs(self):
        e = self.live()
        cl = "2027-07-AA-BB"
        fr = [{"s": 2027, "w0": 3, "h": 4, "w": 7, "pos": "WR", "id": "p1", "cluster": cl, "group": "C",
               "reads_line": True, "actual": 9.0, "vol": {"e0": 4.04, "pick": 4.36}},
              {"s": 2027, "w0": 3, "h": 2, "w": 5, "pos": "TE", "id": "p2", "cluster": cl, "group": "C",
               "reads_line": True, "actual": 3.0, "vol": {"e0": 2.0, "pick": 2.0}},
              {"s": 2027, "w0": 3, "h": 2, "w": 5, "pos": "RB", "id": "p3", "cluster": cl, "group": "A",
               "reads_line": False, "actual": 3.0, "vol": {"e0": 2.0, "pick": 5.0}},           # reads no line
              {"s": 2027, "w0": 3, "h": 2, "w": 5, "pos": "RB", "id": "p4", "cluster": cl, "group": "C",
               "reads_line": True, "actual": None, "vol": {"e0": 2.0, "pick": 5.0}},           # not graded
              {"s": 2027, "w0": 3, "h": 2, "w": 5, "pos": "QB", "id": "p5", "cluster": cl, "group": "C",
               "reads_line": True, "actual": 3.0, "vol": {"e0": 2.0, "pick": 5.0}}]            # not guarded
        got = SG.frame_pairs(e, fr)
        self.assertEqual([(r["week"], r["off"], r["on"], r["actual"], r["key"]) for r in got],
                         [(5, 2.0, 2.0, 3.0, "p2"), (7, 4.0, 4.4, 9.0, "p1")])
        st = SG.evaluate(got, e["rule"])
        self.assertEqual([r["week"] for r in st["path"]], [5, 7])
        with self.assertRaises(ValueError):
            SG.frame_pairs(dict(e, switch={"kind": "own_switch_pos", "remove": ["RB"]}), fr)


if __name__ == "__main__":
    unittest.main()


# ------------------------------------------------------------------ the three new kinds (adopt and guard, 25 Dec 2026)
CASES = {"kind": "monitor_cases", "min_cases": 6, "z": "protocol.SEASON_BLOCK_Z", "rows": "all"}


def cases(n, played=0, chance=0.45, week0=1, per_game=1, spread=0.05):
    """n hurt cases, one a week from week0 (per_game cases share a team-game), `played` of them played (the first
    ones). on = the published chance (a little spread so the SE is not 0), off = 0."""
    out = []
    for i in range(n):
        g = i // per_game
        cl = ST.game_cluster(2027, week0 + g, TEAMS[(2 * g) % 32], TEAMS[(2 * g + 1) % 32])
        out.append({"week": week0 + g, "cluster": cl, "off": 0.0,
                    "on": chance + spread * ((i % 3) - 1), "actual": 1.0 if i < played else 0.0})
    return out


class CaseForm(unittest.TestCase):
    def test_constant_is_the_derived_n(self):
        rep = json.loads((ROOT / "reports" / "adopt_and_guard_min_cases.json").read_text())
        self.assertTrue(rep["primary"]["bar_pass"])
        self.assertEqual(SG.GUARD_MIN_CASES, rep["primary"]["live_N"])
        self.assertEqual(SG.evaluate(cases(6), {"kind": "monitor_cases"})["state"], "flag")   # default = derived

    def test_fires_at_n_cases_with_z_below_cut(self):
        st = SG.evaluate(cases(8), CASES)
        self.assertEqual(st["state"], "flag")
        r = next(x for x in st["path"] if x["week"] == st["flag_after_week"])
        self.assertEqual(r["rows"], 6)                      # not before the 6th case
        self.assertTrue(P.clearly_worse(r["z"]))
        self.assertEqual((r["played"], round(r["said"], 2)), (0, 0.45))

    def test_no_fire_at_n_minus_one_cases(self):
        self.assertEqual(SG.evaluate(cases(5), CASES)["state"], "watch")
        self.assertEqual(SG.evaluate(cases(5), dict(CASES, min_cases=5))["state"], "flag")

    def test_no_fire_at_z_minus_1_9(self):
        pairs = cases(12, played=3)
        z = SG.evaluate(pairs, CASES)["path"][-1]["z"]
        with mock.patch.object(P, "SEASON_BLOCK_Z", z - 0.1):      # the same season read against a cut just below
            self.assertEqual(SG.evaluate(pairs, CASES)["state"], "watch")
        with mock.patch.object(ST, "paired_diff", lambda *a, **k: {"z": -1.9, "mean": -0.1, "se": 0.05}):
            self.assertEqual(SG.evaluate(cases(12), CASES)["state"], "watch")

    def test_case_form_is_squared_points_form_is_absolute(self):
        seen = []
        real = ST.paired_diff

        def spy(*a, **k):
            seen.append(k.get("squared"))
            return real(*a, **k)
        with mock.patch.object(ST, "paired_diff", spy):
            SG.evaluate(cases(3), CASES)
            SG.evaluate(rows(range(1, 3)), RULE)
        self.assertEqual(seen, [True] * 3 + [False] * 2)
        st = SG.evaluate(cases(2, played=1, spread=0.0), CASES)     # d = (0-y)^2 - (p-y)^2 summed
        self.assertAlmostEqual(st["path"][-1]["points"], (1 - 0.55 ** 2) + (0 - 0.45 ** 2))

    def test_clusters_by_team_game(self):
        """Two cases from one game are one cluster: the same 12 cases read as 6 games, not 12."""
        seen = []
        real = ST.paired_diff

        def spy(a, b, c, **k):
            seen.append(len(set(c)))
            return real(a, b, c, **k)
        with mock.patch.object(ST, "paired_diff", spy):
            SG.evaluate(cases(12, per_game=2), CASES)
        self.assertEqual(seen[-1], 6)

    def test_tally_never_flags_and_one_walk(self):
        self.assertEqual(SG.evaluate(cases(20), {"kind": "tally"})["state"], "watch")
        a = SG.evaluate(cases(9, played=1), CASES)
        b = SG.walk(cases(9, played=1), min_weeks=1, min_cases=6, squared=True)
        self.assertEqual(a["path"], b["path"])

    def test_entry_and_state_checks(self):
        e = {"id": "x", "pos": "QB", "rule": CASES, "switch": {"kind": "hurt_served_week_pos", "remove": ["QB"]}}
        good = SG.update(e, 2027, cases(8))
        self.assertIsNone(SG._entry_problem(good))
        early = copy.deepcopy(good)                         # a flag before the 6th case is a bad file
        st = early["seasons"]["2027"]
        st["flag_after_week"] = st["path"][4]["week"]          # 5 cases, z already below the cut
        self.assertTrue(P.clearly_worse(st["path"][4]["z"]))
        self.assertIn("not a fire", SG._entry_problem(early))
        tal = dict(good, rule={"kind": "tally"})
        self.assertIn("not a fire", SG._entry_problem(tal))
        self.assertIn("min_cases", SG._entry_problem(dict(e, rule=dict(CASES, min_cases=0))))


class LedgerKinds(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())

    def entry(self, kind, pos="QB", rule=RULE):
        return {"id": kind, "label": kind, "pos": pos, "rule": rule, "switch": {"kind": kind, "remove": pos.split(",")}}

    def test_applied_reads_each_live_switch(self):
        rp, os_ = self.d / "returns_params.json", self.d / "own_switch.json"
        rp.write_text(json.dumps({"hurt_served": {"week": {"pos": {"QB": {"served": False}, "RB": {"served": True}}}}}))
        os_.write_text(json.dumps({"positions": {"QB": True, "RB": True}}))
        hurt, own = self.entry("hurt_served_week_pos"), self.entry("own_switch_pos")
        mix = self.entry("mate_mix_pos", "RB,WR,TE")
        import with_without as WW
        with mock.patch.object(SG, "RETURNS_PARAMS", rp), mock.patch.object(SG, "OWN_SWITCH", os_):
            self.assertTrue(SG.applied(hurt))               # QB not served: the change is off -> 'switched off'
            rp.write_text(json.dumps({"hurt_served": {"week": {"pos": {"QB": {"served": True}}}}}))
            self.assertFalse(SG.applied(hurt))
            self.assertFalse(SG.applied(own))
            os_.write_text(json.dumps({"positions": {"QB": False}}))
            self.assertTrue(SG.applied(own))
            rp.write_text("{broken")
            self.assertFalse(SG.applied(hurt))              # unreadable: pending, never 'switched off'
        with mock.patch.object(WW, "MIX", True), mock.patch.object(WW, "MIX_POS", ("RB", "WR", "TE")):
            self.assertFalse(SG.applied(mix))
        with mock.patch.object(WW, "MIX", False):
            self.assertTrue(SG.applied(mix))
        with mock.patch.object(WW, "MIX", True), mock.patch.object(WW, "MIX_POS", ("RB",)):
            self.assertFalse(SG.applied(mix))               # still on at RB
        with mock.patch.object(WW, "MIX", True), mock.patch.object(WW, "MIX_POS", ()):
            self.assertTrue(SG.applied(mix))

    def test_live_entries_load_and_read(self):
        doc, warns = SG.load(SG.DEFAULT)
        self.assertEqual(warns, [])
        ids = {e["id"]: e for e in doc["changes"]}
        self.assertEqual(set(ids), {"rb_share_split", "qb_hurt_this_week", "qb_own_model", "mate_in_doubt_mix",
                                    "line_estimate_volume", "qb_rush_k_scr_db",   # + qb_rush.K_SCR_DB (owner, 28 Dec)
                                    "returns_lead_rb",                            # + returns.LEAD RB (owner, 29 Dec)
                                    "later_delivery"})                            # + delivery settings (owner, 29 Dec)
        h = ids["qb_hurt_this_week"]
        self.assertEqual((h["rule"]["kind"], h["rule"]["min_cases"]), ("monitor_cases", SG.GUARD_MIN_CASES))
        self.assertEqual(h["remembers"], {"season": 2025, "pair": "0->family", "z": -2.57})
        self.assertEqual(ids["qb_own_model"]["remembers"]["season"], 2023)
        self.assertEqual(ids["mate_in_doubt_mix"]["switch"]["remove"], ["RB", "WR", "TE"])
        for e in ids.values():
            self.assertIsNone(SG.page_line(e, 2027))        # nothing graded: no page line, nothing alarming

    def test_ledger_pairs_each_kind_and_missing_counted(self):
        cl = ST.game_cluster(2026, 3, "AA", "BB")
        rows_ = [
            {"week": 3, "pos": "QB", "cluster": cl, "p_basis": "hurt", "p_play": 0.4, "played": False, "actual": 0.0},
            {"week": 3, "pos": "QB", "cluster": cl, "p_basis": None, "p_play": 0.9, "played": True, "actual": 20.0,
             "own_pts": 18.0, "bench_pts": 16.0},
            {"week": 4, "pos": "QB", "cluster": cl, "played": True, "actual": 20.0, "own_pts": 18.0, "bench_pts": None},
            {"week": 4, "pos": "WR", "cluster": cl, "played": True, "actual": 9.0, "healthy_pts": 10.0, "mate_doubt": 1.5},
            {"week": 5, "pos": "TE", "cluster": cl, "played": True, "actual": 9.0, "healthy_pts": 7.0, "mate_doubt": None},
            {"week": 5, "pos": "RB", "cluster": cl, "played": False, "actual": 0.0, "healthy_pts": 7.0, "mate_doubt": 0.0}]
        p, m = SG.ledger_pairs(self.entry("hurt_served_week_pos"), rows_)
        self.assertEqual([(x["off"], x["on"], x["actual"]) for x in p], [(0.0, 0.4, 0.0)])
        p, m = SG.ledger_pairs(self.entry("own_switch_pos"), rows_)
        self.assertEqual([(x["off"], x["on"]) for x in p], [(16.0, 18.0)])
        self.assertEqual(m, {4: 1})                         # counted, never filled in
        p, m = SG.ledger_pairs(self.entry("mate_mix_pos", "RB,WR,TE"), rows_)
        self.assertEqual([(x["off"], x["on"]) for x in p], [(8.5, 10.0)])
        self.assertEqual(m, {5: 1})
        doc = SG.ledger_update({"changes": [self.entry("own_switch_pos"), dict(self.entry("share_split_pos"), id="rb")]},
                               2026, rows_)
        self.assertEqual([e["id"] for e in doc["changes"]], ["own_switch_pos"])
        self.assertEqual(doc["changes"][0]["seasons"]["2026"]["missing_weeks"], [4])

    @needs_assets("data/returns_params.json")
    def test_flag_switches_nothing_off(self):
        files = [ROOT / "data" / "returns_params.json", ROOT / "data" / "own_switch.json", ROOT / "scripts" / "with_without.py"]
        before = [f.read_bytes() for f in files]
        e = dict(self.entry("hurt_served_week_pos", rule=CASES), seasons={})
        led = [{"week": w["week"], "pos": "QB", "cluster": w["cluster"], "p_basis": "hurt", "p_play": w["on"],
                "played": False, "actual": 0.0} for w in cases(10)]
        ent = self.d / "entries.json"
        ent.write_text(json.dumps({"version": 1, "changes": [e]}))
        ok, notes = SG.write_ledger_state(2027, led, entries=ent, path=self.d / "led.json")
        self.assertTrue(ok, notes)
        doc, warns = SG.load_merged(None, ent, ledger=self.d / "led.json")
        self.assertEqual(warns, [])
        self.assertTrue(SG.fired(doc["changes"][0], 2027))
        SG.owner_warnings(2027, ent)
        self.assertEqual([f.read_bytes() for f in files], before)
        # a flag stays for the season when the ledger later reads level
        led2 = [dict(x, played=True, actual=1.0) for x in led]   # the same weeks re-graded: no fire on their own
        self.assertEqual(SG.evaluate(SG.ledger_pairs(e, led2)[0], CASES)["state"], "watch")
        SG.write_ledger_state(2027, led2, entries=ent, path=self.d / "led.json")
        doc, _ = SG.load_merged(None, ent, ledger=self.d / "led.json")
        self.assertTrue(SG.fired(doc["changes"][0], 2027))

    def test_unreadable_ledger_state_is_never_a_fire(self):
        ent = self.d / "entries.json"
        ent.write_text(json.dumps({"version": 1, "changes": [dict(self.entry("own_switch_pos"), seasons={})]}))
        (self.d / "led.json").write_text("{nope")
        doc, warns = SG.load_merged(None, ent, ledger=self.d / "led.json")
        self.assertEqual(len(warns), 1)
        self.assertFalse(SG.fired(doc["changes"][0], 2027))


class ReturnsLeadGuard(unittest.TestCase):
    """data/season_guard.json's returns_lead_rb (owner, 29 Dec 2026, option card job 5: "Just these two
    (Recommended)" = the two returns gates on "with lam refit and an RB 2021 season guard"). It remembers RB 2021,
    z -2.12 for returns.LEAD alone (round 1); as served, with both gates on, that cell is z -1.31."""

    def test_entry_and_applied(self):
        import derived_keyrole as DK
        doc, warns = SG.load(SG.DEFAULT)
        self.assertEqual(warns, [])
        e = next(x for x in doc["changes"] if x["id"] == "returns_lead_rb")
        self.assertEqual((e["pos"], e["remembers"]["season"], e["remembers"]["z"], e["remembers"]["as_served_z"]),
                         ("RB", 2021, -2.12, -1.31))
        self.assertEqual(e["rule"], {"kind": "monitor", "min_weeks": SG.GUARD_MIN_WEEKS,
                                     "z": "protocol.SEASON_BLOCK_Z", "rows": "all"})
        self.assertEqual(e["switch"], {"kind": "derived_keyrole_value", "remove": ["returns.LEAD"]})
        self.assertIn("Just these two", e["owner"][0])
        self.assertFalse(SG.applied(e))                 # live: ON True and returns.LEAD served, so not switched off
        with mock.patch.object(DK, "ON", True), mock.patch.object(DK, "SERVED", ("returns.LEAD", "returns.INFLATED")):
            self.assertFalse(SG.applied(e))
        with mock.patch.object(DK, "ON", False):
            self.assertTrue(SG.applied(e))
        with mock.patch.object(DK, "ON", True), mock.patch.object(DK, "SERVED", ("returns.INFLATED",)):
            self.assertTrue(SG.applied(e))              # no longer served: the switch-off has landed
        self.assertFalse(SG.applied(dict(e, switch={"kind": "derived_keyrole_value", "remove": ["returns.NOPE"]})))
        self.assertFalse(SG.applied(dict(e, switch={"kind": "derived_keyrole_value", "remove": []})))


class LaterDeliveryGuard(unittest.TestCase):
    """data/season_guard.json's later_delivery (owner, 29 Dec 2026, option card job 7: "Switch on anyway" = the six
    derived delivery settings served, with delivery.TABLE refitted to 15 horizons). Since 29 Dec 2026 ("Rest-of-season
    totals (Recommended)") it watches rest-of-season totals and remembers 2023 (z -3.35) and 2024 (z -2.31), the
    served arm's sum seasons clearly worse (reports/delivery_on.json; tests/test_season_guard_ros.py)."""

    SIX = ["delivery.PRIOR", "delivery.STARTER_SNAP", "delivery.RETURN_GAMES", "delivery.MIN_LEVEL",
           "delivery.MIN_P_PLAY", "delivery.HORIZONS"]

    def test_entry_and_applied(self):
        import derived_later as DLR
        doc, warns = SG.load(SG.DEFAULT)
        self.assertEqual(warns, [])
        e = next(x for x in doc["changes"] if x["id"] == "later_delivery")
        self.assertNotIn("state", e)                    # evaluated, not refused
        self.assertEqual((e["pos"], e["adopted"], e["remembers"]),
                         ("all", "2026-12-29", {"measure": "ros_sum", "seasons": [{"season": 2023, "z": -3.35},
                                                                                  {"season": 2024, "z": -2.31}]}))
        self.assertEqual(e["rule"], {"kind": "monitor", "measure": "ros_sum", "min_weeks": SG.GUARD_MIN_WEEKS,
                                     "z": "protocol.SEASON_BLOCK_Z", "rows": "all"})
        self.assertEqual(e["switch"], {"kind": "derived_later_value", "remove": self.SIX})
        self.assertIn("Switch on anyway", e["owner"][0])
        self.assertIn("derived_later_value", SG.APPLIED)
        self.assertFalse(SG.applied(e))                 # live: ON True and all six served, so not switched off
        with mock.patch.object(DLR, "ON", False):
            self.assertTrue(SG.applied(e))
        with mock.patch.object(DLR, "ON", True), mock.patch.object(DLR, "SERVED", ("delivery.PRIOR",)):
            self.assertFalse(SG.applied(e))             # one still served: not off
        with mock.patch.object(DLR, "ON", True), mock.patch.object(DLR, "SERVED", ()):
            self.assertTrue(SG.applied(e))              # none served: the switch-off has landed
        self.assertFalse(SG.applied(dict(e, switch={"kind": "derived_later_value", "remove": ["delivery.NOPE"]})))
        with self.assertRaises(ValueError):
            SG._derived_later_applied({"kind": "derived_later_value", "remove": ["returns.LEAD"]})
        self.assertFalse(SG.applied(dict(e, switch={"kind": "derived_later_value", "remove": []})))
        self.assertIsNone(SG.page_line(e, 2027))       # nothing graded: no page line


class QbRushGuard(unittest.TestCase):
    """data/season_guard.json's qb_rush_k_scr_db (owner, 28 Dec 2026: "Switch on all six"; K_SCR_DB 150 -> 12 adopted
    with 2026 one season below z -2, z -2.11, rule season-guard-r3-2026-12-25)."""

    def test_entry_and_applied(self):
        import derived_qbstat as DQ
        doc, warns = SG.load(SG.DEFAULT)
        self.assertEqual(warns, [])
        e = next(x for x in doc["changes"] if x["id"] == "qb_rush_k_scr_db")
        self.assertEqual((e["pos"], e["remembers"]["season"], e["remembers"]["z"]), ("QB", 2026, -2.11))
        self.assertEqual(e["switch"], {"kind": "derived_qbstat_value", "remove": ["qb_rush.K_SCR_DB"]})
        self.assertIn("Switch on all six", e["owner"][0])
        with mock.patch.object(DQ, "ON", True):
            self.assertFalse(SG.applied(e))             # on: the switch-off has not landed
        with mock.patch.object(DQ, "ON", False):
            self.assertTrue(SG.applied(e))
        self.assertFalse(SG.applied(dict(e, switch={"kind": "derived_qbstat_value", "remove": ["qb_rush.NOPE"]})))
