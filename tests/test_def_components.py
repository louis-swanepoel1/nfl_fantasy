"""Offline tests for the component DEF projection (scripts/def_components.py).
No network, synthetic data, standard library only (one test re-runs the module
with numpy hidden).
    python -m unittest tests.test_def_components -v
"""
import copy
import math
import os
import random
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import def_absences as DA  # noqa: E402
import def_components as DC  # noqa: E402


# derived_kdef ships on (owner, 28 Dec 2026): this module tests its logic at today's constants; the derived values
# and their readers are tested in tests/test_derived_kdef.py.
import derived_kdef as _DK  # noqa: E402
_DK_ON = _DK.ON


def setUpModule():
    _DK.ON = False


def tearDownModule():
    _DK.ON = _DK_ON

TEAMS = ("AAA", "BBB", "CCC", "DDD")
SCORING = {"sack": 1.0, "int": 2.0, "fum_rec": 2.0, "ff": 1.0, "def_td": 6.0, "def_st_td": 6.0, "st_td": 6.0,
           "safe": 2.0, "blk_kick": 3.0, "pts_allow_0": 10.0, "pts_allow_1_6": 8.0, "pts_allow_7_13": 6.0,
           "pts_allow_14_20": 2.0, "pts_allow_21_27": 0.0, "pts_allow_28_34": -2.0, "pts_allow_35p": -4.0,
           "yds_allow_0_100": 10.0, "yds_allow_100_199": 0.0}
WORDS = ("One", "Two", "Three", "Four", "Five", "Six")
OL = {t: [f"{t} Lineman {w}" for w in WORDS] for t in TEAMS}   # 5 starters + a backup


def pvec(db, att, sack, ints):
    v = [0.0] * 15
    v[0], v[1], v[7], v[9] = db, att, ints, sack
    return v


def league(seasons=(2024, 2025), weeks=10, qb_sack=None, seed=1, pa=None, moves=None):
    """A four-team league. Each team's QB is '<team>-QB' unless `moves` maps
    (season, team) -> another gsis. qb_sack: gsis -> sack rate (default 0.06).
    Sacks are drawn from that rate x 36 dropbacks. pa: fixed points allowed."""
    rnd = random.Random(seed)
    qb_sack = qb_sack or {}
    moves = moves or {}
    sched, tw, pbp, extra = [], {}, {}, {}
    pairs = [(("AAA", "BBB"), ("CCC", "DDD")), (("AAA", "CCC"), ("BBB", "DDD")), (("AAA", "DDD"), ("BBB", "CCC"))]
    for s in seasons:
        tw[s], pbp[s] = [], {"qb": {}, "run": {}, "def": {}}
        extra[s] = {"ol_snaps": [], "ol_inj": [], "pfr_pass": [], "pfr_def": []}
        for w in range(1, weeks + 1):
            for h, a in pairs[w % 3]:
                hs = pa if pa is not None else rnd.choice([10, 17, 20, 24, 27, 31])
                as_ = pa if pa is not None else rnd.choice([10, 17, 20, 24, 27, 31])
                sched.append({"season": str(s), "week": str(w), "game_type": "REG", "home_team": h, "away_team": a,
                              "spread_line": "3", "total_line": "44", "home_score": str(hs), "away_score": str(as_),
                              "roof": "outdoors", "wind": "5", "game_id": f"{s}_{w}_{a}_{h}"})
                for off, de in ((h, a), (a, h)):
                    q = moves.get((s, off), f"{off}-QB")
                    rate = qb_sack.get(q, 0.06)
                    sk = sum(1 for _ in range(36) if rnd.random() < rate)
                    it = sum(1 for _ in range(33) if rnd.random() < 0.025)
                    pbp[s]["qb"][f"{w}|{off}"] = {q: pvec(36, 33, sk, it)}
                    tw[s].append({"season": str(s), "week": str(w), "team": de, "season_type": "REG",
                                  "def_sacks": str(sk), "def_interceptions": str(it), "fumble_recovery_opp": "1",
                                  "def_fumbles_forced": "1", "def_tds": "0", "special_teams_tds": "0",
                                  "def_safeties": "0", "def_punt_blocks": "0", "def_fg_blocks": "0",
                                  "passing_yards": "230", "rushing_yards": "110"})
                    extra[s]["pfr_pass"].append({"game_type": "REG", "week": str(w), "team": off,
                                                 "pfr_player_id": q + "-pfr", "times_pressured": str(sk + 8),
                                                 "times_sacked": str(sk), "passing_bad_throws": "5"})
                    extra[s]["pfr_def"].append({"game_type": "REG", "week": str(w), "team": de,
                                                "def_pressures": str(sk + 8)})
                    for i, nm in enumerate(OL[off]):
                        extra[s]["ol_snaps"].append({"game_type": "REG", "week": str(w), "player": nm, "team": off,
                                                     "position": "T", "offense_pct": "1.0" if i < 5 else "0.05"})
    pfr_map = {f"{t}-QB-pfr": f"{t}-QB" for t in TEAMS}
    pfr_map.update({q + "-pfr": q for q in qb_sack})
    return {"pbp": pbp, "tw": tw, "sched": sched, "extra": extra, "pfr_map": pfr_map}


def history(L):
    return DC.History(L["pbp"], L["tw"], L["sched"], L["extra"], L["pfr_map"])


def drop_snap(L, s, w, team, name):
    L["extra"][s]["ol_snaps"] = [r for r in L["extra"][s]["ol_snaps"]
                                 if not (int(r["week"]) == w and r["team"] == team and r["player"] == name)]


class Scoring(unittest.TestCase):
    def test_component_points_add_up_to_the_stat_line(self):
        line = {"sack": 3, "int": 1, "fum_rec": 1, "ff": 2, "def_td": 1, "pts_allow_7_13": 1, "yds_allow_100_199": 1,
                "pts_allow": 10, "qb_hit": 5}
        cp = DC.component_points(line, SCORING)
        self.assertEqual(cp["sack"], 3.0)
        self.assertEqual(cp["int"], 2.0)
        self.assertEqual(cp["def_td"], 6.0)
        self.assertEqual(cp["pa"], 6.0)
        total = sum(v * SCORING[k] for k, v in line.items() if k in SCORING)
        self.assertAlmostEqual(sum(cp.values()), total)

    def test_projection_is_scored_with_the_leagues_settings(self):
        h = history(league())
        rows = DC.training_rows(h, {2024, 2025})
        m1 = DC.DefComponents(rows, SCORING, 2025, 8)
        m2 = DC.DefComponents(rows, {**SCORING, "sack": 2.0, "int": 0.0}, 2025, 8)
        p1, p2 = m1.project(h, "AAA", 2025, 8), m2.project(h, "AAA", 2025, 8)
        self.assertAlmostEqual(p2["points"]["sack"], 2 * p1["points"]["sack"])
        self.assertEqual(p2["points"]["int"], 0.0)
        self.assertAlmostEqual(p1["raw_total"], sum(p1["points"].values()))
        a, b = m1.cal
        self.assertAlmostEqual(p1["total"], a + b * p1["raw_total"])
        raw = DC.DefComponents(rows, SCORING, 2025, 8, calibrate=False)
        self.assertEqual(raw.cal, (0.0, 1.0))
        self.assertAlmostEqual(raw.project(h, "AAA", 2025, 8)["total"], p1["raw_total"])
        self.assertAlmostEqual(p1["points"]["sack"], p1["counts"]["sack"] * SCORING["sack"])

    def test_points_allowed_tier_from_settings(self):
        h = history(league(pa=10))
        rows = DC.training_rows(h, {2024, 2025})
        m = DC.DefComponents(rows, SCORING, 2025, 8)
        p = m.project(h, "AAA", 2025, 8)
        self.assertAlmostEqual(p["pa_tiers"].get("pts_allow_7_13"), 1.0)
        self.assertAlmostEqual(p["points"]["pa"], SCORING["pts_allow_7_13"])
        m2 = DC.DefComponents(rows, {**SCORING, "pts_allow_7_13": 4.0}, 2025, 8)
        self.assertAlmostEqual(m2.project(h, "AAA", 2025, 8)["points"]["pa"], 4.0)
        # 340 yards a game: never the 0-100 tier
        self.assertEqual(p["points"]["ya"], 0.0)


class PointInTime(unittest.TestCase):
    def test_features_ignore_the_week_itself_and_later(self):
        L = league()
        f1 = DC.features(history(L), "AAA", 2025, 6)
        L2 = copy.deepcopy(L)
        for s in (2025,):
            for k, m in L2["pbp"][s]["qb"].items():
                if int(k.split("|")[0]) >= 6:
                    for v in m.values():
                        v[9] = 20.0    # absurd sacks from week 6 on
            for r in L2["tw"][s]:
                if int(r["week"]) >= 6:
                    r["def_sacks"] = "20"; r["def_interceptions"] = "9"
        f2 = DC.features(history(L2), "AAA", 2025, 6)
        self.assertEqual(f1["x"], f2["x"])
        f3 = DC.features(history(L2), "AAA", 2025, 7)
        self.assertNotEqual(f1["x"]["def_sack"], f3["x"]["def_sack"])

    def test_fit_uses_only_earlier_games(self):
        L = league()
        h = history(L)
        rows = DC.training_rows(h, {2024, 2025})
        m1 = DC.DefComponents(rows, SCORING, 2025, 6)
        rows2 = [(f, {**o, "sack": 30.0, "int": 9.0, "pa": 0.0}) if (f["season"], f["week"]) >= (2025, 6) else (f, o)
                 for f, o in rows]
        m2 = DC.DefComponents(rows2, SCORING, 2025, 6)
        self.assertEqual(m1.coef, m2.coef)
        self.assertEqual(m1.pa_rows, m2.pa_rows)
        self.assertEqual(m1.n, sum(1 for f, _ in rows if (f["season"], f["week"]) < (2025, 6)))

    def test_data_policy_weights(self):
        self.assertEqual(DC._policy(2026, 2026), 0.5)
        self.assertEqual(DC._policy(2025, 2026), 0.2)
        self.assertEqual(DC._policy(2020, 2026), 0.02)
        self.assertEqual(DC._policy(2027, 2026), 0.0)


class OffensiveLine(unittest.TestCase):
    def test_starters_are_the_five_regulars(self):
        h = history(league())
        st = h.ol_starters("AAA", 2025, 6)
        self.assertEqual(len(st), 5)
        self.assertNotIn(DC.norm_name("AAA Lineman Six"), [n for n, _ in st])

    def test_starter_listed_out_counts_questionable_does_not(self):
        L = league()
        L["extra"][2025]["ol_inj"] = [
            {"week": "6", "team": "AAA", "full_name": "AAA Lineman Two", "position": "T", "report_status": "Out"},
            {"week": "6", "team": "AAA", "full_name": "AAA Lineman Three", "position": "G", "report_status": "Questionable"},
            {"week": "6", "team": "AAA", "full_name": "AAA Lineman Six", "position": "G", "report_status": "Out"}]
        h = history(L)
        ol = h.ol_out("AAA", 2025, 6)
        self.assertEqual(ol["out"], 1.0)   # the backup (Lineman 6) being out doesn't count
        names = {x["name"]: x for x in ol["players"]}
        self.assertEqual(names["AAA Lineman Two"]["status"], "Out")
        self.assertEqual(names["AAA Lineman Three"]["p_out"], 0.0)
        # The defense facing AAA sees it; the defense AAA faces doesn't.
        opp = h.games[(2025, 6, "AAA")]["opp"]
        self.assertEqual(DC.features(h, opp, 2025, 6)["x"]["ol_out"], 1.0)
        self.assertEqual(DC.features(h, "AAA", 2025, 6)["x"]["ol_out"], 0.0)
        # A week earlier the report isn't known yet.
        self.assertEqual(h.ol_out("AAA", 2025, 5)["out"], 0.0)

    def test_missed_last_game_off_the_report(self):
        L = league()
        drop_snap(L, 2025, 5, "AAA", "AAA Lineman Four")
        L["extra"][2025]["ol_inj"] = [{"week": "6", "team": "BBB", "full_name": "x", "position": "T",
                                       "report_status": "Out"}]   # a report exists for week 6
        h = history(L)
        ol = h.ol_out("AAA", 2025, 6)
        self.assertAlmostEqual(ol["out"], h.off_report_rate(2025), places=2)
        self.assertEqual(ol["players"][0]["status"], "missed last game")

    def test_lineman_now_with_another_team_is_gone(self):
        # Played week 5 for BBB after starting for AAA (traded): certainly not on AAA's line for week 6,
        # listed as gone (not among the starters out), and not part of the missed-last-game rate
        # (owner, 5 Dec 2026: traded players read as out).
        L = league()
        L["extra"][2025]["ol_inj"] = [{"week": "6", "team": "BBB", "full_name": "x", "position": "T",
                                       "report_status": "Out"}]
        base = history(L)
        for r in L["extra"][2025]["ol_snaps"]:
            if int(r["week"]) == 5 and r["team"] == "AAA" and r["player"] == "AAA Lineman Four":
                r["team"] = "BBB"
        h = history(L)
        ol = h.ol_out("AAA", 2025, 6)
        self.assertEqual([(x["name"], x["status"], x["p_out"]) for x in ol["gone"]],
                         [("AAA Lineman Four", "now with BBB", 1.0)])
        self.assertFalse(any(x["name"] == "AAA Lineman Four" for x in ol["players"]))
        self.assertIsNone(h.ol_moved_to(DC.norm_name("AAA Lineman Four"), "AAA", 2025, 5))
        # In the model input too (DA.GONE_IN_MODEL on, owner 5 Dec 2026), and not in the off-report rate:
        # the season with the move learns the same rate as the season without it.
        self.assertTrue(DA.GONE_IN_MODEL)
        self.assertEqual(ol["out"], 1.0)
        self.assertEqual(h.off_report_rate(2026), base.off_report_rate(2026))
        DA.GONE_IN_MODEL = False
        try:
            off = history(L)
            self.assertAlmostEqual(off.ol_out("AAA", 2025, 6)["out"], off.off_report_rate(2025), places=2)
            self.assertNotEqual(off.off_report_rate(2026), base.off_report_rate(2026))   # it would leak
        finally:
            DA.GONE_IN_MODEL = True

    def test_live_sleeper_roster_marks_a_lineman_gone(self):
        # Live week only (board_cards passes live_ol only then): Sleeper has him on BBB or as a free agent.
        h = history(league())
        sp = lambda team, active=True: {"1": {"full_name": "AAA Lineman One", "team": team, "position": "OT",  # noqa: E731
                                              "fantasy_positions": ["OL"], "active": active}}
        ol = h.ol_out("AAA", 2025, 6, DC.live_ol_status(sp("BBB"), "AAA"))
        self.assertEqual([(x["name"], x["status"]) for x in ol["gone"]], [("AAA Lineman One", "now with BBB")])
        self.assertEqual(ol["out"], 1.0)
        self.assertEqual(h.ol_out("AAA", 2025, 6, DC.live_ol_status(sp(None), "AAA"))["gone"][0]["status"], "released")
        self.assertEqual(h.ol_out("AAA", 2025, 6, DC.live_ol_status(sp(None, False), "AAA"))["gone"], [])
        self.assertEqual(h.ol_out("AAA", 2025, 6, DC.live_ol_status(sp("AAA"), "AAA"))["gone"], [])
        self.assertEqual(h.ol_out("AAA", 2025, 6)["gone"], [])   # no live file: snap counts alone

    def test_live_status_only_without_a_report(self):
        L = league()
        h = history(L)
        live = {DC.norm_name("AAA Lineman One"): "IR", DC.norm_name("AAA Lineman Five"): "Questionable"}
        self.assertEqual(h.ol_out("AAA", 2025, 6, live)["out"], 1.0)
        L["extra"][2025]["ol_inj"] = [{"week": "6", "team": "AAA", "full_name": "AAA Lineman Three", "position": "T",
                                       "report_status": "Out"}]
        h2 = history(L)
        ol = h2.ol_out("AAA", 2025, 6, live)
        self.assertEqual(ol["out"], 1.0)
        self.assertEqual([x["name"] for x in ol["players"] if x["p_out"] > 0], ["AAA Lineman Three"])

    def test_live_ol_status_reads_sleeper_linemen(self):
        sp = {"1": {"team": "AAA", "position": "OT", "full_name": "AAA Lineman One", "injury_status": "IR"},
              "2": {"team": "AAA", "position": "WR", "full_name": "Somebody", "injury_status": "Out"},
              "3": {"team": "BBB", "position": "G", "full_name": "B Guard", "injury_status": "Out"}}
        self.assertEqual(DC.live_ol_status(sp, "AAA"), {DC.norm_name("AAA Lineman One"): "IR"})


class QBRates(unittest.TestCase):
    def test_sack_rate_follows_the_qb_to_a_new_team(self):
        L = league(qb_sack={"MOVER": 0.20}, moves={(2024, "BBB"): "MOVER", (2025, "CCC"): "MOVER"})
        h = history(L)
        lg = h.league(2025, 3)
        r = h.qb_rates("MOVER", 2025, 3, lg)
        self.assertGreater(r["db"], 200)       # his 2024 games with BBB count (at half weight)
        self.assertGreater(r["sack"], 1.8 * lg["sack"] if lg["sack"] < 0.09 else lg["sack"])
        f = DC.features(h, h.games[(2025, 3, "CCC")]["opp"], 2025, 3, starter="MOVER")
        self.assertGreater(f["x"]["qb_sack"], 0.4)

    def test_unknown_qb_is_league_average(self):
        h = history(league())
        lg = h.league(2025, 3)
        r = h.qb_rates("NOBODY", 2025, 3, lg)
        self.assertAlmostEqual(r["sack"], lg["sack"])
        self.assertAlmostEqual(r["int"], lg["int"])

    def test_learns_that_the_qb_drives_sacks(self):
        qbs = {"AAA-QB": 0.03, "BBB-QB": 0.06, "CCC-QB": 0.09, "DDD-QB": 0.12}
        h = history(league(qb_sack=qbs, weeks=17, seed=3))
        rows = DC.training_rows(h, {2024, 2025})
        m = DC.DefComponents(rows, SCORING, 2025, 17, spec={"sack": ("qb_sack",)})
        self.assertGreater(m.coef["sack"][1], 0.4)
        lo = m.project(h, h.games[(2025, 17, "AAA")]["opp"], 2025, 17)["counts"]["sack"]
        hi = m.project(h, h.games[(2025, 17, "DDD")]["opp"], 2025, 17)["counts"]["sack"]
        self.assertGreater(hi, lo)


class Solver(unittest.TestCase):
    def test_poisson_recovers_coefficients(self):
        rnd = random.Random(7)
        X, y = [], []
        for _ in range(3000):
            x = rnd.uniform(-1, 1)
            lam = math.exp(0.8 + 0.5 * x)
            # Poisson draw (Knuth)
            L, k, p = math.exp(-lam), 0, 1.0
            while True:
                p *= rnd.random()
                if p <= L:
                    break
                k += 1
            X.append([1.0, x]); y.append(k)
        b = DC.poisson_fit(X, y, [1.0] * len(y), ridge=0.0)
        self.assertAlmostEqual(b[0], 0.8, delta=0.06)
        self.assertAlmostEqual(b[1], 0.5, delta=0.08)


class Card(unittest.TestCase):
    def test_card_shows_components_and_drivers(self):
        L = league()
        L["extra"][2025]["ol_inj"] = [{"week": "8", "team": "BBB", "full_name": "BBB Lineman One", "position": "T",
                                       "report_status": "Doubtful"}]
        h = history(L)
        rows = DC.training_rows(h, {2024, 2025})
        m = DC.DefComponents(rows, SCORING, 2025, 8)
        team = h.games[(2025, 8, "BBB")]["opp"]
        c = DC.card(m, h, team, 2025, 8, starter_name="B Quarterback",
                    def_state={"d_rush": 0.2, "out": [{"name": "Edge Guy", "pos": "DE", "status": "Out"}]})
        self.assertEqual(c["opp"], "BBB")
        for k in ("sacks", "int", "fum_rec", "def_td"):
            self.assertIn(k, c["components"])
        self.assertAlmostEqual(c["total"], sum(c["points"].values()), delta=0.1)
        self.assertEqual(c["opp_line"]["starters_out"], 1.0)
        self.assertEqual(c["opp_line"]["out"][0]["name"], "BBB Lineman One")
        self.assertEqual(c["defense"]["key_out"][0]["name"], "Edge Guy")
        self.assertIsNotNone(c["opp_qb"]["sack_pct"])
        self.assertTrue(any("B Quarterback" in n for n in c["notes"]))
        self.assertTrue(any("BBB line starters out" in n for n in c["notes"]))

    def test_card_keeps_gone_players_out_of_the_out_lists(self):
        # Gone linemen and defenders have their own fields (ol_gone, def_gone) and note, so the page's
        # "Line starters out" / key_out lists show injured players only.
        L = league()
        for r in L["extra"][2025]["ol_snaps"]:
            if int(r["week"]) == 7 and r["team"] == "BBB" and r["player"] == "BBB Lineman Two":
                r["team"] = "CCC"
        h = history(L)
        m = DC.DefComponents(DC.training_rows(h, {2024, 2025}), SCORING, 2025, 8)
        team = h.games[(2025, 8, "BBB")]["opp"]
        c = DC.card(m, h, team, 2025, 8, def_state={"d_rush": 0.2, "out": [], "gone": [
            {"name": "Edge Guy", "pos": "DE", "status": "now with CCC"}]})
        self.assertEqual([x["name"] for x in c["opp_line"]["ol_gone"]], ["BBB Lineman Two"])
        self.assertFalse(any(x["name"] == "BBB Lineman Two" for x in c["opp_line"]["out"]))
        self.assertEqual(c["defense"]["key_out"], [])
        self.assertEqual(c["defense"]["def_gone"][0]["status"], "now with CCC")
        self.assertFalse(any("line starters out" in n and "Lineman Two" in n for n in c["notes"]))
        self.assertTrue(any(n == "No longer on BBB's line: BBB Lineman Two (now with CCC)." for n in c["notes"]))

    def test_card_never_raises(self):
        h = history(league())
        self.assertIsNone(DC.card(None, h, "AAA", 2025, 8))
        self.assertIsNone(DC.card(DC.DefComponents([], SCORING, 2025, 8), h, "ZZZ", 2025, 8))


class KdefHook(unittest.TestCase):
    def test_hook_off_by_default_and_used_when_on(self):
        import kdef
        from test_kdef import defense_ctx
        ctx, _ = defense_ctx()
        old = kdef.DefenseModel(ctx)
        self.assertIsNone(old.components)
        same = kdef.DefenseModel(ctx, components=lambda t, w: None)   # None: the fitted line
        for t in ("T0", "T1", "T5"):
            self.assertEqual(old.project(t, 9), same.project(t, 9))
        self.assertEqual(old.coef, same.coef)
        on = kdef.DefenseModel(ctx, components=lambda t, w: 11.5 if t == "T0" else None)
        self.assertEqual(on.project("T0", 9), 11.5)
        self.assertEqual(on.project("T1", 9), old.project("T1", 9))
        self.assertIsNone(on.project("T0", 99))   # no game: still None


class NoNumpy(unittest.TestCase):
    def test_runs_with_numpy_hidden(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "numpy.py").write_text("raise ImportError('numpy is hidden')\n")
            code = textwrap.dedent(f"""
                import sys
                sys.path[:0] = [{str(ROOT / 'scripts')!r}, {str(ROOT / 'tests')!r}]
                try:
                    import numpy
                    raise SystemExit('numpy importable')
                except ImportError:
                    pass
                import test_def_components as T
                import def_components as DC
                h = T.history(T.league())
                m = DC.DefComponents(DC.training_rows(h, {{2024, 2025}}), T.SCORING, 2025, 8)
                p = m.project(h, "AAA", 2025, 8)
                assert p["total"] > 0, p
                print("ok")
            """)
            env = {**os.environ, "PYTHONPATH": d}
            r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, timeout=300)
            self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
            self.assertIn("ok", r.stdout)


if __name__ == "__main__":
    unittest.main()
