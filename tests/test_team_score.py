"""The team score: one function, one field (scripts/team_score.py, board.score).

Owner, 28 Dec 2026: "Wrap and this week give me different point totals. Fix it. ... Is should be pulled
from one source, should it not? Keep it simple stupid". Every view that prints a team total reads
board.score; it is the starters' numbers added up and rounded to 1 decimal: points scored once kicked
off, exact (0 before any are in, never his projection), so a final score is Sleeper's; his slot's worth
with an auto-sub still to play, otherwise projection x chance (exp_pts), each as its row shows it (1 dp). Standard library only.
"""
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import team_score as TS  # noqa: E402

NOW = datetime(2026, 12, 28, 13, 0, tzinfo=timezone.utc)
iso = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
PAST, LATER = iso(NOW - timedelta(hours=5)), iso(NOW + timedelta(hours=8))


def pl(pid, name, exp, *, played=False, actual=None, slot=None, state=None):
    p = {"id": pid, "name": name, "pos": "WR", "exp_pts": exp, "kickoff_utc": PAST if played else LATER,
         "locked": played, "game_state": state or ("final" if played else None), "actual_pts": actual}
    if slot is not None:
        p["slot_value"] = {"pts": slot, "sub_id": "99", "sub_name": "Sub Guy"}
    return p


def board(players, lineup=None):
    lineup = lineup if lineup is not None else [{"slot": "WR", "player_id": p["id"]} for p in players]
    return {"generated_at": iso(NOW), "players": players, "lineup": lineup}


def rows_sum(b):
    """The page's rule written out once more, independently: rowPts for every starter, added up."""
    by = {p["id"]: p for p in b["players"]}
    t = 0.0
    for l in b["lineup"]:
        p = by.get(l.get("player_id"))
        if not p:
            continue
        if p.get("locked") or p.get("game_state") in ("live", "final"):
            t += p.get("actual_pts") or 0.0
            continue
        elif p.get("slot_value") and p["slot_value"].get("pts") is not None:
            v = p["slot_value"]["pts"]
        else:
            v = p.get("exp_pts")
        t += TS.r1(v) if isinstance(v, (int, float)) else 0.0
    return TS.r1(t)


class TeamScore(unittest.TestCase):
    def test_nobody_played(self):
        b = board([pl("1", "Ace Alpha", 12.34), pl("2", "Bo Bravo", 8.26)])
        s = TS.board_score(b)
        self.assertEqual(s["me"], rows_sum(b))
        self.assertEqual(s["me"], 20.6)            # 12.3 + 8.3, each row rounded first
        self.assertEqual(s["left_me"], ["Alpha", "Bravo"])
        self.assertFalse(s["final"])
        self.assertIsNone(s["them"])
        self.assertEqual(s["left_them"], [])

    def test_some_played(self):
        b = board([pl("1", "Ace Alpha", 12.3, played=True, actual=21.14), pl("2", "Jake Bates", 9.04)])
        s = TS.board_score(b)
        self.assertEqual(s["me"], 30.1)            # 21.14 scored + 9.0 to come = 30.14
        self.assertEqual(s["me"], rows_sum(b))
        self.assertEqual(s["left_me"], ["Bates"])
        self.assertFalse(s["final"])

    def test_all_played_is_points_scored(self):
        b = board([pl("1", "Ace Alpha", 12.3, played=True, actual=40.26),
                   pl("2", "Bo Bravo", 30.0, played=True, actual=38.48)])
        s = TS.board_score(b, them=(78.74, []))
        self.assertTrue(s["final"])
        self.assertEqual(s["me"], round(40.26 + 38.48, 1))
        self.assertEqual(s["me"], 78.7)
        self.assertEqual(s["them"], 78.7)
        self.assertEqual(s["left_me"], [])

    def test_opponent_left_keeps_it_open(self):
        b = board([pl("1", "Ace Alpha", 12.3, played=True, actual=10.0)])
        s = TS.board_score(b, them=(55.56, ["Smith"]))
        self.assertFalse(s["final"])
        self.assertEqual(s["them"], 55.6)
        self.assertEqual(s["left_them"], ["Smith"])

    def test_rounds_as_the_page_does(self):
        """Each row is rounded as the page's n1 rounds it (JavaScript toFixed(1): half away from zero on the
        exact value), not Python's round-half-even: 7.25 shows "7.3", so it counts 7.3."""
        self.assertEqual(TS.r1(7.25), 7.3)
        self.assertEqual(TS.r1(-7.25), -7.3)
        self.assertEqual(TS.r1(55.55), 55.5)       # 55.55 is 55.5499... in binary; toFixed gives 55.5
        self.assertEqual(TS.board_score(board([pl("1", "Ace Alpha", 7.25), pl("2", "Bo Bravo", 7.25)]))["me"], 14.6)

    def test_auto_sub_still_to_play_counts_slot_worth(self):
        b = board([pl("1", "Quest Foxtrot", 6.0, slot=11.04), pl("2", "Bo Bravo", 8.0)])
        s = TS.board_score(b)
        self.assertEqual(s["me"], 19.0)            # 11.0 (slot worth) + 8.0
        self.assertEqual(s["me"], rows_sum(b))

    def test_kicked_off_without_points_counts_zero(self):
        b = board([pl("1", "Ace Alpha", 15.0, played=True, actual=None, state="live"), pl("2", "Bo Bravo", 8.0)])
        s = TS.board_score(b)
        self.assertEqual(s["me"], 8.0)             # never his projection once he has kicked off
        self.assertEqual(s["left_me"], ["Bravo"])

    def test_empty_spot_and_unknown_player(self):
        b = board([pl("1", "Ace Alpha", 10.0)],
                  lineup=[{"slot": "WR", "player_id": "1"}, {"slot": "WR", "player_id": None},
                          {"slot": "TE", "player_id": "404"}])
        s = TS.board_score(b)
        self.assertEqual(s["me"], 10.0)
        self.assertEqual(s["left_me"], ["Alpha"])

    def test_no_opponent(self):
        s = TS.board_score(board([pl("1", "Ace Alpha", 10.0, played=True, actual=7.0)]))
        self.assertIsNone(s["them"])
        self.assertTrue(s["final"])                # nobody left on my side, no opponent

    def test_opponent_side_from_sleeper(self):
        """His Sleeper starters with the build's values (value = projection x chance): kicked off ->
        Sleeper's points so far; to come -> his value; a bye or no number -> 0; an empty spot skipped."""
        sp = {"10": {"full_name": "Amon-Ra St. Brown", "team": "DET", "position": "WR"},
              "11": {"first_name": "Bijan", "last_name": "Robinson", "team": "ATL", "position": "RB"},
              "12": {"full_name": "Bye Man", "team": "MIA", "position": "TE"},
              "13": {"full_name": "No Number", "team": "ATL", "position": "WR"}}
        values = {"10": {"healthy": 20.0, "p_play": 1.0, "value": 20.0},
                  "11": {"healthy": 18.0, "p_play": 0.5, "value": 9.04},
                  "12": {"healthy": 9.0, "p_play": 1.0, "value": 9.0}}
        kickoffs = {"DET": NOW - timedelta(hours=1), "ATL": NOW + timedelta(hours=3)}
        total, left = TS.opponent_side(["10", "11", "12", "13", "0"], {"10": 12.36}, values, sp, kickoffs, NOW)
        self.assertEqual(total, round(12.4 + 9.0, 1))
        self.assertEqual(left, ["Robinson", "Number"])

    def test_breaking_the_rule_fails(self):
        """Deliberately breaking the rule (the projection for a kicked-off starter, or no rounding per row)
        changes the field: the tests above would fail."""
        b = board([pl("1", "Ace Alpha", 15.0, played=True, actual=None, state="live"),
                   pl("2", "Bo Bravo", 8.26), pl("3", "Cy Charlie", 8.26)])
        good = TS.board_score(b)["me"]
        orig = TS.row_pts
        try:
            TS.row_pts = lambda p: float(p.get("exp_pts") or 0)     # projection always, unrounded
            self.assertNotEqual(TS.board_score(b)["me"], good)
        finally:
            TS.row_pts = orig
        self.assertEqual(TS.board_score(b)["me"], 16.6)


if __name__ == "__main__":
    unittest.main()
