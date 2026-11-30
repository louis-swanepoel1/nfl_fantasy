"""Offline tests for the one lineup module (scripts/lineup.py). No network, no numpy."""
import random
import sys
import unittest
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

# The one way to import it (scripts/lineup.py says why): `lineup` is a local in many callers.
import lineup as LU  # noqa: E402
import test_status as TS  # noqa: E402  (the checks on the alias and the migration map)

LEAGUE = ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF", "BN", "BN", "BN", "BN", "IR"]
SLOTS = LU.starting_slots(LEAGUE)
CODES = ["QB", "RB", "WR", "TE", "K", "DEF", "FLEX", "WRRB_FLEX", "REC_FLEX", "SUPER_FLEX"]
POSITIONS = ["QB", "RB", "WR", "TE", "K", "DEF"]


def P(pid, pos, v):
    return {"id": pid, "pos": pos, "v": v}


def value(p):
    return p["v"]


def exhaustive(slots, players, floors=None):
    """The reference: every legal lineup tried (slot by slot, any unused eligible player or
    nobody), scored (slots filled, total). With floors, an empty slot is worth its floor and
    only the total counts."""
    n = len(players)

    @lru_cache(maxsize=None)
    def best(j, used):
        if j == len(slots):
            return (0, 0.0)
        c, t = best(j + 1, used)
        top = (c, t + (floors[j] if floors else 0.0))
        for i in range(n):
            if not used >> i & 1 and LU.can_start(players[i]["pos"], slots[j]):
                c, t = best(j + 1, used | 1 << i)
                top = max(top, (c + (0 if floors else 1), t + players[i]["v"]))
        return top

    return best(0, 0)


def score(slots, ids, players):
    by = {p["id"]: p for p in players}
    got = [by[i] for i in ids if i is not None]
    return len(got), sum(p["v"] for p in got)


def legal(tc, slots, ids, players):
    by = {p["id"]: p for p in players}
    seen = [i for i in ids if i is not None]
    tc.assertEqual(len(ids), len(slots))
    tc.assertEqual(len(seen), len(set(seen)), "a player started twice")
    for s, i in zip(slots, ids):
        if i is not None:
            tc.assertTrue(LU.can_start(by[i]["pos"], s), f"{by[i]['pos']} in {s}")


def random_case(rng, max_slots=6, max_players=9, values=None):
    slots = [rng.choice(CODES) for _ in range(rng.randint(1, max_slots))]
    if len(slots) > 1 and rng.random() < 0.4:      # often the mix that isn't nested
        a, b = rng.sample(range(len(slots)), 2)
        slots[a], slots[b] = "WRRB_FLEX", "REC_FLEX"
    players = [P(f"p{i}", rng.choice(POSITIONS), values(rng) if values else round(rng.uniform(-3, 25), 1))
               for i in range(rng.randint(0, max_players))]
    return slots, players


class Slots(unittest.TestCase):
    def test_starting_slots_come_from_the_league(self):
        self.assertEqual(SLOTS, ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF"])
        self.assertEqual(LU.starting_slots(["QB", "SUPER_FLEX", "BN", "TAXI", "IR"]), ["QB", "SUPER_FLEX"])
        self.assertEqual(LU.starting_slots(LEAGUE, skip=("K", "DEF")), ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX"])
        self.assertEqual(LU.starting_slots(None), [])

    def test_eligibility(self):
        self.assertEqual(set(LU.eligible("FLEX")), {"RB", "WR", "TE"})
        self.assertEqual(set(LU.eligible("WRRB_FLEX")), {"RB", "WR"})
        self.assertEqual(set(LU.eligible("REC_FLEX")), {"WR", "TE"})
        self.assertEqual(set(LU.eligible("SUPER_FLEX")), {"QB", "RB", "WR", "TE"})
        for pos in POSITIONS:
            self.assertEqual(LU.eligible(pos), (pos,))
        self.assertEqual(LU.eligible("LB"), ("LB",))               # an unlisted code: its own position
        self.assertTrue(LU.can_start("TE", "FLEX"))
        self.assertFalse(LU.can_start("QB", "FLEX"))
        self.assertFalse(LU.can_start("K", "SUPER_FLEX"))
        self.assertFalse(LU.can_start(None, "FLEX"))

    def test_slots_for_and_share_slot_use_this_leagues_slots(self):
        self.assertEqual(LU.slots_for("RB", SLOTS), [1, 5, 6])
        self.assertEqual(LU.slots_for("QB", SLOTS), [0])
        self.assertTrue(LU.share_slot("RB", "TE", SLOTS))
        # A QB and an RB share a slot only in a league that has a SUPER_FLEX.
        self.assertFalse(LU.share_slot("QB", "RB", SLOTS))
        self.assertTrue(LU.share_slot("QB", "RB", ["QB", "RB", "SUPER_FLEX"]))
        self.assertFalse(LU.share_slot("RB", "TE", ["RB", "WR", "TE"]))

    def test_fill_order_is_most_restrictive_first_then_league_order(self):
        self.assertEqual(LU.fill_order(SLOTS), [0, 1, 2, 3, 4, 7, 8, 5, 6])
        self.assertEqual(LU.fill_order(["SUPER_FLEX", "FLEX", "WRRB_FLEX", "REC_FLEX", "TE"]), [4, 2, 3, 1, 0])

    def test_nested(self):
        self.assertTrue(LU.is_nested(SLOTS))
        self.assertTrue(LU.is_nested(["QB", "RB", "WR", "TE", "FLEX", "REC_FLEX", "SUPER_FLEX"]))
        self.assertTrue(LU.is_nested(["RB", "WRRB_FLEX", "FLEX", "SUPER_FLEX"]))
        self.assertFalse(LU.is_nested(["WRRB_FLEX", "REC_FLEX"]))


class BestLineup(unittest.TestCase):
    def roster(self):
        return [P("qb1", "QB", 21.0), P("qb2", "QB", 17.0), P("rb1", "RB", 15.0), P("rb2", "RB", 9.0),
                P("rb3", "RB", 8.0), P("wr1", "WR", 18.0), P("wr2", "WR", 12.0), P("wr3", "WR", 11.0),
                P("wr4", "WR", 7.0), P("te1", "TE", 10.0), P("te2", "TE", 6.0), P("k1", "K", 8.0),
                P("d1", "DEF", 7.0), P("d2", "DEF", 9.0)]

    def test_this_leagues_lineup(self):
        ids = LU.best_lineup(SLOTS, self.roster(), value)
        self.assertEqual(ids, ["qb1", "rb1", "wr1", "wr2", "te1", "wr3", "rb2", "k1", "d2"])

    def test_value_and_pos_as_mappings_and_ids_as_players(self):
        r = self.roster()
        vals, pos = {p["id"]: p["v"] for p in r}, {p["id"]: p["pos"] for p in r}
        want = LU.best_lineup(SLOTS, r, value)
        self.assertEqual(LU.best_lineup(SLOTS, r, vals), want)
        self.assertEqual(LU.best_lineup(SLOTS, [p["id"] for p in r], vals, pos=pos), want)
        tuples = [(p["pos"], p["v"], p["id"]) for p in r]
        self.assertEqual(LU.best_lineup(SLOTS, tuples, lambda t: t[1], pos=lambda t: t[0], key=lambda t: t[2]), want)

    def test_missing_value_counts_zero_and_still_fills(self):
        r = [P("a", "RB", None), P("b", "RB", 4.0)]
        self.assertEqual(LU.best_lineup(["RB", "FLEX"], r, value), ["b", "a"])
        self.assertEqual(LU.best_lineup(["RB", "FLEX"], r, {"b": 4.0}), ["b", "a"])

    def test_empty_slots(self):
        self.assertEqual(LU.best_lineup([], self.roster(), value), [])
        self.assertEqual(LU.best_lineup(SLOTS, [], value), [None] * 9)
        ids = LU.best_lineup(SLOTS, [P("rb1", "RB", 5.0), P("k1", "K", 8.0)], value)
        self.assertEqual(ids, [None, "rb1", None, None, None, None, None, "k1", None])
        self.assertEqual(LU.best_lineup(["LB"], [P("x", "LB", 3.0), P("y", "RB", 9.0)], value), ["x"])

    def test_fills_as_many_slots_as_possible_before_points(self):
        # Negative or zero players still fill a slot (a manager starts somebody) ...
        r = [P("d1", "DEF", -2.0), P("rb1", "RB", 0.0)]
        self.assertEqual(LU.best_lineup(["RB", "DEF"], r, value), ["rb1", "d1"])
        # ... unless only players above a value may start.
        self.assertEqual(LU.best_lineup(["RB", "DEF"], r, value, above=0), [None, None])
        self.assertEqual(LU.best_lineup(["RB", "DEF"], r, value, above=-5), ["rb1", "d1"])

    def test_fixed_keeps_his_slot_and_plays_nowhere_else(self):
        r = self.roster()
        # rb3 locked in the first FLEX; wr4 locked at WR; qb2 locked at QB over the better qb1.
        ids = LU.best_lineup(SLOTS, r, value, fixed={5: "rb3", 2: "wr4", 0: "qb2"})
        self.assertEqual(ids, ["qb2", "rb1", "wr4", "wr1", "te1", "rb3", "wr2", "k1", "d2"])
        legal(self, SLOTS, ids, r)
        # A fixed player who isn't in the pool (ruled out after kickoff) still holds his slot.
        ids = LU.best_lineup(SLOTS, r, value, fixed={1: "gone"})
        self.assertEqual(ids[1], "gone")
        self.assertEqual(ids[5:7], ["rb1", "wr3"])
        # Fixed where he isn't eligible (Sleeper locked him there): kept as is.
        self.assertEqual(LU.best_lineup(["RB", "WR"], r, value, fixed={0: "wr1"}), ["wr1", "wr2"])

    def test_fixed_slot_index_read_back_from_json(self):
        """A lock that went through JSON has text keys ({"5": id}). It is the same lock."""
        r = self.roster()
        want = LU.best_lineup(SLOTS, r, value, fixed={5: "rb3", 0: "qb2"})
        self.assertEqual(LU.best_lineup(SLOTS, r, value, fixed={"5": "rb3", "0": "qb2"}), want)
        self.assertEqual(LU.best_lineup(SLOTS, r, value, fixed={"5": "rb3", 0: "qb2"}), want)   # mixed keys
        self.assertEqual(LU.lineup_points(SLOTS, r, value, fixed={"5": "rb3", "0": "qb2"}),
                         LU.lineup_points(SLOTS, r, value, fixed={5: "rb3", 0: "qb2"}))
        # A key that isn't a slot index is no lock.
        self.assertEqual(LU.best_lineup(SLOTS, r, value, fixed={"FLEX": "rb3", None: "qb2"}),
                         LU.best_lineup(SLOTS, r, value))

    def test_a_player_listed_twice_starts_once(self):
        r = [P("a", "RB", 9.0), P("b", "RB", 12.0), P("c", "WR", 3.0)]
        twice = r + [r[1]] + [P("b", "RB", 30.0)]            # the first listing counts
        self.assertEqual(LU.best_lineup(["RB", "FLEX"], twice, value), ["b", "a"])
        self.assertEqual(LU.best_lineup(["RB", "FLEX", "FLEX"], twice, value), ["b", "a", "c"])
        self.assertEqual(LU.best_lineup(["WRRB_FLEX", "REC_FLEX"], twice, value), ["b", "c"])   # general path
        self.assertEqual(LU.best_lineup(["RB", "FLEX"], ["a", "b", "b"], {"a": 9.0, "b": 12.0},
                                        pos={"a": "RB", "b": "RB"}), ["b", "a"])
        total, rows = LU.lineup_points(["RB", "FLEX", "FLEX"], twice, value)
        self.assertEqual((total, [x[1] for x in rows]), (24.0, ["b", "a", "c"]))
        # Fixed in one slot and listed twice: still nowhere else.
        self.assertEqual(LU.best_lineup(["RB", "FLEX", "FLEX"], twice, value, fixed={2: "b"}), ["a", "c", "b"])

    def test_exclude_never_starts(self):
        r = self.roster()
        ids = LU.best_lineup(SLOTS, r, value, exclude={"wr1", "qb1", "d2"})
        self.assertEqual(ids, ["qb2", "rb1", "wr2", "wr3", "te1", "rb2", "rb3", "k1", "d1"])
        ids = LU.best_lineup(SLOTS, r, value, fixed={5: "rb3"}, exclude={"rb1"})
        self.assertNotIn("rb1", ids)
        self.assertEqual(ids[5], "rb3")

    def test_ties_go_to_the_player_listed_first(self):
        r = [P("b", "RB", 10.0), P("a", "RB", 10.0), P("c", "WR", 10.0), P("d", "RB", 10.0)]
        self.assertEqual(LU.best_lineup(["RB", "FLEX"], r, value), ["b", "a"])
        self.assertEqual(LU.best_lineup(["RB", "FLEX"], r[::-1], value), ["d", "c"])
        self.assertEqual(LU.best_lineup(["FLEX", "RB"], r, value), ["a", "b"])       # the RB slot seats first
        # Equal slots seat in league order: the better receiver sits in the first WR slot.
        self.assertEqual(LU.best_lineup(["WR", "WR"], [P("x", "WR", 5.0), P("y", "WR", 9.0)], value), ["y", "x"])
        # The same on the general path (slots that aren't nested).
        slots = ["WRRB_FLEX", "REC_FLEX"]
        r = [P("w2", "WR", 10.0), P("w1", "WR", 10.0), P("w3", "WR", 10.0)]
        self.assertEqual(LU.best_lineup(slots, r, value), ["w2", "w1"])
        for _ in range(3):
            self.assertEqual(LU.best_lineup(slots, r, value), ["w2", "w1"])

    def test_greedy_fill_is_wrong_on_slots_that_arent_nested(self):
        """WRRB_FLEX beside REC_FLEX: the best WR must leave the first slot to the RB."""
        slots = ["WRRB_FLEX", "REC_FLEX"]
        r = [P("wr", "WR", 10.0), P("rb", "RB", 9.0), P("te", "TE", 1.0)]
        self.assertEqual(LU.best_lineup(slots, r, value), ["rb", "wr"])              # 19, not wr + te = 11
        r = [P("wr", "WR", 10.0), P("te", "TE", 9.0), P("rb", "RB", 1.0)]
        self.assertEqual(LU.best_lineup(slots, r, value), ["wr", "te"])
        # A slot left empty by a greedy fill is filled here.
        r = [P("wr", "WR", 10.0), P("rb", "RB", 2.0)]
        self.assertEqual(LU.best_lineup(slots, r, value), ["rb", "wr"])

    def test_equals_exhaustive_search_on_random_rosters(self):
        rng = random.Random(20261130)
        nested = general = 0
        for _ in range(400):
            slots, players = random_case(rng)
            ids = LU.best_lineup(slots, players, value)
            legal(self, slots, ids, players)
            got, want = score(slots, ids, players), exhaustive(tuple(slots), players)
            self.assertEqual(got[0], want[0], (slots, players))
            self.assertAlmostEqual(got[1], want[1], places=6, msg=str((slots, players)))
            if LU.is_nested(slots):
                nested += 1
            else:
                general += 1
        self.assertGreater(nested, 100)
        self.assertGreater(general, 100)

    def test_equals_exhaustive_search_with_ties_and_only_positive_starters(self):
        rng = random.Random(7)
        for _ in range(300):
            slots, players = random_case(rng, values=lambda g: float(g.choice([0, 0, 3, 3, 5, 8, 8, 13])))
            ids = LU.best_lineup(slots, players, value, above=0)
            legal(self, slots, ids, players)
            self.assertFalse([i for i in ids if i and next(p for p in players if p["id"] == i)["v"] <= 0])
            want = exhaustive(tuple(slots), [p for p in players if p["v"] > 0])
            self.assertAlmostEqual(score(slots, ids, players)[1], want[1], places=6, msg=str((slots, players)))
            self.assertEqual(ids, LU.best_lineup(slots, players, value, above=0))    # the same every time

    def test_equals_exhaustive_search_with_fixed_and_excluded_players(self):
        rng = random.Random(11)
        for _ in range(300):
            slots, players = random_case(rng)
            if not players:
                continue
            excl = {p["id"] for p in players if rng.random() < 0.2}
            j = rng.randrange(len(slots))
            held = rng.choice(players)["id"]
            ids = LU.best_lineup(slots, players, value, fixed={j: held}, exclude=excl)
            self.assertEqual(ids[j], held)
            self.assertEqual(ids.count(held), 1)
            self.assertFalse(excl & {i for k, i in enumerate(ids) if k != j})
            rest_slots = [s for k, s in enumerate(slots) if k != j]
            rest = [p for p in players if p["id"] != held and p["id"] not in excl]
            rest_ids = [i for k, i in enumerate(ids) if k != j]
            legal(self, rest_slots, rest_ids, rest)
            got, want = score(rest_slots, rest_ids, rest), exhaustive(tuple(rest_slots), rest)
            self.assertEqual(got[0], want[0])
            self.assertAlmostEqual(got[1], want[1], places=6)

    def test_fast_and_general_paths_agree_on_nested_slots(self):
        """The fast path is only a shortcut: same players in the same slots, ties included."""
        rng = random.Random(3)
        n = 0
        for _ in range(600):
            slots, players = random_case(rng, max_slots=9, max_players=14,
                                         values=lambda g: float(g.choice([-2, 0, 3, 3, 5, 8, 8, 13, 21])))
            if not LU.is_nested(slots):
                continue
            n += 1
            order, elig, _ = LU._plan(tuple(slots))
            pos, vals = [p["pos"] for p in players], [p["v"] for p in players]
            self.assertEqual(LU._pick_nested(order, elig, pos, vals, None),
                             LU._pick_general(order, elig, pos, vals, None), (slots, players))
            floors = LU.slot_floors(slots, {"QB": 6.0, "RB": 5.0, "WR": 4.0, "TE": 3.0})
            self.assertEqual(LU._pick_nested(order, elig, pos, vals, floors),
                             LU._pick_general(order, elig, pos, vals, floors), (slots, players))
        self.assertGreater(n, 150)


class Points(unittest.TestCase):
    REPL = {"QB": 14.0, "RB": 6.0, "WR": 7.0, "TE": 4.0}

    def test_total_and_rows(self):
        r = [P("rb1", "RB", 15.0), P("wr1", "WR", 12.0), P("te1", "TE", 3.0)]
        total, rows = LU.lineup_points(["RB", "WR", "TE", "FLEX"], r, value)
        self.assertEqual(rows, [("RB", "rb1", 15.0), ("WR", "wr1", 12.0), ("TE", "te1", 3.0), ("FLEX", None, 0.0)])
        self.assertEqual(total, 30.0)

    def test_replacement_fills_a_hole_and_beats_a_weak_starter(self):
        r = [P("rb1", "RB", 15.0), P("rb2", "RB", 5.0), P("wr1", "WR", 12.0), P("te1", "TE", 3.0)]
        total, rows = LU.lineup_points(["RB", "WR", "TE", "FLEX"], r, value, replacement=self.REPL)
        # te1 (3.0) is below a waiver TE (4.0); the FLEX takes a waiver WR (7.0) over rb2 (5.0).
        self.assertEqual(rows, [("RB", "rb1", 15.0), ("WR", "wr1", 12.0), ("TE", None, 4.0), ("FLEX", None, 7.0)])
        self.assertEqual(total, 38.0)
        # Worth exactly the replacement: the rostered player starts.
        total, rows = LU.lineup_points(["TE"], [P("te1", "TE", 4.0)], value, replacement=self.REPL)
        self.assertEqual(rows, [("TE", "te1", 4.0)])
        self.assertEqual(LU.slot_floors(["QB", "FLEX", "SUPER_FLEX", "K"], self.REPL), [14.0, 7.0, 14.0, 0.0])

    def test_fixed_counts_his_own_value(self):
        r = [P("rb1", "RB", 15.0), P("rb2", "RB", 5.0)]
        total, rows = LU.lineup_points(["RB", "FLEX"], r, value, fixed={0: "rb2"}, replacement=self.REPL)
        self.assertEqual(rows, [("RB", "rb2", 5.0), ("FLEX", "rb1", 15.0)])
        self.assertEqual(total, 20.0)

    def test_replacement_equals_exhaustive_search(self):
        rng = random.Random(5)
        for _ in range(300):
            slots, players = random_case(rng, values=lambda g: round(g.uniform(0.1, 20), 1))
            total, rows = LU.lineup_points(slots, players, value, replacement=self.REPL)
            floors = LU.slot_floors(slots, self.REPL)
            legal(self, slots, [r[1] for r in rows], players)
            self.assertAlmostEqual(total, exhaustive(tuple(slots), players, tuple(floors))[1], places=6,
                                   msg=str((slots, players)))
            pos, vals = [p["pos"] for p in players], [p["v"] for p in players]
            self.assertAlmostEqual(LU.best_total(slots, pos, vals, self.REPL), total, places=9)
            self.assertAlmostEqual(LU.best_total(slots, pos, vals, floors=floors), total, places=9)

    def test_best_total_without_replacement(self):
        self.assertEqual(LU.best_total(["RB", "FLEX"], ["RB", "WR", "RB"], [5.0, 9.0, 7.0]), 16.0)
        self.assertEqual(LU.best_total(["RB"], [], []), 0.0)

    def test_pick_returns_candidate_indices(self):
        self.assertEqual(LU.pick(["RB", "FLEX", "QB"], ["WR", "RB", "RB"], [9.0, 5.0, 7.0]), [2, 0, -1])

    def test_pick_total_is_the_hot_loop_form_of_lineup_points(self):
        rng = random.Random(21)
        for _ in range(200):
            slots, players = random_case(rng, max_slots=7, max_players=9)
            pos, vals = [p["pos"] for p in players], [p["v"] for p in players]
            for repl in (None, self.REPL):
                total, picks = LU.pick_total(slots, pos, vals, repl)
                self.assertEqual(picks, LU.pick(slots, pos, vals, repl))
                want, rows = LU.lineup_points(slots, players, value, replacement=repl)
                self.assertEqual(total, want)                      # the same float, not just close
                self.assertEqual([players[i]["id"] if i >= 0 else None for i in picks], [r[1] for r in rows])
                self.assertEqual(LU.best_total(slots, pos, vals, repl), total)
        floors = LU.slot_floors(["RB", "FLEX"], self.REPL)
        self.assertEqual(LU.pick_total(["RB", "FLEX"], ["RB"], [9.0], floors=floors), (9.0 + floors[1], [0, -1]))

    def test_totals_are_added_in_seating_order(self):
        """The fills this module replaces add a lineup's points slot by slot in seating order, and
        float addition depends on the order: 5.9 + 10.7 + 8.7 is 25.3 that way and
        25.299999999999997 in slot order (or with the built-in sum). A migrated total must be
        the same number, so that a no-change check can ask for exact equality."""
        slots, pos, vals = ["FLEX", "RB", "WR"], ["RB", "WR", "TE"], [5.9, 10.7, 8.7]
        self.assertEqual(LU.fill_order(slots), [1, 2, 0])
        self.assertEqual(LU.pick(slots, pos, vals), [2, 0, 1])
        self.assertEqual((5.9 + 10.7) + 8.7, 25.3)
        self.assertNotEqual((8.7 + 5.9) + 10.7, 25.3)
        players = [P(f"p{i}", ps, v) for i, (ps, v) in enumerate(zip(pos, vals))]
        self.assertEqual(LU.pick_total(slots, pos, vals)[0], 25.3)
        self.assertEqual(LU.best_total(slots, pos, vals), 25.3)
        self.assertEqual(LU.lineup_points(slots, players, value)[0], 25.3)

    def test_feasible(self):
        self.assertTrue(LU.feasible(["RB", "RB", "WR"], ["RB", "WR", "FLEX"]))
        self.assertFalse(LU.feasible(["RB", "RB", "RB"], ["RB", "WR", "FLEX"]))
        self.assertTrue(LU.feasible(["WR", "RB"], ["WRRB_FLEX", "REC_FLEX"]))        # only as rb, wr
        self.assertFalse(LU.feasible(["RB", "RB"], ["WRRB_FLEX", "REC_FLEX"]))
        self.assertTrue(LU.feasible([], SLOTS))

    def test_bench(self):
        r = [P("a", "RB", 5.0), P("b", "RB", 9.0), P("c", "WR", 1.0)]
        ids = LU.best_lineup(["RB"], r, value)
        self.assertEqual([p["id"] for p in LU.bench(r, ids)], ["a", "c"])


class Convention(unittest.TestCase):
    """The module is imported as LU everywhere: `lineup` is a local list or a parameter in
    model._swap_plan, future.best_lineup, suggestions.week_lineup and others, where
    `lineup.can_start(...)` raises AttributeError or UnboundLocalError."""

    def test_the_alias_is_bound_nowhere_in_scripts(self):
        self.assertEqual(TS.bindings("LU", "lineup"), [])

    def test_the_alias_works_beside_a_local_called_lineup(self):
        lineup = [("RB", "a")]                            # as in model._swap_plan(lineup, ...)
        self.assertTrue(LU.can_start("RB", lineup[0][0]))

    def test_the_migration_map_calls_the_module_by_its_alias(self):
        TS.check_migration_map(self, LU, "lineup", "LU", at_least=25)


class TodaysCopies(unittest.TestCase):
    """While a module still carries its own lineup fill, the one module must seat the same players
    on this league's (nested) slots: the migration (reports/lineup_status_inventory.md) is then a
    no-op for the page. Each check skips once its copy is gone; delete the class with the last."""

    def cases(self, seed, n=150, positive=False):
        rng = random.Random(seed)
        for _ in range(n):
            players = [P(f"p{i}", rng.choice(POSITIONS), round(rng.uniform(0.5 if positive else -2, 25), 1))
                       for i in range(rng.randint(0, 16))]
            yield players

    def legacy(self, module, name):
        try:
            mod = __import__(module)
        except Exception as e:  # noqa: BLE001
            self.skipTest(f"{module} not importable here: {e}")
        fn = getattr(mod, name, None)
        if fn is None:
            self.skipTest(f"{module}.{name} is gone: migrated")
        return fn

    def test_model_fill_with_locks(self):
        """This week's lineup (model._fill): availability and the scores (K/DEF and a QB our
        model has no value for keep Sleeper's starter) stay with the caller; fixed and exclude go
        straight through. Written as the inventory's row L4, for model.py with or without job
        2a's _keep_qbs."""
        old = self.legacy("model", "_fill")
        import model
        rng = random.Random(8)
        for players in self.cases(8):
            board = [{"id": p["id"], "pos": p["pos"], "exp_pts": rng.choice([p["v"], p["v"], None, 0.0]),
                      "bye": rng.random() < 0.1, "on_ir": rng.random() < 0.05,
                      "injury": {"status": rng.choice([None, None, None, "Questionable", "Doubtful", "Out"])},
                      "matrix": None if p["pos"] == "QB" and rng.random() < 0.4 else {"x": 1}} for p in players]
            current = {p["id"] for p in board if rng.random() < 0.5}
            fixed, exclude = {}, set()
            if board and rng.random() < 0.5:
                q = rng.choice(board)
                fixed[rng.choice(LU.slots_for(q["pos"], SLOTS))] = q["id"]
                exclude = {p["id"] for p in board if rng.random() < 0.15} - {q["id"]}
            pool = [p for p in board if model._available(p) and p["id"] not in exclude and p["id"] not in fixed.values()]
            if hasattr(model, "_keep_qbs"):
                keep = model._keep_qbs(pool, current)
                new = LU.best_lineup(SLOTS, pool, lambda p: model._score(p, current, keep), fixed=fixed)
            else:
                new = LU.best_lineup(SLOTS, pool, lambda p: model._score(p, current), fixed=fixed)
            self.assertEqual(old(board, SLOTS, current, fixed=fixed, exclude=exclude), list(zip(SLOTS, new)))
            # exclude= does the same as leaving them out of the pool.
            wide = [p for p in board if model._available(p)]
            if not hasattr(model, "_keep_qbs"):
                self.assertEqual(LU.best_lineup(SLOTS, wide, lambda p: model._score(p, current), fixed=fixed,
                                                exclude=exclude), new)

    def test_trade_tools_named_lineup(self):
        """trade_tools.lineup_assign breaks ties by id and lists slots in seating order."""
        old = self.legacy("trade_tools", "lineup_assign")
        slots = LU.starting_slots(LEAGUE, skip=("K", "DEF"))
        for players in self.cases(9, positive=True):
            players = sorted((p for p in players if p["pos"] not in ("K", "DEF")), key=lambda p: p["id"])
            for p in players[::3]:
                p["v"] = 7.0                                   # ties
            total, rows = old([(p["id"], p["pos"], p["v"]) for p in players], slots, Points.REPL)
            new_total, new_rows = LU.lineup_points(slots, players, value, replacement=Points.REPL)
            self.assertEqual(total, new_total)                 # the same float: added in the same order
            self.assertEqual(rows, [new_rows[j] for j in LU.fill_order(slots)])

    def test_bid_value(self):
        old = self.legacy("bid_value", "best_lineup")
        for players in self.cases(1):
            pts = {p["id"]: p["v"] for p in players}
            total, assign = old(players, SLOTS, pts)
            # The hot-loop form (34,800 calls a board): the inventory's row L6.
            good = [p for p in players if (pts.get(p["id"]) or 0) > 0]
            new_total, picks = LU.pick_total(SLOTS, [p["pos"] for p in good], [pts[p["id"]] for p in good])
            self.assertEqual(assign, {j: good[i]["id"] if i >= 0 else None for j, i in enumerate(picks)})
            self.assertEqual(total, new_total)                 # the same float
            self.assertEqual([assign[j] for j in range(len(SLOTS))], LU.best_lineup(SLOTS, players, pts, above=0))

    def test_future(self):
        old = self.legacy("future", "best_lineup")
        for players in self.cases(2):
            pool = [{"id": p["id"], "pos": p["pos"], "proj": p["v"], "name": p["id"]} for p in players]
            lu, _ = old(SLOTS, pool)
            self.assertEqual([x["id"] for x in lu], LU.best_lineup(SLOTS, pool, lambda q: q["proj"], above=0))

    def test_wrap(self):
        old = self.legacy("wrap", "best_lineup")
        for players in self.cases(3):
            vals, pos = {p["id"]: p["v"] for p in players}, {p["id"]: p["pos"] for p in players}
            ids = [p["id"] for p in players]
            self.assertEqual(old(SLOTS, ids, vals, pos), LU.best_lineup(SLOTS, ids, vals, pos=pos))

    def test_grade_ledger_same_points(self):
        """Its copy returns the starters best first, not by slot: the same set of players."""
        old = self.legacy("grade_ledger", "best_lineup")
        for players in self.cases(4):
            pool = {p["id"]: (p["pos"], p["v"]) for p in players}
            vals = {p["id"]: p["v"] for p in players}
            new = LU.best_lineup(SLOTS, players, vals)
            self.assertEqual(sorted(old(pool, SLOTS)), sorted(i for i in new if i))

    def test_trades_points_with_replacement(self):
        old = self.legacy("trades", "lineup_points")
        slots = LU.starting_slots(LEAGUE, skip=("K", "DEF"))
        repl = Points.REPL
        floors = LU.slot_floors(slots, repl)
        for players in self.cases(5, positive=True):
            players = [p for p in players if p["pos"] not in ("K", "DEF")]
            cands = [(p["pos"], p["v"]) for p in players]
            new = LU.best_total(slots, [p["pos"] for p in players], [p["v"] for p in players], floors=floors)
            self.assertEqual(old(cands, slots, repl), new)     # the same float

    def test_league_sim_selection(self):
        """league_sim.best_lineup with its moments stubbed to the value: the same starters."""
        try:
            import league_sim as LS
        except Exception as e:  # noqa: BLE001
            self.skipTest(f"league_sim not importable here: {e}")
        if not hasattr(LS, "SLOT_ELIGIBLE"):
            self.skipTest("league_sim's own fill is gone: migrated")
        keep = LS.player_moments
        LS.player_moments = lambda pos, proj, p_play, params, dnp_factor=1.0: (proj, 1.0)
        try:
            for players in self.cases(6):
                roster = [{"id": p["id"], "pos": p["pos"], "team": "T", "proj": p["v"]} for p in players]
                old = [p["id"] for p, _, _ in LS.best_lineup(roster, SLOTS, 1, {}, 1, {})]
                cand = [p for p in players if p["v"] > 0]
                picks = LU.pick(SLOTS, [p["pos"] for p in cand], [p["v"] for p in cand])
                new = [cand[picks[j]]["id"] for j in LU.fill_order(SLOTS) if picks[j] >= 0]
                self.assertEqual(old, new)
        finally:
            LS.player_moments = keep


if __name__ == "__main__":
    unittest.main()
