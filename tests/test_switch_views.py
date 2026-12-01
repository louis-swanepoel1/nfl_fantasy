"""Round B, Future lineups / Coming weeks / wrap / ledger grader / spikes: the views now read the
shared lineup (scripts/lineup.py) and status (scripts/status.py) modules.

Two kinds of test. The "changes" tests fail on the old behaviour (a player who is not on the active
roster counted at full value; a flex slot that was always worded "RB/WR/TE"; a missing league lineup
silently replaced by this league's). The "same as before" tests hold the old fills as reference
implementations and compare on many random inputs, floats bit for bit. Offline, no numpy."""
import random
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import bid_value as BV  # noqa: E402
import coming as C  # noqa: E402
import future as F  # noqa: E402
import grade_ledger as G  # noqa: E402
import spikes  # noqa: E402
import wrap as W  # noqa: E402

ELIG_OLD = {"QB": {"QB"}, "RB": {"RB"}, "WR": {"WR"}, "TE": {"TE"}, "K": {"K"}, "DEF": {"DEF"},
            "FLEX": {"RB", "WR", "TE"}, "WRRB_FLEX": {"RB", "WR"}, "REC_FLEX": {"WR", "TE"},
            "SUPER_FLEX": {"QB", "RB", "WR", "TE"}}
SLOT_SETS = [
    ["QB", "RB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF"],
    ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF"],
    ["QB", "RB", "WR", "TE", "SUPER_FLEX", "FLEX", "K", "DEF"],
]
POSITIONS = ["QB", "RB", "RB", "WR", "WR", "WR", "TE", "TE", "K", "DEF"]


def old_greedy(slots, ids, pos, value):
    """The fill every copy used: most restrictive slot first, the best eligible player left."""
    order = sorted(range(len(slots)), key=lambda i: len(ELIG_OLD.get(slots[i], ())))
    used, picks = set(), {}
    for i in order:
        el = ELIG_OLD.get(slots[i], set())
        c = sorted([p for p in ids if pos.get(p) in el and p not in used], key=lambda p: -value.get(p, 0))
        if c:
            picks[i] = c[0]
            used.add(c[0])
    return [picks.get(i) for i in range(len(slots))]


def old_feasible(players, slots):
    match = {}

    def place(pid, p, seen):
        for i, s in enumerate(slots):
            if i in seen or p not in ELIG_OLD.get(s, {s}):
                continue
            seen.add(i)
            if i not in match or place(match[i], pos_of[match[i]], seen):
                match[i] = pid
                return True
        return False
    pos_of = dict(players)
    return all(place(pid, p, set()) for pid, p in players)


def rnd_pool(rng, n=14):
    ids = [f"p{i}" for i in range(n)]
    pos = {i: rng.choice(POSITIONS) for i in ids}
    value = {i: round(rng.uniform(0, 25), 1) for i in ids}
    return ids, pos, value


# ---------------------------------------------------------------------------
# Changes: statuses
# ---------------------------------------------------------------------------
class FutureStatuses(unittest.TestCase):
    """S23: a player not on the active roster, on the COVID list or who did not report is out for
    every coming week, with words. (Out and Doubtful are priced by another job: unchanged here.)"""

    def player(self, status, slot="BN"):
        return {"id": "x", "name": "X", "pos": "WR", "slot": slot, "injury": {"status": status} if status else {},
                "ros": {"weekly": {"13": 12.0, "14": 12.0}, "byes": []}}

    def test_na_dnr_cov_count_zero_with_words(self):
        for st, words in (("NA", "not on the active roster"), ("DNR", "did not report"), ("COV", "COVID list")):
            pts, why = F.week_projection(self.player(st), 14, {})
            self.assertEqual((pts, why), (0.0, words), st)

    def test_the_old_words_stay(self):
        for st, words in (("IR", "IR"), ("PUP", "PUP"), ("NFI", "NFI"), ("Sus", "suspended"), ("Suspended", "suspended")):
            self.assertEqual(F.week_projection(self.player(st), 14, {}), (0.0, words), st)
        self.assertEqual(F.week_projection(self.player("Questionable", slot="IR"), 14, {}), (0.0, "IR"))

    def test_out_and_doubtful_are_not_changed_here(self):
        for st in ("Out", "Doubtful", "Questionable", None):
            self.assertEqual(F.week_projection(self.player(st), 14, {}), (12.0, None), st)

    def test_block_leaves_him_out_of_every_lineup(self):
        from tests import test_future as TF
        b = TF.board()
        next(p for p in b["players"] if p["id"] == "fx1")["injury"] = {"status": "NA"}
        for w in F.future_block(b)["weeks"]:
            self.assertNotIn("fx1", [l["id"] for l in w["lineup"]], w["week"])


class ComingStatuses(unittest.TestCase):
    """S24: the same three statuses count as unavailable in Coming weeks, in the page's words."""

    def board(self, status, slot="BN"):
        weeks = [13, 14, 15]
        cells = [{"week": w, "bye": False, "opp": "KC"} for w in weeks]
        rows = [{"player_id": "q", "name": "Q", "pos": "QB", "starter": True, "cells": cells},
                {"player_id": "r", "name": "R", "pos": "RB", "starter": True, "cells": cells}]
        players = [{"id": "q", "pos": "QB", "slot": "QB", "injury": {}},
                   {"id": "r", "pos": "RB", "slot": slot, "injury": {"status": status} if status else {}}]
        return {"week": 13, "players": players, "lineup": [{"slot": "QB"}, {"slot": "RB"}],
                "byes": {"weeks": weeks, "rows": rows}}

    def test_na_dnr_cov_are_missing_every_week(self):
        for st, words in (("NA", "not on the active roster"), ("DNR", "did not report"), ("COV", "COVID list")):
            out = C.coming_block(self.board(st))
            for w in out["weeks"]:
                self.assertEqual([m["why"] for m in w["missing"]], [words], (st, w["week"]))
                self.assertTrue(w["short"])

    def test_out_is_this_week_only_and_reads_as_before(self):
        out = C.coming_block(self.board("Out"))
        self.assertEqual([m["why"] for m in out["weeks"][0]["missing"]], ["out"])
        self.assertEqual(out["weeks"][1]["missing"], [])
        out = C.coming_block(self.board("Doubtful"))
        self.assertEqual([m["why"] for m in out["weeks"][0]["missing"]], ["doubtful"])

    def test_long_term_words_as_before(self):
        for st, words in (("IR", "IR"), ("PUP", "PUP"), ("NFI", "NFI"), ("Sus", "suspended")):
            out = C.coming_block(self.board(st))
            self.assertEqual([m["why"] for m in out["weeks"][2]["missing"]], [words], st)
        out = C.coming_block(self.board("Questionable", slot="IR"))
        self.assertEqual([m["why"] for m in out["weeks"][2]["missing"]], ["IR"])


class SpikesStatuses(unittest.TestCase):
    """S25: a teammate who is NFI, not on the roster or on the COVID list is out; the words follow."""

    class D:
        team = {("LV", w): {"tgt": 30.0, "car": 25.0} for w in range(1, 12)}
        by_team_week = {("LV", w): [{"player_id": "g1", "targets": 8, "carries": 0}] for w in range(1, 12)}

        @staticmethod
        def gsis_for(sp):
            return sp.get("gsis")

    def words(self, status):
        sps = {"p1": {"full_name": "Mate", "team": "LV", "position": "WR", "injury_status": status, "gsis": "g1"}}
        rec = spikes.mates_out(self.D, sps, "LV", "WR", 12, "me", lambda t: t, {})
        return [m["status"] for m in rec]

    def test_words(self):
        self.assertEqual(self.words("Out"), ["out"])
        self.assertEqual(self.words("Doubtful"), ["doubtful"])
        self.assertEqual(self.words("IR"), ["on IR"])
        self.assertEqual(self.words("PUP"), ["on PUP"])
        self.assertEqual(self.words("Sus"), ["suspended"])           # was "on Sus"
        self.assertEqual(self.words("NFI"), ["on NFI"])               # was not counted
        self.assertEqual(self.words("COV"), ["on the COVID list"])    # was not counted
        self.assertEqual(self.words("NA"), ["away from the team"])    # was not counted
        self.assertEqual(self.words("DNR"), ["away from the team"])   # was not counted

    def test_questionable_is_not_out(self):
        self.assertEqual(self.words("Questionable"), [])
        self.assertEqual(self.words(None), [])


class PracticeWords(unittest.TestCase):
    """S33: the wrap's practice words, one reader for the practice text."""

    def test_same_words(self):
        for text, words in (("Did Not Participate In Practice", " and missed practice"),
                            ("Limited Participation in Practice", " and was limited in practice"),
                            ("Full Participation in Practice", " and practised fully"),
                            ("", ""), (None, ""), ("Rest", "")):
            self.assertEqual(W.practice_words(text), words, text)


# ---------------------------------------------------------------------------
# Changes: lineups
# ---------------------------------------------------------------------------
class SlotsFromTheLeague(unittest.TestCase):
    """L8: the slots come from the league's roster_positions. No slots at all gives no block, not
    this league's lineup."""

    def test_coming_reads_the_league(self):
        b = TestComingBoard.board()
        b["league"] = {"roster_positions": ["QB", "SUPER_FLEX", "BN", "BN", "IR", "TAXI"]}
        self.assertEqual(C.coming_block(b)["slots"], ["QB", "SUPER_FLEX"])

    def test_future_reads_the_league(self):
        from tests import test_future as TF
        b = TF.board()
        b["league"] = {"roster_positions": ["QB", "RB", "BN"]}
        for w in F.future_block(b)["weeks"]:
            self.assertEqual([l["slot"] for l in w["lineup"]], ["QB", "RB"])

    def test_no_slots_no_block(self):
        b = TestComingBoard.board()
        b["lineup"] = []
        self.assertIsNone(C.coming_block(b))
        from tests import test_future as TF
        b = TF.board()
        b["lineup"] = []
        self.assertIsNone(F.future_block(b))

    def test_old_boards_fall_back_to_their_lineup(self):
        self.assertEqual(C.coming_block(TestComingBoard.board())["slots"], ["QB", "RB", "WR", "FLEX"])


class TestComingBoard:
    @staticmethod
    def board(roster=None):
        weeks = [13, 14]
        cells = [{"week": w, "bye": False, "opp": "KC"} for w in weeks]
        rows = [{"player_id": pid, "name": pid.upper(), "pos": pos, "starter": True, "cells": cells}
                for pid, pos in (("q", "QB"), ("r", "RB"), ("w", "WR"))]
        players = [{"id": pid, "pos": pos, "slot": pos, "injury": {}} for pid, pos in (("q", "QB"), ("r", "RB"), ("w", "WR"))]
        return {"week": 13, "players": players, "lineup": [{"slot": s} for s in ("QB", "RB", "WR", "FLEX")],
                "byes": {"weeks": weeks, "rows": rows}}


class FlexWords(unittest.TestCase):
    """L18, L23: the flex slots are read from the league, and the words name the positions that
    slot takes (was always RB/WR/TE). A slot the page doesn't know (IDP) is left out."""

    def need_text(self, positions):
        b = TestComingBoard.board()
        b["league"] = {"roster_positions": positions}
        return C.coming_block(b)["weeks"][0]["text"]

    def test_rec_flex_says_wr_te(self):
        self.assertIn("Need 1 WR/TE", self.need_text(["QB", "RB", "WR", "REC_FLEX", "BN"]))

    def test_wrrb_flex_says_rb_wr(self):
        self.assertIn("Need 1 RB/WR", self.need_text(["QB", "RB", "WR", "WRRB_FLEX", "BN"]))

    def test_flex_says_rb_wr_te(self):
        self.assertIn("Need 1 RB/WR/TE", self.need_text(["QB", "RB", "WR", "FLEX", "BN"]))

    def test_an_idp_slot_is_not_a_flex_slot(self):
        t = self.need_text(["QB", "RB", "WR", "IDP_FLEX", "BN"])
        self.assertTrue(t.startswith("Covered"), t)


class LedgerBestLineup(unittest.TestCase):
    """L13: best_lineup now lists the players in slot order (was best first). Same players, same
    total. Nothing reads the order (see the report)."""

    def pool(self):
        return {"qb": ("QB", 5.0), "rb": ("RB", 20.0), "wr": ("WR", 10.0), "te": ("TE", 3.0), "bn": ("WR", 1.0)}

    def test_slot_order(self):
        ids = G.best_lineup(self.pool(), ["QB", "RB", "WR", "FLEX", "BN"])
        self.assertEqual(ids, ["qb", "rb", "wr", "te"])           # was ["rb", "wr", "qb", "te"]

    def test_same_players_and_total_as_the_old_greedy(self):
        rng = random.Random(7)
        for _ in range(300):
            slots = rng.choice(SLOT_SETS) + ["BN", "BN", "IR"]
            ids, pos, value = rnd_pool(rng)
            pool = {i: (pos[i], value[i]) for i in ids}
            chosen = []
            for pid, (p, pts) in sorted(pool.items(), key=lambda kv: -kv[1][1]):
                if old_feasible(chosen + [(pid, p)], [s for s in slots if s not in ("BN", "IR")]):
                    chosen.append((pid, p))
            old_total = sum(value[i] for i, _ in chosen)
            new = G.best_lineup(pool, slots)
            self.assertAlmostEqual(sum(value[i] for i in new), old_total, places=9)
            self.assertEqual(len(new), len(chosen))

    def test_lineup_grade_best_points_and_taxi(self):
        slots = ["QB", "RB", "WR", "FLEX", "K", "DEF", "BN", "TAXI"]
        entries = {i: {"name": i, "pos": p, "slot": "BN", "kickoff_utc": "2026-11-29T18:00:00Z", "suggested": "start"}
                   for i, p in (("q", "QB"), ("r", "RB"), ("w", "WR"), ("t", "TE"), ("k", "K"), ("d", "DEF"))}
        actual = {"q": 20.0, "r": 12.0, "w": 11.0, "t": 9.0, "k": 7.0, "d": 6.0}
        g = G.lineup_grade({"players": entries, "decisions": {"lineup": []}}, actual, set(),
                           {"players": list(entries), "starters": ["q"], "points": 20.0}, slots)
        self.assertAlmostEqual(g["best"]["points"], 65.0)
        self.assertEqual(sorted(g["best"]["ids"]), sorted(entries))


class FeasibleSameAsBefore(unittest.TestCase):
    def test_feasible(self):
        rng = random.Random(3)
        for _ in range(500):
            slots = rng.choice(SLOT_SETS) + ["BN"]
            players = [(f"p{i}", rng.choice(POSITIONS)) for i in range(rng.randint(1, 10))]
            self.assertEqual(G._feasible(players, slots), old_feasible(players, slots), (players, slots))


# ---------------------------------------------------------------------------
# Same as before
# ---------------------------------------------------------------------------
class WrapBestLineup(unittest.TestCase):
    def test_same_lineup_as_the_old_fill(self):
        rng = random.Random(11)
        for _ in range(400):
            slots = rng.choice(SLOT_SETS)
            ids, pos, value = rnd_pool(rng)
            if rng.random() < 0.3:
                value = {i: v for i, v in value.items() if rng.random() < 0.7}        # missing values count 0
            self.assertEqual(W.best_lineup(slots, ids, value, pos), old_greedy(slots, ids, pos, value))

    def test_swaps_only_into_eligible_slots(self):
        pos = {"a": "QB", "b": "WR", "c": "RB"}
        out = W.swaps(["QB", "FLEX"], ["a", "b"], ["c"], {"a": 10, "b": 5, "c": 9}, pos, {"a": "A", "b": "B", "c": "C"})
        self.assertEqual([(x["start"], x["instead_of"], x["slot"]) for x in out], [("C", "B", "FLEX")])


class BidValueBestLineup(unittest.TestCase):
    """L6: the hot loop. The total is the same float, bit for bit, and the module still imports nothing heavy."""

    def old(self, players, slots, pts):
        pool = sorted((p for p in players if (pts.get(p["id"]) or 0) > 0), key=lambda p: -pts[p["id"]])
        order = sorted(range(len(slots)), key=lambda i: len(ELIG_OLD.get(slots[i], ())))
        used, assign, total = set(), {}, 0.0
        for i in order:
            el = ELIG_OLD.get(slots[i], set())
            pick = next((p for p in pool if p["pos"] in el and p["id"] not in used), None)
            assign[i] = pick["id"] if pick else None
            if pick:
                used.add(pick["id"])
                total += pts[pick["id"]]
        return total, assign

    def test_same_float_and_same_players(self):
        rng = random.Random(5)
        for _ in range(500):
            slots = rng.choice(SLOT_SETS)
            ids, pos, value = rnd_pool(rng, n=rng.randint(3, 18))
            if rng.random() < 0.4:
                value = {i: (v if rng.random() < 0.8 else rng.choice([0.0, None, -1.0])) for i, v in value.items()}
            players = [{"id": i, "pos": pos[i]} for i in ids]
            new = BV.best_lineup(players, slots, value)
            old = self.old(players, slots, value)
            self.assertEqual(new[0], old[0])
            self.assertEqual(new[1], old[1])

    def test_imports_nothing_heavy(self):
        code = ("import sys; sys.path.insert(0, %r); import bid_value; "
                "print(sorted(m for m in ('model', 'trades', 'matrix', 'numpy', 'sources', 'stats') if m in sys.modules))"
                % str(ROOT / "scripts"))
        out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, check=True).stdout
        self.assertEqual(out.strip(), "[]")


class NoLegacyTables(unittest.TestCase):
    """The tables this group's files used to carry are gone; the views ask lineup.py and status.py."""

    def test_names_are_gone(self):
        for mod, names in ((F, ("ELIG", "DEFAULT_SLOTS", "LONG_OUT")), (C, ("FLEX_SLOTS", "DEFAULT_SLOTS", "LONG_OUT", "WEEK_OUT")),
                           (G, ("SLOT_ELIGIBLE",)), (BV, ("SLOT_ELIGIBLE",)), (spikes, ("OUT_STATUSES",))):
            for n in names:
                self.assertFalse(hasattr(mod, n), (mod.__name__, n))


if __name__ == "__main__":
    unittest.main()
