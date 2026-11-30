"""scripts/def_rates.py: defensive rates from play-by-play, point-in-time (offline, synthetic)."""
import csv
import io
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import def_rates as DR  # noqa: E402

COLS = ["season_type", "week", "game_id", "posteam", "defteam", "fixed_drive", "fixed_drive_result", "yardline_100",
        "play_type", "two_point_attempt", "aborted_play", "yards_gained", "epa", "qb_epa", "fumble_lost",
        "qb_dropback", "qb_hit", "sack", "qb_scramble", "pass_attempt", "complete_pass", "pass_touchdown",
        "interception", "rush_attempt", "rush_touchdown", "receiver_player_id", "rusher_player_id",
        "field_goal_attempt", "field_goal_result"]


def play(**kw):
    base = {c: "" for c in COLS}
    base.update(season_type="REG", two_point_attempt="0", aborted_play="0", fumble_lost="0", qb_dropback="0",
                qb_hit="0", sack="0", qb_scramble="0", pass_attempt="0", complete_pass="0", pass_touchdown="0",
                interception="0", rush_attempt="0", rush_touchdown="0", field_goal_attempt="0", epa="0", qb_epa="")
    base.update({k: str(v) for k, v in kw.items()})
    return base


def csv_text(plays):
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=COLS)
    w.writeheader()
    for p in plays:
        w.writerow(p)
    return out.getvalue()


POS = {"wr1": "WR", "te1": "TE", "rb1": "RB", "qb1": "QB"}


def game(wk, off, de, n_pass=10, yds=10, td=0, rz_td=False, gid=None):
    gid = gid or f"g{wk}{off}{de}"
    ps = []
    for k in range(n_pass):
        ps.append(play(week=wk, game_id=gid, posteam=off, defteam=de, fixed_drive=1, fixed_drive_result="Touchdown" if rz_td else "Punt",
                       yardline_100=15 if (rz_td and k == 0) else 60, play_type="pass", yards_gained=yds, epa=0.2,
                       qb_epa=0.2, qb_dropback=1, pass_attempt=1, complete_pass=1, pass_touchdown=1 if k < td else 0,
                       receiver_player_id="wr1" if k % 2 else "te1"))
    ps.append(play(week=wk, game_id=gid, posteam=off, defteam=de, fixed_drive=2, fixed_drive_result="Punt", yardline_100=70,
                   play_type="run", yards_gained=4, epa=-0.1, rush_attempt=1, rusher_player_id="rb1"))
    ps.append(play(week=wk, game_id=gid, posteam=off, defteam=de, fixed_drive=2, fixed_drive_result="Punt", yardline_100=70,
                   play_type="run", yards_gained=8, epa=0.3, rush_attempt=1, rusher_player_id="qb1"))
    return ps


class Aggregate(unittest.TestCase):
    def test_counts(self):
        agg = DR.from_text(csv_text(game(1, "AAA", "BBB", n_pass=10, yds=10, td=2, rz_td=True)), POS)
        v = dict(zip(DR.GF, agg["g"]["1|AAA|BBB"]))
        self.assertEqual(v["db"], 10)
        self.assertEqual(v["att"], 10)
        self.assertEqual(v["pyds"], 100)
        self.assertEqual(v["ptd"], 2)
        self.assertEqual(v["t_WR"] + v["t_TE"], 10)
        self.assertEqual(v["rb_att"], 1)        # the QB's run is QB rushing, not RB
        self.assertEqual(v["qb_ratt"], 1)
        self.assertEqual(v["qb_ryds"], 8)
        self.assertEqual(v["rz_dr"], 1)
        self.assertEqual(v["rz_td"], 1)
        self.assertEqual(v["dr"], 2)

    def test_penalties_and_two_points_ignored(self):
        ps = game(1, "AAA", "BBB", n_pass=4)
        ps.append(play(week=1, game_id="g1AAABBB", posteam="AAA", defteam="BBB", play_type="no_play", qb_dropback=1,
                       pass_attempt=1, yards_gained=40))
        ps.append(play(week=1, game_id="g1AAABBB", posteam="AAA", defteam="BBB", play_type="pass", two_point_attempt=1,
                       qb_dropback=1, pass_attempt=1, complete_pass=1, yards_gained=2))
        v = dict(zip(DR.GF, DR.from_text(csv_text(ps), POS)["g"]["1|AAA|BBB"]))
        self.assertEqual(v["db"], 4)


class PointInTime(unittest.TestCase):
    def setUp(self):
        ps = []
        # BBB's defense: soft in week 1 (20 yards a completion), normal later; week 4 is the one we predict
        ps += game(1, "AAA", "BBB", yds=20) + game(1, "CCC", "DDD", yds=10)
        ps += game(2, "CCC", "BBB", yds=10) + game(2, "AAA", "DDD", yds=10)
        ps += game(3, "DDD", "BBB", yds=10) + game(3, "AAA", "CCC", yds=10)
        ps += game(4, "AAA", "BBB", yds=99) + game(4, "CCC", "DDD", yds=10)   # the future: never seen
        self.R = DR.DefRates({2026: DR.from_text(csv_text(ps), POS)})

    def test_only_earlier_games(self):
        f4 = self.R.features("BBB", 2026, 4, n=8, k=0.0)
        f5 = self.R.features("BBB", 2026, 5, n=8, k=0.0)
        self.assertGreater(f4["ypa"], 0)              # week 1 was soft
        self.assertGreater(f5["ypa"], f4["ypa"])      # week 4 counts only from week 5

    def test_shrinkage(self):
        raw = self.R.features("BBB", 2026, 4, n=8, k=0.0)["ypa"]
        shr = self.R.features("BBB", 2026, 4, n=8, k=3.0)["ypa"]
        self.assertGreater(raw, shr)
        self.assertGreater(shr, 0)
        lg = self.R.league(2026, 4)
        self.assertAlmostEqual(lg[DR.GI["pyds"]] / lg[DR.GI["att"]], (200 + 100 * 5) / 60)

    def test_window(self):
        # last game only: week 3 (10 a completion) vs league
        one = self.R.features("BBB", 2026, 4, n=1, k=0.0)["ypa"]
        lg = self.R.league(2026, 4)
        self.assertAlmostEqual(one, math.log(10 / (lg[DR.GI["pyds"]] / lg[DR.GI["att"]])))

    def test_offense_side(self):
        f = self.R.features("AAA", 2026, 4, n=8, k=0.0, side="off")
        self.assertGreater(f["ypa"], 0)               # AAA's week-1 game at 20 a completion

    def test_unknown_team(self):
        self.assertEqual(self.R.features(None, 2026, 4), {})
        self.assertTrue(all(v == 0.0 or isinstance(v, float) for v in self.R.features("ZZZ", 2026, 4).values()))


if __name__ == "__main__":
    unittest.main()
