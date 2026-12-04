"""With / without a key teammate in doubt (scripts/with_without.py; owner, 3 Dec 2026, Rodriguez and Tuten).
Display only: the row's number never moves; a player gets "if he sits / if he plays" numbers when a teammate
with 20%+ of the targets or 40%+ of the carries is Questionable, Doubtful or hurt-pending.
    python -m unittest tests.test_with_without -v
"""
import copy
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import fixtures  # noqa: E402
import matrix  # noqa: E402
import model  # noqa: E402
import with_without as WW  # noqa: E402
import test_matrix_pit as PIT  # noqa: E402


def team_data(shares: dict):
    """A Data-like with one team game a week for 4 weeks; shares {gsis: (targets, carries)} of 100 / 50."""
    team = {("AAA", w): {"tgt": 100.0, "car": 50.0} for w in range(1, 5)}
    rows = [{"player_id": g, "targets": t, "carries": c} for g, (t, c) in shares.items()]
    return SimpleNamespace(team=team, by_team_week={("AAA", w): rows for w in range(1, 5)})


SP = {"10": {"position": "RB", "team": "AAA", "last_name": "Tuten", "injury_status": "Questionable"},
      "11": {"position": "RB", "team": "AAA", "last_name": "Rodriguez", "injury_status": None},
      "12": {"position": "WR", "team": "AAA", "last_name": "Slot", "injury_status": None},
      "13": {"position": "WR", "team": "AAA", "last_name": "Depth", "injury_status": "Questionable"}}
IDS = {k: "g" + k for k in SP}
SHARES = {"g10": (5, 30), "g11": (5, 15), "g12": (25, 0), "g13": (5, 0)}   # Tuten 60% carries, Depth 5% targets


def vals(p_play=None):
    v = {k: {"healthy": 10.0, "value": 10.0, "p_play": 1.0} for k in SP}
    v["10"].update(p_play=0.6, value=6.0)
    v["13"].update(p_play=0.7, value=7.0)
    v.update(p_play or {})
    return v


def fake_run(calls):
    """matrix.live stand-in: Rodriguez gets 14.2 when Tuten is forced Out, 9.1 when forced in."""
    def run(force, only):
        calls.append((dict(force), set(only)))
        out = "Out" in force.values()
        return {pid: {"healthy": (15.0 if out else 10.0) if pid == "11" else 10.0,
                      "value": (14.2 if out else 9.1) if pid == "11" else 10.0, "p_play": 1.0} for pid in only}
    return run


class Compute(unittest.TestCase):
    def test_key_teammate_in_doubt_gives_two_numbers(self):
        calls = []
        res = WW.compute(fake_run(calls), team_data(SHARES), SP, vals(), IDS, 5)
        self.assertEqual(sorted(res), ["11", "12", "13"])          # Tuten himself gets no line
        e = res["11"][0]
        self.assertEqual((e["teammate"], e["chance"], e["sits"]["value"], e["plays"]["value"]),
                         ("Tuten", 0.6, 14.2, 9.1))
        self.assertEqual([c[0] for c in calls], [{"g10": "Out"}, {"g10": None}])   # Depth (5%) is not key
        rows = WW.rows_for(res["11"], lambda v: v["value"], 9.1)
        self.assertEqual(rows, [{"teammate_id": "10", "teammate": "Tuten", "chance": 0.6, "if_sits": 14.2,
                                 "if_plays": 9.1, "row_assumes": "plays"}])
        self.assertEqual(WW.rows_for(res["12"], lambda v: v["value"], 10.0), [])   # under MIN_GAP

    def test_non_key_teammate_gives_nothing(self):
        sp = copy.deepcopy(SP)
        sp["10"]["injury_status"] = None
        self.assertEqual(WW.compute(fake_run([]), team_data(SHARES), sp, vals({"10": {"p_play": 1.0}}), IDS, 5), {})

    def test_healthy_or_ruled_out_team_gives_nothing(self):
        sp = {k: {**v, "injury_status": None} for k, v in SP.items()}
        v = {k: {"healthy": 10.0, "value": 10.0, "p_play": 1.0} for k in SP}
        self.assertEqual(WW.compute(fake_run([]), team_data(SHARES), sp, v, IDS, 5), {})
        sp["10"]["injury_status"] = "Out"            # ruled out: not in doubt, the row already has it
        v["10"]["p_play"] = 0.0
        self.assertEqual(WW.compute(fake_run([]), team_data(SHARES), sp, v, IDS, 5), {})
        sp["10"]["injury_status"] = "Questionable"   # listed, but inactive (chance 0) or cleared (1): nothing open
        for p in (0.0, 1.0):
            v["10"]["p_play"] = p
            self.assertEqual(WW.compute(fake_run([]), team_data(SHARES), sp, v, IDS, 5), {})

    def test_hurt_pending_counts_and_row_assumes_sits(self):
        sp = copy.deepcopy(SP)
        sp["10"]["injury_status"] = "Out"            # left over from the game, not a ruling
        v = vals({"10": {"healthy": 10.0, "value": 5.0, "p_play": 0.5, "p_basis": "hurt"}})
        res = WW.compute(fake_run([]), team_data(SHARES), sp, v, IDS, 5)
        self.assertEqual(WW.rows_for(res["11"], lambda x: x["value"], 14.2)[0]["row_assumes"], "sits")

    def test_locked_team_gives_nothing(self):
        self.assertEqual(WW.compute(fake_run([]), team_data(SHARES), SP, vals(), IDS, 5, frozenset({"AAA"})), {})


class BoardRows(unittest.TestCase):
    def test_row_number_unchanged_and_unit_follows_the_row(self):
        players = [{"id": "11", "team": "AAA", "bye": False, "healthy_pts": 9.1, "exp_pts": 9.1, "p_play": 1.0,
                    "injury": {"status": None}},
                   {"id": "12", "team": "AAA", "bye": False, "healthy_pts": 10.0, "exp_pts": 7.0, "p_play": 0.7,
                    "injury": {"status": "Questionable"}}]
        before = copy.deepcopy(players)
        ctx = SimpleNamespace(matrix_values=vals(), cur=team_data(SHARES))
        inp = SimpleNamespace(matrix=SimpleNamespace(id_map=IDS), injury_source="sleeper", season=2026,
                              sleeper_players=SP)
        run = fake_run([])
        with mock.patch.object(matrix, "live", lambda U, s, w, sp, only=None, force=None: (run(force, only), {})):
            model.with_without_rows(ctx, inp, 5, players, set(), [])
        self.assertEqual(players[0]["with_without"][0]["if_sits"], 14.2)
        self.assertNotIn("with_without", players[1])
        for a, b in zip(players, before):
            self.assertEqual({k: v for k, v in a.items() if k != "with_without"}, b)


class ForcedReport(unittest.TestCase):
    """matrix.week_rows `force`: forcing a teammate Out builds the same rows as a report that rules him Out, so
    the "if he sits" number is the board's number on the day he is ruled out."""

    def rows(self, data, force=None):
        import qb_context
        import qb_quality
        import sources
        U = PIT.universe(*data)
        with mock.patch.object(matrix.F, "sleeper_week_proj", lambda *a, **k: {}), \
                mock.patch.object(matrix, "week_stats", lambda *a, **k: {}), \
                mock.patch.object(qb_quality, "pbp_games", lambda *a, **k: {}), \
                mock.patch.object(qb_quality, "_get", PIT.no_network), mock.patch.object(sources, "_get", PIT.no_network), \
                mock.patch.object(qb_context, "_get", PIT.no_network):
            return {(r["pos"], r["gsis"] or r["name"]): r for r in matrix.week_rows(U, PIT.SEASON, PIT.W, force=force)}

    def test_forced_out_equals_report_out_and_forced_in_differs(self):
        data = PIT.base_data()
        bravo = fixtures.GSIS["2"]                       # Questionable on the week's report
        ruled = copy.deepcopy(data)
        for r in ruled[1][PIT.SEASON]["injuries"]:
            if r["gsis_id"] == bravo and int(r["week"]) == PIT.W:
                r.update(report_status="Out", practice_status="")
        out = self.rows(ruled)
        forced = self.rows(data, {bravo: "Out"})
        plays = self.rows(data, {bravo: None})

        def mates(rows):
            return {k: {f: v for f, v in r.items() if f not in PIT.OUTCOMES}
                    for k, r in rows.items() if k[1] != bravo and r.get("team") == "AAA"}
        self.assertTrue(mates(out))
        self.assertEqual(mates(forced), mates(out))
        self.assertEqual(forced[("WR", bravo)]["p_play"], 0.0)
        self.assertNotEqual(mates(plays), mates(forced))


if __name__ == "__main__":
    unittest.main()
