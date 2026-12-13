"""A key teammate in doubt surfaces his backups on Players to gamble on (owner, 8 Dec 2026, the "Vaki
case": "sione vaki should be a suggested player. Gibbs went down with an injury"; reports/q_backup.md).
Synthetic teams only; offline, standard library."""
from __future__ import annotations

import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import fa_check  # noqa: E402
import spikes  # noqa: E402
import waivers  # noqa: E402

NOW = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)
KO = (NOW + timedelta(hours=6)).strftime("%Y-%m-%dT%H:%M:%SZ")       # his game still to come
KO_GONE = (NOW - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")  # kicked off, not final


class D:
    """Team XYZ: a lead back with 60% of the carries, a WR1 with 27% of the targets, two depth backs."""
    team = {("XYZ", w): {"tgt": 30.0, "car": 25.0} for w in range(1, 12)}
    by_team_week = {("XYZ", w): [{"player_id": "gL", "targets": 2, "carries": 15},
                                 {"player_id": "gW", "targets": 8, "carries": 0},
                                 {"player_id": "gB", "targets": 1, "carries": 4},
                                 {"player_id": "gC", "targets": 1, "carries": 2},
                                 {"player_id": "gS", "targets": 2, "carries": 0}] for w in range(1, 12)}

    @staticmethod
    def gsis_for(sp):
        return sp.get("gsis")


def players(lead=None, wr1=None, small=None):
    return {"L": {"full_name": "Lead Back", "team": "XYZ", "position": "RB", "injury_status": lead, "gsis": "gL"},
            "W": {"full_name": "Top Wideout", "team": "XYZ", "position": "WR", "injury_status": wr1, "gsis": "gW"},
            "B": {"full_name": "Backup One", "team": "XYZ", "position": "RB", "injury_status": None, "gsis": "gB"},
            "C": {"full_name": "Backup Two", "team": "XYZ", "position": "RB", "injury_status": None, "gsis": "gC"},
            "S": {"full_name": "Slot Guy", "team": "XYZ", "position": "WR", "injury_status": small, "gsis": "gS"}}


def cand(pid, pos, mates, this_week, ko=KO):
    prof = {"pos": pos, "team": "XYZ", "role": {"games": []}}
    return spikes.candidate(pid, pid, prof, {"value": 5.0}, {"exp_pts": this_week}, None, mates, None, False, None,
                            week=14, kickoff=ko)


def board(sps, pending=frozenset(), live=True, report=None, ko=KO, now=NOW, extra=()):
    """spikes.rank over the two backs (and any extra candidates), as waivers.build calls it."""
    cache, cs = {}, []
    for pid, pts in (("B", 7.5), ("C", 5.0)):
        m = spikes.mates_out(D, sps, "XYZ", "RB", 14, pid, lambda t: t, cache, pending=pending, live=live, report=report)
        cs.append(cand(pid, "RB", m, pts, ko))
    return {r["player_id"]: r for r in spikes.rank(cs + list(extra), now=now)}


class TestDoubtRows(unittest.TestCase):
    def test_questionable_key_back_surfaces_his_backups(self):
        rows = board(players(lead="Questionable"))
        self.assertEqual(set(rows), {"B", "C"})
        r = rows["B"]
        self.assertEqual(r["why"], "Lead Back (60% of the carries) is Questionable, so his backups could start")
        self.assertEqual(r["key_mate_doubt"]["name"], "Lead Back")
        self.assertEqual(r["key_mate_doubt"]["kind"], "questionable")
        self.assertIsNone(r["key_mate_out"])
        self.assertIn("mate_doubt", r["codes"])
        self.assertNotIn("mate_out", r["codes"])

    def test_measured_rate_never_the_out_sign(self):
        r = board(players(lead="Questionable"))["B"]
        self.assertEqual(r["rate"], spikes.DOUBT_RATE["questionable"]["usable"])
        self.assertNotEqual(r["rate"], spikes.RATE["mate_out"]["RB"])
        self.assertIn("listed Questionable missed 20%", r["history"])
        self.assertNotIn("beat their level", r["history"])

    def test_rate_is_labelled_usable_start_and_not_repeated(self):
        """The signs line reads "usable start N%" for this sign (never "hit", the beat-his-level label), and
        the history line doesn't show that number again (review, 13 Dec 2026)."""
        r = board(players(lead="Questionable"))["B"]
        self.assertEqual(r["rate_label"], spikes.RATE_LABEL)
        self.assertNotIn(f"{round(r['rate'] * 100)}%", r["history"])
        out = board(players(lead="Out"))["B"]
        self.assertIsNone(out["rate_label"])
        with open(os.path.join(os.path.dirname(__file__), "..", "index.html"), encoding="utf-8") as f:
            html = f.read()
        self.assertIn('esc(x.rate_label || "hit")', html)

    def test_no_fourth_backup(self):
        """Up to KEY_PER_MATE backups per teammate in doubt: a fourth with no other sign is not listed."""
        m = [{"name": "Lead Back", "share": 0.6, "status": "Questionable", "doubt": "questionable"}]
        rows = spikes.rank([cand(f"b{i}", "RB", m, 10.0 - i) for i in range(6)], now=NOW)
        self.assertEqual([r["player_id"] for r in rows], ["b0", "b1", "b2"])
        self.assertTrue(all(r["key_mate_doubt"] for r in rows))

    def test_doubt_sign_adds_nothing_to_the_score(self):
        """Its rate is a usable start (level with no sign), not a beat-his-level chance: score() skips it."""
        snap = {"code": "snap", "rate": 0.55}
        dbt = {"code": "mate_doubt", "rate": spikes.DOUBT_RATE["questionable"]["usable"]}
        self.assertEqual(spikes.score([snap, dbt], None), spikes.score([snap], None))
        self.assertEqual(spikes.score([dbt], None), 0.0)

    def test_projection_is_ours_untouched(self):
        rows = board(players(lead="Questionable"))
        self.assertEqual((rows["B"]["this_week"], rows["C"]["this_week"]), (7.5, 5.0))

    def test_doubtful_stays_the_out_sign_never_both(self):
        r = board(players(lead="Doubtful"))["B"]
        self.assertIsNotNone(r["key_mate_out"])
        self.assertIsNone(r["key_mate_doubt"])
        self.assertIn("mate_out", r["codes"])
        self.assertNotIn("mate_doubt", r["codes"])
        self.assertEqual(r["codes"].count("mate_out"), 1)

    def test_hurt_pending_is_a_doubt_row_with_its_own_rate(self):
        r = board(players(lead="Out"), pending=frozenset({"L"}))["B"]
        self.assertEqual(r["key_mate_doubt"]["kind"], "hurt")
        self.assertIsNone(r["key_mate_out"])
        self.assertIn("listed Out, not ruled on yet", r["why"])
        self.assertEqual(r["rate"], spikes.DOUBT_RATE["hurt"]["usable"])
        self.assertIn("missed 44%", r["history"])

    def test_ruled_out_takes_the_out_path(self):
        r = board(players(lead="Out"))["B"]
        self.assertIsNotNone(r["key_mate_out"])
        self.assertIsNone(r["key_mate_doubt"])
        self.assertEqual(r["why"], "Lead Back (60% of the carries) is out")

    def test_cleared_stops(self):
        self.assertEqual(board(players(lead=None)), {})

    def test_kickoff_stops_the_doubt_sign(self):
        self.assertEqual(board(players(lead="Questionable"), ko=KO_GONE), {})
        # The teammate-out sign keeps to its own rule (until the game is final).
        self.assertIn("B", board(players(lead="Out"), ko=KO_GONE))

    def test_unknown_listing_counts_as_questionable(self):
        r = board(players(lead="Game-Time Decision"))["B"]
        self.assertEqual(r["key_mate_doubt"]["kind"], "questionable")
        self.assertIn("listed Game-Time Decision (in doubt)", r["why"])

    def test_sleeper_only_status_counts(self):
        # Live: no nflverse listing, Sleeper says Questionable.
        self.assertIn("B", board(players(lead="Questionable"), live=True, report={}))

    def test_more_serious_of_report_and_sleeper(self):
        # Live: the report says Questionable, Sleeper hasn't caught up.
        self.assertEqual(board(players(lead=None), live=True, report={"gL": "Questionable"})["B"]["key_mate_doubt"]["kind"],
                         "questionable")
        # Live: Sleeper Out beats the report's Questionable: the out path, not both.
        r = board(players(lead="Out"), live=True, report={"gL": "Questionable"})["B"]
        self.assertIsNotNone(r["key_mate_out"])
        self.assertIsNone(r["key_mate_doubt"])
        # A replay with the week's report reads the report alone (Sleeper's file is today's).
        self.assertEqual(board(players(lead="Questionable"), live=False, report={"gX": "Out"}), {})

    def test_not_a_key_role_does_not_fire(self):
        sps = players(small="Questionable")      # Slot Guy: 7% of the targets
        cache = {}
        m = spikes.mates_out(D, sps, "XYZ", "WR", 14, "Z", lambda t: t, cache)
        self.assertEqual([x.get("doubt") for x in m], ["questionable"])
        self.assertEqual(spikes.rank([cand("Z", "WR", m, 6.0)], now=NOW), [])

    def test_surfaced_beyond_the_six_rows(self):
        stacked = [{**cand(f"s{i}", "WR", [], 9.0), "games": [{"played": True, "healthy": True, "snap": 0.8, "share": 0.3,
                                                                "carry_share": 0.0}, {"played": True, "healthy": True, "snap": 0.5,
                                                                "share": 0.1, "carry_share": 0.0}] * 3}
                   for i in range(spikes.MAX_ROWS + 2)]
        ids = list(board(players(lead="Questionable"), extra=stacked))
        self.assertIn("B", ids)
        self.assertIn("C", ids)


class TestQuestionableAdd(unittest.TestCase):
    def test_named_add_is_returned_and_counted_by_fa_check(self):
        doubts = [{"name": "Starter Back", "p_play": 0.3, "status": "Questionable", "fits": ("RB",), "kickoff": KO,
                   "cover": 2.0}]
        fas = [{"id": "fa1", "name": "Free Runner", "pos": "RB", "exp_pts": 8.0, "kickoff": KO}]
        got = waivers.questionable_add(doubts, fas, NOW, {})
        self.assertIsNotNone(got)
        self.assertEqual(got[1]["id"], "fa1")
        line = waivers.questionable_line(doubts, fas, NOW, {})
        self.assertIn("Runner is the best add before his game", line)
        self.assertIn("fa1", fa_check.listed_ids({"questionable_add": {"id": "fa1", "name": "Free Runner"}}))
        self.assertNotIn("fa1", fa_check.listed_ids({}))

    def test_no_add_when_he_will_likely_play(self):
        doubts = [{"name": "Starter Back", "p_play": 0.8, "status": "Questionable", "fits": ("RB",), "kickoff": KO,
                   "cover": 2.0}]
        fas = [{"id": "fa1", "name": "Free Runner", "pos": "RB", "exp_pts": 8.0, "kickoff": KO}]
        self.assertIsNone(waivers.questionable_add(doubts, fas, NOW, {}))


class TestBoardWrapperReadsTheReport(unittest.TestCase):
    """waivers.mates_out passes this week's nflverse report, so the more serious status counts."""

    def test_report_questionable_reaches_the_rows(self):
        sps = players(lead=None)
        ctx = SimpleNamespace(cur=D, matrix_values={})
        inp = SimpleNamespace(sleeper_players=sps, injury_source="sleeper", week=14,
                              injuries=[{"week": 14, "gsis_id": "gL", "full_name": "Lead Back", "team": "XYZ",
                                         "report_status": "Questionable"}])
        m = waivers.mates_out(ctx, inp, "XYZ", "RB", 14, "B", {})
        self.assertEqual([(x["name"], x.get("doubt")) for x in m], [("Lead Back", "questionable")])


if __name__ == "__main__":
    unittest.main()
