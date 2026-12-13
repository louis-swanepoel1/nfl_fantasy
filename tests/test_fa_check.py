"""The free-agent check (scripts/fa_check.py, owner 13 Dec 2026): the free agents Sleeper projects highest this
week, each "on your list" or with one plain reason. Offline, synthetic. Display only, in How this works."""
from __future__ import annotations

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import fa_check as F  # noqa: E402
import waivers  # noqa: E402

NOW = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)


def fact(pid, name, sleeper, **kw):
    return {"pid": pid, "name": name, "pos": "RB", "team": "DAL", "sleeper": sleeper, "ours": sleeper,
            "cant_play": None, "starter_q": None, "ros": 10.0, "drop_ros": 8.0, **kw}


class Explain(unittest.TestCase):
    def test_listed_reads_on_your_list(self):
        r = F.rows([fact("1", "A", 12.0)], {"1"})
        self.assertEqual(r, [{"pid": "1", "name": "A", "pos": "RB", "team": "DAL", "ours_listed": True, "reason": None}])

    def test_each_reason_fires_in_its_case(self):
        cases = {
            "can't play": (dict(cant_play="his game has kicked off"), "his game has kicked off"),
            "no gain": (dict(ros=7.0), F.REASONS["no_gain"]),
            "lower": (dict(ours=9.0), F.REASONS["lower"]),
            "starter questionable": (dict(starter_q="Smith"), "Smith is only Questionable"),
            "unvalued": (dict(ours=None), F.REASONS["unvalued"]),
            "not in our pool": (dict(in_pool=False, ros=None, ours=5.0), F.REASONS["unranked"]),
            "not in our pool, no number": (dict(in_pool=False, ros=None, ours=None), F.REASONS["unvalued"]),
            "else": ({}, F.REASONS["other"]),
        }
        for what, (kw, want) in cases.items():
            with self.subTest(what):
                self.assertEqual(F.rows([fact("1", "A", 12.0, **kw)], set())[0]["reason"], want)

    def test_reasons_go_in_order(self):
        f = fact("1", "A", 12.0, cant_play="on bye in Week 14", ros=1.0, ours=2.0, starter_q="S")
        self.assertEqual(F.explain(f), "on bye in Week 14")
        f["cant_play"] = None
        self.assertEqual(F.explain(f), F.REASONS["no_gain"])
        f["ros"] = 20.0
        self.assertEqual(F.explain(f), F.REASONS["lower"])
        f["ours"] = 12.0
        self.assertEqual(F.explain(f), "S is only Questionable")

    def test_waivers_own_gain_wins_over_the_position_floor(self):
        # the page pairs him with its own drop (any position); its gain decides, not my weakest at his position
        f = fact("1", "A", 12.0, ros=1.0, ours=12.0, gain=2.5)
        self.assertNotEqual(F.explain(f), F.REASONS["no_gain"])
        f = fact("1", "A", 12.0, ros=20.0, ours=12.0, gain=-0.4)
        self.assertEqual(F.explain(f), F.REASONS["no_gain"])

    def test_top_five_by_sleeper_and_no_number_in_a_row(self):
        facts = [fact(str(i), f"P{i}", float(i)) for i in range(1, 9)]
        r = F.rows(facts, set())
        self.assertEqual([x["name"] for x in r], ["P8", "P7", "P6", "P5", "P4"])
        self.assertFalse(any("sleeper" in x or any(ch.isdigit() for ch in (x["reason"] or "")) for x in r))

    def test_missing_sleeper_data_gives_an_empty_list(self):
        self.assertEqual(F.rows([], set()), [])
        self.assertEqual(F.rows([fact("1", "A", None)], set()), [])
        self.assertEqual(F.build(SimpleNamespace(), SimpleNamespace(waiver=None), [], {}, NOW), [])
        self.assertEqual(F.build(SimpleNamespace(), SimpleNamespace(waiver=None), [], {"targets": []}, NOW), [])

    def test_listed_ids_read_every_list(self):
        wv = {"targets": [{"player_id": "1"}], "second_look": [{"player_id": "2"}], "spikes": [{"player_id": "3"}],
              "kicker": {"stream": [{"player_id": "4"}]}}
        self.assertEqual(F.listed_ids(wv), {"1", "2", "3"})

    def test_the_plans_claim_and_shown_keeper_stashes_count_as_listed(self):
        wv = {"plan": {"steps": [{"kind": "claim", "add": {"id": "5"}}, {"kind": "hold"}]},
              "keeper_stash": {"rows": [{"id": str(i)} for i in range(10, 17)]}}
        self.assertEqual(F.listed_ids(wv), {"5", "10", "11", "12", "13", "14"})

    def test_flex_positions_come_from_the_league(self):
        rp = ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF", "BN", "BN"]
        self.assertEqual(set(F.flex_positions(rp)), {"RB", "WR", "TE"})
        self.assertEqual(set(F.flex_positions(["QB", "RB", "WR", "REC_FLEX", "BN"])), {"WR", "TE"})
        self.assertEqual(set(F.flex_positions(["QB", "SUPER_FLEX", "RB", "BN"])), set())
        self.assertEqual(F.flex_positions(["QB", "RB", "BN"]), ())

    def test_a_broken_rule_fails(self):
        with mock.patch.object(F, "LOWER_BY", 99.0):
            self.assertNotEqual(F.explain(fact("1", "A", 12.0, ours=9.0)), F.REASONS["lower"])
        with mock.patch.object(F, "listed_ids", return_value=set()):
            self.assertFalse(F.rows([fact("1", "A", 12.0)], F.listed_ids({}))[0]["ours_listed"])


def stubs(games=("DAL",), owned=("9",)):
    sps = {"1": {"position": "RB", "team": "DAL", "full_name": "Ann Back"},
           "2": {"position": "RB", "team": "DAL", "full_name": "Bo Starter", "injury_status": "Questionable"},
           "9": {"position": "RB", "team": "KC", "full_name": "Owned Guy"}}
    ctx = SimpleNamespace(matrix_values={"1": {"sleeper": 12.0, "value": 9.0}, "2": {"sleeper": 15.0, "value": 14.0},
                                         "9": {"sleeper": 20.0, "value": 20.0}},
                          cur=SimpleNamespace(games={(t, 14): {"kickoff": NOW} for t in games}))
    sps["3"] = {"position": "QB", "team": "DAL", "full_name": "Quin Back"}
    ctx.matrix_values["3"] = {"sleeper": 30.0, "value": 30.0}
    inp = SimpleNamespace(week=14, roster_id=11, sleeper_players=sps, league={"roster_positions": ["QB", "RB", "WR", "TE", "FLEX", "K", "DEF", "BN"]}, waiver={"rosters": [{"players": list(owned)}], "transactions": []})
    return ctx, inp


class Gather(unittest.TestCase):
    def facts(self, **kw):
        ctx, inp = stubs(**kw)
        wv = {"timing": {}, "_fa_pool": [{"player_id": "1", "ros": 7.0}]}
        with mock.patch.object(waivers, "kicked_off", return_value=False), \
                mock.patch.object(waivers, "availability", return_value={}), \
                mock.patch.object(waivers, "helps_this_week", return_value=True):
            return {f["pid"]: f for f in F.gather(ctx, inp, [{"pos": "RB", "on_ir": False, "ros": {"value": 8.0}}], wv, NOW)}

    def test_rostered_players_are_not_free_agents(self):
        self.assertNotIn("9", self.facts())

    def test_a_player_i_just_dropped_is_not_available(self):
        ctx, inp = stubs()
        inp.waiver["transactions"] = [{"status": "complete", "type": "free_agent", "leg": 14,
                                       "status_updated": NOW.timestamp() * 1000 - 3600e3, "drops": {"1": 11}}]
        with mock.patch.object(waivers, "kicked_off", return_value=False), \
                mock.patch.object(waivers, "availability", return_value={}), \
                mock.patch.object(waivers, "helps_this_week", return_value=True):
            got = {f["pid"] for f in F.gather(ctx, inp, [], {"timing": {}}, NOW)}
        self.assertNotIn("1", got)
        self.assertIn("2", got)

    def test_qb_k_def_are_not_in_the_check(self):
        self.assertNotIn("3", self.facts())

    def test_facts(self):
        f = self.facts()["1"]
        self.assertEqual((f["ros"], f["drop_ros"], f["starter_q"], f["cant_play"]), (7.0, 8.0, "Bo Starter", None))
        self.assertEqual(F.explain(f), F.REASONS["no_gain"])
        self.assertTrue(f["in_pool"])
        self.assertFalse(self.facts()["2"]["in_pool"])   # waivers never ranked him

    def test_starter_status_reads_the_shared_table(self):
        ctx, inp = stubs()
        for st, want in (("Q", "Bo Starter"), ("questionable", "Bo Starter"), ("Out", None), (None, None)):
            inp.sleeper_players["2"]["injury_status"] = st
            with self.subTest(st), mock.patch.object(waivers, "kicked_off", return_value=False), \
                    mock.patch.object(waivers, "availability", return_value={}), \
                    mock.patch.object(waivers, "helps_this_week", return_value=True):
                got = {f["pid"]: f for f in F.gather(ctx, inp, [], {"timing": {}}, NOW)}
                self.assertEqual(got["1"]["starter_q"], want)

    def test_bye(self):
        self.assertEqual(self.facts(games=())["1"]["cant_play"], "on bye in Week 14")

    def test_kicked_off_and_late_claim(self):
        ctx, inp = stubs()
        wv = {"timing": {}}
        with mock.patch.object(waivers, "kicked_off", return_value=True):
            f = {x["pid"]: x for x in F.gather(ctx, inp, [], wv, NOW)}
        self.assertEqual(f["1"]["cant_play"], "his game has kicked off")
        with mock.patch.object(waivers, "kicked_off", return_value=False), \
                mock.patch.object(waivers, "availability", return_value={}), \
                mock.patch.object(waivers, "helps_this_week", return_value=False):
            f = {x["pid"]: x for x in F.gather(ctx, inp, [], wv, NOW)}
        self.assertEqual(f["1"]["cant_play"], "a claim can't land before his game")


if __name__ == "__main__":
    unittest.main()
