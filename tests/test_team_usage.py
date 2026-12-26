"""Team usage (scripts/team_usage.py): last-4 window, shares, order, cap, failure."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import team_usage as TU  # noqa: E402

SC = {}


def pts(r, s, pos):
    return float(r.get("pts", 0))


def prow(pid, name, team, wk, pos="WR", tgt=0, rec=0, car=0, pts_=0.0):
    return {"player_id": pid, "player_display_name": name, "position": pos, "team": team, "week": str(wk),
            "season_type": "REG", "targets": str(tgt), "receptions": str(rec), "carries": str(car), "pts": pts_}


def trow(team, wk, tgt, car):
    return {"team": team, "week": str(wk), "season_type": "REG", "targets": str(tgt), "carries": str(car)}


def srow(name, team, wk, pct):
    return {"player": name, "team": team, "week": str(wk), "offense_pct": str(pct)}


def make(extra_players=()):
    teams = [trow("AAA", w, 30, 25) for w in range(1, 7)]
    players, snaps = [], []
    for w in range(1, 7):
        players.append(prow("g1", "Ann One", "AAA", w, tgt=6, rec=4, pts_=10))
        snaps.append(srow("Ann One", "AAA", w, 0.9))
        if w != 4 and w != 5:       # missed two of the last four team games
            players.append(prow("g2", "Bob Two", "AAA", w, tgt=3, rec=2, pts_=6))
            snaps.append(srow("Bob Two", "AAA", w, 0.6))
        players.append(prow("g3", "Cy Back", "AAA", w, pos="RB", car=10, tgt=1, rec=1, pts_=8))
        snaps.append(srow("Cy Back", "AAA", w, 0.7))
    players += list(extra_players)
    return players, teams, snaps


def run(players, teams, snaps, **kw):
    return TU.build(2026, players, teams, snaps, SC, points=pts, **kw)


class LastGame(unittest.TestCase):
    """Owner, 18 Dec 2026: "who got the most targets in the lac vs sf game": the team's last played game alone."""

    def make(self):
        players, teams, snaps = make()
        for p in players:
            p["opponent_team"] = "BBB"
        return players, teams, snaps

    def test_one_game_with_shares_of_that_games_totals(self):
        out = run(*self.make())
        ann = next(p for p in out["teams"]["AAA"]["WR"] if p["id"] == "g1")
        self.assertEqual(ann["l"]["tg"], 6)
        self.assertAlmostEqual(ann["l"]["ts"], 6 / 30, 3)          # of week 6's 30 team targets, not the window's 120
        self.assertEqual((ann["l"]["rc"], ann["l"]["pp"]), (4, 10.0))
        self.assertAlmostEqual(ann["l"]["sn"], 0.9)
        rb = out["teams"]["AAA"]["RB"][0]
        self.assertAlmostEqual(rb["l"]["cs"], 10 / 25, 3)
        self.assertEqual(out["last_games"]["AAA"], {"w": 6, "opp": "BBB"})

    def test_a_player_who_missed_it_shows_none_not_his_previous_game(self):
        players, teams, snaps = self.make()
        players = [p for p in players if not (p["player_id"] == "g2" and p["week"] == "6")]   # played week 3, missed week 6
        out = run(players, teams, snaps)
        bob = next(p for p in out["teams"]["AAA"]["WR"] if p["id"] == "g2")
        self.assertNotIn("l", bob)
        self.assertEqual(bob["g4"], 1)                              # still in the last-4 window

    def test_board_stays_small_one_game_only(self):
        out = run(*self.make())
        self.assertLessEqual(set(next(iter(out["teams"]["AAA"]["WR"]))["l"]), {"sn", "tg", "ts", "rc", "ca", "cs", "rz", "pp"})


class TeamUsage(unittest.TestCase):
    def test_window_and_shares(self):
        out = run(*make())
        self.assertEqual(out["through_week"], 6)
        a = out["teams"]["AAA"]["WR"]
        ann = next(p for p in a if p["id"] == "g1")
        self.assertEqual((ann["g4"], ann["tg4"], ann["rc4"]), (4, 24, 16))
        self.assertAlmostEqual(ann["ts4"], 24 / 120, 3)       # his targets over the team's four games
        self.assertAlmostEqual(ann["sn4"], 0.9)
        self.assertEqual(ann["pp4"], 10.0)
        self.assertEqual(ann["rt4"], None)
        rb = out["teams"]["AAA"]["RB"][0]
        self.assertAlmostEqual(rb["cs4"], 40 / 100, 3)
        self.assertLessEqual(sum(p["ts4"] for p in a) + rb["ts4"], 1.0)

    def test_missed_games_and_sort(self):
        out = run(*make())
        bob = next(p for p in out["teams"]["AAA"]["WR"] if p["id"] == "g2")
        self.assertEqual(bob["g4"], 2)                          # weeks 3 and 6 only; weeks 4-5 were missed
        self.assertEqual(bob["tg4"], 6)
        self.assertEqual([p["id"] for p in out["teams"]["AAA"]["WR"]], ["g1", "g2"])   # by snap share

    def test_only_published_team_games_count(self):
        players, teams, snaps = make()
        players.append(prow("g9", "Old Man", "AAA", 2, tgt=9, pts_=5))   # outside the last 4 (weeks 3-6)
        snaps.append(srow("Old Man", "AAA", 2, 0.8))
        out = run(players, teams, snaps)
        self.assertNotIn("g9", [p["id"] for p in out["teams"]["AAA"]["WR"]])
        # a week with no team row (not published) is never in the window
        teams2 = [t for t in teams if t["week"] != "6"]
        out2 = run(players, teams2, snaps)
        self.assertEqual(out2["through_week"], 5)
        ann = next(p for p in out2["teams"]["AAA"]["WR"] if p["id"] == "g1")
        self.assertEqual(ann["tg4"], 24)

    def test_cap_and_tie_break(self):
        players, teams, snaps = make()
        for i in range(8):
            for w in range(3, 7):
                players.append(prow(f"x{i}", f"Extra {chr(97 + i)}", "AAA", w, tgt=1, pts_=1))
                snaps.append(srow(f"Extra {chr(97 + i)}", "AAA", w, 0.5))
        a = run(players, teams, snaps)["teams"]["AAA"]["WR"]
        self.assertEqual(len(a), TU.MAX_PER_POS)
        ids = [p["id"] for p in a]
        self.assertEqual(ids[:2], ["g1", "g2"])
        self.assertEqual(ids[2:], ["x0", "x1", "x2", "x3"])     # equal snaps and targets: id order
        self.assertEqual(ids, [p["id"] for p in run(list(reversed(players)), teams, snaps)["teams"]["AAA"]["WR"]])

    def test_red_zone_and_status(self):
        players, teams, snaps = make()
        rz = {"g1|5": 2, "g1|6": 1}
        out = run(players, teams, snaps, rz=rz, pbp_weeks={("AAA", w) for w in (3, 4, 5)},
                  to_sleeper={"g1": "111"}, status_of=lambda sid: "Questionable" if sid == "111" else None)
        ann = next(p for p in out["teams"]["AAA"]["WR"] if p["id"] == "111")
        self.assertEqual(ann["rz4"], 3)                          # weeks 3, 4 count 0 (pbp out), 6 has a row
        self.assertEqual(ann["st"], "Q")
        out = run(players, teams, snaps, rz={}, pbp_weeks=set())
        self.assertIsNone(out["teams"]["AAA"]["WR"][0]["rz4"])   # no play-by-play out: unknown, not 0

    def test_failure_warns(self):
        class Inp:
            matrix = None
        with tempfile.TemporaryDirectory() as d:
            self.assertIn("unavailable", TU.write(Inp(), Path(d) / "usage.json"))
            self.assertIn("unavailable", TU.write(object(), Path(d) / "usage.json"))
            self.assertFalse((Path(d) / "usage.json").exists())

    def test_json(self):
        json.dumps(run(*make()))


def sline(sid, team, opp, wk, first, last, pos, **stats):
    return {"player_id": sid, "team": team, "opponent": opp, "week": wk, "stats": stats,
            "player": {"first_name": first, "last_name": last, "position": pos}}


def game(wk, home, away, day, time_="13:00", result=None):
    return {"season": 2026, "game_type": "REG", "week": wk, "home_team": home, "away_team": away,
            "gameday": day, "gametime": time_, "result": result}


class LastGameEachTeam(unittest.TestCase):
    """Owner, 26 Dec 2026: "The last game of each team should show even if it is different games": a team
    whose latest finished game nflverse hasn't published reads Sleeper's stat lines for it."""
    SCORING = {"rec": 1.0, "rec_yd": 0.1, "rush_yd": 0.1}

    def data(self):
        players, teams, snaps = make()                     # AAA: nflverse weeks 1-6
        for p in players:
            p["opponent_team"] = "ZZZ"
        for w in range(1, 8):                              # BBB: nflverse weeks 1-7
            teams.append(trow("BBB", w, 32, 20))
            players.append(prow("b1", "Bea Bee", "BBB", w, tgt=7, rec=5, pts_=12) | {"opponent_team": "DDD"})
            snaps.append(srow("Bea Bee", "BBB", w, 0.85))
        rows7 = [sline("111", "AAA", "CCC", 7, "Ann", "One", "WR", rec_tgt=9.0, rec=6.0, rec_yd=80.0, off_snp=60.0,
                       tm_off_snp=66.0, gp=1.0),
                 sline("333", "AAA", "CCC", 7, "Cy", "Back", "RB", rush_att=15.0, rush_yd=70.0, rec_tgt=1.0, gp=1.0),
                 sline("999", "AAA", "CCC", 7, "Dee", "Debut", "WR", rec_tgt=4.0, rec=3.0, rec_yd=30.0, gp=1.0),
                 sline("QB1", "AAA", "CCC", 7, "Q", "Bee", "QB", rush_att=5.0, gp=1.0),
                 sline("555", "AAA", "CCC", 7, "Sid", "Line", "TE", gms_active=1.0),        # active, never played
                 sline("888", "AAA", "CCC", 7, "Bob", "Two Jr.", "WR", rec_tgt=2.0, gp=1.0),   # Bob, id unmapped
                 sline("AAA", "AAA", "CCC", 7, "", "", "TEAM", rec_tgt=16.0, rush_att=21.0),  # Sleeper's team line
                 sline("777", "BBB", "DDD", 7, "Bea", "Bee", "WR", rec_tgt=1.0, gp=1.0)]   # BBB has nflverse wk 7
        return players, teams, snaps, {7: rows7}

    def build(self, finished, rows, **kw):
        players, teams, snaps, _ = self.data()
        return TU.build(2026, players, teams, snaps, self.SCORING, points=pts,
                        to_sleeper={"g1": "111", "g2": "222", "g3": "333", "b1": "777"},
                        finished=finished, sleeper_rows=rows, **kw)

    def test_sleeper_only_game_for_one_team_nflverse_for_the_other(self):
        rows = self.data()[3]
        out = self.build({"AAA": {"w": 7, "opp": "CCC"}, "BBB": {"w": 7, "opp": "DDD"}}, rows)
        self.assertEqual(out["last_games"]["AAA"], {"w": 7, "opp": "CCC"})
        self.assertEqual(out["last_games"]["BBB"], {"w": 7, "opp": "DDD"})
        ann = next(p for p in out["teams"]["AAA"]["WR"] if p["id"] == "111")
        self.assertEqual((ann["l"]["tg"], ann["l"]["rc"]), (9, 6))
        self.assertAlmostEqual(ann["l"]["ts"], 9 / 16, 3)             # of the team line's 16 targets that game
        self.assertAlmostEqual(ann["l"]["sn"], 60 / 66, 3)
        self.assertIsNone(ann["l"]["rz"])                              # no play-by-play: a dash, never 0
        self.assertEqual(ann["l"]["pp"], 14.0)                         # league scoring of Sleeper's line
        self.assertEqual(ann["g4"], 4)                                 # the window stays nflverse's
        rb = next(p for p in out["teams"]["AAA"]["RB"] if p["id"] == "333")
        self.assertEqual(rb["l"]["ca"], 15)
        self.assertAlmostEqual(rb["l"]["cs"], 15 / 21, 3)              # the team line's carries
        self.assertEqual(sum(1 for p in out["teams"]["AAA"]["WR"] if p["n"] == "Bob Two"), 1)   # no double by name
        g = TU.sleeper_last({}, {"AAA": {"w": 7, "opp": "CCC"}}, {7: [r for r in rows[7] if r["team"] == "AAA" and r["player"]["position"] != "TEAM"]})
        self.assertEqual((g["AAA"]["tgt"], g["AAA"]["car"]), (16, 20))  # no team line: the players' sum, QB carries in
        self.assertIsNone(rb["l"]["sn"])                               # no snaps from Sleeper yet: unknown
        bob = next(p for p in out["teams"]["AAA"]["WR"] if p["id"] == "222")
        self.assertNotIn("l", bob)                                     # not in Sleeper's game: no last game
        dee = next(p for p in out["teams"]["AAA"]["WR"] if p["id"] == "999")
        self.assertEqual((dee["n"], dee["g4"], dee["l"]["tg"]), ("Dee Debut", 0, 4))
        self.assertNotIn("555", [p["id"] for p in out["teams"]["AAA"].get("TE", [])])
        bea = out["teams"]["BBB"]["WR"][0]                             # BBB unchanged: nflverse's week 7
        self.assertEqual((bea["l"]["tg"], bea["l"]["pp"]), (7, 12.0))
        base = self.build({}, {})
        self.assertEqual(base["teams"]["BBB"], out["teams"]["BBB"])
        self.assertEqual(base["last_games"]["AAA"]["w"], 6)            # without Sleeper: today's behaviour

    def test_unfinished_game_never_used(self):
        rows = self.data()[3]
        out = self.build({"AAA": {"w": 6, "opp": "ZZZ"}}, rows)        # week 7 isn't final: not in `finished`
        self.assertEqual(out["last_games"]["AAA"]["w"], 6)
        ann = next(p for p in out["teams"]["AAA"]["WR"] if p["id"] == "111")
        self.assertEqual(ann["l"]["tg"], 6)
        from datetime import datetime, timezone
        sched = [game(7, "AAA", "CCC", "2026-12-25", "16:30"), game(7, "BBB", "DDD", "2026-12-20", result=3),
                 game(6, "AAA", "ZZZ", "2026-12-18", result=7)]
        live = datetime(2026, 12, 25, 23, 0, tzinfo=timezone.utc)      # 1 h 30 after kickoff (21:30 UTC)
        self.assertEqual(TU.finished_games(sched, 2026, live)["AAA"], {"w": 6, "opp": "ZZZ"})
        later = datetime(2026, 12, 26, 3, 0, tzinfo=timezone.utc)     # past GAME_LENGTH, no feed: the clock
        fin = TU.finished_games(sched, 2026, later)
        self.assertEqual((fin["AAA"], fin["CCC"], fin["BBB"]), ({"w": 7, "opp": "CCC"}, {"w": 7, "opp": "AAA"},
                                                                {"w": 7, "opp": "DDD"}))
        import gameclock
        sched[0][gameclock.STATUS_KEY] = "pre_game"                    # Sleeper says not complete: still live
        self.assertEqual(TU.finished_games(sched, 2026, later)["AAA"]["w"], 6)

    def test_team_without_sleeper_lines_keeps_nflverse(self):
        out = self.build({"AAA": {"w": 7, "opp": "CCC"}}, {7: [r for r in self.data()[3][7] if r["team"] != "AAA"]})
        self.assertEqual(out["last_games"]["AAA"]["w"], 6)

    def test_write_falls_back_when_the_fetch_fails(self):
        class U:
            pbp, scoring, to_sleeper = {}, {}, {}

        class Inp:
            season, now, schedule, sleeper_players, snaps, warnings = 2026, None, [], {}, [], []
            matrix = U()

        players, teams, snaps, _ = self.data()
        Inp.player_weeks, Inp.team_weeks = players, teams
        Inp.schedule = [game(7, "AAA", "CCC", "2026-12-01", result=3)]

        def boom(w):
            raise OSError("down")
        import model
        from unittest import mock
        with tempfile.TemporaryDirectory() as d, mock.patch.object(model, "total_points", pts):
            w = TU.write(Inp(), Path(d) / "usage.json", fetch_rows=boom)
            self.assertIn("Sleeper", w)
            self.assertEqual(json.loads((Path(d) / "usage.json").read_text())["last_games"]["AAA"]["w"], 6)
            self.assertIsNone(TU.write(Inp(), Path(d) / "usage.json", fetch_rows=lambda wk: self.data()[3][7]))
            self.assertEqual(json.loads((Path(d) / "usage.json").read_text())["last_games"]["AAA"]["w"], 7)


if __name__ == "__main__":
    unittest.main()
