"""Offline tests for the weekly wrap (scripts/wrap.py). No network.
    python -m unittest tests.test_wrap -v
"""
import json
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import matrix  # noqa: E402
import wrap  # noqa: E402


def box(**kw):
    base = {"targets": "6", "target_share": "0.2", "receiving_tds": "0", "rushing_tds": "0",
            "receiving_yards": "60", "carries": "0", "passing_tds": "0", "passing_yards": "0",
            "rushing_yards": "0", "passing_interceptions": "0"}
    base.update({k: str(v) for k, v in kw.items()})
    return base


class Lessons(unittest.TestCase):
    def row(self, **kw):
        r = {"pos": "WR", "played": True, "share": 0.20, "exp_targets": 6.0, "p_play": 1.0}
        r.update(kw)
        return r

    def test_close_call(self):
        self.assertEqual(wrap.lesson(self.row(), 10, 11.5, box(), None, None)["reason"], "close to projection")

    def test_inactive_reports_status_and_chance(self):
        les = wrap.lesson(self.row(played=False, status="Questionable", practice="Limited Participation in Practice",
                                   p_play=0.63), 12, 0, None, None, None)
        self.assertEqual(les["reason"], "inactive")
        self.assertIn("63%", les["text"])
        self.assertIn("questionable", les["text"])

    def test_touchdowns(self):
        les = wrap.lesson(self.row(), 10, 24, box(receiving_tds=2), None, None)
        self.assertEqual(les["reason"], "touchdowns")

    def test_role_change_up_and_down(self):
        up = wrap.lesson(self.row(share=0.18), 10, 25, box(target_share=0.34, targets=12), None, None)
        down = wrap.lesson(self.row(share=0.25), 12, 3, box(target_share=0.10, targets=3), None, None)
        self.assertEqual(up["reason"], "role change")
        self.assertIn("grew", up["watch"])
        self.assertIn("shrank", down["watch"])

    def test_game_script(self):
        les = wrap.lesson(self.row(), 10, 20, box(), {"attempts": "48"}, 34.0)
        self.assertEqual(les["reason"], "game script")
        self.assertIn("48", les["text"])

    def test_qb_lines(self):
        les = wrap.lesson(self.row(pos="QB"), 18, 35, box(passing_tds=4, passing_yards=320), None, None)
        self.assertEqual(les["reason"], "touchdowns")
        self.assertIn("320 passing yards", les["text"])

    def test_kicker_variance(self):
        self.assertEqual(wrap.lesson(self.row(pos="K"), 9, 2, None, None, None)["reason"], "variance")


class Review(unittest.TestCase):
    """Player review (owner, Nov 2026): expected vs actual by stat group, expected known before kickoff."""
    PRIOR = [{"targets": 8, "receptions": 6, "receiving_yards": 80, "receiving_tds": 1, "carries": 0, "rushing_yards": 0, "rushing_tds": 0},
             {"targets": 6, "receptions": 4, "receiving_yards": 40, "receiving_tds": 0, "carries": 1, "rushing_yards": 5, "rushing_tds": 0}]

    def test_receiver(self):
        row = {"exp_targets": 7.0, "snap4": 0.85, "om_td": 0.5}
        box = {"targets": 11, "receptions": 9, "receiving_yards": 150, "receiving_tds": 2, "carries": 0}
        rv = {x["k"]: x for x in wrap.review(row, box, self.PRIOR, 0.9, "WR", 12.0, 36.0)}
        self.assertEqual(rv["Targets"]["exp"], 7.0)
        self.assertEqual(rv["Targets"]["act"], 11)
        self.assertEqual(rv["Targets"]["gap"], "up")
        self.assertAlmostEqual(rv["Receptions"]["exp"], 7.0 * 10 / 14, places=1)   # expected targets x his catch rate so far
        self.assertAlmostEqual(rv["Catch rate"]["exp"], 10 / 14, places=3)
        self.assertAlmostEqual(rv["Yards per target"]["exp"], 120 / 14, places=1)
        self.assertEqual(rv["TDs"]["exp"], 0.5)
        self.assertEqual(rv["TDs"]["act"], 2)
        self.assertEqual(rv["Snaps"]["fmt"], "pct")
        self.assertIsNone(rv["Snaps"]["gap"])                    # 85% vs 90%: within 10 points
        self.assertEqual(rv["Points"]["gap"], "up")
        self.assertNotIn("Carries", rv)                          # a receiver without carries

    def test_back_gets_carries_and_yards_per_touch(self):
        prior = [{"targets": 3, "receptions": 2, "receiving_yards": 10, "carries": 17, "rushing_yards": 70,
                  "receiving_tds": 0, "rushing_tds": 1}]
        rv = {x["k"]: x for x in wrap.review({"exp_targets": 3.0, "om_xcar": 16.0}, {"targets": 2, "receptions": 2,
              "receiving_yards": 12, "carries": 8, "rushing_yards": 20, "rushing_tds": 0}, prior, None, "RB", 14.0, 5.2)}
        self.assertEqual((rv["Carries"]["exp"], rv["Carries"]["act"], rv["Carries"]["gap"]), (16.0, 8, "down"))
        self.assertAlmostEqual(rv["Yards per touch"]["exp"], 80 / 20, places=1)
        self.assertAlmostEqual(rv["Yards per touch"]["act"], 32 / 10, places=1)
        self.assertNotIn("Snaps", rv)

    def test_quarterback_and_kicker(self):
        rv = wrap.review({}, {"passing_yards": 310, "passing_tds": 3, "passing_interceptions": 0, "rushing_yards": 4},
                         [{"passing_yards": 220, "passing_tds": 1, "passing_interceptions": 1, "rushing_yards": 20}], None, "QB", 18.0, 27.0)
        self.assertEqual([x["k"] for x in rv], ["Pass yards", "Pass TDs", "INTs", "Rush yards", "Points"])
        self.assertEqual(rv[0]["gap"], "up")
        self.assertEqual(wrap.review({}, {"fgm": 2}, [], None, "K", 8.0, 9.0), [])
        self.assertEqual(wrap.review({}, None, [], None, "WR", 8.0, 0.0), [])    # inactive: no box score


class PreKickoff(unittest.TestCase):
    """The wrap's projection is the one known before kickoff (owner, 1 Dec 2026: Strange, hurt in
    Week 12's game and ruled out afterwards, was shown as 0 projected)."""
    KO = "2026-11-29T18:00:00Z"

    def entry(self, exp, healthy, pp, published="2026-11-29T16:47:27Z"):
        return {"exp_pts": exp, "healthy_pts": healthy, "p_play": pp, "kickoff_utc": self.KO, "published_at": published}

    def test_published_entry_beats_a_recomputation(self):
        # Questionable/active at kickoff, out afterwards: the published number stands, whatever the recomputation says.
        self.assertEqual(wrap.pregame_projection(2.2, 1.0, self.entry(10.0, 10.0, 1.0)), (10.0, 10.0, 1.0, "published"))
        self.assertEqual(wrap.pregame_projection(9.0, 0.0, self.entry(7.5, 9.0, 0.83)), (9.0, 7.5, 0.83, "published"))

    def test_out_before_kickoff_stays_zero(self):
        self.assertEqual(wrap.pregame_projection(8.0, 0.0, self.entry(0.0, 8.0, 0.0))[1:3], (0.0, 0.0))
        self.assertEqual(wrap.pregame_projection(8.0, 0.0, None), (8.0, 0.0, 0.0, "recomputed"))

    def test_no_usable_entry_is_the_point_in_time_recomputation(self):
        late = self.entry(0.0, 9.0, 0.0, published="2026-11-29T21:00:00Z")   # first seen after kickoff
        self.assertEqual(wrap.pregame_projection(9.0, 1.0, late), (9.0, 9.0, 1.0, "recomputed"))
        self.assertEqual(wrap.pregame_projection(None, None, None), (None, None, None, None))


class Scenarios(unittest.TestCase):
    def test_swaps_find_the_best_bench_option_per_starter(self):
        slots = ["WR", "FLEX"]
        pos = {"a": "WR", "b": "RB", "c": "WR", "d": "TE"}
        names = {k: k.upper() for k in pos}
        actual = {"a": 4, "b": 12, "c": 15, "d": 2}
        out = wrap.swaps(slots, ["a", "b"], ["c", "d"], actual, pos, names)
        self.assertEqual(out[0], {"start": "C", "instead_of": "A", "slot": "WR", "gain": 11.0})
        self.assertTrue(all(x["gain"] > 0 for x in out))

    def test_best_lineup_respects_slots(self):
        lu = wrap.best_lineup(["QB", "WR", "FLEX"], ["q", "w1", "w2", "r"], {"q": 20, "w1": 5, "w2": 9, "r": 8},
                              {"q": "QB", "w1": "WR", "w2": "WR", "r": "RB"})
        self.assertEqual(lu, ["q", "w2", "r"])

    def test_pct(self):
        self.assertEqual(wrap.pct(9.0, 10.0), 10.0)
        self.assertEqual(wrap.pct(11.0, 10.0), -10.0)


def records(n_weeks=9, games=14, per_game=6, seed=11, better=None, noisy=None, late_worse=None):
    """Synthetic walk-forward records for weeks 2..(n_weeks+1).

    The current choice for WR is "all". Each candidate's error is the current
    error shrunk or grown by a rule, so its real advantage is known."""
    rng = random.Random(seed)
    out = []
    done = 1 + n_weeks
    for w in range(2, done + 1):
        for g in range(games):
            shock = rng.gauss(0, 3)
            for i in range(per_game):
                actual = max(0.0, 12 + shock + rng.gauss(0, 5))
                err = shock * 0.5 + rng.gauss(0, 5)
                cur = actual + err
                pred = {d: cur + rng.gauss(0, 2) for d in matrix.DESIGNS}
                pred["all"] = cur
                alt = {"control": cur,
                       # 15% less error on every row: clearly better
                       "better": actual + err * 0.85,
                       # noise on every row: no real gain (if anything, worse)
                       "noisy": cur + rng.gauss(0, 2),
                       # better early, much worse in the last four weeks
                       "late_worse": actual + err * (0.6 if w <= done - 4 else 1.1),
                       # certain but trivial: 0.2% less error on every row
                       "tiny": actual + err * 0.998}
                out.append({"season": 2026, "week": w, "pos": "WR", "team": f"T{g}", "played": True,
                            "sleeper_id": f"{g}-{i}",
                            "actual": actual, "p_play": 1.0, "sleeper": 12.0, "base": cur, "pred": pred,
                            "alt": alt, "cluster": f"2026-{w}-g{g}"})
    return out, done


CONFIGS = [("control", "No change (control)", None), ("better", "Better", None),
           ("noisy", "Noisy", None), ("late_worse", "Late worse", None), ("tiny", "Tiny", None)]


class Experiments(unittest.TestCase):
    def run_compare(self, recs, done):
        return wrap.compare(recs, done, {"WR": "all"}, configs=CONFIGS)

    def test_control_is_exactly_zero_with_zero_se(self):
        recs, done = records()
        out, control = self.run_compare(recs, done)
        self.assertTrue(control["valid"])
        for s in control["stats"].values():
            self.assertEqual((s["gain_pct"], s["se_pct"], s["z"]), (0.0, 0.0, 0.0))
        self.assertNotIn("control", [x["id"] for x in out])

    def test_clear_gain_is_recommended_with_se_and_z(self):
        recs, done = records()
        out, _ = self.run_compare(recs, done)
        x = next(e for e in out if e["id"] == "better")
        self.assertTrue(x["recommend"])
        self.assertGreater(x["z"]["season so far"], 2)
        self.assertAlmostEqual(x["gain_pct"]["season so far"], 15.0, delta=0.5)
        self.assertGreater(x["se_pct"]["season so far"], 0)
        self.assertEqual(set(x["gain_pct"]), {"last 4 weeks", "season so far"})
        self.assertEqual(out[0]["id"], "better")  # sorted by z on the season so far

    def test_noise_is_not_recommended(self):
        recs, done = records()
        out, _ = self.run_compare(recs, done)
        x = next(e for e in out if e["id"] == "noisy")
        self.assertFalse(x["recommend"])
        self.assertLess(x["z"]["season so far"], 2)
        designs = [e for e in out if e["kind"] == "design"]
        self.assertTrue(designs and not any(e["recommend"] for e in designs))

    def test_worse_in_the_last_four_weeks_blocks_a_season_gain(self):
        recs, done = records()
        out, _ = self.run_compare(recs, done)
        x = next(e for e in out if e["id"] == "late_worse")
        self.assertGreater(x["z"]["season so far"], 2)
        self.assertLess(x["gain_pct"]["last 4 weeks"], 0)
        self.assertFalse(x["recommend"])

    def test_a_certain_but_trivial_gain_is_not_recommended(self):
        recs, done = records()
        out, _ = self.run_compare(recs, done)
        x = next(e for e in out if e["id"] == "tiny")
        self.assertTrue(x["significant"])
        self.assertLess(x["gain_pct"]["season so far"], wrap.MIN_GAIN_PCT)
        self.assertFalse(x["recommend"])

    def test_broken_control_blocks_every_recommendation(self):
        recs, done = records()
        for r in recs[::7]:
            r["alt"]["control"] += 0.5  # the "no change" run changed something: comparison broken
        out, control = self.run_compare(recs, done)
        self.assertFalse(control["valid"])
        self.assertFalse(any(x["recommend"] for x in out))

    def test_every_candidate_is_scored_on_identical_rows(self):
        recs, done = records()
        recs[0]["alt"]["noisy"] = None   # one candidate can't project him: nobody is scored on him
        recs[1]["played"] = False
        recs[2]["pred"]["split"] = None
        out, control = self.run_compare(recs, done)
        ns = {x["stats"]["season so far"]["n"] for x in out} | {control["stats"]["season so far"]["n"]}
        self.assertEqual(ns, {len(recs) - 3})

    def test_season_scorecard_grades_the_boards_value_including_inactives(self):
        recs, done = records(n_weeks=4)
        recs[0].update(played=False, actual=None, p_play=0.4)
        card = wrap.season_scorecard(recs, {"WR": "all"})
        self.assertEqual(card["weeks_graded"], 4)
        self.assertEqual(card["n"], len(recs))
        self.assertIn("WR", card["positions"])
        self.assertIn("brier", card["positions"]["WR"])
        self.assertIsInstance(card["warnings"], list)

    def test_unmatched_players_are_not_graded_as_zero(self):
        recs, done = records(n_weeks=4)
        recs[0].update(played=False, actual=None, sleeper_id=None)  # no Sleeper id: outcome unknown
        recs[1].update(played=False, actual=None)                    # matched, didn't play: a real 0
        card = wrap.season_scorecard(recs, {"WR": "all"})
        self.assertEqual(card["n"], len(recs) - 1)


class Fixture(unittest.TestCase):
    def test_saved_week10_wrap_has_the_page_contract(self):
        w = json.loads((ROOT / "tests" / "data" / "wrap_week10.json").read_text())
        for key in ("week", "lineup", "players", "scenarios", "accuracy", "biggest_misses",
                    "error_by_reason_pct", "experiments", "ideas"):
            self.assertIn(key, w)
        for p in w["players"]:
            self.assertIn("text", p["lesson"])
        for e in w["experiments"]:
            self.assertEqual(set(e["gain_pct"]), {"last 4 weeks", "season so far"})
            self.assertEqual(set(e["se_pct"]), {"last 4 weeks", "season so far"})
            self.assertEqual(set(e["z"]), {"last 4 weeks", "season so far"})
        self.assertTrue(w["control"]["valid"])
        for s in w["control"]["stats"].values():
            self.assertEqual((s["gain_pct"], s["z"]), (0.0, 0.0))
        card = w["scorecard"]
        for key in ("weeks_graded", "overall", "positions", "warnings"):
            self.assertIn(key, card)
        for wn in card["warnings"]:
            self.assertTrue(wn["message"] and wn["revisit"])


if __name__ == "__main__":
    unittest.main()
