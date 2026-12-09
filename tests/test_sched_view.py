"""The schedule view (scripts/sched_view.py): each later week's opponent and its rank against the
player's position. Offline, synthetic. One test per rule: the direction, ties, a bye, too few games,
point-in-time, the one measure (matrix.opp_allowed), K and DEF, and "it only adds keys"."""
import copy
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import coming  # noqa: E402
import fixtures  # noqa: E402
import future  # noqa: E402
import matrix as M  # noqa: E402
import model  # noqa: E402
import sched_view as SV  # noqa: E402

S = {"rec": 1.0, "xpm": 1.0, "sack": 1.0}     # a catch, an extra point and a sack are a point each


class Row(dict):
    """A stat line whose other columns are 0."""
    def __missing__(self, k):
        return "0"


def line(defence, week, pts, pos="WR"):
    """`pos` scored `pts` against `defence` that week."""
    return Row(position=pos, opponent_team=defence, team="OFF", week=str(week), receptions=str(pts))


def data(pw=(), team_rows=None, games=None, score=None):
    return SimpleNamespace(pw=list(pw), team_rows=team_rows or {}, games=games or {}, score=score or {})


def ranks(d, week, teams, pos="WR"):
    recent, avg = M.allowed_recent(d, S, week, with_kdef=True)
    return SV.rank_positions(recent, avg, teams)[pos]


def allowed(per_game: dict, weeks=range(1, 6)):
    return [line(t, w, pts) for t, pts in per_game.items() for w in weeks]


class RankRules(unittest.TestCase):
    def test_rank_1_is_the_toughest_defence_and_the_last_rank_the_softest(self):
        d = data(allowed({"A": 5, "B": 10, "C": 15, "D": 20}))
        r = ranks(d, 6, "ABCD")
        self.assertEqual(SV.TOUGHEST, 1)
        self.assertEqual({t: r[t]["rank"] for t in "ABCD"}, {"A": 1, "B": 2, "C": 3, "D": 4})
        # The same measure as the model's input: the toughest has the lowest "opponent allowed".
        oa = M.opp_allowed(d, S, 6)
        self.assertEqual(min("ABCD", key=lambda t: oa[(t, "WR")]), "A")
        self.assertLess(oa[("A", "WR")], 1.0)
        self.assertGreater(oa[("D", "WR")], 1.0)

    def test_equal_defences_share_a_rank_and_the_next_is_skipped(self):
        r = ranks(data(allowed({"A": 5, "B": 10, "C": 10, "D": 20})), 6, "ABCD")
        self.assertEqual([r[t]["rank"] for t in "ABCD"], [1, 2, 2, 4])

    def test_a_team_with_too_few_games_has_no_rank_and_does_not_move_the_others(self):
        pw = allowed({"A": 5, "B": 10, "C": 15, "D": 20}) + allowed({"E": 1}, weeks=range(4, 4 + SV.MIN_GAMES - 1))
        r = ranks(data(pw), 6, "ABCDE")
        self.assertEqual(r["E"], {"rank": None, "games": SV.MIN_GAMES - 1})   # it would have been the toughest
        self.assertEqual([r[t]["rank"] for t in "ABCD"], [1, 2, 3, 4])
        self.assertEqual(ranks(data(pw), 6, "ABCDEF")["F"], {"rank": None, "games": 0})   # no game at all

    def test_the_games_behind_a_rank_are_the_last_five(self):
        pw = allowed({"A": 30}, weeks=range(1, 4)) + allowed({"A": 5}, weeks=range(4, 9)) \
            + allowed({"B": 10}, weeks=range(1, 9))
        r = ranks(data(pw), 9, "AB")
        self.assertEqual((r["A"]["rank"], r["A"]["games"]), (1, M.ALLOWED_WINDOW))   # Weeks 1-3 no longer count

    def test_point_in_time_a_game_not_played_before_this_week_moves_nothing(self):
        base = allowed({"A": 5, "B": 10, "C": 15, "D": 20})
        before = ranks(data(base), 6, "ABCD")
        # Week 6 is on the schedule and unplayed: no stat line, no change.
        sched = {(t, 6): {"opp": o, "home": True} for t, o in (("A", "D"), ("D", "A"))}
        self.assertEqual(ranks(data(base, games=sched), 6, "ABCD"), before)
        # A line dated this week or later (a game under way) is not behind this week's rank.
        late = [line("A", 6, 99), line("D", 7, 0)]
        self.assertEqual(ranks(data(base + late), 6, "ABCD"), before)
        self.assertEqual(ranks(data(base + late), 7, "ABCD")["A"]["rank"], 4)   # once Week 6 is in, it counts

    def test_kickers_and_defences_rank_on_their_own_position(self):
        # A v X and B v Y, Weeks 1-3. For "DEF" the team ranked is the OFFENCE the defence faces.
        games, rows, score, pw = {}, {}, {}, []
        sacks = {"A": 3, "B": 3, "X": 5, "Y": 1}      # X's defence scores 5 a game against A's offence
        kicks = {"A": 3, "B": 3, "X": 4, "Y": 2}      # X's kicker scores 4 a game against A
        for w in (1, 2, 3):
            for t, o in (("A", "X"), ("X", "A"), ("B", "Y"), ("Y", "B")):
                games[(t, w)] = {"opp": o, "home": t in "AB"}
                rows[(t, w)] = Row(def_sacks=str(sacks[t]))
                score[(t, w)] = (20, 20)
                if not (t == "Y" and w == 3):          # Y's kicker has no line in Week 3: that game is a 0
                    pw.append(Row(position="K", team=t, week=str(w), pat_made=str(kicks[t])))
        d = data(pw, rows, games, score)
        dfn = ranks(d, 4, "ABXY", "DEF")
        self.assertEqual({t: dfn[t]["rank"] for t in "ABXY"}, {"B": 1, "X": 2, "Y": 2, "A": 4})
        k = ranks(d, 4, "ABXY", "K")
        self.assertEqual({t: k[t]["rank"] for t in "ABXY"}, {"B": 1, "X": 2, "Y": 2, "A": 4})
        self.assertEqual(k["B"]["games"], 3)
        # K and DEF are for the schedule view only: the model's input keeps its positions.
        self.assertFalse([key for key in M.opp_allowed(d, S, 4) if key[1] in ("K", "DEF")])


TAB = {"week": 5, "last_week": 17, "toughest": 1, "window": 5, "min_games": 3,
       "ranks": {"WR": {"BBB": {"rank": 7, "games": 5}, "CCC": {"rank": None, "games": 2}},
                 "DEF": {"BBB": {"rank": 30, "games": 5}}},
       "games": {"AAA": {5: ["BBB", True], 6: ["CCC", False], 15: ["BBB", False], 16: ["BBB", True], 17: ["CCC", True]},
                 "BBB": {5: ["AAA", False]}}}


class Cells(unittest.TestCase):
    def test_a_week_is_the_opponent_home_or_away_its_rank_and_the_games_behind_it(self):
        self.assertEqual(SV.cell(TAB, "AAA", "WR", 5), {"week": 5, "opp": "BBB", "home": True, "rank": 7, "games": 5})
        self.assertEqual(SV.cell(TAB, "AAA", "DEF", 5)["rank"], 30)             # his own position's rank
        self.assertEqual(SV.cell(TAB, "AAA", "WR", 6), {"week": 6, "opp": "CCC", "home": False, "rank": None, "games": 2})

    def test_a_bye_week_says_bye(self):
        self.assertEqual(SV.cell(TAB, "AAA", "WR", 7), {"week": 7, "bye": True})

    def test_nothing_outside_the_table(self):
        for team, week in (("ZZZ", 6), (None, 6), ("AAA", 4), ("AAA", 18), ("AAA", None)):
            self.assertIsNone(SV.cell(TAB, team, "WR", week), (team, week))
        self.assertIsNone(SV.cell(None, "AAA", "WR", 6))
        self.assertIsNone(SV.summary(TAB, "ZZZ", "WR"))

    def test_the_summary_is_the_next_four_weeks_and_the_playoff_weeks_in_order(self):
        s = SV.summary(TAB, "AAA", "WR")
        self.assertEqual([c["week"] for c in s["next"]], [5, 6, 7, 8])           # this week leads (owner, 8 Dec 2026)
        s = SV.summary(TAB, "AAA", "WR", started=True)
        self.assertEqual([c["week"] for c in s["next"]], [6, 7, 8, 9])           # his game has kicked off
        self.assertEqual([c.get("opp") for c in s["playoffs"]], ["BBB", "BBB", "CCC"])
        late = SV.summary({**TAB, "week": 15}, "AAA", "WR")
        self.assertEqual([c["week"] for c in late["next"]], [15, 16, 17])       # never past the fantasy season

    def test_the_json_board_reads_the_same(self):
        tab = json.loads(json.dumps(TAB))                                       # week keys are strings now
        for w in (5, 6, 7, 15):
            self.assertEqual(SV.cell(tab, "AAA", "WR", w), SV.cell(TAB, "AAA", "WR", w))


def adds_only(a, b, path=""):
    """Every value of `a` is in `b`, unchanged; b may hold more keys. Returns the first difference."""
    if isinstance(a, dict) and isinstance(b, dict):
        for k, v in a.items():
            if k not in b:
                return f"{path}.{k} removed"
            bad = adds_only(v, b[k], f"{path}.{k}")
            if bad:
                return bad
        return None
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return next((bad for i, (x, y) in enumerate(zip(a, b)) if (bad := adds_only(x, y, f"{path}[{i}]"))), None)
    return None if a == b and type(a) is type(b) else f"{path} changed"


def small_board():
    row = {"id": "p1", "name": "Ace", "pos": "WR", "team": "AAA"}
    return {"week": 5, "sched": TAB,
            "players": [{**row, "ros": {"value": 9.0, "weekly": {5: 9.0, 6: 9.5, 7: None}, "byes": [7]}},
                        {"id": "p2", "name": "Nomad", "pos": "RB", "team": None, "ros": None}],
            "byes": {"rows": [{"player_id": "p1", "name": "Ace", "pos": "WR", "team": "AAA"}]},
            "waivers": {"targets": [{"player_id": "f1", "name": "Free", "pos": "WR", "team": "AAA", "ros": 8.0,
                                     "drop": {"player_id": "p1", "name": "Ace", "ros": 9.0}}],
                        "drop_candidates": [{"player_id": "p1", "name": "Ace", "pos": "WR", "ros": 9.0}],
                        "defense": {"mine": None, "pivot": [{"player_id": "AAA", "team": "AAA", "ros": 7.0}]},
                        "plan": {"steps": [{"add": {"id": "f1", "name": "Free", "pos": "WR", "team": "AAA"},
                                            "drop": {"id": "p1", "name": "Ace", "pos": None}}]}}}


class Annotate(unittest.TestCase):
    def test_a_team_that_has_kicked_off_starts_at_next_week(self):
        b = small_board()
        b["clock"] = {"built": "2026-10-11T20:00:00Z", "kickoffs": {"AAA": "2026-10-11T17:00:00Z"}}
        SV.annotate(b)
        self.assertEqual(b["waivers"]["targets"][0]["sched_sum"], SV.summary(TAB, "AAA", "WR", started=True))
        b = small_board()
        b["clock"] = {"built": "2026-10-11T16:00:00Z", "kickoffs": {"AAA": "2026-10-11T17:00:00Z"}}
        SV.annotate(b)
        self.assertEqual(b["waivers"]["targets"][0]["sched_sum"]["next"][0]["week"], TAB["week"])

    def test_it_only_adds_keys(self):
        b = small_board()
        before = copy.deepcopy(b)
        SV.annotate(b)
        self.assertIsNone(adds_only(before, b))
        self.assertNotEqual(before, b)

    def test_every_view_gets_the_same_cell(self):
        b = small_board()
        SV.annotate(b)
        self.assertEqual(b["players"][0]["ros_sched"], [SV.cell(TAB, "AAA", "WR", w) for w in (5, 6, 7)])
        self.assertEqual(b["players"][0]["ros_sched"][2], {"week": 7, "bye": True})
        self.assertNotIn("sched_sum", b["players"][0])                           # he has the per-week list
        summ = SV.summary(TAB, "AAA", "WR")
        w = b["waivers"]
        self.assertEqual(w["targets"][0]["sched_sum"], summ)
        self.assertEqual(w["targets"][0]["drop"]["sched_sum"], summ)             # his team from the roster
        self.assertEqual(w["drop_candidates"][0]["sched_sum"], summ)
        self.assertEqual(w["plan"]["steps"][0]["drop"]["sched_sum"], summ)       # pos None on the row: the card's
        self.assertEqual(w["defense"]["pivot"][0]["sched_sum"], SV.summary(TAB, "AAA", "DEF"))
        # A player without a team (or a team the table doesn't know) is left as he is.
        self.assertNotIn("sched_sum", b["players"][1])
        self.assertNotIn("ros_sched", b["players"][1])

    def test_no_table_no_change(self):
        b = small_board()
        del b["sched"]
        before = copy.deepcopy(b)
        SV.annotate(b)
        self.assertEqual(before, b)


class OnTheBoard(unittest.TestCase):
    """The synthetic league (tests/fixtures.py): Weeks 1-4 played, Week 5 is the target, AAA and BBB
    are on bye in Week 14."""

    @classmethod
    def setUpClass(cls):
        cls.inp = fixtures.inputs()
        cls.ctx = model.Ctx(cls.inp)
        cls.tab = SV.table(cls.ctx)

    def test_the_rank_is_the_models_opponent_allowed_in_order(self):
        oa = M.opp_allowed(self.ctx.cur, self.ctx.s, fixtures.WEEK)
        self.assertTrue(oa)
        for (a, pos) in oa:
            for (b, pos2) in oa:
                ra, rb = (self.tab["ranks"][pos][t]["rank"] for t in (a, b)) if pos == pos2 else (None, None)
                if ra is not None and rb is not None and round(oa[(a, pos)], 6) < round(oa[(b, pos)], 6):
                    self.assertLess(ra, rb, (pos, a, b))

    def test_every_position_ranks_and_only_played_games_are_behind_it(self):
        self.assertEqual(self.tab["toughest"], SV.TOUGHEST)
        for pos in ("WR", "RB", "K", "DEF"):
            got = self.tab["ranks"][pos]
            self.assertEqual(set(got), set(fixtures.TEAMS), pos)
            self.assertTrue(all(v["games"] <= fixtures.WEEK - 1 for v in got.values()), pos)   # Weeks 1-4
        self.assertEqual({v["games"] for v in self.tab["ranks"]["DEF"].values()}, {fixtures.WEEK - 1})

    def test_point_in_time_this_weeks_lines_do_not_move_the_table(self):
        inp = fixtures.inputs()
        pw, tw, _sn, _inj = fixtures.season_data(fixtures.SEASON, range(fixtures.WEEK, fixtures.WEEK + 1))
        for r in pw:
            r["receptions"], r["receiving_yards"], r["rushing_yards"] = "40", "400", "300"
        inp.player_weeks = inp.player_weeks + pw          # the current week's games, published while it is on
        inp.team_weeks = inp.team_weeks + tw
        self.assertEqual(SV.table(model.Ctx(inp))["ranks"], self.tab["ranks"])

    def test_the_board_carries_the_table_and_the_bye(self):
        b = model.build_board(fixtures.inputs())
        self.assertFalse([w for w in b["warnings"] if "Schedule view" in w])
        self.assertEqual(b["sched"]["ranks"], self.tab["ranks"])
        self.assertEqual(SV.cell(b["sched"], "AAA", "WR", 14), {"week": 14, "bye": True})
        tab = b["sched"]
        mine = [p for p in b["players"] if p.get("team") == "AAA" and (p.get("ros") or {}).get("weekly")]
        self.assertTrue(mine)
        for p in mine:
            sc = p["ros_sched"]
            self.assertEqual([c["week"] for c in sc], sorted(int(w) for w in p["ros"]["weekly"]))
            self.assertEqual([c for c in sc if c["week"] == 14], [{"week": 14, "bye": True}])
            self.assertNotIn("sched", p["ros"])               # his ros stays what Ctx.ros_live returned
        # Future lineups: every row with a team carries that week's cell, read from the one table.
        rows = [(fw["week"], r) for fw in b["future"]["weeks"] for r in fw["lineup"] + fw["bench"] if r.get("team")]
        self.assertTrue(rows)
        for w, r in rows:
            self.assertEqual(r["sched"], SV.cell(tab, r["team"], r["pos"], w), (w, r["name"]))
        self.assertTrue(any(r["sched"].get("bye") for w, r in rows if w == 14))
        # Coming weeks: the playoff opponents carry the rank, and a missing starter his week's cell.
        team = {r["name"]: r["team"] for r in b["byes"]["rows"]}
        po = b["coming"]["playoffs"]
        self.assertTrue(po)
        for row in po:
            for o in row["opps"]:
                c = SV.cell(tab, team[row["name"]], row["pos"], o["week"])
                self.assertEqual((o["home"], o["rank"], o["games"]), (c["home"], c["rank"], c["games"]), row["name"])
        missed = [(cw["week"], m) for cw in b["coming"]["weeks"] for m in cw["missing"]]
        self.assertTrue(any(m["sched"] == {"week": 14, "bye": True} for w, m in missed if w == 14))
        # The views built again from the published board, and from its JSON, are what was published.
        j = json.loads(json.dumps(b))
        for blk, fn in (("future", future.future_block), ("coming", coming.coming_block)):
            self.assertEqual(json.loads(json.dumps(fn(b))), j[blk], blk)
            self.assertEqual(json.loads(json.dumps(fn(j))), j[blk], blk)
        again = copy.deepcopy(j)
        SV.annotate(again)                                    # and annotating it again changes nothing
        self.assertEqual(again, j)

    def test_without_the_table_the_views_are_as_before(self):
        b = model.build_board(fixtures.inputs())
        bare = {k: v for k, v in b.items() if k != "sched"}
        strip = lambda x: ({k: strip(v) for k, v in x.items() if k not in ("sched", "home", "rank", "games")}   # noqa: E731
                           if isinstance(x, dict) else [strip(v) for v in x] if isinstance(x, list) else x)
        self.assertEqual(future.future_block(bare), strip(b["future"]))
        self.assertEqual(coming.coming_block(bare), strip(b["coming"]))


if __name__ == "__main__":
    unittest.main()
