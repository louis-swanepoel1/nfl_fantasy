"""Spare auto-subs (reports/autosub_any.md; owner, 23 Dec 2026: "a small tab at the bottom of 'this week' ranking
auto subs"): behind derived_r6 "AUTOSUB_ANY", off. On, model.spare_auto_subs ranks the auto-subs rule 5 leaves
unused behind starters who are NOT in doubt. Synthetic rosters; standard library, no network."""
from __future__ import annotations

import os
import re
import sys
import unittest
from datetime import timedelta
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
sys.path.insert(0, os.path.dirname(__file__))

import derived_r6 as R6  # noqa: E402
import model  # noqa: E402
from test_auto_sub import LATE, MON, ON, SLOTS, SNF, SUN, THU, pl, plan  # noqa: E402


def on():
    return mock.patch.object(R6, "ON", frozenset({"AUTOSUB_ANY"}))


def roster(**over):
    """Nobody in doubt. Bench: an RB (9.6, late window), a WR (6.0, Monday), a TE (4.0)."""
    ps = {p["id"]: p for p in [
        pl("qb", "QB", 20, p_play=1.0), pl("rb1", "RB", 15, p_play=1.0), pl("wr1", "WR", 14, p_play=1.0),
        pl("wr2", "WR", 13, p_play=1.0), pl("te", "TE", 9, p_play=1.0), pl("rb2", "RB", 11, p_play=1.0),
        pl("wr3", "WR", 10.5, LATE, p_play=1.0), pl("k", "K", 8), pl("def", "DEF", 7),
        pl("bRB", "RB", 9.6, LATE, p_play=1.0), pl("bWR", "WR", 6.0, MON, p_play=1.0), pl("bTE", "TE", 4.0, p_play=1.0)]}
    for k, v in over.items():
        ps[k].update(v)
    return list(ps.values()), ["qb", "rb1", "wr1", "wr2", "te", "rb2", "wr3", "k", "def"]


def ranks(players, starters, settings=ON):
    _, entries, final = plan(players, starters, settings)
    return entries, model.spare_auto_subs(players, SLOTS, final, entries, settings)


def pairs(rows):
    return [(r["player_id"], r["sub"]["player_id"]) for r in rows]


class Off(unittest.TestCase):
    def test_off_by_default(self):
        self.assertFalse(R6.is_on("AUTOSUB_ANY"))
        self.assertEqual(ranks(*roster())[1], [])

    def test_the_plan_is_the_same_on_and_off(self):
        ps, st = roster(wr1={"injury": {"status": "Questionable"}, "p_play": 0.7})
        off = plan(ps, st)
        with on():
            self.assertEqual(plan(ps, st), off)


class On(unittest.TestCase):
    def test_ranked_by_the_subs_points_one_sub_a_starter(self):
        with on():
            entries, rows = ranks(*roster())
        self.assertEqual(entries, [])                       # nobody in doubt: rule 5 names nothing
        # the best bench player (bRB 9.6) stands behind a starter he fits; ties on gain go to the later kickoff (wr3)
        self.assertEqual(pairs(rows)[0], ("wr3", "bRB"))
        self.assertEqual(len({r["player_id"] for r in rows}), len(rows))
        self.assertEqual(len({r["sub"]["player_id"] for r in rows}), len(rows))
        self.assertEqual([r["rank"] for r in rows], list(range(1, len(rows) + 1)))
        self.assertEqual([r["use"] for r in rows], [True, True] + [False] * (len(rows) - 2))   # max_subs 2
        self.assertEqual({b for _, b in pairs(rows)}, {"bRB", "bWR", "bTE"})

    def test_a_starter_in_doubt_keeps_his_sub_and_his_allowance(self):
        ps, st = roster(wr1={"injury": {"status": "Questionable"}, "p_play": 0.7})
        with on():
            entries, rows = ranks(ps, st)
        auto = [e for e in entries if e["kind"] == "auto_sub"]
        self.assertEqual([(e["player_id"], e["sub"]["player_id"]) for e in auto], [("wr1", "bRB")])
        self.assertNotIn("wr1", [q for q, _ in pairs(rows)])
        self.assertNotIn("bRB", [b for _, b in pairs(rows)])
        self.assertEqual(sum(r["use"] for r in rows), 1)     # one of the two is left

    def test_no_spare_when_the_allowance_is_used(self):
        ps, st = roster(wr1={"injury": {"status": "Questionable"}, "p_play": 0.7},
                        rb1={"injury": {"status": "Questionable"}, "p_play": 0.7})
        with on():
            entries, rows = ranks(ps, st)
        self.assertEqual(sum(e["kind"] == "auto_sub" for e in entries), 2)
        self.assertFalse(any(r["use"] for r in rows))

    def test_guard_no_pair_with_an_early_game(self):
        ps, st = roster(bRB={"_ko": THU}, rb1={"_ko": THU})
        with on():
            _, rows = ranks(ps, st)
        self.assertNotIn("bRB", [b for _, b in pairs(rows)])   # a Thursday sub would lock before the final reports
        self.assertNotIn("rb1", [q for q, _ in pairs(rows)])
        self.assertTrue(model.early_game(THU))
        self.assertFalse(any(model.early_game(t) for t in (SUN, LATE, SNF, MON, SUN - timedelta(days=1))))

    def test_only_a_sound_sub_and_never_a_locked_or_unavailable_player(self):
        ps, st = roster(bRB={"injury": {"status": "Questionable"}, "p_play": 0.7}, bWR={"locked": True},
                        bTE={"injury": {"status": "Out"}, "p_play": 0.0})
        with on():
            _, rows = ranks(ps, st)
        self.assertEqual(rows, [])

    def test_sub_may_not_play_first_when_the_league_says_so(self):
        ps, st = roster(wr3={"_ko": MON}, bWR={"_ko": SUN})
        with on():
            _, free = ranks(ps, st)
            _, strict = ranks(ps, st, {**ON, "sub_start_time_eligibility": 1})
        self.assertTrue(any(r["sub"]["player_id"] == "bRB" and r["player_id"] == "wr3" for r in free))
        for r in strict:
            P = {p["id"]: p for p in ps}
            self.assertGreaterEqual(P[r["sub"]["player_id"]]["_ko"], P[r["player_id"]]["_ko"])

    def test_no_auto_subs_in_the_league_no_list(self):
        with on():
            self.assertEqual(ranks(*roster(), settings={"max_subs": 0})[1], [])

    def test_the_words_action_and_deadline_no_numbers(self):
        with on():
            _, rows = ranks(*roster())
        for r in rows:
            t = r["text"]
            self.assertRegex(t, r"^Auto-sub \S+ for \S+ by [A-Z][a-z]{2} \d\d:\d\d\.$")
            self.assertLessEqual(len(t), model.SAY_MAX)
            self.assertNotIn("slot", t.lower())
            bare = t.replace(r["name"], "").replace(r["sub"]["name"], "")
            self.assertFalse(re.search(r"\d", re.sub(r"\d\d:\d\d", "", bare)))    # the deadline is the only figure
            self.assertEqual(set(r), {"rank", "use", "player_id", "name", "pos", "sub", "deadline_utc", "deadline_sast", "text"})
            self.assertEqual(set(r["sub"]), {"player_id", "name", "pos"})          # no points, no chance on the row

    def test_same_answer_every_run(self):
        with on():
            a = ranks(*roster())[1]
            ps, st = roster()
            b = ranks(list(reversed(ps)), st)[1]
        self.assertEqual(pairs(a), pairs(b))


if __name__ == "__main__":
    unittest.main()
