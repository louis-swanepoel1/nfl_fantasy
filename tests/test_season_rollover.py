"""Season rollover (backlog O1, D1/D2/D5/D6; scripts/season_state.py, reports/season_rollover_build.md).

Synthetic Sleeper leagues: (a) in season today -> nothing changes; (b) season complete, no renewal ->
off-season mode on the finished league; (c) renewed league pre_draft with traded 2027 picks -> keepers
and picks from the new league. Standard library only."""
import copy
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_board as BB  # noqa: E402
import keepers as K  # noqa: E402
import season_state as SS  # noqa: E402
import trades as T  # noqa: E402
from test_trades import OFFER_KEYS, build, no_sixth, sixth_keepers  # noqa: E402

OLD_ID, NEW_ID = "1300000000000000001", "1400000000000000001"


def league(status, season=2026, lid=OLD_ID, prev="1180793812712361984"):
    return {"league_id": lid, "season": str(season), "status": status, "previous_league_id": prev,
            "draft_id": f"d{season}", "settings": {"trade_deadline": 12}}


def old_rosters():
    return [{"roster_id": 11, "owner_id": "u_me", "players": ["p1", "p2"], "reserve": [], "starters": ["p1"]},
            {"roster_id": 3, "owner_id": "u_c", "players": ["p3"], "reserve": [], "starters": ["p3"]},
            {"roster_id": 10, "owner_id": "u_s", "players": ["p4", "p5"], "reserve": ["p6"], "starters": ["p4"]}]


def new_rosters():
    # Renewed: the owner of old roster 3 now holds roster 4 and vice versa for a new id; a trade moved p5 to me.
    return [{"roster_id": 11, "owner_id": "u_me", "players": ["p1", "p2", "p5"], "reserve": []},
            {"roster_id": 4, "owner_id": "u_c", "players": ["p3"], "reserve": []},
            {"roster_id": 10, "owner_id": "u_s", "players": ["p4"], "reserve": ["p6"]}]


NEW_TRADED = [  # 2027 picks traded in the renewed league (its roster ids): u_c's 2nd to me, my 6th to u_s
    {"season": "2027", "round": 2, "roster_id": 4, "owner_id": 11, "previous_owner_id": 4},
    {"season": "2027", "round": 6, "roster_id": 11, "owner_id": 10, "previous_owner_id": 11},
]


class FakeF:
    def __init__(self, routes):
        self.routes = routes
        self.calls = []

    def sleeper_cached(self, path, max_age=0):
        self.calls.append(path)
        return copy.deepcopy(self.routes.get(path))


def renewed_routes(status="pre_draft"):
    return {"/user/u_me/leagues/nfl/2027": [{"league_id": "other", "previous_league_id": "x"},
                                            {**league(status, 2027, NEW_ID, OLD_ID)}],
            f"/league/{NEW_ID}": league(status, 2027, NEW_ID, OLD_ID),
            "/draft/d2027": {"settings": {"rounds": 13}},
            f"/league/{NEW_ID}/rosters": new_rosters(),
            f"/league/{NEW_ID}/traded_picks": NEW_TRADED}


def inputs():
    return SimpleNamespace(rosters=old_rosters(), roster_id=11, roster_players=["p1", "p2"], reserve=[],
                           starters=["p1"], waiver={"rosters": old_rosters(), "transactions": []},
                           trade_inputs={"traded_picks": [{"season": "2027", "round": 3, "roster_id": 3,
                                                           "owner_id": 10}], "rounds": 13, "seasons": {}},
                           season_state=None)


def run_offseason(lg, f, schedule=()):
    inp, warnings = inputs(), []
    nxt = K.successor_league(f, lg, "u_me")
    BB.offseason(inp, f, lg, nxt, list(schedule), warnings)
    return inp, warnings


class Detect(unittest.TestCase):
    def test_in_season_is_none(self):
        for st in ("in_season", "pre_draft", "drafting", None):
            self.assertIsNone(SS.detect(league(st)), st)

    def test_complete_without_renewal(self):
        s = SS.detect(league("complete"))
        self.assertEqual((s["mode"], s["season"], s["next_season"], s["renewed"]), ("offseason", 2026, 2027, False))
        self.assertEqual(s["headline"], "Season over. Keepers are open.")
        self.assertEqual(s["views"], ["keepers", "trades"])

    def test_complete_with_renewal_must_link_back(self):
        s = SS.detect(league("complete"), league("pre_draft", 2027, NEW_ID, OLD_ID))
        self.assertTrue(s["renewed"])
        self.assertEqual((s["next_league_id"], s["next_status"]), (NEW_ID, "pre_draft"))
        self.assertFalse(SS.detect(league("complete"), league("pre_draft", 2027, NEW_ID, "someone else"))["renewed"])

    def test_config_switch_waits_for_nflverse(self):
        sched = [{"season": "2026", "home_score": "24"}, {"season": "2027", "home_score": "NA"},
                 {"season": "2027", "home_score": ""}]
        self.assertFalse(SS.config_switch_ready(sched, 2027))
        self.assertTrue(SS.config_switch_ready(sched + [{"season": "2027", "home_score": "17"}], 2027))

    def test_fit_window(self):                     # D6: no hard-coded season or week
        self.assertEqual(SS.fit_window(league("complete")), (2026, 18))
        self.assertEqual(SS.fit_window(league("complete", 2020)), (2020, 17))
        self.assertEqual(SS.fit_window(league("in_season"), {"season": "2026", "week": 12}), (2026, 11))
        self.assertEqual(SS.fit_window(league("in_season", 2027), {"season": "2026", "week": 18}), (2026, 18))   # no graded week yet: the season before, complete
        self.assertEqual(SS.fit_window(league("in_season"), {"season": "2026", "week": 30}), (2026, 18))
        self.assertEqual(SS.fit_window(league("pre_draft", 2027), {"season": "2027", "week": 1}), (2026, 18))


class BuildPath(unittest.TestCase):
    def test_a_in_season_changes_nothing(self):
        f = FakeF(renewed_routes())
        inp, warnings = run_offseason(league("in_season"), f)
        self.assertEqual(vars(inp), vars(inputs()))
        self.assertEqual(warnings, [])
        self.assertEqual(f.calls, [])              # in season: Sleeper isn't asked for next season at all
        board = {"suggestions": [{"say": "x"}], "waivers": {"plan": {}}, "start_sit": {"rows": []}, "future": {}}
        self.assertEqual(SS.finish(copy.deepcopy(board), inp.season_state), board)

    def test_b_complete_no_renewal_reads_finished_league(self):
        inp, warnings = run_offseason(league("complete"), FakeF({}))
        self.assertEqual(inp.season_state["mode"], "offseason")
        self.assertFalse(inp.season_state["renewed"])
        self.assertEqual(inp.rosters, old_rosters())
        self.assertEqual(inp.trade_inputs, inputs().trade_inputs)
        self.assertEqual(warnings, [])
        b = SS.finish({"suggestions": [{"say": "Bid $4"}], "waivers": {"plan": {"steps": [1]}},
                       "start_sit": {"rows": [1]}, "future": {"weeks": []}, "keepers": {"k": 1}, "trades": {"t": 1}},
                      inp.season_state)
        self.assertEqual(b["suggestions"], [])
        self.assertEqual(b["waivers"], {"season_over": "Season over. Keepers are open."})
        self.assertNotIn("start_sit", b)
        self.assertNotIn("future", b)
        self.assertEqual((b["keepers"], b["trades"]), ({"k": 1}, {"t": 1}))
        self.assertEqual(b["season_state"]["views"], ["keepers", "trades"])

    def test_c_renewed_league_supplies_rosters_and_picks(self):
        inp, warnings = run_offseason(league("complete"), FakeF(renewed_routes()))
        self.assertTrue(inp.season_state["renewed"])
        self.assertEqual(warnings, [])             # read, so no "not counted yet" warning
        by = {r["roster_id"]: r for r in inp.rosters}
        self.assertEqual(sorted(by), [3, 10, 11])  # the finished league's ids: team-keyed inputs keep working
        self.assertEqual(by[11]["players"], ["p1", "p2", "p5"])
        self.assertEqual(by[3]["players"], ["p3"])   # new roster 4, same owner
        self.assertEqual(by[10]["players"], ["p4"])
        self.assertEqual(inp.roster_players, ["p1", "p2", "p5"])
        self.assertEqual(inp.starters, [])
        self.assertEqual(inp.waiver["rosters"], inp.rosters)
        tp = inp.trade_inputs["traded_picks"]
        self.assertNotIn({"season": "2027", "round": 3, "roster_id": 3, "owner_id": 10}, tp)   # the old league's
        own = K.picks_owned([3, 10, 11], 2027, tp, inp.trade_inputs["rounds"])
        self.assertEqual(own[11].get(2), 2)
        self.assertNotIn(2, own[3])
        self.assertNotIn(6, own[11])
        self.assertEqual(own[10].get(6), 2)

    def test_renewal_not_readable_keeps_the_warning(self):
        routes = renewed_routes()
        routes[f"/league/{NEW_ID}/rosters"] = []
        inp, warnings = run_offseason(league("complete"), FakeF(routes))
        self.assertEqual(inp.rosters, old_rosters())
        self.assertTrue(warnings and "Sleeper has opened the 2027 league" in warnings[0])

    def test_config_switch_note(self):
        inp, warnings = run_offseason(league("complete"), FakeF(renewed_routes("in_season")),
                                      [{"season": "2027", "home_score": "21"}])
        self.assertEqual(warnings, [f"nflverse has 2027 games: set config.json's league_id to {NEW_ID}."])

    def test_same_answer_any_order(self):
        a = SS.roster_map(old_rosters(), new_rosters())
        b = SS.roster_map(list(reversed(old_rosters())), list(reversed(new_rosters())))
        self.assertEqual(a, b)
        self.assertEqual(a, {11: 11, 4: 3, 10: 10})

    def test_owner_match_beats_an_id_fallback(self):
        # a new owner on roster 1 must not take roster 1 from its owner, who moved to roster 2
        old = [{"roster_id": 1, "owner_id": "A"}, {"roster_id": 2, "owner_id": "B"}]
        new = [{"roster_id": 1, "owner_id": "C"}, {"roster_id": 2, "owner_id": "A"},
               {"roster_id": 3, "owner_id": "B"}]
        self.assertEqual(SS.roster_map(old, new), {2: 1, 3: 2})


def off(u):
    u = copy.deepcopy(u)
    u.update(week=18, offseason=True, faab_per_dollar=0.0)
    return u


class GetAPick(unittest.TestCase):
    """D2: off-season, Get a pick reopens on next-season terms (KEEPER_BASIS): pick swaps and players, no FAAB."""
    def test_reopens_on_keeper_basis(self):
        b = build(off(no_sixth()))
        six = b["pick_hunt"]["rounds"]["6"]
        self.assertTrue(six["open"])
        self.assertEqual(six["basis"], T.KEEPER_BASIS)
        self.assertEqual(b["pick_hunt"]["notes"][0], T.KEEPER_BASIS)
        self.assertEqual(b["notes"][0], T.KEEPER_BASIS)
        opts = [o for t in six["teams"] for o in t["options"]]
        self.assertTrue(opts)
        for o in opts:
            self.assertLessEqual(OFFER_KEYS, set(o))
            self.assertIn(o["kind"], ("picks", "player"))
            self.assertFalse([x for x in o["give"] if x["kind"] == "faab"])
            self.assertEqual((o["my_ros"], o["their_ros"]), (0.0, 0.0))
            self.assertGreater(o["my_gain"], 0)
            self.assertGreaterEqual(o["their_gain"], 0)
            self.assertEqual(o["get"][0]["round"], 6)
        self.assertNotIn("Closed", six["head"])
        self.assertEqual(b["ideas"], [])           # no rest-of-season offers off-season

    def test_no_deadline_league_still_has_no_in_season_offers(self):
        u = off(no_sixth())
        u["deadline_week"] = 0
        self.assertEqual(build(u)["ideas"], [])

    def test_a_needed_pick_stays_not_for_sale(self):
        six = build(off(sixth_keepers(skattle_sixths=1)))["pick_hunt"]["rounds"]["6"]
        self.assertTrue(all(t["mark"].startswith("needs it for ") for t in six["teams"]))
        self.assertTrue(six["head"].startswith("No team can spare a 2027 6th"))
        six = build(off(sixth_keepers()))["pick_hunt"]["rounds"]["6"]
        self.assertEqual([t["name"] for t in six["teams"]][-1], "Contender")
        self.assertTrue(all("Contender needs it for C RB" in o["why"] for o in six["teams"][-1]["options"]))

    def test_in_season_after_deadline_unchanged(self):
        u = no_sixth()
        u["week"] = 13
        six = build(u)["pick_hunt"]["rounds"]["6"]
        self.assertFalse(six["open"])
        self.assertNotIn("basis", six)
        self.assertTrue(all(not t["options"] for t in six["teams"]))

    def test_same_answer_every_run(self):
        self.assertEqual(build(off(no_sixth()))["pick_hunt"], build(off(no_sixth()))["pick_hunt"])


class OffseasonProspects(unittest.TestCase):
    """D5: keepers.set_prospect_offseason runs off-season once next season's rookie class is known."""
    def fake(self, draft):
        calls = []
        mod = SimpleNamespace(_PROSPECT={"draft": draft}, ROOKIE_COMP_PICK=100,
                              set_prospect_offseason=lambda *a: calls.append(a))
        return mod, calls

    def test_waits_for_the_rookie_class(self):
        mod, calls = self.fake({"s1": (2026, 40), "s2": (2025, 10)})
        self.assertFalse(SS.set_offseason_prospects(mod, "hist", {}, 2026, {}))
        self.assertEqual(calls, [])

    def test_wired_with_next_teams_and_rookies(self):
        mod, calls = self.fake({"s1": (2026, 40), "r1": (2027, 64), "r2": (2027, 150), "r3": (2027, 10)})
        sp = {"s1": {"team": "BUF", "position": "WR"}, "r1": {"team": "BUF", "position": "WR"},
              "r2": {"team": "BUF", "position": "WR"}, "r3": {"team": None, "position": "RB"}}
        ids = {"s1": "g1", "r1": "g2"}
        self.assertTrue(SS.set_offseason_prospects(mod, "hist", ids, 2026, sp))
        (hist, id_map, season, nt, drafted), = calls
        self.assertEqual((hist, season), ("hist", 2026))
        self.assertEqual(nt, {"g1": "BUF", "g2": "BUF"})
        self.assertEqual(set(drafted), {("BUF", "WR")})            # past pick 100 and teamless left out
        self.assertAlmostEqual(drafted[("BUF", "WR")], 0.3679, places=3)

    def test_real_setter_reads_offseason_inputs(self):
        hist = SimpleNamespace(games={"g1": [((2026, 17), {"team": "BUF", "pos": "WR", "tgt": 5, "car": 0})],
                                      "g9": [((2026, 17), {"team": "BUF", "pos": "WR", "tgt": 5, "car": 0})]})
        saved = dict(K._PROSPECT)
        try:
            K._PROSPECT["draft"] = {"s1": (2026, 40), "r1": (2027, 20)}
            SS.set_offseason_prospects(K, hist, {"s1": "g1"}, 2026,
                                       {"s1": {"team": "BUF"}, "r1": {"team": "BUF", "position": "WR"}})
            x = K._PROSPECT["offseason"]["s1"]
            self.assertEqual(x["moved"], 0.0)
            self.assertAlmostEqual(x["vac"], 0.5)                  # g9 isn't on BUF next season
            self.assertGreater(x["comp"], 0)
        finally:
            K._PROSPECT.clear()
            K._PROSPECT.update(saved)


if __name__ == "__main__":
    unittest.main()
