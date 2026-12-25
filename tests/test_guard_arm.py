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
        self.assertEqual((e["state"], e["off_after_week"]), ("on", None))
        pairs = json.loads(gzip.decompress((A.out / TW.GUARD_ID / "pairs_2027.json.gz").read_bytes()))
        self.assertEqual({k: pairs[k] for k in ("version", "id", "pos", "season", "through_week")},
                         {"version": 1, "id": "rb_share_split", "pos": "RB", "season": 2027, "through_week": 18})
        self.assertEqual(pairs["rows"][0], [2, "2027-2-G0_TEAM", 11.0, 10.0, 10.0])
        self.assertEqual(pairs["keys"], ["p0", "p1", "p2", "p3", "p4"])
        st = json.loads((A.out / "season_guard_state.json").read_text())
        self.assertEqual((st["version"], st["season"]), (1, 2027))
        c = st["changes"]["rb_share_split"]
        self.assertEqual((c["pos"], c["min_weeks"], c["z_cut"], c["pairs"]),
                         ("RB", 6, -2.0, "guard/rb_share_split/pairs_2027.json.gz"))
        import hashlib
        self.assertEqual(c["pairs_sha256"],
                         hashlib.sha256((A.out / TW.GUARD_ID / "pairs_2027.json.gz").read_bytes()).hexdigest())
        self.assertEqual(c["arms"]["off"]["weeks"], [2])

    def test_control_scores_exactly_zero_and_never_fires(self):
        rows = [r[:6] + (r[5],) for r in season_rows()]
        e = Arms(self.tmp, rows).run()
        self.assertTrue(all(p["points"] == 0.0 and p["z"] == 0.0 for p in e["path"]))
        self.assertEqual((e["state"], e["off_after_week"]), ("on", None))

    def test_fires_at_the_sixth_graded_week_not_the_fifth(self):
        e = Arms(self.tmp, season_rows()).run()
        self.assertTrue(all(p["z"] < -2.0 for p in e["path"]))      # clearly worse from the first week
        self.assertEqual((e["state"], e["off_after_week"]), ("off", 7))   # weeks 2..7: the sixth graded week

    def test_stays_off_when_the_z_recovers(self):
        e = Arms(self.tmp, season_rows(better_from=9)).run()
        self.assertGreater(e["path"][-1]["z"], 0.0)
        self.assertEqual((e["state"], e["off_after_week"]), ("off", 7))

    def test_exactly_the_cut_does_not_fire_and_the_cut_is_read_at_run_time(self):
        # level weeks 2..6, the on arm worse in week 7 only: z falls to its lowest at week 7 (about -2.6) and
        # climbs back after it, so the cut decides alone whether week 7 fires
        A = Arms(self.tmp, season_rows(worse_weeks=range(7, 8), worse=0.6))
        e = A.run()
        z7 = next(p["z"] for p in e["path"] if p["week"] == 7)
        self.assertLess(z7, -2.0)
        self.assertTrue(all(p["z"] > z7 for p in e["path"] if p["week"] != 7))
        self.assertEqual((e["state"], e["off_after_week"]), ("off", 7))
        with mock.patch.object(P, "SEASON_BLOCK_Z", z7):           # z equal to the cut: strict, no fire
            self.assertEqual(Arms(self.tmp / "b", season_rows(worse_weeks=range(7, 8), worse=0.6)).run()["state"],
                             "on")
        with mock.patch.object(P, "SEASON_BLOCK_Z", z7 + 1e-9):    # the cut just above: fires at week 7
            e2 = Arms(self.tmp / "c", season_rows(worse_weeks=range(7, 8), worse=0.6)).run()
            self.assertEqual((e2["state"], e2["off_after_week"]), ("off", 7))
            self.assertEqual(e2["z_cut"], z7 + 1e-9)

    def test_a_fire_is_kept_across_runs_in_the_season(self):
        A = Arms(self.tmp, season_rows())
        self.assertEqual(A.run()["off_after_week"], 7)
        B = Arms(self.tmp, [r[:6] + (r[5],) for r in season_rows()])     # same folder, the arms now level
        e = B.run()
        self.assertEqual((e["state"], e["off_after_week"]), ("off", 7))
        e = B.run(season=2027, week=18)
        self.assertEqual(e["state"], "off")

    def test_a_new_season_starts_on(self):
        A = Arms(self.tmp, season_rows())
        A.run()
        rows = [(2028,) + r[1:6] + (r[5],) for r in season_rows()]
        B = Arms(self.tmp, [(2028, w, p, g.replace("2027", "2028"), y, o, n) for (_, w, p, g, y, o, n) in rows])
        e = B.run(season=2028)
        self.assertEqual(e["state"], "on")
        st = json.loads((self.tmp / "out" / "season_guard_state.json").read_text())
        self.assertEqual(st["season"], 2028)

    def test_through_week_limits_the_rows(self):
        e = Arms(self.tmp, season_rows()).run(week=6)
        self.assertEqual([p["week"] for p in e["path"]], [2, 3, 4, 5, 6])
        self.assertEqual(e["state"], "on")                          # 5 graded weeks: never a fire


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
