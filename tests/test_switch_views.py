"""Round B, Future lineups / Coming weeks / wrap / ledger grader / spikes: the views now read the
shared lineup (scripts/lineup.py) and status (scripts/status.py) modules.

Two kinds of test. The "changes" tests fail on the old behaviour (a player who is not on the active
roster counted at full value; a flex slot that was always worded "RB/WR/TE"; a missing league lineup
silently replaced by this league's). The "same as before" tests hold the old fills as reference
implementations and compare on many random inputs, floats bit for bit. Offline, no numpy."""
import inspect
import random
import subprocess
import sys
import unittest
from unittest import mock
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import bid_value as BV  # noqa: E402
import coming as C  # noqa: E402
import future as F  # noqa: E402
import grade_ledger as G  # noqa: E402
import lineup as LU  # noqa: E402
import spikes  # noqa: E402
import trade_tools as TT  # noqa: E402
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
        # A doubt row (the key-teammate-in-doubt sign, reports/q_backup.md), never an out row.
        sps = {"p1": {"full_name": "Mate", "team": "LV", "position": "WR", "injury_status": "Questionable", "gsis": "g1"}}
        rec = spikes.mates_out(self.D, sps, "LV", "WR", 12, "me", lambda t: t, {})
        self.assertEqual([(m["status"], m.get("doubt")) for m in rec], [("Questionable", "questionable")])
        self.assertEqual(spikes.key_mates({"pos": "WR", "mates_out": rec}), [])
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
        t = self.need_text(["QB", "RB", "WR", "WRRB_FLEX", "BN"])
        self.assertRegex(t, r"Need 1 RB/WR(?![/\w])")               # "RB/WR", not "RB/WR/TE"
        self.assertNotIn("RB/WR/TE", t)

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
            self.assertEqual(set(new), {i for i, _ in chosen})

    def old_best(self, pool, slots):
        """The ledger's old best lineup: best first by points (ties in pool order), each kept if
        everyone chosen so far can still start."""
        starting = [s for s in slots if s not in ("BN", "IR", "TAXI")]
        chosen = []
        for pid, (p, pts) in sorted(pool.items(), key=lambda kv: -kv[1][1]):
            if old_feasible(chosen + [(pid, p)], starting):
                chosen.append((pid, p))
        return [pid for pid, _ in chosen]

    def test_ties_pick_the_same_players_as_before(self):
        """L13 on ties: for the same pool order, the same players as the old greedy, not just an
        equally good set (equal points, zeros: weeks with no points yet). The pool comes from a set
        of ids in lineup_grade, so which of two equal players is named can differ between runs, as
        it did before (see grade_ledger.best_lineup)."""
        rng = random.Random(13)
        shapes = SLOT_SETS + [["QB", "RB", "WR", "TE", "WRRB_FLEX", "FLEX", "K", "DEF"],
                              ["QB", "RB", "WR", "TE", "REC_FLEX", "FLEX", "K", "DEF"],
                              ["QB", "RB", "WR", "TE", "WRRB_FLEX", "REC_FLEX", "K", "DEF"], ["FLEX", "FLEX", "SUPER_FLEX"]]
        for t in range(3000):
            slots = shapes[t % len(shapes)]
            ids = [f"p{i:02d}" for i in range(rng.randint(0, 18))]
            rng.shuffle(ids)
            pool = {i: (rng.choice(POSITIONS), float(rng.choice([0, 0, 5, 5, 10, 12]))) for i in ids}
            self.assertEqual(set(G.best_lineup(pool, slots)), set(self.old_best(pool, slots)), (pool, slots))

    def grade(self, slots, actual):
        """lineup_grade with a spy on the slot lists it hands lineup.py."""
        entries = {i: {"name": i, "pos": p, "slot": "BN", "kickoff_utc": "2026-11-29T18:00:00Z", "suggested": "start"}
                   for i, p in (("q", "QB"), ("r", "RB"), ("w", "WR"), ("t", "TE"), ("k", "K"), ("d", "DEF"))}
        seen = []
        real_best, real_feasible = LU.best_lineup, LU.feasible

        def best(sl, *a, **k):
            seen.append(list(sl))
            return real_best(sl, *a, **k)

        def feasible(positions, sl):
            seen.append(list(sl))
            return real_feasible(positions, sl)
        with mock.patch.object(G.LU, "best_lineup", best), mock.patch.object(G.LU, "feasible", feasible):
            g = G.lineup_grade({"players": entries, "decisions": {"lineup": []}}, actual, set(),
                               {"players": list(entries), "starters": ["q"], "points": 20.0}, slots)
        return g, entries, seen

    def test_lineup_grade_best_points_and_taxi(self):
        """L2: the grader hands lineup.py the starting slots without BN, IR or TAXI. (A taxi slot
        can't seat any player, so no number changes: the spy on the slot lists pins the change.)"""
        g, entries, seen = self.grade(["QB", "RB", "WR", "FLEX", "K", "DEF", "BN", "IR", "TAXI", "TAXI"],
                                      {"q": 20.0, "r": 12.0, "w": 11.0, "t": 9.0, "k": 7.0, "d": 6.0})
        self.assertAlmostEqual(g["best"]["points"], 65.0)
        self.assertEqual(sorted(g["best"]["ids"]), sorted(entries))
        self.assertTrue(seen)
        for sl in seen:
            self.assertEqual(sl, ["QB", "RB", "WR", "FLEX", "K", "DEF"])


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
        # The bench RB outscores both starters, but may not start at QB: only the FLEX swap.
        pos = {"a": "QB", "b": "WR", "c": "RB"}
        out = W.swaps(["QB", "FLEX"], ["a", "b"], ["c"], {"a": 8, "b": 5, "c": 9}, pos, {"a": "A", "b": "B", "c": "C"})
        self.assertEqual([(x["start"], x["instead_of"], x["slot"]) for x in out], [("C", "B", "FLEX")])
        # A bench player who can start nowhere is never a swap, however much he scored.
        out = W.swaps(["QB", "RB"], ["a", "c"], ["k"], {"a": 8, "c": 4, "k": 30}, {**pos, "k": "K"},
                      {"a": "A", "c": "C", "k": "K"})
        self.assertEqual(out, [])

    @staticmethod
    def old_swaps(slots, starters, bench, actual, pos, names):
        out = []
        for i, s in enumerate(starters):
            if not s:
                continue
            el = ELIG_OLD.get(slots[i], set())
            for b in bench:
                if pos.get(b) in el and actual.get(b, 0) > actual.get(s, 0) + 0.05:
                    out.append({"start": names[b], "instead_of": names.get(s) or "an empty slot", "slot": slots[i],
                                "gain": round(actual.get(b, 0) - actual.get(s, 0), 1)})
        best = {}
        for x in sorted(out, key=lambda x: -x["gain"]):
            best.setdefault(x["instead_of"], x)
        return sorted(best.values(), key=lambda x: -x["gain"])

    def test_swaps_same_as_the_old_code(self):
        rng = random.Random(17)
        for _ in range(600):
            slots = rng.choice(SLOT_SETS)
            ids, pos, value = rnd_pool(rng, n=rng.randint(len(slots), 16))
            starters = ids[:len(slots)]
            if rng.random() < 0.3:
                starters[rng.randrange(len(starters))] = None
            names = {i: i.upper() for i in ids}
            args = (slots, starters, ids[len(slots):], value, pos, names)
            self.assertEqual(W.swaps(*args), self.old_swaps(*args))

    def test_wrap_reads_the_starting_slots_from_lineup_py(self):
        """L2: the wrap's slots are lineup.starting_slots of the league (no BN, IR or TAXI). The slot
        list is built inside wrap.build, which needs the live data, so this pins the call itself; a
        taxi slot can't seat any player, so no number would change."""
        src = inspect.getsource(W._build)   # the wrap's body (build adds only the season guard's notes)
        self.assertIn('slots = LU.starting_slots(U.league["roster_positions"])', src)
        self.assertNotRegex(inspect.getsource(W), r"not in \(\"BN\", \"IR\"\)")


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

    def test_slots_in_seating_order(self):
        """The blocking review finding: the slots come back in seating order (K and DEF before the
        flex slots), as the old fill returned them. lineup_impact names the players a target
        pushes out, and holes() the empty slots, in this order."""
        rng = random.Random(23)
        for _ in range(500):
            slots = rng.choice(SLOT_SETS)
            ids, pos, value = rnd_pool(rng, n=rng.randint(0, 16))
            players = [{"id": i, "pos": pos[i]} for i in ids]
            new, old = BV.best_lineup(players, slots, value), self.old(players, slots, value)
            self.assertEqual(list(new[1]), LU.fill_order(slots))
            self.assertEqual(list(new[1].items()), list(old[1].items()))
        _, a = BV.best_lineup([], ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF"], {})
        self.assertEqual(list(a), [0, 1, 2, 3, 4, 7, 8, 5, 6])

    def test_replaces_and_holes_same_as_the_old_fill(self):
        """lineup_impact and holes, run once with the old fill in place of best_lineup and once as
        they are: the same output, the order of every "replaces" list included."""
        slots = ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF"]
        pos_list = ["QB", "QB", "RB", "RB", "RB", "RB", "WR", "WR", "WR", "WR", "WR", "TE", "TE", "K", "DEF"]
        base = {"QB": 18, "RB": 11, "WR": 11, "TE": 8, "K": 8, "DEF": 7}
        rng = random.Random(77)
        cases, ordered = [], 0
        for _ in range(150):
            roster = []
            for i, p in enumerate(rng.sample(pos_list, 14)):
                wk = {w: (None if rng.random() < 0.08 else round(max(0, rng.gauss(base[p], 4)), 1)) for w in range(12, 18)}
                roster.append({"id": f"r{i}", "pos": p, "weekly": wk})
            cp = rng.choice(pos_list)
            cand = {"id": "c", "pos": cp, "weekly": {w: round(max(0, rng.gauss(base[cp] + 2, 4)), 1) for w in range(12, 18)}}
            drop = rng.choice(roster)["id"] if rng.random() < 0.9 else None
            repl = rng.choice([None, {"QB": 12.0, "RB": 6.0, "WR": 6.5, "TE": 4.5, "K": 7.0, "DEF": 6.0}])
            cases.append((roster, cand, drop, repl))

        def run():
            out = []
            for roster, cand, drop, repl in cases:
                out.append(BV.lineup_impact(roster, cand, drop, slots, 12, sims=4, replacement=repl))
                out.append(BV.holes(roster, slots, list(range(12, 18))))
            return out
        now = run()
        with mock.patch.object(BV, "best_lineup", self.old):
            before = run()
        self.assertEqual(now, before)
        ordered = sum(len(w["replaces"]) > 1 for r in now[::2] for w in r["weeks"])
        self.assertGreater(ordered, 20)                    # the order is really exercised

    def test_imports_nothing_heavy(self):
        code = ("import sys; sys.path.insert(0, %r); import bid_value; "
                "print(sorted(m for m in ('model', 'trades', 'matrix', 'numpy', 'sources', 'stats') if m in sys.modules))"
                % str(ROOT / "scripts"))
        out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, check=True).stdout
        self.assertEqual(out.strip(), "[]")


class FutureBestLineup(unittest.TestCase):
    """L7: Future lineups' best lineup and bench, compared with the old fill: the same starters in the
    same slots and the bench best first (ties in roster order)."""

    @staticmethod
    def old(slots, pool):
        order = sorted(range(len(slots)), key=lambda i: (len(ELIG_OLD.get(slots[i], ())), i))
        used, filled = set(), {}
        for i in order:
            ok = ELIG_OLD.get(slots[i], {slots[i]})
            cand = [q for q in pool if q["pos"] in ok and q["id"] not in used and q["proj"] > 0]
            best = max(cand, key=lambda q: q["proj"], default=None)
            if best:
                used.add(best["id"])
            filled[i] = best
        lineup = [{"slot": slots[i], **(filled[i] or {"id": None, "name": None, "pos": None, "proj": 0.0})}
                  for i in range(len(slots))]
        bench = sorted((q for q in pool if q["id"] not in used), key=lambda q: -q["proj"])
        return lineup, bench

    def test_bench_best_first(self):
        pool = [{"id": i, "name": i, "pos": p, "proj": v} for i, p, v in
                (("a", "QB", 20.0), ("b", "QB", 3.0), ("c", "RB", 12.0), ("d", "QB", 9.0), ("e", "RB", 0.0), ("f", "QB", 9.0))]
        lineup, bench = F.best_lineup(["QB", "RB"], pool)
        self.assertEqual([l["id"] for l in lineup], ["a", "c"])
        self.assertEqual([q["id"] for q in bench], ["d", "f", "b", "e"])

    def test_same_as_the_old_fill(self):
        rng = random.Random(31)
        for _ in range(600):
            slots = rng.choice(SLOT_SETS)
            ids, pos, value = rnd_pool(rng, n=rng.randint(0, 18))
            pool = [{"id": i, "name": i.upper(), "pos": pos[i], "proj": rng.choice([value[i], value[i], 0.0, 5.0])} for i in ids]
            self.assertEqual(F.best_lineup(slots, pool), self.old(slots, pool))


TRADE_ELIG_OLD = {"QB": {"QB"}, "RB": {"RB"}, "WR": {"WR"}, "TE": {"TE"},
                  "FLEX": {"RB", "WR", "TE"}, "WRRB_FLEX": {"RB", "WR"}, "REC_FLEX": {"WR", "TE"},
                  "SUPER_FLEX": {"QB", "RB", "WR", "TE"}}


def old_lineup_assign(cands, slots, repl):
    """trade_tools.lineup_assign before the switch (commit dd806ab)."""
    pool = sorted((c for c in cands if c[2] is not None and c[2] > 0), key=lambda c: (-c[2], c[0]))
    used = [False] * len(pool)
    total, out = 0.0, []
    for s in sorted(slots, key=lambda s: len(TRADE_ELIG_OLD.get(s, ()))):
        ok = TRADE_ELIG_OLD.get(s)
        if not ok:
            continue
        r = max((repl.get(p, 0.0) for p in ok), default=0.0)
        who = None
        for i, (pid, pos, pts) in enumerate(pool):
            if not used[i] and pos in ok:
                if pts >= r:
                    used[i] = True
                    r, who = pts, pid
                break
        total += r
        out.append((s, who, r))
    return total, out


class TradeLineupAssign(unittest.TestCase):
    """L15: the trade analyser's lineup (the page's lineupAssign in Python). Same total to the last
    bit, same rows in the same order (the most restrictive slot first), ties to the lower id."""
    SETS = [["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX"], ["QB", "RB", "RB", "WR", "WR", "TE", "FLEX", "SUPER_FLEX"],
            ["QB", "RB", "WR", "TE", "WRRB_FLEX", "FLEX"], ["QB", "RB", "WR", "TE", "REC_FLEX", "FLEX"],
            ["FLEX", "FLEX", "SUPER_FLEX"], ["FLEX", "RB", "SUPER_FLEX", "QB"]]
    REPLS = [{}, {"QB": 14.0, "RB": 7.0, "WR": 7.5, "TE": 5.0}, {"RB": 9.0, "WR": 9.0}]

    def test_ties_go_to_the_lower_id_whatever_the_order(self):
        for cands in ([("200", "RB", 10.0), ("100", "RB", 10.0)], [("100", "RB", 10.0), ("200", "RB", 10.0)]):
            total, rows = TT.lineup_assign(cands, ["RB"], {})
            self.assertEqual(rows, [("RB", "100", 10.0)])
            total, rows = TT.lineup_assign(cands + [("300", "WR", 10.0)], ["FLEX", "WR"], {})
            self.assertEqual(rows, [("WR", "300", 10.0), ("FLEX", "100", 10.0)])

    def test_rows_most_restrictive_slot_first(self):
        cands = [("1", "QB", 20.0), ("2", "RB", 12.0), ("3", "WR", 11.0), ("4", "TE", 3.0)]
        total, rows = TT.lineup_assign(cands, ["SUPER_FLEX", "FLEX", "RB", "QB"], {"WR": 5.0})
        self.assertEqual([r[0] for r in rows], ["RB", "QB", "FLEX", "SUPER_FLEX"])
        self.assertEqual(rows, [("RB", "2", 12.0), ("QB", "1", 20.0), ("FLEX", "3", 11.0), ("SUPER_FLEX", None, 5.0)])  # TE 3 < a waiver WR
        self.assertEqual(total, 48.0)

    def test_same_as_the_old_code(self):
        rng = random.Random(41)
        for t in range(2400):
            slots = self.SETS[t % len(self.SETS)]
            mode = rng.randint(0, 3)

            def v():
                if mode == 0:
                    return round(rng.uniform(0, 25), 1)
                if mode == 1:
                    return float(rng.choice([0, 5, 5, 7.5, 9, 10, 10, 12]))       # ties, at the floors too
                if mode == 2:
                    return rng.choice([round(rng.uniform(-3, 20), 2), 0.0, None])
                return rng.uniform(0, 30)
            cands = [(str(rng.randint(1000, 99999)), rng.choice(POSITIONS[:8]), v()) for _ in range(rng.randint(0, 18))]
            repl = self.REPLS[t % len(self.REPLS)]
            new, old = TT.lineup_assign(cands, slots, repl), old_lineup_assign(cands, slots, repl)
            self.assertEqual(repr(new[0]), repr(old[0]))
            self.assertEqual([r[:2] + (repr(r[2]),) for r in new[1]], [r[:2] + (repr(r[2]),) for r in old[1]])
            if repl:
                self.assertEqual(TT.lineup_assign(cands, slots, repl, LU.slot_floors(slots, repl)), new)


class BacktestLineupPoints(unittest.TestCase):
    """L11: backtest.lineup_points, the best lineup's total (same float as the old fill, added in
    seating order) and the ids per slot."""

    @staticmethod
    def old(slots, pool, value, pos):
        order = sorted(range(len(slots)), key=lambda i: len(ELIG_OLD.get(slots[i], ())))
        used, picks = set(), {}
        for i in order:
            el = ELIG_OLD.get(slots[i], set())
            cands = sorted([p for p in pool if pos.get(p) in el and p not in used], key=lambda p: -value.get(p, 0))
            if cands:
                picks[i] = cands[0]
                used.add(cands[0])
        return sum(value.get(p, 0) for p in picks.values()), [picks.get(i) for i in range(len(slots))]

    def test_total_and_ids(self):
        import backtest as B
        total, ids = B.lineup_points(["QB", "RB", "FLEX", "K"], ["q", "r1", "r2", "w", "k"],
                                     {"q": 20.0, "r1": 12.0, "r2": 4.0, "w": 9.0, "k": 7.5},
                                     {"q": "QB", "r1": "RB", "r2": "RB", "w": "WR", "k": "K"})
        self.assertEqual((total, ids), (48.5, ["q", "r1", "w", "k"]))

    def test_same_as_the_old_fill(self):
        import backtest as B
        rng = random.Random(53)
        for _ in range(600):
            slots = rng.choice(SLOT_SETS)
            ids, pos, _ = rnd_pool(rng, n=rng.randint(0, 18))
            value = {i: rng.uniform(0, 30) for i in ids if rng.random() < 0.9}      # full floats; some missing
            new, old = B.lineup_points(slots, ids, value, pos), self.old(slots, ids, value, pos)
            self.assertEqual(repr(new[0]), repr(old[0]))
            self.assertEqual(new[1], old[1])


class NoLegacyTables(unittest.TestCase):
    """The tables this group's files used to carry are gone; the views ask lineup.py and status.py."""

    def test_names_are_gone(self):
        for mod, names in ((F, ("ELIG", "DEFAULT_SLOTS", "LONG_OUT")), (C, ("FLEX_SLOTS", "DEFAULT_SLOTS", "LONG_OUT", "WEEK_OUT")),
                           (G, ("SLOT_ELIGIBLE",)), (BV, ("SLOT_ELIGIBLE",)), (spikes, ("OUT_STATUSES",))):
            for n in names:
                self.assertFalse(hasattr(mod, n), (mod.__name__, n))


if __name__ == "__main__":
    unittest.main()
