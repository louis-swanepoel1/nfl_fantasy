"""This week's chance of playing for a player hurt in the game just played (Dec 2026,
reports/returns.md, "This week's chance").

Owner, 1 Dec 2026: "Strange suffered a concussion. If he can get through the protocol, he can play
this week." Before, a left-over Sleeper Out made this week's chance 0 until the week's report ruled.
That is true of any injury and any position, not of concussions or tight ends: a status left over
from the game he was hurt in is not a ruling. While he is in the hurt state (returns.HURT) and the
fit's table serves his injury group and position for this week (returns.HurtServed.week, adopted on
calibration), this week's chance is the family's chance that he plays his team's next game (its
game 0). One hook, live boards only (matrix.hurt_this_week, through
returns.Returns.this_week_hurt); everything that reads the chance follows from that one number, and
no week shows two chances for the same game. The lineup never starts him: his status stays Out.

Offline, synthetic (test_hurt_last_game's season builder, test_cards_absence's fixture board).
"""
from __future__ import annotations

import inspect
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import coming as C  # noqa: E402
import matrix as M  # noqa: E402
import returns as R  # noqa: E402
import waivers  # noqa: E402
from test_hurt_last_game import CONC, EARLY, FAMILY, KNEE, SERVED, TODAY, _ctx, _params, _prof  # noqa: E402
from test_returns import TEAM, USAGE, FakeCtx, _inj, _season  # noqa: E402


def _ret(live=CONC, injuries=(), now=EARLY, params=None, week=6):
    if week == 6:
        return R.Returns(_ctx(injuries, now), params or _params(), live)
    # Going into a later week with the coming game not played yet (next week's values: Week 6 is
    # unplayed, so his next game is Week 6, not the week asked for).
    usage = {k: {w: v for w, v in u.items() if w < 6} for k, u in USAGE.items()}
    d = _season(usage, list(injuries), weeks=range(1, 18))
    d.team = {k: v for k, v in d.team.items() if k[1] < 6}
    ctx = FakeCtx(d, week, list(injuries))
    ctx.inp.now = now
    return R.Returns(ctx, params or _params(), live)


def _game0(pos="RB"):
    return R.served_curve(R.ReturnModel(_params()), {"status": R.HURT, "missed": 0, "ir_served": 0,
                                                       "pos": pos, "body": "concussion"})[0]


class TestThisWeekHurt(unittest.TestCase):
    """returns.Returns.this_week_hurt: the family's game 0 when his next game is this week's."""

    def test_in_the_state_his_chance_is_the_familys_game_0(self):
        ret = _ret()
        p = ret.this_week_hurt("A", TEAM, "RB", "Out", "Concussion")
        st = ret.state("A", TEAM)
        self.assertEqual(st["status"], R.HURT)
        self.assertEqual(p, R.served_curve(ret.model, st)[0])       # the curve his later weeks use
        self.assertEqual(p, _game0("RB"))
        self.assertGreater(p, 0.1)
        # A left-over Doubtful reads the same.
        dbt = _ret({"A": {"status": "Doubtful", "body": "Concussion"}})
        self.assertEqual(dbt.this_week_hurt("A", TEAM, "RB", "Doubtful", "Concussion"), p)

    def test_any_injury_the_table_serves(self):
        """A knee, or an injury Sleeper doesn't name: the family's game 0 for his own cell, though
        his later weeks keep today's curve (the first game of the curve his card uses)."""
        for live in (KNEE, {"A": {"status": "Out", "body": None}}, {"A": {"status": "Doubtful", "body": "Hamstring"}}):
            ret = _ret(live)
            st = ret.state("A", TEAM)
            self.assertEqual((st["status"], st["hurt_served"]), (R.HURT, {"week": True, "later": False}), live)
            p = ret.this_week_hurt("A", TEAM, "RB", live["A"]["status"], live["A"]["body"])
            self.assertEqual(p, ret.model.curve(st)[0], live)
            self.assertEqual(p, FAMILY[0], live)
            self.assertEqual(p, R.served_curve(ret.model, st)[0], live)
            self.assertEqual(R.served_curve(ret.model, st)[1:4], [max(p, x) for x in TODAY[1:4]], live)

    def test_the_hand_over_when_the_report_rules(self):
        """Listed, cleared (his team's final report is out), or the day before the game: None, so the
        matrix's chance from the report stands (today's rules)."""
        self.assertIsNone(_ret(injuries=[_inj("A", 6, "Out", "Concussion")]).this_week_hurt("A", TEAM, "RB", "Out"))
        self.assertIsNone(_ret(injuries=[_inj("A", 6, "Questionable", "Concussion")]).this_week_hurt("A", TEAM, "RB"))
        self.assertIsNone(_ret(injuries=[_inj("X", 6, "Questionable", "Knee")]).this_week_hurt("A", TEAM, "RB"))
        late = datetime(2026, 9, 12, 18, 0, tzinfo=timezone.utc)
        self.assertIsNone(_ret(now=late).this_week_hurt("A", TEAM, "RB", "Out", "Concussion"))

    def test_only_what_the_table_serves_and_a_ruled_out_status(self):
        foot = {"A": {"status": "Out", "body": "Foot"}}                      # the table says no to this group
        self.assertIsNone(_ret(foot).this_week_hurt("A", TEAM, "RB", "Out", "Foot"))
        # Served for his later weeks but not for this week (as a file with no table serves a
        # concussion): no this-week chance, the matrix's number stands.
        later_only = _params(served={**SERVED, "week": {"other": False, "body": {}, "pos": {}}})
        self.assertEqual(_ret(params=later_only).state("A", TEAM)["hurt_served"], {"week": False, "later": True})
        self.assertIsNone(_ret(params=later_only).this_week_hurt("A", TEAM, "RB", "Out", "Concussion"))
        self.assertIsNone(_ret(params=_params(served=None)).this_week_hurt("A", TEAM, "RB", "Out", "Concussion"))
        self.assertIsNone(_ret(KNEE, params=_params(served=None)).this_week_hurt("A", TEAM, "RB", "Out", "Knee"))
        # His position must be served too.
        no_rb = _params(served={**SERVED, "week": {**SERVED["week"], "pos": {"WR": {"served": True}, "RB": {"served": False}}}})
        self.assertIsNone(_ret(KNEE, params=no_rb).this_week_hurt("A", TEAM, "RB", "Out", "Knee"))
        self.assertIsNone(_ret({"A": {"status": "Questionable", "body": "Concussion"}}).this_week_hurt("A", TEAM, "RB"))
        self.assertIsNone(_ret({"A": {"status": "IR", "body": "Concussion"}}).this_week_hurt("A", TEAM, "RB"))
        self.assertIsNone(_ret({}).this_week_hurt("A", TEAM, "RB"))                      # a replay: no Sleeper
        self.assertIsNone(_ret(params=_params(hurt=False)).this_week_hurt("A", TEAM, "RB"))   # no family fitted

    def test_never_for_a_game_that_is_not_his_next(self):
        """Next week's rows (built while this week's game is unplayed): his next game is this week's,
        so next week's chance is not game 0 (the curve prices it on his card)."""
        ret = _ret(week=7)
        st = ret.state("A", TEAM)
        self.assertEqual((st["status"], st["start"], st["last_played"]), (R.HURT, 7, 5))
        self.assertIsNone(ret.this_week_hurt("A", TEAM, "RB", "Out", "Concussion"))
        self.assertIsNone(ret.this_week_hurt("A", TEAM, "QB", "Out", "Concussion"))

    def test_after_he_played_this_weeks_game(self):
        """He played this week's game (Returns.played_now): the state is about next week's game."""
        ret = _ret()
        ret.played_now.add(("A", TEAM))
        self.assertIsNone(ret.this_week_hurt("A", TEAM, "RB", "Out", "Concussion"))

    def test_a_qb_reads_the_same_family_by_status(self):
        """No state for a QB (waivers' fallback, hurt_curve): his position's cell, by status and body."""
        ret = _ret({})
        p = ret.this_week_hurt("A", TEAM, "QB", "Out", "Concussion")
        self.assertEqual(p, ret.hurt_curve("A", TEAM, "QB", "Concussion")[0])
        self.assertEqual(ret.this_week_hurt("A", TEAM, "QB", "Out", "Knee"), FAMILY[0])      # any served injury
        self.assertEqual(ret.this_week_hurt("A", TEAM, "QB", "Doubtful", "Knee"),
                         ret.hurt_curve("A", TEAM, "QB", "Knee", status="Doubtful")[0])
        self.assertIsNone(ret.this_week_hurt("A", TEAM, "QB", "Out", "Foot"))                # the table says no
        self.assertIsNone(ret.this_week_hurt("A", TEAM, "K", "Out", "Knee"))                 # not fitted on kickers
        self.assertIsNone(ret.this_week_hurt("A", TEAM, "K", "Out", "Concussion"))           # (later weeks only)
        self.assertIsNone(ret.this_week_hurt("A", TEAM, "QB", "Questionable", "Concussion"))
        self.assertIsNone(ret.this_week_hurt("A", TEAM, "QB", "Out (Coach's Decision)", "Coach's Decision"))
        self.assertIsNone(_ret({}, injuries=[_inj("X", 6, "Questionable")]).this_week_hurt("A", TEAM, "QB", "Out", "Concussion"))


class TestMatrixHook(unittest.TestCase):
    """matrix.hurt_this_week: the one place this week's chance changes, live only."""

    def rows(self, status="Out", pos="RB"):
        return [{"gsis": "A", "team": TEAM, "pos": pos, "sleeper_id": "s1", "status": status, "p_play": 0.0},
                {"gsis": "X", "team": TEAM, "pos": "RB", "sleeper_id": "s2", "status": None, "p_play": 1.0}]

    def players(self, body="Concussion", status="Out", pos="RB"):
        return {"s1": {"player_id": "s1", "gsis_id": "A", "full_name": "A", "position": pos, "team": TEAM,
                       "injury_status": status, "injury_body_part": body},
                "s2": {"player_id": "s2", "gsis_id": "X", "full_name": "X", "position": "RB", "team": TEAM}}

    def hook(self, rows, players, qb_field=None, injuries=(), params=None):
        with mock.patch.object(R, "load_params", return_value=params or _params()):
            return M.hurt_this_week(_ctx(injuries), rows, players, qb_field)

    def test_the_row_takes_the_familys_chance_and_keeps_its_status(self):
        rows = self.rows()
        self.assertEqual(self.hook(rows, self.players()), 1)
        self.assertEqual(rows[0]["p_play"], round(_game0("RB"), 3))
        self.assertEqual(rows[0]["p_basis"], "hurt")
        self.assertEqual(rows[0]["status"], "Out")                # the lineup still never starts him
        self.assertEqual(rows[1], self.rows()[1])                 # nobody else moves

    def test_any_injury_and_position_the_table_serves(self):
        """Not a concussion rule: a knee, a hamstring, an unnamed injury; a back, a receiver, a tight
        end, a QB; Out or Doubtful. Only the chance and its source move."""
        for body in ("Knee", "Hamstring", None):
            for pos in ("RB", "WR", "TE", "QB"):
                for status in ("Out", "Doubtful"):
                    rows = self.rows(status, pos)
                    before = dict(rows[0])
                    self.assertEqual(self.hook(rows, self.players(body, status, pos)), 1, (body, pos, status))
                    want = R.ReturnModel(_params()).curve({"status": R.HURT, "missed": 0, "ir_served": 0, "pos": pos,
                                                           "body": R.body_group(body)})[0]
                    self.assertEqual(rows[0], {**before, "p_play": round(want, 3), "p_basis": "hurt"}, (body, pos, status))

    def test_nothing_moves_outside_the_state(self):
        for players, injuries in ((self.players("Foot"), ()),                        # the table says no
                                  (self.players("Coach's Decision"), ()),            # not an injury
                                  (self.players(), [_inj("A", 6, "Out", "Concussion")]),      # the report has ruled
                                  (self.players("Knee"), [_inj("X", 6, "Questionable", "Knee")])):   # ... and cleared him
            rows = self.rows()
            self.assertEqual(self.hook(rows, players, injuries=injuries), 0, players["s1"]["injury_body_part"])
            self.assertEqual(rows, self.rows())
        for params in (_params(served=None), _params(hurt=False)):                   # no table, no family: as before
            for body in ("Concussion", "Knee"):
                rows = self.rows()
                self.assertEqual(self.hook(rows, self.players(body), params=params), 0)
                self.assertEqual(rows, self.rows())
        rows = [{**self.rows()[0], "pos": "K"}]                                      # a kicker: no row in the table
        self.assertEqual(self.hook(rows, self.players("Knee", pos="K")), 0)
        rows = self.rows("Questionable")
        self.assertEqual(self.hook(rows, self.players(status="Questionable")), 0)
        self.assertEqual(rows, self.rows("Questionable"))
        # The row's own status decides (the one the lineup reads): a row that is not Out or Doubtful
        # never moves, whatever a status handed in beside it says.
        for pos in ("RB", "QB"):
            rows = self.rows("Questionable", pos)
            self.assertEqual(self.hook(rows, self.players(status="Out", pos=pos)), 0, pos)
            self.assertEqual(rows, self.rows("Questionable", pos))
        with mock.patch.object(R, "load_params", return_value=None):       # no parameters: as before
            rows = self.rows()
            self.assertEqual(M.hurt_this_week(_ctx(), rows, self.players()), 0)
            self.assertEqual(rows, self.rows())

    def test_a_qb_keeps_his_starter_certainty_as_a_cap(self):
        game0 = _game0("QB")
        rows = self.rows(pos="QB")
        self.hook(rows, self.players(pos="QB"), {"A": 0.2})
        self.assertEqual(rows[0]["p_play"], round(min(game0, 0.2), 3))
        rows = self.rows(pos="QB")
        self.hook(rows, self.players(pos="QB"), {"A": None})
        self.assertEqual(rows[0]["p_play"], round(game0, 3))

    def test_live_only_and_after_own_models_inputs(self):
        """History, replays and the training rows (live=False, or no Sleeper statuses) never reach the
        hook, so no learned table moves (on the cached data: 2024-26 finished weeks byte-identical,
        reports/returns.md). It runs after own_model.add_fields, so teammates' inputs read rule 3's
        reading, not the new chance."""
        src = inspect.getsource(M.week_rows)
        self.assertEqual(src.count("hurt_this_week("), 1)
        i = src.index("hurt_this_week(")
        self.assertIn("if live and sleeper_players:", src[src.rindex("\n    if ", 0, i):i])
        self.assertLess(src.index("own_model.add_fields(rows"), i)
        self.assertLess(src.index("d.out_now = rows_out_now("), i)

    def test_live_values_carry_the_source_of_the_chance(self):
        """matrix.live: value = healthy x the hooked chance, and p_basis rides along (waivers reads it)."""
        row = {"sleeper_id": "s1", "pos": "RB", "p_play": 0.48, "p_basis": "hurt", "status": "Out", "vol": 10.0}
        plain = {**row, "sleeper_id": "s2", "p_play": 0.0, "p_basis": None}

        class Models:
            fitted = {}

            def predict(self, r, design):
                return 10.0, [], 0.0

            def importance(self, choice):
                return {}
        with mock.patch.object(M, "load_selection", return_value=({}, {})), \
                mock.patch.object(M, "_live_models", return_value=(Models(), None, {})), \
                mock.patch.object(M, "week_rows", return_value=[dict(row), dict(plain)]):
            vals, _ = M.live(None, 2026, 6, {})
        self.assertEqual((vals["s1"]["p_play"], vals["s1"]["value"], vals["s1"]["p_basis"]), (0.48, 4.8, "hurt"))
        self.assertNotIn("p_basis", vals["s2"])


class TestOneChancePerGame(unittest.TestCase):
    """waivers.returns_adjust: when the matrix hook priced this week (p_basis "hurt"), his card's
    chance for this week, the number and the words are that one chance."""

    ros = {"value": 15.0, "weekly": {w: 15.0 for w in range(6, 18)}}

    def test_hooked_this_week_reads_the_familys_chance_in_words(self):
        p = round(_game0("RB"), 3)
        new, note = waivers.returns_adjust(_ret(), _prof(), self.ros, 1.0, "A", 6, this_week=15.0 * p,
                                           p_now=p, p_basis="hurt")
        self.assertEqual(new["p_back"][6], round(p, 2))
        self.assertEqual(new["hurt"]["curve"][0], round(p, 2))
        self.assertNotIn("now", new["hurt"])
        self.assertEqual(new["weekly"][6], round(15.0 * p, 2))
        self.assertIn(f"{R.about(p)} play Week 6", note)
        self.assertNotIn("counts him as", note)
        # Coming weeks' first column says the same chance.
        card = {"ros": {"p_back": new["p_back"], "absence_rule": {"hurt": new["hurt"]}}, "injury": {"status": "Out"}}
        self.assertEqual(C._unavailable(card, 6, 6, False),
                         f"Hurt in Week 5's game (concussion): {C.odds_words(p)} play Week 6")

    def test_not_hooked_keeps_the_status_reading(self):
        """No hook behind this week's number (a pregame value, no matrix row): the words give no
        chance the number doesn't use, as before."""
        new, note = waivers.returns_adjust(_ret(), _prof(), self.ros, 1.0, "A", 6, this_week=0.0, p_now=0.0)
        self.assertEqual((new["p_back"][6], new["hurt"]["now"]), (0.0, "Out"))
        self.assertIn("Week 6 counts him as Out", note)


class TestFallbackWiring(unittest.TestCase):
    """waivers.priced_ros for a player with no state of his own (a QB): what it hands the one curve
    function (returns.Returns.hurt_curve), and what this week counts when our model has no number."""

    RAW = {"value": 10.0, "playoff_avg": 10.0, "byes": [], "weekly": {12: 10.0, 13: 10.0, 14: 10.0, 15: 10.0}}
    SP = {"position": "QB", "team": "AAA", "full_name": "Signal Caller", "gsis_id": "Q"}

    def priced(self, this, status="Out", curve=(0.4, 0.4, 0.5, 0.7)):
        ctx = mock.Mock()
        ctx.live_values.return_value = (this, None, None)
        ctx.cur.gsis_for.return_value = "Q"
        ctx.ros = lambda weekly: {"value": 1.0, "playoff_avg": 1.0, "byes": []}
        ret = mock.Mock(played_now=set())
        ret.hurt_curve.return_value = list(curve)
        ret.hurt_served.return_value = {"week": True, "later": False}
        ret.games.return_value = [{"week": 11}]
        with mock.patch.object(waivers.Ctx, "ros", lambda self, weekly: {"value": 1.0, "playoff_avg": 1.0, "byes": []}):
            out = waivers.priced_ros(ctx, ret, "q", self.SP, self.RAW, 12, status, "Knee")
        return out, ret

    def test_the_status_and_the_hooked_chance_reach_the_curve(self):
        hooked = {"healthy": 20.0, "mean": 20.0, "p_play": 0.2, "p_basis": "hurt", "value": 4.0, "base": 20.0}
        out, ret = self.priced(hooked, "Doubtful", curve=(0.2, 0.39, 0.62, 0.76))
        ret.hurt_curve.assert_called_once_with("Q", "AAA", "QB", "Knee", False, "Doubtful", 0.2)
        self.assertEqual((out["weekly"][12], out["p_back"][12]), (4.0, 0.2))        # our mean x the hooked chance
        self.assertIn("about 1 in 5 play Week 12. Later weeks are counted cautiously", out["absence_rule"]["note"])
        # Not hooked (the matrix left his chance alone): no chance handed on, and the status wording.
        plain = {**hooked, "p_play": 0.0, "value": 0.0, "p_basis": None}
        out, ret = self.priced(plain)
        ret.hurt_curve.assert_called_once_with("Q", "AAA", "QB", "Knee", False, "Out", None)
        self.assertEqual((out["weekly"][12], out["p_back"][12]), (0.0, 0.0))
        self.assertIn("Week 12 counts him as Out", out["absence_rule"]["note"])

    def test_no_number_from_our_model_is_not_a_hooked_chance(self):
        """No matrix value for him: the hook never saw him, so this week is today's reading (0 for
        an Out), not the curve's game 0. One place only turns the family's game 0 into this week."""
        out, ret = self.priced(None)
        self.assertEqual((out["weekly"][12], out["p_back"][12]), (0.0, 0.0))
        self.assertEqual(out["absence_rule"]["hurt"]["now"], "Out")
        self.assertIn("Week 12 counts him as Out until that report rules on him", out["absence_rule"]["note"])
        self.assertEqual(out["weekly"][13], 4.0)                                   # later weeks: the curve
        self.assertEqual(waivers.unhooked_week(self.RAW, "Out", 12), 0.0)
        self.assertIsNone(waivers.unhooked_week({"weekly": {12: None}}, "Out", 12))   # a bye: no game
        self.assertEqual(waivers.unhooked_week(self.RAW, None, 12), 10.0)          # not ruled out: in full


class TestOnTheBoard(unittest.TestCase):
    """The fixture league (Week 12), with our model's values as the hook leaves them: the hurt WR
    ("1", returns.py's own state) and the kicker ("10", waivers' fallback by status, the path a QB
    takes; the fixture QB is not in the spot this week) at the family's game 0, p_basis "hurt".
    Card, drop, trades, Coming weeks and the lineup read the one number; the lineup never starts
    him. (The production hook leaves kickers alone: their chance never reads a status.)"""

    @classmethod
    def setUpClass(cls):
        import test_cards_absence as TCA
        import test_offline as TO
        cls.TCA = TCA
        model = R.ReturnModel(R.load_params())
        # The WR at his family's game 0; the kicker at a capped chance (as a QB's starter certainty
        # caps it), so the words must read this week's number, not the curve's.
        hurt = {"status": R.HURT, "missed": 0, "ir_served": 0}
        cls.model = model
        # A concussion and a knee (the real table: every injury this week, concussions later too).
        cls.p = {"1": round(model.curve({**hurt, "pos": "WR", "body": "concussion"})[0], 3),
                 "4": round(model.curve({**hurt, "pos": "TE", "body": "knee"})[0], 3), "10": 0.2}
        wk = TCA.WK

        def values(pid, pos, w):
            if pid in cls.p and w == wk:
                healthy = 30.0 if pid in ("1", "4") else 8.0       # 30 x chance beats every other player's 8.0
                return {**TO.OneRestOfSeasonPath.value(healthy), "p_play": cls.p[pid],
                        "value": round(healthy * cls.p[pid], 2), "p_basis": "hurt"}
            if pid == "11":
                return TO.OneRestOfSeasonPath.value(17.0)
            return TO.OneRestOfSeasonPath.value(8.0)

        statuses = {"1": ("Out", "Concussion"), "4": ("Out", "Knee"), "10": ("Out", "Concussion")}

        def prep(inp):
            for pid, (st, body) in statuses.items():
                inp.sleeper_players[pid].update(injury_status=st, injury_body_part=body)
        helper = TO.OneRestOfSeasonPath("test_ros_live_covers_every_position_rostered_or_free")
        with mock.patch("model.qb_out_starter", side_effect=lambda *a: False):
            cls.b, cls.ctx, cls.by = helper.build(values, week=wk, prep=prep, with_waivers=True)

    def test_card_chance_number_range_and_words_are_one(self):
        wk = self.TCA.WK
        for pid, body in (("1", "concussion"), ("4", "knee"), ("10", "concussion")):
            card = self.by[pid]
            ros, p = card["ros"], self.p[pid]
            hurt = ros["absence_rule"]["hurt"]
            self.assertEqual(card["p_play"], p, pid)
            self.assertEqual(ros["p_back"][wk], round(p, 2), pid)
            self.assertEqual(hurt["games"][0], wk, pid)
            self.assertEqual(hurt["curve"][0], round(p, 2), pid)
            self.assertNotIn("now", hurt, pid)
            self.assertIn(f"{R.about(p)} play Week {wk}", ros["absence_rule"]["note"], pid)
            self.assertNotIn("counts him as", ros["absence_rule"]["note"], pid)
            self.assertGreater(card["exp_pts"], 0, pid)
            self.assertEqual(C._unavailable(card, wk, wk, False),
                             f"Hurt in Week {hurt['week']}'s game ({body}): {C.odds_words(p)} play Week {wk}")

    def test_a_knee_reads_this_week_from_the_family_and_later_weeks_from_todays_curve(self):
        """The tight end with a knee on the same board: this week's chance, number and words are the
        family's; his later weeks are today's Out curve, never under this week's chance (so the
        chance of being back never falls), and the words say which is which."""
        wk = self.TCA.WK
        card, p = self.by["4"], self.p["4"]
        ros = card["ros"]
        state = {"status": "Out", "missed": 0, "ir_served": 0, "pos": "TE", "body": "knee"}
        today = self.model.curve(state)
        self.assertGreater(p, today[1])                              # the join matters on the real curves
        back = [ros["p_back"][w] for w in sorted(ros["p_back"])]
        self.assertEqual(back, sorted(back))
        self.assertEqual(back[0], round(p, 2))
        games = [w for w in sorted(ros["weekly"]) if w > wk and ros["weekly"][w] is not None]
        for j, w in enumerate(games, 1):
            self.assertEqual(ros["p_back"][w], round(max(p, today[j]), 2), w)
        self.assertGreater(ros["p_back"][games[-1]], round(p, 2))    # and today's curve takes over
        self.assertTrue(ros["absence_rule"]["hurt"]["cautious"])
        self.assertNotIn("cautious", self.by["1"]["ros"]["absence_rule"]["hurt"])      # a concussion: the family
        self.assertIn(f"(knee), not yet on the week's injury report: {R.about(p)} play Week {wk}. Later weeks are "
                      f"counted cautiously until that report rules ({R.in_words(max(p, today[1]))} back by Week {games[0]})",
                      ros["absence_rule"]["note"])
        self.assertEqual(card["suggested"], "bench")                 # 30 x about 1 in 2, and still not started
        # Future lineups and Coming weeks read the same chance for the week after.
        nxt = C.week_absence(card, games[0])
        if ros["p_back"][games[0]] < C.P_BACK_AVAILABLE:
            self.assertEqual(nxt, f"Hurt in Week {ros['absence_rule']['hurt']['week']}'s game (knee): "
                                  f"{C.odds_words(ros['p_back'][games[0]])} "
                                  f"are back by Week {games[0]}")
        else:
            self.assertIsNone(nxt)

    def test_the_range_follows_the_chance(self):
        """sim.player_range reads the row's chance: a hurt player's range is no longer 0-0-0."""
        import sim
        params = sim.load_params()
        if not (params or {}).get("marginals"):
            self.skipTest("no fitted ranges")
        none = sim.player_range("TE", 9.1, 0.0, params)
        some = sim.player_range("TE", 9.1, 0.496, params)
        self.assertEqual(none["p90"], 0.0)
        self.assertGreater(some["p90"], 0.0)

    def test_drop_and_trades_read_the_card(self):
        import trades
        wk = self.TCA.WK
        card = self.by["1"]
        drop = waivers.as_drop(self.ctx, card, wk)
        self.assertEqual(drop["ros"]["weekly"][wk], card["ros"]["weekly"][wk])
        ret = waivers.shared_returns(self.ctx, self.ctx.inp)
        with mock.patch("qb_proj.projector_for", return_value=__import__("test_offline").OneRestOfSeasonPath.Proj()):
            tw = trades.ros_weekly(self.ctx, self.ctx.inp, "1", self.ctx.inp.sleeper_players["1"], ret)
        self.assertAlmostEqual(tw[wk], card["ros"]["weekly"][wk], delta=0.011)

    def test_the_lineup_never_starts_him(self):
        """Value x chance (30 x about 1 in 2) is above every other WR's 8, but his status is Out:
        model._available keeps him out of the lineup, the auto-subs and the late swaps."""
        card = self.by["1"]
        self.assertGreater(card["exp_pts"], 8.0)
        self.assertEqual(card["suggested"], "bench")
        self.assertEqual(self.by["10"]["suggested"], "bench")
        for s in self.b.get("late_swaps") or []:
            self.assertNotIn("Alpha", str(s))


if __name__ == "__main__":
    unittest.main()
