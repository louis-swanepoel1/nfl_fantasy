"""The one game clock (scripts/gameclock.py) and board.clock (week timing audit, J1).

    python -m unittest tests.test_gameclock -v
"""
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import fixtures  # noqa: E402
import gameclock as GC  # noqa: E402
from sources import kickoff_utc  # noqa: E402

UTC = timezone.utc
KO = datetime(2026, 12, 6, 18, 0, tzinfo=UTC)
S = timedelta(seconds=1)


def game(week, away, home, day, time, season="2026"):
    """An nflverse schedule row (kickoff in ET wall-clock time)."""
    return {"season": season, "week": str(week), "game_type": "REG", "gameday": day, "gametime": time,
            "away_team": away, "home_team": home}


# Week 13: Thursday, two Sunday slots and Monday night; NYJ and KC on bye. Week 14: one Thursday game.
SCHED = [game(13, "DAL", "DET", "2026-12-03", "20:15"),
         game(13, "CIN", "CLE", "2026-12-06", "13:00"),
         game(13, "SEA", "SF", "2026-12-06", "16:25"),
         game(13, "PHI", "WAS", "2026-12-07", "20:15"),
         game(14, "DET", "GB", "2026-12-10", "20:15")]
MNF = datetime(2026, 12, 8, 1, 15, tzinfo=UTC)        # Monday 20:15 ET


class GameState(unittest.TestCase):
    def test_game_length_is_four_hours(self):
        self.assertEqual(GC.GAME_LENGTH, timedelta(hours=4))

    def test_states_at_the_boundaries(self):
        self.assertEqual(GC.state(KO, KO - S), "upcoming")
        self.assertEqual(GC.state(KO, KO), "live")
        self.assertEqual(GC.state(KO, KO + timedelta(hours=3, minutes=30)), "live")   # was "final" in model/sim
        self.assertEqual(GC.state(KO, KO + GC.GAME_LENGTH - S), "live")
        self.assertEqual(GC.state(KO, KO + GC.GAME_LENGTH), "final")
        self.assertFalse(GC.kicked_off(KO, KO - S))
        self.assertTrue(GC.kicked_off(KO, KO))
        self.assertFalse(GC.game_over(KO, KO + GC.GAME_LENGTH - S))
        self.assertTrue(GC.game_over(KO, KO + GC.GAME_LENGTH))

    def test_no_game_has_no_state(self):
        self.assertIsNone(GC.state(None, KO))
        self.assertFalse(GC.kicked_off(None, KO))
        self.assertFalse(GC.game_over(None, KO))

    def test_a_bye_team_never_kicks_off(self):
        kos = GC.team_kickoffs(SCHED, 2026, 13)
        self.assertNotIn("NYJ", kos)
        self.assertNotIn("KC", kos)
        self.assertFalse(GC.team_kicked_off(kos, "KC", MNF + timedelta(days=1)))
        self.assertFalse(GC.team_kicked_off(kos, None, MNF))
        self.assertTrue(GC.team_kicked_off(kos, "CLE", KO))
        self.assertFalse(GC.team_kicked_off(kos, "SF", KO))
        self.assertEqual(kos["CIN"], kos["CLE"])
        self.assertEqual(kos["CLE"], KO)          # 13:00 ET in December is 18:00 UTC
        self.assertEqual(len(kos), 8)

    def test_the_last_game(self):
        kos = GC.team_kickoffs(SCHED, 2026, 13)
        self.assertEqual(GC.last_kickoff(kos.values()), MNF)
        self.assertIsNone(GC.last_kickoff([]))
        self.assertFalse(GC.week_over(kos.values(), MNF + GC.GAME_LENGTH - S))
        self.assertTrue(GC.week_over(kos.values(), MNF + GC.GAME_LENGTH))
        self.assertFalse(GC.week_over([], MNF))
        self.assertEqual(GC.team_kickoffs(SCHED, 2025, 13), {})     # season is part of the key


class WeekRoll(unittest.TestCase):
    def test_week_rolls_when_the_last_game_is_final(self):
        self.assertEqual(GC.roll_week(SCHED, datetime(2026, 12, 1, tzinfo=UTC)), 13)
        self.assertEqual(GC.roll_week(SCHED, MNF + timedelta(hours=1)), 13)          # MNF under way
        self.assertEqual(GC.roll_week(SCHED, MNF + GC.GAME_LENGTH - S), 13)
        self.assertEqual(GC.roll_week(SCHED, MNF + GC.GAME_LENGTH), 14)

    def test_after_the_season_the_last_week(self):
        self.assertEqual(GC.roll_week(SCHED, datetime(2027, 3, 1, tzinfo=UTC)), 14)

    def test_last_finished_week(self):
        self.assertIsNone(GC.last_finished_week(SCHED, MNF))
        self.assertIsNone(GC.last_finished_week(SCHED, MNF + GC.GAME_LENGTH - S))
        self.assertEqual(GC.last_finished_week(SCHED, MNF + GC.GAME_LENGTH), 13)

    def test_build_board_uses_the_one_clock(self):
        import build_board as BB
        for now in (MNF, MNF + GC.GAME_LENGTH - S, MNF + GC.GAME_LENGTH):
            self.assertEqual(BB.pick_week(SCHED, now), GC.roll_week(SCHED, now))
            self.assertEqual(BB.last_finished_week(SCHED, now), GC.last_finished_week(SCHED, now))

    def test_the_same_as_the_old_four_hour_rule(self):
        """No behaviour change from the old build_board copies (kickoff + 4 h)."""
        def old_pick(schedule, now):
            future = [int(g["week"]) for g in schedule if kickoff_utc(g) > now - timedelta(hours=4)]
            return min(future) if future else max(int(g["week"]) for g in schedule)
        now = datetime(2026, 12, 3, tzinfo=UTC)
        while now < datetime(2026, 12, 12, tzinfo=UTC):
            self.assertEqual(GC.roll_week(SCHED, now), old_pick(SCHED, now), now)
            now += timedelta(minutes=17)


class BoardClock(unittest.TestCase):
    def test_shape(self):
        now = KO + timedelta(hours=1)
        c = GC.board_clock(SCHED, 2026, 13, now)
        self.assertEqual(set(c), {"built", "week", "game_length_h", "kickoffs", "last_kickoff",
                                  "confirm_wait_h", "feed", "confirmed", "unconfirmed", "clock_final"})
        self.assertEqual(c["built"], "2026-12-06T19:00:00Z")
        self.assertEqual(c["week"], 13)
        self.assertEqual(c["game_length_h"], 4.0)
        self.assertEqual(c["kickoffs"]["CLE"], "2026-12-06T18:00:00Z")
        self.assertNotIn("KC", c["kickoffs"])
        self.assertEqual(c["last_kickoff"], "2026-12-08T01:15:00Z")
        json.dumps(c)

    def test_fixture_build_carries_the_clock(self):
        import blend_live
        import build_board as BB
        from display import public_board
        with tempfile.TemporaryDirectory() as d:
            off = Path(d) / "blend_switch.json"
            off.write_text('{"positions": {"RB": false, "WR": false, "TE": false}}')
            with mock.patch.object(blend_live, "SWITCH", off):
                inp = fixtures.inputs()
                board = BB.board_with_clock(inp)
        c = public_board(board)["clock"]
        self.assertEqual(c["week"], board["week"])
        self.assertEqual(c["built"], board["generated_at"])
        self.assertEqual(c["game_length_h"], 4.0)
        week_games = [g for g in inp.schedule if g["season"] == str(inp.season) and int(g["week"]) == inp.week]
        teams = {t for g in week_games for t in (g["home_team"], g["away_team"])}
        self.assertEqual(set(c["kickoffs"]), teams)
        for g in week_games:
            self.assertEqual(c["kickoffs"][g["home_team"]], kickoff_utc(g).strftime("%Y-%m-%dT%H:%M:%SZ"))
        self.assertEqual(c["last_kickoff"], max(c["kickoffs"].values()))
        for v in c["kickoffs"].values():
            datetime.strptime(v, "%Y-%m-%dT%H:%M:%SZ")
        # The fixture's Week 14 has AAA and BBB on bye: they are absent, not null.
        bye = GC.board_clock(inp.schedule, inp.season, 14, inp.now)
        self.assertEqual(set(bye["kickoffs"]), {"CCC", "DDD"})


class Survivors(unittest.TestCase):
    """Review "One clock: survivors": the Wrap's week, the frozen Wrap, the trade deadline and the audit scanner
    all end a game at gameclock.GAME_LENGTH, the instant the week rolls (roll_week)."""
    SCHED = [game(13, "AAA", "BBB", "2026-12-06", "13:00"), game(13, "CCC", "DDD", "2026-12-07", "20:15"),
             game(14, "AAA", "CCC", "2026-12-13", "13:00")]
    LAST = datetime(2026, 12, 8, 1, 15, tzinfo=UTC)

    def test_wrap_week_and_frozen_week_roll_with_the_board(self):
        import build_board as BB
        import wrap_live as WL
        end = self.LAST + GC.GAME_LENGTH
        self.assertEqual(GC.roll_week(self.SCHED, end), 14)
        self.assertEqual(BB.wrap_week(self.SCHED, end - S), (13, True))
        self.assertEqual(BB.wrap_week(self.SCHED, end), (13, False))          # the instant the week rolls
        self.assertIsNone(WL.frozen_week(self.SCHED, 2026, end - S))
        self.assertEqual(WL.frozen_week(self.SCHED, 2026, end), 13)
        with mock.patch.object(GC, "GAME_LENGTH", timedelta(hours=3)):        # they follow the one constant
            self.assertEqual(BB.wrap_week(self.SCHED, self.LAST + timedelta(hours=3)), (13, False))
            self.assertEqual(WL.frozen_week(self.SCHED, 2026, self.LAST + timedelta(hours=3)), 13)

    def test_trade_deadline_and_scanner_use_the_game_length(self):
        import trades
        sys.path.insert(0, str(ROOT / "scripts" / "dev" / "timing_audit"))
        import scan
        hours = GC.GAME_LENGTH.total_seconds() / 3600
        self.assertEqual((trades.LATE_HOURS, scan.GAME_HOURS), (hours, hours))
        ctx = type("C", (), {})()
        ctx.cur = type("D", (), {"games": {("AAA", 13): {"kickoff": KO}, ("CCC", 13): {"kickoff": self.LAST}}})()
        self.assertEqual(datetime.fromisoformat(trades._deadline(ctx, 13)), self.LAST + GC.GAME_LENGTH)


class ConfirmedFinal(unittest.TestCase):
    """Confirmed final (reports/registry/final_confirmed.jsonl): the optional confirmation on every week reader;
    no confirmation is the clock, as before. More in tests/test_final_confirmed.py."""

    def test_no_confirmation_is_the_old_clock(self):
        for dt in (S, GC.GAME_LENGTH - S, GC.GAME_LENGTH, GC.GAME_LENGTH + GC.CONFIRM_WAIT):
            self.assertEqual(GC.state(KO, KO + dt), GC.state(KO, KO + dt, None))
            self.assertEqual(GC.state(KO, KO + dt), GC.state(KO, KO + dt, True))

    def test_week_over_by_team(self):
        kos = {"DET": MNF - timedelta(days=4), "DAL": MNF - timedelta(days=4), "GB": MNF, "CHI": MNF}
        now = MNF + GC.GAME_LENGTH + S
        self.assertTrue(GC.week_over(kos, now))
        self.assertTrue(GC.week_over(list(kos.values()), now))
        self.assertFalse(GC.week_over(kos, now, {"GB": False, "CHI": False}))
        self.assertTrue(GC.week_over(kos, MNF + GC.GAME_LENGTH + GC.CONFIRM_WAIT, {"GB": False}))
        self.assertFalse(GC.week_over({}, now))

    def test_roll_and_last_finished_wait_for_an_open_game(self):
        sched = [dict(g) for g in SCHED]
        last = sched[3]                                # Week 13's Monday night
        now = kickoff_utc(last) + GC.GAME_LENGTH + S
        base = (GC.roll_week(sched, now), GC.last_finished_week(sched, now))
        self.assertEqual(base, (14, 13))
        last["sleeper_status"] = "in_game"
        self.assertEqual((GC.roll_week(sched, now), GC.last_finished_week(sched, now)), (13, None))
        last["result"] = "3"                      # nflverse confirms: back to the clock's answer
        self.assertEqual((GC.roll_week(sched, now), GC.last_finished_week(sched, now)), base)


if __name__ == "__main__":
    unittest.main()
