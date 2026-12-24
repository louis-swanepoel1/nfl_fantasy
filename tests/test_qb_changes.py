"""Offline tests for the league-wide QB-change alert (scripts/qb_changes.py).

Owner, 1 Dec 2026: "QB changes showing a change from and to the same player? Fix it." The card
listed a team whose backup had started last week and starts again as "Backup -> Backup", and
named the backup as the man ruled out. Synthetic teams only, through the real QB context
(qb_context.QBContext): the starter who is out, the backup who keeps the job, a real change, a
benching, and what Sleeper's own depth chart says.

    python -m unittest tests.test_qb_changes -v
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import qb_changes as QC  # noqa: E402
import qb_context as Q  # noqa: E402
from test_qb_context import KO, S, game, league_games, make  # noqa: E402

W = 8
STAR, BACK, THIRD = "00-STAR", "00-BACK", "00-THRD"
NAMES = {STAR: "Sam Star", BACK: "Ben Backup Jr.", THIRD: "Tom Third", "00-BBB": "Bee Qb", "00-CCC": "Cee Qb", "00-DDD": "Dee Qb"}
SNAP = "2026-10-01T10:00:00Z"


def chart(*order, team="AAA", when=SNAP):
    return [(when, team, g, NAMES[g], i + 1) for i, g in enumerate(order)]


def ctx(starters, order=(STAR, BACK, THIRD), out=None):
    """Team AAA: `starters` = who started Weeks 1..7 (a gsis each); `out` = {gsis: report status}."""
    games = league_games(range(1, W))
    for w, g in enumerate(starters, start=1):
        games[(S, w, "AAA")] = game(g)
    inj = {S: [{"week": str(W), "team": "AAA", "gsis_id": g, "report_status": st} for g, st in (out or {}).items()]}
    return make(games, {S: chart(*order)}, inj, names=NAMES)


def week(c):
    return {t: c.team_week(t, S, W) for t in ("AAA", "BBB", "CCC", "DDD")}


def same_man(a, b):
    from sources import norm_name
    return bool(a and b and norm_name(a) == norm_name(b))


def no_same_man(test, rows):
    """The rule itself: no row, anywhere in it, has the same player on both sides."""
    for r in rows:
        test.assertFalse(same_man(r["old"], r["new"]), r)
        test.assertNotRegex(r["text"], r"(\b\w+\b) (?:->|→|in for|starts for) \1\b", r["text"])
        if r["kind"] == "check news":
            test.assertIsNone(r["old"], r)
            test.assertFalse(r["change"], r)
            test.assertFalse(same_man(r["sleeper_qb1"], r["new"]), r)
            test.assertNotIn("in for", r["text"])
        else:
            test.assertTrue(r["change"], r)
            test.assertTrue(r["old"] and r["new"], r)


class Skipped(unittest.TestCase):
    """qb_context says who it passed over and on what basis; it never changes who starts."""

    def test_the_starter_ruled_out_is_named(self):
        c = ctx([STAR] * 6 + [BACK], out={STAR: "Out"})
        self.assertEqual(c.expected_starter("AAA", S, W), (BACK, "injury report"))
        self.assertEqual(c.skipped("AAA", S, W), [{"gsis": STAR, "name": "Sam Star", "status": "Out"}])
        self.assertEqual(c.team_week("AAA", S, W)["skipped"], c.skipped("AAA", S, W))

    def test_nobody_when_the_chart_decides(self):
        c = ctx([STAR] * 7)
        self.assertEqual(c.skipped("AAA", S, W), [])                       # QB1 starts
        c = ctx([BACK] * 7, order=(STAR, BACK), out={BACK: "Out"})          # a backup's listing is not a skip
        self.assertEqual(c.expected_starter("AAA", S, W), (STAR, "depth chart"))
        self.assertEqual(c.skipped("AAA", S, W), [])

    def test_two_ruled_out_in_chart_order(self):
        c = ctx([STAR] * 7, out={STAR: "IR", BACK: "Doubtful"})
        self.assertEqual(c.expected_starter("AAA", S, W), (THIRD, "injury report"))
        self.assertEqual([(x["name"], x["status"]) for x in c.skipped("AAA", S, W)],
                         [("Sam Star", "IR"), ("Ben Backup Jr.", "Doubtful")])

    def test_no_chart_the_last_game_s_starter_ruled_out(self):
        games = league_games(range(1, W))
        for w in range(1, W):
            games[(S, w, "AAA")] = {**game(STAR, db=30), **game(BACK, db=5)}
        inj = {S: [{"week": str(W), "team": "AAA", "gsis_id": STAR, "report_status": "Out"}]}
        c = make(games, injuries=inj, names=NAMES)
        self.assertEqual(c.expected_starter("AAA", S, W), (BACK, "injury report"))
        self.assertEqual([x["name"] for x in c.skipped("AAA", S, W)], ["Sam Star"])
        self.assertEqual(make(games, names=NAMES).skipped("AAA", S, W), [])   # healthy: "last game", nobody skipped

    def test_a_lagging_weekly_chart_overruled_names_nobody(self):
        games = league_games(range(1, W))
        for w in range(1, W):
            games[(S, w, "AAA")] = game(BACK)
        c = make(games, {S: [(W, "AAA", STAR, "Sam Star", 1), (W, "AAA", BACK, "Ben Backup Jr.", 2)]}, names=NAMES)
        self.assertEqual(c.expected_starter("AAA", S, W), (BACK, "last game"))
        self.assertEqual(c.skipped("AAA", S, W), [])

    def test_the_view_follows_sleeper_s_live_status(self):
        c = ctx([STAR] * 7)
        self.assertEqual(c.skipped("AAA", S, W), [])
        Q.apply_live_status(c, S, W, {STAR: "Out"})
        self.assertEqual([(x["name"], x["status"]) for x in c.skipped("AAA", S, W)], [("Sam Star", "Out")])

    def test_team_week_is_otherwise_what_it_was(self):
        """Every other key of the team week comes from the same calls as before: the starter and
        the rest are identical with the view removed (the all-seasons proof is in the report)."""
        for c in (ctx([STAR] * 7), ctx([STAR] * 6 + [BACK], out={STAR: "Out"}), ctx([STAR] * 7, out={STAR: "IR", BACK: "Out"})):
            tw = c.team_week("AAA", S, W)
            g, source = c._expected_starter("AAA", S, W)
            self.assertEqual((tw["starter_gsis"], tw["source"]), (g, source))
            self.assertEqual(sorted(set(tw) - {"skipped", "listed"}), sorted(
                ["starter", "starter_gsis", "source", "new_qb", "starts_last6", "prev_starter", "qb_quality", "qb_epa",
                 "qb_dropbacks", "quality_delta", "epa_delta", "qb_form", "qb_form_pts", "form_games"]))


class SameStarter(unittest.TestCase):
    """The owner's case: the starter is out, the backup started last week and starts again."""

    def setUp(self):
        self.c = ctx([STAR] * 5 + [BACK, BACK], out={STAR: "Out"})
        self.qbc = week(self.c)

    def test_it_is_not_a_change(self):
        tw = self.qbc["AAA"]
        self.assertEqual((tw["starter"], tw["prev_starter"], tw["source"]), ("Ben Backup Jr.", "Ben Backup Jr.", "injury report"))
        self.assertEqual(QC.league_rows(self.qbc, []), [])                                       # nothing to say

    def test_no_row_when_sleeper_s_qb1_is_the_man_ruled_out(self):
        # Sleeper still lists the injured starter first: that is not a disagreement.
        self.assertEqual(QC.league_rows(self.qbc, [], sleeper_qb1={"AAA": "Sam Star"}), [])
        # ... whatever ruled him out: IR, PUP, suspended, not with the team.
        for st in ("IR", "PUP", "Sus", "NA", "DNR"):
            qbc = week(ctx([STAR] * 5 + [BACK, BACK], out={STAR: st}))
            self.assertEqual(QC.league_rows(qbc, [], sleeper_qb1={"AAA": "Sam Star"}), [], st)

    def test_sleeper_s_own_status_drops_its_qb1(self):
        # The nflverse report hasn't caught up; Sleeper's own status rules its QB1 out.
        sp = {"1": {"position": "QB", "team": "AAA", "depth_chart_order": 1, "full_name": "Sam Star", "injury_status": "Out"},
              "2": {"position": "QB", "team": "AAA", "depth_chart_order": 2, "full_name": "Ben Backup Jr."},
              "3": {"position": "QB", "team": "BBB", "depth_chart_order": 1, "full_name": "Bee Qb", "injury_status": "Questionable"},
              "4": {"position": "QB", "team": "CCC", "depth_chart_order": 1, "full_name": "Cee Qb", "status": "Injured Reserve"},
              "5": {"position": "QB", "team": "DDD", "depth_chart_order": 1, "full_name": "Dee Qb", "injury_status": "Doubtful"}}
        self.assertEqual(QC.sleeper_qb1(sp, lambda t: t), {"BBB": "Bee Qb", "DDD": "Dee Qb"})
        qbc = week(ctx([STAR] * 5 + [BACK, BACK]))
        qbc["AAA"].update(starter="Ben Backup Jr.", prev_starter="Ben Backup Jr.", source="depth chart", skipped=[])
        self.assertEqual(QC.league_rows(qbc, [], sleeper_qb1=QC.sleeper_qb1(sp, lambda t: t)), [])

    def test_a_real_disagreement_is_a_check_never_a_change(self):
        rows = QC.rows(self.qbc, [{"id": "m", "name": "My Receiver", "pos": "WR", "team": "AAA"}],
                       sleeper_qb1={"AAA": "Tom Third"})
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertEqual((r["kind"], r["change"], r["old"], r["new"], r["sleeper_qb1"]),
                         ("check news", False, None, "Ben Backup Jr.", "Tom Third"))
        self.assertEqual(r["text"], "AAA: Sleeper lists Third first; we expect Backup (2 starts in last 6)")
        self.assertEqual(r["note"], "Sleeper lists Third first; we expect Backup (2 starts in last 6)")
        self.assertEqual([m["name"] for m in r["mine"]], ["My Receiver"])                  # what worked is kept
        self.assertNotIn("free_agents", r)                                                 # not listed (owner, 3 Dec 2026)
        no_same_man(self, rows)

    def test_a_doubtful_qb1_is_a_check_with_his_listing(self):
        # Doubtful is expected out but not ruled out (status.py): Sleeper listing him first is worth a look.
        qbc = week(ctx([STAR] * 5 + [BACK, BACK], out={STAR: "Doubtful"}))
        rows = QC.league_rows(qbc, [], sleeper_qb1={"AAA": "Sam Star"})
        self.assertEqual([r["text"] for r in rows],
                         ["AAA: Sleeper lists Star first (Doubtful); we expect Backup (2 starts in last 6)"])
        no_same_man(self, rows)

    def test_the_reason_never_names_the_starter_as_the_man_ruled_out(self):
        rows = QC.league_rows(self.qbc, [], sleeper_qb1={"AAA": "Tom Third"})
        self.assertEqual(rows[0]["source"], "Sam Star Out (injury report)")
        self.assertEqual(rows[0]["out"], [{"name": "Sam Star", "status": "Out", "basis": "injury report"}])
        self.assertNotIn("Backup", rows[0]["source"])

    def test_a_suffix_is_not_a_disagreement(self):
        self.assertEqual(QC.league_rows(self.qbc, [], sleeper_qb1={"AAA": "Ben Backup"}), [])


class RealChange(unittest.TestCase):
    def test_the_starter_out_this_week(self):
        qbc = week(ctx([STAR] * 7, out={STAR: "Out"}))
        rows = QC.league_rows(qbc, [], sleeper_qb1={"AAA": "Sam Star"})         # Sleeper's QB1 is the man out: no extra note
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertEqual((r["change"], r["kind"], r["old"], r["new"]), (True, "first start", "Sam Star", "Ben Backup Jr."))
        self.assertEqual(r["source"], "Sam Star Out (injury report)")
        self.assertEqual(r["why"], "Star Out")
        self.assertEqual(r["starts_last6"], 0)
        self.assertEqual(r["text"], "AAA: Backup in for Star; Star Out; 0 starts in last 6")
        self.assertEqual(r["note"], "Star Out; 0 starts in last 6")
        no_same_man(self, rows)

    def test_the_reason_names_the_qb_ruled_out_not_last_game_s_starter(self):
        # QB1 is out; a third man started last week; the chart's next man starts now.
        qbc = week(ctx([STAR] * 6 + [THIRD], out={STAR: "Out"}))
        r = QC.league_rows(qbc, [])[0]
        self.assertEqual((r["old"], r["new"]), ("Tom Third", "Ben Backup Jr."))
        self.assertEqual(r["source"], "Sam Star Out (injury report)")           # not "Tom Third ruled out"
        self.assertNotIn("Third", r["source"])
        self.assertEqual(r["why"], "Star Out, Backup next on the depth chart")
        self.assertEqual(r["text"], "AAA: Backup in for Third; Star Out, Backup next on the depth chart; 0 starts in last 6")

    def test_sleeper_s_status_is_the_basis_when_it_moved_first(self):
        c = ctx([STAR] * 7)
        ch = Q.apply_live_status(c, S, W, {STAR: "Out"})
        live = {"AAA": [{**x, "name": "Sam Star", "team": "AAA"} for x in ch]}
        r = QC.league_rows(week(c), [], live_changes=live)[0]
        self.assertEqual(r["source"], "Sam Star Out on Sleeper (not on the report yet)")
        self.assertEqual(r["out"], [{"name": "Sam Star", "status": "Out", "basis": "Sleeper"}])
        self.assertEqual(r["text"], "AAA: Backup in for Star; Star Out (Sleeper); 0 starts in last 6")

    def test_a_return_or_a_benching_is_the_depth_chart(self):
        # The starter is back: the backup started the last two, nobody is ruled out.
        qbc = week(ctx([STAR] * 5 + [BACK, BACK]))
        r = QC.league_rows(qbc, [])[0]
        self.assertEqual((r["kind"], r["old"], r["new"]), ("back as starter", "Ben Backup Jr.", "Sam Star"))
        self.assertEqual((r["source"], r["why"], r["out"]), ("nflverse depth chart", "depth chart", []))
        self.assertEqual(r["text"], "AAA: Star in for Backup; depth chart; 4 starts in last 6")
        # A benching: the chart now has the backup first, the old starter healthy.
        qbc = week(ctx([STAR] * 7, order=(BACK, STAR)))
        r = QC.league_rows(qbc, [])[0]
        self.assertEqual(r["text"], "AAA: Backup in for Star; depth chart; 0 starts in last 6")

    def test_a_change_sleeper_disagrees_with_says_so(self):
        qbc = week(ctx([STAR] * 7, out={STAR: "Out"}))
        r = QC.league_rows(qbc, [], sleeper_qb1={"AAA": "Tom Third"})[0]
        self.assertTrue(r["change"])
        self.assertEqual(r["text"], "AAA: Backup in for Star; Star Out; 0 starts in last 6; Sleeper lists Third first")

    def test_one_start_is_singular(self):
        qbc = week(ctx([STAR] * 4 + [BACK] + [STAR, STAR], out={STAR: "Out"}))
        self.assertIn("; 1 start in last 6", QC.league_rows(qbc, [])[0]["text"])

    def test_a_team_week_without_the_view_keeps_the_old_reading(self):
        # An older caller's team week (no "skipped"): a change on the report names last game's starter.
        q = {"AAA": {"starter": "Ben Backup Jr.", "prev_starter": "Sam Star", "source": "injury report", "starts_last6": 0}}
        r = QC.league_rows(q, [])[0]
        self.assertEqual(r["source"], "Sam Star ruled out (injury report)")
        # ... and the same starter names nobody.
        q = {"AAA": {"starter": "Ben Backup Jr.", "prev_starter": "Ben Backup Jr.", "source": "injury report", "starts_last6": 2}}
        r = QC.league_rows(q, [], sleeper_qb1={"AAA": "Tom Third"})[0]
        self.assertEqual((r["source"], r["out"]), ("injury report", []))


class LastGamesStarter(unittest.TestCase):
    """The new starter is the chart's QB1 (back, or promoted) and last game's starter is listed
    (review, 2 Dec 2026). He is named as out only when he is listed Out or Doubtful himself, by the
    report or by Sleeper; the line no longer stops naming him once the report confirms it, and a
    Questionable one is not called out."""

    def ctx(self, report=None):
        return ctx([STAR] * 5 + [BACK, BACK], order=(STAR, BACK), out=report)       # the backup started the last two

    def row(self, c, sleeper=None):
        ch = Q.apply_live_status(c, S, W, sleeper or {})
        live = {"AAA": [{**x, "name": NAMES[x["gsis"]], "team": "AAA"} for x in ch]}
        rows = QC.league_rows(week(c), [], live_changes=live)
        no_same_man(self, rows)
        return rows[0]

    def test_out_on_sleeper_before_the_report(self):
        r = self.row(self.ctx(), {BACK: "Out"})
        self.assertEqual(r["text"], "AAA: Star in for Backup; Backup Out (Sleeper); 4 starts in last 6")
        self.assertEqual(r["out"], [{"name": "Ben Backup Jr.", "status": "Out", "basis": "Sleeper"}])

    def test_out_on_the_report_still_names_him(self):
        # Before: "depth chart; 4 starts in last 6" as soon as the report listed him too.
        for sleeper in ({BACK: "Out"}, {}):
            r = self.row(self.ctx({BACK: "Out"}), sleeper)
            self.assertEqual(r["text"], "AAA: Star in for Backup; Backup Out; 4 starts in last 6")
            self.assertEqual(r["out"], [{"name": "Ben Backup Jr.", "status": "Out", "basis": "injury report"}])
            self.assertEqual(r["source"], "Ben Backup Jr. Out (injury report)")
        r = self.row(self.ctx({BACK: "Doubtful"}))
        self.assertEqual(r["why"], "Backup Doubtful")
        # The report had him Questionable, Sleeper now Out: Sleeper is the basis, the report's word kept.
        r = self.row(self.ctx({BACK: "Questionable"}), {BACK: "Out"})
        self.assertEqual((r["why"], r["source"]), ("Backup Out (Sleeper)", "Ben Backup Jr. Out on Sleeper (report: Questionable)"))

    def test_questionable_is_not_out(self):
        # Before: "Backup Questionable (Sleeper)", with him in row["out"]; the chart is the basis.
        for c, sleeper in ((self.ctx(), {BACK: "Questionable"}), (self.ctx({BACK: "Questionable"}), {}), (self.ctx(), {})):
            r = self.row(c, sleeper)
            self.assertEqual(r["text"], "AAA: Star in for Backup; depth chart; 4 starts in last 6")
            self.assertEqual((r["why"], r["out"], r["source"]), ("depth chart", [], "nflverse depth chart"))

    def test_off_the_chart_and_out_on_sleeper_only(self):
        # Last game's starter is gone from the nflverse chart and only Sleeper has him Out: the
        # listed view still knows him, from the last game.
        r = self.row(ctx([STAR] * 7, order=(BACK, THIRD)), {STAR: "Out"})
        self.assertEqual(r["text"], "AAA: Backup in for Star; Star Out (Sleeper); 0 starts in last 6")

    def test_the_listed_view(self):
        c = self.ctx({BACK: "Questionable", THIRD: "Out"})                     # Third: not on this chart, didn't play
        self.assertEqual(c.listed("AAA", S, W), [{"gsis": BACK, "name": "Ben Backup Jr.", "status": "Questionable"},
                                                 {"gsis": THIRD, "name": "Tom Third", "status": "Out"}])   # on its report
        self.assertEqual(c.listed("BBB", S, W), [])                           # another team's report is not this team's
        self.assertEqual(c.team_week("AAA", S, W)["listed"], c.listed("AAA", S, W))
        Q.apply_live_status(c, S, W, {STAR: "Doubtful", BACK: "Out"})
        self.assertEqual([(x["name"], x["status"]) for x in c.listed("AAA", S, W)],
                         [("Sam Star", "Doubtful"), ("Ben Backup Jr.", "Out"), ("Tom Third", "Out")])   # chart order, then the
        #                                                                 report's other QBs; Sleeper's more serious word counts
        # No chart: last game's QBs.
        games = league_games(range(1, W))
        for w in range(1, W):
            games[(S, w, "AAA")] = game(STAR)
        c = make(games, None, {S: [{"week": str(W), "team": "AAA", "gsis_id": STAR, "report_status": "Out"}]}, names=NAMES)
        self.assertEqual([x["name"] for x in c.listed("AAA", S, W)], ["Sam Star"])
        self.assertEqual(self.ctx().listed("AAA", S, W), [])

    def test_an_older_team_week_reads_sleeper_s_change(self):
        q = {"AAA": {"starter": "Sam Star", "prev_starter": "Ben Backup Jr.", "source": "depth chart", "starts_last6": 4, "skipped": []}}
        live = lambda st: {"AAA": [{"name": "Ben Backup Jr.", "sleeper": st, "report": None}]}   # noqa: E731
        self.assertEqual(QC.league_rows(q, [], live_changes=live("Out"))[0]["why"], "Backup Out (Sleeper)")
        self.assertEqual(QC.league_rows(q, [], live_changes=live("Questionable"))[0]["why"], "depth chart")


class SleepersChart(unittest.TestCase):
    """What Sleeper's own depth chart adds: its QB1 when he isn't ruled out by anyone (a check, or a
    note on a change), and on a change its next man when its QB1 is ruled out."""
    SP = {"1": {"position": "QB", "team": "AAA", "depth_chart_order": 1, "full_name": "Sam Star", "injury_status": "Out"},
          "2": {"position": "QB", "team": "AAA", "depth_chart_order": 2, "full_name": "Tom Third"},
          "3": {"position": "QB", "team": "AAA", "depth_chart_order": 3, "full_name": "Ben Backup Jr."},
          "4": {"position": "QB", "team": "BBB", "depth_chart_order": 2, "full_name": "Bee Two", "status": "Injured Reserve"},
          "5": {"position": "QB", "team": "BBB", "depth_chart_order": 1, "full_name": "Bee Qb"},
          "6": {"position": "WR", "team": "BBB", "depth_chart_order": 1, "full_name": "Not A Qb"}}

    def test_the_chart_without_those_sleeper_ruled_out(self):
        s = QC.sleeper_qb1(self.SP, lambda t: t)
        self.assertEqual(s, {"BBB": "Bee Qb"})                                  # AAA's QB1 is out: no QB1 for it
        self.assertEqual(s.order, {"AAA": ["Tom Third", "Ben Backup Jr."], "BBB": ["Bee Qb"]})

    def test_a_change_notes_sleeper_s_next_man(self):
        # QB1 out; a third man started last week and is next on Sleeper's chart; ours is the nflverse chart's next.
        qbc = week(ctx([STAR] * 6 + [THIRD], out={STAR: "Out"}))
        r = QC.league_rows(qbc, [], sleeper_qb1=QC.sleeper_qb1(self.SP, lambda t: t))[0]
        self.assertEqual((r["old"], r["new"], r["sleeper_qb1"], r["sleeper_next"]), ("Tom Third", "Ben Backup Jr.", None, "Tom Third"))
        self.assertEqual(r["text"], "AAA: Backup in for Third; Star Out, Backup next on the depth chart; 0 starts in last 6; "
                                    "Sleeper lists Third next")
        no_same_man(self, [r])
        # Sleeper's next man is ours: nothing to add.
        sp = {**self.SP, "2": {**self.SP["2"], "depth_chart_order": 4}}
        r = QC.league_rows(qbc, [], sleeper_qb1=QC.sleeper_qb1(sp, lambda t: t))[0]
        self.assertEqual((r["sleeper_next"], r["text"]),
                         (None, "AAA: Backup in for Third; Star Out, Backup next on the depth chart; 0 starts in last 6"))
        # Sleeper's next man is ruled out by the report: the one after him counts.
        qbc = week(ctx([STAR] * 6 + [THIRD], out={STAR: "Out", THIRD: "Out"}))
        r = QC.league_rows(qbc, [], sleeper_qb1=QC.sleeper_qb1(self.SP, lambda t: t))[0]
        self.assertIsNone(r["sleeper_next"])

    def test_the_next_man_never_makes_a_row(self):
        # The same starter as last game, Sleeper's QB1 ruled out: no row, whoever Sleeper has next.
        qbc = week(ctx([STAR] * 5 + [BACK, BACK], out={STAR: "Out"}))
        self.assertEqual(QC.league_rows(qbc, [], sleeper_qb1=QC.sleeper_qb1(self.SP, lambda t: t)), [])

    def test_a_qb1_ruled_out_by_the_report_alone_is_no_disagreement(self):
        # He is below our starter on the nflverse chart (so nobody passed over him) and Sleeper has no status for him.
        c = ctx([BACK] * 7, order=(BACK, STAR), out={STAR: "Out"})
        self.assertEqual(c.skipped("AAA", S, W), [])
        self.assertEqual(QC.league_rows(week(c), [], sleeper_qb1={"AAA": "Sam Star"}), [])
        # Not on the nflverse chart at all, and he didn't play last game: the team's report still has him.
        c = ctx([BACK] * 7, order=(BACK, THIRD), out={STAR: "IR"})
        self.assertEqual(QC.league_rows(week(c), [], sleeper_qb1={"AAA": "Sam Star"}), [])
        # Questionable is not ruled out: a check, with his listing.
        c = ctx([BACK] * 7, order=(BACK, STAR), out={STAR: "Questionable"})
        r = QC.league_rows(week(c), [], sleeper_qb1={"AAA": "Sam Star"})[0]
        self.assertEqual(r["text"], "AAA: Sleeper lists Star first (Questionable); we expect Backup (6 starts in last 6)")

    def test_two_qbs_with_one_surname_are_named_in_full(self):
        names = {STAR: "Josh Allen", BACK: "Kyle Allen Jr.", THIRD: "Tom Third"}
        games = league_games(range(1, W))
        for w in range(1, W):
            games[(S, w, "AAA")] = game(STAR)
        inj = {S: [{"week": str(W), "team": "AAA", "gsis_id": STAR, "report_status": "Out"}]}
        c = make(games, {S: [(SNAP, "AAA", g, names[g], i + 1) for i, g in enumerate((STAR, BACK, THIRD))]}, inj, names=names)
        r = QC.league_rows({"AAA": c.team_week("AAA", S, W)}, [], sleeper_qb1={"AAA": "Tom Third"})[0]
        self.assertEqual(r["text"], "AAA: Kyle Allen in for Josh Allen; Josh Allen Out; 0 starts in last 6; Sleeper lists Third first")
        self.assertNotRegex(r["text"], r"(?<!Josh )(?<!Kyle )Allen")
        # ... and a check row.
        c = make(games, {S: [(SNAP, "AAA", g, names[g], i + 1) for i, g in enumerate((STAR, BACK, THIRD))]}, names=names)
        r = QC.league_rows({"AAA": c.team_week("AAA", S, W)}, [], sleeper_qb1={"AAA": "Kyle Allen Jr."})[0]
        self.assertEqual(r["text"], "AAA: Sleeper lists Kyle Allen first; we expect Josh Allen (6 starts in last 6)")


class EveryRow(unittest.TestCase):
    """All the shapes at once, one per team: no row has the same man twice, changes come first,
    my players' teams first, played rows are marked, the rows are JSON."""

    def test_league(self):
        games = league_games(range(1, W), filler=False)
        depth, inj = [], []
        shapes = {"AAA": ([STAR] * 5 + [BACK, BACK], {STAR: "Out"}),      # same starter, QB1 out
                  "BBB": ([STAR] * 7, {STAR: "Out"}),                      # a change
                  "CCC": ([STAR] * 7, {}),                                 # nothing
                  "DDD": ([STAR] * 5 + [BACK, BACK], {})}                  # the starter returns
        names = {}
        for t, (starters, out) in shapes.items():
            ids = {g: f"{g}-{t}" for g in (STAR, BACK, THIRD)}
            names.update({ids[g]: f"{t.title()} {NAMES[g].split()[1]}" for g in ids})
            for w, g in enumerate(starters, start=1):
                games[(S, w, t)] = game(ids[g])
            depth += [(SNAP, t, ids[g], names[ids[g]], i + 1) for i, g in enumerate((STAR, BACK, THIRD))]
            inj += [{"week": str(W), "team": t, "gsis_id": ids[g], "report_status": st} for g, st in out.items()]
        c = make(games, {S: depth}, {S: inj}, names=names)
        qbc = {t: c.team_week(t, S, W) for t in shapes}
        sleeper = {"AAA": "Aaa Star", "BBB": "Bbb Star", "CCC": "Ccc Third", "DDD": "Ddd Star"}
        mine = [{"id": "m", "name": "Mine", "pos": "WR", "team": "DDD"}]
        rows = QC.league_rows(qbc, mine, sleeper_qb1=sleeper, kickoffs={"BBB": KO[W].strftime("%Y-%m-%dT%H:%M:%SZ")},
                       now_iso="2026-12-31T00:00:00Z")
        self.assertEqual([(r["team"], r["kind"]) for r in rows],
                         [("DDD", "back as starter"), ("BBB", "first start"), ("CCC", "check news")])
        self.assertTrue(next(r for r in rows if r["team"] == "BBB")["played"])
        no_same_man(self, rows)
        self.assertEqual(json.loads(json.dumps(rows)), rows)
        for r in rows:
            self.assertLessEqual(len(r["text"]), 120, r["text"])


class OnlyMyTeams(unittest.TestCase):
    """Owner, 3 Dec 2026: "QB changes should only show when it actually affects your team, or your
    defence who plays against them". A synthetic league: AAA and CCC change QB, BBB and DDD don't;
    AAA plays BBB and CCC plays DDD this week."""
    QBC = {"AAA": {"starter": "Ben Backup Jr.", "prev_starter": "Sam Star", "source": "injury report", "starts_last6": 0,
                   "skipped": [{"name": "Sam Star", "status": "Out"}]},
           "BBB": {"starter": "Bee Qb", "prev_starter": "Bee Qb", "source": "depth chart", "starts_last6": 6, "skipped": []},
           "CCC": {"starter": "Rookie Arm", "prev_starter": "Cee Qb", "source": "depth chart", "starts_last6": 0, "skipped": []},
           "DDD": {"starter": "Dee Qb", "prev_starter": "Dee Qb", "source": "depth chart", "starts_last6": 6, "skipped": []}}
    OPP = {"AAA": "BBB", "BBB": "AAA", "CCC": "DDD", "DDD": "CCC"}
    WR_A = {"id": "w", "name": "My Receiver", "pos": "WR", "team": "AAA"}
    WR_B = {"id": "x", "name": "Other Receiver", "pos": "WR", "team": "BBB"}
    K_C = {"id": "k", "name": "Cee Kicker", "pos": "K", "team": "CCC"}
    DEF_B = {"id": "BBB", "name": "BBB Defense", "pos": "DEF", "team": "BBB"}
    DEF_D = {"id": "DDD", "name": "DDD Defense", "pos": "DEF", "team": "DDD"}
    DEF_C = {"id": "CCC", "name": "CCC Defense", "pos": "DEF", "team": "CCC"}

    def teams(self, roster, **kw):
        return [r["team"] for r in QC.rows(self.QBC, roster, opponents=self.OPP, **kw)]

    def test_the_league_list_has_both_changes(self):
        self.assertEqual([r["team"] for r in QC.league_rows(self.QBC, [], opponents=self.OPP)], ["AAA", "CCC"])

    def test_my_player_on_the_changed_team_is_shown(self):
        rows = QC.rows(self.QBC, [self.WR_A, self.WR_B], opponents=self.OPP)
        self.assertEqual([(r["team"], [m["name"] for m in r["mine"]], r["my_def"]) for r in rows],
                         [("AAA", ["My Receiver"], None)])

    def test_my_defence_facing_the_changed_team_is_shown_with_my_def(self):
        rows = QC.rows(self.QBC, [self.WR_B, self.DEF_D], opponents=self.OPP)
        self.assertEqual([(r["team"], r["mine"], r["my_def"]) for r in rows],
                         [("CCC", [], {"player_id": "DDD", "name": "DDD Defense", "team": "DDD", "faces": "Arm"})])
        # Both at once on one row; my players' team sorts before my defence's opponent.
        rows = QC.rows(self.QBC, [self.DEF_D, self.DEF_B, self.WR_A], opponents=self.OPP)
        self.assertEqual([(r["team"], bool(r["mine"]), (r["my_def"] or {}).get("team")) for r in rows],
                         [("AAA", True, "BBB"), ("CCC", False, "DDD")])

    def test_neither_is_not_shown(self):
        self.assertEqual(self.teams([]), [])
        self.assertEqual(self.teams([self.WR_B]), [])                      # his team's QB didn't change
        self.assertEqual(self.teams([self.K_C]), [])                       # a kicker isn't moved by his QB
        self.assertEqual(self.teams([self.DEF_C]), [])                     # the changed team's own defence
        self.assertEqual(self.teams([self.DEF_D], ), ["CCC"])
        self.assertEqual(QC.rows(self.QBC, [self.DEF_D]), [])              # no schedule: no opponent known
        self.assertEqual(QC.rows(self.QBC, [self.DEF_D], opponents={"DDD": "BBB"}), [])   # on bye / another opponent

    def test_the_filter_is_touches_and_nothing_else(self):
        every = QC.league_rows(self.QBC, [self.WR_A], opponents=self.OPP)
        self.assertEqual([QC.touches(r) for r in every], [True, False])
        self.assertEqual(QC.rows(self.QBC, [self.WR_A], opponents=self.OPP), [r for r in every if QC.touches(r)])

    def test_a_played_game_is_marked_as_before(self):
        rows = QC.rows(self.QBC, [self.WR_A, self.DEF_D], opponents=self.OPP,
                       kickoffs={"AAA": "2026-11-27T20:00:00Z", "CCC": "2026-11-29T21:05:00Z"}, now_iso="2026-11-28T12:00:00Z")
        self.assertEqual([(r["team"], r["played"]) for r in rows], [("CCC", False), ("AAA", True)])

    def test_another_roster_gets_its_own_rows(self):
        mine, theirs = [self.WR_A], [self.WR_B, self.DEF_D]
        self.assertEqual((self.teams(mine), self.teams(theirs)), (["AAA"], ["CCC"]))

    def test_a_check_is_filtered_the_same_way(self):
        qbc = {**self.QBC, "AAA": {"starter": "Sam Star", "prev_starter": "Sam Star", "source": "depth chart",
                                   "starts_last6": 6, "skipped": []}}
        kw = {"opponents": self.OPP, "sleeper_qb1": {"AAA": "Tom Third"}}
        self.assertEqual([(r["team"], r["kind"]) for r in QC.rows(qbc, [self.DEF_B], **kw)], [("AAA", "check news")])
        self.assertEqual([r["team"] for r in QC.rows(qbc, [self.WR_B], **kw)], [])

    def test_no_row_lists_free_agents(self):
        for r in QC.league_rows(self.QBC, [self.WR_A, self.DEF_D], opponents=self.OPP):
            self.assertNotIn("free_agents", r)

    def test_the_board_passes_the_schedule(self):
        """model.build_board hands rows() this week's opponents, so a DEF's row can appear."""
        import inspect
        import model
        src = inspect.getsource(model.build_board)
        self.assertRegex(src, r"QC\.rows\(qc, players, opponents=")
        self.assertNotIn("QC.league_rows", src)


class EffectWord(unittest.TestCase):
    """The page's effect lines (owner, 24 Dec 2026: "Just list what the projected affect is. I.e. better for
    defense, worse for wode receiver, etc. based on players owned"): each row carries the new QB's direction
    for his own offence as a word ("effect": "worse" | "better" | None) and the QBs' short names; the
    quality_delta behind it, and any points, never leave display.public_board."""

    WR = {"id": "1", "name": "My Receiver", "pos": "WR", "team": "AAA"}
    DEF = {"id": "FFF", "name": "FFF Defense", "pos": "DEF", "team": "FFF"}

    def row(self, qd, roster=None, **team):
        q = {"starter": "Ben Backup Jr.", "prev_starter": "Sam Star", "source": "injury report", "starts_last6": 0,
             "skipped": [{"name": "Sam Star", "status": "Out"}], **team}
        if qd != "absent":
            q["quality_delta"] = qd
        rows = QC.rows({"AAA": q}, roster or [self.WR], opponents={"FFF": "AAA", "AAA": "FFF"})
        self.assertEqual(len(rows), 1)
        return rows[0]

    def public(self, r):
        import display
        return display.public_board({"qb_changes": [r]})["qb_changes"][0]

    def test_new_qb_worse(self):
        r = self.row(-0.222)
        self.assertEqual((r["effect"], r["new_short"], r["old_short"]), ("worse", "Backup", "Star"))

    def test_new_qb_better(self):
        self.assertEqual(self.row(0.31)["effect"], "better")

    def test_no_delta_no_word(self):
        for qd in ("absent", None, 0, 0.0, float("nan"), True):
            self.assertIsNone(self.row(qd)["effect"], qd)

    def test_a_defence_facing_the_team(self):
        r = self.row(-0.342, roster=[self.DEF])
        self.assertEqual((r["mine"], r["my_def"]["team"], r["effect"]), ([], "FFF", "worse"))

    def test_a_check_row_has_no_effect(self):
        rows = QC.rows({"AAA": {"starter": "Sam Star", "prev_starter": "Sam Star", "source": "depth chart",
                                "starts_last6": 6, "skipped": [], "quality_delta": -0.5}},
                       [self.WR], sleeper_qb1={"AAA": "Tom Third"})
        self.assertEqual([(x["kind"], x["effect"], x["old_short"], x["new_short"]) for x in rows],
                         [("check news", None, None, "Star")])

    def test_shared_surname_keeps_them_apart(self):
        r = self.row(-0.1, starter="Eli Allen", prev_starter="Kyle Allen", skipped=[{"name": "Kyle Allen", "status": "Out"}])
        self.assertNotEqual(r["new_short"], r["old_short"])

    def test_public_board_keeps_the_word_not_the_delta(self):
        for qd, want in ((-0.222, "worse"), (0.31, "better"), ("absent", None)):
            pub = self.public(self.row(qd, roster=[self.WR, self.DEF]))
            self.assertNotIn("quality_delta", pub)
            self.assertEqual((pub["effect"], pub["new_short"], pub["old_short"]), (want, "Backup", "Star"))
            self.assertFalse({"points", "pts", "pts_effect", "pct"} & set(pub), pub)
            for e in pub["mine"] + [pub["my_def"]]:
                self.assertFalse({"points", "pts", "quality_delta", "pct"} & set(e), e)


if __name__ == "__main__":
    unittest.main()
