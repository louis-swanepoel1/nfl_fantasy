"""Offline tests for defensive absences and the QB-vs-defense block (scripts/def_absences.py).

Synthetic data only, no network.
    python -m unittest tests.test_def_absences -v
"""
import copy
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import def_absences as DA  # noqa: E402
import qb_proj as QP  # noqa: E402
import test_qb_proj as TQ  # noqa: E402


# derived_kdef ships on (owner, 28 Dec 2026): this module tests its logic at today's constants; the derived values
# and their readers are tested in tests/test_derived_kdef.py.
import derived_kdef as _DK  # noqa: E402
_DK_ON = _DK.ON


def setUpModule():
    _DK.ON = False


def tearDownModule():
    _DK.ON = _DK_ON

TEAMS = TQ.TEAMS
ROSTER = [("Star Rusher", "DE", 0.9, 5), ("Other Edge", "DE", 0.8, 2), ("Tackle One", "DT", 0.7, 1),
          ("Corner One", "CB", 0.95, 0), ("Corner Two", "CB", 0.9, 0), ("Safety One", "S", 1.0, 0)]


def defense_data(seasons=(2025, 2026), last=11, out=None, report_through=None):
    """Every team plays every week 1..last with the same six defenders. out: {(s, w, team, name): status}
    lists a player on that week's report; "Out"/"Doubtful"/"IR-gone" players don't play."""
    out = out or {}
    data = {}
    for s in seasons:
        snaps, pfr, inj = [], [], []
        for w in range(1, max(last, report_through or 0) + 1):
            for t in TEAMS:
                for name, pos, pct, prs in ROSTER:
                    st = out.get((s, w, t, name))
                    if st:
                        inj.append({"week": str(w), "team": t, "gsis_id": "", "full_name": name, "position": pos,
                                    "report_status": "" if st == "IR-gone" else st, "practice_status": "",
                                    "report_primary_injury": ""})
                        if st in ("Out", "Doubtful", "IR-gone"):
                            continue
                    if w > last:
                        continue   # the report is out, the game isn't played yet
                    pid = name.replace(" ", "")[:6] + t
                    snaps.append({"game_type": "REG", "week": str(w), "player": name, "pfr_player_id": pid, "team": t,
                                  "position": pos, "defense_pct": str(pct), "defense_snaps": "50"})
                    pfr.append({"game_type": "REG", "week": str(w), "team": t, "opponent": "", "pfr_player_id": pid,
                                "pfr_player_name": name, "def_pressures": str(prs), "def_sacks": str(prs / 5),
                                "def_times_hitqb": "0", "def_times_hurried": "0", "def_ints": "0"})
        data[s] = {"snaps": snaps, "pfr": pfr, "inj": inj}
    # "IR-gone": listed only to drop him from snaps; real IR players are off the report
    for s, d in data.items():
        d["inj"] = [r for r in d["inj"] if r["report_status"]]
    return data


def schedule(seasons=(2025, 2026), last=12):
    out = []
    for s in seasons:
        for w in range(1, last + 1):
            for a, b in zip(TEAMS[::2], TEAMS[1::2]):
                out.append({"season": str(s), "week": str(w), "home_team": a, "away_team": b, "game_type": "REG",
                            "spread_line": "3", "total_line": "48", "home_score": "", "away_score": ""})
    return out


class PointInTime(unittest.TestCase):
    def test_later_reports_and_games_never_change_a_week(self):
        out = {(2026, 9, "AAA", "Star Rusher"): "Out"}
        a = DA.Absences(defense_data(out=out, last=8, report_through=9), schedule())
        before = copy.deepcopy(a.state("AAA", 2026, 9))
        later = dict(out)
        later.update({(2026, 10, "AAA", "Corner One"): "Out", (2026, 11, "AAA", "Star Rusher"): "Questionable"})
        b = DA.Absences(defense_data(out=later, last=11), schedule())
        self.assertEqual(before, b.state("AAA", 2026, 9))

    def test_window_is_before_the_week(self):
        a = DA.Absences(defense_data(), schedule())
        win = a.window("AAA", 2026, 5)
        self.assertTrue(all(g < (2026, 5) for g in win))
        self.assertEqual(len(win), DA.DEF_GAMES)
        self.assertIsNone(DA.Absences(defense_data(seasons=(2026,)), schedule()).state("AAA", 2026, 1))


class Detection(unittest.TestCase):
    def test_listed_out_star_rusher(self):
        a = DA.Absences(defense_data(out={(2026, 9, "AAA", "Star Rusher"): "Out"}), schedule())
        st = a.state("AAA", 2026, 9)
        self.assertAlmostEqual(st["d_rush"], 5 / 8, places=3)   # 5 of the 8 pressures a game
        self.assertEqual(st["out"][0]["name"], "Star Rusher")
        self.assertEqual(st["out"][0]["p_out"], 1.0)
        self.assertTrue(st["out"][0]["top_rusher"])
        self.assertEqual(a.state("BBB", 2026, 9)["out"], [])

    def test_questionable_plays(self):
        a = DA.Absences(defense_data(out={(2026, 9, "AAA", "Star Rusher"): "Questionable"}), schedule())
        self.assertEqual(a.state("AAA", 2026, 9)["d_rush"], 0.0)

    def test_off_report_absence(self):
        # Missed week 8 while off the report (injured reserve): out for week 9 with the learned chance.
        a = DA.Absences(defense_data(out={(2026, 8, "AAA", "Star Rusher"): "IR-gone"}), schedule())
        st = a.state("AAA", 2026, 9)
        x = st["out"][0]
        self.assertEqual(x["name"], "Star Rusher")
        self.assertTrue(0 < x["p_out"] < 1)
        self.assertGreater(st["rush_out"], 0.3)

    def test_back_from_absence(self):
        out = {(2026, w, "AAA", "Star Rusher"): "Out" for w in (5, 6, 7)}
        a = DA.Absences(defense_data(out=out), schedule())
        st = a.state("AAA", 2026, 9)
        self.assertGreater(st["rush_back"], 0)
        self.assertLess(st["d_rush"], 0)

    def test_live_sleeper_status_only_before_the_report(self):
        a = DA.Absences(defense_data(last=11), schedule())
        live = {"starrusher": "IR"}
        st = a.state("AAA", 2026, 12, live)
        self.assertEqual(st["report"], "Sleeper")
        self.assertEqual(st["out"][0]["status"], "IR")
        # once the nflverse report for the week exists, Sleeper is ignored
        b = DA.Absences(defense_data(last=11, out={(2026, 11, "BBB", "Tackle One"): "Questionable"}), schedule())
        self.assertEqual(b.state("AAA", 2026, 11, live)["out"], [])


def add_mover(data, name="Moved Edge", pid="MOVED1", frm="AAA", to="BBB", move_week=7, season=2026, last=11,
              prs=4, seasons=(2025, 2026)):
    """A defender (one pfr id) who plays for `frm` until move_week - 1 of `season` (and every
    earlier season's week), then for `to` from move_week: a trade or a release and signing."""
    for s in seasons:
        for w in range(1, last + 1):
            if s > season or (s == season and w >= move_week):
                t = to
            else:
                t = frm
            data[s]["snaps"].append({"game_type": "REG", "week": str(w), "player": name, "pfr_player_id": pid,
                                     "team": t, "position": "DE", "defense_pct": "0.85", "defense_snaps": "50"})
            data[s]["pfr"].append({"game_type": "REG", "week": str(w), "team": t, "opponent": "", "pfr_player_id": pid,
                                   "pfr_player_name": name, "def_pressures": str(prs), "def_sacks": str(prs / 5),
                                   "def_times_hitqb": "0", "def_times_hurried": "0", "def_ints": "0"})
    return data


class Gone(unittest.TestCase):
    """Traded or released defenders (owner, 5 Dec 2026: a traded tackle was listed as out for
    his old team). Gone is certain, kept apart from injured players, in the model's shares
    (GONE_IN_MODEL, owner's rule) and not part of the missed-a-game chance."""

    def _gone(self, st, name="Moved Edge"):
        return next((x for x in st["gone"] if x["name"] == name), None)

    def test_played_for_another_team_is_gone(self):
        a = DA.Absences(add_mover(defense_data()), schedule())
        st = a.state("AAA", 2026, 9)
        x = self._gone(st)
        self.assertEqual((x["p_out"], x["status"], x["source"], x["gone"]), (1.0, "now with BBB", "roster", True))
        self.assertFalse(any(y["name"] == "Moved Edge" for y in st["out"]))   # not an injury absence
        self.assertEqual(a.moved_to("MOVED1", "AAA", 2026, 9), "BBB")
        # point-in-time: before his first game for BBB he is not gone (missed a game, off the report)
        self.assertIsNone(a.moved_to("MOVED1", "AAA", 2026, 7))
        # he is on BBB's defense, not missing from it
        b = a.state("BBB", 2026, 9)
        self.assertFalse(any(y["name"] == "Moved Edge" for y in b["out"] + b["gone"]))

    def test_same_week_on_two_teams_is_two_namesakes(self):
        data = add_mover(defense_data())                                  # MOVED1: AAA weeks 1-6, BBB 7-11
        data = add_mover(data, frm="AAA", to="AAA", move_week=99)         # and an AAA namesake every week
        a = DA.Absences(data, schedule())
        self.assertIsNone(a.moved_to("MOVED1", "AAA", 2026, 9))
        self.assertEqual(DA.moved_since([(2026, 7, "AAA"), (2026, 7, "BBB")], "AAA", 2026, 9), None)
        self.assertEqual(DA.moved_since([(2026, 6, "AAA"), (2026, 7, "BBB")], "AAA", 2026, 9), "BBB")

    def test_gone_players_not_in_off_report_counts(self):
        # The same seasons with and without a mid-season move: the learning counts are equal, so the
        # mover never joined the missed-a-game population; counting him (switch off) changes them.
        self.assertTrue(DA.GONE_IN_MODEL)
        seasons = (2024, 2025, 2026)
        base = DA.Absences(defense_data(seasons=seasons), schedule(seasons)).off_report_table(2026)
        moved = DA.Absences(add_mover(defense_data(seasons=seasons), season=2025, seasons=seasons),
                            schedule(seasons)).off_report_table(2026)
        self.assertEqual(moved["_n"], base["_n"])
        self.assertEqual(moved["unlisted"], base["unlisted"])
        DA.GONE_IN_MODEL = False
        self.addCleanup(setattr, DA, "GONE_IN_MODEL", True)
        leaked = DA.Absences(add_mover(defense_data(seasons=seasons), season=2025, seasons=seasons),
                             schedule(seasons)).off_report_table(2026)
        self.assertGreater(leaked["_n"]["unlisted"], base["_n"].get("unlisted", 0))

    def test_gone_share_leaves_the_defense(self):
        # On by default (owner, 5 Dec 2026: a fact is modelled): his whole measured share leaves the
        # defense, so a big rusher's departure weakens it and a small one's barely moves it.
        self.assertTrue(DA.GONE_IN_MODEL)
        seasons = (2024, 2025, 2026)
        got = {}
        for prs in (12, 1):
            a = DA.Absences(add_mover(defense_data(seasons=seasons), season=2026, seasons=seasons, prs=prs),
                            schedule(seasons))
            st = a.state("AAA", 2026, 9)
            x = self._gone(st)
            if x is not None:
                self.assertAlmostEqual(st["rush_out"], x["rush_share"], places=3)
            got[prs] = st["rush_out"]
        self.assertGreater(got[12], 0.4)
        self.assertLess(got[1], 0.15)
        # Off: the shares count him at the off-report chance instead; the display says gone either way.
        DA.GONE_IN_MODEL = False
        self.addCleanup(setattr, DA, "GONE_IN_MODEL", True)
        a = DA.Absences(add_mover(defense_data(seasons=seasons), season=2026, seasons=seasons, prs=12), schedule(seasons))
        st = a.state("AAA", 2026, 9)
        x = self._gone(st)
        self.assertAlmostEqual(st["rush_out"], round(a.off_report_table(2026)["unlisted"] * x["rush_share"], 4), places=3)
        self.assertEqual(x["p_out"], 1.0)

    def test_plain_missed_game_keeps_learned_chance(self):
        a = DA.Absences(defense_data(out={(2026, 8, "AAA", "Star Rusher"): "IR-gone"}), schedule())
        st = a.state("AAA", 2026, 9)
        x = st["out"][0]
        self.assertEqual(x["name"], "Star Rusher")
        self.assertFalse(x["gone"])
        self.assertTrue(0 < x["p_out"] < 1)
        self.assertEqual(x["status"], "missed last game, off the report")
        self.assertEqual(st["gone"], [])

    def _live_u(self, team, active=True):
        U = FakeU()
        U.sleeper_players = {"1": {"full_name": "Star Rusher", "team": team, "position": "DE",
                                   "fantasy_positions": ["DL"], "active": active}}
        DA._CACHE[id(U)] = DA.Absences(defense_data(last=11), schedule())
        self.addCleanup(DA._CACHE.pop, id(U), None)
        return U

    def test_live_sleeper_team_change_only_in_the_live_week(self):
        U = self._live_u("BBB")
        st = DA.defense_state(U, 2026, 12, "AAA")
        x = self._gone(st, "Star Rusher")
        self.assertEqual((x["status"], x["p_out"], x["source"]), ("now with BBB", 1.0, "roster"))
        self.assertEqual(st["out"], [])
        # he played the team's last game: live, his share leaves the defense too (training sees snaps only)
        self.assertAlmostEqual(st["rush_out"], x["rush_share"], places=3)
        # a replay of an earlier week never sees today's roster
        old = DA.defense_state(U, 2026, 9, "AAA")
        self.assertEqual((old["out"], old["gone"]), ([], []))
        # still on the team: nothing
        st = DA.defense_state(self._live_u("AAA"), 2026, 12, "AAA")
        self.assertEqual((st["out"], st["gone"]), ([], []))

    def test_live_free_agent_is_released(self):
        x = self._gone(DA.defense_state(self._live_u(None), 2026, 12, "AAA"), "Star Rusher")
        self.assertEqual(x["status"], "released")
        # a retired namesake (inactive, no team) is not a release
        self.assertEqual(DA.defense_state(self._live_u(None, active=False), 2026, 12, "AAA")["gone"], [])


class Effects(unittest.TestCase):
    def test_within_team_fit_finds_fewer_sacks_without_the_rusher(self):
        rnd = random.Random(3)
        seasons = (2021, 2022, 2023, 2024, 2025)
        out = {}
        for s in seasons:
            for t in TEAMS:
                for w in rnd.sample(range(2, 12), 3):
                    out[(s, w, t, "Star Rusher")] = "Out"
        a = DA.Absences(defense_data(seasons=seasons, out=out), schedule(seasons))
        outc = {}
        for s in seasons:
            for w in range(1, 12):
                for i, t in enumerate(TEAMS):
                    missing = (s, w, t, "Star Rusher") in out
                    db = 40
                    sack = db * 0.07 * (0.6 if missing else 1.0) * rnd.uniform(0.9, 1.1)
                    outc[(s, w, t)] = {"opp": TEAMS[i ^ 1], "db": db, "att": 36, "yds": 250, "td": 1.5, "int": 0.8,
                                       "sack": sack, "scr": 2, "prs": 8 * (0.4 if missing else 1), "pts": 22,
                                       "imp": 22}
        e = DA.fit_effects_fe(a, outc, 2026)["effects"]
        self.assertLess(e["sack"]["rush_raw"], -0.3)
        self.assertLess(e["prs"]["rush_raw"], -0.3)
        self.assertAlmostEqual(e["yds"]["rush_raw"], 0.0, places=6)

    def test_multipliers(self):
        st = {"d_rush": 0.3, "d_cov": 0.0}
        self.assertEqual(DA.multipliers(st, None), {k: 1.0 for k in DA.OUTCOMES})
        m = DA.multipliers(st, {"effects": {"sack": {"rush": -0.5, "cov": 0.0}, "prs": {"rush": -5, "cov": 0}}})
        self.assertAlmostEqual(m["sack"], 0.85)
        self.assertEqual(m["prs"], DA.CLIP[0])
        self.assertEqual(m["yds"], 1.0)


class FakeFetcher:
    def sleeper_players(self):
        raise OSError("no network in tests")


class FakeU:
    def __init__(self, current=2026):
        self.current, self.f, self.raw, self.schedule = current, FakeFetcher(), {}, []


KEYS = {"opp": str, "own_pts": float, "sleeper_pts": type(None), "dropbacks": float, "sacks": float,
        "rush_yds": float, "pass_yds": float, "pass_tds": float, "opp_factor": dict, "def_out": list, "def_gone": list, "notes": list}


class Display(unittest.TestCase):
    def setUp(self):
        self.U = FakeU()
        pj = TQ.projector()
        QP._CACHE[id(self.U)] = pj
        opp = TQ.opponent(pj, "AAA")
        data = defense_data(seasons=(2025, 2026), last=11, out={(2026, 11, opp, "Tackle One"): "Questionable"})
        self.opp = opp
        sched = [g for g in pj_schedule()]
        DA._CACHE[id(self.U)] = DA.Absences(data, sched)

    def tearDown(self):
        QP._CACHE.pop(id(self.U), None)
        DA._CACHE.pop(id(self.U), None)

    def test_contract(self):
        out = DA.qb_matchup(self.U, 2026, 12, "QB-AAA", "AAA")
        self.assertIsNotNone(out)
        self.assertEqual(set(out), set(KEYS))
        for k, t in KEYS.items():
            self.assertIsInstance(out[k], t, k)
        self.assertEqual(set(out["opp_factor"]), {"yds", "td", "int", "sack"})
        self.assertTrue(all(isinstance(v, float) for v in out["opp_factor"].values()))
        self.assertEqual(out["opp"], self.opp)
        self.assertTrue(out["notes"] and all(isinstance(n, str) for n in out["notes"]))
        for d in out["def_out"] + out["def_gone"]:
            self.assertEqual(set(d), {"name", "pos", "status", "note"})

    def test_out_player_listed(self):
        # The opponent's top rusher is out this week (on the report): he shows, with a note.
        data = defense_data(seasons=(2025, 2026), last=11, out={(2026, 11, self.opp, "Tackle One"): "Questionable"})
        data[2026]["inj"].append({"week": "12", "team": self.opp, "gsis_id": "", "full_name": "Star Rusher",
                                  "position": "DE", "report_status": "Out", "practice_status": "",
                                  "report_primary_injury": "Knee"})
        DA._CACHE[id(self.U)] = DA.Absences(data, pj_schedule())
        out = DA.qb_matchup(self.U, 2026, 12, "QB-AAA", "AAA")
        self.assertEqual(out["def_out"][0]["name"], "Star Rusher")
        self.assertIn("pressures", out["def_out"][0]["note"])
        self.assertTrue(any("without Star Rusher" in n for n in out["notes"]))

    def test_gone_player_worded_as_gone(self):
        # Gone players are in def_gone, never in def_out (the page's "Defenders out"); injured first.
        data = add_mover(defense_data(seasons=(2025, 2026), last=11), frm=self.opp,
                         to=next(t for t in TEAMS if t != self.opp), prs=12)
        for i, nm in enumerate(("Gone Two", "Gone Three")):
            data = add_mover(data, name=nm, pid=f"GONE{i}", frm=self.opp, to=next(t for t in TEAMS if t != self.opp),
                             prs=10)
        data[2026]["inj"].append({"week": "12", "team": self.opp, "gsis_id": "", "full_name": "Star Rusher",
                                  "position": "DE", "report_status": "Out", "practice_status": "",
                                  "report_primary_injury": "Knee"})
        DA._CACHE[id(self.U)] = DA.Absences(data, pj_schedule())
        out = DA.qb_matchup(self.U, 2026, 12, "QB-AAA", "AAA")
        self.assertEqual([d["name"] for d in out["def_out"]], ["Star Rusher"])
        self.assertEqual(len(out["def_gone"]), DA.MAX_GONE_SHOWN)
        d = next(d for d in out["def_gone"] if d["name"] == "Moved Edge")
        self.assertTrue(d["status"].startswith("now with "))
        self.assertNotIn("now with", d["note"])          # no bracketed repeat of the status
        self.assertNotIn("missed the last game", d["note"])
        note = next(n for n in out["notes"] if "no longer on" in n)
        self.assertTrue(note.startswith(f"{self.opp} without Star Rusher; "))
        self.assertIn(f"are no longer on {self.opp} (now with", note)
        self.assertNotIn("without Moved Edge", note)

    def test_no_raise_on_missing_data(self):
        self.assertIsNone(DA.qb_matchup(self.U, 2026, 12, "QB-AAA", "XXX"))
        self.assertIsNone(DA.qb_matchup(FakeU(), 2026, 12, "QB-AAA", "AAA"))
        self.assertIsNone(DA.qb_matchup(None, 2026, 12, None, None))
        rows = [{"season": 2026, "week": 12, "team": "ZZZ"}, {}]
        DA.add_factors(FakeU(), rows)
        self.assertEqual([(r["opp_rush_out"], r["opp_cov_out"]) for r in rows], [(0.0, 0.0), (0.0, 0.0)])

    def test_projection_unchanged_by_default(self):
        """ABS_EXP 0 (the default: the adjustment didn't earn its place) leaves qb_proj as it was."""
        pj = QP._CACHE[id(self.U)]
        base = pj.project("QB-AAA", "AAA", 2026, 12)["pts"]
        pj.def_adjust = lambda o, s, w: {"sack": 0.5, "yds": 1.2, "td": 1.2, "int": 0.8, "scr": 1.0}
        self.assertEqual(pj.project("QB-AAA", "AAA", 2026, 12)["pts"], base)
        try:
            QP.ABS_EXP = 1.0
            pj._cal.clear()
            adj = pj.project("QB-AAA", "AAA", 2026, 12, raw=True)
            QP.ABS_EXP = 0.0
            plain = pj.project("QB-AAA", "AAA", 2026, 12, raw=True)
            self.assertGreater(adj["stats"]["pass_yd"], plain["stats"]["pass_yd"])
            self.assertLess(adj["stats"]["pass_sack"], plain["stats"]["pass_sack"])
        finally:
            QP.ABS_EXP = 0.0
            pj.def_adjust = None
            pj._cal.clear()


def pj_schedule():
    return TQ.league()[2]


if __name__ == "__main__":
    unittest.main()
