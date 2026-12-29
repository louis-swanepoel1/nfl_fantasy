"""The plays-hurt discount (reports/plays_hurt.md; scripts/plays_hurt.py) sits behind derived_r6's PLAYS_HURT switch
and is read only with PLAY_CALIB. Off (the default) no value moves; on, a listed RB/WR/TE's number if he plays this
week is served x (1 - d) by his final practice line and his expected number follows; unlisted players, the hurt
family, the return curve's rows, QB/K/DEF, the mean and next week stay as they were. Standard library, no network."""
from __future__ import annotations

import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import derived_r6 as R6  # noqa: E402
import plays_hurt as PH  # noqa: E402

PARAMS = {"version": 1, "d": {"FULL": 0.03, "LIMITED": 0.06, "DNP": 0.10}, "fitted": {"season": 2026, "through_week": 11}}
POS = {"wr_q": "WR", "wr_ok": "WR", "rb_d": "RB", "te_full": "TE", "qb": "QB", "hurt": "WR", "ir": "RB", "none": "WR",
       "out": "WR", "sure": "WR"}


sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/assets_skip.py
from assets_skip import needs_assets  # noqa: E402  (private assets: skip with the reason when absent)


def on(*names):
    return mock.patch.object(R6, "ON", frozenset(names))


def entry(healthy=10.0, p=0.8, status="Questionable", practice="Limited Participation in Practice", **kw):
    return {"healthy": healthy, "p_play": p, "value": round(healthy * p, 2), "mean": 11.0, "status": status,
            "practice": practice, **kw}


def values():
    return {"wr_q": entry(), "wr_ok": entry(status=None, practice="Full Participation in Practice", p=0.92),
            "rb_d": entry(status="Doubtful", practice="Did Not Participate In Practice", p=0.05),
            "te_full": entry(practice="Full Participation in Practice"), "qb": entry(),
            "hurt": entry(status="Doubtful", p=0.46, p_basis="hurt"), "ir": entry(status="IR (off report)", p=0.3),
            "none": entry(practice=None), "out": entry(status="Out", p=0.0), "sure": entry(p=1.0)}


class Default(unittest.TestCase):
    """On by the owner's word (23 Dec 2026, option card: "Review, then on", the pair with PLAY_CALIB). Switching it
    off by default fails here."""

    def test_on(self):
        self.assertTrue(PH.is_on())
        self.assertTrue(R6.named_on("PLAYS_HURT"))

    def test_switched_off(self):
        with on():
            self.assertFalse(PH.is_on())

    @needs_assets("data/plays_hurt.json")
    def test_the_live_table_is_dated(self):
        f = PH.load(PH.PARAMS_PATH)["fitted"]
        self.assertIsInstance(f["season"], int)
        self.assertIsInstance(f["through_week"], int)

    def test_all_derived_does_not_reach_it(self):
        with mock.patch.object(R6, "ON", True):
            self.assertFalse(PH.is_on())

    def test_never_without_the_recalibrated_chance(self):
        with on("PLAYS_HURT"):
            self.assertFalse(PH.is_on())
        with on("PLAY_CALIB"):
            self.assertFalse(PH.is_on())
        with on("PLAY_CALIB", "PLAYS_HURT"):
            self.assertTrue(PH.is_on())

    @needs_assets("data/plays_hurt.json")
    def test_live_table(self):
        p = PH.load(PH.PARAMS_PATH)
        self.assertIsNotNone(p)
        d = p["d"]
        self.assertTrue(0.0 <= d["FULL"] <= d["LIMITED"] <= d["DNP"] <= PH.CLIP)


class Apply(unittest.TestCase):
    def run_(self, v=None, season=2026, week=16, params=PARAMS):
        v = values() if v is None else v
        return v, PH.apply(v, POS.get, season, week, params)

    def test_listed_rows_by_practice_line(self):
        v, out = self.run_()
        self.assertEqual(out["wr_q"]["healthy"], 9.4)
        self.assertEqual(out["wr_q"]["value"], round(9.4 * 0.8, 2))
        self.assertEqual(out["wr_q"]["plays_hurt"], 0.06)
        self.assertEqual(out["te_full"]["healthy"], 9.7)
        self.assertEqual(out["rb_d"]["healthy"], 9.0)
        self.assertEqual(out["none"]["healthy"], 9.4)            # listed, no practice line: the LIMITED cell
        self.assertEqual(out["wr_q"]["mean"], 11.0)              # sums and odds keep the mean

    def test_everyone_else_unchanged(self):
        v, out = self.run_()
        for k in ("wr_ok", "qb", "hurt", "ir", "out", "sure"):
            self.assertIs(out[k], v[k], k)
        self.assertEqual(v["wr_q"]["healthy"], 10.0)             # the input is not edited in place

    def test_same_answer_twice(self):
        _, out = self.run_()
        again = PH.apply(out, POS.get, 2026, 16, PARAMS)
        self.assertEqual(again["wr_q"], out["wr_q"])

    def test_point_in_time(self):
        v, out = self.run_(week=11)                              # fitted through Week 11: Week 11 is refused
        self.assertIs(out, v)
        v, out = self.run_(season=2025, week=16)
        self.assertIs(out, v)

    def test_clip_and_no_lift(self):
        p = dict(PARAMS, d={"FULL": -0.2, "LIMITED": 0.9, "DNP": 0.1})
        v, out = self.run_(params=p)
        self.assertIs(out["te_full"], v["te_full"])              # a negative d is no lift
        self.assertEqual(out["wr_q"]["healthy"], 7.0)            # capped at 30%

    def test_missing_or_broken_table(self):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "x.json"
            self.assertIsNone(PH.load(f))
            f.write_text(json.dumps({"d": {"FULL": 0.1}}))
            g = Path(t) / "y.json"
            g.write_text(json.dumps({"d": {"FULL": 0.1}}))
            self.assertIsNone(PH.load(g))
        v = values()
        self.assertIs(PH.apply(v, POS.get, 2026, 16, {}), v)


class Hook(unittest.TestCase):
    """model.plays_hurt_values: off, a replay or a failure returns the blend's result untouched."""

    def setUp(self):
        import model
        self.M = model
        self.inp = types.SimpleNamespace(season=2026, sleeper_players={k: {"position": p} for k, p in POS.items()})

    def res(self):
        return (values(), values(), {"wr_q": entry()}, ["note"], {"s": 1})

    def test_off_is_identity(self):
        r = self.res()
        with on():
            self.assertIs(self.M.plays_hurt_values(r, self.inp, 16, True), r)
        with on("PLAYS_HURT"):
            self.assertIs(self.M.plays_hurt_values(r, self.inp, 16, True), r)

    def test_on_live_only_this_week_only(self):
        r = self.res()
        with on("PLAY_CALIB", "PLAYS_HURT"), mock.patch.object(PH, "load", lambda path=None: PARAMS):
            self.assertIs(self.M.plays_hurt_values(r, self.inp, 16, False), r)       # a replay: the chance isn't recalibrated
            mv, pv, nv, notes, summary = self.M.plays_hurt_values(r, self.inp, 16, True)
        self.assertEqual(mv["wr_q"]["healthy"], 9.4)
        self.assertEqual(pv["wr_q"]["healthy"], 9.4)
        self.assertEqual(nv["wr_q"]["healthy"], 10.0)            # next week unchanged
        self.assertEqual((notes, summary), (["note"], {"s": 1}))

    def test_failure_keeps_the_values(self):
        r = self.res()
        with on("PLAY_CALIB", "PLAYS_HURT"), mock.patch.object(PH, "apply", side_effect=RuntimeError("x")):
            self.assertIs(self.M.plays_hurt_values(r, self.inp, 16, True), r)


class Scope(unittest.TestCase):
    def test_a_status_that_reads_healthy_is_not_listed(self):
        """Only Questionable and Doubtful are listed: a non-empty status that counts as healthy ("Active") is never
        discounted (adding HEALTHY to LISTED fails here)."""
        import status as AV
        self.assertEqual(AV.category("Active"), AV.HEALTHY)
        e = entry(status="Active")
        self.assertFalse(PH.in_scope(e, "WR"))
        out = PH.apply({"wr": e}, lambda sid: "WR", 2026, 16, PARAMS)
        self.assertEqual(out["wr"]["healthy"], 10.0)
        self.assertNotIn(PH.MARK, out["wr"])

    def test_an_undated_table_is_refused(self):
        """N1: a table without integer fitted.season and through_week can't be checked point in time: refused, never
        a crash comparing None with a week."""
        for fitted in (None, {}, {"season": 2026}, {"season": "2026", "through_week": 11},
                       {"season": 2026, "through_week": 11.0}):
            p = {k: v for k, v in PARAMS.items() if k != "fitted"}
            if fitted is not None:
                p["fitted"] = fitted
            with tempfile.TemporaryDirectory() as t:
                f = Path(t) / "t.json"
                f.write_text(json.dumps(p))
                self.assertIsNone(PH.load(f))
            v = values()
            self.assertIs(PH.apply(v, POS.get, 2026, 16, p), v)


class FrozenBeforeKickoff(unittest.TestCase):
    """B1: after kickoff blend_live rebuilds the pre-kickoff value from the ledger's frozen number, which was
    published after its discount; the discount never runs on it again (any position, any team's board)."""

    def setUp(self):
        import blend_live as BL
        self.BL = BL
        # a Questionable WR with a limited practice: 10.0 healthy, published 9.4 after the 6% discount
        self.pub = {"w": {"published_at": "2026-12-20T10:00:00Z", "kickoff_utc": "2026-12-20T18:00:00Z",
                          "healthy_pts": 9.4, "mean_pts": 10.5, "exp_pts": 7.5, "recipe": "W1+s", "plays_hurt": 0.06},
                    "x": {"published_at": "2026-12-20T10:00:00Z", "kickoff_utc": "2026-12-20T18:00:00Z",
                          "healthy_pts": 9.4, "mean_pts": 10.5, "exp_pts": 7.5, "recipe": "W1+s"}}

    def rebuilt(self):
        rep = types.SimpleNamespace(note=lambda *a: None, warn=lambda *a: None)
        pv = {sid: entry(fit="median") for sid in ("w", "x")}
        return self.BL._merge_kind(pv, {"neutral": {}}, "this", {"WR": object()}, {"counts": {}, "recipes": {}},
                                   rep, "pv", {"w": "WR", "x": "WR"}, self.pub)

    def test_the_frozen_number_is_marked(self):
        pv = self.rebuilt()
        self.assertEqual(pv["w"]["healthy"], 9.4)
        self.assertTrue(pv["w"][self.BL.FROZEN])
        self.assertEqual(pv["w"][PH.MARK], 0.06)                 # the ledger's d carried back
        self.assertTrue(pv["x"][self.BL.FROZEN])                 # an entry from before d was recorded: still marked
        self.assertNotIn(PH.MARK, pv["x"])

    def test_a_frozen_already_discounted_number_does_not_move(self):
        pv = self.rebuilt()
        out = PH.apply(pv, lambda sid: "WR", 2026, 16, PARAMS)
        for sid in ("w", "x"):
            self.assertEqual(out[sid]["healthy"], 9.4)          # not 9.4 x 0.94 = 8.84
        import model
        inp = types.SimpleNamespace(season=2026, sleeper_players={"w": {"position": "WR"}, "x": {"position": "WR"}})
        with on("PLAY_CALIB", "PLAYS_HURT"), mock.patch.object(PH, "load", lambda path=None: PARAMS):
            mv2, pv2 = model.plays_hurt_values((values(), pv, {}, [], {}), inp, 16, True)[:2]
        self.assertEqual((pv2["w"]["healthy"], pv2["x"]["healthy"]), (9.4, 9.4))

    def test_an_own_model_publication_is_discounted_once(self):
        """The ledger holds own_model's number (no recipe): the pre-kickoff value is own_model's recomputed, before
        the discount, so the discount runs once, as it did for the published number."""
        self.pub["w"].pop("recipe")
        pv = self.rebuilt()
        self.assertNotIn(self.BL.FROZEN, pv["w"])
        self.assertEqual(PH.apply(pv, lambda sid: "WR", 2026, 16, PARAMS)["w"]["healthy"], 9.4)


if __name__ == "__main__":
    unittest.main()
