"""The season guard's second-arm evaluation (offline, standard library; runs with numpy hidden).

- train_weekly.guard_eval: pairs two RB walk-forward arms for one season, the season-to-date path (a hand-computed
  z on a tiny case), the pairs and state files (reports/season_guard_arm.md, Contract).
- The fire: the first week with at least 6 graded weeks and z strictly below protocol.SEASON_BLOCK_Z (read at run
  time); not at 5 weeks, not at exactly the cut; off for the rest of the season, across runs too.
- The control (off == on) scores exactly 0 and never fires.
- A broken pairing (a week missing in one arm, one arm's rows shifted, a changed actual, an untagged off arm) is
  refused and writes nothing; without the one-off files the CLI is a no-op.
- dev/guard_rows.py: delta/apply round trip and refusal on different rows.
"""
import gzip
import os
import json
import math
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev"))

import guard_rows as GR  # noqa: E402
import protocol as P  # noqa: E402
import train_weekly as TW  # noqa: E402

NAN = float("nan")


# ---------------------------------------------------------------------------------------------- fixture
def _npy(descr, values, shape=None):
    shape = shape or (len(values),)
    if descr == "<f8":
        import struct
        body = struct.pack(f"<{len(values)}d", *values)
    elif descr == "<i8":
        import struct
        body = struct.pack(f"<{len(values)}q", *values)
    else:                                   # "<U<n>"
        n = int(descr[2:])
        body = b"".join(v.ljust(n, "\x00").encode("utf-32-le") for v in values)
    head = "{'descr': '%s', 'fortran_order': False, 'shape': %s, }" % (descr, str(tuple(shape)).replace(",)", ",)"))
    pad = 64 - (10 + len(head) + 1) % 64
    head = (head + " " * pad + "\n").encode("latin1")
    return b"\x93NUMPY\x01\x00" + len(head).to_bytes(2, "little") + head + body


def write_matrix(folder: Path, rows):
    """rows: [(season, week, pid, team, game, y)]; every row played, no champion, no lean columns."""
    folder.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(folder / "mat_RB.npz", "w") as z:
        z.writestr("season.npy", _npy("<i8", [r[0] for r in rows]))
        z.writestr("week.npy", _npy("<i8", [r[1] for r in rows]))
        z.writestr("pid.npy", _npy("<U10", [r[2] for r in rows]))
        z.writestr("team.npy", _npy("<U3", [r[3] for r in rows]))
        z.writestr("game.npy", _npy("<U15", [r[4] for r in rows]))
        z.writestr("y.npy", _npy("<f8", [r[5] for r in rows]))
        z.writestr("played.npy", _npy("<f8", [1.0] * len(rows)))
        z.writestr("champ.npy", _npy("<f8", [NAN] * len(rows)))
        z.writestr("cols.npy", _npy("<U4", ["c0"]))
        z.writestr("legacy.npy", _npy("<U4", ["l0"]))


def write_wf(path: Path, numbers: dict, off_tag=None):
    """numbers {(season, week, pid): E3 number}; every week of a number is a graded week of the file."""
    st = {"format": 1, "pos": "RB", "series": {"E3": {f"{s}|{w}|{p}": v for (s, w, p), v in numbers.items()}},
          "weeks": {f"{s}|{w}": {"source": "test"} for (s, w, _) in numbers}, "params": {}}
    if off_tag:
        st["guard_off"] = [off_tag]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(json.dumps(st).encode()))


class Arms:
    """Two arms on the same graded rows: rows [(season, week, pid, game, y, off number, on number)]."""

    def __init__(self, tmp: Path, rows, off_rows=None, on_rows=None):
        self.tmp = tmp
        mrow = lambda r: (r[0], r[1], r[2], r[3][:3], r[3], r[4])  # noqa: E731
        write_matrix(tmp / "on_mat", [mrow(r) for r in (on_rows or rows)])
        write_matrix(tmp / "off_mat", [mrow(r) for r in (off_rows or rows)])
        write_wf(tmp / "on_wf" / "RB.json.gz", {(r[0], r[1], r[2]): r[6] for r in (on_rows or rows)})
        write_wf(tmp / "off_wf" / "RB.json.gz", {(r[0], r[1], r[2]): r[5] for r in (off_rows or rows)},
                 off_tag=TW.GUARD_ID)
        self.out = tmp / "out"

    def run(self, season=2027, week=18, **kw):
        a = dict(on_wf=self.tmp / "on_wf" / "RB.json.gz", off_wf=self.tmp / "off_wf" / "RB.json.gz",
                 on_mat=self.tmp / "on_mat", off_mat=self.tmp / "off_mat", out=self.out)
        a.update(kw)
        return TW.guard_eval(season, week, **a)

    def written(self):
        return sorted(str(p.relative_to(self.out)) for p in self.out.rglob("*") if p.is_file()) \
            if self.out.exists() else []


def tiny():
    """Week 2, five games, one RB each: actual 10, on exact, off misses by 1..5 -> d = 1..5."""
    return [(2027, 2, f"p{i}", f"G{i}_TEAM", 10.0, 10.0 + d, 10.0) for i, d in enumerate((1, 2, 3, 4, 5))]


def season_rows(worse_weeks=range(2, 19), worse=1.0, better_from=None):
    """Weeks 2..18, six games of two RBs each. The off arm misses by 2. The on arm misses by 2 plus noise that
    cancels within each game, plus `worse` (scaled by game) in worse_weeks; from better_from on by 1 plus noise."""
    rows = []
    for w in range(2, 19):
        for g in range(6):
            for k in range(2):
                y = 8.0 + g + k
                noise = (1 if k else -1) * ((w * 7 + g * 3) % 5) * 0.1    # cancels within each game
                off = y + 2.0
                miss = 2.0 + noise + ((worse * (1 + 0.1 * g)) if w in worse_weeks else 0.0)
                if better_from is not None and w >= better_from:
                    miss = 1.0 + noise
                rows.append((2027, w, f"p{g}{k}", f"2027_{w:02d}_T{g}", y, off, y - miss))
    return rows


# ---------------------------------------------------------------------------------------------- guard_eval
class TestGuardEval(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.tmp = Path(self._t.name)

    def tearDown(self):
        self._t.cleanup()

    def test_tiny_case_hand_computed(self):
        A = Arms(self.tmp, tiny())
        e = A.run()
        # d = 1..5, mean 3, cluster deviations -2..2 (sum of squares 10), G = 5: se = sqrt(5/4 * 10) / 5 = sqrt(0.5)
        self.assertEqual(len(e["path"]), 1)
        p = e["path"][0]
        self.assertEqual((p["week"], p["rows"]), (2, 5))
        self.assertAlmostEqual(p["points"], 15.0, places=12)
        self.assertAlmostEqual(p["z"], 3 * math.sqrt(2), places=12)
        self.assertEqual((e["state"], e["flag_after_week"]), ("watch", None))
        pairs = json.loads(gzip.decompress((A.out / TW.GUARD_ID / "pairs_2027.json.gz").read_bytes()))
        self.assertEqual({k: pairs[k] for k in ("version", "id", "pos", "season", "through_week")},
                         {"version": 1, "id": "rb_share_split", "pos": "RB", "season": 2027, "through_week": 18})
        self.assertEqual(pairs["rows"][0], [2, "2027-2-G0_TEAM", 11.0, 10.0, 10.0])
        self.assertEqual(pairs["keys"], ["p0", "p1", "p2", "p3", "p4"])
        st = json.loads((A.out / "season_guard_state.json").read_text())
        self.assertEqual(st["version"], 1)
        (ch,) = st["changes"]
        self.assertEqual((ch["id"], ch["pos"]), ("rb_share_split", "RB"))
        c = ch["seasons"]["2027"]
        self.assertEqual((c["min_weeks"], c["z_cut"], c["pairs"], c["through_week"], c["weeks_graded"]),
                         (6, -2.0, "guard/rb_share_split/pairs_2027.json.gz", 18, 1))
        import hashlib
        self.assertEqual(c["pairs_sha256"],
                         hashlib.sha256((A.out / TW.GUARD_ID / "pairs_2027.json.gz").read_bytes()).hexdigest())
        self.assertEqual(c["arms"]["off_arm"]["weeks"], [2])

    def test_control_scores_exactly_zero_and_never_fires(self):
        rows = [r[:6] + (r[5],) for r in season_rows()]
        e = Arms(self.tmp, rows).run()
        self.assertTrue(all(p["points"] == 0.0 and p["z"] == 0.0 for p in e["path"]))
        self.assertEqual((e["state"], e["flag_after_week"]), ("watch", None))

    def test_fires_at_the_sixth_graded_week_not_the_fifth(self):
        e = Arms(self.tmp, season_rows()).run()
        self.assertTrue(all(p["z"] < -2.0 for p in e["path"]))      # clearly worse from the first week
        self.assertEqual((e["state"], e["flag_after_week"]), ("flag", 7))   # weeks 2..7: the sixth graded week

    def test_stays_off_when_the_z_recovers(self):
        e = Arms(self.tmp, season_rows(better_from=9)).run()
        self.assertGreater(e["path"][-1]["z"], 0.0)
        self.assertEqual((e["state"], e["flag_after_week"]), ("flag", 7))

    def test_exactly_the_cut_does_not_fire_and_the_cut_is_read_at_run_time(self):
        # level weeks 2..6, the on arm worse in week 7 only: z falls to its lowest at week 7 (about -2.6) and
        # climbs back after it, so the cut decides alone whether week 7 fires
        A = Arms(self.tmp, season_rows(worse_weeks=range(7, 8), worse=0.6))
        e = A.run()
        z7 = next(p["z"] for p in e["path"] if p["week"] == 7)
        self.assertLess(z7, -2.0)
        self.assertTrue(all(p["z"] > z7 for p in e["path"] if p["week"] != 7))
        self.assertEqual((e["state"], e["flag_after_week"]), ("flag", 7))
        with mock.patch.object(P, "SEASON_BLOCK_Z", z7):           # z equal to the cut: strict, no fire
            self.assertEqual(Arms(self.tmp / "b", season_rows(worse_weeks=range(7, 8), worse=0.6)).run()["state"],
                             "watch")
        with mock.patch.object(P, "SEASON_BLOCK_Z", z7 + 1e-9):    # the cut just above: fires at week 7
            e2 = Arms(self.tmp / "c", season_rows(worse_weeks=range(7, 8), worse=0.6)).run()
            self.assertEqual((e2["state"], e2["flag_after_week"]), ("flag", 7))
            self.assertEqual(e2["z_cut"], z7 + 1e-9)

    def test_a_fire_is_kept_across_runs_in_the_season(self):
        A = Arms(self.tmp, season_rows())
        self.assertEqual(A.run()["flag_after_week"], 7)
        B = Arms(self.tmp, [r[:6] + (r[5],) for r in season_rows()])     # same folder, the arms now level
        e = B.run()
        self.assertEqual((e["state"], e["flag_after_week"]), ("flag", 7))
        e = B.run(season=2027, week=18)
        self.assertEqual(e["state"], "flag")
        self.assertEqual(e["flag_row"]["week"], 7)                     # the row it fired on, kept with the flag
        self.assertLess(e["flag_row"]["z"], P.SEASON_BLOCK_Z)
        self.assertGreaterEqual(min(p["z"] for p in e["path"]), 0.0)   # the path no longer bears it out

    def test_a_new_season_starts_on_watch(self):
        A = Arms(self.tmp, season_rows())
        A.run()
        rows = [(2028,) + r[1:6] + (r[5],) for r in season_rows()]
        B = Arms(self.tmp, [(2028, w, p, g.replace("2027", "2028"), y, o, n) for (_, w, p, g, y, o, n) in rows])
        e = B.run(season=2028)
        self.assertEqual((e["state"], e["flag_after_week"]), ("watch", None))
        st = json.loads((self.tmp / "out" / "season_guard_state.json").read_text())
        seasons = st["changes"][0]["seasons"]
        self.assertEqual(sorted(seasons), ["2027", "2028"])               # last season's flag stays with its season
        self.assertEqual((seasons["2027"]["state"], seasons["2028"]["state"]), ("flag", "watch"))

    def test_through_week_limits_the_rows(self):
        e = Arms(self.tmp, season_rows()).run(week=6)
        self.assertEqual([p["week"] for p in e["path"]], [2, 3, 4, 5, 6])
        self.assertEqual(e["state"], "watch")                       # 5 graded weeks: never a fire


class TestOneVocabulary(unittest.TestCase):
    """The weekly job writes exactly what the tell path reads (season_guard's format, watch/flag)."""

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.tmp = Path(self._t.name)

    def tearDown(self):
        self._t.cleanup()

    def test_fallback_and_default_are_gone(self):
        for name in ("_".join(("_guard_evaluate", "fallback")), "guard_evaluate", "_".join(("GUARD", "DEFAULT")), "guard_rule",
                     "GUARD_MIN_WEEKS"):
            self.assertFalse(hasattr(TW, name), name)
        src = (ROOT / "scripts" / "dev" / "train_weekly.py").read_text()
        for word in ("_".join(("off_after", "week")), " ".join(("train_weekly", "fallback"))):
            self.assertNotIn(word, src)

    def test_a_wrong_shape_from_the_evaluator_raises_and_writes_nothing(self):
        import season_guard as SG
        A = Arms(self.tmp, season_rows())
        legacy = lambda entry, season, pairs: dict(entry, seasons={str(season): {  # noqa: E731
            "state": "off", "_".join(("off_after", "week")): 7, "path": []}})
        for bad in (legacy, lambda e, s, p: None, lambda e, s, p: dict(e, seasons={})):
            with mock.patch.object(SG, "update", side_effect=bad), self.assertRaises(RuntimeError):
                A.run()
        self.assertEqual(A.written(), [])

    def test_the_rule_is_the_entrys_own(self):
        import season_guard as SG
        f = self.tmp / "sg.json"
        doc = json.loads((ROOT / "data" / "season_guard.json").read_text())
        doc["changes"][0]["rule"]["min_weeks"] = 9
        f.write_text(json.dumps(doc))
        e = Arms(self.tmp, season_rows()).run(config=f)
        self.assertEqual((e["state"], e["flag_after_week"], e["min_weeks"]), ("flag", 10, 9))   # weeks 2..10: the 9th
        doc["changes"][0]["rule"]["kind"] = "auto_off"
        f.write_text(json.dumps(doc))
        with self.assertRaises(SystemExit):
            Arms(self.tmp / "b", season_rows()).run(config=f)
        self.assertEqual(SG.GUARD_MIN_WEEKS, 6)

    def _states(self, obj):
        out = []
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k == "state":
                    out.append(v)
                out += self._states(v)
        elif isinstance(obj, list):
            for v in obj:
                out += self._states(v)
        return out

    def test_written_state_loads_through_load_merged_with_the_same_lines_as_update(self):
        import season_guard as SG
        for kind, rows in (("fire", season_rows()), ("quiet", [r[:6] + (r[5],) for r in season_rows()])):
            A = Arms(self.tmp / kind, rows)
            A.run()
            sf = A.out / "season_guard_state.json"
            text = sf.read_text()
            for word in ("_".join(("off_after", "week")), '"on"', '"off"'):
                self.assertNotIn(word, text)
            raw = json.loads(text)
            self.assertTrue(set(self._states(raw)) <= set(SG.STATES), self._states(raw))
            doc, warns = SG.load(sf)
            self.assertEqual(warns, [])
            merged, warns = SG.load_merged(sf, SG.DEFAULT)
            self.assertEqual(warns, [])
            (e,) = [x for x in merged["changes"] if x.get("id") == TW.GUARD_ID]   # the arm kind's entry
            pairs = json.loads(gzip.decompress((A.out / TW.GUARD_ID / "pairs_2027.json.gz").read_bytes()))["rows"]
            entry = next(x for x in json.loads(SG.DEFAULT.read_text())["changes"] if x["id"] == TW.GUARD_ID)
            direct = SG.update(entry, 2027, pairs)
            self.assertEqual(SG.wrap_line(e, 2027), SG.wrap_line(direct, 2027))
            self.assertEqual(SG.page_line(e, 2027), SG.page_line(direct, 2027))
            self.assertEqual(e["seasons"]["2027"]["path"], direct["seasons"]["2027"]["path"])
            self.assertEqual(SG.fired(e, 2027), kind == "fire")

    def test_told_and_the_owners_answer_survive_a_weekly_re_evaluation(self):
        import season_guard as SG
        A = Arms(self.tmp, season_rows())
        A.run(week=10)
        sf = A.out / "season_guard_state.json"
        doc = json.loads(sf.read_text())
        doc["changes"][0] = SG.mark_told(doc["changes"][0], 2027, "wrap", 10)
        sf.write_text(json.dumps(doc))
        cfg = self.tmp / "sg.json"
        cfg.write_text((ROOT / "data" / "season_guard.json").read_text())
        SG.answer(TW.GUARD_ID, 2027, "keep", path=cfg)
        e = A.run(week=18, config=cfg)
        self.assertEqual(e["told"]["wrap"], 10)
        self.assertEqual(e["owner"]["word"], "keep")
        merged, warns = SG.load_merged(sf, cfg)
        self.assertEqual(warns, [])
        self.assertNotIn("Switch it off?", SG.wrap_line(merged["changes"][0], 2027))
        self.assertIn("kept on the owner's word", SG.wrap_line(merged["changes"][0], 2027))

    def test_a_broken_earlier_state_is_an_error_not_a_fresh_start(self):
        A = Arms(self.tmp, season_rows())
        A.out.mkdir(parents=True)
        (A.out / "season_guard_state.json").write_text('{"version": 1, "season": 2027, "changes": {}}')
        with self.assertRaises(SystemExit):
            A.run()
        self.assertEqual(A.written(), ["season_guard_state.json"])


class TestReviewClusters(unittest.TestCase):
    """Review, 25 Dec 2026: the z is clustered by team-game (two rows a game here), and a team-game the arms
    disagree on is refused."""
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.tmp = Path(self._t.name)

    def tearDown(self):
        self._t.cleanup()

    def case(self, on_game=None):
        rows, off, on = [], {}, {}
        for w in range(2, 9):
            for g, d in (("A", 1.0), ("B", 3.0)):
                for t in ("x", "y"):
                    pid = f"p{g}{t}"
                    rows.append((2027, w, pid, g + t, f"g{g}{w}", 10.0))
                    off[(2027, w, pid)] = 10.0
                    on[(2027, w, pid)] = 10.0 + d * (1 if t == "x" else -1)
        write_matrix(self.tmp / "offm", rows)
        write_matrix(self.tmp / "onm", [r[:4] + (on_game,) + r[5:] if on_game and r[1:3] == (5, "pAx") else r
                                        for r in rows])
        write_wf(self.tmp / "on.json.gz", on)
        write_wf(self.tmp / "off.json.gz", off, off_tag=TW.GUARD_ID)
        return TW.guard_eval(2027, 8, TW.GUARD_ID, self.tmp / "on.json.gz", self.tmp / "off.json.gz",
                             self.tmp / "onm", self.tmp / "offm", self.tmp / "out")

    def test_z_is_clustered_by_team_game(self):
        e = self.case()
        # Per week two games of two rows: game sums of |off miss| - |on miss| are -2 and -6, mean a row -2.
        # n weeks: G = 2n clusters, each deviating by 2 from 2 x mean: se = sqrt(G / (G - 1) * 4G) / 4n, so
        # z = -2 sqrt(2n - 1): the 6th graded week (week 7) gives -2 sqrt(11), not the row-level z (-2 sqrt(23)).
        by = {p["week"]: p for p in e["path"]}
        self.assertEqual((by[7]["rows"], by[7]["points"]), (24, -48.0))
        self.assertAlmostEqual(by[7]["z"], -2 * math.sqrt(11), places=10)
        self.assertAlmostEqual(by[8]["z"], -2 * math.sqrt(13), places=10)
        self.assertIsNone(by[2]["z"])                              # two clusters: no z, so no fire either
        self.assertEqual((e["state"], e["flag_after_week"]), ("flag", 7))

    def test_a_different_team_game_is_refused_and_writes_nothing(self):
        with self.assertRaises(SystemExit) as cm:
            self.case(on_game="gZ5")
        self.assertIn("team-games differ", str(cm.exception))
        self.assertFalse((self.tmp / "out").exists())


class TestRefusals(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.tmp = Path(self._t.name)
        self.rows = season_rows()

    def tearDown(self):
        self._t.cleanup()

    def refused(self, A, word):
        with self.assertRaises(SystemExit) as cm:
            A.run()
        self.assertIn(word, str(cm.exception))
        self.assertEqual(A.written(), [])

    def test_a_week_missing_in_one_arm(self):
        self.refused(Arms(self.tmp, self.rows, off_rows=[r for r in self.rows if r[1] != 9]), "different weeks")

    def test_one_arms_rows_shifted(self):
        shifted = [r[:2] + (r[2] + "x" if r[1] == 9 else r[2],) + r[3:] for r in self.rows]
        self.refused(Arms(self.tmp, self.rows, off_rows=shifted), "different rows")

    def test_a_changed_actual(self):
        changed = [r[:4] + (r[4] + 1.0 if (r[1], r[2]) == (9, "p00") else r[4],) + r[5:] for r in self.rows]
        self.refused(Arms(self.tmp, self.rows, off_rows=changed), "actual points differ")

    def test_the_off_arm_untagged_or_the_on_arm_tagged(self):
        A = Arms(self.tmp, self.rows)
        write_wf(self.tmp / "off_wf" / "RB.json.gz", {(r[0], r[1], r[2]): r[5] for r in self.rows})
        self.refused(A, "not tagged as the off arm")
        A = Arms(self.tmp / "b", self.rows)
        write_wf(self.tmp / "b" / "on_wf" / "RB.json.gz", {(r[0], r[1], r[2]): r[6] for r in self.rows},
                 off_tag=TW.GUARD_ID)
        self.refused(A, "it is an off arm")

    def test_no_one_off_files_is_a_no_op(self):
        out = self.tmp / "cache_guard"
        self.assertFalse(TW.guard_ready(out))
        self.assertEqual(TW.main(["guard-eval", "--out", str(out), "--season", "2027", "--week", "9"]), 0)
        self.assertFalse(out.exists() and any(out.rglob("*")))
        d = out / TW.GUARD_ID
        for f in TW.GUARD_ONE_OFF:
            (d / f).parent.mkdir(parents=True, exist_ok=True)
            (d / f).write_bytes(b"x")
        self.assertFalse(TW.guard_ready(out))                       # no rows delta yet
        (d / "rows_delta_2025.json.gz").write_bytes(b"x")
        self.assertTrue(TW.guard_ready(out))
        branch = self.tmp / "branch"
        (branch / "guard" / TW.GUARD_ID).mkdir(parents=True)
        self.assertFalse(TW.guard_ready(branch))


# ---------------------------------------------------------------------------------------------- guard_rows
class TestGuardRows(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.tmp = Path(self._t.name)

    def tearDown(self):
        self._t.cleanup()

    def packs(self, name, rows):
        d = self.tmp / name
        d.mkdir()
        (d / "rows_2025.json.gz").write_bytes(gzip.compress(json.dumps(rows).encode()))
        return d

    def base(self):
        return [{"week": 2, "sleeper_id": "1", "pos": "RB", "name": "A", "team": "KC", "vol": 10.123, "x": -0.0,
                 "flag": True, "role": "lead"},
                {"week": 2, "sleeper_id": "2", "pos": "WR", "name": "B", "team": "KC", "vol": 7.0},
                {"week": 3, "sleeper_id": "1", "pos": "RB", "name": "A", "team": "KC", "vol": 3, "y": 1.5}]

    def test_round_trip(self):
        off = self.base()
        on = json.loads(json.dumps(off))
        on[0].update(vol=11.457, x=0.0, flag=False, role="split", extra=2.5)
        on[2].update(vol=3.5)
        on[2].pop("y")
        o, n = self.packs("off", off), self.packs("on", on)
        rep = GR.delta(o, n, self.tmp / "delta", ["RB"], 2025, 2025)
        self.assertEqual(rep[2025], {"rows": 3, "changed": 2})
        GR.apply(n, self.tmp / "delta", self.tmp / "back", 2025, 2025)
        back = json.loads(gzip.decompress((self.tmp / "back" / "rows_2025.json.gz").read_bytes()))
        self.assertEqual(json.dumps(back), json.dumps(off))         # field for field, -0.0 and order included
        self.assertTrue(GR.check(o, n, self.tmp / "delta", 2025, 2025)["all_equal"])

    def test_refuses_different_rows_or_another_position(self):
        off = self.base()
        on = json.loads(json.dumps(off))
        on[1]["name"] = "C"
        with self.assertRaises(SystemExit):
            GR.delta(self.packs("off", off), self.packs("on", on), self.tmp / "d1", ["RB", "WR"], 2025, 2025)
        self.assertFalse((self.tmp / "d1").exists())
        on = json.loads(json.dumps(off))
        on[0]["team"] = "BUF"                                       # a different RB row (the key), not a moved field
        with self.assertRaises(SystemExit) as cm:
            GR.delta(self.packs("off1", off), self.packs("on1", on), self.tmp / "d1", ["RB"], 2025, 2025)
        self.assertIn("different rows", str(cm.exception))
        on = json.loads(json.dumps(off))[:2]
        with self.assertRaises(SystemExit):
            GR.delta(self.packs("off2", off), self.packs("on2", on), self.tmp / "d2", ["RB"], 2025, 2025)
        on = json.loads(json.dumps(off))
        on[1]["vol"] = 8.0                                          # a WR row moved: outside RB
        with self.assertRaises(SystemExit):
            GR.delta(self.packs("off3", off), self.packs("on3", on), self.tmp / "d3", ["RB"], 2025, 2025)
        self.assertFalse((self.tmp / "d3").exists())


if __name__ == "__main__":
    unittest.main()


# ---------------------------------------------------------------------------------------------- the arm (worker 2)
def _gz(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(json.dumps(obj).encode(), mtime=0))


def _stores_fixture(cache: Path, models: Path):
    """The STORES files save_store needs (as test_train_workflow's round trip)."""
    for p in TW.POSITIONS:
        _gz(cache / "blend" / "wf" / f"{p}.json.gz", {"format": 1, "pos": p, "weeks": {"2026|2": {}}})
        (models / f"blend_{p}").mkdir(parents=True, exist_ok=True)
        (models / f"blend_{p}" / "export.json").write_text(json.dumps({"season": 2026, "week": 13}))
    (cache / "bakeoff" / "E3").mkdir(parents=True, exist_ok=True)
    (cache / "bakeoff" / "champ.json.gz").write_bytes(b"c")
    (cache / "bakeoff" / "E3" / "RB_2026_final.npz").write_bytes(b"e")
    (cache / "fstore").mkdir(parents=True, exist_ok=True)
    for n in ("lb_2025.jsonl.gz", "bm_2025.jsonl.gz"):
        (cache / "fstore" / n).write_bytes(n.encode())
    (cache / "defrates_pbp_2025.json").write_bytes(b"d")


def _guard_fixture(cache: Path, change=TW.GUARD_ID):
    """One-off and weekly guard files under cache/guard/<id> (contents are markers)."""
    g = cache / "guard" / change
    _gz(g / "wf" / "RB.json.gz", {"format": 1, "pos": "RB", "weeks": {}, "guard_off": [change]})
    _gz(g / "bakeoff" / "champ.json.gz", {"off": 1})
    _gz(g / "rows_delta_2025.json.gz", {"d": 1})
    _gz(g / "pairs_2026.json.gz", {"p": 1})
    (g / "fstore").mkdir(parents=True, exist_ok=True)
    (g / "fstore" / "bm_2025.jsonl.gz").write_bytes(b"offbm")
    (g / "fstore" / "pw_2025__legacy.jsonl.gz").write_bytes(b"rebuilt, not saved")
    (g / "models" / "blend_RB").mkdir(parents=True, exist_ok=True)
    (g / "models" / "blend_RB" / "export.json").write_text("{}")
    (cache / "guard" / "season_guard_state.json").write_text('{"season": 2026}')
    return g


def _tree_files(root: Path):
    return sorted((str(p.relative_to(root)), p.read_bytes()) for p in root.rglob("*") if p.is_file())


class GuardArm(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)

    def tearDown(self):
        TW.guard_unfence()
        TW.unpin()
        self.tmp.cleanup()

    # ---- the change read as data
    def test_change_is_read_from_data_season_guard_json_only(self):
        e = TW.guard_change(TW.GUARD_ID)                                 # the tracked file, nothing built in
        self.assertEqual(e["switch"], {"kind": "share_split_pos", "remove": ["RB"]})
        self.assertFalse(hasattr(TW, "_".join(("GUARD", "DEFAULT"))))
        with self.assertRaises(SystemExit) as cm:
            TW.guard_change(TW.GUARD_ID, self.d / "none.json")          # a missing file names the reason
        self.assertIn("missing", str(cm.exception))
        f = self.d / "season_guard.json"
        rule = {"kind": "monitor", "min_weeks": 6, "z": "protocol.SEASON_BLOCK_Z", "rows": "all"}
        ent = {"id": "rb_share_split", "pos": "RB", "rule": rule, "seasons": {},
               "switch": {"kind": "share_split_pos", "remove": ["RB"]}}
        f.write_text(json.dumps({"version": 1, "changes": [ent]}))
        self.assertEqual(TW.guard_change("rb_share_split", f)["pos"], "RB")
        with self.assertRaises(SystemExit):
            TW.guard_change("other", f)
        f.write_text(json.dumps({"version": 1, "changes": [dict(ent, switch={"kind": "flag"})]}))
        with self.assertRaises(SystemExit):
            TW.guard_change("rb_share_split", f)          # a switch kind with no reader is refused
        f.write_text(json.dumps({"version": 1, "changes": [dict(ent, rule=dict(rule, kind="auto_off"))]}))
        with self.assertRaises(SystemExit):
            TW.guard_change("rb_share_split", f)          # season_guard._rule refuses an unknown rule
        f.write_text(json.dumps({"changes": {"rb_share_split": ent}}))
        with self.assertRaises(SystemExit):
            TW.guard_change("rb_share_split", f)          # the old dict shape is not season_guard's format

    # ---- run: no-op without the one-off files, never a changed exit code
    def _run(self, guard_root, report, **patches):
        ok = {"step": "x", "s": 0.0, "peak_gb": 0.0, "rc": 0}
        with mock.patch.object(TW, "GUARD", guard_root), mock.patch.object(TW, "ready", return_value={}), \
                mock.patch.object(TW, "check_champ_fields"), mock.patch.object(TW, "up_to_date", return_value=False), \
                mock.patch.object(TW, "run_child", return_value=ok):
            with mock.patch.multiple(TW, **patches) if patches else mock.patch.object(TW, "log"):
                return TW.run(2026, 13, report=report)

    def test_run_without_guard_files_is_unchanged(self):
        rep = self.d / "r.json"
        arm = mock.Mock(side_effect=AssertionError("guard_arm must not run"))
        rc = self._run(self.d / "cache" / "guard", rep, guard_arm=arm, guard_eval=arm)
        self.assertEqual(rc, 0)
        d = json.loads(rep.read_text())
        self.assertNotIn("guard", d)
        self.assertEqual([s["step"] for s in d["steps"]], ["x"] * len(TW.STEPS))
        self.assertTrue(d["ok"])

    def test_no_guard_after_a_failed_run(self):
        cache = self.d / "cache"
        _guard_fixture(cache)
        rep = self.d / "r.json"
        res = [{"step": n, "s": 0.0, "peak_gb": 0.0, "rc": int(n == "verify")} for n in TW.STEPS]
        with mock.patch.object(TW, "GUARD", cache / "guard"), mock.patch.object(TW, "ready", return_value={}), \
                mock.patch.object(TW, "check_champ_fields"), mock.patch.object(TW, "up_to_date", return_value=False), \
                mock.patch.object(TW, "run_child", side_effect=res), \
                mock.patch.object(TW, "guard_arm", side_effect=AssertionError("no guard after a failed run")):
            self.assertEqual(TW.run(2026, 13, report=rep), 1)
        self.assertNotIn("guard", json.loads(rep.read_text()))

    def test_failed_guard_keeps_the_exit_code_and_names_the_failure(self):
        cache = self.d / "cache"
        _guard_fixture(cache)
        rep = self.d / "r.json"
        bad = {"ok": False, "steps": [{"step": "guard_extend", "s": 1.0, "peak_gb": 1.0, "rc": 1}], "total_s": 1.0,
               "peak_gb": 1.0}
        rc = self._run(cache / "guard", rep, guard_arm=mock.Mock(return_value=bad),
                       guard_eval=mock.Mock(side_effect=AssertionError("no eval after a failed arm")))
        self.assertEqual(rc, 0)
        g = json.loads(rep.read_text())["guard"]
        self.assertFalse(g["ok"])
        self.assertIn("guard_extend", g["why"])
        rc = self._run(cache / "guard", rep, guard_arm=mock.Mock(side_effect=RuntimeError("boom")))
        self.assertEqual(rc, 0)
        self.assertIn("boom", json.loads(rep.read_text())["guard"]["why"])

    # ---- stores: STORES untouched, guard files only after an ok guard
    def test_save_restore_guard_files_leave_stores_identical(self):
        cache, models = self.d / "cache", self.d / "models"
        _stores_fixture(cache, models)
        plain = self.d / "plain"
        TW.save_store(plain, cache, models)                 # no guard files at all: today's behaviour
        g = _guard_fixture(cache)
        summary = self.d / "s.json"
        summary.write_text(json.dumps({"ok": True, "guard": {"ok": True}}))
        both = self.d / "both"
        TW.save_store(both, cache, models, summary)
        self.assertEqual([x for x in _tree_files(both) if not x[0].startswith(("guard", "last_run"))],
                         _tree_files(plain))
        names = sorted(str(p.relative_to(both / "guard")) for p in (both / "guard").rglob("*") if p.is_file())
        self.assertEqual(names, sorted(["season_guard_state.json", "rb_share_split/rows_delta_2025.json.gz",
                                        "rb_share_split/pairs_2026.json.gz", "rb_share_split/wf/RB.json.gz",
                                        "rb_share_split/fstore/bm_2025.jsonl.gz",
                                        "rb_share_split/bakeoff/champ.json.gz",
                                        "rb_share_split/models/blend_RB/export.json"]))
        # restore: the STORES part identical with or without guard files on the branch
        f1, f2 = self.d / "f1", self.d / "f2"
        got1, got2 = TW.restore_store(plain, f1), TW.restore_store(both, f2)
        self.assertEqual(len(got2) - len(got1), 7)
        self.assertEqual(_tree_files(f1), [x for x in _tree_files(f2) if not x[0].startswith("guard")])
        self.assertTrue(TW.guard_ready(f2 / "guard"))
        self.assertEqual((f2 / "guard" / "rb_share_split" / "fstore" / "bm_2025.jsonl.gz").read_bytes(), b"offbm")
        # a missing STORES file is still refused, guard files or not
        (cache / "bakeoff" / "champ.json.gz").unlink()
        with self.assertRaises(SystemExit):
            TW.save_store(self.d / "b3", cache, models, summary)
        self.assertTrue(g.exists())

    def test_guard_files_not_saved_unless_the_guard_said_ok(self):
        cache, models = self.d / "cache", self.d / "models"
        _stores_fixture(cache, models)
        _guard_fixture(cache)
        branch = self.d / "branch"
        (branch / "guard").mkdir(parents=True)
        (branch / "guard" / "season_guard_state.json").write_text("last week")
        for body in ({"ok": True}, {"ok": True, "guard": {"ok": False, "why": "guard_extend exit 1"}}):
            s = self.d / "s.json"
            s.write_text(json.dumps(body))
            TW.save_store(branch, cache, models, s)
            self.assertEqual((branch / "guard" / "season_guard_state.json").read_text(), "last week")
            self.assertFalse((branch / "guard" / "rb_share_split").exists())
        self.assertEqual(TW.save_guard(branch, cache, None), [])

    # ---- the output-path assertion and the fences
    def test_output_paths_must_be_under_the_arm_folder(self):
        gd = self.d / "cache" / "guard" / "rb_share_split"
        TW.guard_assert_outputs(gd)
        with self.assertRaises(TW.GuardFence):
            TW.guard_assert_outputs(self.d / "cache" / "blend")                 # not <cache>/guard/<id>
        with self.assertRaises(TW.GuardFence):
            TW.guard_assert_outputs(gd, {**TW.guard_outputs(gd), "wf": self.d / "cache" / "blend" / "wf"})
        gd.mkdir(parents=True)
        (self.d / "alias").symlink_to(gd)                       # lexically outside, resolves inside: refused too
        with self.assertRaises(TW.GuardFence):
            TW.guard_assert_outputs(gd, {"wf": self.d / "alias" / "wf"})
        (self.d / "elsewhere").mkdir()
        (gd / "mat").symlink_to(self.d / "elsewhere")
        with self.assertRaises(TW.GuardFence):
            TW.guard_assert_outputs(gd, {"mat_file": gd / "mat" / "mat_RB.npz"})   # resolves outside

    def test_fences_refuse_writes_outside_and_copy_on_write(self):
        gd = self.d / "cache" / "guard" / "rb_share_split"
        gd.mkdir(parents=True)
        shared = self.d / "cache" / "games.csv"
        shared.write_text("shared")
        (gd / "games.csv").symlink_to(shared)
        TW.guard_fences(gd, [])
        try:
            with self.assertRaises(TW.GuardFence):
                (self.d / "cache" / "x.json").write_text("no")
            with self.assertRaises(TW.GuardFence):
                os.replace(gd / "games.csv", self.d / "cache" / "y")
            (gd / "games.csv").write_text("arm")                  # the link is replaced, never written through
            (gd / "sub").mkdir()
            (gd / "sub" / "a.json").write_text("ok")
        finally:
            TW.guard_unfence()
        self.assertEqual(shared.read_text(), "shared")
        self.assertEqual((gd / "games.csv").read_text(), "arm")
        self.assertFalse((gd / "games.csv").is_symlink())

    def _on_tree(self):
        """An on arm (root with packs, cache with rows, wf, mat, champion numbers and raw files) and its arm tree."""
        on, code = self.d / "on", self.d / "code"
        cache = on / ".cache"
        _gz(on / "data" / "training" / "rows_2025.json.gz", [{"week": 2, "pos": "RB", "vol": 1.0}])
        (on / "data" / "models" / "blend_RB").mkdir(parents=True)
        (on / "data" / "other.json").write_text("{}")
        cache.mkdir(parents=True)
        (cache / "matrix_rows_2026_02.json").write_text("[]")
        (cache / "own_model_rows.json.gz").write_bytes(b"x")
        (cache / "games.csv").write_text("g")
        (cache / "fs_role").mkdir()
        _gz(cache / "blend" / "wf" / "RB.json.gz", {"on": 1})
        (cache / "blend" / "mat").mkdir()
        (cache / "blend" / "mat" / "mat_RB.npz").write_bytes(b"onmat")
        (cache / "bakeoff" / "E3").mkdir(parents=True)
        (cache / "bakeoff" / "champ.json.gz").write_bytes(b"onchamp")
        (cache / "bakeoff" / "mat_RB.npz").write_bytes(b"bakeoffmat")
        (cache / "bakeoff" / "E3" / "RB_2026_final.npz").write_bytes(b"picks")
        (cache / "fstore").mkdir()
        (cache / "fstore" / "lb_2025.jsonl.gz").write_bytes(b"labels")
        (code / "scripts").mkdir(parents=True)
        (code / "scripts" / "m.py").write_text("X = 1\n")
        (code / "config.json").write_text("{}")
        gd = cache / "guard" / "rb_share_split"
        return on, cache, code, gd

    def test_the_off_arm_never_reads_on_arm_rows(self):
        on, cache, code, gd = self._on_tree()
        tree = TW.guard_tree(gd, code, cache)
        pats = TW.guard_on_patterns(on, cache)
        import fnmatch
        reach = [os.path.realpath(p) for p in tree.rglob("*") if p.is_file()]
        self.assertTrue(any(r.endswith("games.csv") for r in reach))             # raw files are read through
        self.assertEqual([r for r in reach if any(fnmatch.fnmatch(r, x) for x in pats)], [])
        self.assertFalse((tree / ".cache" / "matrix_rows_2026_02.json").exists())
        self.assertFalse((tree / "data" / "training" / "rows_2025.json.gz").exists())   # no off pack yet
        self.assertEqual(os.path.realpath(tree / ".cache" / "blend" / "wf"), os.path.realpath(gd / "wf"))
        self.assertTrue((tree / ".cache" / "bakeoff" / "E3").exists())            # the frozen family picks
        self.assertFalse((tree / ".cache" / "bakeoff" / "champ.json.gz").exists())
        self.assertFalse((tree / ".cache" / "bakeoff" / "mat_RB.npz").exists())
        # in a fenced child, any path to the on arm's rows raises when opened; the tree's own files open
        TW.guard_fences(gd, pats)
        try:
            for p in (cache / "matrix_rows_2026_02.json", on / "data" / "training" / "rows_2025.json.gz",
                      cache / "blend" / "wf" / "RB.json.gz", cache / "blend" / "mat" / "mat_RB.npz",
                      cache / "bakeoff" / "champ.json.gz", cache / "own_model_rows.json.gz"):
                with self.assertRaises(TW.GuardFence, msg=str(p)):
                    open(p, "rb")
                with self.assertRaises(TW.GuardFence, msg=str(p)):
                    gzip.open(p).read()
            self.assertEqual((tree / ".cache" / "games.csv").read_text(), "g")
            (tree / ".cache" / "blend" / "wf" / "RB.json.gz").write_bytes(b"off")
        finally:
            TW.guard_unfence()
        self.assertEqual((gd / "wf" / "RB.json.gz").read_bytes(), b"off")
        self.assertEqual(gzip.decompress((cache / "blend" / "wf" / "RB.json.gz").read_bytes()), b'{"on": 1}')

    def test_packs_and_store_seed(self):
        on, cache, code, gd = self._on_tree()
        TW.guard_tree(gd, code, cache)
        with mock.patch.object(TW, "FIRST", 2025):
            with self.assertRaises(SystemExit):
                TW.guard_packs(gd, 2026, on)                    # no rows delta: refused
            GR._write(gd / "rows_delta_2025.json.gz", {"version": GR.VERSION, "season": 2025, "rows": 1,
                                                       "positions": ["RB"], "delta": []})
            self.assertEqual(TW.guard_packs(gd, 2026, on), {2025: 1})
        self.assertTrue((gd / "packs" / "rows_2025.json.gz").exists())
        tree = TW.guard_tree(gd, code, cache)
        self.assertEqual(os.path.realpath(tree / "data" / "training" / "rows_2025.json.gz"),
                         os.path.realpath(gd / "packs" / "rows_2025.json.gz"))
        (gd / "fstore" / "lb_2025.jsonl.gz").write_bytes(b"arm's own")
        TW.guard_fstore_seed(gd, cache)
        self.assertEqual((gd / "fstore" / "lb_2025.jsonl.gz").read_bytes(), b"arm's own")   # the arm's kept

    def test_tag_files_mark_the_off_arm(self):
        gd = self.d / "cache" / "guard" / "rb_share_split"
        _gz(gd / "wf" / "RB.json.gz", {"format": 1, "pos": "RB", "weeks": {"2026|2": {"inputs": {"fields": 19}}}})
        (gd / "models" / "blend_RB").mkdir(parents=True)
        (gd / "models" / "blend_RB" / "export.json").write_text('{"season": 2026, "week": 3}')
        st = json.loads(gzip.decompress((gd / "wf" / "RB.json.gz").read_bytes()))
        self.assertIsNotNone(TW.guard_tag_problem(st, "off", "rb_share_split"))
        TW.guard_tag_files(gd, "rb_share_split")
        st = json.loads(gzip.decompress((gd / "wf" / "RB.json.gz").read_bytes()))
        self.assertIsNone(TW.guard_tag_problem(st, "off", "rb_share_split"))
        self.assertEqual(json.loads((gd / "models" / "blend_RB" / "export.json").read_text())["guard_off"],
                         ["rb_share_split"])
        self.assertEqual(st["weeks"]["2026|2"]["inputs"], {"fields": 19})          # the input tag untouched

    def test_guard_cli_is_a_no_op_without_an_ok_run_or_one_off_files(self):
        rep = self.d / "r.json"
        with mock.patch.object(TW, "guard_arm", side_effect=AssertionError("no arm")):
            self.assertEqual(TW.main(["guard", "--season", "2026", "--week", "13", "--report", str(rep)]), 0)
            rep.write_text('{"ok": true}')
            with mock.patch.object(TW, "GUARD", self.d / "none" / "guard"):
                self.assertEqual(TW.main(["guard", "--season", "2026", "--week", "13", "--report", str(rep)]), 0)
        self.assertNotIn("guard", json.loads(rep.read_text()))


class TestReviewArm(unittest.TestCase):
    """Review, 25 Dec 2026: the rows child applies the change in memory; the CLI and save-store edge cases."""
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.d = Path(self._t.name)

    def tearDown(self):
        self._t.cleanup()

    def test_rows_child_removes_the_position_in_memory_and_regenerates_every_week(self):
        import types
        seen = []
        model = types.ModuleType("model")
        model.SHARE_SPLIT_POS = ("RB", "WR", "TE")
        matrix = types.ModuleType("matrix")
        matrix.Universe = lambda f, s, league: ("U", s)

        def cached_rows(U, s, x):
            seen.append((x, tuple(model.SHARE_SPLIT_POS), (self.d / f"matrix_rows_{s}_{x:02d}.json").exists()))
            return [0] * x
        matrix.cached_rows = cached_rows
        sources = types.ModuleType("sources")

        class Fetcher:
            cache_dir = str(self.d)

            def sleeper(self, path):
                return {}
        sources.Fetcher = Fetcher
        (self.d / "config.json").write_text('{"league_id": "1"}')
        (self.d / "matrix_rows_2027_03.json").write_text("the on arm's rows")
        ch = TW.guard_change(TW.GUARD_ID)
        with mock.patch.dict(sys.modules, {"model": model, "matrix": matrix, "sources": sources}), \
                mock.patch.object(TW, "pin_last_week"), mock.patch.object(TW, "ROOT", self.d):
            out = TW.guard_sub("rows", 2027, 4, ch, self.d / "guard" / TW.GUARD_ID)
        self.assertEqual(seen, [(2, ("WR", "TE"), False), (3, ("WR", "TE"), False), (4, ("WR", "TE"), False)])
        self.assertEqual(out, {"share_split_pos": ["WR", "TE"], "rows": {2: 2, 3: 3, 4: 4}})

    def test_guard_cli_does_nothing_when_the_run_was_not_ok_even_with_the_files(self):
        _guard_fixture(self.d)
        rep = self.d / "r.json"
        rep.write_text('{"ok": false}')
        with mock.patch.object(TW, "GUARD", self.d / "guard"), mock.patch.object(TW, "guard_run") as gr:
            self.assertTrue(TW.guard_ready(self.d / "guard"))
            self.assertEqual(TW.main(["guard", "--season", "2026", "--week", "13", "--report", str(rep)]), 0)
            gr.assert_not_called()
            rep.write_text('{"ok": true}')
            self.assertEqual(TW.main(["guard", "--season", "2026", "--week", "13", "--report", str(rep)]), 0)
            gr.assert_called_once()

    def test_an_unreadable_report_saves_no_guard_files_and_does_not_raise(self):
        _guard_fixture(self.d)
        rep = self.d / "r.json"
        for body in ('{"ok": true, "guard": {"ok": tr', "[1]", ""):
            rep.write_text(body)
            self.assertEqual(TW.save_guard(self.d / "branch", self.d, rep), [])
        self.assertFalse((self.d / "branch").exists())
        rep.write_text('{"ok": true, "guard": {"ok": true}}')
        self.assertTrue(TW.save_guard(self.d / "branch", self.d, rep))

    def test_guard_run_writes_the_report_atomically(self):
        _guard_fixture(self.d)
        rep = self.d / "r.json"
        rep.write_text('{"ok": true}')
        with mock.patch.object(TW, "guard_arm", return_value={"ok": False, "steps": [{"step": "guard_rows", "rc": 1}]}), \
                mock.patch.object(TW, "_atomic_write", wraps=TW._atomic_write) as aw:
            out = TW.guard_run(2026, 13, rep, guard_root=self.d / "guard")
        self.assertEqual((out["ok"], out["why"]), (False, "guard_rows exit 1"))
        self.assertIn(rep, [c.args[0] for c in aw.call_args_list])
        self.assertEqual(json.loads(rep.read_text())["guard"]["ok"], False)


class GuardWorkflow(unittest.TestCase):
    def test_the_deploy_gate_runs_the_guard_suites(self):
        text = (ROOT / ".github" / "workflows" / "board.yml").read_text()
        import re
        m = re.search(r"^  OFFLINE_TESTS: >-\n((?:    .+\n)+)", text, re.M)
        mods = m.group(1).split()
        for suite in ("tests.test_season_guard", "tests.test_season_guard_tell", "tests.test_guard_arm"):
            self.assertIn(suite, mods)

    def test_the_build_takes_the_weekly_state_softly(self):
        text = (ROOT / ".github" / "workflows" / "board.yml").read_text()
        i = text.index("- name: Season guard state from the training branch")
        block = text[i:text.index("- name:", i + 10)]
        self.assertIn("continue-on-error: true", block)
        self.assertNotIn("if:", block.split("run:")[0])                   # every build, blend on or off
        self.assertIn('git cat-file -e "$BT:guard/season_guard_state.json"', block)   # the private blend-train, fetched once
        self.assertIn("python3 scripts/season_guard.py take ../guard-state/season_guard_state.json", block)
        self.assertLess(text.index("- name: Restore data cache"), i)       # after .cache is restored
        self.assertLess(i, text.index("- name: Build data/board.json"))
        save = text.index("- name: Save data cache")
        self.assertIn("path: .cache", text[save:save + 200])               # .cache/season_guard.json persists

    def test_guard_step_has_its_own_time_limit_inside_the_jobs(self):
        _, g = self.ttw.step_named(self.wf, "train", "Season guard")
        job = int(self.wf["jobs"]["train"]["timeout-minutes"])
        own = int(g["timeout-minutes"])            # missing: KeyError (a hung guard would run the job out)
        self.assertLessEqual(own + 40, job)        # the on arm's cold run (30-40 min) still fits before it
        self.assertGreaterEqual(own, 30)           # the guard's own estimate: 18-24 warm

    def setUp(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("ttw", ROOT / "tests" / "test_train_workflow.py")
        self.ttw = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.ttw)
        self.wf = self.ttw.workflow(ROOT / ".github" / "workflows" / "train_blend.yml")

    def test_guard_step_is_conditional_after_train_before_the_commit(self):
        i_t, t = self.ttw.step_named(self.wf, "train", "Train")
        i_g, g = self.ttw.step_named(self.wf, "train", "Season guard")
        i_c, c = self.ttw.step_named(self.wf, "train", "Commit the exports")
        self.assertLess(i_t, i_g)
        self.assertLess(i_g, i_c)
        self.assertIn("--guard off", t["run"])                    # the guard runs once, in its own step
        self.assertIn("success()", g["if"])
        self.assertIn("steps.pre.outputs.todo == 'true'", g["if"])
        self.assertIn(g.get("continue-on-error"), (True, "true"))   # the subset loader keeps scalars as text
        self.assertIn("if [ -f ../blend-train/guard/rb_share_split/wf/RB.json.gz ]", g["run"])
        self.assertIn("train_weekly.py guard --season", g["run"])
        # the commit rules unchanged: after success, only from main, only to blend-train, via save-store
        self.assertIn("success()", c["if"])
        self.assertIn("github.ref == 'refs/heads/main'", c["if"])
        self.assertIn("save-store ../blend-train", c["run"])
        self.assertIn(self.ttw.PRIVATE_BT_PUSH, c["run"])                # blend-train: the private repo

    def test_guard_step_shell_is_a_no_op_without_the_file(self):
        import subprocess
        _, g = self.ttw.step_named(self.wf, "train", "Season guard")
        with tempfile.TemporaryDirectory() as tmp:
            work, bt, bin_ = Path(tmp) / "repo", Path(tmp) / "blend-train", Path(tmp) / "bin"
            for p in (work, bt, bin_):
                p.mkdir()
            (bin_ / "python").write_text(f"#!/bin/sh\necho \"$@\" >> {tmp}/calls\n")
            (bin_ / "python").chmod(0o755)
            env = {"PATH": f"{bin_}:/usr/bin:/bin", "SEASON": "2026", "WEEK": "13"}
            r = subprocess.run(["bash", "-e", "-c", g["run"]], cwd=work, env=env, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("nothing to do", r.stdout)
            self.assertFalse((Path(tmp) / "calls").exists())
            _gz(bt / "guard" / "rb_share_split" / "wf" / "RB.json.gz", {})
            r = subprocess.run(["bash", "-e", "-c", g["run"]], cwd=work, env=env, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("guard --season 2026 --week 13", (Path(tmp) / "calls").read_text())
