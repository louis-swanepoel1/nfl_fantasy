"""scripts/derived_later.py: job 7's switch (reports/derived_later.md, registry
reports/registry/derive_later_clocks_20261229.jsonl). Shipped OFF: every wired reader in delivery.py reads today's
exact value and state() is ''. Flipped on in a fresh process, each SERVED name reads its derived value and each HELD
one (the objective conflict) stays today's. DERIVED holds only names whose registered primary passed. ON True without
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


class Shipped(unittest.TestCase):
    def test_switch_is_off(self):
        self.assertIs(DLR.ON, False)
        self.assertEqual(DLR.state(), "")

    def test_on_needs_the_owners_line(self):
        """ON is the owner's word only: a line in reports/owner_decisions.jsonl naming derived_later."""
        if not DLR.ON:
            return
        lines = [json.loads(x) for x in DECISIONS.read_text().splitlines() if x.strip()]
        named = [d for d in lines if "derived_later" in (str(d.get("binds", "")) + str(d.get("decision", "")))]
        self.assertTrue(named, "derived_later.ON is True without an owner decision naming derived_later")

    def test_wired_constants_are_todays_exact_values(self):
        for name, today in TODAY.items():
            got = getattr(DL, name.split(".", 1)[1])
            self.assertEqual(got, today, name)
            self.assertEqual(type(got), type(today), name)

    def test_todays_table_and_served_factor_are_unchanged(self):
        self.assertEqual(DL.TABLE["pooled"], {1: 0.919, 2: 0.896, 3: 0.875, 4: 0.854, 5: 0.847})
        self.assertEqual([DL.delivery("WR", h) for h in (0, 1, 5, 9)], [1.0, 0.919, 0.847, 0.847])
        self.assertTrue(DL.starter("RB", 0.5) and not DL.starter("RB", 0.49) and not DL.starter("WR", 0.64))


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
            self.assertIs(DLR.get("not.a.constant", today), today)
            for name in DLR.HELD:
                self.assertNotIn(name, DLR.state())

    def test_served_and_held_split_derived(self):
        self.assertEqual(sorted(DLR.SERVED + DLR.HELD), sorted(DLR.DERIVED))
        self.assertFalse(set(DLR.SERVED) & set(DLR.HELD))
        # the three that reach the served pooled factor carry the objective conflict: held
        self.assertEqual(set(DLR.HELD), {"delivery.MIN_LEVEL", "delivery.MIN_P_PLAY", "delivery.HORIZONS"})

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

    def test_on_process_serves_served_and_holds_held(self):
        got = read_in_process(True)
        for name in DLR.SERVED:
            self.assertEqual(got[name], jsonish(DLR.DERIVED[name]), name)
        for name in DLR.HELD:
            self.assertEqual(got[name], jsonish(TODAY[name]), name)


if __name__ == "__main__":
    unittest.main()
