"""Offline tests for scripts/fs_live.py (Phase 2 job 9): T7 live parity on the synthetic league (a finished week
through the live entry point, facts as they stood, equals the history path); Sleeper's statuses merged by the
existing rule and never after kickoff; finality of a mid-week report; the fast path equals a full recompute and
copies what it does not recompute; rows for week + 1; the join and x_* formulas; the neutral game; the export-side
check. No network, standard library only.
    python -m unittest tests.test_fs_live -v
"""
import datetime as dt
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import features_store as FS  # noqa: E402
import fs_live as L  # noqa: E402
import fs_synth as S  # noqa: E402

SEASON, WEEK = 2026, 5


def toys():
    return S.register_toys(FS.Registry())


def week_rows(facts, season, week):
    return [r for r in S.pw_universe(facts, season) if r["week"] == week]


def last_kickoff(facts, season, week):
    return max(dt.datetime.strptime(g["kickoff_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
               for g in facts.rows("schedule") if (g["season"], g["week"]) == (season, week))


def first_kickoff(facts, season, week):
    return min(dt.datetime.strptime(g["kickoff_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
               for g in facts.rows("schedule") if (g["season"], g["week"]) == (season, week))


def id_map():
    return {p["sleeper_id"]: p["pid"] for p in S.players()}


def U():
    return SimpleNamespace(id_map=id_map())


def run(facts, reg, week=WEEK, statuses=None, now=None, trunc=True, **kw):
    f = facts.truncated(SEASON, week) if trunc else facts
    return L.live_rows(U(), SEASON, week, statuses, facts=f, reg=reg, pw_rows=week_rows(facts, SEASON, week),
                       now=now or last_kickoff(facts, SEASON, week), **kw)


class TestLiveParity(unittest.TestCase):
    """T7 offline: every week of both seasons through the live path equals the history path."""

    def test_finished_weeks_equal_history(self):
        facts, reg = S.make_facts(), toys()
        for s in S.SEASONS:
            for w in S.WEEKS:
                live = L.live_rows(U(), s, w, None, facts=facts.truncated(s, w), reg=reg,
                                   pw_rows=week_rows(facts, s, w), now=last_kickoff(facts, s, w))
                hist = L.history_week(facts, s, w, reg)
                res = L.compare(live["tables"], hist)
                self.assertEqual(res["cols"], {}, (s, w))
                self.assertTrue(all(a == [] and b == [] for a, b in res["keys"].values()), (s, w))
                self.assertGreater(res["rows"]["pw"], 0)

    def test_a_planted_difference_is_reported(self):
        facts, reg = S.make_facts(), toys()
        live = run(facts, reg)
        hist = L.history_week(facts, SEASON, WEEK, reg)
        hist["pw"]["cols"]["p_tgt_l4"][0] = 99.0
        res = L.compare(live["tables"], hist)
        self.assertEqual(list(res["cols"]), ["p_tgt_l4"])

    def test_base_facts_never_change(self):
        facts, reg = S.make_facts(), toys()
        before = facts.rows("injuries")
        sid = S.players()[1]["sleeper_id"]
        run(facts, reg, statuses={sid: {"injury_status": "Out"}}, now=first_kickoff(facts, SEASON, WEEK)
            - dt.timedelta(days=4), trunc=False)
        self.assertEqual(facts.rows("injuries"), before)


class TestStatuses(unittest.TestCase):
    def setUp(self):
        self.facts, self.reg = S.make_facts(), toys()
        rows = week_rows(self.facts, SEASON, WEEK)
        listed = {r["pid"] for r in self.facts.rows("injuries") if (r["season"], r["week"]) == (SEASON, WEEK)}
        self.p = next(r for r in rows if r["pos"] in S.POSITIONS and r["pid"] not in listed)
        self.sid = next(p["sleeper_id"] for p in S.players() if p["pid"] == self.p["pid"])
        self.ko = next(dt.datetime.strptime(r["kickoff_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
                       for r in rows if r["pid"] == self.p["pid"])

    def status_of(self, res, pid):
        T = res["tables"]["pw"]
        i = next(i for i, r in enumerate(T["rows"]) if r["pid"] == pid)
        return T["cols"]["a_status"][i]

    def test_sleeper_out_is_merged_before_kickoff(self):
        now = self.ko - dt.timedelta(hours=3)
        res = run(self.facts, self.reg, statuses={self.sid: {"injury_status": "Out"}}, now=now)
        self.assertEqual(self.status_of(res, self.p["pid"]), 2)
        self.assertEqual(self.status_of(run(self.facts, self.reg, now=now), self.p["pid"]), 0)

    def test_less_serious_status_never_downgrades_the_report(self):
        kick = {r["pid"]: r["kickoff_utc"] for r in week_rows(self.facts, SEASON, WEEK)}
        out = next(r for r in self.facts.rows("injuries") if (r["season"], r["week"]) == (SEASON, WEEK)
                   and r["status"] == "Out" and r["pid"] in kick and r["utc"] < kick[r["pid"]])
        sid = next(p["sleeper_id"] for p in S.players() if p["pid"] == out["pid"])
        lf = L.live_facts(self.facts.truncated(SEASON, WEEK), SEASON, WEEK, {sid: {"injury_status": "Questionable"}},
                          id_map(), self.ko - dt.timedelta(hours=3))
        recs = [r for r in lf.rows("injuries") if r["pid"] == out["pid"] and (r["season"], r["week"]) == (SEASON, WEEK)]
        self.assertTrue(all(r["status"] != "Questionable" for r in recs))

    def test_no_merge_after_kickoff(self):
        res = run(self.facts, self.reg, statuses={self.sid: {"injury_status": "Out"}},
                  now=self.ko + dt.timedelta(minutes=5))
        self.assertEqual(self.status_of(res, self.p["pid"]), 0)

    def test_mid_week_report_is_not_final(self):
        f = self.facts.truncated(SEASON, WEEK)
        early = first_kickoff(f, SEASON, WEEK) - dt.timedelta(days=4)
        kick = L._kickoffs(f, SEASON, WEEK)
        none = [{"team": t, "status": None, "pid": "x"} for t in kick]
        self.assertEqual(set(L.final_teams(none, kick, WEEK, early).values()), {0})
        self.assertEqual(set(L.final_teams(none, kick, WEEK, last_kickoff(f, SEASON, WEEK)).values()), {1})
        one = none[:1] + [dict(none[0], status="Questionable")]
        got = L.final_teams(one, kick, WEEK, early)
        self.assertEqual(got[none[0]["team"]], 1)
        lf = L.live_facts(f, SEASON, WEEK, None, {}, early)
        flags = {r.get("final", 1) for r in lf.rows("injuries") if (r["season"], r["week"]) == (SEASON, WEEK)}
        self.assertIn(1, flags)   # teams with a listed status have ruled
        ruled = L.final_teams([r for r in f.rows("injuries") if (r["season"], r["week"]) == (SEASON, WEEK)], kick,
                              WEEK, early)
        for r in lf.rows("injuries"):
            if (r["season"], r["week"]) == (SEASON, WEEK):
                self.assertEqual(r.get("final", 1), ruled[r["team"]])


class TestFastPath(unittest.TestCase):
    def test_fast_equals_full_and_copies_the_rest(self):
        facts, reg = S.make_facts(), toys()
        rows = week_rows(facts, SEASON, WEEK)
        ko = first_kickoff(facts, SEASON, WEEK) - dt.timedelta(hours=30)
        prev = run(facts, reg, now=ko)
        sts = {p["sleeper_id"]: {"injury_status": "Out"} for p in S.players()[:6]}
        full = run(facts, reg, statuses=sts, now=ko)
        fast = L.fast_rows(prev, U(), SEASON, WEEK, sts, facts=facts.truncated(SEASON, WEEK), reg=reg, now=ko,
                           pw_rows=rows)
        res = L.compare(fast["tables"], full["tables"])
        self.assertEqual(res["cols"], {})
        self.assertNotEqual(L.compare(prev["tables"], full["tables"])["cols"], {})   # the statuses did change rows
        prev["tables"]["pw"]["cols"]["p_tgt_l4"] = [-1.0] * len(prev["tables"]["pw"]["rows"])
        fast2 = L.fast_rows(prev, U(), SEASON, WEEK, sts, facts=facts.truncated(SEASON, WEEK), reg=reg, now=ko,
                            pw_rows=rows)
        self.assertEqual(set(fast2["tables"]["pw"]["cols"]["p_tgt_l4"]), {-1.0})   # copied, not recomputed

    def test_new_row_computed_in_full(self):
        facts, reg = S.make_facts(), toys()
        rows = week_rows(facts, SEASON, WEEK)
        prev = L.live_rows(U(), SEASON, WEEK, None, facts=facts.truncated(SEASON, WEEK), reg=reg, pw_rows=rows[1:],
                           now=last_kickoff(facts, SEASON, WEEK))
        fast = L.fast_rows(prev, U(), SEASON, WEEK, None, facts=facts.truncated(SEASON, WEEK), reg=reg,
                           now=last_kickoff(facts, SEASON, WEEK), pw_rows=rows)
        full = run(facts, reg)
        self.assertEqual(L.compare(fast["tables"], full["tables"])["cols"], {})
        self.assertTrue(any("computed in full" in n for n in fast["notes"]))

    def test_registry_change_refused(self):
        facts, reg = S.make_facts(), toys()
        prev = run(facts, reg)
        reg.interaction("x_other", "p_tgt_l1 * 2")
        with self.assertRaises(ValueError):
            L.fast_rows(prev, U(), SEASON, WEEK, None, facts=facts, reg=reg, pw_rows=week_rows(facts, SEASON, WEEK))


class TestNextWeek(unittest.TestCase):
    def test_week_plus_one_on_this_weeks_facts(self):
        facts, reg = S.make_facts(), toys()
        cut = (SEASON, WEEK)
        # as a live build stands mid-week: the schedule is known, this week's games and next week's report are not
        f = facts._derive(lambda cls, r, _i: None if (cls in FS.POST_GAME and r["known"] >= cut)
                          or (cls == "report" and r["known"] > cut) else r)
        res = L.next_week_rows(U(), SEASON, WEEK, facts=f, reg=reg, pw_rows=week_rows(facts, SEASON, WEEK + 1),
                               now=first_kickoff(facts, SEASON, WEEK) - dt.timedelta(days=1))
        self.assertEqual(res["week"], WEEK + 1)
        T = res["tables"]["pw"]
        self.assertEqual(len(T["rows"]), len(week_rows(facts, SEASON, WEEK + 1)))
        self.assertEqual(len(res["tables"]["gm"]["rows"]), 2)
        # windows end at week w - 1: the same as this week's rows
        this = L.history_week(facts, SEASON, WEEK, reg)
        i = {r["pid"]: k for k, r in enumerate(this["pw"]["rows"])}
        for k, r in enumerate(T["rows"]):
            if r["pid"] in i:
                self.assertEqual(T["cols"]["p_tgt_l4"][k], this["pw"]["cols"]["p_tgt_l4"][i[r["pid"]]])
        self.assertEqual({v for v, r in zip(T["cols"]["a_status"], T["rows"]) if r["pos"] in S.POSITIONS}, {0})
        self.assertEqual(L.compare(res["tables"], L.history_week(f, SEASON, WEEK + 1, reg))["cols"], {})


class TestJoinNeutral(unittest.TestCase):
    def setUp(self):
        self.facts, self.reg = S.make_facts(), toys()
        self.res = run(self.facts, self.reg)
        self.rows = L.join(self.res, reg=self.reg)

    def test_join_and_formula(self):
        tw = self.res["tables"]["tw"]
        by = {(r["team"]): i for i, r in enumerate(tw["rows"])}
        r = next(r for r in self.rows if r["p_tgt_l4"] is not None and r["pos"] in S.POSITIONS)
        self.assertEqual(r["t_pass_l4"], tw["cols"]["t_pass_l4"][by[r["team"]]])
        self.assertEqual(r["o_pa_s"], tw["cols"]["d_pa_s"][by[r["opp"]]])
        self.assertAlmostEqual(r["x_tgt_pass"], r["p_tgt_l4"] * r["t_pass_l4"] / 100)
        self.assertNotIn("d_pa_s", r)

    def test_neutral_store_columns(self):
        lg = L.league_values(self.res)
        r = next(r for r in self.rows if r["p_tgt_l4"] is not None and r["pos"] in S.POSITIONS)
        n = L.neutral(r, lg, reg=self.reg)
        tw, gm = self.res["tables"]["tw"]["cols"], self.res["tables"]["gm"]["cols"]
        self.assertAlmostEqual(n["o_pa_s"], sum(tw["d_pa_s"]) / len(tw["d_pa_s"]))
        self.assertEqual(n["g_total"], 44.0)                       # the legacy neutral total
        self.assertEqual((n["home"], n["opp"], n["game_id"]), (0.5, None, None))
        self.assertEqual(n["p_tgt_l4"], r["p_tgt_l4"])          # the player is unchanged
        self.assertEqual(n["t_pass_l4"], r["t_pass_l4"])        # his team too
        self.assertAlmostEqual(n["x_tgt_pass"], r["p_tgt_l4"] * r["t_pass_l4"] / 100)
        self.assertEqual(r["home"] in (0, 1), True)              # the joined row itself is untouched

    def test_neutral_rules_by_family(self):
        lg = {"g_total": 46.0, "o_dr_ypa_s": 6.8, "t_g_rest": 7.0, "g_div": 0.3}
        row = {"pos": "WR", "home": 1, "opp": "BBB", "game_id": "g", "g_total": 51.0, "g_spread_home": -6.5,
               "g_home_wp": 0.7, "g_div": 1, "o_dr_ypa_s": 7.9, "o_pa_wr_s_d": 2.1, "o_dpc_id": 1234,
               "t_g_home": 1, "t_g_spread": 6.5, "t_g_implied": 28.75, "t_g_li": 0.2, "t_g_rest": 10,
               "t_g_short_rest": 0, "t_g_opp_implied": 22.25,
               "t_g_fav7": 0, "t_vol_att_g_s": 35.0,
               "implied": 28.75, "li": 0.2, "spread": 6.5, "total": 7.0, "opp_implied": 22.25, "opp_allowed": 1.2,
               "snap4": 0.8, "snap_x_imp": 23.0, "opp_x_imp": 30.0, "om_k_imp2": 826.5625, "def_nq_late": 1.0,
               "wind": 12.0}
        n = L.neutral(row, lg, reg=FS.Registry())
        self.assertEqual((n["g_total"], n["g_spread_home"], n["g_home_wp"], n["g_div"]), (44.0, 0.0, 0.5, 0.3))
        self.assertEqual((n["o_dr_ypa_s"], n["o_pa_wr_s_d"], n["o_dpc_id"]), (6.8, 0.0, None))
        self.assertEqual((n["t_g_home"], n["t_g_spread"], n["t_g_implied"], n["t_g_opp_implied"], n["t_g_rest"],
                          n["t_g_short_rest"]), (0.5, 0.0, 22.0, 22.0, 10, 0))   # rest kept, as legacy
        self.assertAlmostEqual(n["t_g_li"], n["li"])                  # the legacy li's rule
        self.assertEqual(n["t_vol_att_g_s"], 35.0)
        self.assertEqual((n["implied"], n["spread"], n["total"], n["opp_implied"], n["opp_allowed"]),
                         (22.0, 0.0, 0.0, 22.0, 1.0))
        self.assertAlmostEqual(n["snap_x_imp"], 0.8 * 22)
        self.assertAlmostEqual(n["opp_x_imp"], 30.0 * 22 / 28.75)
        self.assertAlmostEqual(n["om_k_imp2"], 22.0 ** 2)
        self.assertEqual((n["def_nq_late"], n["wind"]), (0.0, 12.0))   # weather kept, as the champion's rule
        n0 = L.neutral(row, None, reg=FS.Registry())
        self.assertIsNone(n0["o_dr_ypa_s"])                           # no league: unknown, never imputed
        self.assertEqual(n0["o_pa_wr_s_d"], 0.0)


class TestExportCheck(unittest.TestCase):
    def test_names_and_hash(self):
        reg = toys()
        h = L.registry_hash(reg)
        ok = L.check_export({"features": ["p_tgt_l4", "o_pa_s", "x_tgt_pass", "g_total", "p_tgt_l4__na"],
                             "registry_hash": h}, reg)
        self.assertTrue(ok["ok"], ok)
        bad = L.check_export({"features": ["p_tgt_l4", "p_gone"], "registry_hash": "0" * 16, "fill": {"p_gone": 1.5}},
                             reg)
        self.assertEqual(bad["missing"], ["p_gone"])
        self.assertEqual(bad["fill"], {"p_gone": 1.5})
        self.assertEqual(len(bad["warnings"]), 2)

    def test_hash_moves_with_a_formula_or_a_group(self):
        a, b = toys(), toys()
        self.assertEqual(L.registry_hash(a), L.registry_hash(b))
        b.interaction("x_more", "p_tgt_l1 + 1")
        self.assertNotEqual(L.registry_hash(a), L.registry_hash(b))


# ---------------------------------------------------------------------------------------------- the live report
class TestLiveReport(unittest.TestCase):
    """Sleeper's status counts at once (CLAUDE.md, Data: matrix.merge_live_report, then matrix.midweek_lines), read
    by the real avail, cross and team groups through avail's one reader. CCC v DDD is 2026 Week 4's Sunday game;
    the build runs on the Saturday before kickoff - 24 h."""

    @classmethod
    def setUpClass(cls):
        import test_fs_cross as XC
        FS.discover()
        cls.XC, cls.A, cls.X = XC, sys.modules["fsg_avail"], sys.modules["fsg_cross"]

    def facts(self, statuses_in_file=False):
        XC = self.XC
        f = XC.make()
        g = next(g for g in f.rows("schedule") if (g["season"], g["week"]) == (2026, 4) and g["home"] == "CCC")
        self.ko = dt.datetime.strptime(g["kickoff_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
        mid = self.ko - dt.timedelta(days=3)
        base = {"known": (2026, 4), "season": 2026, "week": 4, "game_id": g["game_id"], "final": 1,
                "utc": mid.strftime("%Y-%m-%dT%H:%M:%SZ")}
        dnp = "Did Not Participate In Practice"
        inj = [dict(base, pid=XC.pid("CCC", "WR1"), team="CCC", practice=dnp, practice_injury="Rest"),
               dict(base, pid=XC.pid("CCC", "TE1"), team="CCC", practice=dnp, practice_injury="Knee",
                    status="Questionable" if statuses_in_file else None, injury="Knee" if statuses_in_file else None)]
        if statuses_in_file:   # the final report: a game status for the same game's other team
            inj.append(dict(base, pid=XC.pid("DDD", "WR1"), team="DDD", status="Questionable", injury="Ankle"))
        recs = f.rows("injuries") + inj
        f.add("injuries", "report", recs)
        return f

    def sleeper(self):
        XC = self.XC
        ids = {f"sl{r}": XC.pid("CCC", r) for r in ("QB1", "RB1", "TE1")}
        st = {"slQB1": {"injury_status": "Out"}, "slRB1": {"injury_status": "Out", "injury_body_part": "Hamstring"},
              "slTE1": {"injury_status": "Out"}}
        return st, ids

    def read(self, lf, role, pos):
        XC = self.XC
        row = {"pid": XC.pid("CCC", role), "team": "CCC", "pos": pos, "season": 2026, "week": 4}
        view = FS.AsOf(lf, 2026, 4, self.ko.strftime("%Y-%m-%dT%H:%M:%SZ"))
        return self.A.report(view, row), self.X.qb_cov(view, dict(row, pos="WR"))

    def live(self, f, statuses):
        st, ids = statuses if statuses else (None, {})
        teams = {self.XC.pid("CCC", r): "CCC" for r in ("QB1", "RB1", "TE1", "WR1")}
        return L.live_facts(f, 2026, 4, st, ids, self.ko - dt.timedelta(hours=30), teams)

    def test_saturday_before_the_final_report(self):
        lf = self.live(self.facts(), self.sleeper())
        rb, cov = self.read(lf, "RB1", "RB")
        self.assertEqual(rb["a_report_final"], 0)          # finality is still a flag
        self.assertEqual((rb["a_rep_sev"], rb["a_rep_on"]), (3, 1))   # Sleeper's Out, Sleeper-only player
        self.assertEqual(cov["q_swap"], 1)                  # Sleeper rules the QB out: the backup is expected
        wr, _ = self.read(lf, "WR1", "WR")
        self.assertEqual((wr["a_rep_on"], wr["a_rep_prac"], wr["a_rep_sev"]), (0, 0, 0))   # "Rest" DNP cleared
        te, _ = self.read(lf, "TE1", "TE")
        self.assertEqual((te["a_rep_prac"], te["a_rep_sev"]), (3, 3))   # injured DNP kept; Sleeper's Out merged
        off, _ = self.read(lf, "QB2", "QB")
        self.assertEqual((off["a_rep_on"], off["a_rep_sev"]), (0, 0))   # off the merged report: 0s

    def test_final_report_questionable_and_sleeper_out(self):
        lf = self.live(self.facts(statuses_in_file=True), self.sleeper())
        te, _ = self.read(lf, "TE1", "TE")
        self.assertEqual((te["a_report_final"], te["a_rep_sev"], te["a_rep_qd"]), (1, 3, 0))
        wr, _ = self.read(lf, "WR1", "WR")
        self.assertEqual((wr["a_rep_on"], wr["a_rep_prac"]), (1, 3))   # after the final report the line stands
        recs = [r for r in lf.rows("injuries")
                if (r["season"], r["week"], r.get("pid")) == (2026, 4, self.XC.pid("CCC", "TE1"))]
        self.assertEqual(len(recs), 1)                       # one record a player

    def test_no_statuses_as_today(self):
        lf = self.live(self.facts(), None)
        rb, cov = self.read(lf, "RB1", "RB")
        self.assertEqual(rb, {"a_report_final": 0})          # nulls: the report has not ruled
        self.assertEqual(cov["q_swap"], 0)

    def test_sleeper_only_player_takes_identity_from_the_roster(self):
        f = self.facts()
        f.add("rosters", "roster_prev", [{"known": (2026, 3), "season": 2026, "week": 3, "pid": "00-DEF1",
                                          "team": "DDD", "name": "Def One", "position": "LB",
                                          "roster_status": "ACT"}])
        lf = L.live_facts(f, 2026, 4, {"sl9": {"injury_status": "Out"}}, {"sl9": "00-DEF1"},
                          self.ko - dt.timedelta(hours=30))
        r = next(r for r in lf.rows("injuries") if r.get("pid") == "00-DEF1")
        self.assertEqual((r["team"], r["position"], r["full_name"], r["status"], r["live"]),
                         ("DDD", "LB", "Def One", "Out", 1))

    def test_team_readers(self):
        """team.py's line and defensive-absence features read the merged report (a lineman by gsis id, a defender
        Sleeper alone lists, by the name his roster record gives)."""
        import test_fs_team as TT
        f = TT.hand_facts(week4_report=False)
        f.add("rosters", "roster_prev", [{"known": (2025, 3), "season": 2025, "week": 3, "pid": "00-DEN-D2",
                                          "team": "DEN", "name": "Def Bell", "position": "LB",
                                          "roster_status": "ACT"}])
        ko = TT.KO[4].replace(tzinfo=dt.timezone.utc)
        st = {"slL1": {"injury_status": "Out"}, "slD2": {"injury_status": "Out"}}
        ids = {"slL1": "00-0000101", "slD2": "00-DEN-D2"}
        reg = TT.registry()
        got = {}
        for name, s in (("off", None), ("on", st)):
            lf = L.live_facts(f, 2025, 4, s, ids, ko - dt.timedelta(hours=30), {"00-0000101": "KC"})
            got[name] = TT.compute(lf, reg, 2025, 4, "tw")
        self.assertEqual(got["off"]["KC"]["t_ol_core_out"], 0)
        self.assertEqual(got["on"]["KC"]["t_ol_core_out"], 1)
        self.assertEqual(got["off"]["DEN"]["d_abs_n_out"], 0)
        self.assertEqual(got["on"]["DEN"]["d_abs_n_out"], 1)


class TestOpenWeeks(unittest.TestCase):
    """Should-fix: next week's rows re-read this week's mid-week lines for finality; snapshots after `now` wait."""

    def facts(self):
        f = S.make_facts()
        keep = [r for r in f.rows("injuries") if (r["season"], r["week"]) != (SEASON, WEEK)]
        ko = first_kickoff(f, SEASON, WEEK)
        keep.append({"known": (SEASON, WEEK), "utc": (ko - dt.timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                     "pid": "00-00AAA1", "team": "AAA", "season": SEASON, "week": WEEK, "status": None,
                     "practice": "Limited Participation in Practice", "final": 1})
        f.add("injuries", "report", keep)
        return f, ko

    def test_this_weeks_mid_week_line_is_not_final_under_next_week(self):
        f, ko = self.facts()
        now = ko - dt.timedelta(days=3)
        self.assertEqual(L.open_weeks(f, SEASON, WEEK + 1, now), [WEEK, WEEK + 1])
        lf = L.live_facts(f, SEASON, WEEK + 1, None, {}, now)
        r = next(r for r in lf.rows("injuries") if r.get("pid") == "00-00AAA1" and r["week"] == WEEK)
        self.assertEqual(r["final"], 0)
        late = L.live_facts(f, SEASON, WEEK + 1, None, {}, last_kickoff(f, SEASON, WEEK))
        r = next(r for r in late.rows("injuries") if r.get("pid") == "00-00AAA1" and r["week"] == WEEK)
        self.assertEqual(r["final"], 1)                     # the week is over: final as history

    def test_depth_snapshot_after_now_is_dropped(self):
        f, ko = self.facts()
        now = ko - dt.timedelta(days=3)
        iso = lambda t: t.strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
        f.add("depth", "snapshot", [{"known": (SEASON, WEEK), "utc": iso(t), "season": SEASON, "week": WEEK,
                                     "team": "AAA", "pid": "00-00AAA0", "slot": "QB", "depth": d}
                                    for t, d in ((now - dt.timedelta(hours=5), 1), (now + dt.timedelta(hours=5), 2))])
        lf = L.live_facts(f, SEASON, WEEK, None, {}, now)
        self.assertEqual([r["depth"] for r in lf.rows("depth")], [1])
        self.assertEqual(len(f.rows("depth")), 2)           # the loaded facts never change


class TestBuildSeasons(unittest.TestCase):
    def test_memo_cleared_between_seasons(self):
        from unittest import mock
        import fs_build as B
        facts, seen = FS.Facts(), []

        def fake(f, seasons, groups=None, **kw):
            seen.append((seasons, len(f.memo)))
            f.memo[("x", seasons[0])] = 1
            return {"written": [seasons[0]], "skipped": []}
        with mock.patch.object(FS, "build", fake):
            res = B.build(facts, [2025, 2024], root="unused")
        self.assertEqual(seen, [([2024], 0), ([2025], 0)])
        self.assertEqual(res["written"], [2024, 2025])

    def test_cli_builds_through_fs_build(self):
        """Job 10: `features_store.py build` runs fs_build.build (the memo cleared a season at a time), never
        features_store.build on every season at once."""
        from unittest import mock
        import fs_build as B
        facts, calls = FS.Facts(), []

        def fake(f, seasons, groups=None, **kw):
            calls.append(list(seasons))
            f.memo[("x", seasons[0])] = 1
            return {"written": [], "skipped": []}
        with mock.patch.object(B, "load", lambda seasons, **kw: facts), mock.patch.object(FS, "build", fake), \
                mock.patch.object(FS, "discover", lambda *a, **k: None):
            self.assertEqual(FS.main(["build", "2024-2025", "--root", "unused"]), 0)
        self.assertEqual(calls, [[2024], [2025]])


class TestLoaderVersion(unittest.TestCase):
    def test_every_fact_modules_version_is_folded_in(self):
        from unittest import mock
        import fs_build as B
        v = B.loader_version()
        for m in (B.FF, B.FP, B.FG, B.FSC):
            self.assertIn(getattr(m, "LOADER_VERSION", None) or m.VERSION, v)
            attr = "LOADER_VERSION" if hasattr(m, "LOADER_VERSION") else "VERSION"
            with mock.patch.object(m, attr, "changed"):
                self.assertNotEqual(B.loader_version(), v, m.__name__)


if __name__ == "__main__":
    unittest.main()
