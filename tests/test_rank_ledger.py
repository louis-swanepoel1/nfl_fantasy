"""Training ranks from the prediction ledger (scripts/ecr_hist.add_ledger, scripts/dev/bakeoff/ranks/feats.source).

The rank member's training rows read the same scrapes the live build serves: the committed history pack, plus every
scrape the ledger recorded since, dated by the later of the scrape date and its first sighting, and read strictly
before the game's date. Synthetic ledger and id map only; standard library, no network.
    python -m unittest tests.test_rank_ledger -v
"""
import csv
import json
import math
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "scripts"), str(ROOT / "scripts" / "dev" / "bakeoff" / "ranks")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ecr_hist as H  # noqa: E402
import feats as F  # noqa: E402

# The pack's last weekly scrape is the 27th (as data/training/ecr_hist.json.gz today).
PACK = {"wk": {"2026-11-27": {"RB": {"f1": 1.0, "f2": 2.0, "f3": 3.0}}}, "ros": {}, "pre": {}}
IDS = [{"fantasypros_id": "f1", "gsis_id": "g1", "sleeper_id": "s1"},
       {"fantasypros_id": "f2", "gsis_id": "g2", "sleeper_id": "s2"},
       {"fantasypros_id": "f3", "gsis_id": "g3", "sleeper_id": "s3"},
       {"fantasypros_id": "NA", "gsis_id": "NA", "sleeper_id": "s9"}]      # no gsis id: left out of training


def _signals(d, week, scrapes):
    """scrapes: {scrape date: (first_seen, {sleeper id: (pos, wk ecr, ros ecr)})}, as ledger.update_signals."""
    p = Path(d) / "2026" / f"signals_week_{week}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"season": 2026, "week": week, "ecr": {
        sd: {"first_seen": fs, "ranks": {k: list(v) for k, v in r.items()}} for sd, (fs, r) in scrapes.items()}}))


class LedgerRanks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.ids = self.d / "db_playerids.csv"
        with self.ids.open("w", newline="") as fh:
            w = csv.DictWriter(fh, ["fantasypros_id", "gsis_id", "sleeper_id"])
            w.writeheader()
            w.writerows(IDS)
        self.led = self.d / "ledger"
        # Friday 4 Dec: s3 now first, s1 third (the pack had s1 first)
        _signals(self.led, 13, {"2026-12-04": ("2026-12-04T14:29:03Z", {
            "s3": ("RB", 1.0, None), "s2": ("RB", 2.0, None), "s1": ("RB", 3.0, None), "s9": ("RB", 0.5, None)})})

    def tearDown(self):
        self.tmp.cleanup()

    def src(self, ledger=True):
        return F.source(self.led if ledger else self.d / "none", self.ids, PACK)

    def inv(self, src, key, gameday):
        return F.row_features(src, key, "RB", 2026, gameday)["ecr_wk_inv"]

    def test_a_scrape_after_the_packs_last_date_is_picked_up(self):
        src = self.src()
        self.assertIn("ledger 2026-12-04", src.sources)
        # Sunday 6 Dec: Friday's scrape (ranked over every recorded back: s9 1, s3 2, s2 3, s1 4)
        self.assertAlmostEqual(self.inv(src, "g3", "2026-12-06"), 1 / 2)
        self.assertAlmostEqual(self.inv(src, "g1", "2026-12-06"), 1 / 4)
        # without the ledger: the pack's 27 Nov scrape (9 days old, still usable)
        self.assertAlmostEqual(self.inv(self.src(ledger=False), "g1", "2026-12-06"), 1.0)

    def test_a_scrape_dated_on_or_after_the_game_is_not_used(self):
        src = self.src()
        self.assertAlmostEqual(self.inv(src, "g1", "2026-12-04"), 1.0)        # game day: the pack's
        self.assertAlmostEqual(self.inv(src, "g1", "2026-12-03"), 1.0)        # before it: the pack's
        # Week 14 (10 Dec on): Friday's, the pack's is 13 days old
        self.assertAlmostEqual(self.inv(src, "g1", "2026-12-10"), 1 / 4)
        self.assertIsNone(self.inv(self.src(ledger=False), "g1", "2026-12-10"))   # history alone: unranked

    def test_first_sighting_dates_the_scrape(self):
        # dated the 4th but first seen on Sunday the 6th (a build that only then fetched it): not for Sunday's games
        _signals(self.led, 14, {"2026-12-05": ("2026-12-06T09:00:00Z", {"s1": ("RB", 1.0, None),
                                                                        "s2": ("RB", 2.0, None)})})
        src = self.src()
        self.assertAlmostEqual(self.inv(src, "g1", "2026-12-06"), 1 / 4)     # still Friday's
        self.assertAlmostEqual(self.inv(src, "g1", "2026-12-07"), 1.0)       # Monday: the 6th's sighting is before

    def test_a_scrape_recorded_again_by_a_later_week_keeps_its_first_date(self):
        # Week 14's file records Friday 4 Dec's scrape again, sighted on the 9th: still one scrape, dated the 4th
        _signals(self.led, 14, {"2026-12-04": ("2026-12-09T05:00:00Z", {
            "s3": ("RB", 1.0, None), "s2": ("RB", 2.0, None), "s1": ("RB", 3.0, None)})})
        e = H.ECR({"wk": {}, "ros": {}, "pre": {}}, {})
        got = H.add_ledger(e, self.led)
        self.assertEqual(got, ["2026-12-04"])
        self.assertEqual(e.scrape("wk", "RB", "2026-12-10"), "2026-12-04")
        self.assertNotIn("2026-12-09", e.ranks["wk"]["RB"])

    def test_the_live_build_and_training_read_the_same_scrape(self):
        live = H.ECR(PACK, {"f1": "s1", "f2": "s2", "f3": "s3"}, key_space="sleeper")
        H.add_ledger(live, self.led)
        train = self.src()
        for sl, g in (("s1", "g1"), ("s2", "g2"), ("s3", "g3")):
            for day in ("2026-12-03", "2026-12-06", "2026-12-10"):
                self.assertEqual(live.features(sl, "RB", 2026, day), train.features(g, "RB", 2026, day), (sl, day))
        # s9 (no gsis id) ranks first live; in training he is left out and s3 keeps rank 2, as live
        self.assertAlmostEqual(train.features("g3", "RB", 2026, "2026-12-06")["ecr_wk_l"], math.log(2))

    def test_ledger_dir_from_the_environment(self):
        with mock.patch.dict(os.environ, {"LEDGER_DIR": str(self.led)}):
            src = F.source(id_csv=self.ids, packed=PACK)
        self.assertIn("ledger 2026-12-04", src.sources)
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("LEDGER_DIR", None)
            self.assertEqual(F.source(id_csv=self.ids, packed=PACK).sources, ["history"])

    def test_provider_still_reads_the_ledger_through_the_shared_helper(self):
        src = H.ECR(PACK, {}, key_space="sleeper")
        self.assertEqual(H.add_ledger(src, self.led), ["2026-12-04"])
        self.assertEqual(H.add_ledger(src, None), [])
        self.assertEqual(src.seen[("wk", "RB", "2026-12-04")], "2026-12-04T14:29:03Z")
        self.assertAlmostEqual(src.features("s9", "RB", 2026, "2026-12-06")["ecr_wk_l"], 0.0)


if __name__ == "__main__":
    unittest.main()
