"""Offline tests for the status table inside the projection pipeline (scripts/status.py as AV).

Round B of the lineup/status clean-up (reports/lineup_status_inventory.md, rows S1-S9, S26, S27,
S29, S32): the chance of playing, the live report merge, vacated usage, rule 3's "out this week"
in the matrix rows, the expected starting QB, the defense card's absences, the OL absences, the
news inputs and own_model's teammate line all ask the one table.

What changes, live boards only: a player Sleeper lists NFI, NA, DNR or COV is ruled out (chance
of playing 0, was the unknown listing's 0.6), a QB listed that way is skipped as the expected
starter, and "Suspended" / NFI count for the defense card and the offensive line.
Two more, for strings no source holds today: a status nobody has listed counts as questionable
everywhere (the live merge, the QB status groups, the news inputs' "in doubt"), and a healthy
word from Sleeper ("Note", "Probable", "Active") is no listing (the old merge stored it as one).
What must not change: anything read from the nflverse reports (None, Questionable, Doubtful,
Out, Note), so no training row moves. Each of those is checked against a copy of the old rule.

Synthetic data only, no network.
    python -m unittest tests.test_switch_inputs -v
"""
import inspect
import itertools
import re
import sys
import types
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import def_absences as DA  # noqa: E402
import def_components as DC  # noqa: E402
import features as F  # noqa: E402
import matrix as M  # noqa: E402
import news as NW  # noqa: E402
import own_model as OM  # noqa: E402
import qb_avail as QA  # noqa: E402
import qb_changes as QCH  # noqa: E402
import qb_context as Q  # noqa: E402
import qb_proj as QP  # noqa: E402
import status as AV  # noqa: E402
import test_def_absences as TDA  # noqa: E402
import test_def_components as TDC  # noqa: E402
import test_own_model as TOM  # noqa: E402

FULL = "Full Participation in Practice"
LIM = "Limited Participation in Practice"
DNP = "Did Not Participate In Practice"
# Every status and practice string in the nflverse injury reports, 2020-26 (the training data).
REPORT_STATUS = (None, "", "Questionable", "Doubtful", "Out", "Note")
REPORT_PRACTICE = (None, "", FULL, LIM, DNP, "Note", "\n    ")
# Sleeper's statuses that some lists missed: now ruled out everywhere.
NEWLY_OUT = ("NFI", "NA", "DNR", "COV")
RULED_OUT = ("Out", "IR", "PUP", "Sus", "Suspended") + NEWLY_OUT


def old_practice(p):
    """The reader features.key, news._prac and qb_avail.practice_group each wrote out."""
    p = (p or "").lower()
    return "dnp" if "did not" in p else "limited" if "limited" in p else "full" if "full" in p else "none"


def learned():
    """A chance-of-playing table learned from a small report: Questionable after no practice
    plays 40%, after a limited practice 60%; a "Note" with a full practice always."""
    rows, played = [], set()
    for i in range(10):
        rows.append({"gsis_id": f"a{i}", "week": "3", "report_status": "Questionable", "practice_status": DNP})
        rows.append({"gsis_id": f"b{i}", "week": "3", "report_status": "Questionable", "practice_status": LIM})
        rows.append({"gsis_id": f"c{i}", "week": "3", "report_status": "Doubtful", "practice_status": DNP})
        rows.append({"gsis_id": f"d{i}", "week": "3", "report_status": "Note", "practice_status": FULL})
        rows.append({"gsis_id": f"e{i}", "week": "3", "report_status": "", "practice_status": LIM})
        played |= {(f"d{i}", 3), (f"e{i}", 3)}
        if i < 4:
            played.add((f"a{i}", 3))
        if i < 6:
            played.add((f"b{i}", 3))
    return F.PlayProbability({2025: (rows, played)}, 2026)


# ---------------------------------------------------------------------------
# S1, S2: the chance of playing
# ---------------------------------------------------------------------------
class ChanceOfPlaying(unittest.TestCase):
    def test_every_ruled_out_status_is_zero(self):
        """S1. NFI, NA, DNR and COV were an unknown listing (0.6): a holdout projected at 60%."""
        pp = learned()
        for st in RULED_OUT + ("Out (Coach's Decision)", "IR (off report)", "OUT"):
            for pr in (None, FULL, LIM, DNP):
                self.assertEqual(pp.p(st, pr), 0.0, (st, pr))

    def test_the_rest_is_the_learned_table(self):
        pp = learned()
        self.assertEqual(pp.p(None, None), 1.0)
        self.assertEqual(pp.p("", ""), 1.0)
        self.assertAlmostEqual(pp.p("Questionable", DNP), 0.4)
        self.assertAlmostEqual(pp.p("Questionable", LIM), 0.6)
        self.assertEqual(pp.p("Doubtful", DNP), 0.0)                 # learned (nobody played), not by rule
        self.assertEqual(pp.p(None, LIM), 1.0)
        self.assertEqual(pp.p("Questionable", FULL), 0.6)            # a cell it hasn't learned: the listing default
        self.assertEqual(pp.p(None, FULL), 0.95)                     # practice only, not learned
        self.assertEqual(pp.p("Some New Status", None), 0.6)         # a string nobody listed is questionable

    def test_note_stays_a_listing_until_measured(self):
        """S35 is left alone: "Note" keeps its own learned cell, so the 6 report rows of 2024 stay
        in the table and no training row moves."""
        pp = learned()
        self.assertIn("Note|full", pp.table)
        self.assertEqual(pp.p("Note", FULL), 1.0)
        self.assertEqual(pp.p("Note", None), 0.6)

    def test_report_statuses_read_exactly_as_before(self):
        """No training row moves: for every status x practice string in the reports, the key and
        the chance are what the old rule gave (the old rule, written out)."""
        pp = learned()

        def old_p(status, practice):
            if status in ("Out", "IR", "PUP", "Sus", "Suspended"):
                return 0.0
            if not status and not practice:
                return 1.0
            key = f"{status or 'none'}|{old_practice(practice)}"
            return pp.table.get(key, 0.95 if not status else 0.6)
        for st, pr in itertools.product(REPORT_STATUS, REPORT_PRACTICE):
            self.assertEqual(F.PlayProbability.key(st, pr), f"{st or 'none'}|{old_practice(pr)}", (st, pr))
            self.assertEqual(pp.p(st, pr), old_p(st, pr), (st, pr))

    def test_one_practice_reader(self):
        """S2. The three copies are gone; the report's strings read as they always did."""
        for text in REPORT_PRACTICE:
            self.assertEqual(AV.practice(text), old_practice(text), repr(text))
        self.assertFalse(hasattr(NW, "_prac"))
        self.assertFalse(hasattr(QA, "practice_group"))
        self.assertFalse(hasattr(F, "SOFT"))                          # S3: the unused list is gone

    def test_short_practice_forms_read_the_same_everywhere(self):
        """S2, the one thing that moves: "DNP" and Sleeper's "Out" (short forms no report uses) read
        as no practice in the key, the news index and the QB cell; each copy read them as "none"."""
        for text in ("DNP", "Out"):
            self.assertEqual(old_practice(text), "none")
            self.assertEqual(F.PlayProbability.key("Questionable", text), "Questionable|dnp", text)
            n = NW.News({2026: [{"season": 2026, "week": "7", "game_type": "REG", "gsis_id": "g",
                                 "report_status": "Questionable", "practice_status": text}]}, {})
            self.assertEqual(n.report(2026, 7, "g")[1], "dnp", text)
            ctx = qb_ctx()
            self.assertEqual(QA.Avail(ctx, {}, {(S, W, STAR): text}, {}).key(STAR, "AAA", S, W)[1], "dnp", text)


# ---------------------------------------------------------------------------
# S4: Sleeper's live statuses merged into the week's report
# ---------------------------------------------------------------------------
class LiveMerge(unittest.TestCase):
    def merged(self, report, statuses):
        sp = {f"s{i}": {"injury_status": st} for i, st in enumerate(statuses)}
        ids = {f"s{i}": f"g{i}" for i in range(len(statuses))}
        return M.merge_live_report(report, sp, ids)

    def test_not_with_the_team_is_stored_as_out(self):
        """NA, DNR, COV and NFI were stored as written, which the table read as a 60% listing."""
        out = self.merged({}, NEWLY_OUT)
        self.assertEqual([out[f"g{i}"] for i in range(4)], [("Out", None)] * 4)
        pp = learned()
        self.assertEqual([pp.p(*out[f"g{i}"]) for i in range(4)], [0.0] * 4)

    def test_it_beats_a_less_serious_report(self):
        """The old merge kept Friday's Questionable for a player Sleeper then listed NA or NFI."""
        for st in NEWLY_OUT:
            out = self.merged({"g0": ("Questionable", LIM), "g1": ("Doubtful", DNP)}, [st, st])
            self.assertEqual(out["g0"], ("Out", LIM), st)               # the practice status is kept
            self.assertEqual(out["g1"], ("Out", DNP), st)

    def test_the_more_serious_of_the_two_counts(self):
        report = {"g0": ("Questionable", LIM), "g1": ("Out", DNP), "g2": ("Questionable", None),
                  "g3": ("Doubtful", None), "g6": ("Note", FULL)}
        out = self.merged(report, ["Out", "Questionable", None, "Questionable", "IR", "Out (Coach's Decision)", None,
                                   "Doubtful", "Sus", "Suspended", "PUP", "Questionable"])
        self.assertEqual(out["g0"], ("Out", LIM))            # inactive on game day
        self.assertEqual(out["g1"], ("Out", DNP))            # the report is more serious: kept
        self.assertEqual(out["g2"], ("Questionable", None))  # no Sleeper status: the report stands
        self.assertEqual(out["g3"], ("Doubtful", None))      # Sleeper less serious: kept
        self.assertEqual(out["g4"], ("Out", None))           # not on the report: Sleeper's
        self.assertEqual(out["g5"], ("Out", None))           # a reason in brackets
        self.assertEqual(out["g6"], ("Note", FULL))          # a healthy Sleeper status changes nothing
        self.assertEqual(out["g7"], ("Doubtful", None))
        self.assertEqual([out[f"g{i}"] for i in (8, 9, 10)], [("Out", None)] * 3)
        self.assertEqual(out["g11"], ("Questionable", None))

    def test_an_unknown_string_is_questionable(self):
        out = self.merged({"g1": ("Out", None)}, ["Day To Day", "Day To Day"])
        self.assertEqual(out["g0"], ("Questionable", None))
        self.assertEqual(out["g1"], ("Out", None))

    def test_players_without_an_id_and_healthy_players_add_nothing(self):
        report = {}
        M.merge_live_report(report, {"x": {"injury_status": "Out"}, "s1": {"injury_status": None}, "s2": {}},
                            {"s1": "g1", "s2": "g2"})
        self.assertEqual(report, {})

    def test_a_healthy_word_from_sleeper_is_not_a_listing(self):
        """"Note", "Probable", "Active" and "ACT" are healthy in the table. The old merge stored any
        string it didn't know as written for a player off the report, which the chance-of-playing
        table then read as a listing (60%). Sleeper's file holds none of them today."""
        pp = learned()
        for st in ("Note", "Probable", "Active", "ACT", "active", "Probable (rest)"):
            self.assertTrue(AV.is_healthy(st), st)
            report = M.merge_live_report({}, {"s1": {"injury_status": st}}, {"s1": "g1"})
            self.assertEqual(report, {}, st)
            self.assertEqual(pp.p(*report.get("g1", (None, None))), 1.0, st)
            # and it never lowers or replaces what the report says
            report = M.merge_live_report({"g1": ("Questionable", LIM)}, {"s1": {"injury_status": st}}, {"s1": "g1"})
            self.assertEqual(report, {"g1": ("Questionable", LIM)}, st)


# ---------------------------------------------------------------------------
# S5: vacated usage
# ---------------------------------------------------------------------------
def team_data():
    """One team, four games: a WR1 with half the targets, an RB1 with 80% of the carries."""
    d = types.SimpleNamespace(games={("AAA", 5): {}}, team={}, by_team_week={}, last_team={})
    for w in range(1, 5):
        d.team[("AAA", w)] = {"tgt": 30.0, "car": 25.0}
        d.by_team_week[("AAA", w)] = [{"player_id": "wr1", "targets": "15", "carries": "0"},
                                      {"player_id": "wr2", "targets": "9", "carries": "0"},
                                      {"player_id": "rb1", "targets": "6", "carries": "20"},
                                      {"player_id": "rb2", "targets": "0", "carries": "5"}]
    d.last_team.update({g: "AAA" for g in ("wr1", "wr2", "rb1", "rb2")})
    return d


class Vacated(unittest.TestCase):
    def test_every_expected_out_status_vacates_his_usage(self):
        """Only "Out" and "Doubtful" counted; a raw IR, PUP, NA or NFI in the report did not."""
        for st in ("Out", "Doubtful") + RULED_OUT:
            tgt, car, gone = M.vacated(team_data(), {"wr1": (st, None)}, 5)["AAA"]
            self.assertEqual((round(tgt, 3), car, gone), (0.5, 0.0, ["wr1"]), st)

    def test_questionable_and_healthy_vacate_nothing(self):
        for st in (None, "Questionable", "Note"):
            self.assertEqual(M.vacated(team_data(), {"wr1": (st, LIM)}, 5)["AAA"], (0.0, 0.0, []), st)

    def test_a_live_status_reaches_it_through_the_merge(self):
        """S4 + S5: a back Sleeper lists NA frees his carries for the others (was nothing)."""
        for st in NEWLY_OUT:
            report = M.merge_live_report({}, {"s1": {"injury_status": st}}, {"s1": "rb1"})
            tgt, car, gone = M.vacated(team_data(), report, 5)["AAA"]
            self.assertEqual((round(tgt, 3), round(car, 3), gone), (0.2, 0.6, ["rb1"]), st)   # capped at 0.6

    def test_another_teams_player_is_not_counted(self):
        d = team_data()
        d.last_team["wr1"] = "BBB"
        self.assertEqual(M.vacated(d, {"wr1": ("Out", None)}, 5)["AAA"], (0.0, 0.0, []))


class VacatedWho(unittest.TestCase):
    """Owner, 6 Dec 2026: the teammates out are named on the player's card. vacated_who lists exactly
    the teammates vacated counted (its `gone`) who held targets or carries, largest share first."""
    @staticmethod
    def data():
        d = team_data()
        names = {"wr1": ("Wide One", "WR"), "wr2": ("Wide Two", "WR"), "rb1": ("Back One", "RB"), "rb2": ("Back Two", "RB")}
        for rows in d.by_team_week.values():
            for r in rows:
                r["player_display_name"], r["position"] = names[r["player_id"]]
        return d

    def who(self, report, d=None, live=None):
        d = d or self.data()
        gone = M.vacated(d, report, 5)["AAA"][2]
        return M.vacated_who(d, report, 5, "AAA", gone, live)

    def test_exactly_the_counted_teammates(self):
        report = {"wr1": ("Out", None), "rb1": ("Doubtful", None), "wr2": ("Questionable", None)}
        got = self.who(report)
        self.assertEqual([x["gsis"] for x in got], ["wr1", "rb1"], "questionable wr2 is not counted, so not named")
        self.assertEqual([x["name"] for x in got], ["Wide One", "Back One"])
        self.assertEqual(got[0]["status"], "Out")
        self.assertAlmostEqual(got[0]["tgt"], 0.5)
        self.assertAlmostEqual(got[1]["car"], 0.8)
        self.assertEqual({x["gsis"] for x in got}, set(M.vacated(self.data(), report, 5)["AAA"][2]))

    def test_other_team_and_no_usage_are_not_named(self):
        d = self.data()
        d.last_team["wr1"] = "BBB"          # traded away before this week: vacated doesn't count him
        self.assertEqual(self.who({"wr1": ("Out", None)}, d), [])
        d = self.data()
        for rows in d.by_team_week.values():
            for r in rows:
                if r["player_id"] == "rb2":
                    r["carries"] = "0"
        self.assertEqual(self.who({"rb2": ("Out", None)}, d), [], "counted but held nothing: nothing to name")

    def test_live_status_words(self):
        got = self.who({"wr1": ("Out", None)}, live=lambda g: "IR")
        self.assertEqual(got[0]["status"], "IR")
        self.assertEqual(self.who({"wr1": ("Out", None)}, live=lambda g: None)[0]["status"], "Out")

    WHO = [{"gsis": "wr1", "name": "Wide One", "pos": "WR", "status": "Out", "tgt": 0.30, "car": 0.0},
           {"gsis": "rb1", "name": "Back One", "pos": "RB", "status": "IR", "tgt": 0.05, "car": 0.70},
           {"gsis": "te1", "name": "Tight One", "pos": "TE", "status": "Doubtful", "tgt": 0.15, "car": 0.0}]

    def test_vac_named_leaves_out_the_row_itself(self):
        got = M.vac_named(self.WHO, "rb1", "RB", 3.0, 15.0)
        self.assertNotIn("Back One", [x["name"] for x in got])
        self.assertEqual(got[0], {"name": "Wide One", "pos": "WR", "status": "Out"}, "names, positions and statuses only")

    def test_vac_named_only_significant_teammates(self):
        """Owner, 16 Dec 2026: only the teammates who held 10%+ of the team's targets or carries are named."""
        who = self.WHO + [{"gsis": "wr9", "name": "Small Role", "pos": "WR", "status": "Out", "tgt": 0.04, "car": 0.0}]
        self.assertNotIn("Small Role", [x["name"] for x in M.vac_named(who, "rb2", "RB", 3.0, 15.0)])

    def test_vac_named_orders_by_the_volume_freed_for_him(self):
        # A back with 15 carries and 2 targets: the back out frees 0.05x2 + 0.7x15 = 10.6, the WR 0.6, the TE 0.3.
        self.assertEqual([x["name"] for x in M.vac_named(self.WHO, "rb2", "RB", 2.0, 15.0)], ["Back One", "Wide One", "Tight One"])
        # A receiver with 8 targets and no carries: the WR 2.4, the TE 1.2, the back 0.4.
        self.assertEqual([x["name"] for x in M.vac_named(self.WHO, "wr2", "WR", 8.0, 0.0)], ["Wide One", "Tight One", "Back One"])
        # One who frees nothing for him is not named.
        who = self.WHO + [{"gsis": "rb3", "name": "Carry Only", "pos": "RB", "status": "Out", "tgt": 0.0, "car": 0.2}]
        self.assertNotIn("Carry Only", [x["name"] for x in M.vac_named(who, "wr2", "WR", 8.0, 0.0)])

    def test_vac_named_qb_reads_targets_only(self):
        # rec_out is the targets out: the back's carries don't count for his QB, whatever is passed.
        self.assertEqual([x["name"] for x in M.vac_named(self.WHO, "qb1", "QB", 0.0, 30.0)], ["Wide One", "Tight One", "Back One"])
        who = [{"gsis": "rb3", "name": "Carry Only", "pos": "RB", "status": "Out", "tgt": 0.0, "car": 0.6}]
        self.assertEqual(M.vac_named(who, "qb1", "QB", 0.0, 30.0), [])

    def test_live_passes_vac_out_through(self):
        """matrix.live carries a row's vac_out onto the value model.adjustments reads."""
        named = [{"name": "Wide One", "pos": "WR", "status": "Out"}]
        row = {"sleeper_id": "s1", "pos": "WR", "p_play": 1.0, "vol": 9.0, "vac_out": named}
        models = types.SimpleNamespace(predict=lambda r, d: (10.0, [], 5.0), model_of=lambda r, d: None,
                                       fitted={}, importance=lambda c: {})
        with mock.patch.object(M, "load_selection", return_value=({}, {})), \
                mock.patch.object(M, "_live_models", return_value=(models, None, {})), \
                mock.patch.object(M, "week_rows", return_value=[row, {**row, "sleeper_id": "s2", "vac_out": []}]), \
                mock.patch.object(M, "_layers", side_effect=lambda r, v, c: (v, c)):
            out, _ = M.live(None, 2026, 14)
        self.assertEqual(out["s1"]["vac_out"], named)
        self.assertNotIn("vac_out", out["s2"])

    def test_status_is_the_more_serious(self):
        """The more serious of the report's and Sleeper's (status.severity), not Sleeper's whenever it has one."""
        self.assertEqual(self.who({"wr1": ("Out", None)}, live=lambda g: "Questionable")[0]["status"], "Out")
        self.assertEqual(self.who({"wr1": ("Doubtful", None)}, live=lambda g: "Out")[0]["status"], "Out")
        self.assertEqual(self.who({"wr1": ("Out", None)}, live=lambda g: "Doubtful")[0]["status"], "Out")


# ---------------------------------------------------------------------------
# S6: rule 3's "out this week" in the matrix rows
# ---------------------------------------------------------------------------
def old_rows_out_now(recent_players, report, pplay, absent):
    """matrix.week_rows' two loops, as they stood."""
    out = set()
    for g, last in recent_players.items():
        st, pr = report.get(g, (None, None))
        if pplay.p(st, pr) < 0.5:
            out.add(g)
    for g, last in recent_players.items():
        if g not in out and report.get(g, (None, None))[0] is None:
            back = absent(g, last["team"])
            if back is not None and back < 0.5:
                out.add(g)
    return out


class RowsOutNow(unittest.TestCase):
    def test_one_definition(self):
        pp = learned()
        report = {"q_dnp": ("Questionable", DNP), "q_lim": ("Questionable", LIM), "doubt": ("Doubtful", DNP),
                  "out": ("Out", None), "note": ("Note", FULL), "prac": (None, LIM)}
        back = {"gone": 0.2, "soon": 0.7, "q_lim": 0.0}        # q_lim is listed: never asked
        asked = []

        def absent(g, team):
            asked.append(g)
            return back.get(g)
        recent = {g: {"team": "AAA"} for g in list(report) + ["gone", "soon", "fit"]}
        self.assertEqual(M.rows_out_now(recent, report, pp, absent), {"q_dnp", "doubt", "out", "gone"})
        self.assertEqual(sorted(asked), ["fit", "gone", "prac", "soon"])   # only players off the report

    def test_a_ruling_out_status_counts_whatever_chance_comes_with_it(self):
        """Step 1 of status.out_now: the order the callers are switched in doesn't matter."""
        stale = types.SimpleNamespace(p_roles=lambda st, pr: 0.6 if st else 1.0)   # a table that reads NA as a listing
        recent = {g: {"team": "AAA"} for g in ("na", "nfi", "q", "fit")}
        report = {"na": ("NA", None), "nfi": ("NFI", None), "q": ("Questionable", None)}
        self.assertEqual(M.rows_out_now(recent, report, stale, lambda g, t: None), {"na", "nfi"})

    def test_same_set_as_the_two_loops_for_every_report_string(self):
        """Unchanged on the training data: every status x practice in the reports x every
        off-report chance of being back gives the set the old loops gave."""
        pp = learned()
        cells = list(itertools.product(REPORT_STATUS, REPORT_PRACTICE, (None, 0.0, 0.2, 0.499, 0.5, 0.7)))
        recent = {f"g{i}": {"team": "AAA"} for i in range(len(cells))}
        report = {f"g{i}": (st or None, pr or None) for i, (st, pr, _) in enumerate(cells)}
        back = {f"g{i}": b for i, (_, _, b) in enumerate(cells)}
        new = M.rows_out_now(recent, report, pp, lambda g, t: back[g])
        self.assertEqual(new, old_rows_out_now(recent, report, pp, lambda g, t: back[g]))
        self.assertTrue(0 < len(new) < len(cells))

    def test_the_line_is_the_tables(self):
        self.assertEqual(AV.OUT_NOW_P, 0.5)
        pp = types.SimpleNamespace(p_roles=lambda st, pr: 0.6)
        recent = {"a": {"team": "AAA"}}
        self.assertEqual(M.rows_out_now(recent, {"a": ("Questionable", None)}, pp, lambda g, t: None), set())
        with mock.patch.object(AV, "OUT_NOW_P", 0.7):
            self.assertEqual(M.rows_out_now(recent, {"a": ("Questionable", None)}, pp, lambda g, t: None), {"a"})


# ---------------------------------------------------------------------------
# S7, S8, S9: the expected starting QB
# ---------------------------------------------------------------------------
S, W = 2026, 12
KO = {w: datetime(2026, 9, 6, 17, 0, tzinfo=timezone.utc) + timedelta(weeks=w - 1) for w in range(1, 18)}
STAR, BACKUP, THIRD = "00-STAR", "00-BACK", "00-THRD"


def qb_ctx(injuries=None, chart=(STAR, BACKUP, THIRD)):
    """AAA: Star has started every game; a dated depth chart lists Star, Back, Third."""
    games = {}
    for w in range(1, W):
        games[(S, w, "AAA")] = {STAR: {"name": "Star", "db": 38, "epa": 4.0, "pts": 18.0, "fpts": 20.0}}
        games[(S, w, "BBB")] = {"00-BBB": {"name": "Bee", "db": 35, "epa": 0.0, "pts": 14.0, "fpts": 15.0}}
    names = {STAR: "Star", BACKUP: "Back", THIRD: "Third"}
    depth = {S: [("2026-11-20T07:00:00Z", "AAA", g, names[g], i + 1) for i, g in enumerate(chart)]}
    kos = {(S, w, t): KO[w] for w in range(1, 18) for t in ("AAA", "BBB")}
    return Q.QBContext(games, depth, injuries or {}, kos, names)


class ExpectedStartingQB(unittest.TestCase):
    def test_a_qb_sleeper_lists_na_dnr_cov_or_nfi_is_skipped(self):
        """S7 (QB-9). These four were dropped by the merge, so a holdout stayed the starter."""
        for st in NEWLY_OUT:
            ctx = qb_ctx()
            self.assertEqual(ctx.expected_starter("AAA", S, W)[0], STAR)        # cached before the news
            ch = Q.apply_live_status(ctx, S, W, {STAR: st, BACKUP: None})
            self.assertEqual(ch, [{"gsis": STAR, "report": None, "sleeper": st}], st)
            self.assertEqual(ctx.status[(S, W, STAR)], st)
            self.assertEqual(ctx.expected_starter("AAA", S, W), (BACKUP, "injury report"), st)

    def test_his_receivers_and_the_alert_follow(self):
        ctx = qb_ctx()
        ch = Q.apply_live_status(ctx, S, W, {STAR: "DNR"})
        tw = ctx.team_week("AAA", S, W)
        self.assertEqual((tw["starter"], tw["prev_starter"], tw["new_qb"], tw["starts_last6"]), ("Back", "Star", 1, 0))
        self.assertLess(tw["quality_delta"], 0)                                # a downgrade for his receivers
        live = {"AAA": [{**c, "name": "Star", "team": "AAA"} for c in ch]}
        rows = QCH.league_rows({"AAA": tw, "BBB": ctx.team_week("BBB", S, W)}, [], live_changes=live)
        self.assertEqual([(r["team"], r["old"], r["new"], r["kind"]) for r in rows], [("AAA", "Star", "Back", "first start")])
        self.assertIn("Star", rows[0]["source"])                               # why: Sleeper ruled him out,
        self.assertIn("on Sleeper", rows[0]["source"])                         # before the report did

    def test_every_expected_out_status_is_skipped_and_questionable_is_not(self):
        for st in ("Doubtful",) + RULED_OUT + ("Out (Coach's Decision)",):
            ctx = qb_ctx()
            Q.apply_live_status(ctx, S, W, {STAR: st})
            self.assertEqual(ctx.expected_starter("AAA", S, W)[0], BACKUP, st)
        for st in ("Questionable", None, "Day To Day"):
            ctx = qb_ctx()
            Q.apply_live_status(ctx, S, W, {STAR: st})
            self.assertEqual(ctx.expected_starter("AAA", S, W)[0], STAR, st)

    def test_stored_as_the_table_spells_it(self):
        ctx = qb_ctx()
        Q.apply_live_status(ctx, S, W, {STAR: "Out (Coach's Decision)", BACKUP: "Day To Day", THIRD: "questionable"})
        self.assertEqual(ctx.status[(S, W, STAR)], "Out")
        self.assertEqual(ctx.status[(S, W, BACKUP)], "Day To Day")   # unknown: as written, counts as questionable
        self.assertEqual(ctx.status[(S, W, THIRD)], "Questionable")

    def test_the_more_serious_of_report_and_sleeper(self):
        ctx = qb_ctx()
        ctx.status[(S, W, STAR)] = "Out"                              # the report
        for st in ("Questionable", "Doubtful", "NA", "IR", None):     # never lowered, never replaced on a tie
            self.assertEqual(Q.apply_live_status(ctx, S, W, {STAR: st}), [], st)
            self.assertEqual(ctx.status[(S, W, STAR)], "Out")
        ctx.status[(S, W, BACKUP)] = "Questionable"
        self.assertEqual(Q.apply_live_status(ctx, S, W, {BACKUP: "NFI"}),
                         [{"gsis": BACKUP, "report": "Questionable", "sleeper": "NFI"}])
        self.assertEqual(ctx.expected_starter("AAA", S, W)[0], THIRD)

    def test_the_report_alone_reads_as_before(self):
        """S8. Report statuses: Out and Doubtful skip the QB; Questionable and Note don't."""
        for st, want in (("Out", BACKUP), ("Doubtful", BACKUP), ("Questionable", STAR), ("Note", STAR), ("", STAR)):
            inj = {S: [{"week": str(W), "gsis_id": STAR, "report_status": st}]}
            self.assertEqual(qb_ctx(inj).expected_starter("AAA", S, W)[0], want, st)

    def test_last_games_starter_fallback_skips_him_too(self):
        """No depth chart: last game's starter unless he is expected out, then the next QB there."""
        ctx = qb_ctx()
        ctx.depth.clear()
        ctx.games[(S, W - 1, "AAA")][BACKUP] = {"name": "Back", "db": 4, "epa": 0.0, "pts": 1.0, "fpts": 1.0}
        self.assertEqual(ctx.expected_starter("AAA", S, W), (STAR, "last game"))
        for st in NEWLY_OUT:
            ctx._starter.clear()
            ctx.status.clear()
            Q.apply_live_status(ctx, S, W, {STAR: st})
            self.assertEqual(ctx.expected_starter("AAA", S, W), (BACKUP, "injury report"), st)

    def test_the_backup_is_the_next_qb_who_can_play(self):
        """S8 in qb_avail: a backup listed NA or NFI is not the man who comes in."""
        ctx = qb_ctx()
        av = QA.Avail(ctx, {}, {}, {})
        self.assertEqual(av.roles("AAA", S, W), (STAR, BACKUP))
        for st in ("Out", "Doubtful", "IR") + NEWLY_OUT:
            ctx = qb_ctx()
            Q.apply_live_status(ctx, S, W, {BACKUP: st})
            self.assertEqual(QA.Avail(ctx, {}, {}, {}).roles("AAA", S, W), (STAR, THIRD), st)

    def test_status_groups_read_as_before(self):
        """S9. Questionable is its own group; any other listing is "other" / "listed"."""
        proj = types.SimpleNamespace(status=None)
        for st, a, b in ((None, "none", "none"), ("Questionable", "Questionable", "questionable"),
                         ("Note", "other", "listed"), ("Doubtful", "other", "listed"), ("Out", "other", "listed"),
                         ("NA", "other", "listed"), ("IR", "other", "listed")):
            ctx = qb_ctx()
            if st:
                ctx.status[(S, W, STAR)] = st
            av = QA.Avail(ctx, {}, {(S, W, STAR): LIM}, {})
            self.assertEqual(av.key(STAR, "AAA", S, W), (a, "limited", "cont"), st)
            proj.status = lambda q, s, w, st=st: st
            self.assertEqual(QP.QBProjector._status_group(proj, STAR, S, W), b, st)

    def test_an_unknown_listing_is_in_the_questionable_group(self):
        """S9, the one thing that moves: a string nobody has listed counts as questionable (it was
        "other" / "listed"), as it does for the chance of playing. None is in the data."""
        ctx = qb_ctx()
        ctx.status[(S, W, STAR)] = "Day To Day"
        self.assertEqual(QA.Avail(ctx, {}, {}, {}).key(STAR, "AAA", S, W)[0], "Questionable")
        proj = types.SimpleNamespace(status=lambda q, s, w: "Day To Day")
        self.assertEqual(QP.QBProjector._status_group(proj, STAR, S, W), "questionable")

    def test_the_alias_model_still_reads(self):
        """qb_context.SOFT_OUT is kept for scripts/model.py: it must be the table's answer."""
        if not hasattr(Q, "SOFT_OUT"):
            self.skipTest("the alias is gone: model.py asks AV.expected_out")
        self.assertEqual(set(Q.SOFT_OUT), {s for s in AV.STATUS if AV.expected_out(s)})
        for st in ("Doubtful",) + RULED_OUT:
            self.assertIn(st, Q.SOFT_OUT)
        for st in ("Questionable", "Note", "Active"):
            self.assertNotIn(st, Q.SOFT_OUT)


# ---------------------------------------------------------------------------
# S26: the defense card's absences
# ---------------------------------------------------------------------------
class DefenseAbsences(unittest.TestCase):
    def state(self, st):
        a = DA.Absences(TDA.defense_data(last=11), TDA.schedule())
        return a.state("AAA", 2026, 12, {"starrusher": st})

    def test_live_nfi_is_out(self):
        """NFI was missing from the live list: the pass rusher counted as playing."""
        st = self.state("NFI")
        self.assertEqual([(x["name"], x["status"], x["p_out"]) for x in st["out"]], [("Star Rusher", "NFI", 1.0)])
        self.assertGreater(st["rush_out"], 0.3)

    def test_every_expected_out_status_is_out_with_the_cards_words(self):
        words = {"Sus": "Suspended", "NA": "Out", "COV": "Out", "DNR": "Out"}
        for s in ("Doubtful",) + RULED_OUT:
            st = self.state(s)
            self.assertEqual([(x["status"], x["p_out"]) for x in st["out"]], [(words.get(s, s), 1.0)], s)
            self.assertEqual(st["report"], "Sleeper")

    def test_questionable_is_not_out(self):
        st = self.state("Questionable")
        self.assertEqual(st["rush_out"], 0.0)
        self.assertEqual([x for x in st["out"] if x["p_out"] > 0], [])

    def test_the_report_reads_as_before(self):
        """Out and Doubtful on the nflverse report are out; Questionable and Note are not."""
        for s, n in (("Out", 1), ("Doubtful", 1), ("Questionable", 0), ("Note", 0)):
            a = DA.Absences(TDA.defense_data(last=11, out={(2026, 12, "AAA", "Star Rusher"): s}, report_through=12),
                            TDA.schedule())
            st = a.state("AAA", 2026, 12)
            self.assertEqual(sum(1 for x in st["out"] if x["p_out"] == 1.0), n, s)
            self.assertEqual(st["report"], "nflverse")


# ---------------------------------------------------------------------------
# S27: offensive-line absences
# ---------------------------------------------------------------------------
class OffensiveLineAbsences(unittest.TestCase):
    def test_live_suspended_and_nfi_count(self):
        """"Suspended" (spelled out) and NFI were missing from the live list."""
        h = TDC.history(TDC.league())
        for st in ("Suspended", "NFI"):
            ol = h.ol_out("AAA", 2025, 6, {DC.norm_name("AAA Lineman One"): st})
            self.assertEqual(ol["out"], 1.0, st)
            self.assertEqual([(x["name"], x["status"], x["p_out"]) for x in ol["players"]],
                             [("AAA Lineman One", st, 1.0)], st)

    def test_every_expected_out_status_counts_and_questionable_does_not(self):
        h = TDC.history(TDC.league())
        for st in ("Doubtful",) + RULED_OUT:
            self.assertEqual(h.ol_out("AAA", 2025, 6, {DC.norm_name("AAA Lineman Two"): st})["out"], 1.0, st)
        ol = h.ol_out("AAA", 2025, 6, {DC.norm_name("AAA Lineman Two"): "Questionable"})
        self.assertEqual((ol["out"], ol["players"][0]["p_out"]), (0.0, 0.0))

    def test_the_report_reads_as_before(self):
        for st, n in (("Out", 1.0), ("Doubtful", 1.0), ("Questionable", 0.0), ("Note", 0.0)):
            L = TDC.league()
            L["extra"][2025]["ol_inj"] = [{"week": "6", "team": "AAA", "full_name": "AAA Lineman Two", "position": "T",
                                           "report_status": st}]
            self.assertEqual(TDC.history(L).ol_out("AAA", 2025, 6)["out"], n, st)

    def test_the_eval_counts_listed_linemen_the_same_way(self):
        """def_components_eval's "ol_listed": the app's own "missed last game" label isn't a listing."""
        players = [{"status": "Out", "p_out": 1.0}, {"status": "Doubtful", "p_out": 1.0},
                   {"status": "missed last game", "p_out": 0.3}, {"status": "Questionable", "p_out": 0.0}]
        self.assertEqual(sum(p["p_out"] for p in players if AV.expected_out(p["status"])), 2.0)
        src = (ROOT / "scripts" / "def_components_eval.py").read_text()
        self.assertIn('if AV.expected_out(p["status"]))', src)
        self.assertIn("import status as AV", src)


# ---------------------------------------------------------------------------
# S29: the news inputs
# ---------------------------------------------------------------------------
def old_news_fields(report_status, cur):
    """(st in the report index, st for this week's row) as news.py read them."""
    st = (report_status or "").strip() or None
    if st == "Note":
        st = None
    c = (cur or "").strip() or None
    if c and c.startswith("IR"):
        c = "Out"
    return st, c


class NewsInputs(unittest.TestCase):
    def test_report_index_reads_as_before(self):
        for st in REPORT_STATUS + (" Out ",):
            n = NW.News({2026: [{"season": 2026, "week": "7", "game_type": "REG", "gsis_id": "g",
                                 "report_status": st, "practice_status": LIM, "report_primary_injury": "Knee"}]}, {})
            self.assertEqual(n.report(2026, 7, "g"), (old_news_fields(st, None)[0], "limited", "knee"), repr(st))

    def test_every_field_is_the_same_for_every_status_a_row_can_carry(self):
        """The row's status this week: the report's strings, the app's own "IR (off report)" and
        every Sleeper status. Only "any status" and "Questionable or Doubtful" are read, and those
        answers are the old ones."""
        n = NW.News({2026: []}, {})
        for st in REPORT_STATUS + ("IR (off report)", "Out (Coach's Decision)") + RULED_OUT:
            for pr in (None, FULL, LIM, DNP):
                f = n.features("g", 2026, 7, miss=2, back=True, cur=(st, pr))
                old = old_news_fields(None, st)[1]
                listed = bool(old or old_practice(pr) != "none")
                q = 1.0 if old in ("Questionable", "Doubtful") else 0.0
                self.assertEqual((f["nw_onrep"], f["nw_q"], f["nw_r_q"]), (1.0 if listed else 0.0, q, q), (st, pr))
                self.assertEqual(f["nw_lim"], 1.0 if old_practice(pr) in ("limited", "dnp") else 0.0, (st, pr))
                self.assertEqual(f["nw_r_clean"], 1.0 if (not old and old_practice(pr) in ("none", "full")) else 0.0,
                                 (st, pr))

    def test_a_string_nobody_listed_is_in_doubt_on_both_paths(self):
        """The one thing S29 moves. The table's rule: a status nobody has listed is questionable
        (in doubt, check news). The news inputs used to read it as listed but not in doubt (nw_q 0),
        from the report index and from this week's row alike; now both say in doubt. The reports
        hold only blank, Questionable, Doubtful, Out and Note (2020-26), so no training row moves."""
        row = {"season": 2026, "week": "7", "game_type": "REG", "gsis_id": "g", "report_status": "Day To Day",
               "practice_status": None}
        n = NW.News({2026: [row]}, {})
        self.assertEqual(n.report(2026, 7, "g")[0], "Questionable")
        index = n.features("g", 2026, 7, miss=2, back=True)                      # read from the report index
        cur = NW.News({2026: []}, {}).features("g", 2026, 7, miss=2, back=True, cur=("Day To Day", None))
        for f in (index, cur):
            self.assertEqual((f["nw_onrep"], f["nw_q"], f["nw_r_q"], f["nw_r_clean"]), (1.0, 1.0, 1.0, 0.0))
        self.assertEqual({k: v for k, v in index.items()}, {k: v for k, v in cur.items()})

    def test_in_doubt_is_the_tables_answer(self):
        for st, want in ((None, 0.0), ("Questionable", 1.0), ("Doubtful", 1.0), ("questionable", 1.0),
                         ("Out", 0.0), ("IR (off report)", 0.0), ("NA", 0.0), ("Note", 0.0), ("Probable", 0.0)):
            f = NW.News({2026: []}, {}).features("g", 2026, 7, miss=1, back=True, cur=(st, None))
            self.assertEqual((f["nw_q"], f["nw_r_q"]), (want, want), st)

    def test_note_on_this_weeks_row_stays_a_listing(self):
        """4.2, disagreement 8: left as it is until the full check (S35)."""
        f = NW.News({2026: []}, {}).features("g", 2026, 7, cur=("Note", None))
        self.assertEqual((f["nw_onrep"], f["nw_q"]), (1.0, 0.0))


# ---------------------------------------------------------------------------
# S32: own_model's teammate line
# ---------------------------------------------------------------------------
class OwnModelTeammateLine(unittest.TestCase):
    fixture = TOM.TeammateAbsence("test_conditional_share_uses_games_without_the_absent_teammate")

    def te(self, p_wr1):
        rows = OM.add_fields(self.fixture._rows(p_wr1), self.fixture._hist())
        return {r["gsis"]: r for r in rows}["te"]

    def test_the_line_is_under_a_half(self):
        self.assertEqual(self.te(0.499)["om_cond_n"], 4.0)        # expected out: his games without the WR1
        self.assertEqual(self.te(0.5)["om_cond_n"], 0.0)
        self.assertEqual((self.te(0.499)["om_mate_out"], self.te(0.5)["om_mate_out"]), (1.0, 0.0))

    def test_it_is_the_tables_line(self):
        """own_model wrote 0.5 out four times; it now reads status.OUT_NOW_P."""
        with mock.patch.object(AV, "OUT_NOW_P", 0.7):
            te = self.te(0.6)
            self.assertEqual((te["om_cond_n"], te["om_mate_out"]), (4.0, 1.0))
            wr2 = {r["gsis"]: r for r in OM.add_fields(self.fixture._rows(0.6), self.fixture._hist())}["wr2"]
            self.assertEqual(wr2["om_lead"], 1.0)                 # the WR1 isn't expected to play: the WR2 leads
        te = self.te(0.6)
        self.assertEqual((te["om_cond_n"], te["om_mate_out"]), (0.0, 0.0))


# ---------------------------------------------------------------------------
# The copies are gone
# ---------------------------------------------------------------------------
GROUP = ("features.py", "matrix.py", "qb_context.py", "qb_avail.py", "qb_proj.py", "news.py", "def_absences.py",
         "def_components.py", "def_components_eval.py", "own_model.py")
LEGACY = re.compile(r"SOFT_OUT|UNAVAILABLE|OUT_STATUSES|LONG_OUT|SEASON_OUT|LIVE_IR|SLEEPER_OUT|WEEK_OUT|"
                    r"SLOT_ELIGIBLE|\bELIG\b|FLEX_SLOTS|DEFAULT_SLOTS|LINEUP_MIN")
# One documented alias: qb_context.SOFT_OUT, built from the table, for scripts/model.py.
ALIASES = {("qb_context.py", "SOFT_OUT = tuple(s for s in AV.STATUS if AV.expected_out(s))")}


class NoCopies(unittest.TestCase):
    def test_no_status_list_is_left_in_the_pipeline(self):
        hits = []
        for name in GROUP:
            for i, line in enumerate((ROOT / "scripts" / name).read_text().splitlines(), 1):
                if LEGACY.search(line) and (name, line.strip()) not in ALIASES:
                    hits.append(f"{name}:{i}: {line.strip()}")
        self.assertEqual(hits, [])

    def test_every_caller_imports_the_table_as_AV(self):
        for name in GROUP:
            if name in ("def_components_eval.py",):
                continue
            src = (ROOT / "scripts" / name).read_text()
            self.assertRegex(src, r"(?m)^import status as AV\b", name)
            self.assertNotRegex(src, r"(?m)^\s*(import status\s*$|from status import)", name)

    def test_the_deleted_copies_are_not_importable(self):
        for mod, names in ((F, ("SOFT",)), (Q, ("SEVERITY", "sleeper_status")), (QA, ("SOFT_OUT", "practice_group")),
                           (NW, ("_prac",)), (DA, ("OUT_STATUSES", "SLEEPER_OUT")), (DC, ("OUT_STATUSES", "SLEEPER_OUT"))):
            for name in names:
                self.assertFalse(hasattr(mod, name), f"{mod.__name__}.{name} is back: ask status.py (AV) instead")

    def test_the_switched_functions_ask_the_table(self):
        """Each function a row switched, by its own source (never the whole file, so an unrelated
        edit elsewhere in the module can't trip this): it calls the table, and the line of code it
        used to carry is not there again. The behaviour is tested above; this names the place."""
        switched = (
            # function, the AV call it makes, text of the old rule
            (F.PlayProbability.key, "AV.practice(", ('"did not"',)),
            (F.PlayProbability.p, "AV.is_out_now(", ('in ("Out", "IR"',)),
            (M.merge_live_report, "AV.merge(", ("SEVERITY[", '"PUP": "Out"')),
            (M.vacated, "AV.expected_out(", ('in ("Out", "Doubtful")',)),
            (M.rows_out_now, "AV.out_now(", ("< 0.5", ">= 0.5")),
            (Q.QBContext._expected_starter, "AV.expected_out(", ("SOFT_OUT",)),
            (Q.apply_live_status, "AV.severity(", ("SEVERITY[",)),
            (QA.Avail.roles, "AV.expected_out(", ("SOFT_OUT",)),
            (QA.Avail.key, "AV.practice(", ('== "Questionable"', '"did not"')),
            (QP.QBProjector._status_group, "AV.is_questionable(", ('== "Questionable"',)),
            (NW.News.__init__, "AV.report_status(", ('== "Note"',)),
            (NW.News.features, "AV.is_out_now(", ('startswith("IR")', 'in ("Questionable", "Doubtful")')),
            (NW._in_doubt, "AV.category(", ()),
            (DA.Absences.state, "AV.expected_out(", ("in OUT_STATUSES", "SLEEPER_OUT")),
            (DC.History.ol_out, "AV.expected_out(", ("in OUT_STATUSES", "in SLEEPER_OUT")),
            (OM.add_fields, "AV.OUT_NOW_P", ('"p_play"), 1.0) < 0.5', '"p_play"), 1.0) >= 0.5')),
        )
        for fn, asks, old_rule in switched:
            src = inspect.getsource(fn)
            where = f"{fn.__module__}.{fn.__qualname__}"
            self.assertIn(asks, src, f"{where} no longer asks the status table ({asks}...)")
            for text in old_rule:
                self.assertNotIn(text, src, f"{where} writes its own status rule again ({text}): ask status.py (AV)")
        # week_rows sets rule 3's set with the one function (its two loops are gone)
        self.assertIn("d.out_now = rows_out_now(", inspect.getsource(M.week_rows))


if __name__ == "__main__":
    unittest.main()
