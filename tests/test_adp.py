"""scripts/adp.py: FantasyPros ADP page parser, Sleeper mapping, ADP round and point-in-time lookups (offline)."""
import gzip
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import adp  # noqa: E402

# A hand-made page in the real shape (29 Dec 2026): window.FP.reportConfig with table.rows, and the experts table.
ROWS = [
    {"id": 1001, "rank": 1, "player": {"id": 1001, "name": "Alpha Smith", "team": "SF (8)", "url": "/x.php"},
     "pos": "RB1", "src_79": 1, "avg": 1.4},
    {"id": 1002, "rank": 2, "player": {"id": 1002, "name": "Beta Smith", "team": "LA (6)"}, "pos": "WR1", "avg": 12},
    {"id": 1003, "rank": 3, "player": {"id": 1003, "name": "Marvin Harrison Jr.", "team": "ARI (11)"},
     "pos": "WR2", "avg": 12.1},
    {"id": 1004, "rank": 4, "player": {"id": 1004, "name": "Chris Same", "team": "FA"}, "pos": "TE1", "avg": 56},
    {"id": 1005, "rank": 5, "player": {"id": 1005, "name": "Philadelphia Eagles", "team": "PHI (9)"},
     "pos": "DST1", "avg": 140.5},
    {"id": 1006, "rank": 6, "player": {"id": 1006, "name": "D&#39;Andre Quote", "team": "JAC (7)"},
     "pos": "RB2", "avg": "250"},
    {"id": 1007, "rank": 7, "player": {"id": 1007, "name": "No Adp", "team": "KC (10)"}, "pos": "WR3", "avg": None},
]
CONFIG = {"type": "nfl_adp", "subtitle": "2024 Rankings: Consensus of 3 Sources",
          "table": {"fields": [{"key": "rank"}], "rows": ROWS}}
PAGE = ("<html><head><title>Average Draft Position (ADP) - PPR Leagues 2024 | FantasyPros</title></head><body>"
        '<table id="experts" class="table"><thead><tr><th>Expert</th><th>Site</th><th>Date</th></tr></thead><tbody>'
        "<tr><td><input type=checkbox></td><td>ADP</td><td>ESPN</td><td>9/03</td></tr>"
        "<tr><td><input type=checkbox></td><td>Sleeper ADP</td><td>Sleeper</td><td>9/04</td></tr>"
        "<tr><td><input type=checkbox></td><td>ADP</td><td>NFL.com</td><td>8/02</td></tr>"
        "</tbody></table><script>\n    window.FP = window.FP || {};\n    window.FP.reportConfig = "
        + json.dumps(CONFIG) + ";\n    window.FP.isLoggedIn = false;\n</script></body></html>")
ID_ROWS = [{"fantasypros_id": "1001", "sleeper_id": "S1"}, {"fantasypros_id": "1002", "sleeper_id": "S2"},
           {"fantasypros_id": "9999", "sleeper_id": "NA"}]
SLEEPER = {
    "S1": {"full_name": "Alpha Smith", "position": "RB", "team": "SF"},
    "S2": {"full_name": "Beta Smith", "position": "WR", "team": "LAR"},
    "S3": {"full_name": "Marvin Harrison", "position": "WR", "team": "ARI"},   # Sleeper without the suffix
    "S4": {"full_name": "Chris Same", "position": "TE", "team": "NYJ"},         # two TEs of that name, neither
    "S5": {"full_name": "Chris Same", "position": "TE", "team": "DAL"},         # on the page's team: ambiguous
    "S6": {"full_name": "DAndre Quote", "position": "RB", "team": "JAX"},
    "S7": {"full_name": "Alpha Smith", "position": "WR", "team": "SF"},         # same name, other position
    "PHI": {"full_name": "Philadelphia Eagles", "position": "DEF", "team": "PHI"},
}


class ParseTest(unittest.TestCase):
    def test_rows(self):
        rows = adp.parse(PAGE)
        self.assertEqual([r["name"] for r in rows],
                         ["Alpha Smith", "Beta Smith", "Marvin Harrison Jr.", "Chris Same", "Philadelphia Eagles",
                          "D'Andre Quote"])     # the row without an ADP is left out
        a = rows[0]
        self.assertEqual((a["fp_id"], a["team"], a["pos"], a["pos_rank"], a["adp"], a["overall_rank"]),
                         ("1001", "SF", "RB", 1, 1.4, 1))
        self.assertEqual(rows[1]["team"], "LAR")         # FantasyPros' LA is Sleeper's LAR
        self.assertIsNone(rows[3]["team"])               # free agent
        self.assertEqual((rows[4]["pos"], rows[4]["team"]), ("DEF", "PHI"))
        self.assertEqual((rows[5]["team"], rows[5]["adp"]), ("JAX", 250.0))

    def test_meta(self):
        m = adp.page_meta(PAGE, 2024)
        self.assertEqual(m["snapshot"], "2024-09-04")    # the latest source date
        self.assertEqual([s["site"] for s in m["sources"]], ["ESPN", "Sleeper", "NFL.com"])
        self.assertEqual(m["rows_on_page"], 7)
        self.assertEqual(adp.page_meta("<html></html>", 2024)["snapshot"], None)
        self.assertEqual(adp.parse("<html>no config</html>"), [])

    def test_robots(self):
        self.assertTrue(adp.allowed(adp.URL.format(season=2024)))
        for p in ("/api/v2/x", "/ajax/adp.php", "/json/a", "/xml/b", "/nfl/ranker/c"):
            self.assertFalse(adp.allowed("https://www.fantasypros.com" + p))


class MappingTest(unittest.TestCase):
    def setUp(self):
        self.rows = {r["name"]: r for r in adp.to_sleeper(adp.parse(PAGE), ID_ROWS, SLEEPER)}

    def test_ids(self):
        self.assertEqual((self.rows["Alpha Smith"]["sleeper_id"], self.rows["Alpha Smith"]["match"]), ("S1", "fp_id"))
        self.assertEqual(self.rows["Beta Smith"]["sleeper_id"], "S2")          # shared surname, own id
        self.assertEqual((self.rows["Marvin Harrison Jr."]["sleeper_id"], self.rows["Marvin Harrison Jr."]["match"]),
                         ("S3", "name_team"))                                 # suffix stripped
        self.assertEqual(self.rows["D'Andre Quote"]["sleeper_id"], "S6")       # punctuation, JAC -> JAX
        self.assertIsNone(self.rows["Chris Same"]["sleeper_id"])               # ambiguous: never guessed
        self.assertEqual((self.rows["Philadelphia Eagles"]["sleeper_id"], self.rows["Philadelphia Eagles"]["match"]),
                         ("PHI", "team"))

    def test_name_pos_fallback_needs_one(self):
        r = dict(adp.parse(PAGE)[2], team="NO", fp_id=None)   # traded since: name + position, one fit
        self.assertEqual(adp.to_sleeper([r], [], SLEEPER)[0]["match"], "name_pos")
        r = dict(adp.parse(PAGE)[0], fp_id=None, team="NE")    # Alpha Smith RB: one RB of that name
        self.assertEqual(adp.to_sleeper([r], [], SLEEPER)[0]["sleeper_id"], "S1")

    def test_norm(self):
        self.assertEqual(adp.norm_name("Marvin Harrison Jr."), "marvin harrison")
        self.assertEqual(adp.norm_name("Odell Beckham III"), "odell beckham")
        self.assertEqual(adp.norm_name("Ja'Marr Chase"), "jamarr chase")
        self.assertEqual(adp.norm_name("Amon-Ra St. Brown"), "amonra st brown")

    def test_coverage(self):
        c = adp.coverage(list(self.rows.values()))
        self.assertEqual((c["listed"], c["top"]), (6, 6))
        self.assertAlmostEqual(c["top_mapped"], round(5 / 6, 4))
        self.assertEqual(c["unmapped_top"], ["Chris Same (TE, FA)"])


class RoundTest(unittest.TestCase):
    def test_edges(self):
        self.assertEqual(adp.adp_round(12), 1)
        self.assertEqual(adp.adp_round(12.1), 2)
        self.assertEqual(adp.adp_round(56), 5)
        self.assertEqual(adp.adp_round(250), 17)
        self.assertEqual(adp.adp_round(1), 1)
        self.assertEqual(adp.adp_round(24), 2)
        self.assertEqual(adp.adp_round(56, teams=10), 6)
        self.assertIsNone(adp.adp_round(None))
        self.assertIsNone(adp.adp_round(0))


class PackTest(unittest.TestCase):
    def _pack(self, snap="2024-09-04"):
        rec = adp.season_record(2024, {"url": adp.URL.format(season=2024), "fetched": "2026-12-29T09:00:00Z",
                                       "html": PAGE}, ID_ROWS, SLEEPER)
        rec["snapshot"] = snap
        tmp = Path(tempfile.mkdtemp()) / "p.json.gz"
        adp.pack({2024: rec}, dest=tmp, terms_checked="2026-12-29")
        return adp.load(tmp), rec

    def test_record(self):
        _, rec = self._pack()
        self.assertFalse(rec["usable"])                 # 6 rows, not 200
        self.assertEqual(rec["url"], "https://www.fantasypros.com/nfl/adp/ppr-overall.php?year=2024")
        self.assertEqual(len(rec["rows"]), 6)
        self.assertIn(None, [r["sleeper_id"] for r in rec["rows"]])   # unmapped rows kept

    def test_lookup_point_in_time(self):
        h, _ = self._pack()
        self.assertEqual(h.seasons(), [2024])
        r = h.lookup(2024, "S3")
        self.assertEqual((r["adp"], r["snapshot"], r["url"][-9:]), (12.1, "2024-09-04", "year=2024"))
        self.assertIsNotNone(h.lookup(2024, "S3", before="2024-09-05"))
        self.assertIsNone(h.lookup(2024, "S3", before="2024-09-04"))   # dated on `before`: refused
        self.assertIsNone(h.lookup(2024, "S3", before="2024-09-01"))   # dated after: refused
        self.assertIsNone(h.lookup(2023, "S3"))
        self.assertIsNone(h.lookup(2024, "nobody"))

    def test_undated_snapshot_never_passes_before(self):
        h, _ = self._pack(snap="final draft-season ADP, fetched 2026-12-29")
        self.assertIsNotNone(h.lookup(2024, "S3"))
        self.assertIsNone(h.lookup(2024, "S3", before="2030-01-01"))

    def test_committed_pack(self):
        h = adp.load(adp.PACK)
        self.assertIsNotNone(h)
        d = h.data
        self.assertEqual(d["source"], adp.SOURCE)
        self.assertTrue(d["terms_checked"])
        for s, rec in d["seasons"].items():             # every packed row carries its season's URL and date
            self.assertTrue(rec["url"] and rec["snapshot"] and "coverage" in rec)
        if not d["seasons"]:                            # nothing usable: the reason and the probes are recorded
            self.assertFalse(d["scorable"])
            self.assertTrue(d["reason"])
            for s, p in d["probes"].items():
                self.assertTrue(p["url"].endswith(f"year={s}"))
                self.assertIn("rows_on_page", p)

    def test_fetch_cached_and_polite(self):
        calls, slept = [], []

        class Resp:
            def __init__(self, body):
                self.body = body

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self):
                return self.body

        def opener(req, timeout=0):
            calls.append(req.full_url)
            self.assertEqual(req.get_header("User-agent"), adp.USER_AGENT)
            return Resp(PAGE.encode())

        d = Path(tempfile.mkdtemp())
        adp._last_request[0] = 0.0
        clock = iter([1.0, 1.0, 2.0, 2.0]).__next__
        a = adp.fetch(2024, cache_dir=d, opener=opener, sleep=slept.append, clock=clock)
        b = adp.fetch(2024, cache_dir=d, opener=opener, sleep=slept.append, clock=clock)
        self.assertEqual(len(calls), 1)                 # the second read comes from the cache
        self.assertEqual(a["html"], b["html"])
        adp.fetch(2025, cache_dir=d, opener=opener, sleep=slept.append, clock=clock)
        self.assertEqual(len(calls), 2)
        self.assertTrue(slept and slept[-1] >= adp.CRAWL_DELAY - 1.0 - 1e-9)   # waited out the crawl delay
        with gzip.open(d / "ppr_overall_2024.json.gz", "rt") as f:
            self.assertEqual(json.load(f)["url"], adp.URL.format(season=2024))


if __name__ == "__main__":
    unittest.main()
