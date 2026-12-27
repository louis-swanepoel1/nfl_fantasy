"""The derived rule-3 cut behind its switch (scripts/derived_out_now.py; reports/research_out_now.md, Wiring).

status.OUT_NOW_P (0.5): a teammate whose role chance of playing is under it is out this week (rule 3). The
derived cut (0.8) sits behind `derived_out_now.ON`, which is empty: every reader gets 0.5, byte-identical to
before the accessor. coming.SURE_OUT (0.005) was not derivable and is not wired. Standard library; runs with
numpy hidden.
"""
from __future__ import annotations

import inspect
import json
import re
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import coming  # noqa: E402
import matrix as M  # noqa: E402
import own_model as OM  # noqa: E402
import status as AV  # noqa: E402
import test_own_model as TOM  # noqa: E402

CHANCES = (0.0, 0.3, 0.499, 0.5, 0.6, 0.79, 0.8, 0.85, 1.0)
FIELDS = ("om_cond_n", "om_mate_out", "om_lead", "om_tsh_c")
FIXTURE = TOM.TeammateAbsence("test_conditional_share_uses_games_without_the_absent_teammate")


def outputs() -> dict:
    """Synthetic team-weeks through every reader of the cut: status.likely_out / out_now, matrix.rows_out_now,
    own_model.add_fields (rule-3 fields), coming.week_absence. JSON-ready."""
    out = {}
    out["likely_out"] = [[st, p, AV.likely_out(st, p)] for st in (None, "Questionable", "Doubtful", "Out")
                         for p in CHANCES + (None,)]
    entries = [(f"p{i}", None, p) for i, p in enumerate(CHANCES)] + [("ir", "IR", 0.9), ("q", "Questionable", None)]
    out["out_now"] = sorted(AV.out_now(entries, gone=("gone",)))
    # matrix rows: one teammate per chance, off the report (with an off-report chance of being back) and on it
    recent = {f"g{i}": {"team": "AAA"} for i in range(2 * len(CHANCES))}
    report = {f"g{i}": ("Questionable", None) for i in range(len(CHANCES), 2 * len(CHANCES))}
    roles = {f"g{i}": CHANCES[i % len(CHANCES)] for i in range(2 * len(CHANCES))}
    pp = types.SimpleNamespace(p_roles=lambda st, pr: 0.9 if st is None else 0.7)
    back = {g: roles[g] for g in recent}
    out["rows_out_now"] = sorted(M.rows_out_now(recent, report, pp, lambda g, t: back[g],
                                                hurt={"g0": 0.65, "g1": 0.85}))
    # own_model: the WR1's role chance across the grid; the rule-3 fields of every row
    om = {}
    for p in CHANCES:
        rows = OM.add_fields(FIXTURE._rows(p), FIXTURE._hist())
        om[f"{p:g}"] = {r["gsis"]: {k: (round(r[k], 9) if isinstance(r.get(k), float) else r.get(k)) for k in FIELDS}
                        for r in rows}
    out["add_fields"] = om
    # coming: a card's later-week chance of being back
    out["week_absence"] = [[v, coming.week_absence({"ros": {"p_back": {"14": v}}}, 14)]
                           for v in (0.0, 0.004, 0.005, 0.006, 0.3, 0.9)]
    return out


def dumps(o) -> str:
    return json.dumps(o, sort_keys=True, separators=(",", ":"))


# Recorded before the accessor was wired (each reader then read status.OUT_NOW_P / coming.SURE_OUT directly).
EXPECTED = (
    '{"add_fields":{"0":{"te":{"om_cond_n":4.0,"om_lead":1.0,"om_mate_out":1.0,"om_tsh_c":0.451160813},"wr1":{"om_c'
    'ond_n":0.0,"om_lead":1.0,"om_mate_out":0.0,"om_tsh_c":0.437130117},"wr2":{"om_cond_n":4.0,"om_lead":1.0,"om_ma'
    'te_out":1.0,"om_tsh_c":0.539046016}},"0.3":{"te":{"om_cond_n":4.0,"om_lead":1.0,"om_mate_out":1.0,"om_tsh_c":0'
    '.416299036},"wr1":{"om_cond_n":0.0,"om_lead":1.0,"om_mate_out":0.0,"om_tsh_c":0.437130117},"wr2":{"om_cond_n":'
    '4.0,"om_lead":1.0,"om_mate_out":1.0,"om_tsh_c":0.522054242}},"0.499":{"te":{"om_cond_n":4.0,"om_lead":1.0,"om_'
    'mate_out":1.0,"om_tsh_c":0.399632722},"wr1":{"om_cond_n":0.0,"om_lead":1.0,"om_mate_out":0.0,"om_tsh_c":0.4371'
    '30117},"wr2":{"om_cond_n":4.0,"om_lead":1.0,"om_mate_out":1.0,"om_tsh_c":0.513931012}},"0.5":{"te":{"om_cond_n'
    '":0.0,"om_lead":1.0,"om_mate_out":0.0,"om_tsh_c":0.310080576},"wr1":{"om_cond_n":0.0,"om_lead":1.0,"om_mate_ou'
    't":0.0,"om_tsh_c":0.437130117},"wr2":{"om_cond_n":0.0,"om_lead":0.0,"om_mate_out":0.0,"om_tsh_c":0.41022236}},'
    '"0.6":{"te":{"om_cond_n":0.0,"om_lead":1.0,"om_mate_out":0.0,"om_tsh_c":0.293653757},"wr1":{"om_cond_n":0.0,"o'
    'm_lead":1.0,"om_mate_out":0.0,"om_tsh_c":0.437130117},"wr2":{"om_cond_n":0.0,"om_lead":0.0,"om_mate_out":0.0,"'
    'om_tsh_c":0.388490434}},"0.79":{"te":{"om_cond_n":0.0,"om_lead":1.0,"om_mate_out":0.0,"om_tsh_c":0.266799254},'
    '"wr1":{"om_cond_n":0.0,"om_lead":1.0,"om_mate_out":0.0,"om_tsh_c":0.437130117},"wr2":{"om_cond_n":0.0,"om_lead'
    '":0.0,"om_mate_out":0.0,"om_tsh_c":0.35296316}},"0.8":{"te":{"om_cond_n":0.0,"om_lead":1.0,"om_mate_out":0.0,"'
    'om_tsh_c":0.265521265},"wr1":{"om_cond_n":0.0,"om_lead":1.0,"om_mate_out":0.0,"om_tsh_c":0.437130117},"wr2":{"'
    'om_cond_n":0.0,"om_lead":0.0,"om_mate_out":0.0,"om_tsh_c":0.351272439}},"0.85":{"te":{"om_cond_n":0.0,"om_lead'
    '":1.0,"om_mate_out":0.0,"om_tsh_c":0.259310672},"wr1":{"om_cond_n":0.0,"om_lead":1.0,"om_mate_out":0.0,"om_tsh'
    '_c":0.437130117},"wr2":{"om_cond_n":0.0,"om_lead":0.0,"om_mate_out":0.0,"om_tsh_c":0.34305611}},"1":{"te":{"om'
    '_cond_n":0.0,"om_lead":1.0,"om_mate_out":0.0,"om_tsh_c":0.242307796},"wr1":{"om_cond_n":0.0,"om_lead":1.0,"om_'
    'mate_out":0.0,"om_tsh_c":0.437130117},"wr2":{"om_cond_n":0.0,"om_lead":0.0,"om_mate_out":0.0,"om_tsh_c":0.3205'
    '62086}}},"likely_out":[[null,0.0,true],[null,0.3,true],[null,0.499,true],[null,0.5,false],[null,0.6,false],[nu'
    'll,0.79,false],[null,0.8,false],[null,0.85,false],[null,1.0,false],[null,null,false],["Questionable",0.0,true]'
    ',["Questionable",0.3,true],["Questionable",0.499,true],["Questionable",0.5,false],["Questionable",0.6,false],['
    '"Questionable",0.79,false],["Questionable",0.8,false],["Questionable",0.85,false],["Questionable",1.0,false],['
    '"Questionable",null,false],["Doubtful",0.0,true],["Doubtful",0.3,true],["Doubtful",0.499,true],["Doubtful",0.5'
    ',false],["Doubtful",0.6,false],["Doubtful",0.79,false],["Doubtful",0.8,false],["Doubtful",0.85,false],["Doubtf'
    'ul",1.0,false],["Doubtful",null,true],["Out",0.0,true],["Out",0.3,true],["Out",0.499,true],["Out",0.5,true],["'
    'Out",0.6,true],["Out",0.79,true],["Out",0.8,true],["Out",0.85,true],["Out",1.0,true],["Out",null,true]],"out_n'
    'ow":["gone","ir","p0","p1","p2"],"rows_out_now":["g2"],"week_absence":[[0.0,"out"],[0.004,"out"],[0.005,"out"]'
    ',[0.006,"Out: 1% back by Week 14"],[0.3,"Out: 30% back by Week 14"],[0.9,null]]}'
)


class SwitchOff(unittest.TestCase):
    def test_accessors_return_todays_values(self):
        import derived_out_now as D
        self.assertEqual(D.ON, frozenset())
        self.assertEqual(AV.out_now_p(), 0.5)
        self.assertEqual(AV.OUT_NOW_P, 0.5)
        self.assertEqual(coming.SURE_OUT, 0.005)
        self.assertFalse(D.named_on("OUT_NOW_P"))
        self.assertEqual(D.value("OUT_NOW_P", 0.5), 0.5)

    def test_off_is_byte_identical_to_before_the_accessor(self):
        self.assertEqual(dumps(outputs()), EXPECTED)

    def test_sure_out_is_not_wired(self):
        """Not derivable (every value in [0, 0.11) selects the same records): no derived value, no accessor."""
        import derived_out_now as D
        self.assertNotIn("SURE_OUT", D.VALUES)
        self.assertFalse(hasattr(coming, "sure_out"))


class SwitchOn(unittest.TestCase):
    def test_on_moves_the_cut_and_a_teammate_between_changes_side(self):
        import derived_out_now as D
        off = outputs()
        with mock.patch.object(D, "ON", frozenset({"OUT_NOW_P"})):
            self.assertEqual(AV.out_now_p(), D.VALUES["OUT_NOW_P"])
            self.assertEqual(D.VALUES["OUT_NOW_P"], 0.8)
            on = outputs()
            self.assertTrue(AV.likely_out(None, 0.6))          # between 0.5 and 0.8: now out
            self.assertFalse(AV.likely_out(None, 0.8))
        self.assertFalse(AV.likely_out(None, 0.6))
        self.assertNotEqual(off["out_now"], on["out_now"])
        self.assertEqual(set(on["out_now"]) - set(off["out_now"]), {"p3", "p4", "p5"})   # 0.5, 0.6, 0.79
        self.assertNotEqual(off["rows_out_now"], on["rows_out_now"])
        # own_model: the WR1 at 0.6 is out on, in off; his mates' rule-3 fields follow
        self.assertEqual(off["add_fields"]["0.6"]["te"]["om_cond_n"], 0.0)
        self.assertEqual(on["add_fields"]["0.6"]["te"]["om_cond_n"], 4.0)
        self.assertEqual((off["add_fields"]["0.6"]["te"]["om_mate_out"], on["add_fields"]["0.6"]["te"]["om_mate_out"]),
                         (0.0, 1.0))
        self.assertEqual(on["add_fields"]["0.6"]["wr2"]["om_lead"], 1.0)
        # outside the two cuts nothing moves
        for p in ("0", "0.3", "0.8", "0.85", "1"):
            self.assertEqual(off["add_fields"][p], on["add_fields"][p], p)
        self.assertEqual(off["week_absence"], on["week_absence"])        # SURE_OUT not wired

    def test_on_ignores_the_module_constant_and_off_reads_it(self):
        import derived_out_now as D
        with mock.patch.object(AV, "OUT_NOW_P", 0.3):
            self.assertEqual(AV.out_now_p(), 0.3)
            self.assertFalse(AV.likely_out(None, 0.4))
            with mock.patch.object(D, "ON", frozenset({"OUT_NOW_P"})):
                self.assertEqual(AV.out_now_p(), 0.8)
                self.assertTrue(AV.likely_out(None, 0.4))
                te = {r["gsis"]: r for r in OM.add_fields(FIXTURE._rows(0.6), FIXTURE._hist())}["te"]
                self.assertEqual(te["om_cond_n"], 4.0)


class EveryReaderAsks(unittest.TestCase):
    """Each reader of the cut asks status.out_now_p(); none reads the bare constant (a reader going back to
    AV.OUT_NOW_P would ignore the switch)."""
    READERS = (AV.likely_out, M.rows_out_now, OM.add_fields)

    @staticmethod
    def code(fn) -> str:
        src = inspect.getsource(fn)
        src = re.sub(r'(?s)""".*?"""', "", src)            # docstrings
        return "\n".join(line.split("#", 1)[0] for line in src.splitlines())   # comments

    def test_readers_call_the_accessor_not_the_constant(self):
        for fn in self.READERS:
            code = self.code(fn)
            self.assertIn("out_now_p()", code, fn.__qualname__)
            self.assertNotRegex(code, r"(?<!\.)\bOUT_NOW_P\b|AV\.OUT_NOW_P", fn.__qualname__)

    def test_the_accessor_is_the_only_read_of_the_constant_in_status(self):
        self.assertIn('derived_out_now.value("OUT_NOW_P", OUT_NOW_P)', self.code(AV.out_now_p))
        reads = [name for name, fn in inspect.getmembers(AV, inspect.isfunction)
                 if fn.__module__ == "status" and name != "out_now_p" and re.search(r"\bOUT_NOW_P\b", self.code(fn))]
        self.assertEqual(reads, [])

    def test_no_other_pipeline_file_reads_the_bare_constant(self):
        hits = []
        for name in ("matrix.py", "own_model.py", "coming.py", "week_value.py", "model.py", "features.py",
                     "spikes.py", "waivers.py", "future.py", "with_without.py"):
            p = ROOT / "scripts" / name
            if not p.exists():
                continue
            for i, line in enumerate(p.read_text().splitlines(), 1):
                code = line.split("#", 1)[0]
                if re.search(r"AV\.OUT_NOW_P|status\.OUT_NOW_P|from status import[^\n]*OUT_NOW_P", code) \
                        and not code.strip().startswith(("AV.OUT_NOW_P (", "status.OUT_NOW_P (")):
                    hits.append(f"{name}:{i}: {line.strip()}")
        # docstring mentions are prose, not reads: drop lines inside triple-quoted blocks
        hits = [h for h in hits if not _in_docstring(h)]
        self.assertEqual(hits, [])


def _in_docstring(hit: str) -> bool:
    name, line_no = hit.split(":")[0], int(hit.split(":")[1])
    lines = (ROOT / "scripts" / name).read_text().splitlines()[:line_no]
    return sum(ln.count('"""') for ln in lines[:-1]) % 2 == 1


class RowCachesFollowTheSwitch(unittest.TestCase):
    """A row cache keyed on source files alone would reuse rows built at the other cut when the switch flips
    without a FIELDS_VERSION bump (checker's gap, 27 Dec 2026)."""

    def test_tag_is_empty_while_off(self):
        import derived_out_now as D
        self.assertEqual(D.ON, frozenset())
        self.assertEqual(D.cache_tag(), "")

    def test_tag_names_the_value_when_on(self):
        import derived_out_now as D
        with mock.patch.object(D, "ON", frozenset({"OUT_NOW_P"})):
            self.assertEqual(D.cache_tag(), "|OUT_NOW_P=0.8")
            with mock.patch.dict(D.VALUES, {"OUT_NOW_P": 0.7}):
                self.assertEqual(D.cache_tag(), "|OUT_NOW_P=0.7")

    def test_feature_store_hash_is_todays_off_and_moves_on(self):
        import hashlib
        import derived_out_now as D
        import features_store as FS

        def fn():
            return 1
        before = hashlib.sha256(inspect.getsource(fn).encode())     # the hash as it was before the tag
        before.update(Path(inspect.getsourcefile(fn)).read_bytes())
        off = FS._src_hash(fn)
        self.assertEqual(off, before.hexdigest()[:16])
        with mock.patch.object(D, "ON", frozenset({"OUT_NOW_P"})):
            self.assertNotEqual(FS._src_hash(fn), off)
        self.assertEqual(FS._src_hash(fn), off)

    def test_own_model_eval_row_key_carries_the_tag(self):
        src = (ROOT / "scripts" / "own_model_eval.py").read_text()      # numpy module: read, not imported
        body = src[src.index("def augmented_rows"):]
        body = body[:body.index("\ndef ", 10)]
        self.assertRegex(body, r"sig \+= derived_out_now\.cache_tag\(\)")
        self.assertLess(body.index("cache_tag()"), body.index('got.get("sig") == sig'))


if __name__ == "__main__":
    unittest.main()
