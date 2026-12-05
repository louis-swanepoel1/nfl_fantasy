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
        self.assertAlmostEqual(n["g_total"], sum(gm["g_total"]) / len(gm["g_total"]))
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
               "t_g_fav7": 0, "t_vol_att_g_s": 35.0,
               "implied": 28.75, "li": 0.2, "spread": 6.5, "total": 7.0, "opp_implied": 22.25, "opp_allowed": 1.2,
               "snap4": 0.8, "snap_x_imp": 23.0, "opp_x_imp": 30.0, "om_k_imp2": 826.5625, "def_nq_late": 1.0,
               "wind": 12.0}
        n = L.neutral(row, lg, reg=FS.Registry())
        self.assertEqual((n["g_total"], n["g_spread_home"], n["g_home_wp"], n["g_div"]), (46.0, 0.0, 0.5, 0.3))
        self.assertEqual((n["o_dr_ypa_s"], n["o_pa_wr_s_d"], n["o_dpc_id"]), (6.8, 0.0, None))
        self.assertEqual((n["t_g_home"], n["t_g_spread"], n["t_g_implied"], n["t_g_li"], n["t_g_rest"]),
                         (0.5, 0.0, 23.0, 0.0, 7.0))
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


if __name__ == "__main__":
    unittest.main()
