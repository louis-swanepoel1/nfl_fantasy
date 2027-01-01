"""Hurt in the game just played (Dec 2026, reports/returns.md, "Hurt in the game just played").

A live board between a player's game and the coming week's final injury report: he played his
team's latest game and Sleeper calls him Out or Doubtful. That status is left over from the game he
was hurt in (Strange, concussion in Week 12, Out on Sleeper on the Week 13 board), not the week's
ruling, whatever the injury and position. returns.HURT is its own family of cells
(returns.ROOT_HURT), read while the report has not ruled (returns.report_pending). Who reads it is
data: the table the fit writes into the parameter file (returns.HurtServed), one verdict for this
week's chance (on calibration) and one for his later weeks (on points), each with its numbers. A
player served for this week only keeps today's curve for his later weeks, never under this week's
chance (returns.week_only_curve). Once the report lists him (Out, Doubtful, Questionable, or
cleared) today's rules apply unchanged.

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
import protocol as P  # noqa: E402
import returns as R  # noqa: E402
import waivers  # noqa: E402
from test_returns import INJ, TEAM, USAGE, FakeCtx, TestFitAndCurve, _inj, _season, _zero_rows  # noqa: E402

EARLY = datetime(2026, 9, 1, 12, 0, tzinfo=timezone.utc)      # well before every fixture kickoff (13 Sep)


sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/assets_skip.py
from assets_skip import needs_assets  # noqa: E402  (private assets: skip with the reason when absent)


def _hurt_rows(n=40, pos="RB", body="concussion"):
    """Hurt-family training rows: half play the next game (g = 0), half the one after (g = 1)."""
    st = {"status": R.HURT, "missed": 0, "ir_served": 0, "pos": pos, "body": body}
    return [{"season": 2025, "week": 5, "keys": R.cell_keys(st), "root": R.cell_root(st),
             "fweeks": [5, 6, 7, 8, 9, 10, 11, 12, 13], "g": i % 2, "status": R.HURT, "missed": 0,
             "ir_served": 0, "pos": pos, "body": body} for i in range(n)]


# A served table as the fit writes it, with every kind of verdict: a concussion reads the family
# this week and later; a knee and an injury Sleeper doesn't name ("other": every injury's verdict)
# this week only; a foot is a group the table says no to; a kicker has no row (not fitted).
SERVED = {"week": {"other": True, "body": {"concussion": {"served": True}, "knee": {"served": True},
                                           "foot": {"served": False}},
                   "pos": {p: {"served": True} for p in ("QB", "RB", "WR", "TE")}},
          "later": {"body": ["concussion"]}}
KNEE = {"A": {"status": "Out", "body": "Knee"}}
FAMILY = [0.5, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]            # _hurt_rows: half play the next game
TODAY = [0.0, 0.25, 0.5, 0.75, 1.0, 1.0, 1.0, 1.0, 1.0]           # _zero_rows: Out, no game missed


def _params(hurt=True, served=SERVED):
    """served: the table (None: a parameter file written before the table existed)."""
    rows = TestFitAndCurve().rows() + _zero_rows() + (_hurt_rows() if hurt else [])
    out = {"cells": R.fit(rows, 2026, 2)["cells"],
           "lam": {"RB|carry_share": {"lam": 0.2}, "RB|share": {"lam": 0.2}}}
    if hurt and served is not None:
        out["hurt_served"] = served
    return out


def _two_status_params():
    """_params with a Doubtful cell of its own: back sooner than Out in the games after."""
    p = _params()
    cells = dict(p["cells"])
    out = cells["Out|0"]
    cells["Doubtful|0"] = {"p": [0.0, 0.6, 0.8, 0.9, 1.0, 1.0, 1.0, 1.0, 1.0], "n": list(out["n"])}
    return {**p, "cells": cells}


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

    def test_a_same_day_teams_final_report_rules_a_team_that_lists_nobody(self):
        """Final reports for a day's games come out together: a team whose report lists nobody with a
        status has ruled once any team playing that date has one."""
        ko = datetime(2026, 9, 13, 17, 0, tzinfo=timezone.utc)                 # Sunday 1pm ET
        late = datetime(2026, 9, 13, 20, 25, tzinfo=timezone.utc)              # Sunday 4:25pm ET
        mon = datetime(2026, 9, 15, 0, 15, tzinfo=timezone.utc)                # Monday 8:15pm ET
        now = ko - timedelta(hours=40)
        sun = self.rep({**_inj("Z", 6, "Questionable"), "team": "SUN"})
        self.assertFalse(R.report_pending(sun, TEAM, 6, now, ko, {TEAM: ko, "SUN": late}))
        self.assertTrue(R.report_pending(sun, TEAM, 6, now, ko, {TEAM: ko, "SUN": mon}))   # another day's report
        self.assertTrue(R.report_pending(sun, TEAM, 6, now, ko))                         # no slate: as before
        self.assertTrue(R.report_pending(self.rep(), TEAM, 6, now, ko, {TEAM: ko, "SUN": late}))

    def test_no_game_left_is_never_pending(self):
        self.assertFalse(R.report_pending(self.rep(), TEAM, None))
        self.assertFalse(R.report_pending(self.rep(), None, 6))


class TestState(unittest.TestCase):
    """Returns.state: HURT only after he played the latest game, with a status, before the report."""

    def state(self, live=CONC, injuries=(), now=EARLY, params=None):
        return R.Returns(_ctx(injuries, now), params or _params(), live).state("A", TEAM)

    def test_opponents_final_report_ends_the_hurt_state(self):
        """Returns.pending reads the same-day slate: his own team lists nobody, the opponent (same
        game, same date) has a game status, so the report has ruled and the Out is read as a ruling."""
        opp = {**_inj("Z", 6, "Questionable"), "team": "OPP"}
        self.assertEqual(self.state()["status"], R.HURT)
        st = self.state(injuries=[opp])
        self.assertTrue(st is None or st["status"] != R.HURT)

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

    def test_every_injury_the_table_serves_and_only_ruled_out_statuses(self):
        """Any injury, not one: the state follows the table. Each verdict rides on the state."""
        self.assertEqual(self.state()["hurt_served"], {"week": True, "later": True})          # a concussion
        knee = self.state(KNEE)
        self.assertEqual((knee["status"], knee["hurt_served"], knee["live_status"]),
                         (R.HURT, {"week": True, "later": False}, "Out"))
        # An injury Sleeper doesn't name (no body part): every injury's verdict ("other").
        unnamed = self.state({"A": {"status": "Doubtful", "body": None}})
        self.assertEqual((unnamed["status"], unnamed["body"], unnamed["hurt_served"]["week"]), (R.HURT, "unknown", True))
        # A group the table says no to keeps today's reading, as does everyone when it serves nobody.
        self.assertEqual(self.state({"A": {"status": "Out", "body": "Foot"}})["status"], "Out")
        nobody = {"week": {"other": False, "body": {}, "pos": {}}, "later": {"body": []}}
        self.assertEqual(self.state(params=_params(served=nobody))["status"], "Out")
        self.assertEqual(self.state(KNEE, params=_params(served=nobody))["status"], "Out")
        # Not a ruled-out status, a reserve list, or not an injury: never this state.
        self.assertIsNone(self.state({"A": {"status": "Questionable", "body": "Concussion"}}))
        self.assertEqual(self.state({"A": {"status": "IR", "body": "Concussion"}})["status"], "IR")
        self.assertIsNone(self.state({"A": {"status": "Out", "body": "Coach's Decision"}}))

    def test_a_file_with_no_table_serves_what_it_served(self):
        """A parameter file written before the table: concussions for their later weeks
        (returns.HURT_SERVED), nobody this week; every other injury as before."""
        old = _params(served=None)
        st = self.state(params=old)
        self.assertEqual((st["status"], st["hurt_served"]), (R.HURT, {"week": False, "later": True}))
        self.assertEqual(self.state(KNEE, params=old)["status"], "Out")
        self.assertEqual(R.HURT_SERVED, ("concussion",))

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
        self.assertEqual(ret.hurt_curve("A", TEAM, "QB", "Concussion"), FAMILY)      # served later: the family
        # A knee (this week only): the family's game 0, then the curve by status, never under it.
        self.assertEqual(ret.hurt_curve("A", TEAM, "QB", "Knee", status="Out"),
                         R.week_only_curve(FAMILY[0], R.status_curve(ret.model, "Out")))
        self.assertIsNone(ret.hurt_curve("A", TEAM, "QB", "Foot"))                   # the table says no
        # A QB whose chance this week the matrix capped (starter certainty): the later weeks are
        # joined at the chance this week uses, so they move no more than they must. A cap above the
        # family's game 0 changes nothing, and a player on the family's whole curve keeps it.
        today = R.status_curve(ret.model, "Out")
        self.assertEqual(ret.hurt_curve("A", TEAM, "QB", "Knee", status="Out", week_chance=0.2),
                         [0.2] + [max(0.2, x) for x in today[1:]])
        self.assertEqual(ret.hurt_curve("A", TEAM, "QB", "Knee", status="Out", week_chance=0.2)[1:], today[1:])
        self.assertEqual(ret.hurt_curve("A", TEAM, "QB", "Knee", status="Out", week_chance=0.9),
                         ret.hurt_curve("A", TEAM, "QB", "Knee", status="Out"))
        self.assertEqual(ret.hurt_curve("A", TEAM, "QB", "Concussion", week_chance=0.2), FAMILY)
        # A kicker: the family is not fitted on kickers, so no this-week verdict; a concussion keeps
        # the later-weeks reading it had (the pooled cell), anything else the curve by status.
        self.assertIsNone(ret.hurt_curve("A", TEAM, "K", "Knee"))
        self.assertEqual(ret.hurt_served("K", "Concussion"), {"week": False, "later": True})
        self.assertEqual(ret.hurt_curve("A", TEAM, "K", "Concussion"), FAMILY)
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


def _guard_int(g):
    """A guard read back from the JSON table has string season keys; the table writes the season as a number."""
    return None if g is None else {**g, "season": int(g["season"])}


class TestServedTable(unittest.TestCase):
    """Who reads the family is the fit's table, each verdict by its rule, never a list in code."""

    def test_hurt_served_reads_the_table(self):
        h = R.HurtServed(SERVED)
        self.assertTrue(h.week("TE", "knee") and h.week("QB", "concussion") and h.week("RB", "unknown"))
        self.assertFalse(h.week("TE", "foot"))                 # his injury group fails
        self.assertFalse(h.week("K", "knee"))                  # his position has no row
        self.assertEqual((h.later("concussion"), h.later("knee")), (True, False))
        self.assertEqual(h.flags("TE", "knee"), {"week": True, "later": False})
        self.assertIsNone(h.flags("TE", "foot"))
        # Both must pass: a served injury at an unserved position is not served.
        one = R.HurtServed({"week": {"other": True, "body": {"knee": {"served": True}},
                                     "pos": {"TE": {"served": False}, "WR": {"served": True}}}, "later": {"body": []}})
        self.assertEqual((one.week("TE", "knee"), one.week("WR", "knee")), (False, True))
        # A group the table has no row for takes every injury's verdict, whichever way it went.
        no_other = R.HurtServed({**SERVED, "week": {**SERVED["week"], "other": False}})
        self.assertEqual((no_other.week("RB", "unknown"), no_other.week("RB", "knee")), (False, True))
        # No table: the later-weeks set of an older file, and no this-week chance for anyone.
        none = R.HurtServed(None)
        self.assertEqual((none.week("TE", "concussion"), none.later("concussion"), none.later("knee")), (False, True, False))
        self.assertFalse(any(none.week(pos, body) for pos in ("QB", "RB", "WR", "TE") for body in ("knee", "unknown")))
        # Widening the later set is a change to the file alone.
        wide = R.HurtServed({**SERVED, "later": {"body": ["concussion", "knee"]}})
        self.assertEqual(wide.flags("TE", "knee"), {"week": True, "later": True})

    def test_the_curve_follows_the_verdicts(self):
        model = R.ReturnModel(_params())
        st = {"status": R.HURT, "missed": 0, "ir_served": 0, "pos": "RB", "body": "knee", "live_status": "Out"}
        self.assertEqual(model.curve(st), FAMILY)
        self.assertEqual(R.served_curve(model, {**st, "hurt_served": {"week": True, "later": True}}), FAMILY)
        self.assertEqual(R.served_curve(model, {**st, "hurt_served": {"week": False, "later": True}}), FAMILY)
        # This week only: the family's game 0, then today's curve, never under this week's chance.
        only = R.served_curve(model, {**st, "hurt_served": {"week": True, "later": False}})
        self.assertEqual(only, [0.5, 0.5, 0.5, 0.75, 1.0, 1.0, 1.0, 1.0, 1.0])
        self.assertEqual(only, R.week_only_curve(FAMILY[0], TODAY))
        self.assertEqual(only[3:], TODAY[3:])                                  # today's curve from where it is higher
        # A left-over Doubtful keeps the Doubtful curve for those weeks (cells of its own here: the
        # fixture rows have none, so Doubtful and Out would read the same pooled cell).
        two = R.ReturnModel(_two_status_params())
        out_c, dbt_c = two.curve({**st, "status": "Out"}), two.curve({**st, "status": "Doubtful"})
        self.assertNotEqual(out_c, dbt_c)
        week = {"week": True, "later": False}
        self.assertEqual(R.served_curve(two, {**st, "live_status": "Doubtful", "hurt_served": week}),
                         R.week_only_curve(two.curve(st)[0], dbt_c))
        self.assertEqual(R.served_curve(two, {**st, "live_status": "Out", "hurt_served": week}),
                         R.week_only_curve(two.curve(st)[0], out_c))
        # The fallback by status (a QB): the same, on the curve by status alone.
        ret = R.Returns(_ctx(), _two_status_params(), {})
        for status in ("Out", "Doubtful"):
            self.assertEqual(ret.hurt_curve("A", TEAM, "QB", "Knee", status=status),
                             R.week_only_curve(two.curve({**st, "pos": "QB"})[0], R.status_curve(two, status)), status)
        self.assertNotEqual(ret.hurt_curve("A", TEAM, "QB", "Knee", status="Out"),
                            ret.hurt_curve("A", TEAM, "QB", "Knee", status="Doubtful"))

    def test_the_chance_of_being_back_never_falls(self):
        """Whatever the two fitted curves say, on every card: game by game and week by week."""
        for p0 in (0.0, 0.2, 0.46, 0.9, 1.0):
            for today in (TODAY, [0.0, 0.24, 0.55, 0.68, 0.79, 0.88, 0.91, 0.94, 0.97], [0.0] * 9):
                c = R.week_only_curve(p0, today)
                self.assertEqual(c, sorted(c), (p0, today))
                self.assertEqual(c[0], p0)
                self.assertTrue(all(x >= t for x, t in zip(c[1:], today[1:])))
        ret = R.Returns(_ctx(), _params(), KNEE)
        back = ret.back_by_week(ret.state("A", TEAM), TEAM)
        self.assertEqual([back[w] for w in sorted(back)], sorted(back.values()))
        self.assertEqual([back[w] for w in (6, 7, 8, 9, 10)], [0.5, 0.5, 0.5, 0.75, 1.0])

    def test_the_rules_decide_the_table(self):
        """returns_fit: a verdict is its rule on the group's own numbers; under the row minimum a
        group takes every injury's verdict (this week) or none (later weeks)."""
        import returns_fit as RF

        def week(n, gain, z_now=None, past=None):
            return {"n": n, "played": 0.4, "said": 0.45, "today": {"brier": 0.4}, "family": {"brier": 0.4 - gain},
                    "vs_today": {"brier_gain": gain, "z": 3.0},
                    "by_season": {**{s: {"vs_today": {"z": z}} for s, z in (past or {}).items()},
                                  RF.CURRENT: {"vs_today": {"z": z_now}}}}
        self.assertTrue(RF.week_verdict(week(100, 0.15)))
        self.assertFalse(RF.week_verdict(week(100, -0.01)))                 # no better than today's 0
        # the season rule (owner, 24 Dec 2026; protocol.season_check): the season under way is one season
        self.assertTrue(RF.week_verdict(week(100, 0.15, z_now=-1.5)))       # mildly worse now: no veto
        self.assertTrue(RF.week_verdict(week(100, 0.15, z_now=-2.0)))       # exactly the cut does not block
        # one season clearly worse is remembered, not a veto (owner, 25 Dec 2026; protocol.season_guard); two block
        self.assertTrue(RF.week_verdict(week(100, 0.15, z_now=-2.1)))       # clearly worse on the season under way
        self.assertTrue(RF.week_verdict(week(100, 0.15, z_now=0.5, past={2023: -2.1})))    # or on a past season
        self.assertFalse(RF.week_verdict(week(100, 0.15, z_now=-2.1, past={2023: -2.1})))  # both: blocked
        self.assertTrue(RF.week_verdict(week(100, 0.15, z_now=0.5, past={2023: -1.9})))
        self.assertTrue(RF.week_verdict(week(100, 0.15, z_now=-0.9)))
        self.assertIsNone(RF.week_verdict(week(RF.SERVE_MIN_ROWS - 1, 0.15)))
        self.assertIsNone(RF.week_verdict(week(RF.SERVE_MIN_ROWS - 1, 0.15, z_now=-3.0)))
        later = lambda n, z, z_now=None, zs=None: {"n": n, "z": z, "z_now": z_now, "mae_base": 3.0, "mae_new": 3.1,  # noqa: E731
                                                    "pct": -1.0, **({"z_seasons": zs} if zs else {})}
        self.assertTrue(RF.later_verdict(later(80, -0.9)))
        self.assertFalse(RF.later_verdict(later(80, -1.1)))
        self.assertTrue(RF.later_verdict(later(80, 0.5, z_now=-1.2)))       # was a veto before 24 Dec 2026
        self.assertTrue(RF.later_verdict(later(80, 0.5, z_now=-1.5)))
        self.assertTrue(RF.later_verdict(later(80, 0.5, z_now=-2.1)))        # one season: a guard (25 Dec 2026)
        self.assertTrue(RF.later_verdict(later(80, 0.5, z_now=0.3, zs={2022: -2.1, RF.CURRENT: 0.3})))
        self.assertFalse(RF.later_verdict(later(80, 0.5, z_now=-2.2, zs={2022: -2.1, RF.CURRENT: -2.2})))   # two
        self.assertTrue(RF.later_verdict(later(80, 0.5, z_now=None, zs={2022: -1.4, 2024: None})))   # no current rows: no veto
        self.assertIsNone(RF.later_verdict(later(RF.SERVE_MIN_ROWS - 1, 2.0)))
        self.assertIsNone(RF.later_verdict(later(RF.SERVE_MIN_ROWS - 1, 2.0, z_now=-3.0)))
        res = {"stand_in": "left_early", "every_injury": week(500, 0.2),
               "by_body": {"knee": week(100, 0.15), "foot": week(100, -0.02), "other": week(5, -0.3)},
               "by_pos": {"TE": week(100, 0.1), "QB": week(100, -0.05), "K": week(3, 0.3)},
               "points_later": {"by_body": {"knee": later(80, -4.0), "trunk": later(80, 1.2),
                                            "concussion": later(80, -0.1), "illness": later(10, 3.0)}}}
        t = RF.hurt_served_table(res, ("concussion",))
        self.assertEqual({k: v["served"] for k, v in t["week"]["body"].items()}, {"knee": True, "foot": False, "other": True})
        self.assertEqual(t["week"]["body"]["other"]["judged"], "every injury")
        self.assertEqual({k: v["served"] for k, v in t["week"]["pos"].items()}, {"TE": True, "QB": False, "K": False})
        self.assertTrue(t["week"]["other"])
        # Later weeks: the adopted set is kept, and the table says what the rule alone would serve.
        self.assertEqual((t["later"]["body"], t["later"]["passes"]), (["concussion"], ["concussion", "trunk"]))
        self.assertEqual(RF.hurt_served_table(res, ("concussion",), later_by_rule=True)["later"]["body"],
                         ["concussion", "trunk"])
        h = R.HurtServed(t)
        self.assertEqual((h.flags("TE", "knee"), h.flags("QB", "knee"), h.flags("TE", "foot")),
                         ({"week": True, "later": False}, None, None))

    @needs_assets("data/returns_params.json")
    def test_the_real_table_is_what_its_rows_say(self):
        """data/returns_params.json: every verdict equals the rule applied to the numbers beside it."""
        import returns_fit as RF
        t = R.load_params()["hurt_served"]
        week = t["week"]
        self.assertGreaterEqual(week["every_injury"]["n"], 1000)
        self.assertEqual(week["other"], week["every_injury"]["served"])
        for group in ("body", "pos"):
            self.assertTrue(week[group])
            for k, r in week[group].items():
                if r["n"] < t["min_rows"]:
                    self.assertEqual((r["served"], r.get("judged")),
                                     (week["other"] if group == "body" else False, "every injury"), k)
                    continue
                g = P.season_guard(P.season_check(RF.season_zs(r)))
                want = r["brier_family"] < r["brier_today"] and g["state"] != "blocked"
                self.assertEqual(r["served"], want, k)
                self.assertEqual(r.get("guard"), _guard_int(g["guard"]) if want else None, k)   # one season remembered
        self.assertEqual(set(week["pos"]), set(RF.HURT_POS))
        later = t["later"]
        for k, r in later["table"].items():
            g = P.season_guard(P.season_check(RF.season_zs(r)))
            want = r["n"] >= t["min_rows"] and r["z"] >= -1 and g["state"] != "blocked"
            self.assertEqual(r["passes"], want, k)
            self.assertEqual(r.get("guard"), _guard_int(g["guard"]) if want else None, k)
        self.assertEqual(later["passes"], sorted(k for k, r in later["table"].items() if r["passes"]))
        self.assertTrue(set(later["body"]) <= set(later["passes"]))        # nothing served that fails the rule
        h = R.ReturnModel(R.load_params()).hurt
        self.assertEqual(h.later_body, set(later["body"]))
        self.assertEqual(h.week_pos, {k for k, r in week["pos"].items() if r["served"]})

    @needs_assets("data/returns_params.json")
    def test_qb_is_served_again_with_a_guard_on_2025(self):
        """Adopt and guard (25 Dec 2026, owner: "On, with a case-count guard"): this week's chance is
        served to QB, RB, WR and TE; QB with 2025 (z -2.57, its one clearly worse season) remembered
        beside 'served', written by returns_fit.py hurt-served, not by hand. K was never fitted. Two
        seasons under protocol.SEASON_BLOCK_Z still block; -1.9 is not one."""
        import returns_fit as RF
        t = R.load_params()["hurt_served"]
        h = R.HurtServed(t)
        self.assertEqual(h.week_pos, {"QB", "RB", "WR", "TE"})
        self.assertEqual(h.week_pos_off, set())
        self.assertTrue(h.week("QB", "ankle") and h.week("QB", "concussion"))
        self.assertFalse(h.week("K", "ankle"))
        self.assertTrue(h.week("RB", "ankle") and h.week("WR", "concussion") and h.week("TE", "knee"))
        # Both weeks follow the family for a QB as for a receiver: this week only for an ankle, this
        # week and later for a concussion (the later-weeks set).
        self.assertEqual(h.flags("QB", "ankle"), {"week": True, "later": False})
        self.assertEqual(h.flags("QB", "concussion"), {"week": True, "later": True})
        qb = t["week"]["pos"]["QB"]
        self.assertTrue(qb["served"])
        self.assertEqual(qb["guard"], {"season": 2025, "z": -2.57})
        self.assertEqual((qb["n"], qb["z"]), (90, 1.37))
        self.assertEqual([z for z in qb["z_seasons"].values() if z is not None and z < P.SEASON_BLOCK_Z], [-2.57])
        for pos in ("RB", "WR", "TE"):
            self.assertNotIn("guard", t["week"]["pos"][pos], pos)        # no season clearly worse: no guard
        block = {"n": 90, "vs_today": {"brier_gain": 0.0508, "z": 1.37},
                 "z_seasons": {"2021": 0.82, "2022": 0.5, "2023": 1.26, "2024": 1.88, "2025": -2.57, "2026": -0.24}}
        # The rule since 25 Dec 2026 (protocol.season_guard): 2025 alone is remembered, not a veto, so the
        # verdict serves QB with a guard on 2025, the table above as re-run by returns_fit.py hurt-served.
        self.assertIs(RF.week_verdict(block), True)
        self.assertEqual(RF.week_verdict_detail(block)["guard"], {"season": "2025", "z": -2.57})
        self.assertIs(RF.week_verdict({**block, "z_seasons": {**block["z_seasons"], "2025": -1.9}}), True)
        self.assertIs(RF.week_verdict({**block, "z_seasons": {**block["z_seasons"], "2022": -2.1}}), False)   # two
        self.assertIsNone(RF.week_verdict({**block, "n": RF.SERVE_MIN_ROWS - 1}))     # too few rows: no verdict

    def test_the_table_writes_the_remembered_season_beside_served(self):
        """hurt_served_table on synthetic blocks: one clearly worse season serves with 'guard' beside
        'served'; two block (no guard); none serves without one."""
        import returns_fit as RF

        def blk(zs, gain=0.05):
            return {"n": 90, "played": 0.27, "said": 0.40, "today": {"brier": 0.27}, "family": {"brier": 0.27 - gain},
                    "vs_today": {"brier_gain": gain, "z": 1.37},
                    "by_season": {s: {"vs_today": {"z": z}} for s, z in zs.items()}}
        ok = {2021: 0.8, 2022: 0.5, 2023: 1.3, 2024: 1.9, 2025: 0.4, 2026: -0.2}
        res = {"stand_in": "left_early", "every_injury": blk(ok), "by_body": {"knee": blk(ok)},
               "by_pos": {"QB": blk({**ok, 2025: -2.57}), "RB": blk(ok), "WR": blk({**ok, 2022: -2.1, 2025: -2.3})}}
        pos = RF.hurt_served_table(res)["week"]["pos"]
        self.assertEqual((pos["QB"]["served"], pos["QB"].get("guard")), (True, {"season": 2025, "z": -2.57}))
        self.assertEqual((pos["RB"]["served"], pos["RB"].get("guard")), (True, None))
        self.assertEqual((pos["WR"]["served"], pos["WR"].get("guard")), (False, None))

    def test_writing_the_table_moves_nothing_else(self):
        import returns_fit as RF
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        path = Path(d.name) / "returns_params.json"
        base = {k: v for k, v in _params(served=None).items()}
        text = json.dumps(base, separators=(",", ":"))
        path.write_text(text)
        RF.write_hurt_served(SERVED, path)
        out = path.read_text()
        self.assertTrue(out.startswith(text[:-1]))                          # the old file, then the table
        self.assertEqual(json.loads(out), {**base, "hurt_served": SERVED})
        RF.write_hurt_served({**SERVED, "later": {"body": ["concussion", "knee"]}}, path)     # a refresh
        again = json.loads(path.read_text())
        self.assertEqual({k: again[k] for k in base}, base)
        self.assertEqual(again["hurt_served"]["later"]["body"], ["concussion", "knee"])
        path.write_text(json.dumps(base, indent=1))                         # not this script's format
        with self.assertRaises(SystemExit):
            RF.write_hurt_served(SERVED, path)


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

    @needs_assets("data/returns_params.json")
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
        self.assertEqual(note, "Hurt in Week 5 (concussion), not ruled on yet: counts as Out in Week 6. 100% back by Week 7.")
        self.assertNotIn("play Week 6", note)
        # The matrix's chance when it is known (a Doubtful with some chance): that chance, that status.
        dbt = R.Returns(_ctx(), _params(), {"A": {"status": "Doubtful", "body": "Concussion"}})
        new, note = waivers.returns_adjust(dbt, _prof(), ros, 1.0, "A", 6, this_week=1.5, p_now=0.1)
        self.assertEqual((new["p_back"][6], new["weekly"][6], new["hurt"]["now"]), (0.1, 1.5, "Doubtful"))
        self.assertIn("counts as Doubtful in Week 6", note)

    def test_this_week_left_to_the_curve_without_a_matrix_number(self):
        """No this-week number from the matrix (a caller that leaves it out): game 0 counts by the
        curve, and the words say so."""
        ret = R.Returns(_ctx(), _params(), CONC)
        ros = {"value": 15.0, "weekly": {w: 15.0 for w in range(6, 18)}}
        new, note = waivers.returns_adjust(ret, _prof(), ros, 1.0, "A", 6)
        self.assertEqual(new["p_back"][6], 0.5)
        self.assertNotIn("now", new["hurt"])
        self.assertIn("50% to play Week 6. 100% back by Week 7.", note)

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

    def test_one_wording_for_a_chance(self):
        """A chance is a per cent from one helper wherever it is said (model.to_play, model.back_by): the
        "about 1 in 2" family of words is gone, so one number can't be worded two ways on a board."""
        import model
        self.assertEqual([model.to_play(0.4608), model.to_play(0.4608, 13), model.back_by(0.67, 15),
                          model.back_by(0.5, "the game after")],
                         ["46% to play", "46% to play Week 13", "67% back by Week 15", "50% back by the game after"])
        for mod, gone in ((R, ("in_words", "about", "FRACTIONS")), (C, ("odds_words",))):
            for name in gone:
                self.assertFalse(hasattr(mod, name), name)
        self.assertIs(R.to_play, model.to_play)       # the composers read the one helper, not a copy
        self.assertIs(R.back_by, model.back_by)

    def test_week_absence_says_what_is_known(self):
        p = self.card({13: 0.2, 14: 0.55, 15: 0.7})
        self.assertEqual(C.week_absence(p, 13), "Hurt in Week 12 (concussion): 20% to play Week 13")
        self.assertIsNone(C.week_absence(p, 14))           # more likely than not: no "out" label
        q = self.card({13: 0.2, 14: 0.45})
        self.assertEqual(C.week_absence(q, 14), "Hurt in Week 12 (concussion): 45% back by Week 14")
        # This week (Coming weeks' first column) reads the curve's first game.
        self.assertEqual(C.hurt_reason(p, 13), "Hurt in Week 12 (concussion): 20% to play Week 13")
        # Anyone else: the old wording.
        self.assertEqual(C.week_absence({"ros": {"p_back": {14: 0.3}}}, 14), "Out: 30% back by Week 14")
        # Under even odds: the per cent says which side of the line he is on (under a half counts him
        # missing). At a half or over he isn't missing, so no reason at all.
        r = self.card({13: 0.46, 14: 0.46, 15: 0.5})
        self.assertEqual(C.week_absence(r, 14), "Hurt in Week 12 (concussion): 46% back by Week 14")
        self.assertEqual(C.hurt_reason(r, 13, 0.46), "Hurt in Week 12 (concussion): 46% to play Week 13")
        self.assertIsNone(C.week_absence(r, 15))
        self.assertEqual(C.hurt_reason(r, 13, 0.5), "Hurt in Week 12 (concussion): 50% to play Week 13")
        self.assertEqual(C.hurt_reason(r, 13, 0.44), "Hurt in Week 12 (concussion): 44% to play Week 13")

    def test_a_chance_is_not_a_certainty(self):
        """coming.is_chance: which reasons state a chance. Future lineups says "can't play" only of
        the others (a bye, IR, ruled out)."""
        import future as F
        self.assertEqual([C.is_chance(x) for x in ("bye", "IR", "out", "doubtful", None, "Out: 24% back by Week 14",
                                                    "Hurt in Week 12 (knee): 46% back by Week 14")],
                         [False, False, False, False, False, True, True])
        hurt = "Hurt in Week 12 (knee): 46% back by Week 14"
        hole = {"slot": "TE", "id": None}

        def why(*bench):
            rows = [{"id": str(i), "name": n, "pos": "TE", "out": o} for i, (n, o) in enumerate(bench)]
            return F.suggestions(14, [hole], rows, set(), None, [])[0]["why"]
        self.assertEqual(why(("Cole Able", "bye")), "Able (bye) can't play")
        # A chance never leaves a slot empty (future.split_reason: it competes on its priced number),
        # so a hole names certainties only, all as "can't play" (Dec 2026: the "likelier out than in"
        # wording went with the 0.5 cut-off).
        self.assertEqual(F.split_reason(hurt), (None, hurt))
        self.assertEqual(F.split_reason("IR"), ("IR", None))
        self.assertEqual(why(("Cole Able", "IR"), ("Ed Cook", "out")), "Able (IR) and Cook (out) can't play")
        self.assertEqual(why(("Cole Able", "IR"), ("Dan Baker", "bye"), ("Ed Cook", "out")),
                         "Able (IR), Baker (bye) and Cook (out) can't play")
        self.assertEqual(F.suggestions(14, [hole], [], set(), None, [])[0]["why"], "Nobody on your roster can play it")

    def test_coming_weeks_this_week_column(self):
        """A starter hurt in last week's game, Out on Sleeper this week: Coming weeks still counts him
        missing this week (under even odds), with what is known instead of "Out"."""
        p = {**self.card({13: 0.2, 14: 0.55}), "injury": {"status": "Out"}}
        self.assertEqual(C._unavailable(p, 13, 13, False),
                         "Hurt in Week 12 (concussion): 20% to play Week 13")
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
                         "Hurt in Week 12 (concussion): counts as Out until the report rules")
        self.assertIsNone(C.week_absence(p, 14))
        self.assertEqual(R.hurt_text({"last_played": 12, "body": "concussion"}, [0.5, 0.68], [13, 14], "Out"),
                         "Hurt in Week 12 (concussion), not ruled on yet: counts as Out in Week 13. 68% back by Week 14.")

    def test_the_injury_in_words(self):
        self.assertEqual([R.body_words("trunk", "Chest"), R.body_words("knee", "Knee - MCL"), R.body_words("soft"),
                          R.body_words("trunk"), R.body_words("unknown"), R.body_words(None, None)],
                         ["chest", "knee - MCL", "soft tissue", "back or torso", "injury", "injury"])
        st = {"last_played": 12, "body": "trunk", "body_text": "Chest"}
        self.assertEqual(R.hurt_text(st, [0.48, 0.48], [13, 14], cautious=True),
                         "Hurt in Week 12 (chest), not ruled on yet: 48% to play Week 13. 48% back by Week 14.")
        card = self.card({13: 0.48, 14: 0.48})
        card["ros"]["absence_rule"]["hurt"].update(body="trunk", body_text="chest")
        self.assertEqual(C.week_absence(card, 14), "Hurt in Week 12 (chest): 48% back by Week 14")

    def test_the_note_fits_the_cap_whatever_the_injury_is_called(self):
        """Two sentences, 140 characters: what happened, his chance in the next game, one later-week
        number. A long injury word gives way (the source's words, then the group's), never a number."""
        import model
        long = "Right Hamstring - Grade Two Strain With Swelling Around The Knee And The Lower Leg As The Team Reported It On Monday"
        for st in ({"last_played": 12, "body": "knee", "body_text": "Knee - MCL"}, {"last_played": 12, "body": "soft", "body_text": long},
                   {"last_played": 12, "body": None, "body_text": long}, {"last_played": 9, "body": "unknown"}):
            for now in (None, "Doubtful"):
                for cautious in (False, True):
                    t = R.hurt_text(st, [0.46, 0.68], [13, 14], now, cautious)
                    self.assertLessEqual(len(t), model.SAY_MAX, t)
                    self.assertEqual(len(model._sentences(t)), 2, t)
                    self.assertTrue(t.endswith(" 68% back by Week 14."), t)                     # the later number stays
                    self.assertIn("counts as Doubtful in Week 13." if now else ": 46% to play Week 13.", t)
                    self.assertNotRegex(t, r"\d in \d|about|almost|cautious|Rest-of-season")
        self.assertEqual(R.hurt_text({"last_played": 12, "body": "knee", "body_text": "Knee - MCL"}, [0.46, 0.68], [13, 14]),
                         "Hurt in Week 12 (knee - MCL), not ruled on yet: 46% to play Week 13. 68% back by Week 14.")
        self.assertEqual(R.hurt_text({"last_played": 12, "body": "soft", "body_text": long}, [0.46, 0.68], [13, 14]),
                         "Hurt in Week 12 (soft tissue), not ruled on yet: 46% to play Week 13. 68% back by Week 14.")
        self.assertEqual(R.hurt_text({"last_played": 12, "body": None, "body_text": long}, [0.46, 0.68], [13, 14]),
                         "Hurt in Week 12 (injury), not ruled on yet: 46% to play Week 13. 68% back by Week 14.")

    def test_words_for_a_player_served_this_week_only(self):
        """Any injury: what is known for this week, and that his later weeks are the cautious curve,
        with the chance those weeks do use (never a second chance for the same game)."""
        st = {"last_played": 12, "body": "knee"}
        self.assertEqual(R.hurt_text(st, [0.46, 0.46], [13, 14], cautious=True),
                         "Hurt in Week 12 (knee), not ruled on yet: 46% to play Week 13. 46% back by Week 14.")
        self.assertEqual(R.hurt_text({"last_played": 12, "body": "soft"}, [0.38, 0.5], [13, 15], cautious=True),
                         "Hurt in Week 12 (soft tissue), not ruled on yet: 38% to play Week 13. 50% back by Week 15.")
        # Not hooked (this week is today's status): the status wording, as for anyone.
        self.assertIn("counts as Out in Week 13", R.hurt_text(st, [0.46, 0.46], [13, 14], "Out", cautious=True))
        # Through the card: a knee's note and the hurt block carry it; a concussion's don't.
        ros = {"value": 15.0, "weekly": {w: 15.0 for w in range(6, 18)}}
        new, note = waivers.returns_adjust(R.Returns(_ctx(), _params(), KNEE), _prof(), ros, 1.0, "A", 6,
                                           this_week=7.5, p_now=0.5, p_basis="hurt")
        self.assertTrue(new["hurt"]["cautious"])
        self.assertIn("(knee), not ruled on yet: 50% to play Week 6. 50% back by Week 7.", note)
        self.assertEqual([new["p_back"][w] for w in (6, 7, 8, 9, 10)], [0.5, 0.5, 0.5, 0.75, 1.0])
        self.assertEqual(waivers.hurt_note(new["hurt"]), note)     # one composer, no sentence about how value is counted
        conc, cnote = waivers.returns_adjust(R.Returns(_ctx(), _params(), CONC), _prof(), ros, 1.0, "A", 6,
                                             this_week=7.5, p_now=0.5, p_basis="hurt")
        self.assertNotIn("cautious", conc["hurt"])
        self.assertIn("50% to play Week 6. 100% back by Week 7.", cnote)

    def test_json_round_trip(self):
        p = self.card({13: 0.2, 14: 0.45})
        js = json.loads(json.dumps(p))
        self.assertEqual([C.week_absence(js, w) for w in (13, 14, 15)], [C.week_absence(p, w) for w in (13, 14, 15)])
        self.assertEqual(C.hurt_reason(js, 13), C.hurt_reason(p, 13))


@needs_assets("data/returns_params.json")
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

    def test_a_receiver_a_kicker_and_a_qb_read_the_family(self):
        """A receiver, a kicker and a QB read the family (a kicker and a QB by status alone, waivers'
        fallback). QB is served again (25 Dec 2026, owner: "On, with a case-count guard"), so a
        concussed QB follows the family's curve both weeks, as a receiver does."""
        for pid, pos in (("1", self.by["1"]["pos"]), ("10", "K"), ("11", "QB")):
            ros = self.by[pid]["ros"]
            self.assertEqual(ros["p_back"][self.TCA.WK], 1.0, pid)               # he played this week
            self.assertEqual(ros["p_back"][13], round(self.curve(pos)[0], 2), pid)
            self.assertGreater(ros["p_back"][13], 0.1, pid)
            self.assertTrue(ros["absence_rule"].get("hurt"), pid)
            self.assertIn("Hurt in Week 12 (concussion)", ros["absence_rule"]["note"], pid)
        qb, fam = self.by["11"]["ros"], self.curve("QB")
        self.assertEqual([qb["p_back"][w] for w in self.TCA.LATER], [round(fam[j], 2) for j in range(4)])
        self.assertGreater(qb["p_back"][13], R.status_curve(self.model, "Out")[0])     # not the Out curve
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
            self.assertIn(f"counts as Out in Week {wk}", ros["absence_rule"]["note"], pid)
            self.assertNotIn(f"play Week {wk}", ros["absence_rule"]["note"], pid)
            self.assertEqual(ros["p_back"][wk + 1], hurt["curve"][1], pid)

    def test_any_injury_after_the_game_reads_the_family_for_the_next_game(self):
        """A knee, a hamstring, an ankle (the real table): the next game by the family's game 0, the
        games after by today's curve, never under it; card and trades agree. A QB reads the same
        through the fallback by status (served this week since 25 Dec 2026; these groups are not in
        the later-weeks set, so his later weeks are today's Out curve joined at the family's game 0)."""
        served = R.HurtServed(R.load_params()["hurt_served"])
        for body in ("Knee", "Hamstring", "Ankle"):
            b, ctx, by, tw, raw = self.TCA._board({"11": ("Out", body), "1": ("Out", body)},
                                                  qb_row=self.TCA._backup_qb, played=("11", "1"))
            group = R.body_group(body)
            self.assertEqual(served.flags("QB", group), {"week": True, "later": False}, body)
            qb = by["11"]["ros"]
            out = R.status_curve(self.model, "Out")
            q0 = self.model.curve({"status": R.HURT, "missed": 0, "ir_served": 0, "pos": "QB", "body": group})[0]
            self.assertTrue(qb["absence_rule"]["hurt"], body)
            self.assertEqual((qb["p_back"][13], qb["p_back"][15], qb["p_back"][16]),
                             (round(q0, 2), round(max(q0, out[1]), 2), round(max(q0, out[2]), 2)), body)
            for pid, pos in (("1", "WR"),):
                ros = by[pid]["ros"]
                state = {"status": R.HURT, "missed": 0, "ir_served": 0, "pos": pos, "body": group}
                p0 = self.model.curve(state)[0]
                today = self.model.curve({**state, "status": "Out"})
                self.assertGreater(p0, 0.2, (body, pid))
                self.assertEqual(ros["p_back"][self.TCA.WK], 1.0, (body, pid))          # he played this week
                self.assertEqual(ros["p_back"][13], round(p0, 2), (body, pid))
                self.assertEqual(ros["p_back"][15], round(max(p0, today[1]), 2), (body, pid))   # Week 14 is a bye
                self.assertEqual(ros["p_back"][16], round(max(p0, today[2]), 2), (body, pid))
                back = [ros["p_back"][w] for w in sorted(ros["p_back"])][1:]
                self.assertEqual(back, sorted(back), (body, pid))                        # never falls
                hurt = ros["absence_rule"]["hurt"]
                self.assertTrue(hurt["cautious"], (body, pid))
                self.assertIn(f"Hurt in Week 12 ({R.BODY_WORDS.get(group, group)})", ros["absence_rule"]["note"])
                self.assertIn(f"{R.back_by(ros['p_back'][15], 15)}.", ros["absence_rule"]["note"])   # the cautious curve's number
                self.TCA._close(self, self.TCA._later(ros["weekly"]), self.TCA._later(tw[pid]), f"{body} {pid}")

    def test_json_round_trip_of_the_board(self):
        js = json.loads(json.dumps(self.b, default=str))
        for p in js["players"]:
            q = next(x for x in self.b["players"] if x["id"] == p["id"])
            self.assertEqual([C.week_absence(p, w) for w in range(13, 18)], [C.week_absence(q, w) for w in range(13, 18)])



@needs_assets("data/returns_params.json")
class TestOutCurveBothWeeks(unittest.TestCase):
    """Season rule round 4 (owner, 24 Dec 2026: "Out curve both weeks";
    reports/registry/season_rule_r4_20261224.jsonl): a position the fitted table judged for this
    week's chance and did not serve (week.pos[pos] with served false: QB) is not served the hurt
    family for later weeks either. A concussed QB, listed Out before the report, reads the
    status-only Out curve this week and every later week, so his chance never jumps from 0 this
    week to the family's next week. RB, WR and TE keep the family as before; a kicker (no week row)
    and a file with no table read what they read at ae5f17c2. Expected values are built here from
    the model's curves, not through HurtServed.later."""

    @classmethod
    def setUpClass(cls):
        import test_cards_absence as TCA
        cls.TCA = TCA
        cls.params = R.load_params()
        cls.model = R.ReturnModel(cls.params)
        cls.out = R.status_curve(cls.model, "Out")

    def family(self, pos, body="concussion"):
        return self.model.curve({"status": R.HURT, "missed": 0, "ir_served": 0, "pos": pos, "body": body})

    def test_a_position_not_served_this_week_reads_the_out_curve_this_week_and_later(self):
        """The rule is any position's (none is off today; QB was from 24 to 25 Dec 2026): a table that
        does not serve a position this week gives it no family later either, so a guard's "off" can
        never make its chance jump from 0 this week to the family's next week."""
        t = json.loads(json.dumps(self.params["hurt_served"]))
        t["week"]["pos"]["QB"]["served"] = False
        h = R.HurtServed(t)
        self.assertIn("concussion", t["later"]["body"])
        self.assertIsNone(h.flags("QB", "concussion"))
        self.assertFalse(h.later("concussion", "QB"))
        off = {**self.params, "hurt_served": t}
        self.assertIsNone(R.Returns(_ctx(), off, {}).hurt_curve("A", TEAM, "QB", "Concussion", status="Out"))

    def test_a_concussed_qb_follows_the_family_both_weeks_never_falling(self):
        """QB served again (25 Dec 2026): played this week's game, Out now, report not ruled: Week 13 is
        the family's game 0 and every later week its next games, the same curve an RB, WR or TE reads;
        never below this week's reading."""
        h = R.HurtServed(self.params["hurt_served"])
        self.assertEqual(h.flags("QB", "concussion"), {"week": True, "later": True})
        self.assertEqual(R.Returns(_ctx(), self.params, {}).hurt_curve("A", TEAM, "QB", "Concussion", status="Out",
                                                                      played_now=True) or self.family("QB"),
                         self.family("QB"))
        out, fam, L = self.out, self.family("QB"), self.TCA.LATER
        by = self.TCA._board({"11": ("Out", "Concussion")}, qb_row=self.TCA._backup_qb, played=("11",))[2]
        ros = by["11"]["ros"]
        self.assertTrue(ros["absence_rule"]["hurt"])
        self.assertIn("not ruled on yet", ros["absence_rule"]["note"])
        self.assertNotIn("is out", ros["absence_rule"]["note"].lower())
        for j, w in enumerate(L):                                     # Week 14 is AAA's bye
            self.assertEqual(ros["p_back"][w], round(fam[j], 2), w)
            self.assertGreaterEqual(fam[j], out[j], w)
        back = [ros["p_back"][w] for w in sorted(ros["p_back"]) if w > self.TCA.WK]
        self.assertEqual(back, sorted(back))                          # never falls from one game to the next

    def test_receivers_keep_the_family(self):
        h = R.HurtServed(self.params["hurt_served"])
        for pos in ("RB", "WR", "TE"):
            self.assertEqual(h.flags(pos, "concussion"), {"week": True, "later": True}, pos)
            st = {"status": R.HURT, "missed": 0, "ir_served": 0, "pos": pos, "body": "concussion",
                  "live_status": "Out", "hurt_served": h.flags(pos, "concussion")}
            self.assertEqual(R.served_curve(self.model, st), self.family(pos), pos)      # the family, whole
        ankle = h.flags("RB", "ankle")
        self.assertEqual(ankle, {"week": True, "later": False})
        st = {"status": R.HURT, "missed": 0, "ir_served": 0, "pos": "RB", "body": "ankle", "live_status": "Out",
              "hurt_served": ankle}
        today = self.model.curve({**st, "status": "Out"})
        self.assertEqual(R.served_curve(self.model, st), R.week_only_curve(self.family("RB", "ankle")[0], today))
        # The card: a WR concussed in this week's game reads the family's games from Week 13.
        by = self.TCA._board({"1": ("Out", "Concussion")}, qb_row=self.TCA._backup_qb, played=("1",))[2]
        ros, fam = by["1"]["ros"], self.family(by["1"]["pos"])
        self.assertTrue(ros["absence_rule"]["hurt"])
        for j, w in enumerate(self.TCA.LATER):
            self.assertEqual(ros["p_back"][w], round(fam[j], 2), w)

    def test_a_kicker_and_a_file_with_no_table_are_unchanged(self):
        h = R.HurtServed(self.params["hurt_served"])
        self.assertNotIn("K", self.params["hurt_served"]["week"]["pos"])
        self.assertEqual(h.flags("K", "concussion"), {"week": False, "later": True})
        self.assertIsNone(h.flags("K", "ankle"))
        ret = R.Returns(_ctx(), self.params, {})
        self.assertEqual(ret.hurt_curve("A", TEAM, "K", "Concussion", status="Out"), self.family("K"))
        self.assertIsNone(ret.hurt_curve("A", TEAM, "K", "Ankle", status="Out"))
        none = R.HurtServed(None)                                     # a file written before the table
        for pos in ("QB", "RB", "WR", "TE", "K", None):
            self.assertEqual(none.flags(pos, "concussion"), {"week": False, "later": True}, pos)
            self.assertIsNone(none.flags(pos, "ankle"), pos)
            self.assertIsNone(none.flags(pos, None), pos)

    def test_the_rule_follows_the_table(self):
        """Served this week again (a refit that lets QB back in): the family both weeks together."""
        t = json.loads(json.dumps(self.params["hurt_served"]))
        t["week"]["pos"]["QB"]["served"] = True
        h = R.HurtServed(t)
        self.assertEqual(h.flags("QB", "concussion"), {"week": True, "later": True})
        self.assertEqual(h.flags("QB", "ankle"), {"week": True, "later": False})
        t["week"]["pos"]["WR"]["served"] = False                     # any position, never a name in code
        self.assertIsNone(R.HurtServed(t).flags("WR", "concussion"))


if __name__ == "__main__":
    unittest.main()
