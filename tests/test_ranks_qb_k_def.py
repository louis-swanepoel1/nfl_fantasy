"""Expert ranks at QB, K and DEF (owner, 13 Dec 2026: "Include ranks in qb, k, and def", added without an adoption
test; reports/ranks_qb_k_def.md). The same reader as RB/WR/TE (own_model.add_ecr: the latest scrape dated strictly
before his game's date), the same inputs (weekly, rest of season, preseason) and the same 3-day freshness gate as
RB/WR (RANK_GATED_POS): a stale scrape or none serves the rank-free number exactly. Nothing shows a rank on the page.
Breaking any of it must fail here."""
import copy
import math
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import own_model as OM  # noqa: E402
from test_own_model import synth  # noqa: E402

POS = ("QB", "K", "DEF")


def poisoned(rows, seed=7):
    rnd = random.Random(seed)
    out = copy.deepcopy(rows)
    for r in out:
        for k in OM.RANK_FIELDS:
            if r.get(k) is not None:
                r[k] = rnd.uniform(-50, 50)
    return out


class Wiring(unittest.TestCase):
    def test_inputs_and_gate(self):
        for pos in POS:
            self.assertTrue(set(OM._ECR) <= set(OM.FEATURES[pos]), pos)
            self.assertIn(pos, OM.RANK_GATED_POS)
            self.assertIn(pos, OM.ECR_POS)
            self.assertFalse(OM.RANK_FIELDS & set(OM.rank_free(pos)), pos)
            self.assertTrue((OM.RANK_FIELDS & set(OM.FEATURES[pos])) <= OM.NEEDS, pos)
        self.assertNotIn("TE", OM.RANK_GATED_POS)
        self.assertEqual(OM.FIELDS_VERSION, 15)          # no bump: RB/WR/TE rows and the Blend's exports unchanged


class Gate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rows = synth(seasons=(2024, 2025))
        cls.tr = [r for r in rows if r["season"] < 2025 or r["week"] < 8]
        cls.test = [r for r in rows if r["season"] == 2025 and r["week"] == 8 and r["played"]]
        cls.om = OM.OwnModels(cls.tr, 2025)

    def rows(self, pos):
        rs = [r for r in self.test if r["pos"] == pos]
        self.assertTrue(rs, pos)
        return rs

    def test_fresh_ranks_move_the_number(self):
        for pos in POS:
            rows = self.rows(pos)
            for age in (1, 2, 3):
                fresh = [dict(r, **{OM.ECR_AGE: age}) for r in rows]
                for r in fresh:
                    self.assertTrue(OM.uses_ranks(r), (pos, age))
                    self.assertIs(self.om.model_for(r), self.om.model(pos))
                moved = sum(abs(self.om.predict(r)[0] - self.om.predict(q)[0]) > 0.01
                            for r, q in zip(fresh, poisoned(fresh)))
                self.assertGreater(moved, len(rows) // 2, (pos, age))

    def test_stale_scrape_serves_the_rank_free_number_exactly(self):
        for pos in POS:
            for age in (0, 4, 5, 7, 10, None):
                stale = [dict(r, **{OM.ECR_AGE: age}) for r in self.rows(pos)]
                for r, q in zip(stale, poisoned(stale)):
                    bare = {k: v for k, v in r.items() if k not in OM.RANK_FIELDS}
                    self.assertFalse(OM.rank_fresh(r), (pos, age))
                    self.assertIs(self.om.model_for(r), self.om.model(pos, without_needs=True))
                    self.assertEqual(self.om.predict(r), self.om.predict(q))
                    self.assertEqual(self.om.predict(r), self.om.predict(bare))
                    self.assertEqual(self.om.mean_value(r), self.om.mean_value(q))
                    self.assertFalse([c for c in self.om.predict(q)[1] if c["factor"] in OM.RANK_FIELDS])

    def test_row_without_ranks_runs_rank_free(self):
        for pos in POS:
            for r in self.rows(pos):
                bare = {k: v for k, v in r.items() if k not in OM.RANK_FIELDS and k != OM.ECR_AGE}
                nulls = dict(r, **dict.fromkeys(OM.RANK_FIELDS), **{OM.ECR_AGE: None})
                part = dict(r, ecr_pre_l=None)            # one NEEDS input missing (e.g. no preseason page)
                for x in (bare, nulls, part):
                    self.assertIs(self.om.model_for(x), self.om.model(pos, without_needs=True))
                self.assertEqual(self.om.predict(bare), self.om.predict(nulls))

    def test_no_ranked_training_rows_falls_back(self):
        tr = [dict(r, **dict.fromkeys(OM.RANK_FIELDS)) if r["pos"] in POS else r for r in self.tr]
        om = OM.OwnModels(tr, 2025)
        for pos in POS:
            r = dict(self.rows(pos)[0], **{OM.ECR_AGE: 2})
            self.assertEqual(om.model(pos), {})
            self.assertIs(om.model_for(r), om.model(pos, without_needs=True))
            self.assertIsNotNone(om.predict(r)[0])


class Reader(unittest.TestCase):
    def ecr(self):
        import ecr_hist as EH
        rows = []
        for d, ranks in (("2026-11-20", {"q1": 1.0, "q2": 2.0, "k1": 3.0, "k2": 1.0}),
                         ("2026-11-27", {"q1": 2.0, "q2": 1.0, "k1": 1.0, "k2": 2.0})):
            for i, e in ranks.items():
                page = "/nfl/rankings/qb.php" if i.startswith("q") else "/nfl/rankings/k.php"
                rows.append({"fp_page": page, "id": i, "ecr": str(e), "scrape_date": d})
            for team, e in (("LAR", 1.0 if d < "2026-11-25" else 2.0), ("KC", 2.0 if d < "2026-11-25" else 1.0)):
                rows.append({"fp_page": "/nfl/rankings/dst.php", "id": f"T:{team}", "ecr": str(e),
                             "scrape_date": d, "pos": "DST", "player": team, "tm": team})
        p = EH.pack_rows(rows, {2026: "2026-09-10"})
        return EH.ECR(p, {"q1": "s_q1", "q2": "s_q2", "k1": "s_k1", "k2": "s_k2"})

    def row(self, pos, sid, day, team="T0"):
        return {"pos": pos, "season": 2026, "week": 12, "team": team, "sleeper_id": sid, "gameday": day, "om_g": 8}

    def test_game_day_scrape_never_read_and_gate(self):
        e = self.ecr()
        for pos, sid, old, new in (("QB", "s_q1", 1, 2), ("K", "s_k1", 2, 1)):
            r = self.row(pos, sid, "2026-11-27")        # game-day scrape (11-27) not read: 11-20's, a week old
            OM.add_ecr([r], None, e)
            self.assertEqual(r[OM.ECR_AGE], 7, pos)
            self.assertAlmostEqual(r["ecr_wk_l"], math.log(old), msg=pos)
            self.assertFalse(OM.rank_fresh(r) or OM.uses_ranks(r), pos)
            r = self.row(pos, sid, "2026-11-29")        # 11-27's, two days before: fresh
            OM.add_ecr([r], None, e)
            self.assertEqual(r[OM.ECR_AGE], 2, pos)
            self.assertAlmostEqual(r["ecr_wk_l"], math.log(new), msg=pos)
            self.assertTrue(OM.rank_fresh(r), pos)
            r = self.row(pos, sid, "2026-11-15")        # before any scrape: no ranks, no age
            OM.add_ecr([r], None, e)
            self.assertIsNone(r["ecr_wk_l"])
            self.assertIsNone(r[OM.ECR_AGE])
            self.assertFalse(OM.uses_ranks(r))

    def test_defense_keyed_by_team_code(self):
        """Sleeper's LAR defense is nflverse's LA, the code the rank history keys DEF by."""
        e = self.ecr()
        r = self.row("DEF", "LAR", "2026-11-29", team="LA")
        OM.add_ecr([r], None, e)
        self.assertEqual(r["ecr_wk_na"], 0.0)
        self.assertAlmostEqual(r["ecr_wk_l"], math.log(2))
        r = self.row("DEF", "KC", "2026-11-29", team="KC")
        OM.add_ecr([r], None, e)
        self.assertAlmostEqual(r["ecr_wk_l"], math.log(1))

    def test_positions_filter_leaves_other_rows(self):
        e = self.ecr()
        wr = {"pos": "WR", "season": 2026, "week": 12, "team": "T0", "sleeper_id": "x", "gameday": "2026-11-29",
              "ecr_wk_l": 99.0, OM.ECR_AGE: 1}
        qb = self.row("QB", "s_q2", "2026-11-29")
        OM.add_ecr([wr, qb], None, e, positions=("QB", "K", "DEF"))
        self.assertEqual((wr["ecr_wk_l"], wr[OM.ECR_AGE]), (99.0, 1))
        self.assertAlmostEqual(qb["ecr_wk_l"], math.log(1))


class Refill(unittest.TestCase):
    def test_ensure_fields_adds_qb_k_def_ranks_without_touching_skill_rows(self):
        """Rows packed or cached before QB/K/DEF read the ranks get them (only them); an RB row keeps its own."""
        import ecr_hist as EH
        e = EH.ECR(EH.pack_rows([{"fp_page": "/nfl/rankings/qb.php", "id": "q", "ecr": "1",
                                  "scrape_date": "2026-11-27"}], {2026: "2026-09-10"}), {"q": "s_q"})

        class Hist:
            gameday = {("T0", 2026, 12): "2026-11-29"}

        rb = {"pos": "RB", "season": 2026, "week": 12, "team": "T0", "sleeper_id": "r",
              OM.FIELDS_VERSION_ROW: OM.FIELDS_VERSION, "om_shr": 5.0}
        rb.update({n: 0.0 for n in OM.FEATURES["RB"]})
        rb.update({"ecr_wk_l": 99.0, OM.ECR_AGE: 1})
        qb = {"pos": "QB", "season": 2026, "week": 12, "team": "T0", "sleeper_id": "s_q", "om_shr": 15.0}
        k = {"pos": "K", "season": 2026, "week": 12, "team": "T0", "sleeper_id": "kk", "om_k_ppa": 3.0}
        d = {"pos": "DEF", "season": 2026, "week": 12, "team": "T0", "sleeper_id": "T0"}
        d.update({n: 0.0 for n in OM._DEFQB})
        OM.set_ecr_source(e)
        try:
            self.assertEqual(OM.ensure_fields([rb, qb, k, d], Hist()), 0)
        finally:
            OM.set_ecr_source(None)
        self.assertEqual((rb["ecr_wk_l"], rb[OM.ECR_AGE]), (99.0, 1))
        self.assertAlmostEqual(qb["ecr_wk_l"], math.log(1))
        self.assertEqual(qb[OM.ECR_AGE], 2)
        self.assertEqual(k["ecr_wk_na"], None)            # no K page in this history: no ranks, rank-free
        self.assertIn(OM.ECR_AGE, d)


class NotOnThePage(unittest.TestCase):
    def test_no_rank_in_the_page_chips(self):
        """The page shows situational groups only (model.ADJ_GROUPS); no rank factor is in one, so a QB/K/DEF
        factor table with ranks adds no chip."""
        import model as M
        self.assertFalse(OM.RANK_FIELDS & {k for ks in M.ADJ_GROUPS.values() for k in ks})
        factors = [{"factor": n, "value": 1.0, "points": 3.0} for n in OM._ECR]
        for pos in POS:
            self.assertEqual(M.adjustments(factors, 15.0, {"pos": pos}), [], pos)


if __name__ == "__main__":
    unittest.main()
