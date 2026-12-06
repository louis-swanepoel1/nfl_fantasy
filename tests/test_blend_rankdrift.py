"""The blend's full and fast builds serve the same numbers from the same inputs, and a game that has kicked off keeps
its pre-kickoff number (rankdrift round, 6 Dec 2026; reports/rankdrift_round.md). Standard library only, no
network: tests/test_blend_live.py's synthetic exports, rows and values.

Root cause covered: a build's `now` is its start, the live rank file is fetched during the build, and the file's
sighting was its latest fetch, so the full build that fetched a scrape couldn't see it while the fast build half an
hour later could (RB's 3-day gate then flipped every back's recipe, TE's rank moved)."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import blend_live as BL  # noqa: E402
import blend_model as BM  # noqa: E402
import ecr_hist as H  # noqa: E402
import model  # noqa: E402
from test_blend_live import POS_OF, S, W, Base, entry, row, values  # noqa: E402

SUN = "2026-10-11"
KO_AAA = "2026-10-11T17:00:00Z"          # team AAA (WR 1-3, TE 4, RB 5): Sunday afternoon
KO_CCC = "2026-10-13T00:15:00Z"          # team CCC (RB 7, 21): Monday night (game date 12 Oct)
RANKED = [s for s in POS_OF if POS_OF[s] in ("RB", "TE")]


def t(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def game_rows():
    """rows_for() with each team's own game: AAA on Sunday, CCC on Monday night, the rest Sunday."""
    out = {k: {p: [] for p in BL.POSITIONS} for k in BL.KINDS}
    for k in BL.KINDS:
        for s in POS_OF:
            team = row(s)["team"]
            kw = {}
            if k != "next":
                kw = ({"gameday": "2026-10-12", "kickoff_utc": KO_CCC} if team == "CCC"
                      else {"gameday": SUN, "kickoff_utc": KO_AAA})
            if k == "neutral":
                kw["c"] = 2.0
            out[k][POS_OF[s]].append(row(s, k, **kw))
    return out


def ranks(scrapes, live_fetched=None):
    """An ECR keyed by Sleeper id: scrapes = [(date, seen or None, {sid: rank})]; seen None = history (counts from
    the day after its date)."""
    e = H.ECR({"wk": {}, "ros": {}, "pre": {}}, {}, key_space="sleeper")
    for d, seen, rk in scrapes:
        for pos in ("RB", "TE"):
            e.add("wk", d, pos, {s: float(r) for s, r in rk.items() if POS_OF[s] == pos}, seen=seen)
    e.live_fetched = live_fetched
    return e


def order(rev=False):
    """Distinct ranks per position (reversed for a second scrape, so the rank member's numbers differ)."""
    out = {}
    for pos in ("RB", "TE"):
        ids = [s for s in RANKED if POS_OF[s] == pos]
        for i, s in enumerate(reversed(ids) if rev else ids):
            out[s] = i + 1
    return out


class Run(Base):
    def apply(self, now, e, fast=False, locked=(), pv=None, published=None, rows=None):
        rows = rows or game_rows()
        mv = values()
        pv = {s: dict(mv[s]) for s in POS_OF if row(s)["team"] in locked} if pv is None else pv
        return BL.apply(None, S, W, now, set(locked), mv, pv, values(h=8.0), live=True, fast=fast,
                        cache_dir=self.cache, switch={p: True for p in BL.POSITIONS}, rows_fn=lambda: rows,
                        ecr_fn=lambda: e, positions=dict(POS_OF), published=published,
                        fast_fn=lambda: {"this": rows["this"], "neutral": rows["neutral"]})

    def assertSameRows(self, a, b, sids=POS_OF):
        for s in sids:
            self.assertEqual(a[s].get("recipe"), b[s].get("recipe"), s)
            for k in ("healthy", "mean", "value", "neutral"):
                self.assertEqual(a[s].get(k), b[s].get(k), (s, k))


class SameInputsSameNumber(Run):
    def test_full_then_fast_on_the_same_inputs_serve_identical_rows(self):
        e = ranks([("2026-10-02", None, order(True)), ("2026-10-09", None, order())])
        full = self.apply(t("2026-10-10T21:19:27Z"), e)
        fast = self.apply(t("2026-10-10T21:50:00Z"), e, fast=True)
        self.assertTrue(fast[4]["fast_rows"])
        self.assertSameRows(full[0], fast[0])

    def test_the_build_that_fetches_a_new_scrape_sees_it_as_its_fast_build_does(self):
        """Friday evening: the full build starts at 20:00:00 and fetches the day's scrape at 20:00:08 (the live
        file's sighting); the fast build runs at 20:30. Both read Friday's scrape: RB ranked (2 days before the
        game), TE on Friday's ranks."""
        start, fetched = t("2026-10-09T20:00:00Z"), "2026-10-09T20:00:08Z"
        e = ranks([("2026-10-02", None, order(True)), ("2026-10-09", fetched, order())], live_fetched=fetched)
        full = self.apply(start, e)
        fast = self.apply(start + timedelta(minutes=30), e, fast=True)
        self.assertSameRows(full[0], fast[0])
        self.assertEqual(full[0]["5"]["recipe"], "R3+s")             # RB: a fresh scrape, the ranked recipe

    def test_a_replay_keeps_its_own_time(self):
        """rank_time moves only a live build's time: a replay before the fetch doesn't see the file."""
        e = ranks([("2026-10-09", "2026-10-09T20:00:08Z", order())], live_fetched="2026-10-09T20:00:08Z")
        at = t("2026-10-09T20:00:00Z")
        self.assertEqual(BL.rank_time(at, e, live=False), at)
        self.assertEqual(BL.rank_time(at, e, live=True), t("2026-10-09T20:00:08Z"))
        self.assertEqual(BL.rank_time(at + timedelta(hours=1), e, live=True), at + timedelta(hours=1))
        self.assertEqual(BL.rank_time(at, ranks([]), live=True), at)        # no live file


class LiveFileSighting(unittest.TestCase):
    def test_a_refetch_does_not_make_an_old_scrape_new(self):
        """The first fetch that held a scrape is recorded and kept; a later refetch doesn't move it."""
        with tempfile.TemporaryDirectory() as d:
            rec = Path(d) / H.LIVE_SEEN
            self.assertEqual(H.live_seen("2026-12-04", "2026-12-04T14:14:25Z", rec), "2026-12-04T14:14:25Z")
            self.assertEqual(H.live_seen("2026-12-04", "2026-12-06T21:19:35Z", rec), "2026-12-04T14:14:25Z")
            self.assertEqual(H.live_seen("2026-12-05", "2026-12-06T21:19:35Z", rec), "2026-12-06T21:19:35Z")

    def test_a_scrape_is_never_dated_before_a_fetch_that_held_it(self):
        """Saturday's scrape first fetched on Sunday after a kickoff must not count from Sunday 00:00
        (second review, 6 Dec 2026): it would reach a game already under way."""
        self.assertEqual(H.live_seen("2026-10-10", "2026-10-11T19:00:00Z"), "2026-10-11T19:00:00Z")
        with tempfile.TemporaryDirectory() as d:
            rec = Path(d) / H.LIVE_SEEN
            rec.write_text("not json")                       # a broken record is ignored, never trusted
            self.assertEqual(H.live_seen("2026-10-10", "2026-10-11T19:00:00Z", rec), "2026-10-11T19:00:00Z")

    def test_provider_dates_the_live_file_by_the_earlier_rule(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "db_playerids.csv").write_text("fantasypros_id,sleeper_id\n100,s1\n")
            live = d / "db_fpecr_latest.csv"
            live.write_text("fp_page,pos,id,ecr,scrape_date,player,team\n/nfl/rankings/ppr-rb.php,RB,100,1.0,"
                            "2030-11-08,A,KC\n")
            mt = t("2030-11-10T21:19:35Z").timestamp()
            os.utime(live, (mt, mt))
            with mock.patch.object(H, "TRAINING", d / "none"), mock.patch.object(H, "PACKED", d / "none"), \
                    mock.patch.object(H, "load", lambda p=None: {"wk": {}, "ros": {}, "pre": {}}):
                e = H.provider(cache_dir=d)
                first = e.seen[("wk", "RB", "2030-11-08")]
                mt2 = t("2030-11-11T09:00:00Z").timestamp()          # a refetch of the same scrape
                os.utime(live, (mt2, mt2))
                e2 = H.provider(cache_dir=d)
        self.assertEqual(e.live_fetched, "2030-11-10T21:19:35Z")
        self.assertEqual(first, "2030-11-10T21:19:35Z")              # no sighting recorded: the fetch, never earlier
        self.assertEqual(e2.live_fetched, "2030-11-11T09:00:00Z")
        self.assertEqual(e2.seen[("wk", "RB", "2030-11-08")], first)  # the refetch keeps the first sighting
        # a game that kicked off before the first fetch never gets that scrape
        self.assertIsNone(e2.scrape("wk", "RB", "2030-11-10", at="2030-11-10T17:55:00Z"))


class FrozenAtKickoff(Run):
    def scrapes(self):
        # Friday's scrape in hand all weekend; Saturday's first seen on Sunday after AAA's kickoff
        return ranks([("2026-10-09", "2026-10-09T14:00:00Z", order()),
                      ("2026-10-10", "2026-10-11T18:00:00Z", order(True))])

    def test_rank_time_is_capped_at_the_rows_kickoff(self):
        r = {"kickoff_utc": KO_AAA}
        self.assertEqual(BM.rank_at(r, "2026-10-11T19:00:00Z"), t(KO_AAA))
        self.assertEqual(BM.rank_at(r, "2026-10-11T16:00:00Z"), t("2026-10-11T16:00:00Z"))
        self.assertEqual(BM.rank_at({}, "2026-10-11T19:00:00Z"), t("2026-10-11T19:00:00Z"))
        self.assertIsNone(BM.rank_at(r, None))

    def test_a_kicked_off_player_keeps_his_pre_kickoff_recipe_and_number(self):
        e = self.scrapes()
        pre = self.apply(t("2026-10-11T16:00:00Z"), e)[0]
        for fast in (False, True):
            mv, pv, *_ = self.apply(t("2026-10-11T19:00:00Z"), e, fast=fast, locked=["AAA"])
            aaa = [s for s in POS_OF if row(s)["team"] == "AAA"]
            self.assertSameRows(pv, pre, aaa)
            self.assertSameRows(mv, pre, aaa)
            # Monday night's backs pick up Saturday's scrape: the scrape is a real change for them
            self.assertNotEqual(mv["21"]["healthy"], pre["21"]["healthy"])


class LedgerFirst(Run):
    def test_the_ledgers_pre_kickoff_entry_stands(self):
        e = ranks([("2026-10-09", "2026-10-09T14:00:00Z", order())])
        before = {"published_at": "2026-10-11T16:00:00Z", "kickoff_utc": KO_AAA}
        published = {
            "4": dict(before, healthy_pts=7.3, mean_pts=7.9, recipe="R3+s", lean=0.1, median_raw=7.0),   # the blend
            "5": dict(before, healthy_pts=9.0, mean_pts=9.4),                                            # own_model
            "1": {"published_at": "2026-10-11T17:30:00Z", "kickoff_utc": KO_AAA, "healthy_pts": 1.0,     # after KO
                  "recipe": "E4+s"},
        }
        now = t("2026-10-11T19:00:00Z")
        pv_in = {s: entry(10.0 + int(s) / 10) for s in ("1", "4", "5")}
        _, pv, *_ = self.apply(now, e, locked=["AAA"], pv=dict(pv_in), published=published)
        _, rerun, *_ = self.apply(now, e, locked=["AAA"], pv=dict(pv_in))
        self.assertEqual((pv["4"]["healthy"], pv["4"]["mean"], pv["4"]["recipe"]), (7.3, 7.9, "R3+s"))
        self.assertEqual((pv["4"]["lean"], pv["4"]["median_raw"]), (0.1, 7.0))
        self.assertEqual(pv["4"]["value"], round(7.3 * pv_in["4"]["p_play"], 2))
        self.assertEqual(pv["5"], pv_in["5"])                         # own_model published: his number stays
        self.assertEqual(pv["1"], rerun["1"])                         # published after kickoff: the re-run
        self.assertNotEqual(rerun["4"]["healthy"], 7.3)

    def test_frozen_entry(self):
        before = {"published_at": "2026-10-11T16:00:00Z", "kickoff_utc": KO_AAA}
        self.assertIsNone(BL.frozen_entry(None))
        self.assertIsNone(BL.frozen_entry(dict(before, published_at="2026-10-11T17:01:00Z", healthy_pts=3.0)))
        self.assertIsNone(BL.frozen_entry(dict(before, healthy_pts=None)))
        self.assertEqual(BL.frozen_entry(dict(before, healthy_pts=3.0)), {"blend": None})
        b = BL.frozen_entry(dict(before, healthy_pts=3.0, recipe="E4+s"))["blend"]
        self.assertEqual((b["median"], b["mean"], b["recipe"]), (3.0, 3.0, "E4+s"))

    def test_the_board_passes_the_ledger_to_the_blend(self):
        seen = {}

        def fake(*a, **kw):
            seen.update(kw)
            return a[5], a[6], a[7], [], None
        ctx = model.Ctx.__new__(model.Ctx)
        ctx.matrix_values, ctx.pregame_values, ctx.next_values = {"x": {}}, {}, {}
        inp = mock.Mock(matrix=mock.Mock(), season=S, injury_source="sleeper", sleeper_players={}, schedule=[],
                        published={"x": {"healthy_pts": 1.0}})
        with mock.patch.object(BL, "apply", fake), mock.patch.object(model, "shared", lambda c, k, fn: fn()):
            model.blend_values(ctx, inp, W, t("2026-10-11T19:00:00Z"), set(), [])
        self.assertEqual(seen.get("published"), {"x": {"healthy_pts": 1.0}})


if __name__ == "__main__":
    unittest.main()
