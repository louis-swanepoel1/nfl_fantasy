"""The share's denominator counts each teammate by how often he has played lately (own_model.PART_POS, History.part;
reports/wr_fix.md). Offline, standard library."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import news as NW  # noqa: E402
import own_model as OM  # noqa: E402


def _stat(g, pos, w, tgt=0, car=0, team="T0"):
    return {"player_id": g, "position": pos, "season": "2026", "week": str(w), "season_type": "REG", "team": team,
            "carries": str(car), "rushing_yards": str(4 * car), "rushing_tds": "0", "targets": str(tgt),
            "receptions": str(tgt * 0.6), "receiving_yards": str(8 * tgt), "receiving_tds": "0",
            "fantasy_points_ppr": str(1.4 * tgt + 0.4 * car), "passing_tds": "0", "attempts": "0"}


def _sched(weeks=range(1, 14)):
    return [{"season": "2026", "week": str(w), "game_type": "REG", "home_team": "T0", "away_team": "T1"} for w in weeks]


def _rep(g, w, status="Out", practice="Did Not Participate In Practice"):
    return {"week": str(w), "game_type": "REG", "gsis_id": g, "report_status": status, "practice_status": practice,
            "report_primary_injury": "Knee"}


def _hist(reports=(), rosters=(), extra=(), depth_weeks=(1, 2), news=True):
    """Weeks 1-8: WR1 8 targets, WR2 6, TE 4 every week (18 thrown). A depth WR had 6 in `depth_weeks` only."""
    pw = []
    for w in range(1, 9):
        pw += [_stat("wr1", "WR", w, 8), _stat("wr2", "WR", w, 6), _stat("te", "TE", w, 4)]
        if w in depth_weeks:
            pw.append(_stat("wr3", "WR", w, 6))
    pw += list(extra)
    h = OM.History({2026: pw}, _sched())
    if news:
        # a report row for another player: the season has reports, so an absence can be told apart
        h.news = NW.News({2026: [_rep("other", 1)] + list(reports)}, {2026: list(rosters)})
    return h


def _rows(week=9, p3=1.0):
    return [{"season": 2026, "week": week, "pos": pos, "team": "T0", "gsis": g, "p_play": p}
            for g, pos, p in (("wr1", "WR", 1.0), ("wr2", "WR", 1.0), ("wr3", "WR", p3), ("te", "TE", 1.0))]


def _fields(h, **kw):
    return {r["gsis"]: r for r in OM.add_fields(_rows(**kw), h)}


class Part(unittest.TestCase):
    def test_a_depth_player_who_stopped_playing_no_longer_lowers_every_share(self):
        h = _hist()
        self.assertEqual(h.part("wr3", "T0", 2026, 9), 0.0)          # none of the team's last 4 games, never listed
        self.assertEqual(h.part("wr1", "T0", 2026, 9), 1.0)
        with mock.patch.object(OM, "DERIVED_R4", False):             # the 4-game window's arithmetic (a WR reads the
            on = _fields(h)                                          # team's last 12 games with the derived priors on)
        self.assertAlmostEqual(on["wr1"]["om_tsh"], 8 / 18)
        self.assertAlmostEqual(on["wr2"]["om_tsh"], 6 / 18)
        self.assertAlmostEqual(on["te"]["om_tsh"], 4 / 18)
        # the usage the denominator counts adds to what the team throws, and the regulars' targets with it
        team = h.team_recent("T0", 2026, 9)["tgt"]
        self.assertAlmostEqual(team, 18.0)
        self.assertAlmostEqual(sum(on[g]["om_xtgt"] for g in ("wr1", "wr2", "te")), team)
        # himself counted in full: his own number is still "if he plays"
        self.assertAlmostEqual(on["wr3"]["om_tsh"], 6 / 24)

    def test_switch_off_is_the_old_reading(self):
        with mock.patch.object(OM, "PART_POS", ()):
            off = _fields(_hist())
        self.assertAlmostEqual(off["wr1"]["om_tsh"], 8 / 24)        # 24 of usage against 18 thrown
        self.assertAlmostEqual(sum(off[g]["om_xtgt"] for g in ("wr1", "wr2", "te")), 18 * 18 / 24)
        nonews = _fields(_hist(news=False))                           # without news nothing can be judged: the same
        for g, r in off.items():
            for k in ("om_tsh", "om_tsh_c", "om_xtgt", "om_xtgt_cq", "om_xpts_cq"):
                self.assertEqual(r[k], nonews[g][k], (g, k))
        with mock.patch.object(OM, "PART_POS", ("RB",)):             # the switch is the row's own position
            self.assertEqual(_fields(_hist()), off)
        self.assertEqual(OM.PART_POS, ("WR", "TE"))

    def test_only_the_switched_positions_change(self):
        with mock.patch.object(OM, "PART_POS", ("TE",)):
            te_only = _fields(_hist())
        self.assertAlmostEqual(te_only["te"]["om_tsh"], 4 / 18)
        self.assertAlmostEqual(te_only["wr1"]["om_tsh"], 8 / 24)

    def test_games_missed_hurt_do_not_count_against_him(self):
        # out on the report for every game he missed: back this week, he takes his share again
        h = _hist(reports=[_rep("wr3", w) for w in range(3, 9)])
        self.assertEqual(h.part("wr3", "T0", 2026, 9), 1.0)
        self.assertAlmostEqual(_fields(h)["wr1"]["om_tsh"], 8 / 24)
        # a reserve list counts the same
        h = _hist(rosters=[{"week": str(w), "game_type": "REG", "gsis_id": "wr3", "status": "RES",
                            "status_description_abbr": "R01"} for w in range(3, 9)])
        self.assertEqual(h.part("wr3", "T0", 2026, 9), 1.0)
        # a limited practice line that week too; a healthy scratch (game-day inactive, never listed) does not
        h = _hist(reports=[_rep("wr3", w, status="", practice="Limited Participation in Practice") for w in (5, 6)],
                  rosters=[{"week": str(w), "game_type": "REG", "gsis_id": "wr3", "status": "INA",
                            "status_description_abbr": "A01"} for w in (7, 8)])
        self.assertEqual(h.part("wr3", "T0", 2026, 9), 0.0)          # weeks 7 and 8 count, and he played neither

    def test_part_is_the_share_of_recent_games_played(self):
        h = _hist(depth_weeks=(1, 2, 6, 8))
        self.assertEqual(h.part("wr3", "T0", 2026, 9), 0.5)          # weeks 5-8: played 6 and 8
        on = _fields(h)
        self.assertAlmostEqual(on["wr1"]["om_tsh"], 8 / (18 + 0.5 * 6))
        # a player expected out counts for nothing, as before
        self.assertAlmostEqual(_fields(h, p3=0.0)["wr1"]["om_tsh"], 8 / 18)

    def test_games_before_he_joined_are_not_counted(self):
        h = _hist(depth_weeks=(7, 8), extra=[_stat("wr3", "WR", w, 5, team="T9") for w in (1, 2, 3)])
        self.assertEqual(h.part("wr3", "T0", 2026, 9), 1.0)          # weeks 7 and 8 only
        self.assertEqual(h.part("new", "T0", 2026, 9), 1.0)          # no game with the team: nothing to judge
        self.assertEqual(h.part(None, "T0", 2026, 9), 1.0)

    def test_point_in_time(self):
        a = _fields(_hist())
        b = _fields(_hist(extra=[_stat("wr3", "WR", 9, 12), _stat("wr3", "WR", 10, 12)],
                          reports=[_rep("wr3", 9)]))
        self.assertEqual(a, b)

    def test_carries_read_the_same_rule(self):
        pw = []
        for w in range(1, 9):
            pw.append(_stat("rb1", "RB", w, car=15))
            if w <= 2:
                pw.append(_stat("rb2", "RB", w, car=10))
        h = OM.History({2026: pw}, _sched())
        h.news = NW.News({2026: [_rep("other", 1)]}, {})
        rows = [{"season": 2026, "week": 9, "pos": "RB", "team": "T0", "gsis": g, "p_play": 1.0} for g in ("rb1", "rb2")]
        self.assertNotIn("RB", OM.PART_POS)                           # off at RB (reports/wr_fix.md): the old reading
        self.assertAlmostEqual({r["gsis"]: r for r in OM.add_fields([dict(r) for r in rows], h)}["rb1"]["om_csh"], 15 / 25)
        with mock.patch.object(OM, "PART_POS", ("RB",)):
            on = {r["gsis"]: r for r in OM.add_fields([dict(r) for r in rows], h)}
        self.assertAlmostEqual(on["rb1"]["om_csh"], 1.0)
        with mock.patch.object(OM, "PART_POS", ()):
            off = {r["gsis"]: r for r in OM.add_fields([dict(r) for r in rows], h)}
        self.assertAlmostEqual(off["rb1"]["om_csh"], 15 / 25)

    def test_constants(self):
        self.assertEqual(OM.PART_N, 4)
        self.assertEqual(set(OM.PART_RESERVE), set(NW.RESERVE))
        self.assertGreaterEqual(OM.FIELDS_VERSION, 17)


if __name__ == "__main__":
    unittest.main()
