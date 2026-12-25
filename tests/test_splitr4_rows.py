"""scripts/dev/splitr4/rows.py compose (reports/share_split_r4_rebuild.md; RB on, 25 Dec 2026): the current season takes
the on rows at every switched position; the finished seasons' packs move by (on - off) only at the positions still to
move (PACK_POS), so packs that already carry WR/TE's move are not moved a second time. Synthetic, standard library."""
from __future__ import annotations

import gzip
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "splitr4"))
sys.path.insert(0, str(ROOT / "scripts"))

import rows as R  # noqa: E402

KEYS = ("vol", "share")


def row(pos, pid, week, vol, share):
    return {"week": week, "sleeper_id": pid, "pos": pos, "name": f"P{pid}", "team": "AAA", "vol": vol, "share": share}


def regen(season, week, bump):
    """One week's regenerated rows: off (bump 0) or on (every RB/WR/TE row's vol and share moved)."""
    out = []
    for pos, pid, vol, share in (("WR", "1", 6.0, 0.20), ("TE", "2", 4.0, 0.12), ("RB", "3", 3.0, 0.10), ("QB", "4", 0.0, 0.0)):
        d = bump if pos != "QB" else 0.0
        out.append(row(pos, pid, week, vol + d, round(share + d / 10, 3)))
    return out


class Compose(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        off, on, packs = self.tmp / "off", self.tmp / "on", self.tmp / "packs"
        for d in (off, on, packs):
            d.mkdir()
        for s in (2024, 2025, 2026):
            for w in (2, 3):
                (off / f"matrix_rows_{s}_{w:02d}.json").write_text(json.dumps(regen(s, w, 0.0)))
                (on / f"matrix_rows_{s}_{w:02d}.json").write_text(json.dumps(regen(s, w, 1.0)))
        for s in (2024, 2025):         # packs that already carry WR/TE's move (+1), RB not yet; off-by-rounding vols
            pk = []
            for w in (2, 3):
                for r in regen(s, w, 0.0):
                    r = dict(r, vol=r["vol"] + 0.0004)
                    if r["pos"] in ("WR", "TE"):
                        r = dict(r, vol=r["vol"] + 1.0, share=round(r["share"] + 0.1, 3))
                    pk.append(r)
            (packs / f"rows_{s}.json.gz").write_bytes(gzip.compress(json.dumps(pk).encode()))
        self.off, self.on, self.packs = off, on, packs

    def run_compose(self, dest, pack_pos):
        with redirect_stdout(io.StringIO()):
            return R.compose(self.off, self.on, dest, ("WR", "TE", "RB"), self.packs, pack_pos,
                             first=2024, last=2025, current=2026, pack_keys=KEYS)

    def read(self, d, s):
        return json.loads(gzip.decompress((d / "data" / "training" / f"rows_{s}.json.gz").read_bytes()))

    def test_rb_only_moves_rb_once_and_leaves_wr_te_rows(self):
        dest = self.tmp / "arm"
        rep = self.run_compose(dest, ("RB",))
        for s in (2024, 2025):
            src = json.loads(gzip.decompress((self.packs / f"rows_{s}.json.gz").read_bytes()))
            got = self.read(dest, s)
            for a, b in zip(src, got):
                if a["pos"] == "RB":            # moved exactly once, by (on - off)
                    self.assertAlmostEqual(b["vol"], round(a["vol"] + 1.0, 3), places=9)
                    self.assertAlmostEqual(b["share"], round(a["share"] + 0.1, 3), places=9)
                else:                           # WR/TE (already moved) and QB: the source row, byte for byte
                    self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))
            self.assertEqual(rep["seasons"][s]["rows_changed_outside_pack_pos"], 0)
            self.assertEqual(rep["seasons"][s]["moved_by_pos"], {"RB": 2})
        for w in (2, 3):                        # the current season: whole on rows at all three, off elsewhere
            cur = json.loads((dest / ".cache" / f"matrix_rows_2026_{w:02d}.json").read_text())
            self.assertEqual(cur, [r if r["pos"] != "QB" else o for r, o in zip(regen(2026, w, 1.0), regen(2026, w, 0.0))])

    def test_default_moves_every_switched_position(self):
        """The 23 Dec use (packs from before the split): PACK_POS defaults to POS, so WR/TE would move again here; the
        test pins that the default is what the 6th argument exists to avoid."""
        dest = self.tmp / "armdef"
        self.run_compose(dest, None)
        src = json.loads(gzip.decompress((self.packs / "rows_2025.json.gz").read_bytes()))
        got = self.read(dest, 2025)
        wr = [(a, b) for a, b in zip(src, got) if a["pos"] == "WR"]
        self.assertTrue(all(abs(b["vol"] - a["vol"] - 1.0) < 1e-3 for a, b in wr))

    def test_pack_positions_must_be_switched_and_the_tree_s_packs_are_refused(self):
        with self.assertRaises(AssertionError):
            self.run_compose(self.tmp / "x", ("QB",))
        with self.assertRaises(SystemExit), redirect_stdout(io.StringIO()):
            R.compose(self.off, self.on, self.tmp / "y", ("WR", "TE", "RB"), ROOT / "data" / "training", ("RB",),
                      first=2024, last=2025, current=2026, pack_keys=KEYS)


if __name__ == "__main__":
    unittest.main()
