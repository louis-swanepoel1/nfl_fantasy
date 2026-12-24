"""team_weight (owner, 23 Dec 2026: "Flat now, log per-team (Recommended)"; reports/redo_r5_team_weight.md section 4).
"today" is rule 8's old weights in every reader; "flat" gives every regular-season week 1.0 whatever the playoff
chance; playoff weeks keep the bracket shares in every mode; "team" is computed for the ledger and never served.
Standard library, no network."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import bid_value  # noqa: E402
import model  # noqa: E402
import stakes  # noqa: E402
import team_weight as TW  # noqa: E402
import trades  # noqa: E402

WEEKLY = {13: 10.0, 14: 10.0, 15: 20.0, 16: 20.0, 17: 20.0}


def reg_board(p=0.5, week=12, title=0.066, title_gap=(0.136, 0.009)):
    """A regular-season board: this week's card and league odds' swing for weeks 12-14."""
    sw = [{"week": w, "win_prob": 0.5, "playoff_if_win": 0.6, "playoff_if_lose": 0.3,
           "title_if_win": title_gap[0], "title_if_lose": title_gap[1], "last_if_win": 0.02, "last_if_lose": 0.08}
          for w in range(week, 15)]
    return {"week": week,
            "matchup": {"win_prob": 0.5, "my_p10": 90, "my_p90": 156, "their_p10": 92, "their_p90": 155},
            "league_odds": {"playoff_week_start": 15, "teams": [{"me": True, "title_prob": title, "playoff_prob": p}],
                            "swing": sw},
            "goals": {"playoffs": 1.0, "title": 1.0, "avoid_last": 0.5},
            "waivers": {"targets": [
                {"player_id": "A", "drop": {"player_id": "D1"},
                 "importance": {"weeks": [{"week": 12, "gain": 3.0}, {"week": 13, "gain": 0.0}]}},
                {"player_id": "B", "drop": {"player_id": "D2"},
                 "importance": {"weeks": [{"week": 15, "gain": 1.5}, {"week": 16, "gain": 1.5}, {"week": 17, "gain": 1.5}]}}]}}


BYE15 = {"15": {"title": 0.0, "last": 0.0}, "16": {"title": 1.0, "last": 0.0}, "17": {"title": 0.6, "last": 0.0}}


def playoff_board(week_goal, week=15):
    b = reg_board(week=week)
    b["league_odds"].update(bracket=True, swing=[])
    b["league_odds"]["teams"][0]["week_goal"] = week_goal
    b["league_odds"]["playoff_swing"] = [{"week": w, "p_play": 1.0, "win_prob": 0.5, "title_if_win": 0.4,
                                          "title_if_lose": 0.0, "last_if_lose": 0.0, "last_if_win": 0.0}
                                         for w in range(week, 18)]
    return b


class TheSwitch(unittest.TestCase):
    def test_flat_is_on_and_team_is_never_served(self):
        self.assertEqual(TW.MODE, "flat")          # only the owner's word changes it
        self.assertNotIn("team", TW.SERVE_MODES)
        with mock.patch.object(TW, "MODE", "team"):
            self.assertEqual(TW.serving(), "flat")

    def test_today_is_rule_8_in_every_reader(self):
        with mock.patch.object(TW, "MODE", "today"):
            w = bid_value.week_weights(13, 0.5)
            self.assertEqual((w[14], w[15], w[17]), (1.0, 0.75, 0.75))
            self.assertEqual((trades.week_weight(16), trades.week_weight(14)), (1.5, 1.0))
            self.assertAlmostEqual(model.Ctx.ros(None, WEEKLY)["value"], round((20 + 1.5 * 60) / (2 + 4.5), 2))
            self.assertEqual(TW.table(reg_board(p=0.5), "today")[15], 0.75)

    def test_flat_gives_one_to_a_team_at_5_and_at_95_percent(self):
        for p in (0.05, 0.95):
            w = bid_value.week_weights(12, p)
            self.assertEqual(set(w.values()), {1.0}, p)
            self.assertEqual(sorted(w), list(range(12, 18)))
            self.assertEqual(set(TW.table(reg_board(p=p), "flat").values()), {1.0})
        self.assertEqual((trades.week_weight(16), trades.week_weight(14)), (1.0, 1.0))
        self.assertAlmostEqual(model.Ctx.ros(None, WEEKLY)["value"], 16.0)

    def test_playoff_weeks_keep_the_bracket_shares_in_every_mode(self):
        sh = {15: 0.0, 16: 0.5, 17: 0.25}
        for mode in ("today", "flat"):
            with mock.patch.object(TW, "MODE", mode):
                self.assertEqual(bid_value.week_weights(15, sh), {15: 0.0, 16: 0.75, 17: 0.375})
        b = playoff_board(BYE15)       # a Week 15 bye
        self.assertEqual(TW.table(b, "flat"), TW.table(b, "today"))
        self.assertEqual(TW.table(b, "flat")[15], 0.0)


class TheTeamTable(unittest.TestCase):
    def test_this_week_is_one_and_never_negative(self):
        t = TW.table(reg_board(), "team")
        self.assertEqual(t[12], 1.0)
        self.assertTrue(all(v >= 0 for v in t.values()))

    def test_a_bye_is_zero_and_the_first_week_that_counts_is_one(self):
        b = playoff_board(BYE15)
        t = TW.table(b, "team")
        self.assertEqual(t[15], 0.0)
        self.assertEqual(t[16], 1.0)
        self.assertEqual(t[17], t[16])                           # both later weeks, the same spread and swing

    def test_out_of_both_paths_is_all_zero(self):
        b = playoff_board({str(w): {"title": 0.0, "last": 0.0} for w in (15, 16, 17)})
        self.assertEqual(set(TW.table(b, "team").values()), {0.0})

    def test_floor_at_zero_not_mean_normalised(self):
        b = reg_board()
        b["league_odds"]["swing"][1].update(playoff_if_win=0.2, playoff_if_lose=0.6, title_if_win=0.0,
                                            title_if_lose=0.1)   # a week where winning hurts (a tank)
        t = TW.table(b, "team")
        self.assertEqual(t[13], 0.0)                             # floored, not negative
        self.assertEqual(t[12], 1.0)                             # over this week, not the mean

    def test_later_sd_only_where_team_reads_it(self):
        b = reg_board()
        today, later = stakes.week_values(b), stakes.week_values(b, later_sd=True)
        self.assertEqual(today[12], later[12])                   # this week: the card
        self.assertLess(later[13]["win"], today[13]["win"])     # a later week's slope is below this week's
        self.assertEqual(stakes.week_values(b), today)          # the stakes lines keep today's numbers

    def test_plan_alt_and_ledger_entry(self):
        b = reg_board(p=0.95)
        e = TW.ledger_entry(b)
        self.assertEqual(e["mode"], "flat")
        self.assertEqual(set(e["plan_alt"]), {"today", "flat", "team"})
        self.assertEqual(e["plan_alt"]["flat"]["add"], "B")       # 4.5 flat-weighted points against 3.0
        self.assertEqual(e["plan_alt"]["flat"]["drop"], "D2")
        self.assertEqual(e["week_table"]["12"], 1.0)
        self.assertIsNone(TW.ledger_entry({"week": 12}))


class TheLedger(unittest.TestCase):
    def test_wide_doc_and_ledger_keep_each_team_s_table(self):
        import ledger
        import ledger_wide
        b = reg_board(p=0.95)
        b["team"] = {"roster_id": 4}
        book = {}
        ledger_wide.board_weights(book, b)
        ledger_wide.board_weights(book, {"team": {"roster_id": 5}})        # no odds: nothing logged
        self.assertEqual(set(book), {"4"})
        self.assertIn("plan_alt", book["4"])
        rec = {}
        ledger.update_weights(rec, {"generated_at": "t1", "weights": book})
        ledger.update_weights(rec, {"generated_at": "t2", "weights": book})    # unchanged: one copy
        self.assertEqual([x[0] for x in rec["weights"]["4"]], ["t1"])


if __name__ == "__main__":
    unittest.main()
