"""Week timing audit, jobs J4 (spikes, D7) and J6 (coming weeks, D9). Offline, synthetic.
The J7 test (grade_ledger on the shared clock) sits in tests/test_ledger.py."""
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import coming as C  # noqa: E402
import gameclock as GC  # noqa: E402
import spikes as S  # noqa: E402


def at(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


KO = at("2026-12-06T18:00:00Z")           # Sunday 1 pm ET
L = GC.GAME_LENGTH
ISO = "2026-12-06T18:00:00Z"


def g(snap, share=0.1, carry=0.0):
    return {"played": True, "healthy": True, "snap": snap, "share": share, "carry_share": carry}


def cand(**kw):
    c = {"id": "1", "name": "Free Agent", "pos": "WR", "team": "TEN", "ros": 6.0, "this_week": 2.5,
         "games": [g(0.55, 0.12), g(0.52, 0.11), g(0.50, 0.12), g(0.51, 0.10)],
         "mates_out": [], "new_qb": None, "trending": None,
         "week": 13, "kickoff_utc": ISO, "weekly": {13: 2.5, 14: 7.4, 15: 8.1}}
    c.update(kw)
    return c


MATE = [{"name": "Star WR", "share": 0.30, "status": "out"}]


class SpikesClock(unittest.TestCase):
    """D7: no "This week" value for a free agent whose game has kicked off."""

    def row(self, now, **kw):
        rows = S.rank([cand(**{"mates_out": MATE, **kw})], now=now)
        return rows[0] if rows else None

    def test_before_kickoff_this_week_stands(self):
        r = self.row(KO - timedelta(seconds=1))
        self.assertEqual((r["this_week"], r["this_week_played"], r["value_from_week"], r["value_from"]),
                         (2.5, False, 13, 2.5))
        self.assertEqual(r["kickoff_utc"], ISO)
        self.assertEqual(r["codes"], ["mate_out"])

    def test_under_way_has_no_this_week_and_counts_from_next(self):
        for now in (KO, KO + L - timedelta(seconds=1)):
            r = self.row(now)
            self.assertEqual((r["this_week"], r["this_week_played"], r["value_from_week"], r["value_from"]),
                             (None, True, 14, 7.4))
            self.assertIn("mate_out", r["codes"])       # under way: the reason is still told, the tile is gone

    def test_final_drops_a_row_whose_only_reason_is_this_week(self):
        self.assertIsNone(self.row(KO + L))
        self.assertIsNone(self.row(KO + L, new_qb="Rookie QB", mates_out=[]))

    def test_final_keeps_a_row_with_a_lasting_reason_without_the_this_week_ones(self):
        snap = [g(0.80, 0.12), g(0.52, 0.11), g(0.50, 0.12), g(0.51, 0.10)]
        r = self.row(KO + L, games=snap)
        self.assertEqual(r["codes"], ["snap"])
        self.assertFalse(any("Star WR" in x for x in r["reasons"]))
        self.assertIsNone(r["key_mate_out"])
        self.assertEqual((r["this_week"], r["value_from_week"], r["value_from"]), (None, 14, 7.4))

    def test_json_week_keys_and_no_later_week(self):
        r = self.row(KO, weekly={"13": 2.5, "14": 7.4})
        self.assertEqual((r["value_from_week"], r["value_from"]), (14, 7.4))
        r = self.row(KO, weekly={13: 2.5})
        self.assertEqual((r["value_from_week"], r["value_from"], r["this_week"]), (None, None, None))
        r = self.row(KO, weekly={13: 2.5, 14: None, 15: 8.1})        # a bye is skipped
        self.assertEqual((r["value_from_week"], r["value_from"]), (15, 8.1))

    def test_bye_and_unknown_clock(self):
        r = self.row(KO + L, kickoff_utc=None)                      # on bye: nothing has played
        self.assertEqual((r["this_week_played"], r["this_week"]), (False, 2.5))
        r = self.row(None)                                         # no clock given: unknown, unchanged
        self.assertEqual((r["this_week_played"], r["this_week"]), (None, 2.5))

    def test_candidate_carries_the_clock_inputs(self):
        prof = {"pos": "WR", "team": "TEN", "role": {"games": [g(0.5)]}}
        c = S.candidate("1", "Free Agent", prof, {"value": 6.0, "weekly": {"13": 2.5, 14: 7.4}}, {"exp_pts": 2.5},
                        None, [], None, False, {"kickoff_utc": ISO}, week=13)
        self.assertEqual((c["week"], c["kickoff_utc"], c["weekly"]), (13, ISO, {13: 2.5, 14: 7.4}))
        c = S.candidate("1", "F", prof, None, None, None, [], None, False, {"kickoff_utc": "x"}, week=13, kickoff=KO)
        self.assertEqual(c["kickoff_utc"], ISO)


def pl(pid, pos, slot, ko):
    return {"id": pid, "name": pid.upper(), "pos": pos, "team": "T" + pid, "slot": slot, "injury": {},
            "kickoff_utc": ko, "p_play": 1.0}


def cboard(generated, clock=None, qb_ko="2026-12-08T01:15:00Z", te_ko="2026-12-06T18:00:00Z", bench=True):
    weeks = list(range(13, 18))
    players = [pl("qb1", "QB", "QB", qb_ko), pl("te1", "TE", "TE", te_ko)]
    if bench:
        players.append(pl("wr9", "WR", "BN", "2026-12-06T21:25:00Z"))
    rows = [{"player_id": p["id"], "name": p["name"], "pos": p["pos"], "team": p["team"], "starter": p["slot"] != "BN",
             "cells": [{"week": w, "opp": "GB", "bye": False} for w in weeks]} for p in players]
    b = {"week": 13, "generated_at": generated, "players": players,
         "lineup": [{"slot": "QB", "player_id": "qb1"}, {"slot": "TE", "player_id": "te1"}],
         "byes": {"weeks": weeks, "rows": rows}}
    if clock:
        b["clock"] = clock
    return b


class ComingStart(unittest.TestCase):
    """D9: Coming weeks starts at the next week once Week 13's lineup is locked or the week is over."""

    def weeks(self, b, **kw):
        """As a build writes it: each player locked once his game has kicked off at the build's clock, and
        board.score from those rows (the played note reads board.score: team_score, coming.score_note)."""
        import team_score
        built = kw.get("at") or C._ts((b.get("clock") or {}).get("built")) or C._ts(b.get("generated_at"))
        for p in b["players"]:
            ko = C._ts(p.get("kickoff_utc"))
            p["locked"] = bool(built and ko and GC.kicked_off(ko, built))
        b["score"] = team_score.board_score(b)
        c = C.coming_block(b, **kw)
        return c, [x["week"] for x in c["weeks"]]

    def test_before_any_kickoff_week_13_counts(self):
        c, ws = self.weeks(cboard("2026-12-06T17:00:00Z"))
        self.assertEqual((ws[0], c["from_week"], c["skipped"]), (13, 13, None))
        self.assertNotIn("partial", c["weeks"][0])
        self.assertIn("no spare at TE", c["weeks"][0]["text"])

    def test_some_starters_still_to_play_keeps_the_week_and_says_so(self):
        c, ws = self.weeks(cboard("2026-12-06T20:00:00Z"))          # the TE has played, the QB is Monday
        self.assertEqual((ws[0], c["skipped"]), (13, None))
        w = c["weeks"][0]
        self.assertTrue(w["partial"])
        self.assertEqual(w["note"], "1 of your 2 starters have played; Week 13 still counts for the 1 to come")

    def test_every_starter_kicked_off_starts_at_week_14(self):
        c, ws = self.weeks(cboard("2026-12-08T01:15:00Z"))          # the last starter just kicked off
        self.assertEqual((ws, c["from_week"]), ([14, 15, 16, 17], 14))
        self.assertEqual(c["skipped"]["week"], 13)
        self.assertIn("lineup is locked", c["skipped"]["why"])
        self.assertEqual(len(c["playoffs"][0]["opps"]), 3)           # the Weeks 15-17 opponents are untouched
        self.assertNotIn("Week 13", c["summary"])

    def test_clock_and_explicit_now(self):
        b = cboard("2026-12-06T17:00:00Z", clock={"built": "2026-12-08T01:15:00Z", "kickoffs": {}})
        self.assertEqual(self.weeks(b)[1][0], 14)                    # board.clock.built wins over generated_at
        b = cboard("2026-12-06T17:00:00Z")
        self.assertEqual(self.weeks(b, at=at("2026-12-08T01:15:00Z"))[1][0], 14)      # and an explicit now over both
        self.assertEqual(self.weeks(b, at=KO - timedelta(hours=1))[1][0], 13)

    def test_week_over_by_the_clock_skips_even_without_starter_kickoffs(self):
        clock = {"built": "2026-12-08T06:00:00Z", "kickoffs": {"AAA": "2026-12-06T18:00:00Z", "BBB": "2026-12-08T01:15:00Z"}}
        b = cboard("2026-12-08T06:00:00Z", clock=clock, qb_ko=None, te_ko=None)    # both starters on bye
        c, ws = self.weeks(b)
        self.assertEqual((ws[0], c["skipped"]["why"]), (14, "Week 13 is over"))
        clock["kickoffs"]["BBB"] = "2026-12-08T03:00:00Z"            # the last game is only 3 h in
        self.assertEqual(self.weeks(cboard("2026-12-08T06:00:00Z", clock=clock, qb_ko=None, te_ko=None))[1][0], 13)

    def test_an_open_spot_keeps_the_week_while_a_game_is_to_come(self):
        """Review M2: every starter with a game has kicked off, but a third spot is empty (or its
        starter is on bye) and a game of the week is still to come: not locked."""
        clock = {"built": "2026-12-08T01:20:00Z",
                 "kickoffs": {"AAA": "2026-12-06T18:00:00Z", "BBB": "2026-12-08T01:15:00Z", "CCC": "2026-12-09T01:15:00Z"}}
        b = cboard("2026-12-08T01:20:00Z", clock=clock)
        b["lineup"].append({"slot": "WR", "player_id": None})          # an empty starting spot
        c, ws = self.weeks(b)
        self.assertEqual((ws[0], c["skipped"]), (13, None))
        self.assertEqual(c["weeks"][0]["note"],
                         "Every starter with a game has played; a player from a later game can still fill an empty spot")
        b["players"].append(pl("wr2", "WR", "WR", None))                # a starter on bye in it: same
        b["lineup"][-1]["player_id"] = "wr2"
        self.assertEqual(self.weeks(b)[1][0], 13)
        clock["kickoffs"]["CCC"] = "2026-12-08T01:15:00Z"               # no game left to come: locked
        c, ws = self.weeks(b)
        self.assertEqual(ws[0], 14)
        self.assertIn("lineup is locked", c["skipped"]["why"])

    def test_a_week_with_no_clock_is_unchanged(self):
        b = cboard(None)
        self.assertEqual(self.weeks(b)[1][0], 13)


if __name__ == "__main__":
    unittest.main()
