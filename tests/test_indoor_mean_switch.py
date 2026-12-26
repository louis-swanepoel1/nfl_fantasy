"""Offline tests for the indoor mean lift behind a switch (scripts/indoor_mean.py, model.indoor_mean_values;
data/indoor_mean.json, data/indoor_mean_switch.json; reports/research_indoor_mean.md). No network, no numpy.

The rule: while the switch says JSON true, this week's "mean" (mean_pts: the number every sum reads) of a player
in the target set (every RB, the gate's lead and other backs) whose game is at a fixed dome is multiplied by
(1 + g), g clipped at 15%. The median (healthy_pts, exp_pts, the value) never moves; an outdoor, open, closed
(known only as played) or unknown roof, a WR or TE, a kicked-off player, next week and the pre-kickoff values are
never lifted. Any doubt (missing, broken or stale parameters) = no lift and a warning. Shipped OFF: switching on
is the owner's. Nothing reaches the published board."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import display  # noqa: E402
import indoor_mean as IM  # noqa: E402
import ledger  # noqa: E402
import model  # noqa: E402

SEASON, WEEK = 2026, 17


def prm(**kw):
    p = {"g": 0.05, "clip": 0.15, "k": 4800, "min_in": 300, "min_out": 600, "target_roles": ["lead", "other_rb"],
         "positions": ["RB"], "live_roofs": ["dome"],
         "fit": {"season": 2026, "through_week": 15, "for_season": 2026, "n_in": 2458, "n_out": 5509}}
    p.update(kw)
    return p


def value(mean=10.0, healthy=9.0, lead=None):
    v = {"healthy": healthy, "mean": mean, "value": healthy * 0.9, "p_play": 0.9, "factors": [], "intercept": 1.0,
         "base": 1.0}
    if lead is not None:
        v["factors"] = [{"factor": "om_lead", "label": "Lead back", "value": lead, "points": 0.3}]
    return v


# Six players: an RB at a dome, at an outdoor game, at a closed retractable roof, at an unknown roof, a WR at the
# dome, and an RB at a dome game already under way (locked).
TEAMS = {"r_dome": ("RB", "DET"), "r_out": ("RB", "GB"), "r_closed": ("RB", "HOU"), "r_blank": ("RB", "ARI"),
         "w_dome": ("WR", "DET"), "r_locked": ("RB", "MIN")}
GAMES = {"DET": ("g1", "dome"), "GB": ("g2", "outdoors"), "HOU": ("g3", "closed"), "ARI": ("g4", ""),
         "MIN": ("g5", "dome")}


def world():
    sp = {sid: {"position": pos, "team": team} for sid, (pos, team) in TEAMS.items()}
    sched = [{"game_id": gid, "season": SEASON, "week": WEEK, "roof": roof} for gid, roof in GAMES.values()]
    sched.append({"game_id": "g1_last", "season": SEASON - 1, "week": WEEK, "roof": "outdoors"})
    inp = SimpleNamespace(season=SEASON, sleeper_players=sp, schedule=sched)
    d = SimpleNamespace(games={(team, WEEK): {"game_id": gid} for team, (gid, _) in GAMES.items()})
    mv = {sid: value() for sid in TEAMS}
    pv, nv = {"r_locked": value(mean=8.0)}, {"r_dome": value(mean=7.0)}
    ctx = SimpleNamespace(matrix_values=mv, pregame_values=pv, next_values=nv, _shared={})
    return ctx, inp, d


class Switch:
    """Patch the switch and the parameters file for one test (the repo's files are never written)."""

    def __init__(self, test, on, params="default"):
        tmp = Path(tempfile.mkdtemp())
        sw, pf = tmp / "switch.json", tmp / "params.json"
        sw.write_text(json.dumps({"on": on}))
        if params == "default":
            pf.write_text(json.dumps(prm()))
        elif params is not None:
            pf.write_text(params if isinstance(params, str) else json.dumps(params))
        for name, val in (("SWITCH_PATH", sw), ("PARAMS_PATH", pf)):
            p = mock.patch.object(IM, name, val)
            p.start()
            test.addCleanup(p.stop)


def run(ctx, inp, d, locked=("MIN",)):
    warnings = []
    with mock.patch.object(model, "shared", lambda c, key, fn: fn()):
        model.indoor_mean_values(ctx, inp, d, WEEK, set(locked), warnings)
    return warnings


class Files(unittest.TestCase):
    def test_switch_in_the_repo_is_off(self):
        """Shipped OFF (owner, 22 Dec 2026: "Ask me only for decisions needed"): switching on is the owner's."""
        self.assertIs(json.loads(IM.SWITCH_PATH.read_text())["on"], False)
        self.assertFalse(IM.switch_on())

    def test_params_are_the_registered_primary(self):
        p = json.loads(IM.PARAMS_PATH.read_text())
        gate = json.loads((ROOT / "reports" / "runs" / "indoor-mean" / "t1-gate.json").read_text())
        self.assertEqual(p["target_roles"], list(gate["target_set"]))
        self.assertEqual(p["clip"], 0.15)
        self.assertEqual((p["min_in"], p["min_out"]), (300, 600))
        self.assertIn(p["k"], (0, 150, 300, 600, 1200, 2400, 4800))
        self.assertLessEqual(abs(p["g"]), p["clip"])
        self.assertEqual(p["live_roofs"], ["dome"])          # closed is known only as played (T2)
        f = p["fit"]
        self.assertGreaterEqual(f["n_in"], 300)
        self.assertGreaterEqual(f["n_out"], 600)
        shrink = f["n_in"] / (f["n_in"] + p["k"])
        self.assertAlmostEqual(p["g"], max(-0.15, min(0.15, shrink * (f["r_in"] / f["r_out"] - 1))), places=5)

    def test_switch_only_json_true_is_on(self):
        for doc, on in (({"on": True}, True), ({"on": "true"}, False), ({"on": 1}, False), ({}, False)):
            with tempfile.TemporaryDirectory() as t:
                p = Path(t) / "s.json"
                p.write_text(json.dumps(doc))
                self.assertIs(IM.switch_on(p), on, doc)
        self.assertFalse(IM.switch_on(Path("/nonexistent/s.json")))


class Rule(unittest.TestCase):
    def test_lift_multiplies_and_the_clip_holds(self):
        self.assertAlmostEqual(IM.lift(10.0, prm(g=0.05)), 10.5)
        self.assertAlmostEqual(IM.lift(10.0, prm(g=0.40)), 11.5)        # clipped at +15%
        self.assertAlmostEqual(IM.lift(10.0, prm(g=-0.40)), 8.5)        # and at -15%
        self.assertEqual(IM.lift(0.0, prm(g=0.05)), 0.0)

    def test_applies_only_to_target_roles_at_a_live_roof(self):
        p = prm()
        self.assertTrue(IM.applies(p, "RB", None, "dome"))              # every RB is in T: lead flag not needed
        self.assertTrue(IM.applies(p, "RB", 0.0, "dome"))
        for roof in ("outdoors", "open", "closed", "", None, "retractable"):
            self.assertFalse(IM.applies(p, "RB", 1.0, roof), roof)
        for pos in ("WR", "TE", "QB", "K", "DEF", None):
            self.assertFalse(IM.applies(p, pos, 1.0, "dome"), pos)

    def test_a_role_split_target_needs_the_lead_flag(self):
        p = prm(target_roles=["lead"])
        self.assertTrue(IM.applies(p, "RB", 1.0, "dome"))
        self.assertFalse(IM.applies(p, "RB", 0.0, "dome"))
        self.assertFalse(IM.applies(p, "RB", None, "dome"))             # unknown: no lift
        self.assertEqual(IM.lead_of(value(lead=1.0)), 1.0)
        self.assertIsNone(IM.lead_of(value()))

    def test_load_refuses_any_doubt(self):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "p.json"
            self.assertEqual(IM.load(SEASON, WEEK, f)[1], "no parameters file")
            f.write_text("{not json")
            self.assertEqual(IM.load(SEASON, WEEK, f)[1], "parameters file unreadable")
            f.write_text(json.dumps({"g": 0.01}))
            self.assertEqual(IM.load(SEASON, WEEK, f)[1], "parameters file incomplete")
            f.write_text(json.dumps(prm(g=0.2)))
            self.assertEqual(IM.load(SEASON, WEEK, f)[1], "factor outside its clip")
            f.write_text(json.dumps(prm()))
            self.assertIsNotNone(IM.load(SEASON, WEEK, f)[0])
            self.assertIn("fitted for 2026", IM.load(2027, 1, f)[1])     # a fit older than the season
            self.assertIn("fitted for 2026", IM.load(2025, 17, f)[1])    # a replay before the fit's data
            self.assertIn("Week 15", IM.load(SEASON, 15, f)[1])          # fitted on this week or later
            self.assertIsNone(IM.load(SEASON, 16, f)[1])


class Wiring(unittest.TestCase):
    def test_off_changes_nothing(self):
        Switch(self, on=False)
        ctx, inp, d = world()
        before = ctx.matrix_values
        snap = json.dumps(before, sort_keys=True)
        self.assertEqual(run(ctx, inp, d), [])
        self.assertIs(ctx.matrix_values, before)
        self.assertEqual(json.dumps(ctx.matrix_values, sort_keys=True), snap)

    def test_off_reads_no_parameters(self):
        Switch(self, on=False, params="{broken")
        ctx, inp, d = world()
        self.assertEqual(run(ctx, inp, d), [])                         # no warning while off

    def test_on_lifts_the_mean_of_an_indoor_back_only(self):
        Switch(self, on=True)
        ctx, inp, d = world()
        pv, nv = json.dumps(ctx.pregame_values, sort_keys=True), json.dumps(ctx.next_values, sort_keys=True)
        old = {sid: dict(v) for sid, v in ctx.matrix_values.items()}
        self.assertEqual(run(ctx, inp, d), [])
        mv = ctx.matrix_values
        self.assertAlmostEqual(mv["r_dome"]["mean"], 10.0 * 1.05)
        self.assertEqual(mv["r_dome"][IM.KEY], 0.05)
        for k in ("healthy", "value", "p_play", "factors"):               # the median and the value never move
            self.assertEqual(mv["r_dome"][k], old["r_dome"][k], k)
        for sid in ("r_out", "r_closed", "r_blank", "w_dome", "r_locked"):
            self.assertEqual(mv[sid], old[sid], sid)
            self.assertNotIn(IM.KEY, mv[sid])
        self.assertEqual(json.dumps(ctx.pregame_values, sort_keys=True), pv)   # kicked off: the pre-kickoff number
        self.assertEqual(json.dumps(ctx.next_values, sort_keys=True), nv)      # this week only

    def test_on_never_lifts_twice(self):
        Switch(self, on=True)
        ctx, inp, d = world()
        run(ctx, inp, d)
        run(ctx, inp, d)
        self.assertAlmostEqual(ctx.matrix_values["r_dome"]["mean"], 10.5)

    def test_on_without_a_mean_lifts_from_the_healthy_number(self):
        Switch(self, on=True)
        ctx, inp, d = world()
        del ctx.matrix_values["r_dome"]["mean"]
        run(ctx, inp, d)
        self.assertAlmostEqual(ctx.matrix_values["r_dome"]["mean"], 9.0 * 1.05)
        self.assertEqual(ctx.matrix_values["r_dome"]["healthy"], 9.0)

    def test_missing_or_stale_parameters_fall_back_with_a_warning(self):
        for params in (None, "{broken", prm(fit={"season": 2025, "through_week": 17, "for_season": 2025}),
                       prm(fit={"season": 2026, "through_week": 17, "for_season": 2026})):
            with self.subTest(params=str(params)[:40]):
                Switch(self, on=True, params=params)
                ctx, inp, d = world()
                before = ctx.matrix_values
                w = run(ctx, inp, d)
                self.assertIs(ctx.matrix_values, before)
                self.assertEqual(len(w), 1)
                self.assertTrue(w[0].startswith("Indoor mean lift off this build"), w)

    def test_a_failure_never_fails_the_board(self):
        Switch(self, on=True)
        ctx, inp, d = world()
        before = ctx.matrix_values
        with mock.patch.object(IM, "apply_values", side_effect=RuntimeError("x")):
            w = run(ctx, inp, d)
        self.assertIs(ctx.matrix_values, before)
        self.assertEqual(len(w), 1)


class Published(unittest.TestCase):
    def board(self):
        p = {"id": "r_dome", "name": "A Back", "pos": "RB", "team": "DET", "kickoff_utc": "2026-12-27T18:00:00Z",
             "exp_pts": 8.1, "healthy_pts": 9.0, "mean_pts": 10.5, "p_play": 0.9,
             "matrix": {"factors": [], "intercept": 1.0, "base": 1.0, IM.KEY: 0.05}}
        return {"season": SEASON, "week": WEEK, "generated_at": "2026-12-26T10:00:00Z", "players": [p]}

    def test_public_board_carries_no_new_key(self):
        pub = json.dumps(display.public_board(self.board()))
        self.assertNotIn(IM.KEY, pub)                    # the g is private (matrix is stripped); mean_pts was
        self.assertIn('"mean_pts": 10.5', pub)          # published before this layer and keeps its one key

    def test_ledger_records_the_lift(self):
        with tempfile.TemporaryDirectory() as t:
            from datetime import datetime, timezone
            rec = ledger.update(self.board(), Path(t), now=datetime(2026, 12, 26, 10, 0, tzinfo=timezone.utc))
            e = rec["players"]["r_dome"]
            self.assertEqual(e[IM.KEY], 0.05)
            self.assertEqual(e["mean_pts"], 10.5)
            b = self.board()
            del b["players"][0]["matrix"][IM.KEY]
            rec = ledger.update(b, Path(t) / "x", now=datetime(2026, 12, 26, 10, 0, tzinfo=timezone.utc))
            self.assertNotIn(IM.KEY, rec["players"]["r_dome"])


if __name__ == "__main__":
    unittest.main()
