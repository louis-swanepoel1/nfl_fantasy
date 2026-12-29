"""Offline tests for next season's draft board (scripts/draft_board.py). No network."""
import json
import math
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import draft_board as DB  # noqa: E402
import keepers as K  # noqa: E402
import model as MD  # noqa: E402

NOW = datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc)
PARAMS = {
    "carryover": {pos: {"alpha": -10.0, "beta": 10.0, "gamma_age": -4.0, "delta_games": 5.0, "sd": 50.0, "n": 100}
                  for pos in K.POSITIONS},
    "pick_curve": {"a": 80.0, "b": 0.04, "c": 10.0, "n": 400, "resid_sd": 30.0},
    "replacement": {"QB": 230.0, "RB": 140.0, "WR": 140.0, "TE": 115.0, "K": 105.0, "DEF": 100.0},
    "rule": {"teams": 12},
}


sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/assets_skip.py
from assets_skip import needs_assets  # noqa: E402  (private assets: skip with the reason when absent)


def rec(pid, adp, pos="WR", first="A", last="B", **extra):
    """One Sleeper season-projection record, with projected points beside the ADP (as Sleeper serves it)."""
    stats = {"adp_ppr": adp, "adp_half_ppr": adp + 1, "adp_std": 999.0, "pts_ppr": 250.0, "pts_half_ppr": 220.0,
             "rec_yd": 1200.0, "gp": 17.0, **extra}
    return {"player_id": pid, "team": "SEA", "updated_at": 1796633451394, "stats": stats,
            "player": {"first_name": first, "last_name": last, "position": pos, "team": "SEA"}}


class AdpParse(unittest.TestCase):
    def test_points_are_stripped(self):
        out = DB.parse_adp([rec("1", 3.4), rec("2", 999.0), rec("3", 12.0, pos="RB")])
        self.assertEqual(set(out), {"1", "3"})                      # no PPR ADP: left out
        self.assertEqual(out["1"]["adp"], {"adp_ppr": 3.4, "adp_half_ppr": 4.4})   # 999 dropped too
        blob = json.dumps(out)
        for k in ("pts_", "rec_yd", "gp"):
            self.assertNotIn(k, blob)
        self.assertEqual(out["1"]["name"], "A B")

    def test_fetch_caches_stripped_and_reuses(self):
        calls = []

        def get(url):
            calls.append(url)
            pos = url.split("position%5B%5D=")[1].split("&")[0]
            return [rec("9", 1.6, pos="RB")] if pos == "RB" else []
        with tempfile.TemporaryDirectory() as d:
            a = DB.fetch_adp(Path(d), 2027, NOW, get=get)
            self.assertEqual(len(calls), len(DB.ADP_POS))
            self.assertTrue(all("projections/nfl/2027" in u and "order_by=adp_ppr" in u for u in calls))
            self.assertEqual(a["players"]["9"]["adp"]["adp_ppr"], 1.6)
            text = (Path(d) / "sleeper_adp_2027.json").read_text()
            self.assertNotIn("pts_ppr", text)
            self.assertNotIn("rec_yd", text)
            DB.fetch_adp(Path(d), 2027, NOW, get=get)           # fresh cache: no new calls
            self.assertEqual(len(calls), len(DB.ADP_POS))

            def broken(url):
                raise OSError("down")
            b = DB.fetch_adp(Path(d), 2027, NOW, get=broken, max_age=-1)   # stale and the fetch fails: the cache
            self.assertEqual(b["players"]["9"]["adp"]["adp_ppr"], 1.6)

    def test_history_records_changes_only(self):
        with tempfile.TemporaryDirectory() as d:
            p = DB.history_path(Path(d), 2026, 2027, None)
            self.assertEqual(p.name, "sleeper_adp_hist_2027.json")
            self.assertEqual(DB.history_path(Path(d), 2026, 2027, "/led"), Path("/led/2026/adp_2027.json"))
            a = {"season": 2027, "fetched_at": "x", "updated": "u", "players": DB.parse_adp([rec("1", 3.0)])}
            self.assertTrue(DB.record_adp(a, p, NOW))
            self.assertFalse(DB.record_adp(a, p, NOW))
            a2 = {**a, "players": DB.parse_adp([rec("1", 4.0)])}
            self.assertTrue(DB.record_adp(a2, p, NOW))
            h = json.loads(p.read_text())
            self.assertEqual([s["adp"]["1"][0] for s in h["snapshots"]], [3.0, 4.0])
            self.assertEqual(h["snapshots"][0]["first_seen"], "2026-12-07T12:00:00Z")
            self.assertNotIn("pts", p.read_text())


def ecr_row(page, fid, ecr, pos="WR", date="2026-12-04", team="SEA"):
    return {"fp_page": f"/nfl/rankings/{page}.php", "id": fid, "pos": pos, "team": team, "ecr": str(ecr),
            "scrape_date": date}


class ExpertRanks(unittest.TestCase):
    def test_matched_by_id_map_not_name(self):
        rows = [ecr_row("dynasty-overall", "100", 1.5), ecr_row("dynasty-overall", "200", 2.5),
                ecr_row("dynasty-overall", "300", 3.0, pos="RB"), ecr_row("dynasty-overall", "", 9.0, pos="DST", team="JAC")]
        e = DB.expert_ranks(rows, {"100": "s1", "200": "s2", "300": "s3"}, 2027)
        self.assertEqual(e["list"], "dynasty")
        self.assertIn("dynasty", e["label"])
        self.assertEqual(e["scrape_date"], "2026-12-04")
        self.assertEqual(e["ranks"]["s1"], {"rank": 1, "pos_rank": "WR1"})
        self.assertEqual(e["ranks"]["s3"], {"rank": 3, "pos_rank": "RB1"})
        self.assertEqual(e["ranks"]["JAX"]["pos_rank"], "DEF1")        # a defense by team code
        # A wrong map entry moves the rank with the id: nothing reads the player's name.
        e2 = DB.expert_ranks(rows, {"100": "s2", "200": "s1"}, 2027)
        self.assertEqual(e2["ranks"]["s2"]["rank"], 1)

    def test_redraft_preseason_once_it_exists(self):
        dyn = [ecr_row("dynasty-overall", "100", 5.0), ecr_row("dynasty-overall", "200", 1.0)]
        old_pre = [ecr_row("ppr-cheatsheets", "100", 1.0, date="2026-09-04")]     # this season's: not next season's
        self.assertEqual(DB.expert_ranks(dyn + old_pre, {"100": "s1", "200": "s2"}, 2027)["list"], "dynasty")
        new_pre = [ecr_row("ppr-cheatsheets", "100", 1.0, date="2027-03-01"),
                   ecr_row("ppr-cheatsheets", "200", 2.0, date="2027-03-01")]
        e = DB.expert_ranks(dyn + new_pre, {"100": "s1", "200": "s2"}, 2027)
        self.assertEqual(e["list"], "redraft")
        self.assertEqual(e["ranks"]["s1"]["rank"], 1)
        self.assertEqual(e["scrape_date"], "2027-03-01")

    def test_no_list(self):
        self.assertIsNone(DB.expert_ranks([ecr_row("ppr-wr", "100", 1.0)], {"100": "s1"}, 2027))


def roster(rid, wins, pts, players=()):
    return {"roster_id": rid, "settings": {"wins": wins, "losses": 24 - wins, "ties": 0, "fpts": pts, "fpts_decimal": 0},
            "players": list(players), "owner_id": f"u{rid}"}


class DraftOrder(unittest.TestCase):
    def test_reverse_standings_before_the_brackets(self):
        rs = [roster(1, 10, 1500), roster(2, 20, 1400), roster(3, 10, 1600), roster(4, 5, 1000)]
        order = DB.standings(rs)
        self.assertEqual(order, [2, 3, 1, 4])                   # wins, then points for
        place, basis = DB.final_places(order, 2)
        self.assertEqual(basis, "standings")
        self.assertEqual(DB.draft_slots(place), {1: 4, 2: 1, 3: 3, 4: 2})   # last place picks first
        self.assertEqual(DB.weeks_played(rs, True), 12)

    def test_brackets_reproduce_the_2025_order(self):
        """This league's 2024 brackets (Sleeper, roster ids) gave the 2025 draft order exactly."""
        wb = [{"r": 1, "m": 1, "t1": 1, "t2": 12, "w": 12, "l": 1}, {"r": 1, "m": 2, "t1": 4, "t2": 9, "w": 4, "l": 9},
              {"r": 2, "m": 3, "t1": 5, "t2": 4, "w": 4, "l": 5}, {"r": 2, "m": 4, "t1": 11, "t2": 12, "w": 12, "l": 11},
              {"r": 2, "m": 5, "p": 5, "t1": 9, "t2": 1, "w": 1, "l": 9},
              {"r": 3, "m": 6, "p": 1, "t1": 4, "t2": 12, "w": 4, "l": 12},
              {"r": 3, "m": 7, "p": 3, "t1": 5, "t2": 11, "w": 5, "l": 11}]
        lb = [{"r": 1, "m": 1, "t1": 8, "t2": 7, "w": 7, "l": 8}, {"r": 1, "m": 2, "t1": 10, "t2": 3, "w": 10, "l": 3},
              {"r": 2, "m": 3, "t1": 6, "t2": 10, "w": 10, "l": 6}, {"r": 2, "m": 4, "t1": 2, "t2": 7, "w": 2, "l": 7},
              {"r": 2, "m": 5, "p": 5, "t1": 3, "t2": 8, "w": 3, "l": 8},
              {"r": 3, "m": 6, "p": 1, "t1": 10, "t2": 2, "w": 10, "l": 2},
              {"r": 3, "m": 7, "p": 3, "t1": 6, "t2": 7, "w": 7, "l": 6}]
        order = [5, 1, 11, 9, 12, 4, 10, 7, 8, 3, 2, 6]
        place, basis = DB.final_places(order, 6, wb, lb)
        self.assertEqual(basis, "brackets")
        slots = DB.draft_slots(place)
        self.assertEqual([slots[s] for s in range(1, 13)], [10, 2, 7, 6, 3, 8, 9, 1, 11, 5, 12, 4])

    def test_partial_brackets(self):
        wb = [{"r": 1, "m": 1, "t1": 1, "t2": 2}, {"p": 1, "m": 2, "w": 2, "l": 1}]
        lb = [{"r": 1, "m": 1, "t1": 3, "t2": 4}]          # toilet bowl not played yet
        place, basis = DB.final_places([1, 2, 3, 4], 2, wb, lb)
        self.assertEqual(basis, "standings and brackets")
        self.assertEqual(place, {2: 1, 1: 2, 3: 3, 4: 4})

    def test_snake_with_traded_picks(self):
        slots = {1: 4, 2: 1, 3: 3, 4: 2}
        tp = [{"season": "2027", "round": 2, "roster_id": 4, "owner_id": 2},
              {"season": "2026", "round": 1, "roster_id": 1, "owner_id": 3}]     # another season: ignored
        picks = DB.pick_table(slots, 3, tp, 2027)
        self.assertEqual([(p["label"], p["orig"], p["holder"]) for p in picks[:8]],
                         [("1.01", 4, 4), ("1.02", 1, 1), ("1.03", 3, 3), ("1.04", 2, 2),
                          ("2.01", 2, 2), ("2.02", 3, 3), ("2.03", 1, 1), ("2.04", 4, 2)])
        self.assertEqual(picks[8]["orig"], 4)                     # round 3 forward again
        lin = DB.pick_table(slots, 2, [], 2027, kind="linear")
        self.assertEqual(lin[4]["orig"], 4)
        rr = DB.pick_table(slots, 4, [], 2027, reversal_round=3)  # third-round reversal: 3 repeats 2's direction
        self.assertEqual([rr[i]["orig"] for i in (4, 8, 12)], [2, 2, 4])


class Keepers(unittest.TestCase):
    def test_same_round_rule_and_picks(self):
        # Two keepers both costing a 5th; the team holds one 5th: the second moves to its 4th.
        rows = [{"id": "a", "name": "A", "pos": "WR", "value": 30.0, "cost_round": 5},
                {"id": "b", "name": "B", "pos": "RB", "value": 20.0, "cost_round": 5}]
        owned = {r: 1 for r in range(1, 14)}
        t = K.team_keepers(rows, owned)
        self.assertEqual(sorted((b["id"], b["round"]) for b in t["best"]), [("a", 5), ("b", 4)])
        slots = {1: 2, 2: 1}
        picks = DB.pick_table(slots, 6, [], 2027)
        left = DB.place_keepers(picks, {1: [{"id": b["id"], "round": b["round"]} for b in t["best"]]})
        self.assertEqual(left, [])
        used = {p["keeper"]: p["label"] for p in picks if p.get("keeper")}
        self.assertEqual(used, {"a": "5.02", "b": "4.01"})
        # Two picks held in a round: the later one is used.
        picks2 = DB.pick_table(slots, 2, [{"season": 2027, "round": 1, "roster_id": 2, "owner_id": 1}], 2027)
        DB.place_keepers(picks2, {1: [{"id": "a", "round": 1}]})
        self.assertEqual([p["label"] for p in picks2 if p.get("keeper")], ["1.02"])
        # No pick in that round: reported, not placed.
        self.assertEqual(DB.place_keepers(DB.pick_table(slots, 2, [], 2027), {1: [{"id": "z", "round": 9}]})[0]["id"], "z")

    def test_my_picks_dividers(self):
        slots = {1: 2, 2: 1}
        picks = DB.pick_table(slots, 3, [{"season": 2027, "round": 3, "roster_id": 2, "owner_id": 1}], 2027)
        DB.place_keepers(picks, {2: [{"id": "k2", "round": 1}], 1: [{"id": "k1", "round": 2}]})
        mp = DB.my_picks(picks, 1, ["p1", "p2", "p3", "p4", "p5"], {2: "Two"})
        # 1.01 keeper (team 2), 1.02 mine, 2.01 mine keeper, 2.02 theirs, 3.01 via Two, 3.02 mine
        self.assertEqual([(p["label"], p["after"], p.get("keeper"), p.get("via")) for p in mp],
                         [("1.02", 0, None, None), ("2.01", 1, "k1", None), ("3.01", 2, None, "Two"),
                          ("3.02", 3, None, None)])
        self.assertEqual(mp[0]["likely"], ["p1", "p2", "p3"])
        self.assertNotIn("likely", mp[1])


SLOTS = ["QB", "RB", "WR", "TE", "FLEX", "K", "DEF", "BN", "BN", "IR"]


def _row(pos, pts, games=12, **kw):
    return {"pos": pos, "proj_pts": pts, "par": max(pts - 100, 0.0), "sd_proj": 50.0, "games": games, **kw}


def _board(rows, slots, teams):
    ids = list(rows)
    return DB.our_values(ids, rows, lambda pid: None, slots, teams)


class DraftRank(unittest.TestCase):
    def pool(self):
        r = {}
        for i, pts in enumerate([300, 280, 200, 190, 150, 120]):   # RB1-6
            r[f"rb{i}"] = _row("RB", pts)
        for i, pts in enumerate([260, 250, 240, 230, 100, 90]):     # WR1-6
            r[f"wr{i}"] = _row("WR", pts)
        for i, pts in enumerate([200, 190]):
            r[f"qb{i}"] = _row("QB", pts)
        for i, pts in enumerate([110, 100]):
            r[f"te{i}"] = _row("TE", pts)
        r["k0"] = _row("K", 140)
        r["d0"] = _row("DEF", 130)
        return r

    def test_replacement_follows_the_lineup(self):
        pool = {k: (v["pos"], v["proj_pts"]) for k, v in self.pool().items()}
        one = DB.replacement_levels(["QB", "RB", "WR", "TE", "FLEX"], 1, pool)
        two = DB.replacement_levels(["QB", "RB", "RB", "RB", "WR", "TE", "FLEX"], 1, pool)
        self.assertEqual(one["QB"], 190)                 # 1 team x 1 QB: QB2 is the first left
        self.assertEqual(one["RB"], 200)                 # RB1 starts, FLEX takes RB2 (280 > WR2 250)
        # a second RB slot starts one more back: replacement drops
        self.assertLess(two["RB"], one["RB"])
        # no slot at all for a position: nobody starts it, the best he is worth is the best player
        self.assertEqual(DB.replacement_levels(["RB"], 2, {"a": ("RB", 10.0), "b": ("WR", 99.0)})["WR"], 99.0)

    def test_ranks_change_with_the_lineup(self):
        a = _board(self.pool(), ["QB", "RB", "WR", "TE", "FLEX"], 1)
        b = _board(self.pool(), ["QB", "RB", "RB", "RB", "WR", "TE"], 1)
        self.assertGreater(a["rb2"]["rank"], a["te0"]["rank"])
        self.assertLess(b["rb2"]["rank"], b["te0"]["rank"])         # b: both 10, rb2 has more points
        # more RB slots lower the RB replacement, so RB3 (200) is worth more against it
        self.assertGreater(b["rb2"]["vor"], a["rb2"]["vor"])

    def test_vor_orders_not_par(self):
        v = _board(self.pool(), ["QB", "RB", "WR", "TE", "FLEX"], 1)
        # par floors at 0 for several of these; vor still orders them by points over replacement
        order = sorted(v, key=lambda k: v[k]["rank"])
        self.assertEqual([k for k in order if k not in ("k0", "d0")],
                         sorted((k for k in v if k not in ("k0", "d0")),
                                key=lambda k: (-v[k]["vor"], -v[k]["proj_pts"], k)))
        self.assertEqual(v["rb0"]["rank"], 1 + sum(v[k]["vor"] > v["rb0"]["vor"] for k in v if k not in ("k0", "d0")))

    def test_kicker_and_defense_last(self):
        v = _board(self.pool(), ["QB", "RB", "WR", "TE", "FLEX", "K", "DEF"], 1)
        n = len(v)
        self.assertEqual({v["k0"]["rank"], v["d0"]["rank"]}, {n - 1, n})
        self.assertEqual(v["k0"]["pos_rank"], "K1")

    def test_few_games_get_a_reason_not_a_rank(self):
        rows = self.pool()
        rows["hurt"] = _row("RB", 90.0, games=3)
        rows["one"] = _row("WR", 90.0, games=1)
        rows["edge"] = _row("WR", 120.0, games=DB.MIN_GAMES)
        rows["pros"] = _row("WR", 120.0, games=2, basis="Prospect model (rookie)")
        v = _board(rows, ["QB", "RB", "WR", "TE", "FLEX"], 2)
        self.assertEqual(v["hurt"], {"none": "Only 3 games this season: no Model number yet"})
        self.assertEqual(v["one"], {"none": "Only 1 game this season: no Model number yet"})
        self.assertIn("rank", v["edge"])
        self.assertIn("rank", v["pros"])                # the prospect model is fitted on any games
        self.assertEqual(DB.MIN_GAMES, K.CARRY_MIN_GAMES)
        # a row with no rank does not set the replacement level
        no = {k: x for k, x in rows.items() if k not in ("hurt", "one")}
        self.assertEqual(_board(no, ["QB", "RB", "WR", "TE", "FLEX"], 2)["rb0"]["vor"], v["rb0"]["vor"])


class Values(unittest.TestCase):
    def test_free_agent_value_from_the_keeper_fit(self):
        sp = {"fa": {"position": "WR", "team": "SEA", "birth_date": "2000-01-01"},
              "zero": {"position": "RB", "team": "SEA"}}
        pts = {"fa": {"ppg": 18.0, "games": 12}, "zero": {"ppg": 0.0, "games": 0}}

        def row_fn(pid):
            return K.player_row(pid, None, sp[pid], [], [], pts, 2026, 12, PARAMS)
        rostered = {"r1": {"id": "r1", "pos": "WR", "games": 10, "proj_pts": 100.0, "par": 0.0, "sd_proj": 50.0,
                           "keep_round": 7}}
        v = DB.our_values(["fa", "zero", "r1"], rostered, row_fn, SLOTS, 2)
        want = K.project("WR", 18.0, 12, K.age_next(sp["fa"], 2027), PARAMS, served=True)[0]      # the board's own call
        self.assertAlmostEqual(v["fa"]["proj_pts"], round(want, 1))
        self.assertEqual(v["fa"]["rank"], 1)
        self.assertEqual(v["fa"]["pos_rank"], "WR1")
        self.assertNotIn("keep_round", v["fa"])                  # a free agent's keeper cost isn't his
        self.assertEqual(v["r1"]["keep_round"], 7)
        self.assertEqual(v["zero"], {"none": DB.NO_NUMBER})      # no games: no number
        v2 = DB.our_values(["x"], {}, lambda pid: None, SLOTS, 2)
        self.assertEqual(v2["x"], {"none": DB.NO_POS})


class FakeFetcher:
    def __init__(self, d, brackets=None):
        self.cache_dir = Path(d)
        self.brackets = brackets or {}

    def sleeper_cached(self, path, age):
        if path.endswith("winners_bracket"):
            return self.brackets.get("w", [])
        if path.endswith("losers_bracket"):
            return self.brackets.get("l", [])
        if path.startswith("/draft/"):
            return {"type": "snake", "settings": {"reversal_round": 0}}
        raise OSError(path)

    def _csv(self, label, url, max_age=0, keep=None):
        if "fpecr" in url:
            return [ecr_row("dynasty-overall", "900", 1.0)]
        return [{"fantasypros_id": "900", "sleeper_id": "p2"}]


def inputs(rosters, players):
    inp = MD.Inputs(season=2026, week=13, league={"roster_positions": ["QB", "RB", "WR", "TE", "FLEX", "K", "DEF", "BN"], "league_id": "L", "draft_id": "D",
                                                  "settings": {"playoff_teams": 2, "league_average_match": 1}},
                    roster_name="Me", roster_id=1, roster_players=[], starters=[], reserve=[],
                    sleeper_players=players, player_weeks=[], team_weeks=[], snaps=[], injuries=[], schedule=[],
                    injury_source="sleeper")
    inp.rosters = rosters
    inp.team_names = {r["roster_id"]: f"Team {r['roster_id']}" for r in rosters}
    inp.waiver = {"transactions": []}
    inp.keeper_inputs = {"picks": [{"player_id": "p1", "round": 4, "roster_id": 1, "is_keeper": False}],
                         "season_points": {"p1": {"ppg": 25.0, "games": 12}, "p2": {"ppg": 15.0, "games": 12},
                                           "p3": {"ppg": 12.0, "games": 12}}}
    inp.trade_inputs = {"seasons": {}, "traded_picks": [], "rounds": 13}
    return inp


class Build(unittest.TestCase):
    def setUp(self):
        self.players = {"p1": {"position": "WR", "team": "SEA", "full_name": "One"},
                        "p2": {"position": "RB", "team": "DET", "full_name": "Two"},
                        "p3": {"position": "WR", "team": "MIA", "full_name": "Three"}}
        self.rosters = [roster(1, 8, 1300, ["p1"]), roster(2, 16, 1500, ["p3"]), roster(3, 12, 1400), roster(4, 4, 1100)]
        self._dl = DB._download

    def tearDown(self):
        DB._download = self._dl

    @needs_assets()
    def test_end_to_end_offline(self):
        files = {"RB": [rec("p2", 2.0, pos="RB")], "WR": [rec("p1", 30.0), rec("p3", 50.0)]}
        DB._download = lambda url: files.get(url.split("position%5B%5D=")[1].split("&")[0], [])
        with tempfile.TemporaryDirectory() as d:
            inp = inputs(self.rosters, self.players)
            inp.primary = False                                   # no history written
            out = DB.build(None, inp, fetcher=FakeFetcher(d), now=NOW)
        self.assertEqual(inp.warnings, [])
        self.assertEqual([x["id"] for x in out["players"]], ["p2", "p1", "p3"])   # ADP order
        self.assertEqual(out["players"][0]["xr"], 1)                              # matched by the ID map
        self.assertIn("ours", out["players"][1])
        self.assertIn("rank", out["players"][0]["ours"])                          # a free agent has our number
        self.assertEqual(out["order"]["my_slot"], 2)       # standings 2, 3, 1, 4: I finish 3rd of 4, pick 2nd
        self.assertEqual(out["order"]["after_week"], 12)
        self.assertEqual(out["my_picks"][0]["label"], "1.02")
        self.assertEqual(out["adp"]["source"], "Sleeper")
        # p1 (drafted in round 4 by me, 25 points a game): my likely keeper at a 3rd, on my 3rd-round pick.
        k = out["players"][1]["keeper"]
        self.assertEqual((k["label"], k["pick"]), ("Your keeper · rd 3", "3.02"))
        self.assertEqual(out["my_picks"][2]["keeper"], "p1")
        self.assertEqual(out["my_picks"][3]["after"], 14 - 1)      # 4.03 is pick 15; the keeper uses one before it
        self.assertEqual(out["keepers"][0]["players"][0]["pick"], "3.02")
        self.assertNotIn("pts_ppr", json.dumps(out))

    def test_soft_failure(self):
        def down(url):
            raise OSError("network down")
        DB._download = down
        with tempfile.TemporaryDirectory() as d:
            inp = inputs(self.rosters, self.players)
            self.assertIsNone(DB.build(None, inp, fetcher=FakeFetcher(d), now=NOW))
        self.assertEqual(len(inp.warnings), 1)
        self.assertTrue(inp.warnings[0].startswith("Draft board unavailable"))
        inp2 = inputs(self.rosters, self.players)
        inp2.keeper_inputs = None
        self.assertIsNone(DB.build(None, inp2, fetcher=FakeFetcher("/nonexistent")))
        self.assertEqual(inp2.warnings, [])


if __name__ == "__main__":
    unittest.main()


class LikelyFollowsTheBoardOrder(unittest.TestCase):
    """The names "likely there" at my picks come from the order the page lists (expert rank, then ADP)."""

    def test_order(self):
        rows = [{"id": "a", "adp_rank": 1, "xr": 3}, {"id": "b", "adp_rank": 2}, {"id": "c", "adp_rank": 3, "xr": 1},
                {"id": "d", "adp_rank": 4, "xr": 1}, {"id": "e", "adp_rank": 5, "xr": 0}]
        self.assertEqual([x["id"] for x in sorted(rows, key=DB.board_order)], ["c", "d", "a", "b", "e"])

    def test_no_expert_list_is_adp_order(self):
        rows = [{"id": "b", "adp_rank": 2}, {"id": "a", "adp_rank": 1}]
        self.assertEqual([x["id"] for x in sorted(rows, key=DB.board_order)], ["a", "b"])

    def test_team_view_names_the_expert_order(self):
        rows = [{"id": "a", "name": "A", "adp_rank": 1, "xr": 2}, {"id": "b", "name": "B", "adp_rank": 2, "xr": 1},
                {"id": "c", "name": "C", "adp_rank": 3, "xr": 3}]
        part = {"rows": rows, "picks": DB.pick_table({1: 1}, 1, [], 2027),
                "slots": {1: 1}, "after_week": 13, "season": 2027, "adp_meta": {}, "experts_meta": {},
                "basis": "standings", "rounds": 1, "type": "snake", "keepers": {}, "unplaced": []}
        v = DB.team_view(part, 1, {1: "One"})
        self.assertEqual(v["my_picks"][0]["likely"][0], "b")
