"""Stud down, one heir (owner, 16 Dec 2026: "Name it, show the record (Recommended)"; registered primary
reports/registry/stud_down_heir_20261226.jsonl). Display only: the label sits on the heir's rows exactly when the
trigger fires, every bid and tier is the same with it on or off, and no tier comes from a price. Offline,
synthetic teams only."""
import copy
import os
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import go_for_it as G  # noqa: E402
import model  # noqa: E402
import own_model  # noqa: E402
import waivers  # noqa: E402

LEAGUE = ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF"] + ["BN"] * 4
PRICES = {"RB": {"median": 20, "bid": 37, "chase": 50, "n": 40, "basis": "first"},
          "WR/TE": {"median": 7, "bid": 14, "chase": 25, "n": 70, "basis": "first"}}


def back(i, car=0.0, tgt=0.0, rank=None, **kw):
    b = {"id": i, "name": i, "rank": rank, "car": car, "tgt": tgt, "long_term": False, "out": False,
         "doubtful": False, "pending": False, "gone": False, "missed": 0, "games": 5, "earlier": False}
    b.update(kw)
    b.setdefault("lead_car", b["car"])
    return b


def team(lead=None, heir=None, other=None):
    """A stud on a reserve list (played last game), one heir with 30%, a third back with 5%."""
    return [back("L", **{"car": 0.62, "tgt": 0.5, "rank": 5, "long_term": True, "missed": 0, **(lead or {})}),
            back("H", **{"car": 0.30, "tgt": 0.3, "rank": 40, **(heir or {})}),
            back("O", **{"car": 0.05, "tgt": 0.2, "rank": None, **(other or {})})]


class Trigger(unittest.TestCase):
    def test_fires_on_the_reserve_route(self):
        got = G.stud_down(team(), 6)
        self.assertEqual((got["lead"], got["heir"], got["route"]), ("L", "H", "reserve"))
        self.assertEqual(G.stud_down(team(lead={"missed": 2}), 6)["route"], "reserve")   # played 1 of the last 3

    def test_fires_on_the_third_straight_out(self):
        got = G.stud_down(team(lead={"long_term": False, "out": True, "missed": 2}), 9)
        self.assertEqual((got["heir"], got["route"]), ("H", "out3"))

    def test_week_ten_fires_and_week_eleven_does_not(self):
        self.assertIsNotNone(G.stud_down(team(), 10))
        self.assertIsNone(G.stud_down(team(), 11))

    def test_lead_ranked_thirteen_or_unranked_does_not_fire(self):
        self.assertIsNotNone(G.stud_down(team(lead={"rank": 12}), 6))
        self.assertIsNone(G.stud_down(team(lead={"rank": 13}), 6))
        self.assertIsNone(G.stud_down(team(lead={"rank": None}), 6))

    def test_lead_under_forty_percent_of_carries_does_not_fire(self):
        self.assertIsNone(G.stud_down(team(lead={"car": 0.39}), 6))
        self.assertIsNotNone(G.stud_down(team(lead={"car": 0.40}), 6))

    def test_a_lead_who_has_not_played_this_season_does_not_fire(self):
        self.assertIsNone(G.stud_down(team(lead={"missed": 2, "games": 2}), 3))          # on a reserve list since August
        self.assertIsNotNone(G.stud_down(team(lead={"missed": 1, "games": 2}), 3))
        self.assertIsNone(G.stud_down(team(lead={"long_term": False, "out": True, "missed": 2, "games": 2}), 3))
        self.assertIsNone(G.stud_down(team(lead={"missed": 0, "games": None}), 3))

    def test_the_lead_is_measured_over_his_own_games_not_the_teams(self):
        out3 = {"long_term": False, "out": True, "missed": 2}
        got = G.stud_down(team(lead={**out3, "car": 0.31, "lead_car": 0.62}), 6)     # two of the team's 4 missed
        self.assertEqual((got["heir"], got["route"], got["lead_share"]), ("H", "out3", 0.62))
        self.assertIsNone(G.stud_down(team(lead={**out3, "car": 0.62, "lead_car": 0.39}), 6))

    def test_two_healthy_backups_do_not_fire(self):
        # the other at 15%+ (under half the heir's share)
        self.assertIsNone(G.stud_down(team(heir={"car": 0.50}, other={"car": 0.16}), 6))
        # the other under 15% but at half the heir's share or more
        self.assertIsNone(G.stud_down(team(heir={"car": 0.20}, other={"car": 0.12}), 6))
        self.assertIsNotNone(G.stud_down(team(heir={"car": 0.30}, other={"car": 0.14}), 6))

    def test_an_injured_other_back_does_not_count_against_the_heir(self):
        for k in ("long_term", "out", "doubtful", "gone"):
            self.assertEqual(G.stud_down(team(other={"car": 0.25, k: True}), 6)["heir"], "H", k)

    def test_a_short_absence_does_not_fire(self):
        for kw in ({"long_term": False, "out": True, "missed": 0}, {"long_term": False, "out": True, "missed": 1},
                   {"long_term": False, "out": True, "missed": 3},
                   {"long_term": False, "doubtful": True, "missed": 2},
                   {"long_term": False, "missed": 2},                       # Questionable or no listing
                   {"long_term": False, "out": True, "missed": 2, "pending": True},
                   {"pending": True}, {"doubtful": True},
                   {"missed": 3}, {"missed": None}):
            self.assertIsNone(G.stud_down(team(lead=kw), 6), kw)

    def test_a_lead_traded_released_or_already_out_earlier_does_not_fire(self):
        self.assertIsNone(G.stud_down(team(lead={"gone": True}), 6))
        self.assertIsNone(G.stud_down(team(lead={"earlier": True}), 6))

    def test_an_heir_who_is_out_or_has_no_carries_is_no_heir(self):
        # the heir out: the next healthy back is the only one, at 5%: he is the heir
        got = G.stud_down(team(heir={"out": True}), 6)
        self.assertEqual(got["heir"], "O")
        self.assertIsNone(G.stud_down(team(heir={"out": True}, other={"car": 0.0}), 6))
        self.assertIsNone(G.stud_down([back("L", car=0.9, rank=1, long_term=True)], 6))

    def test_ties_go_to_targets_then_id(self):
        bs = [back("L", car=0.6, rank=3, long_term=True), back("B", car=0.0, tgt=0.1), back("A", car=0.0, tgt=0.3),
              back("H", car=0.4, tgt=0.1)]
        self.assertEqual(G.stud_down(bs, 6)["heir"], "H")

    def test_words_are_within_the_cap_and_say_no_dollar(self):
        t = G.stud_heir_text()
        self.assertEqual(t, {"label": "Stud down, one heir", "record": "13 since 2016: 1 kept the job"})
        for s in t.values():
            self.assertEqual(model.say_cap(s), s)
            self.assertLessEqual(len(s), model.SAY_MAX)
            self.assertNotIn("$", s)


class Inputs(unittest.TestCase):
    def test_backs_shares_count_backs_only_over_the_last_four_team_games(self):
        rows = {("BUF", w): [{"player_id": "gL", "position": "RB", "carries": 20, "targets": 2},
                             {"player_id": "gQ", "position": "QB", "carries": 10, "targets": 0},
                             {"player_id": "gH", "position": "RB", "carries": 5 if w > 1 else 100, "targets": 2}]
                for w in range(1, 6)}
        d = SimpleNamespace(team={k: {} for k in rows}, by_team_week=rows)
        sh = G.backs_shares(d, "BUF", 6)                    # weeks 2-5: week 1's 100 carries are out of the window
        self.assertAlmostEqual(sh["gL"][0], 0.8)
        self.assertAlmostEqual(sh["gH"][1], 0.5)
        self.assertNotIn("gQ", sh)

    def test_lead_share_reads_his_own_last_four_played_games_then_last_season(self):
        games = {"a": [((2026, 17), {"team": "NYJ", "pos": "RB", "car": 30}),       # last season, another team
                       ((2027, 1), {"team": "BUF", "pos": "RB", "car": 20}), ((2027, 2), {"team": "BUF", "pos": "RB", "car": 20}),
                       ((2027, 3), {"team": "BUF", "pos": "RB", "car": 20}), ((2027, 6), {"team": "BUF", "pos": "RB", "car": 99})]}
        tw = {("NYJ", 2026, 17): {"rb_car": 30}, ("BUF", 2027, 6): {"rb_car": 99},
              **{("BUF", 2027, w): {"rb_car": 25 if w <= 3 else 40} for w in range(1, 6)}}
        g = G._Games(SimpleNamespace(games=games, team_week=tw))
        self.assertAlmostEqual(G.lead_share(g, "a", 2027, 6), 90 / 105)   # weeks 1-3 and 2026 W17; 4-5 missed
        self.assertAlmostEqual(G.lead_share(g, "a", 2027, 2), 50 / 55)
        self.assertEqual(G.lead_share(g, "zz", 2027, 6), 0.0)

    def test_rb_ranks_read_the_last_four_played_games_then_last_season(self):
        games = {"a": [((2026, 16), {"pos": "RB", "pts": 30.0}), ((2026, 17), {"pos": "RB", "pts": 30.0}),
                       ((2027, 1), {"pos": "RB", "pts": 10.0}), ((2027, 2), {"pos": "RB", "pts": 10.0})],
                 "b": [((2027, 1), {"pos": "RB", "pts": 15.0}), ((2027, 2), {"pos": "RB", "pts": 15.0}),
                       ((2027, 3), {"pos": "RB", "pts": 15.0})],
                 "c": [((2027, 1), {"pos": "RB", "pts": 50.0}), ((2027, 2), {"pos": "RB", "pts": 50.0})],
                 "w": [((2027, k), {"pos": "WR", "pts": 40.0}) for k in (1, 2, 3)]}
        g = G._Games(SimpleNamespace(games=games, team_week={}))
        self.assertEqual(G.rb_ranks(g, 2027, 4), {"a": 1, "b": 2})        # a: 20 a game; c under 3 games; no WR

    def test_earlier_ruled_finds_the_first_week(self):
        tw = [1, 2, 3, 4, 5, 6, 7]
        self.assertTrue(G.earlier_ruled(tw, {1, 2, 3}, 6, lambda w: w >= 4, lambda w: None))
        self.assertFalse(G.earlier_ruled(tw, {1, 2, 3, 4, 5}, 6, lambda w: False, lambda w: None))
        self.assertTrue(G.earlier_ruled(tw, {1, 2}, 6, lambda w: False, lambda w: "Out" if w == 5 else None))
        self.assertFalse(G.earlier_ruled(tw, {1, 2}, 5, lambda w: False, lambda w: "Out" if w == 5 else None))


def league(lead_status="IR", season=2027, week=6, extra_rbs=0, lead_team="BUF", lead_missed=0):
    """A synthetic league-wide history: BUF's stud gL (25 a game, 20 carries), heir gH (8), third back gO (1)."""
    rows, games, tg, tw = {}, {}, {}, {}
    for w in range(1, week):
        sat = w >= week - lead_missed                       # the lead sat this game: the heir carries more
        line = [("gL", 20, 3, 25.0), ("gH", 8, 2, 6.0), ("gO", 1, 1, 1.0)]
        if sat:
            line = [("gH", 24, 4, 14.0), ("gO", 2, 1, 1.0)]
        rows[("BUF", w)] = [{"player_id": g, "position": "RB", "carries": c, "targets": t} for g, c, t, _ in line]
        tw[("BUF", season, w)] = {"rb_car": sum(c for _, c, _, _ in line), "played": True}
        for g, c, _, pts in line:
            games.setdefault(g, []).append(((season, w), {"team": "BUF", "pos": "RB", "pts": pts, "car": c}))
        for i in range(extra_rbs):
            games.setdefault(f"x{i}", []).append(((season, w), {"team": "MIA", "pos": "RB", "pts": 30.0 + i}))
    tg[("BUF", season)] = list(range(1, week))
    d = SimpleNamespace(team={k: {} for k in rows}, by_team_week=rows, gsis_for=lambda sp: sp.get("gsis_id"))
    hist = SimpleNamespace(games=games, team_week=tw, team_games=tg, played=lambda t, s, w: True, news=None)
    sps = {"L": {"position": "RB", "team": lead_team, "injury_status": lead_status, "gsis_id": "gL", "full_name": "L"},
           "H": {"position": "RB", "team": "BUF", "gsis_id": "gH", "full_name": "H"},
           "O": {"position": "RB", "team": "BUF", "gsis_id": "gO", "full_name": "O"}}
    ctx = SimpleNamespace(cur=d, matrix_values={})
    inp = SimpleNamespace(matrix=object(), season=season, week=week, sleeper_players=sps, injuries=None,
                          injury_source="sleeper", warnings=[])
    return ctx, inp, hist


class Wiring(unittest.TestCase):
    def heirs(self, **kw):
        ctx, inp, hist = league(**kw)
        with mock.patch.object(own_model, "history_for", return_value=hist):
            return waivers.stud_heirs(ctx, inp)

    def test_the_league_pass_finds_the_heir(self):
        got = self.heirs()
        self.assertEqual(list(got), ["H"])
        self.assertEqual((got["H"]["lead"], got["H"]["team"], got["H"]["route"]), ("L", "BUF", "reserve"))

    def test_the_league_pass_finds_the_third_straight_out_on_his_own_games(self):
        got = self.heirs(lead_status="Out", lead_missed=2)     # 40 of 110 (36%) of the team's last four games,
        self.assertEqual(list(got), ["H"])                     # 20 of 29 in the three games he played
        self.assertEqual(got["H"]["route"], "out3")
        self.assertAlmostEqual(got["H"]["lead_share"], 20 / 29)
        self.assertEqual(self.heirs(lead_status="Out", lead_missed=3), {})      # a fourth straight: not the first week

    def test_the_league_pass_skips_a_lead_who_played_only_last_season(self):
        ctx, inp, hist = league(week=3, lead_missed=2)          # gL sat both games; his games are last season's
        last = [((2026, w), {"team": "BUF", "pos": "RB", "pts": 25.0, "car": 20}) for w in (15, 16, 17)]
        tw = {("BUF", 2026, w): {"rb_car": 25, "played": True} for w in (15, 16, 17)}
        hist.games["gL"] = list(last)
        hist.team_week.update(tw)
        with mock.patch.object(own_model, "history_for", return_value=hist):
            self.assertEqual(waivers.stud_heirs(ctx, inp), {})
        ctx, inp, hist2 = league(week=3, lead_missed=1)         # he played Week 1: the lead, now on a reserve list
        hist2.games["gL"] = last + hist2.games["gL"]
        hist2.team_week.update(tw)
        with mock.patch.object(own_model, "history_for", return_value=hist2):
            self.assertEqual(list(waivers.stud_heirs(ctx, inp)), ["H"])

    def test_the_league_pass_needs_the_stud_the_week_and_the_listing(self):
        self.assertEqual(self.heirs(extra_rbs=12), {})                    # the lead ranks 13th
        self.assertEqual(self.heirs(week=11), {})
        self.assertEqual(self.heirs(lead_status="Questionable"), {})
        self.assertEqual(self.heirs(lead_status="Out"), {})                # played last week: a short absence
        self.assertEqual(self.heirs(lead_team="NYJ"), {})                  # traded: gone, not out

    def test_earlier_reserve_week_on_dated_rosters_blocks_a_later_week(self):
        ctx, inp, hist = league(week=7)
        rows = ctx.cur.by_team_week
        rows[("BUF", 6)] = [r for r in rows[("BUF", 6)] if r["player_id"] != "gL"]
        hist.games["gL"] = [x for x in hist.games["gL"] if x[0][1] != 6]
        hist.news = SimpleNamespace(seasons_ros={2027}, ros={(2027, 6, "gL"): ("RES", "BUF")},
                                    report=lambda s, w, g: None)
        with mock.patch.object(own_model, "history_for", return_value=hist):
            self.assertEqual(waivers.stud_heirs(ctx, inp), {})
        ctx, inp, hist = league(week=7)
        rows = ctx.cur.by_team_week
        rows[("BUF", 6)] = [r for r in rows[("BUF", 6)] if r["player_id"] != "gL"]
        hist.games["gL"] = [x for x in hist.games["gL"] if x[0][1] != 6]
        hist.news = SimpleNamespace(seasons_ros={2027}, ros={}, report=lambda s, w, g: None)
        with mock.patch.object(own_model, "history_for", return_value=hist):
            self.assertEqual(list(waivers.stud_heirs(ctx, inp)), ["H"])     # week 7 is his first such week

    def test_only_free_agent_heirs_are_labelled(self):
        trig = {"H": {"lead": "L"}, "R": {"lead": "Z"}}
        got = waivers.stud_heir_rows(trig, ["H", "X", "Y"])
        self.assertEqual(got, {"H": G.stud_heir_text()})                   # R is rostered: no candidate row
        self.assertEqual(waivers.stud_heir_rows({}, ["H", "X"]), {})

    def test_no_history_labels_nobody_and_a_failure_warns(self):
        ctx, inp, _ = league()
        inp.matrix = None
        self.assertEqual(waivers.stud_heirs(ctx, inp), {})


def imp(cls, weeks, suggested=7, value=12.0):
    return {"class": cls, "suggested": suggested, "value_dollars": value, "verdict": "bid to win",
            "why": f"x. Worth ${value:.0f} · market $6 · bid ${suggested} (over 75% of similar wins).",
            "weeks": [{"week": w, "starts": s} for w, s in weeks]}


def pool(pos, n, top=30.0):
    return [(f"{pos}{i}", pos, top - i * 0.5) for i in range(1, n + 1)]


class Rows(unittest.TestCase):
    def rows(self):
        return [{"player_id": "RB3", "importance": imp("bench", [(6, False), (7, False)]), "bid": {"suggested": 2}},
                {"player_id": "RB4", "importance": imp("starter now", [(6, True), (7, True)]), "bid": {"suggested": 7}},
                {"player_id": "RB5", "importance": imp("starter soon", [(6, False), (7, True)]), "bid": {"suggested": 5}}]

    def run_rows(self, triggered, market=None, boom=False):
        rows = self.rows()
        vals = pool("RB", 30) + pool("WR", 40)
        mv = {pid: {"value": v} for pid, _, v in vals}
        sps = {pid: {"position": pos, "team": "MIA"} for pid, pos, _ in vals}
        ctx = SimpleNamespace(matrix_values=mv, live_values=lambda pid, team: (mv.get(pid), mv.get(pid), None))
        inp = SimpleNamespace(league={"roster_positions": LEAGUE, "settings": {"playoff_week_start": 15,
                                                                             "playoff_teams": 6}},
                              waiver={"history": []}, sleeper_players=sps, season=2027, week=6, warnings=[])
        cands = [{"id": r["player_id"], "name": r["player_id"], "pos": "RB", "team": "MIA", "games": [],
                  "mates_out": [], "availability": {"status": "waivers"}, "week": 6} for r in rows]
        heirs = mock.patch.object(waivers, "stud_heirs", side_effect=RuntimeError("x")) if boom else \
            mock.patch.object(waivers, "stud_heirs", return_value=triggered)
        with mock.patch.object(waivers, "go_for_it_history", return_value=({}, PRICES)), \
                mock.patch.object(waivers, "go_for_it_market", return_value=market or {}), heirs:
            out = waivers.go_for_it_rows(ctx, inp, cands, rows, 200.0, 12)
        return out, rows, inp

    def test_label_only_on_the_heirs_rows(self):
        out, rows, _ = self.run_rows({"RB4": {"lead": "L"}, "RB9": {"lead": "Z"}})
        self.assertEqual([r["player_id"] for r in rows if "stud_heir" in r], ["RB4"])
        self.assertEqual([g["player_id"] for g in out if "stud_heir" in g], ["RB4"])
        self.assertEqual(next(g for g in out if g["player_id"] == "RB4")["stud_heir"], G.stud_heir_text())
        out, rows, _ = self.run_rows({"RB3": {"lead": "L"}})               # a bench Best add: his row, no band row
        self.assertEqual([r["player_id"] for r in rows if "stud_heir" in r], ["RB3"])
        self.assertFalse(any("stud_heir" in g for g in out))
        out, rows, _ = self.run_rows({})
        self.assertFalse(any("stud_heir" in r for r in rows + out))

    def test_bids_and_tiers_are_the_same_with_the_trigger_on_and_off(self):
        rec = {"n": 5, "m": 1, "since": 2023, "over": 40}
        for heir in ("RB3", "RB4", "RB5"):
            on_out, on_rows, _ = self.run_rows({heir: {"lead": "L"}}, {"all_in": rec})
            off_out, off_rows, _ = self.run_rows({}, {"all_in": rec})

            def strip(xs):
                xs = copy.deepcopy(xs)
                for x in xs:
                    x.pop("stud_heir", None)
                return xs
            self.assertEqual(strip(on_out), off_out, heir)
            self.assertEqual(strip(on_rows), off_rows, heir)
            for a, b in zip(on_out, off_out):
                for k in ("bid", "chase", "bid_text", "basis", "tier", "price"):
                    self.assertEqual(a[k], b[k])
            for a, b in zip(on_rows, off_rows):
                for k in ("importance", "bid", "tier"):
                    self.assertEqual(a.get(k), b.get(k))

    def test_no_tier_from_a_price(self):
        rec = {"n": 5, "m": 1, "since": 2023, "over": 10}
        out, rows, _ = self.run_rows({}, {"all_in": rec})
        self.assertNotIn("all_in", G.TIERS)
        self.assertTrue(out)
        for g in out:
            self.assertGreater(max(g["price"]["bid"], g["chase"] or 0), rec["over"])
            self.assertEqual(g["tier"], "go_for_it")
            self.assertIsNotNone(g["all_in"])                               # the All in? record stays
        self.assertTrue(all(r["tier"] in G.TIERS for r in rows))

    def test_a_failing_pass_labels_nobody_and_warns(self):
        out, rows, inp = self.run_rows(None, boom=True)
        self.assertFalse(any("stud_heir" in r for r in rows + out))
        self.assertTrue(any("Stud down" in w for w in inp.warnings))
        off_out, off_rows, _ = self.run_rows({})
        self.assertEqual((out, rows), (off_out, off_rows))

    def test_find_labels_only_the_named_band_row(self):
        vals = pool("RB", 30)
        fas = [{"player_id": p, "name": p, "pos": "RB", "team": "MIA", "availability": {"status": "waivers"}}
               for p in ("RB2", "RB4")]
        tg = {p: {"importance": {"class": "starter now"}, "weeks_in_lineup": [{"week": 6, "in": True}]}
              for p in ("RB2", "RB4")}
        args = (fas, vals, G.starter_counts(LEAGUE, 12), {}, 2027, PRICES, 200.0, tg)
        on = G.find(*args, stud={"RB4": G.stud_heir_text()})
        off = G.find(*args)
        self.assertEqual([r["player_id"] for r in on if "stud_heir" in r], ["RB4"])
        self.assertEqual([{k: v for k, v in r.items() if k != "stud_heir"} for r in on], off)


if __name__ == "__main__":
    unittest.main()
