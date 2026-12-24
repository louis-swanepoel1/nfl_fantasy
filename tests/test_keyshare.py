"""Key-teammate cut rows (scripts/dev/keyshare/rows.py): synthetic rows only, offline, standard library."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "keyshare"))
import rows as K  # noqa: E402


def row(g, pos, played=True, status=None, actual=10.0, name=None):
    return {"gsis": g, "pos": pos, "played": played, "status": status, "actual": actual, "name": name or g}


class AbsentTest(unittest.TestCase):
    def test_expected_out_lead_with_no_row_is_absent(self):
        shares = {"lead": (0.0, 0.55), "b2": (0.0, 0.30), "b3": (0.0, 0.10)}
        rs = [row("b2", "RB"), row("b3", "RB")]
        ab = K.absent_mates(rs, shares, "RB", pos_of={"lead": "RB"}, prev_ids={"lead"})
        self.assertEqual([(a["gsis"], a["cls"], a["first"]) for a in ab], [("lead", "no_row", True)])

    def test_no_row_player_who_played_for_team_is_not_absent(self):
        shares = {"lead": (0.0, 0.55)}
        ab = K.absent_mates([], shares, "RB", pos_of={"lead": "RB"}, played_ids={"lead"})
        self.assertEqual(ab, [])

    def test_out_row_and_doubtful_are_known(self):
        shares = {"a": (0.30, 0.0), "b": (0.12, 0.0)}
        rs = [row("a", "WR", played=False, status="Out"), row("b", "TE", played=False, status="Doubtful")]
        ab = K.absent_mates(rs, shares, "REC")
        self.assertEqual([(a["gsis"], a["cls"]) for a in ab], [("a", "out_row"), ("b", "out_row")])

    def test_questionable_dnp_not_known_but_in_s_any(self):
        shares = {"q": (0.25, 0.0), "o": (0.08, 0.0), "c": (0.02, 0.0)}
        rs = [row("q", "WR", played=False, status="Questionable"), row("o", "WR", played=False, status="Out"),
              row("c", "WR", actual=12.0)]
        tws, _ = K.team_week(2024, 5, "X", rs, shares, {"c": 5.0}, {"WR": 9.0})
        t = tws[0]
        self.assertEqual(t["s_known"], 0.08)
        self.assertEqual(t["s_any"], 0.25)
        self.assertEqual(t["n_absent"], 1)
        self.assertEqual({a["gsis"]: a["cls"] for a in t["absent"]}, {"q": "dnp_row", "o": "out_row"})

    def test_roster_annotation_never_changes_class(self):
        shares = {"q": (0.25, 0.0), "c": (0.02, 0.0)}
        rs = [row("q", "WR", played=False, status=None), row("c", "WR")]
        tws, _ = K.team_week(2020, 3, "X", rs, shares, {"c": 5.0}, {"WR": 9.0}, roster={"q": "RES"})
        a = tws[0]["absent"][0]
        self.assertEqual((a["cls"], a["roster"], tws[0]["s_known"]), ("dnp_row", "RES", 0.0))

    def test_share_floor_and_group(self):
        shares = {"lo": (0.04, 0.0), "rb": (0.30, 0.0)}   # a back's targets never enter REC
        rs = [row("lo", "WR", played=False, status="Out"), row("rb", "RB", played=False, status="Out")]
        self.assertEqual(K.absent_mates(rs, shares, "REC"), [])


class CandidateTest(unittest.TestCase):
    def setUp(self):
        self.shares = {"lead": (0.0, 0.60), "b2": (0.0, 0.25), "b3": (0.0, 0.08), "b4": (0.0, 0.05),
                       "b5": (0.0, 0.0)}
        self.rs = [row("lead", "RB", played=False, status="Out"), row("b2", "RB"), row("b3", "RB"),
                   row("b4", "RB"), row("b5", "RB")]
        self.our = {"b2": 12.0, "b3": 6.0, "b4": 7.0, "b5": 3.0}

    def test_absent_lead_never_takes_a_seat(self):
        ab = K.absent_mates(self.rs, self.shares, "RB")
        cs = K.candidates(self.rs, self.shares, "RB", ab, self.our)
        # seats: b2 (1), b3 (2); lead is absent, so b4 and b5 are the candidates, not b3
        self.assertEqual(sorted(c["gsis"] for c in cs), ["b4", "b5"])
        self.assertEqual({c["gsis"]: c["share_rank"] for c in cs}, {"b4": 3, "b5": 4})
        self.assertEqual([c["gsis"] for c in cs], ["b4", "b5"])        # by our number
        self.assertEqual([c["rank_by_our"] for c in cs], [1, 2])

    def test_lead_present_holds_a_seat(self):
        rs = [dict(r, played=True, status=None) if r["gsis"] == "lead" else r for r in self.rs]
        our = dict(self.our, lead=15.0)
        cs = K.candidates(rs, self.shares, "RB", K.absent_mates(rs, self.shares, "RB"), our)
        self.assertEqual(sorted(c["gsis"] for c in cs), ["b3", "b4", "b5"])

    def test_questionable_dnp_holds_a_seat(self):
        rs = [r if r["gsis"] != "lead" else dict(r, status="Questionable") for r in self.rs]
        ab = K.absent_mates(rs, self.shares, "RB")
        cs = K.candidates(rs, self.shares, "RB", ab, self.our)
        self.assertEqual(sorted(c["gsis"] for c in cs), ["b3", "b4", "b5"])

    def test_no_number_or_did_not_play_dropped(self):
        rs = self.rs + [row("b6", "RB", played=False), row("b7", "RB")]
        cs = K.candidates(rs, self.shares, "RB", K.absent_mates(rs, self.shares, "RB"), self.our)
        self.assertNotIn("b6", [c["gsis"] for c in cs])   # did not play
        self.assertNotIn("b7", [c["gsis"] for c in cs])   # no champ number

    def test_top_n_three_recut(self):
        ab = K.absent_mates(self.rs, self.shares, "RB")
        cs3 = K.candidates(self.rs, self.shares, "RB", ab, self.our, top_n=3)
        self.assertEqual([c["gsis"] for c in cs3], ["b5"])

    def test_breaking_top2_rule_fails(self):
        """Deliberately breaking the rule (the absent lead allowed a seat) must change the answer."""
        ab = K.absent_mates(self.rs, self.shares, "RB")
        broken = [dict(a, cls="dnp_row") for a in ab]      # lead no longer treated as known out
        good = sorted(c["gsis"] for c in K.candidates(self.rs, self.shares, "RB", ab, self.our))
        bad = sorted(c["gsis"] for c in K.candidates(self.rs, self.shares, "RB", broken, self.our))
        self.assertNotEqual(good, bad)


class HitBarTest(unittest.TestCase):
    def test_bars_use_24th_and_12th(self):
        rs = ([row(f"r{i}", "RB", actual=float(i)) for i in range(1, 31)]
              + [row(f"w{i}", "WR", actual=float(i)) for i in range(1, 41)]
              + [row(f"t{i}", "TE", actual=float(i)) for i in range(1, 21)]
              + [row("n", "RB", actual=None), row("q", "QB", actual=99.0)])
        self.assertEqual(K.hit_bars(rs), {"RB": 7.0, "WR": 17.0, "TE": 9.0})

    def test_bar_none_when_too_few(self):
        self.assertEqual(K.hit_bars([row("t", "TE", actual=5.0)])["TE"], None)

    def test_hit_flag(self):
        shares = {"a": (0.30, 0.0), "b": (0.20, 0.0), "c": (0.10, 0.0), "d": (0.0, 0.0)}
        rs = [row("a", "WR"), row("b", "WR"), row("c", "TE", actual=9.0), row("d", "WR", actual=8.9)]
        _, cs = K.team_week(2023, 3, "X", rs, shares, {"c": 4.0, "d": 4.0}, {"WR": 9.0, "TE": 9.0})
        self.assertEqual({c["gsis"]: c["hit"] for c in cs}, {"c": 1, "d": 0})


import score as S  # noqa: E402


def srow(season, s, lift, week=1, team="A", pos="WR", g="x", hit=0.0, rank=1):
    return {"season": season, "week": week, "team": team, "pos": pos, "gsis": g, "s": s, "bs": s, "our": 5.0,
            "actual": 5.0 + lift, "lift": lift, "hit": hit, "rank": rank}


def season_rows(season, hi, lo):
    """A no-sign row (lift 0), an event at share 0.30 (lift hi) and one at 0.12 (lift lo)."""
    return [srow(season, 0.0, 0.0, week=1), srow(season, 0.30, hi, week=2), srow(season, 0.12, lo, week=3)]


class ScoreTest(unittest.TestCase):
    def test_baseline_reads_only_no_sign_rows_of_the_named_seasons(self):
        rs = [srow(2020, 0.0, 2.0), srow(2020, 0.05, 4.0), srow(2020, 0.10, 50.0), srow(2021, 0.0, 90.0)]
        b = S.baseline(rs, [2020])
        self.assertEqual(b["lift"], {"WR": 3.0})
        self.assertEqual(b["n"], {"WR": 2})

    def test_utility_is_net_of_the_baseline_and_counts_the_cut_itself(self):
        rs = [srow(2021, 0.20, 3.0), srow(2021, 0.30, 5.0), srow(2021, 0.10, -4.0)]
        b = {"lift": {"WR": 1.0}, "hit": {"WR": 0.0}}
        self.assertEqual(S.utility(rs, 0.20, b), 6.0)
        self.assertEqual(S.utility(rs, 0.225, b), 4.0)
        self.assertEqual(S.utility(rs, 0.10, b), 1.0)

    def test_control_against_itself_is_exactly_zero(self):
        rs = [srow(y, s, l, week=w) for y in (2021, 2022) for w, (s, l) in enumerate([(0.1, 3.3), (0.2, -7.1), (0.4, 9.9)])]
        b = {"lift": {"WR": 0.7}, "hit": {"WR": 0.1}}
        per = S.paired(rs, 0.2, 0.2, b)
        for d in per.values():
            self.assertEqual((d["gain"], d["se"], d["z"], d["sum"], d["n_diff"]), (0.0, 0.0, 0.0, 0.0, 0))
        self.assertEqual(S.P.pooled(per)["gain"], 0.0)

    def test_paired_sign_a_lower_cut_adds_the_rows_between(self):
        rs = [srow(2021, 0.15, 3.0, week=1), srow(2021, 0.30, 9.0, week=2), srow(2021, 0.0, 0.0, week=3)]
        b = {"lift": {"WR": 1.0}, "hit": {"WR": 0.0}}
        self.assertEqual(S.paired(rs, 0.2, 0.1, b)[2021]["sum"], 2.0)
        self.assertEqual(S.paired(rs, 0.1, 0.2, b)[2021]["sum"], -2.0)
        self.assertEqual(S.subset(rs, 0.2, 0.1, b, seasons=(2021,))["n"], 1)

    def test_nested_pick_never_reads_the_scored_season(self):
        base = season_rows(2020, 5.0, -5.0)                 # 2020: best cut anywhere over 0.12 up to 0.30
        plant = season_rows(2021, -50.0, 100.0)             # 2021 alone would pick the floor
        a = S.nested_pick(base + plant, seasons=(2021, 2022))
        self.assertEqual(a[2021]["cut"], 0.2)               # ties 0.125..0.30: the lower middle
        self.assertEqual(a[2021]["cut"], S.nested_pick(base, seasons=(2021,))[2021]["cut"])
        self.assertEqual(a[2021]["b"], S.nested_pick(base, seasons=(2021,))[2021]["b"])
        self.assertLess(a[2022]["cut"], 0.125)              # 2022 does read 2021
        self.assertEqual(S.pick_from_curve(S.curve(plant, S.baseline(plant, [2021])))[0], 0.075)

    def test_tie_rule_median_lower_of_two_middles(self):
        self.assertEqual(S.tie_median([0.1, 0.2, 0.3, 0.4], [1, 1, 1, 1]), 0.2)
        self.assertEqual(S.tie_median([0.1, 0.2, 0.3], [1, 1, 1]), 0.2)
        self.assertEqual(S.tie_median([0.1, 0.2, 0.3], [0, 1, 0.5]), 0.2)

    def test_grid_edge_is_extended_and_flagged(self):
        u = {c: 0.0 for c in S.FULL}
        u[0.10] = 1.0
        self.assertEqual(S.pick_from_curve(u), (0.10, False))        # extended down, 0.10 still best: not an edge
        u[0.05] = 2.0
        self.assertEqual(S.pick_from_curve(u), (0.05, True))         # the extended edge: never an answer
        u = {c: 0.0 for c in S.FULL}
        u[0.50], u[0.60] = 1.0, 2.0
        self.assertEqual(S.pick_from_curve(u), (0.60, False))
        u[0.80] = 3.0
        self.assertEqual(S.pick_from_curve(u), (0.80, True))
        u[0.30] = 9.0                                                # an inside best never reads the extension
        self.assertEqual(S.pick_from_curve(u), (0.30, False))

    def test_merge_cells_merges_neighbours_under_30(self):
        self.assertEqual(S.merge_cells([10, 10, 10, 40, 5, 5]), [(0, 2), (3, 5)])
        self.assertEqual(S.merge_cells([30, 30]), [(0, 0), (1, 1)])
        self.assertEqual(S.merge_cells([5, 5]), [(0, 1)])
        self.assertEqual(S.merge_cells([29, 1, 0, 0]), [(0, 3)])
        for a, z in S.merge_cells([3, 40, 7, 22, 2, 31, 4]):
            self.assertGreaterEqual(sum([3, 40, 7, 22, 2, 31, 4][a:z + 1]), 30)

    def test_view_keeps_only_free_agent_proxies_and_ranks_by_our_number(self):
        def raw(g, our, seat, seat_any, s_known=0.3, s_any=0.3):
            return {"group": "REC", "season": 2021, "week": 3, "team": "A", "pos": "WR", "gsis": g, "our": our,
                    "actual": our + 1, "hit": 0, "share_rank": seat, "share_rank_any": seat_any, "s_known": s_known,
                    "s_any": s_any, "absent": [{"cls": "out_row", "share": 0.3, "first": False}]}
        rs = [raw("a", 4.0, 3, 2), raw("b", 9.0, 4, 3), raw("c", 6.0, 5, 4)]
        self.assertEqual([(r["gsis"], r["rank"]) for r in S.view(rs, "REC")], [("b", 1), ("c", 2), ("a", 3)])
        self.assertEqual([r["gsis"] for r in S.view(rs, "REC", absent="any")], ["b", "c"])
        self.assertEqual([r["gsis"] for r in S.view(rs, "REC", below=3)], ["b", "c"])
        self.assertEqual({r["s"] for r in S.view(rs, "REC", first=True)}, {0.0})

    def test_decide_thin_or_edge_never_replaces(self):
        v = {"proposed": 0.3, "today": 0.2, "pooled": {"gain": 1.0}, "blocks": [], "proposed_edge": False}
        self.assertTrue(S.decide(v, {"adopt": True}, False)["replace"])
        self.assertFalse(S.decide(v, {"adopt": True}, True)["replace"])
        self.assertFalse(S.decide(dict(v, proposed_edge=True), {"adopt": True}, False)["replace"])
        self.assertFalse(S.decide(dict(v, blocks=[{"season": 2026, "z": -2.4}]), {"adopt": True}, False)["replace"])
        self.assertFalse(S.decide(dict(v, pooled={"gain": -0.1}), {"adopt": True}, False)["replace"])
        self.assertFalse(S.decide(dict(v, proposed=0.2), {"adopt": True}, False)["replace"])



def prow(season, week, s, lift, i, group="REC", pos="WR"):
    """A pack-format candidate row (rows.py's layout): seat 3+, so a free agent by proxy."""
    return {"group": group, "season": season, "week": week, "team": "A", "pos": pos, "gsis": f"g{i}", "share_rank": 3 + i,
            "share_rank_any": 3 + i, "s_known": s, "s_any": s, "absent": [], "our": 9.0 - i, "actual": 9.0 - i + lift,
            "hit": False}


def mate_pack():
    """Per season 2020-26: five no-sign candidates (lift 0), five in an event at 0.20 (+2), five at 0.10 (+3)."""
    return [prow(y, w, s, l, i) for y in S.ALL_SEASONS for w, (s, l) in enumerate([(0.0, 0.0), (0.20, 2.0), (0.10, 3.0)], 1)
            for i in range(5)]


class MateTest(unittest.TestCase):
    def test_scheme_swaps_the_grid_and_restores_it(self):
        before = (list(S.GRID), list(S.FULL), dict(S.TODAY), S.BASE_S)
        with S.mate_scheme():
            self.assertEqual((S.GRID[0], S.GRID[-1], len(S.GRID)), (0.05, 0.40, 15))
            self.assertEqual(S.TODAY, {"RB": 0.30, "REC": 0.15})
            self.assertEqual(S.BASE_S, 0.05)
            self.assertEqual(S.FULL[-1], 0.80)
        self.assertEqual((S.GRID, S.FULL, S.TODAY, S.BASE_S), before)

    def test_the_floor_has_no_extension_so_a_pick_on_it_is_an_edge(self):
        with S.mate_scheme():
            u = {c: 0.0 for c in S.FULL}
            u[0.05] = 1.0
            self.assertEqual(S.pick_from_curve(u), (0.05, True))
            u[0.075] = 2.0
            self.assertEqual(S.pick_from_curve(u), (0.075, False))
            u[0.40] = 3.0
            u[0.80] = 4.0
            self.assertEqual(S.pick_from_curve(u), (0.80, True))

    def test_every_candidate_row_is_a_unit_and_the_control_is_zero(self):
        with S.mate_scheme():
            g, v = S.mate_group(mate_pack(), "REC")
        p = v["nested_net_lift"]
        self.assertEqual(g["n_rows_all"], 105)                       # all five per team-week, not the top 3
        self.assertEqual(p["per_season"][2021]["n"], 10)
        self.assertEqual(p["per_season"][2021]["n_diff"], 5)         # the 0.10 event's rows come in under today's 0.15
        self.assertAlmostEqual(p["per_season"][2021]["gain"], 1.5)
        self.assertEqual((p["proposed"], p["proposed_edge"]), (0.075, False))   # tie 0.05, 0.075, 0.10: the median
        self.assertEqual(v["today"]["pooled"]["gain"], 0.0)
        self.assertTrue(g["thin"])
        self.assertFalse(p["decision"]["replace"])                   # a thin group gets no value
        self.assertEqual(S.TODAY, {"RB": 0.40, "REC": 0.20})

    def test_the_baseline_bar_follows_the_scheme(self):
        rs = [srow(2020, 0.0, 2.0), srow(2020, 0.05, 4.0)]
        with S.mate_scheme():
            self.assertEqual(S.baseline(rs, [2020])["n"], {"WR": 1})
        self.assertEqual(S.baseline(rs, [2020])["n"], {"WR": 2})


if __name__ == "__main__":
    unittest.main()


# ---------------------------------------------------------------------------
# Round 2 (reg2.py): reserve-list and report absences, every group row, the not-top-1 stand-in
# ---------------------------------------------------------------------------
def tw2(rs, shares, our=None, roster=None, report=None, group="RB", **kw):
    out = K.team_week_r2(2024, 5, "X", rs, shares, our or {}, {"RB": 9.0, "WR": 9.0, "TE": 6.0},
                         roster=roster, report=report, **kw)
    return [t for t in out if t["group"] == group][0]


class KnownOutR2Test(unittest.TestCase):
    SH = {"lead": (0.0, 0.55), "b2": (0.0, 0.30), "b3": (0.0, 0.10)}

    def rows(self, status=None):
        return [row("lead", "RB", played=False, status=status), row("b2", "RB"), row("b3", "RB")]

    def test_clean_row_on_res_is_known_out(self):
        t = tw2(self.rows(), self.SH, roster={"lead": "RES"})
        self.assertEqual([(a["gsis"], a["cls"], a["roster"]) for a in t["absent"]], [("lead", "res_roster", "RES")])
        self.assertEqual((t["s_known"], t["s_known_r1"], t["s_any"]), (0.55, 0.0, 0.55))
        self.assertEqual(t["n_absent"], 1)

    def test_report_out_is_known_out_questionable_is_not(self):
        t = tw2(self.rows(), self.SH, report={"lead": "Out"})
        self.assertEqual(t["absent"][0]["cls"], "out_report")
        self.assertEqual(tw2(self.rows(), self.SH, report={"lead": "Doubtful"})["absent"][0]["cls"], "out_report")
        q = tw2(self.rows(), self.SH, report={"lead": "Questionable"})
        self.assertEqual(q["absent"][0]["cls"], "dnp_row")
        self.assertEqual((q["s_known"], q["s_any"]), (0.0, 0.55))

    def test_ina_clean_row_not_known_but_in_s_any(self):
        t = tw2(self.rows(), self.SH, roster={"lead": "INA"})
        self.assertEqual(t["absent"][0]["cls"], "dnp_row")
        self.assertEqual((t["s_known"], t["s_any"]), (0.0, 0.55))
        lead = [p for p in t["players"] if p["gsis"] == "lead"][0]
        self.assertFalse(lead["is_absent"])
        self.assertEqual((lead["share_rank"], lead["share_rank_any"]), (1, None))

    def test_res_for_another_team_does_not_count(self):
        # the build reads the roster keyed by (week, team): another team's RES row never reaches this team-week
        import tempfile, os
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "r.csv"
            p.write_text("season,team,week,game_type,gsis_id,status\n2024,Y,5,REG,lead,RES\n2024,X,5,REG,b2,ACT\n")
            store = {}
            by = K._team_csv(p, "status", store, 2024)
            self.assertEqual(by.get((5, "X"), {}).get("lead"), None)
            self.assertEqual(by[(5, "Y")]["lead"], "RES")
            t = tw2(self.rows(), self.SH, roster=by.get((5, "X"), {}))
            self.assertEqual(t["absent"][0]["cls"], "dnp_row")

    def test_round1_class_kept_when_both_fire(self):
        t = tw2(self.rows(status="Out"), self.SH, roster={"lead": "RES"}, report={"lead": "Out"})
        self.assertEqual(t["absent"][0]["cls"], "out_row")
        self.assertEqual((t["s_known"], t["s_known_r1"]), (0.55, 0.55))
        t = tw2([row("b2", "RB"), row("b3", "RB")], self.SH, roster={"lead": "RES"}, pos_of={"lead": "RB"})
        self.assertEqual(t["absent"][0]["cls"], "no_row")

    def test_broken_res_rule_fails(self):
        # deliberately breaking the RES rule (treating RES like any other roster status) must change the result
        orig = K.known_out_r2

        def broken(absent, roster=None, report=None, expected_out=None):
            return orig(absent, {}, report, expected_out)
        K.known_out_r2 = broken
        try:
            t = tw2(self.rows(), self.SH, roster={"lead": "RES"})
        finally:
            K.known_out_r2 = orig
        self.assertNotEqual(t["absent"][0]["cls"], "res_roster")
        self.assertEqual(tw2(self.rows(), self.SH, roster={"lead": "RES"})["absent"][0]["cls"], "res_roster")


class SeatR2Test(unittest.TestCase):
    def test_absent_top1_never_holds_seat_next_man_not_eligible(self):
        sh = {"lead": (0.0, 0.55), "b2": (0.0, 0.30), "b3": (0.0, 0.10), "b4": (0.0, 0.02)}
        rs = [row("lead", "RB", played=False), row("b2", "RB"), row("b3", "RB"), row("b4", "RB")]
        our = {"b2": 12.0, "b3": 6.0, "b4": 3.0}
        t = tw2(rs, sh, our, roster={"lead": "RES"})
        rk = {p["gsis"]: p["share_rank"] for p in t["players"]}
        self.assertEqual(rk, {"lead": None, "b2": 1, "b3": 2, "b4": 3})
        r1 = {p["gsis"]: p["share_rank_r1"] for p in t["players"]}
        self.assertEqual(r1["lead"], 1)
        self.assertEqual([p["gsis"] for p in K.eligible2(t, 0.5)], ["b3", "b4"])
        self.assertEqual([p["gsis"] for p in K.eligible2(t, 0.5, "share_rank_r1")], ["b2", "b3", "b4"])
        self.assertEqual([p["gsis"] for p in K.eligible2(t, 0.05)], ["b4"])   # the cap: prior share < cap

    def test_every_group_row_in_pack_with_hit(self):
        sh = {"a": (0.30, 0.0), "b": (0.20, 0.0)}
        rs = [row("a", "WR", actual=20.0), row("b", "TE", actual=5.0), row("c", "WR", played=False, actual=None)]
        t = tw2(rs, sh, {"a": 15.0, "b": 7.0}, group="REC")
        got = {p["gsis"]: (p["hit"], p["our"], p["prior_share"], p["share_rank"]) for p in t["players"]}
        self.assertEqual(got, {"a": (1, 15.0, 0.3, 1), "b": (0, 7.0, 0.2, 2), "c": (0, None, 0.0, 3)})
        self.assertEqual(K.starters_shares([t], "REC", {2024}), [0.3])

    def test_cap75(self):
        self.assertEqual(K.cap75([0.0, 0.1, 0.2, 0.3, 0.4]), 0.3)
        self.assertIsNone(K.cap75([]))
        self.assertEqual(len(K.GRID2), 19)
        self.assertEqual((K.GRID2[0], K.GRID2[-1]), (0.05, 0.5))

    def test_pack2_deterministic(self):
        wk = [{"season": 2024, "week": 5, "bars": {"RB": 9.0}, "team_weeks": [{"season": 2024, "week": 5,
              "team": "B", "group": "RB", "x": 0.123456}, {"season": 2024, "week": 5, "team": "A", "group": "RB"}]}]
        self.assertEqual(K.pack2(wk, []), K.pack2(list(reversed(wk)), []))


# ---------------------------------------------------------------- round 2 scoring (score.py r2_*), synthetic rows

def _r2row(s, lift, pos="RB", season=2024, week=1, team="A", g="x", hit=0.0):
    return {"season": season, "week": week, "team": team, "pos": pos, "gsis": g, "s": s, "our": 5.0,
            "actual": 5.0 + lift, "lift": lift, "hit": hit, "rank": 1, "surf": True}


def _r2p(g, rank, prior, our=6.0, actual=8.0, hit=0, played=True, pos="RB"):
    return {"gsis": g, "name": g, "pos": pos, "played": played, "our": our, "actual": actual, "prior_share": prior,
            "hit": hit, "is_absent": rank is None, "share_rank": rank, "share_rank_r1": rank, "share_rank_any": rank}


def _r2pack(bump=None):
    """Seasons 2020-26, 4 weeks, an event team (s 0.30) and a no-sign team; bump(season) adds to actuals."""
    tws = []
    for y in range(2020, 2027):
        add = bump(y) if bump else 0.0
        for w in range(1, 5):
            for team, s in (("EV", 0.30), ("NO", 0.0)):
                pl = [_r2p(f"{team}{y}{w}L", 1, 0.55, our=12, actual=20, hit=1),
                      _r2p(f"{team}{y}{w}b", 2, 0.25, our=7, actual=7 + (3 if s else 0) + add),
                      _r2p(f"{team}{y}{w}c", 3, 0.10, our=4, actual=5 + add)]
                tws.append({"season": y, "week": w, "team": team, "group": "RB", "s_known": s, "s_known_r1": s,
                            "s_any": s, "players": pl, "absent": []})
    return tws


class R2ObjectiveTest(unittest.TestCase):
    def setUp(self):
        import score as S
        self.S = S
        self.b = {"lift": {"RB": 0.0}, "hit": {"RB": 0.0}, "n": {"RB": 1}}

    def test_mean_prefers_small_high_lift_cell_where_sum_does_not(self):
        S = self.S
        rows = [_r2row(0.10, 0.5) for _ in range(200)] + [_r2row(0.30, 2.0) for _ in range(70)]
        cv = S.r2_curve(rows, self.b)
        mean_pick, sum_pick = S.r2_pick(cv, 60), S.r2_pick(cv, 60, objective="sum")
        self.assertGreater(mean_pick, 0.10)
        self.assertLessEqual(sum_pick, 0.10)
        self.assertEqual(mean_pick, 0.2)       # 0.125..0.30 tie: median of 8, lower middle
        self.assertEqual(sum_pick, 0.075)      # 0.05, 0.075, 0.10 tie

    def test_cut_under_min_n_never_picked(self):
        S = self.S
        rows = [_r2row(0.10, 1.0) for _ in range(200)] + [_r2row(0.45, 5.0) for _ in range(50)]
        cv = S.r2_curve(rows, self.b)
        self.assertLessEqual(S.r2_pick(cv, 60), 0.10)
        self.assertGreater(S.r2_pick(cv, 50), 0.10)      # the same rows with the floor met pick the small cell
        self.assertIsNone(S.r2_pick(cv, 10 ** 6))

    def test_tie_rule(self):
        S = self.S
        cv = {c: {"n": 100, "m": 1.0, "sum": 1.0} for c in S.GRID2}
        self.assertEqual(S.r2_pick(cv, 1), S.GRID2[9])
        self.assertEqual(S.r2_pick(cv, 1, grid=[0.1, 0.2, 0.3, 0.4]), 0.2)

    def test_control_exactly_zero(self):
        S = self.S
        rows = [_r2row(0.45, 3.0, week=w) for w in range(1, 9)] + [_r2row(0.10, -1.0, week=w) for w in range(1, 9)]
        c = S.r2_compare(rows, 0.40, 0.40, self.b)
        self.assertEqual((c["gain"], c["se"], c["z"]), (0.0, 0.0, 0.0))
        self.assertEqual(S.P.pooled({2024: c})["gain"], 0.0)

    def test_compare_difference_of_means(self):
        S = self.S
        rows = [_r2row(0.45, 3.0, week=w) for w in range(1, 9)] + [_r2row(0.10, -1.0, week=w) for w in range(1, 9)]
        c = S.r2_compare(rows, 0.40, 0.10, self.b)     # derived adds the -1 rows: mean 1.0 vs 3.0
        self.assertAlmostEqual(c["gain"], -2.0)
        self.assertEqual(c["n"], 16)
        self.assertEqual(S.r2_compare(rows, 0.40, 0.50, self.b)["n"], 0)    # derived set empty: no comparison


class R2EligibleNestedTest(unittest.TestCase):
    def test_top1_and_over_cap_never_surfaced(self):
        import score as S
        t = {"season": 2024, "week": 1, "team": "A", "group": "RB", "s_known": 0.4, "s_known_r1": 0.4, "s_any": 0.4,
             "players": [_r2p("top", 1, 0.30, our=3), _r2p("big", 2, 0.70, our=9), _r2p("ok", 3, 0.20, our=5),
                         _r2p("gone", None, 0.6, played=False), _r2p("dnp", 4, 0.05, played=False)]}
        rs = S.r2_rows([t], "RB", 0.5)
        self.assertEqual([r["gsis"] for r in rs], ["ok"])

    def test_nested_pick_and_cap_never_read_the_scored_season(self):
        import score as S
        base = S.r2_nested(_r2pack(), "RB", 3, 0.40, min_n=1)
        bumped_pack = _r2pack(bump=lambda y: 40.0 if y == 2023 else 0.0)
        for t in bumped_pack:
            if t["season"] == 2023:
                for p in t["players"]:
                    p["hit"], p["prior_share"] = 1, min(0.99, p["prior_share"] + 0.3)
        bumped = S.r2_nested(bumped_pack, "RB", 3, 0.40, min_n=1)
        for y in (2021, 2022, 2023):
            self.assertEqual((base[y]["cut"], base[y]["cap"], base[y]["b"]), (bumped[y]["cut"], bumped[y]["cap"], bumped[y]["b"]))
        self.assertNotEqual(base[2024]["b"], bumped[2024]["b"])     # a later window does read 2023

    def test_window_with_no_eligible_cut_serves_today_and_scores_zero(self):
        import score as S
        v = S.r2_score(_r2pack(), "RB", S.KEY2, min_n=10 ** 6)
        self.assertEqual(v["served_today"], list(S.SEASONS))
        self.assertEqual(set(v["cuts"].values()), {0.40})
        self.assertEqual(v["pooled"]["gain"], 0.0)
        self.assertFalse(v["adopt"])
