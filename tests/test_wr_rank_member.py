"""WR's rank member in the Blend (reports/wr_rank_member_build.md): the weekly expert rank at the export's learned
weight, behind own_model's freshness gate (the one rule). Standard library for the scorer, the gate, the live rows
and the training driver's checks; the training job's own checks need numpy and skip without it.

The rules pinned here:
  - a row with a fresh weekly scrape (own_model.rank_fresh) serves (1 - w) x (L2 + M1)/2 + w x rank member + shift,
    w read from the export;
  - a row whose scrape is stale or missing serves exactly the number an export without the member serves;
  - next week's and neutral games never read a rank;
  - the gate is own_model's (no second copy): it moves with own_model.RANK_FRESH_DAYS, and without it a stale row
    changes (the deliberately broken rule);
  - an export fitted before the member (no rank member) is served as before and its rows are never given ranks.
"""
from __future__ import annotations

import copy
import gzip
import json
import math
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "scripts", ROOT / "scripts" / "dev", ROOT / "scripts" / "dev" / "bakeoff",
           ROOT / "scripts" / "dev" / "bakeoff" / "ranks", ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import blend_live as BL  # noqa: E402
import blend_model as BM  # noqa: E402
import ecr_hist as H  # noqa: E402
import fixtures  # noqa: E402
import own_model as OM  # noqa: E402
import train_weekly as TW  # noqa: E402
from test_blend_live import (FORBIDDEN, GAMEDAY, NOW, POS_OF, S, W, Base, row, rows_for, values,  # noqa: E402
                             wr_export, write_exports)
from test_blend_model import te_export  # noqa: E402

try:
    import numpy as np
    import train_blend as TB
except Exception:  # noqa: BLE001  (no numpy / training libraries: the deploy gate)
    np = TB = None

WEIGHT = 0.2
WRS = [s for s in POS_OF if POS_OF[s] == "WR"]


def wr_ranked_export(w=WEIGHT, **kw):
    """Today's WR export (test_blend_live.wr_export: L2, M1, the champion, (L2 + M1)/2 - 0.1) plus the rank member
    and this week's ranked recipe, as train_blend.recipes writes them."""
    exp = wr_export()
    exp["members"]["R3m"] = te_export()["members"]["R3m"]
    plain = exp["recipes"]["later"]
    ranked = {"kind": "weighted", "members": ["L2", "M1", "R3m"], "weights": [(1 - w) / 2, (1 - w) / 2, w],
              "rank_weight": {"a": 0.3, "b": -0.1, "from_season": 2025, "w": w, "form": "season"},
              "shift": 0.3, "series": "R3"}
    exp["recipes"] = {"this_week": {"ranked": ranked, "unranked": dict(plain)}, "later": dict(plain)}
    exp.update(kw)
    return exp


def ecr_wr(days_before=2, poison=False):
    """Weekly WR (and TE, RB) ranks for the fixture players, scraped `days_before` the game's date."""
    d = (datetime.fromisoformat(GAMEDAY) - timedelta(days=days_before)).date().isoformat()
    by = {}
    for pos in ("RB", "WR", "TE"):
        ids = [s for s in POS_OF if POS_OF[s] == pos]
        by[pos] = {f"f{s}": float(len(ids) - i if poison else i + 1) for i, s in enumerate(ids)}
    return H.ECR({"wk": {d: by}, "ros": {}, "pre": {}}, {f"f{s}": s for s in POS_OF}, key_space="sleeper")


def wr_rows(kind="this"):
    return [row(s, kind) for s in WRS]


def load(exp):
    return BM.load(exp, build=None)


class Scorer(unittest.TestCase):
    ROW = {"pid": "p1", "a": 1.0, "b": 0.0, "c": 4.0}
    RANKED = dict(ROW, ecr_wk_l=math.log(3.0), ecr_wk_na=0.0)

    def test_a_ranked_row_serves_the_member_at_the_exports_weight(self):
        o = load(wr_ranked_export()).score_row(self.RANKED)
        m = o["members"]
        self.assertIsNotNone(m["R3m"])
        self.assertEqual(o["recipe"], "ranked")
        want = (1 - WEIGHT) * (m["L2"] + m["M1"]) / 2 + WEIGHT * m["R3m"] + 0.3
        self.assertAlmostEqual(o["median"], want, places=12)
        self.assertNotAlmostEqual(o["median"], (m["L2"] + m["M1"]) / 2 - 0.1, places=3)

    def test_the_weight_is_the_exports(self):
        a = load(wr_ranked_export(0.2)).score_row(self.RANKED)
        b = load(wr_ranked_export(0.4)).score_row(self.RANKED)
        m = a["members"]
        self.assertAlmostEqual(b["unshifted"] - a["unshifted"], 0.2 * (m["R3m"] - (m["L2"] + m["M1"]) / 2), places=12)
        zero = load(wr_ranked_export(0.0)).score_row(self.RANKED)
        self.assertAlmostEqual(zero["unshifted"], (m["L2"] + m["M1"]) / 2, places=12)

    def test_a_row_without_a_rank_is_exactly_the_export_without_the_member(self):
        today = load(wr_export())
        new = load(wr_ranked_export())
        for r in (self.ROW, dict(self.ROW, ecr_wk_l=None, ecr_wk_na=None), dict(self.ROW, a=None), dict(self.ROW, a=7.5)):
            a, b = today.score_row(r), new.score_row(r)
            self.assertEqual(b["recipe"], "unranked")
            for k in ("median", "mean", "unshifted", "median_raw"):
                self.assertEqual(a[k], b[k], k)                       # to the last bit, not almost

    def test_later_weeks_never_read_the_rank(self):
        today = load(wr_export())
        new = load(wr_ranked_export())
        a, b = today.score_row(self.ROW, recipe="later"), new.score_row(self.RANKED, recipe="later")
        self.assertEqual(a["median"], b["median"])
        self.assertEqual(a["mean"], b["mean"])

    def test_the_callers_rule_can_close_a_ranked_row(self):
        new = load(wr_ranked_export())
        o = new.score([dict(self.RANKED)], ranked_rule=lambda r: False)["p1"]
        self.assertEqual(o["recipe"], "unranked")
        self.assertEqual(o["median"], load(wr_export()).score_row(self.ROW)["median"])

    def test_one_weight_a_member(self):
        exp = wr_ranked_export()
        exp["recipes"]["this_week"]["ranked"]["weights"] = [0.5, 0.5]
        with self.assertRaises(BM.ExportMismatch):
            load(exp).score_row(self.RANKED)

    def test_wr_reads_the_weekly_rank_only(self):
        self.assertEqual(BM.RANK_COLS["WR"], ["ecr_wk_l", "ecr_wk_na"])      # no ROS, preseason or backfield share
        self.assertEqual(BM.RANK_COLS["TE"], ["ecr_wk_l", "ecr_wk_na"])
        self.assertEqual(BM.RANK_COLS["RB"], ["ecr_wk_l", "ecr_wk_na", "om_rb_esh"])


class LevelShift(unittest.TestCase):
    """The median shift by level (blend_model.LEVEL_SHIFT_POS, on at WR; reports/research_mcconkey_gap.md)."""
    ROW = Scorer.ROW
    TABLE = [[2.0, -0.4], [6.0, 0.0], [12.0, 0.8]]

    def test_the_switch_is_off(self):
        # Off on the owner's word, 22 Dec 2026, after its full check (reports/level_shift_full_check.md).
        self.assertEqual(BM.LEVEL_SHIFT_POS, ())

    def test_table_bands_medians_and_the_rows_bar(self):
        nums = [1.0] * 5 + [5.0] * 5 + [8.0] * 2 + [11.0] * 5
        scored = [0.0, 0.5, 1.0, 1.5, 9.0] + [5.0, 5.5, 6.0, 6.5, 30.0] + [8.0, 8.0] + [11.0, 12.0, 13.0, 14.0, 40.0]
        t = BM.level_shift_table(nums, scored, band_min=5)
        self.assertEqual(t, [[1.0, 0.0], [5.0, 1.0], [11.0, 2.0]])        # medians, not means; the 2-row band left out
        self.assertEqual(BM.level_shift_table(nums, scored, band_min=6), [])          # no band qualifies
        self.assertEqual(BM.level_shift_table(nums[:5], scored[:5], band_min=5), [])  # one band is no table
        self.assertEqual(BM.level_shift_table([None, 1.0], [1.0, None], band_min=1), [])

    def test_a_table_that_would_reverse_the_order_is_refused(self):
        nums = [5.0] * 5 + [8.0] * 5
        ok = BM.level_shift_table(nums, [5.0] * 5 + [7.0] * 5, band_min=5)             # slope -1/3: kept
        self.assertEqual(ok, [[5.0, 0.0], [8.0, -1.0]])
        self.assertEqual(BM.level_shift_table(nums, [5.0] * 5 + [6.0] * 5, band_min=5), [])   # slope -2/3: refused
        for a, b in zip(ok, ok[1:]):                                       # the shifted number never falls
            self.assertGreater(b[0] + b[1], a[0] + a[1])

    def test_interpolation_flat_ends_and_the_fallback(self):
        t = self.TABLE
        self.assertEqual(BM.level_shift(t, 0.0, 9.0), -0.4)
        self.assertEqual(BM.level_shift(t, 2.0, 9.0), -0.4)
        self.assertAlmostEqual(BM.level_shift(t, 4.0, 9.0), -0.2, places=12)
        self.assertAlmostEqual(BM.level_shift(t, 9.0, 9.0), 0.4, places=12)
        self.assertEqual(BM.level_shift(t, 30.0, 9.0), 0.8)
        self.assertEqual(BM.level_shift([], 5.0, 9.0), 9.0)
        self.assertEqual(BM.level_shift(t, None, 9.0), 9.0)

    def export(self):
        exp = wr_ranked_export()
        for spec in (exp["recipes"]["this_week"]["ranked"], exp["recipes"]["this_week"]["unranked"],
                     exp["recipes"]["later"]):
            spec["shift_table"] = [list(p) for p in self.TABLE]
        return exp

    def test_off_a_table_on_the_export_changes_nothing(self):
        for r in (self.ROW, Scorer.RANKED):
            for recipe in ("this_week", "later"):
                with mock.patch.object(BM, "LEVEL_SHIFT_POS", ()):
                    a = load(wr_ranked_export()).score_row(r, recipe=recipe)
                    b = load(self.export()).score_row(r, recipe=recipe)
                for k in ("median", "mean", "unshifted", "median_raw"):
                    self.assertEqual(a[k], b[k], (recipe, k))             # to the last bit

    def test_on_this_week_reads_the_table_and_later_weeks_the_constant(self):
        plain, tabled = load(wr_ranked_export()), load(self.export())
        with mock.patch.object(BM, "LEVEL_SHIFT_POS", ("WR",)):
            for r in (self.ROW, Scorer.RANKED):
                o = tabled.score_row(r)
                want = max(o["unshifted"] + BM.level_shift(self.TABLE, o["unshifted"], None), 0.0)
                self.assertAlmostEqual(o["median"], want, places=12)
                self.assertNotAlmostEqual(o["median"], plain.score_row(r)["median"], places=3)
                self.assertEqual(o["mean"], plain.score_row(r)["mean"])    # the mean rule is untouched
                self.assertEqual(tabled.score_row(r, recipe="later")["median"],
                                 plain.score_row(r, recipe="later")["median"])
            self.assertEqual(plain.score_row(self.ROW)["median"],          # on, but no table: the constant
                             load(wr_ranked_export()).score_row(self.ROW)["median"])
            self.assertEqual(BM.spec_shift({"shift": -0.1, "shift_table": self.TABLE}, 4.0, "TE"), -0.1)
            self.assertEqual(BM.spec_shift({"shift": -0.1, "shift_table": []}, 4.0, "WR"), -0.1)
            self.assertEqual(BM.spec_shift({"shift": -0.1}, 4.0, "WR"), -0.1)


class Gate(unittest.TestCase):
    """blend_model.add_ranks with own_model.rank_fresh: the one freshness rule."""

    def ranked(self, days, pos="WR", fresh=OM.rank_fresh, **kw):
        ids = [s for s in POS_OF if POS_OF[s] == pos]
        rows = [row(s) for s in ids]
        BM.add_ranks(rows, ecr_wr(days), pos, key=lambda r: r["sleeper_id"], fresh=fresh, **kw)
        return rows

    def test_the_age_field_is_own_models(self):
        self.assertEqual(BM.SCRAPE_AGE, OM.ECR_AGE)
        self.assertIn("WR", OM.RANK_GATED_POS)

    def test_wr_open_up_to_three_days_closed_after(self):
        for d in (1, 2, 3):
            self.assertTrue(all(r["ecr_wk_l"] is not None for r in self.ranked(d)), d)
        for d in (4, 5, 7, 10):
            rows = self.ranked(d)
            self.assertTrue(all(r["ecr_wk_l"] is None and r["ecr_wk_na"] is None for r in rows), d)
        self.assertTrue(all(r["ecr_wk_l"] is None for r in self.ranked(0)))      # a game-day scrape is never read

    def test_rb_gated_te_not(self):
        self.assertTrue(all(r["ecr_wk_l"] is None for r in self.ranked(5, "RB")))
        self.assertTrue(all(r["ecr_wk_l"] is not None for r in self.ranked(3, "RB")))
        self.assertTrue(all(r["ecr_wk_l"] is not None for r in self.ranked(7, "TE")))

    def test_the_gate_moves_with_own_models_constant(self):
        """No second copy: change own_model's days and the Blend's gate follows."""
        with mock.patch.object(OM, "RANK_FRESH_DAYS", 5):
            self.assertTrue(all(r["ecr_wk_l"] is not None for r in self.ranked(5)))
            self.assertTrue(all(r["ecr_wk_l"] is None for r in self.ranked(6)))
        with mock.patch.object(OM, "RANK_FRESH_DAYS", 1):
            self.assertTrue(all(r["ecr_wk_l"] is None for r in self.ranked(2)))

    def test_without_the_rule_a_stale_scrape_is_read(self):
        """What the gate prevents: with no rule passed, a week-old scrape feeds the member."""
        self.assertTrue(all(r["ecr_wk_l"] is not None for r in self.ranked(7, fresh=None)))

    def test_training_rows_carry_the_same_age(self):
        import feats as F
        src = H.ECR({"wk": {"2026-10-09": {"WR": {"f1": 3.0}}}, "ros": {}, "pre": {}}, {"f1": "g1"})
        r = F.row_features(src, "g1", "WR", 2026, "2026-10-11")
        self.assertEqual(r[F.AGE], 2.0)
        self.assertTrue(OM.rank_fresh({"pos": "WR", OM.ECR_AGE: r[F.AGE]}))
        r = F.row_features(src, "g1", "WR", 2026, "2026-10-15")
        self.assertEqual(r[F.AGE], 6.0)
        self.assertFalse(OM.rank_fresh({"pos": "WR", OM.ECR_AGE: r[F.AGE]}))
        self.assertIsNone(F.row_features(src, "g1", "WR", 2026, "2026-10-09")[F.AGE])     # nothing dated before it
        self.assertNotIn(F.AGE, [c for g in F.GROUPS.values() for c in g])                # never a model column


class Live(unittest.TestCase):
    """blend_live.healthy: what the board's WR number is made from."""

    def healthy(self, exp, ranks, kind="this"):
        return BL.healthy(load(exp), wr_rows(kind), kind, ecr=ranks, now=NOW)

    def keep(self, o):
        return {p: {k: v[k] for k in BL.KEEP} for p, v in o.items()}

    def test_fresh_scrape_serves_the_ranked_recipe(self):
        o = self.healthy(wr_ranked_export(), ecr_wr(2))
        self.assertEqual({v["recipe"] for v in o.values()}, {"R3+s"})
        today = self.healthy(wr_export(), ecr_wr(2))
        self.assertTrue(any(abs(o[p]["median"] - today[p]["median"]) > 0.05 for p in o))

    def test_stale_or_missing_scrape_serves_exactly_todays_number(self):
        today = self.keep(self.healthy(wr_export(), None))
        self.assertEqual({v["recipe"] for v in today.values()}, {"E4+s"})
        for ranks in (ecr_wr(4), ecr_wr(7), ecr_wr(7, poison=True), None,
                      H.ECR({"wk": {}, "ros": {}, "pre": {}}, {}, key_space="sleeper")):
            self.assertEqual(self.keep(self.healthy(wr_ranked_export(), ranks)), today)

    def test_poisoned_ranks_move_only_fresh_rows(self):
        a, b = self.healthy(wr_ranked_export(), ecr_wr(2)), self.healthy(wr_ranked_export(), ecr_wr(2, poison=True))
        if len(WRS) > 1:
            self.assertNotEqual(self.keep(a), self.keep(b))
        a, b = self.healthy(wr_ranked_export(), ecr_wr(5)), self.healthy(wr_ranked_export(), ecr_wr(5, poison=True))
        self.assertEqual(self.keep(a), self.keep(b))

    def test_broken_gate_changes_a_stale_row(self):
        """The deliberately broken rule: with the freshness rule switched off, a stale scrape reaches the number.
        (If this ever stops differing, the stale-row test above proves nothing.)"""
        today = self.keep(self.healthy(wr_export(), None))
        with mock.patch.object(OM, "rank_fresh", lambda r: True):
            broken = self.keep(self.healthy(wr_ranked_export(), ecr_wr(7)))
        self.assertNotEqual(broken, today)
        self.assertEqual({v["recipe"] for v in broken.values()}, {"R3+s"})

    def test_live_rows_pass_own_models_rule(self):
        seen = []

        def spy(rows, ecr, pos, **kw):
            seen.append(kw.get("fresh"))
            return rows
        with mock.patch.object(BM, "add_ranks", spy):
            BL.ranked_rows(load(wr_ranked_export()), wr_rows(), "this", ecr_wr(2), NOW)
        self.assertEqual(seen, [OM.rank_fresh])

    def test_next_week_and_neutral_never_read_ranks(self):
        for kind in ("next", "neutral"):
            with mock.patch.object(BM, "add_ranks", side_effect=AssertionError("ranks read")):
                o = self.healthy(wr_ranked_export(), ecr_wr(2), kind)
                t = self.healthy(wr_export(), None, kind)
            self.assertEqual(self.keep(o), self.keep(t))
            self.assertEqual({v["recipe"] for v in o.values()}, {"E4+s"})

    def test_an_export_without_the_member_is_never_given_ranks(self):
        """The export in the repository until the training job refits it: served as before."""
        self.assertFalse(BL.rank_member(load(wr_export())))
        self.assertTrue(BL.rank_member(load(wr_ranked_export())))
        with mock.patch.object(BM, "add_ranks", side_effect=AssertionError("ranks read")):
            rows = BL.ranked_rows(load(wr_export()), wr_rows(), "this", ecr_wr(2), NOW)
        self.assertTrue(all("ecr_wk_l" not in r for r in rows))


class Board(Base):
    """Through blend_live.apply: the values the board reads."""

    def setUp(self):
        super().setUp()
        BM.save(dict(wr_ranked_export(), week=W, season=S), BM.model_path("WR", self.root))

    def wr(self, out):
        return {s: out[s] for s in WRS}

    def test_fresh_ranks_reach_the_wr_values_and_nothing_else_leaks(self):
        out_mv, _, out_nv, warn, _ = self.run_apply(ranks=ecr_wr(2))
        self.assertEqual(warn, [])
        self.assertEqual({e["recipe"] for e in self.wr(out_mv).values()}, {"R3+s"})
        self.assertEqual({e["recipe"] for e in self.wr(out_nv).values()}, {"E4+s"})
        text = json.dumps([out_mv, out_nv])
        for f in FORBIDDEN:
            self.assertNotIn(f, text)

    def test_stale_ranks_give_the_values_of_the_export_without_the_member(self):
        a_mv, _, a_nv, _, _ = self.run_apply(ranks=ecr_wr(6))
        write_exports(self.root, which=("WR",))                      # today's export, no member
        b_mv, _, b_nv, _, _ = self.run_apply(ranks=ecr_wr(6))
        self.assertEqual(self.wr(a_mv), self.wr(b_mv))
        self.assertEqual(self.wr(a_nv), self.wr(b_nv))
        c_mv = self.run_apply(ranks=ecr_wr(2))[0]                    # and with no member, fresh ranks change nothing
        self.assertEqual(self.wr(c_mv), self.wr(b_mv))

    def test_wr_alone_on_still_reads_its_ranks(self):
        """The rank history is loaded for every position whose export has the member, not only when RB or TE is on
        (review, 8 Dec 2026: with RB and TE off or refused, WR's member was silently off)."""
        only = {"RB": False, "WR": True, "TE": False}
        out = self.run_apply(switch=only, ranks=ecr_wr(2))[0]
        self.assertEqual({e["recipe"] for e in self.wr(out).values()}, {"R3+s"})
        both = self.run_apply(ranks=ecr_wr(2))[0]
        self.assertEqual(self.wr(out), self.wr(both))

    def test_no_position_with_a_member_loads_no_ranks(self):
        write_exports(self.root, which=("WR",))                      # today's export, no member

        def boom():
            raise AssertionError("ranks loaded for an export without the member")
        out = BL.apply(None, S, W, NOW, set(), values(), {}, values(h=8.0), live=True, cache_dir=self.cache,
                       switch={"RB": False, "WR": True, "TE": False}, rows_fn=rows_for, ecr_fn=boom,
                       positions=dict(POS_OF))
        self.assertEqual({e["recipe"] for e in self.wr(out[0]).values()}, {"E4+s"})
        self.assertEqual(out[3], [])

    def test_unreadable_ranks_name_the_positions_that_read_them(self):
        def broken():
            raise OSError("no file")
        out = BL.apply(None, S, W, NOW, set(), values(), {}, values(h=8.0), live=True, cache_dir=self.cache,
                       switch={"RB": False, "WR": True, "TE": False}, rows_fn=rows_for, ecr_fn=broken,
                       positions=dict(POS_OF))
        self.assertEqual({e["recipe"] for e in self.wr(out[0]).values()}, {"E4+s"})
        self.assertTrue(any(w.startswith("WR numbers this week use the new model without the experts'")
                            for w in out[3]), out[3])

    def test_a_fast_build_serves_the_full_builds_wr_number(self):
        """Fast and full builds agree: the same gate and weight, fresh scrape or stale."""
        for days, recipe in ((2, "R3+s"), (6, "E4+s")):
            full = self.run_apply(ranks=ecr_wr(days))[0]             # the full build writes the copy
            rows = rows_for()
            fast, _, _, warn, summ = self.run_apply(fast=True, now=NOW + timedelta(hours=5), ranks=ecr_wr(days),
                                                    fast_fn=lambda: {"this": rows["this"], "neutral": rows["neutral"]})
            self.assertEqual(warn, [])
            self.assertTrue(summ["fast_rows"])
            self.assertEqual({e["recipe"] for e in self.wr(fast).values()}, {recipe})
            self.assertEqual(self.wr(fast), self.wr(full))


def _wf(d, pos, series):
    st = {"format": 1, "pos": pos, "series": {}, "weeks": {f"2026|{w}": ({"series": list(series)} if series is not None else {})
                                                           for w in (11, 12)}}
    Path(d).mkdir(parents=True, exist_ok=True)
    (Path(d) / f"{pos}.json.gz").write_bytes(gzip.compress(json.dumps(st).encode(), mtime=0))


class Driver(unittest.TestCase):
    """train_weekly's standard-library checks (the preflight and the verify step)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_file_from_before_the_member_is_refused_with_the_fix(self):
        _wf(self.d, "WR", ["E4", "L2", "M1", "champ"])
        with self.assertRaises(SystemExit) as e:
            TW.check_wf_ranks("WR", self.d)
        self.assertIn("backfill.py", str(e.exception))
        self.assertIn("2026|11", str(e.exception))
        _wf(self.d, "WR", ["E4", "L2", "M1", "R3", "R3m", "champ"])
        TW.check_wf_ranks("WR", self.d)
        _wf(self.d, "WR", None)                                      # weeks that list no series (frozen units)
        TW.check_wf_ranks("WR", self.d)
        TW.check_wf_ranks("TE", self.d)                              # no file: nothing to check here

    def test_one_week_without_the_series_is_named(self):
        _wf(self.d, "WR", ["E4", "L2", "M1", "R3", "R3m", "champ"])
        f = self.d / "WR.json.gz"
        st = json.loads(gzip.decompress(f.read_bytes()))
        st["weeks"]["2026|13"] = {"series": ["E4", "L2", "M1", "champ"]}       # extended by older code
        f.write_bytes(gzip.compress(json.dumps(st).encode(), mtime=0))
        self.assertIn("2026|13", BM.wf_rank_problem(st, "WR"))
        self.assertNotIn("2026|12", BM.wf_rank_problem(st, "WR"))

    def test_the_preflight_runs_the_check(self):
        import inspect
        self.assertIn("check_wf_ranks(p, wf_dir)", inspect.getsource(TW.ready))
        self.assertIn("check_export_ranks(", inspect.getsource(TW.step))

    def test_a_new_export_must_carry_the_member(self):
        TW.check_export_ranks("WR", wr_ranked_export())
        TW.check_export_ranks("TE", te_export())
        for bad in (wr_export(), dict(wr_ranked_export(), recipes=wr_export()["recipes"])):
            with self.assertRaises(SystemExit) as e:
                TW.check_export_ranks("WR", bad)
            self.assertIn("rank member", str(e.exception))
        saved = BM.save(wr_ranked_export(), self.d / "blend_WR")     # the manifest on disk lists member files
        TW.check_export_ranks("WR", json.loads((Path(saved) / "export.json").read_text()))


def _inputs(season, week, y, e4, r3m, age, r3=None):
    """A train_blend.Inputs over hand-made arrays (its own rank and gate methods; no matrix file)."""
    import feats as F
    n = len(y)
    season, week = np.asarray(season), np.asarray(week)
    graded = np.ones(n, bool)
    M = SimpleNamespace(n=n, season=season, week=week, y=np.asarray(y, float), graded=graded, pos="WR",
                        pid=np.array([f"p{i}" for i in range(n)]),
                        before=lambda s, w: graded & ((season < s) | ((season == s) & (week < w))),
                        test=lambda s, w: graded & (season == s) & (week == w))
    I = TB.Inputs.__new__(TB.Inputs)
    I.pos, I.M, I._store = "WR", M, None
    l = np.where(np.isnan(age), np.nan, 1.0)
    I._ranks = (np.column_stack([l, np.zeros(n), age]), ["ecr_wk_l", "ecr_wk_na", F.AGE])
    I._wf = {"E4": np.asarray(e4, float), "R3m": np.asarray(r3m, float),
             "R3": np.asarray(e4 if r3 is None else r3, float)}
    return I


@unittest.skipIf(TB is None, "numpy / training libraries not installed")
class Training(unittest.TestCase):
    def data(self, late_noise=6.0, n_week=60, seed=7):
        """2023-26, weeks 2-9: the blend is truth + noise 2; the rank member truth + noise 2 before 2025 and
        + `late_noise` from 2025 on (the experts' WR ranks got worse)."""
        rng = np.random.default_rng(seed)
        season = np.repeat([2023, 2024, 2025, 2026], 8 * n_week)
        week = np.tile(np.repeat(np.arange(2, 10), n_week), 4)
        truth = rng.gamma(2.0, 4.0, len(season))
        y = truth + rng.normal(0, 3.0, len(season))
        e4 = truth + rng.normal(0, 2.0, len(season))
        r3m = truth + rng.normal(0, 1.0, len(season)) * np.where(season >= 2025, late_noise, 2.0)
        return season, week, y, e4, r3m

    def test_level_tables_are_written_only_on_the_switch(self):
        season, week, y, e4, r3m = self.data()
        y = y + np.where(e4 >= 10.0, 1.5, 0.0)                    # starters run 1.5 over the number
        I = _inputs(season, week, y, e4, r3m, np.full(len(y), 2.0), r3=e4 + 1.0)
        with mock.patch.object(TB, "TARGETS", [2023, 2024, 2025, 2026]), \
                mock.patch.object(BM, "LEVEL_SHIFT_POS", ()):
            off = TB.recipes(I, 2026, 9)
            self.assertNotIn("shift_table", off["this_week"]["ranked"])
            self.assertNotIn("shift_table", off["this_week"]["unranked"])
            with mock.patch.object(BM, "LEVEL_SHIFT_POS", ("WR",)):
                on = TB.recipes(I, 2026, 9)
                t = TB.shift_table(I, "E4", 2026, 9)
                self.assertEqual(TB.shift_table(I, "E4", 2023, 3), [])         # under SHIFT_MIN rows
        self.assertEqual(on["later"], off["later"])                # later weeks: the constant, no table
        self.assertEqual(on["this_week"]["unranked"]["shift_table"], t)
        self.assertEqual({k: v for k, v in on["this_week"]["unranked"].items() if k != "shift_table"},
                         off["this_week"]["unranked"])
        self.assertTrue(on["this_week"]["ranked"]["shift_table"])
        self.assertGreater(len(t), 2)
        k = (season * 100 + week < 202609)                         # point-in-time: only earlier rows
        flat = BM.level_shift_table(e4[k].tolist(), (y - np.where(e4 >= 10.0, 1.5, 0.0))[k].tolist())
        self.assertAlmostEqual(t[-1][1] - flat[-1][1], 1.5, places=9)      # the top band's shift carries the 1.5
        self.assertEqual(t[0], flat[0])                                    # ... and the bottom band's none of it
        self.assertEqual(t, BM.level_shift_table(e4[k].tolist(), y[k].tolist()))

    def test_the_gate_in_training_is_own_models(self):
        age = np.array([1.0, 2.0, 3.0, 4.0, 9.0, np.nan])
        I = _inputs([2025] * 6, [2] * 6, [1.0] * 6, [1.0] * 6, [1.0] * 6, age)
        self.assertEqual(I.ranked().tolist(), [True] * 5 + [False])
        self.assertEqual(I.fresh().tolist(), [True, True, True, False, False, False])
        self.assertEqual(I.served_rank().tolist(), I.fresh().tolist())
        with mock.patch.object(OM, "RANK_FRESH_DAYS", 4):
            self.assertEqual(I.fresh().tolist(), [True, True, True, True, False, False])
        I.pos = "TE"                                              # no gate in TE's training
        self.assertEqual(I.served_rank().tolist(), I.ranked().tolist())

    def test_the_weight_falls_from_the_break_season(self):
        season, week, y, e4, r3m = self.data()
        I = _inputs(season, week, y, e4, r3m, np.full(len(y), 2.0))
        with mock.patch.object(TB, "TARGETS", [2023, 2024, 2025, 2026]):
            early = TB.rank_weight(I, 2024, 9)
            late = TB.rank_weight(I, 2026, 9)
        self.assertEqual(early["b"], 0.0)                         # no 2025 row graded yet
        self.assertGreater(early["w"], 0.3)                       # as good as the blend: near half
        self.assertEqual(early["w"], early["a"])
        self.assertLess(late["b"], 0.0)
        self.assertAlmostEqual(late["w"], max(late["a"] + late["b"], 0.0), places=9)
        self.assertLess(late["w"], late["a"])
        self.assertLess(late["w"], early["w"])
        self.assertEqual(late["from_season"], TB.RANK_WEIGHT["WR"]["from_season"])

    def test_weight_bounds_few_rows_and_closed_rows(self):
        season, week, y, e4, r3m = self.data()
        age = np.full(len(y), 2.0)
        cfg = TB.RANK_WEIGHT["WR"]
        with mock.patch.object(TB, "TARGETS", [2023, 2024, 2025, 2026]):
            I = _inputs(season, week, y, e4, y, age)              # a perfect member: capped at the maximum
            self.assertEqual(TB.rank_weight(I, 2024, 9)["w"], cfg["max"])
            I = _inputs(season, week, y, e4, r3m, age)
            self.assertEqual(TB.rank_weight(I, 2023, 3)["w"], 0.0)       # under SHIFT_MIN graded rows: no member yet
            junk = np.where(season >= 2025, 60.0 - y, e4 + 3.0 * (r3m - e4))   # a weak member, useless from 2025
            wt = TB.rank_weight(_inputs(season, week, y, e4, junk, age), 2026, 9)
            self.assertLess(wt["a"] + wt["b"], 0.0)
            self.assertEqual(wt["w"], 0.0)                               # floored: never a negative weight
            I = _inputs(season, week, y, e4, y, np.full(len(y), 6.0))    # a perfect member nobody may serve
            self.assertEqual(TB.rank_weight(I, 2026, 9)["w"], 0.0)
            with mock.patch.dict(cfg, {"form": "fixed"}):                # the documented fallback (b)
                I = _inputs(season, week, y, e4, r3m, age)
                self.assertEqual(TB.rank_weight(I, 2026, 9)["w"], cfg["fixed"])
                self.assertEqual(TB.rank_weight(I, 2023, 9)["w"], cfg["fixed"])

    def test_recipes_ranked_at_the_weight_unranked_as_before(self):
        season, week, y, e4, r3m = self.data()
        I = _inputs(season, week, y, e4, r3m, np.full(len(y), 2.0), r3=e4 + 1.0)
        with mock.patch.object(TB, "TARGETS", [2023, 2024, 2025, 2026]), \
                mock.patch.object(BM, "LEVEL_SHIFT_POS", ()):   # the switch-off recipe (on: tested above)
            rec = TB.recipes(I, 2026, 9)
            wt = TB.rank_weight(I, 2026, 9)
            c4, cr = TB.shift_const(I, "E4", 2026, 9)[0], TB.shift_const(I, "R3", 2026, 9)[0]
        tw = rec["this_week"]
        self.assertAlmostEqual(c4 - cr, 1.0, places=9)
        self.assertEqual(tw["unranked"]["shift"], c4)            # each recipe its own series' shift
        self.assertEqual(tw["ranked"]["shift"], cr)
        self.assertEqual(tw["unranked"], {"kind": "mean", "members": ["L2", "M1"], "shift": tw["unranked"]["shift"],
                                          "shift_rows": tw["unranked"]["shift_rows"], "series": "E4"})
        self.assertEqual(rec["later"], tw["unranked"])
        r = tw["ranked"]
        self.assertEqual((r["kind"], r["members"], r["series"]), ("weighted", ["L2", "M1", "R3m"], "R3"))
        self.assertAlmostEqual(sum(r["weights"]), 1.0, places=12)
        self.assertEqual(r["weights"][2], wt["w"])
        self.assertEqual(r["rank_weight"], wt)
        self.assertEqual(TB.members_of("WR", 2026), ["champ", "L2", "M1", "R3m"])
        self.assertIsNone(BM.export_rank_problem("WR", {"members": {"R3m": {}}, "recipes": rec}))

    def test_coverage_needs_the_series_and_names_the_backfill(self):
        season, week, y, e4, r3m = self.data(n_week=5)
        age = np.where(np.arange(len(y)) % 5 == 0, 6.0, 2.0)              # every fifth row stale
        r3m = np.where(age > 3, np.nan, r3m)                              # as the file holds it: fresh rows only
        I = _inputs(season, week, y, e4, r3m, age)
        with mock.patch.object(TB, "TARGETS", [2023, 2024, 2025, 2026]):
            self.assertEqual(TB.coverage(I, 2026, 9), {})                 # a stale row needs no R3m
            I._wf["R3"] = np.full(len(y), np.nan)
            I._wf["R3m"] = np.full(len(y), np.nan)
            gaps = TB.coverage(I, 2026, 9)
            self.assertEqual(set(gaps), {"R3m", "R3"})
            with self.assertRaises(TB.WalkForwardGap) as e:
                TB.check_coverage(I, 2026, 9)
        self.assertIn(TB.RANK_BACKFILL, str(e.exception))
        self.assertTrue((ROOT / TB.RANK_BACKFILL).exists())

    def test_history_rows_carry_no_rank_when_the_gate_is_closed(self):
        import feats as F
        age = np.array([2.0, 5.0, np.nan])
        I = _inputs([2026] * 3, [5] * 3, [1.0] * 3, [1.0] * 3, [1.0] * 3, age)
        I.M.cols, I.M.X, I.M.legacy, I.M.L = ["a"], np.ones((3, 1)), [], np.zeros((3, 0))
        I.M.team = np.array(["KC"] * 3)
        I.M.flags, I.M.flag_names = np.full((3, 1), np.nan), ["rain_mm"]   # a v18 matrix keeps the rain flag beside it
        I._ranks = (np.column_stack([[0.5, 0.7, np.nan], [0.0, 0.0, np.nan], age]), ["ecr_wk_l", "ecr_wk_na", F.AGE])
        rows = TB.hist_rows(I, [0, 1, 2])
        self.assertEqual([r["ecr_wk_l"] for r in rows], [0.5, None, None])
        self.assertEqual([r["ecr_wk_na"] for r in rows], [0.0, None, None])
        self.assertEqual(TB.col_values(I, "ecr_wk_l")[0], 0.5)
        self.assertTrue(np.isnan(TB.col_values(I, "ecr_wk_l")[1]))

    def test_extend_writes_the_rank_free_number_where_the_gate_is_closed(self):
        written = []
        st = {"inputs": BM.input_tag("WR"), "series": {}, "weeks": {}}
        M = SimpleNamespace(test=lambda s, w: np.array([True, True]))
        I = SimpleNamespace(pos="WR", M=M, store=lambda: st, wf_file=lambda: Path("/x/WR.json.gz"))
        exp = wr_ranked_export()
        rows = [dict(Scorer.RANKED, pid="p1"), dict(Scorer.ROW, pid="p2")]
        with mock.patch.object(TB, "fit", lambda *a, **k: (exp, 0.0)), \
                mock.patch.object(TB, "hist_rows", lambda I, idx: copy.deepcopy(rows)), \
                mock.patch.object(TB, "_write_store", lambda I, s: written.append(s)):
            TB.extend("WR", 2026, 9, I=I)
        ser = written[0]["series"]
        self.assertEqual(set(ser["R3m"]), {"2026|9|p1"})                  # no member number without a fresh rank
        self.assertEqual(ser["R3"]["2026|9|p2"], ser["E4"]["2026|9|p2"])  # ... and R3 is the E4 number there
        m = load(exp).score_row(rows[0])["members"]
        self.assertAlmostEqual(ser["R3"]["2026|9|p1"], (1 - WEIGHT) * (m["L2"] + m["M1"]) / 2 + WEIGHT * m["R3m"], places=12)
        self.assertEqual(written[0]["weeks"]["2026|9"]["rank_weight"]["w"], WEIGHT)
        self.assertIsNone(BM.wf_rank_problem(written[0], "WR"))


if __name__ == "__main__":
    unittest.main()
