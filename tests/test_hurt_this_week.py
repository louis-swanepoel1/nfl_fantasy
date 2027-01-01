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
no week shows two chances for the same game.

The lineup reads him as a player in doubt (model.hurt_pending, one rule for any chance and any
position; review, 2 Dec 2026: the line said "is out" beside a card with a chance, and benched him
for an empty slot): ranked on his expected points like anyone else, an auto-sub or a late swap
behind him (rule 5), never somebody's sound sub or backup, and the change line gives his chance.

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
import model  # noqa: E402
import suggestions as SG  # noqa: E402
import returns as R  # noqa: E402
import waivers  # noqa: E402
from test_hurt_last_game import CONC, EARLY, FAMILY, KNEE, SERVED, TODAY, _ctx, _params, _prof  # noqa: E402
from test_returns import TEAM, USAGE, FakeCtx, _inj, _season  # noqa: E402
from test_sub_slot_value import LATE, OFF, ON, SLOTS, SUN, THU, owner_today, pl  # noqa: E402


sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/assets_skip.py
from assets_skip import needs_assets  # noqa: E402  (private assets: skip with the reason when absent)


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
        self.assertEqual(rows[0]["p_play"], round(_game0("RB"), 4))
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
                    self.assertEqual(rows[0], {**before, "p_play": round(want, 4), "p_basis": "hurt"}, (body, pos, status))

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
        """Without the QB context (no U) nobody is known to be a starter: the cap, as before."""
        game0 = _game0("QB")
        rows = self.rows(pos="QB")
        self.hook(rows, self.players(pos="QB"), {"A": 0.2})
        self.assertEqual(rows[0]["p_play"], round(min(game0, 0.2), 4))
        rows = self.rows(pos="QB")
        self.hook(rows, self.players(pos="QB"), {"A": None})
        self.assertEqual(rows[0]["p_play"], round(game0, 4))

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


class TestQBInTheState(unittest.TestCase):
    """The chance multiplies his value if he plays, so that value must be the one he plays at
    (review, 2 Dec 2026: a starting QB's card read "22% chance he plays: 1.3 healthy", a backup's
    level, because qb_context skips a ruled-out QB; and the same game had 38% as next week's game).
    One rule for any QB in the state, on synthetic players: his team's starter when healthy
    (qb_context.out_starter, the test his later weeks use) is priced as the starter at the family's
    chance; a backup keeps his backup row and his cap; nobody else moves."""
    FULL = 18.4

    def rows(self, pos="QB", **kw):
        me = {"season": 2026, "week": 6, "gsis": "A", "team": TEAM, "pos": pos, "sleeper_id": "s1", "status": "Out",
              "p_play": 0.0, "recent": 17.5}
        if pos == "QB":
            me.update(qb_own=1.3, qb_start=0.0)
        return [{**me, **kw},
                {"season": 2026, "week": 6, "gsis": "B", "team": TEAM, "pos": "QB", "sleeper_id": "s3", "status": None,
                 "p_play": 0.97, "recent": 9.0, "qb_own": 12.0, "qb_start": 1.0}]       # the fill-in: expected starter

    @staticmethod
    def players(pos="QB", body="Knee", status="Out"):
        return {"s1": {"player_id": "s1", "gsis_id": "A", "full_name": "A", "position": pos, "team": TEAM,
                       "injury_status": status, "injury_body_part": body},
                "s3": {"player_id": "s3", "gsis_id": "B", "full_name": "B", "position": "QB", "team": TEAM}}

    @staticmethod
    def context(first="A", status="Out", history=()):
        """A QB context whose chart reads `first`, then the other man; `first` is skipped while he is
        ruled out (the real rule's shape: source "injury report" for whoever starts in his place)."""
        from types import SimpleNamespace
        import status as AV
        st = {(2026, 6, "A"): status} if status else {}
        other = "B" if first == "A" else "A"

        def starter(team, s, w):
            return (first, "depth chart") if not AV.expected_out(st.get((s, w, first))) else (other, "injury report")
        return SimpleNamespace(status=st, _expected_starter=starter, expected_starter=starter,
                               team_history=lambda team, s, w, n: list(history))

    def hook(self, rows, qc=None, full=FULL, qb_field=None, players=None, U=object()):
        import qb_context
        import qb_proj
        value = (lambda *a, **k: {"pts": full}) if full is not None else (lambda *a, **k: None)
        with mock.patch.object(R, "load_params", return_value=_params()), \
                mock.patch.object(qb_context, "context_for", return_value=qc or self.context()), \
                mock.patch.object(qb_proj, "qb_value", side_effect=value) as qv:
            n = M.hurt_this_week(_ctx(), rows, players or self.players(), qb_field, U)
        self.as_starter = [c.kwargs.get("as_starter") for c in qv.call_args_list]
        return n

    @staticmethod
    def own(row):
        """Our own model's value if he plays, on a model with no inputs (the intercept), so only
        the starter rule shows: a backup row is replaced by his backup share (factor qb_backup)."""
        import own_model
        v, contrib = own_model.predict({"pos": "QB", "names": [], "beta": [16.0], "mu": [], "sd": [], "offsets": None}, row)
        return v, [c["factor"] for c in contrib]

    def test_a_starter_is_priced_as_the_starter_at_the_familys_chance(self):
        qc, rows = self.context(), self.rows()
        self.assertEqual(self.own(rows[0]), (1.3, ["qb_backup"]))               # before: a backup's level
        self.assertEqual(self.hook(rows, qc, qb_field={"A": 0.2}), 1)
        game0 = R.ReturnModel(_params()).curve({"status": R.HURT, "missed": 0, "ir_served": 0, "pos": "QB", "body": "knee"})[0]
        self.assertEqual(rows[0]["p_play"], round(game0, 4))                    # not capped at a backup's 0.2
        self.assertEqual((rows[0]["qb_start"], rows[0]["qb_own"], rows[0]["p_basis"]), (1.0, self.FULL, "hurt"))
        self.assertEqual(self.as_starter, [True])                               # the anchor qb_ros uses
        self.assertEqual(self.own(rows[0]), (16.0, []))                         # the model's value, no backup share
        self.assertEqual(rows[0]["status"], "Out")
        self.assertEqual(rows[1], self.rows()[1])                               # the fill-in's row is untouched
        self.assertEqual(qc.status, {(2026, 6, "A"): "Out"})                    # ... and he is still the expected starter
        self.assertEqual(qc.expected_starter(TEAM, 2026, 6)[0], "B")

    def test_one_game_one_chance_across_builds(self):
        """As next week's game his card read the fallback's game 0 (waivers.hurt_fallback ->
        Returns.hurt_curve); once the week starts the hook must say the same, to the 2 decimals served."""
        for status in ("Out", "Doubtful"):
            rows = self.rows(status=status)
            self.hook(rows, self.context(status=status), qb_field={"A": 0.05}, players=self.players(status=status))
            before = _ret(KNEE).hurt_curve("A", TEAM, "QB", "Knee", status=status)[0]
            self.assertEqual(waivers.this_week_chance(rows[0]["p_play"], 5.0, None), round(before, 2), status)

    def test_a_backup_keeps_his_backup_row_and_his_cap(self):
        """The man ahead of him starts when both are healthy: his value if he plays is a backup's,
        and his chance is capped by his chance of taking a snap."""
        game0 = _game0("QB")
        for qc in (self.context(first="B"),                                      # behind a healthy starter
                   self.context(first="B", history=[(2026, 5)])):               # ... who also started the last game
            rows = self.rows()
            self.assertEqual(self.hook(rows, qc, qb_field={"A": 0.2}, players=self.players(body="Concussion")), 1)
            self.assertEqual(rows[0], {**self.rows()[0], "p_play": round(min(game0, 0.2), 4), "p_basis": "hurt"})
            self.assertEqual(self.own(rows[0]), (1.3, ["qb_backup"]))
            self.assertEqual(self.as_starter, [])

    def test_a_starter_with_no_level_is_held_out(self):
        """No component projection: his last-4 average (qb_factors' own fallback). Neither: he stays
        Out this week, as before the hook, rather than a chance times a backup's level."""
        rows = self.rows()
        self.assertEqual(self.hook(rows, full=None), 1)
        self.assertEqual((rows[0]["qb_start"], rows[0]["qb_own"]), (1.0, 17.5))
        rows = self.rows(recent=None)
        self.assertEqual(self.hook(rows, full=None), 0)
        self.assertEqual(rows, self.rows(recent=None))

    def test_without_the_qb_context_he_is_read_as_a_backup(self):
        import qb_context
        for kw in ({"U": None}, {}):
            rows = self.rows()
            with mock.patch.object(R, "load_params", return_value=_params()), \
                    mock.patch.object(qb_context, "context_for", side_effect=FileNotFoundError("no depth charts")):
                self.assertEqual(M.hurt_this_week(_ctx(), rows, self.players(), {"A": 0.2}, **kw), 1)
            self.assertEqual(rows[0], {**self.rows()[0], "p_play": 0.2, "p_basis": "hurt"})

    def test_only_a_qb_row_is_rewritten(self):
        """A tight end (any other position) in the state: only his chance and its source move, even
        if the QB context were to name him; and a QB who is not Out or Doubtful never moves."""
        for pos in ("TE", "RB", "WR"):
            rows = self.rows(pos=pos)
            self.assertEqual(self.hook(rows, players=self.players(pos=pos)), 1, pos)
            want = R.ReturnModel(_params()).curve({"status": R.HURT, "missed": 0, "ir_served": 0, "pos": pos, "body": "knee"})[0]
            self.assertEqual(rows[0], {**self.rows(pos=pos)[0], "p_play": round(want, 4), "p_basis": "hurt"}, pos)
            self.assertNotIn("qb_start", rows[0])
            self.assertEqual(self.as_starter, [])
        rows = self.rows(status="Questionable")
        self.assertEqual(self.hook(rows, self.context(status="Questionable"), players=self.players(status="Questionable")), 0)
        self.assertEqual(rows, self.rows(status="Questionable"))

    def test_the_starter_test_is_the_one_his_later_weeks_use(self):
        """model.qb_out_starter (qb_ros's anchor) and the hook ask qb_context.out_starter: a starter
        this week is a starter in later weeks, a backup in both."""
        import qb_context
        self.assertIn("QC.out_starter(", inspect.getsource(model.qb_out_starter))
        self.assertIn("qb_context.out_starter(", inspect.getsource(M._hurt_qb_starter))
        for qc, want in ((self.context(), True), (self.context(first="B"), False), (self.context(status=None), False),
                         (self.context(first="B", history=[(2026, 5)]), False)):
            with mock.patch.object(qb_context, "context_for", return_value=qc):
                self.assertIs(model.qb_out_starter(object(), 2026, 6, "A", TEAM), want)
                self.assertIs(M._hurt_qb_starter(object(), self.rows()[0])[0], want)
            self.assertIs(qb_context.out_starter(qc, 2026, 6, "A", TEAM), want)

    def test_this_weeks_chance_never_rounds_above_the_next_games(self):
        """Review, 2 Dec 2026: 0.3849 was stored as 0.385 and served as 39% this week beside 38%
        by the next game. The hook keeps the curve's 4 decimals, the precision week_only_curve
        joins at, so to 2 decimals this week is never above any later game."""
        for p in (0.3849, 0.2449, 0.4549, 0.1149, 0.5, 0.21949):
            for pos in ("QB", "TE"):
                rows = self.rows(pos=pos)
                with mock.patch.object(R.Returns, "this_week_hurt", return_value=p):
                    self.hook(rows, players=self.players(pos=pos))
                now = waivers.this_week_chance(rows[0]["p_play"], 5.0, None)
                later = [round(x, 2) for x in R.week_only_curve(p, TODAY)[1:]]
                self.assertEqual(now, round(p, 2), (p, pos))
                self.assertLessEqual(now, min(later), (p, pos))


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
        self.assertIn(R.to_play(round(p, 2), 6), note)
        self.assertNotIn("counts as", note)
        # Coming weeks' first column says the same chance.
        card = {"ros": {"p_back": new["p_back"], "absence_rule": {"hurt": new["hurt"]}}, "injury": {"status": "Out"}}
        self.assertEqual(C._unavailable(card, 6, 6, False),
                         f"Hurt in Week 5 (concussion): {R.to_play(round(p, 2), 6)}")

    def test_not_hooked_keeps_the_status_reading(self):
        """No hook behind this week's number (a pregame value, no matrix row): the words give no
        chance the number doesn't use, as before."""
        new, note = waivers.returns_adjust(_ret(), _prof(), self.ros, 1.0, "A", 6, this_week=0.0, p_now=0.0)
        self.assertEqual((new["p_back"][6], new["hurt"]["now"]), (0.0, "Out"))
        self.assertIn("counts as Out in Week 6", note)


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
        ret.hurt_curve.assert_called_once_with("Q", "AAA", "QB", "Knee", False, "Doubtful", 0.2, None)
        self.assertEqual((out["weekly"][12], out["p_back"][12]), (4.0, 0.2))        # our mean x the hooked chance
        self.assertIn("20% to play Week 12. 39% back by Week 13.", out["absence_rule"]["note"])
        # Not hooked (the matrix left his chance alone): no chance handed on, and the status wording.
        plain = {**hooked, "p_play": 0.0, "value": 0.0, "p_basis": None}
        out, ret = self.priced(plain)
        ret.hurt_curve.assert_called_once_with("Q", "AAA", "QB", "Knee", False, "Out", None, None)
        self.assertEqual((out["weekly"][12], out["p_back"][12]), (0.0, 0.0))
        self.assertIn("counts as Out in Week 12", out["absence_rule"]["note"])

    def test_no_number_from_our_model_is_not_a_hooked_chance(self):
        """No matrix value for him: the hook never saw him, so this week is today's reading (0 for
        an Out), not the curve's game 0. One place only turns the family's game 0 into this week."""
        out, ret = self.priced(None)
        self.assertEqual((out["weekly"][12], out["p_back"][12]), (0.0, 0.0))
        self.assertEqual(out["absence_rule"]["hurt"]["now"], "Out")
        self.assertIn("counts as Out in Week 12", out["absence_rule"]["note"])
        self.assertEqual(out["weekly"][13], 4.0)                                   # later weeks: the curve
        self.assertEqual(waivers.unhooked_week(self.RAW, "Out", 12), 0.0)
        self.assertIsNone(waivers.unhooked_week({"weekly": {12: None}}, "Out", 12))   # a bye: no game
        self.assertEqual(waivers.unhooked_week(self.RAW, None, 12), 10.0)          # not ruled out: in full


@needs_assets("data/returns_params.json")
class TestOnTheBoard(unittest.TestCase):
    """The fixture league (Week 12), with our model's values as the hook leaves them: the hurt WR
    ("1", returns.py's own state) and the kicker ("10", waivers' fallback by status, the path a QB
    takes; the fixture QB is not in the spot this week) at the family's game 0, p_basis "hurt".
    Card, drop, trades, Coming weeks and the lineup read the one number; the lineup ranks him on
    it (model.hurt_pending). (The production hook leaves kickers alone: their chance never reads a status.)"""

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

    def test_one_chance_one_wording_on_the_whole_board(self):
        """His chance this week reads the same per cent on his card's flag, his note, Coming weeks and
        Future lineups (model.to_play / model.back_by), and no text on the board says a chance any other
        way ("about 1 in 2", "chance he plays"). His listing reads "Listed Out", as his chip does."""
        wk = self.TCA.WK
        texts = []

        def walk(o):
            if isinstance(o, dict):
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
            elif isinstance(o, str):
                texts.append(o)
        walk({k: v for k, v in self.b.items() if k != "model_card"})
        for t in texts:
            self.assertNotRegex(t, r"\b\d in \d\b|almost (all|none)|chance he plays|back about|counted cautiously", t)
        coming = next(x for x in self.b["coming"]["weeks"] if x["week"] == wk)
        for pid, body in (("1", "concussion"), ("4", "knee"), ("10", "concussion")):
            card, said = self.by[pid], model.to_play(round(self.p[pid], 2))
            flags = {f["code"]: f for f in card["flags"]}
            hw = card["ros"]["absence_rule"]["hurt"]["week"]
            self.assertTrue(flags["p_play"]["text"].startswith(f"{said} ("), pid)
            note = card["ros"]["absence_rule"]["note"]
            self.assertTrue(note.startswith(f"Hurt in Week {hw} ({body}), not ruled on yet: {said} Week {wk}. "), note)
            self.assertIn(note, [f["text"] for f in card["flags"]], pid)                 # the card's flag is the note, whole
            self.assertLessEqual(len(note), model.SAY_MAX, note)
            self.assertEqual(len(model._sentences(note)), 2, note)
            self.assertEqual(C.week_absence(card, wk) or C._unavailable(card, wk, wk, False),
                             f"Hurt in Week {hw} ({body}): {said} Week {wk}", pid)
            # A starter this week is in doubt (not a need): the full wording on his entry, the chance
            # with his position in the week's text.
            if pid in {l.get("player_id") for l in self.b["lineup"]}:
                self.assertIn(f"Hurt in Week {hw} ({body}): {said} Week {wk}", [m["why"] for m in coming["doubt"]], pid)
                self.assertIn(f"({card['pos']}, {said} Week {wk})", coming["text"], pid)
            self.assertEqual((flags["injury"]["text"], flags["injury"]["level"]), (f"Listed Out ({body})", "medium"), pid)
        # Future lineups reads the same function for the weeks after: one wording there too.
        outs = [q.get("doubt") or q.get("out") for w in (self.b.get("future") or {}).get("weeks") or []
                for q in w["lineup"] + w["bench"] if q.get("id") in self.p and C.is_chance(q.get("out") or q.get("doubt"))]
        for o in outs:
            self.assertRegex(o, r"^Hurt in Week \d+ \((concussion|knee)\): \d+% (to play|back by) Week \d+$")
        later = [w for w in sorted(self.by["10"]["ros"]["p_back"]) if w > wk and self.by["10"]["ros"]["p_back"][w] < C.P_BACK_AVAILABLE]
        for w in later:
            self.assertEqual(C.week_absence(self.by["10"], w),
                             f"Hurt in Week {self.by['10']['ros']['absence_rule']['hurt']['week']} (concussion): "
                             f"{model.back_by(self.by['10']['ros']['p_back'][w], w)}")

    def test_the_listing_says_listed_while_the_report_has_not_ruled(self):
        """model.injury_words: "Listed Out (knee)" for a hurt-pending player (as his chip), the plain
        listing once he is ruled out (chance 0) or was never in the state."""
        inj = {"status": "Out", "body_part": "Knee - MCL", "practice": None}
        self.assertEqual(model.injury_words({"injury": inj, "p_basis": "hurt", "p_play": 0.46}), "Listed Out (knee - MCL)")
        self.assertEqual(model.injury_words({"injury": {**inj, "status": "Doubtful"}, "p_basis": "hurt", "p_play": 0.2}),
                         "Listed Doubtful (knee - MCL)")
        self.assertEqual(model.injury_words({"injury": {**inj, "body_part": None}, "p_basis": "hurt", "p_play": 0.46}), "Listed Out")
        for other in ({"p_basis": "hurt", "p_play": 0.0}, {"p_play": 0.46}, {}):
            self.assertEqual(model.injury_words({"injury": inj, **other}), "Out (Knee - MCL)", other)
        self.assertEqual(model.injury_words({"injury": {**inj, "status": "Questionable"}, "p_play": 0.72}), "Questionable (Knee - MCL)")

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
            self.assertIn(R.to_play(round(p, 2), wk), ros["absence_rule"]["note"], pid)
            self.assertNotIn("counts as", ros["absence_rule"]["note"], pid)
            self.assertGreater(card["exp_pts"], 0, pid)
            self.assertEqual(C._unavailable(card, wk, wk, False),
                             f"Hurt in Week {hurt['week']} ({body}): {R.to_play(round(p, 2), wk)}")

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
        self.assertIn(f"(knee), not ruled on yet: {R.to_play(round(p, 2), wk)}. {R.back_by(ros['p_back'][games[0]], games[0])}.",
                      ros["absence_rule"]["note"])
        self.assertEqual(card["suggested"], "start")                 # 30 x about 1 in 2: the best TE on expected points
        # Future lineups and Coming weeks read the same chance for the week after.
        nxt = C.week_absence(card, games[0])
        if ros["p_back"][games[0]] < C.P_BACK_AVAILABLE:
            self.assertEqual(nxt, f"Hurt in Week {ros['absence_rule']['hurt']['week']} (knee): "
                                  f"{R.back_by(ros['p_back'][games[0]], games[0])}")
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

    def test_the_lineup_starts_him_on_expected_points(self):
        """Value x chance (30 x about 1 in 2) is above every other WR's 8: he starts, as a starter in
        doubt with a plan behind him; the kicker (8 x 0.2) keeps a slot nobody else can fill. The card
        carries the chance's source, the flag names it, and no line calls either of them out."""
        for pid in ("1", "4", "10"):
            card = self.by[pid]
            self.assertEqual((card["p_basis"], card["injury"]["status"]), ("hurt", "Out"), pid)
            self.assertEqual(card["suggested"], "start", pid)
            flag = next(f["text"] for f in card["flags"] if f["code"] == "p_play")
            self.assertIn(f"{round(self.p[pid] * 100)}% to play (players hurt in their last game, 2020+)", flag)
            self.assertNotIn("status and practice", flag)
        self.assertGreater(self.by["1"]["exp_pts"], 8.0)
        planned = {e["player_id"] for e in self.b.get("late_swap") or [] if e.get("in_suggested_lineup")}
        self.assertLessEqual({"1", "4"}, planned)                  # rule 5 plans for both skill players
        said = " ".join(f"{x.get('text')} {x.get('why')}" for v in (self.b.get("suggestions") or {}).values() for x in v)
        self.assertNotRegex(said, r"\b(is|are) out\b")


def _hurt(pid, pos, healthy, chance, ko=SUN, status="Out", **kw):
    """A synthetic player hurt in his last game, the report not out: listed Out, chance from the family."""
    return pl(pid, pos, healthy, chance, ko, status, p_basis="hurt", **kw)


def _roster(*swap, bench=()):
    """Nine healthy starters (one per slot), with `swap` replacing players by id, and a bench."""
    ps = {p["id"]: p for p in [
        pl("qb", "QB", 20, matrix={"factors": []}), pl("rb", "RB", 15), pl("wr1", "WR", 12.4), pl("wr2", "WR", 10.4),
        pl("te", "TE", 9.6), pl("fx1", "WR", 9.8), pl("fx2", "RB", 9.0), pl("k", "K", 8), pl("def", "DEF", 9)]}
    starters = list(ps)
    for p in list(swap) + list(bench):
        ps[p["id"]] = p
    return list(ps.values()), starters


def _plan(players, starters, settings=OFF):
    return model._plan_week(players, SLOTS, starters, THU, settings)


def _slot(lineup, slot):
    return [pid for sl, pid in lineup if sl == slot]


class TestLineupRule(unittest.TestCase):
    """model.hurt_pending: one rule for the lineup, the rule-5 planner and the words, for any chance
    and any position. Synthetic rosters, none of them the owner's."""

    def test_the_rule(self):
        self.assertTrue(model.hurt_pending(_hurt("a", "WR", 10, 0.46)))
        self.assertTrue(model.hurt_pending(_hurt("a", "QB", 10, 0.02, status="Doubtful")))
        self.assertFalse(model.hurt_pending(_hurt("a", "WR", 10, 0.0)))          # a chance of 0 is ruled out
        self.assertFalse(model.hurt_pending(pl("a", "WR", 10, 0.46, status="Out")))   # the report's own chance
        self.assertFalse(model.hurt_pending({"p_basis": "hurt", "p_play": None}))
        # The page-side copy is the same rule, on a card as the board's JSON holds it.
        self.assertTrue(SG.hurt_pending({"p_basis": "hurt", "p_play": 0.46}))
        self.assertFalse(SG.hurt_pending({"p_play": 0.46, "injury": {"status": "Out"}}))

    def test_somebody_else_can_fill_the_slot_expected_points_decide(self):
        """A TE slot: the hurt tight end (10.1 healthy) against a bench tight end worth 6.0."""
        for chance, starts in ((0.46, "bTE"), (0.75, "te"), (0.05, "bTE")):       # 4.6, 7.6 and 0.5 against 6.0
            players, starters = _roster(_hurt("te", "TE", 10.1, chance), bench=[pl("bTE", "TE", 6.0)])
            _, lineup = _plan(players, starters)
            self.assertEqual(_slot(lineup, "TE"), [starts], chance)
        # ...and against one worth 3.0 he keeps the slot at 46% (4.6).
        players, starters = _roster(_hurt("te", "TE", 10.1, 0.46), bench=[pl("bTE", "TE", 3.0)])
        self.assertEqual(_slot(_plan(players, starters)[1], "TE"), ["te"])

    def test_nobody_else_can_fill_the_slot_he_keeps_it(self):
        """A thin bench (nobody) and the only QB, at any chance above 0: a slot with him in it is worth
        his expected points; an empty one is worth nothing. Sleeper having him benched changes nothing."""
        for chance in (0.02, 0.46, 0.9):
            players, starters = _roster(_hurt("qb", "QB", 20, chance, matrix={"factors": []}))
            for current in (starters, [x for x in starters if x != "qb"]):
                _, lineup = _plan(players, current)
                self.assertEqual(_slot(lineup, "QB"), ["qb"], chance)
        # A second wide receiver the same way, and a kicker (ranked by his own rule, still above empty).
        players, starters = _roster(_hurt("wr2", "WR", 7.0, 0.46), _hurt("k", "K", 8, 0.2))
        _, lineup = _plan(players, starters)
        self.assertEqual(sorted(pid for _, pid in lineup), sorted(starters))
        self.assertEqual(_slot(lineup, "K"), ["k"])

    def test_ruled_out_still_never_starts(self):
        """The status rule holds outside the state: Out by the report (no p_basis), a chance of 0, the
        IR slot and a game-day inactive leave the slot empty when nobody else fits."""
        for bad in (pl("qb", "QB", 20, 0.0, status="Out", matrix={"factors": []}),
                    pl("qb", "QB", 20, 0.3, status="Out", matrix={"factors": []}),
                    _hurt("qb", "QB", 20, 0.0, matrix={"factors": []}),
                    _hurt("qb", "QB", 20, 0.46, matrix={"factors": []}, on_ir=True),
                    _hurt("qb", "QB", 20, 0.46, matrix={"factors": []}, inactive=True)):
            players, starters = _roster(bad)
            self.assertEqual(_slot(_plan(players, starters)[1], "QB"), [None])

    def test_rule_5_plans_for_him_exactly_as_for_a_questionable_starter(self):
        """Auto-subs on, auto-subs off, and the game-time rule: the same entries and the same lineup
        as the same player listed Questionable (the owner's shape and a TE-slot one)."""
        def te_shape(**te):
            players, starters = _roster(pl("te", "TE", 10.1, 0.46, LATE, **te),
                                        bench=[pl("bTE", "TE", 3.0, ko=LATE), pl("bRB", "RB", 5.0)])
            return players, starters
        shapes = {
            "FLEX": (owner_today(), owner_today(Smith={"injury": {"status": "Out"}, "p_basis": "hurt"})),
            "TE": (te_shape(status="Questionable"), te_shape(status="Doubtful", p_basis="hurt")),
        }
        for name, (asq, ash) in shapes.items():
            for settings in (ON, {**ON, "sub_start_time_eligibility": 1}, {"max_subs": 1}, OFF):
                with self.subTest(name, settings=settings):
                    want, got = _plan(*asq, settings), _plan(*ash, settings)
                    self.assertEqual(got, want)
                    who = "Smith" if name == "FLEX" else "te"
                    e = next(e for e in got[0] if e["player_id"] == who)
                    self.assertTrue(e["in_suggested_lineup"])
                    if settings == OFF:   # an auto-sub card has no numbers (owner, 5 Dec 2026)
                        self.assertIn("to play", e["text"])
                    self.assertNotRegex(e["text"], r"\bOut\b|Doubtful|listed")
                    if settings == ON:
                        self.assertEqual(e["kind"], "auto_sub")
        # The TE slot's worth with the bench tight end behind him: 0.46 x 10.1 + 0.54 x 3.0.
        players, starters = shapes["TE"][1]
        swaps, lineup = _plan(players, starters, ON)
        model.attach_slot_values(players, swaps)
        te = next(p for p in players if p["id"] == "te")
        self.assertEqual((te["slot_value"]["sub_id"], te["slot_value"]["pts"]), ("bTE", round(0.46 * 10.1 + 0.54 * 3.0, 1)))
        # Listed Out by the report (no p_basis), the same player gets no plan and no slot.
        players, starters = owner_today(Smith={"injury": {"status": "Out"}})
        swaps, lineup = _plan(players, starters, ON)
        self.assertNotIn("Smith", [pid for _, pid in lineup])
        self.assertEqual([e for e in swaps if e["player_id"] == "Smith"], [])

    def test_on_the_bench_with_a_sub_behind_him_he_can_start(self):
        """Pass 2 of the lineup choice asks it of him as of any bench player in doubt: 16 if he plays
        at 55% (8.8) is under the FLEX's 9.8, but 12.4 with the bench back behind him."""
        def shape(**doubt):
            players, starters = owner_today(Smith={"injury": {"status": None}, "p_play": 1.0, "exp_pts": 13.3})
            return players + [pl("Doubt", "WR", 16.0, 0.55, LATE, **doubt)], starters
        want, got = _plan(*shape(status="Questionable"), ON), _plan(*shape(status="Out", p_basis="hurt"), ON)
        self.assertEqual(got, want)
        ids = [pid for _, pid in got[1]]
        self.assertIn("Doubt", ids)
        self.assertNotIn("McConkey", ids)
        self.assertNotIn("Doubt", [pid for _, pid in _plan(*shape(status="Out", p_basis="hurt"), OFF)[1]])

    def test_as_a_sub_or_a_backup_he_is_in_doubt_himself(self):
        """A sound sub goes first; with none, he is named with his chance (never "Out"), and the
        manual plan never names him as the later backup."""
        bench = {"Etienne": {"injury": {"status": "Out"}, "p_basis": "hurt", "p_play": 0.5, "exp_pts": 5.0,
                             "healthy_pts": 10.0, "_ko": LATE}}
        players, starters = owner_today(**bench)
        e = next(e for e in _plan(players, starters, ON)[0] if e["player_id"] == "Smith")
        self.assertEqual((e["sub"]["player_id"], e["sub"]["in_doubt"]), ("bTE", False))
        players, starters = owner_today(bTE={"on_ir": True}, **bench)
        e = next(e for e in _plan(players, starters, ON)[0] if e["player_id"] == "Smith")
        self.assertEqual((e["sub"]["player_id"], e["sub"]["in_doubt"]), ("Etienne", True))
        self.assertIn("Etienne (in doubt)", e["text"])
        self.assertNotIn("%", e["text"])   # an auto-sub line carries no number but its deadline
        self.assertNotIn("Out", e["text"])
        self.assertLessEqual(len(e["text"]), model.SAY_MAX)
        e = next(e for e in _plan(players, starters, OFF)[0] if e["player_id"] == "Smith")
        self.assertIsNone(e["backup"])

    def _board(self, te_slot, **te):
        import test_suggestions as TS
        b = TS.board()
        P = {p["id"]: p for p in b["players"]}
        P["te"].update(te)
        P["te"]["slot"], P["bn2"]["slot"] = te_slot, ("BN" if te_slot == "TE" else "TE")
        return b, P

    def test_the_change_line_gives_his_chance_and_never_calls_him_out(self):
        hurt = {"exp_pts": 4.1, "p_play": 0.46, "p_basis": "hurt", "injury": {"status": "Out"}}
        # Sleeper starts him; the board starts the bench tight end (7.0 against 4.1).
        b, P = self._board("TE", **hurt)
        b["lineup"][4]["player_id"] = "bn2"
        x = SG.week_lineup(b)[0]
        self.assertEqual(x["text"], "Start Warren at TE; bench Okonkwo")
        self.assertIn("Projected: Warren 7.0 vs Okonkwo 4.1 (46% to play).", x["why"])
        self.assertNotIn("out", x["why"].replace("without", ""))
        # Sleeper has him benched; the board starts him (nobody better fits): his chance beside his number.
        b, P = self._board("BN", **{**hurt, "exp_pts": 8.1, "p_play": 0.8})
        P["bn2"]["exp_pts"] = 7.0
        x = SG.week_lineup(b)[0]
        self.assertEqual(x["text"], "Start Okonkwo at TE; bench Warren")
        self.assertIn("Projected: Okonkwo 8.1 (80% to play) vs Warren 7.0", x["why"])
        # Ruled out by the report (no p_basis), the line still says so.
        b, P = self._board("TE", exp_pts=0.0, p_play=0.0, injury={"status": "Out"})
        b["lineup"][4]["player_id"] = "bn2"
        self.assertIn("vs Okonkwo 0.0. Okonkwo is out.", SG.week_lineup(b)[0]["why"])

    def test_the_late_swap_line_calls_him_in_doubt_not_questionable(self):
        b, P = self._board("TE", exp_pts=4.1, p_play=0.46, p_basis="hurt", injury={"status": "Out"})
        b["late_swap"] = [{"kind": "late_swap", "player_id": "te", "name": P["te"]["name"], "in_suggested_lineup": True,
                           "kickoff_utc": P["te"]["kickoff_utc"], "backup": None, "text": "Okonkwo 46% to play."}]
        x = SG.week_late_swap(b)[0]
        self.assertTrue(x["text"].startswith("Okonkwo in doubt:"), x["text"])
        P["te"].update(p_basis=None, injury={"status": "Questionable"})
        self.assertTrue(SG.week_late_swap(b)[0]["text"].startswith("Questionable Okonkwo:"))


class TestTeammateWords(unittest.TestCase):
    """Players to gamble on: a key teammate hurt in his last game whose report hasn't ruled is "listed
    Out, not ruled on yet" (his own card gives him a chance), never "is out"."""

    class D:
        team = {("LV", w): {"tgt": 30.0, "car": 25.0} for w in range(1, 12)}
        by_team_week = {("LV", w): [{"player_id": "g1", "targets": 8, "carries": 0},
                                    {"player_id": "g2", "targets": 7, "carries": 0}] for w in range(1, 12)}

        @staticmethod
        def gsis_for(sp):
            return sp.get("gsis")

    SPS = {"p1": {"full_name": "Alpha Tightend", "team": "LV", "position": "TE", "injury_status": "Out", "gsis": "g1"},
           "p2": {"full_name": "Bravo Wideout", "team": "LV", "position": "WR", "injury_status": "Doubtful", "gsis": "g2"}}

    def words(self, pending):
        import spikes
        mates = spikes.mates_out(self.D, self.SPS, "LV", "WR", 12, "me", lambda t: t, {}, pending=pending)
        cand = {"id": "me", "name": "Me", "pos": "WR", "team": "LV", "games": [], "new_qb": None, "trending": None}
        return {m["name"]: next(t["text"] for t in spikes.triggers({**cand, "mates_out": [m]}) if t["code"] in ("mate_out", "mate_doubt"))
                for m in mates}

    def test_pending_says_listed_not_ruled_on_yet(self):
        w = self.words({"p1", "p2"})
        # Hurt pending is the key-teammate-in-doubt sign (its own measured rate), not the teammate-out one.
        self.assertEqual(w["Alpha Tightend"], "Alpha Tightend (27% of the targets) is listed Out, not ruled on yet, so his backups could start")
        self.assertEqual(w["Bravo Wideout"], "Bravo Wideout (23% of the targets) is listed Doubtful, not ruled on yet, so his backups could start")

    def test_ruled_out_keeps_its_words(self):
        w = self.words(frozenset())
        self.assertEqual(w["Alpha Tightend"], "Alpha Tightend (27% of the targets) is out")
        self.assertTrue(w["Bravo Wideout"].endswith("is doubtful"), w["Bravo Wideout"])
        self.assertTrue(self.words({"p2"})["Alpha Tightend"].endswith("is out"))       # only the pending one changes


class TestBoardTeammateWords(unittest.TestCase):
    """The board's own call (waivers.mates_out) passes the players its cards give a chance (review,
    2 Dec 2026: spikes.mates_out took pending= and the Waivers tab never passed it, so "Watson is
    out" sat beside another team's "Watson 49% to play")."""

    def ctx(self, **kw):
        from types import SimpleNamespace
        return SimpleNamespace(cur=TestTeammateWords.D, **kw), SimpleNamespace(sleeper_players=TestTeammateWords.SPS)

    def status(self, **kw):
        ctx, inp = self.ctx(**kw)
        return {m["name"]: m["status"] for m in waivers.mates_out(ctx, inp, "LV", "WR", 12, "me", {})}

    def test_pending_ids_are_the_cards_rule(self):
        values = {"p1": {"p_basis": "hurt", "p_play": 0.49}, "p2": {"p_play": 0.0, "status": "Doubtful"},
                  "qb": {"p_basis": "hurt", "p_play": 0.38}, "gone": {"p_basis": "hurt", "p_play": 0.0}}
        ctx, _ = self.ctx(matrix_values=values)
        self.assertEqual(waivers.hurt_pending_ids(ctx), frozenset({"p1", "qb"}))     # any position; a chance above 0
        self.assertEqual(waivers.hurt_pending_ids(self.ctx()[0]), frozenset())       # no matrix: nobody

    def test_the_board_says_listed_not_ruled_on_yet(self):
        got = self.status(matrix_values={"p1": {"p_basis": "hurt", "p_play": 0.49}, "p2": {"p_play": 0.0}})
        self.assertEqual(got, {"Alpha Tightend": "listed Out, not ruled on yet", "Bravo Wideout": "doubtful"})

    def test_ruled_out_or_no_matrix_keeps_is_out(self):
        self.assertEqual(self.status(matrix_values={"p1": {"p_play": 0.0}})["Alpha Tightend"], "out")
        self.assertEqual(self.status()["Alpha Tightend"], "out")

    def test_one_cache_serves_every_candidate(self):
        ctx, inp = self.ctx(matrix_values={"p1": {"p_basis": "hurt", "p_play": 0.49}})
        cache = {}
        first = waivers.mates_out(ctx, inp, "LV", "WR", 12, "me", cache)
        ctx.matrix_values = {}                                                       # read once a build
        self.assertEqual(waivers.mates_out(ctx, inp, "LV", "WR", 12, "other", cache), first)
        self.assertEqual(waivers.mates_out(ctx, inp, None, "WR", 12, "me", cache), [])   # no team: no clash with the key


if __name__ == "__main__":
    unittest.main()


class TestSumsReadTheChance(unittest.TestCase):
    """Sums (team totals, matchup odds, waiver importance) read the slot's mean through
    model.slot_value: mean if he plays x his chance. A served hurt player's chance is the family's
    game 0 (Returns.this_week_hurt), so he adds mean x that chance; a player whose injury the table
    does not serve, or whose report has ruled, keeps the matrix's 0 and adds nothing. Pre-registered
    and graded on expected points too (reports/research_hurt_this_week.md)."""

    def _row(self, chance):
        return pl("h", "WR", 12.0, chance if chance is not None else 0.0, SUN, "Out",
                  mean_pts=13.0, **({"p_basis": "hurt"} if chance else {}))

    def test_served_case_sums_use_the_familys_chance(self):
        p = _ret().this_week_hurt("A", TEAM, "RB", "Out", "Concussion")
        self.assertIsNotNone(p)
        self.assertEqual(p, _game0())
        self.assertGreater(p, 0.0)
        row = self._row(p)
        self.assertTrue(model.hurt_pending(row))
        self.assertAlmostEqual(model.slot_value(row, None)["mean"], 13.0 * p, places=6)
        sub = pl("s", "WR", 8.0, 1.0, SUN)
        v = model.slot_value(row, sub)
        self.assertAlmostEqual(v["mean"], p * 13.0 + (1 - p) * model.known_pts(sub, mean=True), places=6)

    def test_unserved_or_ruled_case_adds_nothing(self):
        no_body = _params(served={"week": {"pos": {"RB": {"served": True}}, "body": {"concussion": {"served": True}},
                                           "other": False}, "later": {"body": []}})
        self.assertIsNone(_ret(KNEE, params=no_body).this_week_hurt("A", TEAM, "RB", "Out", "Knee"))
        self.assertIsNone(_ret(injuries=[_inj("A", 6, "Out", "Concussion")]).this_week_hurt("A", TEAM, "RB", "Out"))
        row = self._row(None)
        self.assertFalse(model.hurt_pending(row))
        self.assertEqual(model.slot_value(row, None)["mean"], 0.0)


import json  # noqa: E402
import tempfile  # noqa: E402
import status as AV  # noqa: E402


@needs_assets("data/returns_params.json")
class TestQBServedInTheRealTable(unittest.TestCase):
    """QB hurt chance back on (adopt and guard, 25 Dec 2026; owner: "On, with a case-count guard"):
    data/returns_params.json as returns_fit.py hurt-served wrote it, not the synthetic table above."""

    @classmethod
    def setUpClass(cls):
        cls.real = R.load_params()

    def test_a_hurt_pending_starter_is_priced_at_the_real_familys_chance(self):
        T = TestQBInTheState()
        qc, rows = T.context(), T.rows()
        with mock.patch.object(R, "load_params", return_value=self.real), \
                mock.patch.object(__import__("qb_context"), "context_for", return_value=qc), \
                mock.patch.object(__import__("qb_proj"), "qb_value", side_effect=lambda *a, **k: {"pts": T.FULL}):
            self.assertEqual(M.hurt_this_week(_ctx(), rows, T.players(), {"A": 0.2}, object()), 1)
        game0 = R.ReturnModel(self.real).curve({"status": R.HURT, "missed": 0, "ir_served": 0, "pos": "QB", "body": "knee"})[0]
        self.assertGreater(game0, 0.2)
        self.assertEqual((rows[0]["p_play"], rows[0]["p_basis"]), (round(game0, 4), "hurt"))
        self.assertEqual((rows[0]["qb_start"], rows[0]["qb_own"], rows[0]["status"]), (1.0, T.FULL, "Out"))
        self.assertEqual(rows[1], T.rows()[1])                       # his receivers read the fill-in (expected starter B)
        self.assertEqual(qc.expected_starter(TEAM, 2026, 6)[0], "B")
        card = {"pos": "QB", "p_play": rows[0]["p_play"], "p_basis": "hurt",
                "injury": {"status": "Out", "body_part": "Knee"}}
        self.assertTrue(model.hurt_pending(card))                        # in doubt, not out
        self.assertTrue(AV.in_doubt("Out", rows[0]["p_play"], hurt=True, pos="QB"))
        self.assertNotIn("is out", model.injury_words(card).lower())

    def test_off_in_the_table_moves_nothing(self):
        """The same QB with QB unserved in a copy of the real table: the hook leaves him Out at 0."""
        T = TestQBInTheState()
        off = json.loads(json.dumps(self.real))
        off["hurt_served"]["week"]["pos"]["QB"]["served"] = False
        rows = T.rows()
        with mock.patch.object(R, "load_params", return_value=off), \
                mock.patch.object(__import__("qb_context"), "context_for", return_value=T.context()), \
                mock.patch.object(__import__("qb_proj"), "qb_value", side_effect=lambda *a, **k: {"pts": T.FULL}):
            self.assertEqual(M.hurt_this_week(_ctx(), rows, T.players(), {"A": 0.2}, object()), 0)
        self.assertEqual(rows, T.rows())

    def test_long_term_words_still_win_and_kickers_stay_out(self):
        ret = R.Returns(_ctx(), self.real, {})
        self.assertIsNotNone(ret.hurt_curve("A", TEAM, "QB", "Knee", status="Out", played_now=True)
                             or ret.hurt_served("QB", "knee"))
        for status, body, notes in (("Out", "Knee", "Will undergo surgery"), ("IR", "Knee", None),
                                    ("Out", "Knee", "out several weeks"), ("Out", "Ankle", "season-ending")):
            self.assertTrue(AV.ruled_long_term(status, body, notes), notes or status)
            self.assertIsNone(ret.hurt_curve("A", TEAM, "QB", body, status=status, notes=notes, played_now=True),
                              (status, notes))
        self.assertNotIn("K", self.real["hurt_served"]["week"]["pos"])
        self.assertFalse(R.HurtServed(self.real["hurt_served"]).week("K", "knee"))
        self.assertIsNone(ret.this_week_hurt("A", TEAM, "K", "Out", "Knee"))


class TestQBHurtGuard(unittest.TestCase):
    """The guard entry qb_hurt_this_week (data/season_guard.json) watches the served flag; a fired guard
    tells, it never switches anything off by itself."""

    def entry(self):
        import season_guard as SG
        doc, warn = SG.load()
        self.assertEqual(warn, [])
        return SG, next(e for e in doc["changes"] if e["id"] == "qb_hurt_this_week")

    @needs_assets("data/returns_params.json")
    def test_watched_while_served_applied_once_the_table_unserves_qb(self):
        SG, e = self.entry()
        self.assertFalse(SG.applied(e))                              # QB served: the switch-off has not landed
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        p = Path(d.name) / "returns_params.json"
        t = json.loads(SG.RETURNS_PARAMS.read_text())
        t["hurt_served"]["week"]["pos"]["QB"]["served"] = False
        p.write_text(json.dumps(t))
        with mock.patch.object(SG, "RETURNS_PARAMS", p):
            self.assertTrue(SG.applied(e))

    @needs_assets("data/returns_params.json")
    def test_a_fired_guard_leaves_returns_params_byte_identical(self):
        SG, e = self.entry()
        before = SG.RETURNS_PARAMS.read_bytes()
        pairs = [{"week": w, "cluster": f"2027-{w:02d}-T", "off": 0.0, "on": 0.42, "actual": float(w == 3)}
                 for w in range(1, 18)]                              # 1 of 17 played, said 42%: the family worse
        e = SG.update(json.loads(json.dumps(e)), 2027, pairs)
        self.assertTrue(SG.fired(e, 2027))
        self.assertEqual(SG.RETURNS_PARAMS.read_bytes(), before)
        self.assertFalse(SG.applied(e))
