"""Fully healthy games (scripts/healthy_share.py; owner, 16 Dec 2026): the played-hurt label, point-in-time, the
shrinkage, and the switch's wiring in model.role and own_model.History.features. Offline, standard library."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import healthy_share as HS  # noqa: E402
import model  # noqa: E402
import news  # noqa: E402
import own_model as OM  # noqa: E402

G = "00-0000001"


def inj(week, status="", practice="", reason="Knee", gsis=G):
    return {"gsis_id": gsis, "week": str(week), "game_type": "REG", "report_status": status,
            "practice_status": practice, "report_primary_injury": reason if status else "",
            "practice_primary_injury": reason if practice else "", "full_name": "A Receiver", "team": "LAC"}


class Label(unittest.TestCase):
    def test_lines(self):
        self.assertTrue(HS.hurt_line("Questionable", None))
        self.assertTrue(HS.hurt_line("Doubtful", "Full Participation in Practice", "Knee"))
        self.assertTrue(HS.hurt_line(None, "Limited Participation in Practice", "Hamstring"))
        self.assertTrue(HS.hurt_line(None, "Did Not Participate In Practice", "Illness"))
        self.assertTrue(HS.hurt_line(None, "Limited Participation in Practice", None))      # no reason: an injury
        self.assertFalse(HS.hurt_line(None, "Full Participation in Practice", "Knee"))     # no limitation
        self.assertFalse(HS.hurt_line(None, "Did Not Participate In Practice", "Not injury related - resting player"))
        self.assertFalse(HS.hurt_line(None, None))
        self.assertFalse(HS.hurt_line("Note", None))

    def test_point_in_time(self):
        rows = [inj(3, "Questionable"), inj(5, "", "Limited Participation in Practice"),
                inj(6, "", "Full Participation in Practice"), inj(7, "Questionable"), inj(8, "Out")]
        past, now = HS.hurt_weeks(rows, 7)
        self.assertEqual(past, {G: {3, 5}})          # week 6: a full line; weeks 7 and 8 are not before week 7
        self.assertEqual(now, {G})
        past, now = HS.hurt_weeks(rows, 6)           # a listing after the game never labels it
        self.assertEqual((past, now), ({G: {3, 5}}, set()))
        past, now = HS.hurt_weeks(rows, 4)
        self.assertEqual((past, now), ({G: {3}}, set()))
        self.assertEqual(HS.hurt_weeks(rows, 3), ({}, {G}))

    def test_listed_now(self):
        rep = {"a": ("Questionable", None), "b": (None, "Did Not Participate In Practice"), "c": (None, None),
               "d": (None, "Did Not Participate In Practice")}
        self.assertEqual(HS.listed(rep, {"d": "Not injury related - personal matter"}), {"a", "b"})

    def test_shrink(self):
        self.assertEqual(HS.shrink(0, 9.0, 5.0), 5.0)
        self.assertAlmostEqual(HS.shrink(2, 9.0, 5.0, k=2.0), 7.0)
        self.assertAlmostEqual(HS.shrink(6, 9.0, 5.0, k=2.0), 8.0)
        self.assertEqual(HS.SHRINK_K, 2.0)

    def test_switch_file(self):
        self.assertEqual(HS.load_switch(Path("/nonexistent.json")), {"RB": False, "WR": False, "TE": False})
        got = HS.load_switch()
        self.assertEqual(set(got), {"RB", "WR", "TE"})
        self.assertTrue(all(isinstance(v, bool) for v in got.values()))


def _data(week, injuries, tgts):
    """A season where the receiver plays every week before `week` with `tgts[w]` of the team's 30 targets."""
    pw, tw, sn, sched = [], [], [], []
    for w in range(1, week + 1):
        sched.append({"season": "2026", "week": str(w), "game_type": "REG", "game_id": f"g{w}", "home_team": "LAC",
                      "away_team": "DEN", "gameday": "2026-09-13", "gametime": "13:00", "weekday": "Sunday",
                      "spread_line": "0", "total_line": "44", "home_score": "20" if w < week else "",
                      "away_score": "17" if w < week else "", "roof": "outdoors"})
        if w == week:
            break
        pw.append({"season_type": "REG", "week": str(w), "player_id": G, "player_display_name": "A Receiver",
                   "position": "WR", "team": "LAC", "targets": str(tgts[w]), "carries": "0", "receptions": "0",
                   "receiving_yards": "0"})
        tw.append({"season_type": "REG", "week": str(w), "team": "LAC", "attempts": "33", "targets": "30",
                   "carries": "25"})
        sn.append({"game_type": "REG", "week": str(w), "player": "A Receiver", "team": "LAC", "offense_pct": "0.8"})
    return model.Data(2026, week, pw, tw, sn, injuries, sched)


class Role(unittest.TestCase):
    TG = {1: 9, 2: 9, 3: 3, 4: 9, 5: 3, 6: 9}          # weeks 3 and 5 played hurt: 10% of the targets, else 30%

    def setUp(self):
        self.force = HS.FORCE

    def tearDown(self):
        HS.FORCE = self.force

    def role(self, injuries, on=True):
        HS.FORCE = {"WR": on}
        return model.role(_data(7, injuries, self.TG), G, "A Receiver", "LAC")

    def test_off_reads_every_game(self):
        r = self.role([inj(3, "Questionable"), inj(5, "Questionable")], on=False)
        self.assertIsNone(r["healthy_share"])
        self.assertEqual([g["week"] for g in r["window"]], [6, 5, 4, 3])
        self.assertLess(r["share"], 0.25)

    def test_healthy_now_reads_healthy_games(self):
        r = self.role([inj(3, "Questionable"), inj(5, "", "Limited Participation in Practice")])
        hs = r["healthy_share"]
        self.assertEqual((hs["n"], hs["hurt_weeks"], hs["window"]), (4, [3, 5], True))
        self.assertEqual([g["week"] for g in r["window"]], [6, 4, 2, 1])
        self.assertAlmostEqual(hs["share_healthy"], 0.30)
        self.assertAlmostEqual(r["share"], HS.shrink(4, 0.30, hs["share_all"]))
        self.assertGreater(r["share"], 0.27)

    def test_listed_now_reads_every_game(self):
        r = self.role([inj(3, "Questionable"), inj(5, "Questionable"), inj(7, "Questionable")])
        self.assertIsNone(r["healthy_share"])
        self.assertEqual([g["week"] for g in r["window"]], [6, 5, 4, 3])

    def test_listing_after_the_game_does_not_count(self):
        d = _data(5, [inj(3, "Questionable"), inj(5, "", "Full Participation in Practice"), inj(6, "Questionable")],
                  self.TG)
        HS.FORCE = {"WR": True}
        r = model.role(d, G, "A Receiver", "LAC")
        self.assertEqual(r["healthy_share"]["hurt_weeks"], [3])     # week 6's listing is not read in week 5

    def test_rest_line_is_healthy(self):
        r = self.role([inj(3, "", "Did Not Participate In Practice", "Not injury related - resting player")])
        self.assertIsNone(r["healthy_share"])

    def test_one_healthy_game_keeps_the_window(self):
        r = self.role([inj(w, "Questionable") for w in (1, 2, 3, 4, 5)])
        hs = r["healthy_share"]
        self.assertEqual((hs["n"], hs["window"]), (1, False))
        self.assertEqual([g["week"] for g in r["window"]], [6, 5, 4, 3])
        self.assertAlmostEqual(r["share"], HS.shrink(1, hs["share_healthy"], hs["share_all"]))


def _hist(tgts, reports):
    rows = [{"season_type": "REG", "week": w, "player_id": G, "player_display_name": "A Receiver", "position": "WR",
             "recent_team": "LAC", "team": "LAC", "targets": t, "carries": 0} for w, t in tgts.items()]
    h = OM.History({2026: rows})
    h.news = news.News({2026: reports})
    return h


class Usage(unittest.TestCase):
    TG = {1: 9, 2: 9, 3: 3, 4: 9, 5: 3, 6: 9}

    def setUp(self):
        self.force = HS.FORCE

    def tearDown(self):
        HS.FORCE = self.force

    def tgt(self, reports, on=True, listed=False, week=7):
        HS.FORCE = {"WR": on}
        return _hist(self.TG, reports).features(G, 2026, week, "WR", "LAC", listed=listed)["_tgt"]

    def test_usage(self):
        rep = [inj(3, "Questionable"), inj(5, "", "Limited Participation in Practice")]
        self.assertAlmostEqual(self.tgt(rep, on=False), 7.0)
        self.assertAlmostEqual(self.tgt(rep), HS.shrink(4, 9.0, 7.0))            # healthy now: 4 healthy games at 9
        self.assertAlmostEqual(self.tgt(rep, listed=True), 7.0)                 # listed now: every game
        self.assertAlmostEqual(self.tgt(rep, listed=None), 7.0)                 # unknown: every game
        self.assertAlmostEqual(self.tgt([]), 7.0)                               # never listed: unchanged
        self.assertAlmostEqual(self.tgt([inj(7, "Questionable"), inj(8, "Out")]), 7.0)   # later listings label nothing

    def test_played_hurt_reads_its_own_week(self):
        h = _hist(self.TG, [inj(3, "Questionable"), inj(4, "", "Full Participation in Practice")])
        self.assertTrue(h.played_hurt(G, 2026, 3))
        self.assertFalse(h.played_hurt(G, 2026, 2))       # the week before a listing is healthy
        self.assertFalse(h.played_hurt(G, 2026, 4))
        h.news = None
        self.assertFalse(h.played_hurt(G, 2026, 3))


if __name__ == "__main__":
    unittest.main()
