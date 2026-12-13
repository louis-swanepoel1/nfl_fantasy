"""Offline tests for Phase 2, round B: This week, the sims and suggestions call the one lineup
module (scripts/lineup.py, LU) and the one status table (scripts/status.py, AV).
reports/lineup_status_inventory.md, section 5, names each row (L.. lineups, S.. statuses).

A row the map calls "Changes" has a test here that fails on the rule it replaced. A row it calls
"Unchanged" is checked against the fill each module used to carry, kept here as `greedy`. No network.
"""
import random
import re
import sys
import unittest
from datetime import datetime, timezone
from itertools import permutations
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import fixtures  # noqa: E402
import league_sim as LS  # noqa: E402
import lineup as LU  # noqa: E402
import model  # noqa: E402
import sim  # noqa: E402
import status as AV  # noqa: E402
import suggestions as SG  # noqa: E402
from test_suggestions import board as sg_board  # noqa: E402
from test_league_sim import SETTINGS, TEAMS, round_robin  # noqa: E402
from test_sim import PARAMS  # noqa: E402  (synthetic fitted distributions)
from test_suggestions import bye_item, in_memory, pl  # noqa: E402

SLOTS = ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF"]
POSITIONS = ("QB", "RB", "WR", "TE", "K", "DEF")
# Statuses some of the old lists missed: all are ruled out now, everywhere.
NEWLY_OUT = ("NFI", "NA", "DNR", "COV", "Suspended")
RULED_OUT = ("Out", "IR", "PUP", "Sus") + NEWLY_OUT
# The slot table model.py and league_sim.py each carried, and the fill they each ran on it: slots
# sorted by how few positions they take, each taking the best eligible player left.
TABLE = {"QB": {"QB"}, "RB": {"RB"}, "WR": {"WR"}, "TE": {"TE"}, "K": {"K"}, "DEF": {"DEF"},
         "FLEX": {"RB", "WR", "TE"}, "WRRB_FLEX": {"RB", "WR"}, "REC_FLEX": {"WR", "TE"},
         "SUPER_FLEX": {"QB", "RB", "WR", "TE"}}
MY_SCRIPTS = ("model.py", "sim.py", "league_sim.py", "suggestions.py")
OLD_LISTS = re.compile(r"SOFT_OUT|UNAVAILABLE|OUT_STATUSES|LONG_OUT|SEASON_OUT|LIVE_IR|SLEEPER_OUT|WEEK_OUT|"
                       r"SLOT_ELIGIBLE|\bELIG\b|FLEX_SLOTS|DEFAULT_SLOTS|LINEUP_MIN")


def greedy(slots, cands, fixed=None):
    """The fill being replaced. cands: [(id, pos, value)] in roster order. -> [id or None per slot]."""
    fixed = fixed or {}
    pool = sorted((c for c in cands if c[0] not in fixed.values()), key=lambda c: -c[2])
    assign, used = dict(fixed), set(fixed.values())
    for i in sorted(range(len(slots)), key=lambda i: len(TABLE.get(slots[i], ()))):
        if i in assign:
            continue
        pick = next((c for c in pool if c[1] in TABLE.get(slots[i], ()) and c[0] not in used), None)
        assign[i] = pick[0] if pick else None
        if pick:
            used.add(pick[0])
    return [assign[i] for i in range(len(slots))]


KO = datetime(2026, 11, 29, 18, 0, tzinfo=timezone.utc)


def card(pid, pos, pts, status=None, **kw):
    """A board player as model._fill, model._available and the late-swap planner read him."""
    return {"id": pid, "name": pid.title(), "pos": pos, "exp_pts": pts, "bye": False, "on_ir": False,
            "injury": {"status": status}, "matrix": {"x": 1}, "_ko": KO, "kickoff_utc": "2026-11-29T18:00:00Z",
            "kickoff_sast": "Sun 29 Nov 20:00", "weekday_et": "Sunday", "game_id": "g", **kw}


# ---------------------------------------------------------------------------
# No private lists left (acceptance 5) and the two names kept for other files
# ---------------------------------------------------------------------------
class OneTableOneRule(unittest.TestCase):
    ALIASES: dict = {}     # model.UNAVAILABLE and model.SLOT_ELIGIBLE went with the second wave

    def test_no_status_list_or_slot_table_of_their_own(self):
        """The four modules keep no status list, slot table or fill of their own: no line uses
        the old names (the two aliases model.py kept went once nothing read them)."""
        for fname in MY_SCRIPTS:
            hits = [l.strip() for l in (ROOT / "scripts" / fname).read_text().splitlines() if OLD_LISTS.search(l)]
            allowed = self.ALIASES.get(fname, [])
            self.assertEqual(len(hits), len(allowed), f"{fname}: {hits}")
            for line, want in zip(hits, allowed):
                self.assertTrue(line.startswith(want), f"{fname}: {line}")

    def test_the_aliases_are_gone(self):
        """Nothing reads model.UNAVAILABLE or model.SLOT_ELIGIBLE: ask status.py (AV) and
        lineup.py (LU) instead."""
        for name in ("UNAVAILABLE", "SLOT_ELIGIBLE"):
            self.assertFalse(hasattr(model, name), f"model.{name} is back")

    def test_the_import_convention(self):
        """Always `import lineup as LU` and `import status as AV`: the bare names are locals in
        these very functions (inventory 5.0)."""
        for fname in MY_SCRIPTS:
            text = (ROOT / "scripts" / fname).read_text()
            self.assertIn("import status as AV\n", text, fname)
            self.assertIsNone(re.search(r"^\s*(import (status|lineup)\s*$|from (status|lineup) import)", text, re.M), fname)
            if fname != "sim.py":
                self.assertIn("import lineup as LU\n", text, fname)


# ---------------------------------------------------------------------------
# Lineups: the same players as the old fill on nested slots (L1, L2, L4a, L5, L9), better elsewhere
# ---------------------------------------------------------------------------
class SameLineupAsTheOldFill(unittest.TestCase):
    def rosters(self, seed, n=200):
        rng = random.Random(seed)
        for _ in range(n):
            yield rng, [(f"p{i}", rng.choice(POSITIONS), rng.choice([round(rng.uniform(-2, 25), 1), 7.0, 0.0]))
                        for i in range(rng.randint(0, 16))]

    def test_this_weeks_lineup_with_locks(self):
        """model._fill (L4a): the old greedy fill on the same pool and scores, with locked slots,
        excluded players, ties, players worth nothing and QBs our model has no value for."""
        for rng, roster in self.rosters(11):
            players = [card(i, pos, rng.choice([v, v, None]), rng.choice([None, None, "Questionable", "Doubtful", "Out"]),
                            bye=rng.random() < 0.1, on_ir=rng.random() < 0.05,
                            matrix=None if pos == "QB" and rng.random() < 0.4 else {"x": 1}) for i, pos, v in roster]
            current = {p["id"] for p in players if rng.random() < 0.5}
            fixed, exclude = {}, set()
            if players and rng.random() < 0.5:
                q = rng.choice(players)
                fixed[rng.choice(LU.slots_for(q["pos"], SLOTS))] = q["id"]
                exclude = {p["id"] for p in players if rng.random() < 0.15} - {q["id"]}
            pool = [p for p in players if model._available(p) and p["id"] not in exclude and p["id"] not in fixed.values()]
            keep = model._keep_qbs(pool, current)
            want = greedy(SLOTS, [(p["id"], p["pos"], model._score(p, current, keep)) for p in pool], fixed)
            self.assertEqual(model._fill(players, SLOTS, current, fixed=fixed, exclude=exclude), list(zip(SLOTS, want)))

    def test_league_odds_lineup_in_seating_order(self):
        """league_sim.best_lineup (L9): the same players in the same order (team_dist sums in it)."""
        keep = LS.player_moments
        LS.player_moments = lambda pos, proj, p_play, params, dnp_factor=1.0: (proj * p_play, 1.0)
        try:
            for rng, roster in self.rosters(12):
                players = [{"id": i, "pos": pos, "team": rng.choice(["T", "U", None]), "proj": v, "p_play": 1.0}
                           for i, pos, v in roster]
                byes = {"U": {13}}
                for week in (12, 13):
                    cand = [(p["id"], p["pos"], p["proj"]) for p in players
                            if p["team"] is not None and not (p["team"] == "U" and week == 13) and p["proj"] > 0]
                    ids = greedy(SLOTS, cand)
                    order = sorted(range(len(SLOTS)), key=lambda i: len(TABLE[SLOTS[i]]))
                    want = [ids[i] for i in order if ids[i] is not None]
                    got = LS.best_lineup(players, SLOTS, week, byes, 12, {})
                    self.assertEqual([p["id"] for p, _, _ in got], want)
        finally:
            LS.player_moments = keep

    def test_slots_that_are_not_nested_get_the_best_lineup(self):
        """WRRB_FLEX beside REC_FLEX: the old fill put the WR in the first flex and scored 11;
        the best lineup is the RB there and the WR in REC_FLEX, 19 (inventory 2.4, case 1)."""
        slots = ["WRRB_FLEX", "REC_FLEX"]
        players = [card("wr", "WR", 10.0), card("rb", "RB", 9.0), card("te", "TE", 1.0)]
        self.assertEqual(greedy(slots, [(p["id"], p["pos"], p["exp_pts"]) for p in players]), ["wr", "te"])   # the old 11
        self.assertEqual(model._fill(players, slots, set()), [("WRRB_FLEX", "rb"), ("REC_FLEX", "wr")])
        keep = LS.player_moments
        LS.player_moments = lambda pos, proj, p_play, params, dnp_factor=1.0: (proj, 1.0)
        try:
            roster = [{"id": p["id"], "pos": p["pos"], "team": "T", "proj": p["exp_pts"]} for p in players]
            self.assertEqual(sum(m for _, m, _ in LS.best_lineup(roster, slots, 1, {}, 1, {})), 19.0)
        finally:
            LS.player_moments = keep

    def test_late_swap_needs_a_slot_both_can_start_in(self):
        """model._swap_plan (L5): the backup comes in through a slot both he and the questionable
        player may start in, by the league's slots."""
        q = card("q", "WR", 12.0, "Questionable")
        te, wr = card("te2", "TE", 9.0), card("wr2", "WR", 8.0)
        for slots, backup in ((["WR"], "wr2"), (["FLEX"], "te2"), (["REC_FLEX"], "te2"), (["WRRB_FLEX"], "wr2")):
            players = [q, te, wr]
            by_id = {p["id"]: p for p in players}
            plan = model._swap_plan(q, players, slots, {"q"}, [(slots[0], "q")], {}, set(), by_id)
            self.assertEqual(plan["option"]["b"]["id"], backup, slots)

    def test_a_taxi_spot_is_not_a_starting_slot_in_league_odds(self):
        """L2: league odds draw every lineup on lineup.starting_slots: no bench, IR or taxi spot.
        (This week's lineup: RuledOutOnTheBoard.test_the_taxi_spot_is_no_lineup_slot.)"""
        ps = [("QB", "KC", 20), ("RB", "DAL", 12), ("WR", "SF", 13), ("WR", "DEN", 11), ("TE", "LA", 9),
              ("RB", "MIA", 9), ("WR", "NYJ", 7), ("K", "KC", 8), ("DEF", "SF", 7)]
        rosters, values, sp = [], {}, {}
        for t in TEAMS:
            ids = [f"{t}-{k}" for k in range(len(ps))]
            for pid, (pos, team, v) in zip(ids, ps):
                values[pid], sp[pid] = {"healthy": float(v), "p_play": 1.0}, {"position": pos, "team": team}
            rosters.append({"roster_id": t, "players": ids})
        mw = {w: [{"roster_id": x, "matchup_id": k + 1, "points": 100.0 if w < 12 else 0.0}
                  for k, pair in enumerate(round_robin(w)) for x in pair] for w in range(1, 15)}
        league = {"settings": SETTINGS, "roster_positions": SLOTS + ["BN", "BN", "IR", "TAXI", "TAXI"]}
        seen, real = [], LS.team_dist

        def spy(players, slots, *a, **k):
            seen.append(list(slots))
            return real(players, slots, *a, **k)
        with mock.patch.object(LS, "team_dist", spy):
            self.assertIsNotNone(LS.league_block(league, mw, values, sp, {}, 12, 11, rosters, params=PARAMS, n=50))
        self.assertTrue(seen)
        self.assertTrue(all(s == SLOTS for s in seen), seen[0])

    def test_a_slot_code_nobody_listed_takes_its_own_position(self):
        """lineup.eligible: an unlisted code (an IDP slot such as "LB") seats a player of that
        position, in this week's lineup, league odds and the bye cover alike. The tables these
        modules carried left such a slot empty. No effect on this league (it has none)."""
        lb, wr = card("lb", "LB", 5.0), card("wr", "WR", 9.0)
        self.assertEqual(model._fill([wr, lb], ["WR", "LB"], set()), [("WR", "wr"), ("LB", "lb")])
        self.assertEqual(greedy(["WR", "LB"], [("wr", "WR", 9.0), ("lb", "LB", 5.0)]), ["wr", None])   # the old tables
        roster = [{"id": p["id"], "pos": p["pos"], "team": "T", "proj": p["exp_pts"]} for p in (wr, lb)]
        with mock.patch.object(LS, "player_moments", lambda pos, proj, p_play, params, dnp_factor=1.0: (proj, 1.0)):
            self.assertEqual([p["id"] for p, _, _ in LS.best_lineup(roster, ["WR", "LB"], 1, {}, 1, {})], ["wr", "lb"])
        self.assertTrue(SG.covers([("LB", {"id": "x", "pos": "LB"})], "x", "LB"))


# ---------------------------------------------------------------------------
# Statuses on the board (S10-S14): one built fixture board with an NFI player and a taxi spot
# ---------------------------------------------------------------------------
class RuledOutOnTheBoard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        inp = fixtures.inputs()
        # Quest (WR, BBB) starts in Sleeper; here he is on the non-football-injury list (hamstring).
        inp.sleeper_players["6"].update(injury_status="NFI", injury_body_part="Hamstring")
        inp.league["roster_positions"] = inp.league["roster_positions"] + ["TAXI"]
        cls.b = model.build_board(inp)
        cls.p = {p["id"]: p for p in cls.b["players"]}

    def test_an_nfi_player_leaves_the_lineup_pool(self):                       # S10
        self.assertEqual(self.p["6"]["suggested"], "bench")
        self.assertNotIn("6", [l["player_id"] for l in self.b["lineup"]])
        for st in AV.STATUS:
            self.assertEqual(model._available(card("x", "WR", 9.0, st)), not AV.expected_out(st), st)
        for st in RULED_OUT + ("Doubtful",):
            self.assertFalse(model._available(card("x", "WR", 9.0, st)), st)
        for st in (None, "Questionable", "Probable"):
            self.assertTrue(model._available(card("x", "WR", 9.0, st)), st)

    def test_he_is_flagged_high_without_the_reaggravation_note(self):           # S11
        flags = {f["code"]: f for f in self.p["6"]["flags"]}
        self.assertEqual(flags["injury"]["level"], "high")
        self.assertNotIn("reaggravation", flags)                                # ruled out: he can't sit after warmups
        self.assertNotIn("check inactives", flags["injury"]["text"])            # nor is there anything to wait for

    def test_the_taxi_spot_is_no_lineup_slot(self):                             # L2
        self.assertEqual([l["slot"] for l in self.b["lineup"]], SLOTS)

    def test_no_late_swap_is_planned_for_him(self):                             # S14: only a questionable player
        self.assertNotIn("6", [s["player_id"] for s in self.b["late_swap"]])

    def test_an_unlisted_status_counts_as_questionable(self):                   # S14
        """A string the table doesn't have is in doubt (check news), so he gets a late-swap plan."""
        def plans(status):
            players = [card("q", "WR", 12.0, status), card("b", "WR", 8.0)]
            entries, _ = model._late_swaps(players, ["WR"], [("WR", "q")], ["q"], KO)
            return [(e["player_id"], e["backup"]["player_id"]) for e in entries]
        self.assertEqual(plans("Questionable"), [("q", "b")])
        self.assertEqual(plans("Day-To-Day"), [("q", "b")])
        self.assertEqual(plans(None), [])
        # ... and never serves as someone else's backup.
        players = [card("q", "WR", 12.0, "Questionable"), card("b", "WR", 8.0, "Day-To-Day")]
        entries, _ = model._late_swaps(players, ["WR"], [("WR", "q")], ["q"], KO)
        self.assertEqual([(e["player_id"], e["backup"]) for e in entries if e["player_id"] == "q"], [("q", None)])


class UnlistedStatusOnTheBoard(unittest.TestCase):
    """A status string the table doesn't have ("Day-To-Day") is in doubt everywhere on the board:
    ranked on his healthy role, "check inactives", a late swap, and never called Questionable."""
    @classmethod
    def setUpClass(cls):
        def build(status):
            inp = fixtures.inputs()
            inp.sleeper_players["6"].update(injury_status=status, injury_body_part="Hamstring")
            return model.build_board(inp)
        cls.b, cls.q = build("Day-To-Day"), build("Questionable")

    def flag(self, b):
        return next(f for f in next(p for p in b["players"] if p["id"] == "6")["flags"] if f["code"] == "injury")

    def test_he_gets_the_check_inactives_note(self):
        note = ". Ranked on his healthy role; check inactives 90 min before kickoff"
        self.assertEqual(self.flag(self.q), {"code": "injury", "level": "medium", "text": "Questionable (Hamstring)" + note})
        self.assertEqual(self.flag(self.b), {"code": "injury", "level": "medium", "text": "Day-To-Day (Hamstring)" + note})

    def test_his_late_swap_does_not_call_him_questionable(self):
        self.assertEqual([s["player_id"] for s in self.b["late_swap"]], ["6"])
        self.assertEqual([s["backup"] for s in self.b["late_swap"]], [s["backup"] for s in self.q["late_swap"]])
        swap = lambda b: next(x for x in b["suggestions"]["week"] if x["kind"] == "late_swap")  # noqa: E731
        self.assertEqual(swap(self.q)["text"], "Questionable Foxtrot: Hotel is your late swap")
        self.assertEqual(swap(self.b)["text"], "Foxtrot in doubt: Hotel is your late swap")
        # The why is the card's two sentences; the listing as written joins the first (suggestions._listed).
        first, rest = swap(self.q)["why"].split(". ", 1)
        self.assertEqual(first, "Start Foxtrot at WR")
        self.assertEqual(swap(self.b)["why"], f"{first} (listed 'Day-To-Day': check news). {rest}")


class TeammatesOut(unittest.TestCase):
    def test_unavailable_names_read_both_sleeper_fields(self):                  # S12
        sps = {"1": {"full_name": "Nfi List", "injury_status": "NFI", "status": "Active"},
               "2": {"full_name": "Squad Man", "injury_status": None, "status": "Practice Squad"},
               "3": {"full_name": "Pup Roster", "injury_status": None, "status": "Physically Unable to Perform"},
               "4": {"full_name": "Nfi Roster", "injury_status": None, "status": "Non Football Injury"},
               "5": {"full_name": "Old Inactive", "injury_status": None, "status": "Inactive"},
               "6": {"full_name": "Old Reserve", "injury_status": "IR", "status": "Injured Reserve"},
               "7": {"full_name": "Fit Fine", "injury_status": None, "status": "Active"},
               "8": {"full_name": "Quest Able", "injury_status": "Questionable", "status": "Active"},
               "9": {"full_name": "Doubt Ful", "injury_status": "Doubtful", "status": "Active"},
               "10": {"full_name": "Other Team", "injury_status": "Out", "status": "Active", "team": "BBB"}}
        for sp in sps.values():
            sp.setdefault("team", "AAA")
        inp = SimpleNamespace(injury_source="sleeper", week=12, sleeper_players=sps, injuries=[
            {"week": "12", "team": "AAA", "report_status": "Out", "full_name": "Report Out"},
            {"week": "12", "team": "AAA", "report_status": "Doubtful", "full_name": "Report Doubt"},
            {"week": "11", "team": "AAA", "report_status": "Out", "full_name": "Last Week"}])
        want = {model.norm_name(n) for n in ("Nfi List", "Squad Man", "Pup Roster", "Nfi Roster", "Old Inactive",
                                             "Old Reserve", "Report Out")}
        self.assertEqual(model._unavailable_names(inp, "AAA"), want)

    def test_rule3_out_now_is_the_one_definition(self):                         # S13
        ids = {str(i): f"g{i}" for i in range(20)}
        statuses = dict(enumerate(RULED_OUT + ("Doubtful", "Questionable", None, "Day-To-Day", "Probable")))
        live = SimpleNamespace(injury_source="sleeper", id_map=ids, injuries=[], week=12,
                               sleeper_players={str(i): {"injury_status": st} for i, st in statuses.items()})
        got = model.out_now_from_statuses(live, SimpleNamespace())
        self.assertEqual(got, {f"g{i}" for i, st in statuses.items() if AV.expected_out(st)})
        self.assertEqual(got, {f"g{i}" for i in range(len(RULED_OUT) + 1)})      # every ruled-out status, and Doubtful
        # Traded or released since his last game: gone for good (the `gone` argument), whatever his status.
        bt = {("AAA", 9): [{"player_id": "g1"}, {"player_id": "g10"}, {"player_id": "g11"}, {"player_id": "g12"}]}
        live.sleeper_players = {"1": {"team": "AAA"}, "10": {"team": "BBB", "injury_status": "Questionable"},
                                "11": {"team": None}, "12": {"team": "AAA", "injury_status": "Questionable"}}
        self.assertEqual(model.out_now_from_statuses(live, SimpleNamespace(by_team_week=bt)), {"g10", "g11"})
        # A replay reads the week's report, as before: Out and Doubtful.
        rep = SimpleNamespace(injury_source="nflverse", sleeper_players={"1": {"injury_status": "NFI"}}, week=11,
                              injuries=[{"week": "11", "report_status": "Out", "gsis_id": "a"},
                                        {"week": "11", "report_status": "Doubtful", "gsis_id": "d"},
                                        {"week": "11", "report_status": "Questionable", "gsis_id": "b"},
                                        {"week": "11", "report_status": "Out", "gsis_id": ""},
                                        {"week": "10", "report_status": "Out", "gsis_id": "c"}])
        self.assertEqual(model.out_now_from_statuses(rep, SimpleNamespace()), {"a", "d"})


class QuarterbackRows(unittest.TestCase):
    def test_backup_row_reads_any_ruled_out_status(self):                       # S8b
        for st in RULED_OUT + ("Doubtful", "IR (off report)", "Out (Coach's Decision)"):
            self.assertTrue(model._qb_backup_row({"status": st}), st)
        for st in (None, "Questionable", "Note"):
            self.assertFalse(model._qb_backup_row({"status": st}), st)
        self.assertTrue(model._qb_backup_row({"status": None, "factors": [{"factor": "qb_backup"}]}))
        self.assertFalse(model._qb_backup_row(None))

    def test_out_starter_reads_any_ruled_out_status(self):                      # S8a
        """A QB the context lists NFI (or NA, DNR, COV, once the context stores them: row S7) who
        would start if healthy is an out starter, like one listed Out."""
        import qb_context as QC

        def ask(status):
            qc = SimpleNamespace(status={(2026, 12, "g"): status} if status else {},
                                 _expected_starter=lambda team, s, w: ("g", "depth chart"),
                                 team_history=lambda team, s, w, n: [])
            with mock.patch.object(QC, "context_for", lambda U: qc):
                out = model.qb_out_starter(None, 2026, 12, "g", "AAA")
            self.assertEqual(qc.status.get((2026, 12, "g")), status)            # his status is put back
            return out
        for st in RULED_OUT + ("Doubtful",):
            self.assertTrue(ask(st), st)
        for st in (None, "Questionable"):
            self.assertFalse(ask(st), st)

    def test_out_starter_looks_past_the_games_he_was_ruled_out_for(self):       # S8a, the look-back
        """Out now, and a dated depth chart has dropped him behind the fill-in. He is still the
        starter when healthy if he was the expected starter for the team's last game he wasn't
        ruled out for: Week 11 is skipped whatever the listing that kept him out, Week 10 answers."""
        import qb_context as QC

        def ask(week11):
            qc = SimpleNamespace(
                status={(2026, 12, "g"): "Out", (2026, 11, "g"): week11},
                _expected_starter=lambda team, s, w: ("fill", "depth chart"),
                team_history=lambda team, s, w, n: [(2026, 11), (2026, 10)],
                expected_starter=lambda team, s, w: ("g", "depth chart") if w == 10 else ("fill", "injury report"))
            with mock.patch.object(QC, "context_for", lambda U: qc):
                return model.qb_out_starter(None, 2026, 12, "g", "AAA")
        for st in RULED_OUT + ("Doubtful",):
            self.assertTrue(ask(st), st)
        # Available in Week 11 and not the starter then: a backup who is out now.
        for st in (None, "Questionable"):
            self.assertFalse(ask(st), st)


# ---------------------------------------------------------------------------
# The sims (S15, S16)
# ---------------------------------------------------------------------------
class RuledOutInTheSims(unittest.TestCase):
    def setUp(self):
        self.P = sim.load_params()
        if not self.P.get("marginals"):
            self.skipTest("data/sim_params.json not built")

    def test_board_player_without_a_chance_of_playing(self):                    # S15, sim.board_player
        p = {"id": "x", "pos": "WR", "team": "KC", "opp": "BUF", "mean_pts": 12.0, "injury": {"status": None}}
        self.assertEqual(sim.board_player(p)["p_play"], 1.0)
        for st in RULED_OUT:
            self.assertEqual(sim.board_player({**p, "injury": {"status": st}})["p_play"], 0.0, st)
        for st in ("Questionable", "Doubtful"):                                 # in doubt, not ruled out
            self.assertEqual(sim.board_player({**p, "injury": {"status": st}})["p_play"], 1.0, st)

    def test_board_player_ruled_out_after_kickoff(self):
        live = {"id": "x", "pos": "WR", "team": "KC", "opp": "BUF", "mean_pts": 12.0, "p_play": 1.0,
                "kickoff_utc": "2026-11-30T18:00:00Z", "game_state": "live", "actual_pts": 6.0}
        now = "2026-11-30T19:45:00Z"
        self.assertEqual(sim.board_player({**live, "injury": {"status": None}}, now)["p_play"], 1.0)
        for st in RULED_OUT:
            self.assertEqual(sim.board_player({**live, "injury": {"status": st}}, now)["p_play"], 0.0, st)

    def matchup(self, status, kickoffs=None):
        board = {"team": {"roster_id": 1}, "generated_at": "2026-11-30T15:32:30Z",   # half of sim.PROGRESS_HOURS (3 h 05) into PHI-DAL
                 "players": [{"id": "0", "pos": "WR", "team": "KC", "opp": "BUF", "mean_pts": 12.0, "p_play": 1.0,
                              "kickoff_utc": "2026-11-30T18:00:00Z", "injury": {"status": None}}],
                 "lineup": [{"slot": "WR", "player_id": "0"}]}
        sp = {"100": {"position": "QB", "team": "PHI"},
              "101": {"position": "RB", "team": "DAL", "injury_status": status},      # no matrix value: his fallback
              "102": {"position": "WR", "team": "DAL", "injury_status": status}}      # valued, healthy in the matrix
        values = {"100": {"healthy": 20.0, "p_play": 1.0}, "102": {"healthy": 10.0, "p_play": 1.0}}
        matchups = [{"roster_id": 1, "matchup_id": 1, "starters": ["0"], "players_points": {}},
                    {"roster_id": 2, "matchup_id": 1, "starters": ["100", "101", "102"],
                     "players_points": {"102": 4.0, "101": 3.0}}]
        sched = {"KC": "BUF", "BUF": "KC", "PHI": "DAL", "DAL": "PHI"}
        return sim.matchup_block(board, matchups, values, sp, team_opp=sched, params=self.P, n=20000,
                                 fallback={"101": 15.0}, kickoffs=kickoffs)

    def test_matchup_opponent_starters(self):                                   # S15, sim.matchup_block
        qb = sim.player_range("QB", 20.0, 1.0, self.P)["mean"]
        rb = sim.player_range("RB", 15.0, 1.0, self.P)["mean"]
        f = self.P["lineup_dnp_factor"]             # the share of ruled-out starters a manager still starts
        healthy, out = self.matchup(None)["their_mean"], self.matchup("Out")["their_mean"]
        # Before kickoff the unvalued starter who is out counts only that share short of a healthy one
        # (the valued one keeps the matrix's chance).
        self.assertAlmostEqual(healthy - out, f * rb, delta=0.3)
        self.assertGreater(healthy - out, 0.5)
        kos = {"PHI": "2026-11-30T14:00:00Z", "DAL": "2026-11-30T14:00:00Z", "KC": "2026-11-30T18:00:00Z"}
        for st in RULED_OUT:
            self.assertEqual(self.matchup(st)["their_mean"], out, st)            # the same draw, so the same number
            # PHI-DAL under way (half played): both are locked and ruled out, so only their points so far.
            self.assertAlmostEqual(self.matchup(st, kos)["their_mean"], 0.5 * qb + 4.0 + 3.0, delta=0.5, msg=st)
        self.assertGreater(self.matchup(None, kos)["their_mean"], 0.5 * qb + 4.0 + 3.0 + 5.0)   # healthy: more to come

    def test_league_odds_starter_ruled_out_in_a_game_under_way(self):           # S15, league_sim.live_dist
        by_id = {"a": {"id": "a", "pos": "WR", "team": "CHI", "proj": 12.0, "p_play": 1.0},
                 "b": {"id": "b", "pos": "RB", "team": "PHI", "proj": 15.0, "p_play": 1.0}}
        m = {"starters": ["a", "b"], "players_points": {"a": 10.0, "b": 22.0}}
        for st in RULED_OUT:
            sp = {"b": {"position": "RB", "team": "PHI", "injury_status": st}}
            self.assertEqual(LS.live_dist(m, by_id, {"CHI"}, self.P, sp, started={"PHI": 0.4})[0], 32.0, st)
        healthy = LS.live_dist(m, by_id, {"CHI"}, self.P, {"b": {"position": "RB", "team": "PHI"}}, started={"PHI": 0.4})[0]
        self.assertGreater(healthy, 33.0)                                       # still playing: more to come

    def test_later_weeks_count_half_for_anyone_expected_out(self):              # S16, league_sim.week_play_prob
        for st in RULED_OUT + ("Doubtful", "IR (off report)"):
            self.assertEqual(LS.week_play_prob({"status": st, "p_play": 1.0}, 13, 12), 0.5, st)
            self.assertEqual(LS.week_play_prob({"status": st, "p_play": 0.8}, 12, 12), 0.8, st)   # this week: the report's chance
        for st in (None, "Questionable", "Probable"):
            self.assertEqual(LS.week_play_prob({"status": st, "p_play": 0.6}, 13, 12), 1.0, st)
        self.assertEqual(LS.week_play_prob({"status": None, "p_play": 0.2}, 13, 12), 0.5)        # off the report, missing games
        # The answer per status string is remembered (a hot loop): always the table's, for any value.
        for st in list(AV.STATUS) + ["out", "OUT", "Out (Coach's Decision)", "Day-To-Day", "", None, 0, 1, True, 2.5,
                                     ["Out"], {"a": 1}, ("Out",)]:
            for _ in range(2):
                self.assertEqual(LS.week_play_prob({"status": st, "p_play": 1.0}, 13, 12),
                                 0.5 if AV.expected_out(st) else 1.0, repr(st))


# ---------------------------------------------------------------------------
# Suggestions (L16, L17, S31) and the bye cover
# ---------------------------------------------------------------------------
class LineupLine(unittest.TestCase):
    def benched(self, status):
        """Sleeper starts Smith in a flex; our lineup has Etienne there instead."""
        b = sg_board()
        next(p for p in b["players"] if p["id"] == "fx1")["injury"]["status"] = status
        next(l for l in b["lineup"] if l["player_id"] == "fx1")["player_id"] = "bn1"
        return SG.week_lineup(b)[0]

    def test_is_out_for_every_status_that_keeps_him_out(self):                  # S31
        for st in RULED_OUT + ("Doubtful",):
            x = self.benched(st)
            self.assertEqual(x["text"], "Start Etienne at FLEX; bench Smith")
            self.assertIn(". Smith is out.", x["why"], st)
        for st in (None, "Questionable"):
            self.assertNotIn("is out", self.benched(st)["why"], st)

    def test_no_close_note_against_a_player_who_is_out(self):                   # S31's contradiction
        """"Smith is out. Close: Etienne over Smith, so check news" said two things at once."""
        for st in RULED_OUT + ("Doubtful",):
            why = self.benched(st)["why"]
            self.assertTrue(why.endswith(". Smith is out."), (st, why))
            self.assertNotIn("close", why, st)
        for st in (None, "Questionable", "Day-To-Day"):                         # in doubt or fit: still a close call
            self.assertIn("Etienne over Smith is close; check news before the lock", self.benched(st)["why"], st)

    def test_players_level_on_projection_are_named_in_board_order(self):
        """Ties (several at 0.0) were named in set order, which changes from one run to the next
        for text ids: two builds of one board could print different lines."""
        def line(ids):
            names = dict(zip(ids, ("One", "Two", "Three", "Four")))
            mine, ours = ids[:2], ids[2:]                                       # set in Sleeper; our lineup
            order = [ids[1], ids[3], ids[0], ids[2]]                            # the board's order
            b = {"players": [pl(i, f"Wr {names[i]}", "WR", "WR" if i in mine else "BN", 0.0) for i in order],
                 "lineup": [{"slot": "WR", "player_id": i} for i in ours]}
            x = SG.week_lineup(b)[0]
            return x["text"], x["players"], [str(i) for i in order]
        for ids in ([1, 2, 3, 4], [4, 3, 2, 1], ["a", "b", "c", "d"], ["9001", "17", "4046", "AAA"]):
            text, players, order = line(ids)
            self.assertEqual(text, "Start Four at WR and Three at WR; bench Two and One")
            self.assertEqual(players, [order[1], order[3], order[0], order[2]])

    def test_late_swap_says_questionable_only_for_that_listing(self):           # S14 on the page
        def swap(status, backup=True):
            b = sg_board()
            next(p for p in b["players"] if p["id"] == "fx2")["injury"]["status"] = status
            b["late_swap"] = [{"player_id": "fx2", "name": "Ladd McConkey", "in_suggested_lineup": True,
                               "kickoff_sast": "Sun 23:05", "hours_after_first_lock": 3.1, "inactives_sast": "Sun 21:35",
                               **({"backup": {"player_id": "bn2", "name": "Tyler Warren", "slot": "FLEX", "kickoff_sast": "Mon 03:15"}}
                                  if backup else {"backup": None, "text": "No bench player kicks off after Ladd McConkey."})}]
            return SG.week_late_swap(b)[0]
        for st in ("Questionable", "questionable", "Questionable (Knee)", None, ""):
            # No listing: in doubt on his chance alone (status.in_doubt, audit P2), never called Questionable.
            who = "McConkey in doubt" if not st else "Questionable McConkey"
            self.assertEqual(swap(st)["text"], f"{who}: Warren is your late swap", st)
            # The why has the card's shape, never a line of kickoff times: the action, then his numbers.
            self.assertEqual(swap(st)["why"], "If McConkey sits, swap in Warren at FLEX. McConkey 9.7 healthy.", st)
            self.assertEqual(swap(st, backup=False)["text"], f"{who}: no later backup on your bench", st)
        x = swap("Day-To-Day")
        self.assertEqual(x["text"], "McConkey in doubt: Warren is your late swap")
        self.assertEqual(x["why"], "If McConkey sits, swap in Warren at FLEX (listed 'Day-To-Day': check news). McConkey 9.7 healthy.")
        x = swap("Day-To-Day", backup=False)
        self.assertEqual(x["text"], "McConkey in doubt: no later backup on your bench")
        self.assertEqual(x["why"], "Listed 'Day-To-Day', not a status we know: check news. No bench player kicks off after Ladd McConkey.")
        self.assertLessEqual(len(swap("A Very Long Unknown Listing Of Many Words")["text"].split()), SG.MAX_WORDS)

    def test_close_note_pairs_through_a_slot_the_league_has(self):              # L17, week_lineup
        def make(extra_slot):
            b = sg_board()
            next(p for p in b["players"] if p["id"] == "qb")["slot"] = "BN"       # Sleeper has the QB benched
            b["players"].append(pl("rb9", "Bijan Robinson", "RB", "FLEX", 21.5))  # set in Sleeper, not in our lineup
            if extra_slot:
                b["lineup"].append({"slot": extra_slot, "player_id": None})
            return SG.week_lineup(b)[0]["why"]
        self.assertNotIn("close", make(None))                                   # a QB and an RB share no slot here
        self.assertNotIn("close", make("WRRB_FLEX"))
        self.assertIn("Williams over Robinson is close", make("SUPER_FLEX"))

    def test_close_call_only_at_a_slot_he_can_start_in(self):                   # L16, week_close_calls
        # One bench player each time: the line never adds "<him> is next" (owner, 4 Dec 2026).
        def calls(*bench):
            b = sg_board()
            b["players"] = [p for p in b["players"] if p["slot"] != "BN"] + list(bench)
            return [c["text"] for c in SG.week_close_calls(b)]
        # A QB within 10% of the starting QB; he is above every flex starter too, and can't start there.
        self.assertEqual(calls(pl("qb2", "Jayden Daniels", "QB", "BN", 22.0)),
                         ["Close call at QB: start Williams"])
        self.assertEqual(calls(pl("k2", "Chris Boswell", "K", "BN", 8.5)), ["Close call at K: start Bates"])
        # A TE is measured against the weakest starter he could replace: the TE (8.8), then the flexes.
        self.assertEqual(calls(pl("te2", "Brenton Strange", "TE", "BN", 8.0)),
                         ["Close call at TE: start Okonkwo"])
        self.assertEqual(calls(pl("rb2", "Travis Etienne Jr.", "RB", "BN", 9.0)),
                         ["Close call at FLEX: start McConkey"])
        self.assertEqual(calls(pl("rb2", "Travis Etienne Jr.", "RB", "BN", 8.0)), [])   # the TE slot isn't his


class ByeCover(unittest.TestCase):
    NONE = "No bench player can fill his spot that week: look on waivers"

    def with_bench(self, *players, bye=("wr1", 14), make=sg_board):
        b = make()
        b["players"] = [p for p in b["players"] if p["slot"] not in ("BN", "IR")] + list(players)
        b["byes"]["rows"] = [
            {"player_id": p["id"], "name": p["name"], "pos": p["pos"], "starter": p["slot"] not in ("BN", "IR"),
             "cells": [{"week": w, "bye": (p["id"], w) == bye, "opp": "X"} for w in range(12, 18)]} for p in b["players"]]
        return b

    def test_a_quarterbacks_bye_is_not_covered_by_a_back_or_receiver(self):     # L17 (inventory 2.4, case 5)
        bench = [pl("bn1", "Travis Etienne Jr.", "RB", "BN", 11.2), pl("bn2", "Tyler Warren", "TE", "BN", 7.0),
                 pl("bn3", "Jalen Coker", "WR", "BN", 6.0)]
        for make in (sg_board, lambda: in_memory(sg_board())):
            x = bye_item(self.with_bench(*bench, bye=("qb", 13), make=make))
            self.assertEqual(x["text"], "Week 13: cover Williams' bye")
            self.assertEqual((x["why"], x["priority"]), (self.NONE + ".", 1))
        # A second QB covers it; and in a superflex league so does the back, through the SUPER_FLEX slot
        # only when a QB already there can move to the QB slot.
        x = bye_item(self.with_bench(*bench, pl("qb2", "Jayden Daniels", "QB", "BN", 17.6), bye=("qb", 13)))
        self.assertIn("Daniels projects 17.6", x["why"])
        b = self.with_bench(*bench, bye=("qb", 13))
        b["players"].append(pl("qb2", "Jayden Daniels", "QB", "SUPER_FLEX", 17.6))
        b["lineup"].append({"slot": "SUPER_FLEX", "player_id": "qb2"})
        self.assertIn("Etienne projects 11.2", bye_item(b)["why"])
        next(p for p in b["players"] if p["id"] == "qb2")["pos"] = "WR"          # a WR in the SUPER_FLEX: nobody can play QB
        self.assertIn(self.NONE, bye_item(b)["why"])

    def test_a_player_in_the_ir_slot_is_no_cover(self):                         # bye-cover defect 1
        ir = pl("ir", "De'Zhaun Stribling", "WR", "IR", 9.0)                      # eligible, with a number, but on IR
        self.assertIn(self.NONE, bye_item(self.with_bench(ir))["why"])
        flagged = {**pl("ir2", "Jalen Coker", "WR", "BN", 9.0), "on_ir": True}    # the flag alone says so too
        self.assertIn(self.NONE, bye_item(self.with_bench(flagged))["why"])
        x = bye_item(self.with_bench(ir, pl("bn3", "Jalen Coker", "WR", "BN", 6.0)))
        self.assertIn("Coker projects 6.0", x["why"])

    def test_a_fill_in_projected_nothing_is_no_cover(self):                     # bye-cover defect 1
        zero = pl("bn3", "Jalen Coker", "WR", "BN", 6.0, weekly={"13": 6.0, "14": 0.0, "15": 6.0})
        x = bye_item(self.with_bench(zero))
        self.assertEqual((x["why"], x["priority"]), (self.NONE + ".", 1))
        self.assertNotIn("0.0", x["why"])
        missing = pl("bn4", "Xavier Legette", "WR", "BN", 5.0, weekly={"13": 5.0, "14": None})
        self.assertIn(self.NONE, bye_item(self.with_bench(zero, missing))["why"])
        x = bye_item(self.with_bench(zero, pl("bn1", "Travis Etienne Jr.", "RB", "BN", 11.9)))
        self.assertEqual(x["priority"], 2)
        self.assertIn("Etienne projects 11.9", x["why"])

    def test_a_starter_at_a_second_position_never_blocks_a_cover(self):         # bye-cover defect 2
        """Sleeper seats a player by any position he's eligible at; the board knows one. A starter
        whose position can't sit in his slot by our table (a QB listed in a flex) made every
        lineup look short, so the rule said nobody could cover."""
        for make in (sg_board, lambda: in_memory(sg_board())):
            b = self.with_bench(pl("bn1", "Travis Etienne Jr.", "RB", "BN", 11.9), make=make)
            next(p for p in b["players"] if p["id"] == "fx2")["pos"] = "QB"
            x = bye_item(b)
            self.assertIn("Etienne projects 11.9", x["why"])
            self.assertEqual(x["priority"], 2)
        # ... and still nobody who can't legally take the freed seat: a kicker, a second QB.
        b = self.with_bench(pl("k2", "Chris Boswell", "K", "BN", 8.0), pl("qb2", "Jayden Daniels", "QB", "BN", 17.6))
        next(p for p in b["players"] if p["id"] == "fx2")["pos"] = "QB"
        self.assertIn(self.NONE, bye_item(b)["why"])
        # He keeps his flex, so it isn't a free seat: with a back in the other flex nobody can move to
        # the WR slot, and a bench back covers nothing (a bench WR does).
        etienne = pl("bn1", "Travis Etienne Jr.", "RB", "BN", 11.9)
        b = self.with_bench(etienne)
        next(p for p in b["players"] if p["id"] == "fx2")["pos"] = "QB"
        next(p for p in b["players"] if p["id"] == "fx1")["pos"] = "RB"
        self.assertIn(self.NONE, bye_item(b)["why"])
        b["players"].append(pl("bn3", "Jalen Coker", "WR", "BN", 6.0))
        self.assertIn("Coker projects 6.0", bye_item(b)["why"])
        # The player on bye is himself the one at a second position: his slot is what's free.
        b = self.with_bench(etienne, pl("bn2", "Tyler Warren", "TE", "BN", 7.0), bye=("fx2", 13))
        next(p for p in b["players"] if p["id"] == "fx2")["pos"] = "QB"
        next(r for r in b["byes"]["rows"] if r["player_id"] == "fx2")["pos"] = "QB"
        self.assertIn("Etienne projects 11.9", bye_item(b)["why"])

    def test_covers_seats_by_the_lineup_rule(self):
        def seats(**pos):
            base = dict(zip(("qb", "rb", "w1", "w2", "te", "f1", "f2", "k", "d"), ("QB", "RB", "WR", "WR", "TE", "WR", "WR", "K", "DEF")))
            return [(sl, {"id": i, "pos": pos.get(i, p)}) for sl, (i, p) in zip(SLOTS, base.items())]
        # Everyone where the table puts him: the lineup must be whole with the bench player in it.
        self.assertTrue(SG.covers(seats(), "w1", "WR"))
        self.assertTrue(SG.covers(seats(), "w1", "TE"))                 # a flex WR moves to WR, the TE takes the flex
        self.assertFalse(SG.covers(seats(f1="RB", f2="RB"), "w1", "TE"))   # nobody can move to WR
        self.assertFalse(SG.covers(seats(), "w1", "QB"))
        self.assertFalse(SG.covers(seats(), "qb", "RB"))
        self.assertTrue(SG.covers(seats(), "qb", "QB"))
        # A starter in a slot his listed position can't take keeps it ...
        self.assertTrue(SG.covers(seats(f2="QB"), "w1", "RB"))
        self.assertFalse(SG.covers(seats(f1="RB", f2="QB"), "w1", "RB"))
        # ... or moves by the position we know: a WR listed in the TE slot goes to WR, the bench TE to TE.
        self.assertTrue(SG.covers(seats(te="WR", f1="RB", f2="RB"), "w1", "TE"))
        self.assertFalse(SG.covers(seats(te="WR", f1="RB", f2="RB"), "w1", "K"))
        # Two of them: each may stay or move.
        self.assertTrue(SG.covers(seats(te="WR", f1="RB", f2="QB"), "w1", "TE"))
        self.assertFalse(SG.covers(seats(te="K", f2="QB", f1="RB"), "w1", "RB"))
        # A starter who isn't in the lineup: one slot of his own position.
        self.assertTrue(SG.covers([("WR", {"id": "x", "pos": "WR"})], "x", "WR"))
        self.assertFalse(SG.covers([("WR", {"id": "x", "pos": "WR"})], "x", "RB"))

    @staticmethod
    def every_seating(seats, out_id, pos):
        """covers by brute force: some way to give every remaining starter and the bench player a
        slot of his own, each by his position or (a starter) the slot he already sits in."""
        slots = [sl for sl, _ in seats]
        people = [(q["pos"], j) for j, (_, q) in enumerate(seats) if q["id"] != out_id] + [(pos, None)]
        return any(all(j == own or LU.can_start(p, slots[j]) for (p, own), j in zip(people, perm))
                   for perm in permutations(range(len(slots)), len(people)))

    def test_covers_is_exact_however_many_starters_sit_at_a_second_position(self):
        """With four or more starters in slots their listed position can't take, only "all keep
        their slot" and "all move" were tried, which missed covers that need some of each."""
        def seats(*pairs):
            return [(sl, {"id": f"s{j}", "pos": p}) for j, (sl, p) in enumerate(pairs)]
        missed = [   # each has a cover the shortcut didn't find
            (seats(("QB", "WR"), ("RB", "QB"), ("WR", "WR"), ("WR", "TE"), ("TE", "WR"), ("FLEX", "WR"), ("FLEX", "RB")), "s6", "QB"),
            (seats(("QB", "TE"), ("RB", "WR"), ("WR", "WR"), ("TE", "RB"), ("FLEX", "K"), ("SUPER_FLEX", "TE")), "s2", "RB"),
            (seats(("QB", "WR"), ("RB", "QB"), ("WR", "TE"), ("WR", "TE"), ("TE", "RB"), ("FLEX", "TE"), ("FLEX", "QB")), "s0", "WR"),
            (seats(("QB", "TE"), ("WR", "RB"), ("WRRB_FLEX", "WR"), ("REC_FLEX", "RB"), ("TE", "RB"), ("RB", "QB")), "s2", "TE")]
        for case in missed:
            self.assertTrue(self.every_seating(*case), case)
            self.assertTrue(SG.covers(*case), case)
        rng = random.Random(21)
        lists = (["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX"], ["QB", "RB", "WR", "TE", "FLEX", "SUPER_FLEX"],
                 ["QB", "WR", "WRRB_FLEX", "REC_FLEX", "TE", "RB"])
        many = yes = 0
        for _ in range(600):
            slots = rng.choice(lists)
            pool = ["QB", "RB", "WR", "TE", "K", None] if rng.random() < 0.2 else ["QB", "RB", "WR", "TE"]
            s = seats(*((sl, rng.choice(pool) if rng.random() < 0.85 else LU.eligible(sl)[0]) for sl in slots))
            out, pos = f"s{rng.randrange(len(slots))}", rng.choice(["QB", "RB", "WR", "TE", "K"])
            want = self.every_seating(s, out, pos)
            self.assertEqual(SG.covers(s, out, pos), want, (s, out, pos))
            many += sum(1 for sl, q in s if q["id"] != out and not LU.can_start(q["pos"], sl)) >= 4
            yes += want
        self.assertGreater(many, 100)                                           # the branch is really exercised
        self.assertGreater(yes, 100)
        self.assertLess(yes, 500)

    def test_slots_filled_is_the_lineup_rule(self):
        self.assertEqual(SG.slots_filled(SLOTS, ["QB", "RB", "WR", "WR", "TE", "RB", "WR", "K", "DEF"]), 9)
        self.assertEqual(SG.slots_filled(SLOTS, ["QB", "QB", "RB", "WR", "TE", "WR", "K", "DEF"]), 7)   # one QB can't sit
        self.assertEqual(SG.slots_filled(["WRRB_FLEX", "REC_FLEX"], ["WR", "RB"]), 2)                    # not nested
        self.assertEqual(SG.slots_filled(["LB"], ["LB", "QB"]), 1)              # an unlisted slot takes its own position
        self.assertEqual(SG.slots_filled([], ["QB"]), 0)
        self.assertEqual(SG.league_slots({"league": {"roster_positions": ["QB", "FLEX", "BN", "IR", "TAXI"]}}), ["QB", "FLEX"])

    def test_a_sleeper_starter_we_would_bench(self):                            # bye-cover defect 3: the untested branch
        """A row marked starter (set in Sleeper) who isn't in the board's lineup: only his own
        position's slot is in question, and only a bench player who can start there covers it."""
        puka = pl("wr9", "Puka Nacua", "WR", "WR", 7.0)                           # started in Sleeper, benched by us
        etienne, coker = pl("bn1", "Travis Etienne Jr.", "RB", "BN", 11.9), pl("bn3", "Jalen Coker", "WR", "BN", 6.0)
        for make in (sg_board, lambda: in_memory(sg_board())):
            b = self.with_bench(puka, etienne, coker, bye=("wr9", 13), make=make)
            self.assertNotIn("wr9", [l["player_id"] for l in b["lineup"]])
            x = bye_item(b)
            self.assertEqual(x["text"], "Week 13: cover Nacua's bye")
            self.assertEqual((x["why"], x["priority"]), ("Coker projects 6.0 that week as the fill-in.", 2))
            # Without a bench WR nobody covers a WR slot: the back can't start there.
            x = bye_item(self.with_bench(puka, etienne, bye=("wr9", 13), make=make))
            self.assertEqual((x["why"], x["priority"]), (self.NONE + ".", 1))


class Names(unittest.TestCase):
    """One last-name rule (suggestions.last_name), read by short, short_names, model._names and
    qb_changes: a surname of several words and a suffix come out right (they were "Brown" and "Noy")."""
    def test_last_names(self):
        for name, want in (("Amon-Ra St. Brown", "St. Brown"), ("Kyle Van Noy", "Van Noy"), ("Leighton Vander Esch", "Vander Esch"),
                           ("Van Jefferson", "Jefferson"), ("Travis Etienne Jr.", "Etienne"), ("Michael Pittman Jr", "Pittman"),
                           ("Marvin Harrison III", "Harrison"), ("Kenneth Walker III", "Walker"), ("Odell Beckham Sr.", "Beckham"),
                           ("Jaxon Smith-Njigba", "Smith-Njigba"), ("De'Von Achane", "Achane"), ("A.J. Brown", "Brown"),
                           ("Tampa Bay Buccaneers", "Buccaneers"), (None, "?")):
            self.assertEqual(SG.last_name(name), want, name)
            self.assertEqual(SG.short(name), want, name)
            self.assertEqual(model._names([{"name": name}])(name), want, name)

    def test_a_shared_surname_is_said_in_full_and_a_different_one_is_not(self):
        roster = ["Amon-Ra St. Brown", "Equanimeous St. Brown", "A.J. Brown", "Parker Washington", "Malik Washington Jr.", "Kyle Van Noy"]
        nm = SG.short_names(roster)
        self.assertEqual([nm(n) for n in roster], ["Amon-Ra St Brown", "Equanimeous St Brown", "Brown", "Parker Washington",
                                                   "Malik Washington", "Van Noy"])

    def test_a_board_s_suggestions_name_two_washingtons_in_full(self):
        b = {"players": [pl(1, "Parker Washington", "WR", "WR", 0.0), pl(2, "Malik Washington Jr.", "WR", "BN", 0.0)],
             "lineup": [{"slot": "WR", "player_id": 2}]}
        self.assertEqual(SG.week_lineup(b)[0]["text"], "Start Washington at WR; bench Washington")      # the rule alone
        self.assertEqual(SG.suggestions(b)["week"][0]["text"], "Start Malik Washington at WR; bench Parker Washington")
        self.assertIsNone(SG._ROSTER)                                   # the board's names never leak into the next board
        self.assertEqual(SG.short("Parker Washington"), "Washington")

    def test_the_listing_note_does_not_split_a_name(self):
        self.assertEqual(SG._listed("Day-To-Day", "Start St. Brown at FLEX. If he sits, swap in Etienne (9.6, Sun 23:25)."),
                         "Start St. Brown at FLEX (listed 'Day-To-Day': check news). If he sits, swap in Etienne (9.6, Sun 23:25).")

    def test_a_manual_swap_s_why_is_the_card(self):
        card = "Start Smith at FLEX. If he sits, swap in Etienne (9.6, Sun 23:25); Smith 72% to play, 14.0 healthy."
        entry = {"player_id": "a", "name": "Jo Smith", "in_suggested_lineup": True, "kickoff_sast": "Sun 06 Dec 20:00", "text": card,
                 "backup": {"player_id": "b", "name": "Travis Etienne Jr.", "slot": "FLEX", "kickoff_sast": "Sun 06 Dec 23:25"}}
        players = [{"id": "a", "name": "Jo Smith", "p_play": 0.72, "healthy_pts": 14.0, "injury": {"status": "Questionable"}},
                   {"id": "b", "name": "Travis Etienne Jr."}]
        why = lambda e: SG.week_late_swap({"players": players, "late_swap": [e]})[0]["why"]  # noqa: E731
        self.assertEqual(why(entry), card)
        # An entry without the card's words: the same shape from the rows (his chance, then his value).
        bare = {k: v for k, v in entry.items() if k != "text"}
        self.assertEqual(why(bare), "If Smith sits, swap in Etienne at FLEX. Smith 72% to play, 14.0 healthy.")
        for w in (why(entry), why(bare)):
            self.assertNotIn("kicks off", w)
            self.assertIn("72% to play, 14.0 healthy", w)


class PageLabels(unittest.TestCase):
    def test_every_importance_class_has_a_label_on_the_page(self):
        """Every class bid_value writes ("auto-sub" among them) is a key of index.html's IMP_LABEL, so
        no waiver chip shows the build's raw word (the browser smoke test checks the loaded board too)."""
        import re
        import bid_value
        html = (Path(__file__).resolve().parent.parent / "index.html").read_text()
        table = re.search(r"const IMP_LABEL = \{(.*?)\};", html)
        self.assertIsNotNone(table)
        keys = set(re.findall(r'(?:"([^"]+)"|\b(\w+))\s*:\s*\[', table.group(1)))
        keys = {a or b for a, b in keys}
        self.assertEqual(set(bid_value.CLASSES) - keys, set())

    def test_chip_and_why_lead_use_the_same_words(self):
        """One label (sweep, 3 Dec 2026): the waiver chip (IMP_LABEL) says what the why's lead says
        (bid_value.LABELS), so "Starter now" can't sit beside "Starts now". A relabel on one side fails."""
        import re
        import bid_value
        html = (Path(__file__).resolve().parent.parent / "index.html").read_text()
        table = re.search(r"const IMP_LABEL = \{(.*?)\};", html).group(1)
        page = {a or b: lab for a, b, lab in re.findall(r'(?:"([^"]+)"|\b(\w+))\s*:\s*\["([^"]*)"', table)}
        self.assertEqual(page, bid_value.LABELS)
        import inspect
        src = inspect.getsource(bid_value.importance)
        self.assertIn("LABELS[cls]", src)                   # the why's lead is read from the same table
        for old in ("Starter now", "Starts later", "Future piece", "Bench depth"):
            self.assertNotIn(f'"{old}"', src + html)


# ---------------------------------------------------------------------------
# The second wave: waivers.py, trades.py and returns.py ask the same two modules
# ---------------------------------------------------------------------------
SECOND_WAVE = ("waivers.py", "trades.py", "returns.py")
# Strings only a list of "out" statuses would hold; a literal with two or more of them is a copy.
AWAY = {s for s in AV.STATUS if AV.is_long_term(s)}


class SecondWaveAsksTheTable(unittest.TestCase):
    def test_no_old_names(self):
        for fname in SECOND_WAVE:
            hits = [f"{i}: {l.strip()}" for i, l in enumerate((ROOT / "scripts" / fname).read_text().splitlines(), 1)
                    if OLD_LISTS.search(l)]
            self.assertEqual(hits, [], fname)

    def test_no_status_set_or_slot_list_written_out(self):
        """No literal status set (two or more reserve-list / not-with-team strings, as
        ("IR", "PUP") or {"IR", "PUP", "NFI", ...}) and no slot list or table ("BN", "FLEX")
        in these files: AV and LU answer those questions."""
        import ast
        for fname in SECOND_WAVE:
            tree = ast.parse((ROOT / "scripts" / fname).read_text())
            for node in ast.walk(tree):
                if isinstance(node, (ast.Set, ast.Tuple, ast.List)):
                    elts = node.elts
                elif isinstance(node, ast.Dict):
                    elts = [k for k in node.keys if k is not None]
                else:
                    continue
                strs = {e.value for e in elts if isinstance(e, ast.Constant) and isinstance(e.value, str)}
                self.assertLess(len(strs & AWAY), 2, f"{fname}:{node.lineno}: a status list of its own {sorted(strs)}")
                self.assertFalse(strs & {"BN", "FLEX", "WRRB_FLEX", "REC_FLEX", "SUPER_FLEX", "TAXI"},
                                 f"{fname}:{node.lineno}: a slot list of its own {sorted(strs)}")

    def test_the_import_convention(self):
        for fname in SECOND_WAVE:
            text = (ROOT / "scripts" / fname).read_text()
            self.assertIn("import status as AV\n", text, fname)
            self.assertIsNone(re.search(r"^\s*(import (status|lineup)\s*$|from (status|lineup) import)", text, re.M), fname)
            if fname != "returns.py":
                self.assertIn("import lineup as LU\n", text, fname)

    def test_the_switched_sites_ask_the_modules(self):
        import inspect
        import returns as RT
        import trades as TR
        import waivers as WV
        for fn, calls in ((WV.status_class, ("AV.is_long_term(",)), (WV.lineup_entry, ("AV.expected_out(",)),
                          (WV.build, ("AV.is_out_now(", "AV.ir_slot_ok(", "LU.starting_slots(", "LU.eligible(")),
                          (TR.lineup_points, ("LU.best_total(",)), (TR.collect, ("AV.ir_slot_ok(", "AV.expected_out(",
                                                                                     "LU.starting_slots(")),
                          (RT.absence, ("AV.norm(", "AV.category(", "AV.is_long_term(")), (RT.ruled_out_state, ("AV.norm(", "AV.is_long_term("))):
            src = inspect.getsource(fn)
            for c in calls:
                self.assertTrue(c in src, f"{fn.__qualname__} no longer calls {c}")

    def test_status_class_is_the_tables_long_term(self):
        import waivers as WV
        for s in list(AV.STATUS) + ["sus", "OUT", None, "Something new"]:
            # Any letter case: "OUT" reads as Out; and by the table's category, so a game-day
            # inactive (INA) is Out too (reports/helpers_wave2.md).
            want = "IR" if AV.is_long_term(s) else {AV.OUT: "Out", AV.DOUBTFUL: "Doubtful"}.get(AV.category(s))
            self.assertEqual(WV.status_class(s), want, s)

    def test_trade_lineup_points_is_the_old_fill(self):
        """trades.lineup_points on lineup.py: the same float as the greedy fill it replaced, with
        replacement floors, ties, players worth nothing and a K slot the trade view skips."""
        import trades as TR
        old = {"QB": {"QB"}, "RB": {"RB"}, "WR": {"WR"}, "TE": {"TE"}, "FLEX": {"RB", "WR", "TE"},
               "WRRB_FLEX": {"RB", "WR"}, "REC_FLEX": {"WR", "TE"}, "SUPER_FLEX": {"QB", "RB", "WR", "TE"}}

        def greedy_points(cands, slots, repl):
            pool = sorted((c for c in cands if c[1] is not None and c[1] > 0), key=lambda c: -c[1])
            used, total = [False] * len(pool), 0.0
            for s in sorted(slots, key=lambda s: len(old.get(s, ()))):
                ok = old.get(s)
                if not ok:
                    continue
                r = max((repl.get(p, 0.0) for p in ok), default=0.0)
                for i, (pos, pts) in enumerate(pool):
                    if not used[i] and pos in ok:
                        if pts >= r:
                            used[i], r = True, pts
                        break
                total += r
            return total

        rng = random.Random(7)
        for slots in (["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX"], ["QB", "RB", "RB", "WR", "WR", "TE", "FLEX", "SUPER_FLEX"],
                      ["QB", "RB", "WR", "TE", "WRRB_FLEX", "K"]):
            for _ in range(300):
                cands = [(rng.choice(("QB", "RB", "WR", "TE")), rng.choice([None, 0.0, 7.0, round(rng.uniform(-1, 25), 1)]))
                         for _ in range(rng.randint(0, 14))]
                repl = rng.choice([{}, {"QB": 12.0, "RB": 6.5, "WR": 7.0, "TE": 5.0}])
                want = greedy_points(cands, slots, repl)
                self.assertEqual(TR.lineup_points(cands, slots, repl), want)
                self.assertEqual(TR.lineup_points(cands, slots, repl, LU.slot_floors(slots, repl)), want)


if __name__ == "__main__":
    unittest.main()
