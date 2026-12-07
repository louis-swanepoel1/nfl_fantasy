"""Offline tests for QB rushing (scripts/qb_rush.py) and availability (scripts/qb_avail.py).

Synthetic data only, no network.
    python -m unittest tests.test_qb_rush -v
"""
import io
import random
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import qb_avail as A  # noqa: E402
import qb_context as C  # noqa: E402
import qb_rush as R  # noqa: E402

SCORING = {"rush_yd": 0.1, "rush_td": 6.0, "rush_40p": 1.0, "rush_td_40p": 1.0, "rush_td_50p": 1.0}
TEAMS = ["AAA", "BBB", "CCC", "DDD", "EEE", "FFF"]
SEASONS = (2023, 2024, 2025, 2026)


def vec(**kw):
    v = [0.0] * len(R.V)
    for k, x in kw.items():
        v[R.IV[k]] = x
    v[R.IV["plays"]] = kw.get("db", 0) + kw.get("run", 0) + kw.get("kneel", 0)
    v[R.IV["first_s"]], v[R.IV["last_s"]] = 3600, 60
    return v


def tvec(**kw):
    v = [0.0] * len(R.T)
    for k, x in kw.items():
        v[R.IT[k]] = x
    return v


def league(mobile="AAA", sneaker="BBB", last_week_2026=11, future=False):
    """Six teams, one QB each, four seasons. AAA's QB runs 8 designed runs a game;
    BBB's takes most of his team's goal-line rushes (a sneak QB) but runs little elsewhere."""
    rnd = random.Random(3)
    pbp, schedule = {}, []
    for s in SEASONS:
        qb, team = {}, {}
        for w in range(1, 19):
            order = TEAMS[:]
            rnd.shuffle(order)
            for a, b in zip(order[::2], order[1::2]):
                schedule.append({"season": str(s), "week": str(w), "home_team": a, "away_team": b,
                                 "spread_line": "3", "total_line": "44", "gameday": "2026-09-13", "gametime": "13:00"})
                if s == 2026 and w > last_week_2026 and not future:
                    continue
                for t in (a, b):
                    runs = 8 if t == mobile else 2
                    gl = 3 if t == sneaker else 0.3
                    qb[f"{w}|{t}"] = {f"QB-{t}": vec(db=36, scr=2, scr_yds=14, run=runs, run_yds=runs * 5,
                                                     run_td=0.4 if t == mobile else 0.1, gl=gl,
                                                     gl_td=gl * 0.5, kneel=1, kneel_yds=-1, r40=0.05)}
                    team[f"{w}|{t}"] = tvec(rush=26, gl_rush=3.5, gl_td=1.5, plays=62, qb_gl=gl)
        pbp[s] = {"qb": qb, "team": team}
    return pbp, schedule


def model(**kw):
    pbp, schedule = league(**kw)
    return R.RushModel(pbp, schedule, SCORING, starter=lambda t, s, w: f"QB-{t}")


class Aggregate(unittest.TestCase):
    HEAD = ("season_type,week,posteam,defteam,play_type,two_point_attempt,yardline_100,yards_gained,"
            "game_seconds_remaining,score_differential,qb_dropback,qb_spike,qb_scramble,sack,qb_kneel,"
            "rush_attempt,pass_attempt,rush_touchdown,passer_id,passer_player_id,rusher_player_id,ydstogo\n")

    def test_designed_runs_scrambles_kneels_and_goal_line(self):
        rows = [
            "REG,1,AAA,BBB,pass,0,40,8,3500,0,1,0,0,0,0,0,1,0,QB1,QB1,,10",      # pass: a dropback
            "REG,1,AAA,BBB,run,0,30,12,3400,0,1,0,1,0,0,1,0,0,QB1,,QB1,10",      # scramble
            "REG,1,AAA,BBB,run,0,3,3,3000,0,0,0,0,0,0,1,0,1,,,QB1,1",            # designed goal-line sneak TD
            "REG,1,AAA,BBB,run,0,4,1,2900,0,0,0,0,0,0,1,0,0,,,RB1,2",            # RB goal-line run
            "REG,1,AAA,BBB,run,0,60,45,2000,10,0,0,0,0,0,1,0,0,,,QB1,10",        # designed 45-yarder, leading
            "REG,1,AAA,BBB,qb_kneel,0,70,-1,20,10,0,0,0,0,1,1,0,0,,,QB1,10",     # kneel-down
            "REG,1,AAA,BBB,run,1,2,2,1000,0,0,0,0,0,0,1,0,1,,,QB1,2",           # two-point try: ignored
            "REG,1,AAA,BBB,run,0,50,30,1500,0,0,0,0,0,0,1,0,0,,,RB1,10",         # RB run: not a QB
        ]
        agg = R.aggregate(io.StringIO(self.HEAD + "\n".join(rows) + "\n"))
        v = agg["qb"]["1|AAA"]["QB1"]
        g = lambda k: v[R.IV[k]]  # noqa: E731
        self.assertEqual((g("db"), g("scr"), g("scr_yds")), (2, 1, 12))
        self.assertEqual((g("run"), g("run_yds"), g("run_td")), (2, 48, 1))
        self.assertEqual((g("kneel"), g("kneel_yds")), (1, -1))
        self.assertEqual((g("gl"), g("gl_td"), g("short"), g("r40"), g("lead_run")), (1, 1, 1, 1, 1))
        self.assertEqual((g("plays"), g("first_s"), g("last_s")), (5, 3500, 20))
        self.assertNotIn("RB1", agg["qb"]["1|AAA"])
        tv = agg["team"]["1|AAA"]
        self.assertEqual((tv[R.IT["gl_rush"]], tv[R.IT["qb_gl"]], tv[R.IT["gl_td"]]), (2, 1, 1))


class Rushing(unittest.TestCase):
    def setUp(self):
        self.m = model()

    def test_mobile_qb_projects_more_rushing(self):
        a = self.m.project("QB-AAA", "AAA", 2026, 12)
        c = self.m.project("QB-CCC", "CCC", 2026, 12)
        self.assertGreater(a["stats"]["designed"], 2 * c["stats"]["designed"])
        self.assertGreater(a["pts"], c["pts"] + 1)

    def test_goal_line_share_drives_touchdowns(self):
        b = self.m.project("QB-BBB", "BBB", 2026, 12, raw=True)
        c = self.m.project("QB-CCC", "CCC", 2026, 12, raw=True)
        self.assertGreater(b["gl_share"], 0.5)
        self.assertGreater(b["stats"]["rush_td"], 2 * c["stats"]["rush_td"])

    def test_point_in_time(self):
        """Games from the week projected or later never change it."""
        now = model(last_week_2026=11).project("QB-AAA", "AAA", 2026, 12, raw=True)
        later = model(future=True).project("QB-AAA", "AAA", 2026, 12, raw=True)
        self.assertEqual(now["stats"], later["stats"])

    def test_dropbacks_drive_scrambles(self):
        lo = self.m.project("QB-CCC", "CCC", 2026, 12, dropbacks=25)
        hi = self.m.project("QB-CCC", "CCC", 2026, 12, dropbacks=45)
        self.assertGreater(hi["stats"]["scrambles"], lo["stats"]["scrambles"])

    def test_no_history_gets_the_prior(self):
        x = self.m.project("ROOKIE", "AAA", 2026, 12)
        self.assertIsNotNone(x)
        self.assertGreater(x["stats"]["designed"], 0)

    def test_parts_sum_to_points(self):
        x = self.m.project("QB-AAA", "AAA", 2026, 12)
        self.assertAlmostEqual(x["pts"], sum(x["parts"].values()), places=2)
        self.assertEqual(set(x["parts"]) - set(R.RUSH_KEYS), set())


# ---------------------------------------------------------------------------
# Availability
# ---------------------------------------------------------------------------
def avail_league(q_rate=0.5, seed=5, move_week=None):
    """Two teams over three seasons, QB1 and QB2 each. QB1 is Questionable in a fifth of
    weeks and then sits with chance 1 - q_rate (QB2 starts). With move_week, AAA's QB2
    is listed first on CCC's dated chart that week (a trade)."""
    rnd = random.Random(seed)
    games, depth, injuries, kickoffs, rp = {}, {}, {}, {}, {}
    sched = []
    for s in (2024, 2025, 2026):
        depth[s], injuries[s], rp[s] = [], [], {"qb": {}, "run": {}, "def": {}}   # qb_proj's aggregate shape
        for w in range(1, 19):
            for t, o in (("AAA", "BBB"), ("CCC", "DDD")):
                sched.append({"season": str(s), "week": str(w), "home_team": t, "away_team": o, "spread_line": "0"})
                for team in (t, o):
                    ko = datetime(s, 9, 1, 17, tzinfo=timezone.utc).replace(day=1 + (w % 27))
                    kickoffs[(s, w, team)] = ko
                    q1, q2 = f"{team}-1", f"{team}-2"
                    # 2026 charts are dated snapshots (as nflverse's are from 2025), a day before kickoff
                    when = (ko.replace(hour=1)).strftime("%Y-%m-%dT%H:%M:%SZ") if s == 2026 else w
                    depth[s].append((when, team, q1, q1, 1))
                    depth[s].append((when, team, q2, q2, 2))
                    questionable = rnd.random() < 0.2
                    if questionable:
                        injuries[s].append({"week": w, "team": team, "gsis_id": q1, "report_status": "Questionable",
                                            "practice_status": "Limited Participation in Practice", "position": "QB"})
                    if s == 2026 and w >= 12:
                        continue
                    sits = questionable and rnd.random() > q_rate
                    starter = q2 if sits else q1
                    played = {starter: {"name": starter, "db": 35, "epa": 0.0}}
                    if not sits and rnd.random() < 0.1:
                        played[q2] = {"name": q2, "db": 3, "epa": 0.0}
                    games[(s, w, team)] = played
                    rp[s]["qb"][f"{w}|{team}"] = {q: [v["db"]] + [0.0] * 14 for q, v in played.items()}
    if move_week:
        s, w = move_week
        when = kickoffs[(s, w, "CCC")].replace(hour=1).strftime("%Y-%m-%dT%H:%M:%SZ")
        depth[s] = [x for x in depth[s] if not (x[0] == when and x[1] == "AAA" and x[2] == "AAA-2")]
        depth[s].append((when, "CCC", "AAA-2", "AAA-2", 0))
    ctx = C.QBContext(games, depth, injuries, kickoffs)
    return A.build(ctx, A.games_from_qbproj(rp), injuries, sched)


class Availability(unittest.TestCase):
    def test_questionable_starter_less_certain(self):
        av = avail_league(q_rate=0.4)
        healthy = next(w for w in range(12, 19) if not av.ctx.status.get((2026, w, "AAA-1")))
        q = next((w for w in range(12, 19) if av.ctx.status.get((2026, w, "AAA-1")) == "Questionable"), None)
        h = av.start_prob("AAA-1", "AAA", 2026, healthy)
        self.assertEqual(h["role"], "starter")
        self.assertGreater(h["p_start"], 0.8)
        if q is None:   # make one
            av.ctx.status[(2026, 13, "AAA-1")] = "Questionable"
            av.practice[(2026, 13, "AAA-1")] = "Limited Participation in Practice"
            q = 13
        x = av.start_prob("AAA-1", "AAA", 2026, q)
        self.assertLess(x["p_start"], 0.75)
        b = av.start_prob("AAA-2", "AAA", 2026, q)
        self.assertEqual(b["role"], "backup")
        self.assertGreater(b["p_start"], 0.2)
        # given he took a snap, a questionable starter's backup most likely started
        self.assertGreater(b["p_start_if_on"], 0.5)
        hb = av.start_prob("AAA-2", "AAA", 2026, healthy)
        self.assertLess(hb["p_start_if_on"], b["p_start_if_on"])
        self.assertLess(hb["p_field"], 0.4)

    def test_learned_from_earlier_weeks_only(self):
        av = avail_league()
        t11 = av.tables(2026, 11)
        n = t11["n"]
        av.cases()  # every played team-week
        self.assertTrue(all(c[0] < 2026 or c[1] < 11 for c in av.cases() if (c[0], c[1]) < (2026, 11)))
        self.assertLess(n, len(av.cases()))
        self.assertEqual(av.tables(2025, 3)["n"], sum(1 for c in av.cases() if (c[0], c[1]) < (2025, 3)))

    def test_traded_qb_starts_for_new_team(self):
        av = avail_league(move_week=(2026, 14))
        x = av.start_prob("AAA-2", "AAA", 2026, 14)
        self.assertTrue(x["moved"])
        self.assertEqual((x["team"], x["role"]), ("CCC", "starter"))
        self.assertEqual(av.starter_team("AAA-2", "AAA", 2026, 13), None)

    def test_expected_if_on_mixes_start_and_relief(self):
        av = avail_league(q_rate=0.4)
        rel = av.relief_mean(2026)
        self.assertGreaterEqual(rel, 0.0)
        st = av.expected_if_on("AAA-1", "AAA", 2026, 15, 20.0)
        bk = av.expected_if_on("AAA-2", "AAA", 2026, 15, 20.0)
        self.assertGreater(st, bk)
        self.assertLessEqual(st, 20.0)
        self.assertGreaterEqual(bk, min(rel, 20.0) - 1e-9)

    def test_as_starter_drops_the_backup_share(self):
        """qb_proj.project(..., as_starter=True): a full game, the base of qb_av's mix."""
        import qb_proj
        import test_qb_proj as TQ
        pbp, stats, schedule = TQ.league()
        pj = qb_proj.QBProjector(pbp, stats, schedule, TQ.SCORING,
                                 starter=lambda t, s, w: "QB-AAA" if t == "AAA" else f"QB-{t}")
        backup = pj.project("QB-BBB", "AAA", 2026, 12)
        full = pj.project("QB-BBB", "AAA", 2026, 12, as_starter=True)
        self.assertEqual((backup["role"], full["role"]), ("backup", "starter"))
        self.assertGreater(full["pts"], backup["pts"])
        self.assertEqual(pj.project("QB-AAA", "AAA", 2026, 12, as_starter=True)["pts"],
                         pj.project("QB-AAA", "AAA", 2026, 12)["pts"])   # a starter is unchanged

    def test_probabilities_are_bounded(self):
        av = avail_league()
        for q in ("AAA-1", "AAA-2", "NOBODY"):
            x = av.start_prob(q, "AAA", 2026, 15)
            for k in ("p_start", "p_field", "p_start_if_on", "p_full"):
                self.assertGreaterEqual(x[k], 0.0)
                self.assertLessEqual(x[k], 1.0)
            self.assertLessEqual(x["p_start"], x["p_field"] + 1e-9)



class StarterTie(unittest.TestCase):
    """Who started a team-game whose two QBs tie on dropbacks and plays (2021 W5 SEA: Wilson hurt, Smith on,
    19 and 19). The answer used to be the first of a set's order, so qb_ps and qb_av followed the process's
    hash seed (BACKLOG §3, 7 Dec 2026). Now: the man who dropped back first (qb_context's play-by-play order),
    then the lower gsis id, whatever order the inputs come in."""

    @staticmethod
    def avail(order, first="Z-START"):
        play_order = [first] + [q for q in ("A-RELIEF", "Z-START") if q != first]
        ctx = C.QBContext({(2025, 5, "AAA"): {q: {"name": q, "db": 19, "epa": 0.0} for q in play_order}}, {}, {}, {})
        rp = {2025: {"qb": {"5|AAA": {q: [19.0] + [0.0] * 14 for q in order}},
                     "run": {"5|AAA": {q: [1.0] for q in reversed(order)}}}}
        return A.Avail(ctx, A.games_from_qbproj(rp), {}, {})

    def test_the_first_to_drop_back_started_in_any_input_order(self):
        for order in (["A-RELIEF", "Z-START"], ["Z-START", "A-RELIEF"]):
            av = self.avail(order)
            qbs = av.games[(2025, 5, "AAA")]
            self.assertEqual(qbs["A-RELIEF"], qbs["Z-START"])                     # a true tie: (19, 20) each
            self.assertEqual(list(qbs), ["A-RELIEF", "Z-START"])                 # dict order never follows the input's
            self.assertEqual(av.game_starter(2025, 5, "AAA", qbs), "Z-START", order)
            for q in (dict(reversed(list(qbs.items()))), dict(qbs)):
                self.assertEqual(av.game_starter(2025, 5, "AAA", q), "Z-START")

    def test_game_dicts_never_follow_set_order(self):
        ids = [f"QB-{i}" for i in range(8)]
        rp = {2025: {"qb": {f"{w}|AAA": {q: [5.0] for q in reversed(ids)} for w in range(1, 9)},
                     "run": {f"{w}|AAA": {q: [1.0] for q in ids} for w in range(8, 0, -1)}}}
        games = A.games_from_qbproj(rp)
        self.assertEqual(list(games), [(2025, w, "AAA") for w in range(1, 9)])   # sorted by "week|team"
        self.assertTrue(all(list(v) == ids for v in games.values()))

    def test_no_play_order_goes_to_the_lower_id(self):
        av = self.avail(["Z-START", "A-RELIEF"])
        av.ctx.games.clear()
        qbs = av.games[(2025, 5, "AAA")]
        for q in (qbs, dict(reversed(list(qbs.items())))):
            self.assertEqual(av.game_starter(2025, 5, "AAA", q), "A-RELIEF")


if __name__ == "__main__":
    unittest.main()
