"""Offline tests for written player news (scripts/news_text.py) and its ledger record.
Synthetic news items only; no network."""
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import ledger  # noqa: E402
import news_text as NT  # noqa: E402


def ms(iso: str) -> int:
    return int(datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp() * 1000)


def item(title, desc, published, source="rotowire", key="1", url=None):
    return {"metadata": {"title": title, "description": desc, "topic_id": "t" + key, **({"url": url} if url else {})},
            "source": source, "source_key": key, "player_id": "p1", "published": ms(published), "sport": "nfl"}


def state(upd, dco=1, status=None):
    """A news-state row in ledger.NEWS_FIELDS order."""
    row = dict.fromkeys(ledger.NEWS_FIELDS)
    row.update(news_updated=upd, depth_chart_order=dco, injury_status=status, team="ARI")
    return [row[k] for k in ledger.NEWS_FIELDS]


class Rules(unittest.TestCase):
    def x(self, text, name="Tyler Allgeier"):
        return NT.extract(text, name)

    def test_role_phrases(self):
        self.assertIn("start", self.x("Allgeier is slated to work as Arizona's No. 1 running back Sunday."))
        self.assertIn("lead", self.x("Allgeier is set to handle the bulk of the carries."))
        self.assertIn("split", self.x("Allgeier will split carries with Conner."))
        self.assertIn("limited", self.x("Allgeier will be on a snap count in his first game back."))
        self.assertIn("promoted", self.x("Allgeier could see more work with Love out."))
        self.assertIn("demoted", self.x("The Cardinals waived Allgeier on Tuesday."))

    def test_teammate_clause_is_not_his(self):
        text = ("Allgeier is slated to work as Arizona's No. 1 running back beginning with Sunday's game "
                "after Jeremiyah Love (ankle) was placed on injured reserve.")
        self.assertEqual(self.x(text), {"start"})
        self.assertEqual(NT.extract(text, "Jeremiyah Love"), {"out"})   # the same sentence, read for Love

    def test_negation(self):
        got = self.x("Allgeier is not expected to start Sunday, and he will split carries with Love.")
        self.assertIn("no_start", got)
        self.assertNotIn("start", got)
        self.assertIn("split", got)
        self.assertEqual(self.x("Allgeier (ankle) isn't in line to play Sunday."), {"out"})

    def test_practice_masks_role_and_status_words(self):
        self.assertEqual(self.x("Allgeier was a limited participant at Wednesday's practice."), {"prac_limited"})
        self.assertEqual(self.x("Allgeier was a full participant in practice Thursday."), {"prac_full"})
        self.assertEqual(self.x("Allgeier did not practice Wednesday. He was limited Thursday and is listed as "
                                "questionable."), {"prac_dnp", "prac_limited", "questionable"})
        # in-game injury is not a game status
        self.assertEqual(self.x("Allgeier (ankle) is questionable to return to Sunday's game."), {"hurt"})

    def test_recap_and_kick_returns(self):
        got = self.x("Allgeier rushed 21 times for 83 yards and caught one pass for 13 yards in Sunday's loss.")
        self.assertEqual(got, {"recap"})
        self.assertNotIn("return", self.x("Allgeier will return kicks Sunday."))

    def test_rotowire_title_gets_the_player_as_subject(self):
        r = NT.parse_item(item("Tyler Allgeier - Splits workload in Week 11 loss",
                               "Allgeier carried the ball seven times for 23 yards.", "2026-11-22T23:47:51Z"),
                          "Tyler Allgeier")
        self.assertEqual(r["signals"], ["recap", "split"])
        self.assertEqual(r["published"], "2026-11-22T23:47:51Z")
        self.assertEqual(r["key"], "rotowire:1")
        self.assertNotIn("description", r)   # the text is dropped
        self.assertNotIn("title", r)

    def test_bad_item_is_skipped(self):
        self.assertIsNone(NT.parse_item({"metadata": {"title": "x"}, "published": None}))


class Collector(unittest.TestCase):
    players = {"a": {"position": "RB", "full_name": "Tyler Allgeier"},
               "b": {"position": "WR", "full_name": "Bo Deep"},
               "c": {"position": "K", "full_name": "Kick Er"},
               "d": {"position": "TE", "full_name": "Tee Hurt"}}

    def test_due_filters_and_orders(self):
        news = {"a": state(300, 1), "b": state(200, 6), "c": state(400, 1), "d": state(100, 5, "Questionable")}
        self.assertEqual(NT.due(news, self.players, {}), ["a", "d"])      # b too deep, c a kicker
        self.assertEqual(NT.due(news, self.players, {"a": 300}), ["d"])   # a polled at this timestamp
        self.assertEqual(NT.due(news, self.players, {}, cap=1), ["a"])    # newest first

    def test_collect_polls_parses_and_records_state(self):
        news = {"a": state(300, 1), "d": state(100, 5, "Questionable")}
        calls = []

        def fetch(url):
            calls.append(url)
            if "/d/" in url:
                raise OSError("blip")
            return [item("Tyler Allgeier - In line to start", "Allgeier is expected to start Sunday.",
                         "2026-12-02T18:00:00Z", key="9")]
        got = NT.collect(news, self.players, {}, fetch=fetch, pause=0,
                         now=datetime(2026, 12, 2, 19, 10, tzinfo=timezone.utc))
        self.assertEqual(len(calls), 2)
        self.assertEqual(got["items"]["a"][0]["signals"], ["start"])
        self.assertEqual(got["polled"], {"a": 300})     # d failed: polled again next build
        self.assertEqual(got["errors"], 1)
        self.assertEqual(got["fetched_at"], "2026-12-02T19:10:00Z")
        self.assertEqual(got["rules"], NT.RULES_VERSION)


class LedgerAndFeatures(unittest.TestCase):
    def sig(self, at, items, polled):
        return {"season": 2026, "week": 13,
                "news_text": {"fetched_at": at, "items": items, "polled": polled, "rules": 1}}

    def test_recorded_once_with_first_seen_and_read_point_in_time(self):
        it1 = {"key": "rotowire:1", "published": "2026-12-02T18:00:00Z", "signals": ["split"], "url": None}
        it2 = {"key": "rotoballer:2", "published": "2026-12-05T17:00:00Z", "signals": ["lead", "start"],
               "url": "https://example.org/n"}
        with tempfile.TemporaryDirectory() as d:
            ledger.update_signals(self.sig("2026-12-02T19:10:00Z", {"a": [it1]}, {"a": 1}), Path(d))
            # the next poll sees both: it1 keeps its first sighting
            ledger.update_signals(self.sig("2026-12-05T19:10:00Z", {"a": [it2, it1]}, {"a": 2}), Path(d))
            rec = ledger.load_signals(Path(d), 2026, 13)
            rows = rec["news_text"]["a"]
            self.assertEqual([(e[0], e[2]) for e in rows], [("2026-12-02T19:10:00Z", "rotowire:1"),
                                                            ("2026-12-05T19:10:00Z", "rotoballer:2")])
            self.assertEqual(rec["news_text_polled"], {"a": 2})
            self.assertEqual(ledger.news_text_polled_state(Path(d), 2026, 14), {"a": 2})   # last week's file
            self.assertEqual(len(ledger.news_text_entries(Path(d), 2026, 14, "a")), 2)

            # Sunday 18:00 UTC kickoff, previous game a week before: both items count; the latest
            # role item says lead.
            f = NT.features(rows, "2026-12-06T18:00:00Z", "2026-11-29T18:00:00Z")
            self.assertEqual((f["nt_n"], f["nt_split"], f["nt_lead"], f["nt_role"]), (2, 1, 1, 1))
            # Thursday night: the Saturday item isn't known yet
            f = NT.features(rows, "2026-12-04T01:15:00Z", "2026-11-27T01:15:00Z")
            self.assertEqual((f["nt_n"], f["nt_lead"], f["nt_role"]), (1, 0, -1))
            # published before kickoff but first seen after it: not usable
            late = [["2026-12-06T19:00:00Z", "2026-12-06T17:00:00Z", "k", ["out"], None]]
            self.assertEqual(NT.features(late, "2026-12-06T18:00:00Z")["nt_n"], 0)
            # the page's latest line: no text, a link
            ln = NT.latest_line(rows, "2026-12-06T00:00:00Z")
            self.assertEqual((ln["source"], ln["signals"], ln["url"]), ("rotoballer", ["lead", "start"],
                                                                        "https://example.org/n"))
            self.assertIsNone(NT.latest_line(rows, "2026-12-01T00:00:00Z"))

    def test_availability_takes_the_latest_cautious_reading(self):
        rows = [["2026-12-03T00:00:00Z", "2026-12-02T23:00:00Z", "k1", ["prac_dnp"], None],
                ["2026-12-05T00:00:00Z", "2026-12-04T23:00:00Z", "k2", ["prac_full", "questionable"], None]]
        f = NT.features(rows, "2026-12-06T18:00:00Z")
        self.assertEqual(f["nt_avail"], -0.5)
        self.assertEqual(f["nt_prac_dnp"], 1)

    def test_live_without_a_ledger_polls_from_scratch(self):
        got = NT.live({"a": state(5)}, {"a": {"position": "RB", "full_name": "A B"}}, None, 2026, 13,
                      fetch=lambda url: [], pause=0)
        self.assertEqual(got["polled"], {"a": 5})
        self.assertEqual(got["items"], {})


if __name__ == "__main__":
    unittest.main()
