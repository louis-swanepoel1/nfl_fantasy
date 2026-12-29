"""scripts/derived_later.py: job 7's switch (reports/derived_later.md, registry
reports/registry/derive_later_clocks_20261229.jsonl). Shipped ON (owner, 29 Dec 2026: "Switch on anyway"): every
wired reader in delivery.py reads the derived value exactly (value and type), all six served, none held, and
delivery.TABLE is the refit to 15 horizons (its 3-dp pooled values pinned). Flipped off in a fresh process, every
name reads today's value. DERIVED holds only the six delivery names, whose registered primary passed. ON True without
the owner's line naming derived_later fails. Offline, standard library (numpy hidden works).
    python -m unittest tests.test_derived_later -v
"""
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts")]

import delivery as DL  # noqa: E402
import derived_later as DLR  # noqa: E402

REGISTRY = ROOT / "reports" / "registry" / "derive_later_clocks_20261229.jsonl"
DECISIONS = ROOT / "reports" / "owner_decisions.jsonl"

# today's values, written out (the off state must be exactly these)
TODAY = {
    "delivery.PRIOR": 3000.0,
    "delivery.STARTER_SNAP": {"RB": 0.5, "WR": 0.65, "TE": 0.6},
    "delivery.RETURN_GAMES": 3,
    "delivery.MIN_LEVEL": 3.0,
    "delivery.MIN_P_PLAY": 0.5,
    "delivery.HORIZONS": (1, 2, 3, 4, 5),
}
# the registry idea each derived name belongs to
IDEA_OF = {"delivery.": "later_delivery"}


def idea_of(name):
    return next(i for p, i in IDEA_OF.items() if name.startswith(p))


def passed_ideas():
    """Ideas whose pre-registered primary's recorded verdict adopts (protocol.verdict, season-guard rule)."""
    out = set()
    for line in REGISTRY.read_text().splitlines():
        r = json.loads(line)
        if r.get("kind") != "result" or not r.get("primary"):
            continue
        v = (r.get("result") or {}).get("verdict")
        if isinstance(v, dict) and v.get("adopt") is True and v.get("rule") == "season-guard-r3-2026-12-25":
            out.add(r["idea"])
    return out


def read_in_process(on: bool) -> dict:
    """delivery.py's wired constants as a fresh interpreter reads them with derived_later.ON set to on."""
    code = (f"import sys, json; sys.path.insert(0, {str(ROOT / 'scripts')!r}); import derived_later as D; "
            f"D.ON = {on!r}; import delivery as DL; "
            "print(json.dumps({'delivery.' + n: getattr(DL, n) for n in "
            "('PRIOR', 'STARTER_SNAP', 'RETURN_GAMES', 'MIN_LEVEL', 'MIN_P_PLAY', 'HORIZONS')}))")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True, cwd=str(ROOT))
    return json.loads(out.stdout)


def jsonish(v):
    return json.loads(json.dumps(v))


# the refit's pooled factor (python scripts/research_delivery.py params with derived_later on, 29 Dec 2026), 3 dp
POOLED_REFIT = {1: 0.94, 2: 0.91, 3: 0.883, 4: 0.856, 5: 0.848, 6: 0.829, 7: 0.822, 8: 0.803, 9: 0.801, 10: 0.791,
                11: 0.79, 12: 0.79, 13: 0.778, 14: 0.766, 15: 0.715}
NAMES = ("delivery.PRIOR", "delivery.STARTER_SNAP", "delivery.RETURN_GAMES", "delivery.MIN_LEVEL",
         "delivery.MIN_P_PLAY", "delivery.HORIZONS")


class Shipped(unittest.TestCase):
    def test_switch_is_on_serving_all_six(self):
        self.assertIs(DLR.ON, True)
        self.assertEqual(set(DLR.SERVED), set(NAMES))
        self.assertEqual(DLR.HELD, ())
        self.assertNotEqual(DLR.state(), "")

    def test_on_needs_the_owners_line(self):
        """ON is the owner's word only: a line in reports/owner_decisions.jsonl naming derived_later."""
        if not DLR.ON:
            return
        lines = [json.loads(x) for x in DECISIONS.read_text().splitlines() if x.strip()]
        named = [d for d in lines if "derived_later" in (str(d.get("binds", "")) + str(d.get("decision", "")))]
        self.assertTrue(named, "derived_later.ON is True without an owner decision naming derived_later")
        self.assertTrue(any(d.get("quote") == "Switch on anyway" for d in named), "the 29 Dec 2026 switch-on line")

    def test_wired_constants_are_the_derived_exact_values(self):
        for name in NAMES:
            got, want = getattr(DL, name.split(".", 1)[1]), DLR.DERIVED[name]
            self.assertEqual(got, want, name)
            self.assertEqual(type(got), type(want), name)
        self.assertEqual(DL.HORIZONS, tuple(range(1, 16)))

    def test_the_table_is_the_refit_to_15_horizons(self):
        self.assertEqual(DL.TABLE["pooled"], POOLED_REFIT)
        for pos in DL.POSITIONS:
            self.assertEqual(sorted(DL.TABLE[pos]), list(range(1, 16)), pos)
            for h in DL.HORIZONS:
                self.assertEqual(set(DL.TABLE[pos][h]), {"all", *DL.STATES}, (pos, h))

    def test_the_served_factor_is_the_pooled_horizon(self):
        for pos in ("QB", "RB", "WR", "TE", "K"):
            for h in range(1, 21):
                self.assertEqual(DL.delivery(pos, h), DL.TABLE["pooled"][min(h, 15)], (pos, h))
            self.assertEqual(DL.delivery(pos, 0), 1.0)
        for h in range(0, 18):
            self.assertEqual(DL.delivery("DEF", h), 1.0)
        ros = {"weekly": {12: 10.0, 13: 10.0, 28: 10.0}, "value": 30.0}
        self.assertIs(DL.deliver(ros, "DEF", 12, lambda w: {}), ros, "a DEF counts in full")
        got = DL.deliver(ros, "WR", 12, lambda w: {})["weekly"]
        self.assertEqual(got, {12: 10.0, 13: round(10.0 * POOLED_REFIT[1], 2), 28: round(10.0 * POOLED_REFIT[15], 2)})

    def test_starter_reads_the_derived_snap(self):
        self.assertTrue(DL.starter("RB", 0.35) and not DL.starter("RB", 0.34))
        self.assertTrue(DL.starter("WR", 0.85) and not DL.starter("WR", 0.84))
        self.assertTrue(DL.starter("TE", 0.45) and not DL.starter("TE", 0.44))


class Switch(unittest.TestCase):
    def test_off_hands_back_the_very_object(self):
        with mock.patch.object(DLR, "ON", False):
            for name in list(DLR.DERIVED) + ["not.a.constant"]:
                today = object()
                self.assertIs(DLR.get(name, today), today)
            self.assertEqual(DLR.state(), "")

    def test_on_serves_only_served_names(self):
        today = object()
        with mock.patch.object(DLR, "ON", True):
            for name in DLR.SERVED:
                self.assertEqual(DLR.get(name, today), DLR.DERIVED[name])
            for name in DLR.HELD:
                self.assertIs(DLR.get(name, today), today)
            for name in ("not.a.constant", "returns.LEAD", "model.QB_CLIP", "delivery.SERVED", "delivery.TABLE"):
                self.assertIs(DLR.get(name, today), today, name)

    def test_derived_is_exactly_the_six_delivery_names(self):
        """Any non-delivery value added to DERIVED (or served) fails."""
        self.assertEqual(set(DLR.DERIVED), set(NAMES))
        self.assertEqual(sorted(DLR.SERVED + DLR.HELD), sorted(DLR.DERIVED))
        self.assertFalse(set(DLR.SERVED) & set(DLR.HELD))
        self.assertTrue(all(n.startswith("delivery.") for n in DLR.SERVED))

    def test_every_derived_value_differs_from_todays(self):
        self.assertEqual(sorted(DLR.DERIVED), sorted(TODAY))
        for name, v in DLR.DERIVED.items():
            self.assertNotEqual(v, TODAY[name], name)

    def test_derived_holds_only_passed_primaries(self):
        ok = passed_ideas()
        self.assertEqual(ok, {"later_delivery"})
        for name in DLR.DERIVED:
            self.assertIn(idea_of(name), ok, name)

    def test_off_process_reads_today(self):
        self.assertEqual(read_in_process(False), jsonish(TODAY))

    def test_off_process_serves_todays_table(self):
        """Off (or a population name held, the season guard's remedy) serves main's table, not the refit flattened at
        5 horizons (PM review gap 1, 29 Dec 2026)."""
        today = [0.919, 0.896, 0.875, 0.854, 0.847, 0.847, 0.847, 0.847]
        for setup in ("D.ON = False", "D.HELD = ('delivery.MIN_LEVEL',)", "D.HELD = ('delivery.HORIZONS',)"):
            code = (f"import sys, json; sys.path.insert(0, {str(ROOT / 'scripts')!r}); import derived_later as D; "
                    f"{setup}; import delivery as DL; "
                    "print(json.dumps([DL.REFIT_SERVED, DL.TABLE is DL.TABLE_TODAY, "
                    "[DL.delivery(p, h) for p in ('QB', 'WR', 'K') for h in (1, 2, 3, 4, 5, 6, 10, 15)], "
                    "DL.delivery('DEF', 3)]))")
            out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True,
                                 cwd=str(ROOT))
            refit, is_today, got, dfn = json.loads(out.stdout)
            self.assertFalse(refit, setup)
            self.assertTrue(is_today, setup)
            self.assertEqual(got, today * 3, setup)
            self.assertEqual(dfn, 1.0, setup)

    def test_todays_table_is_mains(self):
        self.assertEqual(DL.TABLE_TODAY["pooled"], {1: 0.919, 2: 0.896, 3: 0.875, 4: 0.854, 5: 0.847})
        self.assertIs(DL.TABLE, DL.TABLE_REFIT)
        self.assertTrue(DL.REFIT_SERVED)

    def test_on_process_serves_every_derived_value(self):
        got = read_in_process(True)
        for name in DLR.DERIVED:
            self.assertEqual(got[name], jsonish(DLR.DERIVED[name]), name)


if __name__ == "__main__":
    unittest.main()
