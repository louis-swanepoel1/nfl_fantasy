"""Start/sit (scripts/start_sit.py, board.start_sit): every player our model values this week with the
number the lineup ranks him on. Offline, standard library only (run with numpy hidden too).
    python -m unittest tests.test_start_sit -v
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import fixtures  # noqa: E402
import model  # noqa: E402
import sim  # noqa: E402
import start_sit as SS  # noqa: E402

SLEEPER = 77.7          # a Sleeper projection planted in every value: it must never reach the section
WK = 5
KO = datetime(2026, 10, 11, 17, 0, tzinfo=timezone.utc)
SLOTS = ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF", "BN", "BN", "IR"]


def entry(h, p_play=1.0, **kw):
    """A value as matrix.live writes one."""
    e = {"healthy": h, "p_play": p_play, "value": round(h * p_play, 2), "mean": h + 0.6, "own": h,
         "sleeper": SLEEPER, "base": h, "factors": [{"factor": "x", "label": "X", "value": 1.0, "points": 1.0}],
         "intercept": h - 1.0, "fit": "median", "status": None}
    e.update(kw)
    return e


def fake_live(U, season, week, sleeper_players=None, only=None, force=None):
    vals = {}
    for i, (pid, (_, pos, _)) in enumerate(fixtures.PLAYERS.items()):
        vals[pid] = entry(6.0 + i, 0.75 if pid == "6" else 1.0)
    for t in fixtures.TEAMS:
        vals[t] = entry(7.5)
    vals["9"] = entry(11.0, 0.0)                     # the fixture's Out player
    return vals, {"rows": 0, "own_switch": {p: True for p in ("QB", "RB", "WR", "TE", "K", "DEF")}}


FORECAST = None         # features._forecast's answer in build(): no network, no forecast unless a test sets one


def build(inp=None):
    import blend_live as BL
    import features
    features._FORECASTS.clear()                      # the process-wide forecast cache: another suite's build may have filled it
    inp = inp or fixtures.league_inputs()
    d = tempfile.mkdtemp()
    inp.matrix = type("U", (), {"f": type("F", (), {"cache_dir": Path(d)})(), "id_map": {}})()
    with mock.patch("matrix.live", side_effect=fake_live), \
            mock.patch.object(BL, "load_switch", lambda path=None: {"RB": False, "WR": False, "TE": False}), \
            mock.patch.object(model, "with_without_rows", lambda *a, **k: None), \
            mock.patch("features._forecast", return_value=FORECAST), \
            mock.patch.dict("os.environ", {"FAST_BUILD": "0"}):
        return model.build_board(inp)


# ---- a small hand-made league for the unit tests --------------------------------------------------
class Ctx:
    def __init__(self, values, pregame=None, games=None, nxt=None):
        self.matrix_values = values
        self.pregame_values = pregame or {}
        self.next_values = nxt or {}
        self.cur = SimpleNamespace(games=games or {
            ("AAA", WK): {"opp": "BBB", "kickoff": KO}, ("BBB", WK): {"opp": "AAA", "kickoff": KO},
            ("CCC", WK): {"opp": "DDD", "kickoff": KO + timedelta(hours=3)},
            ("DDD", WK): {"opp": "CCC", "kickoff": KO + timedelta(hours=3)}})


def players():
    sp = {"q": ("QB", "AAA"), "w": ("WR", "AAA"), "r": ("RB", "CCC"), "t": ("TE", "BBB"), "k": ("K", "DDD"),
          "fa": ("WR", "CCC"), "tiny": ("WR", "DDD"), "out": ("RB", "BBB"), "hurt": ("TE", "CCC"),
          "byeguy": ("WR", "EEE")}
    out = {pid: {"full_name": f"Player {pid}", "position": pos, "team": t, "status": "Active", "injury_status": None}
           for pid, (pos, t) in sp.items()}
    out["DDD"] = {"position": "DEF", "team": "DDD", "first_name": "Ddd", "last_name": "Defense"}
    out["out"]["injury_status"] = "Out"
    out["hurt"]["injury_status"] = "Out"
    return out


def inputs(now=None, slots=SLOTS, **kw):
    base = dict(
        week=WK, league={"roster_positions": slots, "scoring_settings": {"rec": 1.0, "rec_yd": 0.1}},
        rosters=[{"roster_id": 1, "players": ["q", "w", "r", "out", "byeguy"], "reserve": []},
                 {"roster_id": 2, "players": ["t", "k", "DDD", "hurt"], "reserve": []}],
        waiver=None, roster_players=["q", "w", "r", "out", "byeguy"], roster_id=1, reserve=[], injuries=[],
        id_map={}, injury_source="sleeper", sleeper_players=players(), published={}, matchups=[],
        live_lines={}, team_names={1: "Mine", 2: "Rivals"}, now=now or KO - timedelta(days=1), warnings=[])
    base.update(kw)
    return SimpleNamespace(**base)


def values():
    return {"q": entry(18.0), "w": entry(12.0), "r": entry(9.0, 0.8), "t": entry(7.0), "k": entry(8.0),
            "DDD": entry(6.5), "fa": entry(5.0), "tiny": entry(0.4), "out": entry(10.0, 0.6),
            "hurt": entry(8.0, 0.4, p_basis="hurt")}


def section(ctx=None, inp=None, now=None):
    ctx = ctx or Ctx(values())
    inp = inp or inputs(now)
    return SS.rows(ctx, inp, now or inp.now)


def by_id(sec):
    return {r["id"]: r for r in sec["rows"]}


# ---- the board, end to end ------------------------------------------------------------------------
class OnTheBoard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.board = build()

    def test_section_present_with_every_valued_player(self):
        sec = self.board.get("start_sit")
        self.assertIsNotNone(sec, self.board.get("warnings"))
        ids = {r["id"] for r in sec["rows"]}
        self.assertTrue(set(fixtures.MY_ROSTER) <= ids)
        self.assertTrue(set(fixtures.RIVAL_ROSTER) & set(fake_live(None, 0, 0)[0]) <= ids)
        self.assertEqual(sec["slots"], ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF"])

    def test_number_is_the_lineups(self):
        """v is the row's exp_pts, the number the lineup ranks starters on (model._score), for every
        player on my board our model values; the chance and the range are the row's too."""
        rows = by_id(self.board["start_sit"])
        checked = 0
        for p in self.board["players"]:
            if not p.get("matrix") or p.get("bye"):
                continue
            r = rows[p["id"]]
            self.assertEqual(r["v"], p["exp_pts"], p["name"])
            self.assertEqual(r["h"], p["healthy_pts"], p["name"])
            self.assertAlmostEqual(r["pp"], p["p_play"], places=3)
            want = sim.published_range(p["pos"], p["mean_pts"], p["p_play"], shown=p["exp_pts"],
                                       healthy=p["healthy_pts"])
            if p.get("range"):
                want = p["range"]
            if not p["exp_pts"] and not p["p_play"]:
                self.assertNotIn("r", r)                              # ruled out: no range to draw
            elif want and want.get("p10") is not None:
                self.assertEqual(r["r"], [want["p10"], want["p50"], want["p90"]], p["name"])
            checked += 1
        self.assertGreaterEqual(checked, 8)
        # and the lineup started the higher number wherever two of mine compete for one slot
        start = {x["player_id"] for x in self.board["lineup"] if x["player_id"]}
        mine = [rows[pid] for pid in fixtures.MY_ROSTER if rows[pid].get("v") is not None and not rows[pid].get("x")]
        for a in mine:
            for b in mine:
                if a["id"] in start and b["id"] not in start and a["p"] == b["p"] and a["p"] in ("QB", "K", "DEF"):
                    self.assertGreaterEqual(a["v"], b["v"])

    def test_owner_and_free_agent_marked(self):
        rows = by_id(self.board["start_sit"])
        self.assertEqual(rows["1"]["o"], 1)
        self.assertEqual(rows["21"]["o"], 2)
        self.assertEqual(rows["20"]["o"], SS.FA)                       # a free agent in the fixture
        self.assertNotIn("Questionable at Best", json.dumps(self.board["start_sit"]))   # no team names

    def test_ruled_out_player(self):
        r = by_id(self.board["start_sit"])["9"]
        self.assertEqual((r["v"], r["pp"], r["st"], r.get("x")), (0.0, 0.0, "Out", 1))

    def test_no_sleeper_value(self):
        text = json.dumps(self.board["start_sit"])
        self.assertNotIn(str(SLEEPER), text)
        self.assertNotIn("sleeper", text.lower())

    def test_every_member_gets_the_same_section(self):
        import league_boards as LB
        inp = fixtures.league_inputs()
        ctx = model.Ctx(inp)
        import blend_live as BL
        inp.matrix = type("U", (), {"f": type("F", (), {"cache_dir": Path(tempfile.mkdtemp())})(), "id_map": {}})()
        calls = {"n": 0}
        real = SS.rows

        def counting(*a, **k):
            calls["n"] += 1
            return real(*a, **k)
        with mock.patch("matrix.live", side_effect=fake_live), \
                mock.patch.object(BL, "load_switch", lambda path=None: {"RB": False, "WR": False, "TE": False}), \
                mock.patch.object(model, "with_without_rows", lambda *a, **k: None), \
                mock.patch.object(SS, "rows", counting), \
                mock.patch.dict("os.environ", {"FAST_BUILD": "0"}):
            owner = model.build_board(inp, ctx)
            rival = next(r for r in inp.rosters if r["roster_id"] == 2)
            other = model.build_board(LB.team_inputs(inp, rival, {u["user_id"]: u for u in inp.users}, [], None), ctx)
        self.assertEqual(calls["n"], 1)
        self.assertEqual(json.dumps(owner["start_sit"], sort_keys=True), json.dumps(other["start_sit"], sort_keys=True))

    def test_published_copy_keeps_it(self):
        from display import public_board
        pub = public_board(self.board)
        self.assertEqual(len(pub["start_sit"]["rows"]), len(self.board["start_sit"]["rows"]))


# ---- the rows ------------------------------------------------------------------------------------
class Rows(unittest.TestCase):
    def test_any_player_can_be_picked(self):
        """Owner, 14 Dec 2026: any active player on an NFL team, valued or not, rostered or not."""
        inp = inputs()
        inp.sleeper_players["nobody"] = {"full_name": "No Value", "position": "TE", "team": "AAA", "active": True}
        inp.sleeper_players["retired"] = {"full_name": "Gone", "position": "WR", "team": None, "active": False}
        inp.sleeper_players["cut"] = {"full_name": "Inactive", "position": "WR", "team": "AAA", "active": False}
        inp.sleeper_players["ol"] = {"full_name": "Lineman", "position": "OT", "team": "AAA", "active": True}
        rows = by_id(section(inp=inp))
        self.assertIn("fa", rows)
        self.assertEqual(rows["tiny"]["v"], 0.4)                      # a small number is still a number
        self.assertEqual(rows["fa"]["o"], SS.FA)
        r = rows["nobody"]
        self.assertEqual((r["v"], r["why"], r["o"], r["x"]), (None, "no projection", SS.FA, 1))
        self.assertEqual(section(inp=inp)["g"]["AAA"], {"op": "BBB", "ko": "2026-10-11T17:00:00Z"})
        for pid in ("retired", "cut", "ol"):
            self.assertNotIn(pid, rows)

    def test_no_preselected_pair(self):
        self.assertEqual(set(section()), {"week", "slots", "ps", "g", "wn", "gn", "nvx", "rows"})

    def test_rostered_on_bye_listed_without_a_number(self):
        r = by_id(section())["byeguy"]
        self.assertEqual((r["v"], r["x"], r["why"]), (None, 1, "on bye"))

    def test_rostered_without_a_team_is_not_on_bye(self):
        inp = inputs()
        inp.sleeper_players["w"]["team"] = None          # released, still on a fantasy roster
        r = by_id(section(inp=inp))["w"]
        self.assertEqual((r["v"], r["x"], r["why"], r["o"]), (None, 1, "no team", 1))

    def test_ruled_out_reads_zero(self):
        """Out (not hurt in the game just played): chance 0 and number 0, whatever the value says, and
        the lineup won't start him."""
        r = by_id(section())["out"]
        self.assertEqual((r["v"], r["pp"], r["st"], r["x"], r["why"]), (0.0, 0.0, "Out", 1, "ruled out"))

    def test_hurt_in_last_game_keeps_his_chance(self):
        r = by_id(section())["hurt"]
        self.assertEqual((r["v"], r["pp"]), (3.2, 0.4))
        self.assertNotIn("x", r)                                      # model._available: he may start
        self.assertEqual(r["d"], 1)

    def test_number_and_range(self):
        r = by_id(section())["r"]
        self.assertEqual((r["v"], r["h"], r["pp"]), (7.2, 9.0, 0.8))
        want = sim.published_range("RB", 9.6, 0.8, range_params=sim.load_range_params(), shown=7.2, healthy=9.0)
        if want:
            self.assertEqual(r["r"], [want["p10"], want["p50"], want["p90"]])
            if want.get("plays"):
                self.assertEqual(r["rp"], [want["plays"][k] for k in ("p10", "p50", "p90")])

    def test_sorted_by_position_then_number(self):
        rows = section()["rows"]
        order = [SS.POSITIONS.index(r["p"]) for r in rows]
        self.assertEqual(order, sorted(order))
        wr = [r["v"] for r in rows if r["p"] == "WR" and r["v"] is not None]
        self.assertEqual(wr, sorted(wr, reverse=True))

    def test_no_sleeper_value(self):
        text = json.dumps(section())
        self.assertNotIn(str(SLEEPER), text)


class KickedOff(unittest.TestCase):
    """CLAUDE.md "Games under way or over": a player whose game has kicked off keeps the number known
    before kickoff, and shows his points."""
    NOW = KO + timedelta(hours=1)          # AAA v BBB under way, CCC v DDD to come

    def test_keeps_pregame_number_and_shows_points(self):
        ctx = Ctx({**values(), "w": entry(0.0, 0.0)}, pregame={"w": entry(12.0)})   # hurt in the game now
        inp = inputs(self.NOW, matchups=[{"roster_id": 1, "players_points": {"w": 4.5, "q": 9.0}}])
        rows = by_id(SS.rows(ctx, inp, self.NOW))
        w = rows["w"]
        self.assertEqual((w["v"], w["pp"], w["lk"], w["gs"], w["pts"]), (12.0, 1.0, 1, "live", 4.5))
        self.assertNotIn("st", w)                                     # no injury chip after kickoff
        self.assertNotIn("lk", rows["r"])                             # his game is still to come

    def test_the_ledger_entry_comes_first(self):
        pub = {"w": {"exp_pts": 11.1, "healthy_pts": 11.1, "p_play": 1.0, "mean_pts": 11.5,
                     "range": {"p10": 3.0, "p50": 11.1, "p90": 22.0},
                     "published_at": "2026-10-11T12:00:00Z", "kickoff_utc": "2026-10-11T17:00:00Z"}}
        ctx = Ctx(values(), pregame={"w": entry(12.0)})
        w = by_id(SS.rows(ctx, inputs(self.NOW, published=pub), self.NOW))["w"]
        self.assertEqual((w["v"], w["r"]), (11.1, [3.0, 11.1, 22.0]))

    def test_entry_published_after_kickoff_is_not_used(self):
        pub = {"w": {"exp_pts": 1.0, "healthy_pts": 1.0, "p_play": 1.0,
                     "published_at": "2026-10-11T17:30:00Z", "kickoff_utc": "2026-10-11T17:00:00Z"}}
        ctx = Ctx(values(), pregame={"w": entry(12.0)})
        self.assertEqual(by_id(SS.rows(ctx, inputs(self.NOW, published=pub), self.NOW))["w"]["v"], 12.0)

    def test_free_agent_points_from_the_stat_lines(self):
        now = KO + timedelta(hours=5)                                 # CCC v DDD under way: "fa" plays for CCC
        inp = inputs(now, live_lines={"fa": {"rec": 3, "rec_yd": 41}})
        fa = by_id(SS.rows(Ctx(values()), inp, now))["fa"]
        self.assertEqual((fa["lk"], fa["pts"], fa["v"]), (1, 7.1, 5.0))
        # lines fetched, none for him (no stats yet, or he didn't play): 0, not unknown
        self.assertEqual(by_id(SS.rows(Ctx(values()), inp, now))["tiny"]["pts"], 0.0)
        # no lines fetched at all: unknown
        self.assertIsNone(by_id(SS.rows(Ctx(values()), inputs(now), now))["fa"]["pts"])


class Slots(unittest.TestCase):
    def test_slots_from_roster_positions(self):
        ps = section()["ps"]
        self.assertEqual(ps["QB"], ["QB"])
        self.assertEqual(ps["WR"], ["WR", "FLEX"])
        self.assertEqual(ps["K"], ["K"])
        self.assertFalse(set(ps["QB"]) & set(ps["WR"]))                # a QB and a WR can't share a slot

    def test_superflex_lets_a_qb_share_with_a_wr(self):
        import lineup as LU
        sf = ["QB", "RB", "WR", "TE", "FLEX", "SUPER_FLEX", "K", "DEF", "BN"]
        sec = section(inp=inputs(slots=sf))
        ps = sec["ps"]
        self.assertEqual(ps["QB"], ["QB", "SUPER_FLEX"])
        self.assertEqual(set(ps["QB"]) & set(ps["WR"]), {"SUPER_FLEX"})
        self.assertEqual(sec["slots"], sf[:-1])
        for a in SS.POSITIONS:                                         # the same answer as lineup.share_slot
            for b in SS.POSITIONS:
                self.assertEqual(bool(set(ps[a]) & set(ps[b])), LU.share_slot(a, b, sf[:-1]), (a, b))


class WeekTiming(unittest.TestCase):
    """The section follows This week: the board's week and its clock (gameclock), never a rule of its own."""

    def test_after_the_weeks_last_game(self):
        inp = fixtures.league_inputs()
        from sources import kickoff_utc
        last = max(kickoff_utc(g) for g in inp.schedule
                   if str(g.get("season")) == str(inp.season) and int(g["week"]) == inp.week)
        inp.now = last + timedelta(hours=6)                           # every Week 5 game final; Week 6 next
        with mock.patch("matrix.live_pregame", side_effect=lambda *a, **k: fake_live(None, 0, 0)[0]):
            b = build(inp)
        sec = b["start_sit"]
        self.assertEqual(sec["week"], b["week"])
        rows = by_id(sec)
        nv = fake_live(None, 0, 0)[0]
        seen = 0
        for p in b["players"]:
            if p.get("bye"):
                continue
            # Every game this week is over: none is offered as the matchup; each player's next game is (owner, 14 Dec).
            self.assertEqual(p.get("game_state"), "final", p["name"])
            r = rows[p["id"]]
            self.assertNotIn("lk", r, p["name"])
            self.assertEqual(r["wk"], b["week"] + 1, p["name"])
            if r.get("v") is not None and p["id"] in nv:
                self.assertEqual(r["h"], round(nv[p["id"]]["healthy"], 1), p["name"])   # next week's number
                seen += 1
        self.assertGreaterEqual(seen, 5)
        self.assertFalse(any(r.get("lk") for r in sec["rows"]))

    def test_section_week_is_the_boards(self):
        """attach reads board["week"], so a board whose week differs from inp.week still agrees."""
        inp, board = inputs(), {"week": WK + 1}
        ctx = Ctx(values(), games={("AAA", WK + 1): {"opp": "BBB", "kickoff": KO + timedelta(days=7)}})
        SS.attach(board, ctx, inp)
        self.assertEqual(board["start_sit"]["week"], WK + 1)
        self.assertEqual(board["start_sit"]["g"], {"AAA": {"op": "BBB", "ko": "2026-10-18T17:00:00Z"}})
        self.assertEqual(by_id(board["start_sit"])["r"]["why"], "on bye")   # CCC has no Week 6 game here


NOW_MON = KO + timedelta(hours=4, minutes=30)   # AAA v BBB final, CCC v DDD under way, GGG v HHH on Monday


def next_games():
    nxt = KO + timedelta(days=7)
    g = {("AAA", WK): {"opp": "BBB", "kickoff": KO}, ("BBB", WK): {"opp": "@AAA", "kickoff": KO},
         ("CCC", WK): {"opp": "DDD", "kickoff": KO + timedelta(hours=3)},
         ("DDD", WK): {"opp": "@CCC", "kickoff": KO + timedelta(hours=3)},
         ("GGG", WK): {"opp": "HHH", "kickoff": KO + timedelta(hours=27)},
         ("HHH", WK): {"opp": "@GGG", "kickoff": KO + timedelta(hours=27)},
         ("AAA", WK + 1): {"opp": "EEE", "kickoff": nxt}, ("EEE", WK + 1): {"opp": "@AAA", "kickoff": nxt},
         ("BBB", WK + 1): {"opp": "@CCC", "kickoff": nxt}, ("CCC", WK + 1): {"opp": "BBB", "kickoff": nxt},
         ("GGG", WK + 1): {"opp": "DDD", "kickoff": nxt}, ("DDD", WK + 1): {"opp": "@GGG", "kickoff": nxt}}
    return g                                      # HHH: no Week 6 game


def next_values():
    # "t" (BBB, final) is missing: no projection yet, never this week's stale number
    return {"q": entry(20.0), "w": entry(13.0), "r": entry(9.5), "out": entry(10.0, 0.2), "byeguy": entry(9.0),
            "mon": entry(7.0), "DDD": entry(5.5), "k": entry(8.5), "hurt": entry(8.0)}


def next_section(now=NOW_MON, nxt=None, pback=None, **kw):
    sps = players()
    sps["mon"] = {"full_name": "Player mon", "position": "WR", "team": "GGG", "status": "Active", "injury_status": None}
    inp = inputs(now, sleeper_players=sps, matchups=[{"roster_id": 1, "players_points": {"q": 21.4, "w": 3.2}}], **kw)
    ctx = Ctx({**values(), "mon": entry(6.0)}, games=next_games(), nxt=next_values() if nxt is None else nxt)
    return SS.rows(ctx, inp, now, pback=pback or (lambda pid, sp: None))


class NextGame(unittest.TestCase):
    """Owner, 14 Dec 2026 ("These matchups have passed already ... This should never happen"): each row is the
    player's next game still to play. Final this week: next week's game and our model's next-week number
    (ctx.next_values); under way: live; to come: this week."""

    def test_final_game_moves_to_next_week(self):
        sec = next_section()
        rows = by_id(sec)
        q = rows["q"]
        self.assertEqual(q.get("wk"), WK + 1)
        self.assertEqual((q["v"], q["h"], q["pp"]), (20.0, 20.0, 1.0))        # next_values, not this week's 18.0
        self.assertEqual(q["wp"], 21.4)                                       # this week's points, small, never the matchup
        self.assertNotIn("lk", q)
        self.assertNotIn("gs", q)
        self.assertNotIn("pts", q)
        self.assertEqual(sec["wn"], WK + 1)
        self.assertEqual(sec["gn"]["AAA"]["op"], "EEE")
        self.assertNotIn("AAA", sec["g"])                                     # the final game is not a matchup at all

    def test_under_way_stays_live(self):
        r = by_id(next_section())["r"]
        self.assertEqual((r["lk"], r["gs"], r["v"]), (1, "live", 7.2))
        self.assertNotIn("wk", r)
        self.assertEqual(r["nx"]["v"], 9.5)                                   # for the page's clock, once it ends

    def test_to_come_stays_this_week(self):
        sec = next_section()
        m = by_id(sec)["mon"]
        self.assertNotIn("wk", m)
        self.assertEqual(m["v"], 6.0)
        self.assertEqual(m["nx"]["v"], 7.0)
        self.assertEqual(sec["g"]["GGG"]["op"], "HHH")

    def test_missing_next_value_has_no_number(self):
        t = by_id(next_section())["t"]
        self.assertEqual((t["wk"], t["v"], t["why"]), (WK + 1, None, "no projection yet"))
        self.assertNotIn("h", t)

    def test_no_next_values_in_the_build(self):
        sec = next_section(nxt={})
        q = by_id(sec)["q"]
        self.assertEqual((q["wk"], q["v"]), (WK + 1, None))
        self.assertIn("aren't in this build", q["why"])
        self.assertIn("aren't in this build", sec["nvx"])

    def test_absence_rule_prices_next_week(self):
        """Out now (final game played): his next-week chance is the absence rule's (ros.p_back), else the model's."""
        rows = by_id(next_section(pback=lambda pid, sp: 0.3 if pid == "out" else None))
        o = rows["out"]
        self.assertEqual((o["wk"], o["pp"], o["v"], o["st"], o["x"]), (WK + 1, 0.3, 3.0, "Out", 1))
        o2 = by_id(next_section())["out"]                                     # no curve: the model's p_play
        self.assertEqual((o2["pp"], o2["v"]), (0.2, 2.0))

    def test_bye_once_the_week_is_under_way(self):
        b = by_id(next_section())["byeguy"]
        self.assertEqual((b["wk"], b["v"]), (WK + 1, 9.0))
        before = by_id(next_section(now=KO - timedelta(hours=1)))["byeguy"]  # nothing has kicked off: on bye
        self.assertEqual((before.get("wk"), before["why"]), (None, "on bye"))

    def test_before_kickoff_nothing_moves(self):
        rows = next_section(now=KO - timedelta(hours=1))["rows"]
        self.assertFalse([r["id"] for r in rows if r.get("wk")])

    def test_rolled_board_does_not_double_count(self):
        """Every game final: the board rolls to next week (gameclock.roll_week); then the rows are that week's,
        once each, with nothing moved again."""
        inp, board = inputs(KO + timedelta(days=2)), {"week": WK + 1}
        ctx = Ctx(next_values(), games=next_games(), nxt={})
        SS.attach(board, ctx, inp, KO + timedelta(days=2))
        sec = board["start_sit"]
        ids = [r["id"] for r in sec["rows"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertFalse([r["id"] for r in sec["rows"] if r.get("wk")])
        self.assertEqual(by_id(sec)["q"]["v"], 20.0)

    def test_deliberate_break_fails(self):
        """Reverting to this week for a final game (the owner's bug) fails the check above."""
        with mock.patch.object(SS.GC, "game_over", lambda ko, now, confirmed=None: False):
            with self.assertRaises(AssertionError):
                self.test_final_game_moves_to_next_week()


class SameBasisAsFuture(unittest.TestCase):
    """Owner, 14 Dec 2026 ("This week's basis. Sounds like we should update future weeks"): Start/Sit's next-week
    number and Future lineups' for the same player and week are the same number, median x chance (week_value),
    a Questionable and an Out player included. Sums (each week's total) keep the mean."""

    @classmethod
    def setUpClass(cls):
        cls.board = build()

    def check(self, b):
        ss = b["start_sit"]
        wn = ss["wn"]
        rows = {r["id"]: r for r in ss["rows"]}
        fw = next(w for w in b["future"]["weeks"] if w["week"] == wn)
        seen = {}
        for q in fw["lineup"] + fw["bench"] + fw["ir"]:
            if not q["id"] or q["out"]:
                continue
            r = rows[q["id"]]
            n = r if r.get("wk") == wn else r.get("nx") or {}
            self.assertIsNotNone(n.get("v"), q["name"])
            self.assertEqual(q["proj"], n["v"], q["name"])
            if q.get("healthy") is not None:
                self.assertEqual(q["healthy"], n["h"], q["name"])
            seen[q["id"]] = n
        return seen, fw

    def test_same_next_week_number(self):
        seen, _ = self.check(self.board)
        self.assertGreaterEqual(len(seen), 8)
        self.assertEqual(seen["6"]["pp"], 0.75)                    # Questionable: the model's chance next week
        self.assertLess(seen["9"]["pp"], 0.5)                      # Out: the absence rule's chance he is back
        self.assertEqual(seen["9"]["v"], round(seen["9"]["h"] * seen["9"]["pp"], 1))

    def test_questionable_row_shows_its_chance(self):
        """A Questionable player's next week is priced by our model's chance (no absence reason): his Future row
        carries the healthy number and the chance, so the page shows the asterisk, never a bare lower number.
        Deliberate break: without the row's chance (weeks_shown pp 1), no doubt line."""
        _, fw = self.check(self.board)
        q = next(l for l in fw["lineup"] + fw["bench"] if l["id"] == "6")
        self.assertEqual(q["chance"], 0.75)
        self.assertEqual(q["doubt"], f"Questionable: 75% to play Week {fw['week']}")
        self.assertEqual(round(q["healthy"] * q["chance"], 1), q["proj"])
        healthy = [l for l in fw["lineup"] + fw["bench"] if l["id"] and l["id"] not in ("6", "9") and not l["out"]]
        self.assertTrue(healthy and not any(l.get("doubt") for l in healthy))
        import future
        b = json.loads(json.dumps(self.board))
        P = next(p for p in b["players"] if p["id"] == "6")
        P["weeks_shown"][str(fw["week"])]["pp"] = 1.0
        lu, bn = future.week_lineup(b, fw["week"], [l["slot"] for l in fw["lineup"]])
        self.assertNotIn("doubt", next(l for l in lu + bn if l["id"] == "6"))

    def test_qb_without_rest_of_season_sums_his_mean(self):
        """A QB with no rest-of-season weeks (only next week's game, ctx.next_values) adds next week's mean x his
        chance to the week's total, never the shown median (CLAUDE.md "Median, not mean": sums use the mean).
        Deliberate break: summing his shown number fails."""
        _, fw = self.check(self.board)
        P = {p["id"]: p for p in self.board["players"]}
        qbs = [l for l in fw["lineup"] + fw["bench"] if l["id"] and P[l["id"]]["pos"] == "QB"
               and not (P[l["id"]].get("ros") or {}).get("weekly")]
        self.assertTrue(qbs)
        for l in qbs:
            s = P[l["id"]]["weeks_shown"][fw["week"]]
            self.assertIn("m", s)
            self.assertEqual(l["mean"], s["m"])
            self.assertNotEqual(l["mean"], l["proj"])               # the fixture's mean is the median + 0.6

    def test_total_sums_the_rows(self):
        """The Starters total is its rows added up as shown (owner, 28 Dec 2026: "Same data displaying differently
        depending on location is inexcusable"; future.week_total, This week's band rule). Summing the means (the
        old total) fails: the fixture's mean is h + 0.6."""
        _, fw = self.check(self.board)
        self.assertEqual(fw["total"], round(sum(round(l["proj"], 1) for l in fw["lineup"]), 1))
        self.assertNotEqual(fw["total"], round(sum(l.get("mean", l["proj"]) for l in fw["lineup"]), 1))
        P = {p["id"]: p for p in self.board["players"]}
        import delivery as DL
        for l in fw["lineup"]:
            w = (DL.if_plays(P[l["id"]].get("ros") or {}) or {}).get(fw["week"]) if l["id"] else None
            if w is not None:
                self.assertEqual(l["mean"], round(w, 1), l["name"])        # the card's mean week, unchanged

    def test_deliberate_break_fails(self):
        """Future lineups back on the card's mean weeks (no shared per-week number) fails the check."""
        import week_value as WV
        with mock.patch.object(WV, "card_weeks", lambda *a, **k: {}):
            b = build()
        with self.assertRaises(AssertionError):
            self.check(b)


class ReserveNextWeek(unittest.TestCase):
    """Audit row 6 (owner, 28 Dec 2026: "Is should be pulled from one source, should it not?"; CLAUDE.md "Later weeks
    read the card's priced number"; reserve list: later 0): a player in a reserve (IR) spot reads 0 and out next week in
    Start/Sit as in Future lineups, whatever his chance of being back (one rule, week_value.no_game). And for every
    rostered player of the board's team, Start/Sit's next-week v, h and pp are the Future lineups row's proj, healthy
    and chance; an out row reads 0 with chance 0 in both."""

    def test_reserve_spot_reads_zero_in_both(self):
        import future
        reserve = ["out"]
        rosters = [{"roster_id": 1, "players": ["q", "w", "r", "out", "byeguy"], "reserve": reserve},
                   {"roster_id": 2, "players": ["t", "k", "DDD", "hurt"], "reserve": []}]
        o = by_id(next_section(pback=lambda pid, sp: 0.21 if pid == "out" else None, rosters=rosters,
                               reserve=reserve))["out"]
        self.assertEqual((o["wk"], o["v"], o["pp"], o["x"]), (WK + 1, 0.0, 0.0, 1))
        self.assertNotIn("d", o)                                  # out, not in doubt: no asterisk
        p = {"id": "out", "pos": "RB", "slot": "IR", "injury": {"status": "Out"},
             "ros": {"weekly": {WK + 1: 2.1}, "p_back": {WK + 1: 0.21}},
             "weeks_shown": {WK + 1: {"v": 2.1, "h": 10.0, "pp": 0.21}}}
        self.assertEqual(future.week_projection(p, WK + 1, {}), (0.0, "IR"))

    def check_board(self, b):
        ss, wn = b["start_sit"], b["start_sit"]["wn"]
        rows = {r["id"]: r for r in ss["rows"]}
        fw = next(w for w in b["future"]["weeks"] if w["week"] == wn)
        mine = {p["id"] for p in b["players"]}
        seen = 0
        for q in fw["lineup"] + fw["bench"] + fw["ir"]:
            if not q["id"] or q["id"] not in mine:
                continue
            r = rows[q["id"]]
            n = r if r.get("wk") == wn else r.get("nx") or {}
            if q["out"] == "bye":
                self.assertIsNone(n.get("v"), q["name"])
                continue
            self.assertEqual(n.get("v"), q["proj"], q["name"])
            if q["out"]:
                self.assertEqual((n.get("pp"), n.get("x")), (0.0, 1), q["name"])
            if q.get("healthy") is not None:
                self.assertEqual(n["h"], q["healthy"], q["name"])
                self.assertEqual(round(n["pp"], 2), q["chance"], q["name"])
            seen += 1
        return seen

    def test_every_rostered_player_reads_the_future_row(self):
        inp = fixtures.inputs()
        inp.reserve = ["9"]
        inp.waiver["rosters"][0]["reserve"] = ["9"]
        b = build(inp)
        self.assertGreaterEqual(self.check_board(b), 10)
        P = {p["id"]: p for p in b["players"]}
        self.assertTrue(P["9"].get("slot") == "IR" or P["9"].get("on_ir"))
        self.assertEqual(by_id(b["start_sit"])["9"].get("nx", {}).get("v"), 0.0)   # Out, in the IR spot: 0 next week

    def test_deliberate_break_fails(self):
        """Start/Sit blind to the reserve spot (its own reading of the player-week) fails the board check."""
        inp = fixtures.inputs()
        inp.reserve = ["9"]
        inp.waiver["rosters"][0]["reserve"] = ["9"]
        real = SS._rostered
        with mock.patch.object(SS, "_rostered", lambda i: (real(i)[0], set())):
            b = build(inp)
        with self.assertRaises(AssertionError):
            self.check_board(b)


class WeekValue(unittest.TestCase):
    """week_value: the one per-week number (median x chance) and its chance rule."""

    def test_chance(self):
        import week_value as WV
        self.assertEqual(WV.chance(0.3, 0.9, "Out"), 0.3)            # listed and priced: the absence rule's
        self.assertEqual(WV.chance(0.3, 0.9, None), 0.9)             # not listed: the model's
        self.assertEqual(WV.chance(None, None, "Questionable"), 1.0)
        self.assertEqual(WV.chance(0.8, 0.9, "IR"), 0.0)             # a reserve list: 0 every coming week

    def test_number(self):
        import week_value as WV
        self.assertEqual(WV.number(11.04, 0.46), (5.1, 11.0, 0.46, False))
        self.assertEqual(WV.number(11.0, 0.001), (0.0, 11.0, 0.0, True))


class SoftFailure(unittest.TestCase):
    def test_a_failure_warns_and_leaves_the_section_out(self):
        inp, board = inputs(), {}
        with mock.patch.object(SS, "rows", side_effect=RuntimeError("boom")):
            SS.attach(board, Ctx(values()), inp)
        self.assertNotIn("start_sit", board)
        self.assertTrue(any(w.startswith("Start/sit unavailable") for w in inp.warnings), inp.warnings)

    def test_board_survives_a_failure(self):
        with mock.patch.object(SS, "rows", side_effect=RuntimeError("boom")):
            b = build()
        self.assertNotIn("start_sit", b)
        self.assertTrue(any("Start/sit unavailable" in w for w in b["warnings"]))
        self.assertIn("lineup", b)



class GameAndPlayerContext(unittest.TestCase):
    """Owner, 14 Dec 2026: the halves show the game's script, total, team points and weather, and the player's
    usage, not the kickoff time. One value per team in g[team]; the usage is the lineup rows' own."""

    @classmethod
    def setUpClass(cls):
        global FORECAST
        FORECAST = {"wind": 14.2, "rain_mm": 2.5, "temp_f": 41.0, "wind_dir_deg": 90}
        try:
            cls.board = build()
        finally:
            FORECAST = None
            import features
            features._FORECASTS.clear()                                # the run's forecast cache

    def test_team_lookup_matches_the_lineup_rows(self):
        sec = self.board["start_sit"]
        checked = 0
        for p in self.board["players"]:
            if p.get("bye") or p["spread"] is None:
                continue
            g = sec["g"][p["team"]]
            self.assertEqual(g["spr"], round(p["spread"], 1), p["name"])
            self.assertEqual(g["tot"], round(p["total"], 1), p["name"])
            self.assertEqual(g["imp"], p["implied"], p["name"])
            checked += 1
        self.assertGreaterEqual(checked, 8)
        self.assertEqual(self.board["start_sit"]["g"]["AAA"]["spr"], -self.board["start_sit"]["g"]["BBB"]["spr"])

    def test_usage_matches_the_lineup_rows_and_free_agents_get_it(self):
        rows = by_id(self.board["start_sit"])
        seen = 0
        for p in self.board["players"]:
            r = rows[p["id"]]
            if p["pos"] in ("RB", "WR", "TE") and p["weighted_share"] is not None and not p.get("bye"):
                self.assertEqual(r["sh"], p["weighted_share"], p["name"])
                self.assertEqual(r["s4"], p["share_l4"], p["name"])
                seen += 1
        self.assertGreaterEqual(seen, 3)
        fa = rows["20"]                                                # a free agent in the fixture
        self.assertEqual(fa["o"], SS.FA)
        self.assertTrue({"sh", "s4"} & set(fa) or {"sn", "l3"} & set(fa), fa)

    def test_recent_points_are_the_last_three_games_actual(self):
        import model as M
        inp = fixtures.league_inputs()
        ctx = M.Ctx(inp)
        sp = inp.sleeper_players["1"]
        prof = ctx.profile("1", sp)
        played = [x for x in prof["role"]["games"] if x["played"] and x.get("row")][:3]
        want = round(sum(M.total_points(x["row"], ctx.s, sp["position"]) for x in played) / len(played), 1)
        u = SS._usage(ctx, "1", sp, sp["position"], inp.season)
        self.assertEqual(u["l3"], want)

    def test_weather_dome_forecast_and_absent(self):
        g = self.board["start_sit"]["g"]
        self.assertEqual(g["AAA"]["wx"], {"rf": "dome"})               # AAA's home game is in a dome
        self.assertEqual(g["BBB"]["wx"], {"rf": "dome"})
        self.assertEqual(g["CCC"]["wx"], {"w": 14, "f": 41, "r": 2.5})  # the outdoor game: the forecast
        quiet = build()["start_sit"]["g"]                              # no forecast: nothing, never a guess
        self.assertNotIn("wx", quiet["CCC"])
        self.assertEqual(quiet["AAA"]["wx"], {"rf": "dome"})

    def test_no_lines_no_keys(self):
        sec = section()                                                # the unit stub has no lines and no schedule
        self.assertEqual(sec["g"]["AAA"], {"op": "BBB", "ko": "2026-10-11T17:00:00Z"})
        self.assertNotIn("sh", by_id(sec)["w"])

    def test_size(self):
        n = len(json.dumps(self.board["start_sit"], separators=(",", ":")))
        self.assertLess(n, 400_000)

    def test_spread_sign_from_the_schedule(self):
        # The fixture's week: AAA at home with spread_line 8 (home favoured), CCC at home with -3 (home underdog).
        g = self.board["start_sit"]["g"]
        self.assertEqual((g["AAA"]["spr"], g["BBB"]["spr"]), (8.0, -8.0))
        self.assertEqual((g["CCC"]["spr"], g["DDD"]["spr"]), (-3.0, 3.0))
        self.assertEqual((g["AAA"]["imp"], g["BBB"]["imp"]), (28.0, 20.0))

    def test_schedule_wind_without_temperature_shows_no_temperature(self):
        class Cur:
            def lines(self, team, wk):
                return None, None, False
        ctx = type("C", (), {"cur": Cur()})()
        sg = {"home_team": "CCC", "away_team": "DDD", "roof": "outdoors", "wind": "11", "temp": "",
              "gameday": "2026-10-11", "gametime": "13:00"}
        out = SS._team_context(ctx, None, 5, "CCC", {}, {"CCC": sg}, None)
        self.assertEqual(out["wx"], {"w": 11})                         # not the 55F stand-in
        sg["temp"] = "38"
        self.assertEqual(SS._team_context(ctx, None, 5, "CCC", {}, {"CCC": sg}, None)["wx"], {"w": 11, "f": 38})

    def test_no_data_line_stand_in_is_not_shown(self):
        class Cur:
            def __init__(self, v): self.v = v
            def lines(self, team, wk):
                return self.v
        mk = lambda v: type("C", (), {"cur": Cur(v)})()
        self.assertNotIn("spr", SS._team_context(mk((0.0, 44.0, True)), None, 5, "CCC", {}, {}, None))
        out = SS._team_context(mk((-2.5, 41.0, True)), None, 5, "CCC", {}, {}, None)
        self.assertEqual((out["spr"], out["px"]), (-2.5, 1))           # a real estimate still shows
        self.assertEqual(SS._team_context(mk((0.0, 44.0, False)), None, 5, "CCC", {}, {}, None)["tot"], 44.0)


if __name__ == "__main__":
    unittest.main()
