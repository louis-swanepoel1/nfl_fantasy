"""Offline tests for the one status table (scripts/status.py). No network, no numpy."""
import ast
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
sys.path[:0] = [str(SCRIPTS), str(ROOT / "tests")]

import status as ST  # noqa: E402

H, Q, D, O, L, N = ST.HEALTHY, ST.QUESTIONABLE, ST.DOUBTFUL, ST.OUT, ST.LONG_TERM, ST.NOT_WITH_TEAM

# Every status string found, by where it comes from (data: the cached Sleeper player file and the
# nflverse injury reports and weekly rosters, 2020-26; code: the lists in scripts/), with its category.
FOUND = {
    "Sleeper injury_status (data)": {
        "Questionable": Q, "Out": O, "IR": L, "PUP": L, "Sus": L, "COV": L, "NA": N},
    "Sleeper injury_status (code only)": {
        "Doubtful": D, "Suspended": L, "NFI": L, "DNR": N},
    "Sleeper roster status": {
        "Active": H, "Inactive": N, "Injured Reserve": L, "Physically Unable to Perform": L,
        "Non Football Injury": L, "Practice Squad": N},
    "nflverse report_status": {
        "Questionable": Q, "Doubtful": D, "Out": O, "Note": H, "Probable": H},
    "nflverse weekly roster status": {
        "ACT": H, "INA": O, "RES": L, "SUS": L, "RSN": L, "PUP": L, "DEV": N, "CUT": N, "RET": N, "RSR": N,
        "NWT": N, "EXE": N, "E01": N, "E14": N, "UFA": N, "RFA": N, "TRC": N, "TRD": N, "TRT": N},
}
PRACTICE = {
    "Full Participation in Practice": "full", "Limited Participation in Practice": "limited",
    "Did Not Participate In Practice": "dnp",            # nflverse practice_status
    "Limited": "limited", "Full": "full", "DNP": "dnp",  # short forms (tests, other feeds)
    "Out": "dnp",                                        # Sleeper practice_participation
    "Note": "none", "\n    ": "none", "": "none", None: "none",
}
# The lists each module keeps today, and the one question each of them answers. Read from the
# source (no imports), so a check skips once its list is gone.
LEGACY = {
    ("model.py", "UNAVAILABLE"): ST.is_out_now,
    ("sim.py", "UNAVAILABLE"): ST.is_out_now,
    ("model.py", "OUT_STATUSES"): ST.expected_out,
    ("spikes.py", "OUT_STATUSES"): ST.expected_out,
    ("qb_context.py", "SOFT_OUT"): ST.expected_out,
    ("qb_avail.py", "SOFT_OUT"): ST.expected_out,
    ("def_absences.py", "OUT_STATUSES"): ST.expected_out,
    ("def_absences.py", "SLEEPER_OUT"): ST.expected_out,
    ("def_components.py", "OUT_STATUSES"): ST.expected_out,
    ("def_components.py", "SLEEPER_OUT"): ST.expected_out,
    ("league_sim.py", "LONG_OUT"): ST.expected_out,
    ("trades.py", "LONG_OUT"): ST.expected_out,
    ("waivers.py", "LONG_OUT"): ST.expected_out,
    ("future.py", "LONG_OUT"): ST.is_long_term,
    ("coming.py", "LONG_OUT"): ST.is_long_term,
    ("coming.py", "WEEK_OUT"): ST.expected_out,
    ("returns.py", "LIVE_IR"): ST.is_long_term,
    ("qb_context.py", "SEVERITY"): ST.known,
    ("features.py", "SOFT"): ST.known,
}


def legacy_strings(fname: str, const: str) -> list[str] | None:
    """The string members of a module-level constant, or None when it's gone."""
    path = SCRIPTS / fname
    if not path.exists():
        return None
    for node in ast.parse(path.read_text()).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == const for t in node.targets):
            v = ast.literal_eval(node.value)
            return [x for x in (list(v) + (list(v.values()) if isinstance(v, dict) else [])) if isinstance(x, str)]
    return None


class Table(unittest.TestCase):
    def test_every_status_found_is_in_the_table_with_its_category(self):
        for source, rows in FOUND.items():
            for s, cat in rows.items():
                self.assertTrue(ST.known(s), f"{source}: {s}")
                self.assertEqual(ST.category(s), cat, f"{source}: {s}")

    def test_the_table_holds_nothing_the_tests_dont_cover(self):
        covered = {s for rows in FOUND.values() for s in rows}
        self.assertEqual(set(ST.STATUS) - covered, set())
        self.assertTrue(set(ST.STATUS.values()) <= set(ST.CATEGORIES))
        self.assertEqual(set(ST.SEVERITY), set(ST.CATEGORIES))

    def test_no_status_is_healthy(self):
        for s in (None, "", "   ", 0):
            self.assertEqual(ST.category(s), H)
            self.assertTrue(ST.known(s))
            self.assertFalse(ST.expected_out(s))

    def test_an_unlisted_status_is_in_doubt_and_flagged(self):
        self.assertEqual(ST.category("Day-to-day"), Q)
        self.assertFalse(ST.known("Day-to-day"))
        self.assertFalse(ST.is_out_now("Day-to-day"))
        self.assertIsNone(ST.known_p_play("Day-to-day"))

    def test_a_reason_in_brackets_is_ignored(self):
        self.assertEqual(ST.norm("Out (Coach's Decision)"), "Out")
        self.assertEqual(ST.category("Out (Coach's Decision)"), O)
        self.assertEqual(ST.norm("  IR "), "IR")

    def test_every_legacy_list_agrees_with_its_question(self):
        """No string a module treats as out/long-term today is treated as less by the table."""
        checked = 0
        for (fname, const), ask in LEGACY.items():
            strings = legacy_strings(fname, const)
            if strings is None:
                continue                                  # migrated: the list is gone
            checked += 1
            for s in strings:
                self.assertTrue(ST.known(s), f"{fname} {const}: {s}")
                self.assertTrue(ask(s), f"{fname} {const}: {s} fails {ask.__name__}")
        if not checked:
            self.skipTest("every legacy list is gone: delete this check")


class Rules(unittest.TestCase):
    def test_na_dnr_cov_are_out_everywhere(self):
        """QB-9 / MX-3: one rule for the statuses the old lists disagreed on."""
        for s in ("NA", "DNR", "COV", "NFI", "Suspended", "Sus", "PUP", "IR", "Out"):
            self.assertTrue(ST.is_out_now(s), s)
            self.assertTrue(ST.expected_out(s), s)
            self.assertEqual(ST.known_p_play(s), 0.0, s)
            self.assertEqual(ST.report_status(s), "Out", s)
            self.assertEqual(ST.severity(s), 3, s)

    def test_doubtful_is_expected_out_but_not_ruled_out(self):
        self.assertTrue(ST.expected_out("Doubtful"))
        self.assertFalse(ST.is_out_now("Doubtful"))
        self.assertIsNone(ST.known_p_play("Doubtful"))
        self.assertEqual(ST.report_status("Doubtful"), "Doubtful")

    def test_questionable_plays_until_news_says_otherwise(self):
        self.assertTrue(ST.is_questionable("Questionable"))
        self.assertFalse(ST.expected_out("Questionable"))
        self.assertFalse(ST.is_long_term("Questionable"))
        self.assertIsNone(ST.known_p_play("Questionable"))
        self.assertFalse(ST.is_questionable("Doubtful"))

    def test_out_is_this_week_only_and_reserve_lists_are_long_term(self):
        self.assertFalse(ST.is_long_term("Out"))
        self.assertFalse(ST.is_long_term("Doubtful"))
        self.assertFalse(ST.is_long_term("INA"))
        for s in ("IR", "PUP", "NFI", "Sus", "Suspended", "COV", "DNR", "NA", "Injured Reserve", "RES",
                  "Practice Squad", "Inactive"):
            self.assertTrue(ST.is_long_term(s), s)

    def test_healthy_strings(self):
        for s in ("Active", "ACT", "Note", "Probable", None):
            self.assertTrue(ST.is_healthy(s), s)
            self.assertIsNone(ST.report_status(s))
            self.assertIsNone(ST.reason(s))

    def test_more_serious_and_merge(self):
        self.assertEqual(ST.more_serious("Questionable", "Out"), "Out")
        self.assertEqual(ST.more_serious("Out", "Questionable"), "Out")
        self.assertEqual(ST.more_serious("Out", "IR"), "Out")              # a tie keeps the first
        self.assertEqual(ST.more_serious(None, "Questionable"), "Questionable")
        # The report and Sleeper as one, in the report's terms (matrix.merge_live_report).
        self.assertEqual(ST.merge("Questionable", "Out"), "Out")           # Friday, then inactive on Sunday
        self.assertEqual(ST.merge("Out", "Questionable"), "Out")
        self.assertEqual(ST.merge(None, "Questionable"), "Questionable")
        self.assertEqual(ST.merge("Questionable", None), "Questionable")
        self.assertEqual(ST.merge("Doubtful", "Questionable"), "Doubtful")
        self.assertIsNone(ST.merge(None, None))
        self.assertIsNone(ST.merge("Note", "Active"))
        for s in ("IR", "PUP", "Sus", "NA", "DNR", "COV"):
            self.assertEqual(ST.merge(None, s), "Out", s)
            self.assertEqual(ST.merge("Questionable", s), "Out", s)

    def test_player_category_reads_both_sleeper_fields(self):
        self.assertEqual(ST.player_category({"status": "Active", "injury_status": None}), H)
        self.assertEqual(ST.player_category({"status": "Active", "injury_status": "Questionable"}), Q)
        self.assertEqual(ST.player_category({"status": "Inactive", "injury_status": None}), N)
        self.assertEqual(ST.player_category({"status": "Injured Reserve", "injury_status": "Questionable"}), L)
        self.assertEqual(ST.player_category({"status": "Active", "injury_status": "Out"}), O)
        self.assertEqual(ST.player_category({}), H)
        self.assertEqual(ST.player_category(None), H)
        self.assertTrue(ST.player_out_now({"status": "Injured Reserve"}))
        self.assertTrue(ST.player_out_now({"status": "Active", "injury_status": "NA"}))
        self.assertFalse(ST.player_out_now({"status": "Active", "injury_status": "Doubtful"}))
        self.assertFalse(ST.player_out_now({"status": "Active"}))

    def test_reason_in_the_pages_words(self):
        want = {"Out": "out", "Doubtful": "doubtful", "IR": "IR", "PUP": "PUP", "NFI": "NFI", "Sus": "suspended",
                "Suspended": "suspended", "Injured Reserve": "IR", "COV": "COVID list", "DNR": "did not report",
                "NA": "not on the active roster", "Questionable": None}
        for s, r in want.items():
            self.assertEqual(ST.reason(s), r, s)
        for s in ST.STATUS:
            self.assertEqual(ST.reason(s) is not None, ST.expected_out(s), s)

    def test_ir_slot_follows_the_league_settings(self):
        on = {"reserve_allow_out": 1, "reserve_allow_doubtful": 1, "reserve_allow_cov": 1,
              "reserve_allow_sus": 0, "reserve_allow_na": 0, "reserve_allow_dnr": 0}
        for s in ("IR", "PUP", "NFI"):
            self.assertTrue(ST.ir_slot_ok(s, {}), s)
            self.assertTrue(ST.ir_slot_ok(s, None), s)
        for s, ok in (("Out", True), ("Doubtful", True), ("COV", True), ("Sus", False), ("Suspended", False),
                      ("NA", False), ("DNR", False), ("Questionable", False), (None, False)):
            self.assertEqual(ST.ir_slot_ok(s, on), ok, s)
            self.assertFalse(ST.ir_slot_ok(s, {}), s)
        self.assertTrue(ST.ir_slot_ok("Sus", {"reserve_allow_sus": 1}))
        self.assertTrue(ST.ir_slot_ok("Suspended", {"reserve_allow_sus": 1}))


class Practice(unittest.TestCase):
    def test_every_practice_string_found(self):
        for text, want in PRACTICE.items():
            self.assertEqual(ST.practice(text), want, repr(text))

    def test_matches_the_copies_it_replaces(self):
        """features.PlayProbability.key and news._prac read the report the same way."""
        try:
            import features
            import news
        except Exception as e:  # noqa: BLE001
            self.skipTest(f"not importable here: {e}")
        for text in ("Full Participation in Practice", "Limited Participation in Practice",
                     "Did Not Participate In Practice", "Note", "", None, "\n    "):
            if hasattr(news, "_prac"):
                self.assertEqual(ST.practice(text), news._prac(text), repr(text))
            if hasattr(features.PlayProbability, "key"):
                self.assertEqual(ST.practice(text), features.PlayProbability.key(None, text).split("|")[1], repr(text))


class OutNow(unittest.TestCase):
    def test_by_status_when_no_chance_of_playing_is_known(self):
        entries = [("a", "Out", None), ("b", "Doubtful", None), ("c", "Questionable", None), ("d", None, None),
                   ("e", "IR", None), ("f", "NA", None), ("g", "DNR", None), ("h", "COV", None),
                   ("i", "Suspended", None), ("j", "NFI", None), (None, "Out", None)]
        self.assertEqual(ST.out_now(entries), {"a", "b", "e", "f", "g", "h", "i", "j"})

    def test_by_chance_of_playing_when_it_is_known(self):
        # Questionable after no practice plays 45% of the time (2020-25): expected out.
        entries = [("a", "Questionable", 0.451), ("b", "Questionable", 0.6), ("c", None, 0.727), ("d", "Out", 0.0),
                   ("e", "Doubtful", 0.004)]
        self.assertEqual(ST.out_now(entries), {"a", "d", "e"})
        self.assertTrue(ST.likely_out(p_play=0.49))
        self.assertFalse(ST.likely_out(p_play=0.5))
        self.assertFalse(ST.likely_out("Out", p_play=0.9))     # a known chance of playing wins
        self.assertTrue(ST.likely_out("Doubtful"))
        self.assertFalse(ST.likely_out())

    def test_traded_or_released_teammates_count_as_out(self):
        self.assertEqual(ST.out_now([("a", None, None)], gone={"t", None}), {"t"})
        self.assertEqual(ST.out_now([], gone=["t"]), {"t"})
        self.assertEqual(ST.out_now([]), set())


if __name__ == "__main__":
    unittest.main()
