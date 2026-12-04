"""Offline tests for the one status table (scripts/status.py). No network, no numpy."""
import ast
import re
import sys
import tempfile
import unittest
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
REPORT = ROOT / "reports" / "lineup_status_inventory.md"
sys.path[:0] = [str(SCRIPTS), str(ROOT / "tests")]

# The one way to import it (scripts/status.py says why): `status` is a local in many callers.
import status as AV  # noqa: E402

H, Q, D, O, L, N = AV.HEALTHY, AV.QUESTIONABLE, AV.DOUBTFUL, AV.OUT, AV.LONG_TERM, AV.NOT_WITH_TEAM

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
# Strings the app makes itself, read through norm() (not table keys): the matrix rows' label for
# games missed while off the report (matrix.py), and Sleeper's reason in brackets.
MADE = {"IR (off report)": ("IR", L), "Out (Coach's Decision)": ("Out", O)}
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
    ("model.py", "UNAVAILABLE"): AV.is_out_now,
    ("sim.py", "UNAVAILABLE"): AV.is_out_now,
    ("model.py", "OUT_STATUSES"): AV.expected_out,
    ("spikes.py", "OUT_STATUSES"): AV.expected_out,
    ("qb_context.py", "SOFT_OUT"): AV.expected_out,
    ("qb_avail.py", "SOFT_OUT"): AV.expected_out,
    ("def_absences.py", "OUT_STATUSES"): AV.expected_out,
    ("def_absences.py", "SLEEPER_OUT"): AV.expected_out,
    ("def_components.py", "OUT_STATUSES"): AV.expected_out,
    ("def_components.py", "SLEEPER_OUT"): AV.expected_out,
    ("league_sim.py", "LONG_OUT"): AV.expected_out,
    ("trades.py", "LONG_OUT"): AV.expected_out,
    ("waivers.py", "LONG_OUT"): AV.expected_out,
    ("waivers.py", "SEASON_OUT"): AV.is_long_term,        # job 2a's waivers.absent_share: later weeks 0
    ("future.py", "LONG_OUT"): AV.is_long_term,
    ("coming.py", "LONG_OUT"): AV.is_long_term,
    ("coming.py", "WEEK_OUT"): AV.expected_out,
    ("returns.py", "LIVE_IR"): AV.is_long_term,
    ("qb_context.py", "SEVERITY"): AV.known,
    ("features.py", "SOFT"): AV.known,
}


def legacy_strings(fname: str, const: str) -> list[str] | None:
    """The string members of a module-level constant; None when it's gone, or no longer written
    out as a literal (`LONG_OUT = SEASON_OUT | {...}`, `set(...)`): either way it was migrated."""
    path = SCRIPTS / fname
    if not path.exists():
        return None
    for node in ast.parse(path.read_text()).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == const for t in node.targets):
            try:
                v = ast.literal_eval(node.value)
            except (ValueError, TypeError):
                return None                               # no longer a literal list: migrated
            return [x for x in (list(v) + (list(v.values()) if isinstance(v, dict) else [])) if isinstance(x, str)]
    return None


@lru_cache(maxsize=None)
def _bound(folder: Path) -> tuple:
    """(file name, line, the name bound, the module when it is `import module as name`) for every
    binding in every script of a folder: parameters, assignments, loop, with and except names,
    defs, classes and imports. Parsed once."""
    out = []
    for path in sorted(folder.glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Import):
                names = [(a.asname or a.name.split(".")[0], a.name if a.asname else None) for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [(a.asname or a.name, None) for a in node.names]
            elif isinstance(node, ast.Name):
                names = [] if isinstance(node.ctx, ast.Load) else [(node.id, None)]
            elif isinstance(node, ast.arg):
                names = [(node.arg, None)]
            elif isinstance(node, ast.MatchMapping):
                names = [(node.rest, None)]
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.ExceptHandler,
                                   ast.MatchAs, ast.MatchStar)):
                names = [(node.name, None)]
            else:
                continue
            out += [(path.name, node.lineno, n, mod) for n, mod in names if n]
    return tuple(out)


def bindings(name: str, module: str, folder: Path = SCRIPTS) -> list[str]:
    """Every place a script binds `name`, as "file.py:line". `import <module> as <name>` is the
    one binding allowed. An alias with no other binding can be called from any function."""
    return [f"{f}:{line}" for f, line, n, mod in _bound(folder) if n == name and mod != module]


def module_refs(text: str, name: str) -> list[str]:
    """The attributes read off a bare `name` in a text: "x" for `name.x`, but not for `self.name.x`,
    `other_name.x` or `"name"`."""
    return re.findall(r"(?<![\w.])" + re.escape(name) + r"\.([A-Za-z_]\w*)", text)


def migration_map() -> str | None:
    """Section 5 of the inventory (the brief for switching the callers); None once the report
    is archived."""
    if not REPORT.exists():
        return None
    text = REPORT.read_text()
    a, b = text.index("\n## 5. "), text.index("\n## 6. ")
    return text[a:b]


def check_migration_map(tc: unittest.TestCase, mod, module: str, alias: str, at_least: int) -> None:
    """The map's replacement calls must run where they are pasted: the module is called by its
    alias, never by its bare name, and every function named exists."""
    section = migration_map()
    if section is None:
        tc.skipTest("the inventory is gone: delete this check")
    used = module_refs(REPORT.read_text(), alias)
    tc.assertGreaterEqual(len(module_refs(section, alias)), at_least, f"the map doesn't call {alias}")
    tc.assertEqual(sorted({n for n in used if not hasattr(mod, n)}), [], f"not in scripts/{module}.py")
    bare = sorted({n for n in module_refs(section, module) if hasattr(mod, n)})
    tc.assertEqual(bare, [], f"write {alias}.x, not {module}.x: `{module}` is a local name in many callers")


class Table(unittest.TestCase):
    def test_every_status_found_is_in_the_table_with_its_category(self):
        for source, rows in FOUND.items():
            for s, cat in rows.items():
                self.assertTrue(AV.known(s), f"{source}: {s}")
                self.assertEqual(AV.category(s), cat, f"{source}: {s}")

    def test_the_table_holds_nothing_the_tests_dont_cover(self):
        covered = {s for rows in FOUND.values() for s in rows}
        self.assertEqual(set(AV.STATUS) - covered, set())
        self.assertTrue(set(AV.STATUS.values()) <= set(AV.CATEGORIES))
        self.assertEqual(set(AV.SEVERITY), set(AV.CATEGORIES))

    def test_no_status_is_healthy(self):
        for s in (None, "", "   ", 0):
            self.assertEqual(AV.category(s), H)
            self.assertTrue(AV.known(s))
            self.assertFalse(AV.expected_out(s))

    def test_an_unlisted_status_is_in_doubt_and_flagged(self):
        self.assertEqual(AV.category("Day-to-day"), Q)
        self.assertFalse(AV.known("Day-to-day"))
        self.assertFalse(AV.is_out_now("Day-to-day"))
        self.assertIsNone(AV.known_p_play("Day-to-day"))

    def test_a_reason_in_brackets_is_ignored(self):
        self.assertEqual(AV.norm("Out (Coach's Decision)"), "Out")
        self.assertEqual(AV.category("Out (Coach's Decision)"), O)
        self.assertEqual(AV.norm("  IR "), "IR")

    def test_strings_the_app_makes_itself(self):
        """matrix.week_rows labels games missed off the report "IR (off report)" (it reaches
        league_sim and news through the row). It is IR: expected out, long term."""
        for s, (spelt, cat) in MADE.items():
            self.assertEqual(AV.norm(s), spelt, s)
            self.assertEqual(AV.category(s), cat, s)
            self.assertTrue(AV.known(s), s)
            self.assertTrue(AV.expected_out(s), s)
            self.assertEqual(AV.report_status(s), "Out", s)
        src = (SCRIPTS / "matrix.py").read_text()
        if '"IR (off report)"' not in src:
            self.skipTest("matrix.py no longer writes the label: drop it from MADE")

    def test_letter_case_does_not_matter(self):
        for s, cat in (("out", O), ("OUT", O), ("questionable", Q), ("QUESTIONABLE", Q), ("doubtful", D),
                       ("ir", L), ("pup", L), ("na", N), ("dnr", N), ("active", H), ("injured reserve", L),
                       ("out (coach's decision)", O)):
            self.assertEqual(AV.category(s), cat, s)
            self.assertTrue(AV.known(s), s)
        self.assertEqual(AV.norm("OUT"), "Out")
        self.assertEqual(AV.norm("sUs"), "Sus")
        self.assertEqual(AV.norm("SUS"), "SUS")                 # a spelling the table has stays as written
        self.assertEqual(AV.norm("Day-To-Day"), "Day-To-Day")   # so does one it doesn't have
        self.assertTrue(AV.is_out_now("out"))
        self.assertEqual(AV.report_status("doubtful"), "Doubtful")
        self.assertEqual(AV.reason("SUSPENDED"), "suspended")
        self.assertTrue(AV.ir_slot_ok("pup", {"reserve_slots": 1}))
        self.assertTrue(AV.ir_slot_ok("out", {"reserve_allow_out": 1, "reserve_slots": 1}))
        # Two spellings that differ only by case must mean the same thing.
        by_fold = {}
        for s, cat in AV.STATUS.items():
            self.assertEqual(by_fold.setdefault(s.casefold(), cat), cat, s)

    def test_every_legacy_list_agrees_with_its_question(self):
        """No string a module treats as out/long-term today is treated as less by the table."""
        checked = 0
        for (fname, const), ask in LEGACY.items():
            strings = legacy_strings(fname, const)
            if strings is None:
                continue                                  # migrated: the list is gone
            checked += 1
            for s in strings:
                self.assertTrue(AV.known(s), f"{fname} {const}: {s}")
                self.assertTrue(ask(s), f"{fname} {const}: {s} fails {ask.__name__}")
        if not checked:
            self.skipTest("every legacy list is gone: delete this check")

    def test_the_later_weeks_rule_reads_the_tables_sets(self):
        """waivers.absent_share (job 2a: the one rule for an absent player with no return timeline)
        counts later weeks 0, half or in full by its own two sets. The table must hold them: 0 only
        for a long-term status, less than all only for an expected-out one. The other way round
        the table is stricter on NA, DNR and COV (long term; absent_share says half): the
        inventory's row S19a."""
        try:
            import waivers
        except Exception as e:  # noqa: BLE001
            self.skipTest(f"waivers not importable here: {e}")
        if not hasattr(waivers, "absent_share"):
            self.skipTest("waivers.absent_share isn't here yet (job 2a) or is gone (migrated)")
        for s in [None, *AV.STATUS]:
            share = waivers.absent_share(s)
            if share == 0.0:
                self.assertTrue(AV.is_long_term(s), s)
            if share < 1.0:
                self.assertTrue(AV.expected_out(s), s)
            if not AV.expected_out(s):
                self.assertEqual(share, 1.0, s)


class Rules(unittest.TestCase):
    def test_na_dnr_cov_are_out_everywhere(self):
        """QB-9 / MX-3: one rule for the statuses the old lists disagreed on."""
        for s in ("NA", "DNR", "COV", "NFI", "Suspended", "Sus", "PUP", "IR", "Out"):
            self.assertTrue(AV.is_out_now(s), s)
            self.assertTrue(AV.expected_out(s), s)
            self.assertEqual(AV.known_p_play(s), 0.0, s)
            self.assertEqual(AV.report_status(s), "Out", s)
            self.assertEqual(AV.severity(s), 3, s)

    def test_doubtful_is_expected_out_but_not_ruled_out(self):
        self.assertTrue(AV.expected_out("Doubtful"))
        self.assertFalse(AV.is_out_now("Doubtful"))
        self.assertIsNone(AV.known_p_play("Doubtful"))
        self.assertEqual(AV.report_status("Doubtful"), "Doubtful")

    def test_questionable_plays_until_news_says_otherwise(self):
        self.assertTrue(AV.is_questionable("Questionable"))
        self.assertFalse(AV.expected_out("Questionable"))
        self.assertFalse(AV.is_long_term("Questionable"))
        self.assertIsNone(AV.known_p_play("Questionable"))
        self.assertFalse(AV.is_questionable("Doubtful"))

    def test_out_is_this_week_only_and_reserve_lists_are_long_term(self):
        self.assertFalse(AV.is_long_term("Out"))
        self.assertFalse(AV.is_long_term("Doubtful"))
        self.assertFalse(AV.is_long_term("INA"))
        for s in ("IR", "PUP", "NFI", "Sus", "Suspended", "COV", "DNR", "NA", "Injured Reserve", "RES",
                  "Practice Squad", "Inactive"):
            self.assertTrue(AV.is_long_term(s), s)

    def test_healthy_strings(self):
        for s in ("Active", "ACT", "Note", "Probable", None):
            self.assertTrue(AV.is_healthy(s), s)
            self.assertIsNone(AV.report_status(s))
            self.assertIsNone(AV.reason(s))

    def test_more_serious_and_merge(self):
        self.assertEqual(AV.more_serious("Questionable", "Out"), "Out")
        self.assertEqual(AV.more_serious("Out", "Questionable"), "Out")
        self.assertEqual(AV.more_serious("Out", "IR"), "Out")              # a tie keeps the first
        self.assertEqual(AV.more_serious(None, "Questionable"), "Questionable")
        # The report and Sleeper as one, in the report's terms (matrix.merge_live_report).
        self.assertEqual(AV.merge("Questionable", "Out"), "Out")           # Friday, then inactive on Sunday
        self.assertEqual(AV.merge("Out", "Questionable"), "Out")
        self.assertEqual(AV.merge(None, "Questionable"), "Questionable")
        self.assertEqual(AV.merge("Questionable", None), "Questionable")
        self.assertEqual(AV.merge("Doubtful", "Questionable"), "Doubtful")
        self.assertIsNone(AV.merge(None, None))
        self.assertIsNone(AV.merge("Note", "Active"))
        for s in ("IR", "PUP", "Sus", "NA", "DNR", "COV"):
            self.assertEqual(AV.merge(None, s), "Out", s)
            self.assertEqual(AV.merge("Questionable", s), "Out", s)

    def test_player_category_reads_both_sleeper_fields(self):
        self.assertEqual(AV.player_category({"status": "Active", "injury_status": None}), H)
        self.assertEqual(AV.player_category({"status": "Active", "injury_status": "Questionable"}), Q)
        self.assertEqual(AV.player_category({"status": "Inactive", "injury_status": None}), N)
        self.assertEqual(AV.player_category({"status": "Injured Reserve", "injury_status": "Questionable"}), L)
        self.assertEqual(AV.player_category({"status": "Active", "injury_status": "Out"}), O)
        self.assertEqual(AV.player_category({}), H)
        self.assertEqual(AV.player_category(None), H)
        self.assertTrue(AV.player_out_now({"status": "Injured Reserve"}))
        self.assertTrue(AV.player_out_now({"status": "Active", "injury_status": "NA"}))
        self.assertFalse(AV.player_out_now({"status": "Active", "injury_status": "Doubtful"}))
        self.assertFalse(AV.player_out_now({"status": "Active"}))

    def test_player_category_takes_the_longer_absence_when_both_fields_rule_him_out(self):
        """Out this week on a reserve-list or inactive roster status is out for the coming weeks too."""
        for roster, cat in (("Inactive", N), ("Injured Reserve", L), ("Practice Squad", N)):
            sp = {"injury_status": "Out", "status": roster}
            self.assertEqual(AV.player_category(sp), cat, roster)
            self.assertTrue(AV.player_category(sp) in (L, N))
            self.assertTrue(AV.player_out_now(sp))
        self.assertEqual(AV.player_category({"injury_status": "Out", "status": "Active"}), O)
        self.assertEqual(AV.player_category({"injury_status": "IR", "status": "Inactive"}), L)   # the injury field first
        self.assertEqual(AV.player_category({"injury_status": "NA", "status": "Injured Reserve"}), N)
        self.assertEqual(AV.more_serious("Out", "Inactive"), "Out")      # the stored string is unchanged

    def test_reason_in_the_pages_words(self):
        want = {"Out": "out", "Doubtful": "doubtful", "IR": "IR", "PUP": "PUP", "NFI": "NFI", "Sus": "suspended",
                "Suspended": "suspended", "Injured Reserve": "IR", "COV": "COVID list", "DNR": "did not report",
                "NA": "not on the active roster", "Questionable": None}
        for s, r in want.items():
            self.assertEqual(AV.reason(s), r, s)
        for s in AV.STATUS:
            self.assertEqual(AV.reason(s) is not None, AV.expected_out(s), s)

    def test_ir_slot_follows_the_league_settings(self):
        on = {"reserve_allow_out": 1, "reserve_allow_doubtful": 1, "reserve_allow_cov": 1,
              "reserve_allow_sus": 0, "reserve_allow_na": 0, "reserve_allow_dnr": 0}
        for s in ("IR", "PUP", "NFI"):
            self.assertTrue(AV.ir_slot_ok(s, {"reserve_slots": 1}), s)
            self.assertTrue(AV.ir_slot_ok(s, None), s)
            self.assertFalse(AV.ir_slot_ok(s, {"reserve_slots": 0}), s)     # a league with no IR slot
            self.assertFalse(AV.ir_slot_ok(s, {}), s)                       # none listed: none
        on["reserve_slots"] = 1
        for s, ok in (("Out", True), ("Doubtful", True), ("COV", True), ("Sus", False), ("Suspended", False),
                      ("NA", False), ("DNR", False), ("Questionable", False), (None, False)):
            self.assertEqual(AV.ir_slot_ok(s, on), ok, s)
            self.assertFalse(AV.ir_slot_ok(s, {}), s)
        self.assertTrue(AV.ir_slot_ok("Sus", {"reserve_allow_sus": 1, "reserve_slots": 1}))
        self.assertTrue(AV.ir_slot_ok("Suspended", {"reserve_allow_sus": 1, "reserve_slots": 1}))
        self.assertFalse(AV.ir_slot_ok("Out", {"reserve_allow_out": 1, "reserve_slots": 0}))


class Practice(unittest.TestCase):
    def test_every_practice_string_found(self):
        for text, want in PRACTICE.items():
            self.assertEqual(AV.practice(text), want, repr(text))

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
                self.assertEqual(AV.practice(text), news._prac(text), repr(text))
            if hasattr(features.PlayProbability, "key"):
                self.assertEqual(AV.practice(text), features.PlayProbability.key(None, text).split("|")[1], repr(text))


class OutNow(unittest.TestCase):
    def test_by_status_when_no_chance_of_playing_is_known(self):
        entries = [("a", "Out", None), ("b", "Doubtful", None), ("c", "Questionable", None), ("d", None, None),
                   ("e", "IR", None), ("f", "NA", None), ("g", "DNR", None), ("h", "COV", None),
                   ("i", "Suspended", None), ("j", "NFI", None), (None, "Out", None)]
        self.assertEqual(AV.out_now(entries), {"a", "b", "e", "f", "g", "h", "i", "j"})

    def test_by_chance_of_playing_when_it_is_known(self):
        # Questionable after no practice plays 45% of the time (2020-25): expected out.
        entries = [("a", "Questionable", 0.451), ("b", "Questionable", 0.6), ("c", None, 0.727), ("d", "Out", 0.0),
                   ("e", "Doubtful", 0.004)]
        self.assertEqual(AV.out_now(entries), {"a", "d", "e"})
        self.assertTrue(AV.likely_out(p_play=0.49))
        self.assertFalse(AV.likely_out(p_play=0.5))
        self.assertTrue(AV.likely_out("Doubtful"))
        self.assertFalse(AV.likely_out("Doubtful", p_play=0.6))  # not ruled out: the chance decides
        self.assertFalse(AV.likely_out())

    def test_a_ruled_out_status_beats_whatever_chance_came_with_it(self):
        """A caller still on the old chance-of-playing table gives NA, DNR, COV and NFI 0.6 (the
        unknown listing's default). They are out for their teammates all the same, so rule 3
        doesn't depend on the order the callers are switched in."""
        for s in ("NA", "DNR", "COV", "NFI", "Suspended", "Out", "IR", "IR (off report)"):
            self.assertTrue(AV.likely_out(s, p_play=0.6), s)
            self.assertEqual(AV.out_now([("x", s, 0.6)]), {"x"}, s)
        self.assertEqual(AV.out_now([("x", "Questionable", 0.6), ("y", None, 0.95), ("z", "Day-to-day", 0.6)]), set())

    def test_traded_or_released_teammates_count_as_out(self):
        self.assertEqual(AV.out_now([("a", None, None)], gone={"t", None}), {"t"})
        self.assertEqual(AV.out_now([], gone=["t"]), {"t"})
        self.assertEqual(AV.out_now([]), set())


class Convention(unittest.TestCase):
    """Review, 30 Nov: the map's calls were written `status.expected_out(status)`, which raises
    AttributeError or UnboundLocalError in the dozen functions whose local is called `status`."""

    def test_the_alias_is_bound_nowhere_in_scripts(self):
        self.assertEqual(bindings("AV", "status"), [])

    def test_the_binding_scan_sees_every_kind_of_binding(self):
        cases = {"def f(AV): pass": 1, "AV = 1": 1, "for AV in []: pass": 1, "import stats as AV": 1,
                 "from x import AV": 1, "def AV(): pass": 1, "f = lambda AV: 1": 1, "[1 for AV in []]": 1,
                 "try:\n    pass\nexcept Exception as AV:\n    pass": 1, "with open(f) as AV: pass": 1,
                 "import status as AV\nAV.norm(None)": 0, "import status\nx = status.AV if 0 else 1": 0}
        for src, n in cases.items():
            with tempfile.TemporaryDirectory() as d:
                (Path(d) / "m.py").write_text(src + "\n")
                self.assertEqual(len(bindings("AV", "status", Path(d))), n, src)

    def test_the_alias_works_beside_a_local_called_status(self):
        status = "Doubtful"                               # as in def_components.ol_out, returns.absence
        self.assertTrue(AV.expected_out(status))
        self.assertEqual((lambda status: AV.known_p_play(status))("NA"), 0.0)   # as in features.PlayProbability.p

    def test_the_migration_map_calls_the_table_by_its_alias(self):
        check_migration_map(self, AV, "status", "AV", at_least=30)

    def test_module_refs_reads_only_the_bare_name(self):
        text = 'status.expected_out(status) self.status.get(k) sp.get("status") my_status.x AV.norm(s) scripts/status.py'
        self.assertEqual(module_refs(text, "status"), ["expected_out", "py"])
        self.assertEqual(module_refs(text, "AV"), ["norm"])



class InDoubt(unittest.TestCase):
    """status.in_doubt: the one "in doubt" rule (coverage audit P2, 4 Dec 2026)."""

    def test_the_rule(self):
        cases = [
            ((None, 0.92), True),            # unlisted, learned chance under 95%: Okonkwo
            ((None, 0.95), False),           # at the bar: healthy
            ((None, 1.0), False),
            (("Questionable", 0.97), True),  # any listing with a chance above 0
            (("Doubtful", 0.02), True),      # in doubt (the planner's _available still benches him)
            (("Whatever", 0.99), True),      # a listing nobody has named counts as in doubt (rule 5)
            (("Out", 0.0), False),           # ruled out: out, not in doubt
            (("IR", None), False),
            (("NA", 0.6), False),            # a status that rules him out wins over a stale chance
            ((None, 0.0), False),
            (("Questionable", None), True),  # no chance: by the listing
            (("Doubtful", None), True),
            ((None, None), False),
            (("Note", 1.0), False),          # a report note is not a listing
        ]
        for (st, pp), want in cases:
            with self.subTest(status=st, p_play=pp):
                self.assertIs(AV.in_doubt(st, pp), want)

    def test_hurt_in_his_last_game_overrides_a_left_over_out(self):
        self.assertTrue(AV.in_doubt("Out", 0.46, hurt=True))
        self.assertFalse(AV.in_doubt("Out", 0.0, hurt=True))


if __name__ == "__main__":
    unittest.main()
