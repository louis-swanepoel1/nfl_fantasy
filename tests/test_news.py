"""Offline tests for the dated injury and roster news (scripts/news.py) and own_model's news inputs."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import news as NW  # noqa: E402
import own_model as OM  # noqa: E402

FULL = "Full Participation in Practice"
LIM = "Limited Participation in Practice"
DNP = "Did Not Participate In Practice"


def rep(w, g, status="", practice="", injury=""):
    return {"season": 2026, "week": str(w), "game_type": "REG", "gsis_id": g, "report_status": status,
            "practice_status": practice, "report_primary_injury": injury}


def ros(w, g, status="ACT", abbr="A01"):
    return {"week": str(w), "game_type": "REG", "gsis_id": g, "status": status, "status_description_abbr": abbr}


def news():
    reports = [
        # hurt: out weeks 5-6 with a hamstring, limited while out, Questionable and limited on return (week 7)
        rep(5, "hurt", "Out", DNP, "Hamstring"), rep(6, "hurt", "Out", LIM, "Hamstring"),
        rep(7, "hurt", "Questionable", LIM, "Hamstring"),
        # scratch: missed weeks 5-6 with no listing at all
        # healthy: listed with a full practice in week 7, never absent
        rep(7, "healthy", "", FULL, "Ankle"),
    ]
    rosters = [ros(5, "ir", "RES", "R01"), ros(6, "ir", "RES", "R48"), ros(5, "scratch", "INA"),
               ros(6, "scratch", "INA"),
               ros(7, "scout", "INA")]   # week 7 is game day: never read for week 7
    return NW.News({2026: reports}, {2026: rosters})


class News(unittest.TestCase):
    def test_injury_absence_vs_no_listing(self):
        n = news()
        f = n.features("hurt", 2026, 7, miss=2, back=True)
        self.assertEqual((f["nw_r_noinj"], f["nw_r_q"], f["nw_r_lim"], f["nw_r_prac"], f["nw_r_soft"]),
                         (0.0, 1.0, 1.0, 1.0, 1.0))
        f = n.features("scratch", 2026, 7, miss=2, back=True)
        self.assertEqual((f["nw_r_noinj"], f["nw_r_clean"], f["nw_r_ir"]), (1.0, 1.0, 0.0))

    def test_reserve_list_and_designated_to_return(self):
        f = news().features("ir", 2026, 7, miss=2, back=True)
        self.assertEqual((f["nw_r_ir"], f["nw_r_dfr"], f["nw_r_prac"], f["nw_r_noinj"]), (1.0, 1.0, 1.0, 0.0))

    def test_point_in_time(self):
        n = news()
        # an IR stint that only shows up from week 8 on can't mark week 7 (only earlier weeks' rosters)
        n.ros[(2026, 7, "late")] = ("RES", "R01")
        self.assertEqual(n.features("late", 2026, 7, miss=1, back=True)["nw_r_ir"], 0.0)
        self.assertEqual(n.features("late", 2026, 8, miss=1, back=True)["nw_r_ir"], 1.0)
        # this week's status can come from the row (Sleeper's live status before the report is out)
        f = n.features("scratch", 2026, 7, miss=2, back=True, cur=("Questionable", None))
        self.assertEqual((f["nw_r_q"], f["nw_r_noinj"]), (1.0, 0.0))

    def test_this_week_report_for_everyone(self):
        f = news().features("healthy", 2026, 7)
        self.assertEqual((f["nw_onrep"], f["nw_full"], f["nw_q"], f["nw_r_clean"]), (1.0, 1.0, 0.0, 0.0))

    def test_inputs(self):
        n = news()
        self.assertEqual(NW.inputs(n.features("hurt", 2026, 7, 2, True), True, 9.5), {"nw_r_inj": 1.0, "nw_r_inj_shr": 9.5})
        self.assertEqual(NW.inputs(n.features("scratch", 2026, 7, 2, True), True, 3.0)["nw_r_inj"], 0.0)
        self.assertEqual(NW.inputs({}, False, 9.5), {"nw_r_inj": 0.0, "nw_r_inj_shr": 0.0})


class OwnModelNews(unittest.TestCase):
    def rows(self):
        return [{"season": 2026, "week": 7, "pos": "RB", "gsis": "hurt", "om_back": 1.0, "om_miss": 2.0,
                 "om_shr": 9.5, "status": "Questionable", "practice": LIM},
                {"season": 2026, "week": 7, "pos": "RB", "gsis": "scratch", "om_back": 1.0, "om_miss": 2.0,
                 "om_shr": 3.0, "status": None, "practice": None},
                {"season": 2026, "week": 7, "pos": "QB", "gsis": "q", "om_back": 1.0}]

    def test_add_news(self):
        class H:
            pass
        h = H()
        h.news = news()
        rows = self.rows()
        self.assertEqual(OM.add_news(rows, h), 1)
        self.assertEqual((rows[0]["nw_r_inj"], rows[0]["nw_r_inj_shr"]), (1.0, 9.5))
        self.assertEqual(rows[1]["nw_r_inj"], 0.0)
        self.assertNotIn("nw_r_inj", rows[2])

    def test_without_news_the_inputs_are_missing_not_guessed(self):
        rows = self.rows()
        OM.add_news(rows, None)
        self.assertIsNone(rows[0]["nw_r_inj"])
        self.assertEqual(OM.value(OM.clean_row(rows[0]), "nw_r_inj"), 0.0)

    def test_inputs_and_version(self):
        for p in ("RB", "WR"):
            self.assertTrue(set(NW.INPUTS) <= set(OM.FEATURES[p]), p)
        self.assertFalse(set(NW.INPUTS) & set(OM.FEATURES["TE"]))
        self.assertTrue(set(NW.INPUTS) <= set(OM.NEW_FIELDS))
        self.assertGreaterEqual(OM.FIELDS_VERSION, 10)


if __name__ == "__main__":
    unittest.main()
