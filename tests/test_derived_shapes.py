"""Derived input shapes (reports/derive_input_shapes.md; owner, 23 Dec 2026: "It must be derived from data"): the
window and cap values whose registered primary passed the sound path sit behind own_model.DERIVED_SHAPES, OFF.
Off, every om_* field, trend field and Base number on a synthetic history is the pre-change code's, key for key
(tests/fixtures/derived_shapes_off.json, frozen from origin/main's own_model at FIELDS_VERSION 22 before the switch
was added). On, each wired constant moves the fields it builds, only on rows of its position. Every value changes
fields the Blend's stores read, so the switch may only be on at a new FIELDS_VERSION (stores rebuilt, the owner's
word). Standard library, no network."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import healthy_share as HS  # noqa: E402
import news as NEWS  # noqa: E402
import own_model as OM  # noqa: E402

FROZEN = ROOT / "tests" / "fixtures" / "derived_shapes_off.json"
REGISTRY = ROOT / "reports" / "registry" / "derive_input_shapes_20270102.jsonl"
MEASURED_AT = 22      # the FIELDS_VERSION the walks ran on: ON here would change stored fields silently
LIVE = OM.DERIVED_SHAPES    # the shipped switch, read before any test patches it
TODAY = {"NTD_WINDOW": 6, "TD_WINDOW": 8, "TREND_L3_WINDOW": 3, "MISS_CAP": 8, "YRS_CAP": 12}
PART = {"NTD_WINDOW": "NTD_WINDOW", "TD_WINDOW": "TD_WINDOW", "TREND_L3_WINDOW": "TREND_L3_WINDOW", "MISS_CAP": "HIST_CAPS:miss", "YRS_CAP": "HIST_CAPS:yrs"}
# the fields each constant builds. USAGE_WINDOW passed (RB 3, WR 8, TE 7) but is not wired: it sets the team's usage
# denominator, so a per-position window would move other positions' shares in a mix no walk measured.
BUILDS = {"NTD_WINDOW": ("om_ntd",), "TD_WINDOW": ("om_td",), "MISS_CAP": ("om_miss",), "YRS_CAP": ("om_yrs",),
          "TREND_L3_WINDOW": ("om_b_step",)}
# passed with one season clearly worse (z < -2), remembered by a season guard if switched on
GUARDED = {("TREND_L3_WINDOW", "WR"), ("MISS_CAP", "TE")}
# fields computed from a wired field in the same row (om_miss feeds the injury-news fields; trend's window every b_*)
DOWNSTREAM = {"MISS_CAP": {"nw_r_inj", "nw_r_inj_shr"},
              "TREND_L3_WINDOW": {"om_b_snap_step", "om_b_snap_jump", "om_b_form", "om_b_eff", "om_b_pr_shift"}}
POS_OF = {"wr1": "WR", "wr2": "WR", "te": "TE", "rb": "RB"}
SKIP = (OM.FIELDS_VERSION_ROW,)      # the version stamp itself is not a field


def _stat(pid, pos, season, week, tgt, car=0, td=0):
    rec = int(tgt * 0.6)
    pts = round(rec + 0.8 * tgt + car * 0.5 + 6 * td, 1)
    return {"player_id": pid, "position": pos, "season": str(season), "week": str(week), "season_type": "REG",
            "team": "T0", "carries": str(car), "rushing_yards": str(4 * car), "rushing_tds": str(td if car else 0),
            "targets": str(tgt), "receptions": str(rec), "receiving_yards": str(8 * tgt),
            "receiving_tds": str(0 if car else td), "fantasy_points_ppr": str(pts), "passing_tds": "0"}


def _hist():
    """Two seasons of one team: wr1 and rb every game with varying usage and touchdowns; wr2 out from 2026 week 3
    (9 team games missed by week 12); te out from week 8 (4 missed); rb drafted 2012 (14 years), wr1 2015."""
    pw = []
    for s, last in ((2025, 17), (2026, 11)):
        for w in range(1, last + 1):
            k = w + (3 if s == 2026 else 0)
            pw.append(_stat("wr1", "WR", s, w, 4 + (3 * k) % 7, td=1 if k % 3 == 0 else 0))
            pw.append(_stat("rb", "RB", s, w, 1 + k % 4, 8 + (5 * k) % 9, td=1 if k % 4 == 1 else 0))
            if s == 2025 or w <= 2:
                pw.append(_stat("wr2", "WR", s, w, 3 + (2 * k) % 5, td=1 if k % 5 == 2 else 0))
            if s == 2025 or w <= 7:
                pw.append(_stat("te", "TE", s, w, 2 + (5 * k) % 6, td=1 if k % 4 == 3 else 0))
    sched = [{"season": str(s), "week": str(w), "game_type": "REG", "home_team": "T0", "away_team": "T1"}
             for s in (2025, 2026) for w in range(1, 18)]
    h = OM.History({s: [r for r in pw if r["season"] == str(s)] for s in (2025, 2026)}, sched,
                   draft={"wr1": (2015, 40), "rb": (2012, 20), "wr2": (2020, 150), "te": (2019, 90)})
    for r in pw:        # offensive snap shares (trend's b_snap_step)
        s, w, g = int(r["season"]), int(r["week"]), r["player_id"]
        h.extra[(g, s, w)] = {"snap": round(0.4 + 0.05 * ((w * len(g)) % 9), 3)}
    return h


HURT = {("wr1", 2026, 5), ("wr1", 2026, 9), ("rb", 2026, 4), ("rb", 2026, 10), ("te", 2026, 3), ("te", 2026, 7)}


def _news():
    """Injury reports: a few weeks listed Questionable with a limited practice (healthy_share's "played hurt"); no
    weekly rosters."""
    rep = {s: [{"week": str(w), "gsis_id": g, "report_status": "Questionable", "practice_status":
                "Limited Participation in Practice", "report_primary_injury": "Knee"} for g, s_, w in HURT if s_ == s]
           for s in (2025, 2026)}
    return NEWS.News(rep, {})


def _rows(hs_on: bool) -> dict:
    hist = _hist()
    if hs_on:
        hist.news = _news()
    rows = [{"season": 2026, "week": 12, "pos": p, "team": "T0", "gsis": g, "p_play": 1.0} for g, p in POS_OF.items()]
    with mock.patch.object(HS, "FORCE", {p: hs_on for p in ("RB", "WR", "TE")}):
        out = OM.add_fields(rows, hist)
    return {r["gsis"]: r for r in out}


def _clean(v):
    if isinstance(v, float):
        return round(v, 9)
    if isinstance(v, dict):
        return {k: _clean(x) for k, x in sorted(v.items())}
    if isinstance(v, (list, tuple)):
        return [_clean(x) for x in v]
    return v


def _base(r: dict) -> float:
    """A Base number: a fixed ridge over the position's FEATURES (no calibration, no QB layer)."""
    names = list(OM.FEATURES[r["pos"]])
    n = len(names)
    m = {"pos": r["pos"], "names": names, "beta": [5.0] + [0.1 + 0.01 * i for i in range(n)], "mu": [0.0] * n,
         "sd": [1.0] * n}
    with mock.patch.object(OM, "QB_LAYER_POS", ()):
        return OM.predict(m, r)[0]


def snapshot() -> dict:
    """{"hs_off"|"hs_on": {gsis: {"fields": every key of the row (the history dict _f included), "base": number}}}."""
    out = {}
    for tag, on in (("hs_off", False), ("hs_on", True)):
        rows = _rows(on)
        out[tag] = {g: {"fields": _clean({k: v for k, v in r.items() if k not in SKIP and k != "_g"}),
                        "base": _clean(_base(r))} for g, r in sorted(rows.items())}
    return out


def _f(rows, g, k):
    return rows[g].get(k)


class TheSwitch(unittest.TestCase):
    def setUp(self):          # every test starts with the switch off and turns it on itself
        p = mock.patch.object(OM, "DERIVED_SHAPES", False)
        p.start()
        self.addCleanup(p.stop)

    def test_off_on_this_branch(self):
        self.assertIs(LIVE, False)

    def test_refuses_on_at_the_measured_fields_version(self):
        # every wired value changes a field the Blend's stores read: on needs a FIELDS_VERSION bump and rebuilt stores
        self.assertFalse(LIVE and OM.FIELDS_VERSION <= MEASURED_AT,
                         "DERIVED_SHAPES on at the measured FIELDS_VERSION: bump it and rebuild the Blend's stores")

    def test_constants_hold_todays_values(self):
        for name, v in TODAY.items():
            self.assertEqual(getattr(OM, name), v, name)

    def test_off_reads_today_for_every_position(self):
        for name in TODAY:
            for pos in ("QB", "RB", "WR", "TE", "K", "DEF", None):
                self.assertEqual(OM.shape(name, pos), TODAY[name], (name, pos))

    def test_on_a_value_not_listed_reads_today(self):
        for name in TODAY:
            for pos in ("QB", "RB", "WR", "TE", "K", "DEF", None):
                want = OM.SHAPES_VALUES.get(name, {}).get(pos, TODAY[name])
                self.assertEqual(OM.shape(name, pos, on=True), want, (name, pos))
            self.assertEqual(OM.shape(name, "QB", on=True), TODAY[name])

    def test_off_fields_and_base_equal_the_pre_change_code(self):
        frozen = json.loads(FROZEN.read_text())
        got = json.loads(json.dumps(snapshot()))
        for tag in frozen:
            for g in frozen[tag]:
                want, have = frozen[tag][g], got[tag][g]
                self.assertEqual(sorted(have["fields"]), sorted(want["fields"]), (tag, g, "keys"))
                for k in want["fields"]:
                    self.assertEqual(have["fields"][k], want["fields"][k], (tag, g, k))
                self.assertEqual(have["base"], want["base"], (tag, g, "base"))

    def test_off_fields_ignore_the_table(self):
        with mock.patch.object(OM, "SHAPES_VALUES", {n: {p: 2 for p in ("QB", "RB", "WR", "TE")} for n in TODAY}):
            self.assertEqual(json.loads(json.dumps(snapshot())), json.loads(FROZEN.read_text()))


class EachConstant(unittest.TestCase):
    """On, one constant at a time: its fields move, on rows of its position only; other positions and other
    fields of the row are the off values."""

    @classmethod
    def setUpClass(cls):
        with mock.patch.object(OM, "DERIVED_SHAPES", False):
            cls.off = {t: _rows(t) for t in (False, True)}

    def _on(self, name, values, hs_on):
        with mock.patch.object(OM, "DERIVED_SHAPES", True), \
                mock.patch.object(OM, "SHAPES_VALUES", {name: values}):
            return _rows(hs_on)

    def test_each_wired_value_moves_its_field_only_at_its_position(self):
        self.assertTrue(OM.SHAPES_VALUES)
        for name, by in OM.SHAPES_VALUES.items():
            for pos, v in by.items():
                for hs_on in (False, True):
                    on, off = self._on(name, {pos: v}, hs_on), self.off[hs_on]
                    for g, p in POS_OF.items():
                        diff = {k for k in set(on[g]) | set(off[g]) if k != "_g" and on[g].get(k) != off[g].get(k)}
                        if p != pos:
                            self.assertFalse(diff, (name, pos, g, diff))
                        else:       # at its position only the fields it builds and fields read from them move
                            self.assertTrue(diff <= set(BUILDS[name]) | DOWNSTREAM.get(name, set()),
                                            (name, pos, g, diff))
                moved = [g for g, p in POS_OF.items() if p == pos and any(
                    _f(self._on(name, {pos: v}, t), g, k) != _f(self.off[t], g, k)
                    for t in (False, True) for k in BUILDS[name])]
                self.assertTrue(moved, f"{name} {pos} -> {v} moved none of {BUILDS[name]}")

    def test_on_equals_the_literal_changed(self):
        # on at a position equals today's constant set to that value for every row, read at that position's rows
        for name, by in OM.SHAPES_VALUES.items():
            for pos, v in by.items():
                on = self._on(name, {pos: v}, True)
                with mock.patch.object(OM, name, v):
                    lit = _rows(True)
                for g, p in POS_OF.items():
                    if p == pos:
                        self.assertEqual(_clean(on[g]), _clean(lit[g]), (name, pos, g))


class TheRegistry(unittest.TestCase):
    def test_every_value_is_a_passed_registered_primary(self):
        res = {}
        for line in REGISTRY.read_text().splitlines():
            d = json.loads(line)
            if d.get("kind") == "result" and d.get("primary") in (True, "True") and isinstance(d.get("result"), dict):
                res.update(d["result"].get("parts") or {})
        self.assertTrue(OM.SHAPES_VALUES)
        for name, by in OM.SHAPES_VALUES.items():
            self.assertIn(name, PART)
            for pos, v in by.items():
                got = res.get(PART[name], {}).get(pos)
                self.assertIsNotNone(got, (name, pos))
                self.assertEqual(got["state"], "passes", (name, pos))
                self.assertIn(got["verdict"], ("adopt", "adopt with guard"), (name, pos))
                self.assertEqual(got["verdict"] == "adopt with guard", (name, pos) in GUARDED, (name, pos, got["guard"]))
                self.assertEqual(got["path"], "sound", (name, pos))
                self.assertFalse(got["derived_edge"], (name, pos))
                self.assertEqual(float(got["derived"]), float(v), (name, pos))
                self.assertEqual(int(got["today"]), TODAY[name], (name, pos))

    def test_the_report_is_on_file(self):
        self.assertTrue("DERIVED_SHAPES" in (ROOT / "reports" / "derive_input_shapes.md").read_text())


if __name__ == "__main__":
    unittest.main()
