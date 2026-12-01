"""Hurt in the game just played (Dec 2026, reports/returns.md, "Hurt in the game just played").

A live board between a player's game and the coming week's final injury report: he played his
team's latest game and Sleeper calls him Out or Doubtful. That status is left over from the game he
was hurt in (Strange, concussion in Week 12, Out on Sleeper on the Week 13 board), not the week's
ruling. returns.HURT is its own family of cells (returns.ROOT_HURT), served for the body parts in
returns.HURT_SERVED (concussions) while the report has not ruled (returns.report_pending). Once the
report lists him (Out, Doubtful, Questionable, or cleared) today's rules apply unchanged.

Offline, synthetic (test_returns' season builder and the fixture league).
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import coming as C  # noqa: E402
import returns as R  # noqa: E402
import waivers  # noqa: E402
from test_returns import INJ, TEAM, USAGE, FakeCtx, TestFitAndCurve, _inj, _season, _zero_rows  # noqa: E402

EARLY = datetime(2026, 9, 1, 12, 0, tzinfo=timezone.utc)      # well before every fixture kickoff (13 Sep)


def _hurt_rows(n=40, pos="RB", body="concussion"):
    """Hurt-family training rows: half play the next game (g = 0), half the one after (g = 1)."""
    st = {"status": R.HURT, "missed": 0, "ir_served": 0, "pos": pos, "body": body}
    return [{"season": 2025, "week": 5, "keys": R.cell_keys(st), "root": R.cell_root(st),
             "fweeks": [5, 6, 7, 8, 9, 10, 11, 12, 13], "g": i % 2, "status": R.HURT, "missed": 0,
             "ir_served": 0, "pos": pos, "body": body} for i in range(n)]


def _params(hurt=True):
    rows = TestFitAndCurve().rows() + _zero_rows() + (_hurt_rows() if hurt else [])
    return {"cells": R.fit(rows, 2026, 2)["cells"],
            "lam": {"RB|carry_share": {"lam": 0.2}, "RB|share": {"lam": 0.2}}}


def _ctx(injuries=(), now=EARLY):
    """Going into Week 6: A (the lead back) played Week 5; the Week 6 report is whatever `injuries` says."""
    usage = {k: {w: v for w, v in u.items() if w < 6} for k, u in USAGE.items()}
    d = _season(usage, list(injuries), weeks=range(1, 18))
    d.team = {k: v for k, v in d.team.items() if k[1] < 6}
    ctx = FakeCtx(d, 6, list(injuries))
    ctx.inp.now = now
    return ctx


def _prof(gsis="A", share=0.1, carry=0.6):
    return {"gsis": gsis, "team": TEAM, "pos": "RB", "role": {"share": share, "carry_share": carry}}


CONC = {"A": {"status": "Out", "body": "Concussion"}}


class TestReportPending(unittest.TestCase):
    """The one test of "the week's report has not ruled on him yet"."""

    def rep(self, *rows):
        return R.Reports(list(rows))

    def test_no_report_for_his_team_is_pending(self):
        self.assertTrue(R.report_pending(self.rep(), TEAM, 6))
        # A practice-only listing (Wednesday, no game status yet) has not ruled.
        self.assertTrue(R.report_pending(self.rep(_inj("A", 6, "", "Concussion")), TEAM, 6))
        # Another team's final report, or his team's last week's, is not his team's this week.
        other = {**_inj("Z", 6, "Out"), "team": "OPP"}
        self.assertTrue(R.report_pending(self.rep(other, _inj("A", 5, "Out")), TEAM, 6))

    def test_any_game_status_for_his_team_means_the_final_report_is_out(self):
        self.assertFalse(R.report_pending(self.rep(_inj("X", 6, "Questionable", "Knee")), TEAM, 6))
        self.assertFalse(R.report_pending(self.rep(_inj("A", 6, "Out", "Concussion")), TEAM, 6))

    def test_the_day_before_his_game_it_has_ruled_whatever_the_file_says(self):
        ko = datetime(2026, 9, 13, 17, 0, tzinfo=timezone.utc)
        self.assertTrue(R.report_pending(self.rep(), TEAM, 6, ko - timedelta(hours=25), ko))
        self.assertFalse(R.report_pending(self.rep(), TEAM, 6, ko - R.FINAL_REPORT_LEAD, ko))
        self.assertFalse(R.report_pending(self.rep(), TEAM, 6, ko + timedelta(hours=1), ko))

    def test_no_game_left_is_never_pending(self):
        self.assertFalse(R.report_pending(self.rep(), TEAM, None))
        self.assertFalse(R.report_pending(self.rep(), None, 6))


class TestState(unittest.TestCase):
    """Returns.state: HURT only after he played the latest game, with a status, before the report."""

    def state(self, live=CONC, injuries=(), now=EARLY, params=None):
        return R.Returns(_ctx(injuries, now), params or _params(), live).state("A", TEAM)

    def test_left_over_out_before_the_report_is_hurt(self):
        st = self.state()
        self.assertEqual((st["status"], st["missed"], st["start"], st["last_played"], st["body"]),
                         (R.HURT, 0, 6, 5, "concussion"))
        self.assertEqual(R.cell_root(st), R.ROOT_HURT)
        self.assertEqual(R.cell_keys(st), ["Hurt|0", "Hurt|0|RB", "Hurt|0|RB|concussion"])
        # Doubtful left over from the game reads the same.
        self.assertEqual(self.state({"A": {"status": "Doubtful", "body": "Concussion"}})["status"], R.HURT)

    def test_it_ends_when_the_report_rules(self):
        """Listed (Out, Doubtful, Questionable) or cleared: today's rules, unchanged."""
        self.assertEqual(self.state(injuries=[_inj("A", 6, "Out", "Concussion")])["status"], "Out")
        # Doubtful on the report, Sleeper still Out: Out (the order returns.ruled_out_state reads them in).
        self.assertEqual(self.state(injuries=[_inj("A", 6, "Doubtful", "Concussion")])["status"], "Out")
        self.assertEqual(self.state({"A": {"status": "Doubtful", "body": "Concussion"}},
                                    injuries=[_inj("A", 6, "Doubtful", "Concussion")])["status"], "Doubtful")
        # Questionable on the report, Sleeper still Out: the more serious counts, as everywhere.
        self.assertEqual(self.state(injuries=[_inj("A", 6, "Questionable", "Concussion")])["status"], "Out")
        # Cleared (the report is out, he isn't on it) while Sleeper lags: the Out reading, as before.
        self.assertEqual(self.state(injuries=[_inj("X", 6, "Questionable", "Knee")])["status"], "Out")
        # Questionable on the report and on Sleeper: not an absence.
        self.assertIsNone(self.state({"A": {"status": "Questionable", "body": "Concussion"}},
                                     injuries=[_inj("A", 6, "Questionable", "Concussion")]))
        # The day before the game: the report is out by then.
        late = datetime(2026, 9, 12, 18, 0, tzinfo=timezone.utc)
        self.assertEqual(self.state(now=late)["status"], "Out")

    def test_only_served_injuries_and_only_ruled_out_statuses(self):
        self.assertEqual(self.state({"A": {"status": "Out", "body": "Knee"}})["status"], "Out")
        self.assertIsNone(self.state({"A": {"status": "Questionable", "body": "Concussion"}}))
        self.assertEqual(self.state({"A": {"status": "IR", "body": "Concussion"}})["status"], "IR")
        self.assertIsNone(self.state({"A": {"status": "Out", "body": "Coach's Decision"}}))

    def test_only_after_he_played_the_latest_game(self):
        """He missed Week 5 (not on the report then): the 1+ games missed family, untouched."""
        usage = {k: {w: v for w, v in u.items() if w < 5} for k, u in USAGE.items()}
        d = _season(usage, [], weeks=range(1, 18))
        d.team = {k: v for k, v in d.team.items() if k[1] < 6}
        ctx = FakeCtx(d, 6, [])
        ctx.inp.now = EARLY
        st = R.Returns(ctx, _params(), CONC).state("A", TEAM)
        self.assertEqual(st["missed"], 1)
        self.assertNotEqual(st["status"], R.HURT)
        self.assertEqual(R.cell_root(st), R.ROOT_ALL)

    def test_no_live_status_or_no_family_reads_as_before(self):
        self.assertIsNone(self.state(live={}))                                     # a replay: no Sleeper
        self.assertEqual(self.state(params=_params(hurt=False))["status"], "Out")  # an older params file

    def test_a_listing_always_wins_over_pending(self):
        """ruled_out_state's own contract: a player the week's report lists is never HURT, even if a
        caller says the report is pending."""
        rep = R.Reports([_inj("A", 6, "Out", "Concussion")])
        last = {"week": 5, "team": TEAM, "played": True}
        st = R.ruled_out_state(last, rep, "A", "A", TEAM, 6, "RB", CONC["A"], pending=True)
        self.assertEqual(st["status"], "Out")
        st = R.ruled_out_state(last, R.Reports([]), "A", "A", TEAM, 6, "RB", CONC["A"], pending=True)
        self.assertEqual(st["status"], R.HURT)

    def test_hurt_spot_for_a_player_with_no_state(self):
        """A QB or kicker (waivers' fallback): in the spot only after his team's latest game, which a
        box-score row proves even with no offensive snaps (a kicker)."""
        ret = R.Returns(_ctx(), _params(), {})
        self.assertTrue(ret.hurt_spot("A", TEAM))
        self.assertTrue(ret.hurt_curve("A", TEAM, "QB", "Concussion"))
        self.assertIsNone(ret.hurt_curve("A", TEAM, "QB", "Knee"))
        self.assertFalse(R.Returns(_ctx([_inj("X", 6, "Questionable")]), _params(), {}).hurt_spot("A", TEAM))
        usage = {k: {w: v for w, v in u.items() if w < 5} for k, u in USAGE.items()}     # missed Week 5
        d = _season(usage, [], weeks=range(1, 18))
        d.team = {k: v for k, v in d.team.items() if k[1] < 6}
        ctx = FakeCtx(d, 6, [])
        ctx.inp.now = EARLY
        self.assertFalse(R.Returns(ctx, _params(), {}).hurt_spot("A", TEAM))
        kick = {"K": {w: (0, 0, 0.0) for w in range(1, 6)}}                              # rows, 0 snaps
        d = _season(kick, [], weeks=range(1, 18))
        d.team = {k: v for k, v in d.team.items() if k[1] < 6}
        ctx = FakeCtx(d, 6, [])
        ctx.inp.now = EARLY
        self.assertTrue(R.Returns(ctx, _params(), {}).hurt_spot("K", TEAM))

    def test_hurt_spot_after_this_weeks_game_reads_next_weeks_report(self):
        """A QB or kicker who has played this week's game (Thursday) and is Out now: the coming game
        is next week's, so it is next week's report that must not have ruled, not this week's."""
        this_week_ruled = R.Returns(_ctx([_inj("X", 6, "Questionable")]), _params(), {})
        self.assertTrue(this_week_ruled.hurt_spot("A", TEAM, played_now=True))
        self.assertFalse(this_week_ruled.hurt_spot("A", TEAM))
        next_week_ruled = R.Returns(_ctx([_inj("X", 7, "Questionable")]), _params(), {})
        self.assertFalse(next_week_ruled.hurt_spot("A", TEAM, played_now=True))
        self.assertTrue(next_week_ruled.hurt_spot("A", TEAM))

    def test_the_curve_starts_at_the_next_game(self):
        ret = R.Returns(_ctx(), _params(), CONC)
        st = ret.state("A", TEAM)
        back = ret.back_by_week(st, TEAM)
        self.assertEqual([round(back[w], 2) for w in (6, 7)], [0.5, 1.0])
        out = R.Returns(_ctx([_inj("A", 6, "Out", "Concussion")]), _params(), CONC)
        ob = out.back_by_week(out.state("A", TEAM), TEAM)
        self.assertEqual(round(ob[6], 2), 0.0)                                     # Friday's Out: 0


class TestCells(unittest.TestCase):
    """The family is fitted apart: every other cell is what it was without it."""

    def test_other_families_do_not_move(self):
        base = TestFitAndCurve().rows() + _zero_rows()
        a, b = R.fit(base, 2026, 2)["cells"], R.fit(base + _hurt_rows() + _hurt_rows(30, "WR", "knee"), 2026, 2)["cells"]
        self.assertEqual({k: v for k, v in b.items() if k in a}, a)
        self.assertEqual(set(b) - set(a), {"*H", "Hurt|0", "Hurt|0|RB", "Hurt|0|RB|concussion",
                                           "Hurt|0|WR", "Hurt|0|WR|knee"})
        self.assertEqual(b["Hurt|0"]["p"][:2], [0.5, 1.0])

    def test_write_params_only_hurt_keeps_every_cell_in_the_file(self):
        import returns_fit as RF
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        path = Path(d.name) / "returns_params.json"
        old = [{**r, "season": 2025, "status": "Out", "missed": 1, "ir_served": 0, "pos": "RB", "body": "ankle"}
               for r in TestFitAndCurve().rows()]
        RF.write_params(old + _zero_rows(), [], path=path)
        before = json.loads(path.read_text())
        moved = [{**r, "g": 1 if r["status"] == "Out" else None} for r in _zero_rows()]     # would refresh *0
        after = RF.write_params(old + moved, [], add_families=True, path=path, hurt=_hurt_rows(), only_hurt=True)
        self.assertEqual({k: after["cells"][k] for k in before["cells"]}, before["cells"])
        self.assertEqual(after["lam"], before["lam"])
        self.assertTrue({"*H", "Hurt|0", "Hurt|0|RB|concussion"} <= set(after["cells"]))
        self.assertEqual(after["fitted"]["hurt_rows"], 40)
        self.assertTrue(RF.hurt_family("Hurt|0|RB") and RF.hurt_family("*H") and not RF.hurt_family("Out|0"))
        with self.assertRaises(SystemExit):
            RF.write_params(old + _zero_rows(), [], path=path, hurt=_hurt_rows(), only_hurt=True)

    def test_the_real_file_has_the_family(self):
        p = R.load_params()
        self.assertIn(R.ROOT_HURT, p["cells"])
        c = R.status_curve(R.ReturnModel(p), R.HURT)
        self.assertTrue(0.35 < c[0] < 0.6 and 0.55 < c[1] < 0.8, c)         # about 1 in 2, then 2 in 3
        # Fitted on rows with practice-only listings (cleared by Friday): about 2 in 5 of them.
        self.assertGreater(p["fitted"]["hurt_rows"], 1000)
        self.assertEqual(p["fitted"]["hurt_definition"], "left_early")


class TestTrainingRows(unittest.TestCase):
    """returns_fit.hurt_rows: the stand-in, dated by week W's report at the latest."""

    def rows(self, injuries, usage=None):
        import returns_fit as RF
        d = _season(usage or USAGE, injuries, weeks=range(1, 11))

        class L:
            raw = {2025: {"injuries": injuries}}

            def data(self, s):
                return d
        old = RF.CURRENT
        RF.CURRENT = 2026
        try:
            return [r for r in RF.hurt_rows(L(), 2025) if r["gsis"] == "A"]
        finally:
            RF.CURRENT = old

    def test_left_early_and_listed_next_week(self):
        rows = self.rows([_inj("A", 6, "Out", "Concussion")])
        r = next(r for r in rows if r["week"] == 6)
        self.assertTrue(r["left_early"])                        # 10% snaps in Week 5 against 60%
        self.assertEqual((r["status"], r["root"], r["body"], r["g"]), (R.HURT, R.ROOT_HURT, "concussion", 3))
        self.assertEqual(r["listed"], "Out")                    # kept for the splits, never a fit input
        self.assertNotIn("Out", r["keys"][0])

    def test_not_listed_on_the_next_report_is_not_a_row(self):
        self.assertEqual([r for r in self.rows([]) if r["week"] == 6], [])

    def test_a_practice_only_listing_is_a_row(self):
        """Cleared by Friday: on the report for practice only, no game status. nflverse leaves
        report_primary_injury blank then; the body part comes from practice_primary_injury. These
        rows were missing before the review (1 Dec 2026), which left only players with a game status."""
        prac = {**_inj("A", 6, "", ""), "practice_primary_injury": "Concussion", "practice_status": "Full Participation"}
        r = next(r for r in self.rows([prac]) if r["week"] == 6)
        self.assertEqual((r["listed"], r["body"], r["left_early"], r["g"]), ("None", "concussion", True, 3))
        # A practice listing that is not an injury (rest) is no row.
        rest = {**prac, "practice_primary_injury": "Not injury related - rest"}
        self.assertEqual([r for r in self.rows([rest]) if r["week"] == 6], [])

    def test_left_early_cut_at_three_quarters_of_his_usual_snaps(self):
        """Exactly 3/4 of his usual share is not leaving early; under it is. (A new listing keeps the
        row in either way, so the flag itself is what is tested.)"""
        def flag(share):
            usage = {"A": {w: (3, 15, .5) for w in (1, 2, 3, 4)} | {5: (2, 10, share), 6: (3, 15, .5)}, "X": USAGE["X"]}
            return next(r for r in self.rows([_inj("A", 6, "Questionable", "Knee")], usage) if r["week"] == 6)["left_early"]
        self.assertFalse(flag(.375))
        self.assertTrue(flag(.37))

    def test_neither_left_early_nor_new_is_no_row(self):
        """Full snaps and the same injury on both reports: a player carrying a known injury, not one
        hurt in the game just played. A new body part, or a first listing, is a row."""
        usage = {"A": {w: (3, 15, .6) for w in range(1, 7)}, "X": USAGE["X"]}
        same = [_inj("A", 5, "Questionable", "Knee"), _inj("A", 6, "Questionable", "Knee")]
        self.assertEqual([r for r in self.rows(same, usage) if r["week"] == 6], [])
        other = [_inj("A", 5, "Questionable", "Knee"), _inj("A", 6, "Questionable", "Concussion")]
        r = next(r for r in self.rows(other, usage) if r["week"] == 6)
        self.assertEqual((r["left_early"], r["new_listing"]), (False, True))

    def test_only_after_he_played_the_previous_game(self):
        """He missed Week 5: going into Week 6 he is in the 1+ games missed family, not this one."""
        usage = {"A": {w: (3, 15, .6) for w in (1, 2, 3, 4, 6)}, "X": USAGE["X"]}
        self.assertEqual([r for r in self.rows([_inj("A", 6, "Out", "Concussion")], usage) if r["week"] == 6], [])


class TestThisWeekAndCard(unittest.TestCase):
    """This week's number stays our mean x his chance of playing (the matrix: 0 for a left-over Out);
    the curve prices his later weeks from the next game on."""

    def test_this_week_is_the_matrix_number(self):
        """His next game is this week's: its number, its chance and its words are the matrix's (a
        left-over Out: 0), never the curve's 1 in 2 beside a 0 (review, 1 Dec 2026)."""
        ret = R.Returns(_ctx(), _params(), CONC)
        ros = {"value": 15.0, "weekly": {w: 15.0 for w in range(6, 18)}}
        new, note = waivers.returns_adjust(ret, _prof(), ros, 1.0, "A", 6, this_week=0.0)
        self.assertEqual(new["weekly"][6], 0.0)
        self.assertAlmostEqual(new["weekly"][7], 15.0, places=1)       # back by the game after: 1.0
        self.assertEqual(new["p_back"][6], 0.0)
        self.assertEqual(new["p_back"][7], 1.0)
        self.assertEqual((new["hurt"]["week"], new["hurt"]["now"]), (5, "Out"))
        self.assertIn("Hurt in Week 5's game (concussion), not yet on the week's injury report: Week 6 counts him "
                      "as Out until that report rules on him; almost all are back by Week 7", note)
        self.assertNotIn("play Week 6", note)
        # The matrix's chance when it is known (a Doubtful with some chance): that chance, that status.
        dbt = R.Returns(_ctx(), _params(), {"A": {"status": "Doubtful", "body": "Concussion"}})
        new, note = waivers.returns_adjust(dbt, _prof(), ros, 1.0, "A", 6, this_week=1.5, p_now=0.1)
        self.assertEqual((new["p_back"][6], new["weekly"][6], new["hurt"]["now"]), (0.1, 1.5, "Doubtful"))
        self.assertIn("Week 6 counts him as Doubtful", note)

    def test_this_week_left_to_the_curve_without_a_matrix_number(self):
        """No this-week number from the matrix (a caller that leaves it out): game 0 counts by the
        curve, and the words say so."""
        ret = R.Returns(_ctx(), _params(), CONC)
        ros = {"value": 15.0, "weekly": {w: 15.0 for w in range(6, 18)}}
        new, note = waivers.returns_adjust(ret, _prof(), ros, 1.0, "A", 6)
        self.assertEqual(new["p_back"][6], 0.5)
        self.assertNotIn("now", new["hurt"])
        self.assertIn("about 1 in 2 play Week 6, almost all are back by Week 7", note)

    def test_healthy_and_friday_out_are_unchanged(self):
        ret = R.Returns(_ctx(), _params(), {})
        self.assertIsNone(ret.adjust(_prof("X", 0.03, 0.16)))
        with_family = R.Returns(_ctx(INJ), _params(), {"A": {"status": "Out", "body": "Ankle"}})
        without = R.Returns(_ctx(INJ), _params(hurt=False), {"A": {"status": "Out", "body": "Ankle"}})
        self.assertEqual(with_family.adjust(_prof())["weekly"], without.adjust(_prof())["weekly"])


class TestReasonText(unittest.TestCase):
    def card(self, p_back, games=(13, 14), curve=(0.2, 0.55)):
        return {"ros": {"p_back": p_back, "absence_rule": {"source": "own_curve", "hurt": {
            "week": 12, "body": "concussion", "games": list(games), "curve": list(curve)}}}}

    def test_in_words(self):
        self.assertEqual([R.in_words(x) for x in (0.02, 0.2, 0.33, 0.5, 0.62, 0.97)],
                         ["almost none", "1 in 5", "1 in 3", "1 in 2", "3 in 5", "almost all"])

    def test_week_absence_says_what_is_known(self):
        p = self.card({13: 0.2, 14: 0.55, 15: 0.7})
        self.assertEqual(C.week_absence(p, 13), "Hurt in Week 12's game (concussion): about 1 in 5 play Week 13")
        self.assertIsNone(C.week_absence(p, 14))           # more likely than not: no "out" label
        q = self.card({13: 0.2, 14: 0.45})
        self.assertEqual(C.week_absence(q, 14), "Hurt in Week 12's game (concussion): about 2 in 5 are back by Week 14")
        # This week (Coming weeks' first column) reads the curve's first game.
        self.assertEqual(C.hurt_reason(p, 13), "Hurt in Week 12's game (concussion): about 1 in 5 play Week 13")
        # Anyone else: the old wording.
        self.assertEqual(C.week_absence({"ros": {"p_back": {14: 0.3}}}, 14), "Out: back about 30% by Week 14")

    def test_coming_weeks_this_week_column(self):
        """A starter hurt in last week's game, Out on Sleeper this week: Coming weeks still counts him
        missing this week (under even odds), with what is known instead of "Out"."""
        p = {**self.card({13: 0.2, 14: 0.55}), "injury": {"status": "Out"}}
        self.assertEqual(C._unavailable(p, 13, 13, False),
                         "Hurt in Week 12's game (concussion): about 1 in 5 play Week 13")
        q = {"ros": {"p_back": {14: 0.3}}, "injury": {"status": "Out"}}
        self.assertEqual(C._unavailable(q, 13, 13, False), C.AV.reason("Out"))
        # He played this week's game (the curve's first game is next week): not about this week.
        r = {**self.card({13: 1.0, 14: 0.2}, games=(14, 15)), "injury": {"status": "Out"}}
        self.assertIsNone(C.hurt_reason(r, 13))

    def test_this_week_priced_by_todays_status(self):
        """The curve's first game is this week and the matrix prices it (hurt.now): Coming weeks'
        first column says so, with no chance; the later weeks read p_back as before."""
        p = {"ros": {"p_back": {13: 0.0, 14: 0.68}, "absence_rule": {"source": "own_curve", "hurt": {
            "week": 12, "body": "concussion", "games": [13, 14], "curve": [0.5, 0.68], "now": "Out"}}},
             "injury": {"status": "Out"}}
        self.assertEqual(C._unavailable(p, 13, 13, False),
                         "Hurt in Week 12's game (concussion): counts as Out until the week's injury report rules")
        self.assertIsNone(C.week_absence(p, 14))
        self.assertEqual(R.hurt_text({"last_played": 12, "body": "concussion"}, [0.5, 0.68], [13, 14], "Out"),
                         "Hurt in Week 12's game (concussion), not yet on the week's injury report: Week 13 counts "
                         "him as Out until that report rules on him; about 2 in 3 are back by Week 14")
        self.assertEqual(R.about(0.97), "almost all")
        self.assertEqual(R.about(0.33), "about 1 in 3")

    def test_json_round_trip(self):
        p = self.card({13: 0.2, 14: 0.45})
        js = json.loads(json.dumps(p))
        self.assertEqual([C.week_absence(js, w) for w in (13, 14, 15)], [C.week_absence(p, w) for w in (13, 14, 15)])
        self.assertEqual(C.hurt_reason(js, 13), C.hurt_reason(p, 13))


class TestEveryView(unittest.TestCase):
    """On the fixture league (test_cards_absence's board, Week 12, the players hurt in this week's
    game): the card, the drop, the bid and the trade weeks are one number; a QB and a kicker in the
    same spot read the same family by status alone (waivers' fallback)."""

    @classmethod
    def setUpClass(cls):
        import test_cards_absence as TCA
        cls.TCA = TCA
        cls.b, cls.ctx, cls.by, cls.tw, cls.raw = TCA._board(
            {"11": ("Out", "Concussion"), "1": ("Out", "Concussion"), "10": ("Out", "Concussion")},
            qb_row=TCA._backup_qb, played=("11", "1", "10"))
        cls.model = R.ReturnModel(R.load_params())

    def curve(self, pos):
        return R.served_curve(self.model, {"status": R.HURT, "missed": 0, "ir_served": 0, "pos": pos,
                                           "body": "concussion"})

    def test_card_drop_bid_and_trades_agree(self):
        card = self.by["1"]
        self.assertEqual(card["ros"]["absence_rule"]["source"], "own_curve")
        self.assertTrue(card["ros"]["absence_rule"]["hurt"])
        drop = waivers.as_drop(self.ctx, card, self.TCA.WK)
        bid = waivers.lineup_entry(card, self.TCA.WK, waivers.team_byes(self.ctx, self.TCA.WK))["weekly"]
        L = self.TCA._later
        self.TCA._close(self, L(card["ros"]["weekly"]), L(drop["ros"]["weekly"]), "card vs drop")
        self.TCA._close(self, L(card["ros"]["weekly"]), L(bid), "card vs bid")
        self.TCA._close(self, L(card["ros"]["weekly"]), L(self.tw["1"]), "card vs trades")

    def test_a_qb_and_a_kicker_read_the_same_family(self):
        for pid, pos in (("1", self.by["1"]["pos"]), ("11", "QB"), ("10", "K")):
            ros = self.by[pid]["ros"]
            self.assertEqual(ros["p_back"][self.TCA.WK], 1.0, pid)               # he played this week
            self.assertEqual(ros["p_back"][13], round(self.curve(pos)[0], 2), pid)
            self.assertGreater(ros["p_back"][13], 0.1, pid)
            self.assertTrue(ros["absence_rule"].get("hurt"), pid)
            self.assertIn("Hurt in Week 12's game (concussion)", ros["absence_rule"]["note"], pid)
        self.assertEqual(self.by["11"]["ros"]["absence_rule"]["source"], "status_curve")
        self.TCA._close(self, self.TCA._later(self.by["11"]["ros"]["weekly"]), self.TCA._later(self.tw["11"]), "QB")
        self.TCA._close(self, self.TCA._later(self.by["10"]["ros"]["weekly"]), self.TCA._later(self.tw["10"]), "K")

    def test_next_game_this_week_card_chance_is_the_matrix_chance(self):
        """Not played this week yet (his next game is this week's, Strange on the Week 13 board): the
        card's chance for this week is the one its number uses, and the words give no other."""
        b, ctx, by, tw, raw = self.TCA._board({"1": ("Out", "Concussion"), "10": ("Out", "Concussion")},
                                              qb_row=self.TCA._backup_qb)
        wk = self.TCA.WK
        for pid in ("1", "10"):
            card, ros = by[pid], by[pid]["ros"]
            hurt = ros["absence_rule"]["hurt"]
            self.assertEqual(hurt["games"][0], wk, pid)
            self.assertEqual(hurt["now"], "Out", pid)
            self.assertEqual(ros["p_back"][wk], round(card["p_play"], 2), pid)
            self.assertNotEqual(ros["p_back"][wk], hurt["curve"][0], pid)
            self.assertIn(f"Week {wk} counts him as Out", ros["absence_rule"]["note"], pid)
            self.assertNotIn(f"play Week {wk}", ros["absence_rule"]["note"], pid)
            self.assertEqual(ros["p_back"][wk + 1], hurt["curve"][1], pid)

    def test_a_knee_after_the_game_is_read_as_before(self):
        b, ctx, by, tw, raw = self.TCA._board({"11": ("Out", "Knee")}, qb_row=self.TCA._backup_qb, played=("11",))
        ros = by["11"]["ros"]
        self.assertEqual(ros["p_back"][13], 0.0)
        self.assertNotIn("hurt", ros["absence_rule"])

    def test_json_round_trip_of_the_board(self):
        js = json.loads(json.dumps(self.b, default=str))
        for p in js["players"]:
            q = next(x for x in self.b["players"] if x["id"] == p["id"])
            self.assertEqual([C.week_absence(p, w) for w in range(13, 18)], [C.week_absence(q, w) for w in range(13, 18)])


if __name__ == "__main__":
    unittest.main()
