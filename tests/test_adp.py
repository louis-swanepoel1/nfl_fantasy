"""scripts/adp.py: FantasyPros ADP page parser, Sleeper mapping, ADP round and point-in-time lookups (offline)."""
import gzip
import json
import sys
import tempfile
import unittest
from unittest import mock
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


# ---------------------------------------------------------------------------------------------------------------
# Round 2: the experts' price on every keeper row (adp.live, adp.attach, adp.price_line). Display only.
import copy  # noqa: E402
from datetime import datetime as _dt, timezone as _tz  # noqa: E402

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _page(season: int, n_rows: int, n_sources: int, dates=("2/10", "2/14")) -> str:
    rows = [{"id": 5000 + i, "rank": i, "player": {"id": 5000 + i, "name": f"Player {i}", "team": "KC (10)"},
             "pos": f"WR{i}", "avg": float(i) + 0.37} for i in range(1, n_rows + 1)]
    cfg = {"type": "nfl_adp", "subtitle": f"{season} Rankings: Consensus of {n_sources} Sources",
           "table": {"rows": rows}}
    experts = "".join(f"<tr><td>x</td><td>ADP</td><td>Site{i}</td><td>{d}</td></tr>" for i, d in enumerate(dates))
    return (f"<html><head><title>ADP - PPR Leagues {season} | FantasyPros</title></head><body>"
            f'<table id="experts"><tbody>{experts}</tbody></table><script>window.FP.reportConfig = '
            + json.dumps(cfg) + ";\n</script></body></html>")


BIG_IDS = [{"fantasypros_id": str(5000 + i), "sleeper_id": f"P{i}"} for i in range(1, 260)]


def _utc(s: str):
    return _dt.fromisoformat(s.replace("Z", "+00:00")).astimezone(_tz.utc)


class FakeNet:
    """An opener that serves one page and counts requests; a fake monotonic clock and sleep."""

    def __init__(self, page=None, exc=None):
        self.page, self.exc, self.urls, self.t, self.slept = page, exc, [], 1000.0, []

    def opener(self, req, timeout=None):  # noqa: ARG002
        self.urls.append(req.full_url)
        if self.exc:
            raise self.exc
        body = self.page.encode()

        class Resp:
            def __enter__(s):
                return s

            def __exit__(s, *a):
                return False

            def read(s):
                return body
        return Resp()

    def clock(self):
        return self.t

    def sleep(self, s):
        self.slept.append(s)
        self.t += s


class PriceLine(unittest.TestCase):
    def test_round_from_team_count_and_cap(self):
        self.assertEqual(adp.price_round(56, 12), 5)
        self.assertEqual(adp.price_round(56, 10), 6)
        self.assertEqual(adp.price_round(56, 14), 4)
        self.assertEqual(adp.price_round(60, 12), 5)          # 60 / 12 = 5 exactly: still the 5th
        self.assertEqual(adp.price_round(60.5, 12), 6)
        self.assertEqual(adp.price_round(204, 12), 17)        # the last round of 17
        self.assertIsNone(adp.price_round(204.5, 12))         # past 17 rounds: undrafted
        self.assertEqual(adp.price_round(170, 12, rounds=15), 15)
        self.assertIsNone(adp.price_round(181, 12, rounds=15))   # the league's own draft length caps it
        self.assertIsNone(adp.price_round(None, 12))

    def test_lines(self):
        L = adp.price_line
        self.assertEqual(L(5, 6), "Experts: 5th-round price · costs a 6th")
        self.assertEqual(L(5, 7), "Experts: 5th-round price · costs a 7th")      # the owner's Bryant, ADP 56
        self.assertEqual(L(11, 8), "Experts: 11th-round price · costs an 8th")
        self.assertEqual(L(5, 6, "needs"), "Experts: 5th-round price · costs a 6th you'd need back")
        self.assertEqual(L(1, None, "cant"), "Experts: 1st-round price · can't be kept")
        self.assertEqual(L(None, 7), "Experts: undrafted · costs a 7th")
        self.assertEqual(L(5, 6, stale_as_of="2027-02-14"), "Experts 14 Feb: 5th-round price · costs a 6th")
        for args in ((17, 11, "needs", "2027-02-14"), (None, 11, "needs", "2027-12-31"), (3, None, "cant", None)):
            s = L(*args)
            self.assertLessEqual(len(s), 140)
            self.assertEqual(s.count(". "), 0)
            self.assertNotIn("slot", s.lower())
            for w in ("bargain", "worth", "steal"):
                self.assertNotIn(w, s.lower())


class Published(unittest.TestCase):
    def test_2027_zero_sources_is_not_yet(self):
        page = (FIXTURES / "adp_2027_0sources.html").read_text()
        r = adp.classify(page, 2027, [], {})
        self.assertEqual(r["state"], "not_yet")
        self.assertIsNone(r["warning"])
        self.assertEqual(r["rows"], {})

    def test_zero_sources_with_full_rows_is_not_yet(self):
        # A page that says 0 sources is refused on the count alone, whatever else it shows.
        r = adp.classify(_page(2027, 210, 0), 2027, BIG_IDS, {})
        self.assertEqual(r["state"], "not_yet")
        self.assertIsNone(r["warning"])
        self.assertEqual(r["rows"], {})

    def test_five_rows_with_sources_fails_with_warning(self):
        r = adp.classify(_page(2027, 5, 4), 2027, BIG_IDS, {})
        self.assertEqual(r["state"], "failed")
        self.assertTrue(r["warning"].startswith("Experts' keeper prices couldn't be read today"))

    def test_full_page_is_ok(self):
        r = adp.classify(_page(2027, 210, 4), 2027, BIG_IDS, {})
        self.assertEqual(r["state"], "ok")
        self.assertEqual((r["sources"], r["as_of"], len(r["rows"])), (4, "2027-02-14", 210))
        self.assertEqual(r["rows"]["P56"], 56.37)

    def test_other_season_page_is_not_published(self):
        self.assertEqual(adp.classify(_page(2026, 210, 5), 2027, BIG_IDS, {})["state"], "not_yet")

    def test_unreadable_page_fails(self):
        self.assertEqual(adp.classify("<html>nothing here</html>", 2027, [], {})["state"], "failed")


class Live(unittest.TestCase):
    def setUp(self):
        adp._last_request[0] = 0.0
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_live(self, net, when, **kw):
        return adp.live(2027, _utc(when), cache_dir=self.dir, opener=net.opener, sleep=net.sleep, clock=net.clock,
                        id_rows=BIG_IDS, players={}, **kw)

    def test_once_a_sast_day(self):
        net = FakeNet((FIXTURES / "adp_2027_0sources.html").read_text())
        a = self.run_live(net, "2027-01-05T06:00:00Z")
        b = self.run_live(net, "2027-01-05T20:00:00Z")           # 22:00 SAST: the same SAST day
        self.assertEqual(len(net.urls), 1)
        self.assertTrue(a["fetched_now"])
        self.assertFalse(b["fetched_now"])
        self.assertEqual(b["state"], "not_yet")
        self.run_live(net, "2027-01-05T22:30:00Z")               # 00:30 SAST on the 6th: a new SAST day
        self.assertEqual(len(net.urls), 2)
        self.run_live(net, "2027-01-06T12:00:00Z")
        self.assertEqual(len(net.urls), 2)
        self.assertTrue(all(u == adp.URL.format(season=2027) for u in net.urls))

    def test_across_sast_midnight(self):
        net = FakeNet((FIXTURES / "adp_2027_0sources.html").read_text())
        self.run_live(net, "2027-01-07T21:30:00Z")               # 23:30 SAST on the 7th
        self.run_live(net, "2027-01-07T22:30:00Z")               # 00:30 SAST on the 8th (UTC still the 7th)
        self.assertEqual(len(net.urls), 2)

    def test_five_seconds_between_requests(self):
        net = FakeNet((FIXTURES / "adp_2027_0sources.html").read_text())
        self.run_live(net, "2027-01-05T06:00:00Z")
        net.t += 1.0
        self.run_live(net, "2027-01-06T06:00:00Z")
        self.assertEqual(len(net.slept), 1)
        self.assertAlmostEqual(net.slept[0], 4.0)

    def test_fast_build_reads_cache_only(self):
        net = FakeNet(_page(2027, 210, 4))
        r = self.run_live(net, "2027-02-15T06:00:00Z", fast=True)
        self.assertEqual(net.urls, [])
        self.assertFalse(r["fetched_now"])
        self.assertIsNone(r["warning"])
        self.run_live(net, "2027-02-15T06:00:00Z")
        r = self.run_live(net, "2027-02-16T06:00:00Z", fast=True)
        self.assertEqual(len(net.urls), 1)
        self.assertEqual(r["state"], "ok")

    def test_raising_opener_fails_softly_and_keeps_the_last_list(self):
        net = FakeNet(_page(2027, 210, 4))
        self.assertEqual(self.run_live(net, "2027-02-15T06:00:00Z")["state"], "ok")
        bad = FakeNet(exc=OSError("network down"))
        r = self.run_live(bad, "2027-02-16T06:00:00Z")
        self.assertEqual(r["state"], "failed")
        self.assertIn("couldn't be read today", r["warning"])
        self.assertEqual(r["as_of"], "2027-02-14")               # the cached list's date
        self.assertEqual(r["rows"]["P56"], 56.37)
        self.assertEqual(adp.signal(r)["rows"], {})              # the ledger keeps what this fetch read
        none = tempfile.TemporaryDirectory()
        r2 = adp.live(2027, _utc("2027-02-16T06:00:00Z"), cache_dir=Path(none.name), opener=bad.opener,
                      sleep=bad.sleep, clock=bad.clock, id_rows=[], players={})
        none.cleanup()
        self.assertEqual((r2["state"], r2["rows"]), ("failed", {}))

    def test_signal_only_when_fetched(self):
        net = FakeNet(_page(2027, 210, 4))
        s = adp.signal(self.run_live(net, "2027-02-15T06:00:00Z"))
        self.assertEqual((s["season"], s["state"], s["sources"], s["n_rows"], s["as_of"]), (2027, "ok", 4, 210,
                                                                                          "2027-02-14"))
        self.assertEqual(s["rows"]["P56"], 56.37)
        self.assertIsNone(adp.signal(self.run_live(net, "2027-02-15T09:00:00Z")))

    def test_never_a_disallowed_path(self):
        with mock.patch.object(adp, "URL", "https://www.fantasypros.com/api/adp?year={season}"):
            net = FakeNet(_page(2027, 210, 4))
            r = self.run_live(net, "2027-02-15T06:00:00Z")
        self.assertEqual(net.urls, [])
        self.assertEqual(r["state"], "failed")


def _board():
    return {"keepers": {
        "season": 2027,
        "mine": [{"id": "P56", "pos": "WR", "keep_round": 7, "cost_round": 7, "keepable": True, "value": 20.0},
                 {"id": "P30", "pos": "RB", "keep_round": 6, "cost_round": None, "keepable": False,
                  "needs_pick": 6, "value": 5.0},
                 {"id": "P5", "pos": "RB", "keep_round": None, "cost_round": None, "keepable": False,
                  "value": None},
                 {"id": "X1", "pos": "TE", "keep_round": 7, "cost_round": 7, "keepable": True, "value": 1.0},
                 {"id": "P100", "pos": "K", "keep_round": None, "cost_round": None, "keepable": False}],
        "gamble": [{"id": "P119", "pos": "WR", "round": 10, "src": "fa"}],
        "league": [{"roster_id": 4, "best": [{"id": "P20", "pos": "QB", "cost_round": 3, "round": 3}],
                    "surplus": [{"id": "P21", "pos": "TE", "cost_round": 4, "round": 4}]}],
        "surplus": [{"roster_id": 4, "players": [{"id": "P21", "pos": "TE", "cost_round": 4, "round": 4}]}]},
        "waivers": {"targets": [{"player_id": "P131", "pos": "WR",
                                 "keeper": {"round": 10, "keepable": True, "needs_pick": None, "value": 3.0}},
                                {"player_id": "DAL", "pos": "DEF", "keeper": {"round": None}}],
                    "keeper_stash": {"rows": [{"id": "P148", "pos": "RB", "round": 7}]}}}


OK_LIVE = {"state": "ok", "season": 2027, "as_of": "2027-02-14", "rows": {f"P{i}": i + 0.37 for i in range(1, 211)},
           "warning": None}


class Attach(unittest.TestCase):
    def test_every_keeper_row_and_the_lines(self):
        b = _board()
        adp.attach(b, OK_LIVE, teams=12, rounds=17)
        k = b["keepers"]
        m = {x["id"]: x for x in k["mine"]}
        self.assertEqual(m["P56"]["adp"]["line"], "Experts: 5th-round price · costs a 7th")
        self.assertEqual((m["P56"]["adp"]["round"], m["P56"]["adp"]["cost_round"], m["P56"]["adp"]["gap"]), (5, 7, 2))
        self.assertEqual(m["P56"]["adp"]["adp"], 56.37)          # the ledger's copy keeps the number
        self.assertEqual(m["P30"]["adp"]["line"], "Experts: 3rd-round price · costs a 6th you'd need back")
        self.assertEqual(m["P5"]["adp"]["line"], "Experts: 1st-round price · can't be kept")
        self.assertEqual(m["X1"]["adp"]["line"], "Experts: undrafted · costs a 7th")
        self.assertIsNone(m["X1"]["adp"]["gap"])
        self.assertNotIn("adp", m["P100"])                        # K and DEF: nothing
        self.assertEqual(k["gamble"][0]["adp"]["line"], "Experts: 10th-round price · costs a 10th")
        self.assertEqual(k["league"][0]["best"][0]["adp"]["line"], "Experts: 2nd-round price · costs a 3rd")
        self.assertIn("adp", k["league"][0]["surplus"][0])
        self.assertIn("adp", k["surplus"][0]["players"][0])
        t = b["waivers"]["targets"]
        self.assertEqual(t[0]["keeper"]["adp"]["line"], "Experts: 11th-round price · costs a 10th")
        self.assertNotIn("adp", t[1]["keeper"])
        self.assertEqual(b["waivers"]["keeper_stash"]["rows"][0]["adp"]["line"],
                         "Experts: 13th-round price · costs a 7th")
        self.assertIsNone(k["adp_note"])

    def test_not_yet_and_failed(self):
        for live, note in (({"state": "not_yet", "rows": {}, "as_of": None}, "Experts' prices from February."),
                           ({"state": "failed", "rows": {}, "as_of": None}, "Experts' prices couldn't be read today."),
                           (None, "Experts' prices couldn't be read today.")):
            b = _board()
            adp.attach(b, live, teams=12, rounds=17)
            self.assertEqual(b["keepers"]["adp_note"], note)
            m = {x["id"]: x for x in b["keepers"]["mine"]}
            self.assertIsNone(m["P56"]["adp"]["line"])
            self.assertIsNone(m["P56"]["adp"]["round"])
            self.assertEqual(m["P56"]["adp"]["state"], (live or {}).get("state", "failed"))

    def test_failed_with_a_cached_list_dates_the_line(self):
        b = _board()
        adp.attach(b, dict(OK_LIVE, state="failed", warning="x"), teams=12, rounds=17)
        m = {x["id"]: x for x in b["keepers"]["mine"]}
        self.assertEqual(m["P56"]["adp"]["line"], "Experts 14 Feb: 5th-round price · costs a 7th")
        self.assertIsNone(b["keepers"]["adp_note"])

    def test_team_count_read_not_fixed(self):
        b = _board()
        adp.attach(b, OK_LIVE, teams=10, rounds=17)
        self.assertEqual(b["keepers"]["mine"][0]["adp"]["line"], "Experts: 6th-round price · costs a 7th")

    def test_attach_changes_nothing_else(self):
        b = _board()
        before = copy.deepcopy(b)
        adp.attach(b, OK_LIVE, teams=12, rounds=17)

        def scrub(o):
            if isinstance(o, dict):
                return {k: scrub(v) for k, v in o.items() if k not in ("adp", "adp_note")}
            if isinstance(o, list):
                return [scrub(v) for v in o]
            return o
        self.assertEqual(scrub(b), before)
