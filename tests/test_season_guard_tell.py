"""The season guard's tell path (owner, 25 Dec 2026, "Watch and tell"): the scorecard block (grade_ledger), the
Wrap's Scorecard notes (wrap.guard_notes / with_guard / for_roster) and the owner-only page warning
(season_guard.owner_warnings, called from build_board.py after the other teams' snapshot). A fire only tells.
Every case runs with no state, a path and no fire, a fire, and a malformed state. Standard library only."""
from __future__ import annotations

import copy
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import grade_ledger as G  # noqa: E402
import season_guard as SG  # noqa: E402
import wrap  # noqa: E402

RULE = {"kind": "monitor", "min_weeks": 6, "z": "protocol.SEASON_BLOCK_Z", "rows": "all"}
SEASON = 2027


def entry(seasons=None):
    return {"id": "rb_share_split", "label": "RB share rule", "pos": "RB", "adopted": "2026-12-25",
            "remembers": {"season": 2025, "pair": "A->B", "z": -2.10}, "rule": dict(RULE),
            "seasons": seasons or {}}


def season(last_week, fire_week=None, fire_z=-2.3, z=-0.6):
    path = [{"week": w, "rows": 30 * w, "points": -0.4 * w, "z": z} for w in range(1, last_week + 1)]
    if fire_week:
        path[fire_week - 1]["z"] = fire_z
    return {"state": "flag" if fire_week else "watch", "flag_after_week": fire_week, "weeks_graded": last_week,
            "path": path, "told": {"page": None, "wrap": None, "scorecard": None}, "owner": None}


STATES = {
    "none": {"version": 1, "changes": [entry()]},
    "path": {"version": 1, "changes": [entry({str(SEASON): season(9)})]},
    "fire": {"version": 1, "changes": [entry({str(SEASON): season(8, fire_week=8)})]},
}
MALFORMED = "{not json"


class Files(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.entries = self.write("entries.json", STATES["none"])

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, doc):
        p = self.dir / name
        p.write_text(doc if isinstance(doc, str) else json.dumps(doc))
        return p

    def state(self, kind):
        return self.write(f"state_{kind}.json", MALFORMED if kind == "malformed" else STATES[kind])

    def merged(self, kind):
        return SG.load_merged(self.state(kind), entries=self.entries)


def check_words(tc, text):
    tc.assertIsInstance(text, str)
    tc.assertLessEqual(len(text), 140, text)
    tc.assertLessEqual(len([s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s]), 2, text)
    low = text.lower()
    for bad in ("slot", "if he plays", "if active", "sleeper"):
        tc.assertNotIn(bad, low, text)


# ------------------------------------------------------------------ the state file and the merge
class Merge(Files):
    def test_state_path_env_then_cache_then_entries(self):
        self.assertEqual(SG.state_path({"SEASON_GUARD_STATE": "/x/y.json"}), Path("/x/y.json"))
        cache = self.write("cache.json", STATES["fire"])
        with mock.patch.object(SG, "CACHE_STATE", cache):
            self.assertEqual(SG.state_path({}), cache)
        with mock.patch.object(SG, "CACHE_STATE", self.dir / "absent.json"):
            self.assertEqual(SG.state_path({}), SG.DEFAULT)

    def test_entries_take_their_seasons_from_the_state(self):
        doc, warns = self.merged("fire")
        self.assertEqual(warns, [])
        self.assertTrue(SG.fired(doc["changes"][0], SEASON))
        self.assertEqual(doc["changes"][0]["label"], "RB share rule")

    def test_entries_alone_have_no_season(self):
        doc, warns = SG.load_merged(self.entries, entries=self.entries)
        self.assertEqual(warns, [])
        self.assertIsNone(SG.latest(doc["changes"][0], SEASON))
        doc2, _ = SG.load_merged(None, entries=self.entries)
        self.assertEqual(doc, doc2)

    def test_malformed_or_missing_state_is_not_evaluated_never_a_fire(self):
        for p in (self.state("malformed"), self.dir / "missing.json", self.write("list.json", [1, 2])):
            doc, warns = SG.load_merged(p, entries=self.entries)
            self.assertEqual(doc["state"], SG.NOT_EVALUATED)
            self.assertEqual(len(warns), 1)
            self.assertTrue(warns[0].startswith("Season guard not evaluated ("), warns[0])
            self.assertFalse(any(SG.fired(e, SEASON) for e in doc["changes"]))

    def test_a_malformed_season_in_the_state_marks_that_entry_only(self):
        bad = copy.deepcopy(STATES["fire"])
        bad["changes"][0]["seasons"][str(SEASON)]["flag_after_week"] = 99     # not in its path
        doc, warns = SG.load_merged(self.write("bad.json", bad), entries=self.entries)
        self.assertEqual(doc["changes"][0]["state"], SG.NOT_EVALUATED)
        self.assertEqual(len(warns), 1)
        self.assertFalse(SG.fired(doc["changes"][0], SEASON))
        self.assertIsNone(SG.page_line(doc["changes"][0], SEASON))

    def test_as_of_hides_a_later_fire_and_cuts_the_path(self):
        e = STATES["fire"]["changes"][0]
        early = SG.as_of(e, SEASON, 7)
        self.assertFalse(SG.fired(early, SEASON))
        self.assertEqual(SG.latest(early, SEASON)["week"], 7)
        self.assertTrue(SG.fired(SG.as_of(e, SEASON, 8), SEASON))
        self.assertIs(SG.as_of(e, SEASON, None), e)
        self.assertTrue(SG.fired(e, SEASON))                    # pure


# ------------------------------------------------------------------ the owner's page warning
class PageWarning(Files):
    def test_exactly_one_line_on_a_fire_and_none_without(self):
        with mock.patch.object(SG, "DEFAULT", self.entries):
            self.assertEqual(SG.owner_warnings(SEASON, self.entries), [])
            self.assertEqual(SG.owner_warnings(SEASON, self.state("none")), [])
            self.assertEqual(SG.owner_warnings(SEASON, self.state("path")), [])
            fire = SG.owner_warnings(SEASON, self.state("fire"))
            self.assertEqual(fire, ["RB share rule has missed by more this season (z -2.3 after Week 8): see the Wrap."])
            check_words(self, fire[0])
            self.assertEqual(SG.owner_warnings(SEASON + 1, self.state("fire")), [])   # another season: nothing

    def test_malformed_or_missing_state_no_line_only_a_build_log_note(self):
        import contextlib
        import io
        for p in (self.state("malformed"), self.dir / "missing.json"):
            buf = io.StringIO()
            with mock.patch.object(SG, "DEFAULT", self.entries), contextlib.redirect_stdout(buf):
                out = SG.owner_warnings(SEASON, p)
            self.assertEqual(out, [])                                     # never a page line, never a fire
            self.assertIn("season guard (build log only): Season guard not evaluated (", buf.getvalue())

    def test_the_line_goes_after_the_other_teams_snapshot(self):
        """build_board.py: base_warnings (handed to every other team) is snapshotted BEFORE the guard's line."""
        src = (ROOT / "scripts" / "build_board.py").read_text()
        snap = src.index("base_warnings = list(inputs.warnings)")
        call = src.index("season_guard.owner_warnings(")
        others = src.index("LB.build_others(")
        self.assertLess(snap, call)
        self.assertLess(call, others)
        self.assertIn("base_warnings, others", src[others:others + 200])
        self.assertNotIn("base_warnings", src[snap + 40:call])              # not re-taken in between
        self.assertEqual(src.count("season_guard.owner_warnings("), 1)
        self.assertNotIn("season_guard", (ROOT / "scripts" / "league_boards.py").read_text())
        # Board parity row 13 (30 Dec 2026): lines raised while building the shared Ctx join base_warnings, counted
        # from AFTER the guard's line, so the guard never reaches another team.
        mark = src.index("n_ctx = len(inputs.warnings)")
        self.assertLess(call, mark)
        self.assertLess(mark, src.index("ctx = Ctx(inputs)", mark))
        self.assertIn("base_warnings.extend(w for w in inputs.warnings[n_ctx:]", src[mark:others])
        guard = src[call - 300:call + 300]
        self.assertNotIn("inputs.warnings.append", guard)                 # a failure is a build-log note only
        self.assertIn("season guard (build log only)", guard)

    def test_other_teams_inputs_never_hold_it(self):
        import league_boards as LB
        with mock.patch.object(SG, "DEFAULT", self.entries):
            owner = ["Next Gen Stats: late."]
            base = list(owner)                                  # the order build_board.py keeps
            owner.extend(SG.owner_warnings(SEASON, self.state("fire")))
        self.assertEqual(len(owner), 2)
        self.assertEqual(base, ["Next Gen Stats: late."])
        # team_inputs copies base_warnings and nothing else into each other team's warnings
        src = Path(LB.__file__).read_text()
        self.assertIn("warnings=list(base_warnings)", src)
        self.assertNotIn("inp.warnings", src)
        # Board parity row 13: the only other lines a team gets are those the shared Ctx's inputs are told during
        # that team's own build (a fresh list for it), never the owner's list with the guard's line in it.
        swap = src.index("shared_in.warnings = []")
        self.assertLess(swap, src.index("board = build(team_inputs(", swap))
        self.assertIn("shared_in.warnings = saved", src[swap:swap + 600])


# ------------------------------------------------------------------ the Wrap's Scorecard notes
def a_wrap(warnings=None):
    sc = {"overall": {"n": 10}, "weeks_graded": 8}
    if warnings is not None:
        sc["warnings"] = warnings
    return {"season": SEASON, "week": 8, "scorecard": sc, "players": [],
            "by_roster": {"3": {"lineup": None, "players": [], "scenarios": []}}}


class WrapNotes(Files):
    def notes(self, kind, week=None):
        doc, _ = self.merged(kind)
        return wrap.guard_notes(doc, SEASON, week)

    def test_shape_and_words_in_every_state(self):
        for kind in ("none", "path", "fire", "malformed"):
            for n in self.notes(kind):
                self.assertEqual(set(n), {"message", "revisit", "guard"})
                check_words(self, n["message"])
                check_words(self, n["revisit"])

    def test_no_state_no_note(self):
        self.assertEqual(self.notes("none"), [])

    def test_watching_is_no_warning(self):
        # a calm watch adds nothing to the page's warning list (fix round: it read as an orange warning)
        self.assertEqual(self.notes("path"), [])
        doc, _ = self.merged("path")
        self.assertEqual(wrap.with_guard(a_wrap([]), SEASON, 9, doc)["scorecard"]["warnings"], [])
        (n,) = self.notes("fire")
        self.assertEqual(n["guard"], "rb_share_split")

    def test_a_fire_asks(self):
        (n,) = self.notes("fire")
        self.assertEqual(n["message"],
                         "RB share rule: season so far z -2.3 after Week 8, worse than without it. Switch it off?")
        self.assertEqual(n["revisit"], "Nothing switches by itself: your word, then a normal switch PR, turns it off.")

    def test_the_wraps_week_bounds_what_it_shows(self):
        self.assertEqual(self.notes("fire", week=7), [])                 # not fired yet as of Week 7: no note

    def test_malformed(self):
        self.assertEqual(self.notes("malformed"), [])                     # a broken state file: no Wrap line
        import contextlib
        import io
        buf = io.StringIO()
        with mock.patch.object(SG, "state_path", return_value=self.state("malformed")), \
                mock.patch.object(SG, "DEFAULT", self.entries), contextlib.redirect_stdout(buf):
            w = wrap.with_guard(a_wrap([]), SEASON, 8)
        self.assertEqual(w["scorecard"]["warnings"], [])
        self.assertIn("season guard (build log only)", buf.getvalue())
        bad = copy.deepcopy(STATES["fire"])
        bad["changes"][0]["rule"]["kind"] = "auto_off"
        doc, _ = SG.load_merged(self.write("bad.json", bad), entries=self.write("e2.json", bad))
        (n,) = wrap.guard_notes(doc, SEASON, None)
        self.assertEqual(n["message"], "RB share rule: not evaluated this week.")
        self.assertNotIn("Switch it off?", n["message"] + n["revisit"])

    def test_with_guard_appends_keeps_and_never_doubles(self):
        doc, _ = self.merged("fire")
        w0 = a_wrap([{"message": "RB bias +1.2 ± 0.5.", "revisit": "Recheck after Week 9."}])
        before = copy.deepcopy(w0)
        w1 = wrap.with_guard(w0, SEASON, 8, doc)
        w2 = wrap.with_guard(w1, SEASON, 8, doc)
        self.assertEqual(w0, before)                                       # the input (the cache's copy) untouched
        self.assertEqual(len(w1["scorecard"]["warnings"]), 2)
        self.assertEqual(w1["scorecard"]["warnings"], w2["scorecard"]["warnings"])
        self.assertEqual(w1["scorecard"]["warnings"][0]["message"], "RB bias +1.2 ± 0.5.")
        self.assertNotIn("warnings", a_wrap()["scorecard"])
        self.assertEqual(len(wrap.with_guard(a_wrap(), SEASON, 8, doc)["scorecard"]["warnings"]), 1)   # created

    def test_no_scorecard_no_change(self):
        doc, _ = self.merged("fire")
        for w in (None, {"season": SEASON, "scorecard": None}, {"season": SEASON}):
            self.assertEqual(wrap.with_guard(w, SEASON, 8, doc), w)

    def test_a_failure_is_soft(self):
        with mock.patch.object(wrap, "guard_notes", side_effect=RuntimeError("x")):
            w = wrap.with_guard(a_wrap([]), SEASON, 8, {"changes": []})
        (n,) = w["scorecard"]["warnings"]
        self.assertEqual(n["message"], "Season guard not evaluated (RuntimeError).")

    def test_cached_wrap_shows_a_later_fire_once_and_the_cache_stays_clean(self):
        f = SimpleNamespace(cache_dir=self.dir)
        cache = self.dir / f"wrap_{SEASON}_08.json"
        cache.write_text(json.dumps(a_wrap([])))
        raw = cache.read_text()
        with mock.patch.object(SG, "DEFAULT", self.entries):
            with mock.patch.dict("os.environ", {"SEASON_GUARD_STATE": str(self.state("path"))}):
                w = wrap.build(None, f, "L", 11, {}, {}, SEASON, 8, any_age=True)
                self.assertEqual(w["scorecard"]["warnings"], [])            # a calm watch: no note
            with mock.patch.dict("os.environ", {"SEASON_GUARD_STATE": str(self.state("fire"))}):
                w = wrap.build(None, f, "L", 11, {}, {}, SEASON, 8, any_age=True)
                w = wrap.build(None, f, "L", 11, {}, {}, SEASON, 8, any_age=True)
        self.assertEqual(len(w["scorecard"]["warnings"]), 1)
        self.assertIn("Switch it off?", w["scorecard"]["warnings"][0]["message"])
        self.assertEqual(cache.read_text(), raw)                            # never into the cache

    def test_for_roster_owner_keeps_others_drop(self):
        doc, _ = self.merged("fire")
        w = wrap.with_guard(a_wrap([{"message": "RB bias +1.2 ± 0.5.", "revisit": "Recheck."}]), SEASON, 8, doc)
        mine = wrap.for_roster(w, 11, 11)
        theirs = wrap.for_roster(w, 3, 11)
        unknown = wrap.for_roster(w, 7, 11)
        self.assertEqual(len(mine["scorecard"]["warnings"]), 2)
        for other in (theirs, unknown):
            self.assertEqual(other["scorecard"]["warnings"], [{"message": "RB bias +1.2 ± 0.5.", "revisit": "Recheck."}])
            self.assertNotIn("Switch it off?", json.dumps(other))
        self.assertEqual(len(w["scorecard"]["warnings"]), 2)                # the league's wrap untouched
        self.assertIsNone(wrap.for_roster({"season": SEASON, "scorecard": None}, 3, 11)["scorecard"])


# ------------------------------------------------------------------ the scorecard block (grade_ledger)
def res(extra=None):
    r = {"grade": G.grade([]), "season": SEASON, "built_at": "x", "ledger_source": "x", "evidence": [], "jumps": [],
         "rows": [], "sleeper_note": "", "pending": [], "decisions": {}, "findings": []}
    r.update(extra or {})
    return r


class Scorecard(Files):
    def lines(self, kind):
        doc, _ = self.merged(kind)
        return G.season_guard_lines(doc, SEASON)

    def test_lines_in_every_state(self):
        self.assertEqual(self.lines("none"), ["RB share rule: no graded week of 2027 yet; watching."])
        self.assertEqual(self.lines("path"), ["RB share rule: season so far z -0.6 after Week 9; watching."])
        fire = self.lines("fire")
        self.assertEqual(fire[0], "RB share rule: season so far z -2.3 after Week 8, worse than without it. "
                                  "Switch it off?")
        self.assertEqual(fire[1], "RB share rule: flagged after Week 8: z -2.3, 240 rows, -3.2 points season to "
                                  "date (negative = more miss with it).")
        (bad,) = self.lines("malformed")
        self.assertTrue(bad.startswith("Not evaluated (state_malformed.json is unreadable: JSONDecodeError)"), bad)

    def test_owners_word_is_shown(self):
        st = copy.deepcopy(STATES["fire"])
        st["changes"][0]["seasons"][str(SEASON)]["owner"] = {"word": "off", "at": "2027-11-02T08:00:00Z"}
        doc, w = SG.load_merged(self.write("w.json", st), entries=self.entries)
        self.assertEqual(w, [])
        self.assertIn('owner\'s word "off"', G.season_guard_lines(doc, SEASON)[-1])
        st["changes"][0]["seasons"][str(SEASON)]["owner"] = {"word": "switch it off", "at": "x"}
        doc, w = SG.load_merged(self.write("w2.json", st), entries=self.entries)
        self.assertEqual(len(w), 1)                                       # only off / keep are answers

    def test_block_and_the_rest_unchanged(self):
        plain = G.markdown(res())
        self.assertNotIn("Season guard", plain)
        for kind in ("none", "path", "fire", "malformed"):
            with mock.patch.object(SG, "DEFAULT", self.entries):
                blk = G.season_guard_block(str(self.state(kind)), SEASON)
            md = G.markdown(res({"season_guard": blk}))
            self.assertIn("### Season guard", md)
            for line in blk["lines"]:
                self.assertIn(f"- {line}", md)
            start = md.index("### Season guard")
            end = md.index("## Players")
            self.assertEqual(md[:start] + md[end:], plain)               # nothing else in the scorecard moved

    def test_block_soft(self):
        with mock.patch.object(G, "season_guard_lines", side_effect=RuntimeError("x")):
            b = G.season_guard_block(None, SEASON)
        self.assertEqual(b["lines"], ["Not evaluated (RuntimeError)."])
        self.assertEqual(G.season_guard_lines(None, SEASON), ["Not evaluated: no guarded change was read."])



# ------------------------------------------------------------------ CI's take and the owner's answer
class Take(Files):
    def run_take(self, src, dst):
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = SG.main(["take", str(src)] if src is not None else ["take"]) if dst is None else None
        return rc, buf.getvalue()

    def test_a_valid_state_is_copied(self):
        dst = self.dir / "cache" / "season_guard.json"
        ok, notes = SG.take(self.state("path"), dst)
        self.assertTrue(ok, notes)
        self.assertEqual(json.loads(dst.read_text()), STATES["path"])
        self.assertEqual(SG.load(dst)[1], [])

    def test_missing_truncated_or_wrong_shape_is_no_copy_a_note_and_exit_0(self):
        import contextlib
        import io
        legacy = {"version": 1, "season": SEASON, "changes": {"rb_share_split": {"state": "off",
                                                                                  "_".join(("off_after", "week")): 7}}}
        good = json.dumps(STATES["path"])
        for name, body in (("missing", None), ("truncated", good[: len(good) // 2]), ("legacy", json.dumps(legacy)),
                           ("list", "[1, 2]"), ("bad_entry", json.dumps({"version": 1, "changes": [{"id": "x"}]}))):
            dst = self.dir / f"dst_{name}.json"
            src = self.dir / f"src_{name}.json"
            if body is not None:
                src.write_text(body)
            ok, notes = SG.take(src, dst)
            self.assertFalse(ok, name)
            self.assertFalse(dst.exists(), name)
            self.assertTrue(notes and notes[0].startswith("season guard:"), (name, notes))
            buf = io.StringIO()
            with mock.patch.object(SG, "CACHE_STATE", dst), contextlib.redirect_stdout(buf):
                self.assertEqual(SG.main(["take", str(src)]), 0)
            self.assertFalse(dst.exists(), name)
            self.assertIn("season guard:", buf.getvalue())

    def test_a_flag_once_read_is_kept_for_the_season(self):
        dst = self.dir / "season_guard.json"
        self.assertTrue(SG.take(self.state("fire"), dst)[0])
        # an unreadable branch file, a missing one: the cache keeps its flag untouched
        for src in (self.write("broken.json", MALFORMED), self.dir / "gone.json"):
            ok, notes = SG.take(src, dst)
            self.assertFalse(ok)
            self.assertTrue(any("kept as it was" in n for n in notes), notes)
            self.assertTrue(SG.fired(SG.load(dst)[0]["changes"][0], SEASON))
        # the same season without the flag (a later week, the rows level again): the flag is merged in
        later = copy.deepcopy(STATES["fire"])
        later["changes"][0]["seasons"][str(SEASON)] = season(10)
        ok, notes = SG.take(self.write("later.json", later), dst)
        self.assertTrue(ok)
        self.assertTrue(any("kept the flag" in n for n in notes), notes)
        doc, warns = SG.load_merged(dst, entries=self.entries)
        self.assertEqual(warns, [])
        e = doc["changes"][0]
        self.assertTrue(SG.fired(e, SEASON))
        self.assertEqual(e["seasons"][str(SEASON)]["flag_after_week"], 8)
        self.assertEqual(SG.latest(e, SEASON)["week"], 10)                     # the newer path is kept
        self.assertEqual(SG._fire_row(e, SEASON)["z"], -2.3)                  # the row it fired on
        # a new season in the new file starts on watch; last season's flag stays with last season
        nxt = copy.deepcopy(later)
        nxt["changes"][0]["seasons"] = {str(SEASON + 1): season(3)}
        self.assertTrue(SG.take(self.write("next.json", nxt), dst)[0])
        e = SG.load(dst)[0]["changes"][0]
        self.assertTrue(SG.fired(e, SEASON))
        self.assertFalse(SG.fired(e, SEASON + 1))

    def test_update_keeps_a_flag_and_a_kept_flag_must_be_a_fire(self):
        e = entry()
        worse = [(w, f"g{w}{k}", 10.0 + (1 if k % 2 else -1) * 0.2 * k, 13.0 + 0.1 * k, 10.0)
                 for w in range(1, 9) for k in range(8)]
        e1 = SG.update(e, SEASON, worse)
        self.assertTrue(SG.fired(e1, SEASON))
        f = e1["seasons"][str(SEASON)]["flag_after_week"]
        level = [(w, c, off, off, y) for (w, c, off, on, y) in worse]
        e2 = SG.update(e1, SEASON, level)
        st = e2["seasons"][str(SEASON)]
        self.assertEqual((st["state"], st["flag_after_week"]), ("flag", f))
        self.assertEqual(SG._entry_problem(e2), None)
        bad = copy.deepcopy(e2)
        bad["seasons"][str(SEASON)]["flag_row"]["z"] = 0.5                    # a kept flag that was never a fire
        self.assertIsNotNone(SG._entry_problem(bad))
        self.assertFalse(SG.fired(SG.update(e1, SEASON + 1, level), SEASON + 1))


class Answer(Files):
    def setUp(self):
        super().setUp()
        self.data = self.write("season_guard.json", json.loads((ROOT / "data" / "season_guard.json").read_text()))

    def cli(self, *args):
        import contextlib
        import io
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(SG, "DEFAULT", self.data), contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(err):
            rc = SG.main(["answer", *args])
        return rc, out.getvalue() + err.getvalue()

    def test_writes_the_word_and_a_utc_time_and_nothing_else(self):
        others = {p: p.read_bytes() for p in (ROOT / "data" / "blend_switch.json", ROOT / "data" / "season_guard.json",
                                              ROOT / "scripts" / "model.py")}
        rc, out = self.cli("rb_share_split", "2027", "off")
        self.assertEqual(rc, 0, out)
        self.assertIn("no switch changed", out)
        a = json.loads(self.data.read_text())["changes"][0]["answers"]["2027"]
        self.assertEqual(a["word"], "off")
        self.assertRegex(a["at"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertEqual(SG.load(self.data)[1], [])
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), ["entries.json", "season_guard.json"])  # atomic
        for p, b in others.items():
            self.assertEqual(p.read_bytes(), b, p)                         # no switch, no model, no tracked file
        self.assertEqual(self.cli("rb_share_split", "2027", "keep")[0], 0)  # a later word replaces it
        self.assertEqual(json.loads(self.data.read_text())["changes"][0]["answers"]["2027"]["word"], "keep")

    def test_refuses_and_leaves_the_file_unchanged(self):
        before = self.data.read_bytes()
        for args in (("other", "2027", "off"), ("rb_share_split", "27x", "off"), ("rb_share_split", "2027.5", "off"),
                     ("rb_share_split", "2027", "Off"), ("rb_share_split", "2027", "switch it off"),
                     ("rb_share_split", "2027")):
            rc, out = self.cli(*args)
            self.assertNotEqual(rc, 0, args)
            self.assertEqual(self.data.read_bytes(), before, args)

    def test_the_answer_survives_the_merge_and_stops_the_question(self):
        state = self.state("fire")
        before, _ = SG.load_merged(state, entries=self.data)
        self.assertIn("Switch it off?", SG.wrap_line(before["changes"][0], SEASON))
        SG.answer("rb_share_split", SEASON, "off", path=self.data)
        doc, warns = SG.load_merged(state, entries=self.data)              # the weekly state does not know it
        self.assertEqual(warns, [])
        e = doc["changes"][0]
        self.assertEqual(e["seasons"][str(SEASON)]["owner"]["word"], "off")
        for line in (SG.wrap_line(e, SEASON), SG.page_line(e, SEASON)):
            self.assertNotIn("Switch it off?", line)
            self.assertIn("off on the owner's word", line)
            check_words(self, line)
        (n,) = wrap.guard_notes(doc, SEASON, None)
        self.assertNotIn("Switch it off?", n["message"] + n["revisit"])
        check_words(self, n["revisit"])
        # the switch PR has landed (RB out of the live constant): no longer "pending"
        import model
        self.assertFalse(SG.applied(e))
        self.assertIn("switch PR pending", SG.page_line(e, SEASON))
        with mock.patch.object(model, "SHARE_SPLIT_POS", ("WR", "TE")):
            self.assertTrue(SG.applied(e))
            self.assertIsNone(SG.page_line(e, SEASON))
            line = SG.wrap_line(e, SEASON)
            self.assertIn("switched off on the owner's word", line)
            self.assertNotIn("pending", line)
            check_words(self, line)
            (n,) = wrap.guard_notes(doc, SEASON, None)
            self.assertNotIn("pending", n["message"] + n["revisit"])
            self.assertNotIn("turns it off", n["revisit"])
            check_words(self, n["revisit"])
        SG.answer("rb_share_split", SEASON, "keep", path=self.data)
        doc, _ = SG.load_merged(state, entries=self.data)
        e = doc["changes"][0]
        self.assertIsNone(SG.page_line(e, SEASON))
        line = SG.wrap_line(e, SEASON)
        self.assertIn("kept on the owner's word", line)
        self.assertNotIn("Switch it off?", line)
        check_words(self, line)

if __name__ == "__main__":
    unittest.main()


# ------------------------------------------------------------------ the three new entries' words (25 Dec 2026)
class NewKindsTell(unittest.TestCase):
    def live(self):
        doc, warns = SG.load(SG.DEFAULT)
        self.assertEqual(warns, [])
        return {e["id"]: e for e in doc["changes"]}

    def case_rows(self, n, played=1):
        import stats as ST
        return [{"week": 2 + i, "cluster": ST.game_cluster(SEASON, 2 + i, "AA", f"B{i}"), "off": 0.0,
                 "on": 0.42 + 0.02 * (i % 3 - 1), "actual": 1.0 if i < played else 0.0} for i in range(n)]

    def test_case_form_words_say_cases_and_fit(self):
        e = self.live()["qb_hurt_this_week"]
        e = SG.update(e, SEASON, self.case_rows(17))
        with mock.patch.object(SG, "applied", lambda _e: False):     # as once task 3 serves QB
            self.assertTrue(SG.fired(e, SEASON))
            page, wl = SG.page_line(e, SEASON), SG.wrap_line(e, SEASON)
            for t in (page, wl):
                check_words(self, t)
                self.assertNotIn("Week", t)                 # cases, not weeks
                self.assertIn("cases", t)
            self.assertIn("1 of 17 played, said 42%", wl)
            quiet = SG.update(self.live()["qb_hurt_this_week"], SEASON, self.case_rows(3, played=2))
            check_words(self, SG.wrap_line(quiet, SEASON))
            self.assertIn("2 of 3 played", SG.wrap_line(quiet, SEASON))
            self.assertIsNone(SG.page_line(quiet, SEASON))
        tal = SG.update(dict(self.live()["qb_hurt_this_week"], rule={"kind": "tally"}), SEASON, self.case_rows(17))
        with mock.patch.object(SG, "applied", lambda _e: False):
            self.assertEqual(SG.wrap_line(tal, SEASON), "QB hurt-game chance: 1 of 17 played, said 42%.")
            self.assertIsNone(SG.page_line(tal, SEASON))

    def test_position_already_off_reads_switched_off_and_no_page_line(self):
        e = SG.update(self.live()["qb_hurt_this_week"], SEASON, self.case_rows(17))
        with mock.patch.object(SG, "applied", lambda _e: True):
            self.assertEqual(SG.wrap_line(e, SEASON), "QB hurt-game chance: switched off; not watched.")
            self.assertIsNone(SG.page_line(e, SEASON))

    def test_points_kinds_words_fit(self):
        for gid in ("qb_own_model", "mate_in_doubt_mix"):
            e = dict(self.live()[gid], seasons={str(SEASON): season(9, fire_week=7)})
            with mock.patch.object(SG, "applied", lambda _e: False):
                for t in (SG.page_line(e, SEASON), SG.wrap_line(e, SEASON)):
                    check_words(self, t)
                    self.assertIn("Week", t)

    def test_public_board_never_carries_the_qb_benchmark(self):
        import display
        import ledger as L
        p = {"id": "q1", "name": "A B", "pos": "QB", "team": "AA", "opp": "BB", "kickoff_utc": "2027-09-12T17:00:00Z",
             "exp_pts": 18.0, "healthy_pts": 18.0, "p_play": 1.0, "own_pts": 18.0, "p_basis": "hurt",
             "matrix": {"factors": [], "intercept": 1.0, "base": 1.0, "bench": 16.4}}
        pub = json.dumps(display.public_board({"season": SEASON, "week": 1, "players": [p]}))
        self.assertNotIn("bench", pub)
        self.assertNotIn("16.4", pub)
        with tempfile.TemporaryDirectory() as d:
            rec = L.update({"season": SEASON, "week": 1, "players": [p], "generated_at": "2027-09-10T00:00:00Z"},
                           Path(d), now=__import__("datetime").datetime(2027, 9, 10, tzinfo=__import__("datetime").timezone.utc))
        e = rec["players"]["q1"]
        self.assertEqual((e["bench_pts"], e["p_basis"]), (16.4, "hurt"))   # the private ledger keeps both
        self.assertIn("bench_pts", L.FIRST_KEYS)

    def test_grade_row_carries_the_guard_fields(self):
        import datetime as dt
        e = {"exp_pts": 10.0, "healthy_pts": 10.0, "pos": "WR", "team": "AA", "opp": "BB", "p_play": 1.0,
             "kickoff_utc": "2026-10-04T17:00:00Z", "published_at": "2026-10-04T10:00:00Z", "bench_pts": 9.0,
             "p_basis": "hurt", "matrix": {"factors": [{"factor": "mate_doubt", "points": 1.25},
                                                       {"factor": "x", "points": 3.0}]}}
        now = dt.datetime(2026, 10, 10, tzinfo=dt.timezone.utc)
        kind, row = G.entry_row(2026, 5, "p", e, {"p": {"rec": 3, "off_snp": 30}}, {"rec": 1.0}, now)
        self.assertEqual(kind, "row")
        self.assertEqual((row["mate_doubt"], row["bench_pts"], row["p_basis"]), (1.25, 9.0, "hurt"))
        self.assertIsNone(G._mate_doubt({"matrix": None}))
        self.assertEqual(G._mate_doubt({"matrix": {"factors": []}}), 0.0)
        merged = G.ledger_guard_rows([{"week": 5, "id": "p", "src": "own"}],
                                     [{"week": 5, "id": "p", "src": "wide"}, {"week": 5, "id": "q", "src": "wide"}])
        self.assertEqual([r["src"] for r in merged], ["own", "wide"])


class CaseFormTooFew(unittest.TestCase):
    def test_too_few_cases_says_cases(self):
        e = {"id": "h", "label": "QB hurt-game chance", "pos": "QB", "rule": {"kind": "monitor_cases", "min_cases": 6},
             "switch": {"kind": "hurt_served_week_pos", "remove": ["QB"]},
             "seasons": {str(SEASON): {"state": "watch", "flag_after_week": None, "weeks_graded": 1,
                                        "path": [{"week": 3, "rows": 1, "points": -0.2, "z": None, "played": 0,
                                                  "said": 0.4}]}}}
        with mock.patch.object(SG, "applied", lambda _e: False):
            t = SG.wrap_line(e, SEASON)
        self.assertEqual(t, "QB hurt-game chance: 0 of 1 played, said 40%; too few cases for a read; watching.")
