"""Teammate out list (owner, 24 Dec 2026): board.waivers.mate_out, display only.

spikes.split_mate_out moves the rows a key teammate out alone surfaced out of Players to gamble on (no player in
both lists), spikes.mate_list orders them (WR/TE first, the largest role out, our number, name) and words each
"<teammate> out · beats our number N% of the time" with N from scripts/mate_out_rates.py for his group and the
games since the teammate went out (spikes.games_missed). Standard library only; passes with numpy hidden."""
from __future__ import annotations

import os
import re
import sys
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

sys.path[:0] = [os.path.join(os.path.dirname(__file__), "..", "scripts"), os.path.dirname(os.path.abspath(__file__))]

import display  # noqa: E402
import mate_out_rates as MR  # noqa: E402
import spikes  # noqa: E402

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def cand(pid, pos, mates, this_week, team="AAA", games=None, ko=None, trending=None, new_qb=None):
    return {"id": pid, "name": f"Player {pid}", "pos": pos, "team": team, "games": games or [],
            "mates_out": mates, "new_qb": new_qb, "trending": trending, "ros": 4.0, "this_week": this_week,
            "week": 16, "kickoff_utc": iso(ko or NOW + timedelta(days=1)), "weekly": {}, "is_target": False,
            "availability": None}


def mate(name, share, games_out=0, status="out"):
    return {"name": name, "share": share, "status": status, "games_out": games_out}


HOT = [{"played": True, "healthy": True, "snap": s, "share": t, "carry_share": None}
       for s, t in ((0.9, 0.30), (0.85, 0.28), (0.5, 0.10), (0.5, 0.10), (0.5, 0.1))]


def row(pid, pos, share, this_week, mate_name="Lead Guy", games_out=0, name=None, played=None):
    """A rank() row as mate_list reads it."""
    return {"player_id": pid, "name": name or f"Player {pid}", "pos": pos, "team": "AAA", "codes": ["mate_out"],
            "this_week": None if played else this_week, "this_week_played": played, "kickoff_utc": None,
            "key_mate_out": {"name": mate_name, "share": share, "status": "out", "games_out": games_out}}


class Split(unittest.TestCase):
    def test_mate_only_moves_and_another_sign_stays(self):
        wr1 = [mate("Wide One", 0.30)]
        cs = [cand("m1", "WR", wr1, 7.0),                                  # the teammate out alone
              cand("m2", "WR", wr1, 6.0, trending=5000),                   # plus trending only: still mate-only
              cand("s1", "WR", wr1, 5.0, games=HOT),                       # plus snap and usage: stays a gamble
              cand("q1", "WR", wr1, 4.0, new_qb="New Arm"),                # plus a new QB: stays
              cand("x1", "WR", [], 3.0, games=HOT)]                        # no teammate out at all
        rows = spikes.rank(cs, now=NOW)
        gamble, mates = spikes.split_mate_out(rows)
        g_ids, m_ids = [r["player_id"] for r in gamble], [r["player_id"] for r in mates]
        self.assertEqual(set(m_ids), {"m1", "m2"})
        self.assertIn("s1", g_ids)
        self.assertIn("q1", g_ids)
        self.assertIn("x1", g_ids)
        self.assertFalse(set(g_ids) & set(m_ids), "a player in both lists")
        self.assertEqual(sorted(g_ids + m_ids), sorted(r["player_id"] for r in rows), "a row lost or added")
        # Each list keeps rank()'s order: the gamble list is what it showed before minus the moved rows.
        self.assertEqual(g_ids, [r["player_id"] for r in rows if r["player_id"] not in m_ids])
        # The facts the old tests held on the gamble rows hold on the moved ones.
        for r in mates:
            self.assertEqual(r["key_mate_out"]["name"], "Wide One")
            self.assertIn("Wide One", r["why"])

    def test_doubt_only_and_small_role_untouched(self):
        q = {"name": "Lead Back", "share": 0.55, "status": "Questionable", "doubt": "questionable"}
        small = [mate("Small Role", 0.16)]                                  # over MATE_SHARE, under KEY_SHARE
        rows = spikes.rank([cand("d1", "RB", [q], 6.0), cand("sm", "WR", small, 5.0)], now=NOW)
        gamble, mates = spikes.split_mate_out(rows)
        self.assertEqual(mates, [])
        self.assertEqual({r["player_id"] for r in gamble}, {"d1", "sm"})

    def test_out_and_doubt_stays_a_gamble(self):
        both = [mate("Wide One", 0.30), {"name": "Wide Two", "share": 0.25, "status": "Questionable",
                                         "doubt": "questionable"}]
        rows = spikes.rank([cand("b1", "WR", both, 6.0)], now=NOW)
        gamble, mates = spikes.split_mate_out(rows)
        self.assertEqual([r["player_id"] for r in gamble], ["b1"])
        self.assertEqual(mates, [])


class Order(unittest.TestCase):
    def test_rec_first_then_share_then_number_then_name(self):
        rows = [row("r1", "RB", 0.60, 9.0), row("w1", "WR", 0.22, 9.0), row("t1", "TE", 0.30, 3.0),
                row("w2", "WR", 0.30, 6.0), row("w3", "WR", 0.30, 6.0, name="Aaron Able"),
                row("r2", "RB", 0.45, 12.0), row("w4", "WR", 0.30, None, played=True)]
        out = [r["player_id"] for r in spikes.mate_list(rows)]
        # Receivers first; 30% roles before the 22% one; at 30% our number (6.0 tie by name: "Aaron Able"),
        # then 3.0, then the kicked-off row with no number; the 60% back before the 45% one.
        self.assertEqual(out, ["w3", "w2", "t1", "w4", "w1", "r1", "r2"])


class Since(unittest.TestCase):
    def hist(self, team_weeks, played):
        """team_weeks: weeks the team played; played: {week: [(gsis, team)]} stat lines."""
        d = SimpleNamespace(team={("AAA", w): {"tgt": 30, "car": 25} for w in team_weeks}, by_team_week={})
        for w, lines in played.items():
            for g, t in lines:
                d.by_team_week.setdefault((t, w), []).append({"player_id": g})
        return d

    def test_counts(self):
        weeks = range(1, 16)
        everyone = {w: [("G1", "AAA")] for w in weeks}
        self.assertEqual(spikes.games_missed(self.hist(weeks, everyone), "AAA", 16, "G1"), 0)     # 1st game
        one = {w: v for w, v in everyone.items() if w != 15}
        self.assertEqual(spikes.games_missed(self.hist(weeks, one), "AAA", 16, "G1"), 1)          # 2nd game
        four = {w: v for w, v in everyone.items() if w < 12}
        self.assertEqual(spikes.games_missed(self.hist(weeks, four), "AAA", 16, "G1"), 4)         # 5th game
        # A bye is no team game: missed 14 and 12 around a week-13 bye is two in a row.
        bye = [w for w in weeks if w != 13]
        self.assertEqual(spikes.games_missed(self.hist(bye, {w: [("G1", "AAA")] for w in bye if w < 12}),
                                             "AAA", 16, "G1"), 3)
        # Gone for good: since he last played for this team, whatever he did for the next.
        traded = {w: [("G1", "AAA" if w < 14 else "BBB")] for w in weeks}
        self.assertEqual(spikes.games_missed(self.hist(weeks, traded), "AAA", 16, "G1"), 2)
        # Unknown: no team games, no stat lines, no id.
        self.assertIsNone(spikes.games_missed(self.hist([], {}), "AAA", 16, "G1"))
        self.assertIsNone(spikes.games_missed(SimpleNamespace(), "AAA", 16, "G1"))
        self.assertIsNone(spikes.games_missed(self.hist(weeks, everyone), "AAA", 16, None))

    def test_since_and_rate_bucket(self):
        for go, since, bk in ((0, 1, "1st"), (1, 2, "2nd+"), (4, 5, "2nd+"), (None, None, "all")):
            r = spikes.mate_list([row("w", "WR", 0.3, 6.0, games_out=go)])[0]
            self.assertEqual(r["since"], since)
            self.assertEqual(r["rate"], MR.BEAT_RATE["REC"][bk]["rate"])
            self.assertEqual(r["n"], MR.BEAT_RATE["REC"][bk]["n"])
        r = spikes.mate_list([row("r", "RB", 0.5, 6.0, games_out=0)])[0]
        self.assertEqual((r["rate"], r["n"]), (MR.BEAT_RATE["RB"]["1st"]["rate"], MR.BEAT_RATE["RB"]["1st"]["n"]))

    def test_mates_out_carries_games_out(self):
        """spikes.mates_out puts games_out on each teammate row and rank() carries it to key_mate_out."""
        weeks = range(1, 16)
        d = self.hist(weeks, {w: [("G1", "AAA"), ("G2", "AAA")] if w < 14 else [("G2", "AAA")] for w in weeks})
        for w in weeks:
            d.by_team_week[("AAA", w)] = [dict(r, targets=30 if r["player_id"] == "G1" else 10, carries=0)
                                          for r in d.by_team_week[("AAA", w)]]
        d.gsis_for = lambda sp: sp.get("gsis")
        sps = {"s1": {"full_name": "Lead Wideout", "position": "WR", "team": "AAA", "injury_status": "Out",
                      "gsis": "G1"},
               "s2": {"full_name": "Free Guy", "position": "WR", "team": "AAA", "injury_status": None, "gsis": "G2"}}
        ms = spikes.mates_out(d, sps, "AAA", "WR", 16, "s2", lambda t: t, {})
        self.assertEqual([(m["name"], m["games_out"]) for m in ms], [("Lead Wideout", 2)])
        rows = spikes.rank([cand("s2", "WR", ms, 6.0)], now=NOW)
        self.assertEqual(rows[0]["key_mate_out"]["games_out"], 2)
        self.assertEqual(spikes.mate_list(spikes.split_mate_out(rows)[1])[0]["since"], 3)


class Words(unittest.TestCase):
    def test_exact_lines(self):
        r1 = spikes.mate_list([row("a", "WR", 0.3, 6.0, mate_name="Davante Adams", games_out=0)])[0]
        self.assertEqual(r1["line"], f"Adams out · beats our number {round(MR.BEAT_RATE['REC']['1st']['rate'] * 100)}% of the time")
        self.assertEqual(r1["line"], "Adams out · beats our number 60% of the time")
        r2 = spikes.mate_list([row("b", "RB", 0.5, 6.0, mate_name="Travis Etienne Jr.", games_out=3)])[0]
        self.assertEqual(r2["line"], "Etienne out · beats our number 51% of the time")    # 2nd+ game: the RB cell's own rate
        old = MR.BEAT_RATE["REC"]["all"]
        try:
            MR.BEAT_RATE["REC"]["all"] = {"rate": None, "n": 12, "from": "none"}
            r3 = spikes.mate_list([row("c", "TE", 0.3, 6.0, mate_name="Lead Tight", games_out=None)])[0]
            self.assertEqual(r3["line"], "Tight out")
            self.assertIsNone(r3["rate"])
        finally:
            MR.BEAT_RATE["REC"]["all"] = old

    def test_words_caps_and_names(self):
        long = "Christopher Rodriguez-Washingt"
        self.assertEqual(len(long), 30)
        rows = [row("a", "WR", 0.3, 6.0, mate_name="Parker Washington", name="Malik Washington"),
                row("b", "WR", 0.25, 6.0, mate_name="Marvin Harrison Jr.", name="Some Guy"),
                row("c", "TE", 0.25, 6.0, mate_name=long, name=long + " II")]
        out = {r["player_id"]: r for r in spikes.mate_list(rows)}
        self.assertTrue(out["a"]["line"].startswith("Parker Washington out"))      # shared surname: in full
        self.assertTrue(out["b"]["line"].startswith("Harrison out"))
        for r in out.values():
            ln = r["line"]
            self.assertLessEqual(len(ln), 140)
            self.assertLessEqual(len([s for s in re.split(r"[.!?](?:\s|$)", ln) if s.strip()]), 2)
            for bad in ("start", "if he plays", "slot"):
                self.assertNotIn(bad, ln.lower())
            self.assertEqual(set(r), {"player_id", "name", "pos", "team", "this_week", "this_week_played",
                                      "kickoff_utc", "mate", "since", "rate", "n", "line", "likely"})
            self.assertEqual(set(r["mate"]), {"name", "share", "status"})

    def test_likely_flag(self):
        self.assertEqual(spikes.mate_likely(), {"REC": True, "RB": False})
        self.assertEqual(spikes.mate_likely(), MR.LIKELY)

    def test_likely_per_row_needs_its_own_cell(self):
        """A row may say "likely" only where its own cell clears z >= 2 too (a narrower claim than the group
        rule): WR/TE in the first missed game yes, WR/TE from the 2nd game on (54%, z +0.5) no, RB never."""
        for pos, go, want in (("WR", 0, True), ("TE", 0, True), ("WR", 1, False), ("TE", 3, False),
                              ("WR", None, True), ("RB", 0, False), ("RB", 2, False), ("RB", None, False)):
            r = spikes.mate_list([row("p", pos, 0.5, 6.0, games_out=go)])[0]
            self.assertIs(r["likely"], want, (pos, go))
        self.assertFalse(MR.likely("QB", 0))
        # Breaking the cell rule (2nd+ allowed) must fail this test.
        self.assertFalse(MR.LIKELY_CELL["REC"]["2nd+"])


class Clock(unittest.TestCase):
    def test_kicked_off_has_no_number_and_final_drops(self):
        wr1 = [mate("Wide One", 0.30)]
        live = spikes.rank([cand("k1", "WR", wr1, 7.0, ko=NOW - timedelta(hours=1))], now=NOW)
        m = spikes.mate_list(spikes.split_mate_out(live)[1])
        self.assertEqual(len(m), 1)
        self.assertIsNone(m[0]["this_week"])
        self.assertIs(m[0]["this_week_played"], True)
        final = spikes.rank([cand("f1", "WR", wr1, 7.0, ko=NOW - timedelta(days=2))], now=NOW)
        self.assertEqual(spikes.mate_list(spikes.split_mate_out(final)[1]), [])
        self.assertEqual(final, [])


class Publish(unittest.TestCase):
    def test_public_board_keeps_the_group(self):
        rows = spikes.mate_list([row("a", "WR", 0.3, 6.0, mate_name="Davante Adams"),
                                 row("b", "RB", 0.5, 4.0, mate_name="Lead Back", games_out=2)])
        for r in rows:
            r["team"] = "KC"
        b = {"waivers": {"mate_out": rows, "mate_out_likely": spikes.mate_likely()}}
        pub = display.public_board(b)
        self.assertEqual(pub["waivers"]["mate_out"], rows)
        self.assertEqual(pub["waivers"]["mate_out_likely"], {"REC": True, "RB": False})
        flat = repr(pub)
        for leak in ("factors", "coef", "own_pts", "matrix", "weight"):
            self.assertNotIn(leak, flat)


class OnTheBoard(unittest.TestCase):
    def test_waivers_carry_the_group_and_no_one_twice(self):
        import fixtures
        from model import build_board
        w = build_board(fixtures.inputs())["waivers"]
        self.assertIsInstance(w["mate_out"], list)
        self.assertFalse({r["player_id"] for r in w["mate_out"]} & {r["player_id"] for r in w["spikes"]})
        for r in w["spikes"]:
            only = set(r.get("codes") or ()) - {"trending"}
            self.assertFalse(r.get("key_mate_out") and only <= {"mate_out"}, r["player_id"])


if __name__ == "__main__":
    unittest.main()


class DoubtfulMateWord(unittest.TestCase):
    """A Doubtful teammate is expected out, not ruled out: the line names him doubtful, never "out"."""

    def test_doubtful_is_not_called_out(self):
        import spikes
        base = {"player_id": "1", "name": "Josh Backup", "pos": "RB", "team": "TB", "this_week": 7.4,
                "codes": ["mate_out"], "key_mate_out": {"name": "Bucky Starter", "share": 0.59, "status": "doubtful", "games_out": 1}}
        out = {**base, "player_id": "2", "name": "Wide Backup", "pos": "WR",
               "key_mate_out": {"name": "Wide Receiverman", "share": 0.25, "status": "out", "games_out": 0}}
        rows = {r["player_id"]: r for r in spikes.mate_list([base, out])}
        self.assertEqual(rows["1"]["line"], "Starter doubtful · beats our number 51% of the time")
        self.assertNotIn(" out", rows["1"]["line"])
        self.assertTrue(rows["2"]["line"].startswith("Receiverman out · beats our number"))

