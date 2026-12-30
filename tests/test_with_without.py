"""With / without a key teammate in doubt (scripts/with_without.py; owner, 3 Dec 2026, Rodriguez and Tuten).
A player gets "if he sits / if he plays" numbers when a teammate with 20%+ of the targets or 40%+ of the carries
is Questionable, Doubtful or hurt-pending, and (phase 2, 7 Dec 2026, reports/research_teammate_doubt.md) his
row's number is their chance-weighted mix (with_without.mix, model.teammate_doubt_mix / next_doubt_mix), and
the hurt-pending leak is fixed (matrix.hurt_chances; model.out_now_from_statuses reads hurt-pending players by chance).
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


sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/assets_skip.py
from assets_skip import needs_assets  # noqa: E402  (private assets: skip with the reason when absent)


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
        rows = WW.rows_for(res["11"], lambda v: v["value"])
        self.assertEqual(rows, [{"teammate_id": "10", "teammate": "Tuten", "chance": 0.6, "if_sits": 14.2,
                                 "if_plays": 9.1}])                  # no row_assumes: the row is the mix
        self.assertEqual(WW.rows_for(res["12"], lambda v: v["value"]), [])   # under MIN_GAP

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

    def test_hurt_pending_counts(self):
        sp = copy.deepcopy(SP)
        sp["10"]["injury_status"] = "Out"            # left over from the game, not a ruling
        v = vals({"10": {"healthy": 10.0, "value": 5.0, "p_play": 0.5, "p_basis": "hurt"}})
        res = WW.compute(fake_run([]), team_data(SHARES), sp, v, IDS, 5)
        self.assertEqual(WW.rows_for(res["11"], lambda x: x["value"])[0]["if_sits"], 14.2)

    def test_locked_team_gives_nothing(self):
        self.assertEqual(WW.compute(fake_run([]), team_data(SHARES), SP, vals(), IDS, 5, frozenset({"AAA"})), {})


class BoardRows(unittest.TestCase):
    def test_line_leaves_the_card_alone_and_unit_follows_the_row(self):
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


# ---------------------------------------------------------------------------------------------- phase 2: the mix
def ent(mate, p, sits, plays, **more):
    """A with_without entry: the player's values with the teammate forced Out (sits) and in (plays)."""
    return {"teammate_id": mate, "teammate": "Mate" + mate, "chance": p,
            "sits": {"healthy": sits, "mean": sits, "own": sits, "value": sits, "p_play": 1.0, **more},
            "plays": {"healthy": plays, "mean": plays, "own": plays, "value": plays, "p_play": 1.0, **more}}


class Mix(unittest.TestCase):
    """with_without.mix: each field moves by sum_k [p_k plays_k + (1 - p_k) sits_k - today]."""

    def test_hurt_pending_example(self):
        today = {"healthy": 16.1, "mean": 16.1, "own": 16.1, "value": 16.1, "p_play": 1.0, "factors": []}
        out = WW.mix(today, [ent("10", 0.46, 16.1, 14.1)])
        self.assertEqual((out["healthy"], out["mean"], out["own"], out["value"]), (15.18, 15.18, 15.18, 15.18))
        self.assertEqual(out["factors"][-1]["factor"], WW.MIX_FACTOR)
        self.assertEqual(out["factors"][-1]["points"], -0.92)
        self.assertEqual(out["mate_mix"], [{"teammate_id": "10", "chance": 0.46}])
        self.assertEqual(today["healthy"], 16.1)                     # a new dict: the input is untouched

    def test_his_own_chance_scales_value(self):
        today = {"healthy": 16.1, "mean": 15.0, "own": 16.1, "value": 8.05, "p_play": 0.5}
        out = WW.mix(today, [ent("10", 0.46, 16.1, 14.1)])
        self.assertEqual((out["healthy"], out["value"]), (15.18, 7.59))
        self.assertEqual(out["mean"], 15.18)                         # 15.0 + (15.18 - 15.0): base defaults to today

    def test_two_mates_add(self):
        today = {"healthy": 10.0, "mean": 10.0, "own": 10.0, "value": 10.0, "p_play": 1.0}
        out = WW.mix(today, [ent("10", 0.5, 12.0, 10.0), ent("13", 0.25, 11.0, 10.0)])
        self.assertEqual(out["healthy"], 11.75)                      # +1.0 and +0.75

    def test_moves_the_blend_by_own_models_difference(self):
        """today is the blend's number, base the pass the what-ifs came from: the move lands on the blend."""
        today = {"healthy": 17.6, "mean": 17.0, "own": 16.1, "value": 17.6, "p_play": 1.0}
        base = {"healthy": 16.1, "mean": 16.1, "own": 16.1}
        out = WW.mix(today, [ent("10", 0.46, 16.1, 14.1)], base=base)
        self.assertEqual((out["healthy"], out["mean"], out["own"]), (16.68, 16.08, 15.18))

    def test_p_from_chance_function_and_bounds(self):
        today = {"healthy": 16.1, "mean": 16.1, "own": 16.1, "value": 16.1, "p_play": 1.0}
        e = [ent("10", 0.46, 16.1, 14.1)]
        self.assertEqual(WW.mix(today, e, lambda _: 1.0)["healthy"], 14.1)      # plays
        self.assertEqual(WW.mix(today, e, lambda _: 0.0)["healthy"], 16.1)      # sits
        self.assertIs(WW.mix(today, e, lambda _: None), today)                  # no chance: today stands
        self.assertIs(WW.mix(today, []), today)
        floor = WW.mix({**today, "healthy": 0.5}, [ent("10", 1.0, 5.0, 0.0)], base={"healthy": 5.0})
        self.assertEqual(floor["healthy"], 0.0)


def mix_ctx(mate_p=0.46, basis="hurt", sits=16.1, plays=14.1, locked=()):
    """A shared Ctx after the blend: Rodriguez ("11") 16.1 today; Tuten ("10") in doubt at mate_p."""
    sp = copy.deepcopy(SP)
    sp["10"]["injury_status"] = "Out" if basis == "hurt" else "Questionable"
    sp["13"]["injury_status"] = None
    mv = {k: {"healthy": 10.0, "mean": 10.0, "own": 10.0, "value": 10.0, "p_play": 1.0} for k in SP}
    mv["10"].update(p_play=mate_p, value=round(10.0 * mate_p, 2), **({"p_basis": basis} if basis else {}))
    mv["11"].update(healthy=sits, mean=sits, own=sits, value=sits)
    ctx = SimpleNamespace(matrix_values=mv, cur=team_data(SHARES))
    ctx._shared = {("live", 5): (copy.deepcopy(mv), {})}
    inp = SimpleNamespace(matrix=SimpleNamespace(id_map=IDS), injury_source="sleeper", season=2026,
                          sleeper_players=sp)

    def run(force, only):
        out = "Out" in force.values()
        return {pid: {"healthy": (sits if out else plays) if pid == "11" else 10.0,
                      "mean": (sits if out else plays) if pid == "11" else 10.0,
                      "own": (sits if out else plays) if pid == "11" else 10.0,
                      "value": (sits if out else plays) if pid == "11" else 10.0, "p_play": 1.0} for pid in only}
    live = lambda U, s, w, sp_, only=None, force=None: (run(force, only), {})   # noqa: E731
    return ctx, inp, live, set(locked)


class BoardMix(unittest.TestCase):
    """model.teammate_doubt_mix: ctx.matrix_values replaced once, before anything reads it."""

    def mixed(self, **kw):
        ctx, inp, live, locked = mix_ctx(**kw)
        warnings = []
        with mock.patch.object(matrix, "live", live):
            model.teammate_doubt_mix(ctx, inp, 5, locked, warnings)
        self.assertEqual(warnings, [])
        return ctx

    def test_hurt_pending_mate_mixes_the_row(self):
        ctx = self.mixed()
        self.assertEqual(ctx.matrix_values["11"]["value"], 15.18)
        self.assertEqual(ctx.matrix_values["10"]["value"], 4.6)       # the mate himself is untouched

    def test_questionable_mate_uses_his_served_chance(self):
        ctx = self.mixed(mate_p=0.8, basis=None)
        self.assertEqual(ctx.matrix_values["11"]["healthy"], round(0.8 * 14.1 + 0.2 * 16.1, 2))

    def test_ruled_out_or_locked_unchanged(self):
        ctx = self.mixed(mate_p=0.0)                                   # ruled out: the row already has it
        self.assertEqual(ctx.matrix_values["11"]["value"], 16.1)
        ctx = self.mixed(locked=("AAA",))                              # his game under way: pregame values
        self.assertEqual(ctx.matrix_values["11"]["value"], 16.1)

    def test_mixed_once_on_a_shared_ctx(self):
        """A second board on the same Ctx re-reads the blend's values and gets the same mix, not a second one."""
        ctx, inp, live, locked = mix_ctx()
        blend = copy.deepcopy(ctx.matrix_values)
        with mock.patch.object(matrix, "live", live):
            model.teammate_doubt_mix(ctx, inp, 5, locked, [])
            first = ctx.matrix_values
            ctx.matrix_values = copy.deepcopy(blend)                   # build_board: from the shared blend
            model.teammate_doubt_mix(ctx, inp, 5, locked, [])
        self.assertIs(ctx.matrix_values, first)
        self.assertEqual(ctx.matrix_values["11"]["value"], 15.18)

    def test_card_line_reads_the_same_entries(self):
        ctx, inp, live, locked = mix_ctx()
        players = [{"id": "11", "team": "AAA", "bye": False, "healthy_pts": 15.2, "exp_pts": 15.2, "p_play": 1.0,
                    "injury": {"status": None}}]
        calls = []
        with mock.patch.object(matrix, "live", lambda *a, **k: (calls.append(1), live(*a, **k))[1]):
            model.teammate_doubt_mix(ctx, inp, 5, locked, [])
            model.with_without_rows(ctx, inp, 5, players, locked, [])
        self.assertEqual(len(calls), 2)                                # the what-ifs run once, for both
        self.assertEqual((players[0]["with_without"][0]["if_sits"], players[0]["with_without"][0]["if_plays"]),
                         (16.1, 14.1))
        self.assertNotIn("row_assumes", players[0]["with_without"][0])

    def test_switch_off_leaves_the_values(self):
        with mock.patch.object(WW, "MIX", False):
            ctx = self.mixed()
        self.assertEqual(ctx.matrix_values["11"]["value"], 16.1)

    def test_qb_keeps_todays_number(self):
        """The mix was tested on RB/WR/TE rows only (research: QB rows excluded), though a QB's rec_out moves when a
        key receiver sits: his row keeps today's number (review, 7 Dec 2026), this week and next; the card line stays."""
        import os
        import tempfile
        import waivers
        ctx, inp, live, locked = mix_ctx()
        inp.sleeper_players["14"] = {"position": "QB", "team": "AAA", "last_name": "Passer", "injury_status": None}
        inp.matrix.id_map = {**IDS, "14": "g14"}
        for d in (ctx.matrix_values, ctx._shared[("live", 5)][0]):
            d["14"] = {"healthy": 18.0, "mean": 18.0, "own": 18.0, "value": 18.0, "p_play": 1.0}

        def live_qb(U, s, w, sp_, only=None, force=None):
            out, _ = live(U, s, w, sp_, only=only, force=force)
            h = 17.0 if "Out" in force.values() else 19.0
            out["14"] = {"healthy": h, "mean": h, "own": h, "value": h, "p_play": 1.0}
            return out, {}
        ctx.next_values = copy.deepcopy(ctx.matrix_values)
        ctx._shared[("next", 5)] = (copy.deepcopy(ctx.matrix_values), [])
        with tempfile.TemporaryDirectory() as d:
            inp.matrix.f = SimpleNamespace(cache_dir=Path(d))
            env = {k: v for k, v in os.environ.items() if k != "FAST_BUILD"}
            with mock.patch.object(matrix, "live", live_qb), mock.patch.dict(os.environ, env, clear=True), \
                    mock.patch.object(waivers, "ros_priced", lambda *a, **k: {"p_back": {6: 0.7}}):
                model.teammate_doubt_mix(ctx, inp, 5, locked, [])
                model.next_doubt_mix(ctx, inp, 5, model.datetime(2026, 12, 7, tzinfo=model.timezone.utc), object(), [])
        self.assertEqual(ctx.matrix_values["14"]["healthy"], 18.0)
        self.assertEqual(ctx.next_values["14"]["healthy"], 18.0)
        self.assertEqual(ctx.matrix_values["11"]["value"], 15.18)        # the back still mixes
        self.assertIn("14", ctx._shared[("with_without", 5)])          # the QB's card line keeps its what-ifs


class NextWeekMix(unittest.TestCase):
    """model.next_doubt_mix: next week's values mix with the mate's ros.p_back; the fast build's cache keeps
    the what-ifs (not a mixed number) and mixes on read, so full and fast builds give the same values."""

    def run_next(self, cache_dir, fast, p_back=0.7):
        import os
        import waivers
        ctx, inp, live, locked = mix_ctx()
        inp.matrix.f = SimpleNamespace(cache_dir=cache_dir)
        ctx.next_values = copy.deepcopy(ctx.matrix_values)
        ctx._shared[("next", 5)] = (copy.deepcopy(ctx.matrix_values), [])
        ros = {"weekly": {6: 5.0}, "p_back": {6: p_back}} if p_back is not None else {"weekly": {6: 5.0}}
        env = {**os.environ, "FAST_BUILD": "1"} if fast else {k: v for k, v in os.environ.items() if k != "FAST_BUILD"}
        warnings = []
        with mock.patch.object(matrix, "live", live), mock.patch.dict(os.environ, env, clear=True), \
                mock.patch.object(waivers, "ros_priced", lambda *a, **k: ros):
            model.teammate_doubt_mix(ctx, inp, 5, locked, warnings)
            model.next_doubt_mix(ctx, inp, 5, model.datetime(2026, 12, 7, tzinfo=model.timezone.utc), object(), warnings)
        return ctx, warnings

    def test_mixes_by_p_back_and_the_cache_mixes_on_read(self):
        import json
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            full, w1 = self.run_next(Path(d), fast=False)
            self.assertEqual(full.next_values["11"]["healthy"], round(0.7 * 14.1 + 0.3 * 16.1, 2))
            kept = json.loads((Path(d) / model.NEXT_WW_FILE.format(season=2026, week=5)).read_text())
            self.assertNotIn("values", kept)                           # what-ifs, never a mixed number
            self.assertEqual(kept["entries"]["11"][0]["sits"]["healthy"], 16.1)
            fast, w2 = self.run_next(Path(d), fast=True)
            self.assertEqual(fast.next_values, full.next_values)
            self.assertEqual((w1, w2), ([], []))
        with tempfile.TemporaryDirectory() as d:                       # a fast build with no copy says so
            fast, w = self.run_next(Path(d), fast=True)
            self.assertEqual(fast.next_values["11"]["healthy"], 16.1)
            self.assertTrue(any("Week 6" in x for x in w))

    def test_next_week_has_its_own_switch(self):
        """MIX_NEXT off leaves next week unmixed while this week still mixes."""
        import tempfile
        import with_without as WW
        with tempfile.TemporaryDirectory() as d, mock.patch.object(WW, "MIX_NEXT", False):
            ctx, _ = self.run_next(Path(d), fast=False)
        self.assertEqual(ctx.next_values["11"]["healthy"], 16.1)
        self.assertNotEqual(ctx.matrix_values["11"]["healthy"], 16.1)

    def test_no_p_back_reads_him_back(self):
        """A teammate the card prices no absence for (no p_back) plays next week, unless expected out."""
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            ctx, _ = self.run_next(Path(d), fast=False, p_back=None)
        self.assertEqual(ctx.next_values["11"]["healthy"], 16.1)          # Out (hurt) with no curve: as today
        with tempfile.TemporaryDirectory() as d:
            ctx, _ = self.run_next(Path(d), fast=False, p_back=1.0)
        self.assertEqual(ctx.next_values["11"]["healthy"], 14.1)


class Leak(unittest.TestCase):
    """The hurt-pending leak (reports/research_teammate_doubt.md): his teammates' roles read his chance."""

    def test_rows_out_now_and_vacated_read_the_chance(self):
        recent = {"m": {"team": "AAA"}}
        report = {"m": ("Out", None)}
        pp = SimpleNamespace(p_roles=lambda st, pr: 0.0 if st == "Out" else 1.0)
        self.assertEqual(matrix.rows_out_now(recent, report, pp, lambda g, t: None), {"m"})
        self.assertEqual(matrix.rows_out_now(recent, report, pp, lambda g, t: None, {"m": 0.6}), set())
        self.assertEqual(matrix.rows_out_now(recent, report, pp, lambda g, t: None, {"m": 0.3}), {"m"})
        d = SimpleNamespace(games={("AAA", 5): {}}, team={("AAA", w): {"tgt": 100.0, "car": 50.0} for w in range(1, 5)},
                            by_team_week={("AAA", w): [{"player_id": "m", "targets": 30, "carries": 0}] for w in range(1, 5)},
                            last_team={"m": "AAA"})
        self.assertEqual(matrix.vacated(d, report, 5)["AAA"][2], ["m"])
        self.assertEqual(matrix.vacated(d, report, 5, {"m": 0.6})["AAA"][2], [])
        self.assertEqual(matrix.vacated(d, report, 5, {"m": 0.3})["AAA"][2], ["m"])

    def test_out_now_from_statuses_reads_hurt_pending_by_chance(self):
        sp = {"s1": {"team": "AAA", "injury_status": "Out"}, "s2": {"team": "AAA", "injury_status": "Out"}}
        inp = SimpleNamespace(injury_source="sleeper", sleeper_players=sp, id_map={"s1": "A", "s2": "B"}, week=5)
        d = SimpleNamespace(by_team_week={("AAA", 4): [{"player_id": "A"}, {"player_id": "B"}]})
        self.assertEqual(model.out_now_from_statuses(inp, d), {"A", "B"})
        # By his chance, as matrix.rows_out_now reads it (status.likely_out(None, p)): one rule per build (review).
        self.assertEqual(model.out_now_from_statuses(inp, d, {"A": 0.6}), {"B"})
        self.assertEqual(model.out_now_from_statuses(inp, d, {"A": 0.3}), {"A", "B"})
        ctx = SimpleNamespace(matrix_values={"s1": {"p_basis": "hurt", "p_play": 0.46}, "s2": {"p_play": 0.0}})
        self.assertEqual(model.hurt_pending_gsis(ctx, inp), {"A": 0.46})
        self.assertEqual(model.out_now_from_statuses(inp, d, model.hurt_pending_gsis(ctx, inp)), {"A", "B"})

    def test_week_rows_live_mates_read_his_chance(self):
        """A live pass with a hurt-pending receiver ("9", DDD, Sleeper's left-over Out): his row's p_play_roles is
        the hurt chance, rule 3's out_now and vacated read it; forcing him Out (the with/without "sits") ignores it."""
        import qb_context
        import qb_quality
        import sources
        g9, g8 = fixtures.GSIS["9"], fixtures.GSIS["8"]
        sp = fixtures.sleeper_players()
        for k, v in sp.items():
            v.setdefault("gsis_id", fixtures.GSIS.get(k))
        sp["9"].update(injury_status="Out", injury_body_part="Hamstring")

        class Ret:
            def __init__(self, p):
                self.p = p

            def this_week_hurt(self, gsis, team, pos, *a):
                return self.p if gsis == g9 else None
        seen = {}
        real = matrix.rows_out_now

        def spy(*a, **k):
            seen["out_now"] = real(*a, **k)
            return seen["out_now"]

        def rows(p, force=None):
            U = PIT.universe(*PIT.base_data())
            with mock.patch.object(matrix.F, "sleeper_week_proj", lambda *a, **k: {}), \
                    mock.patch.object(matrix, "week_stats", lambda *a, **k: {}), \
                    mock.patch.object(qb_quality, "pbp_games", lambda *a, **k: {}), \
                    mock.patch.object(qb_quality, "_get", PIT.no_network), mock.patch.object(sources, "_get", PIT.no_network), \
                    mock.patch.object(qb_context, "_get", PIT.no_network), \
                    mock.patch.object(matrix, "hurt_returns", lambda *a, **k: Ret(p) if p is not None else None), \
                    mock.patch.object(matrix, "rows_out_now", spy):
                return {r["gsis"]: r for r in matrix.week_rows(U, PIT.SEASON, PIT.W, sleeper_players=sp, live=True,
                                                               force=force) if r.get("gsis")}
        none, hurt = rows(None), rows(0.6)
        self.assertEqual(none[g9]["p_play_roles"], 0.0)
        self.assertEqual(hurt[g9]["p_play_roles"], 0.6)
        self.assertEqual((hurt[g9]["p_play"], hurt[g9]["p_basis"]), (0.6, "hurt"))   # his own row: the hook
        self.assertNotIn(g9, seen["out_now"])
        self.assertGreater(none[g8]["rec_out"], 0.0)                   # read out before the fix
        self.assertEqual(hurt[g8]["rec_out"], 0.0)                     # 0.6: not out
        low = rows(0.3)
        self.assertIn(g9, seen["out_now"])                             # 0.3: out by his chance
        self.assertEqual(low[g8]["rec_out"], none[g8]["rec_out"])
        forced = rows(0.6, {g9: "Out"})                                # the "sits" what-if keeps him out
        self.assertIn(g9, seen["out_now"])
        self.assertEqual(forced[g8]["rec_out"], none[g8]["rec_out"])



class BuildBoardMix(unittest.TestCase):
    """build_board on the fixture league: a hurt-pending receiver ("9", DDD, chance 0.46) with a 30% target share;
    his teammate "8" (on my roster) is 16.1 if he sits, 14.1 if he plays. The row, the lineup, matchup odds and
    league odds read 15.18 (0.46 x 14.1 + 0.54 x 16.1); next week reads the mate's ros.p_back. matrix.live is the
    only fake; everything between it and the board is the served code."""

    def board(self, mix=True):
        import sim
        import league_sim
        import spikes
        inp = fixtures.inputs()
        inp.matrix = SimpleNamespace(id_map=dict(fixtures.GSIS), f=None)
        inp.matchups = [{"roster_id": 1, "matchup_id": 1}]
        inp.matchups_by_week = {5: inp.matchups}
        inp.rosters = inp.waiver["rosters"]
        g9 = fixtures.GSIS["9"]

        def live(U, s, w, spl, only=None, force=None):
            out = {}
            for pid in fixtures.PLAYERS:
                if only is not None and pid not in only:
                    continue
                h = (14.1 if force and None in force.values() else 16.1) if pid == "8" else 12.0
                out[pid] = {"healthy": h, "mean": h, "own": h, "value": h, "p_play": 1.0, "base": 10.0,
                            "intercept": 9.0, "design": "x", "factors": []}
                if pid == "9":
                    out[pid].update(p_play=0.46, value=5.52, p_basis="hurt")
            return out, {"rows": 1, "choice": {}, "importance": {}}
        real = spikes.team_shares
        seen = {}

        def shares(d, team, week):
            r = dict(real(d, team, week))
            if team == "DDD":
                r[g9] = (0.3, 0.0)
            return r

        def record(name):
            def f(*a, **k):
                seen[name] = a[2]
                return {}
            return f
        ctx = model.Ctx(inp)
        with mock.patch.object(matrix, "live", live), mock.patch.object(spikes, "team_shares", shares), \
                mock.patch.object(WW, "MIX", mix), mock.patch.object(sim, "matchup_block", record("matchup")), \
                mock.patch.object(league_sim, "league_block", record("odds")):
            b = model.build_board(inp, ctx)
        return b, ctx, seen

    @needs_assets()
    def test_row_lineup_and_odds_read_the_mix(self):
        b, ctx, seen = self.board()
        P = {p["id"]: p for p in b["players"]}
        self.assertEqual(ctx.matrix_values["8"]["value"], 15.18)
        self.assertEqual((P["8"]["exp_pts"], P["8"]["healthy_pts"], P["8"]["mean_pts"]), (15.2, 15.2, 15.2))
        self.assertIn("8", [s["player_id"] for s in b["lineup"]])
        self.assertEqual(seen["matchup"]["8"]["value"], 15.18)
        self.assertEqual(seen["odds"]["8"]["value"], 15.18)
        self.assertEqual(P["9"]["exp_pts"], 5.5)                        # the mate's own row is his own
        self.assertEqual([(w["if_sits"], w["if_plays"]) for w in P["8"]["with_without"]], [(16.1, 14.1)])
        pb = ctx.next_values["8"]["mate_mix"][0]["chance"]               # the card's p_back for Week 6
        card = wk_p_back(P["9"], 6)
        self.assertEqual(round(pb, 2), card)
        self.assertEqual(ctx.next_values["8"]["healthy"], round(pb * 14.1 + (1 - pb) * 16.1, 2))

    def test_switch_off_serves_the_sits_number(self):
        b, ctx, seen = self.board(mix=False)
        P = {p["id"]: p for p in b["players"]}
        self.assertEqual(P["8"]["exp_pts"], 16.1)
        self.assertEqual(seen["odds"]["8"]["value"], 16.1)


def wk_p_back(p, w):
    from weekkeys import wk_get
    return wk_get((p.get("ros") or {}).get("p_back"), w)


if __name__ == "__main__":
    unittest.main()
